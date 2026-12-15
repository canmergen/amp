# -*- coding: utf-8 -*-
"""fe_agent/duzenleme.py - KAYNAK TABLONUN DUZENLENMESI: kuralla TURETILEN KOLONLAR (saf kurallar + Spark / pandas).

Buyuk kaynak tablo once DUZENLENIR, sonraki her sey duzenlenmis tabloyla (<TABLO>_SADE) yurur:
  ham tablo -> on filtre (fe_agent/on_filtre.py) -> turetilen kolonlar (bu modul) -> kolon secimi -> <TABLO>_SADE
Kaynak veri degismez; SADE tablo ayri bir veri setidir (butun kimlikler; ornekleme YOK).

TURETILEN KOLON: baska kolonlarin degerlerine bakan kurallarla yazilan yeni bir ETIKET kolonu. Ör. islemin turu bir
kolonda, yonu baska bir kolonda kodluysa ikisinden «GIDEN_HAVALE / GELEN_HAVALE / GIDEN_EFT ...» diye tek kolon; sonraki
adimlarda havale ve EFT icin AYRI degiskenler bu kolona gore uretilir.
  turet = {"ad": "ISLEM_TURU", "kurallar": [{"etiket": "GIDEN_HAVALE", "kosullar": [on_filtre kosullari]}], "diger": "DIGER"}
    kurallar SIRAYLA denenir; ILK saglanan kuralin etiketi yazilir (bir kuralin kosullari VE ile baglidir);
    hicbiri saglanmazsa «diger» yazilir. Kosullar on filtreyle AYNI kurallarla calisir (bos deger davranisi dahil).
Ad Oracle'da olusturulabilir olmalidir (harfle baslar; harf, rakam, alt cizgi; en cok 30 karakter) ve tabloda olmamalidir.

spark_uygula ve pandas_uygula AYNI kurali uygular (testte birbirine karsi denetlenir). sql: kolonun CASE WHEN ifadesi.
"""
import re

from fe_agent import on_filtre

EN_COK_TURET = 10
EN_COK_KURAL = 30
EN_UZUN_ETIKET = 60
AD_KALIP = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,29}$")
DIGER = "DIGER"


def dogrula(turet, turler, kolonlar=None):
    """Turetilen kolonlari dogrular; TEMIZ halini doner. Hata -> ValueError (mesaj kullaniciya gider)."""
    if turet in (None, ""):
        return []
    if not isinstance(turet, (list, tuple)):
        raise ValueError("Türetilen kolonlar liste olmalı.")
    if len(turet) > EN_COK_TURET:
        raise ValueError("En çok %d kolon türetilebilir." % EN_COK_TURET)
    var = [str(k) for k in (kolonlar if kolonlar is not None else (turler or {}).keys())]
    mevcut = set(k.lower() for k in var)
    temiz, adlar = [], set()
    for t in turet:
        if not isinstance(t, dict):
            raise ValueError("Türetilen kolon geçersiz.")
        ad = str(t.get("ad") or "").strip()
        if not AD_KALIP.match(ad):
            raise ValueError("«%s» kolon adı olamaz: harfle başlamalı; yalnız harf, rakam ve alt çizgi; en çok 30 karakter." % ad[:40])
        if ad.lower() in mevcut:
            raise ValueError("«%s» adında bir kolon tabloda zaten var; başka bir ad verin." % ad)
        if ad.lower() in adlar:
            raise ValueError("«%s» adı iki kez kullanılmış." % ad)
        adlar.add(ad.lower())
        kurallar = t.get("kurallar")
        if not isinstance(kurallar, (list, tuple)) or not kurallar:
            raise ValueError("«%s» için en az bir kural yazın." % ad)
        if len(kurallar) > EN_COK_KURAL:
            raise ValueError("«%s» için en çok %d kural yazılabilir." % (ad, EN_COK_KURAL))
        yeni = []
        for k in kurallar:
            etiket = str((k or {}).get("etiket") or "").strip() if isinstance(k, dict) else ""
            if not etiket or len(etiket) > EN_UZUN_ETIKET:
                raise ValueError("«%s» kolonunda kural etiketi %s." % (ad, "boş" if not etiket else "çok uzun"))
            kosullar = on_filtre.dogrula(k.get("kosullar"), turler, var)
            if not kosullar:
                raise ValueError("«%s» kolonunda «%s» etiketinin koşulu yok." % (ad, etiket))
            yeni.append({"etiket": etiket, "kosullar": kosullar})
        diger = str(t.get("diger") if t.get("diger") is not None else DIGER).strip()[:EN_UZUN_ETIKET] or DIGER
        temiz.append({"ad": ad, "kurallar": yeni, "diger": diger})
    return temiz


def adlar(turet):
    return [t["ad"] for t in turet or []]


def aciklama(t):
    """Turetilen kolonun OKUNUR tanimi (kolon aciklamasi olarak da yazilir)."""
    kurallar = "; ".join("%s: %s" % (k["etiket"], on_filtre.metin(k["kosullar"]).replace(" · ", " ve ")) for k in t["kurallar"])
    return "Kuralla türetilen etiket (ilk sağlanan kural geçerli). %s; hiçbiri değilse: %s." % (kurallar, t["diger"])


def metin(turet):
    """Butun turetilen kolonlarin tek satirlik ozeti (bos listede bos metin)."""
    return " · ".join("%s (%d kural)" % (t["ad"], len(t["kurallar"])) for t in turet or [])


def sql(t):
    """Kolonun SQL ifadesi (CASE WHEN ...)."""
    def metin_(v):
        return "'%s'" % str(v).replace("'", "''")
    return "CASE %s ELSE %s END" % (" ".join("WHEN %s THEN %s" % (on_filtre.sql(k["kosullar"]), metin_(k["etiket"])) for k in t["kurallar"]),
                                    metin_(t["diger"]))


def spark_uygula(df, turet):
    """Turetilen kolonlari ekler (kurallar df'in KAYNAK kolonlarina bakar: turetilen kolon baska bir turetilene bakamaz)."""
    if not turet:
        return df
    from pyspark.sql import functions as F
    yeni = []
    for t in turet:
        ifade = None
        for k in t["kurallar"]:
            kosul = on_filtre.spark_kosul(df, k["kosullar"])
            ifade = F.when(kosul, F.lit(k["etiket"])) if ifade is None else ifade.when(kosul, F.lit(k["etiket"]))
        yeni.append(ifade.otherwise(F.lit(t["diger"])).alias(t["ad"]))
    return df.select("*", *yeni)


def pandas_uygula(pdf, turet):
    """Ayni kural, pandas ile (kaynak tablo degismez: kopya doner)."""
    import pandas as pd
    cikti = pdf.copy()
    for t in turet or []:
        s = pd.Series(t["diger"], index=pdf.index, dtype=object)
        atanmadi = pd.Series(True, index=pdf.index)
        for k in t["kurallar"]:
            m = on_filtre.pandas_maske(pdf, k["kosullar"]) & atanmadi
            s[m] = k["etiket"]
            atanmadi = atanmadi & ~m
        cikti[t["ad"]] = s
    return cikti
