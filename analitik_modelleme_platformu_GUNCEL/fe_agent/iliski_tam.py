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
  Metinle karsilastirilan sayi kolonu, tipi ne olursa olsun (float / double / decimal dahil) kendiliginden metne cevrilir.
  Bir bulgu, kurali Spark'ta AYNI anlamla yazilamiyorsa (or. liste tipli kolon) SAYILMAZ ve nedeni yazilir:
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
BICIMLER = {"yıl-ay": "yil_ay", "yıl-ay-gün": "yil_ay_gun", "yıl": "yil", "tarih kısmı": "gun", "aynı gün": "gun"}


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


def _ondalik_metni(c):
    """float / double hucrenin metni (kolon_iliski.hucre_metni ile ayni yazim): tam sayi degerli hucre «12345678901» yazilir
    («1.2345678901E10» degil), kesirli hucre ustel gosterimsiz ve sondaki sifirlar olmadan."""
    from pyspark.sql import functions as F
    d = c.cast("double")
    duz = F.regexp_replace(F.regexp_replace(d.cast("decimal(38,18)").cast("string"), "0+$", ""), r"\.$", "")
    # (sira onemli: buyuk / NaN / sonsuz deger tam sayiya ya da decimal'e CEVRILMEZ; ANSI kipinde o cevrim isi durdurur)
    return (F.when(F.isnan(d) | (F.abs(d) >= 9e18), d.cast("string"))
            .when(d == F.floor(d), d.cast("bigint").cast("string"))
            .when((F.abs(d) >= 1e-3) & (F.abs(d) < 1e7), d.cast("string"))
            .otherwise(duz))


def _metin(ad, tip):
    """Kolonun karsilastirma metni (kolon_iliski.hucre_metni ile ayni yazim). Sayi kolonu hangi tipte olursa olsun cevrilir."""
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
    if tip in ONDALIK:
        return _ondalik_metni(c)
    if tip.startswith("decimal"):
        return F.regexp_replace(F.regexp_replace(c.cast("string"), "0+$", ""), r"\.$", "")     # (kesir basamagi her zaman var)
    if tip == "boolean":
        return F.when(c, F.lit("True")).otherwise(F.lit("False"))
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
        if bicim == "gun":              # (x, d kolonunun TARIH KISMI: iki kolon da gun olarak okunur ve karsilastirilir)
            gx = _gun(x, t(x))
            return gun.isNotNull() & gx.isNotNull(), gx == gun
        yazim = gun if bicim == "yil_ay_gun" else F.floor(gun / 100) if bicim == "yil_ay" else F.floor(gun / 10000)
        return bak, _metin(x, t(x)) == yazim.cast("bigint").cast("string")
    if tur == "birlikte_bos":       # (bakilan: en az biri bos; uyan: ikisi de bos)
        x, y = k
        bx, by = ~_dolu(x, t(x)), ~_dolu(y, t(y))
        return bx | by, bx & by
    if tur == "biri_dolu":          # (bakilan: butun satirlar; uyan: yalniz biri dolu)
        x, y = k
        return F.lit(True), _dolu(x, t(x)) != _dolu(y, t(y))
    if tur == "ile_basliyor":
        x, y = k
        mx, my = _metin(x, t(x)), _metin(y, t(y))
        return _dolu(x, t(x)) & _dolu(y, t(y)), (mx != my) & mx.startswith(my)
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
    if tur == "degerde_dolu":
        # ADAY (deger basina bir tane): bakilan: Y kolonu = deger olan satirlar; uyan: bunlardan X'i dolu olanlar. Yalniz bosluktan
        # olusan metin BOS sayilir. Degerler tablo_yorum.deger_adaylarini_birlestir'de tek bulguda toplanir.
        x, y = k
        v = b.get("islem")
        if not isinstance(v, (list, tuple)) or len(v) != 1:
            raise Sayilamaz("değer bilinmiyor")
        cx = _q(x)
        dolu = (cx.isNotNull() & (F.trim(cx) != "")) if t(x) == "string" else _dolu(x, t(x))
        return _dolu(y, t(y)) & (_metin(y, t(y)) == F.lit(str(v[0]))), dolu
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


# ---------------------------------------------------------------------------
# KIRILIM: segment / hedef / donem kolonlarinin HER DEGERI icin tablonun TAMAMINDAN satir adedi, hedefin dagilimi ve sayi
# kolonlarinin dolu sayisi, toplami, en kucugu, en buyugu. Dil modeli «bu tablodan ne uretilebilir» diye karar verirken bu
# sayilara bakar (fe_agent/tablo_yorum.py: KIRILIMLAR); hicbirini kendisi hesaplamaz.
#   Tablo BIR KEZ okunur: boyut kolonlarinin deger bilesimi basina toplanir (kucuk bir ara tablo); her boyutun kendi tablosu
#   ve hedefle capraz sayimi o ara tablodan cikar (tabloya yeniden gidilmez).
#   Toplamlar KESINDIR: tam sayi kolonu decimal(38,0) ile, ondalikli (decimal) kolon kendi tipiyle toplanir; float / double
#   kolonda Spark'in double toplami kullanilir. Sonucta tam sayi sayi olarak, kesirli deger METIN olarak yazilir (JSON'da
#   yuvarlanmasin); okuyan taraf decimal.Decimal ile acar.
# ---------------------------------------------------------------------------
KIRILIM_BOYUT_EN_COK = 8        # bir iste en cok boyut kolonu
KIRILIM_OLCU_EN_COK = 24        # bir iste en cok sayi kolonu
KIRILIM_DEGER_EN_COK = 200
KIRILIM_CIFT_EN_COK = 3         # birlikte kirilimi yazilan segment kolonu cifti (ilk uc segment kolonunun ikilileri)      # bir boyutun sonuca yazilan en cok degeri (satiri en cok olanlar; kalani «kalan»da toplanir)


def _kirilim_degeri(df, ad, tip, ay):
    """Boyut kolonunun gruplanan METIN degeri (bos hucre: null). ay: donem kolonu AY duzeyine indirilir."""
    from pyspark.sql import functions as F
    if ay:
        from fe_agent import ozet_spark
        return F.when(_dolu(ad, tip), ozet_spark._donem_ifadesi(df, ad))
    c = _q(ad)
    if tip == "string":
        m = c
    elif tip == "date":
        m = F.date_format(c, "yyyy-MM-dd")
    elif tip in ("timestamp", "timestamp_ntz"):
        m = F.date_format(c, "yyyy-MM-dd HH:mm:ss")
    elif tip in ONDALIK or tip.startswith("decimal"):
        m = F.regexp_replace(c.cast("string"), r"\.0+$", "")       # (1.0 -> «1»; 1.50 oldugu gibi)
    else:
        m = c.cast("string")
    return F.when(_dolu(ad, tip), m)


def _kirilim_sayi(v):
    """Spark'tan gelen sayinin JSON'a yazilan hali: tam sayi -> int; kesirli Decimal -> metin (kesin); float -> float."""
    import decimal
    if v is None:
        return None
    if isinstance(v, decimal.Decimal):
        return int(v) if v == v.to_integral_value() else format(v, "f")
    if isinstance(v, float):
        return None if v != v or v in (float("inf"), float("-inf")) else v
    return int(v)


def kirilim(df, tarif, once=None):
    """tarif: {"boyut": [{"kolon", "rol", "ay"}], "olcu": [kolon], "hedef": kolon | None}. Tabloda olmayan kolon atlanir.
    Doner: {"satir", "olcu": [kolon], "toplam": [[dolu, toplam, min, max]] (tablonun tamami; olcu sirasiyla),
            "boyut": [{"kolon", "rol", "ay", "deger_sayisi", "degerler": [[deger | None, satir, [[dolu, toplam, min, max]]]],
                       "hedef": [[deger | None, hedef degeri | None, satir]] (boyut hedefin kendisi degilse)}],
            "cift": [{"kolonlar": [a, b], "bilesim", "a_cok", "b_cok", "degerler": [[a degeri, b degeri, satir, olculer]],
                      "hedef": [[a degeri, b degeri, hedef degeri, satir]]}] (iki segment kolonu BIRLIKTE),
            "hedef": kolon | None}."""
    from pyspark.sql import functions as F
    tipler = dict((str(a), str(t)) for a, t in df.dtypes)
    boyut = [dict(b) for b in (tarif.get("boyut") or []) if isinstance(b, dict) and str(b.get("kolon")) in tipler][:KIRILIM_BOYUT_EN_COK]
    if not boyut:
        raise Sayilamaz("kırılım için seçilen hedef, dönem ya da segment kolonu tabloda yok")
    olcu = [str(k) for k in (tarif.get("olcu") or []) if str(k) in tipler and _sayi_mi(tipler[str(k)])][:KIRILIM_OLCU_EN_COK]
    sec = [_kirilim_degeri(df, b["kolon"], tipler[b["kolon"]], bool(b.get("ay"))).alias("d%d" % i) for i, b in enumerate(boyut)]
    deger = []
    for j, k in enumerate(olcu):
        tip = tipler[k]
        v = F.when(_dolu(k, tip), _q(k))
        deger.append((v.cast("decimal(38,0)") if tip in TAM_SAYI else v).alias("v%d" % j))
    ara = df.select(*(sec + deger))
    toplamlar = [F.count(F.lit(1)).alias("n")]
    for j in range(len(olcu)):
        toplamlar += [F.count(F.col("v%d" % j)).alias("c%d" % j), F.sum(F.col("v%d" % j)).alias("t%d" % j),
                      F.min(F.col("v%d" % j)).alias("a%d" % j), F.max(F.col("v%d" % j)).alias("b%d" % j)]
    kup = ara.groupBy(*["d%d" % i for i in range(len(boyut))]).agg(*toplamlar).persist()
    yeniden = [F.sum("n").alias("n")]
    for j in range(len(olcu)):
        yeniden += [F.sum("c%d" % j).alias("c%d" % j), F.sum("t%d" % j).alias("t%d" % j), F.min("a%d" % j).alias("a%d" % j), F.max("b%d" % j).alias("b%d" % j)]

    def olculer(r):
        return [[int(r["c%d" % j] or 0), _kirilim_sayi(r["t%d" % j]), _kirilim_sayi(r["a%d" % j]), _kirilim_sayi(r["b%d" % j])] for j in range(len(olcu))]
    try:
        if once:
            once()
        genel = kup.agg(*yeniden).collect()[0]
        cikti = {"satir": int(genel["n"] or 0), "olcu": olcu, "toplam": olculer(genel), "boyut": [], "hedef": None}
        hedef_no = next((i for i, b in enumerate(boyut) if tarif.get("hedef") and b["kolon"] == tarif["hedef"]), None)
        if hedef_no is not None:
            cikti["hedef"] = boyut[hedef_no]["kolon"]
        for i, b in enumerate(boyut):
            d = "d%d" % i
            grup = kup.groupBy(d).agg(*yeniden)
            sayi = grup.count()
            satirlar = grup.orderBy(F.desc("n"), F.col(d)).limit(KIRILIM_DEGER_EN_COK).collect()
            kayit = {"kolon": b["kolon"], "rol": b.get("rol") or "", "ay": bool(b.get("ay")), "deger_sayisi": int(sayi),
                     "degerler": [[r[d], int(r["n"] or 0), olculer(r)] for r in satirlar]}
            if hedef_no is not None and i != hedef_no:
                gorulen = set(r[d] for r in satirlar)
                h = "d%d" % hedef_no
                capraz = kup.groupBy(d, h).agg(F.sum("n").alias("n")).collect()
                kayit["hedef"] = [[r[d], r[h], int(r["n"] or 0)] for r in capraz if r[d] in gorulen]
            cikti["boyut"].append(kayit)
        # IKI SEGMENT KOLONU BIRLIKTE (en cok KIRILIM_CIFT_EN_COK cift; kup zaten ikisini birlikte grupluyor: tablo YENIDEN
        # taranmaz). Her (a, b) bilesimi icin ayni sayilar + IC ICE MI: a_cok = birden cok b degeriyle gorulen a degeri sayisi
        # (0 ise her a tek bir b'nin altinda: b ust grup), b_cok tersi. Ikisi de 0: birebir.
        seg = [i for i, b in enumerate(boyut) if b.get("rol") == "segment"]
        cikti["cift"] = []
        for x, y in [(x, y) for n_, x in enumerate(seg) for y in seg[n_ + 1:]][:KIRILIM_CIFT_EN_COK]:
            dx, dy = "d%d" % x, "d%d" % y
            grup = kup.groupBy(dx, dy).agg(*yeniden).persist()
            try:
                sayi = grup.count()
                a_cok = grup.groupBy(dx).count().where(F.col("count") > 1).count()
                b_cok = grup.groupBy(dy).count().where(F.col("count") > 1).count()
                satirlar = grup.orderBy(F.desc("n"), F.col(dx), F.col(dy)).limit(KIRILIM_DEGER_EN_COK).collect()
                kayit = {"kolonlar": [boyut[x]["kolon"], boyut[y]["kolon"]], "bilesim": int(sayi), "a_cok": int(a_cok), "b_cok": int(b_cok),
                         "degerler": [[r[dx], r[dy], int(r["n"] or 0), olculer(r)] for r in satirlar]}
                if hedef_no is not None:
                    gorulen = set((r[dx], r[dy]) for r in satirlar)
                    h = "d%d" % hedef_no
                    capraz = kup.groupBy(dx, dy, h).agg(F.sum("n").alias("n")).collect()
                    kayit["hedef"] = [[r[dx], r[dy], r[h], int(r["n"] or 0)] for r in capraz if (r[dx], r[dy]) in gorulen]
                cikti["cift"].append(kayit)
            finally:
                grup.unpersist()
        return cikti
    finally:
        kup.unpersist()
