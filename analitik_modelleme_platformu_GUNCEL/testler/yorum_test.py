# -*- coding: utf-8 -*-
"""DIL MODELININ YORUMU: analiz tablonun TAMAMINDAN (kolon ozeti) + kullanicinin duzeltmeleri ve kendi yorumlari.
Dil modeli TAKLITTIR (girdisini kaydeder, hazir cevap doner); geri kalan her sey gercek koddur. Veriler gosterim amaclidir."""
import os, sys, re, json, random, datetime, copy, warnings; warnings.simplefilter("ignore")
import pandas as pd
from fe_agent import kaynak_sayfa as K, tablo_yorum as Y, tam_ozet, llm, kolon_iliski
from fe_agent.akis_durum import AdimHatasi

say = [0, 0]
def kontrol(ad, kosul, ek=""):
    say[0 if kosul else 1] += 1
    print(("GECTI  " if kosul else "KALDI  ") + ad + ((" | " + str(ek)[:400]) if ek and not kosul else ""))

random.seed(11)
N = 4000
kanal = ["SUBE"] * 2400 + ["MOBIL"] * 1200 + ["ATM"] * 396 + ["-999"] * 4
random.shuffle(kanal)
df = pd.DataFrame({
    "MUSTERI_NO": [500000 + i for i in range(N)],
    "DONEM": [202401 + (i % 6) for i in range(N)],
    "TUTAR": [round(random.uniform(10, 9000), 2) if i % 50 else 0.0 for i in range(N)],
    "KANAL": kanal,
    "HEDEF": [1 if i % 20 == 0 else 0 for i in range(N)],
    "ISLEM_TARIHI": [(datetime.date(2024, 1, 1) + datetime.timedelta(days=i % 180)).isoformat() for i in range(N)],
    "AD_SOYAD": ["Kisi %d Deneme" % i for i in range(N)],
    "ACIKLAMA": ["kira odemesi nisan ayi daire numarasi %d" % (i * 7) for i in range(N)]})
ozet, dag = tam_ozet.pandas_ozet(df)
ozet.update(zaman=1000.0, surum=K.OZET_SURUM)
DAG = {"satir": N, "zaman": 1000.0, "kolon": dag, "payda": {}}
V = {"tablolar": ["ISLEM"], "tablo": {"ISLEM": {"kolonlar": list(df.columns), "tur": {}, "aciklama": {}, "roller": {}, "tablo_aciklama": "", "ozet": ozet}}}
K._klasor = lambda durum: "deneme"; K._oku = lambda klasor: V; K._yaz = lambda klasor, veri: None
K._guncelle = lambda klasor, islev: islev(V)
K.sunucu_tablo.sunucu_mu = lambda ad: False
K._satir_oku = lambda ad, limit, onbellek=True: df.head(int(limit)).copy()
K._dagilim_oku = lambda klasor, tablo: DAG
T = lambda: V["tablo"]["ISLEM"]

# ---------- 1) ORNEK DEGERLER: gorulen satirlardan SAYI gitmez ----------
b20 = Y.bulgular(df.head(20))
metin20 = "\n".join(b20["kolonlar"])
kontrol("ornek satirlarda doluluk / farkli deger / en sik / ceyrek SAYISI yok",
        not re.search(r"dolu \d|farklı değer|en sık|çeyrek|medyan|satır\b", metin20), metin20)
kontrol("ornek satirlarda guvenli kolonun birkac ornek degeri var", "KANAL | metin | örnek değerler: " in metin20, metin20)
kontrol("kisisel veri kolonunun degeri ornekte YOK, yalniz sekil", "AD_SOYAD" in b20["kisisel"] and "Kisi" not in metin20 and "DEĞERLER PAYLAŞILMADI" in metin20, metin20)
kontrol("gorulen satirlardan kopya satir sayisi gitmez", not any("kopya" in x for x in b20["genel"]), b20["genel"])

# ---------- 2) KOLON OZETI: tablonun TAMAMINDAN dagilim ----------
ay = Y.ozet_ayrintisi(ozet, list(df.columns), DAG, set(b20["kisisel"]))
satirlar = Y.ozet_bulgulari(ozet, list(df.columns), ay)
om = "\n".join(satirlar)
kontrol("ozet basligi kapsami soyler: tablonun TAMAMI ve satir sayisi", "tablonun TAMAMI: 4.000 satır" in satirlar[0], satirlar[0])
gercek = df["KANAL"].value_counts()
for deger in ("SUBE", "MOBIL", "ATM"):
    bek = "«%s» %s satır (yüzde %s)" % (deger, Y._binlik(int(gercek[deger])), Y._yuzde(float(gercek[deger]) / N))
    kontrol("kategorik deger tablonun tamamindan: " + bek, bek in om, [x for x in satirlar if x.strip().startswith("KANAL")])
kontrol("kategorik kolonda ozel deger adayi satir sayisiyla (bagimsiz sayim: %d)" % int(gercek["-999"]), "özel değer olabilir: -999 (%d satır)" % int(gercek["-999"]) in om)
tutar = [x for x in satirlar if x.strip().startswith("TUTAR")][0]
kontrol("sayi kolonunda dagilim: en kucuk, yuzdelikler, medyan, ortalama, en buyuk, standart sapma",
        all(a in tutar for a in ("dağılım (tablonun tamamında): en küçük 0", "1. yüzdelik", "medyan", "ortalama", "99. yüzdelik", "en büyük", "standart sapma")), tutar)
kontrol("sayi kolonunda sifir olan satir payi bagimsiz hesapla ayni", "sıfır olan satır: yüzde %s" % Y._yuzde(float((df["TUTAR"] == 0).sum()) / N) in tutar, tutar)
kontrol("medyan bagimsiz hesapla ayni", "medyan %s" % Y._tr_sayi(K._sayi(df["TUTAR"].median())) in tutar, tutar)
musteri = [x for x in satirlar if x.strip().startswith("MUSTERI_NO")][0]
kontrol("kimlik benzeri kolonun HICBIR degeri (en kucuk / en buyuk) gitmez", "KİMLİK BENZERİ" in musteri and "500000" not in om and "503999" not in om, musteri)
adsoyad = [x for x in satirlar if x.strip().startswith("AD_SOYAD")][0]
kontrol("kisisel veri kolonunun degeri ozetten de gitmez", "Kisi" not in om and ("kişisel veri" in adsoyad or "DEĞERLER" in adsoyad), adsoyad)
kontrol("sayi yazimi: binlik nokta, ondalik virgul", [Y._tr_sayi(x) for x in (4431.728, 313.451, 0.03456, -999, 1234567, 0, -0.5, 8998.9)] == ["4.431,73", "313,45", "0,0346", "-999", "1.234.567", "0", "-0,5", "8.998,9"],
        [Y._tr_sayi(x) for x in (4431.728, 313.451, 0.03456, -999, 1234567, 0, -0.5, 8998.9)])
kontrol("ilk satirlarda her satiri farkli TARIH kolonu «kimlik benzeri» diye gizlenmez", "ISLEM_TARIHI | tarih | örnek değerler: «2024-01-01»" in metin20, metin20)
kontrol("tarih kolonunda aralik ve uzunlugu", "aralık: 2024-01-01 ile 2024-06-28" in om and "aralığın uzunluğu: 179 gün" in om, [x for x in satirlar if "ISLEM_TARIHI" in x])
kontrol("serbest metin kolonunda uzunluk ve tur", "serbest metin" in [x for x in satirlar if x.strip().startswith("ACIKLAMA")][0], ([x for x in satirlar if x.strip().startswith("ACIKLAMA")], ozet["kolon"]["ACIKLAMA"]))
kontrol("hukumler yerinde (benzersiz / tekrar)", "HER SATIRDA FARKLI" in musteri and "TEKRAR EDİYOR" in [x for x in satirlar if x.strip().startswith("DONEM")][0])
# 20 satirda her satiri farkli gorunen KOD kolonu tablonun tamaminda kategorikse degerleri GIDER
kod = pd.DataFrame({"URUN_KODU": [100 + (i % 40) for i in range(N)]})
oz2, dg2 = tam_ozet.pandas_ozet(kod)
ilk20 = Y.bulgular(kod.head(20))
ay2 = Y.ozet_ayrintisi(oz2, ["URUN_KODU"], {"kolon": dg2, "payda": {}}, set(ilk20["kisisel"]))
kontrol("ilk 20 satirda «kimlik benzeri» gorunen kod kolonu: ornekte deger yok ama TAMAMINDAN degerleri var",
        "URUN_KODU" in ilk20["hassas"] and "değerleri (tablonun tamamında)" in " ".join(ay2.get("URUN_KODU") or []), (ilk20, ay2))
# orneklemden gelen kolon «tablonun tamaminda» diye sunulmaz
oz3 = copy.deepcopy(ozet); oz3["kolon"]["KANAL"]["ornekten"] = True; oz3["ornek"] = {"satir": 800, "kolon": 1}
ay3 = Y.ozet_ayrintisi(oz3, ["KANAL"], {"kolon": dag, "payda": {"KANAL": 800}}, set())
kontrol("orneklemden olculen kolon «örneklemde» diye yazilir; payda orneklem satiri", "değerleri (örneklemde)" in ay3["KANAL"][0] and "tablonun tamamında" not in ay3["KANAL"][0], ay3)
kontrol("ozet dayanagi orneklemden gelen kolon sayisini tasir", Y.ozet_dayanagi(oz3, list(df.columns))["ornek_kolon"] == 1 and Y.ozet_dayanagi(ozet, list(df.columns))["ornek_kolon"] == 0)

# ---------- 3) YORUM ISI (dil modeli taklit) ----------
GIRDI = []
CEVAP = {"ozet": "Tablo müşteri başına işlem tutar. Tablonun tamamında 4.000 satır vardır. Uydurma oran 77,7 dir.",
         "kolonlar": [{"ad": "MUSTERI_NO", "yorum": "Tutar bilgisidir."}, {"ad": "KANAL", "yorum": "İşlemin kanalıdır; tablonun tamamında «SUBE» 2.400 satırdır."},
                      {"ad": "HEDEF", "yorum": "Müşteri segmentidir."}],
         "iliskiler": [], "hassas": ["AD_SOYAD kişisel veridir."], "kalite": ["KANAL kolonunda -999 özel değeri vardır.", "TUTAR kolonunda sorun görünmüyor ve değerlidir."],
         "uretilebilir": ["TUTAR kolonunun 30 günlük toplamı harcama düzeyini gösterir."]}
def taklit(veri_metni, model=None, zaman_asimi=None):
    GIRDI.append(veri_metni); return copy.deepcopy(CEVAP), None
llm.tablo_yorumla = taklit
Y.baslat({}, "ISLEM", 20, esli=True)
g = GIRDI[-1]
kontrol("is bitti, yorum kaydedildi", len(T().get("yorumlar") or []) == 1, K._is_durumu("deneme", "ISLEM", "yorum"))
kontrol("dil modeline giden metinde KOLON OZETI tablonun tamamindan ve dagilimli", "KOLON ÖZETİ (tablonun TAMAMI: 4.000 satır" in g and "«SUBE» 2.400 satır (yüzde 60)" in g, g[:1500])
kontrol("dil modeline giden metinde gorulen satirlarin sayilari YOK (yalniz ornek degerler)", "GÖRÜLEN SATIRLARDA" not in g and "ÖRNEK DEĞERLER (tablonun ilk 20 satırından" in g and not re.search(r"dolu \d+ / \d+", g))
kontrol("genel: satir sayisi tablonun tamami; kopya satir icin hukum verme", "Tablonun satır sayısı (tablonun tamamı): 4.000." in g and "tablonun tamamında SAYILMADI" in g)
kontrol("kisisel deger dil modeline gitmedi", "Kisi " not in g and "500000" not in g)
y0 = T()["yorumlar"][-1]
kontrol("kayit: dayanak ozet, tam, orneklemden kolon yok", (y0.get("dayanak"), y0["ozet"]["tam"], y0["ozet"]["ornek_kolon"], y0["ozet"]["satir"]) == ("ozet", True, 0, N), y0.get("ozet"))
kontrol("cift dikis surer: girdide olmayan sayiyi tasiyan cumle atildi", "77,7" not in y0["yorum"]["ozet"] and "4.000" in y0["yorum"]["ozet"], y0["yorum"]["ozet"])
T()["sade_kaynak"] = {"tablo": "X", "tekrar": True}
kontrol("«teki kalsın» ile yazilan tabloda kopya satir olmadigi soylenir", "tam kopya satır YOK" in " ".join(Y.genel_bilgi(T(), ozet)))
T().pop("sade_kaynak")

# ---------- 4) DUZENLEME ----------
z = y0["zaman"]
Y.duzenle({}, "ISLEM", z, "kolon", "MUSTERI_NO", "Müşteri numarasıdır; tutar değildir.")
Y.duzenle({}, "ISLEM", z, "kolon", "HEDEF", "Hedef değişkendir: 1 olumsuz gözlem.")
Y.duzenle({}, "ISLEM", z, "ozet", None, "Tablo işlem başına bir satır tutar.")
Y.duzenle({}, "ISLEM", z, "kalite", 1, "")                    # madde cikarildi
Y.duzenle({}, "ISLEM", z, "kalite", 0, "KANAL kolonunda -999 «bilinmiyor» kodudur.")
y1 = T()["yorumlar"][-1]
kontrol("duzeltmeler kayitta, dil modelinin asil metni DEGISMEDEN durur",
        y1["elle"] == {"kolon": {"MUSTERI_NO": "Müşteri numarasıdır; tutar değildir.", "HEDEF": "Hedef değişkendir: 1 olumsuz gözlem."}, "ozet": "Tablo işlem başına bir satır tutar.",
                       "kalite": {"1": "", "0": "KANAL kolonunda -999 «bilinmiyor» kodudur."}}
        and y1["yorum"]["kolonlar"][0]["yorum"] == "Tutar bilgisidir." and len(y1["yorum"]["kalite"]) == 2, y1.get("elle"))
gy = Y.gecerli_yorum(y1)
kontrol("gecerli yorum: duzeltilen metinler kullanicinin, cikarilan madde yok",
        (gy["ozet"], gy["kolonlar"][0]["yorum"], gy["kalite"]) == ("Tablo işlem başına bir satır tutar.", "Müşteri numarasıdır; tutar değildir.", ["KANAL kolonunda -999 «bilinmiyor» kodudur."]), gy)
kontrol("kolon duzeltmesi 03'teki kolon yorumuyla AYNI kayit (elle)", T()["kolon_yorum"]["MUSTERI_NO"] == {"metin": "Müşteri numarasıdır; tutar değildir.", "elle": True})
sayfa = Y.alan_kaydi(T())[-1]
kontrol("sayfaya giden kayitta elle ve dayanak var", sayfa["elle"]["ozet"] == "Tablo işlem başına bir satır tutar." and sayfa["dayanak"] == "ozet")
Y.duzenle({}, "ISLEM", z, "kolon", "HEDEF", "", geri=True)
kontrol("«Dil Modelininkine Dön»: duzeltme silinir, 03'e dil modelininki doner",
        "HEDEF" not in T()["yorumlar"][-1]["elle"]["kolon"] and T()["kolon_yorum"]["HEDEF"] == {"metin": "Müşteri segmentidir.", "elle": False})
Y.duzenle({}, "ISLEM", z, "kalite", 1, None, geri=True)
kontrol("cikarilan madde geri alinir", "1" not in T()["yorumlar"][-1]["elle"]["kalite"] and len(Y.gecerli_yorum(T()["yorumlar"][-1])["kalite"]) == 2)
Y.duzenle({}, "ISLEM", z, "kalite", 1, "")
for ad, f in (("eski yorum duzenlenemez", lambda: Y.duzenle({}, "ISLEM", z - 5, "ozet", None, "x")), ("olmayan madde", lambda: Y.duzenle({}, "ISLEM", z, "kalite", 9, "x")),
              ("gecersiz bolum", lambda: Y.duzenle({}, "ISLEM", z, "baska", 0, "x")), ("olmayan kolon", lambda: Y.duzenle({}, "ISLEM", z, "kolon", "YOK", "x"))):
    try: f(); kontrol(ad + ": reddedilir", False)
    except AdimHatasi: kontrol(ad + ": reddedilir", True)
K.islem({}, "kolon_yorum_yaz", {"tablo": "ISLEM", "kolon": "KANAL", "metin": "İşlemin yapıldığı kanal."}) if False else Y.kolon_yorum_yaz({}, "ISLEM", "KANAL", "İşlemin yapıldığı kanal.")
kontrol("03'te duzenlenen kolon yorumu yorum blogunda da «elle»", T()["yorumlar"][-1]["elle"]["kolon"].get("KANAL") == "İşlemin yapıldığı kanal.")
Y.kolon_yorum_yaz({}, "ISLEM", "KANAL", "")
kontrol("03'te bosaltilan yorum: iki yerde de dil modelininki", "KANAL" not in T()["yorumlar"][-1]["elle"]["kolon"] and T()["kolon_yorum"]["KANAL"]["elle"] is False)

# ---------- 5) KULLANICININ KENDI YORUMLARI ----------
n1 = Y.not_yaz({}, "ISLEM", None, "Bu tablo  yalnız   bireysel müşterileri tutar.")
n2 = Y.not_yaz({}, "ISLEM", None, "DONEM ay sonu itibarıyladır.")
kontrol("yorum eklenir (bosluklar sadelesir), numara verilir", (n1, n2, [n["metin"] for n in Y.not_alani(T())]) == (1, 2, ["Bu tablo yalnız bireysel müşterileri tutar.", "DONEM ay sonu itibarıyladır."]))
Y.not_yaz({}, "ISLEM", n2, "DONEM ay sonu itibarıyladır; 6 dönem vardır.")
Y.not_yaz({}, "ISLEM", n1, "")
kontrol("yorum degistirilir ve silinir", [(n["no"], n["metin"]) for n in Y.not_alani(T())] == [(2, "DONEM ay sonu itibarıyladır; 6 dönem vardır.")])
try: Y.not_yaz({}, "ISLEM", 99, "x"); kontrol("olmayan yorum reddedilir", False)
except AdimHatasi: kontrol("olmayan yorum reddedilir", True)

# ---------- 6) YENIDEN YORUMLATMA: duzeltmeler ve yorumlar KESIN BILGI olarak gider ----------
kb = Y.kullanici_bilgisi(T())
kontrol("kullanici bilgisi: yorum, kolon duzeltmesi, ozet duzeltmesi, duzeltilen ve cikarilan madde",
        any(x.startswith("Kullanıcının yorumu: DONEM ay sonu") for x in kb) and any(x.startswith("MUSTERI_NO kolonu için kullanıcının yazdığı yorum") for x in kb)
        and any(x.startswith("Kullanıcının düzelttiği tablo özeti: Tablo işlem başına") for x in kb) and any("düzelttiği madde (Veri Kalitesi): KANAL kolonunda -999 «bilinmiyor»" in x for x in kb)
        and any("YANLIŞ bulup çıkardığı madde (Veri Kalitesi; bunu yeniden YAZMA): TUTAR kolonunda sorun görünmüyor" in x for x in kb), kb)
CEVAP["ozet"] = "Tablo işlem başına bir satır tutar; 6 dönem vardır."
CEVAP["kolonlar"] = [{"ad": "MUSTERI_NO", "yorum": "Dil modelinin yeni yazdığı."}, {"ad": "KANAL", "yorum": "Kanal."}]
Y.baslat({}, "ISLEM", 20, esli=True)
g2 = GIRDI[-1]
kontrol("ikinci yorumda dil modeline «KULLANICININ YORUMLARI VE DÜZELTMELERİ (KESİN BİLGİ» gitti", "KULLANICININ YORUMLARI VE DÜZELTMELERİ (KESİN BİLGİ" in g2 and "Müşteri numarasıdır; tutar değildir." in g2 and "6 dönem vardır" in g2)
y2 = T()["yorumlar"][-1]
kontrol("kullanicinin yazdigi sayi (6) girdide oldugu icin cumle atilmadi", "6 dönem" in y2["yorum"]["ozet"], y2["yorum"]["ozet"])
kontrol("elle duzenlenen kolon yorumu yeni yorumda da KULLANICININKI; dil modelininki asil metin olarak durur",
        y2["elle"] == {"kolon": {"MUSTERI_NO": "Müşteri numarasıdır; tutar değildir."}} and y2["yorum"]["kolonlar"][0] == {"ad": "MUSTERI_NO", "yorum": "Dil modelinin yeni yazdığı."}
        and T()["kolon_yorum"]["MUSTERI_NO"]["elle"] is True and y2.get("kullanici") == len(kb), y2.get("elle"))
kontrol("onceki yorum (duzeltmeleriyle) saklanir", len(T()["yorumlar"]) == 2 and T()["yorumlar"][0]["elle"]["ozet"] == "Tablo işlem başına bir satır tutar.")
kontrol("kullanicinin kendi yorumu surumden bagimsiz kalir", [n["no"] for n in Y.not_alani(T())] == [2])

# ---------- 7) TABLONUN TAMAMINDA SAYIM KAYDI bulgulara islenir ----------
il = {"surum": 1, "yontem": "rastgele", "satir": 2500, "kaynak": "hizli", "bulgular": [
    {"tur": "icerir", "kolonlar": ["ACIKLAMA", "KANAL"], "gosterim": "ACIKLAMA, KANAL değerini içeriyor", "bakilan": 2500, "uyan": 2400, "metin": "İÇERİYOR: ...",
     "tam": {"durum": "sayilamadi", "neden": "sayım sorgusu çalışmadı"}},
    {"tur": "ayni", "kolonlar": ["DONEM", "HEDEF"], "gosterim": "DONEM = HEDEF", "bakilan": 2500, "uyan": 2500, "metin": "AYNI: ..."}]}
T()["ozet"]["iliski"] = il
kontrol("sayilmamis bulgular «eksik» sayilir (2)", len(K.iliski_eksikleri(T())) == 2)
T()["iliski_tam"] = {"zaman": 2000.0, "satir": N, "filtre": [], "turet": [], "bulgular": {K.iliski_anahtari(il["bulgular"][0]): {"durum": "sayildi", "bakilan": 4000, "uyan": 3100}}}
isl = Y.tam_sayimi_isle(T(), kolon_iliski.sec(il, list(df.columns)))
kontrol("tek basina sayim bulguya islenir; sayilmayan oldugu gibi kalir", isl["bulgular"][0]["tam"] == {"durum": "sayildi", "bakilan": 4000, "uyan": 3100} and "tam" not in isl["bulgular"][1])
kontrol("sayim kaydi olan bulgu artik eksik degil (1 kaldi)", len(K.iliski_eksikleri(T())) == 1)
T()["iliski_tam"]["zaman"] = 500.0
kontrol("kolon ozetinden ESKI sayim kaydi kullanilmaz", K.iliski_tam_kaydi(T()) == {})
T()["iliski_tam"]["zaman"] = 2000.0; T()["iliski_tam"]["filtre"] = [{"kolon": "DONEM"}]
kontrol("on filtre degistiyse sayim kaydi kullanilmaz", K.iliski_tam_kaydi(T()) == {})
T()["iliski_tam"]["filtre"] = []
Y.baslat({}, "ISLEM", 20, esli=True)
g3 = GIRDI[-1]
kontrol("dil modeline bulgu tablonun tamamindaki sayisiyla gider", "TABLONUN TAMAMINDA SAYILDI: 4.000 satırın 3.100 tanesinde" in g3 and "900 satır UYMUYOR" in g3, g3[g3.find("KOLONLAR ARASI"):][:900])
sk = T()["yorumlar"][-1]["iliski"]["bulgular"]
kontrol("yorumla saklanan bulguda tablonun tamami sayimi", sk[0]["tam"]["durum"] == "sayildi" and sk[0]["tam"]["uyan"] == 3100 and sk[1]["tam"]["durum"] == "yok", sk)
n_once = len(T()["yorumlar"])
kontrol("sayim bitince yorum kendiliginden yenilenir", Y.sayim_degisti("deneme", "ISLEM", esli=True) and len(T()["yorumlar"]) == n_once + 1)

# ---------- 8) SAYFA KAYDI ve uclar ----------
alan = K.alan({})
t_ = [x for x in alan["tablolar"] if x["ad"] == "ISLEM"][0]
kontrol("sayfa kaydi: yorum_notlar, iliski_say, iliski_is", t_["yorum_notlar"][0]["no"] == 2 and t_["iliski_say"] == {"olur": True, "eksik": 1} and "iliski_is" in t_, {k: t_.get(k) for k in ("yorum_notlar", "iliski_say")})
zz = T()["yorumlar"][-1]["zaman"]
K.islem({}, "yorum_duzenle", {"tablo": "ISLEM", "zaman": zz, "alan": "ozet", "metin": "Uçtan düzeltildi."})
r = K.islem({}, "yorum_not_yaz", {"tablo": "ISLEM", "metin": "Uçtan yazıldı."})
kontrol("uclar: yorum_duzenle ve yorum_not_yaz", T()["yorumlar"][-1]["elle"]["ozet"] == "Uçtan düzeltildi." and r.get("not_no") == 3)
if os.environ.get("AMP_TEST_CIKTI"):       # (dil modeline giden metnin ornegi: gozle bakmak icin)
    open(os.path.join(os.environ["AMP_TEST_CIKTI"], "yorum_girdi.txt"), "w", encoding="utf-8").write(GIRDI[-1])
print("\n%d gecti, %d kaldi" % (say[0], say[1]))
sys.exit(1 if say[1] else 0)
