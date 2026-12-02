# -*- coding: utf-8 -*-
"""fe_agent/kaynak_sayfa.py - 01.1 «Kaynak Tablolar Mevcut» SAYFASI (arka uc).

Baz tablo birden cok kaynak tablodan kurulacaksa kullanici tablolari bu
sayfada toplar. Sayfa adim adim buyuyecek (gozlem araligi, birlestirme,
hedef, onizleme); BU SURUMDE olanlar:

  1. KAYNAKLAR      : tablo ekleme / cikarma. Kaynak ya bir Dataiku veri setidir ya da veritabani
     SUNUCUSUNDAKI bir tablodur (veri seti olarak tanimli olmayan SEMA.TABLO; fe_agent/sunucu_tablo.py:
     baglanti uzerinden yalniz SELECT ile okunur, akista hicbir sey olusturulmaz).
  2. ILK SATIRLAR   : tablo eklenince ILK 20 SATIRI gosterilir (Dataiku'nun
     kendi goruntulemesi gibi: tablo bastan sona OKUNMAZ, yalniz ilk satirlar
     cekilir). Satirlar kaydedilmez; sayfa acildikca yeniden okunur.
  3. KOLON OZETI    : her kolonun bos orani, tekil deger sayisi, en kucuk / en buyuk, ortalama, medyan,
     %1 / %5 / %95 / %99 (ILK 100.000 satirdan; arka planda hesaplanir, taslaga yazilir).
  4. KOLON ACIKLAMALARI (tablo basina):
       - tablonun ayri bir sozluk verisi varsa secilir, aciklamalar oradan dolar,
       - her kolonun aciklamasi ELLE yazilabilir / duzeltilebilir,
       - aciklamasi olmayan kolonlari DIL MODELI yazar (istenirse).
     Oncelik: elle > sozluk > dil modeli. Kaynak her satirda gorunur.

TABLONUN TAMAMINI TARAYAN IS YOK (onceki «Özeti Çıkar» kaldirildi: buyuk
kaynak tablolarda cok uzun suruyordu). Tabloyu kullanan isler (birlestirme)
tabloyu durdugu yerde okuyacak; webapp tabloyu kendine cekmez.

Dil modeli yalniz aciklama METNI yazar. Girdisi kolon adi ve tablonun ilk
satirlarindan TURETILMIS ozet (tip, bos orani, ornek); kimlik benzeri ve
kisisel veri kolonlarinin ornek degerleri gitmez (sozluk.profil_cikar).

KAYIT: calismanin klasorunde kaynak_sayfa.json (taslak; sayfa kapatilip acilinca
kaldigi yerden surer). Dil modeli isi arka planda calisir; sayfa durumu yoklar.
"""

import copy
import json
import re
import threading
import time

from fe_agent import sunucu_tablo
from fe_agent.akis_durum import AdimHatasi, _dataset_var_mi, _df_oku, metin_yaz

DOSYA = "kaynak_sayfa.json"
SURUM = 1
ACIKLAMA_EN_UZUN = 600

ONIZLEME_SATIR = 20          # tablo eklenince gosterilen satir
ONIZLEME_HUCRE_EN_UZUN = 80  # uzun deger kisaltilir (tamami ipucunda degil; yalniz gosterim)
# KOLON OZETI: her kolonun bos orani, tekil deger sayisi; sayisalda en kucuk / %1 / %5 / medyan / ortalama /
# %95 / %99 / en buyuk; tarihte en kucuk / en buyuk; metinde en sik degerler. Tablonun ILK OZET_SATIR satirindan
# hesaplanir (tablo bastan sona okunmaz); ekranda "ilk N satirdan" diye yazar. Dil modeline giden turetilmis
# ozet de ayni satirlardan cikar.
OZET_SATIR = 100000
ONERI_SATIR = 10000          # dil modelinin kolon profili (tip, ornek guvenligi) icin okunan ilk satir
OZET_EN_SIK = 3              # metin kolonunda gosterilen en sik deger sayisi
OZET_DEGER_EN_UZUN = 40
# Dataiku sema tipi -> ekranda gorunen tip
_TIP_ADI = {"string": "metin", "bigint": "tam sayı", "int": "tam sayı", "smallint": "tam sayı", "tinyint": "tam sayı",
            "double": "ondalıklı", "float": "ondalıklı", "decimal": "ondalıklı", "boolean": "mantıksal",
            "date": "tarih", "dateonly": "tarih", "datetimenotz": "tarih"}
KAYNAK_ADI = {"elle": "Elle", "sozluk": "Sözlük", "dil modeli": "Dil modeli"}
# Bir aciklamanin ustune hangi kaynak yazabilir (buyuk olan kalir)
_ONCELIK = {"dil modeli": 1, "sozluk": 2, "elle": 3}

_KILIT = threading.RLock()
_BELLEK = {}                # yol -> veri (dosya yazilamasa da ayni surecte gecerli)
_ISLER = {}                 # (klasor, tablo, tur) -> {"durum", "hata", "bas", "bit"}


# ===========================================================================
# KAYIT
# ===========================================================================
def _klasor(durum):
    from fe_agent.akis_faz01 import amp_klasor_adi
    return str(amp_klasor_adi(durum)).strip("/")


def _yol(klasor):
    return "/%s/%s" % (klasor, DOSYA)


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


def _satir_oku(ad, limit, onbellek=True):
    """Tablonun ILK `limit` satiri: Dataiku veri seti ya da sunucu tablosu (ikisi de bastan sona okunmaz).
    onbellek=False: okunan satirlar bellekte TUTULMAZ (kolon ozetinin buyuk okumasi icin)."""
    if sunucu_tablo.sunucu_mu(ad):
        return sunucu_tablo.oku(ad, limit, onbellek=onbellek)
    return _df_oku(ad, limit=limit, onbellek=onbellek)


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
    klasor = _klasor(durum)
    bas = None
    if sunucu_tablo.sunucu_mu(ad):
        sunucu_tablo.ad_coz(ad)                                 # bicim denetimi (arama sonucundan gelen ad)
    elif not _dataset_var_mi(ad):
        # Dataiku veri seti degil: SEMA.TABLO yazildiysa veritabani sunucusunda aranir (bilinen baglantilarda).
        sema, tablo = sunucu_tablo.sema_tablo(ad)
        if not sema:
            raise AdimHatasi("«%s» veri setine erişemedim; adını kontrol edin. Veritabanı sunucusundaki bir tablo "
                             "için ŞEMA.TABLO biçiminde yazın." % ad)
        ad, bas = sunucu_tablo.bul(sema, tablo, ONIZLEME_SATIR)
    if ad in (_oku(klasor).get("tablolar") or []):
        raise AdimHatasi("«%s» zaten eklendi." % gorunen_ad(ad))
    if bas is None:
        try:
            bas = _satir_oku(ad, ONIZLEME_SATIR)
        except AdimHatasi:
            raise
        except Exception as e:      # pylint: disable=broad-except
            raise AdimHatasi("«%s» tablosu okunamadı: %s" % (gorunen_ad(ad), str(e)[:160]))
    kolonlar = [str(c) for c in bas.columns]
    if not kolonlar:
        raise AdimHatasi("«%s» tablosunda kolon yok." % gorunen_ad(ad))
    turler = _tipler(ad, bas)

    def islev(veri):
        veri.setdefault("tablolar", []).append(ad)
        veri.setdefault("tablo", {})[ad] = {"kolonlar": kolonlar, "tur": turler, "sozluk": "", "aciklama": {}}
    _guncelle(klasor, islev)
    return ad, _onizleme_kur(bas)


def gorunen_ad(ad):
    """Ekranda gorunen tablo adi (sunucu tablosunda SEMA.TABLO)."""
    try:
        return sunucu_tablo.gorunen(ad)[0] if sunucu_tablo.sunucu_mu(ad) else str(ad)
    except AdimHatasi:
        return str(ad)


def _tipler(ad, bas):
    """{kolon: tip}: once veri setinin SEMASINDAN (tablo okunmaz); okunamazsa (ve sunucu tablosunda) ilk
    satirlarin tipinden."""
    try:
        if sunucu_tablo.sunucu_mu(ad):
            raise ValueError("sunucu tablosu")
        import dataiku
        sema = {str(k.get("name")): str(k.get("type") or "") for k in (dataiku.Dataset(ad).read_schema() or [])
                if isinstance(k, dict) and k.get("name")}
    except Exception:           # pylint: disable=broad-except
        sema = {}
    cikti = {}
    for k in bas.columns:
        ham = sema.get(str(k))
        if ham:
            cikti[str(k)] = _TIP_ADI.get(ham.lower(), ham)
            continue
        tip = str(bas[k].dtype)
        cikti[str(k)] = ("tarih" if "datetime" in tip else "mantıksal" if tip == "bool" else
                         "tam sayı" if tip.startswith(("int", "Int", "uint")) else
                         "ondalıklı" if tip.startswith("float") else "metin")
    return cikti


def _hucre(v):
    """Onizlemede bir hucrenin metni (bos hucre bos metin; uzun deger kisalir)."""
    try:
        if v is None or (isinstance(v, float) and v != v):
            return ""
        import pandas as pd
        if v is pd.NaT:
            return ""
    except Exception:           # pylint: disable=broad-except
        pass
    if isinstance(v, float) and v == int(v) and abs(v) < 1e15:
        m = str(int(v))
    else:
        m = str(v)
    if m.endswith(" 00:00:00"):
        m = m[:-9]
    return m if len(m) <= ONIZLEME_HUCRE_EN_UZUN else m[:ONIZLEME_HUCRE_EN_UZUN - 1] + "…"


def _onizleme_kur(bas):
    bas = bas.head(ONIZLEME_SATIR)
    return {"kolonlar": [str(c) for c in bas.columns],
            "satirlar": [[_hucre(v) for v in r] for r in bas.itertuples(index=False, name=None)],
            "adet": int(len(bas))}


def onizleme(durum, tablo):
    """Tablonun ILK SATIRLARI ({"kolonlar", "satirlar", "adet"}). Tablo bastan sona okunmaz; satirlar
    kaydedilmez (her istekte kaynaktan, kisa sure bellekte tutulan okumayla)."""
    _tablo(_oku(_klasor(durum)), tablo)
    try:
        return _onizleme_kur(_satir_oku(tablo, ONIZLEME_SATIR))
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("«%s» tablosunun ilk satırları okunamadı: %s" % (gorunen_ad(tablo), str(e)[:160]))


def tablo_cikar(durum, ad):
    klasor = _klasor(durum)

    def islev(veri):
        veri["tablolar"] = [t for t in veri.get("tablolar") or [] if t != ad]
        (veri.get("tablo") or {}).pop(ad, None)
        from fe_agent import iskelet        # iskelet bu tabloysa plani ve denetimi de silinir
        iskelet.tablo_cikti(veri, ad)
    _guncelle(klasor, islev)
    with _KILIT:
        _ISLER.pop((klasor, ad, "oneri"), None)
        _ISLER.pop((klasor, ad, "ozet"), None)


# ===========================================================================
# KOLON OZETI
# ===========================================================================
def _sayi(v):
    """JSON'a yazilabilir sayi (6 anlamli basamak); sayi degilse None."""
    try:
        f = float(v)
    except Exception:           # pylint: disable=broad-except
        return None
    if f != f or f in (float("inf"), float("-inf")):
        return None
    if f == int(f) and abs(f) < 1e15:
        return int(f)
    return float("%.6g" % f)


def _sayisal_seri(s):
    """Kolon sayisalsa sayi serisi (bos olmayanlar), degilse None. Metin olarak duran rakamlar (kod gibi)
    sayiya CEVRILMEZ; yalniz gercekten sayi tipindeki degerler (Decimal dahil) sayilir."""
    import numbers
    import pandas as pd
    if pd.api.types.is_bool_dtype(s):
        return None
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce").dropna()
    dolu = s.dropna()
    if s.dtype == object and len(dolu):
        try:
            import decimal
            if all(isinstance(v, (numbers.Number, decimal.Decimal)) and not isinstance(v, bool) for v in dolu):
                return pd.to_numeric(dolu.map(float), errors="coerce").dropna()
        except Exception:       # pylint: disable=broad-except
            return None
    return None


def ozet_hesapla(bas):
    """Kolon ozeti: {"satir", "kolon": {ad: {"tur", "bos", "tekil", ...}}}. Butun sayilar burada, kodla hesaplanir."""
    import pandas as pd
    from fe_agent import sozluk as sozluk_mod
    satir = int(len(bas))
    kolon = {}
    for k in bas.columns:
        s = bas[k]
        dolu = s.dropna()
        try:
            tekil = int(dolu.nunique())
        except Exception:       # pylint: disable=broad-except
            tekil = int(dolu.astype(str).nunique())
        kayit = {"bos": round(1.0 - float(len(dolu)) / satir, 6) if satir else None, "tekil": tekil}
        sayi = _sayisal_seri(s)
        if sayi is not None:
            kayit["tur"] = "sayısal"
            if len(sayi):
                q = sayi.quantile([0.01, 0.05, 0.5, 0.95, 0.99]).tolist()
                kayit.update({"min": _sayi(sayi.min()), "p1": _sayi(q[0]), "p5": _sayi(q[1]), "medyan": _sayi(q[2]),
                              "ort": _sayi(sayi.mean()), "p95": _sayi(q[3]), "p99": _sayi(q[4]),
                              "max": _sayi(sayi.max()),
                              "tam": bool((sayi == sayi.round()).all())})
        elif pd.api.types.is_datetime64_any_dtype(s):
            kayit["tur"] = "tarih"
            if len(dolu):
                kayit.update({"min": _hucre(dolu.min()), "max": _hucre(dolu.max())})
        else:
            kayit["tur"] = "metin"
            # EN SIK DEGERLER yalniz ornek degeri paylasilabilir kolonda tutulur: kimlik benzeri, kisisel veri
            # ya da uzun metin kolonunun degerleri taslaga YAZILMAZ (sozluk._ornek_guvenli_mi).
            try:
                guvenli, _neden = sozluk_mod._ornek_guvenli_mi(s, satir, str(k))
            except Exception:   # pylint: disable=broad-except
                guvenli = False
            if guvenli and len(dolu):
                sayim = dolu.astype(str).value_counts().head(OZET_EN_SIK)
                kayit["en_sik"] = [[str(d)[:OZET_DEGER_EN_UZUN], round(float(n) / satir, 6)] for d, n in sayim.items()]
        kolon[str(k)] = kayit
    return {"satir": satir, "kolon": kolon}


def _dagilim_metni(o):
    """Sayisal kolonun dil modeline giden dagilim satiri (sayilar ozet_hesapla'dan)."""
    return " · ".join("%s %s" % (ad, o[a]) for ad, a in (("min", "min"), ("%1", "p1"), ("%5", "p5"), ("medyan", "medyan"),
                                                           ("ortalama", "ort"), ("%95", "p95"), ("%99", "p99"),
                                                           ("maks", "max")) if o.get(a) is not None)


def _ozet_yaz(klasor, tablo, ozet):
    def islev(veri):
        t = (veri.get("tablo") or {}).get(tablo)
        if t is not None:
            t["ozet"] = dict(ozet, zaman=time.time(), istenen=OZET_SATIR)
    _guncelle(klasor, islev)


def _ozet_calistir(klasor, tablo):
    _is_yaz(klasor, tablo, "ozet", durum="calisiyor", bas=time.time(), bit=None, hata="")
    try:
        # buyuk okuma bellekte tutulmaz: ozet hesaplanir, satirlar birakilir
        _ozet_yaz(klasor, tablo, ozet_hesapla(_satir_oku(tablo, OZET_SATIR, onbellek=False)))
        _is_yaz(klasor, tablo, "ozet", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("01.1 kolon özeti hesaplanamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        _is_yaz(klasor, tablo, "ozet", durum="hata", bit=time.time(), hata=str(e)[:300] or e.__class__.__name__)


def ozet_baslat(durum, tablo, esli=False):
    """Tablonun kolon ozetini (ilk OZET_SATIR satirdan) arka planda hesaplar ve taslaga yazar."""
    klasor = _klasor(durum)
    _tablo(_oku(klasor), tablo)
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "ozet")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "ozet")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    if esli:
        _ozet_calistir(klasor, tablo)
    else:
        threading.Thread(target=_ozet_calistir, args=(klasor, tablo), daemon=True).start()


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
    """Bir tablonun kolonlari: [{"ad", "tur", "metin", "kaynak", "ozet"}] (tur: veri setinin semasindan;
    ozet: kolon ozeti hesaplandiysa o kolonun kaydi, yoksa None)."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    turler = t.get("tur") or {}
    if not turler:
        # Tipler kaydedilmeden once eklenmis tablo: tipler simdi bulunur ve taslaga yazilir (bir kez).
        try:
            turler = _tipler(tablo, _satir_oku(tablo, ONIZLEME_SATIR))
        except Exception:       # pylint: disable=broad-except
            turler = {}
        if turler:
            def islev(veri):
                _tablo(veri, tablo)["tur"] = turler
            try:
                _guncelle(klasor, islev)
            except AdimHatasi:
                pass
    cikti = []
    ozet = (t.get("ozet") or {}).get("kolon") or {}
    # SUNUCU TABLOSUNDA tip ilk 20 satirdan tahmin edilir (sema yok): ilk satirlari bos olan metin kolonu
    # «ondalıklı» gorunurdu. Kolon ozeti varsa tip ORADAN (cok daha fazla satir) duzeltilir.
    sunucu = sunucu_tablo.sunucu_mu(tablo)
    for k in t["kolonlar"]:
        a = (t.get("aciklama") or {}).get(k) or {}
        o = ozet.get(k)
        tur = turler.get(k, "")
        if sunucu and o:
            if o.get("tur") in ("metin", "tarih"):
                tur = o["tur"]
            elif o.get("tur") == "sayısal" and "tam" in o:
                tur = "tam sayı" if o["tam"] else "ondalıklı"
        cikti.append({"ad": k, "tur": tur, "metin": a.get("metin") or "", "kaynak": a.get("kaynak") or "",
                      "ozet": o})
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
        # TURETILMIS OZET tablonun ILK SATIRLARINDAN (tablo bastan sona okunmaz). Kimlik benzeri ve kisisel
        # veri kolonlarinin ornek degerleri gitmez (sozluk.profil_cikar). Satirlar okunamazsa yalniz kolon adi.
        # Sayisal kolonun dagilimi KOLON OZETINDEN (min, %1, %5, medyan, ortalama, %95, %99, maks): sayilari kod
        # hesaplar, dil modeli yalniz okur. Dagilim da yalniz ornegi paylasilabilir kolonda gider.
        try:
            bas = _satir_oku(tablo, ONERI_SATIR)
            profiller = [p for p in sozluk_mod.profil_cikar(bas) if p["ad"] in set(eksik)]
            # dagilim: kayitli kolon ozeti varsa ORADAN (ilk OZET_SATIR satir); yoksa bu okumadan hesaplanir
            ozet = t.get("ozet") or ozet_hesapla(bas)
            for p in profiller:
                p["satir"] = int(len(bas))
                o = (ozet.get("kolon") or {}).get(p["ad"]) or {}
                if p.get("dagilim") and o.get("tur") == "sayısal" and _dagilim_metni(o):
                    p["dagilim"] = _dagilim_metni(o)
        except Exception:           # pylint: disable=broad-except
            profiller = []
        if not profiller:
            profiller = [{"ad": k, "tip": "", "null_oran": 0.0, "tekil": "",
                          "not": "ilk satırlar okunamadı; yalnız kolon adı"} for k in eksik]
        baglam = {"veri_seti": gorunen_ad(tablo), "tanimlar": {k: v["metin"] for k, v in var.items()}}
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


def oneri_baslat(durum, tablo, esli=False, yeniden=False):
    """Aciklamasi olmayan kolonlari dil modeline yazdirir (arka planda). Yazilanlar «Dil modeli» kaynagiyla gelir.
    yeniden=True: dil modelinin DAHA ONCE yazdiklari once silinir ve yeniden yazdirilir (elle yazilanlara ve
    sozlukten gelenlere dokunulmaz)."""
    klasor = _klasor(durum)
    if yeniden:
        with _KILIT:
            if (_ISLER.get((klasor, tablo, "oneri")) or {}).get("durum") == "calisiyor":
                return

        def sil(veri):
            t0 = _tablo(veri, tablo)
            t0["aciklama"] = {k: v for k, v in (t0.get("aciklama") or {}).items() if v.get("kaynak") != "dil modeli"}
        _guncelle(klasor, sil)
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
    """Sayfanin cizdigi her sey (kolon listeleri ve ilk satirlar haric: onlar tablo basina ayri istenir)."""
    klasor = _klasor(durum)
    veri = _oku(klasor)
    tablolar_ = []
    for ad in veri.get("tablolar") or []:
        t = veri["tablo"].get(ad) or {}
        acik = t.get("aciklama") or {}
        sayim = {}
        for v in acik.values():
            sayim[v.get("kaynak")] = sayim.get(v.get("kaynak"), 0) + 1
        yer = ""
        if sunucu_tablo.sunucu_mu(ad):
            try:
                yer = "Sunucu tablosu, bağlantı: %s" % sunucu_tablo.gorunen(ad)[1]
            except AdimHatasi:
                yer = "Sunucu tablosu"
        tablolar_.append({"ad": ad, "gorunen": gorunen_ad(ad), "yer": yer,
                          "kolon": len(t.get("kolonlar") or []), "sozluk": t.get("sozluk") or "",
                          "aciklamali": len(acik), "kaynak_sayim": sayim,
                          "oneri_is": _is_durumu(klasor, ad, "oneri"),
                          "ozet_is": _is_durumu(klasor, ad, "ozet"),
                          # eski: ozet su anki OZET_SATIR ile hesaplanmamis (sayfa bir kez yeniden hesaplatir)
                          "ozet": ({"satir": int(t["ozet"].get("satir") or 0), "zaman": t["ozet"].get("zaman") or 0,
                                    "eski": t["ozet"].get("istenen") != OZET_SATIR}
                                   if t.get("ozet") else None)})
    from fe_agent import iskelet
    isk = iskelet.alan(klasor, veri)
    return {"tablolar": tablolar_, "kaynak_adi": KAYNAK_ADI, "onizleme_satir": ONIZLEME_SATIR,
            "ozet_satir": OZET_SATIR, "iskelet": isk,
            "calisan": ((isk["is"] or {}).get("durum") == "calisiyor"
                        or any((t[i] or {}).get("durum") == "calisiyor" for t in tablolar_ for i in ("oneri_is", "ozet_is")))}


def islem(durum, ad, govde):
    """Sayfadan gelen tek istek. Doner: {"alan", "kolonlar" (istenirse), "onizleme" (ilk satirlar)}."""
    govde = govde or {}
    tablo = str(govde.get("tablo") or "")
    cikti = {}
    if ad == "tablo_ekle":
        # eklenen tablonun ilk satirlari ayni cevapta; ad sunucu tablosunda "sql:..." olarak doner
        cikti["onizleme_tablo"], cikti["onizleme"] = tablo_ekle(durum, tablo)
        ozet_baslat(durum, cikti["onizleme_tablo"])           # kolon ozeti arka planda (ilk OZET_SATIR satir)
    elif ad == "ozet":
        ozet_baslat(durum, tablo)
    elif ad in ("iskelet_kaydet", "iskelet_denetle", "iskelet_oner"):
        # BIRLESTIRME 1. bolum (fe_agent/iskelet.py): iskelet, gozlem araligi, hedef
        from fe_agent import iskelet
        if ad == "iskelet_oner":
            cikti["oneri"] = iskelet.oner(durum)
        else:
            if ad == "iskelet_kaydet":
                iskelet.kaydet(durum, govde.get("plan"))
            iskelet.denetim_baslat(durum)
    elif ad == "sunucu_ara":
        # oneri: yazarken gelen istek (tablo listesi hazir degilken sunucu her harfte sorgulanmaz)
        cikti["sunucu"] = sunucu_tablo.ara(govde.get("metin"), haric=tablolar(durum), oneri=bool(govde.get("oneri")))
    elif ad == "katalog_yenile":
        sunucu_tablo.katalog_hazirla(tazele=True)             # «Listeyi Yenile»: sunucudaki tablo listesi de tazelenir
    elif ad == "onizleme":
        cikti["onizleme"] = onizleme(durum, tablo)
        cikti["onizleme_tablo"] = tablo
    elif ad == "tablo_cikar":
        tablo_cikar(durum, tablo)
    elif ad == "sozluk_sec":
        cikti["dolan"] = sozluk_sec(durum, tablo, govde.get("sozluk"))
    elif ad == "aciklama_yaz":
        aciklama_yaz(durum, tablo, str(govde.get("kolon") or ""), govde.get("metin"))
    elif ad == "oneri":
        oneri_baslat(durum, tablo, yeniden=bool(govde.get("yeniden")))
    elif ad not in ("durum", "kolonlar"):
        raise AdimHatasi("Bilinmeyen işlem.")
    if ad == "durum" and not govde.get("yoklama"):
        try:
            sunucu_tablo.katalog_hazirla()                    # sayfa acilinca sunucudaki tablo listesi arka planda okunur
        except Exception:       # pylint: disable=broad-except
            pass
    cikti["alan"] = alan(durum)
    if govde.get("kolonlar_tablo"):
        cikti["kolonlar"] = kolonlar(durum, str(govde["kolonlar_tablo"]))
    return cikti
