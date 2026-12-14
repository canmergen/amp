# -*- coding: utf-8 -*-
"""BAZ TABLO TARIFINI SPARK'TA CALISTIRAN RECIPE (kendi basina calisir: pyspark, json, dataiku).

Tarif (fe_agent/baz_tarif.py) kaynak tablolardan baz tabloya giden yolun TEK SORGUSUDUR. Kaynaklar Dataiku veri
setiyse sorgu Spark SQL olarak yazilir: her kaynak tablo bir GORUNUM adiyla (T0, T1, ...) kaydedilir, sorgu o
gorunumler uzerinde calisir ve sonuc cikti veri setine yazilir. Hesap tablolarin TAMAMINDA, Spark'ta yapilir;
webapp'e satir cekilmez.

Recipe YENIDEN CALISTIRILABILIR: calistigi tarifi kendi sonuc klasorune (tarif.json) yazar. Webapp'ten gelen istek
bu recipe'in ciktisi icin degilse (Flow'dan elle calistirma, baska calismanin istegi) klasordeki tarif kullanilir.
"""
import datetime
import json

ISTEK_DEGISKENI = "amp_tarif_istek"
SONUC_DOSYA = "/sonuc.json"
TARIF_DOSYA = "/tarif.json"


def calistir(sql, gorunumler, sorgu):
    """gorunumler: {gorunum adi: Spark DataFrame}. Doner: sorgunun sonucu (Spark DataFrame)."""
    for ad, df in gorunumler.items():
        df.createOrReplaceTempView(ad)
    return sql.sql(sorgu)


def tekil_say(df, kimlik):
    """Tablonun TAMAMINDA tekil kimlik sayisi (kimlik kolonlarinin farkli birlesimi; bos deger de bir degerdir).
    Kimlik verilmediyse ya da kolonlarindan biri tabloda yoksa None."""
    kimlik = list(kimlik or [])
    if not kimlik or any(k not in df.columns for k in kimlik):
        return None
    return int(df.select(*kimlik).distinct().count())


def _json_oku(klasor, yol):
    try:
        with klasor.get_download_stream(yol) as akis:
            return json.loads(akis.read().decode("utf-8"))
    except Exception:           # pylint: disable=broad-except
        return None


def recete_calistir():
    """PySpark recipe'inin tek satiri. Girdiler: kaynak veri setleri. Ciktilar: baz veri seti ve sonuc klasoru."""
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
    if not girdiler or len(veri_cikti) != 1 or len(klasor_cikti) != 1:
        raise RuntimeError("Baz tablo recipe'inin en az bir girdisi, bir çıktı veri seti ve bir sonuç klasörü olmalı.")
    klasor = dataiku.Folder(kisa(klasor_cikti[0]))
    try:
        istek = json.loads(dataiku.get_custom_variables().get(ISTEK_DEGISKENI) or "{}")
    except Exception:           # pylint: disable=broad-except
        istek = {}
    # istek bu recipe'in ciktisi icin mi? Degilse (elle calistirma) klasorde sakli tarif kullanilir.
    if kisa(istek.get("cikti") or "") != kisa(veri_cikti[0]) or not istek.get("sorgu"):
        sakli = _json_oku(klasor, TARIF_DOSYA)
        if not isinstance(sakli, dict) or not sakli.get("sorgu"):
            raise RuntimeError("Bu recipe için saklı tarif yok; baz tabloyu Kaynak Tablolar sayfasından oluşturun.")
        istek = dict(sakli, kosu_id=None)
    sonuc = {"kosu_id": istek.get("kosu_id"), "_baslangic": datetime.datetime.now().isoformat()}
    sql = SQLContext(SparkContext.getOrCreate())
    gorunumler, eksik = {}, []
    for gorunum, tablo in (istek.get("gorunumler") or {}).items():
        es = [g for g in girdiler if g == tablo or kisa(g) == kisa(tablo)]
        if es:
            gorunumler[gorunum] = dkuspark.get_dataframe(sql, dataiku.Dataset(es[0]))
        else:
            eksik.append(str(tablo))
    if eksik:
        sonuc["hata"] = "Tarifteki şu tablolar recipe'in girdileri arasında yok: %s" % ", ".join(eksik)
    else:
        df = calistir(sql, gorunumler, istek["sorgu"])
        dkuspark.write_with_schema(dataiku.Dataset(veri_cikti[0]), df)
        yazilan = dkuspark.get_dataframe(sql, dataiku.Dataset(veri_cikti[0]))
        sonuc.update({"satir": int(yazilan.count()), "kolon": len(yazilan.columns)})
        # SON DENETIM (fe_agent/baz_denetim.py): tablonun TAMAMINDA tekil kimlik sayisi (satir sayisina esit olmali)
        try:
            tekil = tekil_say(yazilan, istek.get("kimlik"))
            if tekil is not None:
                sonuc["tekil"] = tekil
        except Exception:           # pylint: disable=broad-except
            pass                    # (denetim olcusu alinamadi; baz tablo yazildi)
        klasor.upload_stream(TARIF_DOSYA, json.dumps(
            {"cikti": kisa(veri_cikti[0]), "sorgu": istek["sorgu"], "gorunumler": istek.get("gorunumler") or {}, "kimlik": istek.get("kimlik") or []},
            ensure_ascii=False).encode("utf-8"))
    sonuc["_bitis"] = datetime.datetime.now().isoformat()
    klasor.upload_stream(SONUC_DOSYA, json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])
