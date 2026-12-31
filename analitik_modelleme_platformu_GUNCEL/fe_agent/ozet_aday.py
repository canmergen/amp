# -*- coding: utf-8 -*-
"""fe_agent/ozet_aday.py - KIMLIK BASINA OZETLEMENIN KOD ADAYI (kaynak tablonun sekmesi, bolum 11).

Soru: «Kimlik ici profil hangi kolonun degistigini soyledi; simdi bunlardan HAZIR bir ozetleme adimi kim kuracak?»
Cevap: kod. Dil modeli KULLANILMAZ; profilin her satiri, ozetleme ailesine gore sabit kurallarla adima cevrilir:

  Anahtar (tekil kimlik)      -> anahtar
  Sabit kolon                 -> anahtara eklenir (sade tabloda tasinir). Profil hizli taramadan geldiyse «sabit» kesin
                                 degildir: varsayilan olarak ALINMAZ (kimlik basina tek satiri bozabilir); kisisel veri de
                                 varsayilan olarak alinmaz; TUMUYLE BOS kolon tasinmaz. Anahtar en cok
                                 donusum.OZET_ANAHTAR_EN_COK kolondur; yer azsa once ROL kolonlari (hedef, donem, segment),
                                 sonra referans tarihi ve iki tarafin kimlik kolonu alinir.
  Sayi (degisen)              -> toplam, ortalama, en kucuk, en buyuk, standart sapma. NUMARA / KOD kolonu (kolon ozeti
                                 kimlik benzeri diyor, adi ..._ID / _NO / _KOD gibi ya da degerleri hep ayni basamak
                                 sayisinda uzun tam sayilar) olcu degildir: farkli deger sayisi alinir.
  Az degerli kod (degisen)    -> «kolonun degeri» suzgec boyutu: en sik KIRILIM_DEGER_EN_COK degerin her biri bir dilim.
                                 Baska bir kolonun KOPYASI (her satirda ayni; kolonlar arasi bulgu) varsayilan alinmaz.
  Tarih (degisen)             -> OLAY TARIHI (tek kolon): gun iceriyorsa son 3 / 7 / 30 / 90 (genis kapsamda 1 .. 365) gun,
                                 yalniz donemse son 3 / 6 / 12 ay (verinin kapsadigi sureden KISA olanlar) + BUTUN GECMIS
                                 penceresi; islem yapilan gun ve ay sayisi, son ve ilk islemden bu yana gun. Referans
                                 tarihi KODLA: verideki en son gunun ertesi (baz_oneri.referans_tarihi); REFERANS KOLONU
                                 bulunursa o.
  Kimlik benzeri (degisen)    -> farkli deger sayisi; orneklemde KARSI TARAF olarak secilmis TEK kolon varsa karsi taraf
                                 olculeri de. Islemin iki tarafindan birinin numarasi / adi ise varsayilan alinmaz
                                 (kimligin kendisi de o kolonda gecer; karsi tarafi yonuyle «Karsi taraf» eki sayar).
  Serbest metin (degisen)     -> konulari hesaplanmissa (metin_tema: dil modeliyle ya da hazir sozlukle) «metin iceriyor»
                                 boyutu: her konu bir dilim. Cok sozcuklu KISA metin de (aciklama kisa yazilmis olabilir)
                                 konu adayidir. Baska bir metin kolonunu ICINDE TASIYAN kolondan ayrica konu cikarilmaz.
  Kisisel veri, olculemeyen   -> degisken uretilmez

KODUN EKLERI (kolonlar arasi bulgulardan; kolon ozetindeki "iliski" kaydi; aday tablosunun sonunda ayri satirlar):
  Referans tarihi  : «olay tarihi <= R» bulgusu olan ve kimlik icinde SABIT tarih kolonu R varsa pencereler her kimligin
                     KENDI R tarihinden geriye sayilir (yoksa butun kimlikler icin ayni sabit tarihten sayilirdi).
  Yon              : kimlik (ya da sabit) kolonu A her satirda G ya da L kolonuna esitse uc dilimli «yon» boyutu: giden
                     (A = G), gelen (A = L), kendi hesaplari arasi (asagidaki numara ciftlerinden biri esit ya da A hem
                     gonderen hem alici). Hangisinin gonderen oldugu kolon ADINDAN okunur.
  Iki tarafin es kolonlari: G ve L adlari yalniz bir parcada ayrilir; o parcayi tasiyan her kolonun esi aranir
                     (_taraf_ciftleri): numara ciftleri (hesap, kimlik numarasi), ad cifti, ozellik ciftleri (banka kodu).
  Karsi taraf      : KARSI TARAFIN DEGERI en az eksigi (bos + yer tutucu) olan ciftten (G / L ya da bir numara cifti;
                     esitlikte farkli degeri az olan: kisi duzeyi). YER TUTUCU deger (_yer_tutucu: or. -999, 0) bos
                     sayilir. Olculer: farkli / en yogun / tekrar eden / karsilikli karsi taraf, yogunlasma ve
                     daginiklik, her tutar kolonu icin karsi taraf basina en yuksek toplam ve toplamin yogunlasmasi.
                     A anahtarda olmali.
  Gunun saati      : olay tarihi (ya da ayni gunleri kapsayan baska bir tarih kolonu) saat tasiyorsa dort saat dilimi.
  Hafta sonu       : olay tarihi GUN iceriyorsa hafta sonu boyutu.
  Ayni soyad       : iki tarafin ad cifti varsa «soyad ayni» dilimi (adlar degiskene yazilmaz).

TUREV URETILMEZ: oran, fark, pay, onceki pencere farki gibi degiskenler model akisinda baz tablodan turetilir (toplanan
olculerde onceki pencere = iki pencerenin farki). Yogunlasma ve daginiklik karsi taraf basina ayrinti istedigi icin burada.

Boyutlar birbiriyle CARPILMAZ (birlikte suzulen boyut sayisi 1): degisken sayisi olcu x (1 + butun dilimler) x pencere
sayisidir; KAPSAM (Temel / Genis / Tam) pencereleri ve dilimlerle carpilan olculeri belirler. Kullanici her kolonu tek tek
alir / cikarir (secim tabloyla saklanir); adim her degisiklikte yeniden kurulur.

Aday, dil modelinin onerisiyle AYNI yoldan gecer: dil modelinin yazdigi bicimde kurulur ve baz_oneri.isle ile dogrulanir
(ayni motor: adim_donusum / degisken_uretim). Yani «ne yapar» metni, degisken sayisi, adlar, SQL hep ayni koddan.
Dil modeli adayi GORUR (sade_ozet.bilgi_metni): onun ustunden secer, gruplar, ekler.

Kayit (taslakta, tablonun "ozet_aday" alani): {"secim": {kolon: True / False}, "zaman": olay tarihi kolonu ("" = yok;
alan yoksa kod secer), "sonuc": {"imza", "satirlar", "adim", "zaman"}}. imza: adayi belirleyen her seyin ozeti; degisince
sayfa adayi yeniden kurdurur.
"""
import collections
import datetime
import hashlib
import json
import math
import re
import time

from fe_agent import adim_donusum as donusum
from fe_agent import metin_tema
from fe_agent import baz_oneri, kimlik_profil, sade_ozet, takvim_tr
from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

KIRILIM_DEGER_EN_COK = 10               # bir kirilim kolonunun dilim olan en sik deger sayisi
GUN_PENCERE = (1, 3, 7, 14, 30, 60, 90, 180, 365)     # (baz_oneri.GUN_SECENEK icinden)
AY_PENCERE = (3, 6, 12)                 # (baz_oneri.AY_SECENEK icinden; yalniz olay tarihi GUN icermiyorsa)
OLCU_ISLEVLERI = ("toplam", "ortalama", "enk", "enb", "std")
KARSI_ISLEVLERI = ("kt_say", "kt_yeni", "kt_enb", "kt_tekrar", "kt_hhi", "kt_ent")     # (kt_yeni: yalniz gun iceren olay tarihiyle)
KARSI_CIFT_ISLEVLERI = ("kt_say", "kt_yeni", "kt_enb", "kt_tekrar", "kt_karsi", "kt_hhi", "kt_ent")     # gonderen + alici kolonu varken (yon bilinir)
KARSI_TUTAR_ISLEVLERI = ("kt_top", "kt_hhit", "kt_entt", "kt_yeni_top")         # her tutar kolonu icin (kt_yeni_top: yalniz gun iceren olay tarihiyle)
SAAT_DILIMLERI = ("gece", "sabah", "ogle", "aksam", "mesai")      # (baz_oneri.SAAT_DILIMLERI: 00-06, 06-12, 12-18, 18-24; mesai 09-18)
ADAY_SURUM = 11                         # kurallar degisince saklanan adaylar yeniden kurulur (imzaya girer)
# NUMARA / KOD KOLONU: sayi tipinde olsa da olcu degildir (toplami, ortalamasi anlamsiz); farkli deger sayisi alinir
KOD_AD = re.compile(r"(^|_)(ID|NO|NUM|NUMARA|NUMARASI|KOD|KODU|CODE|KEY|TCKN|VKN|IBAN|REF|REFERANS)(_|$)", re.I)
COK_SOZCUK = 1.5                        # ortalama sozcuk sayisi en az bu kadarsa metin «cok sozcuklu» (ad, aciklama); altinda numara / kod
KONU_TEKIL_EN_AZ = 50                   # cok sozcuklu kisa metin en az bu kadar farkli deger tasiyorsa konulari cikarilabilir
NUMARA_BASAMAK = 8                      # hep ayni basamak sayisinda, en az bu kadar basamakli tam sayi: numara (kimlik, hesap, kart)
YER_TUTUCU_PAY = 0.001                  # numara kolonunda sifirin payi bunu asarsa sifir «bos» sayilir
GONDEREN_AD = re.compile(r"GOND|SENDER|BORCLU|ODEYEN", re.I)
ALICI_AD = re.compile(r"ALICI|ALAN|RECEIV|LEHDAR|LEHTAR", re.I)
# KAPSAM: adayin buyuklugu. gun: gun pencereleri (hepsine «butun gecmis» eklenir); dilim: suzgec dilimleriyle CARPILAN olcu
# islevleri (otekiler yalniz genel hesaplanir: pencere basina bir kez; None = hepsi carpilir). Temel ilk calistirma icindir.
KAPSAMLAR = (("temel", "Temel"), ("genis", "Geniş"), ("tam", "Tam"))
KAPSAM_VARSAYILAN = "temel"
KAPSAM_AYAR = {"temel": {"gun": (3, 7, 30, 90), "dilim": ("adet", "toplam", "kt_say"), "yon_capraz": ("adet", "toplam")},
               "genis": {"gun": GUN_PENCERE, "dilim": ("adet", "toplam", "ortalama", "enb", "tekil", "kt_say"), "yon_capraz": ("adet", "toplam")},
               "tam": {"gun": GUN_PENCERE, "dilim": None, "yon_capraz": ("adet", "toplam", "ortalama", "enb", "son")}}
# YON CAPRAZI (yon dilimi varken): giden / gelen islemler bu turlerdeki dilimlerle BIRLIKTE de sayilir (giden + hafta sonu,
# gelen + gece, giden + <kategori degeri>, giden + <metin konusu>); hesaplanan olculer kapsamin "yon_capraz" listesidir.
# Yon dilimlerinin kendisinde (giden, gelen, kendi) HER olcu hesaplanir (kapsamin "dilim" kisitlamasi yon icin gecmez).
YON_CAPRAZ_TURLERI = ("haftasonu", "saat", "deger", "icerir")
# Kod degeri ve metin konusuyla kurulan ikili dilimlerde (giden + <kategori>), YALNIZ en uzun pencerede (butun gecmis) ayrica
# hesaplanan olculer: kategori bazinda dagilim ve «ne zamandir / en son ne zaman» bilgisi (her pencerede uretilmez).
YON_CAPRAZ_UZUN = {"turler": ("deger", "icerir"), "islevler": ("std", "son", "ilk", "ay")}
# ONCEKI DONEM: her «son N gun» penceresinin hemen oncesindeki N gun (N + 1 ile 2N gun once). Yalniz bu olculer, dilimsiz ya da
# bu turlerdeki dilimlerle (yon, kod degeri, metin konusu ve yon ile ikilileri) hesaplanir.
ONCEKI_ISLEVLER = ("adet", "toplam")           # (Temel kapsam)
# Genis ve Tam kapsamda onceki donemde ayrica: iki pencerenin FARKINDAN bulunamayan olculer (en buyuk, farkli karsi taraf,
# islem yapilan farkli gun). Ortalama yazilmaz: toplam / adet oranidir, oranlar model akisinda uretilir.
ONCEKI_ISLEVLER_KAPSAM = {"temel": ONCEKI_ISLEVLER, "genis": ("adet", "toplam", "enb", "kt_say", "gun"),
                          "tam": ("adet", "toplam", "enb", "kt_say", "gun")}
ONCEKI_METIN = {"temel": "adet ve toplam", "genis": "adet, toplam, en büyük, farklı karşı taraf ve işlem yapılan gün sayısı",
                "tam": "adet, toplam, en büyük, farklı karşı taraf ve işlem yapılan gün sayısı"}
# DEGISKEN SAYISINI TUTMAK ICIN (tek adimda uretim siniri: adim_donusum.OZELLIK_EN_COK):
#   - yeni takvim donemlerinde (TAKVIM_SAYILI) yalniz sayilan olculer hesaplanir: bir donemde islem var mi, ne kadar, kac kisiyle;
#   - iki islem gunu arasindaki en uzun bosluk ve islem yapilan hafta sayisi genelde ve yon dilimlerinde hesaplanir,
#     oteki dilimlerle carpilmaz.
TAKVIM_SAYILI = ("@isdisi", "@okul", "@indirim", "@yurtdisi", "@mevsim")
TAKVIM_SAYILI_ISLEVLER = ("adet", "toplam", "kt_say")
#   - yeni karsi taraflarla toplam, en kisa bosluk, ayni gun hem giden hem gelen gun sayisi, ortanca / yuzdelik ve en cok
#     tekrar eden deger de ayni sekilde yalniz genelde ve yon dilimlerinde hesaplanir.
YALNIZ_GENEL = ("gn_bos", "hafta", "gn_kis", "gn_cift", "kt_yeni_top", "medyan", "y25", "y75", "y90", "tk_enb", "tk_deger", "mt_dolu", "mt_tekil", "mt_tekrar", "mt_rakam",
                "vr_say", "vr_tekrar", "vr_hhi", "vr_ent", "vr_yeni", "vr_top", "vr_hhit")
# ANA KIRILIM: yon rolunun herhangi bir kod kolonuna acilmis hali (yonu olmayan veride olay turu; yonu olan veride islem kodu).
# Secilen kolonun her degerinde BUTUN olculer hesaplanir; degerler oteki dilimlerle IKILI olarak da sayilir (ana_capraz: yon
# caprazi ile ayni turler ve olculer). Kolon ADINDAN ve sozluk aciklamasindan secilir: olay / islem sozcugu ve tur / kod sozcugu
# tasiyan once; sayi tipli ya da iki degerli (bayrak) kolon sona. Kullanici baska kolonu secebilir (ozet_aday "ana").
ANA_OLAY = re.compile(r"(^|[^A-Z])(OLAY|EVENT|ISLEM|HAREKET|AKSIYON|ACTION|TXN|TRX|TRANSACTION|ETKINLIK|ACTIVITY|DURUM|STATUS)", re.I)
ANA_TUR = re.compile(r"(TUR|TURU|TIP|TIPI|TYPE|KOD|KODU|CODE|CINS|CINSI|SINIF|SINIFI|CLASS|KATEGORI|CATEGORY)([^A-Z]|$)", re.I)
# Yon dilimi VARKEN ana kirilim hangi kapsamda kendiliginden alinir (yon yokken her kapsamda): degisken sayisini tutmak icin
ANA_YONLU = {"temel": False, "genis": True, "tam": True}
# Ana kirilim degerlerinin IKILI sayildigi dilim turleri: Temel kapsamda yalniz hafta sonu ve saat dilimi (ilk calistirma)
ANA_CAPRAZ_TURLERI = {"temel": ("haftasonu", "saat"), "genis": YON_CAPRAZ_TURLERI, "tam": YON_CAPRAZ_TURLERI}
# ... ve en cok kac OTEKI kod kolonuyla (ana kirilim siralamasindaki ilkler; metin konulari hep): degisken sayisini tutmak icin
ANA_CAPRAZ_KOLON = {"temel": 0, "genis": 2, "tam": 3}
# SINIR: aday tek adimda uretim sinirini (adim_donusum.OZELLIK_EN_COK) asiyorsa, kullanicinin KENDI secmedigi su ekler sirayla
# birakilir (ilk sigan birlesim alinir); birakilan ekin satirinda nedeni yazar. Kullanici kendisi alirsa birakilmaz.
# Ana kirilim birakilmadan ONCE daraltilir: "@ana-dar" ikili dilimleri Temel kapsamdaki gibi kurar (hafta sonu ve saat, uzun
# pencere olculeri yok), "@ana-yalin" ikili dilimleri hic kurmaz (her degerde butun olculer kalir). Daraltma kullanicinin kendi
# aldigi ekte de uygulanir (hata yerine dar ek); satirin metni kurulani yazar, nedeni ipucunda durur.
SINIR_BIRAK = ((), ("@ortak",), ("@ortak", "@ana-dar"), ("@ortak", "@ana-yalin"), ("@ortak", "@varlik", "@ana-dar"), ("@ortak", "@varlik", "@ana-yalin"),
               ("@ana", "@ortak"), ("@ana", "@ortak", "@varlik"))
SINIR_NEDEN = "Değişken sayısı sınırı aşılacağı için kendiliğinden alınmadı: Başka bir eki çıkarırsanız bunu alabilirsiniz"
SINIR_DAR = "Değişken sayısı sınırı aşılacağı için bu ekin ikili dilimleri azaltıldı: Başka bir eki çıkarırsanız tamamı kurulur"
SINIR_YALIN = "Değişken sayısı sınırı aşılacağı için bu ekin ikili dilimleri kurulmadı: Başka bir eki çıkarırsanız kurulur"
# SAYI OLARAK: az farkli degerli SAYI kolonu (adet, taksit sayisi ...) kod gibi dilimlenir; ayrica toplami, ortalamasi ve en
# buyugu de uretilebilir. Adi ya da aciklamasi bir MIKTAR anlatiyorsa kendiliginden alinir; yoksa kullanici alabilir.
# (GUN / AY yalniz baska bir sozcugun ARDINDAN: GECIKME_GUN, VADE_AY. Tek basina GUN ya da AY takvim kolonudur, toplami alinmaz)
SAYI_AD = re.compile(r"(^|[^A-Z])(ADET|ADEDI|SAYI|SAYISI|MIKTAR|MIKTARI|QTY|QUANTITY|COUNT|CNT|TAKSIT|INSTALLMENT|PUAN|SKOR|SCORE|SURE|SURESI|DURATION|YAS|YASI|AGE)([^A-Z]|$)"
                     r"|[A-Z0-9][^A-Z]+(GUN|AY)([^A-Z]|$)", re.I)
SAYI_ISLEVLERI = ("toplam", "ortalama", "enb")
SAYI_KOLON_EN_COK = 4
SAYI_TEKIL_EN_AZ = 3                    # (iki degerli sayi kolonu bayraktir: toplami «sayi olarak» anlam tasimaz)
# VARLIK OLCULERI: cok farkli degerli kolonlarda (urun, marka, uye isyeri, karsi banka ...) degerlerin DAGILIMI. Genelde, yon
# dilimlerinde ve ana kirilim degerlerinde hesaplanir. vr_say yalniz «tekil» olcusu olmayan (kod gibi dilimlenen) kolonlarda.
VARLIK_ISLEVLERI = {"temel": ("vr_tekrar", "vr_yeni"), "genis": ("vr_tekrar", "vr_yeni", "vr_hhi", "vr_top"),
                    "tam": ("vr_tekrar", "vr_yeni", "vr_hhi", "vr_ent", "vr_top", "vr_hhit")}
VARLIK_KOLON_EN_COK = 4
# IKI DEGERDE DE GORULEN: ana kirilimin ilk kac degeri ciftlenir (5 deger = 10 cift) ve en cok kac kolonda sayilir
ORTAK_DILIM = {"temel": 4, "genis": 5, "tam": 6}
ORTAK_KOLON_EN_COK = 2
# TUTAR DAGILIMI: toplamlardan sonradan bulunamayan dagilim olculeri. Genis kapsamda ortanca, %90'lik deger, en cok tekrar
# eden deger ve tekrar sayisi; Tam kapsamda alt ve ust ceyrek de. Tekrar olculeri, tutar katsayiyla duzeltildiyse HAM tutardan
# hesaplanir (duzeltilmis tutarda ayni tutar ay ay farkli degere doner, tekrar gorunmez).
DAGILIM_ISLEVLERI = {"temel": ("medyan", "y90"), "genis": ("medyan", "y90"), "tam": ("medyan", "y25", "y75", "y90")}
TEKRAR_ISLEVLERI = ("tk_enb", "tk_deger")
# ACIKLAMA METNI olculeri (serbest metin kolonlarinda; konu cikarimindan bagimsiz, metnin kendisi yazilmaz)
METIN_ISLEVLERI = ("mt_dolu", "mt_tekil", "mt_tekrar", "mt_rakam")
METIN_KOLON_EN_COK = 3
# SON N ISLEM: gun sayisindan bagimsiz, kimligin en yeni N islemi (ayni gunun islemlerini siralayan SAAT gerekir)
SON_ISLEM_ADETLERI = (5, 10, 20)
SON_ISLEM_ISLEVLERI = ("toplam", "enb", "ilk", "kt_say")
ONCEKI_TURLER = ("yon", "deger", "icerir")
# SERI: son SERI_GUN x SERI_ADET gun, SERI_GUN'luk ardisik dilimlere bolunur (30 x 12 = son 360 gun, 12 dilim). Her dilimde
# yalniz bu olculer, dilimsiz ya da yon dilimiyle. Egilim ve oynaklik model akisinda bu seriden turetilir.
SERI_GUN, SERI_ADET = 30, 12
SERI_ISLEVLER = ("adet", "toplam")
SERI_TURLER = ("yon", "ana")
YON_CAPRAZ_METIN = {"temel": "adet ve toplam", "genis": "adet ve toplam", "tam": "adet, toplam, ortalama, en büyük ve en yeni işlemin kaç gün önce olduğu"}
KAPSAM_ACIKLAMA = {"temel": "Pencereler son 3, 7, 30, 90 gün ve bütün geçmiş. Dilimlerde adet, toplam ve karşı taraf varsa farklı karşı taraf sayısı hesaplanır. Öteki ölçüler pencere başına bir kez, yön ya da ana kırılım alındıysa ayrıca onların her değeri için hesaplanır",
                   "genis": "Pencereler son 1, 3, 7, 14, 30, 60, 90, 180, 365 gün ve bütün geçmiş. Dilimlerde adet, toplam, ortalama, en büyük, farklı değer ve karşı taraf varsa farklı karşı taraf sayısı. Öteki ölçüler pencere başına bir kez, yön ya da ana kırılım alındıysa ayrıca onların her değeri için hesaplanır",
                   "tam": "Geniş pencereler. Her ölçü her dilimde ayrıca hesaplanır (en çok değişken)"}
# KODUN EKLERI: tek kolona degil kolonlar arasi bulguya dayanan ogeler (aday tablosunun sonunda, ayni «Alınsın / Alınmasın»
# secimiyle). Yalniz dayanagi varken listelenir.
EK_SINIF_ADI = "Kodun eki"
EKLER = collections.OrderedDict([
    ("@referans", "Referans tarihi"), ("@refgunu", "Referans günü"), ("@onceki", "Önceki dönem"), ("@seri", "30 günlük seri"), ("@yon", "Yön"), ("@yoncapraz", "Yöne göre kırılım"), ("@karsi", "Karşı taraf"),
    ("@ana", "Ana kırılım"), ("@varlik", "Değer dağılımı"), ("@ortak", "İki değerde de görülen"), ("@saat", "Günün saati"), ("@haftasonu", "Hafta sonu"),
    ("@tatil", "Tatil ve bayram"), ("@isdisi", "Bayram çevresi ve iş günü"), ("@aygunu", "Ayın günü"), ("@haftagunu", "Haftanın günü"),
    ("@okul", "Okul tatili"), ("@indirim", "İndirim ve alışveriş dönemi"), ("@yurtdisi", "Yurt dışı tatilleri"), ("@mevsim", "Mevsim"), ("@gunluk", "Günlük yoğunluk"), ("@dagilim", "Tutar dağılımı"), ("@sonislem", "Son işlemler"), ("@metin", "Açıklama metni"), ("@tutar", "Tutar dilimi"),
    ("@ayni", "İki tarafta aynı değer"), ("@soyad", "Aynı soyad")])
# TAKVIM EKLERI (olay tarihinin gununden; degisken_uretim «takvim» boyutu). Dilimler yalniz TAKVIM_PENCERE_EN_AZ gun ve daha
# uzun pencerelerde uretilir: 3 ya da 7 gunluk pencerede «bayramda yapilan islem» hemen her kimlikte 0 olurdu.
TAKVIM_EKLERI = (("@tatil", ("resmi_tatil", "dini_bayram", "bayram_oncesi")),
                 ("@isdisi", ("arife", "bayram_sonrasi", "ramazan_ayi", "kopru", "is_disi")),
                 ("@aygunu", ("ay_basi", "ay_ortasi", "ay_sonu", "ay_son3")),
                 ("@haftagunu", ("pzt", "sal", "car", "per", "cum", "cmt", "paz")),
                 ("@okul", ("okul_yaz", "yariyil")), ("@indirim", ("kasim", "efsane_cuma", "yil_alis", "okul_don", "ozel_gun")),
                 ("@yurtdisi", ("noel", "paskalya")), ("@mevsim", ("kis", "ilkbahar", "yaz", "sonbahar")))
# Temel kapsamda KENDILIGINDEN alinmayan takvim ekleri (dilim sayisi cok; kullanici tiklayip alabilir)
TAKVIM_TEMELDE_YOK = ("@isdisi", "@haftagunu", "@okul", "@indirim", "@yurtdisi", "@mevsim")
TAKVIM_PENCERE_EN_AZ = 30
# TUTAR DILIMI: en cok bu kadar sayi kolonu icin (tablodaki sirayla ilkler). Sinirlar kolon ozetindeki ortanca ve %95'lik deger;
# yuvarlak deger kati ortancanin basamagindan (ortanca 1.368 -> 1.000 ve katlari).
COK_DEGISKEN = 4000                     # bundan cok degisken uretecek adayda uyari yazilir (sorgu agirlasir, tablo cok genisler)
TUTAR_DILIM_EN_COK = 2
AYNI_DEGER_EN_COK = 2
GEREKCE = "Kimlik içi profildeki her kolon, özetleme ailesine göre kurallarla eklendi (dil modeli kullanılmadı)."
PROFIL_GEREK = "Önce kimlik içi profili hesaplayın: aday, hangi kolonların kimlik içinde değiştiğine göre kurulur."
DURUMLAR = {"anahtar": "Anahtar", "alindi": "Alınıyor", "alinmadi": "Alınmıyor", "uygulanmaz": "Uygulanmaz"}


def _sayi_yaz(v):
    """Kolon ozetindeki sayi -> tarife yazilacak metin (gereksiz sifirlar atilir)."""
    return ("%.4f" % float(v)).rstrip("0").rstrip(".")


def _tr_sayi(v):
    """Sayinin ekranda okunan hali: binlik ayraci nokta, ondalik virgul (1348.35 -> 1.348,35)."""
    tam, _n, kesir = str(v).partition(".")
    eksi, tam = ("-", tam[1:]) if tam.startswith("-") else ("", tam)
    return eksi + "{:,}".format(int(tam or 0)).replace(",", ".") + (("," + kesir) if kesir else "")


def _profil(t):
    p = t.get("kimlik_profil")
    return p if isinstance(p, dict) and p.get("kimlik_sayisi") else None


def _kayit(t):
    k = t.get("ozet_aday")
    return k if isinstance(k, dict) else {}


def imza(t):
    """Adayi BELIRLEYEN her seyin ozeti (profil, tekil kimlik, calisilan kolonlar, yeni kolonlar, kullanicinin secimi, kolon
    ozetinin zamani, karsi taraf kolonlari, metin konulari)."""
    p, k = _profil(t) or {}, _kayit(t)
    tema = metin_tema.tam_kayitlar(t)                   # (yalniz TABLONUN TAMAMINDAN sayilan konular degisken uretir)
    govde = [ADAY_SURUM, p.get("zaman"), p.get("kimlik"), p.get("kaynak"), ks.roller(t), list(t.get("kolonlar") or []), ks.sade_turetleri(t),
             [(b.get("tur"), b.get("kolonlar"), b.get("oran")) for b in _bulgular(t)], [d["kod"] for d in dayanak(t)], k.get("ozet_izin"),
             k.get("secim") or {}, k.get("zaman"), k.get("ana"), kapsam(t), (t.get("ozet") or {}).get("zaman"), ks.ornek_taraflari(t),
             sorted((a, [[x.get("ad"), list(x.get("sozcukler") or []), list(x.get("haric") or [])] for x in (v or {}).get("temalar") or []]) for a, v in tema.items() if isinstance(v, dict))]
    return hashlib.sha1(json.dumps(govde, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:12]


# ADAYIN KULLANDIGI BULGU TURLERI ve tablonun tamamindaki sayimda gereken en az pay (kolon_iliski'nin kesfederken aradigi pay).
# «ayni» ve «icerir» icin pay adayin kendi kosulunda aranir (kopya kolon: her satir; kapsayan metin: yuzde 99).
BULGU_TURLERI = {"tarih_sirasi": 0.95, "ikisinden_biri": 0.95, "ayni": 0.0, "icerir": 0.0}


def _bulgu_ayir(t):
    """Kolonlar arasi bulgular (kolon ozeti SECILEN satirlarda kesfeder) -> (sayilan, bekleyen).
    sayilan: TABLONUN TAMAMINDA sayilmis olanlar; "bakilan", "uyan", "oran" tablonun tamamindaki sayimdir (pay BULGU_TURLERI'nin
             altindaysa bulgu DUSER: secilen satirlarda gorulen iliski tablonun tamaminda tutmuyor).
    bekleyen: adayin kullandigi turden olup tablonun tamaminda henuz SAYILMAMIS bulgular (degisken kararina GIRMEZ)."""
    from fe_agent import kolon_iliski, tablo_yorum
    il = kolon_iliski.sec((t.get("ozet") or {}).get("iliski"), t.get("kolonlar") or [])
    if not il:
        return [], []
    il = tablo_yorum.tam_sayimi_isle(t, il)
    sayilan, bekleyen = [], []
    for b in il.get("bulgular") or []:
        if b.get("tur") not in BULGU_TURLERI:
            continue
        tam = kolon_iliski.tam_sayimi(b, il)
        if tam["durum"] == "yok":
            bekleyen.append(b)
        elif tam["durum"] == "sayildi" and tam["bakilan"]:
            oran = float(tam["uyan"]) / float(tam["bakilan"])
            if oran >= BULGU_TURLERI[b["tur"]]:
                sayilan.append(dict(b, bakilan=tam["bakilan"], uyan=tam["uyan"], oran=round(oran, 6)))
    return sayilan, bekleyen


def _bulgular(t):
    """Degisken kararina giren kolonlar arasi bulgular: yalniz TABLONUN TAMAMINDA sayilmis olanlar (yoksa [])."""
    return _bulgu_ayir(t)[0]


# ===========================================================================
# DAYANAK. KURAL: kullanici ACIKCA secmediyse tablonun bir bolumunden (orneklem, hizli taramanin dosyalari, secilen / ilk
# satirlar) DEGISKEN KARARI VERILMEZ. Aday uc bilgiye dayanir; biri tablonun bir bolumunden geldiyse aday KURULMAZ ve ekran ne
# yapilacagini soyler:
#   profil : kimlik ici profil tablonun tamamindan hesaplanmamis (ve kullanici bolumu secmemis: kayitta "secildi" yok)
#   ozet   : calisilan kolonlardan bazilarinin olculeri hizli taramadan (kolon ozetinde "ornekten" / "yuzdelik_ornekten");
#            kullanici «Hızlı Taramayla Kur» demediyse (kayit: ozet_aday["ozet_izin"] = kolon ozetinin zamani)
#   iliski : adayin kullandigi kolon iliskileri tablonun tamaminda sayilmamis (_bulgu_ayir'in «bekleyen»i)
# Metin konulari ayrica: yalniz tablonun tamamindan sayilan konu kaydi degisken uretir (metin_tema.tam_kayitlar).
# ===========================================================================
def ozet_bolum(t):
    """Calisilan kolonlardan, olculeri HIZLI TARAMADAN gelenler (kullanici «Hızlı Taramayla Kur» dediyse []). Kategorik degerler,
    bos orani, en kucuk / en buyuk ve takvim hizli taramada da tablonun tamamindandir; ortalama, sapma, yuzdelik ve farkli
    deger sayisi tablonun bir bolumundendir."""
    oz = t.get("ozet") if isinstance(t.get("ozet"), dict) else {}
    kolon = oz.get("kolon") or {}
    hizli = [k for k in (t.get("kolonlar") or []) if isinstance(kolon.get(k), dict) and (kolon[k].get("ornekten") or kolon[k].get("yuzdelik_ornekten"))]
    return [] if hizli and _kayit(t).get("ozet_izin") is not None and _kayit(t).get("ozet_izin") == oz.get("zaman") else hizli


def dayanak(t):
    """Adayi DURDURAN dayanak eksikleri: [{"kod": "profil" | "ozet" | "iliski", "metin", "adet"}] (bos: aday kurulabilir)."""
    cikti = []
    p = _profil(t) or {}
    if p and (p.get("kaynak") or "tam") != "tam" and not p.get("secildi"):
        cikti.append({"kod": "profil", "adet": 0, "metin": "Kimlik içi profil tablonun bir bölümünden hesaplanmış (%s)" % kimlik_profil.KAYNAK_ADI.get(p.get("kaynak"), "bölüm")})
    hizli = ozet_bolum(t)
    if hizli:
        cikti.append({"kod": "ozet", "adet": len(hizli), "metin": "%d kolonun ölçüleri hızlı taramadan" % len(hizli)})
    bekleyen = _bulgu_ayir(t)[1]
    if bekleyen:
        cikti.append({"kod": "iliski", "adet": len(bekleyen), "metin": "%d kolon ilişkisi tablonun tamamında sayılmadı" % len(bekleyen)})
    return cikti


def ozet_izin(durum, tablo, ver=True):
    """Kullanici ACIKCA secti: aday hizli taramadan gelen kolon olculeriyle de kurulsun (kolon ozeti yenilenince secim duser)."""
    klasor = ks._klasor(durum)

    def islev(v):
        t = ks._tablo(v, tablo)
        k = t.setdefault("ozet_aday", {})
        if ver:
            k["ozet_izin"] = (t.get("ozet") or {}).get("zaman")
        else:
            k.pop("ozet_izin", None)
    ks._guncelle(klasor, islev)
    if not dayanak(ks._tablo(ks._oku(klasor), tablo)):      # (baska eksik kaldiysa aday yine kurulmaz; ekran onu gosterir)
        hesapla(durum, tablo)


def kapsam(t):
    k = str(_kayit(t).get("kapsam") or "")
    return k if k in KAPSAM_AYAR else KAPSAM_VARSAYILAN


def _gun(metin):
    try:
        return datetime.date(*[int(x) for x in str(metin or "")[:10].split("-")])
    except Exception:           # pylint: disable=broad-except
        return None


def pencereler(o, bicim, kapsam_=KAPSAM_VARSAYILAN):
    """Olay tarihi kolonunun pencereleri: (gun pencereleri, ay pencereleri). Verinin kapsadigi sureden KISA olanlar (daha
    uzunu «butun gecmis» penceresiyle ayni degiskeni uretirdi; o pencere her adaya eklenir). Olay tarihi GUN iceriyorsa
    gun pencereleri, yalniz donem (YYYYAA) ise ay pencereleri. Sure kolon ozetindeki takvimden."""
    tk = (o or {}).get("takvim") or {}
    ilk, son = _gun(tk.get("ilk")), _gun(tk.get("son"))
    if not ilk or not son:
        return [], []
    if bicim in donusum.GUN_BICIMLERI:
        return [n for n in KAPSAM_AYAR[kapsam_]["gun"] if n < (son - ilk).days + 1], []
    return [], [n for n in AY_PENCERE if n < (son.year - ilk.year) * 12 + (son.month - ilk.month) + 1]


def _degerler(dag, o, kolon):
    """Kirilim kolonunun dilim olacak degerleri: en sik KIRILIM_DEGER_EN_COK deger (dagilim dosyasindan; yoksa ozetteki en
    sik degerler). Bos metin deger olmaz."""
    liste = dag.get(kolon) if dag.get(kolon) is not None else ((o or {}).get("en_sik") or [])
    cikti = []
    for x in liste:
        d = str(x[0])
        if d.strip() != "" and d not in cikti:
            cikti.append(d)
        if len(cikti) >= KIRILIM_DEGER_EN_COK:
            break
    return cikti


def _zaman_adaylari(t, satirlar_):
    """Olay tarihi olabilecek kolonlar: {kolon: {"bicim", "gun", "ay", "gun_sayisi"}} (bicimi ve takvimi olan, kimlik icinde
    degisen tarih kolonlari)."""
    from fe_agent import iskelet
    ozet = ((t.get("ozet") or {}).get("kolon")) or {}
    cikti = {}
    for x in satirlar_:
        if x["sinif"] != "degisen" or x["aile"] != "zaman":
            continue
        o = ozet.get(x["ad"]) or {}
        bicim = iskelet.bicim_bul(o)
        if not bicim or baz_oneri.referans_tarihi(o) is None:
            continue
        g, a = pencereler(o, bicim, kapsam(t))
        cikti[x["ad"]] = {"bicim": bicim, "gun": g, "ay": a, "gun_sayisi": int((o.get("takvim") or {}).get("gun") or 0)}
    return cikti


def olay_tarihi(t, adaylar):
    """Secili olay tarihi kolonu ("" = yok). Kullanici sectiyse o; secmediyse GUN iceren ve en cok farkli gunu olan kolon."""
    k = _kayit(t)
    if "zaman" in k:
        return k["zaman"] if k["zaman"] in adaylar else ""
    if not adaylar:
        return ""
    return sorted(adaylar, key=lambda a: (adaylar[a]["bicim"] not in donusum.GUN_BICIMLERI, -adaylar[a]["gun_sayisi"], a))[0]


def _sayi_kolonu(o):
    """Kolon kaynakta SAYI tipinde mi (az farkli degerli sayi kolonu ozette «kategorik» gorunur; kaynak turu sayidir)."""
    return "sayısal" in ((o or {}).get("tur"), (o or {}).get("kaynak_tur"))


def kod_sayi_mu(ad, o):
    """SAYI TIPINDE KOD KOLONU: kolon ozeti «sayısal» diyor ama ADI numara / kod kolonu oldugunu gosteriyor (banka kodu, sube
    kodu). Toplami, ortalamasi, yuzdeligi anlamsizdir: Kolon Özeti'nde «Sayısal» grubunda gosterilmez, kirilimlarda sayi
    kolonu olmaz, dil modeline dagilim olculeri yazilmaz. (Kimlik benzeri kolon ayri ele alinir; kategorik kolon zaten degerleriyle gorunur.)"""
    o = o if isinstance(o, dict) else {}
    return o.get("tur") == "sayısal" and not o.get("kimlik") and bool(KOD_AD.search(str(ad)))


def kolon_tipi(ad, o, sema="", kimlik=False, kisisel=False):
    """KOLONUN TIPI, iki duzeyde: {"basit", "detay"}. KOD belirler (dil modeli degil), kolon ozetinden; ozet yoksa / bekliyorsa semadan.
    basit: Sayısal | Kategorik | Metin | Tarih | Kimlik (kolon NASIL KULLANILIR; Kolon Özeti gruplariyla ayni ayrim. Sayi tipindeki
           kod kolonu buyukluk olmadigi icin Kategorik, musteri numarasi gibi kolon Kimlik'tir).
    detay: nasil saklandigi ve ozelligi («Ondalıklı Sayı», «Sayı Kodu, 340 Farklı Değer», «Metin, İki Değerli», «Günlük Tarih, Saatli»).
    kimlik: kolon TEKIL KIMLIK rolunde (basit tip her zaman Kimlik). kisisel: yorumun kisisel veri buldugu kolon (kolon ozeti
    «kısa metin» dese de detay «Kişisel Veri»). Adi numara / kod gosteren, cok degerli kisa metin kolonu da Kimlik'tir (basvuru numarasi)."""
    o = o if isinstance(o, dict) else {}
    sema = str(sema or "")
    if not o or o.get("bekliyor") or o.get("bos") == 1:
        basit, detay = {"tam sayı": ("Sayısal", "Tam Sayı"), "ondalıklı": ("Sayısal", "Ondalıklı Sayı"), "mantıksal": ("Kategorik", "Evet / Hayır"),
                        "tarih": ("Tarih", "Tarih"), "tarih (metin)": ("Tarih", "Metin Olarak Yazılmış Tarih")}.get(sema, ("Metin", "Metin"))
        return {"basit": basit, "detay": "Tamamen Boş" if o.get("bos") == 1 else detay}
    n = int(o.get("tekil") or 0)
    # (yaklasik ya da «ve üzeri» sayim oldugu gibi soylenir)
    farkli = "Tek Değerli" if n == 1 else "İki Değerli" if n == 2 else "%s%s Farklı Değer%s" % (
        "Yaklaşık " if o.get("tekil_yaklasik") else "", "{:,}".format(n).replace(",", "."), " ve Üzeri" if o.get("tekil_alt") else "")
    tur, tk = o.get("tur"), o.get("takvim") or {}
    if tur == "kategorik":
        sayi = o.get("kaynak_tur") == "sayısal"
        if tk:
            return {"basit": "Tarih", "detay": "%s Dönem, %s" % ("Aylık" if tk.get("duzey") == "ay" else "Günlük", farkli)}
        return {"basit": "Kategorik", "detay": "%s, %s" % ("Evet / Hayır" if sema == "mantıksal" else "Sayı Kodu" if sayi and KOD_AD.search(str(ad))
                                                            else "Sayı" if sayi else "Metin", farkli)}
    if tur == "sayısal":
        if o.get("kimlik") or kimlik:
            return {"basit": "Kimlik", "detay": "Sayı, " + farkli}
        if kod_sayi_mu(ad, o):
            return {"basit": "Kategorik", "detay": "Sayı Kodu, " + farkli}
        return {"basit": "Sayısal", "detay": "Tam Sayı" if o.get("tam") else "Ondalıklı Sayı"}
    if tur == "tarih":
        detay = ("%s Tarih" % ("Aylık" if tk.get("duzey") == "ay" else "Günlük")) if tk else "Tarih"
        if tk.get("saatli"):
            detay += ", Saatli"
        return {"basit": "Tarih", "detay": detay + (", Metin Olarak Yazılmış" if o.get("metin_tarih") else ", Sayı Olarak Yazılmış" if o.get("sayi_tarih") else "")}
    mt = o.get("metin_turu")
    if kimlik or mt == "kimlik":
        return {"basit": "Kimlik", "detay": "Metin, " + farkli}
    if mt == "kisisel" or (kisisel and mt != "serbest"):
        return {"basit": "Metin", "detay": "Kişisel Veri"}
    if mt in ("kisa", None, "") and KOD_AD.search(str(ad)) and n > 2:
        return {"basit": "Kimlik", "detay": "Metin, " + farkli}
    return {"basit": "Metin", "detay": {"serbest": "Serbest Metin", "kisisel": "Kişisel Veri", "kisa": "Kısa Metin"}.get(mt, "Metin")}


def _kod_kolonu(ad, o):
    """Sayi tipindeki kolon aslinda bir NUMARA / KOD mu: kolon ozeti kimlik benzeri diyorsa, adi oyle bitiyorsa ya da
    degerleri hep ayni basamak sayisinda, en az NUMARA_BASAMAK basamakli tam sayilarsa (kimlik, hesap, kart numarasi)."""
    o = o or {}
    if o.get("kimlik") or KOD_AD.search(str(ad)):
        return True
    try:
        m, p = abs(int(o.get("medyan"))), abs(int(o.get("p95")))
    except (TypeError, ValueError):
        return False
    return bool(o.get("tam")) and m >= 10 ** (NUMARA_BASAMAK - 1) and len(str(m)) == len(str(p))


def _yer_tutucu(o):
    """NUMARA kolonunda «bos» anlamina gelen YER TUTUCU degerler: (degerler, satir payi). Eksi en kucuk deger satirlarin en
    az yuzde 1'indeyse (or. -999) ve sifirin payi YER_TUTUCU_PAY'i asiyorsa sifir. Kolon ozetinden (sayi kolonu)."""
    o = o or {}
    if o.get("tur") != "sayısal":
        return [], 0.0
    degerler, pay = [], 0.0
    try:
        en_kucuk = float(o.get("min"))
        if en_kucuk < 0 and o.get("p1") is not None and float(o.get("p1")) == en_kucuk:
            degerler.append(str(int(en_kucuk)) if en_kucuk == int(en_kucuk) else str(en_kucuk))
            pay += float(o.get("negatif") or 0)
    except (TypeError, ValueError):
        pass
    if float(o.get("sifir") or 0) >= YER_TUTUCU_PAY:
        degerler.append("0")
        pay += float(o.get("sifir") or 0)
    return degerler, pay


def _taraf_ciftleri(gonderen, alici, kolonlar):
    """Islemin iki tarafinin ES kolonlari: [(gonderen tarafinin kolonu, alici tarafinin kolonu)]. Gonderen ve alici kolonunun
    ADLARI yalniz bir parcada ayrilir (or. X_GONDEREN_NO / X_ALICI_NO); o parcayi tasiyan her kolonun, parca degisince adi
    cikan esi aranir (hesap numarasi, kimlik numarasi, ad, banka kodu ...)."""
    g, l = str(gonderen), str(alici)
    i = 0
    while i < min(len(g), len(l)) and g[i] == l[i]:
        i += 1
    j = 0
    while j < min(len(g), len(l)) - i and g[-1 - j] == l[-1 - j]:
        j += 1
    gp, lp = g[i:len(g) - j], l[i:len(l) - j]
    if len(gp) < 2 or len(lp) < 2:
        return []
    kume, cikti = set(kolonlar), []
    for k in kolonlar:
        if k in (g, l) or gp not in k:
            continue
        es = k.replace(gp, lp, 1)
        if es in kume and es != k and es != l and (k, es) not in cikti:
            cikti.append((k, es))
    return cikti


def kur(klasor, veri, tablo, birak=()):
    """birak: degisken siniri asildigi icin KENDILIGINDEN alinmayacak ekler (bkz. SINIR_BIRAK; kullanicinin sectigi birakilmaz).
    Aday: (satirlar, dil modeli bicimindeki ham adim | None). satirlar: profilin her kolonu icin {"ad", "sinif",
    "sinif_adi", "aile_adi", "tur", "metin": adayda ne olur, "durum": anahtar / alindi / alinmadi / uygulanmaz, "degisir":
    kullanici alip cikarabilir mi, "neden", "konu": serbest metin kolonu mu (konulari cikarilabilir)}; sonda KODUN EKLERI
    (EKLER: "ad" = "@...", "etiket" = gorunen ad)."""
    from fe_agent import iskelet
    t = ks._tablo(veri, tablo)
    profil = _profil(t)
    if not profil:
        raise AdimHatasi(PROFIL_GEREK)
    eksik = dayanak(t)
    if eksik:               # (kullanici secmediyse tablonun bir bolumunden degisken karari verilmez)
        raise AdimHatasi("Özetleme kurulmadı: %s." % ". ".join(d["metin"] for d in eksik))
    kimlik = [k for k in ks.roller(t)["kimlik"]["kolonlar"]]
    if not kimlik:
        raise AdimHatasi(sade_ozet.KIMLIK_GEREK)
    ozet = ((t.get("ozet") or {}).get("kolon")) or {}
    try:
        dag = ks._dagilim_oku(klasor, tablo).get("kolon") or {}
    except Exception:           # pylint: disable=broad-except
        dag = {}
    secim = _kayit(t).get("secim") or {}
    tema = metin_tema.tam_kayitlar(t)                   # (yalniz TABLONUN TAMAMINDAN sayilan konular degisken uretir)
    kesin = (profil.get("kaynak") or "tam") == "tam"       # («sabit» yalniz tablonun tamamindan hesaplanan profilde kesindir)
    liste = kimlik_profil.satirlar(t, profil)
    sinif = dict((x["ad"], x["sinif"]) for x in liste)
    aile0 = dict((x["ad"], x["aile"]) for x in liste)
    sira = [x["ad"] for x in liste]
    z_aday = _zaman_adaylari(t, liste)
    z_kolon = olay_tarihi(t, z_aday)
    taraflar = [k for k in ks.ornek_taraflari(t) if k not in kimlik]
    olculer, suzgecler, satirlar_ = [{"kolon": "", "islev": "adet"}], [], []
    karsi = None
    roller_ = ks.roller(t)
    rol_kirilim = list((roller_.get("kirilim") or {}).get("kolonlar") or [])       # (KIRILIM rolu: deger basina ayri degiskenler; ana kirilim)
    hedefler = set(roller_["hedef"]["kolonlar"])      # HEDEF kolonundan degisken URETILMEZ (model hedefi gormus olurdu)
    bulgular = _bulgular(t)

    def al(ad, varsayilan):
        return bool(secim[ad]) if ad in secim else varsayilan

    # ---- KOLONLAR ARASI BULGULARDAN: referans tarihi kolonu ve islemin iki tarafi ----
    # REFERANS: olay tarihi <= R bulgusu olan, kimlik icinde SABIT tarih kolonu. Pencereler her kimligin KENDI tarihinden
    # geriye sayilir (yoksa tablonun son gununden: her kimlik icin ayni tarih).
    ref_aday = [b["kolonlar"][1] for b in bulgular if b.get("tur") == "tarih_sirasi" and z_kolon and b["kolonlar"][0] == z_kolon
                and sinif.get(b["kolonlar"][1]) == "sabit" and iskelet.bicim_bul(ozet.get(b["kolonlar"][1]) or {})]
    ref_kolon = ref_aday[0] if ref_aday and al("@referans", True) else ""
    # IKI TARAF: kimlik (ya da kimlik icinde sabit) kolonu A, her satirda G ya da L kolonuna esit: A = G giden, A = L gelen
    taraf_aday = [b["kolonlar"] for b in bulgular if b.get("tur") == "ikisinden_biri" and len(b["kolonlar"]) == 3
                  and sinif.get(b["kolonlar"][0]) in ("anahtar", "sabit") and all(sinif.get(k) == "degisen" for k in b["kolonlar"][1:])]
    cift = None
    if taraf_aday:
        a_, g_, l_ = taraf_aday[0]
        if (ALICI_AD.search(g_) and not ALICI_AD.search(l_)) or (GONDEREN_AD.search(l_) and not GONDEREN_AD.search(g_)):
            g_, l_ = l_, g_
        adli = bool(GONDEREN_AD.search(g_) or ALICI_AD.search(l_))
        cift = {"kimlik": a_, "gonderen": g_, "alici": l_, "etiket": ("Giden", "Gelen") if adli else ("%s tarafı" % g_, "%s tarafı" % l_)}
    taraf_kolonlari = set([cift["gonderen"], cift["alici"]]) if cift else set()

    # ---- IKI TARAFIN ES KOLONLARI (adlarindan): numara ciftleri (hesap, kimlik numarasi), ad cifti, ozellik ciftleri (banka) ----
    def numara(k):
        o = ozet.get(k) or {}
        tek = o.get("kelime_ort") is None or float(o["kelime_ort"]) < COK_SOZCUK         # (sayi kolonunda sozcuk olcusu yok)
        return (aile0.get(k) == "farkli" and tek) or (aile0.get(k) == "olcu" and _kod_kolonu(k, o)) \
            or (aile0.get(k) == "kisisel" and o.get("kelime_ort") is not None and tek)

    def ad_kolonu(k):       # kisi / kurum ADI: kisisel veri, birden cok sozcuk
        return aile0.get(k) in ("kisisel", "farkli") and float((ozet.get(k) or {}).get("kelime_ort") or 1) >= COK_SOZCUK
    es = _taraf_ciftleri(cift["gonderen"], cift["alici"], [k for k in sira if sinif.get(k) == "degisen"]) if cift else []
    numara_es = [c for c in es if numara(c[0]) and numara(c[1])]
    ad_es = [c for c in es if ad_kolonu(c[0]) and ad_kolonu(c[1])]
    # BASKA TABLODAN ALINAN, TARAFI BELLI KOLON (or. firma listesinden alicinin firma turu): eslesme kolonlarinin HEPSI islemin
    # AYNI tarafinin kolonuysa (alici hesap numarasi, alici kimlik numarasi ...) kolon o tarafi anlatir. Degerleri karsi taraf o
    # iken sayilir (alicinin degeri GIDEN islemde, gonderenin degeri GELEN islemde): bkz. degisken_uretim «taraf».
    taraf_kolon = {}
    if cift:
        yan = {"gonderen": set([cift["gonderen"]] + [c[0] for c in es]), "alici": set([cift["alici"]] + [c[1] for c in es])}
        for td in ks.sade_turetleri(t):         # (o tarafin kolonundan TURETILEN kolon da o taraftadir: or. ozel degeri bos sayilmis hali)
            for y_ in ("gonderen", "alici"):
                if td.get("tur") not in ("ekle", "kural") and td.get("kolon") in yan[y_] and not td.get("kolon2") and td.get("ad"):
                    yan[y_].add(td["ad"])
        for td in ks.sade_turetleri(t):
            sol = [str(c[0]) for c in list(td.get("anahtar") or []) + list(td.get("yedek") or [])] if td.get("tur") == "ekle" else []
            for y_ in ("gonderen", "alici"):
                if sol and all(k in yan[y_] for k in sol):
                    taraf_kolon[td["ad"]] = y_
    ozellik_es = [c for c in es if aile0.get(c[0]) == "kirilim" and aile0.get(c[1]) == "kirilim" and c[0] not in taraf_kolon and c[1] not in taraf_kolon]
    numara_es_kolon = set(k for c in numara_es for k in c)
    ad_es_kolon = set(k for c in ad_es for k in c)

    def konu_adayi(k):      # SERBEST METIN, ya da cok sozcuklu KISA metin (aciklama kolonu kisa yazilmis olabilir); ad kolonu degil
        o = ozet.get(k) or {}
        return sinif.get(k) == "degisen" and (aile0.get(k) == "konu" or (aile0.get(k) == "farkli" and o.get("tur") == "metin" and k not in ad_es_kolon
                                                                         and float(o.get("kelime_ort") or 1) >= COK_SOZCUK and int(o.get("tekil") or 0) >= KONU_TEKIL_EN_AZ))
    ozellik_es_kolon = set(k for c in ozellik_es for k in c)
    # KARSI TARAFIN DEGERI: en az eksigi (bos + yer tutucu) olan cift; esitse farkli degeri AZ olan (kisi duzeyi, hesap degil)
    anahtar_cift, yer = None, {}
    if cift:
        for k in [cift["gonderen"], cift["alici"]] + sorted(numara_es_kolon, key=sira.index):
            degerler_, pay = _yer_tutucu(ozet.get(k))
            yer[k] = {"degerler": degerler_, "eksik": float((ozet.get(k) or {}).get("bos") or 0) + pay}
        adaylar_ = [(cift["gonderen"], cift["alici"])] + numara_es
        anahtar_cift = sorted(adaylar_, key=lambda c: (round(max(yer[c[0]]["eksik"], yer[c[1]]["eksik"]), 2),
                                                       sum(int((ozet.get(k) or {}).get("tekil") or 0) for k in c), adaylar_.index(c)))[0]
    # KOPYA KOLON: baska bir kolonla HER satirda ayni (kolonlar arasi bulgu); tablodaki sirayla sonraki kopya sayilir
    kopya = {}
    for b in bulgular:
        if b.get("tur") == "ayni" and float(b.get("oran") or 0) >= 1.0 and len(b["kolonlar"]) == 2 and all(k in sira for k in b["kolonlar"]):
            ilk_, son_ = sorted(b["kolonlar"], key=sira.index)
            kopya.setdefault(son_, ilk_)
    # DUZELTILMIS TUTAR: «Tutarı düzelt» adimiyla katsayiyla duzeltilmis hali uretilen HAM tutar kolonu -> duzeltilmis kolonun adi
    duzeltilen = {}
    for td in ks.sade_turetleri(t):
        d_ = td.get("duzelt") if isinstance(td, dict) and td.get("tur") == "ekle" and isinstance(td.get("duzelt"), dict) else None
        if d_ and td.get("ad") in sira and d_.get("kolon") in sira:
            duzeltilen.setdefault(str(d_["kolon"]), str(td["ad"]))
    # KAPSAYAN METIN: baska bir serbest metin kolonunu icinde tasiyan metin kolonu (konular icteki kolondan cikarilir)
    kapsayan = {}
    for b in bulgular:
        if b.get("tur") == "icerir" and float(b.get("oran") or 0) >= 0.99 and len(b["kolonlar"]) == 2 \
                and all(konu_adayi(k) for k in b["kolonlar"]):
            kapsayan.setdefault(b["kolonlar"][0], b["kolonlar"][1])

    # ---- ANAHTAR: kimlik + kimlik icinde SABIT kolonlar. Yer azsa once ROL kolonlari (hedef, donem, segment), sonra
    #      referans tarihi ve iki tarafin kimlik kolonu, sonra otekiler (tablodaki sirayla). Tumuyle bos kolon tasinmaz ----
    sinir = donusum.OZET_ANAHTAR_EN_COK
    oncelik = [k for r in ("hedef", "donem", "segment") for k in roller_[r]["kolonlar"]] + ref_aday[:1] + ([cift["kimlik"]] if cift else [])
    bos_kolon = set(x["ad"] for x in liste if float((ozet.get(x["ad"]) or {}).get("bos") or 0) >= 1.0)
    istenen = [x["ad"] for x in liste if x["sinif"] == "sabit" and x["ad"] not in bos_kolon
               and al(x["ad"], kesin and (ozet.get(x["ad"]) or {}).get("metin_turu") != "kisisel")]
    sirali = sorted(istenen, key=lambda k: (oncelik.index(k) if k in oncelik else len(oncelik), istenen.index(k)))
    alinan = set(sirali[:max(0, sinir - len(kimlik))])
    anahtar = list(kimlik) + [k for k in istenen if k in alinan]
    tasinir = bool(cift) and cift["kimlik"] in anahtar

    metin_kolonlari, sayi_aday, varlik_aday = [], [], []
    for x in liste:
        ad, o = x["ad"], ozet.get(x["ad"]) or {}
        s = {"ad": ad, "sinif": x["sinif"], "sinif_adi": x["sinif_adi"], "aile_adi": x["aile_adi"], "tur": x["aile"], "metin": "", "durum": "uygulanmaz", "degisir": False, "neden": ""}
        aile = x["aile"]
        if x["sinif"] == "degisen" and (ad in taraf_kolonlari or ad in numara_es_kolon or (aile == "olcu" and _kod_kolonu(ad, o))):
            aile = "farkli"             # numara / kod kolonu: toplami alinmaz
        elif x["sinif"] == "degisen" and ad in ozellik_es_kolon:
            aile = "farkli"             # iki tarafin ayni ozelligi (or. banka kodu): deger basina dilim acilmaz
        elif konu_adayi(ad) and ad not in hedefler:
            aile = "konu"
        if x["sinif"] == "degisen" and ad in rol_kirilim and ad not in taraf_kolonlari and ad not in hedefler:
            aile = "kirilim"            # KULLANICI «kırılım» dedi: deger basina ayri degiskenler (sayi tipli kod kolonu da)
        if x["sinif"] == "anahtar":
            s.update(durum="anahtar", metin="Anahtar: sade tabloda her satır bir %s" % " + ".join(kimlik))
        elif x["sinif"] == "olculmedi":
            s["neden"] = "Kolonun tipi karşılaştırılamadığı için kimlik içinde değişip değişmediği ölçülemedi"
            s["metin"] = "Değişken üretilmez"
        elif ad in bos_kolon:
            s.update(metin="Değişken üretilmez", neden="Kolon tümüyle boş")
        elif x["sinif"] == "sabit":
            kisisel = o.get("metin_turu") == "kisisel"
            s.update(degisir=True, metin="Anahtara eklenir: Sade tabloda olduğu gibi taşınır" + (". Pencerelerin referans tarihi" if ad == ref_kolon else ""))
            if ad in alinan:
                s["durum"] = "alindi"
            elif ad in istenen:
                s.update(durum="alinmadi", neden="Anahtar en çok %d kolon olabilir; başka bir sabit kolonu çıkarırsanız bu alınır" % sinir)
            else:
                s["durum"] = "alinmadi"
                if ad not in secim:
                    s["neden"] = ("Kişisel veri: kendiliğinden taşınmaz" if kisisel else
                                  "Profil tablonun bir bölümünden: «sabit» kesin değil, kolon tablonun tamamında değişiyorsa kimlik başına tek satır bozulur. Profili tablonun tamamında hesaplayın ya da kendiniz alın")
        elif ad in hedefler:
            # (kimlik icinde SABIT hedef yukarida anahtarla tasinir; DEGISEN hedef ozetlenmez)
            s.update(metin="Değişken üretilmez", neden="Hedef kolonu: ondan değişken üretilirse model hedefi görmüş olur")
        elif aile == "olcu":
            s.update(degisir=True, metin="%s toplamı, ortalaması, en küçüğü, en büyüğü, standart sapması" % ad)
            # (katsayiyla DUZELTILMIS hali olan ham tutar kendiliginden alinmaz: ayni degiskenler iki ayri olcekle uretilmesin)
            if al(ad, ad not in duzeltilen):
                s["durum"] = "alindi"
                olculer += [{"kolon": ad, "islev": i} for i in OLCU_ISLEVLERI]
            else:
                s["durum"] = "alinmadi"
                if ad in duzeltilen and ad not in secim:
                    s["neden"] = "«%s» bu kolonun katsayıyla düzeltilmiş halidir: Değişkenler düzeltilmiş tutardan üretilir" % duzeltilen[ad]
        elif aile == "kirilim":
            degerler = _degerler(dag, o, ad)
            if not degerler:
                s.update(metin="Değişken üretilmez", neden="Kolonun değerleri kolon özetinde yok")
            else:
                toplam = int(o.get("tekil") or len(degerler))
                s.update(degisir=True, metin="Değer başına ayrı değişkenler: %s%s" % (", ".join(degerler), (" (en sık %d değer; kolonda %d farklı değer var)" % (len(degerler), toplam)) if toplam > len(degerler) else ""))
                if ad in taraf_kolon:
                    s["metin"] += ". %s değeri: Yön alınmışsa yalnız %s işlemde sayılır" % (("Alıcının", cift["etiket"][0].lower()) if taraf_kolon[ad] == "alici" else ("Gönderenin", cift["etiket"][1].lower()))
                if al(ad, ad not in kopya):
                    s["durum"] = "alindi"
                    suzgecler.append(dict({"tur": "deger", "kolon": ad, "ad": ad, "dilimler": [{"degerler": [d]} for d in degerler]},      # (aciklamayi motor yazar: «<kolon> = <deger> olan»)
                                          **({"taraf": taraf_kolon[ad]} if ad in taraf_kolon else {})))
                    if _sayi_kolonu(o) and not _kod_kolonu(ad, o) and toplam >= SAYI_TEKIL_EN_AZ and ad not in taraf_kolon:
                        sayi_aday.append(ad)        # (az degerli SAYI kolonu: «sayi olarak» toplami da uretilebilir)
                    elif toplam > len(degerler) and not _sayi_kolonu(o):
                        varlik_aday.append((ad, True))      # (dilim olmayan degerleri de var: degerlerin dagilimi olculebilir)
                else:
                    s["durum"] = "alinmadi"
                    if ad in kopya and ad not in secim:
                        s["neden"] = "«%s» kolonuyla her satırda aynı değeri taşıyor: Aynı değişkenler iki kez üretilmez" % kopya[ad]
        elif aile == "zaman":
            if ad not in z_aday:
                s.update(metin="Değişken üretilmez", neden="Tarih biçimi ya da takvimi kolon özetinden okunamadı (takvim, kolon özeti tablonun tamamından hesaplanınca oluşur)")
            else:
                z = z_aday[ad]
                parca = (["son %s gün" % ", ".join(str(n) for n in z["gun"])] if z["gun"] else []) + (["son %s ay" % ", ".join(str(n) for n in z["ay"])] if z["ay"] else []) + ["bütün geçmiş"]
                gunlu = z["bicim"] in donusum.GUN_BICIMLERI
                s.update(degisir=True, metin="Olay tarihi: Pencereler %s. %s" % ("; ".join(parca),
                                                                               ("İşlem yapılan gün%s ve ay sayısı, son ve ilk işlemden bu yana gün" % ("" if kapsam(t) == "temel" else ", hafta")) if gunlu else "İşlem yapılan ay sayısı"))
                if ad == z_kolon:
                    s["durum"] = "alindi"
                    olculer += [{"kolon": "", "islev": i} for i in ((("gun", "ay", "son", "ilk") + (() if kapsam(t) == "temel" else ("hafta",)) if gunlu else ("ay",)))]
                else:
                    s["durum"] = "alinmadi"
                    if z_kolon:
                        s["neden"] = "Olay tarihi tek kolondur: şu an «%s» seçili. Bunu alırsanız olay tarihi bu kolon olur" % z_kolon
        elif aile == "farkli":
            taraf = ad in taraflar and len(taraflar) == 1 and not cift
            esli = ad in taraf_kolonlari or ad in numara_es_kolon or ad in ad_es_kolon      # iki taraftan birinin numarasi / adi: karsi taraf olculeri yonuyle sayar
            s.update(degisir=True, metin="Farklı değer sayısı" + ("; karşı taraf ölçüleri (farklı karşı taraf sayısı, en çok işlem yapılan karşı tarafla işlem sayısı, tekrar eden karşı taraf sayısı, yoğunlaşma)" if taraf else "")
                     + (" (numara ya da kod kolonu, toplamı alınmaz)" if x["aile"] == "olcu" else ""))
            if al(ad, not esli):
                s["durum"] = "alindi"
                olculer.append({"kolon": ad, "islev": "tekil"})
                if not taraf and not esli:
                    varlik_aday.append((ad, False))
                if taraf:
                    karsi = {"kolon": ad}
                    olculer += [{"kolon": "", "islev": i} for i in KARSI_ISLEVLERI]
            else:
                s["durum"] = "alinmadi"
                if esli and ad not in secim:
                    s["neden"] = "İşlemin iki tarafından birinin %s: Kimliğin kendisi de bu kolonda geçer. Karşı tarafı yönüyle «Karşı taraf» satırı sayar" % ("adı" if ad in ad_es_kolon else "numarası")
        elif aile == "konu":
            s["konu"] = True
            if not (ad in kapsayan and not ((tema.get(ad) or {}).get("temalar"))) and al(ad, True):
                metin_kolonlari.append(ad)      # (aciklama metni olculeri: konular cikarilmamis olsa da hesaplanir)
            eski_tema = set(k_ for k_, v_ in (t.get("metin_tema") or {}).items() if isinstance(v_, dict) and v_.get("temalar") and k_ not in tema) if isinstance(t.get("metin_tema"), dict) else set()
            temalar = [m for m in ((tema.get(ad) or {}).get("temalar") or []) if isinstance(m, dict) and m.get("ad") and m.get("sozcukler")]
            if ad in kapsayan and not temalar:
                s.update(metin="Değişken üretilmez", neden="«%s» kolonunun metnini içinde taşıyor: Konular o kolondan çıkarılır" % kapsayan[ad], konu=False)
            elif not temalar and ad in eski_tema:
                # (ESKI KAYIT: konular tablonun bir bolumunden cikarilmis; degisken uretmez)
                s.update(metin="Konular tablonun bir bölümünden çıkarılmıştı: Değişken üretmez. Tablonun tamamından yeniden çıkarın",
                         neden="Sözcükler artık tablonun tamamında sayılır. Okunan bölümde hiç geçmeyen bir sözcük tablonun geri kalanında çok geçebilir")
            elif not temalar:
                s.update(metin="Konu başına ayrı değişkenler (kira, maaş, borç gibi)", neden="Bu metin kolonunun konuları henüz çıkarılmadı")
            else:
                s.update(degisir=True, metin="Konu başına ayrı değişkenler: %s. Ayrıca açıklaması dolu işlem sayısı" % ", ".join(str(m["ad"]) for m in temalar))
                if al(ad, True):
                    s["durum"] = "alindi"
                    olculer.append({"kolon": ad, "islev": "dolu"})          # aciklama yazilmis islem sayisi
                    suzgecler.append({"tur": "icerir", "kolon": ad, "ad": ad, "diger": True,
                                      "dilimler": [dict({"etiket": "%s konulu" % str(m["ad"]).lower(), "sozcukler": list(m["sozcukler"])},
                                                         **({"haric": list(m["haric"])} if m.get("haric") else {})) for m in temalar]})
                else:
                    s["durum"] = "alinmadi"
        else:       # kisisel
            s.update(metin="Değişken üretilmez", neden="Kişisel veri: değeri değişken olmaz")
        s["durum_adi"] = DURUMLAR[s["durum"]]
        satirlar_.append(s)

    # ---- KODUN EKLERI (dayanagi olan listelenir; varsayilan «alinsin») ----
    def ek(anahtar_, metin, olur=True, neden="", varsayilan=True, etiket=""):
        if anahtar_ in birak and anahtar_ not in secim and olur and varsayilan:
            varsayilan, neden = False, SINIR_NEDEN
        alindi = olur and al(anahtar_, varsayilan)
        d = "alindi" if alindi else ("alinmadi" if olur else "uygulanmaz")
        satirlar_.append({"ad": anahtar_, "etiket": etiket or EKLER[anahtar_], "sinif": "ek", "sinif_adi": EK_SINIF_ADI, "aile_adi": "", "tur": "ek", "metin": metin,
                          "durum": d, "degisir": olur, "neden": neden, "durum_adi": DURUMLAR[d]})
        return alindi

    if ref_aday:
        ek("@referans", "Pencereler her kimliğin kendi %s tarihinden geriye sayılır. Alınmazsa tablonun son gününden sayılır: Her kimlik için aynı tarih" % ref_aday[0])
    gunlu_pencere = bool(z_kolon) and z_aday[z_kolon]["bicim"] in donusum.GUN_BICIMLERI and bool(z_aday[z_kolon]["gun"])
    # REFERANS GUNU: gun pencereleri referans gununun islemlerini de saysin mi (gun farki 0). Hicbir kapsamda kendiliginden
    # alinmaz: o gunku islem hedef olaydan sonra yapilmis olabilir (kullanicinin acik secimi).
    gun_dahil = ek("@refgunu", "Referans gününün işlemleri de sayılır (ör. son 3 gün: Referans günü ve önceki 3 gün). Alınmazsa sayılmaz. "
                   "O gün hedef olaydan sonra yapılan işlem varsa hedef sızar", olur=gunlu_pencere, neden="Gün içeren bir olay tarihi yok", varsayilan=False)
    # (bu iki satirin metni SONDA yazilir: hangi olculerin ve dilimlerin oldugu asagida belli olur; veride olmayan sey yazilmaz)
    onceki = ek("@onceki", "", olur=gunlu_pencere, neden="" if gunlu_pencere else "Olay tarihi gün içermiyor") if z_kolon else False
    # (30 gunluk seri: Temel kapsamda kendiliginden alinmaz, kullanici alabilir)
    seri = ek("@seri", "", olur=gunlu_pencere, neden="" if gunlu_pencere else "Olay tarihi gün içermiyor", varsayilan=kapsam(t) != "temel") if z_kolon else False
    yon_var = yon_capraz = False
    if cift:
        gerek = "" if tasinir else "«%s» kolonu anahtarda değil: Önce onu alın" % cift["kimlik"]
        kendi_metni = " ya da ".join(["%s hem gönderen hem alıcı" % cift["kimlik"]] + ["%s = %s" % c for c in numara_es])
        if ek("@yon", "%s (%s = %s), %s (%s = %s) ve kendi hesapları arası (%s) işlemler için ayrı değişkenler. Bu dilimlerde bütün ölçüler hesaplanır"
              % (cift["etiket"][0], cift["kimlik"], cift["gonderen"], cift["etiket"][1], cift["kimlik"], cift["alici"], kendi_metni), olur=tasinir, neden=gerek):
            yon_var = True
            suzgecler.insert(0, {"tur": "yon", "ad": "YON", "dilimler": [{"yon": "giden"}, {"yon": "gelen"}, {"yon": "kendi"}]})
        yon_capraz = ek("@yoncapraz", "%s ve %s işlemler hafta sonu, saat dilimi, kod değeri ve metin konusuyla birlikte de sayılır (ör. hafta sonu %s, gece %s). Bu ikili dilimlerde %s hesaplanır. Kod değeri ve metin konusunda bütün geçmiş için standart sapma, en yeni ve en eski işlemin kaç gün önce olduğu ve işlem yapılan ay sayısı da hesaplanır"
                        % (cift["etiket"][0], cift["etiket"][1].lower(), cift["etiket"][0].lower(), cift["etiket"][1].lower(), YON_CAPRAZ_METIN[kapsam(t)]),
                        olur=yon_var, neden="" if yon_var else "Önce «Yön» alınmalı")
        tutarlar = [o_["kolon"] for o_ in olculer if o_["islev"] == "toplam"]
        yer_metni = "; ".join("%s kolonunda %s boş sayılır" % (k, ", ".join(yer[k]["degerler"])) for k in anahtar_cift if yer[k]["degerler"])
        kt_var = ek("@karsi", "Karşı taraf, öteki tarafın %s kolonundan sayılır (kimlik gönderense %s, alıcıysa %s)%s. Kendi hesapları arası işlem karşı taraf sayılmaz. "
                    "Farklı karşı taraf sayısı, ilk kez o pencerede işlem yapılan (yeni) karşı taraf sayısı, en çok işlem yapılan karşı tarafla işlem sayısı, tekrar eden ve karşılıklı işlem yapılan karşı taraf sayısı, dağılımın yoğunlaşması ve dağınıklığı%s"
                    % ("numara" if anahtar_cift != (cift["gonderen"], cift["alici"]) else "taraf", anahtar_cift[1], anahtar_cift[0], (". " + yer_metni[0].upper() + yer_metni[1:]) if yer_metni else "",
                       (", karşı taraf başına en yüksek %s toplamı, toplamın yoğunlaşması ve dağınıklığı, yeni karşı taraflarla toplam" % ", ".join(tutarlar)) if tutarlar else ""), olur=tasinir, neden=gerek)
        if kt_var:
            olculer += [{"kolon": "", "islev": i} for i in KARSI_CIFT_ISLEVLERI] + [{"kolon": k, "islev": i} for k in tutarlar for i in KARSI_TUTAR_ISLEVLERI]
        if yon_var or kt_var:
            karsi = {"gonderen": cift["gonderen"], "alici": cift["alici"], "kimlik": cift["kimlik"], "kendi": [list(c) for c in numara_es],
                     "bos": [{"kolon": k, "tip": "sayı", "degerler": v["degerler"]} for k, v in yer.items() if v["degerler"]]}
            if anahtar_cift != (cift["gonderen"], cift["alici"]):
                karsi.update(gonderen_anahtar=anahtar_cift[0], alici_anahtar=anahtar_cift[1])
    # ANA KIRILIM: alinan kod kolonlarindan biri (tarafi belli kolon haric). Kullanici sectiyse o; secmediyse adindan /
    # aciklamasindan (bkz. ANA_OLAY, ANA_TUR). Yon yokken her kapsamda, yon varken ANA_YONLU kapsamlarinda kendiliginden alinir.
    ana_aday = [s_["kolon"] for s_ in suzgecler if s_["tur"] == "deger" and not s_.get("taraf")]

    def ana_sira(k):
        o_ = ozet.get(k) or {}
        ipucu = ("%s %s" % (k, (((t.get("aciklama") or {}).get(k) or {}).get("metin") or "") if isinstance((t.get("aciklama") or {}).get(k), dict) else k)).translate(donusum._TR).upper()
        tekil_ = int(o_.get("tekil") or 0)
        if (_sayi_kolonu(o_) and not _kod_kolonu(k, o_)) or tekil_ <= 2:       # (miktar anlatan sayi ya da bayrak: en sona)
            kademe = 3
        else:
            kademe = 2 - int(bool(ANA_OLAY.search(ipucu))) - int(bool(ANA_TUR.search(ipucu)))
        return (kademe, tekil_ > KIRILIM_DEGER_EN_COK, -tekil_, sira.index(k))
    # IC ICE KOLONLAR (tablonun tamaminda sayilmis «belirliyor» / «birebir» bulgusu, hemen her satirda): biri bilinince oteki belli.
    #   alt -> ust: alt kolon ust kolonu belirler (alt kirilim). Ic ice iki kolon birbiriyle IKILI sayilmaz (ayni dilimler cikar).
    ic_ice, alt_ust = set(), set()
    try:
        from fe_agent import kolon_iliski, tablo_yorum
        il_ = kolon_iliski.sec((t.get("ozet") or {}).get("iliski"), t.get("kolonlar") or [])
        il_ = tablo_yorum.tam_sayimi_isle(t, il_) if il_ else None
        for b in (il_ or {}).get("bulgular") or []:
            if b.get("tur") in ("belirler", "birebir") and len(b.get("kolonlar") or []) == 2:
                tam_ = kolon_iliski.tam_sayimi(b, il_)
                if tam_["durum"] == "sayildi" and tam_["bakilan"] and float(tam_["uyan"]) / float(tam_["bakilan"]) >= 0.99:
                    ic_ice.add(frozenset(b["kolonlar"]))
                    if b["tur"] == "belirler":
                        alt_ust.add(tuple(b["kolonlar"]))
    except Exception:           # pylint: disable=broad-except
        pass
    # KULLANICININ «KIRILIM» ROLU: ana kirilim o kolondur (birden coksa ALT kirilim: otekileri belirleyen; yoksa degeri cok olan)
    rol_aday = [k for k in rol_kirilim if k in ana_aday]
    rol_ana = sorted(rol_aday, key=lambda k: (-sum(1 for o_ in rol_aday if (k, o_) in alt_ust), int((ozet.get(k) or {}).get("tekil") or 0) > KIRILIM_DEGER_EN_COK,
                                -int((ozet.get(k) or {}).get("tekil") or 0), rol_kirilim.index(k)))
    ana_kolon = ""
    if ana_aday:
        secili_ana = str(_kayit(t).get("ana") or "")
        ana_kolon = secili_ana if secili_ana in ana_aday else rol_ana[0] if rol_ana else sorted(ana_aday, key=ana_sira)[0]
    ana_var, ana_yan = False, []
    ana_yalin = "@ana-yalin" in birak                                        # (sinir: ikili dilim kurulmaz)
    ana_kap = "temel" if (ana_yalin or "@ana-dar" in birak) else kapsam(t)       # (sinir: ikili dilimler Temel kapsamdaki gibi)
    ana_turler = () if ana_yalin else ANA_CAPRAZ_TURLERI[ana_kap]
    if ana_kolon:
        ana_yan = [k for k in sorted(ana_aday, key=ana_sira) if k != ana_kolon and frozenset((k, ana_kolon)) not in ic_ice][:ANA_CAPRAZ_KOLON[ana_kap]]
        ana_var = ek("@ana", "", varsayilan=(not yon_var) or ANA_YONLU[kapsam(t)] or ana_kolon in rol_kirilim)
        if ana_var and ana_kap != kapsam(t):
            satirlar_[-1]["neden"] = SINIR_YALIN if ana_yalin else SINIR_DAR
        satirlar_[-1].update(kolon=ana_kolon, secenekler=[{"kolon": k, "secili": k == ana_kolon} for k in ana_aday] if len(ana_aday) > 1 else [])
        if ana_var:
            next(s_ for s_ in suzgecler if s_["tur"] == "deger" and s_["kolon"] == ana_kolon)["ana"] = True
    # (olculerin NEREDE hesaplandigi: veride olmayan dilim yazilmaz)
    nerede = "Genelde" + ((", yön dilimlerinde ve %s değerlerinde" % ana_kolon) if yon_var and ana_var else " ve yön dilimlerinde" if yon_var else (" ve %s değerlerinde" % ana_kolon) if ana_var else "")
    # GUNUN SAATI: olay tarihi saat tasiyorsa o; tasimiyorsa ayni gunleri kapsayan, saat tasiyan baska bir tarih kolonu
    saat_kolon = ""
    if z_kolon:
        tkz = (ozet.get(z_kolon) or {}).get("takvim") or {}
        esit = lambda tk: all(tk.get(a) == tkz.get(a) for a in ("ilk", "son", "gun"))       # noqa: E731
        saat_kolon = ([z_kolon] if tkz.get("saatli") else []) + [k for k in z_aday if k != z_kolon and ((ozet.get(k) or {}).get("takvim") or {}).get("saatli")
                                                                  and esit((ozet.get(k) or {}).get("takvim") or {}) and k not in anahtar]
        saat_kolon = saat_kolon[0] if saat_kolon else ""
    if saat_kolon:
        if ek("@saat", "Gece (00 - 06), sabah (06 - 12), öğle (12 - 18), akşam (18 - 24) ve mesai saatlerinde (09 - 18) yapılan işlemler için ayrı değişkenler (%s kolonundan)" % saat_kolon):
            suzgecler.append({"tur": "saat", "kolon": saat_kolon, "ad": "SAAT", "dilimler": [{"ad": d} for d in SAAT_DILIMLERI]})
    if z_kolon and z_aday[z_kolon]["bicim"] in donusum.GUN_BICIMLERI:
        if ek("@haftasonu", "Hafta sonu (cumartesi, pazar) yapılan işlemler için ayrı değişkenler (%s kolonundan)" % z_kolon):
            suzgecler.append({"tur": "haftasonu"})
    gunlu_olay = bool(z_kolon) and z_aday[z_kolon]["bicim"] in donusum.GUN_BICIMLERI
    if gunlu_olay:
        # TAKVIM: tatil / bayram, ayin gunu, haftanin gunu (tarihleri kod bilir: fe_agent/takvim_tr.py)
        pencere_notu = "%s kolonundan; son %d gün ve daha uzun pencerelerde" % (z_kolon, TAKVIM_PENCERE_EN_AZ)
        metinler = {"@tatil": "Resmî tatilde, Ramazan ve Kurban Bayramı günlerinde ve bayramdan önceki %d günde yapılan işlemler için ayrı değişkenler (%s)" % (takvim_tr.BAYRAM_ONCESI_GUN, pencere_notu),
                    "@isdisi": "Bayram arifesinde, bayramdan sonraki %d günde, Ramazan ayında, köprü gününde ve iş günü olmayan günde (hafta sonu, resmî tatil, bayram) yapılan işlemler için ayrı değişkenler (%s)" % (takvim_tr.BAYRAM_SONRASI_GUN, pencere_notu),
                    "@aygunu": "Ay başında (1 - 5), ay ortasında (13 - 17), ay sonunda (26 ve sonrası) ve ayın son %d gününde yapılan işlemler için ayrı değişkenler (%s)" % (takvim_tr.AY_SON_GUN, pencere_notu),
                    "@okul": "Okulların yaz tatili (20 Haziran - 10 Eylül) ve yarıyıl tatili (20 Ocak - 7 Şubat) dönemlerinde yapılan işlemler için ayrı değişkenler. Dönemler yaklaşıktır: Okulların kapanış ve açılış günü yıl yıl değişir (%s)" % pencere_notu,
                    "@indirim": "Kasım ayında, kasımın son cuması haftasında, yılbaşı alışverişi (15 - 31 Aralık) ve okula dönüş (20 Ağustos - 20 Eylül) dönemlerinde, Sevgililer, Anneler ve Babalar Günü öncesinde yapılan işlemler için ayrı değişkenler (%s)" % pencere_notu,
                    "@yurtdisi": "Noel ve yılbaşı döneminde (24 Aralık - 1 Ocak) ve Paskalya tatilinde yapılan işlemler için ayrı değişkenler (%s)" % pencere_notu,
                    "@mevsim": "Kış, ilkbahar, yaz ve sonbahar aylarında yapılan işlemler için ayrı değişkenler (%s)" % pencere_notu,
                    "@haftagunu": "Haftanın her günü (pazartesi - pazar) yapılan işlemler için ayrı değişkenler (%s)" % pencere_notu}
        takvim, takvim_sayili = [], []
        for anahtar_, adlar in TAKVIM_EKLERI:
            # (haftanin gunu 7 dilimdir: Temel kapsamda kendiliginden alinmaz, kullanici alabilir)
            if ek(anahtar_, metinler[anahtar_], varsayilan=anahtar_ not in TAKVIM_TEMELDE_YOK or kapsam(t) != "temel"):
                if anahtar_ in TAKVIM_SAYILI:
                    takvim_sayili += list(adlar)
                else:
                    takvim += list(adlar)
        if takvim:
            suzgecler.append({"tur": "takvim", "ad": "TAKVIM", "pencere_en_az": TAKVIM_PENCERE_EN_AZ, "dilimler": [{"ad": a} for a in takvim]})
        if takvim_sayili:
            suzgecler.append({"tur": "takvim", "ad": "TAKVIM DONEMI", "pencere_en_az": TAKVIM_PENCERE_EN_AZ, "islevler": list(TAKVIM_SAYILI_ISLEVLER),
                              "dilimler": [{"ad": a} for a in takvim_sayili]})
        # GUNLUK YOGUNLUK: bir gunde en cok islem sayisi ve en yuksek gunluk toplam (kimlik x gun duzeyinde ikinci bir siralama
        # ister: Temel kapsamda kendiliginden alinmaz, kullanici alabilir)
        gunluk_tutar = [o_["kolon"] for o_ in olculer if o_["islev"] == "toplam"]
        yon_bilinir = bool(karsi) and bool(karsi.get("gonderen"))      # (ayni gun hem giden hem gelen: islemin yonu bilinmeli)
        if ek("@gunluk", "Bir günde yapılan en çok işlem sayısı%s, işlem yapılan günler arasındaki en uzun ve en kısa boşluk%s (%s kolonundaki güne göre)" % (
                (", en yüksek günlük %s toplamı" % ", ".join(gunluk_tutar)) if gunluk_tutar else "",
                ", aynı gün hem giden hem gelen işlem olan gün sayısı" if yon_bilinir else "", z_kolon), varsayilan=kapsam(t) != "temel"):
            olculer += [{"kolon": "", "islev": "gn_enb"}] + [{"kolon": k, "islev": "gn_top"} for k in gunluk_tutar] + [{"kolon": "", "islev": i} for i in ("gn_bos", "gn_kis")]
            if yon_bilinir:
                olculer.append({"kolon": "", "islev": "gn_cift"})
    else:               # «yeni karsi taraf» gun iceren olay tarihi ister
        olculer[:] = [o_ for o_ in olculer if o_["islev"] not in ("kt_yeni", "kt_yeni_top")]
    # TUTAR DAGILIMI: ortanca, yuzdelik, en cok tekrar eden deger (Temel kapsamda kendiliginden alinmaz, kullanici alabilir)
    dagilim_tutar = [o_["kolon"] for o_ in olculer if o_["islev"] == "toplam"]
    if dagilim_tutar:
        ham_tutar = dict((v_, k_) for k_, v_ in duzeltilen.items())       # duzeltilmis tutar -> ham tutar
        tekrar_tutar = list(dict.fromkeys(ham_tutar.get(k, k) for k in dagilim_tutar))
        ceyrek = ", alt ve üst çeyrek" if kapsam(t) == "tam" else ""
        if tekrar_tutar == dagilim_tutar:
            dagilim_metni = "%s için ortanca%s, %%90'lık değer, en çok tekrar eden değer ve tekrar sayısı" % (", ".join(dagilim_tutar), ceyrek)
        else:           # (tutar katsayiyla duzeltildiyse tekrar HAM tutardan sayilir: duzeltilmis tutarda ayni tutar ay ay farkli degere doner)
            dagilim_metni = "%s için ortanca%s ve %%90'lık değer. %s için en çok tekrar eden değer ve tekrar sayısı" % (", ".join(dagilim_tutar), ceyrek, ", ".join(tekrar_tutar))
        if ek("@dagilim", dagilim_metni + ". %s hesaplanır" % nerede, varsayilan=kapsam(t) != "temel"):
            olculer += [{"kolon": k, "islev": i} for k in dagilim_tutar for i in DAGILIM_ISLEVLERI[kapsam(t)]] + [{"kolon": k, "islev": i} for k in tekrar_tutar for i in TEKRAR_ISLEVLERI]
    # SON N ISLEM: gun sayisindan bagimsiz pencere (ayni gunun islemlerini siralamak icin saat tasiyan tarih gerekir)
    son_islem = False
    if gunlu_olay:
        si_olcu = (["toplam", "en büyük"] if dagilim_tutar else []) + ["en eski işlemin kaç gün önce olduğu"] + (["farklı karşı taraf sayısı"] if any(o_["islev"] == "kt_say" for o_ in olculer) else [])
        si_metin = (", ".join(si_olcu[:-1]) + " ve " + si_olcu[-1]) if len(si_olcu) > 1 else si_olcu[0]
        son_islem = ek("@sonislem", "Kimliğin son %s işlemi (gün sayısına bakılmaz): %s. %s hesaplanır%s" % (
            ", ".join(str(n) for n in SON_ISLEM_ADETLERI), si_metin[0].upper() + si_metin[1:], nerede, (" (sıra %s kolonunun saatine göre)" % saat_kolon) if saat_kolon else ""),
            olur=bool(saat_kolon), neden="" if saat_kolon else "Saat taşıyan tarih kolonu yok: Aynı günün işlemleri sıralanamaz", varsayilan=kapsam(t) != "temel")
    # ACIKLAMA METNI: yazilmis aciklama sayisi, farkli aciklama sayisi, en cok tekrar eden aciklamanin tekrari, rakam iceren aciklama sayisi
    # (Temel kapsamda kendiliginden alinmaz, kullanici alabilir)
    metin_kolonlari = metin_kolonlari[:METIN_KOLON_EN_COK]
    if metin_kolonlari:
        if ek("@metin", "%s için yazılmış açıklama sayısı (boş olan sayılmaz), farklı açıklama sayısı, en çok tekrar eden açıklamanın tekrar sayısı ve rakam içeren açıklama sayısı. %s hesaplanır"
              % (", ".join(metin_kolonlari), nerede), varsayilan=kapsam(t) != "temel"):
            olculer += [{"kolon": k, "islev": i} for k in metin_kolonlari for i in METIN_ISLEVLERI]
    # TUTAR DILIMI: dusuk / orta / yuksek (kolon ozetindeki ortanca ve %95'lik deger) ve yuvarlak tutar
    tutar_dilim = []
    for k in [o_["kolon"] for o_ in olculer if o_["islev"] == "toplam"]:
        o = ozet.get(k) or {}
        try:
            orta, ust = float(o.get("medyan")), float(o.get("p95"))
        except (TypeError, ValueError):
            continue
        if orta > 0 and ust > orta and len(tutar_dilim) < TUTAR_DILIM_EN_COK:
            kat = 10 ** max(1, int(math.floor(math.log10(orta))))
            tutar_dilim.append((k, _sayi_yaz(orta), _sayi_yaz(ust), str(kat)))
    if tutar_dilim:
        metin = "; ".join("%s kolonunda düşük (%s değerinden küçük), orta (%s - %s), yüksek (%s ve üzeri) ve yuvarlak (%s ve katları) değerli işlemler"
                          % (k, _tr_sayi(a), _tr_sayi(a), _tr_sayi(b), _tr_sayi(b), _tr_sayi(kat)) for k, a, b, kat in tutar_dilim)
        if ek("@tutar", "%s için ayrı değişkenler. Sınırlar kolon özetindeki ortanca ve %%95'lik değerdir" % metin):
            tek = len(tutar_dilim) == 1
            for n, (k, a, b, kat) in enumerate(tutar_dilim):
                son = "" if tek else str(n + 1)
                suzgecler.append({"tur": "aralik", "kolon": k, "ad": "%s dilimi" % k, "dilimler": [
                    {"kod": "DUSUK" + son, "ust": a}, {"kod": "ORTA" + son, "alt": a, "ust": b}, {"kod": "YUKSEK" + son, "alt": b}, {"kod": "YUVRLK" + son, "kat": kat}]})
    # IKI TARAFTA AYNI DEGER: gonderenle alicinin ayni ozelligi (or. banka kodu) esit olan islemler
    if ozellik_es:
        ciftler = ozellik_es[:AYNI_DEGER_EN_COK]
        if ek("@ayni", "Gönderenle alıcıda değeri aynı olan işlemler için ayrı değişkenler (%s)" % "; ".join("%s = %s" % c for c in ciftler)):
            suzgecler.append({"tur": "esit", "ad": "AYNI", "dilimler": [
                {"kod": "AYNI" + ("" if len(ciftler) == 1 else str(n + 1)), "kolon": c[0], "kolon2": c[1], "etiket": "%s ile %s değeri aynı olan" % c} for n, c in enumerate(ciftler)]})
    if ad_es:
        if ek("@soyad", "Gönderenle alıcının soyadı aynı olan işlemler için ayrı değişkenler (%s ve %s kolonlarının son sözcüğü; adlar değişkene yazılmaz)" % ad_es[0]):
            suzgecler.append({"tur": "soyad", "ad": "SOYAD", "dilimler": [{"kolon": ad_es[0][0], "kolon2": ad_es[0][1], "ayni": True}]})

    # DEGER DAGILIMI (varlik olculeri): cok farkli degerli kolonlarda birden cok kez gorulen ve yeni deger sayisi, yogunlasma,
    # deger basina en yuksek toplam (Temel kapsamda kendiliginden alinmaz, kullanici alabilir)
    asil_tutar = [o_["kolon"] for o_ in olculer if o_["islev"] == "toplam"]
    varlik_aday = varlik_aday[:VARLIK_KOLON_EN_COK]
    varlik_var = False
    if varlik_aday:
        vi = [i for i in VARLIK_ISLEVLERI[kapsam(t)] if (i != "vr_yeni" or gunlu_pencere) and (i not in ("vr_top", "vr_hhit") or asil_tutar)]
        vm = {"vr_tekrar": "birden çok kez görülen değer sayısı", "vr_yeni": "ilk kez o pencerede görülen (yeni) değer sayısı", "vr_hhi": "satırların değerlere dağılımının yoğunlaşması",
              "vr_ent": "dağınıklığı", "vr_top": "değer başına en yüksek %s toplamı" % (asil_tutar[0] if asil_tutar else ""), "vr_hhit": "toplamın değerlere dağılımının yoğunlaşması"}
        vparca = [vm[i] for i in vi]
        varlik_var = ek("@varlik", "%s için %s. %s hesaplanır" % (", ".join(k for k, _d in varlik_aday), (", ".join(vparca[:-1]) + " ve " + vparca[-1]) if len(vparca) > 1 else vparca[0], nerede),
                        varsayilan=kapsam(t) != "temel")
        if varlik_var:
            olculer += [{"kolon": k, "islev": i} for k, dilimli in varlik_aday for i in ((("vr_say",) if dilimli else ()) + tuple(vi))]
    # IKI DEGERDE DE GORULEN: ana kirilimin iki degerinde de gecen farkli deger sayisi (or. hem sepete atilan hem satin alinan urun)
    ortak_var = False
    if ana_var and varlik_aday:
        ana_s = next(s_ for s_ in suzgecler if s_.get("ana"))
        od = [d_["degerler"][0] for d_ in ana_s["dilimler"]][:ORTAK_DILIM[kapsam(t)]]
        ok_ = [k for k, _d in varlik_aday][:ORTAK_KOLON_EN_COK]
        if len(od) >= 2:
            ortak_var = ek("@ortak", "%s kolonunun %s değerlerinin her ikilisi için, ikisinde de görülen farklı %s değeri sayısı (ör. hem %s hem %s satırlarında geçen %s sayısı)"
                           % (ana_kolon, ", ".join(od), " ve ".join(ok_), od[0], od[1], ok_[0]), varsayilan=kapsam(t) != "temel")
            if ortak_var:
                olculer += [{"kolon": k, "islev": "vr_ortak"} for k in ok_]
    # SAYI OLARAK: az degerli sayi kolonunun toplami, ortalamasi, en buyugu (EN SONDA: tutar kolonlarina kurulan ekler, or.
    # karsi taraf basina toplam, tutar dilimi, bu kolonlara kurulmaz)
    sayi_alinan = []
    for k in sayi_aday[:SAYI_KOLON_EN_COK]:
        ipucu = ("%s %s" % (k, (((t.get("aciklama") or {}).get(k) or {}).get("metin") or "") if isinstance((t.get("aciklama") or {}).get(k), dict) else k)).translate(donusum._TR).upper()
        if ek("@sayi:" + k, "%s kolonunun toplamı, ortalaması ve en büyüğü. %s hesaplanır" % (k, nerede), varsayilan=bool(SAYI_AD.search(ipucu)), etiket="Sayı olarak: %s" % k):
            olculer += [{"kolon": k, "islev": i} for i in SAYI_ISLEVLERI]
            sayi_alinan.append(k)
    # ---- SONDA YAZILAN METINLER (yalniz veride olan olcu ve dilimler anilir) ----
    def satir(anahtar_):
        return next((s_ for s_ in satirlar_ if s_["ad"] == anahtar_), None)

    def say_(parcalar):
        return (", ".join(parcalar[:-1]) + " ve " + parcalar[-1]) if len(parcalar) > 1 else parcalar[0]
    turler_ = set(s_["tur"] for s_ in suzgecler)
    kod_var = any(s_["tur"] == "deger" for s_ in suzgecler)
    gore = ["genel"] + (["yöne"] if yon_var else []) + (["kod değerine"] if kod_var else []) + (["metin konusuna"] if "icerir" in turler_ else [])
    if satir("@onceki"):
        oi = [i for i in ONCEKI_ISLEVLER_KAPSAM[kapsam(t)] if any(o_["islev"] == i for o_ in olculer)]
        om = {"adet": "adet", "toplam": "toplam", "enb": "en büyük", "kt_say": "farklı karşı taraf sayısı", "gun": "işlem yapılan gün sayısı"}
        satir("@onceki")["metin"] = "Her gün penceresinin hemen öncesindeki aynı uzunluktaki dönem de sayılır (ör. son 7 gün için 8 - 14 gün önce). Bu dönemlerde %s hesaplanır: %s göre" % (
            say_([om[i] for i in oi]), say_(gore)[0].upper() + say_(gore)[1:]) if len(gore) > 1 else \
            "Her gün penceresinin hemen öncesindeki aynı uzunluktaki dönem de sayılır (ör. son 7 gün için 8 - 14 gün önce). Bu dönemlerde %s hesaplanır" % say_([om[i] for i in oi])
    if satir("@seri"):
        sg = ["genel"] + (["yöne"] if yon_var else []) + (["%s değerine" % ana_kolon] if ana_var else [])
        satir("@seri")["metin"] = "Son %d gün %d günlük %d dilime bölünür (1 - 30, 31 - 60, ... gün önce). Her dilimde %s hesaplanır%s" % (
            SERI_GUN * SERI_ADET, SERI_GUN, SERI_ADET, "adet ve toplam" if asil_tutar else "adet", (": %s göre" % (say_(sg)[0].upper() + say_(sg)[1:])) if len(sg) > 1 else "")
    if satir("@ana"):
        ad_ = {"haftasonu": "hafta sonu", "saat": "saat dilimi", "icerir": "metin konusu"}
        yan = [y_ for x in ana_turler if x in turler_ for y_ in (["%s değeri" % k for k in ana_yan] if x == "deger" else [ad_[x]])]
        ac_islev = [i for i in KAPSAM_AYAR[ana_kap]["yon_capraz"] if any(o_["islev"] == i for o_ in olculer)]
        im = {"adet": "adet", "toplam": "toplam", "ortalama": "ortalama", "enb": "en büyük", "son": "en yeni işlemin kaç gün önce olduğu"}
        satir("@ana")["metin"] = "%s kolonunun her değerinde bütün ölçüler hesaplanır%s" % (
            ana_kolon, (". Her değer %s ile birlikte de sayılır: Bu ikili dilimlerde %s hesaplanır" % (say_(yan), say_([im[i] for i in ac_islev]))) if yan and ac_islev else "")
        if ana_kolon in rol_kirilim:
            satir("@ana")["metin"] = "Kırılım olarak seçtiğiniz " + satir("@ana")["metin"]
        ic_ = [k for k in ana_aday if k != ana_kolon and frozenset((k, ana_kolon)) in ic_ice]
        if ic_:
            satir("@ana")["metin"] += ". %s ile iç içe olduğu için onunla birlikte sayılmaz: %s kendi değerlerinde ayrıca hesaplanır" % (say_(ic_), say_(ic_))

    kisa = re.sub(r"[^A-Za-z0-9_]", "_", ks.gorunen_ad(tablo).split(".")[-1].translate(donusum._TR)).upper().strip("_") or "TABLO"
    kisa = kisa if kisa[0].isalpha() else "T" + kisa
    ham = {"tip": "ozetle", "ad": kisa[:donusum.AD_EN_UZUN - 5] + "_OZET", "kaynak": tablo, "anahtar": anahtar, "olculer": olculer, "birlikte": "1", "gerekce": GEREKCE}
    if suzgecler:
        ham["suzgecler"] = suzgecler
    if z_kolon:
        ham["zaman"] = {"kolon": z_kolon, "referans_kolon": ref_kolon, "gun": z_aday[z_kolon]["gun"], "ay": z_aday[z_kolon]["ay"], "gecmis": True}
        if gun_dahil:       # (dil modelinin yazamadigi alan: hesapla() bunu baz_oneri.isle'ye PARAMETRE olarak verir)
            ham["zaman"]["gun_dahil"] = True
    if karsi:
        ham["karsi"] = karsi
    dilimde = KAPSAM_AYAR[kapsam(t)]["dilim"]
    if suzgecler:       # (Tam kapsamda da YALNIZ_GENEL olculer oteki dilimlerle carpilmaz)
        ham["genel"] = [i for i in dict.fromkeys(o_["islev"] for o_ in olculer) if (i not in dilimde if dilimde is not None else i in YALNIZ_GENEL)]
        if not ham["genel"]:
            del ham["genel"]
    if yon_var:         # yon dilimlerinde her olcu; giden / gelen x (hafta sonu, saat, kod degeri, metin konusu) ikili dilimleri
        ham["yon_tam"] = True
        if yon_capraz:
            ham["yon_capraz"] = {"turler": list(YON_CAPRAZ_TURLERI), "islevler": list(KAPSAM_AYAR[kapsam(t)]["yon_capraz"]),
                                 "uzun": {"turler": list(YON_CAPRAZ_UZUN["turler"]), "islevler": list(YON_CAPRAZ_UZUN["islevler"])}}
    if ana_var:         # ana kirilim x (hafta sonu, saat, kod degeri, metin konusu) ikili dilimleri; iki degerde de gorulenler
        ham["ana_capraz"] = {"turler": list(ana_turler), "islevler": list(KAPSAM_AYAR[ana_kap]["yon_capraz"]),
                             "kolonlar": ana_yan + [s_["kolon"] for s_ in suzgecler if s_["tur"] == "icerir"]}
        if ana_kap == kapsam(t):
            ham["ana_capraz"]["uzun"] = {"turler": list(YON_CAPRAZ_UZUN["turler"]), "islevler": list(YON_CAPRAZ_UZUN["islevler"])}
        if ortak_var:
            ham["ortak"] = ORTAK_DILIM[kapsam(t)]
    if varlik_var and asil_tutar:
        ham["varlik_tutar"] = asil_tutar[0]
    if sayi_alinan and suzgecler:       # («sayi olarak» alinan kolonun olculeri dilimlerle carpilmaz)
        ham["genel_kolon"] = sayi_alinan
    if onceki:          # her gun penceresinin hemen oncesindeki ayni uzunlukta donem (baz_oneri.bant_araliklari "es")
        ham["bantlar"] = "es"
        ham["aralik"] = {"islevler": list(ONCEKI_ISLEVLER_KAPSAM[kapsam(t)]), "turler": list(ONCEKI_TURLER)}
    if son_islem:       # son 5, 10, 20 islem (degisken_uretim «son_islem»)
        ham["son_islem"] = dict({"adetler": list(SON_ISLEM_ADETLERI), "islevler": list(SON_ISLEM_ISLEVLERI)}, **({"saat_kolon": saat_kolon} if saat_kolon != z_kolon else {}))
    if seri:            # son 360 gun, 30'ar gunluk 12 dilim (baz_oneri.seri_araliklari)
        ham["seri"] = {"gun": SERI_GUN, "adet": SERI_ADET, "islevler": list(SERI_ISLEVLER), "turler": list(SERI_TURLER)}
    return satirlar_, ham


def hesapla(durum, tablo):
    """Adayi kurar, AYNI motorla dogrular (baz_oneri.isle) ve tabloyla saklar. Doner: saklanan sonuc."""
    klasor = ks._klasor(durum)
    veri = ks._oku(klasor)
    t = ks._tablo(veri, tablo)
    if ks.ozetli_sade(t):
        raise AdimHatasi("Bu tablo zaten kimlik başına özetlenmiş; özetlemeyi üretildiği tabloda yapın.")
    tek = sade_ozet.tek_veri(veri, tablo)
    for birak in SINIR_BIRAK:           # (sinir asiliyorsa kullanicinin secmedigi son ekler sirayla birakilir)
        satirlar_, ham = kur(klasor, veri, tablo, birak)
        if birak and not any(s_.get("neden") in (SINIR_NEDEN, SINIR_DAR, SINIR_YALIN) for s_ in satirlar_):
            continue                    # (bu birlesim adayi degistirmedi: ekler zaten alinmamis ya da kullanici secmis)
        kayit = baz_oneri.isle(klasor, tek, {"adimlar": [ham]}, [], GEREKCE, gun_dahil=bool((ham.get("zaman") or {}).get("gun_dahil")))["adimlar"][0]
        if kayit.get("gecerli") or not donusum.sinir_asildi(kayit.get("hata")):
            break
    kayit["gerekce"] = GEREKCE
    if kayit.get("gecerli") and int(kayit.get("degisken") or 0) > COK_DEGISKEN:        # (ayri alan: "uyari" hedef sizintisi icindir)
        kayit["agir"] = ("%s değişken üretilecek: Tablo çok geniş olur ve özetleme uzun sürer. Büyük tabloda önce Temel ya da Geniş kapsamla deneyin."
                         % _tr_sayi(int(kayit["degisken"])))
    if kayit.get("gecerli"):
        try:
            kayit["denetim"] = sade_ozet.denetim(t, sade_ozet.adim(veri, tablo, kayit["govde"]))
        except AdimHatasi as e:
            kayit.update(gecerli=False, hata=str(e)[:400])
    sonuc = {"imza": imza(t), "satirlar": satirlar_, "adim": kayit, "zaman": time.time()}

    def islev(v):
        t2 = (v.get("tablo") or {}).get(tablo)
        if t2 is not None:
            t2.setdefault("ozet_aday", {})["sonuc"] = sonuc
    ks._guncelle(klasor, islev)
    return sonuc


def sec(durum, tablo, kolon, al):
    """Kullanicinin secimi: kolon adaya alinsin / alinmasin (hemen kaydedilir, aday yeniden kurulur). Tarih kolonunda
    «alinsin» o kolonu OLAY TARIHI yapar (tek kolon); «alinmasin» olay tarihini kaldirir."""
    klasor = ks._klasor(durum)
    veri = ks._oku(klasor)
    satirlar_, _ham = kur(klasor, veri, tablo)
    kolon = str(kolon or "")
    if kolon.startswith("@ana:"):          # ANA KIRILIM kolonunu degistir (secenek cipi): kolon kaydedilir, ek alinir
        hedef = kolon[len("@ana:"):]
        ana_satir = [s for s in satirlar_ if s["ad"] == "@ana"]
        if not ana_satir or hedef not in [x["kolon"] for x in ana_satir[0].get("secenekler") or []]:
            raise AdimHatasi("«%s» ana kırılım olabilecek bir kolon değil." % hedef[:60])

        def ana_islev(v):
            k = ks._tablo(v, tablo).setdefault("ozet_aday", {})
            k["ana"] = hedef
            k.setdefault("secim", {})["@ana"] = True
        ks._guncelle(klasor, ana_islev)
        return hesapla(durum, tablo)
    satir = [s for s in satirlar_ if s["ad"] == kolon and s["degisir"]]
    if not satir:
        raise AdimHatasi("«%s» kolonu adayda alınıp çıkarılabilen bir kolon değil." % kolon[:60])

    def islev(v):
        k = ks._tablo(v, tablo).setdefault("ozet_aday", {})
        if satir[0]["tur"] == "zaman" and satir[0]["sinif"] == "degisen":
            if al:
                k["zaman"] = kolon
            elif satir[0]["durum"] == "alindi":         # (secili olay tarihi cikarildi: olay tarihi kalmaz)
                k["zaman"] = ""
        else:
            k.setdefault("secim", {})[kolon] = bool(al)
    ks._guncelle(klasor, islev)
    return hesapla(durum, tablo)


def kapsam_sec(durum, tablo, kod):
    """Adayin kapsamini degistirir (hemen kaydedilir, aday yeniden kurulur)."""
    kod = str(kod or "")
    if kod not in KAPSAM_AYAR:
        raise AdimHatasi("Kapsam şunlardan biri olmalı: %s." % ", ".join(a for _k, a in KAPSAMLAR))
    klasor = ks._klasor(durum)
    ks._guncelle(klasor, lambda v: ks._tablo(v, tablo).setdefault("ozet_aday", {}).__setitem__("kapsam", kod))
    return hesapla(durum, tablo)


def sifirla(durum, tablo):
    """Kullanicinin secimlerini siler: aday kodun varsayilanlarina doner."""
    klasor = ks._klasor(durum)

    def islev(v):
        k = ks._tablo(v, tablo).get("ozet_aday")
        if isinstance(k, dict):
            k.pop("secim", None)
            k.pop("zaman", None)
            k.pop("kapsam", None)
            k.pop("ana", None)
    ks._guncelle(klasor, islev)
    return hesapla(durum, tablo)


def uygula(durum, tablo):
    """Guncel ve gecerli adayi tablonun yururlukteki ozetlemesi yapar."""
    klasor = ks._klasor(durum)

    def islev(veri):
        t = ks._tablo(veri, tablo)
        s = _kayit(t).get("sonuc")
        if not isinstance(s, dict) or s.get("imza") != imza(t):
            raise AdimHatasi("Aday güncel değil (ayarlar değişti); sayfa adayı yeniden kurunca uygulayın.")
        a = s.get("adim") or {}
        if not a.get("gecerli"):
            raise AdimHatasi("Aday bu haliyle alınamıyor: %s" % (a.get("hata") or "doğrulanamadı"))
        sade_ozet.adim(veri, tablo, a["govde"])
        t["sade_ozet"] = {"adim": json.loads(json.dumps(a["govde"])), "metin": a.get("metin") or "", "degisken": int(a.get("degisken") or 0),
                          "gerekce": GEREKCE, "zaman": time.time(), "kaynak": "kod"}
    ks._guncelle(klasor, islev)


def guncel(t):
    """Saklanan aday SIMDIKI ayarlarla mi kuruldu (saklanan sonuc | None)."""
    s = _kayit(t).get("sonuc")
    return s if isinstance(s, dict) and s.get("imza") == imza(t) else None


def bilgi_metni(t):
    """Dil modeline giden KODUN ADAYI satiri (guncel ve gecerli aday yoksa bos)."""
    s = guncel(t)
    a = (s or {}).get("adim") or {}
    if not a.get("gecerli"):
        return ""
    return "KODUN ADAYI (kimlik içi profilden kurallarla kuruldu; bunu esas alıp daraltabilir, gruplayabilir, ekleyebilirsin): %s" % (a.get("metin") or "")


def alan(t):
    """Sayfaya giden: {"profil": profil var mi, "gerek": aday yok ya da ayarlar degisti (sayfa yeniden kurdurur), "imza",
    "secim_var": kullanici varsayilani degistirdi mi, "satirlar", "adim": {"gecerli", "metin", "degisken", "hata", "uyari",
    "denetim", "uygulandi"} | None}."""
    if not _profil(t) or not ks.roller(t)["kimlik"]["kolonlar"]:
        return {"profil": bool(_profil(t)), "gerek": False, "imza": "", "secim_var": False, "satirlar": [], "adim": None, "kapsam": kapsam(t), "kapsamlar": [],
                "dayanak": [], "ozet_izin": False}
    eksik = dayanak(t)
    oz_ = t.get("ozet") if isinstance(t.get("ozet"), dict) else {}
    izinli = k_izin = bool(_kayit(t).get("ozet_izin") is not None and _kayit(t).get("ozet_izin") == oz_.get("zaman"))
    if eksik:               # (aday KURULMAZ; ekran dayanagi ve ne yapilacagini gosterir)
        return {"profil": True, "gerek": False, "imza": "", "secim_var": False, "satirlar": [], "adim": None, "kapsam": kapsam(t), "kapsamlar": [],
                "dayanak": eksik, "ozet_izin": izinli}
    k, simdi = _kayit(t), imza(t)
    s = k.get("sonuc") if isinstance(k.get("sonuc"), dict) else None
    a = (s or {}).get("adim")
    y = sade_ozet.kayitli(t)
    return {"profil": True, "dayanak": [], "ozet_izin": k_izin, "gerek": not s or s.get("imza") != simdi, "imza": simdi, "secim_var": bool(k.get("secim")) or "zaman" in k or "ana" in k or kapsam(t) != KAPSAM_VARSAYILAN,
            "kapsam": kapsam(t), "kapsamlar": [{"kod": kd, "ad": ad_, "aciklama": KAPSAM_ACIKLAMA[kd]} for kd, ad_ in KAPSAMLAR],
            "satirlar": list((s or {}).get("satirlar") or []),
            "adim": {"gecerli": bool(a.get("gecerli")), "metin": a.get("metin") or "", "degisken": int(a.get("degisken") or 0), "hata": a.get("hata") or "",
                     "uyari": a.get("uyari") or "", "agir": a.get("agir") or "", "denetim": a.get("denetim") or None,
                     "uygulandi": bool(y) and bool(a.get("gecerli")) and a.get("govde") == y["adim"]} if isinstance(a, dict) else None}
