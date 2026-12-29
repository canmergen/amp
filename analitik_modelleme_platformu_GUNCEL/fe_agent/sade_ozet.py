# -*- coding: utf-8 -*-
"""fe_agent/sade_ozet.py - KIMLIK BASINA OZETLEME (kaynak tablonun sekmesinde; sade tablonun icinde).

Ayni kimlik icin cok satiri olan tablo, sade tablo yazilirken KIMLIK BASINA TEK SATIRA indirilebilir: degisen kolonlar
degiskenlere ozetlenir (adet, toplam, pencereler, deger basina kirilim, karsi taraf olculeri ...). X veri seti girer,
X_SADE bambaska bir tablo olarak cikar: her satiri bir kimlik, kolonlari uretilen degiskenler.

IS BOLUMU (insan onayli, adim adim):
  1) KOD olcer: kimlik ici profil (fe_agent/kimlik_profil.py) hangi kolonlarin kimlik icinde degistigini ve her biri icin
     hangi ozetleme ailesinin uygun oldugunu soyler.
  2) DIL MODELI onerir: profile, kolon ozetine ve aciklamalara bakip TEK bir ozetleme adimi yazar (anahtar, olculer,
     kirilim, zaman pencereleri, suzgecler). Hesap yapmaz; sayi yazamaz.
  3) KOD dogrular: adim, Birlestirme sayfasindaki ozetleme adimiyla AYNI motorla dogrulanir (fe_agent/adim_donusum.py,
     degisken_uretim.py; baz_oneri.isle): kolon var mi, deger tabloda goruluyor mu, pencere secenekte mi. Ayrica KAPSAM
     DENETIMI: profilde «degisiyor» cikan hangi kolonlar ozetlemeye GIRMEDI, «sabit» cikan hangileri anahtarda DEGIL
     (sonucta tasinmaz). Dil modelinin unuttugu kolon boyle gorunur.
  4) KULLANICI uygular (ya da yazip yeniden yazdirir, ya da kaldirir).
  5) KOD uretir: sade tablo isi (fe_agent/ornek_spark.py) yeni kolonlari ekler, on filtreyi uygular, kolonlari secer ve
     ozetleme sorgusunu (Spark SQL; adim_birlestirme.adim_sql) o veri uzerinde calistirir. Uretilen her degiskenin
     aciklamasi sade tablonun kolon aciklamasi olarak yazilir.

Kayit (taslakta, tablonun alanlari): "sade_ozet": {"adim": ozetleme adiminin govdesi, "metin", "degisken", "gerekce",
"zaman"}; "ozet_oneri": {"notlar": [...], "oneri": baz_oneri.isle ciktisi + "denetim"}.
"""
import copy
import re
import time

from fe_agent import adim_birlestirme as B
from fe_agent import adim_donusum as donusum
from fe_agent import baz_oneri, degisken_uretim, kimlik_profil
from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

BOLME_SATIR = 1000000            # ozetleme isinde karistirma bolmesi basina dusmesi istenen satir sayisi
BOLME_EN_COK = 4000
# COK DEGISKEN: tek sorguda en cok bu kadar degisken uretilir. Fazlasi parcalara bolunur, her parca ayri toplanir ve
# sonuclar anahtarda birlestirilir (ornek_spark.ozet_calistir). Iki neden (yerel Spark olcumleri, 3 milyon satir):
# - HIZ: 3.400 degiskenli tek sorgu 955 sn, ayni is 1.200'luk uc parcada 473 sn surdu (700 degiskenli sorguda parcalamanin
#   yarari yok: 88 sn / 90 sn). Sorgu buyudukce degisken basina sure artiyor.
# - BELLEK: yaklasik 11.000 degiskenli tek sorgu 3 GB bellekle gorev sirasinda dustu.
PARCA_EN_COK = 1200
SABITLE_ESIK = 4000             # toplam degisken bundan coksa parcalar hesaplaninca sabitlenir (bkz. ornek_spark.ozet_calistir)
PARCA_KARAKTER = 700000         # parca basina yaklasik ifade uzunlugu (degisken sayisi tek basina agirligi gostermez)
GORUNUM = "AMP_SADE_GIRDI"       # ozetleme sorgusunun okudugu gorunum: yeni kolonlari eklenmis, suzulmus, kolonlari secilmis tablo
NOT_EN_COK = 12
NOT_EN_UZUN = 4000
KAPSAM = ("Yalnız BU TABLO için, kaynağı tablonun KENDİSİ olan TEK bir \"ozetle\" adımı öner: tablo, kullanıcının belirttiği "
          "tekil kimlik başına tek satıra inecek. \"duzelt\" ve \"birlestir\" adımı önerme (satır filtresi ve yeni kolonlar "
          "tabloda ayrıca tanımlıdır). KİMLİK İÇİ PROFİL'i esas al: «anahtar»a tekil kimliği ve sonuçta taşınmasını istediğin "
          "kimlik içinde SABİT kolonları yaz; kimlik içinde DEĞİŞEN her kolonu, yanında yazan özetleme ailesine göre ölçü, "
          "kırılım, süzgeç ya da zaman olarak kullan ya da neden kullanmadığını \"yorum\"da söyle.")
OZET_GEREK = "Önce kolon özetini hesaplayın: özetleme önerisi kolonların değerlerine ve takvimine dayanır."
KIMLIK_GEREK = "Önce tekil kimlik kolonunu seçin: tablo o kimlik başına tek satıra indirilir."


def tek_veri(veri, tablo):
    """Yalniz bu tabloyu tasiyan taslak kopyasi: ozetleme adimi bununla dogrulanir. Yeni kolonlar burada tablonun DUZ
    kolonlaridir (ozetleme, yeni kolonlari eklenmis veri uzerinde calisir); adim, iskelet ve onceki oneriler tasinmaz."""
    t = copy.deepcopy((veri.get("tablo") or {}).get(tablo) or {})
    for alan_ in ("kenarda", "sade_turet", "tum_kolonlar"):
        t.pop(alan_, None)
    return {"tablolar": [tablo], "tablo": {tablo: t}, "adimlar": []}


def adim(veri, tablo, govde):
    """Govdeden DOGRULANMIS ozetleme adimi (kimligi «s1»); kaynagi bu tablo olmali. Hata: AdimHatasi."""
    tek = tek_veri(veri, tablo)
    govde = dict(govde or {}, id="", kaynak={"tur": "tablo", "ad": tablo}, tip="ozetle")
    a = B.adim_dogrula(tek, govde)
    a["id"] = "s1"
    # HEDEF kolonundan degisken uretilmez (model hedefi gormus olurdu); hedef yalniz ANAHTARDA tasinabilir
    hedef = set(ks.roller((veri.get("tablo") or {}).get(tablo) or {})["hedef"]["kolonlar"])
    bakilan = set(o.get("kolon") for o in a.get("olculer") or [] if isinstance(o, dict) and o.get("kolon"))
    for alan_ in ("kirilim", "karsi", "zaman"):
        if isinstance(a.get(alan_), dict) and a[alan_].get("kolon"):
            bakilan.add(a[alan_]["kolon"])
    for s_ in a.get("suzgecler") or []:
        if isinstance(s_, dict) and s_.get("kolon"):
            bakilan.add(s_["kolon"])
    if hedef & bakilan:
        raise AdimHatasi("Hedef kolonundan (%s) değişken üretilemez: model hedefi görmüş olur. Hedef yalnız anahtarda taşınabilir." % ", ".join(sorted(hedef & bakilan)))
    B.cikti_kolonlari(tek, a)
    return a


def kayitli(t):
    """Tablonun yururlukteki ozetleme kaydi ({"adim", ...}) | None."""
    k = t.get("sade_ozet")
    return k if isinstance(k, dict) and isinstance(k.get("adim"), dict) else None


def is_ayari(veri, tablo, tasima=False):
    """Sade tablo isine giden ozetleme ayari | None (ozetleme yok). Tablo degismis ve adim artik dogrulanmiyorsa AdimHatasi
    (nedeni kullaniciya gider). Anahtarlar: "gorunum", "kimlik" (anahtar kolonlar), "adim" (govde; is okumaz, is bitince
    degisken aciklamalari bundan yazilir), "bolme", "kur" (sorgulari kuran tarif; degisken_uretim.is_sorgulari).
    - tasima=False: "sorgu" (Spark SQL; cok degiskende bos, o zaman "sorgular": parca sorgulari) ve "sabitle" de doner.
    - tasima=True (ISE GIDEN ISTEK): sorgu metni KONMAZ. Istek proje degiskenine yazilir; sorgu yuz binlerce, cok degiskende
      milyonlarca karakterdir. Is sorgulari "kur"dan kendisi kurar (ayni islev). Sorgu burada yine de bir kez kurulur:
      kurulamiyorsa is baslamadan burada reddedilir."""
    k = kayitli(ks._tablo(veri, tablo))
    if not k:
        return None
    a = adim(veri, tablo, k["adim"])
    tek = dict(tek_veri(veri, tablo), _sql_adlar={tablo: GORUNUM})
    # bolme: karistirmanin bolme sayisi icin oneri (kolon ozetindeki satir sayisindan; bolme basina yaklasik BOLME_SATIR satir).
    # Is, kumenin ayari bundan KUCUKSE yukseltir (buyuk tabloda bolme basina dusen satir ve bellek azalir).
    satir = int(((ks._tablo(veri, tablo).get("ozet") or {}).get("satir")) or 0)
    cikti = {"gorunum": GORUNUM, "kimlik": list(a["anahtar"]), "adim": copy.deepcopy(k["adim"]), "bolme": min(BOLME_EN_COK, satir // BOLME_SATIR)}
    cikti["kur"] = {"adim": a, "kaynak": B._sql_kaynak(tek, a["kaynak"], 1, "Spark"), "en_cok": PARCA_EN_COK, "karakter": PARCA_KARAKTER,
                    "sabitle_esik": SABITLE_ESIK}
    sorgular, sabitle = degisken_uretim.is_sorgulari(cikti["kur"])
    if tasima:
        return cikti
    if len(sorgular) > 1:
        cikti["sorgu"], cikti["sorgular"], cikti["sabitle"] = "", sorgular, sabitle
    else:
        cikti["sorgu"] = sorgular[0]
    return cikti



def degiskenler(veri, tablo, govde=None):
    """Ozetlemenin urettigi degiskenler: [{"ad", "aciklama", "sql", "kaynaklar"}]. govde verilmezse yururlukteki ozetleme
    (o da yoksa bos)."""
    if govde is None:
        k = kayitli(ks._tablo(veri, tablo))
        govde = k["adim"] if k else None
    if not govde:
        return []
    return [{"ad": o["ad"], "aciklama": o["aciklama"], "sql": o["sql"], "kaynaklar": o["kaynaklar"]} for o in donusum.ozellik_bilgisi(adim(veri, tablo, govde))]


def denetim(t, a):
    """KAPSAM DENETIMI (kod): kimlik ici profile gore ozetleme adiminin eksikleri. {"profil": profil var mi, "kimlik_eksik":
    anahtarda olmayan tekil kimlik kolonlari, "girmeyen": profilde DEGISEN ama adimin hic kullanmadigi kolonlar,
    "tasinmayan": profilde SABIT ama anahtarda olmayan (sonucta tasinmayan) kolonlar, "anahtarda_degisen": anahtara
    yazilmis ama kimlik icinde DEGISEN kolonlar (kimlik basina tek satiri bozar)}."""
    kimlik = list(ks.roller(t)["kimlik"]["kolonlar"])
    anahtar, kullanilan = list(a.get("anahtar") or []), set(donusum.ozetle_kullanilan(a))
    profil = t.get("kimlik_profil") if isinstance(t.get("kimlik_profil"), dict) else None
    cikti = {"profil": bool(profil), "kimlik_eksik": [k for k in kimlik if k not in anahtar], "girmeyen": [], "tasinmayan": [], "anahtarda_degisen": []}
    if profil:
        for x in kimlik_profil.satirlar(t, profil):
            if x["sinif"] == "degisen" and x["ad"] not in kullanilan and x["aile"] != "kisisel":
                cikti["girmeyen"].append(x["ad"])
            if x["sinif"] == "sabit" and x["ad"] not in anahtar:
                cikti["tasinmayan"].append(x["ad"])
            if x["sinif"] == "degisen" and x["ad"] in anahtar:
                cikti["anahtarda_degisen"].append(x["ad"])
    return cikti


def bilgi_metni(klasor, veri, tablo):
    """Dil modeline giden TABLOLAR blogu: tablonun bilgisi (yeni kolonlar dahil) ve ardindan KIMLIK ICI PROFIL."""
    t = ks._tablo(veri, tablo)
    metin = baz_oneri.bilgi_metni(klasor, tek_veri(veri, tablo))
    profil = kimlik_profil.bilgi_metni(t, t.get("kimlik_profil")) if isinstance(t.get("kimlik_profil"), dict) else ""
    from fe_agent import ozet_aday
    aday = ozet_aday.bilgi_metni(t)         # kodun profilden kurdugu hazir adim: dil modeli onun ustunden secer / ekler
    return (metin + ("\n" + profil if profil else "\nKİMLİK İÇİ PROFİL: henüz hesaplanmadı (hangi kolonların kimlik içinde değiştiği ölçülmedi).")
            + ("\n" + aday if aday else ""))


def mevcut_metni(veri, tablo):
    k = kayitli(ks._tablo(veri, tablo))
    return ("Yürürlükteki özetleme: %s" % (k.get("metin") or "")) if k else "Yürürlükte özetleme yok: sade tablo satır düzeyinde yazılıyor."


def oner(durum, tablo, not_metni=""):
    """Dil modeli ozetleme adimini onerir (istek icinde). Oneri kodla dogrulanir; kapsam denetimi eklenir."""
    from fe_agent import llm as llm_mod
    klasor = ks._klasor(durum)
    not_metni = re.sub(r"[ \t]+", " ", str(not_metni or "")).strip()[:NOT_EN_UZUN]

    def not_ekle(veri):
        t = ks._tablo(veri, tablo)
        if ks.ozetli_sade(t):
            raise AdimHatasi("Bu tablo zaten kimlik başına özetlenmiş; özetlemeyi üretildiği tabloda yapın.")
        if not (t.get("ozet") or {}).get("satir"):
            raise AdimHatasi(OZET_GEREK)
        if not ks.roller(t)["kimlik"]["kolonlar"]:
            raise AdimHatasi(KIMLIK_GEREK)
        if not_metni:
            notlar = t.setdefault("ozet_oneri", {}).setdefault("notlar", [])
            if not notlar or notlar[-1] != not_metni:
                notlar.append(not_metni)
            del notlar[:-NOT_EN_COK]
    ks._guncelle(klasor, not_ekle)
    veri = ks._oku(klasor)
    t = ks._tablo(veri, tablo)
    ks.ozet_gecerli_iste(t, tablo)
    kayit = t.get("ozet_oneri") or {}
    notlar = list(kayit.get("notlar") or [])
    bilgi, mevcut, onceki = bilgi_metni(klasor, veri, tablo), mevcut_metni(veri, tablo), baz_oneri._onceki_metni(kayit.get("oneri"))
    ham, hata = llm_mod.baz_tablo_oner(bilgi, mevcut, notlar, onceki, baz_oneri.GUN_SECENEK, baz_oneri.AY_SECENEK, kapsam=KAPSAM)
    if not isinstance(ham, dict):
        raise AdimHatasi("Dil modeli öneri yazamadı: %s. Yazdıklarınız kaydedildi; yeniden deneyebilirsiniz." % str(hata or "cevap okunamadı")[:200])
    tek = tek_veri(veri, tablo)
    secenekler = " ".join(str(x) for x in baz_oneri.GUN_SECENEK + baz_oneri.AY_SECENEK)
    oneri = baz_oneri.isle(klasor, tek, ham, notlar, "\n".join([bilgi, mevcut, onceki, secenekler] + notlar))
    for a in oneri["adimlar"]:
        # yalniz TABLONUN KENDISINDEN yapilan ozetleme alinir (duzeltme / birlestirme ve zincirleme adim bu bolumun isi degil)
        g = a.get("govde") or {}
        if a.get("gecerli") and (a.get("tip") != "ozetle" or (g.get("kaynak") or {}).get("tur") != "tablo"):
            a.update(gecerli=False, hata="Bu bölüm yalnız tablonun kendisinden yapılan özetlemeyi alır (düzeltme, birleştirme ya da başka bir adımın çıktısından özetleme alınmaz).")
        if a.get("gecerli"):
            try:
                a["denetim"] = denetim(t, adim(veri, tablo, g))
            except AdimHatasi as e:
                a.update(gecerli=False, hata=str(e)[:400])
    if not (oneri["yorum"] or oneri["adimlar"] or oneri["sorular"]):
        raise AdimHatasi("Dil modeli bu bilgilerle bir özetleme çıkaramadı. Tabloda her kimlik için ne görmek istediğinizi yazıp yeniden deneyin.")

    def islev(v):
        t2 = (v.get("tablo") or {}).get(tablo)
        if t2 is not None:
            t2.setdefault("ozet_oneri", {})["oneri"] = oneri
    ks._guncelle(klasor, islev)
    return oneri


def uygula(durum, tablo, no):
    """Onerilen ozetleme adimini (no) tablonun yururlukteki ozetlemesi yapar."""
    klasor = ks._klasor(durum)

    def islev(veri):
        t = ks._tablo(veri, tablo)
        oneri = ((t.get("ozet_oneri") or {}).get("oneri")) or {}
        aday = [a for a in oneri.get("adimlar") or [] if a.get("gecerli") and a["no"] == int(no)]
        if not aday:
            raise AdimHatasi("Bu özetleme uygulanamıyor (alınamaz durumda).")
        a = aday[0]
        adim(veri, tablo, a["govde"])                   # (tablo degismis olabilir: yeniden dogrulanir)
        t["sade_ozet"] = {"adim": copy.deepcopy(a["govde"]), "metin": a.get("metin") or "", "degisken": int(a.get("degisken") or 0),
                          "gerekce": a.get("gerekce") or "", "zaman": time.time()}
    ks._guncelle(klasor, islev)


def kaldir(durum, tablo):
    """Yururlukteki ozetlemeyi kaldirir (sade tablo yeniden satir duzeyinde yazilir; oneri durur)."""
    ks._guncelle(ks._klasor(durum), lambda v: ks._tablo(v, tablo).pop("sade_ozet", None))


def sil(durum, tablo):
    ks._guncelle(ks._klasor(durum), lambda v: ks._tablo(v, tablo).pop("ozet_oneri", None))


def not_sil(durum, tablo):
    ks._guncelle(ks._klasor(durum), lambda v: (ks._tablo(v, tablo).get("ozet_oneri") or {}).pop("notlar", None))


def alan(t):
    """Sayfaya giden: {"kimlik_var", "ozet_var", "profil_var", "yururlukte": {"metin", "degisken", "anahtar", "gerekce",
    "zaman"} | None, "notlar", "not_en_uzun", "oneri": {"yorum", "sorular", "zaman", "adimlar": [{"no", "tip_adi", "ad",
    "metin", "degisken", "gerekce", "gecerli", "hata", "uyari", "uygulandi", "denetim"}]} | None}."""
    from fe_agent import ozet_aday
    k = kayitli(t)
    kayit = t.get("ozet_oneri") if isinstance(t.get("ozet_oneri"), dict) else {}
    oneri = kayit.get("oneri")
    cikti = {"aday": ozet_aday.alan(t),         # KODUN ADAYI (fe_agent/ozet_aday.py): profilden kurallarla kurulan hazir adim
             "kimlik_var": bool(ks.roller(t)["kimlik"]["kolonlar"]), "ozet_var": bool((t.get("ozet") or {}).get("satir")),
             "profil_var": isinstance(t.get("kimlik_profil"), dict) and bool(t["kimlik_profil"].get("kimlik_sayisi")),
             "yururlukte": {"metin": k.get("metin") or "", "degisken": int(k.get("degisken") or 0), "anahtar": list((k["adim"].get("anahtar")) or []),
                            "gerekce": k.get("gerekce") or "", "zaman": k.get("zaman") or 0, "kaynak": k.get("kaynak") or "dil_modeli"} if k else None,
             "notlar": list(kayit.get("notlar") or []), "not_en_uzun": NOT_EN_UZUN, "oneri": None}
    if oneri:
        cikti["oneri"] = {"yorum": oneri.get("yorum") or "", "sorular": list(oneri.get("sorular") or []), "zaman": oneri.get("zaman") or 0,
                          "adimlar": [{"no": a["no"], "tip_adi": B.TIPLER.get(a.get("tip"), "Bilinmiyor"), "ad": a.get("ad") or "", "metin": a.get("metin") or "",
                                       "degisken": a.get("degisken") or 0, "gerekce": a.get("gerekce") or "", "gecerli": bool(a.get("gecerli")), "hata": a.get("hata") or "",
                                       "uyari": a.get("uyari") or "", "denetim": a.get("denetim") or None,
                                       "uygulandi": bool(k) and bool(a.get("gecerli")) and a.get("govde") == k["adim"]} for a in oneri.get("adimlar") or []]}
    return cikti
