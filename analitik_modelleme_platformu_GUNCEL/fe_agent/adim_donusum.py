# -*- coding: utf-8 -*-
"""fe_agent/adim_donusum.py - «Kaynak Tablolar» sayfasi: TEK KAYNAKLI ADIMLAR.

Birlestirme adimi iki kaynagi birlestirir (adim_birlestirme.py). Bu modul TEK
kaynagi (bir tablo ya da baska bir adimin ciktisi) donusturen iki adim turunu
tanimlar. Ikisi de birlestirmeden once de sonra da, tek tabloda da kullanilir:

DUZELTME ADIMI (tip "duzelt")  - satirlari ve kolonlari duzeltir. Islemler HEP
  bu sirayla uygulanir (baska sira gerekiyorsa iki duzeltme adimi zincirlenir):
    1. suz      : satir suzgeci. Kosullar VE ile baglanir. Kosul: kolon, islem
                  (=, !=, >, >=, <, <=, bos, dolu, icinde) ve deger (tipiyle:
                  sayı / metin / tarih). Bos deger karsilastirmayi saglamaz.
    2. doldur   : bos degerlerin yerine sabit ({kolon: {deger, tip}}).
    3. tekil    : tekillestirme. anahtar verilirse anahtar basina TEK satir
                  kalir: «sirala» kolonuna gore en SON (en buyuk) ya da en ILK
                  (en kucuk) satir; siralama kolonu bos olan satir en sona
                  duser. anahtar bossa birebir ayni satirlar teke iner.
    4. kolonlar : cikista kalacak kolonlar (None = hepsi) ve yeni adlari (adlar).
    5. turet    : YENI KOLONLAR (tabloda olmayan donem / segment / hedef). Kaynak kolonlardan satir satir hesaplanir
                  (suzme, doldurma ve tekillestirmeden SONRA; kaynak kolon cikista kalmasa da):
                    donem   : tarih (ya da YYYYAAGG) kolonundan YYYYAA sayisi.
                    segment : bir kolona SIRALI kurallar ({islem, deger, ad}); ilk uyan kuralin adi, hicbiri uymazsa
                              «diger» adi (bos deger hicbir kurala uymaz; «boştur» kurali haric).
                    hedef   : kosullarin HEPSI saglaniyorsa 1, degilse 0 (kosullar suzgecle ayni yazimda).

OZETLEME ADIMI (tip "ozetle")  - satirlari anahtara gore TOPLAYIP yeni
  degiskenler uretir (or. musteri basina islem sayisi, tutar toplami):
    anahtar  : gruplama kolonlari (cikista satir basina bir anahtar).
    olculer  : [{kolon, islev}]. islev: adet (satir sayisi), dolu, toplam,
               ortalama, enk, enb, tekil.
    kirilim  : DEGER BAZINDA degiskenler. Bir kolonun secilen her degeri icin
               olculer ayrica hesaplanir (or. KANAL = MOBIL olan islemlerin
               tutar toplami). {kolon, tip, degerler}.
    zaman    : ZAMAN PENCERELI degiskenler. {kolon, bicim, referans,
               pencereler (AY), gun_pencereler (GUN)}.
               AY penceresi: «son N ay», referans ayindan ONCEKI N takvim
               ayidir; REFERANS AYININ KENDISI GIRMEZ.
               GUN penceresi: «son N gun», referans gununden ONCEKI N gundur;
               REFERANS GUNUNUN KENDISI GIRMEZ (ikisinde de: gozlem aninda
               bilinmeyen veri degiskene sizmasin). Gun penceresi icin olay
               ve referans tarihi GUN icermelidir (tarih ya da YYYYAAGG;
               YYYYAA donem kolonuyla gun penceresi kurulamaz). Gun farki
               JULYEN GUN NUMARASIYLA hesaplanir: yalniz toplama, carpma ve
               FLOOR kullanir, her veritabaninda ve pandas'ta ayni sonucu
               verir. referans:
               sabit bir tarih ya da AYNI satirdaki bir kolon (or. gozlem tarihi;
               once gozlem tablosuyla birlestirilmis islem satirlarinda).
  Her olcu x (kirilimsiz + her deger) x (her pencere) bir degiskendir. Adi ve
  ACIKLAMASI kodla uretilir (ozellikler); dil modeli kullanilmaz.

Her adimin SQL'i ve pandas karsiligi AYNI sonucu verir (testte sqlite ile
karsilastirilir). Sayilar kodla hesaplanir.
"""

import re

from fe_agent import sunucu_tablo
from fe_agent.akis_durum import AdimHatasi

ISLEMLER = {"=": "eşittir", "!=": "eşit değildir", ">": "büyüktür", ">=": "büyük ya da eşittir", "<": "küçüktür",
            "<=": "küçük ya da eşittir", "bos": "boştur", "dolu": "doludur", "icinde": "şunlardan biridir"}
DEGER_TIPLERI = ("sayı", "metin", "tarih")
ISLEVLER = {"adet": ("AD", "satır sayısı"), "dolu": ("DOLU", "dolu değer sayısı"), "toplam": ("TOP", "toplamı"),
            "ortalama": ("ORT", "ortalaması"), "enk": ("MIN", "en küçüğü"), "enb": ("MAX", "en büyüğü"),
            "tekil": ("TEKIL", "farklı değer sayısı")}
ISLEV_ADI = {"adet": "Satır sayısı", "dolu": "Dolu değer sayısı", "toplam": "Toplam", "ortalama": "Ortalama",
             "enk": "En küçük", "enb": "En büyük", "tekil": "Farklı değer sayısı"}
BICIMLER = {"tarih": "Tarih", "yyyymm": "YYYYAA sayısı", "yyyymmdd": "YYYYAAGG sayısı"}
KOSUL_EN_COK = 12
ICINDE_EN_COK = 50
PENCERE_AY_EN_COK = 120
PENCERE_GUN_EN_COK = 3660        # gun penceresinin en cok uzunlugu (10 yil)
GUN_BICIMLERI = ("tarih", "yyyymmdd")   # gun iceren tarih bicimleri (gun penceresi yalniz bunlarla kurulur)
GUN_FARK_KOLONU = "AMP_GUN_FARK"       # ozetleme sorgusunun ic sorgusunda hesaplanan gun farki (referans - olay)
TURET_TURLERI = {"donem": "Dönem", "segment": "Segment", "hedef": "Hedef"}
TURET_EN_COK = 6
KURAL_EN_COK = 20
# URETIM SINIRI YOK: olcu, deger, pencere, boyut ve dilim sayisi sinirlanmaz. Asagidaki yalniz TEKNIK emniyettir: yanlis bir
# carpim (cok boyut x cok dilim, hepsi birbiriyle) milyonlarca degiskenlik bir liste kurup sunucuyu kilitlemesin diye.
OZELLIK_EN_COK = 20000
ESKI_ISLEVLER = ("gunluk_adet", "gunluk_toplam", "pay_adet", "pay_toplam")     # artik uretilmeyen (turev) olculer: kayitta varsa atlanir
ANAHTAR_EN_COK = 6
AD_EN_UZUN = 30
SIRA_KOLONU = "SN__"
_UST = ("SQLServer", "Synapse")
_KOLON_ADI = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,29}$")
_SAYI = re.compile(r"^-?\d+(\.\d+)?$")
_TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


# ===========================================================================
# DEGERLER
# ===========================================================================
def _sayi_metni(deger):
    m = str(deger if deger is not None else "").strip().replace(",", ".")
    if not _SAYI.match(m):
        raise AdimHatasi("«%s» bir sayı değil." % deger)
    return m


def _tarih(deger):
    from fe_agent import iskelet
    d = iskelet._tarih_coz(deger, "Tarih değeri")
    if d is None:
        raise AdimHatasi("Tarih değeri boş olamaz (YYYY-AA-GG).")
    return d


def _deger_dogrula(deger, tip):
    """Degeri tipine gore sinar ve sade metnini doner."""
    if tip not in DEGER_TIPLERI:
        raise AdimHatasi("Değer tipi geçersiz.")
    if tip == "sayı":
        return _sayi_metni(deger)
    if tip == "tarih":
        return _tarih(deger).isoformat()
    m = str(deger if deger is not None else "")
    if not m or len(m) > 200 or "\\" in m or any(ord(c) < 32 for c in m):
        raise AdimHatasi("Metin değeri boş, çok uzun ya da sorguya güvenle yazılamayan bir karakter içeriyor.")
    return m


def _sql_deger(deger, tip, vt):
    if tip == "sayı":
        return _sayi_metni(deger)
    if tip == "tarih":
        return ("'%s'" if vt in _UST else "DATE '%s'") % _tarih(deger).isoformat()
    return "'%s'" % _deger_dogrula(deger, "metin").replace("'", "''")


def _py_deger(deger, tip):
    import pandas as pd
    if tip == "sayı":
        return float(_sayi_metni(deger))
    if tip == "tarih":
        return pd.Timestamp(_tarih(deger))
    return str(deger)


def _guvenli(ad):
    if not sunucu_tablo._AD.match(str(ad)):
        raise AdimHatasi("«%s» kolon adı sunucu sorgusuna güvenle yazılamıyor (harf, rakam ve _ dışında karakter "
                         "içeriyor)." % ad)
    return str(ad)


def _kolon_iste(kolon, kolonlar, ne):
    kolon = str(kolon or "")
    if kolon not in kolonlar:
        raise AdimHatasi("%s «%s» kaynakta yok." % (ne, kolon) if kolon else "%s seçilmeli." % ne)
    return kolon


# ===========================================================================
# DUZELTME ADIMI
# ===========================================================================
def _kosul_oku(k, kolonlar, ne, kolon=None):
    """Tek kosulu dogrular: {"kolon", "islem"[, "tip", "deger"]}. kolon verilirse kosul o kolona yazilir."""
    kolon = _kolon_iste(k.get("kolon") if kolon is None else kolon, kolonlar, ne)
    islem = str(k.get("islem") or "")
    if islem not in ISLEMLER:
        raise AdimHatasi("%s: işlem geçersiz." % ne)
    kayit = {"kolon": kolon, "islem": islem}
    if islem in ("bos", "dolu"):
        return kayit
    tip = str(k.get("tip") or "metin")
    if islem == "icinde":
        ham = k.get("deger")
        parcalar = ham if isinstance(ham, (list, tuple)) else [p.strip() for p in str(ham or "").split(",")]
        degerler = [_deger_dogrula(p, tip) for p in parcalar if str(p).strip()]
        if not degerler:
            raise AdimHatasi("«%s» için en az bir değer yazın (virgülle ayırarak)." % kolon)
        if len(degerler) > ICINDE_EN_COK:
            raise AdimHatasi("Bir koşulda en çok %d değer yazılabilir." % ICINDE_EN_COK)
        kayit.update({"tip": tip, "deger": degerler})
    else:
        if tip == "metin" and islem not in ("=", "!="):
            raise AdimHatasi("Metin değeri yalnız «eşittir», «eşit değildir» ve «şunlardan biridir» ile karşılaştırılır.")
        kayit.update({"tip": tip, "deger": _deger_dogrula(k.get("deger"), tip)})
    return kayit


def turet_dogrula(ham, kolonlar):
    """Yeni kolon tanimlarini dogrular: [{"ad", "tur", ...}]."""
    cikti = []
    for t in ham if isinstance(ham, (list, tuple)) else []:
        if not isinstance(t, dict) or not (t.get("tur") or t.get("ad")):
            continue
        tur = str(t.get("tur") or "")
        if tur not in TURET_TURLERI:
            raise AdimHatasi("Yeni kolonun türü geçersiz.")
        ad = re.sub(r"\s+", "_", str(t.get("ad") or "").strip())
        if not _KOLON_ADI.match(ad):
            raise AdimHatasi("Yeni kolonun adı («%s») geçersiz: harfle başlamalı; yalnız harf (Türkçe karakter olmadan), rakam ve _; "
                             "en çok 30 karakter." % ad)
        kayit = {"ad": ad, "tur": tur}
        if tur == "donem":
            kayit["kolon"] = _kolon_iste(t.get("kolon"), kolonlar, "Dönemin üretileceği tarih kolonu")
            kayit["bicim"] = str(t.get("bicim") or "")
            if kayit["bicim"] not in GUN_BICIMLERI:
                raise AdimHatasi("Dönem, gün içeren bir tarih kolonundan üretilir: «%s» kolonunun biçimini (Tarih ya da YYYYAAGG) seçin." % kayit["kolon"])
        elif tur == "segment":
            kolon = _kolon_iste(t.get("kolon"), kolonlar, "Segmentin üretileceği kolon")
            kurallar = []
            for k in t.get("kurallar") or []:
                if not isinstance(k, dict) or not (k.get("islem") or k.get("ad")):
                    continue
                kural = _kosul_oku(dict(k, tip=t.get("tip") or k.get("tip")), kolonlar, "Segment kuralı", kolon)
                kural["ad"] = _deger_dogrula(str(k.get("ad") or "").strip(), "metin")[:60]
                kurallar.append(kural)
            if not kurallar:
                raise AdimHatasi("Segment için en az bir kural yazın (ör. şunlardan biridir: A, B → BIREYSEL).")
            if len(kurallar) > KURAL_EN_COK:
                raise AdimHatasi("En çok %d segment kuralı yazılabilir." % KURAL_EN_COK)
            kayit.update({"kolon": kolon, "kurallar": kurallar, "diger": _deger_dogrula(str(t.get("diger") or "DIGER").strip(), "metin")[:60]})
        else:
            kosullar = [_kosul_oku(k, kolonlar, "Hedef koşulu") for k in t.get("kosullar") or [] if isinstance(k, dict) and (k.get("kolon") or k.get("islem"))]
            if not kosullar:
                raise AdimHatasi("Hedef için en az bir koşul yazın (koşulların hepsi sağlanan satırda hedef 1 olur).")
            if len(kosullar) > KOSUL_EN_COK:
                raise AdimHatasi("En çok %d hedef koşulu yazılabilir." % KOSUL_EN_COK)
            kayit["kosullar"] = kosullar
        cikti.append(kayit)
    if len(cikti) > TURET_EN_COK:
        raise AdimHatasi("Bir adımda en çok %d yeni kolon üretilebilir." % TURET_EN_COK)
    return cikti


def turet_kullanilan(t):
    """Yeni kolonun hesabinda kullanilan kaynak kolonlar."""
    return [k["kolon"] for k in t["kosullar"]] if t["tur"] == "hedef" else [t["kolon"]]


def _turet_sql(t, vt, takma="T"):
    c = "%s.%s" % (takma, _guvenli(t["kolon"])) if t["tur"] != "hedef" else ""
    if t["tur"] == "donem":
        if t["bicim"] == "tarih":
            return ("(YEAR(%s) * 100 + MONTH(%s))" if vt in _UST else "(EXTRACT(YEAR FROM %s) * 100 + EXTRACT(MONTH FROM %s))") % (c, c)
        return "FLOOR(%s / 100)" % c
    if t["tur"] == "segment":
        return "CASE %s ELSE %s END" % (" ".join("WHEN %s THEN %s" % (_kosul_sql(k, vt, takma), _sql_deger(k["ad"], "metin", vt)) for k in t["kurallar"]),
                                        _sql_deger(t["diger"], "metin", vt))
    return "CASE WHEN %s THEN 1 ELSE 0 END" % " AND ".join(_kosul_sql(k, vt, takma) for k in t["kosullar"])


def _turet_pandas(df, t):
    import numpy as np
    import pandas as pd
    if t["tur"] == "donem":
        if t["bicim"] == "tarih":
            z = pd.to_datetime(df[t["kolon"]], errors="coerce")
            return z.dt.year * 100 + z.dt.month
        return np.floor(pd.to_numeric(df[t["kolon"]], errors="coerce") / 100)
    if t["tur"] == "segment":
        return pd.Series(np.select([_kosul_maske(df, k).values for k in t["kurallar"]], [k["ad"] for k in t["kurallar"]], default=t["diger"]), index=df.index)
    maske = pd.Series(True, index=df.index)
    for k in t["kosullar"]:
        maske &= _kosul_maske(df, k)
    return maske.astype(int)


def turet_metni(t):
    """Yeni kolonun ne oldugu, duz Turkce (kodla)."""
    kosul = lambda k: "%s %s%s" % (k["kolon"], ISLEMLER[k["islem"]], "" if k["islem"] in ("bos", "dolu") else " " + (       # noqa: E731
        ", ".join(str(d) for d in k["deger"]) if isinstance(k["deger"], list) else str(k["deger"])))
    if t["tur"] == "donem":
        return "%s: %s kolonundan dönem (YYYYAA)" % (t["ad"], t["kolon"])
    if t["tur"] == "segment":
        return "%s: %s; diğerleri %s" % (t["ad"], "; ".join("%s ise %s" % (kosul(k), k["ad"]) for k in t["kurallar"]), t["diger"])
    return "%s: %s ise 1, değilse 0" % (t["ad"], " ve ".join(kosul(k) for k in t["kosullar"]))


def duzelt_dogrula(govde, kolonlar):
    """Sayfadan gelen duzeltme adiminin alanlarini dogrular ve sadelestirir (kaynak ve ad cagiranda)."""
    suz = []
    for k in govde.get("suz") or []:
        if not isinstance(k, dict) or not (k.get("kolon") or k.get("islem")):
            continue
        kolon = _kolon_iste(k.get("kolon"), kolonlar, "Süzgeç kolonu")
        islem = str(k.get("islem") or "")
        if islem not in ISLEMLER:
            raise AdimHatasi("Süzgeç işlemi geçersiz.")
        kayit = {"kolon": kolon, "islem": islem}
        if islem not in ("bos", "dolu"):
            tip = str(k.get("tip") or "metin")
            if islem == "icinde":
                ham = k.get("deger")
                parcalar = ham if isinstance(ham, (list, tuple)) else [p.strip() for p in str(ham or "").split(",")]
                degerler = [_deger_dogrula(p, tip) for p in parcalar if str(p).strip()]
                if not degerler:
                    raise AdimHatasi("«%s» için en az bir değer yazın (virgülle ayırarak)." % kolon)
                if len(degerler) > ICINDE_EN_COK:
                    raise AdimHatasi("Bir koşulda en çok %d değer yazılabilir." % ICINDE_EN_COK)
                kayit.update({"tip": tip, "deger": degerler})
            else:
                if tip == "metin" and islem not in ("=", "!="):
                    raise AdimHatasi("Metin değeri yalnız «eşittir», «eşit değildir» ve «şunlardan biridir» ile karşılaştırılır.")
                kayit.update({"tip": tip, "deger": _deger_dogrula(k.get("deger"), tip)})
        suz.append(kayit)
    if len(suz) > KOSUL_EN_COK:
        raise AdimHatasi("En çok %d süzgeç koşulu yazılabilir." % KOSUL_EN_COK)
    doldur = {}
    for kolon, d in (govde.get("doldur") or {}).items():
        if not isinstance(d, dict) or str(d.get("deger") if d.get("deger") is not None else "") == "":
            continue
        kolon = _kolon_iste(kolon, kolonlar, "Boşu doldurulacak kolon")
        tip = str(d.get("tip") or "metin")
        doldur[kolon] = {"tip": tip, "deger": _deger_dogrula(d.get("deger"), tip)}
    tekil = None
    t = govde.get("tekil")
    if isinstance(t, dict) and (t.get("acik") or t.get("anahtar") is not None):
        anahtar = []
        for k in t.get("anahtar") or []:
            k = _kolon_iste(k, kolonlar, "Tekilleştirme anahtarı")
            if k not in anahtar:
                anahtar.append(k)
        if len(anahtar) > ANAHTAR_EN_COK:
            raise AdimHatasi("En çok %d anahtar kolon seçilebilir." % ANAHTAR_EN_COK)
        tekil = {"anahtar": anahtar, "sirala": "", "yon": "son"}
        if anahtar:
            tekil["sirala"] = _kolon_iste(t.get("sirala"), kolonlar, "Hangi satırın kalacağını belirleyen sıralama kolonu")
            if tekil["sirala"] in anahtar:
                raise AdimHatasi("Sıralama kolonu anahtar kolonlardan biri olamaz.")
            tekil["yon"] = "ilk" if t.get("yon") == "ilk" else "son"
    secili = govde.get("kolonlar")
    if secili is not None:
        secili = [k for k in kolonlar if k in set(str(x) for x in (secili if isinstance(secili, (list, tuple)) else []))]
        if not secili:
            raise AdimHatasi("Çıkışta en az bir kolon kalmalı.")
    adlar = {}
    for eski, yeni in (govde.get("adlar") or {}).items():
        eski, yeni = str(eski), re.sub(r"\s+", "_", str(yeni or "").strip())
        if not yeni or yeni == eski or eski not in kolonlar or (secili is not None and eski not in secili):
            continue
        if not _KOLON_ADI.match(yeni):
            raise AdimHatasi("«%s» için yeni ad geçersiz: harfle başlamalı; yalnız harf (Türkçe karakter olmadan), rakam "
                             "ve _; en çok 30 karakter." % eski)
        adlar[eski] = yeni
    adim = {"suz": suz, "doldur": doldur, "tekil": tekil, "kolonlar": secili, "adlar": adlar, "turet": turet_dogrula(govde.get("turet"), kolonlar)}
    gorulen = set()
    for cikti, _k in duzelt_cikti(adim, kolonlar):
        if cikti.upper() in gorulen:
            raise AdimHatasi("Çıkışta «%s» adı iki kez geçiyor; yeni adları gözden geçirin." % cikti)
        gorulen.add(cikti.upper())
    if not (suz or doldur or tekil or secili is not None or adlar or adim["turet"]):
        raise AdimHatasi("Düzeltme adımında en az bir işlem seçin (süzgeç, boş doldurma, tekilleştirme, kolon seçimi ya da yeni kolon).")
    return adim


def duzelt_yapi(adim, kolonlar):
    """Kayitli adim hala gecerli mi (kullandigi kolonlar kaynakta duruyor mu)."""
    kullanilan = [k["kolon"] for k in adim.get("suz") or []] + list(adim.get("doldur") or {})
    t = adim.get("tekil")
    if t:
        kullanilan += list(t.get("anahtar") or []) + ([t["sirala"]] if t.get("sirala") else [])
    kullanilan += list(adim.get("kolonlar") or [])
    for t in adim.get("turet") or []:
        kullanilan += turet_kullanilan(t)
    for k in kullanilan:
        if k not in kolonlar:
            raise AdimHatasi("«%s» kolonu kaynakta yok." % k)


def duzelt_cikti(adim, kolonlar):
    """[(cikti adi, kaynaktaki adi)]; URETILEN yeni kolonda kaynaktaki adi None (sonda)."""
    secili, adlar = adim.get("kolonlar"), adim.get("adlar") or {}
    return [(adlar.get(k, k), k) for k in kolonlar if secili is None or k in secili] + [(t["ad"], None) for t in adim.get("turet") or []]


def _kosul_sql(k, vt, takma="K"):
    c = "%s.%s" % (takma, _guvenli(k["kolon"]))
    if k["islem"] == "bos":
        return "%s IS NULL" % c
    if k["islem"] == "dolu":
        return "%s IS NOT NULL" % c
    if k["islem"] == "icinde":
        return "%s IN (%s)" % (c, ", ".join(_sql_deger(d, k["tip"], vt) for d in k["deger"]))
    return "%s %s %s" % (c, "<>" if k["islem"] == "!=" else k["islem"], _sql_deger(k["deger"], k["tip"], vt))


def duzelt_sql(adim, kaynak_sql, kolonlar, vt, girinti=0):
    """Duzeltme adiminin SELECT'i. kaynak_sql: FROM'a yazilacak ifade (tablo adi ya da parantezli alt sorgu)."""
    bos = "  " * girinti
    doldur = adim.get("doldur") or {}
    ic_kolon = []
    for k in kolonlar:
        c = "K.%s" % _guvenli(k)
        ic_kolon.append(("COALESCE(%s, %s) AS %s" % (c, _sql_deger(doldur[k]["deger"], doldur[k]["tip"], vt), k)) if k in doldur else c)
    kosul = " AND ".join(_kosul_sql(k, vt) for k in adim.get("suz") or [])
    ic = "%s    SELECT %s\n%s    FROM %s K%s" % (bos, ", ".join(ic_kolon), bos, kaynak_sql, ("\n%s    WHERE %s" % (bos, kosul)) if kosul else "")
    yeni = dict((t["ad"], t) for t in adim.get("turet") or [])
    cikti = ",\n".join(("%s  %s AS %s" % (bos, _turet_sql(yeni[c], vt), _guvenli(c))) if k is None else
                       ("%s  T.%s%s" % (bos, _guvenli(k), "" if c == k else " AS %s" % _guvenli(c))) for c, k in duzelt_cikti(adim, kolonlar))
    t = adim.get("tekil")
    if t and t.get("anahtar"):
        s = "T.%s" % _guvenli(t["sirala"])
        orta = "%s  SELECT %s, ROW_NUMBER() OVER (PARTITION BY %s ORDER BY CASE WHEN %s IS NULL THEN 1 ELSE 0 END, %s %s) AS %s\n%s  FROM (\n%s\n%s  ) T" % (
            bos, ", ".join("T.%s" % _guvenli(k) for k in kolonlar), ", ".join("T.%s" % _guvenli(k) for k in t["anahtar"]), s, s,
            "ASC" if t.get("yon") == "ilk" else "DESC", SIRA_KOLONU, bos, ic, bos)
        return "%sSELECT\n%s\n%sFROM (\n%s\n%s) T\n%sWHERE T.%s = 1" % (bos, cikti, bos, orta, bos, bos, SIRA_KOLONU)
    return "%sSELECT%s\n%s\n%sFROM (\n%s\n%s) T" % (bos, " DISTINCT" if t else "", cikti, bos, ic, bos)


def _kosul_maske(df, k):
    import pandas as pd
    s = df[k["kolon"]]
    if k["islem"] == "bos":
        return s.isna()
    if k["islem"] == "dolu":
        return s.notna()
    if k["tip"] == "sayı":
        s = pd.to_numeric(s, errors="coerce")
    elif k["tip"] == "tarih":
        s = pd.to_datetime(s, errors="coerce")
    else:
        s = s.where(s.isna(), s.astype(str))
    if k["islem"] == "icinde":
        return s.isin([_py_deger(d, k["tip"]) for d in k["deger"]]) & s.notna()
    d = _py_deger(k["deger"], k["tip"])
    m = {"=": s == d, "!=": s != d, ">": s > d, ">=": s >= d, "<": s < d, "<=": s <= d}[k["islem"]]
    return m & s.notna()            # bos deger hicbir karsilastirmayi saglamaz (SQL gibi)


def duzelt_pandas(df, adim, kolonlar, olcu=None):
    """Duzeltme adiminin ciktisi (pandas). olcu verilirse {"girdi", "suzulen", "tekrar"} sayilari yazilir."""
    girdi = len(df)
    for k in adim.get("suz") or []:
        df = df[_kosul_maske(df, k)]
    suzulmus = len(df)
    df = df.copy()
    for k, d in (adim.get("doldur") or {}).items():
        df[k] = df[k].where(df[k].notna(), _py_deger(d["deger"], d["tip"]))
    t = adim.get("tekil")
    cikti = duzelt_cikti(adim, kolonlar)
    if t and t.get("anahtar"):
        df = df.sort_values(t["sirala"], ascending=t.get("yon") == "ilk", kind="stable", na_position="last")
        df = df.drop_duplicates(t["anahtar"], keep="first").sort_index()
    # yeni kolonlar: kaynak kolonlari bu okumada varsa hesaplanir (yalniz gereken kolonlar okundugunda digerleri atlanir)
    yeni = [t for t in adim.get("turet") or [] if all(k in df.columns for k in turet_kullanilan(t))]
    uretilen = dict((t["ad"], _turet_pandas(df, t)) for t in yeni)
    cikti = [(c, k) for c, k in cikti if k is not None]
    df = df[[k for _c, k in cikti]]
    df.columns = [c for c, _k in cikti]
    for ad, seri in uretilen.items():
        df[ad] = seri
    if t and not t.get("anahtar"):
        df = df.drop_duplicates()
    if olcu is not None:
        olcu.update({"girdi_satir": int(girdi), "suzulen": int(girdi - suzulmus), "tekrar": int(suzulmus - len(df)), "cikti_satir": int(len(df))})
    return df.reset_index(drop=True)


def duzelt_denetim_sqlleri(adim, kaynak_sql, kolonlar, vt):
    kosul = " AND ".join(_kosul_sql(k, vt) for k in adim.get("suz") or [])
    return {"girdi": "SELECT COUNT(*) AS A0 FROM %s K" % kaynak_sql,
            "suzulmus": "SELECT COUNT(*) AS A0 FROM %s K%s" % (kaynak_sql, (" WHERE " + kosul) if kosul else ""),
            "cikti": "SELECT COUNT(*) AS A0 FROM (\n%s\n) X" % duzelt_sql(adim, kaynak_sql, kolonlar, vt)}


# ===========================================================================
# OZETLEME ADIMI
# ===========================================================================
def _temiz(metin, en_uzun):
    m = re.sub(r"[^A-Za-z0-9]+", "_", str(metin).translate(_TR)).strip("_").upper()
    return m[:en_uzun].strip("_")


def ozellik_sayisi(adim):
    """Adimin urettigi degisken sayisi (listeyi kurmadan)."""
    if adim.get("tarif"):
        from fe_agent import degisken_uretim
        return degisken_uretim.sayi(adim)
    z = adim.get("zaman") or {}
    return len(adim.get("olculer") or []) * (1 + len((adim.get("kirilim") or {}).get("degerler") or [])) \
        * max(1, len(z.get("pencereler") or []) + len(z.get("gun_pencereler") or []))


def ozellikler(adim):
    """Adimin urettigi degiskenler: [{"ad", "kolon", "islev", "deger", "pencere", "aciklama"}] (adlari tekil,
    en cok 30 karakter; aciklamalari kodla yazilir). GENIS TARIFLI adimda (adim["tarif"]) degiskenleri
    degisken_uretim.ozellikler sayar (coklu suzgec boyutu, gun araliklari)."""
    if adim.get("tarif"):
        from fe_agent import degisken_uretim
        return degisken_uretim.ozellikler(adim)
    kirilim, zaman = adim.get("kirilim"), adim.get("zaman")
    degerler = [None] + list((kirilim or {}).get("degerler") or [])
    # pencereler: (birim, uzunluk); once ay, sonra gun pencereleri; pencere yoksa tek (penceresiz) hal
    pencereler = [("ay", p) for p in (zaman or {}).get("pencereler") or []] + [("gun", g) for g in (zaman or {}).get("gun_pencereler") or []] or [None]
    dolu = set(k.upper() for k in adim.get("anahtar") or [])
    cikti = []
    for o in adim.get("olculer") or []:
        for d in degerler:
            for pen in pencereler:
                p, pg = (pen[1] if pen and pen[0] == "ay" else None), (pen[1] if pen and pen[0] == "gun" else None)
                ek = [ISLEVLER[o["islev"]][0]] + ([_temiz(d, 10) or "D"] if d is not None else []) + (["%dA" % p] if p else []) + (["%dG" % pg] if pg else [])
                kalan = AD_EN_UZUN - len("_".join(ek)) - 1
                govde = _temiz(o.get("kolon") or "SATIR", max(3, kalan)) or "K"
                ad = ("%s_%s" % (govde, "_".join(ek)))[:AD_EN_UZUN]
                n = 2
                while ad.upper() in dolu:
                    son = "_%d" % n
                    ad, n = ("%s_%s" % (govde, "_".join(ek)))[:AD_EN_UZUN - len(son)] + son, n + 1
                dolu.add(ad.upper())
                parca = []
                if p:
                    parca.append("Son %d ayda (referans ayı hariç)" % p)
                if pg:
                    parca.append("Son %d günde (referans günü hariç)" % pg)
                if d is not None:
                    parca.append("%s = %s olan satırlarda" % (kirilim["kolon"], d))
                parca.append("satır sayısı" if o["islev"] == "adet" else "%s %s" % (o["kolon"], ISLEVLER[o["islev"]][1]))
                metin = " ".join(parca)
                cikti.append({"ad": ad, "kolon": o.get("kolon") or "", "islev": o["islev"], "deger": d, "pencere": p, "pencere_gun": pg,
                              "aciklama": "%s%s; %s başına." % (metin[0].upper(), metin[1:], ", ".join(adim["anahtar"]))})
    return cikti


def ozetle_dogrula(govde, kolonlar):
    anahtar = []
    for k in govde.get("anahtar") or []:
        k = _kolon_iste(k, kolonlar, "Anahtar kolon")
        if k not in anahtar:
            anahtar.append(k)
    if not anahtar:
        raise AdimHatasi("En az bir anahtar kolon seçin (ör. müşteri numarası): çıkışta anahtar başına tek satır olur.")
    if len(anahtar) > ANAHTAR_EN_COK:
        raise AdimHatasi("En çok %d anahtar kolon seçilebilir." % ANAHTAR_EN_COK)
    olculer = []
    # GENIS TARIF (govde["tarif"]): coklu suzgec boyutu, gun araliklari, tarihe dayali olculer (degisken_uretim.py)
    tarif_ham = govde.get("tarif") if isinstance(govde.get("tarif"), dict) and govde["tarif"] else None
    if tarif_ham:
        from fe_agent import degisken_uretim
    for o in govde.get("olculer") or []:
        if not isinstance(o, dict) or not o.get("islev"):
            continue
        islev = str(o.get("islev"))
        if islev in ESKI_ISLEVLER:
            continue
        if islev not in ISLEVLER and not (tarif_ham and islev in degisken_uretim.YENI_ISLEVLER):
            raise AdimHatasi("Ölçü işlevi geçersiz.")
        kolonsuz = islev == "adet" or (tarif_ham and islev in degisken_uretim.KOLONSUZ)
        kolon = "" if kolonsuz else _kolon_iste(o.get("kolon"), kolonlar, "Ölçü kolonu")
        if {"kolon": kolon, "islev": islev} not in olculer:
            olculer.append({"kolon": kolon, "islev": islev})
    if not olculer:
        raise AdimHatasi("En az bir ölçü seçin (ör. satır sayısı ya da bir kolonun toplamı).")
    kirilim = None
    kr = govde.get("kirilim")
    if isinstance(kr, dict) and kr.get("kolon"):
        kolon = _kolon_iste(kr.get("kolon"), kolonlar, "Kırılım kolonu")
        tip = "sayı" if kr.get("tip") == "sayı" else "metin"
        ham = kr.get("degerler")
        parcalar = ham if isinstance(ham, (list, tuple)) else [p.strip() for p in str(ham or "").split(",")]
        degerler = []
        for p in parcalar:
            if str(p).strip() == "":
                continue
            d = _deger_dogrula(p, tip)
            if d not in degerler:
                degerler.append(d)
        if not degerler:
            raise AdimHatasi("Kırılım için en az bir değer seçin.")
        kirilim = {"kolon": kolon, "tip": tip, "degerler": degerler}
    zaman = None
    z = govde.get("zaman")
    if isinstance(z, dict) and z.get("kolon"):
        kolon = _kolon_iste(z.get("kolon"), kolonlar, "Olay tarihi kolonu")
        bicim = str(z.get("bicim") or "")
        if bicim not in BICIMLER:
            raise AdimHatasi("«%s» kolonunun tarih biçimini seçin." % kolon)
        r = z.get("referans") if isinstance(z.get("referans"), dict) else {}
        if r.get("tur") == "kolon":
            rk = _kolon_iste(r.get("kolon"), kolonlar, "Referans tarihi kolonu")
            rb = str(r.get("bicim") or "")
            if rb not in BICIMLER:
                raise AdimHatasi("«%s» kolonunun tarih biçimini seçin." % rk)
            if rk == kolon:
                raise AdimHatasi("Referans tarihi kolonu olay tarihi kolonuyla aynı olamaz.")
            referans = {"tur": "kolon", "kolon": rk, "bicim": rb}
        elif r.get("tur") == "son_olay":
            # DAYANAK: kimligin (anahtarin) KENDI son islem gunu. Referans tarihi olmayan tabloda, kullanici acikca
            # secerse. Yalniz genis tarifte ve gun iceren olay tarihiyle; ay penceresi kurulmaz.
            if not tarif_ham:
                raise AdimHatasi("«Kimliğin son işlem tarihi» dayanağı yalnız süzgeç boyutları / gün aralıkları açıkken seçilebilir.")
            if bicim not in GUN_BICIMLERI:
                raise AdimHatasi("«Kimliğin son işlem tarihi» dayanağı için olay tarihi gün içermeli (tarih ya da YYYYAAGG).")
            referans = {"tur": "son_olay", "tarih": ""}
        else:
            referans = {"tur": "sabit", "tarih": _tarih(r.get("tarih")).isoformat()}
        def pencere_oku(ham, birim, ornek, en_cok):
            liste = []
            for p in (ham if isinstance(ham, (list, tuple)) else re.split(r"[,\s]+", str(ham or ""))):
                if str(p).strip() == "":
                    continue
                try:
                    p = int(str(p).strip())
                except ValueError:
                    raise AdimHatasi("%s pencereleri %s sayısı olmalı (ör. %s)." % ("Ay" if birim == "ay" else "Gün", birim if birim == "ay" else "gün", ornek)
                                     if birim != "ay" else "Pencereler ay sayısı olmalı (ör. %s)." % ornek)
                if not 1 <= p <= en_cok:
                    raise AdimHatasi("%s 1 ile %d %s arasında olmalı." % ("Pencere" if birim == "ay" else "Gün penceresi", en_cok, "ay" if birim == "ay" else "gün"))
                if p not in liste:
                    liste.append(p)
            return sorted(liste)
        pencereler = pencere_oku(z.get("pencereler"), "ay", "3, 6, 12", PENCERE_AY_EN_COK)
        gun_pencereler = pencere_oku(z.get("gun_pencereler"), "gun", "3, 7, 14", PENCERE_GUN_EN_COK)
        if not pencereler and not gun_pencereler and not tarif_ham:     # (genis tarifte pencere gun araligi da olabilir)
            raise AdimHatasi("En az bir pencere yazın (ay sayısı; ör. 3, 6, 12; ya da gün sayısı; ör. 3, 7, 14).")
        if gun_pencereler:
            # gun penceresi icin olay ve referans tarihi GUN icermeli
            if bicim not in GUN_BICIMLERI:
                raise AdimHatasi("Gün penceresi için olay tarihi gün içermeli: «%s» kolonu YYYYAA (dönem) biçiminde. Tarih ya da "
                                 "YYYYAAGG biçimindeki bir kolon seçin ya da ay penceresi kullanın." % kolon)
            if referans["tur"] == "kolon" and referans["bicim"] not in GUN_BICIMLERI:
                raise AdimHatasi("Gün penceresi için referans tarihi gün içermeli: «%s» kolonu YYYYAA (dönem) biçiminde." % referans["kolon"])
        if referans["tur"] == "son_olay" and pencereler:
            raise AdimHatasi("«Kimliğin son işlem tarihi» dayanağıyla yalnız gün pencereleri ve gün aralıkları kullanılır; ay penceresini silin.")
        zaman = {"kolon": kolon, "bicim": bicim, "referans": referans, "pencereler": pencereler, "gun_pencereler": gun_pencereler}
    adim = {"anahtar": anahtar, "olculer": olculer, "kirilim": kirilim, "zaman": zaman}
    if tarif_ham:
        adim["tarif"] = degisken_uretim.dogrula(tarif_ham, kolonlar, adim, govde.get("ad") or "")
        adet = ozellik_sayisi(adim)                 # liste kurulmadan sayilir (carpim buyuyebilir)
    else:
        adet = ozellik_sayisi(adim)
    if not adet:
        raise AdimHatasi("Bu seçim hiç değişken üretmiyor; ölçüleri ve pencereleri kontrol edin.")
    if adet > OZELLIK_EN_COK:
        raise AdimHatasi("Bu seçim %d değişken üretiyor. Üretim sınırı yok; ancak tek adımda %d değişkenden fazlası sunucunun "
                         "belleğini zorlar. Birlikte süzülen boyut sayısını azaltın ya da tarifi iki özetleme adımına bölün."
                         % (adet, OZELLIK_EN_COK))
    if tarif_ham:
        degisken_uretim.adlari_sigdir(adim)         # 30 karakteri asan ad REDDEDILMEZ: kodlar kisaltilir (kayda islenir)
    return adim


def ozetle_yapi(adim, kolonlar):
    kullanilan = list(adim.get("anahtar") or []) + [o["kolon"] for o in adim.get("olculer") or [] if o.get("kolon")]
    if adim.get("kirilim"):
        kullanilan.append(adim["kirilim"]["kolon"])
    z = adim.get("zaman")
    if z:
        kullanilan.append(z["kolon"])
        if z["referans"].get("tur") == "kolon":
            kullanilan.append(z["referans"]["kolon"])
    if adim.get("tarif"):
        from fe_agent import degisken_uretim
        kullanilan += degisken_uretim.kullanilan(adim)
    for k in kullanilan:
        if k not in kolonlar:
            raise AdimHatasi("«%s» kolonu kaynakta yok." % k)


def ozetle_kullanilan(adim):
    """Kaynaktan okunmasi gereken kolonlar (sirali, tekil)."""
    kolonlar = list(adim["anahtar"]) + [o["kolon"] for o in adim["olculer"] if o.get("kolon")]
    if adim.get("kirilim"):
        kolonlar.append(adim["kirilim"]["kolon"])
    z = adim.get("zaman")
    if z:
        kolonlar.append(z["kolon"])
        if z["referans"].get("tur") == "kolon":
            kolonlar.append(z["referans"]["kolon"])
    if adim.get("tarif"):
        from fe_agent import degisken_uretim
        kolonlar += degisken_uretim.kullanilan(adim)
    cikti = []
    for k in kolonlar:
        if k not in cikti:
            cikti.append(k)
    return cikti


def ozetle_cikti(adim):
    """[(cikti adi, kaynaktaki adi | None (uretilen degisken))]."""
    return [(k, k) for k in adim["anahtar"]] + [(o["ad"], None) for o in ozellikler(adim)]


def _ay_sql(kolon, bicim, vt):
    """Kolonun AY SIRASI (yil * 12 + ay) ifadesi."""
    if bicim == "tarih":
        return ("(YEAR(%s) * 12 + MONTH(%s))" if vt in _UST else "(EXTRACT(YEAR FROM %s) * 12 + EXTRACT(MONTH FROM %s))") % (kolon, kolon)
    ya = "FLOOR(%s / 100)" % kolon if bicim == "yyyymmdd" else kolon
    return "(FLOOR(%s / 100) * 12 + (%s - FLOOR(%s / 100) * 100))" % (ya, ya, ya)


def _ay_fark_sql(adim, vt):
    z = adim["zaman"]
    olay = _ay_sql("K.%s" % _guvenli(z["kolon"]), z["bicim"], vt)
    if z["referans"]["tur"] == "kolon":
        ref = _ay_sql("K.%s" % _guvenli(z["referans"]["kolon"]), z["referans"]["bicim"], vt)
    else:
        d = _tarih(z["referans"]["tarih"])
        ref = str(d.year * 12 + d.month)
    return "(%s - %s)" % (ref, olay)


def gun_no(yil, ay, gun):
    """Julyen gun numarasi (tam sayi aritmetigi): iki tarihin gun farki, numaralarinin farkidir."""
    a = (14 - ay) // 12
    y, m = yil + 4800 - a, ay + 12 * a - 3
    return gun + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def _gun_sql(kolon, bicim, vt):
    """Kolonun GUN SIRASI (Julyen gun numarasi) ifadesi: yalniz toplama, carpma ve FLOOR (her veritabaninda ayni sonuc)."""
    if bicim == "tarih":
        y, m, d = [(("%s(%%s)" % ad) if vt in _UST else ("EXTRACT(%s FROM %%s)" % ad)) % kolon for ad in ("YEAR", "MONTH", "DAY")]
    else:
        y = "FLOOR(%s / 10000)" % kolon
        m = "(FLOOR(%s / 100) - FLOOR(%s / 10000) * 100)" % (kolon, kolon)
        d = "(%s - FLOOR(%s / 100) * 100)" % (kolon, kolon)
    a = "FLOOR((14 - %s) / 12)" % m
    y2, m2 = "(%s + 4800 - %s)" % (y, a), "(%s + 12 * %s - 3)" % (m, a)
    return "(%s + FLOOR((153 * %s + 2) / 5) + 365 * %s + FLOOR(%s / 4) - FLOOR(%s / 100) + FLOOR(%s / 400) - 32045)" % (d, m2, y2, y2, y2, y2)


def _gun_fark_sql(adim, vt):
    z = adim["zaman"]
    olay = _gun_sql("K.%s" % _guvenli(z["kolon"]), z["bicim"], vt)
    if z["referans"]["tur"] == "kolon":
        ref = _gun_sql("K.%s" % _guvenli(z["referans"]["kolon"]), z["referans"]["bicim"], vt)
    elif z["referans"]["tur"] == "son_olay":
        # anahtarin kendi son islem gunu (pencere islevi: yalniz SELECT listesinde kullanilir, toplamanin icinde degil)
        ref = "MAX(%s) OVER (PARTITION BY %s)" % (olay, ", ".join("K.%s" % _guvenli(k) for k in adim["anahtar"]))
    else:
        d = _tarih(z["referans"]["tarih"])
        ref = str(gun_no(d.year, d.month, d.day))
    return "(%s - %s)" % (ref, olay)


def _gunlu_kaynak(adim, kaynak_sql, vt):
    """Gun penceresi varsa kaynagi, GUN FARKI kolonu eklenmis bir ic sorguya sarar (uzun ifade her degiskende
    yinelenmesin); yoksa kaynagin kendisi."""
    if not (adim.get("zaman") or {}).get("gun_pencereler"):
        return kaynak_sql
    return "(SELECT K.*, %s AS %s FROM %s K)" % (_gun_fark_sql(adim, vt), GUN_FARK_KOLONU, kaynak_sql)


def _ifade(adim, o, vt, fark):
    """Degiskenin SQL ifadesi (AS'siz). fark: ay farki ifadesi (zaman yoksa "")."""
    kr = adim.get("kirilim")
    kosul = []
    if o["deger"] is not None:
        kosul.append("K.%s = %s" % (_guvenli(kr["kolon"]), _sql_deger(o["deger"], kr["tip"], vt)))
    if o["pencere"]:
        kosul.append("%s BETWEEN 1 AND %d" % (fark, o["pencere"]))
    if o.get("pencere_gun"):
        kosul.append("K.%s BETWEEN 1 AND %d" % (GUN_FARK_KOLONU, o["pencere_gun"]))
    kosul = " AND ".join(kosul)
    c = ("K.%s" % _guvenli(o["kolon"])) if o["kolon"] else ""
    ici = lambda deger: ("CASE WHEN %s THEN %s END" % (kosul, deger)) if kosul else deger
    if o["islev"] == "adet":
        return ("SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % kosul) if kosul else "COUNT(*)"
    if o["islev"] == "dolu":
        return ("SUM(CASE WHEN %s AND %s IS NOT NULL THEN 1 ELSE 0 END)" % (kosul, c)) if kosul else "COUNT(%s)" % c
    if o["islev"] == "toplam":
        return "COALESCE(SUM(%s), 0)" % ici(c)
    if o["islev"] == "ortalama":
        return "AVG(%s)" % ici("%s * 1.0" % c)
    if o["islev"] == "tekil":
        return "COUNT(DISTINCT %s)" % ici(c)
    return "%s(%s)" % ("MIN" if o["islev"] == "enk" else "MAX", ici(c))


SOZLUK_LEHCESI = "Oracle"       # sozluge ve adim kartina yazilan degisken SQL'inin lehcesi (hedef: Oracle'da olusturulabilsin)


def ozellik_bilgisi(adim, vt=SOZLUK_LEHCESI):
    """Her degiskenin SOZLUK bilgisi: [{"ad", "aciklama", "kaynaklar": dayandigi butun kolonlar (olcu, suzgec, tarih),
    "sql": degiskenin SQL ifadesi, "yardimci": ifadede gecen yardimci kolonlarin tanimi (metin; yoksa "")}]."""
    z = adim.get("zaman")
    zaman_kolonlari = ([z["kolon"]] + ([z["referans"]["kolon"]] if z["referans"]["tur"] == "kolon" else [])) if z else []
    tarifli = bool(adim.get("tarif"))
    if tarifli:
        from fe_agent import degisken_uretim
    fark = _ay_fark_sql(adim, vt) if z and not tarifli else ""
    ref = (z["referans"]["kolon"] if z["referans"]["tur"] == "kolon" else z["referans"]["tarih"]) if z else ""
    tanim = degisken_uretim.yardimci_tanimlari(adim) if tarifli else \
        {GUN_FARK_KOLONU: "%s = %s ile %s arasındaki gün farkı (referans - olay)" % (GUN_FARK_KOLONU, ref, (z or {}).get("kolon"))}
    cikti = []
    for o in ozellikler(adim):
        if tarifli:
            sql, kaynaklar = degisken_uretim.ifade(adim, o, vt), list(o["kaynaklar"])
        else:
            sql = _ifade(adim, o, vt, fark)
            kaynaklar = ([o["kolon"]] if o["kolon"] else []) + ([adim["kirilim"]["kolon"]] if o["deger"] is not None else []) \
                + (zaman_kolonlari if (o["pencere"] or o.get("pencere_gun")) else [])
        yardimci = [t for ad, t in sorted(tanim.items()) if ("K.%s " % ad) in sql + " " or ("K.%s)" % ad) in sql]
        cikti.append({"ad": o["ad"], "aciklama": o["aciklama"], "kaynaklar": [k for i, k in enumerate(kaynaklar) if k not in kaynaklar[:i]],
                      "sql": sql, "yardimci": "; ".join(yardimci), "tam_ad": o.get("tam_ad") or o["ad"]})
    return cikti


def ozetle_sql(adim, kaynak_sql, vt, girinti=0):
    if adim.get("tarif"):
        from fe_agent import degisken_uretim
        return degisken_uretim.sql(adim, kaynak_sql, vt, girinti)
    bos = "  " * girinti
    fark = _ay_fark_sql(adim, vt) if adim.get("zaman") else ""
    kaynak_sql = _gunlu_kaynak(adim, kaynak_sql, vt)
    secim = ["%s  K.%s" % (bos, _guvenli(k)) for k in adim["anahtar"]]
    for o in ozellikler(adim):
        secim.append("%s  %s AS %s" % (bos, _ifade(adim, o, vt, fark), _guvenli(o["ad"])))
    return "%sSELECT\n%s\n%sFROM %s K\n%sGROUP BY %s" % (bos, ",\n".join(secim), bos, kaynak_sql, bos,
                                                        ", ".join("K.%s" % _guvenli(k) for k in adim["anahtar"]))


def _ay_pandas(s, bicim):
    import numpy as np
    import pandas as pd
    if bicim == "tarih":
        t = pd.to_datetime(s, errors="coerce")
        return t.dt.year * 12 + t.dt.month
    v = pd.to_numeric(s, errors="coerce")
    ya = np.floor(v / 100) if bicim == "yyyymmdd" else v
    return np.floor(ya / 100) * 12 + (ya - np.floor(ya / 100) * 100)


def _gun_pandas(s, bicim):
    """Kolonun gun sirasi (Julyen gun numarasi; SQL ile AYNI aritmetik)."""
    import numpy as np
    import pandas as pd
    if bicim == "tarih":
        t = pd.to_datetime(s, errors="coerce")
        y, m, d = t.dt.year, t.dt.month, t.dt.day
    else:
        v = pd.to_numeric(s, errors="coerce")
        y = np.floor(v / 10000)
        m = np.floor(v / 100) - y * 100
        d = v - np.floor(v / 100) * 100
    a = np.floor((14 - m) / 12)
    y2, m2 = y + 4800 - a, m + 12 * a - 3
    return d + np.floor((153 * m2 + 2) / 5) + 365 * y2 + np.floor(y2 / 4) - np.floor(y2 / 100) + np.floor(y2 / 400) - 32045


def _gun_fark_pandas(df, z, anahtar=None):
    olay = _gun_pandas(df[z["kolon"]], z["bicim"])
    if z["referans"]["tur"] == "kolon":
        return _gun_pandas(df[z["referans"]["kolon"]], z["referans"]["bicim"]) - olay
    if z["referans"]["tur"] == "son_olay":
        return olay.groupby([df[k] for k in anahtar], dropna=False).transform("max") - olay
    d = _tarih(z["referans"]["tarih"])
    return gun_no(d.year, d.month, d.day) - olay


def ozetle_pandas(df, adim):
    """Ozetleme adiminin ciktisi (pandas): anahtar basina tek satir; bos anahtar da bir gruptur (SQL gibi)."""
    import pandas as pd
    if adim.get("tarif"):
        from fe_agent import degisken_uretim
        return degisken_uretim.pandas(df, adim)
    z, kr = adim.get("zaman"), adim.get("kirilim")
    fark = None
    fark_gun = _gun_fark_pandas(df, z) if z and z.get("gun_pencereler") else None
    if z:
        olay = _ay_pandas(df[z["kolon"]], z["bicim"])
        if z["referans"]["tur"] == "kolon":
            ref = _ay_pandas(df[z["referans"]["kolon"]], z["referans"]["bicim"])
        else:
            d = _tarih(z["referans"]["tarih"])
            ref = d.year * 12 + d.month
        fark = ref - olay
    kir = None
    if kr:
        kir = pd.to_numeric(df[kr["kolon"]], errors="coerce") if kr["tip"] == "sayı" else df[kr["kolon"]].where(df[kr["kolon"]].isna(), df[kr["kolon"]].astype(str))
    gecici = df[adim["anahtar"]].copy()
    islevler, sayisal = {}, {}
    for o in ozellikler(adim):
        m = pd.Series(True, index=df.index)
        if o["deger"] is not None:
            m &= (kir == _py_deger(o["deger"], kr["tip"])) & kir.notna()
        if o["pencere"]:
            m &= (fark >= 1) & (fark <= o["pencere"])
        if o.get("pencere_gun"):
            m &= (fark_gun >= 1) & (fark_gun <= o["pencere_gun"])
        if o["islev"] == "adet":
            gecici[o["ad"]], islevler[o["ad"]] = m.astype("int64"), "sum"
            continue
        c = df[o["kolon"]]
        if o["islev"] in ("toplam", "ortalama"):
            if o["kolon"] not in sayisal:
                sayisal[o["kolon"]] = pd.to_numeric(c, errors="coerce")
            c = sayisal[o["kolon"]]
        if o["islev"] == "dolu":
            gecici[o["ad"]], islevler[o["ad"]] = (m & c.notna()).astype("int64"), "sum"
        else:
            gecici[o["ad"]] = c.where(m)
            islevler[o["ad"]] = {"toplam": "sum", "ortalama": "mean", "enk": "min", "enb": "max", "tekil": "nunique"}[o["islev"]]
    return gecici.groupby(adim["anahtar"], dropna=False, sort=False).agg(islevler).reset_index()


def _denetim_penceresi(adim):
    """Denetimde «pencere icinde kalan satir» hangi pencereyle sayilir: (birim, bas, bit) | (None, 0, 0)."""
    z = adim.get("zaman") or {}
    if z.get("pencereler"):
        return "ay", 1, max(z["pencereler"])
    if adim.get("tarif"):
        from fe_agent import degisken_uretim
        g = degisken_uretim.en_genis_gun(adim)
        return ("gun", g[0], g[1]) if g else (None, 0, 0)
    return "gun", 1, max(z["gun_pencereler"])


DENETIM_FARK_KOLONU = "AMP_DN_FARK"


def _gunlu(z):
    """Olay ve referans tarihi GUN iceriyor mu (gun farki hesaplanabilir)."""
    return z["bicim"] in GUN_BICIMLERI and (z["referans"]["tur"] != "kolon" or z["referans"]["bicim"] in GUN_BICIMLERI)


def ozetle_denetim_sqlleri(adim, kaynak_sql, vt):
    bos = " OR ".join("K.%s IS NULL" % _guvenli(k) for k in adim["anahtar"])
    z = adim.get("zaman")
    ifade = ["COUNT(*) AS A0", "SUM(CASE WHEN %s THEN 1 ELSE 0 END) AS A1" % bos]
    if z:
        tarih_bos = "K.%s IS NULL" % _guvenli(z["kolon"]) + ((" OR K.%s IS NULL" % _guvenli(z["referans"]["kolon"])) if z["referans"]["tur"] == "kolon" else "")
        ifade.append("SUM(CASE WHEN %s THEN 1 ELSE 0 END) AS A2" % tarih_bos)
        # en genis pencerenin icinde kalan satir: ay penceresi varsa en uzun ay, yoksa en genis gun penceresi / araligi;
        # hic pencere yoksa (genis tarifte yalniz hafta sonu / gun sayisi) tarihi dolu satirlar
        birim, bas, bit = _denetim_penceresi(adim)
        gunlu = _gunlu(z)
        # gun farki denetim kaynaginda AYRI bir kolondur (dayanak «kimligin son islem gunu» ise pencere islevidir;
        # toplamanin icinde yazilamaz)
        fark = ("K.%s" % DENETIM_FARK_KOLONU) if gunlu else _ay_fark_sql(adim, vt)
        if birim == "ay":
            ifade.append("SUM(CASE WHEN %s BETWEEN %d AND %d THEN 1 ELSE 0 END) AS A3" % (_ay_fark_sql(adim, vt), bas, bit))
        elif birim == "gun":
            ifade.append("SUM(CASE WHEN %s BETWEEN %d AND %d THEN 1 ELSE 0 END) AS A3" % (fark, bas, bit))
        else:
            ifade.append("SUM(CASE WHEN %s THEN 0 ELSE 1 END) AS A3" % tarih_bos)
        # REFERANSTAN SONRAKI satir (olay tarihi referanstan sonra): hicbir pencereye girmez
        ifade.append("SUM(CASE WHEN %s < 0 THEN 1 ELSE 0 END) AS A4" % fark)
    girdi_kaynak = kaynak_sql
    if adim.get("tarif"):
        # PYTHON TESTI: her dilimde ve her pencerede kac satir var (hic satiri olmayan dilimin degiskenleri hep 0 olur)
        from fe_agent import degisken_uretim
        girdi_kaynak = degisken_uretim.denetim_kaynak(adim, kaynak_sql, vt)
        for i, k in enumerate(degisken_uretim.denetim_kosullari(adim, vt)):
            ifade.append("SUM(CASE WHEN %s THEN 1 ELSE 0 END) AS S%d" % (k["sql"], i))
    if z and _gunlu(z):
        girdi_kaynak = "(SELECT K.*, %s AS %s FROM %s K)" % (_gun_fark_sql(adim, vt), DENETIM_FARK_KOLONU, girdi_kaynak)
    return {"girdi": "SELECT %s FROM %s K" % (", ".join(ifade), girdi_kaynak),
            "cikti": "SELECT COUNT(*) AS A0 FROM (SELECT %s FROM %s K GROUP BY %s) X" % (
                ", ".join("K.%s" % _guvenli(k) for k in adim["anahtar"]), kaynak_sql, ", ".join("K.%s" % _guvenli(k) for k in adim["anahtar"]))}


def ozetle_olc_pandas(df, adim):
    """Ozetleme adiminin denetim olculeri (pandas; SQL ile ayni yapi)."""
    z = adim.get("zaman")
    olcu = {"girdi_satir": int(len(df)), "bos_anahtar": int(df[adim["anahtar"]].isna().any(axis=1).sum()),
            "cikti_satir": int(len(df[adim["anahtar"]].drop_duplicates()))}
    if adim.get("tarif"):
        from fe_agent import degisken_uretim
        olcu["suzgec_satir"] = degisken_uretim.denetim_pandas(df, adim)
    if z:
        olay = _ay_pandas(df[z["kolon"]], z["bicim"])
        if z["referans"]["tur"] == "kolon":
            ref = _ay_pandas(df[z["referans"]["kolon"]], z["referans"]["bicim"])
            bos = df[z["kolon"]].isna() | df[z["referans"]["kolon"]].isna()
        elif z["referans"]["tur"] == "son_olay":
            ref, bos = None, df[z["kolon"]].isna()
        else:
            d = _tarih(z["referans"]["tarih"])
            ref, bos = d.year * 12 + d.month, df[z["kolon"]].isna()
        birim, bas, bit = _denetim_penceresi(adim)
        gun_fark = _gun_fark_pandas(df, z, adim["anahtar"]) if _gunlu(z) else None
        # referanstan SONRAKI satir (olay tarihi referanstan sonra): hicbir pencereye girmez
        olcu["ref_sonrasi"] = int(((gun_fark if gun_fark is not None else (ref - olay)) < 0).sum())
        if birim is None:
            olcu.update({"tarih_bos": int(bos.sum()), "pencere_ici": int((~bos).sum())})
            return olcu
        fark = (ref - olay) if birim == "ay" else gun_fark
        olcu.update({"tarih_bos": int(bos.sum()), "pencere_ici": int(((fark >= bas) & (fark <= bit)).sum())})
    return olcu
