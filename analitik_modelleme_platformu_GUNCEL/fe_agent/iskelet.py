# -*- coding: utf-8 -*-
"""fe_agent/iskelet.py - «Kaynak Tablolar» sayfasi, BIRLESTIRME 1. bolum:
ISKELET, GOZLEM ARALIGI VE HEDEF.

ISKELET
  Baz tablonun SATIRLARINI belirleyen tablo: her satiri bir gozlem (or.
  musteri ve referans tarihi). Diger tablolar sonraki bolumlerde bu satirlara
  baglanacak. Bu bolumde kullanici (ya da onerisiyle dil modeli) sunlari secer:

    tablo    : iskelet tablosu (sayfaya eklenmis tablolardan biri)
    anahtar  : gozlemi tanimlayan kolon(lar) (or. musteri numarasi)
    tarih    : gozlem tarihi kolonu
    bicim    : tarih kolonunun bicimi ("tarih" / "yyyymm" / "yyyymmdd")
    bas, bit : gozlem araligi (YYYY-AA-GG; ikisi de DAHIL; bos = sinirsiz)
    hedef    : hazir 0/1 kolonu (iskelet tablosunda) ya da "sonra kurulacak"

DENETIM (butun sayilar burada, kodla hesaplanir; dil modeli sayi yazmaz)
  Gozlem araligindaki iskelet satirlari icin: satir sayisi, tekil anahtar
  sayisi, ayni anahtar ve tarihle TEKRAR eden satir sayisi, anahtari / tarihi
  bos satir sayisi, en kucuk / en buyuk tarih, hedef (olay, olay olmayan, bos,
  0/1 disi) ve AY AY satir ve olay sayisi.

    - SUNUCU TABLOSU     : veritabaninda SQL ile, TABLONUN TAMAMINDAN (yalniz
                           SELECT; toplamlar veritabaninda hesaplanir, satirlar
                           webapp'e cekilmez).
    - DATAIKU VERI SETI  : yalniz gereken kolonlar, ILK DENETIM_SATIR satir
                           okunur ve pandas ile hesaplanir. Tablo daha kisaysa
                           sonuc tamdir; degilse ekranda "ilk N satirdan" yazar.

  Iki yol AYNI sonuc yapisini dondurur (denetle_pandas / denetle_sql).

KAYIT: taslakta (kaynak_sayfa.json) "iskelet" (plan) ve "iskelet_denetim"
(sonuc + planin imzasi). Plan degisirse eski denetim "guncel degil" gorunur.

Bu bolum baz tabloyu OLUSTURMAZ; yalniz iskeleti tanimlar ve denetler.
"""

import datetime
import hashlib
import json
import re
import threading
import time

from fe_agent import kaynak_sayfa as ks
from fe_agent import sunucu_tablo
from fe_agent.akis_durum import AdimHatasi

DENETIM_SATIR = 1000000      # Dataiku veri setinde denetim icin okunan en cok satir (yalniz gereken kolonlar)
ANAHTAR_EN_COK = 6
AY_EN_COK = 240              # ay ay dokumde gosterilen en cok ay
BICIMLER = {"tarih": "Tarih", "yyyymm": "YYYYAA sayısı", "yyyymmdd": "YYYYAAGG sayısı"}
IS_ANAHTARI = "#iskelet"
_TARIH = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_UST_TIPLER = ("SQLServer", "Synapse")
# gozlem tarihinden "YYYY-AA" ureten ifade (tarih tipindeki kolon icin), veritabani tipine gore
_AY_IFADESI = {"Spark": "DATE_FORMAT(%s, 'yyyy-MM')", "MySQL": "DATE_FORMAT(%s, '%%Y-%%m')", "SQLServer": "FORMAT(%s, 'yyyy-MM')", "Synapse": "FORMAT(%s, 'yyyy-MM')",
               "BigQuery": "FORMAT_DATE('%%Y-%%m', DATE(%s))"}


# ===========================================================================
# TARIH BICIMI
# ===========================================================================
def _yyyymm_mi(v):
    try:
        y, a = divmod(int(v), 100)
    except Exception:           # pylint: disable=broad-except
        return False
    return 1900 <= y <= 2100 and 1 <= a <= 12


def _yyyymmdd_mi(v):
    try:
        y, kalan = divmod(int(v), 10000)
        a, g = divmod(kalan, 100)
    except Exception:           # pylint: disable=broad-except
        return False
    return 1900 <= y <= 2100 and 1 <= a <= 12 and 1 <= g <= 31


def bicim_bul(o):
    """Kolon ozetinden tarih bicimi: "tarih" / "yyyymm" / "yyyymmdd"; anlasilamazsa ""."""
    if not o:
        return ""
    if o.get("tur") == "tarih":
        # degerleri tarih olan METIN kolonunda bicim kendiliginden secilmez (veritabaninda tarih gibi karsilastirilamayabilir)
        return "" if o.get("metin_tarih") else "tarih"
    # YYYYAA gibi az farkli degerli tam sayi kolonu ozette «kategorik» gorunur; asil tipi kaynak_tur'dedir
    if (o.get("kaynak_tur") or o.get("tur")) == "sayısal" and o.get("tam") and o.get("max") is not None:
        # en kucuk deger -999 gibi bir doldurma olabilir: en buyuk ve medyan bicime uyuyorsa yeter
        for sinama, ad in ((_yyyymm_mi, "yyyymm"), (_yyyymmdd_mi, "yyyymmdd")):
            if sinama(o["max"]) and (sinama(o.get("min")) or sinama(o.get("medyan"))):
                return ad
    return ""


def _tarih_coz(metin, alan):
    metin = str(metin or "").strip()
    if not metin:
        return None
    if not _TARIH.match(metin):
        raise AdimHatasi("%s YYYY-AA-GG biçiminde olmalı." % alan)
    try:
        return datetime.date(int(metin[:4]), int(metin[5:7]), int(metin[8:10]))
    except ValueError:
        raise AdimHatasi("%s geçerli bir tarih değil." % alan)


def _sinirlar(plan):
    """Gozlem araliginin kolon bicimindeki sinirlari: (alt, ust, ust_dahil).
    tarih: (date, date + 1 gun, False); sayi bicimleri: (int, int, True). Bos sinir None."""
    bas = _tarih_coz(plan.get("bas"), "Gözlem başlangıcı")
    bit = _tarih_coz(plan.get("bit"), "Gözlem bitişi")
    if plan["bicim"] == "tarih":
        return bas, (bit + datetime.timedelta(days=1)) if bit else None, False
    if plan["bicim"] == "yyyymm":
        return (bas.year * 100 + bas.month) if bas else None, (bit.year * 100 + bit.month) if bit else None, True
    return ((bas.year * 10000 + bas.month * 100 + bas.day) if bas else None,
            (bit.year * 10000 + bit.month * 100 + bit.day) if bit else None, True)


# ===========================================================================
# PLAN
# ===========================================================================
def imza(plan):
    return hashlib.sha1(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def plan_dogrula(veri, govde):
    """Sayfadan gelen plani dogrular ve sadelestirir. Hata: AdimHatasi (kullaniciya soylenir)."""
    govde = govde or {}
    tablo = str(govde.get("tablo") or "")
    t = (veri.get("tablo") or {}).get(tablo)
    if t is None:
        raise AdimHatasi("İskelet tablosunu seçin.")
    kolonlar = list(t.get("kolonlar") or [])
    anahtar = []
    for k in govde.get("anahtar") or []:
        k = str(k)
        if k not in kolonlar:
            raise AdimHatasi("«%s» kolonu iskelet tablosunda yok." % k)
        if k not in anahtar:
            anahtar.append(k)
    if not anahtar:
        raise AdimHatasi("En az bir anahtar kolon seçin (gözlemi tanımlayan kolon; ör. müşteri numarası).")
    if len(anahtar) > ANAHTAR_EN_COK:
        raise AdimHatasi("En çok %d anahtar kolon seçilebilir." % ANAHTAR_EN_COK)
    tarih = str(govde.get("tarih") or "")
    if tarih not in kolonlar:
        raise AdimHatasi("Gözlem tarihi kolonunu seçin.")
    if tarih in anahtar:
        raise AdimHatasi("Gözlem tarihi kolonu anahtar kolonlardan biri olamaz; tarihi anahtarlardan çıkarın.")
    bicim = str(govde.get("bicim") or "")
    if bicim not in BICIMLER:
        bicim = bicim_bul(((t.get("ozet") or {}).get("kolon") or {}).get(tarih))
        if not bicim:
            raise AdimHatasi("«%s» kolonunun tarih biçimi kendiliğinden anlaşılamadı; «Tarih Biçimi»ni seçin "
                             "(kolon özeti henüz hesaplanmadıysa hesaplandıktan sonra yeniden deneyin)." % tarih)
    hedef_h = govde.get("hedef") or {}
    hedef_k = str(hedef_h.get("kolon") or "") if hedef_h.get("tur") == "hazir" else ""
    if hedef_k:
        if hedef_k not in kolonlar:
            raise AdimHatasi("«%s» kolonu iskelet tablosunda yok." % hedef_k)
        if hedef_k in anahtar or hedef_k == tarih:
            raise AdimHatasi("Hedef kolonu anahtar ya da tarih kolonu olamaz.")
    plan = {"tablo": tablo, "anahtar": anahtar, "tarih": tarih, "bicim": bicim,
            "bas": str(govde.get("bas") or "").strip(), "bit": str(govde.get("bit") or "").strip(),
            "hedef": {"tur": "hazir", "kolon": hedef_k} if hedef_k else {"tur": "sonra", "kolon": ""}}
    alt, ust, _dahil = _sinirlar(plan)
    if alt is not None and ust is not None and alt > ust:
        raise AdimHatasi("Gözlem başlangıcı bitişten sonra olamaz.")
    if sunucu_tablo.sunucu_mu(tablo):
        for k in anahtar + [tarih] + ([hedef_k] if hedef_k else []):
            if not sunucu_tablo._AD.match(k):
                raise AdimHatasi("«%s» kolon adı sunucu sorgusuna güvenle yazılamıyor (harf, rakam ve _ dışında "
                                 "karakter içeriyor)." % k)
    return plan


def kaydet(durum, govde):
    """Plani taslaga yazar. Doner: plan."""
    klasor = ks._klasor(durum)

    def islev(veri):
        plan = plan_dogrula(veri, govde)
        veri["iskelet"] = plan
        return plan
    return ks._guncelle(klasor, islev)


def tablo_cikti(veri, ad):
    """Sayfadan bir tablo cikarilinca: iskelet o tabloysa plan ve denetim silinir (kaynak_sayfa.tablo_cikar cagirir)."""
    if (veri.get("iskelet") or {}).get("tablo") == ad:
        veri.pop("iskelet", None)
        veri.pop("iskelet_denetim", None)


# ===========================================================================
# DENETIM: PANDAS (Dataiku veri seti ve testler)
# ===========================================================================
def _sayi(v):
    try:
        if v is None or v != v:
            return 0
        return int(v)
    except Exception:           # pylint: disable=broad-except
        return 0


def _ay_metni(v):
    v = int(v)
    return "%04d-%02d" % divmod(v, 100)


def _sonuc_kur(satir, tekil, tekil_at, bos_anahtar, bos_tarih, t_min, t_max, hedef, aylar):
    aylar = sorted(aylar, key=lambda a: a["ay"])
    return {"satir": satir, "tekil_anahtar": tekil, "tekrar": max(0, satir - tekil_at), "bos_anahtar": bos_anahtar,
            "bos_tarih": bos_tarih, "tarih_min": t_min, "tarih_max": t_max, "hedef": hedef,
            "aylar": aylar[-AY_EN_COK:], "ay_sayisi": len(aylar)}


def _hedef_kur(olay, olmayan, bos, toplam):
    diger = max(0, toplam - olay - olmayan - bos)
    return {"olay": olay, "olmayan": olmayan, "bos": bos, "diger": diger,
            "oran": (float(olay) / (olay + olmayan)) if (olay + olmayan) else None}


def denetle_pandas(df, plan):
    """Okunan satirlarda iskelet denetimi. Doner: sonuc (denetle_sql ile AYNI yapi)."""
    import pandas as pd
    alt, ust, dahil = _sinirlar(plan)
    d = df[plan["tarih"]]
    if plan["bicim"] == "tarih":
        dz = pd.to_datetime(d, errors="coerce")
        alt_, ust_ = (pd.Timestamp(alt) if alt else None), (pd.Timestamp(ust) if ust else None)
    else:
        dz = pd.to_numeric(d, errors="coerce")
        alt_, ust_ = alt, ust
    maske = pd.Series(True, index=df.index)
    if alt_ is not None:
        maske &= dz >= alt_
    if ust_ is not None:
        maske &= (dz <= ust_) if dahil else (dz < ust_)
    alt_df = df.loc[maske]
    dz = dz.loc[maske]
    satir = int(len(alt_df))
    anahtar = list(plan["anahtar"])
    bos_anahtar = int(alt_df[anahtar].isna().any(axis=1).sum())
    tekil = int(len(alt_df[anahtar].drop_duplicates()))
    tekil_at = int(len(alt_df[anahtar + [plan["tarih"]]].drop_duplicates()))
    dolu = dz.dropna()
    if plan["bicim"] == "tarih":
        ay = dolu.dt.strftime("%Y-%m")
        t_min, t_max = (ks._hucre(dolu.min()), ks._hucre(dolu.max())) if len(dolu) else ("", "")
    else:
        ay_s = dolu.astype("int64") if plan["bicim"] == "yyyymm" else (dolu.astype("int64") // 100)
        ay = ay_s.map(_ay_metni)
        t_min, t_max = (str(int(dolu.min())), str(int(dolu.max()))) if len(dolu) else ("", "")
    hk = plan["hedef"]["kolon"]
    hedef, olay_s = None, None
    if hk:
        h = pd.to_numeric(alt_df[hk], errors="coerce")
        ham_bos = alt_df[hk].isna()
        olay_s = (h == 1)
        hedef = _hedef_kur(int(olay_s.sum()), int((h == 0).sum()), int(ham_bos.sum()), satir)
    aylar = []
    if len(ay):
        say = ay.value_counts()
        olaylar = olay_s.loc[ay.index].groupby(ay).sum() if olay_s is not None else None
        for a, n in say.items():
            aylar.append({"ay": str(a), "satir": int(n), "olay": int(olaylar.get(a, 0)) if olaylar is not None else None})
    return _sonuc_kur(satir, tekil, tekil_at, bos_anahtar, int(len(dz) - len(dolu)), t_min, t_max, hedef, aylar)


# ===========================================================================
# DENETIM: SQL (sunucu tablosu; toplamlar veritabaninda)
# ===========================================================================
def _sql_kosul(tip, plan):
    alt, ust, dahil = _sinirlar(plan)
    d = plan["tarih"]
    kosul = []
    if plan["bicim"] == "tarih":
        yaz = (lambda t: "'%s'" % t.isoformat()) if tip in _UST_TIPLER else (lambda t: "DATE '%s'" % t.isoformat())
        if alt is not None:
            kosul.append("%s >= %s" % (d, yaz(alt)))
        if ust is not None:
            kosul.append("%s < %s" % (d, yaz(ust)))
    else:
        if alt is not None:
            kosul.append("%s >= %d" % (d, alt))
        if ust is not None:
            kosul.append("%s <= %d" % (d, ust))
    return (" WHERE " + " AND ".join(kosul)) if kosul else ""


def denetim_sqlleri(tip, sema, tablo, plan):
    """Denetimin dort sorgusu (yalniz SELECT): {"ozet", "tekil", "tekil_tarih", "aylar"}."""
    hedef_t = ("%s.%s" % (sema, tablo)) if sema else str(tablo)      # (Spark'ta tablo bir gorunumdur: semasiz)
    kosul = _sql_kosul(tip, plan)
    anahtar, d, hk = plan["anahtar"], plan["tarih"], plan["hedef"]["kolon"]
    bos_a = " OR ".join("%s IS NULL" % k for k in anahtar)
    ozet = ["COUNT(*)", "SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % bos_a, "SUM(CASE WHEN %s IS NULL THEN 1 ELSE 0 END)" % d,
            "MIN(%s)" % d, "MAX(%s)" % d]
    olay = "SUM(CASE WHEN %s = 1 THEN 1 ELSE 0 END)" % hk if hk else ""
    if hk:
        ozet += [olay, "SUM(CASE WHEN %s = 0 THEN 1 ELSE 0 END)" % hk, "SUM(CASE WHEN %s IS NULL THEN 1 ELSE 0 END)" % hk]
    if plan["bicim"] == "tarih":
        ay = _AY_IFADESI.get(tip, "TO_CHAR(%s, 'YYYY-MM')") % d
    elif plan["bicim"] == "yyyymm":
        ay = d
    else:
        ay = "FLOOR(%s / 100)" % d
    return {
        "ozet": "SELECT %s FROM %s%s" % (", ".join(ozet), hedef_t, kosul),
        "tekil": "SELECT COUNT(*) FROM (SELECT DISTINCT %s FROM %s%s) X" % (", ".join(anahtar), hedef_t, kosul),
        "tekil_tarih": "SELECT COUNT(*) FROM (SELECT DISTINCT %s FROM %s%s) X" % (", ".join(anahtar + [d]), hedef_t, kosul),
        "aylar": "SELECT %s, COUNT(*)%s FROM %s%s GROUP BY %s ORDER BY 1" % (ay, (", " + olay) if hk else "", hedef_t, kosul, ay),
    }


def denetle_sql(ad, plan):
    """Sunucu tablosunda iskelet denetimi: toplamlar veritabaninda, TABLONUN TAMAMINDAN."""
    baglanti, sema, tablo = sunucu_tablo.ad_coz(ad)
    sql = denetim_sqlleri(sunucu_tablo._tip(baglanti), sema, tablo, plan)

    def tek(anahtar):
        df = sunucu_tablo._calistir(baglanti, sql[anahtar])
        return list(df.itertuples(index=False, name=None))
    return _sql_sonucu(plan, tek)


SPARK_GORUNUM = "T0"


def denetle_spark(ad, plan, sahip=""):
    """Dataiku veri setinde iskelet denetimi, SPARK ile, TABLONUN TAMAMINDAN: sunucu tablosundaki AYNI dort sorgu Spark
    SQL'de calisir (fe_agent/sorgu_spark.py; Dataiku isi). Sonuc ayni kuralla kurulur."""
    import uuid
    from fe_agent import sorgu_spark, spark_is
    sql = denetim_sqlleri("Spark", "", SPARK_GORUNUM, plan)
    kosu = uuid.uuid4().hex
    spark_is.calistir("sorgu", [ad], {"gorunumler": {SPARK_GORUNUM: ad}, "sorgular": sql}, sahip, kosu_id=kosu)
    sonuc = spark_is.sonuc_oku("sorgu", sorgu_spark.SONUC_DOSYA, kosu)
    if sonuc.get("hata") or not isinstance(sonuc.get("sonuc"), dict):
        raise AdimHatasi("Denetim sorgusu çalıştırılamadı: %s" % str(sonuc.get("hata") or "sonuç okunamadı")[:300])
    return _sql_sonucu(plan, lambda anahtar: [tuple(s) for s in sonuc["sonuc"].get(anahtar) or []])


def _sql_sonucu(plan, tek):
    """Dort sorgunun satirlarindan denetim sonucu. tek(ad): o sorgunun satirlari."""
    o = tek("ozet")[0]
    satir = _sayi(o[0])
    bicimle = ks._hucre if plan["bicim"] == "tarih" else (lambda v: "" if v is None or v != v else str(int(v)))
    hedef = _hedef_kur(_sayi(o[5]), _sayi(o[6]), _sayi(o[7]), satir) if plan["hedef"]["kolon"] else None
    aylar = []
    for s in tek("aylar"):
        if s[0] is None or s[0] != s[0]:
            continue
        ay = str(s[0]) if plan["bicim"] == "tarih" else _ay_metni(s[0])
        aylar.append({"ay": ay, "satir": _sayi(s[1]), "olay": _sayi(s[2]) if hedef is not None else None})
    return _sonuc_kur(satir, _sayi(tek("tekil")[0][0]), _sayi(tek("tekil_tarih")[0][0]), _sayi(o[1]), _sayi(o[2]),
                      bicimle(o[3]) if satir else "", bicimle(o[4]) if satir else "", hedef, aylar)


# ===========================================================================
# DENETIM ISI
# ===========================================================================
def _kolon_oku(ad, kolonlar, limit):
    """Dataiku veri setinin YALNIZ istenen kolonlari, ilk `limit` satir (bellekte tutulmaz)."""
    import dataiku
    return dataiku.Dataset(ad).get_dataframe(columns=list(kolonlar), limit=limit)


def denetle(plan, sahip=""):
    """Plana gore denetim. Doner: sonuc + "kapsam" ({"tam", "okunan", "motor", "spark_hata"}). motor: "veritabanı"
    (sunucu tablosu), "spark" (buyuk Dataiku veri seti; tablonun tamami), "ilk satırlar" (kucuk veri seti ya da Spark
    isi calistirilamadi). sahip: Spark isinin kilidinde gorunen calisma adi."""
    ad = plan["tablo"]
    if sunucu_tablo.sunucu_mu(ad):
        sonuc = denetle_sql(ad, plan)
        sonuc["kapsam"] = {"tam": True, "okunan": None, "motor": "veritabanı"}
        return sonuc
    # BUYUK Dataiku veri seti (platformun motor kurali: boyutu sinirin ustunde ya da bilinmiyor): SPARK ile, tablonun
    # TAMAMINDAN. Spark isi calistirilamazsa ilk satirlarla hesaplanir ve nedeni sonuca yazilir.
    spark_hata = ""
    try:
        from fe_agent import motor
        spark_mi = motor.sec([ad])[0] == motor.SPARK
    except Exception:           # pylint: disable=broad-except
        spark_mi = False
    if spark_mi:
        try:
            sonuc = denetle_spark(ad, plan, sahip)
            sonuc["kapsam"] = {"tam": True, "okunan": None, "motor": "spark"}
            return sonuc
        except Exception as e:  # pylint: disable=broad-except
            spark_hata = re.sub(r"\s+", " ", str(e))[:300] or e.__class__.__name__
    kolonlar = plan["anahtar"] + [plan["tarih"]] + ([plan["hedef"]["kolon"]] if plan["hedef"]["kolon"] else [])
    df = _kolon_oku(ad, kolonlar, DENETIM_SATIR)
    sonuc = denetle_pandas(df, plan)
    sonuc["kapsam"] = {"tam": len(df) < DENETIM_SATIR, "okunan": int(len(df)), "motor": "ilk satırlar"}
    if spark_hata:
        sonuc["kapsam"]["spark_hata"] = spark_hata     # (ekranda yazar: neden tablonun tamami degil)
    return sonuc


def _denetim_calistir(klasor):
    ks._is_yaz(klasor, IS_ANAHTARI, "denetim", durum="calisiyor", bas=time.time(), bit=None, hata="")
    try:
        plan = ks._oku(klasor).get("iskelet")
        if not plan:
            raise AdimHatasi("Önce iskeleti kaydedin.")
        sonuc = dict(denetle(plan, sahip=klasor), imza=imza(plan), zaman=time.time())
        ks.iptal_denetle(klasor, IS_ANAHTARI, "denetim")       # (iptal edildi: denetimin sonucu kaydedilmez)

        def islev(veri):
            veri["iskelet_denetim"] = sonuc
        ks._guncelle(klasor, islev)
        ks._is_yaz(klasor, IS_ANAHTARI, "denetim", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        if not isinstance(e, AdimHatasi):
            import traceback
            print("01.1 iskelet denetimi yapılamadı: %s" % traceback.format_exc()[-1500:], flush=True)
        ks._is_yaz(klasor, IS_ANAHTARI, "denetim", durum="hata", bit=time.time(),
                   hata=re.sub(r"\s+", " ", str(e))[:300] or e.__class__.__name__)


def denetim_baslat(durum, esli=False):
    """Kayitli planin denetimini arka planda calistirir."""
    klasor = ks._klasor(durum)
    if not ks._oku(klasor).get("iskelet"):
        raise AdimHatasi("Önce iskeleti kaydedin.")
    with ks._KILIT:
        if (ks._ISLER.get((klasor, IS_ANAHTARI, "denetim")) or {}).get("durum") == "calisiyor":
            return
        ks._ISLER[(klasor, IS_ANAHTARI, "denetim")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    if esli:
        _denetim_calistir(klasor)
    else:
        threading.Thread(target=_denetim_calistir, args=(klasor,), daemon=True).start()


# ===========================================================================
# SAYFANIN VERISI
# ===========================================================================
def alan(klasor, veri):
    """Birlestirme sekmesinin 1. bolumu icin: {"plan", "denetim", "is", "bicimler", "denetim_satir"}."""
    plan = veri.get("iskelet")
    denetim = veri.get("iskelet_denetim")
    if denetim:
        denetim = dict(denetim, guncel=bool(plan) and denetim.get("imza") == imza(plan))
    return {"plan": plan, "denetim": denetim, "is": ks._is_durumu(klasor, IS_ANAHTARI, "denetim"),
            "bicimler": BICIMLER, "denetim_satir": DENETIM_SATIR}


# ===========================================================================
# DIL MODELI ONERISI
# ===========================================================================
def _tablo_ozeti(veri):
    """Dil modeline giden tablo listesi: kolon adi, tipi, tekilligi, bos orani ve ACIKLAMASI. Ham deger gitmez."""
    tablolar = []
    for ad in ks.calisilan_tablolar(veri):
        t = veri["tablo"].get(ad) or {}
        ozet = t.get("ozet") or {}
        satir = int(ozet.get("satir") or 0)
        kolonlar = []
        for k in t.get("kolonlar") or []:
            o = (ozet.get("kolon") or {}).get(k) or {}
            kolonlar.append({"ad": k, "tip": o.get("tur") or (t.get("tur") or {}).get(k, ""),
                             "tekil": o.get("tekil"), "satir": satir, "bos": o.get("bos"),
                             "bicim": bicim_bul(o), "aciklama": ((t.get("aciklama") or {}).get(k) or {}).get("metin") or ""})
        tablolar.append({"ad": ks.gorunen_ad(ad), "aciklama": t.get("tablo_aciklama") or " ".join(t.get("tablo_notlar") or []), "kolonlar": kolonlar})
    return tablolar


def oner(durum):
    """Dil modelinden iskelet onerisi (KAYDEDILMEZ; form doldurulur, kullanici onaylar).
    Doner: {"tablo", "anahtar", "tarih", "hedef": {"tur", "kolon"}, "gerekce"}. Adlar kodla dogrulanir."""
    from fe_agent import llm as llm_mod
    veri = ks._oku(ks._klasor(durum))
    if not veri.get("tablolar"):
        raise AdimHatasi("Önce en az bir tablo ekleyin.")
    oneri, hata = llm_mod.iskelet_oner(_tablo_ozeti(veri))
    if hata and not oneri:
        raise AdimHatasi("Dil modeli öneri veremedi: %s" % hata)
    adlar = {ks.gorunen_ad(a): a for a in veri["tablolar"]}
    adlar.update({a: a for a in veri["tablolar"]})
    tablo = adlar.get(str((oneri or {}).get("tablo") or ""))
    if tablo is None:
        raise AdimHatasi("Dil modeli geçerli bir iskelet tablosu öneremedi; alanları elle seçin.")
    kolonlar = list(veri["tablo"][tablo].get("kolonlar") or [])
    anahtar = [k for k in ((oneri.get("anahtar") or []) if isinstance(oneri.get("anahtar"), list) else []) if k in kolonlar]
    tarih = oneri.get("tarih") if oneri.get("tarih") in kolonlar else ""
    # tarih kolonu anahtara da yazildiysa anahtardan cikarilir (tarih ayri secilir)
    anahtar = [k for k in dict.fromkeys(anahtar) if k != tarih][:ANAHTAR_EN_COK]
    hedef = oneri.get("hedef") if oneri.get("hedef") in kolonlar and oneri.get("hedef") not in anahtar + [tarih] else ""
    return {"tablo": tablo, "anahtar": anahtar, "tarih": tarih or "",
            "hedef": {"tur": "hazir", "kolon": hedef} if hedef else {"tur": "sonra", "kolon": ""},
            "gerekce": re.sub(r"\s+", " ", str(oneri.get("gerekce") or "")).strip()[:400]}
