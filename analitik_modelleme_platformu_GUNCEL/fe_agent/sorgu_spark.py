# -*- coding: utf-8 -*-
"""fe_agent/sorgu_spark.py - Dataiku veri setleri uzerinde SALT OKUNUR sorgular, Spark SQL ile.

NE ICIN
  Denetim sayilari (satir, tekil anahtar, tekrar eden satir, ay ay dokum ...)
  sunucu tablolarinda veritabaninda, TABLONUN TAMAMINDAN hesaplaniyor; Dataiku
  veri setlerinde ise webapp yalniz ilk satirlari okuyabiliyordu. Bu is ayni
  SQL'i Spark SQL ile tablonun TAMAMINDA calistirir; sonuc satirlari kucuktur
  (toplamlar), bir klasore JSON olarak yazilir ve webapp oradan okur.

ISTEK (proje degiskeni amp_sorgu_istek)
  {"gorunumler": {gorunum adi: veri seti}, "sorgular": {ad: SQL}, "kosu_id"}
  Her sorgu yalniz SELECT olmalidir (calistir denetler); sonuc en cok
  SATIR_EN_COK satir tasir.

SONUC (AMP_SORGU klasoru, /sonuc.json)
  {"kosu_id", "sonuc": {ad: [[deger, ...], ...]}, "hata"}  (tarih / ondalik
  degerler metne cevrilir)
"""

import datetime
import json
import re

ISTEK_DEGISKENI = "amp_sorgu_istek"
SONUC_DOSYA = "/sonuc.json"
SATIR_EN_COK = 5000
_SELECT = re.compile(r"^\s*SELECT\b", re.I)
_YASAK = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|MERGE|REFRESH|MSCK|LOAD|SET)\b", re.I)


def _deger(v):
    """Sonuc hucresi -> JSON'a yazilabilir deger (sayi sayi kalir; tarih / ondalik metin olur)."""
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.isoformat()
    try:
        f = float(v)
        return int(f) if f == int(f) else f
    except Exception:           # pylint: disable=broad-except
        return str(v)


def calistir(sql, gorunumler, sorgular):
    """gorunumler: {gorunum adi: Spark DataFrame}; sorgular: {ad: SELECT ...}. Doner: {ad: [[deger, ...], ...]}.
    Yalniz SELECT calistirilir (baska bir sey yazan sorgu reddedilir)."""
    for ad, df in gorunumler.items():
        df.createOrReplaceTempView(ad)
    sonuc = {}
    for ad, sorgu in sorgular.items():
        if not _SELECT.match(str(sorgu)) or _YASAK.search(str(sorgu)) or ";" in str(sorgu):
            raise RuntimeError("«%s» sorgusu salt okunur bir SELECT değil; çalıştırılmadı." % ad)
        satirlar = sql.sql(sorgu).limit(SATIR_EN_COK).collect()
        sonuc[ad] = [[_deger(v) for v in s] for s in satirlar]
    return sonuc


def recete_calistir():
    """PySpark recipe'inin tek satiri. Girdiler: sorgulanan veri setleri. Cikti: AMP_SORGU klasoru."""
    import dataiku
    from dataiku import recipe
    from dataiku import spark as dkuspark
    from pyspark import SparkContext
    from pyspark.sql import SQLContext

    girdiler = recipe.get_input_names_for_role("main")
    ciktilar = recipe.get_output_names_for_role("main")
    kisa = lambda ad: str(ad).split(".")[-1]         # noqa: E731
    if not girdiler or len(ciktilar) != 1:
        raise RuntimeError("Sorgu recipe'inin en az bir girdisi ve tek çıktısı (AMP_SORGU klasörü) olmalı.")
    klasor = dataiku.Folder(kisa(ciktilar[0]))
    try:
        istek = json.loads(dataiku.get_custom_variables().get(ISTEK_DEGISKENI) or "{}")
    except Exception:           # pylint: disable=broad-except
        istek = {}
    sonuc = {"kosu_id": istek.get("kosu_id"), "_baslangic": datetime.datetime.now().isoformat()}
    try:
        if not istek.get("sorgular"):
            raise RuntimeError("Bu recipe için bekleyen bir sorgu yok; denetimi Kaynak Tablolar sayfasından başlatın.")
        sql = SQLContext(SparkContext.getOrCreate())
        gorunumler = {}
        for gorunum, tablo in (istek.get("gorunumler") or {}).items():
            es = [g for g in girdiler if g == tablo or kisa(g) == kisa(tablo)]
            if not es:
                raise RuntimeError("Sorgudaki «%s» tablosu recipe'in girdileri arasında yok." % tablo)
            gorunumler[gorunum] = dkuspark.get_dataframe(sql, dataiku.Dataset(es[0]))
        sonuc["sonuc"] = calistir(sql, gorunumler, istek["sorgular"])
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = str(e)[:500]
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc["_bitis"] = datetime.datetime.now().isoformat()
    klasor.upload_stream(SONUC_DOSYA, json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])
