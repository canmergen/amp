# -*- coding: utf-8 -*-
"""fe_agent/spark_is.py - tam veriye dokunan isleri Dataiku'da PySpark ile
calistirma (webapp tarafi).

NEDEN SPARK: gercek veri 135 milyon satir x 1.040 kolon.
Bu hacim webapp'in makinesine indirilemez; veri kumede, oldugu yerde
islenir. Webapp yalnizca sonuc dosyalarini (profil, set sayilari) okur.

KURULUM YOK: gereken Flow nesnelerini webapp KENDISI kurar (kullanici
Flow'a hicbir sey eklemez). Her is icin:
  - bir PySpark recipe'i  (compute_AMP_<IS>, kodu tek satir),
  - ciktilari: sonuc KLASORU ve gerekiyorsa bir veri seti.
Veri seti ve klasor, girdi veri setinin durdugu baglantida (S3 vb.)
acilir; veri seti bicimi Parquet. Dataiku'da bir nesne yalnizca TEK bir
recipe'in ciktisi olabildigi icin her isin kendi sonuc klasoru var.
Kullanicinin girdi tablolarina ve sozlugune YAZILMAZ.

Her calistirmada:
  1. Kilit: ayni turden tek is (ciktilar butun calismalarin ortak nesnesi).
  2. Recipe'in girdileri secilen tablo(lar)a cevrilir, kodu tazelenir.
  3. Istek (kosu kimligi + ayarlar) proje degiskenine JSON olarak yazilir;
     recipe okur ve sonuca kosu kimligini damgalar.
  4. Ciktilar ZORLA yeniden kurulur (Dataiku isi), bitmesi beklenir.

AYARLAR (proje degiskenleri; tanimli degilse varsayilanlar)
  amp_is_sure : bir isin en fazla bekleneceği saniye (10800 = 3 saat)
"""

import json
import logging
import re
import threading
import time
import uuid

import dataiku

from fe_agent.akis_durum import AdimHatasi, _folder, metin_yaz

VARSAYILAN_SURE = 10800

# Is tanimlari: recipe adi, kodu ve ciktilari. Ciktinin turu "KLASOR" ya da
# "VERI" (Parquet veri seti). Ilk cikti isin "insa edilen" nesnesidir.
ISLER = {
    "profil": {
        "etiket": "Profil işi",
        "recete": "compute_AMP_PROFIL",
        "kod": "from fe_agent import profil_spark\nprofil_spark.recete_calistir()\n",
        "ciktilar": [("AMP_PROFIL", "KLASOR")],
    },
    "ozet": {
        "etiket": "Kolon özeti işi",
        "recete": "compute_AMP_OZET",
        "kod": "from fe_agent import ozet_spark\nozet_spark.recete_calistir()\n",
        "ciktilar": [("AMP_OZET", "KLASOR")],
    },
    "tarif": {
        # Kaynak Tablolar sayfasindaki adimlarin (birlestirme, duzeltme, ozetleme) TEK SORGUSU Spark SQL ile
        # calisir; cikti calismanin baz veri setidir (cikti_adi ile; bkz. fe_agent/baz_tarif.py).
        "etiket": "Baz tablo işi",
        "recete": "compute_AMP_TARIF",
        "kod": "from fe_agent import tarif_spark\ntarif_spark.recete_calistir()\n",
        "ciktilar": [("AMP_TARIF", "VERI"), ("AMP_TARIF_SONUC", "KLASOR")],
    },
    "sorgu": {
        # Dataiku veri setleri uzerinde SALT OKUNUR denetim sorgulari (satir, tekil anahtar, tekrar ...), Spark SQL ile,
        # tablonun TAMAMINDAN (bkz. fe_agent/sorgu_spark.py). Sonuc satirlari klasore yazilir.
        "etiket": "Denetim sorgusu işi",
        "recete": "compute_AMP_SORGU",
        "kod": "from fe_agent import sorgu_spark\nsorgu_spark.recete_calistir()\n",
        "ciktilar": [("AMP_SORGU", "KLASOR")],
    },
    "ornek": {
        # Kolon ozetinde secilen ORNEKLEMIN fiziksel veri seti (cikti_adi ile; bkz. fe_agent/ornek_spark.py)
        "etiket": "Örneklem veri seti işi",
        "recete": "compute_AMP_ORNEK",
        "kod": "from fe_agent import ornek_spark\nornek_spark.recete_calistir()\n",
        "ciktilar": [("AMP_ORNEK", "VERI"), ("AMP_ORNEK_SONUC", "KLASOR")],
    },
    "pano": {
        # Gosterge panelinin TAM VERI HESABI: tablonun tamamindan donem x segment kupu ve sacilim ciftleri
        # (bkz. fe_agent/gosterge_spark.py). Sonuc klasore yazilir; webapp tablonun hafizasina alir.
        "etiket": "Gösterge paneli hesabı",
        "recete": "compute_AMP_PANO",
        "kod": "from fe_agent import gosterge_spark\ngosterge_spark.recete_calistir()\n",
        "ciktilar": [("AMP_PANO", "KLASOR")],
    },
    "baz": {
        "etiket": "Alt alta ekleme işi",
        "recete": "compute_AMP_BAZ",
        "kod": "from fe_agent import amp_spark\namp_spark.baz_recete_calistir()\n",
        "ciktilar": [("MODELLEME_BAZ", "VERI"), ("AMP_BAZ_SONUC", "KLASOR")],
    },
    "amp": {
        "etiket": "AMP_VERISETI yazma işi",
        "recete": "compute_AMP_VERISETI",
        "kod": "from fe_agent import amp_spark\namp_spark.recete_calistir()\n",
        "ciktilar": [("AMP_VERISETI", "VERI"), ("AMP_SONUC", "KLASOR")],
    },
}


def ayar(anahtar, varsayilan=None):
    try:
        deger = (dataiku.get_custom_variables() or {}).get(anahtar)
    except Exception:           # pylint: disable=broad-except
        deger = None
    if deger is None or not str(deger).strip():
        return varsayilan
    return str(deger).strip()


def sure():
    """KILIDIN OMRU (saniye): nabzi bundan eski kilit sahipsiz sayilir (sahibi olan arka uc durmus)."""
    try:
        return int(float(ayar("amp_is_sure") or VARSAYILAN_SURE))
    except (TypeError, ValueError):
        return VARSAYILAN_SURE


# ISIN BEKLENMESI: webapp baslattigi (ya da yeniden baglandigi) Dataiku isini EN COK bu kadar bekler. Eskiden sinir kilidin
# omruyle ayniydi (3 saat): cok buyuk tabloda kolon ozeti / sade tablo isi saatlerce surer; sure dolunca webapp isi «bitmedi»
# diye BIRAKIYOR, is Dataiku'da suruyor ama bitince sonucunu OKUYAN OLMUYORDU (saatlerin hesabi bosa gidiyordu). Artik bekleme
# ayri ve uzun; beklerken kilidin nabzi NABIZ_SN'de bir tazelenir (kilit, is surdugu surece bu calismada kalir).
VARSAYILAN_BEKLEME = 7 * 24 * 3600
NABIZ_SN = 300.0


def bekleme():
    try:
        return int(float(ayar("amp_is_bekleme") or VARSAYILAN_BEKLEME))
    except (TypeError, ValueError):
        return VARSAYILAN_BEKLEME


def kilit_yasi(kayit):
    """Kilidin SON NABZINDAN (yoksa alindigi andan) bu yana gecen saniye; okunamazsa cok buyuk bir sayi."""
    try:
        return time.time() - max(float(kayit.get("zaman") or 0), float(kayit.get("nabiz") or 0))
    except (TypeError, ValueError, AttributeError):
        return float("inf")


def json_oku(klasor, yol):
    try:
        with klasor.get_download_stream(yol) as s:
            return json.loads(s.read().decode("utf-8"))
    except Exception:           # pylint: disable=broad-except
        return None


def istek_oku(degisken_adi):
    """RECIPE TARAFI: webapp'in yazdigi istek (sozluk; yoksa {})."""
    ham = ayar(degisken_adi)
    if isinstance(ham, dict):
        return ham
    try:
        return json.loads(ham) if ham else {}
    except Exception:           # pylint: disable=broad-except
        return {}


def istek_degiskeni(is_adi):
    return "amp_%s_istek" % is_adi


def klasor(ad):
    """Sonuc klasoru (ad ile)."""
    return dataiku.Folder(ad)


# ===========================================================================
# KILIT
# ===========================================================================
def _kilit_yolu(is_adi):
    return "/_isler/%s_kilit.json" % is_adi


def kilit_bilgisi(is_adi):
    """Isin kilidini kimin tuttugu: {"sahip", "zaman", "veri_seti"}; kilit yoksa {}."""
    kayit = json_oku(_folder(), _kilit_yolu(is_adi))
    return kayit if isinstance(kayit, dict) else {}


def _kilit_al(is_adi, etiket, sahip, veri_seti, sure_sn, devral=False):
    """Isin kilidini alir (is ayni anda tek calisir: tek recipe, tek istek degiskeni, tek cikti). Kilit BASKA bir
    calismadaysa (ve suresi dolmamissa):
      - devral: kilit DEVRALINIR. O calismanin isi sonucunu bu calismaya getiremez (her calisma kendi kosusunu okur;
        cogu zaman da onceki oturumdan kalmis bir istir); surmesini beklemek yerine durdurulur (is baslatilirken,
        _onceki_isleri_durdur) ve burada bastan calistirilir. Doner: devralinan kilit kaydi.
      - degilse AdimHatasi.
    Doner: devralinan kilit kaydi ({} = devralinan yok)."""
    yol = _kilit_yolu(is_adi)
    kayit = json_oku(_folder(), yol)
    devralinan = {}
    if isinstance(kayit, dict) and kayit.get("sahip") \
            and kayit.get("sahip") != sahip:
        yas = kilit_yasi(kayit)
        if yas < sure_sn:
            if not devral:
                raise AdimHatasi(
                    "Başka bir çalışma (%s) şu an %s çalıştırıyor (%s, %d dakikadır). "
                    "Bu iş aynı anda tek çalışabiliyor; biraz sonra tekrar deneyin."
                    % (kayit.get("sahip"), etiket.lower(),
                       kayit.get("veri_seti") or "?", int(yas // 60)))
            devralinan = kayit
            print("%s: «%s» çalışmasının süren işi (%s, %d dakikadır) devralındı; o iş durdurulup burada baştan çalıştırılıyor"
                  % (etiket, kayit.get("sahip"), kayit.get("veri_seti") or "?", int(yas // 60)), flush=True)
    metin_yaz(yol, json.dumps({"sahip": sahip, "zaman": time.time(),
                               "veri_seti": veri_seti}, ensure_ascii=False))
    return devralinan


def _kilit_tazele(is_adi, sahip):
    """Is surerken kilidin NABZI: kilit bu calismadaysa «nabiz» simdiye cekilir («zaman» isin basladigi an olarak kalir)."""
    try:
        yol = _kilit_yolu(is_adi)
        kayit = json_oku(_folder(), yol)
        if isinstance(kayit, dict) and kayit.get("sahip") == sahip:
            metin_yaz(yol, json.dumps(dict(kayit, nabiz=time.time()), ensure_ascii=False))
    except Exception:           # pylint: disable=broad-except
        pass                    # (nabiz yazilamadi diye is birakilmaz)


def _kilit_birak(is_adi, sahip):
    yol = _kilit_yolu(is_adi)
    kayit = json_oku(_folder(), yol)
    if isinstance(kayit, dict) and kayit.get("sahip") == sahip:
        try:
            _folder().delete_path(yol)
        except Exception:       # pylint: disable=broad-except
            metin_yaz(yol, "{}")


# ===========================================================================
# FLOW NESNELERINI KURMA (kullanici Flow'a bir sey eklemez)
# ===========================================================================
def _proje_ve_ad(proje, ref):
    """"PROJE.VERI" -> (o projenin handle'i, "VERI")."""
    if "." in ref:
        pk, ad = ref.split(".", 1)
        if pk != proje.project_key:
            return dataiku.api_client().get_project(pk), ad
        return proje, ad
    return proje, ref


def _baglanti(proje, girdi):
    """Girdi veri setinin baglantisi ve turu (S3, HDFS, Filesystem ...)."""
    p, ad = _proje_ve_ad(proje, girdi)
    ham = p.get_dataset(ad).get_settings().get_raw()
    return (ham.get("params") or {}).get("connection"), ham.get("type")


def _klasor_kimligi(proje, ad):
    for f in proje.list_managed_folders():
        if f.get("name") == ad or f.get("id") == ad:
            return f.get("id")
    return None


def _veri_seti_var_mi(proje, ad):
    return any(d.get("name") == ad for d in proje.list_datasets())


def _cikti_kur(proje, ad, tur, baglanti, baglanti_turu, etiket):
    """Cikti yoksa olusturur. Doner: recipe'te kullanilacak ref (klasorde id). Cikti (yeni ya da var olan) platformun
    akis bolgesine konur (bolgeye_koy): platformun olusturdugu HER veri seti ve klasor bu islevden gecer."""
    ref = _cikti_var_et(proje, ad, tur, baglanti, baglanti_turu, etiket)
    bolgeye_koy(proje, [(tur, ref)])
    return ref


def _cikti_var_et(proje, ad, tur, baglanti, baglanti_turu, etiket):
    if tur == "KLASOR":
        kimlik = _klasor_kimligi(proje, ad)
        if kimlik:
            return kimlik
        try:
            kimlik = proje.create_managed_folder(
                ad, folder_type=baglanti_turu, connection_name=baglanti).id
        except Exception as e:      # pylint: disable=broad-except
            raise AdimHatasi("%s için sonuç klasörü (%s) oluşturulamadı: %s"
                             % (etiket, ad, str(e)[:200]))
        return kimlik
    if _veri_seti_var_mi(proje, ad):
        return ad
    son_hata = None
    for bicim in ("PARQUET_HIVE", None):
        try:
            yardimci = proje.new_managed_dataset(ad)
            yardimci.with_store_into(baglanti, format_option_id=bicim)
            yardimci.create()
            return ad
        except Exception as e:      # pylint: disable=broad-except
            son_hata = e
    raise AdimHatasi("%s için çıktı veri seti (%s) oluşturulamadı: %s"
                     % (etiket, ad, str(son_hata)[:200]))


# AKIS BOLGESI: platformun Flow'da olusturdugu HER SEY (calismanin BAZ / UPDT veri ve sozluk tablolari, sade tablo,
# orneklem, islerin cikti veri setleri ve sonuc klasorleri, kayit klasoru) kayit klasorunun bulundugu akis bolgesinde
# durur; istisna yoktur. HEDEF BOLGE (_hedef_bolge): kayit klasoru (AMP_KAYITLAR) ozel bir bolgedeyse o bolge; kayit
# klasoru varsayilan bolgede kalmissa onceki kayit klasorunun (PROJE_HAFIZASI) bolgesi (kayit klasoru de oraya tasinir).
# Ikisi de varsayilan bolgedeyse projede platform icin ayrilmis bir bolge yoktur: hicbir sey tasinmaz.
# Tasima yalniz OLUSTURULURKEN degil ciktinin HER kullaniminda denetlenir (_cikti_kur, veri_seti_hazirla): daha once
# varsayilan bolgede olusmus cikti da ilk kullanimda tasinir. Isin recipe'i de ayni bolgeye konur (calistir).
# Bolge okunamazsa / tasinamazsa is DURMAZ (cikti oldugu yerde kalir); neden gunluge ve SON_BOLGE_HATASI'na yazilir.
BOLGE_DENETIM_SN = 600.0            # hedef bolgede oldugu gorulen cikti bu sure boyunca yeniden sorulmaz
VARSAYILAN_BOLGE = "default"        # (Dataiku: hicbir bolgeye konmamis nesnelerin bolgesi)
_BOLGE_KILIT = threading.Lock()
_BOLGEDE = {}                       # (tur, ref) -> hedef bolgede oldugunun goruldugu an
SON_BOLGE_HATASI = [""]


_BOLGE_TURU = {"KLASOR": "MANAGED_FOLDER", "VERI": "DATASET", "RECETE": "RECIPE"}


def _bolge_nesnesi(proje, tur, ref):
    return proje.get_managed_folder(ref) if tur == "KLASOR" else proje.get_recipe(ref) if tur == "RECETE" else proje.get_dataset(ref)


def _bolgesi(proje, bolgeler, tur, ref):
    """Nesnenin bulundugu bolgenin kimligi; hicbir ozel bolgede degilse VARSAYILAN_BOLGE. bolgeler: akis.list_zones().
    (Bolge ogeleri alan alan karsilastirilir: kutuphanenin get_zone_of_object islevi ogeyi JSON metni olarak
    karsilastirir, alan sirasi degisen surumde nesneyi bulamaz.)"""
    ot = _BOLGE_TURU[tur]
    pk = getattr(proje, "project_key", None)
    for b in bolgeler:
        if b.id == VARSAYILAN_BOLGE:
            continue
        for oge in (getattr(b, "_raw", None) or {}).get("items") or []:
            if oge.get("objectType") == ot and oge.get("objectId") == ref and oge.get("projectKey") in (None, "", pk):
                return b.id
    return VARSAYILAN_BOLGE


def _hedef_bolge(proje, bolgeler):
    """(hedef bolge | None, hedef bolgede OLMAYAN kayit klasorunun kimligi: [kimlik] | []). Onceki kayit klasoru
    (PROJE_HAFIZASI) yalniz bolgeyi gosterir, kendisi tasinmaz."""
    from fe_agent import akis_durum
    bulunan = []
    for ad in (akis_durum.HAFIZA_FOLDER, akis_durum.ESKI_HAFIZA_FOLDER):
        kimlik = _klasor_kimligi(proje, ad)
        if kimlik:
            bulunan.append((ad, kimlik, _bolgesi(proje, bolgeler, "KLASOR", kimlik)))
    ozel = [b for _a, _k, b in bulunan if b != VARSAYILAN_BOLGE]
    if not ozel:
        return None, []
    hedef = [b for b in bolgeler if b.id == ozel[0]][0]
    return hedef, [k for a, k, b in bulunan if a == akis_durum.HAFIZA_FOLDER and b != hedef.id]


def bolgeye_koy(proje, nesneler):
    """nesneler: [(tur, ref)] (tur: "KLASOR" | "VERI" | "RECETE"; klasorde ref kimliktir). Her birini platformun akis bolgesine
    koyar (zaten oradaysa dokunmaz). Doner: tasinan nesne sayisi. Hata vermez (bkz. yukaridaki not)."""
    try:
        simdi = time.time()
        with _BOLGE_KILIT:
            kalan = [(t, r) for t, r in nesneler or [] if r and simdi - _BOLGEDE.get((t, r), 0.0) > BOLGE_DENETIM_SN]
        if not kalan:
            return 0
        bolgeler = proje.get_flow().list_zones()
        bolge, kayit = _hedef_bolge(proje, bolgeler)
        if bolge is None:
            return 0
        tasinan = 0
        for tur, ref in [("KLASOR", k) for k in kayit if ("KLASOR", k) not in kalan] + kalan:
            try:
                if _bolgesi(proje, bolgeler, tur, ref) != bolge.id:
                    bolge.add_item(_bolge_nesnesi(proje, tur, ref))
                    tasinan += 1
                with _BOLGE_KILIT:
                    _BOLGEDE[(tur, ref)] = time.time()
            except Exception as e:  # pylint: disable=broad-except
                SON_BOLGE_HATASI[0] = "%s akış bölgesine taşınamadı: %s" % (ref, str(e)[:200])
                logging.getLogger(__name__).warning(SON_BOLGE_HATASI[0])
        return tasinan
    except Exception as e:      # pylint: disable=broad-except
        SON_BOLGE_HATASI[0] = "Akış bölgesi okunamadı: %s" % str(e)[:200]
        logging.getLogger(__name__).warning(SON_BOLGE_HATASI[0])
        return 0


def _bolum_boyutlari(ref):
    """Girdi veri setinin BOLUM (partition) boyutlarinin adlari; bolumlu degilse ya da okunamazsa []."""
    try:
        ayar = dataiku.Dataset(ref).get_config() or {}
        return [str(b.get("name")) for b in ((ayar.get("partitioning") or {}).get("dimensions") or [])
                if isinstance(b, dict) and b.get("name")]
    except Exception:           # pylint: disable=broad-except
        return []


def _girdi_ogeleri(girdiler, cikti_refleri):
    """Recipe'in girdi ogeleri. BOLUMLU (partitioned) girdide her cikti ve her bolum boyutu icin
    "mevcut butun bolumler" bagimliligi yazilir: yoksa Dataiku isi "don't have enough dependency
    information to compute required partitions" diye baslatmaz. Is tablonun TAMAMINA bakar."""
    ogeler = []
    for g in girdiler:
        boyutlar = _bolum_boyutlari(g)
        ogeler.append({"ref": g, "deps": [{"out": c, "func": "all_available", "idim": b}
                                           for c in cikti_refleri for b in boyutlar]})
    return ogeler


def _recete_kur(proje, tanim, girdiler, cikti_refleri):
    """Recipe yoksa olusturur; varsa girdilerini ve kodunu tazeler."""
    ad = tanim["recete"]
    try:
        ayarlar = proje.get_recipe(ad).get_settings()
        ayarlar.get_recipe_raw_definition()
        var = True
    except Exception:           # pylint: disable=broad-except
        var = False
    if not var:
        try:
            kurucu = proje.new_recipe("pyspark", ad)
            for g in girdiler:
                kurucu.with_input(g)
            for c in cikti_refleri:
                kurucu.with_output(c)
            kurucu.with_script(tanim["kod"])
            kurucu.create()
        except Exception as e:      # pylint: disable=broad-except
            raise AdimHatasi("%s için PySpark recipe'i (%s) oluşturulamadı: %s"
                             % (tanim["etiket"], ad, str(e)[:200]))
        # Yeni recipe'te de bolum bagimliliklari yazilmali (kurucu yazamaz): bolumlu girdi yoksa is biter.
        if not any(_bolum_boyutlari(g) for g in girdiler):
            return
        try:
            ayarlar = proje.get_recipe(ad).get_settings()
        except Exception as e:      # pylint: disable=broad-except
            raise AdimHatasi("%s recipe'i (%s) oluşturuldu ama ayarları okunamadı: %s"
                             % (tanim["etiket"], ad, str(e)[:200]))
    tanimi = ayarlar.get_recipe_raw_definition()
    girdi_rolu = (tanimi.setdefault("inputs", {})).setdefault("main", {"items": []})
    istenen = _girdi_ogeleri(girdiler, cikti_refleri)
    sade = lambda ogeler: [(x.get("ref"), [(d.get("out"), d.get("func"), d.get("idim")) for d in x.get("deps") or []])
                           for x in ogeler or []]
    degisti = False
    if sade(girdi_rolu.get("items")) != sade(istenen):
        girdi_rolu["items"] = istenen
        degisti = True
    try:
        if (ayarlar.get_payload() or "") != tanim["kod"]:
            ayarlar.set_payload(tanim["kod"])
            degisti = True
    except Exception:           # pylint: disable=broad-except
        pass
    if degisti:
        try:
            ayarlar.save()
        except Exception as e:      # pylint: disable=broad-except
            raise AdimHatasi(
                "%s recipe'inin girdileri %s olarak ayarlanamadı: %s. Tablo başka "
                "bir projedeyse o projenin tabloyu bu projeye paylaşması "
                "(Exposed objects) gerekir."
                % (tanim["etiket"], ", ".join(girdiler), str(e)[:200]))


def _istek_yaz(proje, degisken_adi, istek):
    degisken = proje.get_variables()
    degisken.setdefault("standard", {})[degisken_adi] = json.dumps(
        istek, ensure_ascii=False, default=str)
    proje.set_variables(degisken)


_SUREN_DURUMLAR = ("RUNNING", "NOT_STARTED", "COMPUTING_DEPS", "WAITING_CONFIRMATION", "PENDING")


def _suren_isler(proje, cikti_id):
    """AYNI CIKTIYI kuran ve hala suren Dataiku islerinin kimlikleri."""
    suren = []
    try:
        isler = proje.list_jobs() or []
    except Exception:           # pylint: disable=broad-except
        return suren
    for j in isler:
        try:
            tanim = j.get("def") or {}
            suruyor = j.get("state") in _SUREN_DURUMLAR or j.get("stableState") is False
            if not suruyor or not tanim.get("id"):
                continue
            ciktilar = json.dumps(tanim.get("outputs") or [], default=str)
            if ('"%s"' % cikti_id) in ciktilar:
                suren.append(str(tanim["id"]))
        except Exception:       # pylint: disable=broad-except
            continue
    return suren


def _onceki_isleri_durdur(proje, cikti_id, bekle_sn=30):
    """AYNI CIKTIYI kuran ve hala suren Dataiku islerini durdurur. Doner: durdurulan is kimlikleri.
    Neden: webapp'in arka ucu yeniden baslatilinca bekledigi Dataiku isi DURMAZ, sahipsiz calismaya devam eder;
    ayni ciktiyi kuran yeni is o bitene kadar baslatilamaz (hemen basarisiz olur). Bu noktaya is kilidi alindiktan
    sonra gelinir (baska bir calismanin suren isi kilitte yakalanir), yani suren is sahipsizdir."""
    durdurulan = []
    for kimlik in _suren_isler(proje, cikti_id):
        try:
            proje.get_job(kimlik).abort()
            durdurulan.append(kimlik)
        except Exception:       # pylint: disable=broad-except
            continue
    son = time.time() + (bekle_sn if durdurulan else 0)
    while durdurulan and time.time() < son:      # durdurma islensin: is «bitti» durumuna gecene kadar kisa bekleme
        try:
            if all((proje.get_job(i).get_status() or {}).get("baseStatus", {}).get("state") not in _SUREN_DURUMLAR for i in durdurulan):
                break
        except Exception:       # pylint: disable=broad-except
            break
        time.sleep(1.0)
    return durdurulan


def _isi_bekle(proje, cikti_id, cikti_tur, sure_sn, etiket, nabiz=None):
    """Isi baslatir ve bitmesini EN COK sure_sn bekler. nabiz(): beklerken NABIZ_SN'de bir cagrilir (kilit tazelenir)."""
    kutu = {}
    durdurulan = _onceki_isleri_durdur(proje, cikti_id)
    if durdurulan:
        print("%s: aynı çıktıyı kuran, önceden kalmış %d Dataiku işi durduruldu (%s)" % (etiket, len(durdurulan), ", ".join(durdurulan)), flush=True)

    def calis():
        try:
            is_ = proje.new_job("NON_RECURSIVE_FORCED_BUILD")
            is_.with_output(cikti_id, object_type=cikti_tur)
            kutu["is"] = is_.start_and_wait(no_fail=True)
        except Exception as e:  # pylint: disable=broad-except
            kutu["hata"] = e

    t = threading.Thread(target=calis, name="amp-" + etiket)
    t.daemon = True
    t.start()
    son = time.time() + sure_sn
    while t.is_alive() and time.time() < son:
        t.join(min(NABIZ_SN, max(0.0, son - time.time())))
        if t.is_alive() and nabiz:
            try:
                nabiz()
            except Exception:   # pylint: disable=broad-except
                pass
    if t.is_alive():
        raise AdimHatasi(
            "%s %d dakikada bitmedi; Dataiku'da çalışmaya devam ediyor "
            "olabilir (Jobs ekranından izleyebilirsiniz). Bittikten sonra "
            "adımı yeniden onaylayın." % (etiket, sure_sn // 60))
    if "hata" in kutu:
        raise AdimHatasi("%s başlatılamadı: %s" % (etiket, str(kutu["hata"])[:300]))
    is_ = kutu.get("is")
    try:
        durum = ((is_.get_status() or {}).get("baseStatus") or {}).get("state")
    except Exception:           # pylint: disable=broad-except
        durum = None
    if durum != "DONE":
        ozet = hata_ozeti(is_)
        neden = bilinen_neden(ozet)
        try:
            kimlik = " Dataiku işi: %s." % is_.id
        except Exception:       # pylint: disable=broad-except
            kimlik = ""
        raise AdimHatasi("%s başarısız bitti (%s).%s%s%s"
                         % (etiket, durum or "durum okunamadı", (" " + neden) if neden else "",
                            ("\n\nHata:\n" + ozet) if ozet else "", ("\n\n" + kimlik.strip()) if kimlik else ""))


# Dataiku'nun hata metninden TANINAN nedenler: kullaniciya ne oldugu ve ne yapacagi duz Turkce yazilir.
_PAYLASILMAMIS = re.compile(r"Dataset\s+(\S+)\s+from project\s+(\S+)\s+is (?:no longer|not) shared with this project", re.I)


def bilinen_neden(metin):
    """Hata metni taninan bir nedense aciklamasi ve cozumu; degilse ""."""
    m = _PAYLASILMAMIS.search(str(metin or ""))
    if m:
        return ("«%s» tablosu başka bir projede («%s») ve bu projeyle paylaşılmamış. Dataiku, paylaşılmamış bir tabloyu "
                "bu projedeki işlerde (Spark) girdi olarak kullandırmaz; webapp tabloyu yalnız satır satır okuyabilir. "
                "Çözüm: kaynak projede tabloyu bu projeyle paylaşın (tablonun üzerinde «Share» ya da kaynak projenin "
                "ayarlarında «Exposed objects»); sonra işi yeniden başlatın." % (m.group(1), m.group(2)))
    return ""


def _hata_satirlari(metin, en_cok=25):
    """Gunlukten ASIL hatayi cikarir (recipe'in Python traceback'i)."""
    satirlar = str(metin or "").splitlines()
    bas = None
    for i, s in enumerate(satirlar):
        if "Traceback (most recent call last)" in s:
            bas = i
    if bas is not None:
        return satirlar[bas:bas + en_cok]
    hatali = [s for s in satirlar
              if any(k in s for k in ("Error", "Exception", "FAILED", "failed"))
              and "[DEBUG]" not in s]
    if hatali:
        return hatali[-en_cok:]
    # Hata sozcugu gecen satir yok (or. is baslatilmadan reddedildi): gunlugun SONU oldugu gibi (neden orada yazar)
    son = [s for s in satirlar if s.strip() and "[DEBUG]" not in s][-en_cok:]
    return (["(Günlükte hata satırı yok; günlüğün son satırları:)"] + son) if son else []


def hata_ozeti(is_):
    """Basarisiz Dataiku isinin okunur hata ozeti ("" olabilir)."""
    parca = []
    try:
        durum = is_.get_status() or {}
        taban = durum.get("baseStatus") or {}
        aktiviteler = taban.get("activities") or {}
    except Exception as e:      # pylint: disable=broad-except
        taban, aktiviteler = {}, {}
        parca.append("(İşin durumu okunamadı: %s)" % str(e)[:200])

    def ilk_hata(h):
        """Dataiku'nun kendi hata kaydi (mesaj, ayrintili mesaj, tur): isin NEDEN basarisiz oldugu cogu kez buradadir."""
        if not isinstance(h, dict):
            return
        for alan in ("message", "detailedMessage"):
            if h.get(alan):
                parca.append(str(h[alan])[:800])
        if h.get("errorType") and not h.get("message"):
            parca.append(str(h["errorType"])[:200])
    ilk_hata(taban.get("firstFailure"))
    for kimlik, akt in (aktiviteler.items() if isinstance(aktiviteler, dict) else []):
        if not isinstance(akt, dict) or akt.get("state") not in ("FAILED", "ABORTED"):
            continue
        ilk_hata(akt.get("firstFailure"))
        try:
            parca.extend(_hata_satirlari(is_.get_log(activity=kimlik)))
        except Exception as e:  # pylint: disable=broad-except
            parca.append("(Adımın günlüğü okunamadı: %s)" % str(e)[:200])
    if not [p for p in parca if not p.startswith("(")]:
        try:
            parca.extend(_hata_satirlari(is_.get_log()))
        except Exception as e:  # pylint: disable=broad-except
            parca.append("(İşin günlüğü okunamadı: %s)" % str(e)[:200])
    if isinstance(aktiviteler, dict) and aktiviteler and not [p for p in parca if not p.startswith("(")]:
        parca.append("(Adımların durumu: %s)" % ", ".join("%s=%s" % (str(k)[:60], (a or {}).get("state")) for k, a in list(aktiviteler.items())[:6]))
    return "\n".join(dict.fromkeys(p for p in parca if p.strip()))


# ===========================================================================
# DIS ARAYUZ
# ===========================================================================
def cikti_ayir(ciktilar, veri_adi=None):
    """Recipe'in ciktilarini ayirir: (veri seti ciktilari, klasor ciktilari). RECIPE ICINDEN cagrilir.
    Klasor ciktisi recipe'e ADIYLA degil KIMLIGIYLE gelir ("PROJE.a1B2c3D4"): adinin _SONUC ile bitmesine GUVENILMEZ
    (canli Dataiku'da is «bir çıktı veri seti ve bir sonuç klasörü olmalı» diye duruyordu). Sira:
      1) veri_adi (istekte yazan cikti veri seti) ciktilar arasindaysa veri seti ODUR; kalan her cikti klasordur;
      2) degilse projenin veri seti listesine bakilir: adi listede olan veri setidir, olmayan klasordur;
      3) liste okunamazsa eski kural: adi _SONUC ile biten klasor, kalani veri seti."""
    kisa = lambda ad: str(ad).split(".")[-1]         # noqa: E731
    ciktilar = [str(c) for c in ciktilar or []]
    if veri_adi:
        veri = [c for c in ciktilar if kisa(c).upper() == kisa(veri_adi).upper()]
        if veri:
            return veri, [c for c in ciktilar if c not in veri]
    try:
        adlar = set(str(d.get("name")).upper() for d in dataiku.api_client().get_default_project().list_datasets())
        veri = [c for c in ciktilar if kisa(c).upper() in adlar]
        if veri and len(veri) < len(ciktilar):
            return veri, [c for c in ciktilar if c not in veri]
    except Exception:           # pylint: disable=broad-except
        pass
    veri = [c for c in ciktilar if not kisa(c).upper().endswith("_SONUC")]
    return veri, [c for c in ciktilar if c not in veri]


def tanim_al(is_adi, ad_eki=None, cikti_adi=None):
    """ISLER[is_adi]; ad_eki verilirse recipe ve ciktilar CALISMAYA OZEL
    adlarla ("compute_AMP_VERISETI_V8", "AMP_VERISETI_V8", "AMP_SONUC_V8").
    Her calismanin AMP_VERISETI'si kendine ait; baska bir
    calisma onu ezemez. Dataiku'da bir veri seti yalnizca tek recipe'in
    ciktisi olabildigi icin recipe de calismaya ozel."""
    tanim = dict(ISLER[is_adi])
    if cikti_adi:
        # BAZ / UPDT: cikti veri setinin adi dogrudan verilir
        # ("V8_BAZ_VERI"); recipe "compute_V8_BAZ_VERI", sonuc klasoru
        # "V8_BAZ_VERI_SONUC" (recipe veri ciktisini adinda SONUC
        # gecmeyen ciktidan tanir).
        tanim["recete"] = "compute_%s" % cikti_adi
        tanim["ciktilar"] = [(cikti_adi, "VERI"), ("%s_SONUC" % cikti_adi, "KLASOR")]
        return tanim
    if ad_eki:
        tanim["recete"] = "%s_%s" % (tanim["recete"], ad_eki)
        tanim["ciktilar"] = [("%s_%s" % (ad, ad_eki), tur)
                             for ad, tur in tanim["ciktilar"]]
    return tanim


def calistir(is_adi, girdiler, istek, sahip, kosu_id=None, ad_eki=None, cikti_adi=None, devral=False):
    """ISLER[is_adi] isini `girdiler` (tablo adlari) icin calistirir.
    Doner: kosu_id. Hata -> AdimHatasi (mesaj kullaniciya gider). devral: is kilidi baska bir calismadaysa
    o calismanin isi DURDURULUR ve is burada calistirilir (bkz. _kilit_al); degilse AdimHatasi."""
    tanim = tanim_al(is_adi, ad_eki, cikti_adi)
    etiket = tanim["etiket"]
    girdiler = [g for g in (girdiler or []) if g]
    if not girdiler:
        raise AdimHatasi("%s için girdi tablosu seçilmedi." % etiket)
    sure_sn = sure()
    _kilit_al(is_adi, etiket, sahip, ", ".join(girdiler), sure_sn, devral=devral)
    try:
        proje = dataiku.api_client().get_default_project()
        try:
            baglanti, baglanti_turu = _baglanti(proje, girdiler[0])
        except Exception as e:      # pylint: disable=broad-except
            raise AdimHatasi("%s tablosunun bağlantısı okunamadı: %s"
                             % (girdiler[0], str(e)[:200]))
        refler = [_cikti_kur(proje, ad, tur, baglanti, baglanti_turu, etiket)
                  for ad, tur in tanim["ciktilar"]]
        _recete_kur(proje, tanim, girdiler, refler)
        bolgeye_koy(proje, [("RECETE", tanim["recete"])])       # (recipe ciktilarindan SONRA kuruldu: o da ayni bolgeye)
        kosu_id = kosu_id or uuid.uuid4().hex
        istek = dict(istek or {}, kosu_id=kosu_id, girdiler=girdiler,
                     veri_seti=girdiler[0])
        _istek_yaz(proje, istek_degiskeni(is_adi), istek)
        ilk_ad, ilk_tur = tanim["ciktilar"][0]
        _isi_bekle(proje, refler[0],
                   "MANAGED_FOLDER" if ilk_tur == "KLASOR" else "DATASET",
                   bekleme(), etiket, nabiz=lambda: _kilit_tazele(is_adi, sahip))
        return kosu_id
    finally:
        _kilit_birak(is_adi, sahip)


DEVAM_YOKLAMA_SN = 5.0      # yeniden baglanilan isin durumu bu aralikla sorulur


def istek_kaydi(is_adi, proje=None):
    """WEBAPP TARAFI: isin SON yazilan istegi (kosu kimligi, veri seti, ayarlar); proje degiskeninden TAZE okunur."""
    try:
        proje = proje or dataiku.api_client().get_default_project()
        istek = json.loads(((proje.get_variables() or {}).get("standard") or {}).get(istek_degiskeni(is_adi)) or "{}")
    except Exception:           # pylint: disable=broad-except
        istek = {}
    return istek if isinstance(istek, dict) else {}


def devam_bekle(is_adi, kosu_id, sahip, ad_eki=None, cikti_adi=None, istek_denetle=True):
    """ARKA UC YENIDEN BASLADIKTAN SONRA: bu calismanin `kosu_id` kosusu Dataiku'da hala suruyorsa BITMESINI bekler
    (yeni is BASLATMAZ, suren isi durdurmaz). Suren isin bu kosuya ait oldugu istek degiskeninden anlasilir (her
    calistirma kosu kimligini oraya yazar). Doner: True (is suruyordu, DONE ile bitti) | False (bu kosunun suren isi
    yok: bitmis ya da hic baslamamis; sonuc dosyasina cagiran bakar). Is basarisiz / durdurulmus bittiyse AdimHatasi.
    Isin kilidi (onceki surecten kalmis) her durumda birakilir.
    istek_denetle=False: CIKTISI TABLOYA OZEL isler icin (cikti_adi; orneklem / sade tablo). Istek degiskeni butun
    tablolarin ortak degiskenidir: bu is surerken baska bir tablonun isi baslatildiysa oradaki kosu kimligi artik
    baskasinindir. Bu yuzden degiskene bakilmaz, bu CIKTIYI kuran suren is beklenir; isin bu kosuya ait oldugunu
    cagiran, tabloya ozel sonuc dosyasindaki kosu kimliginden dogrular (sonuc_oku)."""
    tanim = tanim_al(is_adi, ad_eki, cikti_adi)
    etiket = tanim["etiket"]
    try:
        proje = dataiku.api_client().get_default_project()
        ad, tur = tanim["ciktilar"][0]
        ref = _klasor_kimligi(proje, ad) if tur == "KLASOR" else ad
        kimlikler = _suren_isler(proje, ref) if ref and (not istek_denetle or istek_kaydi(is_adi, proje).get("kosu_id") == kosu_id) else []
        if not kimlikler:
            return False
        is_ = proje.get_job(kimlikler[0])
        son = time.time() + bekleme()
        durum, son_nabiz = None, time.time()
        while time.time() < son:
            try:
                durum = ((is_.get_status() or {}).get("baseStatus") or {}).get("state")
            except Exception:   # pylint: disable=broad-except
                durum = None    # (gecici okuma hatasi: bir sonraki yoklamada yeniden sorulur)
            if durum is not None and durum not in _SUREN_DURUMLAR:
                break
            if time.time() - son_nabiz >= NABIZ_SN:
                son_nabiz = time.time()
                _kilit_tazele(is_adi, sahip)
            time.sleep(DEVAM_YOKLAMA_SN)
        else:
            raise AdimHatasi("%s %d dakikada bitmedi; Dataiku'da çalışmaya devam ediyor olabilir (Jobs ekranından "
                             "izleyebilirsiniz)." % (etiket, bekleme() // 60))
        if durum != "DONE":
            ozet = hata_ozeti(is_)
            neden = bilinen_neden(ozet)
            raise AdimHatasi("%s başarısız bitti (%s).%s%s\n\nDataiku işi: %s."
                             % (etiket, durum or "durum okunamadı", (" " + neden) if neden else "", ("\n\nHata:\n" + ozet) if ozet else "", kimlikler[0]))
        return True
    finally:
        _kilit_birak(is_adi, sahip)


def suren_is_var(is_adi, ad_eki=None, cikti_adi=None):
    """is_adi isinin ciktisini kuran, Dataiku'da HALA SUREN bir is var mi (Dataiku'ya sorulur)."""
    tanim = tanim_al(is_adi, ad_eki, cikti_adi)
    proje = dataiku.api_client().get_default_project()
    ad, tur = tanim["ciktilar"][0]
    ref = _klasor_kimligi(proje, ad) if tur == "KLASOR" else ad
    return bool(ref and _suren_isler(proje, ref))


def is_durdur(is_adi, ad_eki=None, cikti_adi=None):
    """is_adi isinin SUREN Dataiku isini durdurur (kullanici «Durdur» dedi; Spark isi kumede bosuna calismasin).
    Doner: durdurulan is sayisi."""
    tanim = tanim_al(is_adi, ad_eki, cikti_adi)
    proje = dataiku.api_client().get_default_project()
    ad, tur = tanim["ciktilar"][0]
    ref = _klasor_kimligi(proje, ad) if tur == "KLASOR" else ad
    return len(_onceki_isleri_durdur(proje, ref, bekle_sn=0)) if ref else 0


def veri_seti_hazirla(ad, kaynak_tablo):
    """`ad` veri seti Flow'da yoksa kaynak_tablo'nun baglantisinda (Parquet)
    olusturur. Webapp'in pandas ile yazdigi kucuk sonuclar (yapay zeka
    planiyla yan yana birlestirme) icin; kullanici Flow'a bir sey eklemez."""
    proje = dataiku.api_client().get_default_project()
    if _veri_seti_var_mi(proje, ad):
        bolgeye_koy(proje, [("VERI", ad)])
        return
    baglanti, baglanti_turu = _baglanti(proje, kaynak_tablo)
    _cikti_kur(proje, ad, "VERI", baglanti, baglanti_turu, ad)


def sonuc_oku(is_adi, yol, kosu_id, ad_eki=None, cikti_adi=None):
    """Isin sonuc klasorundeki JSON; bu kosuya ait degilse AdimHatasi."""
    tanim = tanim_al(is_adi, ad_eki, cikti_adi)
    klasor_ad = [ad for ad, tur in tanim["ciktilar"] if tur == "KLASOR"][0]
    sonuc = json_oku(klasor(klasor_ad), yol)
    if not isinstance(sonuc, dict):
        raise AdimHatasi("%s bitti ama sonucu okunamadı (%s%s)."
                         % (tanim["etiket"], klasor_ad, yol))
    if sonuc.get("kosu_id") != kosu_id:
        raise AdimHatasi("%s sonucu bu çalıştırmaya ait değil; adımı yeniden onaylayın."
                         % tanim["etiket"])
    return sonuc
