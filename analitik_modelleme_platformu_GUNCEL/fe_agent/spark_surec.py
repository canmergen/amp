# -*- coding: utf-8 -*-
"""fe_agent/spark_surec.py - Spark'i WEBAPP SURECININ ICINDEN calistirma.

NEDEN
  Spark ile hesap Dataiku'da bir IS (job) olarak calistirilinca proje ekibine
  bildirim gider. Burada Spark oturumu webapp'in kendi surecinde acilir:
  Dataiku isi ACILMAZ, recipe ve cikti klasoru gerekmez, degerler dogrudan
  (dosya yoklamadan) gelir.

NASIL
  oturum()  : surecte TEK Spark oturumu (yeniden kullanilir). pyspark surecin
              yolunda yoksa SPARK_HOME altindan eklenir.
  tablo()   : veri seti Spark tablosu olarak. Once Dataiku'nun kendi
              okuyucusu (dataiku.spark.get_dataframe); olmazsa veri setinin
              parquet dosya yolu dogrudan okunur.
  durdur()  : oturumda calisan Spark hesaplarini iptal eder («Durdur»).

HATA
  Her asamanin hatasi SurecHatasi olarak, ASAMASIYLA ve ortam bilgisiyle
  (ortam) firlatilir; ekranda tamami gorunur. Bu yol basarisiz olursa Dataiku
  isi KENDILIGINDEN acilmaz (bildirim gitmesin); kullanici isterse acar.

GUVENLIK
  Ortam bilgisinde gizli deger YAZILMAZ: PYSPARK_SUBMIT_ARGS'in yalniz var
  olup olmadigi yazar (icinde erisim anahtari olabilir).
  Spark yalniz YEREL kipte acildiysa (kume yapilandirmasi yok) buyuk tablo
  hesaplanmaz: hesap webapp'in calistigi sunucunun islemcisini tuketirdi
  (ozet_spark.spark_ozet, yerel_en_cok).
"""

import glob
import os
import sys
import threading
import traceback

YEREL_EN_COK_SATIR = 50000000    # yerel kipte (kume yok) en cok bu kadar satirlik tablo hesaplanir
AYRINTI_EN_UZUN = 6000
_KILIT = threading.Lock()
_OTURUM = {}


class SurecHatasi(RuntimeError):
    """Spark webapp surecinde calistirilamadi. asama: hangi adimda; ayrinti: hatanin tamami ve ortam bilgisi."""

    def __init__(self, asama, hata, iz=""):
        satirlar = [x.strip() for x in str(hata).splitlines() if x.strip()]
        self.asama = str(asama)
        self.kisa = "Spark webapp içinde çalıştırılamadı (aşama: %s): %s" % (asama, (satirlar[-1] if satirlar else hata.__class__.__name__)[:300])
        self.ayrinti = ("Aşama: %s\n\n%s\n\nOrtam: %s" % (asama, (iz or str(hata)).strip()[-4000:], ortam()))[:AYRINTI_EN_UZUN]
        RuntimeError.__init__(self, self.kisa)


def ortam():
    """Tani icin ortam bilgisi (tek satir). Gizli deger yazilmaz."""
    parca = ["Python %s" % sys.version.split()[0]]
    try:
        import pyspark
        parca.append("pyspark %s" % getattr(pyspark, "__version__", "?"))
    except Exception:           # pylint: disable=broad-except
        parca.append("pyspark sürecin yolunda yok")
    for ad in ("SPARK_HOME", "HADOOP_CONF_DIR", "MASTER"):
        parca.append("%s: %s" % (ad, os.environ.get(ad) or "tanımlı değil"))
    parca.append("PYSPARK_SUBMIT_ARGS: %s" % ("tanımlı" if os.environ.get("PYSPARK_SUBMIT_ARGS") else "tanımlı değil"))
    return "; ".join(parca)


def _pyspark():
    """pyspark'i yukler; surecin yolunda yoksa SPARK_HOME altindan ekler."""
    try:
        import pyspark
        return pyspark
    except ImportError:
        ev = os.environ.get("SPARK_HOME") or ""
        yol = os.path.join(ev, "python")
        if not ev or not os.path.isdir(yol):
            raise ImportError("pyspark bulunamadı: webapp sürecinin Python ortamında pyspark kurulu değil ve SPARK_HOME tanımlı değil")
        sys.path.insert(0, yol)
        for z in sorted(glob.glob(os.path.join(yol, "lib", "py4j-*.zip"))):
            sys.path.insert(0, z)
        import pyspark
        return pyspark


def oturum():
    """(SparkContext, SQLContext): surecte TEK oturum; yeniden kullanilir, durmussa yeniden acilir."""
    with _KILIT:
        sc = _OTURUM.get("sc")
        if sc is not None and getattr(sc, "_jsc", None) is not None:
            return sc, _OTURUM["sql"]
        _pyspark()
        from pyspark import SparkContext
        from pyspark.sql import SQLContext
        sc = SparkContext.getOrCreate()
        sql = SQLContext(sc)
        _OTURUM.update(sc=sc, sql=sql)
        return sc, sql


def dosya_yolu(ad):
    """Veri setinin parquet dosyalarinin Spark'in okuyabilecegi yolu; bulunamazsa / parquet degilse None."""
    import dataiku
    ds = dataiku.Dataset(ad)
    ayar = ds.get_config() or {}
    if str(ayar.get("formatType") or "").lower() != "parquet":
        return None
    p = ayar.get("params") or {}
    bilgi = (ds.get_location_info() or {}).get("info") or {}
    yol = str(bilgi.get("path") or "")
    if "://" in yol:
        return yol.replace("s3://", "s3a://", 1) if yol.startswith("s3://") else yol
    kova = bilgi.get("bucket") or p.get("bucket")
    if str(ayar.get("type") or "") == "S3" and kova:
        return "s3a://%s/%s" % (kova, (yol or str(p.get("path") or "")).lstrip("/"))
    return yol or None


def tablo(sql, ad):
    """Veri seti Spark tablosu olarak: (DataFrame, okuyucu). okuyucu "dataiku" (Dataiku'nun kendi okuyucusu) ya da
    "dosya" (parquet dosya yolu dogrudan). Ikisi de olmazsa ikisinin hatasiyla RuntimeError."""
    hatalar = []
    try:
        import dataiku
        from dataiku import spark as dkuspark
        return dkuspark.get_dataframe(sql, dataiku.Dataset(ad)), "dataiku"
    except Exception:           # pylint: disable=broad-except
        hatalar.append("Dataiku okuyucusu:\n%s" % traceback.format_exc()[-1500:])
    try:
        yol = dosya_yolu(ad)
        if not yol:
            raise RuntimeError("veri setinin parquet dosya yolu bulunamadı (parquet değil ya da yeri okunamadı)")
        return sql.read.parquet(yol), "dosya"
    except Exception:           # pylint: disable=broad-except
        hatalar.append("Dosya yolundan okuma:\n%s" % traceback.format_exc()[-1500:])
    raise RuntimeError("\n\n".join(hatalar))


def durdur():
    """Oturumda calisan Spark hesaplarini iptal eder (oturum acik kalir)."""
    sc = _OTURUM.get("sc")
    if sc is not None:
        try:
            sc.cancelAllJobs()
        except Exception:       # pylint: disable=broad-except
            pass
