# -*- coding: utf-8 -*-
"""fe_agent/ozet_spark.py - KOLON OZETI, SPARK ILE (Dataiku PySpark recipe'i).

«Kaynak Tablolar» sayfasinin kolon ozeti buyuk Dataiku veri setlerinde
kumede, verinin durdugu yerde hesaplanir; webapp tabloyu okumaz, yalniz
sonuc dosyalarini okur (bkz. spark_is.py, tam_ozet.spark_ozet).

ADIM ADIM, UCUZDAN PAHALIYA. Her adim bitince (ve adimin icinde her kolon
grubu bitince) o ana kadarki sonuc ILERLEME DOSYASINA yazilir: webapp
degerleri geldikce gosterir ve her adimin suresi gorunur.

  1) SATIR SAYISI.
  2) TEMEL OLCULER VE FARKLI DEGER SAYISI (butun kolonlar; kolonlar
     GRUP_KOLON'luk gruplarla, ES_ZAMANLI grup ayni anda):
       dolu sayisi; farkli deger sayisi (approx_count_distinct, TEKIL_PAY);
       sayi  : en kucuk / en buyuk, ortalama, standart sapma, sifir /
               negatif / tam sayi olmayan satir sayisi;
       metin : en kisa / ortalama / en uzun uzunluk, ortalama kelime sayisi,
               YYYY-AA-GG bicimine uymayan deger sayisi, en kucuk / en buyuk;
       tarih : en erken / en gec.
     Bu adimin sonunda her kolonun NE OLDUGU bellidir; sonraki pahali
     adimlar yalniz ANLAMLI olduklari kolonlarda calisir:
  3) KATEGORIK ADAYI kolonlarin (farkli deger sayisi sinirin altinda; sayi
     ise hepsi tam sayi; metin ise uzun degil; kisisel veri degil) BUTUN
     degerleri ve satir sayilari (kolon basina tek sayim; KESIN).
  4) YUZDELIKLER: yalniz kategorik olmayan ve KIMLIK BENZERI olmayan sayi
     kolonlari. Kimlik benzeri (neredeyse her satirda farkli deger; ya da
     adi ID / NO / ANAHTAR gibi olan cok degerli tam sayi kolon) kolonda
     ortalama, sapma ve yuzdelik bir sey soylemez; hesaplanmaz.

YAKLASIK OLANLAR (hiz icin; sonucta isaretlenir)
  - kategorik olmayan kolonlarda farkli deger sayisi (HyperLogLog, ~%2),
  - yuzdelikler ve medyan (sira hatasi en cok 1 / YUZDELIK_DOGRULUK).
  Digerleri (satir, bos, en kucuk / buyuk, ortalama, standart sapma, oranlar,
  uzunluklar, kategorik kolonlarin degerleri) TAMDIR.

Bu modul recipe icinde calisir: yalniz pyspark, json ve dataiku'ya dayanir.
"""

import datetime
import json
import re
import threading
import time

GRUP_KOLON = 8               # bir toplama isine giren kolon sayisi
ES_ZAMANLI = 4               # ayni anda calisan Spark isi (kolon gruplari / kolonlar)
TEKIL_PAY = 0.02             # yaklasik farkli deger sayisinin hata payi (%1 ile hesap ~3 kat yavas)
# COK BUYUK TABLONUN TAM TARAMASINDA hata payi: sayim hucresi kuculur, hesap ~2 kat hizlanir (yerel olcum: 9 kolonda 6,5 sn
# -> 2,8 sn). Sayi ekranda zaten «≈» ile yazar; kategorik adaylari ayrica TEK TEK sayildigi icin kesinligi etkilenmez.
TEKIL_PAY_TAM = 0.05
GOREV_ARASI_SN = 20.0        # calisan adimin Spark gorev ilerlemesi (biten / toplam gorev) bu aralikla okunur
GOREV_EN_AZ = 20             # kalan sure tahmini en az bu kadar gorev bitince yazilir (azken tahmin oynaktir)
YUZDELIK_DOGRULUK = 1000
YUZDELIKLER = ((0.01, "p1"), (0.05, "p5"), (0.5, "medyan"), (0.95, "p95"), (0.99, "p99"))
UZUN_METIN = 60              # ortalama uzunlugu bunu asan metin kolonunun degerleri sayilmaz
ADAY_PAY = 2                 # yaklasik farkli deger sayisi sinirin bu kati kadarsa da aday (yaklasiklik payi)
KIMLIK_ESIK = 0.85           # farkli deger / dolu bunu asiyorsa kolon kimlik benzeridir
OZET_DOSYA = "ozet.json"
ISTEK_DEGISKENI = "amp_ozet_istek"
BILDIRIM_ARASI_SN = 2.0      # ilerleme dosyasi en sik bu aralikla yazilir (adim baslangic / bitisleri haric)
_TARIH_DESENI = r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?)?(Z|[+-]\d{2}:?\d{2})?$"
# Adi kimlik / numara oldugunu soyleyen kolon (yalniz COK degerli tam sayi kolonlarda dikkate alinir)
_KIMLIK_ADI = re.compile(r"(^|_)(ID|NO|NUMARASI|NUMARA|KEY|ANAHTAR|MBB|TCKN|VKN|GUID|UUID)(_|$)", re.I)
ADIMLAR = (("satir", "Satır sayısı"), ("temel", "Temel ölçüler ve farklı değer sayısı"),
           ("dagilim", "Kategorik kolonların değerleri"), ("yuzdelik", "Yüzdelikler"))
# COK BUYUK TABLO: once RASTGELE ORNEKLEMDEN ozet (dakikalar), sonra tamami. Tablonun satir sayisi orneklemin
# ORNEK_KAT katini asiyorsa uygulanir. Orneklem once DOSYA duzeyinde alinir (parquet dosyalarinin rastgele bir
# bolumu okunur: girdi / cikti gercekten azalir); olmazsa SATIR duzeyinde (butun satirlar okunur, hesap azalir).
ORNEK_SATIR = 100000000
ORNEK_KAT = 2
ORNEK_EN_AZ_DOSYA = 20       # dosya duzeyinde orneklemde en az bu kadar dosya okunur (az dosya temsil etmez)
ORNEK_TOHUM = 20261204       # (rastgele secim yeniden uretilebilir olsun)
# (EKRANDA «örneklem» DENMEZ: o soz Kaynak Tablolar sayfasinin «Örneklem» blogundaki orneklem VERI SETI icindir. Ozetin
# cok buyuk tabloda once tablonun bir bolumunu okumasi ekranda «hızlı tarama», oradan gelen olcu «Yaklaşık» diye yazar.)
ORNEK_ADIMLAR = (("o_hazirlik", "Hızlı taramanın hazırlanması"), ("o_temel", "Hızlı tarama: temel ölçüler ve farklı değer sayısı"),
                 ("o_dagilim", "Hızlı tarama: kategorik kolonların değerleri"), ("o_yuzdelik", "Hızlı tarama: yüzdelikler"))
# COK BUYUK TABLODA, VERI OKUNMADAN (parquet dosyalarinin sonundaki bilgilerden) tablonun TAMAMI icin KESIN olculer:
# dolu deger sayisi (butun kolonlar) ve en kucuk / en buyuk (asagidaki tipler). Spark 3.3+ gerekir; olmazsa adim atlanir.
DOSYA_ADIM = ("dosya", "Dosya bilgilerinden kesin ölçüler (boş, en küçük, en büyük)")
DOSYA_ARALIK_TIPLERI = ("ByteType", "ShortType", "IntegerType", "LongType", "FloatType", "DoubleType", "DateType")
DOSYA_NAN_TIPLERI = ("FloatType", "DoubleType")     # dosya bilgisi NaN'i bos saymaz: bu tiplerde bos orani dosyadan ALINMAZ
# Orneklemde KATEGORIK cikan kolonlarin butun degerleri, oteki tam tarama adimlarindan ONCE tablonun tamamindan sayilir
# (orneklem bir degeri kacirabilir: 12 donemden 2'sini gormek gibi; degerler ve oranlari bu adimla kesinlesir).
ERKEN_ADIM = ("t_dagilim", "Kategorik kolonların bütün değerleri (tablonun tamamı)")
KALAN_DAGILIM_ADI = "Kategorik kolonların değerleri: kalan kolonlar"
# ADIMIN KAPSAMI (ekranda «Kapsam» sutunu; hizli tarama yapilan ozette gorunur): "hazirlik" (veri okunmaz), "hizli"
# (tablonun bir bolumu), "tam" (tablonun tamami: listede olmayan her adim). Hizli tarama yapilan ozette tablonun tamamini
# okuyan son uc adimin adi da bunu soyler (ayni olcunun hizli taramadaki adimiyla karismasin).
ADIM_KAPSAM = {"baslama": "hazirlik", "oturum": "hazirlik", "acilis": "hazirlik",
               "o_hazirlik": "hizli", "o_temel": "hizli", "o_dagilim": "hizli", "o_yuzdelik": "hizli", "o_iliski": "hizli"}
TAM_ADIM_ADLARI = {"temel": "Temel ölçüler ve farklı değer sayısı (tablonun tamamı)",
                   "dagilim": "Hızlı taramada kategorik görünmeyen kolonların değerleri (tablonun tamamı)",
                   "yuzdelik": "Yüzdelikler (tablonun tamamı)"}
# BILEREK ATLANAN ADIMIN NEDENI (ekranda adimin «İlerleme» hucresinde kisa neden, ipucunda aciklamasi): hata degildir.
TAM_TARAMA_ATLAMA = ("tam tarama istenmedi", "Bu adım tablonun tamamını baştan sona okur; çok büyük tabloda istenmedikçe yapılmaz. Karşılığı olan "
                     "ölçüler hızlı taramadan «Yaklaşık» yazıldı. «Tamamını Tara» ile hesaplanır")
FILTRE_ATLAMA = ("ön filtre var", "Dosya bilgileri dosyanın bütün satırlarını anlatır; ön filtre varken kullanılamaz. Ölçüler süzülen satırlardan hesaplanır")
DAR_ATLAMA = ("karşılığı olmayan satırlar çıkarılıyor", "Dosya bilgileri dosyanın bütün satırlarını anlatır; başka tablodan kolon alırken karşılığı "
              "olmayan satırlar çıkarıldığı için kullanılamaz. Ölçüler kalan satırlardan hesaplanır")
# TARIH KOLONLARININ TAKVIMI: tarih niteligindeki her kolon icin tablonun TAMAMINDAN gun (ya da donem) basina satir
# sayisi (kolon basina tek sayim). Gun / ay / yil dokumu, eksik gunler ve aylar bundan KODLA turetilir (tam_ozet).
# Tarih niteligi: tarih tipi, tarih yazili metin, YYYYAAGG / YYYYAA yazilmis tam sayi (en kucuk ve en buyuk degeri gecerli
# bir tarihse). Kategorik cikan donem kolonu AYRICA TARANMAZ (degerlerinin sayimi zaten var).
TAKVIM_ADIM = ("takvim", "Tarih kolonlarının takvimi (gün başına satır; tablonun tamamı)")
TAKVIM_EN_COK = 40000        # bundan fazla farkli gun / deger cikan kolonun takvimi tasinmaz (tarih degildir ya da cok genis)
# KOLONLAR ARASI ILISKILER (fe_agent/kolon_iliski.py): tablodan RASTGELE secilen satirlar (en cok kolon_iliski.SATIR_EN_COK)
# surucuye alinir, iliskiler orada Python ile olculur ("iliski": {"yontem", "satir", "bulgular", ...}). Dil modelinin
# tablo yorumu iliskiyi YALNIZ bu bulgulardan yazar (ekranda gorulen ilk 20 satirdan degil). Hizli tarama yapildiysa
# satirlar onun okudugu dosyalardan secilir (tablonun tamami bu adim icin bir kez daha okunmaz). ADIM ISTEGE BAGLIDIR:
# herhangi bir nedenle basarisiz olursa atlanir, is surer (yorum isi o zaman tablonun ilk satirlarina bakar).
ILISKI_ADIM = ("iliski", "Kolonlar arası ilişkiler (rastgele satırlar)")
ILISKI_HIZLI_ADIM = ("o_iliski", "Hızlı tarama: kolonlar arası ilişkiler (rastgele satırlar)")
# ILISKILERIN TABLONUN TAMAMINDA SAYILMASI (fe_agent/iliski_tam.py): secilen satirlarda bulunan iliskiler ADAYDIR; her biri
# tablonun BUTUN satirlarinda yeniden sayilir (bulguya "tam" yazilir). Tablonun tamami okundugu islerde yapilir (kucuk /
# orta tablo; cok buyuk tabloda yalniz tam tarama istendiyse). Adim ISTEGE BAGLIDIR: hata verirse atlanir, is surer.
ILISKI_TAM_ADIM = ("iliski_tam", "Kolonlar arası ilişkiler: tablonun tamamında sayım")
ILISKI_TAM_ATLAMA = ("tam tarama istenmedi", "İlişkiler yalnız seçilen satırlarda ölçüldü; tablonun tamamında sayılmadı. Sayılması için kolon özeti "
                     "tablonun tamamıyla hesaplanmalı")
ILISKI_ATLAMA = ("hızlı tarama yok", "Bu adım hızlı taramanın okuduğu satırlardan rastgele satır alır; hızlı tarama yapılamadığında çok büyük tablo bu "
                 "adım için baştan sona okunmaz. Dil modelinin yorumu ilişkileri tablonun ilk satırlarında arar")


def kimlik_adi(ad):
    """Kolon adi kimlik / numara oldugunu soyluyor mu."""
    return bool(_KIMLIK_ADI.search(str(ad)))


def _tur(veri_tipi):
    """Spark veri tipi -> "sayısal" / "tarih" / "metin" / None (ozetlenmeyen tip)."""
    from pyspark.sql import types as T
    if isinstance(veri_tipi, (T.ByteType, T.ShortType, T.IntegerType, T.LongType, T.FloatType, T.DoubleType, T.DecimalType)):
        return "sayısal"
    tarih_tipleri = tuple(t for t in (T.DateType, T.TimestampType, getattr(T, "TimestampNTZType", None)) if t)
    if isinstance(veri_tipi, tarih_tipleri):
        return "tarih"
    if isinstance(veri_tipi, (T.StringType, T.BooleanType)):
        return "metin"
    return None


def _kolon(ad):
    from pyspark.sql import functions as F
    return F.col("`%s`" % str(ad).replace("`", "``"))


HATA_EN_UZUN = 900


def hata_metni(e, en_cok=HATA_EN_UZUN):
    """Hatanin okunur metni; KOK NEDEN ONDE. Spark / Java hatasinin metni yuzlerce satirlik yigin izidir ve asil neden
    zincirin SONUNDAKI «Caused by:» satirindadir: metnin basi kesilince neden hic gorunmuyordu (ekranda yalniz
    «Exception thrown in awaitResult» kaliyordu). Yigin satirlari ("at ...") atilir; once son «Caused by:» satirlari, sonra
    hatanin ilk satiri yazilir."""
    metin = str(e) or e.__class__.__name__
    satirlar = [s.strip() for s in metin.splitlines() if s.strip() and not s.strip().startswith(("at ", "... "))]
    neden = []
    for s in satirlar:
        if s.startswith("Caused by:"):
            s = s[len("Caused by:"):].strip()
            if s and s not in neden:
                neden.append(s)
    bas = " ".join(s for s in satirlar if not s.startswith("Caused by:"))[:400]
    if not neden:
        return bas[:en_cok] or e.__class__.__name__
    return ("Kök neden: %s | İlk hata: %s" % (" <- ".join(x[:350] for x in reversed(neden[-2:])), bas))[:en_cok]


def bos_metin(veri):
    """METIN kolonlarinda icinde hicbir sey yazmayan deger («» ya da yalniz bosluk) BOS (null) sayilir: bos orani, farkli deger
    sayisi, dagilim ve uzunluklar bos hucreyi deger gibi saymaz. Yalniz ozetin okudugu goruntu; tablo degismez."""
    from pyspark.sql import functions as F
    from pyspark.sql import types as T
    metin = set(f.name for f in veri.schema.fields if isinstance(f.dataType, T.StringType))
    if not metin:
        return veri
    return veri.select(*[F.when(F.trim(_kolon(c)) != "", _kolon(c)).alias(c) if c in metin else _kolon(c) for c in veri.columns])


def _dolu(ad):
    """Sayi kolonunun gecerli degeri (NaN bos sayilir)."""
    from pyspark.sql import functions as F
    d = _kolon(ad).cast("double")
    return F.when(F.isnan(d), F.lit(None)).otherwise(d)


def _ifadeler(i, ad, tur, tekil_pay=TEKIL_PAY, tarih_degil=False):
    """Kolonun TEMEL toplama ifadeleri (2. adim): [(sonuc adi, ifade)]. Sonuc adlari kisa ve tekil (k<i>_<olcu>).
    tekil_pay: yaklasik farkli deger sayisinin hata payi. tarih_degil: METIN kolonunda tarih yazmadigi ONCEDEN kesinse
    (hizli taramada tarih olmayan deger goruldu: tamaminda da vardir) tarih deseni ve en kucuk / en buyuk metin
    HESAPLANMAZ (sonuc ayni: kolon tarih degildir). Bu ikisi metin olculerinin pahali bolumudur."""
    from pyspark.sql import functions as F
    c = _kolon(ad)
    on = "k%d_" % i
    if tur == "sayısal":
        gecerli = _dolu(ad)
        return [(on + "n", F.count(gecerli)), (on + "tekil", F.approx_count_distinct(c, tekil_pay)),
                (on + "min", F.min(gecerli)), (on + "max", F.max(gecerli)), (on + "ort", F.avg(gecerli)),
                (on + "std", F.stddev_samp(gecerli)),
                (on + "sifir", F.sum(F.when(gecerli == 0, 1).otherwise(0))),
                (on + "negatif", F.sum(F.when(gecerli < 0, 1).otherwise(0))),
                (on + "kesirli", F.sum(F.when(gecerli != F.floor(gecerli), 1).otherwise(0)))]
    if tur == "tarih":
        return [(on + "n", F.count(c)), (on + "tekil", F.approx_count_distinct(c, tekil_pay)),
                (on + "tmin", F.min(c).cast("string")), (on + "tmax", F.max(c).cast("string"))]
    if tur == "metin":
        m = c.cast("string")
        uz = F.length(m)
        # KELIME SAYISI = bosluk sayisi + 1. Bosluklar SQL replace() ile atilir: translate() ile ayni sonuc, ~2,5 kat hizli
        # (yerel olcum, 12 milyon satir x 3 metin kolonu: 5,4 sn -> 2,1 sn; yalniz uzunluk 1,2 sn).
        bosluksuz = F.expr("length(replace(CAST(`%s` AS STRING), ' ', ''))" % str(ad).replace("`", "``"))
        temel = [(on + "n", F.count(m)), (on + "tekil", F.approx_count_distinct(m, tekil_pay)),
                 (on + "uzmin", F.min(uz)), (on + "uzort", F.avg(uz)), (on + "uzmax", F.max(uz)),
                 (on + "kelime", F.avg(uz - bosluksuz + 1))]
        if tarih_degil:
            return temel
        return temel + [(on + "tarihdisi", F.sum(F.when(m.isNotNull() & ~m.rlike(_TARIH_DESENI), 1).otherwise(0))),
                        (on + "tmin", F.min(m)), (on + "tmax", F.max(m))]
    return [(on + "n", F.count(c))]


def _yuzdelik_ifadesi(i, ad):
    from pyspark.sql import functions as F
    q = str(ad).replace("`", "``")
    return ("k%d_yuzde" % i, F.expr(
        "percentile_approx(CASE WHEN isnan(CAST(`%s` AS DOUBLE)) THEN NULL ELSE CAST(`%s` AS DOUBLE) END, array(%s), %d)" % (
            q, q, ", ".join(str(o) for o, _a in YUZDELIKLER), YUZDELIK_DOGRULUK)))


def _sayi(v):
    try:
        if v is None:
            return None
        f = float(v)
        return None if f != f or f in (float("inf"), float("-inf")) else f
    except Exception:           # pylint: disable=broad-except
        return None


def _ham(i, tur, r):
    """Toplama satirindan kolonun ham olculeri."""
    al = lambda olcu: r.get("k%d_%s" % (i, olcu))
    h = {"tur": tur, "n": int(al("n") or 0)}
    if tur is None:
        return h
    h["tekil"] = int(al("tekil") or 0)
    h["tekil_yaklasik"] = True
    if tur == "sayısal":
        h.update({"min": _sayi(al("min")), "max": _sayi(al("max")), "ort": _sayi(al("ort")), "std": _sayi(al("std")),
                  "sifir": int(al("sifir") or 0), "negatif": int(al("negatif") or 0), "tam": not int(al("kesirli") or 0)})
    elif tur == "tarih":
        h.update({"t_min": al("tmin"), "t_max": al("tmax")})
    else:
        h.update({"uz_min": _sayi(al("uzmin")), "uz_ort": _sayi(al("uzort")), "uz_max": _sayi(al("uzmax")),
                  "kelime_ort": _sayi(al("kelime")), "t_min": al("tmin"), "t_max": al("tmax"),
                  # (tarih deseni hesaplanmadiysa kolonun tarih OLMADIGI onceden kesindi: _ifadeler, tarih_degil)
                  "metin_tarih": ("k%d_tarihdisi" % i) in r and bool(h["n"]) and not int(al("tarihdisi") or 0)})
        if not h["metin_tarih"]:
            h.pop("t_min", None)
            h.pop("t_max", None)
    return h


def _aday_mi(h, sinir):
    """Deger dagilimi sayilacak kolon: farkli deger sayisi (yaklasik) sinirin ADAY_PAY katini asmiyor."""
    if not h.get("n") or (h.get("tekil") or 0) > sinir * ADAY_PAY:
        return False
    if h.get("tur") == "sayısal":
        return bool(h.get("tam"))
    if h.get("tur") == "metin":
        return not h.get("metin_tarih") and (h.get("uz_ort") or 0) <= UZUN_METIN
    return False


def _kimlik_mi(ad, h, sinir, kimlik_esik):
    """Sayi kolonu KIMLIK BENZERI mi: hepsi tam sayi, cok degerli ve (neredeyse her satirda farkli deger ya da adi
    kimlik / numara diyor). Doner: "" | "oran" | "ad"."""
    n, tekil = h.get("n") or 0, h.get("tekil") or 0
    if h.get("tur") != "sayısal" or not n or not h.get("tam") or tekil <= sinir:
        return ""
    if float(tekil) / n > kimlik_esik:
        return "oran"
    return "ad" if kimlik_adi(ad) else ""


def _es_zamanli(isler, es_zamanli, once=None):
    """isler: [cagrilacak islev]. ES ZAMANLI calistirir (Spark ayni surucuden gelen isleri birlikte yurutur);
    es_zamanli <= 1 ise ya da is tekse sirayla. Ilk hata yukseltilir. once(): her isten once, isin CALISTIGI is
    parcaciginda cagrilir (Spark is grubu is parcacigina baglidir)."""
    if once:
        def sar(islev):
            def calis():
                once()
                return islev()
            return calis
        isler = [sar(f) for f in isler]
    try:
        from concurrent.futures import ThreadPoolExecutor
    except ImportError:         # (bu modul yoksa isler sirayla calisir; sonuc aynidir)
        es_zamanli = 1
    if es_zamanli <= 1 or len(isler) <= 1:
        for islev in isler:
            islev()
        return
    with ThreadPoolExecutor(max_workers=es_zamanli) as havuz:
        for gelecek in [havuz.submit(islev) for islev in isler]:
            gelecek.result()


def gorev_oku(sc, grup):
    """Spark'in `grup` is grubunda CALISMAYA BASLAMIS asamalarin (biten, toplam) gorev sayisi. Bir gorev girdinin bir
    parcasini okur: biten / toplam, adimin taramasinin ne kadarinin bittigini verir. Hic calismamis asamalar (Spark'in
    atladiklari, sirasi gelmeyenler) SAYILMAZ: toplam yalniz baslamis taramalari gosterir."""
    izleyici = sc.statusTracker()
    biten = toplam = 0
    gorulen = set()
    for jid in izleyici.getJobIdsForGroup(grup) or []:
        is_ = izleyici.getJobInfo(jid)
        for sid in (is_.stageIds if is_ else []):
            if sid in gorulen:
                continue
            gorulen.add(sid)
            a = izleyici.getStageInfo(sid)
            if a and (int(a.numCompletedTasks) or int(a.numActiveTasks)):
                biten += int(a.numCompletedTasks)
                toplam += int(a.numTasks)
    return biten, toplam


def _oturum(df):
    return getattr(df, "sparkSession", None) or df.sql_ctx.sparkSession


def _dosyalar(df):
    """Veri setinin dosyalari (sirali). Listelenemiyorsa []."""
    try:
        return sorted(set(str(d) for d in (df.inputFiles() or [])))
    except Exception:           # pylint: disable=broad-except
        return []


def _yayilmis(dosyalar, k):
    """Sirali dosya listesinden k dosya, ESIT ARALIKLARLA (baslangic rastgele; yeniden uretilebilir). Dosyalar doneme /
    yazilma sirasina gore diziliyse orneklem bir koseye yigilmaz, listenin tamamina yayilir."""
    import random
    aralik = len(dosyalar) / float(k)
    bas = random.Random(ORNEK_TOHUM).random() * aralik
    return [dosyalar[min(len(dosyalar) - 1, int(bas + j * aralik))] for j in range(k)]


# KATMANLI ORNEKLEM: kullanici tablonun DONEM ve SEGMENT kolonlarini soylediyse orneklem dosyalari bunlara gore secilir.
#   1) HARITA: tek tarama (yalniz donem ve segment kolonlari): dosya x donem x segment basina satir sayisi. Donem AY
#      duzeyine indirilir (gunluk tarih her gunu ayri donem saymasin).
#   2) HER DONEMDEN dosya: o donemi iceren dosyalardan, esit araliklarla yayilmis (donem basina en az bir dosya).
#   3) HER DONEM x SEGMENT hucresi: orneklemdeki payi hedef oranin KATMAN_EN_AZ_ORAN katindan azsa, o hucreyi en cok
#      iceren dosyalar eklenir (hucre tamamlanana ya da dosyasi kalmayana kadar).
# Secim dosya duzeyindedir (satir satir secim tablonun tamamini okutur); orneklem hedeften BUYUK olabilir. Hangi donemden
# / segmentten kac satir alindigi haritadan KESIN bilinir ve raporlanir.
KATMAN_EN_AZ_ORAN = 0.5
KATMAN_SATIR_EN_COK = 300000     # harita bundan buyukse (cok fazla dosya x hucre) katmanli secim yapilmaz
KATMAN_RAPOR_EN_COK = 240        # raporda listelenen en cok donem / segment degeri


def _donem_ifadesi(df, kolon):
    """Donem kolonunun AY duzeyine indirilmis ifadesi (metin): tarih -> YYYY-AA; YYYYAAGG sayisi -> YYYYAA."""
    from pyspark.sql import functions as F
    tip = df.schema[kolon].dataType.typeName()
    c = _kolon(kolon)
    if tip in ("date", "timestamp"):
        return F.date_format(c, "yyyy-MM")
    if tip in ("byte", "short", "integer", "long"):
        return F.when((c >= 19000101) & (c <= 21001231), F.floor(c / 100)).otherwise(c).cast("string")
    if tip == "string":
        return F.when(c.rlike(r"^\d{4}-\d{2}-\d{2}"), F.substring(c, 1, 7)).otherwise(c)
    return c.cast("string")


KUCUK_PARCA_SATIR = 1000         # surucuye kucuk parcalarla toplanan sonucta parca basina satir (~0,3 MB)


def kucuk_parca_topla(veri, en_cok):
    """`veri`nin en cok `en_cok` + 1 satirini surucuye KUCUK PARCALAR halinde toplar. Neden: gruplama / yeniden dizme sonrasi
    az sayida BUYUK parca kalir; bir gorevin sonucu 1 MB'i gecince surucu onu yurutucuden CEKMEK ister ve surucunun yurutuculere
    baglanamadigi ortamda (canlida goruldu) toplama hata verir. Kucuk parcada her gorev sonucunu dogrudan yollar."""
    en_cok = int(en_cok)
    return veri.limit(en_cok + 1).repartition(max(1, en_cok // KUCUK_PARCA_SATIR)).collect()


def hata_ozu(e, en_uzun=600):
    """Spark hatasinin OKUNUR ozeti: ilk satir («An error occurred while calling ...») tek basina nedeni soylemez; asil neden
    onu izleyen «: org.apache.spark...» satirinda ve son «Caused by:» satirindadir. Yigin satirlari («at ...») atilir."""
    satirlar = [x.strip() for x in str(e).split("\n") if x.strip()]
    if not satirlar:
        return type(e).__name__
    parca = [satirlar[0]]
    asil = [x.lstrip(": ").strip() for x in satirlar[1:] if x.startswith(":")]
    neden = [x[len("Caused by:"):].strip() for x in satirlar if x.startswith("Caused by:")]
    for x in asil[:1] + neden[-1:]:
        if x and x not in parca:
            parca.append(x)
    return " · ".join(parca)[:int(en_uzun)]


def _katman_kolonlari(df, katman):
    """([donem kolonlari], [segment kolonlari]): yalniz tabloda olanlar (ad buyuk / kucuk harfe duyarsiz eslenir).
    Donem tek kolon adi ya da liste olabilir (birden cok kolon BIRLIKTE tek donem sayilir)."""
    adlar = dict((c.lower(), c) for c in df.columns)
    katman = katman if isinstance(katman, dict) else {}
    ham = katman.get("donem") or []
    donem = [adlar[str(k).lower()] for k in (ham if isinstance(ham, (list, tuple)) else [ham]) if str(k).lower() in adlar]
    segment = [adlar[str(k).lower()] for k in (katman.get("segment") or []) if str(k).lower() in adlar]
    return donem, [k for k in segment if k not in donem]


def _katman_haritasi(df, donem, segment):
    """{dosya: {(donem, segment, ...): satir}}: TEK tarama, yalniz donem ve segment kolonlari. Cok buyukse None."""
    from pyspark.sql import functions as F
    bos = lambda i_: F.coalesce(i_, F.lit("(boş)"))          # noqa: E731
    d_ifade = F.lit("") if not donem else _donem_ifadesi(df, donem[0]) if len(donem) == 1 else \
        F.concat_ws(" / ", *[bos(_donem_ifadesi(df, k)) for k in donem])       # birden cok donem kolonu: birlikte tek deger
    ifade = [d_ifade.alias("d__")] \
        + [_kolon(k).cast("string").alias("s%d__" % i) for i, k in enumerate(segment)]
    adlar = ["d__"] + ["s%d__" % i for i in range(len(segment))]
    # (kucuk parcalarla toplanir: dosya x donem x segment sayimi yuz binlerce satir olabilir; bkz. kucuk_parca_topla)
    satirlar = kucuk_parca_topla(df.select(F.input_file_name().alias("f__"), *ifade).groupBy("f__", *adlar).count(), KATMAN_SATIR_EN_COK)
    if not satirlar or len(satirlar) > KATMAN_SATIR_EN_COK:
        return None
    harita = {}
    for r in satirlar:
        harita.setdefault(str(r[0]), {})[tuple(r[1:-1])] = int(r[-1])
    return harita


def katman_sec(harita, oran, en_az_dosya=ORNEK_EN_AZ_DOSYA, donemli=True, segmentli=True):
    """Haritadan orneklem dosyalarini secer (saf Python). Doner: (secilen dosyalar (sirali), rapor).
    rapor: {"dosya", "toplam_dosya", "eklenen_dosya": hucre tamamlamak icin eklenen, "hucre", "eksik_hucre": dosyasi
    kalmadigi icin hedefe ulasamayan, "satir": orneklemin satiri, "donem": [[deger, tablodaki satir, orneklemdeki satir]],
    "segment": [[deger, tablodaki, orneklemdeki]] (segmentler tablodaki satira gore coktan aza)}."""
    import math
    dosyalar = sorted(harita)
    donemler = {}
    for d in dosyalar:
        for h in harita[d]:
            donemler.setdefault(h[0], []).append(d)
    secili = set()
    for dn in sorted(donemler, key=lambda v: str(v)):
        liste = sorted(set(donemler[dn]))
        secili.update(_yayilmis(liste, min(len(liste), max(1, int(math.ceil(len(liste) * oran * 1.2))))))
    if len(secili) < min(int(en_az_dosya), len(dosyalar)):
        kalan = [d for d in dosyalar if d not in secili]
        secili.update(_yayilmis(kalan, min(len(kalan), int(en_az_dosya) - len(secili))))
    tam, orn = {}, {}
    for d in dosyalar:
        for h, n in harita[d].items():
            tam[h] = tam.get(h, 0) + n
            if d in secili:
                orn[h] = orn.get(h, 0) + n
    eklenen, eksik = 0, 0
    for h in sorted(tam, key=lambda h_: (tam[h_], str(h_))):         # kucuk hucreler once
        gerek = min(tam[h], int(math.ceil(tam[h] * oran * KATMAN_EN_AZ_ORAN)))
        if orn.get(h, 0) >= gerek:
            continue
        for d in sorted((d_ for d_ in dosyalar if d_ not in secili and h in harita[d_]), key=lambda d_: (-harita[d_][h], d_)):
            secili.add(d)
            eklenen += 1
            for h2, n in harita[d].items():
                orn[h2] = orn.get(h2, 0) + n
            if orn[h] >= gerek:
                break
        if orn.get(h, 0) < gerek:
            eksik += 1

    def dokum(anahtar, sirala):
        t, o = {}, {}
        for h, n in tam.items():
            a = anahtar(h)
            t[a] = t.get(a, 0) + n
            o[a] = o.get(a, 0) + orn.get(h, 0)
        return [[a, t[a], o[a]] for a in sorted(t, key=sirala(t))][:KATMAN_RAPOR_EN_COK]
    ad = lambda v: "(boş)" if v is None else str(v)         # noqa: E731
    rapor = {"dosya": len(secili), "toplam_dosya": len(dosyalar), "eklenen_dosya": eklenen, "hucre": len(tam), "eksik_hucre": eksik,
             "satir": int(sum(orn.values())), "tablo_satir": int(sum(tam.values())), "en_az_oran": KATMAN_EN_AZ_ORAN}
    if donemli:
        rapor["donem"] = dokum(lambda h: ad(h[0]), lambda t: (lambda a: a))
    if segmentli:
        rapor["segment"] = dokum(lambda h: " / ".join(ad(v) for v in h[1:]), lambda t: (lambda a: (-t[a], a)))
    return sorted(secili), rapor


def _ornekle(df, satir, hedef, en_az_dosya=ORNEK_EN_AZ_DOSYA, dosyalar=None, katman=None, bilgi=None):
    """Tablonun EN AZ yaklasik `hedef` satirlik ORNEKLEMI: (orneklem, yontem, okunan dosya, toplam dosya).
    yontem "dosya": veri setinin parquet dosyalarindan, sirali listenin TAMAMINA ESIT ARALIKLARLA YAYILMIS olanlar
    okunur (girdi / cikti azalir; cok hizli). Dosyalar listelenemiyorsa, azsa, parquet degilse ya da veri setinin
    kolonlarinin hepsi dosyada yoksa (bolum kolonu yolda duruyorsa) "satir": butun satirlar okunur, her satir
    `hedef / satir` olasilikla secilir."""
    import math
    oran = float(hedef) / float(satir)
    dosyalar = _dosyalar(df) if dosyalar is None else list(dosyalar)
    bilgi = bilgi if isinstance(bilgi, dict) else {}

    def dosyadan(secilen):
        """Secilen dosyalardan orneklem (kolonlar veri setininkiyle ayni adlarla); okunamiyorsa / bossa None."""
        parca = _oturum(df).read.parquet(*secilen)
        dosya_kolon = dict((c.lower(), c) for c in parca.columns)
        if not all(c.lower() in dosya_kolon for c in df.columns):
            return None
        return parca.select(*[_kolon(dosya_kolon[c.lower()]).alias(c) for c in df.columns])
    donem, segment = _katman_kolonlari(df, katman)
    if dosyalar and (donem or segment):
        # KATMANLI: donem ve segment kolonlarina gore (yontem "katman"); olmazsa asagidaki duz secime dusulur
        try:
            from urllib.parse import unquote
            harita = _katman_haritasi(df, donem, segment)
            if harita:
                bilinen = set(dosyalar)
                harita = dict(((unquote(d) if d not in bilinen and unquote(d) in bilinen else d), h) for d, h in harita.items())
                secilen, rapor = katman_sec(harita, oran, en_az_dosya, donemli=bool(donem), segmentli=bool(segment))
                rapor.update(donem_kolon=" / ".join(donem), segment_kolon=list(segment))
                parca = dosyadan(secilen) if len(secilen) < len(harita) else df
                if parca is not None:
                    bilgi.update(katman=rapor, dosyalar=list(secilen))
                    return parca, "katman", len(secilen), len(harita)
        except Exception as e:      # pylint: disable=broad-except
            bilgi["katman_hata"] = hata_ozu(e)
    if dosyalar:
        k = max(int(en_az_dosya), int(math.ceil(len(dosyalar) * oran * 1.2)))
        if k * 2 <= len(dosyalar):
            try:
                secilen = _yayilmis(dosyalar, k)
                bilgi["dosyalar"] = list(secilen)
                parca = _oturum(df).read.parquet(*secilen)
                dosya_kolon = dict((c.lower(), c) for c in parca.columns)
                if all(c.lower() in dosya_kolon for c in df.columns):
                    parca = parca.select(*[_kolon(dosya_kolon[c.lower()]).alias(c) for c in df.columns])
                    n = int(parca.count())
                    if n > 0:
                        # secilen dosyalarin TAMAMI orneklemdir: hedef EN AZ satirdir, tam o sayiya seyreltilmez
                        # (dosyalar beklenenden buyukse orneklem hedeften fazla olur)
                        return parca, "dosya", k, len(dosyalar)
            except Exception:   # pylint: disable=broad-except
                pass
    return df.sample(False, oran, ORNEK_TOHUM), "satir", 0, len(dosyalar)


_ITILDI = re.compile(r"PushedAggregation: \[[^\]]")


def _dosya_olculeri(df, dosyalar, es_zamanli=ES_ZAMANLI, ilerle=None):
    """Tablonun TAMAMI icin, VERI OKUNMADAN (parquet dosyalarinin sonundaki bilgilerden) KESIN olculer:
    {kolon: {"n": dolu deger sayisi, "nan": True (bu tipte bos orani dosyadan alinmaz), "min", "max" | "t_min", "t_max"}}.
    Spark hesabi dosya bilgilerine INDIREBILIYORSA calisir (Spark 3.3+; plan denetlenir: indirilemeyen sorgu
    CALISTIRILMAZ, yoksa butun veriyi okurdu). En kucuk / en buyuk: DOSYA_ARALIK_TIPLERI; bir dosya parcasinda kolonun
    hepsi bossa dosyada aralik bilgisi olmaz, o kolonun araligi atlanir. ilerle(kac): sayimi alinan kolon sayisi."""
    from pyspark.sql import functions as F
    if not dosyalar:
        raise RuntimeError("veri setinin dosyaları listelenemedi")
    oturum = _oturum(df)
    ayar = oturum.conf
    def oku(anahtar):               # (varsayilan verilirse kayitli ayarin degeri donmez; bilinmeyen ayar hata verir)
        try:
            return ayar.get(anahtar)
        except Exception:           # pylint: disable=broad-except
            return None
    eski_v1, eski_itme = oku("spark.sql.sources.useV1SourceList"), oku("spark.sql.parquet.aggregatePushdown")
    if eski_itme is None:
        raise RuntimeError("bu Spark sürümü ölçüleri dosya bilgilerinden hesaplayamıyor (Spark 3.3 ve üstü gerekir)")
    try:
        ayar.set("spark.sql.sources.useV1SourceList", "avro,csv,json,kafka,orc,text")
        try:
            klasorler = sorted(set(d.rsplit("/", 1)[0] for d in dosyalar))
            parca = oturum.read.parquet(*klasorler)
            if set(str(d) for d in parca.inputFiles()) != set(dosyalar):    # klasorde veri setine ait olmayan dosya var
                parca = oturum.read.parquet(*dosyalar)
        finally:
            if eski_v1 is not None:
                ayar.set("spark.sql.sources.useV1SourceList", eski_v1)
        ayar.set("spark.sql.parquet.aggregatePushdown", "true")
        dosya_kolon = dict((c.lower(), c) for c in parca.columns)
        tip = dict((f.name, type(f.dataType).__name__) for f in parca.schema.fields)
        kolonlar = [(i, ad, dosya_kolon[ad.lower()]) for i, ad in enumerate(df.columns) if ad.lower() in dosya_kolon]
        if not kolonlar:
            raise RuntimeError("veri setinin kolonları dosyalarda bulunamadı")

        def sor(ifadeler):
            sorgu = parca.agg(*ifadeler)
            if not _ITILDI.search(sorgu._jdf.queryExecution().executedPlan().toString()):
                raise RuntimeError("Spark bu ölçüleri dosya bilgilerinden hesaplayamıyor (Spark 3.3 ve üstü gerekir)")
            return sorgu.collect()[0].asDict()

        r = sor([F.count(_kolon(d)).alias("k%d_n" % i) for i, _ad, d in kolonlar])
        olcu = {ad: {"n": int(r["k%d_n" % i] or 0)} for i, ad, _d in kolonlar}
        for _i, ad, d in kolonlar:
            # (metin: dosya bilgisi ici bos metni («») dolu sayar, bos orani buradan alinmaz)
            if tip[d] in DOSYA_NAN_TIPLERI or tip[d] in ("StringType", "CharType", "VarcharType"):
                olcu[ad]["nan"] = True
        if ilerle:
            ilerle(len(kolonlar))
        aralik = [(i, ad, d) for i, ad, d in kolonlar if tip[d] in DOSYA_ARALIK_TIPLERI and olcu[ad]["n"]]

        def aralik_ifade(grup):
            return [e for i, _ad, d in grup for e in (F.min(_kolon(d)).alias("k%d_min" % i), F.max(_kolon(d)).alias("k%d_max" % i))]

        def yaz(grup, r_):
            for i, ad, d in grup:
                en_k, en_b = r_["k%d_min" % i], r_["k%d_max" % i]
                if en_k is None or en_b is None:
                    continue
                if tip[d] == "DateType":
                    olcu[ad].update(t_min=str(en_k), t_max=str(en_b))
                elif _sayi(en_k) is not None and _sayi(en_b) is not None:
                    olcu[ad].update(min=_sayi(en_k), max=_sayi(en_b))
        if aralik:
            try:
                yaz(aralik, sor(aralik_ifade(aralik)))
            except Exception:       # pylint: disable=broad-except
                # bir kolonun bir dosya parcasinda aralik bilgisi yok: kolonlar tek tek denenir, bilgisi olmayan atlanir
                def tek(k):
                    def calis():
                        try:
                            yaz([k], sor(aralik_ifade([k])))
                        except Exception:       # pylint: disable=broad-except
                            pass
                    return calis
                _es_zamanli([tek(k) for k in aralik], es_zamanli)
        return olcu
    finally:
        ayar.set("spark.sql.parquet.aggregatePushdown", eski_itme)


def _sayimdan_ham(tur, satirlar):
    """Kolonun BUTUN degerlerinin sayimindan ([[deger metni, adet]]) ham olculeri: temel olculerle AYNI alanlar, hepsi
    KESIN (kolon ayrica taranmaz). Yalniz sayi ve metin kolonlari."""
    import math
    n = sum(int(a) for _d, a in satirlar)
    h = {"tur": tur, "n": int(n), "tekil": len(satirlar), "tekil_yaklasik": False, "sayim": [[d, int(a)] for d, a in satirlar]}
    if not n:
        return h
    if tur == "sayısal":
        v = [(float(d), int(a)) for d, a in satirlar]
        ort = math.fsum(x * a for x, a in v) / n
        h.update({"min": _sayi(min(x for x, _a in v)), "max": _sayi(max(x for x, _a in v)), "ort": _sayi(ort),
                  "std": _sayi(math.sqrt(math.fsum(a * (x - ort) ** 2 for x, a in v) / (n - 1))) if n > 1 else None,
                  "sifir": sum(a for x, a in v if x == 0), "negatif": sum(a for x, a in v if x < 0),
                  "tam": all(_sayi(x) is not None and x == math.floor(x) for x, _a in v)})
    else:
        v = [(str(d), int(a)) for d, a in satirlar]
        tarih = all(re.search(_TARIH_DESENI, m) for m, _a in v)
        h.update({"uz_min": float(min(len(m) for m, _a in v)), "uz_max": float(max(len(m) for m, _a in v)),
                  "uz_ort": math.fsum(len(m) * a for m, a in v) / n,
                  "kelime_ort": math.fsum((m.count(" ") + 1) * a for m, a in v) / n, "metin_tarih": bool(tarih)})
        if tarih:
            h.update({"t_min": min(m for m, _a in v), "t_max": max(m for m, _a in v)})
    return h


def _sayi_tarih_bicimi(en_kucuk, en_buyuk):
    """Tam sayi kolonunun en kucuk ve en buyuk degeri gecerli birer YYYYAAGG / YYYYAA ise "yyyymmdd" / "yyyymm"; degilse ""."""
    def gecerli(v, gunlu):
        try:
            v = int(v)
            if v != float(v):
                return False
            yil, ay, gun = (v // 10000, v // 100 % 100, v % 100) if gunlu else (v // 100, v % 100, 1)
            if not 1900 <= yil <= 2100:
                return False
            datetime.date(yil, ay, gun)
            return True
        except Exception:       # pylint: disable=broad-except
            return False
    if en_kucuk is None or en_buyuk is None:
        return ""
    if gecerli(en_kucuk, True) and gecerli(en_buyuk, True):
        return "yyyymmdd"
    if gecerli(en_kucuk, False) and gecerli(en_buyuk, False):
        return "yyyymm"
    return ""


def takvim_bicimi(h):
    """Kolonun ham olculerinden takvim bicimi: "tarih" (tarih tipi), "metin" (tarih yazili metin), "yyyymmdd" / "yyyymm"
    (tam sayi); tarih niteliginde degilse ""."""
    if not h.get("n"):
        return ""
    if h.get("tur") == "tarih":
        return "tarih"
    if h.get("tur") == "metin":
        return "metin" if h.get("metin_tarih") else ""
    if h.get("tur") == "sayısal" and h.get("tam"):
        return _sayi_tarih_bicimi(h.get("min"), h.get("max"))
    return ""


def _kaynak(df):
    """Isin Spark KAYNAGI (ekranda yazar: is az cekirdekle calisiyorsa yavasligin nedeni budur). Okunamayan alan yazilmaz."""
    k = {}
    try:
        sc = _oturum(df).sparkContext
        k["surum"], k["ana"], k["cekirdek"] = str(sc.version), str(sc.master), int(sc.defaultParallelism)
        for kod, ad in (("yurutucu_ayar", "spark.executor.instances"), ("yurutucu_cekirdek", "spark.executor.cores"),
                        ("yurutucu_bellek", "spark.executor.memory"), ("dinamik", "spark.dynamicAllocation.enabled"),
                        ("dinamik_en_cok", "spark.dynamicAllocation.maxExecutors")):
            v = sc.getConf().get(ad, None)
            if v is not None:
                k[kod] = str(v)
        try:
            k["yurutucu"] = max(0, int(sc._jsc.sc().getExecutorMemoryStatus().size()) - 1)
        except Exception:       # pylint: disable=broad-except
            pass
    except Exception:           # pylint: disable=broad-except
        pass
    return k


def spark_ozet(df, *konumlu, **adli):
    """_spark_ozet'i calistirir; calisan adimin GOREV ILERLEMESINI okuyan izleyici is parcacigi hesap bitince (hata
    verse de) durdurulur. Parametreler ve donus: _spark_ozet."""
    bitti = threading.Event()
    try:
        return _spark_ozet(df, *konumlu, _bitti=bitti, **adli)
    finally:
        bitti.set()


def _spark_ozet(df, kategori_tekil=250, kisisel=(), bildir=None, kimlik_esik=KIMLIK_ESIK, on_adimlar=(), es_zamanli=ES_ZAMANLI,
                ornek_satir=None, en_az_dosya=ORNEK_EN_AZ_DOSYA, yerel_en_cok=None, katman=None, tam_tarama=True, _bitti=None,
                filtre=None, kolonlar=None, turet=None, digerler=None):
    """Spark DataFrame -> {"satir", "sira", "hamlar": {ad: ham olculer}, "adimlar": [{"kod", "ad", "durum", "sure",
    "biten", "toplam"}]}. kisisel: degerleri SAYILMAYACAK (kisisel veri) kolon adlari. bildir(durum, zorla): o ana
    kadarki sonuc her adimda / kolon grubunda bildirilir (ayni yapida; "tam": False). on_adimlar: hesaptan ONCEKI
    adimlar (Spark oturumunun acilmasi gibi; suresiyle), listenin basina eklenir. ornek_satir: tablo bunun ORNEK_KAT
    katindan buyukse (COK BUYUK TABLO) sira soyledir:
      1) dosya bilgilerinden tablonun TAMAMI icin kesin olculer ("dosya": {kolon: {"n", "min", "max", ...}}; veri okunmaz);
      2) bu buyuklukte ORNEKLEMDEN ozet ("ornek": {"satir", "hedef", "yontem", "dosya", "toplam_dosya", "tamam", "hamlar"});
      3) orneklemde kategorik cikan kolonlarin BUTUN degerleri tablonun TAMAMINDAN (orneklem deger kacirabilir);
      4) kalan kolonlarin olculeri tablonun tamamindan ("hamlar"). tam_tarama False ise bu adim YAPILMAZ (orneklem
         tamamlandiysa): 16 milyar satirlik tabloda ortalama, sapma, yuzdelik ve farkli deger sayisi 100 milyon satirlik
         orneklemden yeterince yakindir; satir, bos orani, en kucuk / en buyuk (dosya bilgisinden), kategorik degerler ve
         takvim zaten tablonun tamamindandir. Sonucta "tam_tarama": False; kalan adimlar "atlandi".
    "kaynak": isin Spark kaynagi (cekirdek, yurutucu, dosya sayisi).
    yerel_en_cok: Spark YEREL kipte (kume yok) aciksa en cok bu kadar satirlik tablo hesaplanir (ustunde hata: hesap
    Spark'in acildigi makinenin islemcisini tuketirdi; webapp surecinden calistirmada kullanilir)."""
    from pyspark.sql import functions as F
    # YAPILANDIRMA: ozet YALNIZ on filtreyi saglayan satirlardan (filtre) ve YALNIZ calisilacak kolonlardan (kolonlar) hesaplanir.
    # suz: satir filtresi (butun kolonlar durur: filtre kolonu secim disinda olabilir); sec: kolon secimi. Hizli taramanin
    # dosyalari veri setinden AYRI okunur (_ornekle): ikisi ona da uygulanir. Filtre varken «dosya bilgilerinden kesin
    # olculer» adimi ATLANIR (dosya bilgisi dosyanin butun satirlarini anlatir).
    # YENI (TURETILEN) KOLONLAR (turet; fe_agent/duzenleme.py): kaynak kolonlardan hesaplanir ve tablonun kolonu gibi
    # ozetlenir; ON FILTREDEN ONCE eklenir (filtre yeni kolona bakabilir). Dosyalarda YOKTURLAR: dosya bilgileri adimi ve
    # hizli taramanin dosya okumasi yalniz kaynak kolonlarla calisir (fiz), yeni kolonlar okunan veriye sonradan eklenir.
    # BASKA TABLODAN ALINAN KOLON da yeni kolondur ("tur": "ekle"): oteki tablo digerler(tablo adi) ile istenir (left join).
    ham_df = df
    filtre = list(filtre or [])
    turet = [t_ for t_ in (turet or []) if isinstance(t_, dict) and t_.get("ad")]
    # «Karsiligi olmayan satirlari cikar» secili baska tablodan kolon alma SATIR AZALTIR: dosya bilgileri icin filtre sayilir.
    dar = any(t_.get("tur") == "ekle" and t_.get("yalniz_eslesen") for t_ in turet)

    def turet_ekle(veri):
        if not turet:
            return veri
        from fe_agent import duzenleme
        var = set(c.lower() for c in veri.columns)
        return duzenleme.spark_uygula(veri, [t_ for t_ in turet if t_["ad"].lower() not in var], digerler)

    def fiz(veri):                  # yalniz KAYNAK kolonlar (dosyalarda olanlar)
        return veri.select(*[_kolon(c) for c in ham_df.columns]) if turet else veri
    istenen = set(str(k).lower() for k in (kolonlar or []))
    ozet_kolon = [c for c in turet_ekle(ham_df).columns if not istenen or c.lower() in istenen]

    def suz(veri):
        veri = turet_ekle(veri)
        if not filtre:
            return veri
        from fe_agent import on_filtre
        kosul = on_filtre.spark_kosul(veri, filtre)
        return veri if kosul is None else veri.where(kosul)

    def sec(veri):
        return bos_metin(veri if len(ozet_kolon) == len(veri.columns) else veri.select(*[_kolon(c) for c in ozet_kolon]))
    df = sec(suz(ham_df))
    alanlar = [(str(f.name), _tur(f.dataType)) for f in df.schema.fields]
    kilit = threading.Lock()
    durum = {"satir": None, "sira": [ad for ad, _t in alanlar], "hamlar": {ad: {"tur": tur} for ad, tur in alanlar},
             "adimlar": [dict(a) for a in on_adimlar] + [{"kod": k, "ad": a, "durum": "bekliyor", "sure": None, "biten": 0, "toplam": 0}
                                                       for k, a in ADIMLAR],
             "filtreli": bool(filtre) or dar}
    adim = {a["kod"]: a for a in durum["adimlar"]}
    # GOREV ILERLEMESI: calisan adimin Spark isleri adima ozel bir IS GRUBUNDA calisir; izleyici is parcacigi grubun
    # biten / toplam gorev sayisini GOREV_ARASI_SN'de bir okuyup adima yazar ("gorev": {"biten", "toplam", "gecen", "tam"}).
    # Uzun adimda (16 milyar satirlik taramada saatler) kolon sayaci grup bitene kadar artmaz; isin ilerledigi buradan gorulur.
    calisan = {"kod": None, "grup": None}
    kosu_adi = "amp_ozet_%d_%d" % (int(time.time() * 1000), id(durum) % 100000)
    try:
        sc = _oturum(df).sparkContext
    except Exception:           # pylint: disable=broad-except
        sc = None

    def grupla():
        """Calisan adimin is grubunu, cagrildigi is parcacigina baglar (her Spark isinden once)."""
        g = calisan["grup"]
        if sc is not None and g:
            try:
                sc.setJobGroup(g, str(adim[calisan["kod"]]["ad"])[:120])
            except Exception:       # pylint: disable=broad-except
                pass

    def haber(zorla=False):
        if bildir:
            with kilit:
                kopya = json.loads(json.dumps(durum, default=str))
            for x in kopya["adimlar"]:
                x.pop("_bas", None)
                x.pop("_is", None)
            bildir(kopya, zorla)

    def baslat(kod, toplam, is_sayisi=1):
        """is_sayisi: adimin es zamanli calistiracagi Spark isi sayisi (kalan sure tahmini yalniz hepsi basladiysa yazilir)."""
        with kilit:
            adim[kod].pop("gorev", None)
            adim[kod].update(durum="calisiyor", toplam=toplam, biten=0, _bas=time.time(), _is=int(is_sayisi))
            calisan.update(kod=kod, grup="%s_%s" % (kosu_adi, kod))
        haber(True)

    def birak(kod):
        if calisan["kod"] == kod:
            calisan.update(kod=None, grup=None)
        adim[kod].pop("gorev", None)
        adim[kod].pop("_is", None)

    def bitir(kod):
        kaynak = _kaynak(df)            # yurutucu sayisi is ilerledikce degisebilir (dinamik kaynak): her adim sonunda yenilenir
        with kilit:
            a = adim[kod]
            a.update(durum="bitti", sure=round(time.time() - a.pop("_bas", time.time()), 1))
            birak(kod)
            durum["kaynak"] = dict(durum.get("kaynak") or {}, **kaynak)
        haber(True)

    def atla(kod, neden, ipucu=None):
        """Adim atlanir. ipucu verildiyse BILEREK atlanmistir (hata degil): neden kisa yazilir, ipucu aciklamasidir."""
        with kilit:
            adim[kod].pop("_bas", None)
            birak(kod)
            adim[kod].update(durum="atlandi", sure=None)
            adim[kod]["not"] = str(neden)[:300]
            if ipucu:
                adim[kod].update(bilerek=True, ipucu=str(ipucu)[:400])
        haber(True)

    def gorev_izle():
        """Her GOREV_ARASI_SN'de: calisan adimin gorev ilerlemesi okunur ve ilerleme HER DURUMDA bildirilir (NABIZ: is
        yasiyorsa ilerleme dosyasi bu aralikla yenilenir; webapp yenilenmediginden isin durdugunu anlar)."""
        while not _bitti.wait(GOREV_ARASI_SN):
            with kilit:
                kod, grup = calisan["kod"], calisan["grup"]
            try:
                biten, toplam = gorev_oku(sc, grup) if kod else (0, 0)
            except Exception:       # pylint: disable=broad-except   (ilerleme okunamadi diye hesap durmaz)
                biten, toplam = 0, 0
            with kilit:
                a = adim.get(kod) if kod else None
                if a and calisan["kod"] == kod and toplam:
                    a["gorev"] = {"biten": biten, "toplam": toplam, "gecen": round(time.time() - a.get("_bas", time.time()), 1),
                                  "tam": int(a.get("_is") or 1) <= max(1, int(es_zamanli))}      # tam: adimin butun isleri basladi
            haber(True)

    if bildir and sc is not None and _bitti is not None:
        durum["nabiz_sn"] = GOREV_ARASI_SN          # (webapp: bu is ilerlemesini bu aralikla yazar)
        izleyici = threading.Thread(target=gorev_izle, name="amp-ozet-gorev")
        izleyici.daemon = True
        izleyici.start()

    def adim_ekle(sonra, yeniler):
        """Adim listesine, `sonra` kodlu adimin ARDINA yeni adimlar ekler (sonra None: "temel" adimindan ONCE)."""
        with kilit:
            kodlar = [a["kod"] for a in durum["adimlar"]]
            yer = kodlar.index(sonra) + 1 if sonra else kodlar.index("temel")
            for n_, (k, a) in enumerate(yeniler):
                yeni = {"kod": k, "ad": a, "durum": "bekliyor", "sure": None, "biten": 0, "toplam": 0}
                durum["adimlar"].insert(yer + n_, yeni)
                adim[k] = yeni

    def ilerle(kod, kac):
        with kilit:
            adim[kod]["biten"] += kac
        haber()

    # 1) SATIR SAYISI
    baslat("satir", 1)
    satir = int(df.count())
    with kilit:
        durum["satir"] = satir
        adim["satir"]["biten"] = 1
    bitir("satir")
    if yerel_en_cok and satir > yerel_en_cok and str(_kaynak(df).get("ana") or "").startswith("local"):
        raise RuntimeError("Spark yalnız yerel kipte açıldı (küme yapılandırması yok); %d satırlık tablo webapp'in çalıştığı "
                           "sunucuda hesaplanmaz (yerel kipte en çok %d satır)." % (satir, yerel_en_cok))

    tum_sirali = list(enumerate(alanlar))

    def say(veri, ad, tur):
        """Kolonun butun degerlerinin sayimi: [[deger metni, adet]]; farkli deger sayisi siniri asiyorsa None."""
        c = _kolon(ad)
        dolu = c.isNotNull() & ~F.isnan(c.cast("double")) if tur == "sayısal" else c.isNotNull()
        sayim = veri.where(dolu).groupBy(c.alias("d_")).count().limit(kategori_tekil + 1)
        deger = F.col("d_").cast("double") if tur == "sayısal" else F.col("d_")
        satirlar = sayim.select(deger.cast("string").alias("d"), "count").collect()
        return None if len(satirlar) > kategori_tekil else [[x["d"], int(x["count"])] for x in satirlar]

    def gecis(veri, hamlar, on, satir_bildi, hazir=(), bilinen=None):
        """Verilen veride (tablonun TAMAMI ya da ORNEKLEM) 2-4. adimlar. hamlar yerinde dolar; adim kodlari `on` on
        ekiyle. satir_bildi(n): verinin satir sayisi (toplamalardan; orneklemin GERCEK buyuklugu buradan).
        hazir: olculeri ONCEDEN kesinlesmis kolonlar (degerleri tablonun tamamindan sayilmis kategorikler): taranmaz.
        bilinen: HIZLI TARAMANIN olculeri (cok buyuk tablonun tam taramasinda): taramayi ucuzlatir, SONUCU degistirmez.
          - hizli taramada tarih olmayan degeri gorulen metin kolonunda tarih deseni ve en kucuk / en buyuk metin aranmaz;
          - yaklasik farkli deger sayisi TEKIL_PAY_TAM hata payiyla sayilir."""
        sirali = [x for x in tum_sirali if x[1][0] not in hazir]
        tekil_pay = TEKIL_PAY_TAM if bilinen else TEKIL_PAY

        def tarih_degil(ad, tur):
            b = (bilinen or {}).get(ad) or {}
            return tur == "metin" and b.get("tur") == "metin" and bool(b.get("n")) and not b.get("metin_tarih")
        # 2) TEMEL OLCULER VE FARKLI DEGER SAYISI (kolon gruplari es zamanli)
        gruplar_ = [sirali[b:b + GRUP_KOLON] for b in range(0, len(sirali), GRUP_KOLON)]
        baslat(on + "temel", len(sirali), len(gruplar_))

        def temel(grup):
            def calis():
                ifadeler = [F.count(F.lit(1)).alias("satir_")]
                for i, (ad, tur) in grup:
                    ifadeler += [ifade.alias(sonuc) for sonuc, ifade in _ifadeler(i, ad, tur, tekil_pay, tarih_degil(ad, tur))]
                r = veri.agg(*ifadeler).collect()[0].asDict()
                with kilit:
                    if satir_bildi:
                        satir_bildi(int(r["satir_"] or 0))
                    for i, (ad, tur) in grup:
                        hamlar[ad] = _ham(i, tur, r)
                ilerle(on + "temel", len(grup))
            return calis
        _es_zamanli([temel(g) for g in gruplar_], es_zamanli, grupla)
        for _i, (ad, _tur_) in sirali:          # kolonun ne oldugu: kimlik benzeri sayi kolonunda dagilim olculeri hesaplanmaz
            neden = _kimlik_mi(ad, hamlar[ad], kategori_tekil * ADAY_PAY, kimlik_esik)
            if neden:
                hamlar[ad]["kimlik"] = neden
        bitir(on + "temel")

        # 3) KATEGORIK ADAYLARININ BUTUN DEGERLERI (kolon basina tek sayim; kesin)
        yasak = set(str(k) for k in (kisisel or ()))
        adaylar = [ad for _i, (ad, _t) in sirali if ad not in yasak and _aday_mi(hamlar[ad], kategori_tekil)]
        baslat(on + "dagilim", len(adaylar), len(adaylar))

        def dagilim(ad):
            def calis():
                satirlar = say(veri, ad, hamlar[ad].get("tur"))
                with kilit:
                    if satirlar is not None:                # sinirin ustunde degeri cikan kolon kategorik degildir
                        hamlar[ad].update(tekil=len(satirlar), tekil_yaklasik=False, sayim=satirlar)
                ilerle(on + "dagilim", 1)
            return calis
        _es_zamanli([dagilim(ad) for ad in adaylar], es_zamanli, grupla)
        bitir(on + "dagilim")

        # 4) YUZDELIKLER: yalniz kategorik olmayan ve kimlik benzeri olmayan sayi kolonlari
        olcu = [(i, ad) for i, (ad, tur) in sirali
                if tur == "sayısal" and hamlar[ad].get("n") and not hamlar[ad].get("kimlik") and "sayim" not in hamlar[ad]]
        for ad, tur in alanlar:
            if tur == "sayısal" and hamlar[ad].get("n") and ad not in set(a for _i, a in olcu):
                hamlar[ad]["yuzdelik_yok"] = "kimlik" if hamlar[ad].get("kimlik") else "kategorik"
        yuzde_gruplar = [olcu[b:b + GRUP_KOLON] for b in range(0, len(olcu), GRUP_KOLON)]
        baslat(on + "yuzdelik", len(olcu), len(yuzde_gruplar))

        def yuzdelik(grup):
            def calis():
                ifadeler = [e.alias(s_) for s_, e in (_yuzdelik_ifadesi(i, ad) for i, ad in grup)]
                r = veri.agg(*ifadeler).collect()[0].asDict()
                with kilit:
                    for i, ad in grup:
                        q = r["k%d_yuzde" % i] or []
                        hamlar[ad].update(yuzdelik={a: _sayi(q[j]) for j, (_o, a) in enumerate(YUZDELIKLER) if j < len(q)}, yaklasik=True)
                ilerle(on + "yuzdelik", len(grup))
            return calis
        _es_zamanli([yuzdelik(g) for g in yuzde_gruplar], es_zamanli, grupla)
        bitir(on + "yuzdelik")

    def takvim_say(ad, bicim):
        """Kolonun gun (ya da donem) basina satir sayisi: [[anahtar metni, adet, saat bilgisi olan satir]]; farkli deger
        sayisi TAKVIM_EN_COK'u asiyorsa None. Anahtar: tarih / metin -> "YYYY-AA-GG"; tam sayi -> sayinin kendisi (ayristirma
        webapp tarafinda, kodla; gecersiz degerler orada ayrilir)."""
        c = _kolon(ad)
        if bicim == "tarih":
            anahtar, saatli = F.to_date(c).cast("string"), F.when(F.date_format(c.cast("timestamp"), "HH:mm:ss") != "00:00:00", 1).otherwise(0)
        elif bicim == "metin":
            m = c.cast("string")
            anahtar, saatli = F.substring(m, 1, 10), F.when((F.length(m) > 10) & (F.substring(m, 12, 8) != "00:00:00"), 1).otherwise(0)
        else:
            anahtar, saatli = c.cast("long").cast("string"), F.lit(0)
        sayim = df.where(c.isNotNull()).groupBy(anahtar.alias("g_")).agg(F.count(F.lit(1)).alias("n_"), F.sum(saatli).alias("s_")).limit(TAKVIM_EN_COK + 1)
        satirlar = sayim.collect()
        if len(satirlar) > TAKVIM_EN_COK:
            return None
        return [[x["g_"], int(x["n_"]), int(x["s_"] or 0)] for x in satirlar if x["g_"] is not None]

    def takvim_adimi(kaynak_hamlar, atla_kolonlar=()):
        """Tarih niteligindeki kolonlarin takvimi, tablonun TAMAMINDAN. kaynak_hamlar: hangi kolonun tarih niteliginde
        oldugunun okundugu olculer (orneklem ya da tamami). Degerleri zaten sayilmis (kategorik) kolonlar taranmaz."""
        adaylar = [(ad, takvim_bicimi(kaynak_hamlar.get(ad) or {})) for ad, _t in alanlar
                   if ad not in atla_kolonlar and "sayim" not in (kaynak_hamlar.get(ad) or {})]
        adaylar = [(ad, b) for ad, b in adaylar if b]
        baslat(TAKVIM_ADIM[0], len(adaylar), len(adaylar))

        def is_(ad, bicim):
            def calis():
                try:
                    gunler = takvim_say(ad, bicim)
                    with kilit:
                        durum.setdefault("takvim", {})[ad] = {"bicim": bicim, "gunler": gunler} if gunler is not None else {"bicim": bicim, "cok": True}
                except Exception as e:      # pylint: disable=broad-except   (bir kolonun takvimi cikmadi diye ozet durmaz)
                    with kilit:
                        durum.setdefault("takvim", {})[ad] = {"bicim": bicim, "hata": str(e).split("\n")[0][:200]}
                ilerle(TAKVIM_ADIM[0], 1)
            return calis
        _es_zamanli([is_(ad, b) for ad, b in adaylar], es_zamanli, grupla)
        bitir(TAKVIM_ADIM[0])

    def iliski_adimi(tanim, sonra, veri, veri_satir, kaynak, neden=None):
        """KOLONLAR ARASI ILISKILER: `veri`den (hizli taramanin okudugu satirlar ya da tablo) RASTGELE satir alinir,
        surucuye getirilir ve iliskiler Python ile olculur (durum["iliski"]). veri_satir: verinin satir sayisi (secim
        orani buna gore). neden (kisa, ipucu): adim BILEREK atlanir. Adim HICBIR durumda isi durdurmaz: hata verirse
        nedeniyle atlanir."""
        kod = tanim[0]
        try:
            adim_ekle(sonra, (tanim,))
            if neden:
                atla(kod, *neden)
                return
            import pandas as pd
            from fe_agent import kolon_iliski
            baslat(kod, 1)
            kol = [ad for ad, _t in alanlar][:kolon_iliski.KOLON_EN_COK]
            sinir = kolon_iliski.satir_siniri(len(kol))
            toplam = int(veri_satir or 0)
            parca = veri.select(*[_kolon(c) for c in kol])
            hepsi = 0 < toplam <= sinir                 # (kucuk tablo: secim yok, tablonun tamami)
            if not hepsi:
                parca = parca.sample(False, min(1.0, float(sinir) / float(toplam)) if toplam else 1.0, ORNEK_TOHUM)
            grupla()
            # (limit: satir sayisi tahmini yanlissa surucuye sinirsiz satir gelmesin; secim oraniyla beklenen sayi sinirdir)
            satirlar = parca.limit(int(sinir * 1.1) + 1).collect()
            if not satirlar:
                raise RuntimeError("rastgele satır alınamadı")
            sonuc = kolon_iliski.kur(pd.DataFrame([list(r) for r in satirlar], columns=kol),
                                     "tamami" if hepsi and kaynak == "tablo" and len(satirlar) >= toplam else "rastgele", kaynak=kaynak, filtreli=bool(filtre) or dar)
            with kilit:
                durum["iliski"] = sonuc
                adim[kod]["biten"] = 1
            bitir(kod)
        except Exception as e:      # pylint: disable=broad-except
            try:
                atla(kod, hata_ozu(e, 300))
            except Exception:       # pylint: disable=broad-except   (adim listeye eklenemediyse: sessizce gecilir)
                pass

    # COK BUYUK TABLO: (1) dosya bilgilerinden kesin olculer, (2) orneklemden ozet, (3) kategoriklerin butun degerleri
    # tablonun tamamindan, (4) kalan olculer tablonun tamamindan. (1)-(3) herhangi bir nedenle basarisiz olursa is
    # DURMAZ: o adim atlanir, tablonun tamami hesaplanir.
    hazir = set()
    orneklem_yeter = False
    orn = None
    if ornek_satir and satir > ornek_satir * ORNEK_KAT:
        with kilit:
            durum["tam_tarama"] = bool(tam_tarama)
        dosyalar = _dosyalar(ham_df)
        with kilit:
            durum["kaynak"] = dict(durum.get("kaynak") or {}, dosya=len(dosyalar))
        adim_ekle("satir", (DOSYA_ADIM,) + ORNEK_ADIMLAR)
        if filtre or dar:
            atla("dosya", *(FILTRE_ATLAMA if filtre else DAR_ATLAMA))
        else:
            try:
                baslat("dosya", 0)          # (iki kisa sorgu: kolon ilerlemesi yazilmaz, yaniltir)
                olcu = _dosya_olculeri(df.select(*[_kolon(c) for c in ozet_kolon if c in ham_df.columns]) if turet else df, dosyalar, es_zamanli)
                with kilit:
                    durum["dosya"] = olcu
                bitir("dosya")
            except Exception as e:      # pylint: disable=broad-except
                atla("dosya", str(e).split("\n")[0])
        orn = None
        try:
            baslat("o_hazirlik", 1)
            ob = {}
            # (hizli tarama: dosyalar SUZULMUS ama butun kolonlu veriden secilir; secilen dosyalar AYRI okundugu icin filtre ve
            #  kolon secimi sonuca yeniden uygulanir. satir filtreli sayidir: secilecek dosya orani hedef / filtreli satir)
            ornek_df, yontem, dosya, toplam_dosya = _ornekle(fiz(suz(ham_df)), satir, ornek_satir, en_az_dosya, dosyalar, katman=katman, bilgi=ob)
            ornek_df = sec(suz(ornek_df))
            # katman: donem / segment dokumu (katmanli secimde); dosyalar: orneklemin dosyalari (fiziksel orneklem veri seti icin)
            orn = {"satir": None, "hedef": int(ornek_satir), "yontem": yontem, "dosya": dosya, "toplam_dosya": toplam_dosya,
                   "tamam": False, "hamlar": {ad: {"tur": tur} for ad, tur in alanlar}, "katman": ob.get("katman"),
                   "katman_hata": ob.get("katman_hata") or "", "dosyalar": ob.get("dosyalar") if yontem != "satir" else None}
            with kilit:
                durum["ornek"] = orn
                adim["o_hazirlik"]["biten"] = 1
            bitir("o_hazirlik")
            gecis(ornek_df, orn["hamlar"], "o_", lambda n: orn.update(satir=n))
            with kilit:
                orn["tamam"] = True
            haber(True)
        except Exception as e:      # pylint: disable=broad-except
            orn = None
            with kilit:
                durum["ornek"] = None
                durum["ornek_hata"] = str(e)[:500]
            for k, _a in ORNEK_ADIMLAR:
                if adim[k]["durum"] != "bitti":
                    atla(k, str(e).split("\n")[0])
        erken = [(ad, tur) for ad, tur in alanlar if orn and isinstance(orn["hamlar"][ad].get("sayim"), list)]
        if erken:
            adim_ekle(None, (ERKEN_ADIM,))
            with kilit:
                adim["dagilim"]["ad"] = KALAN_DAGILIM_ADI
            baslat(ERKEN_ADIM[0], len(erken), len(erken))

            def erken_say(ad, tur):
                def calis():
                    satirlar = say(df, ad, tur)
                    if satirlar is not None:
                        h = _sayimdan_ham(tur, satirlar)
                        if _aday_mi(h, kategori_tekil):     # tamaminda da kategorik: olculeri kesinlesti, bir daha taranmaz
                            with kilit:
                                durum["hamlar"][ad] = h
                                hazir.add(ad)
                    ilerle(ERKEN_ADIM[0], 1)
                return calis
            _es_zamanli([erken_say(ad, tur) for ad, tur in erken], es_zamanli, grupla)
            bitir(ERKEN_ADIM[0])
        if orn:
            # TAKVIM de oteki tam tarama adimlarindan ONCE (pencereleri kurmak icin gereken bilgi): hangi kolonun tarih
            # niteliginde oldugu orneklemden okunur
            adim_ekle(None, (TAKVIM_ADIM,))
            takvim_adimi(orn["hamlar"], hazir)
            # KOLONLAR ARASI ILISKILER de tam taramadan ONCE: hizli taramanin okudugu satirlardan rastgele secilir
            iliski_adimi(ILISKI_HIZLI_ADIM, TAKVIM_ADIM[0], ornek_df, orn.get("satir") or ornek_satir, "hizli")
        if orn and not tam_tarama:
            # TAM TARAMA ISTENMEDI: orneklem tamam, kategorikler ve takvim tablonun tamamindan sayildi -> is burada biter
            orneklem_yeter = True
            with kilit:
                for k_, _a in ADIMLAR:
                    if k_ != "satir" and adim[k_]["durum"] == "bekliyor":
                        adim[k_].update(durum="atlandi", sure=None, bilerek=True, ipucu=TAM_TARAMA_ATLAMA[1])
                        adim[k_]["not"] = TAM_TARAMA_ATLAMA[0]
            haber(True)
    if not orneklem_yeter:
        # (hizli tarama tamamlandiysa olculeri tam taramayi ucuzlatir: bkz. gecis, bilinen)
        gecis(df, durum["hamlar"], "", None, hazir, bilinen=orn["hamlar"] if orn and orn.get("tamam") else None)
    if TAKVIM_ADIM[0] not in adim:          # (kucuk tablo ya da orneklem alinamadi: takvim olculerden sonra)
        with kilit:
            yeni = {"kod": TAKVIM_ADIM[0], "ad": TAKVIM_ADIM[1], "durum": "bekliyor", "sure": None, "biten": 0, "toplam": 0}
            durum["adimlar"].append(yeni)
            adim[TAKVIM_ADIM[0]] = yeni
        takvim_adimi(durum["hamlar"])
    if ILISKI_HIZLI_ADIM[0] not in adim:
        # (kucuk tablo: tablodan rastgele satir. COK BUYUK tabloda hizli tarama yapilamadiysa adim BILEREK atlanir:
        #  rastgele satir icin tablonun tamami bir kez daha okunmaz)
        cok_buyuk = bool(ornek_satir and satir > ornek_satir * ORNEK_KAT)
        iliski_adimi(ILISKI_ADIM, TAKVIM_ADIM[0], df, satir, "tablo", neden=ILISKI_ATLAMA if cok_buyuk else None)
    # ILISKILERIN TABLONUN TAMAMINDA SAYILMASI: secilen satirlarda bulunan bulgular butun satirlarda yeniden sayilir
    il = durum.get("iliski")
    if isinstance(il, dict) and il.get("yontem") == "rastgele" and il.get("bulgular"):
        kod = ILISKI_TAM_ADIM[0]
        try:
            adim_ekle([a_["kod"] for a_ in durum["adimlar"]][-1], (ILISKI_TAM_ADIM,))
            if orneklem_yeter:
                atla(kod, *ILISKI_TAM_ATLAMA)
            else:
                from fe_agent import iliski_tam
                baslat(kod, len(il["bulgular"]))
                bilgi = iliski_tam.dogrula(df, il["bulgular"], once=grupla)
                with kilit:
                    il["tam_satir"] = satir
                    il["tam_sayim"] = bilgi
                    adim[kod]["biten"] = int(bilgi["sayilan"])
                bitir(kod)
        except Exception as e:      # pylint: disable=broad-except
            try:
                atla(kod, hata_ozu(e, 300))
            except Exception:       # pylint: disable=broad-except
                pass
    with kilit:
        return json.loads(json.dumps(durum, default=str))


# ===========================================================================
# DATAIKU RECIPE GIRISI
# ===========================================================================
def _istek():
    """Webapp'in isi baslatmadan once yazdigi proje degiskeni."""
    import dataiku
    try:
        ham = (dataiku.get_custom_variables() or {}).get(ISTEK_DEGISKENI)
    except Exception:           # pylint: disable=broad-except
        return {}
    if isinstance(ham, dict):
        return ham
    try:
        return json.loads(ham) if ham else {}
    except Exception:           # pylint: disable=broad-except
        return {}


def sonuc_yolu(veri_seti):
    return "/%s/%s" % (veri_seti, OZET_DOSYA)


def adim_yolu(veri_seti):
    """Hesap surerken o ana kadarki sonuc ve adim sureleri (webapp yoklar)."""
    return "/%s/ozet_adim.json" % veri_seti


def hata_yolu(veri_seti):
    """Recipe'in Python kodu hata verirse traceback'i buraya yazar (webapp nedeni Dataiku gunlugune bagli kalmadan okur)."""
    return "/%s/ozet_hata.json" % veri_seti


# ===========================================================================
# KIMLIK ICI PROFIL: secilen tekil kimlik icin HER KOLON kimlik icinde SABIT mi, DEGISIYOR mu; kimlik basina kac satir var.
# «Tabloyu kimlik basina tek satira indirmek icin hangi kolonlar ozetlenmeli» sorusunun OLCUMU (dil modeline sorulmaz).
# Tek gecis: kimlige gore gruplanir, her kolonun en kucuk ve en buyuk degeri alinir; ikisi farkliysa o kimlikte kolonun
# birden cok farkli degeri vardir (farkli deger SAYMAK gerekmez: ucuzdur). Sonuc SAYILARDIR; paylari webapp kodu hesaplar.
# ===========================================================================
PROFIL_DOSYA = "kimlik_profil.json"
PROFIL_OLCULEMEYEN = ("array", "map", "struct", "binary")      # en kucuk / en buyuk alinamayan tipler (olculmez, adi bildirilir)


def profil_yolu(veri_seti):
    return "/%s/%s" % (veri_seti, PROFIL_DOSYA)


def kimlik_profili(df, kimlik, kolonlar=None):
    """{"kimlik": [kolonlar], "kimlik_sayisi", "satir", "cok_satirli": birden cok satiri olan kimlik sayisi, "satir_medyan",
    "satir_p95", "satir_en_cok", "kolon": {ad: {"degisen": kolonun birden cok farkli (dolu) degeri olan kimlik sayisi,
    "kismen_bos": kolonu bazi satirlarda bos, bazilarinda dolu olan kimlik sayisi}}, "olculemeyen": [kolon adlari]}.
    kolonlar: yalniz bunlar olculur (verilmezse kimlik disindaki butun kolonlar). Kimligi bos satirlar tek kimlik sayilir."""
    from pyspark.sql import functions as F
    ad = dict((c.lower(), c) for c in df.columns)
    eksik = [str(k) for k in kimlik or [] if str(k).lower() not in ad]
    if not kimlik or eksik:
        raise RuntimeError("Tekil kimlik kolonu tabloda yok: %s" % (", ".join(eksik) or "seçilmemiş"))
    kim = [ad[str(k).lower()] for k in kimlik]
    tip = dict((c, t.lower()) for c, t in df.dtypes)
    secili = set(str(k).lower() for k in kolonlar) if kolonlar else None
    aday = [c for c in df.columns if c not in kim and (secili is None or c.lower() in secili)]
    olc = [c for c in aday if not tip[c].startswith(PROFIL_OLCULEMEYEN)]
    q = lambda c: F.col("`%s`" % c.replace("`", "``"))         # noqa: E731
    ifade = [F.count(F.lit(1)).alias("n__")]
    for i, c in enumerate(olc):
        ifade += [F.min(q(c)).alias("a%d__" % i), F.max(q(c)).alias("b%d__" % i), F.count(q(c)).alias("d%d__" % i)]
    g = df.groupBy(*[q(c) for c in kim]).agg(*ifade)
    ust = [F.count(F.lit(1)).alias("kimlik"), F.sum("n__").alias("satir"), F.sum(F.when(F.col("n__") > 1, 1).otherwise(0)).alias("cok"),
           F.max("n__").alias("enb"), F.expr("percentile_approx(n__, array(0.5, 0.95), 10000)").alias("yuz")]
    for i in range(len(olc)):
        a, b, dolu = F.col("a%d__" % i), F.col("b%d__" % i), F.col("d%d__" % i)
        ust += [F.sum(F.when(a != b, 1).otherwise(0)).alias("v%d" % i),
                F.sum(F.when((dolu > 0) & (dolu < F.col("n__")), 1).otherwise(0)).alias("k%d" % i)]
    r = g.agg(*ust).collect()[0]
    yuz = list(r["yuz"] or [])
    return {"kimlik": kim, "kimlik_sayisi": int(r["kimlik"] or 0), "satir": int(r["satir"] or 0), "cok_satirli": int(r["cok"] or 0),
            "satir_medyan": int(yuz[0]) if len(yuz) > 0 else None, "satir_p95": int(yuz[1]) if len(yuz) > 1 else None,
            "satir_en_cok": int(r["enb"] or 0),
            "kolon": dict((c, {"degisen": int(r["v%d" % i] or 0), "kismen_bos": int(r["k%d" % i] or 0)}) for i, c in enumerate(olc)),
            "olculemeyen": [c for c in aday if c not in olc]}


# ===========================================================================
# KOLONLAR ARASI BULGULARIN TABLONUN TAMAMINDA SAYILMASI, TEK BASINA («iliski» modu; fe_agent/iliski_tam.py).
# Kolon ozeti isi bu sayimi yalniz TAM TARAMADA yapar. Bulgular hizli taramadan / rastgele satirlardan geldiyse (ya da bir
# bulgu o sirada sayilamadiysa) sayim icin butun ozeti yeniden hesaplamak gerekmesin diye bu mod yalniz sayimi yapar: tablo
# BIR kez okunur (yalniz bulgularin kolonlari), basit bulgular tek toplama sorgusunda, birebir / belirliyor bulgulari
# ikinci sorguda sayilir. Tablo, ozet isiyle AYNI sirayla hazirlanir (yeni kolonlar -> on filtre). Ozetin dosyalarina dokunulmaz.
# ===========================================================================
ILISKI_DOSYA = "iliski_tam.json"


def iliski_yolu(veri_seti):
    return "/%s/%s" % (veri_seti, ILISKI_DOSYA)


def _iliski_recetesi(df, istek, klasor, veri_ad, kosu, baslangic, t0, digerler=None):
    from fe_agent import iliski_tam, on_filtre
    sonuc = {"kosu_id": kosu, "_baslangic": baslangic}
    try:
        bulgular = [dict(b) for b in (istek.get("bulgular") or []) if isinstance(b, dict)]
        tarif = istek.get("kirilim") if isinstance(istek.get("kirilim"), dict) else None     # (segment / hedef / donem kirilimi; ayni iste)
        if not bulgular and not tarif:
            raise RuntimeError("Sayılacak bulgu yok.")
        turet = [t_ for t_ in (istek.get("turet") or []) if isinstance(t_, dict) and t_.get("ad")]
        if turet:
            from fe_agent import duzenleme
            var_ = set(c.lower() for c in df.columns)
            df = duzenleme.spark_uygula(df, [t_ for t_ in turet if t_["ad"].lower() not in var_], digerler)
        filtre = istek.get("filtre") if isinstance(istek.get("filtre"), list) else []
        kosul = on_filtre.spark_kosul(df, filtre)
        if kosul is not None:
            df = df.where(kosul)
        bilgi = iliski_tam.dogrula(df, bulgular) if bulgular else {"sayilan": 0, "sayilamayan": 0, "sorgu": 0, "satir": None}
        sonuc.update({"bulgular": [{"tur": b.get("tur"), "kolonlar": list(b.get("kolonlar") or []), "gosterim": b.get("gosterim") or "",
                                    "tam": b.get("tam")} for b in bulgular],
                      "satir": bilgi.get("satir"), "sayim": bilgi, "filtreli": bool(filtre)})
        if tarif:
            # KIRILIM: bulgularin sayimi basarisiz olsa da kirilim denenir; kirilim hesaplanamazsa nedeni yazilir (sayim durur)
            try:
                sonuc["kirilim"] = iliski_tam.kirilim(df, tarif)
                if sonuc.get("satir") is None:
                    sonuc["satir"] = sonuc["kirilim"].get("satir")
            except Exception as e:      # pylint: disable=broad-except
                sonuc["kirilim_hata"] = str(e).split("\n")[0][:300]
                if not bulgular:
                    raise
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = hata_metni(e)
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc.update({"gecen": round(time.time() - t0, 1), "_bitis": datetime.datetime.now().isoformat()})
    klasor.upload_stream(iliski_yolu(veri_ad), json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])


# ---------------------------------------------------------------------------
# YORUMUN SATIRLARI (istek["mod"] == "satir"): dil modelinin yorumu icin tablodan RASTGELE ve ORANLARI KORUYAN satir secimi.
# tabaka: oranlari korunacak kolonlar (hedef; hedef + donem + segment); [] ise duz rastgele. Her tabaka (kolonlarin deger
# bilesimi) tablodaki PAYI kadar satir alir (orantili kota, en buyuk kalan yontemi: toplam TAM istenen sayidir). Tarih /
# zaman damgasi turundeki tabaka kolonu YIL-AY'a indirilir (gun gun tabaka olmasin). Tablo iki kez taranir: once
# tabakalarin satir sayilari, sonra aday satirlar. Secilen satirlar sonuc dosyasina yazilir; arka uc okur okumaz SILER
# (ham satir kayit klasorunde tutulmaz, bkz. kaynak_sayfa.yorum_satir_getir).
# ---------------------------------------------------------------------------
SATIR_DOSYA = "yorum_satir.json"
SATIR_EN_COK = 1000          # secilen satir (en cok)
TABAKA_EN_COK = 2000         # tabaka (grup) sayisi bundan coksa oranli secim yapilmaz
TABAKA_PAY = 3               # tabakadan okunan ADAY satir: kota * TABAKA_PAY + TABAKA_EK (kota kadar aday kesin ciksin)
TABAKA_EK = 20
SATIR_HUCRE_EN_UZUN = 2000
SATIR_GRUP_EN_COK = 200      # sonuca yazilan tabaka satiri (en kalabaliklar)
_TABAKA_BOS, _TABAKA_AYRAC = "\u0000", "\u0001"
_TARIH_TURLERI = ("date", "timestamp", "timestamp_ntz")


class TabakaCok(RuntimeError):
    """Tabaka kolonlarinin deger bilesimi TABAKA_EN_COK'tan cok."""


def satir_yolu(veri_seti):
    return "/%s/%s" % (veri_seti, SATIR_DOSYA)


# METIN KONULARININ SAYIMI (istek["mod"] == "metin"): serbest metin kolonunun sozcukleri (istek["is"] == "say") ya da konularin
# kapsami ("kapsam") TABLONUN TAMAMINDAN sayilir (fe_agent/metin_tema.py say_spark / kapsam_spark). Sonuc metin_yolu'na yazilir.
METIN_DOSYA = "metin_sayim.json"


def metin_yolu(veri_seti):
    return "/%s/%s" % (veri_seti, METIN_DOSYA)


def _metin_recetesi(df, istek, klasor, veri_ad, kosu, baslangic, t0, digerler=None):
    from fe_agent import metin_tema, on_filtre
    sonuc = {"kosu_id": kosu, "_baslangic": baslangic, "is": istek.get("is")}
    try:
        turet = [t_ for t_ in (istek.get("turet") or []) if isinstance(t_, dict) and t_.get("ad")]
        if turet:
            from fe_agent import duzenleme
            var_ = set(c.lower() for c in df.columns)
            df = duzenleme.spark_uygula(df, [t_ for t_ in turet if t_["ad"].lower() not in var_], digerler)
        filtre = istek.get("filtre") if isinstance(istek.get("filtre"), list) else []
        kosul = on_filtre.spark_kosul(df, filtre)
        if kosul is not None:
            df = df.where(kosul)
        kolon, kimlik = str(istek.get("kolon") or ""), [str(k) for k in (istek.get("kimlik") or [])]
        eksik = [c for c in [kolon] + kimlik if c not in df.columns]
        if eksik:
            raise RuntimeError("Tabloda şu kolonlar yok: %s." % ", ".join(eksik))
        df = df.select(*[_kolon(c) for c in kimlik + [kolon]])
        kesin = bool(istek.get("kesin"))
        if istek.get("is") == "kapsam":
            sonuc["sayim"] = metin_tema.kapsam_spark(df, kolon, [t_ for t_ in (istek.get("temalar") or []) if isinstance(t_, dict)], istek.get("anlamsiz") or [], kimlik, kesin)
        else:
            sonuc["sayim"] = metin_tema.say_spark(df, kolon, kimlik, kesin)
        sonuc["filtreli"] = bool(filtre)
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = hata_metni(e)
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc.update({"gecen": round(time.time() - t0, 1), "_bitis": datetime.datetime.now().isoformat()})
    klasor.upload_stream(metin_yolu(veri_ad), json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])


def kota_dagit(sayilar, adet):
    """ORANTILI KOTA (en buyuk kalan yontemi; tam sayi hesabi). sayilar: {tabaka: tablodaki satir}. Doner: {tabaka: secilecek
    satir}; toplami min(adet, toplam satir)dir, hicbir kota tabakanin satirini asmaz."""
    sayilar = dict((k, int(c)) for k, c in sayilar.items() if int(c) > 0)
    toplam, adet = sum(sayilar.values()), max(0, int(adet))
    if not toplam or adet >= toplam:
        return sayilar
    kota = dict((k, (adet * c) // toplam) for k, c in sayilar.items())
    kalan = adet - sum(kota.values())
    sira = sorted(sayilar, key=lambda k: (-((adet * sayilar[k]) % toplam), -sayilar[k], str(k)))
    for k in sira[:kalan]:
        kota[k] += 1
    return kota


def kota_dagit_kademeli(sayilar, adet, oncelik=0):
    """IKI KADEMELI orantili kota. Tabaka anahtarinin ilk `oncelik` parcasi (HEDEF kolonlari) birinci kademedir: istenen
    satir once ONLARIN degerlerine tablodaki paylariyla dagitilir (hedef orani en cok 1 satir sapar), sonra her degerin
    kotasi kendi icindeki tabakalara (donem x segment) yine orantili dagitilir. Tek kademede kucuk tabakalar yuvarlanirken
    hedefin payi kayabilirdi (az gorulen sinifin tabakalari hep 1 satirdan kucuk kota alir). oncelik 0 ya da anahtar o
    kadar parcali degilse tek kademe (kota_dagit). Toplam yine min(adet, toplam satir)dir."""
    sayilar = dict((k, int(c)) for k, c in sayilar.items() if int(c) > 0)
    oncelik = int(oncelik or 0)
    if oncelik <= 0 or not sayilar or any(len(str(k).split(_TABAKA_AYRAC)) <= oncelik for k in sayilar):
        return kota_dagit(sayilar, adet)
    ust = {}
    for k, c in sayilar.items():
        ust.setdefault(_TABAKA_AYRAC.join(str(k).split(_TABAKA_AYRAC)[:oncelik]), {})[k] = c
    ust_kota = kota_dagit(dict((u, sum(alt.values())) for u, alt in ust.items()), adet)
    kota = {}
    for u, alt in ust.items():
        kota.update(kota_dagit(alt, ust_kota.get(u, 0)))
    return kota


def _tabaka_degeri(anahtar, n):
    parca = str(anahtar).split(_TABAKA_AYRAC) if n else []
    return [None if x == _TABAKA_BOS else x for x in parca]


def tabaka_bilgisi(tabaka, sayilar, secilen, adet):
    """Secimin KANITI (hepsi sayilarak): {"toplam", "istenen", "secilen", "tabaka", "tabaka_sayisi", "fark" (bir tabakanin
    tablodaki payi ile secilen satirlardaki payi arasindaki EN BUYUK fark, yuzde puan), "gruplar" (en kalabalik tabakalar:
    deger, tablo, secilen), "paylar" ({kolon: [{deger, tablo, secilen}]}: her tabaka kolonunun tek basina dagilimi)}."""
    toplam, alinan = sum(sayilar.values()), sum(secilen.values())
    fark = 0.0
    if toplam and alinan:
        fark = max(abs(100.0 * c / toplam - 100.0 * secilen.get(k, 0) / alinan) for k, c in sayilar.items())
    sirali = sorted(sayilar, key=lambda k: (-sayilar[k], str(k)))
    paylar = {}
    for i, kol in enumerate(tabaka):
        top = {}
        for k, c in sayilar.items():
            d = _tabaka_degeri(k, len(tabaka))[i]
            o = top.setdefault(d, [0, 0])
            o[0] += c
            o[1] += secilen.get(k, 0)
        paylar[kol] = [{"deger": d, "tablo": v[0], "secilen": v[1]} for d, v in sorted(top.items(), key=lambda x: (-x[1][0], str(x[0])))[:SATIR_GRUP_EN_COK]]
    return {"toplam": int(toplam), "istenen": int(adet), "secilen": int(alinan), "tabaka": list(tabaka), "tabaka_sayisi": len(sayilar) if tabaka else 0,
            "fark": round(fark, 4),
            "gruplar": [{"deger": _tabaka_degeri(k, len(tabaka)), "tablo": sayilar[k], "secilen": int(secilen.get(k, 0))} for k in sirali[:SATIR_GRUP_EN_COK]] if tabaka else [],
            "paylar": paylar}


def tabakali_satirlar(df, tabaka, adet, tohum=ORNEK_TOHUM, oncelik=0):
    """df'ten RASTGELE `adet` satir; tabaka kolonlarinin deger bilesimleri tablodaki PAYLARIYLA temsil edilir (tabaka [] ise
    duz rastgele). oncelik: tabakanin ilk kac kolonu HEDEF (kota once onlara dagitilir, bkz. kota_dagit_kademeli). Doner: (pandas.DataFrame: df'in kolonlari, bilgi: tabaka_bilgisi). Tabaka sayisi TABAKA_EN_COK'u asarsa
    TabakaCok. Secim yeniden uretilebilir (ayni veri, ayni tohum -> ayni satirlar)."""
    from pyspark.sql import functions as F
    adet = max(1, min(int(adet), SATIR_EN_COK))
    tabaka = [c for c in (tabaka or []) if c in df.columns]
    A, R = "_amp_tabaka", "_amp_rast"
    tipler = dict(df.dtypes)
    if tabaka:
        parca = [F.coalesce(F.date_format(_kolon(c), "yyyy-MM") if tipler.get(c) in _TARIH_TURLERI else _kolon(c).cast("string"), F.lit(_TABAKA_BOS)) for c in tabaka]
        anahtar = F.concat_ws(_TABAKA_AYRAC, *parca)
    else:
        anahtar = F.lit("")
    d = df.withColumn(A, anahtar)
    say = d.groupBy(A).count().limit(TABAKA_EN_COK + 1).collect()
    if len(say) > TABAKA_EN_COK:
        raise TabakaCok("Seçilen kolonların değer bileşimi %d gruptan çok." % TABAKA_EN_COK)
    sayilar = dict((r[0], int(r[1])) for r in say)
    toplam = sum(sayilar.values())
    kota = dict((k, q) for k, q in kota_dagit_kademeli(sayilar, adet, min(int(oncelik or 0), len(tabaka))).items() if q > 0)
    kolonlar = [str(c) for c in df.columns]
    if not kota:
        return _satir_cercevesi_ham([], kolonlar), tabaka_bilgisi(tabaka, sayilar, {}, adet)
    if adet >= toplam:
        satirlar = [r[:-1] + [0.0, r[-1]] for r in _satirlari_topla(d)]        # (her satir: kolonlar..., rastgele, tabaka)
    else:
        # ADAYLAR TEK GECISTE: her tabakadan kotasinin TABAKA_PAY kati + TABAKA_EK kadar satir rastgele sayisiyla suzulur
        # (karistirma / pencere / birlestirme YOK), surucuye alinir; kota kadari (rastgele sayisi en kucuk olanlar) burada
        # secilir. YURUTUCUDE PYTHON YOK (bkz. amp_spark.harita_ifadesi): tabaka -> oran eslemesi surucu listesinden
        # createDataFrame ile DEGIL, saf Spark haritasiyla yapilir (createDataFrame yurutucude Python ister ve is duser).
        parca = []
        for k, q in kota.items():
            parca += [F.lit(str(k)), F.lit(min(1.0, float(q * TABAKA_PAY + TABAKA_EK) / float(sayilar[k])))]
        aday = d.withColumn(R, F.rand(int(tohum))).where(F.col(R) < F.create_map(*parca).getItem(F.col(A)))
        satirlar = _satirlari_topla(aday.select(*([_kolon(c) for c in kolonlar] + [F.col(R), F.col(A)])))
    grup = {}
    for r in satirlar:
        grup.setdefault(str(r[-1]), []).append(r)
    alinan, secilen = [], {}
    for k in sorted(grup):
        q = int(kota.get(k, 0))
        if q <= 0:
            continue
        pay = sorted(grup[k], key=lambda r: r[-2])[:q]
        secilen[k] = len(pay)
        alinan.extend(r[:-2] for r in pay)
    return _satir_cercevesi_ham(alinan, kolonlar), tabaka_bilgisi(tabaka, sayilar, secilen, adet)


def _satirlari_topla(sdf):
    """Spark satirlarini surucuye alir: [[deger, ...], ...] (sdf'in kolon sirasiyla). toPandas() KULLANILMAZ: Arrow acik
    kumede isi ayri bir is parcaciginda kosturur ve hata «SocketAuthServer.getResult ... Exception thrown in awaitResult»
    diye gelir (asil neden yigin izinin dibinde kalir). collect() kolon ozetinin de kullandigi yoldur. TARIH
    kolonlari Spark'ta yaziya cevrilir (Python tarihine sigmayan degerler, or. 9999 yili, toplarken hata vermesin); tur
    sonuc dosyasindan geri kurulur (satir_cercevesi)."""
    tipler = dict(sdf.dtypes)
    sec = [_kolon(c).cast("string").alias(c) if tipler.get(c) in _TARIH_TURLERI else _kolon(c) for c in sdf.columns]
    return [list(r) for r in sdf.select(*sec).collect()]


def _satir_cercevesi_ham(satirlar, kolonlar):
    """Toplanan satirlardan pandas.DataFrame; degerler OLDUGU GIBI (nesne turunde: bos deger None kalir, tam sayi kesirliye
    donmez)."""
    import pandas as pd
    return pd.DataFrame([list(r) for r in satirlar], columns=list(kolonlar), dtype=object)


def _satir_hucre(v):
    if v is None:
        return None
    try:
        if v != v:                  # (NaN / NaT)
            return None
    except Exception:               # pylint: disable=broad-except
        pass
    if isinstance(v, (bool, int, float)):
        return v
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        try:
            return _satir_hucre(v.item())
        except Exception:           # pylint: disable=broad-except
            pass
    return str(v)[:SATIR_HUCRE_EN_UZUN]


def satir_cercevesi(kolonlar, turler, satirlar):
    """Sonuc dosyasindaki satirlardan pandas.DataFrame; kolon turleri Spark turlerinden geri kurulur (tarih, sayi)."""
    import pandas as pd
    df = pd.DataFrame([list(r) for r in satirlar or []], columns=[str(k) for k in kolonlar])
    for k, tip in zip(df.columns, list(turler or [])):
        tip = str(tip or "").lower()
        try:
            if tip in _TARIH_TURLERI:
                df[k] = pd.to_datetime(df[k], errors="coerce")
            elif tip.startswith(("decimal", "tinyint", "smallint", "int", "bigint", "float", "double")):
                df[k] = pd.to_numeric(df[k], errors="coerce")
        except Exception:           # pylint: disable=broad-except
            pass
    return df


def _satir_recetesi(df, istek, klasor, veri_ad, kosu, baslangic, t0, digerler=None):
    from fe_agent import on_filtre
    sonuc = {"kosu_id": kosu, "_baslangic": baslangic}
    try:
        turet = [t_ for t_ in (istek.get("turet") or []) if isinstance(t_, dict) and t_.get("ad")]
        if turet:
            from fe_agent import duzenleme
            var_ = set(c.lower() for c in df.columns)
            df = duzenleme.spark_uygula(df, [t_ for t_ in turet if t_["ad"].lower() not in var_], digerler)
        filtre = istek.get("filtre") if isinstance(istek.get("filtre"), list) else []
        kosul = on_filtre.spark_kosul(df, filtre)
        if kosul is not None:
            df = df.where(kosul)
        kalan = [c for c in (istek.get("kolonlar") or []) if c in df.columns]
        if kalan:
            df = df.select(*[_kolon(c) for c in kalan])
        # tabaka_dene: sirayla denenecek tabaka kolonlari (ilki istenen; sonrakiler tabaka cok cikarsa dusulecek daha kabalar)
        denemeler = [list(x) for x in (istek.get("tabaka_dene") or [[]]) if isinstance(x, list)] or [[]]
        pdf = bilgi = None
        for i, tb in enumerate(denemeler):
            try:
                # (oncelik: hedef kolonlari; denenen tabaka onlarla basliyorsa kota once hedefe dagitilir)
                hedef_ = [str(c) for c in (istek.get("hedef") or [])]
                pdf, bilgi = tabakali_satirlar(df, tb, istek.get("satir") or SATIR_EN_COK, istek.get("tohum") or ORNEK_TOHUM,
                                               oncelik=len(hedef_) if hedef_ and tb[:len(hedef_)] == hedef_ and len(tb) > len(hedef_) else 0)
                bilgi["istenen_tabaka"] = list(denemeler[0])
                break
            except TabakaCok:
                if i == len(denemeler) - 1:
                    raise RuntimeError("%s kolonlarının değer bileşimi %d gruptan çok; bu kolonlarla oranlı seçim yapılamaz. Daha az farklı değerli dönem / segment kolonu seçin ya da "
                                       "«Rastgele: Hedef Oranında»yı kullanın." % (", ".join(tb), TABAKA_EN_COK))
        tipler = dict(df.dtypes)
        kolonlar = [str(c) for c in pdf.columns]
        sonuc.update({"kolonlar": kolonlar, "turler": [tipler.get(c, "string") for c in kolonlar],
                      "satirlar": [[_satir_hucre(v) for v in r] for r in pdf.itertuples(index=False, name=None)],
                      "bilgi": bilgi, "filtreli": bool(filtre)})
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = hata_metni(e)
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc.update({"gecen": round(time.time() - t0, 1), "_bitis": datetime.datetime.now().isoformat()})
    klasor.upload_stream(satir_yolu(veri_ad), json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])


def _profil_recetesi(sql, df, istek, klasor, veri_ad, kosu, baslangic, t0, digerler=None):
    """Recipe'in «profil» modu: ozet hesaplanmaz; kimlik ici profil hesaplanip profil_yolu'na yazilir. Kaynak:
    istek["dosyalar"] verildiyse yalniz o dosyalar (hizli taramanin dosyalari); degilse veri setinin tamami. Kimlik bazli
    orneklem veri setinde yalniz CEKIRDEK kimliklerin satirlari (baglam satirlari baska kimliklerin eksik verisidir)."""
    from fe_agent import on_filtre
    sonuc = {"kosu_id": kosu, "_baslangic": baslangic}
    try:
        dosyalar = [str(x) for x in (istek.get("dosyalar") or []) if x]
        if dosyalar:
            parca = sql.read.parquet(*dosyalar)
            dosya_kolon = dict((c.lower(), c) for c in parca.columns)
            eksik = [c for c in df.columns if c.lower() not in dosya_kolon]
            if eksik:
                raise RuntimeError("Veri setinin şu kolonları dosyalarda yok: %s" % ", ".join(eksik[:10]))
            df = parca.select(*[parca[dosya_kolon[c.lower()]].alias(c) for c in df.columns])
        rol = [c for c in df.columns if c == "AMP_ORNEK_ROL"]
        if rol:
            df = df.where(df[rol[0]] == "cekirdek").drop(rol[0])
        turet = [t_ for t_ in (istek.get("turet") or []) if isinstance(t_, dict) and t_.get("ad")]
        if turet:                   # yeni kolonlar: filtreden ONCE; veri setinde zaten varsa (orneklem) yeniden eklenmez
            from fe_agent import duzenleme
            var_ = set(c.lower() for c in df.columns)
            df = duzenleme.spark_uygula(df, [t_ for t_ in turet if t_["ad"].lower() not in var_], digerler)
        filtre = istek.get("filtre") if isinstance(istek.get("filtre"), list) else []
        kosul = on_filtre.spark_kosul(df, filtre)
        if kosul is not None:
            df = df.where(kosul)
        sonuc.update(kimlik_profili(df, [str(k) for k in istek.get("kimlik") or []], istek.get("kolonlar") or None))
        sonuc["dosya"] = len(dosyalar)
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = hata_metni(e)
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc.update({"gecen": round(time.time() - t0, 1), "_bitis": datetime.datetime.now().isoformat()})
    klasor.upload_stream(profil_yolu(veri_ad), json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])


# ===========================================================================
# ESLESME DENETIMI (kaynak_sayfa.hedef_esleme*): hedef baska tablodan alinirken (left join) ORTAK KOLONLARIN hangi birlesimi
# kullanilmali? Karar olcumle verilir: her birlesim icin (1) oteki tabloda TEKIL mi (degilse join satirlari cogaltir),
# (2) bu tablonun kac satiri ESLESIYOR. Iki tablo ortak kolonlarda BIR KEZ toplanir (onbellekte tutulur); her birlesim o
# toplamlardan hesaplanir (tablolar yeniden okunmaz).
# ===========================================================================
ESLEME_DOSYA = "hedef_esleme.json"
ESLEME_KOLON_EN_COK = 6          # en cok bu kadar ortak kolonun BUTUN birlesimleri denenir (6 kolon: 63 birlesim)


def esleme_yolu(veri_seti):
    return "/%s/%s" % (veri_seti, ESLEME_DOSYA)


def esleme_olc(df, diger, ciftler):
    """ciftler: [[df kolonu, diger kolonu], ...] (eslesme adaylari: adi ayni olan ortak kolonlar ve kullanicinin tanimladigi
    FARKLI ADLI ciftler). Doner: {"ana_satir", "oteki_satir", "satirlar": [{"kolonlar": [df kolonlari], "ciftler": [[df kolonu,
    diger kolonu]], "ana_anahtar": bu tabloda farkli anahtar, "eslesen_anahtar", "eslesen_satir", "eslesmeyen_satir",
    "bos_satir": anahtari bos oldugu icin eslesemeyen satir, "oteki_anahtar": oteki tabloda farkli anahtar, "oteki_coklu":
    oteki tabloda BIRDEN COK satiri olan anahtar sayisi (0 ise tekil), "cogalan_satir": join yapilsa cogalacak (birden cok
    satirla eslesen) satir}]} (birlesimler kolon sayisina, sonra sirasina gore). Degerler metin olarak karsilastirilir (bas /
    son boslugu atilir); bos deger eslesmez. Kolon adlari buyuk / kucuk harf ayirmadan bulunur."""
    import itertools
    from pyspark.sql import functions as F
    sol_ad, sag_ad = dict((c.lower(), c) for c in df.columns), dict((c.lower(), c) for c in diger.columns)
    temiz = []
    for sol, sag in ciftler or []:
        if str(sol).lower() not in sol_ad:
            raise RuntimeError("«%s» kolonu tabloda yok." % sol)
        if str(sag).lower() not in sag_ad:
            raise RuntimeError("«%s» kolonu öteki tabloda yok." % sag)
        temiz.append((sol_ad[str(sol).lower()], sag_ad[str(sag).lower()], str(sol)))
    if not temiz:
        raise RuntimeError("Denetlenecek ortak kolon yok.")
    if len(temiz) > ESLEME_KOLON_EN_COK:
        raise RuntimeError("En çok %d ortak kolon birlikte denetlenir." % ESLEME_KOLON_EN_COK)

    def metin(c):
        m = F.trim(F.col("`%s`" % c.replace("`", "``")).cast("string"))
        return F.when(m == "", F.lit(None)).otherwise(m)
    ad = ["e%d__" % i for i in range(len(temiz))]
    A = df.select(*[metin(s).alias(a) for (s, _g, _e), a in zip(temiz, ad)]).groupBy(*ad).agg(F.count(F.lit(1)).alias("n__")).persist()
    B = diger.select(*[metin(g).alias(a) for (_s, g, _e), a in zip(temiz, ad)]).groupBy(*ad).agg(F.count(F.lit(1)).alias("m__")).persist()
    try:
        ana_satir = int(A.agg(F.sum("n__")).collect()[0][0] or 0)
        oteki_satir = int(B.agg(F.sum("m__")).collect()[0][0] or 0)
        satirlar = []
        for boy in range(1, len(temiz) + 1):
            for secim in itertools.combinations(range(len(temiz)), boy):
                k = [ad[i] for i in secim]
                dolu = None
                for a in k:
                    dolu = F.col(a).isNotNull() if dolu is None else (dolu & F.col(a).isNotNull())
                bs = B.where(dolu).groupBy(*k).agg(F.sum("m__").alias("m__"))
                o = bs.agg(F.count(F.lit(1)), F.sum(F.when(F.col("m__") > 1, 1).otherwise(0))).collect()[0]
                as_ = A.groupBy(*k).agg(F.sum("n__").alias("n__"))
                r = as_.join(bs, on=k, how="left").agg(
                    F.sum(F.when(dolu, 1).otherwise(0)), F.sum(F.when(F.col("m__").isNotNull(), 1).otherwise(0)),
                    F.sum(F.when(F.col("m__").isNotNull(), F.col("n__")).otherwise(0)), F.sum(F.when(dolu, 0).otherwise(F.col("n__"))),
                    F.sum(F.when(F.col("m__") > 1, F.col("n__")).otherwise(0))).collect()[0]
                eslesen = int(r[2] or 0)
                satirlar.append({"kolonlar": [temiz[i][2] for i in secim], "ciftler": [[temiz[i][2], temiz[i][1]] for i in secim], "ana_anahtar": int(r[0] or 0), "eslesen_anahtar": int(r[1] or 0), "eslesen_satir": eslesen,
                                 "eslesmeyen_satir": ana_satir - eslesen, "bos_satir": int(r[3] or 0), "oteki_anahtar": int(o[0] or 0), "oteki_coklu": int(o[1] or 0),
                                 "cogalan_satir": int(r[4] or 0)})
        return {"ana_satir": ana_satir, "oteki_satir": oteki_satir, "satirlar": satirlar}
    finally:
        for x in (A, B):
            try:
                x.unpersist()
            except Exception:       # pylint: disable=broad-except
                pass


def _esleme_recetesi(sql, df, diger, istek, klasor, veri_ad, kosu, baslangic, t0, digerler=None):
    """Recipe'in «esleme» modu: ozet hesaplanmaz; eslesme denetimi hesaplanip esleme_yolu'na yazilir. Bu tablo, sade tablo
    isiyle AYNI sirayla hazirlanir (yeni kolonlar -> on filtre); istek["dosyalar"] verildiyse yalniz hizli taramanin dosyalari."""
    from fe_agent import on_filtre
    sonuc = {"kosu_id": kosu, "_baslangic": baslangic}
    try:
        dosyalar = [str(x) for x in (istek.get("dosyalar") or []) if x]
        if dosyalar:
            parca = sql.read.parquet(*dosyalar)
            dosya_kolon = dict((c.lower(), c) for c in parca.columns)
            eksik = [c for c in df.columns if c.lower() not in dosya_kolon]
            if eksik:
                raise RuntimeError("Veri setinin şu kolonları dosyalarda yok: %s" % ", ".join(eksik[:10]))
            df = parca.select(*[parca[dosya_kolon[c.lower()]].alias(c) for c in df.columns])
        turet = [t_ for t_ in (istek.get("turet") or []) if isinstance(t_, dict) and t_.get("ad")]
        if turet:
            from fe_agent import duzenleme
            df = duzenleme.spark_uygula(df, turet, digerler)
        filtre = istek.get("filtre") if isinstance(istek.get("filtre"), list) else []
        kosul = on_filtre.spark_kosul(df, filtre)
        if kosul is not None:
            df = df.where(kosul)
        sonuc.update(esleme_olc(df, diger, istek.get("ciftler") or []))
        sonuc["dosya"] = len(dosyalar)
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = hata_metni(e)
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc.update({"gecen": round(time.time() - t0, 1), "_bitis": datetime.datetime.now().isoformat()})
    klasor.upload_stream(esleme_yolu(veri_ad), json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])


# ===========================================================================
# OTEKI TABLONUN KAPSAMI (kaynak_sayfa.kapsam_*; duzenleme.spark_kapsam): URETILEN tabloya kolon alinan her oteki tablonun
# satirlarindan kacinin eslesme degeri uretilen tabloda geciyor. Tablo YENIDEN YAZILMAZ: yalniz eslesme kolonlari okunur.
# ===========================================================================
KAPSAM_DOSYA = "ek_kapsam.json"


def kapsam_yolu(veri_seti):
    return "/%s/%s" % (veri_seti, KAPSAM_DOSYA)


def _kapsam_recetesi(df, istek, klasor, veri_ad, kosu, baslangic, t0, digerler=None):
    """Recipe'in «kapsam» modu: ozet hesaplanmaz. istek["ekler"]: [{"tablo", "ciftler"}]; sonuc kapsam_yolu'na yazilir."""
    from fe_agent import duzenleme
    sonuc = {"kosu_id": kosu, "_baslangic": baslangic}
    try:
        ekler = [e for e in (istek.get("ekler") or []) if isinstance(e, dict) and e.get("tablo")]
        if not ekler:
            raise RuntimeError("Sayılacak eşleşme yok.")
        sonuc.update(duzenleme.kapsam_say(df, ekler, digerler))
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = hata_metni(e)
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc.update({"gecen": round(time.time() - t0, 1), "_bitis": datetime.datetime.now().isoformat()})
    klasor.upload_stream(kapsam_yolu(veri_ad), json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])


def recete_calistir():
    """PySpark recipe'inin tek satiri. Girdi: ozeti cikarilacak veri seti. Cikti: AMP_OZET klasoru
    (sonuc /<veri_seti>/ozet.json'a yazilir). istek["mod"] == "profil" ise ozet DEGIL kimlik ici profil hesaplanir."""
    import dataiku
    from dataiku import recipe
    from dataiku import spark as dkuspark
    from pyspark import SparkContext
    from pyspark.sql import SQLContext

    girdiler = recipe.get_input_names_for_role("main")
    ciktilar = recipe.get_output_names_for_role("main")
    istek = _istek()
    esleme = istek.get("mod") == "esleme"               # (eslesme denetimi: ikinci girdi hedefin alinacagi tablo)
    if len(girdiler) < (2 if esleme else 1) or len(ciktilar) != 1:
        raise RuntimeError("AMP kolon özeti recipe'inin girdisi (veri seti; eşleşme denetiminde öteki tablo; varsa kolon alınan öteki tablolar) ve tek çıktısı (AMP_OZET klasörü) olmalı.")
    # (iki girdide ASIL tablo istekteki veri setidir; sirasina guvenilmez)
    asil = [g for g in girdiler if istek.get("veri_seti") in (g, g.split(".")[-1])]
    tam_ad = asil[0] if asil else girdiler[0]
    kisa_ad = tam_ad.split(".")[-1]
    klasor = dataiku.Folder(ciktilar[0].split(".")[-1])
    # Webapp veri setini kendi projesindeyse kisa adla, baska projedeyse tam adla ister; ikisi de ayni veri setidir.
    eslesir = istek.get("veri_seti") in (tam_ad, kisa_ad)
    veri_ad = istek["veri_seti"] if eslesir else kisa_ad
    baslangic = datetime.datetime.now().isoformat()
    kosu = istek.get("kosu_id") if eslesir else None
    t0, son_yazim, sayac = time.time(), [0.0], [0]
    yazim_kilidi = threading.Lock()
    okunan_ = {}

    def digerler(ad):
        """«Başka tablodan kolon» (yeni kolonlarin "ekle" turu): oteki tablo, recipe girdileri arasindan ADIYLA bulunur."""
        es = [g for g in girdiler if g != tam_ad and g.split(".")[-1] == str(ad).split(".")[-1]]
        if not es:
            return None
        if es[0] not in okunan_:
            okunan_[es[0]] = dkuspark.get_dataframe(SQLContext(SparkContext.getOrCreate()), dataiku.Dataset(es[0]))
        return okunan_[es[0]]
    if eslesir and esleme:                              # (ozetin ilerleme / sonuc dosyalarina DOKUNULMAZ)
        sql_ = SQLContext(SparkContext.getOrCreate())
        # (oteki tablo istekte adiyla; eski istekte yok: asil olmayan ilk girdi)
        oteki = ([g for g in girdiler if g != tam_ad and istek.get("oteki") and g.split(".")[-1] == str(istek["oteki"]).split(".")[-1]]
                 or [g for g in girdiler if g != tam_ad])[0]
        _esleme_recetesi(sql_, dkuspark.get_dataframe(sql_, dataiku.Dataset(tam_ad)), dkuspark.get_dataframe(sql_, dataiku.Dataset(oteki)), istek, klasor, veri_ad, kosu, baslangic, t0,
                         digerler)
        return
    if eslesir and istek.get("mod") == "kapsam":        # (oteki tablolarin uretilen tablodaki kapsami; ozete DOKUNULMAZ)
        sql_ = SQLContext(SparkContext.getOrCreate())
        _kapsam_recetesi(dkuspark.get_dataframe(sql_, dataiku.Dataset(tam_ad)), istek, klasor, veri_ad, kosu, baslangic, t0, digerler)
        return
    if eslesir and istek.get("mod") == "profil":        # (ozetin ilerleme / sonuc dosyalarina DOKUNULMAZ)
        sql_ = SQLContext(SparkContext.getOrCreate())
        _profil_recetesi(sql_, dkuspark.get_dataframe(sql_, dataiku.Dataset(tam_ad)), istek, klasor, veri_ad, kosu, baslangic, t0, digerler)
        return
    if eslesir and istek.get("mod") == "iliski":        # (kolonlar arasi bulgularin tablonun tamaminda sayimi; ozete DOKUNULMAZ)
        sql_ = SQLContext(SparkContext.getOrCreate())
        _iliski_recetesi(dkuspark.get_dataframe(sql_, dataiku.Dataset(tam_ad)), istek, klasor, veri_ad, kosu, baslangic, t0, digerler)
        return
    if eslesir and istek.get("mod") == "metin":         # (metin konularinin sayimi: tablonun tamami; ozete DOKUNULMAZ)
        sql_ = SQLContext(SparkContext.getOrCreate())
        _metin_recetesi(dkuspark.get_dataframe(sql_, dataiku.Dataset(tam_ad)), istek, klasor, veri_ad, kosu, baslangic, t0, digerler)
        return
    if eslesir and istek.get("mod") == "satir":         # (yorumun satirlari: oranlari koruyan rastgele secim; ozete DOKUNULMAZ)
        sql_ = SQLContext(SparkContext.getOrCreate())
        _satir_recetesi(dkuspark.get_dataframe(sql_, dataiku.Dataset(tam_ad)), istek, klasor, veri_ad, kosu, baslangic, t0, digerler)
        return

    def bildir(durum, zorla=False):
        """O ana kadarki sonucu ilerleme dosyasina yazar (en sik BILDIRIM_ARASI_SN'de bir; adim sinirlarinda hemen)."""
        with yazim_kilidi:
            if not zorla and time.time() - son_yazim[0] < BILDIRIM_ARASI_SN:
                return
            son_yazim[0] = time.time()
            sayac[0] += 1
            try:
                klasor.upload_stream(adim_yolu(veri_ad), json.dumps(
                    dict(durum, kosu_id=kosu, sayac=sayac[0], gecen=round(time.time() - t0, 1)), ensure_ascii=False, default=str).encode("utf-8"))
            except Exception:       # pylint: disable=broad-except
                pass                # ilerleme yazilamadi diye hesap durmaz

    asama = "Spark oturumu açılıyor"
    try:
        on = [{"kod": "oturum", "ad": "Spark oturumunun açılması", "durum": "calisiyor", "sure": None, "biten": 0, "toplam": 0},
              {"kod": "acilis", "ad": "Veri setinin Spark tablosu olarak açılması", "durum": "bekliyor", "sure": None, "biten": 0, "toplam": 0}]
        bildir({"satir": None, "sira": [], "hamlar": {}, "adimlar": on}, True)
        t1 = time.time()
        sc = SparkContext.getOrCreate()
        sql = SQLContext(sc)
        on[0].update(durum="bitti", sure=round(time.time() - t1, 1))
        on[1]["durum"] = "calisiyor"
        bildir({"satir": None, "sira": [], "hamlar": {}, "adimlar": on}, True)
        asama = "veri seti Spark tablosu olarak okunuyor"
        t1 = time.time()
        df = dkuspark.get_dataframe(sql, dataiku.Dataset(tam_ad))
        on[1].update(durum="bitti", sure=round(time.time() - t1, 1))
        asama = "özet hesaplanıyor"
        # KOLON SECIMI ve ON FILTRE hesabin icinde uygulanir (spark_ozet: filtre kolonu secim disinda olabilir)
        sonuc = spark_ozet(df, int(istek.get("kategori_tekil") or 250), istek.get("kisisel") or (), bildir=bildir,
                           kimlik_esik=float(istek.get("kimlik_esik") or KIMLIK_ESIK), on_adimlar=on,
                           ornek_satir=int(istek.get("ornek_satir") or 0) or None, katman=istek.get("katman"),
                           tam_tarama=bool(istek.get("tam_tarama", True)),
                           filtre=istek.get("filtre") or None, kolonlar=istek.get("kolonlar") or None, turet=istek.get("turet") or None, digerler=digerler)
    except Exception:           # pylint: disable=broad-except
        # HATA KAYDI: hangi asamada, hangi hatayla. Webapp bunu okuyup kullaniciya gosterir.
        import traceback
        try:
            klasor.upload_stream(hata_yolu(veri_ad), json.dumps(
                {"kosu_id": kosu, "asama": asama, "hata": traceback.format_exc()[-4000:],
                 "zaman": datetime.datetime.now().isoformat()}, ensure_ascii=False).encode("utf-8"))
        except Exception:       # pylint: disable=broad-except
            pass
        raise
    sonuc.update({"kosu_id": kosu, "_baslangic": baslangic, "gecen": round(time.time() - t0, 1),
                  "_bitis": datetime.datetime.now().isoformat()})
    klasor.upload_stream(sonuc_yolu(veri_ad), json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
