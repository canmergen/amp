# -*- coding: utf-8 -*-
"""fe_agent/ozet_aday.py - KIMLIK BASINA OZETLEMENIN KOD ADAYI (kaynak tablonun sekmesi, bolum 11).

Soru: «Kimlik ici profil hangi kolonun degistigini soyledi; simdi bunlardan HAZIR bir ozetleme adimi kim kuracak?»
Cevap: kod. Dil modeli KULLANILMAZ; profilin her satiri, ozetleme ailesine gore sabit kurallarla adima cevrilir:

  Anahtar (tekil kimlik)      -> anahtar
  Sabit kolon                 -> anahtara eklenir (sade tabloda tasinir). Profil hizli taramadan geldiyse «sabit» kesin
                                 degildir: varsayilan olarak ALINMAZ (kimlik basina tek satiri bozabilir); kisisel veri de
                                 varsayilan olarak alinmaz. Anahtar en cok donusum.OZET_ANAHTAR_EN_COK kolondur; yer
                                 azsa once ROL kolonlari (hedef, donem, segment), sonra referans tarihi ve iki tarafin
                                 kimlik kolonu alinir.
  Sayi (degisen)              -> toplam, ortalama, en kucuk, en buyuk. NUMARA / KOD kolonu (kolon ozeti kimlik benzeri
                                 diyor ya da adi ..._ID / _NO / _KOD gibi) olcu degildir: farkli deger sayisi alinir.
  Az degerli kod (degisen)    -> «kolonun degeri» suzgec boyutu: en sik KIRILIM_DEGER_EN_COK degerin her biri bir dilim
  Tarih (degisen)             -> OLAY TARIHI (tek kolon): son 1 / 3 / 7 / 14 / 30 / 60 / 90 gun ve son 3 / 6 / 12 ay pencereleri (verinin
                                 kapsadigi sureden KISA olanlar + sureyi KAPSAYAN ilk ay penceresi: o «butun veri»dir),
                                 islem yapilan gun ve ay sayisi, son ve ilk islemden bu yana gun. Referans tarihi KODLA:
                                 verideki en son gunun ertesi (baz_oneri.referans_tarihi); REFERANS KOLONU bulunursa o.
  Kimlik benzeri (degisen)    -> farkli deger sayisi; orneklemde KARSI TARAF olarak secilmis TEK kolon varsa karsi taraf
                                 olculeri de (farkli karsi taraf, en yogun karsi taraf, tekrar eden karsi taraf)
  Serbest metin (degisen)     -> konulari hesaplanmissa (metin_tema) «metin iceriyor» boyutu: her konu bir dilim
  Kisisel veri, olculemeyen   -> degisken uretilmez

KODUN EKLERI (kolonlar arasi bulgulardan; kolon ozetindeki "iliski" kaydi; aday tablosunun sonunda ayri satirlar):
  Referans tarihi  : «olay tarihi <= R» bulgusu olan ve kimlik icinde SABIT tarih kolonu R varsa pencereler her kimligin
                     KENDI R tarihinden geriye sayilir (yoksa butun kimlikler icin ayni sabit tarihten sayilirdi).
  Yon              : kimlik (ya da sabit) kolonu A her satirda G ya da L kolonuna esitse (A = G giden, A = L gelen) iki
                     dilimli «esit» boyutu. Hangisinin gonderen oldugu kolon ADINDAN okunur; okunamazsa dilimin adi kolon adidir.
  Karsi taraf      : ayni bulgudan {gonderen, alici, kimlik}: farkli / en yogun / tekrar eden / karsilikli karsi taraf ve
                     her tutar kolonu icin karsi taraf basina en yuksek toplam. A anahtarda olmali.
  Hafta sonu       : olay tarihi GUN iceriyorsa hafta sonu / hafta ici boyutu.

Boyutlar birbiriyle CARPILMAZ (birlikte suzulen boyut sayisi 1): degisken sayisi olcu x (1 + butun dilimler) x pencere
sayisidir (pencere varken motor penceresiz degisken uretmez; pencere yoksa carpan 1). Kullanici her kolonu tek tek alir / cikarir (secim tabloyla saklanir); adim her degisiklikte
yeniden kurulur.

Aday, dil modelinin onerisiyle AYNI yoldan gecer: dil modelinin yazdigi bicimde kurulur ve baz_oneri.isle ile dogrulanir
(ayni motor: adim_donusum / degisken_uretim). Yani «ne yapar» metni, degisken sayisi, adlar, SQL hep ayni koddan.
Dil modeli adayi GORUR (sade_ozet.bilgi_metni): onun ustunden secer, gruplar, ekler.

Kayit (taslakta, tablonun "ozet_aday" alani): {"secim": {kolon: True / False}, "zaman": olay tarihi kolonu ("" = yok;
alan yoksa kod secer), "sonuc": {"imza", "satirlar", "adim", "zaman"}}. imza: adayi belirleyen her seyin ozeti; degisince
sayfa adayi yeniden kurdurur.
"""
import datetime
import hashlib
import json
import re
import time

from fe_agent import adim_donusum as donusum
from fe_agent import baz_oneri, kimlik_profil, sade_ozet
from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

KIRILIM_DEGER_EN_COK = 10               # bir kirilim kolonunun dilim olan en sik deger sayisi
GUN_PENCERE = (1, 3, 7, 14, 30, 60, 90)     # (baz_oneri.GUN_SECENEK icinden)
AY_PENCERE = (3, 6, 12)                 # (baz_oneri.AY_SECENEK icinden)
OLCU_ISLEVLERI = ("toplam", "ortalama", "enk", "enb")
KARSI_ISLEVLERI = ("kt_say", "kt_enb", "kt_tekrar")
KARSI_CIFT_ISLEVLERI = ("kt_say", "kt_enb", "kt_tekrar", "kt_karsi")     # gonderen + alici kolonu varken (yon bilinir)
# NUMARA / KOD KOLONU: sayi tipinde olsa da olcu degildir (toplami, ortalamasi anlamsiz); farkli deger sayisi alinir
KOD_AD = re.compile(r"(^|_)(ID|NO|NUM|NUMARA|NUMARASI|KOD|KODU|CODE|KEY|TCKN|VKN|IBAN|REF|REFERANS)(_|$)", re.I)
GONDEREN_AD = re.compile(r"GOND|SENDER|BORCLU|ODEYEN", re.I)
ALICI_AD = re.compile(r"ALICI|ALAN|RECEIV|LEHDAR|LEHTAR", re.I)
# KAPSAM: adayin buyuklugu. gun / ay: pencereler; dilim: suzgec dilimleriyle CARPILAN olcu islevleri (otekiler yalniz genel
# hesaplanir: pencere basina bir kez; None = hepsi carpilir). Temel ilk calistirma icindir: degisken sayisi yonetilebilir kalir.
KAPSAMLAR = (("temel", "Temel"), ("genis", "Geniş"), ("tam", "Tam"))
KAPSAM_VARSAYILAN = "temel"
KAPSAM_AYAR = {"temel": {"gun": (3, 7, 30, 90), "ay_hepsi": False, "dilim": ("adet", "toplam")},
               "genis": {"gun": GUN_PENCERE, "ay_hepsi": True, "dilim": ("adet", "toplam", "ortalama", "enb", "tekil", "kt_say")},
               "tam": {"gun": GUN_PENCERE, "ay_hepsi": True, "dilim": None}}
KAPSAM_ACIKLAMA = {"temel": "Pencereler son 3, 7, 30, 90 gün ve veriyi kapsayan ay. Dilimlerde yalnız adet ve toplam hesaplanır. Öteki ölçüler pencere başına bir kez hesaplanır",
                   "genis": "Pencereler son 1, 3, 7, 14, 30, 60, 90 gün ve son 3, 6, 12 ay. Dilimlerde adet, toplam, ortalama, en büyük, farklı değer ve farklı karşı taraf sayısı",
                   "tam": "Geniş pencereler. Her ölçü her dilimde ayrıca hesaplanır (en çok değişken)"}
# KODUN EKLERI: tek kolona degil kolonlar arasi bulguya dayanan ogeler (aday tablosunun sonunda, ayni «Alınsın / Alınmasın»
# secimiyle). Yalniz dayanagi varken listelenir.
EK_SINIF_ADI = "Kodun eki"
EKLER = {"@referans": "Referans tarihi", "@yon": "Yön", "@karsi": "Karşı taraf", "@haftasonu": "Hafta sonu"}
GEREKCE = "Kimlik içi profildeki her kolon, özetleme ailesine göre kurallarla eklendi (dil modeli kullanılmadı)."
PROFIL_GEREK = "Önce kimlik içi profili hesaplayın: aday, hangi kolonların kimlik içinde değiştiğine göre kurulur."
DURUMLAR = {"anahtar": "Anahtar", "alindi": "Alınıyor", "alinmadi": "Alınmıyor", "uygulanmaz": "Uygulanmaz"}


def _profil(t):
    p = t.get("kimlik_profil")
    return p if isinstance(p, dict) and p.get("kimlik_sayisi") else None


def _kayit(t):
    k = t.get("ozet_aday")
    return k if isinstance(k, dict) else {}


def imza(t):
    """Adayi BELIRLEYEN her seyin ozeti (profil, tekil kimlik, calisilan kolonlar, yeni kolonlar, kullanicinin secimi, kolon
    ozetinin zamani, karsi taraf kolonlari, metin konulari)."""
    p, k = _profil(t) or {}, _kayit(t)
    tema = t.get("metin_tema") if isinstance(t.get("metin_tema"), dict) else {}
    govde = [p.get("zaman"), p.get("kimlik"), p.get("kaynak"), ks.roller(t), list(t.get("kolonlar") or []), ks.sade_turetleri(t),
             [(b.get("tur"), b.get("kolonlar")) for b in _bulgular(t)],
             k.get("secim") or {}, k.get("zaman"), kapsam(t), (t.get("ozet") or {}).get("zaman"), ks.ornek_taraflari(t),
             sorted((a, [x.get("ad") for x in (v or {}).get("temalar") or []]) for a, v in tema.items() if isinstance(v, dict))]
    return hashlib.sha1(json.dumps(govde, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:12]


def _bulgular(t):
    """Kolon ozetindeki kolonlar arasi bulgular (yoksa [])."""
    from fe_agent import kolon_iliski
    il = kolon_iliski.sec((t.get("ozet") or {}).get("iliski"), t.get("kolonlar") or [])
    return list((il or {}).get("bulgular") or [])


def kapsam(t):
    k = str(_kayit(t).get("kapsam") or "")
    return k if k in KAPSAM_AYAR else KAPSAM_VARSAYILAN


def _gun(metin):
    try:
        return datetime.date(*[int(x) for x in str(metin or "")[:10].split("-")])
    except Exception:           # pylint: disable=broad-except
        return None


def pencereler(o, bicim, kapsam_=KAPSAM_VARSAYILAN):
    """Olay tarihi kolonunun pencereleri: (gun pencereleri, ay pencereleri). Verinin kapsadigi sureden KISA olanlar ve
    sureyi KAPSAYAN ilk ay penceresi (pencere varken motor penceresiz degisken uretmez: «butun veri» o pencereyle gelir;
    daha uzun pencereler ayni degiskeni yeniden uretirdi). Sure kolon ozetindeki takvimden."""
    tk = (o or {}).get("takvim") or {}
    ilk, son = _gun(tk.get("ilk")), _gun(tk.get("son"))
    if not ilk or not son:
        return [], []
    gun_sure = (son - ilk).days + 1
    ay_sure = (son.year - ilk.year) * 12 + (son.month - ilk.month) + 1
    ayar = KAPSAM_AYAR[kapsam_]
    gunler = [n for n in ayar["gun"] if n < gun_sure] if bicim in donusum.GUN_BICIMLERI else []
    kapsayan = [n for n in AY_PENCERE if n >= ay_sure][:1]
    if not ayar["ay_hepsi"]:            # yalniz veriyi kapsayan ay penceresi (yoksa en uzunu)
        return gunler, kapsayan or list(AY_PENCERE[-1:])
    return gunler, [n for n in AY_PENCERE if n < ay_sure] + kapsayan


def _degerler(dag, o, kolon):
    """Kirilim kolonunun dilim olacak degerleri: en sik KIRILIM_DEGER_EN_COK deger (dagilim dosyasindan; yoksa ozetteki en
    sik degerler). Bos metin deger olmaz."""
    liste = dag.get(kolon) if dag.get(kolon) is not None else ((o or {}).get("en_sik") or [])
    cikti = []
    for x in liste:
        d = str(x[0])
        if d.strip() != "" and d not in cikti:
            cikti.append(d)
        if len(cikti) >= KIRILIM_DEGER_EN_COK:
            break
    return cikti


def _zaman_adaylari(t, satirlar_):
    """Olay tarihi olabilecek kolonlar: {kolon: {"bicim", "gun", "ay", "gun_sayisi"}} (bicimi ve takvimi olan, kimlik icinde
    degisen tarih kolonlari)."""
    from fe_agent import iskelet
    ozet = ((t.get("ozet") or {}).get("kolon")) or {}
    cikti = {}
    for x in satirlar_:
        if x["sinif"] != "degisen" or x["aile"] != "zaman":
            continue
        o = ozet.get(x["ad"]) or {}
        bicim = iskelet.bicim_bul(o)
        if not bicim or baz_oneri.referans_tarihi(o) is None:
            continue
        g, a = pencereler(o, bicim, kapsam(t))
        cikti[x["ad"]] = {"bicim": bicim, "gun": g, "ay": a, "gun_sayisi": int((o.get("takvim") or {}).get("gun") or 0)}
    return cikti


def olay_tarihi(t, adaylar):
    """Secili olay tarihi kolonu ("" = yok). Kullanici sectiyse o; secmediyse GUN iceren ve en cok farkli gunu olan kolon."""
    k = _kayit(t)
    if "zaman" in k:
        return k["zaman"] if k["zaman"] in adaylar else ""
    if not adaylar:
        return ""
    return sorted(adaylar, key=lambda a: (adaylar[a]["bicim"] not in donusum.GUN_BICIMLERI, -adaylar[a]["gun_sayisi"], a))[0]


def _kod_kolonu(ad, o):
    """Sayi tipindeki kolon aslinda bir NUMARA / KOD mu (kolon ozeti kimlik benzeri diyorsa ya da adi oyle bitiyorsa)."""
    return bool((o or {}).get("kimlik")) or bool(KOD_AD.search(str(ad)))


def kur(klasor, veri, tablo):
    """Aday: (satirlar, dil modeli bicimindeki ham adim | None). satirlar: profilin her kolonu icin {"ad", "sinif",
    "sinif_adi", "aile_adi", "tur", "metin": adayda ne olur, "durum": anahtar / alindi / alinmadi / uygulanmaz, "degisir":
    kullanici alip cikarabilir mi, "neden"}; sonda KODUN EKLERI (EKLER: "ad" = "@...", "etiket" = gorunen ad)."""
    from fe_agent import iskelet
    t = ks._tablo(veri, tablo)
    profil = _profil(t)
    if not profil:
        raise AdimHatasi(PROFIL_GEREK)
    kimlik = [k for k in ks.roller(t)["kimlik"]["kolonlar"]]
    if not kimlik:
        raise AdimHatasi(sade_ozet.KIMLIK_GEREK)
    ozet = ((t.get("ozet") or {}).get("kolon")) or {}
    try:
        dag = ks._dagilim_oku(klasor, tablo).get("kolon") or {}
    except Exception:           # pylint: disable=broad-except
        dag = {}
    secim = _kayit(t).get("secim") or {}
    tema = t.get("metin_tema") if isinstance(t.get("metin_tema"), dict) else {}
    kesin = profil.get("kaynak") != "hizli"
    liste = kimlik_profil.satirlar(t, profil)
    sinif = dict((x["ad"], x["sinif"]) for x in liste)
    z_aday = _zaman_adaylari(t, liste)
    z_kolon = olay_tarihi(t, z_aday)
    taraflar = [k for k in ks.ornek_taraflari(t) if k not in kimlik]
    olculer, suzgecler, satirlar_ = [{"kolon": "", "islev": "adet"}], [], []
    karsi = None
    roller_ = ks.roller(t)
    hedefler = set(roller_["hedef"]["kolonlar"])      # HEDEF kolonundan degisken URETILMEZ (model hedefi gormus olurdu)
    bulgular = _bulgular(t)

    def al(ad, varsayilan):
        return bool(secim[ad]) if ad in secim else varsayilan

    # ---- KOLONLAR ARASI BULGULARDAN: referans tarihi kolonu ve islemin iki tarafi ----
    # REFERANS: olay tarihi <= R bulgusu olan, kimlik icinde SABIT tarih kolonu. Pencereler her kimligin KENDI tarihinden
    # geriye sayilir (yoksa tablonun son gununden: her kimlik icin ayni tarih).
    ref_aday = [b["kolonlar"][1] for b in bulgular if b.get("tur") == "tarih_sirasi" and z_kolon and b["kolonlar"][0] == z_kolon
                and sinif.get(b["kolonlar"][1]) == "sabit" and iskelet.bicim_bul(ozet.get(b["kolonlar"][1]) or {})]
    ref_kolon = ref_aday[0] if ref_aday and al("@referans", True) else ""
    # IKI TARAF: kimlik (ya da kimlik icinde sabit) kolonu A, her satirda G ya da L kolonuna esit: A = G giden, A = L gelen
    taraf_aday = [b["kolonlar"] for b in bulgular if b.get("tur") == "ikisinden_biri" and len(b["kolonlar"]) == 3
                  and sinif.get(b["kolonlar"][0]) in ("anahtar", "sabit") and all(sinif.get(k) == "degisen" for k in b["kolonlar"][1:])]
    cift = None
    if taraf_aday:
        a_, g_, l_ = taraf_aday[0]
        if (ALICI_AD.search(g_) and not ALICI_AD.search(l_)) or (GONDEREN_AD.search(l_) and not GONDEREN_AD.search(g_)):
            g_, l_ = l_, g_
        adli = bool(GONDEREN_AD.search(g_) or ALICI_AD.search(l_))
        cift = {"kimlik": a_, "gonderen": g_, "alici": l_, "etiket": ("Giden", "Gelen") if adli else (g_, l_)}
    taraf_kolonlari = set([cift["gonderen"], cift["alici"]]) if cift else set()

    # ---- ANAHTAR: kimlik + kimlik icinde SABIT kolonlar. Yer azsa once ROL kolonlari (hedef, donem, segment), sonra
    #      referans tarihi ve iki tarafin kimlik kolonu, sonra otekiler (tablodaki sirayla) ----
    sinir = donusum.OZET_ANAHTAR_EN_COK
    oncelik = [k for r in ("hedef", "donem", "segment") for k in roller_[r]["kolonlar"]] + ref_aday[:1] + ([cift["kimlik"]] if cift else [])
    istenen = [x["ad"] for x in liste if x["sinif"] == "sabit" and al(x["ad"], kesin and (ozet.get(x["ad"]) or {}).get("metin_turu") != "kisisel")]
    sirali = sorted(istenen, key=lambda k: (oncelik.index(k) if k in oncelik else len(oncelik), istenen.index(k)))
    alinan = set(sirali[:max(0, sinir - len(kimlik))])
    anahtar = list(kimlik) + [k for k in istenen if k in alinan]

    for x in liste:
        ad, o = x["ad"], ozet.get(x["ad"]) or {}
        s = {"ad": ad, "sinif": x["sinif"], "sinif_adi": x["sinif_adi"], "aile_adi": x["aile_adi"], "tur": x["aile"], "metin": "", "durum": "uygulanmaz", "degisir": False, "neden": ""}
        aile = x["aile"]
        if aile == "olcu" and x["sinif"] == "degisen" and (ad in taraf_kolonlari or _kod_kolonu(ad, o)):
            aile = "farkli"             # numara / kod kolonu: toplami alinmaz
        if x["sinif"] == "anahtar":
            s.update(durum="anahtar", metin="Anahtar: sade tabloda her satır bir %s" % " + ".join(kimlik))
        elif x["sinif"] == "olculmedi":
            s["neden"] = "Kolonun tipi karşılaştırılamadığı için kimlik içinde değişip değişmediği ölçülemedi"
            s["metin"] = "Değişken üretilmez"
        elif x["sinif"] == "sabit":
            kisisel = o.get("metin_turu") == "kisisel"
            s.update(degisir=True, metin="Anahtara eklenir: sade tabloda olduğu gibi taşınır" + (". Pencerelerin referans tarihi" if ad == ref_kolon else ""))
            if ad in alinan:
                s["durum"] = "alindi"
            elif ad in istenen:
                s.update(durum="alinmadi", neden="Anahtar en çok %d kolon olabilir; başka bir sabit kolonu çıkarırsanız bu alınır" % sinir)
            else:
                s["durum"] = "alinmadi"
                if ad not in secim:
                    s["neden"] = ("Kişisel veri: kendiliğinden taşınmaz" if kisisel else
                                  "Profil hızlı taramadan: «sabit» kesin değil, kolon tablonun tamamında değişiyorsa kimlik başına tek satır bozulur. Profili tablonun tamamında hesaplayın ya da kendiniz alın")
        elif ad in hedefler:
            # (kimlik icinde SABIT hedef yukarida anahtarla tasinir; DEGISEN hedef ozetlenmez)
            s.update(metin="Değişken üretilmez", neden="Hedef kolonu: ondan değişken üretilirse model hedefi görmüş olur")
        elif aile == "olcu":
            s.update(degisir=True, metin="%s toplamı, ortalaması, en küçüğü, en büyüğü" % ad)
            if al(ad, True):
                s["durum"] = "alindi"
                olculer += [{"kolon": ad, "islev": i} for i in OLCU_ISLEVLERI]
            else:
                s["durum"] = "alinmadi"
        elif aile == "kirilim":
            degerler = _degerler(dag, o, ad)
            if not degerler:
                s.update(metin="Değişken üretilmez", neden="Kolonun değerleri kolon özetinde yok")
            else:
                toplam = int(o.get("tekil") or len(degerler))
                s.update(degisir=True, metin="Değer başına ayrı değişkenler: %s%s" % (", ".join(degerler), (" (en sık %d değer; kolonda %d farklı değer var)" % (len(degerler), toplam)) if toplam > len(degerler) else ""))
                if al(ad, True):
                    s["durum"] = "alindi"
                    suzgecler.append({"tur": "deger", "kolon": ad, "ad": ad, "dilimler": [{"etiket": d, "degerler": [d]} for d in degerler]})
                else:
                    s["durum"] = "alinmadi"
        elif aile == "zaman":
            if ad not in z_aday:
                s.update(metin="Değişken üretilmez", neden="Tarih biçimi ya da takvimi kolon özetinden okunamadı (takvim, kolon özeti tablonun tamamından hesaplanınca oluşur)")
            else:
                z = z_aday[ad]
                parca = (["son %s gün" % ", ".join(str(n) for n in z["gun"])] if z["gun"] else []) + (["son %s ay" % ", ".join(str(n) for n in z["ay"])] if z["ay"] else [])
                gunlu = z["bicim"] in donusum.GUN_BICIMLERI
                s.update(degisir=True, metin="Olay tarihi: %s%s" % (("pencereler " + "; ".join(parca) + "; ") if parca else "",
                                                                  "işlem yapılan gün ve ay sayısı; son ve ilk işlemden bu yana gün" if gunlu else "işlem yapılan ay sayısı"))
                if ad == z_kolon:
                    s["durum"] = "alindi"
                    olculer += [{"kolon": "", "islev": i} for i in ((("gun", "ay", "son", "ilk") if gunlu else ("ay",)))]
                else:
                    s["durum"] = "alinmadi"
                    if z_kolon:
                        s["neden"] = "Olay tarihi tek kolondur: şu an «%s» seçili. Bunu alırsanız olay tarihi bu kolon olur" % z_kolon
        elif aile == "farkli":
            taraf = ad in taraflar and len(taraflar) == 1 and not cift
            s.update(degisir=True, metin="Farklı değer sayısı" + ("; karşı taraf ölçüleri (farklı karşı taraf sayısı, en çok işlem yapılan karşı tarafla işlem sayısı, tekrar eden karşı taraf sayısı)" if taraf else "")
                     + (" (numara ya da kod kolonu, toplamı alınmaz)" if x["aile"] == "olcu" else ""))
            if al(ad, True):
                s["durum"] = "alindi"
                olculer.append({"kolon": ad, "islev": "tekil"})
                if taraf:
                    karsi = {"kolon": ad}
                    olculer += [{"kolon": "", "islev": i} for i in KARSI_ISLEVLERI]
            else:
                s["durum"] = "alinmadi"
        elif aile == "konu":
            temalar = [m for m in ((tema.get(ad) or {}).get("temalar") or []) if isinstance(m, dict) and m.get("ad") and m.get("sozcukler")]
            if not temalar:
                s.update(metin="Değişken üretilmez", neden="Bu metin kolonunun konuları hesaplanmadı (kolon özetinde «Konuları Çıkar»)")
            else:
                s.update(degisir=True, metin="Konu başına ayrı değişkenler: %s" % ", ".join(str(m["ad"]) for m in temalar))
                if al(ad, True):
                    s["durum"] = "alindi"
                    suzgecler.append({"tur": "icerir", "kolon": ad, "ad": ad, "diger": True,
                                      "dilimler": [{"etiket": str(m["ad"]), "sozcukler": list(m["sozcukler"])} for m in temalar]})
                else:
                    s["durum"] = "alinmadi"
        else:       # kisisel
            s.update(metin="Değişken üretilmez", neden="Kişisel veri: değeri değişken olmaz")
        s["durum_adi"] = DURUMLAR[s["durum"]]
        satirlar_.append(s)

    # ---- KODUN EKLERI (dayanagi olan listelenir; varsayilan «alinsin») ----
    def ek(anahtar_, metin, olur=True, neden=""):
        alindi = olur and al(anahtar_, True)
        d = "alindi" if alindi else ("alinmadi" if olur else "uygulanmaz")
        satirlar_.append({"ad": anahtar_, "etiket": EKLER[anahtar_], "sinif": "ek", "sinif_adi": EK_SINIF_ADI, "aile_adi": "", "tur": "ek", "metin": metin,
                          "durum": d, "degisir": olur, "neden": neden, "durum_adi": DURUMLAR[d]})
        return alindi

    if ref_aday:
        ek("@referans", "Pencereler her kimliğin kendi %s tarihinden geriye sayılır (o günün işlemleri sayılmaz). Alınmazsa tablonun son gününden sayılır: Her kimlik için aynı tarih" % ref_aday[0])
    if cift:
        if ek("@yon", "%s (%s = %s) ve %s (%s = %s) işlemler için ayrı değişkenler" % (cift["etiket"][0], cift["kimlik"], cift["gonderen"], cift["etiket"][1], cift["kimlik"], cift["alici"])):
            suzgecler.insert(0, {"tur": "esit", "ad": "YON", "dilimler": [{"kolon": cift["kimlik"], "kolon2": cift["gonderen"], "etiket": cift["etiket"][0]},
                                                                             {"kolon": cift["kimlik"], "kolon2": cift["alici"], "etiket": cift["etiket"][1]}]})
        tasinir = cift["kimlik"] in anahtar
        tutarlar = [o_["kolon"] for o_ in olculer if o_["islev"] == "toplam"]
        if ek("@karsi", "Karşı taraf (%s = %s ise %s, tersi ise %s): Farklı karşı taraf sayısı, en çok işlem yapılan karşı tarafla işlem sayısı, tekrar eden karşı taraf sayısı, karşılıklı işlem yapılan karşı taraf sayısı%s"
              % (cift["kimlik"], cift["gonderen"], cift["alici"], cift["gonderen"], (", karşı taraf başına en yüksek %s toplamı" % ", ".join(tutarlar)) if tutarlar else ""),
              olur=tasinir, neden="" if tasinir else "«%s» kolonu anahtarda değil: Önce onu alın" % cift["kimlik"]):
            karsi = {"gonderen": cift["gonderen"], "alici": cift["alici"], "kimlik": cift["kimlik"]}
            olculer += [{"kolon": "", "islev": i} for i in KARSI_CIFT_ISLEVLERI] + [{"kolon": k, "islev": "kt_top"} for k in tutarlar]
    if z_kolon and z_aday[z_kolon]["bicim"] in donusum.GUN_BICIMLERI:
        if ek("@haftasonu", "Hafta sonu (cumartesi, pazar) ve hafta içi yapılan işlemler için ayrı değişkenler (%s kolonundan)" % z_kolon):
            suzgecler.append({"tur": "haftasonu"})

    kisa = re.sub(r"[^A-Za-z0-9_]", "_", ks.gorunen_ad(tablo).split(".")[-1].translate(donusum._TR)).upper().strip("_") or "TABLO"
    kisa = kisa if kisa[0].isalpha() else "T" + kisa
    ham = {"tip": "ozetle", "ad": kisa[:donusum.AD_EN_UZUN - 5] + "_OZET", "kaynak": tablo, "anahtar": anahtar, "olculer": olculer, "birlikte": "1", "gerekce": GEREKCE}
    if suzgecler:
        ham["suzgecler"] = suzgecler
    if z_kolon:
        ham["zaman"] = {"kolon": z_kolon, "referans_kolon": ref_kolon, "gun": z_aday[z_kolon]["gun"], "ay": z_aday[z_kolon]["ay"]}
    if karsi:
        ham["karsi"] = karsi
    dilimde = KAPSAM_AYAR[kapsam(t)]["dilim"]
    if dilimde is not None and suzgecler:
        ham["genel"] = [i for i in dict.fromkeys(o_["islev"] for o_ in olculer) if i not in dilimde]
    return satirlar_, ham


def hesapla(durum, tablo):
    """Adayi kurar, AYNI motorla dogrular (baz_oneri.isle) ve tabloyla saklar. Doner: saklanan sonuc."""
    klasor = ks._klasor(durum)
    veri = ks._oku(klasor)
    t = ks._tablo(veri, tablo)
    if ks.ozetli_sade(t):
        raise AdimHatasi("Bu tablo zaten kimlik başına özetlenmiş; özetlemeyi üretildiği tabloda yapın.")
    satirlar_, ham = kur(klasor, veri, tablo)
    tek = sade_ozet.tek_veri(veri, tablo)
    kayit = baz_oneri.isle(klasor, tek, {"adimlar": [ham]}, [], GEREKCE)["adimlar"][0]
    kayit["gerekce"] = GEREKCE
    if kayit.get("gecerli"):
        try:
            kayit["denetim"] = sade_ozet.denetim(t, sade_ozet.adim(veri, tablo, kayit["govde"]))
        except AdimHatasi as e:
            kayit.update(gecerli=False, hata=str(e)[:400])
    sonuc = {"imza": imza(t), "satirlar": satirlar_, "adim": kayit, "zaman": time.time()}

    def islev(v):
        t2 = (v.get("tablo") or {}).get(tablo)
        if t2 is not None:
            t2.setdefault("ozet_aday", {})["sonuc"] = sonuc
    ks._guncelle(klasor, islev)
    return sonuc


def sec(durum, tablo, kolon, al):
    """Kullanicinin secimi: kolon adaya alinsin / alinmasin (hemen kaydedilir, aday yeniden kurulur). Tarih kolonunda
    «alinsin» o kolonu OLAY TARIHI yapar (tek kolon); «alinmasin» olay tarihini kaldirir."""
    klasor = ks._klasor(durum)
    veri = ks._oku(klasor)
    satirlar_, _ham = kur(klasor, veri, tablo)
    kolon = str(kolon or "")
    satir = [s for s in satirlar_ if s["ad"] == kolon and s["degisir"]]
    if not satir:
        raise AdimHatasi("«%s» kolonu adayda alınıp çıkarılabilen bir kolon değil." % kolon[:60])

    def islev(v):
        k = ks._tablo(v, tablo).setdefault("ozet_aday", {})
        if satir[0]["tur"] == "zaman" and satir[0]["sinif"] == "degisen":
            if al:
                k["zaman"] = kolon
            elif satir[0]["durum"] == "alindi":         # (secili olay tarihi cikarildi: olay tarihi kalmaz)
                k["zaman"] = ""
        else:
            k.setdefault("secim", {})[kolon] = bool(al)
    ks._guncelle(klasor, islev)
    return hesapla(durum, tablo)


def kapsam_sec(durum, tablo, kod):
    """Adayin kapsamini degistirir (hemen kaydedilir, aday yeniden kurulur)."""
    kod = str(kod or "")
    if kod not in KAPSAM_AYAR:
        raise AdimHatasi("Kapsam şunlardan biri olmalı: %s." % ", ".join(a for _k, a in KAPSAMLAR))
    klasor = ks._klasor(durum)
    ks._guncelle(klasor, lambda v: ks._tablo(v, tablo).setdefault("ozet_aday", {}).__setitem__("kapsam", kod))
    return hesapla(durum, tablo)


def sifirla(durum, tablo):
    """Kullanicinin secimlerini siler: aday kodun varsayilanlarina doner."""
    klasor = ks._klasor(durum)

    def islev(v):
        k = ks._tablo(v, tablo).get("ozet_aday")
        if isinstance(k, dict):
            k.pop("secim", None)
            k.pop("zaman", None)
            k.pop("kapsam", None)
    ks._guncelle(klasor, islev)
    return hesapla(durum, tablo)


def uygula(durum, tablo):
    """Guncel ve gecerli adayi tablonun yururlukteki ozetlemesi yapar."""
    klasor = ks._klasor(durum)

    def islev(veri):
        t = ks._tablo(veri, tablo)
        s = _kayit(t).get("sonuc")
        if not isinstance(s, dict) or s.get("imza") != imza(t):
            raise AdimHatasi("Aday güncel değil (ayarlar değişti); sayfa adayı yeniden kurunca uygulayın.")
        a = s.get("adim") or {}
        if not a.get("gecerli"):
            raise AdimHatasi("Aday bu haliyle alınamıyor: %s" % (a.get("hata") or "doğrulanamadı"))
        sade_ozet.adim(veri, tablo, a["govde"])
        t["sade_ozet"] = {"adim": json.loads(json.dumps(a["govde"])), "metin": a.get("metin") or "", "degisken": int(a.get("degisken") or 0),
                          "gerekce": GEREKCE, "zaman": time.time(), "kaynak": "kod"}
    ks._guncelle(klasor, islev)


def guncel(t):
    """Saklanan aday SIMDIKI ayarlarla mi kuruldu (saklanan sonuc | None)."""
    s = _kayit(t).get("sonuc")
    return s if isinstance(s, dict) and s.get("imza") == imza(t) else None


def bilgi_metni(t):
    """Dil modeline giden KODUN ADAYI satiri (guncel ve gecerli aday yoksa bos)."""
    s = guncel(t)
    a = (s or {}).get("adim") or {}
    if not a.get("gecerli"):
        return ""
    return "KODUN ADAYI (kimlik içi profilden kurallarla kuruldu; bunu esas alıp daraltabilir, gruplayabilir, ekleyebilirsin): %s" % (a.get("metin") or "")


def alan(t):
    """Sayfaya giden: {"profil": profil var mi, "gerek": aday yok ya da ayarlar degisti (sayfa yeniden kurdurur), "imza",
    "secim_var": kullanici varsayilani degistirdi mi, "satirlar", "adim": {"gecerli", "metin", "degisken", "hata", "uyari",
    "denetim", "uygulandi"} | None}."""
    if not _profil(t) or not ks.roller(t)["kimlik"]["kolonlar"]:
        return {"profil": bool(_profil(t)), "gerek": False, "imza": "", "secim_var": False, "satirlar": [], "adim": None, "kapsam": kapsam(t), "kapsamlar": []}
    k, simdi = _kayit(t), imza(t)
    s = k.get("sonuc") if isinstance(k.get("sonuc"), dict) else None
    a = (s or {}).get("adim")
    y = sade_ozet.kayitli(t)
    return {"profil": True, "gerek": not s or s.get("imza") != simdi, "imza": simdi, "secim_var": bool(k.get("secim")) or "zaman" in k or kapsam(t) != KAPSAM_VARSAYILAN,
            "kapsam": kapsam(t), "kapsamlar": [{"kod": kd, "ad": ad_, "aciklama": KAPSAM_ACIKLAMA[kd]} for kd, ad_ in KAPSAMLAR],
            "satirlar": list((s or {}).get("satirlar") or []),
            "adim": {"gecerli": bool(a.get("gecerli")), "metin": a.get("metin") or "", "degisken": int(a.get("degisken") or 0), "hata": a.get("hata") or "",
                     "uyari": a.get("uyari") or "", "denetim": a.get("denetim") or None,
                     "uygulandi": bool(y) and bool(a.get("gecerli")) and a.get("govde") == y["adim"]} if isinstance(a, dict) else None}
