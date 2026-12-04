# -*- coding: utf-8 -*-
"""fe_agent/spark_surec.py - Spark'i WEBAPP SURECININ ICINDEN calistirma.

NEDEN
  Spark ile hesap Dataiku'da bir IS (job) olarak calistirilinca proje ekibine
  bildirim gider. Burada Spark oturumu webapp'in kendi surecinde acilir:
  Dataiku isi ACILMAZ, recipe ve cikti klasoru gerekmez, degerler dogrudan
  (dosya yoklamadan) gelir.

NASIL
  oturum()  : surecte TEK Spark oturumu (yeniden kullanilir). pyspark surecin
              yolunda yoksa Spark'in kurulu oldugu dizinden eklenir (SPARK_HOME,
              DKU_SPARK_HOME, Dataiku'nun Spark ayar dosyasi: bin/env-spark.sh).
  tablo()   : veri seti Spark tablosu olarak. Once Dataiku'nun kendi
              okuyucusu (dataiku.spark.get_dataframe); olmazsa veri setinin
              parquet dosya yolu dogrudan okunur.
  durdur()  : oturumda calisan Spark hesaplarini iptal eder («Durdur»).

NE ZAMAN
  Yalniz Spark bu surecte acilabilir gorunuyorsa denenir (kullanilabilir).
  Webapp Spark kurulu olmayan bir konteynerde calisiyorsa (canlidaki durum:
  Kubernetes) bu yol hic denenmez; hesap dogrudan Dataiku isi olarak calisir.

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
import re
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


def _spark_ayari():
    """Dataiku'nun Spark ayar dosyasindan (<veri dizini>/bin/env-spark.sh) {ad: deger}; dosya yoksa / okunamazsa {}."""
    ayar = {}
    for kok in (os.environ.get("DIP_HOME"), os.environ.get("DKU_DIP_HOME")):
        yol = os.path.join(kok, "bin", "env-spark.sh") if kok else ""
        if not yol or not os.path.isfile(yol):
            continue
        try:
            with open(yol, "r") as f:
                for satir in f:
                    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$", satir.strip())
                    if m:
                        ayar[m.group(1)] = m.group(2).strip().strip("'\"")
        except Exception:       # pylint: disable=broad-except
            pass
        break
    return ayar


def konteynerde():
    """Webapp sureci bir konteynerde (Kubernetes) mi calisiyor."""
    return bool(os.environ.get("DKU_CONTAINER_EXEC") or os.environ.get("KUBERNETES_SERVICE_HOST") or os.environ.get("KUBERNETES_PORT"))


def _spark_evi():
    """Spark'in kurulu oldugu dizin: ortam degiskenleri, sonra Dataiku'nun Spark ayar dosyasi; bulunamazsa ""."""
    ayar = _spark_ayari()
    for ev in (os.environ.get("SPARK_HOME"), os.environ.get("DKU_SPARK_HOME"), ayar.get("SPARK_HOME"), ayar.get("DKU_SPARK_HOME")):
        if ev and os.path.isdir(os.path.join(ev, "python")):
            return ev
    return ""


def ortam():
    """Tani icin ortam bilgisi (tek satir). Gizli deger yazilmaz: ortam degiskenlerinin yalniz ADLARI ve dizin yollari."""
    parca = ["Python %s" % sys.version.split()[0]]
    try:
        import pyspark
        parca.append("pyspark %s" % getattr(pyspark, "__version__", "?"))
    except Exception:           # pylint: disable=broad-except
        parca.append("pyspark sürecin yolunda yok")
    for ad in ("SPARK_HOME", "DKU_SPARK_HOME", "HADOOP_CONF_DIR", "DIP_HOME", "DKUINSTALLDIR"):
        parca.append("%s: %s" % (ad, os.environ.get(ad) or "tanımlı değil"))
    for ad in ("PYSPARK_SUBMIT_ARGS", "DKU_PYSPARK_PYTHONPATH"):
        parca.append("%s: %s" % (ad, "tanımlı" if os.environ.get(ad) else "tanımlı değil"))
    ayar = _spark_ayari()
    parca.append("Dataiku Spark ayar dosyası: %s" % (("var (%s)" % ", ".join(sorted(ayar)[:12])) if ayar else "bulunamadı"))
    adlar = sorted(a for a in os.environ if "SPARK" in a.upper() or "CONTAINER" in a.upper() or "KUBERNETES" in a.upper())
    parca.append("Spark / konteyner ile ilgili ortam değişkenleri (yalnız adları): %s" % (", ".join(adlar[:25]) or "yok"))
    return "; ".join(parca)


def _pyspark_yollari():
    """(Spark'in kurulu oldugu dizin, pyspark'in VAR OLAN yollari): surecin yolunda pyspark yoksa bunlardan yuklenir."""
    ev = _spark_evi()
    yollar = [y for y in str(os.environ.get("DKU_PYSPARK_PYTHONPATH") or _spark_ayari().get("DKU_PYSPARK_PYTHONPATH") or "").split(os.pathsep) if y]
    if ev:
        yollar += [os.path.join(ev, "python")] + sorted(glob.glob(os.path.join(ev, "python", "lib", "py4j-*.zip")))
    return ev, [y for y in yollar if os.path.exists(y)]


def kullanilabilir():
    """Spark webapp surecinde ACILABILIR GIBI mi (hizli denetim; oturum acmaz): pyspark surecin yolunda ya da Spark
    bu makinede / konteynerde kurulu. Degilse (ornegin webapp Spark kurulu olmayan bir konteynerde calisiyorsa) bu yol
    hic denenmez, hesap dogrudan Dataiku isi olarak calisir."""
    try:
        import pyspark      # noqa: F401  pylint: disable=unused-import
        return True
    except Exception:       # pylint: disable=broad-except
        return bool(_pyspark_yollari()[1])


def _pyspark():
    """pyspark'i yukler. Surecin yolunda yoksa sirayla: Dataiku'nun pyspark yolu (DKU_PYSPARK_PYTHONPATH: ortamdan ya
    da Spark ayar dosyasindan), Spark'in kurulu oldugu dizin (SPARK_HOME / DKU_SPARK_HOME). Spark'in baslatilabilmesi
    icin SPARK_HOME tanimli degilse bulunan dizine ayarlanir."""
    try:
        import pyspark
        return pyspark
    except ImportError:
        pass
    ev, yollar = _pyspark_yollari()
    if not yollar:
        if konteynerde():
            # Dataiku'nun Spark dizini ortam degiskeninde yazar ama konteynerin icinde o dizin YOKTUR
            raise ImportError("webapp bir konteynerde (Kubernetes) çalışıyor ve bu konteynerde Spark kurulu değil; Spark webapp "
                              "içinden çalıştırılamaz")
        raise ImportError("pyspark bulunamadı: webapp sürecinin Python ortamında pyspark kurulu değil ve Spark'ın kurulu olduğu "
                          "dizin bulunamadı (SPARK_HOME, DKU_SPARK_HOME ve Dataiku'nun Spark ayar dosyası arandı)")
    for y in reversed(yollar):
        if y not in sys.path:
            sys.path.insert(0, y)
    if ev and not os.environ.get("SPARK_HOME"):
        os.environ["SPARK_HOME"] = ev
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
