# -*- coding: utf-8 -*-
"""Adim basina sayim: GERCEK Spark ile, adimlari sirayla GERCEKTEN uygulayan (inner join + where) hesapla ve pandas ile karsilastirir."""
import os, tempfile
import random, sys, json
from pyspark.sql import SparkSession
from fe_agent import adim_sayim, duzenleme, hazirlik, on_filtre
import pandas as pd

spark = SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "4").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
random.seed(7)
N = 6000
ana = pd.DataFrame({
    "MUSTERI": [random.choice([None] + list(range(1, 900))) for _ in range(N)],
    "DONEM": [random.choice([202401, 202402, 202403, 202404, None]) for _ in range(N)],
    "TUTAR": [random.choice([None, 0.0, 5.5, 120.0, 990.0, 15000.0]) for _ in range(N)],
    "KANAL": [random.choice(["A", "B", "C", None]) for _ in range(N)],
})
ana["MUSTERI"] = ana["MUSTERI"].astype("Int64"); ana["DONEM"] = ana["DONEM"].astype("Int64")
kitle = pd.DataFrame({"MUSTERI_NO": [str(i) for i in range(1, 900, 3)]})          # (anahtar METIN: tip farki)
kitle["SEGMENT"] = [random.choice(["X", "Y", "Z"]) for _ in range(len(kitle))]
hedef = pd.DataFrame([(m, d, random.choice([0, 0, 0, 1])) for m in range(1, 900, 2) for d in (202401, 202402, 202403)], columns=["M", "D", "HEDEF"])
S = lambda p: spark.createDataFrame(p.astype(object).where(p.notna(), None))       # noqa: E731
from pyspark.sql import types as T
sdf = spark.createDataFrame([tuple(None if pd.isna(v) else (int(v) if c in ("MUSTERI", "DONEM") else v) for c, v in zip(ana.columns, r)) for r in ana.itertuples(index=False)],
                            T.StructType([T.StructField("MUSTERI", T.LongType()), T.StructField("DONEM", T.LongType()), T.StructField("TUTAR", T.DoubleType()), T.StructField("KANAL", T.StringType())]))
skitle = spark.createDataFrame(kitle)
shedef = spark.createDataFrame(hedef)
DIGER = {"P.KITLE": skitle, "P.HEDEF": shedef}
PDIGER = {"P.KITLE": kitle, "P.HEDEF": hedef}
TUR = {"MUSTERI": "tam sayı", "DONEM": "tam sayı", "TUTAR": "ondalıklı", "KANAL": "metin"}
TABLOLAR = {"P.KITLE": {"kolonlar": list(kitle.columns), "tur": {"MUSTERI_NO": "metin", "SEGMENT": "metin"}},
            "P.HEDEF": {"kolonlar": list(hedef.columns), "tur": {"M": "tam sayı", "D": "tam sayı", "HEDEF": "tam sayı"}}}
F_DONEM = {"tur": "filtre", "kosullar": [{"kolon": "DONEM", "islem": "buyuk_esit", "deger": "202402"}]}
F_TUTAR = {"tur": "filtre", "kosullar": [{"kolon": "TUTAR", "islem": "buyuk", "deger": "0"}, {"kolon": "KANAL", "islem": "haric", "degerler": ["C"]}]}
E_KITLE_IC = {"tur": "ekle", "tablo": "P.KITLE", "anahtar": [["MUSTERI", "MUSTERI_NO"]], "kolonlar": [{"kolon": "SEGMENT", "ad": "SEGMENT"}], "yalniz_eslesen": True}
E_KITLE_SOL = dict(E_KITLE_IC); E_KITLE_SOL.pop("yalniz_eslesen")
E_HEDEF_SOL = {"tur": "ekle", "tablo": "P.HEDEF", "anahtar": [["MUSTERI", "M"], ["DONEM", "D"]], "kolonlar": [{"kolon": "HEDEF", "ad": "HEDEF"}]}
E_HEDEF_IC = dict(E_HEDEF_SOL, yalniz_eslesen=True)
F_SEG = {"tur": "filtre", "kosullar": [{"kolon": "SEGMENT", "islem": "biri", "degerler": ["X", "Y"]}]}
F_HEDEF = {"tur": "filtre", "kosullar": [{"kolon": "HEDEF", "islem": "dolu"}]}
K_AY = {"tur": "kolon", "tanim": {"ad": "BUYUK", "tur": "kural", "kurallar": [{"etiket": "EVET", "kosullar": [{"kolon": "TUTAR", "islem": "buyuk", "deger": "500"}]}], "diger": "HAYIR"}}
F_BUYUK = {"tur": "filtre", "kosullar": [{"kolon": "BUYUK", "islem": "esit", "deger": "EVET"}]}
SENARYO = {
    "filtre, ic birlestirme, alinan kolona filtre": [F_DONEM, E_KITLE_IC, F_SEG],
    "ic birlestirme, filtre": [E_KITLE_IC, F_DONEM],
    "ic birlestirme, yeni kolon, yeni kolona filtre, filtre": [E_KITLE_IC, K_AY, F_BUYUK, F_DONEM],
    "sol birlestirme (sonra bakiliyor), alinan kolona filtre, filtre": [E_HEDEF_SOL, F_HEDEF, F_TUTAR],
    "sol birlestirme (bakilmiyor), iki filtre": [E_KITLE_SOL, F_DONEM, F_TUTAR],
    "iki ic birlestirme (iki kolonlu anahtar) ve filtre": [E_KITLE_IC, E_HEDEF_IC, F_TUTAR],
    "uc filtre": [F_DONEM, F_TUTAR, {"tur": "filtre", "kosullar": [{"kolon": "MUSTERI", "islem": "kucuk", "deger": "500"}]}],
}
hata = 0
def denetle(ad, kosul, ek=""):
    global hata
    print(("  GECTI  " if kosul else "  KALDI  ") + ad + ((" · " + ek) if ek else ""))
    hata += 0 if kosul else 1

for ad, ham in SENARYO.items():
    sira = hazirlik.dogrula(ham, TUR, list(ana.columns), tablolar=TABLOLAR)
    print(ad)
    sayilan = adim_sayim.spark_say(sdf, sira, DIGER)
    # 1) GERCEK uygulama, adim adim (inner join + where), Spark
    d, gercek = sdf, [sdf.count()]
    for a in sira:
        if a["tur"] == "kolon":
            d = duzenleme.spark_uygula(d, [a["tanim"]], DIGER)
        elif a["tur"] == "ekle":
            d = duzenleme.spark_uygula(d, hazirlik.ekle_tanimlari(a), DIGER)
        else:
            d = d.where(on_filtre.spark_kosul(d, a["kosullar"]))
        if adim_sayim.cikaran_mi(a):
            gercek.append(d.count())
    denetle("adim adim gercek uygulamayla ayni", sayilan == gercek, "%s / %s" % (sayilan, gercek))
    # 2) isin yolu: butun yeni kolonlar, sonra TEK birlesik filtre
    j = duzenleme.spark_uygula(sdf, hazirlik.turetler(sira), DIGER)
    k = on_filtre.spark_kosul(j, hazirlik.filtre(sira))
    yazilan = (j.where(k) if k is not None else j).count()
    denetle("son sayi isin yazdigi satirla ayni", sayilan[-1] == yazilan, "%d / %d" % (sayilan[-1], yazilan))
    # 3) pandas (bagimsiz uygulama)
    p, pgercek = ana.copy(), [len(ana)]
    for a in sira:
        if a["tur"] == "kolon":
            p = duzenleme.pandas_uygula(p, [a["tanim"]], PDIGER)
        elif a["tur"] == "ekle":
            p = duzenleme.pandas_uygula(p, hazirlik.ekle_tanimlari(a), PDIGER)
        else:
            p = p[on_filtre.pandas_maske(p, a["kosullar"])]
        if adim_sayim.cikaran_mi(a):
            pgercek.append(len(p))
    denetle("pandas ile ayni", sayilan == pgercek, "%s" % pgercek)
    denetle("her adimda satir cikmis (sinama anlamli)", all(a > b for a, b in zip(sayilan, sayilan[1:])))
    deger = adim_sayim.degerlendir(sayilan, yazilan)
    denetle("degerlendirme kabul etti", deger["kaynak"] == N and deger["kalan"] == sayilan[1:])

# sol birlestirme bakilmiyorsa sayim planinda birlestirme OLMAMALI
sira = hazirlik.dogrula(SENARYO["sol birlestirme (bakilmiyor), iki filtre"], TUR, list(ana.columns), tablolar=TABLOLAR)
import io, contextlib
def plan(sira):
    # (spark_say toplamayi calistirir; plani gormek icin ayni kurulum, toplama oncesi)
    from pyspark.sql import functions as F
    kayit = []
    asil = type(sdf).agg
    def sahte(self, *a, **k):
        r = asil(self, *a, **k); kayit.append(r._jdf.queryExecution().optimizedPlan().toString()); return r
    type(sdf).agg = sahte
    try:
        adim_sayim.spark_say(sdf, sira, DIGER)
    finally:
        type(sdf).agg = asil
    return kayit[-1]
pl = plan(sira)
denetle("bakilmayan sol birlestirme sayimda yapilmiyor", "Join" not in pl)
pl2 = plan(hazirlik.dogrula(SENARYO["sol birlestirme (sonra bakiliyor), alinan kolona filtre, filtre"], TUR, list(ana.columns), tablolar=TABLOLAR))
denetle("bakilan sol birlestirme sayimda yapiliyor", "Join" in pl2)
# (kolon budama dosyadan okurken gorulur: kaynak parquet'e yazilir, sayimin FIZIKSEL planinda okunan sema denetlenir)
import shutil, re as _re
PQ_YOLU = os.path.join(os.environ.get("AMP_TEST_CIKTI") or tempfile.gettempdir(), "sayim_pq")
shutil.rmtree(PQ_YOLU, ignore_errors=True)
sdf.write.parquet(PQ_YOLU)
pq = spark.read.parquet(PQ_YOLU)
kayit = []
asil_agg = type(pq).agg
def sahte_agg(self, *a, **k):
    r = asil_agg(self, *a, **k); kayit.append(r._jdf.queryExecution().executedPlan().toString()); return r
type(pq).agg = sahte_agg
try:
    pqs = adim_sayim.spark_say(pq, hazirlik.dogrula([F_DONEM, E_KITLE_IC], TUR, list(ana.columns), tablolar=TABLOLAR), DIGER)
finally:
    type(pq).agg = asil_agg
okunan = _re.findall(r"ReadSchema: struct<([^>]*)>", kayit[-1])
denetle("sayim yalniz gereken kolonlari okuyor (anahtar ve filtre kolonu)", len(okunan) >= 1 and sorted(x.split(":")[0] for x in okunan[0].split(",")) == ["DONEM", "MUSTERI"], str(okunan))
denetle("dosyadan okunan kaynakta da ayni sayilar", pqs == adim_sayim.spark_say(sdf, hazirlik.dogrula([F_DONEM, E_KITLE_IC], TUR, list(ana.columns), tablolar=TABLOLAR), DIGER), str(pqs))
# birlestirme kararlari isin kaydina karismaz
once = len(duzenleme.EKLE_KARARLAR)
adim_sayim.spark_say(sdf, hazirlik.dogrula(SENARYO["ic birlestirme, filtre"], TUR, list(ana.columns), tablolar=TABLOLAR), DIGER)
denetle("sayimin birlestirme karari kayda karismiyor", len(duzenleme.EKLE_KARARLAR) == once)
# oteki tablo bellege sigmiyorsa sayim yapilmaz (yayinlama kapali sayilir)
asil = duzenleme._ekle_yayin_elle
duzenleme._ekle_yayin_elle = lambda: 0
try:
    r = adim_sayim.is_sayimi(sdf, hazirlik.dogrula(SENARYO["ic birlestirme, filtre"], TUR, list(ana.columns), tablolar=TABLOLAR), DIGER,
                             hazirlik.turetler(hazirlik.dogrula(SENARYO["ic birlestirme, filtre"], TUR, list(ana.columns), tablolar=TABLOLAR)), F_DONEM["kosullar"] and hazirlik.filtre(hazirlik.dogrula(SENARYO["ic birlestirme, filtre"], TUR, list(ana.columns), tablolar=TABLOLAR)), 1)
finally:
    duzenleme._ekle_yayin_elle = asil
denetle("bellege sigmayan oteki tabloda sayim yapilmiyor, nedeni yaziyor", "kalan" not in r and "sığmadığı" in r.get("neden", ""), r.get("neden", ""))
# is_sayimi: tam yol + cift dikis + tekrar
sira = hazirlik.dogrula(SENARYO["filtre, ic birlestirme, alinan kolona filtre"], TUR, list(ana.columns), tablolar=TABLOLAR)
tu, fi = hazirlik.turetler(sira), hazirlik.filtre(sira)
j = duzenleme.spark_uygula(sdf, tu, DIGER); son = j.where(on_filtre.spark_kosul(j, fi))
r = adim_sayim.is_sayimi(sdf, sira, DIGER, tu, fi, son.count())
denetle("is_sayimi: sayilar ve sure donuyor", r.get("kaynak") == N and len(r.get("kalan") or []) == 3 and isinstance(r.get("sn"), int), json.dumps(r, ensure_ascii=False))
r = adim_sayim.is_sayimi(sdf, sira, DIGER, tu, fi, son.count() + 1)
denetle("yazilan satirla tutmayan sayim ATILIR", "kalan" not in r and "tutmadı" in r.get("neden", ""), r.get("neden", ""))
tek = son.dropDuplicates().count()
r = adim_sayim.is_sayimi(sdf, sira, DIGER, tu, fi, tek, tekrar=True)
denetle("«teki kalsin»: tekrar yuzunden cikan satir ayrica", r.get("tekrar_cikan") == son.count() - tek and r["tekrar_cikan"] > 0, str(r.get("tekrar_cikan")))
r = adim_sayim.is_sayimi(sdf, sira, DIGER, tu, fi, 5, ozetli=True)
denetle("ozetlenmis tabloda sayilar yazilan satirla sinanmaz", len(r.get("kalan") or []) == 3)
r = adim_sayim.is_sayimi(sdf, sira, DIGER, tu, fi, son.count(), kapali=True)
denetle("proje degiskeniyle kapatilabiliyor", "kapalı" in r.get("neden", ""))
r = adim_sayim.is_sayimi(sdf, sira, DIGER, tu[:0], fi, son.count())
denetle("adim listesi isin ayarlariyla uyusmuyorsa sayilmaz", "uyuşmuyor" in r.get("neden", ""))
r = adim_sayim.is_sayimi(sdf, [F_DONEM], DIGER, [], F_DONEM["kosullar"], 1)
denetle("satir cikaran tek islem varsa sayim yapilmaz", "tek işlem" in r.get("neden", ""))
print("\n%s" % ("HEPSI GECTI" if not hata else "%d KALDI" % hata))
spark.stop()
sys.exit(1 if hata else 0)
