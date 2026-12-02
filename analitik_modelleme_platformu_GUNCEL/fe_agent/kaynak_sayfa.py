# -*- coding: utf-8 -*-
"""fe_agent/kaynak_sayfa.py - 01.1 «Kaynak Tablolar Mevcut» SAYFASI (arka uc).

Baz tablo birden cok kaynak tablodan kurulacaksa kullanici tablolari bu
sayfada toplar. Sayfa adim adim buyuyecek (gozlem araligi, birlestirme,
hedef, onizleme); BU SURUMDE olanlar:

  1. KAYNAKLAR      : tablo ekleme / cikarma (Dataiku veri setleri).
  2. KOLON ACIKLAMALARI (tablo basina):
       - tablonun ayri bir sozluk verisi varsa secilir, aciklamalar oradan dolar,
       - her kolonun aciklamasi ELLE yazilabilir / duzeltilebilir,
       - aciklamasi olmayan kolonlari DIL MODELI yazar (istenirse).
     Oncelik: elle > sozluk > dil modeli. Kaynak her satirda gorunur.
  3. KAYNAK OZETI   : satir sayisi, anahtar / hedef / donem adaylari, tarih
     araliklari. Tablonun TAMAMINDAN, mevcut profil isiyle (boyuta gore Spark
     ya da pandas: motor.sec). Tablo webapp'e cekilmez (buyuk tabloda).
  4. TABLONUN ROLU  : iskelet / boyut / islem. Kod ozetten ONERIR (gerekcesiyle),
     kullanici degistirebilir.

HICBIR SAYI DIL MODELINDEN GELMEZ: sayilar profil isinden; dil modeli yalniz
aciklama METNI yazar (kolon adi + turetilmis ozet; kimlik benzeri kolonlarin
ornek degerleri gitmez: sozluk.profil_cikar_profilden).

KAYIT: calismanin klasorunde kaynak_sayfa.json (taslak; sayfa kapatilip acilinca
kaldigi yerden surer) ve tablo basina kaynak_profil_<ad>.json (tam profil).
Uzun isler (ozet, dil modeli) arka planda calisir; sayfa durumu yoklar.
Ozet isleri SIRAYLA calisir (Spark profil isi ayni anda tek calisabilir).
"""

import copy
import json
import re
import threading
import time

from fe_agent.akis_durum import AdimHatasi, _dataset_var_mi, _df_oku, metin_yaz

DOSYA = "kaynak_sayfa.json"
SURUM = 1
EN_AZ_TABLO = 2
ACIKLAMA_EN_UZUN = 600

ROL_ADI = {"iskelet": "İskelet: her satır bir gözlem, hedef burada",
           "boyut": "Boyut: anahtar başına tek satır",
           "islem": "İşlem: anahtar başına çok satır"}
KAYNAK_ADI = {"elle": "Elle", "sozluk": "Sözlük", "dil modeli": "Dil modeli"}
# Bir aciklamanin ustune hangi kaynak yazabilir (buyuk olan kalir)
_ONCELIK = {"dil modeli": 1, "sozluk": 2, "elle": 3}

_KILIT = threading.RLock()
_BELLEK = {}                # yol -> veri (dosya yazilamasa da ayni surecte gecerli)
_ISLER = {}                 # (klasor, tablo, tur) -> {"durum", "hata", "bas", "bit"}
_KUYRUK = []                # ozet isleri: [(klasor, tablo, sahip)]
_ISCI = [None]


# ===========================================================================
# KAYIT
# ===========================================================================
def _klasor(durum):
    from fe_agent.akis_faz01 import amp_klasor_adi
    return str(amp_klasor_adi(durum)).strip("/")


def _yol(klasor):
    return "/%s/%s" % (klasor, DOSYA)


def _profil_yolu(klasor, tablo):
    return "/%s/kaynak_profil_%s.json" % (klasor, re.sub(r"[^A-Za-z0-9_.-]", "_", str(tablo)))


def _oku(klasor):
    """Taslagin KOPYASI (cagiran degistirip _yaz ile kaydeder)."""
    yol = _yol(klasor)
    with _KILIT:
        if yol not in _BELLEK:
            veri = None
            try:
                from fe_agent import spark_is
                from fe_agent.akis_durum import _folder
                veri = spark_is.json_oku(_folder(), yol)
            except Exception:           # pylint: disable=broad-except
                veri = None
            _BELLEK[yol] = veri if isinstance(veri, dict) and veri.get("tablo") is not None \
                else {"surum": SURUM, "tablolar": [], "tablo": {}}
            while len(_BELLEK) > 8:
                _BELLEK.pop(next(iter(_BELLEK)))
        return copy.deepcopy(_BELLEK[yol])


def _yaz(klasor, veri):
    yol = _yol(klasor)
    with _KILIT:
        _BELLEK[yol] = copy.deepcopy(veri)
        metin_yaz(yol, json.dumps(veri, ensure_ascii=False, default=str))


def _guncelle(klasor, islev):
    """Taslagi kilit altinda okur, islev(veri) ile degistirir, yazar. Doner: islevin donusu."""
    with _KILIT:
        veri = _oku(klasor)
        cikti = islev(veri)
        _yaz(klasor, veri)
        return cikti


def _tablo(veri, tablo):
    t = (veri.get("tablo") or {}).get(tablo)
    if t is None:
        raise AdimHatasi("«%s» tablosu sayfada yok." % tablo)
    return t


# ===========================================================================
# TABLO EKLEME / CIKARMA
# ===========================================================================
def tablo_ekle(durum, ad):
    ad = str(ad or "").strip()
    if not ad:
        raise AdimHatasi("Eklenecek tabloyu seçin.")
    if not _dataset_var_mi(ad):
        raise AdimHatasi("«%s» veri setine erişemedim; adını kontrol edin." % ad)
    klasor = _klasor(durum)
    if ad in (_oku(klasor).get("tablolar") or []):
        raise AdimHatasi("«%s» zaten eklendi." % ad)
    try:
        kolonlar = [str(c) for c in _df_oku(ad, limit=1).columns]
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("«%s» tablosunun kolonları okunamadı: %s" % (ad, str(e)[:160]))
    if not kolonlar:
        raise AdimHatasi("«%s» tablosunda kolon yok." % ad)

    def islev(veri):
        veri.setdefault("tablolar", []).append(ad)
        veri.setdefault("tablo", {})[ad] = {"kolonlar": kolonlar, "sozluk": "", "aciklama": {},
                                             "ozet": None, "rol": "", "rol_kaynak": ""}
    _guncelle(klasor, islev)


def tablo_cikar(durum, ad):
    klasor = _klasor(durum)

    def islev(veri):
        veri["tablolar"] = [t for t in veri.get("tablolar") or [] if t != ad]
        (veri.get("tablo") or {}).pop(ad, None)
    _guncelle(klasor, islev)
    with _KILIT:
        _KUYRUK[:] = [k for k in _KUYRUK if not (k[0] == klasor and k[1] == ad)]
        for tur in ("ozet", "oneri"):
            _ISLER.pop((klasor, ad, tur), None)


# ===========================================================================
# KOLON ACIKLAMALARI
# ===========================================================================
def _temiz_metin(metin):
    return re.sub(r"\s+", " ", str(metin or "")).strip()[:ACIKLAMA_EN_UZUN]


def _aciklama_koy(t, kolon, metin, kaynak):
    """Onceligi dusuk kaynak yuksegin ustune yazmaz. Doner: yazildi mi."""
    metin = _temiz_metin(metin)
    if not metin or kolon not in t["kolonlar"]:
        return False
    eski = (t.get("aciklama") or {}).get(kolon)
    if eski and _ONCELIK.get(eski.get("kaynak"), 0) > _ONCELIK[kaynak]:
        return False
    t.setdefault("aciklama", {})[kolon] = {"metin": metin, "kaynak": kaynak}
    return True


def sozluk_sec(durum, tablo, sozluk):
    """Tablonun ayri sozluk verisi: aciklamalar oradan dolar (elle yazilanlar kalir).
    sozluk bos: secim kalkar, sozlukten gelen aciklamalar silinir."""
    from fe_agent import akis_faz01 as f1
    klasor = _klasor(durum)
    sozluk = str(sozluk or "").strip()
    harita = {}
    if sozluk:
        if not _dataset_var_mi(sozluk):
            raise AdimHatasi("«%s» sözlüğüne erişemedim; adını kontrol edin." % sozluk)
        hata = f1._sozluk_denetle(sozluk, tablo)
        if hata:
            raise AdimHatasi("Sözlük kabul edilmedi: %s" % hata)
        harita = f1._tanim_haritasi(_df_oku(sozluk))

    def islev(veri):
        t = _tablo(veri, tablo)
        t["aciklama"] = {k: v for k, v in (t.get("aciklama") or {}).items() if v.get("kaynak") != "sozluk"}
        t["sozluk"] = sozluk
        dolan = 0
        for kolon in t["kolonlar"]:
            tanim = harita.get(kolon.upper())
            if tanim and _aciklama_koy(t, kolon, tanim[0], "sozluk"):
                dolan += 1
        return dolan
    return _guncelle(klasor, islev)


def aciklama_yaz(durum, tablo, kolon, metin):
    """Elle yazilan aciklama. Bos metin: aciklama silinir (sozluk seciliyse oradaki tanim geri gelir)."""
    klasor = _klasor(durum)
    metin = _temiz_metin(metin)
    sozluk = (_oku(klasor).get("tablo") or {}).get(tablo, {}).get("sozluk") or ""
    geri = None
    if not metin and sozluk:
        try:
            from fe_agent import akis_faz01 as f1
            geri = (f1._tanim_haritasi(_df_oku(sozluk)).get(str(kolon).upper()) or (None,))[0]
        except Exception:           # pylint: disable=broad-except
            geri = None

    def islev(veri):
        t = _tablo(veri, tablo)
        if kolon not in t["kolonlar"]:
            raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (tablo, kolon))
        if metin:
            t.setdefault("aciklama", {})[kolon] = {"metin": metin, "kaynak": "elle"}
        else:
            (t.get("aciklama") or {}).pop(kolon, None)
            if geri:
                _aciklama_koy(t, kolon, geri, "sozluk")
    _guncelle(klasor, islev)


def kolonlar(durum, tablo):
    """Bir tablonun kolonlari: [{"ad", "tur", "metin", "kaynak"}] (tur ozet ciktiysa dolu)."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    turler = {}
    prof = _profil_oku(klasor, tablo) if t.get("ozet") else None
    for kp in (prof or {}).get("kolonlar") or []:
        turler[kp["ad"]] = kp.get("kaynak_tip") or kp.get("tur") or ""
    cikti = []
    for k in t["kolonlar"]:
        a = (t.get("aciklama") or {}).get(k) or {}
        cikti.append({"ad": k, "tur": turler.get(k, ""), "metin": a.get("metin") or "", "kaynak": a.get("kaynak") or ""})
    return cikti


def tanim_haritasi(durum, tablo):
    """{KOLON (buyuk harf): (aciklama, kategori)}: sayfadaki aciklamalar (baz sozluk kurulurken)."""
    try:
        t = (_oku(_klasor(durum)).get("tablo") or {}).get(tablo) or {}
    except Exception:           # pylint: disable=broad-except
        return {}
    return {k.upper(): (v["metin"], "") for k, v in (t.get("aciklama") or {}).items() if v.get("metin")}


def kaynak_sozlukler(durum):
    """{tablo: sozluk}: sayfada secilen sozlukler (bos olanlar yok)."""
    veri = _oku(_klasor(durum))
    return {t: (veri["tablo"].get(t) or {}).get("sozluk") for t in veri.get("tablolar") or []
            if (veri["tablo"].get(t) or {}).get("sozluk")}


def aciklama_sayisi(durum):
    veri = _oku(_klasor(durum))
    return sum(len((veri["tablo"].get(t) or {}).get("aciklama") or {}) for t in veri.get("tablolar") or [])


def tablolar(durum):
    try:
        return list(_oku(_klasor(durum)).get("tablolar") or [])
    except Exception:           # pylint: disable=broad-except
        return []


# ===========================================================================
# ARKA PLAN ISLERI
# ===========================================================================
def _is_yaz(klasor, tablo, tur, **alanlar):
    with _KILIT:
        _ISLER.setdefault((klasor, tablo, tur), {}).update(alanlar)


def _is_durumu(klasor, tablo, tur):
    with _KILIT:
        k = dict(_ISLER.get((klasor, tablo, tur)) or {})
    if not k:
        return None
    bit = k.get("bit") or time.time()
    return {"durum": k.get("durum") or "", "hata": k.get("hata") or "",
            "sure": int(max(0, bit - (k.get("bas") or bit))), "sira": k.get("sira") or 0}


def _profil_oku(klasor, tablo):
    yol = _profil_yolu(klasor, tablo)
    with _KILIT:
        if yol in _BELLEK:
            return _BELLEK[yol]
    try:
        from fe_agent import spark_is
        from fe_agent.akis_durum import _folder
        prof = spark_is.json_oku(_folder(), yol)
    except Exception:           # pylint: disable=broad-except
        prof = None
    return prof if isinstance(prof, dict) else None


def _profil_cikar(tablo, sahip):
    """Tablonun TAM profili: boyuta gore pandas ya da Spark (motor.sec). Doner: profil sozlugu."""
    from fe_agent import motor, profil as profil_mod
    secilen, toplam = motor.sec([tablo])
    prof = profil_mod._pandas_profil(tablo) if secilen == motor.PANDAS else profil_mod._spark_profil(tablo, sahip)
    prof["motor"], prof["dosya_boyutu"] = secilen, toplam
    return prof


def _ozet_calistir(klasor, tablo, sahip):
    _is_yaz(klasor, tablo, "ozet", durum="calisiyor", bas=time.time(), bit=None, hata="", sira=0)
    try:
        prof = _profil_cikar(tablo, sahip)
        yol = _profil_yolu(klasor, tablo)
        with _KILIT:
            _BELLEK[yol] = prof
            while len(_BELLEK) > 8:
                _BELLEK.pop(next(iter(_BELLEK)))
        metin_yaz(yol, json.dumps(prof, ensure_ascii=False, default=str))
        ozet = ozet_kur(prof)

        def islev(veri):
            t = (veri.get("tablo") or {}).get(tablo)
            if t is None:               # is surerken tablo cikarildi
                return
            t["ozet"] = ozet
            if t.get("rol_kaynak") != "elle":
                t["rol"], t["rol_kaynak"] = ozet["rol_oneri"]["rol"], "kod" if ozet["rol_oneri"]["rol"] else ""
        _guncelle(klasor, islev)
        _is_yaz(klasor, tablo, "ozet", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("01.1 kaynak özeti çıkarılamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        _is_yaz(klasor, tablo, "ozet", durum="hata", bit=time.time(), hata=str(e)[:400] or e.__class__.__name__)


def _isci():
    while True:
        with _KILIT:
            if not _KUYRUK:
                _ISCI[0] = None
                return
            klasor, tablo, sahip = _KUYRUK.pop(0)
            for no, k in enumerate(_KUYRUK):
                _ISLER.setdefault((k[0], k[1], "ozet"), {})["sira"] = no + 1
        _ozet_calistir(klasor, tablo, sahip)


def ozet_baslat(durum, tablo, esli=False):
    """Tablonun ozetini cikaran isi SIRAYA koyar (isler sirayla calisir). esli=True: testlerde ayni is parcaciginda."""
    klasor = _klasor(durum)
    _tablo(_oku(klasor), tablo)
    sahip = str(durum.get("_oturum_id") or "")
    with _KILIT:
        k = _ISLER.get((klasor, tablo, "ozet")) or {}
        if k.get("durum") in ("sirada", "calisiyor"):
            return
        _ISLER[(klasor, tablo, "ozet")] = {"durum": "sirada", "hata": "", "bas": time.time(), "bit": None,
                                             "sira": len(_KUYRUK) + (1 if _ISCI[0] is not None else 0)}
        _KUYRUK.append((klasor, tablo, sahip))
        baslat = _ISCI[0] is None
        if baslat and not esli:
            _ISCI[0] = threading.Thread(target=_isci, daemon=True)
            _ISCI[0].start()
    if esli:
        _isci()


# ===========================================================================
# OZET VE ROL ONERISI (profilden; sayilar tablonun tamamindan)
# ===========================================================================
def ozet_kur(prof):
    """Profil -> sayfada gosterilen ozet. Butun sayilar profil isinin (tam tablo) sayilari."""
    from fe_agent import profil_kural as pk
    satir = int(prof.get("satir") or 0)
    kolon = {k["ad"]: k for k in prof.get("kolonlar") or []}
    # ZAMAN KOLONLARI. Tarih tipindeki kolon «tarih», tarih olmayan ama donem bicimindeki (202401 gibi)
    # kolon «donem» satirinda gosterilir. (Profil, tarih kolonunu da donem adayi sayar; burada ayrilir.)
    donem, tarih = [], []
    for k in prof.get("kolonlar") or []:
        if k.get("tur") == pk.TUR_TARIH:
            tarih.append({"ad": k["ad"], "en_eski": _deger(k.get("min"))[:10], "en_yeni": _deger(k.get("max"))[:10],
                          "sayi": int(k.get("tekil") or 0)})
    for ad in prof.get("donem_adaylari") or []:
        k = kolon.get(ad) or {}
        if k.get("tur") == pk.TUR_TARIH:
            continue
        d = sorted(str(x) for x in (k.get("donem_degerleri") or []))
        donem.append({"ad": ad, "bicim": k.get("donem_bicim") or "", "sayi": len(d) or int(k.get("tekil") or 0),
                      "en_eski": d[0] if d else _deger(k.get("min")), "en_yeni": d[-1] if d else _deger(k.get("max"))})
    # ANAHTAR ADAYI: her satirda farkli VE anahtar olabilecek tipte (tam sayi ya da metin). Ondalikli olcu
    # (tutar gibi) ve zaman damgasi her satirda farkli olabilir ama anahtar degildir.
    anahtar = [ad for ad in prof.get("kimlik_adaylari") or []
               if (kolon.get(ad) or {}).get("tur") not in (pk.TUR_ONDALIK, pk.TUR_TARIH) and not (kolon.get(ad) or {}).get("ondalikli")]
    ozet = {"satir": satir, "kolon": int(prof.get("kolon") or len(kolon)), "motor": prof.get("motor") or "",
            "tekrar_satir": int(prof.get("duplicate") or 0),
            "anahtar": anahtar, "hedef": list(prof.get("hedef_adaylari") or []),
            "donem": donem, "tarih": tarih}
    ozet["rol_oneri"] = rol_oner(ozet)
    return ozet


def _deger(v):
    return "" if v is None else str(v)


def _say(n):
    return format(int(n), ",d").replace(",", ".")


def rol_oner(ozet):
    """Kodun rol onerisi ve gerekcesi (ozetteki sayilardan). Belirlenemezse rol bos.
    Not: bilesik anahtarin (kimlik + donem) tekilligi bu ozetle OLCULMEZ; sonraki bolumde olculecek."""
    zaman = [d["ad"] for d in ozet.get("donem") or []] + [t["ad"] for t in ozet.get("tarih") or []]
    if ozet.get("hedef"):
        return {"rol": "iskelet", "gerekce": "Yalnız 0 ve 1 değeri alan kolon var (%s)%s; hedef bu tabloda olabilir." % (
            ", ".join(ozet["hedef"][:3]), ("; zaman kolonu: " + ", ".join(zaman[:2])) if zaman else "")}
    if ozet.get("anahtar"):
        return {"rol": "boyut", "gerekce": "%s kolonu her satırda farklı (%s satır): anahtar başına tek satır." % (
            ", ".join(ozet["anahtar"][:3]), _say(ozet.get("satir") or 0))}
    if zaman:
        return {"rol": "islem", "gerekce": "Hiçbir kolon tek başına her satırda farklı değil ve zaman kolonu var (%s): "
                                           "aynı anahtar birden çok satırda geçiyor olabilir." % ", ".join(zaman[:2])}
    return {"rol": "", "gerekce": "Özetten rol çıkarılamadı (her satırda farklı kolon, 0/1 kolon ve zaman kolonu yok); "
                                  "rolü siz seçin."}


def rol_sec(durum, tablo, rol):
    rol = str(rol or "").strip()
    if rol and rol not in ROL_ADI:
        raise AdimHatasi("Bilinmeyen rol.")

    def islev(veri):
        t = _tablo(veri, tablo)
        if rol:
            t["rol"], t["rol_kaynak"] = rol, "elle"
        else:                                           # kodun onerisine don
            oneri = ((t.get("ozet") or {}).get("rol_oneri") or {}).get("rol") or ""
            t["rol"], t["rol_kaynak"] = oneri, "kod" if oneri else ""
    _guncelle(_klasor(durum), islev)


# ===========================================================================
# DIL MODELI: ACIKLAMASI OLMAYAN KOLONLAR
# ===========================================================================
def _oneri_calistir(klasor, tablo):
    _is_yaz(klasor, tablo, "oneri", durum="calisiyor", bas=time.time(), bit=None, hata="", yazilan=0)
    try:
        from fe_agent import llm as llm_mod, sozluk as sozluk_mod
        veri = _oku(klasor)
        t = _tablo(veri, tablo)
        var = t.get("aciklama") or {}
        eksik = [k for k in t["kolonlar"] if k not in var]
        if not eksik:
            _is_yaz(klasor, tablo, "oneri", durum="bitti", bit=time.time())
            return
        prof = _profil_oku(klasor, tablo) if t.get("ozet") else None
        if prof:
            profiller = [p for p in sozluk_mod.profil_cikar_profilden(prof) if p["ad"] in set(eksik)]
            satir = int(prof.get("satir") or 0)
            for p in profiller:
                p["satir"] = satir
        else:
            profiller = [{"ad": k, "tip": "", "null_oran": 0.0, "tekil": "",
                          "not": "tablonun özeti çıkarılmadı; yalnız kolon adı"} for k in eksik]
        baglam = {"veri_seti": tablo, "tanimlar": {k: v["metin"] for k, v in var.items()}}
        try:
            from fe_agent import kisaltma_okuma, tanim_hafiza
            hafiza = tanim_hafiza.tanimlar(klasor)
            kisa, kisa_t = kisaltma_okuma.baglam_kisaltmalari(hafiza)
            ornek = dict(hafiza)
            ornek.update(baglam["tanimlar"])
            baglam.update({"hafiza": hafiza, "kisaltmalar": kisa, "kisaltmalar_tahmini": kisa_t,
                           "tarz": llm_mod.yazim_tarzi(ornek)})
        except Exception:           # pylint: disable=broad-except
            pass
        aciklamalar, hata = llm_mod.sozluk_aciklama_uret(profiller, baglam=baglam)

        def islev(v2):
            t2 = (v2.get("tablo") or {}).get(tablo)
            if t2 is None:
                return 0
            n = 0
            for kolon, kayit in (aciklamalar or {}).items():
                metin = (kayit or {}).get("aciklama") if isinstance(kayit, dict) else kayit
                # is surerken elle ya da sozlukten dolan kolonun ustune yazilmaz
                if kolon not in (t2.get("aciklama") or {}) and _aciklama_koy(t2, kolon, metin, "dil modeli"):
                    n += 1
            return n
        yazilan = _guncelle(klasor, islev)
        if hata and not yazilan:
            _is_yaz(klasor, tablo, "oneri", durum="hata", bit=time.time(), hata=str(hata)[:400])
        else:
            _is_yaz(klasor, tablo, "oneri", durum="bitti", bit=time.time(), yazilan=yazilan,
                    hata=("Bazı kolonlar yazılamadı: %s" % str(hata)[:300]) if hata else "")
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("01.1 kaynak açıklamaları yazılamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        _is_yaz(klasor, tablo, "oneri", durum="hata", bit=time.time(), hata=str(e)[:400] or e.__class__.__name__)


def oneri_baslat(durum, tablo, esli=False):
    """Aciklamasi olmayan kolonlari dil modeline yazdirir (arka planda). Yazilanlar «Dil modeli» kaynagiyla gelir."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    if all(k in (t.get("aciklama") or {}) for k in t["kolonlar"]):
        raise AdimHatasi("Bu tabloda açıklaması olmayan kolon yok.")
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "oneri")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "oneri")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    if esli:
        _oneri_calistir(klasor, tablo)
    else:
        threading.Thread(target=_oneri_calistir, args=(klasor, tablo), daemon=True).start()


# ===========================================================================
# SAYFANIN VERISI
# ===========================================================================
def alan(durum):
    """Sayfanin cizdigi her sey (kolon listeleri haric: onlar tablo basina ayri istenir)."""
    klasor = _klasor(durum)
    veri = _oku(klasor)
    tablolar_ = []
    for ad in veri.get("tablolar") or []:
        t = veri["tablo"].get(ad) or {}
        acik = t.get("aciklama") or {}
        sayim = {}
        for v in acik.values():
            sayim[v.get("kaynak")] = sayim.get(v.get("kaynak"), 0) + 1
        ozet = t.get("ozet")
        tablolar_.append({
            "ad": ad, "kolon": len(t.get("kolonlar") or []), "sozluk": t.get("sozluk") or "",
            "aciklamali": len(acik), "kaynak_sayim": sayim,
            "ozet": ozet, "ozet_is": _is_durumu(klasor, ad, "ozet"), "oneri_is": _is_durumu(klasor, ad, "oneri"),
            "rol": t.get("rol") or "", "rol_kaynak": t.get("rol_kaynak") or "",
            "rol_oneri": (ozet or {}).get("rol_oneri"),
        })
    return {"tablolar": tablolar_, "en_az": EN_AZ_TABLO, "rol_adi": ROL_ADI, "kaynak_adi": KAYNAK_ADI,
            "onaylanabilir": len(tablolar_) >= EN_AZ_TABLO,
            "calisan": any((t["ozet_is"] or {}).get("durum") in ("sirada", "calisiyor")
                           or (t["oneri_is"] or {}).get("durum") == "calisiyor" for t in tablolar_)}


def islem(durum, ad, govde):
    """Sayfadan gelen tek istek. Doner: {"alan", "kolonlar" (istenirse)}."""
    govde = govde or {}
    tablo = str(govde.get("tablo") or "")
    cikti = {}
    if ad == "tablo_ekle":
        tablo_ekle(durum, tablo)
    elif ad == "tablo_cikar":
        tablo_cikar(durum, tablo)
    elif ad == "sozluk_sec":
        cikti["dolan"] = sozluk_sec(durum, tablo, govde.get("sozluk"))
    elif ad == "aciklama_yaz":
        aciklama_yaz(durum, tablo, str(govde.get("kolon") or ""), govde.get("metin"))
    elif ad == "ozet":
        ozet_baslat(durum, tablo)
    elif ad == "oneri":
        oneri_baslat(durum, tablo)
    elif ad == "rol":
        rol_sec(durum, tablo, govde.get("rol"))
    elif ad not in ("durum", "kolonlar"):
        raise AdimHatasi("Bilinmeyen işlem.")
    cikti["alan"] = alan(durum)
    if govde.get("kolonlar_tablo"):
        cikti["kolonlar"] = kolonlar(durum, str(govde["kolonlar_tablo"]))
    return cikti
