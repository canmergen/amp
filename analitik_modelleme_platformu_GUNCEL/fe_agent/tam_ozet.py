# -*- coding: utf-8 -*-
"""fe_agent/tam_ozet.py - KOLON OZETI, TABLONUN TAMAMINDAN.

«Kaynak Tablolar» sayfasindaki kolon ozeti tablonun ILK SATIRLARINDAN degil,
TAMAMINDAN hesaplanir. Butun sayilar burada, kodla hesaplanir.

IKI YOL (ikisi de AYNI kayit yapisini verir; testte birbiriyle karsilastirilir)

  1. VERITABANI (sql_ozet): sunucu tablosu ya da SQL tablosuna dayanan Dataiku
     veri seti. Toplamlar veritabaninda hesaplanir (yalniz SELECT; satirlar
     webapp'e cekilmez). Sirayla:
       - satir sayisi,
       - temel olculer (dolu sayisi, en kucuk / en buyuk, ortalama, standart
         sapma, sifir / negatif / tam sayi olmayan satir, metin uzunluklari ve
         kelime sayisi), kolonlar partiler halinde tek sorguda,
       - farkli deger sayisi (COUNT DISTINCT), partiler halinde,
       - KATEGORIK kolonlarin deger dagilimi (kolon basina bir GROUP BY),
       - surekli sayisal kolonlarin yuzdelikleri (PERCENTILE_CONT), partiler halinde.
     Bir parti hata verirse ikiye bolunerek yeniden denenir; tek basina hata
     veren kolonun o olcusu bos kalir (digerleri etkilenmez).
     Kolonun tipi ve kisisel veri denetimi tablonun ILK SATIRLARINDAN (ornek)
     belirlenir; ornekte tamami bos olan kolonun tipi, dolu satirlarindan
     ayrica okunarak bulunur.

  2. OKUMA (Toplayici): diger Dataiku veri setleri. Tablo PARCA PARCA okunur
     (bellekte tutulmaz) ve olculer biriktirilir. Satir, bos, en kucuk / en
     buyuk, ortalama, standart sapma, oranlar ve uzunluklar TAMDIR. Sinirlar:
       - yuzdelikler icin sayisal degerler bellekte tutulur; toplam DEGER_BUTCE'yi
         asarsa her kolondan rastgele ornek tutulur ve yuzdelikler YAKLASIK olur
         (kayitta "yaklasik"),
       - farkli deger sayisi kolon basina TEKIL_KOLON_SINIR'a kadar tam sayilir;
         asarsa alt sinir olarak yazilir ("tekil_alt").

KOLON TURLERI (kayit_kur; iki yolda da ayni kural)
  kategorik : en cok KATEGORI_TEKIL farkli degeri olan, kimlik benzeri olmayan
              kolon. TAM SAYI kolonlari da (kod, bayrak, sinif numarasi)
              kategoriktir. Butun degerleri ve satir sayilari AYRI saklanir
              (dagilim); ozette en sik uc deger yazar.
  sayısal   : surekli sayi kolonu (en kucuk, yuzdelikler, ortalama ...).
  tarih     : tarih tipinde, tarih nesnesi ya da YYYY-AA-GG bicimli metin.
  metin     : digerleri. "metin_turu": serbest (ortalama en az SERBEST_KELIME
              kelime: dil isleme adayi), kimlik (neredeyse her satirda farkli),
              kisisel (kisisel veri), kisa.

Kisisel veri kolonunun degerleri SAKLANMAZ (dagilimi cikarilmaz).
"""

import datetime
import re
import time

from fe_agent import kaynak_sayfa as ks
from fe_agent import sunucu_tablo

KATEGORI_TEKIL = 250         # en cok bu kadar farkli degeri olan kolon kategoriktir
PARCA_SATIR = 200000         # okuma yolunda bir parcanin satir sayisi
DEGER_BUTCE = 40000000       # okuma yolunda yuzdelik icin bellekte tutulan en cok sayi (butun kolonlar)
ORNEK_EN_AZ = 20000          # butce asilinca kolon basina tutulan en az ornek
TEKIL_KOLON_SINIR = 2000000  # okuma yolunda kolon basina tam sayilan en cok farkli deger
TEKIL_BUTCE = 20000000       # okuma yolunda butun kolonlarda tutulan en cok farkli deger
TOPLU_IFADE = 600            # bir sorgudaki en cok ifade
TEKIL_PARTI = 20             # bir sorguda COUNT DISTINCT alinan kolon
YUZDELIK_PARTI = 6           # bir sorguda yuzdeligi alinan kolon
EN_SIK = 3
DEGER_EN_UZUN = 80
SERBEST_KELIME = 3.0         # ortalama kelime sayisi en az bu kadarsa serbest metin
SERBEST_UZUNLUK = 15.0
YUZDELIKLER = ((0.01, "p1"), (0.05, "p5"), (0.5, "medyan"), (0.95, "p95"), (0.99, "p99"))
_UST = ("SQLServer", "Synapse")
_YUZDELIKSIZ = ("MySQL", "BigQuery")     # PERCENTILE_CONT ... WITHIN GROUP yok
METIN_TURU = {"serbest": "Serbest metin", "kimlik": "Kimlik benzeri", "kisisel": "Kişisel veri", "kisa": "Kısa metin"}


class Durduruldu(Exception):
    """Kullanici hesabi durdurdu."""


# ===========================================================================
# ORTAK: tip, kisisel veri, kayit
# ===========================================================================
DIGER_SATIR_EN_COK = 2000000        # «Başka tablodan kolon»: webapp okuma yolunda oteki tablo en cok bu kadar satir

def bos_metin(s):
    """pandas kolonunda icinde hicbir sey yazmayan metin («» ya da yalniz bosluk) BOS sayilir (Spark ve SQL yoluyla ayni kural)."""
    import pandas as pd
    if not (s.dtype == object or pd.api.types.is_string_dtype(s)):
        return s
    return s.mask(s.map(lambda v: isinstance(v, str) and not v.strip(" ")).fillna(False).astype(bool))


def tur_bul(s):
    """Kolonun turu dolu degerlerinden: "sayısal" / "tarih" / "metin"; dolu deger yoksa None."""
    import pandas as pd
    dolu = s.dropna()
    if not len(dolu):
        return None
    if ks._sayisal_seri(s) is not None:
        return "sayısal"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "tarih"
    if (s.dtype == object or pd.api.types.is_string_dtype(s)) and ks._tarih_nesneleri(dolu) is not None:
        return "tarih"
    return "metin"


def _pii(ad, s=None):
    """(kolon adindan, degerlerden) kisisel veri isareti."""
    from fe_agent import sozluk
    try:
        pii_ad = sozluk._pii_ad_mi(ad)
    except Exception:           # pylint: disable=broad-except
        pii_ad = None
    pii_deger = None
    if s is not None:
        try:
            pii_deger = sozluk._pii_deger_mi(s)
        except Exception:       # pylint: disable=broad-except
            pii_deger = None
    return pii_ad, pii_deger


def _tarih_degeri(v):
    """Veritabanindan / pandas'tan gelen tarih degeri -> datetime (olmazsa None)."""
    try:
        if v is None or v != v:
            return None
    except Exception:           # pylint: disable=broad-except
        return None
    if hasattr(v, "to_pydatetime"):
        v = v.to_pydatetime()
    if isinstance(v, datetime.datetime):
        return v.replace(tzinfo=None)
    if isinstance(v, datetime.date):
        return datetime.datetime(v.year, v.month, v.day)
    if isinstance(v, str):
        liste = ks._tarih_metinleri([v])
        return liste[0] if liste else None
    try:
        import pandas as pd
        return pd.Timestamp(v).to_pydatetime().replace(tzinfo=None)
    except Exception:           # pylint: disable=broad-except
        return None


def _deger_metni(d):
    if isinstance(d, float):
        return ks._hucre(d)
    m = str(d)
    return m if len(m) <= DEGER_EN_UZUN else m[:DEGER_EN_UZUN - 1] + "…"


def kategorik_aday(ham):
    """Kolon kategorik mi (deger dagilimi cikarilacak mi): en cok KATEGORI_TEKIL farkli deger; kimlik benzeri degil;
    sayi ise tam sayi; metin ise kisisel veri ve uzun metin degil."""
    from fe_agent import sozluk
    n, tekil = ham.get("n") or 0, ham.get("tekil")
    if not n or tekil is None or ham.get("tekil_alt") or tekil > KATEGORI_TEKIL:
        return False
    if tekil > 1 and float(tekil) / n > sozluk.KIMLIK_ESIK:
        return False
    if ham.get("tur") == "sayısal":
        return bool(ham.get("tam"))
    if ham.get("tur") == "metin":
        return (not ham.get("metin_tarih") and not ham.get("pii_ad") and not ham.get("pii_deger")
                and (ham.get("uz_ort") or 0) <= sozluk.UZUN_METIN)
    return False


def kimlik_mi(ham):
    """Sayi kolonu KIMLIK BENZERI mi: hepsi tam sayi, cok degerli ve (neredeyse her satirda farkli deger ya da adi
    kimlik / numara diyor). Boyle bir kolonda ortalama, sapma ve yuzdelikler bir sey soylemez: kayda yazilmaz,
    dil modeline gitmez. Doner: "" | "oran" (neredeyse her satirda farkli) | "ad" (kolon adindan).
    (Spark yolunda karar kumede verilir ve ham["kimlik"] ile gelir; ayni kural: ozet_spark._kimlik_mi.)"""
    from fe_agent import ozet_spark, sozluk
    if "kimlik" in ham:
        return ham.get("kimlik") or ""
    n, tekil = ham.get("n") or 0, ham.get("tekil") or 0
    if ham.get("tur") != "sayısal" or not n or not ham.get("tam") or ham.get("tekil_alt") or tekil <= KATEGORI_TEKIL * ozet_spark.ADAY_PAY:
        return ""
    if float(tekil) / n > sozluk.KIMLIK_ESIK:
        return "oran"
    return "ad" if ham.get("ad") and ozet_spark.kimlik_adi(ham["ad"]) else ""


KIMLIK_NEDENI = {"oran": "neredeyse her satırda farklı değer", "ad": "kolon adı kimlik / numara olduğunu söylüyor ve çok farklı değer var"}


def kayit_kur(ham, satir):
    """Ham olculerden kolonun ozet kaydi ve (kategorikse) dagilimi: (kayit, dagilim | None).
    dagilim: [[deger metni, satir sayisi], ...] (coktan aza). HESAP SURERKEN (kismi sonuc) olculeri henuz gelmemis
    kolonun kaydi {"tur", "bekliyor": True}; yuzdelikleri bekleyen sayi kolonunda "bekleyen": ["yuzdelik"]."""
    from fe_agent import sozluk
    if "n" not in ham:
        return {"tur": ham.get("tur") or "metin", "bekliyor": True}, None
    n = int(ham.get("n") or 0)
    # dolu: farkli degerlerin ICINDEN sayildigi bos olmayan deger sayisi (hizli taramadan gelen kolonda hizli taramada bakilanlar)
    k = {"bos": round(1.0 - float(n) / satir, 6) if satir else None, "tekil": int(ham.get("tekil") or 0) if n else 0, "dolu": n}
    if ham.get("tekil_alt"):
        k["tekil_alt"] = True
    if ham.get("tekil_yaklasik") and n:
        k["tekil_yaklasik"] = True      # Spark yolunda kategorik olmayan kolon: farkli deger sayisi yaklasik
    tur = ham.get("tur")
    if not n or tur is None:
        k["tur"] = tur or "metin"
        return k, None
    if kategorik_aday(ham) and ham.get("sayim") is not None and len(ham["sayim"]) <= KATEGORI_TEKIL:
        dag = sorted(([_deger_metni(d), int(a)] for d, a in ham["sayim"].items()), key=lambda x: (-x[1], x[0]))
        k.pop("tekil_yaklasik", None)       # kategorik kolonun degerleri tek tek sayildi: kesin
        k.update({"tur": "kategorik", "kaynak_tur": tur, "tekil": len(dag),
                  "en_sik": [[d, round(float(a) / satir, 6)] for d, a in dag[:EN_SIK]]})
        if tur == "sayısal":
            k.update({"min": ks._sayi(ham.get("min")), "max": ks._sayi(ham.get("max")), "tam": True})
        return k, dag
    if tur == "sayısal" and kimlik_mi(ham):
        # KIMLIK BENZERI: yalniz doluluk, farkli deger sayisi ve aralik. Dagilim olculeri yazilmaz.
        k.update({"tur": "sayısal", "min": ks._sayi(ham.get("min")), "max": ks._sayi(ham.get("max")), "tam": True,
                  "kimlik": KIMLIK_NEDENI[kimlik_mi(ham)]})
        return k, None
    if tur == "sayısal":
        if ham.get("kismi") and "yuzdelik" not in ham and not ham.get("yuzdelik_yok"):
            k["bekleyen"] = ["yuzdelik"]
        k.update({"tur": "sayısal", "min": ks._sayi(ham.get("min")), "max": ks._sayi(ham.get("max")),
                  "ort": ks._sayi(ham.get("ort")), "std": ks._sayi(ham.get("std")) if n > 1 else None,
                  "sifir": round(float(ham.get("sifir") or 0) / satir, 6),
                  "negatif": round(float(ham.get("negatif") or 0) / satir, 6), "tam": bool(ham.get("tam"))})
        for _oran, ad in YUZDELIKLER:
            k[ad] = ks._sayi((ham.get("yuzdelik") or {}).get(ad))
        if ham.get("yaklasik"):
            k["yaklasik"] = True
        return k, None
    if tur == "tarih" or ham.get("metin_tarih"):
        k["tur"] = "tarih"
        if tur == "metin":
            k["metin_tarih"] = True
        en_k, en_b = _tarih_degeri(ham.get("t_min")), _tarih_degeri(ham.get("t_max"))
        if en_k is not None and en_b is not None:
            k.update({"min": ks._hucre(en_k), "max": ks._hucre(en_b), "gun": int((en_b - en_k).days)})
        return k, None
    k["tur"] = "metin"
    uz_ort, kelime = ham.get("uz_ort"), ham.get("kelime_ort")
    if ham.get("uz_min") is not None:
        k.update({"uz_min": int(ham["uz_min"]), "uz_ort": ks._sayi(round(float(uz_ort or 0), 2)), "uz_max": int(ham["uz_max"]),
                  "kelime_ort": ks._sayi(round(float(kelime or 0), 2))})
    if ham.get("pii_ad") or ham.get("pii_deger"):
        k["metin_turu"] = "kisisel"
        k["saklanmaz"] = ("kişisel veri (kolon adı: %s)" % ham["pii_ad"]) if ham.get("pii_ad") \
            else "kişisel veri (değer deseni: %s)" % ham["pii_deger"]
    elif (kelime or 0) >= SERBEST_KELIME and (uz_ort or 0) >= SERBEST_UZUNLUK:
        k["metin_turu"] = "serbest"
    elif float(k["tekil"]) / n > sozluk.KIMLIK_ESIK:
        k["metin_turu"] = "kimlik"
    else:
        k["metin_turu"] = "kisa"
    return k, None


# ---------------------------------------------------------------------------
# TAKVIM: tarih niteligindeki kolonun gun (ya da donem) basina satir sayisindan gun / ay / yil ozeti. Butun sayilar
# burada, kodla hesaplanir (dil modeli hesaplamaz). Zaman pencerelerini (son N gun / ay) kurmak icin gereken bilgi:
# veri hangi tarihten hangisine uzaniyor, gunluk mu aylik mi, arada eksik gun / ay var mi.
# ---------------------------------------------------------------------------
TAKVIM_YIL = (1900, 2100)        # bunun disindaki tarihler (or. 9999-12-31 «acik uclu» isareti) araliga KATILMAZ, ayri sayilir
TAKVIM_EKSIK_LISTE = 24          # ozetteki eksik ay listesinin en cok uzunlugu
TAKVIM_GECERSIZ_PAY = 0.01       # tam sayi kolonu, degerlerinin en cok bu kadari gecersizse tarih sayilir


def _takvim_gunu(anahtar, bicim):
    """Sayimin anahtari -> datetime.date; tarih degilse None. bicim: "tarih" / "metin" ("YYYY-AA-GG..."), "yyyymmdd", "yyyymm"."""
    try:
        a = str(anahtar).strip()
        if bicim in ("yyyymmdd", "yyyymm"):
            v = int(float(a))
            return datetime.date(v // 10000, v // 100 % 100, v % 100) if bicim == "yyyymmdd" else datetime.date(v // 100, v % 100, 1)
        return datetime.date(int(a[0:4]), int(a[5:7]), int(a[8:10]))
    except Exception:           # pylint: disable=broad-except
        return None


def takvim_ozeti(bicim, satirlar):
    """[[anahtar, satir sayisi, (saat bilgisi olan satir)]] -> (ozet, gunler). gunler: [["YYYY-AA-GG", satir sayisi]] (tarih
    sirali; "yyyymm" biciminde ayin ilk gunu). ozet: {"duzey": "gün" | "ay", "ilk", "son", "gun": farkli gun, "eksik_gun",
    "ay": farkli ay, "eksik_ay", "eksik_ay_liste", "yil", "saatli", "gecersiz": tarih olmayan ya da TAKVIM_YIL disindaki
    satir, "satir": takvime giren satir, "ay_en_az", "ay_en_cok": bir aydaki en az / en cok satir}. Gecerli gun yoksa (None, [])."""
    gun, gecersiz, saatli = {}, 0, 0
    for x in satirlar or []:
        g, adet = _takvim_gunu(x[0], bicim), int(x[1])
        if g is None or not TAKVIM_YIL[0] <= g.year <= TAKVIM_YIL[1]:
            gecersiz += adet
            continue
        gun[g] = gun.get(g, 0) + adet
        saatli += int(x[2]) if len(x) > 2 and x[2] else 0
    if not gun:
        return None, []
    sirali = sorted(gun)
    ilk, son = sirali[0], sirali[-1]
    aylar = {}
    for g in sirali:
        aylar[(g.year, g.month)] = aylar.get((g.year, g.month), 0) + gun[g]
    # AYLIK veri: donem bicimi (YYYYAA) ya da her ayda TEK gun (ay sonu / ay basi fotografi)
    aylik = bicim == "yyyymm" or (len(gun) > 1 and len(gun) == len(aylar))
    eksik_aylar, y, m = [], ilk.year, ilk.month
    while (y, m) <= (son.year, son.month):
        if (y, m) not in aylar:
            eksik_aylar.append("%04d-%02d" % (y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    ozet = {"duzey": "ay" if aylik else "gün", "ilk": ilk.isoformat(), "son": son.isoformat(), "gun": len(gun),
            "eksik_gun": None if aylik else (son - ilk).days + 1 - len(gun), "ay": len(aylar), "eksik_ay": len(eksik_aylar),
            "eksik_ay_liste": eksik_aylar[:TAKVIM_EKSIK_LISTE], "yil": len(set(a[0] for a in aylar)), "saatli": saatli > 0,
            "gecersiz": int(gecersiz), "satir": int(sum(gun.values())), "ay_en_az": int(min(aylar.values())), "ay_en_cok": int(max(aylar.values()))}
    return ozet, [[g.isoformat(), int(gun[g])] for g in sirali]


def takvim_dokumu(gunler, satir):
    """Gun basina sayimdan YIL ve AY dokumu: {"yil": [[yil, satir, oran]], "ay": [["YYYY-AA", satir, oran]]} (oran
    tablonun satir sayisina gore)."""
    yil, ay = {}, {}
    for g, adet in gunler or []:
        yil[g[:4]] = yil.get(g[:4], 0) + int(adet)
        ay[g[:7]] = ay.get(g[:7], 0) + int(adet)
    oran = lambda a: round(float(a) / satir, 6) if satir else None    # noqa: E731
    return {"yil": [[k, yil[k], oran(yil[k])] for k in sorted(yil)], "ay": [[k, ay[k], oran(ay[k])] for k in sorted(ay)]}


def _takvim_uygula(kayit, ham, sayimdan=True):
    """Kolonun kaydina takvim ozetini ekler: (kayit, gunler | None).
      - Spark isinin saydigi takvim (ham["takvim"]: tarih tipi, tarih yazili metin, YYYYAAGG / YYYYAA tam sayi);
      - kategorik cikan DONEM kolonu (butun degerleri YYYYAA / YYYYAAGG): degerlerinin sayimindan (sayimdan=True;
        orneklemden gelen sayimda UYGULANMAZ: orneklem donem kacirmis olabilir).
    Tam sayi yazilmis tarih kolonu (kategorik degilse) sayi degil TARIH kaydi olur (ortalama / yuzdelik anlamsizdir)."""
    t = ham.get("takvim") if isinstance(ham.get("takvim"), dict) else None
    if t and t.get("gunler") is not None:
        ozet, gunler = takvim_ozeti(t.get("bicim"), t["gunler"])
        if not ozet:
            return kayit, None
        sayi_tarih = t.get("bicim") in ("yyyymmdd", "yyyymm")
        if sayi_tarih and ozet["gecersiz"] > TAKVIM_GECERSIZ_PAY * max(1, ozet["satir"]):
            return kayit, None              # degerlerinin onemli bir bolumu tarih degil: sayi kolonu olarak kalir
        if sayi_tarih and kayit.get("tur") == "sayısal":
            kayit = {"bos": kayit.get("bos"), "tekil": ozet["gun"], "tur": "tarih", "sayi_tarih": t["bicim"], "min": ozet["ilk"], "max": ozet["son"],
                     "gun": (datetime.date.fromisoformat(ozet["son"]) - datetime.date.fromisoformat(ozet["ilk"])).days}
        if kayit.get("tur") in ("tarih", "kategorik"):
            return dict(kayit, takvim=ozet), gunler
        return kayit, None
    sayim = ham.get("sayim")
    if sayimdan and kayit.get("tur") == "kategorik" and kayit.get("kaynak_tur") == "sayısal" and isinstance(sayim, dict) and sayim:
        from fe_agent import ozet_spark
        try:
            bicim = ozet_spark._sayi_tarih_bicimi(min(sayim), max(sayim))
        except Exception:       # pylint: disable=broad-except
            bicim = ""
        if bicim and all(_takvim_gunu(d, bicim) is not None for d in sayim):
            ozet, gunler = takvim_ozeti(bicim, [[d, a] for d, a in sayim.items()])
            if ozet and not ozet["gecersiz"]:
                return dict(kayit, takvim=ozet, sayi_tarih=bicim), gunler
    return kayit, None


def _sonuc(hamlar, sira, satir, motor, yaklasik=False):
    kolon, dagilim, takvim = {}, {}, {}
    for ad in sira:
        hamlar[ad].setdefault("ad", ad)             # (kimlik benzeri kararinda kolon adi da kullanilir)
        kayit, dag = kayit_kur(hamlar[ad], satir)
        kayit, gunler = _takvim_uygula(kayit, hamlar[ad])
        if hamlar[ad].get("hata"):
            kayit["hata"] = hamlar[ad]["hata"]
        kolon[ad] = kayit
        if dag is not None:
            dagilim[ad] = dag
        if gunler:
            takvim[ad] = gunler
    ozet = {"satir": int(satir), "kolon": kolon, "motor": motor, "yaklasik": bool(yaklasik), "tam": True}
    if takvim:
        ozet["takvim_gun"] = takvim             # gun basina satir sayilari (kaynak_sayfa ayri dosyaya yazar)
    return ozet, dagilim


# ===========================================================================
# OKUMA YOLU: parca parca biriktirme
# ===========================================================================
class _Kolon(object):
    def __init__(self, ad, ipucu=None):
        self.ad, self.tur = ad, ipucu
        self.n = 0
        self.sayim, self.kume, self.tekil_alt, self.tekil_son = {}, None, False, 0
        self.pii_ad, self.pii_deger, self.pii_bakildi = _pii(ad)[0], None, False
        self.min = self.max = None
        self.n_s, self.ort, self.m2, self.sifir, self.negatif, self.tam = 0, 0.0, 0.0, 0, 0, True
        self.parcalar, self.ornek, self.ornek_dolu, self.gorulen = [], None, 0, 0
        self.uz_min = self.uz_max = None
        self.uz_top = self.kelime_top = 0
        self.metin_tarih, self.t_min, self.t_max = True, None, None

    # ---- farkli degerler ----
    def _tekil(self, degerler, adetler):
        if self.tekil_alt:
            return
        if self.sayim is not None:
            if len(degerler) <= 4 * KATEGORI_TEKIL:
                for d, a in zip(degerler, adetler):
                    self.sayim[d] = self.sayim.get(d, 0) + int(a)
                if len(self.sayim) <= KATEGORI_TEKIL:
                    return
            self.kume, self.sayim = set(self.sayim), None
        self.kume.update(degerler)
        if len(self.kume) > TEKIL_KOLON_SINIR:
            self.birak()

    def birak(self):
        """Farkli deger sayimi birakilir: o ana kadarki sayi ALT SINIR olarak kalir."""
        if self.kume is not None:
            self.tekil_alt, self.tekil_son, self.kume = True, len(self.kume), None

    def tekil(self):
        return self.tekil_son if self.tekil_alt else len(self.sayim if self.sayim is not None else self.kume)

    # ---- sayisal ----
    def _sayisal(self, v, rng):
        import numpy as np
        n2, ort2 = len(v), float(v.mean())
        fark = ort2 - self.ort
        toplam = self.n_s + n2
        self.m2 += float(((v - ort2) ** 2).sum()) + fark * fark * self.n_s * n2 / toplam
        self.ort += fark * n2 / toplam
        self.n_s = toplam
        en_k, en_b = float(v.min()), float(v.max())
        self.min = en_k if self.min is None else min(self.min, en_k)
        self.max = en_b if self.max is None else max(self.max, en_b)
        self.sifir += int((v == 0).sum())
        self.negatif += int((v < 0).sum())
        self.tam = self.tam and bool((v == np.round(v)).all())
        if self.ornek is None:
            self.parcalar.append(v)
        else:
            self._ornekle(v, rng)
        self.gorulen += n2

    def ornege_gec(self, boy, rng):
        """Butun degerler yerine `boy` degerlik rastgele ornek tutulur (yuzdelikler yaklasik olur)."""
        import numpy as np
        if self.ornek is not None:
            return
        hepsi = np.concatenate(self.parcalar) if self.parcalar else np.empty(0)
        self.parcalar = []
        self.ornek = np.empty(boy, dtype="float64")
        al = hepsi if len(hepsi) <= boy else rng.choice(hepsi, boy, replace=False)
        self.ornek[:len(al)] = al
        self.ornek_dolu = len(al)

    def _ornekle(self, v, rng):
        """Hazne orneklemesi: su ana kadar gorulen her deger ornekte esit olasilikla bulunur."""
        import numpy as np
        boy, bas = len(self.ornek), self.gorulen
        if self.ornek_dolu < boy:                       # ornek henuz dolmadi: dogrudan eklenir
            al = min(boy - self.ornek_dolu, len(v))
            self.ornek[self.ornek_dolu:self.ornek_dolu + al] = v[:al]
            self.ornek_dolu += al
            v, bas = v[al:], bas + al
            if not len(v):
                return
        sira = np.arange(bas + 1, bas + len(v) + 1, dtype="float64")
        for x in v[rng.random_sample(len(v)) < (boy / sira)]:
            self.ornek[rng.randint(boy)] = x

    def tutulan(self):
        return sum(len(p) for p in self.parcalar) if self.ornek is None else 0

    # ---- bir parca ----
    def ekle(self, s, rng):
        import numpy as np
        import pandas as pd
        s = bos_metin(s)
        dolu = s.dropna()
        if not len(dolu):
            return
        if not self.pii_bakildi:                        # kisisel veri deger deseni: ilk dolu parcadan
            self.pii_bakildi, self.pii_deger = True, _pii(self.ad, s)[1]
        if self.tur is None:
            self.tur = tur_bul(s)
        if self.tur == "sayısal":
            sayi = ks._sayisal_seri(s)
            if sayi is None:
                sayi = pd.to_numeric(dolu, errors="coerce").dropna()
            v = sayi.to_numpy(dtype="float64")
            v = v[np.isfinite(v)]
            if not len(v):
                return
            self.n += len(v)
            self._sayisal(v, rng)
            d, a = np.unique(v, return_counts=True)
            self._tekil(d.tolist(), a.tolist())
        elif self.tur == "tarih":
            if pd.api.types.is_datetime64_any_dtype(dolu):
                liste = None
                en_k, en_b = _tarih_degeri(dolu.min()), _tarih_degeri(dolu.max())
                if getattr(dolu.dt, "tz", None) is not None:
                    dolu = dolu.dt.tz_localize(None)
                d, a = np.unique(dolu.to_numpy().astype("datetime64[s]").astype("int64"), return_counts=True)
            else:
                liste = ks._tarih_nesneleri(dolu)
                if liste is None:
                    liste = [x for x in (_tarih_degeri(v) for v in dolu) if x is not None]
                if not liste:
                    return
                en_k, en_b = min(liste), max(liste)
                sayac = pd.Series(liste, dtype=object).value_counts()
                d, a = list(sayac.index), list(sayac.values)
            self.n += len(dolu) if liste is None else len(liste)
            self.t_min = en_k if self.t_min is None else min(self.t_min, en_k)
            self.t_max = en_b if self.t_max is None else max(self.t_max, en_b)
            self._tekil(list(d), list(a))
        else:
            if pd.api.types.is_numeric_dtype(dolu) and not pd.api.types.is_bool_dtype(dolu):
                # metin kolonu bu parcada sayi olarak okunmus: tam sayilar ".0" eki olmadan metne cevrilir
                m = dolu.map(lambda v: str(int(v)) if float(v) == int(v) else str(v))
            else:
                m = dolu.astype(str)
            self.n += len(m)
            uz = m.str.len()
            self.uz_min = int(uz.min()) if self.uz_min is None else min(self.uz_min, int(uz.min()))
            self.uz_max = int(uz.max()) if self.uz_max is None else max(self.uz_max, int(uz.max()))
            self.uz_top += int(uz.sum())
            self.kelime_top += int((uz - m.str.replace(" ", "", regex=False).str.len() + 1).sum())
            sayac = m.value_counts()
            if self.metin_tarih:
                liste = ks._tarih_metinleri(list(sayac.index))
                if liste is None:
                    self.metin_tarih = False
                else:
                    self.t_min = min(liste) if self.t_min is None else min(self.t_min, min(liste))
                    self.t_max = max(liste) if self.t_max is None else max(self.t_max, max(liste))
            self._tekil(list(sayac.index), list(sayac.values))

    def ham(self):
        import numpy as np
        h = {"tur": self.tur, "n": self.n, "tekil": self.tekil() if self.n else 0, "tekil_alt": self.tekil_alt,
             "pii_ad": self.pii_ad, "pii_deger": self.pii_deger, "sayim": self.sayim}
        if self.tur == "sayısal" and self.n:
            dizi = (np.concatenate(self.parcalar) if self.parcalar else np.empty(0)) if self.ornek is None \
                else self.ornek[:self.ornek_dolu]
            q = np.percentile(dizi, [o * 100 for o, _a in YUZDELIKLER]) if len(dizi) else []
            h.update({"min": self.min, "max": self.max, "ort": self.ort,
                      "std": (self.m2 / (self.n_s - 1)) ** 0.5 if self.n_s > 1 else None,
                      "sifir": self.sifir, "negatif": self.negatif, "tam": self.tam,
                      "yuzdelik": {ad: float(q[i]) for i, (_o, ad) in enumerate(YUZDELIKLER)} if len(dizi) else {},
                      "yaklasik": self.ornek is not None})
        elif self.tur == "tarih":
            h.update({"t_min": self.t_min, "t_max": self.t_max})
        elif self.tur == "metin" and self.n:
            h.update({"uz_min": self.uz_min, "uz_max": self.uz_max, "uz_ort": float(self.uz_top) / self.n,
                      "kelime_ort": float(self.kelime_top) / self.n, "metin_tarih": self.metin_tarih,
                      "t_min": self.t_min, "t_max": self.t_max})
        return h


class Toplayici(object):
    """Tablonun parcalarini (DataFrame) alir, olculeri biriktirir. bitir(): (ozet, dagilim)."""

    def __init__(self, ipuclari=None):
        import numpy as np
        self.ipuclari = ipuclari or {}
        self.kolon, self.sira, self.satir, self.yaklasik = {}, [], 0, False
        self.rng = np.random.RandomState(7)

    def ekle(self, df):
        self.satir += int(len(df))
        for c in df.columns:
            ad = str(c)
            if ad not in self.kolon:
                self.kolon[ad] = _Kolon(ad, self.ipuclari.get(ad))
                self.sira.append(ad)
            self.kolon[ad].ekle(df[c], self.rng)
        self._butce()

    def _butce(self):
        kolonlar = list(self.kolon.values())
        if not self.yaklasik and sum(k.tutulan() for k in kolonlar) > DEGER_BUTCE:
            sayisal = [k for k in kolonlar if k.tur == "sayısal"]
            boy = max(ORNEK_EN_AZ, DEGER_BUTCE // (2 * max(1, len(sayisal))))
            for k in sayisal:
                k.ornege_gec(boy, self.rng)
            self.yaklasik = True
        tutulan = sorted((k for k in kolonlar if k.kume is not None), key=lambda k: -len(k.kume))
        toplam = sum(len(k.kume) for k in tutulan)
        for k in tutulan:                               # butce asildiysa en buyukten baslanarak birakilir
            if toplam <= TEKIL_BUTCE:
                break
            toplam -= len(k.kume)
            k.birak()

    def bitir(self):
        hamlar = {ad: self.kolon[ad].ham() for ad in self.sira}
        return _sonuc(hamlar, self.sira, self.satir, "okuma", any(h.get("yaklasik") for h in hamlar.values()))


def ipucu(tip_adi):
    """Veri setinin semasindaki tip adi -> kolon turu ipucu (okuma yolunda pandas'in tahminine birakilmaz)."""
    tip_adi = str(tip_adi or "")
    if tip_adi in ("tam sayı", "ondalıklı"):
        return "sayısal"
    if tip_adi == "tarih":
        return "tarih"
    if tip_adi in ("metin", "mantıksal"):
        return "metin"
    return None


def _parcalar(ad):
    """Dataiku veri setini parca parca okur (uretec)."""
    import dataiku
    return dataiku.Dataset(ad).iter_dataframes(chunksize=PARCA_SATIR)


def okuma_ozet(parcalar, ipuclari=None, ilerleme=None, dur=None):
    t = Toplayici(ipuclari)
    for df in parcalar:
        if dur and dur():
            raise Durduruldu()
        t.ekle(df)
        if ilerleme:
            ilerleme("%s satır okundu" % format(t.satir, ",d").replace(",", "."))
    return t.bitir()


# ===========================================================================
# VERITABANI YOLU
# ===========================================================================
def _dolu_sql(tip, k, ham):
    """Metin kolonunun, icinde hicbir sey yazmayan degerleri («» ya da yalniz bosluk) BOS sayan SQL ifadesi; oteki turlerde
    kolonun kendisi. Oracle'da '' zaten bostur (<> '' karsilastirmasi hicbir satiri tutmaz): orada IS NOT NULL sorulur."""
    if ham.get("tur") != "metin":
        return k
    return "CASE WHEN LTRIM(RTRIM(%s)) %s THEN %s END" % (k, "IS NOT NULL" if tip == "Oracle" else "<> ''", k)


def _ifadeler(tip, k, ham):
    """Kolonun temel olcu ifadeleri (sonuclari _isle ayni sirayla okur)."""
    uz = "LEN" if tip in _UST else "CHAR_LENGTH" if tip in ("Teradata", "MySQL") else "LENGTH"
    std = "STDEV" if tip in _UST else "STDDEV_SAMP"
    tur = ham.get("tur")
    if tur == "sayısal":
        return ["COUNT(%s)" % k, "MIN(%s)" % k, "MAX(%s)" % k, "AVG(%s * 1.0)" % k, "%s(%s)" % (std, k),
                "SUM(CASE WHEN %s = 0 THEN 1 ELSE 0 END)" % k, "SUM(CASE WHEN %s < 0 THEN 1 ELSE 0 END)" % k,
                "SUM(CASE WHEN %s <> FLOOR(%s) THEN 1 ELSE 0 END)" % (k, k)]
    if tur == "tarih":
        return ["COUNT(%s)" % k, "MIN(%s)" % k, "MAX(%s)" % k]
    if tur == "metin":
        k = _dolu_sql(tip, k, ham)
        u = "%s(%s)" % (uz, k)
        ifade = ["COUNT(%s)" % k, "MIN(%s)" % u, "AVG(%s * 1.0)" % u, "MAX(%s)" % u,
                 "AVG((%s - COALESCE(%s(REPLACE(%s, ' ', '')), 0) + 1) * 1.0)" % (u, uz, k)]
        if ham.get("metin_tarih"):
            ifade += ["MIN(%s)" % k, "MAX(%s)" % k,
                      "SUM(CASE WHEN %s IS NOT NULL AND %s NOT LIKE '____-__-__%%' THEN 1 ELSE 0 END)" % (k, k)]
        return ifade
    return ["COUNT(%s)" % k]


def _isle(ham, r):
    tur = ham.get("tur")
    ham["n"] = ks._sayi(r[0]) or 0
    if tur == "sayısal":
        ham.update({"min": r[1], "max": r[2], "ort": r[3], "std": r[4], "sifir": ks._sayi(r[5]) or 0,
                    "negatif": ks._sayi(r[6]) or 0, "tam": not (ks._sayi(r[7]) or 0)})
    elif tur == "tarih":
        ham.update({"t_min": r[1], "t_max": r[2]})
    elif tur == "metin":
        ham.update({"uz_min": ks._sayi(r[1]), "uz_ort": ks._sayi(r[2]), "uz_max": ks._sayi(r[3]), "kelime_ort": ks._sayi(r[4])})
        if ham.get("metin_tarih"):
            ham.update({"t_min": r[5], "t_max": r[6]})
            if (ks._sayi(r[7]) or 0) or _tarih_degeri(r[5]) is None or _tarih_degeri(r[6]) is None:
                ham["metin_tarih"] = False


def _toplu(sor, hedef, ogeler, on_ek="SELECT "):
    """ogeler: [(anahtar, [ifade, ...])]. Tek sorguda dener; hata verirse ikiye bolerek yeniden dener.
    Doner: {anahtar: satir dilimi | None (tek basina da hata verdi)}."""
    if not ogeler:
        return {}
    try:
        # her ifadeye kisa bir takma ad (A0, A1, ...): sonuc kolonlarinin adi uzun ya da ayni olmasin
        ifadeler_ = [i for _a, ifadeler in ogeler for i in ifadeler]
        satir = sor("%s%s FROM %s" % (on_ek, ", ".join("%s AS A%d" % (i, n) for n, i in enumerate(ifadeler_)), hedef))[0]
    except Durduruldu:
        raise
    except Exception:           # pylint: disable=broad-except
        if len(ogeler) == 1:
            return {ogeler[0][0]: None}
        orta = len(ogeler) // 2
        cikti = _toplu(sor, hedef, ogeler[:orta], on_ek)
        cikti.update(_toplu(sor, hedef, ogeler[orta:], on_ek))
        return cikti
    cikti, i = {}, 0
    for anahtar, ifadeler in ogeler:
        cikti[anahtar] = satir[i:i + len(ifadeler)]
        i += len(ifadeler)
    return cikti


def _partiler(ogeler, ifade_siniri=None, adet_siniri=None):
    parti, ifade = [], 0
    for oge in ogeler:
        if parti and ((ifade_siniri and ifade + len(oge[1]) > ifade_siniri) or (adet_siniri and len(parti) >= adet_siniri)):
            yield parti
            parti, ifade = [], 0
        parti.append(oge)
        ifade += len(oge[1])
    if parti:
        yield parti


def _temel(sor, tip, hedef, kolonlar, hamlar):
    """Temel olculer. Sayisal ifadeleri hata veren kolon METIN olarak, o da olmazsa yalniz dolu sayisiyla denenir."""
    kalan = list(kolonlar)
    for _tur in range(3):
        yeniden = []
        ogeler = [(k, _ifadeler(tip, k, hamlar[k])) for k in kalan]
        for parti in _partiler(ogeler, ifade_siniri=TOPLU_IFADE):
            for k, r in _toplu(sor, hedef, parti).items():
                if r is not None:
                    _isle(hamlar[k], r)
                elif hamlar[k].get("tur") == "sayısal":
                    hamlar[k]["tur"] = "metin"
                    yeniden.append(k)
                elif hamlar[k].get("tur") is not None:
                    hamlar[k].update({"tur": None, "metin_tarih": False, "hata": "ölçüler hesaplanamadı"})
                    yeniden.append(k)
                else:
                    hamlar[k].update({"n": 0, "hata": "kolon okunamadı"})
        kalan = yeniden
        if not kalan:
            break


def sql_ozet(calistir, tip, hedef, ornek, ilerleme=None, dur=None, ipuclari=None):
    """Kolon ozeti VERITABANINDA, tablonun tamamindan. calistir(sql) -> satir listesi. ornek: tablonun ilk satirlari
    (kolon listesi, tipler ve kisisel veri denetimi icin). ipuclari: {kolon: tur} (veri setinin semasindan; ornekten
    cikan ture ONCELIKLIDIR). Doner: (ozet, dagilim). Ilk sorgu hata verirse istisna."""
    import pandas as pd
    from fe_agent import adim_birlestirme
    ilerleme = ilerleme or (lambda m: None)

    def sor(sql):
        if dur and dur():
            raise Durduruldu()
        return calistir(sql)
    ilerleme("satırlar sayılıyor")
    satir = int(ks._sayi(sor("SELECT COUNT(*) AS A0 FROM %s" % hedef)[0][0]) or 0)
    sira = [str(c) for c in ornek.columns]
    hamlar, guvenli = {}, []
    for c in ornek.columns:
        ad, s = str(c), bos_metin(ornek[c])
        tur = (ipuclari or {}).get(ad) or tur_bul(s)
        pii_ad, pii_deger = _pii(ad, s)
        hamlar[ad] = {"tur": tur, "n": 0, "tekil": None, "pii_ad": pii_ad, "pii_deger": pii_deger, "sayim": None,
                      "metin_tarih": tur == "metin" and ks._tarih_metinleri(list(pd.unique(s.dropna().astype(str)))) is not None}
        if sunucu_tablo._AD.match(ad):
            guvenli.append(ad)
        else:
            hamlar[ad].update({"tur": None, "hata": "kolon adı sorguya güvenle yazılamıyor"})
    if not satir:
        return _sonuc(hamlar, sira, 0, "veritabanı")
    ilerleme("temel ölçüler")
    _temel(sor, tip, hedef, guvenli, hamlar)
    # ornekte tamami bos gorunen ama tabloda dolu satiri olan kolon: tipi dolu satirlarindan bulunur
    bilinmeyen = [k for k in guvenli if hamlar[k]["tur"] is None and hamlar[k]["n"] and not hamlar[k].get("hata")]
    for k in bilinmeyen:
        for sql in adim_birlestirme._ilk_satir_sqlleri(tip, "SELECT %s AS A0 FROM %s WHERE %s IS NOT NULL" % (k, hedef, k), 200):
            try:
                s = bos_metin(pd.Series([r[0] for r in sor(sql)]))
            except Durduruldu:
                raise
            except Exception:   # pylint: disable=broad-except
                continue
            hamlar[k]["tur"] = tur_bul(s) or "metin"
            hamlar[k]["pii_deger"] = _pii(k, s)[1]
            break
    _temel(sor, tip, hedef, [k for k in bilinmeyen if hamlar[k]["tur"] is not None], hamlar)
    dolu = [k for k in guvenli if hamlar[k]["n"]]
    ilerleme("farklı değer sayıları")
    ogeler = [(k, ["COUNT(DISTINCT %s)" % _dolu_sql(tip, k, hamlar[k])]) for k in dolu]
    for i, parti in enumerate(_partiler(ogeler, adet_siniri=TEKIL_PARTI)):
        ilerleme("farklı değer sayıları (%d / %d kolon)" % (min(len(dolu), (i + 1) * TEKIL_PARTI), len(dolu)))
        for k, r in _toplu(sor, hedef, parti).items():
            hamlar[k]["tekil"] = ks._sayi(r[0]) if r is not None else None
    adaylar = [k for k in dolu if kategorik_aday(hamlar[k])]
    for i, k in enumerate(adaylar):
        ilerleme("kategorik kolonların değerleri (%d / %d kolon)" % (i + 1, len(adaylar)))
        try:
            satirlar = sor("SELECT %s AS A0, COUNT(*) AS A1 FROM %s WHERE %s IS NOT NULL GROUP BY %s" % (k, hedef, _dolu_sql(tip, k, hamlar[k]), k))
        except Durduruldu:
            raise
        except Exception:       # pylint: disable=broad-except
            continue
        if len(satirlar) <= KATEGORI_TEKIL:
            sayisal = hamlar[k]["tur"] == "sayısal"
            hamlar[k]["sayim"] = {(float(d) if sayisal else str(d)): int(a) for d, a in satirlar}
    surekli = [k for k in dolu if hamlar[k]["tur"] == "sayısal" and hamlar[k]["sayim"] is None]
    if surekli and tip not in _YUZDELIKSIZ:
        on_ek = "SELECT TOP 1 " if tip in _UST else "SELECT "
        kalip = "PERCENTILE_CONT(%s) WITHIN GROUP (ORDER BY %s)" + (" OVER ()" if tip in _UST else "")
        ogeler = [(k, [kalip % (o, k) for o, _a in YUZDELIKLER]) for k in surekli]
        for i, parti in enumerate(_partiler(ogeler, adet_siniri=YUZDELIK_PARTI)):
            ilerleme("yüzdelikler (%d / %d kolon)" % (min(len(surekli), (i + 1) * YUZDELIK_PARTI), len(surekli)))
            for k, r in _toplu(sor, hedef, parti, on_ek).items():
                if r is not None:
                    hamlar[k]["yuzdelik"] = {ad: r[j] for j, (_o, ad) in enumerate(YUZDELIKLER)}
    return _sonuc(hamlar, sira, satir, "veritabanı")


def sql_konumu(ad):
    """Dataiku veri seti bir SQL tablosuna dayaniyorsa (baglanti, tip, hedef); degilse None."""
    try:
        import dataiku
        bilgi = dataiku.Dataset(ad).get_location_info() or {}
        if str(bilgi.get("locationInfoType") or "").upper() != "SQL":
            return None
        i = bilgi.get("info") or {}
        baglanti, tablo, sema = str(i.get("connectionName") or ""), str(i.get("table") or ""), str(i.get("schema") or "")
        if not baglanti or not sunucu_tablo._AD.match(tablo) or (sema and not sunucu_tablo._AD.match(sema)):
            return None
        return baglanti, sunucu_tablo._tip(baglanti) or str(i.get("databaseType") or ""), \
            ("%s.%s" % (sema, tablo)) if sema else tablo
    except Exception:           # pylint: disable=broad-except
        return None


YOKLAMA_SN = 3.0             # Spark isi surerken ilerleme dosyasinin yoklanma araligi
ORNEK_SATIR = 100000000      # cok buyuk tabloda ozet once bu buyuklukte RASTGELE ORNEKLEMDEN cikar (sonra tamami)


def _spark_hamlar(sonuc, pii, kismi=False):
    """Isin yazdigi (kismi ya da son) kayittan ham olculer: kisisel veri isaretleri eklenir, sayimlar sozluge cevrilir."""
    hamlar, sira = {}, [str(k) for k in sonuc.get("sira") or []]
    for k in sira:
        h = dict((sonuc.get("hamlar") or {}).get(k) or {})
        h["pii_ad"], h["pii_deger"] = pii[k] if k in pii else (_pii(k)[0], None)
        if isinstance(h.get("sayim"), list):
            sayisal = h.get("tur") == "sayısal"
            h["sayim"] = {(float(d) if sayisal else str(d)): int(a) for d, a in h["sayim"]}
        else:
            h["sayim"] = None
        if kismi:
            h["kismi"] = True
        tk = (sonuc.get("takvim") or {}).get(k)
        if isinstance(tk, dict):
            h["takvim"] = tk            # tarih kolonunun takvimi (tablonun TAMAMINDAN; orneklemden degil)
        hamlar[k] = h
    return hamlar, sira


def _adimlar(sonuc, baslama_sn=None):
    """Isin adimlari ve sureleri; basina Dataiku'nun isi baslatmasi (kuyruk, kaynak ayrilmasi) eklenir."""
    from fe_agent import ozet_spark
    adimlar = [{"kod": a.get("kod"), "ad": a.get("ad"), "durum": a.get("durum"), "sure": a.get("sure"),
                "biten": int(a.get("biten") or 0), "toplam": int(a.get("toplam") or 0)} for a in sonuc.get("adimlar") or []]
    for a, ham in zip(adimlar, sonuc.get("adimlar") or []):
        if ham.get("not"):              # atlanan adimin nedeni (bilerek: hata degil, kisa neden + ipucunda aciklamasi)
            a["not"] = str(ham["not"])[:300]
            if ham.get("bilerek"):
                a.update(bilerek=True, ipucu=str(ham.get("ipucu") or "")[:400])
        # CALISAN ADIMIN GOREV ILERLEMESI (ozet_spark.gorev_izle): biten / toplam Spark gorevi ve, adimin butun isleri
        # basladiysa ("tam") ve yeterince gorev bittiyse, KALAN SURE TAHMINI (gecen sure x kalan gorev / biten gorev).
        g = ham.get("gorev") if isinstance(ham.get("gorev"), dict) else None
        if a["durum"] == "calisiyor" and g:
            try:
                biten, toplam, gecen = int(g.get("biten") or 0), int(g.get("toplam") or 0), float(g.get("gecen") or 0)
            except (TypeError, ValueError):
                continue
            if toplam > 0 and 0 <= biten <= toplam:
                a["gorev"] = {"biten": biten, "toplam": toplam}
                if g.get("tam") and gecen > 0 and biten >= max(ozet_spark.GOREV_EN_AZ, toplam * 0.01) and biten < toplam:
                    a["kalan"] = int(round(gecen * (toplam - biten) / biten))
    if baslama_sn is not None:
        adimlar.insert(0, {"kod": "baslama", "ad": "Dataiku'nun işi başlatması (kuyruk, kaynak ayrılması)", "durum": "bitti",
                           "sure": round(max(0.0, baslama_sn), 1), "biten": 0, "toplam": 0})
    return adimlar


def _kaynak(k):
    """Isin Spark kaynagi (cekirdek, yurutucu, dosya sayisi): yalniz bilinen alanlar; hic yoksa None."""
    ham = k.get("kaynak") if isinstance(k.get("kaynak"), dict) else {}
    sayi = lambda v: int(v) if str(v).lstrip("-").isdigit() else None
    kaynak = {"surum": str(ham.get("surum") or "")[:20], "yerel": str(ham.get("ana") or "").startswith("local"),
              "cekirdek": sayi(ham.get("cekirdek")), "yurutucu": sayi(ham.get("yurutucu")),
              "yurutucu_ayar": sayi(ham.get("yurutucu_ayar")), "yurutucu_cekirdek": sayi(ham.get("yurutucu_cekirdek")),
              "yurutucu_bellek": str(ham.get("yurutucu_bellek") or "")[:12],
              "dinamik": str(ham.get("dinamik") or "").lower() == "true", "dinamik_en_cok": sayi(ham.get("dinamik_en_cok")),
              "dosya": sayi(ham.get("dosya"))}
    return kaynak if ham else None


def _spark_ozet_kur(k, pii, kismi=False, durduruldu=False):
    """Isin (kismi ya da son) kaydindan ozet: (ozet, dagilim). COK BUYUK TABLODA (orneklem varsa) kolon kolon birlestirilir:
      - tablonun TAMAMINDAN olculeri gelmis kolon tamamindan (kesin); yuzdelikleri henuz gelmediyse onlar orneklemden;
      - tamamindan olculeri henuz gelmemis kolon ORNEKLEMDEN ("ornekten": True; oranlar orneklemin satir sayisina gore).
        Bu kolonda DOSYA BILGILERINDEN gelen olculer yine tablonun tamamindan ve kesindir: bos orani, en kucuk, en buyuk
        ("kesin": ["bos", "min", "max"] icinden gelenler);
      - orneklemde kategorik cikan kolon, tamamindaki degerleri sayilana kadar orneklemden (turu degisip durmasin).
    durduruldu: kullanici tam taramayi durdurdu (ozet bu haliyle kalir: "ornek"["yalniz"])."""
    satir = int(k.get("satir") or 0)
    hamlar, sira = _spark_hamlar(k, pii, kismi=kismi)
    orn = k.get("ornek") if isinstance(k.get("ornek"), dict) else None
    if not orn or not orn.get("satir"):
        return _sonuc(hamlar, sira, satir, "spark", True)
    ornek_satir = int(orn["satir"])
    o_hamlar, _s = _spark_hamlar({"sira": sira, "hamlar": orn.get("hamlar") or {}}, pii, kismi=kismi and not orn.get("tamam"))
    dosya = k.get("dosya") if isinstance(k.get("dosya"), dict) else {}
    tam_dagilim_bitti = any(a.get("kod") == "dagilim" and a.get("durum") == "bitti" for a in k.get("adimlar") or [])
    kolon, dagilim, payda, ornekten, takvim = {}, {}, {}, 0, {}
    for ad in sira:
        t_h, o_h = hamlar[ad], o_hamlar.get(ad) or {}
        kullan = "n" in o_h and ("n" not in t_h or (o_h.get("sayim") is not None and t_h.get("sayim") is None and not tam_dagilim_bitti))
        yuzde_ornek, kesin = False, []
        if kullan:
            h, p = dict(o_h), ornek_satir
            d = dosya.get(ad) if isinstance(dosya.get(ad), dict) else {}
            if h.get("tur") == "sayısal" and d.get("min") is not None and d.get("max") is not None:
                h.update(min=d["min"], max=d["max"])
                kesin += ["min", "max"]
            elif h.get("tur") == "tarih" and d.get("t_min") and d.get("t_max"):
                h.update(t_min=d["t_min"], t_max=d["t_max"])
                kesin += ["min", "max"]
        else:
            h, p = t_h, satir
            if "n" in t_h and "yuzdelik" not in t_h and not t_h.get("yuzdelik_yok") and o_h.get("yuzdelik"):
                h, yuzde_ornek = dict(t_h, yuzdelik=o_h["yuzdelik"], yaklasik=True), True
        h.setdefault("ad", ad)
        kayit, dag = kayit_kur(h, p)
        # TAKVIM her zaman tablonun TAMAMINDAN: orneklemden gelen kolonda da (Spark'in saydigi); orneklemin kendi
        # deger sayimindan takvim CIKARILMAZ (orneklem donem kacirmis olabilir)
        kayit, gunler = _takvim_uygula(kayit, dict(h, takvim=t_h.get("takvim")), sayimdan=not kullan)
        if gunler:
            takvim[ad] = gunler
        if kullan:
            kayit["ornekten"] = True
            ornekten += 1
            if satir and d.get("n") is not None and not d.get("nan"):
                kayit["bos"] = round(max(0.0, 1.0 - float(d["n"]) / satir), 6)
                kesin.insert(0, "bos")
            if kesin:
                kayit["kesin"] = kesin
        elif yuzde_ornek:
            kayit["yuzdelik_ornekten"] = True
        kolon[ad] = kayit
        if dag is not None:
            dagilim[ad], payda[ad] = dag, p
    return ({"satir": satir, "kolon": kolon, "motor": "spark", "yaklasik": True, "tam": True, "dagilim_payda": payda, "takvim_gun": takvim,
             "ornek": {"satir": ornek_satir, "hedef": int(orn.get("hedef") or 0), "yontem": orn.get("yontem") or "",
                       "dosya": int(orn.get("dosya") or 0), "toplam_dosya": int(orn.get("toplam_dosya") or 0),
                       "tamam": bool(orn.get("tamam")), "kolon": ornekten, "yalniz": bool(durduruldu),
                       # katman: orneklem donem / segment kolonlarina gore secildiyse dokumu (sayilar haritadan, kesin)
                       "katman": orn.get("katman") or None, "katman_hata": orn.get("katman_hata") or ""},
             # orneklemin dosyalari (fiziksel orneklem veri seti bunlardan yazilir; ekrana gitmez)
             "ornek_dosyalar": list(orn.get("dosyalar") or [])}, dagilim)


def _iliski_tasi(ozet, k):
    """Isin RASTGELE satirlarda olctugu kolonlar arasi bulgular (ozet_spark: «iliski» adimi; fe_agent/kolon_iliski.py)
    ozete tasinir (ozet["iliski"]). Adim atlandiysa / eski isin sonucuysa alan YOKTUR (yorum isi ilk satirlara bakar)."""
    if isinstance(k.get("iliski"), dict):
        ozet["iliski"] = k["iliski"]
    return ozet


def _durdurulan_ozet(k, pii, adimlar, t0):
    """Kullanici tam taramayi durdurdu: orneklem ozeti tamamlanmissa SONUC o ana kadarki ozettir; degilse None."""
    if not isinstance(k, dict) or not (k.get("ornek") or {}).get("tamam"):
        return None
    ozet, dagilim = _spark_ozet_kur(k, pii, durduruldu=True)
    _iliski_tasi(ozet, k)
    ozet["adimlar"] = [dict(a, durum="durduruldu") if a["durum"] in ("calisiyor", "bekliyor") else a for a in adimlar]
    ozet["kaynak"] = _kaynak(k)
    ozet["toplam_sure"] = round(time.time() - t0, 1)
    return ozet, dagilim


def _spark_son_ozet(sonuc, pii):
    """BITEN isin sonucundan ozet. Tam tarama yapildiysa her sey tablonun TAMAMINDAN (orneklem artik gerekmez).
    COK BUYUK TABLODA tam tarama ISTENMEDIYSE (sonuc["tam_tarama"] False; orneklem tamam): olculer orneklemden, satir /
    bos orani / en kucuk / en buyuk dosya bilgisinden, kategorik degerler ve takvim tablonun tamamindan (ozet["tam_tarama"]
    False; kolonlar «ornekten» isaretli)."""
    if sonuc.get("tam_tarama") is False and (sonuc.get("ornek") or {}).get("tamam"):
        ozet, dagilim = _spark_ozet_kur(sonuc, pii, durduruldu=True)
        ozet["tam_tarama"] = False
        return _iliski_tasi(ozet, sonuc), dagilim
    hamlar, sira = _spark_hamlar(sonuc, pii)
    ozet, dagilim = _sonuc(hamlar, sira, int(sonuc.get("satir") or 0), "spark", True)
    return _iliski_tasi(ozet, sonuc), dagilim


def spark_surec_ozet(ad, ornek, ilerleme=None, kismi=None, dur=None, tam_tarama=True, filtre=None, kolonlar=None, turet=None):
    """Kolon ozeti SPARK ile, WEBAPP SURECININ ICINDEN (fe_agent/spark_surec.py): Dataiku isi ACILMAZ (ekibe bildirim
    gitmez). Hesap ayni (ozet_spark.spark_ozet); degerler dogrudan, geldikce bildirilir. «Durdur» calisan Spark
    hesaplarini iptal eder; orneklem tamamsa sonuc o ana kadarki ozettir. Basarisiz olursa spark_surec.SurecHatasi
    (asamasi ve hatanin tamamiyla); Dataiku isi KENDILIGINDEN acilmaz. Doner: (ozet, dagilim)."""
    import threading
    import traceback
    from fe_agent import ozet_spark, spark_surec
    from fe_agent import sozluk as sozluk_mod
    pii = {str(c): _pii(str(c), ornek[c]) for c in ornek.columns}
    t0 = time.time()
    son, son_bildirim, kilit, bitti = [None], [0.0], threading.Lock(), threading.Event()
    on = [{"kod": "oturum", "ad": "Spark oturumunun açılması (webapp içinde)", "durum": "calisiyor", "sure": None, "biten": 0, "toplam": 0},
          {"kod": "acilis", "ad": "Veri setinin Spark tablosu olarak açılması", "durum": "bekliyor", "sure": None, "biten": 0, "toplam": 0}]

    def goster(durum, zorla=False):
        son[0] = durum
        with kilit:
            if not zorla and time.time() - son_bildirim[0] < ozet_spark.BILDIRIM_ARASI_SN:
                return
            son_bildirim[0] = time.time()
        try:
            adimlar = _adimlar(durum)
            if ilerleme:
                c = [a for a in adimlar if a["durum"] == "calisiyor"]
                ilerleme("Spark: %s%s" % (c[0]["ad"] if c else "adımlar arası", (" (%d / %d kolon)" % (c[0]["biten"], c[0]["toplam"])) if c and c[0]["toplam"] > 1 else ""))
            if kismi:
                ozet, dag = _spark_ozet_kur(durum, pii, kismi=True)
                ozet.update(kismi=True, adimlar=adimlar, satir_belli=durum.get("satir") is not None, kaynak=_kaynak(durum), tam_tarama=durum.get("tam_tarama"))
                kismi(ozet, dag)
        except Exception:       # pylint: disable=broad-except
            pass                # kismi sonuc gosterilemedi diye hesap etkilenmez

    def bekci():                # «Durdur»: calisan Spark hesaplari iptal edilir
        while not bitti.wait(1.0):
            if dur and dur():
                spark_surec.durdur()
    izleyici = threading.Thread(target=bekci, name="amp-ozet-surec-bekci")
    izleyici.daemon = True
    izleyici.start()
    bos = {"satir": None, "sira": [], "hamlar": {}, "adimlar": on}
    asama = "Spark oturumu açılıyor"
    try:
        goster(bos, True)
        t1 = time.time()
        _sc, sql = spark_surec.oturum()
        on[0].update(durum="bitti", sure=round(time.time() - t1, 1))
        on[1]["durum"] = "calisiyor"
        goster(bos, True)
        asama = "veri seti Spark tablosu olarak açılıyor"
        t1 = time.time()
        df, _okuyucu = spark_surec.tablo(sql, ad)
        on[1].update(durum="bitti", sure=round(time.time() - t1, 1))
        asama = "özet hesaplanıyor"
        sonuc = ozet_spark.spark_ozet(df, KATEGORI_TEKIL, [k for k, v in pii.items() if v[0] or v[1]], bildir=goster,
                                      kimlik_esik=sozluk_mod.KIMLIK_ESIK, on_adimlar=on, ornek_satir=ORNEK_SATIR,
                                      yerel_en_cok=spark_surec.YEREL_EN_COK_SATIR, tam_tarama=tam_tarama,
                                      filtre=filtre or None, kolonlar=kolonlar or None, turet=turet or None,
                                      digerler=lambda oteki_: spark_surec.tablo(sql, oteki_)[0])
    except Exception as e:      # pylint: disable=broad-except
        bitti.set()
        if dur and dur():
            kalan = _durdurulan_ozet(son[0], pii, _adimlar(son[0] or bos), t0)
            if kalan:
                return kalan
            raise Durduruldu()
        if isinstance(e, spark_surec.SurecHatasi):
            raise
        raise spark_surec.SurecHatasi(asama, e, traceback.format_exc())
    finally:
        bitti.set()
    ozet, dagilim = _spark_son_ozet(sonuc, pii)
    ozet["adimlar"] = _adimlar(sonuc)
    ozet["kaynak"] = _kaynak(sonuc)
    ozet["toplam_sure"] = round(time.time() - t0, 1)
    return ozet, dagilim


# ISTEN HABER GELMEMESI: is ilerlemesini ozet_spark.GOREV_ARASI_SN'de bir yazar; bu kadar suredir yazmadiysa ekranda uyarilir
HABER_ESIK_SN = 180.0
HABER_YENILE_SN = 30.0      # uyaridaki sure bu aralikla yenilenir


class DevamYok(Exception):
    """Yeniden baglanilmak istenen kosunun ne suren isi ne de sonucu var (is bitmeden durmus)."""


def spark_ozet(ad, ornek, sahip, ilerleme=None, kismi=None, dur=None, katman=None, kolonlar=None, kosu_bildir=None, devam=None, tam_tarama=True,
               filtre=None, turet=None):
    """Kolon ozeti SPARK ile, kumede (fe_agent/ozet_spark.py; Dataiku PySpark recipe'i). Webapp tabloyu okumaz; isin
    yazdigi ham olculeri okur ve kayitlari ayni kuralla (kayit_kur) kurar. Kisisel veri denetimi tablonun ilk
    satirlarindan (ornek) yapilir; kisisel veri kolonlarinin degerleri kumede de SAYILMAZ. Is ADIM ADIM calisir ve
    o ana kadarki sonucu yazar: is surerken dosya yoklanir, kismi(ozet, dagilim) ile DEGERLER GELDIKCE bildirilir
    (ozet["kismi"] = True, ozet["adimlar"] = adimlar ve sureleri). Doner: (ozet, dagilim).
    kosu_bildir(kosu): is baslatilmadan ONCE kosu kimligi bildirilir (cagiran kalici yazar: arka uc yeniden baslarsa
    suren ise yeniden baglanabilsin). devam {"kosu", "bas"}: yeni is BASLATILMAZ; o kosunun Dataiku'da suren isine
    baglanilir (ilerleme ve kismi sonuc ayni bicimde gelir), bitmisse sonucu okunur. Ne suren is ne sonuc varsa
    DevamYok."""
    import threading
    import uuid
    from fe_agent import ozet_spark, spark_is
    from fe_agent import sozluk as sozluk_mod
    pii = {str(c): _pii(str(c), ornek[c]) for c in ornek.columns}
    if ilerleme:
        ilerleme("Süren Spark işi aranıyor" if devam else "Spark işi başlatılıyor (Dataiku'da Jobs ekranından izlenebilir)")
    kosu = str(devam["kosu"]) if devam else uuid.uuid4().hex
    t0 = float(devam.get("bas") or time.time()) if devam else time.time()
    if kosu_bildir and not devam:
        kosu_bildir(kosu)
    bitti, baslama, son_kayit, durduruldu = threading.Event(), [None], [None], [False]
    bas_bilinmiyor = [False]        # yeniden baglanmada saklanan olcum yoksa: baslatma suresi UYDURULMAZ
    bas_suresi = lambda: None if baslama[0] is None or bas_bilinmiyor[0] else baslama[0]     # noqa: E731

    def kismi_gonder(k, adimlar, haber_sn=None):
        ozet, dag = _spark_ozet_kur(k, pii, kismi=True)
        ozet.update(kismi=True, adimlar=adimlar, satir_belli=k.get("satir") is not None, kaynak=_kaynak(k), tam_tarama=k.get("tam_tarama"))
        if haber_sn:
            ozet["haber_sn"] = int(haber_sn)
        kismi(ozet, dag)

    def yokla():
        son, son_degisim, son_uyari = -1, time.time(), 0.0
        while not bitti.wait(YOKLAMA_SN):
            if dur and dur() and not durduruldu[0]:
                # «Durdur»: Dataiku'daki Spark isi de durdurulur (kumede bosuna calismasin)
                durduruldu[0] = True
                try:
                    spark_is.is_durdur("ozet")
                except Exception:       # pylint: disable=broad-except
                    pass
            try:
                k = spark_is.json_oku(spark_is.klasor("AMP_OZET"), ozet_spark.adim_yolu(ad))
            except Exception:       # pylint: disable=broad-except
                k = None
            if not isinstance(k, dict) or k.get("kosu_id") != kosu:
                continue
            if k.get("sayac") == son:
                # ISTEN HABER YOK: is ilerlemesini duzenli yaziyorsa («nabiz_sn») ve HABER_ESIK_SN'dir yazmadiysa durmus
                # olabilir (surucu olmus, Dataiku isi «calisiyor» gostermeye devam ediyor). Kismi ozet «haber_sn» ile yenilenir.
                sessiz = time.time() - son_degisim
                if kismi and k.get("nabiz_sn") and sessiz >= HABER_ESIK_SN and time.time() - son_uyari >= HABER_YENILE_SN:
                    son_uyari = time.time()
                    try:
                        kismi_gonder(k, _adimlar(k, bas_suresi()), haber_sn=sessiz)
                    except Exception:       # pylint: disable=broad-except
                        pass
                continue
            son, son_degisim = k.get("sayac"), time.time()
            son_kayit[0] = k
            if baslama[0] is None:
                if devam:
                    # YENIDEN BAGLANMA: okunan kayit ESKI olabilir (son adim baslarken yazildi); «simdi - gecen» o adimin
                    # o ana kadarki suresini de baslatma suresine katardi (ekranda saatlerce «is baslatma» gorunurdu).
                    # Ilk olcumde saklanan deger varsa o kullanilir; yoksa BILINMIYOR (satir gosterilmez).
                    b = devam.get("baslama")
                    bas_bilinmiyor[0] = not (isinstance(b, (int, float)) and not isinstance(b, bool))
                    baslama[0] = 0.0 if bas_bilinmiyor[0] else float(b)
                else:   # isin kodu calismaya basladi: o ana kadar gecen sure Dataiku'nun baslatma suresi
                    baslama[0] = (time.time() - t0) - float(k.get("gecen") or 0)
                    if kosu_bildir:
                        try:
                            kosu_bildir(kosu, baslama=baslama[0])       # (yeniden baglanmada kullanilsin diye saklanir)
                        except TypeError:
                            pass
            adimlar = _adimlar(k, bas_suresi())
            try:
                if ilerleme:
                    c = [a for a in adimlar if a["durum"] == "calisiyor"]
                    ilerleme("Spark: %s%s" % (c[0]["ad"] if c else "adımlar arası", (" (%d / %d kolon)" % (c[0]["biten"], c[0]["toplam"])) if c and c[0]["toplam"] > 1 else ""))
                if kismi:
                    kismi_gonder(k, adimlar)
            except Exception:       # pylint: disable=broad-except
                pass                # kismi sonuc gosterilemedi diye is etkilenmez

    izleyici = threading.Thread(target=yokla, name="amp-ozet-yoklama")
    izleyici.daemon = True
    izleyici.start()
    try:
        # Is kilidi baska bir calismadaysa DEVRALINIR: o calismanin isi durdurulur, ozet burada bastan calisir
        # (o isin sonucu buraya gelemez; beklemek ya da tabloyu webapp'ten okumak yerine).
        if devam:
            # ARKA UC YENIDEN BASLAMIS: suren is DURDURULMAZ, bitmesi beklenir (bitmisse hemen doner)
            if not spark_is.devam_bekle("ozet", kosu, sahip):
                son_ = spark_is.json_oku(spark_is.klasor("AMP_OZET"), ozet_spark.sonuc_yolu(ad))
                if not isinstance(son_, dict) or son_.get("kosu_id") != kosu:
                    bitti.set()
                    raise DevamYok()
        else:
            from fe_agent import duzenleme as duzenleme_
            spark_is.calistir("ozet", [ad] + [x_ for x_ in duzenleme_.ekle_tablolari(turet) if x_ != ad], {"kategori_tekil": KATEGORI_TEKIL, "kimlik_esik": sozluk_mod.KIMLIK_ESIK, "ornek_satir": ORNEK_SATIR, "katman": katman or None, "kolonlar": list(kolonlar) if kolonlar else None,
                                             "kisisel": [k for k, v in pii.items() if v[0] or v[1]], "tam_tarama": bool(tam_tarama),
                                             "filtre": list(filtre) if filtre else None, "turet": list(turet) if turet else None}, sahip, kosu_id=kosu, devral=True)
    except DevamYok:
        raise
    except Exception as e:      # pylint: disable=broad-except
        bitti.set()
        try:        # bu calismanin isi BASKA bir calisma tarafindan devralindi mi (kilit artik onda)
            kilit_sahibi = spark_is.kilit_bilgisi("ozet").get("sahip")
        except Exception:       # pylint: disable=broad-except
            kilit_sahibi = None
        if (kilit_sahibi and kilit_sahibi != sahip) or (dur and dur()):
            # KULLANICI DURDURDU ya da is BASKA BIR CALISMA tarafindan devralindi (is orada bastan calisiyor; tablo webapp
            # tarafindan okunmaya KALKILMAZ). Orneklem ozeti tamamlanmissa SONUC O OLUR (tablonun tamami taranmadan);
            # degilse is birakilir.
            try:
                k = spark_is.json_oku(spark_is.klasor("AMP_OZET"), ozet_spark.adim_yolu(ad))
            except Exception:   # pylint: disable=broad-except
                k = None
            if not isinstance(k, dict) or k.get("kosu_id") != kosu:
                k = son_kayit[0]
            kalan = _durdurulan_ozet(k, pii, _adimlar(k, bas_suresi()) if isinstance(k, dict) else [], t0)
            if kalan:
                return kalan
            raise Durduruldu()
        # Is basarisiz: recipe'in kendi yazdigi hata kaydi (hangi asamada, hangi Python hatasi) varsa hataya eklenir.
        ek = ""
        try:
            kayit = spark_is.json_oku(spark_is.klasor("AMP_OZET"), ozet_spark.hata_yolu(ad))
        except Exception:       # pylint: disable=broad-except
            kayit = None
        kisa = str(e)
        if isinstance(kayit, dict) and kayit.get("kosu_id") == kosu:
            ek = "\n\nRecipe'in kendi hata kaydı (aşama: %s):\n%s" % (kayit.get("asama") or "?", kayit.get("hata") or "")
            # KISA NEDEN: Python hatasinin SON satiri (hatanin kendisi) ve asamasi; ayrintiyi acmadan gorunur
            son = [x.strip() for x in str(kayit.get("hata") or "").splitlines() if x.strip()]
            if son:
                kisa = "%s Hata (aşama: %s): %s" % (str(e).split("\n")[0], kayit.get("asama") or "?", son[-1][:300])
        else:
            ek = ("\n\nRecipe'in Python kodu hata kaydı yazmadı: iş, kod çalışmaya başlamadan önce (girdi / çıktı hazırlığı, "
                  "bağımlılıklar, Spark ayarı) başarısız olmuş olabilir. Dataiku'da Jobs ekranında «compute_AMP_OZET» işinin "
                  "günlüğüne bakın.")
        hata = RuntimeError(str(e) + ek)
        hata.kisa = kisa              # ekranda tek satirda yazan kisa neden (ayrinti ayri gosterilir)
        raise hata
    finally:
        bitti.set()
    sonuc = spark_is.sonuc_oku("ozet", ozet_spark.sonuc_yolu(ad), kosu)
    ozet, dagilim = _spark_son_ozet(sonuc, pii)
    # adimlar ve sureleri ozette kalir (yavasligin nerede oldugu sonradan da gorunur)
    toplam = time.time() - t0
    bas = bas_suresi()
    if bas is None and not devam and sonuc.get("gecen") is not None:       # (yeniden baglanmada sonuc gec okunmus olabilir: hesaplanmaz)
        bas = toplam - float(sonuc.get("gecen") or 0)
    ozet["adimlar"] = _adimlar(sonuc, bas)
    ozet["kaynak"] = _kaynak(sonuc)
    ozet["toplam_sure"] = round(toplam, 1)
    return ozet, dagilim


def _satirlar(baglanti, sql):
    return list(sunucu_tablo._calistir(baglanti, sql).itertuples(index=False, name=None))


AYRINTI_EN_UZUN = 6000


def depo_bilgisi(ad):
    """Veri setinin nerede ve nasil durdugu (hata ayrintisinda yazar; teshis icin): tur, bicim, bolumleme. Okunamazsa ""."""
    parca = []
    try:
        import dataiku
        ds = dataiku.Dataset(ad)
        try:
            parca.append("depo türü: %s" % ((ds.get_location_info() or {}).get("locationInfoType") or "bilinmiyor"))
        except Exception as e:      # pylint: disable=broad-except
            parca.append("depo türü okunamadı (%s)" % str(e)[:80])
        try:
            ayar = ds.get_config() or {}
            parca.append("veri seti türü: %s" % (ayar.get("type") or "bilinmiyor"))
            if ayar.get("formatType"):
                parca.append("biçim: %s" % ayar.get("formatType"))
            boyut = [str(b.get("name")) for b in ((ayar.get("partitioning") or {}).get("dimensions") or []) if isinstance(b, dict)]
            parca.append("bölümlü: %s" % (("evet (%s)" % ", ".join(boyut)) if boyut else "hayır"))
        except Exception as e:      # pylint: disable=broad-except
            parca.append("ayarları okunamadı (%s)" % str(e)[:80])
    except Exception:               # pylint: disable=broad-except
        return ""
    return "; ".join(parca)


def hesapla(ad, ornek, tipler=None, ilerleme=None, dur=None, sahip="", ayrinti=None, kismi=None, spark_yolu="", katman=None, kolonlar=None, kosu_bildir=None,
            tam_tarama=True, filtre=None, turet=None):
    """Tablonun kolon ozeti, TAMAMINDAN. turet: YENI (turetilen) kolonlar (fe_agent/duzenleme.py): kaynak kolonlardan
    hesaplanip tablonun kolonu gibi ozetlenir, on filtreden ONCE eklenir (veritabani yolunda eklenmez). ad: sunucu tablosu ya da Dataiku veri seti. ornek: ilk satirlar.
    tipler: {kolon: tip adi} (veri setinin semasindan). sahip: Spark isinin kilidinde gorunen calisma adi.
    YOL: sunucu tablosu ve SQL tablosuna dayanan veri seti -> VERITABANI. Diger veri setleri platformun motor
    kuralina gore (motor.sec: dosya boyutu sinirin ustundeyse ya da bilinmiyorsa) SPARK; kucukse webapp OKUR.
    SPARK, bu surecte acilabiliyorsa (spark_surec.kullanilabilir) WEBAPP SURECININ ICINDEN calistirilir (Dataiku isi
    acilmaz; spark_surec_ozet); o yol denenip basarisiz olursa hata oldugu gibi firlatilir (spark_surec.SurecHatasi):
    Dataiku isi kendiliginden acilmaz, okuma yoluna da gecilmez. Spark bu surecte ACILAMIYORSA (webapp Spark kurulu
    olmayan bir konteynerde) ya da spark_yolu "is" ise Spark DATAIKU ISI olarak calisir (spark_ozet).
    Spark isi calistirilamazsa okuma yoluna gecilir ve nedeni ozete yazilir ("uyari": kisa; "uyari_ayrinti": hatanin
    TAMAMI ve veri setinin depo bilgisi; "uyari_neden": hata TANINAN bir nedense duz Turkce aciklamasi ve cozumu).
    ayrinti(metin, neden): ayni bilgiler is SURERKEN de bildirilir. kolonlar: verilirse YALNIZ bu kolonlar hesaplanir
    (tablonun konfigurasyonundaki kolon secimi; her yolda). tam_tarama: COK BUYUK TABLODA (Spark yolu; orneklem alinan
    tablo) orneklemden sonra tablonun tamami da taransin mi (varsayilan HAYIR: bkz. _spark_son_ozet; kucuk tabloda etkisi
    yok, tablo zaten tamamindan hesaplanir). filtre: ON FILTRE (fe_agent/on_filtre.py): ozet YALNIZ bu kosullari saglayan
    satirlardan hesaplanir (Spark ve okuma yollarinda). VERITABANI yolunda filtre UYGULANMAZ (kosul motoru o lehcede yazmaz):
    ozet tablonun tamamindan hesaplanir ve "filtre_uygulanmadi": True ile isaretlenir. Doner: (ozet, dagilim)."""
    filtre = list(filtre or [])

    def isaretli(sonuc_):       # veritabani yolu: filtre istendi ama uygulanamadi
        if filtre:
            sonuc_[0]["filtre_uygulanmadi"] = True
        return sonuc_
    kalan_ = set(str(k) for k in kolonlar) if kolonlar else None
    if kalan_:
        ornek = ornek[[c for c in ornek.columns if str(c) in kalan_]]
    if sunucu_tablo.sunucu_mu(ad):
        baglanti, sema, tablo = sunucu_tablo.ad_coz(ad)
        return isaretli(sql_ozet(lambda q: _satirlar(baglanti, q), sunucu_tablo._tip(baglanti), "%s.%s" % (sema, tablo),
                                 ornek, ilerleme, dur))
    ipuclari = {k: ipucu(v) for k, v in (tipler or {}).items() if ipucu(v)}
    konum = sql_konumu(ad)
    if konum:
        try:    # veri seti bir SQL tablosu: toplamlar veritabaninda. Sorgu calistirilamiyorsa okuma yoluna gecilir.
            return isaretli(sql_ozet(lambda q: _satirlar(konum[0], q), konum[1], konum[2], ornek, ilerleme, dur, ipuclari))
        except Durduruldu:
            raise
        except Exception:       # pylint: disable=broad-except
            pass
    uyari, uzun, bilinen = "", "", ""
    try:
        from fe_agent import motor
        spark_mi = motor.sec([ad])[0] == motor.SPARK
    except Exception:           # pylint: disable=broad-except
        spark_mi = False
    surecte = False
    if spark_mi and spark_yolu != "is":
        try:
            from fe_agent import spark_surec
            surecte = spark_surec.kullanilabilir()
        except Exception:       # pylint: disable=broad-except
            surecte = False
    if surecte:
        sonuc = spark_surec_ozet(ad, ornek, ilerleme, kismi, dur, tam_tarama=tam_tarama, filtre=filtre, kolonlar=kolonlar, turet=turet)
        if dur and dur() and not sonuc[0].get("ornek"):
            raise Durduruldu()
        return sonuc
    if spark_mi:
        try:
            sonuc = spark_ozet(ad, ornek, sahip, ilerleme, kismi, dur, katman=katman, kolonlar=kolonlar, kosu_bildir=kosu_bildir, tam_tarama=tam_tarama,
                               filtre=filtre, turet=turet)
            if dur and dur() and not sonuc[0].get("ornek"):
                raise Durduruldu()      # (durdurulan iste orneklem ozeti tamamlandiysa sonuc odur: atilmaz)
            return sonuc
        except Durduruldu:
            raise
        except Exception as e:  # pylint: disable=broad-except
            try:
                from fe_agent import spark_is
                bilinen = spark_is.bilinen_neden(str(e))
            except Exception:       # pylint: disable=broad-except
                bilinen = ""
            # taninan nedende ekranda aciklamasi yazar (kesilmeden); taninmayanda Dataiku'nun hata ozetinin basi
            neden = bilinen or re.sub(r"\s+", " ", str(getattr(e, "kisa", e)))[:420]
            uyari = ("Spark işi çalıştırılamadı: %s Tablo webapp tarafından okunarak hesaplandı." % bilinen) if bilinen else \
                "Spark işi çalıştırılamadı (%s); tablo webapp tarafından okunarak hesaplandı." % neden
            if kismi:
                kismi(None, None)       # Spark'tan gelen kismi sonuc kalkar (okuma yolu bastan hesaplar)
            depo = depo_bilgisi(ad)
            uzun = (str(e).strip() + (("\n\nVeri seti: " + depo) if depo else ""))[:AYRINTI_EN_UZUN]
            if ayrinti:
                ayrinti(uzun, bilinen)
            if ilerleme:
                # Okuma yolu buyuk tabloda COK yavastir; neden bu yola gecildigi is surerken de ekranda kalir.
                asil = ilerleme
                kisa = "tablo bu projeyle paylaşılmamış" if bilinen else neden[:420]
                ilerleme = lambda m: asil("Spark işi çalıştırılamadı (%s); tablo webapp tarafından okunuyor (yavaş yol): %s" % (kisa, m))  # noqa: E731
                ilerleme("başlıyor")
    parcalar = _parcalar(ad)
    if turet:               # (yeni kolonlar filtreden ONCE: filtre onlara bakabilir)
        from fe_agent import duzenleme
        okunan_ = {}

        def digerler(oteki):
            """«Başka tablodan kolon»: oteki tablo webapp tarafindan BIR KEZ okunur (kucuk tablolar icin; buyukse Spark gerekir)."""
            if oteki not in okunan_:
                import pandas as pd
                parca_, satir_ = [], 0
                for p_ in _parcalar(oteki):
                    parca_.append(p_)
                    satir_ += len(p_)
                    if satir_ > DIGER_SATIR_EN_COK:
                        raise RuntimeError("%s tablosu webapp tarafından okunamayacak kadar büyük (%s satırdan çok): başka tablodan kolon alma bu "
                                           "tabloda yalnız Spark işiyle hesaplanır." % (str(oteki).split(".")[-1], "{:,}".format(DIGER_SATIR_EN_COK).replace(",", ".")))
                okunan_[oteki] = pd.concat(parca_, ignore_index=True) if parca_ else None
            return okunan_[oteki]
        parcalar = (duzenleme.pandas_uygula(p_, turet, digerler) for p_ in parcalar)
    if filtre:              # (filtre kolon seciminden ONCE: filtre kolonu secim disinda olabilir)
        from fe_agent import on_filtre
        parcalar = (p_[on_filtre.pandas_maske(p_, filtre)] for p_ in parcalar)
    if kolonlar:
        parcalar = (p_[[c for c in p_.columns if str(c) in kalan_]] for p_ in parcalar)
    # KOLONLAR ARASI BULGULAR (fe_agent/kolon_iliski.py): parcalar gecerken tablonun RASTGELE satirlari tutulur (tablo
    # kucukse hepsi) ve iliskiler onlarda olculur. Ozetin sayilarina DOKUNMAZ; hesaplanamazsa alan yazilmaz.
    try:
        from fe_agent import kolon_iliski
        hazne = kolon_iliski.Hazne()
        parcalar = (hazne.gor(p_) for p_ in parcalar)
    except Exception:           # pylint: disable=broad-except
        hazne = None
    ozet, dagilim = okuma_ozet(parcalar, ipuclari, ilerleme, dur)
    if hazne is not None:
        if ilerleme:
            ilerleme("kolonlar arası ilişkiler ölçülüyor")
        iliski = hazne.bitir(filtreli=bool(filtre))
        if iliski:
            ozet["iliski"] = iliski
    if uyari:
        ozet["uyari"] = uyari
        ozet["uyari_ayrinti"] = uzun
        ozet["uyari_neden"] = bilinen
    return ozet, dagilim


def pandas_ozet(df):
    """Bellekteki tablonun ozeti (tek parca): (ozet, dagilim). Testler ve kucuk okumalar icin."""
    t = Toplayici()
    t.ekle(df)
    return t.bitir()
