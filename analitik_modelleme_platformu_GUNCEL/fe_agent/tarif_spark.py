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


def cekirdek_kisitla(df, okunan, kisitlar):
    """Kimlik bazli ORNEKLEMDEN kurulan baz tabloyu CEKIRDEK kimliklerle sinirlar.
    Kimlik bazli orneklem, secilen kimliklerin satirlarina ek olarak karsi taraflarin BASKA kimliklere ait satirlarini da
    tasir (AMP_ORNEK_ROL = "baglam"); o kimliklerin verisi eksiktir ve model gozlemi DEGILDIR. Baglam satirlar hesaba
    GIRER (karsi taraf duzeyindeki toplamalar icin gereklidir); yalniz SONUCTAN baglam kimliklerin satirlari atilir.
    okunan: {orneklem veri setinin adi: DataFrame}; kisitlar: [{"tablo", "kimlik": [kolonlar]}].
    Doner: (df, [{"tablo", "durum": "uygulandi" | "kolon_yok" | "rol_yok", "kimlik"}]). Kisit ancak kimlik kolonlarinin HEPSI
    sonucta AYNI adla varsa uygulanir (degerler metne cevrilip kirpilarak eslestirilir); yoksa sonuc oldugu gibi kalir
    ve durum bunu soyler (ekranda uyari olur)."""
    from pyspark.sql import functions as F
    from fe_agent import ornek_spark
    durumlar = []
    sonuc_ad = dict((c.lower(), c) for c in df.columns)
    for k in kisitlar or []:
        kimlik = [str(c) for c in k.get("kimlik") or []]
        kaynak = okunan.get(str(k.get("tablo")).split(".")[-1])
        if kaynak is None or ornek_spark.ROL_KOLONU not in kaynak.columns:
            durumlar.append({"tablo": k.get("tablo"), "durum": "rol_yok", "kimlik": kimlik})
            continue
        kaynak_ad = dict((c.lower(), c) for c in kaynak.columns)
        if not kimlik or any(c.lower() not in sonuc_ad or c.lower() not in kaynak_ad for c in kimlik):
            durumlar.append({"tablo": k.get("tablo"), "durum": "kolon_yok", "kimlik": kimlik})
            continue
        metin = lambda d_, ad_: F.trim(d_["`%s`" % ad_.replace("`", "``")].cast("string"))      # noqa: E731
        cek = kaynak.where(F.col(ornek_spark.ROL_KOLONU) == "cekirdek").select(
            *[metin(kaynak, kaynak_ad[c.lower()]).alias("ck%d__" % i) for i, c in enumerate(kimlik)]).distinct()
        kosul = None
        for i, c in enumerate(kimlik):
            p = metin(df, sonuc_ad[c.lower()]) == cek["ck%d__" % i]
            kosul = p if kosul is None else (kosul & p)
        df = df.join(cek, kosul, "left_semi")
        durumlar.append({"tablo": k.get("tablo"), "durum": "uygulandi", "kimlik": kimlik})
    return df, durumlar


def hazirla(df, hazirlik, digerler):
    """Gorunumun veri setini HAZIRLANMIS hale getirir (Kaynak Tablolar'daki hazirlik adimlari; ozet / sade / orneklem isleriyle
    AYNI sira): veri setinde olmayan yeni kolonlar eklenir (baska tablodan alinan kolonun tablosu digerler(ad) ile istenir),
    sonra on filtre uygulanir. hazirlik: {"turet", "filtre", "hazir"}; "hazir" (veri seti ORNEKLEM: yeni kolonlar ve filtre
    orada zaten uygulanmis) ise yalniz yeni kolonlarin veri setinde OLDUGU denetlenir."""
    turet = [t for t in (hazirlik or {}).get("turet") or [] if isinstance(t, dict) and t.get("ad")]
    filtre = [k for k in (hazirlik or {}).get("filtre") or [] if isinstance(k, dict)]
    var = set(c.lower() for c in df.columns)
    eksik = [t for t in turet if t["ad"].lower() not in var]
    if (hazirlik or {}).get("hazir"):
        if eksik:
            raise RuntimeError("Örneklem veri setinde şu yeni kolonlar yok: %s. Örneklem veri setini yeniden oluşturun."
                               % ", ".join(t["ad"] for t in eksik[:10]))
        return df
    from fe_agent import duzenleme, on_filtre
    if eksik:
        df = duzenleme.spark_uygula(df, eksik, digerler)
    kosul = on_filtre.spark_kosul(df, filtre) if filtre else None
    return df if kosul is None else df.where(kosul)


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
    try:
        istek = json.loads(dataiku.get_custom_variables().get(ISTEK_DEGISKENI) or "{}")
    except Exception:           # pylint: disable=broad-except
        istek = {}
    # (klasor ciktisi recipe'e KIMLIGIYLE gelir: veri seti istekteki ciktinin ADINDAN taninir, kalan cikti klasordur; istek
    #  baska bir cikti icinse / yoksa projenin veri seti listesinden ayrilir: spark_is.cikti_ayir)
    from fe_agent import spark_is
    veri_cikti, klasor_cikti = spark_is.cikti_ayir(ciktilar, istek.get("cikti"))
    if not girdiler or len(veri_cikti) != 1 or len(klasor_cikti) != 1:
        raise RuntimeError("Baz tablo recipe'inin en az bir girdisi, bir çıktı veri seti ve bir sonuç klasörü olmalı "
                           "(girdi %d; çıktılar: %s)." % (len(girdiler), ", ".join(kisa(c) for c in ciktilar) or "yok"))
    klasor = dataiku.Folder(kisa(klasor_cikti[0]))
    # istek bu recipe'in ciktisi icin mi? Degilse (elle calistirma) klasorde sakli tarif kullanilir.
    if kisa(istek.get("cikti") or "") != kisa(veri_cikti[0]) or not istek.get("sorgu"):
        sakli = _json_oku(klasor, TARIF_DOSYA)
        if not isinstance(sakli, dict) or not sakli.get("sorgu"):
            raise RuntimeError("Bu recipe için saklı tarif yok; baz tabloyu Kaynak Tablolar sayfasından oluşturun.")
        istek = dict(sakli, kosu_id=None)
    sonuc = {"kosu_id": istek.get("kosu_id"), "_baslangic": datetime.datetime.now().isoformat()}
    sql = SQLContext(SparkContext.getOrCreate())
    gorunumler, eksik, okunan_ = {}, [], {}

    def girdi_oku(tablo):
        """Recipe girdileri arasindan ADIYLA okunur (ayni veri seti bir kez); yoksa None."""
        es = [g for g in girdiler if g == tablo or kisa(g) == kisa(tablo)]
        if not es:
            return None
        if es[0] not in okunan_:
            okunan_[es[0]] = dkuspark.get_dataframe(sql, dataiku.Dataset(es[0]))
        return okunan_[es[0]]
    for gorunum, tablo in (istek.get("gorunumler") or {}).items():
        okunan = girdi_oku(tablo)
        if okunan is not None:
            gorunumler[gorunum] = okunan
        else:
            eksik.append(str(tablo))
    ham = dict(gorunumler)
    if eksik:
        sonuc["hata"] = "Tarifteki şu tablolar recipe'in girdileri arasında yok: %s" % ", ".join(eksik)
    else:
        # TABLO HAZIRLIGI: gorunum SQL'e hazirlanmis haliyle verilir (yeni kolonlar + on filtre). Cekirdek kisiti (asagida)
        # okunan veri setine bakar; hazirlik onu degistirmez. Uygulanamazsa (or. kolon alinan tabloda ayni anahtar birden cok
        # satirda; orneklemde yeni kolon yok) is NEDENIYLE durur: neden sonuc dosyasina yazilir.
        try:
            for gorunum, h in (istek.get("hazirlik") or {}).items():
                if gorunum in gorunumler:
                    gorunumler[gorunum] = hazirla(gorunumler[gorunum], h, girdi_oku)
        except RuntimeError as e:
            sonuc["hata"] = "Tablonun hazırlık adımları uygulanamadı: %s" % e
    if not sonuc.get("hata"):
        df = calistir(sql, gorunumler, istek["sorgu"])
        # CEKIRDEK KISITI: girdi KIMLIK BAZLI orneklemse sonuc yalniz CEKIRDEK kimliklerle sinirlanir (cekirdek_kisitla)
        if istek.get("cekirdek"):
            okunan = dict((kisa(str(t_)), d_) for d_, t_ in ((ham[g_], t2) for g_, t2 in (istek.get("gorunumler") or {}).items()))
            df, sonuc["cekirdek"] = cekirdek_kisitla(df, okunan, istek["cekirdek"])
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
            {"cikti": kisa(veri_cikti[0]), "sorgu": istek["sorgu"], "gorunumler": istek.get("gorunumler") or {}, "kimlik": istek.get("kimlik") or [],
             "hazirlik": istek.get("hazirlik") or {}},
            ensure_ascii=False).encode("utf-8"))
    sonuc["_bitis"] = datetime.datetime.now().isoformat()
    klasor.upload_stream(SONUC_DOSYA, json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])
