# -*- coding: utf-8 -*-
"""UCTAN UCA: sayfa kaydi -> sade_olustur'un ISE GONDERDIGI istek -> isin cekirdegi GERCEK Spark'ta (yazma: adimlarin tamami;
sayim: adim_sayim.is_sayimi) -> kayit -> tablo_soyu -> akis semasi. Dataiku'nun is calistirmasi taklittir (istek yakalanir).
TEST VERISI uydurmadir (gosterim amaclidir)."""
import sys, json, random, warnings; warnings.simplefilter("ignore")
import pandas as pd
from pyspark.sql import SparkSession, types as ST
from fe_agent import kaynak_sayfa as K, tasarim as T, adim_sayim, duzenleme, hazirlik, on_filtre
spark = SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "4").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
say = [0, 0]
def esit(ad, a, b=True):
    ok = a == b; say[0 if ok else 1] += 1
    print(("TAMAM " if ok else "HATA  ") + ad + ("" if ok else "  beklenen %r gelen %r" % (b, a)))
random.seed(11)
N = 4000
satirlar = [(random.choice([None] + list(range(1, 400))), random.choice([202401, 202402, 202403]), random.choice([0.0, 50.0, 250.0, 900.0]), random.choice(["A", "B"])) for _ in range(N)]
satirlar += satirlar[:300]                                                      # (birebir ayni satirlar: «teki kalsin» sinamasi)
ISLEM = spark.createDataFrame(satirlar, ST.StructType([ST.StructField("MUSTERI_NO", ST.LongType()), ST.StructField("DONEM", ST.LongType()), ST.StructField("TUTAR", ST.DoubleType()), ST.StructField("KANAL", ST.StringType())]))
KITLE = spark.createDataFrame([(m, random.choice([0, 1])) for m in range(1, 400, 2)], ["MUSTERI_NO", "HEDEF"])
DF = {"ISLEM": ISLEM, "KITLE": KITLE}
KOL = {"ISLEM": ["MUSTERI_NO", "DONEM", "TUTAR", "KANAL"], "KITLE": ["MUSTERI_NO", "HEDEF"], "ISLEM_URUN": ["MUSTERI_NO", "DONEM", "TUTAR", "HEDEF"]}
TUR = {"MUSTERI_NO": "tam sayı", "DONEM": "tam sayı", "TUTAR": "ondalıklı", "KANAL": "metin", "HEDEF": "tam sayı"}
def tablo(ad, **ek):
    return dict({"kolonlar": list(KOL[ad]), "tur": dict((c, TUR[c]) for c in KOL[ad]), "aciklama": {}, "roller": {}, "tablo_aciklama": ""}, **ek)
HAZ = [{"tur": "filtre", "kosullar": [{"kolon": "DONEM", "islem": "buyuk_esit", "deger": "202402", "aile": "sayi"}]},
       {"tur": "ekle", "tablo": "KITLE", "anahtar": [["MUSTERI_NO", "MUSTERI_NO"]], "kolonlar": [{"kolon": "HEDEF", "ad": "HEDEF", "tip": "tam sayı"}], "yalniz_eslesen": True},
       {"tur": "filtre", "kosullar": [{"kolon": "TUTAR", "islem": "buyuk", "deger": "100", "aile": "sayi"}]}]
V = {"tablolar": ["ISLEM", "KITLE", "ISLEM_URUN"], "adimlar": [], "tablo": {
    "ISLEM": tablo("ISLEM", ozet={"satir": 999999, "kolon": {}, "zaman": 1, "surum": K.OZET_SURUM}, hazirlik=HAZ, sade_ad="ISLEM_URUN",
                   sade_turet=hazirlik.turetler(HAZ), ornek_filtre=hazirlik.filtre(HAZ), tum_kolonlar=list(KOL["ISLEM"]), kolon_secim={"mod": "tut", "kolonlar": ["MUSTERI_NO", "DONEM", "TUTAR"]}),
    "KITLE": tablo("KITLE"), "ISLEM_URUN": tablo("ISLEM_URUN")}}
V["tablo"]["ISLEM"]["kolonlar"] = ["MUSTERI_NO", "DONEM", "TUTAR", "HEDEF"]
K._klasor = lambda durum: "deneme"; K._oku = lambda klasor: V; K._yaz = lambda klasor, veri: None
K._guncelle = lambda klasor, islev: islev(V)
K.sunucu_tablo.sunucu_mu = lambda ad: False; K._dataset_var_mi = lambda a: True
K._satir_oku = lambda ad, limit, onbellek=True: pd.DataFrame({c: [1, 2, 3] for c in KOL.get(str(ad).split(".")[-1], ["X"])})
K._sade_ad_engeli = lambda *a, **k: ""
K._sahipsiz_veri_isi = lambda *a, **k: None
YAKALANAN = {}
def sahte_is(klasor, tablo, tur, ad, girdiler, istek, arg, devam=None):
    """Isin cekirdegi (fe_agent/ornek_spark.py, sade dali) GERCEK Spark'ta: ayni islevler, ayni sira."""
    YAKALANAN.update(istek=istek, girdiler=girdiler)
    turet, filtre = istek.get("turet") or [], istek.get("filtre") or []
    kaynak_df = DF[tablo]
    digerler = lambda a: DF.get(str(a).split(".")[-1])
    df = duzenleme.spark_uygula(kaynak_df, turet, digerler)
    kosul = on_filtre.spark_kosul(df, filtre)
    suzulen = df.where(kosul) if kosul is not None else df
    if istek.get("tekrar"):
        suzulen = suzulen.dropDuplicates()
    kalan = set(str(k).lower() for k in istek["kolonlar"]) | set(a_.lower() for a_ in duzenleme.adlar(turet))
    sade = suzulen.select(*[suzulen[c] for c in suzulen.columns if c.lower() in kalan])
    sonuc = {"yontem": "sade", "satir": sade.count(), "kolon": len(sade.columns)}
    YAKALANAN["yazilan"] = sade
    if isinstance(istek.get("sira"), list):
        sonuc["adim_sayim"] = adim_sayim.is_sayimi(kaynak_df, istek["sira"], digerler, turet, filtre, sonuc["satir"], bool(istek.get("tekrar")), False, YAKALANAN.get("kapali", False))
    return sonuc
K._veri_isi_kos = sahte_is
D = {"_oturum_id": "v1"}
def sekiller(sema):
    return [(o["tur"], o["metin"].split("\n")) for o in sema["ogeler"] if o["tur"] in ("kutu", "karo", "elips", "paralel") and o["y"] > 180]

K.sade_olustur(D, "ISLEM", esli=True)
is_ = (K._ISLER.get(("deneme", "ISLEM", "sade")) or {})
esit("is hatasiz bitti", [is_.get("durum"), is_.get("hata")], ["bitti", ""])
ist = YAKALANAN["istek"]
esit("ISTEK: satir cikaran UC adim var -> adimlarin SIRALI listesi ise gidiyor (filtre, eslesme, filtre)", [a["tur"] for a in ist.get("sira") or []], ["filtre", "ekle", "filtre"])
sk = V["tablo"]["ISLEM_URUN"]["sade_kaynak"]
# bagimsiz hesap: adimlari sirayla GERCEKTEN uygula
d, gercek = ISLEM, [ISLEM.count()]
d = d.where("DONEM >= 202402"); gercek.append(d.count())
d = d.join(KITLE.select("MUSTERI_NO"), "MUSTERI_NO", "inner"); gercek.append(d.count())
d = d.where("TUTAR > 100"); gercek.append(d.count())
esit("KAYIT: adim basina CIKAN satir, adimlarin ustunde; bagimsiz hesapla (where / inner join / where) AYNI",
     [[a.get("cikan") for a in sk["adimlar"]], sk["sayim"]["kaynak"], sk["satir"]], [[gercek[0] - gercek[1], gercek[1] - gercek[2], gercek[2] - gercek[3]], gercek[0], gercek[3]])
esit("sinama anlamli: uc adimda da satir cikmis; cikanlarin toplami = kaynak − yazilan", [all(a["cikan"] > 0 for a in sk["adimlar"]), sum(a["cikan"] for a in sk["adimlar"])], [True, gercek[0] - gercek[3]])
soy = K.tablo_soyu(V)[0]
esit("TABLO SOYU: kaynagin satiri ISIN SAYDIGIDIR (ozetteki eski sayi 999.999 degil); toplam cikan = adimlarin toplami",
     [soy["kaynak"]["satir"], soy["cikan"], soy["tekrar"], soy["sayim_neden"]], [gercek[0], gercek[0] - gercek[3], False, ""])
s = sekiller(T.tablo_akisi_semasi([soy], "Çalışma 1"))
el = [x[1] for x in s if x[0] == "elips"]
B = T._binlik
esit("AKIS SEMASI: HER «Hayır»in ucunda O ADIMDA cikan satir ve yuzdesi (kaynagin satirina gore); toplam uretilen tabloda",
     [el, s[-1][1]],
     [[["%s satır çıkarıldı" % B(gercek[i] - gercek[i + 1]), "(%s)" % T._ta_yuzde(gercek[i] - gercek[i + 1], gercek[0])] for i in range(3)],
      ["ISLEM_URUN", "%s satır" % B(gercek[3]), "Toplam %s satır çıkarıldı (%s)" % (B(gercek[0] - gercek[3]), T._ta_yuzde(gercek[0] - gercek[3], gercek[0]))]])
esit("sayi yazan uclar siyah (okunur)", [o["renk"] for o in T.tablo_akisi_semasi([soy], "")["ogeler"] if o["tur"] == "elips"], ["siyah"] * 3)

# «teki kalsin» acik
V["tablo"]["ISLEM"]["sade_tekrar"] = True
K._ISLER.clear(); K.sade_olustur(D, "ISLEM", esli=True)
sk = V["tablo"]["ISLEM_URUN"]["sade_kaynak"]
tek = d.dropDuplicates().count()
soy = K.tablo_soyu(V)[0]
esit("«TEKI KALSIN»: adimlarin sayilari ayni; birebir ayni satirlar yuzunden cikan AYRICA sayilir; yazilan = tekil satir",
     [[a.get("cikan") for a in sk["adimlar"]], soy["tekrar"], soy["tekrar_cikan"], soy["satir"], soy["tekrar_cikan"] > 0],
     [[gercek[0] - gercek[1], gercek[1] - gercek[2], gercek[2] - gercek[3]], True, gercek[3] - tek, tek, True])
s = sekiller(T.tablo_akisi_semasi([soy], ""))
i = [n for n, x in enumerate(s) if x == ("kutu", ["Birebir aynı satırların teki kalır"])]
esit("semada «Birebir aynı satırların teki kalır» kutusu (adimlardan sonra) ve ucunda cikan satir", [len(i), s[i[0] + 1] if i else None, s[-1][1][2]],
     [1, ("elips", ["%s satır çıkarıldı" % B(gercek[3] - tek), "(%s)" % T._ta_yuzde(gercek[3] - tek, gercek[0])]), "Toplam %s satır çıkarıldı (%s)" % (B(gercek[0] - tek), T._ta_yuzde(gercek[0] - tek, gercek[0]))])
V["tablo"]["ISLEM"].pop("sade_tekrar")

# sayim kapali: tablo yine yazilir, sayi yazilmaz, nedeni kayitta
YAKALANAN["kapali"] = True
K._ISLER.clear(); K.sade_olustur(D, "ISLEM", esli=True)
YAKALANAN["kapali"] = False
sk = V["tablo"]["ISLEM_URUN"]["sade_kaynak"]
soy = K.tablo_soyu(V)[0]
el = [x[1] for x in sekiller(T.tablo_akisi_semasi([soy], "")) if x[0] == "elips"]
esit("SAYIM YAPILAMADIYSA: tablo yazilir; adimlarda sayi YOK («Satır çıkarılır»), nedeni kayitta; kaynagin satiri ozetten; toplam yine yazar",
     [sk["satir"], [a.get("cikan") for a in sk["adimlar"]], "kapalı" in soy["sayim_neden"], el, soy["kaynak"]["satir"]], [gercek[3], [None] * 3, True, [["Satır çıkarılır"]] * 3, 999999])

# satir cikaran TEK adim: sira gitmez (ek tarama olmaz)
V["tablo"]["ISLEM"]["hazirlik"] = HAZ[:1]; V["tablo"]["ISLEM"]["sade_turet"] = []; V["tablo"]["ISLEM"]["ornek_filtre"] = hazirlik.filtre(HAZ[:1]); V["tablo"]["ISLEM"]["kolonlar"] = ["MUSTERI_NO", "DONEM", "TUTAR"]
K._ISLER.clear(); K.sade_olustur(D, "ISLEM", esli=True)
esit("SATIR CIKARAN TEK ADIM: adim listesi ise GITMEZ (ek tarama yok); istek eskisiyle ayni anahtarlari tasir",
     ["sira" in YAKALANAN["istek"], sorted(YAKALANAN["istek"])], [False, ["cikti", "filtre", "kolonlar", "turet", "yontem"]])
soy = K.tablo_soyu(V)[0]
esit("tek adimda cikan satir eskisi gibi kaynak − yazilan (ozetteki satirdan)", [soy["cikan"], soy["sayim_neden"]], [999999 - gercek[1], ""])
# tek adim + «teki kalsin»: iki islem -> sayilir
V["tablo"]["ISLEM"]["sade_tekrar"] = True
K._ISLER.clear(); K.sade_olustur(D, "ISLEM", esli=True)
soy = K.tablo_soyu(V)[0]
tek1 = ISLEM.where("DONEM >= 202402").dropDuplicates().count()
esit("TEK ADIM + «TEKI KALSIN»: iki islem sayilir (filtrede cikan ve tekrar yuzunden cikan ayri)",
     [[a.get("cikan") for a in soy["adimlar"]], soy["tekrar_cikan"], soy["satir"]], [[gercek[0] - gercek[1]], gercek[1] - tek1, tek1])
print("SONUC: %d tamam, %d hata" % tuple(say)); spark.stop(); sys.exit(1 if say[1] else 0)
