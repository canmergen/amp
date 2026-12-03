# -*- coding: utf-8 -*-
"""fe_agent/adim_birlestirme.py - «Kaynak Tablolar» sayfasi, BIRLESTIRME 2. bolum:
ADIM ADIM BIRLESTIRME.

NE YAPAR
  Sayfaya eklenen tablolar ADIM ADIM birlestirilir. Her adim IKI kaynagi
  birlestirip ADI OLAN bir ara veri uretir; sonraki adim bu ara veriyi baska
  bir tabloyla (ya da baska bir adimin ciktisiyla) birlestirebilir:

      adim 1:  MUSTERI + HESAP          -> MUSTERI_HESAP
      adim 2:  MUSTERI_HESAP + KANAL    -> BAZ

  Bir adim:
    ad        : ciktinin adi (harf, rakam, _; en cok 30 karakter)
    sol, sag  : kaynak. {"tur": "tablo", "ad": ...} ya da {"tur": "adim", "id": ...}.
                Adim yalniz KENDINDEN ONCEKI adimlari kullanabilir (dongu olmaz).
    tur       : "sol" (soldaki butun satirlar kalir; eslesmeyende sagdan gelen
                kolonlar bos) ya da "ic" (yalniz eslesen satirlar kalir)
    anahtar   : [[sol kolon, sag kolon], ...] (esitlikle eslesir; bos anahtar eslesmez)
    kolonlar  : sagdan alinacak kolonlar (None = hepsi). Sagin anahtar kolonlari
                alinmaz (soldaki anahtarla aynidir).

  CIKTININ KOLONLARI: solun butun kolonlari + sagdan secilenler. Sagdan gelen
  bir kolonun adi solda da varsa sonuna «_SAG» eklenir (cikti_kolonlari).

DENETIM (butun sayilar burada, kodla hesaplanir; dil modeli sayi yazmaz)
  Her adim icin: sol / sag satir sayisi, anahtari bos satirlar, sagda TEKIL
  anahtar sayisi ve TEKRAR eden anahtar satirlari (varsa satirlar COGALIR),
  eslesen sol satir sayisi, ciktinin satir ve kolon sayisi.

    - Butun kaynaklar AYNI baglantidaki SUNUCU TABLOLARIYSA: veritabaninda SQL
      ile, TABLOLARIN TAMAMINDAN (yalniz SELECT; ic ice alt sorgu; satirlar
      webapp'e cekilmez).
    - Degilse (Dataiku veri seti, ya da farkli baglantilar): yalniz gereken
      kolonlar, her tablonun ILK DENETIM_SATIR satiri okunur ve pandas ile
      hesaplanir. Tablolar daha kisaysa sonuc tamdir; degilse ekranda "ilk N
      satirdan" yazar.

  Iki yol AYNI sonuc yapisini dondurur (olc_pandas / denetle_sql).

ONIZLEME: adimin ciktisinin ilk satirlari (SQL yolunda veritabanindan; pandas
yolunda tablolarin ilk ONIZLEME_OKUMA satirindan).

KAYIT: taslakta (kaynak_sayfa.json) "adimlar" (sirali liste) ve "adim_denetim"
({id: sonuc + adimin imzasi}). Adim ya da kullandigi onceki adim degisirse eski
denetim "guncel degil" gorunur.

Bu bolum veri OLUSTURMAZ: adimlari tanimlar, denetler, ilk satirlarini ve
(SQL yolunda) sorgusunu gosterir.

(fe_agent/birlestirme.py AYRI bir moduldur: onceki, donem tabanli birlestirme
plani. Bu modul onu kullanmaz ve degistirmez.)
"""

import hashlib
import json
import re
import threading
import time

from fe_agent import kaynak_sayfa as ks
from fe_agent import sunucu_tablo
from fe_agent.akis_durum import AdimHatasi

DENETIM_SATIR = 1000000      # pandas yolunda denetim icin tablo basina okunan en cok satir (yalniz anahtar kolonlar)
ONIZLEME_OKUMA = 20000       # pandas yolunda onizleme icin tablo basina okunan en cok satir
ANAHTAR_EN_COK = 6
ADIM_EN_COK = 30
IS_ON_EK = "#adim:"
TURLER = {"sol": "Soldaki bütün satırlar kalsın", "ic": "Yalnız eşleşen satırlar kalsın"}
EK = "_SAG"                  # sagdan gelen kolonun adi solda da varsa eklenen son ek
_CIKTI_AD = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,29}$")


# ===========================================================================
# YAPI
# ===========================================================================
def _adimlar(veri):
    return veri.get("adimlar") or []


def _adim(veri, id_):
    for a in _adimlar(veri):
        if a.get("id") == id_:
            return a
    raise AdimHatasi("Birleştirme adımı bulunamadı.")


def _sira(veri, id_):
    """Adimin listedeki sirasi; yoksa (yeni adim) liste uzunlugu."""
    for i, a in enumerate(_adimlar(veri)):
        if a.get("id") == id_:
            return i
    return len(_adimlar(veri))


def _ref(ham):
    ham = ham if isinstance(ham, dict) else {}
    if ham.get("tur") == "adim":
        return {"tur": "adim", "id": str(ham.get("id") or "")}
    return {"tur": "tablo", "ad": str(ham.get("ad") or "")}


def ref_adi(veri, ref):
    """Ekranda gorunen ad."""
    if ref["tur"] == "tablo":
        return ks.gorunen_ad(ref["ad"])
    for a in _adimlar(veri):
        if a.get("id") == ref["id"]:
            return a.get("ad") or ""
    return ""


def ref_kolonlari(veri, ref, sira, bellek=None):
    """Kaynagin kolon adlari. `sira`: kullanan adimin sirasi (yalniz ondan ONCEKI adimlar kullanilabilir)."""
    if ref["tur"] == "tablo":
        t = (veri.get("tablo") or {}).get(ref["ad"])
        if t is None:
            raise AdimHatasi("«%s» tablosu sayfada yok." % ks.gorunen_ad(ref["ad"]) if ref["ad"] else "Kaynak seçin.")
        return list(t.get("kolonlar") or [])
    for i, a in enumerate(_adimlar(veri)):
        if a.get("id") == ref["id"]:
            if i >= sira:
                raise AdimHatasi("Bir adım yalnız kendinden önceki adımların çıktısını kullanabilir.")
            return [c[0] for c in cikti_kolonlari(veri, a, bellek)]
    raise AdimHatasi("Kaynak olarak seçilen adım artık yok.")


def _yeni_ad(kolon, dolu):
    """Solda da olan kolon adi icin: KOLON_SAG, KOLON_SAG2, ... (en cok 30 karakter; buyuk / kucuk harf ayirt edilmez)."""
    n = 1
    while True:
        ek = EK if n == 1 else "%s%d" % (EK, n)
        ad = kolon[:30 - len(ek)] + ek
        if ad.upper() not in dolu:
            return ad
        n += 1


def cikti_kolonlari(veri, adim, bellek=None):
    """Adimin ciktisi: [(cikti adi, "L" | "R", kaynaktaki adi), ...] (solun kolonlari, sonra sagdan secilenler)."""
    bellek = {} if bellek is None else bellek
    if adim["id"] in bellek:
        return bellek[adim["id"]]
    sira = _sira(veri, adim["id"])
    sol_k = ref_kolonlari(veri, adim["sol"], sira, bellek)
    sag_k = ref_kolonlari(veri, adim["sag"], sira, bellek)
    sag_anahtar = set(p[1] for p in adim.get("anahtar") or [])
    secili = adim.get("kolonlar")
    secili = None if secili is None else set(secili)
    cikti = [(k, "L", k) for k in sol_k]
    dolu = set(k.upper() for k in sol_k)
    for k in sag_k:
        if k in sag_anahtar or (secili is not None and k not in secili):
            continue
        ad = _yeni_ad(k, dolu) if k.upper() in dolu else k
        dolu.add(ad.upper())
        cikti.append((ad, "R", k))
    bellek[adim["id"]] = cikti
    return cikti


def _yapi(veri, adim, sira):
    """Adimin yapisini sinar (kaynaklar duruyor mu, anahtar kolonlar yerinde mi). Hata: AdimHatasi."""
    if adim["sol"] == adim["sag"]:
        raise AdimHatasi("Sol ve sağ kaynak aynı olamaz.")
    sol_k = ref_kolonlari(veri, adim["sol"], sira)
    sag_k = ref_kolonlari(veri, adim["sag"], sira)
    for a, b in adim.get("anahtar") or []:
        if a not in sol_k:
            raise AdimHatasi("«%s» kolonu sol kaynakta («%s») yok." % (a, ref_adi(veri, adim["sol"])))
        if b not in sag_k:
            raise AdimHatasi("«%s» kolonu sağ kaynakta («%s») yok." % (b, ref_adi(veri, adim["sag"])))
    if adim.get("kolonlar") is not None:
        for k in adim["kolonlar"]:
            if k not in sag_k:
                raise AdimHatasi("«%s» kolonu sağ kaynakta («%s») yok." % (k, ref_adi(veri, adim["sag"])))


def adim_dogrula(veri, govde):
    """Sayfadan gelen adimi dogrular ve sadelestirir (id varsa o adim degisir). Hata: AdimHatasi."""
    govde = govde if isinstance(govde, dict) else {}
    id_ = str(govde.get("id") or "")
    mevcut = [a for a in _adimlar(veri)]
    if id_ and not any(a["id"] == id_ for a in mevcut):
        raise AdimHatasi("Birleştirme adımı bulunamadı.")
    if not id_ and len(mevcut) >= ADIM_EN_COK:
        raise AdimHatasi("En çok %d birleştirme adımı tanımlanabilir." % ADIM_EN_COK)
    sira = _sira(veri, id_) if id_ else len(mevcut)
    ad = re.sub(r"\s+", "_", str(govde.get("ad") or "").strip())
    if not ad:
        raise AdimHatasi("Çıktıya bir ad verin (ör. MUSTERI_HESAP).")
    if not _CIKTI_AD.match(ad):
        raise AdimHatasi("Çıktı adı harfle başlamalı; yalnız harf (Türkçe karakter olmadan), rakam ve _ içerebilir; "
                         "en çok 30 karakter.")
    if any(a["id"] != id_ and str(a.get("ad") or "").upper() == ad.upper() for a in mevcut):
        raise AdimHatasi("«%s» adında başka bir adım var; başka bir ad verin." % ad)
    if any(ks.gorunen_ad(t).split(".")[-1].upper() == ad.upper() for t in veri.get("tablolar") or []):
        raise AdimHatasi("«%s» adında bir tablo var; çıktıya başka bir ad verin." % ad)
    sol, sag = _ref(govde.get("sol")), _ref(govde.get("sag"))
    for ref, taraf in ((sol, "Sol"), (sag, "Sağ")):
        if not (ref.get("ad") or ref.get("id")):
            raise AdimHatasi("%s kaynağı seçin." % taraf)
    tur = str(govde.get("tur") or "sol")
    if tur not in TURLER:
        raise AdimHatasi("Birleştirme türü geçersiz.")
    anahtar = []
    for p in govde.get("anahtar") or []:
        if not isinstance(p, (list, tuple)) or len(p) != 2 or not p[0] or not p[1]:
            raise AdimHatasi("Her anahtar eşleşmesinde hem sol hem sağ kolon seçilmeli.")
        a, b = str(p[0]), str(p[1])
        if any(a == x[0] or b == x[1] for x in anahtar):
            raise AdimHatasi("Bir kolon yalnız bir anahtar eşleşmesinde kullanılabilir.")
        anahtar.append([a, b])
    if not anahtar:
        raise AdimHatasi("En az bir anahtar eşleşmesi seçin (iki kaynağı bağlayan kolonlar; ör. müşteri numarası).")
    if len(anahtar) > ANAHTAR_EN_COK:
        raise AdimHatasi("En çok %d anahtar eşleşmesi seçilebilir." % ANAHTAR_EN_COK)
    kolonlar = govde.get("kolonlar")
    if kolonlar is not None:
        gorulen = []
        for k in kolonlar if isinstance(kolonlar, (list, tuple)) else []:
            k = str(k)
            if k not in gorulen and k not in [p[1] for p in anahtar]:
                gorulen.append(k)
        kolonlar = gorulen
    adim = {"id": id_, "ad": ad, "sol": sol, "sag": sag, "tur": tur, "anahtar": anahtar, "kolonlar": kolonlar}
    _yapi(veri, adim, sira)
    return adim


def kaydet(durum, govde):
    """Adimi taslaga yazar (yeni adim sona eklenir). Doner: adimin id'si."""
    klasor = ks._klasor(durum)

    def islev(veri):
        adim = adim_dogrula(veri, govde)
        adimlar = list(_adimlar(veri))
        if adim["id"]:
            adimlar[_sira(veri, adim["id"])] = adim
        else:
            n = 1 + max([int(a["id"][1:]) for a in adimlar if re.match(r"^a\d+$", a["id"])] or [0])
            adim["id"] = "a%d" % n
            adimlar.append(adim)
        veri["adimlar"] = adimlar
        return adim["id"]
    return ks._guncelle(klasor, islev)


def sil(durum, id_):
    """Adimi siler. Ciktisini kullanan baska adim varsa silinmez (once o adim silinir ya da degistirilir)."""
    klasor = ks._klasor(durum)

    def islev(veri):
        _adim(veri, id_)
        ref = {"tur": "adim", "id": id_}
        kullanan = [a["ad"] for a in _adimlar(veri) if a["sol"] == ref or a["sag"] == ref]
        if kullanan:
            raise AdimHatasi("Bu adımın çıktısını «%s» adımı kullanıyor; önce onu silin ya da kaynağını değiştirin."
                             % "», «".join(kullanan))
        veri["adimlar"] = [a for a in _adimlar(veri) if a["id"] != id_]
        (veri.get("adim_denetim") or {}).pop(id_, None)
    ks._guncelle(klasor, islev)
    with ks._KILIT:
        ks._ISLER.pop((klasor, IS_ON_EK + id_, "denetim"), None)


def imza(veri, adim):
    """Adimin ve kullandigi onceki adimlarin imzasi (biri degisirse denetim «guncel degil» olur)."""
    alt = []
    for ref in (adim["sol"], adim["sag"]):
        if ref["tur"] == "adim":
            try:
                alt.append(imza(veri, _adim(veri, ref["id"])))
            except AdimHatasi:
                alt.append("yok")
    govde = json.dumps([adim["sol"], adim["sag"], adim["tur"], adim["anahtar"], adim.get("kolonlar"), alt],
                       sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(govde.encode("utf-8")).hexdigest()[:16]


def _tabanlar(veri, ref, kume=None):
    """Kaynagin dayandigi tablolar (adimlarin icine kadar)."""
    kume = set() if kume is None else kume
    if ref["tur"] == "tablo":
        kume.add(ref["ad"])
    else:
        a = _adim(veri, ref["id"])
        _tabanlar(veri, a["sol"], kume)
        _tabanlar(veri, a["sag"], kume)
    return kume


def motor(veri, adim):
    """("sql", baglanti): butun tablolar ayni baglantidaki sunucu tablolari; degilse ("pandas", None)."""
    tabanlar = _tabanlar(veri, adim["sol"]) | _tabanlar(veri, adim["sag"])
    if tabanlar and all(sunucu_tablo.sunucu_mu(t) for t in tabanlar):
        baglantilar = set(sunucu_tablo.ad_coz(t)[0] for t in tabanlar)
        if len(baglantilar) == 1:
            return "sql", baglantilar.pop()
    return "pandas", None


# ===========================================================================
# SQL (butun kaynaklar ayni baglantidaki sunucu tablolari)
# ===========================================================================
def _guvenli(ad):
    if not sunucu_tablo._AD.match(str(ad)):
        raise AdimHatasi("«%s» kolon adı sunucu sorgusuna güvenle yazılamıyor (harf, rakam ve _ dışında karakter "
                         "içeriyor)." % ad)
    return str(ad)


def _sql_kaynak(veri, ref, girinti):
    if ref["tur"] == "tablo":
        _b, sema, tablo = sunucu_tablo.ad_coz(ref["ad"])
        return "%s.%s" % (sema, tablo)
    bos = "  " * (girinti + 1)
    return "(\n%s\n%s)" % (adim_sql(veri, _adim(veri, ref["id"]), girinti + 1), bos[:-2])


def _sql_on(adim):
    return " AND ".join("L.%s = R.%s" % (_guvenli(a), _guvenli(b)) for a, b in adim["anahtar"])


def _sql_from(veri, adim, girinti=0):
    bos = "  " * girinti
    return "%sFROM %s L\n%s%s JOIN %s R\n%s  ON %s" % (
        bos, _sql_kaynak(veri, adim["sol"], girinti), bos, "LEFT" if adim["tur"] == "sol" else "INNER",
        _sql_kaynak(veri, adim["sag"], girinti), bos, _sql_on(adim))


def adim_sql(veri, adim, girinti=0):
    """Adimin ciktisini veren SELECT (ic ice alt sorgu; yalniz okur)."""
    bos = "  " * girinti
    secim = []
    for cikti, taraf, kaynak in cikti_kolonlari(veri, adim):
        secim.append("%s  %s.%s%s" % (bos, taraf, _guvenli(kaynak), "" if cikti == kaynak else " AS %s" % _guvenli(cikti)))
    return "%sSELECT\n%s\n%s" % (bos, ",\n".join(secim), _sql_from(veri, adim, girinti))


def denetim_sqlleri(veri, adim):
    """Denetimin bes sorgusu (yalniz SELECT): {"sol", "sag", "sag_tekil", "eslesen", "cikti"}."""
    sol, sag = _sql_kaynak(veri, adim["sol"], 0), _sql_kaynak(veri, adim["sag"], 0)
    sol_an = [_guvenli(p[0]) for p in adim["anahtar"]]
    sag_an = [_guvenli(p[1]) for p in adim["anahtar"]]
    bos = lambda takma, kolonlar: "SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % " OR ".join("%s.%s IS NULL" % (takma, k) for k in kolonlar)
    return {
        "sol": "SELECT COUNT(*), %s FROM %s L" % (bos("L", sol_an), sol),
        "sag": "SELECT COUNT(*), %s FROM %s R" % (bos("R", sag_an), sag),
        "sag_tekil": "SELECT COUNT(*) FROM (SELECT DISTINCT %s FROM %s R WHERE %s) X" % (
            ", ".join("R.%s" % k for k in sag_an), sag, " AND ".join("R.%s IS NOT NULL" % k for k in sag_an)),
        "eslesen": "SELECT COUNT(*) FROM %s L WHERE EXISTS (SELECT 1 FROM %s R WHERE %s)" % (sol, sag, _sql_on(adim)),
        "cikti": "SELECT COUNT(*)\n%s" % _sql_from(veri, adim),
    }


def _tam(v):
    try:
        if v is None or v != v:
            return 0
        return int(v)
    except Exception:           # pylint: disable=broad-except
        return 0


def _sonuc_kur(sol_satir, sol_bos, sag_satir, sag_bos, sag_tekil, eslesen, cikti_satir, cikti_kolon):
    return {"sol_satir": sol_satir, "sol_bos": sol_bos, "sag_satir": sag_satir, "sag_bos": sag_bos,
            "sag_tekil": sag_tekil, "sag_tekrar": max(0, sag_satir - sag_bos - sag_tekil),
            "eslesen": eslesen, "eslesmeyen": max(0, sol_satir - eslesen),
            "cikti_satir": cikti_satir, "cikti_kolon": cikti_kolon}


def denetle_sql(veri, adim, baglanti):
    """Denetim veritabaninda, TABLOLARIN TAMAMINDAN."""
    sql = denetim_sqlleri(veri, adim)

    def tek(anahtar):
        df = sunucu_tablo._calistir(baglanti, sql[anahtar])
        return list(df.itertuples(index=False, name=None))[0]
    sol, sag = tek("sol"), tek("sag")
    return _sonuc_kur(_tam(sol[0]), _tam(sol[1]), _tam(sag[0]), _tam(sag[1]), _tam(tek("sag_tekil")[0]),
                      _tam(tek("eslesen")[0]), _tam(tek("cikti")[0]), len(cikti_kolonlari(veri, adim)))


def _ilk_satir_sqlleri(tip, ic, n):
    rownum = "SELECT * FROM (\n%s\n) X WHERE ROWNUM <= %d" % (ic, n)
    ust = "SELECT TOP %d * FROM (\n%s\n) X" % (n, ic)
    limit = "SELECT * FROM (\n%s\n) X LIMIT %d" % (ic, n)
    if tip == "Oracle":
        return [rownum]
    if tip in sunucu_tablo._UST_TIPLER:
        return [ust]
    if tip == "JDBC":
        return [limit, rownum, ust]
    return [limit]


# ===========================================================================
# PANDAS (Dataiku veri seti, farkli baglantilar ve testler)
# ===========================================================================
def _sayisal_mi(s):
    import pandas as pd
    if pd.api.types.is_bool_dtype(s):
        return False
    if pd.api.types.is_numeric_dtype(s):
        return True
    return s.dtype == object and s.notna().any() and ks._sayisal_seri(s) is not None


def _anahtar_uyumla(a, b, a_ad, b_ad):
    """Iki anahtar kolonunu ayni tipe getirir (tam sayi / ondalikli / Decimal -> ondalikli). Biri sayi biri metinse hata."""
    import pandas as pd
    if a.dtype == b.dtype and a.dtype != object:
        return a, b
    sa, sb = _sayisal_mi(a), _sayisal_mi(b)
    if sa and sb:
        cevir = lambda s: pd.to_numeric(s.map(lambda v: float(v) if v is not None and v == v else float("nan")), errors="coerce")
        return cevir(a), cevir(b)
    if not a.notna().any() or not b.notna().any():      # biri tamamen bos: eslesme olmaz, tip onemsiz
        return a.astype(object), b.astype(object)
    if sa != sb or a.dtype != b.dtype:
        raise AdimHatasi("«%s» ve «%s» anahtar kolonlarının tipi uyuşmuyor (biri sayı ya da tarih, diğeri metin); "
                         "aynı tipte kolonlar seçin." % (a_ad, b_ad))
    return a, b


def _anahtar_tablolari(sol, sag, adim):
    """(sol anahtarlari, sag anahtarlari): ayni adli (__k0, __k1, ...) ve ayni tipli kolonlarla iki tablo."""
    import pandas as pd
    lk, rk = {}, {}
    for i, (a, b) in enumerate(adim["anahtar"]):
        x, y = _anahtar_uyumla(sol[a].reset_index(drop=True), sag[b].reset_index(drop=True), a, b)
        lk["__k%d" % i], rk["__k%d" % i] = x, y
    return pd.DataFrame(lk), pd.DataFrame(rk)


def birlestir_pandas(sol, sag, adim, kolonlar):
    """Adimin ciktisi (pandas). kolonlar: cikti_kolonlari'nin (istenen kismi). Bos anahtar ESLESMEZ (SQL gibi)."""
    import pandas as pd
    lk, rk = _anahtar_tablolari(sol, sag, adim)
    anahtarlar = list(lk.columns)
    sol_al = [(c, k) for c, t, k in kolonlar if t == "L"]
    sag_al = [(c, k) for c, t, k in kolonlar if t == "R"]
    lt = pd.concat([sol[[k for _c, k in sol_al]].reset_index(drop=True), lk], axis=1)
    rt = sag[[k for _c, k in sag_al]].reset_index(drop=True)
    rt.columns = [c for c, _k in sag_al]
    rt = pd.concat([rt, rk], axis=1)
    rt = rt[rk.notna().all(axis=1)]
    try:
        m = lt.merge(rt, how="left" if adim["tur"] == "sol" else "inner", on=anahtarlar)
    except ValueError as e:
        raise AdimHatasi("Anahtar kolonlarının tipi uyuşmuyor: %s" % str(e)[:160])
    return m[[c for c, _t, _k in kolonlar]]


def olc_pandas(sol, sag, adim, cikti_kolon):
    """Denetim olculeri (pandas): SQL yoluyla ayni yapi. Ciktiyi kurmadan, anahtar sayimlariyla hesaplar."""
    lk, rk = _anahtar_tablolari(sol, sag, adim)
    anahtarlar = list(lk.columns)
    sol_bos = int(lk.isna().any(axis=1).sum())
    sag_bos = int(rk.isna().any(axis=1).sum())
    dolu = rk[rk.notna().all(axis=1)]
    sayim = dolu.groupby(anahtarlar, sort=False).size().rename("__n").reset_index() if len(dolu) \
        else dolu.assign(__n=[])
    try:
        n = lk.merge(sayim, how="left", on=anahtarlar)["__n"].fillna(0)
    except ValueError as e:
        raise AdimHatasi("Anahtar kolonlarının tipi uyuşmuyor: %s" % str(e)[:160])
    # sol anahtari bos satir hicbir sag satirla eslesmez
    n = n.where(~lk.isna().any(axis=1).reset_index(drop=True), 0)
    eslesen = int((n > 0).sum())
    cikti = int(n.clip(lower=1).sum()) if adim["tur"] == "sol" else int(n.sum())
    return _sonuc_kur(int(len(sol)), sol_bos, int(len(sag)), sag_bos, int(len(sayim)), eslesen, cikti, cikti_kolon)


def _taban_oku(ad, kolonlar, limit):
    """Bir tablonun YALNIZ istenen kolonlari, ilk `limit` satir (bellekte tutulmaz)."""
    if sunucu_tablo.sunucu_mu(ad):
        return sunucu_tablo.oku(ad, limit, onbellek=False)[list(kolonlar)]
    from fe_agent import iskelet
    return iskelet._kolon_oku(ad, kolonlar, limit)


def _sirali(liste):
    cikti = []
    for k in liste:
        if k not in cikti:
            cikti.append(k)
    return cikti


def _df(veri, ref, gereken, limit, okunan):
    """Kaynagin ciktisi, yalniz `gereken` kolonlarla (pandas). okunan: [{"ad", "satir", "tam"}] (her okunan tablo)."""
    if ref["tur"] == "tablo":
        df = _taban_oku(ref["ad"], list(gereken), limit)
        okunan.append({"ad": ks.gorunen_ad(ref["ad"]), "satir": int(len(df)), "tam": len(df) < limit})
        return df
    adim = _adim(veri, ref["id"])
    istenen = set(gereken)
    kolonlar = [c for c in cikti_kolonlari(veri, adim) if c[0] in istenen]
    sol, sag = _adim_girdileri(veri, adim, kolonlar, limit, okunan)
    return birlestir_pandas(sol, sag, adim, kolonlar)[list(gereken)]


def _adim_girdileri(veri, adim, kolonlar, limit, okunan):
    sol_al = [k for _c, t, k in kolonlar if t == "L"] + [p[0] for p in adim["anahtar"]]
    sag_al = [k for _c, t, k in kolonlar if t == "R"] + [p[1] for p in adim["anahtar"]]
    return (_df(veri, adim["sol"], _sirali(sol_al), limit, okunan),
            _df(veri, adim["sag"], _sirali(sag_al), limit, okunan))


# ===========================================================================
# DENETIM VE ONIZLEME
# ===========================================================================
def denetle(veri, adim):
    """Adimin denetimi. Doner: olculer + "kapsam" ({"tam", "motor", "okunan"})."""
    _yapi(veri, adim, _sira(veri, adim["id"]))
    yol, baglanti = motor(veri, adim)
    if yol == "sql":
        sonuc = denetle_sql(veri, adim, baglanti)
        sonuc["kapsam"] = {"tam": True, "motor": "veritabanı", "okunan": []}
        return sonuc
    okunan = []
    sol, sag = _adim_girdileri(veri, adim, [], DENETIM_SATIR, okunan)
    sonuc = olc_pandas(sol, sag, adim, len(cikti_kolonlari(veri, adim)))
    sonuc["kapsam"] = {"tam": all(o["tam"] for o in okunan), "motor": "ilk satırlar", "okunan": okunan,
                       "sinir": DENETIM_SATIR}
    return sonuc


def _denetim_calistir(klasor, id_):
    anahtar = IS_ON_EK + id_
    ks._is_yaz(klasor, anahtar, "denetim", durum="calisiyor", bas=time.time(), bit=None, hata="")
    try:
        veri = ks._oku(klasor)
        adim = _adim(veri, id_)
        sonuc = dict(denetle(veri, adim), imza=imza(veri, adim), zaman=time.time())

        def islev(v):
            if any(a["id"] == id_ for a in _adimlar(v)):
                v.setdefault("adim_denetim", {})[id_] = sonuc
        ks._guncelle(klasor, islev)
        ks._is_yaz(klasor, anahtar, "denetim", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        if not isinstance(e, AdimHatasi):
            import traceback
            print("01.1 birleştirme adımı denetlenemedi: %s" % traceback.format_exc()[-1500:], flush=True)
        ks._is_yaz(klasor, anahtar, "denetim", durum="hata", bit=time.time(),
                   hata=re.sub(r"\s+", " ", str(e))[:300] or e.__class__.__name__)


def denetim_baslat(durum, id_, esli=False):
    """Adimin denetimini arka planda calistirir."""
    klasor = ks._klasor(durum)
    _adim(ks._oku(klasor), id_)
    anahtar = (klasor, IS_ON_EK + id_, "denetim")
    with ks._KILIT:
        if (ks._ISLER.get(anahtar) or {}).get("durum") == "calisiyor":
            return
        ks._ISLER[anahtar] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    if esli:
        _denetim_calistir(klasor, id_)
    else:
        threading.Thread(target=_denetim_calistir, args=(klasor, id_), daemon=True).start()


def onizle(durum, id_):
    """Adimin ciktisinin ILK SATIRLARI: {"kolonlar", "satirlar", "adet", "kapsam"}."""
    veri = ks._oku(ks._klasor(durum))
    adim = _adim(veri, id_)
    _yapi(veri, adim, _sira(veri, id_))
    yol, baglanti = motor(veri, adim)
    try:
        if yol == "sql":
            son = None
            df = None
            for sql in _ilk_satir_sqlleri(sunucu_tablo._tip(baglanti), adim_sql(veri, adim), ks.ONIZLEME_SATIR):
                try:
                    df = sunucu_tablo._calistir(baglanti, sql)
                    break
                except Exception as e:      # pylint: disable=broad-except
                    son = e
            if df is None:
                raise son
            kapsam = {"tam": True, "motor": "veritabanı", "okunan": []}
        else:
            okunan = []
            kolonlar = cikti_kolonlari(veri, adim)
            sol, sag = _adim_girdileri(veri, adim, kolonlar, ONIZLEME_OKUMA, okunan)
            df = birlestir_pandas(sol, sag, adim, kolonlar)
            kapsam = {"tam": all(o["tam"] for o in okunan), "motor": "ilk satırlar", "okunan": okunan,
                      "sinir": ONIZLEME_OKUMA}
    except AdimHatasi:
        raise
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("«%s» adımının ilk satırları getirilemedi: %s" % (adim["ad"], re.sub(r"\s+", " ", str(e))[:200]))
    return dict(ks._onizleme_kur(df), kapsam=kapsam)


def sql_metni(durum, id_):
    """Adimin sorgusu (yalniz SQL yolunda). Kullanici kopyalayip kendi SQL adiminda calistirabilir."""
    veri = ks._oku(ks._klasor(durum))
    adim = _adim(veri, id_)
    _yapi(veri, adim, _sira(veri, id_))
    if motor(veri, adim)[0] != "sql":
        raise AdimHatasi("Sorgu yalnız bütün kaynakları aynı bağlantıdaki sunucu tabloları olan adımda gösterilir.")
    return adim_sql(veri, adim)


# ===========================================================================
# SAYFANIN VERISI
# ===========================================================================
def kaynaklar(veri):
    """Kaynak olarak secilebilecekler ve kolonlari: [{"ref", "ad", "kolonlar"}] (tablolar, sonra adimlar)."""
    cikti = []
    for ad in veri.get("tablolar") or []:
        cikti.append({"ref": {"tur": "tablo", "ad": ad}, "ad": ks.gorunen_ad(ad),
                      "kolonlar": list(((veri.get("tablo") or {}).get(ad) or {}).get("kolonlar") or [])})
    bellek = {}
    for a in _adimlar(veri):
        try:
            kolonlar = [c[0] for c in cikti_kolonlari(veri, a, bellek)]
        except AdimHatasi:
            kolonlar = []
        cikti.append({"ref": {"tur": "adim", "id": a["id"]}, "ad": a["ad"], "kolonlar": kolonlar})
    return cikti


def alan(klasor, veri):
    """Birlestirme sekmesinin 2. bolumu icin: {"adimlar", "sonuclar", "kullanilmayan", "turler", "calisan"}."""
    adimlar, kullanilan_adim, kullanilan_tablo = [], set(), set()
    denetimler = veri.get("adim_denetim") or {}
    bellek = {}
    for i, a in enumerate(_adimlar(veri)):
        sorun, cikti_kolon, yol = "", 0, ""
        try:
            _yapi(veri, a, i)
            cikti_kolon = len(cikti_kolonlari(veri, a, bellek))
            yol = "veritabanı" if motor(veri, a)[0] == "sql" else "ilk satırlar"
        except AdimHatasi as e:
            sorun = str(e)
        for ref in (a["sol"], a["sag"]):
            (kullanilan_adim if ref["tur"] == "adim" else kullanilan_tablo).add(ref.get("id") or ref.get("ad"))
        denetim = denetimler.get(a["id"])
        if denetim:
            denetim = dict(denetim, guncel=not sorun and denetim.get("imza") == imza(veri, a))
        adimlar.append({"id": a["id"], "ad": a["ad"], "sol": a["sol"], "sag": a["sag"],
                        "sol_ad": ref_adi(veri, a["sol"]), "sag_ad": ref_adi(veri, a["sag"]),
                        "tur": a["tur"], "anahtar": a["anahtar"], "kolonlar": a.get("kolonlar"),
                        "sorun": sorun, "cikti_kolon": cikti_kolon, "motor": yol, "denetim": denetim,
                        "is": ks._is_durumu(klasor, IS_ON_EK + a["id"], "denetim")})
    return {"adimlar": adimlar,
            # SONUC: ciktisini baska adimin kullanmadigi adim(lar). Tek veri icin bir tane olmali.
            "sonuclar": [a["id"] for a in adimlar if a["id"] not in kullanilan_adim],
            "kullanilmayan": [ks.gorunen_ad(t) for t in veri.get("tablolar") or [] if t not in kullanilan_tablo],
            "turler": TURLER, "ek": EK,
            "calisan": any((a["is"] or {}).get("durum") == "calisiyor" for a in adimlar)}
