# -*- coding: utf-8 -*-
"""fe_agent/tablo_izi.py - TABLONUN PARMAK IZI: tablo, bir hesap yapildiktan sonra DEGISTI MI.

NEDEN
  Kolon ozeti (ve ona dayanan yorum, aciklamalar) tabloya aittir ve pahalidir; bir kez hesaplaninca tablo hafizasinda
  durur ve yeniden hesaplanmadan kullanilir. Bunun dogru olmasi icin tablonun o gunden beri degismedigi bilinmeli.
  Tablo OKUNMADAN bilinebilen uc sey karsilastirilir:
    kolonlar : adlari ve tipleri (veri setinin semasi)
    boyut    : dosyalarin toplam boyutu (bayt)        -> Dataiku "basic:SIZE" olcusu (dosyalari listeler, okumaz)
    dosya    : dosya sayisi                            -> Dataiku "basic:COUNT_FILES" olcusu
  Dosya tabanli veri setinde (S3 / MinIO / HDFS / dosya sistemi) yeniden yazilan ya da eklenen veri bu ucunden en az
  birini degistirir. Veritabani tablosunda dosya yoktur: degisim DENETLENEMEZ; bu acikca soylenir.

SONUC (karsilastir)
  "ayni"       : kolonlar, boyut ve dosya sayisi ayni   -> hafizadaki hesap gecerli
  "degisti"    : en az biri farkli (neyin degistigi doner) -> hesap gecersiz, yeniden hesaplanmali
  "bilinmiyor" : olculemedi (veritabani tablosu ya da olcu okunamadi) -> karar kullanicida
"""
import time

OLCULER = ("basic:SIZE", "basic:COUNT_FILES")
ONBELLEK_SN = 60.0
_ONBELLEK = {}


def _dosyasiz(ad):
    """Dosyasi olmayan tablo (veritabani tablosu, yuklenen dosya): olculemez."""
    from fe_agent import sunucu_tablo
    ad = str(ad or "")
    return not ad or ad.startswith("/") or ad.startswith("dosya:") or sunucu_tablo.sunucu_mu(ad)


def _olculer(ad):
    """(toplam boyut, dosya sayisi); okunamayan None. Tablo OKUNMAZ (Dataiku dosyalari listeler)."""
    import dataiku
    from fe_agent import spark_is
    proje = dataiku.api_client().get_default_project()
    p, kisa = spark_is._proje_ve_ad(proje, str(ad))
    ds = p.get_dataset(kisa)
    ds.compute_metrics(metric_ids=list(OLCULER))
    son = ds.get_last_metric_values()
    cikti = []
    for m in OLCULER:
        try:
            ham = son.get_global_value(m)
            cikti.append(int(float(ham)) if ham not in (None, "") else None)
        except Exception:       # pylint: disable=broad-except
            cikti.append(None)
    return cikti[0], cikti[1]


def _sema(ad):
    """["KOLON:tip", ...] (semadaki sirayla); okunamazsa None."""
    import dataiku
    return ["%s:%s" % (k.get("name"), k.get("type") or "") for k in (dataiku.Dataset(str(ad)).read_schema() or [])
            if isinstance(k, dict) and k.get("name")]


def olc(ad, taze=False):
    """Tablonun SIMDIKI parmak izi: {"olculdu", "boyut", "dosya", "kolonlar", "zaman", "neden"}.
    olculdu: boyut okunabildi (degisim denetlenebilir). taze: onbellek kullanilmaz."""
    kayit = _ONBELLEK.get(ad)
    if kayit and not taze and time.time() - kayit[0] < ONBELLEK_SN:
        return dict(kayit[1])
    iz = {"olculdu": False, "boyut": None, "dosya": None, "kolonlar": None, "zaman": time.time(), "neden": ""}
    if _dosyasiz(ad):
        iz["neden"] = "veritabanı tablosunda dosya bilgisi yok"
    else:
        try:
            iz["kolonlar"] = _sema(ad)
        except Exception:       # pylint: disable=broad-except
            iz["kolonlar"] = None
        try:
            iz["boyut"], iz["dosya"] = _olculer(ad)
        except Exception as e:      # pylint: disable=broad-except
            iz["neden"] = "dosya boyutu okunamadı (%s)" % (str(e)[:120] or e.__class__.__name__)
        iz["olculdu"] = iz["boyut"] is not None
        if not iz["olculdu"] and not iz["neden"]:
            iz["neden"] = "veri setinin dosya boyutu Dataiku'da okunamıyor"
    _ONBELLEK[ad] = (time.time(), dict(iz))
    return iz


def unut(ad=None):
    if ad is None:
        _ONBELLEK.clear()
    else:
        _ONBELLEK.pop(ad, None)


def ayni(a, b):
    """Iki iz AYNI tabloyu mu gosteriyor (ikisi de olculmus ve hicbir farki yok)."""
    return karsilastir(a, b)["durum"] == "ayni"


def karsilastir(eski, yeni):
    """eski: hesap yapilirkenki iz; yeni: simdiki iz. Doner: {"durum": "ayni" | "degisti" | "bilinmiyor",
    "farklar": [{"ne": "boyut" | "dosya", "eski", "yeni"} | {"ne": "kolon", "eklenen", "cikan", "tip"}], "neden"}."""
    if not isinstance(eski, dict) or not isinstance(yeni, dict):
        return {"durum": "bilinmiyor", "farklar": [], "neden": "özet hesaplanırken tablonun parmak izi saklanmamış"}
    farklar = []
    ek, yk = eski.get("kolonlar"), yeni.get("kolonlar")
    if ek is not None and yk is not None and list(ek) != list(yk):
        ea, ya = dict(x.rsplit(":", 1) for x in ek), dict(x.rsplit(":", 1) for x in yk)
        fark = {"ne": "kolon", "eklenen": [k for k in ya if k not in ea], "cikan": [k for k in ea if k not in ya],
                "tip": [k for k in ya if k in ea and ea[k] != ya[k]]}
        if fark["eklenen"] or fark["cikan"] or fark["tip"]:
            farklar.append(fark)
    olculdu = bool(eski.get("olculdu")) and bool(yeni.get("olculdu"))
    if olculdu:
        for ne in ("boyut", "dosya"):
            if eski.get(ne) is not None and yeni.get(ne) is not None and int(eski[ne]) != int(yeni[ne]):
                farklar.append({"ne": ne, "eski": int(eski[ne]), "yeni": int(yeni[ne])})
    if farklar:
        return {"durum": "degisti", "farklar": farklar, "neden": ""}
    if olculdu:
        return {"durum": "ayni", "farklar": [], "neden": ""}
    return {"durum": "bilinmiyor", "farklar": [], "neden": yeni.get("neden") or eski.get("neden") or "tablonun dosya boyutu okunamadı"}
