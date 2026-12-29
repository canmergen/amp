# -*- coding: utf-8 -*-
"""fe_agent/geleneksel.py - 02.2 Geleneksel (kural tabanli) degisken uretimi.

BIRIM: karar kolon ailesi basina verilir. Aile = ayni olcunun farkli
pencereleri (TXN_OUT_AMT_L3D, _L7D, _L30D ...: addaki pencere parcasi
disinda ayni). Aile disindaki her kolon tek basina bir birimdir. Anlamli
kolon ciftleri (gelen / giden, tutar / adet, alt kirilim / toplam) ve satir
duzeyi (satirdaki eksik sayisi) ayri birimlerdir.

KATALOG: her donusum icin kod, ad, grup, uretilen kolonun eki ve sozluk
aciklamasi. Bir donusumun birim icin MUMKUN olup olmadigini kod belirler
(tip, negatif deger, pencere sayisi, hedef turu ...); dil modeli yalniz
mumkun olanlardan secer, sohbet de yalniz mumkun olanlari ekleyebilir.

SIZINTI: ogrenilen her sey (dilim sinirlari, segment ortalamasi, standart
sapmasi, medyani ve yuzdelik izgarasi, frekans, WoE ve hedef ortalamasi)
yalniz TRAIN (MS) satirlarindan ogrenilir; WoE ve hedef ortalamasi train
satirlarinda kat disi (5 kat) hesaplanir.

OLCUM VE SECIM KOLON BAZINDADIR: her donusumun urettigi HER kolonun IV'si,
kaynaga gore artisi ve (tek kolonun fonksiyonu olan donusumlerde) dogrusal
modeldeki uyum artisi olculur. Karar {"sec", "param", "haric"}: "haric"
secili donusumun uretilmeyecek kolonlaridir ({kod: [kolon adi]}).
"""

import math
import re
import threading
import warnings
import time

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# KATALOG
# ---------------------------------------------------------------------------
# grup: "tekli" (sayisal kolon basina), "aile" (pencere ailesi), "cift"
# (iki kolon), "kategorik" (metin kolon basina), "satir" (butun satir).
KATALOG = [
    # Tekli sayisal. Olcek donusumleri (logaritma, karekok, Yeo-Johnson, kirpma,
    # sira, standartlastirma) burada YOK: degiskenin modele hangi haliyle
    # girecegine 03.1 Tek Degisken Analizi karar verir (bkz. OLCEK_KODLARI).
    ("kare", "Kare terimi", "tekli", "Değerin karesi; eğilim U şeklindeyse doğrusal modelde eğriliği yakalar."),
    ("kup", "Küp terimi", "tekli", "Değerin küpü; kare ile birlikte eğriliğin yönünü de yakalar."),
    ("log", "Logaritma", "tekli", "ln(1 + değer); büyük değerlerin etkisini sıkıştırır."),
    ("islog", "İşaretli logaritma", "tekli", "Negatif değeri de olan kolonda işaret korunarak logaritma."),
    ("karekok", "Karekök", "tekli", "Değerin karekökü; logaritmadan yumuşak sıkıştırma."),
    ("ters", "Tersi (1 bölü değer)", "tekli", "1 bölü değer; küçük değerlerdeki farkı büyütür."),
    ("yeo", "Yeo-Johnson", "tekli", "Dağılımı simetriğe yaklaştıran güç dönüşümü; gücü eğitimden öğrenilir."),
    ("winsor", "Uç kırpma", "tekli", "Eğitimdeki %1 ve %99 sınırlarının dışındaki değer sınıra çekilir."),
    ("rank", "Yüzdelik sıra", "tekli", "Değerin eğitim dağılımındaki yüzdeliği (0 ile 1 arası)."),
    ("isaret", "İşaret (eksi 1, 0, 1)", "tekli", "Değerin negatif, sıfır ya da pozitif olması."),
    ("sifir", "Sıfır bayrağı", "tekli", "Değer sıfırsa 1, değilse 0 (hiç işlem yok ile az işlem ayrımı)."),
    ("esik", "Eşik bayrağı", "tekli", "Değer verilen eşiğin üstündeyse (ya da altındaysa) 1."),
    ("dilim", "Eşit frekans dilimi", "tekli", "Eğitim satırlarının 10'luk dilimlerine göre dilim numarası."),
    ("kova", "İş kuralı kovaları", "tekli",
     "Değerler verilen sınırlarla kovalara bölünür (gecikme 0, 1 ile 29, 30 ile 59 gibi)."),
    ("segment", "Segment içi yüzdelik ve sapma", "tekli",
     "Değerin kendi segmenti içindeki yüzdeliği ve z-skoru; segment kolonu seçilir."),
    ("grup_oran", "Segment medyanına oran", "tekli",
     "Değerin kendi segmentinin medyanına oranı; segment kolonu seçilir."),
    # Pencere ailesi (mevcut: oran, fark)
    ("oran", "Oran (sıradaki pencere çifti)", "aile",
     "Kısa pencere bölü sıradaki uzun pencere (3/7, 7/14); eski adıyla ratio."),
    ("fark", "Fark (sıradaki pencere çifti)", "aile",
     "Kısa pencere eksi sıradaki uzun pencere (3 eksi 7); eski adıyla delta."),
    ("norm", "Normalize oran", "aile",
     "Pencerelerin günlük ortalamalarının oranı; pencere uzunluğu farkını giderir."),
    ("buyume", "Büyüme oranı", "aile",
     "Kısa pencerenin, uzun pencerenin geri kalanındaki aynı uzunluktaki döneme göre büyümesi."),
    ("egim", "Eğim", "aile", "Günlük ortalamanın pencere uzunluğuna göre eğimi (en az 3 pencere)."),
    ("dk", "Değişkenlik katsayısı", "aile",
     "Pencerelerin günlük ortalamalarının std / ortalaması (en az 3 pencere)."),
    ("ardisik", "Art arda artış sayısı", "aile",
     "Pencereler arasındaki dönemlerde günlük ortalamanın eskiden yeniye kaç kez arttığı."),
    ("oran_tum", "Oran (bütün pencere çiftleri)", "aile",
     "Her kısa pencere bölü her uzun pencere (yalnız sıradaki değil: 3/30, 7/90 gibi)."),
    ("fark_tum", "Fark (bütün pencere çiftleri)", "aile",
     "Her kısa pencere eksi her uzun pencere (yalnız sıradaki değil)."),
    ("toplam_tum", "Toplam (bütün pencere çiftleri)", "aile",
     "Her pencere çiftinin toplamı."),
    ("carpim_tum", "Çarpım (bütün pencere çiftleri)", "aile",
     "Her pencere çiftinin çarpımı."),
    ("donem", "Dönem parçaları", "aile",
     "Pencerelerin arasında kalan her dönemin kendi değeri (7 günlük eksi 3 günlük: 4. ile 7. gün)."),
    ("donem_pay", "Dönem payları", "aile",
     "Her dönemin en uzun pencere toplamındaki payı."),
    ("donem_oran", "Dönem oranları", "aile",
     "Sıradaki iki dönemin günlük ortalamalarının oranı (yeni dönem bölü bir önceki dönem)."),
    ("en_yogun", "En yoğun dönemin payı", "aile",
     "Pencereler arasındaki dönemlerden en yoğun olanın en uzun pencere toplamındaki payı."),
    # Kolon ciftleri
    ("net", "Net (fark)", "cift", "İki kolonun farkı (gelen eksi giden gibi)."),
    ("cift_oran", "Oran", "cift", "İki kolonun oranı (gelen / giden gibi)."),
    ("ort", "Ortalama tutar (tutar / adet)", "cift", "Tutarın adede bölümü."),
    ("pay", "Pay (alt kırılım / toplam)", "cift", "Alt kırılımın toplam içindeki payı."),
    ("carpim", "Çarpım", "cift", "İki kolonun çarpımı; iki etkinin birlikte görülmesi."),
    ("cift_toplam", "Toplam", "cift", "İki kolonun toplamı."),
    ("kesisim", "Kategori kesişimi", "cift",
     "İki kategorik kolonun birleşimi; hedef iki sınıflıysa WoE'si, değilse frekansı."),
    ("yogunlasma", "Yoğunlaşma (HHI ve en büyük pay)", "cift",
     "Bir toplamın alt kırılımları arasında payların karelerinin toplamı ve en büyük pay."),
    # Kategorik
    ("frekans", "Frekans kodlama", "kategorik", "Kategorinin eğitim satırlarındaki payı."),
    ("onehot", "One-hot", "kategorik", "Az değerli kolonda her değer için 1/0 kolonu."),
    ("woe", "WoE", "kategorik",
     "Kategorinin olay olmayan / olay payı logaritması; eğitimde kat dışı (5 kat)."),
    ("hedef_ort", "Hedef ortalaması", "kategorik",
     "Kategorinin yumuşatılmış hedef oranı; eğitimde kat dışı (5 kat)."),
    # Satir
    ("eksik_sayi", "Satırdaki eksik sayısı ve oranı", "satir",
     "Satırda boş olan kolon sayısı ve oranı (eksik bilgi profili)."),
    # Hedefe bakan dilimler (sayisal kolon ve kolon cifti)
    ("dilim_woe", "Dilimin risk puanı", "tekli", "Değer dilimlere bölünür, her dilim risk puanına çevrilir."),
    ("hucre", "İki kolonun birlikte risk puanı", "cift", "İki kolonun dilimlerinin kesiştiği hücrenin risk puanı."),
    # Cok kolonlu (kolonlar birlikte): pencere ailesi, modelin en cok kullandigi kolonlar, satir
    ("kume", "Benzer müşteri kümesine uzaklık", "coklu", "Kolonlara birlikte bakan kümelerin merkezine uzaklık."),
    ("kume_hedef", "Kümenin temerrüt oranı", "coklu", "Müşterinin kümesindeki temerrüt oranı."),
    ("svd", "Ana bileşenler", "coklu", "Kolonların birlikte değişimini özetleyen bileşenler."),
    ("aykiri", "Tipik müşteriden uzaklık", "coklu", "Değerlerin tipik değerlerden uzaklığı."),
    ("izo", "İzolasyon ormanı puanı", "coklu", "Rastgele ağaçlarla sıra dışılık puanı."),
    # Kategorik ile sayisal birlikte: sayisalin, musterinin kategorisindeki ozeti
    ("grup_ort", "Kategorideki ortalama", "kxs", "Sayısal kolonun, müşterinin kategorisindeki ortalaması."),
    ("grup_sapma", "Kategorideki yayılım", "kxs", "Sayısal kolonun, müşterinin kategorisindeki standart sapması."),
    ("grup_maks", "Kategorideki en büyük değer", "kxs", "Sayısal kolonun, müşterinin kategorisindeki en büyük değeri."),
    ("grup_hucre", "Kategori ve dilimin birlikte risk puanı", "kxs", "Kategorinin ve sayısal kolonun diliminin kesiştiği hücrenin risk puanı."),
    # Tarih ve metin kolonlari
    ("tarih_parca", "Tarih parçaları", "tarih", "Tarihin ayı, haftanın günü, ayın günü, çeyreği ve ay sonu bayrağı."),
    ("metin_bicim", "Metnin biçimi", "metin", "Metnin uzunluğu, sözcük sayısı ve rakam payı."),
    # Musteri basina birden cok donem varsa (panel veri)
    ("gecikme", "Önceki dönem değeri ve değişim", "tekli", "Müşterinin bir önceki dönemdeki değeri ve ondan farkı."),
    ("kayan", "Son üç dönemin ortalaması", "tekli", "Müşterinin son üç dönemdeki ortalaması ve değerin ona oranı."),
]
KATALOG_HARITA = {k: {"kod": k, "ad": a, "grup": g, "aciklama": c} for k, a, g, c in KATALOG}

# Kartin "Dönüşümler ne yapar?" tablosu: ne yapar, örnek, ne zaman işe yarar.
ACIKLAMA_UZUN = {
    "kare": ("Değerin karesi (polinom terimi); ham değerle birlikte kullanılır.",
             "Yaş 20 iken 400, 60 iken 3.600: risk hem gençte hem yaşlıda yüksekse.",
             "Doğrusal modelde U şekilli ilişki (ağaç kendisi bulur)."),
    "isaret": ("Değer negatifse eksi 1, sıfırsa 0, pozitifse 1.", "Net akış eksiyse eksi 1.",
               "Yönün kendisi bilgi taşıyorsa."),
    "sifir": ("Değer sıfırsa 1, değilse 0.", "Hiç işlem yoksa 1.",
              "Sıfır çok sık ise hiç işlem yok ile az işlem ayrımı için."),
    "esik": ("Değer verilen eşiğin üstündeyse (ya da altındaysa) 1, değilse 0.",
             "Gecikme günü 30 ve üstüyse 1.", "İş kuralı eşiği olan kolonda (skorkart)."),
    "dilim": ("Eğitim satırlarına göre 10 eşit kalabalıklı dilimin numarası.",
              "En düşük %10 dilim 1, en yüksek %10 dilim 10.", "Doğrusal olmayan ilişkiyi kaba gruplarla yakalar."),
    "segment": ("Değerin kendi segmenti (ör. müşteri tipi) içindeki yüzdeliği ve z-skoru.",
                "KOBİ içinde yüksek ama bireyselde sıradan bakiye.", "Segmentler arası ölçek farkı varsa."),
    "oran": ("Kısa pencere bölü gün sırasında bir sonraki uzun pencere (eski 02.2'deki ratio). Yalnız "
             "sıradaki çiftler; bütün çiftler için Oran (bütün pencere çiftleri).",
             "Son 7 gün 300, son 30 gün 600 iken 0,5: harcamanın yarısı son haftada.",
             "Son dönemdeki hızlanma ya da yavaşlama."),
    "fark": ("Kısa pencere eksi gün sırasında bir sonraki uzun pencere (eski 02.2'deki delta). Birikimli "
             "pencerede değer sıfır ya da eksidir: aradaki dönemin eksi işaretlisi.", "Son 30 gün eksi son 90 gün.",
             "Mutlak değişim."),
    "norm": ("Pencerelerin günlük ortalamalarının oranı: (kısa / gün) bölü (uzun / gün).",
             "Son 7 gün günde 50, son 30 gün günde 20 iken 2,5: son hafta normalin 2,5 katı.",
             "Pencere uzunluğu farkı giderilmiş hızlanma; oran'dan daha yorumlanabilir."),
    "buyume": ("Kısa pencere, uzun pencerenin geri kalanında aynı uzunluğa düşen değere göre ne kadar büyüdü.",
               "Son 30 gün 900, önceki 60 gün 1.200 (30 güne 600) iken büyüme 0,5 (%50).",
               "Toplanabilir ölçüde dönemden döneme artış."),
    "egim": ("Günlük ortalamanın pencere uzunluğuna göre eğimi (en az 3 pencere).",
             "Eğim negatifse son dönem daha yoğun, pozitifse azalıyor.", "Eğilimin yönü ve gücü."),
    "dk": ("Pencerelerin günlük ortalamalarının standart sapması bölü ortalaması.",
           "Düzenli harcayan müşteride küçük, ani sıçramada büyük.", "Davranışın düzensizliği."),
    "net": ("İki kolonun farkı.", "Gelen 5.000, giden 7.000 iken net akış eksi 2.000.",
            "Gelen ve giden gibi yön çiftinde."),
    "cift_oran": ("İki kolonun oranı.", "Gelen / giden 0,7.", "Gelen ve giden gibi yön çiftinde."),
    "ort": ("Tutarın adede bölümü.", "30 günde 10 işlem, 3.000 TL iken işlem başına 300.",
            "Tutar ve adet çiftinde."),
    "pay": ("Alt kırılımın toplam içindeki payı.", "Gece işlem adedi / toplam işlem adedi.",
            "Alt kırılım ve toplam çiftinde."),
    "frekans": ("Kategorinin eğitim satırlarındaki payı.", "İstanbul %18 ise 0,18.",
                "Kategorik kolonu sayıya çevirir; nadir ve yaygın kategori ayrımı."),
    "onehot": ("Her değer için ayrı 1/0 kolonu.", "SEGMENT BIREYSEL, KOBI için iki kolon.",
               "Az değerli kategorik kolonda."),
    "woe": ("ln(olay olmayan payı / olay payı); eğitimde kat dışı.", "Riskli ilde eksi, güvenli ilde artı.",
            "Hedef iki sınıflıysa kategorik kolonun risk bilgisini tek sayıya taşır."),
    "hedef_ort": ("Kategorinin yumuşatılmış hedef oranı; eğitimde kat dışı.", "İldeki temerrüt oranı %4.",
                  "Çok değerli kategorik kolonda."),
    "eksik_sayi": ("Satırda boş olan kolon sayısı ve oranı.", "60 kolondan 12'si boşsa 12 ve 0,2.",
                   "Eksik bilgi profili (yeni müşteri, ürünü olmayan)."),
    "kova": ("Değerler iş kuralı sınırlarıyla kovalara bölünür; kova numarası.",
             "Gecikme günü sınırları 1, 30, 60, 90: 0 gün kova 1, 45 gün kova 3.",
             "Skorkartta iş kuralından gelen aralıklar."),
    "grup_oran": ("Değer bölü kendi segmentinin medyanı (eğitim satırlarından).",
                  "KOBİ medyan bakiyesi 50.000 iken 100.000 bakiye 2 olur.",
                  "Segmentler arası ölçek farkı varsa (tek model)."),
    "ardisik": ("Pencerelerin arasında kalan dönemlerde günlük ortalama, en eski dönemden en yeniye "
                "kaç kez arttı.", "90 ile 30, 30 ile 7, 7 ile 3 gün arasında hep artış: 2.",
                "Süreklilik gösteren artış ya da azalış."),
    "oran_tum": ("Ailenin bütün pencere çiftlerinde kısa pencere bölü uzun pencere. Sıradaki çiftler "
                 "Oran ile aynıdır; burada atlanan çiftler de üretilir.",
                 "3, 7, 30, 90 günlük ailede 6 kolon: 3/7, 3/30, 3/90, 7/30, 7/90, 30/90.",
                 "Hızlanmanın hangi ufukta (son günler ya da son aylar) görüldüğü önemliyse."),
    "fark_tum": ("Ailenin bütün pencere çiftlerinde kısa pencere eksi uzun pencere.",
                 "3, 7, 30, 90 günlük ailede 6 kolon.",
                 "Mutlak değişimin hangi ufukta olduğu önemliyse."),
    "donem": ("Birikimli pencerelerin arasında kalan her dönemin kendi değeri: uzun pencere eksi bir önceki "
              "kısa pencere.", "3 ve 7 günlük adet 5 ve 9 ise 4. ile 7. gün arası 4.",
              "Pencereler birbirini içerdiğinde (7 gün 3 günü kapsar) dönemleri ayırmak için."),
    "donem_pay": ("Her dönemin (ilk pencere dahil) en uzun pencere toplamındaki payı.",
                  "90 günlük 100 işlemin 30'u 31. ile 90. gün arasındaysa o dönemin payı 0,3.",
                  "İşlemin hangi döneme yığıldığı."),
    "donem_oran": ("Sıradaki iki dönemin günlük ortalamalarının oranı: yeni dönem bölü bir önceki dönem. "
                   "(3 gün eksi 7 gün) bölü (3 gün eksi 14 gün) gibi farkların oranıyla aynı sırayı verir.",
                   "1. ile 3. gün günde 2, 4. ile 7. gün günde 1 ise oran 2.",
                   "Son dönemin hemen önceki döneme göre hızlanması."),
    "en_yogun": ("Pencerelerin arasında kalan dönemlerden en yoğun olanın en uzun pencere toplamındaki payı.",
                 "90 günlük harcamanın %70'i son 7 günde ise 0,7.", "Tek seferlik sıçrama."),
    "carpim": ("İki kolonun çarpımı.", "Yeni müşteri bayrağı × limit kullanımı.",
               "Doğrusal modelde etkileşim (ağaç kendisi bulur)."),
    "kesisim": ("İki kategorik kolonun birleşik değeri; WoE ya da frekansla sayıya çevrilir.",
                "Ürün × kanal: KART_MOBIL, KART_SUBE.", "İki kategorinin birlikte risk taşıması."),
    "yogunlasma": ("Alt kırılımların paylarının karelerinin toplamı (HHI) ve en büyük pay.",
                   "Harcamanın %90'ı tek kanaldaysa HHI 0,82, en büyük pay 0,9.",
                   "Kanal, ürün, karşı taraf yoğunlaşması."),
}

# KARAR ASAMALARI: once kolonun kendi donusumu, sonra aile ici (pencere ve
# icerik), en son aileler arasi.
ASAMA = {}
for _k in ("kare", "kup", "log", "islog", "karekok", "ters", "yeo", "winsor", "rank", "isaret", "sifir", "esik",
           "dilim", "kova", "frekans", "onehot", "woe", "hedef_ort"):
    ASAMA[_k] = 1
for _k in ("oran", "fark", "norm", "buyume", "egim", "dk", "ardisik", "en_yogun", "oran_tum", "fark_tum",
           "toplam_tum", "carpim_tum", "donem", "donem_pay", "donem_oran"):
    ASAMA[_k] = 2
for _k in ("net", "cift_oran", "ort", "pay", "carpim", "cift_toplam", "kesisim", "yogunlasma", "segment",
           "grup_oran", "eksik_sayi", "hucre"):
    ASAMA[_k] = 3
ASAMA["dilim_woe"] = 1
for _k in ("kume", "kume_hedef", "svd", "aykiri"):       # ailede aile ici; satir duzeyinde 3. adim
    ASAMA[_k] = 2
for _k in ("tarih_parca", "metin_bicim", "gecikme", "kayan"):
    ASAMA[_k] = 1
for _k in ("grup_ort", "grup_sapma", "grup_maks", "grup_hucre", "izo"):
    ASAMA[_k] = 3
ASAMA_ADI = {1: "1. Kolonun kendi dönüşümü", 2: "2. Aile içi üretim",
             3: "3. Aileler arası üretim"}

# ---------------------------------------------------------------------------
# SADE ADLAR VE ACIKLAMALAR: hic bilmeyenin anlayacagi ad, ne yaptigi, bir
# kolon uzerinden ornek, ne zaman ise yaradigi ve iki model turunde ne
# anlama geldigi. Eski adlar sohbette taninmaya devam eder (ESKI_AD).
# ---------------------------------------------------------------------------
ESKI_AD = {k: a for k, a, _g, _c in KATALOG}
_OLCEK = ("Doğrusal modelde ölçeği düzeltir; ağaç modeli yalnız sıralamaya baktığı için etkilemez ama "
          "zarar da vermez.")
_IKI = "İki model türünde de yeni bilgi verir."
_ETK = "Doğrusal modelde gerekir; ağaç modeli bunu kendisi bulur, ağaçta zararsızdır."
_EGRI = ("Doğrusal modelde ilişkinin biçimini değiştirir (eğriyi düzeltir); ağaç modeli yalnız sıralamaya "
         "baktığı için etkilenmez. Değer katıp katmadığı ölçümle görülür.")
SADE = {
    "cift_toplam": ("İki kolonun toplamı", "İki kolonu toplar.", "Giden tutar artı gelen tutar: toplam hareket.",
                    "İki ölçünün birlikte büyüklüğü önemliyse (doğrusal modelde iki kolonun toplamı yeni bilgi "
                    "vermez; ağaçta verebilir).", _IKI),
    "kup": ("Küp alma", "Değerin küpünü ekler; kare ile birlikte eğrinin yönünü de yakalar.",
            "Değer 2 iken 8, eksi 2 iken eksi 8.", "İlişki tek yönde ama hızlanarak artıyorsa.", _EGRI),
    "log": ("Logaritma", "Değerin logaritmasını alır: ln(1 + değer). Çok büyük değerler birbirine yaklaşır.",
            "Tutar 1.000 iken 6,9; 1.000.000 iken 13,8.", "Tutar, bakiye, adet gibi sağa çarpık kolonlarda.", _EGRI),
    "islog": ("İşaretli logaritma", "Negatif değeri de olan kolonda işareti koruyarak logaritma alır.",
              "Net akış eksi 1.000 iken eksi 6,9; 1.000 iken 6,9.", "Fark ve net akış gibi iki yönlü, çarpık kolonlarda.", _EGRI),
    "karekok": ("Karekök", "Değerin karekökünü alır; logaritmadan daha yumuşak sıkıştırır.",
                "Adet 4 iken 2; 100 iken 10.", "Adet gibi sağa çarpık ama sıfırı çok olan kolonlarda.", _EGRI),
    "ters": ("Tersi (1 bölü değer)", "1 bölü değer; küçük değerler arasındaki farkı büyütür. Sıfırda boş kalır.",
             "Gün sayısı 1 iken 1; 10 iken 0,1.", "Etki küçük değerlerde yoğunsa (süre, sıklık).", _EGRI),
    "yeo": ("Yeo-Johnson", "Dağılımı simetriğe yaklaştıran güç dönüşümü; gücü eğitim satırlarından öğrenilir. "
            "Negatif değerde de çalışır.", "Çarpık bir tutar kolonu çan eğrisine yaklaşır.",
            "Logaritma ya da karekökten hangisinin uygun olduğu belli değilse.", _EGRI),
    "winsor": ("Uç değerleri kırpma", "Eğitimdeki %1 ve %99 sınırlarının dışında kalan değerleri sınıra çeker.",
               "Tek bir satırdaki 5 milyarlık tutar %99 sınırına iner.", "Birkaç aşırı değer ilişkiyi bozuyorsa.", _EGRI),
    "rank": ("Yüzdelik sıra", "Değerin eğitim dağılımında kaçıncı yüzdelikte olduğunu yazar (0 ile 1 arası).",
             "Medyandaki değer 0,5 olur.", "Değerin büyüklüğü değil sırası önemliyse.", _EGRI),
    "toplam_tum": ("Bütün pencere çiftlerinin toplamı", "Her pencere çiftini toplar.",
                   "Son 3 gün artı son 30 gün.", "İki ufkun birlikte büyüklüğü önemliyse (doğrusal modelde "
                   "iki kolonun toplamı yeni bilgi vermez; ağaçta verebilir).", _IKI),
    "carpim_tum": ("Bütün pencere çiftlerinin çarpımı", "Her pencere çiftini çarpar.",
                   "Son 3 gün çarpı son 30 gün.", "İki ufuk birlikte yüksekse risk ayrıca artıyorsa.", _IKI),
    "kare": ("Kare alma", "Değerin karesini ekler; risk hem çok düşük hem çok yüksek değerde artıyorsa "
             "(U şekli) bunu yakalar.", "Müşteri yaşı 20 iken 400, 60 iken 3.600: hem gençte hem yaşlıda "
             "yüksek riski doğrusal model görebilir.", "U şeklinde ilişki beklenen kolonlarda (yaş, kullanım "
             "oranı).", _ETK),
    "isaret": ("Artı, eksi ya da sıfır", "Değer eksi ise eksi 1, sıfırsa 0, artı ise 1 olan kolon ekler.",
               "Net akış eksi 300 ise eksi 1: müşteri bu dönemde para kaybetmiş.",
               "Eksi değerin kendisinin anlamlı olduğu kolonlarda (net akış, bakiye).", _IKI),
    "sifir": ("Sıfır mı bayrağı", "Değer sıfırsa 1, değilse 0 olan kolon ekler.",
              "Son 30 günde hiç giden işlemi olmayan müşteri 1 alır: 'hiç işlem yok' ayrı bir davranıştır.",
              "Sıfırın payı %1 ile %99 arasında olan kolonlarda.", _ETK),
    "esik": ("Eşik bayrağı (iş kuralı)", "Değer verilen eşiğin üstündeyse (ya da altındaysa) 1 olan kolon "
             "ekler; eşik iş kuralından gelir.", "En büyük gecikme günü 30 ve üstüyse 1: '30 gün gecikme' "
             "kuralı.", "Açıklamadan ya da iş kuralından bilinen bir eşik varsa.", _ETK),
    "dilim": ("Ondalık dilim (10 eşit grup)", "Değeri, eğitimde 10 eşit sayıda müşteriye bölünmüş "
              "gruplardan hangisinde olduğuna çevirir (1 ile 10).", "Son 30 gün giden tutarı en düşük %10'da "
              "olan müşteri 1, en yüksek %10'da olan 10 alır.", "Doğrusal olmayan ilişkiyi kaba gruplarla "
              "yakalamak için.", _OLCEK),
    "kova": ("İş kuralı aralıkları", "Değeri sizin verdiğiniz sınırlarla aralıklara böler, aralık numarasını "
             "yazar.", "Gecikme günü sınırları 1, 30, 60, 90: 0 gün 1. aralık, 45 gün 3. aralık.",
             "Skorkartta iş kuralından gelen aralıklar istendiğinde.", _ETK),
    "segment": ("Segment içindeki yeri", "Değerin kendi segmentindeki (bireysel, KOBİ gibi) yüzdeliğini ve "
                "ortalamadan sapmasını iki kolon olarak ekler.", "50.000 bakiye KOBİ'ler içinde %30'luk "
                "dilimde, bireysellerde %95'lik dilimde olabilir: aynı tutar segmentine göre farklı anlam "
                "taşır.", "Segmentler arasında ölçek farkı varken tek model kurulacaksa.", _IKI),
    "grup_oran": ("Segment medyanına oran", "Değeri kendi segmentinin medyanına böler.",
                  "KOBİ'lerin medyan bakiyesi 50.000 iken 100.000 bakiyeli KOBİ 2 alır: segmentinin iki katı.",
                  "Segmentler arasında ölçek farkı varken tek model kurulacaksa.", _IKI),
    "oran": ("Kısa dönem bölü uzun dönem (yan yana pencereler)", "Ailede gün sırasıyla yan yana iki "
             "pencereyi böler (3 günlük bölü 7 günlük, 7 günlük bölü 14 günlük gibi).",
             "Son 7 günde 3, son 30 günde 10 işlem: 3 bölü 10 = 0,3; işlemlerin %30'u son haftada, hızlanma "
             "var.", "Son dönemdeki hızlanma ya da yavaşlama riskle ilişkiliyse.", _IKI),
    "fark": ("Kısa dönem eksi uzun dönem (yan yana pencereler)", "Ailede yan yana iki pencerenin farkı "
             "(3 günlük eksi 7 günlük gibi).", "Son 7 günde 3, son 30 günde 10 işlem: 3 eksi 10 = eksi 7, "
             "yani 8. ile 30. gün arasında 7 işlem.", "Mutlak değişimin büyüklüğü önemliyse.", _IKI),
    "norm": ("Günlük ortalamaların oranı", "Kısa pencerenin günlük ortalamasını uzun pencerenin günlük "
             "ortalamasına böler; 1'den büyükse son günlerde hızlanma var.", "Son 7 günde 7 işlem (günde 1), "
             "son 30 günde 15 işlem (günde 0,5): 2, son hafta iki kat hızlı.", "Pencere uzunlukları farklıyken "
             "hızı karşılaştırmak için. Aynı çiftteki 'kısa dönem bölü uzun dönem' ile aynı bilgidir, yalnız "
             "okunuşu farklıdır; ikisi birlikte seçilmez.", _IKI),
    "buyume": ("Önceki döneme göre büyüme", "Kısa pencereyi, uzun pencerenin geri kalanında aynı uzunluğa "
               "düşen değerle karşılaştırır.", "Son 7 günde 14 işlem, önceki 23 günde 23 işlem (7 güne 7 "
               "düşer): (14 eksi 7) bölü 7 = 1, yani %100 artış.", "Adet ve tutar gibi toplanabilir "
               "ölçülerde dönemsel büyüme önemliyse.", _IKI),
    "egim": ("Eğilim (artıyor mu, azalıyor mu)", "Ailenin bütün pencerelerindeki günlük ortalamalara doğru "
             "uydurur, eğimini yazar.", "Günlük işlem son 3 günde 2, son 7 günde 1,5, son 30 günde 1, son 90 "
             "günde 0,5 ise eğim artı: işlem giderek artıyor.", "En az 3 pencere varken uzun vadeli yön "
             "önemliyse.", _IKI),
    "dk": ("Düzensizlik (değişkenlik katsayısı)", "Pencerelerin günlük ortalamalarının standart sapması "
           "bölü ortalaması.", "Her dönemde günde 1 işlem yapan müşteride 0'a yakın; bir dönem 10, bir dönem "
           "0 yapanda büyük.", "Düzenli ve düzensiz davranışı ayırmak için.", _IKI),
    "ardisik": ("Art arda artış sayısı", "Pencerelerin arasında kalan dönemlerde, eskiden yeniye günlük "
                "ortalamanın kaç kez arttığı.", "61. ile 90. gün arası günde 0,5, 31. ile 60. gün 1, son 30 "
                "gün 2 işlem: 2 kez art arda artış.", "Sürekli artan ya da azalan davranış önemliyse.", _IKI),
    "en_yogun": ("En yoğun dönemin payı", "Pencerelerin arasında kalan dönemlerden en yoğun olanın en uzun "
                 "penceredeki toplam içindeki payı.", "90 günlük 100 işlemin 70'i son 7 gündeyse 0,7: tek "
                 "seferlik sıçrama.", "Ani sıçramaları yakalamak için.", _IKI),
    "oran_tum": ("Bütün pencere çiftlerinin oranı", "Yalnız yan yana olanları değil, her kısa pencereyi her "
                 "uzun pencereye böler (3 günlük bölü 90 günlük gibi).", "Son 3 gün bölü son 90 gün: çok kısa "
                 "vadeli hızlanma; son 30 gün bölü son 360 gün: yılın içinde son ay.", "Hızlanmanın hangi "
                 "ufukta görüldüğü önemliyse; kolon sayısı çok olur (8 pencerede 28).", _IKI),
    "fark_tum": ("Bütün pencere çiftlerinin farkı", "Her kısa pencereden her uzun pencereyi çıkarır.",
                 "Son 3 gün eksi son 90 gün gibi bütün çiftler (8 pencerede 28 kolon).",
                 "Mutlak değişimin hangi ufukta olduğu önemliyse.", _IKI),
    "donem": ("Dönem dilimleri", "Birikimli pencerelerin arasında kalan her dönemin kendi değeri (7 günlük "
              "eksi 3 günlük = 4. ile 7. gün arası).", "Son 3 günde 2, son 7 günde 5 işlem: 4. ile 7. gün "
              "arasında 3 işlem.", "Pencereler birbirini içeriyorsa (7 gün 3 günü kapsar) dönemleri ayrı "
              "görmek için.", _IKI),
    "donem_pay": ("Dönem dilimlerinin payı", "Her dönem diliminin en uzun penceredeki toplam içindeki payı.",
                  "90 günde 100 işlem, 31. ile 90. gün arasında 30: o dilimin payı 0,3.",
                  "İşlemin hangi döneme yığıldığını görmek için.", _IKI),
    "donem_oran": ("Yan yana dönem dilimlerinin oranı", "Yan yana iki dönem diliminin günlük ortalamalarını "
                   "böler (yeni dilim bölü önceki dilim).", "1. ile 3. gün arası günde 2, 4. ile 7. gün arası "
                   "günde 1 işlem: 2, son günler iki kat hızlı. (3 gün eksi 7 gün) bölü (3 gün eksi 14 gün) "
                   "gibi farkların oranıyla aynı sırayı verir.", "Son dilimin hemen önceki dilime göre "
                   "hızlanması önemliyse.", _IKI),
    "net": ("Net akış (gelen eksi giden)", "Gelen ile giden çiftinde gelen eksi giden.",
            "Son 30 gün gelen havale 10.000, giden 12.000: net eksi 2.000.",
            "Para giriş çıkış dengesi riskle ilişkiliyse.", _IKI),
    "cift_oran": ("İki kolonun oranı", "Bir kolonu diğerine böler (gelen bölü giden, harcama bölü limit "
                  "gibi).", "Kart harcaması 8.000, limit 10.000: 0,8, limitin %80'i kullanılmış.",
                  "Anlamlı bir oran oluşturan kolon çiftlerinde.", _IKI),
    "ort": ("İşlem başına ortalama tutar", "Tutar bölü adet.", "Son 30 günde 10 işlemde 5.000: işlem başına "
            "500.", "Tutar ve adet kolonları birlikte varsa.", _IKI),
    "pay": ("Alt kırılımın toplamdaki payı", "Bir alt kırılımı (mobil işlem gibi) kendi toplamına böler.",
            "Toplam 100 işlemin 80'i mobilden: mobil payı 0,8.", "Kanal, ürün gibi kırılımlar ve toplamı "
            "varsa.", _IKI),
    "carpim": ("İki kolonun çarpımı", "İki kolonun etkisinin birlikte görüldüğü kolon.", "Yeni müşteri "
               "bayrağı (1) çarpı limit kullanımı (0,9) = 0,9: yalnız yeni müşterilerde yüksek kullanım.",
               "İki etkinin birlikte riski artırdığı düşünülüyorsa.", _ETK),
    "kesisim": ("İki kategorinin birleşimi", "İki kategorik kolonun değerlerini birleştirir (KART ve MOBİL: "
                "KART|MOBİL), sonra risk puanına ya da sıklığa çevirir.", "Kart ürünü mobil kanalda ayrı, "
                "şubede ayrı risk taşıyorsa bunu yakalar.", "İki kategorinin birlikte anlam taşıdığı "
                "durumlarda.", _IKI),
    "yogunlasma": ("Tek kanala yoğunlaşma", "Bir toplamın alt kırılımlarının (kanal, ürün) paylarının "
                   "karelerinin toplamı ve en büyük pay.", "Harcamanın %90'ı tek kanaldaysa en büyük pay 0,9; "
                   "yoğunlaşma yüksek.", "Kanal, ürün, karşı taraf dağılımı önemliyse.", _IKI),
    "frekans": ("Kategorinin sıklığı", "Her kategoriyi eğitim verisindeki payına çevirir.", "Şehir İstanbul "
                "müşterilerin %20'siyse 0,2; nadir şehirler küçük sayı alır.", "Kategorik kolonu hedefe "
                "bakmadan sayıya çevirmek için.", _IKI),
    "onehot": ("Her kategori için ayrı 0/1 kolon", "Her değer için 'bu değer mi' kolonu ekler.", "Segment "
               "BİREYSEL, KOBİ, TİCARİ ise üç kolon: KOBİ müşterisinde yalnız KOBİ kolonu 1.",
               "En çok 10 değerli kategorik kolonlarda.", _ETK),
    "woe": ("Kategorinin risk puanı (WoE)", "Her kategoriyi, o kategoride temerrüt edenlerin ve etmeyenlerin "
            "oranından hesaplanan risk puanına çevirir; eğitimde kat dışı hesaplanır.", "Temerrüt oranı "
            "ortalamanın üstündeki şehir eksi, altındaki artı puan alır.", "Hedef iki sınıflıysa (temerrüt "
            "var ya da yok); skorkartın standart yolu.", _IKI),
    "hedef_ort": ("Kategorinin temerrüt oranı", "Her kategoriyi o kategorideki temerrüt oranına çevirir; az "
                  "gözlemli kategoriler genel orana çekilir; eğitimde kat dışı hesaplanır.", "İstanbul'da "
                  "temerrüt %3, Ankara'da %2 ise 0,03 ve 0,02.", "Hedef iki sınıflıysa.", _IKI),
    "eksik_sayi": ("Satırdaki boş alan sayısı", "Her müşteri satırında kaç kolonun boş olduğunu ve oranını "
                   "yazar.", "60 kolondan 12'si boş müşteri: 12 ve 0,2; yeni ya da ürünü olmayan müşteri "
                   "olabilir.", "Eksik bilginin kendisi riskle ilişkiliyse.", _IKI),
    "dilim_woe": ("Dilimin risk puanı", "Değeri eğitimde 10 eşit sayıda müşteriye bölünmüş dilimlere ayırır ve "
                  "her dilimi o dilimdeki temerrüt oranından hesaplanan risk puanına çevirir; boş değer ayrı "
                  "dilimdir; eğitimde kat dışı hesaplanır.", "Riski yüksek dilim eksi, düşük dilim artı puan "
                  "alır; risk değerle düz bir çizgide artmasa da yakalanır.", "Risk değerle düzgün artıp "
                  "azalmıyorsa (ortada düşük, uçlarda yüksek gibi); skorkartın standart yolu.", _ETK),
    "hucre": ("İki kolonun birlikte risk puanı", "İki kolonu dörder dilime böler; iki dilimin kesiştiği her "
              "hücreyi o hücredeki temerrüt oranından hesaplanan risk puanına çevirir; eğitimde kat dışı "
              "hesaplanır.", "Birinci kolonu düşük, ikincisi yüksek olan hücre eksi puan alır: iki kolona tek "
              "tek bakınca görünmeyen birlikte etki yakalanır.", "İki kolonun etkisi birbirine bağlıysa ve "
              "oran ya da fark bunu tam vermiyorsa.", _IKI),
    "kume": ("Benzer müşteri kümesine uzaklık", "Kolonlara birlikte bakarak müşterileri 4 kümeye ayırır "
             "(eğitim satırlarından) ve her müşterinin her kümenin merkezine uzaklığını yazar.", "Bütün "
             "pencerelerde az hareketli müşteriler bir küme, son günlerde hareketi artanlar başka bir küme "
             "olur.", "Kolonların tek tek değil, birlikte çizdiği profil önemliyse.", _IKI),
    "kume_hedef": ("Kümenin temerrüt oranı", "Müşteriyi en yakın olduğu kümeye atar ve o kümedeki temerrüt "
                   "oranını yazar; eğitimde kat dışı hesaplanır.", "Bir kümede temerrüt %6, ötekinde %2 ise "
                   "0,06 ve 0,02.", "Profil kümeleri riskte belirgin ayrışıyorsa.", _IKI),
    "svd": ("Ana bileşenler", "Kolonların birlikte değişimini en iyi özetleyen birkaç yeni kolon üretir "
            "(eğitim satırlarından): ilki genel düzeyi, sonrakiler kolonlar arasındaki farkı taşır.",
            "8 pencereli bir ailede birinci bileşen genel hacim, ikincisi yakın dönem ile uzak dönemin farkı "
            "olur.", "Kolonlar birbirine çok benziyorsa ve aradaki küçük farklar bilgi taşıyorsa.",
            "Doğrusal modelde kaynak kolonların doğrusal birleşimidir, yeni bilgi vermez; ağaç modelinde eğik "
            "ayrımı kolaylaştırabilir."),
    "aykiri": ("Tipik müşteriden uzaklık", "Müşterinin kolonlardaki değerlerinin eğitimdeki tipik değerlerden "
               "ne kadar uzak olduğunu tek sayıyla yazar; satır düzeyinde ayrıca kaç kolonda uç değer olduğunu "
               "sayar.", "Bütün kolonlarda ortalamaya yakın müşteri 0'a yakın, birkaç kolonda çok sıra dışı "
               "müşteri yüksek değer alır.", "Sıra dışı profilin kendisi riskle ilişkiliyse.", _IKI),
    "izo": ("İzolasyon ormanı puanı", "Rastgele kolon ve rastgele eşiklerle kurulan ağaçlarda müşterinin ne kadar "
            "çabuk tek başına kaldığına bakar (ağaçlar eğitim satırlarından): çabuk ayrılan müşteri sıra dışıdır, "
            "puanı 1'e yakındır.", "Çoğu müşteriye benzeyen müşteri 0,4 civarında, kolonlarının birleşimi çok "
            "ender olan müşteri 0,7 ve üstünde puan alır.", "Sıra dışılık tek tek kolonlarda değil, kolonların "
            "ender görülen birleşiminde ise («Tipik müşteriden uzaklık» bunu yakalamaz).", _IKI),
    "grup_ort": ("Kategorideki ortalama", "Sayısal kolonun, müşterinin kategorik değerindeki (şehir, meslek gibi) "
                 "eğitim satırlarında ortalamasını yazar.", "Şehri A olan herkese A şehrindeki ortalama gelir "
                 "yazılır.", "Kategorinin riski, o kategorideki tipik sayısal düzeyle ilişkiliyse.",
                 "Kategorinin sayıyla yeniden kodlanmasıdır; iki model türünde de kategorinin kendi risk puanıyla "
                 "aynı bilgiyi verebilir, ölçüm karar verir."),
    "grup_sapma": ("Kategorideki yayılım", "Sayısal kolonun, müşterinin kategorik değerindeki eğitim satırlarında "
                   "standart sapmasını yazar.", "Geliri birbirine yakın bir meslek grubunda küçük, çok değişen "
                   "bir grupta büyük değer.", "Kategorinin içindeki çeşitlilik riskle ilişkiliyse.",
                   "Kategorinin sayıyla yeniden kodlanmasıdır; ölçüm karar verir."),
    "grup_maks": ("Kategorideki en büyük değer", "Sayısal kolonun, müşterinin kategorik değerindeki eğitim "
                  "satırlarında en büyük değerini yazar.", "Şehri A olan herkese A şehrinde görülen en yüksek "
                  "tutar yazılır.", "Kategorideki uç değerin varlığı riskle ilişkiliyse.",
                  "Kategorinin sayıyla yeniden kodlanmasıdır; ölçüm karar verir."),
    "grup_hucre": ("Kategori ve dilimin birlikte risk puanı", "Sayısal kolonu dört dilime böler; müşterinin "
                   "kategorik değeri ile diliminin kesiştiği her hücreyi o hücredeki temerrüt oranından hesaplanan "
                   "risk puanına çevirir; eğitimde kat dışı hesaplanır.", "Aynı gelir dilimi bir şehirde düşük, "
                   "başka bir şehirde yüksek riskliyse hücreler farklı puan alır.", "Sayısal kolonun etkisi "
                   "kategoriye göre değişiyorsa.", _IKI),
    "tarih_parca": ("Tarih parçaları", "Tarihin ayını, haftanın gününü, ayın gününü, çeyreğini, ayın son günü, "
                    "hafta sonu, ayın ilk 5 günü ve sabit tarihli resmi tatil olup olmadığını ayrı kolonlara "
                    "yazar. Yıl üretilmez (dönemle birlikte kayar); dini bayramlar dahil değildir.",
                    "31 Ocak 2024 Çarşamba: ay 1, haftanın günü 2, ayın günü 31, çeyrek 1, ay sonu 1.",
                    "Davranış takvime bağlıysa (ay başı, ay sonu, hafta sonu, tatil).", _IKI),
    "metin_bicim": ("Metnin biçimi", "Metnin karakter sayısını, sözcük sayısını ve içindeki rakamların payını "
                    "yazar (metnin içeriğine bakmaz; içerik 02.1'deki metin çözümünde işlenir).",
                    "«ABC İnşaat 2020 Ltd» için uzunluk 20, sözcük 4, rakam payı 0,2.",
                    "Metnin dolduruluş biçimi (kısa, uzun, rakamlı) riskle ilişkiliyse.", _IKI),
    "gecikme": ("Önceki dönem değeri ve değişim", "Aynı müşterinin bir önceki dönemdeki değerini ve bu döneme "
                "kadar ne kadar değiştiğini yazar. Yalnız müşteri başına birden çok dönem varsa üretilir; "
                "puanlamada müşterinin önceki dönem satırı da verilmelidir.", "Geçen ay bakiye 1.000, bu ay "
                "1.400 ise önceki 1.000, değişim 400.", "Düzeyin değil, bir dönemden ötekine değişimin riskle "
                "ilişkili olduğu durumda.", _IKI),
    "kayan": ("Son üç dönemin ortalaması", "Aynı müşterinin son üç dönemdeki (bu dönem dahil) ortalamasını ve "
              "bu dönemki değerin o ortalamaya oranını yazar. Yalnız müşteri başına birden çok dönem varsa "
              "üretilir; puanlamada müşterinin önceki dönem satırları da verilmelidir.", "Son üç ay 900, 1.000, "
              "1.400 ise ortalama 1.100, oran 1,27.", "Değerin müşterinin kendi yakın geçmişine göre yüksek ya "
              "da düşük olması önemliyse.", _IKI),
}
KATALOG = [(k, SADE[k][0], g, SADE[k][1]) for k, _a, g, _c in KATALOG]
KATALOG_HARITA = {k: {"kod": k, "ad": a, "grup": g, "aciklama": c} for k, a, g, c in KATALOG}
# 02.2'DEN CIKAN OLCEK DONUSUMLERI: yeni bilgi uretmezler, degerin olcegini
# duzeltirler. Her degiskenin (02.2'nin urettikleri dahil) modele hangi
# haliyle girecegine 03.1 Tek Degisken Analizi karar verir (eksik, uc deger,
# donusum, araliklar). Eski kayitlardaki bu kodlar kararlardan sessizce duser.
# (Logaritma, karekok, Yeo-Johnson, kirpma ve sira GERI GELDI: bicimi degistirdikleri icin dogrusal
# modelde deger katabilirler; olcum karar verir. Yalniz z-skor ve robust olcekleme disarida: kolonun
# sabit kati ve kaymasidir, hicbir modelde yeni bilgi veremez.)
OLCEK_KODLARI = ("zskor", "robust")
OLCEK_NOTU = ("Standartlaştırma (z-skor) bu adımda üretilmez: kolonun sabit katı ve kaymasıdır, hiçbir "
              "modelde yeni bilgi veremez. Logaritma, karekök, Yeo-Johnson, kırpma ve sıra denenir; "
              "değer katıp katmadığına ölçüm karar verir.")
ACIKLAMA_UZUN = {k: (v[1], v[2], v[3]) for k, v in SADE.items()}
MODEL_NOTU = {k: v[4] for k, v in SADE.items()}

# AGAC MODELI: platformun modeli HistGradientBoosting (bkz. model.py). Ağaç
# modeller tek kolonun monoton dönüşümünden etkilenmez (aynı bölünmeyi ham
# kolonla bulur); eşik ve işaret bayraklarını da kendisi bulur. Bu
# dönüşümler ağaç modelinde gereksizdir; doğrusal modelde işe yarar.
AGAC_GEREKSIZ = ("kare", "kup", "log", "islog", "karekok", "ters", "yeo", "winsor", "rank", "dilim", "isaret",
                 "sifir", "esik", "kova", "carpim", "dilim_woe")
AGAC_NEDENI = ("Ağaç modeli (platformda HistGradientBoosting) tek kolonun sıralamayı koruyan "
               "dönüşümünden etkilenmez; aynı bölünmeyi ham kolonla bulur.")
MODEL_TURLERI = {"agac": "Ağaç (HistGradientBoosting)", "dogrusal": "Doğrusal (lojistik, skorkart)"}


def model_mumkun(b, model_turu):
    """Birimde model turune gore secilebilen kodlar."""
    m = list(b.get("mumkun") or [])
    # "hepsi" (varsayilan): model turu ayrimi yok, uretilenler iki modele de uygun.
    return [c for c in m if not (model_turu == "agac" and c in AGAC_GEREKSIZ)]
GRUP_ADI = {"tekli": "Tek değişkenli", "aile": "Pencere ailesi", "cift": "Kolon çifti",
            "kategorik": "Kategorik", "satir": "Satır düzeyi", "coklu": "Çok kolonlu",
            "kxs": "Kategorik ve sayısal", "tarih": "Tarih", "metin": "Metin"}

DILIM_SAYI = 10
HUCRE_DILIM = 4              # iki kolonun birlikte risk puaninda kolon basina dilim
KUME_SAYI = 4                # cok kolonlu kumelemede kume sayisi
ANA_SAYI = 3                 # en cok bu kadar ana bilesen
COKLU_EN_AZ = 3              # cok kolonlu donusum icin en az kolon
COKLU_KOLON = 12             # modelin en cok kullandigi kolonlardan kurulan birimin kolon sayisi
ONEHOT_EN_COK = 10           # one-hot en cok bu kadar degerli kolonda
KATEGORIK_EN_COK = 200       # daha cok degerli metin kolon uretime girmez
TEKIL_EN_AZ = 10             # dagilim donusumleri icin en az farkli deger
KAT_SAYISI = 5               # kat disi hedef kodlamalari
HEDEF_YUMUSAK = 20.0         # hedef ortalamasinda yumusatma agirligi
SEGMENT_EN_COK = 20          # segment kolonu en cok bu kadar degerli
CIFT_EN_COK = 400            # kod en cok bu kadar aday cift cikarir
KESISIM_HUCRE = 2000         # kategorik birlesiminde en cok bu kadar birlesik deger (degerlerin carpimi)
KESISIM_IKILI_EN_COK = 300   # en cok bu kadar ikili kategorik birlesimi
KESISIM_UCLU_EN_COK = 200    # en cok bu kadar uclu kategorik birlesimi
GRUP_SATIR_EN_AZ = 30        # kategorideki ozet icin o kategoride en az bu kadar egitim satiri
# Sabit tarihli resmi tatiller (ay-gun): 1 Ocak, 23 Nisan, 1 Mayis, 19 Mayis, 15 Temmuz, 30 Agustos, 29 Ekim
SABIT_TATILLER = ("01-01", "04-23", "05-01", "05-19", "07-15", "08-30", "10-29")
# DINI BAYRAMLAR (tarihi yildan yila degisir): Ramazan Bayrami (3 gun) ve Kurban Bayrami (4 gun)
# BASLANGIC gunleri, sirayla (Ramazan, Kurban, Ramazan, ...). KAYNAK: python-holidays 0.109, Turkiye
# takvimi; kutuphanenin «tahmini» diye isaretlemedigi yillar (DINI_BAYRAM_YIL). Elle yazilmadi, bu
# kutuphaneden uretildi. Bu yillarin disindaki tarihlerde deger BOS kalir (bilinmiyor; 0 yazilmaz).
DINI_BAYRAM_YIL = (1995, 2032)
DINI_BAYRAM_BAS = (
    "1995-03-03", "1995-05-10", "1996-02-20", "1996-04-28", "1997-02-09", "1997-04-18",
    "1998-01-29", "1998-04-07", "1999-01-19", "1999-03-28", "2000-01-08", "2000-03-16",
    "2000-12-27", "2001-03-05", "2001-12-16", "2002-02-22", "2002-12-05", "2003-02-11",
    "2003-11-25", "2004-02-01", "2004-11-14", "2005-01-20", "2005-11-03", "2006-01-10",
    "2006-10-23", "2006-12-31", "2007-10-12", "2007-12-20", "2008-09-30", "2008-12-08",
    "2009-09-20", "2009-11-27", "2010-09-09", "2010-11-16", "2011-08-30", "2011-11-06",
    "2012-08-19", "2012-10-25", "2013-08-08", "2013-10-15", "2014-07-28", "2014-10-04",
    "2015-07-17", "2015-09-24", "2016-07-05", "2016-09-12", "2017-06-25", "2017-09-01",
    "2018-06-15", "2018-08-21", "2019-06-04", "2019-08-11", "2020-05-24", "2020-07-31",
    "2021-05-13", "2021-07-20", "2022-05-02", "2022-07-09", "2023-04-21", "2023-06-28",
    "2024-04-10", "2024-06-16", "2025-03-30", "2025-06-06", "2026-03-20", "2026-05-27",
    "2027-03-09", "2027-05-16", "2028-02-26", "2028-05-05", "2029-02-14", "2029-04-24",
    "2030-02-04", "2030-04-13", "2031-01-24", "2031-04-02", "2032-01-14", "2032-03-22",)
BAYRAM_ONCESI_GUN = 10       # bayramdan onceki kac gun «bayram oncesi» sayilir


def _bayram_ifadesi(tk, once):
    """Tek basina calisan (yalniz np ve pd isteyen) ifade: tarih dini bayram gunlerinden birinde mi
    (once=False) ya da bayramdan onceki BAYRAM_ONCESI_GUN gun icinde mi (once=True). 1 / 0; tarih bossa
    ya da yil tablonun disindaysa bos."""
    aralik = ("(g.values[:, None] >= b[None, :] - np.timedelta64(%d, 'D')) & (g.values[:, None] < b[None, :])"
              % BAYRAM_ONCESI_GUN) if once else \
        "(g.values[:, None] >= b[None, :]) & (g.values[:, None] < b[None, :] + u[None, :])"
    return ("(lambda g, b, u: pd.Series(np.where(g.isna() | (g.dt.year < %d) | (g.dt.year > %d), np.nan, "
            "(%s).any(axis=1).astype(float)), index=g.index))(%s.dt.normalize(), "
            "np.array(%r, dtype='datetime64[ns]'), np.array([3, 4] * %d) * np.timedelta64(1, 'D'))"
            % (DINI_BAYRAM_YIL[0], DINI_BAYRAM_YIL[1], aralik, tk, list(DINI_BAYRAM_BAS), len(DINI_BAYRAM_BAS) // 2))
IZO_AGAC = 30                # izolasyon ormaninda agac sayisi
IZO_ORNEK = 128              # her agacin kuruldugu egitim satiri sayisi
IZO_DERINLIK = 5             # agac derinligi (kod satiri kisa kalsin diye sinirli)
SATIR_DISI_KODLAR = ("gecikme", "kayan")      # baska satirlara (musterinin onceki donemine) bakan donusumler

_PENCERE = re.compile(r"^(?:L|N|P|LST|LAST|SON)?(\d+)(D|G|W|M|A|Q|Y)$")
_GUN = {"D": 1, "G": 1, "W": 7, "M": 30, "A": 30, "Q": 91, "Y": 365}
_YON_CIFT = [({"IN", "INC", "INCOMING", "GELEN", "CR", "ALACAK"},
              {"OUT", "OUTGOING", "GIDEN", "DR", "BORC"})]
# ("AD" ve "TOP": platformun baz tablosunda adet ve toplam olcusunun addaki kodu; bkz. degisken_uretim.ISLEV_KODU)
_ADET = {"CNT", "COUNT", "ADET", "NUM", "SAY", "SAYI", "NB", "AD"}
_TUTAR = {"AMT", "AMOUNT", "TUTAR", "SUM", "VOL", "HACIM", "TOP"}
_TOPLAM = {"TOT", "TOTAL", "TOPLAM", "ALL", "TUM"}
_ORT = {"AVG", "ORT", "MEAN", "ORTALAMA", "MED", "MEDIAN"}
_MAKS = {"MAX", "MAKS"}
_MIN = {"MIN"}


def _toklar(ad):
    try:
        from fe_agent import parca as parca_mod
        return [str(x).upper() for x in parca_mod.toklar(ad)]
    except Exception:
        return [t for t in re.split(r"[^A-Za-z0-9]+", str(ad).upper()) if t]


def guvenli_ad(metin):
    t = re.sub(r"[^A-Za-z0-9]+", "_", str(metin)).strip("_").upper()
    return t or "BOS"


# ---------------------------------------------------------------------------
# KOLON BILGISI VE BIRIMLER
# ---------------------------------------------------------------------------
def _sayisal_mi(s):
    return pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)


def kolon_ozeti(s):
    """Tek kolonun karar icin sayilari (butun satirlar)."""
    if _sayisal_mi(s):
        x = pd.to_numeric(s, errors="coerce")
        d = x.dropna()
        n = int(len(d))
        oz = {"tip": "sayisal", "dolu": n, "bos_pay": float(x.isna().mean()) if len(x) else 0.0}
        if n:
            oz.update({"min": float(d.min()), "max": float(d.max()),
                       "tekil": int(d.nunique()), "sifir_pay": float((d == 0).mean()),
                       "negatif": bool((d < 0).any())})
            try:
                oz["carpiklik"] = float(d.skew()) if n > 2 else 0.0
            except Exception:
                oz["carpiklik"] = 0.0
            p99 = float(d.quantile(0.99))
            oz["uc_kat"] = (oz["max"] / p99) if p99 > 0 else None
            if not np.isfinite(oz["carpiklik"]):
                oz["carpiklik"] = 0.0
        else:
            oz.update({"tekil": 0, "sifir_pay": 0.0, "negatif": False, "carpiklik": 0.0})
        return oz
    v = s.astype(object).where(s.notna(), None)
    return {"tip": "kategorik", "tekil": int(s.nunique(dropna=True)),
            "bos_pay": float(s.isna().mean()) if len(s) else 0.0,
            "dolu": int(s.notna().sum()), "ornek": [str(x) for x in v.dropna().unique()[:5]]}


def _pencere(kolon, turler=None):
    """(aile anahtari, gun, parca indeksi) ya da None. turler verilmisse
    (01.2.4 donem anlam turleri) yalniz gecmise bakan pencere parcasi."""
    t = _toklar(kolon)
    for i, p in enumerate(t):
        m = _PENCERE.match(p)
        if not m:
            continue
        if turler is not None:
            x = turler.get(p) or turler.get(p.lower())
            if x and (x[1] != "gecmis" or x[2] != "pencere"):
                continue
        gun = int(m.group(1)) * _GUN[m.group(2)]
        if gun <= 0:
            continue
        # Birimden bagimsiz anahtar: L7D, L30D ve L3M, L6M ayni ailedir
        # (pencereler gun sayisina cevrilir; ayni gunlu ikiden biri kalir).
        anahtar = tuple(t[:i]) + ("*PNC",) + tuple(t[i + 1:])
        return anahtar, gun, i
    return None


def _istat(kolon, kart_istat=None):
    s_ = (kart_istat or {}).get(kolon) or ""
    if s_:
        return s_
    tok = set(_toklar(kolon))
    if tok & _ORT:
        return "ort"
    if tok & _MAKS:
        return "maks"
    if tok & _MIN:
        return "min"
    if tok & _ADET:
        return "adet"
    if tok & _TUTAR or tok & _TOPLAM:
        return "toplam"
    return ""


def _kod_bilgisi(durum):
    """(donem turleri {kolon: {parca: (tur, yon, bicim)}}, istatistik
    sinifi {kolon: sinif}, olcu {kolon: metin}, aciklama {kolon: metin})."""
    turler, istat, olcu, aciklama = {}, {}, {}, {}
    try:
        from fe_agent import akis_faz01, akis_faz02, donem_tur
        eski = {str(y): str(e) for e, y in (durum.get("_amp_yeniden_ad") or {}).items()}
        try:
            kt = akis_faz01._kolon_donem_turleri(durum) or {}
        except Exception:
            kt = {}
        ozel = {}
        for _k, tt in (durum.get("donem_anlam_turleri") or {}).items():
            if isinstance(tt, dict):
                ozel.update({t: x for t, x in tt.items()
                             if t not in donem_tur.SABIT_KODLAR and isinstance(x, dict)})
        for e, tt in kt.items():
            d = {}
            for parca, tur in (tt or {}).items():
                if tur:
                    yon, bicim = donem_tur.tur_bilgisi(tur, ozel)
                    d[str(parca).upper()] = (tur, yon, bicim)
            turler[str(e)] = d
        for y, e in eski.items():
            if e in turler:
                turler[y] = turler[e]
        istat = {k: akis_faz02._istat_sinifi(v)
                 for k, v in akis_faz02._kart_alani(durum, "ISTATISTIK").items()}
        olcu = akis_faz02._kart_olculeri(durum)
        aciklama = akis_faz02._aciklamalar(durum)
        for y, e in eski.items():
            for d in (istat, olcu, aciklama):
                if e in d and y not in d:
                    d[y] = d[e]
    except Exception:
        pass
    return turler, istat, olcu, aciklama


def _aile_adi(kolonlar, i):
    """Aile icin uretilen kolonlarin koku: pencere parcasi yerine PNC."""
    t = _toklar(kolonlar[0])
    if 0 <= i < len(t):
        t = t[:i] + ["PNC"] + t[i + 1:]
    return guvenli_ad("_".join(t))


def birimleri_kur(durum, df, haric=(), arasi=()):
    """Doner: (birimler, girmeyenler). birim: {"id", "tur", "ad", "kolonlar",
    "gunler", "tip", "aciklama", "olcu", "istat", "ozet", "mumkun",
    "imkansiz"}. girmeyen: {"kolonlar", "neden"} (neden basina gruplu)."""
    m = durum.get("meta") or {}
    meta = {x for x in (m.get("target"), m.get("id"), m.get("donem")) if x} | {"_SPLIT"}
    turler, istat, olcu, aciklama = _kod_bilgisi(durum)
    haric = set(haric)
    hedef = m.get("target")
    hedef_ikili = False
    if hedef and hedef in df.columns:
        yv = set(pd.to_numeric(df[hedef], errors="coerce").dropna().unique().tolist())
        hedef_ikili = bool(yv) and yv <= {0, 1}
    girmeyen = {}

    def dis(k, neden):
        girmeyen.setdefault(neden, []).append(k)

    # PANEL VERI: ayni musteri birden cok donemde varsa (kimlik tekrar ediyor, kimlik + donem tekil)
    # onceki donem degeri ve son donemlerin ortalamasi uretilebilir.
    panel = None
    kid, kdn = m.get("id"), m.get("donem")
    if kid and kdn and kid in df.columns and kdn in df.columns:
        try:
            if bool(df[kid].duplicated().any()) and not bool(df.duplicated([kid, kdn]).any()):
                panel = {"id": str(kid), "donem": str(kdn)}
        except Exception:           # pylint: disable=broad-except
            panel = None
    ozet, sayisal, kategorik, tarih, metin = {}, [], [], [], []
    # Veri profilinin TARIH olarak tanidigi kolonlar (metin olarak tutulsa da)
    tarih_adlari = set()
    for kp in ((durum.get("profil") or {}).get("kolon_ozet") or []):
        if isinstance(kp, dict) and str(kp.get("tur") or kp.get("tip") or "").lower() in ("tarih", "date", "datetime"):
            tarih_adlari.add(str(kp.get("ad")))
            tarih_adlari.add(str((durum.get("kolon_yeni_ad") or {}).get(kp.get("ad")) or kp.get("ad")))
    for k in df.columns:
        k = str(k)
        if k in meta:
            dis(k, "Hedef, kimlik, dönem ya da bölme kolonu; değişken üretiminde kullanılmaz.")
            continue
        if k in haric:
            dis(k, "Süreç dışı bırakıldı ya da 02.1'de üretime girmez denildi.")
            continue
        s = df[k]
        if pd.api.types.is_datetime64_any_dtype(s):
            # Tarih kolonu: gun farki 02.1'de uretilir; burada tarihin parcalari (ay, haftanin gunu ...)
            if int(s.notna().sum()) and int(s.nunique(dropna=True)) > 1:
                ozet[k] = {"tip": "tarih", "dolu": int(s.notna().sum()), "tekil": int(s.nunique(dropna=True)),
                           "bos_pay": float(s.isna().mean())}
                tarih.append(k)
            else:
                dis(k, "Boş ya da tek değerli; dönüşüm bilgi üretmez.")
            continue
        if k in tarih_adlari and not pd.api.types.is_numeric_dtype(s):
            # METIN OLARAK TUTULAN TARIH (veri profili tarih olarak tanidi): tarih parcalari uretilebilir.
            try:
                tt = pd.to_datetime(s, errors="coerce")
                if int(s.notna().sum()) and float(tt.notna().sum()) >= 0.9 * float(s.notna().sum()) and int(tt.nunique()) > 1:
                    ozet[k] = {"tip": "tarih", "dolu": int(tt.notna().sum()), "tekil": int(tt.nunique()),
                               "bos_pay": float(tt.isna().mean())}
                    tarih.append(k)
                    continue
            except Exception:           # pylint: disable=broad-except
                pass
        oz = kolon_ozeti(s)
        ozet[k] = oz
        if oz["dolu"] == 0 or oz["tekil"] <= 1:
            dis(k, "Boş ya da tek değerli; dönüşüm bilgi üretmez.")
            continue
        if oz["tip"] == "sayisal":
            if oz["tekil"] == 2 and set(pd.to_numeric(s, errors="coerce").dropna().unique().tolist()) <= {0, 1}:
                dis(k, "İki değerli (0/1 bayrak) kolon; sayısal dönüşüm anlam taşımaz.")
                continue
            sayisal.append(k)
        else:
            if oz["tekil"] > KATEGORIK_EN_COK:
                # Cok degerli metin kolon: icerigi 02.1'deki metin cozumunde islenir; burada metnin bicimi.
                oz["tip"] = "metin"
                metin.append(k)
                continue
            kategorik.append(k)
    segmentler = [k for k in kategorik if 2 <= ozet[k]["tekil"] <= SEGMENT_EN_COK]

    # Pencere aileleri
    kova = {}
    for k in sayisal:
        p = _pencere(k, turler.get(k) if turler.get(k) else None)
        if p:
            kova.setdefault(p[0], []).append((p[1], k, p[2]))
    aileli = set()
    birimler = []
    aile_adlari = set()
    for anahtar, uyeler in kova.items():
        uyeler = sorted(set(uyeler))
        # Ayni gun sayili pencere (L90D ile L3M): ilki ailede kalir, digeri
        # tekil kolon olarak birim olur (aile atlanmaz).
        tekil, gorulen = [], set()
        for x in uyeler:
            if x[0] in gorulen:
                continue
            gorulen.add(x[0])
            tekil.append(x)
        uyeler = tekil
        gunler = [g for g, _k, _i in uyeler]
        if len(uyeler) < 2:
            continue
        kol = [k for _g, k, _i in uyeler]
        aileli.update(kol)
        ad = _aile_adi(kol, uyeler[0][2])
        n_ = 2
        while ad in aile_adlari:           # farkli iki aile ayni koku almasin
            ad = "%s_%d" % (_aile_adi(kol, uyeler[0][2]), n_)
            n_ += 1
        aile_adlari.add(ad)
        birimler.append({"id": "aile:" + kol[0], "tur": "aile", "kolonlar": kol, "gunler": gunler,
                         "ad": ad, "tip": "sayisal"})
    for k in sayisal:
        if k not in aileli:
            birimler.append({"id": "kolon:" + k, "tur": "kolon", "kolonlar": [k], "ad": k,
                             "tip": "sayisal"})
    for k in kategorik:
        birimler.append({"id": "kolon:" + k, "tur": "kolon", "kolonlar": [k], "ad": k,
                         "tip": "kategorik"})
    for k in tarih:
        birimler.append({"id": "kolon:" + k, "tur": "kolon", "kolonlar": [k], "ad": k, "tip": "tarih"})
    for k in metin:
        birimler.append({"id": "kolon:" + k, "tur": "kolon", "kolonlar": [k], "ad": k, "tip": "metin"})
    if panel:
        for bb in birimler:
            if bb.get("tip") == "sayisal":
                bb["panel"] = panel
    # KATEGORIK KOLONLARIN BIRLESIMLERI (ikili ve uclu): birlesik degerin risk puani. Birlesik deger
    # sayisi (degerlerin carpimi) KESISIM_HUCRE'yi asan birlesim kurulmaz (her deger cok az satir alir).
    tk = {k: max(1, int(ozet[k]["tekil"])) for k in kategorik}
    ikili = sorted(((tk[a] * tk[c], a, c) for i, a in enumerate(kategorik) for c in kategorik[i + 1:]
                    if tk[a] * tk[c] <= KESISIM_HUCRE))[:KESISIM_IKILI_EN_COK]
    uclu = sorted(((tk[a] * tk[c] * tk[e], a, c, e) for i, a in enumerate(kategorik)
                   for j, c in enumerate(kategorik[i + 1:], i + 1) for e in kategorik[j + 1:]
                   if tk[a] * tk[c] * tk[e] <= KESISIM_HUCRE))[:KESISIM_UCLU_EN_COK]
    demetler = [list(x[1:]) for x in ikili] + [list(x[1:]) for x in uclu]
    if demetler:
        birimler.append({"id": "kat:birlesim", "tur": "cift", "cift": "kat", "tip": "kategorik",
                         "kolonlar": list(dict.fromkeys([x for dm in demetler for x in dm])), "ciftler": demetler,
                         "ad": "Kategorik kolonların birleşimleri"})
    # Kolon ciftleri: ayni iki aileden (ya da ayni iki kolondan) gelen
    # ciftler TEK birimde toplanir (gelen ve giden tutarin 8 penceresi gibi).
    aile_kok = {}
    for bb in birimler:
        if bb["tur"] == "aile":
            for k in bb["kolonlar"]:
                aile_kok[k] = bb["ad"]
    cift_kova = {}
    for a, b, tur in aday_ciftler(sayisal, istat, olcu)[:CIFT_EN_COK]:
        anahtar = (tur, aile_kok.get(a, a), aile_kok.get(b, b))
        cift_kova.setdefault(anahtar, []).append((a, b))
    for (tur, ka, kb), ciftler in cift_kova.items():
        kol = list(dict.fromkeys([x for c in ciftler for x in c]))
        birimler.append({"id": "cift:%s|%s|%s" % (tur, ka, kb), "tur": "cift", "kolonlar": kol,
                         "ciftler": [list(c) for c in ciftler],
                         "ad": "%s ile %s" % (ka, kb), "tip": "sayisal", "cift": tur})
    # Yogunlasma: ayni toplamin en az iki alt kirilimi (kanal, urun gibi).
    # Toplamin ailesine gore tek birimde toplanir.
    alt = {}
    for a, b, tur in aday_ciftler(sayisal, istat, olcu):
        if tur == "pay":
            alt.setdefault(b, []).append(a)
    grup_kova = {}
    for top, altlar in alt.items():
        if len(set(altlar)) >= 2:
            grup_kova.setdefault(aile_kok.get(top, top), []).append((top, sorted(set(altlar))))
    for kok, liste in grup_kova.items():
        birimler.append({"id": "grup:" + kok, "tur": "grup", "ad": "%s alt kırılımları" % kok,
                         "kolonlar": list(dict.fromkeys([x for t, al in liste for x in [t] + al])),
                         "gruplar": [al for _t, al in liste],
                         "kok_adlar": {al[0]: t for t, al in liste}, "tip": "sayisal"})
    # Satir duzeyi
    bosu_olan = [k for k in sayisal + kategorik if ozet[k]["bos_pay"] > 0]
    if bosu_olan or len(sayisal) >= COKLU_EN_AZ:
        birimler.append({"id": "satir", "tur": "satir", "kolonlar": sayisal + kategorik,
                         "ad": "Satır düzeyi", "tip": "satir", "bosu_olan": len(bosu_olan),
                         "sayisal_sayi": len(sayisal)})
    birimler += arasi_birimleri(birimler, arasi, ozet)
    for b in birimler:
        k0 = b["kolonlar"][0]
        b["asama"] = birim_asamasi(b)
        b["aciklama"] = str(b.get("aciklama") or aciklama.get(k0) or "")
        b["olcu"] = str(olcu.get(k0) or "")
        b["istat"] = _istat(k0, istat)
        b["ozet"] = _birim_ozeti(b, ozet)
        b["mumkun"], b["imkansiz"] = uygunluk(b, hedef_ikili, segmentler)
    return birimler, [{"neden": n, "kolonlar": k} for n, k in girmeyen.items()], segmentler


def birim_asamasi(b):
    """1: tek kolon (kendi donusumu), 2: pencere ailesi (once kendi
    donusumu, sonra aile ici), 3: aileler arasi (cift, grup, satir)."""
    return {"kolon": 1, "aile": 2}.get(b["tur"], 3)


ARASI_ISLEM = {"oran": "cift_oran", "fark": "net", "carpim": "carpim", "toplam": "cift_toplam",
               "kesisim": "kesisim"}
ARASI_EN_COK = 60
# MODELIN YOL GOSTERDIGI CIFTLER (3. adim). Butun kolon ciftlerini tek tek denemek olanaksiz
# (724 kolonda yuz binlerce cift). Bunun yerine butun sayisal kolonlarla BIR agac modeli
# kurulur ve modelin AYNI KARAR YOLUNDA BIRLIKTE KULLANDIGI kolon ciftleri bulunur (ust
# dugumde bir kolon, altinda oteki): puan, alt dugumlerin kazanc toplami. Tek basina zayif
# ama baska kolonla birlikte ise yarayan kolon burada yakalanir: secim tek basina guce degil,
# birlikte kullanima bakar. En guclu ciftlerde dort islem (bol, cikar, carp, topla) uretilir
# ve her biri tam olculur.
ARASI_MODEL_CIFT = 2000          # modelden alinacak en cok kolon cifti
ARASI_MODEL_HIPER = {"max_iter": 100, "max_depth": 4, "learning_rate": 0.1, "max_bins": 64,
                     "min_samples_leaf": 50, "early_stopping": False, "random_state": 0}
ARASI_MODEL_ISLEMLER = ("oran", "fark", "carpim", "toplam")


def kolon_cifti_puanlari(X, y, adlar, kolon_kazanc=None):
    """{(kolon a, kolon b): puan}: agac modelinin ayni karar yolunda birlikte
    kullandigi kolon ciftleri. X: (n, p) dizi (bos NaN), y: 0 / 1, adlar: p
    kolon adi. Model kurulamazsa ya da agac yapisi okunamazsa ({}, neden)."""
    sinif, _ayar, neden = _hgb_sinifi()
    if sinif is None:
        return {}, "ağaç modeli kütüphanesi yok" + ((": " + neden) if neden else "")
    import inspect
    gecerli = set(inspect.signature(sinif.__init__).parameters)
    ayar = {k: v for k, v in ARASI_MODEL_HIPER.items() if k in gecerli}
    if "early_stopping" not in gecerli and "n_iter_no_change" in gecerli:
        ayar["n_iter_no_change"] = None
    try:
        X = np.asarray(X, dtype=float).copy()
        bos = ~np.isfinite(X).any(axis=0)
        X[:, bos] = 0.0
        model = sinif(**ayar).fit(X, y)
        agaclar = [t for tur in model._predictors for t in tur]      # pylint: disable=protected-access
    except Exception as e:      # pylint: disable=broad-except
        return {}, "%s: %s" % (type(e).__name__, str(e)[:160])
    puan = {}
    try:
        for t in agaclar:
            dugum = t.nodes
            yigin = [(0, ())]                 # (dugum no, ust dugumlerin kolonlari)
            while yigin:
                i, ust = yigin.pop()
                d = dugum[i]
                if d["is_leaf"]:
                    continue
                f = int(d["feature_idx"])
                g = max(float(d["gain"]), 0.0)
                if kolon_kazanc is not None:      # kolonun modeldeki toplam kazanci
                    kolon_kazanc[adlar[f]] = kolon_kazanc.get(adlar[f], 0.0) + g
                for u in set(ust):
                    if u != f:
                        anahtar = (min(u, f), max(u, f))
                        puan[anahtar] = puan.get(anahtar, 0.0) + g
                yeni_ust = ust + (f,)
                yigin.append((int(d["left"]), yeni_ust))
                yigin.append((int(d["right"]), yeni_ust))
    except Exception as e:      # pylint: disable=broad-except
        return {}, "ağaç yapısı okunamadı (%s: %s)" % (type(e).__name__, str(e)[:120])
    return {(adlar[a], adlar[b]): round(v, 6) for (a, b), v in puan.items()}, ""


# BUTUN KOLON CIFTLERININ TARANMASI (3. adim). Agac modelinin birlikte kullandigi ciftler
# yaninda, sayisal kolonlarin BUTUN ciftleri (755 kolonda yaklasik 285.000) tek tek taranir:
# her kolon TARAMA_DILIM esit dilime bolunur (bos hucre ayri dilim), her kolon ciftinin dilim
# x dilim tablosunda MODELIN ACIKLAYAMADIGI kisim (kat disi artik: gercek eksi tahmin)
# toplanir. Iki kolonun tek tek etkisi cikarildiktan sonra kalan ortak etki (z puani) buyukse
# model o iki kolonun BIRLIKTE tasidigi bilgiyi yakalayamiyordur: bol, cikar, carp, topla
# islemleri o cift icin uretilir ve tam olculur. Orneklem yok, on eleme yok: her cift hesaplanir.
TARAMA_DILIM = 8
TARAMA_BLOK = 96                 # bir seferde islenen kolon sayisi (bellek icin)
TARAMA_CIFT = 2000               # taramadan alinacak en cok kolon cifti
TARAMA_HUCRE_EN_AZ = 5           # bundan az satirli hucre hesaba girmez
CIFT_BIRIM_EN_COK = 12           # bir birim ciftinde adiyla tasinan en cok kolon cifti


def _z_siniri(p_):
    """Tek yonlu normal dagilimda p_ ihtimaline karsilik gelen z (ikiye bolerek)."""
    p_ = min(max(float(p_), 1e-300), 0.5)
    alt, ust = 0.0, 40.0
    for _ in range(80):
        orta = (alt + ust) / 2.0
        if 0.5 * math.erfc(orta / math.sqrt(2.0)) > p_:
            alt = orta
        else:
            ust = orta
    return (alt + ust) / 2.0


def _dilimle(X, dilim=TARAMA_DILIM):
    """(n, p) dizi -> her kolonun dilim numarasi (0 .. dilim - 1; bos hucre
    dilim). Sinirlar kolonun kendi yuzdelikleri."""
    n, p = X.shape
    K = np.full((n, p), dilim, dtype=np.uint8)
    for j in range(p):
        x = X[:, j]
        dolu = np.isfinite(x)
        if int(dolu.sum()) < 2:
            continue
        q = np.unique(np.quantile(x[dolu], np.linspace(0.0, 1.0, dilim + 1)[1:-1]))
        K[dolu, j] = np.searchsorted(q, x[dolu], side="right")
    return K


def _ortak_etki_z(S, N, V):
    """Kolon ciftlerinin dilim tablolarinda ortak etkinin z puani. S, N, V:
    (mi, mj, B, B) hucre basina artik toplami, satir sayisi ve artigin
    varyans toplami. Her kolonun tek basina etkisi (satir ve sutun ortalamasi)
    agirlikli olarak cikarilir; kalan, ki-kare dagilimina gore z'ye cevrilir
    (Wilson-Hilferty). Doner: (mi, mj) dizi."""
    with np.errstate(divide="ignore", invalid="ignore"):
        gec = (N >= TARAMA_HUCRE_EN_AZ) & (V > 0)
        N = np.where(gec, N, 0.0)
        M = np.where(gec, S / np.where(gec, N, 1.0), 0.0)
        W = np.where(gec, N * N / np.where(gec, V, 1.0), 0.0)        # hucre ortalamasinin agirligi
        Wa, Wb = W.sum(axis=3, keepdims=True), W.sum(axis=2, keepdims=True)
        a_, b_ = np.zeros_like(Wa), np.zeros_like(Wb)
        for _ in range(8):
            a_ = np.where(Wa > 0, (W * (M - b_)).sum(axis=3, keepdims=True) / np.where(Wa > 0, Wa, 1.0), 0.0)
            b_ = np.where(Wb > 0, (W * (M - a_)).sum(axis=2, keepdims=True) / np.where(Wb > 0, Wb, 1.0), 0.0)
        T = (W * (M - a_ - b_) ** 2).sum(axis=(2, 3))
        sd = gec.sum(axis=(2, 3)) - (Wa[..., 0] > 0).sum(axis=2) - (Wb[..., 0, :] > 0).sum(axis=2) + 1
        sd_ = np.where(sd > 0, sd, 1).astype(float)
        z = ((T / sd_) ** (1.0 / 3.0) - (1.0 - 2.0 / (9.0 * sd_))) / np.sqrt(2.0 / (9.0 * sd_))
        return np.where((sd > 0) & np.isfinite(z), z, 0.0)


def tum_cift_taramasi(X, artik, varyans, ilerleme=None):
    """Butun kolon ciftlerinde modelin aciklayamadigi ortak etki. X: (n, p)
    (bos NaN), artik: gercek eksi tahmin (kat disi), varyans: tahmin x (1 -
    tahmin). Doner: (p, p) z puanlari (ust ucgen; kosegen ve alt 0)."""
    n, p = X.shape
    B = TARAMA_DILIM + 1
    K = _dilimle(X)
    r32 = (np.asarray(artik, dtype=float) - float(np.mean(artik))).astype(np.float32)[:, None]
    v32 = np.asarray(varyans, dtype=np.float32)[:, None]
    satir = np.arange(n)[:, None]

    def tek_sicak(j0, j1):
        m = j1 - j0
        O = np.zeros((n, B * m), dtype=np.float32)
        O[satir, np.arange(m)[None, :] * B + K[:, j0:j1].astype(np.int64)] = 1.0
        return O
    Z = np.zeros((p, p), dtype=np.float32)
    bloklar = [(i, min(i + TARAMA_BLOK, p)) for i in range(0, p, TARAMA_BLOK)]
    for bi, (i0, i1) in enumerate(bloklar):
        OI = tek_sicak(i0, i1)
        OIr, OIv = (OI * r32).T, (OI * v32).T
        OIt = OI.T
        mi = i1 - i0
        for j0, j1 in bloklar[bi:]:
            OJ = OI if j0 == i0 else tek_sicak(j0, j1)
            mj = j1 - j0
            bic = lambda A: A.reshape(mi, B, mj, B).transpose(0, 2, 1, 3).astype(float)
            z = _ortak_etki_z(bic(OIr @ OJ), bic(OIt @ OJ), bic(OIv @ OJ))
            if j0 == i0:
                z = np.triu(z, 1)
            Z[i0:i1, j0:j1] = z
        if ilerleme:
            ilerleme(bi + 1, len(bloklar))
    return Z


def model_ciftleri(df, birimler, tr, hedef, en_cok_cift=None, sinir=None, ek_kolonlar=(), en_cok_tarama=None,
                   yalniz=None):
    """3. ADIMIN ADAYLARI: aileler / kolonlar arasi BIRIM cifti onerileri, iki
    yoldan. (1) MODELIN BIRLIKTE KULLANDIGI kolon ciftleri (agacta ayni karar
    yolunda). (2) BUTUN KOLON CIFTLERININ TARANMASI: modelin aciklayamadigi
    ortak etkisi sans payinin (sinir, cift sayisina bolunmus) disinda olan
    ciftler. Kolon ciftlerinin puani birim ciftine toplanir (aile ile aile,
    aile ile tek kolon, tek kolon ile tek kolon); ayni birimin icindeki cift
    (aile ici) 2. adimin isidir, alinmaz. Her yolda en guclu birim ciftleri,
    urettikleri kolon cifti sayisi sinira ulasana kadar alinir; her biri icin
    dort islem onerilir. Bulunan kolon ciftinin KENDISI de ("ciftler")
    uretilir (iki ailenin ayni gunlu pencereleri yaninda). Doner: (oneriler
    [{"islem", "a", "b", "gerekce", "puan", "ciftler"}], bilgi {"kolon",
    "kolon_cifti", "birim_cifti", "alinan", "neden", "tarama": {"cift",
    "belirgin", "birim_cifti", "alinan", "z_sinir", "neden"}})."""
    en_cok_cift = ARASI_MODEL_CIFT if en_cok_cift is None else int(en_cok_cift)
    en_cok_tarama = TARAMA_CIFT if en_cok_tarama is None else int(en_cok_tarama)
    sinir = float(sinir) if sinir else TESADUF
    bilgi = {"kolon": 0, "kolon_cifti": 0, "birim_cifti": 0, "alinan": 0, "neden": "",
             "tarama": {"cift": 0, "belirgin": 0, "birim_cifti": 0, "alinan": 0, "z_sinir": None, "neden": ""}}
    if not hedef_ikili_mi(df, hedef):
        bilgi["neden"] = "hedef iki sınıflı değil"
        return [], bilgi
    df = ara_kolonlar(df, birimler)
    yalniz = set(yalniz) if yalniz else None          # verilirse: yalniz bu birimlerden birini iceren ciftler
    trm = pd.Series(tr, index=df.index).fillna(False).astype(bool)
    d = df.loc[trm]
    y = pd.to_numeric(d[hedef], errors="coerce")
    d = d.loc[y.notna()]
    yv = y.loc[d.index].to_numpy(dtype=float)
    kaynak = {}                               # kolon -> birim
    for b in birimler:
        if b["tur"] in ("kolon", "aile", "ara") and b.get("tip") == "sayisal":
            for k in b["kolonlar"]:
                if k in d.columns and pd.api.types.is_numeric_dtype(d[k]):
                    kaynak.setdefault(k, b)
    adlar = list(kaynak)
    # KATEGORIK KOLONLAR da modele ve taramaya girer (kat disi hedef oraniyla kodlanarak): bir kategorik
    # ile bir sayisal kolonun birlikte etkisi bulunursa «kategorik ve sayisal» grubu kurulur.
    kat_dizi, katlar = [], set()
    if len(yv) >= ABL_EN_AZ and yv.min() != yv.max():
        hep_, ys_ = pd.Series(True, index=d.index), pd.Series(yv, index=d.index)
        for b in birimler:
            if b["tur"] == "kolon" and b.get("tip") == "kategorik" and b["kolonlar"][0] in d.columns \
                    and b["kolonlar"][0] not in kaynak:
                try:
                    sr_, _h, _v = _hedef_kodla(_kategori(d[b["kolonlar"][0]]), ys_, hep_, "hedef_ort")
                except Exception:           # pylint: disable=broad-except
                    continue
                kaynak[b["kolonlar"][0]] = b
                katlar.add(b["kolonlar"][0])
                kat_dizi.append(sr_.to_numpy(dtype=float))
    sayisal_ad = list(adlar)
    adlar = list(kaynak)
    bilgi["kolon"], bilgi["kategorik"] = len(adlar), len(katlar)
    if len(adlar) < 2 or len(yv) < ABL_EN_AZ or yv.min() == yv.max():
        bilgi["neden"] = "yeterli kolon ya da satır yok"
        return [], bilgi
    X = _dizi(d, sayisal_ad)
    if kat_dizi:
        X = np.column_stack([X] + kat_dizi)
    kazanc = {}
    puan, neden = kolon_cifti_puanlari(X, yv, adlar, kazanc)
    bilgi["kolon_cifti"], bilgi["neden"] = len(puan), neden
    harita = {b["id"]: b for b in birimler}

    def birime_topla(kolon_puan, birlestir):
        """{(birim a, birim c): [puan, [(kolon a, kolon c, puan), ...]]}"""
        cikti = {}
        for (a, c), v in kolon_puan.items():
            ba, bc = kaynak[a], kaynak[c]
            if ba is bc:
                continue
            if yalniz is not None and ba["id"] not in yalniz and bc["id"] not in yalniz:
                continue
            if ba["id"] > bc["id"]:
                a, c, ba, bc = c, a, bc, ba
            kayit = cikti.setdefault((ba["id"], bc["id"]), [0.0, []])
            kayit[0] = birlestir(kayit[0], v)
            kayit[1].append((a, c, v))
        return cikti

    def cift_sayisi(a, c, ek):
        if a["tur"] == "aile" and c["tur"] == "aile":
            n_ = len(set(a.get("gunler") or []) & set(c.get("gunler") or []))
        else:
            n_ = max(len(a["kolonlar"]) if a["tur"] == "aile" else 1, len(c["kolonlar"]) if c["tur"] == "aile" else 1)
        return n_ + ek
    oneriler, alinan = [], {}

    def al(birim_puan, en_cok, gerekce, sayac):
        toplam = 0
        for sira, ((ia, ic), (v, kc)) in enumerate(sorted(birim_puan.items(), key=lambda x: -x[1][0]), 1):
            if toplam >= en_cok:
                break
            ciftler = [[a, c] for a, c, _v in sorted(kc, key=lambda x: -x[2])[:CIFT_BIRIM_EN_COK]]
            kat_a, kat_c = harita[ia].get("tip") == "kategorik", harita[ic].get("tip") == "kategorik"
            if kat_a and kat_c:
                continue                  # iki kategorik: birlesimleri «kategorik kolonlarin birlesimleri» grubunda
            if kat_a or kat_c:
                # Kategorik ile sayisal: sayisalin, musterinin kategorisindeki ozeti (tek oneri)
                if (ia, ic) in alinan:
                    for o in alinan[(ia, ic)]:
                        o["gerekce"] = (o["gerekce"] + " " + gerekce(len(birim_puan), sira)).strip()
                    continue
                sy = harita[ic] if kat_a else harita[ia]
                toplam += 3 * len(sy["kolonlar"])
                sayac["alinan"] += 1
                o = {"islem": "grup", "a": ia if kat_a else ic, "b": ic if kat_a else ia,
                     "gerekce": gerekce(len(birim_puan), sira), "puan": round(float(v), 4), "ciftler": []}
                oneriler.append(o)
                alinan[(ia, ic)] = [o]
                continue
            if (ia, ic) in alinan:
                # Oteki yolun buldugu birim cifti: kolon ciftleri eklenir, gerekce birlesir.
                for o in alinan[(ia, ic)]:
                    o["ciftler"] = o["ciftler"] + [x for x in ciftler if x not in o["ciftler"]]
                    o["gerekce"] = (o["gerekce"] + " " + gerekce(len(birim_puan), sira)).strip()
                continue
            n_ = cift_sayisi(harita[ia], harita[ic], len(ciftler))
            toplam += n_
            sayac["alinan"] += 1
            ger = gerekce(len(birim_puan), sira)
            alinan[(ia, ic)] = []
            for islem in ARASI_MODEL_ISLEMLER:
                o = {"islem": islem, "a": ia, "b": ic, "gerekce": ger, "puan": round(float(v), 4),
                     "ciftler": ciftler}
                oneriler.append(o)
                alinan[(ia, ic)].append(o)
    birim_puan = birime_topla(puan, lambda x, v: x + v)
    bilgi["birim_cifti"] = len(birim_puan)
    al(birim_puan, en_cok_cift,
       lambda n_, sira: "Ağaç modeli bu iki ölçüyü aynı karar yolunda birlikte kullandı (%s grup çifti içinde "
       "%s. sırada)." % (n_, sira), bilgi)
    # (2) BUTUN CIFTLERIN TARANMASI
    tb = bilgi["tarama"]
    try:
        ix = [np.flatnonzero(_kat(len(yv)) == 0), np.flatnonzero(_kat(len(yv)) == 1)]
        Xk = _bos_kolon_duzelt([X[ix[0]], X[ix[1]]])
        modeller, puanlar = _iki_kat_model(Xk, [yv[ix[0]], yv[ix[1]]], ARASI_MODEL_HIPER)
        if modeller is None:
            tb["neden"] = puanlar
        else:
            s_ = np.zeros(len(yv))
            s_[ix[0]], s_[ix[1]] = puanlar[0], puanlar[1]
            tahmin = 1.0 / (1.0 + np.exp(-np.clip(s_, -30, 30)))
            Z = tum_cift_taramasi(X, yv - tahmin, tahmin * (1.0 - tahmin))
            p_ = len(adlar)
            capraz = sum(1 for i in range(p_) for j in range(i + 1, p_)
                         if kaynak[adlar[i]] is not kaynak[adlar[j]]) if p_ <= 400 else None
            if capraz is None:                # cok kolonda sayim: toplam eksi ayni birimin icindeki ciftler
                ic_ = {}
                for k in adlar:
                    ic_[kaynak[k]["id"]] = ic_.get(kaynak[k]["id"], 0) + 1
                capraz = p_ * (p_ - 1) // 2 - sum(v * (v - 1) // 2 for v in ic_.values())
            tb["cift"] = int(capraz)
            zs = _z_siniri(sinir / max(capraz, 1))
            tb["z_sinir"] = round(zs, 2)
            ii, jj = np.nonzero(Z >= zs)
            tara = {(adlar[i], adlar[j]): float(Z[i, j]) for i, j in zip(ii.tolist(), jj.tolist())
                    if kaynak[adlar[i]] is not kaynak[adlar[j]]}
            tb["belirgin"] = len(tara)
            tara_birim = birime_topla(tara, max)
            tb["birim_cifti"] = len(tara_birim)
            al(tara_birim, en_cok_tarama,
               lambda n_, sira: "Bütün kolon çiftleri tarandı: model bu iki ölçünün birlikte etkisini "
               "açıklayamıyor (%s grup çifti içinde %s. sırada)." % (n_, sira), tb)
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        iz = traceback.format_exc()
        print("02.2 çift taraması yapılamadı: %s" % iz[-1500:], flush=True)
        tb["neden"] = _hata_ozeti(e, iz)
    # COK KOLONLU BIRIM: modelin en cok kullandigi kolonlar birlikte (kume, ana bilesen, uzaklik).
    onemli = [k for k, v in sorted(kazanc.items(), key=lambda x: -x[1]) if v > 0 and k not in katlar][:COKLU_KOLON]
    bilgi["coklu"] = len(onemli) if len(onemli) >= COKLU_EN_AZ else 0
    if bilgi["coklu"]:
        oneriler.append({"islem": "coklu", "kolonlar": onemli,
                         "gerekce": "Ağaç modelinin en çok kullandığı %d kolon; birlikte çizdikleri profil (küme, "
                                    "ana bileşen, tipik müşteriden uzaklık) denenir." % len(onemli)})
    return oneriler, bilgi


def arasi_birimleri(birimler, oneriler, ozet=None, en_cok=ARASI_EN_COK):
    """Dil modelinin onerdigi aileler arasi birimleri kod dogrular ve
    kurar. oneri: {"islem": oran|fark|carpim|kesisim, "a": birim id,
    "b": birim id, "gerekce"}. Aile ile aile: ayni gunlu pencereler
    eslesir (ortak pencere yoksa olmaz); aile ile tek kolon: her pencere o
    kolonla; tek kolon ile tek kolon: bir cift. Kesisim yalniz iki az
    degerli kategorik kolonda. Kodun zaten buldugu cift tekrar kurulmaz."""
    harita = {b["id"]: b for b in birimler}
    var = {tuple(c) for b in birimler if b["tur"] == "cift" for c in (b.get("ciftler") or [])}
    cikti, sira = {}, []
    for o in oneriler or []:
        if not isinstance(o, dict):
            continue
        islem = ARASI_ISLEM.get(str(o.get("islem") or ""), str(o.get("islem") or ""))
        a, c = harita.get(str(o.get("a") or "")), harita.get(str(o.get("b") or ""))
        if islem == "grup" and a and c and a is not c:
            # KATEGORIK x SAYISAL: sayisal birimin her kolonu icin kategorideki ozet
            if a.get("tip") != "kategorik":
                a, c = c, a
            if a.get("tip") != "kategorik" or a["tur"] != "kolon" or c.get("tip") != "sayisal" \
                    or c["tur"] not in ("kolon", "aile"):
                continue
            bid = "kxs:%s|%s" % (a["id"], c["id"])
            if bid in harita:
                continue
            g = str(o.get("gerekce") or "").strip()[:300]
            if bid not in cikti:
                if en_cok is not None and len(cikti) >= en_cok:
                    continue
                kt_ = a["kolonlar"][0]
                cikti[bid] = {"id": bid, "tur": "cift", "cift": "kxs", "tip": "sayisal", "kat": kt_,
                              "ad": "%s içinde %s" % (kt_, c["ad"]), "kolonlar": [kt_] + list(c["kolonlar"]),
                              "ciftler": [[kt_, x] for x in c["kolonlar"]],
                              "oneri_islem": ["grup_ort", "grup_sapma", "grup_maks"], "gerekce": "",
                              "bulan": "dil modeli", "kaynak_birimler": [a["id"], c["id"]]}
                sira.append(bid)
            if o.get("puan") is not None:
                cikti[bid]["puan"] = o["puan"]
            if g and g not in cikti[bid]["gerekce"]:
                cikti[bid]["gerekce"] = (cikti[bid]["gerekce"] + " " + g).strip()
            continue
        if islem not in ARASI_ISLEM.values() or not a or not c or a is c:
            continue
        if a["tur"] not in ("aile", "kolon", "ara") or c["tur"] not in ("aile", "kolon", "ara"):
            continue
        if islem == "kesisim":
            if not (a.get("tip") == c.get("tip") == "kategorik"):
                continue
            tk = lambda u: ((ozet or {}).get(u["kolonlar"][0]) or u.get("ozet") or {}).get("tekil", 99)
            if tk(a) > SEGMENT_EN_COK or tk(c) > SEGMENT_EN_COK:
                continue
            ciftler = [(a["kolonlar"][0], c["kolonlar"][0])]
            if ciftler[0] in var or ciftler[0][::-1] in var:
                continue                  # bu birlesim «kategorik kolonlarin birlesimleri» grubunda zaten var
            tip = "kategorik"
        else:
            if a.get("tip") != "sayisal" or c.get("tip") != "sayisal":
                continue
            if a["tur"] == "aile" and c["tur"] == "aile":
                gc = dict(zip(c["gunler"], c["kolonlar"]))
                ciftler = [(k, gc[g]) for g, k in zip(a["gunler"], a["kolonlar"]) if g in gc]
            elif a["tur"] == "aile":
                ciftler = [(k, c["kolonlar"][0]) for k in a["kolonlar"]]
            elif c["tur"] == "aile":
                ciftler = [(a["kolonlar"][0], k) for k in c["kolonlar"]]
            else:
                ciftler = [(a["kolonlar"][0], c["kolonlar"][0])]
            # Adiyla verilen kolon ciftleri (modelin buldugu, taramanin buldugu): iki
            # birimin kolonlari olmak sartiyla eklenir (farkli gunlu pencereler de).
            ka, kc = set(a["kolonlar"]), set(c["kolonlar"])
            for ek in o.get("ciftler") or []:
                if not isinstance(ek, (list, tuple)) or len(ek) != 2:
                    continue
                u, w = str(ek[0]), str(ek[1])
                if u in kc and w in ka:
                    u, w = w, u
                if u in ka and w in kc and (u, w) not in ciftler:
                    ciftler.append((u, w))
            ciftler = [x for x in ciftler if x not in var and (x[1], x[0]) not in var]
            tip = "sayisal"
        if not ciftler:
            continue
        bid = "arasi:%s|%s" % (a["id"], c["id"])
        if bid in harita or "arasi:%s|%s" % (c["id"], a["id"]) in harita:
            continue                  # bu iliski zaten bir birim
        if bid not in cikti:
            if en_cok is not None and len(cikti) >= en_cok:
                continue
            cikti[bid] = {"id": bid, "tur": "cift", "cift": "arasi", "tip": tip,
                          "ad": "%s ile %s" % (a["ad"], c["ad"]),
                          "kolonlar": list(dict.fromkeys([x for p_ in ciftler for x in p_])),
                          "ciftler": [list(x) for x in ciftler], "oneri_islem": [],
                          "gerekce": "", "bulan": "dil modeli",
                          "kaynak_birimler": [a["id"], c["id"]]}
            sira.append(bid)
        u = cikti[bid]
        for x in ciftler:                 # ayni birime sonradan gelen kolon ciftleri
            if list(x) not in u["ciftler"]:
                u["ciftler"].append(list(x))
                u["kolonlar"] = list(dict.fromkeys(u["kolonlar"] + list(x)))
        if islem not in u["oneri_islem"]:
            u["oneri_islem"].append(islem)
        if o.get("puan") is not None:
            u["puan"] = o["puan"]
        g = str(o.get("gerekce") or "").strip()[:300]
        if g and g not in u["gerekce"]:
            u["gerekce"] = (u["gerekce"] + " " + g).strip()
    return [cikti[i] for i in sira]


def arasi_ekle(birimler, oneriler, segmentler=(), bulan="dil modeli", en_cok=ARASI_EN_COK):
    """Kurulmus birimlere (veri okumadan) aileler arasi birimleri ekler:
    sayilar kaynak birimlerin ozetinden. Doner: yeni birimler."""
    tek = {}
    for b in birimler:
        if b["tur"] in ("kolon", "aile", "ara"):
            for k in b["kolonlar"]:
                tek[k] = b.get("ozet") or {}
    harita = {b["id"]: b for b in birimler}
    yeni = arasi_birimleri(birimler, oneriler, None, en_cok)
    for b in yeni:
        kb = [harita[i] for i in b["kaynak_birimler"]]
        b["bulan"] = bulan
        b["asama"] = 3
        b["aciklama"] = b.get("gerekce") or ""
        b["olcu"] = " ile ".join(x.get("olcu") or "-" for x in kb)
        b["istat"] = ""
        b["ozet"] = _birim_ozeti(b, tek)
        b["mumkun"], b["imkansiz"] = uygunluk(b, _hedef_ikili_birimlerden(birimler), segmentler)
    return yeni


def _hedef_ikili_birimlerden(birimler):
    """Kurulu birimlerden: hedef iki sinifli mi (hedefe bakan bir donusum
    mumkun gorunuyorsa evet)."""
    return any(c in (b.get("mumkun") or []) for b in birimler for c in ("woe", "hedef_ort", "dilim_woe"))


def model_birimleri(birimler, oneriler, segmentler=()):
    """Modelin yol gosterdigi birimler: aileler / kolonlar arasi ciftler ve
    (oneri {"islem": "coklu", "kolonlar": [...]}) modelin en cok kullandigi
    kolonlardan kurulan cok kolonlu birim."""
    yeni = arasi_ekle(birimler, oneriler, segmentler, "model", en_cok=None)
    sayisal = {k for b in birimler if b["tur"] in ("kolon", "aile") and b.get("tip") == "sayisal"
               for k in b["kolonlar"]}
    for o in oneriler or []:
        if not isinstance(o, dict) or o.get("islem") != "coklu":
            continue
        kol = [str(k) for k in o.get("kolonlar") or [] if str(k) in sayisal]
        if len(kol) < COKLU_EN_AZ:
            continue
        b = {"id": "satir:onem", "tur": "satir", "coklu": True, "tip": "satir", "kolonlar": kol,
             "ad": "Modelin en çok kullandığı %d kolon birlikte" % len(kol), "bulan": "model", "asama": 3,
             "aciklama": str(o.get("gerekce") or ""), "gerekce": str(o.get("gerekce") or ""), "olcu": "",
             "istat": "", "bosu_olan": 0, "sayisal_sayi": len(kol)}
        b["ozet"] = _birim_ozeti(b, {})
        b["mumkun"], b["imkansiz"] = uygunluk(b, _hedef_ikili_birimlerden(birimler), segmentler)
        yeni.append(b)
        break
    return yeni


def param_temizle(sec, param, segmentler):
    """Secilen kodlarin parametrelerini dogrular; parametresi gecersiz
    kod secimden cikar. Doner: (sec, param)."""
    sec = [c for c in dict.fromkeys(sec or []) if c in KATALOG_HARITA]
    param = param if isinstance(param, dict) else {}
    param = {c: v for c, v in param.items() if c in sec and isinstance(v, dict)}
    for c in ("segment", "grup_oran"):
        if c in sec and str((param.get(c) or {}).get("segment")) not in segmentler:
            sec.remove(c)
            param.pop(c, None)
    if "esik" in sec:
        try:
            v = float(str((param.get("esik") or {}).get("esik")).replace(",", "."))
            yon = (param.get("esik") or {}).get("yon")
            param["esik"] = {"esik": v, "yon": "<=" if yon == "<=" else ">="}
        except (TypeError, ValueError):
            sec.remove("esik")
            param.pop("esik", None)
    if "kova" in sec:
        try:
            sinir = sorted(set(float(str(x).replace(",", ".")) for x in
                               ((param.get("kova") or {}).get("sinirlar") or [])))
        except (TypeError, ValueError):
            sinir = []
        if sinir:
            param["kova"] = {"sinirlar": sinir[:20]}
        else:
            sec.remove("kova")
            param.pop("kova", None)
    return sec, param


def _birim_ozeti(b, ozet):
    oz = [ozet.get(k) or {} for k in b["kolonlar"] if b["tur"] != "satir"]
    if b["tur"] == "satir":
        return {"kolon": len(b["kolonlar"]), "bosu_olan": b.get("bosu_olan", 0)}
    if b["tip"] == "kategorik":
        o = dict(oz[0])
        if len(oz) > 1:
            o["tekil"] = int(np.prod([max(1, x.get("tekil") or 1) for x in oz]))
        return o
    o = {"min": min((x.get("min") for x in oz if x.get("min") is not None), default=None),
         "max": max((x.get("max") for x in oz if x.get("max") is not None), default=None),
         "tekil": min((x.get("tekil") or 0) for x in oz),
         "negatif": any(x.get("negatif") for x in oz),
         "sifir_pay": max((x.get("sifir_pay") or 0) for x in oz),
         "carpiklik": max((x.get("carpiklik") or 0) for x in oz),
         "bos_pay": max((x.get("bos_pay") or 0) for x in oz)}
    uk = [x.get("uc_kat") for x in oz if x.get("uc_kat")]
    o["uc_kat"] = max(uk) if uk else None
    return o


def aday_ciftler(sayisal, istat=None, olcu=None):
    """[(a, b, tur)]: adin tek parcasiyla ayrilan anlamli ciftler. tur:
    "yon" (gelen / giden), "ort" (tutar / adet), "pay" (alt kirilim /
    toplam: b'nin parcalari a'nin parcalarinin bir eksigi)."""
    tok = {k: _toklar(k) for k in sayisal}
    cikti, gor = [], set()
    kova = {}
    for k, t in tok.items():
        for i in range(len(t)):
            kova.setdefault(tuple(t[:i]) + ("*",) + tuple(t[i + 1:]), []).append((t[i], k))
    for uyeler in kova.values():
        if len(uyeler) < 2:
            continue
        for p1, k1 in uyeler:
            for p2, k2 in uyeler:
                if k1 >= k2 or (k1, k2) in gor:
                    continue
                for gelen, giden in _YON_CIFT:
                    if p1 in gelen and p2 in giden:
                        cikti.append((k1, k2, "yon")); gor.add((k1, k2))
                    elif p2 in gelen and p1 in giden:
                        cikti.append((k2, k1, "yon")); gor.add((k1, k2))
                if (p1 in _TUTAR and p2 in _ADET):
                    cikti.append((k1, k2, "ort")); gor.add((k1, k2))
                elif (p2 in _TUTAR and p1 in _ADET):
                    cikti.append((k2, k1, "ort")); gor.add((k1, k2))
    # Alt kirilim / toplam: a'nin parcalari = b'nin parcalari + bir parca
    tset = {k: tuple(t) for k, t in tok.items()}
    ters = {}
    for k, t in tset.items():
        ters.setdefault(t, k)
    for k, t in tset.items():
        for i in range(len(t)):
            ust = t[:i] + t[i + 1:]
            if ust in ters and ters[ust] != k:
                b = ters[ust]
                if (k, b) not in gor and _istat(k, istat) in ("toplam", "adet") \
                        and _istat(k, istat) == _istat(b, istat):
                    cikti.append((k, b, "pay")); gor.add((k, b))
    return cikti


def uygunluk(b, hedef_ikili, segmentler=()):
    """(mumkun kodlar, {kod: neden}) birim icin."""
    oz = b.get("ozet") or {}
    mumkun, imkansiz = [], {}

    def ekle(kod, olur, neden=""):
        if olur:
            mumkun.append(kod)
        else:
            imkansiz[kod] = neden
    if b["tur"] == "satir":
        if b.get("coklu"):               # modelin en cok kullandigi kolonlar birlikte
            ekle("kume", True)
            ekle("kume_hedef", hedef_ikili, "Hedef iki sınıflı (0 ve 1) değil.")
            ekle("svd", True)
            ekle("aykiri", True)
            ekle("izo", True)
            return mumkun, imkansiz
        ekle("eksik_sayi", b.get("bosu_olan", 1) > 0, "Hiçbir kolonda boş değer yok.")
        ekle("aykiri", (b.get("sayisal_sayi") or 0) >= COKLU_EN_AZ,
             "En az %s sayısal kolon gerekir." % COKLU_EN_AZ)
        ekle("izo", (b.get("sayisal_sayi") or 0) >= COKLU_EN_AZ,
             "En az %s sayısal kolon gerekir." % COKLU_EN_AZ)
        return mumkun, imkansiz
    if b["tur"] == "grup":
        ekle("yogunlasma", True)
        return mumkun, imkansiz
    if b["tur"] == "cift":
        t = b.get("cift")
        if t == "kat":
            ekle("kesisim", True)
            return mumkun, imkansiz
        if t == "kxs":
            ekle("grup_ort", True)
            ekle("grup_sapma", True)
            ekle("grup_maks", True)
            ekle("grup_hucre", hedef_ikili, "Hedef iki sınıflı (0 ve 1) değil.")
            return mumkun, imkansiz
        if t == "arasi":
            if b.get("tip") == "kategorik":
                ekle("kesisim", True)
            else:
                ekle("net", True)
                ekle("cift_oran", True)
                ekle("carpim", True)
                ekle("cift_toplam", True)
                ekle("hucre", hedef_ikili, "Hedef iki sınıflı (0 ve 1) değil.")
            return mumkun, imkansiz
        ekle("net", t == "yon", "Yalnız gelen ile giden gibi yön çiftinde.")
        ekle("cift_oran", t == "yon", "Yalnız gelen ile giden gibi yön çiftinde.")
        ekle("ort", t == "ort", "Yalnız tutar ile adet çiftinde.")
        ekle("pay", t == "pay", "Yalnız alt kırılım ile toplam çiftinde.")
        ekle("carpim", True)
        ekle("hucre", hedef_ikili, "Hedef iki sınıflı (0 ve 1) değil.")
        return mumkun, imkansiz
    if b["tip"] == "tarih":
        ekle("tarih_parca", True)
        return mumkun, imkansiz
    if b["tip"] == "metin":
        ekle("metin_bicim", True)
        return mumkun, imkansiz
    if b["tip"] == "kategorik":
        tekil = oz.get("tekil") or 0
        ekle("frekans", True)
        ekle("onehot", tekil <= ONEHOT_EN_COK, "%s değer var; one-hot en çok %s değerli kolonda."
             % (tekil, ONEHOT_EN_COK))
        ekle("woe", hedef_ikili, "Hedef iki sınıflı (0 ve 1) değil.")
        ekle("hedef_ort", hedef_ikili, "Hedef iki sınıflı (0 ve 1) değil.")
        return mumkun, imkansiz
    neg = bool(oz.get("negatif"))
    tekil = oz.get("tekil") or 0
    sifir = oz.get("sifir_pay") or 0
    ekle("kare", tekil >= 3, "Farklı değer sayısı az (%s); kare terimi yeni bilgi taşımaz." % tekil)
    az = "Farklı değer sayısı az (%s); dağılım dönüşümü anlamsız." % tekil
    ekle("kup", tekil >= 3, az)
    ekle("log", tekil >= 3 and not neg, az if tekil < 3 else "Negatif değer var; işaretli logaritma kullanılır.")
    ekle("islog", tekil >= 3 and neg, az if tekil < 3 else "Negatif değer yok; logaritma kullanılır.")
    ekle("karekok", tekil >= 3 and not neg, az if tekil < 3 else "Negatif değer var; karekök alınamaz.")
    ekle("ters", tekil >= 3, az)
    ekle("yeo", tekil >= TEKIL_EN_AZ, az)
    ekle("winsor", tekil >= TEKIL_EN_AZ, az)
    ekle("rank", tekil >= TEKIL_EN_AZ, az)
    ekle("isaret", neg, "Negatif değer yok; işaret sıfır bayrağıyla aynı bilgiyi verir.")
    ekle("sifir", 0.01 <= sifir <= 0.99, "Sıfırın payı %%%s; bayrak bilgi taşımaz."
         % ("%.1f" % (100 * sifir)).replace(".", ","))
    ekle("esik", True)
    ekle("dilim", tekil >= TEKIL_EN_AZ, az)
    ekle("dilim_woe", hedef_ikili and tekil >= TEKIL_EN_AZ,
         az if tekil < TEKIL_EN_AZ else "Hedef iki sınıflı (0 ve 1) değil.")
    ekle("kova", True)
    ekle("segment", bool(segmentler), "Segment olarak kullanılabilecek az değerli kategorik kolon yok.")
    ekle("grup_oran", bool(segmentler) and not neg,
         "Segment kolonu yok ya da negatif değer var (medyana oran anlamsız).")
    pn = "Müşteri başına tek satır var (ya da kimlik ve dönem kolonu tanımlı değil); önceki dönem yok."
    ekle("gecikme", bool(b.get("panel")), pn)
    ekle("kayan", bool(b.get("panel")), pn)
    if b["tur"] == "aile":
        n = len(b["kolonlar"])
        ekle("oran", True)
        ekle("fark", True)
        ekle("norm", True)
        topl = b.get("istat") in ("toplam", "adet", "")
        ekle("buyume", topl and not neg,
             "Yalnız toplam ya da adet gibi toplanabilir ve negatif olmayan ölçüde.")
        ekle("egim", n >= 3, "En az 3 pencere gerekir (%s var)." % n)
        ekle("dk", n >= 3, "En az 3 pencere gerekir (%s var)." % n)
        ekle("ardisik", n >= 3 and topl and not neg,
             "En az 3 pencere ve toplanabilir, negatif olmayan ölçü gerekir.")
        ekle("oran_tum", n >= 3, "Bütün çiftler için en az 3 pencere gerekir (2 pencerede Oran ile aynı).")
        ekle("fark_tum", n >= 3, "Bütün çiftler için en az 3 pencere gerekir (2 pencerede Fark ile aynı).")
        ekle("toplam_tum", n >= 2, "En az 2 pencere gerekir.")
        ekle("carpim_tum", n >= 2, "En az 2 pencere gerekir.")
        dn = "Toplanabilir (toplam ya da adet) ve negatif olmayan birikimli ölçü gerekir."
        ekle("donem", topl and not neg, dn)
        ekle("donem_pay", topl and not neg, dn)
        ekle("donem_oran", topl and not neg, dn)
        ekle("en_yogun", n >= 2 and topl and not neg,
             "Toplanabilir ve negatif olmayan ölçü gerekir.")
        cn = "En az %s pencere gerekir (%s var)." % (COKLU_EN_AZ, n)
        ekle("kume", n >= COKLU_EN_AZ, cn)
        ekle("kume_hedef", n >= COKLU_EN_AZ and hedef_ikili,
             cn if n < COKLU_EN_AZ else "Hedef iki sınıflı (0 ve 1) değil.")
        ekle("svd", n >= COKLU_EN_AZ, cn)
        ekle("aykiri", n >= COKLU_EN_AZ, cn)
    return mumkun, imkansiz


# ---------------------------------------------------------------------------
# KURAL ONERISI (dil modeline ulasilamazsa)
# ---------------------------------------------------------------------------
def kural_onerisi(b, model_turu="agac", katki=None):
    """{"sec", "param", "gerekce", "secilmeyen"}: veriye bakan varsayilan.
    Katki olcumu varsa: olculen kodlardan IV artisi belirgin ve kaynakla
    ayni sirada olmayanlar secilir, gerekce sayilarla."""
    if katki and katki.get("kodlar"):
        kod = katki["kodlar"]
        aday = sorted([c for c in katki_kodlari(b, model_turu) if katki_degerli(kod.get(c))],
                      key=lambda c: (-max(kod[c].get("uyum") or 0, kod[c].get("agac") or 0), -kod[c]["iv"]))
        # Birbiriyle ayni sirada olanlardan (benzer) IV'si yuksek olan kalir.
        sec = []
        for c in aday:
            uy = uyum_degerli(kod[c])    # dogrusal uyumla degerli olan, sirasi ayni diye elenmez
            if not any(x in (kod[c].get("benzer") or {}) for x in sec if not uy or x in UYUM_KODLARI):
                sec.append(c)
        sec = [c for c in katki_kodlari(b, model_turu) if c in sec]
        for c, ust, _n in TEKRAR_KESIN:
            if c in sec and ust in sec:
                sec.remove(c)
        param = {c: {"segment": kod[c]["segment"]} for c in sec if c in ("segment", "grup_oran")
                 and kod[c].get("segment")}
        g1, g2 = katki_gerekcesi(b, katki, sec, model_turu)
        return {"sec": sec, "param": param, "gerekce": g1 or "Ölçülen dönüşümlerin hiçbiri modelde belirgin "
                "artış getirmedi.", "secilmeyen": g2}
    oz = b.get("ozet") or {}
    mm = set(model_mumkun(b, model_turu))
    sec, neden = [], []
    if b["tur"] == "satir":
        if "eksik_sayi" not in mm:
            return {"sec": [], "param": {}, "secilmeyen": "",
                    "gerekce": "Kolonların birlikte çizdiği profil ölçümle seçilir."}
        return {"sec": ["eksik_sayi"], "param": {}, "secilmeyen": "",
                "gerekce": "%s kolonda boş hücre var; satırdaki eksik sayısı eksik bilgi profilini taşır."
                % oz.get("bosu_olan", 0)}
    if b["tur"] == "grup":
        return {"sec": ["yogunlasma"], "param": {}, "secilmeyen": "",
                "gerekce": "Aynı toplamın %s alt kırılımı var: dağılımın tek kırılımda toplanıp "
                "toplanmadığı (yoğunlaşma)." % len(b["kolonlar"])}
    if b["tur"] == "cift" and b.get("cift") == "arasi":
        return {"sec": [c for c in b.get("oneri_islem") or [] if c in mm], "param": {},
                "secilmeyen": "", "gerekce": b.get("gerekce") or ""}
    if b["tur"] == "cift":
        t = b.get("cift")
        sec = {"yon": ["net", "cift_oran"], "ort": ["ort"], "pay": ["pay"]}.get(t, [])
        return {"sec": [s for s in sec if s in mm], "param": {}, "secilmeyen": "",
                "gerekce": {"yon": "Gelen ile giden çifti: net akış ve oranı.",
                            "ort": "Tutar ile adet çifti: işlem başına ortalama tutar.",
                            "pay": "Alt kırılım ile toplam: alt kırılımın payı."}.get(t, "")}
    if b["tip"] == "kategorik":
        sec = ["frekans"]
        if "onehot" in mm and (oz.get("tekil") or 0) <= 5:
            sec.append("onehot")
        if "woe" in mm:
            sec.append("woe")
        return {"sec": sec, "param": {}, "secilmeyen": "",
                "gerekce": "%s farklı değer: frekans%s%s." % (
                    oz.get("tekil"), ", one-hot" if "onehot" in sec else "",
                    ", WoE (hedef iki sınıflı)" if "woe" in sec else "")}
    if b["tur"] == "aile":
        # Normalize oran, oranin sabit katidir (ayni bilgi); yalniz oran.
        sec += ["oran"]
        neden.append("aynı ölçünün %s penceresi: kısa / uzun pencere oranı"
                     % len(b["kolonlar"]))
        if "egim" in mm:
            sec.append("egim")
            neden.append("eğim")
    sec = [s for s in sec if s in mm]
    if not sec and b["tur"] == "kolon" and b.get("tip") != "kategorik":
        neden = ["tek kolonda yeni bilgi üreten dönüşüm ölçümle seçilir; ölçek dönüşümleri 03.1 Tek "
                 "Değişken Analizi'nde kararlaştırılır"]
    return {"sec": sec, "param": {}, "secilmeyen": "",
            "gerekce": ("; ".join(neden) + ".").capitalize() if neden else ""}


# ---------------------------------------------------------------------------
# UYGULAMA
# ---------------------------------------------------------------------------
def _sayi(s):
    return pd.to_numeric(s, errors="coerce")


def _bol(a, b):
    return a / b.replace(0, np.nan)


def _kat_no(n):
    return np.arange(n) % KAT_SAYISI


def _hedef_kodla(k, y, tr, tur):
    """k: kategori (str), y: hedef (0/1), tr: train maskesi. Doner: (seri,
    tam train haritasi, varsayilan). Train satirlari kat disi."""
    ktr, ytr = k[tr], y[tr]
    gecerli = ytr.notna()
    ktr, ytr = ktr[gecerli], ytr[gecerli].astype(float)

    def harita(kk, yy):
        g = yy.groupby(kk)
        n, olay = g.size(), g.sum()
        if tur == "woe":
            B, G = float(yy.sum()), float(len(yy) - yy.sum())
            olmayan = n - olay
            return (np.log((olmayan + 0.5) / (G + 0.5)) - np.log((olay + 0.5) / (B + 0.5))), 0.0
        onsel = float(yy.mean()) if len(yy) else 0.0
        return (olay + HEDEF_YUMUSAK * onsel) / (n + HEDEF_YUMUSAK), onsel
    tam, vars_ = harita(ktr, ytr)
    sonuc = k.map(tam).astype(float).fillna(vars_)
    # Kat disi: train satiri kendi katinin disindaki satirlardan
    idx = ktr.index
    katlar = pd.Series(_kat_no(len(idx)), index=idx)
    for f in range(KAT_SAYISI):
        ic = katlar.index[katlar == f]
        dis_ = katlar.index[katlar != f]
        h, v = harita(ktr[dis_], ytr[dis_])
        sonuc.loc[ic] = ktr[ic].map(h).astype(float).fillna(v).values
    return sonuc, {str(a): round(float(b), 6) for a, b in tam.items()}, round(float(vars_), 6)


def _kategori(s):
    return s.astype(object).where(s.notna(), "__BOS__").astype(str)


def _dilim_sinirlari(xt, dilim):
    """Egitim degerlerinden esit sayili dilim sinirlari (tekrarsiz; 10 anlamli hane)."""
    if not len(xt):
        return []
    q = np.unique(xt.quantile(np.linspace(0.0, 1.0, dilim + 1)[1:-1]).to_numpy(dtype=float))
    return sorted({float("%.10g" % v) for v in q if np.isfinite(v)})


def _dilim_kategori(x, sinirlar):
    """Sayisal seri -> dilim etiketi (metin): "0", "1", ...; bos deger "B"."""
    kod = np.searchsorted(np.asarray(sinirlar, dtype=float), x.to_numpy(dtype=float), side="right")
    return pd.Series(kod, index=x.index).astype(str).where(x.notna(), "B")


def _dilim_ifadesi(s_, sinirlar):
    """_dilim_kategori'nin uretim kodundaki karsiligi."""
    return ('pd.Series(np.searchsorted(np.array(%r), %s.to_numpy(dtype=float), side="right"), index=df.index)'
            '.astype(str).where(%s.notna(), "B")' % (list(sinirlar), s_, s_))


def _yuvarla10(v):
    return float("%.10g" % float(v))


def coklu_z(df, og):
    """Cok kolonlu donusumlerin ortak tabani: kolonlar egitimdeki %1 ve %99
    sinirlarina kirpilir, egitim ortalamasi cikarilir, standart sapmaya
    bolunur; bos hucre 0 (ortalama). og: {"kolonlar", "alt", "ust", "ort",
    "olcek"}. Doner: (n, p) dizi."""
    X = np.column_stack([_sayi(df[k]).to_numpy(dtype=float) for k in og["kolonlar"]])
    X = np.clip(X, np.array(og["alt"], dtype=float), np.array(og["ust"], dtype=float))
    return np.nan_to_num((X - np.array(og["ort"], dtype=float)) / np.array(og["olcek"], dtype=float))


def _coklu_ogren(df, kol, tr):
    """coklu_z'nin ogrenilen degerleri (egitim satirlarindan) ve uretim
    kodundaki ifadesi. Sabit ya da bos kolon disarida kalir. Doner: (og,
    ifade) ya da (None, "") (en az iki kolon kalmadiysa)."""
    og = {"kolonlar": [], "alt": [], "ust": [], "ort": [], "olcek": []}
    for k in kol:
        if k not in df.columns or not pd.api.types.is_numeric_dtype(df[k]):
            continue
        x = _sayi(df[k])
        xt = x[tr].dropna()
        if len(xt) < 2:
            continue
        a, u = _yuvarla10(xt.quantile(0.01)), _yuvarla10(xt.quantile(0.99))
        xc = xt.clip(a, u)
        m, sd = _yuvarla10(xc.mean()), _yuvarla10(xc.std(ddof=0))
        if not np.isfinite(sd) or sd <= 0:
            continue
        og["kolonlar"].append(k)
        og["alt"].append(a)
        og["ust"].append(u)
        og["ort"].append(m)
        og["olcek"].append(sd)
    if len(og["kolonlar"]) < 2:
        return None, ""
    ifade = ("np.nan_to_num((np.clip(pd.concat([%s], axis=1).to_numpy(dtype=float), np.array(%r), np.array(%r)) "
             "- np.array(%r)) / np.array(%r))"
             % (", ".join('_s(df, "%s")' % k for k in og["kolonlar"]), og["alt"], og["ust"], og["ort"], og["olcek"]))
    return og, ifade


def _ana_bilesenler(Zt, adet):
    """Egitim satirlarindan ilk `adet` ana bilesenin agirliklari ((adet, p);
    her bilesenin en buyuk agirligi arti)."""
    w, V = np.linalg.eigh(Zt.T @ Zt / float(max(len(Zt), 1)))
    cikti = []
    for i in np.argsort(-w)[:adet]:
        v = V[:, i]
        if v[int(np.argmax(np.abs(v)))] < 0:
            v = -v
        cikti.append([_yuvarla10(x) for x in v])
    return np.array(cikti, dtype=float)


def _kume_merkezleri(Zt, k=KUME_SAYI, tur=25):
    """k-ortalama kume merkezleri (egitim satirlarindan). Belirlenimci
    baslangic: satirlar ilk ana bilesene gore siralanir, esit aralikli k
    satir alinir. Doner: (k, p) dizi ya da None (satir azsa)."""
    n = len(Zt)
    if n < 10 * k:
        return None
    sira = np.argsort(Zt @ _ana_bilesenler(Zt, 1)[0], kind="stable")
    C = Zt[sira[((np.arange(k) + 0.5) * n / k).astype(int)]].copy()
    z2 = (Zt ** 2).sum(axis=1)[:, None]
    for _ in range(tur):
        et = np.argmin(z2 - 2.0 * (Zt @ C.T) + (C ** 2).sum(axis=1)[None, :], axis=1)
        yeni = np.vstack([Zt[et == j].mean(axis=0) if (et == j).any() else C[j] for j in range(k)])
        if np.allclose(yeni, C, atol=1e-7):
            break
        C = yeni
    return np.array([[_yuvarla10(x) for x in c] for c in C], dtype=float)


def kume_no(Z, C):
    """Her satirin en yakin kumesi (0 .. k - 1)."""
    return np.argmin(((Z[:, None, :] - np.asarray(C, dtype=float)[None, :, :]) ** 2).sum(axis=2), axis=1)


def _izo_c(n):
    """n satirli yaprakta beklenen ek yol uzunlugu (izolasyon ormaninin duzeltmesi)."""
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    return 2.0 * (math.log(n - 1.0) + 0.5772156649) - 2.0 * (n - 1.0) / n


def izo_ogren(Zt, agac=IZO_AGAC, ornek=IZO_ORNEK, derinlik=IZO_DERINLIK):
    """Izolasyon ormani (egitim satirlarindan; belirlenimci tohum). Her agac `ornek` satirla, rastgele
    kolon ve o kolonun en kucuk / en buyuk degeri arasinda rastgele esikle kurulur; derinlik sinirlidir.
    Agaclar tam ikili yigin duzenindedir (dugum i'nin cocuklari 2i + 1 ve 2i + 2). Doner: (F kolon no
    (yaprakta -1), S esik, U yaprakta yol uzunlugu): (agac, 2^(derinlik + 1) - 1) diziler."""
    rs = np.random.RandomState(17)
    n = len(Zt)
    M = 2 ** (derinlik + 1) - 1
    F = -np.ones((agac, M), dtype=int)
    S, U = np.zeros((agac, M)), np.zeros((agac, M))
    for t in range(agac):
        yigin = [(0, rs.choice(n, size=min(ornek, n), replace=False), 0)]
        while yigin:
            dugum, satir, d = yigin.pop()
            alt = Zt[satir]
            uygun = np.flatnonzero(alt.max(axis=0) > alt.min(axis=0)) if (d < derinlik and len(satir) > 1) else []
            if not len(uygun):
                U[t, dugum] = d + _izo_c(len(satir))
                continue
            f = int(uygun[rs.randint(len(uygun))])
            e = round(float(rs.uniform(alt[:, f].min(), alt[:, f].max())), 4)
            sag = alt[:, f] > e
            if sag.all() or not sag.any():
                U[t, dugum] = d + _izo_c(len(satir))
                continue
            F[t, dugum], S[t, dugum] = f, e
            yigin.append((2 * dugum + 1, satir[~sag], d + 1))
            yigin.append((2 * dugum + 2, satir[sag], d + 1))
    return F, S, np.round(U, 3)


def izo_puan(Z, F, S, U, derinlik=IZO_DERINLIK, ornek=IZO_ORNEK):
    """Izolasyon ormani puani (0 ile 1; 1'e yakin sira disi): 2^(-ortalama yol / c(ornek))."""
    F, S, U = np.asarray(F, dtype=int), np.asarray(S, dtype=float), np.asarray(U, dtype=float)
    nd = np.zeros((len(F), len(Z)), dtype=int)
    r = np.arange(len(Z))[None, :]
    for _ in range(derinlik):
        f = np.take_along_axis(F, nd, axis=1)
        nd = np.where(f >= 0, 2 * nd + 1 + (Z[r, np.maximum(f, 0)] > np.take_along_axis(S, nd, axis=1)), nd)
    return 2.0 ** (-np.take_along_axis(U, nd, axis=1).mean(axis=0) / _izo_c(ornek))


def _izo_ifadesi(zif, F, S, U, derinlik=IZO_DERINLIK, ornek=IZO_ORNEK):
    """izo_puan'in uretim kodundaki karsiligi (tek ifade; yardimci fonksiyon gerektirmez)."""
    adim = "np.zeros((len(_F), len(_Z)), dtype=int)"
    for _ in range(derinlik):
        adim = "_g(%s)" % adim
    return ("pd.Series((lambda _Z, _F, _S, _U: (lambda _g: 2.0 ** (-np.take_along_axis(_U, %s, axis=1).mean(axis=0) / %r))"
            "(lambda _n: (lambda _f: np.where(_f >= 0, 2 * _n + 1 + (_Z[np.arange(len(_Z))[None, :], np.maximum(_f, 0)] > "
            "np.take_along_axis(_S, _n, axis=1)), _n))(np.take_along_axis(_F, _n, axis=1))))"
            "(%s, np.array(%r), np.array(%r), np.array(%r)), index=df.index)"
            % (adim, _izo_c(ornek), zif, np.asarray(F).tolist(), np.asarray(S).tolist(), np.asarray(U).tolist()))


def _coklu_uygula(df, b, kod, tr, y, koy):
    """Cok kolonlu donusumler (kolonlar BIRLIKTE): kume, kume_hedef, svd,
    aykiri. Pencere ailesinde, modelin en cok kullandigi kolonlarda ve
    (yalniz aykiri) butun sayisal kolonlarda."""
    kol = [k for k in b["kolonlar"] if k in df.columns and pd.api.types.is_numeric_dtype(df[k])]
    og, zif = _coklu_ogren(df, kol, tr)
    if og is None:
        return
    kul = og["kolonlar"]
    Z = coklu_z(df, og)
    tumu = b["tur"] == "satir" and not b.get("coklu")
    kok = "SATIR" if tumu else ("ONEMLI" if b["tur"] == "satir" else b["ad"])
    # Kaynak kolonlarinin hepsi bos olan satir bos kalir (butun kolonlarda gerek yok: kod uzamasin).
    dolu = None if tumu else pd.concat([_sayi(df[k]) for k in kul], axis=1).notna().any(axis=1)
    mask_kod = "" if tumu else ".where(pd.concat([%s], axis=1).notna().any(axis=1))" % ", ".join(
        '_s(df, "%s")' % k for k in kul)

    def seri(v):
        s_ = pd.Series(v, index=df.index).astype(float)
        return s_ if dolu is None else s_.where(dolu)
    Zt = Z[tr.to_numpy(dtype=bool)]
    if kod == "izo":
        if len(Zt) < 2:
            return
        ornek = int(min(IZO_ORNEK, len(Zt)))
        F, S, U = izo_ogren(Zt, ornek=ornek)
        ad = "SATIR_IZO" if tumu else kok + "__IZO"
        koy(ad, seri(izo_puan(Z, F, S, U, ornek=ornek)), kod, b, kul,
            _kodla(ad, _izo_ifadesi(zif, F, S, U, ornek=ornek) + mask_kod),
            "%s kolonla kurulan izolasyon ormanının sıra dışılık puanı (%s ağaç, ağaç başına %s eğitim satırı, "
            "derinlik %s; 1'e yakınsa kolonlarının birleşimi ender görülen müşteri)."
            % (len(kul), IZO_AGAC, ornek, IZO_DERINLIK),
            {"coklu": og, "izo": {"agac": IZO_AGAC, "ornek": ornek, "derinlik": IZO_DERINLIK}})
        return
    if kod == "aykiri":
        koy(kok + "__AYKIRI" if not tumu else "SATIR_AYKIRI", seri(np.sqrt((Z ** 2).mean(axis=1))), kod, b, kul,
            _kodla(kok + "__AYKIRI" if not tumu else "SATIR_AYKIRI",
                   "pd.Series(np.sqrt((%s ** 2).mean(axis=1)), index=df.index)%s" % (zif, mask_kod)),
            "%s kolonun değerlerinin eğitimdeki tipik değerlerden uzaklığı (ölçekli farkların karelerinin "
            "ortalamasının karekökü; 0'a yakınsa tipik)." % len(kul), {"coklu": og})
        if tumu:
            X = np.column_stack([_sayi(df[k]).to_numpy(dtype=float) for k in kul])
            with np.errstate(invalid="ignore"):
                uc = ((X < np.array(og["alt"])) | (X > np.array(og["ust"]))).sum(axis=1).astype(float)
            koy("SATIR_UC_SAYISI", uc, kod, b, kul,
                _kodla("SATIR_UC_SAYISI", "pd.Series((lambda _t: ((_t < np.array(%r)) | (_t > np.array(%r)))"
                       ".sum(axis=1).astype(float))(pd.concat([%s], axis=1).to_numpy(dtype=float)), index=df.index)"
                       % (og["alt"], og["ust"], ", ".join('_s(df, "%s")' % k for k in kul))),
                "Satırda değeri eğitimdeki %%1 ve %%99 sınırlarının dışında olan kolon sayısı (%s kolon "
                "üzerinden)." % len(kul), {"coklu": og})
        return
    if kod == "svd":
        W = _ana_bilesenler(Zt, max(1, min(ANA_SAYI, len(kul) - 1)))
        for i, w in enumerate(W, 1):
            ad = "%s__ANA%d" % (kok, i)
            koy(ad, seri(Z @ w), kod, b, kul,
                _kodla(ad, "pd.Series(%s @ np.array(%r), index=df.index)%s" % (zif, w.tolist(), mask_kod)),
                "%s kolonun %s. ana bileşeni (ölçekli değerlerin ağırlıklı toplamı; ağırlıklar eğitimden)."
                % (len(kul), i), {"coklu": og, "agirlik": w.tolist()})
        return
    C = _kume_merkezleri(Zt)
    if C is None:
        return
    if kod == "kume":
        for j in range(len(C)):
            ad = "%s__KUME_UZ%d" % (kok, j + 1)
            koy(ad, seri(np.sqrt(((Z - C[j]) ** 2).sum(axis=1))), kod, b, kul,
                _kodla(ad, "pd.Series(np.sqrt(((%s - np.array(%r)) ** 2).sum(axis=1)), index=df.index)%s"
                       % (zif, C[j].tolist(), mask_kod)),
                "%s kolona birlikte bakan %s kümeden %s.'sinin merkezine uzaklık (kümeler eğitimden)."
                % (len(kul), len(C), j + 1), {"coklu": og, "merkez": C[j].tolist()})
        return
    if kod == "kume_hedef" and y is not None:
        kat = pd.Series(kume_no(Z, C), index=df.index).astype(str)
        deger, hm, vars_ = _hedef_kodla(kat, y, tr, "hedef_ort")
        ad = "%s__KUME_ORAN" % kok
        koy(ad, deger if dolu is None else deger.where(dolu), kod, b, kul,
            _kodla(ad, "pd.Series(np.argmin(((%s[:, None, :] - np.array(%r)[None, :, :]) ** 2).sum(axis=2), axis=1), "
                   "index=df.index).astype(str).map(%r).fillna(%r)%s" % (zif, C.tolist(), hm, vars_, mask_kod)),
            "%s kolona birlikte bakan %s kümeden müşterinin kümesindeki yumuşatılmış hedef oranı (eğitimden; "
            "eğitimde kat dışı, %s kat)." % (len(kul), len(C), KAT_SAYISI),
            {"harita": hm, "varsayilan": vars_, "coklu": og,
             "hedef_kodlama": {"tur": "hedef_ort", "kaynaklar": kul, "kume": {"coklu": og, "merkez": C.tolist()}}})


def kat_disi_hedef_kodu(df, kaynaklar, tur, hedef, tr, sinirlar=None, kume=None, ara=None):
    """Hedef kodlamali kolonun (WoE / hedef ortalamasi) degerleri: train
    satirlarinda KAT DISI, digerlerinde tam train haritasi. Tablo kod
    satirlarindan yeniden kurulurken train satirlarina tam harita
    yazilmasin (hedef sizintisi) diye kullanilir. kaynaklar: [kolon] ya da
    [a, c] (kesisim). ara: ust nesil kolonunda girdi olan uretilmis
    kolonlarin tanimi ({ad: {"ifade"}}); tabloda yoksa once onlar hesaplanir.
    Doner: seri ya da None."""
    if ara:
        df = ara_kolonlar(df, [{"ara": ara}])
    if not hedef or hedef not in df.columns or any(k not in df.columns for k in kaynaklar):
        return None
    if kume:
        # Kumenin hedef orani: kategori, satirin en yakin kumesi (ogrenilen merkezlerle).
        k = pd.Series(kume_no(coklu_z(df, kume["coklu"]), kume["merkez"]), index=df.index).astype(str)
    elif sinirlar:
        # Dilimin / hucrenin risk puani: kategori, kolonun dilimi (ogrenilen sinirlarla).
        # (Siniri olan kaynak sayisal dilimdir; olmayan kategoriktir: kategori ile dilimin hucresi.)
        parca = lambda c_: _dilim_kategori(_sayi(df[c_]), sinirlar[c_]) if c_ in sinirlar else _kategori(df[c_])
        k = parca(kaynaklar[0])
        for c in kaynaklar[1:]:
            k = k + "|" + parca(c)
    else:
        k = _kategori(df[kaynaklar[0]])
        for c in kaynaklar[1:]:
            k = k + "|" + _kategori(df[c])
    y = pd.to_numeric(df[hedef], errors="coerce")
    tr = pd.Series(tr, index=df.index).fillna(False).astype(bool)
    seri, _h, _v = _hedef_kodla(k, y, tr, "woe" if tur == "woe" else "hedef_ort")
    return seri


def _kodla(ad, ifade):
    return 'df["%s"] = %s' % (ad, ifade)


# ---------------------------------------------------------------------------
# NESILLER: uretilen kolonlar YENIDEN GIRDI olur. 1. nesil ham kolonlardan uretilir. Birlikte olcumde
# yeni bilgi veren, saglam ve salt aritmetik (egitimden ogrenilen degeri olmayan) kolonlar 2. neslin
# girdisidir: kendi donusumleri (oranin logaritmasi) ve baska kolonlarla / birbirleriyle ciftleri (A / B
# carpi C: uc kolonun etkilesimi; oranlarin orani). 2. nesilde yeni bilgi verenler 3. neslin girdisi olur.
# Yeni bilgi veren cikmayinca ya da KATMAN_EN_COK nesilde durur. Her nesil, onceki nesillerin yeni bilgi
# veren kolonlari TABAN MODELDE iken olculur: bir ust nesil kolonu ancak onlarin ustune bilgi katiyorsa kalir.
# Ust nesil kolonunun kod satiri KENDI BASINA calisir (girdisi olan uretilmis kolonun ifadesi yerine konur);
# girdisi sonradan uretilmese de kolon uretilebilir.
# ---------------------------------------------------------------------------
KATMAN_EN_COK = 3                # toplam nesil sayisi (1. nesil: ham kolonlardan uretilenler)
KATMAN_EBEVEYN_EN_COK = 30       # bir nesilden sonrakine girdi olan en cok kolon (en cok bilgi verenler)
KATMAN_CIFT = 200                # ust nesilde her yoldan (model, tarama) alinacak en cok kolon cifti
KATMAN_RASTGELE = 40              # ust nesilde RASTGELE secilen (girdi kolon, baska kolon / aile) cifti sayisi
KATMAN_KAZANC = 0.001            # nesil C-value'yu (agac ya da dogrusal) en az bu kadar artirmadiysa sonraki nesle gecilmez
KATMAN_IFADE_EN_COK = 4000       # girdi olacak kolonun ifadesi bundan uzunsa girdi olmaz (kod satiri kisa kalsin)
AD_EN_COK = 96                   # uretilen kolon adi bundan uzunsa kisaltilir (sozluk ve tablo siniri 128)


def _bol_genel(a, b):
    """Uretim kodundaki _bol (payda seri ya da sayi)."""
    if isinstance(b, pd.Series):
        b = b.replace(0, np.nan)
    elif b == 0:
        return np.nan
    return a / b


def _ifade_ortami(df):
    """Kodun kendi urettigi tek ifadeyi (kod satirinin sag yani) hesaplamak icin ad alani."""
    # (object: kategorik kolonun formulunde «.astype(object)» gecer; yoksa formul hesaplanamaz.)
    guvenli = {f.__name__: f for f in (len, zip, float, int, str, bool, abs, min, max, sum, round, range, list, dict,
                                       tuple, set, sorted, enumerate, isinstance, object)}
    return {"np": np, "pd": pd, "df": df, "_bol": _bol_genel, "__builtins__": guvenli,
            "_s": lambda d_, kol: pd.to_numeric(d_[kol], errors="coerce")}


def kod_satiri_degeri(df, satir):
    """Kod satirinin (df["AD"] = ifade) tabloda urettigi deger: URETIMDEKI deger (hedefe bakan donusumde
    egitim satirlari da tam egitim haritasiyla). Hesaplanamazsa None."""
    import ast
    try:
        ifade = str(satir).split(" = ", 1)[1]
        ast.parse(ifade, mode="eval")
        return pd.Series(eval(ifade, _ifade_ortami(df)), index=df.index).astype(float)      # pylint: disable=eval-used
    except Exception as e:      # pylint: disable=broad-except
        print("02.2 kod satırı hesaplanamadı: %s: %s" % (type(e).__name__, str(e)[:160]), flush=True)
        return None


def ara_kolonlar(df, birimler):
    """Birimlerin ARA KOLONLARINI (ust nesle girdi olan uretilmis kolonlar; birimde "ara": {ad: {"ifade",
    "kaynaklar", "aciklama"}}) tabloya ekler (tablonun kendisi degismez). Ifade kodun kendi urettigi,
    yalniz ham kolonlara bakan tek ifadedir."""
    gerek = {}
    for b in birimler or []:
        for ad, t in (b.get("ara") or {}).items():
            if ad not in df.columns and ad not in gerek and isinstance(t, dict) and t.get("ifade"):
                gerek[ad] = str(t["ifade"])
    if not gerek:
        return df
    import ast
    ortam = _ifade_ortami(df)
    yeni = {}
    for ad, ifade in gerek.items():
        try:
            ast.parse(ifade, mode="eval")
            v = pd.Series(eval(ifade, ortam), index=df.index).astype(float)      # pylint: disable=eval-used
            yeni[ad] = v.where(np.isfinite(v))
        except Exception as e:      # pylint: disable=broad-except
            print("02.2 ara kolon hesaplanamadı (%s): %s" % (ad, str(e)[:160]), flush=True)
    return pd.concat([df, pd.DataFrame(yeni, index=df.index)], axis=1) if yeni else df


def uygula(df, birimler, karar, tr, hedef=None):
    """Kararlari uygular. karar: {birim id: {"sec": [kod], "param": {kod:
    {...}}, "haric": {kod: [uretilmeyecek kolon adi]}}}. tr: train maskesi
    (bool Series). Doner: (yeni {ad: seri},
    kayitlar [{"ad", "kod", "birim", "kaynaklar", "kod_satiri", "aciklama",
    "ogrenilen"}], hatalar [str])."""
    yeni, kayit, hatalar = {}, [], []
    df = ara_kolonlar(df, [b for b in birimler if b["id"] in (karar or {})])
    tr = tr.reindex(df.index).fillna(False).astype(bool) if tr is not None \
        else pd.Series(True, index=df.index)
    y = pd.to_numeric(df[hedef], errors="coerce") if hedef and hedef in df.columns else None
    harita = {b["id"]: b for b in birimler}
    atla = set()                         # o an uygulanan (birim, kod) icin uretilmeyecek kolonlar

    def koy(ad, seri, kod, b, kaynaklar, satir, aciklama, ogrenilen=None):
        # Ad duzeltilirse (Turkce karakter, bosluk) kod satiri da duzeltilmis
        # adla yazilir: bellekteki kolon ile uretim kodunun kolonu ayni olur.
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", ad):
            eski, ad = ad, guvenli_ad(ad)
            satir = str(satir or "").replace('df["%s"] =' % eski, 'df["%s"] =' % ad)
        if len(ad) > AD_EN_COK:
            # Ust nesilde adlar uzar (girdinin adi + islem + oteki kolon): basi korunur, sonuna adin
            # tamamindan hesaplanan kisa bir damga eklenir (ayni kolon her seferinde ayni adi alir).
            import hashlib
            eski, ad = ad, "%s__K%s" % (ad[:AD_EN_COK - 12].rstrip("_"), hashlib.sha1(ad.encode("utf-8")).hexdigest()[:8].upper())
            satir = str(satir or "").replace('df["%s"] =' % eski, 'df["%s"] =' % ad)
        if ad in df.columns or ad in yeni or ad in atla:
            return
        seri = pd.Series(seri, index=df.index).astype(float)
        seri = seri.where(np.isfinite(seri))
        yeni[ad] = seri
        k_ = {"ad": ad, "kod": kod, "birim": b["id"], "kaynaklar": list(kaynaklar),
              "kod_satiri": satir, "aciklama": aciklama, "ogrenilen": ogrenilen or {}}
        ara = b.get("ara") or {}
        girdi = [x for x in kaynaklar if x in ara]
        if girdi:
            # UST NESIL: girdisi uretilmis bir kolon. Kod satiri kendi basina calissin diye girdinin
            # ifadesi yerine konur; kaynaklar ham kolonlardir; aciklamaya girdinin tanimi eklenir.
            for p_ in girdi:
                k_["kod_satiri"] = str(k_["kod_satiri"] or "").replace('_s(df, "%s")' % p_, "(%s)" % ara[p_]["ifade"])
            k_["birim_kaynaklar"] = list(kaynaklar)
            k_["kaynaklar"] = list(dict.fromkeys(
                [h for x in kaynaklar for h in ((ara[x].get("kaynaklar") or []) if x in ara else [x])]))
            k_["aciklama"] = "%s Burada %s" % (str(aciklama or "").strip(), " ".join(
                "%s: %s" % (p_, str(ara[p_].get("aciklama") or "").strip()) for p_ in girdi))
            k_["nesil"] = int(b.get("katman") or 2)
            hk = k_["ogrenilen"].get("hedef_kodlama") if isinstance(k_["ogrenilen"], dict) else None
            if isinstance(hk, dict):
                # Hedefe bakan ust nesil kolonu: tablo yeniden kurulurken egitim satirlarinin kat disi
                # degeri hesaplanabilsin diye girdilerin tanimi da saklanir (bkz. kat_disi_hedef_kodu).
                hk["ara"] = {p_: {"ifade": ara[p_]["ifade"]} for p_ in girdi}
        kayit.append(k_)

    for bid, k in (karar or {}).items():
        b = harita.get(bid)
        if not b:
            continue
        param = k.get("param") or {}
        haric = k.get("haric") or {}
        for kod in k.get("sec") or []:
            if kod not in (b.get("mumkun") or []) or kod not in KATALOG_HARITA:
                continue
            atla.clear()
            atla.update(haric.get(kod) or [])
            try:
                _birim_uygula(df, b, kod, param.get(kod) or {}, tr, y, koy)
            except Exception as e:      # tek donusum hatasi uretimi durdurmasin
                hatalar.append("%s, %s: %s" % (b["ad"], KATALOG_HARITA[kod]["ad"], str(e)[:120]))
    return yeni, kayit, hatalar


def _f(v):
    return repr(float(v))


def _birim_uygula(df, b, kod, param, tr, y, koy):
    kol = b["kolonlar"]
    ad_ = KATALOG_HARITA[kod]["ad"]
    if KATALOG_HARITA[kod]["grup"] == "coklu":
        _coklu_uygula(df, b, kod, tr, y, koy)
        return
    if b["tur"] == "satir":
        alt = df[kol]
        sayi = alt.isna().sum(axis=1).astype(float)
        liste = repr(list(kol))
        koy("SATIR_EKSIK_SAYISI", sayi, kod, b, kol,
            _kodla("SATIR_EKSIK_SAYISI", "df[%s].isna().sum(axis=1).astype(float)" % liste),
            "Satırda boş olan kolon sayısı (%s kolon üzerinden)." % len(kol))
        koy("SATIR_EKSIK_ORANI", sayi / float(len(kol)), kod, b, kol,
            _kodla("SATIR_EKSIK_ORANI", "df[%s].isna().sum(axis=1) / %s" % (liste, float(len(kol)))),
            "Satırda boş olan kolonların oranı (%s kolon üzerinden)." % len(kol))
        return
    if b["tur"] == "grup":
        for grp in b.get("gruplar") or []:
            x = pd.concat([_sayi(df[k]).clip(lower=0) for k in grp], axis=1)
            top = x.sum(axis=1, min_count=1).replace(0, np.nan)
            pay = x.div(top, axis=0)
            kok = guvenli_ad("%s__GRUP%s" % (b["ad"], len(grp)))[:60] if len(grp) else b["ad"]
            kok = b.get("kok_adlar", {}).get(grp[0], kok)
            terim = "pd.concat([%s], axis=1)" % ", ".join('_s(df, "%s").clip(lower=0)' % k for k in grp)
            koy(kok + "__HHI", (pay ** 2).sum(axis=1, min_count=1), kod, b, grp,
                _kodla(kok + "__HHI", "(lambda _t: (_t.div(_t.sum(axis=1, min_count=1).replace(0, np.nan), "
                       "axis=0) ** 2).sum(axis=1, min_count=1))(%s)" % terim),
                "%s kolonlarının toplam içindeki paylarının karelerinin toplamı (HHI): 1'e yakınsa tek "
                "kırılımda yoğunlaşma." % ", ".join(grp))
            koy(kok + "__MAXPAY", pay.max(axis=1), kod, b, grp,
                _kodla(kok + "__MAXPAY", "(lambda _t: _t.div(_t.sum(axis=1, min_count=1).replace(0, np.nan), "
                       "axis=0).max(axis=1))(%s)" % terim),
                "%s kolonlarından en büyüğünün toplam içindeki payı." % ", ".join(grp))
        return
    if b["tur"] == "cift" and kod == "kesisim":
        # Iki ya da daha cok kategorik kolonun birlesik degeri (demet: [a, c] ya da [a, c, e])
        for demet in (b.get("ciftler") or [kol[:2]]):
            demet = [str(x) for x in demet]
            k2 = _kategori(df[demet[0]])
            for c_ in demet[1:]:
                k2 = k2 + "|" + _kategori(df[c_])
            ad = guvenli_ad("__X__".join(demet))
            ifk = "(" + ' + "|" + '.join('df["%s"].astype(object).where(df["%s"].notna(), "__BOS__").astype(str)'
                                         % (c_, c_) for c_ in demet) + ")"
            adlar_ = " ve ".join(demet)
            if y is not None:
                seri, hm, vars_ = _hedef_kodla(k2, y, tr, "woe")
                koy(ad + "__WOE", seri, kod, b, demet,
                    _kodla(ad + "__WOE", "%s.map(%r).fillna(%r)" % (ifk, hm, vars_)),
                    "%s birleşik değerinin WoE'si (eğitimden, eğitimde kat dışı)." % adlar_,
                    {"harita": hm, "hedef_kodlama": {"tur": "woe", "kaynaklar": demet}})
            else:
                h = k2[tr].value_counts(normalize=True)
                hm = {str(a_): round(float(v), 6) for a_, v in h.items()}
                koy(ad + "__FRK", k2.map(hm).fillna(0.0), kod, b, demet,
                    _kodla(ad + "__FRK", "%s.map(%r).fillna(0.0)" % (ifk, hm)),
                    "%s birleşik değerinin eğitim satırlarındaki payı." % adlar_, {"harita": hm})
        return
    if b["tur"] == "cift" and b.get("cift") == "kxs":
        # KATEGORIK x SAYISAL: sayisal kolonun, musterinin kategorisindeki ozeti (egitim satirlarindan)
        kat = b["kat"]
        c = _kategori(df[kat])
        ifs = 'df["%s"].astype(object).where(df["%s"].notna(), "__BOS__").astype(str)' % (kat, kat)
        if kod == "grup_hucre":
            if y is None:
                return
            for _kat, a in (b.get("ciftler") or []):
                x = _sayi(df[a])
                sa = _dilim_sinirlari(x[tr].dropna(), HUCRE_DILIM)
                seri, hm, vars_ = _hedef_kodla(_dilim_kategori(x, sa) + "|" + c, y, tr, "woe")
                ad = "%s__HCR_%s" % (a, guvenli_ad(kat))
                koy(ad, seri, kod, b, [a, kat],
                    _kodla(ad, '(%s + "|" + %s).map(%r).fillna(%r)' % (_dilim_ifadesi('_s(df, "%s")' % a, sa), ifs, hm, vars_)),
                    "%s kolonunun dilimi (%s dilim; boş ayrı) ile %s değerinin kesiştiği hücrenin WoE'si (eğitimden; "
                    "eğitimde kat dışı, %s kat)." % (a, HUCRE_DILIM, kat, KAT_SAYISI),
                    {"harita": hm, "varsayilan": vars_, "sinirlar": {a: sa},
                     "hedef_kodlama": {"tur": "woe", "kaynaklar": [a, kat], "sinirlar": {a: sa}}})
            return
        ek, soz = {"grup_ort": ("ORT", "ortalaması"), "grup_sapma": ("STD", "standart sapması"),
                   "grup_maks": ("MAX", "en büyük değeri")}[kod]
        for _kat, a in (b.get("ciftler") or []):
            x = _sayi(df[a])
            g = pd.DataFrame({"x": x[tr], "c": c[tr]}).dropna().groupby("c")["x"]
            deger = g.mean() if kod == "grup_ort" else g.std(ddof=0) if kod == "grup_sapma" else g.max()
            deger = deger[g.size() >= GRUP_SATIR_EN_AZ]
            hm = {str(i_): _yuvarla10(v) for i_, v in deger.items() if np.isfinite(v)}
            if len(set(hm.values())) < 2:
                continue                      # tek kategori ya da hepsi ayni deger: bilgi tasimaz
            ad = "%s__%s_%s" % (a, ek, guvenli_ad(kat))
            koy(ad, c.map(hm).astype(float), kod, b, [a, kat], _kodla(ad, "%s.map(%r).astype(float)" % (ifs, hm)),
                "%s kolonunun, müşterinin %s değerindeki eğitim satırlarında %s (en az %s satırlı değerlerde; "
                "öteki değerlerde boş)." % (a, kat, soz, GRUP_SATIR_EN_AZ), {"harita": hm})
        return
    if b["tur"] == "cift":
        for a, c in (b.get("ciftler") or [kol[:2]]):
            xa, xc = _sayi(df[a]), _sayi(df[c])
            if kod == "hucre":
                if y is None:
                    continue
                sa, sc = _dilim_sinirlari(xa[tr].dropna(), HUCRE_DILIM), _dilim_sinirlari(xc[tr].dropna(), HUCRE_DILIM)
                seri, hm, vars_ = _hedef_kodla(_dilim_kategori(xa, sa) + "|" + _dilim_kategori(xc, sc), y, tr, "woe")
                ad = "%s__HCR__%s" % (a, c)
                koy(ad, seri, kod, b, [a, c],
                    _kodla(ad, '(%s + "|" + %s).map(%r).fillna(%r)' % (
                        _dilim_ifadesi('_s(df, "%s")' % a, sa), _dilim_ifadesi('_s(df, "%s")' % c, sc), hm, vars_)),
                    "%s ve %s kolonlarının dilimlerinin (%s'er dilim; boş ayrı) kesiştiği hücrenin WoE'si "
                    "(eğitimden; eğitimde kat dışı, %s kat)." % (a, c, HUCRE_DILIM, KAT_SAYISI),
                    {"harita": hm, "varsayilan": vars_, "sinirlar": {a: sa, c: sc},
                     "hedef_kodlama": {"tur": "woe", "kaynaklar": [a, c], "sinirlar": {a: sa, c: sc}}})
                continue
            if kod == "carpim":
                koy("%s__X__%s" % (a, c), xa * xc, kod, b, [a, c],
                    _kodla("%s__X__%s" % (a, c), '_s(df, "%s") * _s(df, "%s")' % (a, c)),
                    "%s çarpı %s." % (a, c))
                continue
            if kod == "cift_toplam":
                koy("%s__PLUS__%s" % (a, c), xa + xc, kod, b, [a, c],
                    _kodla("%s__PLUS__%s" % (a, c), '_s(df, "%s") + _s(df, "%s")' % (a, c)),
                    "%s artı %s." % (a, c))
                continue
            if kod == "net":
                koy("%s__MINUS__%s" % (a, c), xa - xc, kod, b, [a, c],
                    _kodla("%s__MINUS__%s" % (a, c), '_s(df, "%s") - _s(df, "%s")' % (a, c)),
                    "%s eksi %s (%s)." % (a, c, "net akış" if b.get("cift") == "yon" else "fark"))
            else:
                aciklama = {"cift_oran": "%s bölü %s.", "ort": "%s bölü %s: adet başına ortalama tutar.",
                            "pay": "%s bölü %s: alt kırılımın toplam içindeki payı."}[kod] % (a, c)
                koy("%s__DIV__%s" % (a, c), _bol(xa, xc), kod, b, [a, c],
                    _kodla("%s__DIV__%s" % (a, c), '_bol(_s(df, "%s"), _s(df, "%s"))' % (a, c)),
                    aciklama + " Payda sıfırsa boş.")
        return
    if b["tur"] == "aile" and KATALOG_HARITA[kod]["grup"] == "aile":
        g = b["gunler"]
        x = [_sayi(df[k]) for k in kol]
        if kod in ("oran", "fark", "norm", "buyume"):
            for i in range(len(kol) - 1):
                a, c, ga, gc = kol[i], kol[i + 1], g[i], g[i + 1]
                if kod == "oran":
                    koy("%s__DIV__%s" % (a, c), _bol(x[i], x[i + 1]), kod, b, [a, c],
                        _kodla("%s__DIV__%s" % (a, c), '_bol(_s(df, "%s"), _s(df, "%s"))' % (a, c)),
                        "%s bölü %s (kısa / uzun pencere). Payda sıfırsa boş." % (a, c))
                elif kod == "fark":
                    koy("%s__MINUS__%s" % (a, c), x[i] - x[i + 1], kod, b, [a, c],
                        _kodla("%s__MINUS__%s" % (a, c), '_s(df, "%s") - _s(df, "%s")' % (a, c)),
                        "%s eksi %s (kısa ve uzun pencere farkı)." % (a, c))
                elif kod == "norm":
                    koy("%s__NDIV__%s" % (a, c), _bol(x[i] / ga, x[i + 1] / gc), kod, b, [a, c],
                        _kodla("%s__NDIV__%s" % (a, c), '_bol(_s(df, "%s") / %s, _s(df, "%s") / %s)'
                               % (a, float(ga), c, float(gc))),
                        "%s kolonunun günlük ortalamasının (%s gün) %s kolonunun günlük ortalamasına (%s gün) "
                        "oranı." % (a, ga, c, gc))
                elif kod == "buyume" and gc > ga:
                    onceki = (x[i + 1] - x[i]) * (ga / float(gc - ga))
                    koy("%s__GRW__%s" % (a, c), (x[i] - onceki) / onceki.abs().replace(0, np.nan),
                        kod, b, [a, c],
                        _kodla("%s__GRW__%s" % (a, c),
                               '(_s(df, "%s") - (_s(df, "%s") - _s(df, "%s")) * %s) / '
                               '((_s(df, "%s") - _s(df, "%s")) * %s).abs().replace(0, np.nan)'
                               % (a, c, a, _f(ga / float(gc - ga)), c, a, _f(ga / float(gc - ga)))),
                        "%s kolonunun, %s içinde kalan önceki dönemin aynı uzunluğa (%s gün) düşen "
                        "değerine göre büyümesi. Önceki dönem sıfırsa boş." % (a, c, ga))
            return
        if kod in ("toplam_tum", "carpim_tum"):
            for i in range(len(kol)):
                for j in range(i + 1, len(kol)):
                    a, c = kol[i], kol[j]
                    if kod == "toplam_tum":
                        koy("%s__PLUS__%s" % (a, c), x[i] + x[j], kod, b, [a, c],
                            _kodla("%s__PLUS__%s" % (a, c), '_s(df, "%s") + _s(df, "%s")' % (a, c)),
                            "%s artı %s." % (a, c))
                    else:
                        koy("%s__X__%s" % (a, c), x[i] * x[j], kod, b, [a, c],
                            _kodla("%s__X__%s" % (a, c), '_s(df, "%s") * _s(df, "%s")' % (a, c)),
                            "%s çarpı %s." % (a, c))
            return
        if kod in ("oran_tum", "fark_tum"):
            for i in range(len(kol)):
                for j in range(i + 1, len(kol)):
                    a, c = kol[i], kol[j]
                    if kod == "oran_tum":
                        koy("%s__DIV__%s" % (a, c), _bol(x[i], x[j]), kod, b, [a, c],
                            _kodla("%s__DIV__%s" % (a, c), '_bol(_s(df, "%s"), _s(df, "%s"))' % (a, c)),
                            "%s bölü %s (kısa / uzun pencere). Payda sıfırsa boş." % (a, c))
                    else:
                        koy("%s__MINUS__%s" % (a, c), x[i] - x[j], kod, b, [a, c],
                            _kodla("%s__MINUS__%s" % (a, c), '_s(df, "%s") - _s(df, "%s")' % (a, c)),
                            "%s eksi %s (kısa ve uzun pencere farkı)." % (a, c))
            return
        if kod in ("donem", "donem_pay", "donem_oran"):
            # Donemler: 1. donem en kisa pencere; k. donem = x_k eksi x_(k-1),
            # gunleri (g_(k-1), g_k]. Ad: AILE__DNM_<bas>_<son> (gun).
            sinir = [0] + list(g)
            parca, pkod, etiket = [], [], []
            for i, k_ in enumerate(kol):
                if i == 0:
                    parca.append(x[0]); pkod.append('_s(df, "%s")' % k_)
                else:
                    parca.append(x[i] - x[i - 1])
                    pkod.append('(_s(df, "%s") - _s(df, "%s"))' % (k_, kol[i - 1]))
                etiket.append((sinir[i] + 1, sinir[i + 1]))
            ad0 = b["ad"]
            if kod == "donem":
                for i in range(1, len(kol)):
                    a_, z_ = etiket[i]
                    ad = "%s__DNM_%s_%s" % (ad0, a_, z_)
                    koy(ad, parca[i], kod, b, [kol[i], kol[i - 1]], _kodla(ad, pkod[i]),
                        "%s. ile %s. gün arasındaki değer (%s eksi %s)." % (a_, z_, kol[i], kol[i - 1]))
            elif kod == "donem_pay":
                for i in range(len(kol)):
                    a_, z_ = etiket[i]
                    ad = "%s__DPAY_%s_%s" % (ad0, a_, z_)
                    koy(ad, _bol(parca[i], x[-1]), kod, b, sorted({kol[i], kol[-1]} | ({kol[i - 1]} if i else set())),
                        _kodla(ad, '_bol(%s, _s(df, "%s"))' % (pkod[i], kol[-1])),
                        "%s. ile %s. gün arasındaki değerin %s içindeki payı. Payda sıfırsa boş."
                        % (a_, z_, kol[-1]))
            else:
                for i in range(len(kol) - 1):
                    (a1, z1), (a2, z2) = etiket[i], etiket[i + 1]
                    u1, u2 = float(z1 - a1 + 1), float(z2 - a2 + 1)
                    ad = "%s__DORAN_%s_%s__%s_%s" % (ad0, a1, z1, a2, z2)
                    koy(ad, _bol(parca[i] / u1, parca[i + 1] / u2), kod, b, kol[:i + 2],
                        _kodla(ad, '_bol(%s / %s, %s / %s)' % (pkod[i], u1, pkod[i + 1], u2)),
                        "%s. ile %s. gün arasının günlük ortalaması bölü %s. ile %s. gün arasının günlük "
                        "ortalaması (yeni dönem bölü önceki dönem). Payda sıfırsa boş." % (a1, z1, a2, z2))
            return
        if kod in ("ardisik", "en_yogun"):
            # Pencereler arasindaki donemler (kisa pencere en yeni): donem k =
            # x_k - x_(k-1), gun g_k - g_(k-1); x_0 = 0.
            parca, parca_kod = [], []
            onceki, onceki_kod, og = None, None, 0
            for xx, k_, gg in zip(x, kol, g):
                parca.append((xx - onceki) if onceki is not None else xx)
                parca_kod.append(('(_s(df, "%s") - _s(df, "%s"))' % (k_, onceki_kod))
                                 if onceki_kod else '_s(df, "%s")' % k_)
                onceki, onceki_kod = xx, k_
            uzun = [gg - og_ for gg, og_ in zip(g, [0] + list(g[:-1]))]
            if kod == "ardisik":
                hiz = [p_ / float(u) for p_, u in zip(parca, uzun)]
                say = sum(((hiz[i] > hiz[i + 1]).astype(float)) for i in range(len(hiz) - 1))
                bos = pd.concat(hiz, axis=1).isna().any(axis=1)
                terim = " + ".join("((%s / %s) > (%s / %s)).astype(float)" % (
                    parca_kod[i], float(uzun[i]), parca_kod[i + 1], float(uzun[i + 1]))
                    for i in range(len(hiz) - 1))
                koy(b["ad"] + "__ARDISIK", say.where(~bos), kod, b, kol,
                    _kodla(b["ad"] + "__ARDISIK", "(%s).where(~pd.concat([%s], axis=1).isna().any(axis=1))"
                           % (terim, ", ".join('_s(df, "%s")' % k_ for k_ in kol))),
                    "Pencereler (%s gün) arasındaki dönemlerde günlük ortalamanın eskiden yeniye kaç "
                    "kez arttığı." % ", ".join(str(x_) for x_ in g))
            else:
                top = x[-1].replace(0, np.nan)
                en = pd.concat(parca, axis=1).max(axis=1)
                koy(b["ad"] + "__ENYOGUN", en / top, kod, b, kol,
                    _kodla(b["ad"] + "__ENYOGUN", "pd.concat([%s], axis=1).max(axis=1) / _s(df, \"%s\").replace(0, np.nan)"
                           % (", ".join(parca_kod), kol[-1])),
                    "Pencereler (%s gün) arasındaki dönemlerden en yoğun olanın %s içindeki payı."
                    % (", ".join(str(x_) for x_ in g), kol[-1]))
            return
        gun = np.array(g, dtype=float)
        oranlar = pd.concat([xx / gg for xx, gg in zip(x, g)], axis=1).to_numpy(dtype=float)
        if kod == "egim":
            xg = np.log(gun)
            xm = xg - xg.mean()
            egim = np.nansum(oranlar * xm, axis=1) / float((xm ** 2).sum())
            egim = np.where(np.isnan(oranlar).any(axis=1), np.nan, egim)
            terim = " + ".join('_s(df, "%s") / %s * %s' % (k, float(gg), _f(w))
                               for k, gg, w in zip(kol, g, xm / float((xm ** 2).sum())))
            koy(b["ad"] + "__EGIM", egim, kod, b, kol, _kodla(b["ad"] + "__EGIM", terim),
                "Günlük ortalamanın pencere uzunluğuna (%s gün, log ölçek) göre eğimi; negatifse "
                "son dönem daha yoğun." % ", ".join(str(x_) for x_ in g))
        elif kod == "dk":
            ort = np.nanmean(oranlar, axis=1)
            std = np.nanstd(oranlar, axis=1)
            with np.errstate(invalid="ignore", divide="ignore"):
                dk = np.where(ort != 0, std / np.abs(ort), np.nan)
            dk = np.where(np.isnan(oranlar).any(axis=1), np.nan, dk)
            sutun = "pd.concat([%s], axis=1)" % ", ".join(
                '_s(df, "%s") / %s' % (k, float(gg)) for k, gg in zip(kol, g))
            koy(b["ad"] + "__DK", dk, kod, b, kol,
                _kodla(b["ad"] + "__DK", "(lambda _t: (_t.std(axis=1, ddof=0) / _t.mean(axis=1).abs()"
                       ".replace(0, np.nan)).where(~_t.isna().any(axis=1)))(%s)" % sutun),
                "Pencerelerin (%s gün) günlük ortalamalarının değişkenlik katsayısı (std / "
                "ortalama)." % ", ".join(str(x_) for x_ in g))
        return
    # Tekli ya da kategorik: her kolona
    for k in kol:
        _tekli_uygula(df, b, k, kod, param, tr, y, koy)


YEO_IZGARA = [round(v, 2) for v in np.arange(-2.0, 2.0001, 0.25)]


def yeo_johnson(x, lam):
    """Yeo-Johnson donusumu (seri; bos bos kalir). x >= 0: ((x + 1)^lam - 1) /
    lam (lam 0 ise ln(1 + x)); x < 0: -((1 - x)^(2 - lam) - 1) / (2 - lam)
    (lam 2 ise -ln(1 - x))."""
    v = pd.to_numeric(x, errors="coerce").astype("float64")
    poz, neg = v.clip(lower=0), (-v).clip(lower=0)
    a = np.log1p(poz) if lam == 0 else ((poz + 1.0) ** lam - 1.0) / lam
    c = -np.log1p(neg) if lam == 2 else -((neg + 1.0) ** (2.0 - lam) - 1.0) / (2.0 - lam)
    return pd.Series(np.where(v >= 0, a, c), index=v.index).where(v.notna())


def yeo_lambda(xt):
    """Gucun (lam) egitim satirlarindan secimi: YEO_IZGARA'daki degerlerden
    donusmus dagilimin normal olabilirligini en cok artiran. Kolon bos ya
    da sabitse 1 (donusum degeri degistirmez)."""
    v = pd.to_numeric(xt, errors="coerce").dropna().astype("float64")
    if len(v) < 3 or v.min() == v.max():
        return 1.0
    sabit = float((np.sign(v) * np.log1p(v.abs())).sum())
    en, en_l = None, 1.0
    for lam in YEO_IZGARA:
        t = yeo_johnson(v, lam).to_numpy(dtype=float)
        var = float(np.var(t))
        if not np.isfinite(var) or var <= 0:
            continue
        ll = -0.5 * len(v) * math.log(var) + (lam - 1.0) * sabit
        if en is None or ll > en:
            en, en_l = ll, lam
    return float(en_l)


def yeo_ifadesi(s_, lam):
    """Uretim kodundaki ifade (yalniz numpy ve pandas; guc sabit yazilir)."""
    poz, neg = "%s.clip(lower=0)" % s_, "(-%s).clip(lower=0)" % s_
    a = "np.log1p(%s)" % poz if lam == 0 else "((%s + 1.0) ** %r - 1.0) / %r" % (poz, lam, lam)
    c = "-np.log1p(%s)" % neg if lam == 2 else "-((%s + 1.0) ** %r - 1.0) / %r" % (neg, 2.0 - lam, 2.0 - lam)
    return "pd.Series(np.where(%s >= 0, %s, %s), index=df.index).where(%s.notna())" % (s_, a, c, s_)


def _tekli_uygula(df, b, k, kod, param, tr, y, koy):
    if kod == "tarih_parca":
        t = pd.to_datetime(df[k], errors="coerce")
        tk = 'pd.to_datetime(df["%s"], errors="coerce")' % k
        for ek, deger, ifade, soz in (
                ("AY", t.dt.month, tk + ".dt.month.astype(float)", "ayı (1 ile 12)"),
                ("HAFTA_GUNU", t.dt.dayofweek, tk + ".dt.dayofweek.astype(float)", "haftanın günü (pazartesi 0, pazar 6)"),
                ("AY_GUNU", t.dt.day, tk + ".dt.day.astype(float)", "ayın günü (1 ile 31)"),
                ("CEYREK", t.dt.quarter, tk + ".dt.quarter.astype(float)", "çeyreği (1 ile 4)"),
                ("AY_SONU", t.dt.is_month_end.astype(float).where(t.notna()),
                 "%s.dt.is_month_end.astype(float).where(%s.notna())" % (tk, tk), "ayın son günü olup olmadığı (1 / 0)"),
                # TAKVIM: hafta sonu, ay basi (ilk 5 gun), SABIT tarihli resmi tatiller ve DINI BAYRAMLAR
                # (asagida; gunleri DINI_BAYRAM_BAS tablosundan).
                ("HAFTA_SONU", t.dt.dayofweek.ge(5).astype(float).where(t.notna()),
                 "%s.dt.dayofweek.ge(5).astype(float).where(%s.notna())" % (tk, tk), "cumartesi ya da pazar olup olmadığı (1 / 0)"),
                ("AY_BASI", t.dt.day.le(5).astype(float).where(t.notna()),
                 "%s.dt.day.le(5).astype(float).where(%s.notna())" % (tk, tk), "ayın ilk 5 günü içinde olup olmadığı (1 / 0)"),
                ("RESMI_TATIL", t.dt.strftime("%m-%d").isin(SABIT_TATILLER).astype(float).where(t.notna()),
                 '%s.dt.strftime("%%m-%%d").isin(%r).astype(float).where(%s.notna())' % (tk, list(SABIT_TATILLER), tk),
                 "sabit tarihli bir resmi tatil olup olmadığı (1 / 0; dini bayramlar ayrı kolondadır)")):
            koy("%s__%s" % (k, ek), pd.Series(deger, index=df.index).astype(float), kod, b, [k],
                _kodla("%s__%s" % (k, ek), ifade), "%s tarihinin %s. Tarih boşsa boş." % (k, soz))
        # DINI BAYRAMLAR: deger, yazilan formulun KENDISIYLE hesaplanir (formul ile deger ayrisamaz).
        for ek, once, soz in (("DINI_BAYRAM", False, "Ramazan ya da Kurban Bayramı günlerinden biri olup olmadığı (1 / 0)"),
                              ("BAYRAM_ONCESI", True, "bir dini bayramdan önceki %d gün içinde olup olmadığı (1 / 0)"
                               % BAYRAM_ONCESI_GUN)):
            ifade = _bayram_ifadesi(tk, once)
            try:
                deger = pd.Series(eval(ifade, _ifade_ortami(df)), index=df.index).astype(float)     # pylint: disable=eval-used
            except Exception as e:      # pylint: disable=broad-except
                print("02.2 dini bayram kolonu hesaplanamadı (%s): %s" % (k, str(e)[:160]), flush=True)
                continue
            koy("%s__%s" % (k, ek), deger, kod, b, [k], _kodla("%s__%s" % (k, ek), ifade),
                "%s tarihinin %s. Tarih boşsa ya da yılı %d ile %d dışındaysa boş (bayram günleri bu yıllar için biliniyor)."
                % (k, soz, DINI_BAYRAM_YIL[0], DINI_BAYRAM_YIL[1]))
        return
    if kod == "metin_bicim":
        st, dolu = df[k].astype(str), df[k].notna()
        tk, dk = 'df["%s"].astype(str)' % k, 'df["%s"].notna()' % k
        koy(k + "__UZUNLUK", st.str.len().where(dolu), kod, b, [k],
            _kodla(k + "__UZUNLUK", "%s.str.len().where(%s).astype(float)" % (tk, dk)),
            "%s metninin karakter sayısı. Metin boşsa boş." % k)
        koy(k + "__SOZCUK", st.str.split().str.len().where(dolu), kod, b, [k],
            _kodla(k + "__SOZCUK", "%s.str.split().str.len().where(%s).astype(float)" % (tk, dk)),
            "%s metnindeki sözcük sayısı (boşlukla ayrılan parçalar). Metin boşsa boş." % k)
        koy(k + "__RAKAM_PAY", (st.str.count("[0-9]") / st.str.len().replace(0, np.nan)).where(dolu), kod, b, [k],
            _kodla(k + "__RAKAM_PAY", '(%s.str.count("[0-9]") / %s.str.len().replace(0, np.nan)).where(%s)' % (tk, tk, dk)),
            "%s metnindeki rakamların karakter sayısına oranı. Metin boşsa boş." % k)
        return
    if KATALOG_HARITA[kod]["grup"] == "kategorik":
        c = _kategori(df[k])
        ifk = 'df["%s"].astype(object).where(df["%s"].notna(), "__BOS__").astype(str)' % (k, k)
        if kod == "frekans":
            h = c[tr].value_counts(normalize=True)
            hm = {str(a): round(float(v), 6) for a, v in h.items()}
            koy(k + "__FRK", c.map(hm).fillna(0.0), kod, b, [k],
                _kodla(k + "__FRK", "%s.map(%r).fillna(0.0)" % (ifk, hm)),
                "%s değerinin eğitim satırlarındaki payı (görülmemiş değer 0)." % k, {"harita": hm})
        elif kod == "onehot":
            for v in c[tr].value_counts().index[:ONEHOT_EN_COK]:
                ad = "%s__OH_%s" % (k, guvenli_ad(v))
                koy(ad, (c == v).astype(float), kod, b, [k],
                    _kodla(ad, "(%s == %r).astype(float)" % (ifk, str(v))),
                    "%s değeri «%s» ise 1, değilse 0." % (k, "boş" if v == "__BOS__" else v))
        elif kod in ("woe", "hedef_ort") and y is not None:
            seri, hm, vars_ = _hedef_kodla(c, y, tr, kod)
            ek = "__WOE" if kod == "woe" else "__TE"
            koy(k + ek, seri, kod, b, [k],
                _kodla(k + ek, "%s.map(%r).fillna(%r)" % (ifk, hm, vars_)),
                ("%s değerinin WoE'si: ln(olay olmayan payı / olay payı), eğitim satırlarından; "
                 "eğitimde kat dışı (%s kat)." if kod == "woe" else
                 "%s değerinin yumuşatılmış hedef oranı, eğitim satırlarından; eğitimde kat dışı "
                 "(%s kat).") % (k, KAT_SAYISI), {"harita": hm, "varsayilan": vars_,
                                                   "hedef_kodlama": {"tur": kod, "kaynaklar": [k]}})
        return
    x = _sayi(df[k])
    xt = x[tr].dropna()
    s_ = '_s(df, "%s")' % k
    if kod == "dilim_woe":
        if y is None:
            return
        sin = _dilim_sinirlari(xt, DILIM_SAYI)
        seri, hm, vars_ = _hedef_kodla(_dilim_kategori(x, sin), y, tr, "woe")
        koy(k + "__DWOE", seri, kod, b, [k],
            _kodla(k + "__DWOE", "%s.map(%r).fillna(%r)" % (_dilim_ifadesi(s_, sin), hm, vars_)),
            "%s kolonunun diliminin (eğitimde %s eşit dilim; boş ayrı) WoE'si: ln(olay olmayan payı / olay "
            "payı), eğitim satırlarından; eğitimde kat dışı (%s kat)." % (k, DILIM_SAYI, KAT_SAYISI),
            {"harita": hm, "varsayilan": vars_, "sinirlar": sin,
             "hedef_kodlama": {"tur": "woe", "kaynaklar": [k], "sinirlar": {k: sin}}})
        return
    if kod == "kare":
        koy(k + "__KARE", x ** 2, kod, b, [k], _kodla(k + "__KARE", "%s ** 2" % s_),
            "%s kolonunun karesi." % k)
    elif kod == "kup":
        koy(k + "__KUP", x ** 3, kod, b, [k], _kodla(k + "__KUP", "%s ** 3" % s_),
            "%s kolonunun küpü." % k)
    elif kod == "log":
        koy(k + "__LOG", np.log1p(x.clip(lower=0)), kod, b, [k],
            _kodla(k + "__LOG", "np.log1p(%s.clip(lower=0))" % s_),
            "%s kolonunun logaritması: ln(1 + değer). Negatif değer 0 sayılır." % k)
    elif kod == "islog":
        koy(k + "__SLOG", np.sign(x) * np.log1p(x.abs()), kod, b, [k],
            _kodla(k + "__SLOG", "np.sign(%s) * np.log1p(%s.abs())" % (s_, s_)),
            "%s kolonunun işaretli logaritması: işaret çarpı ln(1 + mutlak değer)." % k)
    elif kod == "karekok":
        koy(k + "__KOK", np.sqrt(x.clip(lower=0)), kod, b, [k],
            _kodla(k + "__KOK", "np.sqrt(%s.clip(lower=0))" % s_),
            "%s kolonunun karekökü. Negatif değer 0 sayılır." % k)
    elif kod == "ters":
        koy(k + "__TERS", 1.0 / x.replace(0, np.nan), kod, b, [k],
            _kodla(k + "__TERS", "1.0 / %s.replace(0, np.nan)" % s_),
            "1 bölü %s. Değer sıfırsa boş." % k)
    elif kod == "yeo":
        lam = yeo_lambda(xt)
        koy(k + "__YEO", yeo_johnson(x, lam), kod, b, [k], _kodla(k + "__YEO", yeo_ifadesi(s_, lam)),
            "%s kolonunun Yeo-Johnson dönüşümü (güç %s, eğitim satırlarından öğrenildi)."
            % (k, _sayi_yaz(lam)), {"lambda": lam})
    elif kod == "winsor":
        if len(xt):
            lo, hi = (round(float(v), 6) for v in np.nanpercentile(xt.to_numpy(dtype=float), [1, 99]))
            koy(k + "__WNS", x.clip(lo, hi), kod, b, [k], _kodla(k + "__WNS", "%s.clip(%r, %r)" % (s_, lo, hi)),
                "%s kolonunda eğitimdeki %%1 (%s) ve %%99 (%s) sınırlarının dışı sınıra çekilir."
                % (k, _sayi_yaz(lo), _sayi_yaz(hi)), {"alt": lo, "ust": hi})
    elif kod == "rank":
        if len(xt):
            izg = sorted(set(round(float(v), 6) for v in np.nanpercentile(xt.to_numpy(dtype=float),
                                                                       np.linspace(1, 100, 100))))
            koy(k + "__RNK", pd.Series(np.searchsorted(np.array(izg), x.to_numpy(dtype=float), side="right")
                                       / float(len(izg)), index=df.index).where(x.notna()), kod, b, [k],
                _kodla(k + "__RNK", 'pd.Series(np.searchsorted(np.array(%r), %s.to_numpy(dtype=float), '
                       'side="right") / %r, index=df.index).where(%s.notna())' % (izg, s_, float(len(izg)), s_)),
                "%s değerinin eğitim dağılımındaki yüzdeliği (0 ile 1 arası)." % k, {"izgara": izg})
    elif kod == "isaret":
        koy(k + "__ISR", np.sign(x), kod, b, [k], _kodla(k + "__ISR", "np.sign(%s)" % s_),
            "%s negatifse eksi 1, sıfırsa 0, pozitifse 1." % k)
    elif kod == "sifir":
        koy(k + "__SIFIR", (x == 0).astype(float).where(x.notna()), kod, b, [k],
            _kodla(k + "__SIFIR", "(%s == 0).astype(float).where(%s.notna())" % (s_, s_)),
            "%s sıfırsa 1, değilse 0." % k)
    elif kod == "esik":
        try:
            t = float(str(param.get("esik")).replace(",", "."))
        except (TypeError, ValueError):
            raise ValueError("eşik değeri verilmedi")
        alt = str(param.get("yon") or ">=") in ("<=", "<", "alt")
        ad = "%s__%s_%s" % (k, "LE" if alt else "GE", guvenli_ad(("%g" % t).replace("-", "M")))
        seri = (x <= t) if alt else (x >= t)
        koy(ad, seri.astype(float).where(x.notna()), kod, b, [k],
            _kodla(ad, "(%s %s %s).astype(float).where(%s.notna())" % (s_, "<=" if alt else ">=",
                                                                       _f(t), s_)),
            "%s %s %s ise 1, değilse 0." % (k, "≤" if alt else "≥", ("%g" % t).replace(".", ",")),
            {"esik": t, "yon": "<=" if alt else ">="})
    elif kod == "dilim" and len(xt) > 1:
        sinir = sorted(set(round(float(v), 6) for v in
                           np.nanpercentile(xt.to_numpy(dtype=float), np.linspace(0, 100, DILIM_SAYI + 1))[1:-1]))
        koy(k + "__DLM", pd.Series(np.searchsorted(np.array(sinir), x.to_numpy(dtype=float),
                                                   side="right") + 1.0, index=df.index).where(x.notna()),
            kod, b, [k],
            _kodla(k + "__DLM", 'pd.Series(np.searchsorted(np.array(%r), %s.to_numpy(dtype=float), '
                   'side="right") + 1.0, index=df.index).where(%s.notna())' % (sinir, s_, s_)),
            "%s kolonunun eğitim satırlarına göre eşit frekanslı dilim numarası (1 ile %s arası)."
            % (k, len(sinir) + 1), {"sinirlar": sinir})
    elif kod == "kova":
        try:
            sinir = sorted(set(float(str(v).replace(",", ".")) for v in (param.get("sinirlar") or [])))
        except (TypeError, ValueError):
            raise ValueError("kova sınırları sayı değil")
        if not sinir:
            raise ValueError("kova sınırları verilmedi")
        koy(k + "__KOVA", pd.Series(np.searchsorted(np.array(sinir), x.to_numpy(dtype=float), side="right")
                                    + 1.0, index=df.index).where(x.notna()), kod, b, [k],
            _kodla(k + "__KOVA", 'pd.Series(np.searchsorted(np.array(%r), %s.to_numpy(dtype=float), '
                   'side="right") + 1.0, index=df.index).where(%s.notna())' % (sinir, s_, s_)),
            "%s kovası (sınırlar %s; ilk kova 1)." % (k, ", ".join(_sayi_yaz(v) for v in sinir)),
            {"sinirlar": sinir})
    elif kod == "grup_oran":
        seg = str(param.get("segment") or "")
        if seg not in df.columns:
            raise ValueError("segment kolonu verilmedi")
        c = _kategori(df[seg])
        med = pd.DataFrame({"x": x[tr], "c": c[tr]}).dropna().groupby("c")["x"].median()
        hm = {str(a): round(float(v), 6) for a, v in med.items() if v}
        ifs = 'df["%s"].astype(object).where(df["%s"].notna(), "__BOS__").astype(str)' % (seg, seg)
        koy("%s__GRO_%s" % (k, guvenli_ad(seg)), x / c.map(hm).astype(float), kod, b, [k, seg],
            _kodla("%s__GRO_%s" % (k, guvenli_ad(seg)), "%s / %s.map(%r).astype(float)" % (s_, ifs, hm)),
            "%s bölü kendi %s segmentinin medyanı (eğitimden)." % (k, seg), {"medyan": hm})
    elif kod == "segment":
        seg = str(param.get("segment") or "")
        if seg not in df.columns:
            raise ValueError("segment kolonu verilmedi")
        c = _kategori(df[seg])
        g = pd.DataFrame({"x": x[tr], "c": c[tr]}).dropna().groupby("c")["x"]
        ort, std = g.mean(), g.std(ddof=0).replace(0, np.nan)
        ho, hs = {str(a): round(float(v), 6) for a, v in ort.items()}, \
            {str(a): round(float(v), 6) for a, v in std.dropna().items()}
        z = (x - c.map(ho).astype(float)) / c.map(hs).astype(float)
        ifs = 'df["%s"].astype(object).where(df["%s"].notna(), "__BOS__").astype(str)' % (seg, seg)
        koy("%s__ZS_%s" % (k, guvenli_ad(seg)), z, kod, b, [k, seg],
            _kodla("%s__ZS_%s" % (k, guvenli_ad(seg)), "(%s - %s.map(%r).astype(float)) / %s.map(%r)"
                   ".astype(float)" % (s_, ifs, ho, ifs, hs)),
            "%s kolonunun kendi %s segmenti içindeki z-skoru (segment ortalaması ve std eğitimden)."
            % (k, seg), {"ortalama": ho, "std": hs})
        # Segment ici yuzdelik: segment basina 21 noktali izgara
        izg = {}
        for a, grp in pd.DataFrame({"x": x[tr], "c": c[tr]}).dropna().groupby("c")["x"]:
            if len(grp) > 1:
                izg[str(a)] = [round(float(v), 6) for v in np.nanpercentile(grp.to_numpy(dtype=float),
                                                                            np.linspace(0, 100, 21))]
        pct = pd.Series(np.nan, index=df.index)
        for a, ref in izg.items():
            m_ = (c == a) & x.notna()
            pct[m_] = np.searchsorted(np.array(ref), x[m_].to_numpy(dtype=float), side="right") / 21.0
        koy("%s__PCT_%s" % (k, guvenli_ad(seg)), pct, kod, b, [k, seg],
            _kodla("%s__PCT_%s" % (k, guvenli_ad(seg)),
                   "pd.Series([np.searchsorted(np.array(%r.get(_c, [np.nan])), _v, side=\"right\") / 21.0 "
                   "if _c in %r and _v == _v else np.nan for _c, _v in zip(%s, %s)], index=df.index)"
                   % (izg, list(izg), ifs, s_)),
            "%s kolonunun kendi %s segmenti içindeki yüzdeliği (segment dağılımı eğitimden)." % (k, seg),
            {"izgara": izg})
    elif kod in SATIR_DISI_KODLAR:
        # PANEL VERI: ayni musterinin ONCEKI DONEM satirlarina bakar (donem sirasina gore). Hedef kullanilmaz.
        pn = b.get("panel") or {}
        kid, kdn = pn.get("id"), pn.get("donem")
        if not kid or kid not in df.columns or kdn not in df.columns:
            raise ValueError("kimlik ve dönem kolonu yok")
        sirali = df[kdn].sort_values(kind="stable").index
        xs, ids = x.loc[sirali], df.loc[sirali, kid]
        sar = '(lambda _t: %%s)(_s(df, "%s").loc[df["%s"].sort_values(kind="stable").index])' % (k, kdn)
        gk = '_t.groupby(df.loc[_t.index, "%s"])' % kid
        if kod == "gecikme":
            onc = xs.groupby(ids).shift(1).reindex(df.index)
            ifo = sar % (gk + ".shift(1).reindex(df.index)")
            koy(k + "__ONCEKI", onc, kod, b, [k], _kodla(k + "__ONCEKI", ifo),
                "%s kolonunun, aynı müşterinin (%s) bir önceki dönemindeki (%s) değeri. Önceki dönem yoksa boş."
                % (k, kid, kdn))
            koy(k + "__DEGISIM", x - onc, kod, b, [k], _kodla(k + "__DEGISIM", "%s - %s" % (s_, ifo)),
                "%s eksi aynı müşterinin (%s) bir önceki dönemindeki (%s) değeri. Önceki dönem yoksa boş."
                % (k, kid, kdn))
        else:
            kay = ".rolling(3, min_periods=2).mean().reset_index(level=0, drop=True).reindex(df.index)"
            ort = xs.groupby(ids).rolling(3, min_periods=2).mean().reset_index(level=0, drop=True).reindex(df.index)
            ifo = sar % (gk + kay)
            koy(k + "__ORT3", ort, kod, b, [k], _kodla(k + "__ORT3", ifo),
                "%s kolonunun, aynı müşterinin (%s) son üç dönemindeki (%s; bu dönem dahil, en az iki dönem) "
                "ortalaması." % (k, kid, kdn))
            koy(k + "__ORT3_ORAN", _bol(x, ort), kod, b, [k], _kodla(k + "__ORT3_ORAN", "_bol(%s, %s)" % (s_, ifo)),
                "%s bölü aynı müşterinin (%s) son üç dönemindeki (%s) ortalaması. Payda sıfırsa boş." % (k, kid, kdn))


# ---------------------------------------------------------------------------
# DIL MODELI, KART VE SOHBET YARDIMCILARI
# ---------------------------------------------------------------------------
def katalog_metni(uzun=False):
    if uzun:
        return "\n".join("%s: %s (%s). %s Örnek: %s Ne zaman: %s%s" % (
            k, a, GRUP_ADI[g], ACIKLAMA_UZUN[k][0], ACIKLAMA_UZUN[k][1], ACIKLAMA_UZUN[k][2],
            " Ağaç modelinde gereksiz." if k in AGAC_GEREKSIZ else "") for k, a, g, c in KATALOG)
    return "\n".join("%s: %s (%s). %s" % (k, a, GRUP_ADI[g], c) for k, a, g, c in KATALOG)


def _sayi_yaz(v):
    if v is None:
        return "-"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if f != f:
        return "-"
    if f in (float("inf"), float("-inf")):      # kolonda sonsuz deger: tam sayiya cevrilemez
        return "sonsuz" if f > 0 else "eksi sonsuz"
    if abs(f) >= 100:
        return "{:,}".format(int(round(f))).replace(",", ".")
    return ("%.3g" % f).replace(".", ",")


def ozet_metni(b):
    oz = b.get("ozet") or {}
    if b["tur"] == "satir":
        if b.get("coklu"):
            return "%s sayısal kolon birlikte" % oz.get("kolon")
        return "%s kolon, %s kolonda boş hücre var" % (oz.get("kolon"), oz.get("bosu_olan"))
    if b.get("tip") == "kategorik":
        return "%s farklı değer, boş payı %%%s, örnek: %s" % (
            oz.get("tekil"), _sayi_yaz(100 * (oz.get("bos_pay") or 0)), ", ".join(oz.get("ornek") or [])[:80])
    if b.get("tip") in ("tarih", "metin"):
        return "%s kolon, %s farklı değer, boş payı %%%s" % (
            "tarih" if b["tip"] == "tarih" else "çok değerli metin", oz.get("tekil"), _sayi_yaz(100 * (oz.get("bos_pay") or 0)))
    parca = ["en küçük %s" % _sayi_yaz(oz.get("min")), "en büyük %s" % _sayi_yaz(oz.get("max")),
             "farklı değer %s" % oz.get("tekil"), "sıfır payı %%%s" % _sayi_yaz(100 * (oz.get("sifir_pay") or 0)),
             "çarpıklık %s" % _sayi_yaz(oz.get("carpiklik")), "boş payı %%%s" % _sayi_yaz(100 * (oz.get("bos_pay") or 0))]
    if oz.get("uc_kat"):
        parca.append("en büyük / %%99'luk %s kat" % _sayi_yaz(oz["uc_kat"]))
    if b.get("gunler"):
        parca.append("pencereler (gün): %s" % ", ".join(str(g) for g in b["gunler"]))
    return ", ".join(parca)


# ---------------------------------------------------------------------------
# KATKI OLCUMU: her donusumun urettigi kolonlarin hedefle iliskisi (IV) ve
# kaynak kolonlara benzerligi (Spearman), YALNIZ EGITIM satirlarinda,
# orneklemesiz. Dil modeli kararini ve gerekcesini bu sayilara dayandirir;
# kural onerisi de bunlarla secer.
# IV: 10 esit frekansli aralik (ayni degerler tek aralikta) + bos aralik;
# kategorikte her deger bir aralik. Siralamayi koruyan donusumde aralik
# ayni kalir, IV degismez (agacta gereksiz olmalarinin sayisal karsiligi).
# ---------------------------------------------------------------------------
KATKI_SURUM = 5
KATKI_DILIM = 10
KATKI_ARTIS = 0.02          # IV artisi bundan azsa belirgin katki yok
KATKI_ILISKI = 0.95         # kaynakla sira iliskisi bundan cok ise ayni bilgi
_PARAMLI = ("esik", "kova")  # parametresi kullanicidan / dil modelinden
# DOGRUSAL UYUM: IV sira tabanlidir; kaynagin sirasini koruyan ya da
# kabalastiran tek kolon donusumunde (pozitif kolonda kare, dilim, isaret,
# sifir bayragi) IV artmaz. Bunlarin dogrusal modele kattigi ayri olculur:
# kaynak kolonla BIRLIKTE lojistik modele girince C-value (AUC) ne kadar
# artiyor. U seklindeki iliskide kare terimi boyle gorunur. Olcum iki katli
# caprazdir (model bir yarida kurulur, obur yarida puanlanir) ve iki standart
# hatadan kucuk artis sifir sayilir: hedefle ilgisiz kolonda tesadufi uyum
# katki gibi gorunmez.
UYUM_KODLARI = ("kare", "dilim", "isaret", "sifir")
UYUM_EN_AZ = 50             # bundan az dolu satirda uyum olculmez
# MODELDE ARTIS (surum 4): bir donusumun degeri, uretilen kolon MODELE GIRINCE
# C-value'nun (AUC) ne kadar arttigi ile olculur; tek basina IV ile degil.
# Iki model turunde ayri:
#   DOGRUSAL: kolonun kendi kaynak kolonlariyla lojistik model, yeni kolonla
#     ve yeni kolonsuz. Her uretilen kolon icin ayri.
#   AGAC: birimin kaynak kolonlariyla HistGradientBoosting (platformun model
#     algoritmasi), donusumun urettigi kolonlarin HEPSI birlikte eklenince.
#     Kolonlar tek tek deger tasimasa da birlikte (ve kaynaklarla etkilesimle)
#     deger tasiyorsa burada gorunur. Kolon bazinda (yalniz donusum agacta
#     degerliyse): o kolon karistirilinca modelin C-value'su ne kadar dusuyor.
#     Hicbir kolon tek basina belirgin degilse kolonlar BIRLIKTE degerlidir,
#     hepsi uretilir.
# Her olcum IKI KATLI CAPRAZ: model satirlarin bir yarisinda kurulur, obur
# yarisinda puanlanir (kuruldugu satirda olcmek tesadufi uyumu katki gibi
# gosterir). Artisin sans eseri olma ihtimali (p) DeLong testiyle hesaplanir:
# ayni satirlarda iki modelin C-value farki. KARAR: artis en az ABL_ARTIS VE
# sans ihtimali sinirin (TESADUF; 02.1.1'deki Tesaduf Olasiligi) altinda VE
# artis iki katin ikisinde de arti (kararlilik).
ABL_ARTIS = 0.002           # C-value artisi bundan azsa belirgin katki yok (0,4 Gini puani)
# UYUM (log-loss) ARTISI, yalniz dogrusal modelde: logaritma, karekok, Yeo-Johnson gibi SIRAYI
# KORUYAN donusumlerde tek kaynakli modelin siralamasi, dolayisiyla C-value'su degismez; degerleri
# iliskinin BICIMINI duzeltmeleridir (cok degiskenli modelde siralamaya da yansir). Bu, kat disi
# tahmin hatasindaki (log-loss) goreli azalmayla olculur: (kaynakla hata - kaynak + yeni kolonla
# hata) / kaynakla hata. Sans ihtimali satir bazindaki hata farklarinin eslestirilmis testinden.
# Dogrusal modelde "belirgin": C-value kurali YA DA uyum kurali (artis en az LL_ARTIS, sans
# ihtimali sinirin altinda, iki katta da arti).
LL_ARTIS = 0.005            # log-loss'ta goreli azalma bundan azsa belirgin katki yok (%0,5)
UYUM_ARTIS = 0.01           # sans ihtimali olmayan (eski, 02.3) olcumde dogrusal uyum esigi
TESADUF = 0.05              # sinir verilmezse: artisin sans eseri olma ihtimali ust siniri
ABL_EN_AZ = 200             # bundan az dolu satirda capraz olcum yapilmaz
ABL_KAYNAK_EN_COK = 40      # bundan cok kaynakli kolonda / birimde model olcumu yapilmaz
AGAC_HIPER = {"max_iter": 40, "max_depth": 3, "learning_rate": 0.3, "max_bins": 64,
              "min_samples_leaf": 50, "early_stopping": False, "random_state": 0}
# AGAC OLCUMUNDE BOLME BUTCESI: sinirsiz bolme hakki olan agac, iki kolonun
# oranini ya da farkini o iki kolondan kendisi yaklasik kurar; olcum "artis
# yok" der. Gercek modelde ise yuzlerce kolon ayni butceyi paylasir (platform
# ayari: 200 agac, derinlik 6, yani en cok 12.600 bolme; ~750 kolonda kolon
# basina yaklasik 17). Olcumde agac sayisi kaynak kolon sayisina gore
# belirlenir: kolon basina AGAC_BOLME bolme (derinlik 3 agacta 7 bolme).
# Yeni kolonlu ve yeni kolonsuz model AYNI agac sayisiyla kurulur: fark yeni
# kolondan gelir, fazladan kapasiteden degil.
AGAC_BOLME = 15
AGAC_TUR_EN_AZ, AGAC_TUR_EN_COK = 4, 40


def agac_tur(kaynak_sayisi):
    """Olcumde agac sayisi: kaynak kolon basina AGAC_BOLME bolme."""
    return int(min(AGAC_TUR_EN_COK, max(AGAC_TUR_EN_AZ, math.ceil(AGAC_BOLME * max(1, kaynak_sayisi) / 7.0))))


def iv_hesapla(x, y):
    """x: kolon (egitim satirlari), y: 0/1 (ayni index). IV ya da None."""
    y = np.asarray(y, dtype=float)
    if len(y) == 0:
        return None
    if pd.api.types.is_numeric_dtype(x):
        v = pd.to_numeric(x, errors="coerce").to_numpy(dtype=float)
        dolu = np.isfinite(v)
        if dolu.sum() == 0:
            return None
        tekil = np.unique(v[dolu])
        if len(tekil) <= KATKI_DILIM:
            kod = np.searchsorted(tekil, np.where(dolu, v, tekil[0]))
        else:
            sinir = np.unique(np.quantile(v[dolu], np.linspace(0, 1, KATKI_DILIM + 1)[1:-1]))
            kod = np.searchsorted(sinir, np.where(dolu, v, 0.0), side="left")
        kod = np.where(dolu, kod + 1, 0)
    else:
        kod = pd.factorize(x.astype(object).where(x.notna(), "__BOS__").astype(str))[0]
    k = int(kod.max()) + 1
    n1 = np.bincount(kod, weights=y, minlength=k)
    n = np.bincount(kod, minlength=k).astype(float)
    n0 = n - n1
    t1, t0 = n1.sum(), n0.sum()
    if t1 == 0 or t0 == 0:
        return None
    var = n > 0
    p1 = (n1[var] + 0.5) / (t1 + 0.5 * var.sum())
    p0 = (n0[var] + 0.5) / (t0 + 0.5 * var.sum())
    return float(np.sum((p1 - p0) * np.log(p1 / p0)))


def _sira(x):
    return pd.to_numeric(x, errors="coerce").rank(method="average")


def _auc(skor, y):
    """C-value (AUC): skor ve y (0/1) dolu numpy dizileri. Kucuk sinif buyuk
    sinifin sirali puanlarinda aranir; esit puan yarim sayilir (kesin deger)."""
    bir = y == 1
    poz, neg = skor[bir], skor[~bir]
    n1, n0 = len(poz), len(neg)
    if n1 == 0 or n0 == 0:
        return None
    if n1 <= n0:
        sirali = np.sort(neg)
        kucuk = np.searchsorted(sirali, poz, side="left")
        esit = np.searchsorted(sirali, poz, side="right") - kucuk
        return float((kucuk.sum() + 0.5 * esit.sum()) / (float(n1) * n0))
    sirali = np.sort(poz)
    buyuk = n1 - np.searchsorted(sirali, neg, side="right")
    esit = np.searchsorted(sirali, neg, side="right") - np.searchsorted(sirali, neg, side="left")
    return float((buyuk.sum() + 0.5 * esit.sum()) / (float(n1) * n0))


LOJISTIK_CEZA = 1.0


def _lojistik_katsayi(X, y, tur=25, bas=None):
    """Sabitli lojistik regresyonun katsayilari (Newton; X standart). Doner:
    [sabit, b1, ...] ya da None."""
    n, p = X.shape
    A = np.column_stack([np.ones(n), X])
    oran = min(max(float(y.mean()), 1e-9), 1 - 1e-9)
    b = np.zeros(p + 1)
    b[0] = np.log(oran / (1 - oran))
    if bas is not None and len(bas) <= p + 1:      # onceki (daha az kolonlu) modelin cozumunden basla
        b[:len(bas)] = bas
    ceza = np.diag([1e-8] + [LOJISTIK_CEZA] * p)

    def kayip(b_):
        """Cezali eksi log-olabilirlik (adim kontrolu icin)."""
        z = A @ b_
        return float(np.sum(np.logaddexp(0.0, z) - y * z) + 0.5 * b_ @ ceza @ b_)

    onceki = kayip(b)
    for _ in range(tur):
        pr = 1.0 / (1.0 + np.exp(-np.clip(A @ b, -30, 30)))
        w = pr * (1 - pr)
        # Hafif L2 cezasi (sabit haric; standart kolonlarda katsayi basina 1): birbirine cok
        # benzeyen kolonlarda (x ile kare koku gibi) katsayilarin zit yonde sismesini onler.
        try:
            adim = np.linalg.solve((A * w[:, None]).T @ A + ceza, A.T @ (y - pr) - ceza @ b)
        except np.linalg.LinAlgError:
            return None
        # ADIM KONTROLU: tam Newton adimi kaybi artiriyorsa adim yariya iner (birbirine cok
        # benzeyen kolonlarda tam adim sacilir, cozum iraksar). Kayip azalmadan adim atilmaz.
        yeni_k = kayip(b + adim)
        yari = 0
        while not (yeni_k <= onceki) and yari < 20:
            adim = adim * 0.5
            yeni_k = kayip(b + adim)
            yari += 1
        if not (yeni_k <= onceki):
            break                        # iyilestiren adim yok: eldeki cozum
        b = b + adim
        onceki = yeni_k
        if np.max(np.abs(adim)) < 1e-4:        # C-value icin yeterli; fazlasi sureyi uzatir
            break
    return b if np.all(np.isfinite(b)) else None


def _capraz_auc(X, y):
    """Iki katli capraz C-value: model satirlarin bir yarisinda kurulur, obur
    yarisinda puanlanir; iki yarinin C-value ortalamasi. Modeli kuruldugu
    satirlarda olcmek tesadufi uyumu katki gibi gosterir; bu onu ayiklar."""
    cikti = []
    for k in (0, 1):                     # tek ve cift siradaki satirlar
        b = _lojistik_katsayi(X[1 - k::2], y[1 - k::2])
        if b is None:
            return None
        c = _auc(b[0] + X[k::2] @ b[1:], y[k::2])
        if c is None:
            return None
        cikti.append(c)
    return float(np.mean(cikti))


def _orta_sira(x):
    return pd.Series(x).rank(method="average").to_numpy(dtype=float)


def _delong_parca(y, s_):
    """Bir puanin DeLong bilesenleri: (C-value, v01, v10, m, n) ya da None."""
    bir = y == 1
    m, n = int(bir.sum()), int((~bir).sum())
    if m < 2 or n < 2:
        return None
    # TEK SIRALAMA: puanin essiz degerleri (grup) ve grup basina kotu / iyi
    # sayisi. Orta sira = kendinden kucuklerin sayisi + (esitlerin sayisi + 1)
    # / 2; hepsinde, yalniz kotulerde ve yalniz iyilerde ayni gruplardan
    # hesaplanir (uc ayri siralama yerine bir; sonuc ayni).
    _u, g, adet = np.unique(s_, return_inverse=True, return_counts=True)
    g = g.ravel()
    adet = adet.astype(float)
    poz = np.bincount(g[bir], minlength=len(adet)).astype(float)
    neg = adet - poz
    onceki = lambda c_: np.concatenate([[0.0], np.cumsum(c_)[:-1]])
    tz = onceki(adet) + (adet + 1.0) / 2.0
    tx = onceki(poz) + (poz + 1.0) / 2.0
    ty = onceki(neg) + (neg + 1.0) / 2.0
    gp, gn = g[bir], g[~bir]
    return (float(tz[gp].sum() / m / n - (m + 1.0) / (2.0 * n)), (tz[gp] - tx[gp]) / n,
            1.0 - (tz[gn] - ty[gn]) / m, m, n)


def _delong(y, s0, s1, p0=None):
    """Ayni satirlarda iki puanin C-value'su ve farkin varyansi (DeLong,
    hizli orta sira yontemi). p0: s0'in onceden hesaplanmis bilesenleri.
    Doner: (c0, c1, var(c1 - c0)) ya da None."""
    a = p0 if p0 is not None else _delong_parca(y, s0)       # p0 verildiyse s0 kullanilmaz (None olabilir)
    b = _delong_parca(y, s1)
    if a is None or b is None:
        return None
    m, n = a[3], a[4]
    sx, sy = np.cov(np.vstack([a[1], b[1]])), np.cov(np.vstack([a[2], b[2]]))
    var = (sx[0, 0] + sx[1, 1] - 2 * sx[0, 1]) / m + (sy[0, 0] + sy[1, 1] - 2 * sy[0, 1]) / n
    return a[0], b[0], max(float(var), 0.0)


def _capraz_fark(y, s0, s1, kat, bel=None, anahtar=None):
    """Kat disi iki puanin karsilastirmasi. kat: her satirin PUANLANDIGI kat
    (0 / 1). Her katta DeLong; C-value'lar ve fark iki katin ortalamasi.
    bel ve anahtar verilirse s0'in bilesenleri saklanir (ayni taban puan
    baska kolonlarla da karsilastirilir). Doner: {"c0", "c1", "artis", "p"
    (artisin sans eseri olma ihtimali, tek yonlu), "iki" (iki katta da
    arti)} ya da None."""
    parca = []
    for k in (0, 1):
        mm = kat == k
        p0 = None
        if bel is not None and anahtar is not None:
            if (anahtar, k) not in bel:
                bel[(anahtar, k)] = _delong_parca(y[mm], s0[mm])
            p0 = bel[(anahtar, k)]
            if p0 is None:
                return None
        r = _delong(y[mm], s0[mm], s1[mm], p0)
        if r is None:
            return None
        parca.append(r)
    c0 = float(np.mean([r[0] for r in parca]))
    c1 = float(np.mean([r[1] for r in parca]))
    artis = c1 - c0
    var = sum(r[2] for r in parca) / 4.0
    if var > 0:
        pd_ = 0.5 * math.erfc((artis / math.sqrt(var)) / math.sqrt(2.0))
    else:
        pd_ = 0.0 if artis > 0 else 1.0
    return {"c0": c0, "c1": c1, "artis": artis, "p": float(pd_),
            "iki": bool(all(r[1] - r[0] > 0 for r in parca))}


def _kat(n):
    """Satirin puanlandigi kat: sirasi cift olan 0, tek olan 1."""
    return np.arange(n) % 2


def _dogrusal_puan(X, y, bas=None, kayit=None):
    """Lojistik modelin KAT DISI puani: model bir katta kurulur (kolonlar o
    katin binde 1 / binde 999 sinirina kirpilir, ortalama ve sapmasiyla
    standartlasir), obur kat puanlanir. X: (n, p) dolu dizi; p = 0 ise sabit puan. None: kurulamadi.
    bas: X'in ILK kolonlariyla kurulmus modelin kat basina katsayilari
    ([b_kat0, b_kat1]); verilirse cozum oradan baslar (ayni sonuca daha az
    adimda varir). kayit (sozluk) verilirse katsayilar "b" altina yazilir."""
    n = len(y)
    if X.shape[1] == 0:
        return np.zeros(n)
    kat, puan, bs = _kat(n), np.zeros(n), []
    for k in (0, 1):
        egit = kat != k
        # Asiri uclar once o katin binde 1 ve binde 999 sinirina cekilir: tek tuk dev deger
        # ortalama ve sapmayi bozmasin, obur katta tahmini ucurmasin (log-loss buna duyarlidir).
        alt, ust = np.quantile(X[egit], [0.001, 0.999], axis=0)
        Xe = np.clip(X[egit], alt, ust)
        mu, sd = Xe.mean(axis=0), Xe.std(axis=0)
        sd = np.where(sd > 0, sd, 1.0)
        Ze = (Xe - mu) / sd
        b = _lojistik_katsayi(Ze, y[egit], bas=None if bas is None else bas[k])
        if b is None:
            return None
        Zt = (np.clip(X[~egit], alt, ust) - mu) / sd
        puan[~egit] = b[0] + Zt @ b[1:]
        bs.append(b)
    if kayit is not None:
        kayit["b"] = bs
    return puan


def dogrusal_olc(kaynak, yeni, y, onbellek=None, anahtar=None):
    """DOGRUSAL MODELDE ARTIS: [kaynak kolonlar + yeni] ile kurulan lojistik
    modelin kat disi C-value'su eksi yalniz kaynaklarla kurulaninki. kaynak:
    (n, p) dizi (p = 0 olabilir: kaynak modele giremiyorsa, or. kategorik;
    o zaman yeni kolonun tek basina C-value'su 0,5 ile karsilastirilir).
    Hepsinin dolu oldugu egitim satirlari. Doner: _capraz_fark sozlugu + "n"
    ya da None (olculemedi). onbellek ve anahtar verilirse yalniz kaynaklarla
    kurulan modelin puani (satir kumesi ayniysa) yeniden hesaplanmaz."""
    t = np.asarray(yeni, dtype=float)
    yy = np.asarray(y, dtype=float)
    K = np.asarray(kaynak, dtype=float).reshape(len(yy), -1)
    taban = np.isfinite(yy) & (np.isfinite(K).all(axis=1) if K.shape[1] else True)
    dolu = taban & np.isfinite(t)
    if dolu.sum() < ABL_EN_AZ:
        return None
    ayni_kume = bool(dolu.sum() == taban.sum())
    K, t, yy = K[dolu], t[dolu], yy[dolu]
    if t.std() == 0 or yy.min() == yy.max():
        return None
    sakla = onbellek is not None and anahtar is not None and ayni_kume
    bas = None
    if sakla:
        if anahtar not in onbellek:
            kayit = {}
            onbellek[anahtar] = _dogrusal_puan(K, yy, kayit=kayit)
            onbellek[("b", anahtar)] = kayit.get("b")
        s0 = onbellek[anahtar]
        bas = onbellek.get(("b", anahtar))
    else:
        kayit = {}
        s0 = _dogrusal_puan(K, yy, kayit=kayit)
        bas = kayit.get("b")
    s1 = _dogrusal_puan(np.column_stack([K, t]), yy, bas=bas)
    if s0 is None or s1 is None:
        return None
    r = _capraz_fark(yy, s0, s1, _kat(len(yy)), onbellek if sakla else None, ("dl", anahtar) if sakla else None)
    if r is not None:
        r["n"] = int(len(yy))
        r.update(_ll_fark(yy, s0, s1, _kat(len(yy)), K.shape[1] == 0))
    return r


def _ll_fark(y, s0, s1, kat, taban_bos=False):
    """Kat disi log-loss karsilastirmasi (puanlar logit). Doner: {"ll":
    goreli azalma ((l0 - l1) / l0), "ll_p": azalmanin sans eseri olma
    ihtimali (satir bazinda farklarin eslestirilmis testi, tek yonlu),
    "ll_iki": iki katta da azalma}. taban_bos: kaynak modele giremiyor;
    taban tahmin obur kattaki olay oranidir."""
    s0 = np.asarray(s0, dtype=float).copy()
    if taban_bos:
        for k in (0, 1):
            o = min(max(float(y[kat != k].mean()), 1e-9), 1 - 1e-9)
            s0[kat == k] = math.log(o / (1 - o))
    s0, s1 = np.clip(s0, -30.0, 30.0), np.clip(np.asarray(s1, dtype=float), -30.0, 30.0)
    l0 = np.logaddexp(0.0, s0) - y * s0
    l1 = np.logaddexp(0.0, s1) - y * s1
    d = l0 - l1
    taban = float(l0.mean())
    if not np.isfinite(d).all() or taban <= 0 or len(d) < 3:
        return {"ll": None, "ll_p": None, "ll_iki": None}
    g, sd = float(d.mean()), float(d.std(ddof=1))
    if sd > 0:
        pd_ = 0.5 * math.erfc((g / (sd / math.sqrt(len(d)))) / math.sqrt(2.0))
    else:
        pd_ = 0.0 if g > 0 else 1.0
    return {"ll": g / taban, "ll_p": float(pd_),
            "ll_iki": bool(all(float(d[kat == k].mean()) > 0 for k in (0, 1)))}


_HGB = {}


def _hgb_sinifi():
    """HistGradientBoostingClassifier sinifi ve o surumde gecerli ayarlar.
    Eski scikit-learn surumlerinde sinif deneysel modulden acilir ve bazi
    ayarlar (early_stopping) yoktur: olmayan ayar gonderilmez. Kutuphane
    yoksa (None, {}, neden)."""
    if "sinif" in _HGB:
        return _HGB["sinif"], _HGB["ayar"], _HGB["neden"]
    sinif, ayar, neden = None, {}, ""
    try:
        try:
            from sklearn.ensemble import HistGradientBoostingClassifier as sinif
        except ImportError:
            from sklearn.experimental import enable_hist_gradient_boosting   # noqa: F401
            from sklearn.ensemble import HistGradientBoostingClassifier as sinif
        import inspect
        gecerli = set(inspect.signature(sinif.__init__).parameters)
        ayar = {k: v for k, v in AGAC_HIPER.items() if k in gecerli}
        if "early_stopping" not in gecerli and "n_iter_no_change" in gecerli:
            ayar["n_iter_no_change"] = None      # eski surumde erken durdurmayi kapatmanin yolu
    except Exception as e:      # pylint: disable=broad-except
        sinif, ayar, neden = None, {}, "%s: %s" % (type(e).__name__, str(e)[:120])
    _HGB.update(sinif=sinif, ayar=ayar, neden=neden)
    return sinif, ayar, neden


def agac_var():
    """Agac modeli olcumu yapilabilir mi (kutuphane kurulu mu)."""
    return _hgb_sinifi()[0] is not None


def _agac_puan(X, y, modeller=None, tur=None):
    """Agac modelinin (HistGradientBoosting) KAT DISI puani. X: (n, p); bos
    hucre NaN kalir (model eksigi kendi isler). p = 0 ise sabit puan.
    modeller (liste) verilirse iki katin modeli oraya yazilir. tur: agac
    sayisi (verilmezse kolon sayisina gore, agac_tur)."""
    n = len(y)
    if X.shape[1] == 0:
        return np.zeros(n)
    sinif, ayar, _neden = _hgb_sinifi()
    if sinif is None:
        return None
    kat, puan = _kat(n), np.zeros(n)
    for k in (0, 1):
        egit = kat != k
        if y[egit].min() == y[egit].max():
            return None
        Xe = X[egit]
        bos = ~np.isfinite(Xe).any(axis=0)      # o katta tamamen bos kolon: sabit sayilir
        if bos.any():
            X = X.copy()
            X[:, bos] = 0.0
            Xe = X[egit]
        model = sinif(**dict(ayar, max_iter=int(tur or agac_tur(X.shape[1])))).fit(Xe, y[egit])
        puan[~egit] = model.decision_function(X[~egit])
        if modeller is not None:
            modeller.append(model)
    return puan


def _agac_karisik_puan(modeller, X, j):
    """Kurulu agac modelinde j. kolon KARISTIRILINCA kat disi puan (kolonun
    degerleri satirlar arasinda rastgele yer degistirir; sabit tohum). Model
    o kolona dayaniyorsa puan bozulur: kolon bazinda agac degerinin olcusu."""
    n = len(X)
    kat, puan = _kat(n), np.zeros(n)
    for k in (0, 1):
        test = kat == k
        Xk = X[test].copy()
        Xk[:, j] = Xk[np.random.RandomState(17 + k).permutation(len(Xk)), j]
        puan[test] = modeller[k].decision_function(Xk)
    return puan


def _dizi(d, kolonlar):
    """Kolonlar sayiya cevrilmis (n, p) dizi; sonsuz NaN olur."""
    if not kolonlar:
        return np.zeros((len(d), 0))
    X = np.column_stack([pd.to_numeric(d[k], errors="coerce").astype("float64").to_numpy() for k in kolonlar])
    X[~np.isfinite(X)] = np.nan
    return X


def uyum_artisi(kaynak, yeni, y, onbellek=None, anahtar=None):
    """Dogrusal modelde katki: [kaynak, yeni] ile kurulan lojistik modelin
    C-value'su eksi yalniz kaynakla kurulanin C-value'su (ikisinin de dolu
    oldugu egitim satirlari; iki katli capraz olcum). Iki standart hatadan
    kucuk arti fark tesadufen ayirt edilemez: 0 doner. Olculemezse None.
    onbellek ve anahtar (kaynak kolonun adi) verilirse yalniz kaynakla
    kurulan modelin C-value'su ayni kaynagin obur donusumlerinde yeniden
    hesaplanmaz (satir kumesi ayniysa)."""
    x = pd.to_numeric(kaynak, errors="coerce").to_numpy(dtype=float)
    t = pd.to_numeric(yeni, errors="coerce").to_numpy(dtype=float)
    yy = np.asarray(y, dtype=float)
    taban = np.isfinite(x) & np.isfinite(yy)
    dolu = taban & np.isfinite(t)
    if dolu.sum() < UYUM_EN_AZ:
        return None
    ayni_kume = int(dolu.sum()) == int(taban.sum())
    if not dolu.all():
        x, t, yy = x[dolu], t[dolu], yy[dolu]
    if x.std() == 0 or t.std() == 0:
        return None
    xs, ts = (x - x.mean()) / x.std(), (t - t.mean()) / t.std()
    if onbellek is not None and anahtar is not None and ayni_kume:
        if anahtar not in onbellek:
            onbellek[anahtar] = _capraz_auc(xs[:, None], yy)
        c0 = onbellek[anahtar]
    else:
        c0 = _capraz_auc(xs[:, None], yy)
    c1 = _capraz_auc(np.column_stack([xs, ts]), yy)
    if c0 is None or c1 is None:
        return None
    artis = float(c1 - max(c0, 0.5))
    n1 = float(yy.sum())
    n0 = float(len(yy) - n1)
    hata = float(np.sqrt((n1 + n0 + 1.0) / (12.0 * n1 * n0)))     # C-value'nun tesaduf altindaki standart hatasi
    return 0.0 if 0 < artis < 2 * hata else artis


def _iliski(ra, rb):
    m = ra.notna() & rb.notna()
    if m.sum() < 3:
        return None
    a, b = ra[m].to_numpy(dtype=float), rb[m].to_numpy(dtype=float)
    if a.std() == 0 or b.std() == 0:
        return None
    return float(abs(np.corrcoef(a, b)[0, 1]))


def hedef_ikili_mi(df, hedef):
    if not hedef or hedef not in df.columns:
        return False
    yv = set(pd.to_numeric(df[hedef], errors="coerce").dropna().unique().tolist())
    return bool(yv) and yv <= {0, 1}


def katki_kodlari(b, model_turu):
    """Olculecek kodlar: bu model turunde secilebilen, parametresi
    kendiliginden belirlenebilen kodlar."""
    return [c for c in model_mumkun(b, model_turu) if c not in _PARAMLI]


def _yuvarla(v, h=4):
    return None if v is None else round(float(v), h)


def _hata_ozeti(e, iz=""):
    """Hata tek satir: tur, mesaj ve fe_agent icindeki son satir (dosya:satir)."""
    yer = ""
    for m_ in re.finditer(r'File "[^"]*?(fe_agent[/\\][^"]+)", line (\d+), in (\w+)', iz or ""):
        yer = " [%s:%s %s]" % (m_.group(1).replace("\\", "/"), m_.group(2), m_.group(3))
    return ("%s: %s" % (type(e).__name__, str(e)[:160])) + yer


# PARALEL OLCUM: birimler birbirinden bagimsizdir; en cok OLCUM_IS_EN_COK
# birim ayni anda olculur (is parcaciklari; veri kopyalanmaz). Her kolon ve
# her donusum yine ayni sekilde olculur, sonuc sirali calismayla aynidir.
# Model kutuphanelerinin kendi ic paralelligi is sayisina bolunur ki sunucu
# cekirdek sayisindan fazla yuklenmesin.
OLCUM_IS_EN_COK = 4
# Az satirda paralel calisma kazandirmaz (is parcaciklari birbirini bekler;
# 30.000 satirda olculen: biraz daha yavas), cok satirda kazandirir (120.000
# satirda olculen: 1,36 kat). Bu satir sayisinin altinda sirali calisilir.
OLCUM_PARALEL_EN_AZ_SATIR = 50000


def olcum_is_sayisi(birim_sayisi):
    """Ayni anda olculecek birim sayisi: en cok OLCUM_IS_EN_COK, cekirdek
    sayisi ve birim sayisi."""
    import os
    return int(max(1, min(OLCUM_IS_EN_COK, os.cpu_count() or 1, int(birim_sayisi or 1))))


def _ic_paralellik_siniri(is_sayisi):
    """Model kutuphanelerinin (OpenMP, BLAS) ic is parcacigi sayisini
    cekirdek / is sayisina indiren baglam; kutuphane yoksa hicbir sey yapmaz."""
    import os
    try:
        from threadpoolctl import threadpool_limits
        return threadpool_limits(limits=max(1, (os.cpu_count() or 1) // max(1, is_sayisi)))
    except Exception:           # pylint: disable=broad-except
        import contextlib
        return contextlib.suppress()


def katki_olc(df, birimler, tr, hedef, model_turu, segmentler=(), onceki=None, ilerleme=None,
              sinir=None, is_sayisi=None, ara_kayit=None):
    """{birim id: {"imza", "surum", "sinir", "kaynak_iv", "kaynak_kolon",
    "kodlar": {kod: olcum}, "olculmeyen": {kod: neden}}}.

    olcum (donusum bazinda): "iv", "kolon" (IV'si en yuksek kolon), "artis"
    (IV, kaynaga gore), "iliski" (kaynakla sira iliskisi), "bos" (o kolonun
    bos orani), "kolon_sayisi", "segment",
      DOGRUSAL: "uyum" (en iyi kolonun kendi kaynaklariyla lojistik modelde
        C-value artisi), "uyum_p" (sans ihtimali), "uyum_c" [once, sonra],
        "uyum_kolon", "dog_degerli" (dogrusalda degerli kolon sayisi),
      AGAC: "agac" (kolonlarin hepsi birlikte, birimin kaynaklariyla agac
        modelinde C-value artisi), "agac_p", "agac_c", "agac_iki" (iki katta
        da arti), "agac_yok" (olculmediyse neden: tek_kaynak, kutuphane,
        cok_kaynak, hata), "ag_degerli" (agac modelinde tek basina degerli
        kolon sayisi), "ag_birlikte" (agacta yalniz birlikte degerli),
      "degerli" (yeni bilgi tasiyan kolon sayisi), "sinir".
    "kolonlar" kolon bazinda: [[ad, iv, artis, iliski, uyum, ek], ...];
    ek: {"dp" dogrusal sans ihtimali, "dc" [once, sonra], "di" iki katta da
    arti, "ag" agac modelinde kolon karistirilinca C-value dususu, "ap" sans
    ihtimali, "ai", "at" (agacta kolonlar yalniz birlikte degerli: 1), "bos"
    bos orani, "sn" sinir}.
    onceki'de olculmus kodlar tekrar olculmez. Yalniz egitim satirlari (tr),
    orneklemesiz; hicbir sayi dil modelinden gelmez."""
    onceki = onceki or {}
    sinir = float(sinir) if sinir else TESADUF
    if not hedef_ikili_mi(df, hedef):
        return {}
    df = ara_kolonlar(df, birimler)
    tr = pd.Series(tr, index=df.index).fillna(False).astype(bool)
    d = df.loc[tr]
    y = pd.to_numeric(d[hedef], errors="coerce")
    d = d.loc[y.notna()]
    y = y.loc[d.index].astype(float)
    yv = y.to_numpy(dtype=float)
    kat = _kat(len(yv))
    model_olur = len(yv) >= ABL_EN_AZ and yv.min() != yv.max()
    agac_olur = model_olur and agac_var()
    hep = pd.Series(True, index=d.index)
    iv_bel = {}                          # kolon IV'leri (sayi; birimler arasinda ortak)
    # Segment: hedefle iliskisi en yuksek olan (dil modeli baskasini secebilir)
    for sg in segmentler:
        if sg in d.columns:
            iv_bel[sg] = iv_hesapla(d[sg], y)
    seg_iv = sorted(((iv_bel.get(sg) or 0.0, sg) for sg in segmentler if sg in d.columns), reverse=True)
    seg = seg_iv[0][1] if seg_iv else None
    tablo = d

    def birim_olc(b, d):
        """Bir birimin olcumu (kayit doner). d: tablonun bu ise ozel YUZEYSEL
        kopyasi (veri ortak, kolon onbellegi ayri: isler ayni anda okuyabilir).
        Sira onbellegi birime ozeldir (bellekte butun kolonlarin sirasi birikmez)."""
        sira_bel = {}

        def kol_iv(k):
            if k not in iv_bel:
                iv_bel[k] = iv_hesapla(d[k], y) if k in d.columns else None
            return iv_bel[k]

        def kol_sira(k):
            if k not in sira_bel:
                sira_bel[k] = _sira(d[k])
            return sira_bel[k]

        # BIR BIRIMDEKI HATA OTEKILERI DURDURMAZ: hata o birime yazilir
        # ("hata"), kartta gorunur; birim sonraki acilista yeniden olculur.
        try:
            en_sira = {}                     # kod -> en iyi kolonun sirasi (kodlar arasi benzerlik)
            eski = onceki.get(b["id"]) or {}
            imza = _imza(b)
            if eski.get("imza") != imza or eski.get("surum") != KATKI_SURUM \
                    or abs(float(eski.get("sinir") or 0) - sinir) > 1e-12:
                eski = {}
            kodlar = dict(eski.get("kodlar") or {})
            olculmeyen = dict(eski.get("olculmeyen") or {})
            kaynak = [k for k in b["kolonlar"] if k in d.columns] if (
                (b["tur"] != "satir" or b.get("coklu")) and b.get("tip") not in ("tarih", "metin")) else []
            sayisal = [k for k in kaynak if pd.api.types.is_numeric_dtype(d[k])]
            sayisal_k = set(sayisal)
            kiv = [(kol_iv(k), k) for k in kaynak]
            kiv = [(v, k) for v, k in kiv if v is not None]
            kaynak_iv, kaynak_kolon = (max(kiv) if kiv else (None, None))
            dog_bel, taban = {}, {}          # birim bazinda: kaynak modellerinin puanlari

            def agac_taban():
                """Birimin kaynak kolonlariyla agac modelinin kat disi puani (bir kez)."""
                if "s0" not in taban:
                    taban["X"] = _dizi(d, sayisal)
                    taban["s0"] = _agac_puan(taban["X"], yv, None, agac_tur(len(sayisal)))
                return taban["X"], taban["s0"]

            for c in katki_kodlari(b, model_turu):
                if c in kodlar or c in olculmeyen:
                    continue
                param = {}
                if c in ("segment", "grup_oran"):
                    if not seg:
                        olculmeyen[c] = "segment kolonu yok"
                        continue
                    param = {c: {"segment": seg}}
                try:
                    yeni, kayit_, hata = uygula(d, [b], {b["id"]: {"sec": [c], "param": param}}, hep, hedef)
                except Exception as e:      # pylint: disable=broad-except
                    olculmeyen[c] = str(e)[:80]
                    continue
                if not len(d):
                    olculmeyen[c] = "eğitim satırı yok"
                    continue
                if not yeni:
                    olculmeyen[c] = (hata[0] if hata else "kolon üretilmedi")[:120]
                    continue
                # BIR DONUSUMDEKI HATA OTEKILERI DURDURMAZ: nedeni o donusume yazilir.
                try:
                    iv_hepsi = {ad: iv_hesapla(sr, y) for ad, sr in yeni.items()}
                    ivs = [(v, a) for a, v in iv_hepsi.items() if v is not None]
                    if not ivs:
                        olculmeyen[c] = "IV hesaplanamadı (kolon boş ya da sabit)"
                        continue
                    en_iv, en_ad = max(ivs)
                    iliski = None
                    rs = _sira(yeni[en_ad])
                    en_sira[c] = rs
                    if kaynak and len(kaynak) <= 40:
                        il = [_iliski(rs, kol_sira(k)) for k in kaynak]
                        il = [v for v in il if v is not None]
                        iliski = max(il) if il else None
                    # Kategorik kolon modele ancak kodlanarak girer: artis yerine IV'nin kendisi.
                    artis_yok = kaynak_iv is None or b.get("tip") in ("kategorik", "tarih", "metin") and b["tur"] == "kolon"
                    kay = {r_["ad"]: (r_.get("birim_kaynaklar") or r_["kaynaklar"]) for r_ in kayit_}
                    dizi = {ad: pd.to_numeric(sr, errors="coerce").astype("float64").to_numpy()
                            for ad, sr in yeni.items()}
                    # AGAC, donusum bazinda: kolonlarin hepsi birlikte. Her kolon tek bir
                    # sayisal kaynagin fonksiyonuysa olculmez: agac ayni bolmeleri ham
                    # kolonla kurar (kuramsal olarak sifir).
                    agac, agac_yok, s0a, s1a, modeller, X1 = None, None, None, None, [], None
                    # (Musterinin onceki donemine bakan donusumler tek kaynakli olsa da yeni bilgi tasir.)
                    tek_kaynak = c not in SATIR_DISI_KODLAR and all(
                        len(kay.get(ad) or []) == 1 and (kay.get(ad) or [None])[0] in sayisal_k for ad in yeni)
                    if tek_kaynak:
                        agac_yok = "tek_kaynak"
                    elif not agac_olur:
                        agac_yok = "kutuphane" if model_olur else "az_satir"
                    elif len(sayisal) > ABL_KAYNAK_EN_COK:
                        agac_yok = "cok_kaynak"
                    else:
                        try:
                            X0, s0a = agac_taban()
                            X1 = np.column_stack([X0] + [dizi[ad] for ad in yeni])
                            s1a = None if s0a is None else _agac_puan(X1, yv, modeller, agac_tur(len(sayisal)))
                            agac = None if s1a is None else _capraz_fark(yv, s0a, s1a, kat, taban, "dl")
                            if agac is None:
                                agac_yok, s0a = "hata", None
                        except Exception as e:      # pylint: disable=broad-except
                            print("02.2 ağaç ölçümü yapılamadı (%s, %s): %s" % (b["id"], c, str(e)[:160]), flush=True)
                            agac, agac_yok, s0a = None, "hata", None
                    # KOLON BAZINDA: IV, kaynaga gore artis, kaynakla iliski, dogrusal
                    # modelde artis (kendi kaynaklariyla); donusum agacta degerliyse o
                    # kolon karistirilinca agac modelinin C-value dususu.
                    agac_iyi = agac is not None and len(modeller) == 2 and agac["artis"] >= ABL_ARTIS \
                        and agac["p"] < sinir and agac["iki"]
                    satirlar = []
                    for sira_, (ad, sr) in enumerate(yeni.items()):
                        v = iv_hepsi.get(ad)
                        art = None if (v is None or artis_yok) else v - kaynak_iv
                        x = dizi[ad]
                        ek = {"bos": round(1.0 - float(np.isfinite(x).mean()), 4) if len(x) else None, "sn": sinir}
                        uy = None
                        tek = [x_ for x_ in kay.get(ad) or [] if x_ in sayisal_k]
                        if model_olur and len(tek) <= ABL_KAYNAK_EN_COK:
                            dr = dogrusal_olc(_dizi(d, tek), x, yv, dog_bel, tuple(tek))
                            if dr is not None:
                                uy = round(dr["artis"], 4)
                                ek["dp"] = round(dr["p"], 5)
                                ek["dc"] = [round(dr["c0"], 4), round(dr["c1"], 4)]
                                ek["di"] = 1 if dr["iki"] else 0
                                if dr.get("ll") is not None:
                                    ek["dl"] = round(dr["ll"], 4)
                                    ek["dlp"] = round(dr["ll_p"], 5)
                                    ek["dli"] = 1 if dr["ll_iki"] else 0
                        if agac_iyi and len(yeni) > 1:
                            ar = _capraz_fark(yv, _agac_karisik_puan(modeller, X1, X1.shape[1] - len(yeni) + sira_),
                                              s1a, kat)
                            if ar is not None:
                                ek["ag"] = round(ar["artis"], 4)
                                ek["ap"] = round(ar["p"], 5)
                                ek["ai"] = 1 if ar["iki"] else 0
                        elif agac_iyi:
                            ek["ag"], ek["ap"], ek["ai"] = round(agac["artis"], 4), round(agac["p"], 5), 1
                        il = iliski if ad == en_ad else None
                        if ad != en_ad and art is not None and art >= KATKI_ARTIS and kaynak and len(kaynak) <= 40:
                            rs_ = _sira(sr)
                            ils = [_iliski(rs_, kol_sira(k)) for k in kaynak]
                            ils = [x_ for x_ in ils if x_ is not None]
                            il = max(ils) if ils else None
                        satirlar.append([ad, _yuvarla(v), _yuvarla(art), _yuvarla(il, 3), uy, ek])
                    # Agacta degerli ama hicbir kolon tek basina belirgin degil: birlikte degerli, hepsi kalir.
                    birlikte = agac_iyi and not any(kolon_agac(r_) for r_ in satirlar)
                    if birlikte:
                        for r_ in satirlar:
                            r_[5]["at"] = 1
                    # Dogrusalda en iyi kolon: degerli olanlardan artisi en yuksek; yoksa artisi en yuksek.
                    dog = [r_ for r_ in satirlar if r_[4] is not None]
                    en_d = max(dog, key=lambda r_: (kolon_dogrusal(r_), r_[4])) if dog else None
                    en_r = next(r_ for r_ in satirlar if r_[0] == en_ad)
                    kodlar[c] = {"iv": round(en_iv, 4), "kolon": en_ad, "kolon_sayisi": len(yeni),
                                 "artis": None if artis_yok else round(en_iv - kaynak_iv, 4),
                                 "iliski": None if iliski is None else round(iliski, 3),
                                 "bos": en_r[5].get("bos"),
                                 "uyum": None if en_d is None else en_d[4],
                                 "uyum_p": None if en_d is None else en_d[5].get("dp"),
                                 "uyum_c": None if en_d is None else en_d[5].get("dc"),
                                 "uyum_iki": None if en_d is None else bool(en_d[5].get("di")),
                             "uyum_ll": None if en_d is None else en_d[5].get("dl"),
                             "uyum_ll_p": None if en_d is None else en_d[5].get("dlp"),
                             "uyum_ll_iki": None if en_d is None or en_d[5].get("dli") is None
                             else bool(en_d[5].get("dli")),
                                 "uyum_kolon": None if en_d is None else en_d[0],
                                 "dog_degerli": sum(1 for r_ in satirlar if kolon_dogrusal(r_)),
                                 "agac": None if agac is None else round(agac["artis"], 4),
                                 "agac_p": None if agac is None else round(agac["p"], 5),
                                 "agac_c": None if agac is None else [round(agac["c0"], 4), round(agac["c1"], 4)],
                                 "agac_iki": None if agac is None else agac["iki"],
                                 "agac_yok": agac_yok,
                                 "ag_degerli": sum(1 for r_ in satirlar if kolon_agac(r_)),
                                 "ag_birlikte": bool(birlikte),
                                 "degerli": sum(1 for r_ in satirlar if kolon_degerli(r_)),
                                 "sinir": sinir,
                                 "segment": (param.get(c) or {}).get("segment"), "kolonlar": satirlar}
                except Exception as e:      # pylint: disable=broad-except
                    import traceback
                    iz = traceback.format_exc()
                    print("02.2 ölçüm hatası (%s, %s): %s" % (b.get("id"), c, iz[-1500:]), flush=True)
                    kodlar.pop(c, None)
                    en_sira.pop(c, None)
                    olculmeyen[c] = "ölçüm hatası: " + _hata_ozeti(e, iz)
            # Kodlar arasi benzerlik: ayni pencere ciftinde oran, normalize oran
            # ve buyume ayni siradadir; biri yeter.
            ad_ = list(en_sira)
            for i_, c1 in enumerate(ad_):
                for c2 in ad_[i_ + 1:]:
                    if c1 not in kodlar or c2 not in kodlar:
                        continue
                    v = _iliski(en_sira[c1], en_sira[c2])
                    if v is not None and v >= KATKI_ILISKI:
                        kodlar[c1].setdefault("benzer", {})[c2] = round(v, 3)
                        kodlar[c2].setdefault("benzer", {})[c1] = round(v, 3)
            return {"imza": imza, "surum": KATKI_SURUM, "sinir": sinir,
                              # Her kaynak kolonun hedefle iliskisi (IV): degisken defterindeki basit analiz icin.
                              "kaynak_ivler": {k_: round(v_, 4) for v_, k_ in kiv},
                              "kaynak_iv": None if kaynak_iv is None else round(kaynak_iv, 4),
                              "kaynak_kolon": kaynak_kolon, "kodlar": kodlar, "olculmeyen": olculmeyen}
        except Exception as e:      # pylint: disable=broad-except
            import traceback
            iz = traceback.format_exc()
            print("02.2 ölçüm hatası (%s): %s" % (b.get("id"), iz[-1500:]), flush=True)
            return {"imza": None, "surum": KATKI_SURUM, "sinir": sinir, "kaynak_iv": None,
                              "kaynak_kolon": None, "kodlar": {}, "olculmeyen": {},
                              "hata": _hata_ozeti(e, iz)}

    if is_sayisi is None:
        is_sayisi = olcum_is_sayisi(len(birimler)) if len(yv) >= OLCUM_PARALEL_EN_AZ_SATIR else 1
    is_sayisi = max(1, int(is_sayisi))
    cikti = {}
    if is_sayisi <= 1 or len(birimler) <= 1:
        for no, b in enumerate(birimler):
            cikti[b["id"]] = birim_olc(b, tablo)
            if ara_kayit:
                ara_kayit(b["id"], cikti[b["id"]])
            if ilerleme:
                ilerleme(no + 1)
        return cikti
    from concurrent import futures as _futures
    with _ic_paralellik_siniri(is_sayisi):
        with _futures.ThreadPoolExecutor(max_workers=is_sayisi) as ex:
            isler = ex.map(lambda b: birim_olc(b, tablo.copy(deep=False)), birimler)
            for no, (b, kayit) in enumerate(zip(birimler, isler)):
                cikti[b["id"]] = kayit
                if ara_kayit:
                    ara_kayit(b["id"], kayit)
                if ilerleme:
                    ilerleme(no + 1)
    return cikti


# ---------------------------------------------------------------------------
# BIRLIKTE OLCUM: uretilen kolonlar BUTUN kolonlarla ayni modelde
# ---------------------------------------------------------------------------
# katki_olc her donusumu YALNIZ kendi kaynak kolonlarinin ustune ne kattigiyla olcer. Burada
# uretilen kolonlar, butun ham kolonlarla AYNI agac modeline konur ve defalarca elenir:
#   1. Taban: butun ham sayisal kolonlarla model (kat disi C-value).
#   2. Aday kolonlar parti parti (BIRLIKTE_PARTI) modele eklenir: ham kolonlar + o ana kadar
#      kalanlar + parti. Model kolonu hic kullanmadiysa kolon yeni bilgi vermiyordur. Kullandiysa
#      kolon KARISTIRILIR (degerleri satirlar arasinda yer degistirir): C-value sans payinin
#      disinda dusuyorsa kolon o modelde yeni bilgi tasiyordur. Bir donusumun kolonlari tek tek
#      degil ama birlikte dusuruyorsa hepsi kalir.
#   3. TEKRAR: sirasi baska bir aday kolonla neredeyse ayni olan (sira iliskisi en az
#      TEKRAR_ILISKI) kolon modele konmaz; agac ikisini ayni gorur, biri yeter.
#   4. SON ELEME: kalanlarin hepsi ham kolonlarla tek modele girer; artik bilgi vermeyen duser,
#      model yeniden kurulur (en cok BIRLIKTE_TUR_EN_COK tur). Birbirine benzeyen iki kolon ayni
#      turda birlikte dusmez (biri dusunce oteki bir tur daha denenir).
#   5. CIKARARAK SINAMA: karistirma, modelin kolona DAYANDIGINI gosterir; kolon olmasa model ayni
#      bilgiyi baska kolonlardan alabilir. Bu yuzden dususu kucuk kalan (BIRLIKTE_KESIN'in alti)
#      her donusumun kolonlari modelden CIKARILIR ve model yeniden kurulur: C-value sans payinin
#      disinda dusmuyorsa donusum gereksizdir, duser (en zayiftan baslayarak, en cok
#      BIRLIKTE_SINAMA_EN_COK donusum).
# Tek sayisal kolonun donusumleri (logaritma, kare ...) buraya girmez: agac ayni bolmeleri ham
# kolonla kurar; onlar dogrusal modelde olculur. Yalniz egitim satirlari, orneklem yok.
# 2: dogrusal modelde de birlikte olcum (tek kolonun donusumleri dahil).
BIRLIKTE_SURUM = 7
# MODEL SINAMALARININ OLCUTLERI (gosterim): dilim olcutlerinde bakilan dilimler (en yuksek puanli ilk %1, %5, %10, %20)
YAKALAMA_DILIMLERI = (0.01, 0.05, 0.10, 0.20)


def _yakalama(yk, puan, dilimler=None):
    """YAKALAMA (capture), LIFT ve YANLIS ALARM icin sayim: satirlar puana gore dizilir, en yuksek puanli ilk
    %d'lik dilime bakilir. yk, puan: katlarin (0/1 hedef, puan) dizileri (model her kati OTEKI katta kurulup
    puanlar; katlar ayri ayri dizilir, sayilar toplanir). Doner {"olay": toplam olay, "satir": toplam satir,
    "d": {"5": [alarm, dogru], ...}}: alarm = dilimdeki satir, dogru = dilimdeki olay (yanlis = alarm - dogru).
    Sinirdaki esit puanli satirlar oransal sayilir (siralamanin keyfiligi sonuca girmez): "dogru" kesirli olabilir."""
    dilimler = YAKALAMA_DILIMLERI if dilimler is None else dilimler
    cikti = {"olay": 0, "satir": 0, "d": {}}
    top = {d: [0.0, 0.0] for d in dilimler}
    for y, s_ in zip(yk, puan):
        y, s_ = np.asarray(y, dtype=float), np.asarray(s_, dtype=float)
        ok = np.isfinite(s_) & np.isfinite(y)
        y, s_ = y[ok], s_[ok]
        n = len(y)
        if n == 0:
            continue
        sira = np.argsort(-s_, kind="mergesort")
        ys, ss = y[sira], s_[sira]
        kum = np.concatenate([[0.0], np.cumsum(ys)])
        cikti["olay"] += int(ys.sum())
        cikti["satir"] += n
        for d in dilimler:
            m = min(n, max(1, int(round(d * n))))
            sinir = ss[m - 1]
            bas = int(np.searchsorted(-ss, -sinir, side="left"))       # sinir puaninin ilk satiri
            son = int(np.searchsorted(-ss, -sinir, side="right"))      # sinir puanindan sonraki ilk satir
            top[d][0] += m
            top[d][1] += kum[bas] + (kum[son] - kum[bas]) * (m - bas) / float(son - bas)
    if not cikti["satir"] or not cikti["olay"]:
        return None
    cikti["d"] = {("%g" % (d * 100)): [int(a), round(float(t), 1)] for d, (a, t) in top.items()}
    return cikti


def _ks(y, s_):
    """KS: olay olan ve olmayan satirlarin puan dagilimlari arasindaki en buyuk fark (esit puanlar tek esik)."""
    sira = np.argsort(s_, kind="mergesort")
    ss, ys = s_[sira], y[sira]
    n1 = float(ys.sum())
    n0 = len(ys) - n1
    if n1 <= 0 or n0 <= 0:
        return None
    son = np.r_[ss[1:] != ss[:-1], True]
    return float(np.abs(np.cumsum(ys)[son] / n1 - np.cumsum(1.0 - ys)[son] / n0).max())


def _ort_isabet(y, s_):
    """ORTALAMA ISABET (PR-AUC): puan esigi yukaridan asagi indirilirken her esikte isabet (alarmlarin kaci olay)
    x o esikte yeni yakalanan olay payi, toplanir. Esit puanlar tek esiktir."""
    sira = np.argsort(-s_, kind="mergesort")
    ss, ys = s_[sira], y[sira]
    n1 = float(ys.sum())
    if n1 <= 0:
        return None
    son = np.r_[ss[1:] != ss[:-1], True]
    tp = np.cumsum(ys)[son]
    alarm = np.flatnonzero(son) + 1.0
    return float((np.diff(np.r_[0.0, tp]) / n1 * (tp / alarm)).sum())


def _olcutler(yk, puan):
    """Bir modelin katlardaki puanlarindan gosterim olcutleri: {"olay", "satir", "d" (bkz. _yakalama), "ks", "pr"}
    (ks ve pr katlarin ortalamasi). Hesaplanamazsa None; olcumu hicbir kosulda durdurmaz."""
    try:
        cikti = _yakalama(yk, puan)
        if cikti is None:
            return None
        ks, pr = [], []
        for y, s_ in zip(yk, puan):
            y, s_ = np.asarray(y, dtype=float), np.asarray(s_, dtype=float)
            ok = np.isfinite(s_) & np.isfinite(y)
            a, b = _ks(y[ok], s_[ok]), _ort_isabet(y[ok], s_[ok])
            if a is not None:
                ks.append(a)
            if b is not None:
                pr.append(b)
        cikti["ks"] = round(float(np.mean(ks)), 4) if ks else None
        cikti["pr"] = round(float(np.mean(pr)), 4) if pr else None
        return cikti
    except Exception as e:      # pylint: disable=broad-except
        print("02.2 model sınaması ölçütleri hesaplanamadı: %s" % str(e)[:160], flush=True)
        return None
KOD_SATIRI_OZET = 1500       # kolon olcum satirinda saklanan formulun (kod satiri) en cok boyu
BIRLIKTE_PARTI = 400
BIRLIKTE_TUR_EN_COK = 6
BIRLIKTE_ARTIS = 0.0002          # karistirilinca C-value dususu en az bu kadar olmali
BIRLIKTE_LL = 0.0005             # dogrusalda: log-loss'ta goreli azalma en az bu kadar olmali
BIRLIKTE_HIPER = dict(ARASI_MODEL_HIPER)
TEKRAR_ILISKI = 0.98
BIRLIKTE_YAKIN = 0.70            # son elemede: bu kadar benzeyen iki kolon ayni turda birlikte dusmez
BIRLIKTE_KESIN = 0.002           # karistirinca dususu bundan buyuk olan cikarilarak sinanmaz (gerekli)
BIRLIKTE_SINAMA_EN_COK = 80      # cikarilarak sinanan en cok donusum
BIRLIKTE_ADI = {"d": "yeni bilgi veriyor", "g": "kolonları birlikte yeni bilgi veriyor",
                "y": "yeni bilgi vermiyor", "e": "öteki üretilen kolonlar aynı bilgiyi veriyor",
                "t": "üretilen başka bir kolonla aynı sırada (tekrar)"}


# ---------------------------------------------------------------------------
# SAGLAMLIK: uretilen kolon yeni bilgi verse de (1) dagilimi donemler arasinda kayiyorsa,
# (2) riskle iliskisinin yonu egitim doneminin basinda ve sonunda farkliysa ya da (3) tek
# basina butun ham kolonlarla kurulan modelden guclu ise (hedefi sizdiriyor olabilir)
# uretilmez. Hepsi kodun hesabidir; dogrulama ve OOT satirlarinin HEDEFI kullanilmaz
# (yalniz kolonun dagilimi), kacak siniri korunur.
# ---------------------------------------------------------------------------
SAGLAMLIK_SURUM = 2
PSI_DILIM = 10
PSI_IZLE = 0.10              # bundan cok ise izlenir (sari)
PSI_KAYMA = 0.25             # bundan cok ise kolon donemler arasinda kayiyor (uretilmez)
PSI_SATIR_EN_AZ = 200        # bundan az satirli sette kayma olculmez
SIZINTI_C = 0.90             # tek basina C-value bundan yuksekse sizinti suphesi
SIZINTI_FARK = 0.03          # ya da butun ham kolonlarla kurulan modelden en az bu kadar guclu ise
SIZINTI_EN_AZ = 0.75         # ikinci kural yalniz bu kadar guclu kolonda
YON_TEK = 0.75               # komsu dilimlerin bu kadari ayni yonde ise iliski tek yonlu
YON_GUC = 0.02               # yonun okunabilmesi icin C-value'nun 0,5'ten en az bu kadar uzak olmasi
SET_ADI = {"test": "Test", "val": "Doğrulama", "oot": "OOT"}
KARARLILIK_ADI = {"k": "dağılımı dönemler arasında kayıyor", "z": "riskle ilişkisinin yönü dönem içinde değişiyor",
                  "i": "dağılımında küçük kayma var (izlenir)"}
# MODEL AYARI ARAMASI: birlikte olcum tek bir ayarla degil, asagidaki ayarlardan taban modelde
# en iyi C-value'yu veren ile yapilir; sonunda kalan kolonlar oteki ayarlarda da sinanir.
AYAR_IZGARA = [
    ("orta", "derinlik 4, 100 ağaç", {}),
    ("sığ", "derinlik 2, 200 ağaç", {"max_depth": 2, "max_iter": 200}),
    ("derin", "derinlik 6, 100 ağaç, yavaş öğrenme", {"max_depth": 6, "learning_rate": 0.05, "min_samples_leaf": 100}),
    ("düzenli", "derinlik 4, 150 ağaç, cezalı", {"max_iter": 150, "learning_rate": 0.05, "l2_regularization": 1.0,
                                                "min_samples_leaf": 200}),
]
AYAR_FARK = 0.0005           # ayar degismesi icin C-value en az bu kadar iyi olmali
# RASTGELE AYARLAR: sabit dort ayarin yaninda, ayar uzayindan (sabit tohumla) cekilen iki ayar daha denenir.
_ayar_rs = np.random.RandomState(7)
for _i in (1, 2):
    _d, _lr = int(_ayar_rs.choice([3, 5])), float(_ayar_rs.choice([0.05, 0.15]))
    _yp, _l2 = int(_ayar_rs.choice([20, 100, 300])), float(_ayar_rs.choice([0.0, 1.0, 5.0]))
    AYAR_IZGARA.append(("rastgele %d" % _i, "derinlik %d, öğrenme %s, yaprak en az %d satır, ceza %s"
                        % (_d, ("%g" % _lr).replace(".", ","), _yp, ("%g" % _l2).replace(".", ",")),
                        {"max_depth": _d, "learning_rate": _lr, "min_samples_leaf": _yp, "l2_regularization": _l2}))
# TEKRARLI BOLME: kalan kolonlar, satirlarin iki yariya BASKA bicimlerde bolundugu olcumlerde de sinanir.
# Bolmelerin cogunda yeni bilgi vermeyen kolon elenir (tek bir bolmeye ozgu tesadufi katki).
TEKRAR_TOHUM = (11, 23)
# EVRIMSEL ARAMA (genetik algoritma): MODEL AYARI ile DEGISKEN SETI BIRLIKTE aranir.
#   Birey   : (model ayari, parti elemesinden gecen aday kolonlarin bir alt kumesi).
#   Uygunluk: o ayar ve o kolonlarla kurulan modelin kat disi C-value'su.
#   Baslangic: sirali elemenin buldugu set (her ayarla), adaylarin tamami ve bunlarin rastgele
#             degistirilmisleri. Her nesilde en iyiler kalir (seckinler); yenileri iki bireyin
#             caprazlanmasi ve rastgele degisimle (kolon ekle / cikar, ayar degistir) kurulur.
#   Kabul   : bulunan en iyi birey sirali elemenin sonucundan ANCAK su kosullarda yerine gecer: her
#             kolonu o modelde tek tek yeni bilgi veriyor (karistirma sinamasi), C-value daha yuksek
#             ve satirlarin BASKA bicimde bolundugu sinamalarin cogunda da daha yuksek (ayni bolmeye
#             ezber olmasin). Sirali elemenin eledigi bir kolon boylece geri gelebilir; tuttugu cikabilir.
# Sabit tohum: ayni veriyle ayni sonuc. Deneme sayisi sinirlidir (her deneme bir model kurulumudur).
EVRIM_ACIK = True
EVRIM_NUFUS = 12
EVRIM_SECKIN = 4
EVRIM_NESIL = 8
EVRIM_SABIR = 3               # en iyi bu kadar nesil iyilesmezse durur
EVRIM_DENEME_EN_COK = 72
EVRIM_TOHUM = 29
# OTEKI MODEL AILELERI: kalan kolonlar bu modellerde de sinanir (bilgi icin); ayrica dort modelin
# puanlarinin ortalamasiyla kurulan KARMA modelde ayirma gucu once ve sonra olculur.
AILE_HIPER = {
    "rastgele orman": {"n_estimators": 100, "max_depth": 10, "min_samples_leaf": 25, "max_features": "sqrt", "random_state": 17},
    "ek rastgele ağaçlar": {"n_estimators": 100, "max_depth": 12, "min_samples_leaf": 25, "max_features": "sqrt", "random_state": 17},
    "sinir ağı": {"hidden_layer_sizes": (32,), "max_iter": 30, "early_stopping": True, "n_iter_no_change": 4, "tol": 1e-3,
                  "alpha": 1e-3, "random_state": 17},
}
# UCUNCU MODEL AILESI (rastgele orman): kalan kolonlar bu modelde de sinanir.
# BASKA BOOSTING KUTUPHANELERI: sunucuda KURULUYSA model ailesi olarak denenir (calisma aninda
# bakilir); kurulu degilse atlanir ve kartta «kurulu değil» yazar. Ayarlar platformun agac ayarina denk.
DIS_BOOSTING = (
    ("lightgbm", "lightgbm", "LGBMClassifier",
     {"n_estimators": 150, "max_depth": 4, "num_leaves": 15, "learning_rate": 0.1, "min_child_samples": 50,
      "random_state": 0, "verbose": -1}, "n_jobs"),
    ("xgboost", "xgboost", "XGBClassifier",
     {"n_estimators": 150, "max_depth": 4, "learning_rate": 0.1, "min_child_weight": 5, "tree_method": "hist",
      "random_state": 0, "verbosity": 0}, "n_jobs"),
    ("catboost", "catboost", "CatBoostClassifier",
     {"iterations": 150, "depth": 4, "learning_rate": 0.1, "random_seed": 0, "verbose": 0,
      "allow_writing_files": False}, "thread_count"))


def dis_boosting_siniflari():
    """Kurulu olan boosting kutuphaneleri: ({ad: (sinif, ayar, is parcacigi ayarinin adi)}, [kurulu olmayanlar])."""
    import importlib
    var, yok = {}, []
    for ad, modul, sinif, ayar, is_adi in DIS_BOOSTING:
        try:
            var[ad] = (getattr(importlib.import_module(modul), sinif), dict(ayar), is_adi)
        except Exception:           # pylint: disable=broad-except
            yok.append(ad)
    return var, yok


ORMAN_HIPER = {"n_estimators": 100, "max_depth": 10, "min_samples_leaf": 25, "max_features": "sqrt",
               "random_state": 17}
ORMAN_ADI = "rastgele orman"


def _dilim_no(x, sinirlar):
    """Dilim numarasi (0 .. len(sinirlar)); bos deger son dilim (len(sinirlar) + 1)."""
    no = np.searchsorted(sinirlar, x, side="right").astype(int)
    no[~np.isfinite(x)] = len(sinirlar) + 1
    return no


def _psi_sinirlari(x_dolu):
    """Kayma olcumunun dilim sinirlari: egitim degerlerinin esit sayili dilimleri. Sinir HICBIR degerin
    tam ustune dusmez: her sinir, kendisiyle ondan kucuk en buyuk egitim degerinin ortasina cekilir. Az
    sayida farkli degeri olan kolonda (risk puani, bayrak, dilim numarasi) ayni deger iki tarafta cok kucuk
    bir yuvarlama farkiyla yazilmis olsa da ayni dilime duser (yoksa kolon kaymadigi halde kayiyor gorunur)."""
    q = np.unique(np.quantile(x_dolu, np.linspace(0.0, 1.0, PSI_DILIM + 1)[1:-1]))
    if not len(q):
        return q
    tekil = np.unique(x_dolu)
    yer = np.searchsorted(tekil, q, side="left")
    onceki = np.where(yer > 0, tekil[np.maximum(yer - 1, 0)], q - 1.0)
    return np.unique((q + onceki) / 2.0)


def _defter_mod():
    from fe_agent import degisken_defteri
    return degisken_defteri


def _c_tek(x, y):
    """Kolonun tek basina C-value'su (dolu satirlarda); olculemezse None."""
    m_ = np.isfinite(x)
    if int(m_.sum()) < PSI_SATIR_EN_AZ:
        return None
    return _auc(x[m_], y[m_])


def saglamlik_tani(xt, yt, diger=None, donem=None, taban_c=None, xt_dagilim=None):
    """Uretilen bir kolonun saglamlik olcumu. xt, yt: egitim satirlarinda
    kolon ve hedef; diger: {"test" / "val" / "oot": o setin satirlarinda
    kolon} (hedefleri KULLANILMAZ); donem: egitim satirlarinin donem sirasi
    (sayi dizisi) ya da None; taban_c: butun ham kolonlarla kurulan modelin
    C-value'su. Doner: {"c" tek basina C-value, "yon" 1 (deger arttikca risk
    artiyor) / -1, "mono" komsu dilimlerin ayni yonde olan payi, "psi" en
    buyuk kayma, "pss" hangi sette, "ce" / "cg" donemin ilk ve son yarisinda
    C-value, "kr" kararlilik ("k" kayiyor, "z" yon degisiyor, "i" izle),
    "sz" 1 (sizinti suphesi)}; olculemeyen alan yazilmaz.
    xt_dagilim: HEDEFE BAKAN donusumde (risk puani, hedef orani) egitim satirlarinin URETIMDEKI degeri
    (tam egitim haritasi). xt'de bu satirlar kat disidir (olcum icin dogrusu o); oteki setler ise tam
    haritayla hesaplanir. Dagilimlar ayni yolla hesaplanmis degerlerle karsilastirilmazsa kolon kaymadigi
    halde kayiyor gorunur; bu yuzden kayma xt_dagilim ile olculur."""
    t = {}
    xt = np.asarray(xt, dtype=float)
    dolu = np.isfinite(xt)
    if int(dolu.sum()) < PSI_SATIR_EN_AZ:
        return t
    q = _psi_sinirlari(xt[dolu])
    no = _dilim_no(xt, q)
    kova = len(q) + 2
    c = _auc(xt[dolu], yt[dolu])
    if c is not None:
        t["c"] = round(c, 4)
        if abs(c - 0.5) >= YON_GUC:
            t["yon"] = 1 if c > 0.5 else -1
            # Tek yonluluk: dolu dilimlerin olay oranlari, baskin yonde ilerleyen komsu ciftlerin payi
            say = np.bincount(no, minlength=kova)[:len(q) + 1].astype(float)
            olay = np.bincount(no, weights=yt, minlength=kova)[:len(q) + 1]
            oran = (olay / np.maximum(say, 1.0))[say >= 30]
            if len(oran) >= 3:
                fark = np.sign(np.diff(oran))
                t["mono"] = round(float((fark == t["yon"]).sum()) / float(len(fark)), 2)
        if c >= SIZINTI_C or c <= 1.0 - SIZINTI_C or (
                taban_c is not None and max(c, 1.0 - c) >= SIZINTI_EN_AZ and max(c, 1.0 - c) >= taban_c + SIZINTI_FARK):
            t["sz"] = 1
    if xt_dagilim is not None:
        xd_ = np.asarray(xt_dagilim, dtype=float)
        dd_ = np.isfinite(xd_)
        if int(dd_.sum()) >= PSI_SATIR_EN_AZ:
            q = _psi_sinirlari(xd_[dd_])
            no, kova = _dilim_no(xd_, q), len(q) + 2
    pt = np.bincount(no, minlength=kova).astype(float) / float(len(no))
    for ad, xo in (diger or {}).items():
        xo = np.asarray(xo, dtype=float)
        if len(xo) < PSI_SATIR_EN_AZ:
            continue
        po = np.bincount(_dilim_no(xo, q), minlength=kova).astype(float) / float(len(xo))
        a_, b_ = np.maximum(pt, 1e-4), np.maximum(po, 1e-4)
        psi = float(((a_ - b_) * np.log(a_ / b_)).sum())
        if t.get("psi") is None or psi > t["psi"]:
            t["psi"], t["pss"] = round(psi, 4), ad
    if donem is not None and c is not None:
        dn = np.asarray(donem, dtype=float)
        tekil = np.unique(dn[np.isfinite(dn)])
        if len(tekil) >= 2:
            orta = tekil[(len(tekil) - 1) // 2]
            erken, gec = dolu & (dn <= orta), dolu & (dn > orta)
            ce = _auc(xt[erken], yt[erken]) if int(erken.sum()) >= PSI_SATIR_EN_AZ else None
            cg = _auc(xt[gec], yt[gec]) if int(gec.sum()) >= PSI_SATIR_EN_AZ else None
            if ce is not None and cg is not None:
                t["ce"], t["cg"] = round(ce, 4), round(cg, 4)
                if (ce - 0.5) * (cg - 0.5) < 0 and min(abs(ce - 0.5), abs(cg - 0.5)) >= YON_GUC:
                    t["kr"] = "z"
    if (t.get("psi") or 0.0) >= PSI_KAYMA:
        t["kr"] = "k"
    elif "kr" not in t and (t.get("psi") or 0.0) >= PSI_IZLE:
        t["kr"] = "i"
    return t


def saglam_degil(t):
    """Tani kolonun uretilmesine engel mi: dagilimi kayiyor, yonu degisiyor ya da sizinti suphesi."""
    return bool(t) and (t.get("kr") in ("k", "z") or bool(t.get("sz")))


def saglamlik_nedeni(t):
    """Engelin kisa adi (sayisiz)."""
    if not t:
        return ""
    if t.get("sz"):
        return "tek başına aşırı güçlü (sızıntı şüphesi)"
    return KARARLILIK_ADI.get(t.get("kr")) or ""


class _OlasilikPuani(object):
    """decision_function'i olmayan modeli (rastgele orman) puanlayici olarak sarar."""

    def __init__(self, model):
        self.model = model

    def decision_function(self, X):
        return self.model.predict_proba(X)[:, 1]


def _hgb_kur(hiper):
    """Verilen ayarlarla agac modeli (o surumde gecerli ayarlarla); kutuphane yoksa None."""
    sinif, _ayar, _neden = _hgb_sinifi()
    if sinif is None:
        return None
    import inspect
    gecerli = set(inspect.signature(sinif.__init__).parameters)
    ayar = {k: v for k, v in hiper.items() if k in gecerli}
    if "early_stopping" not in gecerli and "n_iter_no_change" in gecerli:
        ayar["n_iter_no_change"] = None
    return sinif(**ayar)


def _bos_kolon_duzelt(Xk):
    """Iki katin birinde hic dolu hucresi olmayan kolon sabit (0) sayilir
    (model o katta kolonu dilimleyemez). Xk: [kat 0, kat 1] dizileri."""
    bos = ~np.isfinite(Xk[0]).any(axis=0) | ~np.isfinite(Xk[1]).any(axis=0)
    if bos.any():
        for X in Xk:
            X[:, bos] = 0.0
    return Xk


def _iki_kat_model(Xk, yk, hiper):
    """Iki katli model: k. katin modeli OTEKI katta kurulur, k. kati puanlar.
    Doner: (modeller, [kat 0 puani, kat 1 puani]) ya da (None, neden)."""
    modeller, puan = [], []
    for k in (0, 1):
        ye = yk[1 - k]
        if len(ye) < 2 or ye.min() == ye.max():
            return None, "bir katta tek sınıf"
        m = _hgb_kur(hiper)
        if m is None:
            return None, "ağaç modeli kütüphanesi yok"
        m.fit(Xk[1 - k], ye)
        modeller.append(m)
        puan.append(m.decision_function(Xk[k]))
    return modeller, puan


def _kullanilan_kolonlar(modeller):
    """Modellerin en az bir bolmede kullandigi kolon numaralari; agac yapisi
    okunamazsa None (o zaman her kolon denenir)."""
    try:
        k = set()
        for m in modeller:
            for tur in m._predictors:        # pylint: disable=protected-access
                for t in tur:
                    d = t.nodes
                    k.update(int(f) for f in d["feature_idx"][d["is_leaf"] == 0])
        return k
    except Exception:           # pylint: disable=broad-except
        return None


def _karistir_puanla(modeller, Xk, kolonlar):
    """Verilen kolonlar karistirilinca (ayni satir karisimi; sabit tohum) iki
    katin puanlari. Diziler yerinde degisir ve geri konur."""
    kolonlar = list(kolonlar)
    cikti = []
    for k in (0, 1):
        X = Xk[k]
        sira = np.random.RandomState(17 + k).permutation(len(X))
        eski = X[:, kolonlar].copy()
        X[:, kolonlar] = eski[sira]
        try:
            cikti.append(modeller[k].decision_function(X))
        finally:
            X[:, kolonlar] = eski
    return cikti


def _dusus(yk, tam_parca, sk):
    """Karistirilmis puanla tam modelin puani arasindaki C-value farki (iki
    katin ortalamasi; DeLong). Doner: {"d" dusus, "p" sans ihtimali, "i" iki
    katta da dustu} ya da None."""
    fark, var = [], 0.0
    for k in (0, 1):
        a, b = _delong_parca(yk[k], sk[k]), tam_parca[k]
        if a is None or b is None:
            return None
        sx, sy = np.cov(np.vstack([a[1], b[1]])), np.cov(np.vstack([a[2], b[2]]))
        var += max(float((sx[0, 0] + sx[1, 1] - 2 * sx[0, 1]) / a[3]
                         + (sy[0, 0] + sy[1, 1] - 2 * sy[0, 1]) / a[4]), 0.0)
        fark.append(b[0] - a[0])
    d_ = float(np.mean(fark))
    var /= 4.0
    p_ = 0.5 * math.erfc((d_ / math.sqrt(var)) / math.sqrt(2.0)) if var > 0 else (0.0 if d_ > 0 else 1.0)
    return {"d": d_, "p": float(p_), "i": bool(all(f > 0 for f in fark))}


def _birlikte_iyi(r, sinir):
    return r is not None and r["d"] >= BIRLIKTE_ARTIS and r["p"] < sinir and r["i"]


def _sira_olcekli(X):
    """Kolonlarin orta sirasi, ortalamasi 0 ve boyu 1 (bos hucre 0): (n, p)
    float32 ve sabit / bos kolon maskesi. Iki kolonun carpim toplami sira
    iliskisidir."""
    R = np.array(pd.DataFrame(X).rank(method="average").to_numpy(), dtype=np.float32)      # yazilabilir kopya
    dolu = np.isfinite(R)
    say = np.maximum(dolu.sum(axis=0), 1)
    R[~dolu] = 0.0
    R = R - (R.sum(axis=0) / say)[None, :] * dolu
    boy = np.sqrt((R * R).sum(axis=0))
    sabit = boy == 0
    boy[sabit] = 1.0
    return R / boy[None, :], sabit


def birlikte_imzasi(birimler, sinir=None):
    """Birlikte olcumun gecerli oldugu durum: olculen birimler (dil modelinin
    ve sohbetin ekledikleri disinda), sans siniri ve surum."""
    import hashlib
    t = "|".join(sorted(b["id"] + "#" + _imza(b) for b in birimler
                        if b.get("bulan") not in ("dil modeli", "sohbet") and not b.get("katman")))
    return "b%d:%s:%s" % (BIRLIKTE_SURUM, ("%.6f" % float(sinir or TESADUF)),
                          hashlib.sha1(t.encode("utf-8")).hexdigest()[:16])


def birlikte_eksik(birimler, katki, sinir=None):
    """Birlikte olcum yapilmali mi: olcumu olan en az bir birimde guncel damga yok."""
    imza = birlikte_imzasi(birimler, sinir)
    for b in birimler:
        if b.get("bulan") in ("dil modeli", "sohbet") or b.get("katman"):
            continue                      # ust nesil birimleri nesil gecisinde olculur (bkz. nesilleri_uret)
        k = (katki or {}).get(b["id"]) or {}
        if k.get("kodlar") and k.get("birlikte") != imza:
            return True
    return False


class _DogrusalBirlikte(object):
    """DOGRUSAL MODELDE BIRLIKTE OLCUM. Taban: butun ham kolonlarla lojistik
    model (iki kat; kolonlar egitim katinin binde 1 / binde 999 sinirina
    kirpilir, standartlasir, bos hucre ortalama sayilir). Her aday kolon, taban
    modelin puani SABIT tutularak (ofset) modele tek basina eklenir: kat disi
    C-value ya da uyum (log-loss) sans payinin disinda iyilesiyorsa kolon
    butun kolonlarin ustune yeni bilgi veriyordur. Yeni bilgi veren kolon
    ofsete EKLENIR: sonraki adaylar onun da ustune ne kattigiyla olculur
    (ayni bilgiyi veren ikinci kolon artik bir sey katmaz: "e")."""

    def __init__(self, X0k, yk, sinir):
        self.yk, self.sinir = yk, sinir
        self.o_tr, self.o_te = [None, None], [None, None]
        self.neden = ""
        for k in (0, 1):
            Xe, Xt, ye = X0k[1 - k], X0k[k], yk[1 - k]
            oran = min(max(float(ye.mean()), 1e-9), 1 - 1e-9)
            if Xe.shape[1] == 0:
                self.o_tr[k] = np.full(len(Xe), math.log(oran / (1 - oran)))
                self.o_te[k] = np.full(len(Xt), math.log(oran / (1 - oran)))
                continue
            Ze, Zt = self._olcekle(Xe, Xt)
            b = _lojistik_katsayi(Ze, ye)
            if b is None:
                self.neden = "doğrusal taban model kurulamadı"
                return
            self.o_tr[k] = b[0] + Ze @ b[1:]
            self.o_te[k] = b[0] + Zt @ b[1:]
        self._parca = None
        self.taban_c = self.c_value()

    @staticmethod
    def _olcekle(Xe, Xt):
        """Egitim katinin sinirlariyla kirp, standartlastir; bos hucre 0."""
        Ze, Zt = np.zeros(Xe.shape), np.zeros(Xt.shape)
        for j in range(Xe.shape[1]):
            xe = Xe[:, j]
            dolu = np.isfinite(xe)
            if int(dolu.sum()) < 2:
                continue
            alt, ust = np.quantile(xe[dolu], [0.001, 0.999])
            ce = np.clip(xe, alt, ust)
            mu, sd = float(np.nanmean(ce)), float(np.nanstd(ce))
            if not np.isfinite(sd) or sd <= 0:
                continue
            Ze[:, j] = np.nan_to_num((ce - mu) / sd)
            Zt[:, j] = np.nan_to_num((np.clip(Xt[:, j], alt, ust) - mu) / sd)
        return Ze, Zt

    def _parcalar(self):
        if self._parca is None:
            self._parca = [_delong_parca(self.yk[k], self.o_te[k]) for k in (0, 1)]
        return self._parca

    def c_value(self):
        pr = self._parcalar()
        return None if pr[0] is None or pr[1] is None else float((pr[0][0] + pr[1][0]) / 2.0)

    def olc(self, Xk):
        """Xk: [kat 0 satirlari, kat 1 satirlari] (n_k, m) aday dizileri. Her
        aday icin MEVCUT ofsetin ustune katkisi: {"a" C-value artisi, "p",
        "i", "l" log-loss'ta goreli azalma, "lp", "li", "_uy" (kat basina
        ofsete eklenecek puanlar)}."""
        m = Xk[0].shape[1]
        cikti = []
        for c0 in range(0, m, 300):
            cikti += self._olc_dilim([Xk[0][:, c0:c0 + 300], Xk[1][:, c0:c0 + 300]])
        return cikti

    def _olc_dilim(self, Xk):
        m = Xk[0].shape[1]
        uy, top, top2, say, kat_g, taban = [], np.zeros(m), np.zeros(m), 0, [], 0.0
        S1 = [None, None]
        for k in (0, 1):
            Ze, Zt = self._olcekle(Xk[1 - k], Xk[k])
            ye, o = self.yk[1 - k], self.o_tr[k]
            a_, b_ = np.zeros(m), np.zeros(m)
            for _ in range(15):                    # kolon basina iki katsayili (sabit, kolon) Newton
                P = 1.0 / (1.0 + np.exp(-np.clip(o[:, None] + a_ + Ze * b_, -30, 30)))
                W, R = P * (1 - P), ye[:, None] - P
                g0, g1 = R.sum(axis=0), (Ze * R).sum(axis=0) - LOJISTIK_CEZA * b_
                h00, h01 = W.sum(axis=0) + 1e-8, (W * Ze).sum(axis=0)
                h11 = (W * Ze * Ze).sum(axis=0) + LOJISTIK_CEZA
                det = h00 * h11 - h01 * h01
                det = np.where(np.abs(det) > 1e-12, det, 1.0)
                da = np.clip((h11 * g0 - h01 * g1) / det, -2.0, 2.0)
                db = np.clip((h00 * g1 - h01 * g0) / det, -2.0, 2.0)
                a_, b_ = a_ + da, b_ + db
                if max(float(np.max(np.abs(da))), float(np.max(np.abs(db)))) < 1e-5:
                    break
            yt, ot = self.yk[k], np.clip(self.o_te[k], -30.0, 30.0)
            ek_te = a_ + Zt * b_
            S1[k] = np.clip(self.o_te[k][:, None] + ek_te, -30.0, 30.0)
            l0 = np.logaddexp(0.0, ot) - yt * ot
            D = l0[:, None] - (np.logaddexp(0.0, S1[k]) - yt[:, None] * S1[k])
            top, top2, say = top + D.sum(axis=0), top2 + (D * D).sum(axis=0), say + len(yt)
            kat_g.append(D.mean(axis=0))
            taban += float(l0.sum())
            uy.append((a_ + Ze * b_, ek_te))
        ort = top / say
        var = np.maximum(top2 / say - ort * ort, 0.0) * say / max(say - 1, 1)
        taban /= say
        pr = self._parcalar()
        cikti = []
        for j in range(m):
            g, sd = float(ort[j]), math.sqrt(float(var[j]))
            lp = 0.5 * math.erfc((g / (sd / math.sqrt(say))) / math.sqrt(2.0)) if sd > 0 else (0.0 if g > 0 else 1.0)
            li = bool(kat_g[0][j] > 0 and kat_g[1][j] > 0)
            r = {"l": (g / taban) if taban > 0 else None, "lp": float(lp), "li": li, "a": None, "p": None, "i": None,
                 "_uy": [(uy[0][0][:, j], uy[0][1][:, j]), (uy[1][0][:, j], uy[1][1][:, j])]}
            if g > 0 and li and pr[0] is not None and pr[1] is not None:      # C-value yalniz umut varsa (siralama pahali)
                fark, v_ = [], 0.0
                for k in (0, 1):
                    dl = _delong(self.yk[k], None, S1[k][:, j], pr[k])
                    if dl is None:
                        fark = None
                        break
                    fark.append(dl[1] - dl[0])
                    v_ += dl[2]
                if fark:
                    a_ = float(np.mean(fark))
                    v_ /= 4.0
                    r["a"] = a_
                    r["p"] = float(0.5 * math.erfc((a_ / math.sqrt(v_)) / math.sqrt(2.0))) if v_ > 0 else (0.0 if a_ > 0 else 1.0)
                    r["i"] = bool(all(f > 0 for f in fark))
            cikti.append(r)
        return cikti

    def iyi(self, r):
        return bool((r.get("a") is not None and r["a"] >= BIRLIKTE_ARTIS and r["p"] < self.sinir and r["i"])
                    or (r.get("l") is not None and r["l"] >= BIRLIKTE_LL and r["lp"] < self.sinir and r["li"]))

    def ekle(self, r):
        """Yeni bilgi veren kolon ofsete eklenir (sonraki adaylar onun ustune olculur)."""
        for k in (0, 1):
            self.o_tr[k] = self.o_tr[k] + r["_uy"][k][0]
            self.o_te[k] = self.o_te[k] + r["_uy"][k][1]
        self._parca = None

    @staticmethod
    def kayit(r, durum):
        y_ = lambda v, h=5: None if v is None else round(float(v), h)
        return {"k": durum, "a": y_(r.get("a")), "p": y_(r.get("p")), "i": None if r.get("i") is None else int(r["i"]),
                "l": y_(r.get("l")), "lp": y_(r.get("lp")), "li": int(bool(r.get("li")))}


class _Birlikte(object):
    """Birlikte olcumun motoru: aday kolonlar parti parti verilir
    (parti_isle), sonunda bitir() son elemeyi ve cikararak sinamayi yapar.
    Aday: {"anahtar", "x" (n,) dizi, "onem", "grup", "agac" (agac modelinde
    de denensin mi)}. Sonuc: self.sonuc[anahtar] = [agac dususu, sans
    ihtimali, iki katta da, agac durumu, tekrar ettigi kolon, degerleri de
    ayni (1 / 0), dogrusal kayit ({"k", "a", "p", "i", "l", "lp", "li"}) ya
    da None]."""

    def __init__(self, X0, yv, sinir, bilgi, dogrusal=True, ayar_ara=True, ayar_ad=None):
        self.sinir, self.bilgi = sinir, bilgi
        self.X0, self.yv = X0, yv
        kat = _kat(len(yv))
        self.ix = [np.flatnonzero(kat == 0), np.flatnonzero(kat == 1)]
        self.yk = [yv[self.ix[0]], yv[self.ix[1]]]
        self.p0 = X0.shape[1]
        self.X0k = _bos_kolon_duzelt([X0[self.ix[0]], X0[self.ix[1]]])
        self.kalan, self.sonuc, self.ek = [], {}, {}
        self.hiper, self.ayar_ad = dict(BIRLIKTE_HIPER), AYAR_IZGARA[0][0]
        if ayar_ad:
            # Ayar disaridan verildi (ust nesiller: 1. nesilde secilen ayar): arama yapilmaz.
            fark_ = next((f_ for a_, _t, f_ in AYAR_IZGARA if a_ == ayar_ad), None)
            if fark_ is not None:
                self.hiper, self.ayar_ad, ayar_ara = dict(BIRLIKTE_HIPER, **fark_), ayar_ad, False
                bilgi["ayar_ad"] = ayar_ad
        self.agac_ok = agac_var()
        taban = self.model_kur([]) if self.agac_ok else None
        if self.agac_ok and self.p0 and taban is None:
            self.agac_ok = False
            bilgi["agac_neden"] = "taban model kurulamadı"
        bilgi["sure_ek"] = {}
        if taban is not None and ayar_ara:
            t0_ = time.time()
            # MODEL AYARI ARAMASI: taban modelde en iyi C-value'yu veren ayar olcumde kullanilir.
            bilgi["ayar"] = [{"ad": AYAR_IZGARA[0][0], "tanim": AYAR_IZGARA[0][1], "c0": round(taban[3], 4),
                              "m0": _olcutler(self.yk, taban[4])}]
            en = taban
            for ad_, tanim_, fark_ in AYAR_IZGARA[1:]:
                try:
                    kur_ = self.model_kur([], dict(BIRLIKTE_HIPER, **fark_))
                except Exception as e:      # pylint: disable=broad-except
                    print("02.2 model ayarı denenemedi (%s): %s" % (ad_, str(e)[:160]), flush=True)
                    kur_ = None
                bilgi["ayar"].append({"ad": ad_, "tanim": tanim_, "c0": None if kur_ is None else round(kur_[3], 4),
                                      "m0": None if kur_ is None else _olcutler(self.yk, kur_[4])})
                if kur_ is not None and kur_[3] > en[3] + AYAR_FARK:
                    en, self.hiper, self.ayar_ad = kur_, dict(BIRLIKTE_HIPER, **fark_), ad_
            taban = en
            for a_ in bilgi["ayar"]:
                a_["sec"] = 1 if a_["ad"] == self.ayar_ad else 0
            bilgi["sure_ek"]["ayar_arama"] = int(time.time() - t0_)
        bilgi["taban_c"] = None if taban is None else round(taban[3], 4)
        bilgi["taban_m"] = None if taban is None else _olcutler(self.yk, taban[4])
        self.son_c = bilgi["taban_c"]
        self.dog = None
        if dogrusal:
            try:
                self.dog = _DogrusalBirlikte(self.X0k, self.yk, sinir)
                if self.dog.neden:
                    bilgi["dog_neden"], self.dog = self.dog.neden, None
                else:
                    bilgi["dog_taban_c"] = None if self.dog.taban_c is None else round(self.dog.taban_c, 4)
            except Exception as e:      # pylint: disable=broad-except
                import traceback
                iz = traceback.format_exc()
                print("02.2 doğrusal birlikte ölçüm kurulamadı: %s" % iz[-1500:], flush=True)
                bilgi["dog_neden"], self.dog = _hata_ozeti(e, iz), None

    # ---- ortak ----
    def _satir(self, anahtar):
        return self.sonuc.setdefault(anahtar, [None, None, None, None, None, 0, None])

    def yaz(self, anahtar, r, durum, tekrar=None, dogrusal_ayni=0):
        s_ = self._satir(anahtar)
        s_[0] = None if r is None else round(r["d"], 5)
        s_[1] = None if r is None else round(r["p"], 5)
        s_[2] = None if r is None else (1 if r["i"] else 0)
        s_[3], s_[4], s_[5] = durum, tekrar, dogrusal_ayni

    def model_kur(self, ekler, hiper=None):
        """ekler: [(n,) dizi]. hiper: ayarlar (verilmezse secilen ayar). Doner:
        (Xk, modeller, tam_parca, C-value, puan) ya da None."""
        if ekler:
            E = np.column_stack(ekler)
            E[~np.isfinite(E)] = np.nan
            Xk = _bos_kolon_duzelt([np.hstack([self.X0k[0], E[self.ix[0]]]), np.hstack([self.X0k[1], E[self.ix[1]]])])
        else:
            Xk = self.X0k
        if Xk[0].shape[1] == 0:
            return None
        modeller, puan = _iki_kat_model(Xk, self.yk, hiper or self.hiper)
        if modeller is None:
            return None
        parca = [_delong_parca(self.yk[k], puan[k]) for k in (0, 1)]
        if parca[0] is None or parca[1] is None:
            return None
        return Xk, modeller, parca, float((parca[0][0] + parca[1][0]) / 2.0), puan

    @staticmethod
    def _dogrusal_ayni(x1, x2):
        """Iki kolon dogrusal modelde de ayni mi (degerlerin iliskisi en az TEKRAR_ILISKI)."""
        m_ = np.isfinite(x1) & np.isfinite(x2)
        if int(m_.sum()) < 3:
            return 0
        a_, b_ = x1[m_], x2[m_]
        if a_.std() == 0 or b_.std() == 0:
            return 0
        return 1 if abs(float(np.corrcoef(a_, b_)[0, 1])) >= TEKRAR_ILISKI else 0

    def parti_isle(self, parti):
        if not parti:
            return
        self.bilgi["parti"] += 1
        if self.dog is not None:
            try:
                self._dogrusal_parti(parti)
            except Exception as e:      # pylint: disable=broad-except
                import traceback
                iz = traceback.format_exc()
                print("02.2 doğrusal birlikte ölçüm, parti atlandı: %s" % iz[-1500:], flush=True)
                self.bilgi["dog_neden"] = _hata_ozeti(e, iz)
        if self.agac_ok:
            agac = [a for a in parti if a.get("agac", True)]
            if agac:
                self._agac_parti(agac)

    # ---- dogrusal ----
    def _dogrusal_parti(self, parti):
        dog, bilgi = self.dog, self.bilgi
        X = np.column_stack([a["x"] for a in parti])
        X[~np.isfinite(X)] = np.nan
        Xk = [X[self.ix[0]], X[self.ix[1]]]
        rs = dog.olc(Xk)
        bilgi["dog_aday"] = bilgi.get("dog_aday", 0) + len(parti)
        # COK SAYIDA ADAY AYNI ANDA SINANIR: her biri sans sinirinin altinda kalsa da yuzlerce
        # adayin birkaci sirf sansla gecer. Bu yuzden sinir, partideki aday sayisina gore
        # sikilasir (Benjamini-Hochberg): sans ihtimalleri kucukten buyuge dizilir, i. sirada
        # sinir x i / aday sayisi kadar izin verilir. Gecenlerin en cok «sinir» kadari yanlis bulgudur.
        def sans(r_):
            v = [r_["lp"]] if (r_.get("l") is not None and r_["l"] >= BIRLIKTE_LL and r_["li"]) else []
            if r_.get("a") is not None and r_["a"] >= BIRLIKTE_ARTIS and r_["i"]:
                v.append(r_["p"])
            return min(v) if v else 1.0
        umut = sorted((j for j in range(len(parti)) if dog.iyi(rs[j])), key=lambda j: sans(rs[j]))
        gecen = 0
        for i_, j in enumerate(umut, 1):
            if sans(rs[j]) <= self.sinir * i_ / float(len(parti)):
                gecen = i_
        kabul = set(umut[:gecen])
        eklendi = False
        for j in sorted(range(len(parti)), key=lambda j: -(rs[j].get("l") or 0.0)):
            r = rs[j]
            if j not in kabul:
                self._satir(parti[j]["anahtar"])[6] = dog.kayit(r, "y")
                continue
            if eklendi:                       # ofset degisti: bu kolon oncekilerin ustune ne katiyor
                r2 = dog.olc([Xk[0][:, [j]], Xk[1][:, [j]]])[0]
                if not dog.iyi(r2):
                    self._satir(parti[j]["anahtar"])[6] = dog.kayit(r, "e")
                    bilgi["dog_elenen"] = bilgi.get("dog_elenen", 0) + 1
                    continue
                r = dict(r2, a=r["a"] if r2.get("a") is None else r2["a"])
            dog.ekle(r)
            eklendi = True
            self._satir(parti[j]["anahtar"])[6] = dog.kayit(r, "d")
            bilgi["dog_degerli"] = bilgi.get("dog_degerli", 0) + 1

    # ---- agac ----
    def _agac_parti(self, parti):
        bilgi, kalan, sinir, p0, yk = self.bilgi, self.kalan, self.sinir, self.p0, self.yk
        yaz = self.yaz
        Xb = np.column_stack([a["x"] for a in parti])
        Xb[~np.isfinite(Xb)] = np.nan
        Rb, sabit = _sira_olcekli(Xb)
        az = np.isfinite(Xb).sum(axis=0) < ABL_EN_AZ
        tut = []
        Rk = np.column_stack([a["r"] for a in kalan]) if kalan else None
        ck = (Rb.T @ Rk) if Rk is not None else None
        cb = Rb.T @ Rb
        for j in sorted(range(len(parti)), key=lambda j: -parti[j]["onem"]):
            a = parti[j]
            if sabit[j] or az[j]:
                yaz(a["anahtar"], None, "y")
                continue
            if ck is not None and ck.shape[1]:
                i_ = int(np.argmax(np.abs(ck[j])))
                if abs(float(ck[j, i_])) >= TEKRAR_ILISKI:
                    yaz(a["anahtar"], None, "t", kalan[i_]["anahtar"][1], self._dogrusal_ayni(a["x"], kalan[i_]["x"]))
                    bilgi["tekrar"] += 1
                    continue
            ayni = [t for t in tut if abs(float(cb[j, t])) >= TEKRAR_ILISKI]
            if ayni:
                yaz(a["anahtar"], None, "t", parti[ayni[0]]["anahtar"][1],
                    self._dogrusal_ayni(a["x"], parti[ayni[0]]["x"]))
                bilgi["tekrar"] += 1
                continue
            tut.append(j)
        if not tut:
            return
        kur = self.model_kur([a["x"] for a in kalan] + [parti[j]["x"] for j in tut])
        if kur is None:
            for j in tut:
                yaz(parti[j]["anahtar"], None, "y")
            return
        Xk, modeller, parca, _c, _puan = kur
        kul = _kullanilan_kolonlar(modeller)
        yer = {j: p0 + len(kalan) + s_ for s_, j in enumerate(tut)}
        olcum, gruplar = {}, {}
        for j in tut:
            a = parti[j]
            if kul is not None and yer[j] not in kul:
                yaz(a["anahtar"], {"d": 0.0, "p": 1.0, "i": False}, "y")
                continue
            bilgi["kullanilan"] += 1
            olcum[j] = _dusus(yk, parca, _karistir_puanla(modeller, Xk, [yer[j]]))
            gruplar.setdefault(a["grup"], []).append(j)
        for grup, js in gruplar.items():
            iyi = [j for j in js if _birlikte_iyi(olcum[j], sinir)]
            if iyi:
                for j in js:
                    yaz(parti[j]["anahtar"], olcum[j], "d" if j in iyi else "y")
                    if j in iyi:
                        kalan.append({"anahtar": parti[j]["anahtar"], "x": parti[j]["x"], "r": Rb[:, j].copy(),
                                      "grup": None, "kod": grup})
                continue
            rg = _dusus(yk, parca, _karistir_puanla(modeller, Xk, [yer[j] for j in js])) if len(js) > 1 else None
            if _birlikte_iyi(rg, sinir):
                for j in js:
                    yaz(parti[j]["anahtar"], rg, "g")
                    kalan.append({"anahtar": parti[j]["anahtar"], "x": parti[j]["x"], "r": Rb[:, j].copy(),
                                  "grup": grup, "kod": grup})
            else:
                for j in js:
                    yaz(parti[j]["anahtar"], olcum[j], "y")

    # ---- kalan kolonlarin ek sinamalari ----
    def _kalan_olc(self, kalan, kur, p0=None, yk=None):
        """Kalan her kolonun (grup ise grubun) karistirilinca dususu: {sira no: yeni bilgi veriyor mu}."""
        p0 = self.p0 if p0 is None else p0
        Xk, modeller, parca = kur[0], kur[1], kur[2]
        asil_yk, self.yk = self.yk, (self.yk if yk is None else yk)
        try:
            return self._kalan_olc_ic(kalan, Xk, modeller, parca, p0)
        finally:
            self.yk = asil_yk

    def _kalan_olc_ic(self, kalan, Xk, modeller, parca, p0):
        iyi, gruplar = {}, {}
        for s_, a in enumerate(kalan):
            if a["grup"] is not None:
                gruplar.setdefault(a["grup"], []).append(s_)
            else:
                iyi[s_] = _birlikte_iyi(_dusus(self.yk, parca, _karistir_puanla(modeller, Xk, [p0 + s_])), self.sinir)
        for ss in gruplar.values():
            r = _birlikte_iyi(_dusus(self.yk, parca, _karistir_puanla(modeller, Xk, [p0 + s_ for s_ in ss])), self.sinir)
            for s_ in ss:
                iyi[s_] = r
        return iyi

    def _ayar_sinama(self, kalan):
        """Kalan kolonlar OTEKI model ayarlarinda da yeni bilgi veriyor mu: ek["as"] degerli
        oldugu ayar sayisi, ek["at"] denenen ayar sayisi (secilen ayar dahil)."""
        ayarlar = self.bilgi.get("ayar") or []
        if len(ayarlar) < 2:
            return None
        say, denenen = {s_: 1 for s_ in range(len(kalan))}, 1
        en = (float(self.bilgi.get("son_c") or 0.0), None, None, None)     # kalan kolonlarla secilen ayardan iyi olan ayar
        for ad_, _t, fark_ in AYAR_IZGARA:
            kayit = next((a_ for a_ in ayarlar if a_["ad"] == ad_), None)
            if kayit is None:
                continue
            if ad_ == self.ayar_ad:
                kayit["c1"] = self.bilgi.get("son_c")
                kur_s = self.model_kur([a["x"] for a in kalan])          # (yalniz gosterim olcutleri icin)
                kayit["m1"] = None if kur_s is None else _olcutler(self.yk, kur_s[4])
                continue
            kur = self.model_kur([a["x"] for a in kalan], dict(BIRLIKTE_HIPER, **fark_))
            if kur is None:
                continue
            denenen += 1
            kayit["c1"] = round(kur[3], 4)
            kayit["m1"] = _olcutler(self.yk, kur[4])
            iyi_ = self._kalan_olc(kalan, kur)
            for s_, ok in iyi_.items():
                say[s_] += 1 if ok else 0
            if kur[3] > en[0] + AYAR_FARK:
                en = (kur[3], ad_, fark_, iyi_)
        for s_, a in enumerate(kalan):
            self.ek.setdefault(a["anahtar"], {}).update({"as": say[s_], "at": denenen})
        return en if en[1] else None

    def _ele(self, kalan, dusen, neden):
        """Verilen sira numaralarindaki kolonlari «son elemede dustu» diye isaretler; kalanlari dondurur."""
        dusen = set(dusen)
        for s_ in dusen:
            a = kalan[s_]
            self.yaz(a["anahtar"], a.get("son"), "e", None, self._satir(a["anahtar"])[5])
            self.ek.setdefault(a["anahtar"], {})["en"] = neden
            self.bilgi["elenen"] += 1
        return [a for s_, a in enumerate(kalan) if s_ not in dusen]

    def _tekrar_bolme(self, kalan):
        """TEKRARLI BOLME: satirlar iki yariya baska bicimlerde bolunur (TEKRAR_TOHUM), model yeniden
        kurulur, her kalan kolon karistirilir. ek["kb"] yeni bilgi verdigi bolme sayisi (ilk bolme dahil),
        ek["kt"] bolme sayisi. Bolmelerin yarisindan azinda yeni bilgi veren kolon ELENIR. Doner: kalanlar."""
        E = np.column_stack([a["x"] for a in kalan])
        E[~np.isfinite(E)] = np.nan
        Xall = np.hstack([self.X0, E])
        say, toplam = {s_: 1 for s_ in range(len(kalan))}, 1
        for tohum in TEKRAR_TOHUM:
            kat = np.random.RandomState(tohum).permutation(len(self.yv)) % 2
            ix = [np.flatnonzero(kat == 0), np.flatnonzero(kat == 1)]
            yk = [self.yv[ix[0]], self.yv[ix[1]]]
            Xk = _bos_kolon_duzelt([Xall[ix[0]], Xall[ix[1]]])
            modeller, puan = _iki_kat_model(Xk, yk, self.hiper)
            if modeller is None:
                continue
            parca = [_delong_parca(yk[k], puan[k]) for k in (0, 1)]
            if parca[0] is None or parca[1] is None:
                continue
            toplam += 1
            for s_, ok in self._kalan_olc(kalan, (Xk, modeller, parca), None, yk).items():
                say[s_] += 1 if ok else 0
        for s_, a in enumerate(kalan):
            self.ek.setdefault(a["anahtar"], {}).update({"kb": say[s_], "kt": toplam})
        dusen = [s_ for s_ in range(len(kalan)) if say[s_] < (toplam + 1) // 2]
        self.bilgi["tekrar_bolme"] = {"bolme": toplam, "sinanan": len(kalan), "elenen": len(dusen)}
        return self._ele(kalan, dusen, "bolme") if dusen else kalan

    def _dususler(self, kalan, kur):
        """Kalan her kolonun (grup ise grubun) karistirilinca dususu: {sira no: dusus kaydi}."""
        Xk, modeller, parca = kur[0], kur[1], kur[2]
        cikti, gruplar = {}, {}
        for s_, a in enumerate(kalan):
            if a["grup"] is not None:
                gruplar.setdefault(a["grup"], []).append(s_)
            else:
                cikti[s_] = _dusus(self.yk, parca, _karistir_puanla(modeller, Xk, [self.p0 + s_]))
        for ss in gruplar.values():
            r = _dusus(self.yk, parca, _karistir_puanla(modeller, Xk, [self.p0 + s_ for s_ in ss]))
            for s_ in ss:
                cikti[s_] = r
        return cikti

    def _bolme_c(self, ekler, hiper, tohum):
        """Satirlar baska bicimde ikiye bolununce (tohum) kat disi C-value; kurulamazsa None."""
        if ekler:
            E = np.column_stack(ekler)
            E[~np.isfinite(E)] = np.nan
            Xall = np.hstack([self.X0, E])
        else:
            Xall = self.X0
        kat = np.random.RandomState(tohum).permutation(len(self.yv)) % 2
        ix = [np.flatnonzero(kat == 0), np.flatnonzero(kat == 1)]
        yk = [self.yv[ix[0]], self.yv[ix[1]]]
        modeller, puan = _iki_kat_model(_bos_kolon_duzelt([Xall[ix[0]], Xall[ix[1]]]), yk, hiper)
        if modeller is None:
            return None
        parca = [_delong_parca(yk[k], puan[k]) for k in (0, 1)]
        if parca[0] is None or parca[1] is None:
            return None
        return float((parca[0][0] + parca[1][0]) / 2.0)

    def _evrim(self, havuz, kalan):
        """EVRIMSEL ARAMA (bkz. EVRIM_ACIK ustundeki aciklama). havuz: parti elemesinden gecen butun
        adaylar; kalan: sirali elemenin sonucu. Doner: kalanlar (kabul edildiyse yeni set).
        bilgi["evrim"] = {"havuz", "grup", "nesil", "deneme", "c_once", "c_en", "c_sonra", "kabul",
        "eklenen", "cikan", "ayar_once", "ayar_sonra", "bolme", "bolme_iyi", "neden"}."""
        bilgi = self.bilgi
        if not EVRIM_ACIK or not self.agac_ok or len(havuz) < 2:
            return kalan
        rs = np.random.RandomState(EVRIM_TOHUM)
        # Birlikte sayilan kolonlar (bir donusumun grubu) birlikte eklenir / cikar
        grup_ix = {}
        for i, a in enumerate(havuz):
            grup_ix.setdefault(a["grup"] if a["grup"] is not None else ("tek", i), []).append(i)
        gruplar = list(grup_ix.values())
        ng = len(gruplar)
        yer = {id(a): i for i, a in enumerate(havuz)}
        kalan_ix = {yer[id(a)] for a in kalan if id(a) in yer}
        acgoz = frozenset(u for u, ix in enumerate(gruplar) if any(i in kalan_ix for i in ix))
        if bilgi.get("ayar"):
            ayarlar = [(ad_, dict(BIRLIKTE_HIPER, **fark_)) for ad_, _t, fark_ in AYAR_IZGARA]
        else:
            ayarlar = [(self.ayar_ad, dict(self.hiper))]          # ust nesil: ayar sabit, yalniz set aranir
        a0 = next((i for i, (ad_, _h) in enumerate(ayarlar) if ad_ == self.ayar_ad), 0)
        onbellek = {}

        def kolonlar(kume):
            return [havuz[i] for u in sorted(kume) for i in gruplar[u]]

        def uygunluk(birey):
            if birey not in onbellek:
                try:
                    kur = self.model_kur([a["x"] for a in kolonlar(birey[1])], ayarlar[birey[0]][1])
                except Exception:       # pylint: disable=broad-except
                    kur = None
                onbellek[birey] = -1.0 if kur is None else float(kur[3])
            return onbellek[birey]

        def degistir(birey):
            ay, kume = birey[0], set(birey[1])
            for u in rs.choice(ng, size=min(ng, 1 + int(rs.randint(3))), replace=False):
                kume.symmetric_difference_update([int(u)])
            if len(ayarlar) > 1 and rs.rand() < 0.25:
                ay = int(rs.randint(len(ayarlar)))
            return (ay, frozenset(kume))

        def caprazla(x, y):
            kume = set(x[1] & y[1])
            for u in sorted(x[1] ^ y[1]):
                if rs.rand() < 0.5:
                    kume.add(u)
            return ((x if rs.rand() < 0.5 else y)[0], frozenset(kume))
        ilk = (a0, acgoz)
        nufus = [ilk, (a0, frozenset(range(ng)))] + [(i, acgoz) for i in range(len(ayarlar)) if i != a0]
        deneme = 0
        while len(set(nufus)) < EVRIM_NUFUS and deneme < 20 * EVRIM_NUFUS:
            nufus.append(degistir(ilk))
            deneme += 1
        nufus = list(dict.fromkeys(nufus))[:max(EVRIM_NUFUS, len(ayarlar) + 1)]
        sirala = lambda liste: sorted(liste, key=lambda b_: (-uygunluk(b_), len(b_[1]), b_[0], sorted(b_[1])))
        en, en_c, bekleme, nesil = ilk, uygunluk(ilk), 0, 0
        for nesil in range(1, EVRIM_NESIL + 1):
            nufus = sirala(nufus)
            if uygunluk(nufus[0]) > en_c + 1e-9:
                en, en_c, bekleme = nufus[0], uygunluk(nufus[0]), 0
            else:
                bekleme += 1
            if bekleme >= EVRIM_SABIR or len(onbellek) >= EVRIM_DENEME_EN_COK or nesil == EVRIM_NESIL:
                break
            seckin = nufus[:EVRIM_SECKIN]
            ust = nufus[:max(2, len(nufus) // 2)]
            yeni, deneme = list(seckin), 0
            while len(yeni) < EVRIM_NUFUS and deneme < 20 * EVRIM_NUFUS:
                deneme += 1
                x, y = ust[int(rs.randint(len(ust)))], ust[int(rs.randint(len(ust)))]
                c = degistir(caprazla(x, y)) if rs.rand() < 0.7 else degistir(x)
                if c not in yeni and (c in onbellek or len(onbellek) + sum(1 for q in yeni if q not in onbellek)
                                      < EVRIM_DENEME_EN_COK):
                    yeni.append(c)
            nufus = yeni
        c_once = uygunluk(ilk)
        kayit = {"havuz": len(havuz), "grup": ng, "nufus": EVRIM_NUFUS, "nesil": nesil, "deneme": len(onbellek),
                 "c_once": round(c_once, 4), "c_en": round(en_c, 4), "c_sonra": None, "kabul": 0, "eklenen": 0,
                 "cikan": 0, "ayar_once": self.ayar_ad, "ayar_sonra": ayarlar[en[0]][0], "bolme": 0, "bolme_iyi": 0,
                 "neden": ""}
        bilgi["evrim"] = kayit
        if en == ilk or en_c <= c_once + AYAR_FARK:
            kayit["neden"] = "sıralı elemenin bulduğu setten daha iyisi bulunmadı"
            kayit["ayar_sonra"] = self.ayar_ad
            return kalan
        # KABUL SINAMASI 1: en iyi bireyin her kolonu o modelde tek tek yeni bilgi vermeli
        hiper = ayarlar[en[0]][1]
        yeni_kalan = kolonlar(en[1])
        son = {}
        for _ in range(3):
            kur = self.model_kur([a["x"] for a in yeni_kalan], hiper) if yeni_kalan else None
            if kur is None:
                break
            son = self._dususler(yeni_kalan, kur)
            zayif = {s_ for s_, r in son.items() if not _birlikte_iyi(r, self.sinir)}
            if not zayif:
                break
            yeni_kalan = [a for s_, a in enumerate(yeni_kalan) if s_ not in zayif]
            son = {}
        kur = self.model_kur([a["x"] for a in yeni_kalan], hiper) if yeni_kalan else None
        if kur is None or not son or kur[3] <= c_once + AYAR_FARK:
            kayit["neden"] = "bulunan setin kolonları tek tek sınanınca kazanç kalmadı"
            kayit["ayar_sonra"] = self.ayar_ad
            return kalan
        # KABUL SINAMASI 2: satirlarin baska bicimde bolundugu sinamalarin cogunda da daha iyi olmali
        iyi, toplam = 1, 1
        for tohum in TEKRAR_TOHUM:
            eski_c = self._bolme_c([a["x"] for a in kalan], self.hiper, tohum)
            yeni_c = self._bolme_c([a["x"] for a in yeni_kalan], hiper, tohum)
            if eski_c is None or yeni_c is None:
                continue
            toplam += 1
            iyi += 1 if yeni_c > eski_c else 0
        kayit.update(bolme=toplam, bolme_iyi=iyi, c_sonra=round(float(kur[3]), 4))
        if iyi * 2 <= toplam:
            kayit["neden"] = "kazanç satırlar başka biçimde bölününce tekrarlanmadı"
            kayit["ayar_sonra"] = self.ayar_ad
            return kalan
        # KABUL: yeni set ve ayar gecerli
        eski_id, yeni_id = {id(a) for a in kalan}, {id(a) for a in yeni_kalan}
        for a in kalan:
            if id(a) not in yeni_id:
                self.yaz(a["anahtar"], a.get("son"), "e", None, self._satir(a["anahtar"])[5])
                self.ek.setdefault(a["anahtar"], {})["en"] = "evrim"
                bilgi["elenen"] += 1
                kayit["cikan"] += 1
        for s_, a in enumerate(yeni_kalan):
            a["son"] = son.get(s_)
            self.yaz(a["anahtar"], a["son"], "g" if a["grup"] is not None else "d", None, self._satir(a["anahtar"])[5])
            if id(a) not in eski_id:
                self.ek.setdefault(a["anahtar"], {})["ev"] = 1          # evrimsel aramanin geri getirdigi kolon
                bilgi["elenen"] = max(0, int(bilgi.get("elenen") or 0) - 1)
                kayit["eklenen"] += 1
        if ayarlar[en[0]][0] != self.ayar_ad:
            self.hiper, self.ayar_ad = dict(hiper), ayarlar[en[0]][0]
            for a_ in bilgi.get("ayar") or []:
                a_["sec2"] = 1 if a_["ad"] == self.ayar_ad else 0
            bilgi["ayar_degisti"] = {"once": kayit["ayar_once"], "sonra": self.ayar_ad, "elenen": 0, "evrim": 1}
        kayit["kabul"] = 1
        bilgi["son_c"], bilgi["degerli"] = round(float(kur[3]), 4), len(yeni_kalan)
        return yeni_kalan

    def _saglamlastir(self, kalan):
        """Son elemeden sonra: (1) tekrarli bolme, (2) model ayari ile degisken setinin SIRAYLA yeniden
        aranmasi: kalan kolonlarla butun ayarlar denenir; baska bir ayar daha iyiyse olcum o ayara gecer ve
        o ayarda yeni bilgi vermeyen kolon elenir. Doner: kalanlar (son C-value bilgiye yazilir)."""
        bilgi = self.bilgi

        def son_c_yaz(kl):
            kur = self.model_kur([a["x"] for a in kl]) if kl else None
            bilgi["son_c"] = bilgi["taban_c"] if kur is None else round(float(kur[3]), 4)
            bilgi["degerli"] = len(kl)
        t0_ = time.time()
        try:
            n0 = len(kalan)
            kalan = self._tekrar_bolme(kalan)
            if len(kalan) != n0:
                son_c_yaz(kalan)
        except Exception as e:      # pylint: disable=broad-except
            import traceback
            iz = traceback.format_exc()
            print("02.2 birlikte ölçüm, tekrarlı bölme yapılamadı: %s" % iz[-1500:], flush=True)
            bilgi["tekrar_bolme_neden"] = _hata_ozeti(e, iz)
        bilgi.setdefault("sure_ek", {})["tekrar_bolme"] = int(time.time() - t0_)
        if not kalan:
            return kalan
        t0_ = time.time()
        try:
            en = self._ayar_sinama(kalan)
            if en is not None:
                # AYAR DEGISTI: kalan kolonlarla baska bir ayar daha iyi. Olcum o ayara gecer.
                _c, ad_, fark_, iyi_ = en
                bilgi["ayar_degisti"] = {"once": self.ayar_ad, "sonra": ad_}
                self.hiper, self.ayar_ad = dict(BIRLIKTE_HIPER, **fark_), ad_
                for a_ in bilgi.get("ayar") or []:
                    a_["sec2"] = 1 if a_["ad"] == ad_ else 0
                dusen = [s_ for s_ in range(len(kalan)) if not iyi_.get(s_)]
                if len(dusen) >= len(kalan):
                    dusen = []                    # yeni ayarda hicbiri kalmiyorsa eleme yapilmaz
                bilgi["ayar_degisti"]["elenen"] = len(dusen)
                if dusen:
                    kalan = self._ele(kalan, dusen, "ayar")
                son_c_yaz(kalan)
        except Exception as e:      # pylint: disable=broad-except
            import traceback
            iz = traceback.format_exc()
            print("02.2 birlikte ölçüm, ayar sınaması yapılamadı: %s" % iz[-1500:], flush=True)
            bilgi["ayar_neden"] = _hata_ozeti(e, iz)
        bilgi.setdefault("sure_ek", {})["ayar"] = int(time.time() - t0_)
        return kalan

    def _aile_sinama(self, kalan):
        """OTEKI MODEL AILELERI (ek rastgele agaclar, sinir agi) ve KARMA MODEL. Her ailede taban ve
        taban + kalan kolonlarla iki katli model; bilgi["aileler"] = [{"ad", "c0", "c1", "p", "iyi", "n",
        "d"}]; kolon bazinda ek["ao"] yeni bilgi verdigi aile sayisi (rastgele orman dahil), ek["ab"]
        denenen aile sayisi. Karma model: agac (secilen ayar), rastgele orman, ek rastgele agaclar ve sinir
        aginin puan siralarinin ortalamasi; bilgi["karma"] = {"c0", "c1", "aile"}."""
        try:
            from sklearn.ensemble import ExtraTreesClassifier
            from sklearn.neural_network import MLPClassifier
        except Exception:           # pylint: disable=broad-except
            self.bilgi["aile_neden"] = "model kütüphanesi bu ortamda yok"
            return
        import os
        is_ = max(1, min(4, os.cpu_count() or 1))
        dis, dis_yok = dis_boosting_siniflari()
        self.bilgi["aile_kurulu_degil"] = list(dis_yok)

        def kur(ad, ekler):
            if ekler:
                E = np.column_stack(ekler)
                Xk = [np.hstack([self.X0k[0], E[self.ix[0]]]), np.hstack([self.X0k[1], E[self.ix[1]]])]
            else:
                Xk = [self.X0k[0].copy(), self.X0k[1].copy()]
            if Xk[0].shape[1] == 0:
                return None
            tum = np.vstack(Xk)
            tum[~np.isfinite(tum)] = np.nan
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                orta = np.nanmedian(tum, axis=0)
                olcek = np.nanstd(tum, axis=0)
            orta[~np.isfinite(orta)] = 0.0
            olcek[~np.isfinite(olcek) | (olcek == 0)] = 1.0
            for X in Xk:
                X[~np.isfinite(X)] = np.nan
                bos = np.isnan(X)
                X[bos] = np.take(orta, np.nonzero(bos)[1])
                if ad == "sinir ağı":            # sinir agi olcekli girdi ister (uc degerler kirpilir)
                    X -= orta
                    X /= olcek
                    np.clip(X, -6.0, 6.0, out=X)
            modeller, puan = [], []
            for k in (0, 1):
                if ad == "sinir ağı":
                    m = MLPClassifier(**AILE_HIPER[ad])
                elif ad in dis:
                    m = dis[ad][0](**dict(dis[ad][1], **{dis[ad][2]: is_}))
                else:
                    m = ExtraTreesClassifier(n_jobs=is_, **AILE_HIPER[ad])
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    m.fit(Xk[1 - k], self.yk[1 - k])
                modeller.append(_OlasilikPuani(m))
                puan.append(modeller[-1].decision_function(Xk[k]))
            parca = [_delong_parca(self.yk[k], puan[k]) for k in (0, 1)]
            if parca[0] is None or parca[1] is None:
                return None
            return Xk, modeller, parca, float((parca[0][0] + parca[1][0]) / 2.0), puan
        aileler, say = [], {s_: 0 for s_ in range(len(kalan))}
        puanlar = {}                     # aile -> (taban puani, dolu puani)
        orman = getattr(self, "_orman_puan", None)
        if orman is not None and self.bilgi.get("orman"):
            aileler.append(dict(self.bilgi["orman"]))
            puanlar["rastgele orman"] = orman
            for s_, a in enumerate(kalan):
                say[s_] += 1 if (self.ek.get(a["anahtar"]) or {}).get("ok") == "d" else 0
        for ad in ("ek rastgele ağaçlar", "sinir ağı") + tuple(dis):
            t0_ = time.time()
            try:
                taban, dolu = kur(ad, []), kur(ad, [a["x"] for a in kalan])
            except Exception as e:      # pylint: disable=broad-except
                print("02.2 birlikte ölçüm, %s kurulamadı: %s" % (ad, str(e)[:200]), flush=True)
                continue
            if dolu is None:
                continue
            o = {"ad": ad, "c0": None if taban is None else round(taban[3], 4), "c1": round(dolu[3], 4),
                 "m0": None if taban is None else _olcutler(self.yk, taban[4]), "m1": _olcutler(self.yk, dolu[4])}
            if taban is not None:
                r = _dusus(self.yk, dolu[2], taban[4])
                if r is not None:
                    o.update(p=round(r["p"], 5), iyi=1 if _birlikte_iyi(r, self.sinir) else 0)
                puanlar[ad] = (taban[4], dolu[4])
            iyi = self._kalan_olc(kalan, dolu)
            o["n"], o["d"], o["sure"] = len(kalan), sum(1 for v in iyi.values() if v), int(time.time() - t0_)
            for s_, ok in iyi.items():
                say[s_] += 1 if ok else 0
            aileler.append(o)
        self.bilgi["aileler"] = aileler
        for s_, a in enumerate(kalan):
            self.ek.setdefault(a["anahtar"], {}).update({"ao": say[s_], "ab": len(aileler)})
        # KARMA MODEL: agac (secilen ayar) + oteki ailelerin puan siralarinin ortalamasi
        try:
            t_, d_ = self.model_kur([]), self.model_kur([a["x"] for a in kalan])
            if t_ is not None and d_ is not None:
                puanlar["ağaç"] = (t_[4], d_[4])
            if len(puanlar) >= 2:
                def karma(i_):
                    c, ortlar = [], []
                    for k in (0, 1):
                        ort = np.mean([pd.Series(p_[i_][k]).rank(pct=True).to_numpy() for p_ in puanlar.values()], axis=0)
                        pr = _delong_parca(self.yk[k], ort)
                        if pr is None:
                            return None, None
                        c.append(pr[0])
                        ortlar.append(ort)
                    return float(np.mean(c)), _olcutler(self.yk, ortlar)
                (c0, m0), (c1, m1) = karma(0), karma(1)
                if c0 is not None and c1 is not None:
                    self.bilgi["karma"] = {"c0": round(c0, 4), "c1": round(c1, 4), "aile": len(puanlar), "m0": m0, "m1": m1}
        except Exception as e:      # pylint: disable=broad-except
            print("02.2 birlikte ölçüm, karma model kurulamadı: %s" % str(e)[:200], flush=True)

    def _orman_sinama(self, kalan):
        """UCUNCU MODEL AILESI: rastgele orman. Taban kolonlarla ve taban + kalan kolonlarla
        iki katli model; bilgi["orman"] = {"c0", "c1", "p", "iyi"}; kolon bazinda ek["ok"]
        ("d" bu modelde de yeni bilgi veriyor / "y")."""
        try:
            from sklearn.ensemble import RandomForestClassifier
        except Exception:           # pylint: disable=broad-except
            self.bilgi["orman_neden"] = "rastgele orman kütüphanesi bu ortamda yok"
            return
        import os
        hiper = dict(ORMAN_HIPER, n_jobs=max(1, min(4, os.cpu_count() or 1)))

        def kur(ekler):
            if ekler:
                E = np.column_stack(ekler)
                Xk = [np.hstack([self.X0k[0], E[self.ix[0]]]), np.hstack([self.X0k[1], E[self.ix[1]]])]
            else:
                Xk = [self.X0k[0].copy(), self.X0k[1].copy()]
            if Xk[0].shape[1] == 0:
                return None
            # Orman bos hucreyle calismaz (eski surumlerde): kolonun ortancasi konur.
            tum = np.vstack(Xk)
            tum[~np.isfinite(tum)] = np.nan
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                orta = np.nanmedian(tum, axis=0)
            orta[~np.isfinite(orta)] = 0.0
            for X in Xk:
                X[~np.isfinite(X)] = np.nan
                bos = np.isnan(X)
                X[bos] = np.take(orta, np.nonzero(bos)[1])
            modeller, puan = [], []
            for k in (0, 1):
                m = RandomForestClassifier(**hiper)
                m.fit(Xk[1 - k], self.yk[1 - k])
                modeller.append(_OlasilikPuani(m))
                puan.append(modeller[-1].decision_function(Xk[k]))
            parca = [_delong_parca(self.yk[k], puan[k]) for k in (0, 1)]
            if parca[0] is None or parca[1] is None:
                return None
            return Xk, modeller, parca, float((parca[0][0] + parca[1][0]) / 2.0), puan
        taban = kur([])
        dolu = kur([a["x"] for a in kalan])
        if dolu is None:
            return
        o = {"ad": ORMAN_ADI, "c0": None if taban is None else round(taban[3], 4), "c1": round(dolu[3], 4),
             "m0": None if taban is None else _olcutler(self.yk, taban[4]), "m1": _olcutler(self.yk, dolu[4])}
        if taban is not None:
            r = _dusus(self.yk, dolu[2], taban[4])
            if r is not None:
                o.update(p=round(r["p"], 5), iyi=1 if _birlikte_iyi(r, self.sinir) else 0)
        iyi = self._kalan_olc(kalan, dolu)
        o["n"], o["d"] = len(kalan), sum(1 for v in iyi.values() if v)
        self.bilgi["orman"] = o
        self._orman_puan = None if taban is None else (taban[4], dolu[4])
        for s_, a in enumerate(kalan):
            self.ek.setdefault(a["anahtar"], {})["ok"] = "d" if iyi.get(s_) else "y"

    def _yon_sinama(self, kalan):
        """YON KISITI: kalan kolonlar, riskle iliskileri TEK YONLU olmaya zorlaninca (kolonun
        kendi yonunde) da yeni bilgi veriyor mu. ek["yk"] = 1 / 0. Agac modeli bu kisiti
        desteklemiyorsa (eski surum) sinanmaz."""
        sinif, _a, _n = _hgb_sinifi()
        import inspect
        if sinif is None or "monotonic_cst" not in inspect.signature(sinif.__init__).parameters:
            self.bilgi["yon_neden"] = "ağaç modeli bu sürümde yön kısıtını desteklemiyor"
            return
        yv = np.empty(len(self.ix[0]) + len(self.ix[1]))
        yv[self.ix[0]], yv[self.ix[1]] = self.yk[0], self.yk[1]
        yon = []
        for a in kalan:
            c = _c_tek(a["x"], yv)
            yon.append(0 if c is None or abs(c - 0.5) < YON_GUC else (1 if c > 0.5 else -1))
        if not any(yon):
            return
        kur = self.model_kur([a["x"] for a in kalan], dict(self.hiper, monotonic_cst=[0] * self.p0 + yon))
        if kur is None:
            return
        iyi = self._kalan_olc(kalan, kur)
        n_ = 0
        for s_, a in enumerate(kalan):
            if yon[s_]:
                self.ek.setdefault(a["anahtar"], {})["yk"] = 1 if iyi.get(s_) else 0
                n_ += 1
        self.bilgi["yon"] = {"n": n_, "d": sum(1 for s_, v in iyi.items() if v and yon[s_]), "c": round(kur[3], 4),
                             "m": _olcutler(self.yk, kur[4])}

    def bitir(self):
        """Son eleme ve cikararak sinama (agac); son C-value'lar bilgiye yazilir."""
        bilgi, sinir, p0, yk, yaz = self.bilgi, self.sinir, self.p0, self.yk, self.yaz
        kalan = self.kalan
        havuz = list(kalan)               # parti elemesinden gecen butun adaylar (evrimsel aramanin havuzu)
        son_c = bilgi["taban_c"]
        while kalan and bilgi["tur"] < BIRLIKTE_TUR_EN_COK:
            bilgi["tur"] += 1
            kur = self.model_kur([a["x"] for a in kalan])
            if kur is None:
                break
            Xk, modeller, parca, son_c, _puan = kur
            kul = _kullanilan_kolonlar(modeller)
            zayif = []                        # (dusus, sira no)
            gruplar = {}
            for s_, a in enumerate(kalan):
                if a["grup"] is not None:
                    gruplar.setdefault(a["grup"], []).append(s_)
                    continue
                if kul is not None and (p0 + s_) not in kul:
                    r = {"d": 0.0, "p": 1.0, "i": False}
                else:
                    r = _dusus(yk, parca, _karistir_puanla(modeller, Xk, [p0 + s_]))
                a["son"] = r
                if not _birlikte_iyi(r, sinir):
                    zayif.append((r["d"] if r else 0.0, s_))
            for grup, ss in gruplar.items():
                r = _dusus(yk, parca, _karistir_puanla(modeller, Xk, [p0 + s_ for s_ in ss]))
                for s_ in ss:
                    kalan[s_]["son"] = r
                if not _birlikte_iyi(r, sinir):
                    zayif += [((r["d"] if r else 0.0), s_) for s_ in ss]
            if not zayif:
                break
            # Birbirine benzeyen iki kolon ayni turda birlikte dusmez: zayiflar en zayiftan
            # baslayarak duser; dusen bir kolona benzeyen (grubu baska) kolon bir tur daha denenir.
            dusen = []
            for _d, s_ in sorted(zayif):
                a = kalan[s_]
                yakin = any(kalan[t]["grup"] != a["grup"] or a["grup"] is None
                            for t in dusen if abs(float(a["r"] @ kalan[t]["r"])) >= BIRLIKTE_YAKIN)
                if yakin and bilgi["tur"] < BIRLIKTE_TUR_EN_COK:
                    continue
                dusen.append(s_)
            if not dusen:
                break
            for s_ in dusen:
                yaz(kalan[s_]["anahtar"], kalan[s_].get("son"), "e", None, self._satir(kalan[s_]["anahtar"])[5])
                bilgi["elenen"] += 1
            kalan = [a for s_, a in enumerate(kalan) if s_ not in set(dusen)]
            if not kalan:
                son_c = bilgi["taban_c"]
        # CIKARARAK SINAMA: dususu kucuk kalan donusumler modelden cikarilip model yeniden kurulur.
        bilgi["sinanan"] = 0
        if kalan:
            mevcut = self.model_kur([a["x"] for a in kalan])
            if mevcut is not None:
                son_c = mevcut[3]
                guc = {}
                for a in kalan:
                    guc[a["kod"]] = max(guc.get(a["kod"], 0.0), float((a.get("son") or {}).get("d") or 0.0))
                for kod_ in sorted((g_ for g_, v in guc.items() if v < BIRLIKTE_KESIN), key=lambda g_: guc[g_])[
                        :BIRLIKTE_SINAMA_EN_COK]:
                    geri = [a for a in kalan if a["kod"] != kod_]
                    if not geri and not p0:
                        continue
                    cikmis = self.model_kur([a["x"] for a in geri])
                    if cikmis is None:
                        continue
                    bilgi["sinanan"] += 1
                    r = _dusus(yk, mevcut[2], cikmis[4])
                    if _birlikte_iyi(r, sinir):
                        continue                  # cikarinca model belirgin kotulesti: gerekli
                    for a in kalan:
                        if a["kod"] == kod_:
                            yaz(a["anahtar"], r, "e")
                            bilgi["elenen"] += 1
                    kalan, mevcut, son_c = geri, cikmis, cikmis[3]
        for a in kalan:
            if a.get("son") is not None:
                yaz(a["anahtar"], a["son"], "g" if a["grup"] is not None else "d")
        self.kalan = kalan
        bilgi["degerli"] = len(kalan)
        bilgi["son_c"] = None if son_c is None else round(float(son_c), 4)
        # EVRIMSEL ARAMA: ayar ve degisken seti BIRLIKTE (sirali elemenin sonucu baslangic bireyidir)
        t0_ = time.time()
        try:
            kalan = self._evrim(havuz, kalan)
            self.kalan = kalan
        except Exception as e:      # pylint: disable=broad-except
            import traceback
            iz = traceback.format_exc()
            print("02.2 birlikte ölçüm, evrimsel arama yapılamadı: %s" % iz[-1500:], flush=True)
            bilgi["evrim_neden"] = _hata_ozeti(e, iz)
        bilgi.setdefault("sure_ek", {})["evrim"] = int(time.time() - t0_)
        del havuz
        if kalan:
            # SAGLAMLASTIRMA (elemeli): tekrarli bolme ve ayar <-> degisken yeniden arama
            kalan = self._saglamlastir(kalan)
            self.kalan = kalan
        if kalan:
            for ad_, islev in (("orman", self._orman_sinama), ("aileler", self._aile_sinama), ("yon", self._yon_sinama)):
                t0_ = time.time()
                try:
                    islev(kalan)
                    bilgi.setdefault("sure_ek", {})[ad_] = int(time.time() - t0_)
                except Exception as e:      # pylint: disable=broad-except
                    import traceback
                    iz = traceback.format_exc()
                    print("02.2 birlikte ölçüm, %s sınaması yapılamadı: %s" % (ad_, iz[-1500:]), flush=True)
                    bilgi[ad_ + "_neden"] = _hata_ozeti(e, iz)
        # SON MODELIN GOSTERIM OLCUTLERI (taban + yeni bilgi verenler, secilen ayar)
        try:
            kur_ = self.model_kur([a["x"] for a in kalan]) if (kalan and self.agac_ok) else None
            bilgi["son_m"] = bilgi.get("taban_m") if kur_ is None else _olcutler(self.yk, kur_[4])
        except Exception as e:      # pylint: disable=broad-except
            bilgi["son_m"] = None
            print("02.2 birlikte ölçüm, son modelin ölçütleri hesaplanamadı: %s" % str(e)[:160], flush=True)
        if self.dog is not None:
            c_ = self.dog.c_value()
            bilgi["dog_son_c"] = None if c_ is None else round(c_, 4)
        return self.sonuc


def _birlikte_bilgi(sinir):
    return {"surum": BIRLIKTE_SURUM, "sinir": sinir, "kolon": 0, "aday": 0, "kullanilan": 0, "degerli": 0,
            "tekrar": 0, "elenen": 0, "parti": 0, "tur": 0, "taban_c": None, "son_c": None, "sure": 0,
            "neden": "", "dog_aday": 0, "dog_degerli": 0, "dog_elenen": 0, "dog_taban_c": None, "dog_son_c": None,
            "dog_neden": "", "agac_neden": ""}


def birlikte_aday_olc(d, yv, ham, adaylar, sinir=None):
    """Hazir aday kolonlari (02.3'un onerileri gibi) butun kolonlarla ayni
    modelde olcer. d: egitim satirlari (hedefi dolu), yv: hedef, ham: taban
    modele girecek sayisal kolon adlari, adaylar: {ad: (n,) dizi}. Her aday
    kendi grubudur. Doner: ({ad: sonuc satiri}, bilgi)."""
    bas = time.time()
    sinir = float(sinir) if sinir else TESADUF
    bilgi = _birlikte_bilgi(sinir)
    ham = [k for k in dict.fromkeys(ham) if k in d.columns and pd.api.types.is_numeric_dtype(d[k])]
    bilgi["kolon"] = len(ham)
    if len(yv) < ABL_EN_AZ or yv.min() == yv.max():
        bilgi["neden"] = "eğitim satırı az ya da hedef tek değerli"
        return {}, bilgi
    motor = _Birlikte(_dizi(d, ham), yv, sinir, bilgi)
    parti = []
    for ad, x in adaylar.items():
        parti.append({"anahtar": (ad, ad), "onem": 0.0, "grup": (ad, ad), "agac": True,
                      "x": np.asarray(x, dtype=float)})
        bilgi["aday"] += 1
        if len(parti) >= BIRLIKTE_PARTI:
            motor.parti_isle(parti)
            parti = []
    motor.parti_isle(parti)
    sonuc = motor.bitir()
    bilgi["sure"] = int(time.time() - bas)
    return {ad: r for (ad, _a), r in sonuc.items()}, bilgi


def bir_ozeti(rs):
    """Bir donusumun kolon sonuclarindan ("bir") ozet: agac ("n" denenen, "kul"
    modelin kullandigi, "d" yeni bilgi veren, "g" birlikte, "t" tekrar, "td"
    degerleri de ayni tekrar, "e" son elemede dusen, "en" en yuksek dusus,
    "p") ve dogrusal ("ln" denenen, "ld" yeni bilgi veren, "le" oteki
    uretilenlerin ustune bir sey katmayan, "la" en yuksek C-value artisi,
    "lp", "ll" en yuksek uyum artisi, "llp")."""
    ag = [r for r in rs if r[3] is not None]
    dg = [r[6] for r in rs if len(r) > 6 and r[6]]
    oz = {"n": len(ag), "ln": len(dg)}
    # SAGLAMLIK: uretilmeyecek (kayan, yonu degisen, sizinti supheli) kolonlar ortak modele
    # girmez: "sk" sayilari, "sn" neden ("sz" sizinti, "k" kayma, "z" yon), "st" olculen kolon sayisi.
    tn = [r[7] for r in rs if len(r) > 7 and isinstance(r[7], dict)]
    engel = [t for t in tn if saglam_degil(t)]
    if tn:
        oz["st"] = len(tn)
    # YON (dil modeline sozle gider: anlamca beklenen yonle karsilastirir): yeni bilgi veren kolonlarin
    # yonu ("yn": 1 deger arttikca risk artiyor, -1 azaliyor, 0 kolonlar arasinda karisik) ve en dusuk tek yonluluk.
    yonlu = [r[7] for r in rs if len(r) > 7 and isinstance(r[7], dict) and r[7].get("yon")
             and (r[3] in ("d", "g") or (len(r) > 6 and r[6] and r[6]["k"] == "d"))]
    if yonlu:
        isaret = {t["yon"] for t in yonlu}
        oz["yn"] = isaret.pop() if len(isaret) == 1 else 0
        mn = [t["mono"] for t in yonlu if t.get("mono") is not None]
        if mn:
            oz["mn"] = min(mn)
    if engel:
        oz["sk"] = len(engel)
        oz["sn"] = "sz" if any(t.get("sz") for t in engel) else engel[0].get("kr")
    if ag:
        iyi = [r for r in ag if r[3] in ("d", "g")]
        en = max(iyi or ag, key=lambda r: (r[0] or 0.0))
        oz.update({"kul": sum(1 for r in ag if r[0] is not None and not (r[0] == 0.0 and r[1] == 1.0)),
                   "d": len(iyi), "g": 1 if any(r[3] == "g" for r in ag) else 0,
                   "t": sum(1 for r in ag if r[3] == "t"), "e": sum(1 for r in ag if r[3] == "e"),
                   "td": sum(1 for r in ag if r[3] == "t" and r[5]), "en": en[0], "p": en[1]})
    if dg:
        iyi = [x for x in dg if x["k"] == "d"]
        en = max(iyi or dg, key=lambda x: (x.get("l") or 0.0))
        oz.update({"ld": len(iyi), "le": sum(1 for x in dg if x["k"] == "e"),
                   "la": en.get("a"), "lp": en.get("p"), "ll": en.get("l"), "llp": en.get("lp")})
    return oz


def birlikte_olc(df, birimler, katki, tr, hedef, sinir=None, ilerleme=None, ek_kolonlar=(), setler=None,
                 donem=None, ayar=None):
    """Uretilen kolonlari BUTUN ham kolonlarla ayni modelde olcer: agac modeli
    (bkz. yukaridaki aciklama) ve dogrusal model (_DogrusalBirlikte). katki:
    katki_olc'un kayitlari; olcumu olan her donusume "bir" ozeti (bir_ozeti)
    ve birime "birlikte" damgasi yazilir. Tek sayisal kolonun donusumleri
    yalniz dogrusal modelde denenir (agac onlari kendisi bulur). Doner:
    (kolon sonuclari {birim id: {kod: {kolon adi: [agac dususu, sans
    ihtimali, iki katta da (1 / 0), agac durumu, tekrar ettigi kolon,
    degerleri de ayni (1 / 0), dogrusal kayit]}}}, bilgi {"kolon" ham kolon,
    "aday" (agacta denenen), "kullanilan", "degerli", "tekrar", "elenen",
    "parti", "tur", "taban_c", "son_c", "dog_aday", "dog_degerli",
    "dog_elenen", "dog_taban_c", "dog_son_c", "sure", "neden"}).
    Agac durumu: "d" yeni bilgi veriyor, "g" donusumun kolonlari birlikte,
    "y" vermiyor, "e" son elemede dustu, "t" tekrar. Dogrusal durum ("k"):
    "d" yeni bilgi veriyor, "e" oteki uretilenlerin ustune katmiyor, "y"
    vermiyor."""
    bas = time.time()
    sinir = float(sinir) if sinir else TESADUF
    bilgi = _birlikte_bilgi(sinir)
    sonuc = {}

    def bitir(neden=""):
        bilgi["neden"], bilgi["sure"] = neden, int(time.time() - bas)
        return sonuc, bilgi
    if not hedef_ikili_mi(df, hedef):
        return bitir("hedef iki sınıflı değil")
    df = ara_kolonlar(df, birimler)
    trm = pd.Series(tr, index=df.index).fillna(False).astype(bool)
    d = df.loc[trm]
    y = pd.to_numeric(d[hedef], errors="coerce")
    d = d.loc[y.notna()]
    yv = y.loc[d.index].to_numpy(dtype=float)
    if len(yv) < ABL_EN_AZ or yv.min() == yv.max():
        return bitir("eğitim satırı az ya da hedef tek değerli")
    # SAGLAMLIK icin oteki setlerin satirlari da uretilir (yalniz kolonun dagilimi; hedefleri kullanilmaz).
    # dd: egitim satirlari (hedefi dolu) + oteki setlerin satirlari; ogrenilen her sey yalniz egitimden.
    set_mask = {}
    for ad_, m_ in (setler or {}).items():
        if ad_ in SET_ADI and m_ is not None:
            mm = pd.Series(m_, index=df.index).fillna(False).astype(bool) & ~trm
            if int(mm.sum()) >= PSI_SATIR_EN_AZ:
                set_mask[ad_] = mm
    if set_mask:
        diger_m = pd.concat(list(set_mask.values()), axis=1).any(axis=1)
        dd = df.loc[pd.Series(df.index.isin(d.index), index=df.index) | diger_m]
        hep = pd.Series(dd.index.isin(d.index), index=dd.index)
        egt = hep.to_numpy(dtype=bool)
        set_yer = {ad_: mm.loc[dd.index].to_numpy(dtype=bool) for ad_, mm in set_mask.items()}
    else:
        dd, hep, egt, set_yer = d, pd.Series(True, index=d.index), None, {}
    donem_t = None
    if donem and donem in d.columns:
        try:
            donem_t = np.array(pd.factorize(d[donem], sort=True)[0], dtype=float)       # yazilabilir kopya
            donem_t[donem_t < 0] = np.nan
        except Exception as e:      # pylint: disable=broad-except
            print("02.2 sağlamlık: dönem kolonu okunamadı: %s" % str(e)[:120], flush=True)
            donem_t = None
    tani = {}                           # (birim id, ad) -> saglamlik tanisi
    ek_bilgi = {}                       # (birim id, ad) -> defter icin ozet, tanim, kaynaklar, formul
    bilgi["saglamlik"] = {"surum": SAGLAMLIK_SURUM, "setler": sorted(set_yer), "donem": 1 if donem_t is not None else 0,
                          "olculen": 0, "kayan": 0, "yon": 0, "sizinti": 0, "izle": 0}
    ham = []
    for b in birimler:
        if b["tur"] in ("kolon", "aile") and b.get("tip") == "sayisal":
            ham += [k for k in b["kolonlar"] if k in d.columns and pd.api.types.is_numeric_dtype(d[k])]
    ham += [k for k in ek_kolonlar if k in d.columns and pd.api.types.is_numeric_dtype(d[k]) and k != hedef]
    ham = list(dict.fromkeys(ham))
    bilgi["kolon"] = len(ham)
    motor = _Birlikte(_dizi(d, ham), yv, sinir, bilgi, True, True, ayar)
    if not motor.agac_ok and motor.dog is None:
        return bitir(bilgi.get("agac_neden") or bilgi.get("dog_neden") or "ağaç modeli kütüphanesi bu ortamda yok")
    if not motor.agac_ok and not bilgi.get("agac_neden"):
        bilgi["agac_neden"] = "ağaç modeli kütüphanesi bu ortamda yok"
    kolon_kodlari = {}  # (birim id, ad) -> [kod]
    olculecek = [b for b in birimler if ((katki or {}).get(b["id"]) or {}).get("kodlar")
                 and not ((katki or {}).get(b["id"]) or {}).get("hata")]
    olculecek.sort(key=lambda b: b.get("asama") or 3)
    parti, agac_say = [], 0
    for no, b in enumerate(olculecek):
        k = katki[b["id"]]
        try:
            gorulen = {}
            for c, m in k["kodlar"].items():
                if not isinstance(m, dict) or c not in (b.get("mumkun") or []):
                    continue
                agac = m.get("agac_yok") != "tek_kaynak"
                if not agac and motor.dog is None:
                    continue
                param = {c: {"segment": m["segment"]}} if c in ("segment", "grup_oran") and m.get("segment") else {}
                yeni, _kayit, _hata = uygula(dd, [b], {b["id"]: {"sec": [c], "param": param}}, hep, hedef)
                hedefli = {r_["ad"]: r_["kod_satiri"] for r_ in _kayit
                           if isinstance(r_.get("ogrenilen"), dict) and r_["ogrenilen"].get("hedef_kodlama")}
                kay_ = {r_["ad"]: r_ for r_ in _kayit}
                onem = float(m.get("agac") or 0.0) + 1e-6 * float(m.get("iv") or 0.0)
                for ad, sr in yeni.items():
                    anahtar = (b["id"], ad)
                    kolon_kodlari.setdefault(anahtar, []).append(c)
                    if ad in gorulen:
                        continue
                    gorulen[ad] = 1
                    xd = pd.to_numeric(sr, errors="coerce").to_numpy(dtype=float)
                    x = xd if egt is None else xd[egt]
                    try:
                        # DEFTER ICIN: adayin ozet istatistikleri (EGITIM satirlari), tanimi ve formulu.
                        # Uretilmeyen aday da deftere bu bilgilerle yazilir.
                        r_ = kay_.get(ad) or {}
                        ks_ = str(r_.get("kod_satiri") or "")
                        ek_bilgi[anahtar] = {
                            "oz": _defter_mod().ozet_cikar(pd.Series(x), False, "eğitim satırları"),
                            "ta": str(r_.get("aciklama") or "")[:400], "ky": list(r_.get("kaynaklar") or [])[:8],
                            "ks": ks_ if len(ks_) <= KOD_SATIRI_OZET else ks_[:KOD_SATIRI_OZET] + " … (kısaltıldı)"}
                    except Exception as e:      # pylint: disable=broad-except
                        print("02.2 aday özeti çıkarılamadı (%s): %s" % (ad, str(e)[:120]), flush=True)
                    try:
                        xu = None
                        if ad in hedefli and set_yer:
                            # Hedefe bakan donusum: kayma, egitim satirlarinin uretimdeki degeriyle olculur
                            su = kod_satiri_degeri(dd, hedefli[ad])
                            xu = None if su is None else (su.to_numpy(dtype=float) if egt is None
                                                          else su.to_numpy(dtype=float)[egt])
                        tani[anahtar] = saglamlik_tani(x, yv, {s_: xd[yer_] for s_, yer_ in set_yer.items()},
                                                       donem_t, bilgi.get("taban_c"), xu)
                    except Exception as e:      # pylint: disable=broad-except
                        print("02.2 sağlamlık ölçülemedi (%s): %s" % (ad, str(e)[:120]), flush=True)
                    if saglam_degil(tani.get(anahtar)):
                        # SAGLAM OLMAYAN KOLON ORTAK MODELE GIRMEZ: girerse saglam bir kolonun
                        # bilgisini ustlenir ve onu gereksiz gosterir (sizinti supheli kolon ise
                        # modeli tek basina aciklar, hicbir sey yeni bilgi veremez).
                        continue
                    parti.append({"anahtar": anahtar, "onem": onem, "grup": (b["id"], c), "agac": agac, "x": x})
                    if agac:
                        bilgi["aday"] += 1
                        agac_say += 1
        except Exception as e:      # pylint: disable=broad-except
            print("02.2 birlikte ölçüm, grup atlandı (%s): %s" % (b["id"], str(e)[:160]), flush=True)
        if agac_say >= BIRLIKTE_PARTI or len(parti) >= 3 * BIRLIKTE_PARTI:
            motor.parti_isle(parti)
            parti, agac_say = [], 0
        if ilerleme:
            ilerleme(no + 1, len(olculecek))
    motor.parti_isle(parti)
    son = motor.bitir()
    sg = bilgi["saglamlik"]
    for anahtar in set(son) | set(tani) | set(ek_bilgi):
        r = son.setdefault(anahtar, [None, None, None, None, None, 0, None])
        t = dict(tani.get(anahtar) or {}, **(motor.ek.get(anahtar) or {}))
        t.update(ek_bilgi.get(anahtar) or {})
        del r[7:]
        r.append(t or None)
        if tani.get(anahtar):
            sg["olculen"] += 1
            sg["kayan"] += 1 if (t.get("kr") == "k" and not t.get("sz")) else 0
            sg["yon"] += 1 if (t.get("kr") == "z" and not t.get("sz")) else 0
            sg["sizinti"] += 1 if t.get("sz") else 0
            sg["izle"] += 1 if (t.get("kr") == "i" and not t.get("sz")) else 0
    for (bid, ad), r in son.items():
        for c in kolon_kodlari.get((bid, ad)) or []:
            sonuc.setdefault(bid, {}).setdefault(c, {})[ad] = r
    imza = birlikte_imzasi(birimler, sinir)
    for b in birimler:
        k = (katki or {}).get(b["id"])
        if not isinstance(k, dict) or not k.get("kodlar"):
            continue
        k["birlikte"] = imza
        for c, m in k["kodlar"].items():
            if not isinstance(m, dict):
                continue
            rs = list(((sonuc.get(b["id"]) or {}).get(c) or {}).values())
            if not rs:
                m.pop("bir", None)
                continue
            m["bir"] = bir_ozeti(rs)
    return bitir()


def _sonuc_iyi(r):
    """Birlikte olcum satiri: kolon agacta ya da dogrusal modelde yeni bilgi veriyor ve saglam."""
    if saglam_degil(r[7] if len(r) > 7 and isinstance(r[7], dict) else None):
        return False
    return r[3] in ("d", "g") or bool(len(r) > 6 and r[6] and r[6]["k"] == "d")


def nesil_ebeveynleri(df, birimler, sonuc, katki, tr, hedef, kullanilan=()):
    """Sonraki neslin girdileri. sonuc: birlikte olcumun kolon sonuclari. Doner: (ebeveyn [{"ad", "ifade",
    "kaynaklar", "aciklama", "birim", "kod", "onem"}] (salt aritmetik, yeni bilgi veren, saglam; en cok
    KATMAN_EBEVEYN_EN_COK, en cok bilgi verenden baslayarak), taban {ad: seri} (yeni bilgi veren BUTUN
    kolonlar: sonraki neslin taban modeline girer))."""
    harita = {b["id"]: b for b in birimler}
    ebeveyn, taban = [], {}
    for bid, kodlar in (sonuc or {}).items():
        b = harita.get(bid)
        if not b:
            continue
        for c, ks in (kodlar or {}).items():
            iyi = {ad: r for ad, r in (ks or {}).items() if _sonuc_iyi(r) and ad not in taban}
            if not iyi:
                continue
            m = ((katki.get(bid) or {}).get("kodlar") or {}).get(c) or {}
            param = {c: {"segment": m["segment"]}} if c in ("segment", "grup_oran") and m.get("segment") else {}
            try:
                yeni, kayit, _h = uygula(df, [b], {bid: {"sec": [c], "param": param}}, tr, hedef)
            except Exception as e:      # pylint: disable=broad-except
                print("02.2 nesil: kolon yeniden üretilemedi (%s, %s): %s" % (bid, c, str(e)[:160]), flush=True)
                continue
            for r_ in kayit:
                ad = r_["ad"]
                if ad not in iyi:
                    continue
                taban[ad] = yeni[ad]
                satir = str(r_.get("kod_satiri") or "")
                if r_.get("ogrenilen") or ad in kullanilan or " = " not in satir:
                    continue                  # egitimden ogrenilen degeri olan kolon (risk puani, kume) girdi olmaz
                ifade = satir.split(" = ", 1)[1]
                if len(ifade) > KATMAN_IFADE_EN_COK:
                    continue
                r = iyi[ad]
                dg = (r[6] or {}) if len(r) > 6 else {}
                ebeveyn.append({"ad": ad, "ifade": ifade, "kaynaklar": list(r_["kaynaklar"]),
                                "aciklama": str(r_.get("aciklama") or ""), "birim": bid, "kod": c,
                                "onem": max(float(r[0] or 0.0), float(dg.get("a") or 0.0), float(dg.get("l") or 0.0))})
    ebeveyn.sort(key=lambda e: (-e["onem"], e["ad"]))
    return ebeveyn[:KATMAN_EBEVEYN_EN_COK], taban


def nesil_birimleri(df, birimler, ebeveyn, tr, hedef, segmentler, no, sinir=None, ek_kolonlar=()):
    """Ebeveyn kolonlardan `no`. neslin birimleri: (1) her ebeveyn icin tek kolonluk birim (kendi
    donusumleri), (2) ebeveynin baska bir kolonla / aileyle / ebeveynle cifti (modelin birlikte kullandigi
    ve taramanin buldugu ciftler; dort islem ve birlikte risk puani). df: ebeveyn kolonlari eklenmis tablo.
    Doner: (birimler, model_ciftleri bilgisi)."""
    ikili = hedef_ikili_mi(df, hedef)
    tekler = []
    for e in ebeveyn:
        b = {"id": "ara:" + e["ad"], "tur": "ara", "tip": "sayisal", "kolonlar": [e["ad"]], "ad": e["ad"],
             "ara": {e["ad"]: {"ifade": e["ifade"], "kaynaklar": list(e["kaynaklar"]), "aciklama": e["aciklama"]}},
             "katman": no, "bulan": "nesil", "asama": 3, "aciklama": e["aciklama"], "olcu": "", "istat": "",
             "ust": [e["birim"], e["kod"]]}
        b["ozet"] = _birim_ozeti(b, {e["ad"]: kolon_ozeti(df[e["ad"]])})
        b["mumkun"], b["imkansiz"] = uygunluk(b, ikili, ())
        tekler.append(b)
    tum = list(birimler) + tekler
    on, bilgi = model_ciftleri(df, tum, tr, hedef, KATMAN_CIFT, sinir, ek_kolonlar, KATMAN_CIFT, {b["id"] for b in tekler})
    on = [o for o in on if o.get("islem") not in ("coklu", "grup")]
    # RASTGELE DENEME: modelin ve taramanin SECMEDIGI ciftlerden rastgele bir kismi da denenir (sabit
    # tohum: ayni veriyle ayni ciftler). Secime guvenmeyen kesif: secimin kacirdigi bir etki varsa burada
    # yakalanir; olcum yine ayni olcumdur, yeni bilgi vermeyen elenir.
    rs = np.random.RandomState(100 + int(no))
    havuz = [b for b in tum if b["tur"] in ("kolon", "aile", "ara") and b.get("tip") == "sayisal"]
    var_ = {frozenset((o.get("a"), o.get("b"))) for o in on}
    rastgele = set()
    for _ in range(KATMAN_RASTGELE * 6):
        if len(rastgele) >= KATMAN_RASTGELE or not tekler or len(havuz) < 2:
            break
        a, c = tekler[rs.randint(len(tekler))], havuz[rs.randint(len(havuz))]
        cift = frozenset((a["id"], c["id"]))
        if a is c or cift in var_ or cift in rastgele:
            continue
        rastgele.add(cift)
        for islem in ARASI_MODEL_ISLEMLER:
            on.append({"islem": islem, "a": a["id"], "b": c["id"], "ciftler": [],
                       "gerekce": "Rastgele deneme (%d. nesil): modelin ve taramanın seçmediği bir çift." % no})
    bilgi["rastgele"] = len(rastgele)
    ciftler = model_birimleri(tum, on, segmentler)
    for b in ciftler:
        if frozenset(b.get("kaynak_birimler") or []) in rastgele:
            b["rastgele"] = 1
    tanim = {b["kolonlar"][0]: b["ara"][b["kolonlar"][0]] for b in tekler}
    for b in tum:                              # onceki nesillerin ara kolonlari da (3. nesilde)
        for ad, t in (b.get("ara") or {}).items():
            tanim.setdefault(ad, t)
    for b in ciftler:
        b["ara"] = {k: tanim[k] for k in b["kolonlar"] if k in tanim}
        b["katman"], b["bulan"] = no, "nesil"
    return tekler + ciftler, bilgi


def nesilleri_uret(df, birimler, katki, sonuc, tr, hedef, model_turu, segmentler=(), sinir=None, ek_kolonlar=(),
                   setler=None, donem=None, ilerleme=None, ayar=None):
    """2. ve sonraki nesiller (bkz. yukaridaki aciklama). sonuc: 1. neslin birlikte olcum sonuclari
    (yeni nesillerin sonuclari icine eklenir); katki: olcum kayitlari (yeni birimlerinki eklenir). Doner:
    (yeni birimler, nesil bilgileri [{"no", "ebeveyn", "grup", "aday", "degerli", "dog_aday",
    "dog_degerli", "taban_c", "son_c", "dog_taban_c", "dog_son_c", "sure"}])."""
    yeni_birimler, nesiller, kullanilan, taban_ad = [], [], set(), []
    tr = pd.Series(tr, index=df.index).fillna(False).astype(bool)
    tum = [b for b in birimler if not b.get("katman")]
    ham = [k for b in tum if b["tur"] in ("kolon", "aile") and b.get("tip") == "sayisal" for k in b["kolonlar"]]
    df2, kaynak_sonuc = df, sonuc
    for no in range(2, KATMAN_EN_COK + 1):
        bas = time.time()
        ebeveyn, taban = nesil_ebeveynleri(df2, tum, kaynak_sonuc, katki, tr, hedef, kullanilan)
        if not ebeveyn:
            break
        ekle = {ad: sr for ad, sr in taban.items() if ad not in df2.columns}
        if ekle:
            df2 = pd.concat([df2, pd.DataFrame(ekle, index=df2.index)], axis=1)
        taban_ad += [a for a in taban if a not in taban_ad]
        kullanilan.update(e["ad"] for e in ebeveyn)
        if ilerleme:
            ilerleme(no, "cift")
        yeni, mb_ = nesil_birimleri(df2, tum, ebeveyn, tr, hedef, segmentler, no, sinir, ek_kolonlar)
        if not yeni:
            break
        if ilerleme:
            ilerleme(no, "olcum")
        katki.update(katki_olc(df2, yeni, tr, hedef, model_turu, (), katki, None, sinir))
        # (Ust nesilde model ayari yeniden aranmaz: 1. nesilde secilen ayar kullanilir.)
        s2, b2 = birlikte_olc(df2, yeni, katki, tr, hedef, sinir, None, list(ek_kolonlar) + ham + taban_ad, setler, donem,
                              ayar)
        rast_id = {b["id"] for b in yeni if b.get("rastgele")}
        sonuc.update(s2)
        nesiller.append({"no": no, "ebeveyn": len(ebeveyn), "grup": len(yeni), "aday": b2.get("aday"),
                         "degerli": b2.get("degerli"), "dog_aday": b2.get("dog_aday"),
                         "dog_degerli": b2.get("dog_degerli"), "taban_c": b2.get("taban_c"), "son_c": b2.get("son_c"),
                         "dog_taban_c": b2.get("dog_taban_c"), "dog_son_c": b2.get("dog_son_c"),
                         "neden": b2.get("neden") or "", "sure": int(time.time() - bas),
                         # Rastgele denenen cift sayisi ve onlardan yeni bilgi veren kolon sayisi
                         "rastgele": int(mb_.get("rastgele") or 0),
                         "rastgele_degerli": sum(1 for bid_, kk_ in s2.items() if bid_ in rast_id
                                                 for ks_ in kk_.values() for r_ in ks_.values() if _sonuc_iyi(r_))})
        yeni_birimler += yeni
        tum += yeni
        kaynak_sonuc = s2
        if not ((b2.get("degerli") or 0) + (b2.get("dog_degerli") or 0)):
            break
        kazanc = max((b2.get("son_c") or 0.0) - (b2.get("taban_c") or 0.0),
                     (b2.get("dog_son_c") or 0.0) - (b2.get("dog_taban_c") or 0.0))
        nesiller[-1]["kazanc"] = round(kazanc, 4)
        if kazanc < KATMAN_KAZANC:
            break                         # kazanc cok kucuk: bir nesil daha denemeye degmez
    return yeni_birimler, nesiller


# Kolon satirinin "ek" alanina yazilan saglamlik ve ek sinama alanlari (bkz. saglamlik_tani, _Birlikte)
# "oz" ozet istatistikleri (egitim satirlari), "ta" kodun tanimi, "ky" kaynak kolonlar, "ks" formul (kod satiri):
# degisken defterine, uretilmeyen adaylar icin de yazilir.
TANI_ALANLARI = ("c", "yon", "mono", "psi", "pss", "ce", "cg", "kr", "sz", "as", "at", "ok", "yk", "kb", "kt", "ao", "ab", "en", "ev",
                 "oz", "ta", "ky", "ks")


def birlikte_kolonlara_yaz(kolonlar, sonuc, katki=None):
    """Kolon bazindaki olcum satirlarina ({birim id: {kod: [[ad, iv, artis,
    iliski, uyum, ek], ...]}}) birlikte olcumun sonucunu yazar: ek["bd"]
    dusus, "bp" sans ihtimali, "bi" iki katta da, "bk" durum, "bt" tekrar
    ettigi kolon. Sonucu olmayan satirdan eski birlikte alanlari silinir."""
    for bid, kodlar in (kolonlar or {}).items():
        for c, satirlar in (kodlar or {}).items():
            rs = ((sonuc or {}).get(bid) or {}).get(c) or {}
            for r in satirlar or []:
                if len(r) < 6 or not isinstance(r[5], dict):
                    continue
                for alan in ("bd", "bp", "bi", "bk", "bt", "btd", "lk", "la", "lp", "ll", "llp") + TANI_ALANLARI:
                    r[5].pop(alan, None)
                v = rs.get(r[0])
                if v and len(v) > 7 and isinstance(v[7], dict):       # saglamlik ve ek sinamalar
                    for alan in TANI_ALANLARI:
                        if v[7].get(alan) is not None:
                            r[5][alan] = v[7][alan]
                if v and len(v) > 6 and v[6]:        # dogrusal modelde birlikte olcum
                    r[5]["lk"] = v[6]["k"]
                    for alan, kaynak in (("la", "a"), ("lp", "p"), ("ll", "l"), ("llp", "lp")):
                        if v[6].get(kaynak) is not None:
                            r[5][alan] = v[6][kaynak]
                if v and v[3] is not None:
                    r[5]["bk"] = v[3]
                    if v[0] is not None:
                        r[5]["bd"], r[5]["bp"], r[5]["bi"] = v[0], v[1], v[2]
                    if v[4]:
                        r[5]["bt"] = v[4]
                    if len(v) > 5 and v[5]:
                        r[5]["btd"] = 1
            # Ozetteki degerli kolon sayilari (kartta "N kolonun M tanesi degerli") yeni karara gore
            m = (((katki or {}).get(bid) or {}).get("kodlar") or {}).get(c)
            if isinstance(m, dict) and satirlar:
                m["degerli"] = sum(1 for r in satirlar if kolon_degerli(r))
                m["ag_degerli"] = sum(1 for r in satirlar if kolon_agac(r))
                m["dog_degerli"] = sum(1 for r in satirlar if kolon_dogrusal(r))
    return kolonlar


def _iv_yaz(v):
    return "-" if v is None else ("%.3f" % v).replace(".", ",")


def _artis_yaz(v):
    if v is None:
        return "-"
    return ("+" if (v >= 0 or abs(v) < 0.0005) else "eksi ") + ("%.3f" % abs(v)).replace(".", ",")


def _yuzde_yaz(p):
    """Sans ihtimali: yuzde, kisa (or. %3,2; %0,1'den az)."""
    if p is None:
        return "-"
    y = float(p) * 100.0
    if y < 0.1:
        return "%0,1'den az"
    return "%" + (("%.1f" % y) if y < 10 else ("%.0f" % y)).replace(".", ",")


DUZEY_ADI = {"belirgin": "belirgin artış", "sans": "artış şans payı içinde", "kucuk": "artış var ama çok küçük",
             "yok": "artış yok", "olculmez": "ölçülmez", "olculemedi": "ölçülemedi"}
AGAC_YOK_ADI = {"tek_kaynak": "tek kolonun dönüşümü: ağaç aynı bölmeleri ham kolonla kurar",
                "kutuphane": "ağaç modeli kütüphanesi bu ortamda yok", "az_satir": "eğitim satırı az",
                "cok_kaynak": "kaynak kolon sayısı çok", "hata": "model kurulamadı"}


def _duzey(artis, p_, iki, sinir, esik=None):
    """Bir modeldeki artisin duzeyi (kod hesaplar; dil modeline ve karta bu gider)."""
    if artis is None:
        return "olculemedi"
    p_ = 1.0 if p_ is None else p_
    if artis >= (ABL_ARTIS if esik is None else esik):
        return "belirgin" if (p_ < sinir and iki is not False) else "sans"
    return "kucuk" if (artis > 0 and p_ < sinir and iki is not False) else "yok"


def model_duzeyleri(m, sinir=None):
    """(dogrusal duzeyi, agac duzeyi). Agacta: donusumun kolonlari birlikte."""
    sn = _sn(sinir, m)
    if not m:
        return "olculemedi", "olculemedi"
    dz = _duzey(m.get("uyum"), m.get("uyum_p"), m.get("uyum_iki"), sn) if m.get("uyum_p") is not None \
        else ("olculemedi" if m.get("uyum") is None else ("belirgin" if m["uyum"] >= UYUM_ARTIS else "yok"))
    if dz != "belirgin" and m.get("uyum_ll") is not None:
        # Uyum (log-loss) duzeyi: C-value duzeyinden iyiyse o gecerli.
        lz = _duzey(m["uyum_ll"], m.get("uyum_ll_p"), m.get("uyum_ll_iki"), sn, LL_ARTIS)
        sira = ("belirgin", "sans", "kucuk", "yok", "olculemedi")
        if sira.index(lz) < sira.index(dz):
            dz = lz
    if m.get("agac") is None:
        az = "olculmez" if m.get("agac_yok") == "tek_kaynak" else "olculemedi"
    else:
        az = _duzey(m.get("agac"), m.get("agac_p"), m.get("agac_iki"), sn)
    return dz, az


def katki_satiri(c, m):
    """Bir kodun olcumu tek cumle (sayilarla; kodun hesabi)."""
    par = []
    if m.get("uyum") is not None:
        par.append("doğrusal modelde C-value artışı %s%s" % (
            _artis_yaz(m["uyum"]), (" (şans ihtimali %s)" % _yuzde_yaz(m["uyum_p"])) if m.get("uyum_p") is not None else ""))
    if m.get("agac") is not None:
        par.append("ağaç modelinde C-value artışı %s (şans ihtimali %s)" % (_artis_yaz(m["agac"]), _yuzde_yaz(m.get("agac_p"))))
    elif m.get("agac_yok"):
        par.append("ağaç modelinde %s" % ("ölçülmez" if m["agac_yok"] == "tek_kaynak" else "ölçülemedi"))
    par.append("en iyi kolonun IV'si %s" % _iv_yaz(m.get("iv")))
    if m.get("artis") is not None:
        par.append("kaynağa göre %s" % _artis_yaz(m["artis"]))
    if m.get("iliski") is not None:
        par.append("kaynakla sıra ilişkisi %s" % ("%.2f" % m["iliski"]).replace(".", ","))
    bir = m.get("bir") or {}
    if bir.get("ln"):
        par.append("bütün kolonlarla aynı doğrusal modelde %s kolonun %s tanesi yeni bilgi veriyor" % (bir["ln"], bir.get("ld") or 0))
    if bir.get("n"):
        par.append("bütün kolonlarla aynı ağaç modelinde %s kolonun %s tanesi yeni bilgi veriyor" % (bir["n"], bir.get("d") or 0))
    return "%s: %s" % (KATALOG_HARITA[c]["ad"], ", ".join(par))


def katki_metni(k, b=None, model_turu="hepsi"):
    """Dil modeline giden olcum ozeti: her olculen donusum icin KODUN KARARI
    ve olcumun DUZEYLERI (sozle). Sayi verilmez: dil modeli sayi yazmasin,
    hesap yapmasin; sayilar kartta kodun olcumunden gosterilir."""
    if not k:
        return ""
    kk = kod_kararlari(b, k, model_turu) if b else {}
    par = []
    for c, m in (k.get("kodlar") or {}).items():
        dz, az = model_duzeyleri(m, k.get("sinir"))
        ek = []
        if m.get("iliski") is not None and m["iliski"] >= KATKI_ILISKI:
            ek.append("kaynakla aynı sıra")
        if m.get("artis") is not None:
            ek.append("IV kaynaktan %s" % ("yüksek" if m["artis"] >= KATKI_ARTIS else "yüksek değil"))
        if (m.get("bos") or 0) >= 0.5:
            ek.append("üretilen kolonun yarıdan çoğu boş")
        if m.get("benzer"):
            ek.append("%s ile aynı sıra" % "/".join(sorted(m["benzer"])))
        bd, ld = birlikte_durumu(m), dogrusal_birlikte_durumu(m)
        br_ = m.get("bir") or {}
        if br_.get("yn") is not None:
            ek.append("YÖN: " + ("değer arttıkça risk artıyor" if br_["yn"] > 0 else "değer arttıkça risk azalıyor"
                                 if br_["yn"] < 0 else "kolonlarında yön karışık")
                      + ("" if br_.get("mn") is None else (" (tek yönlü)" if br_["mn"] >= YON_TEK else " (dalgalı)")))
        if br_.get("sk"):
            ek.append("%s üretilen kolonu sağlam değil: %s" % (
                "bütün" if br_.get("sk") == br_.get("st") else "bazı",
                saglamlik_nedeni({"sz": 1} if br_.get("sn") == "sz" else {"kr": br_.get("sn")})))
        if ld:
            ek.append("bütün kolonlarla aynı doğrusal modelde " + DOGRUSAL_BIRLIKTE_ADI[ld])
        if bd:
            ek.append("bütün kolonlarla aynı ağaç modelinde " + BIRLIKTE_ADI["g" if bd == "d" and m["bir"].get("g") else bd])
        par.append("%s: KOD %s; doğrusal modelde %s; ağaç modelinde %s%s%s" % (
            c, "ÜRET" if (kk.get(c) or {}).get("k") else "ÜRETME", DUZEY_ADI[dz], DUZEY_ADI[az],
            (" (%s)" % AGAC_YOK_ADI.get(m.get("agac_yok"), "")) if az in ("olculmez", "olculemedi") and m.get("agac_yok") else "",
            ("; " + "; ".join(ek)) if ek else ""))
    for c, n_ in (k.get("olculmeyen") or {}).items():
        par.append("%s: ölçülemedi (%s)" % (c, str(n_)[:60]))
    return " || ".join(par)


def kod_kararlari(b, k, model_turu="hepsi"):
    """KODUN KARARI, birimde mumkun her donusum icin: {kod: {"k": 1 (Üret) /
    0 (Üretme), "n": kisa neden, "d": dogrusal duzeyi, "a": agac duzeyi}}.
    Karar kural_onerisi'nin secimidir (olcum varsa olcume gore: modelde
    belirgin artis; ayni bilgiyi tasiyanlardan biri). Neden cumlesi sayisizdir:
    sayilar kartta olcum sutununda durur."""
    oner = kural_onerisi(b, model_turu, k)
    sec = list(oner.get("sec") or [])
    kod = (k or {}).get("kodlar") or {}
    olcm = (k or {}).get("olculmeyen") or {}
    sn = _sn(None, k)
    cikti = {}
    for c in model_mumkun(b, model_turu):
        m = kod.get(c)
        uret = c in sec
        if m is None:
            if c in _PARAMLI:
                n_ = "Değer ister (eşik ya da aralık); iş kuralından gelir, ölçülmez."
            elif c in olcm:
                n_ = "Ölçülemedi: %s." % str(olcm[c]).rstrip(".")
            elif (k or {}).get("hata"):
                n_ = "Ölçüm bu grupta hata verdi; karar ölçümsüz, veriye bakan kuraldan."
            elif not kod:
                n_ = (oner.get("gerekce") or "Ölçüm yok; veriye bakan kuralla önerildi.") if uret \
                    else "Ölçüm yok; kural bu grupta önermiyor."
            else:
                n_ = "Ölçülmedi."
            cikti[c] = {"k": 1 if uret else 0, "n": n_, "d": "olculemedi", "a": "olculemedi", "b": None, "l": None}
            continue
        dz, az = model_duzeyleri(m, sn)
        deger = katki_degerli(m, sn)
        bdur, ldur = birlikte_durumu(m), dogrusal_birlikte_durumu(m)
        birlikte = bool(bdur or ldur)
        # Hangi modelde degerli: birlikte olcum varsa o, yoksa kendi kaynaklarina gore olcum.
        dog_ok = (ldur == "d") if ldur else (dz == "belirgin" or uyum_degerli(m, sn))
        ag_ok = (bdur == "d") if bdur else (az == "belirgin")
        kendi = dz == "belirgin" or az == "belirgin"
        if uret:
            if not model_olculdu(m):
                n_ = "Modelde ölçülemedi; IV kaynağa göre belirgin arttığı için önerildi."
            elif birlikte:
                nerede = ("doğrusal modelde ve ağaç modelinde" if dog_ok and ag_ok else
                          "doğrusal modelde" if dog_ok else "ağaç modelinde" if ag_ok else "")
                if nerede:
                    n_ = "Bütün kolonlarla kurulan %s yeni bilgi veriyor." % nerede
                    if not kendi:
                        n_ += " Kendi kaynak kolonlarına göre artış belirgin değildi; başka kolonlarla birlikte değerli."
                    elif dog_ok and not ag_ok:
                        n_ += (" Ağaç bu dönüşümü kendisi bulur." if az == "olculmez"
                               else " Ağaç modelinde yeni bilgi vermiyor.")
                    elif ag_ok and not dog_ok and ldur:
                        n_ += " Doğrusal modelde yeni bilgi vermiyor."
                else:
                    n_ = "Ölçüm yeni bilgi göstermiyor; veriye bakan kuralla önerildi."
            elif dz == "belirgin" and az == "belirgin":
                n_ = "İki model türünde de belirgin artış var."
            elif dz == "belirgin":
                n_ = "Doğrusal modelde belirgin artış var" + (
                    "; ağaç bu dönüşümü kendisi bulur." if az == "olculmez" else "; ağaç modelinde yok.")
            else:
                n_ = "Ağaç modelinde belirgin artış var; doğrusal modelde yok."
                if m.get("ag_birlikte") and (m.get("kolon_sayisi") or 0) > 1:
                    n_ = "Kolonlar tek tek değil, birlikte ağaç modelinde belirgin artış getiriyor."
            if bdur == "d" and (m.get("bir") or {}).get("g"):
                n_ += " Kolonlar tek tek değil, birlikte değerli."
            ks, dg = m.get("kolon_sayisi") or 0, m.get("degerli") or 0
            if ks > 1 and 0 < dg < ks:
                n_ += " %d kolonun %d tanesi değerli; kalanı üretilmez." % (ks, dg)
            if (m.get("bir") or {}).get("sk"):
                n_ += " %d kolon sağlam değil (%s); üretilmez." % (m["bir"]["sk"], saglamlik_nedeni(
                    {"sz": 1} if m["bir"]["sn"] == "sz" else {"kr": m["bir"]["sn"]}))
        elif deger:
            ust = [x for x in (m.get("benzer") or {}) if x in sec]
            kesin = [u for alt, u, _n in TEKRAR_KESIN if alt == c and u in sec]
            if kesin:
                n_ = "«%s» aynı kolonları da üretiyor; tekrar olur." % KATALOG_HARITA[kesin[0]]["ad"]
            elif ust:
                n_ = "«%s» ile aynı sırayı veriyor; o üretiliyor, tekrar olur." % KATALOG_HARITA[ust[0]]["ad"]
            else:
                n_ = "Artış var ama seçili başka bir dönüşümle aynı bilgi."
        elif not model_olculdu(m):
            n_ = "Modelde ölçülemedi; IV kaynağa göre belirgin artmıyor."
        elif (m.get("bir") or {}).get("sk") and (m["bir"].get("sk") == m["bir"].get("st") or not birlikte):
            n_ = "Üretilen kolon %s; ortak modele alınmadı, üretilmez." % (
                saglamlik_nedeni({"sz": 1} if m["bir"]["sn"] == "sz" else {"kr": m["bir"]["sn"]}))
        elif bdur == "t" and ldur in (None, "y", "e"):
            n_ = "Üretilen başka bir kolonla aynı sırayı veriyor; tekrar olur."
        elif birlikte and (bdur == "e" or ldur == "e"):
            n_ = ("Tek başına bilgi veriyor; ama bütün üretilenler aynı modele girince öteki kolonlar aynı bilgiyi "
                  "veriyor, bu gerekmiyor.")
        elif birlikte and kendi:
            n_ = ("Kendi kaynak kolonlarına göre artış var; ama bütün kolonlarla kurulan modelde yeni bilgi "
                  "vermiyor (başka kolonlar aynı bilgiyi taşıyor).")
        elif birlikte:
            n_ = "Ne kendi kaynak kolonlarına göre ne de bütün kolonlarla kurulan modelde yeni bilgi veriyor."
        elif "sans" in (dz, az):
            n_ = "Artış görünüyor ama şans payı içinde."
        elif "kucuk" in (dz, az):
            n_ = "Artış var ama çok küçük."
        elif az == "olculmez":
            n_ = "Doğrusal modelde artış yok; ağaç bu dönüşümü kendisi bulur."
        else:
            n_ = "İki model türünde de artış yok."
        cikti[c] = {"k": 1 if uret else 0, "n": n_, "d": dz, "a": az, "b": bdur, "l": ldur}
    return cikti


def birlikte_durumu(m):
    """Donusumun birlikte olcumdeki durumu: "d" en az bir kolonu (ya da
    kolonlari birlikte) butun kolonlarla ayni modelde yeni bilgi veriyor;
    "t" kolonlarinin hepsi uretilen baska kolonlarin tekrari; "e" son
    elemede dustu; "y" yeni bilgi vermiyor; None olculmedi."""
    bir = (m or {}).get("bir") or {}
    if not bir.get("n"):
        return None
    if bir.get("d"):
        return "d"
    if bir.get("t") == bir["n"]:
        return "t"
    return "e" if bir.get("e") else "y"


DOGRUSAL_BIRLIKTE_ADI = {"d": "yeni bilgi veriyor", "y": "yeni bilgi vermiyor",
                         "e": "öteki üretilen kolonlar aynı bilgiyi veriyor"}


def dogrusal_birlikte_durumu(m):
    """Donusumun DOGRUSAL modeldeki birlikte olcumu: "d" en az bir kolonu
    butun kolonlarla kurulan dogrusal modelin ustune bilgi katiyor; "e"
    katiyordu ama once eklenen uretilmis kolonlar ayni bilgiyi veriyor; "y"
    katmiyor; None olculmedi."""
    bir = (m or {}).get("bir") or {}
    if not bir.get("ln"):
        return None
    if bir.get("ld"):
        return "d"
    return "e" if bir.get("le") else "y"


DM_GEREKCE_EN_AZ = 15       # koddan ayrilan kararin "sonuc" cumlesi en az bu kadar harf


def dm_denetle(o, b, k, model_turu="hepsi"):
    """DIL MODELININ KARARLARINI KODUN KARARIYLA KARSILASTIRIR (her donusum):
      - Kodun «Üret» dedigi donusum icin dil modeli KAYIT YAZMADIYSA bu
        «Üretme» sayilmaz: karar yazilmamistir ("yazmadi"), kodun onerisi
        gecerlidir.
      - Dil modeli KODDAN AYRILDIYSA (kod Üret, o Üretme; ya da tersi) ama
        nedenini yazmadiysa ("sonuc" bos, cok kisa ya da olcum sayisi
        yazdigi icin gizlenmis) karar KABUL EDILMEZ ("gecersiz", istedigi
        "istenen"de kalir), kodun onerisi gecerlidir.
    Secili gelen (sec) buna gore yeniden kurulur: gecerli dil modeli karari,
    yoksa kodun karari. Yalniz dil modelinin her donusum icin karar verdigi
    onerilerde ("dm") calisir; tekrar calistirilinca sonuc degismez."""
    if not isinstance(o, dict) or o.get("dm") is None or o.get("kaynak") not in (None, "dil modeli"):
        return o
    kk = kod_kararlari(b, k, model_turu)
    dm = {c: dict(r) for c, r in (o.get("dm") or {}).items() if isinstance(r, dict)}
    kod_olcum = (k or {}).get("kodlar") or {}
    sec, param = [], dict(o.get("param") or {})
    for c in model_mumkun(b, model_turu):
        kod_uret = bool((kk.get(c) or {}).get("k"))
        r = dm.get(c)
        if r is None:
            if kod_uret:
                dm[c] = r = {"karar": "uret", "anlam": "", "sonuc": "", "sayi": False, "yazmadi": True}
        elif r.get("yazmadi"):
            r["karar"] = "uret" if kod_uret else "uretme"
        else:
            istenen = r.get("istenen") or r.get("karar")
            ayri = (istenen == "uret") != kod_uret
            gerekce = len(re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü]", str(r.get("sonuc") or ""))) >= DM_GEREKCE_EN_AZ
            if r.get("dustu"):
                pass                     # degeri gecersiz oldugu icin uretilemiyor; karar "uretme"
            elif ayri and not gerekce:
                r["gecersiz"], r["istenen"] = True, istenen
                r["karar"] = "uret" if kod_uret else "uretme"
            else:
                r.pop("gecersiz", None)
                r.pop("istenen", None)
                r["karar"] = istenen
        if r is not None and r.get("karar") == "uret":
            if c in ("segment", "grup_oran") and c not in param:
                sg = (kod_olcum.get(c) or {}).get("segment")
                if not sg:
                    continue             # segment kolonu bilinmiyor: uretilemez
                param[c] = {"segment": sg}
            if c in _PARAMLI and c not in param:
                continue                 # deger yok: uretilemez
            sec.append(c)
    return dict(o, dm=dm, sec=sec, param={c: v for c, v in param.items() if c in sec},
                haric={c: v for c, v in (o.get("haric") or {}).items() if c in sec})


_DM_SAYI = re.compile(r"(?<![\w.,])\d+[.,]\d+|%\s?\d|\d\s?%")


def dm_metin_temiz(metin):
    """Dil modelinin gerekcesinde olcum sayisi (ondalik sayi ya da yuzde)
    varsa metin gosterilmez: sayilar yalniz kodun olcumunden gelir. Doner:
    (metin ya da "", sayi yazdi mi)."""
    t = str(metin or "").strip()
    if t and _DM_SAYI.search(t):
        return "", True
    return t, False


def _sn(v, m=None):
    """Sans ihtimali siniri: verilen, yoksa olcumun damgasi, yoksa TESADUF."""
    return float(v or (m or {}).get("sinir") or TESADUF)


def uyum_degerli(m, sinir=None):
    """Dogrusal modelde belirgin artis: kaynaklariyla birlikte C-value artisi
    en az ABL_ARTIS ve sans eseri olma ihtimali sinirin altinda. Eski
    olcumde (sans ihtimali yok) yalniz artis."""
    if m and (m.get("bir") or {}).get("ln"):
        return (m["bir"].get("ld") or 0) > 0      # birlikte olcum: butun kolonlarla ayni dogrusal modelde
    if not m or m.get("uyum") is None:
        return False
    if m.get("uyum_p") is None:
        return m["uyum"] >= UYUM_ARTIS
    sn = _sn(sinir, m)
    if m["uyum"] >= ABL_ARTIS and m["uyum_p"] < sn and m.get("uyum_iki") is not False:
        return True
    # Uyum (log-loss): sirayi koruyan donusumlerde C-value artmaz, bicim duzelir.
    return m.get("uyum_ll") is not None and m["uyum_ll"] >= LL_ARTIS \
        and (m.get("uyum_ll_p") if m.get("uyum_ll_p") is not None else 1.0) < sn and m.get("uyum_ll_iki") is not False


def agac_degerli(m, sinir=None):
    """Agac modelinde yeni bilgi. BIRLIKTE OLCUM yapildiysa ("bir"): butun
    kolonlarla ayni modelde en az bir kolonu (ya da kolonlari birlikte) yeni
    bilgi veriyor. Yapilmadiysa: donusumun kolonlari kendi kaynaklarina
    eklenince belirgin artis."""
    if m and (m.get("bir") or {}).get("n"):
        return (m["bir"].get("d") or 0) > 0
    return bool(m) and m.get("agac") is not None and m["agac"] >= ABL_ARTIS and m.get("agac_iki") is not False \
        and (m.get("agac_p") if m.get("agac_p") is not None else 1.0) < _sn(sinir, m)


def model_olculdu(m):
    """Donusum en az bir model turunde (dogrusal ya da agac) olculdu mu."""
    return bool(m) and (m.get("uyum_p") is not None or m.get("agac") is not None
                        or bool((m.get("bir") or {}).get("n")) or bool((m.get("bir") or {}).get("ln")))


def _ek(r):
    return r[5] if len(r) > 5 and isinstance(r[5], dict) else None


def kolon_dogrusal(r, sinir=None):
    """Kolon satiri dogrusal modelde degerli mi."""
    ek = _ek(r)
    if ek is not None and ek.get("lk") is not None:
        # BIRLIKTE OLCUM yapildiysa dogrusal karar odur: kolon, butun ham kolonlarla kurulan
        # dogrusal modelin (ve kendinden once eklenen uretilmis kolonlarin) ustune bilgi katiyor mu.
        return ek["lk"] == "d"
    uyum = r[4] if len(r) > 4 else None
    if uyum is None:
        return False
    if ek is None or ek.get("dp") is None:
        return uyum >= UYUM_ARTIS
    sn = float(sinir or ek.get("sn") or TESADUF)
    if uyum >= ABL_ARTIS and ek.get("di") != 0 and ek["dp"] < sn:
        return True
    return ek.get("dl") is not None and ek["dl"] >= LL_ARTIS and ek.get("dli") != 0 \
        and (ek.get("dlp") if ek.get("dlp") is not None else 1.0) < sn


def kolon_agac(r, sinir=None):
    """Kolon satiri agac modelinde tek basina degerli mi (karistirilinca
    C-value belirgin dusuyor)."""
    ek = _ek(r) or {}
    if ek.get("bk") is not None:
        # BIRLIKTE OLCUM yapildiysa agac karari odur: kolon butun kolonlarla ayni modelde
        # yeni bilgi veriyor mu ("d"), donusumun kolonlari birlikte veriyor mu ("g").
        return ek["bk"] in ("d", "g")
    return ek.get("ag") is not None and ek["ag"] >= ABL_ARTIS and ek.get("ai") != 0 \
        and (ek.get("ap") if ek.get("ap") is not None else 1.0) < float(sinir or ek.get("sn") or TESADUF)


def kolon_degerli(r, sinir=None):
    """Kolon bazinda olcum satiri ([ad, iv, artis, iliski, uyum, ek]) yeni
    bilgi tasiyor mu: dogrusal modelde ya da agac modelinin artiginda
    belirgin artis. Modelde olculduyse karar yalniz buna gore; olculemediyse
    (ek yok: eski kayit, az satir) IV kuralina gore."""
    ek = _ek(r)
    if ek is not None and ek.get("bk") == "t" and ek.get("btd"):
        return False                 # uretilen baska bir kolonun tekrari (sirasi da degerleri de ayni)
    if ek is not None and saglam_degil(ek):
        return False                 # dagilimi kayiyor, yonu degisiyor ya da sizinti suphesi
    if kolon_dogrusal(r, sinir) or kolon_agac(r, sinir):
        return True
    if ek is not None and ek.get("at") and ek.get("bk") is None:
        return True
    if ek is not None and (ek.get("dp") is not None or ek.get("ag") is not None or ek.get("bk") is not None
                           or ek.get("lk") is not None):
        return False
    _ad, iv, artis, iliski, uyum = (list(r) + [None] * 5)[:5]
    if iv is None:
        return False
    if iliski is not None and iliski >= KATKI_ILISKI:
        return False
    if artis is None:
        return iv >= KATKI_ARTIS
    return artis >= KATKI_ARTIS


def haric_hesapla(sec, kolonlar):
    """Secili donusumlerde deger tasimayan kolonlar: {kod: [kolon adi]}.
    kolonlar: {kod: [[ad, iv, artis, iliski, uyum], ...]}. Bir donusumde hic
    degerli kolon yoksa (anlamdan secilmis olabilir) kolonlarin hepsi kalir."""
    cikti = {}
    for c in sec or []:
        satirlar = (kolonlar or {}).get(c) or []
        degersiz = [r[0] for r in satirlar if not kolon_degerli(r)]
        if degersiz and len(degersiz) < len(satirlar):
            cikti[c] = degersiz
    return cikti


def haric_ekle(oneri, kolonlar):
    """Onerilere "haric" alanini (uretilmeyecek kolonlar) olcume gore yazar.
    kolonlar: {birim id: {kod: satirlar}}; olcumu olmayan birimde bos."""
    for i, o in (oneri or {}).items():
        if isinstance(o, dict):
            o["haric"] = haric_hesapla(o.get("sec"), (kolonlar or {}).get(i))
    return oneri


def katki_degerli(m, sinir=None):
    """Olcume gore yeni bilgi var mi: dogrusal modelde ya da agac modelinde
    belirgin artis (kolonlarin en az biri, ya da agacta hepsi birlikte).
    Modelde olculemediyse IV kuralina gore: IV artisi belirgin ve kaynakla
    ayni sira degil; kaynak IV'si yoksa IV en az KATKI_ARTIS."""
    if not m:
        return False
    bir = m.get("bir") or {}
    if bir.get("n") and bir.get("td") == bir["n"]:
        return False                 # butun kolonlari uretilen baska kolonlarin tekrari
    if bir.get("sk") and not ((bir.get("d") or 0) + (bir.get("ld") or 0)):
        return False                 # saglam kolonlarindan yeni bilgi veren yok; kalani saglam degil
    if uyum_degerli(m, sinir) or agac_degerli(m, sinir):
        return True
    if model_olculdu(m):
        return False
    if m.get("iv") is None:
        return False
    if m.get("iliski") is not None and m["iliski"] >= KATKI_ILISKI:
        return False
    if m.get("artis") is None:
        return m["iv"] >= KATKI_ARTIS
    return m["artis"] >= KATKI_ARTIS


def katki_gerekcesi(b, k, sec, model_turu):
    """Kodun sayisal gerekcesi: (secilenler, secilmeyenler) cumleleri."""
    if not k:
        return "", ""
    kod = k.get("kodlar") or {}
    bas = "Kaynak kolonların en iyi IV'si %s (%s). " % (_iv_yaz(k.get("kaynak_iv")), k.get("kaynak_kolon") or "-") \
        if k.get("kaynak_iv") is not None else ""
    secilen = [katki_satiri(c, kod[c]) for c in sec if c in kod]
    secilmeyen = []
    for c in katki_kodlari(b, model_turu):
        if c in sec or c not in kod:
            continue
        m = kod[c]
        ben = [x for x in (m.get("benzer") or {}) if x in sec]
        neden = ("seçilen %s ile aynı sıra (ilişki %s), tekrar olur" % (
                    KATALOG_HARITA[ben[0]]["ad"], ("%.2f" % m["benzer"][ben[0]]).replace(".", ","))
                 if ben else
                 "modelde belirgin artış yok" if model_olculdu(m) and not katki_degerli(m, k.get("sinir"))
                 else "kaynakla neredeyse aynı sıra, yeni bilgi yok" if (m.get("iliski") or 0) >= KATKI_ILISKI
                 else "IV artışı %s'ten az" % _iv_yaz(KATKI_ARTIS) if m.get("artis") is not None
                 and m["artis"] < KATKI_ARTIS else "")
        secilmeyen.append(katki_satiri(c, m) + (" (%s)" % neden if neden else ""))
    s1 = (bas + "; ".join(secilen) + ".") if secilen else (bas.strip() if bas else "")
    s2 = ("; ".join(secilmeyen) + ".") if secilmeyen else ""
    return s1.strip(), s2.strip()


# Dil modeline verilen talimat degisince artar: eski talimatla alinmis
# oneriler gecersiz sayilir ve birimler yeniden sorulur. 2: talimattaki
# sayili ornek cumle kaldirildi (dil modeli onu gerekce diye kopyaliyordu).
# 3: dil modeli her donusum icin ayri karar verir (Üret / Üretme, anlam ve
# sonuc cumlesi); sayi yazmaz, olcumun duzeylerini ve kodun kararini gorur.
# 4: kodun karari birlikte olcume de dayanir (butun kolonlarla ayni modelde); dil modeli bunu da gorur.
# 5: dogrusal modelde de birlikte olcum.
ONERI_SURUM = 5


def _oneri_imza(b, model_turu):
    """Onerinin gecerli oldugu durum: birim, model turu, olcum surumu ve
    talimat surumu."""
    return _imza(b) + model_turu + "|k%d|o%d" % (KATKI_SURUM, ONERI_SURUM)


def katki_eksik(birimler, katki, model_turu, sinir=None):
    """Olcumu eksik ya da eskimis birimler (bu model turunun kodlariyla).
    sinir verilirse: baska sans ihtimali siniriyla olculmus birim de eskidir."""
    katki = katki or {}
    eksik = []
    for b in birimler:
        k = katki.get(b["id"]) or {}
        if k.get("imza") != _imza(b) or k.get("surum") != KATKI_SURUM \
                or (sinir and k.get("sinir") and abs(float(k["sinir"]) - float(sinir)) > 1e-12):
            eksik.append(b)
            continue
        bilinen = set(k.get("kodlar") or {}) | set(k.get("olculmeyen") or {})
        if any(c not in bilinen for c in katki_kodlari(b, model_turu)):
            eksik.append(b)
    return eksik


def _sayili(metin):
    return bool(re.search(r"\d", str(metin or "")))


# Donusumun uygulandigi birim turu (katalogdaki "nerede" bilgisi).
_YER_GRUP = {"tekli": "Tek kolon ve pencere ailesinin her penceresi", "aile": "Pencere ailesi (en az 2 pencere)",
             "kategorik": "Kategorik tek kolon", "satir": "Satır düzeyi",
             "coklu": "Pencere ailesi (en az 3 pencere); modelin en çok kullandığı kolonlar",
             "kxs": "Kategorik kolon ile sayısal kolon (modelin ya da taramanın birlikte etkisini bulduğu)",
             "tarih": "Tarih kolonu", "metin": "Çok değerli metin kolon"}
_YER_KOD = {"hucre": "Kolon çiftleri; aileler arası çift", "aykiri": "Pencere ailesi (en az 3 pencere); modelin "
            "en çok kullandığı kolonlar; satır düzeyi",
            "net": "Gelen ve giden çifti; aileler arası çift", "cift_oran": "Gelen ve giden çifti; aileler arası çift",
            "ort": "Tutar ve adet çifti", "pay": "Alt kırılım ve toplam çifti", "carpim": "Kolon çiftleri",
            "kesisim": "İki ya da üç kategorik kolonun birleşimi", "yogunlasma": "Aynı toplamın en az iki alt kırılımı",
            "izo": "Satır düzeyi (bütün sayısal kolonlar); modelin en çok kullandığı kolonlar",
            "gecikme": "Tek kolon ve pencere (müşteri başına birden çok dönem varsa)",
            "kayan": "Tek kolon ve pencere (müşteri başına birden çok dönem varsa)",
            "oran_tum": "Pencere ailesi (en az 3 pencere)", "fark_tum": "Pencere ailesi (en az 3 pencere)",
            "egim": "Pencere ailesi (en az 3 pencere)", "dk": "Pencere ailesi (en az 3 pencere)",
            "ardisik": "Toplanabilir pencere ailesi (en az 3 pencere)",
            "donem": "Toplanabilir pencere ailesi", "donem_pay": "Toplanabilir pencere ailesi",
            "donem_oran": "Toplanabilir pencere ailesi", "en_yogun": "Toplanabilir pencere ailesi",
            "buyume": "Toplanabilir pencere ailesi"}


def _ilk_birim(kod, birimler):
    for b in birimler:
        if kod in (b.get("mumkun") or []):
            return b
    return None


def ornek_bu_veride(kod, birimler, segmentler=()):
    """Bu verideki ilk uygun birim uzerinden uretilecek kolonun adi ve
    formulu (degerler degil). Uygun birim yoksa bos."""
    b = _ilk_birim(kod, birimler)
    if not b:
        return ""
    kol = b["kolonlar"]
    k = kol[0]
    acik = (b.get("aciklama") or "").strip()
    g = b.get("gunler") or []
    seg = (list(segmentler) or ["SEGMENT"])[0]
    cf = (b.get("ciftler") or [[k, kol[1] if len(kol) > 1 else k]])[0]
    a_, c_ = cf[0], cf[1]
    if b["tur"] == "aile" and len(kol) > 1:
        a_, c_ = kol[0], kol[1]
    son = kol[-1]
    aile = b["ad"]
    sablon = {
        "kare": "%s çarpı %s: %s__KARE" % (k, k, k),
        "isaret": "%s eksi ise eksi 1, sıfırsa 0, artı ise 1: %s__ISR" % (k, k),
        "sifir": "%s sıfırsa 1, değilse 0: %s__SIFIR" % (k, k),
        "esik": "%s verilen eşiğin üstündeyse 1: %s__GE_<eşik>" % (k, k),
        "dilim": "%s eğitimde 10 eşit gruba bölünür: %s__DLM" % (k, k),
        "kova": "%s verilen sınırlarla aralıklara bölünür: %s__KOVA" % (k, k),
        "segment": "%s kolonunun %s içindeki yüzdeliği ve sapması: %s__PCT_%s, %s__ZS_%s" % (k, seg, k, seg, k, seg),
        "grup_oran": "%s bölü kendi %s segmentinin medyanı: %s__GRO_%s" % (k, seg, k, seg),
        "oran": "%s bölü %s: %s__DIV__%s" % (a_, c_, a_, c_), "fark": "%s eksi %s: %s__MINUS__%s" % (a_, c_, a_, c_),
        "norm": "%s günlük ortalaması bölü %s günlük ortalaması: %s__NDIV__%s" % (a_, c_, a_, c_),
        "buyume": "%s, %s içindeki önceki döneme göre büyümesi: %s__GRW__%s" % (a_, c_, a_, c_),
        "egim": "%s ailesinin %s penceresindeki günlük ortalamaların eğilimi: %s__EGIM" % (aile, len(kol), aile),
        "dk": "%s ailesinin günlük ortalamalarındaki düzensizlik: %s__DK" % (aile, aile),
        "ardisik": "%s ailesinde dönemden döneme artış sayısı: %s__ARDISIK" % (aile, aile),
        "en_yogun": "%s ailesinde en yoğun dönemin %s içindeki payı: %s__ENYOGUN" % (aile, son, aile),
        "oran_tum": "%s ailesinde her kısa pencere bölü her uzun pencere, %s kolon: %s__DIV__%s gibi"
                    % (aile, len(kol) * (len(kol) - 1) // 2, kol[0], son),
        "fark_tum": "%s ailesinde her kısa pencere eksi her uzun pencere, %s kolon: %s__MINUS__%s gibi"
                    % (aile, len(kol) * (len(kol) - 1) // 2, kol[0], son),
        "donem": ("%s eksi %s = %s. ile %s. gün arası: %s__DNM_%s_%s" % (c_, a_, g[0] + 1, g[1], aile, g[0] + 1, g[1]))
                 if len(g) > 1 else "",
        "donem_pay": ("%s. ile %s. gün arasının %s içindeki payı: %s__DPAY_%s_%s" % (g[0] + 1, g[1], son, aile, g[0] + 1, g[1]))
                     if len(g) > 1 else "",
        "donem_oran": ("1. ile %s. gün arası günlük ortalama bölü %s. ile %s. gün arası günlük ortalama: %s__DORAN_1_%s__%s_%s"
                       % (g[0], g[0] + 1, g[1], aile, g[0], g[0] + 1, g[1])) if len(g) > 1 else "",
        "net": "%s eksi %s: %s__MINUS__%s" % (a_, c_, a_, c_), "cift_oran": "%s bölü %s: %s__DIV__%s" % (a_, c_, a_, c_),
        "ort": "%s bölü %s (tutar bölü adet): %s__DIV__%s" % (a_, c_, a_, c_),
        "pay": "%s bölü %s (alt kırılım bölü toplam): %s__DIV__%s" % (a_, c_, a_, c_),
        "carpim": "%s çarpı %s: %s__X__%s" % (a_, c_, a_, c_),
        "kesisim": "%s ve %s değerleri birleşir, risk puanına ya da sıklığa çevrilir: %s__X__%s__WOE" % (a_, c_, a_, c_),
        "yogunlasma": "%s kolonlarının paylarının karelerinin toplamı ve en büyük pay: __HHI, __MAXPAY"
                      % ", ".join((b.get("gruplar") or [kol])[0][:4]),
        "frekans": "%s değerinin eğitimdeki sıklığı: %s__FRK" % (k, k),
        "onehot": "%s her değeri için 0/1 kolon: %s__OH_<değer>" % (k, k),
        "woe": "%s her değeri için risk puanı: %s__WOE" % (k, k),
        "hedef_ort": "%s her değeri için temerrüt oranı: %s__TE" % (k, k),
        "eksik_sayi": "satırdaki boş kolon sayısı ve oranı (%s kolon üzerinden): SATIR_EKSIK_SAYISI, SATIR_EKSIK_ORANI"
                      % len(kol),
        "dilim_woe": "%s 10 dilime bölünür, her dilim risk puanına çevrilir: %s__DWOE" % (k, k),
        "hucre": "%s ve %s dörder dilime bölünür, kesişen hücre risk puanına çevrilir: %s__HCR__%s" % (a_, c_, a_, c_),
        "kume": "%s kolona birlikte bakan 4 kümenin merkezine uzaklık: %s__KUME_UZ1 ... UZ4"
                % (len(kol), "ONEMLI" if b["tur"] == "satir" else aile),
        "kume_hedef": "müşterinin kümesindeki temerrüt oranı (%s kolon birlikte): %s__KUME_ORAN"
                      % (len(kol), "ONEMLI" if b["tur"] == "satir" else aile),
        "svd": "%s kolonun birlikte değişimini özetleyen bileşenler: %s__ANA1, __ANA2 ..."
               % (len(kol), "ONEMLI" if b["tur"] == "satir" else aile),
        "izo": "%s kolonla kurulan izolasyon ormanının sıra dışılık puanı: %s"
               % (len(kol), "SATIR_IZO" if b["tur"] == "satir" and not b.get("coklu") else "ONEMLI__IZO"),
        "grup_ort": "%s kolonunun, müşterinin %s değerindeki ortalaması: %s__ORT_%s" % (c_, a_, c_, guvenli_ad(a_)),
        "grup_sapma": "%s kolonunun, müşterinin %s değerindeki standart sapması: %s__STD_%s" % (c_, a_, c_, guvenli_ad(a_)),
        "grup_maks": "%s kolonunun, müşterinin %s değerindeki en büyük değeri: %s__MAX_%s" % (c_, a_, c_, guvenli_ad(a_)),
        "grup_hucre": "%s dilimi ile %s değerinin kesiştiği hücrenin risk puanı: %s__HCR_%s" % (c_, a_, c_, guvenli_ad(a_)),
        "tarih_parca": "%s tarihinin ayı, haftanın günü, ayın günü, çeyreği, ay sonu bayrağı: %s__AY, __HAFTA_GUNU, "
                       "__AY_GUNU, __CEYREK, __AY_SONU" % (k, k),
        "metin_bicim": "%s metninin uzunluğu, sözcük sayısı, rakam payı: %s__UZUNLUK, __SOZCUK, __RAKAM_PAY" % (k, k),
        "gecikme": "%s kolonunun müşterinin önceki dönemindeki değeri ve farkı: %s__ONCEKI, %s__DEGISIM" % (k, k, k),
        "kayan": "%s kolonunun müşterinin son üç dönemindeki ortalaması ve ona oranı: %s__ORT3, %s__ORT3_ORAN" % (k, k, k),
        "aykiri": ("değerlerin tipik değerlerden uzaklığı (%s kolon birlikte): %s"
                   % (len(kol), "SATIR_AYKIRI, SATIR_UC_SAYISI" if b["tur"] == "satir" and not b.get("coklu")
                      else ("ONEMLI" if b["tur"] == "satir" else aile) + "__AYKIRI")),
    }.get(kod, "")
    if not sablon:
        return ""
    return sablon + (" (%s: %s)" % (k, acik[:120]) if acik and b["tur"] in ("kolon", "aile") else "")


_YOK_NEDEN = {"coklu": "Veride en az 3 pencereli aile yok.", "hucre": "Veride kolon çifti yok.",
              "aile": "Veride bu dönüşüme uygun pencere ailesi yok.",
              "kategorik": "Veride üretime giren kategorik kolon yok.",
              "satir": "Hiçbir kolonda boş değer yok.",
              "net": "Veride gelen ve giden çifti yok.", "cift_oran": "Veride gelen ve giden çifti yok.",
              "ort": "Veride tutar ve adet çifti yok.", "pay": "Veride alt kırılım ve toplam çifti yok.",
              "carpim": "Veride kolon çifti yok.",
              "kesisim": "Veride birleştirilebilecek iki kategorik kolon yok.",
              "kxs": "Bir kategorik kolonla bir sayısal kolonun birlikte etkisi bulunmadı (ya da kategorik kolon yok).",
              "tarih": "Veride tarih tipinde kolon yok (tarihler 02.1'de gün farkına çevrilmiş olabilir).",
              "metin": "Veride çok değerli metin kolon yok.", "izo": "En az 3 sayısal kolon gerekir.",
              "gecikme": "Müşteri başına tek satır var; önceki dönem yok.",
              "kayan": "Müşteri başına tek satır var; önceki dönem yok.",
              "yogunlasma": "Veride aynı toplamın en az iki alt kırılımı yok.",
              "segment": "Segment olarak kullanılabilecek az değerli kategorik kolon yok.",
              "grup_oran": "Segment olarak kullanılabilecek kolon yok ya da kolonlarda eksi değer var."}


def katalog_durumu(birimler, oneri, katki=None, karar=None):
    """Her donusum icin: kac birimde uygulanabilir, kac birimde onerildi,
    olcume gore kac birimde yeni bilgi getiriyor; kullanilabilir ya da
    kullanilamaz olmasinin nedeni ve onerilmediyse nedeni."""
    katki = katki or {}
    cikti = {}
    for kod, ad, grup, _c in KATALOG:
        uyg = [b for b in birimler if kod in (b.get("mumkun") or [])]
        oner = [b for b in uyg if kod in ((oneri.get(b["id"]) or {}).get("sec") or [])]
        olc = [b for b in uyg if kod in ((katki.get(b["id"]) or {}).get("kodlar") or {})]
        deg = [b for b in olc if katki_degerli(katki[b["id"]]["kodlar"][kod])]
        d = {"uygulanabilir": len(uyg), "onerilen": len(oner), "olculen": len(olc), "degerli": len(deg),
             "kullanilabilir": bool(uyg)}
        if uyg:
            d["neden"] = "%s: bu veride %s grupta koşul sağlanıyor." % (kod_yeri(kod), len(uyg))
        else:
            sayim = {}
            for b in birimler:
                n_ = (b.get("imkansiz") or {}).get(kod)
                if n_:
                    sayim[n_] = sayim.get(n_, 0) + 1
            if sayim:
                n_, say = max(sayim.items(), key=lambda x: x[1])
                d["neden"] = "%s grupta: %s" % (say, n_)
            else:
                d["neden"] = _YOK_NEDEN.get(kod) or _YOK_NEDEN.get(grup) or "Veride uygun birim yok."
        if uyg and not oner:
            if kod in _PARAMLI:
                d["onerilmeme"] = "Eşik ya da sınırlar iş kuralından gelir; açıklamalardan çıkmadı. Elle ekleyebilirsiniz."
            elif olc:
                d["onerilmeme"] = "Ölçülen %s grubun %s tanesinde yeni bilgi getiriyor." % (len(olc), len(deg)) + (
                    " Getirdiği gruplarda seçili başka bir dönüşümle aynı bilgiyi taşıyor." if deg else "")
            else:
                d["onerilmeme"] = "Bu gruplarda ölçülmedi."
        cikti[kod] = d
    return cikti


def kod_yeri(kod):
    return _YER_KOD.get(kod) or _YER_GRUP.get(KATALOG_HARITA[kod]["grup"], "")


# Ayni bilgiyi veren ciftler (her model turunde): normalize oran, oranin sabit
# katidir; "butun ciftler" sıradaki ciftleri de icerir.
TEKRAR_KESIN = [("norm", "oran", "Normalize oran aynı pencere çiftinde Oran'ın sabit bir katıdır (pencere "
                 "uzunluklarının oranı); aynı bilgi."),
                ("oran", "oran_tum", "Oran (bütün pencere çiftleri) sıradaki çiftleri de üretir."),
                ("fark", "fark_tum", "Fark (bütün pencere çiftleri) sıradaki çiftleri de üretir.")]


def tekrar_ele(o, b, k, model_turu):
    """Secimde ayni bilgiyi veren donusumleri ayiklar (kod): kesin olanlar
    her modelde; agacta olcume gore ayni sirada olanlardan IV'si dusuk olan
    da (agac sira kullanir). Doner: (yeni oneri, elenen [{kod, neden}])."""
    sec = list(o.get("sec") or [])
    elenen = []
    for c, ust, neden in TEKRAR_KESIN:
        if c in sec and ust in sec:
            sec.remove(c)
            elenen.append({"kod": c, "neden": neden})
    kod = (k or {}).get("kodlar") or {}
    if model_turu in ("agac", "hepsi") and kod:
        for c in sorted([x for x in sec if x in kod], key=lambda x: (kod[x].get("iv") or 0)):
            if uyum_degerli(kod[c]):
                continue                 # sirasi ayni olsa da dogrusal modelde yeni bilgi
            ust = [x for x in (kod[c].get("benzer") or {}) if x in sec and x != c
                   and (kod.get(x) or {}).get("iv", 0) >= (kod[c].get("iv") or 0)]
            if ust and c in sec:
                sec.remove(c)
                elenen.append({"kod": c, "neden": "%s ile aynı sırada (ilişki %s); aynı bilgi."
                               % (KATALOG_HARITA[ust[0]]["ad"], ("%.2f" % kod[c]["benzer"][ust[0]]).replace(".", ","))})
    if not elenen:
        return o, []
    o = dict(o, sec=sec, param={c: v for c, v in (o.get("param") or {}).items() if c in sec})
    o["elenen"] = elenen
    return o, elenen


_ONDALIK = re.compile(r"(?<![\w.,])\d+[.,]\d+")


def gerekce_tutuyor(metin, k):
    """Dil modelinin gerekcesindeki ONDALIK sayilar kodun bu birim icin
    olctugu sayilarla tutuyor mu? Dil modeli hesap yapmaz: kendisine kodun
    olcumu ("katki": kaynak IV, donusumlerin IV'si, artis, kaynakla iliski,
    dogrusal uyum) verilir ve gerekcesini bu sayilarla yazmasi istenir.
    Gerekcedeki ondalik sayilarin en az yarisi olcumde (iki ondaliga
    yuvarlanmis haliyle) ya da kural esiklerinde yoksa gerekce o birimin
    olcumunu anlatmiyordur (baska birimin cumlesi, talimattaki ornegin
    kopyasi ya da uydurma sayi). Ondalik sayi yoksa True ("sayisiz" ayri
    isaretlenir)."""
    xs = []
    for t in _ONDALIK.findall(str(metin or "")):
        try:
            xs.append(float(t.replace(",", ".")))
        except ValueError:
            pass
    if not xs:
        return True
    olcu = {KATKI_ARTIS, KATKI_ILISKI, UYUM_ARTIS}
    k = k if isinstance(k, dict) else {}
    if k.get("kaynak_iv") is not None:
        olcu.add(float(k["kaynak_iv"]))
    for m in (k.get("kodlar") or {}).values():
        for alan in ("iv", "artis", "iliski", "uyum"):
            if m.get(alan) is not None:
                olcu.add(abs(float(m[alan])))
        for v in (m.get("benzer") or {}).values():
            if v is not None:
                olcu.add(abs(float(v)))
    tutan = sum(1 for x in xs if any(abs(x - v) <= 0.0051 for v in olcu))
    return tutan * 2 >= len(xs)


def gerekce_denetle(o, k):
    """Dil modeli (ya da sohbet) kaynakli oneride asama gerekcelerini kodun
    olcumuyle karsilastirir: sayilari tutmayan asamalar "g_tutmuyor"
    listesine yazilir ([1, 2, 3] icinden). Kartta o gerekce gosterilmez."""
    if not isinstance(o, dict) or o.get("kaynak") not in ("dil modeli", "sohbet") or o.get("dm") is not None:
        return []
    return [a for a in (1, 2, 3) if o.get("g%d" % a) and not gerekce_tutuyor(o["g%d" % a], k)]


def olcum_ekle(o, b, k, model_turu):
    """Oneriye kodun sayisal gerekcesini ekler (olcum, olcum_secilmeyen).
    Dil modelinin gerekcesinde sayi yoksa (genel cumle) gosterilmez;
    sayilari kodun olcumuyle tutmayan asama gerekcesi de ("g_tutmuyor")."""
    o = dict(o)
    if k:
        o["olcum"], o["olcum_secilmeyen"] = katki_gerekcesi(b, k, o.get("sec") or [], model_turu)
    metin = " ".join(str(o.get(a) or "") for a in ("g1", "g2", "g3", "gerekce"))
    o["sayisiz"] = o.get("kaynak") in ("dil modeli", "sohbet") and o.get("dm") is None and not _sayili(metin)
    o["g_tutmuyor"] = gerekce_denetle(o, k)
    return o


def _imza(b):
    import json as _json
    # (tarih birimi: takvim kolonlari degisti -> "t2"; yalniz tarih birimleri yeniden olculur)
    return _json.dumps([b["kolonlar"], b.get("mumkun"), ozet_metni(b), b.get("aciklama")]
                       + (["t2"] if b.get("tip") == "tarih" else []),
                       ensure_ascii=False, sort_keys=True)


def llm_ogesi(b, model_turu, katki=None):
    k = (katki or {}).get(b["id"])
    return {"id": b["id"], "tur": b["tur"], "ad": b["ad"], "kolonlar": b["kolonlar"],
            "aciklama": b.get("aciklama"), "olcu": b.get("olcu"), "istat": b.get("istat"),
            "ozet": ozet_metni(b), "mumkun": model_mumkun(b, model_turu), "asama": b.get("asama"),
            "ciftler": len(b.get("ciftler") or []), "gerekce": b.get("gerekce") or "",
            "katki": katki_metni(k, b, model_turu), "kural": kural_onerisi(b, model_turu, k)["sec"],
            "param_on": {c: {"segment": m["segment"]} for c, m in ((k or {}).get("kodlar") or {}).items()
                         if c in ("segment", "grup_oran") and m.get("segment")}}


def oneri_onbellek(birimler, onceki=None, model_turu="agac", katki=None):
    """(cikti, sor): onceki dil modeli onerisi (imza ve model turu ayni)
    olan birimler cikti'da; digerleri dil modeline sorulacak (sor)."""
    onceki = onceki or {}
    cikti, sor = {}, []
    for b in birimler:
        o = onceki.get(b["id"]) or {}
        if not model_mumkun(b, model_turu):
            # Bu model turunde secenek yok: dil modeline sorulacak bir sey yok.
            kk = (katki or {}).get(b["id"])
            k = kural_onerisi(b, model_turu)
            o = dict(k, kaynak="secenek yok", imza=_oneri_imza(b, model_turu),
                     gerekce=k.get("gerekce") or SECENEK_YOK)
            cikti[b["id"]] = olcum_ekle(o, b, kk, model_turu)
        elif o.get("kaynak") in ("dil modeli", "sohbet") and o.get("imza") == _oneri_imza(b, model_turu):
            # Kayitli oneri de denetlenir (kural sonradan geldi; yeniden sorulmaz).
            cikti[b["id"]] = dm_denetle(o, b, (katki or {}).get(b["id"]), model_turu)
        else:
            sor.append(b)
    return cikti, sor


SECENEK_YOK = "Bu model türünde bu grupta uygulanabilen dönüşüm yok."


def oneri_birlestir(birimler, cikti, alinan, model_turu, sorulan=None, katki=None):
    """Dil modelinden alinanlar dil modeli kaynakli; sorulup alinamayanlar
    kural (dm_yok: dil modeli cevap vermedi)."""
    sorulan = set(sorulan or [])
    cikti = dict(cikti)
    for b in birimler:
        if b["id"] in cikti and b["id"] not in alinan:
            continue
        o = alinan.get(b["id"])
        kk = (katki or {}).get(b["id"])
        if o is not None:
            # SECILI GELEN = DIL MODELININ KARARI (02.1.2 ile ayni duzen). Kod
            # dil modelinin secimini ayiklamaz, ona ekleme yapmaz: kodun karari
            # kartta ayri sutundadir (kod_kararlari), ayrisanlar isaretlenir.
            o = dict(o)
            o.setdefault("dm", {})
            # Karar yazmadigi ya da gerekcesiz ayrildigi donusumlerde kodun onerisi gecerli.
            o = dm_denetle(dict(o, kaynak="dil modeli"), b, kk, model_turu)
            cikti[b["id"]] = olcum_ekle(dict(o, kaynak="dil modeli", imza=_oneri_imza(b, model_turu)),
                                        b, kk, model_turu)
        else:
            k = kural_onerisi(b, model_turu, kk)
            cikti[b["id"]] = olcum_ekle(dict(k, kaynak="kural", imza=_oneri_imza(b, model_turu),
                                             dm_yok=b["id"] in sorulan), b, kk, model_turu)
    return cikti


def arasi_imzasi(birimler, model_turu):
    import hashlib
    # Model turune bagli degil: aileler arasi iliskiler veriye ve anlama bagli.
    t = "|".join(sorted(b["id"] for b in birimler if b["tur"] in ("aile", "kolon")))
    return hashlib.sha1(t.encode("utf-8")).hexdigest()[:16]


# ARKA PLAN ISI: butun birimler dil modeline sorulur (parca parca,
# alinamayanlar daha kucuk parcalarla yeniden); ardindan aileler arasi
# oneriler. Kart is bitince acilir; is durumu bellekte tutulur, sunucu
# yeniden baslarsa kart isi yeniden baslatir.
_ISLER = {}
_IS_KILIT = threading.Lock()
IS_SINIRI = 20
ARA_KAYIT_SN = 60            # olcum sirasinda ara kayit en cok bu siklikta yazilir
# Dil modeli cagrilari hesapla AYNI ANDA calisir (bkz. oneri_isi_baslat). False: eski sirali duzen (once
# butun hesap, sonra dil modeli); sonuc aynidir, yalniz sure uzar. Dil modeli servisi ayni anda gelen
# istekleri kisitliyorsa kapatilabilir.
DM_ES_ZAMANLI = True


class _SiraliCalis(Exception):
    """DM_ES_ZAMANLI kapali: dil modeli hesap bittikten sonra sorulur."""


def oneri_isi_baslat(birimler, sor, segmentler, model_turu, arasi_sor=True, veri_al=None,
                     katki=None, sinir=None, model_cift=False, ek_kolonlar=()):
    """Arka plan isi: (0) 3. adimin adaylari (modelin birlikte kullandigi
    ciftler ve butun ciftlerin taranmasi), (1) olcumu eksik birimlerde katki
    olcumu (veri_al(): (df, egitim maskesi, hedef)), (1b) BIRLIKTE OLCUM
    (uretilen kolonlar butun kolonlarla ayni modelde), (2) sorulacak birimler
    dil modeline (olcumle), (3) aileler arasi oneriler ve onlarin olcumu.
    ek_kolonlar: birime girmeyen ama modele giren sayisal kolonlar (0 / 1
    bayraklar); taban modele eklenir."""
    import uuid
    from fe_agent import llm as llm_mod
    kimlik = uuid.uuid4().hex[:12]
    katki = dict(katki or {})
    # ARA KAYIT: onceki is yarida kaldiysa olctugu gruplar buradan alinir (gecerliligi katki_eksik sinar).
    # Okunan kayitlar (bugunku gruplara ait olanlar) yeni yazimlarda da korunur: is ikinci kez kesilirse
    # ilk kesintiden once olculenler kaybolmaz.
    ara_okunan = {}
    try:
        ara_ = getattr(veri_al, "ara_kayit", None)
        bugun_ = {b["id"] for b in birimler}
        for k_, v_ in ((ara_.oku() or {}) if ara_ is not None else {}).items():
            if isinstance(v_, dict) and k_ in bugun_:
                ara_okunan[k_] = v_
                if k_ not in katki:
                    katki[k_] = v_
    except Exception as e:      # pylint: disable=broad-except
        print("02.2 ara kayıt okunamadı: %s" % str(e)[:160], flush=True)
    eksik = katki_eksik(birimler, katki, model_turu, sinir) if veri_al else []
    sor = sorted(sor, key=lambda b: b.get("asama") or 3)
    with _IS_KILIT:
        for k in sorted(_ISLER, key=lambda k: _ISLER[k]["zaman"])[:-IS_SINIRI or None]:
            if _ISLER[k]["durum"] != "calisiyor":
                _ISLER.pop(k, None)
        _ISLER[kimlik] = {"durum": "calisiyor", "zaman": time.time(), "biten": 0,
                          "toplam": len(sor), "tur": 1, "evre": "olcum" if eksik else "birim",
                          "olcum_biten": 0, "olcum_toplam": len(eksik), "sonuc": {},
                          "arasi": None, "hata": None, "olcum_hata": None, "model_turu": model_turu,
                          "katki": None,
                          "sorulan": [b["id"] for b in sor], "arasi_sor": bool(arasi_sor),
                          # Modelin yol gosterdigi ciftler: oneriler (None: aranmadi) ve bilgi
                          "model_cift": None, "model_bilgi": None,
                          # Birlikte olcum: kolon sonuclari ve bilgi (None: yapilmadi)
                          "birlikte": None, "birlikte_bilgi": None,
                          "birlikte_biten": 0, "birlikte_toplam": 0,
                          # Nesiller: yeni kurulan ust nesil birimleri (None: nesil gecisi yapilmadi)
                          "katman": None, "nesil_no": 0, "nesil_asama": "",
                          # Buyuk veride olcumlerin yapildigi ornek ({"satir", "ornek", ...}); None: ornek yok
                          "ornek": None, "ornek_bakildi": False,
                          # Gosterilen evreyle AYNI ANDA calisan evreler (bekleme kartinda ikisi de calisiyor gorunur)
                          "es_zamanli": [],
                          # Kolon gruplarinin o anki sayisi (yeni ciftler bulundukca guncellenir)
                          "grup_sayim": grup_sayimi(birimler)}

    def ilerle(biten, tur):
        with _IS_KILIT:
            _ISLER[kimlik].update(biten=biten, tur=tur)

    def olc_ilerle(n):
        with _IS_KILIT:
            _ISLER[kimlik]["olcum_biten"] = n

    def arkada(islev, *a, **kw):
        """Dil modeli cagrisi ayri is parcaciginda (ag beklemesi; hesabi yavaslatmaz). Doner: kutu
        {"is", "sonuc" ya da "hata"}; kutu["is"].join() ile beklenir."""
        kutu = {}

        def kos():
            try:
                kutu["sonuc"] = islev(*a, **kw)
            except Exception as e:      # pylint: disable=broad-except
                kutu["hata"] = e
        kutu["is"] = threading.Thread(target=kos, daemon=True)
        kutu["is"].start()
        return kutu

    ornek_bilgi = {}
    ara = getattr(veri_al, "ara_kayit", None)
    ara_biriken, ara_son = dict(ara_okunan), [time.time()]

    def ara_yaz(bid, kayit, zorla=False):
        """ARA KAYIT: olculen her grup birikir, ARA_KAYIT_SN saniyede bir calisma klasorune yazilir. Sunucu
        isin ortasinda yeniden baslarsa sonraki is bu kayittan surer (yalniz olculmemis gruplar olculur)."""
        if ara is None:
            return
        if bid is not None:
            ara_biriken[bid] = kayit
        if ara_biriken and (bid is not None or zorla) and (zorla or time.time() - ara_son[0] >= ARA_KAYIT_SN):
            ara_son[0] = time.time()
            try:
                ara.yaz(dict(ara_biriken))
            except Exception as e:      # pylint: disable=broad-except
                print("02.2 ara kayıt yazılamadı: %s" % str(e)[:160], flush=True)

    def calis():
        nonlocal birimler, sor, eksik
        hata = None
        veri = None

        def veri_getir():
            """Olcum verisi: (tablo, egitim maskesi, hedef). BUYUK VERIDE egitim maskesi tabakali bir ORNEGE
            indirilir (fe_agent/ornek.py): 02.2'nin butun olcumleri o satirlarda yapilir. Uretim (uygula)
            bu maskeyi kullanmaz, butun satirlara uygulanir."""
            nonlocal veri
            if veri is None:
                v = veri_al()
                try:
                    from fe_agent import ornek as _ornek
                    m_, b_ = _ornek.analiz_ornegi(v[0], v[1], v[2], getattr(veri_al, "donem", None))
                    if b_:
                        v = (v[0], pd.Series(m_, index=v[0].index), v[2])
                        ornek_bilgi.update(b_)
                        print("02.2 analiz örneği: eğitim satırı %s, örnek %s" % (b_["satir"], b_["ornek"]), flush=True)
                        with _IS_KILIT:
                            _ISLER[kimlik]["ornek"] = dict(b_)
                    with _IS_KILIT:
                        _ISLER[kimlik]["ornek_bakildi"] = True
                except Exception as e:      # pylint: disable=broad-except
                    print("02.2 analiz örneği alınamadı (bütün eğitim satırları kullanılıyor): %s" % str(e)[:160],
                          flush=True)
                veri = v
            return veri

        def setler_getir():
            """Egitim disindaki setlerin maskeleri (saglamlik: yalniz dagilim). Buyuk veride her set de ornege iner."""
            set_al = getattr(veri_al, "setler", None)
            if not set_al:
                return None
            st_ = set_al(veri[0])
            if not st_:
                return st_
            try:
                from fe_agent import ornek as _ornek
                return {k_: pd.Series(_ornek.analiz_ornegi(veri[0], m_, veri[2], getattr(veri_al, "donem", None))[0],
                                      index=veri[0].index) for k_, m_ in st_.items()}
            except Exception:           # pylint: disable=broad-except
                return st_
        # HIZ (BILGI KAYBI YOK): 1. neslin gruplari dil modeline UST NESILLER HESAPLANIRKEN sorulur. Dil
        # modeli cagrisi ag beklemesidir, hesap islemcidir: ikisi birbirini beklemez. 1. neslin olcumleri
        # bu noktada KESINDIR (ust nesil hesabi yalniz kendi gruplarinin kayitlarini yazar), dil modeline
        # giden bilgi sirali calismadakiyle AYNIDIR. Ust nesil gruplari hesap bitince ayrica sorulur.
        erken, erken_id = None, set()
        try:
            if model_cift and veri_al:
                # 3. ADIM ADAYLARI: agac modelinin birlikte kullandigi kolon ciftleri.
                # Kurulan birimler olculur ve dil modeline sorulur (otekiler gibi).
                with _IS_KILIT:
                    _ISLER[kimlik]["evre"] = "cift"
                try:
                    veri = veri_getir()
                    bas = time.time()
                    on_m, bilgi_m = model_ciftleri(veri[0], birimler, veri[1], veri[2], None, sinir, ek_kolonlar)
                    yeni_m = model_birimleri(birimler, on_m, segmentler)
                    bilgi_m["sure"] = int(time.time() - bas)
                    tb_ = bilgi_m.get("tarama") or {}
                    print("02.2 model çiftleri: %s kolon, %s kolon çifti, %s grup çifti, alınan %s; tarama: %s "
                          "çift, belirgin %s, alınan %s; kurulan %s grup, %.0f sn%s"
                          % (bilgi_m["kolon"], bilgi_m["kolon_cifti"], bilgi_m["birim_cifti"], bilgi_m["alinan"],
                             tb_.get("cift"), tb_.get("belirgin"), tb_.get("alinan"), len(yeni_m),
                             time.time() - bas, (", neden: " + bilgi_m["neden"]) if bilgi_m["neden"] else ""),
                          flush=True)
                    birimler = list(birimler) + yeni_m
                    sor = list(sor) + yeni_m
                    eksik = list(eksik) + yeni_m
                    with _IS_KILIT:
                        _ISLER[kimlik].update(model_cift=on_m, model_bilgi=bilgi_m, toplam=len(sor),
                                              grup_sayim=grup_sayimi(birimler),
                                              olcum_toplam=len(eksik), sorulan=[b["id"] for b in sor],
                                              evre="olcum" if eksik else "birim")
                except Exception as e:      # pylint: disable=broad-except
                    import traceback
                    iz = traceback.format_exc()
                    print("02.2 model çiftleri bulunamadı: %s" % iz[-2000:], flush=True)
                    with _IS_KILIT:
                        _ISLER[kimlik].update(model_cift=[], model_bilgi={"neden": _hata_ozeti(e, iz)},
                                              evre="olcum" if eksik else "birim")
            if eksik:
                # Olcum hatasi isi durdurmaz: dil modeli olcumsuz karar verir.
                try:
                    veri = veri_getir()
                    bas = time.time()
                    katki.update(katki_olc(veri[0], eksik, veri[1], veri[2], model_turu, segmentler,
                                           katki, olc_ilerle, sinir, None, ara_yaz))
                    ara_yaz(None, None, True)
                    print("02.2 katkı ölçümü: %d grup, %.0f sn" % (len(eksik), time.time() - bas),
                          flush=True)
                except Exception as e:      # pylint: disable=broad-except
                    import traceback
                    iz = traceback.format_exc()
                    print("02.2 katkı ölçümü yapılamadı: %s" % iz[-2500:], flush=True)
                    with _IS_KILIT:
                        _ISLER[kimlik]["olcum_hata"] = _hata_ozeti(e, iz)
            if veri_al and birlikte_eksik(birimler, katki, sinir):
                # BIRLIKTE OLCUM: hata isi durdurmaz (kararlar kendi kaynaklarina gore olcumle kalir).
                with _IS_KILIT:
                    _ISLER[kimlik].update(evre="birlikte", birlikte_biten=0, birlikte_toplam=len(birimler))

                def bir_ilerle(biten, toplam):
                    with _IS_KILIT:
                        _ISLER[kimlik].update(birlikte_biten=biten, birlikte_toplam=toplam)
                try:
                    veri = veri_getir()
                    set_al = getattr(veri_al, "setler", None)
                    bir_sonuc, bir_bilgi = birlikte_olc(veri[0], birimler, katki, veri[1], veri[2], sinir,
                                                        bir_ilerle, ek_kolonlar,
                                                        setler_getir(),
                                                        getattr(veri_al, "donem", None))
                    print("02.2 birlikte ölçüm: %s ham kolon, %s aday, modelin kullandığı %s, yeni bilgi veren "
                          "%s, tekrar %s, son elemede düşen %s, C-value %s -> %s, %s sn%s"
                          % (bir_bilgi["kolon"], bir_bilgi["aday"], bir_bilgi["kullanilan"], bir_bilgi["degerli"],
                             bir_bilgi["tekrar"], bir_bilgi["elenen"], bir_bilgi["taban_c"], bir_bilgi["son_c"],
                             bir_bilgi["sure"], (", neden: " + bir_bilgi["neden"]) if bir_bilgi["neden"] else ""),
                          flush=True)
                    if ornek_bilgi:
                        bir_bilgi["ornek"] = dict(ornek_bilgi)
                    with _IS_KILIT:
                        _ISLER[kimlik].update(birlikte=bir_sonuc, birlikte_bilgi=bir_bilgi)
                    # NESILLER: yeni bilgi veren uretilmis kolonlar yeniden girdi olur. Onceki olcumun
                    # nesil birimleri gecersizdir (1. nesil yeniden olculdu): atilir, yenileri kurulur.
                    with _IS_KILIT:
                        _ISLER[kimlik].update(evre="nesil", nesil_no=2)

                    def nesil_ilerle(no, asama):
                        with _IS_KILIT:
                            _ISLER[kimlik].update(nesil_no=no, nesil_asama=asama)
                    try:
                        eski_ = {b["id"] for b in birimler if b.get("katman")}
                        birimler = [b for b in birimler if not b.get("katman")]
                        sor = [b for b in sor if b["id"] not in eski_]
                        for i_ in eski_:
                            katki.pop(i_, None)
                        try:
                            if not DM_ES_ZAMANLI:
                                raise _SiraliCalis()
                            # Sorulacak metinler BURADA (ana is parcaciginda) kurulur: olcum kayitlarinin o
                            # anki hali; arka plandaki cagri yalniz hazir metni gonderir.
                            ogeler1 = [llm_ogesi(b, model_turu, katki) for b in sor]
                            erken_id = {b["id"] for b in sor}
                            with _IS_KILIT:
                                _ISLER[kimlik].update(es_zamanli=["birim"], toplam=len(sor),
                                                      sorulan=[b["id"] for b in sor])
                            erken = arkada(llm_mod.geleneksel_oneri_sec, ogeler1, katalog_metni(), list(segmentler),
                                           model_turu=model_turu, ilerleme=ilerle)
                        except _SiraliCalis:
                            erken, erken_id = None, set()
                        except Exception as e:      # pylint: disable=broad-except
                            erken, erken_id = None, set()
                            with _IS_KILIT:
                                _ISLER[kimlik]["es_zamanli"] = []
                            print("02.2 dil modeli erken başlatılamadı (sıralı sorulacak): %s" % str(e)[:200],
                                  flush=True)
                        yeni_n, nesiller = nesilleri_uret(veri[0], birimler, katki, bir_sonuc, veri[1], veri[2],
                                                          model_turu, segmentler, sinir, ek_kolonlar,
                                                          setler_getir(),
                                                          getattr(veri_al, "donem", None), nesil_ilerle,
                                                          next((a_["ad"] for a_ in reversed(bir_bilgi.get("ayar") or [])
                                                                if a_.get("sec2")), None)
                                                          or next((a_["ad"] for a_ in bir_bilgi.get("ayar") or []
                                                                   if a_.get("sec")), None))
                        bir_bilgi["nesil"] = nesiller
                        birimler = list(birimler) + yeni_n
                        sor = list(sor) + yeni_n
                        print("02.2 nesiller: %s" % "; ".join(
                            "%s. nesil: %s girdi kolon, %s grup, ağaçta %s / %s, doğrusalda %s / %s, %s sn"
                            % (x["no"], x["ebeveyn"], x["grup"], x["degerli"], x["aday"], x["dog_degerli"],
                               x["dog_aday"], x["sure"]) for x in nesiller) or "02.2 nesiller: girdi olacak kolon yok",
                              flush=True)
                        with _IS_KILIT:
                            _ISLER[kimlik].update(birlikte=bir_sonuc, birlikte_bilgi=bir_bilgi, katman=yeni_n,
                                                  toplam=len(sor), sorulan=[b["id"] for b in sor],
                                                  grup_sayim=grup_sayimi(birimler))
                    except Exception as e:      # pylint: disable=broad-except
                        import traceback
                        iz = traceback.format_exc()
                        print("02.2 nesiller üretilemedi: %s" % iz[-2500:], flush=True)
                        bir_bilgi["nesil_neden"] = _hata_ozeti(e, iz)
                        with _IS_KILIT:
                            _ISLER[kimlik].update(birlikte_bilgi=bir_bilgi, katman=[])
                except Exception as e:      # pylint: disable=broad-except
                    import traceback
                    iz = traceback.format_exc()
                    print("02.2 birlikte ölçüm yapılamadı: %s" % iz[-2500:], flush=True)
                    with _IS_KILIT:
                        _ISLER[kimlik].update(birlikte={}, birlikte_bilgi={"neden": _hata_ozeti(e, iz)})
            def ek_baslat():
                satirlar = [arasi_satiri(b) for b in birimler if b["tur"] in ("aile", "kolon")]
                mevcut = [b["ad"] for b in birimler if b["tur"] in ("cift", "grup")]
                return arkada(llm_mod.geleneksel_arasi_oner, satirlar, mevcut, model_turu)
            # EK ILISKILER de ayni anda sorulur: girdisi (gruplarin listesi) bu noktada kesindir,
            # kararlarin sonucunu beklemez. Sonucu kararlar bittikten sonra islenir.
            ek_erken = bool(arasi_sor and DM_ES_ZAMANLI)
            with _IS_KILIT:
                _ISLER[kimlik].update(evre="birim", katki=dict(katki), es_zamanli=["arasi"] if ek_erken else [])
            ek_is = ek_baslat() if ek_erken else None
            sonuc, kalan = {}, list(sor)
            if erken is not None:
                erken["is"].join()
                if "sonuc" in erken:
                    sonuc, hata = dict(erken["sonuc"][0] or {}), erken["sonuc"][1]
                    kalan = [b for b in sor if b["id"] not in erken_id]
                else:
                    print("02.2 dil modeli erken çağrısı tamamlanamadı (yeniden soruluyor): %s"
                          % str(erken.get("hata"))[:200], flush=True)
            if kalan:
                alinan0 = len(sonuc)
                ogeler = [llm_ogesi(b, model_turu, katki) for b in kalan]
                sonuc2, hata2 = llm_mod.geleneksel_oneri_sec(
                    ogeler, katalog_metni(), list(segmentler), model_turu=model_turu,
                    ilerleme=lambda n_, t_: ilerle(alinan0 + n_, t_))
                sonuc.update(sonuc2 or {})
                hata = hata or hata2
            with _IS_KILIT:
                _ISLER[kimlik]["sonuc"] = sonuc
            if arasi_sor:
                with _IS_KILIT:
                    _ISLER[kimlik].update(evre="arasi", es_zamanli=[])
                ek_is = ek_is or ek_baslat()
                ek_is["is"].join()
                if "hata" in ek_is:
                    raise ek_is["hata"]
                oneriler, h2 = ek_is["sonuc"]
                if oneriler and veri_al:
                    try:
                        yeni = arasi_ekle(birimler, oneriler, segmentler)
                        if yeni:
                            veri = veri_getir()
                            katki.update(katki_olc(veri[0], yeni, veri[1], veri[2], model_turu,
                                                   segmentler, katki, None, sinir))
                    except Exception as e:      # pylint: disable=broad-except
                        print("02.2 aileler arası ölçüm yapılamadı: %s" % str(e)[:200], flush=True)
                with _IS_KILIT:
                    _ISLER[kimlik].update(arasi=oneriler, katki=dict(katki))
                hata = hata or h2
        except Exception as e:      # pylint: disable=broad-except
            hata = "%s: %s" % (type(e).__name__, str(e)[:200])
            print("02.2 öneri işi hatası: %s" % hata, flush=True)
        with _IS_KILIT:
            _ISLER[kimlik].update(durum="bitti", hata=hata)

    threading.Thread(target=calis, daemon=True).start()
    return kimlik


def grup_sayimi(birimler):
    """Kolon gruplarinin tipe gore sayisi: {"toplam", "kolon", "aile", "cift"
    (kolon cifti ve alt kirilim grubu), "satir"}. Bekleme kartinda CANLI
    gosterilir: is sirasinda yeni ciftler bulundukca degisir."""
    s_ = {"toplam": len(birimler), "kolon": 0, "aile": 0, "cift": 0, "satir": 0, "nesil": 0}
    for b in birimler:
        t = b.get("tur")
        s_["nesil" if b.get("katman") else "cift" if t in ("cift", "grup") else t if t in s_ else "cift"] += 1
    return s_


def oneri_isi_durumu(kimlik):
    with _IS_KILIT:
        d = _ISLER.get(str(kimlik or ""))
        return None if d is None else dict(d)


def arasi_satiri(b):
    oz = b.get("ozet") or {}
    ek = ("pencereler (gün): %s" % ", ".join(str(g) for g in b["gunler"])) if b.get("gunler") \
        else ("%s değer" % oz.get("tekil") if b.get("tip") == "kategorik" else "")
    return "id=%s | %s | %s | ölçü: %s | istatistik: %s | %s | açıklama: %s" % (
        b["id"], b["ad"], "kategorik" if b.get("tip") == "kategorik" else "sayısal",
        b.get("olcu") or "-", b.get("istat") or "-", ek or "-", (b.get("aciklama") or "-")[:90])


def oneri_hesapla(birimler, segmentler, onceki=None, model_turu="agac"):
    """Eszamanli oneri (testler ve arka plan isi olmayan cagrilar):
    {id: {"sec", "param", "gerekce", "g1", "g2", "g3", "secilmeyen",
    "kaynak", "imza"}}."""
    cikti, sor = oneri_onbellek(birimler, onceki, model_turu)
    alinan = {}
    if sor:
        try:
            from fe_agent import llm as llm_mod
            alinan, _h = llm_mod.geleneksel_oneri_sec(
                [llm_ogesi(b, model_turu) for b in sor], katalog_metni(), segmentler,
                model_turu=model_turu)
        except Exception:
            alinan = {}
    return oneri_birlestir(birimler, cikti, alinan, model_turu, [b["id"] for b in sor])


HARIC_EN_COK = 2000          # bir donusumde disarida birakilabilecek kolon adi


def karar_dogrula(birimler, karar, segmentler, model_turu=None):
    """Gelen karari birimlerin mumkun kodlariyla (model turu verilmisse ona
    gore) suzer. "haric" (uretilmeyecek kolonlar) yalniz secili kodlarda kalir."""
    temiz = {}
    for b in birimler:
        k = (karar or {}).get(b["id"])
        if not isinstance(k, dict):
            continue
        mm = model_mumkun(b, model_turu) if model_turu else (b.get("mumkun") or [])
        sec, param = param_temizle([c for c in (k.get("sec") or []) if c in mm], k.get("param"),
                                   segmentler)
        haric = {}
        if isinstance(k.get("haric"), dict):
            for c, adlar in k["haric"].items():
                if c in sec and isinstance(adlar, (list, tuple)):
                    adlar = list(dict.fromkeys(str(a) for a in adlar if isinstance(a, str)))[:HARIC_EN_COK]
                    if adlar:
                        haric[c] = adlar
        temiz[b["id"]] = {"sec": sec, "param": param, "haric": haric}
    return temiz


# ---------------------------------------------------------------------------
# SOHBETTE TOPLU DEGISIKLIK: "uc kirpma istemiyorum" gibi genel istekler
# birim birim degil, kapsamla gelir; kod kapsama uyan butun birimlere
# genisletir. Dil modeli bir sey uretmezse ya da cevabi bos kalirsa kod
# mesajdan niyeti okur (donusum adi + istemiyorum / cikar / ekle gibi).
# ---------------------------------------------------------------------------
_ES_AD = {"kare": ["kare terimi", "polinom"], "isaret": ["işaret"], "sifir": ["sıfır bayrağı"], "esik": ["eşik"],
          "dilim": ["dilim", "eşit frekans"], "kova": ["kova"], "oran": ["ratio"], "fark": ["delta"],
          "norm": ["normalize oran", "normalize"], "buyume": ["büyüme"], "egim": ["eğim", "trend"],
          "dk": ["değişkenlik"], "onehot": ["one-hot", "onehot", "gölge değişken"], "woe": ["woe"],
          "hedef_ort": ["hedef ortalaması", "target encoding"], "frekans": ["frekans"],
          "oran_tum": ["bütün pencere çiftleri", "bütün çiftler"], "donem": ["dönem parçaları"],
          "donem_pay": ["dönem payları"], "donem_oran": ["dönem oranları"], "eksik_sayi": ["eksik sayısı"],
          "yogunlasma": ["yoğunlaşma", "hhi"], "segment": ["segment içi"], "grup_oran": ["segment medyanı"]}
_HAYIR = ("istemiyorum", "istemem", "olmasın", "olmasin", "çıkar", "cikar", "kaldır", "kaldir", "sil",
          "kullanma", "gerek yok", "gereksiz", "yapma", "iptal")
_EVET = ("ekle", "istiyorum", "olsun", "kullan", "uygula", "yap")


def _kucuk(t):
    return str(t or "").replace("I", "ı").replace("İ", "i").lower()


_EK = r"(?:y?[ıiuü]|[ıiuü]n|y?[ae]|d[ae]n|t[ae]n|l[ae]r[ıi]?|s[ıi]n[ıi]?|n[ıi]n|y[ıi]|n[ıi])?"
_HARF = "a-zçğıöşü"


_YAPILDI = re.compile(r"(eklen(di|miştir|mistir)|kaldırıl(dı|mıştır)|çıkarıl(dı|mıştır)|uygulan(dı|mıştır)|"
                      r"silin(di|miştir)|değiştiril(di|miştir)|ekledim|kaldırdım|çıkardım|uyguladım)", re.I)
_ONAY = re.compile(r"^\s*(evet|olur|tamam|tamamdır|kabul|onayla|onaylıyorum|uygula|uygulayalım|ekle|ekleyelim|"
                   r"çıkar|çıkaralım|kaldır|yap|yapalım|katılıyorum|aynen)\b.{0,25}$", re.I | re.S)


def yapildi_der(metin):
    """Cevap bir degisikligin YAPILDIGINI soyluyor mu."""
    return bool(_YAPILDI.search(str(metin or "")))


def eylem_mi(mesaj):
    """Mesaj bir ekleme ya da cikarma istiyor mu."""
    m = _kucuk(mesaj)
    return any(re.search("(?<![%s])%s" % (_HARF, x), m) for x in _HAYIR + _EVET)


def onay_mi(mesaj):
    """Kisa onay mesaji mi ("evet", "ekle bence de")."""
    return bool(_ONAY.match(_kucuk(mesaj)))


def niyet_bul(mesaj, coklu=False):
    """Mesajdan kod ile toplu niyet: [{"islem", "kodlar", "kapsam", "neden"}]
    ya da []. Yalniz TEK bir donusum adi ve acik bir fiil (istemiyorum,
    cikar, ekle gibi) birlikte gecerse; birden cok ad ya da karisik istek
    dil modeline birakilir."""
    m = _kucuk(mesaj)
    eslesme = {}                      # ifade -> ilk kod (katalog sirasi)
    for k, a, _g, _c in KATALOG:
        adlar = [_kucuk(re.sub(r"\s*\(.*?\)", "", a)), _kucuk(re.sub(r"\s*\(.*?\)", "", ESKI_AD.get(k, "")))] \
            + [_kucuk(x) for x in _ES_AD.get(k, [])]
        for x in adlar:
            if len(x) >= 3 and re.search("(?<![%s])%s%s(?![%s])" % (_HARF, re.escape(x), _EK, _HARF), m):
                eslesme.setdefault(x, k)
    # Baska bir eslesen ifadenin parcasi olan ifade sayilmaz ("oran" ve "normalize oran").
    ifadeler = [x for x in eslesme if not any(x != y and x in y for y in eslesme)]
    kodlar = list(dict.fromkeys(eslesme[x] for x in ifadeler))
    if not kodlar or (len(kodlar) != 1 and not coklu):
        return []
    hayir = any(re.search("(?<![%s])%s" % (_HARF, x), m) for x in _HAYIR)
    evet = any(re.search("(?<![%s])%s" % (_HARF, x), m) for x in _EVET)
    if hayir == evet:
        return []
    return [{"islem": "cikar" if hayir else "ekle", "kodlar": kodlar, "kapsam": {}, "param": {},
             "neden": "Mesajınızdan okundu."}]


def toplu_genislet(birimler, karar, toplu, model_turu, segmentler=()):
    """Toplu kayitlari birim degisikliklerine cevirir. Doner: [{"toplu":
    True, "ids", "ekle", "cikar", "param", "neden", "kapsam_metni",
    "atlanan"}]; yalniz etkisi olan birimler."""
    cikti = []
    for t in toplu or []:
        kap = t.get("kapsam") or {}
        turler = set(kap.get("tur") or [])
        asamalar = {int(x) for x in (kap.get("asama") or []) if str(x).isdigit()}
        ad = _kucuk(kap.get("ad") or "")
        tip = kap.get("tip")
        ids, atlanan = [], 0
        for b in birimler:
            if turler and b["tur"] not in turler:
                continue
            if asamalar and (b.get("asama") or birim_asamasi(b)) not in asamalar:
                continue
            if ad and ad not in _kucuk(b["ad"]) and not any(ad in _kucuk(k) for k in b["kolonlar"]):
                continue
            if tip and b.get("tip") != tip:
                continue
            sec = set(((karar or {}).get(b["id"]) or {}).get("sec") or [])
            mm = set(model_mumkun(b, model_turu))
            if t["islem"] == "cikar":
                if sec & set(t["kodlar"]):
                    ids.append(b["id"])
            else:
                ekle_ = [c for c in t["kodlar"] if c in mm and c not in sec]
                ekle_, _p = param_temizle(ekle_, t.get("param"), segmentler)
                if ekle_:
                    ids.append(b["id"])
                elif any(c in (b.get("mumkun") or []) and c not in mm for c in t["kodlar"]):
                    atlanan += 1             # birimde olur ama bu model turunde gereksiz
        if not ids and not atlanan:
            continue
        ks = []
        if turler and turler < set(_TUR_ADI):
            ks.append(", ".join(_TUR_ADI[x] for x in sorted(turler) if x in _TUR_ADI))
        if asamalar and asamalar < {1, 2, 3}:
            ks.append("%s. aşama" % " ve ".join(str(x) for x in sorted(asamalar)))
        if ad:
            ks.append("adında «%s»" % kap.get("ad"))
        if tip:
            ks.append(tip)
        cikti.append({"toplu": True, "ids": ids, "ekle": t["kodlar"] if t["islem"] == "ekle" else [],
                      "cikar": t["kodlar"] if t["islem"] == "cikar" else [],
                      "param": t.get("param") or {}, "neden": t.get("neden") or "",
                      "kapsam_metni": ", ".join(ks) or "bütün gruplar", "atlanan": atlanan})
    return cikti


_TUR_ADI = {"kolon": "tek kolonlar", "aile": "pencere aileleri", "cift": "kolon çiftleri",
            "grup": "kolon grupları", "satir": "satır düzeyi"}


def _ort(v):
    return sum(v) / len(v) if v else None


def katki_etkisi(d, katki):
    """Toplu degisikligin olcume gore etkisi (tek cumle, sayilarla)."""
    katki = katki or {}
    kodlar = d.get("cikar") or d.get("ekle") or []
    deg, art = [], []
    for i in d.get("ids") or []:
        for c in kodlar:
            m = ((katki.get(i) or {}).get("kodlar") or {}).get(c)
            if not m:
                continue
            if m.get("artis") is not None:
                art.append((m["artis"], i))
            if katki_degerli(m):
                deg.append((m.get("artis") if m.get("artis") is not None else m.get("iv") or 0, i))
    if not art and not deg:
        return "Bu gruplarda bu dönüşüm ölçülmedi."
    olculen = len({i for _a, i in art}) or len({i for _a, i in deg})
    t = "Ölçüm (eğitim satırları): %s grupta ölçüldü" % olculen
    if art:
        en = max(art)
        t += ", kaynağa göre IV artışı ortalama %s, en çok %s" % (_artis_yaz(_ort([a for a, _i in art])),
                                                                 _artis_yaz(en[0]))
    if d.get("cikar"):
        if deg:
            t += ". Dikkat: %s grupta ölçüme göre yeni bilgi taşıyor (en çok %s); çıkarınca bu bilgi kaybolur." % (
                len(deg), _artis_yaz(max(deg)[0]))
        else:
            t += ". Hiçbir grupta ölçüme göre yeni bilgi taşımıyor; çıkarmak bilgi kaybettirmez."
    else:
        t += ". %s grupta ölçüme göre yeni bilgi taşıyor." % len(deg) if deg else \
            ". Hiçbir grupta belirgin katkı ölçülmedi; eklemek kolon sayısını artırır."
    return t


def katki_tara(birimler, karar, katki, model_turu, segmentler=(), yon="ekle", sapma=None):
    """Olcume gore toplu oneriler, donusum basina bir kayit.
    yon "ekle": secili olmayan ama yeni bilgi tasiyan (secili bir
    donusumle ayni sirada olmayan) kodlar. yon "cikar": secili ama olcume
    gore yeni bilgi tasimayan ya da secili baska bir donusumle ayni sirada
    olan (IV'si dusuk olan) kodlar."""
    katki = katki or {}
    grup = {}
    for b in birimler:
        k = (katki.get(b["id"]) or {}).get("kodlar") or {}
        if not k:
            continue
        sec = list(((karar or {}).get(b["id"]) or {}).get("sec") or [])
        mm = set(katki_kodlari(b, model_turu))
        if yon == "ekle":
            # Kullanicinin bu birimden cikardigi donusum yeniden onerilmez.
            cikan = set(((sapma or {}).get(b["id"]) or {}).get("cikar") or [])
            adaylar = sorted([c for c in mm if c not in sec and c not in cikan and katki_degerli(k.get(c))],
                             key=lambda c: -(k[c].get("iv") or 0))
            tut = [c for c in sec if c in k]
            for c in adaylar:
                if any(x in (k[c].get("benzer") or {}) for x in tut):
                    continue                     # secili biriyle ayni bilgi
                tut.append(c)
                grup.setdefault(c, []).append((b["id"], k[c]))
        else:
            for c in sec:
                m = k.get(c)
                if not m:
                    continue
                ust = [x for x in (m.get("benzer") or {}) if x in sec and (k.get(x) or {}).get("iv", 0) > m.get("iv", 0)]
                if ust or not katki_degerli(m):
                    grup.setdefault(c, []).append((b["id"], m))
    cikti = []
    for c, lst in sorted(grup.items(), key=lambda x: -len(x[1])):
        art = [m.get("artis") for _i, m in lst if m.get("artis") is not None]
        ivs = [m.get("iv") for _i, m in lst if m.get("iv") is not None]
        if yon == "ekle":
            neden = "Ölçüme göre yeni bilgi: IV artışı ortalama %s, en çok %s." % (
                _artis_yaz(_ort(art)), _artis_yaz(max(art))) if art else \
                "Ölçüme göre hedefle ilişkili: IV ortalama %s." % _iv_yaz(_ort(ivs))
        else:
            neden = "Ölçüme göre yeni bilgi yok ya da seçili başka bir dönüşümle aynı sırada: IV artışı ortalama %s." % (
                _artis_yaz(_ort(art)) if art else "-")
        cikti.append({"toplu": True, "ids": [i for i, _m in lst], "ekle": [c] if yon == "ekle" else [],
                      "cikar": [c] if yon != "ekle" else [], "param": {}, "neden": neden,
                      "kapsam_metni": "ölçüme göre seçilen gruplar", "atlanan": 0})
    return cikti


_TARA_EKLE = ("değer kat", "deger kat", "katkı", "katki", "fayda", "iyileştir", "ekstra", "eksik kal",
              "işe yarayan", "bilgi taşıyan", "bilgi katan")
_TARA_CIKAR = ("değer katmayan", "katkısız", "gereksiz", "işe yaramayan", "bilgi katmayan", "tekrar eden",
               "aynı bilgi")


def analiz_niyeti(mesaj):
    """Olcume dayali tarama istegi: "ekle" (deger katanlari ekle), "cikar"
    (deger katmayanlari cikar) ya da None."""
    m = _kucuk(mesaj)
    if any(x in m for x in _TARA_CIKAR) and any(x in m for x in ("çıkar", "kaldır", "ele", "temizle", "sil")):
        return "cikar"
    if any(x in m for x in _TARA_EKLE) and any(x in m for x in ("ekle", "bak", "var mı", "öner", "bul", "neler")):
        return "ekle"
    return None


def toplu_cevap(degisiklikler, katki=None):
    """Dil modelinin cevabi yoksa degisikliklerden kisa cevap."""
    par = []
    for d in degisiklikler:
        adlar = ", ".join(KATALOG_HARITA[c]["ad"] for c in (d.get("cikar") or d.get("ekle") or []))
        if not d.get("toplu"):
            continue
        atla = ("%s grupta bu model türünde gereksiz olduğu için eklenmez" % d["atlanan"]) \
            if d.get("atlanan") else ""
        if not d["ids"]:
            par.append("%s hiçbir gruba eklenemiyor: %s." % (adlar, atla or "uygun birim yok"))
            continue
        par.append("Öneri: %s %s %s (%s)%s. %s" % (
            adlar, "%s gruptan" % len(d["ids"]) if d.get("cikar") else "%s gruba" % len(d["ids"]),
            "çıkarılsın" if d.get("cikar") else "eklensin", d["kapsam_metni"], ("; " + atla) if atla else "",
            katki_etkisi(d, katki) if katki is not None else ""))
    if not par:
        return ""
    yap = any(d.get("toplu") and d["ids"] for d in degisiklikler)
    return "\n".join(p_.strip() for p_ in par) + (
        "\nPlan henüz değişmedi; Uygula'ya basınca kararlara aktarılır." if yap else "")


def plan_satirlari(birimler, karar, model_turu="agac", mesaj="", en_cok=900, katki=None):
    """Sohbet icin plan: butun birimler kisa (id | ad | secili); mesajda
    adi ya da kolonu gecen birimler ayrintili (aciklama, sayilar, mumkun)."""
    m = str(mesaj or "").upper()
    tok = set(re.findall(r"[A-Z0-9_]{3,}", m))
    satirlar, ayrinti = [], []
    for b in birimler[:en_cok]:
        k = (karar or {}).get(b["id"]) or {}
        satirlar.append("%s | %s | seçili: %s" % (b["id"], b["ad"], ", ".join(k.get("sec") or []) or "yok"))
        if b["ad"].upper() in m or any(x.upper() in tok for x in b["kolonlar"][:40]) \
                or any(t in b["ad"].upper() for t in tok if len(t) >= 5):
            if len(ayrinti) < 40:
                ayrinti.append("%s | %s | açıklama: %s | sayılar: %s | mümkün: %s | ölçüm: %s" % (
                    b["id"], b["ad"], (b.get("aciklama") or "")[:120], ozet_metni(b),
                    ", ".join(model_mumkun(b, model_turu)),
                    katki_metni((katki or {}).get(b["id"]), b, model_turu) or "yok"))
    if len(birimler) > en_cok:
        satirlar.append("(+%d grup daha)" % (len(birimler) - en_cok))
    return satirlar, ayrinti


def kolon_sayisi(b, sec, haric=None):
    """Birimde secilen donusumlerin uretecegi kolon sayisi (tahmin);
    haric ({kod: [kolon adi]}) verilirse disarida birakilanlar dusulur."""
    n = len(b["kolonlar"])
    t = -sum(len((haric or {}).get(c) or []) for c in sec or [])
    for c in sec or []:
        g = KATALOG_HARITA[c]["grup"]
        if b["tur"] == "satir":
            t += 2
        elif c == "yogunlasma":
            t += 2 * len(b.get("gruplar") or [1])
        elif g in ("cift", "kxs"):
            t += len(b.get("ciftler") or [1])
        elif c == "tarih_parca":
            t += 5 * n
        elif c == "metin_bicim":
            t += 3 * n
        elif c in ("oran", "fark", "norm", "buyume"):
            t += n - 1
        elif c in ("egim", "dk", "ardisik", "en_yogun"):
            t += 1
        elif c in ("oran_tum", "fark_tum", "toplam_tum", "carpim_tum"):
            t += n * (n - 1) // 2
        elif c in ("donem", "donem_oran"):
            t += n - 1
        elif c == "donem_pay":
            t += n
        elif c == "onehot":
            t += min((b.get("ozet") or {}).get("tekil") or 0, ONEHOT_EN_COK)
        elif c == "segment":
            t += 2 * n
        elif c == "grup_oran":
            t += n
        else:
            t += n
    return max(0, t)
