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


def gun_numaralari(ad):
    """ad: "resmi_tatil" | "dini_bayram" | "bayram_oncesi" -> Julyen gun numaralari (sirali)."""
    liste = {"resmi_tatil": resmi_tatiller, "dini_bayram": dini_bayramlar, "bayram_oncesi": bayram_oncesi}[ad]()
    return [gun_no(t) for t in liste]


def kapsam_metni():
    return "%d - %d yılları" % (ILK_YIL, SON_YIL)
