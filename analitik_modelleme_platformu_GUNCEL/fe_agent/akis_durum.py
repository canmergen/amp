# -*- coding: utf-8 -*-
"""fe_agent/akis_durum.py - Oturum durumu, veri okuma/yazma ve bicimleme yardimcilari."""

import datetime
import io
import json
import math
import re
import threading
import time
import dataiku

from fe_agent import tablo_io
import numpy as np
import pandas as pd

# DONEM YARDIMCILARI birlestirme.py'de. Bu fonksiyonlari icermeyen bir
# birlestirme.py ile yedek tanimlar devreye girer: uygulama calisir,
# donem normallestirmesi daha basit haliyle yapilir.
try:
    from fe_agent.birlestirme import donem_degeri, donem_serisi, donem_sirala
    BIRLESTIRME_ESKI = False
except ImportError:
    BIRLESTIRME_ESKI = True

    def donem_degeri(x):
        """Yedek: bos -> None, 202501.0 -> "202501", metin kirpilir."""
        if x is None:
            return None
        try:
            if pd.isna(x):
                return None
        except (TypeError, ValueError):
            pass
        if isinstance(x, float) and float(x).is_integer():
            return str(int(x))
        t = str(x).strip()
        if t.lower() in ("", "nan", "none", "null", "nat"):
            return None
        if re.fullmatch(r"-?\d+\.0+", t):
            t = t.split(".")[0]
        return t

    def donem_serisi(s):
        s = pd.Series(s)
        if pd.api.types.is_datetime64_any_dtype(s):
            return s.astype(str).where(s.notna(), None).astype(object)
        return s.astype(object).map(donem_degeri).astype(object)

    def donem_sirala(degerler):
        return sorted({str(d) for d in degerler if d is not None})
from fe_agent.akis_metin import MOD_SECENEKLERI, SECIM_KALIP
from fe_agent import akis_atif
from fe_agent import hafiza_duzeni


HAFIZA_FOLDER = hafiza_duzeni.YENI_AD            # "AMP_KAYITLAR": platformun butun kayitlari (duzeni: hafiza_duzeni.py)
ESKI_HAFIZA_FOLDER = hafiza_duzeni.ESKI_AD      # "PROJE_HAFIZASI": onceki klasor; yalniz okunur, ilk kullanimda aktarilir

OKUMA_LIMITI = None          # None = tam tablo

# Mod A ve B'de uretilen sabit adli ciktilar
BAZ_ADI = "MODELLEME_BAZ"

SOZLUK_ADI = "MODELLEME_SOZLUK"

# ---------------------------------------------------------------------------
# AMP CIKTILARI  -  platformun sozluk teyidinde KAYDETTIGI iki tablo
# ---------------------------------------------------------------------------
#   AMP_VERISETI : modelleme tablosu, TIP DONUSUMLERI UYGULANMIS haliyle.
#                  Kolon DUSURULMEZ - dusurme Hazirlik adiminin isi ve
#                  orada ayrica raporlaniyor; burasi "teyit anindaki tam
#                  tablo" olmali ki sag paneldeki kolon sayisiyla ayni
#                  seyi anlatsin.
#   AMP_SOZLUK   : degisken listesinin teyit anindaki hali - tip, sozluk
#                  tanimi, null orani, tip degisikligi ve SUREC DISI
#                  karari. Excel ciktisinin birebir ayni govdesi.
#
# YAZMA YOLU: once ayni adli DATASET denenir (akista tanimliysa asil
# istenen bu - kullanici Dataiku'da dogrudan kullanabilir); tanimli
# degilse PROJE_HAFIZASI icindeki AMP klasorune CSV olarak yazilir ve
# kullaniciya NEREYE yazildigi soylenir.
AMP_VERI_ADI = "AMP_VERISETI"
AMP_SOZLUK_ADI = "AMP_SOZLUK"

# Calismalar ciktilarini kendi klasorune yazar (bkz. akis_faz01.amp_klasor_adi).
AMP_KLASOR = "AMP"

# ORTAK VERI SETLERININ SAHIBI. AMP_VERISETI ve birlestirme sonucu
# (MODELLEME_BAZ ya da kullanicinin verdigi ad) akista TEK veri setidir;
# butun calismalar ayni veri setine yazar. Hangi veri setine EN SON hangi
# calismanin yazdigi burada tutulur: {veri_seti: calisma}. Bu kayit
# olmadan Calisma 01'e geri donen kullanici Calisma 03'un tablosunu
# okurdu. Sahibi baskasiysa calisma KENDI KLASORUNDEKI kopyayi okur.
SAHIP_DOSYA = "/VERI_SETI_SAHIPLERI.json"

# AMP_SOZLUK tablosunun kolon adlari. Sabit olarak duruyor cunku iki
# yerden kullaniliyor (tabloyu yazan taraf ve gizlilik denetimi yapan
# test) ve ikisinin ayrismamasi gerekiyor. Bunlar PLATFORMUN KENDI
# kolon adlari; baska bir kurumun veri setinden gelmiyorlar.
AMP_SOZLUK_KOLONLARI = ("DEGISKEN", "TIP", "TIP_DEGISIKLIGI", "ACIKLAMA",
                        "NULL_ORANI", "SUREC_DISI", "KATEGORI",
                        # Sozluk ve Kolon Adi Kontrolu: eski ad, duzenleme
                        # oncesi aciklama, kolon karti (onayli ad
                        # parcalarindan), ek bilgi, aile (adi yalniz
                        # sayilarla ayrilan kolonlar ayni ailede) ve onay.
                        "ESKI_AD", "ACIKLAMA_ORIJINAL", "KONU", "YON", "NITELIK",
                        "ZAMAN", "OLCU", "ISTATISTIK", "KARSILASTIRMA", "BIRIM",
                        "DIGER", "EK_BILGI", "AILE", "ONAY_KULLANICI", "ONAY_ZAMANI")
# Kolon karti alani -> AMP_SOZLUK kolonu (llm.KART_ALANLARI sirasiyla).
AMP_KART_KOLONLARI = (("konu", "KONU"), ("yon", "YON"), ("nitelik", "NITELIK"),
                      ("zaman", "ZAMAN"), ("olcu", "OLCU"),
                      ("istatistik", "ISTATISTIK"), ("karsilastirma", "KARSILASTIRMA"),
                      ("birim", "BIRIM"), ("diger", "DIGER"))

LINEAGE_ADI = "MODELLEME_LINEAGE"

# Kimlik kolonu yoksa bolme veri setine BU kolonla kalici yazilir.
SPLIT_KOLON = "_SPLIT"

# Kimlik listesi durum JSON'una yaziliyor ve oturum dosyasi her turda
# yeniden yaziliyor; liste cok buyurse dosya sisiyor. Bu esigin ustunde
# kalici _SPLIT kolonuna geciliyor (yaklasik 250 bin satirlik tabloya
# kadar kimlik listesi kullanilir).
TEST_KIMLIK_LIMITI = 50000

# Bolmenin dort seti. Sira ONEMLI degil ama ad birebir sozlesmedeki ad.
SET_ADLARI = ("egitim", "val", "test", "oot")

# KULLANICIYA GORUNEN UC SET. Sektorde kullanilan adlar aynen kullanilir.
#
# "oot" ic anahtari var (hep bos bir maske; bkz. bolme_ayarlari'nda
# oot_var=False) ama AYRI BIR SET DEGIL: zamansal bolmede test setinin
# kendisi zaten zaman disidir; ekranda ayri bir OOT seti gecmez.
#
#   egitim -> Train (MS)        modelin ogrendigi kayitlar
#   val    -> Test (OOS)        egitim verisinden ayrilan, model ayarlarinin
#                               secildigi ara set (istege bagli)
#   test   -> Validasyon (OOT)  modelin hic gormedigi, nihai olcumun
#                               yapildigi set (zamansal bolmede son donemler,
#                               rastgele bolmede rastgele pay)
SET_BASLIK = {"egitim": "Train (MS)", "val": "Test (OOS)",
              "test": "Validasyon (OOT)", "oot": "Validasyon (OOT)"}

# Rastgele bolmede de nihai set Validasyon (OOT) adiyla gosterilir
TEST_BASLIK_RASTGELE = "Validasyon (OOT)"
OOS2_ACIKLAMA = ("Rastgele bölmede Validasyon (OOT) seti zamana göre değil, "
                 "kayıtlardan rastgele ayrılır.")


def set_basligi(ad, test_tanim=None):
    """Setin ekrandaki adi: egitim Train (MS), val Test (OOS), test
    Validasyon (OOT)."""
    if ad in ("test", "oot") and test_tanim == "rastgele":
        return TEST_BASLIK_RASTGELE
    return SET_BASLIK[ad]

# SPLIT kolonuna yazilan etiketler. "train" ETIKETI KORUNUYOR: daha once
# yazilmis veri setlerinde bu deger duruyor ve okunamazsa o oturumun
# bolmesi kaybolur.
SPLIT_ETIKET = {"egitim": "train", "val": "val", "test": "test", "oot": "oot"}
SPLIT_DISARIDA = "disarida"

# Bir setin altinda anlamli olcum yapilamayan satir sayisi.
MIN_SET_SATIR = 50

# val da CV de yoksa hiperparametre sececek temiz bir yer kalmaz: egitim
# setinde secim yapmak secilen hiperparametreyi egitim gurultusune uydurur,
# test setinde secim yapmak test setini yakar.
GECERSIZ_BIRLESIM = (
    "Çapraz doğrulama kapalı ve ayrı bir Test (OOS) seti yok: model ayarlarını "
    "deneyecek temiz bir yer kalmıyor. Algoritma seçimi SABİT ayarlarla "
    "yapılacak (arama yapılmayacak) ve bu durum rapora yazılacak. Arama "
    "istiyorsanız validasyon setini açın ya da çapraz doğrulamayı "
    "parçalı/zaman sıralı yapın.")


class AdimHatasi(Exception):
    """Adim tamamlanamadi. Akis ILERLEMEMELI; mesaj kullaniciya gosterilir."""


class DurumOkunamadi(Exception):
    """Oturum dosyasi var ama okunamadi (bozuk / yarim yazilmis JSON).

    'Dosya yok' durumundan ayridir: dosya yoksa durum_yukle() yeni durum
    doner, bozuksa BU istisna atilir - bozuk oturum sessizce
    'hic baslamamis oturum' gibi gorunmemeli."""


# ===========================================================================
# DURUM
# ===========================================================================
# SILINEN CALISMALAR. Arsiv'den silinen calismanin numarasi bu surec
# boyunca burada durur ve klasorune yazilamaz: silme aninda suren arka plan
# isleri (aciklama duzenleme, kisaltma okuma, donem, SFA kararlari, oneri
# onbellegi, Spark isini izleyen is parcacigi) bitince sonuclarini yazmaya
# kalkar; yazilsaydi silinen klasor dosyalariyla geri gelirdi. Numara bu
# surec boyunca yeni calismaya verilmez (bkz. backend._yeni_calisma_id),
# boylece gec gelen yazma yeni calismaya da dusmez.
SILINEN_CALISMALAR = set()
_SILINEN_YOL = re.compile(r"^/?(v\d{1,6})(?:/|$)")


class CalismaSilindi(Exception):
    """Silinen calismanin klasorune yazma denemesi."""


def silinen_yol_mu(yol):
    m = _SILINEN_YOL.match(str(yol or ""))
    return bool(m and m.group(1) in SILINEN_CALISMALAR)


class KorunanKlasor(object):
    """Kayit klasoru (AMP_KAYITLAR). Iki is yapar:
    1) Modullerin yazdigi yolu klasordeki yerine cevirir (hafiza_duzeni.Duzen): "/v7/calisma.json" ->
       "/calismalar/calisma_07__2026-12-11/calisma_durumu.json". Dosya listesi modullerin bekledigi yollarla doner.
    2) Silinen calismanin klasorune yazma CalismaSilindi atar (cagiran is hatayla biter)."""

    def __init__(self, klasor):
        self._klasor = klasor
        self._duzen = hafiza_duzeni.Duzen(klasor)

    def __getattr__(self, ad):
        return getattr(self._klasor, ad)

    def _cagir(self, islem):
        """islem(duzen) calistirilir. Klasor ELLE SILINMISSE (Dataiku «Managed folder ... not found» der) klasor
        yeniden kurulur, kayitlar aktarilir ve islem yeni klasorde BIR KEZ yinelenir; backend'i yeniden baslatmak
        ya da beklemek gerekmez."""
        try:
            return islem(self._duzen)
        except Exception as e:      # pylint: disable=broad-except
            if isinstance(e, (CalismaSilindi, hafiza_duzeni.DuzenHatasi)) or not _klasor_kayboldu(e):
                raise
            yeni = _folder()
            self._klasor, self._duzen = yeni._klasor, yeni._duzen
            return islem(self._duzen)

    def _yaz(self, islev, yol, veri):
        if silinen_yol_mu(self._duzen.mantiksal(yol)):
            raise CalismaSilindi("%s silindi; yazılmadı." % yol)
        return self._cagir(lambda d: d.yaz(yol, veri, islev))

    def upload_stream(self, yol, veri):
        return self._yaz("upload_stream", yol, veri)

    def upload_data(self, yol, veri):
        return self._yaz("upload_data", yol, veri)

    def get_download_stream(self, yol):
        return self._cagir(lambda d: d.oku(yol))

    def delete_path(self, yol):
        return self._cagir(lambda d: d.sil(yol))

    def get_path_details(self, yol="/"):
        return self._cagir(lambda d: d.ayrinti(yol))

    def list_paths_in_partition(self, *a, **k):
        return self._cagir(lambda d: d.liste(*a, **k))

    def fiziksel(self, yol):
        """Dosyanin klasorde durdugu yer (ekranda gosterilecek yol)."""
        return self._duzen.fiziksel(yol)


_KLASOR_KILIT = threading.Lock()
_KAYIT_KIMLIK = [None, 0.0]     # AMP_KAYITLAR'in Dataiku kimligi ve en son ne zaman dogrulandigi
KLASOR_DENETIM_SN = 30.0        # klasorun hala yerinde oldugu bu aralikla dogrulanir (elle silinirse yeniden kurulur)


_KAYBOLMA_DENETIMI = [0.0]
KAYBOLMA_DENETIM_SN = 5.0       # «klasor bulunamadi» hatasinda klasor listesi en cok bu siklikla yeniden alinir


def _klasor_kayboldu(e):
    """Hata, kayit klasorunun Dataiku'dan silinmis olmasindan mi: hata metni klasorun bulunamadigini soyluyorsa
    klasor listesi yeniden alinir. Bilinen kimlik artik yoksa True (ve bellekteki kimlik unutulur: sonraki
    _folder() klasoru yeniden kurar)."""
    m = str(e).lower()
    if "not found" not in m or "folder" not in m or not _KAYIT_KIMLIK[0]:
        return False
    with _KLASOR_KILIT:
        if time.time() - _KAYBOLMA_DENETIMI[0] < KAYBOLMA_DENETIM_SN:
            return False
        _KAYBOLMA_DENETIMI[0] = time.time()
        eski = _KAYIT_KIMLIK[0]
        _KAYIT_KIMLIK[1] = 0.0      # bir sonraki cagri klasor listesini yeniden alir
    try:
        return _kayit_klasoru_kimligi() != eski
    except hafiza_duzeni.DuzenHatasi:
        raise
    except Exception:           # pylint: disable=broad-except
        return False


def _klasor_tanimlari(proje):
    return [f for f in proje.list_managed_folders() if isinstance(f, dict)]


def _klasor_yeri(proje, tanim):
    """Bir klasorun (baglanti, tur)'u: yeni klasor ayni yerde acilsin diye."""
    baglanti, tur = (tanim.get("params") or {}).get("connection"), tanim.get("type")
    if not baglanti or not tur:
        tam = proje.get_managed_folder(tanim.get("id")).get_definition() or {}
        baglanti, tur = baglanti or (tam.get("params") or {}).get("connection"), tur or tam.get("type")
    return baglanti, tur


def _kayit_klasoru_kimligi():
    """AMP_KAYITLAR'in kimligi. Klasor projede YOKSA OLUSTURUR (elle is yok): onceki klasorle (PROJE_HAFIZASI) ayni
    baglantida ve ayni turde; o da yoksa projedeki baska bir klasorunkiyle, hic klasor yoksa Dataiku'nun varsayilan
    yerinde. Klasor listesi alinamazsa bilinen kimlik (yoksa None: klasor adiyla acilir). Olusturulamazsa DuzenHatasi.

    ELLE SILINEN KLASOR: kimlik KLASOR_DENETIM_SN araligiyla yeniden dogrulanir. Klasor silinmisse (ya da silinip
    yeniden acilmissa) yenisi olusturulur ve eski klasordeki kayitlar bastan aktarilir; backend'i yeniden baslatmak
    gerekmez."""
    if _KAYIT_KIMLIK[0] and time.time() - _KAYIT_KIMLIK[1] < KLASOR_DENETIM_SN:
        return _KAYIT_KIMLIK[0]
    with _KLASOR_KILIT:
        if _KAYIT_KIMLIK[0] and time.time() - _KAYIT_KIMLIK[1] < KLASOR_DENETIM_SN:
            return _KAYIT_KIMLIK[0]
        try:
            proje = dataiku.api_client().get_default_project()
            tanimlar = _klasor_tanimlari(proje)
        except Exception:       # pylint: disable=broad-except
            return _KAYIT_KIMLIK[0]
        kimlik = next((f.get("id") for f in tanimlar if f.get("name") == HAFIZA_FOLDER and f.get("id")), None)
        if _KAYIT_KIMLIK[0] and kimlik != _KAYIT_KIMLIK[0]:
            _KAYIT_KIMLIK[0] = None
            hafiza_duzeni.sifirla()         # bilinen klasor artik yok: yeni klasor bastan hazirlanir (aktarim yinelenir)
        if not kimlik:
            ornek = next((f for f in tanimlar if f.get("name") == ESKI_HAFIZA_FOLDER), None) or (tanimlar[0] if tanimlar else None)
            yer = {}
            if ornek:
                try:
                    baglanti, tur = _klasor_yeri(proje, ornek)
                    if baglanti and tur:
                        yer = {"folder_type": tur, "connection_name": baglanti}
                except Exception:           # pylint: disable=broad-except
                    yer = {}
            try:
                kimlik = proje.create_managed_folder(HAFIZA_FOLDER, **yer).id
            except Exception as e:          # pylint: disable=broad-except
                raise hafiza_duzeni.DuzenHatasi(
                    "%s klasörü projede yok ve oluşturulamadı (%s; istenen yer: %s). Dataiku'da Flow ekranından bu "
                    "adla boş bir klasör (Folder) açıp sayfayı yenileyin."
                    % (HAFIZA_FOLDER, hafiza_duzeni.hata_ozeti(e), ("%s / %s" % (yer.get("connection_name"), yer.get("folder_type"))) if yer else "varsayılan"))
        _KAYIT_KIMLIK[0], _KAYIT_KIMLIK[1] = kimlik, time.time()
        return kimlik


def _eski_klasor():
    """Onceki kayit klasoru (yalniz okunur); projede boyle bir klasor yoksa None."""
    try:
        adlar = {f.get("name") for f in _klasor_tanimlari(dataiku.api_client().get_default_project())}
    except Exception:           # pylint: disable=broad-except
        adlar = None            # liste alinamadi: klasor varmis gibi acilir (yoksa okurken hata verir)
    if adlar is not None and ESKI_HAFIZA_FOLDER not in adlar:
        return None
    return dataiku.Folder(ESKI_HAFIZA_FOLDER)


def _folder():
    ham = dataiku.Folder(_kayit_klasoru_kimligi() or HAFIZA_FOLDER)     # klasor yoksa olusturulur
    hafiza_duzeni.hazirla(ham, _eski_klasor)        # ilk kullanimda eski klasordeki kayitlar aktarilir (bir kez)
    return KorunanKlasor(ham)


def hafiza_goster(yol):
    """Ekranda gosterilecek tam yol: AMP_KAYITLAR/calismalar/calisma_07__.../... (yol cozulemezse verilen yol)."""
    try:
        return HAFIZA_FOLDER + _folder().fiziksel(yol)
    except Exception:           # pylint: disable=broad-except
        return HAFIZA_FOLDER + (yol if str(yol).startswith("/") else "/" + str(yol))


def _yol(oturum_id):
    """Kayit dosyasi. Calismalar (v1, v2 ...) kendi klasorunde:
    /v3/calisma.json. Eski kayitlar kokte: /oturum_<anahtar>.json."""
    temiz = re.sub(r"[^A-Za-z0-9_-]", "", str(oturum_id))
    if re.match(r"^v\d{1,6}$", temiz):
        return "/%s/calisma.json" % temiz
    return "/oturum_%s.json" % temiz

def yeni_durum():
    return {
        "i": 0, "bekleyen": "girdi",
        "mod": None,                 # "A" | "B" | "C" | "D"
        # Mod harflerinin hangi duzene gore yazildigi (bkz. MOD_GOCU).
        "_mod_surumu": MOD_SURUMU,
        # Adim listesinin hangi duzene gore sayildigi (bkz. _sira_goc).
        "_sira_surumu": SIRA_SURUMU,
        "ham_tablolar": [],          # Mod B ve D
        "kaynak_sozlukler": {},      # Mod B: {kaynak tablo: sozluk}
        "birlestirme": {},           # plan + ozet
        "sozluk_uretim": {},         # ozet
        "veri_seti": None, "sozluk": None,
        "sozluk_yedek": None,        # dataset yazilamazsa CSV yedeginin yolu
        # Train'den ogrenilen donusum parametreleri (winsor sinirlari,
        # rank izgarasi). Uretim koduna gomulur; tekrarlanabilirlik icin.
        "ogrenilen_donusum": {},
        # Model tipi (Kolon Rolleri'nin ilk secimi) rollerin ustunde.
        "problem": "", "meta": {}, "bolme": {},
        # HAZIRLIK sekmesinin veri sozlesmesi. Liste bos baslar ve panel
        # "henuz donusum tanimlanmadi" der. Sekme bos bir kutu olarak
        # degil, dolmayi bekleyen bir kart olarak gorunsun diye anahtar
        # bastan duruyor.
        "hazirlik": {"adimlar": []},
        "haric_kolonlar": [],
        "profil": {}, "sfa": {}, "stabilite": {},
        "baz": {},
        "plan": [], "hipotez": [],
        "uretilen": [], "kod_bloklari": [],
        "kalite": {}, "secim": {}, "secim_tablo": [],
        "model": {}, "katalog": {},
        "_secenekler": [],
        "_secim_alani": None,
        # --- webapp backend'inin kullandigi alanlar -----------------------
        "_oturum_id": None,
        "_tur_no": 0,
        "_son_cevap": None,
        "_gecmis": [],
    }

def _json_uygun(deger, yol="durum"):
    """Durumu JSON'a yazmadan ONCE tip normalizasyonu.

    numpy sayilari Python sayisina, NaN/NaT None'a, Timestamp ISO metne
    cevrilir. Bilinmeyen tipte SESSIZCE str()'e dusulmez - acik hata verilir."""
    if deger is None:
        return None
    if isinstance(deger, (bool, np.bool_)):
        return bool(deger)
    if isinstance(deger, str):
        return deger
    if isinstance(deger, (int, np.integer)):
        return int(deger)
    if isinstance(deger, (float, np.floating)):
        d = float(deger)
        return None if (math.isnan(d) or math.isinf(d)) else d
    if isinstance(deger, (datetime.datetime, datetime.date, datetime.time)):
        return deger.isoformat()
    if isinstance(deger, pd.Timestamp):
        return None if pd.isna(deger) else deger.isoformat()
    if isinstance(deger, datetime.timedelta):
        return deger.total_seconds()
    if deger is pd.NaT:
        return None
    if isinstance(deger, np.ndarray):
        return [_json_uygun(x, "%s[]" % yol) for x in deger.tolist()]
    if isinstance(deger, pd.Series):
        return [_json_uygun(x, "%s[]" % yol) for x in deger.tolist()]
    if isinstance(deger, dict):
        return {str(k): _json_uygun(v, "%s.%s" % (yol, k))
                for k, v in deger.items()}
    if isinstance(deger, (list, tuple, set, frozenset)):
        dizi = sorted(deger, key=str) if isinstance(deger, (set, frozenset)) \
            else list(deger)
        return [_json_uygun(x, "%s[%d]" % (yol, i)) for i, x in enumerate(dizi)]
    raise TypeError("Durum JSON'a cevrilemedi: %s -> %s tipi desteklenmiyor "
                    "(deger: %.80r)" % (yol, type(deger).__name__, deger))

# ---------------------------------------------------------------------------
# MOD GOCU
# ---------------------------------------------------------------------------
# Eski kayitlardaki B/C mod harfleri okunurken C/D'ye cevrilir. Kayitta
# "_mod_surumu" yoksa eski duzendir.
MOD_SURUMU = 2
MOD_GOCU = {"B": "C", "C": "D"}


def _mod_goc(durum):
    if durum.get("_mod_surumu", 1) >= MOD_SURUMU:
        return durum
    for alan in ("mod", "_onceki_mod", "_mod_onay"):
        if durum.get(alan) in MOD_GOCU:
            durum[alan] = MOD_GOCU[durum[alan]]
    # Baslangic seciminde bekleyen eski uc kart: yenileri gosterilsin.
    if _eski_mod_kartlari(durum.get("_secenekler")):
        durum["_secenekler"] = [dict(x) for x in MOD_SECENEKLERI]
    # Sohbet gecmisinde cizilen eski kartlar ve isaretli secim: eski
    # calisma acilinca "B" isaretli gorunup yeni B'yi anlatmasin.
    for kayit in durum.get("_gecmis") or []:
        ekran = kayit.get("ekran") if isinstance(kayit, dict) else None
        if not isinstance(ekran, dict) or \
                not _eski_mod_kartlari(ekran.get("secenekler")):
            continue
        ekran["secenekler"] = [dict(x) for x in MOD_SECENEKLERI]
        if ekran.get("secili") in MOD_GOCU:
            ekran["secili"] = MOD_GOCU[ekran["secili"]]
    durum["_mod_surumu"] = MOD_SURUMU
    return durum


# Eski kayitlarda adim konumu (durum["i"]) kaydin surumundeki adim
# listesine gore bir SAYIDIR; okunurken surum surum guncel siraya
# kaydirilir (bkz. _sira_goc, _faz_sirasi_goc).
SIRA_SURUMU = 17
# surum -> (eklenen adim sayisi (cikan adimda -1), {mod: eklenen adimdan
# ONCEKI adimin yeri ya da cikan adimin yeri})
_SIRA_GOCLERI = {
    2: (1, {"A": 3, "B": 5}),
    3: (2, {"A": 3, "B": 5}),
    4: (1, {"A": 4, "B": 6}),
    5: (1, {"A": 3, "B": 5}),
    6: (-1, {"A": 4, "B": 6}),
    7: (-1, {"A": 7, "B": 9}),
    8: (-1, {"A": 5, "B": 7}),
    9: (1, {"A": 3, "B": 5}),
    10: (1, {"A": 3, "B": 5}),
    11: (1, {"A": 5, "B": 7}),
    13: (1, {"A": 3, "B": 5}),
    14: (1, {"A": 1}),
    # Kisaltma Sozlugu cikti, Ad Parcalari girdi (Dönem Bilgisi'nden sonra,
    # Kolon Kartlari'ndan once): adim sayisi ayni.
    15: (0, {}),
    # 02.1 ikiye ayrildi: Kontrol Ayarlari (yeni) Veri Profili'nden ONCE
    # girdi. "Yer" eski Veri Profili'nin konumudur: o adimda duran calisma
    # yeni Kontrol Ayarlari'nda kalir (ayni sayi), sonrakiler bir kayar.
    16: (1, {"A": 13, "B": 14, "C": 6, "D": 7}),
    # «Kaynak Tablolar Mevcut»te Kaynak Sozlukleri ve Birlestirme Plani ADIMLARI KALKTI: tablolar,
    # sozlukler ve baz tablonun kurulmasi tek adimda, Kaynak Tablolar sayfasinda. O iki adimdan
    # sonraki adimda duran calisma iki geri kayar (baz tablosu zaten kurulmustur).
    17: (-2, {"B": 1}),
}
# Faz 01 DISINA eklenen adimlar (surum 12 gocundeki Faz 01 sayimina girmez).
_FAZ01_DISI_GOCLER = (16,)
# surum -> {mod: (ilk, son)}: bu surumden onceki sirada [ilk, son]
# araligindaki adimda duran calisma "ilk" adimda yeniden acilir.
_YENIDEN_ACILAN = {
    8: {"A": (4, 6), "B": (6, 8)},
    # Eski Aciklama Duzenleme / Kisaltma Sozlugu / Yeni Kolon Adlari'nda
    # duran calisma Ad Parcalari'nda yeniden acilir.
    15: {"A": (8, 10), "B": (9, 11)},
    # Eski 02.1'de (esik formu ya da karar karti) duran calisma yeni
    # 02.1.1 Kontrol Ayarlari'nda yeniden acilir; esikler ve kararlar durur.
    16: {"A": (13, 13), "B": (14, 14), "C": (6, 6), "D": (7, 7)},
    # Eski Kaynak Tablolar / Kaynak Sozlukleri / Birlestirme Plani'nda duran calisma Kaynak Tablolar
    # sayfasinda yeniden acilir.
    17: {"B": (1, 3)},
}
# Yeniden acilan calismada eski kararlar temizlenir.
_YENIDEN_ACILAN_ALANLAR = {
    8: ("kisaltma_birlesik", "kisaltma_sayi_ayir", "_kolon_ad_imza",
        "kisaltma_kararlari", "kisaltma_esleme", "_kolon_ad_karari"),
    15: ("kisaltma_sozluk", "kisaltma_yeni", "kisaltma_kararlari", "kisaltma_esleme",
         "kisaltma_turleri", "kisaltma_kalip", "_kisaltma_imza", "kolon_yeni_ad",
         "_kolon_ad_karari"),
}


# Surum 12 gocu: eski sirada SFA ile Aday Degisken Seti arasindaki bir
# adimda duran calisma Kural Tabanli Degisken Uretimi'nde YENIDEN ACILIR ve
# asagidaki alanlar temizlenir. Faz 05'teki calisma oldugu gibi kalir.
_FAZ_SIRASI_TEMIZLENEN = ("sfa", "stabilite", "baz", "plan", "hipotez", "uretilen",
                          "uretilen_kaynak", "kod_bloklari", "kalite", "secim",
                          "secim_tablo", "_kesif_ad_elenen", "_dusurulecek")


def _faz_sirasi_goc(durum, i):
    """Surum 12 gocu. Doner: yeni konum."""
    if i is None:
        return i
    try:
        from fe_agent.akis_kayit import FAZ01_ADIMLARI
    except Exception:
        return i
    faz01 = FAZ01_ADIMLARI.get(durum.get("mod"))
    if not faz01:
        return i
    # Veri Profili'nin surum 12 sirasindaki yeri: sonraki surumlerde Faz
    # 01'e eklenen adimlar dusulur.
    profil = len(faz01) - sum(adet for h, (adet, yer) in _SIRA_GOCLERI.items()
                              if h > 12 and h not in _FAZ01_DISI_GOCLER
                              and durum.get("mod") in yer)
    # Eski sira: profil, sfa, stabilite, baz, kural, kesif, kalite, secim
    if profil + 1 <= i <= profil + 7:
        i = profil + 1                        # yeni sirada kural
        durum["_goc_yeniden_gir"] = True
        for alan in _FAZ_SIRASI_TEMIZLENEN:
            durum.pop(alan, None)
        ogr = durum.get("ogrenilen_donusum")
        if isinstance(ogr, dict):
            ogr.pop("kural", None)
        p = durum.get("profil")
        if isinstance(p, dict):
            p.pop("uretilen_teshis", None)
    return i


def _sira_goc(durum):
    surum = durum.get("_sira_surumu", 1)
    if surum >= SIRA_SURUMU:
        return durum
    try:
        i = int(durum.get("i"))
    except (TypeError, ValueError):
        i = None
    for hedef in range(int(surum) + 1, SIRA_SURUMU + 1):
        aralik = _YENIDEN_ACILAN.get(hedef, {}).get(durum.get("mod"))
        if aralik and i is not None and aralik[0] <= i <= aralik[1]:
            i = aralik[0]
            durum["_goc_yeniden_gir"] = True
            for alan in _YENIDEN_ACILAN_ALANLAR.get(hedef, ()):
                durum.pop(alan, None)
        adet, yerler = _SIRA_GOCLERI.get(hedef, (0, {}))
        yer = yerler.get(durum.get("mod"))
        if yer is not None and i is not None and i > yer:
            i += adet
        if hedef == 12:
            i = _faz_sirasi_goc(durum, i)
    if i is not None:
        durum["i"] = i
    durum["_sira_surumu"] = SIRA_SURUMU
    return durum


def _eski_mod_kartlari(secenekler):
    return (isinstance(secenekler, list) and len(secenekler) == 3 and all(
        isinstance(x, dict) and x.get("deger") in ("A", "B", "C")
        for x in secenekler))


def _model_tipi_ustte(temiz):
    """Kayitta model tipi rollerin (meta) hemen ustunde durur; tipi sonradan
    secilen eski calismalarda anahtar sona eklenmis olur."""
    if not isinstance(temiz, dict) or "meta" not in temiz:
        return temiz
    problem = temiz.get("problem", "")
    sirali = {}
    for k, v in temiz.items():
        if k == "problem":
            continue
        if k == "meta":
            sirali["problem"] = problem
        sirali[k] = v
    return sirali


def durum_kaydet(oturum_id, durum):
    temiz = _model_tipi_ustte(_json_uygun(durum))
    veri = json.dumps(temiz, ensure_ascii=False, indent=2,
                      allow_nan=False).encode("utf-8")
    _folder().upload_stream(_yol(oturum_id), veri)

def durum_var_mi(oturum_id):
    """Bu oturum icin kayitli bir dosya var mi? (webapp backend'i icin)"""
    yol = _yol(oturum_id)
    try:
        return yol in set(_folder().list_paths_in_partition())
    except Exception:
        pass
    try:
        with _folder().get_download_stream(yol):
            return True
    except Exception:
        return False

def durum_yukle(oturum_id):
    """Oturumu yukler.

    Dosya YOKSA yeni_durum() doner. Dosya var ama okunamiyorsa
    DurumOkunamadi atar - bozuk kayit sessizce yutulmaz. Cagiran tarafin
    istisna yakalamak istemedigi yerlerde durum_yukle_guvenli() var.
    """
    yol = _yol(oturum_id)
    klasor = _folder()          # kayit klasoru hazir degilse HATA: bos durumla devam edilip kaydin ustune yazilmaz
    try:
        akis = klasor.get_download_stream(yol)
    except Exception:
        # Dosya yok (ya da klasore hic yazilmamis): temiz baslangic.
        durum = yeni_durum()
        durum["_oturum_id"] = oturum_id
        return durum

    try:
        with akis as s:
            ham = s.read()
        durum = json.loads(ham.decode("utf-8"))
    except Exception as e:
        raise DurumOkunamadi(
            "Oturum kaydı okunamadı (%s): %s. Dosya bozuk ya da yarım "
            "yazılmış olabilir." % (yol, str(e)[:160]))

    if not isinstance(durum, dict):
        raise DurumOkunamadi("Oturum kaydı beklenen biçimde değil (%s)." % yol)

    durum["_oturum_id"] = oturum_id
    return _sira_goc(_mod_goc(durum))

def durum_yukle_guvenli(oturum_id):
    """(durum, hata) doner. Bozuk kayitta hata metni dolu gelir ve durum
    yeni_durum()'dur; cagiran kullaniciyi uyarabilir."""
    try:
        return durum_yukle(oturum_id), None
    except DurumOkunamadi as e:
        durum = yeni_durum()
        durum["_oturum_id"] = oturum_id
        return durum, str(e)

# ===========================================================================
# YARDIMCILAR
# ===========================================================================
# Ayni istek icinde ayni tablonun iki kez okunmasini engelleyen kucuk
# onbellek. OKUMA_LIMITI None oldugu icin her plan fonksiyonu tam tabloyu
# okuyor; onbelleksiz her "Geri Dön" tiklamasi Flask'i dakikalarca
# bloklar. Anahtar = (dataset adi, limit). Icerik degisebilecegi icin
# kisa omurludur ve yazma adimlarindan sonra onbellek_temizle() ile
# acikca bosaltilir.
#
# DIKKAT: _yaz() kendi dataset'ini otomatik gecersiz kilar. Bir modul
# dataiku.Dataset(...).write_with_schema() ile DOGRUDAN yaziyorsa
# onbellek_temizle(ad) cagirmali; aksi halde omur suresi dolana kadar
# eski icerik okunabilir.
_DF_ONBELLEK = {}
# OMUR INSAN HIZINA GORE.
#
# Kaynak tablo oturum boyunca DEGISMIYOR; platformun kendi yazmalari
# zaten onbellek_temizle(ad) ile kaydi dusuruyor. Disaridan degisirse
# en fazla bu sure kadar eski icerik okunur - "Yeni Çalışma" ya da
# sayfa yenileme yeni bir sureci baslatiyor.
ONBELLEK_OMRU_SN = 900.0
# KAPASITE: 1.042 kolonluk bir tablo onlarca MB tutar. Alti kayit bu
# akisi rahat karsilar (veri seti, sozluk, AMP ciktisi ve birkac sema
# okumasi); dolunca EN ESKI kayit duser - hepsi birden degil.
ONBELLEK_KAPASITE = 6

def onbellek_temizle(ad=None):
    """Onbellegi bosaltir. ad verilirse yalnizca o dataset'in kayitlari
    silinir. 'uygula' adimlarindan sonra cagrilmali."""
    if ad is None:
        _DF_ONBELLEK.clear()
        return
    for anahtar in [k for k in _DF_ONBELLEK if k[0] == str(ad)]:
        _DF_ONBELLEK.pop(anahtar, None)

def _df_oku(ad, limit=-1, onbellek=True):
    if limit == -1:
        limit = OKUMA_LIMITI
    # "/<calisma>/MODELLEME_BAZ.parquet" gibi yol: Flow'da veri seti degil,
    # calismanin klasorundeki Parquet (Mod B/D birlestirme ciktisi).
    if str(ad or "").startswith("/"):
        return _dosya_oku(ad, limit)
    anahtar = (str(ad), limit)

    if onbellek:
        kayit = _DF_ONBELLEK.get(anahtar)
        if kayit is not None:
            zaman, df = kayit
            if (time.time() - zaman) <= ONBELLEK_OMRU_SN:
                return df.copy()
            _DF_ONBELLEK.pop(anahtar, None)

    ds = dataiku.Dataset(ad)
    df = ds.get_dataframe() if limit is None else ds.get_dataframe(limit=limit)

    if onbellek:
        # EN ESKIYI DUSUR, hepsini degil: gercek bir Dataiku tablosunu
        # yeniden okumak adim basina onlarca saniye surer.
        while len(_DF_ONBELLEK) >= ONBELLEK_KAPASITE:
            en_eski = min(_DF_ONBELLEK, key=lambda k: _DF_ONBELLEK[k][0])
            _DF_ONBELLEK.pop(en_eski, None)
        _DF_ONBELLEK[anahtar] = (time.time(), df)
        return df.copy()
    return df

def modelleme_kaynagi(durum):
    """Modelleme tablosunun O ANKI kaynagi: (dataset_adi, amp_mi).

    Sozluk teyidi KAYDEDILDIKTEN sonra kaynak AMP_VERISETI'dir; oncesinde
    kullanicinin sectigi tablodur.

    NEDEN AMP
      Teyitten sonra ortada kaydedilmis, adi olan, kullanici tarafindan da
      cekilebilen bir tablo var; sonraki fazlarin bundan baska bir seyi
      okumasi "ekranda gordugum tablo ile modelin okudugu tablo ayni mi"
      sorusunu acik birakirdi.

      Ek faydasi: AMP_VERISETI tip donusumleri ISLENMIS halde duruyor,
      yani sonraki her okumada donusumu yeniden uygulamak gerekmiyor.

    TEK KAYNAK. AMP varsa HER ZAMAN o okunur; kaynak tabloya geri donulmez. AMP calismaya
    ozeldir: pandas yolunda calisma klasorunde Parquet, Spark yolunda
    calismaya ozel veri seti (AMP_VERISETI_V8). Teyit oncesine donulurse
    AMP silinir ve adimlar oradan yeniden yapilir (bkz.
    akis_faz01.amp_gecersiz_kil).

    ESKI CALISMA: AMP'si ORTAK "AMP_VERISETI" veri setinde duran calisma,
    veri seti baska bir calisma tarafindan ezildiyse sessizce kaynak
    tabloya donmez; adim durur ve teyidin yeniden kaydedilmesi istenir."""
    durum = durum or {}
    kayit = (durum.get("amp_cikti") or {}).get("veri") or {}
    if kayit.get("dosya"):
        return str(kayit["dosya"]), True
    amp = kayit.get("dataset")
    if amp:
        if str(amp) == AMP_VERI_ADI and not sahibi_mi(amp, durum):
            raise AdimHatasi(
                "Bu çalışmanın AMP_VERISETI'si eski ortak veri setinde duruyor "
                "ve başka bir çalışma tarafından değiştirilmiş. %s "
                "adımına dönüp kaydedin; AMP_VERISETI bu çalışmanın "
                "kendi klasörüne yeniden yazılır." % akis_atif.adim("teyit", durum))
        return str(amp), True
    # TEYIT ONCESI: secim aninda alinan birebir kopya (AMP_VERISETI_HAM).
    # Kullanicinin tablosu secimden sonra okunmaz; tip donusumleri henuz
    # yazilmadigi icin okumada uygulanir (amp_mi=False).
    from fe_agent import amp as amp_mod       # gec import: dongu olmasin
    ham = amp_mod.amp_ham_kaynagi(durum)
    if ham:
        return str(ham), False
    return durum.get("veri_seti"), False


def _calisma_kimligi(durum):
    return re.sub(r"[^A-Za-z0-9_-]", "", str((durum or {}).get("_oturum_id") or ""))


# Kayit ayni istek icinde defalarca okunuyor (her modelleme_df cagrisi);
# kisa omurlu onbellek. Yazan taraf onbellegi kendisi gunceller.
_SAHIP_ONBELLEK = {"zaman": 0.0, "deger": {}}
SAHIP_OMUR_SN = 10


def _sahipler_oku(taze=False):
    if not taze and time.time() - _SAHIP_ONBELLEK["zaman"] < SAHIP_OMUR_SN:
        return _SAHIP_ONBELLEK["deger"]
    try:
        with _folder().get_download_stream(SAHIP_DOSYA) as s:
            deger = json.loads(s.read().decode("utf-8"))
        if not isinstance(deger, dict):
            deger = {}
    except Exception:
        deger = {}
    _SAHIP_ONBELLEK.update(zaman=time.time(), deger=deger)
    return deger


def sahip_yaz(ad, durum):
    """ad veri setine SON yazan calisma bu. Doner: yazilabildi mi.

    Yazilamazsa zarar yok: sahibi_mi False doner ve calisma kendi
    klasorundeki kopyayi okur."""
    kayit = dict(_sahipler_oku(taze=True))
    kayit[str(ad)] = _calisma_kimligi(durum)
    tamam = metin_yaz(SAHIP_DOSYA, json.dumps(kayit, ensure_ascii=False))
    _SAHIP_ONBELLEK.update(zaman=time.time(), deger=kayit if tamam else {})
    return tamam


def sahibi_mi(ad, durum):
    """ad veri seti su an BU calismanin kaydini mi tasiyor?

    Kayit okunamazsa HAYIR: yanlis calismanin tablosunu okumaktansa
    calismanin kendi kopyasina donmek her zaman dogru sonucu verir."""
    kimlik = _calisma_kimligi(durum)
    return bool(kimlik) and _sahipler_oku().get(str(ad)) == kimlik


def sahiplikleri_birak(oturum_id):
    """Silinen calismanin ortak veri seti sahipliklerini kaldirir.

    Silinen numara yeniden veriliyor (backend._yeni_calisma_id). Kayit
    silinmezse yeni "v1", eski v1'in yazdigi ortak veri setini KENDI
    kaydi sanip onun yerine okuyabilirdi. Doner: yazilabildi mi."""
    kimlik = re.sub(r"[^A-Za-z0-9_-]", "", str(oturum_id or ""))
    if not kimlik:
        return True
    kayit = dict(_sahipler_oku(taze=True))
    kalan = {k: v for k, v in kayit.items() if v != kimlik}
    if len(kalan) == len(kayit):
        return True
    tamam = metin_yaz(SAHIP_DOSYA, json.dumps(kalan, ensure_ascii=False))
    _SAHIP_ONBELLEK.update(zaman=time.time(), deger=kalan if tamam else {})
    return tamam


def amp_sahibi_yaz(durum):
    """AMP_VERISETI'ni bu calismanin yazdigini kaydeder."""
    return sahip_yaz(AMP_VERI_ADI, durum)


def dataset_yaz(ad, tablo):
    """Yalniz dataset'e yazar (yedege DUSMEZ). Doner: yazildi mi."""
    try:
        dataiku.Dataset(ad).write_with_schema(tablo)
        onbellek_temizle(ad)
        return True
    except Exception:
        return False


def dosya_yaz(yol, tablo):
    """PROJE_HAFIZASI icine PARQUET (bkz. tablo_io; yol ".csv" verilse de).
    Doner: yazilan GERCEK yol ya da None."""
    try:
        gercek = tablo_io.klasore_yaz(_folder(), yol, tablo)
    except Exception:
        return None
    for y in tablo_io.aday_yollar(yol):
        _DF_ONBELLEK.pop((str(y), None), None)
    return gercek


def _dosya_oku(yol, limit=None):
    """PROJE_HAFIZASI'ndaki tabloyu okur (Parquet, eski calismada CSV);
    _df_oku ile ayni onbellek."""
    anahtar = (str(yol), limit)
    kayit = _DF_ONBELLEK.get(anahtar)
    if kayit is not None and time.time() - kayit[0] <= ONBELLEK_OMRU_SN:
        return kayit[1].copy()
    df = tablo_io.klasorden_oku(_folder(), yol, limit)
    _DF_ONBELLEK[anahtar] = (time.time(), df)
    return df.copy()


def _calisma_kopyasi(durum, ad):
    """Birlestirme sonucu baska bir calismanin kaydiyla EZILDIYSE, bu
    calismanin klasorundeki kopyanin yolu; aksi halde None."""
    b = (durum or {}).get("birlestirme") or {}
    if not b.get("dosya") or ad != b.get("dataset"):
        return None
    return None if sahibi_mi(ad, durum) else b["dosya"]


def modelleme_df(durum, limit=-1, kaynak=False):
    """Modelleme tablosunu, SOZLUK TEYIDINDE SECILEN TIP DONUSUMLERI
    uygulanmis halde okur.

    kaynak=True: AMP_VERISETI yazilmis olsa bile TEYIT ONCESI tabloyu
    (AMP_VERISETI_HAM; eski calismada kullanicinin tablosu) okur.

    NEDEN OKUMADA, YAZMADA DEGIL
      Mod A ve B'de `durum["veri_seti"]` kullanicinin KENDI tablosudur ve
      platformun degismez kurali onu yazmamak. Okuma tarafinda
      uygulaninca butun modlar ve bolme yollari ayni tipi gorur ve tek
      bir hucre yazilmaz.

    Donusum secilmemisse ek maliyet YOK: _df_oku'nun donen tablosu
    oldugu gibi geri verilir."""
    if kaynak:
        from fe_agent import amp as amp_mod   # gec import: dongu olmasin
        ad, amp_mi = (amp_mod.amp_ham_kaynagi(durum)
                      or (durum or {}).get("veri_seti")), False
    else:
        ad, amp_mi = modelleme_kaynagi(durum)
    kopya = None if amp_mi else _calisma_kopyasi(durum, ad)
    if kopya:
        df = _dosya_oku(kopya, None if limit == -1 else limit)
    elif amp_mi and str(ad).startswith("/"):
        df = _dosya_oku(ad, None if limit == -1 else limit)
    else:
        df = _df_oku(ad, limit=limit)
    # AMP_VERISETI donusumleri ZATEN ISLENMIS halde tasiyor; ikinci kez
    # uygulamak (tarih -> tarih gibi) degerleri bozardi.
    if amp_mi:
        return df
    donusumler = (durum or {}).get("tip_donusum")
    if not donusumler:
        return df
    from fe_agent import tip_donusum      # gec import: dongu olmasin
    yeni, _uygulanan, _atlanan = tip_donusum.uygula(df, donusumler)
    # Cevrilemeyen kolon KAYNAK TIPIYLE kaliyor (tip_donusum.uygula).
    # Bu noktada kullaniciya hata gosterilecek bir yuzey yok; teyit
    # adimi zaten hepsini tam veriyle dogrulamisti ve bolme adimi
    # atlananlari acikca yaziyor.
    return yeni


def _dataset_var_mi(ad):
    """Dataset AKISTA TANIMLI mi? (icinde veri olup olmadigini SOYLEMEZ.)

    Dikkat: Dataiku'da get_config(), flow'da tanimli ama hic yazilmamis
    bir dataset icin de basariyla doner. "Okuyabilir miyim" sorusunun
    cevabi icin _dataset_okunur_mu() kullanin.
    """
    if not ad:
        return False
    try:
        dataiku.Dataset(ad).get_config()
        return True
    except Exception:
        return False


def _dataset_okunur_mu(ad):
    """Dataset GERCEKTEN okunabiliyor ve en az bir satir iceriyor mu?

    Degisken uretimi hic calismazsa _ENRICHED yazilmaz ama flow'da tanimli
    kalabilir; _dataset_var_mi True doner ve okuma aninda adim coker.
    Bu kontrol tek satirlik bir okuma denemesi yapar.
    """
    if not ad:
        return False
    try:
        df = _df_oku(ad, limit=1, onbellek=False)
        return df is not None and len(df.columns) > 0
    except Exception:
        return False

def _sayi(n):
    try:
        return "{:,}".format(int(n)).replace(",", ".")
    except Exception:
        return str(n)

def _ond(x, b=1):
    if x is None:
        return "-"
    try:
        return ("%.*f" % (b, x)).replace(".", ",")
    except Exception:
        return str(x)

def _liste(baslik, satirlar, en_fazla=12):
    if not satirlar:
        return baslik + "\n  (yok)"
    g = "\n".join("  • %s" % s for s in satirlar[:en_fazla])
    if len(satirlar) > en_fazla:
        g += "\n  ve %d tane daha" % (len(satirlar) - en_fazla)
    return baslik + "\n" + g

def _kisa_ad(tam_ad):
    """PROJE.DATASET -> DATASET. Yalin adlar degismeden doner."""
    return tam_ad.rsplit(".", 1)[-1]

def _ad_haritasi(tam_adlar):
    """LLM'e kisa ad gonderip donen plani tam ada cevirebilmek icin
    iki yonlu harita. Iki projede ayni dataset adi varsa kisa ad
    cakisir; o durumda cakisanlar tam adiyla gonderilir."""
    sayac = {}
    for t in tam_adlar:
        k = _kisa_ad(t)
        sayac[k] = sayac.get(k, 0) + 1

    kisa_to_tam, tam_to_kisa = {}, {}
    for t in tam_adlar:
        k = _kisa_ad(t)
        gosterilecek = t if sayac[k] > 1 else k   # cakisma varsa tam ad
        kisa_to_tam[gosterilecek] = t
        tam_to_kisa[t] = gosterilecek
    return kisa_to_tam, tam_to_kisa

def _plan_adlari_cevir(plan, harita):
    """Plandaki tablo adlarini haritaya gore degistirir.
    LLM'in bazen onek atmasina karsi son care olarak kisa ad eslemesi
    de denenir."""
    def cevir(ad):
        if ad in harita:
            return harita[ad]
        # LLM oneki dusurmus olabilir: kisa ada gore ara
        for anahtar, deger in harita.items():
            if _kisa_ad(anahtar) == _kisa_ad(str(ad)):
                return deger
        return ad

    ana = plan.get("ana_tablo") or {}
    if ana.get("ad"):
        ana["ad"] = cevir(ana["ad"])

    for k in (plan.get("kaynaklar") or []):
        if isinstance(k, dict) and k.get("ad"):
            k["ad"] = cevir(k["ad"])
    return plan

def _secim_ayikla(mesaj, adet):
    numaralar = [int(n) for n in SECIM_KALIP.findall(mesaj or "")]
    gecerli = sorted({n - 1 for n in numaralar if 1 <= n <= adet})
    return gecerli or None

def _yaz(dataset_adi, tablo, yedek_dosya):
    try:
        dataiku.Dataset(dataset_adi).write_with_schema(tablo)
        onbellek_temizle(dataset_adi)
        return dataset_adi, None
    except Exception:
        # Yedek PARQUET (bkz. tablo_io); donen yol gercek dosya adidir.
        return None, tablo_io.klasore_yaz(_folder(), yedek_dosya, tablo)

def _nerede(yazildi, yedek):
    return ("%s veri setinde" % yazildi) if yazildi \
        else ("%s dosyasında" % hafiza_goster(yedek))


def metin_yaz(yol, metin):
    """PROJE_HAFIZASI icine duz metin dosyasi yazar. Doner: basarili mi.

    AMP klasorunun "SON" isaretcisi icin var: hangi calismanin en son
    oldugunu klasor adlarina bakmadan okuyabilmek icin. Hata YUTULUR -
    isaretci yazilamadi diye asil ciktinin kaydi bosa gitmemeli."""
    try:
        _folder().upload_stream(yol, str(metin).encode("utf-8"))
        return True
    except Exception:
        return False

def sozluk_oku(durum):
    """Sozlugu OKUR - once oturumun calisma kopyasindan.

    NEDEN KOPYA ONCE: analist kategori duzeltmesini calisma kopyasina
    yapiyor (bkz. sozluk_calisma.py). Okuma orijinale giderse kullanici
    az once yaptigi duzeltmeyi bir sonraki adimda goremez; iki farkli
    sozluk dolasmaya baslar. Kopya yoksa (henuz cikarilmadi ya da
    PROJE_HAFIZASI erisilemiyor) orijinale duSULUR - calisma durmaz.

    Ic import BILEREK: sozluk_calisma bu modulu import ediyor, tersi
    modul seviyesinde yazilirsa dongu olur."""
    from fe_agent import sozluk_calisma      # dongu kirmak icin gec import
    try:
        kopya = sozluk_calisma.calisma_df(durum)
    except Exception:
        kopya = None
    if kopya is not None:
        return kopya
    return sozluk_orijinal_oku(durum)


def cikarilan_kolonlar(durum):
    """01.2.3.1 Tanimsiz Kolonlar'da veri setinden cikarilan kolonlar.
    Karar verildigi anda veri onizlemesinden, sozluk tablosundan ve
    degisken listesinden duserler; AMP_VERISETI ve AMP_SOZLUK'e yazilmazlar
    (haric_kolonlar'dadirlar)."""
    k = (durum or {}).get("tanimsiz_karar")
    if not isinstance(k, dict):
        return set()
    return {str(a) for a, v in k.items() if v == "cikar"}


def secili_sozlukler(durum):
    """Kullanicinin 01.2.1'de sectigi sozluk dataset'leri, secim sirasiyla.
    Tek sozlukte [durum["sozluk"]]; birden fazlasinda durum["sozlukler"]
    (o zaman birlesik sozluk calisma klasorunde durur, durum["sozluk"]
    None ve durum["sozluk_yedek"] dolu)."""
    d = durum or {}
    if d.get("sozlukler"):
        return [str(x) for x in d["sozlukler"]]
    return [str(d["sozluk"])] if d.get("sozluk") else []


def sozluk_kimligi(durum):
    """Onbellek ve imza anahtari: hangi sozluk(ler) secildi. Tek sozlukte
    sozlugun adi (onceki kayitlarla ayni), birden fazlasinda "A + B"."""
    adlar = secili_sozlukler(durum)
    if len(adlar) > 1:
        return " + ".join(adlar)
    return (durum or {}).get("sozluk")


def sozluk_gorunen(durum):
    """Ekranda ve kayitlarda yazilan sozluk adi: "A + B", tek sozluk ya da
    platformun kurdugu sozlugun dosyasi."""
    adlar = secili_sozlukler(durum)
    if adlar:
        return " + ".join(adlar)
    return (durum or {}).get("sozluk_yedek")


def sozluk_orijinal_oku(durum):
    """Sozlugu dataset'ten ya da CSV yedeginden okur (KOPYAYA BAKMAZ).

    sozluk_uret_uygula() dataset yazamadiginda CSV yedegine dusuyor;
    o durumda durum["sozluk"] None, durum["sozluk_yedek"] dolu olur.
    Calisma kopyasi CIKARILIRKEN kaynak olarak bu yol kullanilir;
    baska her yer sozluk_oku()'dan gecmeli."""
    ad = durum.get("sozluk")
    if ad:
        return _df_oku(ad)
    yedek = durum.get("sozluk_yedek")
    if yedek:
        return tablo_io.klasorden_oku(_folder(), yedek)
    if durum.get("_sozluksuz"):
        # Sozluk SECILMEDI: bos sozluk tabani. Calisma kopyasi bundan
        # cikarilir ve veri setiyle esitlenirken her kolon aciklamasi bos
        # bir satir olarak eklenir; hepsi 01.2.3'te tanimlanir.
        return pd.DataFrame({"DEGISKEN": pd.Series(dtype=object),
                             "ACIKLAMA": pd.Series(dtype=object),
                             "KATEGORI": pd.Series(dtype=object)})
    raise AdimHatasi("Değişken sözlüğü bulunamadı; %s adımını "
                     "tamamlamanız gerekiyor." % akis_atif.adim("sozluk_uret", durum))

# ===========================================================================
# BOLME  -  LEAKAGE SINIRI
# ===========================================================================
# ===========================================================================
# KOLON OZETI  -  feature tablosunun tek kaynagi
# ---------------------------------------------------------------------------
# NEDEN VAR
#   VERİ & SÖZLÜK sekmesindeki feature tablosu veri setinin BUTUN
#   kolonlarini listeler ve her /analiz cagrisinda yeniden uretilir.
#   Tabloyu uretirken veri setini yeniden okumak 1.042 kolonluk bir
#   tabloda her mesajda dakikalar demek. Bu yuzden kolon basina kucuk
#   bir ozet, veri seti ZATEN OKUNURKEN (profil adimlarinda) bir kez
#   cikarilip durum'a yazilir.
#
# NEDEN BU KADAR AZ ALAN
#   Ozet oturum JSON'una giriyor ve her turda yeniden yaziliyor. Kolon
#   basina dort kucuk alan (~100 bayt) 1.042 kolonda ~100 KB eder;
#   dagilim, min/maks, ornek listesi eklemek dosyayi megabaytlara
#   tasirdi. Tekil sayisi burada YOK: nunique tam tarama ister, profil
#   adimi zaten hesapliyor, oradan tamamlaniyor.
#
# NEDEN ORNEK DEGER MASKELENIYOR
#   Ornek deger ekranda gorunur. Kisisel veri iceren kolonlarda gercek
#   deger gostermek, sozluk uretiminde LLM'e gondermemek icin verdigimiz
#   ugrasi bosa cikarir. sozluk.py'nin PII denetimi burada da calisir.
# ===========================================================================
# Ornek deger ve kisisel veri denetimi TAM KOLONLA yapilir (orneklem yok).
ORNEK_UZUNLUK = 40
ORNEK_MASKE = "•••"


def _ornek_metni(deger):
    metin = str(deger).strip()
    # KISALTMA YOK (üç nokta hiçbir yerde gösterilmez): örnek değer tam.
    return metin


def kolon_ozeti_cikar(df):
    """Kolon basina {ad, tip, null_oran, ornek}. Tekil sayisi YOK.

    Veri seti secildiginde, tablo zaten okunmusken cagrilir."""
    from fe_agent import sozluk as sozluk_mod    # PII denetimi tek yerde

    if df is None or not len(df.columns):
        return []

    try:
        null_oranlari = df.isna().mean()
    except Exception:
        null_oranlari = {}

    ozet = []
    for kol in df.columns:
        s = df[kol]
        if pd.api.types.is_numeric_dtype(s):
            tip = "sayısal"
        elif str(s.dtype).startswith("datetime"):
            tip = "tarih"
        else:
            tip = "kategorik"

        try:
            oran = float(null_oranlari[kol])
        except Exception:
            oran = None

        ornek = None
        try:
            # TAM KOLON. Kisisel veri
            # denetimi de butun degerlere bakar.
            dolu = s.dropna()
            if len(dolu):
                if (sozluk_mod._pii_ad_mi(kol)
                        or sozluk_mod._pii_deger_mi(dolu)):
                    ornek = ORNEK_MASKE
                else:
                    ornek = _ornek_metni(dolu.iloc[0])
        except Exception:
            ornek = None

        ozet.append({"ad": str(kol), "tip": tip,
                     "null_oran": None if oran is None else round(oran, 4),
                     "tekil": None, "ornek": ornek})
    return ozet


def kolon_ozeti_tamamla(profil, tablo, df=None):
    """Profil adiminin urettigi tablodan tekil sayisi ve null oranini isler.

    sfa.profil_cikar zaten her kolon icin UNIQUE ve NULL_RATIO
    hesapliyor; ikinci kez hesaplamak ayni taramayi tekrarlamak olur.

    Profilde olmayan kolonlar (target/id/donem ve surec disi birakilanlar)
    ozette kalir ama UNIQUE'leri hic olculmemis olur. df verilirse bu
    bosluk TAM TABLODAN kapatilir: kimligin kac tekil degeri oldugu
    "bu tablo musteri bazli mi, musteri-ay bazli mi" sorusunun
    cevabidir."""
    ozet = list((profil or {}).get("kolon_ozet") or [])
    if tablo is not None and len(tablo):
        try:
            kayit = {str(r["FEATURE"]): r for _, r in tablo.iterrows()}
        except Exception:
            kayit = {}
        for satir in ozet:
            r = kayit.get(satir.get("ad"))
            if r is None:
                continue
            try:
                satir["tekil"] = int(r["UNIQUE"])
            except Exception:
                pass
            try:
                satir["null_oran"] = round(float(r["NULL_RATIO"]), 4)
            except Exception:
                pass

    # Profilin disinda kalanlar: tek bir nunique() cagrisiyla, ayri bir
    # okuma yapmadan. Tablo zaten cagiranin elinde.
    if df is not None:
        eksik = [s["ad"] for s in ozet
                 if s.get("tekil") is None and s.get("ad") in df.columns]
        if eksik:
            try:
                tekiller = df[eksik].nunique(dropna=True)
                for satir in ozet:
                    if satir.get("ad") in tekiller.index:
                        satir["tekil"] = int(tekiller[satir["ad"]])
            except Exception:
                pass          # olculemezse bos kalir, adim durmaz
    return ozet


def _oran_kirp(deger, yedek=0.20):
    """Oran alanlarini guvenli araliga ceker.

    Durum JSON'dan okunuyor; elle duzeltilmis bir kayitta metin ya da 0
    gelebilir. %0 bir set hic satir birakmaz, %100 karsi tarafi bosaltir."""
    try:
        oran = float(deger)
    except (TypeError, ValueError):
        oran = float(yedek)
    if not (oran > 0):
        oran = float(yedek)
    return min(max(oran, 0.01), 0.90)


def _tam_sayi(deger, yedek, en_az):
    try:
        return max(int(deger), en_az)
    except (TypeError, ValueError):
        return yedek



def bolme_ayarlari(durum):
    """durum["bolme"]'yi varsayilanlariyla tamamlar; durumu DEGISTIRMEZ.

    Bolme IKI ASAMALIDIR ve EN FAZLA UC SET uretir:

      1) test nasil ayrilir  -> test_tanim
           "zamansal": son N donem test olur. OOT ile AYNI SEYDIR; ayrica
                       bir OOT seti ACILMAZ. Donem kolonu varsa varsayilan.
           "rastgele": test_oran kadar rastgele ayrilir.
      2) kalan train nasil kullanilir -> val_var x cv
           full train / train+val / full train+CV / train+val+CV

    OOT bir
    set degil, TESTIN TANIMIDIR.

    Eski oturum dosyalarinda bu alanlarin hicbiri yok. Eksik alan burada
    varsayilanina duser: eski oturum ne patlar ne de sessizce baska bir
    bolme uretir."""
    b = dict(durum.get("bolme") or {})
    m = durum.get("meta") or {}
    p = durum.get("profil") or {}

    a = dict(b)

    # test_tanim: eski "tur" alani birebir karsiligidir, gecis icin okunur.
    hazir_var = isinstance(durum.get("_hazir_bolme"), dict)
    ham = b.get("test_tanim") or b.get("tur")
    if ham not in ("rastgele", "zamansal", "hazir"):
        # Donem kolonu varsa zamansal test hem daha dogru hem Model Risk'in
        # bekledigi bicim; yoksa tek secenek rastgele.
        ham = "zamansal" if m.get("donem") else "rastgele"
    if ham == "zamansal" and not m.get("donem"):
        ham = "rastgele"
    if ham == "hazir" and not hazir_var:
        ham = "zamansal" if m.get("donem") else "rastgele"
    a["test_tanim"] = ham
    a["tur"] = ham                     # modul ici eski ad, ayni deger

    # BOLME BIRIMI KULLANICIYA SORULMUYOR: kimlik
    # kolonu tekil tanimlayicidir; donem varsa (kimlik, donem) tekildir.
    # Ayni kimligin birden fazla satiri OLABILIYORSA (donem kolonu var ya
    # da kimlik bazli tekrar olculdu) kayitlar kimlik bazinda bir arada
    # tutulur; aksi halde kimlik = satir, gruplamanin etkisi yok.
    kimlik = m.get("id")
    coklu_satir = bool(m.get("donem")) or bool(_tam_sayi(
        (p or {}).get("duplicate_kimlik"), 0, 0))
    a["birim"] = "kimlik" if (kimlik and coklu_satir) else "satir"

    if "katmanla" in b:
        a["katmanla"] = bool(b["katmanla"])
    else:
        # Surekli hedefte her farkli deger kendi katmani olur; katmanlarin
        # neredeyse tamami tek satirlik kalir ve test seti fiilen bosalir.
        # Bu yuzden katmanlama varsayilan olarak YALNIZCA binary hedefte
        # aciktir. Hedef tipi henuz olculmemisse (profil calismamis) hedef
        # tanimliysa katmanlanir.
        a["katmanla"] = bool(m.get("target")) and p.get("hedef_tip") != "surekli"

    # SEGMENT DAGILIMI AYRI KARAR.
    # Yalnizca hedef dagilimi korunurken ve segment kolonu varken anlamli.
    a["segment_katmanla"] = bool(b.get("segment_katmanla", True))

    a["val_var"] = bool(b.get("val_var", False))
    a["val_oran"] = _oran_kirp(b.get("val_oran"), 0.20)
    a["test_oran"] = _oran_kirp(b.get("test_oran"), 0.20)
    # TEST (OOS) PAYI NEYE GORE (yalniz rastgele bolmede): "toplam" pay
    # butun veriye gore (OOT %20, OOS %20 -> Train %60); "egitim" pay
    # Validasyon (OOT) disinda kalan egitim havuzuna gore (OOT %20, OOS
    # havuzun %20'si -> Train %64, OOS %16). Eski oturumda alan yok:
    # onceki davranis ("toplam") korunur. Zamansal bolmede OOS zaten
    # egitim donemlerinin icinden ayrilir.
    a["val_taban"] = b.get("val_taban") if b.get("val_taban") in VAL_TABANLARI else "toplam"

    a["cv"] = b.get("cv") if b.get("cv") in ("yok", "kfold", "zaman") \
        else "kfold"
    a["kat"] = min(_tam_sayi(b.get("kat"), 5, KAT_EN_AZ), KAT_EN_COK)

    # AYRI BIR OOT SETI YOK. Zamansal testte test zaten OOT'dur; rastgele
    # testte OOT diye bir sey yoktur. Alan yalnizca _oot_maske()'yi bos
    # dondurmek icin duruyor ve DISARIDAN AYARLANAMAZ.
    a["oot_var"] = False

    # Zamansal testte hangi donemler test olacak: son `adet` donem ya da
    # elle secilenler.
    t = b.get("oot_tanim") if isinstance(b.get("oot_tanim"), dict) else {}
    a["oot_tanim"] = {
        "tur": t.get("tur") if t.get("tur") in ("son_donem", "secili")
               else "son_donem",
        "deger": t.get("deger"),
        "adet": _tam_sayi(b.get("oot_adet", t.get("adet")), 1, 1),
    }
    a["oot_adet"] = a["oot_tanim"]["adet"]

    # Kullanicinin gordugu tek alan: kalan train nasil kullanilacak.
    a["train_kullanimi"] = _train_kullanimi(a)

    a["seed"] = _tam_sayi(b.get("seed"), 42, 0)

    # SEED STRATEJISI: tek bolme mi, farkli seed'lerle tekrar mi
    a["seed_tur"] = b.get("seed_tur") if b.get("seed_tur") in ("sabit", "coklu") \
        else "sabit"
    a["tekrar"] = min(_tam_sayi(b.get("tekrar"), 1, 1), TEKRAR_EN_COK)
    if a["seed_tur"] == "sabit":
        a["tekrar"] = 1
    elif a["tekrar"] < 2:
        # "Çoklu tekrar" secilip tekrar 1 kalirsa ayar hicbir sey
        # yapmiyor demektir; en az iki tekrar.
        a["tekrar"] = 2
    # COKLU TEKRARIN SEED'LERI. Kullanici listeyi kendisi verebilir
    # vermediyse ana seed'den turetilir: 42, 43, 44. Elle
    # verilen liste tekrar sayisini da belirler.
    liste = _seed_listesi(b.get("seedler")) if a["seed_tur"] == "coklu" else []
    if len(liste) >= 2:
        a["tekrar"] = min(len(liste), TEKRAR_EN_COK)
        a["seedler"] = liste[:a["tekrar"]]
    else:
        a["seedler"] = [a["seed"] + i for i in range(a["tekrar"])]

    # ZAMANSAL BOLMEDE BOSLUK (gap): egitim ile OOT/Test donemleri
    # arasinda modele HIC dahil edilmeyen donem sayisi. Performans
    # penceresi yuzunden iki tarafin ayni gozlemi paylasmasini engeller.
    a["gap"] = min(_tam_sayi(b.get("gap"), 0, 0), GAP_EN_COK)
    if a["test_tanim"] != "zamansal":
        a["gap"] = 0
    return a


# Kullanicinin dort secenegi <-> (val_var, cv) esleme. Panelde tek alan,
# kodda iki eksen: ikisini tek yerde eslemek, formun ve motorun ayri
# ayri yorumlamasini engelliyor.
TRAIN_KULLANIMI = {
    "full":    {"val_var": False, "cv": "yok"},
    "val":     {"val_var": True,  "cv": "yok"},
    "full_cv": {"val_var": False, "cv": "kfold"},
    "val_cv":  {"val_var": True,  "cv": "kfold"},
}
# Kisa etiketler TEK YERDEN: BOLME_SECENEK. Bu sozluk ondan turetilir,
# yoksa ayni secenegin iki ayri adi olurdu.
TRAIN_KULLANIMI_BASLIK = {}


# ===========================================================================
# BOLME SOZLUGU - ekranda gorunen her secenegin TURKCE adi ve aciklamasi
# ===========================================================================
# NEDEN ACIKLAMA DA VAR: bu alanlarin Turkce karsiliklari kurum ici
# konusma dilinde her zaman kullanilmiyor. Her seceneğin yaninda tek
# cumlelik bir aciklama duruyor ve aciklama, gerektiginde terimin
# sektorde yaygin karsiligini da soyluyor.
#
# TEK KAYNAK: hem sohbet karti hem sag panel hem de adim metinleri bu
# sozlukten okur; kullanici her yerde ayni adi gorur.
# ---------------------------------------------------------------------------
# EKRAN DILI: KISA ETIKET + KISA SATIR; UZUN ANLATIM DETAYDA
# ---------------------------------------------------------------------------
#   secenek altinda      -> EN FAZLA BIR KISA CUMLE
#   sektor karsiligi     -> "Detayları göster" icindeki TERIMLER listesi
BOLME_SECENEK = {
    "test_tanim": {
        "zamansal": ("Zamansal",
                     "Eski dönemler eğitim, yeni dönemler Validasyon (OOT)."),
        "rastgele": ("Rastgele",
                     "Kayıtlar rastgele ayrılır; Validasyon (OOT) seti de rastgele ayrılır."),
        "hazir":    ("Veri setindeki bölme",
                     "Tablodaki bölme kolonu olduğu gibi kullanılır."),
    },
    "train_kullanimi": {
        "full":    ("Sadece eğitim", "Kalan verinin tamamıyla eğitilir."),
        "val":     ("Eğitim + Test (OOS)", "Bir parça ayrı tutulur."),
        "full_cv": ("Sadece eğitim + çapraz doğrulama",
                    "Veri parçalara bölünüp sırayla sınanır."),
        "val_cv":  ("Eğitim + Test (OOS) + çapraz doğrulama",
                    "İkisi birden uygulanır."),
        "ozel":    ("Özel", "Hazır seçeneklerin dışında bir birleşim."),
    },
    "birim": {
        "satir":  ("Satır", "Her satır tek başına dağıtılır."),
        "kimlik": ("Kimlik", "Aynı müşterinin satırları aynı tarafta kalır."),
    },
    "cv": {
        "yok":   ("Yok", "Çapraz doğrulama yapılmaz."),
        "kfold": ("Stratified K-Fold", "Eşit parçalara bölünür."),
        "zaman": ("Zaman sıralı", "Parçalar dönem sırasına göre ayrılır."),
    },
    # Seed stratejisi: tek bolme mi, farkli seed'lerle tekrar mi.
    "seed_tur": {
        "sabit": ("Sabit bölme", "Tek seed; her çalıştırmada aynı bölme."),
        "coklu": ("Çoklu tekrar", "Farklı seed'lerle tekrarlanır."),
    },
    "oot_tur": {
        "son_donem": ("Son dönemler", ""),
        "secili":    ("Belirli dönem", ""),
    },
}

# Alan adlari: kisa ve ekranda okunmaya degecek kadar acik.
BOLME_ALAN_BASLIK = {
    "test_tanim":      "Ayrım Yöntemi",
    "oot_adet":        "Validasyon (OOT) Dönemi",
    "test_oran":       "Validasyon (OOT) Büyüklüğü",
    # TEK AD KURALI: satir etiketi de sozluk maddesi de "Ara Dönem
    # (Gap)".
    "gap":             "Ara Dönem (Gap)",
    "train_kullanimi": "Kalan Veri Kullanımı",
    "birim":           "Bölme Birimi",
    "val_var":         "Test (OOS) Seti",
    "val_oran":        "Test (OOS) Büyüklüğü",
    "cv":              "Çapraz Doğrulama",
    "kat":             "Kat Sayısı",
    "tekrar":          "Tekrar Sayısı",
    "katmanla":        "Hedef Dağılımı",
    "segment_katmanla": "Segment Dağılımı",
    "seed_tur":        "Tekrarlanabilirlik",
    "seed":            "Seed",
    "oot_tur":         "Validasyon (OOT) Dönemi Seçimi",
    "oot_deger":       "Validasyon (OOT) Dönemi",
}

# Alan altindaki TEK KISA SATIR. Uzunu (sektor karsiligi dahil)
# BOLME_SATIR_ACIKLAMA'da, "Detayları göster" alaninda.
BOLME_ALAN_ACIKLAMA = {
    "test_tanim":      "Validasyon (OOT) seti eğitimde hiç kullanılmaz.",
    "oot_adet":        "Hangi dönemler Validasyon (OOT) olsun.",
    "test_oran":       "Kayıtların ne kadarı Validasyon (OOT) olsun.",
    "train_kullanimi": "Validasyon (OOT) ayrıldıktan sonra kalan veri.",
    "birim":           "Satırlar mı müşteriler mi bir arada tutulsun.",
    "val_var":         "Model seçimi için ayrılan ara değerlendirme seti.",
    "val_oran":        "Eğitim verisinin ne kadarı Test (OOS) olsun.",
    "cv":              "Ölçüm tek bir bölmenin şansına bağlı kalmasın.",
    "kat":             "Veri kaç parçaya bölünsün.",
    "katmanla":        "Hedefin oranı her parçada aynı kalsın.",
    "segment_katmanla": "Her segmentin payı ve hedef oranı her sette aynı kalsın.",
    "oot_tur":         "Hangi dönemler Validasyon (OOT) olsun.",
    "oot_deger":       "Validasyon (OOT) için kullanılacak dönem.",
    "gap":             "Atlanacak dönem sayısı.",
    "seed_tur":        "Tek bölme mi, farklı bölmelerle tekrar mı.",
    "tekrar":          "Kaç farklı bölmeyle tekrarlansın.",
    "seed":            "Aynı sayı, her çalıştırmada aynı bölme.",
}

# Not: alan altindaki bu kisa cumle ANA EKRANDA CIZILMIYOR (bkz.
# bolmeSatirCiz). Satirin ne oldugunu "?" ipucu, metodolojiyi
# "Detaylar ve Terimler" anlatiyor. Alan aciklamalari sozlesmede
# duruyor: HAZIRLIK ozeti bunlari okur.


# BOLME_SECENEK tanimlandiktan SONRA dolduruluyor: sozluk yukarida,
# etiketler burada tek kaynaktan turetiliyor.
TRAIN_KULLANIMI_BASLIK.update(
    {k: v[0] for k, v in BOLME_SECENEK["train_kullanimi"].items()
     if k in TRAIN_KULLANIMI})


VAL_TABANLARI = ("egitim", "toplam")
VAL_TABAN_ADI = {"egitim": "Kalan eğitimden", "toplam": "Toplam veriden"}
VAL_TABAN_ACIKLAMA = {
    "egitim": "Önce Validasyon (OOT) ayrılır; Test (OOS) kalan eğitim havuzunun bu yüzdesi kadardır.",
    "toplam": "Test (OOS) bütün verinin bu yüzdesi kadardır."}


def val_payi(a):
    """Test (OOS) setinin TUM VERIDEKI payi (rastgele bolme). "egitim"
    tabaninda pay Validasyon (OOT) disinda kalan havuza gore verilir."""
    if not a.get("val_var"):
        return 0.0
    v = float(a.get("val_oran") or 0.0)
    if a.get("test_tanim") == "rastgele" and a.get("val_taban") == "egitim":
        return v * max(1.0 - float(a.get("test_oran") or 0.0), 0.0)
    return v


def bolme_etiket(alan, deger):
    """Bir bolme secenegi icin kullanicinin gordugu ad. Sozlukte yoksa
    ham deger doner - eski oturumda taninmayan bir deger durabilir ve
    bos bir etiket ayari ekranda kaybettirir."""
    secenek = BOLME_SECENEK.get(alan) or {}
    kayit = secenek.get(deger)
    return kayit[0] if kayit else str(deger)


def bolme_aciklama(alan, deger):
    """Bir bolme secenegin tek cumlelik aciklamasi; yoksa bos dize."""
    secenek = BOLME_SECENEK.get(alan) or {}
    kayit = secenek.get(deger)
    return kayit[1] if kayit else ""


def bolme_secenek_listesi(alan, secenekler, kilitliler=()):
    """On yuze gidecek secenek listesi: anahtar + ad + aciklama + kilit."""
    kilitliler = set(kilitliler or ())
    return [{"anahtar": s,
             "etiket": bolme_etiket(alan, s),
             "aciklama": bolme_aciklama(alan, s),
             "kilitli": s in kilitliler}
            for s in secenekler]


def _train_kullanimi(a):
    """(val_var, cv) ikilisinden kullanicinin gordugu tek etiket.

    cv="zaman" (walk-forward) dort hazir secenegin disinda kaldigi icin
    "ozel" doner; panel o zaman ince ayar alanlarini gosterir."""
    if a.get("cv") == "zaman":
        return "ozel"
    for ad, esleme in TRAIN_KULLANIMI.items():
        if (bool(a.get("val_var")) == esleme["val_var"]
                and a.get("cv") == esleme["cv"]):
            return ad
    return "ozel"


# ===========================================================================
# SETLER - dort ayrik maske
# ===========================================================================
def _bos_maske(df):
    return pd.Series(False, index=df.index)


def _donem_metni(durum, df):
    """Donem kolonu METIN Serisi; kolon yoksa None.

    Donem degerleri her yerde metin olarak siralaniyor (bkz. tanimlar_uygula);
    sayi/metin karisikligi ayni donemi iki farkli deger gibi gostermesin
    diye burada da metne cevriliyor."""
    donem = (durum.get("meta") or {}).get("donem")
    if donem and donem in df.columns:
        # Sayi, ondalik, metin ve kategori ayni metne iner; bos hucre None
        # kalir ("nan" metni olup son donem sayilmaz). Bkz. donem_degeri.
        return donem_serisi(df[donem])
    return None


def _donem_listesi(degerler):
    """Kayitli donem secimlerini (eski calismada "202501.0" olabilir)
    tablodaki normallesmis metinle ayni bicime getirir."""
    if not isinstance(degerler, (list, tuple, set)):
        degerler = [degerler]
    cikti = []
    for d in degerler:
        n = donem_degeri(d)
        if n is not None and n not in cikti:
            cikti.append(n)
    return cikti


def _oot_donemleri(ds, a):
    """OOT'ye ayrilacak donem degerleri."""
    tum = donem_sirala(pd.unique(ds.dropna()).tolist())
    if not tum:
        return []
    t = a["oot_tanim"]
    if t["tur"] == "secili" and t["deger"] not in (None, "", []):
        secili = set(_donem_listesi(t["deger"]))
        return [x for x in tum if x in secili]
    return tum[-t["adet"]:]


def _oot_maske(durum, df, a, notlar):
    """Bagimsiz OOT ekseni. ONCE ayrilir; kalan satirlar train/val/test olur.

    OOT donem bazlidir; kimlik bazli bolmede bile ayni musteri hem gelistirme
    hem OOT doneminde gorunebilir. Bu bir sizinti degil, OOT'nin tanimidir:
    olculen sey zaman icindeki dayaniklilik, gorulmemis musteri degil."""
    if not a["oot_var"]:
        return _bos_maske(df)

    ds = _donem_metni(durum, df)
    if ds is None:
        notlar.append("Zamansal test istendi ama dönem kolonu tanımlı "
                      "değil; test dönemlere göre ayrılamadı.")
        return _bos_maske(df)

    donemler = _oot_donemleri(ds, a)
    oot = ds.isin(set(donemler)) if donemler else _bos_maske(df)
    ayrilan, kalan = int(oot.sum()), int((~oot).sum())

    if ayrilan == 0:
        notlar.append("Seçilen test dönemi veride bulunamadı; test "
                      "dönemlere göre ayrılamadı.")
        return _bos_maske(df)
    if kalan < MIN_SET_SATIR:
        # Tek donemli tabloda "son donem" TUM satirlardir; OOT'yi ayirmak
        # gelistirme setini bosaltirdi.
        notlar.append("Test olarak ayrılacak dönem satırların neredeyse "
                      "tamamını kapsıyor (geriye %s satır kalıyor); "
                      "bu ayrım kurulmadı." % _sayi(kalan))
        return _bos_maske(df)
    if ayrilan < MIN_SET_SATIR:
        notlar.append("Validasyon (OOT) seti %s satır; %s satırın altındaki sette ölçüm "
                      "güvenilir değil."
                      % (_sayi(ayrilan), _sayi(MIN_SET_SATIR)))
    return oot


def _katman_serisi(df, durum, katmanla):
    """Katmanlama anahtari. Katmanlama kapaliysa tek katman doner."""
    hedef = (durum.get("meta") or {}).get("target")
    if katmanla and hedef and hedef in df.columns:
        return df[hedef].astype(str).fillna("__BOS__")
    return pd.Series(["__TEK__"] * len(df), index=df.index)


def _katmanli_bolum_secimi(katman, oranlar, seed):
    """Katmanli KONUM secimi. Doner: {bolum: [konum, ...]}

    oranlar SIRALIDIR: her katmandan once listenin ilk bolumunun payi
    ayrilir. Sira sabit tutuldugu icin listeye val eklemek test setini
    DEGISTIRMEZ; val'li ve val'siz bolme ayni test satirlarini verir.

    Her katmandan en az bir satir alinir ve en az bir satir egitime
    birakilir; dusuk temerrut oranli portfoyde duz orantili pay test
    setini pozitif kayit acisindan bos birakabiliyor."""
    rng = np.random.RandomState(int(seed))
    secim = {ad: [] for ad, _ in oranlar}
    for _, konumlar in sorted(
            {k: np.flatnonzero((katman == k).to_numpy())
             for k in pd.unique(katman)}.items(), key=lambda x: str(x[0])):
        if len(konumlar) == 0:
            continue
        karisik = konumlar.copy()
        rng.shuffle(karisik)
        bas = 0
        for ad, oran in oranlar:
            n = int(round(len(karisik) * oran))
            if len(karisik) >= len(oranlar) + 1:
                n = max(n, 1)
            n = min(n, len(karisik) - bas - 1) if len(karisik) > bas + 1 else 0
            if n <= 0:
                continue
            secim[ad].extend(karisik[bas:bas + n].tolist())
            bas += n
    return {ad: sorted(v) for ad, v in secim.items()}


def _kimlik_bazli_bolme(df, durum, kimlik, oranlar, a):
    """Kimlik SEVIYESINDE katmanli bolme. Ayni musteri iki sete birden
    dusmez. Doner: {bolum: [kimlik, ...]}"""
    anahtarlar = df[kimlik].astype(str)
    hedef = (durum.get("meta") or {}).get("target")

    if a["katmanla"] and hedef and hedef in df.columns:
        # Kimlik duzeyinde katman: kimligin en yuksek hedef degeri
        yardim = pd.DataFrame({"_k": anahtarlar,
                               "_y": pd.to_numeric(df[hedef], errors="coerce")})
        kimlik_tablo = yardim.groupby("_k", sort=True)["_y"].max().reset_index()
        kimlik_tablo.columns = [kimlik, hedef]
    else:
        kimlik_tablo = pd.DataFrame({kimlik: sorted(anahtarlar.unique())})

    kimlik_tablo = kimlik_tablo.reset_index(drop=True)
    secim = _katmanli_bolum_secimi(
        _katman_serisi(kimlik_tablo, durum, a["katmanla"]), oranlar, a["seed"])
    return {ad: sorted(kimlik_tablo.loc[secim[ad], kimlik].astype(str))
            for ad, _ in oranlar}


def _tamamla(df, oot, val, test, bosluk=None):
    """Dort seti AYRIK hale getirir; egitim geriye kalan satirlardir.

    Oncelik OOT > test > val: cakisma olursa satir egitimin DISINDA kalir.
    Ters oncelik bir cakismayi sessizce egitime sizdirirdi.

    `bosluk`: zamansal bolmede egitim ile OOT/Test arasinda atlanan
    donemlerin maskesi. Bu satirlar HICBIR SETE girmez - ne egitime ne
    teste. Gap'in tanimi budur: atlanan donem modele hic dahil edilmez."""
    oot = oot.astype(bool)
    test = test.astype(bool) & ~oot
    val = val.astype(bool) & ~oot & ~test
    disarda = oot | test | val
    if bosluk is not None:
        disarda = disarda | bosluk.astype(bool)
    return {"egitim": ~disarda, "val": val, "test": test, "oot": oot}


def _zamansal_val(ds, test_donemi, a, oot):
    """Zamansal bolmede val: test doneminden ONCEKI donem(ler).

    Donem degerleri ayrik oldugu icin val_oran birebir tutturulamaz;
    val_oran'i karsilayan en az sayida onceki donem alinir ve egitime en
    az bir donem birakilir. Egitime donem kalmiyorsa val kurulmaz."""
    tum = donem_sirala(pd.unique(ds.dropna()).tolist())
    if test_donemi not in tum:
        return pd.Series(False, index=ds.index)
    onceki = [d for d in tum[:tum.index(test_donemi)]
              if not bool(oot[(ds == d).to_numpy()].any())]
    if len(onceki) < 2:
        return pd.Series(False, index=ds.index)

    havuz = int(ds.isin(set(onceki)).sum())
    secili, toplanan = [], 0
    for d in reversed(onceki[1:]):
        secili.append(d)
        toplanan += int((ds == d).sum())
        if havuz and toplanan / float(havuz) >= a["val_oran"]:
            break
    return ds.isin(set(secili))


def _zamansal_test_donemleri(durum, ds, a):
    """Zamansal testte hangi donemler test olacak.

    Once bolme adiminin sectigi `oot_deger` (tek donem) kullanilir; kullanici
    panelden `oot_adet` ile son N donem derse o kazanir. Ikisi de yoksa son
    donem test olur - donem kolonu varken test'siz kalmak anlamsiz."""
    b = durum.get("bolme") or {}

    # KALICI LISTE ONCE.Liste bolme
    # adiminda BIR KEZ hesaplanip duruma yaziliyor.
    kalici = b.get("test_donemleri")
    if kalici:
        return _donem_listesi(kalici)

    adet = int((a.get("oot_tanim") or {}).get("adet") or 1)
    secili = (a.get("oot_tanim") or {}).get("deger")

    if (a.get("oot_tanim") or {}).get("tur") == "secili" and secili:
        return _donem_listesi(secili)
    if b.get("oot_deger") is not None and adet <= 1:
        return _donem_listesi(b["oot_deger"])
    sirali = donem_sirala(set(ds.dropna()))
    return sirali[-adet:] if sirali else []


def _setler_zamansal(durum, df, a, oot):
    """Zamansal bolme deterministiktir: kalici kayit gerekmez, donem
    kolonundan her defasinda ayni setler cikar.

    Buradaki `test` AYNI ZAMANDA OOT'dur; ayrica bir OOT seti acilmaz."""
    ds = _donem_metni(durum, df)
    donemler = _zamansal_test_donemleri(durum, ds, a)
    hedef_donem = donemler[0] if donemler else None
    test = ds.isin(set(donemler)) & ~oot if donemler else _bos_maske(df)
    bosluk = _zamansal_bosluk(ds, donemler, a, df)
    val = _zamansal_val(ds, hedef_donem, a, oot) if a["val_var"] \
        else _bos_maske(df)
    val = val & ~bosluk
    return _tamamla(df, oot, val, test, bosluk)


def _zamansal_bosluk(ds, test_donemleri, a, df):
    """Egitim ile OOT/Test arasinda ATLANAN donemlerin maskesi.

    Kredi riskinde performans penceresi yuzunden son egitim donemi ile
    ilk test donemi ayni musterinin ayni gozlem penceresini
    paylasabiliyor; bu ince bir sizintidir. `gap` kadar donem iki tarafa
    da alinmaz.

    BOSLUK EGITIMI BOSALTAMAZ: atlanacak donem sayisi, egitime en az bir
    donem birakacak kadar kirpilir. Aksi halde bir ayar hatasi butun
    egitim setini sessizce silerdi."""
    n = int(a.get("gap") or 0)
    if n <= 0 or not test_donemleri:
        return _bos_maske(df)
    tum = donem_sirala(pd.unique(ds.dropna()))
    kalan = [d for d in tum if d not in set(test_donemleri)]
    if len(kalan) <= 1:
        return _bos_maske(df)
    n = min(n, len(kalan) - 1)
    return ds.isin(set(kalan[-n:]))


def _setler_kimlik(df, kimlik, listeler, oot):
    """Kalici kimlik listelerinden setler. Ayni kimlik hangi uzunlukta
    okunan tabloda olursa olsun ayni sete duser."""
    anahtar = df[kimlik].astype(str)
    parca = {}
    for ad in ("val", "test"):
        kl = listeler.get(ad)
        parca[ad] = anahtar.isin(set(str(k) for k in kl)) if kl \
            else _bos_maske(df)
    return _tamamla(df, oot, parca["val"], parca["test"])


# ===========================================================================
# VERI SETINDE HAZIR DURAN BOLME
# ---------------------------------------------------------------------------
# Ekipler bolmeyi cogu zaman tabloya ONCEDEN yaziyor. Platformun bunu
# gormezden gelip yeniden rastgele bolmesi, ayni veri uzerinde ikinci ve
# FARKLI bir bolme uretmek demek: daha once uretilmis skorlarla
# karsilastirma imkansizlasiyor.
#
# IKI BICIM taniniyor, cunku ikisi de yayginn:
#   1. TEK ETIKET KOLONU  - degerleri TRAIN / VAL / TEST / OOT olan kolon
#   2. AYRI BAYRAK KOLONLARI - <onek>_TRAIN, <onek>_VAL, <onek>_TEST,
#      <onek>_OOT adli 0/1 kolonlar
#
# KAYNAK TABLOYA DOKUNULMAZ: kolonlar oldugu gibi kalir, yalnizca
# OKUNUR. Kullanici isterse kendi bolmesine (zamansal/rastgele) geri
# donebilir; hazir bolme bir secenek, dayatma degil.
# ===========================================================================

# Etiket kolonundaki deger -> set adi. Turkce karsiliklari da taniniyor:
# tablo bir Dataiku recipe'inden de gelebilir, elle de yazilmis olabilir.
HAZIR_ETIKET = {
    "train": "egitim", "egitim": "egitim", "eğitim": "egitim",
    "development": "egitim", "dev": "egitim", "gelistirme": "egitim",
    "val": "val", "validation": "val", "valid": "val",
    "dogrulama": "val", "doğrulama": "val",
    "test": "test", "holdout": "test",
    "oot": "oot", "out_of_time": "oot", "outoftime": "oot",
    "zaman_disi": "oot", "zaman dışı": "oot",
}

# Bayrak kolonlarinin son eki -> set adi.
HAZIR_SONEK = {
    "_TRAIN": "egitim", "_EGITIM": "egitim",
    "_VAL": "val", "_VALID": "val", "_DOGRULAMA": "val",
    "_TEST": "test",
    "_OOT": "oot",
}

# Bir etiket kolonu icin en cok kac farkli deger kabul edilir. Dorde
# kadar set + birkac yazim farki; ustu, bolme kolonu degil kategorik bir
# degiskendir.
HAZIR_MAX_DEGER = 8


def _hazir_dogru_mu(sayim):
    """Bulunan bolme KULLANILABILIR mi: en az egitim ve test dolu olmali.

    Yalnizca "train" yazan bir kolon bolme degildir; test seti yoksa
    sizinti siniri cizilemez ve o kolonu bolme diye sunmak kullaniciyi
    ilerleyemeyecegi bir secime goturur."""
    return bool(sayim.get("egitim")) and bool(sayim.get("test"))


def _hazir_etiket_kolonu(kol, sayimlar):
    """Kolon bir bolme ETIKETI tasiyor mu? Tasiyorsa tanim, yoksa None.

    sayimlar: kolonun bos olmayan tekil degerleri ve satir sayilari
    [(deger, adet)] - tam tablodan (profil) ya da tablodan (value_counts).
    None: deger listesi yok (tekil deger cok; etiket kolonu olamaz)."""
    if not sayimlar:
        return None
    normal = {}
    for deger, adet in sayimlar:
        ham = str(deger).strip().lower()
        normal[ham] = normal.get(ham, 0) + int(adet)
    if not normal or len(normal) > HAZIR_MAX_DEGER:
        return None

    esleme = {}
    for ham in normal:
        hedef = HAZIR_ETIKET.get(ham)
        if hedef is None:
            return None                     # tanimsiz deger -> bolme degil
        esleme[ham] = hedef

    sayim = {}
    for ham, hedef in esleme.items():
        sayim[hedef] = sayim.get(hedef, 0) + normal[ham]
    if not _hazir_dogru_mu(sayim):
        return None
    return {"tur": "etiket", "kolon": str(kol), "kolonlar": [str(kol)],
            "esleme": esleme, "sayim": sayim}


def _sayisal_degerler(sayimlar):
    """[(deger, adet)] -> [(sayi | NaN, adet)] (pd.to_numeric, coerce)."""
    if not sayimlar:
        return []
    sayi = pd.to_numeric(pd.Series([d for d, _n in sayimlar], dtype=object),
                         errors="coerce")
    return list(zip(sayi.tolist(), [int(n) for _d, n in sayimlar]))


def _ikili_mi(sayimlar):
    """Kolon 0/1 (ya da True/False) bayragi mi?"""
    try:
        benzersiz = {v for v, _n in _sayisal_degerler(sayimlar) if v == v}
    except Exception:
        return False
    return bool(benzersiz) and benzersiz.issubset({0, 1, 0.0, 1.0})


def _hazir_bayrak_kolonlari(adlar, sayim_al):
    """<onek>_TRAIN / _VAL / _TEST / _OOT ucluleri. Yoksa None."""
    gruplar = {}
    for kol in adlar:
        ad = str(kol)
        buyuk = ad.upper()
        for sonek, hedef in HAZIR_SONEK.items():
            if buyuk.endswith(sonek) and len(buyuk) > len(sonek):
                on_ek = buyuk[:-len(sonek)]
                gruplar.setdefault(on_ek, {})[hedef] = ad
                break

    for on_ek in sorted(gruplar):
        esleme = gruplar[on_ek]
        if "egitim" not in esleme or "test" not in esleme:
            continue
        if not all(_ikili_mi(sayim_al(a)) for a in esleme.values()):
            continue
        sayim = {}
        for hedef, ad in esleme.items():
            # pd.to_numeric(...).fillna(0).astype(bool).sum() karsiligi
            sayim[hedef] = sum(n for v, n in _sayisal_degerler(sayim_al(ad))
                               if v == v and v != 0)
        if not _hazir_dogru_mu(sayim):
            continue
        return {"tur": "bayrak", "on_ek": on_ek,
                "kolonlar": sorted(esleme.values()),
                "esleme": esleme, "sayim": sayim}
    return None


def _hazir_bul(adlar, sayim_al):
    bayrak = None
    try:
        bayrak = _hazir_bayrak_kolonlari(adlar, sayim_al)
    except Exception:
        bayrak = None
    if bayrak:
        return bayrak
    for kol in adlar:
        try:
            bulunan = _hazir_etiket_kolonu(kol, sayim_al(kol))
        except Exception:
            bulunan = None
        if bulunan:
            return bulunan
    return None


def hazir_bolme_bul(df):
    """Tabloda ONCEDEN yazilmis bir bolme var mi? Tanim ya da None.

    ONCE BAYRAK KOLONLARI aranir: adlari acikca bolmeyi soyluyor
    (<onek>_TRAIN), yanilma payi neredeyse yok. Etiket kolonu aramasi
    daha genis oldugu icin sonra geliyor."""
    if df is None or not len(getattr(df, "columns", [])):
        return None

    def sayim_al(kol):
        s = df[kol].dropna()
        if s.nunique() > HAZIR_MAX_DEGER * 8:
            return None
        return list(s.value_counts(sort=False).items())

    return _hazir_bul([str(c) for c in df.columns], sayim_al)


def hazir_bolme_bul_profil(profil):
    """hazir_bolme_bul'un profil karsiligi: kolonlarin TAM TABLODAN
    cikarilmis deger sayimlariyla (tekil degeri 50'yi asan kolonun listesi
    profilde yok; o kolon bir bolme etiketi ya da 0/1 bayragi olamaz)."""
    kolonlar = {k["ad"]: k for k in ((profil or {}).get("kolonlar") or [])}
    if not kolonlar:
        return None

    def sayim_al(kol):
        liste = (kolonlar.get(kol) or {}).get("degerler")
        return [(v, n) for v, n in liste] if liste is not None else None

    return _hazir_bul(list(kolonlar), sayim_al)


def _setler_hazir(durum, df, tanim):
    """Tablodaki hazir bolmeden setler. Kolonlar yalnizca OKUNUR."""
    bos = pd.Series(False, index=df.index)
    maske = {"egitim": bos.copy(), "val": bos.copy(),
             "test": bos.copy(), "oot": bos.copy()}

    if tanim.get("tur") == "bayrak":
        for hedef, ad in (tanim.get("esleme") or {}).items():
            if ad in df.columns:
                maske[hedef] = (pd.to_numeric(df[ad], errors="coerce")
                                .fillna(0).astype(bool))
    else:
        kol = tanim.get("kolon")
        if kol not in df.columns:
            raise AdimHatasi(
                "Veri setindeki hazır bölme kolonu (%s) artık tabloda yok; "
                "%s adımını yeniden çalıştırın."
                % (kol, akis_atif.adim("bolme", durum)))
        normal = df[kol].astype(str).str.strip().str.lower()
        for ham, hedef in (tanim.get("esleme") or {}).items():
            maske[hedef] = maske[hedef] | (normal == ham)

    # AYRIKLIK: bir satir birden fazla sete isaretliyse (bayraklar elle
    # doldurulmus olabilir) oncelik test > oot > val > egitim. Sessizce
    # iki sete birakmak sizinti olurdu.
    test = maske["test"]
    oot = maske["oot"] & ~test
    val = maske["val"] & ~test & ~oot
    egitim = maske["egitim"] & ~test & ~oot & ~val
    # Hicbir bayragi olmayan satir EGITIME degil, HICBIR SETE gitmez:
    # etiketsiz satiri egitime saymak, kullanicinin dahil etmedigi
    # kayitlari modele sokmak olurdu.
    return {"egitim": egitim, "val": val, "test": test, "oot": oot}


def _setler_etiket(seri, df):
    """Veri setine yazilmis SPLIT kolonundan setler. Kolonun KENDISI
    dogruluk kaynagidir; OOT de oradan okunur, yeniden turetilmez."""
    e = seri.astype(str).str.strip().str.lower()
    test = e == SPLIT_ETIKET["test"]
    val = e == SPLIT_ETIKET["val"]
    oot = e == SPLIT_ETIKET["oot"]
    # "disarida": hicbir sete girmeyen satir (zamansal bolmede atlanan
    # donem, hazir bolmede isaretsiz satir). Egitime de SAYILMAZ.
    disarida = e == SPLIT_DISARIDA
    return _tamamla(df, oot, val, test, disarida)


def setler(durum, df):
    """Doner: {"egitim": Series[bool], "val": ..., "test": ..., "oot": ...}

    TEK DOGRULUK KAYNAGI: maskeler() de, CV katlari da, model
    karsilastirmasi da setleri buradan okur. Dordu de ayni indekste,
    AYRIK ve birlesimleri tum satirlar.

    Setler yeniden rastgelelestirilmez; bolme_hazirla()'nin durumda ya
    da veri setinde biraktigi KALICI bilgiden uretilir. Boylece farkli
    uzunlukta okunan tablolarda bile ayni satir hep ayni sette kalir."""
    b = durum.get("bolme") or {}
    m = durum.get("meta") or {}
    a = bolme_ayarlari(durum)

    # 00) AMP_VERISETI'NDEKI _SPLIT KOLONU. Spark motorunda HER bolme turu
    # (hazir, zamansal, kimlik, satir) bu kolona yazilir; tablo neyse set
    # odur, yeniden hesaplanmaz.
    split_kolon = b.get("split_kolon")
    if b.get("kalici") == "kolon" and split_kolon and split_kolon in df.columns:
        return _setler_etiket(df[split_kolon], df)

    # 0) VERI SETINDE HAZIR DURAN BOLME. En basta: kullanici bunu acikca
    # sectiyse tabloda yazan bolme dogruluk kaynagidir ve platformun
    # ureteceği hicbir maske onun yerine gecmemeli.
    if a["test_tanim"] == "hazir":
        tanim = durum.get("_hazir_bolme")
        if isinstance(tanim, dict):
            return _setler_hazir(durum, df, tanim)
        raise AdimHatasi(
            "Veri setinde hazır bölme kullanılacaktı ama bölme kolonu "
            "bulunamadı; %s adımını yeniden çalıştırın."
            % akis_atif.adim("bolme", durum))

    oot = _oot_maske(durum, df, a, [])

    # 1) Zamansal bolme: deterministik. KOSUL `oot_deger`E BAGLI DEGIL:
    # donem kolonu okunabiliyorsa zamansal dal calisir; hangi donemlerin
    # test oldugunu _zamansal_test_donemleri belirler.
    if a["test_tanim"] == "zamansal" and m.get("donem") in df.columns:
        return _setler_zamansal(durum, df, a, oot)

    # 2) Kalici kimlik listeleri
    kimlik = b.get("kimlik_kolon") or m.get("id")
    listeler = b.get("set_kimlikleri")
    if not isinstance(listeler, dict):
        # Eski kayitlarda yalnizca test kimlikleri vardir; val/OOT bos kalir.
        eski = b.get("test_kimlikleri")
        listeler = {"test": eski} if eski is not None else None
    if listeler and kimlik and kimlik in df.columns:
        return _setler_kimlik(df, kimlik, listeler, oot)

    # 3) Veri setine yazilmis kalici SPLIT kolonu
    split_kolon = b.get("split_kolon") or SPLIT_KOLON
    if split_kolon in df.columns:
        return _setler_etiket(df[split_kolon], df)

    # 3b) Calisma klasorune kaydedilmis bolme etiketleri
    if b.get("split_dosya"):
        return _setler_etiket(_split_dosyasi_oku(durum, b, df), df)

    # 4) Hicbir kalici kayit yok: bolme adimi calismamis ya da durum
    #    eksik yuklenmis demektir. Burada YENIDEN rastgeleleme YAPMIYORUZ;
    #    sessizce sizdirmaktansa acikca durduruyoruz.
    raise AdimHatasi(
        "Geliştirme/test bölmesi henüz kalıcı hale getirilmemiş. "
        "%s adımını çalıştırın; sızıntı sınırı olmadan "
        "hesaplama yapmıyorum." % akis_atif.adim("bolme", durum))


def _split_dosyasi_oku(durum, b, df):
    """Calisma klasorundeki bolme etiketlerini df'nin satirlarina eslestirir.

    Etiketler SATIR SIRASIYLA eslesir: dosyadaki n. etiket tablonun n.
    satiri. Tablo TAM okunmali (setler hep tam tabloyla cagriliyor).
    Uzunluk tutmuyorsa tablo bolmeden sonra degismis demektir; setler
    tahmin edilmez, adim yeniden istenir."""
    try:
        etiket = _dosya_oku(b["split_dosya"])[SPLIT_KOLON]
    except Exception:
        raise AdimHatasi(
            "Bölme etiketleri çalışma klasöründe okunamadı (%s). "
            "%s adımını yeniden çalıştırın."
            % (hafiza_goster(b["split_dosya"]), akis_atif.adim("bolme", durum)))
    n = len(df)
    if n != len(etiket):
        raise AdimHatasi(
            "Veri seti bölmeden sonra değişmiş (%s satır bölündü, şimdi %s "
            "satır); eski bölme bu tabloya uygulanamaz. %s adımını "
            "yeniden çalıştırın."
            % (_sayi(len(etiket)), _sayi(n), akis_atif.adim("bolme", durum)))
    return pd.Series(etiket.to_numpy(), index=df.index)


def maskeler(durum, df):
    """(egitim_maske, test_maske) - LEAKAGE SINIRI burada ciziliyor.

    setler()'in ince sarmalayicisi. Cagiranlar (SFA, degisken secimi,
    doldurma sinirlari) boylece val ve OOT satirlarini da GORMEZ:
    "egitim" val ve OOT haric kalan satirlardir."""
    s = setler(durum, df)
    return s["egitim"], s["test"]


def bolme_hazirla(durum, df, yazici=None, yedek_dosya=None):
    """Bolmeyi BIR KEZ hesaplar ve SATIR KIMLIGI bazinda KALICI yapar.

    Uc kalici yol desteklenir; ucu de DORT sete birden calisir:
      1. Zamansal bolme  -> donem kolonundan her defasinda ayni setler cikar
      2. Kimlik kolonu   -> set kimlikleri durum["bolme"]["set_kimlikleri"]
      3. Kimlik yoksa    -> veri setine kalici SPLIT_KOLON yazilir
         (yazici: (df) -> yazilan_dataset_adi ya da None). Yazilacak
         veri seti yoksa etiketler calismanin klasorune (yedek_dosya)
         tek kolonluk dosya olarak kaydedilir; setler() oradan okur.

    Doner: (egitim_maske, test_maske, notlar)  notlar = kullaniciya mesaj listesi
    """
    b = dict(durum.get("bolme") or {})
    m = durum.get("meta") or {}
    notlar = []

    a = bolme_ayarlari(durum)
    # Cozulen ayarlar durumA YAZILIR. Varsayilan turetimi baglama bakiyor
    # (kimlik/donem kolonu, hedef tipi); baglam sonradan degisirse ayni
    # bolme baska satirlari ayirirdi. Kalici bolmenin ayarlari da kalici.
    for k in ("test_tanim", "tur", "birim", "katmanla", "segment_katmanla",
              "val_var", "val_oran", "val_taban",
              "test_oran", "cv", "kat", "oot_adet", "oot_tanim", "seed",
              "seed_tur", "tekrar", "gap"):
        b[k] = a[k]
    b.pop("oot_var", None)

    # --- Veri setinde HAZIR duran bolme -----------------------------------
    # Hesaplanacak bir sey yok: bolme zaten tabloda yaziyor. Kalici kayit
    # da gerekmiyor, cunku kaynak kolonun kendisi kalici. KAYNAK TABLOYA
    # HICBIR SEY YAZILMAZ.
    if a["test_tanim"] == "hazir":
        tanim = durum.get("_hazir_bolme")
        if not isinstance(tanim, dict):
            raise AdimHatasi(
                "Veri setinde hazır bölme kullanılacaktı ama bölme kolonu "
                "bulunamadı; %s adımını yeniden çalıştırın."
                % akis_atif.adim("bolme", durum))
        b["kalici"] = "hazir"
        b["hazir_kolonlar"] = list(tanim.get("kolonlar") or [])
        for k in ("set_kimlikleri", "test_kimlikleri", "split_kolon",
                  "kimlik_kolon", "test_donemleri"):
            b.pop(k, None)
        durum["bolme"] = b
        s = _setler_hazir(durum, df, tanim)
        disarida = int(len(df)) - int(sum(int(s[ad].sum()) for ad in SET_ADLARI))
        if disarida > 0:
            notlar.append(
                "Veri setindeki bölme kullanıldı (%s). %s satır hiçbir sete "
                "işaretlenmemiş; bu satırlar modellemeye girmiyor."
                % (", ".join(b["hazir_kolonlar"]), _sayi(disarida)))
        else:
            notlar.append("Veri setindeki bölme kullanıldı (%s); kolonlara "
                          "dokunulmadı." % ", ".join(b["hazir_kolonlar"]))
        eg, te = _bitir(durum, s, notlar)
        return eg, te, notlar

    # Ayri OOT seti YOK; maske her zaman bos doner. Zamansal testte hangi
    # donemlerin test oldugu ozet ve panel icin ayrica yazilir.
    oot = _oot_maske(durum, df, a, notlar)
    ds = _donem_metni(durum, df)
    # Kalici liste: TAM tablodan bir kez hesaplanir. setler() bundan sonra
    # hangi uzunlukta tablo okursa okusun ayni donemleri test sayar.
    if a["test_tanim"] == "zamansal" and ds is not None:
        b.pop("test_donemleri", None)          # eskisini kullanma, tazele
        durum["bolme"] = b
        b["test_donemleri"] = _zamansal_test_donemleri(durum, ds, a)
    else:
        b["test_donemleri"] = []
    b.pop("oot_donemleri", None)

    oranlar = [("test", a["test_oran"])]
    if a["val_var"]:
        oranlar.append(("val", val_payi(a)))

    donem = m.get("donem")
    # setler() ile AYNI kosul: `oot_deger` aranirsa zamansal secim sessizce
    # rastgele bolmeye duser ve iki fonksiyon farkli set uretir.
    if a["test_tanim"] == "zamansal" and donem in df.columns:
        b["kalici"] = "zamansal"
        durum["bolme"] = b
        s = _setler_zamansal(durum, df, a, oot)
        if a["val_var"] and not bool(s["val"].any()):
            notlar.append("Zamansal bölmede doğrulama için ayrılabilecek "
                          "dönem kalmadı; eğitime en az bir dönem bırakıldı.")
        eg, te = _bitir(durum, s, notlar)
        return eg, te, notlar

    # --- Rastgele/katmanli: bir kez hesapla, kalici yaz -------------------
    kimlik = m.get("id") if a["birim"] == "kimlik" else None
    if kimlik and kimlik in df.columns:
        listeler = _kimlik_bazli_bolme(df.loc[~oot], durum, kimlik, oranlar, a)
        toplam = sum(len(v) for v in listeler.values())
        if toplam <= TEST_KIMLIK_LIMITI:
            b["kalici"] = "kimlik"
            b["kimlik_kolon"] = kimlik
            b["set_kimlikleri"] = listeler
            # Eski kayitlari okuyan kod yolu icin ayni liste eski adiyla da
            # yazilir.
            b["test_kimlikleri"] = listeler["test"]
            b.pop("split_kolon", None)
            notlar.append("Bölme %s kimliği üzerinden sabitlendi; aynı kimlik "
                          "iki sete birden düşmez." % kimlik)
            durum["bolme"] = b
            s = _setler_kimlik(df, kimlik, listeler, oot)
            eg, te = _bitir(durum, s, notlar)
            return eg, te, notlar
        notlar.append("Set kimliği sayısı %s üzerinde olduğu için kimlik "
                      "listesi yerine satır bazında kalıcı bölme etiketi "
                      "kullanıldı." % _sayi(TEST_KIMLIK_LIMITI))
    elif a["birim"] == "kimlik":
        notlar.append("Kimlik kolonu veri setinde bulunamadığı için bölme "
                      "satır bazında yapıldı.")

    # --- Kalici _SPLIT kolonu --------------------------------------------
    secim = _katmanli_bolum_secimi(
        _katman_serisi(df.loc[~oot], durum, a["katmanla"]), oranlar, a["seed"])
    etiket = np.full(len(df), SPLIT_ETIKET["egitim"], dtype=object)
    etiket[np.flatnonzero(oot.to_numpy())] = SPLIT_ETIKET["oot"]
    kalan_konum = np.flatnonzero((~oot).to_numpy())
    for ad, _oran in oranlar:
        etiket[kalan_konum[secim[ad]]] = SPLIT_ETIKET[ad]

    b["kalici"] = "kolon"
    b["split_kolon"] = SPLIT_KOLON
    b.pop("test_kimlikleri", None)
    b.pop("set_kimlikleri", None)

    yazilan = None
    if yazici is not None:
        kopya = df.copy()
        kopya[SPLIT_KOLON] = etiket
        try:
            yazilan = yazici(kopya)
        except Exception as e:
            raise AdimHatasi(
                "Bölmeyi kalıcı hale getiremedim: %s kolonu veri setine "
                "yazılamadı (%s). Sızıntı sınırını garanti edemediğim için "
                "adımı tamamlamıyorum." % (SPLIT_KOLON, str(e)[:140]))
    b["split_dataset"] = yazilan
    b.pop("split_dosya", None)
    b.pop("split_satir", None)
    if yazilan:
        notlar.append("Bölme %s veri setine kalıcı %s kolonu olarak yazıldı."
                      % (yazilan, SPLIT_KOLON))
    elif yedek_dosya:
        # PLATFORM KOPYASI DATASET DEGILSE. AMP_VERISETI
        # akista tanimli degilse klasordeki CSV'ye dusuyor ve kaynak
        # olmuyor. Girdi tablosuna yazmak yasak
        # oldugu icin etiketler calismanin KENDI klasorune tek kolon olarak
        # kaydedilir; setler() satir sirasiyla eslestirir.
        if dosya_yaz(yedek_dosya, pd.DataFrame({SPLIT_KOLON: etiket})):
            b["split_dosya"] = yedek_dosya
            b["split_satir"] = int(len(df))
            notlar.append("Bölme etiketleri çalışma klasörüne kaydedildi "
                          "(%s); girdi tablonuza dokunulmadı."
                          % hafiza_goster(yedek_dosya))
    if not yazilan and not b.get("split_dosya"):
        raise AdimHatasi(
            "Bölmeyi kalıcı hale getiremedim: kimlik kolonu yok ve bölme "
            "etiketleri ne veri setine ne de çalışma klasörüne yazılabildi. "
            "%s adımında bir kimlik kolonu belirtirseniz bölme "
            "kimlik üzerinden sabitlenebilir." % akis_atif.adim("tanimlar", durum))

    # _SPLIT bir degisken degildir; degisken havuzunun disinda kalmali.
    durum["haric_kolonlar"] = sorted(
        set(durum.get("haric_kolonlar") or []) | {SPLIT_KOLON})
    durum["bolme"] = b
    s = _setler_etiket(pd.Series(etiket, index=df.index), df)
    eg, te = _bitir(durum, s, notlar)
    return eg, te, notlar


def _bitir(durum, s, notlar):
    """Set sayimlarini duruma yazar, kucuk setleri bildirir; (egitim, test).

    bolme_hazirla'nin uc yolu da ayni sayimi ve ayni uyariyi uretmeli; tek
    yerde tutulmazsa yollardan biri sessizce eksik kalir."""
    b = durum["bolme"]
    test_tanim = bolme_ayarlari(durum)["test_tanim"]
    b["satir"] = {ad: int(s[ad].sum()) for ad in SET_ADLARI}
    # Yeni bolme: 02.1'de satir cikarilinca tutulan ilk sayim gecersiz.
    b.pop("satir_ilk", None)
    b.pop("satir_cikan", None)
    # train_satir / test_satir: ust serit, senaryo konfigi ve eski oturum
    # dosyalari bu iki adi okur.
    b["train_satir"] = b["satir"]["egitim"]
    b["test_satir"] = b["satir"]["test"]
    for ad in SET_ADLARI:
        n = b["satir"][ad]
        if 0 < n < MIN_SET_SATIR:
            notlar.append("%s seti yalnızca %s satır; %s satırın altındaki "
                          "sette ölçüm güvenilir değil."
                          % (set_basligi(ad, test_tanim), _sayi(n),
                             _sayi(MIN_SET_SATIR)))
    return s["egitim"], s["test"]


# ===========================================================================
# CV KATLARI
# ===========================================================================
def _kfold_katlari(idx, y, gruplar, a, notlar):
    """kfold katlari. Doner: [(egitim_idx, dogrulama_idx), ...] ya da [].

    Gruplu kat GEREKIYORSA ve kurulamiyorsa BOS doner: gruplamayi atlamak
    ayni musteriyi hem kat-egitiminde hem kat-dogrulamasinda birakir ve
    AUC'yi sessizce sisirir. Sessizce gruplamasiz devam EDILMEZ."""
    from sklearn.model_selection import GroupKFold, KFold, StratifiedKFold

    kat = a["kat"]
    katmanli = bool(a["katmanla"]) and y is not None and int(y.nunique()) == 2

    if gruplar is not None:
        benzersiz = int(pd.Series(gruplar).nunique())
        if benzersiz < 2:
            notlar.append("Kimlik bazlı çapraz doğrulama için yeterli farklı kimlik yok "
                          "(%s); çapraz doğrulama kapatıldı." % _sayi(benzersiz))
            return []
        if benzersiz < kat:
            notlar.append("Farklı kimlik sayısı (%s) kat sayısından az; "
                          "kat sayısı %s'e düşürüldü."
                          % (_sayi(benzersiz), _sayi(benzersiz)))
            kat = benzersiz
        if katmanli:
            try:
                from sklearn.model_selection import StratifiedGroupKFold
                bolucu = StratifiedGroupKFold(
                    n_splits=kat, shuffle=True, random_state=a["seed"])
                return [(idx[tr], idx[dg]) for tr, dg
                        in bolucu.split(np.zeros(len(idx)), y, gruplar)]
            except Exception:
                # Katmanlama gruplamadan VAZGECMEK icin gerekce degil:
                # gruplamasiz katmanli kat sizdirir, katmansiz gruplu kat
                # sizdirmaz. Katmanlamadan vazgecip gruplamayi koruyoruz.
                notlar.append("Katmanlı gruplu kat kurulamadı; kat sayısı "
                              "korunarak yalnızca gruplama uygulandı "
                              "(hedef oranı katlar arasında dalgalanabilir).")
        try:
            bolucu = GroupKFold(n_splits=kat)
            return [(idx[tr], idx[dg]) for tr, dg
                    in bolucu.split(np.zeros(len(idx)), y, gruplar)]
        except Exception as e:
            notlar.append("Kimlik bazlı çapraz doğrulama kurulamadı (%s); ÇAPRAZ "
                          "DOĞRULAMA KAPATILDI. "
                          "Gruplamayı atlayıp devam etmek aynı kimliği hem "
                          "parça eğitiminde hem doğrulamasında bırakır ve "
                          "başarımı olduğundan yüksek gösterir."
                          % str(e)[:80])
            return []

    if katmanli:
        en_kucuk = int(y.value_counts().min())
        if en_kucuk < kat:
            notlar.append("Az görülen sınıftan yalnızca %s satır var; "
                          "kat sayısı %s'e düşürüldü."
                          % (_sayi(en_kucuk), _sayi(max(en_kucuk, 2))))
            kat = max(en_kucuk, 2)
        bolucu = StratifiedKFold(n_splits=kat, shuffle=True,
                                 random_state=a["seed"])
        return [(idx[tr], idx[dg]) for tr, dg
                in bolucu.split(np.zeros(len(idx)), y)]

    bolucu = KFold(n_splits=kat, shuffle=True, random_state=a["seed"])
    return [(idx[tr], idx[dg]) for tr, dg in bolucu.split(np.zeros(len(idx)))]


def _zaman_katlari(ds, idx, a, notlar):
    """Walk-forward: her kat onceki donemlerde egitilir, SONRAKI donemde
    dogrulanir. Gelecegi gorup gecmisi tahmin etmek modelin gercek kullanim
    kosulu degildir."""
    donemler = donem_sirala(pd.unique(ds.dropna()).tolist())
    if len(donemler) < 2:
        notlar.append("Zaman sıralı çapraz doğrulama için en az iki dönem gerekiyor; "
                      "eğitim setinde %s dönem var. Çapraz doğrulama kapatıldı."
                      % _sayi(len(donemler)))
        return []

    kat = a["kat"]
    if len(donemler) < kat + 1:
        kat = len(donemler) - 1
        notlar.append("Eğitim setinde %s dönem var; %s parçalı zaman sıralı çapraz "
                      "doğrulama "
                      "kurulamadığı için parça sayısı %s'e düşürüldü."
                      % (_sayi(len(donemler)), _sayi(a["kat"]), _sayi(kat)))

    katlar_ = []
    for i in range(len(donemler) - kat, len(donemler)):
        egitim_d = set(donemler[:i])
        dogrulama_d = {donemler[i]}
        tr = idx[ds.isin(egitim_d).to_numpy()]
        dg = idx[ds.isin(dogrulama_d).to_numpy()]
        if len(tr) and len(dg):
            katlar_.append((tr, dg))
    return katlar_


def katlar(durum, df, y=None):
    """CV katlarini uretir. Doner: (katlar, notlar)

    katlar: [(egitim_idx, dogrulama_idx), ...] - df.index degerleri.
    YALNIZCA `egitim` satirlari uzerinde calisir; val, test ve OOT hicbir
    katta gorunmez.

    Bos liste = CV YOK. Nedeni notlar'da yazar ve durum["bolme"]["cv_etkin"]
    False'a cekilir. `birim="kimlik"` iken gruplu kat kurulamazsa CV
    KAPATILIR; sessizce gruplamasiz devam EDILMEZ, cunku gruplamasiz kat
    ayni musteriyi iki tarafta birden birakip AUC'yi sisirir.

    Kullanicinin sectigi `cv` degeri DEGISTIRILMEZ; form ne sectiyse onu
    gostermeye devam eder, yaninda neden calismadigi yazar."""
    a = bolme_ayarlari(durum)
    b = dict(durum.get("bolme") or {})
    notlar = []

    def _kapat(neden):
        if neden:
            notlar.append(neden)
        b["cv_etkin"] = False
        b["cv_notlari"] = list(notlar)
        durum["bolme"] = b
        return [], notlar

    if a["cv"] == "yok":
        return _kapat(None)

    s = setler(durum, df)
    eg = s["egitim"]
    idx = df.index[eg.to_numpy()]
    if len(idx) < MIN_SET_SATIR:
        return _kapat("Eğitim setinde %s satır var; çapraz doğrulama için yetersiz."
                      % _sayi(len(idx)))

    hedef = (durum.get("meta") or {}).get("target")
    if y is None and hedef and hedef in df.columns:
        y = pd.to_numeric(df[hedef], errors="coerce")
    if y is not None:
        y = pd.Series(y, index=df.index).loc[idx]
        # Hedefi NaN satir katmanlamayi da metrigi de bozar; kat disinda kalir.
        gecerli = y.notna().to_numpy()
        if not gecerli.all():
            idx = idx[gecerli]
            y = y[gecerli]
        if len(idx) < MIN_SET_SATIR:
            return _kapat("Hedefi dolu eğitim satırı sayısı çapraz doğrulama için yetersiz "
                          "(%s)." % _sayi(len(idx)))
        y = (y > 0).astype(int) if int(y.nunique()) <= 2 else y
        if int(y.nunique()) < 2:
            return _kapat("Eğitim setinde hedefin tek sınıfı kaldı; çapraz "
                          "doğrulama kurulamadı.")

    if a["cv"] == "zaman":
        ds = _donem_metni(durum, df)
        if ds is None:
            return _kapat("Zaman sıralı çapraz doğrulama istendi ama dönem "
                          "kolonu tanımlı değil; çapraz doğrulama kapatıldı.")
        sonuc = _zaman_katlari(ds.loc[idx], idx, a, notlar)
        if not sonuc:
            return _kapat(None)
        b["cv_etkin"] = True
        b["cv_notlari"] = list(notlar)
        durum["bolme"] = b
        return sonuc, notlar

    gruplar = None
    if a["birim"] == "kimlik":
        kimlik = b.get("kimlik_kolon") or (durum.get("meta") or {}).get("id")
        if not (kimlik and kimlik in df.columns):
            return _kapat(
                "Bölme kimlik bazlı olduğu halde kimlik kolonu bu tabloda "
                "yok; kimlik bazlı parça üretilemedi ve ÇAPRAZ DOĞRULAMA "
                "KAPATILDI. Gruplamasız "
                "devam etmek aynı kimliği hem kat eğitiminde hem "
                "doğrulamasında bırakır ve başarımı şişirir.")
        gruplar = df[kimlik].astype(str).loc[idx].to_numpy()

    # TEKRARLI CAPRAZ DOGRULAMA: ayni kat sayisiyla FARKLI seed'lerle
    # birkaç tur. Tek bir bolmenin sansina bagli kalmadan olcumun
    # dayanikliligi gorulur.
    tekrar = int(a.get("tekrar") or 1)
    sonuc = []
    try:
        for tur in range(max(tekrar, 1)):
            # Her turun seed'i ana seed'den TURETILIYOR: kullanici tek
            # sayi veriyor, butun calisma yine tekrar uretilebilir
            # kaliyor.
            tur_a = dict(a)
            seedler = a.get("seedler") or []
            tur_a["seed"] = int(seedler[tur]) if tur < len(seedler) \
                else int(a["seed"]) + tur
            parca = _kfold_katlari(idx, y, gruplar, tur_a,
                                   notlar if tur == 0 else [])
            if not parca:
                sonuc = parca if tur == 0 else sonuc
                break
            sonuc.extend(parca)
    except Exception as e:
        return _kapat("Çapraz doğrulama parçaları üretilemedi (%s); çapraz "
                      "doğrulama kapatıldı."
                      % str(e)[:100])
    if not sonuc:
        return _kapat(None)
    if tekrar > 1:
        notlar.append("Çapraz doğrulama %s farklı bölmeyle tekrarlandı; "
                      "toplam %s kat üretildi."
                      % (_sayi(tekrar), _sayi(len(sonuc))))

    b["cv_etkin"] = True
    b["cv_notlari"] = list(notlar)
    durum["bolme"] = b
    return sonuc, notlar


# Formdan gelebilecek alanlar. Beyaz liste: gelen govde durum["bolme"]'ye
# oldugu gibi yazilsaydi istemci "kalici" ya da "test_kimlikleri" gonderip
# hic hesaplanmamis bir bolmeyi hesaplanmis gibi gosterebilirdi.
BOLME_FORM_ALANLARI = ("test_tanim", "katmanla", "segment_katmanla", "val_var",
                       "val_oran", "val_taban", "test_oran", "cv", "kat", "oot_adet",
                       "oot_tanim", "seed", "seed_tur", "tekrar", "gap",
                       "oot_deger", "train_kullanimi", "seedler")

# Bolme degistiginde kalici kayit GECERSIZDIR; yeniden hesaplanana kadar
# eski setler dolasimda kalmamali.
BOLME_KALICI_ALANLARI = ("kalici", "set_kimlikleri", "test_kimlikleri",
                         "split_kolon", "split_dataset", "split_dosya",
                         "split_satir", "kimlik_kolon",
                         "hazir_kolonlar",
                         "satir", "train_satir", "test_satir",
                         "oot_donemleri", "cv_etkin", "cv_notlari")


def _seed_listesi(ham):
    """"42, 43, 44" ya da [42, 43, 44] -> [42, 43, 44]; bos/gecersiz -> []."""
    if ham is None:
        return []
    parcalar = ham if isinstance(ham, (list, tuple)) else \
        re.split(r"[,;\s]+", str(ham))
    cikti = []
    for x in parcalar:
        try:
            v = int(str(x).strip())
        except (TypeError, ValueError):
            continue
        if v not in cikti:
            cikti.append(v)
    return cikti[:TEKRAR_EN_COK]


def bolme_kaydet(durum, gelen):
    """Formdan gelen bolme ayarlarini duruma yazar.

    Doner: {"tamam": bool, "bolme": {...}, "ozet": "...", "uyarilar": [...]}
    ya da {"tamam": False, "hata": "..."}

    Ayar degisince kalici kayit SILINIR: eski kimlik listesi/SPLIT kolonu
    yeni ayarlarin uretecegi setleri tarif etmiyor. Kullanici "Bölme
    Stratejisi" adimini yeniden calistirana kadar setler() acikca durur -
    yeni ayarlarla eski setleri kullanmaktansa hesaplamayi durdurmak dogru.
    """
    if not isinstance(gelen, dict):
        return {"tamam": False, "hata": "Bölme ayarları beklenen biçimde "
                                        "gelmedi."}
    b = dict(durum.get("bolme") or {})
    gelen = dict(gelen)

    # SECIM LISTESI DEGERLERI. On yuz listeden secilmis bir ANAHTAR
    # gonderir ("son:2", "0.20", "5"); burada tek yerde cozulur. Ham
    # sayilar da kabul edilir.
    if isinstance(gelen.get("oot_adet"), str) and gelen["oot_adet"]:
        cozum = test_donem_coz(gelen["oot_adet"], durum)
        if cozum is None:
            return {"tamam": False,
                    "hata": "Seçilen test dönemi tanınmadı: %s"
                            % gelen["oot_adet"]}
        gelen["oot_tanim"] = cozum
        gelen["oot_adet"] = cozum["adet"]
    for oran_alani in ("test_oran", "val_oran"):
        if isinstance(gelen.get(oran_alani), str):
            gelen[oran_alani] = _orana_yuvarla(gelen[oran_alani])
    if "kat" in gelen:
        gelen["kat"] = min(_tam_sayi(gelen["kat"], 5, KAT_EN_AZ), KAT_EN_COK)
    if "tekrar" in gelen:
        gelen["tekrar"] = min(_tam_sayi(gelen["tekrar"], 1, 1), TEKRAR_EN_COK)
    # Seed listesi verildiyse tekrar sayisi listenin uzunlugudur; tek
    # seed'lik liste "liste yok" sayilir (ana seed'den turetilir).
    if "seedler" in gelen:
        liste = _seed_listesi(gelen["seedler"])
        gelen["seedler"] = liste if len(liste) >= 2 else []
        if gelen["seedler"]:
            gelen["tekrar"] = len(gelen["seedler"])
    if "gap" in gelen:
        gelen["gap"] = min(_tam_sayi(gelen["gap"], 0, 0), GAP_EN_COK)
    # IKI SECENEKLI LISTE: on yuz "kullan" / "koru" gibi anahtarlar
    # gonderir; bool degerler de kabul edilir.
    if isinstance(gelen.get("val_var"), str):
        gelen["val_var"] = gelen["val_var"] == "kullan"
    if "val_taban" in gelen and gelen["val_taban"] not in VAL_TABANLARI:
        gelen.pop("val_taban")
    if isinstance(gelen.get("katmanla"), str):
        gelen["katmanla"] = gelen["katmanla"] == "koru"
    if isinstance(gelen.get("segment_katmanla"), str):
        gelen["segment_katmanla"] = gelen["segment_katmanla"] == "koru"

    for k in BOLME_FORM_ALANLARI:
        if k in gelen:
            b[k] = gelen[k]

    # train_kullanimi kullanicinin gordugu TEK alan; val_var ve cv onun
    # turevi. Ikisi ayni govdede gelirse ACIK olan (val_var/cv) kazanir:
    # panelde ince ayar yapan kullanici hazir secenegi bilerek bozuyordur.
    kul = gelen.get("train_kullanimi")
    if kul in TRAIN_KULLANIMI:
        esleme = TRAIN_KULLANIMI[kul]
        if "val_var" not in gelen:
            b["val_var"] = esleme["val_var"]
        if "cv" not in gelen:
            b["cv"] = esleme["cv"]
    b.pop("train_kullanimi", None)      # turetilir, saklanmaz
    durum["bolme"] = b

    try:
        a = bolme_ayarlari(durum)
    except Exception as e:
        durum["bolme"] = dict(durum.get("bolme") or {})
        return {"tamam": False,
                "hata": "Bölme ayarları okunamadı: %s" % str(e)[:140]}

    # Cozulen degerler yaziliyor: kullanici "kimlik" sectiyse ama kimlik
    # kolonu yoksa formda da uygulamada da "satir" gorunmeli.
    for k in ("test_tanim", "tur", "birim", "katmanla", "segment_katmanla",
              "val_var", "val_oran", "val_taban",
              "test_oran", "cv", "kat", "oot_adet", "oot_tanim", "seed",
              "seed_tur", "tekrar", "gap"):
        b[k] = a[k]
    b.pop("oot_var", None)
    for k in BOLME_KALICI_ALANLARI:
        b.pop(k, None)
    durum["bolme"] = b

    return {"tamam": True, "bolme": b, "ozet": bolme_ozeti(durum),
            "uyarilar": bolme_uyarilari(durum)}


# Veri bu satir sayisinin uzerindeyse capraz dogrulama yerine tek bir
# dogrulama seti oneriliyor: parca sayisi kadar egitim, buyuk tabloda
# adim suresini katlar ve ayri bir dogrulama seti zaten yeterince buyuk
# olur. Altindaki tablolarda capraz dogrulama daha guvenilir cunku tek
# bir dogrulama parcasi cok kucuk kalir.
ONERI_CAPRAZ_SINIRI = 200000

# Zamansal test icin gereken EN AZ donem sayisi: biri teste gidecek,
# geriye egitim icin en az biri kalmali.
ONERI_EN_AZ_DONEM = 2


# ===========================================================================
# SECIM LISTELERI
# ---------------------------------------------------------------------------
# SOMUT secenekler: "Son dönem (202412)". Secenekler verinin kendisinden
# uretiliyor, yani yalnizca YAPILABILIR olanlar listede. Tek secenek kaliyorsa acilir liste degil SABIT metin
# gosteriliyor - tiklayinca tek satir cikan bir liste, secim varmis
# izlenimi verir.
# ===========================================================================

def _secenek(anahtar, etiket, aciklama=""):
    return {"anahtar": str(anahtar), "etiket": etiket, "aciklama": aciklama}


def test_donem_secenekleri(durum):
    """Zamansal testte secilebilecek SOMUT donem kumeleri.

    "Son N dönem" secenekleri: N en fazla (donem sayisi - 1) olabilir,
    egitime en az bir donem kalmali. Ustune tek tek donemler eklenmiyor;
    tek bir ortadaki donemi test yapmak zamansal bolmenin amacina
    (gelecegi tahmin) aykiri."""
    donemler = [str(x) for x in (durum.get("_donemler") or [])]
    if len(donemler) < 2:
        return []
    secenekler = []
    for n in range(1, len(donemler)):
        secilen = donemler[-n:]
        if n == 1:
            etiket = "Son dönem (%s)" % secilen[0]
        elif n <= 3:
            etiket = "Son %d dönem (%s)" % (n, ", ".join(secilen))
        else:
            etiket = "Son %d dönem (%s – %s)" % (n, secilen[0], secilen[-1])
        kalan = len(donemler) - n
        secenekler.append(_secenek(
            "son:%d" % n, etiket,
            "Eğitime %s dönem kalır." % _sayi(kalan)))
    return secenekler


def test_donem_anahtari(a):
    """Cozulmus ayarlardan secim listesinin anahtari."""
    t = a.get("oot_tanim") or {}
    if t.get("tur") == "secili" and t.get("deger") not in (None, ""):
        return "donem:%s" % t["deger"]
    return "son:%d" % int(t.get("adet") or 1)


def test_donem_coz(anahtar, durum):
    """Secim anahtarindan oot_tanim sozlugu. Taninmazsa None."""
    ham = str(anahtar or "").strip()
    donemler = [str(x) for x in (durum.get("_donemler") or [])]
    if ham.startswith("son:"):
        try:
            n = int(ham[4:])
        except ValueError:
            return None
        en_fazla = max(len(donemler) - 1, 1)
        n = max(1, min(n, en_fazla))
        return {"tur": "son_donem", "deger": None, "adet": n}
    if ham.startswith("donem:"):
        deger = ham[6:]
        if donemler and deger not in donemler:
            return None
        return {"tur": "secili", "deger": deger, "adet": 1}
    return None


# Test / deneme payi icin hazir oranlar.
ORAN_SECENEKLERI = (0.10, 0.15, 0.20, 0.25, 0.30)
KAT_SECENEKLERI = (3, 5, 10)
# Parca sayisinin MATEMATIKSEL siniri: 2'den az parca capraz dogrulama
# degil, 20'den fazlasi her katta avuc ici kadar veri birakir.
KAT_EN_AZ = 2
KAT_EN_COK = 20
# Tekrarli capraz dogrulamada en fazla kac tur. Ustu egitim suresini
# carpanla buyutuyor ve olcumu daha dogru yapmiyor.
TEKRAR_EN_COK = 20
# Zamansal bolmede atlanacak en fazla donem.
GAP_EN_COK = 12


# Oran ve parca sayisi serbest yazilir; aralik asagidaki sabitlerde.


# Oranin kabul edildigi ARALIK. Sinir yalnizca MATEMATIKSEL olan: %0 hic
# sinav birakmaz, %100 hic egitim birakmaz.
ORAN_EN_AZ = 0.01
ORAN_EN_COK = 0.99


def _orana_yuvarla(deger, yedek=0.20):
    """Gelen orani kabul edilen araliga kirpar.

    Listeye OTURTMAZ: kullanici %23 yazdiysa %25'e cekmek, ekranda
    yazdigindan baska bir bolme uygulamak olurdu. Yalnizca aralik
    disina tasan ve okunamayan degerler duzeltiliyor."""
    try:
        x = float(deger)
    except (TypeError, ValueError):
        return yedek
    # Yuzde olarak gelmis olabilir ("20" -> 0.20). 1'den buyuk her deger
    # yuzde sayilir; 1.0 zaten gecersiz (egitime satir kalmaz).
    if x > 1.0:
        x = x / 100.0
    return max(ORAN_EN_AZ, min(ORAN_EN_COK, round(x, 4)))


# ===========================================================================
# BOLME SATIRLARI - iki kartin ORTAK iskeleti
# ---------------------------------------------------------------------------
# Iki kart YAN YANA duruyor ve IKISI DE AYNI SATIRLARI tasiyor:
#   sol  (Önerilen) -> satirin DEGERI, salt okunur
#   sag  (Özel)     -> ayni satirin KONTROLU, secilebilir
# Satirlar tek listeden uretildigi icin iki kart HER ZAMAN hizali kalir.
# Ayri ayri yazilsalardi biri degistiginde digeri sessizce kayardi.
#
# "alanlar": o satirin hangi form alanlarindan olustugu. Bir satir birden
# fazla kontrol tasiyabilir (dönüşümlü deneme = yöntem + parça sayısı).
# ---------------------------------------------------------------------------
# BOLME KARTININ ICERIGI
# ---------------------------------------------------------------------------
# Ana ekranda kullanici UC SEYI anlamali: ne seçiyorum -> sistem ne
# öneriyor -> ben ne seçtim. Geri kalan her sey ikinci katmanda:
#   1. Her satirin yaninda "?" -> EN FAZLA IKI SATIRLIK ipucu
#   2. En altta "Detaylar ve Terimler" -> kapsamli anlatim, varsayilan
#      KAPALI
#   3. KOSULLU GORUNURLUK: karsiligi olmayan satir hic cizilmez.
BOLME_BOLUMLERI = (
    {"anahtar": "oot", "baslik": "Validasyon (OOT)"},
    {"anahtar": "dogrulama", "baslik": "Test (OOS)"},
    {"anahtar": "kural", "baslik": "Hedef Dağılımı"},
    {"anahtar": "tekrar", "baslik": "Tekrarlanabilirlik"},
)

# Her satir: anahtar, etiket, bolum, alanlar, (varsa) kosul / salt.
#
# KOSUL: satirin GORUNME kosulu. Karsiligi olmayan satir hic cizilmez -
# "her seyi destekleyip basit gorunmenin" yolu bu.
# On yuz taslaktan aninda hesapliyor, sunucuya gidip gelmeden.
BOLME_SATIRLARI = (
    {"anahtar": "test_tanim", "etiket": "Ayrım Yöntemi",
     "bolum": "oot", "alanlar": ("test_tanim",)},
    {"anahtar": "donem_kolon", "etiket": "Dönem Kolonu",
     "bolum": "oot", "alanlar": (), "salt": "donem_kolon",
     "kosul": {"alan": "test_tanim", "degerler": ("zamansal",)}},
    {"anahtar": "test_donem", "etiket": "Validasyon (OOT) Dönemi",
     "bolum": "oot", "alanlar": ("oot_adet",),
     "kosul": {"alan": "test_tanim", "degerler": ("zamansal",)}},
    {"anahtar": "gap", "etiket": "Ara Dönem (Gap)",
     "bolum": "oot", "alanlar": ("gap",),
     "kosul": {"alan": "test_tanim", "degerler": ("zamansal",)}},
    {"anahtar": "test_boyut", "etiket": "Validasyon (OOT) Büyüklüğü",
     "bolum": "oot", "alanlar": ("test_oran",),
     "kosul": {"alan": "test_tanim", "degerler": ("rastgele",)}},

    {"anahtar": "val_var", "etiket": "Test (OOS) Seti",
     "bolum": "dogrulama", "alanlar": ("val_var",)},
    {"anahtar": "val_oran", "etiket": "Test (OOS) Büyüklüğü",
     "bolum": "dogrulama", "alanlar": ("val_oran",),
     "kosul": {"alan": "val_var", "degerler": (True,)}},
    {"anahtar": "val_taban", "etiket": "Test (OOS) Payı Neye Göre",
     "bolum": "dogrulama", "alanlar": ("val_taban",),
     "kosul": {"alan": "val_var", "degerler": (True,)},
     "kosul2": {"alan": "test_tanim", "degerler": ("rastgele",)}},
    {"anahtar": "cv", "etiket": "Çapraz Doğrulama",
     "bolum": "dogrulama", "alanlar": ("cv",)},
    {"anahtar": "kat", "etiket": "Kat Sayısı",
     "bolum": "dogrulama", "alanlar": ("kat",),
     "kosul": {"alan": "cv", "degerler": ("kfold", "zaman")}},

    {"anahtar": "katmanla", "etiket": "Hedef Dağılımı",
     "bolum": "kural", "alanlar": ("katmanla",)},
    # Yalnizca segment kolonu tanimliysa listelenir (akis_panel.bolme_satirlari).
    {"anahtar": "segment_katmanla", "etiket": "Segment Dağılımı",
     "bolum": "kural", "alanlar": ("segment_katmanla",),
     "kosul": {"alan": "katmanla", "degerler": (True,)}},

    {"anahtar": "seed_tur", "etiket": "Bölme Yaklaşımı",
     "bolum": "tekrar", "alanlar": ("seed_tur",)},
    {"anahtar": "seed", "etiket": "Seed",
     "bolum": "tekrar", "alanlar": ("seed",)},
    {"anahtar": "tekrar", "etiket": "Tekrar Sayısı",
     "bolum": "tekrar", "alanlar": ("tekrar",),
     "kosul": {"alan": "seed_tur", "degerler": ("coklu",)}},
    {"anahtar": "seedler", "etiket": "Kullanılacak Seed'ler",
     "bolum": "tekrar", "alanlar": ("seedler",),
     "kosul": {"alan": "seed_tur", "degerler": ("coklu",)}},
)

# ---------------------------------------------------------------------------
# SATIR BILGILERI  -  her satirin yanindaki "i" simgesinde acilan metin
# ---------------------------------------------------------------------------
# HIC BILMEYEN ICIN YAZILDI: terim ne demek, bu ayar
# neyi degistirir, hangi secenek ne zaman mantikli. Kisa satir etiketi
# yetmedigi yerde kullanici fareyi "i"ye getirip okuyor; ekranda
# yardim dokumani gibi surekli metin durmuyor.
BOLME_SATIR_BILGI = {
    "test_tanim": (
        "Validasyon (OOT) seti, modelin hiç görmediği ve sonunda not aldığı "
        "kayıtlardır; eğitimde asla kullanılmaz.\n\n"
        "Zamansal: eski dönemler eğitimde, en yeni dönemler Validasyon (OOT) "
        "setinde kalır. Gerçek hayattaki kullanıma en yakın ölçüm budur: "
        "model geçmişten öğrenir, gelecekte sınanır. Dönem kolonu "
        "gerektirir.\n\n"
        "Rastgele: kayıtlar zamana bakılmadan rastgele ayrılır. Dönem "
        "bilgisi yoksa ya da veri tek döneme aitse kullanılır. "
        + OOS2_ACIKLAMA),
    "donem_kolon": (
        "Kayıtların hangi döneme (ay, çeyrek gibi) ait olduğunu söyleyen "
        "kolon. Zamansal bölme bu kolona göre yapılır. {kolon_rolleri} "
        "adımında seçildi; burada değiştirilmez."),
    "test_donem": (
        "Hangi dönemlerin Validasyon (OOT) olacağı. «Son 1 dönem» seçilirse en "
        "yeni dönem Validasyon (OOT), öncekilerin tamamı eğitim olur. Daha "
        "fazla dönem ölçümü güçlendirir ama eğitime daha az veri bırakır."),
    "gap": (
        "Eğitim ile Validasyon (OOT) dönemleri arasında hiçbir sete girmeyen "
        "boşluk.\n\n"
        "Neden gerekir: hedef genellikle «sonraki N ayda temerrüt» gibi "
        "ileriye bakan bir pencereyle tanımlanır. Eğitimin son dönemi ile "
        "testin ilk dönemi aynı geleceğe bakar; arada boşluk bırakmak "
        "modelin test cevabını eğitimden «görmesini» engeller. Pencere "
        "kaç dönemse boşluk o kadar seçilir."),
    "test_boyut": (
        "Rastgele bölmede kayıtların yüzde kaçı Validasyon (OOT) olsun. %20 "
        "yaygın ölçü: test yeterince büyük, eğitime de yeterince kayıt "
        "kalıyor. Küçük veri setinde %30, çok büyükte %10 da olabilir."),
    "val_var": (
        "Test (OOS) seti, eğitim verisinden ayrılan ve model ayarlarını "
        "(hangi algoritma, hangi parametreler, ne zaman durulacağı) seçmek "
        "için kullanılan ara settir.\n\n"
        "Validasyon (OOT) seti bu iş için kullanılamaz: model ayarları ona "
        "göre seçilirse o set artık «görülmemiş» olmaz ve sonuç iyimser "
        "çıkar. Veri büyükse (on binlerce kayıt) ayrı bir Test (OOS) seti "
        "önerilir; küçükse veri harcamamak için çapraz doğrulama tercih "
        "edilir."),
    "val_oran": (
        "Test (OOS) setinin büyüklüğü. Payın neye göre olduğu bir alttaki "
        "satırda seçilir: Validasyon (OOT) %20 ve Test (OOS) %20 iken "
        "«Kalan eğitimden» seçilirse kalan %80'in %20'si Test (OOS) olur "
        "(Train %64, Test %16); «Toplam veriden» seçilirse verinin %20'si "
        "Test (OOS) olur (Train %60, Test %20). Zamansal bölmede Test (OOS), "
        "eğitim dönemlerinin içinden ayrılır."),
    "val_taban": (
        "Test (OOS) büyüklüğünün neye göre hesaplanacağı.\n\n"
        "Kalan eğitimden: önce Validasyon (OOT) ayrılır, Test (OOS) kalan "
        "eğitim havuzunun yüzdesi kadardır. Örnek: 10.000 kayıt, Validasyon "
        "%20 (2.000), Test havuzun %20'si: Test 1.600, Train 6.400.\n\n"
        "Toplam veriden: Test (OOS) bütün verinin yüzdesi kadardır. Aynı "
        "örnekte Test 2.000, Train 6.000.\n\n"
        "Kartın üstündeki çubuğun altında eğitim havuzunun nasıl bölündüğü "
        "iki türlü de yazar."),
    "cv": (
        "Çapraz doğrulama (cross-validation, CV): eğitim verisini birkaç "
        "parçaya böler, her turda bir parçayı dışarıda bırakıp kalanla "
        "model kurar ve dışarıda kalan parçada ölçer. Turların ortalaması "
        "tek bir bölmenin şansına bağlı kalmayan, daha güvenilir bir "
        "ölçüm verir.\n\n"
        "Yok: yapılmaz; Test (OOS) seti varsa ölçüm oradan gelir.\n"
        "Stratified K-Fold: parçalar eşit büyüklükte ve her parçada hedef "
        "oranı (örneğin temerrüt oranı) aynı tutulur. Seyrek hedeflerde "
        "bir parçanın hedefsiz kalmasını önler.\n"
        "Zaman sıralı: parçalar dönem sırasıyla ayrılır, her turda geçmişle "
        "öğrenip sonraki dönemde ölçülür. Dönem kolonu gerektirir."),
    "kat": (
        "Çapraz doğrulamada verinin kaç parçaya (kat, fold) bölüneceği. "
        "5 kat: veri 5'e bölünür, 5 tur yapılır, her turda %80 eğitim %20 "
        "ölçüm.\n\n"
        "Kat arttıkça ölçüm daha kararlı olur ama süre o oranda uzar "
        "(10 kat = 10 model eğitimi). 3 hızlı bir ön bakış, 5 standart, "
        "10 küçük veri setinde tercih edilir."),
    "birim": (
        "Kayıtlar tek tek mi, yoksa aynı kimliğe (örneğin aynı müşteriye) "
        "ait kayıtlar bir arada mı dağıtılsın.\n\n"
        "Kimlik: aynı müşterinin tüm kayıtları aynı sette kalır. Aksi "
        "halde müşterinin bir ayı eğitimde, diğer ayı testte olur; model "
        "o müşteriyi «ezberler» ve test sonucu gerçekte olduğundan iyi "
        "çıkar (veri sızıntısı). Kimlik kolonu tanımlıysa her zaman "
        "önerilir."),
    "bolme_kolon": (
        "Kimlik bazlı bölmede bir arada tutulacak kayıtları tanımlayan "
        "kolon (müşteri numarası gibi). {kolon_rolleri} adımında "
        "seçildi; burada değiştirilmez."),
    "segment_katmanla": (
        "Hedef dağılımı korunurken segmentler de ayrıca korunsun mu.\n\n"
        "Korunsun: katman segment × hedef olur. Her segmentin her setteki "
        "payı ve hedef oranı aynı kalır (ör. segment A verinin %30'uysa "
        "Train, Test ve Validasyon setlerinin her birinde de %30'u olur). "
        "Segment başına ayrı model ya da segment kırılımında ölçüm "
        "yapılacaksa önerilir.\n"
        "Korunmasın: yalnızca genel hedef oranı korunur; segmentlerin "
        "setlere dağılımı rastgeledir ve küçük segmentlerde setler "
        "arasında fark oluşabilir."),
    "katmanla": (
        "Hedefin oranı her sette aynı kalsın mı (stratified / katmanlı "
        "örnekleme).\n\n"
        "Korunsun: verinin %3'ü temerrütse Train (MS), Test (OOS) ve Validasyon (OOT) "
        "setlerinin her birinde de yaklaşık %3 temerrüt olur. Seyrek "
        "hedeflerde bir setin neredeyse hedefsiz kalmasını önler; "
        "sınıflandırma modellerinde standarttır.\n"
        "Korunmasın: kayıtlar hedefe bakılmadan dağıtılır. Sürekli "
        "(sayısal) hedeflerde kullanılır."),
    "seed_tur": (
        "Sabit bölme: Train (MS) / Test (OOS) / Validasyon (OOT) ayrımı ve çapraz doğrulama "
        "parçaları tek bir seed ile bir kez kurulur; her çalıştırmada aynı "
        "kayıtlar aynı sete düşer. Sonuç tekrar üretilebilir, çalışma böyle "
        "raporlanır. Standart seçim budur.\n\n"
        "Çoklu tekrar: set ayrımı yine sabittir; yalnızca ÇAPRAZ DOĞRULAMA "
        "parçaları farklı seed'lerle birkaç kez yeniden kurulur ve her "
        "turun skoru ayrı ölçülür. Amaç: «5 katlı CV'de %72 çıktı» "
        "sonucunun şansa mı bağlı olduğunu görmek; 3 tekrarda skor %70-74 "
        "arasında kalıyorsa ölçüm sağlamdır. Süre tekrar sayısı kadar "
        "uzar. Seed'ler ana seed'den türetilir ya da listeden verilir."),
    "seed": (
        "Rastgele işlemlerin başlangıç sayısı. Aynı seed, aynı veri ve aynı "
        "ayarlarla her çalıştırmada birebir aynı bölme elde edilir; bir "
        "meslektaşınız da aynı seed ile aynı sonucu görür. Sayının kendisinin "
        "bir anlamı yoktur, sabit kalması önemlidir.\n\n"
        "Çoklu tekrarda bu ana seed'dir: kullanılacak seed'ler buradan "
        "türetilir (42 → 42, 43, 44) ya da aşağıdaki listede elle verilir."),
    "tekrar": (
        "Çapraz doğrulamanın kaç farklı seed ile tekrarlanacağı. 3 tekrar × "
        "5 kat = 15 model eğitimi. Tekrar arttıkça ölçümün güven aralığı "
        "daralır, süre uzar. Seed listesi elle verildiyse tekrar sayısı "
        "listedeki seed sayısıdır."),
    "seedler": (
        "Her tekrarda kullanılacak seed. Boş bırakılırsa ana seed'den "
        "türetilir (ana seed 42, 3 tekrar → 42, 43, 44). Belirli seed'lerle "
        "çalışmak isterseniz virgülle ayırarak yazın: 42, 7, 2024. Yazdığınız "
        "seed sayısı tekrar sayısını belirler."),
}

# "Detaylar ve Terimler" - TEK yerde, panelin altinda, varsayilan
# KAPALI. Satir basina "?" simgesi YOK. Sorular kullanicinin
# soracagi bicimde yazili.
BOLME_SOZLUK = (
    ("Train (MS), Test (OOS) ve Validasyon (OOT) nedir?",
     "Veri üç parçaya ayrılır. Train (MS, model sample): modelin öğrendiği "
     "kayıtlar. Test (OOS, out of sample): model ayarlarını seçmek için "
     "ayrılan, eğitimde kullanılmayan kayıtlar. Validasyon (OOT, out of "
     "time): modelin hiç görmediği, en sonda bir kez ölçüm yapılan kayıtlar; "
     "zamansal bölmede en yeni dönemlerdir. Validasyon sonucu «bu model "
     "sahada ne yapar» sorusunun cevabıdır ve model ayarlanırken ona "
     "bakılmaz. " + OOS2_ACIKLAMA),
    ("Neden ayrı bir Test (OOS) seti gerekir?",
     "Algoritma seçimi ve parametre ayarı için bir ölçüm gerekir. Bu ölçüm "
     "eğitim setinde yapılırsa model ezberi ölçülür, Validasyon (OOT) "
     "setinde yapılırsa o set artık görülmemiş sayılmaz. Test (OOS) ikisinin "
     "arasında duran, yalnızca ayar seçmek için harcanan settir. Veri "
     "küçükse aynı işi çapraz doğrulama görür."),
    ("Çapraz doğrulama (CV) nedir, ayarları ne yapar?",
     "Eğitim verisi K parçaya bölünür; K tur boyunca her seferinde bir "
     "parça dışarıda bırakılır, kalanla model kurulur, dışarıdaki parçada "
     "ölçülür. Turların ortalaması tek bir bölmenin şansına bağlı olmayan "
     "bir ölçüm verir. Kat sayısı (K) tur sayısıdır: 5 kat her turda %80 "
     "eğitim %20 ölçüm demektir. Stratified, her parçada hedef oranını "
     "korur. Zaman sıralı, parçaları dönem sırasıyla ayırır ve hep "
     "geçmişten öğrenip gelecekte ölçer."),
    ("Aynı müşterinin kayıtları nasıl dağıtılıyor?",
     "Kimlik kolonu tekil tanımlayıcıdır; dönem kolonu varsa (kimlik, "
     "dönem) tekildir. Aynı kimliğin birden fazla satırı olabiliyorsa "
     "platform bu satırları rastgele bölmede ve çapraz doğrulama "
     "parçalarında otomatik olarak bir arada tutar; ayrıca bir ayar "
     "yoktur. Aksi halde bir müşterinin bir ayı eğitimde diğer ayı "
     "Test (OOS)'ta olur, model o müşteriyi ezberler ve skor şişer (veri "
     "sızıntısı). Zamansal bölmede Validasyon (OOT) dönem bazlı ayrıldığı "
     "için aynı müşteri eski dönemleriyle eğitimde, yeni dönemiyle Validasyon (OOT)'ta "
     "bulunabilir; bu tasarım gereğidir. Kimlik, hedef ve dönem kolonları "
     "modele değişken olarak girmez."),
    ("Hedef dağılımını korumak ne demektir?",
     "Hedef sınıf oranlarının (örneğin %3 temerrüt) her sette aynı "
     "tutulmasıdır. Seyrek hedeflerde bir setin hedefsiz kalmasını önler; "
     "sektörde katmanlı (stratified) örnekleme olarak geçer."),
    ("Seed nedir?",
     "Rastgele işlemlerin başlangıç sayısı. Aynı seed ile her çalıştırmada "
     "tam olarak aynı bölme elde edilir; çalışma tekrar üretilebilir olur."),
    ("Çoklu tekrar ne zaman kullanılır?",
     "Ölçümün tek bir bölmenin şansına bağlı olduğundan şüphe edildiğinde. "
     "Çapraz doğrulama farklı seed'lerle birkaç kez tekrarlanır ve "
     "sonuçların ne kadar oynadığı görülür."),
    ("Zamansal bölme ne zaman tercih edilir?",
     "Dönem kolonu varsa hemen her zaman. Eski dönemler eğitim, en yeni "
     "dönemler Validasyon (OOT) olur; model gerçek kullanımdaki gibi geçmişten "
     "öğrenip gelecekte sınanır. Rastgele bölme, dönem bilgisi olmayan ya "
     "da tek döneme ait verilerde kullanılır; o zaman Validasyon (OOT) "
     "seti rastgele ayrılır."),
    ("Ara dönem (gap) ne işe yarar?",
     "Eğitim ile Validasyon (OOT) dönemleri arasında hiçbir sete "
     "girmeyen boşluktur. "
     "Hedef ileriye bakan bir pencereyle (sonraki 12 ayda temerrüt gibi) "
     "tanımlıysa eğitimin son dönemi ile testin ilk dönemi aynı geleceği "
     "paylaşır; boşluk bu paylaşımı engeller."),
)


def bolme_satir_degeri(anahtar, a, durum=None):
    """Bir satirin OKUNABILIR degeri. Hem önerilen kartta hem HAZIRLIK
    ozetinde ayni cumle cikiyor: iki yerde ayri yazilirsa biri eskir."""
    m = (durum or {}).get("meta") or {}
    donemler = [str(x) for x in ((durum or {}).get("_donemler") or [])]

    if anahtar == "test_tanim":
        return bolme_etiket("test_tanim", a["test_tanim"])

    if anahtar == "donem_kolon":
        return m.get("donem") or "-"

    if anahtar == "test_donem":
        if a["test_tanim"] == "hazir":
            return "Veri setinde yazılı"
        adet = int((a.get("oot_tanim") or {}).get("adet") or 1)
        if donemler:
            secilen = donemler[-adet:]
            return ("Son dönem (%s)" % secilen[0]) if adet == 1 \
                else "Son %d dönem (%s – %s)" % (adet, secilen[0],
                                                 secilen[-1])
        return "Son %d dönem" % adet

    if anahtar == "gap":
        n = int(a.get("gap") or 0)
        return "Yok" if n <= 0 else "%d dönem" % n

    if anahtar == "test_boyut":
        if a["test_tanim"] == "hazir":
            return "Veri setinde yazılı"
        return "%%%d" % round(100 * float(a.get("test_oran") or 0))

    if anahtar == "train_kullanimi":
        return bolme_etiket("train_kullanimi", a["train_kullanimi"])

    if anahtar == "val_var":
        return "Kullanılıyor" if a.get("val_var") else "Kullanılmıyor"

    if anahtar == "val_oran":
        if not a.get("val_var"):
            return "-"
        return "%%%d" % round(100 * float(a.get("val_oran") or 0))

    if anahtar == "val_taban":
        if not a.get("val_var") or a.get("test_tanim") != "rastgele":
            return "-"
        return VAL_TABAN_ADI.get(a.get("val_taban"), "")

    if anahtar == "cv":
        return bolme_etiket("cv", a.get("cv"))

    if anahtar == "kat":
        if a.get("cv") == "yok":
            return "-"
        return "%d" % int(a.get("kat") or 5)

    if anahtar == "tekrar":
        return "%d" % int(a.get("tekrar") or 1)

    if anahtar == "seedler":
        return ", ".join(str(x) for x in (a.get("seedler") or [])) or "-"

    if anahtar == "birim":
        return "Kimlik" if a.get("birim") == "kimlik" else "Satır"

    if anahtar == "bolme_kolon":
        return m.get("id") or "-"

    if anahtar == "katmanla":
        return "Korunuyor" if a.get("katmanla") else "Korunmuyor"

    if anahtar == "segment_katmanla":
        return "Korunuyor" if a.get("segment_katmanla", True) else "Korunmuyor"

    if anahtar == "seed_tur":
        return bolme_etiket("seed_tur", a.get("seed_tur"))

    if anahtar == "seed":
        return str(a.get("seed", 42))

    return "-"


def bolme_kisitlari(durum):
    """Veriden dogan ve SECIMI SINIRLAYAN kosullar.

    Doner: [{"alan", "secenek", "metin"}] - hangi alanin hangi secenegi
    neden kapali.

    Uyarilardan (bkz. bolme_uyarilari) FARKI: uyari yapilan bir secimin
    sonucunu anlatir, kisit ise yapilamayacak bir secimi anlatir."""
    m = durum.get("meta") or {}
    p = durum.get("profil") or {}
    donemler = list(durum.get("_donemler") or [])
    kisitlar = []

    if not m.get("donem"):
        kisitlar.append({
            "alan": "test_tanim", "secenek": "zamansal",
            "metin": "Dönem kolonu tanımlı olmadığı için zamansal bölme "
                     "kurulamıyor; test rastgele ayrılacak."})
    elif donemler and len(donemler) < ONERI_EN_AZ_DONEM:
        kisitlar.append({
            "alan": "test_tanim", "secenek": "zamansal",
            "metin": "Dönem kolonunda tek değer var; zamansal bölme "
                     "kurulamıyor, test rastgele ayrılacak."})

    if not m.get("donem"):
        kisitlar.append({
            "alan": "cv", "secenek": "zaman",
            "metin": "Zaman sıralı çapraz doğrulama dönem kolonu gerektirir."})

    if m.get("target") and p.get("hedef_tip") == "surekli":
        kisitlar.append({
            "alan": "katmanla", "secenek": None,
            "metin": "Hedef sürekli bir değişken; hedefe göre katmanlama "
                     "her farklı değeri ayrı bir katman yapar ve test "
                     "setini boşaltır. Katmanlama kapalı öneriliyor."})
    return kisitlar


def bolme_onerisi(durum):
    """Verinin kendisinden cikan ONERILEN bolme + gerekce + ozet satirlari.

    durum["bolme"]'YE BAKMAZ. Oneri, kullanicinin onceki duzenlemesinin
    yankisi olmamali: "Özel Ayarlar"da bir seyi bozan kullanici oneriye
    geri dondugunde ayni oneriyi gormeli, kendi bozdugu ayari degil.

    Doner: {"ayarlar": {...}, "satirlar": [...], "gerekce": "...",
            "kisitlar": [...]}
    "ayarlar" dogrudan bolme_kaydet()'e verilebilir bicimdedir."""
    m = durum.get("meta") or {}
    p = durum.get("profil") or {}
    donemler = [str(x) for x in (durum.get("_donemler") or [])]
    satir = int(p.get("satir") or 0)
    kisitlar = bolme_kisitlari(durum)
    hazir = durum.get("_hazir_bolme") if isinstance(
        durum.get("_hazir_bolme"), dict) else None

    zamansal = bool(m.get("donem")) and len(donemler) >= ONERI_EN_AZ_DONEM
    # Gruplama bolme_ayarlari ile AYNI kural: kimlik var ve ayni kimligin
    # birden fazla satiri olabiliyor (donem kolonu ya da olculmus tekrar).
    kimlik = bool(m.get("id")) and (bool(m.get("donem")) or bool(
        _tam_sayi(p.get("duplicate_kimlik"), 0, 0)))
    katmanla = bool(m.get("target")) and p.get("hedef_tip") != "surekli"
    buyuk = satir >= ONERI_CAPRAZ_SINIRI
    kullanim = "val" if buyuk else "full_cv"

    # HAZIR BOLME VARSA ONERI ODUR. Tabloda zaten bir bolme duruyorsa
    # platformun ikinci ve farkli bir bolme uretmesi, daha once uretilmis
    # skorlarla karsilastirmayi imkansiz kilar.
    if hazir:
        tur = "hazir"
    elif zamansal:
        tur = "zamansal"
    else:
        tur = "rastgele"

    ayarlar = {
        "test_tanim": tur,
        "oot_adet": 1,
        "test_oran": 0.20,
        "train_kullanimi": kullanim,
        "birim": "kimlik" if kimlik else "satir",
        "katmanla": katmanla,
        "val_oran": 0.20,
        "val_taban": "egitim",
        "kat": 5,
        "oot_tanim": {"tur": "son_donem", "deger": None, "adet": 1},
        "seed": 42,
    }
    ayarlar.update(TRAIN_KULLANIMI[kullanim])

    # ---- ozet satirlari: SADECE etiket + deger --------------------------
    # Aciklamalar "Detayları göster" alaninda.
    def _satir(alan, deger, deger_metni=None):
        return {"etiket": BOLME_ALAN_BASLIK.get(alan, alan),
                "deger": deger_metni if deger_metni is not None
                         else bolme_etiket(alan, deger)}

    satirlar = [_satir("test_tanim", tur)]
    if tur == "hazir":
        sayim = hazir.get("sayim") or {}
        parcalar = []
        for ad in ("egitim", "test", "oot", "val"):
            if sayim.get(ad):
                parcalar.append("%s %s" % (set_basligi(ad, "hazir"),
                                           _sayi(int(sayim[ad]))))
        satirlar.append({"etiket": "Bölme Kolonu",
                         "deger": ", ".join(hazir.get("kolonlar") or [])})
        satirlar.append({"etiket": "Setler",
                         "deger": " · ".join(parcalar) if parcalar else "-"})
    elif tur == "zamansal":
        satirlar.append(_satir(
            "oot_adet", None,
            "Son dönem%s" % ((" (%s)" % donemler[-1]) if donemler else "")))
        satirlar.append({"etiket": "Eğitim Dönemleri",
                         "deger": "%s dönem" % _sayi(max(len(donemler) - 1, 0))})
    else:
        satirlar.append(_satir(
            "test_oran", None,
            "%%%d" % round(100 * ayarlar["test_oran"])))
    if tur != "hazir":
        satirlar.append(_satir("train_kullanimi", kullanim))
        if ayarlar["cv"] != "yok":
            satirlar.append(_satir("kat", None, "%d" % ayarlar["kat"]))
        if ayarlar["val_var"]:
            satirlar.append(_satir("val_oran", None,
                                   "%%%d" % round(100 * ayarlar["val_oran"])))
        satirlar.append(_satir("birim", ayarlar["birim"]))
        satirlar.append(_satir("katmanla", None,
                               "Açık" if katmanla else "Kapalı"))
        satirlar.append(_satir("seed", None, str(ayarlar["seed"])))

    # ---- TEK CUMLELIK ozet + DETAYDA madde madde gerekce --------------
    ozet_cumlesi = ("Bu plan; veri büyüklüğü, dönem kolonunun durumu, "
                    "hedefin dağılımı ve aynı müşterinin kaç satırda "
                    "geçtiği dikkate alınarak önerildi.")

    detaylar = []
    if tur == "hazir":
        detaylar.append(
            "Tablonuzda bölmeyi gösteren kolon zaten var (%s); yeni bir "
            "bölme üretmek yerine o kullanılıyor. Kolonlara dokunulmuyor."
            % ", ".join(hazir.get("kolonlar") or []))
    elif zamansal:
        detaylar.append(
            "Dönem kolonunda %s farklı dönem var; test en son dönemden "
            "ayrılıyor." % _sayi(len(donemler)))
    elif m.get("donem"):
        detaylar.append(
            "Dönem kolonu tek değer taşıdığı için tarihe göre ayrılamadı; "
            "test rastgele seçiliyor.")
    else:
        detaylar.append(
            "Tarih bilgisi taşıyan bir kolon olmadığı için test rastgele "
            "seçiliyor.")
    if tur != "hazir":
        if katmanla:
            detaylar.append(
                "Hedef 0/1 olduğu için hedefin oranı her iki tarafta da "
                "aynı tutuluyor.")
        if kimlik:
            detaylar.append(
                "Aynı %s değerine ait satırlar bir arada tutuluyor: bir "
                "müşterinin kayıtları hem eğitimde hem validasyonda "
                "olmuyor." % m["id"])
        if buyuk:
            detaylar.append(
                "Tablo %s satır; bu büyüklükte ayrı bir doğrulama seti "
                "yeterli, çapraz doğrulama eğitim süresini birkaç katına "
                "çıkarır." % _sayi(satir))
        elif satir:
            detaylar.append(
                "Tablo %s satır; bu büyüklükte tek bir doğrulama parçası çok "
                "küçük kalacağı için çapraz doğrulama öneriliyor."
                % _sayi(satir))

    return {"ayarlar": ayarlar, "satirlar": satirlar,
            "ozet": ozet_cumlesi, "detaylar": detaylar,
            # Eski cagiranlar icin: tek paragraf hali.
            "gerekce": " ".join([ozet_cumlesi] + detaylar),
            "kisitlar": kisitlar}


def _bolme_oran_ozeti(durum):
    """Henuz bolunmemisken BEKLENEN dagilim.

    Uc bolme turu uc ayri cumle gerektiriyor:
      hazir    - setler tabloda yazili, oran diye bir sey yok
      zamansal - test DONEM bazli ayrilir; orani onceden bilinmiyor
      rastgele - oranlar biliniyor, yaklasik satir yazilabilir"""
    a = bolme_ayarlari(durum)
    satir = (durum.get("profil") or {}).get("satir")

    if a["test_tanim"] == "hazir":
        return "Setler veri setindeki bölme kolonundan okunacak."

    val = float(a.get("val_oran") or 0.0) if a.get("val_var") else 0.0

    if a["test_tanim"] == "zamansal":
        adet = int((a.get("oot_tanim") or {}).get("adet") or 1)
        donemler = [str(x) for x in (durum.get("_donemler") or [])]
        kalan = max(len(donemler) - adet, 0)
        parcalar = ["Validasyon (OOT): son %d dönem" % adet]
        if kalan:
            parcalar.insert(0, "Train (MS): %s dönem" % _sayi(kalan))
        if val:
            parcalar.append("Test (OOS): eğitimin %%%d'i" % round(100 * val))
        return " · ".join(parcalar) + "   (satır sayıları bölme uygulanınca)"

    test = float(a.get("test_oran") or 0.0)
    val = val_payi(a)
    egitim = max(1.0 - test - val, 0.0)

    def parca(ad, oran):
        yuzde = "%%%d" % int(round(100 * oran))
        if not oran:
            return "%s -" % ad
        if not satir:
            return "%s %s" % (ad, yuzde)
        return "%s ~%s (%s)" % (ad, _sayi(int(round(satir * oran))), yuzde)

    parcalar = [parca("Train (MS)", egitim), parca("Test (OOS)", val),
                parca("Validasyon (OOT)", test)]
    return " · ".join(parcalar) + "   (satır sayıları bölme uygulanınca)"


def bolme_ozeti(durum):
    """Tek satirlik set ozeti: "eğitim 6.400 · doğrulama - · test 1.600".

    Hem adim mesaji hem panel formu ayni satiri gosteriyor; iki yerde ayri
    kurulursa biri digerinden baska bir sayi yazar."""
    b = durum.get("bolme") or {}
    sayim = b.get("satir")
    # ESKI OTURUM KORUMASI: "satir" Sozluk degilse sayim YOK sayilir ve
    # oransal ozete dusulur.
    if not isinstance(sayim, dict):
        sayim = {}
    if not sayim:
        # Ayar DEGISTIRILDIGINDE kalici bolme silinir, yani sayim kalmaz.
        # Sayim yoksa ORANDAN beklenen dagilim
        # yazilir ve bunun bir tahmin oldugu acikca soylenir.
        return _bolme_oran_ozeti(durum)
    a = bolme_ayarlari(durum)
    parcalar = []
    for ad in ("egitim", "val", "test"):
        n = sayim.get(ad)
        parcalar.append("%s %s" % (set_basligi(ad, a["test_tanim"]),
                                   _sayi(int(n)) if n else "-"))
    metin = " · ".join(parcalar)

    # Testin NASIL ayrildigi ozetin parcasi: ayni sayilar zamansal ve
    # rastgele bolmede bambaska anlam tasiyor.
    if a["test_tanim"] == "zamansal":
        donem = b.get("oot_donemleri") or b.get("test_donemleri")
        if donem:
            metin += "   (OOT dönemi: %s)" % ", ".join(str(x) for x in donem)
        else:
            adet = int(a["oot_tanim"]["adet"])
            metin += "   (OOT: son %d dönem)" % adet
    else:
        metin += "   (%%%d rastgele)" % round(100 * float(a["test_oran"]))
    # 02.1'de satir cikarildiysa sayilar cikarmadan SONRAKI tablodandir.
    if b.get("satir_cikan"):
        metin += "   (02.1'de %s satır çıkarıldı; sayılar güncel)" % _sayi(int(b["satir_cikan"]))
    return metin


# KUCUK SEGMENT ESIKLERI: bir segmentin herhangi bir setinde bunlarin
# altinda kalmasi o segmentin ayri modelini ve olcumunu guvenilmez yapar.
SEGMENT_MIN_SATIR = MIN_SET_SATIR
SEGMENT_MIN_KOTU = 20


def segment_ozeti(durum):
    """Segment basina [segment, satir, pozitif] (AMP_VERISETI, tam veri).

    Pandas yolunda AMP'den bir kez hesaplanir ve durumda saklanir (anahtar:
    AMP kaydi + segment + hedef). Spark yolunda burada veri okunmaz:
    profildeki satir sayilari doner, pozitif None (hedef orani bolme
    uygulaninca setlerle birlikte gelir). Segment yoksa None."""
    m = durum.get("meta") or {}
    seg, hedef = m.get("segment"), m.get("target")
    if not seg:
        return None
    kayit = (durum.get("amp_cikti") or {}).get("veri") or {}
    anahtar = [kayit.get("dosya") or kayit.get("dataset"), seg, hedef]
    onb = durum.get("_segment_ozet") or {}
    if onb.get("anahtar") == anahtar:
        return onb.get("satirlar")
    satirlar = None
    if kayit.get("dosya"):
        try:
            df = modelleme_df(durum)
            if seg in df.columns:
                y = (pd.to_numeric(df[hedef], errors="coerce") > 0) if hedef in df.columns \
                    else pd.Series(False, index=df.index)
                g = df[seg].astype(object).where(df[seg].notna())
                g = g.map(lambda v: str(int(v)) if isinstance(v, float) and v.is_integer()
                          else str(v), na_action="ignore").fillna("(boş)")
                t = pd.DataFrame({"g": g, "y": y}).groupby("g")["y"].agg(["size", "sum"])
                satirlar = [[str(k), int(r["size"]), int(r["sum"])]
                            for k, r in t.sort_values("size", ascending=False).iterrows()]
        except Exception:
            satirlar = None
    if satirlar is None:
        satirlar = [[str(v), int(n), None]
                    for v, n in ((durum.get("profil") or {}).get("segment_dagilim") or [])]
    durum["_segment_ozet"] = {"anahtar": anahtar, "satirlar": satirlar}
    return satirlar


def kucuk_segmentler(durum, a=None):
    """Bir setinde SEGMENT_MIN_SATIR satirin ya da SEGMENT_MIN_KOTU kotunun
    altinda kalan segmentler. Bolme uygulandiysa gercek sayilar, degilse
    rastgele bolmede paylardan beklenen sayilar. Doner: [segment]."""
    a = a or bolme_ayarlari(durum)
    b = durum.get("bolme") or {}
    gercek = b.get("segment_setler") or {}
    kucuk = []
    if gercek:
        for seg, setler in gercek.items():
            for ad, st in setler.items():
                if ad == "disarida":
                    continue
                if st.get("satir", 0) < SEGMENT_MIN_SATIR or \
                        st.get("pozitif", 0) < SEGMENT_MIN_KOTU:
                    kucuk.append(seg)
                    break
        return kucuk
    if a["test_tanim"] != "rastgele":
        return []
    test_o = float(a.get("test_oran") or 0.0)
    val_o = val_payi(a)
    paylar = [p for p in (1.0 - test_o - val_o, test_o, val_o) if p > 0]
    for seg, n, poz in (segment_ozeti(durum) or []):
        for p in paylar:
            if n * p < SEGMENT_MIN_SATIR or (poz is not None and poz * p < SEGMENT_MIN_KOTU):
                kucuk.append(seg)
                break
    return kucuk


def kucuk_segment_uyarisi(liste):
    if not liste:
        return ""
    adlar = ", ".join(liste[:6]) + (" ve %d segment daha" % (len(liste) - 6)
                                    if len(liste) > 6 else "")
    return ("Küçük segment: %s. En az bir sette %d satırın ya da %d kötünün "
            "(hedef = 1) altında kalıyor; bu segmentlerin ayrı modeli ve "
            "ölçümü güvenilir olmaz." % (adlar, SEGMENT_MIN_SATIR, SEGMENT_MIN_KOTU))


def bolme_uyarilari(durum):
    """Bolme ayarlarindan dogan uyarilar (veri OKUMADAN).

    Panel formu ve algoritma adimi ayni listeyi kullanir; iki yerde ayri
    uretilirse biri sessizce eskir."""
    a = bolme_ayarlari(durum)
    m = durum.get("meta") or {}
    b = durum.get("bolme") or {}
    uyarilar = []

    if not a["val_var"] and a["cv"] == "yok":
        uyarilar.append(GECERSIZ_BIRLESIM)

    # Kullanici bunu kaydederken gormeli.
    # Zamansal testte test_oran KULLANILMIYOR (test donem bazli ayriliyor).
    test_o = (0.0 if a["test_tanim"] == "zamansal"
              else float(a.get("test_oran") or 0.0))
    val_o = (float(a.get("val_oran") or 0.0) if a.get("val_var") else 0.0) \
        if a["test_tanim"] == "zamansal" else val_payi(a)
    if test_o + val_o >= 1.0:
        uyarilar.append(
            "%s (%%%d) ve Test (OOS) (%%%d) paylarının toplamı tüm "
            "veriyi kaplıyor; eğitim setine satır kalmaz."
            % (set_basligi("test", a["test_tanim"]),
               round(100 * test_o), round(100 * val_o)))
    elif test_o + val_o > 0.6:
        uyarilar.append(
            "Train (MS) setine verinin yalnızca %%%d'i kalıyor; ölçüm güvenilir "
            "olmayabilir." % round(100 * (1.0 - test_o - val_o)))
    if a["birim"] == "kimlik" and not m.get("id"):
        uyarilar.append("Bölme kimlik bazlı seçilmiş ama kimlik kolonu "
                        "tanımlı değil; satır bazına düşüldü.")
    if (a["test_tanim"] == "rastgele" and m.get("donem")
            and len(durum.get("_donemler") or []) >= ONERI_EN_AZ_DONEM):
        uyarilar.append("Öneri: Dönem kolonu tanımlı görünüyor. Zaman "
                        "etkisini ve olası performans bozulmasını ölçmek "
                        "için zamansal test bölmesi daha uygun olabilir.")
    if a["test_tanim"] == "zamansal" and not m.get("donem"):
        uyarilar.append("Zamansal test istendi ama dönem kolonu tanımlı "
                        "değil; rastgele teste düşüldü.")
    if m.get("segment"):
        try:
            k = kucuk_segment_uyarisi(kucuk_segmentler(durum, a))
        except Exception:
            k = ""
        if k:
            uyarilar.append(k)
    if a.get("seed_tur") == "coklu" and a["cv"] == "yok":
        uyarilar.append("Çoklu tekrar seçili ama çapraz doğrulama kapalı; "
                        "tekrar sayısının bir etkisi olmaz.")
    if int(a.get("gap") or 0) > 0 and a["test_tanim"] != "zamansal":
        uyarilar.append("Dönemler arası boşluk yalnızca zamansal bölmede "
                        "kullanılır; bu ayar uygulanmayacak.")
    if a["cv"] == "zaman" and not m.get("donem"):
        uyarilar.append("Zaman sıralı çapraz doğrulama istendi ama dönem kolonu "
                        "tanımlı değil; çapraz doğrulama kurulamaz.")
    for not_ in (b.get("cv_notlari") or []):
        if not_ not in uyarilar:
            uyarilar.append(not_)
    for ad in SET_ADLARI:
        n = (b.get("satir") or {}).get(ad)
        if n is not None and 0 < int(n) < MIN_SET_SATIR:
            uyarilar.append("%s seti yalnızca %s satır; %s satırın altındaki "
                            "sette ölçüm güvenilir değil."
                            % (set_basligi(ad, a["test_tanim"]), _sayi(int(n)),
                               _sayi(MIN_SET_SATIR)))
    return uyarilar
