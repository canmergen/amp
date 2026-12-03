# -*- coding: utf-8 -*-
"""fe_agent/ozet_spark.py - KOLON OZETI, SPARK ILE (Dataiku PySpark recipe'i).

«Kaynak Tablolar» sayfasinin kolon ozeti buyuk Dataiku veri setlerinde
kumede, verinin durdugu yerde hesaplanir; webapp tabloyu okumaz, yalniz
sonuc dosyasini okur (bkz. spark_is.py, tam_ozet.spark_ozet).

NE HESAPLAR (kolon basina HAM olculer; kategorik / metin turu gibi KARARLARI
webapp verir: tam_ozet.kayit_kur, iki yolda da ayni kural)
  GECIS 1 (kolonlar TOPLU_KOLON'luk gruplarla; her grup TEK toplama isi):
    satir sayisi; dolu sayisi; farkli deger sayisi (approx_count_distinct);
    sayi   : en kucuk / en buyuk, ortalama, standart sapma, sifir / negatif /
             tam sayi olmayan satir sayisi, yuzdelikler (percentile_approx);
    metin  : en kisa / ortalama / en uzun uzunluk, ortalama kelime sayisi,
             YYYY-AA-GG bicimine uymayan deger sayisi, en kucuk / en buyuk deger;
    tarih  : en erken / en gec.
  GECIS 2: KATEGORIK ADAYI kolonlarin (farkli deger sayisi sinirin altinda;
    sayi ise hepsi tam sayi; metin ise uzun degil; kisisel veri degil) BUTUN
    degerleri ve satir sayilari. Adaylar DAGILIM_KOLON'luk gruplarla tek iste
    sayilir; boylece bu kolonlarin farkli deger sayisi KESINDIR.

YAKLASIK OLANLAR (hiz icin; sonucta isaretlenir)
  - kategorik olmayan kolonlarda farkli deger sayisi (HyperLogLog, ~%1),
  - yuzdelikler ve medyan (sira hatasi en cok 1 / YUZDELIK_DOGRULUK).
  Digerleri (satir, bos, en kucuk / buyuk, ortalama, standart sapma, oranlar,
  uzunluklar, kategorik kolonlarin degerleri) TAMDIR.

Bu modul recipe icinde calisir: yalniz pyspark, json ve dataiku'ya dayanir.
"""

import datetime
import json

TOPLU_KOLON = 60             # bir toplama isine giren kolon sayisi
DAGILIM_KOLON = 20           # bir deger sayimi isine giren kolon sayisi
YUZDELIK_DOGRULUK = 10000
YUZDELIKLER = ((0.01, "p1"), (0.05, "p5"), (0.5, "medyan"), (0.95, "p95"), (0.99, "p99"))
UZUN_METIN = 60              # ortalama uzunlugu bunu asan metin kolonunun degerleri sayilmaz
ADAY_PAY = 2                 # yaklasik farkli deger sayisi sinirin bu kati kadarsa da aday (yaklasiklik payi)
OZET_DOSYA = "ozet.json"
ISTEK_DEGISKENI = "amp_ozet_istek"
_TARIH_DESENI = r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?)?(Z|[+-]\d{2}:?\d{2})?$"


def _tur(veri_tipi):
    """Spark veri tipi -> "sayısal" / "tarih" / "metin" / None (ozetlenmeyen tip)."""
    from pyspark.sql import types as T
    if isinstance(veri_tipi, (T.ByteType, T.ShortType, T.IntegerType, T.LongType, T.FloatType, T.DoubleType, T.DecimalType)):
        return "sayısal"
    tarih_tipleri = tuple(t for t in (T.DateType, T.TimestampType, getattr(T, "TimestampNTZType", None)) if t)
    if isinstance(veri_tipi, tarih_tipleri):
        return "tarih"
    if isinstance(veri_tipi, (T.StringType, T.BooleanType)):
        return "metin"
    return None


def _kolon(ad):
    from pyspark.sql import functions as F
    return F.col("`%s`" % str(ad).replace("`", "``"))


def _ifadeler(i, ad, tur):
    """Kolonun toplama ifadeleri: [(sonuc adi, ifade)]. Sonuc adlari kisa ve tekil (k<i>_<olcu>)."""
    from pyspark.sql import functions as F
    c = _kolon(ad)
    on = "k%d_" % i
    if tur == "sayısal":
        d = c.cast("double")
        gecerli = F.when(F.isnan(d), F.lit(None)).otherwise(d)     # NaN bos sayilir
        yuzde = "percentile_approx(CASE WHEN isnan(CAST(`%s` AS DOUBLE)) THEN NULL ELSE CAST(`%s` AS DOUBLE) END, array(%s), %d)" % (
            str(ad).replace("`", "``"), str(ad).replace("`", "``"), ", ".join(str(o) for o, _a in YUZDELIKLER), YUZDELIK_DOGRULUK)
        return [(on + "n", F.count(gecerli)), (on + "tekil", F.approx_count_distinct(gecerli, 0.01)),
                (on + "min", F.min(gecerli)), (on + "max", F.max(gecerli)), (on + "ort", F.avg(gecerli)),
                (on + "std", F.stddev_samp(gecerli)),
                (on + "sifir", F.sum(F.when(gecerli == 0, 1).otherwise(0))),
                (on + "negatif", F.sum(F.when(gecerli < 0, 1).otherwise(0))),
                (on + "kesirli", F.sum(F.when(gecerli != F.floor(gecerli), 1).otherwise(0))),
                (on + "yuzde", F.expr(yuzde))]
    if tur == "tarih":
        return [(on + "n", F.count(c)), (on + "tekil", F.approx_count_distinct(c, 0.01)),
                (on + "tmin", F.min(c).cast("string")), (on + "tmax", F.max(c).cast("string"))]
    if tur == "metin":
        m = c.cast("string")
        uz = F.length(m)
        return [(on + "n", F.count(m)), (on + "tekil", F.approx_count_distinct(m, 0.01)),
                (on + "uzmin", F.min(uz)), (on + "uzort", F.avg(uz)), (on + "uzmax", F.max(uz)),
                (on + "kelime", F.avg(uz - F.length(F.regexp_replace(m, " ", "")) + 1)),
                (on + "tarihdisi", F.sum(F.when(m.isNotNull() & ~m.rlike(_TARIH_DESENI), 1).otherwise(0))),
                (on + "tmin", F.min(m)), (on + "tmax", F.max(m))]
    return [(on + "n", F.count(c))]


def _sayi(v):
    try:
        if v is None:
            return None
        f = float(v)
        return None if f != f or f in (float("inf"), float("-inf")) else f
    except Exception:           # pylint: disable=broad-except
        return None


def _ham(i, tur, r):
    """Toplama satirindan kolonun ham olculeri."""
    al = lambda olcu: r["k%d_%s" % (i, olcu)]
    h = {"tur": tur, "n": int(al("n") or 0)}
    if tur is None:
        return h
    h["tekil"] = int(al("tekil") or 0)
    h["tekil_yaklasik"] = True
    if tur == "sayısal":
        q = al("yuzde") or []
        h.update({"min": _sayi(al("min")), "max": _sayi(al("max")), "ort": _sayi(al("ort")), "std": _sayi(al("std")),
                  "sifir": int(al("sifir") or 0), "negatif": int(al("negatif") or 0), "tam": not int(al("kesirli") or 0),
                  "yuzdelik": {ad: _sayi(q[j]) for j, (_o, ad) in enumerate(YUZDELIKLER) if j < len(q)},
                  "yaklasik": True})
    elif tur == "tarih":
        h.update({"t_min": al("tmin"), "t_max": al("tmax")})
    else:
        h.update({"uz_min": _sayi(al("uzmin")), "uz_ort": _sayi(al("uzort")), "uz_max": _sayi(al("uzmax")),
                  "kelime_ort": _sayi(al("kelime")), "t_min": al("tmin"), "t_max": al("tmax"),
                  "metin_tarih": bool(h["n"]) and not int(al("tarihdisi") or 0)})
        if not h["metin_tarih"]:
            h.pop("t_min", None)
            h.pop("t_max", None)
    return h


def _aday_mi(h, sinir):
    """Deger dagilimi sayilacak kolon: farkli deger sayisi (yaklasik) sinirin ADAY_PAY katini asmiyor."""
    if not h.get("n") or (h.get("tekil") or 0) > sinir * ADAY_PAY:
        return False
    if h.get("tur") == "sayısal":
        return bool(h.get("tam"))
    if h.get("tur") == "metin":
        return not h.get("metin_tarih") and (h.get("uz_ort") or 0) <= UZUN_METIN
    return False


def spark_ozet(df, kategori_tekil=250, kisisel=()):
    """Spark DataFrame -> {"satir", "sira", "hamlar": {ad: ham olculer}}.
    kisisel: degerleri SAYILMAYACAK (kisisel veri) kolon adlari."""
    from pyspark.sql import functions as F
    alanlar = [(str(f.name), _tur(f.dataType)) for f in df.schema.fields]
    hamlar, satir = {}, None
    for bas in range(0, len(alanlar), TOPLU_KOLON):
        grup = list(enumerate(alanlar))[bas:bas + TOPLU_KOLON]
        ifadeler = [F.count(F.lit(1)).alias("satir")]
        for i, (ad, tur) in grup:
            ifadeler += [ifade.alias(sonuc) for sonuc, ifade in _ifadeler(i, ad, tur)]
        r = df.agg(*ifadeler).collect()[0].asDict()
        satir = int(r["satir"] or 0) if satir is None else satir
        for i, (ad, tur) in grup:
            hamlar[ad] = _ham(i, tur, r)
    satir = int(satir or 0)
    # GECIS 2: kategorik adaylarinin butun degerleri (kesin sayim)
    yasak = set(str(k) for k in (kisisel or ()))
    adaylar = [(i, ad) for i, (ad, _t) in enumerate(alanlar) if ad not in yasak and _aday_mi(hamlar[ad], kategori_tekil)]
    for bas in range(0, len(adaylar), DAGILIM_KOLON):
        grup = adaylar[bas:bas + DAGILIM_KOLON]
        # her satir, grubun her kolonu icin (kolon sirasi, deger) ciftine acilir; bos degerler atilir
        ciftler = F.explode(F.array(*[F.struct(F.lit(i).alias("k"), _kolon(ad).cast("string").alias("d")) for i, ad in grup])).alias("c")
        sayim = df.select(ciftler).select("c.k", "c.d").where(F.col("d").isNotNull()).groupBy("k", "d").count().cache()
        try:
            # sinirin ustunde degeri cikan kolonun degerleri surucuye tasinmaz (yalniz kac farkli deger oldugu)
            sayilar = dict((int(x["k"]), int(x["n"])) for x in sayim.groupBy("k").agg(F.count(F.lit(1)).alias("n")).collect())
            uygun = [i for i, _ad in grup if 0 < sayilar.get(i, 0) <= kategori_tekil]
            degerler = {}
            if uygun:
                for x in sayim.where(F.col("k").isin(uygun)).collect():
                    degerler.setdefault(int(x["k"]), []).append([x["d"], int(x["count"])])
        finally:
            sayim.unpersist()
        for i, ad in grup:
            h = hamlar[ad]
            if i in sayilar:
                h["tekil"], h["tekil_yaklasik"] = sayilar[i], False     # kesin
            if i in degerler:
                h["sayim"] = degerler[i]
    return {"satir": satir, "sira": [ad for ad, _t in alanlar], "hamlar": hamlar}


# ===========================================================================
# DATAIKU RECIPE GIRISI
# ===========================================================================
def _istek():
    """Webapp'in isi baslatmadan once yazdigi proje degiskeni."""
    import dataiku
    try:
        ham = (dataiku.get_custom_variables() or {}).get(ISTEK_DEGISKENI)
    except Exception:           # pylint: disable=broad-except
        return {}
    if isinstance(ham, dict):
        return ham
    try:
        return json.loads(ham) if ham else {}
    except Exception:           # pylint: disable=broad-except
        return {}


def sonuc_yolu(veri_seti):
    return "/%s/%s" % (veri_seti, OZET_DOSYA)


def hata_yolu(veri_seti):
    """Recipe'in Python kodu hata verirse traceback'i buraya yazar (webapp nedeni Dataiku gunlugune bagli kalmadan okur)."""
    return "/%s/ozet_hata.json" % veri_seti


def recete_calistir():
    """PySpark recipe'inin tek satiri. Girdi: ozeti cikarilacak veri seti. Cikti: AMP_OZET klasoru
    (sonuc /<veri_seti>/ozet.json'a yazilir)."""
    import dataiku
    from dataiku import recipe
    from dataiku import spark as dkuspark
    from pyspark import SparkContext
    from pyspark.sql import SQLContext

    girdiler = recipe.get_input_names_for_role("main")
    ciktilar = recipe.get_output_names_for_role("main")
    if len(girdiler) != 1 or len(ciktilar) != 1:
        raise RuntimeError("AMP kolon özeti recipe'inin tek girdisi (veri seti) ve tek çıktısı (AMP_OZET klasörü) olmalı.")
    tam_ad = girdiler[0]
    kisa_ad = tam_ad.split(".")[-1]
    klasor = dataiku.Folder(ciktilar[0].split(".")[-1])
    # Webapp veri setini kendi projesindeyse kisa adla, baska projedeyse tam adla ister; ikisi de ayni veri setidir.
    istek = _istek()
    eslesir = istek.get("veri_seti") in (tam_ad, kisa_ad)
    veri_ad = istek["veri_seti"] if eslesir else kisa_ad
    baslangic = datetime.datetime.now().isoformat()
    asama = "Spark oturumu açılıyor"
    try:
        sc = SparkContext.getOrCreate()
        sql = SQLContext(sc)
        asama = "veri seti Spark tablosu olarak okunuyor"
        df = dkuspark.get_dataframe(sql, dataiku.Dataset(tam_ad))
        asama = "özet hesaplanıyor"
        sonuc = spark_ozet(df, int(istek.get("kategori_tekil") or 250), istek.get("kisisel") or ())
    except Exception:           # pylint: disable=broad-except
        # HATA KAYDI: hangi asamada, hangi hatayla. Webapp bunu okuyup kullaniciya gosterir.
        import traceback
        try:
            klasor.upload_stream(hata_yolu(veri_ad), json.dumps(
                {"kosu_id": istek.get("kosu_id") if eslesir else None, "asama": asama, "hata": traceback.format_exc()[-4000:],
                 "zaman": datetime.datetime.now().isoformat()}, ensure_ascii=False).encode("utf-8"))
        except Exception:       # pylint: disable=broad-except
            pass
        raise
    sonuc.update({"kosu_id": istek.get("kosu_id") if eslesir else None, "_baslangic": baslangic,
                  "_bitis": datetime.datetime.now().isoformat()})
    klasor.upload_stream(sonuc_yolu(veri_ad), json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
