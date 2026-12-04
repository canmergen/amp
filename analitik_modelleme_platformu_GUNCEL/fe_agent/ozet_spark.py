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


def _dolu(ad):
    """Sayi kolonunun gecerli degeri (NaN bos sayilir)."""
    from pyspark.sql import functions as F
    d = _kolon(ad).cast("double")
    return F.when(F.isnan(d), F.lit(None)).otherwise(d)


def _ifadeler(i, ad, tur):
    """Kolonun TEMEL toplama ifadeleri (2. adim): [(sonuc adi, ifade)]. Sonuc adlari kisa ve tekil (k<i>_<olcu>)."""
    from pyspark.sql import functions as F
    c = _kolon(ad)
    on = "k%d_" % i
    if tur == "sayısal":
        gecerli = _dolu(ad)
        return [(on + "n", F.count(gecerli)), (on + "tekil", F.approx_count_distinct(c, TEKIL_PAY)),
                (on + "min", F.min(gecerli)), (on + "max", F.max(gecerli)), (on + "ort", F.avg(gecerli)),
                (on + "std", F.stddev_samp(gecerli)),
                (on + "sifir", F.sum(F.when(gecerli == 0, 1).otherwise(0))),
                (on + "negatif", F.sum(F.when(gecerli < 0, 1).otherwise(0))),
                (on + "kesirli", F.sum(F.when(gecerli != F.floor(gecerli), 1).otherwise(0)))]
    if tur == "tarih":
        return [(on + "n", F.count(c)), (on + "tekil", F.approx_count_distinct(c, TEKIL_PAY)),
                (on + "tmin", F.min(c).cast("string")), (on + "tmax", F.max(c).cast("string"))]
    if tur == "metin":
        m = c.cast("string")
        uz = F.length(m)
        return [(on + "n", F.count(m)), (on + "tekil", F.approx_count_distinct(m, TEKIL_PAY)),
                (on + "uzmin", F.min(uz)), (on + "uzort", F.avg(uz)), (on + "uzmax", F.max(uz)),
                (on + "kelime", F.avg(uz - F.length(F.translate(m, " ", "")) + 1)),
                (on + "tarihdisi", F.sum(F.when(m.isNotNull() & ~m.rlike(_TARIH_DESENI), 1).otherwise(0))),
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
    al = lambda olcu: r["k%d_%s" % (i, olcu)]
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
                  "metin_tarih": bool(h["n"]) and not int(al("tarihdisi") or 0)})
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


def _es_zamanli(isler, es_zamanli):
    """isler: [cagrilacak islev]. ES ZAMANLI calistirir (Spark ayni surucuden gelen isleri birlikte yurutur);
    es_zamanli <= 1 ise ya da is tekse sirayla. Ilk hata yukseltilir."""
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


def spark_ozet(df, kategori_tekil=250, kisisel=(), bildir=None, kimlik_esik=KIMLIK_ESIK, on_adimlar=(), es_zamanli=ES_ZAMANLI):
    """Spark DataFrame -> {"satir", "sira", "hamlar": {ad: ham olculer}, "adimlar": [{"kod", "ad", "durum", "sure",
    "biten", "toplam"}]}. kisisel: degerleri SAYILMAYACAK (kisisel veri) kolon adlari. bildir(durum, zorla): o ana
    kadarki sonuc her adimda / kolon grubunda bildirilir (ayni yapida; "tam": False). on_adimlar: hesaptan ONCEKI
    adimlar (Spark oturumunun acilmasi gibi; suresiyle), listenin basina eklenir."""
    from pyspark.sql import functions as F
    alanlar = [(str(f.name), _tur(f.dataType)) for f in df.schema.fields]
    kilit = threading.Lock()
    durum = {"satir": None, "sira": [ad for ad, _t in alanlar], "hamlar": {ad: {"tur": tur} for ad, tur in alanlar},
             "adimlar": [dict(a) for a in on_adimlar] + [{"kod": k, "ad": a, "durum": "bekliyor", "sure": None, "biten": 0, "toplam": 0}
                                                       for k, a in ADIMLAR]}
    adim = {a["kod"]: a for a in durum["adimlar"]}

    def haber(zorla=False):
        if bildir:
            with kilit:
                kopya = json.loads(json.dumps(durum, default=str))
            for x in kopya["adimlar"]:
                x.pop("_bas", None)
            bildir(kopya, zorla)

    def baslat(kod, toplam):
        with kilit:
            adim[kod].update(durum="calisiyor", toplam=toplam, biten=0, _bas=time.time())
        haber(True)

    def bitir(kod):
        with kilit:
            a = adim[kod]
            a.update(durum="bitti", sure=round(time.time() - a.pop("_bas", time.time()), 1))
        haber(True)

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

    # 2) TEMEL OLCULER VE FARKLI DEGER SAYISI (kolon gruplari es zamanli)
    sirali = list(enumerate(alanlar))
    baslat("temel", len(sirali))

    def temel(grup):
        def calis():
            ifadeler = [F.count(F.lit(1)).alias("satir_")]
            for i, (ad, tur) in grup:
                ifadeler += [ifade.alias(sonuc) for sonuc, ifade in _ifadeler(i, ad, tur)]
            r = df.agg(*ifadeler).collect()[0].asDict()
            with kilit:
                for i, (ad, tur) in grup:
                    durum["hamlar"][ad] = _ham(i, tur, r)
            ilerle("temel", len(grup))
        return calis
    _es_zamanli([temel(sirali[b:b + GRUP_KOLON]) for b in range(0, len(sirali), GRUP_KOLON)], es_zamanli)
    hamlar = durum["hamlar"]
    for ad, _tur_ in alanlar:               # kolonun ne oldugu: kimlik benzeri sayi kolonunda dagilim olculeri hesaplanmaz
        neden = _kimlik_mi(ad, hamlar[ad], kategori_tekil * ADAY_PAY, kimlik_esik)
        if neden:
            hamlar[ad]["kimlik"] = neden
    bitir("temel")

    # 3) KATEGORIK ADAYLARININ BUTUN DEGERLERI (kolon basina tek sayim; kesin)
    yasak = set(str(k) for k in (kisisel or ()))
    adaylar = [ad for ad, _t in alanlar if ad not in yasak and _aday_mi(hamlar[ad], kategori_tekil)]
    baslat("dagilim", len(adaylar))

    def dagilim(ad):
        def calis():
            c = _kolon(ad)
            dolu = c.isNotNull() & ~F.isnan(c.cast("double")) if hamlar[ad].get("tur") == "sayısal" else c.isNotNull()
            sayim = df.where(dolu).groupBy(c.alias("d_")).count().limit(kategori_tekil + 1)
            deger = F.col("d_").cast("double") if hamlar[ad].get("tur") == "sayısal" else F.col("d_")
            satirlar = sayim.select(deger.cast("string").alias("d"), "count").collect()
            with kilit:
                if len(satirlar) <= kategori_tekil:     # sinirin ustunde degeri cikan kolon kategorik degildir
                    hamlar[ad].update(tekil=len(satirlar), tekil_yaklasik=False, sayim=[[x["d"], int(x["count"])] for x in satirlar])
            ilerle("dagilim", 1)
        return calis
    _es_zamanli([dagilim(ad) for ad in adaylar], es_zamanli)
    bitir("dagilim")

    # 4) YUZDELIKLER: yalniz kategorik olmayan ve kimlik benzeri olmayan sayi kolonlari
    olcu = [(i, ad) for i, (ad, tur) in sirali
            if tur == "sayısal" and hamlar[ad].get("n") and not hamlar[ad].get("kimlik") and "sayim" not in hamlar[ad]]
    for ad, tur in alanlar:
        if tur == "sayısal" and hamlar[ad].get("n") and ad not in set(a for _i, a in olcu):
            hamlar[ad]["yuzdelik_yok"] = "kimlik" if hamlar[ad].get("kimlik") else "kategorik"
    baslat("yuzdelik", len(olcu))

    def yuzdelik(grup):
        def calis():
            ifadeler = [e.alias(s_) for s_, e in (_yuzdelik_ifadesi(i, ad) for i, ad in grup)]
            r = df.agg(*ifadeler).collect()[0].asDict()
            with kilit:
                for i, ad in grup:
                    q = r["k%d_yuzde" % i] or []
                    hamlar[ad].update(yuzdelik={a: _sayi(q[j]) for j, (_o, a) in enumerate(YUZDELIKLER) if j < len(q)}, yaklasik=True)
            ilerle("yuzdelik", len(grup))
        return calis
    _es_zamanli([yuzdelik(olcu[b:b + GRUP_KOLON]) for b in range(0, len(olcu), GRUP_KOLON)], es_zamanli)
    bitir("yuzdelik")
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


def recete_calistir():
    """PySpark recipe'inin tek satiri. Girdi: ozeti cikarilacak veri seti. Cikti: AMP_OZET klasoru
    (sonuc /<veri_seti>/ozet.json'a yazilir)."""
    import dataiku
    from dataiku import recipe
    from dataiku import spark as dkuspark
    from pyspark import SparkContext
    from pyspark.sql import SQLContext

    girdiler = recipe.get_input_names_for_role("main")
    ciktilar = recipe.get_output_names_for_role("main")
    if len(girdiler) != 1 or len(ciktilar) != 1:
        raise RuntimeError("AMP kolon özeti recipe'inin tek girdisi (veri seti) ve tek çıktısı (AMP_OZET klasörü) olmalı.")
    tam_ad = girdiler[0]
    kisa_ad = tam_ad.split(".")[-1]
    klasor = dataiku.Folder(ciktilar[0].split(".")[-1])
    # Webapp veri setini kendi projesindeyse kisa adla, baska projedeyse tam adla ister; ikisi de ayni veri setidir.
    istek = _istek()
    eslesir = istek.get("veri_seti") in (tam_ad, kisa_ad)
    veri_ad = istek["veri_seti"] if eslesir else kisa_ad
    baslangic = datetime.datetime.now().isoformat()
    kosu = istek.get("kosu_id") if eslesir else None
    t0, son_yazim, sayac = time.time(), [0.0], [0]
    yazim_kilidi = threading.Lock()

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
        sonuc = spark_ozet(df, int(istek.get("kategori_tekil") or 250), istek.get("kisisel") or (), bildir=bildir,
                           kimlik_esik=float(istek.get("kimlik_esik") or KIMLIK_ESIK), on_adimlar=on)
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
