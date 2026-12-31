# -*- coding: utf-8 -*-
"""fe_agent/gosterge.py - GOSTERGE PANELI: kullanicinin kurdugu, kartlari SURUKLENIP BOYUTLANDIRILAN panolar.

NE
  Bir PANO bir tabloya baglidir ve KARTLARDAN olusur. Her kartin turu, (varsa) kolonlari / olcusu, genisligi (g: 1-4
  sutun), yuksekligi (y: 1-3 satir) ve (istenirse) kullanicinin verdigi ADI vardir; kartlarin SIRASI ekrandaki yeridir.
  Pano BOS acilir: analizleri, SUZMELERI ve adlari kullanici ekler (hazir pano / hazir suzme yok).

VERI NEREDEN
  1) TAM VERI HESABI (KUP; fe_agent/gosterge_spark.py, Spark isi "pano"): tablo BIR KEZ, TAMAMIYLA taranir; donem (ay)
     ve her segment kolonu basina her kolonun sayimlari cikar; tablonun kalici hafizasina yazilir (_kup_yolu). Kup varsa
     BUTUN kartlar kupten kurulur; pano, kullanicinin ekledigi SUZME kartlariyla (donem / segment kolonlari) suzulur
     (suzme yeniden tarama gerektirmez).
     IKI KOLONLU analizler (sacilim, isi haritasi, gruplara gore olcu ...): kolonlardan biri donem ya da segment
     kolonuysa kupten dogrudan; degilse o CIFT ilk kez istenince «Hesapla» ile yalniz o iki kolon taranir ve kupe eklenir.
     KORELASYON MATRISI de istenince bir kez hesaplanir.
  2) Kup yoksa ve tablonun KOLON OZETI varsa (kaynak_sayfa._ozet_hafiza_yolu) ozetten cizilebilen kartlar ozetten kurulur.
  Yuzdelikler (medyan, %25 ...) kupte aralik sayimlarindan YAKLASIK hesaplanir ("yaklasik" isareti); sayimlar, oranlar,
  toplam, ortalama, standart sapma, en kucuk, en buyuk ve korelasyon KESINDIR. Dil modeli kullanilmaz; sayi uretilmez.

KART TURLERI: PALET (ekranin solundaki analiz listesi; gruplar halinde). Her kaydin istedigi kolonlar ve olculer
  PALET'te yazar; kart kolonlari secilmeden de saklanir ("bekliyor") ve kolonlari kartin icinden secilir.

KAYIT: kalici klasorde /gosterge_paneli/panolar/pano_listesi.json ve /gosterge_paneli/panolar/<PANO ADI>.json;
tablonun hesabi /gosterge_paneli/tablolar/<TABLO>/ altinda ayri dosyalarda (hafiza_duzeni.KUP_BOLUM).
"""
import json
import math
import re
import threading
import time
import uuid

from fe_agent import hafiza_duzeni
from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

KLASOR = hafiza_duzeni.PANO_KLASORU             # her pano kendi adiyla bir dosya: /gosterge_paneli/panolar/<PANO>.json
DIZIN = KLASOR + "/" + hafiza_duzeni.PANO_DIZINI # panolarin listesi: [{"id", "ad", "dosya", ...}]
PANO_EN_COK = 100
KART_EN_COK = 60
AD_EN_UZUN = 60
METIN_EN_UZUN = 2000
G_EN_COK, Y_EN_COK = 4, 3
DAGILIM_EN_COK = 12
BOSLAR_EN_COK = 20
OTOMATIK_EN_COK = 12            # otomatik panoda bir turden en cok kart
PASTA_EN_COK = 6
PARETO_EN_COK = 15
FREKANS_EN_COK = 50
TABLO_EN_COK = 200
GRUP_EN_COK = 20                # gruplara gore olcu / isi haritasinda bir eksende en cok deger
KUTU_GRUP_EN_COK = 10
SERI_EN_COK = 5                 # yigilmis sutunda en cok seri (kalani «Diger»)
CAPRAZ_SUTUN = 8
AY_EN_COK = 60
KOR_EN_COK = 12
COKLU_EN_COK = 12               # bir kartta yan yana en cok grafik (secilen kolonlar / kolon ciftleri)
OLCU_KOLON_EN_COK = 30          # sayi kutusunda TEK TEK secilen en cok kolon
OLCU_HEPSI_EN_COK = 300         # sayi kutusunda «Bütün Kolonlar» seciliyken tabloya giren en cok kolon
# HESAP KAPSAMI: tablonun tamami ya da ORNEKLEM (satir duzeyinde rastgele secim; sonuclar agirlikla tablonun tamamina
# olceklenir: bkz. gosterge_spark.ornekle). Yontemler ve hedef satir secenekleri:
ORNEK_YONTEMLER = (("rastgele", "Rastgele"), ("donem", "Her Dönemden Eşit"), ("hedef_donem", "Hedef × Dönem Katmanlı"))
ORNEK_HEDEFLER = (1000000, 10000000, 100000000)
ORNEK_DOSYALAR = (12, 24, 48, 96, 0)    # orneklemde okunacak dosya sayisi secenekleri (0 = butun dosyalar); az dosya = hizli, cok dosya = zamani daha iyi kapsar
ORNEK_DOSYA_VARSAYILAN = 24


def _dosya_adedi(d):
    """Okunacak dosya sayisi: sayi (0 = butun dosyalar). Eski kayitlarda True (secilen dosyalar) / False (hepsi) vardi."""
    if d is True:
        return ORNEK_DOSYA_VARSAYILAN
    try:
        return max(0, int(d or 0))
    except (TypeError, ValueError):
        return 0
ORNEK_TOHUM = 42
ARALIK_SECENEK = (5, 10, 20)    # aralikli kartlarda secilebilen aralik sayisi (kupteki kovalar birlestirilir)
ARALIK_VARSAYILAN = 10
DEGER_SECENEK = 30              # «sayilan deger» seciminde gosterilen en cok deger
SUZ_EN_COK = 300                # bir suzme kartinda gosterilen en cok deger
KUP_SURUM = 2
BOS_DEGER = "(boş)"             # kupte segment / donem kolonunun bos degeri (gosterge_spark.BOS)
S, K, T = "sayisal", "kategorik", "tarih"
GRUP_OLCULER = (("satir", "Satır Sayısı"), ("ort", "Ortalama"), ("toplam", "Toplam"), ("medyan", "Medyan"), ("min", "En Küçük"), ("max", "En Büyük"))
# PALET: soldaki analiz listesi, GRUPLAR halinde. k1 / k2: kartin istedigi kolonlarin siniflari (None: kolon istemez);
# k1_ad / k2_ad: secim kutusunun etiketi; olculer: karttan secilen olcu; kup: yalniz tam veri hesabindan cizilir;
# boyut: varsayilan (genislik, yukseklik).
PALET = (
    {"tur": "olcu", "ad": "Sayı Kutusu", "grup": "Tek Sayı", "aciklama": "Tek sayı: satır, ortalama, toplam, medyan", "boyut": (1, 1)},
    {"tur": "histogram", "ad": "Histogram", "grup": "Sayısal Kolon", "aciklama": "Aralıklara göre satır sayısı", "k1": (S,), "kup": True},
    {"tur": "yogunluk", "ad": "Yoğunluk Grafiği", "grup": "Sayısal Kolon", "aciklama": "Dağılımın alan olarak görünümü", "k1": (S,), "kup": True},
    {"tur": "kumulatif", "ad": "Kümülatif Dağılım", "grup": "Sayısal Kolon", "aciklama": "Bir değerin altındaki satırların payı", "k1": (S,), "kup": True},
    {"tur": "kutu", "ad": "Kutu Grafiği", "grup": "Sayısal Kolon", "aciklama": "Çeyrekler, medyan, ortalama", "k1": (S,), "boyut": (2, 1)},
    {"tur": "yuzdelik", "ad": "Yüzdelik Tablosu", "grup": "Sayısal Kolon", "aciklama": "%1 - %99 yüzdelikleri", "k1": (S,), "kup": True},
    {"tur": "istatistik", "ad": "Özet İstatistikler", "grup": "Sayısal Kolon", "aciklama": "Ortalama, standart sapma, çarpıklık, basıklık", "k1": (S,), "kup": True},
    {"tur": "aykiri", "ad": "Aykırı Değerler", "grup": "Sayısal Kolon", "aciklama": "Çeyrekler arası aralığa göre sınırlar ve dışında kalan satırlar", "k1": (S,), "kup": True, "boyut": (2, 1)},
    {"tur": "dagilim", "ad": "Çubuk Grafik", "grup": "Kategorik Kolon", "aciklama": "Değerlerin satır sayısı", "k1": (K,)},
    {"tur": "pasta", "ad": "Pasta Grafik", "grup": "Kategorik Kolon", "aciklama": "Değerlerin payı", "k1": (K,)},
    {"tur": "pareto", "ad": "Pareto Grafiği", "grup": "Kategorik Kolon", "aciklama": "Değerler çoktan aza ve kümülatif pay", "k1": (K,)},
    {"tur": "agac", "ad": "Ağaç Haritası", "grup": "Kategorik Kolon", "aciklama": "Değerlerin payı, alan olarak", "k1": (K,)},
    {"tur": "frekans", "ad": "Frekans Tablosu", "grup": "Kategorik Kolon", "aciklama": "Değer, satır, oran, kümülatif oran", "k1": (K,)},
    {"tur": "zaman", "ad": "Sütun Grafik", "grup": "Zaman", "aciklama": "Ay ay satır sayısı", "k1": (T,)},
    {"tur": "cizgi", "ad": "Çizgi Grafik", "grup": "Zaman", "aciklama": "Ay ay satır sayısı, çizgiyle", "k1": (T,)},
    {"tur": "alan", "ad": "Alan Grafiği", "grup": "Zaman", "aciklama": "Ay ay satır sayısı, alan olarak", "k1": (T,)},
    {"tur": "birikim", "ad": "Kümülatif Satır", "grup": "Zaman", "aciklama": "Aylar boyunca biriken satır sayısı", "k1": (T,)},
    {"tur": "degisim", "ad": "Aylık Değişim", "grup": "Zaman", "aciklama": "Bir önceki aya göre değişim oranı", "k1": (T,)},
    {"tur": "trend", "ad": "Zamana Göre Ölçü", "grup": "Zaman", "aciklama": "Sayısal kolonun ay ay ortalaması, toplamı, medyanı", "k1": (T,), "k2": (S,),
     "k1_ad": "Tarih Kolonu", "k2_ad": "Ölçülen Kolon", "olculer": ("ort", "toplam", "medyan", "min", "max"), "kup": True},
    {"tur": "sacilim", "ad": "Saçılım Grafiği", "grup": "İki Kolon", "aciklama": "İki sayısal kolonun birlikte dağılımı ve korelasyonu", "k1": (S,), "k2": (S,),
     "k1_ad": "Yatay Kolon", "k2_ad": "Dikey Kolon", "kup": True},
    {"tur": "isi", "ad": "Isı Haritası", "grup": "İki Kolon", "aciklama": "İki kolonun değerlerine göre satır sayısı", "k1": (K, T, S), "k2": (K, T, S),
     "k1_ad": "Yatay Kolon", "k2_ad": "Dikey Kolon", "kup": True},
    {"tur": "kirilim", "ad": "Gruplara Göre Ölçü", "grup": "İki Kolon", "aciklama": "Her grupta satır sayısı ya da sayısal kolonun ortalaması, toplamı", "k1": (K, T), "k2": (S,),
     "k1_ad": "Grup Kolonu", "k2_ad": "Ölçülen Kolon", "olculer": ("satir", "ort", "toplam", "medyan", "min", "max"), "kup": True},
    {"tur": "iliski", "ad": "Aralıklara Göre Ölçü", "grup": "İki Kolon", "aciklama": "Bir sayısal kolon aralıklara bölünür; her aralıkta diğer kolonun ortalaması (biri artarken diğeri nasıl değişiyor)",
     "k1": (S,), "k2": (S,), "k1_ad": "Aralıklanan Kolon", "k2_ad": "Ölçülen Kolon", "olculer": ("ort", "medyan", "toplam", "min", "max"), "kup": True, "aralikli": True},
    {"tur": "kutular", "ad": "Gruplara Göre Kutu Grafiği", "grup": "İki Kolon", "aciklama": "Her grup ya da aralık için sayısal kolonun kutu grafiği", "k1": (K, T, S), "k2": (S,),
     "k1_ad": "Grup Kolonu", "k2_ad": "Ölçülen Kolon", "kup": True, "aralikli": True},
    {"tur": "yigin", "ad": "Yığılmış Sütun", "grup": "İki Kolon", "aciklama": "Her sütunda ikinci kolonun değerlerine göre satır sayısı", "k1": (K, T), "k2": (K,),
     "k1_ad": "Sütun Kolonu", "k2_ad": "Renk Kolonu", "kup": True},
    {"tur": "yigin100", "ad": "Yüzde Yığılmış Sütun", "grup": "İki Kolon", "aciklama": "Her sütunda ikinci kolonun değerlerinin payı", "k1": (K, T), "k2": (K,),
     "k1_ad": "Sütun Kolonu", "k2_ad": "Renk Kolonu", "kup": True},
    {"tur": "capraz", "ad": "Çapraz Tablo", "grup": "İki Kolon", "aciklama": "İki kategorik kolonun değerlerine göre satır sayısı", "k1": (K, T), "k2": (K,),
     "k1_ad": "Satır Kolonu", "k2_ad": "Sütun Kolonu", "kup": True, "boyut": (4, 2)},
    {"tur": "karsilastir", "ad": "İki Kolon Aynı mı", "grup": "İki Kolon", "aciklama": "İki kolonun değerleri kaç satırda aynı, kaç satırda farklı, kaçında boş",
     "k1": (S, K, T, "diger"), "k2": (S, K, T, "diger"), "k1_ad": "Birinci Kolon", "k2_ad": "İkinci Kolon", "kup": True, "boyut": (2, 1)},
    {"tur": "korelasyon", "ad": "Korelasyon Matrisi", "grup": "İki Kolon", "aciklama": "Sayısal kolonların birbirleriyle korelasyonu", "kup": True, "boyut": (2, 2)},
    {"tur": "sfa", "ad": "Tek Değişken Analizi", "grup": "Hedefe Göre", "aciklama": "Kolonun her aralığında satır payı ve hedef oranı; boşlar, IV, Gini, PSI, doğrusal uyum",
     "k1": (S, K, T), "k2": (K,), "k1_ad": "İncelenen Kolon", "k2_ad": "Hedef Kolonu", "kup": True, "aralikli": True, "degerli": True, "hedefli": True, "boyut": (4, 2)},
    {"tur": "oran", "ad": "Aralıklara Göre Oran", "grup": "Hedefe Göre", "aciklama": "Bir kolonun her aralığında / değerinde, diğer kolonun seçilen değerinin (ör. 1) payı",
     "k1": (S, K, T), "k2": (K,), "k1_ad": "Aralıklanan Kolon", "k2_ad": "Oranı Alınan Kolon", "kup": True, "aralikli": True, "degerli": True, "hedefli": True},
    {"tur": "boslar", "ad": "Boş Oranları", "grup": "Tablo Geneli", "aciklama": "Kolonların boş oranları"},
    {"tur": "tablo", "ad": "Kolon Özeti Tablosu", "grup": "Tablo Geneli", "aciklama": "Bütün kolonların özet ölçüleri", "boyut": (4, 2)},
    {"tur": "describe", "ad": "Tanımlayıcı İstatistikler", "grup": "Tablo Geneli", "aciklama": "Sayısal kolonlar: dolu satır, ortalama, standart sapma, çeyrekler, en küçük, en büyük",
     "kup": True, "boyut": (4, 2)},
    {"tur": "describe_k", "ad": "Kategorik Özet", "grup": "Tablo Geneli", "aciklama": "Kategorik kolonlar: dolu satır, farklı değer sayısı, en sık değer ve payı", "kup": True, "boyut": (4, 2)},
    {"tur": "turler", "ad": "Kolon Türleri", "grup": "Tablo Geneli", "aciklama": "Türüne göre kolon sayısı", "boyut": (2, 1)},
    {"tur": "suzme", "ad": "Süzme", "grup": "Pano Öğeleri", "aciklama": "Dönem, segment ya da hedef kolonunun değerlerine göre bütün kartları süzer", "kup": True, "boyut": (4, 1)},
    {"tur": "metin", "ad": "Metin", "grup": "Pano Öğeleri", "aciklama": "Başlık ya da açıklama yazısı", "boyut": (2, 1)},
)
PALET_SOZLUK = dict((p["tur"], p) for p in PALET)
TURLER = dict((p["tur"], p["ad"]) for p in PALET)
VARSAYILAN_BOYUT = dict((p["tur"], p.get("boyut") or (2, 2)) for p in PALET)
DAGILIM_TURLERI, ZAMAN_TURLERI = ("dagilim", "pasta", "pareto", "agac", "frekans"), ("zaman", "cizgi", "alan", "birikim", "degisim")
HAZIR_DEGIL = "Bu analiz tam veri hesabından çizilir; panonun üstünden tam veri hesabını başlatın."
VERI_YOK = "Bu tablonun verisi henüz hesaplanmadı; panonun üstünden tam veri hesabını başlatın."
CIFT_YOK = "Bu kolon çifti henüz hesaplanmadı."
KUP_KUTU = (("min", "En Küçük"), ("p5", "%5"), ("p25", "%25"), ("medyan", "Medyan"), ("ort", "Ortalama"), ("p75", "%75"), ("p95", "%95"), ("max", "En Büyük"))
KUP_TUR_ADI = {"sayisal": "sayısal", "kategorik": "kategorik", "tarih": "tarih", "diger": "diğer"}
YUZDELIKLER = (0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99)
_ISLER = {}                     # tablo -> {"durum": "calisiyor" | "bitti" | "hata" | "durduruldu", "hata", "bas", "bit", "ne"}
_KUP_BELLEK = {}                # tablo -> (zaman, kup): kup dosyasi her istekte yeniden okunmaz
OLCULER = {"satir": "Satır Sayısı", "kolon": "Kolon Sayısı", "tekil": "Farklı Değer Sayısı", "dolu": "Dolu Satır Sayısı", "bos": "Boş Oranı", "ort": "Ortalama",
           "medyan": "Medyan", "min": "En Küçük", "max": "En Büyük", "toplam": "Toplam", "std": "Standart Sapma"}
SAYISAL_OLCULER = ("ort", "medyan", "min", "max")
# olculerin EKRANDAKI sirasi (secim cipleri, kutucuklar ve tablonun sutunlari hep bu sirada; tiklama sirasina gore degil)
OLCU_SIRASI = ("satir", "kolon", "dolu", "bos", "tekil", "ort", "medyan", "std", "min", "max", "toplam")
KUTU_ALANLARI = (("min", "En Küçük"), ("p1", "%1"), ("p5", "%5"), ("medyan", "Medyan"), ("ort", "Ortalama"), ("p95", "%95"), ("p99", "%99"),
                 ("max", "En Büyük"))


# ===========================================================================
# KAYIT
# ===========================================================================
def _yol(kimlik, dizin=None):
    """Panonun dosyasi (adi panonun adidir; listede "dosya" alaninda yazar)."""
    if not re.match(r"^[a-f0-9]{8,32}$", str(kimlik or "")):
        raise AdimHatasi("Pano bulunamadı.")
    dosya = next((x.get("dosya") for x in (_dizin() if dizin is None else dizin) if x["id"] == str(kimlik) and x.get("dosya")), None)
    if not dosya or "/" in dosya:
        raise AdimHatasi("Pano bulunamadı; silinmiş olabilir.")
    return "%s/%s" % (KLASOR, dosya)


def _dizin():
    d = ks._hafiza_dosya_oku(DIZIN)
    return [x for x in d if isinstance(x, dict) and x.get("id")] if isinstance(d, list) else []


def liste():
    """Panolar (yeniden eskiye): [{"id", "ad", "tablo", "kart", "zaman"}]."""
    return sorted(_dizin(), key=lambda x: -(x.get("zaman") or 0))


def _oku(kimlik):
    p = ks._hafiza_dosya_oku(_yol(kimlik))
    if not isinstance(p, dict) or not p.get("id"):
        raise AdimHatasi("Pano bulunamadı; silinmiş olabilir.")
    return p


def _yaz(pano):
    pano["zaman"] = time.time()
    with ks._KILIT:
        tum = _dizin()
        dizin = [x for x in tum if x["id"] != pano["id"]]
        if len(dizin) >= PANO_EN_COK:
            raise AdimHatasi("En çok %d pano saklanır; kullanmadığınız bir panoyu silin." % PANO_EN_COK)
        eski = next((x.get("dosya") for x in tum if x["id"] == pano["id"]), None)
        # dosyanin adi panonun adidir; pano yeniden adlandirildiysa dosya da yeni adiyla yazilir, eskisi silinir
        dosya = hafiza_duzeni.dizin_dosyasi(tum, pano["id"], pano.get("ad") or "pano", ayrilan=(hafiza_duzeni.PANO_DIZINI,))
        if not ks._hafiza_dosya_yaz("%s/%s" % (KLASOR, dosya), json.dumps(pano, ensure_ascii=False, default=str)):
            raise AdimHatasi("Pano saklanamadı (kayıt klasörüne yazılamadı).")
        dizin.append({"id": pano["id"], "ad": pano["ad"], "dosya": dosya, "tablo": ks.gorunen_ad(pano["tablo"]) if pano.get("tablo") else "",
                      "kart": len(pano.get("kartlar") or []), "zaman": pano["zaman"]})
        ks._hafiza_dosya_yaz(DIZIN, json.dumps(dizin, ensure_ascii=False))
        if eski and eski.lower() != dosya.lower() and "/" not in eski:
            ks._hafiza_dosya_sil("%s/%s" % (KLASOR, eski))
    return pano


def sil(kimlik):
    with ks._KILIT:
        tum = _dizin()
        try:
            yol = _yol(kimlik, tum)
        except AdimHatasi:
            yol = None
        ks._hafiza_dosya_yaz(DIZIN, json.dumps([x for x in tum if x["id"] != str(kimlik)], ensure_ascii=False))
        if yol:
            ks._hafiza_dosya_sil(yol)       # panonun dosyasi da silinir (bos dosya birakilmaz)


# ===========================================================================
# TABLONUN OZETI, KUPU VE KOLONLARIN UYGUN KARTLARI
# ===========================================================================
def _ozet(tablo):
    """Tablonun kalici hafizadaki kolon ozeti (ham): {"ozet", "dagilim", "zaman", "kolonlar"}; yoksa None."""
    if not tablo:
        return None
    h = ks._hafiza_dosya_oku(ks._ozet_hafiza_yolu(tablo))
    return h if isinstance(h, dict) and isinstance(h.get("ozet"), dict) and isinstance(h["ozet"].get("kolon"), dict) else None


def _gizli(o):
    return bool((o or {}).get("kimlik")) or (o or {}).get("metin_turu") in ("kimlik", "kisisel")


def _kup_yolu(tablo, dosya=hafiza_duzeni.KUP_HESAP):
    """Tablonun hesabinin dosyasi: /gosterge_paneli/tablolar/<TABLO>/<dosya>.json (dosyalar: hafiza_duzeni.KUP_BOLUM)."""
    return hafiza_duzeni.kup_dosyasi(ks.hafiza_anahtari(tablo), dosya)


def _kup(tablo):
    """Tablonun tam veri hesabi (kup); yoksa None. Hesap ayri dosyalarda durur: kucuk hesap_bilgisi.json her
    istekte okunur; zamani degismedikce bolumler (gruplar, kolon sayimlari, kolon ciftleri ...) yeniden okunmaz."""
    if not tablo:
        return None
    hesap = ks._hafiza_dosya_oku(_kup_yolu(tablo))
    zaman = hesap.get("zaman") if isinstance(hesap, dict) else None
    if not zaman:
        return None
    b = _KUP_BELLEK.get(tablo)
    if b and b[0] == zaman:
        return b[1]
    k = hafiza_duzeni.kup_birlestir(hesap, lambda dosya: ks._hafiza_dosya_oku(_kup_yolu(tablo, dosya)))
    if not isinstance(k, dict) or k.get("surum") != KUP_SURUM or not isinstance(k.get("kolon"), dict) or not isinstance(k.get("gruplar"), list):
        return None
    _KUP_BELLEK[tablo] = (zaman, k)
    return k


def _kup_yaz(tablo, kup):
    kup["zaman"] = time.time()
    for dosya, icerik in hafiza_duzeni.kup_parcala(kup):       # hesap bilgisi en sonda: o yazilinca hesap gecerli
        if not ks._hafiza_dosya_yaz(_kup_yolu(tablo, dosya), json.dumps(icerik, ensure_ascii=False, default=str)):
            raise AdimHatasi("Tam veri hesabı saklanamadı (kayıt klasörüne yazılamadı).")
    _KUP_BELLEK[tablo] = (kup["zaman"], kup)


def _ozet_siniflari(kolon, o, h):
    """Kolon ozetine gore kolonun siniflari (bir kolon hem kategorik hem tarih olabilir) ve sayi kutusu olculeri."""
    siniflar, olculer = [], ["tekil", "bos"]
    if (o or {}).get("tur") == "kategorik" and not _gizli(o) and (h.get("dagilim") or {}).get(kolon):
        siniflar.append(K)
    if (h["ozet"].get("takvim_gun") or {}).get(kolon):
        siniflar.append(T)
    if (o or {}).get("tur") == "sayısal" and not _gizli(o) and o.get("max") is not None:
        siniflar.append(S)
        olculer += [x for x in SAYISAL_OLCULER if o.get(x) is not None]
    return siniflar, olculer


def kolon_bilgisi(h, kolonlar=None, kup=None):
    """Panoda kullanilabilecek kolonlar: [{"ad", "tur", "siniflar", "kartlar", "olculer"}] (panonun kolon kisiti varsa
    yalniz onlar). siniflar: "sayisal" / "kategorik" / "tarih" (kartlarin istedigi sinif bununla eslenir); kartlar:
    kolonun BIRINCI kolon olabildigi kart turleri. Kup varsa kupten; yoksa kolon ozetinden."""
    izinli = set(kolonlar) if kolonlar else None
    cikti = []
    if kup:
        for k, p in kup["kolon"].items():
            if izinli is not None and k not in izinli:
                continue
            ozette = bool(h) and (h["ozet"]["kolon"].get(k) or {}).get("tekil") is not None
            siniflar = [p["tur"]] if p["tur"] in (S, K, T) else ["diger"]       # ("diger": yalniz «Iki Kolon Ayni mi» kartinda secilir)
            olculer = {S: ["dolu", "bos", "ort", "medyan", "min", "max", "toplam", "std"], K: ["tekil", "dolu", "bos"]}.get(p["tur"], ["dolu", "bos"])
            if p["tur"] == K and p.get("sayi"):         # (az sayida farkli SAYI: 0 / 1, taksit sayisi ...: sayisal olculer deger sayimlarindan KESIN)
                olculer = olculer + ["ort", "medyan", "min", "max", "toplam", "std"]
            kayit = {"ad": k, "tur": KUP_TUR_ADI.get(p["tur"], ""), "siniflar": siniflar, "olculer": (["tekil"] if ozette and "tekil" not in olculer else []) + olculer}
            if p["tur"] == K:
                kayit["degerler"] = [[d, _deger_etiketi(p, d)] for d, _n in _deger_sirasi(p)[:DEGER_SECENEK]]
            cikti.append(kayit)
    elif h:
        for k, o in h["ozet"]["kolon"].items():
            if izinli is not None and k not in izinli:
                continue
            siniflar, olculer = _ozet_siniflari(k, o, h)
            cikti.append({"ad": k, "tur": (o or {}).get("tur") or "", "siniflar": siniflar, "olculer": olculer})
    for c in cikti:
        c["kartlar"] = [p["tur"] for p in PALET if p.get("k1") and any(s in p["k1"] for s in c["siniflar"])]
    return cikti


def _deger_sirasi(p):
    """Kategorik kolonun kupteki degerleri, coktan aza: [[deger, satir]] (bos haric)."""
    say = {}
    for x in p["h"]:
        if x[1] is not None:
            say[x[1]] = say.get(x[1], 0) + x[2]
    return sorted(say.items(), key=lambda x: (-x[1], str(x[0])))


def sayilan_deger(p, deger=None):
    """Oran kartinda SAYILAN deger: kullanicinin sectigi; secilmediyse «1» olan deger, o da yoksa en az gorulen deger."""
    sirali = _deger_sirasi(p)
    if deger is not None and any(d == deger for d, _n in sirali):
        return deger
    bir = [d for d, _n in sirali if _deger_etiketi(p, d) == "1"]
    return bir[0] if bir else sirali[-1][0] if sirali else None


def otomatik_kartlar(h, kolonlar=None, kup=None):
    """Tablodan OTOMATIK kart listesi (yalniz istenirse): satir ve kolon sayisi, tarih kolonlarinin aylik seyri, bos
    oranlari, kategorik kolonlarin dagilimi, sayisal kolonlarin histogrami (kup varsa) ve kutu grafigi."""
    bilgi = kolon_bilgisi(h, kolonlar, kup)
    kartlar = [{"tur": "olcu", "olcu": "satir"}, {"tur": "olcu", "olcu": "kolon"}]
    for tur in ("zaman", "boslar", "dagilim") + (("histogram",) if kup else ()) + ("kutu",):
        if tur == "boslar":
            kartlar.append({"tur": "boslar"})
            continue
        kartlar += [{"tur": tur, "kolon": b["ad"]} for b in bilgi if tur in b["kartlar"]][:OTOMATIK_EN_COK]
    return kartlar[:KART_EN_COK - 1] + [{"tur": "tablo"}]        # (kolon ozeti tablosu en sonda)


def _secim_listesi(k, alan, tek, en_cok):
    """Kartin COKLU secimi: k[alan] listesi (yinelenen ve bos atilir); yoksa tek alan (k[tek]). En cok `en_cok` oge."""
    v = k.get(alan)
    ham = [str(x) for x in v if x] if isinstance(v, (list, tuple)) else []
    if not ham and k.get(tek):
        ham = [str(k[tek])]
    cikti = []
    for x in ham:
        if x not in cikti:
            cikti.append(x)
    return cikti[:en_cok]


def alt_kartlar(kart, tum=None):
    """COKLU SECIMLI karti TEK SECIMLI kartlara acar (her biri ayri hesaplanir ve ayni kutuda yan yana cizilir):
    sayi kutusu: her (olcu, kolon); diger kartlar: her (birinci kolon, ikinci kolon) cifti. Tek secimli kart kendisidir.
    tum: panonun butun kolonlari (sayi kutusunda «Bütün Kolonlar» seciliyse kolonlar bunlardir)."""
    tur = kart["tur"]
    temel = dict((a, v) for a, v in kart.items() if a not in ("kolonlar", "kolonlar2", "olculer", "hepsi"))
    if tur == "olcu":
        cikti = []
        kolonlar = list(tum or [])[:OLCU_HEPSI_EN_COK] if kart.get("hepsi") else kart.get("kolonlar") or ([kart["kolon"]] if kart.get("kolon") else [])
        for o in kart.get("olculer") or [kart["olcu"]]:
            if o in ("satir", "kolon"):
                cikti.append(dict((a, v) for a, v in dict(temel, olcu=o).items() if a != "kolon"))
            else:
                cikti += [dict(temel, olcu=o, kolon=a) for a in kolonlar]
        return cikti or [temel]
    pl = PALET_SOZLUK[tur]
    if not pl.get("k1"):
        return [temel]
    k1 = kart.get("kolonlar") or ([kart["kolon"]] if kart.get("kolon") else [])
    k2 = (kart.get("kolonlar2") or ([kart["kolon2"]] if kart.get("kolon2") else [])) if _k2_gerek(kart) else [""]
    if not k1 or not k2:
        return [temel]
    cikti = [dict(temel, kolon=a, **({"kolon2": b} if b else {})) for a in k1 for b in k2 if a != b]
    return cikti[:COKLU_EN_COK] or [temel]


def _acik_kartlar(pano):
    """Panonun kartlari, coklu secimler acilmis olarak (hesap gerekleri her alt kart icin ayri aranir)."""
    return [a for k in pano.get("kartlar") or [] if k.get("tur") in PALET_SOZLUK for a in alt_kartlar(k)]


def _k2_gerek(kart):
    """Kart ikinci kolonu istiyor mu («Gruplara Gore Olcu»de olcu satir sayisiysa istemez)."""
    return bool(PALET_SOZLUK[kart["tur"]].get("k2")) and not (kart["tur"] == "kirilim" and kart.get("olcu") == "satir")


def _eksik(kart):
    """Kartin secimi tamam degil mi (kolonu / boyutu henuz secilmedi: kartin icinden secilir)."""
    tur = kart["tur"]
    if tur == "olcu":
        return any(o not in ("satir", "kolon") for o in (kart.get("olculer") or [kart.get("olcu")])) and not kart.get("kolon") and not kart.get("hepsi")
    if tur == "suzme":
        return not kart.get("boyut")
    return bool(PALET_SOZLUK[tur].get("k1")) and (not kart.get("kolon") or (_k2_gerek(kart) and not kart.get("kolon2")))


def _kart_dogrula(k, bilgi, veri_var):
    """Karti dogrular ve sadelestirir. Veri (kup / ozet) yokken kolon turu sinanamaz (kart oldugu gibi saklanir)."""
    tur = str((k or {}).get("tur") or "")
    if tur not in TURLER:
        raise AdimHatasi("Kart türü geçersiz.")
    pl = PALET_SOZLUK[tur]
    vg, vy = VARSAYILAN_BOYUT[tur]

    def tam(v, varsayilan, en_cok):
        try:
            return max(1, min(en_cok, int(v)))
        except (TypeError, ValueError):
            return varsayilan
    kart = {"id": str(k.get("id") or "")[:20] or uuid.uuid4().hex[:8], "tur": tur, "g": tam(k.get("g"), vg, G_EN_COK), "y": tam(k.get("y"), vy, Y_EN_COK)}
    ad = re.sub(r"\s+", " ", str(k.get("ad") or "")).strip()[:AD_EN_UZUN]
    if ad:
        kart["ad"] = ad                     # kullanicinin verdigi ad
    elif k.get("adsiz"):
        kart["adsiz"] = True                # ad KALDIRILDI: kartta baslik gorunmez
    # COKLU SECIM: «kolonlar» / «kolonlar2» / «olculer» listeleri (tek secimde yalniz kolon / kolon2 / olcu saklanir)
    kolonlar = _secim_listesi(k, "kolonlar", "kolon", OLCU_KOLON_EN_COK if tur == "olcu" else COKLU_EN_COK)
    kolonlar2 = _secim_listesi(k, "kolonlar2", "kolon2", COKLU_EN_COK)
    kolon, kolon2 = (kolonlar or [""])[0], (kolonlar2 or [""])[0]
    b = bilgi.get(kolon)
    if tur == "olcu":
        olculer = _secim_listesi(k, "olculer", "olcu", len(OLCULER))
        if not olculer or any(o not in OLCULER for o in olculer):
            raise AdimHatasi("Sayı kutusunun ölçüsü geçersiz.")
        olculer = sorted(olculer, key=lambda o: OLCU_SIRASI.index(o) if o in OLCU_SIRASI else len(OLCU_SIRASI))       # (hep ayni sirada)
        kart["olcu"] = olcu = olculer[0]
        if len(olculer) > 1:
            kart["olculer"] = olculer
        if k.get("hepsi") and any(o not in ("satir", "kolon") for o in olculer):
            kart["hepsi"] = True            # «Bütün Kolonlar»: olculer panonun BUTUN kolonlari icin (tek tek kolon secimi saklanmaz)
        elif any(o not in ("satir", "kolon") for o in olculer) and kolonlar:        # (kolon henuz secilmediyse kart «bekliyor» olarak saklanir)
            tek = len(olculer) == 1 and len(kolonlar) == 1
            for c in kolonlar:
                bc = bilgi.get(c)
                if veri_var and tek and (bc is None or olcu not in bc["olculer"]):
                    raise AdimHatasi("«%s» kolonu için «%s» hesaplanamıyor." % (c, OLCULER[olcu]))
                if veri_var and bc is None:       # (coklu secimde bir olcu bir kolonda hesaplanamiyorsa o hucre «Yok» yazar)
                    raise AdimHatasi("«%s» kolonu panoda yok." % c)
            kart["kolon"] = kolon
            if len(kolonlar) > 1:
                kart["kolonlar"] = kolonlar
        return kart
    if tur == "suzme":
        if k.get("boyut"):
            kart["boyut"] = str(k["boyut"])[:200]
        return kart
    if tur == "metin":
        kart["metin"] = str(k.get("metin") or "")[:METIN_EN_UZUN]
        return kart
    if pl.get("olculer"):
        olcu = str(k.get("olcu") or pl["olculer"][0])
        if olcu not in pl["olculer"]:
            raise AdimHatasi("«%s» kartının ölçüsü geçersiz." % TURLER[tur])
        kart["olcu"] = olcu
    if pl.get("k1") and kolon:
        for c in kolonlar:
            bc = bilgi.get(c)
            if veri_var and (bc is None or not any(s in pl["k1"] for s in bc["siniflar"])):
                raise AdimHatasi("«%s» kolonu «%s» kartına uygun değil." % (c, TURLER[tur]))
        kart["kolon"] = kolon
        if len(kolonlar) > 1:
            kart["kolonlar"] = kolonlar
    if pl.get("k2") and kolon2 and _k2_gerek(dict(kart, kolon2=kolon2)):
        for c in kolonlar2:
            b2 = bilgi.get(c)
            if veri_var and (b2 is None or not any(s in pl["k2"] for s in b2["siniflar"])):
                raise AdimHatasi("«%s» kolonu «%s» kartının ikinci kolonu olamaz." % (c, TURLER[tur]))
        if not any(x != y for x in (kolonlar or [kolon]) for y in kolonlar2):      # (ayni kolon kendisiyle eslenmez)
            raise AdimHatasi("«%s» kolonu «%s» kartının ikinci kolonu olamaz." % (kolon2, TURLER[tur]))
        kart["kolon2"] = kolon2
        if len(kolonlar2) > 1:
            kart["kolonlar2"] = kolonlar2
    if pl.get("aralikli") and k.get("kova") not in (None, ""):
        try:
            kova = int(k["kova"])
        except (TypeError, ValueError):
            kova = 0
        if kova not in ARALIK_SECENEK:
            raise AdimHatasi("Aralık sayısı %s olabilir." % ", ".join(str(x) for x in ARALIK_SECENEK))
        kart["kova"] = kova
    if pl.get("degerli") and k.get("deger") not in (None, ""):
        kart["deger"] = str(k["deger"])[:200]
    return kart


# ===========================================================================
# ORTAK DONUSUMLER (ozet ve kup ayni bicime cevirir; kart turune gore sekillenir)
# ===========================================================================
def _sayi(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f or f in (float("inf"), float("-inf")):
        return None
    return int(f) if f == int(f) and abs(f) < 1e15 else f


def _m(v):
    """Sayinin ekranda gorunen metni (eksen ve tablo etiketleri icin)."""
    from fe_agent import tam_ozet
    try:
        return tam_ozet._deger_metni(round(float(v), 4))
    except (TypeError, ValueError):
        return str(v)


def _dagilim_verisi(tur, dag, bos, payda, ornekten=False):
    """Kategorik kolonun kart verisi. dag: [[etiket, satir]] (coktan aza); bos: bos satir; payda: toplam satir."""
    payda = payda or 1
    oran = lambda n: round(float(n) / payda, 6)          # noqa: E731
    if tur == "pareto":
        kum, satirlar = 0, []
        for d, n in dag[:PARETO_EN_COK]:
            kum += n
            satirlar.append([d, int(n), oran(n), oran(kum)])
        return {"satirlar": satirlar, "kalan": max(0, len(dag) - PARETO_EN_COK), "deger_sayisi": len(dag), "ornekten": ornekten}
    if tur == "frekans":
        kum, satirlar = 0, []
        for d, n in dag[:FREKANS_EN_COK]:
            kum += n
            satirlar.append([d, int(n), oran(n), oran(kum)])
        kalan = sum(n for _d, n in dag[FREKANS_EN_COK:])
        if kalan:
            satirlar.append(["Diğer (%d değer)" % (len(dag) - FREKANS_EN_COK), int(kalan), oran(kalan), oran(kum + kalan)])
        if bos:
            satirlar.append(["Boş", int(bos), oran(bos), 1.0])
        return {"basliklar": ["Değer", "Satır", "Oran", "Kümülatif Oran"], "bicim": ["metin", "sayi", "oran", "oran"], "satirlar": satirlar, "ornekten": ornekten}
    en_cok = PASTA_EN_COK if tur == "pasta" else DAGILIM_EN_COK
    kalan = sum(int(n) for _d, n in dag[en_cok:])
    return {"satirlar": [[d, int(n), oran(n)] for d, n in dag[:en_cok]], "diger": [len(dag) - min(len(dag), en_cok), kalan, oran(kalan)] if kalan else None,
            "bos": [int(bos), oran(bos)], "deger_sayisi": len(dag), "ornekten": ornekten}


def _zaman_verisi(tur, aylar, ilk=None, son=None):
    """Tarih kolonunun kart verisi. aylar: [[ay, satir]] (sirali)."""
    if tur == "birikim":
        kum, cikti = 0, []
        for ay, n in aylar:
            kum += n
            cikti.append([ay, kum])
        return {"aylar": cikti, "bicim": "sayi", "birim": " satır", "alan": True}
    if tur == "degisim":
        cikti = [[aylar[i][0], round(float(aylar[i][1] - aylar[i - 1][1]) / aylar[i - 1][1], 6)] for i in range(1, len(aylar)) if aylar[i - 1][1]]
        return {"aylar": cikti, "bicim": "oran"} if cikti else {"sorun": "Değişim için en az iki ay gerekir."}
    v = {"aylar": aylar, "ilk": ilk or aylar[0][0], "son": son or aylar[-1][0]}
    if tur == "alan":
        v.update(bicim="sayi", birim=" satır", alan=True)
    return v


def _ozet_verisi(kart, h, kolonlar):
    """Kartin verisi KOLON OZETINDEN (kup yokken; yalniz ozette karsiligi olan kartlar)."""
    oz = h["ozet"]
    satir = int(oz.get("satir") or 0)
    izinli = [k for k in oz["kolon"] if not kolonlar or k in set(kolonlar)]
    tur, kolon = kart["tur"], kart.get("kolon") or ""
    if _eksik(kart):
        return {"bekliyor": True}                   # kolonu henuz secilmedi: kartin icinden secilir
    if PALET_SOZLUK[tur].get("kup"):
        return {"sorun": HAZIR_DEGIL}
    o = oz["kolon"].get(kolon) or {}
    if kolon and kolon not in oz["kolon"]:
        return {"sorun": "«%s» kolonunun özeti yok." % kolon}
    ornekten = bool(o.get("ornekten"))
    if tur == "olcu":
        olcu = kart["olcu"]
        deger = satir if olcu == "satir" else len(izinli) if olcu == "kolon" else o.get("tekil") if olcu == "tekil" else o.get(olcu)
        if deger is None:
            return {"sorun": "«%s» bu kolon için hesaplanmadı." % OLCULER[olcu]}
        return {"deger": _sayi(deger), "bicim": "oran" if olcu == "bos" else "sayi",
                "ornekten": ornekten and olcu in ("tekil", "ort", "medyan"), "yaklasik": bool(o.get("tekil_yaklasik")) and olcu == "tekil"}
    if tur in DAGILIM_TURLERI:
        dag = (h.get("dagilim") or {}).get(kolon)
        if not dag:
            return {"sorun": "«%s» kolonunun değerleri saklanmadı." % kolon}
        payda = int((oz.get("dagilim_payda") or {}).get(kolon) or satir) or 1
        return _dagilim_verisi(tur, [[str(d), int(a)] for d, a in dag], max(0, payda - sum(int(a) for _d, a in dag)), payda, ornekten)
    if tur in ZAMAN_TURLERI:
        gunler = (oz.get("takvim_gun") or {}).get(kolon)
        if not gunler:
            return {"sorun": "«%s» kolonunun takvimi yok." % kolon}
        aylar = {}
        for g, a in gunler:
            aylar[str(g)[:7]] = aylar.get(str(g)[:7], 0) + int(a)
        return _zaman_verisi(tur, [[ay, aylar[ay]] for ay in sorted(aylar)], str(gunler[0][0])[:10], str(gunler[-1][0])[:10])
    if tur == "kutu":
        degerler = [[kod, ad, _sayi(o.get(kod))] for kod, ad in KUTU_ALANLARI if _sayi(o.get(kod)) is not None]
        if len(degerler) < 2:
            return {"sorun": "«%s» kolonunun dağılım ölçüleri hesaplanmadı." % kolon}
        return {"degerler": degerler, "ornekten": ornekten or bool(o.get("yuzdelik_ornekten"))}
    if tur == "tablo":
        # KOLON OZETI TABLOSU: kolon basina tur, farkli deger, bos orani, en kucuk, medyan, en buyuk (ozette olanlar)
        satirlar = []
        for k in izinli[:TABLO_EN_COK]:
            c = oz["kolon"][k] or {}
            gizli = _gizli(c)
            satirlar.append({"ad": k, "tur": c.get("tur") or "", "tekil": c.get("tekil"), "bos": c.get("bos"),
                             "min": None if gizli else c.get("min"), "medyan": None if gizli else c.get("medyan"),
                             "max": None if gizli else c.get("max"), "ornekten": bool(c.get("ornekten"))})
        return {"kolonlar": satirlar, "kolon_sayisi": len(izinli)}
    if tur == "turler":
        say = {}
        for k in izinli:
            say[(oz["kolon"][k] or {}).get("tur") or "diğer"] = say.get((oz["kolon"][k] or {}).get("tur") or "diğer", 0) + 1
        return {"cubuklar": sorted(([a, n] for a, n in say.items()), key=lambda x: (-x[1], x[0])), "bicim": "sayi", "birim": " kolon"}
    satirlar = sorted(([k, float(oz["kolon"][k].get("bos") or 0.0)] for k in izinli if oz["kolon"][k].get("bos") is not None), key=lambda x: (-x[1], x[0]))
    return {"satirlar": [[k, round(v, 6)] for k, v in satirlar[:BOSLAR_EN_COK]], "kolon_sayisi": len(satirlar)}


# ===========================================================================
# KUP: suzme, toplama, yuzdelik
# ===========================================================================
def _ay(v):
    """Donem / ay degerinin gorunen hali: YYYYAA -> YYYY-AA; digerleri oldugu gibi."""
    m = str(v if v is not None else "")
    return m[:4] + "-" + m[4:] if re.match(r"^(19|20)\d{2}(0[1-9]|1[0-2])$", m) else m


def boyutlar(kup):
    """Suzulebilen boyutlar: [{"kod", "ad"}]. "donem": tablonun donem rolu (ay); "s:<kolon>": her segment kolonu."""
    if not kup:
        return []
    return ([{"kod": "donem", "ad": "Dönem (%s)" % ", ".join(kup["donem"])}] if kup.get("donem") else []) \
        + [{"kod": "s:" + k, "ad": k} for k in kup.get("segment") or []]


def _boyut_degeri(kup, kod, d, s):
    return d if kod == "donem" else s[kup["segment"].index(kod[2:])]


def boyut_degerleri(kup, kod):
    """Boyutun degerleri: [[deger, gorunen, satir]] (donem sirali; segment coktan aza)."""
    say = {}
    for g in kup["gruplar"]:
        v = _boyut_degeri(kup, kod, g[0], g[1])
        say[v] = say.get(v, 0) + int(g[2])
    if kod == "donem":
        return sorted(([k, _ay(k), n] for k, n in say.items()), key=lambda x: x[1])[-SUZ_EN_COK:]
    return sorted(([k, str(k), n] for k, n in say.items()), key=lambda x: (-x[2], x[1]))[:SUZ_EN_COK]


def secim(kup, filtre):
    """Panonun kayitli suzmesinin GECERLI hali: {boyut kodu: [degerler]} (kupte olmayan boyut / deger dusurulur; bos
    secim tutulmaz)."""
    filtre = filtre if isinstance(filtre, dict) else {}
    cikti = {}
    for b in boyutlar(kup):
        istenen = set(str(v) for v in (filtre.get(b["kod"]) or []))
        gecerli = [x[0] for x in boyut_degerleri(kup, b["kod"]) if x[0] in istenen] if istenen else []
        if gecerli:
            cikti[b["kod"]] = gecerli
    return cikti


def _secili(kup, sec, d, s):
    return all(_boyut_degeri(kup, kod, d, s) in degerler for kod, degerler in sec.items())


def _bos_sayisal(kova):
    nk = int(kova) + 2
    return {"n": 0, "bos": 0, "t": 0.0, "t2": 0.0, "t3": 0.0, "t4": 0.0, "mn": None, "mx": None, "kova": [0] * nk, "kmn": [None] * nk, "kmx": [None] * nk}


def _sayisal_ekle(c, i, n, t, mn, mx, t2=None, t3=None, t4=None):
    """Sayi kolonunun toplamina bir (kova) kaydi ekler. i: kova no (None = bos deger)."""
    if i is None:
        c["bos"] += n
        return
    i = max(0, min(len(c["kova"]) - 1, int(i)))
    c["n"] += n
    c["kova"][i] += n
    c["t"] += float(t or 0.0)
    c["t2"] += float(t2 or 0.0)
    c["t3"] += float(t3 or 0.0)
    c["t4"] += float(t4 or 0.0)
    if mn is not None:
        c["kmn"][i] = float(mn) if c["kmn"][i] is None else min(c["kmn"][i], float(mn))
        c["kmx"][i] = float(mx) if c["kmx"][i] is None else max(c["kmx"][i], float(mx))
        c["mn"] = float(mn) if c["mn"] is None else min(c["mn"], float(mn))
        c["mx"] = float(mx) if c["mx"] is None else max(c["mx"], float(mx))


def _topla(kup, kolon, gset, bellek=None):
    """Kolonun kupteki sayimlarinin secili gruplardaki toplami. sayisal: {"n", "bos", "t", "t2", "t3", "t4", "mn", "mx",
    "kova": [...], "kmn": [...], "kmx": [...]} (kova 0 = araligin alti, son = ustu); digerleri: {"n", "bos", "deger"}."""
    if bellek is not None and kolon in bellek:
        return bellek[kolon]
    p = kup["kolon"][kolon]
    if p["tur"] == S:
        c = _bos_sayisal(p["kova"])
        for x in p["h"]:
            if gset is None or x[0] in gset:
                _sayisal_ekle(c, x[1], x[2], x[3], x[4], x[5], *x[6:9])
    else:
        c = {"n": 0, "bos": 0, "deger": {}}
        for x in p["h"]:
            if gset is not None and x[0] not in gset:
                continue
            if x[1] is None:
                c["bos"] += x[2]
            else:
                c["n"] += x[2]
                c["deger"][x[1]] = c["deger"].get(x[1], 0) + x[2]
    if bellek is not None:
        bellek[kolon] = c
    return c


def _yuzdelik(c, q):
    """Aralik sayimlarindan YAKLASIK yuzdelik: hedef siranin dustugu kovada, kovanin GERCEK en kucuk ve en buyuk degeri
    arasinda dogrusal."""
    if not c["n"]:
        return None
    hedef, kum = q * c["n"], 0
    for i, adet in enumerate(c["kova"]):
        if not adet:
            continue
        if kum + adet >= hedef:
            a, b = c["kmn"][i], c["kmx"][i]
            return None if a is None else a + (b - a) * max(0.0, min(1.0, (hedef - kum) / float(adet)))
        kum += adet
    return c["mx"]


def _alt_satir(c, deger):
    """Degerin ALTINDA kalan satirlarin YAKLASIK sayisi (kovalarin gercek sinirlari arasinda dogrusal)."""
    toplam = 0.0
    for i, adet in enumerate(c["kova"]):
        a, b = c["kmn"][i], c["kmx"][i]
        if not adet or a is None:
            continue
        toplam += adet if b < deger else 0.0 if a >= deger else adet * (deger - a) / (b - a)
    return toplam


def _deger_olcusu(c, olcu):
    """SAYI DEGERLI kategorik kolonun (az sayida farkli sayi: 0 / 1, taksit sayisi ...) sayisal olcusu; deger
    sayimlarindan KESIN hesaplanir (ort, toplam, medyan, min, max, std). Deger sayi degilse None."""
    try:
        cift = sorted((float(d), n) for d, n in c["deger"].items() if n)
    except (TypeError, ValueError):
        return None
    n = sum(x[1] for x in cift)
    if not n:
        return None
    t = sum(v * a for v, a in cift)
    if olcu == "std":
        return math.sqrt(max(0.0, (sum(v * v * a for v, a in cift) - t * t / n) / (n - 1))) if n > 1 else None
    if olcu == "medyan":
        kum, yari = 0, n / 2.0
        for i, (v, a) in enumerate(cift):
            kum += a
            if kum > yari:
                return v
            if kum == yari:                 # (cift sayida satir ve sinir tam ortada: iki ortadaki degerin ortalamasi)
                return (v + cift[i + 1][0]) / 2.0 if i + 1 < len(cift) else v
        return cift[-1][0]
    return {"ort": t / n, "toplam": t, "min": cift[0][0], "max": cift[-1][0]}.get(olcu)


def _olcu(c, olcu):
    """Sayisal toplamdan olcu: ort, toplam, medyan, min, max, std."""
    if not c["n"]:
        return None
    if olcu == "std":
        return math.sqrt(max(0.0, (c["t2"] - c["t"] * c["t"] / c["n"]) / (c["n"] - 1))) if c["n"] > 1 else None
    return {"ort": c["t"] / c["n"], "toplam": c["t"], "min": c["mn"], "max": c["mx"]}[olcu] if olcu != "medyan" else _yuzdelik(c, 0.5)


def _kutu(c):
    return {"min": c["mn"], "p5": _yuzdelik(c, 0.05), "p25": _yuzdelik(c, 0.25), "medyan": _yuzdelik(c, 0.5), "ort": c["t"] / c["n"],
            "p75": _yuzdelik(c, 0.75), "p95": _yuzdelik(c, 0.95), "max": c["mx"]}


def _deger_etiketi(p, v):
    from fe_agent import tam_ozet
    try:
        return tam_ozet._deger_metni(float(v)) if p.get("sayi") else (tam_ozet._deger_metni(v) if str(v) != "" else "(boş metin)")
    except (TypeError, ValueError):
        return str(v)


def _aralik(p, i):
    """Kova numarasinin gorunen araligi."""
    if i <= 0:
        return "< " + _m(p["lo"])
    if i > p["kova"]:
        return "> " + _m(p["hi"])
    a, b = p["lo"] + (i - 1) * p["w"], min(p["lo"] + i * p["w"], p["hi"] + (1 if p.get("tam") else 0))
    return _m(a) if p.get("tam") and float(p["w"]) == 1.0 else "%s - %s" % (_m(a), _m(b - 1 if p.get("tam") else b))


# ---------------------------------------------------------------------------
# IKI KOLON: ciftin hucreleri (kupten dogrudan ya da hesaplanmis ciftten)
# ---------------------------------------------------------------------------
def _boyut_kodu(kup, kolon):
    """Kolon kupun bir BOYUTU mu (tek kolonlu donem ya da segment kolonu): boyut kodu; degilse None."""
    if list(kup.get("donem") or []) == [kolon]:
        return "donem"
    return "s:" + kolon if kolon in (kup.get("segment") or []) else None


def _cift_kaydi(kup, a, b):
    from fe_agent import gosterge_spark
    return (kup.get("cift") or {}).get(a + gosterge_spark.CIFT_AYRAC + b)


def cift_hazir(kup, a, b):
    """(a, b) cifti cizilebilir mi: biri boyutsa kupten dogrudan; degilse hesaplanmis cift (iki yonden biri) gerekir."""
    return bool(_boyut_kodu(kup, a) or _boyut_kodu(kup, b) or _cift_kaydi(kup, a, b) or _cift_kaydi(kup, b, a))


def _hucre_ekle(hucre, va, vb, deger):
    """Hucreye bir kayit ekler: [satir, Σa, Σa², min a, max a, Σb, Σb², min b, max b, Σab] (toplamlar toplanir)."""
    o = hucre.get((va, vb))
    if o is None:
        hucre[(va, vb)] = list(deger)
        return
    o[0] += deger[0]
    for i in (1, 2, 5, 6, 9):
        if deger[i] is not None:
            o[i] = (o[i] or 0.0) + deger[i]
    for i, f in ((3, min), (4, max), (7, min), (8, max)):
        if deger[i] is not None:
            o[i] = deger[i] if o[i] is None else f(o[i], deger[i])


def _araliklari_birlestir(yan, hucre, istenen):
    """Sayi kolonunun (a yani) kovalarini en cok `istenen` araliga BIRLESTIRIR (komsu kovalar toplanir; sinirlar kovalarin
    sinirlarinda kalir). Doner: (yeni yan, yeni hucreler). Araligin alti (0) ve ustu (son + 1) ayri kalir."""
    if yan["tur"] != S:
        return yan, hucre
    kova = int(yan["kova"])
    kat = int(math.ceil(kova / float(max(1, istenen))))
    if kat <= 1:
        return yan, hucre
    yeni_kova = int(math.ceil(kova / float(kat)))
    yeni = dict(yan, w=yan["w"] * kat, kova=yeni_kova)
    cikti = {}
    for (va, vb), d in hucre.items():
        v = va if va is None else 0 if va <= 0 else yeni_kova + 1 if va > kova else (int(va) - 1) // kat + 1
        _hucre_ekle(cikti, v, vb, d)
    return yeni, cikti


def _cift(kup, a, b, sec):
    """Ciftin secili gruplardaki hucreleri: (a yani, b yani, {(a degeri, b degeri): [satir, Σa, Σa², min a, max a, Σb, Σb²,
    min b, max b, Σab]}). Yan: {"ad", "tur", (kova plani), "sayi"}. Hazir degilse None."""
    kayit, ters = _cift_kaydi(kup, a, b), False
    if kayit is None and _cift_kaydi(kup, b, a) is not None:
        kayit, ters = _cift_kaydi(kup, b, a), True
    hucre = {}
    ekle = lambda va, vb, deger: _hucre_ekle(hucre, va, vb, deger)        # noqa: E731
    if kayit is not None:
        secili = set(i for i, g in enumerate(kayit["gruplar"]) if _secili(kup, sec, g[0], g[1])) if sec else None
        for x in kayit["h"]:
            if secili is not None and x[0] not in secili:
                continue
            d = list(x[3:13]) + [None] * (10 - len(x[3:13]))
            if ters:
                ekle(x[2], x[1], [d[0], d[5], d[6], d[7], d[8], d[1], d[2], d[3], d[4], d[9]])
            else:
                ekle(x[1], x[2], d)
        ya, yb = (kayit["b"], kayit["a"]) if ters else (kayit["a"], kayit["b"])
        return dict(ya, ad=a), dict(yb, ad=b), hucre
    ka, kb = _boyut_kodu(kup, a), _boyut_kodu(kup, b)
    if not ka and not kb:
        return None
    gruplar = kup["gruplar"]
    gset = set(i for i, g in enumerate(gruplar) if _secili(kup, sec, g[0], g[1])) if sec else None
    bv = lambda kod, g: (lambda v: None if v == BOS_DEGER else v)(_boyut_degeri(kup, kod, g[0], g[1]))       # noqa: E731
    yan_b = lambda kod: {"tur": T if kod == "donem" else K, "boyut": True}                                    # noqa: E731

    def kolon_yani(kolon):
        p = kup["kolon"].get(kolon) or {}
        return dict((k, v) for k, v in p.items() if k != "h") if p.get("tur") in (S, K, T) else None
    if ka and kb:
        for i, g in enumerate(gruplar):
            if gset is None or i in gset:
                ekle(bv(ka, g), bv(kb, g), [int(g[2])] + [None] * 9)
        return dict(yan_b(ka), ad=a), dict(yan_b(kb), ad=b), hucre
    boyut, diger, boyut_a = (ka, b, True) if ka else (kb, a, False)
    yd = kolon_yani(diger)
    if yd is None:
        return None
    for x in kup["kolon"][diger]["h"]:
        if gset is not None and x[0] not in gset:
            continue
        vb_, sayisal = bv(boyut, gruplar[x[0]]), yd["tur"] == S and x[1] is not None
        st = [x[3], x[6] if len(x) > 6 else None, x[4], x[5]] if sayisal else [None] * 4
        if boyut_a:
            ekle(vb_, x[1], [x[2], None, None, None, None] + st + [None])
        else:
            ekle(x[1], vb_, [x[2]] + st + [None] * 5)
    return (dict(yan_b(boyut), ad=a), dict(yd, ad=b), hucre) if boyut_a else (dict(yd, ad=a), dict(yan_b(boyut), ad=b), hucre)


def _yan_etiket(yan, v):
    if v is None:
        return "Boş"
    return _aralik(yan, int(v)) if yan["tur"] == S else _ay(v) if yan["tur"] == T else (str(v) if yan.get("boyut") else _deger_etiketi(yan, v))


def _yan_degerleri(yan, toplam, en_cok, uclar=False):
    """Yanin gosterilecek degerleri (sirali): sayisal -> araliktaki kovalar (uclar: araligin alti / ustu da, satiri
    varsa); tarih -> son AY_EN_COK ay (sirali); kategorik -> en cok satirli en_cok deger. toplam: {deger: satir}. Bos
    deger (None) listede yer almaz."""
    if yan["tur"] == S:
        kova = int(yan["kova"])
        return ([0] if uclar and toplam.get(0) else []) + list(range(1, kova + 1)) + ([kova + 1] if uclar and toplam.get(kova + 1) else [])
    dolu = [v for v in toplam if v is not None]
    if yan["tur"] == T:
        return sorted(dolu, key=_ay)[-AY_EN_COK:]
    return sorted(dolu, key=lambda v: (-toplam[v], str(v)))[:en_cok]


def _gruplu(yan_b, hucre):
    """a degerine gore b SAYI kolonunun toplamlari: {a degeri: sayisal toplam}."""
    cikti = {}
    for (va, vb), d in hucre.items():
        c = cikti.get(va)
        if c is None:
            c = cikti[va] = _bos_sayisal(yan_b["kova"])
        _sayisal_ekle(c, vb, d[0], d[5], d[7], d[8], d[6])
    return cikti


def _spearman(hucre):
    """Sira korelasyonu (Spearman), IKI SAYI kolonunun aralik hucrelerinden YAKLASIK: her araligin sirasi, o araliga
    dusen satirlarin ORTA SIRASIdir (ayni araliktaki satirlar esit sayilir); katsayi bu siralarin korelasyonudur."""
    na, nb, toplam = {}, {}, 0
    for (va, vb), d in hucre.items():
        if va is not None and vb is not None:
            na[va] = na.get(va, 0) + d[0]
            nb[vb] = nb.get(vb, 0) + d[0]
            toplam += d[0]
    if toplam < 2 or len(na) < 2 or len(nb) < 2:
        return None

    def siralar(say):
        kum, cikti = 0, {}
        for v in sorted(say):
            cikti[v] = kum + (say[v] + 1) / 2.0
            kum += say[v]
        return cikti
    ra, rb = siralar(na), siralar(nb)
    st = [0, 0.0, 0.0, 0.0, 0.0, 0.0]
    for (va, vb), d in hucre.items():
        if va is not None and vb is not None:
            x, y, n = ra[va], rb[vb], d[0]
            st = [st[0] + n, st[1] + n * x, st[2] + n * y, st[3] + n * x * x, st[4] + n * y * y, st[5] + n * x * y]
    return _korelasyon(*st)


def _cramers_v(hucre):
    """Iki KATEGORIK kolonun iliski gucu (Cramér's V; 0 - 1), butun degerlerin capraz sayimindan (bos haric): kesin."""
    ra, rb, toplam = {}, {}, 0
    for (va, vb), d in hucre.items():
        if va is not None and vb is not None:
            ra[va] = ra.get(va, 0) + d[0]
            rb[vb] = rb.get(vb, 0) + d[0]
            toplam += d[0]
    k = min(len(ra), len(rb)) - 1
    if not toplam or k < 1:
        return None
    ki = toplam * (sum(float(d[0]) ** 2 / (ra[va] * rb[vb]) for (va, vb), d in hucre.items() if va is not None and vb is not None and d[0]) - 1.0)
    return math.sqrt(max(0.0, ki) / (toplam * k))


def _korelasyon(n, sx, sy, sxx, syy, sxy):
    try:
        payda = (n * sxx - sx * sx) * (n * syy - sy * sy)
        return max(-1.0, min(1.0, (n * sxy - sx * sy) / math.sqrt(payda))) if n > 1 and payda > 0 else None
    except (TypeError, ValueError, ZeroDivisionError):
        return None


# ---------------------------------------------------------------------------
# TEK DEGISKEN ANALIZI (hedefe gore): araliklarda satir payi ve hedef orani; IV, AUC / Gini, PSI, dogrusal uyum
# ---------------------------------------------------------------------------
def _psi(kup, kolon, sec):
    """Kolonun dagiliminin ILK ve SON donem arasindaki kaymasi (PSI; kupun kovalari / degerleri uzerinden, bos dahil).
    Donem boyutu yoksa ya da secimde tek donem varsa None."""
    if not kup.get("donem"):
        return None
    p, donem = kup["kolon"][kolon], {}
    for x in p["h"]:
        g = kup["gruplar"][x[0]]
        if _secili(kup, sec, g[0], g[1]):
            d = donem.setdefault(g[0], {})
            d[x[1]] = d.get(x[1], 0) + x[2]
    sirali = sorted((d for d in donem if d != BOS_DEGER), key=_ay)
    if len(sirali) < 2:
        return None
    ilk, son = donem[sirali[0]], donem[sirali[-1]]
    anahtarlar = set(ilk) | set(son)
    n1, n2, k = float(sum(ilk.values())), float(sum(son.values())), len(anahtarlar)
    if not n1 or not n2:
        return None
    toplam = 0.0
    for a in anahtarlar:
        p1, p2 = (ilk.get(a, 0) + 0.5) / (n1 + 0.5 * k), (son.get(a, 0) + 0.5) / (n2 + 0.5 * k)
        toplam += (p2 - p1) * math.log(p2 / p1)
    return {"deger": toplam, "ilk": _ay(sirali[0]), "son": _ay(sirali[-1])}


def _sfa(kup, kart, ya, yb, hucre, sec):
    """Kolonun (a) HEDEFE (b; sayilan deger) gore tek degisken analizi. Sayi kolonu, kupteki komsu kovalar birlestirilerek
    YAKLASIK ESIT SATIRLI araliklara bolunur. Doner: {"satirlar": [[aralik, satir, pay, sayilan, oran, ortalama deger]],
    "bos": [satir, pay, sayilan, oran] | None, "tablo": [[ad, deger, bicim]], "uyum": [aralik basina dogrusal uyum] | None,
    "sayilan", "genel"}. Sayimlar ve oranlar kesin; IV / AUC / Gini / PSI araliklar uzerinden hesaplanir."""
    pb = kup["kolon"][kart["kolon2"]]
    sayilan = sayilan_deger(pb, kart.get("deger"))
    if sayilan is None:
        return {"sorun": "«%s» kolonunun değeri yok." % kart["kolon2"]}
    top = {}                    # a degeri -> [satir, sayilan, Σa, min a, max a]   (hedefi dolu satirlar)
    for (va, vb), d in hucre.items():
        if vb is None:
            continue
        o = top.setdefault(va, [0, 0, 0.0, None, None])
        o[0] += d[0]
        o[1] += d[0] if vb == sayilan else 0
        if d[1] is not None:
            o[2] += d[1]
            o[3] = d[3] if o[3] is None else min(o[3], d[3])
            o[4] = d[4] if o[4] is None else max(o[4], d[4])
    bos = top.pop(None, None)
    toplam = sum(o[0] for o in top.values()) + (bos[0] if bos else 0)
    if not top or not toplam:
        return {"sorun": "Seçimde iki kolonu da dolu satır yok."}
    sayisal = ya["tur"] == S
    if sayisal:
        # yaklasik esit satirli araliklar: sirali kovalar, hedef satira ulasana kadar birlestirilir
        adet, hedef = int(kart.get("kova") or ARALIK_VARSAYILAN), 0
        dolu = sum(o[0] for o in top.values())
        gruplar, simdiki, simdiki_n = [], [], 0
        for v in sorted(top):
            simdiki.append(v)
            simdiki_n += top[v][0]
            if simdiki_n >= dolu / float(adet) and len(gruplar) < adet - 1:
                gruplar.append(simdiki)
                simdiki, simdiki_n = [], 0
        if simdiki:
            gruplar.append(simdiki)
    else:
        sirali = _yan_degerleri(ya, dict((v, o[0]) for v, o in top.items()), GRUP_EN_COK)
        gruplar = [[v] for v in sirali]
        kalan = [v for v in top if v not in set(sirali)]
        if kalan:
            gruplar.append(kalan)
    satirlar = []
    for g in gruplar:
        n, isabet, sx = sum(top[v][0] for v in g), sum(top[v][1] for v in g), sum(top[v][2] for v in g)
        if sayisal:
            mn, mx = min(top[v][3] for v in g if top[v][3] is not None), max(top[v][4] for v in g if top[v][4] is not None)
            etiket = _m(mn) if mn == mx else "%s - %s" % (_m(mn), _m(mx))
        else:
            etiket = _yan_etiket(ya, g[0]) if len(g) == 1 else "Diğer (%d değer)" % len(g)
        satirlar.append([etiket, int(n), round(float(n) / toplam, 6), int(isabet), round(float(isabet) / n, 6), _sayi(sx / n) if sayisal and n else None])
    isabet_t = sum(s[3] for s in satirlar) + (bos[1] if bos else 0)
    iyi_t = toplam - isabet_t
    tablo = [["Boş Satır", int(bos[0]) if bos else 0, "sayi"], ["Boş Oranı", round(float(bos[0]) / toplam, 6) if bos else 0.0, "oran"]]
    if bos and bos[0]:
        tablo.append(["Boşlarda Hedef Oranı", round(float(bos[1]) / bos[0], 6), "oran"])
    if sayisal:
        tablo += [["En Küçük", _sayi(min(o[3] for o in top.values() if o[3] is not None)), "sayi"], ["En Büyük", _sayi(max(o[4] for o in top.values() if o[4] is not None)), "sayi"]]
    tablo.append(["Genel Hedef Oranı", round(float(isabet_t) / toplam, 6), "oran"])
    if isabet_t and iyi_t:
        # IV: araliklar (ve bos) uzerinden; bos hucreye karsi 0,5 duzeltmesi
        parcalar = [(s[3], s[1] - s[3]) for s in satirlar] + ([(bos[1], bos[0] - bos[1])] if bos and bos[0] else [])
        k = len(parcalar)
        iv = 0.0
        for kotu, iyi in parcalar:
            dk, di = (kotu + 0.5) / (isabet_t + 0.5 * k), (iyi + 0.5) / (iyi_t + 0.5 * k)
            iv += (dk - di) * math.log(dk / di)
        tablo.append(["IV", round(iv, 4), "sayi"])
        if sayisal:
            # AUC: araliklar siraliyken, sayilan bir satirin sayilmayan bir satirdan daha ust aralikta olma olasiligi (esitlik yarim)
            alt_iyi, auc = 0.0, 0.0
            for s in satirlar:
                auc += s[3] * (alt_iyi + 0.5 * (s[1] - s[3]))
                alt_iyi += s[1] - s[3]
            pay_k, pay_i = sum(s[3] for s in satirlar), sum(s[1] - s[3] for s in satirlar)
            if pay_k and pay_i:
                auc /= float(pay_k) * pay_i
                tablo += [["AUC", round(auc, 4), "sayi"], ["Gini", round(abs(2 * auc - 1), 4), "sayi"]]
    psi = _psi(kup, kart["kolon"], sec)
    if psi:
        tablo.append(["PSI (%s → %s)" % (psi["ilk"], psi["son"]), round(psi["deger"], 4), "sayi"])
    uyum = None
    if sayisal and len(satirlar) >= 2:
        # satir sayisiyla agirlikli dogrusal uyum: hedef orani ~ a + b x araligin ortalama degeri
        w, xs, ys = [s[1] for s in satirlar], [s[5] for s in satirlar], [s[4] for s in satirlar]
        sw = float(sum(w))
        mx_, my_ = sum(a * b for a, b in zip(w, xs)) / sw, sum(a * b for a, b in zip(w, ys)) / sw
        sxx = sum(a * (b - mx_) ** 2 for a, b in zip(w, xs))
        if sxx > 0:
            egim = sum(a * (b - mx_) * (c - my_) for a, b, c in zip(w, xs, ys)) / sxx
            uyum = [round(max(0.0, min(1.0, my_ + egim * (x - mx_))), 6) for x in xs]
    return {"satirlar": satirlar, "bos": [int(bos[0]), round(float(bos[0]) / toplam, 6), int(bos[1]), round(float(bos[1]) / bos[0], 6)] if bos and bos[0] else None,
            "tablo": tablo, "uyum": uyum, "sayilan": _deger_etiketi(pb, sayilan), "genel": round(float(isabet_t) / toplam, 6), "sayisal": sayisal}


# ===========================================================================
# KART VERISI: KUPTEN
# ===========================================================================
def _kup_verisi(kart, kup, sec, kolonlar, h, bellek):
    """Kartin verisi KUPTEN (tablonun tamami; sec: gecerli suzme)."""
    gset = set(i for i, g in enumerate(kup["gruplar"]) if _secili(kup, sec, g[0], g[1])) if sec else None
    if "satir" not in bellek:
        bellek["satir"] = int(sum(g[2] for i, g in enumerate(kup["gruplar"]) if gset is None or i in gset))
    satir = bellek["satir"]
    izinli = [k for k in kup["kolon"] if not kolonlar or k in set(kolonlar)]
    tur, kolon, kolon2 = kart["tur"], kart.get("kolon") or "", kart.get("kolon2") or ""
    if _eksik(kart):
        return {"bekliyor": True}
    if tur == "suzme":
        kod = kart["boyut"]
        b = [x for x in boyutlar(kup) if x["kod"] == kod]
        if not b:
            return {"sorun": "Bu süzmenin kolonu tam veri hesabında dönem ya da segment değil. Kaynak Tablolar sayfasında rolü seçip hesabı yenileyin."}
        return {"boyut": kod, "boyut_ad": b[0]["ad"], "degerler": boyut_degerleri(kup, kod), "secili": list(sec.get(kod) or [])}
    if tur == "olcu" and kart["olcu"] in ("satir", "kolon"):
        return {"deger": satir if kart["olcu"] == "satir" else len(izinli), "bicim": "sayi", "ornekten": False, "yaklasik": False}
    for k in (kolon, kolon2 if _k2_gerek(kart) else ""):
        if k and k not in kup["kolon"]:
            return {"sorun": "«%s» kolonu tam veri hesabında yok; hesabı yenileyin." % k}
    pl = PALET_SOZLUK[tur]
    for k, siniflar in ((kolon, pl.get("k1")), (kolon2 if _k2_gerek(kart) else "", pl.get("k2"))):
        if k and siniflar and kup["kolon"][k]["tur"] not in siniflar:        # (hesap yenilenince kolonun turu degismis olabilir)
            return {"sorun": "«%s» kolonu bu analize uygun değil (tam veri hesabında türü: %s)." % (k, KUP_TUR_ADI.get(kup["kolon"][k]["tur"], "diğer"))}
    if not satir:
        return {"sorun": "Seçilen süzmede satır yok."}
    topla = lambda k: _topla(kup, k, gset, bellek.setdefault("kolon", {}))        # noqa: E731
    p = kup["kolon"].get(kolon) or {}
    oran = lambda n: round(float(n) / satir, 6)                                   # noqa: E731
    if tur == "olcu":
        olcu, c = kart["olcu"], topla(kolon)
        if olcu in ("bos", "dolu"):
            return {"deger": oran(c["bos"]) if olcu == "bos" else int(c["n"]), "bicim": "oran" if olcu == "bos" else "sayi", "ornekten": False, "yaklasik": False}
        if olcu == "tekil":
            if p["tur"] == K:
                return {"deger": len([1 for n in c["deger"].values() if n]), "bicim": "sayi", "ornekten": False, "yaklasik": False}
            o = (h["ozet"]["kolon"].get(kolon) or {}) if h else {}
            if sec or o.get("tekil") is None:
                return {"sorun": "Farklı değer sayısı süzülmüş veride yalnız kategorik kolonlarda hesaplanır." if sec else "Farklı değer sayısı bu kolon için hesaplanmadı."}
            return {"deger": _sayi(o["tekil"]), "bicim": "sayi", "ornekten": bool(o.get("ornekten")), "yaklasik": bool(o.get("tekil_yaklasik"))}
        deger = _olcu(c, olcu) if p["tur"] == S else _deger_olcusu(c, olcu) if p["tur"] == K and p.get("sayi") else None
        if deger is None:
            return {"sorun": "«%s» bu kolon için hesaplanamıyor." % OLCULER[olcu]}
        return {"deger": _sayi(deger), "bicim": "sayi", "ornekten": False, "yaklasik": olcu == "medyan" and p["tur"] == S}
    if tur in DAGILIM_TURLERI:
        c = topla(kolon)
        dag = sorted(([_deger_etiketi(p, d), int(n)] for d, n in c["deger"].items() if n), key=lambda x: (-x[1], x[0]))
        return _dagilim_verisi(tur, dag, int(c["bos"]), satir)
    if tur in ZAMAN_TURLERI:
        aylar = {}
        for d, n in topla(kolon)["deger"].items():
            ay = _ay(d)[:7]
            if re.match(r"^(19|20)\d{2}-(0[1-9]|1[0-2])$", ay) and n:
                aylar[ay] = aylar.get(ay, 0) + int(n)
        if not aylar:
            return {"sorun": "«%s» kolonunda geçerli tarih yok." % kolon}
        return _zaman_verisi(tur, [[ay, aylar[ay]] for ay in sorted(aylar)])
    if tur in ("kutu", "histogram", "yogunluk", "kumulatif", "yuzdelik", "istatistik", "aykiri"):
        c = topla(kolon)
        if not c["n"]:
            return {"sorun": "«%s» kolonunun seçimde dolu değeri yok." % kolon}
        kova = int(p["kova"])
        if tur == "kutu":
            ham = _kutu(c)
            return {"degerler": [[kod, ad, _sayi(ham[kod])] for kod, ad in KUP_KUTU if ham[kod] is not None], "ornekten": False, "yaklasik": True}
        if tur == "histogram":
            return {"kovalar": [[_sayi(p["lo"] + (i - 1) * p["w"]), _sayi(p["lo"] + i * p["w"]), int(c["kova"][i])] for i in range(1, kova + 1)],
                    "alt": int(c["kova"][0]), "ust": int(c["kova"][kova + 1]), "n": int(c["n"]), "bos": int(c["bos"]), "tam": bool(p.get("tam")),
                    "birer": bool(p.get("tam")) and float(p["w"]) == 1.0, "min": _sayi(c["mn"]), "max": _sayi(c["mx"])}
        if tur == "yogunluk":
            return {"aylar": [[_aralik(p, i), int(c["kova"][i])] for i in range(1, kova + 1)], "bicim": "sayi", "birim": " satır", "alan": True}
        if tur == "kumulatif":
            kum, noktalar = c["kova"][0], []
            for i in range(1, kova + 1):
                kum += c["kova"][i]
                noktalar.append(["≤ " + _m(p["lo"] + i * p["w"] - (1 if p.get("tam") else 0)), round(float(kum) / c["n"], 6)])
            return {"aylar": noktalar, "bicim": "oran"}
        if tur == "yuzdelik":
            return {"basliklar": ["Yüzdelik", "Değer"], "bicim": ["metin", "sayi"], "yaklasik": True,
                    "satirlar": [["%" + _m(q * 100), _sayi(_yuzdelik(c, q))] for q in YUZDELIKLER]}
        ort, m2 = c["t"] / c["n"], c["t2"] / c["n"] - (c["t"] / c["n"]) ** 2
        if tur == "istatistik":
            m3 = c["t3"] / c["n"] - 3 * ort * c["t2"] / c["n"] + 2 * ort ** 3
            m4 = c["t4"] / c["n"] - 4 * ort * c["t3"] / c["n"] + 6 * ort ** 2 * c["t2"] / c["n"] - 3 * ort ** 4
            sifir = m2 <= abs(ort) ** 2 * 1e-12                        # (sabit kolon: sekil olculeri tanimsiz)
            satirlar = [["Dolu Satır", int(c["n"]), "sayi"], ["Boş Satır", int(c["bos"]), "sayi"], ["Boş Oranı", oran(c["bos"]), "oran"], ["Ortalama", _sayi(ort), "sayi"],
                        ["Standart Sapma", _sayi(_olcu(c, "std")), "sayi"], ["En Küçük", _sayi(c["mn"]), "sayi"], ["Medyan (yaklaşık)", _sayi(_yuzdelik(c, 0.5)), "sayi"],
                        ["En Büyük", _sayi(c["mx"]), "sayi"], ["Toplam", _sayi(c["t"]), "sayi"],
                        ["Çarpıklık", None if sifir else _sayi(m3 / m2 ** 1.5), "sayi"], ["Basıklık", None if sifir else _sayi(m4 / m2 ** 2 - 3), "sayi"]]
            return {"basliklar": ["Ölçü", "Değer"], "bicim": ["metin", "hucre"], "satirlar": [[a, [d, b]] for a, d, b in satirlar if d is not None]}
        q1, q3 = _yuzdelik(c, 0.25), _yuzdelik(c, 0.75)
        alt, ust = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        n_alt, n_ust = int(round(_alt_satir(c, alt))), int(round(c["n"] - _alt_satir(c, ust)))
        return {"basliklar": ["Alt Sınır", "Üst Sınır", "Alt Sınırın Altında", "Üst Sınırın Üstünde", "Aykırı Oranı"], "bicim": ["sayi", "sayi", "sayi", "sayi", "oran"],
                "satirlar": [[_sayi(alt), _sayi(ust), n_alt, n_ust, round(float(n_alt + n_ust) / c["n"], 6)]], "yaklasik": True}
    if tur == "kirilim" and kart.get("olcu") == "satir":
        c = topla(kolon)
        sirali = sorted(c["deger"].items(), key=lambda x: _ay(x[0])) if p["tur"] == T else sorted(c["deger"].items(), key=lambda x: (-x[1], str(x[0])))
        en_cok = AY_EN_COK if p["tur"] == T else GRUP_EN_COK
        return {"cubuklar": [[_ay(d) if p["tur"] == T else _deger_etiketi(p, d), int(n)] for d, n in sirali[-en_cok:] if n] if p["tur"] == T
                else [[_deger_etiketi(p, d), int(n)] for d, n in sirali[:en_cok] if n], "bicim": "sayi", "birim": " satır", "kalan": max(0, len(sirali) - en_cok)}
    if tur in ("sacilim", "isi", "kirilim", "trend", "kutular", "yigin", "yigin100", "capraz", "iliski", "oran", "sfa"):
        cift = _cift(kup, kolon, kolon2, sec)
        if cift is None:
            return {"sorun": CIFT_YOK, "hesap_gerek": True}
        ya, yb, hucre = cift
        if pl.get("aralikli") and tur != "sfa":
            ya, hucre = _araliklari_birlestir(ya, hucre, int(kart.get("kova") or ARALIK_VARSAYILAN))
        if tur == "sfa":
            return _sfa(kup, kart, ya, yb, hucre, sec)
        if tur == "oran":
            # her aralikta / degerde, ikinci kolonun SAYILAN degerinin payi (payda: ikinci kolonu dolu satirlar)
            pb = kup["kolon"][kolon2]
            sayilan = sayilan_deger(pb, kart.get("deger"))
            if sayilan is None:
                return {"sorun": "«%s» kolonunun değeri yok." % kolon2}
            dolu, isabet = {}, {}
            for (va, vb), d in hucre.items():
                if va is None or vb is None:
                    continue
                dolu[va] = dolu.get(va, 0) + d[0]
                if vb == sayilan:
                    isabet[va] = isabet.get(va, 0) + d[0]
            degerler = [v for v in _yan_degerleri(ya, dolu, GRUP_EN_COK, uclar=True) if dolu.get(v)]
            if not degerler:
                return {"sorun": "Seçimde iki kolonu da dolu satır yok."}
            toplam = sum(dolu.values())
            return {"aylar": [[_yan_etiket(ya, v), round(float(isabet.get(v, 0)) / dolu[v], 6), [int(isabet.get(v, 0)), int(dolu[v])]] for v in degerler], "bicim": "oran",
                    "sayilan": _deger_etiketi(pb, sayilan), "genel": round(float(sum(isabet.values())) / toplam, 6), "sutun": ya["tur"] == K}
        ta, tb = {}, {}
        for (va, vb), d in hucre.items():
            ta[va] = ta.get(va, 0) + d[0]
            tb[vb] = tb.get(vb, 0) + d[0]
        if tur in ("sacilim", "isi"):
            xa, xb = _yan_degerleri(ya, ta, GRUP_EN_COK), _yan_degerleri(yb, tb, GRUP_EN_COK)
            ia, ib = dict((v, i) for i, v in enumerate(xa)), dict((v, i) for i, v in enumerate(xb))
            hucreler, disarida, st = [], 0, [0, 0.0, 0.0, 0.0, 0.0, 0.0]
            for (va, vb), d in sorted(hucre.items(), key=lambda x: str(x[0])):
                if va is None or vb is None:
                    continue
                if d[9] is not None:
                    st = [st[0] + d[0], st[1] + d[1], st[2] + d[5], st[3] + d[2], st[4] + d[6], st[5] + d[9]]
                if va in ia and vb in ib:
                    hucreler.append([ia[va], ib[vb], int(d[0])])
                else:
                    disarida += d[0]
            if not hucreler:
                return {"sorun": "Seçimde iki kolonu da dolu satır yok."}
            eksen = lambda yan, degerler: {"ad": yan["ad"], "etiketler": [_yan_etiket(yan, v) for v in degerler], "sayisal": yan["tur"] == S}     # noqa: E731
            r = _korelasyon(*st) if tur == "sacilim" and st[0] else None
            sp = _spearman(hucre) if ya["tur"] == S and yb["tur"] == S else None
            cv = _cramers_v(hucre) if ya["tur"] != S and yb["tur"] != S else None
            return {"x": eksen(ya, xa), "y": eksen(yb, xb), "hucreler": sorted(hucreler), "en_cok": max(x[2] for x in hucreler),
                    "n": int(sum(x[2] for x in hucreler)), "disarida": int(disarida), "r": None if r is None else round(r, 4),
                    "spearman": None if sp is None else round(sp, 4), "cramers_v": None if cv is None else round(cv, 4)}
        if tur in ("kirilim", "trend", "kutular", "iliski"):
            if yb["tur"] != S:
                return {"sorun": "«%s» sayısal bir kolon değil." % kolon2}
            gr = _gruplu(yb, hucre)
            degerler = [v for v in _yan_degerleri(ya, dict((v, c["n"]) for v, c in gr.items()), KUTU_GRUP_EN_COK if tur == "kutular" else GRUP_EN_COK, uclar=tur == "iliski") if v in gr and gr[v]["n"]]
            if not degerler:
                return {"sorun": "Seçimde «%s» kolonunun dolu değeri yok." % kolon2}
            if tur == "kutular":
                return {"gruplar": [[_yan_etiket(ya, v), int(gr[v]["n"]), dict((k, _sayi(x)) for k, x in _kutu(gr[v]).items() if x is not None)] for v in degerler],
                        "kalan": max(0, len([1 for v in gr if v is not None and gr[v]["n"]]) - len(degerler)), "yaklasik": True}
            olcu = kart["olcu"]
            if tur == "iliski":
                # araliklanan kolonun her araliginda olculen kolonun olcusu; korelasyon ciftin toplamlarindan (kesin)
                st = [0, 0.0, 0.0, 0.0, 0.0, 0.0]
                for (va, vb), d in hucre.items():
                    if va is not None and vb is not None and d[9] is not None:
                        st = [st[0] + d[0], st[1] + d[1], st[2] + d[5], st[3] + d[2], st[4] + d[6], st[5] + d[9]]
                r, sp = (_korelasyon(*st) if st[0] else None), _spearman(hucre)
                return {"aylar": [[_yan_etiket(ya, v), _sayi(_olcu(gr[v], olcu)), [int(gr[v]["n"])]] for v in degerler], "bicim": "sayi", "birim": "",
                        "yaklasik": olcu == "medyan", "r": None if r is None else round(r, 4), "spearman": None if sp is None else round(sp, 4), "sutun": False}
            seri = [[_yan_etiket(ya, v), _sayi(_olcu(gr[v], olcu))] for v in degerler]
            if tur == "trend":
                return {"aylar": seri, "bicim": "sayi", "birim": "", "yaklasik": olcu == "medyan"}
            return {"cubuklar": seri, "bicim": "sayi", "birim": "", "yaklasik": olcu == "medyan",
                    "kalan": max(0, len([1 for v in gr if v is not None and gr[v]["n"]]) - len(degerler))}
        xa, xb = _yan_degerleri(ya, ta, GRUP_EN_COK), _yan_degerleri(yb, tb, CAPRAZ_SUTUN if tur == "capraz" else SERI_EN_COK)
        if not xa or not xb:
            return {"sorun": "Seçimde iki kolonu da dolu satır yok."}
        sayim = lambda va, vb: int((hucre.get((va, vb)) or [0])[0])                # noqa: E731
        cv = _cramers_v(hucre)
        cv = None if cv is None else round(cv, 4)
        diger = [sum(d[0] for (va, vb), d in hucre.items() if va == a_ and vb is not None and vb not in set(xb)) for a_ in xa]
        if tur == "capraz":
            basliklar = [kolon] + [_yan_etiket(yb, v) for v in xb] + (["Diğer"] if any(diger) else []) + ["Toplam"]
            satirlar = []
            for i, a_ in enumerate(xa):
                sira = [sayim(a_, v) for v in xb] + ([int(diger[i])] if any(diger) else [])
                satirlar.append([_yan_etiket(ya, a_)] + sira + [sum(sira)])
            return {"basliklar": basliklar, "bicim": ["metin"] + ["sayi"] * (len(basliklar) - 1), "satirlar": satirlar, "kalan": max(0, len([1 for v in ta if v is not None]) - len(xa)), "cramers_v": cv}
        seriler = [[_yan_etiket(yb, v), [sayim(a_, v) for a_ in xa]] for v in xb] + ([["Diğer", [int(x) for x in diger]]] if any(diger) else [])
        return {"x": [_yan_etiket(ya, v) for v in xa], "seriler": seriler, "yuzde": tur == "yigin100", "cramers_v": cv}
    if tur == "korelasyon":
        kor = kup.get("kor") or {}
        istenen = [k for k in izinli if kup["kolon"][k]["tur"] == S][:KOR_EN_COK]
        if len(istenen) < 2:
            return {"sorun": "Korelasyon için en az iki sayısal kolon gerekir."}
        sira = dict((k, i) for i, k in enumerate(kor.get("kolonlar") or []))
        if any(k not in sira for k in istenen):
            return {"sorun": "Korelasyon matrisi henüz hesaplanmadı.", "hesap_gerek": True}
        secili = set(i for i, g in enumerate(kor["gruplar"]) if _secili(kup, sec, g[0], g[1])) if sec else None
        top = {}
        for x in kor["h"]:
            if secili is None or x[0] in secili:
                o = top.setdefault((x[1], x[2]), [0, 0.0, 0.0, 0.0, 0.0, 0.0])
                for i in range(6):
                    o[i] += x[3 + i] or 0
        matris = []
        for a in istenen:
            sat = []
            for b in istenen:
                i, j = sira[a], sira[b]
                o = top.get((i, j)) if i < j else top.get((j, i))
                r = 1.0 if a == b else None if not o else _korelasyon(o[0], o[1], o[2], o[3], o[4], o[5]) if i < j else _korelasyon(o[0], o[2], o[1], o[4], o[3], o[5])
                sat.append(None if r is None else round(r, 4))
            matris.append(sat)
        return {"kolonlar": istenen, "r": matris}
    if tur == "karsilastir":
        # iki kolonun degerleri satir satir ayni mi: tablonun tamaminda ayrica sayilir (gosterge_spark.esitlik)
        from fe_agent import gosterge_spark
        es = kup.get("esit") or {}
        kayit, ters = es.get(kolon + gosterge_spark.CIFT_AYRAC + kolon2), False
        if kayit is None:
            kayit, ters = es.get(kolon2 + gosterge_spark.CIFT_AYRAC + kolon), True
        if kayit is None:
            return {"sorun": "Bu iki kolonun karşılaştırması henüz hesaplanmadı.", "hesap_gerek": True}
        top = [0, 0, 0, 0, 0]
        for x in kayit["h"]:
            g = kayit["gruplar"][x[0]]
            if _secili(kup, sec, g[0], g[1]):
                top = [top[i] + x[1 + i] for i in range(5)]
        if ters:
            top[3], top[4] = top[4], top[3]
        n = sum(top) or 1
        adlar = ["Aynı", "Farklı", "İkisi de boş", "Yalnız %s boş" % kolon, "Yalnız %s boş" % kolon2]
        return {"satirlar": [[adlar[i], int(top[i]), round(float(top[i]) / n, 6)] for i in range(5) if top[i] or i < 2], "diger": None, "bos": [0, 0.0], "deger_sayisi": 5, "ornekten": False,
                "benzerlik": round(float(top[0]) / (top[0] + top[1]), 6) if top[0] + top[1] else None}
    if tur == "describe":
        # pandas describe gibi: sayisal kolonlarin dolu satiri, ortalamasi, standart sapmasi, ceyrekleri (ceyrekler yaklasik)
        satirlar = []
        for k in izinli:
            c = topla(k) if kup["kolon"][k]["tur"] == S else None
            if c and c["n"]:
                satirlar.append([k, int(c["n"]), oran(c["bos"]), _sayi(c["t"] / c["n"]), _sayi(_olcu(c, "std")), _sayi(c["mn"]), _sayi(_yuzdelik(c, 0.25)), _sayi(_yuzdelik(c, 0.5)),
                                 _sayi(_yuzdelik(c, 0.75)), _sayi(c["mx"])])
        if not satirlar:
            return {"sorun": "Seçimde dolu değeri olan sayısal kolon yok."}
        return {"basliklar": ["Kolon", "Dolu Satır", "Boş Oranı", "Ortalama", "Standart Sapma", "En Küçük", "%25", "Medyan", "%75", "En Büyük"],
                "bicim": ["metin", "sayi", "oran"] + ["sayi"] * 7, "satirlar": satirlar[:TABLO_EN_COK], "yaklasik": True}
    if tur == "describe_k":
        satirlar = []
        for k in izinli:
            c = topla(k) if kup["kolon"][k]["tur"] == K else None
            dolu = [(d, n) for d, n in (c or {}).get("deger", {}).items() if n]
            if dolu:
                d, n = sorted(dolu, key=lambda x: (-x[1], str(x[0])))[0]
                satirlar.append([k, int(c["n"]), oran(c["bos"]), len(dolu), _deger_etiketi(kup["kolon"][k], d), int(n), oran(n)])
        if not satirlar:
            return {"sorun": "Seçimde dolu değeri olan kategorik kolon yok."}
        return {"basliklar": ["Kolon", "Dolu Satır", "Boş Oranı", "Farklı Değer", "En Sık Değer", "En Sık Değerin Satırı", "En Sık Değerin Payı"],
                "bicim": ["metin", "sayi", "oran", "sayi", "metin", "sayi", "oran"], "satirlar": satirlar[:TABLO_EN_COK]}
    if tur == "turler":
        say = {}
        for k in izinli:
            ad = KUP_TUR_ADI.get(kup["kolon"][k]["tur"], "diğer")
            say[ad] = say.get(ad, 0) + 1
        return {"cubuklar": sorted(([a, n] for a, n in say.items()), key=lambda x: (-x[1], x[0])), "bicim": "sayi", "birim": " kolon"}
    if tur == "tablo":
        satirlar = []
        for k in izinli[:TABLO_EN_COK]:
            pk, c = kup["kolon"][k], topla(k)
            o = (h["ozet"]["kolon"].get(k) or {}) if h and not sec else {}
            sayisal = pk["tur"] == S and c["n"]
            satirlar.append({"ad": k, "tur": KUP_TUR_ADI.get(pk["tur"], ""), "tekil": len([1 for n in c["deger"].values() if n]) if pk["tur"] == K else o.get("tekil"),
                             "bos": oran(c["bos"]), "min": _sayi(c["mn"]) if sayisal else None,
                             "medyan": _sayi(_yuzdelik(c, 0.5)) if sayisal else None, "max": _sayi(c["mx"]) if sayisal else None, "ornekten": False})
        return {"kolonlar": satirlar, "kolon_sayisi": len(izinli)}
    satirlar = sorted(([k, float(topla(k)["bos"]) / satir] for k in izinli), key=lambda x: (-x[1], x[0]))
    return {"satirlar": [[k, round(v, 6)] for k, v in satirlar[:BOSLAR_EN_COK]], "kolon_sayisi": len(satirlar)}


def kart_verisi(kart, h, kolonlar=None, kup=None, sec=None, bellek=None):
    """Kartin cizilecek verisi; veri / kolon yoksa {"sorun": neden}. Kup varsa kupten (suzmeyle), yoksa kolon ozetinden."""
    if kart["tur"] == "metin":
        return {"metin": kart.get("metin") or ""}
    if kup:
        return _kup_verisi(kart, kup, sec or {}, kolonlar, h, bellek if bellek is not None else {})
    if not h:
        return {"bekliyor": True} if _eksik(kart) else {"sorun": VERI_YOK}
    return _ozet_verisi(kart, h, kolonlar)


def varsayilan_baslik(kart, kup=None):
    """Kartin KODLA kurulan adi (kullanici ad vermediyse bu gorunur)."""
    tur, a, b = kart["tur"], kart.get("kolon"), kart.get("kolon2")
    k1, k2, ol = kart.get("kolonlar") or [], kart.get("kolonlar2") or [], kart.get("olculer") or []
    adlar = lambda l: ", ".join(l[:3]) + (" ve %d kolon daha" % (len(l) - 3) if len(l) > 3 else "")       # noqa: E731
    if tur == "olcu" and kart.get("hepsi"):
        return TURLER[tur] + ": Bütün Kolonlar"
    if tur == "olcu" and (len(ol) > 1 or len(k1) > 1):          # (coklu sayi kutusu: tek kolonsa kolonun adi)
        return TURLER[tur] + ": " + adlar(k1) if len(k1) > 1 else (a if a and any(o not in ("satir", "kolon") for o in ol or [kart["olcu"]]) else TURLER[tur])
    if len(k1) > 1 or len(k2) > 1:                              # (coklu kart: kartin turu ve kolonlari)
        return "%s: %s" % (TURLER[tur], adlar(k1 or [a])) + ((" / " + adlar(k2 or [b])) if b and _k2_gerek(kart) else "")
    if tur == "olcu":
        return OLCULER[kart["olcu"]] + ((": " + a) if a else "")
    if tur == "metin":
        return ""
    if tur == "sfa" and a and b:
        return "%s (hedef: %s)" % (a, b)
    if tur == "suzme":
        return next((x["ad"] for x in boyutlar(kup) if x["kod"] == kart.get("boyut")), "") or TURLER[tur]
    if tur == "oran" and a and b:
        return "%s oranı / %s" % (b, a)
    if tur in ("kirilim", "trend", "iliski") and a:
        olcu = dict(GRUP_OLCULER)[kart.get("olcu") or "ort"]
        return "%s: %s" % (olcu, a) if kart.get("olcu") == "satir" else ("%s: %s / %s" % (olcu, b, a) if b else TURLER[tur])
    if a and b:
        return "%s / %s" % (a, b)
    return a or TURLER[tur]


def kart_basligi(kart, kup=None):
    """Kartta gorunen ad: kullanicinin verdigi ad; ad KALDIRILDIYSA bos; yoksa kodla kurulan ad."""
    return kart["ad"] if kart.get("ad") else "" if kart.get("adsiz") else varsayilan_baslik(kart, kup)


# ===========================================================================
# ISLEMLER
# ===========================================================================
def _ad(ad):
    ad = re.sub(r"\s+", " ", str(ad or "")).strip()
    if not ad or len(ad) > AD_EN_UZUN:
        raise AdimHatasi("Panonun adı 1-%d karakter olmalı." % AD_EN_UZUN)
    return ad


def _kartlari_kur(ham, h, kolonlar, kup=None):
    bilgi = dict((b["ad"], b) for b in kolon_bilgisi(h, kolonlar, kup))
    kartlar, gorulen = [], set()
    for k in (ham or [])[:KART_EN_COK]:
        kart = _kart_dogrula(k if isinstance(k, dict) else {}, bilgi, bool(h or kup))
        while kart["id"] in gorulen:
            kart["id"] = uuid.uuid4().hex[:8]
        gorulen.add(kart["id"])
        kartlar.append(kart)
    return kartlar


def olustur(ad, tablo="", kolonlar=None, otomatik=False):
    """Yeni pano (BOS). tablo verilirse o tabloya baglanir. otomatik: tablonun (kalan) kolonlari icin kartlar hazir gelir
    (yalniz istenirse; veri yoksa hesap bitince: "otomatik_bekliyor").
    kolonlar: panonun kullanabilecegi kolonlar (tablonun konfigurasyonunda KALAN kolonlar; None = hepsi)."""
    tablo = str(tablo or "")
    h, kup = _ozet(tablo), _kup(tablo)
    kolonlar = [str(k) for k in kolonlar] if kolonlar else None
    hazir = bool(h or kup)
    pano = {"id": uuid.uuid4().hex[:12], "ad": _ad(ad), "tablo": tablo, "kolonlar": kolonlar,
            "kartlar": _kartlari_kur(otomatik_kartlar(h, kolonlar, kup) if otomatik and hazir else [], h, kolonlar, kup), "olusturma": time.time()}
    if otomatik and not hazir:
        pano["otomatik_bekliyor"] = True
    return _yaz(pano)["id"]


def kaydet(kimlik, ad=None, kartlar=None, tablo=None, kolonlar=None):
    """Panonun adini, tablosunu ve / veya kartlarini (sirasi, boyutlari, adlariyla) kaydeder. Yalniz verilenler degisir.
    Suzme karti kaldirilan boyutun suzmesi de kalkar."""
    pano = _oku(kimlik)
    if ad is not None:
        pano["ad"] = _ad(ad)
    if tablo is not None and str(tablo) != pano.get("tablo"):
        pano["tablo"], pano["kolonlar"], pano["kartlar"] = str(tablo), [str(k) for k in kolonlar] if kolonlar else None, []
        pano.pop("filtre", None)
    if kartlar is not None:
        pano["kartlar"] = _kartlari_kur(kartlar, _ozet(pano.get("tablo")), pano.get("kolonlar"), _kup(pano.get("tablo")))
        pano.pop("otomatik_bekliyor", None)
        kartli = set(k.get("boyut") for k in pano["kartlar"] if k["tur"] == "suzme")
        pano["filtre"] = dict((kod, v) for kod, v in (pano.get("filtre") or {}).items() if kod in kartli)
    _yaz(pano)


def filtre_kaydet(kimlik, filtre):
    """Panonun suzmesini kaydeder: {boyut kodu: [degerler]} (bos liste = o boyutta hepsi). Yalniz panoda SUZME KARTI
    olan boyutlar suzulur."""
    pano = _oku(kimlik)
    kup = _kup(pano.get("tablo"))
    if not kup:
        raise AdimHatasi("Süzme tam veri hesabından yapılır; önce tam veri hesabını başlatın.")
    kartli = set(k.get("boyut") for k in pano.get("kartlar") or [] if k.get("tur") == "suzme")
    pano["filtre"] = dict((kod, v) for kod, v in secim(kup, filtre).items() if kod in kartli)
    _yaz(pano)


# ===========================================================================
# TAM VERI HESABI (Spark isi "pano")
# ===========================================================================
def _calisma_tablosu(durum, tablo):
    """Acik calismadaki tablo kaydi (kalan kolonlar ve roller buradan); yoksa None."""
    if durum is None or not tablo:
        return None
    try:
        veri = ks._oku(ks._klasor(durum))
    except Exception:           # pylint: disable=broad-except
        return None
    t = (veri.get("tablo") or {}).get(tablo)
    return t if isinstance(t, dict) and tablo in (veri.get("tablolar") or []) else None


def _roller(t):
    """Tablonun kupu belirleyen rolleri: {"donem": [...], "segment": [...], "hedef": [...]}."""
    r = ks.roller(t)
    # (KIRILIM rolundeki kolon da panoda suzme boyutudur: satir duzeyinde segment gibi davranir)
    return {"donem": list(r["donem"]["kolonlar"]), "segment": list(r["segment"]["kolonlar"]) + [k for k in r["kirilim"]["kolonlar"] if k not in r["segment"]["kolonlar"]],
            "hedef": list(r["hedef"]["kolonlar"])}


def _boyut_kolonlari(rol):
    """Kupun donem disindaki BOYUTLARI: segment kolonlari ve hedef kolonlari (hedef boyut oldugu icin her kolonun hedefe
    gore analizi ayri tarama gerektirmez)."""
    return list(rol["segment"]) + [k for k in rol["hedef"] if k not in rol["segment"] and k not in rol["donem"]]


def pano_gerekleri(pano, kup=None):
    """Panodaki kartlarin tam veride AYRICA hesaplanmasi gerekenleri: ([kolon ciftleri], korelasyon gerekli mi).
    kup verilirse yalniz kupte OLMAYANLAR (biri donem / segment olan cift kupten dogrudan cizilir)."""
    ciftler, kor = [], False
    for k in _acik_kartlar(pano):
        tur = k.get("tur")
        if tur == "korelasyon":
            if kup:
                istenen = [c for c in kup["kolon"] if kup["kolon"][c]["tur"] == S and (not pano.get("kolonlar") or c in pano["kolonlar"])][:KOR_EN_COK]
                kor = kor or (len(istenen) >= 2 and any(c not in ((kup.get("kor") or {}).get("kolonlar") or []) for c in istenen))
            else:
                kor = True
            continue
        a, b = k.get("kolon"), k.get("kolon2")
        if tur == "karsilastir" or tur not in PALET_SOZLUK or not PALET_SOZLUK[tur].get("k2") or not a or not b or not _k2_gerek(k) or [a, b] in ciftler:
            continue
        if kup and (cift_hazir(kup, a, b) or any((kup["kolon"].get(c) or {}).get("tur") not in (S, K, T) for c in (a, b))):
            continue
        ciftler.append([a, b])
    return ciftler, kor


def pano_esitlikleri(pano, kup=None):
    """Panodaki «Iki Kolon Ayni mi» kartlarinin kolon ciftleri (kup verilirse yalniz HESAPLANMAMIS olanlar): [[a, b]]."""
    from fe_agent import gosterge_spark
    es, cikti = (kup or {}).get("esit") or {}, []
    for k in _acik_kartlar(pano):
        a, b = k.get("kolon"), k.get("kolon2")
        if k.get("tur") == "karsilastir" and a and b and [a, b] not in cikti \
                and not (kup and (a + gosterge_spark.CIFT_AYRAC + b in es or b + gosterge_spark.CIFT_AYRAC + a in es)):
            cikti.append([a, b])
    return cikti


def kapsam_dogrula(kapsam, rol):
    """Kullanicinin sectigi hesap kapsami -> None (TAM VERI) ya da {"yontem", "hedef"} (ORNEKLEM). Yontemin istedigi rol
    (donem / hedef) tabloda secili degilse nedenini soyler."""
    if not isinstance(kapsam, dict) or kapsam.get("tur") != "ornek":
        return None
    yontem = str(kapsam.get("yontem") or "")
    if yontem not in dict(ORNEK_YONTEMLER):
        raise AdimHatasi("Örnekleme yöntemi geçersiz.")
    try:
        hedef = int(kapsam.get("hedef"))
    except (TypeError, ValueError):
        hedef = 0
    if hedef not in ORNEK_HEDEFLER:
        raise AdimHatasi("Örneklemin hedef satır sayısı geçersiz.")
    if yontem in ("donem", "hedef_donem") and not rol["donem"]:
        raise AdimHatasi("«%s» için tablonun dönem kolonu seçilmiş olmalı (Kaynak Tablolar > 04)." % dict(ORNEK_YONTEMLER)[yontem])
    if yontem == "hedef_donem" and not rol["hedef"]:
        raise AdimHatasi("«%s» için tablonun hedef kolonu seçilmiş olmalı (Kaynak Tablolar > 04)." % dict(ORNEK_YONTEMLER)[yontem])
    dosya = _dosya_adedi(kapsam.get("dosya", ORNEK_DOSYA_VARSAYILAN))
    if dosya not in ORNEK_DOSYALAR:
        raise AdimHatasi("Örneklemde okunacak dosya sayısı geçersiz.")
    return {"yontem": yontem, "hedef": hedef, "dosya": int(dosya)}      # dosya: okunacak dosya sayisi (0 = butun dosyalar)


def hesap_istegi(durum, tablo, ciftler=(), kor=False, yeniden=False, pano_kolonlari=None, esitlikler=(), kapsam=None):
    """Spark isinin istegi. Kup yoksa / eskiyse / kapsami degistiyse / yeniden istenirse KUP; kup guncelse yalniz eksik
    kolon ciftleri, korelasyon ve karsilastirmalar (kup orneklemdense AYNI orneklemden). kapsam: {"tur": "tam"} ya da
    {"tur": "ornek", "yontem", "hedef"}; None = kupun kapsami korunur (kup yoksa tam veri). Doner: istek ya da None."""
    from fe_agent import sozluk, sunucu_tablo
    if sunucu_tablo.sunucu_mu(tablo):
        raise AdimHatasi("Tam veri hesabı şimdilik yalnız Dataiku veri setlerinde çalışır; sunucu tablosunda henüz yok.")
    t = _calisma_tablosu(durum, tablo)
    if t is None:
        raise AdimHatasi("Tam veri hesabı için tablo açık çalışmada olmalı (kalan kolonlar ve dönem / segment oradan okunur). "
                         "Kaynak Tablolar sayfasında tabloyu ekleyin.")
    kolonlar = list(t.get("kolonlar") or [])
    if not kolonlar:
        raise AdimHatasi("Tablonun kolonları okunamadı.")
    r = ks.roller(t)
    rol = _roller(t)
    kup = _kup(tablo)
    mevcut = dict(dict((k, kup["ornek"].get(k)) for k in ("yontem", "hedef")), dosya=_dosya_adedi(kup["ornek"].get("dosya"))) if kup and kup.get("ornek") else None
    istenen = mevcut if kapsam is None else kapsam_dogrula(kapsam, rol)
    guncel = bool(kup) and list(kup.get("kolonlar") or []) == kolonlar and (kup.get("rol") or {}) == rol and istenen == mevcut
    boyutlu = _boyut_kolonlari(rol)         # kupun boyutlari: segment kolonlari ve HEDEF kolonlari (her biri ayri suzulur / kirilir)
    boyut_kolonlari = set(boyutlu) | (set(rol["donem"]) if len(rol["donem"]) == 1 else set())      # (bunlarla cift kupten dogrudan cizilir)
    ciftler = [list(c) for c in ciftler if len(c) == 2 and c[0] in kolonlar and c[1] in kolonlar and c[0] != c[1] and not (set(c) & boyut_kolonlari)]
    kor_kolonlari = lambda adlar: [k for k in adlar if not pano_kolonlari or k in pano_kolonlari]         # noqa: E731
    esitlikler = [list(c) for c in esitlikler if len(c) == 2 and c[0] in kolonlar and c[1] in kolonlar and c[0] != c[1]]
    if guncel and not yeniden:
        esitlikler = pano_esitlikleri({"kartlar": [{"tur": "karsilastir", "kolon": a, "kolon2": b} for a, b in esitlikler]}, kup)
        eksik = [c for c in ciftler if not cift_hazir(kup, c[0], c[1]) and all(kup["kolon"].get(k, {}).get("tur") in (S, K, T) for k in c)]
        kor_ist = kor_kolonlari([k for k in kup["kolon"] if kup["kolon"][k]["tur"] == S])[:KOR_EN_COK] if kor else []
        if not eksik and len(kor_ist) < 2 and not esitlikler:
            return None
        plan = dict((k, dict((a, v) for a, v in kup["kolon"][k].items() if a != "h")) for k in set(x for c in eksik for x in c) | set(kor_ist))
        ek = {"kup": False, "kolonlar": kolonlar, "donem": rol["donem"], "segment": list(kup.get("segment") or []), "rol": rol, "ciftler": eksik,
              "kor": kor_ist if len(kor_ist) >= 2 else [], "esitlikler": esitlikler, "plan": plan}
        if kup.get("ornek"):                    # (kup orneklemden: ek analizler de ayni olasiliklarla ayni orneklemden)
            ek["ornek"] = dict((k, v) for k, v in kup["ornek"].items() if k != "satir")
            ek["ornek"]["hedef_kolon"] = rol["hedef"]
        return ek
    h = _ozet(tablo)
    gizli = set(r["kimlik"]["kolonlar"])
    for k in kolonlar:
        try:
            if sozluk._pii_ad_mi(k) or (h and _gizli(h["ozet"]["kolon"].get(k))):
                gizli.add(k)
        except Exception:       # pylint: disable=broad-except
            pass
    gizli -= set(rol["donem"]) | set(boyutlu)
    istek = {"kup": True, "kolonlar": kolonlar, "gizli": sorted(gizli), "donem": rol["donem"], "segment": boyutlu, "rol": rol, "ciftler": ciftler,
             "kor": kor_kolonlari(kolonlar) if kor else [], "esitlikler": esitlikler}
    if h and h["ozet"].get("tam") and h["ozet"].get("satir"):
        istek["satir_bilinen"] = int(h["ozet"]["satir"])        # (kolon ozetinden: is satirlari ayrica saymaz)
    if istenen:
        istek["ornek"] = dict(istenen, tohum=ORNEK_TOHUM, hedef_kolon=rol["hedef"])
    return istek


def ilerleme(kosu):
    """Suren Spark isinin ilerlemesi (isin klasore yazdigi dosyadan): {"asama", "gorev": [biten, toplam], "oran", "satir",
    "okunan_satir" (yaklasik: oran x satir), "kolon", "dosya"}; dosya yoksa / baska kosuya aitse None."""
    from fe_agent import gosterge_spark, spark_is
    try:
        klasor_ad = [ad for ad, tur in spark_is.tanim_al("pano")["ciktilar"] if tur == "KLASOR"][0]
        d = spark_is.json_oku(spark_is.klasor(klasor_ad), gosterge_spark.ILERLEME_DOSYA)
    except Exception:           # pylint: disable=broad-except
        return None
    if not isinstance(d, dict) or not kosu or d.get("kosu_id") != kosu:
        return None
    gorev = d.get("gorev") if isinstance(d.get("gorev"), list) and len(d.get("gorev")) == 2 else [0, 0]
    biten, toplam = int(gorev[0] or 0), int(gorev[1] or 0)
    oran = round(float(biten) / toplam, 4) if toplam else None
    satir = int(d["satir"]) if d.get("satir") else None
    tam_okuma = str(d.get("asama") or "").startswith("Tablonun tamamı")
    return {"asama": str(d.get("asama") or ""), "gorev": [biten, toplam], "oran": oran, "satir": satir,
            "okunan_satir": int(round(oran * satir)) if oran is not None and satir and tam_okuma else None,
            "kolon": int(d["kolon"]) if d.get("kolon") else None, "dosya": int(d["dosya"]) if d.get("dosya") else None}


def _hesap_calistir(tablo, istek, sahip):
    from fe_agent import gosterge_spark, spark_is
    try:
        kosu = uuid.uuid4().hex
        with ks._KILIT:
            _ISLER[tablo]["kosu"] = kosu                # (ilerleme dosyasi bu kosuya ait mi diye bakilir)
        kosu = spark_is.calistir("pano", [tablo], istek, sahip, kosu_id=kosu)
        sonuc = spark_is.sonuc_oku("pano", gosterge_spark.SONUC_DOSYA, kosu)
        if sonuc.get("hata"):
            raise AdimHatasi(str(sonuc["hata"]))
        if istek["kup"]:
            if not isinstance(sonuc.get("kolon"), dict) or not isinstance(sonuc.get("gruplar"), list):
                raise AdimHatasi("Tam veri hesabının sonucu okunamadı.")
            kup = {"surum": KUP_SURUM, "tablo": tablo, "kolonlar": istek["kolonlar"], "rol": istek["rol"], "atlanan_boyut": sonuc.get("atlanan_boyut") or [],
                   "satir": int(sonuc.get("satir") or 0), "donem": sonuc.get("donem") or [], "segment": sonuc.get("segment") or [],
                   "gruplar": sonuc["gruplar"], "kolon": sonuc["kolon"], "cift": sonuc.get("cift") or {}, "kor": sonuc.get("kor") or {}, "esit": sonuc.get("esit") or {},
                   # orneklem kapsami: yontem, hedef, tohum, olasiliklar, (dosyalar, kat, dosya_sayisi), okunan satir; "dosya": istenen okuma bicimi
                   "ornek": dict(sonuc["ornek"], dosya=_dosya_adedi((istek.get("ornek") or {}).get("dosya"))) if sonuc.get("ornek") else None,
                   # sure: toplam (webapp'in olctugu: Dataiku isinin kurulmasi ve Spark'in acilmasi dahil) ve Spark asamalari
                   "sure": {"toplam": round(time.time() - (_ISLER[tablo].get("bas") or time.time()), 1), "asamalar": sonuc.get("sureler") or [],
                            "toplama": str(sonuc.get("toplama") or "")}}        # toplama: sayimlarin toplandigi yol ("arrow" hizli / "spark")
        else:
            kup = _kup(tablo)
            if not kup:
                raise AdimHatasi("Tam veri hesabı bulunamadı; hesabı baştan başlatın.")
            kup = dict(kup, cift=dict(kup.get("cift") or {}, **(sonuc.get("cift") or {})), kor=sonuc.get("kor") or kup.get("kor") or {},
                       esit=dict(kup.get("esit") or {}, **(sonuc.get("esit") or {})))
        _kup_yaz(tablo, kup)
        with ks._KILIT:
            _ISLER[tablo].update(durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        with ks._KILIT:
            durdu = bool(_ISLER[tablo].get("dur"))
            _ISLER[tablo].update(durum="durduruldu" if durdu else "hata", hata="" if durdu else (str(e).split("\n\n")[0][:600] or e.__class__.__name__), bit=time.time())


def hesap_baslat(durum, tablo, ciftler=(), kor=False, yeniden=False, esli=False, pano_kolonlari=None, esitlikler=(), kapsam=None):
    """Hesabi (tam veri ya da orneklem; ya da eksik kolon ciftlerini / korelasyonu / karsilastirmalari) arka planda baslatir.
    Doner: baslatildi mi."""
    istek = hesap_istegi(durum, tablo, ciftler, kor, yeniden, pano_kolonlari, esitlikler, kapsam)
    if istek is None:
        return False
    with ks._KILIT:
        if (_ISLER.get(tablo) or {}).get("durum") == "calisiyor":
            return False
        # "ornek": is orneklemde mi calisiyor (ekranda «Tablonun tamamı» DENMEZ)
        _ISLER[tablo] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None, "ne": "kup" if istek["kup"] else "cift", "ornek": bool(istek.get("ornek"))}
    sahip = ks._klasor(durum)
    if esli:
        _hesap_calistir(tablo, istek, sahip)
    else:
        threading.Thread(target=_hesap_calistir, args=(tablo, istek, sahip), daemon=True).start()
    return True


def hesap_durdur(tablo):
    from fe_agent import spark_is
    with ks._KILIT:
        k = _ISLER.get(tablo)
        if not k or k.get("durum") != "calisiyor":
            return
        k["dur"] = True
    try:
        spark_is.is_durdur("pano")
    except Exception:           # pylint: disable=broad-except
        pass


def hesap_durumu(durum, tablo, kup):
    """Panonun ustundeki hesap seridi: {"var", "zaman", "satir", "eski": kolon secimi / roller degisti mi, "is": calisan /
    son is, "baslatilabilir", "neden", "boyutlar": suzulebilen boyutlar [{"kod", "ad"}]}."""
    from fe_agent import sunucu_tablo
    t = _calisma_tablosu(durum, tablo)
    k = dict(_ISLER.get(tablo) or {})
    k.pop("dur", None)
    kosu = k.pop("kosu", None)
    if k.get("durum") == "calisiyor":
        k["gecen"] = int(time.time() - (k.get("bas") or time.time()))
        k["ilerleme"] = ilerleme(kosu)                  # kacta kaci okundu; toplam satir / kolon (is yazdikca)
    cikti = {"var": bool(kup), "zaman": (kup or {}).get("zaman") or 0, "satir": int((kup or {}).get("satir") or 0), "eski": False,
             "is": k or None, "baslatilabilir": bool(t) and not sunucu_tablo.sunucu_mu(tablo), "neden": "", "boyutlar": boyutlar(kup)}
    if not cikti["baslatilabilir"]:
        cikti["neden"] = "Tam veri hesabı şimdilik yalnız Dataiku veri setlerinde çalışır." if tablo and sunucu_tablo.sunucu_mu(tablo) \
            else "Tam veri hesabı için tablo açık çalışmada olmalı."
    cikti["ornek_yontemler"], cikti["ornek_hedefler"] = [list(x) for x in ORNEK_YONTEMLER], list(ORNEK_HEDEFLER)
    cikti["roller"] = dict((k, bool(v)) for k, v in _roller(t).items()) if t else {}       # (yontemin istedigi rol secili mi)
    o = (kup or {}).get("ornek")
    cikti["ornek"] = {"yontem": o.get("yontem"), "yontem_ad": dict(ORNEK_YONTEMLER).get(o.get("yontem"), ""), "hedef": o.get("hedef"), "satir": o.get("satir"),
                      "dosya": _dosya_adedi(o.get("dosya")), "dosya_sayisi": o.get("dosya_sayisi")} if o else None
    cikti["ornek_dosyalar"], cikti["ornek_dosya_varsayilan"] = list(ORNEK_DOSYALAR), ORNEK_DOSYA_VARSAYILAN
    cikti["sure"] = (kup or {}).get("sure") or None         # son tam hesabin suresi ve asamalari (nereye zaman gitti)
    if kup:
        cikti["atlanan_boyut"] = list(kup.get("atlanan_boyut") or [])       # (cok degerli oldugu icin boyut olamayan segment / hedef kolonlari)
        cikti["hedef"] = [k for k in ((kup.get("rol") or {}).get("hedef") or []) if k in (kup.get("segment") or [])]
    if kup and t:
        cikti["eski"] = list(kup.get("kolonlar") or []) != list(t.get("kolonlar") or []) or (kup.get("rol") or {}) != _roller(t)
    return cikti


def ac(kimlik, durum=None):
    """Panonun cizilecek hali: {"pano", "kartlar": [{..., "baslik", "varsayilan", "tur_adi", "veri"}], "kolonlar":
    kullanilabilir kolonlar, "tablo": {"satir", "zaman", "ozet_var"}, "hesap": tam veri hesabinin durumu, "filtre":
    gecerli suzme, "eksik": ayrica hesaplanmasi gereken cift / korelasyon sayisi, "palet", "olculer"}."""
    pano = _oku(kimlik)
    tablo = pano.get("tablo")
    h, kup = _ozet(tablo), _kup(tablo)
    if pano.get("otomatik_bekliyor") and (h or kup):        # (otomatik istenen pano: veri hazir olunca kartlari gelir)
        pano["kartlar"] = _kartlari_kur(otomatik_kartlar(h, pano.get("kolonlar"), kup), h, pano.get("kolonlar"), kup)
        pano.pop("otomatik_bekliyor", None)
        _yaz(pano)
    kartli = set(k.get("boyut") for k in pano.get("kartlar") or [] if k.get("tur") == "suzme")
    sec = dict((kod, v) for kod, v in secim(kup, pano.get("filtre")).items() if kod in kartli)
    bellek = {}
    bilgi = kolon_bilgisi(h, pano.get("kolonlar"), kup)
    tum = [b["ad"] for b in bilgi]

    def veri(k):
        """Kartin verisi. COKLU secimde her alt kart ayri hesaplanir: sayi kutusunda {"olcumler": [...]}, diger kartlarda
        {"coklu": [{"baslik", "veri"}]} (ayni kutuda yan yana cizilir)."""
        hesapla = lambda x: kart_verisi(x, h, pano.get("kolonlar"), kup, sec, bellek)        # noqa: E731
        alt = alt_kartlar(k, tum)
        if len(alt) <= 1 and not (k["tur"] == "olcu" and k.get("hepsi") and alt and alt[0].get("kolon")):
            return hesapla(alt[0])
        if k["tur"] == "olcu":
            return {"olcumler": [{"olcu": x["olcu"], "olcu_ad": OLCULER[x["olcu"]], "kolon": x.get("kolon") or "", "veri": hesapla(x)} for x in alt]}
        return {"coklu": [{"baslik": varsayilan_baslik(x, kup), "kolon": x.get("kolon") or "", "kolon2": x.get("kolon2") or "", "veri": hesapla(x)} for x in alt]}
    kartlar = [dict(k, baslik=kart_basligi(k, kup), varsayilan=varsayilan_baslik(k, kup), tur_adi=TURLER[k["tur"]], veri=veri(k))
               for k in pano.get("kartlar") or [] if k.get("tur") in TURLER]
    ciftler, kor = pano_gerekleri(pano, kup) if kup else ([], False)
    return {"pano": {"id": pano["id"], "ad": pano["ad"], "tablo": tablo or "", "tablo_gorunen": ks.gorunen_ad(tablo) if tablo else "",
                     "otomatik_bekliyor": bool(pano.get("otomatik_bekliyor"))},
            "kartlar": kartlar, "kolonlar": bilgi,
            "tablo": {"ozet_var": bool(h), "satir": int(kup["satir"]) if kup else int(h["ozet"].get("satir") or 0) if h else 0,
                      "zaman": (h or {}).get("zaman") or 0,
                      # kolon: panonun kullandigi (secilen) kolon sayisi; tum_kolon: tablonun butun kolonlari (acik calismadan)
                      "kolon": len(kup["kolonlar"]) if kup else len(pano.get("kolonlar") or []) or (len(h["ozet"]["kolon"]) if h else 0),
                      "tum_kolon": len(ks._tum_kolonlar(_calisma_tablosu(durum, tablo))) if _calisma_tablosu(durum, tablo) else 0},
            "hesap": hesap_durumu(durum, tablo, kup), "filtre": sec, "eksik": len(ciftler) + (1 if kor else 0) + (len(pano_esitlikleri(pano, kup)) if kup else 0),
            "turler": TURLER, "olculer": OLCULER, "grup_olculer": dict(GRUP_OLCULER), "g_en_cok": G_EN_COK, "y_en_cok": Y_EN_COK,
            # palet: soldaki analiz listesi (gruplar halinde, sirayla). hazir: su anki veriyle cizilebilir mi
            "palet": [{"tur": p["tur"], "ad": p["ad"], "grup": p["grup"], "aciklama": p["aciklama"], "k1": list(p.get("k1") or []), "k2": list(p.get("k2") or []),
                       "k1_ad": p.get("k1_ad") or "Kolon", "k2_ad": p.get("k2_ad") or "İkinci Kolon", "olculer": list(p.get("olculer") or []),
                       "kolonlu": bool(p.get("k1")) or p["tur"] in ("olcu", "suzme", "metin"), "hazir": bool(kup) or not p.get("kup"),
                       "aralikli": bool(p.get("aralikli")), "degerli": bool(p.get("degerli")), "hedefli": bool(p.get("hedefli"))} for p in PALET],
            "aralik_secenek": list(ARALIK_SECENEK), "aralik_varsayilan": ARALIK_VARSAYILAN, "coklu_en_cok": COKLU_EN_COK, "olcu_kolon_en_cok": OLCU_KOLON_EN_COK,
            "olcu_sirasi": [o for o in OLCU_SIRASI if o in OLCULER]}


# ===========================================================================
# ASISTAN ICIN PANO OZETI (fe_agent/rehber.py): acik panonun kartlari, KODUN HESAPLADIGI sayilarla, kisa metin olarak.
# Asistan (dil modeli) bu sayilari YORUMLAR; kendisi hesaplamaz. Kartin verisi ekrandakiyle AYNIDIR (ac(): gecerli
# suzme uygulanmis, kisisel veri / kimlik benzeri kolonlarin grafigi zaten yok). Kart turune ozel kod yoktur: veri
# oldugu gibi, kisaltilarak (uzun liste kirpilir, sayilar yuvarlanir) yazilir.
# ===========================================================================
SOHBET_SINIRI = 6000            # pano ozetinin en cok harfi
SOHBET_KART_SINIRI = 700        # tek kartin verisi
SOHBET_LISTE_EN_COK = 12        # bir listede gosterilen en cok oge (kalani «+N» diye sayilir)


def _sohbet_sayi(v):
    """Sayi, okunur ve kisa: tam sayi oldugu gibi; ondalik en cok 4 anlamli basamak."""
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            return None
        if v == int(v) and abs(v) < 1e15:
            return int(v)
        return float("%.4g" % v)
    return v


def _sohbet_kisalt(v, derinlik=0):
    if isinstance(v, dict):
        if derinlik > 5:
            return "…"
        return dict((str(k), _sohbet_kisalt(x, derinlik + 1)) for k, x in v.items() if x is not None and x != "" and x != [] and x != {})
    if isinstance(v, (list, tuple)):
        if derinlik > 5:
            return "…"
        ilk = [_sohbet_kisalt(x, derinlik + 1) for x in list(v)[:SOHBET_LISTE_EN_COK]]
        if len(v) > SOHBET_LISTE_EN_COK:
            ilk.append("+%d öğe daha" % (len(v) - SOHBET_LISTE_EN_COK))
        return ilk
    if isinstance(v, str):
        return v if len(v) <= 60 else v[:60] + "…"
    return _sohbet_sayi(v)


def _sohbet_veri(veri):
    """Kartin verisi tek satir metin (JSON); SOHBET_KART_SINIRI'ni asarsa kesilir."""
    if not isinstance(veri, (dict, list)) or not veri:
        return ""
    if isinstance(veri, dict) and (veri.get("hata") or veri.get("bekliyor") or veri.get("eksik")):
        return "çizilemiyor: %s" % str(veri.get("hata") or veri.get("bekliyor") or veri.get("eksik"))[:200]
    # (ogeler arasinda bosluk: bitisik yazilan «600,0.6» tek sayi gibi okunmasin; rehber.sayi_denetimi)
    t = json.dumps(_sohbet_kisalt(veri), ensure_ascii=False, separators=(", ", ":"), default=str)
    return t if len(t) <= SOHBET_KART_SINIRI else t[:SOHBET_KART_SINIRI] + " …(kesildi)"


def sohbet_ozeti(kimlik, durum=None, soru_sozcukleri=None, sinir=SOHBET_SINIRI):
    """Acik panonun asistana verilecek ozeti (metin) ya da pano yoksa "". soru_sozcukleri: sorudaki sozcukler (sade,
    kucuk harf): basliginda / kolonunda gecen kartlar ONCE yazilir; sinira sigmayan kartlarin yalniz adi sayilir."""
    try:
        a = ac(kimlik, durum)
    except Exception:           # pylint: disable=broad-except
        return ""
    pano, hs = a["pano"], a.get("hesap") or {}
    kaynak = ("örneklem hesabı" if hs.get("ornek") else "tam veri hesabı") if hs.get("var") else ("kolon özeti" if a["tablo"].get("ozet_var") else "henüz hesaplanmadı")
    bas = ["Açık pano: «%s». Tablo: %s. Satır: %s. Kartların verisi: %s." % (pano["ad"], pano.get("tablo_gorunen") or "seçilmedi", a["tablo"].get("satir") or 0, kaynak)]
    if a.get("filtre"):
        bas.append("Geçerli süzme (bütün kartlara uygulanmış): %s." % json.dumps(_sohbet_kisalt(a["filtre"]), ensure_ascii=False, default=str)[:400])
    sozcuk = set(soru_sozcukleri or [])
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

    def ilgi(k):
        metin = " ".join(str(k.get(x) or "") for x in ("baslik", "kolon", "kolon2", "tur_adi")).translate(tr).lower()
        return sum(1 for s in sozcuk if len(s) >= 3 and s in metin)
    kartlar = [k for k in a.get("kartlar") or [] if k.get("tur") not in ("suzme",)]
    sirali = sorted(range(len(kartlar)), key=lambda i: (-ilgi(kartlar[i]), i))
    kalan = sinir - sum(len(x) + 1 for x in bas) - 80
    yazilan, atlanan = {}, []
    for i in sirali:
        k = kartlar[i]
        tanim = PALET_SOZLUK.get(k["tur"]) or {}
        kolonlar = ", ".join(x for x in (k.get("kolon"), k.get("kolon2")) if x)
        satir = "- Kart «%s» (%s: %s)%s%s" % (k.get("baslik") or k.get("tur_adi"), k.get("tur_adi"), tanim.get("aciklama") or "",
                                              ("; kolon: " + kolonlar) if kolonlar else "", ("; ölçü: " + OLCULER.get(k.get("olcu"), "")) if k.get("olcu") in OLCULER else "")
        veri = (" Metin: " + str(k.get("metin") or "")[:300]) if k["tur"] == "metin" else ((" Veri: " + _sohbet_veri(k.get("veri"))) if _sohbet_veri(k.get("veri")) else " Veri yok.")
        if len(satir) + len(veri) + 1 > kalan:
            atlanan.append(k.get("baslik") or k.get("tur_adi"))
            continue
        yazilan[i] = satir + veri
        kalan -= len(satir) + len(veri) + 1
    govde = [yazilan[i] for i in sorted(yazilan)]
    if not kartlar:
        govde.append("Panoda kart yok.")
    if atlanan:
        govde.append("Sığmadığı için verisi yazılmayan kartlar (%d): %s." % (len(atlanan), "; ".join(str(x) for x in atlanan)[:300]))
    return "\n".join(bas + govde)


def tablolar(durum):
    """Calismadaki tablolar (pano icin veri kaynagi secenekleri): [{"ad", "gorunen", "ozet_var", "kup_var", "kolonlar": kalan kolonlar}]."""
    try:
        veri = ks._oku(ks._klasor(durum))
    except Exception:           # pylint: disable=broad-except
        return []
    return [{"ad": t, "gorunen": ks.gorunen_ad(t), "ozet_var": bool(_ozet(t)), "kup_var": bool(_kup(t)),
             "kolonlar": list(((veri.get("tablo") or {}).get(t) or {}).get("kolonlar") or [])} for t in veri.get("tablolar") or []]


def _hesabi_dene(durum, tablo, **k):
    """Hesabi baslatir; baslatilamazsa nedeni is durumuna yazar (pano yine acilir, neden ekranda gorunur)."""
    try:
        hesap_baslat(durum, tablo, **k)
    except AdimHatasi as e:
        with ks._KILIT:
            _ISLER[tablo] = {"durum": "hata", "hata": str(e)[:600], "bas": time.time(), "bit": time.time(), "ne": "kup"}


def islem(durum, ad, govde):
    """Gosterge paneli sayfasindan gelen tek istek. durum: acik calisma (yoksa None; tablo listesi bos doner)."""
    govde = govde or {}
    kimlik = str(govde.get("id") or "")
    cikti = {}
    if ad == "olustur":
        kolonlar = govde.get("kolonlar")
        tablo = str(govde.get("tablo") or "")
        if tablo and durum is not None and not kolonlar:
            kolonlar = next((t["kolonlar"] for t in tablolar(durum) if t["ad"] == tablo), None)
        kimlik = olustur(govde.get("ad"), tablo, kolonlar, bool(govde.get("otomatik")))
        if tablo and govde.get("otomatik") and not _kup(tablo) and isinstance(govde.get("kapsam"), dict):
            _hesabi_dene(durum, tablo, kapsam=govde["kapsam"])        # (otomatik pano: yalniz KAPSAM ACIKCA verildiyse hesap baslar)
    elif ad == "kaydet":
        tablo = govde.get("tablo")
        kolonlar = next((t["kolonlar"] for t in tablolar(durum) if t["ad"] == tablo), None) if tablo and durum is not None else None
        kaydet(kimlik, govde.get("ad"), govde.get("kartlar"), tablo, kolonlar)
    elif ad == "filtre":
        filtre_kaydet(kimlik, govde.get("filtre"))
    elif ad == "hesap":
        pano = _oku(kimlik)
        if not pano.get("tablo"):
            raise AdimHatasi("Önce panonun tablosunu seçin.")
        ciftler, kor = pano_gerekleri(pano)
        # KAPSAM SECILMEDEN ILK HESAP BASLAMAZ: hesap yokken kapsamsiz gelen istek (karttaki «Hesapla», «Eksikleri Hesapla»)
        # sessizce TAM VERIYI baslatmasin; kapsami kullanici secer. (Hesap varsa kapsam verilmezse mevcut kapsam korunur.)
        if govde.get("kapsam") is None and not _kup(pano["tablo"]):
            raise AdimHatasi("Önce hesap kapsamını seçin (Tam Veri ya da Örneklem) ve «Hesabı Başlat» deyin.")
        if not hesap_baslat(durum, pano["tablo"], ciftler, kor, bool(govde.get("yeniden")), pano_kolonlari=pano.get("kolonlar"), esitlikler=pano_esitlikleri(pano), kapsam=govde.get("kapsam")) \
                and (_ISLER.get(pano["tablo"]) or {}).get("durum") != "calisiyor":
            raise AdimHatasi("Tam veri hesabı güncel; yeniden hesaplamak için «Yeniden Hesapla» deyin.")
    elif ad == "hesap_durdur":
        hesap_durdur(_oku(kimlik).get("tablo"))
    elif ad == "sil":
        sil(kimlik)
        kimlik = ""
    elif ad not in ("liste", "ac"):
        raise AdimHatasi("Bilinmeyen işlem.")
    cikti["panolar"] = liste()
    if kimlik:
        cikti["acik"] = ac(kimlik, durum)
    if durum is not None:
        cikti["tablolar"] = tablolar(durum)
    return cikti
