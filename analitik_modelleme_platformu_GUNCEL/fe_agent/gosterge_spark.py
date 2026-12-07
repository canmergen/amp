# -*- coding: utf-8 -*-
"""fe_agent/gosterge_spark.py - GOSTERGE PANELININ TAM VERI HESABI (Dataiku PySpark recipe'i).

NE ICIN
  Gosterge panelindeki kartlar tablonun TAMAMINDAN (orneklem degil) ve DONEM / SEGMENT suzmesiyle cizilir. Bunun icin
  tablo BIR KEZ taranir ve kucuk bir "kup" cikarilir: donem (ay) x segment basina, her kolon icin sayimlar. Webapp
  kartlari ve suzmeyi bu kupten kurar (yeniden tarama gerekmez). Butun sayilar burada, Spark ile hesaplanir.

IKI ADIM
  1) TANIMA (kucuk bir parcada: en cok ORNEK_DOSYA dosya ya da ilk ORNEK_SATIR satir): her kolonun turu ve sayi
     kolonlarinin aralik sinirlari (%1 - %99) belirlenir. Yalniz ARALIGI ve TURU belirler; sayim degildir.
       sayisal   : sayi kolonu -> KOVA esit aralik (+ araligin alti ve ustu)
       kategorik : en cok KATEGORI_EN_COK farkli degerli metin / en cok SAYI_KATEGORI farkli degerli sayi
       tarih     : tarih kolonu, "YYYY-AA-GG" metni ya da YYYYAAGG / YYYYAA tam sayisi -> AY
       diger     : kimlik benzeri, kisisel veri, serbest metin ... -> yalniz dolu satir sayisi
  2) KUP (tablonun TAMAMI, tek tarama): (donem, segment, kolon, deger / aralik no) basina satir sayisi (sayi kolonunda
     ayrica toplam, en kucuk, en buyuk, kuvvet toplamlari) toplanir. Iki yol vardir (sonuc aynidir; bkz. kup): "arrow"
     (satirlar parca parca, kolon dizileri olarak numpy ile toplanir; hizli) ve "spark" (her satir kolon sayisi kadar
     satira acilir; arrow calismazsa).
  KOLON CIFTLERI (iki kolonlu analizler: sacilim, isi haritasi, gruplara gore olcu, capraz tablo ...): istenen her cift
  icin ayrica (donem, segment, birinci kolonun degeri, ikinci kolonun degeri) basina satir sayisi ve sayi kolonlarinin
  toplamlari (yalniz o iki kolon okunur). Sayi kolonu CIFT_KOVA araliga, tarih AY'a iner; kategorik deger oldugu gibi.
  KORELASYON: istenen sayi kolonlarinin her cifti icin (donem, segment) basina toplamlar (n, Σx, Σy, Σx², Σy², Σxy;
  ikisi de dolu satirlardan): katsayi webapp'te bu toplamlardan hesaplanir (suzmeyle de kesin).

ISTEK (proje degiskeni amp_pano_istek)
  {"kosu_id", "kolonlar": [calisilan kolonlar], "gizli": [yalniz dolu sayimi yapilacak kolonlar], "donem": [kolon],
   "segment": [kolon], "kup": bool, "ciftler": [[a, b]], "kor": [sayi kolonlari],
   "plan": {kolon: kupteki plani} (kup=False iken)}
SONUC (AMP_PANO klasoru, /sonuc.json)
  {"kosu_id", "satir", "donem", "segment", "gruplar": [[donem, [segment kolonlarinin degerleri], satir]],
   "kolon": {ad: {"tur", ("lo", "hi", "w", "kova", "tam"), ("sayi"), "h": [[grup, deger, satir(, toplam, min, max, Σx², Σx³, Σx⁴)]]}},
   "cift": {"a\\u0001b": {"a": {"tur", (kova plani)}, "b": {...}, "gruplar": [[donem, [segment degerleri]]],
                         "h": [[grup, a degeri, b degeri, satir, Σa, Σa², min a, max a, Σb, Σb², min b, max b, Σab]]}},
   "kor": {"kolonlar", "gruplar", "h": [[grup, i, j, n, Σx, Σy, Σx², Σy², Σxy]]}}
  ya da {"hata"}.
"""
import datetime
import json
import math

ISTEK_DEGISKENI = "amp_pano_istek"
SONUC_DOSYA = "/sonuc.json"
ILERLEME_DOSYA = "/ilerleme.json"       # is surerken: {"kosu_id", "asama", "gorev": [biten, toplam], "satir", "kolon", "dosya", "zaman"}
ILERLEME_SN = 10
KOVA = 30                   # histogram aralik sayisi
CIFT_KOVA = 20              # iki kolonlu analizde sayi kolonunun aralik sayisi
KOR_EN_COK = 12             # korelasyon matrisinde en cok kolon
TAM_KOVA_EN_COK = 40        # tam sayi kolonunun araligi en cok bu kadar tam sayiysa her tam sayi bir aralik
SATIR_EN_COK = 600000       # kupun en cok satiri (asilirsa donem x segment cok ayrintili: hata)
KATEGORI_EN_COK = 250
SAYI_KATEGORI = 20
KIMLIK_ORAN = 0.85
ORNEK_YONTEM = ("rastgele", "donem", "hedef_donem")     # orneklem kapsami: rastgele / her donemden esit / hedef x donem katmanli
DOSYA_EN_AZ = 24            # dosya duzeyinde orneklemde okunacak dosya sayisi (varsayilan; istekte verilebilir; esit aralikla secilir)
ONBELLEK_EN_COK = 20000000  # orneklemin hedefi en cok bu kadar satirsa orneklem BELLEKTE tutulur (tanima, kup ve ek analizler tek okumadan)
KOD_SINIRI = 8000           # spark.sql.codegen.hugeMethodLimit: Spark'in urettigi tek bir yontem bundan buyukse (bayt kodu) o islem
                            # parcali koda dusurulur. Varsayilan 65535'tir; ama JVM 8000 baytin ustundeki yontemi DERLEMEZ
                            # (yorumlayarak calistirir): cok kolonlu tabloda hesap 10 - 20 kat yavaslar (olculdu).
ARROW_PARCA = 100000        # vektorel toplamada (kup, "arrow" yolu) Python'a bir seferde verilen satir sayisi
ORNEK_BOLME = 32            # orneklem kapsaminda karistirma (shuffle) bolme sayisi (sonuc kucuk: az bolme = az bekleme)
DOSYA_KAT = 3               # secilen dosyalarin satiri, hedef satirin en az bu kati olur (icinden satir duzeyinde secilir)
KATMAN_EN_COK = 5000        # orneklemde en cok katman (donem ya da hedef x donem bilesimi)
AGIRLIK = "w__"             # orneklemde satirin AGIRLIGI (1 / secilme olasiligi): sayimlar ve toplamlar bununla tablonun tamamina olceklenir
BOYUT_EN_COK = 50           # donem disindaki bir boyutun (segment / hedef kolonu) en cok farkli degeri (tanimada)
ORNEK_DOSYA = 8
ORNEK_SATIR = 2000000
TARIH_PAY = 0.99
BOS = "(boş)"
CIFT_AYRAC = "\u0001"
_TAM = ("byte", "short", "integer", "long")
_SAYI = _TAM + ("float", "double", "decimal")
_TARIH = ("date", "timestamp", "timestamp_ntz")


def _agirlik(df):
    """Satirin agirligi: orneklemde AGIRLIK kolonu; tam veride 1."""
    from pyspark.sql import functions as F
    return F.col(AGIRLIK) if AGIRLIK in df.columns else F.lit(1.0)


def dosya_sec(dosyalar, adet, tohum):
    """Sirali dosya listesinden ESIT ARALIKLA `adet` dosya (baslangic tohumla rastgele): dosyalar zamana gore diziliyse
    secim zamanin tamamina yayilir."""
    import random
    n = len(dosyalar)
    if adet >= n:
        return list(dosyalar)
    adim = n / float(adet)
    bas = random.Random(int(tohum)).random() * adim
    return sorted(set(dosyalar[min(n - 1, int(bas + i * adim))] for i in range(adet)))


def ornekle(df, istek, bildir=None, sql=None):
    """ORNEKLEM KAPSAMI: istek["ornek"] = {"yontem", "hedef": hedef satir, "tohum", ("dosya": okunacak dosya sayisi; True =
    DOSYA_EN_AZ; 0 / yok = butun dosyalar), ("hedef_kolon": [...]), ("oranlar", "dosyalar", "kat": ayni orneklemi yeniden
    kurmak icin)}.
    DOSYA DUZEYI (girdi Parquet dosyalariysa): once dosyalarin bir bolumu secilir (esit aralikla; istenen sayi kadar; toplam
    satir biliniyorsa hedefin en az DOSYA_KAT kati satir) ve YALNIZ ONLAR OKUNUR; asagidaki satir duzeyi secim bu dosyalarin
    icinde yapilir. Agirliga dosya katsayisi carpilir (toplam satir / secilen dosyalarin satiri; toplam satir bilinmiyorsa
    TABLO SAYILMAZ: dosya sayilarinin orani). Hizlidir; ama secilen dosyalarda hic gorunmeyen bir donem / deger tahminde
    de gorunmez.
      rastgele    : her satir ayni olasilikla (hedef / toplam satir)
      donem       : HER DONEMDEN yaklasik esit sayida satir (hedef / donem sayisi; kucuk donem tamamen alinir)
      hedef_donem : her (donem, hedef degeri) hucresinden yaklasik esit sayida satir (az gorulen hedef degeri korunur)
    Secim satir duzeyinde ve rastgeledir (tohum sabit: yeniden uretilebilir). Her satira AGIRLIK = 1 / secilme olasiligi
    verilir; butun sayimlar ve toplamlar agirlikla toplanir, yani sonuclar TABLONUN TAMAMININ TAHMINIDIR (katmanli secim
    oranlari bozmaz). Doner: (orneklenmis df, {"yontem", "hedef", "tohum", "oranlar": {katman: olasilik}}) ya da (df, None).
    Not: satirlar yine tablonun tamamindan okunur (dosya atlanmaz); kazanc toplama asamasindadir."""
    from pyspark.sql import functions as F
    o = istek.get("ornek")
    if not isinstance(o, dict) or o.get("yontem") not in ORNEK_YONTEM:
        return df, None
    bildir = bildir or (lambda asama: None)
    yontem, hedef, tohum = o["yontem"], max(1, int(o.get("hedef") or 1)), int(o.get("tohum") or 42)
    oranlar = dict(o["oranlar"]) if isinstance(o.get("oranlar"), dict) and o["oranlar"] else None
    # ---- dosya duzeyi: yalniz secilen dosyalar okunur ----
    kat, dosyalar, dosya_bilgi, alt_satir = 1.0, None, None, None
    if sql is not None and o.get("dosyalar"):               # (ayni orneklem yeniden kuruluyor: dosyalar ve katsayi istekte)
        from fe_agent import ornek_spark
        dosyalar, kat, dosya_bilgi = [str(d) for d in o["dosyalar"]], float(o.get("kat") or 1.0), o.get("dosya_sayisi")
        df = ornek_spark.oku(sql, df, dosyalar)
    elif sql is not None and o.get("dosya"):
        try:
            hepsi = sorted(d for d in df.inputFiles() if d)
        except Exception:       # pylint: disable=broad-except
            hepsi = []
        istenen_adet = DOSYA_EN_AZ if o["dosya"] is True else max(1, int(o["dosya"]))
        if len(hepsi) > istenen_adet and all(".parquet" in d.lower() for d in hepsi):
            from fe_agent import ornek_spark
            toplam = int(istek.get("satir_bilinen") or 0)       # (bilinmiyorsa SAYILMAZ: tablonun tamamini dolasmak gerekir)
            adet = max(istenen_adet, int(math.ceil(DOSYA_KAT * hedef / (toplam / float(len(hepsi))))) if toplam else 0)
            if adet < len(hepsi):
                dosyalar = dosya_sec(hepsi, adet, tohum)
                bildir("Seçilen dosyaların satırları sayılıyor")
                df = ornek_spark.oku(sql, df, dosyalar)
                alt_satir = max(1, int(df.count()))
                # dosya katsayisi: toplam satir biliniyorsa toplam / secilenlerin satiri; bilinmiyorsa dosya sayilarinin orani
                kat, dosya_bilgi = (toplam / float(alt_satir) if toplam else len(hepsi) / float(len(dosyalar))), [len(dosyalar), len(hepsi)]
    bilgi = lambda oran: {"yontem": yontem, "hedef": hedef, "tohum": tohum, "oranlar": oran, "dosyalar": dosyalar, "kat": kat, "dosya_sayisi": dosya_bilgi}     # noqa: E731
    if yontem == "rastgele":
        if oranlar is None:
            if alt_satir is None and not istek.get("satir_bilinen"):
                bildir("Satırlar sayılıyor")
            oranlar = {"": min(1.0, float(hedef) / max(1, int(alt_satir or istek.get("satir_bilinen") or df.count())))}
        f = float(oranlar[""])
        return df.where(F.rand(tohum) < f).withColumn(AGIRLIK, F.lit(kat / f)), bilgi(oranlar)
    d_if, _s, d_kol, _sk = _boyutlar(df, istek.get("donem"), [])
    if not d_kol:
        raise RuntimeError("Bu örnekleme yöntemi için tablonun dönem kolonu seçilmiş olmalı.")
    anahtar = d_if
    if yontem == "hedef_donem":
        from fe_agent import ozet_spark as oz
        adlar = dict((c.lower(), c) for c in df.columns)
        hedefler = [adlar[str(k).lower()] for k in (o.get("hedef_kolon") or []) if str(k).lower() in adlar]
        if not hedefler:
            raise RuntimeError("Hedefe göre katmanlı örneklem için tablonun hedef kolonu seçilmiş olmalı.")
        anahtar = F.concat_ws(" | ", d_if, *[F.coalesce(oz._kolon(k).cast("string"), F.lit(BOS)) for k in hedefler])
    if oranlar is None:
        bildir("Örneklem için katmanlar sayılıyor")
        sayim = df.groupBy(anahtar.alias("k__")).count().limit(KATMAN_EN_COK + 1).collect()
        if len(sayim) > KATMAN_EN_COK:
            raise RuntimeError("Örneklem katmanı çok fazla (%d'i aşıyor); hedef kolonu çok değerli olabilir." % KATMAN_EN_COK)
        pay = float(hedef) / max(1, len(sayim))
        oranlar = dict((r["k__"], min(1.0, pay / r["count"])) for r in sayim if r["count"])
    harita = F.create_map(*[x for k, f in oranlar.items() for x in (F.lit(k), F.lit(float(f)))])
    secilen = df.withColumn("f__", F.coalesce(harita[anahtar], F.lit(1.0))).where(F.rand(tohum) < F.col("f__")).withColumn(AGIRLIK, F.lit(kat) / F.col("f__")).drop("f__")
    return secilen, bilgi(oranlar)


def _yuvarlak_genislik(ham, tam):
    """ham'dan kucuk olmayan en kucuk YUVARLAK aralik genisligi: 1, 2, 2.5, 5 x 10^k (tam sayi kolonunda 1, 2, 5 x 10^k)."""
    us = 10.0 ** math.floor(math.log10(ham))
    for kat in ((1, 2, 5, 10) if tam else (1, 2, 2.5, 5, 10)):
        if kat * us >= ham * (1 - 1e-9) and (not tam or kat * us >= 1):
            return float(kat * us)
    return float(10 * us)


def kova_plani(lo, hi, tam, en_cok=KOVA, tam_en_cok=TAM_KOVA_EN_COK):
    """[lo, hi] araliginin kovalari: {"lo", "hi", "w": genislik, "kova": adet}. Sinirlar YUVARLAK sayilara oturur (genislik
    1, 2, 2.5, 5 x 10^k; baslangic genisligin kati: 0 - 10.000 - 20.000 gibi). Tam sayi kolonunda dar aralikta her tam
    sayi bir kova; genis aralikta genislik tam sayidir ve "hi" son kovanin son tam sayisidir."""
    lo, hi = float(lo), float(hi)
    if not hi > lo:
        return {"lo": lo, "hi": lo, "w": 1.0, "kova": 1}
    if tam:
        lo, hi = math.floor(lo), math.floor(hi)
        adet = hi - lo + 1
        if adet <= tam_en_cok:
            return {"lo": lo, "hi": hi, "w": 1.0, "kova": int(adet)}
        w = max(1.0, _yuvarlak_genislik(adet / float(en_cok), True))
        lo = math.floor(lo / w) * w
        kova = int(math.floor((hi - lo) / w)) + 1
        return {"lo": lo, "hi": lo + kova * w - 1, "w": w, "kova": kova}
    w = _yuvarlak_genislik((hi - lo) / en_cok, False)
    lo = math.floor(lo / w) * w
    kova = max(1, int(math.ceil((hi - lo) / w - 1e-9)))
    return {"lo": lo, "hi": lo + kova * w, "w": w, "kova": kova}


def _kova_ifadesi(x, p):
    """Degerin kova numarasi: 0 = araligin altinda, 1..kova = aralikta, kova+1 = araligin ustunde (bos deger -> bos)."""
    from pyspark.sql import functions as F
    ic = F.least(F.floor((x - F.lit(p["lo"])) / F.lit(p["w"])), F.lit(p["kova"] - 1)) + 1
    return F.when(x.isNull(), F.lit(None)).when(x < p["lo"], 0).when(x > p["hi"], p["kova"] + 1).otherwise(ic).cast("int")     # (least bos degeri atlar: bos once ayrilir)


def _sayi(c):
    """Kolonun sayi degeri (NaN bos sayilir)."""
    from pyspark.sql import functions as F
    x = c.cast("double")
    return F.when(~F.isnan(x), x)


def _ay_ifadesi(df, kolon):
    from pyspark.sql import functions as F
    from fe_agent import ozet_spark as oz
    if df.schema[kolon].dataType.typeName() == "timestamp_ntz":
        return F.date_format(oz._kolon(kolon).cast("timestamp"), "yyyy-MM")
    return oz._donem_ifadesi(df, kolon)


def _ornek(sql, df):
    """Tanima icin kucuk parca: Parquet dosyalarindan esit aralikla secilen ORNEK_DOSYA dosya; olmazsa ilk satirlar."""
    try:
        dosyalar = sorted(d for d in df.inputFiles() if d)
        if dosyalar and all(".parquet" in d.lower() for d in dosyalar):
            if len(dosyalar) <= ORNEK_DOSYA:
                return df, len(dosyalar)
            from fe_agent import ornek_spark
            adim = len(dosyalar) / float(ORNEK_DOSYA)
            secilen = sorted(set(dosyalar[int(i * adim)] for i in range(ORNEK_DOSYA)))
            return ornek_spark.oku(sql, df, secilen), len(secilen)
    except Exception:           # pylint: disable=broad-except
        pass
    return df.limit(ORNEK_SATIR), 0


def tani(sql, df, kolonlar, gizli=(), hazir=None):
    """Kolonlarin turu ve sayi kolonlarinin araligi: [{"ad", "tur", ...}] (bkz. modul aciklamasi). hazir: tanimanin
    yapilacagi veri (orneklem kapsaminda orneklemin KENDISI: ayrica dosya okunmaz); yoksa kucuk bir parca okunur."""
    from pyspark.sql import functions as F
    from fe_agent import ozet_spark as oz
    ornek = hazir if hazir is not None else _ornek(sql, df)[0]
    gizli = set(gizli or ())
    tipler = dict((k, df.schema[k].dataType.typeName()) for k in kolonlar)
    ifade = [F.count(F.lit(1)).alias("n__")]
    for i, k in enumerate(kolonlar):
        c, tip = oz._kolon(k), tipler[k]
        if k in gizli or tip in _TARIH or tip not in _SAYI + ("string", "boolean"):
            continue
        ifade += [F.count(c).alias("n%d" % i), F.approx_count_distinct(c).alias("t%d" % i)]
        if tip in _SAYI:
            x = _sayi(c)
            ifade += [F.min(x).alias("a%d" % i), F.max(x).alias("b%d" % i), F.percentile_approx(x, [0.01, 0.99], 2000).alias("q%d" % i)]
        elif tip == "string":
            ifade.append(F.sum(F.when(c.rlike(r"^\d{4}-\d{2}-\d{2}"), 1).otherwise(0)).alias("d%d" % i))
    r = ornek.agg(*ifade).collect()[0].asDict()
    plan = []
    for i, k in enumerate(kolonlar):
        tip, p = tipler[k], {"ad": k, "tur": "diger"}
        n, tekil = int(r.get("n%d" % i) or 0), int(r.get("t%d" % i) or 0)
        if ("t%d" % i) in r:
            p["tekil"] = tekil                              # (tanima parcasindaki yaklasik farkli deger sayisi)
        if k in gizli:
            pass
        elif tip in _TARIH:
            p["tur"] = "tarih"
        elif tip == "boolean":
            p["tur"] = "kategorik"
        elif tip == "string" and n:
            if float(r.get("d%d" % i) or 0) / n >= TARIH_PAY:
                p["tur"] = "tarih"
            elif tekil <= KATEGORI_EN_COK:
                p["tur"] = "kategorik"
        elif tip in _SAYI and n and r.get("a%d" % i) is not None:
            a, b, tam = float(r["a%d" % i]), float(r["b%d" % i]), tip in _TAM
            if tam and oz._sayi_tarih_bicimi(a, b):
                p["tur"] = "tarih"
            elif tekil <= SAYI_KATEGORI:
                p.update(tur="kategorik", sayi=True)
            elif tam and (oz.kimlik_adi(k) or float(tekil) / n > KIMLIK_ORAN):
                pass                                    # kimlik benzeri sayi: dagilimi anlamsiz
            else:
                q = r.get("q%d" % i) or []
                lo, hi = (float(q[0]), float(q[1])) if len(q) == 2 and q[1] > q[0] else (a, b)
                p.update(tur="sayisal", tam=tam, **kova_plani(lo, hi, tam))
        plan.append(p)
    return plan


def _boyutlar(df, donem, segment):
    """(donem ifadesi, [segment ifadeleri], donem kolonlari, segment kolonlari). Birden cok DONEM kolonu BIRLIKTE tek
    deger olur; SEGMENT kolonlari AYRI AYRI boyuttur (panoda her biri ayri suzulur). Donem yoksa bos metin."""
    from pyspark.sql import functions as F
    from fe_agent import ozet_spark as oz
    d, s = oz._katman_kolonlari(df, {"donem": list(donem or []), "segment": list(segment or [])})
    bos = lambda i_: F.coalesce(i_, F.lit(BOS))          # noqa: E731
    d_if = F.lit("") if not d else F.concat_ws(" / ", *[bos(_ay_ifadesi(df, k)) for k in d])
    return d_if.alias("d__"), [bos(oz._kolon(k).cast("string")).alias("s%d__" % i) for i, k in enumerate(s)], d, s


def _hizli_kod(df):
    """Uretilen kod JVM'in derleme sinirini asmasin (bkz. KOD_SINIRI). Ayar yapilamazsa hesap yine calisir (yavas)."""
    try:
        df.sparkSession.conf.set("spark.sql.codegen.hugeMethodLimit", str(KOD_SINIRI))
    except Exception:           # pylint: disable=broad-except
        pass


def _arrow_var():
    """Vektorel toplama icin gerekenler (pyarrow, pandas, numpy) surucude var mi."""
    try:
        import numpy            # noqa: F401
        import pandas           # noqa: F401
        import pyarrow          # noqa: F401
        return True
    except Exception:           # pylint: disable=broad-except
        return False


def _parca_toplayici(meta, n_s):
    """mapInArrow islevi: bir bolmenin (partition) butun satirlarini PARCA PARCA (kolon dizileri olarak) toplar ve bolme
    basina KUCUK bir ara sonuc verir: (d__, s0__.., k__, v__, n__, t__, a__, b__, t2__, t3__, t4__, c__). Satirlar tek tek
    cogaltilmaz (explode yok): sayi kolonlari numpy ile (kova basina agirlikli sayim ve toplamlar), metin degerleri sozluk
    kodlariyla sayilir. meta: [(kolon sirasi, "s" | "m", kova sayisi + 2)]. Girdi kolonlari: d__, s{i}__, w__, sayisal
    kolon icin b{k} (kova no) ve x{k} (deger), digerleri icin v{k} (metin deger)."""
    def topla(parcalar):
        import numpy as np
        import pandas as pd
        import pyarrow as pa
        boyut_adlari = ["d__"] + ["s%d__" % i for i in range(n_s)]
        gruplar, g_n, g_c = {}, [], []          # (d, s..) -> sira; grup basina agirlikli / agirliksiz satir
        sayisal, metin = {}, dict((k, {}) for k, t, _nb in meta if t == "m")

        def kodlar(dizi):
            e = dizi.dictionary_encode()
            degerler = e.dictionary.to_pylist()
            return np.asarray(e.indices.fill_null(len(degerler)).to_numpy(zero_copy_only=False), dtype=np.int64), degerler

        for rb in parcalar:
            n = rb.num_rows
            if not n:
                continue
            yer = dict((ad, i) for i, ad in enumerate(rb.schema.names))
            kol = lambda ad: rb.column(yer[ad])      # noqa: E731
            # ---- grup (donem x boyutlar): parcadaki yerel sira -> bolmedeki genel sira ----
            kod, sozlukler = np.zeros(n, dtype=np.int64), []
            for ad in boyut_adlari:
                ki, degerler = kodlar(kol(ad))
                kod = kod * (len(degerler) + 1) + ki
                sozlukler.append(degerler + [None])
            tekil, yerel = np.unique(kod, return_inverse=True)
            yerel = np.asarray(yerel, dtype=np.int64).reshape(-1)
            G = len(tekil)
            genel = np.empty(G, dtype=np.int64)
            for j, t in enumerate(tekil.tolist()):
                parca = []
                for sz in reversed(sozlukler):
                    t, r = divmod(t, len(sz))
                    parca.append(sz[r])
                anahtar = tuple(reversed(parca))
                if anahtar not in gruplar:
                    gruplar[anahtar] = len(gruplar)
                    g_n.append(0.0)
                    g_c.append(0)
                genel[j] = gruplar[anahtar]
            w = np.asarray(kol("w__").to_numpy(zero_copy_only=False), dtype=np.float64)
            for j, (a, b) in enumerate(zip(np.bincount(yerel, weights=w, minlength=G).tolist(), np.bincount(yerel, minlength=G).tolist())):
                g_n[genel[j]] += a
                g_c[genel[j]] += b
            for k, tur, nb in meta:
                if tur == "s":
                    # ---- sayi kolonu: kova basina agirlikli sayim, toplamlar (x, x^2, x^3, x^4), en kucuk, en buyuk ----
                    bi = np.asarray(kol("b%d" % k).fill_null(nb).to_numpy(zero_copy_only=False), dtype=np.int64)
                    xv = np.asarray(kol("x%d" % k).to_numpy(zero_copy_only=False), dtype=np.float64)
                    dolu = ~np.isnan(xv)
                    x0 = np.where(dolu, xv, 0.0)
                    idx, boy = yerel * (nb + 1) + bi, G * (nb + 1)
                    x2 = x0 * x0
                    P = np.empty((G, nb + 1, 7))
                    for j, agirlik in enumerate((w, w * x0, w * x2, w * x2 * x0, w * x2 * x2)):
                        P[:, :, j] = np.bincount(idx, weights=agirlik, minlength=boy).reshape(G, nb + 1)
                    mn, mx = np.full(boy, np.inf), np.full(boy, -np.inf)
                    if dolu.any():
                        uc = pd.Series(xv[dolu]).groupby(idx[dolu], sort=False).agg(["min", "max"])
                        mn[uc.index.values], mx[uc.index.values] = uc["min"].values, uc["max"].values
                    P[:, :, 5], P[:, :, 6] = mn.reshape(G, nb + 1), mx.reshape(G, nb + 1)
                    A = sayisal.get(k)
                    if A is None or A.shape[0] < len(gruplar):
                        B = np.zeros((max(64, 2 * len(gruplar)), nb + 1, 7))
                        B[:, :, 5], B[:, :, 6] = np.inf, -np.inf
                        if A is not None:
                            B[:A.shape[0]] = A
                        A = sayisal[k] = B
                    A[genel, :, :5] += P[:, :, :5]
                    A[genel, :, 5] = np.minimum(A[genel, :, 5], P[:, :, 5])
                    A[genel, :, 6] = np.maximum(A[genel, :, 6], P[:, :, 6])
                else:
                    # ---- metin degeri (kategorik / ay / dolu mu): deger basina agirlikli sayim ----
                    ki, degerler = kodlar(kol("v%d" % k))
                    L = len(degerler) + 1
                    sayim = np.bincount(yerel * L + ki, weights=w, minlength=G * L)
                    hedef = metin[k]
                    for i in np.nonzero(sayim)[0].tolist():
                        lg, c = divmod(i, L)
                        anahtar = (int(genel[lg]), degerler[c] if c < L - 1 else None)
                        hedef[anahtar] = hedef.get(anahtar, 0.0) + float(sayim[i])
        if not gruplar:
            return
        # ---- bolmenin ara sonucu ----
        sirali = sorted(gruplar.items(), key=lambda kv: kv[1])
        cikti = dict((ad, []) for ad in boyut_adlari + ["k__", "v__", "n__", "t__", "a__", "b__", "t2__", "t3__", "t4__", "c__"])

        def satir(gi, k, v, n, t=None, a=None, b=None, t2=None, t3=None, t4=None, c=0):
            for ad, deger in zip(boyut_adlari, sirali[gi][0]):
                cikti[ad].append(deger)
            for ad, deger in (("k__", k), ("v__", v), ("n__", n), ("t__", t), ("a__", a), ("b__", b), ("t2__", t2), ("t3__", t3), ("t4__", t4), ("c__", c)):
                cikti[ad].append(deger)
        for gi in range(len(sirali)):
            satir(gi, -1, "1", g_n[gi], c=g_c[gi])
        for k, tur, nb in meta:
            if tur == "s":
                A = sayisal.get(k)
                if A is None:
                    continue
                for gi, bi in np.argwhere(A[:len(sirali), :, 0] > 0).tolist():
                    h = A[gi, bi]
                    if bi == nb:                    # (bos deger: yalniz sayim)
                        satir(gi, k, None, float(h[0]))
                    else:
                        satir(gi, k, str(bi), float(h[0]), float(h[1]), float(h[5]) if np.isfinite(h[5]) else None, float(h[6]) if np.isfinite(h[6]) else None,
                              float(h[2]), float(h[3]), float(h[4]))
            else:
                for (gi, v), n in metin[k].items():
                    satir(gi, k, v, n)
        tip = dict((ad, pa.string()) for ad in boyut_adlari + ["v__"])
        tip.update(k__=pa.int32(), c__=pa.int64())
        adlar_ = boyut_adlari + ["k__", "v__", "n__", "t__", "a__", "b__", "t2__", "t3__", "t4__", "c__"]
        yield pa.RecordBatch.from_arrays([pa.array(cikti[ad], type=tip.get(ad, pa.float64())) for ad in adlar_], names=adlar_)
    return topla


def _duz(df, plan, donem, segment):
    """Kupun DUZ kolonlari: boyutlar (d__, s{i}__), agirlik, her kolonun degeri (sayisal: b{i} kova no + x{i} deger;
    digerleri: v{i} metin). Doner: (df, meta [(kolon sirasi, "s" | "m", kova sayisi + 2)], s adlari, donem ve segment kolonlari)."""
    from pyspark.sql import functions as F
    from fe_agent import ozet_spark as oz
    d_if, s_if, d_kol, s_kol = _boyutlar(df, donem, segment)
    s_ad = ["s%d__" % i for i in range(len(s_kol))]
    # ---- 1) duz kolonlar: boyutlar, agirlik, her kolonun degeri (sayisal: kova no + deger; digerleri: metin) ----
    duz_kolonlar, meta = [d_if] + s_if + [_agirlik(df).alias(AGIRLIK)], []
    for i, p in enumerate(plan):
        c = oz._kolon(p["ad"])
        if p["tur"] == "sayisal":
            x = _sayi(c)
            duz_kolonlar += [_kova_ifadesi(x, p).alias("b%d" % i), x.alias("x%d" % i)]
            meta.append((i, "s", int(p["kova"]) + 2))
        else:
            v = (c.cast("double") if p.get("sayi") else c).cast("string") if p["tur"] == "kategorik" else _ay_ifadesi(df, p["ad"]) if p["tur"] == "tarih" \
                else F.when(c.isNotNull(), F.lit("1"))
            duz_kolonlar.append(v.alias("v%d" % i))
            meta.append((i, "m", 0))
    return df.select(*duz_kolonlar), meta, s_ad, d_kol, s_kol


def kup(df, plan, donem, segment, yol=None):
    """Tablonun TAMAMINDAN kup (tek tarama). Doner: {"satir", "donem", "segment", "gruplar", "kolon", "toplama"}.
    TOPLAMA IKI YOLLA yapilabilir (sonuc aynidir):
      "arrow" (varsayilan; pyarrow + pandas + numpy varsa): satirlar bolme icinde PARCA PARCA, kolon dizileri olarak
               toplanir (bkz. _parca_toplayici); satir cogaltilmaz. Cok daha hizlidir.
      "spark": her satir kolon sayisi kadar satira acilir (explode) ve (donem, boyutlar, kolon, deger) basina toplanir.
               Arrow yolu kurulamazsa / calismazsa buna dusulur.
    Her iki yolda da deger ifadeleri (kova no, ay, metin) ONCE duz kolon olarak hesaplanir (uretilen kod kucuk kalir)."""
    from pyspark.sql import functions as F
    _hizli_kod(df)
    duz, meta, s_ad, d_kol, s_kol = _duz(df, plan, donem, segment)
    anahtar = ["d__"] + s_ad + ["k__", "v__"]

    def arrow_yolu():
        try:
            df.sparkSession.conf.set("spark.sql.execution.arrow.maxRecordsPerBatch", str(ARROW_PARCA))
        except Exception:       # pylint: disable=broad-except
            pass
        sema = ", ".join(["d__ string"] + ["%s string" % a for a in s_ad] + ["k__ int", "v__ string", "n__ double", "t__ double", "a__ double", "b__ double",
                                                                         "t2__ double", "t3__ double", "t4__ double", "c__ long"])
        ara = duz.mapInArrow(_parca_toplayici(meta, len(s_ad)), sema)
        return ara.groupBy(*anahtar).agg(F.sum("n__").alias("n__"), F.sum("t__").alias("t__"), F.min("a__").alias("a__"), F.max("b__").alias("b__"),
                                         F.sum("t2__").alias("t2__"), F.sum("t3__").alias("t3__"), F.sum("t4__").alias("t4__"), F.sum("c__").alias("c__")) \
            .limit(SATIR_EN_COK + 1).collect()

    def spark_yolu():
        bos_x = F.lit(None).cast("double")
        ogeler = [F.struct(F.lit(-1).alias("k"), F.lit("1").alias("v"), bos_x.alias("x"))]            # (-1: grubun satir sayisi)
        for i, tur, _nb in meta:
            ogeler.append(F.struct(F.lit(i).alias("k"), (F.col("b%d" % i).cast("string") if tur == "s" else F.col("v%d" % i)).alias("v"),
                                   (F.col("x%d" % i) if tur == "s" else bos_x).alias("x")))
        w, x_ = F.col(AGIRLIK), F.col("e__.x")
        uzun = duz.select("d__", *(s_ad + [AGIRLIK, F.explode(F.array(*ogeler)).alias("e__")]))
        return uzun.groupBy("d__", *(s_ad + [F.col("e__.k").alias("k__"), F.col("e__.v").alias("v__")])) \
            .agg(F.sum(w).alias("n__"), F.sum(x_ * w).alias("t__"), F.min("e__.x").alias("a__"), F.max("e__.x").alias("b__"),
                 F.sum(x_ * x_ * w).alias("t2__"), F.sum(x_ * x_ * x_ * w).alias("t3__"), F.sum(x_ * x_ * x_ * x_ * w).alias("t4__"), F.count(F.lit(1)).alias("c__")) \
            .limit(SATIR_EN_COK + 1).collect()

    toplama = yol or ("arrow" if _arrow_var() and hasattr(duz, "mapInArrow") else "spark")
    if toplama == "arrow":
        try:
            satirlar = arrow_yolu()
        except Exception:       # pylint: disable=broad-except
            if yol == "arrow":
                raise
            toplama, satirlar = "spark", spark_yolu()       # (yurutuculerde pyarrow yok / Python calisani acilamadi ...)
    else:
        satirlar = spark_yolu()
    if len(satirlar) > SATIR_EN_COK:
        raise RuntimeError("Dönem ve segment bileşimi çok ayrıntılı (sonuç %d satırı aşıyor). Segment için daha az sayıda ya da daha "
                           "az değerli kolon seçip yeniden hesaplayın." % SATIR_EN_COK)
    sira, gruplar = {}, []

    def grup(d, s):
        if (d, s) not in sira:
            sira[(d, s)] = len(gruplar)
            gruplar.append([d, list(s), 0])
        return sira[(d, s)]
    kolon = dict((p["ad"], dict(p, h=[])) for p in plan)
    okunan = 0                              # (agirliksiz: gercekten toplanan satir; orneklemde orneklemin buyuklugu)
    for r in satirlar:
        g, k, n = grup(r["d__"], tuple(r[a] for a in s_ad)), int(r["k__"]), int(round(r["n__"] or 0))
        if k < 0:
            gruplar[g][2] = n
            okunan += int(r["c__"])
        elif plan[k]["tur"] == "sayisal":
            kolon[plan[k]["ad"]]["h"].append([g, None if r["v__"] is None else int(r["v__"]), n, r["t__"], r["a__"], r["b__"], r["t2__"], r["t3__"], r["t4__"]])
        else:
            kolon[plan[k]["ad"]]["h"].append([g, r["v__"], n])
    return {"satir": int(sum(g[2] for g in gruplar)), "donem": d_kol, "segment": s_kol, "gruplar": gruplar, "kolon": kolon, "okunan_satir": okunan, "toplama": toplama}


def _yan(df, p):
    """Cift analizinde bir kolonun (deger ifadesi (metin), sayi ifadesi ya da None, kova plani ya da None)."""
    from pyspark.sql import functions as F
    from fe_agent import ozet_spark as oz
    c = oz._kolon(p["ad"])
    if p["tur"] == "sayisal":
        x, kp = _sayi(c), kova_plani(p["lo"], p["hi"], p.get("tam"), CIFT_KOVA, CIFT_KOVA)
        return _kova_ifadesi(x, kp).cast("string"), x, kp
    if p["tur"] == "kategorik":
        return (c.cast("double") if p.get("sayi") else c).cast("string"), None, None
    if p["tur"] == "tarih":
        return _ay_ifadesi(df, p["ad"]), None, None
    raise RuntimeError("«%s» kolonu iki kolonlu analize uygun değil." % p["ad"])


def cift(df, pa, pb, donem, segment):
    """Iki kolonun BIRLIKTE dagilimi, tablonun tamamindan: (donem, segment, a degeri, b degeri) basina satir sayisi ve
    sayi kolonlarinin toplamlari. pa, pb: kupun planindaki kayitlar ({"ad", "tur", ...}). Sayi kolonu CIFT_KOVA araliga
    iner (0 = araligin alti, kova+1 = ustu); bos deger None olarak ayri sayilir."""
    from pyspark.sql import functions as F
    d_if, s_if, _d, s_kol = _boyutlar(df, donem, segment)
    s_ad = ["s%d__" % i for i in range(len(s_kol))]
    va, xa, ka = _yan(df, pa)
    vb, xb, kb = _yan(df, pb)
    bos = F.lit(None).cast("double")
    xa, xb = (bos if xa is None else xa), (bos if xb is None else xb)
    w, ca, cb = F.col(AGIRLIK), F.col("xa__"), F.col("xb__")
    satirlar = df.select(d_if, *(s_if + [va.alias("a__"), vb.alias("b__"), xa.alias("xa__"), xb.alias("xb__"), _agirlik(df).alias(AGIRLIK)])) \
        .groupBy("d__", *(s_ad + ["a__", "b__"])) \
        .agg(F.sum(w), F.sum(ca * w), F.sum(ca * ca * w), F.min("xa__"), F.max("xa__"),
             F.sum(cb * w), F.sum(cb * cb * w), F.min("xb__"), F.max("xb__"), F.sum(ca * cb * w)) \
        .limit(SATIR_EN_COK + 1).collect()
    if len(satirlar) > SATIR_EN_COK:
        raise RuntimeError("«%s» ve «%s» birlikte çok ayrıntılı (sonuç %d satırı aşıyor); daha az değerli kolonlar seçin." % (pa["ad"], pb["ad"], SATIR_EN_COK))
    sira, gruplar, h, n_s = {}, [], [], len(s_ad)
    deger = lambda v, k: v if k is None or v is None else int(v)         # noqa: E731
    for r in satirlar:
        a = (r[0], tuple(r[1 + i] for i in range(n_s)))
        if a not in sira:
            sira[a] = len(gruplar)
            gruplar.append([a[0], list(a[1])])
        t = r[1 + n_s:]
        h.append([sira[a], deger(t[0], ka), deger(t[1], kb), int(round(t[2] or 0))] + list(t[3:]))
    yan = lambda p, k: dict({"tur": p["tur"], "sayi": bool(p.get("sayi")), "tam": bool(p.get("tam"))}, **(k or {}))      # noqa: E731
    return {"a": yan(pa, ka), "b": yan(pb, kb), "gruplar": gruplar, "h": h}


def korelasyon(df, planlar, kolonlar, donem, segment):
    """Sayi kolonlarinin her cifti icin (donem, segment) basina toplamlar; ikisi de dolu satirlardan (tek tarama)."""
    from pyspark.sql import functions as F
    from fe_agent import ozet_spark as oz
    kolonlar = [k for k in kolonlar if (planlar.get(k) or {}).get("tur") == "sayisal"][:KOR_EN_COK]
    if len(kolonlar) < 2:
        return {"kolonlar": kolonlar, "gruplar": [], "h": []}
    d_if, s_if, _d, s_kol = _boyutlar(df, donem, segment)
    s_ad = ["s%d__" % i for i in range(len(s_kol))]
    x, w = [_sayi(oz._kolon(k)) for k in kolonlar], _agirlik(df)
    ciftler, ifade = [], []
    for i in range(len(kolonlar)):
        for j in range(i + 1, len(kolonlar)):
            ikisi = x[i].isNotNull() & x[j].isNotNull()
            ciftler.append((i, j))
            ifade += [F.sum(F.when(ikisi, e * w)) for e in (F.lit(1.0), x[i], x[j], x[i] * x[i], x[j] * x[j], x[i] * x[j])]
    satirlar = df.groupBy(d_if, *s_if).agg(*ifade).limit(SATIR_EN_COK + 1).collect()
    gruplar, h, n_s = [], [], len(s_ad)
    for g, r in enumerate(satirlar):
        gruplar.append([r[0], [r[1 + i] for i in range(n_s)]])
        t = r[1 + n_s:]
        for c, (i, j) in enumerate(ciftler):
            if t[c * 6]:
                h.append([g, i, j, int(round(t[c * 6]))] + list(t[c * 6 + 1:c * 6 + 6]))
    return {"kolonlar": kolonlar, "gruplar": gruplar, "h": h}


def esitlik(df, a, b, donem, segment):
    """Iki kolonun degerleri satir satir AYNI mi (tablonun tamami, tek tarama, yalniz bu iki kolon): (donem, segment) basina
    [ayni, farkli, ikisi de bos, yalniz a bos, yalniz b bos]. Ikisi de sayiysa sayi olarak, degilse metin olarak
    karsilastirilir (bastaki / sondaki bosluk atilir)."""
    from pyspark.sql import functions as F
    from fe_agent import ozet_spark as oz
    d_if, s_if, _d, s_kol = _boyutlar(df, donem, segment)
    sayi = all(df.schema[k].dataType.typeName() in _SAYI for k in (a, b))
    xa, xb = [(oz._kolon(k).cast("double") if sayi else F.trim(oz._kolon(k).cast("string"))) for k in (a, b)]
    w = _agirlik(df)
    say = lambda kosul: F.sum(F.when(kosul, w).otherwise(0.0))        # noqa: E731
    satirlar = df.groupBy(d_if, *s_if).agg(say(xa.isNotNull() & xb.isNotNull() & (xa == xb)), say(xa.isNotNull() & xb.isNotNull() & (xa != xb)),
                                            say(xa.isNull() & xb.isNull()), say(xa.isNull() & xb.isNotNull()), say(xa.isNotNull() & xb.isNull())) \
        .limit(SATIR_EN_COK + 1).collect()
    n_s = len(s_kol)
    return {"gruplar": [[r[0], [r[1 + i] for i in range(n_s)]] for r in satirlar], "h": [[g] + [int(round(x or 0)) for x in r[1 + n_s:]] for g, r in enumerate(satirlar)]}


def ilerleme_oku(sc, grup):
    """Spark'in `grup` is grubundaki OKUMA asamasinin (biten, toplam) gorev sayisi. Okuma asamasi, grubun ILK asamasidir
    (en kucuk asama numarasi: girdinin parcalarini okur; sonraki birlestirme asamalarinin bir kismini Spark atlayabilir):
    biten / toplam, tablonun ne kadarinin okundugunu verir."""
    izleyici = sc.statusTracker()
    ilk = None
    for jid in izleyici.getJobIdsForGroup(grup) or []:
        is_ = izleyici.getJobInfo(jid)
        for sid in (is_.stageIds if is_ else []):
            asama = izleyici.getStageInfo(sid)
            if asama and (ilk is None or int(sid) < ilk[0]):
                ilk = (int(sid), int(asama.numCompletedTasks), int(asama.numTasks))
    return (ilk[1], ilk[2]) if ilk else (0, 0)


def hesapla(sql, df, istek, bildir=None):
    """Istege gore kup ve / veya sacilim ciftleri. Doner: sonuc sozlugu (bkz. modul aciklamasi). bildir(asama): hangi
    asamaya gecildigini haber verir (ilerleme dosyasi icin; yoksa haber verilmez)."""
    bildir = bildir or (lambda asama: None)
    _hizli_kod(df)
    adlar = dict((c.lower(), c) for c in df.columns)
    kolonlar = [adlar[str(k).lower()] for k in (istek.get("kolonlar") or df.columns) if str(k).lower() in adlar]
    sonuc, bellekte = {}, []
    if istek.get("kup", True):
        gizli = [adlar[str(k).lower()] for k in (istek.get("gizli") or []) if str(k).lower() in adlar]
        ham, ornek, hazir = df, None, None
        if istek.get("ornek"):
            # ORNEKLEM: once secilir ve (hedef kucukse) BELLEKTE tutulur: tablo / secilen dosyalar BIR KEZ okunur; tanima,
            # kup ve ek analizler bellekteki orneklemden beslenir (buyuk hedefte bellekte tutulmaz: eski akis)
            df, ornek = ornekle(df, istek, bildir, sql)
            if ornek and int(ornek.get("hedef") or 0) <= ONBELLEK_EN_COK:
                from pyspark import StorageLevel
                # (yalniz gereken kolonlar bellege alinir: panonun kolonlari, donem, boyutlar, ek analizlerin kolonlari, agirlik)
                gerek = set(k.lower() for k in kolonlar)
                donemler = istek.get("donem") or []
                for ek in (list(donemler) if isinstance(donemler, (list, tuple)) else [donemler]) + list(istek.get("segment") or []) + list(istek.get("kor") or []) + \
                        [x for c_ in (istek.get("ciftler") or []) + (istek.get("esitlikler") or []) for x in c_]:
                    if ek and str(ek).lower() in adlar:
                        gerek.add(str(ek).lower())
                df = df.select(*([c for c in df.columns if c.lower() in gerek] + [AGIRLIK])).persist(StorageLevel.MEMORY_AND_DISK)
                bellekte.append(df)
                bildir("Seçilen dosyalar okunuyor: %d / %d" % tuple(ornek["dosya_sayisi"]) if ornek.get("dosya_sayisi") else "Tablonun tamamı okunuyor")
                df.count()                                  # (tek okuma: orneklem bellege alinir)
                hazir = df
        bildir("Kolonlar tanınıyor")
        plan = tani(sql, ham, kolonlar, gizli, hazir=hazir)
        planlar = dict((p["ad"], p) for p in plan)
        # cok degerli bir kolon BOYUT olamaz (kup donem x boyutlar kadar buyur): atlanir ve sonucta bildirilir
        istenen = [adlar[str(k).lower()] for k in (istek.get("segment") or []) if str(k).lower() in adlar]
        atlanan = [k for k in istenen if (planlar.get(k) or {}).get("tekil", 0) > BOYUT_EN_COK]
        istek = dict(istek, segment=[k for k in istenen if k not in atlanan])
        bildir("Sayımlar toplanıyor" if hazir is not None else "Seçilen dosyalar okunuyor: %d / %d" % tuple(ornek["dosya_sayisi"]) if ornek and ornek.get("dosya_sayisi")
               else "Tablonun tamamı okunuyor")
        sonuc.update(kup(df, plan, istek.get("donem"), istek["segment"]))
        sonuc["atlanan_boyut"] = atlanan
        sonuc["ornek"] = dict(ornek, satir=sonuc.get("okunan_satir")) if ornek else None
    else:
        planlar = dict((adlar[str(k).lower()], dict(p, ad=adlar[str(k).lower()])) for k, p in (istek.get("plan") or {}).items()
                       if str(k).lower() in adlar)
        df, _ornek_ = ornekle(df, istek, bildir, sql)     # (kup orneklemdense ek analizler de AYNI orneklemden: oranlar ve dosyalar istekte)
    sonuc["cift"] = {}
    for a, b in istek.get("ciftler") or []:
        pa, pb = planlar.get(adlar.get(str(a).lower())), planlar.get(adlar.get(str(b).lower()))
        if not pa or not pb or pa.get("tur") not in ("sayisal", "kategorik", "tarih") or pb.get("tur") not in ("sayisal", "kategorik", "tarih") or pa["ad"] == pb["ad"]:
            continue                    # (analize uygun olmayan kolon: cift atlanir; kart nedenini yazar)
        bildir("İki kolon okunuyor: %s, %s" % (a, b))
        sonuc["cift"][str(a) + CIFT_AYRAC + str(b)] = cift(df, pa, pb, istek.get("donem"), istek.get("segment"))
    sonuc["esit"] = {}
    for a, b in istek.get("esitlikler") or []:
        ka, kb = adlar.get(str(a).lower()), adlar.get(str(b).lower())
        if ka and kb and ka != kb:
            bildir("İki kolon karşılaştırılıyor: %s, %s" % (a, b))
            sonuc["esit"][str(a) + CIFT_AYRAC + str(b)] = esitlik(df, ka, kb, istek.get("donem"), istek.get("segment"))
    if istek.get("kor"):
        bildir("Korelasyon için sayısal kolonlar okunuyor")
        sonuc["kor"] = korelasyon(df, planlar, [adlar[str(k).lower()] for k in istek["kor"] if str(k).lower() in adlar], istek.get("donem"), istek.get("segment"))
    for b_ in bellekte:
        try:
            b_.unpersist()
        except Exception:       # pylint: disable=broad-except
            pass
    return sonuc


def recete_calistir():
    """PySpark recipe'inin tek satiri. Girdi: tablo. Cikti: AMP_PANO klasoru."""
    import dataiku
    from dataiku import recipe
    from dataiku import spark as dkuspark
    from pyspark import SparkContext
    from pyspark.sql import SQLContext

    girdiler = recipe.get_input_names_for_role("main")
    ciktilar = recipe.get_output_names_for_role("main")
    kisa = lambda ad: str(ad).split(".")[-1]         # noqa: E731
    if len(girdiler) != 1 or len(ciktilar) != 1:
        raise RuntimeError("Gösterge paneli recipe'inin tek girdisi ve tek çıktısı (AMP_PANO klasörü) olmalı.")
    klasor = dataiku.Folder(kisa(ciktilar[0]))
    try:
        istek = json.loads(dataiku.get_custom_variables().get(ISTEK_DEGISKENI) or "{}")
    except Exception:           # pylint: disable=broad-except
        istek = {}
    sonuc = {"kosu_id": istek.get("kosu_id"), "_baslangic": datetime.datetime.now().isoformat()}
    try:
        if not istek.get("kosu_id") or kisa(istek.get("veri_seti") or "") != kisa(girdiler[0]):
            raise RuntimeError("Bu recipe için bekleyen bir istek yok; hesabı Gösterge Paneli sayfasından başlatın.")
        sc = SparkContext.getOrCreate()
        sql = SQLContext(sc)
        df = dkuspark.get_dataframe(sql, dataiku.Dataset(girdiler[0]))
        # ILERLEME: toplam satir / kolon / dosya ve Spark gorevlerinin kacinin bittigi belirli araliklarla klasore yazilir
        import threading
        durum = {"asama": "Hazırlanıyor", "grup": "", "satir": istek.get("satir_bilinen"), "kolon": len(istek.get("kolonlar") or df.columns), "dosya": None, "sira": 0}
        bitti = threading.Event()

        def yaz():
            try:
                biten, toplam = ilerleme_oku(sc, durum["grup"]) if durum["grup"] else (0, 0)
                klasor.upload_stream(ILERLEME_DOSYA, json.dumps({"kosu_id": istek.get("kosu_id"), "asama": durum["asama"], "gorev": [biten, toplam], "satir": durum["satir"],
                                                                  "kolon": durum["kolon"], "dosya": durum["dosya"], "zaman": datetime.datetime.now().isoformat()},
                                                                 ensure_ascii=False).encode("utf-8"))
            except Exception:       # pylint: disable=broad-except
                pass                # (ilerleme yazilamasa da is surer)

        sureler = []            # [[asama, baslangic zamani]]: is bitince asama sureleri sonuca yazilir

        def bildir(asama):
            sureler.append([asama, datetime.datetime.now()])
            durum["sira"] += 1
            durum["asama"], durum["grup"] = asama, "amp_pano_%s_%d" % (istek.get("kosu_id"), durum["sira"])
            sc.setJobGroup(durum["grup"], asama)
            yaz()

        def izle():
            while not bitti.wait(ILERLEME_SN):
                yaz()
        threading.Thread(target=izle, daemon=True).start()
        try:
            try:
                durum["dosya"] = len(df.inputFiles())
            except Exception:       # pylint: disable=broad-except
                pass
            if istek.get("ornek"):
                sql.setConf("spark.sql.shuffle.partitions", str(ORNEK_BOLME))
            elif not durum["satir"]:
                bildir("Satırlar sayılıyor")            # (yalniz TAM VERIDE: orneklemde tablonun tamami sayilmaz)
                durum["satir"] = int(df.count())
            sonuc.update(hesapla(sql, df, dict(istek, satir_bilinen=durum["satir"]), bildir))
        finally:
            bitti.set()
            son = datetime.datetime.now()
            sonuc["sureler"] = [[a, round(((sureler[i + 1][1] if i + 1 < len(sureler) else son) - z).total_seconds(), 1)] for i, (a, z) in enumerate(sureler)]
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = str(e)[:500]
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc["_bitis"] = datetime.datetime.now().isoformat()
    klasor.upload_stream(SONUC_DOSYA, json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])
