# -*- coding: utf-8 -*-
"""Webapp backend — tarayici ile fe_agent.akis arasindaki kopru.

Is mantigi burada YOK; her endpoint akis.py'ye delege eder.
View fonksiyon adlari "_endpoint" sonekli; Flask endpoint adini fonksiyon
adindan uretir ve ayni ad iki kez tanimlanirsa backend hic acilmaz.

Oturum anahtari SUNUCUDA uretilir: kullanici kimligi (Dataiku auth) +
istemcinin gonderdigi calisma kimligi. Istemciden gelen deger tek basina
yetki DEGILDIR; yalnizca ayni kullanicinin birden fazla calismasini ayirir.
"""

import os
import re
import json
import datetime
import time
import threading
import uuid
import hashlib
import logging
import unicodedata
import traceback

import dataiku
from flask import request, jsonify, Response

from fe_agent import akis, akis_atif, validasyon
from fe_agent.llm import model_adi_gizle
from fe_agent import akis_durum
from fe_agent.akis_durum import secili_sozlukler

GORSEL_FOLDER = "LLM_WEBAPP_GORSEL"

# Mantiksal ad -> folder'daki gercek dosya adi.
# Gorsel degistirmek istersen SADECE burayi duzenle, JS'e dokunma.
GORSELLER = {
    # Sol barın tepesindeki kurum logosu
    "kurum_logo": "kurum_logo.png",
    # Sol bar ikonları (çizim); yüklenemeyenin yeri boş kalır (çizgi ikon gösterilmez)
    "anasayfa":        "anasayfa.png",
    "model_platformu": "model_platformu.png",
    "model_akisi":     "model_akisi.png",
    "gosterge_paneli": "gosterge_paneli.png",
    # Notlar ve Tasarim Tahtasi: sol bardaki satirin ve Ana Sayfa'daki kartin cizimi (dosya klasorde yoksa yeri bos kalir; cizgi ikon gosterilmez)
    "notlar":          "notes.png",
    "tasarim_tahtasi": "excalidraw.png",
    "degiskenler":     "degiskenler.png",
    "ozet":            "ozet.png",
    # Sohbet cizimi: suruklenen yuvarlak ASISTAN dugmesi ve Ana Sayfa'daki sohbet kartlari (sol bardaki «Model Sohbeti»
    # satiri kaldirildi). "katiple_sohbet" artik kullanilmiyor; eski on yuz istegi kirilmasin diye duruyor.
    "model_sohbeti":   "model_sohbeti.png",
    "katiple_sohbet":  "katiple_sohbet.png",
    "gorunum":         "gorunum.png",
    "arsiv":           "arsiv.png",
    "yeni_calisma":    "yeni_calisma.png",
    # Sol barın altında, Görünüm'ün üstündeki robot
    "robot_alt":       "robot_alt.png",
    # Ana Sayfa'nın üst bölümündeki görsel
    "anasayfa_aciklama": "anasayfa_aciklama.png",
    # ROBOT HER YERDE AYNI GORSEL (robot_head.png): sohbetteki avatar (ilk mesajda, normal konusmada,
    # arkada is surerken) ve asistan sohbetindeki mesaj gorseli (suruklenen dugmenin gorseli "model_sohbeti"dir). On yuz hepsini "robot"
    # anahtarindan ister; eski anahtarlar (karsilama, bot, dusunme, rehber) da ayni dosyayi verir.
    # Asistan sohbetinde KULLANICININ mesajlarinin yanindaki yuz: 5 sutun x 3 satir yuzden olusan tek gorsel; on yuz
    # sayfa her yuklendiginde icinden rastgele bir yuzu keser (app.js: rehberKur, KISI_IZGARA).
    "kisiler":    "people.png",
    "robot":      "robot_head.png",
    "karsilama":  "robot_head.png",
    "bot":        "robot_head.png",
    "dusunme":    "robot_head.png",
    "rehber":     "robot_head.png",
    # Kullanici balonu
    "user":       "robot_llm_person.png",
}

_MIME = {".png": "image/png", ".jpg": "image/jpeg",
         ".jpeg": "image/jpeg", ".webp": "image/webp"}

# Dataset listesi onbellegi: (uretim_zamani, liste). Suresiz TUTULMAZ.
ONBELLEK_SURESI = 300.0        # saniye
TAZELE_ARALIGI = 30.0          # ?tazele=1 icin en kisa aralik (hiz siniri)
GECMIS_SINIRI = 80             # oturumda saklanan sohbet balonu sayisi

# EKRAN TRANSKRIPTI BOYUT SINIRLARI.
# Her satir, o turda cizilen kart govdesini de tasiyor; F5'ten sonra
# bloklar birebir yeniden ciziliyor. En buyuk govde girdi dogrulama
# karti (tanimsiz kolon listesi, ust sinir 200 satir) ve yaklasik
# 20-60 KB tutuyor. Siniri asan govde YAZILMAZ; satirin kendisi ve adim
# anahtari her zaman kalir, yani blok ve "Geri Dön" kaybolmaz.
EKRAN_SINIRI = 512 * 1024        # tek kart govdesi
TRANSKRIPT_SINIRI = 4 * 1024 * 1024   # tum transkript

# Mevcut proje disindaki datasetler varsayilan olarak PAYLASILMAZ.
# Gerekirse bu ortam degiskeni ile virgullu proje anahtari listesi verilir.
EK_PROJE_DEGISKENI = "WEBAPP_EK_PROJELER"

# Dataset listesi kapsami:
#   "proje"  -> yalnizca webapp'in bulundugu proje (+ EK_PROJELER)
#   "erisim" -> kullanicinin OKUMA yetkisi olan TUM projeler  <-- varsayilan
# Ortam degiskeni: WEBAPP_DATASET_KAPSAMI
KAPSAM_DEGISKENI = "WEBAPP_DATASET_KAPSAMI"
VARSAYILAN_KAPSAM = "erisim"

# Asistan sohbetindeki GORSEL AYARINI degistirebilen kullanicilar (virgulle ayrilmis Dataiku kullanici adlari).
# Bos birakilirsa yalniz webapp'in sahibi ve Dataiku yoneticileri degistirebilir (bkz. _asistan_yoneticisi).
YONETICI_DEGISKENI = "WEBAPP_YONETICILER"

# Yetki bilgisi OKUNAMAYAN projeler ne olsun?
#   "goster" (varsayilan) -> listelemeyi DENE; Dataiku kendi yetkilendirmesiyle
#                            zaten reddeder. Kullanici erisebildigi tablolari
#                            gorur, ama liste backend kimligi kadar genis
#                            olabilir; /datasetler yanitinda raporlanir.
#   "gizle"               -> atla. Daha dar ama kullanici
#                            erisebildigi tablolari goremeyebilir.
BELIRSIZ_DEGISKENI = "WEBAPP_BELIRSIZ_YETKI"
VARSAYILAN_BELIRSIZ = "goster"

# Kolon listesi onbellegi: veri seti adi -> (zaman, kolonlar)
KOLON_ONBELLEK_SURESI = 600.0
KOLON_ONBELLEK_KAPASITE = 40

_dosya_haritasi = None
# Dataset listesi onbellegi KULLANICI BAZLIDIR. Tek global onbellek,
# bir kullanicinin gordugu listeyi digerine sizdirirdi.
_dataset_onbellek = {}         # kullanici_ozeti -> (zaman, liste)
_dataset_tani = {}             # kullanici_ozeti -> {"atlanan": [...], "belirsiz_yetki": [...]}
_kolon_onbellek = {}           # veri_seti -> (zaman, kolonlar)
_son_tazeleme = {}             # kullanici_ozeti -> zaman

# Kimlik alinamadiginda kullanilan yedek kova icin surec-ozel tuz.
# Kova adinin disaridan tahmin edilmesini engeller.
_YEDEK_TUZ = uuid.uuid4().hex

_LOG = logging.getLogger("fe_webapp")


# ===========================================================================
# HATA YONETIMI
# ===========================================================================
def _hata_kaydet(nerede, e):
    """Tam izi YALNIZCA sunucu loguna yazar; kullaniciya kisa kod doner.

    Iz; dosya yollari, dataset adlari ve baglanti bilgisi icerebilir,
    bu yuzden HTTP govdesine asla konmaz."""
    kod = "HATA-" + uuid.uuid4().hex[:6].upper()
    metin = "[%s] %s -> %s: %s\n%s" % (
        kod, nerede, type(e).__name__, e, traceback.format_exc())
    try:
        _LOG.error(metin)
    except Exception:
        pass
    print(metin)          # Dataiku webapp log sekmesi
    return kod


def _hata_govdesi(nerede, e, metin=None):
    """Istemciye donen yapilandirilmis hata govdesi (HTTP 200).

    JS "HATA:" onekine bakarak hata balonu ciziyor; onek korunuyor."""
    kod = _hata_kaydet(nerede, e)
    # Kayit klasoru kullanilamiyorsa (yok, acilamadi, aktarim bitmedi) NEDENI ekranda yazar: metni platform kurar,
    # iz icermez; onsuz kullanici ne yapacagini bilemez.
    if isinstance(e, akis_durum.hafiza_duzeni.DuzenHatasi):
        metin = "%s %s" % (metin or "", str(e)[:700])
    # Yer: hatanin turu ve kodda gectigi yerler (dosya:satir). Hata metni ve iz DEGIL; gunluge bakmadan teshis icin.
    try:
        yer = akis_durum.hafiza_duzeni.yer_ozeti(e)
    except Exception:
        yer = type(e).__name__
    cevap = "HATA: %s\n\nHata kodu: %s, bu kodu ilettiğinizde kayıtlardan " \
            "ayrıntıya ulaşılabilir.\nYer: %s" % (
                (metin or "İşlem tamamlanamadı.").strip(), kod, yer)
    return {"cevap": cevap, "metin": cevap, "hata": True, "hata_kodu": kod}


# ===========================================================================
# OTURUM KIMLIGI
# ===========================================================================
def _temiz(s, en_fazla=32):
    """akis._yol ile ayni karakter kumesi; once burada sadelestiriyoruz ki
    iki farkli girdi temizlendikten sonra ayni dosyaya dusmesin."""
    return re.sub(r"[^A-Za-z0-9_-]", "", str(s or ""))[:en_fazla]


_KIMLIK_ANAHTARLARI = ("authIdentifier", "login", "identifier",
                       "userId", "user")


def _bilgiden_kimlik(bilgi):
    """Dataiku auth sozlugunden kullanici adini cikarir."""
    if not isinstance(bilgi, dict):
        return None
    for anahtar in _KIMLIK_ANAHTARLARI:
        deger = bilgi.get(anahtar)
        if deger:
            return str(deger)
    return None


def _kullanici_adi():
    """Webapp'i O AN GORUNTULEYEN kullanicinin Dataiku login'i.

    ONEMLI AYRIM. Bir Dataiku webapp backend'inde iki farkli kimlik vardir:

      1) Backend'in KENDI kimligi — webapp sahibi (yani bu webapp'i kuran
         kisi). `api_client().get_auth_info()` BUNU dondurur.
      2) Isteği yapan kullanici — webapp'i tarayicida acan kisi.

    Ikisini karistirmak cok kullanicili kullanimda iki agir soruna yol
    acar: (a) herkesin oturum anahtari AYNI cikar, yani ayni anda calisan
    iki analist birbirinin calismasini ezer; (b) dataset listesi webapp
    sahibinin yetkisine gore uretilir.

    Dogru kimlik icin once tarayici basliklarindan cozumleme denenir
    (`get_auth_info_from_browser_headers`), bulunamazsa backend kimligine
    dusulur. Hangi yolun kullanildigi /tani ucundan gorulebilir.
    """
    istemci = None
    try:
        istemci = dataiku.api_client()
    except Exception as e:
        _hata_kaydet("api_client", e)
        return None, "yok"

    # 1) Tarayici basliklarindan: isteği YAPAN kullanici
    cozucu = getattr(istemci, "get_auth_info_from_browser_headers", None)
    if callable(cozucu):
        try:
            basliklar = dict(request.headers)
        except Exception:
            basliklar = {}
        if basliklar:
            for cagri in (lambda: cozucu(basliklar),
                          lambda: cozucu(headers=basliklar)):
                try:
                    ad = _bilgiden_kimlik(cagri() or {})
                    if ad:
                        return ad, "tarayici"
                except Exception:
                    continue

    # 2) Yedek: backend kimligi (webapp sahibi). Cok kullanicili kullanimda
    #    YETERLI DEGILDIR; /tani bunu acikca uyarir.
    try:
        ad = _bilgiden_kimlik(istemci.get_auth_info() or {})
        if ad:
            return ad, "backend"
    except Exception as e:
        _hata_kaydet("get_auth_info", e)
    return None, "yok"


def _kullanici_kimligi():
    """Oturum anahtari icin kullanilan kimlik dizesi."""
    ad, _ = _kullanici_adi()
    return ("kullanici:%s" % ad) if ad else None


def _yedek_kimlik():
    """Kimlik alinamazsa: istege ve surece bagli YALITILMIS kova.
    Ortak "varsayilan" kovasina DUSULMEZ."""
    parcalar = [_YEDEK_TUZ,
                request.remote_addr or "",
                request.headers.get("User-Agent") or ""]
    ozet = hashlib.sha256("|".join(parcalar).encode("utf-8")).hexdigest()
    _LOG.warning("Kullanici kimligi alinamadi; yedek oturum kovasi kullaniliyor.")
    return "yedek:%s" % ozet


# ---------------------------------------------------------------------------
# CALISMA ADLARI
# ---------------------------------------------------------------------------
# Calisma adlari: v1, v2, v3.
# Bir calismanin HER SEYI tek klasorde:
#     PROJE_HAFIZASI/v3/calisma.json        <- kayit
#     PROJE_HAFIZASI/v3/sozluk_calisma.csv
#     PROJE_HAFIZASI/v3/AMP_VERISETI.csv ...
# Numara PROJE GENELINDE tekildir (iki kullanicinin "v1"i olmaz), bu
# yuzden kullanici adi ada girmiyor.
#
# ERISIM. Kimin hangi calismanin sahibi oldugu CALISMA_KAYDI'nda tutulur
# (sahip = kullanici kimliginin ozeti). Istemci "v3" gonderir; v3
# baskasinin ise istek REDDEDILIR. Kayit dosyasinda girdi yoksa
# calismanin kendi dosyasindaki "_sahip" alanina bakilir.
#
# Eski kayit bicimleri de okunur:
#   "03"        -> oturum_<kullanici>_03.json
#   "ck2m9x1qz" -> oturum_u<ozet>_ck2m9x1qz.json
# Ikisi de "Çalışmalarım" listesinde "Eski Kayıt" olarak gorunur.
_TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
CALISMA_KAYDI = "/CALISMALAR.json"
V_KALIP = re.compile(r"^v(\d{1,6})$")


class CalismaErisimYok(Exception):
    """Istenen calisma baska bir kullaniciya ait."""


def _kullanici_on_eki():
    """Eski kayit bicimi ("<kullanici>_03") icin kullanicinin ad kismi;
    yalnizca eski kayitlari bulmak icin kullanilir."""
    ad, _ = _kullanici_adi()
    if not ad:
        return "misafir-" + hashlib.sha256(
            _yedek_kimlik().encode("utf-8")).hexdigest()[:8]
    yerel = str(ad).split("@")[0]
    sade = unicodedata.normalize("NFKD", yerel.translate(_TR_ASCII))
    sade = sade.encode("ascii", "ignore").decode("ascii")
    sade = re.sub(r"[^A-Za-z0-9]+", "-", sade).strip("-").lower()[:24]
    if sade and sade == str(ad).lower():
        return sade
    ozet = hashlib.sha256(str(ad).encode("utf-8")).hexdigest()[:4]
    return ("%s-%s" % (sade, ozet)) if sade else ("k" + ozet)


def _sahip_ozeti():
    """Kullanicinin 16 haneli kimlik ozeti (eski kayitlardaki "u<ozet>" ile ayni)."""
    kimlik = _kullanici_kimligi() or _yedek_kimlik()
    return hashlib.sha256(kimlik.encode("utf-8")).hexdigest()[:16]


def _eski_on_ek():
    """Eski kayit bicimindeki kullanici kismi: "u<16 haneli ozet>_"."""
    return "u%s_" % _sahip_ozeti()


def _v_mi(calisma):
    return bool(V_KALIP.match(str(calisma or "")))


def _sayili_mi(calisma):
    """Eski kayit bicimi: yalnizca rakam ("03")."""
    return bool(calisma) and str(calisma).isdigit()


def _hafiza():
    # Silinen calismanin klasorune yazma burada da reddedilir.
    # Yollar duzenli yerlerine cevrilir; ilk kullanimda eski klasordeki kayitlar aktarilir (akis_durum._folder).
    return akis_durum._folder()


def _calisma_kaydi_oku(kati=False):
    """CALISMALAR.json. kati=True: dosya VAR ama okunamadiysa hata atar.
    Yazan taraf (yeni numara, silme) bos sozlukle devam ederse kaydi
    tek girdiye indirip butun calismalari listeden dusururdu."""
    for deneme in range(3 if kati else 1):
        try:
            with _hafiza().get_download_stream(CALISMA_KAYDI) as s:
                kayit = json.loads(s.read().decode("utf-8"))
            return kayit if isinstance(kayit, dict) else {}
        except Exception:
            if kati and deneme < 2:
                time.sleep(0.3)
    if kati and CALISMA_KAYDI in set(_yol_normal(y) for y in _hafiza_yollari()):
        raise RuntimeError("Çalışma kaydı (CALISMALAR.json) okunamadı; "
                           "kayıt bozulmasın diye işlem yapılmadı.")
    return {}


def _yol_normal(yol):
    """Folder yolunu "/v3/calisma.json" bicimine getirir (bazi surumler
    bastaki "/" olmadan donduruyor)."""
    yol = str(yol or "")
    return yol if yol.startswith("/") else "/" + yol


def _calisma_kaydi_yaz(kayit):
    _hafiza().upload_stream(
        CALISMA_KAYDI,
        json.dumps(kayit, ensure_ascii=False, indent=1).encode("utf-8"))


def _v_silindi_mi(calisma):
    """Calisma YOK mu? Silinen numara kayittan TAMAMEN cikar ve yeniden
    verilebilir. Eski kayitlardaki "silindi" isaretli girdiler de silinmis
    sayilir.

    Kayitta olmayan ve klasorunde calisma dosyasi da olmayan bir v-numara
    YOK demektir: eski bir sekmede kalmis silinmis kimlik acilmaya
    calisilirsa bos bir calisma KAYITSIZ olarak yaratilmaz; kullanicinin
    son calismasi acilir (bkz. karsilama_endpoint)."""
    girdi = _calisma_kaydi_oku().get(calisma)
    if girdi is not None:
        return bool((girdi or {}).get("silindi"))
    try:
        with _hafiza().get_download_stream("/%s/calisma.json" % calisma):
            return False
    except Exception:
        return True


def _v_sahibi(calisma):
    """v-calismanin sahip ozeti; bilinmiyorsa None."""
    sahip = (_calisma_kaydi_oku().get(calisma) or {}).get("sahip")
    if sahip:
        return sahip
    # Kayitta yok: calismanin kendi dosyasina bak (varsa).
    try:
        with _hafiza().get_download_stream("/%s/calisma.json" % calisma) as s:
            return (json.loads(s.read().decode("utf-8")) or {}).get("_sahip")
    except Exception:
        return None


def _oturum_anahtari(istemci_id=None):
    """Sunucu tarafli oturum anahtari.

    v3        -> "v3" (sahibi degilse CalismaErisimYok)
    03        -> <kullanici>_03          (eski kayit)
    ck2m9x1qz -> u<kullanici ozeti>_ck2m9x1qz (eski kayit)"""
    calisma = _temiz(istemci_id) or "ana"
    if _v_mi(calisma):
        sahip = _v_sahibi(calisma)
        if sahip and sahip != _sahip_ozeti():
            raise CalismaErisimYok("Bu çalışma başka bir kullanıcıya ait.")
        if _v_silindi_mi(calisma):
            raise CalismaErisimYok("Bu çalışma silinmiş.")
        return calisma
    if _sayili_mi(calisma):
        return "%s_%s" % (_kullanici_on_eki(), calisma)
    return "%s%s" % (_eski_on_ek(), calisma)


def _calisma_id(kaynak):
    """Istemciden gelen ham calisma kimligini normalize eder.

    Iki ad da kabul edilir: uclarin bir kismi "oturum_id", sozluk uclari
    "calisma_id" yolluyor."""
    kaynak = kaynak or {}
    return (_temiz(kaynak.get("oturum_id"))
            or _temiz(kaynak.get("calisma_id"))
            or "ana")


# ===========================================================================
# GORSEL SERVISI
# ===========================================================================
def _sadelestir(ad):
    """Unicode normalizasyon farkini (NFC/NFD) ve buyuk-kucuk harfi eler."""
    return unicodedata.normalize("NFC", (ad or "")).casefold()


def _haritayi_kur(zorla=False):
    global _dosya_haritasi
    if _dosya_haritasi is not None and not zorla:
        return _dosya_haritasi
    harita = {}
    try:
        for yol in dataiku.Folder(GORSEL_FOLDER).list_paths_in_partition():
            harita[_sadelestir(os.path.basename(yol))] = yol
    except Exception:
        harita = {}
    _dosya_haritasi = harita
    return harita


def _dosya_bul(ad):
    anahtar = _sadelestir(os.path.basename(ad))
    harita = _haritayi_kur()
    if anahtar in harita:
        return harita[anahtar]
    # Folder'a yeni dosya eklendiyse haritayi tazele
    return _haritayi_kur(zorla=True).get(anahtar)


# MODEL ADI KULLANICIYA GITMEZ: her JSON / metin cevabinda dil modeli
# baglanti kimligi ve adi "dil modeli" olur (hata metinleri dahil). Dosya
# ve gorsel cevaplarina dokunulmaz.
@app.after_request
def _model_adlarini_gizle(cevap):
    try:
        tur = (cevap.mimetype or "")
        if cevap.direct_passthrough or not (tur.startswith("application/json") or tur.startswith("text/")):
            return cevap
        govde = cevap.get_data(as_text=True)
        temiz = model_adi_gizle(govde)
        if temiz != govde:
            cevap.set_data(temiz)
    except Exception:
        pass
    return cevap


@app.route("/gorsel/<anahtar>")
def gorsel_endpoint(anahtar):
    dosya_adi = GORSELLER.get(anahtar)
    if not dosya_adi:
        return Response("tanimsiz gorsel", status=404)

    uzanti = os.path.splitext(dosya_adi)[1].lower()
    if uzanti not in _MIME:
        return Response("gecersiz uzanti", status=404)

    yol = _dosya_bul(dosya_adi)
    if not yol:
        return Response("gorsel bulunamadi", status=404)

    try:
        with dataiku.Folder(GORSEL_FOLDER).get_download_stream(yol) as s:
            veri = s.read()
    except Exception as e:
        kod = _hata_kaydet("gorsel:%s" % anahtar, e)
        return Response("okuma hatasi (%s)" % kod, status=500)

    return Response(veri, mimetype=_MIME[uzanti],
                    headers={"Cache-Control": "public, max-age=86400"})


# ===========================================================================
# PROJE BILGISI
# ===========================================================================
def _ek_projeler():
    ham = os.environ.get(EK_PROJE_DEGISKENI) or ""
    return [p.strip() for p in ham.split(",") if p.strip()]


def _kapsam():
    """Dataset listesi kapsami: "erisim" (varsayilan) ya da "proje"."""
    deger = (os.environ.get(KAPSAM_DEGISKENI) or "").strip().lower()
    return deger if deger in ("proje", "erisim") else VARSAYILAN_KAPSAM


def _tarayici_gruplari(istemci, login):
    """Istegi yapan kullanicinin gruplari, TARAYICI BASLIKLARINDAN (yonetici yetkisi gerektirmez).
    Kimlik login ile ayni degilse ya da bilgi alinamazsa None."""
    cozucu = getattr(istemci, "get_auth_info_from_browser_headers", None)
    if not callable(cozucu):
        return None
    try:
        basliklar = dict(request.headers)
    except Exception:
        return None
    for cagri in (lambda: cozucu(basliklar), lambda: cozucu(headers=basliklar)):
        try:
            bilgi = cagri() or {}
        except Exception:
            continue
        if _bilgiden_kimlik(bilgi) == login and isinstance(bilgi.get("groups"), (list, tuple, set)):
            return set(bilgi["groups"])
    return None


def _backend_kullanici_mi(istemci, login):
    """Webapp'i goruntuleyen kisi backend'in KENDI kimligi mi (webapp sahibi)? Oyleyse API'nin
    listeledigi her sey zaten o kisinin yetkisiyle listelenir; ayrica yetki sorgusu gerekmez."""
    if not login:
        return False
    try:
        return _bilgiden_kimlik(istemci.get_auth_info() or {}) == login
    except Exception:
        return False


def _kullanici_gruplari(istemci, login):
    """Kullanicinin gruplari ve admin bayragi. Gruplar alinamazsa (None, False).

    Gruplar once tarayici basliklarindan okunur (yonetici yetkisi gerektirmez); get_user yalniz
    yonetici kimligiyle calisir, o yuzden basarisiz olmasi olagandir ve gruplari silmez."""
    if not login:
        return None, False
    gruplar = _tarayici_gruplari(istemci, login)
    yonetici = False
    try:
        ham = istemci.get_user(login).get_settings().get_raw() or {}
        yonetici = bool(ham.get("admin"))
        if gruplar is None:
            gruplar = set(ham.get("groups") or [])
    except Exception as e:
        if gruplar is None:
            _hata_kaydet("get_user:%s" % login, e)
    return gruplar, yonetici


def _okuyabilir_mi(istemci, proje_key, login, gruplar, yonetici):
    """Kullanicinin BU projenin icerigini okuma yetkisi var mi?

    Doner: True / False / None (BELIRSIZ — yetki bilgisi okunamadi).

    ONEMLI: get_permissions() cogu kurulumda yalnizca proje yoneticisine
    aciktir; backend kimligi o projede yonetici degilse istisna atar.
    Bu durumda "belirsiz" olarak isaretlenir; ne yapilacagina
    _dataset_adlari karar verir ve sonuc kullaniciya raporlanir.
"""
    if yonetici:
        return True
    try:
        izin = istemci.get_project(proje_key).get_permissions() or {}
    except Exception:
        return None
    if login and izin.get("ownerLogin") == login:
        return True
    grup_izni = False
    for satir in (izin.get("permissions") or []):
        if not isinstance(satir, dict):
            continue
        # Yazma yetkisi okumayi da kapsar.
        if not (satir.get("readProjectContent") or satir.get("writeProjectContent") or satir.get("admin")):
            continue
        grup = satir.get("group")
        if grup:
            grup_izni = True
        if grup and gruplar and grup in gruplar:
            return True
        if satir.get("user") and login and satir.get("user") == login:
            return True
    # KULLANICININ GRUPLARI BILINMIYORSA ve projeyi bir GRUP okuyabiliyorsa "yetkisi yok" DENEMEZ:
    # kullanici o grupta olabilir. Belirsiz doner; liste denenir, erisim yoksa Dataiku zaten reddeder.
    # (Onceden burada False donuyordu: kullanicinin grup uzerinden erisebildigi proje listeden dusuyordu.)
    if grup_izni and gruplar is None:
        return None
    return False


def _dataset_adlari(login=None):
    """Kullanicinin ERISEBILDIGI dataset adlari.

    Mevcut projedekiler yalin adla, digerleri PROJE.DATASET biciminde
    doner (akis tarafi noktali adi kabul ediyor).

    Kapsam "erisim" ise TUM projeler taranir ama her proje icin
    KULLANICININ okuma yetkisi dogrulanir — liste backend'in (webapp
    sahibinin) degil, o an bakan kisinin yetkisine gore uretilir.
    """
    istemci = dataiku.api_client()
    varsayilan = istemci.get_default_project()
    varsayilan_key = getattr(varsayilan, "project_key", None)

    # Veri seti tanimlarindaki SQL baglantilari not edilir: «Kaynak Tablolar» sayfasi veritabani
    # sunucusundaki (veri seti olarak tanimli olmayan) tablolari bu baglantilar uzerinden arar.
    from fe_agent import sunucu_tablo
    adlar = []
    for d in varsayilan.list_datasets():
        adlar.append(d["name"])
        sunucu_tablo.veri_setinden_bildir(d)

    if _kapsam() == "proje":
        hedefler = [p for p in _ek_projeler() if p != varsayilan_key]
        gruplar, yonetici = None, True      # acikca yapilandirilmis: sorma
    else:
        try:
            hepsi = istemci.list_project_keys() or []
        except Exception as e:
            _hata_kaydet("list_project_keys", e)
            hepsi = []
        hedefler = [p for p in hepsi if p != varsayilan_key]
        gruplar, yonetici = _kullanici_gruplari(istemci, login)
        # Goruntuleyen kisi webapp'in kendi kimligiyse listeleme zaten onun yetkisiyle yapilir:
        # ayrica yetki sorgusu yapilmaz (yanlis "yetkisi yok" sonucu projeyi listeden dusurmesin).
        if _backend_kullanici_mi(istemci, login):
            yonetici = True

    belirsiz, atlanan = [], []
    for p in hedefler:
        if not yonetici:
            izin = _okuyabilir_mi(istemci, p, login, gruplar, yonetici)
            if izin is False:
                atlanan.append(p)
                continue
            if izin is None:
                # Yetki okunamadi. "goster" ise listelemeyi DENERIZ:
                # erisim yoksa Dataiku'nun kendisi zaten hata verir.
                if _belirsiz_davranisi() == "gizle":
                    atlanan.append(p)
                    continue
                belirsiz.append(p)
        try:
            for d in istemci.get_project(p).list_datasets():
                adlar.append("%s.%s" % (p, d["name"]))
                sunucu_tablo.veri_setinden_bildir(d)
        except Exception as e:
            _hata_kaydet("proje:%s" % p, e)
            if p in belirsiz:
                belirsiz.remove(p)
            atlanan.append(p)
    return sorted(set(adlar)), {"belirsiz_yetki": sorted(set(belirsiz)),
                                "atlanan": sorted(set(atlanan))}


def _belirsiz_davranisi():
    d = (os.environ.get(BELIRSIZ_DEGISKENI) or "").strip().lower()
    return d if d in ("goster", "gizle") else VARSAYILAN_BELIRSIZ


def _kolon_adlari(veri_seti):
    """Bir veri setinin kolon adlari. Once sema, olmazsa tek satir okuma."""
    simdi = time.time()
    kayit = _kolon_onbellek.get(veri_seti)
    if kayit and simdi - kayit[0] < KOLON_ONBELLEK_SURESI:
        return kayit[1]

    ds = dataiku.Dataset(veri_seti)
    kolonlar = []
    try:
        sema = ds.read_schema() or []
        kolonlar = [k["name"] for k in sema if isinstance(k, dict) and k.get("name")]
    except Exception:
        kolonlar = []
    if not kolonlar:
        # Sema okunamadi (ya da bos): tek satirlik okumadan cikar.
        df = ds.get_dataframe(limit=1)
        kolonlar = [str(c) for c in df.columns]

    if len(_kolon_onbellek) >= KOLON_ONBELLEK_KAPASITE:
        _kolon_onbellek.clear()
    _kolon_onbellek[veri_seti] = (simdi, kolonlar)
    return kolonlar


def _durum_al(anahtar):
    """Oturum durumunu guvenle yukler.

    akis.durum_yukle bozuk bir kayitta DurumOkunamadi firlatir ("dosya
    yok" ile "bozuk" ayri ele alinir). Bozuk kayitta calisma sessizce
    sifirlanmaz, hata yukari tasinir; cagiran endpoint kullaniciya hata
    kodu gosterir ve kayit silinmez.
    """
    return akis.durum_yukle(anahtar)


@app.route("/datasetler")
def datasetler_endpoint():
    """Kullanicinin erisebildigi dataset adlari.

    Onbellek KULLANICI BAZLIDIR: tek global onbellek, bir kullanicinin
    gordugu listeyi digerine sizdirirdi.
    """
    global _dataset_onbellek, _son_tazeleme

    login, _ = _kullanici_adi()
    kova = hashlib.sha256(("%s" % login).encode("utf-8")).hexdigest()[:16]

    simdi = time.time()
    tazele = bool(request.args.get("tazele"))
    if tazele:
        if simdi - (_son_tazeleme or {}).get(kova, 0.0) < TAZELE_ARALIGI:
            tazele = False              # hiz siniri: onbellekten dondur
        else:
            if not isinstance(_son_tazeleme, dict):
                _son_tazeleme = {}
            _son_tazeleme[kova] = simdi

    kayit = (_dataset_onbellek or {}).get(kova)
    if kayit and not tazele and simdi - kayit[0] < ONBELLEK_SURESI:
        return jsonify(dict(_dataset_tani.get(kova) or {}, datasetler=kayit[1], onbellek=True,
                            kapsam=_kapsam()))

    try:
        adlar, kapsam_tani = _dataset_adlari(login)
        if not isinstance(_dataset_onbellek, dict):
            _dataset_onbellek = {}
        _dataset_onbellek[kova] = (simdi, adlar)
        govde = {"datasetler": adlar, "onbellek": False,
                 "kapsam": _kapsam()}
        govde.update(kapsam_tani)
        # Listelenemeyen projeler onbellekten donen cevapta da gorunsun (ekran soyler)
        _dataset_tani[kova] = dict(kapsam_tani)
        return jsonify(govde)
    except Exception as e:
        kod = _hata_kaydet("datasetler", e)
        return jsonify({"datasetler": [],
                        "hata": "Veri seti listesi alınamadı.",
                        "hata_kodu": kod})


@app.route("/kolonlar")
def kolonlar_endpoint():
    """Bir veri setinin kolon adlari.

    Modelleme tanimlari formu (hedef / kimlik / donem) bu listeden secim
    yaptirir.
"""
    veri_seti = (request.args.get("veri_seti") or "").strip()
    if not veri_seti:
        return jsonify({"kolonlar": [], "hata": "Veri seti belirtilmedi."})
    # Calismada bu veri seti SECILDIYSE kolonlar AMP_VERISETI'nden okunur;
    # kullanicinin tablosuna secimden sonra gidilmez.
    oturum = _temiz(request.args.get("oturum_id"))
    if oturum:
        try:
            durum = _durum_al(_oturum_anahtari(oturum))
            if durum.get("veri_seti") == veri_seti and \
                    akis.modelleme_kaynagi(durum)[0] != veri_seti:
                return jsonify({"kolonlar": [str(c) for c in
                                             akis.modelleme_df(durum, limit=1).columns],
                                "veri_seti": veri_seti})
        except Exception:
            pass
    try:
        return jsonify({"kolonlar": _kolon_adlari(veri_seti),
                        "veri_seti": veri_seti})
    except Exception as e:
        kod = _hata_kaydet("kolonlar:%s" % veri_seti, e)
        return jsonify({"kolonlar": [],
                        "hata": "'%s' veri setinin kolonları okunamadı."
                                % veri_seti,
                        "hata_kodu": kod})


@app.route("/tani")
def tani_endpoint():
    """Kurulum tanilama: kimlik hangi yoldan cozuluyor, kapsam ne?

    Cok kullanicili kullanima acmadan ONCE bu ucu iki farkli kullanici
    hesabiyla acip "kullanici" alaninin FARKLI ciktigini dogrulayin.
    Ayni cikiyorsa webapp "her kullanici kendi kimligiyle calissin"
    ayarina alinmali; aksi halde iki analist ayni oturumu paylasir.
    """
    login, yol = _kullanici_adi()
    govde = {
        "kullanici": login,
        "kimlik_yolu": yol,          # "tarayici" | "backend" | "yok"
        "oturum_anahtari": _oturum_anahtari(request.args.get("oturum_id")),
        "kapsam": _kapsam(),
        "belirsiz_yetki_davranisi": _belirsiz_davranisi(),
        "hafiza_folder": getattr(akis, "HAFIZA_FOLDER", None),
    }
    # Dataset kapsaminin gercekte ne dondurdugu: kac proje listelendi,
    # kacinin yetkisi okunamadi, kaci atlandi.
    try:
        adlar, kapsam_tani = _dataset_adlari(login)
        govde["dataset_sayisi"] = len(adlar)
        govde.update(kapsam_tani)
    except Exception as e:
        govde["dataset_hatasi"] = _hata_kaydet("tani:datasetler", e)
    if yol == "tarayici":
        govde["durum"] = ("Kimlik tarayıcı başlıklarından çözülüyor: çok "
                          "kullanıcılı kullanım için doğru yol budur.")
    elif yol == "backend":
        govde["durum"] = ("UYARI: Kimlik backend'in kendi kimliğinden "
                          "alınıyor; bu, webapp'i KURAN kişidir. Bu haliyle "
                          "tüm kullanıcılar aynı oturumu paylaşır ve veri "
                          "seti listesi webapp sahibinin yetkisine göre "
                          "üretilir. Webapp ayarlarında isteğin kullanıcı "
                          "kimliğiyle çalışmasını açın.")
    else:
        govde["durum"] = ("UYARI: Kullanıcı kimliği hiç alınamadı; yalıtılmış "
                          "yedek kovaya düşülüyor. Çalışma kalıcı olmaz.")
    try:
        govde["proje"] = getattr(
            dataiku.api_client().get_default_project(), "project_key", None)
    except Exception:
        govde["proje"] = None
    return jsonify(govde)


@app.route("/fazlar")
def fazlar_endpoint():
    """Sol paneldeki hiyerarsi. Mod secilmemisse yalnizca faz 01 doner;
    mod secildikten sonra faz 01'in alt adimlari moda gore degisir."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        mod = durum.get("mod")
        return jsonify({
            "fazlar": akis.faz_agaci(mod, durum),
            "toplam": len(akis.adim_sirasi(mod)),
            "mod": mod,
        })
    except Exception as e:
        govde = _hata_govdesi("fazlar", e, "İş akışı yüklenemedi.")
        govde.update({"fazlar": [], "toplam": 0, "mod": None})
        return jsonify(govde)


# ===========================================================================
# SOHBET
# ===========================================================================
def _analiz_verisi(durum):
    """Analiz Merkezi sekmeleri. Bir sekmenin hesabi hata verirse
    yalnizca o sekme bos doner; sohbet yaniti etkilenmez."""
    veri = {}
    try:
        veri["validasyon"] = validasyon.panel(durum)
    except Exception as e:
        kod = _hata_kaydet("validasyon.panel", e)
        veri["validasyon"] = {"hata": "Validasyon paneli hesaplanamadı (%s)." % kod}

    # UC SEKME:
    #   ozet      VERİ & SÖZLÜK
    #   degisken  DEĞİŞKEN ANALİZİ  -> "sfa" + "eksik" + /dagilim
    #   bolme     BÖLME & VALİDASYON -> "bolme" + "validasyon"
    # Fonksiyon ADLA ve try icinde aliniyor: kutuphane (fe_agent) webapp'ten
    # eski kalirsa yalnizca o bolum hata yazar; karsilama cokmez.
    for anahtar, ad, fonk in (
            ("ozet", "VERİ & SÖZLÜK", "veri_sozluk_paneli"),
            ("eksik", "Eksik değer", "eksik_paneli"),
            ("bolme", "Bölme", "bolme_paneli"),
            ("sfa", "SFA", "sfa_paneli")):
        try:
            veri[anahtar] = getattr(akis, fonk)(durum)
        except Exception as e:
            kod = _hata_kaydet("akis.%s" % fonk, e)
            veri[anahtar] = {"hata": "%s paneli hesaplanamadı (%s). fe_agent "
                                     "kütüphanesi güncel olmayabilir." % (ad, kod)}
    return veri


def _grup(durum):
    """Icinde bulunulan adimin blok grubu: (anahtar, baslik)."""
    try:
        return akis.adim_grubu(akis.adim_anahtari(durum))
    except Exception:
        return None, ""


def _yanit(durum, metin):
    """Her endpoint'in dondugu ortak govde."""
    mod = durum.get("mod")
    return {
        "cevap": metin,
        "mod": mod,
        "secenekler": durum.get("_secenekler") or [],
        "secim_alani": durum.get("_secim_alani"),
        "adim_no": durum["i"],
        # Blogun hangi adima ait oldugu. On yuz her blogun sag ustune o
        # adima donen bir "Geri Dön" dugmesi koyuyor; anahtar olmadan
        # dugmenin hedefi yok.
        "adim_anahtari": akis.adim_anahtari(durum),
        "adim_baslik": akis.adim_basligi(akis.adim_anahtari(durum)),
        # BLOK GRUBU. Ardisik adimlar sohbette tek blok olarak gorunur;
        # her adim blogun icinde kendi ALT BASLIGINI ve kendi "Geri Dön"
        # dugmesini tasir (bkz. akis_kayit.ADIM_GRUPLARI).
        "grup_anahtari": _grup(durum)[0] or "",
        "grup_baslik": _grup(durum)[1],
        "toplam": len(akis.adim_sirasi(mod)),
        # "girdi": form/kart bekleniyor, "onay": plan onay bekliyor.
        # JS alttaki aksiyon butonlarini buna gore gosterir/gizler.
        "bekleyen": durum.get("bekleyen"),
        # Sag panel sekmelerinin verisi
        "analiz": _analiz_verisi(durum),
        # Mod secilince faz agaci degisir; her yanitta guncel halini gonderiyoruz
        "fazlar": akis.faz_agaci(mod, durum),
        "ozet": akis.ozet(durum),
        "detay": akis.detay(durum),
        # Idempotenslik: islenmis son tur numarasi (bkz. mesaj_endpoint)
        "tur_no": int(durum.get("_tur_no") or 0),
    }


def _cerceve_metni_mi(metin):
    """Bu metin bir TRANSKRIPT SATIRI mi, yoksa adimin cercevesi mi?

    Mod adiminin metni KARSILAMA'dir ve adim her yeniden acildiginda
    (F5, "Geri Dön") canli durumdan yeniden ciziliyor. Cerceve metni gecmise girmez."""
    return (metin or "").strip() == (akis.KARSILAMA or "").strip()


def _ekran_govdesi(govde):
    """Yanittan EKRANA CIZILEN kisim: secenek kartlari ve secim alani.
    Transkripte bu iki alan yaziliyor; geri kalani (analiz, fazlar,
    ozet) her acilista yeniden uretiliyor, saklanmasi gereksiz."""
    return {"secenekler": govde.get("secenekler") or [],
            "secim_alani": _ekran_sadelestir(govde.get("secim_alani"))}


def _ekran_sadelestir(alan):
    """Saklanacak kart govdesinden YENIDEN URETILEBILIR agir alanlari atar.

    Teyit kartinin her satiri tip donusum TEKLIFLERINI tasiyor (kolon
    basina alti secenek, her biri etiket + sebep). Teklifler YALNIZCA secim yapilirken
    gerekli; gecmisten cizilen kart kilitli ve salt okunur, orada
    secilmis donusumun ETIKETI yetiyor (satirdaki 'donusum_etiket').
    Bu yuzden liste saklanmadan once dusuruluyor."""
    if not isinstance(alan, dict):
        return alan
    dg = alan.get("degiskenler")
    if not isinstance(dg, dict) or not isinstance(dg.get("satirlar"), list):
        return alan
    kopya = dict(alan)
    dg_kopya = dict(dg)
    dg_kopya["satirlar"] = [
        {k: v for k, v in s.items() if k != "donusumler"}
        if isinstance(s, dict) else s
        for s in dg["satirlar"]]
    kopya["degiskenler"] = dg_kopya
    return kopya


def _ekran_boyutu(ekran):
    """Kart govdesinin JSON boyutu (bayt). Olculemezse sinirin ustu."""
    try:
        return len(json.dumps(ekran, ensure_ascii=False).encode("utf-8"))
    except Exception:
        return EKRAN_SINIRI + 1


def _gecmise_ekle(durum, rol, metin, adim=None, baslik=None, ekran=None):
    """Ekran transkriptine bir satir ekler.

    ADIM ANAHTARI DA SAKLANIR: her blogun sag ustundeki "Geri Dön"
    dugmesi o blogu ureten adima donuyor; F5'ten sonra gecmisten cizilen
    bloklarda da dugme bu anahtarla calisir.

    Kart govdesi de burada durur ve blok yeniden cizilirken AYNEN geri
    gelir. Buyuk govdeler icin ust sinir var: oturum dosyasi sinirsiz
    buyumemeli."""
    if rol == "bot" and not adim and _cerceve_metni_mi(metin):
        # Adim anahtari olmayan cerceve metni:
        # blogu olmadigi icin yazilmasinin anlami yok.
        return
    gecmis = durum.get("_gecmis")
    if not isinstance(gecmis, list):
        gecmis = []
    kayit = {"rol": rol, "metin": metin}
    if adim:
        kayit["adim"] = adim
        kayit["adim_baslik"] = baslik or ""
    if ekran and (ekran.get("secenekler") or ekran.get("secim_alani")):
        if _ekran_boyutu(ekran) <= EKRAN_SINIRI:
            kayit["ekran"] = ekran
        else:
            # Govde cok buyuk: satir yine yazilir (blok ve "Geri Dön"
            # kaybolmamali), yalnizca kart gorseli geri gelmez.
            kayit["ekran_atlandi"] = True
    gecmis.append(kayit)
    durum["_gecmis"] = _gecmisi_kirp_boyuta(gecmis[-GECMIS_SINIRI:])


def _gecmisi_kirp_boyuta(gecmis):
    """Transkript toplam boyutu sinirin ustundeyse EN ESKI kart
    govdelerini duser. Satirlar ve adim anahtarlari KALIR: blok ve
    "Geri Dön" her zaman durur, yalnizca kart gorseli sadelestirilir."""
    if _ekran_boyutu(gecmis) <= TRANSKRIPT_SINIRI:
        return gecmis
    for kayit in gecmis:                    # en eskiden baslar
        if "ekran" in kayit:
            kayit.pop("ekran", None)
            kayit["ekran_atlandi"] = True
            if _ekran_boyutu(gecmis) <= TRANSKRIPT_SINIRI:
                break
    return gecmis


def _dogrulama_satirlarini_isle(alan, karar):
    """Girdi dogrulama kartinin SATIR KARARLARINI govdeye yazar.

    Kart 200 satir tasiyor; her satirda bir "sözlüğe ekle" kutusu ve bir
    aciklama kutusu var. Karar
    govdesi ({"haric": [...], "ekle": [{kolon, aciklama}]}) satirlara
    burada isleniyor."""
    tanimsiz = (alan or {}).get("tanimsiz")
    if not isinstance(tanimsiz, dict):
        return
    satirlar = tanimsiz.get("satirlar")
    if not isinstance(satirlar, list):
        return
    ekle = {}
    for e in (karar.get("ekle") or []):
        if isinstance(e, dict) and e.get("kolon"):
            ekle[str(e["kolon"])] = str(e.get("aciklama") or "")
    haric = set(str(k) for k in (karar.get("haric") or []))
    for sat in satirlar:
        if not isinstance(sat, dict):
            continue
        kolon = str(sat.get("kolon") or "")
        if kolon in ekle:
            sat["islem"] = "ekle"
            sat["oneri"] = ekle[kolon]
            # Aciklama artik kullanicinindir; "dil modeli onerisi"
            # etiketi yaniltici olurdu.
            sat["oneri_kaynak"] = "kullanici"
        elif kolon in haric:
            sat["islem"] = "haric"


def _kontrol_satirlarini_isle(alan, karar, durum):
    """Tanim kontrolu satirlarini (canli akista yoklamayla gelmisti)
    kart govdesine yazar: F5 / gecmisten cizimde karar aynen gorunur.
    Metinler istemciden degil, akisin uyguladigi kayittan okunur."""
    kontrol = (alan or {}).get("kontrol")
    gelen = karar.get("kontrol") if isinstance(karar, dict) else None
    if not isinstance(kontrol, dict) or not isinstance(gelen, list):
        return
    kayit = (durum or {}).get("_tanim_duzeltmeleri") or {}
    satirlar = []
    for g in gelen:
        ad = str((g or {}).get("kolon") or "")
        k = kayit.get(ad)
        if not isinstance(k, dict):
            continue
        satirlar.append({"kolon": ad, "mevcut": k.get("mevcut") or "",
                         "oneri": k.get("oneri") or "",
                         "aciklama": k.get("aciklama") or "",
                         "gerekce": k.get("gerekce") or "",
                         "islem": "uygula" if k.get("islem") == "uygula" else "red"})
    kontrol["satirlar"] = satirlar


def _biten_adimi_guncelle(durum, tamam, rozet=None, karar=None):
    """Biten adimin transkriptteki kart govdelerini SON haliyle gunceller.

    Uc sey gonderildikleri an dogru degildir ve karar verilince degisir:

      1) FORM DEGERLERI. Form govdesi bos gonderilir, kullanici
         tarayicida doldurur. Akis tarafi adimi bitirirken formu mevcut
         degerlerle yeniden uretiyor (akis_sohbet._biten_ekran).
      2) DOGRULAMA ROZETI. Kart "Girdiler Doğrulandı" ile acilir,
         karardan sonra "2 kolon sözlüğe eklendi" olur. O metin zaten
         kullanicinin gonderdigi mesajdir.
      3) DOGRULAMA SATIRLARI. Isaretlenen kutular ve yazilan aciklamalar
         (bkz. _dogrulama_satirlarini_isle).

    Hepsi ayni adimin transkript satirlarina islenir; blok yeniden
    cizildiginde kart canli akistaki son haliyle gorunur."""
    dolu = tamam.get("dolu")
    secili = tamam.get("secili")
    hedef = tamam.get("adim")
    # 4) KARAR KARTLARININ KARARLI HALI (Tanımsız Kolonlar, Dönem Bilgisi,
    #    Ad Parçaları, Kolon Adları): akis kartı verilen kararlarla
    #    yeniden üretti (akis_faz01.karar_sonrasi_alan).
    karar_alan = tamam.get("karar_alan") if isinstance(tamam.get("karar_alan"), dict) else None
    if not hedef:
        return
    form_bitti = (dolu is None and secili is None)
    dg_bitti = not rozet and not karar and not karar_alan
    for kayit in reversed(durum.get("_gecmis") or []):
        if form_bitti and dg_bitti:
            return
        if kayit.get("adim") != hedef:
            continue
        ekran = kayit.get("ekran")
        if not isinstance(ekran, dict):
            continue
        alan = ekran.get("secim_alani")
        if not dg_bitti and isinstance(alan, dict) \
                and alan.get("tip") == "dogrulama":
            if rozet:
                alan["rozet"] = rozet
            if karar:
                _dogrulama_satirlarini_isle(alan, karar)
                _kontrol_satirlarini_isle(alan, karar, durum)
            if karar_alan:
                eski = {k: alan[k] for k in karar_alan if k in alan}
                alan.update({k: v for k, v in karar_alan.items() if k in eski})
                # Sinir asilirsa kart ilk haliyle kalir (kart kaybolmasin).
                if _ekran_boyutu(ekran) > EKRAN_SINIRI:
                    alan.update(eski)
            dg_bitti = True
            continue
        if form_bitti:
            continue
        if dolu is not None and isinstance(alan, dict) \
                and alan.get("tip") == dolu.get("tip"):
            # _ekran_sadelestir'den GECIRILIYOR: teyit kartinin taze
            # govdesi tip donusum tekliflerini de tasiyor (kolon basina
            # alti secenek); dogrudan yazilsa satir EKRAN_SINIRI'ni asar
            # ve govde saklanmaz.
            ekran["secim_alani"] = _ekran_sadelestir(dolu)
            form_bitti = True
        elif secili is not None and ekran.get("secenekler"):
            ekran["secili"] = secili
            form_bitti = True


def _gecmise_ekle_bolerek(durum, cevap, adim, ekran=None, rozet=None,
                          karar=None):
    """Bir turun cevabini IKI transkript satirina boler.

    Bir tur ilerlerken donen metin iki parcadir: BITEN adimin ozeti ve
    YENI adimin giris metni (bkz. akis_sohbet._tamamlandi_yaz).

    Metin biten adimin ozetiyle BASLIYORSA ikiye ayrilir; aksi halde
    tek satir olarak yazilir ve ozet kendi satirini alir. Kart govdesi
    (`ekran`) YENI adima aittir: o turda cizilen kart odur."""
    tamam = durum.pop("_tamamlanan", None)
    # Bir turda biten BUTUN adimlar, sirayla (onaysiz zincir).
    tamamlar = durum.pop("_tamamlananlar", None) or ([tamam] if tamam else [])
    metin = cevap or ""
    for i, tamam in enumerate(tamamlar):
        if not (tamam and tamam.get("adim")):
            continue
        # Once biten adimin kart govdeleri son haline getirilir; satirlar
        # transkriptte ONCEKI turlardan duruyor. Kararin rozeti yalnizca
        # kullanicinin karar verdigi ILK adima aittir.
        _biten_adimi_guncelle(durum, tamam, rozet if i == 0 else None,
                              karar if i == 0 else None)
        ozet = (tamam.get("metin") or "").strip()
        kalan = metin
        if ozet and metin.strip().startswith(ozet):
            kalan = metin.strip()[len(ozet):].lstrip("\n")
        # Ozet bos olsa bile satir YAZILIR: blogun var olmasi, icinde
        # metin olmasindan bagimsiz. Geri donus dugmesi bloga bagli.
        _gecmise_ekle(durum, "bot", ozet, tamam["adim"],
                      tamam.get("baslik") or akis.adim_basligi(tamam["adim"]))
        metin = kalan
    _gecmise_ekle(durum, "bot", metin, adim, akis.adim_basligi(adim), ekran)


def _karsilama_govdesi(durum):
    """Karsilama metni + ilk adimin secenek kartlari.

    ilk_soru() cagrisi SART: A/B/C kartlarini durum["_secenekler"]'e
    yazan o. DONDURDUGU METIN DE KULLANILIR: mod adiminin metni
    KARSILAMA'nin kendisi."""
    metin = akis.ilk_soru(durum)
    govde = _yanit(durum, metin or akis.KARSILAMA)
    govde["metin"] = govde["cevap"]      # JS karsilamada "metin" bekliyor
    return govde


# Kart tiklamasiyla uretilen, kullanicinin YAZMADIGI mesajlar. Gecmise
# yazilmazlar; eski kayitlarda bulunanlar okuma sirasinda elenir.
_SECIM_JETONLARI = {"a", "b", "c", "d", "1", "2", "3", "4",
                    "evet", "hayir", "hayır", "onayla", "onay", "tamam",
                    "devam", "geri", "geri dön", "değiştir", "degistir",
                    "onayla ve uygula", "analizi başlat", "analizi baslat",
                    "devam et", "tabloları onayla", "tablolari onayla",
                    "vazgeç", "vazgec", "atla", "iptal"}


def _gecmis_temizle(gecmis):
    """Eski oturumlardaki kart tiklamalarini ekran transkriptinden eler.

    Anahtarli olani KALIR:
    o, "Çalışma Başlangıcı" blogunun govdesidir ve adim gecildikten
    sonra blok icinde durmasi gerekir; canli cizimle cakismasi
    gecmisiCiz'deki son-satir elemesiyle onleniyor."""
    temiz = []
    for kayit in gecmis or []:
        if kayit.get("rol") == "bot" and not kayit.get("adim") \
                and _cerceve_metni_mi(kayit.get("metin")):
            continue
        if kayit.get("rol") == "kullanici":
            jeton = unicodedata.normalize(
                "NFKC", str(kayit.get("metin") or "")).strip().casefold()
            if jeton in _SECIM_JETONLARI:
                continue
        temiz.append(kayit)
    return temiz


def _goc_yeniden_gir(durum):
    """Surum gocunde yeniden yazilan bir adimda duran calisma
    (akis_durum._YENIDEN_ACILAN): o adimin transkripti kirpilir ve adim
    guncel kodla yeniden acilir; durum kaydedilir."""
    if not durum.pop("_goc_yeniden_gir", False):
        return
    hedef = akis.adim_anahtari(durum)
    if not hedef:
        return
    _gecmisi_kirp(durum, hedef)
    metin = akis._adima_gir(durum)
    durum["_son_cevap"] = metin
    govde = _yanit(durum, metin)
    _gecmise_ekle(durum, "bot", govde["cevap"], hedef, akis.adim_basligi(hedef),
                  _ekran_govdesi(govde))
    if durum.get("_oturum_id"):
        _kaydet(durum["_oturum_id"], durum)


def _biten_ozetleri_ayir(metin, gecmis, adim):
    """Eski kayitlarda _son_cevap biten adimlarin ozetiyle baslar (02.2
    blogunda 02.1 metni tekrar ediyordu). Ozetler kendi bloklarinda
    durdugu icin acik bloğun metninden sirayla atilir."""
    kalan = (metin or "").strip()
    for kayit in gecmis or []:
        if kayit.get("rol") != "bot" or not kayit.get("adim") or kayit.get("adim") == adim:
            continue
        ozet = str(kayit.get("metin") or "").strip()
        if ozet and kalan.startswith(ozet) and len(kalan) > len(ozet):
            kalan = kalan[len(ozet):].lstrip("\n")
    return kalan


def _surdurme_govdesi(durum):
    """Kayitli oturum: son yanit ve acik form/kartlar yeniden kurulur.
    Adim TEKRAR CALISTIRILMAZ; yalnizca kayitli durum gosterilir (surum
    gocunde yeniden yazilan adim haric: bkz. _goc_yeniden_gir)."""
    try:
        _goc_yeniden_gir(durum)
    except Exception:
        pass
    # KARSILAMA'YA DUSULMEZ: bir adimin bos
    # metin dondurmesi NORMAL (karar kartin ya da secenek takiminin
    # icinde). Metin yoksa ekrani adimin kendi karti kurar;
    # "kaldigi yerden yuklendi" seridi zaten ayrica basiliyor.
    metin = _biten_ozetleri_ayir(durum.get("_son_cevap") or "",
                                 durum.get("_gecmis"), akis.adim_anahtari(durum))
    # Acik 01.2.4 karti her yuklemede guncel koddan ve guncel hafizadan
    # yeniden kurulur (kaydedilmis eski satirlar gosterilmez).
    try:
        akis.acik_kart_tazele(durum)
    except Exception:
        pass
    # Acik 02.1 esik formu da guncel koddan (eski kayittaki form degil).
    try:
        akis.acik_esik_tazele(durum)
    except Exception:
        pass
    govde = _yanit(durum, metin)
    govde["metin"] = govde["cevap"]
    govde["devam"] = True
    govde["devam_bilgi"] = _devam_bilgi(durum)
    govde["gecmis"] = _gecmis_temizle(durum.get("_gecmis"))
    # 02.1 Veri Profili blogu guncel kart ve metinle (eski calismalarda da).
    try:
        govde["gecmis"] = akis.profil_gecmisini_tazele(durum, govde["gecmis"])
    except Exception:
        pass
    # 01.2.4 onceki onayli kontrolle kendiliginden onaylanan adimlarin karti.
    try:
        govde["gecmis"] = akis.onceki_gecmisini_tazele(durum, govde["gecmis"])
    except Exception:
        pass
    # 01.3 Degisken Listesi: govdesi saklama sinirina takilip transkripte
    # yazilamayan kart (cok kolonlu veri) durumdan kurulur.
    try:
        govde["gecmis"] = akis.teyit_gecmisini_tazele(durum, govde["gecmis"])
    except Exception:
        pass
    return govde


def _oturum_var_mi(durum):
    return bool(durum.get("_gecmis") or durum.get("mod")
                or (durum.get("i") or 0) > 0)


def _devam_bilgi(durum):
    """'Kaldigi yerden yuklendi' mesajinin ayrintisi.

    Calisma Dataiku'daki managed folder'da, kullanici adina kayitlidir;
    backend yeniden baslasa da surer. Mesajin bunu ve en son NE ZAMAN /
    HANGI ADIMDA kalindigini soylemesi icin bu alanlar gonderilir.
    """
    mod = durum.get("mod")
    sira = akis.adim_sirasi(mod)
    i = durum.get("i") or 0
    bilgi = {"adim_no": min(i + 1, len(sira)), "toplam": len(sira)}
    if 0 <= i < len(sira):
        bilgi["adim"] = _adim_gorunen_adi(sira[i])
        # Faz ici sira (Arşiv ile ayni): "Adım 5/18" yerine "01 Çalışma
        # Kurulumu · Adım 3/4".
        bilgi.update(_faz_konumu(mod, sira[i]))
    if durum.get("_son_islem"):
        bilgi["zaman"] = durum["_son_islem"]
    if durum.get("veri_seti"):
        bilgi["veri_seti"] = durum["veri_seti"]
    return bilgi


def _gecmisi_kirp(durum, hedef):
    """Geri donuste EKRAN GECMISINI de geri sarar.

    Iki taraf ayni kurali uygular: hedefe ESIT ya da ondan SONRAKI
    adima ait ilk kayittan itibaren her sey duser."""
    sira = akis.adim_sirasi(durum.get("mod"))
    if hedef not in sira:
        return
    esik = sira.index(hedef)
    gecmis = durum.get("_gecmis") or []
    for i, kayit in enumerate(gecmis):
        adim = kayit.get("adim")
        if adim in sira and sira.index(adim) >= esik:
            durum["_gecmis"] = gecmis[:i]
            return


def _silinmis_v_mi(anahtar):
    """Kayitta (CALISMALAR.json) girdisi kalmamis v-calisma: SILINDI.
    Kayit okunamazsa False (veri kaybetmemek icin yazmaya izin verilir)."""
    if not _v_mi(anahtar):
        return False
    try:
        kayit = _calisma_kaydi_oku(kati=True)
    except Exception:
        return False
    if not kayit:
        return False
    girdi = kayit.get(anahtar)
    return girdi is None or bool((girdi or {}).get("silindi"))


def _kaydet(anahtar, durum):
    """Durumu kaydeder ve son islem zamanini damgalar."""
    if _silinmis_v_mi(anahtar):
        _hata_kaydet("kaydet:silinmis", RuntimeError(
            "%s silinmiş; kayıt yazılmadı." % anahtar))
        return
    durum["_son_islem"] = datetime.datetime.now().isoformat(timespec="seconds")
    akis.durum_kaydet(anahtar, durum)
    _ozet_yaz(anahtar, durum)


# ARSIV HIZI: her calismanin yaninda kucuk bir ozet dosyasi. Arşiv listesi
# yalnizca bunlari okur.
OZET_DOSYA = "ozet.json"


def _ozet_yolu(calisma):
    return "/%s/%s" % (calisma, OZET_DOSYA)


def _ozet_yaz(anahtar, durum):
    if not _v_mi(anahtar):
        return
    try:
        oz = _calisma_ozeti(anahtar, durum)
        oz["_sahip"] = durum.get("_sahip") or _sahip_ozeti()
        veri = json.dumps(oz, ensure_ascii=False, default=str).encode("utf-8")
        hafiza = _hafiza()
        try:
            hafiza.upload_stream(_ozet_yolu(anahtar), veri)
        except akis_durum.CalismaSilindi:
            raise
        except Exception:
            # Ozet yolunda dosya yerine klasor durursa dosya yazilamaz:
            # klasor kaldirilip ozet bir kez yeniden yazilir.
            if not (hafiza.get_path_details(_ozet_yolu(anahtar)) or {}).get("directory"):
                raise
            hafiza.delete_path(_ozet_yolu(anahtar))
            hafiza.upload_stream(_ozet_yolu(anahtar), veri)
    except akis_durum.CalismaSilindi:
        pass
    except Exception as e:
        _hata_kaydet("ozet_yaz", e)


def _ozet_oku(calisma):
    """Calismanin liste ozeti. Ozet dosyasi yoksa (eski calisma) durum bir
    kez okunur ve ozet yazilir."""
    if _v_mi(calisma):
        try:
            with _hafiza().get_download_stream(_ozet_yolu(calisma)) as s:
                oz = json.loads(s.read().decode("utf-8"))
            if isinstance(oz, dict) and oz.get("calisma_id") == calisma:
                return oz
        except Exception:
            pass
    durum = _durum_al(calisma if _v_mi(calisma) else _oturum_anahtari(calisma))
    # Liste okunurken silinen calismanin klasoru ozet yazilarak yeniden
    # yaratilmasin.
    if _v_mi(calisma) and not _silinmis_v_mi(calisma):
        _ozet_yaz(calisma, durum)
    return _calisma_ozeti(calisma, durum)


@app.route("/karsilama")
def karsilama_endpoint():
    """Yeni oturumda karsilama; kayitli oturumda kaldigi yerden devam.

    Istemci calisma kimligi GONDERMEZSE (ilk acilis, tarayici deposu
    engelli ya da temizlenmis) kullanicinin EN SON calismasi acilir;
    hic calismasi yoksa yeni bir numara (v1, v2 ...) ile baslar. Hangi calismanin
    acildigi yanitta "calisma_id" olarak doner, istemci onu saklar."""
    try:
        calisma = _temiz(request.args.get("oturum_id"))
        if not calisma:
            calisma = _son_calisma_id()
        try:
            anahtar = _oturum_anahtari(calisma)
        except CalismaErisimYok:
            # Tarayicida baskasinin calisma kimligi kayitli (ortak
            # bilgisayar): o calisma ACILMAZ, kullanicinin kendi son
            # calismasi acilir.
            calisma = _son_calisma_id()
            anahtar = _oturum_anahtari(calisma)
        durum = _durum_al(anahtar)

        if _oturum_var_mi(durum):
            govde = _surdurme_govdesi(durum)
            if _v_mi(calisma):
                govde["devam_bilgi"]["ad"] = calisma + (
                    " (%s kopyası)" % durum["_kopya_kaynagi"]
                    if durum.get("_kopya_kaynagi") else "")
        else:
            durum = akis.yeni_durum()
            durum["_oturum_id"] = anahtar
            if _v_mi(calisma):
                durum["_sahip"] = _sahip_ozeti()
            govde = _karsilama_govdesi(durum)
            durum["_tur_no"] = 0
            durum["_son_cevap"] = govde["cevap"]
            durum["_gecmis"] = []
            _ilk = akis.adim_anahtari(durum)
            _gecmise_ekle(durum, "bot", govde["cevap"], _ilk,
                          akis.adim_basligi(_ilk), _ekran_govdesi(govde))
            _kaydet(anahtar, durum)
            govde["devam"] = False
            govde["gecmis"] = durum["_gecmis"]

        govde["calisma_id"] = calisma
        return jsonify(govde)
    except Exception as e:
        return jsonify(_hata_govdesi("karsilama", e, "Karşılama yüklenemedi."))


@app.route("/durum")
def durum_endpoint():
    """Mevcut oturum + sohbet gecmisi. Sayfa yenilendiginde JS bunu kullanir."""
    try:
        calisma = _temiz(request.args.get("oturum_id")) or "ana"
        anahtar = _oturum_anahtari(calisma)
        durum = _durum_al(anahtar)

        if not _oturum_var_mi(durum):
            return jsonify({"var": False, "calisma_id": calisma})

        govde = _surdurme_govdesi(durum)
        govde["var"] = True
        govde["calisma_id"] = calisma
        return jsonify(govde)
    except Exception as e:
        govde = _hata_govdesi("durum", e, "Oturum bilgisi okunamadı.")
        govde["var"] = False
        return jsonify(govde)


@app.route("/mesaj", methods=["POST"])
def mesaj_endpoint():
    try:
        istek = request.get_json(force=True) or {}
        calisma = _calisma_id(istek)
        anahtar = _oturum_anahtari(calisma)
        durum = _durum_al(anahtar)
        # Onayli tanim hafizasinda "kim onayladi" alani icin.
        durum["_kullanici_ad"] = _kullanici_adi()[0] or ""

        son_tur = int(durum.get("_tur_no") or 0)
        try:
            gelen_tur = int(istek.get("tur_no") or 0)
        except (TypeError, ValueError):
            gelen_tur = 0

        # Idempotenslik: istemci timeout'ta vazgecip ayni turu tekrar
        # gonderirse adim TEKRAR UYGULANMAZ; kayitli yanit doner.
        if gelen_tur and gelen_tur <= son_tur and durum.get("_son_cevap"):
            govde = _yanit(durum, durum["_son_cevap"])
            govde["tekrar"] = True
            govde["calisma_id"] = calisma
            return jsonify(govde)

        mesaj = istek.get("mesaj", "")
        # Girdi dogrulama karti bir CUMLE degil, yapilandirilmis karar
        # gonderiyor ({"haric": [...], "ekle": [...]}). Govde oldugu gibi
        # akisa gecer; akis onu adimin `uygula` fonksiyonuna tasir. Alan
        # yoksa adim varsayilanini uygular.
        dogrulama = istek.get("dogrulama")
        # "adim": sohbetteki bir blogun sag ustundeki Geri Dön dugmesi.
        # Dogrudan o adima doner (yalnizca GERIYE; bkz. _hedefe_don).
        hedef_adim = istek.get("adim")
        _bitmisti = durum.get("bekleyen") == "bitti"     # (adim gunlugu: calisma BU turda mi tamamlandi)
        cevap = akis.mesaj_isle(durum, mesaj,
                                dogrulama if isinstance(dogrulama, dict)
                                else None,
                                hedef_adim if isinstance(hedef_adim, str)
                                else None)

        # ESKI PROFIL UYARISI: profil eski kuralla cikarildiysa ve akis
        # 02.1'i gectiyse, calisma basina BIR KEZ cevabin sonuna yazilir
        # (02.1 kartinda surekli durur, bkz. akis_faz02.profil_eski_uyarisi).
        try:
            _sira = akis.adim_sirasi(durum.get("mod"))
            if ("veri_profili" in _sira and int(durum.get("i") or 0) > _sira.index("veri_profili")
                    and not durum.get("_profil_eski_uyarildi")):
                _uyari = akis.profil_eski_uyarisi(durum)
                if _uyari:
                    cevap = ((cevap or "").rstrip() + "\n\n" + _uyari).strip()
                    durum["_profil_eski_uyarildi"] = True
        except Exception:
            pass

        # Geri donus GERCEKLESTIYSE ekran gecmisi de geri sarilir.
        # Kosul "istendi" degil "oldu": ileri atlama reddediliyor
        # (bkz. akis_sohbet._hedefe_don) ve o durumda gecmise
        # dokunulmamali.
        if isinstance(hedef_adim, str) \
                and akis.adim_anahtari(durum) == hedef_adim:
            _gecmisi_kirp(durum, hedef_adim)

        durum["_tur_no"] = gelen_tur if gelen_tur > son_tur else son_tur + 1
        durum["_son_cevap"] = cevap
        # Denetim izi `kutuk`te duruyor; `_gecmis` yalnizca EKRAN
        # transkriptidir.
        if not bool(istek.get("sessiz")):
            _gecmise_ekle(durum, "kullanici", mesaj)
        # Adim anahtari mesaj islendikten SONRA okunur: blok, akisin
        # ulastigi adima aittir ve "Geri Dön" oraya donmelidir.
        _adim = akis.adim_anahtari(durum)
        # Govde gecmisten ONCE kurulur: o turda cizilen kart govdesi
        # (secenekler / secim_alani) transkripte de yaziliyor, boylece
        # F5'ten sonra blok birebir yeniden ciziliyor.
        govde = _yanit(durum, cevap)
        # BITEN ADIMIN METNI KENDI BLOGUNA. Bir tur ilerlerken donen metin
        # iki parcadir: biten adimin ozeti ve yeni adimin giris metni.
        # Transkript bu ayrimi
        # zaten yapiyor (bkz. _gecmise_ekle_bolerek); on yuz de ayni
        # ayrimla cizsin diye govdeye ekleniyor.
        # Bir turda birden fazla adim bitebilir: hepsi SIRAYLA ayrilir.
        _liste = durum.get("_tamamlananlar") or (
            [durum["_tamamlanan"]] if durum.get("_tamamlanan") else [])
        _kalan = (cevap or "").strip()
        # ONAYLANAN ADIM NOTA DUSER: bu turda tamamlanan her adim calismanin «Günlük» notuna eklenir (fe_agent/notlar.py:
        # adimlari_gunluge_yaz; dil modeli YOK, bilgiler calismanin kaydindan). Son adim onaylaninca siradaki adim olmadigi
        # icin tamamlananlar listesine girmez: «bitti»ye BU turda gecildiyse o adim da yazilir. Not yazilamazsa adim DURMAZ.
        try:
            _biten = [_t_.get("adim") for _t_ in _liste if isinstance(_t_, dict) and _t_.get("adim")]
            _son_bitti = durum.get("bekleyen") == "bitti" and not _bitmisti
            if _son_bitti and _adim and _adim not in _biten:
                _biten.append(_adim)
            if _biten and _v_mi(calisma):
                from fe_agent import notlar as _notlar
                _kul = _kullanici_on_eki()
                _ortak_alana_tanit(_kul)
                _gn = _notlar.adimlari_gunluge_yaz(
                    _kul, {"id": calisma, "olusturma": str((_calisma_kaydi_oku().get(calisma) or {}).get("olusturma") or "")},
                    durum, _biten, bitti=_son_bitti)
                if _gn:
                    govde["gunluk_not"] = _gn["id"]
                    govde["gunluk_ek"] = _gn["ek"]
        except Exception as _e:                         # pylint: disable=broad-except
            _LOG.warning("Adim gunlugu yazilamadi: %s", _e)
        govde["tamamlananlar"] = []
        for _tamam in _liste:
            if not (_tamam.get("adim") and (_tamam.get("metin") or "").strip()):
                continue
            _ozet = _tamam["metin"].strip()
            _t = {
                "adim": _tamam["adim"],
                "baslik": _tamam.get("baslik")
                          or akis.adim_basligi(_tamam["adim"]),
                "metin": _ozet,
            }
            # 01.2.4 onceki onayli kontrolle kendiliginden onaylanan adim:
            # uygulanan kararlarin karti kendi blogunda (kilitli).
            if _ozet.startswith(akis.ONCEKI_UYGULANDI):
                try:
                    _kart = akis.onceki_karti(durum, _tamam["adim"])
                except Exception:
                    _kart = None
                if _kart:
                    _t["secim_alani"] = _kart
            # 02.1 Veri Profili: biten adimin karti kendi blogunda.
            if _tamam["adim"] == "veri_profili":
                try:
                    _kart = akis.profil_karti(durum)
                except Exception:
                    _kart = None
                if _kart:
                    _t["secim_alani"] = _kart
            govde["tamamlananlar"].append(_t)
            if _kalan.startswith(_ozet):
                _kalan = _kalan[len(_ozet):].lstrip("\n")
        if govde["tamamlananlar"]:
            govde["tamamlanan"] = govde["tamamlananlar"][-1]
            govde["cevap"] = _kalan
            govde["metin"] = _kalan
            # Yenilemede (F5) acik blok _son_cevap ile cizilir; biten
            # adimlarin ozeti kendi bloklarinda, burada tekrar edilmez.
            durum["_son_cevap"] = _kalan
        # Dogrulama karti karardan SONRA rozetini degistiriyor; o metin
        # kullanicinin gonderdigi mesajin ta kendisi.
        _rozet = mesaj if isinstance(dogrulama, dict) and mesaj else None
        _gecmise_ekle_bolerek(durum, cevap, _adim,
                              _ekran_govdesi(govde), _rozet,
                              dogrulama if isinstance(dogrulama, dict) else None)
        # ICINDE BULUNULAN adimin formu da her turda guncellenir.
        # Bir adim birden fazla ekran uretebiliyor (once form, sonra
        # girdi dogrulama karti). Kullanici formu
        # doldurdugu icin degerler artik durumda; forma geri yaziliyor.
        _dolu, _secili = akis.mevcut_ekran(durum)
        _biten_adimi_guncelle(
            durum, {"adim": _adim, "dolu": _dolu, "secili": _secili})
        _kaydet(anahtar, durum)

        govde["tekrar"] = False
        govde["calisma_id"] = calisma
        return jsonify(govde)
    except Exception as e:
        return jsonify(_hata_govdesi("mesaj", e)), 200


@app.route("/tanim_kontrol_baslat", methods=["POST"])
def tanim_kontrol_baslat_endpoint():
    """Sozluk Tanim Kontrolu (akista adim olarak yok) ISTEGE BAGLI: kullanici "Tanımları
    Kontrol Et" deyince arka plan kontrolu baslar. Kartin govdesi hem
    durumda hem de transkriptte tazelenir (F5'te baslamis haliyle acilsin)."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        if akis.adim_anahtari(durum) != "tanim_kontrol":
            return jsonify({"tamam": False,
                            "hata": "Çalışma Sözlük Tanım Kontrolü adımında değil."})
        akis.tanim_kontrol_baslat(durum)
        alan = durum.get("_secim_alani") or {}
        for kayit in reversed(durum.get("_gecmis") or []):
            ekran = kayit.get("ekran") if isinstance(kayit, dict) else None
            if kayit.get("adim") == "tanim_kontrol" and isinstance(ekran, dict) \
                    and isinstance(ekran.get("secim_alani"), dict):
                ekran["secim_alani"] = _ekran_sadelestir(alan)
                break
        _kaydet(anahtar, durum)
        return jsonify({"tamam": True, "oneri_is": alan.get("oneri_is") or "",
                        "kontrol": alan.get("kontrol") or {}})
    except Exception as e:
        return jsonify(_hata_govdesi("tanim_kontrol_baslat", e)), 200


@app.route("/oneriler")
def oneriler_endpoint():
    """Sozluk tanimlari kartindaki ACIKLAMA ONERILERININ ilerlemesi.

    1.000 tanimsiz kolon ONERI_GRUP'erli bolununce onlarca dil modeli
    cagrisi eder; hepsini tek istekte beklemek istegi zaman asimina
    ugratir ve kullaniciyi dakikalarca bos ekranda tutar. Kart hemen
    aciliyor, on yuz bu ucu yoklayarak satirlari dolduruyor.

    Oturum dosyasi OKUNMAZ, yazilmaz: is kaydi surec bellegindedir ve
    yalnizca is kimligiyle sorgulanir."""
    try:
        kayit = akis.oneri_isi_durumu(request.args.get("is"))
        if kayit is None:
            # Is bulunamadi (surec yeniden basladi ya da kayit dustu).
            # Hata DEGIL: on yuz kilidi acar, kullanici aciklamalari
            # kendisi yazar.
            return jsonify({"durum": "yok", "oneriler": {},
                            "toplam": 0, "biten": 0, "hata": ""})
        return jsonify(kayit)
    except Exception as e:
        return jsonify(_hata_govdesi("oneriler", e)), 200


@app.route("/sifirla", methods=["POST"])
def sifirla_endpoint():
    """YENI CALISMA ACAR; MEVCUT CALISMA SILINMEZ.

    Yeni bir sira numarasi alinir; onceki calisma PROJE_HAFIZASI'nda
    durur ve "Çalışmalarım" listesinden kaldigi yerden acilabilir.

    Tek istisna: mevcut calisma HIC BASLAMAMISSA (baslangic secimi bile
    yapilmamis) ayni numara yeniden kullanilir - art arda basmak listeyi
    bos calismalarla doldurmasin."""
    try:
        istek = request.get_json(force=True) or {}
        calisma = _calisma_id(istek)
        bos_mu = False
        if _v_mi(calisma):
            try:
                bos_mu = not _calisma_basladi_mi(
                    _durum_al(_oturum_anahtari(calisma)))
            except Exception:
                bos_mu = False          # okunamayan kayit: uzerine YAZILMAZ
        if not bos_mu:
            calisma = _yeni_calisma_id()
        anahtar = _oturum_anahtari(calisma)

        # YENI anahtarin sozluk calisma kopyasi ve kategori kutugu
        # temizlenir (normalde yoktur; bakimla silinmis bir calismanin
        # numarasi yeniden verilmisse kalmasin). ESKI calismanin
        # kopyasina DOKUNULMAZ: o calisma geri acilabilir durumda.
        akis.calisma_kopyasi_sil(anahtar)

        durum = akis.yeni_durum()
        durum["_oturum_id"] = anahtar
        durum["_sahip"] = _sahip_ozeti()
        govde = _karsilama_govdesi(durum)       # _secenekler burada doluyor
        durum["_tur_no"] = 0
        durum["_son_cevap"] = govde["cevap"]
        durum["_gecmis"] = []
        _ilk = akis.adim_anahtari(durum)
        _gecmise_ekle(durum, "bot", govde["cevap"], _ilk,
                      akis.adim_basligi(_ilk), _ekran_govdesi(govde))
        _kaydet(anahtar, durum)

        govde["devam"] = False
        govde["gecmis"] = durum["_gecmis"]
        govde["calisma_id"] = calisma
        return jsonify(govde)
    except Exception as e:
        return jsonify(_hata_govdesi("sifirla", e, "Oturum sıfırlanamadı."))


# ===========================================================================
# CALISMALARIM
# ---------------------------------------------------------------------------
# Kullanicinin PROJE_HAFIZASI'ndaki butun calismalari. Liste dosya
# adlarindan cikariliyor, ayrintilar (son islem, adim, veri seti) her
# calismanin kendi durum dosyasindan okunuyor. Durum dosyasi sohbet
# gecmisini tasidigi icin buyuk olabilir; en yeni CALISMA_LISTE_SINIRI
# kadari okunur.
# ===========================================================================
CALISMA_LISTE_SINIRI = 30


def _hafiza_yollari():
    try:
        return list(_hafiza().list_paths_in_partition())
    except Exception as e:
        _hata_kaydet("calismalar:liste", e)
        return []


def _calisma_kimlikleri(yollar=None):
    """Bu kullanicinin calismalari: (v_listesi, eski_liste).

    v_listesi CALISMA_KAYDI'ndan (sahibi bu kullanici olanlar, yeniden
    eskiye); eski liste iki eski kayit biciminin dosya adlarindan."""
    yollar = _hafiza_yollari() if yollar is None else yollar
    yollar = [_yol_normal(y) for y in yollar]
    ben = _sahip_ozeti()
    kayit = _calisma_kaydi_oku()
    v = [k for k, d in kayit.items()
         if _v_mi(k) and (d or {}).get("sahip") == ben
         and not (d or {}).get("silindi")]
    # KAYITTA OLMAYAN KLASORLER.
    # Klasorunde calisma dosyasi duran ama CALISMALAR.json'da girdisi
    # olmayan v-calisma listeye geri alinir (sahibi bu kullaniciysa) ve
    # kayda yeniden yazilir; boylece acilabilir ya da duzgun silinebilir.
    yetim = sorted({m.group(1) for m in (re.match(r"^/(v\d{1,6})/calisma\.json$", y)
                                        for y in yollar) if m} - set(kayit))
    eklenen = {}
    for k in yetim:
        try:
            sahip = _v_sahibi(k)
        except Exception:
            sahip = None
        if sahip in (None, ben):
            eklenen[k] = {"sahip": ben, "olusturma": datetime.datetime.now()
                          .isoformat(timespec="seconds"), "geri_alindi": True}
    if eklenen:
        try:
            guncel = _calisma_kaydi_oku(kati=True)
            for k, d in eklenen.items():
                guncel.setdefault(k, d)
            _calisma_kaydi_yaz(guncel)
            v.extend(k for k in eklenen if k not in v)
        except Exception as e:
            _hata_kaydet("calismalar:yetim", e)
    sayili_re = re.compile(r"^/oturum_%s_(\d{1,6})\.json$"
                           % re.escape(_kullanici_on_eki()))
    eski_re = re.compile(r"^/oturum_%s([A-Za-z0-9_-]+)\.json$"
                         % re.escape(_eski_on_ek()))
    eski = []
    for y in yollar:
        m = sayili_re.match(y) or eski_re.match(y)
        if m:
            eski.append(m.group(1))
    return sorted(v, key=lambda k: int(k[1:]), reverse=True), eski


def _calisma_basladi_mi(durum):
    """Baslangic secimi yapildi mi? _oturum_var_mi'dan FARKLI: o, karsilama
    mesaji gecmise yazildigi anda True donuyor; burada soru "kullanici bu
    calismada bir sey yapti mi". Hic baslamamis calisma listede
    gosterilmez ve Yeni Çalışma onun numarasini yeniden kullanir."""
    return bool(durum.get("mod") or (durum.get("i") or 0) > 0)


def _yeni_calisma_id():
    """Siradaki PROJE GENELINDE tekil numara ("v7"); sahipligini kaydeder.

    Iki kullanici ayni anda "Yeni Çalışma"ya basarsa ayni numarayi
    alabilirler; yazdiktan sonra kayit yeniden okunur, numara
    baskasina gectiyse bir sonrakine gecilir."""
    ben = _sahip_ozeti()
    for _deneme in range(5):
        kayit = _calisma_kaydi_oku(kati=True)
        # Eski kayitlardaki "silindi" isaretli girdiler numarayi tutmaz.
        kayit = {k: d for k, d in kayit.items()
                 if not (_v_mi(k) and (d or {}).get("silindi"))}
        dolu = {int(V_KALIP.match(k).group(1)) for k in kayit if _v_mi(k)}
        # Bu surecte silinenler: gec biten arka plan isi yeni calismaya
        # yazmasin diye numara yeniden verilmez (akis_durum.SILINEN_CALISMALAR).
        dolu |= {int(V_KALIP.match(k).group(1))
                 for k in akis_durum.SILINEN_CALISMALAR if _v_mi(k)}
        for y in _hafiza_yollari():
            m = re.match(r"^/v(\d{1,6})/", _yol_normal(y))
            if m:
                dolu.add(int(m.group(1)))
        # EN KUCUK BOS NUMARA: hepsi silindiyse yeniden v1'den baslar;
        # aradaki silinmis numaralar da yeniden kullanilir.
        n = 1
        while n in dolu:
            n += 1
        yeni = "v%d" % n
        kayit[yeni] = {"sahip": ben, "olusturma": datetime.datetime.now()
                       .isoformat(timespec="seconds")}
        _calisma_kaydi_yaz(kayit)
        if (_calisma_kaydi_oku().get(yeni) or {}).get("sahip") == ben:
            return yeni
    raise RuntimeError("Yeni çalışma numarası alınamadı.")


def _adim_gorunen_adi(anahtar):
    """Adimin SOL PANELDEKI adi: gruplu adimda grubun adi."""
    try:
        _grup, grup_baslik = akis.adim_grubu(anahtar)
    except Exception:
        grup_baslik = ""
    return grup_baslik or (akis.ADIMLAR.get(anahtar) or {}).get("baslik") or anahtar


def _faz_konumu(mod, anahtar):
    """Adimin FAZ ICINDEKI yeri, sol paneldeki sayimla ayni: gruplu adimlar
    (Veri Seti, Sözlük ve Kolon Rolleri gibi) tek adim sayilir. 18 butun fazlarin toplami, ekranda hic
    gorunmeyen bir sayi. Doner: {faz_no, faz_baslik, faz_adim_no,
    faz_toplam} ya da {}."""
    try:
        for f in akis.fazlar(mod):
            ogeler = []
            for a in f["adimlar"]:
                grup, _ = akis.adim_grubu(a)
                oge = grup or a
                if oge not in ogeler:
                    ogeler.append(oge)
            if anahtar in f["adimlar"]:
                grup, _ = akis.adim_grubu(anahtar)
                sira = ogeler.index(grup or anahtar) + 1
                # ADIM NUMARASI: sol paneldeki satir
                # sirasi, "01.3" gibi. On yuz Arşiv ve "yuklendi"
                # mesajinda bununla yaziyor.
                return {"faz_no": f["no"], "faz_baslik": f["baslik"],
                        "faz_adim_no": sira, "faz_toplam": len(ogeler),
                        "adim_kodu": "%s.%d" % (f["no"], sira)}
    except Exception:
        pass
    return {}


def _calisma_ozeti(calisma, durum):
    mod = durum.get("mod")
    sira = akis.adim_sirasi(mod)
    i = durum.get("i") or 0
    ozet = {
        "calisma_id": calisma,
        "ad": calisma if _v_mi(calisma) else "Eski Kayıt",
        "zaman": durum.get("_son_islem"),
        "baslamis": _calisma_basladi_mi(durum),
        "adim_no": min(i + 1, len(sira)),
        "toplam": len(sira),
        "veri_seti": durum.get("veri_seti"),
        "mod": mod,
    }
    if 0 <= i < len(sira):
        ozet["adim"] = _adim_gorunen_adi(sira[i])
        ozet.update(_faz_konumu(mod, sira[i]))
    ozet["secimler"] = _calisma_secimleri(durum)
    if durum.get("_kopya_kaynagi"):
        ozet["kaynak"] = durum["_kopya_kaynagi"]
    return ozet


def _calisma_secimleri(durum):
    """Calismada o ana kadar verilmis kararlar: [[etiket, deger], ...].

    Baslangic ekranindaki "Önceki Çalışmalar" listesi bunlari gosteriyor;
    kullanici hangi calismanin hangisi oldugunu numaradan degil
    kararlarindan taniyor."""
    sec = []
    mod = durum.get("mod")
    if mod:
        sec.append(["Başlangıç", "%s · %s" % (mod, akis.MOD_ADLARI.get(mod, ""))])
    if durum.get("ham_tablolar"):
        sec.append(["Kaynak Tablolar", ", ".join(map(str, durum["ham_tablolar"]))])
    if durum.get("veri_seti"):
        sec.append(["Veri Seti", str(durum["veri_seti"])])
    kaynak_sz = sorted(set((durum.get("kaynak_sozlukler") or {}).values()))
    if kaynak_sz:
        sec.append(["Kaynak Sözlükler", ", ".join(kaynak_sz)])
    elif secili_sozlukler(durum):
        # Birden fazla sozluk "A + B" (bkz. veri_gecmisi.AYRAC).
        sec.append(["Sözlük", " + ".join(secili_sozlukler(durum))])
    meta = durum.get("meta") or {}
    if akis.model_tipi_adi(durum):
        sec.append(["Model Tipi", akis.model_tipi_adi(durum)])
    for anahtar, etiket in (("target", "Hedef Değişken"), ("id", "Kimlik Kolonu"),
                            ("donem", "Dönem Kolonu")):
        if meta.get(anahtar):
            sec.append([etiket, str(meta[anahtar])])
    haric = durum.get("haric_kolonlar") or []
    if haric:
        sec.append(["Süreç Dışı Kolon", "%d kolon" % len(haric)])
    return sec


def _calismalar(en_fazla=CALISMA_LISTE_SINIRI, aktif=None):
    """Calisma ozetleri, EN SON ISLEM GORENDEN baslayarak.

    Hic baslamamis (bos) calismalar listeye girmez; su an acik olan
    haric - kullanici hangisinde oldugunu gormeli."""
    from concurrent import futures
    yeni, eski = _calisma_kimlikleri()
    adaylar = (yeni + eski)[:max(en_fazla, CALISMA_LISTE_SINIRI)]

    def oku(calisma):
        try:
            return _ozet_oku(calisma)
        except Exception as e:
            return {"calisma_id": calisma, "ad": calisma,
                    "hata": "Kayıt okunamadı (%s)."
                            % _hata_kaydet("calismalar:oku", e)}

    # Ozetler PARALEL okunur: her okuma ayri bir folder istegi.
    with futures.ThreadPoolExecutor(max_workers=8) as havuz:
        ozetler = list(havuz.map(oku, adaylar))
    cikti = []
    for oz in ozetler:
        oz.pop("_sahip", None)
        if not oz.get("hata") and not oz.get("baslamis") \
                and oz.get("calisma_id") != aktif:
            continue
        cikti.append(oz)
    # Zaman ISO bicimde: metin siralamasi zaman siralamasi. Zamani
    # olmayan (okunamayan) kayitlar sona.
    cikti.sort(key=lambda c: c.get("zaman") or "", reverse=True)
    return cikti[:en_fazla]


def _gizli_klasorler(gosterilen):
    """PROJE_HAFIZASI'nda olup Arşiv'de GÖRÜNMEYEN v-klasörleri ve nedeni:

      Çalışma dosyası yok     : calisma.json silinmiş, artık dosyalar kalmış
      Başlanmamış çalışma     : açılmış ama hiçbir adım yapılmamış
      Boş klasör              : silinmiş bir çalışmadan kalmış, içi boş
    Başka kullanıcının çalışması listelenmez. Doner: [{ad, neden, dosya}]."""
    hafiza = _hafiza()
    dosyalar = {}
    for y in _hafiza_yollari():
        m = re.match(r"^/(v\d{1,6})/(.+)$", _yol_normal(y))
        if m:
            dosyalar.setdefault(m.group(1), []).append(m.group(2))
    adlar = set(dosyalar)
    # Bos klasorler dosya listesinde gorunmez; kok klasorun ayrintisindan.
    try:
        kok = hafiza.get_path_details("/") or {}
        for c in kok.get("children") or []:
            ad = str(c.get("name") or c.get("fullPath") or "").strip("/")
            if c.get("directory") and V_KALIP.match(ad):
                adlar.add(ad)
    except Exception:
        pass
    ben = _sahip_ozeti()
    kayit = _calisma_kaydi_oku()
    cikti = []
    for ad in sorted(adlar - set(gosterilen), key=lambda k: int(k[1:])):
        icerik = dosyalar.get(ad) or []
        sahip = (kayit.get(ad) or {}).get("sahip")
        # BOS KLASOR: silinmis bir calismadan kalmis. Numarasi yeni calismaya
        # zaten yeniden verilir (_yeni_calisma_id dosyasi olmayan klasoru bos
        # sayar); silinebilsin diye listelenir. Baskasinin kayitli (henuz
        # dosyasi yazilmamis) calismasi listelenmez.
        if not icerik:
            if sahip and sahip != ben:
                continue
            cikti.append({"ad": ad, "neden": "Boş klasör · silinmiş bir "
                          "çalışmadan kalmış", "dosya": 0})
            continue
        if "calisma.json" not in icerik:
            if sahip and sahip != ben:
                continue
            cikti.append({"ad": ad, "neden": "Çalışma dosyası yok · %d dosya kalmış"
                          % len(icerik), "dosya": len(icerik)})
            continue
        try:
            sahip = sahip or _v_sahibi(ad)
        except Exception:
            pass
        if sahip and sahip != ben:
            continue
        try:
            oz = _ozet_oku(ad)
            neden = ("Başlanmamış çalışma" if not oz.get("baslamis")
                     else "Liste sınırının dışında")
        except Exception:
            neden = "Çalışma dosyası okunamadı"
        cikti.append({"ad": ad, "neden": neden, "dosya": len(icerik)})
    return cikti


def _son_calisma_id():
    """Kimliksiz acilista acilacak calisma: en son islem goren. Hicbiri
    baslamamissa en buyuk numarali (bos) calisma yeniden kullanilir -
    her F5'te yeni bos bir calisma acilmasin. Hic yoksa yeni numara."""
    son = _calismalar(en_fazla=1)
    if son:
        return son[0]["calisma_id"]
    yeni, _ = _calisma_kimlikleri()
    return yeni[0] if yeni else _yeni_calisma_id()


@app.route("/calisma_kopyala", methods=["POST"])
def calisma_kopyala_endpoint():
    """Onceki bir calismanin KOPYASIYLA yeni calisma baslatir.

    Orijinale DOKUNULMAZ. Kopya ayni kararlari, sohbet gecmisini ve
    calisma klasorundeki dosyalari (sozluk kopyasi, birlestirme sonucu,
    AMP ciktilari) tasir; kullanici herhangi bir adima geri donup
    duzeltip devam edebilir.

    Hedef: su an acik calisma HIC BASLAMAMISSA onun numarasi (baslangic
    ekranindan secildiginde bos bir numara harcanmasin), degilse yeni
    numara."""
    try:
        istek = request.get_json(force=True) or {}
        kaynak = _temiz(istek.get("kaynak"))
        mevcut = _calisma_id(istek)
        kaynak_anahtar = _oturum_anahtari(kaynak)       # erisim denetimi
        durum = _durum_al(kaynak_anahtar)
        if not _calisma_basladi_mi(durum):
            raise ValueError("Kopyalanacak çalışma henüz başlamamış.")

        hedef = None
        if _v_mi(mevcut) and mevcut != kaynak:
            try:
                if not _calisma_basladi_mi(_durum_al(_oturum_anahtari(mevcut))):
                    hedef = mevcut
            except Exception:
                hedef = None
        hedef = hedef or _yeni_calisma_id()
        hedef_anahtar = _oturum_anahtari(hedef)

        # Kaynak klasordeki dosyalar hedef klasore. Kayit dosyasinin
        # kendisi atlanir; asagida yeni kimlikle yaziliyor.
        hafiza = _hafiza()
        on_ek = "/%s/" % kaynak_anahtar
        for yol in _hafiza_yollari():
            if not yol.startswith(on_ek) or yol.endswith("/calisma.json"):
                continue
            with hafiza.get_download_stream(yol) as akim:
                icerik = akim.read()
            hafiza.upload_stream("/%s/%s" % (hedef_anahtar, yol[len(on_ek):]),
                                 icerik)

        # Durumdaki klasor yollari yeni klasoru gostersin.
        metin = json.dumps(durum, ensure_ascii=False).replace(
            on_ek, "/%s/" % hedef_anahtar)
        yeni = json.loads(metin)
        yeni["_oturum_id"] = hedef_anahtar
        yeni["_sahip"] = _sahip_ozeti()
        yeni["_kopya_kaynagi"] = kaynak
        # Eski bicimli AMP klasoru kaynaga ait: kopya kendi klasorune yazar.
        yeni.pop("_amp_klasor", None)
        yeni.pop("_oneri_is", None)
        yeni = _updt_kopyala(durum, yeni)
        _kaydet(hedef_anahtar, yeni)
        return jsonify({"calisma_id": hedef, "kaynak": kaynak})
    except Exception as e:
        return jsonify(_hata_govdesi("calisma_kopyala", e,
                                     "Çalışma kopyalanamadı."))


def _updt_kopyala(kaynak_durum, yeni):
    """Kopya calismanin UPDT veri ve UPDT sozlugu kendine ait olmali:
    kaynagin UPDT veri setleri yeni calismanin adlarina (<EK>_UPDT_VERI,
    <EK>_UPDT_SOZLUK) kopyalanir ve durumdaki adlar degistirilir. BAZ veri
    ve BAZ sozluk hic degismedigi icin paylasilir. Spark boyutundaki UPDT
    veri webapp'te kopyalanmaz: adi degistirilmez; kopya 01.3'u yeniden
    onaylayinca kendi UPDT verisini BAZ'dan yazar."""
    from fe_agent import amp as amp_mod, motor
    eski_veri, yeni_veri = amp_mod.updt_veri_adi(kaynak_durum), amp_mod.updt_veri_adi(yeni)
    eski_soz, yeni_soz = amp_mod.updt_sozluk_adi(kaynak_durum), amp_mod.updt_sozluk_adi(yeni)
    if eski_veri == yeni_veri:
        return yeni
    degis = {}
    kayit = ((yeni.get("amp_cikti") or {}).get("veri") or {})
    kaynak = (kayit.get("kaynak") or yeni.get("veri_seti"))
    if kayit.get("dataset") == eski_veri:
        try:
            if motor.sec([eski_veri])[0] == motor.PANDAS:
                amp_mod._pandas_yaz(yeni_veri, akis_durum._df_oku(eski_veri, onbellek=False),
                                    kaynak or eski_veri)
                degis[eski_veri] = yeni_veri
        except Exception:
            pass
    if yeni.get("updt_sozluk") == eski_soz:
        yeni.pop("_updt_sozluk_imza", None)
        degis[eski_soz] = yeni_soz
    if not degis:
        return yeni
    metin = json.dumps(yeni, ensure_ascii=False)
    for e, y in degis.items():
        metin = metin.replace('"%s"' % e, '"%s"' % y)
    yeni = json.loads(metin)
    if eski_soz in degis:
        try:
            amp_mod.updt_sozluk_yayinla(yeni)
        except Exception:
            pass
    return yeni


def _klasor_dosyalari(hafiza, kimlik):
    """Calisma klasorundeki dosyalar: klasorun ayrintisi (get_path_details)
    ile butun klasorun listesinin BIRLESIMI. Biri bayat ya da eksik
    donerse silme "bitti" sanilmasin diye ikisine de bakilir.
    Doner: [yol] - klasor yoksa []."""
    on_ek = "/%s/" % kimlik
    cikti = {_yol_normal(y) for y in _hafiza_yollari()
             if _yol_normal(y).startswith(on_ek)}
    try:
        d = hafiza.get_path_details("/%s" % kimlik) or {}
        yigin = list(d.get("children") or [])
        while yigin:
            c = yigin.pop() or {}
            yol = c.get("fullPath") or c.get("path")
            if c.get("directory"):
                yigin.extend(c.get("children") or [])
            elif yol:
                cikti.add(_yol_normal(yol))
    except Exception:
        pass
    return sorted(cikti)


def _klasoru_sil(hafiza, kimlik):
    """Calisma klasorunu siler. Once klasorun kendisi tek istekle; dosya
    kalirsa dosyalar PARALEL silinir. Doner: silinemeyen dosyalar."""
    from concurrent import futures
    try:
        hafiza.delete_path("/%s" % kimlik)
    except Exception as e:
        _hata_kaydet("calisma_sil:klasor", e)
        try:
            hafiza.delete_path("/%s/" % kimlik)     # bazi depolar klasoru boyle ister
        except Exception:
            pass
    kalan = _klasor_dosyalari(hafiza, kimlik)
    if not kalan:
        return []

    def sil(yol):
        try:
            hafiza.delete_path(yol)
        except Exception as e:
            _hata_kaydet("calisma_sil:dosya", e)
    with futures.ThreadPoolExecutor(max_workers=8) as havuz:
        list(havuz.map(sil, kalan))
    try:
        hafiza.delete_path("/%s" % kimlik)       # bos kalan klasor
    except Exception:
        pass
    return _klasor_dosyalari(hafiza, kimlik)


# Webapp disinda calisan Spark isleri (profil, AMP yazimi) silinen
# calismanin klasorune sonradan yazabilir; KorunanKlasor onlari
# durduramaz. Silmeden sonra klasor bu araliklarla yeniden kontrol edilir,
# dosya cikmissa yeniden silinir.
GEC_TEMIZLIK_SN = (20, 60, 300, 900)


def _gec_yazilanlari_temizle(kimlik):
    def calis():
        for bekle in GEC_TEMIZLIK_SN:
            time.sleep(bekle)
            try:
                hafiza = _hafiza()
                if _klasor_dosyalari(hafiza, kimlik):
                    _klasoru_sil(hafiza, kimlik)
            except Exception as e:
                _hata_kaydet("calisma_sil:gec_temizlik", e)
    threading.Thread(target=calis, daemon=True).start()


def _klasor_duruyor_mu(hafiza, kimlik):
    """Kok klasorde bu adla bir klasor hala var mi (bos olsa da)?"""
    try:
        kok = hafiza.get_path_details("/") or {}
    except Exception:
        return False
    return any(c.get("directory")
               and str(c.get("name") or c.get("fullPath") or "").strip("/") == kimlik
               for c in kok.get("children") or [])


@app.route("/calisma_sil", methods=["POST"])
def calisma_sil_endpoint():
    """Bir calismayi "Çalışmalarım"dan KALICI olarak siler.

    Silinen: calismanin klasorundeki her dosya (/v3/...: calisma kaydi,
    sozluk kopyasi, birlestirme sonucu, AMP ciktilari). Eski bicimli
    kayitta tek dosya (/oturum_<anahtar>.json).
    SILINMEYEN: Dataiku dataset'leri. Onlar projede ortak; baska bir
    calisma ya da kullanici ayni dataset'i kullaniyor olabilir.

    Numara CALISMA_KAYDI'ndan CIKARILIR ve yeniden verilebilir (bkz.
    _yeni_calisma_id: en kucuk bos numara). Yalnizca sahibi silebilir:
    _oturum_anahtari baskasinin calismasinda CalismaErisimYok atar.

    Silinen calisma su an ACIK olansa yanit "sonraki"yi tasir: istemci
    kullanicinin en son calismasina (yoksa yeni bos bir calismaya) gecer."""
    try:
        istek = request.get_json(force=True) or {}
        hedef = _temiz(istek.get("calisma"))
        if not hedef:
            raise ValueError("Silinecek çalışma belirtilmedi.")
        mevcut = _calisma_id(istek)
        hafiza = _hafiza()

        # HIZ: her folder islemi Dataiku'ya ayri bir istek. Toplam: kayit 1
        # okuma, klasor 1 silme, 1 kontrol, kayit 1 yazma; sahiplik
        # temizligi arka planda.
        if _v_mi(hedef):
            kayit = _calisma_kaydi_oku(kati=True)
            sahip = (kayit.get(hedef) or {}).get("sahip") or _v_sahibi(hedef)
            if sahip and sahip != _sahip_ozeti():
                raise CalismaErisimYok("Bu çalışma başka bir kullanıcıya ait.")
            anahtar = hedef
            # ONCE KAYITTAN CIKAR VE YAZMAYI KAPAT, SONRA KLASORU SIL:
            # kayitta olmayan calismaya istek yazamaz (bkz. _kaydet), suren
            # arka plan isleri de klasore yazamaz (akis_durum.KorunanKlasor).
            girdi = kayit.pop(hedef, None)
            _calisma_kaydi_yaz(kayit)
            akis_durum.SILINEN_CALISMALAR.add(hedef)
            kalan = _klasoru_sil(hafiza, anahtar)
            if kalan:
                akis_durum.SILINEN_CALISMALAR.discard(hedef)
                # Silinemedi: kayit geri yazilir, calisma listede kalir.
                try:
                    geri = _calisma_kaydi_oku(kati=True)
                    geri[hedef] = girdi or {"sahip": _sahip_ozeti()}
                    _calisma_kaydi_yaz(geri)
                except Exception as e:
                    _hata_kaydet("calisma_sil:geri", e)
                kod = _hata_kaydet("calisma_sil:kalan",
                                   RuntimeError(", ".join(kalan[:5])))
                return jsonify({"hata": True, "metin":
                                "%s klasöründe %d dosya silinemedi (hata kodu: %s). "
                                "Çalışma listede bırakıldı; tekrar deneyin."
                                % (hedef, len(kalan), kod)})
            # Silme sirasinda biten bir istek dosya yazdiysa bir kez daha.
            if _klasor_dosyalari(hafiza, anahtar):
                _klasoru_sil(hafiza, anahtar)
            _gec_yazilanlari_temizle(anahtar)
        else:
            anahtar = _oturum_anahtari(hedef)          # erisim denetimi
            try:
                hafiza.delete_path(akis._yol(anahtar))
            except Exception as e:
                _hata_kaydet("calisma_sil:dosya", e)

        # Ortak veri seti sahiplikleri de birakilir: numara yeniden
        # verilince yeni calisma eskisinin tablosunu kendi sanmasin.
        # Kullaniciyi bekletmesin diye arka planda.
        def sahiplik():
            try:
                from fe_agent import akis_durum as _ad
                _ad.sahiplikleri_birak(anahtar)
            except Exception as e:
                _hata_kaydet("calisma_sil:sahiplik", e)
        threading.Thread(target=sahiplik, daemon=True).start()

        govde = {"tamam": True, "silinen": hedef}
        if _v_mi(hedef) and _klasor_duruyor_mu(hafiza, hedef):
            govde["not"] = ("%s çalışmasının klasörü boşaltıldı ama Dataiku "
                            "klasörün kendisini silmedi. Dataiku'da %s "
                            "ekranından silebilirsiniz (%s); boş klasör yeni "
                            "çalışmalara engel olmaz."
                            % (hedef, akis_durum.HAFIZA_FOLDER, akis_durum.hafiza_goster("/%s" % hedef)))
        if hedef == mevcut:
            govde["sonraki"] = _son_calisma_id()
        return jsonify(govde)
    except CalismaErisimYok as e:
        return jsonify({"hata": True, "metin": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("calisma_sil", e,
                                     "Çalışma silinemedi."))


# ===========================================================================
# DAGILIM SEKMESI
# ---------------------------------------------------------------------------
# Sag paneldeki DAĞILIM sekmesi: secilen TEK kolonun dagilimi, secilen
# sette (Tümü / Train / Validasyon / Test). TAM VERI (orneklem yok).
# Set secimi ancak bolme uygulandiktan sonra anlamli; oncesinde Tümü.
# ===========================================================================
DAGILIM_KUTU = 20          # histogram kutu sayisi (sayisal)
DAGILIM_KATEGORI = 15      # gosterilen en sik kategori sayisi
_DAGILIM_SET = {"train": "egitim", "val": "val", "test": "test"}


def _yuvarla(x, basamak=4):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    if x != x or x in (float("inf"), float("-inf")):
        return None
    return round(x, basamak)


def _dagilim_hesapla(seri):
    """Tek kolonun dagilim ozeti (tam seri)."""
    import numpy as np
    import pandas as pd
    n = int(len(seri))
    bos = int(seri.isna().sum())
    dolu = seri.dropna()
    sonuc = {"n": n, "bos": bos, "bos_oran": _yuvarla(bos / n if n else 0.0),
             "tekil": int(dolu.nunique())}
    sayisal = (pd.api.types.is_numeric_dtype(seri)
               and not pd.api.types.is_bool_dtype(seri))
    if not len(dolu):
        sonuc["tip"] = "sayısal" if sayisal else "kategorik"
        return sonuc
    if sayisal:
        v = dolu.astype(float)
        v = v[np.isfinite(v)]
        q = v.quantile([0, .01, .25, .5, .75, .99, 1]).tolist()
        sonuc["tip"] = "sayısal"
        sonuc["yuzdelik"] = dict(zip(
            ["min", "p1", "p25", "medyan", "p75", "p99", "maks"],
            [_yuvarla(x) for x in q]))
        sonuc["ortalama"] = _yuvarla(v.mean())
        # HISTOGRAM: az sayida tam sayi degerde her deger kendi cubugu.
        tekiller = np.sort(v.unique())
        if len(tekiller) <= DAGILIM_KUTU and bool((tekiller % 1 == 0).all()):
            sayim = v.value_counts().sort_index()
            sonuc["histogram"] = [{"etiket": ("%d" % k), "adet": int(c)}
                                  for k, c in sayim.items()]
            sonuc["histogram_tur"] = "deger"
        else:
            # ARALIK %1-%99: tek bir uc deger (1e6 gibi) butun cubuklari
            # ilk kutuya yigmasin. Disarida kalan deger sayisi ayrica
            # yazilir; hicbir deger gizlenmez.
            alt_s, ust_s = (q[1], q[5]) if q[5] > q[1] else (q[0], q[6])
            icerde = v[(v >= alt_s) & (v <= ust_s)]
            sonuc["histogram_disari"] = int(len(v) - len(icerde))
            adet, sinir = np.histogram(icerde, bins=DAGILIM_KUTU,
                                       range=(alt_s, ust_s))
            sonuc["histogram"] = [
                {"alt": _yuvarla(sinir[i]), "ust": _yuvarla(sinir[i + 1]),
                 "adet": int(adet[i])} for i in range(len(adet))]
            sonuc["histogram_tur"] = "aralik"
        # AYKIRI: IQR disi (1,5 x IQR).
        q1, q3 = q[2], q[4]
        iqr = q3 - q1
        alt, ust = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        disari = int(((v < alt) | (v > ust)).sum())
        sonuc["aykiri"] = {"alt_sinir": _yuvarla(alt), "ust_sinir": _yuvarla(ust),
                           "adet": disari,
                           "oran": _yuvarla(disari / len(v) if len(v) else 0)}
        # BUDAMA ONERISI: %1 - %99 sinirlarina cekme; kac deger etkilenir.
        etk = int(((v < q[1]) | (v > q[5])).sum())
        sonuc["budama"] = {"alt": _yuvarla(q[1]), "ust": _yuvarla(q[5]),
                           "adet": etk,
                           "oran": _yuvarla(etk / len(v) if len(v) else 0)}
    else:
        sayim = dolu.astype(str).value_counts()
        ust_k = sayim.head(DAGILIM_KATEGORI)
        sonuc["tip"] = "kategorik"
        sonuc["kategoriler"] = [{"etiket": str(k), "adet": int(c)}
                                for k, c in ust_k.items()]
        sonuc["diger"] = int(sayim.iloc[DAGILIM_KATEGORI:].sum()) \
            if len(sayim) > DAGILIM_KATEGORI else 0
        sonuc["diger_kategori"] = max(len(sayim) - DAGILIM_KATEGORI, 0)
    return sonuc


# ===========================================================================
# SFA EKRANI (Değişken Analizi sekmesi)
# ---------------------------------------------------------------------------
#   /sfa_degiskenler  degisken listesi (IV, C-value, egilim, karar ozeti)
#   /sfa_degisken     tek degisken: metrikler, grafik tablolari, karar
#   /sfa_karar  POST  kullanicinin karari (yapay zekanin ustune yazar)
#   /sfa_ai           yapay zeka karar isinin ilerlemesi
# ===========================================================================
def _karar_ozet_metni(k):
    from fe_agent import sfa_karar
    if not k:
        return ""
    if k.get("kullan") == "hayir":
        return "Modele girmez"
    parca = []
    if k.get("tip") not in (None, "", "yok"):
        from fe_agent import tip_donusum
        parca.append("Tip: %s" % (tip_donusum.hedef_tip(k["tip"]) or k["tip"]).capitalize())
    if k.get("ayriklastirma") == "onerilen":
        parca.append("Aralık")
    else:
        if k.get("aykiri") == "winsor":
            parca.append("Winsor")
        if k.get("donusum") not in (None, "yok"):
            parca.append(sfa_karar.ETIKET["donusum"].get(k["donusum"], k["donusum"]))
    if k.get("eksik") == "isaret":
        parca.append("Eksik İşareti")
    return " · ".join(parca) or "Olduğu gibi"


@app.route("/sfa_ai")
def sfa_ai_endpoint():
    from fe_agent import sfa_karar
    try:
        d = sfa_karar.ai_durumu(request.args.get("is") or "")
        return jsonify(d or {"durum": "yok"})
    except Exception as e:
        kod = _hata_kaydet("sfa_ai", e)
        return jsonify({"durum": "bitti", "hata": "Durum okunamadı (%s)." % kod})


@app.route("/sfa_degiskenler")
def sfa_degiskenler_endpoint():
    from fe_agent import akis_faz02
    try:
        anahtar = _oturum_anahtari(_temiz(request.args.get("oturum_id")))
        durum = _durum_al(anahtar)
        detay = akis_faz02.sfa_detay_oku(durum)
        if not detay:
            return jsonify({"tamam": True, "degiskenler": [],
                            "not": "%s adımından sonra dolar."
                                   % akis_atif.adim("sfa")})
        kararlar = akis_faz02.sfa_kararlari_oku(durum)
        liste = []
        for ad, d in detay.items():
            k = kararlar.get(ad) or {}
            m = d.get("sfa") or {}
            liste.append({
                "ad": ad, "tip": m.get("tip"), "iv": d.get("ham_iv"),
                "c": (m.get("c") or {}).get("ham"), "sekil": d.get("sekil"),
                "aralik": d.get("aralik_sayisi"), "hassas": d.get("hassas"),
                "sizinti": d.get("sizinti"), "eksik": m.get("eksik_orani"),
                "karar": _karar_ozet_metni(k), "kaynak": k.get("kaynak"),
            })
        liste.sort(key=lambda o: -(o["iv"] or 0))
        s = durum.get("sfa") or {}
        return jsonify({"tamam": True, "degiskenler": liste, "ai_is": s.get("ai_is"),
                        "onaylandi": bool(s.get("onaylandi"))})
    except Exception as e:
        kod = _hata_kaydet("sfa_degiskenler", e)
        return jsonify({"tamam": False, "hata": "SFA sonuçları okunamadı (%s)." % kod})


@app.route("/sfa_degisken")
def sfa_degisken_endpoint():
    from fe_agent import akis_faz02
    try:
        anahtar = _oturum_anahtari(_temiz(request.args.get("oturum_id")))
        durum = _durum_al(anahtar)
        kolon = str(request.args.get("kolon") or "")
        detay = akis_faz02.sfa_detay_oku(durum)
        if kolon not in detay:
            return jsonify({"tamam": False, "hata": "'%s' için SFA sonucu yok." % kolon})
        d = dict(detay[kolon])
        d["karar"] = akis_faz02.sfa_kararlari_oku(durum).get(kolon) or {}
        return jsonify({"tamam": True, "degisken": d})
    except Exception as e:
        kod = _hata_kaydet("sfa_degisken", e)
        return jsonify({"tamam": False, "hata": "Değişken okunamadı (%s)." % kod})


@app.route("/sfa_karar", methods=["POST"])
def sfa_karar_endpoint():
    from fe_agent import akis_faz02, sfa_karar
    from fe_agent.akis_durum import AdimHatasi
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        kolon = str(istek.get("kolon") or "")
        yol = (durum.get("sfa") or {}).get("karar_dosya")
        detay = akis_faz02.sfa_detay_oku(durum)
        if not yol or kolon not in detay:
            return jsonify({"tamam": False, "hata": "Bu değişken için SFA kararı yok."})
        alanlar = {k: v for k, v in (istek.get("karar") or {}).items()
                   if k in sfa_karar.KARAR_ALANLARI}
        kategorik = (detay[kolon].get("sfa") or {}).get("tip") == "kategorik"
        # TIP DEGISTIYSE degiskenin SFA'si yeni tiple yeniden hesaplanir;
        # formun eski tipe gore doldurulmus alanlari yerine yeni tipin
        # kural karari yazilir (kullanici sonra degistirebilir).
        simdiki = detay[kolon].get("tip_uygulanan") or "yok"
        istenen = alanlar.get("tip") or simdiki
        yeni_detay = None
        if "tip" in alanlar and istenen != simdiki:
            try:
                yeni_detay, kural = akis_faz02.sfa_tip_degistir(
                    durum, kolon, None if istenen == "yok" else istenen)
            except AdimHatasi as e:
                return jsonify({"tamam": False, "hata": str(e)})
            _kaydet(anahtar, durum)
            yeni = sfa_karar.kullanici_karari(yol, kolon, alanlar, kategorik,
                                              yeni_karar=kural)
        else:
            yeni = sfa_karar.kullanici_karari(yol, kolon, alanlar, kategorik)
        govde = {"tamam": True, "karar": yeni, "ozet": _karar_ozet_metni(yeni)}
        if yeni_detay is not None:
            d = dict(yeni_detay)
            d["karar"] = yeni
            m = d.get("sfa") or {}
            govde["degisken"] = d
            govde["liste"] = {"tip": m.get("tip"), "iv": d.get("ham_iv"),
                              "c": (m.get("c") or {}).get("ham"), "sekil": d.get("sekil"),
                              "aralik": d.get("aralik_sayisi"), "sizinti": d.get("sizinti"),
                              "eksik": m.get("eksik_orani")}
        return jsonify(govde)
    except Exception as e:
        kod = _hata_kaydet("sfa_karar", e)
        return jsonify({"tamam": False, "hata": "Karar kaydedilemedi (%s)." % kod})


@app.route("/dagilim")
def dagilim_endpoint():
    """DAĞILIM sekmesi. ?oturum_id=&kolon=&set=tumu|train|val|test
    Kolon verilmezse yalnizca kolon listesi doner."""
    try:
        anahtar = _oturum_anahtari(_temiz(request.args.get("oturum_id")))
        durum = _durum_al(anahtar)
        if not durum.get("veri_seti"):
            return jsonify({"tamam": True, "kolonlar": [],
                            "not": "Veri seti seçildikten sonra dolar."})
        df = akis.modelleme_df(durum)
        haric = {str(k) for k in (durum.get("haric_kolonlar") or [])}
        kolonlar = [str(c) for c in df.columns if str(c) not in haric]
        govde = {"tamam": True, "kolonlar": kolonlar}
        kolon = str(request.args.get("kolon") or "")
        if not kolon:
            return jsonify(govde)
        if kolon not in df.columns:
            govde.update({"tamam": False,
                          "hata": "'%s' kolonu tabloda yok." % kolon})
            return jsonify(govde)

        istenen = str(request.args.get("set") or "tumu")
        seri = df[kolon]
        set_notu = ""
        if istenen in _DAGILIM_SET:
            if not (durum.get("bolme") or {}).get("kalici"):
                istenen = "tumu"
                set_notu = ("Bölme henüz uygulanmadı; tüm satırlar "
                            "gösteriliyor.")
            else:
                try:
                    maske = akis.setler(durum, df)[_DAGILIM_SET[istenen]]
                    seri = seri[maske.reindex(df.index).fillna(False).astype(bool)]
                except Exception as e:
                    istenen = "tumu"
                    set_notu = ("Set ayrılamadı (%s); tüm satırlar "
                                "gösteriliyor." % _hata_kaydet("dagilim:set", e))
        govde.update({"kolon": kolon, "set": istenen, "set_notu": set_notu,
                      "dagilim": _dagilim_hesapla(seri)})
        return jsonify(govde)
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("dagilim", e, "Dağılım hesaplanamadı."))


# VERI ONIZLEME (Degiskenler sekmesinin ustu): veri setinin BUTUN kolonlari,
# ilk 10 satir. Donem kolonu secildiyse HER DONEMIN ilk 10 satiri, donemler
# zaman sirasinda. Orneklem degil: tablo sirasindaki ilk satirlar, yalniz
# gostermek icin (hicbir hesapta kullanilmaz).
ONIZLEME_SATIR = 10

# Son onizleme calisma basina bellekte: Excel ayni satirlari yeniden okumadan
# yazsin (donem varsa okuma butun tabloyu taradigi icin pahali). Bellekte
# yoksa (backend yeniden basladi) yeniden hesaplanir; icerik imzasi
# ekrandakiyle tutmazsa Excel yazilmaz.
_ONIZLEME_ONBELLEK = {}
_ONIZLEME_KILIT = threading.Lock()


def _onizleme_degeri(v):
    import pandas as pd
    try:
        if v is None or (not isinstance(v, str) and pd.isna(v)):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(v, float) and float(v).is_integer():
        return str(int(v))
    return str(v)


def _onizleme_excel_degeri(v):
    """Excel hucresi: sayi kolonu SAYI olarak yazilir (metin-sayi uyarisi
    olmasin); 15 haneyi asan tam sayi Excel'de son haneleri yitirdigi icin
    metin kalir. Bos -> None, digerleri metin."""
    import numbers
    if _onizleme_degeri(v) is None:
        return None
    if isinstance(v, bool) or type(v).__name__ == "bool_":
        return str(v)
    if isinstance(v, numbers.Integral):
        return int(v) if abs(int(v)) < 10 ** 15 else str(int(v))
    if isinstance(v, numbers.Real):
        f = float(v)
        if f != f or f in (float("inf"), float("-inf")):
            return str(v)
        if f.is_integer() and abs(f) >= 10 ** 15:
            return str(int(f))
        return f
    return _onizleme_degeri(v)


def _onizleme_secenekleri(durum):
    """Veri ve Sözlük'teki veri secimi (yeni duzen, 01.3'ten sonra):
    [{kod, ad}] - once Güncel (UPDT veri), sonra Baz (BAZ veri). Eski
    calismada ve 01.3 oncesinde bos (tek tablo gosterilir)."""
    from fe_agent import amp as amp_mod
    kayit = (durum.get("amp_cikti") or {}).get("veri") or {}
    baz = (durum.get("amp_ham") or {}).get("dataset") or ""
    if not baz.endswith("_BAZ_VERI"):
        return []
    updt = kayit.get("dataset") if str(kayit.get("dataset") or "").endswith("_UPDT_VERI") \
        else amp_mod.updt_veri_adi(durum)
    return [{"kod": "updt", "ad": updt,
             "yazildi": str(kayit.get("dataset") or "").endswith("_UPDT_VERI")},
            {"kod": "baz", "ad": baz}]


def _onizleme_hesapla(durum, kaynak="updt"):
    """{kolonlar, satirlar (ekran metni), excel (tipli), donem, gruplar,
    imza}. Veri ve sozluge yazmaz; yalniz okur. kaynak="baz": BAZ veri
    (secilen tablonun birebir kopyasi; yeni duzende)."""
    import pandas as pd
    donem = str((durum.get("meta") or {}).get("donem") or "")
    secenekler = _onizleme_secenekleri(durum)
    baz = kaynak == "baz" and len(secenekler) > 1
    if baz:
        df = akis_durum._df_oku(secenekler[1]["ad"], limit=-1 if donem else ONIZLEME_SATIR)
    else:
        df = akis.modelleme_df(durum, limit=-1 if donem else ONIZLEME_SATIR)
    # 01.2.3.1'de veri setinden cikarilan kolonlar gosterilmez (AMP_VERISETI
    # yazilmadan once okunan tam kopyada da). Baz veri oldugu gibi.
    cikan = set() if baz else akis_durum.cikarilan_kolonlar(durum)
    if cikan:
        df = df[[c for c in df.columns if str(c) not in cikan]]
    kolonlar = [str(c) for c in df.columns]
    gruplar, parcalar = [], []
    if donem and donem in df.columns:
        from fe_agent.birlestirme import donem_serisi, donem_sirala
        seri = donem_serisi(df[donem])
        for d in donem_sirala(pd.unique(seri.dropna())):
            maske = seri == d
            parca = df[maske.values].head(ONIZLEME_SATIR)
            gruplar.append({"donem": d, "satir": int(maske.sum()),
                            "gosterilen": int(len(parca))})
            parcalar.append(parca)
        bos = int(seri.isna().sum())
        if bos:
            parca = df[seri.isna().values].head(ONIZLEME_SATIR)
            gruplar.append({"donem": None, "satir": bos,
                            "gosterilen": int(len(parca))})
            parcalar.append(parca)
        goster = pd.concat(parcalar) if parcalar else df.head(0)
    else:
        donem = ""
        goster = df.head(ONIZLEME_SATIR)
    hamlar = list(goster.itertuples(index=False, name=None))
    satirlar = [[_onizleme_degeri(v) for v in r] for r in hamlar]
    excel = [[_onizleme_excel_degeri(v) for v in r] for r in hamlar]
    imza = hashlib.md5(json.dumps([kolonlar, satirlar, kaynak], ensure_ascii=False)
                       .encode("utf-8")).hexdigest()
    # Gosterilen tablonun adi: teyitten sonra AMP_VERISETI (son hal),
    # oncesinde kullanicinin sectigi veri seti.
    try:
        ad, amp_mi = akis.modelleme_kaynagi(durum)
    except Exception:
        ad, amp_mi = durum.get("veri_seti"), False
    # Secimden sonra okunan tablo hep AMP_VERISETI (teyit oncesi HAM kopya).
    if amp_mi or ad != durum.get("veri_seti"):
        kaynak_ad = ((durum.get("amp_cikti") or {}).get("veri") or {}).get("ad") \
            or akis.AMP_VERI_ADI
    else:
        kaynak_ad = str(ad or "")
    updt_not = ""
    if baz:
        kaynak_ad = secenekler[1]["ad"]
    elif secenekler:
        kaynak_ad = secenekler[0]["ad"]
        if not secenekler[0].get("yazildi"):
            # Yeni duzen, 01.3 oncesi: UPDT veri henuz yazilmadi; gorunen
            # tablo baz verinin bugune kadarki kararlarla hali.
            updt_not = ("%s, Değişken Listesi ve Tip Kontrolü onayında yazılır. Şimdi "
                        "görünen, baz verinin bugüne kadarki kararlarla (tip dönüşümleri, "
                        "çıkarılan kolonlar) hâli." % kaynak_ad)
    return {"kolonlar": kolonlar, "satirlar": satirlar, "excel": excel,
            "kaynak_ad": kaynak_ad, "amp": bool(amp_mi),
            "kaynak": "baz" if baz else "updt", "secenekler": secenekler,
            "updt_not": updt_not,
            "donem": donem or None, "gruplar": gruplar, "imza": imza,
            "toplam_satir": int(len(df)) if donem else None}


@app.route("/veri_onizleme")
def veri_onizleme_endpoint():
    try:
        anahtar = _oturum_anahtari(_temiz(request.args.get("oturum_id")))
        durum = _durum_al(anahtar)
        if not durum.get("veri_seti"):
            return jsonify({"tamam": True, "kolonlar": [], "satirlar": [],
                            "not": "Veri seti seçildikten sonra dolar."})
        kaynak = "baz" if request.args.get("kaynak") == "baz" else "updt"
        sonuc = _onizleme_hesapla(durum, kaynak)
        with _ONIZLEME_KILIT:
            _ONIZLEME_ONBELLEK[(anahtar, kaynak)] = sonuc
        govde = {k: v for k, v in sonuc.items() if k != "excel"}
        govde["tamam"] = True
        return jsonify(govde)
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("veri_onizleme", e, "Önizleme okunamadı."))


@app.route("/sozluk_baz")
def sozluk_baz_endpoint():
    """Baz sozluk (<EK>_BAZ_SOZLUK): secilen sozlugun birebir kopyasi,
    butun satirlariyla, salt okunur. {kolonlar, satirlar, ad}."""
    try:
        anahtar = _oturum_anahtari(_temiz(request.args.get("oturum_id")))
        durum = _durum_al(anahtar)
        ad = durum.get("baz_sozluk")
        if not ad:
            return jsonify({"tamam": True, "kolonlar": [], "satirlar": [], "ad": "",
                            "not": "Baz sözlük sözlük seçildikten sonra dolar."})
        df = akis_durum._df_oku(ad)
        satirlar = [[_onizleme_degeri(v) for v in r]
                    for r in df.itertuples(index=False, name=None)]
        return jsonify({"tamam": True, "ad": ad, "kolonlar": [str(c) for c in df.columns],
                        "satirlar": satirlar})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("sozluk_baz", e, "Baz sözlük okunamadı."))


@app.route("/geleneksel_sohbet", methods=["POST"])
def geleneksel_sohbet_endpoint():
    """02.2 Geleneksel Degisken Uretimi sohbeti: kullanici plani tartisir;
    dil modeli cevap ve (onaylanmak uzere) degisiklik onerileri verir.
    Govde: {oturum_id, mesaj, karar (karttaki guncel kararlar)}. Konusma
    durumda saklanir; plan burada degismez (degisikligi kart uygular)."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        g = durum.get("geleneksel") or {}
        birimler = g.get("birimler") or []
        if not birimler:
            return jsonify({"tamam": False, "hata": "02.2 planı henüz hazırlanmadı."})
        mesaj = str(istek.get("mesaj") or "").strip()[:2000]
        if not mesaj:
            return jsonify({"tamam": False, "hata": "Mesaj boş."})
        from fe_agent import geleneksel as G
        from fe_agent import llm as llm_mod
        karar = istek.get("karar") if isinstance(istek.get("karar"), dict) else (g.get("karar") or {})
        # Kullanici onay yazdi ve kart bekleyen onerileri uyguladi: dil modeli
        # cagrilmaz, durum kodla yazilir ve kaydedilir.
        try:
            uygulanan = int(istek.get("uygulanan") or 0)
        except (TypeError, ValueError):
            uygulanan = 0
        if uygulanan > 0:
            from fe_agent import akis_faz03 as _f3o
            _f3o.geleneksel_karar_kaydet(durum, karar)
            g = durum.get("geleneksel") or {}
            cevap = ("Önceki mesajdaki %s öneri kararlara aktarıldı; kararlar güncellendi. Üretim için "
                     "\"Kararları Onayla ve Üret\" düğmesine basın." % uygulanan)
            sohbet = list(g.get("sohbet") or []) + [{"rol": "kullanici", "metin": mesaj},
                                                     {"rol": "model", "metin": cevap, "degisiklikler": []}]
            g["sohbet"] = sohbet[-60:]
            durum["geleneksel"] = g
            _kaydet(anahtar, durum)
            _f3o.sohbet_hafiza_ekle(anahtar, mesaj, cevap, [], uygulanan)
            return jsonify({"tamam": True, "cevap": cevap, "degisiklikler": []})
        model_turu = "hepsi"           # model turu ayrimi yok
        # Ekrandaki secimler sunucuya (yeniden cizimde kaybolmasin).
        from fe_agent import akis_faz03 as _f3
        _f3.geleneksel_karar_kaydet(durum, karar)
        g = durum.get("geleneksel") or {}
        plan, ayrinti = G.plan_satirlari(birimler, karar, model_turu, mesaj, katki=g.get("katki"))
        sonuc, hata = llm_mod.geleneksel_sohbet(
            mesaj, g.get("sohbet") or [], plan, G.katalog_metni(uzun=True),
            g.get("segmentler") or [], {b["id"]: set(G.model_mumkun(b, model_turu)) for b in birimler},
            ayrinti=ayrinti, model_turu=model_turu, hafiza=_f3.sohbet_hafiza_metni(anahtar, g))
        # Toplu degisiklikler (kapsamla) birimlere genisler; dil modeli hicbir
        # degisiklik uretmediyse kod mesajdan niyeti okur.
        katki = g.get("katki") or {}
        segler = g.get("segmentler") or []
        # Olcume dayali tarama (deger katanlari ekle / katmayanlari cikar):
        # birimleri dil modeli degil kod secer; cevap da olcumden kurulur.
        tara = {"katki_tara": "ekle", "katki_ele": "cikar"}.get(sonuc.get("arac")) or \
            (G.analiz_niyeti(mesaj) if not G.niyet_bul(mesaj) else None)
        if tara:
            oner = G.katki_tara(birimler, karar, katki, model_turu, segler, tara, g.get("sapma"))
            sonuc["degisiklikler"] = oner
            sonuc["cevap"] = (G.toplu_cevap(oner, katki) if oner else
                              ("Ölçüme göre eklenince yeni bilgi getirecek, seçili olmayan dönüşüm yok." if tara == "ekle"
                               else "Ölçüme göre seçili olup yeni bilgi taşımayan dönüşüm yok.")
                              if katki else "Bu çalışmada ölçüm yok; planı yeniden açınca ölçülür.")
            toplu = []
        else:
            toplu = sonuc.get("toplu") or []
            if not toplu and not sonuc.get("degisiklikler") and not sonuc.get("yeni"):
                toplu = G.niyet_bul(mesaj)
                # Onay mesaji ("ekle bence de") ve onceki cevap metinde bir
                # oneri yapmissa: o metindeki donusumler oneriye cevrilir.
                if not toplu and G.onay_mi(mesaj):
                    onceki = [m_ for m_ in (g.get("sohbet") or []) if m_.get("rol") == "model"]
                    if onceki:
                        toplu = G.niyet_bul(onceki[-1].get("metin") or "", coklu=True)
                # Dil modeli metinde onerip listeye yazmadiysa metinden.
                # (yalniz kullanici bir eylem istediyse; aciklama sorusunda degil)
                if not toplu and G.eylem_mi(mesaj):
                    toplu = G.niyet_bul(sonuc.get("cevap") or "", coklu=True)
        genis = G.toplu_genislet(birimler, karar, toplu, model_turu, segler)
        if genis:
            # Toplu degisiklikte cevabi kod kurar (ne kadar birim, olcume gore
            # etkisi); dil modelinin metni yalniz sayiya dayaniyor ve "yapildi"
            # demiyorsa eklenir.
            dm = str(sonuc.get("cevap") or "")
            ek = dm if (re.search(r"\d", dm) and not G.yapildi_der(dm)) else ""
            sonuc["cevap"] = G.toplu_cevap(genis, katki) + (("\n" + ek) if ek else "")
        elif toplu or (not sonuc.get("degisiklikler") and not sonuc.get("yeni") and G.yapildi_der(sonuc.get("cevap"))):
            # Istenen donusum hicbir birimde degismiyor ya da dil modeli
            # degisiklik vermeden "ekledim / kaldirdim" diyor: durumu kod yazar.
            if not toplu:
                sonuc["cevap"] = ("Bu mesajla planda hiçbir değişiklik yapılmadı. Değişiklik ancak bir öneri "
                                  "çıkınca ve Uygula'ya basınca olur; ne eklemek ya da çıkarmak istediğinizi "
                                  "dönüşüm adıyla yazın (örneğin \"bütün ailelere eğim ekle\").")
            else:
                sonuc["cevap"] = ("İstenen dönüşüm şu anki kararlarda hiçbir birimde %s; değişecek bir şey yok."
                                  % ("seçili değil" if toplu[0]["islem"] == "cikar" else "eklenebilir değil"))
        sonuc["degisiklikler"] = genis + list(sonuc.get("degisiklikler") or [])
        if hata and not sonuc.get("cevap"):
            return jsonify({"tamam": False, "hata": "Dil modeli cevap vermedi (%s)." % model_adi_gizle(hata)})
        # Sohbette onerilen yeni aileler arasi iliskiler: kod dogrular ve
        # birimi kurar; karttaki guncel kararlar korunur, kart yenilenir.
        kart = None
        if sonuc.get("yeni"):
            from fe_agent import akis_faz03
            g["karar"] = G.karar_dogrula(birimler, karar, g.get("segmentler") or [], model_turu)
            durum["geleneksel"] = g
            eklenen = akis_faz03.geleneksel_sohbet_birimleri(durum, sonuc["yeni"])
            g = durum.get("geleneksel") or {}
            for bid, islem, neden in eklenen:
                if islem:
                    sonuc.setdefault("degisiklikler", []).append(
                        {"id": bid, "ekle": islem, "cikar": [], "param": {},
                         "neden": neden or "Sohbette önerilen yeni aileler arası ilişki."})
            if eklenen:
                kart = akis_faz03.geleneksel_karti(durum)
                if (durum.get("_secim_alani") or {}).get("tip") == "geleneksel":
                    durum["_secim_alani"] = kart
        sohbet = list(g.get("sohbet") or [])
        sohbet.append({"rol": "kullanici", "metin": mesaj})
        if not sonuc.get("cevap"):
            sonuc["cevap"] = ("Değişiklik önerisi aşağıda." if sonuc.get("degisiklikler")
                              else "Dil modeli bu mesaja cevap üretmedi; soruyu biraz daha açık yazar mısınız?")
        sohbet.append({"rol": "model", "metin": sonuc.get("cevap") or "",
                       "degisiklikler": sonuc.get("degisiklikler") or []})
        g["sohbet"] = sohbet[-60:]
        durum["geleneksel"] = g
        _kaydet(anahtar, durum)
        _f3.sohbet_hafiza_ekle(anahtar, mesaj, sonuc.get("cevap") or "", sonuc.get("degisiklikler") or [])
        if kart is not None:
            kart["sohbet"] = (g.get("sohbet") or [])[-40:]
        return jsonify({"tamam": True, "cevap": sonuc.get("cevap") or "",
                        "degisiklikler": sonuc.get("degisiklikler") or [], "kart": kart})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("geleneksel_sohbet", e, "Sohbet yanıtı alınamadı."))


@app.route("/geleneksel_karar_kaydet", methods=["POST"])
def geleneksel_karar_kaydet_endpoint():
    """02.2 kartindaki guncel kararlar (her degisiklikte). Govde: {oturum_id,
    karar}."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        from fe_agent import akis_faz03
        akis_faz03.geleneksel_karar_kaydet(durum, istek.get("karar"))
        _kaydet(anahtar, durum)
        return jsonify({"tamam": True})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("geleneksel_karar_kaydet", e, "Kararlar kaydedilemedi."))


@app.route("/geleneksel_kolonlar", methods=["POST"])
def geleneksel_kolonlar_endpoint():
    """02.2 kolon bazinda olcum (calismanin klasorundeki ayri dosyadan).
    Govde: {oturum_id, istek: {birim id: [kod, ...]}}; istek bos ise onerilen
    ve secili butun (birim, donusum) ciftleri. Yalniz okur."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        from fe_agent import akis_faz03
        return jsonify({"tamam": True, "kolonlar": akis_faz03.geleneksel_kolonlar(durum, istek.get("istek"))})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("geleneksel_kolonlar", e, "Kolon ölçümleri okunamadı."))


@app.route("/kaynak_islem", methods=["POST"])
def kaynak_islem_endpoint():
    """01.1 «Kaynak Tablolar» sayfasi (fe_agent/kaynak_sayfa.py): sayfanin verisi ve sayfadan gelen
    islemler. Govde: {oturum_id, islem, tablo, ...}; islem: durum / tablo_ekle / tablo_cikar /
    onizleme / sozluk_sec / aciklama_yaz / oneri / kolonlar / sunucu_ara. "kolonlar_tablo" verilirse o tablonun
    kolon listesi de doner. Taslak calismanin klasorundedir; oturum dosyasi yazilmaz.
    Kullaniciya soylenecek hata (erisilemeyen tablo gibi) {"tamam": False, "hata"} olarak doner."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        durum.setdefault("_oturum_id", anahtar)
        from fe_agent import kaynak_sayfa
        try:
            return jsonify(dict(kaynak_sayfa.islem(durum, str(istek.get("islem") or "durum"), istek), tamam=True))
        except AdimHatasi as e:
            return jsonify({"tamam": False, "hata": str(e), "alan": kaynak_sayfa.alan(durum)})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("kaynak_islem", e, "Kaynak tablolar sayfası işlemi tamamlanamadı."))


@app.route("/yorum_excel", methods=["POST"])
def yorum_excel_endpoint():
    """«Dil Modelinin Yorumu» blogunu .xlsx olarak indirir (fe_agent/tablo_yorum.excel). Govde: {oturum_id, tablo}. Hicbir kayit
    degismez. Hata halinde duz metin doner (bkz. /degisken_excel)."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        durum.setdefault("_oturum_id", anahtar)
        from fe_agent import tablo_yorum
        veri = tablo_yorum.excel(durum, str(istek.get("tablo") or ""))
    except CalismaErisimYok as e:
        return Response(str(e), status=403, mimetype="text/plain; charset=utf-8")
    except AdimHatasi as e:
        return Response(str(e), status=409, mimetype="text/plain; charset=utf-8")
    except Exception as e:
        kod = _hata_kaydet("yorum_excel", e)
        return Response("Yorum Excel olarak oluşturulamadı (hata kodu: %s)." % kod, status=500, mimetype="text/plain; charset=utf-8")
    return Response(veri, mimetype=XLSX_MIME, headers={
        "Content-Disposition": 'attachment; filename="tablo_yorumu.xlsx"', "Cache-Control": "no-store"})


@app.route("/gosterge_islem", methods=["POST"])
def gosterge_islem_endpoint():
    """GOSTERGE PANELI (fe_agent/gosterge.py): panolarin listesi, acilmasi, olusturulmasi, kaydi (kartlarin sirasi ve
    boyutlari) ve silinmesi. Govde: {oturum_id, islem, id, ad, tablo, kartlar, otomatik}. Panolar calismadan bagimsiz
    saklanir; acik bir calisma varsa onun tablolari veri kaynagi secenegi olarak doner (yoksa liste bos)."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        istek = request.get_json(force=True) or {}
        durum = None
        try:
            anahtar = _oturum_anahtari(_calisma_id(istek))
            durum = _durum_al(anahtar)
            durum.setdefault("_oturum_id", anahtar)
        except Exception:       # pylint: disable=broad-except
            durum = None        # acik calisma yok / erisilemiyor: panolar yine listelenir
        from fe_agent import gosterge
        try:
            return jsonify(dict(gosterge.islem(durum, str(istek.get("islem") or "liste"), istek), tamam=True))
        except AdimHatasi as e:
            return jsonify({"tamam": False, "hata": str(e), "panolar": gosterge.liste()})
    except Exception as e:
        return jsonify(_hata_govdesi("gosterge_islem", e, "Gösterge paneli işlemi tamamlanamadı."))


def _ortak_alana_tanit(kullanici):
    """Kullaniciyi ortak alanin kullanici listesine yazar (surec basina bir kez): baskalari kayitlarinin sahibini adiyla
    gorur. Hata verirse sayfa yine calisir."""
    try:
        from fe_agent import kisisel_kayit
        kisisel_kayit.kullanici_tani(kullanici, (_kullanici_adi()[0] or "").split("@")[0])
    except Exception as e:                              # pylint: disable=broad-except
        _hata_kaydet("ortak_alan_tanit", e)


@app.route("/not_islem", methods=["POST"])
def not_islem_endpoint():
    """NOTLAR sayfasi (fe_agent/notlar.py): notlarin listesi, acilmasi, olusturulmasi, kaydi, silinmesi (silinenler,
    surumler), gorsel eklenmesi ve dil modeli yardimi (oneri olarak doner; kayda yazilmaz).
    Govde: {islem, id, ad, icerik, metin, istek, talimat, kaynak, no, veri, sablon, etiketler, sabit, sorgu, bag, calisma}.
    «calisma_ozeti»: acik calismanin adim adim ozeti (kayittan; nota YAZILMAZ, sayfa imlecin oldugu yere koyar).
    Not bir calismanin bir adimina baglanabilir (bag; «bagli»: calismanin bagli notlari). Notlar
    calismadan BAGIMSIZDIR. Notu yalniz SAHIBI degistirir: klasor, istegi yapan kullanicinin adindan turetilir
    (_kullanici_on_eki); istemciden kullanici bilgisi ALINMAZ. ORTAK ALAN: baskalarinin «Yalnız Ben» yapilmamis notlari
    salt okunur gorulur («ortak», «ortak_ac»; kopyasi «olustur» + kopya ile alinir); istemcinin gonderdigi "sahip"
    yalniz OKUNACAK ortak kaydi gosterir, yazma yetkisi vermez. TEK ISTISNA YORUMLARDIR («yorumlar», «yorum_ekle»,
    «yorum_sil»): ortak kayda herkes yorum yazabilir; yorumlar kaydin sahibinin klasorunde AYRI dosyada durur, kaydin
    icerigi degismez (yetki denetimi: kisisel_kayit.Defter._yorum_sahibi). Tasarim tahtalarinda da aynidir."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        istek = request.get_json(force=True) or {}
        from fe_agent import notlar
        kullanici = _kullanici_on_eki()
        _ortak_alana_tanit(kullanici)
        # ADIMA BAGLI NOT: calismayi SUNUCU dogrular (kullanicinin kendi calismasi mi) ve olusturma anini ekler;
        # istemciden gelen "_calisma" alani kullanilmaz.
        istek.pop("_calisma", None)
        istek.pop("_durum", None)
        bag = istek.get("bag") if isinstance(istek.get("bag"), dict) else {}
        cid = _temiz(istek.get("calisma") or bag.get("calisma"))
        if cid and _v_mi(cid):
            try:
                anahtar = _oturum_anahtari(cid)
                istek["_calisma"] = {"id": cid, "olusturma": str((_calisma_kaydi_oku().get(cid) or {}).get("olusturma") or "")}
                if str(istek.get("islem") or "") == "calisma_ozeti":    # («Çalışma Özeti Ekle»: calismanin durumu SUNUCUDAN)
                    istek["_durum"] = _durum_al(anahtar)
            except Exception:                           # pylint: disable=broad-except
                pass                                    # (baskasinin / silinmis calisma: bag kurulmaz, bagli liste bos doner)
        try:
            return jsonify(dict(notlar.islem(kullanici, str(istek.get("islem") or "liste"), istek), tamam=True))
        except AdimHatasi as e:
            try:
                liste = notlar.liste(kullanici)
            except AdimHatasi:
                liste = []
            return jsonify({"tamam": False, "hata": str(e), "notlar": liste})
    except Exception as e:
        return jsonify(_hata_govdesi("not_islem", e, "Notlar işlemi tamamlanamadı."))


@app.route("/kolon_listesi_oku", methods=["POST"])
def kolon_listesi_oku_endpoint():
    """«Çalışılacak Kolonlar»da kullanicinin verdigi dosyadaki KOLON ADLARI (fe_agent/kolon_listesi.py). Govde:
    {ad: dosya adi, veri: base64}. Excel (.xlsx), CSV ya da metin dosyasi okunur; dosya SAKLANMAZ, hicbir sey
    degismez. Doner: {tamam, dosya, adlar, hucre, kesildi}. Adlari tablonun kolonlariyla ekran esler."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        istek = request.get_json(force=True) or {}
        from fe_agent import kolon_listesi
        try:
            return jsonify(dict(kolon_listesi.veriden_oku(str(istek.get("ad") or ""), istek.get("veri")), tamam=True))
        except AdimHatasi as e:
            return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("kolon_listesi_oku", e, "Dosya okunamadı."))


@app.route("/not_gorsel")
def not_gorsel_endpoint():
    """Notun bir gorseli (fe_agent/notlar.py gorsel_oku). Sorgu: not=<not kimligi>&g=<gorsel kimligi>. Gorseli yalniz
    notun SAHIBI okur: klasor istegi yapan kullanicidan turetilir (_kullanici_on_eki); istemciden kullanici ALINMAZ."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        from fe_agent import notlar
        try:
            sahip = _temiz(request.args.get("sahip"))    # (baskasinin ORTAK notu: «Yalnız Ben» yapilmissa bulunamaz)
            if sahip and sahip != _kullanici_on_eki():
                veri, mime = notlar.ortak_gorsel_oku(sahip, _temiz(request.args.get("not")), _temiz(request.args.get("g")))
            else:
                veri, mime = notlar.gorsel_oku(_kullanici_on_eki(), _temiz(request.args.get("not")), _temiz(request.args.get("g")))
        except AdimHatasi:
            return Response("gorsel bulunamadi", status=404)
        return Response(veri, mimetype=mime, headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})
    except Exception as e:
        kod = _hata_kaydet("not_gorsel", e)
        return Response("okuma hatasi (%s)" % kod, status=500)


@app.route("/tasarim_gorsel")
def tasarim_gorsel_endpoint():
    """Tahtanin bir resmi (fe_agent/tasarim.py gorsel_oku). Sorgu: tahta=<tahta kimligi>&g=<gorsel kimligi>. Resmi
    yalniz tahtanin SAHIBI okur: klasor istegi yapan kullanicidan turetilir (_kullanici_on_eki); istemciden ALINMAZ."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        from fe_agent import tasarim
        try:
            sahip = _temiz(request.args.get("sahip"))    # (baskasinin ORTAK tahtasi)
            if sahip and sahip != _kullanici_on_eki():
                veri, mime = tasarim.ortak_gorsel_oku(sahip, _temiz(request.args.get("tahta")), _temiz(request.args.get("g")))
            else:
                veri, mime = tasarim.gorsel_oku(_kullanici_on_eki(), _temiz(request.args.get("tahta")), _temiz(request.args.get("g")))
        except AdimHatasi:
            return Response("gorsel bulunamadi", status=404)
        return Response(veri, mimetype=mime, headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})
    except Exception as e:
        kod = _hata_kaydet("tasarim_gorsel", e)
        return Response("okuma hatasi (%s)" % kod, status=500)


def _asistan_yoneticisi():
    """Istegi yapan kisi GORSEL AYARINI degistirebilir mi (yonetici mi)? Sunucu belirler; istemciden alinmaz.
    Yonetici: (1) WEBAPP_YONETICILER ortam degiskeninde (virgulle ayrilmis kullanici adlari) adi gecen kisi,
    (2) webapp'in sahibi (backend'in kendi kimligi), (3) Dataiku yoneticisi. Kullanici kimligi TARAYICI basliklarindan
    cozulemediyse (herkes backend kimligiyle gorunur) kimse yonetici sayilmaz."""
    try:
        login, kaynak = _kullanici_adi()
        if not login or kaynak != "tarayici":
            return False
        adlar = set(x.strip().lower() for x in (os.environ.get(YONETICI_DEGISKENI) or "").split(",") if x.strip())
        if str(login).lower() in adlar or str(login).split("@")[0].lower() in adlar:
            return True
        istemci = dataiku.api_client()
        if _backend_kullanici_mi(istemci, login):
            return True
        return bool(_kullanici_gruplari(istemci, login)[1])
    except Exception as e:
        _hata_kaydet("asistan_yoneticisi", e)
        return False


@app.route("/asistan_gorsel", methods=["POST"])
def asistan_gorsel_endpoint():
    """ASISTAN SOHBETINDEKI YUVARLAK GORSELLER (fe_agent/asistan_gorsel.py). Govde: {islem, no, kesim}.
    oku: kullanicinin sectigi yuz, gorsel ayari, yonetici mi. yuz_sec: kullanici kendi yuzunu secer (no; None: rastgele).
    kesim_kaydet / kesim_sil: gorsel ayari; YALNIZ YONETICI (bkz. _asistan_yoneticisi). Kullanici ve yetki sunucuda
    belirlenir; istemciden ALINMAZ."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        istek = request.get_json(force=True) or {}
        from fe_agent import asistan_gorsel
        yonetici = _asistan_yoneticisi()
        try:
            return jsonify(dict(asistan_gorsel.islem(_kullanici_on_eki(), yonetici, str(istek.get("islem") or "oku"), istek), tamam=True))
        except AdimHatasi as e:
            return jsonify({"tamam": False, "hata": str(e), "yonetici": yonetici})
    except Exception as e:
        return jsonify(_hata_govdesi("asistan_gorsel", e, "Görsel işlemi tamamlanamadı."))


@app.route("/tasarim_islem", methods=["POST"])
def tasarim_islem_endpoint():
    """TASARIM TAHTASI sayfasi (fe_agent/tasarim.py): tahtalarin listesi, acilmasi, olusturulmasi, kaydi (ogeler ve
    gorunum), silinmesi, resim yuklenmesi (gorsel_ekle) ve dil modelinin sema onerisi (oneri olarak doner; tahtaya
    yazilmaz). Govde: {islem, id, ad, ogeler, gorunum, talimat, veri}. Tahtalar calismadan bagimsiz ve KULLANICIYA OZELDIR (bkz. not_islem)."""
    from fe_agent.akis_durum import AdimHatasi
    try:
        istek = request.get_json(force=True) or {}
        from fe_agent import tasarim
        kullanici = _kullanici_on_eki()
        _ortak_alana_tanit(kullanici)
        # «Çalışmadan Çiz»: calismayi SUNUCU dogrular (kullanicinin kendi calismasi mi) ve durumunu ekler; istemciden
        # gelen "_durum" / "_calisma" alanlari kullanilmaz.
        istek.pop("_durum", None)
        istek.pop("_calisma", None)
        if str(istek.get("islem") or "") in ("calisma_sema", "tablo_akisi"):
            try:
                cid = _temiz(istek.get("calisma"))
                istek["_durum"] = _durum_al(_oturum_anahtari(cid))
                istek["_calisma"] = cid
            except Exception:                           # pylint: disable=broad-except
                pass                                    # (baskasinin / silinmis calisma: islem «okunamadi» der)
        try:
            return jsonify(dict(tasarim.islem(kullanici, str(istek.get("islem") or "liste"), istek), tamam=True))
        except AdimHatasi as e:
            try:
                liste = tasarim.liste(kullanici)
            except AdimHatasi:
                liste = []
            return jsonify({"tamam": False, "hata": str(e), "tahtalar": liste})
    except Exception as e:
        return jsonify(_hata_govdesi("tasarim_islem", e, "Tasarım tahtası işlemi tamamlanamadı."))


@app.route("/geleneksel_dilim_kolonlari", methods=["POST"])
def geleneksel_dilim_kolonlari_endpoint():
    """02.2 ozet grafiklerinde bir dilime basilinca o dilimdeki uretilmis kolonlar.
    Govde: {oturum_id, grafik ("agac" / "dogrusal" / "saglamlik"), dilim, ara}. Yalniz okur."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        from fe_agent import akis_faz03
        return jsonify(dict(akis_faz03.geleneksel_dilim_kolonlari(
            durum, _temiz(istek.get("grafik")), _temiz(istek.get("dilim")), str(istek.get("ara") or "")[:120]), tamam=True))
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("geleneksel_dilim_kolonlari", e, "Dilimdeki kolonlar okunamadı."))


@app.route("/geleneksel_ornek", methods=["POST"])
def geleneksel_ornek_endpoint():
    """02.2 «Örnek Satırlar»: bir birimde bir donusumun kodun urettigi
    degerleri, kaynak kolonlarla yan yana, Train'den birkac satirda.
    Govde: {oturum_id, id (birim), kod, param?}. Yalniz hesaplar; hicbir
    sey kaydetmez."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        from fe_agent import akis_faz03
        ornek = akis_faz03.geleneksel_ornek(durum, str(istek.get("id") or ""), str(istek.get("kod") or ""),
                                            istek.get("param"))
        if ornek.get("hata"):
            return jsonify({"tamam": False, "hata": ornek["hata"]})
        return jsonify({"tamam": True, "ornek": ornek})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("geleneksel_ornek", e, "Örnek satırlar hesaplanamadı."))


@app.route("/kesif_ornek", methods=["POST"])
def kesif_ornek_endpoint():
    """02.3 «Örnek Satırlar»: onerilen degiskenin kaynak kolonlari ve kodun
    urettigi deger, Train'den birkac satirda. Govde: {oturum_id, ad}."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        from fe_agent import akis_faz03
        ornek = akis_faz03.kesif_ornek(durum, str(istek.get("ad") or ""))
        if ornek.get("hata"):
            return jsonify({"tamam": False, "hata": ornek["hata"]})
        return jsonify({"tamam": True, "ornek": ornek})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("kesif_ornek", e, "Örnek satırlar hesaplanamadı."))


@app.route("/rehber_sohbet", methods=["POST"])
def rehber_sohbet_endpoint():
    """ASISTAN (her sayfadaki suruklenebilir yuvarlak sohbet dugmesi; fe_agent/rehber.py): platformu ve o an acik
    ekrani anlatir, genel sorulari cevaplar; hicbir sey kaydetmez, adim ilerletmez, karar degistirmez.
    Govde: {oturum_id, mesaj, gecmis: [{rol: "kullanici" | "rehber", metin}], ozet, ekran: {sayfa, analiz, basliklar,
    kaynak_tablo, pano}}. ekran on yuzun gonderdigi «hangi sayfa / tablo / pano acik» bilgisidir; tablonun ve panonun
    icerigini sunucu kendi kaydindan okur. Doner: {tamam, cevap, konu_disi, genel, yeni_sayilar}."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        durum.setdefault("_oturum_id", anahtar)
        from fe_agent import rehber
        gecmis = istek.get("gecmis") if isinstance(istek.get("gecmis"), list) else []
        sonuc = rehber.cevapla(durum, str(istek.get("mesaj") or ""), gecmis[-rehber.GECMIS_EN_COK:],
                               str(istek.get("ozet") or ""), istek.get("ekran") if isinstance(istek.get("ekran"), dict) else None,
                               kullanici=_kullanici_on_eki())
        return jsonify({"tamam": True, "cevap": sonuc["cevap"], "konu_disi": bool(sonuc.get("konu_disi")),
                        "genel": bool(sonuc.get("genel")), "yeni_sayilar": list(sonuc.get("yeni_sayilar") or [])})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        _hata_kaydet("rehber_sohbet", e)
        return jsonify({"tamam": False, "hata": "Asistan şu an cevap veremiyor; biraz sonra yeniden deneyin."})


@app.route("/rehber_ozet", methods=["POST"])
def rehber_ozet_endpoint():
    """ASISTANIN hafif bellegi: onceki ozet ile onu izleyen
    mesajlari tek ozette birlestirir. Sunucuda hicbir sey kaydedilmez; ozet
    tarayicida saklanir ve her soruda geri gonderilir. Govde: {oturum_id,
    ozet, mesajlar: [{rol, metin}]}. Doner: {tamam, ozet}."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        _durum_al(anahtar)                                  # erisim denetimi (calisma kullanicinin mi)
        from fe_agent import rehber
        mesajlar = istek.get("mesajlar") if isinstance(istek.get("mesajlar"), list) else []
        return jsonify({"tamam": True, "ozet": rehber.ozetle(str(istek.get("ozet") or ""), mesajlar)})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        _hata_kaydet("rehber_ozet", e)
        return jsonify({"tamam": False, "hata": "Özet alınamadı."})


@app.route("/geleneksel_sohbet_temizle", methods=["POST"])
def geleneksel_sohbet_temizle_endpoint():
    """02.2 sohbetini temizler (gecmis mesajlar silinir; plan ve kararlar
    degismez). Govde: {oturum_id}."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        g = durum.get("geleneksel") or {}
        g["sohbet"] = []
        durum["geleneksel"] = g
        if (durum.get("_secim_alani") or {}).get("tip") == "geleneksel":
            durum["_secim_alani"]["sohbet"] = []
        _kaydet(anahtar, durum)
        if istek.get("hafiza"):
            # Hafizayi da sil: klasordeki konusma ozeti dosyasi silinir.
            from fe_agent import akis_faz03
            akis_faz03.sohbet_hafiza_sil(anahtar)
        return jsonify({"tamam": True})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("geleneksel_sohbet_temizle", e, "Sohbet temizlenemedi."))


@app.route("/geleneksel_oneri_durum", methods=["POST"])
def geleneksel_oneri_durum_endpoint():
    """02.2 dil modeli isinin ilerlemesi. Is bitince sonuclar durumda
    birlesir ve kart doner. Govde: {oturum_id}."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        from fe_agent import akis_faz03
        # Kart acikken (model turu degisimi) ekrandaki secimler once yazilir.
        if isinstance(istek.get("karar"), dict) and (durum.get("geleneksel") or {}).get("oneri_is"):
            akis_faz03.geleneksel_karar_kaydet(durum, istek["karar"])
            _kaydet(anahtar, durum)
        bitti, degisti = akis_faz03.geleneksel_is_durumu(durum)
        if degisti:
            _kaydet(anahtar, durum)
        kart = akis_faz03.geleneksel_karti(durum)
        return jsonify({"tamam": True, "bitti": bitti, "bekliyor": kart.get("bekliyor"),
                        "kart": kart if bitti else None})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("geleneksel_oneri_durum", e, "Dil modeli işinin durumu okunamadı."))


@app.route("/geleneksel_model", methods=["POST"])
def geleneksel_model_endpoint():
    """02.2 model turu (agac / dogrusal) degisti: oneriler yeniden alinir,
    yeni kart doner. Govde: {oturum_id, model_turu}."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_temiz(istek.get("oturum_id")))
        durum = _durum_al(anahtar)
        from fe_agent import akis_faz03
        kart = akis_faz03.geleneksel_model_degistir(
            durum, str(istek.get("model_turu") or ""),
            istek.get("karar") if isinstance(istek.get("karar"), dict) else None)
        _kaydet(anahtar, durum)
        return jsonify({"tamam": True, "kart": kart})
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("geleneksel_model", e, "Model türü değiştirilemedi."))


@app.route("/veri_sozluk_esleme")
def veri_sozluk_esleme_endpoint():
    """Veri ve Sözlük karşılaştırması (bkz. akis_panel.veri_sozluk_eslesmesi):
    veride olup sözlükte olmayan, sözlükte olup veride olmayan adlar."""
    try:
        anahtar = _oturum_anahtari(_temiz(request.args.get("oturum_id")))
        durum = _durum_al(anahtar)
        if not durum.get("veri_seti"):
            return jsonify({"tamam": True, "bos": True,
                            "not": "Veri seti seçildikten sonra dolar."})
        from fe_agent import akis_panel
        kaynak = "baz" if request.args.get("kaynak") == "baz" else "updt"
        sonuc = akis_panel.veri_sozluk_eslesmesi(durum, kaynak)
        sonuc["tamam"] = "hata" not in sonuc
        return jsonify(sonuc)
    except CalismaErisimYok as e:
        return jsonify({"tamam": False, "hata": str(e)})
    except Exception as e:
        return jsonify(_hata_govdesi("veri_sozluk_esleme", e, "Karşılaştırma yapılamadı."))


@app.route("/veri_onizleme_excel", methods=["POST"])
def veri_onizleme_excel_endpoint():
    """Veri Onizleme'yi .xlsx olarak indirir: "Tümü" sayfasi ekrandaki
    butun onizleme satirlari ve kolonlari, "Filtrelenmiş" sayfasi arama,
    tip, donem suzgeci ve siralamadan sonra ekranda gorunen hali (ayni
    kolon ve satir sirasi). Hata hâlinde duz metin doner (bkz.
    /degisken_excel)."""
    from fe_agent import xlsx_yaz
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        kaynak = "baz" if istek.get("kaynak") == "baz" else "updt"
        with _ONIZLEME_KILIT:
            sonuc = _ONIZLEME_ONBELLEK.get((anahtar, kaynak))
        if not sonuc or sonuc.get("imza") != istek.get("imza"):
            durum = _durum_al(anahtar)
            sonuc = _onizleme_hesapla(durum, kaynak)
            with _ONIZLEME_KILIT:
                _ONIZLEME_ONBELLEK[(anahtar, kaynak)] = sonuc
            if sonuc.get("imza") != istek.get("imza"):
                return Response(
                    "Veri önizlemesi ekranda gördüğünüzden farklı (veri "
                    "değişmiş). Sayfayı yenileyip yeniden indirin.",
                    status=409, mimetype="text/plain; charset=utf-8")
        kolonlar, excel = sonuc["kolonlar"], sonuc["excel"]
        yer = {k: i for i, k in enumerate(kolonlar)}
        sk = [yer[k] for k in (istek.get("kolonlar") or []) if k in yer]
        ss = [int(i) for i in (istek.get("satirlar") or [])
              if isinstance(i, int) and 0 <= i < len(excel)]
        veri = xlsx_yaz.sayfalar_xlsx([
            ("Tümü", kolonlar, excel),
            ("Filtrelenmiş", [kolonlar[i] for i in sk],
             [[excel[r][i] for i in sk] for r in ss]),
        ])
    except CalismaErisimYok as e:
        return Response(str(e), status=403, mimetype="text/plain; charset=utf-8")
    except Exception as e:
        kod = _hata_kaydet("veri_onizleme_excel", e)
        return Response(
            "Veri önizlemesi Excel olarak oluşturulamadı (hata kodu: %s)." % kod,
            status=500, mimetype="text/plain; charset=utf-8")
    return Response(veri, mimetype=XLSX_MIME, headers={
        "Content-Disposition": 'attachment; filename="veri_onizleme.xlsx"',
        "Cache-Control": "no-store"})


@app.route("/calismalar")
def calismalar_endpoint():
    """Çalışmalarım listesi. Hicbir calismayi DEGISTIRMEZ; secilen
    calisma istemci tarafinda /karsilama?oturum_id=<sira> ile acilir."""
    try:
        akis_durum._folder()    # kayit klasoru hazir mi (ilk kullanimda eski klasordeki kayitlar aktarilir)
    except Exception as e:      # klasor yok / aktarim bitmedi: bos liste yerine NEDEN gosterilir
        return jsonify(_hata_govdesi("calismalar:klasor", e, str(e)[:600]))
    try:
        aktif = _temiz(request.args.get("oturum_id"))
        liste = _calismalar(aktif=aktif)
        try:
            gizli = _gizli_klasorler({c.get("calisma_id") for c in liste})
        except Exception as e:
            _hata_kaydet("calismalar:gizli", e)
            gizli = []
        return jsonify({"calismalar": liste, "gizli": gizli,
                        "aktif": aktif,
                        "klasor": getattr(akis, "HAFIZA_FOLDER", None)})
    except Exception as e:
        return jsonify(_hata_govdesi("calismalar", e,
                                     "Çalışma listesi okunamadı."))


# ===========================================================================
# BOLME AYARLARI
# ---------------------------------------------------------------------------
# NEDEN AYRI UC
#   Bolme bir sohbet adimi degil, HAZIRLIK sekmesindeki bir form.
#   /mesaj'dan gecirmek akis konumunu oynatir ve her kaydetmede butun
#   panelleri yeniden hesaplamayi gerektirirdi.
#
# NEDEN KILIT ONAYA BAGLI
#   Bolme uygulandiktan sonra SFA, baz, secim gibi adimlar o bolmenin
#   uzerinde calisti. Bolmeyi sessizce degistirmek o analizleri yanlis
#   yapmaz, GECERSIZ yapar; kullanici neyi gecersiz kildigini gormeden
#   onaylamamali. Bu yuzden kilitli formda "onay": true beklenir.
# ===========================================================================
@app.route("/bolme_kaydet", methods=["POST"])
def bolme_kaydet_endpoint():
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)

        form = akis.bolme_formu(durum)
        if form.get("kilitli") and not istek.get("onay"):
            return jsonify({"tamam": False,
                            "onay_gerekli": True,
                            "hata": form.get("kilit_nedeni")
                                    or "Bölme kilitli."})

        # "oneri": true -> formdan gelen degerler DEGIL, sistemin onerisi
        # kaydedilir ("Önerilen Ayarları Uygula" dugmesi). Oneri bir
        # metin degil uygulanabilir bir ayar kumesi; on yuzun onu
        # yeniden kurup gondermesi, iki tarafin ayri oneri hesaplamasi
        # demekti (bkz. akis_durum.bolme_onerisi).
        if istek.get("oneri"):
            sonuc = akis.bolme_oneriyi_uygula(durum)
        else:
            sonuc = akis.bolme_kaydet(durum, istek.get("bolme"))
        if not sonuc.get("tamam"):
            return jsonify({"tamam": False,
                            "hata": sonuc.get("hata")
                                    or "Bölme ayarları kaydedilemedi."})

        # Sohbetteki bolme karti ACIKSA yerinde tazeleniyor: ozet,
        # uyarilar ve kisitlar ayara bagli.
        mod = istek.get("mod")
        if mod in ("oneri", "ozel"):
            durum["_bolme_mod"] = mod
        kart = akis.bolme_kartini_tazele(durum)

        _kaydet(anahtar, durum)
        return jsonify({"tamam": True,
                        "bolme": sonuc.get("bolme") or {},
                        "ozet": sonuc.get("ozet") or "",
                        "uyarilar": list(sonuc.get("uyarilar") or []),
                        "secim_alani": kart,
                        "bolme_formu": akis.bolme_formu(durum)})
    except Exception as e:
        kod = _hata_kaydet("bolme_kaydet", e)
        return jsonify({"tamam": False,
                        "hata": "Bölme ayarları kaydedilemedi (%s)." % kod})


# ===========================================================================
# 02.1.2 DIL MODELI KARARLARININ TAMAMLANMASI
# ---------------------------------------------------------------------------
# Cok bulgulu tabloda (1.000'den fazla karar) dil modelinin butun kararlari
# profilin cikarildigi tek istege sigmaz (istek 5 dakikada kesilir). Kart
# karar alinamayan bulgu kaldikca bu ucu cagirir: her cagrida kalanlarin bir
# kismi sorulur (akis.profil_kararlari_tamamla, yaklasik 150 sn), profil
# yeniden HESAPLANMAZ, alinmis kararlar yeniden sorulmaz. Yanit tazelenmis
# karti tasir. Yalniz 02.1.2 karti karar beklerken calisir.
# ===========================================================================
@app.route("/profil_karar_devam", methods=["POST"])
def profil_karar_devam_endpoint():
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        acik = durum.get("_secim_alani")
        if not (isinstance(acik, dict) and acik.get("tip") == "profil"
                and acik.get("karar_bekliyor")):
            return jsonify({"tamam": False, "bitti": True,
                            "hata": "Veri profili kartı karar beklemiyor."})
        damga = durum.get("_son_islem")
        sayim = akis.profil_kararlari_tamamla(durum)
        if not sayim:
            return jsonify({"tamam": False, "bitti": True,
                            "hata": "Profil eski kuralla çıkarılmış; kararlar için "
                                    "profilin yeniden çıkarılması gerekir."})
        # KARARLAR ALINIRKEN CALISMA DEGISMIS OLABILIR (dakikalar surer):
        # kullanici bu sirada Geri Dön'e basmis ya da adimi onaylamis
        # olabilir. Eski durumu oldugu gibi yazmak o islemi geri alirdi.
        # Guncel durum yeniden okunur; degistiyse yalniz alinan kararlar ona
        # aktarilir (ayni profilse), kart da acik degilse hicbir sey yazilmaz.
        guncel = _durum_al(anahtar)
        if guncel.get("_son_islem") != damga:
            acik = guncel.get("_secim_alani")
            if not (isinstance(acik, dict) and acik.get("tip") == "profil"
                    and acik.get("karar_bekliyor")
                    and akis.profil_kararlarini_aktar(guncel, durum)):
                return jsonify({"tamam": False, "bitti": True,
                                "hata": "Çalışma bu sırada değişti; kararlar "
                                        "güncel profile yazılmadı."})
            durum = guncel
            sayim = dict((durum.get("profil") or {}).get("llm_gorus_sayim") or {},
                         yeni=sayim.get("yeni", 0))
        kart = akis.profil_karti(durum, karar=True)
        durum["_secim_alani"] = kart
        _kaydet(anahtar, durum)
        return jsonify({"tamam": True, "sayim": sayim, "secim_alani": kart})
    except Exception as e:
        kod = _hata_kaydet("profil_karar_devam", e)
        return jsonify({"tamam": False,
                        "hata": "Dil modeli kararları alınamadı (%s)." % kod})


# ===========================================================================
# 02.1.2 ASAMA GECISI
# ---------------------------------------------------------------------------
# Bulgular ve Kararlar bes asamadir (akis_faz02.PROFIL_ASAMALARI). Kart
# "Aşamayı Onayla ve Sonrakine Geç" ya da "Önceki Aşama" dediginde bu uc
# acik asamanin secimlerini kaydeder, hedef asamayi acar (o asamanin dil
# modeli kararlari alinir; kalanini kart /profil_karar_devam ile tamamlar)
# ve yeni asamanin kartini doner. Profil yeniden HESAPLANMAZ. Asama
# onaylandikca degisken defteri (JSON) de yazilir. Adim yalniz son asama
# "Kararları Onayla ve Devam Et" ile (/mesaj) tamamlanir.
# ===========================================================================
@app.route("/profil_asama", methods=["POST"])
def profil_asama_endpoint():
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        acik = durum.get("_secim_alani")
        if not (isinstance(acik, dict) and acik.get("tip") == "profil"
                and acik.get("karar_bekliyor")):
            return jsonify({"tamam": False,
                            "hata": "Veri profili kartı karar beklemiyor."})
        if not isinstance(istek.get("gecis"), dict):
            return jsonify({"tamam": False,
                            "hata": "Kontrol isteği anlaşılamadı; hiçbir şey değiştirilmedi."})
        gecis = istek["gecis"]
        damga = durum.get("_son_islem")
        kart, hata = akis.profil_asama_gecisi(durum, gecis)
        if hata or not kart:
            return jsonify({"tamam": False, "hata": hata or "Kontrol açılamadı."})
        # Eski karttan gelen istek: hicbir sey degismedi, guncel kart doner.
        # Uyari yalniz bu yanitta gider, kayitli karta yazilmaz.
        uyari = kart.pop("asama_uyari", None) if isinstance(kart, dict) else None
        if uyari:
            return jsonify({"tamam": True, "secim_alani": kart, "uyari": uyari})
        # SONRAKI ASAMA ACILIRKEN CALISMA DEGISMIS OLABILIR (dil modeli
        # kararlari bir dakikayi bulur): ayni dugmeye ikinci kez basilmis,
        # Geri Dön denmis ya da baska sekmede islem yapilmis olabilir. Eski
        # durumu yazmak o islemi geri alirdi; boyleyse hicbir sey yazilmaz.
        if _durum_al(anahtar).get("_son_islem") != damga:
            return jsonify({"tamam": False,
                            "hata": "Çalışma bu sırada başka bir işlemle değişti; kontrol "
                                    "geçişi kaydedilmedi. Düğmeye yeniden basın."})
        durum["_secim_alani"] = kart
        # Onaylananlar ve cikarilanlar deftere (dosya yazilamazsa asama yine acilir).
        try:
            from fe_agent import degisken_defteri as _defter
            _defter.guncelle(durum)
        except Exception as e_:
            _hata_kaydet("profil_asama_defter", e_)
        _kaydet(anahtar, durum)
        return jsonify({"tamam": True, "secim_alani": kart})
    except Exception as e:
        kod = _hata_kaydet("profil_asama", e)
        return jsonify({"tamam": False,
                        "hata": "Kontrol değiştirilemedi (%s)." % kod})


# ===========================================================================
# MODEL GELISTIRME DOKUMANI
# ---------------------------------------------------------------------------
# NEDEN AYRI UC, /karsilama VE /mesaj GOVDESINE EKLENMIYOR
#   Dokuman on bes bolum, tablolar ve her bolumun duz metin karsiligiyla
#   birlikte gelen BUYUK bir govdedir. Her sohbet turunde gondermek,
#   kullanici OZET sayfasini hic acmasa bile her yanitin uzerine onlarca
#   kilobayt bindirirdi. OZET sayfasi acildiginda bir kez istenir.
#
# NEDEN /dokuman_bolum DURUMU KAYDEDIYOR
#   Duzenleme durum dosyasinda yasar (durum["dokuman"]["duzenlemeler"]).
#   Yalnizca bellekte tutulup bir sonraki /mesaj turunu beklemek,
#   kullanicinin yazdigi metni sekme kapaninca yok ederdi.
# ===========================================================================
@app.route("/dokuman")
def dokuman_endpoint():
    """OZET sayfasinin cizdigi doküman gövdesi."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        # Eski bolum anahtarlarinin yeni bolumlere gocu OKURKEN yapilir.
        # Burada KAYDEDIYORUZ: goc kalici olmazsa her acilista yeniden
        # calisir ve dusen metin kutuge her seferinde yeniden yazilirdi.
        if akis.dokuman_goc_uygula(durum):
            _kaydet(anahtar, durum)
        return jsonify({"dokuman": akis.dokuman(durum)})
    except Exception as e:
        kod = _hata_kaydet("dokuman", e)
        return jsonify({"dokuman": None,
                        "hata": "Doküman hazırlanamadı (%s)." % kod,
                        "hata_kodu": kod})


@app.route("/dokuman_bolum", methods=["POST"])
def dokuman_bolum_endpoint():
    """Bir bölümün kullanıcı metnini kaydeder. Boş metin düzenlemeyi SİLER."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)

        sonuc = akis.dokuman_bolum_kaydet(durum, istek.get("anahtar"),
                                          istek.get("metin"))
        if not sonuc.get("tamam"):
            return jsonify({"tamam": False,
                            "hata": sonuc.get("hata")
                                    or "Bölüm kaydedilemedi."})
        _kaydet(anahtar, durum)
        return jsonify({"tamam": True, "bolum": sonuc.get("bolum")})
    except Exception as e:
        kod = _hata_kaydet("dokuman_bolum", e)
        return jsonify({"tamam": False,
                        "hata": "Bölüm kaydedilemedi (%s)." % kod})


# Word'un beklediği MIME. Yanlış tip gönderilirse tarayıcı dosyayı .zip
# diye indirir ve kullanıcı açamaz.
DOCX_MIME = ("application/vnd.openxmlformats-officedocument."
             "wordprocessingml.document")


@app.route("/dokuman_word")
def dokuman_word_endpoint():
    """Dokümanı .docx olarak indirir.

    Hata hâlinde JSON DEĞİL düz metin döner: tarayıcı bu adrese bir
    indirme olarak gidiyor, JSON gövdesi kullanıcıya bozuk bir dosya
    olarak inerdi."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        veri = akis.dokuman_word(durum)
    except Exception as e:
        kod = _hata_kaydet("dokuman_word", e)
        return Response(
            "Doküman Word olarak oluşturulamadı (hata kodu: %s). Bu kodu "
            "ilettiğinizde kayıtlardan ayrıntıya ulaşılabilir." % kod,
            status=500, mimetype="text/plain; charset=utf-8")

    return Response(veri, mimetype=DOCX_MIME, headers={
        "Content-Disposition": 'attachment; filename="%s"'
                               % akis.DOKUMAN_DOSYA_ADI,
        # Doküman her çağrıda durumdan yeniden üretilir; ara katman eski
        # bir kopya sunarsa son düzenlemeler dosyada görünmez.
        "Cache-Control": "no-store",
    })


# ===========================================================================
# SOZLUK KATEGORI DUZENLEME
# ---------------------------------------------------------------------------
# NEDEN AYRI UC
#   Kategori duzeltmesi bir sohbet adimi degil; tabloda bir hucreyi
#   degistirmek. /mesaj'dan gecirmek, akis konumunu oynatmadan durum
#   kaydetmeyi ve her duzenlemede butun panelleri yeniden hesaplamayi
#   gerektirirdi.
#
# NEDEN TUR NUMARASI YOK
#   /mesaj'daki idempotenslik sayaci, ADIM IKI KEZ UYGULANMASIN diye
#   var. Kategori yazmak dogasi geregi idempotent: ayni feature'a ayni
#   kategoriyi ikinci kez yazmak dosyayi degistirmez ve kutuge ikinci
#   satir dusurmez (bkz. sozluk_calisma.kategori_yaz). Bu yuzden
#   govdede sayac alani yoktur.
#
# NEDEN ORIJINAL SOZLUK YAZILMIYOR
#   fe_agent.sozluk_calisma yalnizca PROJE_HAFIZASI'ndaki oturum
#   kopyasina yazar. Kopya yoksa yazmayi REDDEDER; backend orijinale
#   dusurecek bir yol sunmaz.
# ===========================================================================
def _kategori_durumu(istek):
    """(oturum_anahtari, durum) — durum yalnizca KAYNAK ETIKETI icin.

    Sozlugun gorunen adi durumda duruyor; oturum anahtarinda degil.
    Durum okunamazsa yazma yine de yapilir, etiket genellesir."""
    anahtar = _oturum_anahtari(_calisma_id(istek))
    try:
        return anahtar, _durum_al(anahtar)
    except Exception as e:
        _hata_kaydet("sozluk_kategori:durum", e)
        return anahtar, None


@app.route("/sozluk_kategori", methods=["POST"])
def sozluk_kategori_endpoint():
    """Tek bir degiskenin kategorisini calisma kopyasina ANINDA yazar."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar, durum = _kategori_durumu(istek)
        sonuc = akis.kategori_yaz(anahtar, istek.get("feature"),
                                  istek.get("kategori"), durum=durum)
        if not sonuc.get("tamam"):
            return jsonify({"tamam": False,
                            "hata": sonuc.get("hata")
                                    or "Kategori yazılamadı."})
        return jsonify({"tamam": True,
                        "feature": sonuc.get("feature"),
                        "kategori": sonuc.get("kategori"),
                        "sozluk_kaynak": sonuc.get("sozluk_kaynak")})
    except Exception as e:
        kod = _hata_kaydet("sozluk_kategori", e)
        return jsonify({"tamam": False,
                        "hata": "Kategori yazılamadı (%s)." % kod})


@app.route("/sozluk_kategori_toplu", methods=["POST"])
def sozluk_kategori_toplu_endpoint():
    """Birden cok kategori degisikligini TEK yazma ile isler."""
    try:
        istek = request.get_json(force=True) or {}
        degisiklikler = istek.get("degisiklikler")
        if not isinstance(degisiklikler, list):
            return jsonify({"tamam": False, "yazilan": 0,
                            "hatalar": ["Değişiklik listesi beklenen "
                                        "biçimde gelmedi."]})
        anahtar, durum = _kategori_durumu(istek)
        sonuc = akis.kategori_yaz_toplu(anahtar, degisiklikler, durum=durum)
        return jsonify({"tamam": bool(sonuc.get("tamam")),
                        "yazilan": int(sonuc.get("yazilan") or 0),
                        "hatalar": list(sonuc.get("hatalar") or [])})
    except Exception as e:
        kod = _hata_kaydet("sozluk_kategori_toplu", e)
        return jsonify({"tamam": False, "yazilan": 0,
                        "hatalar": ["Kategoriler yazılamadı (%s)." % kod]})


# ===========================================================================
# BOLME ONCESI SON TEYIT — SOZLUK TANIMI VE SUREC DISI KOLONLAR
# ---------------------------------------------------------------------------
# Sag paneldeki VERI & SOZLUK sekmesi bolme oncesi son teyit yuzeyidir:
# kullanici bir kolonun tanimini duzeltir ya da kolonu surec disina alir.
# Ikisi de sohbet adimi degil, tabloda bir hucre/kutu degisikligidir; bu
# yuzden /mesaj'dan degil kendi uclarindan gecer (bkz. /sozluk_kategori
# ustundeki gerekce — ayni gerekce).
#
# ORIJINAL SOZLUK YAZILMAZ: tanim yazma fe_agent.sozluk_calisma.tanim_yaz
# uzerinden yalnizca oturumun CALISMA KOPYASINA gider; kopya yoksa yazma
# reddedilir.
# ===========================================================================
@app.route("/sozluk_tanim", methods=["POST"])
def sozluk_tanim_endpoint():
    """Tek bir degiskenin sozluk tanimini calisma kopyasina ANINDA yazar."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        durum["_kullanici_ad"] = _kullanici_adi()[0] or ""
        tamam, neden = akis.sozluk_tanim_yaz(
            durum, istek.get("kolon"), istek.get("tanim"))
        if not tamam:
            return jsonify({"tamam": False,
                            "hata": neden or "Sözlük tanımı yazılamadı."})
        # Acik teyit kartinin govdesi durumda duruyor; tazelenmezse
        # kullanici adimin ortasinda F5 atinca yazdigi tanim kayboluyor
        # (tanim calisma kopyasina yazildi ama ekranda eski hali kalir).
        akis.teyit_kartini_tazele(durum, istek.get("kolon"),
                                  str(istek.get("tanim") or "").strip())
        _kaydet(anahtar, durum)
        return jsonify({"tamam": True,
                        "kolon": str(istek.get("kolon") or "").strip(),
                        "tanim": str(istek.get("tanim") or "").strip(),
                        "sozluk_kaynak": akis.sozluk_kaynak_etiketi(durum)})
    except Exception as e:
        kod = _hata_kaydet("sozluk_tanim", e)
        return jsonify({"tamam": False,
                        "hata": "Sözlük tanımı yazılamadı (%s)." % kod})


XLSX_MIME = ("application/vnd.openxmlformats-officedocument."
             "spreadsheetml.sheet")


@app.route("/degisken_excel", methods=["GET", "POST"])
def degisken_excel_endpoint():
    """Değişken listesini .xlsx olarak indirir.

    tur=liste  -> sohbetteki karar tablosunun aynısı (dört kolon)
    tur=sozluk -> sağ paneldeki açıklama tablosu (üç kolon)

    KAPI (yalnız tur=liste): sözlük teyidi KAYDEDİLMEDEN indirilemez. Kaydedilmemiş bir
    liste, kullanıcının henüz vermediği kararı dosyaya yazmak olurdu;
    o dosya da ekibe gidip "karar buydu" diye okunurdu.

    POST + "suzulmus" (değişken adları, ekrandaki sırayla): iki sayfa -
    "Tümü" ve paneldeki arama/tip/sıralamadan sonra görünen
    "Filtrelenmiş" hâli.

    Hata hâlinde JSON DEĞİL düz metin döner (bkz. /dokuman_word):
    tarayıcı buraya bir indirme olarak geliyor."""
    istek = (request.get_json(force=True, silent=True) or {}) \
        if request.method == "POST" else request.args
    tur = (istek.get("tur") or "liste").strip()
    genis = tur != "sozluk"
    suzulmus = istek.get("suzulmus") if request.method == "POST" else None
    try:
        anahtar = _oturum_anahtari(istek.get("oturum_id"))
        durum = _durum_al(anahtar)
        # Sag paneldeki liste (tur=sozluk) salt okunur bir gorunum; kapi
        # yalniz sohbetteki karar listesi (tur=liste) icin.
        if genis and not akis.teyit_kaydedildi_mi(durum):
            return Response(
                "Değişken listesi henüz kaydedilmedi. Sohbetteki %s "
                "adımında listeyi kaydettikten sonra indirebilirsiniz."
                % akis_atif.adim("teyit", durum),
                status=409, mimetype="text/plain; charset=utf-8")
        if isinstance(suzulmus, list):
            veri = akis.teyit_excel_suzulmus(durum, suzulmus, genis=genis)
        else:
            veri = akis.teyit_excel(durum, genis=genis)
    except Exception as e:
        kod = _hata_kaydet("degisken_excel", e)
        return Response(
            "Değişken listesi Excel olarak oluşturulamadı (hata kodu: %s). "
            "Bu kodu ilettiğinizde kayıtlardan ayrıntıya ulaşılabilir." % kod,
            status=500, mimetype="text/plain; charset=utf-8")

    return Response(veri, mimetype=XLSX_MIME, headers={
        "Content-Disposition": 'attachment; filename="%s"'
                               % (akis.TEYIT_EXCEL_ADI if genis
                                  else akis.SOZLUK_EXCEL_ADI),
        # Liste her çağrıda durumdan yeniden üretiliyor; ara katman eski
        # bir kopya sunarsa son düzeltmeler dosyada görünmez.
        "Cache-Control": "no-store",
    })


@app.route("/donem_alani")
def donem_alani_endpoint():
    """Donem Bilgisi yoklamasi: dil modeli yorumu surerken karttaki
    satirlar guncellenir (beklemez; durum kaydedilmez)."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        return jsonify({"tamam": True, "donem": akis.donem_alani(durum)})
    except Exception as e:
        return jsonify(_hata_govdesi("donem_alani", e)), 200


@app.route("/parca_alani")
def parca_alani_endpoint():
    """Ad Parcalari yoklamasi: dil modeli yorumu surerken karttaki satirlar
    guncellenir (beklemez; durum kaydedilmez)."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        return jsonify({"tamam": True, "parca": akis.parca_alani(durum)})
    except Exception as e:
        return jsonify(_hata_govdesi("parca_alani", e)), 200


@app.route("/parca_ornek")
def parca_ornek_endpoint():
    """Ad Parcalari: bir parcanin ornek kolonlari ve sozluk tanimlari."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        return jsonify({"tamam": True, "ornekler": akis.parca_ornek(
            durum, str(request.args.get("parca") or ""))})
    except Exception as e:
        return jsonify(_hata_govdesi("parca_ornek", e)), 200


@app.route("/parca_iptal", methods=["POST"])
def parca_iptal_endpoint():
    """Ad Parcalari: suren dil modeli yorumunu durdurur; gelenler kalir."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        return jsonify({"tamam": True, "parca": akis.parca_iptal(durum)})
    except Exception as e:
        return jsonify(_hata_govdesi("parca_iptal", e)), 200


@app.route("/kolon_ad_onizle", methods=["POST"])
def kolon_ad_onizle_endpoint():
    """Kolon Adlari: Ad Standardi'nin sirasi, donem yazilislari, ada
    eklenecek parcalar ya da parca turleri degisince adlar yeniden kurulur (durum kaydedilmez); son
    kontrol surerken kart bununla yoklar."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        sira = istek.get("sira")
        ekler = istek.get("eklenecekler")
        turler = istek.get("turler")
        yazilis = istek.get("donem_yazilis")
        return jsonify({"tamam": True, "kolon_ad": akis.kolon_ad_onizle(
            durum, sira if isinstance(sira, list) else None,
            ekler if isinstance(ekler, list) else None,
            turler if isinstance(turler, dict) else None,
            yazilis if isinstance(yazilis, dict) else None)})
    except Exception as e:
        return jsonify(_hata_govdesi("kolon_ad_onizle", e)), 200


@app.route("/donem_iptal", methods=["POST"])
def donem_iptal_endpoint():
    """Donem Bilgisi: suren dil modeli yorumunu durdurur; gelenler kalir,
    yorumlanmayan kaliplar Olasi'ya duser."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        return jsonify({"tamam": True, "donem": akis.donem_iptal(durum)})
    except Exception as e:
        return jsonify(_hata_govdesi("donem_iptal", e)), 200


@app.route("/donem_anlam", methods=["POST"])
def donem_anlam_endpoint():
    """Tabloya alinan / eklenen kalibin anlamini dil modeline yazdirir
    (anlam kutusu bos kalinca kart ister). Calisma dosyasi degismez."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(istek.get("oturum_id"))
        durum = _durum_al(anahtar)
        return jsonify(akis.donem_anlam_oner(durum, istek.get("kalip"), istek.get("kayitli")))
    except Exception as e:
        return jsonify(_hata_govdesi("donem_anlam", e)), 200


@app.route("/donem_kaydet", methods=["POST"])
def donem_kaydet_endpoint():
    """Dönem Bilgisi kartında tek satırı hafızaya kaydeder (onayı beklemeden)."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(istek.get("oturum_id"))
        durum = _durum_al(anahtar)
        tamam, mesaj, onceki = akis.donem_kaydet(durum, istek.get("satir"))
        return jsonify({"tamam": tamam, "mesaj": mesaj, "onceki": onceki})
    except Exception as e:
        return jsonify(_hata_govdesi("donem_kaydet", e)), 200


@app.route("/donem_kosul_oneri", methods=["POST"])
def donem_kosul_oneri_endpoint():
    """Dönem Bilgisi kartında Koşulları Düzenle önerileri: kalıbın
    anlamıyla sözlük açıklamaları uyuşmayan parçalar için koşullu anlam.
    İlk çağrı arka planda başlatır; kart aynı çağrıyla yoklar. Oturum
    dosyası yazılmaz."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(istek.get("oturum_id"))
        durum = _durum_al(anahtar)
        kaliplar = istek.get("kaliplar")
        sonuc = akis.donem_kosul_onerisi(durum, istek.get("kalip"), istek.get("anlam"),
                                         kaliplar if isinstance(kaliplar, list) else [],
                                         yeniden=bool(istek.get("yeniden")))
        return jsonify(dict(sonuc, tamam=sonuc.get("durum") != "hata"))
    except Exception as e:
        return jsonify(_hata_govdesi("donem_kosul_oneri", e)), 200


@app.route("/donem_kayit_geri", methods=["POST"])
def donem_kayit_geri_endpoint():
    """Dönem Bilgisi kartında Kaydet'in hafızaya yazdığını geri alır
    (kaydetmeden önceki kayıt istekte gelir)."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(istek.get("oturum_id"))
        durum = _durum_al(anahtar)
        tamam, mesaj = akis.donem_kayit_geri(durum, istek.get("onceki"))
        return jsonify({"tamam": tamam, "mesaj": mesaj})
    except Exception as e:
        return jsonify(_hata_govdesi("donem_kayit_geri", e)), 200


@app.route("/karar_alani")
def karar_alani_endpoint():
    """Yenilemede biten Dönem Bilgisi, Ad Parçaları ve Kolon Adları kartı
    güncel kararlardan (transkriptteki kopya eski kalsa da)."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        return jsonify(akis.karar_alani(durum, str(request.args.get("adim") or "")))
    except Exception as e:
        return jsonify(_hata_govdesi("karar_alani", e)), 200


@app.route("/tanim_aile_uygula", methods=["POST"])
def tanim_aile_uygula_endpoint():
    """01.2.3 Aileye Uygula: bir kolonun aciklamasi ailesindeki kolonlara
    sayilari degistirilerek (kayit degismez; karar kartla gider)."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(istek.get("oturum_id"))
        durum = _durum_al(anahtar)
        return jsonify(akis.tanim_aile_uygula(durum, istek.get("kolon"), istek.get("aciklama"),
                                              istek.get("hedefler") or []))
    except Exception as e:
        return jsonify(_hata_govdesi("tanim_aile_uygula", e)), 200


@app.route("/kontrol_taslak", methods=["POST"])
def kontrol_taslak_endpoint():
    """Dönem Bilgisi, Ad Parçaları ve Kolon Adları kartının onaylanmamış son
    hâli proje hafızasına (önceki kontrolde kaldığı yerden devam için)."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(istek.get("oturum_id"))
        durum = _durum_al(anahtar)
        return jsonify(akis.kontrol_taslak(durum, str(istek.get("adim") or ""),
                                           istek.get("karar")))
    except Exception as e:
        return jsonify(_hata_govdesi("kontrol_taslak", e)), 200


@app.route("/donem_hafiza_ekle", methods=["POST"])
def donem_hafiza_ekle_endpoint():
    """Kolon adlarinda gecmeyen donem kalibini yalniz hafizaya yazar
    (calisma ve oturum dosyasi degismez)."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(istek.get("oturum_id"))
        durum = _durum_al(anahtar)
        tamam, mesaj = akis.donem_hafiza_ekle(durum, istek.get("kalip"), istek.get("anlam"))
        return jsonify({"tamam": tamam, "mesaj": mesaj})
    except Exception as e:
        return jsonify(_hata_govdesi("donem_hafiza_ekle", e)), 200


@app.route("/aciklama_alani")
def aciklama_alani_endpoint():
    """Aciklama Duzenleme yoklamasi: "son" sirasindan sonra degisen
    satirlar, toplu sorular ve sayaclar (beklemez; durum kaydedilmez)."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        return jsonify({"tamam": True,
                        "aciklama": akis.aciklama_alani(durum, request.args.get("son") or 0)})
    except Exception as e:
        return jsonify(_hata_govdesi("aciklama_alani", e)), 200


@app.route("/aciklama_islem", methods=["POST"])
def aciklama_islem_endpoint():
    """Kolon Kartlari kartindan gelen islem: kullanicinin notu (kolon
    yeniden kontrol edilir), toplu soru cevabi, aileye uygulama, satir
    onayi, durdurma ve devam. Kayit calisma klasorundedir; oturum dosyasi
    yalniz kosullu anlam Donem Bilgisi'ne yazilinca (islem "kosul") yazilir."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        islem = str(istek.get("islem") or "")
        if islem == "not":
            sonuc = akis.aciklama_not_kaydet(durum, istek.get("kolon"), istek.get("metin"),
                                             tam=bool(istek.get("tam")))
        elif islem == "parca":
            sonuc = akis.aciklama_parca_cevapla(durum, istek.get("parca"), istek.get("cevap"))
        elif islem == "kayma":
            sonuc = akis.aciklama_kayma_karari(durum, istek.get("aile"), istek.get("karar"),
                                               istek.get("cevap"))
        elif islem == "soru":
            sonuc = akis.aciklama_soru_cevapla(durum, istek.get("kolon"), istek.get("cevap"))
        elif islem == "donem_tur":
            # Birimli donem parcasinin bu kolondaki anlami (son, önce,
            # sonra, süre); aileye: ailenin belirsiz uyelerine de.
            sonuc = akis.aciklama_donem_turu(durum, istek.get("kolon"), istek.get("deger"),
                                             istek.get("tur"), istek.get("aileye", True) is not False)
        elif islem == "kosul":
            # Kosullu anlam calismanin donem bilgisine yazilir: oturum
            # durumu bu islemde kaydedilir.
            sonuc = akis.aciklama_kosul_karari(durum, istek.get("aile"), istek.get("karar"))
            if sonuc.pop("kaydet", False):
                _kaydet(anahtar, durum)
        elif islem == "aile":
            sonuc = akis.aciklama_aileye_uygula(durum, istek.get("kolon"),
                                                istek.get("uygula", True) is not False)
        elif islem == "iptal":
            sonuc = akis.aciklama_iptal(durum)
        elif islem == "devam":
            sonuc = akis.aciklama_devam(durum)
        elif islem == "onay":
            kolonlar = istek.get("kolonlar")
            sonuc = akis.aciklama_onayla(durum, kolonlar if isinstance(kolonlar, list) else [],
                                         istek.get("onay", True) is not False)
        else:
            return jsonify({"tamam": False, "hata": "Bilinmeyen işlem."})
        return jsonify(dict(sonuc, tamam=not sonuc.get("hata")))
    except Exception as e:
        return jsonify(_hata_govdesi("aciklama_islem", e)), 200


@app.route("/aciklama_excel")
def aciklama_excel_endpoint():
    """Onerilen sozlugu .xlsx olarak indirir (ayni dosya calismanin
    PROJE_HAFIZASI klasorune de yazilir). Hata halinde duz metin."""
    try:
        anahtar = _oturum_anahtari(request.args.get("oturum_id"))
        durum = _durum_al(anahtar)
        veri, _yol = akis.aciklama_excel(durum)
    except Exception as e:
        kod = _hata_kaydet("aciklama_excel", e)
        return Response(
            "Önerilen sözlük Excel olarak oluşturulamadı (hata kodu: %s)." % kod,
            status=500, mimetype="text/plain; charset=utf-8")
    return Response(veri, mimetype=XLSX_MIME, headers={
        "Content-Disposition": 'attachment; filename="%s"' % akis.ACIKLAMA_EXCEL_ADI,
        "Cache-Control": "no-store",
    })


@app.route("/oneri_iptal", methods=["POST"])
def oneri_iptal_endpoint():
    """Eksik Sozluk Tanimlari: suren aciklama onerilerini durdurur; gelen
    oneriler kalir, kart kilidi acilir. Oturum dosyasi yazilmaz."""
    try:
        istek = request.get_json(force=True) or {}
        akis.oneri_isi_iptal(istek.get("is"), kullanici=True)
        return jsonify({"tamam": True})
    except Exception as e:
        return jsonify(_hata_govdesi("oneri_iptal", e)), 200


@app.route("/tip_degistir", methods=["POST"])
def tip_degistir_endpoint():
    """Sozluk teyidinde secilen tip donusumunu TAM VERIYLE dogrular.

    Karttaki liste kucuk bir ornekle hazirlaniyor; burada ayni donusum
    kolonun TAMAMINA uygulaniyor. Tek deger bile takilirsa secim
    kaydedilmez ve ug eski degere doner - kullanicinin ekranda gordugu
    tip ile veri setindeki tip hicbir anda ayrismiyor.

    Bos kod secimi geri almak demektir ve daima kabul edilir."""
    try:
        istek = request.get_json(force=True) or {}
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)
        sonuc = akis.tip_secimi_dogrula(
            durum, istek.get("kolon"), istek.get("kod"))
        if not sonuc.get("tamam"):
            return jsonify({"tamam": False,
                            "hata": sonuc.get("mesaj")
                            or "Tip değiştirilemedi."})
        _kaydet(anahtar, durum)
        return jsonify({"tamam": True,
                        "kolon": str(istek.get("kolon") or "").strip(),
                        "kod": str(istek.get("kod") or "").strip(),
                        "tip": sonuc.get("tip") or "",
                        "ozet": akis.teyit_ozeti(durum)})
    except Exception as e:
        kod = _hata_kaydet("tip_degistir", e)
        return jsonify({"tamam": False,
                        "hata": "Tip değiştirilemedi (%s)." % kod})


@app.route("/haric_kolonlar", methods=["POST"])
def haric_kolonlar_endpoint():
    """Surec disinda birakilacak kolon listesini durumda gunceller.

    Liste TAMAMEN DEGISTIRILIR, eklenmez: ekrandaki onay kutulari o anki
    tam kararı tasiyor. Isaretin kaldirilmasi da bir karardir ve ancak
    tam liste yazilirsa geri alinabilir.

    Kolon adlari istemciden geliyor; veri setinde GERCEKTEN bulunan
    adlarla sinirlaniyor. Olmayan bir adi surec disi listesine koymak,
    sonraki adimlarda hicbir sey yapmayan ama raporda gorunen bir kayit
    birakirdi."""
    try:
        istek = request.get_json(force=True) or {}
        kolonlar = istek.get("kolonlar")
        if not isinstance(kolonlar, list):
            return jsonify({"tamam": False,
                            "hata": "Kolon listesi beklenen biçimde gelmedi."})
        anahtar = _oturum_anahtari(_calisma_id(istek))
        durum = _durum_al(anahtar)

        ozet = (durum.get("profil") or {}).get("kolon_ozet")
        bilinen = {str(o["ad"]) for o in (ozet if isinstance(ozet, list) else [])
                   if isinstance(o, dict) and o.get("ad")}
        istenen = [str(k).strip() for k in kolonlar if str(k).strip()]
        secili = sorted({k for k in istenen if not bilinen or k in bilinen})

        # HEDEF / KİMLİK / DÖNEM ASLA SÜREÇ DIŞI BIRAKILAMAZ. Karttaki
        # kutu kilitli ama kilit yalnızca görsel; istek doğrudan da
        # gönderilebilir. Hedefi süreç dışı bırakmak modeli hedefsiz,
        # kimliği bırakmak bölmeyi kimliksiz bırakırdı ve bu, hiçbir
        # uyarı vermeden birkaç adım sonra patlardı.
        korunan = {str(v) for v in (durum.get("meta") or {}).values() if v}
        reddedilen = sorted(korunan & set(secili))
        secili = [k for k in secili if k not in korunan]

        # TERS YONDE ZORUNLU: tek deger tasidigi icin dusurulen donem
        # kolonu surec disinda KALMAK zorunda. Karttaki kutu kilitli ama
        # kilit yalnizca gorsel; istek dogrudan da gonderilebilir ve o
        # kolon geri alinirsa modele her satirda ayni sabiti tasiyan bir
        # degisken girerdi.
        # Tek degerli kolonlar da (tum veri seti) zorunlu disi.
        try:
            from fe_agent import akis_faz01 as _f1
            zorunlu = set(_f1.zorunlu_disi_kolonlar(durum))
        except Exception:
            zorunlu = {str((durum.get("_donem_dusuruldu") or "")).strip()} - {""}
        eksik = sorted(zorunlu - set(secili))
        geri_alinan = ", ".join(eksik)
        if eksik:
            secili = sorted(set(secili) | set(eksik))
        # 01.2.3.1'de veri setinden cikarilan kolonlar kartta yok; listede
        # kalirlar.
        secili = sorted(set(secili) | akis_durum.cikarilan_kolonlar(durum))

        durum["haric_kolonlar"] = secili
        akis.teyit_kartini_tazele(durum)
        _kaydet(anahtar, durum)
        # Teyit kartinin ozet satiri ("N değişken · M süreç dışı · ...")
        # bu listeden besleniyor. Tazesini burada donmezsek kart, kullanici
        # kutulari isaretledikten sonra bile eski sayiyi gosterir.
        return jsonify({"tamam": True, "kolonlar": secili,
                        "haric": len(set(secili) - akis_durum.cikarilan_kolonlar(durum)),
                        # Reddedilenler SESSIZ DUSURULMEZ: on yuz kutuyu
                        # geri alip sebebini yaziyor.
                        "reddedilen": reddedilen + eksik,
                        "hata": ("%s süreç dışı bırakılamaz: modelleme "
                                 "tanımlarında seçilen hedef / kimlik / "
                                 "dönem kolonu." % ", ".join(reddedilen))
                                if reddedilen else
                                ("%s süreç dışında kalmak zorunda: tüm "
                                 "veri setinde tek değer taşıyor."
                                 % geri_alinan)
                                if geri_alinan else "",
                        "ozet": akis.teyit_ozeti(durum)})
    except Exception as e:
        kod = _hata_kaydet("haric_kolonlar", e)
        return jsonify({"tamam": False,
                        "hata": "Süreç dışı kolonlar yazılamadı (%s)." % kod})
