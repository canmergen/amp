# -*- coding: utf-8 -*-
"""fe_agent/ornek_spark.py - ORNEKLEMIN FIZIKSEL VERI SETI (Dataiku PySpark recipe'i).

Kolon ozeti cok buyuk tabloda bir ORNEKLEM secer (fe_agent/ozet_spark.py: donem ve segment kolonlarina gore, dosya
duzeyinde). Bu recipe AYNI dosyalari okuyup Dataiku veri seti olarak yazar: orneklem fiziksel bir tablo olur ve
sonraki adimlar onunla calisabilir. Cikti veri seti, girdinin BAGLANTISINDA kurulur (girdi nesne deposundaysa cikti
da oradadir).

Istek (proje degiskeni ISTEK_DEGISKENI): {"kosu_id", "cikti", "dosyalar": [orneklemin dosyalari]}.
Sonuc (sonuc klasoru, SONUC_DOSYA): {"kosu_id", "satir", "kolon", "dosya"} ya da {"hata"}.
Satir sayisi yazilan veri setinden SAYILIR.
"""
import datetime
import json

ISTEK_DEGISKENI = "amp_ornek_istek"
SONUC_DOSYA = "/sonuc.json"


def oku(sql, df, dosyalar):
    """Orneklemin dosyalarindan DataFrame; kolonlar veri setininkiyle AYNI adlarla ve sirayla."""
    parca = sql.read.parquet(*dosyalar)
    dosya_kolon = dict((c.lower(), c) for c in parca.columns)
    eksik = [c for c in df.columns if c.lower() not in dosya_kolon]
    if eksik:
        raise RuntimeError("Veri setinin şu kolonları dosyalarda yok: %s" % ", ".join(eksik[:10]))
    return parca.select(*[parca[dosya_kolon[c.lower()]].alias(c) for c in df.columns])


def recete_calistir():
    """PySpark recipe'inin tek satiri. Girdi: kaynak veri seti. Ciktilar: orneklem veri seti ve sonuc klasoru."""
    import dataiku
    from dataiku import recipe
    from dataiku import spark as dkuspark
    from pyspark import SparkContext
    from pyspark.sql import SQLContext

    girdiler = recipe.get_input_names_for_role("main")
    ciktilar = recipe.get_output_names_for_role("main")
    kisa = lambda ad: str(ad).split(".")[-1]         # noqa: E731
    veri_cikti = [c for c in ciktilar if not kisa(c).upper().endswith("_SONUC")]
    klasor_cikti = [c for c in ciktilar if c not in veri_cikti]
    if len(girdiler) != 1 or len(veri_cikti) != 1 or len(klasor_cikti) != 1:
        raise RuntimeError("Örneklem recipe'inin tek girdisi, bir çıktı veri seti ve bir sonuç klasörü olmalı.")
    klasor = dataiku.Folder(kisa(klasor_cikti[0]))
    try:
        istek = json.loads(dataiku.get_custom_variables().get(ISTEK_DEGISKENI) or "{}")
    except Exception:           # pylint: disable=broad-except
        istek = {}
    sonuc = {"kosu_id": istek.get("kosu_id"), "_baslangic": datetime.datetime.now().isoformat()}
    try:
        dosyalar = [str(d) for d in (istek.get("dosyalar") or []) if d]
        if kisa(istek.get("cikti") or "") != kisa(veri_cikti[0]) or not dosyalar:
            raise RuntimeError("Bu recipe için bekleyen bir örneklem isteği yok; örneklem veri setini Kaynak Tablolar sayfasından oluşturun.")
        sql = SQLContext(SparkContext.getOrCreate())
        df = dkuspark.get_dataframe(sql, dataiku.Dataset(girdiler[0]))
        if istek.get("kolonlar"):       # kolon secimi: orneklem veri seti yalniz calisilan kolonlarla yazilir
            kalan = set(str(k).lower() for k in istek["kolonlar"])
            df = df.select(*[df[c] for c in df.columns if c.lower() in kalan])
        dkuspark.write_with_schema(dataiku.Dataset(veri_cikti[0]), oku(sql, df, dosyalar))
        yazilan = dkuspark.get_dataframe(sql, dataiku.Dataset(veri_cikti[0]))
        sonuc.update({"satir": int(yazilan.count()), "kolon": len(yazilan.columns), "dosya": len(dosyalar)})
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = str(e)[:500]
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc["_bitis"] = datetime.datetime.now().isoformat()
    klasor.upload_stream(SONUC_DOSYA, json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])
