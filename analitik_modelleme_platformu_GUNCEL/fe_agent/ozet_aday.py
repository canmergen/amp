# -*- coding: utf-8 -*-
"""fe_agent/ozet_aday.py - KIMLIK BASINA OZETLEMENIN KOD ADAYI (kaynak tablonun sekmesi, bolum 11).

Soru: «Kimlik ici profil hangi kolonun degistigini soyledi; simdi bunlardan HAZIR bir ozetleme adimi kim kuracak?»
Cevap: kod. Dil modeli KULLANILMAZ; profilin her satiri, ozetleme ailesine gore sabit kurallarla adima cevrilir:

  Anahtar (tekil kimlik)      -> anahtar
  Sabit kolon                 -> anahtara eklenir (sade tabloda tasinir). Profil hizli taramadan geldiyse «sabit» kesin
                                 degildir: varsayilan olarak ALINMAZ (kimlik basina tek satiri bozabilir); kisisel veri de
                                 varsayilan olarak alinmaz. Anahtar en cok donusum.ANAHTAR_EN_COK kolondur.
  Sayi (degisen)              -> toplam, ortalama, en kucuk, en buyuk
  Az degerli kod (degisen)    -> «kolonun degeri» suzgec boyutu: en sik KIRILIM_DEGER_EN_COK degerin her biri bir dilim
  Tarih (degisen)             -> OLAY TARIHI (tek kolon): son 7 / 30 / 90 gun ve son 3 / 6 / 12 ay pencereleri (verinin
                                 kapsadigi sureden KISA olanlar + sureyi KAPSAYAN ilk ay penceresi: o «butun veri»dir),
                                 islem yapilan gun ve ay sayisi, son ve ilk islemden bu yana gun. Referans tarihi KODLA:
                                 verideki en son gunun ertesi (baz_oneri.referans_tarihi).
  Kimlik benzeri (degisen)    -> farkli deger sayisi; orneklemde KARSI TARAF olarak secilmis TEK kolon varsa karsi taraf
                                 olculeri de (farkli karsi taraf, en yogun karsi taraf, tekrar eden karsi taraf)
  Serbest metin (degisen)     -> konulari hesaplanmissa (metin_tema) «metin iceriyor» boyutu: her konu bir dilim
  Kisisel veri, olculemeyen   -> degisken uretilmez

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
GUN_PENCERE = (7, 30, 90)               # (baz_oneri.GUN_SECENEK icinden)
AY_PENCERE = (3, 6, 12)                 # (baz_oneri.AY_SECENEK icinden)
OLCU_ISLEVLERI = ("toplam", "ortalama", "enk", "enb")
KARSI_ISLEVLERI = ("kt_say", "kt_enb", "kt_tekrar")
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
    govde = [p.get("zaman"), p.get("kimlik"), p.get("kaynak"), ks.roller(t)["kimlik"]["kolonlar"], list(t.get("kolonlar") or []), ks.sade_turetleri(t),
             k.get("secim") or {}, k.get("zaman"), (t.get("ozet") or {}).get("zaman"), ks.ornek_taraflari(t),
             sorted((a, [x.get("ad") for x in (v or {}).get("temalar") or []]) for a, v in tema.items() if isinstance(v, dict))]
    return hashlib.sha1(json.dumps(govde, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:12]


def _gun(metin):
    try:
        return datetime.date(*[int(x) for x in str(metin or "")[:10].split("-")])
    except Exception:           # pylint: disable=broad-except
        return None


def pencereler(o, bicim):
    """Olay tarihi kolonunun pencereleri: (gun pencereleri, ay pencereleri). Verinin kapsadigi sureden KISA olanlar ve
    sureyi KAPSAYAN ilk ay penceresi (pencere varken motor penceresiz degisken uretmez: «butun veri» o pencereyle gelir;
    daha uzun pencereler ayni degiskeni yeniden uretirdi). Sure kolon ozetindeki takvimden."""
    tk = (o or {}).get("takvim") or {}
    ilk, son = _gun(tk.get("ilk")), _gun(tk.get("son"))
    if not ilk or not son:
        return [], []
    gun_sure = (son - ilk).days + 1
    ay_sure = (son.year - ilk.year) * 12 + (son.month - ilk.month) + 1
    gunler = [n for n in GUN_PENCERE if n < gun_sure] if bicim in donusum.GUN_BICIMLERI else []
    return gunler, [n for n in AY_PENCERE if n < ay_sure] + [n for n in AY_PENCERE if n >= ay_sure][:1]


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
        g, a = pencereler(o, bicim)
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


def kur(klasor, veri, tablo):
    """Aday: (satirlar, dil modeli bicimindeki ham adim | None). satirlar: profilin her kolonu icin {"ad", "sinif",
    "sinif_adi", "aile_adi", "tur", "metin": adayda ne olur, "durum": anahtar / alindi / alinmadi / uygulanmaz, "degisir":
    kullanici alip cikarabilir mi, "neden"}."""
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
    z_aday = _zaman_adaylari(t, liste)
    z_kolon = olay_tarihi(t, z_aday)
    taraflar = [k for k in ks.ornek_taraflari(t) if k not in kimlik]
    anahtar, olculer, suzgecler, satirlar_ = list(kimlik), [{"kolon": "", "islev": "adet"}], [], []
    karsi = None
    hedefler = set(ks.roller(t)["hedef"]["kolonlar"])      # HEDEF kolonundan degisken URETILMEZ (model hedefi gormus olurdu)

    def al(ad, varsayilan):
        return bool(secim[ad]) if ad in secim else varsayilan

    for x in liste:
        ad, o = x["ad"], ozet.get(x["ad"]) or {}
        s = {"ad": ad, "sinif": x["sinif"], "sinif_adi": x["sinif_adi"], "aile_adi": x["aile_adi"], "tur": x["aile"], "metin": "", "durum": "uygulanmaz", "degisir": False, "neden": ""}
        if x["sinif"] == "anahtar":
            s.update(durum="anahtar", metin="Anahtar: sade tabloda her satır bir %s" % " + ".join(kimlik))
        elif x["sinif"] == "olculmedi":
            s["neden"] = "Kolonun tipi karşılaştırılamadığı için kimlik içinde değişip değişmediği ölçülemedi"
            s["metin"] = "Değişken üretilmez"
        elif x["sinif"] == "sabit":
            kisisel = o.get("metin_turu") == "kisisel"
            s.update(degisir=True, metin="Anahtara eklenir: sade tabloda olduğu gibi taşınır")
            if al(ad, kesin and not kisisel):
                if len(anahtar) >= donusum.ANAHTAR_EN_COK:
                    s.update(durum="alinmadi", neden="Anahtar en çok %d kolon olabilir; başka bir sabit kolonu çıkarırsanız bu alınır" % donusum.ANAHTAR_EN_COK)
                else:
                    anahtar.append(ad)
                    s["durum"] = "alindi"
            else:
                s["durum"] = "alinmadi"
                if ad not in secim:
                    s["neden"] = ("Kişisel veri: kendiliğinden taşınmaz" if kisisel else
                                  "Profil hızlı taramadan: «sabit» kesin değil, kolon tablonun tamamında değişiyorsa kimlik başına tek satır bozulur. Profili tablonun tamamında hesaplayın ya da kendiniz alın")
        elif ad in hedefler:
            # (kimlik icinde SABIT hedef yukarida anahtarla tasinir; DEGISEN hedef ozetlenmez)
            s.update(metin="Değişken üretilmez", neden="Hedef kolonu: ondan değişken üretilirse model hedefi görmüş olur")
        elif x["aile"] == "olcu":
            s.update(degisir=True, metin="%s toplamı, ortalaması, en küçüğü, en büyüğü" % ad)
            if al(ad, True):
                s["durum"] = "alindi"
                olculer += [{"kolon": ad, "islev": i} for i in OLCU_ISLEVLERI]
            else:
                s["durum"] = "alinmadi"
        elif x["aile"] == "kirilim":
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
        elif x["aile"] == "zaman":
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
        elif x["aile"] == "farkli":
            taraf = ad in taraflar and len(taraflar) == 1
            s.update(degisir=True, metin="Farklı değer sayısı" + ("; karşı taraf ölçüleri (farklı karşı taraf sayısı, en çok işlem yapılan karşı tarafla işlem sayısı, tekrar eden karşı taraf sayısı)" if taraf else ""))
            if al(ad, True):
                s["durum"] = "alindi"
                olculer.append({"kolon": ad, "islev": "tekil"})
                if taraf:
                    karsi = {"kolon": ad}
                    olculer += [{"kolon": "", "islev": i} for i in KARSI_ISLEVLERI]
            else:
                s["durum"] = "alinmadi"
        elif x["aile"] == "konu":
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
    kisa = re.sub(r"[^A-Za-z0-9_]", "_", ks.gorunen_ad(tablo).split(".")[-1].translate(donusum._TR)).upper().strip("_") or "TABLO"
    kisa = kisa if kisa[0].isalpha() else "T" + kisa
    ham = {"tip": "ozetle", "ad": kisa[:donusum.AD_EN_UZUN - 5] + "_OZET", "kaynak": tablo, "anahtar": anahtar, "olculer": olculer, "birlikte": "1", "gerekce": GEREKCE}
    if suzgecler:
        ham["suzgecler"] = suzgecler
    if z_kolon:
        ham["zaman"] = {"kolon": z_kolon, "referans_kolon": "", "gun": z_aday[z_kolon]["gun"], "ay": z_aday[z_kolon]["ay"]}
    if karsi:
        ham["karsi"] = karsi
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


def sifirla(durum, tablo):
    """Kullanicinin secimlerini siler: aday kodun varsayilanlarina doner."""
    klasor = ks._klasor(durum)

    def islev(v):
        k = ks._tablo(v, tablo).get("ozet_aday")
        if isinstance(k, dict):
            k.pop("secim", None)
            k.pop("zaman", None)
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
        return {"profil": bool(_profil(t)), "gerek": False, "imza": "", "secim_var": False, "satirlar": [], "adim": None}
    k, simdi = _kayit(t), imza(t)
    s = k.get("sonuc") if isinstance(k.get("sonuc"), dict) else None
    a = (s or {}).get("adim")
    y = sade_ozet.kayitli(t)
    return {"profil": True, "gerek": not s or s.get("imza") != simdi, "imza": simdi, "secim_var": bool(k.get("secim")) or "zaman" in k,
            "satirlar": list((s or {}).get("satirlar") or []),
            "adim": {"gecerli": bool(a.get("gecerli")), "metin": a.get("metin") or "", "degisken": int(a.get("degisken") or 0), "hata": a.get("hata") or "",
                     "uyari": a.get("uyari") or "", "denetim": a.get("denetim") or None,
                     "uygulandi": bool(y) and bool(a.get("gecerli")) and a.get("govde") == y["adim"]} if isinstance(a, dict) else None}
