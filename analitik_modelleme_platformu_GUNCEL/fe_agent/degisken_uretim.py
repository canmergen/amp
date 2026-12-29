# -*- coding: utf-8 -*-
"""fe_agent/degisken_uretim.py - OZETLEME ADIMININ GENIS TARIFI: bir olay tablosundan (islem, hareket) anahtar basina
COK SAYIDA degisken.

NEDEN
  Ozetleme adimi (adim_donusum.py) olcu x tek kolonun degerleri x «son N gun / ay» carpimini uretir. Bir islem
  tablosundan baz tabloya girecek degiskenler bundan fazlasini ister: birden cok SUZGEC BOYUTUNUN carpimi (yon x
  kategori x saat dilimi), bas - bitis GUN ARALIKLARI (4 - 6 gun once) ve tarihe dayali olculer (islem yapilan gun
  sayisi, en yeni / en eski islem). Bu dosya o tarifi dogrular, degiskenleri sayar ve adlandirir, SQL'ini ve pandas
  karsiligini uretir. Dil modeli KULLANILMAZ; sayilari kod hesaplar.

NE URETMEZ
  Oran, fark, pay, gunluk ortalama gibi TUREV degiskenler burada uretilmez: baz tablo yalniz HAM toplamalari tasir
  (adet, toplam, ortalama, en kucuk / buyuk, farkli deger, gun sayisi, en yeni / en eski islem). Turevleri model akisi
  baz tablodan kendisi uretir.

TARIF (adimin "tarif" alani; yoksa adim eski haliyle calisir, adlari degismez)
  on_ek     : degisken adlarinin basi (tablo kodu; or. "ISL"). Bos birakilirsa adimin adindan turetilir.
  boyutlar  : SUZGEC BOYUTLARI. Her boyutun dilimleri vardir; degiskenler her boyuttan «hepsi» ya da bir dilim secilerek
              carpilir (2 boyut, 2 ve 3 dilim: (1 + 2) x (1 + 3) = 12 birlesim). Dilim turleri:
                esit      : iki kolon AYNI   (or. MBB = GONDEREN_TARAF_ID -> giden islem)
                deger     : kolon su degerlerden biri (or. PROJE_KODU icinde GDH)
                icerir    : metin kolonu su sozcuklerden birini iceriyor (buyuk / kucuk ve Turkce harf ayirmadan)
                saat      : zaman damgasinin saati su aralikta (or. 0 - 6: 00:00 - 05:59)
                haftasonu : olay tarihi cumartesi ya da pazar
              «deger» boyutu "taraf": "alici" | "gonderen" tasiyabilir: kolon islemin O TARAFINI anlatir (or. alicinin firma
              turu). Yon caprazi varken bu boyut tek basina dilim acmaz; yalniz karsi taraf o iken yonle birlesir (alicinin
              ozelligi GIDEN islemle, gonderenin ozelligi GELEN islemle).
  capraz    : bir degiskende en cok kac boyut BIRLIKTE suzulur (1: her boyut tek basina; verilmezse hepsi).
  genel     : YALNIZ GENEL hesaplanan olcu islevleri (dilimlerle carpilmaz: degisken sayisini tutmak icin).
  yon_tam   : True ise YON boyutunun dilimlerinde (giden, gelen, kendi) «genel» kisitlamasi uygulanmaz: her olcu yon
              bazinda da hesaplanir (islem verisinde her sey once yone gore ayrilir).
  yon_capraz: {"turler": [boyut turleri], "islevler": [olcu islevleri]}. capraz 1 iken, GIDEN ve GELEN dilimleri bu
              turlerdeki boyutlarin dilimleriyle IKILI olarak da suzulur (or. giden + hafta sonu, gelen + gece, giden +
              <kategori degeri>); ikili dilimlerde yalniz "islevler" hesaplanir. "uzun": {"turler", "islevler"} verilirse
              bu turlerdeki boyutlarla kurulan ikili dilimlerde bu olculer de hesaplanir, ama YALNIZ EN UZUN pencerede (or.
              giden + <kategori degeri> icin standart sapma, ilk / son islemin kac gun once oldugu, islem yapilan ay sayisi).
  ana (boyutta) : «deger» boyutu "ana": True tasiyabilir (tek boyut): ANA KIRILIM. Yon rolunun herhangi bir kolona acilmis
              halidir (yonu olmayan veride olay turu; yonu olan veride islem kodu gibi). Dilimlerinde «genel» kisitlamasi
              uygulanmaz (her olcu her degerde hesaplanir); son N islem penceresi dilimleriyle de uretilir; gun araligi ve
              seri tur listelerinde "ana" diye ayrica sayilabilir.
  ana_capraz: yon_capraz ile AYNI yapi: capraz 1 iken ana kirilimin her dilimi bu turlerdeki boyutlarin dilimleriyle IKILI
              olarak da suzulur (or. sepete atma + <kategori degeri>, sepete atma + hafta sonu). Yon ve tarafi belli boyut
              haric (yon x ana kirilim ikilisi yon caprazindan gelir). Ikililer gun araligi pencerelerinde uretilmez.
              "kolonlar": [...] verilirse kolonu olan boyutlardan (kod degeri, metin konusu) yalniz bu kolonlarinki ikililenir.
  genel_kolon : bu kolonlarin olculeri dilimlerle carpilmaz: genelde, yon ve ana kirilim dilimlerinde hesaplanir (or. «sayi
              olarak» alinan az degerli sayi kolonunun toplami).
  ortak     : ana kirilimin ilk kac dilimi CIFTLENIR (en cok ORTAK_DILIM_EN_COK): vr_ortak olcusu her ciftte «iki dilimde de
              gorulen farkli <kolon> degeri sayisi»ni verir (or. hem sepete atilan hem satin alinan urun sayisi).
  varlik_tutar : varlik olculerinde (vr_top, vr_hhit) deger basina TOPLAMI alinan kolon; yazilmadiysa toplami alinan ilk olcu kolonu.
  araliklar : GUN ARALIGI pencereleri: [bas, bit] = referanstan bas ile bit gun once (ikisi de DAHIL). «Son 3 gun» 1 - 3
              gunleridir; ondan onceki uc gun [4, 6] diye yazilir (cakismaz). [0, 0] referans gunudur.
  aralik    : {"islevler": [...], "turler": [...]}. Verilirse gun araligi pencerelerinde YALNIZ bu olculer hesaplanir ve
              yalniz dilimsiz ya da bu turlerdeki boyutlarin dilimleriyle (or. onceki donemde adet ve toplam: genel, yone
              ve kategoriye gore). Verilmezse gun araliklari oteki pencereler gibi her olcu ve her dilimle uretilir.

OLCULER (adim_donusum.ISLEVLER'e eklenenler; gun iceren olay tarihi ister)
  gun           : islem yapilan FARKLI GUN sayisi.
  son / ilk     : penceredeki en YENI / en ESKI islemin referanstan kac gun once oldugu.

ADLAR
  ON_EK _ dilim kodlari (boyut sirasinda) _ pencere _ olcu. Oracle'da olusturulabilsin diye EN COK 30 KARAKTER, harfle
  baslar, yalniz buyuk harf / rakam / alt cizgi; ayni ad iki kez uretilmez. Ad sigmiyorsa tarif REDDEDILMEZ: en uzun
  parca (dilim kodu, olcu kolonunun kodu, on ek) adim adim kisaltilir (once sesli harfler duser: KRIPTO -> KRPT; sonra
  sondan kirpilir). Kisaltma tarifin TAMAMINDA aynidir (bir kod her adda ayni yazilir) ve kayda islenir
  ("kisaltilan": hangi kod neye dondu); form kisaltilmis kodlari gosterir.
  Pencere kodu: «son N gun» -> NG, «son N ay» -> NA, aralik -> G<bas>_<bit>. Araligin ozel hali ONCEKI DONEM (son N gunun
  hemen oncesindeki N gun: [N + 1, 2N]) -> ONG (or. 8 - 14 gun once: O7G).

SQL ve PANDAS AYNI SONUCU VERIR (testte sqlite ve yerel Spark ile karsilastirilir). Yardimci kolonlar ic sorguda BIR KEZ
hesaplanir: AMP_GUN_FARK (referans - olay, gun), AMP_GUN_NO (olay gununun sira numarasi), AMP_SAAT (olay saati),
AMP_D_<kod> («metin iceriyor» diliminin bayragi: satir basina bir kez aranir, her degiskende yeniden aranmaz).

DENETIM (Python testi): denetim_kosullari / denetim_pandas her dilimde ve her pencerede KAC SATIR oldugunu sayar; hic
satiri olmayan dilimin degiskenleri hep 0 olur (ekranda uyari).
"""
import collections
import re

from fe_agent import adim_donusum as D
from fe_agent import takvim_tr
from fe_agent.akis_durum import AdimHatasi

ARALIK_GUN_EN_COK = D.PENCERE_GUN_EN_COK
ETIKET_EN_UZUN = 60
GECMIS_SINIR = 10000000                 # «butun gecmis» penceresinin ust siniri (gun ya da ay; pratikte sinirsiz)
KOD_EN_UZUN = 8
GUN_NO_KOLONU = "AMP_GUN_NO"
AY_NO_KOLONU = "AMP_AY_NO"
SAAT_KOLONU = "AMP_SAAT"
BAYRAK_ON_EKI = "AMP_D_"
TR_BUYUK = ("ÇĞİÖŞÜ", "CGIOSU")            # UPPER'dan SONRA kalan Turkce buyuk harfler -> sade karsiliklari
NOKTALAMA = ".,;:!?()/-_*+"                # metinde BOSLUGA cevrilen isaretler (sozcuk sinirlari belli olsun)
_TR_BUYUK = str.maketrans(TR_BUYUK[0] + NOKTALAMA, TR_BUYUK[1] + " " * len(NOKTALAMA))
# ARANAN METINDE (konu dilimleri) bosluk sayilan karakterler: sekme, satir sonu ve oteki bosluklar. Sozcuk sayimi (metin_tema)
# ile AYNI liste: «ev<satir sonu>kirasi» yazisinda KIRASI sayimda da degiskende de ayri sozcuktur.
BOSLUKLAR = "\t\n\x0b\x0c\r\x1c\x1d\x1e\x1f\x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
_TR_ARANAN = str.maketrans(TR_BUYUK[0] + NOKTALAMA + BOSLUKLAR, TR_BUYUK[1] + " " * (len(NOKTALAMA) + len(BOSLUKLAR)))
_COK_BOSLUK = re.compile(r" +")
_SESLI = "AEIOU"
DILIM_TURLERI = {"esit": "İki kolon aynı", "deger": "Kolonun değeri", "icerir": "Metin içeriyor", "saat": "Saat aralığı",
                 "haftasonu": "Hafta sonu", "soyad": "Soyad aynı / farklı", "aralik": "Sayı aralığı", "kiyas": "İki kolonu karşılaştır",
                 "yon": "İşlemin yönü", "takvim": "Takvim günü"}
# TAKVIM dilimleri (olay tarihinin GUNUNDEN; gun iceren olay tarihi gerekir): ad -> (kod, metin)
#   resmi_tatil / dini_bayram / bayram_oncesi : fe_agent/takvim_tr.py listelerinden (gun sira numarasiyla)
#   ay_basi / ay_ortasi / ay_sonu             : ayin gununden (1 - 5, 13 - 17, 26 ve sonrasi)
#   pzt .. paz                                : haftanin gunu (gun sira numarasinin 7'ye bolumunden kalan: 0 pazartesi)
#   arife / bayram_sonrasi / ramazan_ayi / kopru / ay_son3 / efsane_cuma / ozel_gun / paskalya : takvim_tr listelerinden
#   is_disi                                   : hafta sonu YA DA resmi tatil / dini bayram gunu
#   okul_yaz / yariyil / kasim / yil_alis / okul_don / noel / kis / ilkbahar / yaz / sonbahar : AY-GUN araligi (her yil ayni:
#                                               ay * 100 + gun; takvim_tr.AY_GUN_ARALIKLARI). Okul tatili donemleri YAKLASIKTIR.
TAKVIM_DILIMLERI = collections.OrderedDict([
    ("resmi_tatil", ("RTATIL", "resmî tatil gününde (ulusal bayramlar, yılbaşı) yapılan")),
    ("dini_bayram", ("BAYRAM", "Ramazan ya da Kurban Bayramı günlerinde yapılan")),
    ("bayram_oncesi", ("BAYONC", "dinî bayramdan önceki %d günde yapılan" % takvim_tr.BAYRAM_ONCESI_GUN)),
    ("ay_basi", ("AYBAS", "ayın ilk 5 gününde yapılan")),
    ("ay_ortasi", ("AYORT", "ayın 13 - 17. günlerinde yapılan")),
    ("ay_sonu", ("AYSON", "ayın 26. günü ve sonrasında yapılan")),
    ("pzt", ("PZT", "pazartesi günü yapılan")), ("sal", ("SALI", "salı günü yapılan")), ("car", ("CARS", "çarşamba günü yapılan")),
    ("per", ("PERS", "perşembe günü yapılan")), ("cum", ("CUMA", "cuma günü yapılan")), ("cmt", ("CMT", "cumartesi günü yapılan")),
    ("paz", ("PAZAR", "pazar günü yapılan")),
    ("arife", ("ARIFE", "dinî bayram arifesinde yapılan")),
    ("bayram_sonrasi", ("BAYSON", "dinî bayramdan sonraki %d günde yapılan" % takvim_tr.BAYRAM_SONRASI_GUN)),
    ("ramazan_ayi", ("RAMZN", "Ramazan ayında (Ramazan Bayramı'ndan önceki %d gün) yapılan" % takvim_tr.RAMAZAN_AYI_GUN)),
    ("kopru", ("KOPRU", "tatille hafta sonu arasında kalan iş gününde (köprü günü) yapılan")),
    ("is_disi", ("ISDISI", "iş günü olmayan günde (hafta sonu, resmî tatil, dinî bayram) yapılan")),
    ("ay_son3", ("AYSON3", "ayın son %d gününde yapılan" % takvim_tr.AY_SON_GUN)),
    ("okul_yaz", ("OKLYAZ", "okulların yaz tatili döneminde (20 Haziran - 10 Eylül, yaklaşık) yapılan")),
    ("yariyil", ("YARIYL", "okulların yarıyıl tatili döneminde (20 Ocak - 7 Şubat, yaklaşık) yapılan")),
    ("kasim", ("KASIM", "kasım indirimleri döneminde (kasım ayı) yapılan")),
    ("efsane_cuma", ("EFCUMA", "kasımın son cuması haftasında (pazartesiden sonraki pazartesiye) yapılan")),
    ("yil_alis", ("YILALS", "yılbaşı alışverişi döneminde (15 - 31 Aralık) yapılan")),
    ("okul_don", ("OKLDON", "okula dönüş döneminde (20 Ağustos - 20 Eylül) yapılan")),
    ("ozel_gun", ("OZLGUN", "Sevgililer, Anneler ve Babalar Günü'nde ve önceki 6 günde yapılan")),
    ("noel", ("NOEL", "Noel ve yılbaşı döneminde (24 Aralık - 1 Ocak) yapılan")),
    ("paskalya", ("PASKAL", "Paskalya tatilinde (cumadan pazartesiye 4 gün) yapılan")),
    ("kis", ("KIS", "kış aylarında (aralık - şubat) yapılan")), ("ilkbahar", ("ILKBHR", "ilkbahar aylarında (mart - mayıs) yapılan")),
    ("yaz", ("YAZ", "yaz aylarında (haziran - ağustos) yapılan")), ("sonbahar", ("SONBHR", "sonbahar aylarında (eylül - kasım) yapılan"))])
TAKVIM_LISTELI = tuple(takvim_tr.LISTELER)
TAKVIM_AY_GUN = takvim_tr.AY_GUN_ARALIKLARI
IN_PARCA = 900                  # IN listesi bu kadar sayiyla bolunur (bazi veritabanlarinda liste siniri 1.000)
TAKVIM_AY_GUNU = {"ay_basi": (1, 5), "ay_ortasi": (13, 17), "ay_sonu": (26, 31)}
TAKVIM_HAFTA = ("pzt", "sal", "car", "per", "cum", "cmt", "paz")
# YON dilimi (tarifin "karsi" alanindaki gonderen / alici / kimlik kolonlarindan): yon -> (AMP_YON degeri, kod, metin)
YONLER = {"giden": (1, "GIDEN", "kimliğin gönderen olduğu"), "gelen": (2, "GELEN", "kimliğin alıcı olduğu"),
          "kendi": (3, "KENDI", "gönderenle alıcının aynı kişi olduğu")}
KENDI_EN_COK = 6            # «ayni kisi» sayilan kolon cifti sayisi
KIYASLAR = {">": "büyük", ">=": "büyük ya da eşit", "<": "küçük", "<=": "küçük ya da eşit"}
KIYAS_KODU = {">": "BY", ">=": "BE", "<": "KC", "<=": "KE"}
# SOYAD karsilastirmasinda «soyad» sayilmayan SON SOZCUKLER (kurum adlari): bu satirlar ne «ayni» ne «farkli» sayilir
KURUM_SONEKLERI = ("AS", "STI", "LTD", "SIRKETI", "SAN", "TIC", "BANKASI", "BANK", "VAKFI", "DERNEGI", "KOOPERATIFI", "MUDURLUGU",
                   "BASKANLIGI", "BELEDIYESI", "UNIVERSITESI", "HOLDING", "SIGORTA")
# yeni olculer: islev -> (ad kodu, aciklama)
HAFTA_PENCERE_EN_AZ = 14        # «islem yapilan hafta sayisi» en az bu kadar gunluk pencerede uretilir
YENI_ISLEVLER = {"gun": ("GUN", "işlem yapılan farklı gün sayısı"), "ay": ("AY", "işlem yapılan farklı ay sayısı"),
                 "hafta": ("HFT", "işlem yapılan farklı hafta sayısı (Pazartesi - Pazar)"),
                 "son": ("SON", "en yeni işlemin kaç gün önce olduğu"), "ilk": ("ILK", "en eski işlemin kaç gün önce olduğu"),
                 "std": ("STD", "standart sapması"), "sonuncu": ("SNDG", "en yeni işlemdeki değeri")}
# YUZDELIK olculer: <kolon> degerlerinin siralamadaki konumu (ARA DEGER dogrusal bulunur: 4 degerin ortancasi ortadaki ikisinin
# ortalamasidir). Deger yoksa BOS. Toplamlardan sonradan turetilemez (her degerin kendisi gerekir).
YUZDELIKLER = collections.OrderedDict([("medyan", 0.5), ("y25", 0.25), ("y75", 0.75), ("y90", 0.9)])
YENI_ISLEVLER.update({"medyan": ("MDN", "ortancası (medyan)"), "y25": ("Y25", "%25'lik değeri (alt çeyrek)"),
                      "y75": ("Y75", "%75'lik değeri (üst çeyrek)"), "y90": ("Y90", "%90'lık değeri")})
# TEKRAR olculeri (IKI ASAMALI: once kimlik x <kolon> degeri, sonra kimlik). Baz tablodan sonradan turetilemez.
#   tk_enb   : <kolon>da EN COK tekrar eden degerin kac kez gectigi (deger yoksa 0; her deger bir kez gectiyse 1)
#   tk_deger : o degerin kendisi (ayni sayida tekrar eden birden cok deger varsa en buyugu; deger yoksa BOS)
TK_ISLEVLER = {"tk_enb": ("TKRS", "en çok tekrar eden değerinin tekrar sayısı"),
               "tk_deger": ("TKDG", "en çok tekrar eden değeri (eşitlikte en büyüğü)")}
YENI_ISLEVLER.update(TK_ISLEVLER)
# METIN olculeri (<kolon>: serbest metin / aciklama kolonu). Metnin SADE hali kullanilir (buyuk harf, Turkce harfler sade,
# noktalama bosluk, sozcuk arasi tek bosluk: «Kira», «KİRA.» ve « kira » AYNI aciklamadir). Bos ve yalniz bosluk olan
# aciklama sayilmaz. Metnin KENDISI baz tabloya yazilmaz (kisisel veri tasiyabilir): yalniz sayilar yazilir.
#   mt_dolu   : yazilmis aciklama sayisi («dolu» olcusunden farki: bos metin ve yalniz bosluk / noktalama olan sayilmaz)
#   mt_tekil  : farkli aciklama sayisi
#   mt_tekrar : en cok tekrar eden aciklamanin kac kez gectigi (aciklama yoksa 0; her aciklama bir kez gectiyse 1)
#   mt_rakam  : icinde rakam gecen aciklama sayisi
MT_ISLEVLER = {"mt_dolu": ("MTDL", "yazılmış açıklama sayısı (boş ve yalnız boşluk olan sayılmaz)"),
               "mt_tekil": ("MTFS", "farklı açıklama sayısı (büyük / küçük harf ve noktalama ayırmadan)"),
               "mt_tekrar": ("MTTK", "en çok tekrar eden açıklamanın tekrar sayısı"),
               "mt_rakam": ("MTRK", "içinde rakam geçen açıklama sayısı")}
YENI_ISLEVLER.update(MT_ISLEVLER)
MT_ARA = {"mt_tekil": "TM", "mt_tekrar": "TM"}      # kimlik x aciklama duzeyi: o aciklamanin kac kez gectigi
MT_KOLONU, MT_RAKAM_KOLONU = "AMP_MT_", "AMP_MR_"   # ic sorguda: aciklamanin sade hali (Spark'ta ozeti), «rakam var» bayragi
#   std     : <kolon> degerlerinin ORNEKLEM standart sapmasi (tek degerde bos)
#   sonuncu : penceredeki EN YENI islemin <kolon> degeri (ayni anda birden cok islem varsa en buyugu)
KOLONLU_YENI = ("std", "sonuncu", "gn_top", "medyan", "y25", "y75", "y90", "tk_enb", "tk_deger", "kt_yeni_top", "mt_dolu", "mt_tekil", "mt_tekrar", "mt_rakam",
                "vr_say", "vr_tekrar", "vr_hhi", "vr_ent", "vr_yeni", "vr_top", "vr_hhit", "vr_ortak")
# KARSI TARAF olculeri (IKI ASAMALI toplama: once kimlik x karsi taraf, sonra kimlik). Karsi taraf: tarifin "karsi" alani.
#   kt_say    : islem yapilan farkli karsi taraf sayisi
#   kt_enb    : EN COK islem yapilan karsi tarafla yapilan islem sayisi
#   kt_tekrar : birden cok kez islem yapilan karsi taraf sayisi
#   kt_karsi  : hem para gonderilen hem para alinan (KARSILIKLI) karsi taraf sayisi (gonderen / alici kolonlari gerekir)
#   kt_top    : karsi taraf basina <kolon> toplaminin en buyugu (en yuksek tutarli karsi tarafla toplam)
#   kt_hhi    : islemlerin karsi taraflara dagiliminin YOGUNLASMASI (paylarin kareleri toplami; 1 = hepsi tek karsi tarafla,
#               0'a yakin = cok karsi tarafa esit dagilmis). Karsi tarafi belli islem yoksa bos.
#   kt_ent    : ayni dagilimin DAGINIKLIGI (entropi; 0 = hepsi tek karsi tarafla). Karsi tarafi belli islem yoksa bos.
#   kt_hhit   : <kolon> toplaminin karsi taraflara dagiliminin yogunlasmasi (toplam 0 ya da eksi ise bos)
#   kt_entt   : <kolon> toplaminin karsi taraflara dagiliminin DAGINIKLIGI (entropi; 0 = hepsi tek karsi tarafla; toplam 0
#               ya da eksi ise bos; toplami arti olmayan karsi taraf paya girmez)
#   Bu ucu baz tablodan SONRADAN turetilemez (karsi taraf basina ayrinti gerekir); o yuzden burada uretilir.
# Karsi tarafi BILINMEYEN (bos ya da YER TUTUCU degerli) ve kimligin KENDISI olan satirlar karsi taraf sayilmaz.
# KARSI TARAFIN DEGERI gonderen / alici kolonundan baska bir cift kolondan alinabilir ("gonderen_anahtar", "alici_anahtar":
# or. taraf numarasi yalniz musterilerde doluysa hesap ya da kimlik numarasi). "kendi": [[x, y], ...] kolon ciftlerinden biri
# esitse (ya da kimlik hem gonderen hem alici ise) islem kisinin KENDI hesaplari arasindadir: karsi taraf sayilmaz, yonu 3'tur.
# "bos": [{"kolon", "tip", "degerler"}] o kolonda BOS sayilan yer tutucu degerler (or. -999).
KT_ISLEVLER = {"kt_say": ("KTS", "işlem yapılan farklı karşı taraf sayısı"), "kt_enb": ("KTEB", "en çok işlem yapılan karşı tarafla yapılan işlem sayısı"),
               "kt_tekrar": ("KTTK", "birden çok kez işlem yapılan karşı taraf sayısı"),
               "kt_karsi": ("KTKR", "hem para gönderilen hem para alınan (karşılıklı) karşı taraf sayısı"),
               "kt_top": ("KTTP", "karşı taraf başına toplamının en büyüğü"),
               "kt_hhi": ("KTHH", "işlemlerin karşı taraflara dağılımının yoğunlaşması (1 = hepsi tek karşı tarafla)"),
               "kt_ent": ("KTEN", "işlemlerin karşı taraflara dağılımının dağınıklığı (0 = hepsi tek karşı tarafla)"),
               "kt_hhit": ("KTHT", "toplamının karşı taraflara dağılımının yoğunlaşması (1 = hepsi tek karşı tarafla)"),
               "kt_entt": ("KTET", "toplamının karşı taraflara dağılımının dağınıklığı (0 = hepsi tek karşı tarafla)"),
               "kt_yeni": ("KTYN", "ilk kez bu pencerede işlem yapılan (yeni) karşı taraf sayısı"),
               "kt_yeni_top": ("KTYT", "ilk kez bu pencerede işlem yapılan (yeni) karşı taraflarla toplamı")}
#   kt_yeni   : kimligin o karsi tarafla (referanstan onceki) ILK islemi pencerenin icinde olan karsi taraf sayisi. Yalniz
#               «son N gun» pencerelerinde uretilir (butun gecmiste her karsi taraf yenidir: kt_say ile ayni olurdu).
#   kt_yeni_top : o YENI karsi taraflarla penceredeki islemlerin <kolon> toplami (giden diliminde: yeni kisilere gonderilen
#               tutar). Islem yoksa 0. Ayni pencerelerde uretilir.
KT_YENI = ("kt_yeni", "kt_yeni_top")
KT_ARA = {"kt_enb": "A", "kt_tekrar": "A", "kt_hhi": "A", "kt_ent": "A", "kt_top": "P", "kt_hhit": "P", "kt_entt": "P", "kt_karsi": "K", "kt_yeni": "Y", "kt_yeni_top": "Y"}
KT_TOPLAMLI = ("kt_top", "kt_hhit", "kt_entt")      # kimlik x karsi taraf duzeyinde <kolon> TOPLAMI isteyenler
KT_ORAN = ("kt_hhi", "kt_ent", "kt_hhit", "kt_entt")     # iki toplamdan hesaplananlar
KT_YONLU = ("kt_karsi", "gn_cift")                  # gonderen / alici (yon) bilinmeden hesaplanamayanlar (yon diliminde uretilmez)
YENI_ISLEVLER.update(KT_ISLEVLER)
# GUNLUK YOGUNLUK olculeri (IKI ASAMALI: once kimlik x gun, sonra kimlik). Baz tablodan sonradan turetilemez (gun basina
# ayrinti gerekir). Gun iceren olay tarihi ister; saat pencerelerinde uretilmez (bir gun pencerenin yarisinda kalabilir).
#   gn_enb : kosulu saglayan islemlerin BIR GUNDE en cok kac tane oldugu (islem yoksa 0)
#   gn_top : <kolon> BIR GUNLUK toplaminin en buyugu (islem yoksa 0)
#   gn_bos : islem yapilan ARDISIK IKI GUN arasindaki en uzun bosluk (gun). Penceredeki her islem gununun, kosulu saglayan
#            bir onceki islem gunune uzakligina bakilir (onceki gun pencerenin disinda olabilir); tek islem gunu varsa BOS.
#   gn_kis : ayni uzakliklarin EN KISASI (ardisik iki islem gunu arasindaki en kisa bosluk; art arda gunlerde 1).
#   gn_cift: AYNI GUN hem para gonderilen hem para alinan gun sayisi (kendi hesaplari arasi islem sayilmaz; yon bilinmeli).
GN_ISLEVLER = {"gn_enb": ("GNEB", "bir günde yapılan en çok işlem sayısı"), "gn_top": ("GNTP", "bir günlük toplamının en büyüğü"),
               "gn_bos": ("GNBS", "işlem yapılan günler arasındaki en uzun boşluk (gün)"),
               "gn_kis": ("GNKS", "işlem yapılan günler arasındaki en kısa boşluk (gün)"),
               "gn_cift": ("GNCF", "aynı gün hem para gönderilen hem para alınan gün sayısı")}
GN_ARA = {"gn_enb": "GA", "gn_top": "GP", "gn_bos": "GB", "gn_kis": "GB", "gn_cift": "GC"}
GN_BOS_OLUR = ("gn_bos", "gn_kis")       # (islem yoksa 0 degil BOS kalan gunluk olculer)
TK_ARA = {"tk_enb": "TA", "tk_deger": "TA"}
# VARLIK olculeri (IKI ASAMALI: once kimlik x <kolon> degeri, sonra kimlik). <kolon>: bir VARLIGI gosteren, cok degerli kolon
# (urun, marka, uye isyeri, oturum, karsi banka ...). Karsi taraf olculerinin HERHANGI bir kolona acilmis halidir; baz tablodan
# sonradan turetilemez (deger basina ayrinti gerekir). Bos deger sayilmaz.
#   vr_say    : farkli deger sayisi («tekil» olcusuyle ayni sayi; ayri islev: yalniz genelde hesaplanabilsin diye)
#   vr_tekrar : kosulu saglayan satirlarda BIRDEN COK kez gorulen farkli deger sayisi
#   vr_hhi    : satirlarin degerlere dagiliminin YOGUNLASMASI (paylarin kareleri toplami; 1 = hepsi tek degerde). Deger yoksa bos.
#   vr_ent    : ayni dagilimin DAGINIKLIGI (entropi; 0 = hepsi tek degerde). Deger yoksa bos.
#   vr_yeni   : kimligin o degeri (referanstan onceki) ILK gorusu pencerenin icinde olan deger sayisi. Yalniz «son N gun»
#               pencerelerinde uretilir (butun gecmiste her deger yenidir: farkli deger sayisiyla ayni olurdu).
#   vr_top    : deger basina <tutar> toplaminin en buyugu (or. en cok harcanan urunde harcanan tutar). Satir yoksa 0.
#   vr_hhit   : <tutar> toplaminin degerlere dagiliminin yogunlasmasi (toplam 0 ya da eksi ise bos).
#   <tutar>   : tarifin "varlik_tutar" kolonu; yazilmadiysa TOPLAMI alinan ilk olcu kolonu.
# «En cok tekrar eden degerin tekrar sayisi» ayni duzeydedir ve zaten vardir (tk_enb); farkli deger sayisi «tekil» olcusudur.
#   vr_ortak  : ANA KIRILIMIN iki degerinde de (hem A hem B) gorulen farkli <kolon> degeri sayisi (or. hem sepete atilan hem
#               satin alinan urun sayisi). Yalniz ana kirilimi olan tarifte, tarifin "ortak" alanindaki dilim ciftleri icin
#               uretilir; dilimsiz ya da tek dilimle uretilmez. «A olup B olmayan» = A'daki farkli deger sayisi - ortak.
VR_ISLEVLER = collections.OrderedDict([
    ("vr_say", ("VRS", "farklı değer sayısı")),
    ("vr_tekrar", ("VRTK", "birden çok kez görülen farklı değer sayısı")),
    ("vr_hhi", ("VRHH", "satırların değerlere dağılımının yoğunlaşması (1 = hepsi tek değerde)")),
    ("vr_ent", ("VREN", "satırların değerlere dağılımının dağınıklığı (0 = hepsi tek değerde)")),
    ("vr_yeni", ("VRYN", "ilk kez bu pencerede görülen (yeni) farklı değer sayısı")),
    ("vr_top", ("VRTP", "değer başına toplamın en büyüğü")),
    ("vr_hhit", ("VRHT", "toplamın değerlere dağılımının yoğunlaşması (1 = hepsi tek değerde)")),
    ("vr_ortak", ("ORT", "iki dilimde de görülen farklı değer sayısı"))])
VR_ARA = {"vr_say": "TA", "vr_tekrar": "TA", "vr_hhi": "TA", "vr_ent": "TA", "vr_yeni": "VY", "vr_top": "VP", "vr_hhit": "VP", "vr_ortak": "VO"}
VR_TUTARLI = ("vr_top", "vr_hhit")              # deger basina <tutar> TOPLAMI isteyenler
VR_ORAN = ("vr_hhi", "vr_ent", "vr_hhit")       # iki toplamdan hesaplananlar
ORTAK_DILIM_EN_COK = 6                          # «hem A hem B»: ana kirilimin en cok bu kadar dilimi ciftlenir (6 dilim = 15 cift)
# SON N ISLEM PENCERESI (tarif "son_islem"): gun sayisiyla degil ISLEM SAYISIYLA pencere. Kimligin, suzgeci saglayan ve
# referanstan onceki islemleri en yeniden eskiye siralanir (yardimci SIRA kolonu, ic sorguda); pencere ilk N siradir.
# AYNI ANDA yapilmis islemler ayni sirayi alir: N. islemle ayni andaki islemler de pencereye girer (veri onlari siralayamaz).
# Yalniz dilimsiz ya da YON dilimiyle (son N giden islem) ve yalniz SON_ISLEM_ISLEVLER icinden secilen olculerle uretilir.
# SIRALAMA: once gun farki, gun icinde SAAT. Saat, olay tarihi saat tasiyorsa (Tarih bicimi) ondan, tasimiyorsa tarifin
# "saat_kolon" kolonundan okunur; ikisi de yoksa ayni gunun islemleri ayni sirayi alir.
SON_ISLEM_ISLEVLER = ("toplam", "ortalama", "enb", "enk", "std", "ilk", "gun", "kt_say", "medyan", "y25", "y75", "y90")
SON_ISLEM_EN_COK, SON_ISLEM_ADET = 1000, 6          # en buyuk N ve en cok kac ayri N
SIRA_ON_EKI = "AMP_SR"
ARA2_ON_EKI = "AMP_TB_"         # kimlik duzeyinde: en cok tekrar eden degerin tekrar sayisi («en cok tekrar eden deger» bununla secilir)
YENI_ISLEVLER.update(GN_ISLEVLER)
YENI_ISLEVLER.update(VR_ISLEVLER)
KARSI_KOLONU = "AMP_KARSI"
YON_KOLONU = "AMP_YON"
KT_ON_EKI = {"A": "AMP_KA_", "P": "AMP_KP_", "K": "AMP_KK_",     # kimlik x karsi taraf duzeyindeki ara degerler (adet, toplam, karsilikli)
             "Y": "AMP_KY_",                                        # ayni duzeyde: o karsi tarafla en eski islemin gun farki («yeni»)
             "S": "AMP_SV_",
             "GA": "AMP_GA_", "GP": "AMP_GP_", "GB": "AMP_GB_", "GC": "AMP_GC_",
             "TA": "AMP_TA_", "TM": "AMP_TM_",
             "VP": "AMP_VP_", "VY": "AMP_VY_", "VO": "AMP_VO_", "VN": "AMP_VN_"}                      # kimlik x gun duzeyinde: o gunun islem sayisi, toplami                                        # kimlik duzeyinde: kosulu saglayan en yeni islemin farki («sonuncu»)
ISLEV_KODU = dict((k, v[0]) for k, v in D.ISLEVLER.items())
ISLEV_KODU.update((k, v[0]) for k, v in YENI_ISLEVLER.items())
KOLONSUZ = ("adet", "gun", "hafta", "ay", "son", "ilk", "kt_say", "kt_enb", "kt_tekrar", "kt_karsi", "kt_hhi", "kt_ent", "kt_yeni", "gn_enb", "gn_bos", "gn_kis", "gn_cift")     # olcu kolonu istemeyen islevler
GUN_ISTEYEN = ("gun", "hafta", "son", "ilk", "sonuncu", "kt_yeni", "kt_yeni_top", "gn_enb", "gn_top", "gn_bos", "gn_kis", "gn_cift", "vr_yeni")     # olay tarihi GUN icermeli
TARIH_ISTEYEN = GUN_ISTEYEN + ("ay",)              # olay tarihi kolonu gerekir («ay» YYYYAA donemle de olur)


def alan_bilgisi():
    """Ekrandaki formun bildigi sabitler (hepsi buradan; arayuz kendi listesini tutmaz)."""
    return {"islevler": dict((k, ISLEV_ADI(k)) for k in YENI_ISLEVLER), "kolonsuz": list(KOLONSUZ), "dilim_turleri": DILIM_TURLERI,
            "takvim_dilimleri": [[k, v[1]] for k, v in TAKVIM_DILIMLERI.items()], "yonler": [[k, v[2]] for k, v in YONLER.items()],
            "ad_en_uzun": D.AD_EN_UZUN, "karsi_islevler": list(KT_ISLEVLER) + [i for i in KT_YONLU if i not in KT_ISLEVLER], "karsi_yonlu": list(KT_YONLU)}


def tarifli(adim):
    return isinstance((adim or {}).get("tarif"), dict)


# ===========================================================================
# DOGRULAMA (eksik / hatali kod, on ek, sozcuk REDDEDILMEZ: duzeltilir)
# ===========================================================================
def _sade(ham, en_uzun=KOD_EN_UZUN):
    """Kod: Turkce harf sadelesir, buyuk harf, yalniz harf / rakam; en_uzun'a kirpilir ("" olabilir)."""
    return re.sub(r"[^A-Z0-9]", "", str(ham or "").translate(D._TR).upper())[:en_uzun]


def _tekil_kod(kod, dolu, en_uzun=KOD_EN_UZUN):
    """Kod doluysa sonuna sayi eklenir (GDN, GDN2, GDN3 ...)."""
    aday, n = kod, 2
    while aday in dolu:
        son = str(n)
        aday, n = kod[:en_uzun - len(son)] + son, n + 1
    return aday


def _etiket(ham):
    return re.sub(r"\s+", " ", str(ham or "")).strip()[:ETIKET_EN_UZUN]


def _aralik(ham):
    try:
        bas, bit = int(ham[0]), int(ham[1])
    except (TypeError, ValueError, IndexError):
        raise AdimHatasi("Gün aralığı iki sayı olmalı (başlangıç ve bitiş; ör. 4 ve 6).")
    if bas > bit:
        bas, bit = bit, bas
    if not 0 <= bas <= bit <= ARALIK_GUN_EN_COK:
        raise AdimHatasi("Gün aralığı 0 ile %d gün arasında olmalı (%d - %d)." % (ARALIK_GUN_EN_COK, bas, bit))
    return [bas, bit]


def _sozcukler(ham):
    parcalar = ham if isinstance(ham, (list, tuple)) else str(ham or "").split(",")
    cikti = []
    for p in parcalar:
        # aranan sozcuk veriyle AYNI bicime getirilir (buyuk harf, Turkce harf sade); harf, rakam, bosluk, nokta, tire disi duser
        s = re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", str(p).upper().translate(_TR_BUYUK).translate(D._TR).upper())).strip()[:40]
        if s and s not in cikti:
            cikti.append(s)
    return cikti


def _kod_oner(tur, boyut, dilim):
    """Kodu yazilmamis dilimin kodu: iceriginden."""
    if tur == "esit":
        return _sade(dilim.get("etiket")) or _sade(dilim["kolon2"])
    if tur == "deger":
        return _sade(dilim["degerler"][0]) or _sade(dilim.get("etiket"))
    if tur == "icerir":
        return _sade(dilim["sozcukler"][0]) or _sade(dilim.get("etiket"))
    if tur == "saat":
        return "S%02d%02d" % (dilim["bas"], dilim["bit"])
    if tur == "soyad":
        return "AYSOY" if dilim["ayni"] else "FRSOY"
    if tur == "aralik" and dilim.get("kat") is not None:
        return _sade("YUV%s" % _sade(dilim["kat"], 5))
    if tur == "aralik":
        return _sade(dilim.get("etiket")) or _sade("%s%s" % ("A" + _sade(dilim["alt"], 4) if dilim["alt"] is not None else "", "U" + _sade(dilim["ust"], 4) if dilim["ust"] is not None else ""))
    if tur == "kiyas":
        return _sade(dilim.get("etiket")) or KIYAS_KODU[dilim["islem"]] + _sade(dilim["kolon2"], KOD_EN_UZUN - 2)
    if tur == "yon":
        return YONLER[dilim["yon"]][1]
    if tur == "takvim":
        return TAKVIM_DILIMLERI[dilim["ad"]][0]
    return "HS"


def dogrula(ham, kolonlar, adim, ad=""):
    """Tarifi dogrular ve sade halini doner. adim: ozetleme adiminin dogrulanmis diger alanlari (anahtar, olculer,
    zaman); ad: adimin adi (on ek yazilmadiysa ondan turetilir). Hata: AdimHatasi (kullaniciya soylenir)."""
    ham = ham if isinstance(ham, dict) else {}
    on_ek = re.sub(r"^[0-9]+", "", _sade(ham.get("on_ek"), 12))[:6]
    if len(on_ek) < 2:              # yazilmadiysa adimin adindan; o da yoksa "OZ"
        on_ek = re.sub(r"^[0-9]+", "", _sade(ad, 30))[:3]
    if len(on_ek) < 2:
        on_ek = "OZ"
    z = adim.get("zaman")
    gunlu = bool(z) and D._gunlu(z)
    boyutlar, kodlar = [], set()
    for b in ham.get("boyutlar") or []:
        if not isinstance(b, dict):
            continue
        tur = str(b.get("tur") or "")
        if tur not in DILIM_TURLERI:
            raise AdimHatasi("Süzgeç boyutunun türü geçersiz.")
        boyut = {"tur": tur, "ad": _etiket(b.get("ad")) or DILIM_TURLERI[tur], "dilimler": []}
        if str(b.get("zorunlu")).strip().lower() in ("true", "1", "evet"):
            boyut["zorunlu"] = True         # bu boyut HER degiskende suzulur (dilimsiz birlesim uretilmez)
        if str(b.get("pencere_en_az") or "").strip().isdigit() and int(b["pencere_en_az"]) > 0:
            boyut["pencere_en_az"] = int(b["pencere_en_az"])    # bu boyutun dilimleri yalniz en az bu kadar GUNLUK pencerelerde uretilir
        if isinstance(b.get("islevler"), (list, tuple)) and b["islevler"]:
            # bu boyutun dilimlerinde YALNIZ bu olculer hesaplanir (or. takvim donemlerinde adet, toplam, farkli karsi taraf)
            boyut["islevler"] = [i for i in dict.fromkeys(str(x) for x in b["islevler"])][:40]
        if tur in ("deger", "icerir", "saat", "aralik"):
            boyut["kolon"] = D._kolon_iste(b.get("kolon"), kolonlar, "Süzgeç kolonu")
        if tur == "deger" and str(b.get("taraf") or "") in TARAF_YONU:
            boyut["taraf"] = str(b["taraf"])        # kolon islemin O TARAFINI anlatir (or. alicinin firma turu); bkz. _birlesimler
        if tur == "deger":
            boyut["tip"] = "sayı" if b.get("tip") == "sayı" else "metin"
        if tur == "deger" and str(b.get("ana")).strip().lower() in ("true", "1", "evet") and not boyut.get("zorunlu") and not boyut.get("taraf") \
                and not any(x.get("ana") for x in boyutlar):
            boyut["ana"] = True             # ANA KIRILIM (tek boyut): dilimlerinde her olcu; oteki boyutlarla ikili dilimler (bkz. modul aciklamasi)
        if tur == "takvim" and (not z or z["bicim"] not in D.GUN_BICIMLERI):
            raise AdimHatasi("Takvim süzgeci (tatil, bayram, ayın günü, haftanın günü) için gün içeren bir olay tarihi kolonu seçilmeli.")
        if tur == "haftasonu":
            if not z or z["bicim"] not in D.GUN_BICIMLERI:
                raise AdimHatasi("Hafta sonu süzgeci için gün içeren bir olay tarihi kolonu seçilmeli.")
            if any(x["tur"] == "haftasonu" for x in boyutlar):
                continue                # ikinci hafta sonu boyutu ayni seyi uretir
            dilimler = [{"kod": b.get("kod") or "HS", "etiket": "hafta sonu yapılan"}]
        else:
            dilimler = b.get("dilimler") or []
        for d in dilimler:
            if not isinstance(d, dict) or d.get("diger"):       # («diger» dilimi asagida yeniden kurulur)
                continue
            dilim = {"kod": "", "etiket": _etiket(d.get("etiket"))}
            if tur == "aralik" and str(d.get("kat") if d.get("kat") is not None else "").strip() != "":
                # YUVARLAK DEGER: sifirdan buyuk ve <kat> sayisinin tam kati (or. 1000 ve katlari)
                kat = D._deger_dogrula(d.get("kat"), "sayı")
                if not float(kat) > 0:
                    raise AdimHatasi("Yuvarlak değer diliminde kat sıfırdan büyük olmalı (%s)." % kat)
                dilim.update(alt=None, ust=None, kat=kat)
                dilim["etiket"] = dilim["etiket"] or "%s değeri %s ve katı (yuvarlak) olan" % (boyut["kolon"], kat)
            elif tur == "aralik":
                # SAYI ARALIGI: alt <= deger < ust (biri bos birakilabilir: ucu acik)
                alt, ust = [None if str(d.get(x) if d.get(x) is not None else "").strip() == "" else D._deger_dogrula(d.get(x), "sayı") for x in ("alt", "ust")]
                if alt is None and ust is None:
                    raise AdimHatasi("«%s» boyutunun bir diliminde alt ya da üst sınır yazılmamış." % boyut["kolon"])
                if alt is not None and ust is not None and not float(alt) < float(ust):
                    raise AdimHatasi("Sayı aralığında alt sınır üst sınırdan küçük olmalı (%s - %s)." % (alt, ust))
                dilim["alt"], dilim["ust"] = alt, ust
            elif tur == "kiyas":
                dilim["kolon"] = D._kolon_iste(d.get("kolon"), kolonlar, "Karşılaştırılan kolon")
                dilim["kolon2"] = D._kolon_iste(d.get("kolon2"), kolonlar, "Karşılaştırılan kolon")
                if dilim["kolon"] == dilim["kolon2"]:
                    raise AdimHatasi("Bir dilim «%s» kolonunu kendisiyle karşılaştırıyor." % dilim["kolon"])
                dilim["islem"] = str(d.get("islem") or "")
                if dilim["islem"] not in KIYASLAR:
                    raise AdimHatasi("Karşılaştırma işlemi geçersiz (>, >=, <, <= olmalı).")
            elif tur in ("esit", "soyad"):
                dilim["kolon"] = D._kolon_iste(d.get("kolon"), kolonlar, "Karşılaştırılan kolon")
                dilim["kolon2"] = D._kolon_iste(d.get("kolon2"), kolonlar, "Karşılaştırılan kolon")
                if dilim["kolon"] == dilim["kolon2"]:
                    raise AdimHatasi("Bir dilim «%s» kolonunu kendisiyle karşılaştırıyor." % dilim["kolon"])
                if tur == "soyad":
                    dilim["ayni"] = str(d.get("ayni")).strip().lower() not in ("false", "0", "hayir", "hayır", "farkli", "farklı", "none", "")
            elif tur == "deger":
                hamd = d.get("degerler")
                parcalar = hamd if isinstance(hamd, (list, tuple)) else [p.strip() for p in str(hamd or "").split(",")]
                degerler = []
                for p in parcalar:
                    if str(p).strip() != "":
                        v = D._deger_dogrula(p, boyut["tip"])
                        if v not in degerler:
                            degerler.append(v)
                if not degerler:
                    raise AdimHatasi("«%s» boyutunun bir diliminde değer yazılmamış." % boyut["kolon"])
                dilim["degerler"] = degerler
            elif tur == "icerir":
                dilim["sozcukler"] = _sozcukler(d.get("sozcukler"))
                if not dilim["sozcukler"]:
                    raise AdimHatasi("«%s» boyutunun bir diliminde aranacak sözcük yazılmamış." % boyut["kolon"])
                # HARIC SOZCUKLER: konunun kokuyle baslayip konuya AIT OLMAYAN tam sozcukler (KIRA konusunda KIRALIK). Arama
                # yapilmadan once metinden cikarilir. Tek sozcuk olur, kokun kendisi olamaz. Yoksa anahtar hic yazilmaz.
                haric = [w for w in _sozcukler(d.get("haric")) if " " not in w and w not in dilim["sozcukler"]][:HARIC_EN_COK]
                if haric:
                    dilim["haric"] = haric
            elif tur == "saat":
                try:
                    bas, bit = int(d.get("bas")), int(d.get("bit"))
                except (TypeError, ValueError):
                    raise AdimHatasi("Saat aralığı iki tam sayı olmalı (ör. 0 ve 6).")
                if not 0 <= bas < bit <= 24:
                    raise AdimHatasi("Saat aralığı 0 ile 24 arasında olmalı ve başlangıç bitişten küçük olmalı (%d - %d)." % (bas, bit))
                dilim["bas"], dilim["bit"] = bas, bit
            elif tur == "takvim":
                dilim["ad"] = str(d.get("ad") or "").strip().lower()
                if dilim["ad"] not in TAKVIM_DILIMLERI:
                    raise AdimHatasi("Takvim dilimi şunlardan biri olmalı: %s." % ", ".join(TAKVIM_DILIMLERI))
                if any(x["ad"] == dilim["ad"] for x in boyut["dilimler"]):
                    continue
                dilim["etiket"] = TAKVIM_DILIMLERI[dilim["ad"]][1]
            elif tur == "yon":
                dilim["yon"] = str(d.get("yon") or "")
                if dilim["yon"] not in YONLER:
                    raise AdimHatasi("Yön süzgecinin dilimi «giden», «gelen» ya da «kendi» olmalı.")
                if any(x["yon"] == dilim["yon"] for x in boyut["dilimler"]):
                    continue
            # KOD: yazilmadiysa icerikten; ayni kod ikinci kez gelirse sonuna sayi (reddedilmez)
            dilim["kod"] = _tekil_kod(_sade(d.get("kod")) or _kod_oner(tur, boyut, dilim) or "D%d" % (len(kodlar) + 1), kodlar)
            kodlar.add(dilim["kod"])
            boyut["dilimler"].append(dilim)
        if not boyut["dilimler"]:
            raise AdimHatasi("«%s» boyutu için en az bir dilim tanımlayın." % boyut["ad"])
        # DIGER: metni DOLU olup tanimli konularin HICBIRINE girmeyen satirlar (anlami cikarilamayan, sinifsiz aciklamalar)
        if tur == "icerir" and (b.get("diger") or any(isinstance(d, dict) and d.get("diger") for d in dilimler)):
            kod = _tekil_kod("DIGER", kodlar)
            kodlar.add(kod)
            boyut["dilimler"].append({"kod": kod, "etiket": "%s dolu olup tanımlı konuların hiçbirine girmeyen" % boyut["kolon"], "sozcukler": [], "diger": True})
        boyutlar.append(boyut)
    # CAPRAZ: en cok kac boyut BIRLIKTE suzulur (1: her boyut tek basina; bos: hepsi birbiriyle)
    capraz = len(boyutlar)
    if ham.get("capraz") not in (None, "") and boyutlar:
        try:
            capraz = max(1, min(len(boyutlar), int(ham.get("capraz"))))
        except (TypeError, ValueError):
            raise AdimHatasi("Birlikte süzülen boyut sayısı tam sayı olmalı.")
    if len([b for b in boyutlar if b.get("zorunlu")]) > capraz:
        raise AdimHatasi("Her değişkende süzülen boyut sayısı, birlikte süzülen boyut sayısından fazla olamaz.")
    araliklar = []
    for a in ham.get("araliklar") or []:
        a = _aralik(a)
        if a not in araliklar:
            araliklar.append(a)
    # SERI: ardisik esit dilimler (or. son 360 gun 30'ar gunluk 12 dilim). Onceki donem / gun penceresiyle AYNI olan dilim
    # ayrica yazilmaz; kalanlar KENDI olcu ve dilim turu listesiyle uretilir (tarif["seri"]).
    sr = ham.get("seri") if isinstance(ham.get("seri"), dict) else {}
    seri_ar = []
    for a in sr.get("araliklar") or []:
        a = _aralik(a)
        if a not in araliklar and a not in seri_ar and not (a[0] == _gun_bas(adim) and a[1] in ((adim.get("zaman") or {}).get("gun_pencereler") or [])):
            seri_ar.append(a)
    araliklar += seri_ar
    if araliklar and not gunlu:
        raise AdimHatasi("Gün aralığı için gün içeren bir olay tarihi ve referans seçilmeli (tarih ya da YYYYAAGG).")
    if adim.get("kirilim"):
        raise AdimHatasi("Geniş tarifte değer kırılımı «süzgeç boyutu» olarak tanımlanır; ayrıca değer kırılımı seçmeyin.")
    for o in adim["olculer"]:
        if o["islev"] in GUN_ISTEYEN and not gunlu:
            raise AdimHatasi("«%s» ölçüsü için gün içeren bir olay tarihi ve referans seçilmeli." % ISLEV_ADI(o["islev"]))
        if o["islev"] == "sonuncu" and o.get("kolon") in adim["anahtar"]:
            raise AdimHatasi("«%s» ölçüsünün kolonu anahtar kolonlardan biri olamaz." % ISLEV_ADI(o["islev"]))
        if o["islev"] == "ay" and not z:
            raise AdimHatasi("«%s» ölçüsü için zaman pencerelerinde olay tarihi kolonu seçilmeli." % ISLEV_ADI(o["islev"]))
    if any(b["tur"] == "saat" and b["kolon"] in adim["anahtar"] for b in boyutlar):
        raise AdimHatasi("Saat süzgecinin kolonu anahtar kolonlardan biri olamaz.")
    # ayni islev birden cok kolonda kullaniliyorsa ada kolonun KODU da girer (tekil)
    kolon_kod, dolu = {}, set()
    for o in adim["olculer"]:
        k = o.get("kolon")
        if k and k not in kolon_kod and len([x for x in adim["olculer"] if x["islev"] == o["islev"]]) > 1:
            kolon_kod[k] = _tekil_kod(D._temiz(k, KOD_EN_UZUN) or "K", dolu)
            dolu.add(kolon_kod[k])
    tarif = {"on_ek": on_ek, "boyutlar": boyutlar, "capraz": capraz, "araliklar": araliklar, "kolon_kod": kolon_kod, "kisaltilan": [],
             "karsi": _karsi_dogrula(ham.get("karsi"), kolonlar, adim, [d["yon"] for b in boyutlar if b["tur"] == "yon" for d in b["dilimler"]])}
    # KAPSAM: degiskenlerin ACIKLAMASINA eklenen kisa not (or. tablolar arasi olay akisinda hangi tablolarin olaylarinin sayildigi);
    # yalniz aciklama metnine girer (sorguya girmez).
    kapsam = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f]", " ", str(ham.get("kapsam") or ""))).strip()[:300]
    if kapsam:
        tarif["kapsam"] = kapsam
    # SON N ISLEM penceresi: {"adetler": [5, 10, 20], "islevler": [...]} (bkz. SON_ISLEM_ISLEVLER)
    si = ham.get("son_islem") if isinstance(ham.get("son_islem"), dict) else {}
    si_adet = sorted(set(int(n) for n in (si.get("adetler") or []) if str(n).strip().isdigit() and 1 <= int(n) <= SON_ISLEM_EN_COK))[:SON_ISLEM_ADET]
    si_islev = [i for i in dict.fromkeys(str(x) for x in (si.get("islevler") or [])) if i in SON_ISLEM_ISLEVLER and any(o["islev"] == i for o in adim["olculer"])]
    if si_adet and si_islev:
        if not gunlu:
            raise AdimHatasi("Son N işlem penceresi için gün içeren bir olay tarihi ve referans seçilmeli (tarih ya da YYYYAAGG).")
        tarif["son_islem"] = {"adetler": si_adet, "islevler": si_islev}
        # GUN ICI SIRA: olay tarihi saat tasimiyorsa, ayni gunun islemlerini siralayan (saat tasiyan) baska bir tarih kolonu
        if si.get("saat_kolon") and str(si.get("saat_kolon")) != z["kolon"]:
            sk = D._kolon_iste(si.get("saat_kolon"), kolonlar, "Son N işlem penceresinin saat kolonu")
            if sk in adim["anahtar"]:
                raise AdimHatasi("Son N işlem penceresinin saat kolonu anahtar kolonlardan biri olamaz.")
            tarif["son_islem"]["saat_kolon"] = sk
    # YALNIZ GENEL: bu islevlerin olculeri suzgec dilimleriyle CARPILMAZ (yalniz butun satirlarda, pencere basina hesaplanir).
    # Degisken sayisini tutmak icin: her dilimde yalniz temel olculer (or. adet, toplam), otekiler bir kez.
    genel = [i for i in dict.fromkeys(str(x) for x in (ham.get("genel") or [])) if any(o["islev"] == i for o in adim["olculer"])]
    if genel and boyutlar:
        tarif["genel"] = genel
    # YON: yon boyutunda her olcu (yon_tam) ve yon x oteki boyut ikili dilimleri (yon_capraz); bkz. modul aciklamasi
    if any(b["tur"] == "yon" for b in boyutlar):
        if str(ham.get("yon_tam")).strip().lower() in ("true", "1", "evet"):
            tarif["yon_tam"] = True
        yc = ham.get("yon_capraz") if isinstance(ham.get("yon_capraz"), dict) else {}
        turler = [t_ for t_ in dict.fromkeys(str(x) for x in (yc.get("turler") or [])) if t_ in DILIM_TURLERI and t_ != "yon" and any(b["tur"] == t_ for b in boyutlar)]
        islevler = [i for i in dict.fromkeys(str(x) for x in (yc.get("islevler") or [])) if any(o["islev"] == i for o in adim["olculer"])]
        if turler and islevler and capraz == 1:
            tarif["yon_capraz"] = {"turler": turler, "islevler": islevler}
            uz = yc.get("uzun") if isinstance(yc.get("uzun"), dict) else {}
            uz_tur = [t_ for t_ in dict.fromkeys(str(x) for x in (uz.get("turler") or [])) if t_ in turler]
            uz_islev = [i for i in dict.fromkeys(str(x) for x in (uz.get("islevler") or [])) if i not in islevler and any(o["islev"] == i for o in adim["olculer"])]
            if uz_tur and uz_islev:
                tarif["yon_capraz"]["uzun"] = {"turler": uz_tur, "islevler": uz_islev}
    # ANA KIRILIM: ana boyut x oteki boyut ikili dilimleri (ana_capraz; yon_capraz ile ayni yapi) ve «hem A hem B» dilim
    # ciftleri (ortak: ana boyutun ILK kac dilimi ciftlenir; vr_ortak olcusu icin)
    ana_b = _ana_boyutu({"boyutlar": boyutlar})
    if ana_b is not None:
        ac = ham.get("ana_capraz") if isinstance(ham.get("ana_capraz"), dict) else {}
        turler = [t_ for t_ in dict.fromkeys(str(x) for x in (ac.get("turler") or []))
                  if t_ in DILIM_TURLERI and t_ != "yon" and any(b["tur"] == t_ and b is not ana_b and not b.get("taraf") for b in boyutlar)]
        islevler = [i for i in dict.fromkeys(str(x) for x in (ac.get("islevler") or [])) if any(o["islev"] == i for o in adim["olculer"])]
        if turler and islevler and capraz == 1:
            tarif["ana_capraz"] = {"turler": turler, "islevler": islevler}
            ac_kolon = [k for k in dict.fromkeys(str(x) for x in (ac.get("kolonlar") or [])) if any(b.get("kolon") == k for b in boyutlar)]
            if ac_kolon:                # (verildiyse kolonu olan boyutlardan YALNIZ bunlar ikililenir; kolonsuz boyutlar, or. hafta sonu, hep)
                tarif["ana_capraz"]["kolonlar"] = ac_kolon
            uz = ac.get("uzun") if isinstance(ac.get("uzun"), dict) else {}
            uz_tur = [t_ for t_ in dict.fromkeys(str(x) for x in (uz.get("turler") or [])) if t_ in turler]
            uz_islev = [i for i in dict.fromkeys(str(x) for x in (uz.get("islevler") or [])) if i not in islevler and any(o["islev"] == i for o in adim["olculer"])]
            if uz_tur and uz_islev:
                tarif["ana_capraz"]["uzun"] = {"turler": uz_tur, "islevler": uz_islev}
        try:
            ortak = int(ham.get("ortak") or 0)
        except (TypeError, ValueError):
            ortak = 0
        ortak = min(ortak, len(ana_b["dilimler"]), ORTAK_DILIM_EN_COK)
        if ortak >= 2 and any(o["islev"] == "vr_ortak" for o in adim["olculer"]) and not any(b.get("zorunlu") for b in boyutlar):
            tarif["ortak"] = ortak
    # YALNIZ GENEL kolonlar: bu kolonlarin olculeri dilimlerle carpilmaz (genelde, yon ve ana kirilim dilimlerinde hesaplanir)
    gk = [k for k in dict.fromkeys(str(x) for x in (ham.get("genel_kolon") or [])) if any(o.get("kolon") == k for o in adim["olculer"])]
    if gk and boyutlar:
        tarif["genel_kolon"] = gk
    # VARLIK olculerinde deger basina TOPLAMI alinan kolon: yazilmadiysa toplami alinan ilk olcu kolonu
    if any(o["islev"] in VR_TUTARLI for o in adim["olculer"]):
        vtutar = str(ham.get("varlik_tutar") or "") or ([o["kolon"] for o in adim["olculer"] if o["islev"] == "toplam"] or [""])[0]
        if not vtutar:
            raise AdimHatasi("«%s» ölçüsü için toplamı alınacak kolon gerekir: Ölçülere bir kolonun toplamını da ekleyin."
                             % ISLEV_ADI([o["islev"] for o in adim["olculer"] if o["islev"] in VR_TUTARLI][0]))
        tarif["varlik_tutar"] = D._kolon_iste(vtutar, kolonlar, "Değer başına toplamı alınan kolon")
    # GUN ARALIGI pencerelerinde hesaplanan olculer ve dilim turleri (verilmediyse kisit yok). Tur listesinde "ana": ana
    # kirilim boyutu (turu «deger» olsa da ayrica sayilabilir: or. seride yalniz yon ve ana kirilim).
    tur_olur = lambda t_: t_ in DILIM_TURLERI or t_ == "ana"            # noqa: E731
    ar = ham.get("aralik") if isinstance(ham.get("aralik"), dict) else {}
    ar_islev = [i for i in dict.fromkeys(str(x) for x in (ar.get("islevler") or [])) if any(o["islev"] == i for o in adim["olculer"])]
    if araliklar and ar_islev:
        tarif["aralik"] = {"islevler": ar_islev, "turler": [t_ for t_ in dict.fromkeys(str(x) for x in (ar.get("turler") or [])) if tur_olur(t_)]}
    sr_islev = [i for i in dict.fromkeys(str(x) for x in (sr.get("islevler") or [])) if any(o["islev"] == i for o in adim["olculer"])]
    if seri_ar and sr_islev:
        seri = {"araliklar": seri_ar, "islevler": sr_islev, "turler": [t_ for t_ in dict.fromkeys(str(x) for x in (sr.get("turler") or [])) if tur_olur(t_)]}
        if tarif.get("aralik"):         # (seri, onceki donemin olcu ve dilim turlerinin DISINA cikmaz: ad uzunlugu hesabi ust sinir kalir)
            seri["islevler"] = [i for i in seri["islevler"] if i in tarif["aralik"]["islevler"]]
            seri["turler"] = [t_ for t_ in seri["turler"] if t_ in tarif["aralik"]["turler"]]
            tarif["seri"] = seri
        else:                           # (onceki donem yok: gun araliklarinin hepsi seridir)
            tarif["aralik"] = {"islevler": seri["islevler"], "turler": seri["turler"]}
    return tarif


def _bos_dogrula(ham, kolonlar):
    """YER TUTUCU degerler: [{"kolon", "tip": "sayı" | "metin", "degerler": [...]}] (o kolonda bos sayilir)."""
    cikti = []
    for b in ham if isinstance(ham, (list, tuple)) else []:
        if not isinstance(b, dict) or not b.get("kolon"):
            continue
        kolon = D._kolon_iste(b.get("kolon"), kolonlar, "Yer tutucu değerin kolonu")
        tip = "sayı" if b.get("tip") == "sayı" else "metin"
        hamd = b.get("degerler")
        degerler = []
        for p in (hamd if isinstance(hamd, (list, tuple)) else [x.strip() for x in str(hamd or "").split(",")]):
            if str(p).strip() != "":
                v = D._deger_dogrula(p, tip)
                if v not in degerler:
                    degerler.append(v)
        if degerler and not any(x["kolon"] == kolon for x in cikti):
            cikti.append({"kolon": kolon, "tip": tip, "degerler": degerler[:10]})
    return cikti


def _karsi_dogrula(ham, kolonlar, adim, yonler=()):
    """KARSI TARAF tanimi: {"kolon"} (karsi taraf tek kolonda) ya da {"gonderen", "alici", "kimlik"} (kimlik gonderene esitse
    karsi taraf alici, aliciya esitse gonderen) + istege bagli "gonderen_anahtar" / "alici_anahtar" (karsi tarafin DEGERI bu
    kolonlardan), "kendi" (ayni kisi sayilan kolon ciftleri), "bos" (yer tutucu degerler). Karsi taraf olcusu ve yon
    suzgeci yoksa None (tanim saklanmaz). yonler: yon suzgecinin dilimleri."""
    kt = [o["islev"] for o in adim["olculer"] if o["islev"] in KT_ISLEVLER or o["islev"] in KT_YONLU]
    if not kt and not yonler:
        return None
    ham = ham if isinstance(ham, dict) else {}
    bos = _bos_dogrula(ham.get("bos"), kolonlar)
    if ham.get("gonderen") or ham.get("alici"):
        g = D._kolon_iste(ham.get("gonderen"), kolonlar, "Gönderen kolonu")
        a = D._kolon_iste(ham.get("alici"), kolonlar, "Alıcı kolonu")
        if g == a:
            raise AdimHatasi("Gönderen ve alıcı kolonu aynı olamaz.")
        kimlik = str(ham.get("kimlik") or "") or (adim["anahtar"][0] if len(adim["anahtar"]) == 1 else "")
        if kimlik not in adim["anahtar"]:
            raise AdimHatasi("Karşı taraf için kimlik kolonu anahtar kolonlardan biri olmalı (gönderen bu kolona eşitse karşı taraf alıcıdır, alıcı eşitse gönderen).")
        if kimlik in (g, a):
            raise AdimHatasi("Kimlik kolonu gönderen ya da alıcı kolonunun kendisi olamaz: o zaman yalnız tek yön görülür. Karşı tarafı tek kolon olarak seçin.")
        kayit = {"gonderen": g, "alici": a, "kimlik": kimlik}
        if ham.get("gonderen_anahtar") or ham.get("alici_anahtar"):
            ga = D._kolon_iste(ham.get("gonderen_anahtar"), kolonlar, "Gönderenin karşı taraf kolonu")
            aa = D._kolon_iste(ham.get("alici_anahtar"), kolonlar, "Alıcının karşı taraf kolonu")
            if ga == aa or kimlik in (ga, aa):
                raise AdimHatasi("Karşı tarafın değerini taşıyan iki kolon birbirinden ve kimlik kolonundan farklı olmalı.")
            if (ga, aa) != (g, a):
                kayit.update(gonderen_anahtar=ga, alici_anahtar=aa)
        if isinstance(ham.get("kendi"), (list, tuple)):
            ciftler = []
            for c in ham["kendi"]:
                if isinstance(c, (list, tuple)) and len(c) == 2:
                    x, y = D._kolon_iste(c[0], kolonlar, "Aynı kişi kolonu"), D._kolon_iste(c[1], kolonlar, "Aynı kişi kolonu")
                    if x != y and [x, y] not in ciftler and [y, x] not in ciftler:
                        ciftler.append([x, y])
            kayit["kendi"] = ciftler[:KENDI_EN_COK]
        if "kendi" in yonler and "kendi" not in kayit:
            raise AdimHatasi("«Kendi hesapları arası» dilimi için aynı kişi sayılan kolon çiftleri tanımlanmalı.")
        if bos:
            kayit["bos"] = bos
        return kayit
    if yonler:
        raise AdimHatasi("Yön süzgeci için gönderen ve alıcı kolonları seçilmeli (işlemin yönü bilinmeli).")
    if ham.get("kolon"):
        k = D._kolon_iste(ham.get("kolon"), kolonlar, "Karşı taraf kolonu")
        if k in adim["anahtar"]:
            raise AdimHatasi("Karşı taraf kolonu anahtar kolonlardan biri olamaz.")
        if any(i in KT_YONLU for i in kt):
            raise AdimHatasi("«%s» ölçüsü için gönderen ve alıcı kolonları seçilmeli (işlemin yönü bilinmeli)." % ISLEV_ADI([i for i in kt if i in KT_YONLU][0]))
        return dict({"kolon": k}, **({"bos": bos} if bos else {}))
    if all(i in KT_YONLU for i in kt):
        raise AdimHatasi("«%s» ölçüsü için gönderen ve alıcı kolonları seçilmeli (işlemin yönü bilinmeli)." % ISLEV_ADI(kt[0]))
    raise AdimHatasi("Karşı taraf ölçüleri için karşı taraf kolonunu (ya da gönderen ve alıcı kolonlarını) seçin.")


def _karsi_kolonlari(adim):
    k = adim["tarif"].get("karsi") or {}
    cikti = [k[x] for x in ("kolon", "gonderen", "alici", "kimlik", "gonderen_anahtar", "alici_anahtar") if k.get(x)]
    return cikti + [x for c in k.get("kendi") or [] for x in c if x not in cikti]


def ISLEV_ADI(islev):
    return D.ISLEV_ADI.get(islev) or {"gun": "İşlem yapılan gün sayısı", "hafta": "İşlem yapılan hafta sayısı", "ay": "İşlem yapılan ay sayısı", "son": "En yeni işlem (gün önce)",
                                      "ilk": "En eski işlem (gün önce)", "std": "Standart sapma", "sonuncu": "En yeni işlemdeki değer", "kt_say": "Farklı karşı taraf sayısı", "kt_yeni": "Yeni karşı taraf sayısı",
                                      "kt_enb": "En yoğun karşı tarafla işlem sayısı", "kt_tekrar": "Tekrar işlem yapılan karşı taraf sayısı",
                                      "kt_karsi": "Karşılıklı işlem yapılan karşı taraf sayısı", "kt_top": "Karşı taraf başına toplamın en büyüğü",
                                      "kt_hhi": "Karşı taraf yoğunlaşması (işlem sayısıyla)", "kt_ent": "Karşı taraf dağınıklığı (işlem sayısıyla)",
                                      "kt_hhit": "Karşı taraf yoğunlaşması (toplamla)", "kt_entt": "Karşı taraf dağınıklığı (toplamla)",
                                      "gn_enb": "Bir günde en çok işlem sayısı", "gn_top": "En yüksek günlük toplam",
                                      "gn_bos": "İşlem günleri arasındaki en uzun boşluk", "gn_kis": "İşlem günleri arasındaki en kısa boşluk",
                                      "gn_cift": "Aynı gün hem giden hem gelen işlem olan gün sayısı",
                                      "kt_yeni_top": "Yeni karşı taraflarla toplam", "medyan": "Ortanca (medyan)", "y25": "%25'lik değer",
                                      "y75": "%75'lik değer", "y90": "%90'lık değer", "tk_enb": "En çok tekrar eden değerin tekrar sayısı",
                                      "tk_deger": "En çok tekrar eden değer", "mt_dolu": "Yazılmış açıklama sayısı", "mt_tekil": "Farklı açıklama sayısı",
                                      "mt_tekrar": "En çok tekrar eden açıklamanın tekrar sayısı", "mt_rakam": "Rakam içeren açıklama sayısı",
                                      "vr_say": "Farklı değer sayısı (varlık)", "vr_tekrar": "Birden çok kez görülen değer sayısı", "vr_hhi": "Değer yoğunlaşması (satır sayısıyla)",
                                      "vr_ent": "Değer dağınıklığı (satır sayısıyla)", "vr_yeni": "Yeni değer sayısı",
                                      "vr_top": "Değer başına toplamın en büyüğü", "vr_hhit": "Değer yoğunlaşması (toplamla)",
                                      "vr_ortak": "Ana kırılımın iki değerinde de görülen değer sayısı"}[islev]


def kullanilan(adim):
    """Tarifin kaynaktan okudugu kolonlar (adimin diger kolonlarina eklenir)."""
    cikti = []
    for b in adim["tarif"]["boyutlar"]:
        if b.get("kolon"):
            cikti.append(b["kolon"])
        for d in b["dilimler"]:
            cikti += [d[x] for x in ("kolon", "kolon2") if d.get(x)]
    return cikti + _karsi_kolonlari(adim) + ([adim["tarif"]["varlik_tutar"]] if adim["tarif"].get("varlik_tutar") else [])


def _ana_boyutu(tarif):
    """ANA KIRILIM boyutu (yoksa None)."""
    for b in tarif["boyutlar"]:
        if b.get("ana"):
            return b
    return None


def _ana_ikililenir(ac, b):
    """Boyut ana kirilimla ikililenir mi: ana_capraz "kolonlar" verildiyse kolonu olan boyutlardan yalniz onlar."""
    return not ac.get("kolonlar") or not b.get("kolon") or b["kolon"] in ac["kolonlar"] or b["tur"] not in ("deger", "icerir")


def _tur_uyar(b, turler):
    """Boyut, tur listesine giriyor mu ("ana": ana kirilim boyutu)."""
    return b["tur"] in turler or (bool(b.get("ana")) and "ana" in turler)


def _ana_ikili(secim):
    """Secim, ANA KIRILIM x oteki boyut ikili dilimi mi (yon dilimi tasimayan, iki FARKLI boyutun dilimi)."""
    return len(secim) == 2 and secim[0][0] is not secim[1][0] and any(b.get("ana") for b, _d in secim) and not any(b["tur"] == "yon" for b, _d in secim)


def _ortak_ciftleri(adim):
    """«Hem A hem B» dilim ciftleri (vr_ortak): ana kirilimin ilk tarif["ortak"] diliminin ikilileri."""
    t = adim["tarif"]
    ab, n = _ana_boyutu(t), int(t.get("ortak") or 0)
    if ab is None or n < 2:
        return []
    d = ab["dilimler"][:n]
    return [[(ab, d[i]), (ab, d[j])] for i in range(len(d)) for j in range(i + 1, len(d))]


def _secimler(adim, o, birlesimler):
    """Olcunun (o: {"islev", "kolon"}) uretildigi dilim secimleri: «hem A hem B» olcusu yalniz ortak ciftlerde, otekiler
    boyut birlesimlerinde."""
    if o["islev"] == "vr_ortak":
        return _ortak_ciftleri(adim)
    return [secim for secim in birlesimler if _olcu_uygun(adim["tarif"], o["islev"], secim, o.get("kolon") or "")]


# ===========================================================================
# DEGISKENLER: sayim, ad, aciklama
# ===========================================================================
def _olculer(adim):
    """Bilinen olculer (eski kayitta kalmis, artik uretilmeyen oran / pay olculeri atlanir)."""
    return [o for o in adim.get("olculer") or [] if o["islev"] in ISLEV_KODU]


def _gun_bas(adim):
    """Gun pencerelerinin ALT siniri (gun farki): 1 = referans gunu sayilmaz; 0 = referans gununun islemleri de sayilir
    (zaman["gun_dahil"]: kullanicinin acik secimi)."""
    return 0 if (adim.get("zaman") or {}).get("gun_dahil") else 1


def _pencereler(adim):
    """[{"birim": "ay" | "gun", "bas", "bit", "kod", "metin"}]; pencere yoksa [None]."""
    z, cikti = adim.get("zaman") or {}, []
    gb = _gun_bas(adim)
    for p in z.get("pencereler") or []:
        cikti.append({"birim": "ay", "bas": 1, "bit": p, "kod": "%dA" % p, "metin": "Son %d ayda (referans ayı hariç)" % p})
    sonu = bool((z.get("referans") or {}).get("sonu"))
    if sonu:        # referans donemin BITTIGI an: pencereler donemin kendisini kapsar
        for c in cikti:
            c["metin"] = "Son %d ayda (dönem ayı dahil)" % c["bit"] if D.ay_sonu(z["referans"]) else "Son %d ayda (referans ayı hariç)" % c["bit"]
    for g in z.get("gun_pencereler") or []:
        cikti.append({"birim": "gun", "bas": gb, "bit": g, "kod": "%dG" % g,
                      "metin": ("Dönemin bitiminden geriye %d günde (dönemin son günü dahil)" if sonu else "Referans gününde ve önceki %d günde" if not gb
                                else "Son %d günde (referans günü hariç)") % g})
    for h in z.get("saat_pencereler") or []:
        cikti.append({"birim": "saat", "bas": 1, "bit": h * 3600, "saat": h, "kod": "%dS" % h,
                      "metin": ("Dönemin bitiminden geriye %d saatte" if sonu else "Referans anından önceki son %d saatte") % h})
    if z.get("gecmis"):         # BUTUN GECMIS: ust siniri olmayan pencere (gun iceren tarihte gun farki, YYYYAA donemde ay farki)
        gunlu_ = z["bicim"] in D.GUN_BICIMLERI
        cikti.append({"birim": "gun" if gunlu_ else "ay", "bas": gb if gunlu_ else 1, "bit": GECMIS_SINIR, "kod": "TUM",
                      "metin": "Dönemin bitimine kadarki bütün geçmişte" if sonu else "Referans günü dahil bütün geçmişte" if gunlu_ and not gb
                      else "Referanstan önceki bütün geçmişte"})
    for bas, bit in adim["tarif"]["araliklar"]:
        if any(c["birim"] == "gun" and c["bas"] == bas and c["bit"] == bit for c in cikti):
            continue
        metin = ("Referans gününde" if bit == 0 else "Referans günü dahil son %d günde" % (bit + 1)) if bas == 0 \
            else ("%d gün önce" % bas if bas == bit else "%d - %d gün önce" % (bas, bit))
        kod = "G%d_%d" % (bas, bit)
        if bas >= 2 and bit == 2 * (bas - 1):       # ONCEKI DONEM: son N gunun hemen oncesindeki N gun
            kod, metin = "O%dG" % (bas - 1), "Son %d günden önceki %d günde (%d - %d gün önce)" % (bas - 1, bas - 1, bas, bit)
        cikti.append({"birim": "gun", "bas": bas, "bit": bit, "kod": kod, "metin": metin, "aralik": True})
        if [bas, bit] in ((adim["tarif"].get("seri") or {}).get("araliklar") or []):
            cikti[-1]["seri"] = True
    for n in (adim["tarif"].get("son_islem") or {}).get("adetler") or []:       # SON N ISLEM (bkz. SON_ISLEM_ISLEVLER)
        cikti.append({"birim": "islem", "bas": 1, "bit": n, "kod": "SON%d" % n,
                      "metin": ("Dönemin bitimine kadarki son %d işlemde" if sonu else "Referans günü dahil son %d işlemde" if not gb
                                else "Referanstan önceki son %d işlemde") % n
                      + " (aynı anda yapılan işlemler birlikte sayılır)"})
    return cikti or [None]


def _dilim_metni(boyut, dilim):
    if dilim.get("etiket"):
        return dilim["etiket"]
    if boyut["tur"] == "esit":
        return "%s = %s olan" % (dilim["kolon"], dilim["kolon2"])
    if boyut["tur"] == "deger":
        return "%s %s olan" % (boyut["kolon"], ("= %s" % dilim["degerler"][0]) if len(dilim["degerler"]) == 1 else "şunlardan biri (%s)" % ", ".join(dilim["degerler"]))
    if boyut["tur"] == "icerir" and dilim.get("diger"):
        return "%s dolu olup tanımlı konuların hiçbirine girmeyen" % boyut["kolon"]
    if boyut["tur"] == "icerir":
        return "%s içinde %s ile başlayan sözcük geçen%s" % (boyut["kolon"], " ya da ".join(dilim["sozcukler"]), _haric_metni(dilim))
    if boyut["tur"] == "saat":
        return "saati %02d:00 - %02d:59 arasında olan" % (dilim["bas"], dilim["bit"] - 1)
    if boyut["tur"] == "soyad":
        return "%s ile %s kolonlarında soyadı (son sözcük) %s olan" % (dilim["kolon"], dilim["kolon2"], "aynı" if dilim["ayni"] else "farklı")
    if boyut["tur"] == "aralik":
        return "%s %s olan" % (boyut["kolon"], " ve ".join(x for x in (("en az %s" % dilim["alt"]) if dilim["alt"] is not None else "",
                                                                      ("%s değerinden küçük" % dilim["ust"]) if dilim["ust"] is not None else "") if x))
    if boyut["tur"] == "kiyas":
        return "%s değeri %s değerinden %s olan" % (dilim["kolon"], dilim["kolon2"], KIYASLAR[dilim["islem"]])
    if boyut["tur"] == "yon":
        return YONLER[dilim["yon"]][2]
    if boyut["tur"] == "takvim":
        return TAKVIM_DILIMLERI[dilim["ad"]][1]
    return "hafta sonu (cumartesi, pazar) yapılan"


def _birlesim_sayisi(adim):
    """Boyut birlesimlerinin sayisi, SAYMADAN (carpim buyuyebilir): dilim sayilarinin 0 .. capraz dereceli temel simetrik
    toplamlari."""
    t = adim["tarif"]
    # «her degiskende suzulen» boyutlar carpan olur; kalan derece kadar oteki boyutlarin temel simetrik toplamlari
    zorunlu = [b for b in t["boyutlar"] if b.get("zorunlu")]
    serbest = [b for b in t["boyutlar"] if not b.get("zorunlu")]
    carpan = 1
    for b in zorunlu:
        carpan *= len(b["dilimler"])
    e = [1] + [0] * len(serbest)
    for i, b in enumerate(serbest):
        for k in range(i + 1, 0, -1):
            e[k] += e[k - 1] * len(b["dilimler"])
    derece = (t.get("capraz") or len(t["boyutlar"])) - len(zorunlu)
    return carpan * sum(e[:max(0, derece) + 1]) if derece >= 0 else 0


def _en_uzun_kod(pencereler):
    """En uzun gun penceresinin kodu (gun araliklari haric; «butun gecmis» varsa odur). Yoksa ""."""
    gun = [p for p in pencereler if p and p["birim"] == "gun" and not p.get("aralik")]
    return max(gun, key=lambda p: p["bit"])["kod"] if gun else ""


def _ikili_uzun(tarif, islev, secim):
    """YON (ya da ANA KIRILIM) x oteki boyut ikili diliminde, yalniz EN UZUN pencerede hesaplanan olcu mu (yon_capraz /
    ana_capraz "uzun")."""
    if len(secim) != 2 or tarif.get("capraz") != 1:
        return False
    yonlu = any(b["tur"] == "yon" for b, _d in secim)
    c = tarif.get("yon_capraz") if yonlu else (tarif.get("ana_capraz") if _ana_ikili(secim) else None)
    if not (c and c.get("uzun")):
        return False
    bas = (lambda b: b["tur"] == "yon") if yonlu else (lambda b: bool(b.get("ana")))
    return islev not in c["islevler"] and islev in c["uzun"]["islevler"] and all(bas(b) or b["tur"] in c["uzun"]["turler"] for b, _d in secim)


def _pencere_uygun(islev, p, secim=(), tarif=None, en_uzun=""):
    """Olcu, bu dilim seciminde, bu pencerede uretilir mi.
      - «Yeni karsi taraf» yalniz «son N gun» pencerelerinde anlamlidir.
      - "pencere_en_az" tasiyan boyutun dilimleri (or. tatil, bayram) daha kisa gun pencerelerinde uretilmez: kisa pencerede
        hemen hep 0 olurdu.
      - GUN ARALIGI penceresinde (tarif "aralik" verildiyse) yalniz sayilan olculer, dilimsiz ya da sayilan turlerdeki
        boyutlarin dilimleriyle uretilir.
      - YON x oteki boyut ikili diliminin «uzun» olculeri yalniz en uzun pencerede uretilir."""
    if p and p["birim"] == "islem":       # SON N ISLEM: yalniz sayilan olculer, dilimsiz ya da TEK bir YON / ANA KIRILIM dilimiyle
        si = (tarif or {}).get("son_islem") or {}
        serbest = [b for b, _d in secim if not b.get("zorunlu")]
        return islev in (si.get("islevler") or ()) and len(serbest) <= 1 and not any(b["tur"] != "yon" and not b.get("ana") for b in serbest)
    if tarif and p and p.get("aralik") and tarif.get("aralik"):
        a = tarif["seri"] if p.get("seri") and tarif.get("seri") else tarif["aralik"]
        if islev not in a["islevler"] or any(not b.get("zorunlu") and not _tur_uyar(b, a["turler"]) for b, _d in secim):
            return False
        if _ana_ikili(secim):           # (ana kirilim x oteki boyut ikilileri gun araligi pencerelerinde uretilmez: sayi katlanirdi)
            return False
    if tarif and _ikili_uzun(tarif, islev, secim) and not (p and p["kod"] == en_uzun):
        return False
    if (islev in KT_YENI or islev == "vr_yeni") and not (p and p["birim"] == "gun" and p["bit"] < GECMIS_SINIR):
        return False
    if islev in GN_ISLEVLER and p and p["birim"] == "saat":
        return False
    if islev == "hafta" and p and (p["birim"] != "gun" or p["bit"] - p["bas"] + 1 < HAFTA_PENCERE_EN_AZ):
        return False
    if p and p["birim"] in ("gun", "saat"):
        gun = p["bit"] if p["birim"] == "gun" else 0
        if any(b.get("pencere_en_az") and gun < b["pencere_en_az"] for b, _d in secim):
            return False
    return True


def _olcu_uygun(tarif, islev, secim, kolon=""):
    """Olcu bu dilim seciminde uretilir mi (pencereden bagimsiz kurallar; sayi ve ozellikler AYNI kurali kullanir).
      - KARSILIKLI karsi taraf (kt_karsi) tek yonun diliminde hep 0 olurdu: yon dilimiyle uretilmez.
      - Kisinin KENDI hesaplari arasi islemde karsi taraf yoktur: «kendi» diliminde karsi taraf olcusu uretilmez.
      - YON x oteki boyut ikili diliminde (yon_capraz) yalniz tarifte sayilan islevler hesaplanir.
      - «Yalniz genel» olcu, zorunlu olmayan dilimle carpilmaz; yon_tam ise YON boyutu bunun disindadir.
      - "islevler" tasiyan boyutun dilimlerinde yalniz o listedeki olculer uretilir."""
    if islev == "vr_ortak":             # («hem A hem B»: yalniz ortak dilim ciftlerinde; bkz. _secimler)
        return False
    if any(b.get("islevler") and islev not in b["islevler"] for b, _d in secim):
        return False
    yon = [d for b, d in secim if b["tur"] == "yon"]
    if yon and islev in KT_YONLU:
        return False
    if islev in KT_ISLEVLER and any(d["yon"] == "kendi" for d in yon):
        return False
    yc = tarif.get("yon_capraz")
    dar = bool(kolon) and kolon in (tarif.get("genel_kolon") or ())     # (bu kolonun olculeri: yalniz genel, yon ve ana kirilim)
    if yc and yon and len(secim) == 2 and tarif.get("capraz") == 1:
        return not dar and (islev in yc["islevler"] or _ikili_uzun(tarif, islev, secim))
    ac = tarif.get("ana_capraz")
    if ac and tarif.get("capraz") == 1 and _ana_ikili(secim):       # ANA KIRILIM x oteki boyut: yalniz tarifte sayilan islevler
        return not dar and (islev in ac["islevler"] or _ikili_uzun(tarif, islev, secim))
    if dar or islev in (tarif.get("genel") or ()):  # (ana kirilimin dilimlerinde, yon_tam ise yon dilimlerinde HER olcu hesaplanir)
        return not any(not b.get("zorunlu") and not (b["tur"] == "yon" and tarif.get("yon_tam")) and not b.get("ana") for b, _d in secim)
    return True


def sayi(adim):
    """Uretilecek degisken sayisi (listeyi kurmadan)."""
    tarif = adim["tarif"]
    pencereler = _pencereler(adim)
    en_uzun = _en_uzun_kod(pencereler)
    ps = lambda o, secim=(): len([p for p in pencereler if _pencere_uygun(o["islev"], p, secim, tarif, en_uzun)])        # noqa: E731
    if not tarif.get("genel") and not tarif.get("aralik") and not tarif.get("son_islem") and not any(b.get("pencere_en_az") or b.get("islevler") or b["tur"] == "yon" or b.get("ana") for b in tarif["boyutlar"]) \
            and not any(o["islev"] == "vr_ortak" for o in _olculer(adim)) and not tarif.get("genel_kolon"):
        return _birlesim_sayisi(adim) * sum(ps(o) for o in _olculer(adim))
    # dilime bagli kurallar varken birlesimler sayilir (ozellikler ile AYNI kural: _secimler, _pencere_uygun)
    hepsi = _birlesimler(adim)
    return sum(ps(o, secim) for o in _olculer(adim) for secim in _secimler(adim, o, hepsi))


def _birlesimler(adim):
    """Boyutlarin carpimi: her biri [(boyut, dilim) ...] (bos liste = dilimsiz, butun satirlar). "capraz": bir
    degiskende en cok kac boyut birlikte suzulur (verilmediyse hepsi). Carpim capraz sinirini asmadan kurulur."""
    t = adim["tarif"]
    capraz = t.get("capraz") or len(t["boyutlar"])
    yc = t.get("yon_capraz")
    yonlu = bool(yc) and capraz == 1 and any(b["tur"] == "yon" for b in t["boyutlar"])
    # TARAFLI BOYUT (or. ALICININ firma turu): yon caprazi varken tek basina dilim acmaz, yalniz KARSI TARAF o iken yonle
    # birlesir (alicinin ozelligi GIDEN islemle, gonderenin ozelligi GELEN islemle). Tek basina dilim, o yondeki dilimin
    # neredeyse aynisi olurdu; ters yonle birlesim ise kimligin KENDI tarafini anlatirdi.
    tarafli = lambda b: yonlu and bool(b.get("taraf")) and b["tur"] in yc["turler"]         # noqa: E731
    cikti = [[]]
    for b in t["boyutlar"]:
        yeni = []
        for secim in cikti:
            yeni.append(secim)
            if len(secim) < capraz and not tarafli(b):
                yeni += [secim + [(b, d)] for d in b["dilimler"]]
        cikti = yeni
    sira = dict((id(b), i) for i, b in enumerate(t["boyutlar"]))
    if yonlu:                   # YON x oteki boyut: giden / gelen dilimi ile o boyutun dilimi BIRLIKTE (boyut sirasinda)
        for yb in [b for b in t["boyutlar"] if b["tur"] == "yon"][:1]:
            for b in t["boyutlar"]:
                if b["tur"] in yc["turler"]:
                    cikti += [sorted([(yb, dy), (b, d)], key=lambda x: sira[id(x[0])]) for dy in yb["dilimler"]
                              if dy["yon"] != "kendi" and (not tarafli(b) or TARAF_YONU[b["taraf"]] == dy["yon"]) for d in b["dilimler"]]
    # ANA KIRILIM x oteki boyut: ana boyutun her dilimi ile o boyutun dilimi BIRLIKTE (yon ve tarafi belli boyut haric:
    # yon x ana kirilim ikilisi yon caprazindan gelir)
    ac, ab = t.get("ana_capraz"), _ana_boyutu(t)
    if ac and ab is not None and capraz == 1:
        for b in t["boyutlar"]:
            if b is not ab and b["tur"] != "yon" and b["tur"] in ac["turler"] and not b.get("taraf") and _ana_ikililenir(ac, b):
                cikti += [sorted([(ab, da), (b, d)], key=lambda x: sira[id(x[0])]) for da in ab["dilimler"] for d in b["dilimler"]]
    zorunlu = [b for b in t["boyutlar"] if b.get("zorunlu")]
    if zorunlu:
        cikti = [secim for secim in cikti if all(any(b is z for b, _d in secim) for z in zorunlu)]
    return cikti


def _olcu_kodu(o, adim, asil=None):
    """Olcunun addaki kodu: islev kodu; ayni islev birden cok kolonda kullaniliyorsa kolonun kodu da eklenir.
    asil: {kisaltilmis kolon kodu: ilk hali} verilirse kisaltilmamis kod doner (tam ad icin)."""
    kod = ISLEV_KODU[o["islev"]]
    if not o.get("kolon"):
        return kod
    kk = adim["tarif"].get("kolon_kod")
    if kk is None:          # (onceki surumde kaydedilmis tarif)
        ayni = [x for x in adim["olculer"] if x["islev"] == o["islev"]]
        return kod if len(ayni) < 2 else "%s_%s" % (kod, D._temiz(o["kolon"], KOD_EN_UZUN))
    if o["kolon"] not in kk:
        return kod
    return "%s_%s" % (kod, (asil or {}).get(kk[o["kolon"]], kk[o["kolon"]]))


def _sigdir(parcalar, dolu):
    """Parcalari alt cizgiyle birlestirir. Dogrulanmis tarifte ad sigar (adlari_sigdir); yine de asarsa sondan kesilir;
    ad tekil olana kadar sonuna sayi eklenir."""
    ad = "_".join(parcalar)[:D.AD_EN_UZUN].strip("_")
    taban, n = ad, 2
    while ad.upper() in dolu:
        son = "_%d" % n
        ad, n = taban[:D.AD_EN_UZUN - len(son)].strip("_") + son, n + 1
    dolu.add(ad.upper())
    return ad


def _olcu_metni(o, tarif=None):
    if o["islev"] == "adet":
        return "satır sayısı"
    if o["islev"] in VR_ISLEVLER:
        tutar = (tarif or {}).get("varlik_tutar") or ""
        return {"vr_say": "%s kolonundaki farklı değer sayısı", "vr_tekrar": "%s kolonunda birden çok kez görülen farklı değer sayısı", "vr_yeni": "%s kolonunda ilk kez bu pencerede görülen (yeni) farklı değer sayısı",
                "vr_hhi": "satırların %s değerlerine dağılımının yoğunlaşması (1 = hepsi tek değerde)",
                "vr_ent": "satırların %s değerlerine dağılımının dağınıklığı (0 = hepsi tek değerde)",
                "vr_top": "%%s değeri başına %s toplamının en büyüğü" % tutar,
                "vr_hhit": "%s toplamının %%s değerlerine dağılımının yoğunlaşması (1 = hepsi tek değerde)" % tutar,
                "vr_ortak": "görülen farklı %s değeri sayısı"}[o["islev"]] % o["kolon"]
    if o["islev"] == "kt_top":
        return "karşı taraf başına %s toplamının en büyüğü" % o["kolon"]
    if o["islev"] in ("kt_hhit", "kt_entt"):
        return "%s %s" % (o["kolon"], KT_ISLEVLER[o["islev"]][1])
    if o["islev"] == "sonuncu":
        return "en yeni işlemdeki %s değeri (aynı anda birden çok işlem varsa en büyüğü)" % o["kolon"]
    if o["islev"] in MT_ISLEVLER:
        return "%s kolonunda %s" % (o["kolon"], MT_ISLEVLER[o["islev"]][1])
    if o["islev"] in KOLONLU_YENI:
        return "%s %s" % (o["kolon"], YENI_ISLEVLER[o["islev"]][1])
    if o["islev"] in YENI_ISLEVLER:
        return YENI_ISLEVLER[o["islev"]][1]
    return "%s %s" % (o["kolon"], D.ISLEVLER[o["islev"]][1])


def ozellikler(adim):
    """Tarifli adimin urettigi degiskenler. adim_donusum.ozellikler ile AYNI alanlar ("ad", "kolon", "islev", "deger",
    "pencere", "pencere_gun", "aciklama") + "dilimler" [(boyut, dilim)], "p" (pencere kaydi | None), "kaynaklar"
    (dayandigi butun kolonlar), "tam_ad" (kisaltilmamis kodlarla ad: sozlukte ve ipucunda)."""
    tarif, z = adim["tarif"], adim.get("zaman")
    dolu = set(k.upper() for k in adim.get("anahtar") or [])
    zaman_kolonlari = ([z["kolon"]] + ([z["referans"]["kolon"]] if z["referans"]["tur"] == "kolon" else [])) if z else []
    asil = dict((ne, dict((x["yeni"], x["eski"]) for x in tarif.get("kisaltilan") or [] if x["ne"] == ne)) for ne in ("dilim", "kolon", "on_ek"))
    on_ek_tam = asil["on_ek"].get(tarif["on_ek"], tarif["on_ek"])
    birlesimler, pencereler, cikti = _birlesimler(adim), _pencereler(adim), []
    en_uzun = _en_uzun_kod(pencereler)
    karsi_k = _karsi_kolonlari(adim)
    ara = {}                    # (tur, suzgec kodlari, pencere kodu, kolon) -> kimlik x karsi taraf duzeyindeki ara degerin kolonu
    ara2 = {}                   # ayni imza -> ara degerin kimlik duzeyindeki en buyugu («en cok tekrar eden deger»)
    for o in _olculer(adim):
        islev, okod, okod_tam = o["islev"], _olcu_kodu(o, adim), _olcu_kodu(o, adim, asil["kolon"])
        ara_tur = "S" if islev == "sonuncu" else (KT_ARA.get(islev) or GN_ARA.get(islev) or TK_ARA.get(islev) or MT_ARA.get(islev) or VR_ARA.get(islev))
        for secim in _secimler(adim, o, birlesimler):       # (or. yalniz genel olcu dilimle carpilmaz; bkz. _olcu_uygun)
            kodlar = [d["kod"] for _b, d in secim]
            kodlar_tam = [asil["dilim"].get(x, x) for x in kodlar]
            kimde = " ve ".join(_dilim_metni(b, d) for b, d in secim)
            if islev == "vr_ortak":     # (iki dilim «ve» ile degil «hem ... hem ...» ile: ayni DEGERIN iki dilimde de gorulmesi)
                kimde = "hem %s hem %s" % tuple(_dilim_metni(b, d) for b, d in secim)
            kaynak_on = ([o["kolon"]] if o.get("kolon") else []) + (karsi_k if islev in KT_ISLEVLER or any(b["tur"] == "yon" for b, _d in secim) else []) \
                + ([tarif["varlik_tutar"]] if islev in VR_TUTARLI else []) \
                + [x for b, d in secim for x in (b.get("kolon"), d.get("kolon"), d.get("kolon2")) if x]
            hs = any(b["tur"] in ("haftasonu", "takvim") for b, _d in secim)
            for p in pencereler:
                if not _pencere_uygun(islev, p, secim, tarif, en_uzun):
                    continue
                parcalar = [tarif["on_ek"]] + kodlar + ([p["kod"]] if p else []) + [okod]
                metin = " ".join(x for x in ((p["metin"] if p else ""), (kimde + " satırlarda") if kimde else "", _olcu_metni(o, tarif)) if x)
                if p and p["birim"] == "islem" and kimde:       # (son N islem SUZGECI saglayan satirlar icinden secilir)
                    metin = "%s satırlardan %s%s %s" % (kimde, p["metin"][0].lower(), p["metin"][1:], _olcu_metni(o, tarif))
                kaynaklar = []
                sira_k = [(tarif.get("son_islem") or {}).get("saat_kolon")] if p and p["birim"] == "islem" and (tarif.get("son_islem") or {}).get("saat_kolon") else []
                for k in kaynak_on + (zaman_kolonlari if (p or islev in TARIH_ISTEYEN or hs) else []) + sira_k:
                    if k not in kaynaklar:
                        kaynaklar.append(k)
                cikti.append({"ad": _sigdir(parcalar, dolu), "kolon": o.get("kolon") or "", "islev": islev, "deger": None,
                              "pencere": p["bit"] if p and p["birim"] == "ay" else None,
                              "pencere_gun": p["bit"] if p and p["birim"] == "gun" and p["bas"] == 1 else None,
                              "aciklama": "%s%s; %s başına%s." % (metin[0].upper(), metin[1:], ", ".join(adim["anahtar"]), (" (%s)" % tarif["kapsam"]) if tarif.get("kapsam") else ""),
                              "dilimler": secim, "p": p, "kaynaklar": kaynaklar,
                              "tam_ad": "_".join([on_ek_tam] + kodlar_tam + ([p["kod"]] if p else []) + [okod_tam])})
                if ara_tur:     # ayni ara deger (ayni suzgec, pencere, kolon) bir kez hesaplanir
                    imza = (ara_tur, tuple(kodlar), p["kod"] if p else "", o.get("kolon") if ara_tur in ("P", "S", "TA", "TM", "VP", "VO") else "")
                    if ara_tur == "Y":      # (o karsi tarafla en eski islem: suzgecten ve pencereden bagimsiz, tek kolon)
                        imza = ("Y",)
                    if ara_tur == "VY":     # (o degerin en eski gorulusu: suzgecten ve pencereden bagimsiz, kolon basina tek)
                        imza = ("VY", o["kolon"])
                    if islev in GN_ISLEVLER:     # (gunun sayisi / toplami / onceki gune uzakligi PENCEREDEN bagimsiz: bir gun pencerenin ya icinde ya disindadir)
                        imza = (ara_tur, tuple(kodlar), "", o.get("kolon") if ara_tur == "GP" else "")
                    if imza not in ara:
                        ara[imza] = "%s%d" % (KT_ON_EKI[ara_tur], len(ara) + 1)
                    cikti[-1]["ara"] = ara[imza]
                    if islev == "tk_deger":
                        if imza not in ara2:
                            ara2[imza] = "%s%d" % (ARA2_ON_EKI, len(ara2) + 1)
                        cikti[-1]["ara2"] = ara2[imza]
    return cikti


# ---- ADLARIN 30 KARAKTERE SIGDIRILMASI (tarif reddedilmez; kodlar kisaltilir) ----
def _en_uzun_ad(adim):
    """Uretilecek en uzun adin uzunlugu (listeyi kurmadan; ust sinir). Uc ad kalibi ayri olculur: olagan dilimler, YON x
    oteki boyut ikili dilimleri (yalniz o dilimlerin olculeri) ve gun araligi pencereleri (yalniz o pencerelerin olculeri)."""
    t = adim["tarif"]
    olculer, pencereler = _olculer(adim), [p for p in _pencereler(adim) if p]
    kod = lambda islevler=None: max([len(_olcu_kodu(o, adim)) for o in olculer if islevler is None or o["islev"] in islevler] or [0])       # noqa: E731
    yc, ar = t.get("yon_capraz") if t.get("capraz") == 1 else None, t.get("aralik")
    boy = sorted((max(len(d["kod"]) for d in b["dilimler"]) for b in t["boyutlar"]), reverse=True)[:t.get("capraz") or len(t["boyutlar"])]
    yon = max([len(d["kod"]) for b in t["boyutlar"] if b["tur"] == "yon" for d in b["dilimler"] if d["yon"] != "kendi"] or [0])
    oteki = lambda turler: max([len(d["kod"]) for b in t["boyutlar"] if b["tur"] in turler for d in b["dilimler"]] or [0])        # noqa: E731
    olagan = [p for p in pencereler if not (ar and p.get("aralik"))]
    pen = max([len(p["kod"]) for p in olagan] or [0])
    aday = [(sum(1 + x for x in boy), pen, kod())]
    if yc and yon and oteki(yc["turler"]):
        aday.append((2 + yon + oteki(yc["turler"]), pen, kod(yc["islevler"])))
        if yc.get("uzun") and oteki(yc["uzun"]["turler"]):
            aday.append((2 + yon + oteki(yc["uzun"]["turler"]), len(_en_uzun_kod(pencereler)), kod(yc["uzun"]["islevler"])))
    if ar and len(olagan) < len(pencereler):
        pen_a = max(len(p["kod"]) for p in pencereler if p.get("aralik"))
        tek = max([len(d["kod"]) for b in t["boyutlar"] if b["tur"] in ar["turler"] or b.get("zorunlu") for d in b["dilimler"]] or [0])
        aday.append(((1 + tek) if tek else 0, pen_a, kod(ar["islevler"])))
        ortak = [x for x in (yc["turler"] if yc else []) if x in ar["turler"]]
        if yc and "yon" in ar["turler"] and yon and oteki(ortak):
            aday.append((2 + yon + oteki(ortak), pen_a, kod([i for i in ar["islevler"] if i in yc["islevler"]])))
    # ANA KIRILIM x oteki boyut ikilileri ve «hem A hem B» dilim ciftleri
    ac, ab = t.get("ana_capraz") if t.get("capraz") == 1 else None, _ana_boyutu(t)
    if ab is not None:
        ana = max(len(d["kod"]) for d in ab["dilimler"])
        oteki_a = lambda turler: max([len(d["kod"]) for b in t["boyutlar"] if b is not ab and b["tur"] != "yon" and b["tur"] in turler and not b.get("taraf") and (not ac or _ana_ikililenir(ac, b)) for d in b["dilimler"]] or [0])        # noqa: E731
        if ac and oteki_a(ac["turler"]):
            aday.append((2 + ana + oteki_a(ac["turler"]), pen, kod(ac["islevler"])))
            if ac.get("uzun") and oteki_a(ac["uzun"]["turler"]):
                aday.append((2 + ana + oteki_a(ac["uzun"]["turler"]), len(_en_uzun_kod(pencereler)), kod(ac["uzun"]["islevler"])))
        cift = _ortak_ciftleri(adim)
        if cift and kod(["vr_ortak"]):
            aday.append((2 + max(len(x[0][1]["kod"]) + len(x[1][1]["kod"]) for x in cift), max([len(p["kod"]) for p in olagan if p["birim"] != "islem"] or [0]), kod(["vr_ortak"])))
    return max(len(t["on_ek"]) + dilim + ((1 + pn) if pn else 0) + 1 + olc for dilim, pn, olc in aday)


def _kisalt(kod, dolu):
    """Kodun bir adim kisasi: (ilk harf haric) SON sesli harf duser; sesli kalmadiysa son karakter. dolu: kullanilmis
    kodlar (cakisirsa bir adim daha). Iki karakterin altina inmez (None)."""
    aday = kod
    while True:
        i = max([j for j in range(1, len(aday)) if aday[j] in _SESLI] or [0])
        aday = (aday[:i] + aday[i + 1:]) if i else aday[:-1]
        if len(aday) < 2:
            return None
        if aday not in dolu:
            return aday


def adlari_sigdir(adim):
    """En uzun ad D.AD_EN_UZUN'u (30; Oracle) asiyorsa EN UZUN parcayi adim adim kisaltir: dilim kodu, olcu kolonunun
    kodu, on ek. Tarifi YERINDE degistirir; "kisaltilan": [{"ne": "dilim" | "kolon" | "on_ek", "eski", "yeni"}]."""
    t = adim["tarif"]
    ilk = {}                    # (ne, nesne kimligi) -> ilk kod
    bitti = set()
    while _en_uzun_ad(adim) > D.AD_EN_UZUN:
        adaylar = [("dilim", id(d), d["kod"], d) for b in t["boyutlar"] for d in b["dilimler"]] \
            + [("kolon", k, v, None) for k, v in t["kolon_kod"].items()] + [("on_ek", "", t["on_ek"], None)]
        adaylar = [a for a in adaylar if (a[0], a[1]) not in bitti and len(a[2]) > 2]
        if not adaylar:
            break               # daha kisaltilacak parca yok: ad sondan kesilir (_sigdir)
        ne, kimlik, kod, nesne = max(adaylar, key=lambda a: (len(a[2]), {"dilim": 2, "kolon": 1, "on_ek": 0}[a[0]]))
        dolu = set(d["kod"] for b in t["boyutlar"] for d in b["dilimler"]) if ne == "dilim" else set(t["kolon_kod"].values()) if ne == "kolon" else set()
        yeni = _kisalt(kod, dolu - {kod})
        if not yeni:
            bitti.add((ne, kimlik))
            continue
        ilk.setdefault((ne, kimlik), kod)
        if ne == "dilim":
            nesne["kod"] = yeni
        elif ne == "kolon":
            t["kolon_kod"][kimlik] = yeni
        else:
            t["on_ek"] = yeni
    simdi = dict([(("dilim", id(d)), d["kod"]) for b in t["boyutlar"] for d in b["dilimler"]]
                 + [(("kolon", k), v) for k, v in t["kolon_kod"].items()] + [(("on_ek", ""), t["on_ek"])])
    t["kisaltilan"] = [{"ne": ne, "eski": eski, "yeni": simdi[(ne, kimlik)]} for (ne, kimlik), eski in ilk.items()]
    return adim


# ===========================================================================
# SQL
# ===========================================================================
def _saat_sql(kolon, vt):
    if vt == "Oracle":
        return "TO_NUMBER(TO_CHAR(%s, 'HH24'))" % kolon
    if vt in D._UST:
        return "DATEPART(HOUR, %s)" % kolon
    if vt == "Spark":
        return "HOUR(%s)" % kolon
    return "EXTRACT(HOUR FROM %s)" % kolon


def _yardimcilar(adim):
    """Ic sorguda hesaplanacak yardimci kolonlar: {"fark": bool, "gun_no": bool}."""
    tarif, z = adim["tarif"], adim.get("zaman")
    gunlu = bool(z) and z["bicim"] in D.GUN_BICIMLERI
    islevler = [o["islev"] for o in _olculer(adim)]
    saatli = gunlu and z["bicim"] == "tarih"          # olay ani saniyesiyle bilinir
    son_islem = gunlu and bool(tarif.get("son_islem"))
    fark = gunlu and (bool(z.get("gun_pencereler")) or bool(tarif["araliklar"]) or bool(z.get("gecmis")) or any(i in ("son", "ilk") for i in islevler) or ("sonuncu" in islevler and not saatli) or son_islem)
    gun_no = gunlu and (any(b["tur"] in ("haftasonu", "takvim") for b in tarif["boyutlar"]) or "gun" in islevler or "hafta" in islevler or any(i in GN_ISLEVLER for i in islevler))
    sn = bool(z) and (bool(z.get("saat_pencereler")) or ("sonuncu" in islevler and saatli))
    return {"fark": bool(fark), "gun_no": bool(gun_no), "ay_no": bool(z) and "ay" in islevler, "sn": bool(sn)}


def _yenilik_kolonu(adim):
    """«sonuncu» olcusunde islemin YENILIGINI olcen yardimci kolon: saat tasiyan tarihte saniye farki, degilse gun farki."""
    return D.SN_FARK_KOLONU if adim["zaman"]["bicim"] == "tarih" else D.GUN_FARK_KOLONU


def _saat_kolonlari(adim):
    saatler = []
    for b in adim["tarif"]["boyutlar"]:
        if b["tur"] == "saat" and b["kolon"] not in saatler:
            saatler.append(b["kolon"])
    return saatler


def _saat_adi(adim, kolon):
    i = _saat_kolonlari(adim).index(kolon)
    return SAAT_KOLONU if i == 0 else "%s%d" % (SAAT_KOLONU, i + 1)


def _bayrak_adi(dilim):
    return BAYRAK_ON_EKI + dilim["kod"]


def _mt_kolonlari(adim):
    """Metin olcusu istenen kolonlar (sirayla, tekrarsiz)."""
    return list(dict.fromkeys(o["kolon"] for o in _olculer(adim) if o["islev"] in MT_ISLEVLER))


def _mt_adi(adim, kolon, on_ek=MT_KOLONU):
    return "%s%d" % (on_ek, _mt_kolonlari(adim).index(kolon) + 1)


def _sade_sql(kolon):
    """Metnin sade hali: buyuk harf, Turkce harfler sade (i / ı / İ ayrimi ve UPPER'in yerel ayari sonucu degistirmez),
    noktalama bosluk."""
    return "TRANSLATE(UPPER(%s), '%s', '%s')" % (kolon, TR_BUYUK[0] + NOKTALAMA, TR_BUYUK[1] + " " * len(NOKTALAMA))


def _metin_sql(kolon, vt):
    """Metnin ARANAN hali: sade hali, basinda ve sonunda birer boslukla, sozcuklerin arasinda TEK boslukla. Sozcuk
    «% SOZCUK%» ile aranir: sozcugun BASINDAN eslesir («KIRA», «KIRASI» ve «KIRADAN»i bulur; «UKIRA»yi bulmaz).
    Art arda bosluklar teke iner (yalniz REPLACE ile; «*» noktalama listesinde oldugu icin sade metinde hic gecmez):
    cok sozcuklu aranan (MAL BEDELI) arada iki bosluk ya da noktalama olsa da bulunur. Spark'ta sekme, satir sonu ve oteki
    bosluk karakterleri de bosluk sayilir (sozcuk sayimi metin_tema ile AYNI kural: ekranda gorulen sayi ile degisken tutar)."""
    bos = BOSLUKLAR if vt == "Spark" else ""
    sade = "TRANSLATE(UPPER(%s), '%s', '%s')" % (kolon, TR_BUYUK[0] + NOKTALAMA + bos, TR_BUYUK[1] + " " * (len(NOKTALAMA) + len(bos)))
    return "REPLACE(REPLACE(REPLACE(CONCAT(CONCAT(' ', %s), ' '), ' ', ' *'), '* ', ''), '*', '')" % sade


HARIC_EN_COK = 60
TARAF_YONU = {"alici": "giden", "gonderen": "gelen"}       # boyutun anlattigi taraf -> o tarafin KARSI TARAF oldugu yon


def _haric_metni(dilim):
    return (" (%s sayılmaz)" % ", ".join(dilim["haric"])) if dilim.get("haric") else ""


def _icerir_kosul(metin, dilim):
    """Konu diliminin kosulu: metinde konunun sozcuklerinden biriyle BASLAYAN bir sozcuk var. HARIC sozcukler (tam sozcuk)
    aramadan once metinden cikarilir. Yalniz REPLACE kullanilir (her veritabaninda ayni sonuc): once her bosluk IKI bosluk
    yapilir, sonra « SOZCUK » silinir. Boylece art arda gelen ayni sozcuklerin hepsi cikar ve kalan her sozcugun onunde yine
    bosluk kalir. Cok sozcuklu aranan (MAL BEDELI) iki boslukla aranir. pandas yolu (_Hesap.dilim) ve metin_tema.kapsam ayni
    kurali uygular."""
    if not dilim.get("haric"):
        return " OR ".join("%s LIKE '%% %s%%'" % (metin, s) for s in dilim["sozcukler"])
    m = "REPLACE(%s, ' ', '  ')" % metin
    for w in dilim["haric"]:
        m = "REPLACE(%s, ' %s ', '')" % (m, w)
    return " OR ".join("%s LIKE '%% %s%%'" % (m, s.replace(" ", "  ")) for s in dilim["sozcukler"])


def haricsiz_seri(aranan, haric):
    """_icerir_kosul'un pandas karsiligi: aranan (basinda ve sonunda bosluk olan sade metin serisi) -> haric sozcukleri
    cikarilmis, bosluklari ikilenmis seri. Sozcuk « S» ile, cok sozcuklu aranan iki boslukla aranir."""
    m = aranan.str.replace(" ", "  ", regex=False)
    for w in haric:
        m = m.str.replace(" %s " % w, "", regex=False)
    return m


def _uzunluk(ifade_, vt):
    return ("LEN(%s)" if vt in D._UST else "LENGTH(%s)") % ifade_


def _son_sozcuk_sql(kolon, vt):
    """Metnin (sade halinin) SON SOZCUGU: ad soyad kolonunda soyad."""
    m = "TRIM(%s)" % _sade_sql(kolon)
    if vt == "Oracle":
        return "REGEXP_SUBSTR(%s, '[^ ]+$')" % m
    if vt == "Spark":
        return "REGEXP_EXTRACT(%s, '([^ ]+)$', 1)" % m
    if vt in D._UST:
        return "RIGHT(%s, CHARINDEX(' ', REVERSE(%s) + ' ') - 1)" % (m, m)
    return "SUBSTRING(%s FROM '[^ ]+$')" % m


def _soyad_kosulu(dilim, vt):
    """Iki ad kolonunun son sozcugu AYNI / FARKLI (ikisi de dolu, tek harf degil, kurum soneki degil)."""
    a, b = _son_sozcuk_sql("K.%s" % D._guvenli(dilim["kolon"]), vt), _son_sozcuk_sql("K.%s" % D._guvenli(dilim["kolon2"]), vt)
    kurum = ", ".join("'%s'" % k for k in KURUM_SONEKLERI)
    return "%s %s %s AND %s > 1 AND %s > 1 AND %s NOT IN (%s) AND %s NOT IN (%s)" % (
        a, "=" if dilim["ayni"] else "<>", b, _uzunluk(a, vt), _uzunluk(b, vt), a, kurum, b, kurum)


def _bos_sql(k, kolon, vt):
    """Kolonun YER TUTUCU olmadigi kosulu ("" = yer tutucu tanimli degil)."""
    for b in k.get("bos") or []:
        if b["kolon"] == kolon:
            return "K.%s NOT IN (%s)" % (D._guvenli(kolon), ", ".join(D._sql_deger(v, b["tip"], vt) for v in b["degerler"]))
    return ""


def _dolu_deger_sql(k, kolon, vt):
    """Kolonun degeri; yer tutucu ise bos."""
    kosul = _bos_sql(k, kolon, vt)
    return ("CASE WHEN %s THEN K.%s END" % (kosul, D._guvenli(kolon))) if kosul else "K.%s" % D._guvenli(kolon)


def _karsi_sql(adim, vt=None):
    """[(yardimci kolon, SQL ifadesi)]: karsi taraf (AMP_KARSI) ve yon (AMP_YON: 1 giden, 2 gelen, 3 kendi hesaplari arasi).
    Karsi tarafi bos / yer tutucu olan ve kimligin kendisi olan satirda AMP_KARSI bostur (karsi taraf sayilmaz)."""
    k = adim["tarif"].get("karsi")
    if not k:
        return []
    g = lambda ad: "K.%s" % D._guvenli(ad)          # noqa: E731
    if k.get("kolon"):
        return [(KARSI_KOLONU, _dolu_deger_sql(k, k["kolon"], vt))]
    G, L, A = g(k["gonderen"]), g(k["alici"]), g(k["kimlik"])
    gd, ld = _dolu_deger_sql(k, k.get("gonderen_anahtar") or k["gonderen"], vt), _dolu_deger_sql(k, k.get("alici_anahtar") or k["alici"], vt)
    if "kendi" in k:
        # KENDI: kimlik hem gonderen hem alici, ya da «ayni kisi» ciftlerinden biri esit (ikisi de dolu, yer tutucu degil)
        kendi = ["(%s = %s AND %s = %s)" % (G, A, L, A)]
        for x, y in k["kendi"]:
            kendi.append("(%s)" % " AND ".join(p for p in ("%s = %s" % (g(x), g(y)), _bos_sql(k, x, vt), _bos_sql(k, y, vt)) if p))
        kendi = " OR ".join(kendi)
        return [(KARSI_KOLONU, "CASE WHEN %s THEN NULL WHEN %s = %s THEN %s WHEN %s = %s THEN %s END" % (kendi, G, A, ld, L, A, gd)),
                (YON_KOLONU, "CASE WHEN %s THEN 3 WHEN %s = %s THEN 1 WHEN %s = %s THEN 2 END" % (kendi, G, A, L, A))]
    gdn = "%s = %s AND %s <> %s" % (G, A, L, A)
    gln = "%s = %s AND %s <> %s" % (L, A, G, A)
    return [(KARSI_KOLONU, "CASE WHEN %s THEN %s WHEN %s THEN %s END" % (gdn, ld, gln, gd)),
            (YON_KOLONU, "CASE WHEN %s THEN 1 WHEN %s THEN 2 END" % (gdn, gln))]


def _ara_sql(adim, o, vt):
    """Kimlik x karsi taraf duzeyindeki ara degerin SQL ifadesi (pencere isleviyle; satir duzeyinde kalir, ikinci
    asamada kimlik basina toplanir). Ayni kimlik ve ayni karsi tarafin satirlari tek bolmedir."""
    if o["islev"] == "sonuncu":         # kimligin, kosulu saglayan ve degeri dolu EN YENI isleminin farki (en kucuk fark)
        kosul = " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], o["p"], vt), "K.%s IS NOT NULL" % D._guvenli(o["kolon"]),
                                         "K.%s >= %d" % (_yenilik_kolonu(adim), 0 if o["p"] else 1)) if x)
        return "MIN(CASE WHEN %s THEN K.%s END) OVER (PARTITION BY %s)" % (kosul, _yenilik_kolonu(adim), ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]))
    if o["islev"] in GN_ISLEVLER:       # kimlik x GUN duzeyi: o gunun (suzgeci saglayan) islem sayisi / toplami; pencere ikinci asamada
        kosul = " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], None, vt), "K.%s IS NOT NULL" % GUN_NO_KOLONU) if x)
        bolme = "OVER (PARTITION BY %s, K.%s)" % (", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]), GUN_NO_KOLONU)
        if o["islev"] == "gn_cift":     # o gun hem giden (1) hem gelen (2) islem var mi: 2 = ikisi de var
            return "(%s + %s)" % tuple("MAX(CASE WHEN %s AND K.%s = %d THEN 1 ELSE 0 END) %s" % (kosul, YON_KOLONU, y, bolme) for y in (1, 2))
        if o["islev"] in ("gn_bos", "gn_kis"):      # bu gun - kosulu saglayan ONCEKI islem gunu (gun sirasina gore; ayni gunun satirlari ayni degeri alir)
            return "(K.%s - MAX(CASE WHEN %s THEN K.%s END) OVER (PARTITION BY %s ORDER BY K.%s RANGE BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING))" % (
                GUN_NO_KOLONU, kosul, GUN_NO_KOLONU, ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]), GUN_NO_KOLONU)
        if o["islev"] == "gn_top":
            return "COALESCE(SUM(CASE WHEN %s THEN K.%s END) %s, 0)" % (kosul, D._guvenli(o["kolon"]), bolme)
        return "SUM(CASE WHEN %s THEN 1 ELSE 0 END) %s" % (kosul, bolme)
    if o["islev"] in MT_ARA:            # kimlik x ACIKLAMA duzeyi: o aciklamanin (kosulu saglayan satirlarda) kac kez gectigi
        return "SUM(CASE WHEN %s THEN 1 ELSE 0 END) OVER (PARTITION BY %s, K.%s)" % (_mt_kosul(adim, o, vt), ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]), _mt_adi(adim, o["kolon"]))
    if o["islev"] in VR_ISLEVLER and VR_ARA[o["islev"]] != "TA":       # VARLIK olculeri: kimlik x <kolon> DEGERI duzeyi
        bolme = "OVER (PARTITION BY %s, K.%s)" % (", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]), D._guvenli(o["kolon"]))
        if o["islev"] == "vr_yeni":     # o degerin referanstan onceki EN ESKI gorulusunun gun farki (suzgec ve pencere yok)
            return "MAX(CASE WHEN K.%s IS NOT NULL AND K.%s >= %d THEN K.%s END) %s" % (D._guvenli(o["kolon"]), D.GUN_FARK_KOLONU, _gun_bas(adim), D.GUN_FARK_KOLONU, bolme)
        if o["islev"] == "vr_ortak":    # o deger iki dilimin KACINDA goruluyor (2 = ikisinde de)
            return "(%s)" % " + ".join("MAX(CASE WHEN %s THEN 1 ELSE 0 END) %s" % (k_, bolme) for k_ in _ortak_kosullari(adim, o, vt))
        return "COALESCE(SUM(CASE WHEN %s THEN K.%s END) %s, 0)" % (_tk_kosul(adim, o, vt), D._guvenli(adim["tarif"]["varlik_tutar"]), bolme)
    if o["islev"] in TK_ISLEVLER or o["islev"] in VR_ISLEVLER:       # kimlik x <kolon> DEGERI duzeyi: o degerin (kosulu saglayan satirlarda) kac kez gectigi
        return "SUM(CASE WHEN %s THEN 1 ELSE 0 END) OVER (PARTITION BY %s, K.%s)" % (_tk_kosul(adim, o, vt), ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]), D._guvenli(o["kolon"]))
    kosul = " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], o["p"], vt), "K.%s IS NOT NULL" % KARSI_KOLONU) if x)
    bolme = "OVER (PARTITION BY %s, K.%s)" % (", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]), KARSI_KOLONU)
    if o["islev"] in KT_YENI:         # o karsi tarafla referanstan onceki EN ESKI islemin gun farki (suzgec ve pencere yok)
        return "MAX(CASE WHEN K.%s IS NOT NULL AND K.%s >= %d THEN K.%s END) %s" % (KARSI_KOLONU, D.GUN_FARK_KOLONU, _gun_bas(adim), D.GUN_FARK_KOLONU, bolme)
    if o["islev"] in KT_TOPLAMLI:
        return "COALESCE(SUM(CASE WHEN %s THEN K.%s END) %s, 0)" % (kosul, D._guvenli(o["kolon"]), bolme)
    if o["islev"] == "kt_karsi":
        return "(%s + %s)" % tuple("MAX(CASE WHEN %s AND K.%s = %d THEN 1 ELSE 0 END) %s" % (kosul, YON_KOLONU, y, bolme) for y in (1, 2))
    return "SUM(CASE WHEN %s THEN 1 ELSE 0 END) %s" % (kosul, bolme)


def _tk_kosul(adim, o, vt):
    """Tekrar olculerinin satir kosulu: suzgec + pencere + <kolon> dolu."""
    return " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], o["p"], vt), "K.%s IS NOT NULL" % D._guvenli(o["kolon"])) if x)


def _ortak_kosullari(adim, o, vt):
    """«Hem A hem B» olcusunun iki dilimi icin satir kosullari: pencere + dilim + <kolon> dolu."""
    dolu = "K.%s IS NOT NULL" % D._guvenli(o["kolon"])
    pen = _pencere_sql(adim, o["p"], vt) if o["p"] else ""
    return [" AND ".join(x for x in (pen, _dilim_sql(adim, b, d, vt), dolu) if x) for b, d in o["dilimler"]]


def _ortak_kosul(adim, o, vt):
    """«Hem A hem B» olcusunun sayilan satirlari: pencere + (A ya da B) + <kolon> dolu."""
    dolu = "K.%s IS NOT NULL" % D._guvenli(o["kolon"])
    pen = _pencere_sql(adim, o["p"], vt) if o["p"] else ""
    return " AND ".join(x for x in (pen, "(%s)" % " OR ".join("(%s)" % _dilim_sql(adim, b, d, vt) for b, d in o["dilimler"]), dolu) if x)


def _adet_arasi(adim, o, vt):
    """Spark'ta FARKLI DEGER SAYAN olculerin kullandigi «bu satirin degeri, bu kosulda kac satirda geciyor» ara ifadesi
    (neden: _kt_sayim_sql). Gerekmiyorsa ""."""
    if o["islev"] in KT_SAYIM:
        return _kt_adet_arasi(adim, o, vt)
    if o["islev"] == "vr_yeni":
        return _ara_sql(adim, dict(o, islev="vr_tekrar"), vt)
    if o["islev"] == "vr_ortak":
        return "SUM(CASE WHEN %s THEN 1 ELSE 0 END) OVER (PARTITION BY %s, K.%s)" % (
            _ortak_kosul(adim, o, vt), ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]), D._guvenli(o["kolon"]))
    return ""


def _vr_ifade(adim, o, vt, adet=""):
    """Varlik olcusunun ikinci asama (kimlik basina) ifadesi. adet: Spark'ta farkli deger sayimi icin ara kolonun adi."""
    islev, c = o["islev"], "K.%s" % D._guvenli(o["kolon"])
    say = lambda kosul_, adet_: _kt_sayim_sql(kosul_, "K.%s" % adet_) if adet_ else "COUNT(DISTINCT CASE WHEN %s THEN %s END)" % (kosul_, c)       # noqa: E731
    if islev == "vr_ortak":
        return say("%s AND K.%s = 2" % (_ortak_kosul(adim, o, vt), o["ara"]), adet)
    kosul = _tk_kosul(adim, o, vt)
    if islev == "vr_say":               # (ara: satirin degerinin bu kosuldaki satir sayisi; Spark'ta sayimin adedi de odur)
        return say(kosul, o["ara"] if vt == "Spark" else "")
    if islev == "vr_tekrar":
        return say("%s AND K.%s >= 2" % (kosul, o["ara"]), o["ara"] if vt == "Spark" else "")
    if islev == "vr_yeni":              # ilk gorulusu pencerenin icinde: en eski gorulusun farki pencerenin ust sinirini asmiyor
        return say("%s AND K.%s <= %d" % (kosul, o["ara"], o["p"]["bit"]), adet)
    if islev == "vr_top":
        return "COALESCE(MAX(CASE WHEN %s THEN K.%s END), 0)" % (kosul, o["ara"])
    if islev in ("vr_hhi", "vr_ent"):   # (karsi taraf yogunlasmasi ile ayni hesap: bkz. _kt_ifade)
        n = _ondalik("SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % kosul, vt)
        if islev == "vr_hhi":
            return "CASE WHEN %s > 0 THEN %s / (%s * %s) END" % (n, _ondalik("SUM(CASE WHEN %s THEN K.%s END)" % (kosul, o["ara"]), vt), n, n)
        ln = "LOG" if vt in D._UST else "LN"
        return "CASE WHEN %s > 0 THEN %s(%s) - SUM(CASE WHEN %s THEN %s(K.%s) END) / %s END" % (n, ln, n, kosul, ln, o["ara"], n)
    tutar = "K.%s" % D._guvenli(adim["tarif"]["varlik_tutar"])         # vr_hhit
    t = _ondalik("SUM(CASE WHEN %s THEN %s END)" % (kosul, tutar), vt)
    return "CASE WHEN %s > 0 THEN SUM(CASE WHEN %s THEN %s * %s END) / (%s * %s) END" % (t, kosul, _ondalik(tutar, vt), _ondalik("K.%s" % o["ara"], vt), t, t)


def _mt_kosul(adim, o, vt):
    """Metin olculerinin satir kosulu: suzgec + pencere + aciklama yazilmis (sade hali bos degil)."""
    return " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], o["p"], vt), "K.%s IS NOT NULL" % _mt_adi(adim, o["kolon"])) if x)


def _ara2_sql(adim, o, vt):
    """IKINCI ara deger (ara degerlerin USTUNDE, ayri bir ic sorguda): kimligin en cok tekrar eden degerinin tekrar sayisi."""
    return "MAX(CASE WHEN %s THEN K.%s END) OVER (PARTITION BY %s)" % (_tk_kosul(adim, o, vt), o["ara"], ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]))


def _sira_adi(secim):
    """SON N ISLEM penceresinin SIRA kolonu: her suzgec secimi icin ayri (son 5 islem ile son 5 GIDEN islem farkli satirlardir)."""
    return SIRA_ON_EKI + "".join("_" + d["kod"] for _b, d in secim)


def _sira_saat_kolonu(adim):
    """Son N islem siralamasinda GUN ICI sirayi veren kolon: tarifin saat kolonu, yoksa (Tarih bicimindeyse) olay tarihi; yoksa ""."""
    z = adim["zaman"]
    return (adim["tarif"].get("son_islem") or {}).get("saat_kolon") or (z["kolon"] if z["bicim"] == "tarih" else "")


def _sira_anahtari_sql(adim, vt):
    """Islemin ESKILIGI (kucuk = yeni): gun farki x 86400 - gun ici saniye (saati okunamayan satir gunun basi sayilir)."""
    sk = _sira_saat_kolonu(adim)
    if not sk:
        return "K.%s" % D.GUN_FARK_KOLONU
    return "(%s * 86400 - COALESCE(%s, 0))" % (D._genis_sayi("K.%s" % D.GUN_FARK_KOLONU, vt), D._gun_ici_sn_sql("K.%s" % D._guvenli(sk), vt))


def _sira_sql(adim, secim, vt):
    """Satirin, kimligin SUZGECI saglayan ve referanstan onceki islemleri icindeki YENILIK sirasi (1 = en yeni; ayni andaki
    islemler ayni sira). Suzgeci saglamayan ya da referanstan once olmayan satirda BOS."""
    uygun = " AND ".join([_dilim_sql(adim, b, d, vt) for b, d in secim] + ["K.%s >= %d" % (D.GUN_FARK_KOLONU, _gun_bas(adim))])
    return "CASE WHEN %s THEN RANK() OVER (PARTITION BY %s, CASE WHEN %s THEN 1 ELSE 0 END ORDER BY %s) END" % (
        uygun, ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]), uygun, _sira_anahtari_sql(adim, vt))


def _kt_adet_arasi(adim, o, vt):
    """Kosulu saglayan satirlarin, AYNI kimlik ve AYNI karsi tarafla kac tane oldugu (pencere isleviyle; _ara_sql'in adet hali)."""
    return _ara_sql(adim, dict(o, islev="kt_enb"), vt)


def _kt_sayim_sql(kosul, adet):
    """KARSI TARAF SAYISI, farkli sayimi olmadan (yalniz Spark; neden: _farkli_sql). Her satir, karsi tarafinin o kosuldaki
    satir sayisinin tersi kadar sayilir: bir karsi tarafin satirlari toplaminda 1 eder. Kayan nokta artigi yuvarlanir."""
    return "CAST(COALESCE(ROUND(SUM(CASE WHEN %s THEN 1.0D / %s END)), 0) AS BIGINT)" % (kosul, adet)


def _kt_ifade(adim, o, vt, adet=""):
    """Karsi taraf olcusunun ikinci asama (kimlik basina) ifadesi. adet: Spark'ta sayim olculeri icin «ayni kimlik ve ayni
    karsi tarafla, bu kosulda kac islem var» ara kolonunun adi (sql() verir)."""
    kosul = " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], o["p"], vt), "K.%s IS NOT NULL" % KARSI_KOLONU) if x)
    islev = o["islev"]
    if adet and islev == "kt_say":
        return _kt_sayim_sql(kosul, "K.%s" % adet)
    if adet and islev == "kt_tekrar":
        return _kt_sayim_sql("%s AND K.%s >= 2" % (kosul, adet), "K.%s" % adet)
    if adet and islev == "kt_karsi":
        return _kt_sayim_sql("%s AND K.%s = 2" % (kosul, o["ara"]), "K.%s" % adet)
    if islev == "kt_yeni_top":          # yeni karsi taraflarla (ilk islemi pencerenin icinde) yapilan islemlerin toplami
        return "COALESCE(SUM(CASE WHEN %s AND K.%s <= %d THEN K.%s END), 0)" % (kosul, o["ara"], o["p"]["bit"], D._guvenli(o["kolon"]))
    if islev == "kt_yeni":              # ilk islemi pencerenin icinde: en eski islemin farki pencerenin ust sinirini asmiyor
        yeni = "%s AND K.%s <= %d" % (kosul, o["ara"], o["p"]["bit"])
        return _kt_sayim_sql(yeni, "K.%s" % adet) if adet else "COUNT(DISTINCT CASE WHEN %s THEN K.%s END)" % (yeni, KARSI_KOLONU)
    if islev == "kt_say":
        return "COUNT(DISTINCT CASE WHEN %s THEN K.%s END)" % (kosul, KARSI_KOLONU)
    if islev in ("kt_enb", "kt_top"):
        return "COALESCE(MAX(CASE WHEN %s THEN K.%s END), 0)" % (kosul, o["ara"])
    if islev in ("kt_hhi", "kt_ent"):
        # n: karsi tarafi belli islem sayisi; ara: satirin karsi tarafiyla yapilan islem sayisi (kimlik x karsi taraf).
        # Paylarin kareleri toplami = SUM(ara) / n^2 (her karsi tarafin ara degeri kendi satir sayisi kadar toplanir);
        # entropi = LN(n) - SUM(LN(ara)) / n.
        n = _ondalik("SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % kosul, vt)
        if islev == "kt_hhi":
            return "CASE WHEN %s > 0 THEN %s / (%s * %s) END" % (n, _ondalik("SUM(CASE WHEN %s THEN K.%s END)" % (kosul, o["ara"]), vt), n, n)
        ln = "LOG" if vt in D._UST else "LN"
        return "CASE WHEN %s > 0 THEN %s(%s) - SUM(CASE WHEN %s THEN %s(K.%s) END) / %s END" % (n, ln, n, kosul, ln, o["ara"], n)
    if islev == "kt_hhit":
        c = "K.%s" % D._guvenli(o["kolon"])
        t = _ondalik("SUM(CASE WHEN %s THEN %s END)" % (kosul, c), vt)
        return "CASE WHEN %s > 0 THEN SUM(CASE WHEN %s THEN %s * %s END) / (%s * %s) END" % (t, kosul, _ondalik(c, vt), _ondalik("K.%s" % o["ara"], vt), t, t)
    if islev == "kt_entt":
        # T: toplam; ara: satirin karsi tarafinin toplami. Entropi = LN(T) - SUM(deger * LN(ara)) / T (her karsi tarafin
        # ara * LN(ara) degeri, satirlarinin degerleri toplanarak elde edilir). Toplami arti olmayan karsi taraf girmez.
        c = "K.%s" % D._guvenli(o["kolon"])
        t = _ondalik("SUM(CASE WHEN %s THEN %s END)" % (kosul, c), vt)
        ln = "LOG" if vt in D._UST else "LN"
        return "CASE WHEN %s > 0 THEN %s(%s) - SUM(CASE WHEN %s AND K.%s > 0 THEN %s * %s(%s) END) / %s END" % (
            t, ln, t, kosul, o["ara"], _ondalik(c, vt), ln, _ondalik("K.%s" % o["ara"], vt), t)
    return "COUNT(DISTINCT CASE WHEN %s AND K.%s %s THEN K.%s END)" % (kosul, o["ara"], ">= 2" if islev == "kt_tekrar" else "= 2", KARSI_KOLONU)


def _kaynak_sql(adim, kaynak_sql, vt):
    y, z, ek = _yardimcilar(adim), adim.get("zaman"), []
    if y["fark"]:
        ek.append("%s AS %s" % (D._gun_fark_sql(adim, vt), D.GUN_FARK_KOLONU))
    if y["sn"]:
        ek.append("%s AS %s" % (D._sn_fark_sql(adim, vt), D.SN_FARK_KOLONU))
    if y["gun_no"]:
        ek.append("%s AS %s" % (D._gun_sql("K.%s" % D._guvenli(z["kolon"]), z["bicim"], vt), GUN_NO_KOLONU))
    if y["ay_no"]:
        ek.append("%s AS %s" % (D._ay_sql("K.%s" % D._guvenli(z["kolon"]), z["bicim"], vt), AY_NO_KOLONU))
    for k in _saat_kolonlari(adim):
        ek.append("%s AS %s" % (_saat_sql("K.%s" % D._guvenli(k), vt), _saat_adi(adim, k)))
    ek += ["%s AS %s" % (ifade_, ad) for ad, ifade_ in _karsi_sql(adim, vt)]
    for k in _mt_kolonlari(adim):
        # ACIKLAMANIN SADE HALI (bos ve yalniz bosluk olan aciklamada BOS). Spark'ta metnin kendisi degil 64 bitlik ozeti
        # tasinir: pencere islevi metne gore siralamak yerine sayiya gore siralar (bir kimligin aciklamalari arasinda iki
        # farkli metnin ayni ozeti vermesi pratikte olmaz). «Rakam var» bayragi: rakamlar «*» yapilir («*» sade metinde gecmez).
        m = "TRIM(%s)" % _metin_sql("K.%s" % D._guvenli(k), vt)
        ek.append("CASE WHEN %s > 0 THEN %s END AS %s" % (_uzunluk(m, vt), ("XXHASH64(%s)" % m) if vt == "Spark" else m, _mt_adi(adim, k)))
        ek.append("CASE WHEN TRANSLATE(%s, '0123456789', '**********') LIKE '%%*%%' THEN 1 ELSE 0 END AS %s" % (m, _mt_adi(adim, k, MT_RAKAM_KOLONU)))
    for b in adim["tarif"]["boyutlar"]:
        if b["tur"] == "icerir":
            metin = _metin_sql("K.%s" % D._guvenli(b["kolon"]), vt)
            hepsi = [_icerir_kosul(metin, d) for d in b["dilimler"] if not d.get("diger")]
            for d in b["dilimler"]:
                if d.get("diger"):      # metin dolu VE hicbir konuya girmiyor (her konu kendi haric sozcukleriyle)
                    kosul = "%s > 0 AND NOT (%s)" % (_uzunluk("TRIM(%s)" % metin, vt), " OR ".join(hepsi))
                else:
                    kosul = _icerir_kosul(metin, d)
                ek.append("CASE WHEN %s THEN 1 ELSE 0 END AS %s" % (kosul, _bayrak_adi(d)))
        elif b["tur"] == "soyad":
            for d in b["dilimler"]:
                ek.append("CASE WHEN %s THEN 1 ELSE 0 END AS %s" % (_soyad_kosulu(d, vt), _bayrak_adi(d)))
        elif b["tur"] == "takvim":
            for d in b["dilimler"]:
                ek.append("CASE WHEN %s THEN 1 ELSE 0 END AS %s" % (_takvim_kosulu(adim, d, vt), _bayrak_adi(d)))
    return "(SELECT K.*, %s FROM %s K)" % (", ".join(ek), kaynak_sql) if ek else kaynak_sql


def _ay_gunu_sql(kolon, bicim, vt):
    """Tarihin AYIN KACINCI GUNU oldugu (1 - 31)."""
    if bicim == "tarih":
        return ("DAY(%s)" if vt in D._YIL_AY_GUN else "EXTRACT(DAY FROM %s)") % kolon
    return "(%s - FLOOR(%s / 100) * 100)" % (kolon, kolon)


def _ay_gun_sql(kolon, bicim, vt):
    """Tarihin AY * 100 + GUN degeri (101 - 1231): her yil ayni gune gelen donemler icin."""
    if bicim == "tarih":
        return "(%s * 100 + %s)" % tuple((("%s(%%s)" % ad) if vt in D._YIL_AY_GUN else ("EXTRACT(%s FROM %%s)" % ad)) % kolon for ad in ("MONTH", "DAY"))
    return "(%s - FLOOR(%s / 10000) * 10000)" % (kolon, kolon)


def _in_sql(ifade, sayilar):
    """ifade IN (sayilar): uzun liste IN_PARCA'lik parcalara bolunup OR ile baglanir."""
    sayilar = list(sayilar)
    parcalar = ["%s IN (%s)" % (ifade, ", ".join(str(n) for n in sayilar[i:i + IN_PARCA])) for i in range(0, len(sayilar), IN_PARCA)]
    return parcalar[0] if len(parcalar) == 1 else "(%s)" % " OR ".join(parcalar)


def _takvim_kosulu(adim, dilim, vt):
    """Takvim diliminin satir kosulu (ic sorguda, olay tarihi kolonundan)."""
    z, ad = adim["zaman"], dilim["ad"]
    kolon = "K.%s" % D._guvenli(z["kolon"])
    if ad in TAKVIM_AY_GUNU:
        return "%s BETWEEN %d AND %d" % ((_ay_gunu_sql(kolon, z["bicim"], vt),) + TAKVIM_AY_GUNU[ad])
    if ad in TAKVIM_AY_GUN:
        ag = _ay_gun_sql(kolon, z["bicim"], vt)
        parcalar = ["%s BETWEEN %d AND %d" % (ag, a, b) if a != b else "%s = %d" % (ag, a) for a, b in TAKVIM_AY_GUN[ad]]
        return parcalar[0] if len(parcalar) == 1 else "(%s)" % " OR ".join(parcalar)
    gun = D._gun_sql(kolon, z["bicim"], vt)
    if ad == "is_disi":
        return "((%s - 7 * FLOOR(%s / 7)) >= 5 OR %s)" % (gun, gun, _in_sql(gun, takvim_tr.tatil_numaralari()))
    if ad in TAKVIM_LISTELI:
        return _in_sql(gun, takvim_tr.gun_numaralari(ad))
    return "(%s - 7 * FLOOR(%s / 7)) = %d" % (gun, gun, TAKVIM_HAFTA.index(ad))


def yardimci_tanimlari(adim):
    """{yardimci kolonun adi: sozluge yazilacak tanimi}."""
    z = adim.get("zaman") or {}
    rt = (z.get("referans") or {}).get("tur")
    ref = (z["referans"]["kolon"] if rt == "kolon" else "kimliğin son işlem günü" if rt == "son_olay" else z["referans"]["tarih"]) if z else ""
    if rt == "kolon" and z["referans"].get("sonu"):
        ref = "%s döneminin bitimi" % ref
    tanim = {D.GUN_FARK_KOLONU: "%s = %s ile %s arasındaki gün farkı (referans - olay)" % (D.GUN_FARK_KOLONU, ref, z.get("kolon")),
             D.SN_FARK_KOLONU: "%s = %s ile %s arasındaki saniye farkı (referans - olay)" % (D.SN_FARK_KOLONU, ref, z.get("kolon")),
             GUN_NO_KOLONU: "%s = %s gününün sıra numarası (7'ye bölümünden kalan 5 cumartesi, 6 pazar)" % (GUN_NO_KOLONU, z.get("kolon")),
             AY_NO_KOLONU: "%s = %s ayının sıra numarası (yıl × 12 + ay)" % (AY_NO_KOLONU, z.get("kolon"))}
    for k in _saat_kolonlari(adim):
        tanim[_saat_adi(adim, k)] = "%s = %s kolonunun saati (0 - 23)" % (_saat_adi(adim, k), k)
    for k in _mt_kolonlari(adim):
        tanim[_mt_adi(adim, k)] = "%s = %s kolonundaki açıklamanın sade hali (büyük harf, noktalama boşluk, tek boşluk; Spark'ta bunun 64 bitlik özeti). Boş açıklamada boş" % (_mt_adi(adim, k), k)
        tanim[_mt_adi(adim, k, MT_RAKAM_KOLONU)] = "%s = %s kolonundaki açıklamada rakam varsa 1, yoksa 0" % (_mt_adi(adim, k, MT_RAKAM_KOLONU), k)
    for o in ozellikler(adim):
        if o["islev"] == "sonuncu" and o["ara"] not in tanim:
            kimde = " ve ".join(_dilim_metni(b, d) for b, d in o["dilimler"])
            kapsam = " ".join(x for x in ((o["p"]["metin"].lower() if o["p"] else ""), (kimde + " satırlarda") if kimde else "") if x) or "referanstan önceki bütün satırlarda"
            tanim[o["ara"]] = "%s = aynı kimliğin, %s %s değeri dolu en yeni işleminin %s değeri" % (o["ara"], kapsam, o["kolon"], _yenilik_kolonu(adim))
    for o in ozellikler(adim):
        if o["islev"] in GN_ISLEVLER and o["ara"] not in tanim:
            kimde = " ve ".join(_dilim_metni(b, d) for b, d in o["dilimler"])
            if o["islev"] in ("gn_bos", "gn_kis"):
                tanim[o["ara"]] = "%s = satırın günü ile aynı kimliğin%s bir önceki işlem günü arasındaki gün sayısı" % (o["ara"], (" " + kimde) if kimde else "")
                continue
            if o["islev"] == "gn_cift":
                tanim[o["ara"]] = "%s = aynı kimliğin aynı gündeki%s yön sayısı (2: o gün hem gönderilmiş hem alınmış)" % (o["ara"], (" " + kimde + " satırlarında") if kimde else " satırlarında")
                continue
            tanim[o["ara"]] = "%s = aynı kimliğin aynı gündeki%s %s" % (o["ara"], (" " + kimde + " satırlarının") if kimde else " satırlarının",
                                                                    ("%s toplamı" % o["kolon"]) if o["islev"] == "gn_top" else "sayısı")
    for o in ozellikler(adim):
        kimde = " ve ".join(_dilim_metni(b, d) for b, d in o["dilimler"])
        if o["islev"] in MT_ARA and o["ara"] not in tanim:
            kapsam = " ".join(x for x in ((o["p"]["metin"].lower() if o["p"] else ""), (kimde + " satırlarda") if kimde else "") if x) or "bütün satırlarda"
            tanim[o["ara"]] = "%s = aynı kimliğin, %s %s açıklaması bu satırdakiyle aynı olan işlem sayısı" % (o["ara"], kapsam, o["kolon"])
        if o["islev"] in VR_ISLEVLER and VR_ARA[o["islev"]] != "TA" and o["ara"] not in tanim:
            kapsam = " ".join(x for x in ((o["p"]["metin"].lower() if o["p"] else ""), (kimde + " satırlarda") if kimde else "") if x) or "bütün satırlarda"
            if o["islev"] == "vr_yeni":
                tanim[o["ara"]] = "%s = aynı kimliğin, %s değeri bu satırdakiyle aynı olan %s en eski işleminin %s değeri" % (
                    o["ara"], o["kolon"], "referans günü dahil" if not _gun_bas(adim) else "referanstan önceki", D.GUN_FARK_KOLONU)
            elif o["islev"] == "vr_ortak":
                tanim[o["ara"]] = "%s = aynı kimliğin, %s%s değeri bu satırdakiyle aynı olan satırlarının %s diliminden kaçında görüldüğü (2: ikisinde de)" % (
                    o["ara"], (o["p"]["metin"].lower() + " ") if o["p"] else "", o["kolon"], " ve ".join("«%s»" % _dilim_metni(b, d) for b, d in o["dilimler"]))
            else:
                tanim[o["ara"]] = "%s = aynı kimliğin, %s %s değeri bu satırdakiyle aynı olan işlemlerinin %s toplamı" % (o["ara"], kapsam, o["kolon"], adim["tarif"]["varlik_tutar"])
        if o["islev"] in TK_ISLEVLER or VR_ARA.get(o["islev"]) == "TA":
            kapsam = " ".join(x for x in ((o["p"]["metin"].lower() if o["p"] else ""), (kimde + " satırlarda") if kimde else "") if x) or "bütün satırlarda"
            if o["ara"] not in tanim:
                tanim[o["ara"]] = "%s = aynı kimliğin, %s %s değeri bu satırdakiyle aynı olan işlem sayısı" % (o["ara"], kapsam, o["kolon"])
            if o.get("ara2") and o["ara2"] not in tanim:
                tanim[o["ara2"]] = "%s = aynı kimliğin %s değerlerinin en büyüğü (en çok tekrar eden değerin tekrar sayısı)" % (o["ara2"], o["ara"])
        if o["p"] and o["p"]["birim"] == "islem" and _sira_adi(o["dilimler"]) not in tanim:
            sk = _sira_saat_kolonu(adim)
            tanim[_sira_adi(o["dilimler"])] = "%s = satırın, aynı kimliğin %s%s işlemleri içindeki yenilik sırası (1: en yeni; önce %s%s, aynı andaki işlemler aynı sıra)" % (
                _sira_adi(o["dilimler"]), "referans günü dahil" if not _gun_bas(adim) else "referanstan önceki", (" " + kimde) if kimde else "", D.GUN_FARK_KOLONU, (", gün içinde %s kolonunun saati" % sk) if sk else "")
    kr = adim["tarif"].get("karsi")
    if kr:
        yer = "; ".join("%s kolonunda %s boş sayılır" % (b["kolon"], ", ".join(b["degerler"])) for b in kr.get("bos") or [])
        tanim[KARSI_KOLONU] = ("%s = %s (karşı taraf)" % (KARSI_KOLONU, kr["kolon"])) if kr.get("kolon") else \
            "%s = karşı taraf: %s = %s ise %s, %s = %s ise %s (karşı tarafı boş ya da kimliğin kendisi olan satırda boş)" % (
                KARSI_KOLONU, kr["gonderen"], kr["kimlik"], kr.get("alici_anahtar") or kr["alici"], kr["alici"], kr["kimlik"], kr.get("gonderen_anahtar") or kr["gonderen"])
        if yer:
            tanim[KARSI_KOLONU] += " (%s)" % yer
        if not kr.get("kolon"):
            tanim[YON_KOLONU] = "%s = işlemin yönü: %s = %s ise 1 (giden), %s = %s ise 2 (gelen)" % (YON_KOLONU, kr["gonderen"], kr["kimlik"], kr["alici"], kr["kimlik"])
            if "kendi" in kr:
                tanim[YON_KOLONU] += "; %s ise 3 (kendi hesapları arası, karşı taraf sayılmaz)" % " ya da ".join(
                    ["kimlik hem gönderen hem alıcı"] + ["%s = %s" % (x, y) for x, y in kr["kendi"]])
        for o in ozellikler(adim):
            if o.get("ara") and o["ara"] not in tanim and o["islev"] != "sonuncu" and o["islev"] not in GN_ISLEVLER and o["islev"] not in TK_ISLEVLER and o["islev"] not in MT_ARA \
                    and o["islev"] not in VR_ISLEVLER:
                kimde = " ve ".join(_dilim_metni(b, d) for b, d in o["dilimler"])
                kapsam = " ".join(x for x in ((o["p"]["metin"].lower() if o["p"] else ""), (kimde + " satırlarda") if kimde else "") if x) or "bütün satırlarda"
                if o["islev"] in KT_YENI:
                    tanim[o["ara"]] = "%s = aynı kimlik ve aynı karşı tarafın %s en eski işleminin %s değeri" % (
                        o["ara"], "referans günü dahil" if not _gun_bas(adim) else "referanstan önceki", D.GUN_FARK_KOLONU)
                    continue
                tanim[o["ara"]] = "%s = aynı kimlik ve aynı karşı tarafın, %s %s" % (o["ara"], kapsam, {
                    "kt_top": "%s toplamı" % o["kolon"], "kt_hhit": "%s toplamı" % o["kolon"], "kt_entt": "%s toplamı" % o["kolon"],
                    "kt_karsi": "yön sayısı (2: hem gönderilmiş hem alınmış)"}.get(o["islev"], "işlem sayısı"))
    for b in adim["tarif"]["boyutlar"]:
        if b["tur"] == "icerir":
            for d in b["dilimler"]:
                tanim[_bayrak_adi(d)] = ("%s = %s dolu ve tanımlı konuların hiçbir sözcüğü geçmiyorsa 1, değilse 0" % (_bayrak_adi(d), b["kolon"])) if d.get("diger") else \
                    "%s = %s içinde %s ile başlayan bir sözcük geçiyorsa 1, değilse 0 (büyük / küçük ve Türkçe harf ayrımı olmadan)%s" % (
                        _bayrak_adi(d), b["kolon"], " ya da ".join(d["sozcukler"]), _haric_metni(d))
        elif b["tur"] == "soyad":
            for d in b["dilimler"]:
                tanim[_bayrak_adi(d)] = "%s = %s ile %s kolonlarının son sözcüğü (soyad) %s ise 1, değilse 0 (ikisi de dolu; kurum adları sayılmaz)" % (
                    _bayrak_adi(d), d["kolon"], d["kolon2"], "aynı" if d["ayni"] else "farklı")
        elif b["tur"] == "takvim":
            for d in b["dilimler"]:
                tanim[_bayrak_adi(d)] = "%s = %s tarihi %s%s ise 1, değilse 0" % (
                    _bayrak_adi(d), z.get("kolon"), TAKVIM_DILIMLERI[d["ad"]][1].replace(" yapılan", ""),
                    (" (takvim: %s)" % takvim_tr.kapsam_metni()) if d["ad"] in TAKVIM_LISTELI else "")
    return tanim


def _dilim_sql(adim, boyut, dilim, vt):
    g = D._guvenli
    if boyut["tur"] == "esit":
        return "K.%s = K.%s" % (g(dilim["kolon"]), g(dilim["kolon2"]))
    if boyut["tur"] == "deger":
        d = [D._sql_deger(v, boyut["tip"], vt) for v in dilim["degerler"]]
        return ("K.%s = %s" % (g(boyut["kolon"]), d[0])) if len(d) == 1 else "K.%s IN (%s)" % (g(boyut["kolon"]), ", ".join(d))
    if boyut["tur"] in ("icerir", "soyad", "takvim"):
        return "K.%s = 1" % _bayrak_adi(dilim)
    if boyut["tur"] == "aralik" and dilim.get("kat") is not None:
        k_, c_ = D._sql_deger(dilim["kat"], "sayı", vt), "K.%s" % g(boyut["kolon"])
        return "%s > 0 AND %s - %s * FLOOR(%s / %s) = 0" % (c_, c_, k_, c_, k_)
    if boyut["tur"] == "aralik":
        return " AND ".join(x for x in (("K.%s >= %s" % (g(boyut["kolon"]), D._sql_deger(dilim["alt"], "sayı", vt))) if dilim["alt"] is not None else "",
                                        ("K.%s < %s" % (g(boyut["kolon"]), D._sql_deger(dilim["ust"], "sayı", vt))) if dilim["ust"] is not None else "") if x)
    if boyut["tur"] == "kiyas":
        return "K.%s %s K.%s" % (g(dilim["kolon"]), dilim["islem"], g(dilim["kolon2"]))
    if boyut["tur"] == "saat":
        return "K.%s BETWEEN %d AND %d" % (_saat_adi(adim, boyut["kolon"]), dilim["bas"], dilim["bit"] - 1)
    if boyut["tur"] == "yon":
        return "K.%s = %d" % (YON_KOLONU, YONLER[dilim["yon"]][0])
    # haftasonu: gun sira numarasinin 7'ye bolumunden kalan 5 (cumartesi) ya da 6 (pazar); MOD yerine FLOOR (her veritabaninda ayni)
    return "(K.%s - 7 * FLOOR(K.%s / 7)) IN (5, 6)" % (GUN_NO_KOLONU, GUN_NO_KOLONU)


def _pencere_sql(adim, p, vt):
    if p["birim"] == "ay":
        return "%s BETWEEN 1 AND %d" % (D._ay_fark_sql(adim, vt), p["bit"])
    if p["birim"] == "saat":
        return "K.%s BETWEEN 1 AND %d" % (D.SN_FARK_KOLONU, p["bit"])
    return "K.%s BETWEEN %d AND %d" % (D.GUN_FARK_KOLONU, p["bas"], p["bit"])


def _ondalik(ifade_, vt):
    """Ortalamasi alinan degeri ondalikli sayiya cevirir (tam sayi ortalamasi olmasin). Spark'ta «* 1.0» sonucu DECIMAL
    yapar (kolon tipi ve duyarlik degisir); orada DOUBLE'a cevrilir. Diger lehcelerde «* 1.0»."""
    return ("CAST(%s AS DOUBLE)" % ifade_) if vt == "Spark" else "%s * 1.0" % ifade_


def _farkli_sql(deger, vt):
    """FARKLI DEGER SAYISI. Spark'ta COUNT(DISTINCT ...) KULLANILMAZ: sorguda birden cok farkli sayimi olunca Spark her biri
    icin satirlari bir kez daha cogaltir (Expand; yuz farkli sayim = yuz kat satir) ve buyuk tabloda is bitmez. Onun yerine
    degerler kumede toplanir ve kumenin buyuklugu alinir (ayni sonuc, tek gecis; bos degerler kumeye girmez)."""
    return ("SIZE(COLLECT_SET(%s))" if vt == "Spark" else "COUNT(DISTINCT %s)") % deger


def _yuzdelik_sql(deger, oran, vt):
    """Degerlerin <oran> yuzdeligi (ara deger DOGRUSAL; bos degerler girmez). Spark: PERCENTILE (kesin hesap). Oracle,
    PostgreSQL gibi: PERCENTILE_CONT ... WITHIN GROUP. SQL Server'da toplama islevi olarak yoktur."""
    if vt == "Spark":
        return "PERCENTILE(%s, %s)" % (deger, repr(oran))
    if vt in D._UST:
        raise AdimHatasi("Ortanca ve yüzdelik ölçüleri bu veri tabanında (%s) hesaplanamıyor: Bu ölçüleri çıkarın." % vt)
    return "PERCENTILE_CONT(%s) WITHIN GROUP (ORDER BY %s)" % (repr(oran), deger)


def _toplama_sql(islev, kolon, kosul, vt=None):
    """Temel toplamanin SQL ifadesi (kosul: satir kosulu ya da "")."""
    c = ("K.%s" % D._guvenli(kolon)) if kolon else ""
    ici = lambda deger: ("CASE WHEN %s THEN %s END" % (kosul, deger)) if kosul else deger
    if islev == "adet":
        return ("SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % kosul) if kosul else "COUNT(*)"
    if islev == "dolu":
        return ("SUM(CASE WHEN %s AND %s IS NOT NULL THEN 1 ELSE 0 END)" % (kosul, c)) if kosul else "COUNT(%s)" % c
    if islev == "toplam":
        return "COALESCE(SUM(%s), 0)" % ici(c)
    if islev == "ortalama":
        return "AVG(%s)" % ici(_ondalik(c, vt))
    if islev == "tekil":
        return _farkli_sql(ici(c), vt)
    if islev == "gun":
        return _farkli_sql(ici("K.%s" % GUN_NO_KOLONU), vt)
    if islev == "hafta":           # (gun numarasi 7'ye bolununce kalan 0 = Pazartesi: bolum, Pazartesi - Pazar haftasinin sira numarasi)
        return _farkli_sql(ici("FLOOR(K.%s / 7)" % GUN_NO_KOLONU), vt)
    if islev == "ay":
        return _farkli_sql(ici("K.%s" % AY_NO_KOLONU), vt)
    if islev in ("son", "ilk"):
        return "%s(%s)" % ("MIN" if islev == "son" else "MAX", ici("K.%s" % D.GUN_FARK_KOLONU))
    if islev == "std":
        return "%s(%s)" % ("STDEV" if vt in D._UST else "STDDEV_SAMP", ici(_ondalik(c, vt)))
    if islev in YUZDELIKLER:
        return _yuzdelik_sql(ici(_ondalik(c, vt)), YUZDELIKLER[islev], vt)
    return "%s(%s)" % ("MIN" if islev == "enk" else "MAX", ici(c))


def _kosul_sql(adim, secim, p, vt):
    if p and p["birim"] == "islem":     # SON N ISLEM: suzgec SIRA kolonunun icindedir (sira yalniz suzgeci saglayan satirda dolu)
        return "K.%s BETWEEN 1 AND %d" % (_sira_adi(secim), p["bit"])
    parca = [_dilim_sql(adim, b, d, vt) for b, d in secim] + ([_pencere_sql(adim, p, vt)] if p else [])
    return " AND ".join(parca)


KT_SAYIM = ("kt_say", "kt_tekrar", "kt_karsi", "kt_yeni")        # farkli karsi taraf SAYAN olculer
KT_ADET_ON_EKI = "AMP_KN_"                            # Spark'ta bu sayimlarin kullandigi adet ara kolonu


def ifade(adim, o, vt, adet=""):
    """Degiskenin SQL ifadesi (AS'siz)."""
    if o["islev"] in KT_ISLEVLER:
        return _kt_ifade(adim, o, vt, adet)
    if o["islev"] in VR_ISLEVLER:
        return _vr_ifade(adim, o, vt, adet)
    if o["islev"] in GN_ISLEVLER:       # gunluk degerlerin (ara kolon) penceredeki en buyugu; islem yoksa 0
        kosul = " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], o["p"], vt), "K.%s IS NOT NULL" % GUN_NO_KOLONU) if x)
        if o["islev"] == "gn_cift":     # hem giden hem gelen islem olan (ara = 2) farkli gun sayisi
            return _farkli_sql("CASE WHEN %s AND K.%s = 2 THEN K.%s END" % (kosul, o["ara"], GUN_NO_KOLONU), vt)
        if o["islev"] in GN_BOS_OLUR:
            return "%s(CASE WHEN %s THEN K.%s END)" % ("MIN" if o["islev"] == "gn_kis" else "MAX", kosul, o["ara"])
        return "COALESCE(MAX(CASE WHEN %s THEN K.%s END), 0)" % (kosul, o["ara"])
    if o["islev"] == "mt_dolu":
        return "SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % _mt_kosul(adim, o, vt)
    if o["islev"] == "mt_tekil":        # farkli aciklama sayisi (Spark'ta farkli sayimi olmadan: bkz. _kt_sayim_sql)
        if vt == "Spark":
            return _kt_sayim_sql(_mt_kosul(adim, o, vt), "K.%s" % o["ara"])
        kosul = _kosul_sql(adim, o["dilimler"], o["p"], vt)
        return "COUNT(DISTINCT %s)" % (("CASE WHEN %s THEN K.%s END" % (kosul, _mt_adi(adim, o["kolon"]))) if kosul else "K.%s" % _mt_adi(adim, o["kolon"]))
    if o["islev"] == "mt_tekrar":       # en cok tekrar eden aciklamanin tekrar sayisi (ara: satirin aciklamasinin tekrar sayisi)
        return "COALESCE(MAX(CASE WHEN %s THEN K.%s END), 0)" % (_mt_kosul(adim, o, vt), o["ara"])
    if o["islev"] == "mt_rakam":
        return "SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], o["p"], vt), "K.%s = 1" % _mt_adi(adim, o["kolon"], MT_RAKAM_KOLONU)) if x)
    if o["islev"] == "tk_enb":          # en cok tekrar eden degerin tekrar sayisi (ara: satirin degerinin tekrar sayisi)
        return "COALESCE(MAX(CASE WHEN %s THEN K.%s END), 0)" % (_tk_kosul(adim, o, vt), o["ara"])
    if o["islev"] == "tk_deger":        # tekrar sayisi kimligin en buyugune (ikinci ara) esit olan deger; esitlikte en buyugu
        return "MAX(CASE WHEN %s AND K.%s = K.%s THEN K.%s END)" % (_tk_kosul(adim, o, vt), o["ara"], o["ara2"], D._guvenli(o["kolon"]))
    if o["islev"] == "sonuncu":         # en yeni islemin degeri: farki, kimligin en kucuk farkina (ara kolon) esit olan satir
        kosul = " AND ".join(x for x in (_kosul_sql(adim, o["dilimler"], o["p"], vt), "K.%s = K.%s" % (_yenilik_kolonu(adim), o["ara"])) if x)
        return "MAX(CASE WHEN %s THEN K.%s END)" % (kosul, D._guvenli(o["kolon"]))
    return _toplama_sql(o["islev"], o["kolon"], _kosul_sql(adim, o["dilimler"], o["p"], vt), vt)


def sql(adim, kaynak_sql, vt, girinti=0):
    """Ozetleme sorgusu. adim["_parca"] = (bas, bit) verilirse yalniz o araliktaki degiskenler (ve onlarin ara kolonlari)
    yazilir: cok degiskenli ozetleme parcalar halinde calistirilip anahtarda birlestirilir (sade_ozet.is_ayari)."""
    bos = "  " * girinti
    secim = ["%s  K.%s" % (bos, D._guvenli(k)) for k in adim["anahtar"]]
    liste, ara, adetler, ara2, sira = ozellikler(adim), {}, {}, {}, {}
    if adim.get("_parca"):
        liste = liste[int(adim["_parca"][0]):int(adim["_parca"][1])]
    for o in liste:
        if o.get("ara") and o["ara"] not in ara:
            ara[o["ara"]] = _ara_sql(adim, o, vt)
        if o.get("ara2") and o["ara2"] not in ara2:
            ara2[o["ara2"]] = _ara2_sql(adim, o, vt)
        if o["p"] and o["p"]["birim"] == "islem":
            sira.setdefault(_sira_adi(o["dilimler"]), _sira_sql(adim, o["dilimler"], vt))
        adet = ""
        ifade_ = _adet_arasi(adim, o, vt) if vt == "Spark" else ""
        if ifade_:                      # (ayni kosulun adet arasi bir kez hesaplanir; varsa mevcut ara kolon kullanilir)
            if ifade_ not in adetler:
                mevcut = [k for k, v in ara.items() if v == ifade_]
                adetler[ifade_] = mevcut[0] if mevcut else "%s%d" % (KT_ADET_ON_EKI, len(adetler) + 1)
                ara.setdefault(adetler[ifade_], ifade_)
            adet = adetler[ifade_]
        secim.append("%s  %s AS %s" % (bos, ifade(adim, o, vt, adet), D._guvenli(o["ad"])))
    ic = _kaynak_sql(adim, kaynak_sql, vt)
    if (ara or sira) and vt == "Spark":
        # TEK KARISTIRMA: satirlar bir kez, ANAHTARA gore dagitilir. Hem pencere islevi (anahtar + karsi taraf) hem kimlik
        # basina toplama ayni dagitimla calisir. Dagitilmazsa Spark once (anahtar, karsi taraf)a gore, sonra yuzlerce
        # kolonlu ara toplamlari anahtara gore bir kez daha karistirir.
        ic = "(SELECT * FROM %s K DISTRIBUTE BY %s)" % (ic, ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]))
    # IC SORGU KATMANLARI (hepsi ayni okumada, pencere isleviyle; en ustte kimlik basina toplama):
    #   1) SIRA: son N islem penceresinin yenilik sirasi (ara degerlerin kosulu bu kolonu kullanabilir, o yuzden altta)
    #   2) ARA : kimlik x karsi taraf / gun / deger duzeyindeki ara degerler
    #   3) ARA2: ara degerlerin kimlik duzeyindeki en buyugu («en cok tekrar eden deger»)
    for katman in (sira, ara, ara2):
        if katman:
            ic = "(SELECT K.*, %s FROM %s K)" % (", ".join("%s AS %s" % (v, k) for k, v in katman.items()), ic)
    return "%sSELECT\n%s\n%sFROM %s K\n%sGROUP BY %s" % (bos, ",\n".join(secim), bos, ic, bos,
                                                        ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]))


def parca_sinirlari(adim, vt, en_cok_degisken, en_cok_karakter):
    """Cok degiskenli ozetlemenin parca sinirlari [(bas, bit)]: parca basina en cok en_cok_degisken degisken VE yaklasik
    en_cok_karakter karakterlik ifade (ara kolonlar dahil). Degisken sayisi tek basina yetmez: karsi taraf ve gunluk
    olculerin ifadeleri uzundur, ayni sayida degisken tasiyan iki parcanin agirligi kat kat farkli olabilir.
    Sinirlar sql(dict(adim, _parca=...)) ile kullanilir. Sigiyorsa tek parca doner."""
    liste, sinirlar, bas, boy, ara = ozellikler(adim), [], 0, 0, set()
    for i, o in enumerate(liste):
        uz = len(ifade(adim, o, vt, KT_ADET_ON_EKI + "000")) + len(o["ad"]) + 8
        ekler = []
        if o.get("ara"):
            ekler.append((o["ara"], None))
        if o.get("ara2"):
            ekler.append((o["ara2"], 2))
        if o["p"] and o["p"]["birim"] == "islem":
            ekler.append((_sira_adi(o["dilimler"]), 3))
        if vt == "Spark" and _adet_arasi(adim, o, vt):
            ekler.append((_adet_arasi(adim, o, vt), True))
        boyu = lambda a_, h_: len(a_ if h_ is True else _ara2_sql(adim, o, vt) if h_ == 2 else _sira_sql(adim, o["dilimler"], vt) if h_ == 3 else _ara_sql(adim, o, vt)) + 16        # noqa: E731
        for anahtar, hazir in ekler:
            if anahtar not in ara:
                uz += boyu(anahtar, hazir)
        if i > bas and (i - bas >= en_cok_degisken or boy + uz > en_cok_karakter):
            sinirlar.append((bas, i))
            bas, boy, ara = i, 0, set()
            uz = len(ifade(adim, o, vt, KT_ADET_ON_EKI + "000")) + len(o["ad"]) + 8 + sum(boyu(a_, h_) for a_, h_ in ekler)
        boy += uz
        ara.update(a_ for a_, _h in ekler)
    sinirlar.append((bas, len(liste)))
    return sinirlar


def is_sorgulari(kur):
    """Ozetlemenin Spark sorgulari: (sorgular, sabitle). kur = {"adim": dogrulanmis ozetleme adimi, "kaynak": okunacak gorunum,
    "en_cok", "karakter": parca sinirlari, "sabitle_esik"}.
    Sorgu metni ISE TASINMAZ, is bunu KENDISI kurar: istek proje degiskeninde durur ve sorgu yuz binlerce (cok degiskende
    milyonlarca) karakterdir. Tarif (adim) ise birkac bin karakterdir. Uygulama ayni islevle kurup dogrular (sade_ozet.is_ayari).
    Parca sinirlari da burada hesaplanir: sorgular ve sinirlar ayni surecte, ayni degisken sirasindan cikar."""
    adim, kaynak = kur["adim"], kur["kaynak"]
    if not adim.get("tarif"):
        return [D.ozetle_sql(adim, kaynak, "Spark", 0)], False
    sinirlar = parca_sinirlari(adim, "Spark", int(kur.get("en_cok") or 1200), int(kur.get("karakter") or 700000))
    if len(sinirlar) == 1:
        return [sql(adim, kaynak, "Spark", 0)], False
    return [sql(dict(adim, _parca=list(s_)), kaynak, "Spark", 0) for s_ in sinirlar], sinirlar[-1][1] > int(kur.get("sabitle_esik") or 4000)


def en_genis_gun(adim):
    """Gun pencerelerinin en genisi (bas, bit) ya da None: denetimde «pencere icinde kalan satir» bununla sayilir."""
    gunler = [p for p in _pencereler(adim) if p and p["birim"] == "gun" and p["kod"] != "TUM"]
    return (min(p["bas"] for p in gunler), max(p["bit"] for p in gunler)) if gunler else None


# ===========================================================================
# DENETIM (Python testi): her dilimde ve her pencerede KAC SATIR var
# ===========================================================================
def _denetim_ogeleri(adim):
    """[("dilim" | "pencere", kod, metin, boyut, dilim, pencere)]"""
    cikti = []
    for b in adim["tarif"]["boyutlar"]:
        for d in b["dilimler"]:
            cikti.append(("dilim", d["kod"], _dilim_metni(b, d), b, d, None))
    for p in _pencereler(adim):
        if p and p["birim"] != "islem":       # (son N islem penceresi satir sayimina girmez: sira kolonu denetim kaynaginda yok)
            cikti.append(("pencere", p["kod"], p["metin"], None, None, p))
    if adim["tarif"].get("karsi"):
        cikti.append(("karsi", "KT", "Karşı tarafı belli olan (boş ya da kimliğin kendisi değil)", None, None, None))
    return cikti


def denetim_kosullari(adim, vt):
    """Denetim sorgusuna eklenecek sayimlar: [{"tur", "kod", "metin", "sql": satir kosulu}]. Kaynak _kaynak_sql ile
    sarilmis olmali (yardimci kolonlar)."""
    return [{"tur": tur, "kod": kod, "metin": metin, "sql": _dilim_sql(adim, b, d, vt) if tur == "dilim" else _pencere_sql(adim, p, vt) if tur == "pencere"
             else "K.%s IS NOT NULL" % KARSI_KOLONU} for tur, kod, metin, b, d, p in _denetim_ogeleri(adim)]


def denetim_kaynak(adim, kaynak_sql, vt):
    return _kaynak_sql(adim, kaynak_sql, vt)


def denetim_pandas(df, adim):
    """denetim_kosullari'nin pandas karsiligi: [{"tur", "kod", "metin", "satir"}]."""
    h = _Hazirlik(df, adim)
    return [{"tur": tur, "kod": kod, "metin": metin, "satir": int((h.dilim(b, d) if tur == "dilim" else h.pencere(p) if tur == "pencere" else h.karsi()[0].notna()).sum())}
            for tur, kod, metin, b, d, p in _denetim_ogeleri(adim)]


# ===========================================================================
# PANDAS (SQL ile AYNI sonuc)
# ===========================================================================
class _Hazirlik(object):
    """Satir maskeleri (dilim, pencere) ve yardimci seriler; ayni maske iki kez hesaplanmaz."""

    def __init__(self, df, adim):
        import pandas as pd
        self.pd, self.df, self.adim = pd, df, adim
        z, y = adim.get("zaman"), _yardimcilar(adim)
        self.fark_gun = D._gun_fark_pandas(df, z, adim["anahtar"]) if y["fark"] else None
        self.gun_no = D._gun_pandas(df[z["kolon"]], z["bicim"]) if y["gun_no"] else None
        self.ay_no = D._ay_pandas(df[z["kolon"]], z["bicim"]) if y["ay_no"] else None
        self.fark_ay = D._ay_fark_pandas(df, z) if z and (z.get("pencereler") or (z.get("gecmis") and z["bicim"] not in D.GUN_BICIMLERI)) else None
        self.fark_sn = D._sn_fark_pandas(df, z, adim["anahtar"]) if y["sn"] else None
        self._saat, self._metin, self._dilim, self._kosul, self._sira = {}, {}, {}, {}, {}

    def dilim(self, boyut, dilim):
        import numpy as np
        pd, df, anahtar = self.pd, self.df, dilim["kod"]
        if anahtar in self._dilim:
            return self._dilim[anahtar]
        if boyut["tur"] == "esit":
            a, b = df[dilim["kolon"]], df[dilim["kolon2"]]
            if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
                m = (a == b) & a.notna() & b.notna()
            else:
                m = (a.astype(str) == b.astype(str)) & a.notna() & b.notna()
        elif boyut["tur"] == "deger":
            c = df[boyut["kolon"]]
            if boyut["tip"] == "sayı":
                c = pd.to_numeric(c, errors="coerce")
                m = c.isin([D._py_deger(v, "sayı") for v in dilim["degerler"]]) & c.notna()
            else:
                m = c.where(c.isna(), c.astype(str)).isin([str(v) for v in dilim["degerler"]])
        elif boyut["tur"] == "icerir":
            ust = self._sade(boyut["kolon"])
            m = pd.Series(False, index=df.index)
            if dilim.get("diger"):      # metin dolu VE boyutun hicbir konusuna girmiyor
                for d2 in boyut["dilimler"]:
                    if not d2.get("diger"):
                        m |= self.dilim(boyut, d2)
                m = ~m & (ust.str.strip().str.len() > 0).fillna(False)
            if dilim.get("haric"):      # (haric sozcukler aramadan once cikar: _icerir_kosul ile ayni kural)
                ust2 = haricsiz_seri(ust, dilim["haric"])
                for s in dilim["sozcukler"]:
                    m |= ust2.str.contains(" " + s.replace(" ", "  "), regex=False, na=False)
            else:
                for s in dilim["sozcukler"]:
                    m |= ust.str.contains(" " + s, regex=False, na=False)       # sozcugun BASINDAN (metnin basinda bosluk var)
        elif boyut["tur"] == "soyad":
            a, b = self._soyad(dilim["kolon"]), self._soyad(dilim["kolon2"])
            m = ((a == b) if dilim["ayni"] else (a != b)) & a.notna() & b.notna() & (a.str.len() > 1) & (b.str.len() > 1) \
                & ~a.isin(KURUM_SONEKLERI) & ~b.isin(KURUM_SONEKLERI)
        elif boyut["tur"] == "takvim":
            ad = dilim["ad"]
            if ad in TAKVIM_AY_GUNU:
                z = self.adim["zaman"]
                gun = pd.to_datetime(df[z["kolon"]], errors="coerce").dt.day if z["bicim"] == "tarih" else \
                    (lambda v: v - np.floor(v / 100) * 100)(pd.to_numeric(df[z["kolon"]], errors="coerce"))
                m = (gun >= TAKVIM_AY_GUNU[ad][0]) & (gun <= TAKVIM_AY_GUNU[ad][1])
            elif ad in TAKVIM_AY_GUN:
                z = self.adim["zaman"]
                if z["bicim"] == "tarih":
                    t_ = pd.to_datetime(df[z["kolon"]], errors="coerce")
                    ag = t_.dt.month * 100 + t_.dt.day
                else:
                    ag = (lambda v: v - np.floor(v / 10000) * 10000)(pd.to_numeric(df[z["kolon"]], errors="coerce"))
                m = pd.Series(False, index=df.index)
                for a, b in TAKVIM_AY_GUN[ad]:
                    m |= (ag >= a) & (ag <= b)
            elif ad == "is_disi":
                m = ((self.gun_no - 7 * np.floor(self.gun_no / 7)) >= 5) | self.gun_no.isin(takvim_tr.tatil_numaralari())
            elif ad in TAKVIM_LISTELI:
                m = self.gun_no.isin(takvim_tr.gun_numaralari(ad))
            else:
                m = (self.gun_no - 7 * np.floor(self.gun_no / 7)) == TAKVIM_HAFTA.index(ad)
        elif boyut["tur"] == "aralik" and dilim.get("kat") is not None:
            c, kat = pd.to_numeric(df[boyut["kolon"]], errors="coerce"), D._py_deger(dilim["kat"], "sayı")
            m = (c > 0) & ((c - kat * np.floor(c / kat)) == 0)
        elif boyut["tur"] == "aralik":
            c = pd.to_numeric(df[boyut["kolon"]], errors="coerce")
            m = c.notna()
            if dilim["alt"] is not None:
                m &= c >= D._py_deger(dilim["alt"], "sayı")
            if dilim["ust"] is not None:
                m &= c < D._py_deger(dilim["ust"], "sayı")
        elif boyut["tur"] == "kiyas":
            a, b = df[dilim["kolon"]], df[dilim["kolon2"]]
            if not (pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b)):
                sayi_a, sayi_b = pd.to_numeric(a, errors="coerce"), pd.to_numeric(b, errors="coerce")
                if sayi_a.notna().sum() == a.notna().sum() and sayi_b.notna().sum() == b.notna().sum():
                    a, b = sayi_a, sayi_b
                else:                   # (tarih kolonlari)
                    a, b = pd.to_datetime(a, errors="coerce"), pd.to_datetime(b, errors="coerce")
            m = {">": a > b, ">=": a >= b, "<": a < b, "<=": a <= b}[dilim["islem"]] & a.notna() & b.notna()
        elif boyut["tur"] == "yon":
            m = self.karsi()[1] == YONLER[dilim["yon"]][0]
        elif boyut["tur"] == "saat":
            if boyut["kolon"] not in self._saat:
                self._saat[boyut["kolon"]] = pd.to_datetime(df[boyut["kolon"]], errors="coerce").dt.hour
            h = self._saat[boyut["kolon"]]
            m = (h >= dilim["bas"]) & (h <= dilim["bit"] - 1)
        else:
            m = (self.gun_no - 7 * np.floor(self.gun_no / 7)).isin([5, 6])
        self._dilim[anahtar] = m.fillna(False).astype(bool)
        return self._dilim[anahtar]

    def _sade(self, kolon):
        """Metnin aranan hali (SQL'deki _metin_sql ile ayni): sade, basinda ve sonunda bosluk; bos deger bos kalir."""
        if kolon not in self._metin:
            c = self.df[kolon]
            self._metin[kolon] = (" " + c.where(c.isna(), c.astype(str)).str.upper().str.translate(_TR_ARANAN) + " ").str.replace(_COK_BOSLUK, " ", regex=True)
        return self._metin[kolon]

    def mt(self, kolon):
        """Aciklamanin sade hali (bas ve son boslugu atilmis); bos ya da yalniz bosluk ise bos. SQL'deki yardimci kolonun karsiligi."""
        anahtar = "mt:" + kolon
        if anahtar not in self._metin:
            s_ = self._sade(kolon).str.strip()
            self._metin[anahtar] = s_.where(s_.notna() & (s_ != ""))
        return self._metin[anahtar]

    def _soyad(self, kolon):
        """Ad kolonunun SON SOZCUGU (sade): bos / yalniz bosluk ise bos."""
        anahtar = "soyad:" + kolon
        if anahtar not in self._metin:
            c = self.df[kolon]          # (SQL'deki _son_sozcuk_sql ile ayni: _sade_sql; aranan metnin bosluk kurali burada yok)
            s = c.where(c.isna(), c.astype(str)).str.upper().str.translate(_TR_BUYUK).str.strip().str.split(" ").str[-1]
            self._metin[anahtar] = s.where(s.notna() & (s != ""))
        return self._metin[anahtar]

    def _dolu(self, kolon):
        """Kolon dolu VE yer tutucu degil (SQL'deki _bos_sql)."""
        pd, c = self.pd, self.df[kolon]
        m = c.notna()
        for b in self.adim["tarif"]["karsi"].get("bos") or []:
            if b["kolon"] == kolon:
                if b["tip"] == "sayı":
                    m &= ~pd.to_numeric(c, errors="coerce").isin([D._py_deger(v, "sayı") for v in b["degerler"]])
                else:
                    m &= ~c.where(c.isna(), c.astype(str)).isin([str(v) for v in b["degerler"]])
        return m

    def karsi(self):
        """(karsi taraf serisi, yon serisi | None): SQL'deki AMP_KARSI / AMP_YON ile ayni."""
        if "karsi" not in self._metin:
            pd, df, k = self.pd, self.df, self.adim["tarif"]["karsi"]
            if k.get("kolon"):
                self._metin["karsi"] = (df[k["kolon"]].where(self._dolu(k["kolon"])), None)
            else:
                def es(a, b):
                    if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
                        return (a == b) & a.notna() & b.notna()
                    return (a.astype(str) == b.astype(str)) & a.notna() & b.notna()
                g, a, kim = df[k["gonderen"]], df[k["alici"]], df[k["kimlik"]]
                gk, ak = k.get("gonderen_anahtar") or k["gonderen"], k.get("alici_anahtar") or k["alici"]
                gd, ad = df[gk].where(self._dolu(gk)), df[ak].where(self._dolu(ak))
                if "kendi" in k:
                    kendi = es(g, kim) & es(a, kim)
                    for x, y in k["kendi"]:
                        kendi |= es(df[x], df[y]) & self._dolu(x) & self._dolu(y)
                    giden = es(g, kim) & ~kendi
                    gelen = es(a, kim) & ~kendi & ~giden
                    yon = pd.Series(float("nan"), index=df.index).mask(giden, 1.0).mask(gelen, 2.0).mask(kendi, 3.0)
                else:
                    giden = es(g, kim) & a.notna() & ~es(a, kim)
                    gelen = es(a, kim) & g.notna() & ~es(g, kim)
                    yon = pd.Series(float("nan"), index=df.index).mask(giden, 1.0).mask(gelen & ~giden, 2.0)
                self._metin["karsi"] = (ad.where(giden, gd.where(gelen & ~giden)), yon)
        return self._metin["karsi"]

    def pencere(self, p):
        f = self.fark_ay if p["birim"] == "ay" else self.fark_sn if p["birim"] == "saat" else self.fark_gun
        return ((f >= p["bas"]) & (f <= p["bit"])).fillna(False)

    def sira(self, secim):
        """_sira_sql'in karsiligi: suzgeci saglayan ve referanstan onceki satirlarin kimlik icindeki yenilik sirasi (esitlikte ayni sira)."""
        imza = tuple(d["kod"] for _b, d in secim)
        if imza not in self._sira:
            pd, df = self.pd, self.df
            m = (self.fark_gun >= _gun_bas(self.adim)).fillna(False)
            for b, d in secim:
                m &= self.dilim(b, d)
            sk = _sira_saat_kolonu(self.adim)
            f = (self.fark_gun * 86400 - D._gun_ici_sn_pandas(df[sk]).fillna(0)) if sk else self.fark_gun
            kod = [pd.Series(pd.factorize(df[k])[0], index=df.index) for k in self.adim["anahtar"]]
            self._sira[imza] = f.where(m).groupby(kod, sort=False).rank(method="min")
        return self._sira[imza]

    def kosul(self, secim, p):
        imza = (tuple(d["kod"] for _b, d in secim), p["kod"] if p else "")
        if imza not in self._kosul:
            if p and p["birim"] == "islem":
                s_ = self.sira(secim)
                self._kosul[imza] = ((s_ >= 1) & (s_ <= p["bit"])).fillna(False)
                return self._kosul[imza]
            m = self.pd.Series(True, index=self.df.index)
            for b, d in secim:
                m &= self.dilim(b, d)
            if p:
                m &= self.pencere(p)
            self._kosul[imza] = m
        return self._kosul[imza]


PANDAS_PARCA = 400          # pandas yolunda bir seferde toplanan degisken sayisi


def pandas(df, adim):
    import pandas as pd
    h = _Hazirlik(df, adim)
    gecici, islevler, sayisal = {}, {}, {}
    liste = ozellikler(adim)
    ara, sifirla, oranlar = _ara_pandas(df, adim, h, liste, sayisal), [], []
    parcalar = []

    def topla():
        # ARA TOPLAMA: satir duzeyindeki gecici kolonlar PANDAS_PARCA degiskende bir toplanir ve birakilir. Hepsi birden
        # tutulursa bellek satir x degisken kadar buyur (30 bin satir, 3.400 degiskende 3 GB oluyordu).
        if gecici:
            tablo_ = pd.concat([df[adim["anahtar"]], pd.DataFrame(gecici, index=df.index)], axis=1)
            parcalar.append(tablo_.groupby(adim["anahtar"], dropna=False, sort=False).agg(islevler))
            gecici.clear(); islevler.clear()
    for o in liste:
        if len(gecici) >= PANDAS_PARCA:
            topla()
        islev, kolon, ad = o["islev"], o["kolon"], o["ad"]
        if islev == "vr_ortak":         # hem A hem B diliminde gorulen (ara = 2) farkli deger sayisi
            ikisi = h.dilim(*o["dilimler"][0]) | h.dilim(*o["dilimler"][1])
            m = (ikisi & h.pencere(o["p"])) if o["p"] else ikisi
            gecici[ad], islevler[ad] = df[kolon].where(m & df[kolon].notna() & (ara[o["ara"]] == 2)), "nunique"
            continue
        m = h.kosul(o["dilimler"], o["p"])
        if islev in VR_ISLEVLER:
            m2 = m & df[kolon].notna()
            if islev == "vr_say":
                gecici[ad], islevler[ad] = df[kolon].where(m2), "nunique"
            elif islev == "vr_tekrar":
                gecici[ad], islevler[ad] = df[kolon].where(m2 & (ara[o["ara"]] >= 2)), "nunique"
            elif islev == "vr_yeni":
                gecici[ad], islevler[ad] = df[kolon].where(m2 & (ara[o["ara"]] <= o["p"]["bit"])), "nunique"
            elif islev == "vr_top":
                gecici[ad], islevler[ad] = ara[o["ara"]].where(m2), "max"
                sifirla.append(ad)
            else:                       # yogunlasma / daginiklik: iki toplamdan (toplamadan SONRA): pay (#a) ve payda (#b)
                import numpy as np
                if islev == "vr_hhit":
                    tk_ = adim["tarif"]["varlik_tutar"]
                    if tk_ not in sayisal:
                        sayisal[tk_] = pd.to_numeric(df[tk_], errors="coerce")
                    gecici[ad + "#a"], gecici[ad + "#b"] = (sayisal[tk_] * ara[o["ara"]]).where(m2), sayisal[tk_].where(m2)
                else:
                    gecici[ad + "#a"] = (ara[o["ara"]] if islev == "vr_hhi" else np.log(ara[o["ara"]].where(m2))).where(m2)
                    gecici[ad + "#b"] = m2.astype("int64")
                islevler[ad + "#a"], islevler[ad + "#b"] = "sum", "sum"
                oranlar.append((ad, islev))
        elif islev in KT_ISLEVLER:
            karsi = h.karsi()[0]
            m = m & karsi.notna()
            if islev == "kt_say":
                gecici[ad], islevler[ad] = karsi.where(m), "nunique"
            elif islev == "kt_yeni":
                gecici[ad], islevler[ad] = karsi.where(m & (ara[o["ara"]] <= o["p"]["bit"])), "nunique"
            elif islev == "kt_yeni_top":
                if kolon not in sayisal:
                    sayisal[kolon] = pd.to_numeric(df[kolon], errors="coerce")
                gecici[ad], islevler[ad] = sayisal[kolon].where(m & (ara[o["ara"]] <= o["p"]["bit"])), "sum"
            elif islev in ("kt_enb", "kt_top"):
                gecici[ad], islevler[ad] = ara[o["ara"]].where(m), "max"
                sifirla.append(ad)
            elif islev in KT_ORAN:      # iki toplamdan hesaplanir (toplamadan SONRA): pay (#a) ve payda (#b)
                import numpy as np
                if islev == "kt_hhit":
                    if kolon not in sayisal:
                        sayisal[kolon] = pd.to_numeric(df[kolon], errors="coerce")
                    gecici[ad + "#a"], gecici[ad + "#b"] = (sayisal[kolon] * ara[o["ara"]]).where(m), sayisal[kolon].where(m)
                elif islev == "kt_entt":
                    if kolon not in sayisal:
                        sayisal[kolon] = pd.to_numeric(df[kolon], errors="coerce")
                    arti = ara[o["ara"]] > 0
                    gecici[ad + "#a"], gecici[ad + "#b"] = (sayisal[kolon] * np.log(ara[o["ara"]].where(arti))).where(m & arti), sayisal[kolon].where(m)
                else:
                    gecici[ad + "#a"] = (ara[o["ara"]] if islev == "kt_hhi" else np.log(ara[o["ara"]].where(m))).where(m)
                    gecici[ad + "#b"] = m.astype("int64")
                islevler[ad + "#a"], islevler[ad + "#b"] = "sum", "sum"
                oranlar.append((ad, islev))
            else:
                gecici[ad], islevler[ad] = karsi.where(m & ((ara[o["ara"]] >= 2) if islev == "kt_tekrar" else (ara[o["ara"]] == 2))), "nunique"
        elif islev == "gn_cift":        # hem giden hem gelen islem olan (ara = 2) farkli gun sayisi
            gecici[ad], islevler[ad] = h.gun_no.where(m & h.gun_no.notna() & (ara[o["ara"]] == 2)), "nunique"
        elif islev in GN_ISLEVLER:      # gunluk degerin (ara) penceredeki en buyugu (en kisa boslukta en kucugu); islem yoksa 0
            gecici[ad], islevler[ad] = ara[o["ara"]].where(m & h.gun_no.notna()), ("min" if islev == "gn_kis" else "max")
            if islev not in GN_BOS_OLUR:
                sifirla.append(ad)
        elif islev == "mt_dolu":
            gecici[ad], islevler[ad] = (m & h.mt(kolon).notna()).astype("int64"), "sum"
        elif islev == "mt_tekil":
            gecici[ad], islevler[ad] = h.mt(kolon).where(m), "nunique"
        elif islev == "mt_tekrar":
            gecici[ad], islevler[ad] = ara[o["ara"]].where(m & h.mt(kolon).notna()), "max"
            sifirla.append(ad)
        elif islev == "mt_rakam":
            gecici[ad], islevler[ad] = (m & h.mt(kolon).str.contains("[0-9]", regex=True).fillna(False).astype(bool)).astype("int64"), "sum"
        elif islev in TK_ISLEVLER:
            m2 = m & df[kolon].notna()
            if islev == "tk_enb":
                gecici[ad], islevler[ad] = ara[o["ara"]].where(m2), "max"
                sifirla.append(ad)
            else:                       # tekrar sayisi kimligin en buyugune esit olan deger (esitlikte en buyugu)
                gecici[ad], islevler[ad] = df[kolon].where(m2 & (ara[o["ara"]] == ara[o["ara2"]])), "max"
        elif islev in YUZDELIKLER:
            if kolon not in sayisal:
                sayisal[kolon] = pd.to_numeric(df[kolon], errors="coerce")
            gecici[ad], islevler[ad] = sayisal[kolon].where(m).astype("float64"), _YUZDELIK_PANDAS[islev]
        elif islev == "adet":
            gecici[ad], islevler[ad] = m.astype("int64"), "sum"
        elif islev == "gun":
            gecici[ad], islevler[ad] = h.gun_no.where(m), "nunique"
        elif islev == "hafta":
            gecici[ad], islevler[ad] = (h.gun_no // 7).where(m), "nunique"
        elif islev == "ay":
            gecici[ad], islevler[ad] = h.ay_no.where(m), "nunique"
        elif islev in ("son", "ilk"):
            gecici[ad], islevler[ad] = h.fark_gun.where(m), ("min" if islev == "son" else "max")
        elif islev == "sonuncu":
            # en yeni islemin degeri: kosulu saglayan, degeri dolu satirlarda farki kimligin en kucuk farkina esit olan (esitlikte en buyuk)
            f = h.fark_sn if adim["zaman"]["bicim"] == "tarih" else h.fark_gun
            c = df[kolon]
            m2 = m & c.notna() & (f >= (0 if o["p"] else 1))
            enk = f.where(m2).groupby([pd.Series(pd.factorize(df[k])[0], index=df.index) for k in adim["anahtar"]], sort=False).transform("min")
            gecici[ad], islevler[ad] = c.where(m2 & (f == enk)), "max"
        elif islev == "std":
            if kolon not in sayisal:
                sayisal[kolon] = pd.to_numeric(df[kolon], errors="coerce")
            gecici[ad], islevler[ad] = sayisal[kolon].where(m), "std"
        else:
            c = df[kolon]
            if islev in ("toplam", "ortalama"):
                if kolon not in sayisal:
                    sayisal[kolon] = pd.to_numeric(c, errors="coerce")
                c = sayisal[kolon]
            if islev == "dolu":
                gecici[ad], islevler[ad] = (m & c.notna()).astype("int64"), "sum"
            else:
                gecici[ad] = c.where(m)
                islevler[ad] = {"toplam": "sum", "ortalama": "mean", "enk": "min", "enb": "max", "tekil": "nunique"}[islev]
    topla()
    if not parcalar:            # (hic degisken yok: yalniz anahtar birlesimleri)
        parcalar.append(df[adim["anahtar"]].groupby(adim["anahtar"], dropna=False, sort=False).size().to_frame("AMP_N_").drop(columns=["AMP_N_"]))
    # (her parca ayni satirlari ayni anahtarla, ayni sirayla toplar: kimlikler parcalarda ayni siradadir)
    sonuc = (parcalar[0] if len(parcalar) == 1 else pd.concat(parcalar, axis=1)).reset_index()
    if sifirla:                 # karsi tarafi olmayan kimlikte en yogun karsi taraf degeri 0 (SQL: COALESCE)
        sonuc[sifirla] = sonuc[sifirla].fillna(0)
    if oranlar:
        import numpy as np
        yeni = {}
        for ad, islev in oranlar:
            a, b = sonuc[ad + "#a"].astype(float), sonuc[ad + "#b"].astype(float)
            b = b.where(b > 0)
            yeni[ad] = (np.log(b) - a / b) if islev in ("kt_ent", "kt_entt", "vr_ent") else a / (b * b)
        sonuc = pd.concat([sonuc, pd.DataFrame(yeni, index=sonuc.index)], axis=1)[list(adim["anahtar"]) + [o["ad"] for o in liste]]
    return sonuc


def _yuzdelik_islevi(oran):
    def islev(seri):
        return seri.quantile(oran)      # (dogrusal ara deger; bos degerler girmez: SQL'deki PERCENTILE ile ayni)
    return islev


_YUZDELIK_PANDAS = dict((ad, "median" if oran == 0.5 else _yuzdelik_islevi(oran)) for ad, oran in YUZDELIKLER.items())


def _ara_pandas(df, adim, h, liste, sayisal):
    """{ara kolon adi: satir duzeyinde seri}: kimlik x karsi taraf duzeyindeki ara degerler (SQL'deki pencere islevinin
    karsiligi). Bolme anahtari sayi koduna cevrilir (bos anahtar da bir bolmedir; SQL'deki PARTITION BY gibi)."""
    import numpy as np
    import pandas as pd
    cikti0 = {}
    gunluk = dict((o["ara"], o) for o in reversed(liste) if o.get("ara") and o["islev"] in GN_ISLEVLER)
    if gunluk:                          # kimlik x GUN duzeyi (suzgec var, pencere yok: SQL'deki ara ile ayni)
        gdolu = h.gun_no.notna()
        gkod = [pd.Series(pd.factorize(df[k])[0], index=df.index) for k in adim["anahtar"]] + [pd.Series(pd.factorize(h.gun_no)[0], index=df.index)]
        gt = {}
        for ad, o in gunluk.items():
            m = h.kosul(o["dilimler"], None) & gdolu
            if o["islev"] == "gn_cift":     # o gun hem giden hem gelen islem var mi (2 = ikisi de)
                yon_ = h.karsi()[1]
                t_ = pd.DataFrame({"a": (m & (yon_ == 1)).astype("int64"), "b": (m & (yon_ == 2)).astype("int64")}, index=df.index).groupby(gkod, sort=False).transform("max")
                cikti0[ad] = t_["a"] + t_["b"]
                continue
            if o["islev"] in ("gn_bos", "gn_kis"):  # bu gun - kosulu saglayan onceki islem gunu (kimlik icinde; kosulu saglamayan satirda da hesaplanir)
                kk = pd.Series(df.groupby(list(adim["anahtar"]), sort=False, dropna=False).ngroup().values, index=df.index)
                gun_ = h.gun_no.astype("float64")
                uyan = pd.DataFrame({"k": kk[m].values, "gp": gun_[m].values}).drop_duplicates().sort_values("gp")
                hepsi = pd.DataFrame({"k": kk[gdolu].values, "g": gun_[gdolu].values, "i": np.flatnonzero(gdolu.values)}).sort_values("g")
                es = pd.merge_asof(hepsi, uyan, left_on="g", right_on="gp", by="k", direction="backward", allow_exact_matches=False)
                deger = np.full(len(df), np.nan)
                deger[es["i"].values] = (es["g"] - es["gp"]).values
                cikti0[ad] = pd.Series(deger, index=df.index, dtype="float64")
                continue
            if o["islev"] == "gn_top":
                if o["kolon"] not in sayisal:
                    sayisal[o["kolon"]] = pd.to_numeric(df[o["kolon"]], errors="coerce")
                gt[ad] = sayisal[o["kolon"]].where(m)
            else:
                gt[ad] = m.astype("int64")
        if gt:
            t = pd.DataFrame(gt, index=df.index).groupby(gkod, sort=False).transform("sum")
            cikti0.update((ad, t[ad]) for ad in gt)
    # kimlik x <kolon> DEGERI duzeyi (tekrar olculeri): o degerin kosulu saglayan satirlarda kac kez gectigi; ikinci ara: en buyugu
    tekrar = dict((o["ara"], o) for o in reversed(liste) if o.get("ara") and (o["islev"] in TK_ISLEVLER or VR_ARA.get(o["islev"]) == "TA"))
    if tekrar:
        kkod = [pd.Series(pd.factorize(df[k])[0], index=df.index) for k in adim["anahtar"]]
        for kolon in dict.fromkeys(o["kolon"] for o in tekrar.values()):
            dolu_ = df[kolon].notna()
            sayim = dict((ad, (h.kosul(o["dilimler"], o["p"]) & dolu_).astype("int64")) for ad, o in tekrar.items() if o["kolon"] == kolon)
            t = pd.DataFrame(sayim, index=df.index).groupby(kkod + [pd.Series(pd.factorize(df[kolon])[0], index=df.index)], sort=False).transform("sum")
            cikti0.update((ad, t[ad]) for ad in sayim)
        ikinci = dict((o["ara2"], o) for o in reversed(liste) if o.get("ara2"))
        if ikinci:
            t = pd.DataFrame(dict((ad2, cikti0[o["ara"]].where(h.kosul(o["dilimler"], o["p"]) & df[o["kolon"]].notna())) for ad2, o in ikinci.items()),
                             index=df.index).groupby(kkod, sort=False).transform("max")
            cikti0.update((ad2, t[ad2]) for ad2 in ikinci)
    # VARLIK olculeri (kimlik x <kolon> DEGERI duzeyi): deger basina tutar toplami, en eski gorulus, iki dilimin kacinda goruldugu
    varlik = dict((o["ara"], o) for o in reversed(liste) if o.get("ara") and o["islev"] in VR_ISLEVLER and VR_ARA[o["islev"]] != "TA")
    if varlik:
        kkod = [pd.Series(pd.factorize(df[k])[0], index=df.index) for k in adim["anahtar"]]
        for kolon in dict.fromkeys(o["kolon"] for o in varlik.values()):
            dolu_ = df[kolon].notna()
            dkod = kkod + [pd.Series(pd.factorize(df[kolon])[0], index=df.index)]
            topla_, enb_ = {}, {}
            for ad, o in varlik.items():
                if o["kolon"] != kolon:
                    continue
                if o["islev"] == "vr_yeni":
                    enb_[ad] = h.fark_gun.where(dolu_ & (h.fark_gun >= _gun_bas(adim)))
                elif o["islev"] == "vr_ortak":
                    pen_ = h.pencere(o["p"]) if o["p"] else pd.Series(True, index=df.index)
                    enb_[ad + "#1"], enb_[ad + "#2"] = [(pen_ & h.dilim(b, d) & dolu_).astype("int64") for b, d in o["dilimler"]]
                else:
                    tk_ = adim["tarif"]["varlik_tutar"]
                    if tk_ not in sayisal:
                        sayisal[tk_] = pd.to_numeric(df[tk_], errors="coerce")
                    topla_[ad] = sayisal[tk_].where(h.kosul(o["dilimler"], o["p"]) & dolu_)
            if topla_:
                t = pd.DataFrame(topla_, index=df.index).groupby(dkod, sort=False).transform("sum")
                cikti0.update((ad, t[ad]) for ad in topla_)
            if enb_:
                t = pd.DataFrame(enb_, index=df.index).groupby(dkod, sort=False).transform("max")
                cikti0.update((ad, t[ad + "#1"] + t[ad + "#2"]) for ad in varlik if ad + "#1" in enb_)
                cikti0.update((ad, t[ad]) for ad in varlik if ad in enb_)
    # kimlik x ACIKLAMA duzeyi (metin olculeri): o aciklamanin kosulu saglayan satirlarda kac kez gectigi
    mtekrar = dict((o["ara"], o) for o in reversed(liste) if o.get("ara") and o["islev"] in MT_ARA)
    if mtekrar:
        kkod = [pd.Series(pd.factorize(df[k])[0], index=df.index) for k in adim["anahtar"]]
        for kolon in dict.fromkeys(o["kolon"] for o in mtekrar.values()):
            deger = h.mt(kolon)
            sayim = dict((ad, (h.kosul(o["dilimler"], o["p"]) & deger.notna()).astype("int64")) for ad, o in mtekrar.items() if o["kolon"] == kolon)
            t = pd.DataFrame(sayim, index=df.index).groupby(kkod + [pd.Series(pd.factorize(deger)[0], index=df.index)], sort=False).transform("sum")
            cikti0.update((ad, t[ad]) for ad in sayim)
    gereken = dict((o["ara"], o) for o in reversed(liste) if o.get("ara") and o["islev"] != "sonuncu" and o["islev"] not in GN_ISLEVLER and o["islev"] not in TK_ISLEVLER
                   and o["islev"] not in MT_ARA and o["islev"] not in VR_ISLEVLER)
    if not gereken:
        return cikti0
    karsi, yon = h.karsi()
    dolu = karsi.notna()
    kodlar = [pd.Series(pd.factorize(df[k])[0], index=df.index) for k in adim["anahtar"]] + [pd.Series(pd.factorize(karsi)[0], index=df.index)]
    topla, enb = {}, {}
    for ad, o in gereken.items():
        if o["islev"] in KT_YENI:       # o karsi tarafla en eski islemin gun farki (suzgec ve pencere yok)
            enb[ad] = h.fark_gun.where(dolu & (h.fark_gun >= _gun_bas(adim)))
            continue
        m = h.kosul(o["dilimler"], o["p"]) & dolu
        if o["islev"] in KT_TOPLAMLI:
            if o["kolon"] not in sayisal:
                sayisal[o["kolon"]] = pd.to_numeric(df[o["kolon"]], errors="coerce")
            topla[ad] = sayisal[o["kolon"]].where(m)
        elif o["islev"] == "kt_karsi":
            enb[ad + "#1"], enb[ad + "#2"] = (m & (yon == 1)).astype("int64"), (m & (yon == 2)).astype("int64")
        else:
            topla[ad] = m.astype("int64")
    cikti = {}
    if topla:
        t = pd.DataFrame(topla, index=df.index).groupby(kodlar, sort=False).transform("sum")
        cikti.update((ad, t[ad]) for ad in topla)
    if enb:
        t = pd.DataFrame(enb, index=df.index).groupby(kodlar, sort=False).transform("max")
        cikti.update((ad, t[ad + "#1"] + t[ad + "#2"]) for ad in gereken if ad + "#1" in enb)
        cikti.update((ad, t[ad]) for ad in gereken if ad in enb)
    cikti.update(cikti0)
    return cikti
