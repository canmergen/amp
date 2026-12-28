# TABLO SOYU (kaynak_sayfa.tablo_soyu / soy_adimlari / soy_alani), AKIS SEMASI (tasarim.tablo_akisi_semasi) ve «eşleşmeyen satır»
# seciminin sayfaya gitmesi (hazirlik_adimlari). TEST VERISI uydurmadir (gosterim amaclidir).
import sys, warnings; warnings.simplefilter("ignore")
from fe_agent import kaynak_sayfa as K, tasarim as T
say = [0, 0]
def esit(ad, a, b=True):
    ok = a == b; say[0 if ok else 1] += 1
    print(("TAMAM " if ok else "HATA  ") + ad + ("" if ok else "  beklenen %r gelen %r" % (b, a)))
EK = lambda cikar: dict({"tur": "ekle", "tablo": "PRJ.KITLE", "anahtar": [["MUSTERI_NO", "MUSTERI_NO"]], "kolonlar": [{"kolon": "HEDEF", "ad": "HEDEF"}]}, **({"yalniz_eslesen": True} if cikar else {}))
t1 = {"kolonlar": ["MUSTERI_NO", "TUTAR", "HEDEF"], "tum_kolonlar": ["MUSTERI_NO", "TUTAR"], "hazirlik": [EK(True), {"tur": "filtre", "kosullar": [{"kolon": "TUTAR", "islem": "buyuk_esit", "deger": "100", "aile": "sayi"}]}]}
t2 = dict(t1, hazirlik=[EK(False)])
esit("HATA DUZELTME: «karşılığı olmayan satır tablodan çıkarılsın» secimi SAYFAYA giden adimda DURUR (onceden kayboluyor, ekran «boş kalsın» gosteriyordu); secilmemisse alan hic yazilmaz",
     [K.hazirlik_adimlari(t1)[0].get("yalniz_eslesen"), "yalniz_eslesen" in K.hazirlik_adimlari(t2)[0]], [True, False])
esit("SOY ADIMLARI sirasiyla ve sade: eslesme (tablo, eslesme kolonlari, alinan kolonlar, secim), filtre metni",
     K.soy_adimlari(t1), [{"tur": "ekle", "tablo": "PRJ.KITLE", "anahtar": [["MUSTERI_NO", "MUSTERI_NO"]], "kolonlar": ["HEDEF"], "yalniz_eslesen": True}, {"tur": "filtre", "metin": "TUTAR ≥ 100"}])
V = {"tablolar": ["ISLEM", "PRJ.KITLE", "ISLEM_HEDEFLI", "BASKA"], "tablo": {
    "ISLEM": dict(t1, ozet={"satir": 16000}, sade_veri={"ad": "ISLEM_HEDEFLI", "satir": 928}), "PRJ.KITLE": {"kolonlar": ["MUSTERI_NO", "HEDEF"]}, "BASKA": {"kolonlar": ["X"]},
    "ISLEM_HEDEFLI": {"kolonlar": [], "sade_kaynak": {"tablo": "ISLEM", "turet": ["HEDEF"], "ozet_kimlik": []}}}}
soy = K.tablo_soyu(V)
esit("TABLO SOYU (eski kayit: adimlar saklanmamis): kaynagin SIMDIKI adimlarindan; ana tablo ve satiri, kolonu alinan tablo, uretilen tablonun satiri",
     [len(soy), soy[0]["ad"], soy[0]["kaynak"], [(e["tablo"], e["gorunen"], e["sayfada"]) for e in soy[0]["ekler"]], [a["tur"] for a in soy[0]["adimlar"]], soy[0]["adimlar"][0]["gorunen"], soy[0]["satir"]],
     [1, "ISLEM_HEDEFLI", {"ad": "ISLEM", "gorunen": "ISLEM", "satir": 16000, "kolon": 2, "sayfada": True}, [("PRJ.KITLE", K.gorunen_ad("PRJ.KITLE"), True)], ["ekle", "filtre"], K.gorunen_ad("PRJ.KITLE"), 928])
V["tablo"]["ISLEM_HEDEFLI"]["sade_kaynak"].update(adimlar=[{"tur": "kolon", "ad": "YENI", "metin": "tutarın karesi"}], ekle=[], satir=500)
V["tablo"]["ISLEM"]["hazirlik"] = []
s2 = K.tablo_soyu(V)[0]
esit("YAZILIRKEN KAYDEDILEN adimlar ve satir ONCELIKLIDIR: kaynagin adimlari sonradan degisse de cizim tablonun yazildigi andaki haliyle",
     [s2["adimlar"], s2["ekler"], s2["satir"]], [[{"tur": "kolon", "ad": "YENI", "metin": "tutarın karesi"}], [], 500])
V["tablo"]["ISLEM_HEDEFLI"]["sade_kaynak"] = {"tablo": "ISLEM", "turet": [], "ozet_kimlik": ["MUSTERI_NO"], "filtre_metin": "TUTAR dolu"}
V["tablo"]["ISLEM"]["hazirlik"] = [EK(False)]
s3 = K.tablo_soyu(V)[0]
esit("eski kayitta filtre YALNIZ metin olarak duruyorsa akisa filtre adimi olarak eklenir", [a.get("metin") for a in s3["adimlar"] if a["tur"] == "filtre"], ["TUTAR dolu"])
alan = K.soy_alani(V)
esit("SEKME BLOGUNUN alani: uretilen tabloda kaynaklar (ana + ek, rolleriyle), kaynaklarda «bundan üretilen»; ilgisiz tabloda YOK",
     [alan["ISLEM_HEDEFLI"]["kaynaklar"], alan["ISLEM"]["uretilenler"], alan["PRJ.KITLE"]["uretilenler"], "BASKA" in alan],
     [[{"ad": "ISLEM", "gorunen": "ISLEM", "rol": "ana", "sayfada": True}, {"ad": "PRJ.KITLE", "gorunen": K.gorunen_ad("PRJ.KITLE"), "rol": "ek", "sayfada": True}], [{"ad": "ISLEM_HEDEFLI", "gorunen": "ISLEM_HEDEFLI"}], [{"ad": "ISLEM_HEDEFLI", "gorunen": "ISLEM_HEDEFLI"}], False])
# ---- elenen kolonlar, cikan satir ----
W = {"tablolar": ["A", "B", "A_URUN"], "tablo": {
    "A": {"kolonlar": ["K1", "K2", "H"], "tum_kolonlar": ["K1", "K2", "K3", "K4"], "kolon_secim": {"mod": "tut", "kolonlar": ["K1", "K2"]}, "ozet": {"satir": 1000},
          "hazirlik": [dict(EK(True), tablo="B")]},
    "B": {"kolonlar": ["MUSTERI_NO", "HEDEF"]},
    "A_URUN": {"kolonlar": ["K1", "K2", "HEDEF"], "sade_kaynak": {"tablo": "A", "turet": ["HEDEF"], "ozet_kimlik": [], "satir": 250}}}}
w = K.tablo_soyu(W)[0]
esit("ELENEN KOLONLAR (eski kayit: iki tablonun simdiki kolonlarindan): kaynagin veri setindeki kolonlarindan uretilen tabloya GECMEYENLER; kaynagin kolon sayisi; CIKAN SATIR = kaynagin satiri − yazilan satir",
     [w["elenen"], w["kaynak"]["kolon"], w["cikan"]], [["K3", "K4"], 4, 750])
W["tablo"]["A_URUN"]["sade_kaynak"].update(elenen=["K4"], kaynak_kolon=9)
w2 = K.tablo_soyu(W)[0]
esit("yazilirken KAYDEDILEN elenen kolonlar ve kolon sayisi onceliklidir", [w2["elenen"], w2["kaynak"]["kolon"]], [["K4"], 9])
W["tablo"]["A_URUN"]["sade_kaynak"]["ozet_kimlik"] = ["K1"]
w3 = K.tablo_soyu(W)[0]
esit("OZETLENMIS tabloda elenen kolon ve cikan satir YAZILMAZ (satirlar birlestigi icin fark cikarilan satir degildir)", [w3["elenen"], w3["cikan"]], [None, None])
W["tablo"]["A_URUN"]["sade_kaynak"]["ozet_kimlik"] = []
W["tablo"]["A"]["ozet"] = {}
esit("kaynagin satir sayisi BILINMIYORSA cikan satir yazilmaz (uydurulmaz); sonuc kaynaktan buyukse de", [K.tablo_soyu(W)[0]["cikan"], K.tablo_soyu(dict(W, tablo=dict(W["tablo"], A=dict(W["tablo"]["A"], ozet={"satir": 100}))))[0]["cikan"]], [None, None])
# ---- akis semasi ----
def sekiller(sema):
    return [(o["tur"], o["metin"].split("\n")) for o in sema["ogeler"] if o["tur"] in ("kutu", "karo", "elips", "paralel") and o["y"] > 180]
tek = T.tablo_akisi_semasi([dict(w, gorunen="A_URUN")], "Deneme")
esit("AKIS SEMASI (satir cikaran TEK adim): ana tabloda satir · kolon ve «Kendi filtresi: Yok»; kolon eleme kutusunda sayi ve adlar; «Hayır»in ucunda CIKAN SATIR ve yuzdesi; uretilen tablo kirmizi dolu",
     [sekiller(tek), [(o["tur"], o.get("zemin"), o["dolgu"]) for o in tek["ogeler"] if o.get("renk") == "kirmizi"]],
     [[("paralel", ["A", "1.000 satır · 4 kolon", "Kendi filtresi: Yok"]), ("kutu", ["Elenen kolon: 2 (4 kolondan)", "K3, K4"]), ("kutu", ["Eşleme: MUSTERI_NO = MUSTERI_NO", "Alınan kolonlar: HEDEF"]), ("paralel", ["B"]),
       ("karo", ["B tablosunda karşılığı var mı?"]), ("elips", ["750 satır çıkarıldı", "(yüzde 75,0)"]), ("paralel", ["A_URUN", "250 satır"])], [("paralel", "kirmizi", True)]])
cok = dict(w, adimlar=w["adimlar"] + [{"tur": "filtre", "metin": "K1 dolu"}], elenen=[])
s_cok = sekiller(T.tablo_akisi_semasi([cok], ""))
esit("SATIR CIKARAN IKI ADIM: adim basina sayi YOK («Satır çıkarılır»); toplam uretilen tabloda; elenen kolon yoksa «Yok»; filtre adimi varken «Kendi filtresi» satiri yazilmaz",
     [s_cok[0], s_cok[1], [x for x in s_cok if x[0] == "elips"], s_cok[-1]],
     [("paralel", ["A", "1.000 satır · 4 kolon"]), ("kutu", ["Elenen kolon: Yok"]), [("elips", ["Satır çıkarılır"]), ("elips", ["Satır çıkarılır"])], ("paralel", [w["gorunen"], "250 satır", "Toplam 750 satır çıkarıldı (yüzde 75,0)"])])
sol = dict(w, adimlar=[dict(w["adimlar"][0], yalniz_eslesen=False)], cikan=0, satir=1000)
s_sol = sekiller(T.tablo_akisi_semasi([sol], ""))
esit("SOL BIRLESIM (satir cikmaz): eslesmede «boş kalır» yazar, «karşılığı var mı?» sorusu ve cikan satir YOKTUR", [[x[0] for x in s_sol], s_sol[2][1][-1]], [["paralel", "kutu", "kutu", "paralel", "paralel"], "Karşılığı olmayan satırda alınan kolonlar boş kalır"])
cokad = dict(w, elenen=["KOLON_%03d" % n for n in range(300)])
kutu = [x for x in sekiller(T.tablo_akisi_semasi([cokad], "")) if x[1][0].startswith("Elenen")][0][1]
esit("COK SAYIDA elenen kolon: sayi TAM yazar; adlar sekil metninin sinirina kadar, ad yarim kesilmez, kalani «(+N kolon daha)»",
     [kutu[0], kutu[1].startswith("KOLON_000, KOLON_001"), kutu[1].endswith(" kolon daha)"), len("\n".join(kutu)) <= 500,
      kutu[1].count("KOLON_") + int(kutu[1].split("(+")[1].split(" ")[0])], ["Elenen kolon: 300 (4 kolondan)", True, True, True, 300])
uzun = dict(w, gorunen="COK_UZUN_ADLI_URETILEN_TABLO_2025_2026_DENEME", adimlar=[dict(w["adimlar"][0], gorunen="COK_UZUN_ADLI_KAYNAK_TABLO_2025_2026_ORNEK")])
u = T.tablo_akisi_semasi([uzun, dict(w)], "")
par = [o for o in u["ogeler"] if o["tur"] == "paralel" and o["y"] > 180]
esit("TABLO ADI SATIRA BOLUNMEZ: tablo kutusunun icindeki genislik en uzun ada yeter (harf basina 9,5 piksel); butun cerceveler AYNI genislikte; sekiller ust uste binmez",
     [all(o["g"] * 0.66 >= len(o["metin"].split("\n")[0]) * 9.5 for o in par), len(set(o["g"] for o in u["ogeler"] if o["tur"] == "cerceve")),
      all(a_["y"] + a_["h"] <= b_["y"] for a_, b_ in zip(*[[o for o in u["ogeler"] if o["tur"] in ("kutu", "karo", "paralel") and o["x"] == 40.0 and o["y"] > 180][i:] for i in (0, 1)])),
      all(o["bas"] in [x["id"] for x in u["ogeler"]] and o["son"] in [x["id"] for x in u["ogeler"]] for o in u["ogeler"] if o["tur"] == "ok")], [True, 1, True, True])
esit("YUZDE: 0 ile 100 arasindaki oran yuvarlamayla 0 ya da 100 GORUNMEZ", [T._ta_yuzde(1, 10 ** 9), T._ta_yuzde(10 ** 9 - 1, 10 ** 9), T._ta_yuzde(0, 5), T._ta_yuzde(5, 5)], ["yüzde 0,1", "yüzde 99,9", "yüzde 0,0", "yüzde 100,0"])
bos = T.tablo_akisi_semasi([], "Deneme")
esit("uretilen tablo YOKKEN: sema bos degil, ne yapilacagini soyleyen tek not; cerceve yok", [bos["cerceve"], [o["metin"].split("\n")[0] for o in bos["ogeler"] if o["tur"] == "not"]], [0, ["Henüz üretilen tablo yok."]])
from fe_agent import calisma_ozeti as CO
esit("CALISMA ADI: numarali calisma «Çalışma N»; numarasiz (eski bicim) kaydin RASTGELE HARFLI kimligi ekrana yazilmaz: «Eski Kayıt»; bos: «Çalışma»",
     [CO.calisma_adi("v9"), CO.calisma_adi("abcdefghi"), CO.calisma_adi("")], ["Çalışma 9", "Eski Kayıt", "Çalışma"])
# ---- adim basina cikan satir (fe_agent/adim_sayim.py; saf kurallar) ----
from fe_agent import adim_sayim as AS
FA = {"tur": "filtre", "kosullar": [{"kolon": "K1", "islem": "dolu", "aile": "metin"}]}
EA = {"tur": "ekle", "tablo": "B", "anahtar": [["K1", "X"]], "kolonlar": [{"kolon": "H", "ad": "H"}], "yalniz_eslesen": True}
ES = dict(EA); ES.pop("yalniz_eslesen")
KA = {"tur": "kolon", "tanim": {"ad": "YENI", "tur": "kural"}}
esit("SATIR CIKARAN ADIMLAR: filtre ve «karşılığı olmayanları çıkar»; yeni kolon ve sol birlesim DEGIL", AS.cikaranlar([KA, FA, ES, EA, {"tur": "filtre", "kosullar": []}]), [1, 3])
esit("SAYIM NE ZAMAN: satir cikaran en az IKI islem (tek adimda YOK; tek adim + «teki kalsın»da VAR; yalniz «teki kalsın»da YOK)",
     [AS.gerekli([FA]), AS.gerekli([FA, EA]), AS.gerekli([FA], True), AS.gerekli([KA], True), AS.gerekli([])], [False, True, True, False, False])
esit("CIFT DIKIS: son sayi yazilan satira ESIT degilse sayilar atilir; artan sayi dizisi tutarsizdir; «teki kalsın»da fark tekrar yuzunden cikandir; ozetlenmis tabloda sinanmaz",
     [AS.degerlendir([100, 60, 40], 40), AS.degerlendir([100, 60, 40], 35, tekrar=True), AS.degerlendir([100, 60, 40], 7, ozetli=True)],
     [{"kaynak": 100, "kalan": [60, 40]}, {"kaynak": 100, "kalan": [60, 40], "tekrar_cikan": 5}, {"kaynak": 100, "kalan": [60, 40]}])
def atar(*a, **k):
    try: AS.degerlendir(*a, **k); return False
    except ValueError: return True
esit("tutmayan sayilar reddedilir", [atar([100, 60, 40], 41), atar([100, 60, 70], 70), atar([100, 60, 40], 45, tekrar=True), atar([100], 100)], [True, True, True, True])
ad_ = [{"tur": "kolon", "ad": "Y"}, {"tur": "filtre", "metin": "a"}, {"tur": "ekle", "tablo": "B", "yalniz_eslesen": False}, {"tur": "ekle", "tablo": "B", "yalniz_eslesen": True}]
esit("ADIMLARA YAZMA: cikan = onceki kalan − bu adimdan sonra kalan; satir cikarmayan adima yazilmaz", [AS.adimlara_yaz(ad_, {"kaynak": 100, "kalan": [60, 45]}), [a.get("cikan") for a in ad_]], [True, [None, 40, None, 15]])
ad2 = [{"tur": "filtre", "metin": "a"}]
esit("sayilan adim sayisi semadakiyle AYNI degilse HICBIRINE yazilmaz", [AS.adimlara_yaz(ad2, {"kaynak": 100, "kalan": [60, 45]}), ad2[0].get("cikan")], [False, None])
esit("adim listesi isin iki listesiyle ayni seyi anlatmiyorsa «uyumlu» degildir", [AS.uyumlu([FA], [], FA["kosullar"]), AS.uyumlu([FA], [], []), AS.uyumlu([FA], [{"ad": "Z"}], FA["kosullar"])], [True, False, False])
# eski kayit (tekrar / sayim alani yok): sema eskisi gibi
esit("ESKI KAYIT: «teki kalsın» bilgisi kaynagin son yazma kaydindan; sayim alani yokken neden bos, adimlarda sayi yok",
     [K.tablo_soyu(W)[0]["tekrar"], K.tablo_soyu(W)[0]["sayim_neden"], K.tablo_soyu(W)[0]["tekrar_cikan"]], [False, "", None])
print("SONUC: %d tamam, %d hata" % tuple(say)); sys.exit(1 if say[1] else 0)
