# -*- coding: utf-8 -*-
"""iliski_tam.dogrula (Spark, tablonun tamami) == kolon_iliski.bul (pandas, ayni satirlarin tamami). Veriler gosterim amaclidir."""
import random, sys, datetime
import pandas as pd
from pyspark.sql import SparkSession
from fe_agent import kolon_iliski, iliski_tam

random.seed(7)
N = 6000
sehirler = [("Ankara", "ANK06"), ("Izmir", "IZM35"), ("Bursa", "BRS16"), ("Adana", "ADN01"), ("Konya", "KNY42")]
ilceler = dict(("ILCE%02d" % i, sehirler[i % 5]) for i in range(40))
rows = []
for i in range(N):
    g = datetime.date(2023, 1, 1) + datetime.timedelta(days=random.randrange(700))
    g2 = g + datetime.timedelta(days=random.randrange(0, 40)) if i % 97 else g - datetime.timedelta(days=3)
    x, y = random.randrange(1, 5000), random.randrange(1, 900)
    ilce = "ILCE%02d" % random.randrange(40)
    sehir, kod = ilceler[ilce]
    if i % 211 == 0:
        kod = "XXX00"                                   # birebiri bozan satirlar
    urun = "URN%04d" % random.randrange(60)
    acik = ("odeme %s havale" % urun) if i % 5 else "nakit islem kaydi"
    a = 100000 + i
    b = a if i % 53 else a + 1                          # ayni deger: uymayan satirlar seyrek
    yon = random.choice(["G", "C"])
    alici, gonderen = "K%05d" % random.randrange(900), "K%05d" % random.randrange(900)
    rows.append({"MUSTERI_NO": a, "MUSTERI_KOPYA": b, "ISLEM_TARIHI": g.isoformat(), "DONEM": int(g.strftime("%Y%m")) if i % 301 else 199901,
                 "VADE_TARIHI": g2.isoformat(), "REFERANS": g.strftime("%Y%m%d") + "-%06d" % i if i % 41 else "ELLE-%06d" % i,
                 "URUN_KODU": urun, "ACIKLAMA": acik, "ANAPARA": x, "FAIZ": y, "TOPLAM_TUTAR": x + y if i % 67 else x + y + 5,
                 "ILCE": ilce, "SEHIR": sehir, "SEHIR_KODU": kod, "SEHIR_PLAKA": ilceler[ilce][1][3:], "ALICI": alici, "GONDEREN": gonderen,
                 "KARSI_TARAF": alici if yon == "G" else gonderen, "YON": yon,
                 "BOSLUKLU": None if i % 9 == 0 else "v%d" % (i % 7)})
df = pd.DataFrame(rows)
tam = dict(((b["tur"], tuple(b["kolonlar"]), b["gosterim"]), b) for b in kolon_iliski.bul(df))     # GERCEK: butun satirlar, pandas
aday = kolon_iliski.kur(df.sample(2500, random_state=3), "rastgele", kaynak="tablo")               # ADAY: secilen satirlar
print("aday bulgu:", len(aday["bulgular"]), "| turler:", sorted(set(b["tur"] for b in aday["bulgular"])))

spark = SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "4").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
sdf = spark.createDataFrame(df.where(pd.notnull(df), None))
bilgi = iliski_tam.dogrula(sdf, aday["bulgular"])
gecen = kalan = 0
def kontrol(ad, kosul, ek=""):
    global gecen, kalan
    if kosul: gecen += 1
    else: kalan += 1
    print(("GECTI  " if kosul else "KALDI  ") + ad + ((" | " + str(ek)) if ek and not kosul else ""))

kontrol("satir sayisi tablonun tamami", bilgi["satir"] == N, bilgi)
turler = set()
for b in aday["bulgular"]:
    anahtar = (b["tur"], tuple(b["kolonlar"]), b["gosterim"])
    t = b.get("tam") or {}
    turler.add(b["tur"])
    kontrol("%s %s: sayildi" % (b["tur"], b["gosterim"]), t.get("durum") == "sayildi", t)
    g = tam.get(anahtar)
    if g is None:               # (tamaminda bulgu esigini gecmiyor: aday yalniz secilen satirlarda cikti; sayim yine de dogru olmali)
        continue
    kontrol("%s %s: Spark = pandas (%s / %s)" % (b["tur"], b["gosterim"], g["uyan"], g["bakilan"]),
            (t.get("bakilan"), t.get("uyan")) == (g["bakilan"], g["uyan"]), (t, g["bakilan"], g["uyan"]))
for tur in ("ayni", "ikisinden_biri", "tarihten", "tarihle_basliyor", "tarih_sirasi", "icerir", "toplam", "birebir", "belirler"):
    kontrol("tur denendi: " + tur, tur in turler)
kontrol("uymayan satir yakalandi (ayni deger: hepsi uymuyor)", any(b["tur"] == "ayni" and b["tam"]["uyan"] < b["tam"]["bakilan"] for b in aday["bulgular"]))
print("\n%d gecti, %d kaldi" % (gecen, kalan))
spark.stop()
sys.exit(1 if kalan else 0)
