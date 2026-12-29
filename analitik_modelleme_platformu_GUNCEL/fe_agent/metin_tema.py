# -*- coding: utf-8 -*-
"""fe_agent/metin_tema.py - SERBEST METIN KOLONUNDAN KONULAR (tema): aciklama kolonunda ne yaziyor, hangi amacla.

NEDEN
  Islem aciklamasi gibi serbest metin kolonlari modele dogrudan giremez; ama icinde islemin AMACI yazar (kira, maas,
  borc, kripto ...). Tablo milyarlarca satir olabilir: satirlar dil modeline VERILMEZ. Iki adim:

  1) KOD SAYAR (say): metin sadelesir (buyuk harf, Turkce harf sade, noktalama bosluk; RAKAM iceren sozcukler atilir),
     sozcuklere ayrilir. Her sozcuk, ikili sozcuk obegi ve aciklamanin TAMAMI icin kac SATIRDA ve kac FARKLI KIMLIKTE
     gectigi sayilir. Az kimlikte gecenler (EN_AZ_KIMLIK) listeye GIRMEZ: tek kisiye ozel yazilar, adlar, hesap
     numaralari dil modeline gitmez. Sayim TABLONUN TAMAMINDAN yapilir (Dataiku'da Spark isi: say_spark). Orneklemden ya da
     ilk satirlardan sayim YOKTUR: bir sozcuk okunan bolumde hic gecmeyip tablonun geri kalaninda cok gecebilir.
  2) DIL MODELI yalniz bu SOZCUK LISTESINI gorur ve KONULARA ayirir (llm.metin_tema_oner): her konu, o konuyu anlatan
     sozcuklerdir. Anlami cikarilamayan / rastgele yazilmis sozcukleri «anlamsiz» diye ayirir; kisi adlarini konu yapmaz.
     Dil modelinin yazdigi her sozcuk KODLA dogrulanir (listedeki bir sozcugun basi olmali; degilse atilir).

  Sonra KOD OLCER (kapsam_spark; yine tablonun tamami): her konuya kac satir ve kac kimlik dusuyor; hicbir konuya girmeyen dolu aciklama
  kac satir ve onlarda en sik gecen sozcukler neler (ikinci turda dil modeli eksik konuyu bunlardan tamamlar).

  Konular ozetleme adiminda «metin iceriyor» suzgec boyutuna yazilir (fe_agent/degisken_uretim.py): konu x pencere x olcu
  degiskenleri tablonun TAMAMINDAN, tek gecisle uretilir. «Hicbir konuya girmeyen» ayrica bir dilimdir.

SAYILAR: satir sayilari her zaman KESINDIR. Farkli kimlik sayilari KESIN_KIMLIK_SATIR'dan buyuk tabloda YAKLASIK sayilir
(bagil hata YAKLASIK_HATA; her satir yine sayilir, ornekleme yoktur) ve kayitta "yaklasik": True yazar.
ESKI KAYIT: tablonun bir bolumunden cikarilmis konular (kayitta "kaynak" != "tam") degisken uretimine GIRMEZ (tam_kayitlar);
ekranda durur ve «Yeniden Çıkar» ile tablonun tamamindan yeniden cikarilir.
say / kapsam (pandas) ayni kuralin KUCUK veri cercevesindeki halidir: sinamalarda Spark sayimiyla karsilastirilir.

DIL MODELI SAYI YAZMAZ: butun sayilar bu dosyada hesaplanir; yorumunda verilmeyen sayi gecen cumle atilir.

IKI YOL (baslat(..., yol=)):
  "dil"    : yukaridaki gibi (kod sayar, dil modeli konulara ayirir, kod dogrular ve olcer). Tabloya ozgu konulari bulur.
  "sozluk" : dil modeli KULLANILMAZ. HAZIR_KONULAR'daki (odeme aciklamalarinda sik gecen amaclar) sozcuklerden sayim listesinde
             GERCEKTEN gecenler konu olur (ayni dogrulama: temizle). Dil modeline ulasilamadiginda ya da hizli bir ilk tur icin.
  Kayitta "yol" alani hangisiyle cikarildigini soyler.
"""
import re
import threading
import time

from fe_agent.akis_durum import AdimHatasi

EN_AZ_KIMLIK = 5            # sozcuk / aciklama en az bu kadar FARKLI kimlikte (kimlik yoksa satirda) gecmeli
SOZCUK_EN_COK = 500         # dil modeline giden en cok sozcuk
IKILI_EN_COK = 150
METIN_EN_COK = 250
KAPSAM_DISI_EN_COK = 60
TEMA_EN_COK = 30
TEMA_SOZCUK_EN_COK = 40
NOT_EN_COK = 8
NOT_EN_UZUN = 2000
# HAZIR SOZLUK: konu -> sozcuk BASLARI (sade yazim; eslesme sozcugun basindandir: «KIRA», «KIRASI»ni da bulur). Kisa ve baska
# anlama gelen kokler (MAL, OTO, TUR, DIS ...) bilerek yok. Listede olmasi yetmez: sozcuk sayim listesinde gecmiyorsa atilir.
HAZIR_KONULAR = (
    ("Kira", ("KIRA",)), ("Aidat", ("AIDAT", "APARTMAN")),
    ("Fatura", ("FATURA", "ELEKTRIK", "DOGALGAZ", "INTERNET", "TELEFON", "ABONELIK")),
    ("Maaş ve ücret", ("MAAS", "UCRET", "HAKEDIS", "BORDRO", "MESAI", "YEVMIYE")),
    ("Borç ve taksit", ("BORC", "ODUNC", "SENET", "TAKSIT")),
    ("Aile", ("HARCLIK", "ANNE", "BABA", "KARDES", "ESIME", "OGLUM", "KIZIM", "AILE", "NAFAKA", "COCUK")),
    ("Eğitim", ("OKUL", "KURS", "EGITIM", "DERSHANE", "UNIVERSITE", "KRES", "OGRENIM", "BURS")),
    ("Sağlık", ("HASTANE", "DOKTOR", "TEDAVI", "ILAC", "ECZANE", "MUAYENE", "AMELIYAT")),
    ("Ticaret", ("SIPARIS", "CARI", "TICARI", "IRSALIYE", "PROFORMA", "NAKLIYE", "KARGO", "MAL BEDELI", "HIZMET BEDELI", "URUN", "SATIS")),
    ("Şans oyunu", ("BAHIS", "KUMAR", "KUPON", "CASINO", "IDDAA", "RULET", "POKER", "SLOT")),
    ("Kripto ve yatırım", ("KRIPTO", "BITCOIN", "USDT", "COIN", "BORSA", "HISSE", "ALTIN", "DOVIZ", "YATIRIM")),
    ("Kredi ve kart", ("KREDI", "EKSTRE", "KART BORCU", "FAIZ")),
    ("Vergi ve resmi ödeme", ("VERGI", "SGK", "BAGKUR", "CEZA", "TAPU", "NOTER")),
    ("Araç", ("ARAC", "ARABA", "KASKO", "SIGORTA", "YAKIT", "BENZIN", "TAMIR")),
    ("Konut", ("KAPORA", "DEPOZITO", "EMLAK", "DAIRE", "TADILAT", "INSAAT")),
    ("Hediye ve bağış", ("HEDIYE", "DUGUN", "BAGIS", "YARDIM", "ZEKAT", "FITRE", "KURBAN")),
    ("Seyahat", ("BILET", "OTEL", "TATIL", "UCAK")),
    ("Market ve alışveriş", ("MARKET", "ALISVERIS", "GIDA", "MOBILYA", "GIYIM", "BEYAZ ESYA")),
    ("Avans ve prim", ("AVANS", "IKRAMIYE", "KOMISYON", "TEMETTU")),
    ("İade", ("IADE",)), ("Elden ve nakit", ("ELDEN", "NAKIT")),
    ("Hukuk ve icra", ("AVUKAT", "DAVA", "ICRA", "MAHKEME", "TAZMINAT")),
    ("Emeklilik ve sosyal ödeme", ("EMEKLI", "ENGELLI", "KIDEM", "ISSIZLIK")))
YOLLAR = {"dil": "Dil modeli", "sozluk": "Hazır sözlük"}
_RAKAM = re.compile(r"[0-9]")        # (Spark sayimiyla AYNI kural: yalniz 0 - 9)
_BOSLUK = re.compile(r"\s+")


# ===========================================================================
# 1) SAYIM (kod)
# ===========================================================================
def _sade_seri(s):
    """Metin serisinin sade hali (degisken_uretim ile AYNI kural): buyuk harf, Turkce harf sade, noktalama bosluk."""
    from fe_agent import degisken_uretim as U
    return s.where(s.isna(), s.astype(str)).str.upper().str.translate(U._TR_BUYUK).str.replace(_BOSLUK, " ", regex=True).str.strip()


def _sozcukler_seri(sade):
    """Her satirin SOZCUKLERI (liste): rakam iceren ve tek harfli sozcukler atilir."""
    return sade.str.split(" ").apply(lambda l: [x for x in l if len(x) > 1 and not _RAKAM.search(x)] if isinstance(l, list) else [])


def say(df, kolon, kimlik=None):
    """df: [kimlik kolonlari..., kolon]. Doner: {"satir", "dolu", "kimlik", "kimlikli", "esik", "sozcuk": [[sozcuk, satir,
    kimlik]], "ikili": [...], "metin": [[sade aciklama, satir, kimlik]], "bicim": {"bos", "rakamli", "sozcuk_ort"}}.
    kimlik yoksa «kimlik» sayisi satir sayisidir ve esik satira uygulanir."""
    import pandas as pd
    kimlik = [k for k in (kimlik or []) if k in df.columns and k != kolon]
    sade = _sade_seri(df[kolon])
    dolu = sade.notna() & (sade != "")
    anahtar = df[kimlik].astype(str).agg("|".join, axis=1) if kimlik else pd.Series(range(len(df)), index=df.index)
    liste = _sozcukler_seri(sade.where(dolu))
    cikti = {"satir": int(len(df)), "dolu": int(dolu.sum()), "kimlik": int(anahtar[dolu].nunique()), "kimlikli": bool(kimlik), "esik": EN_AZ_KIMLIK,
             "bicim": {"bos": int((~dolu).sum()), "rakamli": int((sade.where(dolu).str.contains(_RAKAM, regex=True, na=False)).sum()),
                       "sozcuk_ort": round(float(liste[dolu].apply(len).mean()), 2) if int(dolu.sum()) else 0.0}}

    def tablo(ogeler, en_cok):
        """ogeler: satir basina oge listesi (seri). [[oge, satir, kimlik]] (kimlik esigini gecenler; coktan aza)."""
        uzun = pd.DataFrame({"oge": ogeler, "k": anahtar}).explode("oge").dropna(subset=["oge"])
        if uzun.empty:
            return []
        g = uzun.groupby("oge").agg(satir=("k", "size"), kimlik=("k", "nunique")).reset_index()
        g = g[g["kimlik"] >= EN_AZ_KIMLIK].sort_values(["kimlik", "satir", "oge"], ascending=[False, False, True]).head(en_cok)
        return [[str(o), int(s), int(k)] for o, s, k in zip(g["oge"], g["satir"], g["kimlik"])]
    tekil = liste.apply(lambda l: sorted(set(l)))                 # bir satirda ayni sozcuk bir kez sayilir
    cikti["sozcuk"] = tablo(tekil, SOZCUK_EN_COK)
    cikti["ikili"] = tablo(liste.apply(lambda l: sorted(set("%s %s" % (a, b) for a, b in zip(l, l[1:])))), IKILI_EN_COK)
    # aciklamanin TAMAMI (rakamlar # olur: tutar, tarih, hesap numarasi ayni kaliba duser)
    tam = sade.where(dolu).str.replace(r"[0-9]+", "#", regex=True)
    cikti["metin"] = tablo(tam.apply(lambda x: [x] if isinstance(x, str) and 1 < len(x) <= 80 else []), METIN_EN_COK)
    return cikti


# ===========================================================================
# 2) DIL MODELININ YAZDIGININ DOGRULANMASI ve KAPSAM (kod)
# ===========================================================================
def temizle(ham, sayim):
    """Dil modelinin ham cevabi -> dogrulanmis konular. Her sozcuk sayim listesindeki bir sozcugun (ya da ikilinin) BASI
    olmali; degilse atilir. Bir sozcuk tek konuda kalir (ilk yazildigi). Doner: {"temalar": [{"ad", "aciklama",
    "sozcukler"}], "anlamsiz": [...], "atilan": [...], "yorum"}."""
    from fe_agent import degisken_uretim as U
    bilinen = [x[0] for x in sayim.get("sozcuk") or []] + [x[0] for x in sayim.get("ikili") or []]
    kullanilan, temalar, atilan = set(), [], []

    def gecerli(liste):
        cikti = []
        for s in U._sozcukler(liste if isinstance(liste, (list, tuple)) else [liste]):
            if len(s) < 2 or s in kullanilan:
                continue
            if not any(b == s or b.startswith(s) or (" " + s) in (" " + b) for b in bilinen):
                atilan.append(s)
                continue
            kullanilan.add(s)
            cikti.append(s)
        return cikti[:TEMA_SOZCUK_EN_COK]
    adlar = set()
    for t in (ham.get("temalar") if isinstance(ham, dict) and isinstance(ham.get("temalar"), list) else [])[:TEMA_EN_COK]:
        if not isinstance(t, dict):
            continue
        ad = _BOSLUK.sub(" ", str(t.get("ad") or "")).strip()[:30]
        sozcukler = gecerli(t.get("sozcukler") or [])
        if not ad or ad.upper() in adlar or not sozcukler:
            continue
        adlar.add(ad.upper())
        temalar.append({"ad": ad, "aciklama": _BOSLUK.sub(" ", str(t.get("aciklama") or "")).strip()[:200], "sozcukler": sozcukler})
    anlamsiz = gecerli((ham.get("anlamsiz") if isinstance(ham, dict) else None) or [])
    return {"temalar": temalar, "anlamsiz": anlamsiz, "atilan": atilan[:40],
            "yorum": _BOSLUK.sub(" ", str((ham or {}).get("yorum") or "")).strip()[:800] if isinstance(ham, dict) else ""}


def hazir(sayim):
    """HAZIR SOZLUKTEN konular (dil modeli yok): temizle ile AYNI dogrulamadan gecer (sayim listesinde gecmeyen sozcuk ve
    sozcugu kalmayan konu atilir). Doner: temizle'nin dondurdugu yapi."""
    return temizle({"temalar": [{"ad": ad, "aciklama": "", "sozcukler": list(sozcukler)} for ad, sozcukler in HAZIR_KONULAR], "anlamsiz": [], "yorum": ""}, sayim)


def kapsam(df, kolon, temalar, anlamsiz=None, kimlik=None):
    """Her konuya (verilen veri cercevesinde) kac satir ve kac kimlik dusuyor (sozcuk basindan eslesme: degisken_uretim ile ayni kural).
    Doner: {"temalar": [{"ad", "satir", "kimlik"}], "anlamsiz": {...} | None, "disi": {"satir", "kimlik"},
    "disi_sozcuk": [[sozcuk, satir, kimlik]]} (disi: metni dolu, hicbir konuya ve anlamsiza girmeyen)."""
    import pandas as pd
    kimlik = [k for k in (kimlik or []) if k in df.columns and k != kolon]
    sade = _sade_seri(df[kolon])
    dolu = (sade.notna() & (sade != "")).astype(bool)
    aranan = " " + sade.where(dolu, "") + " "
    anahtar = df[kimlik].astype(str).agg("|".join, axis=1) if kimlik else pd.Series(range(len(df)), index=df.index)

    def maske(sozcukler):
        m = pd.Series(False, index=df.index)
        for s in sozcukler:
            m |= aranan.str.contains(" " + s, regex=False)
        return m & dolu
    hepsi, cikti = pd.Series(False, index=df.index), {"temalar": [], "anlamsiz": None}
    for t in temalar:
        m = maske(t["sozcukler"])
        hepsi |= m
        cikti["temalar"].append({"ad": t["ad"], "satir": int(m.sum()), "kimlik": int(anahtar[m].nunique())})
    if anlamsiz:
        m = maske(anlamsiz)
        hepsi |= m
        cikti["anlamsiz"] = {"satir": int(m.sum()), "kimlik": int(anahtar[m].nunique())}
    disi = dolu & ~hepsi
    cikti["disi"] = {"satir": int(disi.sum()), "kimlik": int(anahtar[disi].nunique())}
    alt = say(df.loc[disi, kimlik + [kolon]], kolon, kimlik) if int(disi.sum()) else {"sozcuk": []}
    cikti["disi_sozcuk"] = alt["sozcuk"][:KAPSAM_DISI_EN_COK]
    return cikti


# ===========================================================================
# 2b) TABLONUN TAMAMINDA SAYIM ve KAPSAM (Spark; say / kapsam ile AYNI kural ve AYNI cikti)
# ===========================================================================
# YURUTUCUDE PYTHON YOK: yalniz Spark ifadeleri (UDF, rdd.map, toPandas yok); sonuc collect() ile alinir. Desenlerde ters
# bolu YOKTUR (SQL metin sabitlerinin kacis ayarindan etkilenmesin).
KESIN_KIMLIK_SATIR = 20000000   # tablo bundan buyukse FARKLI KIMLIK sayilari yaklasik sayilir (satir sayilari hep kesindir)
YAKLASIK_HATA = 0.02            # yaklasik farkli sayisinin bagil hatasi
YAKLASIK_ESIK_KATI = 2          # yaklasik sayimda kimlik esigi bu kadar katidir (esigin altindaki sozcuk yanlislikla gecmesin)
_BOSLUKLAR = "\t\n\x0b\x0c\r\x1c\x1d\x1e\x1f\x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def _spark_taban(df, kolon, kimlik):
    """df -> [_k (kimlik anahtari; kimlik yoksa kolon yok), _s (sade metin), _d (metin dolu mu)]. Doner: (df, kimlikli)."""
    from pyspark.sql import functions as F
    from fe_agent import degisken_uretim as U
    kimlik = [k for k in (kimlik or []) if k in df.columns and k != kolon]
    sade = F.trim(F.regexp_replace(F.translate(F.upper(F.col("`%s`" % kolon).cast("string")), U.TR_BUYUK[0] + U.NOKTALAMA + _BOSLUKLAR,
                                               U.TR_BUYUK[1] + " " * (len(U.NOKTALAMA) + len(_BOSLUKLAR))), " +", " "))
    kolonlar = [sade.alias("_s")]
    if kimlik:
        kolonlar.insert(0, F.concat_ws("|", *[F.coalesce(F.col("`%s`" % k).cast("string"), F.lit("")) for k in kimlik]).alias("_k"))
    d = df.select(*kolonlar)
    return d.withColumn("_d", F.col("_s").isNotNull() & (F.col("_s") != F.lit(""))), bool(kimlik)


_SOZCUK_SQL = "filter(split(_s, ' '), x -> length(x) > 1 AND NOT (x RLIKE '[0-9]'))"


def _farkli(ifade, kesin):
    from pyspark.sql import functions as F
    return F.countDistinct(ifade) if kesin else F.approx_count_distinct(ifade, YAKLASIK_HATA)


ADAY_KATLARI = (20, 200)       # farkli kimlik sayisi, satir sayisi en yuksek (liste siniri x bu kat) ogede sayilir; yetmezse ikinci kat


def _spark_ogeler(d, oge_sql, kimlikli, kesin, sinirlar):
    """d: _s dolu satirlar (+ _l sozcuk listesi). oge_sql: satir basina ETIKETLI oge dizisi («S|sozcuk», «I|ikili», «M|metin»).
    sinirlar: {etiket: en cok}. Doner: ({etiket: [[oge, satir, kimlik]]}, sira_kesin) (say'daki tablo() ile ayni sira ve esik).

    BUYUK TABLO ICIN IKI ASAMA (her satir yine sayilir; ornekleme yok):
      1) her ogenin SATIR sayisi (ucuz: oge basina tek sayac). Esikten az satirda gecen oge esik kadar kimlikte gecemez: atilir.
      2) FARKLI KIMLIK sayisi yalniz ADAYLARDA sayilir: satir sayisi en yuksek (sinir x kat) oge. Bir ogenin kimlik sayisi satir
         sayisini gecemez; adaylarin disinda kalan en yuksek satir sayisi listenin son ogesinin kimlik sayisindan buyuk degilse
         liste KESINDIR (disaridaki hicbir oge listeye giremez). Degilse aday sayisi buyutulur (ADAY_KATLARI); son katta da
         kesinlesmediyse sira_kesin False doner.
    Neden: butun ogelerde (yuz milyonlarca farkli aciklama olabilir) farkli kimlik saymak, oge basina bir sayim yapisi tasir."""
    from pyspark import StorageLevel
    from pyspark.sql import functions as F
    esik = EN_AZ_KIMLIK * (1 if kesin or not kimlikli else YAKLASIK_ESIK_KATI)
    uzun = d.select(*(["_k"] if kimlikli else []), F.explode(F.expr(oge_sql)).alias("_o"))
    sayim = (uzun.groupBy("_o").agg(F.count(F.lit(1)).alias("satir")).where(F.col("satir") >= F.lit(esik))
             .withColumn("_e", F.substring("_o", 1, 1)).persist(StorageLevel.MEMORY_AND_DISK))
    try:
        def adaylar(kat):
            parca = None
            for etiket, en_cok in sinirlar.items():
                x = sayim.where(F.col("_e") == F.lit(etiket)).orderBy(F.col("satir").desc(), F.col("_o").asc()).limit(int(en_cok) * kat)
                parca = x if parca is None else parca.unionByName(x)
            return parca
        cikti, sira_kesin = dict((e, []) for e in sinirlar), True
        for kat in (ADAY_KATLARI if kimlikli else ADAY_KATLARI[:1]):
            aday = adaylar(1 if not kimlikli else kat).persist(StorageLevel.MEMORY_AND_DISK)
            try:
                if kimlikli:
                    kim = uzun.join(F.broadcast(aday.select("_o")), "_o", "left_semi").groupBy("_o").agg(_farkli(F.col("_k"), kesin).alias("kimlik"))
                    satirlar = aday.join(kim, "_o").select("_e", "_o", "satir", "kimlik").collect()
                else:
                    satirlar = aday.select("_e", "_o", "satir", F.col("satir").alias("kimlik")).collect()
            finally:
                aday.unpersist()
            sira_kesin = True
            for etiket, en_cok in sinirlar.items():
                hepsi = [(str(r[1])[2:], int(r[2]), int(r[3])) for r in satirlar if r[0] == etiket]
                liste = sorted([x for x in hepsi if x[2] >= esik], key=lambda x: (-x[2], -x[1], x[0]))[:int(en_cok)]
                cikti[etiket] = [list(x) for x in liste]
                if kimlikli and len(hepsi) >= int(en_cok) * kat:       # (aday listesi kesildi: disarida oge var)
                    disarida_en_cok = min(x[1] for x in hepsi)
                    son = liste[-1][2] if len(liste) >= int(en_cok) else esik
                    if disarida_en_cok > son:
                        sira_kesin = False
            if sira_kesin:
                break
        return cikti, sira_kesin
    finally:
        sayim.unpersist()


def say_spark(df, kolon, kimlik=None, kesin=True):
    """say ile AYNI sozluk; tablonun TAMAMINDAN (df bir Spark veri cercevesidir). kesin=False: farkli kimlik sayilari
    yaklasiktir (satir sayilari kesin); sonuca "yaklasik": True yazilir."""
    from pyspark.sql import functions as F
    d, kimlikli = _spark_taban(df, kolon, kimlik)
    d = d.withColumn("_l", F.expr("CASE WHEN _d THEN %s END" % _SOZCUK_SQL))
    g = d.agg(F.count(F.lit(1)).alias("satir"), F.sum(F.when(F.col("_d"), 1).otherwise(0)).alias("dolu"),
              F.sum(F.when(F.col("_d") & F.col("_s").rlike("[0-9]"), 1).otherwise(0)).alias("rakamli"),
              F.sum(F.when(F.col("_d"), F.size("_l")).otherwise(0)).alias("sozcuk"),
              *([_farkli(F.when(F.col("_d"), F.col("_k")), kesin).alias("kimlik")] if kimlikli else [])).collect()[0]
    satir, dolu = int(g["satir"] or 0), int(g["dolu"] or 0)
    cikti = {"satir": satir, "dolu": dolu, "kimlik": int(g["kimlik"] or 0) if kimlikli else dolu, "kimlikli": kimlikli, "esik": EN_AZ_KIMLIK,
             "yaklasik": bool(kimlikli and not kesin),
             "bicim": {"bos": satir - dolu, "rakamli": int(g["rakamli"] or 0), "sozcuk_ort": round(float(g["sozcuk"] or 0) / dolu, 2) if dolu else 0.0}}
    ogeler = ("array_distinct(concat("
              "transform(_l, x -> concat('S|', x)), "
              "transform(filter(sequence(1, greatest(size(_l), 1)), i -> i < size(_l)), i -> concat('I|', element_at(_l, i), ' ', element_at(_l, i + 1))), "
              "filter(array(concat('M|', regexp_replace(_s, '[0-9]+', '#'))), x -> length(x) > 3 AND length(x) <= 82)))")
    o, sira_kesin = _spark_ogeler(d.where(F.col("_d")), ogeler, kimlikli, kesin, {"S": SOZCUK_EN_COK, "I": IKILI_EN_COK, "M": METIN_EN_COK}) if dolu else ({"S": [], "I": [], "M": []}, True)
    cikti.update({"sozcuk": o["S"], "ikili": o["I"], "metin": o["M"], "sira_kesin": sira_kesin})
    return cikti


def kapsam_spark(df, kolon, temalar, anlamsiz=None, kimlik=None, kesin=True):
    """kapsam ile AYNI sozluk; tablonun TAMAMINDAN. Sozcuk basindan eslesme (degisken_uretim ile ayni kural)."""
    from pyspark.sql import functions as F
    d, kimlikli = _spark_taban(df, kolon, kimlik)
    d = d.withColumn("_a", F.concat(F.lit(" "), F.coalesce(F.col("_s"), F.lit("")), F.lit(" ")))

    def maske(sozcukler):
        m = F.lit(False)
        for s in sozcukler:
            m = m | F.col("_a").contains(" " + str(s))
        return m & F.col("_d")
    gruplar = [list(t["sozcukler"]) for t in temalar] + ([list(anlamsiz)] if anlamsiz else [])
    hepsi = F.lit(False)
    for i, g_ in enumerate(gruplar):
        d = d.withColumn("_f%d" % i, maske(g_).cast("int"))
        hepsi = hepsi | (F.col("_f%d" % i) == F.lit(1))
    d = d.withColumn("_fd", (F.col("_d") & ~hepsi).cast("int"))
    bayraklar = ["_f%d" % i for i in range(len(gruplar))] + ["_fd"]
    if kimlikli and kesin:              # KESIN: once kimlik basina toplam, sonra genel (tek karistirma; cok sayida farkli sayimi yok)
        ara = d.groupBy("_k").agg(*[F.sum(b).alias(b) for b in bayraklar])
        r = ara.agg(*([F.sum(b).alias("s" + b) for b in bayraklar] + [F.sum(F.when(F.col(b) > 0, 1).otherwise(0)).alias("k" + b) for b in bayraklar])).collect()[0]
    else:
        r = d.agg(*([F.sum(b).alias("s" + b) for b in bayraklar]
                    + ([F.approx_count_distinct(F.when(F.col(b) == 1, F.col("_k")), YAKLASIK_HATA).alias("k" + b) for b in bayraklar] if kimlikli else []))).collect()[0]

    def sayi(b):
        s_ = int(r["s" + b] or 0)
        return {"satir": s_, "kimlik": int(r["k" + b] or 0) if kimlikli else s_}
    cikti = {"temalar": [dict(sayi("_f%d" % i), ad=t["ad"]) for i, t in enumerate(temalar)],
             "anlamsiz": sayi("_f%d" % len(temalar)) if anlamsiz else None, "disi": sayi("_fd"), "yaklasik": bool(kimlikli and not kesin)}
    cikti["disi_sozcuk"] = []
    if cikti["disi"]["satir"]:
        dd = d.where(F.col("_fd") == F.lit(1)).withColumn("_l", F.expr(_SOZCUK_SQL))
        cikti["disi_sozcuk"] = _spark_ogeler(dd, "array_distinct(transform(_l, x -> concat('S|', x)))", kimlikli, kesin, {"S": KAPSAM_DISI_EN_COK})[0]["S"]
    return cikti


# ===========================================================================
# 3) DIL MODELINE GIDEN METIN
# ===========================================================================
def govde(tablo_adi, kolon, sayim, kolon_aciklama="", tablo_aciklama="", onceki=None, notlar=None):
    """Dil modeline giden veri blogu. Satirlar gitmez; yalniz sayim listeleri (esigi gecenler)."""
    s = ["TABLO: %s" % tablo_adi, "KOLON: %s" % kolon]
    if tablo_aciklama:
        s.append("TABLO AÇIKLAMASI: %s" % str(tablo_aciklama)[:800])
    if kolon_aciklama:
        s.append("KOLON AÇIKLAMASI: %s" % str(kolon_aciklama)[:300])
    birim = "kimlik" if sayim.get("kimlikli") else "satır"
    s.append("SAYIM (sistem saydı): okunan satır %d; açıklaması dolu %d; açıklaması boş %d; rakam içeren açıklama %d; açıklama başına ortalama "
             "sözcük %s. Listelere yalnız en az %d farklı %s içinde geçenler alındı."
             % (sayim["satir"], sayim["dolu"], sayim["bicim"]["bos"], sayim["bicim"]["rakamli"], sayim["bicim"]["sozcuk_ort"], sayim["esik"], birim))
    s.append("SÖZCÜKLER (sözcük | satır | %s):" % birim)
    s += ["  %s | %d | %d" % (a, b, c) for a, b, c in sayim.get("sozcuk") or []]
    if sayim.get("ikili"):
        s.append("İKİLİ SÖZCÜK ÖBEKLERİ (öbek | satır | %s):" % birim)
        s += ["  %s | %d | %d" % (a, b, c) for a, b, c in sayim["ikili"]]
    if sayim.get("metin"):
        s.append("EN SIK AÇIKLAMALAR (açıklamanın tamamı; rakamlar # | satır | %s):" % birim)
        s += ["  %s | %d | %d" % (a, b, c) for a, b, c in sayim["metin"]]
    if onceki and onceki.get("temalar"):
        s.append("ÖNCEKİ KONULARIN ve ölçülen kapsamı (konu: sözcükler | satır | %s):" % birim)
        for t in onceki["temalar"]:
            s.append("  %s: %s | %d | %d" % (t["ad"], ", ".join(t["sozcukler"]), int(t.get("satir") or 0), int(t.get("kimlik") or 0)))
        if onceki.get("disi"):
            s.append("HİÇBİR KONUYA GİRMEYEN dolu açıklama: %d satır. Bunlarda en sık geçen sözcükler (sözcük | satır | %s):"
                     % (int(onceki["disi"].get("satir") or 0), birim))
            s += ["  %s | %d | %d" % (a, b, c) for a, b, c in onceki.get("disi_sozcuk") or []]
    if notlar:
        s.append("KULLANICININ YAZDIKLARI (kesin bilgi; eskiden yeniye):")
        s += ["  %d) %s" % (i + 1, n) for i, n in enumerate(notlar)]
    return "\n".join(s)


# ===========================================================================
# 4) IS (arka planda): say -> dil modeli -> dogrula -> kapsam -> kaydet
# ===========================================================================
def tam_kayitlar(t):
    """DEGISKEN URETIMINE giren konu kayitlari: {kolon: kayit}; yalniz TABLONUN TAMAMINDAN sayilanlar ("kaynak" == "tam")."""
    kayit = t.get("metin_tema") if isinstance(t, dict) and isinstance(t.get("metin_tema"), dict) else {}
    return dict((k, v) for k, v in kayit.items() if isinstance(v, dict) and v.get("kaynak") == "tam")


def _tam_say(klasor, tablo, t, kolon, kimlik, is_, temalar=None, anlamsiz=None, asama=""):
    """Sayimi TABLONUN TAMAMINDA yapar: Dataiku'da Spark isi (ozet tarifinin «metin» modu; ozet_spark._metin_recetesi). Tablonun
    yeni kolonlari ve on filtresi uygulanir (kolon ozetiyle ayni satirlar). is_: "say" | "kapsam". Doner: sayim sozlugu."""
    from fe_agent import kaynak_sayfa as ks
    from fe_agent import ozet_spark, spark_is
    satir = (t.get("ozet") or {}).get("satir")
    istek = {"mod": "metin", "is": is_, "kolon": kolon, "kimlik": list(kimlik),
             # (farkli kimlik sayisi: tablo buyukse yaklasik; satir sayisi bilinmiyorsa da yaklasik)
             "kesin": bool(isinstance(satir, (int, float)) and not isinstance(satir, bool) and satir <= KESIN_KIMLIK_SATIR),
             "temalar": [{"ad": x["ad"], "sozcukler": list(x["sozcukler"])} for x in (temalar or [])], "anlamsiz": list(anlamsiz or []),
             "filtre": ks.ornek_filtresi(t), "turet": ks.sade_turetleri(t)}
    yol, alindi, sonuc = ozet_spark.metin_yolu(tablo), False, {}
    try:
        ks._is_yaz(klasor, tablo, "tema", asama=asama + " (sırada bekliyor)")
        ks._sira_al(klasor, tablo, "tema")
        alindi = True
        sonuc = ks._mod_isi_kos(klasor, tablo, "tema", ks._ek_girdili([tablo], istek.get("turet")), istek, yol, {"istek": istek}, None, "Metin sayımı", asama=asama)
    finally:
        if alindi:
            ks._OZET_SIRA.release()
        try:                    # (sozcuk listesi tabloya yazilan kayitta durur; is dosyasi silinir)
            spark_is.klasor("AMP_OZET").delete_path(yol)
        except Exception:       # pylint: disable=broad-except
            pass
    ks.iptal_denetle(klasor, tablo, "tema")
    sayim = sonuc.get("sayim")
    if not isinstance(sayim, dict):
        raise AdimHatasi("Metin sayımı işi bitti ama sonucu okunamadı.")
    return sayim


def _calistir(klasor, tablo, kolon, yol="dil"):
    from fe_agent import kaynak_sayfa as ks
    from fe_agent import llm as llm_mod
    ks._is_yaz(klasor, tablo, "tema", durum="calisiyor", bas=time.time(), bit=None, hata="", asama="Sözcükler sayılıyor", kolon=kolon)
    try:
        veri = ks._oku(klasor)
        t = ks._tablo(veri, tablo)
        if kolon not in (t.get("kolonlar") or []):
            raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (ks.gorunen_ad(tablo), kolon))
        kimlik = [k for k in ks.roller(t)["kimlik"]["kolonlar"] if k != kolon]
        sayim = _tam_say(klasor, tablo, t, kolon, kimlik, "say", asama="Sözcükler tablonun tamamında sayılıyor")
        if not sayim.get("sozcuk"):
            raise AdimHatasi("«%s» kolonunda en az %d farklı %s içinde geçen sözcük bulunamadı (tablonun %d satırının %d tanesi dolu). Kolon serbest "
                             "metin olmayabilir." % (kolon, EN_AZ_KIMLIK, "kimlik" if kimlik else "satır", sayim["satir"], sayim["dolu"]))
        onceki = ((t.get("metin_tema") or {}).get(kolon) or {}) if isinstance(t.get("metin_tema"), dict) else {}
        notlar = list(onceki.get("notlar") or [])
        if yol != "sozluk":
            ks._is_yaz(klasor, tablo, "tema", asama="Dil modeli konuları ayırıyor")
        metin = govde(ks.gorunen_ad(tablo), kolon, sayim, ((t.get("aciklama") or {}).get(kolon) or {}).get("metin") or "", t.get("tablo_aciklama") or "",
                      onceki if onceki.get("temalar") else None, notlar)
        ks.iptal_denetle(klasor, tablo, "tema")
        if yol == "sozluk":
            sonuc = hazir(sayim)
            if not sonuc["temalar"]:
                raise AdimHatasi("Hazır sözlükteki konuların hiçbir sözcüğü «%s» kolonunda yeterince geçmiyor (en az %d farklı %s). Konuları dil modeline çıkartın."
                                 % (kolon, EN_AZ_KIMLIK, "kimlik" if kimlik else "satır"))
        else:
            ham, hata = llm_mod.metin_tema_oner(metin)
            ks.iptal_denetle(klasor, tablo, "tema")        # (iptal edildi: konular kaydedilmez)
            if not isinstance(ham, dict):
                raise AdimHatasi("Dil modeli konuları yazamadı: %s. Hazır sözlükle çıkarabilirsiniz." % str(hata or "cevap okunamadı")[:200])
            sonuc = temizle(ham, sayim)
            if not sonuc["temalar"]:
                raise AdimHatasi("Dil modelinin yazdığı konuların hiçbiri doğrulanamadı (sözcükleri sayım listesinde yok). Yeniden deneyin ya da ne beklediğinizi yazın.")
        kp = _tam_say(klasor, tablo, t, kolon, kimlik, "kapsam", sonuc["temalar"], sonuc["anlamsiz"], asama="Konuların kapsamı tablonun tamamında ölçülüyor")
        for tm, k_ in zip(sonuc["temalar"], kp["temalar"]):
            tm.update({"satir": k_["satir"], "kimlik": k_["kimlik"]})
        # yorum: dil modeline verilmeyen sayi iceren cumle atilir (sayi denetimi; tablo_yorum ile ayni kural)
        kaynak_metni = metin + " " + " ".join(str(x) for tm in sonuc["temalar"] for x in (tm["satir"], tm["kimlik"]))
        yorum = _sayisiz(sonuc["yorum"], kaynak_metni)
        kayit = {"zaman": time.time(), "yol": "sozluk" if yol == "sozluk" else "dil", "kaynak": "tam", "okunan": sayim["satir"], "dolu": sayim["dolu"], "kimlikli": sayim["kimlikli"],
                 "yaklasik": bool(sayim.get("yaklasik") or kp.get("yaklasik")), "sira_kesin": sayim.get("sira_kesin", True) is not False,
                 "kimlik": sayim["kimlik"], "esik": sayim["esik"], "bicim": sayim["bicim"], "sozcuk_sayisi": len(sayim["sozcuk"]),
                 "temalar": sonuc["temalar"], "anlamsiz": {"sozcukler": sonuc["anlamsiz"], "satir": (kp["anlamsiz"] or {}).get("satir", 0),
                                                           "kimlik": (kp["anlamsiz"] or {}).get("kimlik", 0)},
                 "disi": kp["disi"], "disi_sozcuk": kp["disi_sozcuk"], "atilan": sonuc["atilan"], "yorum": yorum, "notlar": notlar}

        def islev(v):
            t2 = (v.get("tablo") or {}).get(tablo)
            if t2 is not None:
                t2.setdefault("metin_tema", {})[kolon] = kayit
        ks._guncelle(klasor, islev)
        ks._is_yaz(klasor, tablo, "tema", durum="bitti", bit=time.time(), asama="")
    except AdimHatasi as e:
        ks._is_yaz(klasor, tablo, "tema", durum="hata", bit=time.time(), asama="", hata=str(e)[:500])
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("metin temaları çıkarılamadı (%s.%s): %s" % (tablo, kolon, traceback.format_exc()[-1500:]), flush=True)
        ks._is_yaz(klasor, tablo, "tema", durum="hata", bit=time.time(), asama="", hata=re.sub(r"\s+", " ", str(e))[:400] or e.__class__.__name__)


def _sayisiz(metin, kaynak):
    """Kaynakta GECMEYEN bir sayi iceren cumleyi atar."""
    bilinen = set(re.findall(r"\d+(?:[.,]\d+)?", str(kaynak)))
    cumleler = re.split(r"(?<=[.!?])\s+", str(metin or "").strip())
    return " ".join(c for c in cumleler if c and all(x in bilinen for x in re.findall(r"\d+(?:[.,]\d+)?", c)))


def baslat(durum, tablo, kolon, not_metni="", esli=False, yol="dil"):
    """Kolonun konularini cikarir (arka planda). not_metni: kullanicinin dil modeline yazdigi (birikir). yol: "dil" (dil
    modeli ayirir) | "sozluk" (hazir sozluk; dil modeli kullanilmaz)."""
    yol = "sozluk" if str(yol) == "sozluk" else "dil"
    from fe_agent import kaynak_sayfa as ks
    klasor = ks._klasor(durum)
    kolon = str(kolon or "")
    not_metni = _BOSLUK.sub(" ", str(not_metni or "")).strip()[:NOT_EN_UZUN]
    t = ks._tablo(ks._oku(klasor), tablo)
    if kolon not in (t.get("kolonlar") or []):
        raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (ks.gorunen_ad(tablo), kolon))
    with ks._KILIT:
        if (ks._ISLER.get((klasor, tablo, "tema")) or {}).get("durum") == "calisiyor":
            raise AdimHatasi("Bu tabloda konu çıkarımı sürüyor; bitmesini bekleyin.")
        ks._ISLER[(klasor, tablo, "tema")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None, "asama": "Sözcükler sayılıyor", "kolon": kolon}
    if not_metni:
        def islev(v):
            k = (v.get("tablo") or {}).get(tablo, {}).setdefault("metin_tema", {}).setdefault(kolon, {})
            notlar = k.setdefault("notlar", [])
            if not notlar or notlar[-1] != not_metni:
                notlar.append(not_metni)
            del notlar[:-NOT_EN_COK]
        ks._guncelle(klasor, islev)
    if esli:
        _calistir(klasor, tablo, kolon, yol)
    else:
        threading.Thread(target=_calistir, args=(klasor, tablo, kolon, yol), daemon=True).start()


def alan_kaydi(t):
    """Sayfaya giden: {kolon: konu kaydi} (sayim listeleri gitmez)."""
    kayit = t.get("metin_tema") if isinstance(t.get("metin_tema"), dict) else {}
    return dict((k, v) for k, v in kayit.items() if isinstance(v, dict) and v.get("temalar"))
