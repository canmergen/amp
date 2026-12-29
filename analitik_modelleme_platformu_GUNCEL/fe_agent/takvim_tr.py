# -*- coding: utf-8 -*-
"""fe_agent/takvim_tr.py - RESMI TATIL VE DINI BAYRAM TAKVIMI (Turkiye).

Soru: «Islem tatilde mi, bayramda mi, bayram oncesinde mi yapildi?»
Kullanan: fe_agent/degisken_uretim.py («takvim» suzgec boyutu). Tatil gunleri sorguya GUN SIRA NUMARASI (Julyen gun) olarak
yazilir; her veritabaninda ayni calisir, tabloya kolon eklenmez.

Icerik:
  SABIT_TATILLER : her yil ayni gune gelen resmi tatiller (ay, gun, hangi yildan beri, adi)
  RAMAZAN_ILK    : Ramazan Bayrami'nin 1. gunu (bayram 3 gundur)
  KURBAN_ILK     : Kurban Bayrami'nin 1. gunu (bayram 4 gundur)
Dini bayram gunleri her yil yaklasik 11 gun one gelir; bu yuzden yil yil yazilidir. ILK_YIL - SON_YIL arasi vardir; bu
araligin disindaki tarihler «tatil degil» sayilir (yeni yil eklemek icin iki listeye birer satir yazmak yeter). Gecmis
yillar yasanmis tarihlerdir; ileriki yillar dini takvimin hesabidir (ay gozlemine gore bir gun oynayabilir).
Arife gunleri ve hafta sonuna baglanan idari izinler tatil sayilmaz (yil yil degisir).

TURETILEN GUN LISTELERI (hepsi yukaridaki listelerden ve takvim kurallarindan HESAPLANIR; internete cikilmaz):
  arife            : dini bayramin 1. gununden onceki gun
  bayram_sonrasi   : dini bayramin son gununden sonraki BAYRAM_SONRASI_GUN gun
  ramazan_ayi      : Ramazan Bayrami'nin 1. gununden onceki RAMAZAN_AYI_GUN gun (ay 29 ya da 30 gundur: ilk gun bir gun oynayabilir)
  kopru            : tatille hafta sonu arasinda kalan is gunu (sali tatilse pazartesi, persembe tatilse cuma)
  ay_son3          : her ayin son 3 gunu (ayin uzunluguna gore: 28 / 29 / 30 / 31)
  efsane_cuma      : kasimin dorduncu persembesinden sonraki cuma ve o hafta (pazartesi - sonraki pazartesi)
  ozel_gun         : Sevgililer Gunu (14 Subat), Anneler Gunu (mayisin 2. pazari), Babalar Gunu (haziranin 3. pazari) ve onceki 6 gun
  paskalya         : Paskalya pazari (Gregoryen hesap) ile onceki cuma - sonraki pazartesi
AY-GUN ARALIKLARI (AY_GUN_ARALIKLARI; her yil ayni: sorguya ay * 100 + gun olarak yazilir, liste gerekmez). Okul tatili
donemleri YAKLASIKTIR: okullarin kapanis ve acilis gunu yil yil degisir, aralik bu gunleri kapsayacak genislikte secildi.
"""
from __future__ import unicode_literals

import datetime

ILK_YIL, SON_YIL = 2008, 2032
JULYEN_FARK = 1721425           # date.toordinal() + JULYEN_FARK = Julyen gun numarasi (adim_donusum._gun_sql ile ayni sayi)
SABIT_TATILLER = ((1, 1, 0, "Yılbaşı"), (4, 23, 0, "Ulusal Egemenlik ve Çocuk Bayramı"), (5, 1, 2009, "Emek ve Dayanışma Günü"),
                  (5, 19, 0, "Atatürk'ü Anma, Gençlik ve Spor Bayramı"), (7, 15, 2017, "Demokrasi ve Millî Birlik Günü"),
                  (8, 30, 0, "Zafer Bayramı"), (10, 29, 0, "Cumhuriyet Bayramı"))
RAMAZAN_GUN, KURBAN_GUN = 3, 4
BAYRAM_ONCESI_GUN = 7           # «bayram oncesi»: bayramin 1. gununden onceki bu kadar gun (arife dahil)
BAYRAM_SONRASI_GUN = 7          # «bayram sonrasi»: bayramin son gununden sonraki bu kadar gun
RAMAZAN_AYI_GUN = 29            # «Ramazan ayi»: Ramazan Bayrami'nin 1. gununden onceki bu kadar gun
OZEL_GUN_ONCESI = 7             # «ozel gun»: gunun kendisi dahil bu kadar gun
AY_SON_GUN = 3                  # «ayin son gunleri»
# AY-GUN ARALIKLARI: ad -> ((bas, bit), ...) ; deger = ay * 100 + gun (ikisi de DAHIL). Yil donen aralik iki parca yazilir.
AY_GUN_ARALIKLARI = {"okul_yaz": ((620, 910),), "yariyil": ((120, 207),), "kasim": ((1101, 1130),), "yil_alis": ((1215, 1231),),
                     "okul_don": ((820, 920),), "noel": ((1224, 1231), (101, 101)),
                     "kis": ((1201, 1231), (101, 229)), "ilkbahar": ((301, 531),), "yaz": ((601, 831),), "sonbahar": ((901, 1130),)}
RAMAZAN_ILK = ("2008-09-30", "2009-09-20", "2010-09-09", "2011-08-30", "2012-08-19", "2013-08-08", "2014-07-28", "2015-07-17",
               "2016-07-05", "2017-06-25", "2018-06-15", "2019-06-04", "2020-05-24", "2021-05-13", "2022-05-02", "2023-04-21",
               "2024-04-10", "2025-03-30", "2026-03-20", "2027-03-09", "2028-02-26", "2029-02-14", "2030-02-04", "2031-01-24",
               "2032-01-14")
KURBAN_ILK = ("2008-12-08", "2009-11-27", "2010-11-16", "2011-11-06", "2012-10-25", "2013-10-15", "2014-10-04", "2015-09-24",
              "2016-09-12", "2017-09-01", "2018-08-21", "2019-08-11", "2020-07-31", "2021-07-20", "2022-07-09", "2023-06-28",
              "2024-06-16", "2025-06-06", "2026-05-27", "2027-05-16", "2028-05-05", "2029-04-24", "2030-04-13", "2031-04-02",
              "2032-03-22")


def _gun(metin):
    y, a, g = [int(x) for x in metin.split("-")]
    return datetime.date(y, a, g)


def gun_no(tarih):
    """Tarihin Julyen gun numarasi (sorgudaki gun sira numarasiyla ayni)."""
    return tarih.toordinal() + JULYEN_FARK


def resmi_tatiller():
    """Resmi tatil gunleri (ulusal bayramlar ve yilbasi): sirali tarih listesi."""
    return sorted(datetime.date(y, a, g) for y in range(ILK_YIL, SON_YIL + 1) for a, g, ilk, _ad in SABIT_TATILLER if y >= ilk)


def dini_bayramlar():
    """Ramazan ve Kurban Bayrami gunleri: sirali tarih listesi."""
    gunler = set()
    for liste, sure in ((RAMAZAN_ILK, RAMAZAN_GUN), (KURBAN_ILK, KURBAN_GUN)):
        for m in liste:
            gunler.update(_gun(m) + datetime.timedelta(days=i) for i in range(sure))
    return sorted(gunler)


def bayram_oncesi():
    """Dini bayramin 1. gununden onceki BAYRAM_ONCESI_GUN gun (bayram gunleri haric): sirali tarih listesi."""
    bayram = set(dini_bayramlar())
    gunler = set()
    for m in RAMAZAN_ILK + KURBAN_ILK:
        gunler.update(_gun(m) - datetime.timedelta(days=i) for i in range(1, BAYRAM_ONCESI_GUN + 1))
    return sorted(gunler - bayram)


def arife():
    """Dini bayramin 1. gununden onceki gun: sirali tarih listesi."""
    return sorted(set(_gun(m) - datetime.timedelta(days=1) for m in RAMAZAN_ILK + KURBAN_ILK) - set(dini_bayramlar()))


def bayram_sonrasi():
    """Dini bayramin son gununden sonraki BAYRAM_SONRASI_GUN gun: sirali tarih listesi."""
    gunler = set()
    for liste, sure in ((RAMAZAN_ILK, RAMAZAN_GUN), (KURBAN_ILK, KURBAN_GUN)):
        for m in liste:
            gunler.update(_gun(m) + datetime.timedelta(days=sure - 1 + i) for i in range(1, BAYRAM_SONRASI_GUN + 1))
    return sorted(gunler - set(dini_bayramlar()))


def ramazan_ayi():
    """Ramazan Bayrami'nin 1. gununden onceki RAMAZAN_AYI_GUN gun: sirali tarih listesi."""
    gunler = set()
    for m in RAMAZAN_ILK:
        gunler.update(_gun(m) - datetime.timedelta(days=i) for i in range(1, RAMAZAN_AYI_GUN + 1))
    return sorted(gunler)


def kopru_gunleri():
    """Tatille hafta sonu arasinda kalan IS GUNU: tatil saliysa pazartesi, persembeyse cuma (kendisi tatil degilse)."""
    tatil = set(resmi_tatiller()) | set(dini_bayramlar())
    gunler = set()
    for t in tatil:
        if t.weekday() == 1:
            gunler.add(t - datetime.timedelta(days=1))
        elif t.weekday() == 3:
            gunler.add(t + datetime.timedelta(days=1))
    return sorted(gunler - tatil)


def ay_son_gunleri():
    """Her ayin son AY_SON_GUN gunu: sirali tarih listesi."""
    gunler = []
    for y in range(ILK_YIL, SON_YIL + 1):
        for a in range(1, 13):
            son = (datetime.date(y + (a == 12), a % 12 + 1, 1) - datetime.timedelta(days=1))
            gunler += [son - datetime.timedelta(days=i) for i in range(AY_SON_GUN)]
    return sorted(gunler)


def _sira_gun(yil, ay, haftagunu, kacinci):
    """Ayin kacinci haftagunu (0 pazartesi .. 6 pazar)."""
    ilk = datetime.date(yil, ay, 1)
    return ilk + datetime.timedelta(days=(haftagunu - ilk.weekday()) % 7 + 7 * (kacinci - 1))


def efsane_cuma():
    """Kasimin dorduncu persembesinden sonraki cuma ve o hafta (pazartesi - sonraki pazartesi): sirali tarih listesi."""
    gunler = []
    for y in range(ILK_YIL, SON_YIL + 1):
        cuma = _sira_gun(y, 11, 3, 4) + datetime.timedelta(days=1)
        gunler += [cuma + datetime.timedelta(days=i) for i in range(-4, 4)]
    return sorted(gunler)


def ozel_gunler():
    """Sevgililer Gunu, Anneler Gunu (mayisin 2. pazari), Babalar Gunu (haziranin 3. pazari) ve onceki gunler (gunun
    kendisi dahil OZEL_GUN_ONCESI gun): sirali tarih listesi."""
    gunler = set()
    for y in range(ILK_YIL, SON_YIL + 1):
        for g in (datetime.date(y, 2, 14), _sira_gun(y, 5, 6, 2), _sira_gun(y, 6, 6, 3)):
            gunler.update(g - datetime.timedelta(days=i) for i in range(OZEL_GUN_ONCESI))
    return sorted(gunler)


def paskalya_pazari(yil):
    """Paskalya pazari (Gregoryen takvim; yaygin tam sayi hesabi)."""
    a, b, c = yil % 19, yil // 100, yil % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    ay, gun = (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1
    return datetime.date(yil, ay, gun)


def paskalya():
    """Paskalya tatili: onceki cuma - sonraki pazartesi (4 gun): sirali tarih listesi."""
    gunler = []
    for y in range(ILK_YIL, SON_YIL + 1):
        p_ = paskalya_pazari(y)
        gunler += [p_ + datetime.timedelta(days=i) for i in range(-2, 2)]
    return sorted(gunler)


LISTELER = {"resmi_tatil": resmi_tatiller, "dini_bayram": dini_bayramlar, "bayram_oncesi": bayram_oncesi, "arife": arife,
            "bayram_sonrasi": bayram_sonrasi, "ramazan_ayi": ramazan_ayi, "kopru": kopru_gunleri, "ay_son3": ay_son_gunleri,
            "efsane_cuma": efsane_cuma, "ozel_gun": ozel_gunler, "paskalya": paskalya}
_ONBELLEK = {}


def gun_numaralari(ad):
    """ad: LISTELER anahtari (or. "resmi_tatil", "arife", "kopru") -> Julyen gun numaralari (sirali)."""
    if ad not in _ONBELLEK:
        _ONBELLEK[ad] = tuple(gun_no(t) for t in LISTELER[ad]())
    return list(_ONBELLEK[ad])


def tatil_numaralari():
    """Resmi tatil + dini bayram gunlerinin Julyen gun numaralari («is gunu olmayan gun» icin; hafta sonu kosulla eklenir)."""
    return sorted(set(gun_numaralari("resmi_tatil")) | set(gun_numaralari("dini_bayram")))


def kapsam_metni():
    return "%d - %d yılları" % (ILK_YIL, SON_YIL)
