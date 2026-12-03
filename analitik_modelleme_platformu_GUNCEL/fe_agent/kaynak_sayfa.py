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
       - tablonun ayri bir sozlugu varsa secilir, aciklamalar oradan dolar. Sozluk bir Dataiku veri seti ya da
         projedeki bir KLASORDE duran .xlsx / .csv dosyasi olabilir (fe_agent/xlsx_oku.py),
       - sozlukten gelen her aciklama icin DIL MODELI KENDI ONERISINI yazar (sozlukteki tanimi esas alip
         duzeltir / tamamlar). Oneri ayri gorunur; kullanici kabul ederse aciklamanin yerine gecer,
       - her kolonun aciklamasi ELLE yazilabilir / duzeltilebilir,
       - aciklamasi olmayan kolonlari DIL MODELI yazar (istenirse).
     Oncelik: elle > sozluk > dil modeli. Kaynak her satirda gorunur.

TABLONUN TAMAMINI TARAYAN IS YOK (onceki «Özeti Çıkar» kaldirildi: buyuk
kaynak tablolarda cok uzun suruyordu). Tabloyu kullanan isler (birlestirme)
tabloyu durdugu yerde okuyacak; webapp tabloyu kendine cekmez.

Dil modeli yalniz aciklama METNI yazar. Girdisi kolon adi ve tablonun ilk
satirlarindan TURETILMIS ozet (tip, bos orani, ornek); kimlik benzeri ve
kisisel veri kolonlarinin ornek degerleri gitmez (sozluk.profil_cikar).

TABLO HAFIZASI (calismalar arasi, kalici)
  Bir tablonun ACIKLAMASI, SOZLUK SECIMI ve KOLON ACIKLAMALARI (en son haliyle)
  calismadan bagimsiz olarak da saklanir: /_kaynak_tablo_hafizasi/<anahtar>.json
  Ayni tablo BASKA bir calismada (yeni oturumda) eklenince bunlar kendiliginden
  gelir. Her degisiklikte guncellenir; tablo sayfadan cikarilinca SILINMEZ.
  Anahtar: Dataiku veri setinde adi, sunucu tablosunda SEMA.TABLO (baglantidan bagimsiz).

KAYIT: calismanin klasorunde kaynak_sayfa.json (taslak; sayfa kapatilip acilinca
kaldigi yerden surer). Dil modeli isi arka planda calisir; sayfa durumu yoklar.
"""

import copy
import hashlib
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
# "iyilestirme": sozlukteki tanim icin dil modelinin onerdigi ve KULLANICININ KABUL ETTIGI metin
KAYNAK_ADI = {"elle": "Elle", "sozluk": "Sözlük", "dil modeli": "Dil modeli", "iyilestirme": "Sözlük + dil modeli"}
# Bir aciklamanin ustune hangi kaynak yazabilir (buyuk olan kalir)
_ONCELIK = {"dil modeli": 1, "sozluk": 2, "elle": 3, "iyilestirme": 3}
# SOZLUK DOSYASI: sozluk bir Dataiku veri seti olabilecegi gibi projedeki bir KLASORDE duran .xlsx / .csv de olabilir.
# Taslakta adi "dosya:<KLASOR>/<yol>"; ekranda "<KLASOR>/<yol>".
DOSYA_ON_EK = "dosya:"
SOZLUK_UZANTILARI = (".xlsx", ".csv")
SOZLUK_DOSYA_OMRU_SN = 120.0
_SOZLUK_DOSYA = {"zaman": 0.0, "liste": None}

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
        hafiza_esle(veri)


# ===========================================================================
# TABLO HAFIZASI (calismalar arasi)
# ===========================================================================
HAFIZA_KLASORU = "/_kaynak_tablo_hafizasi"
_HAFIZA_YAZILAN = {}        # anahtar -> son yazilan kayit (degismediyse yeniden yazilmaz)


def hafiza_anahtari(ad):
    """Tablonun hafiza anahtari: sunucu tablosunda SEMA.TABLO (hangi baglantidan eklenirse eklensin ayni)."""
    return gorunen_ad(ad).upper() if sunucu_tablo.sunucu_mu(ad) else str(ad)


def _hafiza_yolu(anahtar):
    return "%s/%s.json" % (HAFIZA_KLASORU, hashlib.sha1(anahtar.encode("utf-8")).hexdigest()[:20])


def _hafiza_dosya_oku(yol):
    try:
        from fe_agent import spark_is
        from fe_agent.akis_durum import _folder
        return spark_is.json_oku(_folder(), yol)
    except Exception:           # pylint: disable=broad-except
        return None


def _hafiza_dosya_yaz(yol, metin):
    return bool(metin_yaz(yol, metin))


def hafiza_oku(ad):
    """Tablonun kalici kaydi: {"sozluk", "tablo_aciklama", "aciklama": {kolon: {"metin", "kaynak"}}, "zaman"}; yoksa None."""
    kayit = _hafiza_dosya_oku(_hafiza_yolu(hafiza_anahtari(ad)))
    return kayit if isinstance(kayit, dict) and isinstance(kayit.get("aciklama"), dict) else None


def hafiza_esle(veri):
    """Sayfadaki her tablonun aciklamasini, sozluk secimini ve kolon aciklamalarini kalici hafizaya yazar (yalniz
    degisen tablo yazilir). Tabloda artik olmayan kolonlarin eski aciklamalari hafizada KALIR."""
    for ad in veri.get("tablolar") or []:
        t = (veri.get("tablo") or {}).get(ad)
        if not t:
            continue
        anahtar = hafiza_anahtari(ad)
        with _KILIT:
            eski = _HAFIZA_YAZILAN.get(anahtar)
        if eski is None:
            eski = hafiza_oku(ad) or {}
        simdiki = set(t.get("kolonlar") or [])
        aciklama = {k: v for k, v in (eski.get("aciklama") or {}).items() if k not in simdiki}
        for k, v in (t.get("aciklama") or {}).items():
            if v.get("metin"):
                aciklama[k] = {"metin": v["metin"], "kaynak": v.get("kaynak") or "elle"}
        kayit = {"ad": anahtar, "sozluk": t.get("sozluk") or "", "tablo_aciklama": t.get("tablo_aciklama") or "",
                 "aciklama": aciklama}
        if {k: eski.get(k) for k in ("sozluk", "tablo_aciklama", "aciklama")} == {k: kayit[k] for k in ("sozluk", "tablo_aciklama", "aciklama")}:
            continue
        if not eski and not (kayit["sozluk"] or kayit["tablo_aciklama"] or aciklama):
            continue            # hic bir sey yazilmamis yeni tablo: bos kayit olusturulmaz
        if _hafiza_dosya_yaz(_hafiza_yolu(anahtar), json.dumps(dict(kayit, zaman=time.time()), ensure_ascii=False)):
            with _KILIT:
                _HAFIZA_YAZILAN[anahtar] = kayit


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

    # TABLO HAFIZASI: bu tablo daha once (baska bir calismada da olabilir) aciklandiysa en son hali geri gelir
    hafiza = hafiza_oku(ad)

    def islev(veri):
        veri.setdefault("tablolar", []).append(ad)
        t = veri.setdefault("tablo", {})[ad] = {"kolonlar": kolonlar, "tur": turler, "sozluk": "", "aciklama": {}}
        if hafiza:
            t["sozluk"] = str(hafiza.get("sozluk") or "")
            t["tablo_aciklama"] = _temiz_metin(hafiza.get("tablo_aciklama"))
            for k in kolonlar:
                v = hafiza["aciklama"].get(k)
                if isinstance(v, dict) and v.get("metin"):
                    t["aciklama"][k] = {"metin": _temiz_metin(v["metin"]), "kaynak": v.get("kaynak") if v.get("kaynak") in _ONCELIK else "elle"}
            if t["aciklama"] or t["sozluk"] or t["tablo_aciklama"]:
                t["hafizadan"] = {"kolon": len(t["aciklama"]), "zaman": hafiza.get("zaman") or 0}
    _guncelle(klasor, islev)
    return ad, _onizleme_kur(bas)


def tablo_aciklama_yaz(durum, tablo, metin):
    """Tablonun kendi aciklamasi (tablo ne tutar). Dil modeline baglam olarak gider; kalici hafizaya da yazilir."""
    metin = _temiz_metin(metin)

    def islev(veri):
        _tablo(veri, tablo)["tablo_aciklama"] = metin
    _guncelle(_klasor(durum), islev)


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
        _ISLER.pop((klasor, ad, "iyilestir"), None)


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


def _proje_klasorleri():
    """Projedeki klasorler: [(ad, kimlik)]. Platformun kendi calisma klasoru haric."""
    import dataiku
    from fe_agent.akis_durum import HAFIZA_FOLDER
    cikti = []
    for f in dataiku.api_client().get_default_project().list_managed_folders():
        ad, kimlik = str(f.get("name") or f.get("id") or ""), str(f.get("id") or "")
        if kimlik and HAFIZA_FOLDER not in (ad, kimlik):
            cikti.append((ad, kimlik))
    return cikti


def _klasor_yollari(kimlik):
    import dataiku
    return list(dataiku.Folder(kimlik).list_paths_in_partition() or [])


def _klasor_dosyasi(kimlik, yol):
    import dataiku
    with dataiku.Folder(kimlik).get_download_stream(yol) as akis:
        return akis.read()


def sozluk_dosyalari(tazele=False):
    """Projedeki klasorlerde duran sozluk adayi dosyalar (.xlsx / .csv):
    [{"ad": "dosya:KLASOR/yol", "gorunen": "KLASOR/yol", "klasor", "kimlik", "yol"}]."""
    with _KILIT:
        if (not tazele and _SOZLUK_DOSYA["liste"] is not None
                and time.time() - _SOZLUK_DOSYA["zaman"] <= SOZLUK_DOSYA_OMRU_SN):
            return list(_SOZLUK_DOSYA["liste"])
    liste = []
    try:
        for ad, kimlik in _proje_klasorleri():
            try:
                yollar = _klasor_yollari(kimlik)
            except Exception:   # pylint: disable=broad-except
                continue
            for yol in sorted(yollar):
                if str(yol).lower().endswith(SOZLUK_UZANTILARI):
                    gorunen = "%s/%s" % (ad, str(yol).lstrip("/"))
                    liste.append({"ad": DOSYA_ON_EK + gorunen, "gorunen": gorunen, "klasor": ad, "kimlik": kimlik, "yol": yol})
    except Exception:           # pylint: disable=broad-except
        liste = []
    with _KILIT:
        _SOZLUK_DOSYA.update(zaman=time.time(), liste=liste)
    return list(liste)


def _dosya_bul(metin):
    """Yazilan adi sozluk dosyasina cozer: "dosya:KLASOR/yol", "KLASOR/yol" ya da yalniz dosya adi (uzantili / uzantisiz).
    Bulunamazsa None; birden cok dosya uyuyorsa AdimHatasi."""
    m = str(metin or "").strip()
    if m.startswith(DOSYA_ON_EK):
        m = m[len(DOSYA_ON_EK):]
    m = m.strip("/").casefold()
    if not m:
        return None
    dosyalar = sozluk_dosyalari()
    tam = [d for d in dosyalar if d["gorunen"].casefold() == m]
    if tam:
        return tam[0]
    def kisa(d):
        ad = d["gorunen"].rsplit("/", 1)[-1].casefold()
        return ad, ad.rsplit(".", 1)[0]
    uyan = [d for d in dosyalar if m in kisa(d)]
    if len(uyan) > 1:
        raise AdimHatasi("«%s» adında birden çok dosya var (%s); klasörüyle birlikte seçin."
                         % (metin, ", ".join(d["gorunen"] for d in uyan[:4])))
    return uyan[0] if uyan else None


def sozluk_gorunen(ad):
    """Sozlugun ekranda gorunen adi (dosyada "KLASOR/yol")."""
    ad = str(ad or "")
    return ad[len(DOSYA_ON_EK):] if ad.startswith(DOSYA_ON_EK) else ad


_ACIKLAMA_ADI = re.compile(r"ACIKLAMA|AÇIKLAMA|TANIM|DESC|COMMENT|YORUM", re.I)


def _sozluk_haritasi(df, kolonlar):
    """Sozluk tablosundan {KOLON (buyuk harf): aciklama}. Doner: (harita, ad kolonu, aciklama kolonu).
    AD KOLONU: degerleri tablonun kolon adlariyla EN COK eslesen kolon (adi ne olursa olsun).
    ACIKLAMA KOLONU: adi aciklama / tanim / description olan kolon; yoksa ve sozluk iki kolonluysa digeri."""
    from fe_agent import sozluk_calisma
    if df is None or not len(df.columns) or not len(df):
        return {}, None, None
    hedef = {str(k).strip().upper() for k in kolonlar}
    en_iyi, ad_k = 0, None
    for c in df.columns:
        n = len({str(v).strip().upper() for v in df[c].dropna()} & hedef)
        if n > en_iyi:
            en_iyi, ad_k = n, c
    if ad_k is None:
        return {}, None, None
    tanim_k = sozluk_calisma.tanim_kolonu_bul(df)
    if tanim_k is None or tanim_k == ad_k:
        adaylar = [c for c in df.columns if c != ad_k and _ACIKLAMA_ADI.search(str(c))]
        digerleri = [c for c in df.columns if c != ad_k]
        tanim_k = adaylar[0] if adaylar else (digerleri[0] if len(digerleri) == 1 else None)
    if tanim_k is None:
        return {}, ad_k, None
    harita = {}
    for ad, tanim in zip(df[ad_k], df[tanim_k]):
        if ad is None or tanim is None or ad != ad or tanim != tanim:
            continue
        ad, tanim = str(ad).strip().upper(), _temiz_metin(tanim)
        if ad and tanim and tanim.lower() not in ("nan", "none", "null", "-"):
            harita.setdefault(ad, tanim)
    return harita, ad_k, tanim_k


def _sozluk_oku(sozluk, kolonlar):
    """Sozlugu okur. Doner: (kayitli ad, {KOLON: aciklama}). Okunamazsa / kabul edilemezse AdimHatasi."""
    from fe_agent import xlsx_oku
    if not str(sozluk).startswith(DOSYA_ON_EK) and _dataset_var_mi(sozluk):
        try:
            adaylar = [("", _df_oku(sozluk))]
        except Exception as e:  # pylint: disable=broad-except
            raise AdimHatasi("«%s» sözlüğü okunamadı: %s" % (sozluk, str(e)[:160]))
        kayitli, gorunen = sozluk, sozluk
    else:
        dosya = _dosya_bul(sozluk)
        if dosya is None:
            raise AdimHatasi("«%s» adında bir veri seti ya da proje klasörlerinde bir sözlük dosyası (.xlsx, .csv) bulamadım; "
                             "adını kontrol edin." % sozluk_gorunen(sozluk))
        try:
            adaylar = xlsx_oku.tablolar(dosya["yol"], _klasor_dosyasi(dosya["kimlik"], dosya["yol"]))
        except xlsx_oku.DosyaHatasi as e:
            raise AdimHatasi("«%s» dosyası okunamadı: %s." % (dosya["gorunen"], e))
        except Exception as e:  # pylint: disable=broad-except
            raise AdimHatasi("«%s» dosyası okunamadı: %s" % (dosya["gorunen"], str(e)[:160]))
        kayitli, gorunen = dosya["ad"], dosya["gorunen"]
    # birden cok sayfa varsa tablonun kolonlariyla EN COK eslesen sayfa kullanilir
    secilen = None
    for _sayfa, df in adaylar:
        harita, ad_k, _tanim_k = _sozluk_haritasi(df, kolonlar)
        puan = (len([k for k in kolonlar if str(k).upper() in harita]), 1 if ad_k is not None else 0)
        if secilen is None or puan > secilen[0]:
            secilen = (puan, harita, ad_k, df)
    (eslesen, _ad_var), harita, ad_k, df = secilen or ((0, 0), {}, None, None)
    if not eslesen:
        basliklar = ", ".join(str(c) for c in (df.columns if df is not None else [])[:12]) or "yok"
        if ad_k is None:
            raise AdimHatasi("Sözlük kabul edilmedi: «%s» içinde bu tablonun kolon adlarını taşıyan bir kolon bulunamadı. "
                             "Kolon adları tablodakilerle aynı yazılmalı. Sözlüğün kolonları: %s." % (gorunen, basliklar))
        raise AdimHatasi("Sözlük kabul edilmedi: «%s» içinde açıklama kolonu bulunamadı ya da eşleşen kolonların açıklaması boş. "
                         "Açıklamayı taşıyan kolonun adı ACIKLAMA, TANIM ya da DESCRIPTION olmalı. Sözlüğün kolonları: %s."
                         % (gorunen, basliklar))
    return kayitli, harita


def sozluk_sec(durum, tablo, sozluk):
    """Tablonun sozlugu (Dataiku veri seti ya da klasordeki .xlsx / .csv): aciklamalar oradan dolar (elle yazilanlar
    ve kabul edilmis oneriler kalir). sozluk bos: secim kalkar, sozlukten gelen aciklamalar silinir."""
    klasor = _klasor(durum)
    sozluk = str(sozluk or "").strip()
    harita = {}
    if sozluk:
        sozluk, harita = _sozluk_oku(sozluk, _tablo(_oku(klasor), tablo)["kolonlar"])

    def islev(veri):
        t = _tablo(veri, tablo)
        t["aciklama"] = {k: v for k, v in (t.get("aciklama") or {}).items() if v.get("kaynak") != "sozluk"}
        t["sozluk"] = sozluk
        dolan = 0
        for kolon in t["kolonlar"]:
            tanim = harita.get(kolon.upper())
            if tanim and _aciklama_koy(t, kolon, tanim, "sozluk"):
                dolan += 1
        _oneri_ayikla(t)
        return dolan
    return _guncelle(klasor, islev)


def aciklama_yaz(durum, tablo, kolon, metin):
    """Elle yazilan aciklama. Bos metin: aciklama silinir (sozluk seciliyse oradaki tanim geri gelir)."""
    klasor = _klasor(durum)
    metin = _temiz_metin(metin)
    t0 = (_oku(klasor).get("tablo") or {}).get(tablo, {})
    sozluk = t0.get("sozluk") or ""
    geri = None
    if not metin and sozluk:
        try:
            geri = _sozluk_oku(sozluk, t0.get("kolonlar") or [])[1].get(str(kolon).upper())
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
        (t.get("oneri") or {}).pop(kolon, None)             # kullanici kendi karar verdi: o kolonun onerisi dusur
        _oneri_ayikla(t)
    _guncelle(klasor, islev)


# ---- DIL MODELININ SOZLUK ONERILERI ----
def _oneri_ayikla(t):
    """Temeli degismis onerileri atar: oneri, yazildigi andaki sozluk tanimi hala duruyorsa gecerlidir."""
    acik = t.get("aciklama") or {}
    t["oneri"] = {k: v for k, v in (t.get("oneri") or {}).items()
                  if (acik.get(k) or {}).get("kaynak") == "sozluk" and (acik.get(k) or {}).get("metin") == v.get("temel")
                  and v.get("metin") and v.get("metin") != v.get("temel")}
    return t["oneri"]


def oneri_kullan(durum, tablo, kolon=None):
    """Dil modelinin onerisini aciklama yapar (kaynak: «Sözlük + dil modeli»). kolon None: gecerli onerilerin hepsi.
    Doner: kullanilan oneri sayisi."""
    def islev(veri):
        t = _tablo(veri, tablo)
        oneriler = _oneri_ayikla(t)
        n = 0
        for k in ([kolon] if kolon else list(oneriler)):
            o = oneriler.pop(k, None)
            if o:
                t.setdefault("aciklama", {})[k] = {"metin": o["metin"], "kaynak": "iyilestirme"}
                n += 1
        return n
    return _guncelle(_klasor(durum), islev)


def oneri_kaldir(durum, tablo, kolon=None):
    """Oneriyi (kolon None: hepsini) atar; sozlukteki aciklama oldugu gibi kalir."""
    def islev(veri):
        t = _tablo(veri, tablo)
        if kolon:
            (t.get("oneri") or {}).pop(kolon, None)
        else:
            t["oneri"] = {}
    _guncelle(_klasor(durum), islev)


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
        on = (t.get("oneri") or {}).get(k) or {}
        gecerli = bool(on.get("metin")) and a.get("kaynak") == "sozluk" and a.get("metin") == on.get("temel")
        cikti.append({"ad": k, "tur": tur, "metin": a.get("metin") or "", "kaynak": a.get("kaynak") or "",
                      "ozet": o, "oneri": on.get("metin") if gecerli else ""})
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
def _profiller(t, tablo, kolonlar):
    """Dil modeline giden kolon profilleri (yalniz istenen kolonlar). TURETILMIS OZET tablonun ILK SATIRLARINDAN
    (tablo bastan sona okunmaz). Kimlik benzeri ve kisisel veri kolonlarinin ornek degerleri gitmez
    (sozluk.profil_cikar). Sayisal kolonun dagilimi KOLON OZETINDEN (min, %1, %5, medyan, ortalama, %95, %99, maks):
    sayilari kod hesaplar, dil modeli yalniz okur. Satirlar okunamazsa yalniz kolon adi."""
    from fe_agent import sozluk as sozluk_mod
    istenen = set(kolonlar)
    try:
        bas = _satir_oku(tablo, ONERI_SATIR)
        profiller = [p for p in sozluk_mod.profil_cikar(bas) if p["ad"] in istenen]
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
                      "not": "ilk satırlar okunamadı; yalnız kolon adı"} for k in kolonlar]
    return profiller


def _baglam(klasor, tablo, tanimlar):
    from fe_agent import llm as llm_mod
    baglam = {"veri_seti": gorunen_ad(tablo), "tanimlar": dict(tanimlar),
              "tablo_aciklama": ((_oku(klasor).get("tablo") or {}).get(tablo) or {}).get("tablo_aciklama") or ""}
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
    return baglam


def _oneri_calistir(klasor, tablo):
    _is_yaz(klasor, tablo, "oneri", durum="calisiyor", bas=time.time(), bit=None, hata="", yazilan=0)
    try:
        from fe_agent import llm as llm_mod
        veri = _oku(klasor)
        t = _tablo(veri, tablo)
        var = t.get("aciklama") or {}
        eksik = [k for k in t["kolonlar"] if k not in var]
        if not eksik:
            _is_yaz(klasor, tablo, "oneri", durum="bitti", bit=time.time())
            return
        # mevcut aciklamalar (sozlukten gelenler dahil) ORNEK olarak gider: dil modeli onlara bakarak yazar
        aciklamalar, hata = llm_mod.sozluk_aciklama_uret(
            _profiller(t, tablo, eksik), baglam=_baglam(klasor, tablo, {k: v["metin"] for k, v in var.items()}))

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


def _iyilestir_calistir(klasor, tablo):
    """SOZLUKTEN GELEN her aciklama icin dil modelinin KENDI ONERISI. Dil modeli sozlukteki tanimi (MEVCUT TANIM), kolon
    adini ve kolon ozetini gorur; tanimin anlamini koruyup daha iyi yazar. Oneri aciklamanin yerine GECMEZ: ayri
    tutulur ("oneri"), kullanici kabul ederse gecer. Sozlukle ayni cikan oneri tutulmaz."""
    _is_yaz(klasor, tablo, "iyilestir", durum="calisiyor", bas=time.time(), bit=None, hata="")
    try:
        from fe_agent import llm as llm_mod
        t = _tablo(_oku(klasor), tablo)
        var = t.get("aciklama") or {}
        hedef = [k for k in t["kolonlar"] if (var.get(k) or {}).get("kaynak") == "sozluk"]
        if not hedef:
            _is_yaz(klasor, tablo, "iyilestir", durum="bitti", bit=time.time())
            return
        profiller = _profiller(t, tablo, hedef)
        for p in profiller:
            p["mevcut"] = var[p["ad"]]["metin"]
        # ornek tanimlar: bu kolonlarin DISINDAKI aciklamalar (kolonun kendi tanimi MEVCUT TANIM olarak gidiyor)
        aciklamalar, hata = llm_mod.sozluk_aciklama_uret(
            profiller, baglam=_baglam(klasor, tablo, {k: v["metin"] for k, v in var.items() if k not in set(hedef)}))

        def islev(v2):
            t2 = (v2.get("tablo") or {}).get(tablo)
            if t2 is None:
                return 0
            oneriler = t2.setdefault("oneri", {})
            for kolon, kayit in (aciklamalar or {}).items():
                yeni = _temiz_metin((kayit or {}).get("aciklama") if isinstance(kayit, dict) else kayit)
                simdi = (t2.get("aciklama") or {}).get(kolon) or {}
                if yeni and simdi.get("kaynak") == "sozluk" and simdi.get("metin") == var[kolon]["metin"]:
                    oneriler[kolon] = {"metin": yeni, "temel": simdi["metin"]}
            return len(_oneri_ayikla(t2))
        _guncelle(klasor, islev)
        if hata and not aciklamalar:
            _is_yaz(klasor, tablo, "iyilestir", durum="hata", bit=time.time(), hata=str(hata)[:400])
        else:
            _is_yaz(klasor, tablo, "iyilestir", durum="bitti", bit=time.time(),
                    hata=("Bazı kolonlar için öneri alınamadı: %s" % str(hata)[:300]) if hata else "")
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("01.1 sözlük önerileri yazılamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        _is_yaz(klasor, tablo, "iyilestir", durum="hata", bit=time.time(), hata=str(e)[:400] or e.__class__.__name__)


def iyilestir_baslat(durum, tablo, esli=False):
    """Sozlukten gelen aciklamalar icin dil modelinin onerilerini arka planda yazdirir."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    if not any(v.get("kaynak") == "sozluk" for v in (t.get("aciklama") or {}).values()):
        raise AdimHatasi("Bu tabloda sözlükten gelen açıklama yok.")
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "iyilestir")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "iyilestir")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    if esli:
        _iyilestir_calistir(klasor, tablo)
    else:
        threading.Thread(target=_iyilestir_calistir, args=(klasor, tablo), daemon=True).start()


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
        gecerli_oneri = [k for k, v in (t.get("oneri") or {}).items()
                         if (acik.get(k) or {}).get("kaynak") == "sozluk" and (acik.get(k) or {}).get("metin") == v.get("temel")]
        tablolar_.append({"ad": ad, "gorunen": gorunen_ad(ad), "yer": yer,
                          "kolon": len(t.get("kolonlar") or []), "sozluk": t.get("sozluk") or "",
                          "sozluk_gorunen": sozluk_gorunen(t.get("sozluk")), "oneri_sayisi": len(gecerli_oneri),
                          "tablo_aciklama": t.get("tablo_aciklama") or "", "hafizadan": t.get("hafizadan"),
                          "iyilestir_is": _is_durumu(klasor, ad, "iyilestir"),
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
                        or any((t[i] or {}).get("durum") == "calisiyor" for t in tablolar_ for i in ("oneri_is", "ozet_is", "iyilestir_is")))}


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
        if cikti["dolan"]:
            # sozluk uygulandi: dil modeli sozlukteki her aciklama icin KENDI onerisini arka planda yazar
            try:
                iyilestir_baslat(durum, tablo)
            except AdimHatasi:
                pass
    elif ad == "tablo_aciklama_yaz":
        tablo_aciklama_yaz(durum, tablo, govde.get("metin"))
    elif ad == "iyilestir":
        iyilestir_baslat(durum, tablo)
    elif ad == "oneri_kullan":
        cikti["kullanilan"] = oneri_kullan(durum, tablo, str(govde.get("kolon") or "") or None)
    elif ad == "oneri_kaldir":
        oneri_kaldir(durum, tablo, str(govde.get("kolon") or "") or None)
    elif ad == "sozluk_dosyalari":
        cikti["dosyalar"] = [{"ad": d["ad"], "gorunen": d["gorunen"]} for d in sozluk_dosyalari(tazele=bool(govde.get("tazele")))]
    elif ad == "aciklama_yaz":
        aciklama_yaz(durum, tablo, str(govde.get("kolon") or ""), govde.get("metin"))
    elif ad == "oneri":
        oneri_baslat(durum, tablo, yeniden=bool(govde.get("yeniden")))
    elif ad not in ("durum", "kolonlar"):
        raise AdimHatasi("Bilinmeyen işlem.")
    if ad == "durum" and not govde.get("yoklama"):
        try:
            hafiza_esle(_oku(_klasor(durum)))                 # onceki surumde yazilmis aciklamalar da hafizaya alinir
        except Exception:       # pylint: disable=broad-except
            pass
        try:
            sunucu_tablo.katalog_hazirla()                    # sayfa acilinca sunucudaki tablo listesi arka planda okunur
        except Exception:       # pylint: disable=broad-except
            pass
    cikti["alan"] = alan(durum)
    if govde.get("kolonlar_tablo"):
        cikti["kolonlar"] = kolonlar(durum, str(govde["kolonlar_tablo"]))
    return cikti
