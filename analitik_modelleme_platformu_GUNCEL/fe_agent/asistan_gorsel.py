# -*- coding: utf-8 -*-
"""fe_agent/asistan_gorsel.py - ASISTAN SOHBETINDEKI YUVARLAK GORSELLER: kullanicinin sectigi yuz ve gorsel ayari.

NE
  Asistan penceresinde her mesajin yaninda yuvarlak bir gorsel durur: asistaninki robot, kullanicininki «kisiler»
  gorselindeki (izgara: sutun x satir yuz) yuzlerden biri. Bu modul iki seyi saklar:

  1) KULLANICININ SECTIGI YUZ (herkes kendi icin): secim yapilmadiysa yuz her acilista rastgele gelir; kullanici bir yuz
     secince hep o yuzle sohbet eder. Secim kullaniciya ozeldir:
       /kisisel_kayitlar/<kullanici>/tercihler.json      {"asistan_yuzu": 9}
  2) GORSEL AYARI (yalniz YONETICI; herkes icin gecerli): her yuzun ve robotun yuvarlaga nasil oturdugu (kesim). Kayit
     yoksa ekrandaki kod kendi varsayilan degerlerini kullanir.
       /ortak_bilgiler/asistan_gorselleri.json           {"izgara": [5, 3], "robot": [cx, cy, s], "yuzler": {"0": [cx, cy, s]}}

  Bir kesim uc sayidir: [cx, cy, s] (karenin merkezi hucrenin genisliginin / yuksekliginin cx / cy kati, kenari hucre
  genisliginin s kati). Yoneticinin kim oldugunu SUNUCU belirler (webapp/backend.py); istemciden alinmaz.
  Dil modeli burada kullanilmaz.
"""
import json
import math
import re
import time

from fe_agent import hafiza_duzeni
from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

KESIM_DOSYASI = "/ortak_bilgiler/asistan_gorselleri.json"
TERCIH_DOSYASI = "tercihler.json"
IZGARA_EN_COK = 12              # izgaranin bir kenarinda en cok yuz
_KULLANICI = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
YETKI_YOK = "Görsel ayarını yalnız yönetici değiştirebilir."


def _tercih_yolu(kullanici):
    if not _KULLANICI.match(str(kullanici or "")):
        raise AdimHatasi("Kullanıcı kimliği alınamadı; sayfayı yenileyip yeniden deneyin.")
    return "%s/%s/%s" % (hafiza_duzeni.KISISEL_KLASOR, kullanici, TERCIH_DOSYASI)


def _tam(deger):
    """Tam sayi mi (bool, ondalikli sayi ve metin degil)? Degilse None."""
    if isinstance(deger, bool) or not isinstance(deger, (int, float)):
        return None
    return int(deger) if float(deger) == int(deger) else None


def _kesim(deger):
    """Gecerli kesim [cx, cy, s] (uc sonlu sayi; s > 0); degilse None. Sayilar binde bire yuvarlanir."""
    if not isinstance(deger, (list, tuple)) or len(deger) != 3:
        return None
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in deger):
        return None
    cx, cy, s = (round(float(v), 3) for v in deger)
    if not (-2.0 <= cx <= 3.0 and -2.0 <= cy <= 3.0 and 0.02 <= s <= 6.0):
        return None
    return [cx, cy, s]


def kesim_dogrula(ham):
    """Istemciden gelen gorsel ayarini sadelestirir; bozuksa AdimHatasi. Doner: {"izgara", "robot", "yuzler"}."""
    if not isinstance(ham, dict):
        raise AdimHatasi("Görsel ayarı okunamadı.")
    izgara = ham.get("izgara")
    if not isinstance(izgara, (list, tuple)) or len(izgara) != 2 or any(_tam(v) is None or not 1 <= _tam(v) <= IZGARA_EN_COK for v in izgara):
        raise AdimHatasi("Görsel ayarı okunamadı (ızgara).")
    izgara = [_tam(izgara[0]), _tam(izgara[1])]
    robot = None
    if ham.get("robot") is not None:
        robot = _kesim(ham.get("robot"))
        if robot is None:
            raise AdimHatasi("Görsel ayarı okunamadı (asistanın görseli).")
    yuzler = {}
    ham_yuz = ham.get("yuzler") or {}
    if not isinstance(ham_yuz, dict):
        raise AdimHatasi("Görsel ayarı okunamadı (yüzler).")
    for anahtar, deger in ham_yuz.items():
        if not re.match(r"^\d{1,3}$", str(anahtar)) or int(anahtar) >= izgara[0] * izgara[1]:
            raise AdimHatasi("Görsel ayarı okunamadı (yüz numarası).")
        k = _kesim(deger)
        if k is None:
            raise AdimHatasi("Görsel ayarı okunamadı (%d. yüz)." % (int(anahtar) + 1))
        yuzler[str(int(anahtar))] = k
    return {"izgara": izgara, "robot": robot, "yuzler": dict(sorted(yuzler.items(), key=lambda x: int(x[0])))}


def kesim_oku():
    """Yoneticinin kaydettigi gorsel ayari; yoksa ya da bozuksa None (ekran kendi varsayilanini kullanir)."""
    ham = ks._hafiza_dosya_oku(KESIM_DOSYASI)
    try:
        return kesim_dogrula(ham) if isinstance(ham, dict) else None
    except AdimHatasi:
        return None


def kesim_kaydet(ham, yonetici):
    if not yonetici:
        raise AdimHatasi(YETKI_YOK)
    kesim = kesim_dogrula(ham)
    if not ks._hafiza_dosya_yaz(KESIM_DOSYASI, json.dumps(dict(kesim, zaman=time.time()), ensure_ascii=False, indent=1)):
        raise AdimHatasi("Görsel ayarı saklanamadı (kayıt klasörüne yazılamadı).")
    return kesim


def kesim_sil(yonetici):
    """Kaydi kaldirir: herkes icin ekrandaki varsayilan degerlere donulur."""
    if not yonetici:
        raise AdimHatasi(YETKI_YOK)
    if ks._hafiza_dosya_oku(KESIM_DOSYASI) is not None and not ks._hafiza_dosya_sil(KESIM_DOSYASI):
        raise AdimHatasi("Görsel ayarı kaldırılamadı.")


def yuz_oku(kullanici):
    """Kullanicinin sectigi yuzun sirasi (0'dan); secim yoksa None."""
    t = ks._hafiza_dosya_oku(_tercih_yolu(kullanici))
    no = _tam(t.get("asistan_yuzu")) if isinstance(t, dict) else None
    return no if no is not None and 0 <= no < IZGARA_EN_COK * IZGARA_EN_COK else None


def yuz_sec(kullanici, no):
    """Kullanicinin yuzunu saklar. no None ise secim kalkar (yuz her acilista rastgele gelir)."""
    yol = _tercih_yolu(kullanici)
    if no is not None:
        no = _tam(no)
        if no is None or not 0 <= no < IZGARA_EN_COK * IZGARA_EN_COK:
            raise AdimHatasi("Bu görsel seçilemedi.")
    t = ks._hafiza_dosya_oku(yol)
    t = dict(t) if isinstance(t, dict) else {}
    if no is None:
        t.pop("asistan_yuzu", None)
    else:
        t["asistan_yuzu"] = no
    if not ks._hafiza_dosya_yaz(yol, json.dumps(t, ensure_ascii=False, indent=1)):
        raise AdimHatasi("Seçiminiz saklanamadı (kayıt klasörüne yazılamadı).")
    return no


def islem(kullanici, yonetici, ad, govde):
    """Asistan penceresinden gelen tek istek. Doner: {"yuz", "kesim", "yonetici"}."""
    govde = govde or {}
    if ad == "yuz_sec":
        yuz_sec(kullanici, govde.get("no"))
    elif ad == "kesim_kaydet":
        kesim_kaydet(govde.get("kesim"), yonetici)
    elif ad == "kesim_sil":
        kesim_sil(yonetici)
    elif ad != "oku":
        raise AdimHatasi("Bilinmeyen işlem.")
    try:
        yuz = yuz_oku(kullanici)
    except AdimHatasi:
        yuz = None
    return {"yuz": yuz, "kesim": kesim_oku(), "yonetici": bool(yonetici)}
