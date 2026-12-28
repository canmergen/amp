# -*- coding: utf-8 -*-
"""fe_agent/iliski_tam.py - KOLONLAR ARASI BULGULARIN TABLONUN TAMAMINDA SAYILMASI (Spark; dil modeli YOK).

NEDEN
  Kolonlar arasi bulgular (fe_agent/kolon_iliski.py) surucuye alinan SECILMIS satirlarda olculur (en cok 200.000 satir; cok
  buyuk tabloda yalniz hizli taramanin okudugu dosyalardan). «142.799 satirin 142.799'u uyuyor» tablonun tamami icin bir
  sey KANITLAMAZ: uymayan satirlar seyrekse ya da okunmayan dosyalarda toplanmissa secilen satirlarda hic gorunmez. Bu modul
  o bulgulari ADAY sayar ve her birini tablonun BUTUN satirlarinda yeniden SAYAR.

NASIL
  Her bulgu icin iki Spark ifadesi kurulur: «bakilan» (iliskinin sorulabildigi satir) ve «uyan» (iliskiye uyan satir).
  - Basit bulgular (ayni deger, ikisinden biri, tarihten turemis, tarihle basliyor, tarih sirasi, iceriyor, toplam / fark)
    TEK toplama sorgusunda birlikte sayilir (tablo bir kez okunur; yalniz ilgili kolonlar).
  - Birebir / belirliyor bulgulari ikinci bir sorguda birlikte sayilir (deger ciftleri gruplanir).
  Sonuc bulguya yazilir: b["tam"] = {"durum": "sayildi", "bakilan", "uyan"} ya da {"durum": "sayilamadi", "neden"}.
  Bir bulgu, kurali Spark'ta AYNI anlamla yazilamiyorsa (or. ondalikli sayinin metin yazimi) SAYILMAZ ve nedeni yazilir:
  yanlis sayi vermektense «sayilamadi» demek yeglenir.

KURALLAR (kolon_iliski.bul ile ayni anlam)
  bos hucre: null, bos metin, NaN. Metin karsilastirmasinda tam sayi «5», tarih «YYYY-AA-GG» yazilir.
  tarih: tarih / zaman damgasi tipi; «YYYY-AA-GG...» ile baslayan metin; YYYYAAGG tam sayisi. Tarih, YYYYAAGG tam sayisina
  cevrilerek karsilastirilir (tarih ayristirma hatasi isi durduramaz).
"""
from __future__ import annotations

import re

BASIT_EN_COK = 70           # tek sorguda sayilan bulgu
ESLEME_EN_COK = 16          # birebir / belirliyor bulgusu (deger ciftleri gruplanir: pahali)
TAM_SAYI = ("tinyint", "smallint", "int", "bigint")
ONDALIK = ("float", "double")
_TARIH_METNI = r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])"
_TARIH_SAYISI = r"^(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])$"
BICIMLER = {"yıl-ay": "yil_ay", "yıl-ay-gün": "yil_ay_gun", "yıl": "yil"}


class Sayilamaz(Exception):
    """Bulgu Spark'ta ayni anlamla sayilamiyor (nedeni mesajdadir)."""


def _q(ad):
    from pyspark.sql import functions as F
    return F.col("`%s`" % str(ad).replace("`", "``"))


def _sayi_mi(tip):
    return tip in TAM_SAYI or tip in ONDALIK or tip.startswith("decimal")


def _dolu(ad, tip):
    from pyspark.sql import functions as F
    c = _q(ad)
    if tip == "string":
        return c.isNotNull() & (c != "")
    if tip in ONDALIK:
        return c.isNotNull() & ~F.isnan(c)
    return c.isNotNull()


def _metin(ad, tip, tam_sayi_yeter=False):
    """Kolonun karsilastirma metni (kolon_iliski.hucre_metni ile ayni yazim). tam_sayi_yeter: karsi taraf hep TAM SAYI
    yazimiysa ondalikli kolon da kullanilabilir (tam sayi degerli hucre «5» yazilir; ondalikli hucre zaten eslesmez)."""
    from pyspark.sql import functions as F
    c = _q(ad)
    if tip == "string":
        return c
    if tip in TAM_SAYI or re.match(r"^decimal\(\d+,\s*0\)$", tip):
        return c.cast("string")
    if tip == "date":
        return F.date_format(c, "yyyy-MM-dd")
    if tip in ("timestamp", "timestamp_ntz"):
        # (pandas yazimi: gece yarisi «YYYY-AA-GG»; saatliyse «YYYY-AA-GG SS:DD:SS», saniyenin kesri varsa alti basamakla)
        kesir = F.date_format(c, "SSSSSS")
        return (F.when(F.date_format(c, "HH:mm:ss.SSSSSS") == "00:00:00.000000", F.date_format(c, "yyyy-MM-dd"))
                .when(kesir == "000000", F.date_format(c, "yyyy-MM-dd HH:mm:ss")).otherwise(F.date_format(c, "yyyy-MM-dd HH:mm:ss.SSSSSS")))
    if tip in ONDALIK and tam_sayi_yeter:
        return F.when((c == F.floor(c)) & (F.abs(c) < 1e15), c.cast("bigint").cast("string"))
    raise Sayilamaz("%s kolonunun tipi (%s) metin olarak karşılaştırılamıyor" % (ad, tip))


def _esit(a, ta, b, tb):
    """Iki kolonun AYNI deger tasidigi satir (ikisi de dolu oldugu ayrica sorulur)."""
    ca, cb = _q(a), _q(b)
    if ta == tb and ta not in ONDALIK:
        return ca == cb
    if _sayi_mi(ta) and _sayi_mi(tb):
        if ta in ONDALIK or tb in ONDALIK:
            return ca.cast("double") == cb.cast("double")
        return ca == cb                     # (tam sayi / ondalik basamakli: Spark ortak tipe genisletir)
    return _metin(a, ta) == _metin(b, tb)


def _gun(ad, tip):
    """Kolonun tarihi YYYYAAGG TAM SAYISI olarak (okunamayan hucre null); tarih gibi okunamayan tipte Sayilamaz."""
    from pyspark.sql import functions as F
    c = _q(ad)
    if tip in ("date", "timestamp", "timestamp_ntz"):
        return F.year(c) * 10000 + F.month(c) * 100 + F.dayofmonth(c)
    if tip == "string":
        return F.when(c.rlike(_TARIH_METNI), F.concat(F.substring(c, 1, 4), F.substring(c, 6, 2), F.substring(c, 9, 2)).cast("int"))
    if tip in TAM_SAYI:
        return F.when(c.cast("string").rlike(_TARIH_SAYISI), c.cast("int"))
    raise Sayilamaz("%s kolonu (%s) tarih olarak okunamıyor" % (ad, tip))


def _sade(c):
    from pyspark.sql import functions as F
    return F.lower(F.translate(c, u"İIı", "iii"))


def _bicim(b):
    kod = b.get("bicim")
    if kod in BICIMLER.values():
        return kod
    m = re.search(r"\(([^()]+)\)\s*$", str(b.get("gosterim") or ""))
    if m and m.group(1) in BICIMLER:
        return BICIMLER[m.group(1)]
    raise Sayilamaz("tarih yazımı bilinmiyor")


def _islem(b):
    """Toplam / fark bulgusunun sag tarafi: (sol kolon, isaret, sag kolon)."""
    i_ = b.get("islem")
    if isinstance(i_, (list, tuple)) and len(i_) == 3 and i_[1] in ("+", "-"):
        return str(i_[0]), i_[1], str(i_[2])
    a, x, y = b["kolonlar"]
    sag = str(b.get("gosterim") or "").split(" = ", 1)[-1]
    for sol_, isaret, sag_ in ((x, "+", y), (x, "-", y), (y, "-", x)):
        if sag == "%s %s %s" % (sol_, isaret, sag_):
            return sol_, isaret, sag_
    raise Sayilamaz("toplam / fark yazımı bilinmiyor")


def ifadeler(b, tipler):
    """Basit bulgu icin (bakilan, uyan) Spark kosullari. tipler: {kolon: Spark tipi}. Sayilamiyorsa Sayilamaz."""
    from pyspark.sql import functions as F
    k = [str(x) for x in b.get("kolonlar") or []]
    for ad in k:
        if ad not in tipler:
            raise Sayilamaz("%s kolonu tabloda yok" % ad)
    t = lambda ad: tipler[ad]       # noqa: E731
    tur = b.get("tur")
    if tur == "ayni":
        x, y = k
        return _dolu(x, t(x)) & _dolu(y, t(y)), _esit(x, t(x), y, t(y))
    if tur == "ikisinden_biri":
        x, y, z = k
        return _dolu(x, t(x)), (_dolu(y, t(y)) & _esit(x, t(x), y, t(y))) | (_dolu(z, t(z)) & _esit(x, t(x), z, t(z)))
    if tur in ("tarihten", "tarihle_basliyor"):
        x, d = k
        gun = _gun(d, t(d))
        bak = gun.isNotNull() & _dolu(x, t(x))
        if tur == "tarihle_basliyor":
            if t(x) != "string":
                raise Sayilamaz("%s kolonu metin değil" % x)
            return bak, (F.length(_q(x)) > 8) & (F.substring(_q(x), 1, 8) == gun.cast("string"))
        bicim = _bicim(b)
        yazim = gun if bicim == "yil_ay_gun" else F.floor(gun / 100) if bicim == "yil_ay" else F.floor(gun / 10000)
        return bak, _metin(x, t(x), tam_sayi_yeter=True) == yazim.cast("bigint").cast("string")
    if tur == "tarih_sirasi":
        once, sonra = k
        go, gs = _gun(once, t(once)), _gun(sonra, t(sonra))
        return go.isNotNull() & gs.isNotNull(), go <= gs
    if tur == "icerir":
        x, y = k
        sx, sy = _sade(_metin(x, t(x))), _sade(_metin(y, t(y)))
        # (Column.contains: iki taraf da kolon olabilir. F.instr'in ikinci girdisi yalniz SABIT metindir; kolon verilince
        #  «Column is not iterable» hatasi verir ve bulgu sayilamaz)
        return _dolu(x, t(x)) & _dolu(y, t(y)) & (sx != "") & (sy != ""), (sy != sx) & sx.contains(sy)
    if tur == "toplam":
        a = k[0]
        sol_, isaret, sag_ = _islem(b)
        for ad in (a, sol_, sag_):
            if ad not in tipler or not _sayi_mi(tipler[ad]):
                raise Sayilamaz("%s kolonu sayı değil" % ad)
        xa, xb, xc = (_q(ad).cast("double") for ad in (a, sol_, sag_))
        deger = xb + xc if isaret == "+" else xb - xc
        return _dolu(a, t(a)) & _dolu(sol_, t(sol_)) & _dolu(sag_, t(sag_)), F.abs(xa - deger) <= F.lit(1e-6) * (F.lit(1.0) + F.abs(xa))
    raise Sayilamaz("bu ilişki türü tablonun tamamında sayılmıyor")


def _yaz(b, bakilan, uyan):
    b["tam"] = {"durum": "sayildi", "bakilan": int(bakilan or 0), "uyan": int(uyan or 0)}


def _sayilamadi(b, neden):
    b["tam"] = {"durum": "sayilamadi", "neden": str(neden)[:200]}


def dogrula(df, bulgular, once=None):
    """`bulgular`in (kolon_iliski bulgulari; YERINDE degisir) her birini df'in BUTUN satirlarinda sayar. once: her Spark
    isinden once cagrilir (is grubu). Doner: {"sayilan", "sayilamayan", "sorgu", "satir"}. Bir sorgu hata verirse o sorgunun
    bulgulari «sayilamadi» olur; digeri etkilenmez."""
    from pyspark.sql import functions as F
    from pyspark.sql import Window
    tipler = dict((str(a), str(t)) for a, t in df.dtypes)
    basit, esleme = [], []
    for b in bulgular:
        if not isinstance(b, dict):
            continue
        b.pop("tam", None)
        try:
            if b.get("tur") in ("birebir", "belirler"):
                x, y = [str(c) for c in b.get("kolonlar") or []]
                if x not in tipler or y not in tipler:
                    raise Sayilamaz("kolon tabloda yok")
                if len(esleme) >= ESLEME_EN_COK:
                    raise Sayilamaz("bir özet işinde en çok %d eşleme bulgusu sayılır" % ESLEME_EN_COK)
                dolu = _dolu(x, tipler[x]) & _dolu(y, tipler[y])
                esleme.append((b, F.when(dolu, _metin(x, tipler[x])), F.when(dolu, _metin(y, tipler[y]))))
            else:
                if len(basit) >= BASIT_EN_COK:
                    raise Sayilamaz("bir özet işinde en çok %d bulgu sayılır" % BASIT_EN_COK)
                bak, uy = ifadeler(b, tipler)
                basit.append((b, bak, uy))
        except Sayilamaz as e:
            _sayilamadi(b, e)
        except Exception as e:      # pylint: disable=broad-except
            _sayilamadi(b, str(e).split("\n")[0])
    sorgu, satir = 0, None
    if basit:
        try:
            toplamlar = [F.count(F.lit(1)).alias("n")]
            for i, (_b, bak, uy) in enumerate(basit):
                toplamlar.append(F.sum(F.when(bak, 1).otherwise(0)).alias("b%d" % i))
                toplamlar.append(F.sum(F.when(bak & F.coalesce(uy, F.lit(False)), 1).otherwise(0)).alias("u%d" % i))
            if once:
                once()
            r = df.agg(*toplamlar).collect()[0]
            sorgu += 1
            satir = int(r["n"] or 0)
            for i, (b, _bak, _uy) in enumerate(basit):
                _yaz(b, r["b%d" % i], r["u%d" % i])
        except Exception as e:      # pylint: disable=broad-except
            for b, _bak, _uy in basit:
                _sayilamadi(b, "sayım sorgusu çalışmadı: " + str(e).split("\n")[0])
    if esleme:
        try:
            ogeler = [F.struct(F.lit(i).alias("i"), x.alias("x"), y.alias("y")) for i, (_b, x, y) in enumerate(esleme)]
            cift = (df.select(F.explode(F.array(*ogeler)).alias("s")).select("s.i", "s.x", "s.y")
                    .where(F.col("x").isNotNull() & F.col("y").isNotNull()).groupBy("i", "x", "y").count())
            # (X'e gore en sik Y'nin satirlari ve tersi: sira numarasi 1 olan cift, o degerin EN COK satirli eslesmesidir)
            sx = F.row_number().over(Window.partitionBy("i", "x").orderBy(F.desc("count"), F.col("y")))
            sy = F.row_number().over(Window.partitionBy("i", "y").orderBy(F.desc("count"), F.col("x")))
            ozet = (cift.select("i", "count", sx.alias("sx"), sy.alias("sy")).groupBy("i")
                    .agg(F.sum("count").alias("nb"), F.sum(F.when(F.col("sx") == 1, F.col("count")).otherwise(0)).alias("ab"),
                         F.sum(F.when(F.col("sy") == 1, F.col("count")).otherwise(0)).alias("ba")))
            if once:
                once()
            sonuc = dict((int(r["i"]), r) for r in ozet.collect())
            sorgu += 1
            for i, (b, _x, _y) in enumerate(esleme):
                r = sonuc.get(i)
                if r is None:
                    _yaz(b, 0, 0)
                else:
                    _yaz(b, r["nb"], min(r["ab"], r["ba"]) if b.get("tur") == "birebir" else r["ab"])
        except Exception as e:      # pylint: disable=broad-except
            for b, _x, _y in esleme:
                _sayilamadi(b, "sayım sorgusu çalışmadı: " + str(e).split("\n")[0])
    sayilan = sum(1 for b in bulgular if isinstance(b, dict) and (b.get("tam") or {}).get("durum") == "sayildi")
    # satir: tablonun satir sayisi (basit bulgularin sorgusunda birlikte sayilir; o sorgu calismadiysa None)
    return {"sayilan": sayilan, "sayilamayan": sum(1 for b in bulgular if isinstance(b, dict)) - sayilan, "sorgu": sorgu, "satir": satir}
