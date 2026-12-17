# -*- coding: utf-8 -*-
"""fe_agent/duzenleme.py - KAYNAK TABLONUN DUZENLENMESI: kuralla TURETILEN KOLONLAR (saf kurallar + Spark / pandas).

Buyuk kaynak tablo once DUZENLENIR, sonraki her sey duzenlenmis tabloyla (<TABLO>_SADE) yurur:
  ham tablo -> hazirlik adimlari (fe_agent/hazirlik.py: yeni kolonlar (bu modul) ve filtreler) -> kolon secimi -> <TABLO>_SADE
Kaynak veri degismez; SADE tablo ayri bir veri setidir (butun kimlikler; ornekleme YOK).

TURETILEN KOLON: baska kolonlarin degerlerine bakan kurallarla yazilan yeni bir ETIKET kolonu. Ör. islemin turu bir
kolonda, yonu baska bir kolonda kodluysa ikisinden «GIDEN_HAVALE / GELEN_HAVALE / GIDEN_EFT ...» diye tek kolon; sonraki
adimlarda havale ve EFT icin AYRI degiskenler bu kolona gore uretilir.
  turet = {"ad": "ISLEM_TURU", "kurallar": [{"etiket": "GIDEN_HAVALE", "kosullar": [on_filtre kosullari]}], "diger": "DIGER"}
    kurallar SIRAYLA denenir; ILK saglanan kuralin etiketi yazilir (bir kuralin kosullari VE ile baglidir);
    hicbiri saglanmazsa «diger» yazilir. Kosullar on filtreyle AYNI kurallarla calisir (bos deger davranisi dahil).
Ad Oracle'da olusturulabilir olmalidir (harfle baslar; harf, rakam, alt cizgi; en cok 30 karakter) ve tabloda olmamalidir.

spark_uygula ve pandas_uygula AYNI kurali uygular (testte birbirine karsi denetlenir). sql: kolonun CASE WHEN ifadesi.

TURETME TURLERI (kayitta "tur" alani; alan yoksa «kural»: eski kayitlar oyledir ve oyle kalir). Hepsi YENI bir kolon yazar,
kaynak kolon degismez; her birinin Spark, pandas ve SQL karsiligi buradadir:
  kural        yukaridaki kuralla etiket
  tarih_parca  tarih kolonundan parca: {"kolon", "parca": yil_ay | yil | ay | hafta_gunu | hafta_sonu | saat}
  gun_farki    iki tarih arasindaki gun: {"kolon", "kolon2"} -> kolon - kolon2 (gun; saat kismi atilir)
  aralik       sayi kolonunu araliklara boler: {"kolon", "sinirlar": [artan sayilar]} -> etiket (alt uc dahil, ust uc haric)
  seyrek       secilen degerler kalir, otekiler tek degerde toplanir: {"kolon", "tut": [degerler], "diger"}
  ozel_bos     ozel degerler (or. -999) BOS sayilir: {"kolon", "degerler": [...]} -> kolonun kendisi, o degerler bos
Bos deger her turde bos kalir (etiket yazilmaz); okunamayan tarih bos sayilir.
"""
import re

from fe_agent import on_filtre

EN_COK_TURET = 10
EN_COK_KURAL = 30
EN_UZUN_ETIKET = 60
EN_COK_SINIR = 20
EN_COK_TUT = 100
EN_COK_OZEL = 20
AD_KALIP = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,29}$")
DIGER = "DIGER"
TURLER = (("kural", "Kuralla etiket"), ("tarih_parca", "Tarihten parça"), ("gun_farki", "İki tarih arası gün"), ("aralik", "Aralıklara bölme"),
          ("seyrek", "Seyrek değerleri toplama"), ("ozel_bos", "Özel değeri boş sayma"))
TUR_ADI = dict(TURLER)
TARIH_PARCALARI = (("yil_ay", "yıl ve ay (YYYYAA)"), ("yil", "yıl"), ("ay", "ay (1 - 12)"), ("hafta_gunu", "haftanın günü (1 Pazartesi - 7 Pazar)"),
                   ("hafta_sonu", "hafta sonu mu (1 evet, 0 hayır)"), ("saat", "günün saati (0 - 23)"))
PARCA_ADI = dict(TARIH_PARCALARI)
SAYILAN_TURLER = ("kural", "tarih_parca", "aralik", "seyrek")      # ciktisi az degerli: veri seti yazilinca degerleri sayilir


def tur(t):
    return (t or {}).get("tur") or "kural"


def _sayi_yaz(x):
    return repr(int(x)) if float(x) == int(x) and abs(x) < 1e15 else repr(float(x))


def aralik_etiketleri(sinirlar):
    """[100, 1000] -> ["100_ALTI", "100_1000", "1000_USTU"]: alt uc DAHIL, ust uc HARIC."""
    m = [_sayi_yaz(x).replace("-", "EKSI").replace(".", "_") for x in sinirlar]
    return ["%s_ALTI" % m[0]] + ["%s_%s" % (m[i], m[i + 1]) for i in range(len(m) - 1)] + ["%s_USTU" % m[-1]]


def _kolon_iste(ham, var, ad, ne="kolon"):
    kolon = str((ham or {}).get(ne) or "")
    if kolon not in var:
        raise ValueError("«%s» için kaynak kolon %s." % (ad, "seçilmemiş" if not kolon else "tabloda yok (%s)" % kolon[:60]))
    return kolon


def _aile_iste(kolon, turler, aile, ad):
    if on_filtre.aile((turler or {}).get(kolon)) != aile:
        raise ValueError("«%s» için «%s» %s kolonu olmalı." % (ad, kolon, on_filtre.AILE_ADI[aile]))


def _tek_dogrula(t, turler, var):
    """Tek tanimin TEMIZ hali («kural» turunde "tur" alani yazilmaz: eski kayitlarla ayni bicim)."""
    ad, tr = str(t.get("ad") or "").strip(), tur(t)
    if tr not in TUR_ADI:
        raise ValueError("«%s» için türetme türü geçersiz." % ad)
    if tr == "kural":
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
        return {"ad": ad, "kurallar": yeni, "diger": diger}
    kolon = _kolon_iste(t, var, ad)
    if tr == "tarih_parca":
        _aile_iste(kolon, turler, "tarih", ad)
        parca = str(t.get("parca") or "")
        if parca not in PARCA_ADI:
            raise ValueError("«%s» için tarihin hangi parçasının alınacağı geçersiz." % ad)
        return {"ad": ad, "tur": tr, "kolon": kolon, "parca": parca}
    if tr == "gun_farki":
        kolon2 = _kolon_iste(t, var, ad, "kolon2")
        _aile_iste(kolon, turler, "tarih", ad)
        _aile_iste(kolon2, turler, "tarih", ad)
        if kolon == kolon2:
            raise ValueError("«%s» için iki ayrı tarih kolonu seçin." % ad)
        return {"ad": ad, "tur": tr, "kolon": kolon, "kolon2": kolon2}
    if tr == "aralik":
        _aile_iste(kolon, turler, "sayi", ad)
        ham = t.get("sinirlar")
        if not isinstance(ham, (list, tuple)) or not ham:
            raise ValueError("«%s» için en az bir sınır yazın." % ad)
        try:
            sinirlar = sorted(set(on_filtre._sayi(x) for x in ham))
        except (TypeError, ValueError):
            raise ValueError("«%s» için sınırlar sayı olmalı." % ad)
        if len(sinirlar) > EN_COK_SINIR:
            raise ValueError("«%s» için en çok %d sınır yazılabilir." % (ad, EN_COK_SINIR))
        return {"ad": ad, "tur": tr, "kolon": kolon, "sinirlar": [int(x) if x == int(x) and abs(x) < 1e15 else x for x in sinirlar]}
    if tr == "seyrek":
        ham = t.get("tut")
        if not isinstance(ham, (list, tuple)) or not ham:
            raise ValueError("«%s» için kalacak en az bir değer yazın." % ad)
        tut = []
        for v in ham:
            m = "" if v is None else str(v)
            if m == "" or len(m) > on_filtre.EN_UZUN_DEGER:
                raise ValueError("«%s» için kalacak değer %s." % (ad, "boş" if m == "" else "çok uzun"))
            if m not in tut:
                tut.append(m)
        if len(tut) > EN_COK_TUT:
            raise ValueError("«%s» için en çok %d değer kalabilir." % (ad, EN_COK_TUT))
        diger = str(t.get("diger") if t.get("diger") is not None else DIGER).strip()[:EN_UZUN_ETIKET] or DIGER
        return {"ad": ad, "tur": tr, "kolon": kolon, "tut": tut, "diger": diger}
    # ozel_bos
    ham = t.get("degerler")
    if not isinstance(ham, (list, tuple)) or not ham:
        raise ValueError("«%s» için boş sayılacak en az bir değer yazın." % ad)
    a = on_filtre.aile((turler or {}).get(kolon))
    a = a if a == "sayi" else "metin"
    degerler = []
    for v in ham:
        d = on_filtre._deger(a, v, kolon)
        if d not in degerler:
            degerler.append(d)
    if len(degerler) > EN_COK_OZEL:
        raise ValueError("«%s» için en çok %d özel değer yazılabilir." % (ad, EN_COK_OZEL))
    return {"ad": ad, "tur": tr, "kolon": kolon, "degerler": degerler, "aile": a}


def dogrula(turet, turler, kolonlar=None):
    """Turetilen kolonlari dogrular; TEMIZ halini doner. Hata -> ValueError (mesaj kullaniciya gider).
    SIRALI: bir tanim, kaynak kolonlara ve listede KENDINDEN ONCE gelen yeni kolonlara bakabilir (sonra gelene bakamaz)."""
    if turet in (None, ""):
        return []
    if not isinstance(turet, (list, tuple)):
        raise ValueError("Türetilen kolonlar liste olmalı.")
    if len(turet) > EN_COK_TURET:
        raise ValueError("En çok %d kolon türetilebilir." % EN_COK_TURET)
    var = [str(k) for k in (kolonlar if kolonlar is not None else (turler or {}).keys())]
    mevcut = set(k.lower() for k in var)
    turler = dict((k, v) for k, v in (turler or {}).items() if k in var)       # (kopya: yeni kolonlarin turu sirayla eklenir)
    temiz, adlar_ = [], set()
    for t in turet:
        if not isinstance(t, dict):
            raise ValueError("Türetilen kolon geçersiz.")
        ad = str(t.get("ad") or "").strip()
        if not AD_KALIP.match(ad):
            raise ValueError("«%s» kolon adı olamaz: harfle başlamalı; yalnız harf, rakam ve alt çizgi; en çok 30 karakter." % ad[:40])
        if ad.lower() in mevcut:
            raise ValueError("«%s» adında bir kolon tabloda zaten var; başka bir ad verin." % ad)
        if ad.lower() in adlar_:
            raise ValueError("«%s» adı iki kez kullanılmış." % ad)
        adlar_.add(ad.lower())
        temiz.append(_tek_dogrula(t, turler, var))
        var = var + [ad]                              # (sonraki tanimlar bu yeni kolona da bakabilir)
        turler[ad] = cikti_turu(temiz[-1], turler)
    return temiz


def adlar(turet):
    return [t["ad"] for t in turet or []]


def cikti_turu(t, turler=None):
    """Yeni kolonun TURU (tablonun kolon turleri diliyle): etiket / aralik / seyrek deger metin; tarih parcasi ve gun farki
    tam sayi; ozel degeri bos sayma kaynak kolonun turu."""
    tr = tur(t)
    if tr in ("tarih_parca", "gun_farki"):
        return "tam sayı"
    if tr == "ozel_bos":
        return (turler or {}).get(t["kolon"]) or "metin"
    return "metin"


def kullanilan(t):
    """Tanimin baktigi kaynak kolonlar."""
    if tur(t) == "kural":
        return sorted(set(k["kolon"] for kural in t["kurallar"] for k in kural["kosullar"]))
    return [t["kolon"]] + ([t["kolon2"]] if t.get("kolon2") else [])


def aciklama(t):
    """Turetilen kolonun OKUNUR tanimi (kolon aciklamasi olarak da yazilir)."""
    tr = tur(t)
    if tr == "kural":
        kurallar = "; ".join("%s: %s" % (k["etiket"], on_filtre.metin(k["kosullar"]).replace(" · ", " ve ")) for k in t["kurallar"])
        return "Kuralla türetilen etiket (ilk sağlanan kural geçerli). %s; hiçbiri değilse: %s." % (kurallar, t["diger"])
    if tr == "tarih_parca":
        return "«%s» tarihinden %s." % (t["kolon"], PARCA_ADI[t["parca"]])
    if tr == "gun_farki":
        return "«%s» ile «%s» arasındaki gün sayısı (%s eksi %s)." % (t["kolon"], t["kolon2"], t["kolon"], t["kolon2"])
    if tr == "aralik":
        s, e = [_sayi_yaz(x) for x in t["sinirlar"]], aralik_etiketleri(t["sinirlar"])
        parca = ["%s: %s altı" % (e[0], s[0])] + ["%s: %s ve üstü, %s altı" % (e[i + 1], s[i], s[i + 1]) for i in range(len(s) - 1)] + ["%s: %s ve üstü" % (e[-1], s[-1])]
        return "«%s» aralıklara bölünür. %s." % (t["kolon"], "; ".join(parca))
    if tr == "seyrek":
        return "«%s» kolonunun değeri; şu değerler kalır, ötekiler «%s» yazılır: %s." % (t["kolon"], t["diger"], ", ".join(t["tut"]))
    return "«%s» kolonu; şu özel değerler boş sayılır: %s." % (t["kolon"], ", ".join(t["degerler"]))


def metin(turet):
    """Butun turetilen kolonlarin tek satirlik ozeti (bos listede bos metin)."""
    return " · ".join("%s (%s)" % (t["ad"], ("%d kural" % len(t["kurallar"])) if tur(t) == "kural" else TUR_ADI[tur(t)].replace("İ", "i").replace("I", "ı").lower()) for t in turet or [])


def _sql_metin(v):
    return "'%s'" % str(v).replace("'", "''")


def sql(t):
    """Kolonun SQL ifadesi (Oracle'da olusturulabilir)."""
    tr = tur(t)
    if tr == "kural":
        return "CASE %s ELSE %s END" % (" ".join("WHEN %s THEN %s" % (on_filtre.sql(k["kosullar"]), _sql_metin(k["etiket"])) for k in t["kurallar"]),
                                        _sql_metin(t["diger"]))
    k = t["kolon"]
    if tr == "tarih_parca":
        return {"yil_ay": "TO_NUMBER(TO_CHAR(%s, 'YYYYMM'))", "yil": "EXTRACT(YEAR FROM %s)", "ay": "EXTRACT(MONTH FROM %s)",
                "hafta_gunu": "TRUNC(%s) - TRUNC(%s, 'IW') + 1", "hafta_sonu": "CASE WHEN %s IS NULL THEN NULL WHEN TRUNC(%s) - TRUNC(%s, 'IW') >= 5 THEN 1 ELSE 0 END",
                "saat": "TO_NUMBER(TO_CHAR(%s, 'HH24'))"}[t["parca"]].replace("%s", k)
    if tr == "gun_farki":
        return "TRUNC(%s) - TRUNC(%s)" % (k, t["kolon2"])
    if tr == "aralik":
        s, e = [_sayi_yaz(x) for x in t["sinirlar"]], aralik_etiketleri(t["sinirlar"])
        return "CASE WHEN %s IS NULL THEN NULL %s ELSE %s END" % (k, " ".join("WHEN %s < %s THEN %s" % (k, s[i], _sql_metin(e[i])) for i in range(len(s))), _sql_metin(e[-1]))
    if tr == "seyrek":
        return "CASE WHEN %s IS NULL THEN NULL WHEN TO_CHAR(%s) IN (%s) THEN TO_CHAR(%s) ELSE %s END" % (k, k, ", ".join(_sql_metin(v) for v in t["tut"]), k, _sql_metin(t["diger"]))
    return "CASE WHEN %s IN (%s) THEN NULL ELSE %s END" % (k, ", ".join(v if t.get("aile") == "sayi" else _sql_metin(v) for v in t["degerler"]), k)


def _spark_ifade(df, t):
    from pyspark.sql import functions as F
    tr = tur(t)
    if tr == "kural":
        ifade = None
        for k in t["kurallar"]:
            kosul = on_filtre.spark_kosul(df, k["kosullar"])
            ifade = F.when(kosul, F.lit(k["etiket"])) if ifade is None else ifade.when(kosul, F.lit(k["etiket"]))
        return ifade.otherwise(F.lit(t["diger"]))
    ad = dict((c.lower(), c) for c in df.columns)

    def kol(k):
        if str(k).lower() not in ad:
            raise RuntimeError("Türetilen «%s» kolonunun baktığı «%s» kolonu tabloda yok." % (t["ad"], k))
        return F.col("`%s`" % ad[str(k).lower()].replace("`", "``"))
    c = kol(t["kolon"])
    if tr == "tarih_parca":
        g = F.to_date(c)
        hg = ((F.dayofweek(g) + 5) % 7) + 1             # Spark: 1 Pazar ... 7 Cumartesi -> 1 Pazartesi ... 7 Pazar
        return {"yil_ay": F.year(g) * 100 + F.month(g), "yil": F.year(g), "ay": F.month(g), "hafta_gunu": hg,
                "hafta_sonu": F.when(g.isNull(), F.lit(None)).otherwise(F.when(hg >= 6, F.lit(1)).otherwise(F.lit(0))),
                "saat": F.hour(F.to_timestamp(c))}[t["parca"]].cast("int")
    if tr == "gun_farki":
        return F.datediff(F.to_date(c), F.to_date(kol(t["kolon2"]))).cast("int")
    if tr == "aralik":
        x, e = c.cast("double"), aralik_etiketleri(t["sinirlar"])
        ifade = F.when(x.isNull(), F.lit(None).cast("string"))
        for i, s in enumerate(t["sinirlar"]):
            ifade = ifade.when(x < F.lit(float(s)), F.lit(e[i]))
        return ifade.otherwise(F.lit(e[-1]))
    if tr == "seyrek":
        m = c.cast("string")
        return F.when(m.isNull(), F.lit(None).cast("string")).when(m.isin(list(t["tut"])), m).otherwise(F.lit(t["diger"]))
    if t.get("aile") == "sayi":
        return F.when(c.cast("double").isin([float(on_filtre._sayi(v)) for v in t["degerler"]]), F.lit(None)).otherwise(c)
    return F.when(c.cast("string").isin(list(t["degerler"])), F.lit(None)).otherwise(c)


def spark_uygula(df, turet):
    """Turetilen kolonlari SIRAYLA ekler: bir tanim kaynak kolonlara ve kendinden ONCE eklenen yeni kolonlara bakabilir."""
    for t in turet or []:
        df = df.select("*", _spark_ifade(df, t).alias(t["ad"]))
    return df


def _metin_deger(v):
    """Spark'in sayiyi metne cevirmesiyle AYNI yazim (tam sayi degerli ondalik pandas'ta «5.0» gorunur)."""
    import pandas as pd
    if v is None or (isinstance(v, float) and v != v) or v is pd.NaT:
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def _pandas_seri(pdf, t):
    import pandas as pd
    tr = tur(t)
    if tr == "kural":
        s = pd.Series(t["diger"], index=pdf.index, dtype=object)
        atanmadi = pd.Series(True, index=pdf.index)
        for k in t["kurallar"]:
            m = on_filtre.pandas_maske(pdf, k["kosullar"]) & atanmadi
            s[m] = k["etiket"]
            atanmadi = atanmadi & ~m
        return s
    ad = dict((str(c).lower(), c) for c in pdf.columns)
    c = pdf[ad[str(t["kolon"]).lower()]]
    if tr == "tarih_parca":
        z = pd.to_datetime(c, errors="coerce")
        hg = z.dt.dayofweek + 1
        s = {"yil_ay": z.dt.year * 100 + z.dt.month, "yil": z.dt.year, "ay": z.dt.month, "hafta_gunu": hg,
             "hafta_sonu": (hg >= 6).astype(float).where(z.notna()), "saat": z.dt.hour}[t["parca"]]
        return s.astype("Int64")
    if tr == "gun_farki":
        a, b = pd.to_datetime(c, errors="coerce").dt.normalize(), pd.to_datetime(pdf[ad[str(t["kolon2"]).lower()]], errors="coerce").dt.normalize()
        return (a - b).dt.days.astype("Int64")
    if tr == "aralik":
        x, e = pd.to_numeric(c, errors="coerce"), aralik_etiketleri(t["sinirlar"])
        s = pd.Series(e[-1], index=pdf.index, dtype=object)
        for i in range(len(t["sinirlar"]) - 1, -1, -1):
            s[x < float(t["sinirlar"][i])] = e[i]
        s[x.isna()] = None
        return s
    if tr == "seyrek":
        tut = set(t["tut"])

        def sec(v):
            m = _metin_deger(v)
            return None if m is None else (m if m in tut else t["diger"])
        return pd.Series([sec(v) for v in c.tolist()], index=pdf.index, dtype=object)
    if t.get("aile") == "sayi":
        return c.where(~pd.to_numeric(c, errors="coerce").isin([float(on_filtre._sayi(v)) for v in t["degerler"]]))
    return c.where(~pd.Series([_metin_deger(v) for v in c.tolist()], index=pdf.index, dtype=object).isin(list(t["degerler"])))


def pandas_uygula(pdf, turet):
    """Ayni kural, pandas ile (kaynak tablo degismez: kopya doner)."""
    cikti = pdf.copy()
    for t in turet or []:
        cikti[t["ad"]] = _pandas_seri(cikti, t)        # (sirayla: onceki yeni kolonlar da gorulur)
    return cikti
