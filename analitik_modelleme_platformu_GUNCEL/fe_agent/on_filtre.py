# -*- coding: utf-8 -*-
"""fe_agent/on_filtre.py - ORNEKLEM ONCESI ON FILTRE (saf kurallar + Spark ve pandas karsiliklari).

Orneklem veri seti olusturulmadan ONCE tablonun hangi satirlarinin EVREN sayilacagi secilir: «yalniz 2024 ve sonrasi»,
«yalniz su segmentler», «tutari 0'dan buyuk olanlar». Filtre KAYNAK VERIYI DEGISTIRMEZ; yalniz orneklemin secildigi
satirlari daraltir (kimlik bazli orneklemde karsi taraflarin ek satirlari da filtreye uyar).

Filtre: kosul listesi; kosullarin HEPSI saglanmalidir (VE).
  kosul = {"kolon", "islem", "aile", "deger", "deger2", "degerler"}
    aile   : kolonun turunden cikar: "sayi" | "tarih" | "metin" (dogrula yazar; karsilastirma buna gore yapilir)
    islem  : ISLEMLER'deki kodlardan biri (aileye gore: AILE_ISLEMLERI)
    deger  : tek degerli islemlerde; deger2: «arasında»nin ust ucu (iki uc DAHIL); degerler: «biri» / «hariç» listesi
  Degerler METIN olarak saklanir; sayi ailesinde sayiya, tarih ailesinde YYYY-AA-GG'ye cevrilerek dogrulanir.

BOS DEGER: karsilastirma, «biri» ve «içerir» bos satiri ALMAZ; «eşit değildir» ve «hariç» bos satiri ALIR (bos deger
haric tutulan degerlerden biri degildir). «dolu» / «boş» yalniz bosluga bakar.
TARIH: tarih / zaman damgasi kolonunda GUN duzeyinde karsilastirilir (saat atilir); tarihi metin tutan kolonda ilk 10
karakter (YYYY-AA-GG) karsilastirilir.
METIN: karsilastirmalar sozluk sirasiyladir (ör. «202401» bicimli donem icin dogru calisir); «içerir» buyuk / kucuk
harf ayirmaz.

spark_kosul ve pandas_maske AYNI kurali uygular (testte birbirine karsi denetlenir).
"""
import datetime
import hashlib
import json
import math

ISLEMLER = (("esit", "eşittir", "="), ("esit_degil", "eşit değildir", "≠"), ("buyuk", "büyüktür", ">"),
            ("buyuk_esit", "büyük ya da eşittir", "≥"), ("kucuk", "küçüktür", "<"), ("kucuk_esit", "küçük ya da eşittir", "≤"),
            ("arasi", "arasında", "arasında"), ("biri", "şunlardan biri", "şunlardan biri:"), ("haric", "şunlar hariç", "şunlar hariç:"),
            ("icerir", "içerir", "içerir"), ("dolu", "dolu", "dolu"), ("bos", "boş", "boş"))
ISLEM_ADI = dict((k, a) for k, a, _s in ISLEMLER)
ISLEM_SIMGE = dict((k, s) for k, _a, s in ISLEMLER)
_SIRALI = ("esit", "esit_degil", "buyuk", "buyuk_esit", "kucuk", "kucuk_esit", "arasi")
AILE_ISLEMLERI = {"sayi": _SIRALI + ("biri", "haric", "dolu", "bos"),
                  "tarih": _SIRALI + ("dolu", "bos"),
                  "metin": ("biri", "haric", "icerir") + _SIRALI + ("dolu", "bos")}
AILE_ADI = {"sayi": "sayı", "tarih": "tarih", "metin": "metin"}
DEGERSIZ = ("dolu", "bos")
LISTELI = ("biri", "haric")
EN_COK_KOSUL = 20
EN_COK_DEGER = 250
EN_UZUN_DEGER = 200


def aile(tur):
    """Kolonun turunden (kaynak_sayfa: «tam sayı», «ondalıklı», «tarih», «metin» ...) filtre ailesi."""
    t = str(tur or "").lower()
    if "tarih" in t or "date" in t or "time" in t or "zaman" in t:
        return "tarih"
    if any(x in t for x in ("sayı", "sayi", "ondalık", "ondalik", "int", "long", "double", "float", "decimal", "short", "byte")):
        return "sayi"
    return "metin"


def _sayi(v):
    m = str(v).strip().replace(" ", "")
    if "," in m and "." in m:               # 1.234,5 -> 1234.5
        m = m.replace(".", "").replace(",", ".")
    else:
        m = m.replace(",", ".")
    x = float(m)
    if math.isnan(x) or math.isinf(x):
        raise ValueError("sayı değil")
    return x


def _tarih(v):
    m = str(v).strip()[:10]
    for kalip in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(m, kalip).strftime("%Y-%m-%d")
        except ValueError:
            pass
    raise ValueError("tarih değil")


def _deger(a, v, kolon):
    """Degeri ailesine gore dogrular; SAKLANACAK metni doner."""
    m = "" if v is None else str(v)
    if a != "metin":
        m = m.strip()
    if m == "" or len(m) > EN_UZUN_DEGER:
        raise ValueError("«%s» koşulunda değer %s." % (kolon, "boş" if m == "" else "çok uzun"))
    try:
        if a == "sayi":
            x = _sayi(m)
            return repr(int(x)) if x == int(x) and abs(x) < 1e15 else repr(x)
        if a == "tarih":
            return _tarih(m)
    except ValueError:
        raise ValueError("«%s» koşulundaki «%s» değeri %s değil%s." % (kolon, m[:40], AILE_ADI[a], " (YYYY-AA-GG yazın)" if a == "tarih" else ""))
    return m


def dogrula(filtre, turler, kolonlar=None):
    """Filtreyi dogrular ve TEMIZ halini doner (saklanan bicim). turler: {kolon: tur}; kolonlar: tablonun kolonlari
    (verilmezse turler'in anahtarlari). Hata -> ValueError (mesaj kullaniciya gider)."""
    if filtre in (None, ""):
        return []
    if not isinstance(filtre, (list, tuple)):
        raise ValueError("Ön filtre koşul listesi olmalı.")
    if len(filtre) > EN_COK_KOSUL:
        raise ValueError("En çok %d koşul yazılabilir." % EN_COK_KOSUL)
    var = set(kolonlar if kolonlar is not None else (turler or {}).keys())
    temiz = []
    for k in filtre:
        if not isinstance(k, dict):
            raise ValueError("Ön filtre koşulu geçersiz.")
        kolon, islem = str(k.get("kolon") or ""), str(k.get("islem") or "")
        if kolon not in var:
            raise ValueError("«%s» kolonu tabloda yok." % kolon[:60])
        a = aile((turler or {}).get(kolon))
        if islem not in AILE_ISLEMLERI[a]:
            raise ValueError("«%s» %s kolonu; «%s» koşulu bu kolonda kullanılamaz." % (kolon, AILE_ADI[a], ISLEM_ADI.get(islem, islem)[:30]))
        yeni = {"kolon": kolon, "islem": islem, "aile": a}
        if islem in LISTELI:
            ham = k.get("degerler")
            if not isinstance(ham, (list, tuple)) or not ham:
                raise ValueError("«%s» koşulunda en az bir değer seçin." % kolon)
            if len(ham) > EN_COK_DEGER:
                raise ValueError("«%s» koşulunda en çok %d değer seçilebilir." % (kolon, EN_COK_DEGER))
            degerler = []
            for v in ham:
                d = _deger(a, v, kolon)
                if d not in degerler:
                    degerler.append(d)
            yeni["degerler"] = degerler
        elif islem == "arasi":
            yeni["deger"], yeni["deger2"] = _deger(a, k.get("deger"), kolon), _deger(a, k.get("deger2"), kolon)
            alt, ust = (_sayi(yeni["deger"]), _sayi(yeni["deger2"])) if a == "sayi" else (yeni["deger"], yeni["deger2"])
            if alt > ust:
                raise ValueError("«%s» koşulunda alt uç üst uçtan büyük." % kolon)
        elif islem not in DEGERSIZ:
            yeni["deger"] = _deger(a, k.get("deger"), kolon)
        temiz.append(yeni)
    return temiz


def metin(filtre):
    """Filtrenin okunur hali: «DONEM ≥ 202401 · SEGMENT şunlardan biri: A, B» (bos filtrede bos metin)."""
    parcalar = []
    for k in filtre or []:
        islem = k.get("islem")
        if islem in DEGERSIZ:
            parcalar.append("%s %s" % (k["kolon"], ISLEM_SIMGE[islem]))
        elif islem in LISTELI:
            d = list(k.get("degerler") or [])
            parcalar.append("%s %s %s%s" % (k["kolon"], ISLEM_SIMGE[islem], ", ".join(d[:6]), " (+%d)" % (len(d) - 6) if len(d) > 6 else ""))
        elif islem == "arasi":
            parcalar.append("%s %s – %s arasında" % (k["kolon"], k.get("deger"), k.get("deger2")))
        else:
            parcalar.append("%s %s %s" % (k["kolon"], ISLEM_SIMGE.get(islem, islem), k.get("deger")))
    return " · ".join(parcalar)


def imza(filtre):
    """Filtrenin kisa ozeti (orneklemin HANGI filtreyle kuruldugunu karsilastirmak icin)."""
    return hashlib.sha1(json.dumps(filtre or [], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def sql(filtre):
    """Filtrenin SQL kosulu (Spark SQL yazimi; belge ve aciklama icin: hesabi spark_kosul yapar). Bos filtrede "1 = 1"."""
    def ad(k):
        return "`%s`" % str(k).replace("`", "``")

    def metin_(v):
        return "'%s'" % str(v).replace("'", "''")
    parcalar = []
    for k in filtre or []:
        a, islem, kolon = k.get("aile") or "metin", k["islem"], ad(k["kolon"])
        ifade = "CAST(%s AS DOUBLE)" % kolon if a == "sayi" else "CAST(%s AS DATE)" % kolon if a == "tarih" else "CAST(%s AS STRING)" % kolon
        deger = (lambda v: repr(_sayi(v))) if a == "sayi" else (lambda v: "DATE " + metin_(v)) if a == "tarih" else metin_
        if islem == "dolu":
            parcalar.append("%s IS NOT NULL" % kolon)
        elif islem == "bos":
            parcalar.append("%s IS NULL" % kolon)
        elif islem == "biri":
            parcalar.append("%s IN (%s)" % (ifade, ", ".join(deger(v) for v in k["degerler"])))
        elif islem == "haric":
            parcalar.append("(%s IS NULL OR %s NOT IN (%s))" % (kolon, ifade, ", ".join(deger(v) for v in k["degerler"])))
        elif islem == "icerir":
            parcalar.append("LOWER(%s) LIKE %s" % (ifade, metin_("%" + str(k["deger"]).lower() + "%")))
        elif islem == "arasi":
            parcalar.append("%s BETWEEN %s AND %s" % (ifade, deger(k["deger"]), deger(k["deger2"])))
        elif islem == "esit_degil":
            parcalar.append("(%s IS NULL OR %s <> %s)" % (kolon, ifade, deger(k["deger"])))
        else:
            parcalar.append("%s %s %s" % (ifade, {"esit": "=", "buyuk": ">", "buyuk_esit": ">=", "kucuk": "<", "kucuk_esit": "<="}[islem], deger(k["deger"])))
    return " AND ".join(parcalar) or "1 = 1"


# ----------------------------------------------------------------------------------------------------------------
# SPARK
# ----------------------------------------------------------------------------------------------------------------
def spark_kosul(df, filtre):
    """Filtrenin Spark kosulu (Column); filtre bossa None. Kolon adlari buyuk / kucuk harfe bakmadan eslesir."""
    if not filtre:
        return None
    from pyspark.sql import functions as F
    ad = dict((c.lower(), c) for c in df.columns)
    tip = dict((c.lower(), t.lower()) for c, t in df.dtypes)
    toplam = None
    for k in filtre:
        anahtar = str(k["kolon"]).lower()
        if anahtar not in ad:
            raise RuntimeError("Ön filtredeki «%s» kolonu tabloda yok." % k["kolon"])
        ham = F.col("`%s`" % ad[anahtar].replace("`", "``"))
        a, islem = k.get("aile") or "metin", k["islem"]
        if a == "sayi":
            c, cevir = ham.cast("double"), (lambda v: F.lit(_sayi(v)))
        elif a == "tarih":
            zamanli = tip[anahtar].startswith(("date", "timestamp"))
            c = F.to_date(ham) if zamanli else F.substring(ham.cast("string"), 1, 10)
            cevir = (lambda v: F.lit(v).cast("date")) if zamanli else (lambda v: F.lit(v))
        else:
            c, cevir = ham.cast("string"), (lambda v: F.lit(v))
        if islem == "dolu":
            p = ham.isNotNull()
        elif islem == "bos":
            p = ham.isNull()
        elif islem == "biri":
            p = F.coalesce(c.isin(*[_sayi(v) if a == "sayi" else v for v in k["degerler"]]), F.lit(False))
        elif islem == "haric":
            p = c.isNull() | ~c.isin(*[_sayi(v) if a == "sayi" else v for v in k["degerler"]])
        elif islem == "icerir":
            p = F.coalesce(F.lower(c).contains(str(k["deger"]).lower()), F.lit(False))
        elif islem == "arasi":
            p = F.coalesce((c >= cevir(k["deger"])) & (c <= cevir(k["deger2"])), F.lit(False))
        elif islem == "esit_degil":
            p = c.isNull() | (c != cevir(k["deger"]))
        else:
            v = cevir(k["deger"])
            p = F.coalesce({"esit": c == v, "buyuk": c > v, "buyuk_esit": c >= v, "kucuk": c < v, "kucuk_esit": c <= v}[islem], F.lit(False))
        toplam = p if toplam is None else (toplam & p)
    return toplam


# ----------------------------------------------------------------------------------------------------------------
# PANDAS (ayni kural; testte Spark'a karsi denetlenir)
# ----------------------------------------------------------------------------------------------------------------
def pandas_maske(pdf, filtre):
    """Filtreden GECEN satirlarin mantiksal maskesi (pandas.Series)."""
    import pandas as pd
    maske = pd.Series(True, index=pdf.index)
    ad = dict((str(c).lower(), c) for c in pdf.columns)
    for k in filtre or []:
        s = pdf[ad[str(k["kolon"]).lower()]]
        a, islem = k.get("aile") or "metin", k["islem"]
        bos = s.isna()
        if a == "sayi":
            c, cevir = pd.to_numeric(s, errors="coerce").astype(float), _sayi
            bos_c = c.isna()
        elif a == "tarih":
            if str(s.dtype).startswith("datetime"):
                c = s.dt.strftime("%Y-%m-%d")
            else:
                c = s.map(lambda v: None if v is None or (isinstance(v, float) and math.isnan(v)) else (v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else str(v)[:10]))
            cevir = lambda v: v                                     # noqa: E731
            bos_c = c.isna()
        else:
            c = s.map(lambda v: None if v is None or (isinstance(v, float) and math.isnan(v)) else str(v))
            cevir = lambda v: v                                     # noqa: E731
            bos_c = c.isna()
        dolu = c[~bos_c]

        def uygula(islev):
            p = pd.Series(False, index=pdf.index)
            p[dolu.index] = dolu.map(islev).astype(bool)
            return p
        if islem == "dolu":
            p = ~bos
        elif islem == "bos":
            p = bos
        elif islem == "biri":
            kume = set(cevir(v) for v in k["degerler"])
            p = uygula(lambda v: v in kume)
        elif islem == "haric":
            kume = set(cevir(v) for v in k["degerler"])
            p = bos_c | uygula(lambda v: v not in kume)
        elif islem == "icerir":
            aranan = str(k["deger"]).lower()
            p = uygula(lambda v: aranan in str(v).lower())
        elif islem == "arasi":
            alt, ust = cevir(k["deger"]), cevir(k["deger2"])
            p = uygula(lambda v: alt <= v <= ust)
        elif islem == "esit_degil":
            d = cevir(k["deger"])
            p = bos_c | uygula(lambda v: v != d)
        else:
            d = cevir(k["deger"])
            p = uygula({"esit": lambda v: v == d, "buyuk": lambda v: v > d, "buyuk_esit": lambda v: v >= d,
                        "kucuk": lambda v: v < d, "kucuk_esit": lambda v: v <= d}[islem])
        maske = maske & p
    return maske
