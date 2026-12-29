# -*- coding: utf-8 -*-
"""BAZ TABLO TARIFI: kaynak tablolardan baz tabloya giden yolun TAMAMI, KOD olarak.

«Kaynak Tablolar» sayfasinda tablolar eklenir ve adimlarla (birlestirme, duzeltme, ozetleme) tek veriye indirilir
(fe_agent/adim_birlestirme.py, adim_donusum.py). TARIF bu yolun kaydidir:

    tablolar   : hangi kaynak tablolar
    adimlar    : hangi adimlar, hangi secimlerle (sayfadaki haliyle; yeniden yuklenebilir)
    sorgu      : sonucu veren TEK SORGU (ic ice alt sorgular). Kaynaklar ayni baglantidaki sunucu tablolariysa o
                 veritabaninin lehcesinde; Dataiku veri setleriyse Spark SQL (tablolar T0, T1, ... gorunumleri)
    iz         : her cikti kolonu nereden geliyor (kaynak tablo + kolon ya da hangi adimin urettigi degisken)
    ozellikler : uretilen degiskenler ve KODLA yazilmis aciklamalari

UC IS:
  1) BAZ TABLOYU OLUSTURMA (`olustur`): sorgu calistirilir, sonuc Dataiku veri setine yazilir.
       veritabani : sorgu veritabaninda calisir; sonuc kucukse tek seferde, buyukse akitilarak yazilir
       spark      : buyuk Dataiku veri setleri; PySpark recipe'i (fe_agent/tarif_spark.py) sorguyu Spark SQL ile
                    calistirir. Recipe Flow'da kalir ve yeniden calistirilabilir.
       pandas     : kucuk Dataiku veri setleri; webapp'te ayni adimlar pandas ile
  2) SAKLAMA (`kaydet`, `liste`, `sil`): tarif kalici hafizaya (/ortak_bilgiler/baz_tablo_tarifleri) adiyla yazilir. Baz tablo her
     olusturuldugunda tarifi de kendiliginden saklanir.
  3) YENIDEN KULLANMA (`yukle`): sakli tarif baska bir calismanin sayfasina yuklenir: tablolar, iskelet ve adimlar
     ayni secimlerle gelir; «Baz Tabloyu Oluştur» ayni veriyi yeniden uretir.

SAYI YAZILMAZ, UYDURULMAZ: aciklamalar adim secimlerinden kodla kurulur; satir / kolon sayilari hesaptan gelir.
"""
import copy
import hashlib
import json
import re
import time

import pandas as pd

from fe_agent import adim_birlestirme as B
from fe_agent import adim_donusum as donusum
from fe_agent import hafiza_duzeni
from fe_agent import kaynak_sayfa as ks
from fe_agent import sunucu_tablo
from fe_agent.akis_durum import AdimHatasi

SURUM = 1
KLASOR = hafiza_duzeni.TARIF_KLASORU            # her tarif kendi adiyla bir dosya: /ortak_bilgiler/baz_tablo_tarifleri/<TARIF>.json
DIZIN = KLASOR + "/" + hafiza_duzeni.TARIF_DIZINI    # tariflerin listesi: [{"id", "ad", "dosya", ...}]
AD_EN_UZUN = 60
TARIF_EN_COK = 200
# Veritabani yolunda sonuc webapp bellegine TEK SEFERDE alinir; satir x kolon bu siniri asarsa satir satir akitilir.
HUCRE_SINIR = 30000000
SPARK_LEHCE = "Spark"
YOL_ADI = {"veritabanı": "Veritabanında (tek sorgu)", "spark": "Spark SQL (Dataiku işi)", "pandas": "Webapp belleğinde"}
_AD = re.compile(r"^[^\x00-\x1f/\\]{1,%d}$" % AD_EN_UZUN)


# ===========================================================================
# TARIFIN KURULMASI
# ===========================================================================
def _zincir(veri, ref):
    """Sonuca giden adimlar (sayfadaki sirayla)."""
    if ref["tur"] != "adim":
        return []
    gerekli, sira = set(), [ref["id"]]
    while sira:
        id_ = sira.pop()
        if id_ in gerekli:
            continue
        gerekli.add(id_)
        sira.extend(g["id"] for g in B._girdiler(B._adim(veri, id_)) if g["tur"] == "adim")
    return [a for a in B._adimlar(veri) if a["id"] in gerekli]


def _lehce(tablolar):
    """("veritabanı", baglanti, tip) | ("dataiku", None, "Spark") | AdimHatasi (karisik kaynak)."""
    sunucu = [t for t in tablolar if sunucu_tablo.sunucu_mu(t)]
    if not sunucu:
        return "dataiku", None, SPARK_LEHCE
    baglantilar = sorted(set(sunucu_tablo.ad_coz(t)[0] for t in sunucu))
    if len(sunucu) != len(tablolar):
        raise AdimHatasi("Baz tablo kurulamıyor: sunucu tablosu ile Dataiku veri seti aynı tarifte birleştirilemez "
                         "(sunucu tablosu baştan sona webapp'e çekilmez). Tabloların hepsini aynı bağlantıdaki sunucu "
                         "tablosu olarak ya da hepsini Dataiku veri seti olarak ekleyin.")
    if len(baglantilar) != 1:
        raise AdimHatasi("Baz tablo kurulamıyor: tablolar farklı bağlantılarda (%s). Tek sorguyla birleşebilmeleri "
                         "için aynı bağlantıda olmalılar." % ", ".join(baglantilar))
    return "veritabanı", baglantilar[0], sunucu_tablo._tip(baglantilar[0])


def _sorgu(veri, ref, lehce, gorunum):
    v = dict(veri, _sql_adlar=gorunum) if gorunum is not None else veri
    if ref["tur"] == "tablo":
        return "SELECT *\nFROM %s" % B._sql_kaynak(v, ref, 0, lehce)
    return B.adim_sql(v, B._adim(veri, ref["id"]), 0, lehce)


def _izler(veri, ref, kolonlar):
    """{cikti kolonu: {"tablo", "kolon"} | {"adim", "aciklama", "olcu": [tablo, kolon] | None, "kaynaklar":
    [[tablo, kolon] ...] (dayandigi BUTUN kolonlar: olcu, suzgec, tarih), "sql": SQL ifadesi (Oracle), "yardimci"}}."""
    ozellik = {}                # adim id -> {degisken adi: ozellik}
    bilgi = {}                  # adim id -> {degisken adi: sozluk bilgisi}

    def bul(r, kolon):
        if r["tur"] == "tablo":
            return {"tablo": r["ad"], "kolon": kolon}
        adim = B._adim(veri, r["id"])
        for c, taraf, kaynak in B.cikti_kolonlari(veri, adim, bellek):
            if c != kolon:
                continue
            if taraf == "F" and B._tip(adim) == "birlestir":
                # ALT ALTA eklemenin kaynak kolonu (satirin hangi kaynaktan geldigi)
                return {"adim": adim["ad"], "aciklama": "Satırın geldiği kaynak (%s)." % " / ".join(B.etiket_degerleri(veri, adim)), "olcu": None, "kaynaklar": []}
            if taraf == "F" and B._tip(adim) == "duzelt":
                # DUZELTME adiminin urettigi YENI KOLON (donem, segment, hedef, onceki islemin degeri, sure)
                t = next(x for x in adim.get("turet") or [] if x["ad"] == kolon)
                kaynaklar = []
                for k in donusum.turet_kullanilan(t):
                    kk = B.kokenler(veri, adim["kaynak"], k)
                    kaynaklar += [list(x) for x in kk] if kk else [list(B.ureten(veri, adim["kaynak"], k) or (adim["ad"], k))]
                metin = donusum.turet_metni(t)
                iz = {"adim": adim["ad"], "aciklama": metin.split(": ", 1)[-1][:1].upper() + metin.split(": ", 1)[-1][1:] + ".", "olcu": None, "kaynaklar": kaynaklar, "turet": t["tur"]}
                try:
                    iz["sql"] = donusum._turet_sql(t, donusum.SOZLUK_LEHCESI, "T")
                except AdimHatasi:
                    pass
                return iz
            if taraf == "F":
                if adim["id"] not in ozellik:
                    ozellik[adim["id"]] = {o["ad"]: o for o in donusum.ozellikler(adim)}
                o = ozellik[adim["id"]][kolon]
                olcu = B.koken(veri, adim["kaynak"], o["kolon"]) if o["kolon"] else None
                iz = {"adim": adim["ad"], "aciklama": o["aciklama"], "olcu": list(olcu) if olcu else None}
                try:
                    if adim["id"] not in bilgi:
                        bilgi[adim["id"]] = {x["ad"]: x for x in donusum.ozellik_bilgisi(adim)}
                    b = bilgi[adim["id"]][kolon]
                    kaynaklar = []
                    for k in b["kaynaklar"]:
                        kk = B.kokenler(veri, adim["kaynak"], k)       # (alt alta eklenen kolon: BUTUN kaynak tablolar)
                        # (uretilmis ara kolon: onu URETEN adimin adiyla)
                        kaynaklar += [list(x) for x in kk] if kk else [list(B.ureten(veri, adim["kaynak"], k) or (adim["ad"], k))]
                    iz.update({"kaynaklar": kaynaklar, "sql": b["sql"], "yardimci": b["yardimci"], "tam_ad": b.get("tam_ad") or ""})
                except (AdimHatasi, KeyError):
                    pass
                return iz
            return bul(adim["sol"] if taraf == "L" else adim["sag"] if taraf == "R" else adim["kaynak"], kaynak)
        return None
    bellek = {}
    return {k: bul(ref, k) for k in kolonlar}


def _adim_metni(veri, a, no):
    """Adimin okunur tek satiri (tarifin basindaki aciklama)."""
    tip = B._tip(a)
    girdi = " + ".join(B.ref_adi(veri, g) for g in B._girdiler(a))
    if tip == "birlestir" and a["tur"] == "capraz":
        ek = "çapraz: her satır her satırla (anahtarsız)"
    elif tip == "birlestir" and a["tur"] == "altalta":
        e = a.get("etiket")
        ek = "satırlar alt alta; kolonlar: %s%s" % (", ".join(p[0] if p[0] == p[1] else "%s = %s" % (p[0], p[1]) for p in a["anahtar"]),
                                                   "; kaynak kolonu %s (%s)" % (e["ad"], " / ".join(B.etiket_degerleri(veri, a))) if e else "")
    elif tip == "birlestir":
        ek = "%s; anahtar: %s" % ("soldaki bütün satırlar" if a["tur"] == "sol" else "yalnız eşleşen satırlar",
                                  ", ".join("%s = %s" % (p[0], p[1]) for p in a["anahtar"]))
    elif tip == "duzelt":
        parca = []
        if a.get("suz"):
            parca.append("%d süzgeç koşulu" % len(a["suz"]))
        if a.get("doldur"):
            parca.append("boş doldurma: %s" % ", ".join(sorted(a["doldur"])))
        t = a.get("tekil")
        if t:
            parca.append("tekilleştirme: %s" % (", ".join(t["anahtar"]) if t.get("anahtar") else "birebir aynı satırlar"))
        if a.get("kolonlar") is not None:
            parca.append("%d kolon seçildi" % len(a["kolonlar"]))
        if a.get("adlar"):
            parca.append("%d kolon yeniden adlandırıldı" % len(a["adlar"]))
        if a.get("turet"):
            parca.append("yeni kolon: %s" % ", ".join(t["ad"] for t in a["turet"]))
        ek = "; ".join(parca)
    else:
        z, kr = a.get("zaman"), a.get("kirilim")
        parca = ["%s başına" % ", ".join(a["anahtar"]), "%d değişken" % len(donusum.ozellikler(a))]
        if kr:
            parca.append("değer kırılımı: %s" % kr["kolon"])
        if z:
            pen = (["son %s ay" % ", ".join(str(p) for p in z["pencereler"])] if z.get("pencereler") else []) \
                + (["son %s gün" % ", ".join(str(p) for p in z["gun_pencereler"])] if z.get("gun_pencereler") else []) \
                + (["son %s saat" % ", ".join(str(p) for p in z["saat_pencereler"])] if z.get("saat_pencereler") else []) \
                + (["bütün geçmiş"] if z.get("gecmis") else [])
            parca.append("%s (tarih: %s)" % ("; ".join(pen), z["kolon"]))
        ek = "; ".join(parca)
    return "%d. %s  %s = %s%s" % (no, B.TIPLER[tip], a["ad"], girdi, (" (%s)" % ek) if ek else "")


def kur(veri):
    """Sayfadaki taslaktan tarif. Kurulamiyorsa AdimHatasi (nedeniyle)."""
    ref, neden = B.sonuc_ref(veri)
    if not ref:
        raise AdimHatasi("Baz tablo kurulamıyor. %s" % neden)
    adimlar = _zincir(veri, ref)
    for a in adimlar:
        try:
            B._yapi(veri, a, B._sira(veri, a["id"]))
        except AdimHatasi as e:
            raise AdimHatasi("Baz tablo kurulamıyor: «%s» adımı bu haliyle geçersiz. %s" % (a["ad"], e))
    kolonlar = B.ref_kolonlari(veri, ref, len(B._adimlar(veri)))
    if not kolonlar:
        raise AdimHatasi("Baz tablo kurulamıyor: sonuçta kolon yok.")
    taban = B._tabanlar(veri, ref)
    tablolar = [t for t in veri.get("tablolar") or [] if t in taban]
    tur, baglanti, lehce = _lehce(tablolar)
    gorunum = None if tur == "veritabanı" else {t: "T%d" % i for i, t in enumerate(tablolar)}
    izler = _izler(veri, ref, kolonlar)
    # TABLO HAZIRLIGI (Kaynak Tablolar'daki hazirlik adimlari): gorunum okunurken once yeni kolonlar eklenir, sonra on filtre
    # uygulanir (B.tablo_hazirligi; Spark isinde tarif_spark.hazirla, pandas yolunda B._hazir_oku). Hazirligi olmayan tablo yazilmaz.
    hazirlik = {}
    for t_, g_ in (gorunum or {}).items():
        turet, filtre = B.tablo_hazirligi(veri, t_)
        if turet or filtre:
            hazirlik[g_] = {"turet": turet, "filtre": filtre}
    ozellikler = [{"ad": k, "adim": izler[k]["adim"], "aciklama": izler[k]["aciklama"], "sql": izler[k].get("sql") or "",
                   "kaynaklar": ["%s.%s" % (ks.gorunen_ad(t), c) for t, c in izler[k].get("kaynaklar") or []]}
                  for k in kolonlar if izler.get(k) and "adim" in izler[k]]
    return {"surum": SURUM, "sonuc": B.ref_adi(veri, ref), "ref": ref,
            "tablolar": [{"ad": t, "gorunen": ks.gorunen_ad(t), "sunucu": sunucu_tablo.sunucu_mu(t)} for t in tablolar],
            "adimlar": copy.deepcopy(adimlar), "iskelet": copy.deepcopy(veri.get("iskelet")),
            "adim_metni": [_adim_metni(veri, a, i + 1) for i, a in enumerate(adimlar)],
            "kolonlar": list(kolonlar), "iz": izler, "ozellikler": ozellikler,
            "tur": tur, "baglanti": baglanti, "lehce": lehce,
            "gorunumler": {v: k for k, v in (gorunum or {}).items()}, "hazirlik": hazirlik,
            "sorgu": _sorgu(veri, ref, lehce, gorunum)}


def aciklama_eksik_alani(veri):
    """Sayfaya giden: baz tabloya giren kolonlardan aciklamasi eksik olanlar. {"sayi", "metin" (engelin tam metni),
    "tablolar": [{"tablo", "gorunen", "sayi", "kolonlar": [{"kolon", "neden"}] (en cok 60)}]}; baz tablo kurulamiyorsa None.
    Veri OKUNMAZ: yalniz taslaktaki tanimlardan (iz) cikar."""
    try:
        ref, _ = B.sonuc_ref(veri)
        if not ref:
            return None
        kolonlar = B.ref_kolonlari(veri, ref, len(B._adimlar(veri)))
        eksik = aciklama_denetimi(veri, {"kolonlar": kolonlar, "iz": _izler(veri, ref, kolonlar)})
    except Exception:           # pylint: disable=broad-except
        return None             # (gecersiz adim vb.: nedeni zaten baska yerde yazar; engel olustur() icinde yine denetlenir)
    tablolar = []
    for e in eksik:
        if not tablolar or tablolar[-1]["tablo"] != e["tablo"]:
            tablolar.append({"tablo": e["tablo"], "gorunen": e["gorunen"], "sayi": 0, "kolonlar": []})
        tablolar[-1]["sayi"] += 1
        if len(tablolar[-1]["kolonlar"]) < ks.ACIKLAMA_EKSIK_EN_COK:
            tablolar[-1]["kolonlar"].append({"kolon": e["kolon"], "neden": e["neden"]})
    return {"sayi": len(eksik), "metin": aciklama_engeli(eksik), "tablolar": tablolar, "neden_adi": dict(ks.ACIKLAMA_NEDEN)}


def kod(tarif):
    """Tarifin KOD metni: basinda ne yaptigini anlatan yorum satirlari, altinda sorgu."""
    bas = ["-- BAZ TABLO TARİFİ", "-- Sonuç: %s (%d kolon, %d tanesi üretilen değişken)" % (
        tarif["sonuc"], len(tarif["kolonlar"]), len(tarif["ozellikler"])),
           "-- Kaynak tablolar: %s" % ", ".join(t["gorunen"] for t in tarif["tablolar"])]
    if tarif["adim_metni"]:
        bas.append("-- Adımlar:")
        bas.extend("--   %s" % m for m in tarif["adim_metni"])
    else:
        bas.append("-- Adım yok: tablo olduğu gibi baz tablo olur.")
    if tarif["tur"] == "veritabanı":
        bas.append("-- Sorgu veritabanında çalışır (bağlantı: %s). Yalnız okur (SELECT)." % tarif["baglanti"])
    else:
        bas.append("-- Sorgu Spark SQL'dir; kaynak tablolar şu görünüm adlarıyla okunur:")
        gorunen = {t["ad"]: t["gorunen"] for t in tarif["tablolar"]}
        bas.extend("--   %s = %s" % (g, gorunen.get(t, t)) for g, t in sorted(tarif["gorunumler"].items(), key=lambda x: int(x[0][1:])))
        if tarif.get("hazirlik"):
            from fe_agent import duzenleme, on_filtre
            bas.append("-- Şu tablolar HAZIRLANMIŞ haliyle okunur (Kaynak Tablolar'daki hazırlık adımları; önce yeni kolonlar, sonra ön filtre):")
            for g, h in sorted(tarif["hazirlik"].items(), key=lambda x: int(x[0][1:])):
                for y in h.get("turet") or []:
                    bas.append("--   %s yeni kolon %s: %s" % (g, y["ad"], duzenleme.aciklama(y)))
                if h.get("filtre"):
                    bas.append("--   %s ön filtre: %s" % (g, on_filtre.metin(h["filtre"])))
    return "\n".join(bas) + "\n" + tarif["sorgu"]


def goster(durum):
    """Sayfanin «Tarifi Göster»i: {"kod", "sonuc", "tablo", "adim", "kolon", "ozellikler", "calisma_yeri"}."""
    tarif = kur(ks._oku(ks._klasor(durum)))
    return {"kod": kod(tarif), "sonuc": tarif["sonuc"], "tablo": len(tarif["tablolar"]), "adim": len(tarif["adimlar"]),
            "kolon": len(tarif["kolonlar"]), "ozellikler": tarif["ozellikler"],
            "calisma_yeri": "Veritabanı (bağlantı: %s)" % tarif["baglanti"] if tarif["tur"] == "veritabanı"
            else "Dataiku veri setleri (küçükse webapp'te, büyükse Spark işiyle)"}


# ===========================================================================
# BAZ TABLONUN OLUSTURULMASI
# ===========================================================================
def _yazma_baglantisi(proje, tablolar):
    """Cikti veri setinin kurulacagi (baglanti, tur): ilk Dataiku kaynak tablosununki; yoksa (hepsi sunucu tablosu)
    uygulamanin hafiza klasorununki."""
    from fe_agent import spark_is
    for t in tablolar:
        if not sunucu_tablo.sunucu_mu(t):
            return spark_is._baglanti(proje, t)
    from fe_agent.akis_durum import _folder
    tanim = proje.get_managed_folder(_folder().get_id()).get_definition()
    return (tanim.get("params") or {}).get("connection"), tanim.get("type")


def _veri_seti_kur(ad, tablolar):
    """`ad` veri seti Flow'da yoksa olusturur. Var olan da platformun akis bolgesine konur (spark_is.bolgeye_koy)."""
    import dataiku
    from fe_agent import spark_is
    proje = dataiku.api_client().get_default_project()
    if spark_is._veri_seti_var_mi(proje, ad):
        spark_is.bolgeye_koy(proje, [("VERI", ad)])
        return
    try:
        baglanti, tur = _yazma_baglantisi(proje, tablolar)
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("Baz veri setinin (%s) kurulacağı bağlantı okunamadı: %s" % (ad, str(e)[:200]))
    spark_is._cikti_kur(proje, ad, "VERI", baglanti, tur, ad)


def _akit(baglanti, sorgu, ad):
    """Buyuk sonuc: sorgunun satirlari webapp bellegine toplanmadan veri setine akitilir. Doner: yazilan satir."""
    import dataiku
    from dataiku import SQLExecutor2
    okuyucu = SQLExecutor2(connection=baglanti).query_to_iter(sorgu)
    ds = dataiku.Dataset(ad)
    ds.write_schema(okuyucu.get_schema())
    n = 0
    with ds.get_writer() as yazici:
        for satir in okuyucu.iter_tuples():
            yazici.write_tuple(satir)
            n += 1
    return n


def _df_yaz(ad, df):
    from fe_agent.akis_durum import dataset_yaz
    if not dataset_yaz(ad, df):
        raise AdimHatasi("Baz tablo hesaplandı ama %s veri setine yazılamadı." % ad)


def calisma_eslemesi(veri, tablolar):
    """CALISMA VERISI (kaynak_sayfa.calisma_verisi): {tablo: okunacak veri seti} (orneklem secili tabloda orneklem veri
    seti) ve KIMLIK BAZLI orneklemlerin cekirdek kisitlari ([{"tablo": orneklem veri seti, "kimlik": [kimlik kolonlari]}]).
    Kimlik bazli orneklem, secilen kimliklerin satirlarina EK olarak karsi taraflarin baska kimliklere ait satirlarini
    da tasir (baglam); bu kimliklerin verisi EKSIKTIR. Baz tablo bu yuzden yalniz CEKIRDEK kimliklerle sinirlanir."""
    esleme, cekirdek = {}, []
    for ad in tablolar:
        t = (veri.get("tablo") or {}).get(ad) or {}
        okunan = ks.calisma_tablosu(veri, ad)
        esleme[ad] = okunan
        if okunan != ad and (t.get("ornek_veri") or {}).get("yontem") == "kimlik" and (((t.get("ornek_veri") or {}).get("taraf") or {}).get("kolonlar")):
            cekirdek.append({"tablo": okunan, "kimlik": list(ks.roller(t)["kimlik"]["kolonlar"])})
    return esleme, cekirdek


def _spark_calistir(tarif, ad, sahip, kimlik=None, esleme=None, cekirdek=None):
    from fe_agent import spark_is, tarif_spark
    esleme = esleme or {}
    girdiler = [esleme.get(t["ad"], t["ad"]) for t in tarif["tablolar"]]
    gorunumler = dict((g, esleme.get(t_, t_)) for g, t_ in (tarif["gorunumler"] or {}).items())
    # TABLO HAZIRLIGI: gorunum KAYNAK tablodan okunuyorsa hazirlik iste uygulanir (kolon alinan tablolar isin girdisine eklenir).
    # ORNEKLEM veri setinden okunuyorsa yeni kolonlar ve filtre orada ZATEN uygulanmistir: is yalniz kolonlarin varligini denetler.
    hazirlik = {}
    for g, h in (tarif.get("hazirlik") or {}).items():
        kaynak_mi = gorunumler.get(g) == (tarif["gorunumler"] or {}).get(g)
        hazirlik[g] = dict(h, hazir=not kaynak_mi)
        if kaynak_mi:
            from fe_agent import duzenleme
            girdiler.extend(x for x in duzenleme.ekle_tablolari(h.get("turet") or []) if x not in girdiler)
    kosu = spark_is.calistir("tarif", girdiler, {"cikti": ad, "sorgu": tarif["sorgu"], "gorunumler": gorunumler, "kimlik": list(kimlik or []),
                                                 "cekirdek": list(cekirdek or []), "hazirlik": hazirlik},
                             sahip, cikti_adi=ad)
    return spark_is.sonuc_oku("tarif", tarif_spark.SONUC_DOSYA, kosu, cikti_adi=ad)


def _motor(tablolar):
    from fe_agent import motor
    return "spark" if motor.sec(tablolar)[0] == motor.SPARK else "pandas"


def aciklama_denetimi(veri, tarif):
    """KESIN ENGEL: baz tabloya GIREN (oldugu gibi tasinan) ya da bir degiskenin GIRDISI olan kaynak kolonlardan
    ACIKLANMAMIS olanlar: [{"tablo", "gorunen", "kolon", "neden"}] (tablo, sonra kolon sirasiyla; her kolon bir kez).
    Kural ve nedenler kaynak_sayfa.aciklama_durumu'ndandir. Sayfada olmayan tablo / kolon sayilmaz."""
    gorulen, cikti = set(), []
    for k in tarif.get("kolonlar") or []:
        iz = (tarif.get("iz") or {}).get(k) or {}
        kaynaklar = [[iz["tablo"], iz["kolon"]]] if "tablo" in iz else [list(x) for x in iz.get("kaynaklar") or []] + ([list(iz["olcu"])] if iz.get("olcu") else [])
        for tablo, kolon in kaynaklar:
            t = (veri.get("tablo") or {}).get(tablo)
            if (tablo, kolon) in gorulen or not isinstance(t, dict) or kolon not in (t.get("kolonlar") or []):
                continue
            gorulen.add((tablo, kolon))
            neden = ks.aciklama_durumu(t, kolon)
            if neden:
                cikti.append({"tablo": tablo, "gorunen": ks.gorunen_ad(tablo), "kolon": kolon, "neden": neden})
    sira = dict((t, i) for i, t in enumerate(veri.get("tablolar") or []))
    return sorted(cikti, key=lambda e: (sira.get(e["tablo"], 999), list((veri["tablo"][e["tablo"]].get("kolonlar") or [])).index(e["kolon"])))


def aciklama_engeli(eksik, en_cok=8):
    """Eksik listesinden kullaniciya yazilan neden (bos liste: "")."""
    if not eksik:
        return ""
    par = []
    for tablo in sorted(set(e["gorunen"] for e in eksik), key=lambda g: [e["gorunen"] for e in eksik].index(g)):
        l = [e for e in eksik if e["gorunen"] == tablo]
        par.append("%s: %s%s" % (tablo.split(".")[-1], ", ".join("%s (%s)" % (e["kolon"], ks.ACIKLAMA_NEDEN[e["neden"]].lower()) for e in l[:en_cok]),
                                 (" ve %d kolon daha" % (len(l) - en_cok)) if len(l) > en_cok else ""))
    return ("Baz tablo oluşturulamaz: baz tabloya giren %d kolonun açıklaması eksik. %s. Kaynak Tablolar'da ilgili tablonun «Tanımlar» "
            "bloğunda açıklamaları tamamlayıp onaylayın ya da kullanmayacağınız kolonu «Çalışılacak Kolonlar»dan çıkarın."
            % (len(eksik), "; ".join(par)))


def olustur(durum, ad):
    """Baz tabloyu tariften kurar ve `ad` veri setine yazar. Doner: (baz | None, tarif, {"satir", "kolon", "yol"}).
    baz: sonuc bellekteyse pandas tablosu (kucuk sonuc); buyuk sonucta None (veri setinden okunur). Baz tabloya giren bir
    kolonun aciklamasi eksikse OLUSTURULMAZ (aciklama_denetimi; hicbir sey calistirilmadan nedeniyle durur)."""
    klasor = ks._klasor(durum)
    veri = ks._oku(klasor)
    tarif = kur(veri)
    engel = aciklama_engeli(aciklama_denetimi(veri, tarif))
    if engel:
        raise AdimHatasi(engel)
    tablolar = [t["ad"] for t in tarif["tablolar"]]
    kolon = len(tarif["kolonlar"])
    baz = None
    tekil = None                # tablonun TAMAMINDA tekil kimlik sayisi (yalniz Spark yolunda isin icinde olculur)
    # CALISMA VERISI: orneklem secili tablolar orneklem veri setinden okunur (yalniz Dataiku veri setlerinde; Spark yolu)
    esleme, cekirdek = calisma_eslemesi(veri, tablolar) if tarif["tur"] != "veritabanı" else ({}, [])
    ornekli = [{"tablo": ks.gorunen_ad(t_), "ornek": o_} for t_, o_ in esleme.items() if o_ != t_]
    cekirdek_durum = None
    if tarif["tur"] == "veritabanı":
        yol = "veritabanı"
        try:
            satir = B._tam(sunucu_tablo._calistir(tarif["baglanti"], "SELECT COUNT(*) FROM (\n%s\n) S" % tarif["sorgu"]).iloc[0, 0])
        except Exception as e:  # pylint: disable=broad-except
            raise AdimHatasi("Baz tablonun sorgusu veritabanında çalışmadı: %s" % sunucu_tablo._hata_metni(e))
        _veri_seti_kur(ad, tablolar)
        if satir * kolon <= HUCRE_SINIR:
            try:
                baz = sunucu_tablo._calistir(tarif["baglanti"], tarif["sorgu"])
            except Exception as e:  # pylint: disable=broad-except
                raise AdimHatasi("Baz tablonun sorgusu veritabanında çalışmadı: %s" % sunucu_tablo._hata_metni(e))
            _df_yaz(ad, baz)
            satir = int(len(baz))
        else:
            try:
                satir = _akit(tarif["baglanti"], tarif["sorgu"], ad)
            except Exception as e:  # pylint: disable=broad-except
                raise AdimHatasi("Baz tablo büyük (%s satır × %s kolon); veritabanından %s veri setine akıtılırken hata "
                                 "oldu: %s. Tarifin sorgusunu («Tarifi Göster») Dataiku'da bir SQL adımında "
                                 "çalıştırıp sonucu %s adıyla yazabilirsiniz."
                                 % (ks._sayi(satir), ks._sayi(kolon), ad, sunucu_tablo._hata_metni(e), ad))
    else:
        yol = "spark" if ornekli else _motor(tablolar)      # (orneklemli tarif HEP Spark: pandas yolu kaynak tabloyu okur)
        if yol == "spark":
            from fe_agent import baz_denetim
            sonuc = _spark_calistir(tarif, ad, klasor, baz_denetim.anahtar(veri, tarif["ref"])[0], esleme, cekirdek)
            satir, kolon = int(sonuc.get("satir") or 0), int(sonuc.get("kolon") or kolon)
            tekil = sonuc.get("tekil")
            cekirdek_durum = sonuc.get("cekirdek")
        else:
            baz = B._df(veri, tarif["ref"], tarif["kolonlar"], None, [])
            _veri_seti_kur(ad, tablolar)
            _df_yaz(ad, baz)
            satir = int(len(baz))
    ozet = {"satir": satir, "kolon": kolon, "yol": yol}
    if ornekli:                 # baz tablo ORNEKLEMDEN kuruldu: hangi tablolar, cekirdek kisiti uygulandi mi
        ozet["ornekli"] = ornekli
        if cekirdek:
            ozet["cekirdek"] = cekirdek_durum or []
    if tekil is not None:
        ozet["tekil"] = int(tekil)
    kayit = dict(tarif, veri_seti=ad, ozet=ozet, zaman=time.time())
    try:
        kaydet_tarif(kayit, ad)             # calismanin tarifi kalici hafizaya da (veri setinin adiyla)
    except AdimHatasi:
        pass
    return baz, tarif, ozet


# ===========================================================================
# SOZLUK: baz tablonun her kolonu icin tanim (kaynak tablonun aciklamasindan ya da uretilen degiskenin kodla
# yazilmis aciklamasindan). Aciklamasi olmayan kolon YAZILMAZ: eksik tanimlar adiminda listelenir.
# ===========================================================================
def sozluk(durum, tarif, kolonlar):
    """Doner: (tablo (DEGISKEN, ACIKLAMA, KATEGORI, KAYNAK, URETIM), {"toplam", "tanimli", "turetilen", "okunamayan"})."""
    gorunen = {t["ad"]: t["gorunen"] for t in tarif["tablolar"]}
    tanim = {}

    def kaynak_tanimi(tablo, kolon):
        if tablo not in tanim:
            tanim[tablo] = ks.tanim_haritasi(durum, tablo)
        return (tanim[tablo].get(str(kolon).upper()) or ("", ""))[0]
    satirlar, turetilen = [], 0
    for k in kolonlar:
        iz = (tarif.get("iz") or {}).get(k)
        if not iz:
            continue
        if "adim" in iz:
            olcu = iz.get("olcu")
            ek = kaynak_tanimi(olcu[0], olcu[1]) if olcu else ""
            metin = iz["aciklama"] + ((" Ölçülen kolon %s: %s" % (olcu[1], ek.rstrip(".") + ".")) if ek else "")
            # KAYNAK: degiskenin dayandigi BUTUN kolonlar (olcu, suzgec, tarih); URETIM: nasil hesaplandigi (SQL ifadesi)
            kaynaklar = ["%s.%s" % (gorunen.get(t, t), c) for t, c in iz.get("kaynaklar") or []]
            uretim = ("düzeltme adımında üretildi (%s)" if iz.get("turet") else "özetleme adımında üretildi (%s)") % iz["adim"]
            if iz.get("sql"):
                uretim += ". Hesap (Oracle SQL): %s" % iz["sql"] + ((". Yardımcı kolonlar: %s" % iz["yardimci"]) if iz.get("yardimci") else "")
                if iz.get("tam_ad") and iz["tam_ad"] != k:
                    uretim += ". Kısaltılmamış adı: %s" % iz["tam_ad"]
            satirlar.append({"DEGISKEN": k, "ACIKLAMA": metin, "KATEGORI": "tanımsız",
                             "KAYNAK": ", ".join(kaynaklar) or (("%s.%s" % (gorunen.get(olcu[0], olcu[0]), olcu[1])) if olcu else iz["adim"]),
                             "URETIM": uretim})
            turetilen += 1
            continue
        metin = kaynak_tanimi(iz["tablo"], iz["kolon"])
        if metin:
            satirlar.append({"DEGISKEN": k, "ACIKLAMA": metin, "KATEGORI": "tanımsız",
                             "KAYNAK": "%s.%s" % (gorunen.get(iz["tablo"], iz["tablo"]), iz["kolon"]),
                             "URETIM": "kaynak tablo açıklaması"})
        # (ACIKLAMASI OLMAYAN tasinan kolon sozluge YAZILMAZ: akistaki «sozluk tanimlari» adimi tanimsiz kolonlari listeler ve
        # tanimlarini orada tamamlatir; buraya uydurma bir satir yazilirsa o adim kolonu «tanimli» sanar)
    tablo = pd.DataFrame(satirlar, columns=["DEGISKEN", "ACIKLAMA", "KATEGORI", "KAYNAK", "URETIM"])
    return tablo, {"toplam": len(kolonlar), "tanimli": len(satirlar), "turetilen": turetilen, "okunamayan": []}


# ===========================================================================
# KALICI HAFIZA: tarifler adlariyla saklanir, baska calismaya yuklenir
# ===========================================================================
def _kimlik(ad):
    return hashlib.sha1(ad.strip().upper().encode("utf-8")).hexdigest()[:16]


def _yol(kimlik, dizin=None):
    """Tarifin dosyasi (adi tarifin adidir; listede "dosya" alaninda yazar). Listede yoksa None."""
    dosya = next((x.get("dosya") for x in (_dizin() if dizin is None else dizin) if x["id"] == str(kimlik) and x.get("dosya")), None)
    return "%s/%s" % (KLASOR, dosya) if dosya and "/" not in dosya else None


def _dizin():
    d = ks._hafiza_dosya_oku(DIZIN)
    return [x for x in d if isinstance(x, dict) and x.get("id")] if isinstance(d, list) else []


def liste():
    """Sakli tarifler (yeniden eskiye): [{"id", "ad", "zaman", "tablo", "adim", "kolon", "ozellik", "tablolar"}]."""
    return sorted(_dizin(), key=lambda x: -(x.get("zaman") or 0))


def kaydet_tarif(tarif, ad):
    ad = re.sub(r"\s+", " ", str(ad or "")).strip()
    if not _AD.match(ad):
        raise AdimHatasi("Tarifin adı 1-%d karakter olmalı ve / ya da \\ içermemeli." % AD_EN_UZUN)
    kimlik = _kimlik(ad)
    kayit = dict(tarif, ad=ad, zaman=time.time())
    with ks._KILIT:
        tum = _dizin()
        dizin = [x for x in tum if x["id"] != kimlik]
        if len(dizin) >= TARIF_EN_COK:
            raise AdimHatasi("En çok %d tarif saklanır; kullanmadığınız bir tarifi silin." % TARIF_EN_COK)
        eski = next((x.get("dosya") for x in tum if x["id"] == kimlik), None)
        dosya = hafiza_duzeni.dizin_dosyasi(tum, kimlik, ad, ayrilan=(hafiza_duzeni.TARIF_DIZINI,))
        if not ks._hafiza_dosya_yaz("%s/%s" % (KLASOR, dosya), json.dumps(kayit, ensure_ascii=False, default=str)):
            raise AdimHatasi("Tarif saklanamadı (kayıt klasörüne yazılamadı).")
        dizin.append({"id": kimlik, "ad": ad, "dosya": dosya, "zaman": kayit["zaman"], "tablo": len(tarif["tablolar"]),
                      "adim": len(tarif["adimlar"]), "kolon": len(tarif["kolonlar"]), "ozellik": len(tarif["ozellikler"]),
                      "tablolar": [t["gorunen"] for t in tarif["tablolar"]]})
        ks._hafiza_dosya_yaz(DIZIN, json.dumps(dizin, ensure_ascii=False))
        if eski and eski.lower() != dosya.lower() and "/" not in eski:
            ks._hafiza_dosya_sil("%s/%s" % (KLASOR, eski))
    return kimlik


def kaydet(durum, ad):
    """Sayfadaki taslagin tarifini `ad` ile saklar (ayni adli tarif varsa yenisiyle degisir)."""
    return kaydet_tarif(kur(ks._oku(ks._klasor(durum))), ad)


def oku(kimlik):
    yol = _yol(kimlik)
    t = ks._hafiza_dosya_oku(yol) if yol else None
    if not isinstance(t, dict) or not isinstance(t.get("tablolar"), list):
        raise AdimHatasi("Tarif bulunamadı; silinmiş olabilir.")
    return t


def sil(kimlik):
    with ks._KILIT:
        tum = _dizin()
        yol = _yol(kimlik, tum)
        ks._hafiza_dosya_yaz(DIZIN, json.dumps([x for x in tum if x["id"] != str(kimlik)], ensure_ascii=False))
        if yol:
            ks._hafiza_dosya_sil(yol)       # tarifin dosyasi da silinir (bos dosya birakilmaz)


def yukle(durum, kimlik):
    """Sakli tarifi BU calismanin sayfasina yukler: tablolari ekler (aciklamalari hafizadan gelir), iskeleti ve
    adimlari ayni secimlerle yazar. Sayfadaki onceki adimlar ve iskelet tarifinkilerle DEGISIR; tablolar kalir.
    Doner: {"ad", "tablo", "adim", "eklenemeyen": [..]}."""
    tarif = oku(kimlik)
    klasor = ks._klasor(durum)
    eklenemeyen, eklenen = [], []
    for t in tarif["tablolar"]:
        if t["ad"] in (ks._oku(klasor).get("tablolar") or []):
            continue
        try:
            ks.tablo_ekle(durum, t["ad"])
            eklenen.append(t["ad"])
        except AdimHatasi as e:
            eklenemeyen.append("%s (%s)" % (t["gorunen"], str(e)[:120]))
    if eklenemeyen:
        raise AdimHatasi("Tarif yüklenemedi; şu tablolara erişilemiyor: %s" % "; ".join(eklenemeyen))

    def yaz(veri):
        veri["adimlar"] = copy.deepcopy(tarif.get("adimlar") or [])
        veri["adim_denetim"] = {}
        if tarif.get("iskelet"):
            veri["iskelet"] = copy.deepcopy(tarif["iskelet"])
        else:
            veri.pop("iskelet", None)
        veri.pop("iskelet_denetim", None)
        veri["tarif_kaynagi"] = {"id": str(kimlik), "ad": tarif.get("ad") or ""}
    ks._guncelle(klasor, yaz)
    return {"ad": tarif.get("ad") or "", "tablo": len(tarif["tablolar"]), "adim": len(tarif.get("adimlar") or []),
            "eklenen": eklenen}
