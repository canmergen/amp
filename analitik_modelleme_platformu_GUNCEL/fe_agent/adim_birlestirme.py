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

from fe_agent import adim_donusum as donusum
from fe_agent import degisken_uretim
from fe_agent import kaynak_sayfa as ks
from fe_agent import sunucu_tablo
from fe_agent.akis_durum import AdimHatasi

DENETIM_SATIR = 1000000      # pandas yolunda denetim icin tablo basina okunan en cok satir (yalniz anahtar kolonlar)
HAZIR_DIGER_SATIR = 2000000  # hazirlanmis tablo okunurken «baska tablodan kolon»un tablosundan okunan en cok satir (dar: anahtar + alinan kolonlar)
ONIZLEME_OKUMA = 20000       # pandas yolunda onizleme icin tablo basina okunan en cok satir
ANAHTAR_EN_COK = 6
ALTALTA_KOLON_EN_COK = 12     # alt alta eklemede eslesen kolon sayisi
ADIM_EN_COK = 80
IS_ON_EK = "#adim:"
# ADIM TIPLERI. birlestir: iki kaynak (bu modul). duzelt / ozetle: tek kaynak (adim_donusum.py).
TIPLER = {"birlestir": "Birleştirme", "duzelt": "Düzeltme", "ozetle": "Özetleme"}
TURLER = {"sol": "Soldaki bütün satırlar kalsın", "ic": "Yalnız eşleşen satırlar kalsın",
          # CAPRAZ: anahtarsiz; soldaki HER satir sagdaki HER satirla eslesir (kimlik x donem izgarasi boyle kurulur)
          "capraz": "Her satır her satırla eşleşsin (anahtarsız; kimlik × dönem ızgarası)",
          # ALT ALTA: iki kaynagin SATIRLARI alt alta eklenir (UNION ALL). Eslesen kolonlar ciktida SOL kolonun adiyla durur; istenirse
          # satirin hangi kaynaktan geldigini soyleyen bir kolon eklenir ("etiket": {"ad", "sol", "sag"}). Ayri tablolardaki olaylar
          # boyle tek bir olay akisina iner (tablolar arasi sira: once kart islemi, sonra havale ...).
          "altalta": "Satırlar alt alta eklensin (eşleşen kolonlarla; ayrı tablolardaki olaylar tek akışta)"}
ETIKET_GENISLIK = 120        # kaynak kolonunun veritabanindaki genisligi (deger en cok 30 karakter; cok baytli harfler icin pay)
ETIKET_DEGER = re.compile(r"^[A-Za-z0-9_ ÇĞİÖŞÜçğıöşü.-]{1,30}$")
CAPRAZ_EN_COK = 500000000         # capraz birlestirmenin cikti satiri bundan fazlaysa denetim uyarir (sol satir x sag satir)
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


def _tip(adim):
    return adim.get("tip") or "birlestir"       # (tip alani olmayan eski kayit birlestirme adimidir)


def _girdiler(adim):
    """Adimin kaynak(lar)i: birlestirmede [sol, sag], tek kaynakli adimda [kaynak]."""
    return [adim["sol"], adim["sag"]] if _tip(adim) == "birlestir" else [adim["kaynak"]]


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
        # TABLO HAZIRLANMIS HALIYLE OKUNUR (tablo_hazirligi): Dataiku veri setinde tablonun YENI kolonlari (baska tablodan alinanlar
        # dahil) adimlara ACIKTIR; tablo okunurken hesaplanir. Veritabani tablosunda yeni kolon tanimlanamaz (eski kayit varsa disarida).
        yeni = set(ks.turet_adlari(t)) if sunucu_tablo.sunucu_mu(ref["ad"]) else set()
        return [k for k in (t.get("kolonlar") or []) if k not in yeni]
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
    """Adimin ciktisi: [(cikti adi, taraf, kaynaktaki adi), ...]. taraf: birlestirmede "L" / "R" (sol / sag kaynak);
    tek kaynakli adimda "K" (kaynaktan gelen kolon) ya da "F" (ozetleme adiminin URETTIGI degisken; kaynagi yok)."""
    bellek = {} if bellek is None else bellek
    if adim["id"] in bellek:
        return bellek[adim["id"]]
    sira = _sira(veri, adim["id"])
    tip = _tip(adim)
    if tip != "birlestir":
        kaynak_k = ref_kolonlari(veri, adim["kaynak"], sira, bellek)
        if tip == "duzelt":
            cikti = [(c, "K" if k else "F", k) for c, k in donusum.duzelt_cikti(adim, kaynak_k)]     # (F: uretilen yeni kolon)
        else:
            cikti = [(c, "K" if k else "F", k) for c, k in donusum.ozetle_cikti(adim)]
        bellek[adim["id"]] = cikti
        return cikti
    sol_k = ref_kolonlari(veri, adim["sol"], sira, bellek)
    sag_k = ref_kolonlari(veri, adim["sag"], sira, bellek)
    if adim.get("tur") == "altalta":
        # (eslesen kolonlar SOL kolonun adiyla; kaynak kolonu solda zaten varsa oradan gelir (zincirleme), yoksa uretilir)
        cikti = [(a, "L", a) for a, _b in adim.get("anahtar") or []]
        e = adim.get("etiket")
        if e:
            cikti.append((e["ad"], "F", None))
        bellek[adim["id"]] = cikti
        return cikti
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


def koken(veri, ref, kolon):
    """Kolonun geldigi (tablo, kolon); uretilmis degiskense ya da izlenemiyorsa None."""
    if ref["tur"] == "tablo":
        return (ref["ad"], kolon)
    try:
        adim = _adim(veri, ref["id"])
        for c, taraf, kaynak in cikti_kolonlari(veri, adim):
            if c == kolon:
                if taraf == "F":
                    return None
                return koken(veri, adim["sol"] if taraf == "L" else adim["sag"] if taraf == "R" else adim["kaynak"], kaynak)
    except AdimHatasi:
        pass
    return None


def kokenler(veri, ref, kolon):
    """Kolonun geldigi BUTUN (tablo, kolon) ciftleri: alt alta eklemede kolon iki kaynaktan da gelir. Uretilmis kolonda []."""
    if ref["tur"] == "tablo":
        return [(ref["ad"], kolon)]
    try:
        adim = _adim(veri, ref["id"])
        for c, taraf, kaynak in cikti_kolonlari(veri, adim):
            if c == kolon:
                if taraf == "F":
                    return []
                if _tip(adim) == "birlestir" and adim.get("tur") == "altalta":
                    sag = dict((a, b) for a, b in adim["anahtar"]).get(kaynak)
                    cikti = kokenler(veri, adim["sol"], kaynak) + (kokenler(veri, adim["sag"], sag) if sag else [])
                    return [x for i, x in enumerate(cikti) if x not in cikti[:i]]
                return kokenler(veri, adim["sol"] if taraf == "L" else adim["sag"] if taraf == "R" else adim["kaynak"], kaynak)
    except AdimHatasi:
        pass
    return []


def _etiket_ureten(veri, ref, kolon):
    """Kolon, yukaridaki bir ALT ALTA eklemenin urettigi KAYNAK kolonuysa o adim; degilse None."""
    if ref["tur"] == "tablo":
        return None
    try:
        adim = _adim(veri, ref["id"])
        for c, taraf, kaynak in cikti_kolonlari(veri, adim):
            if c == kolon:
                if _tip(adim) == "birlestir" and adim.get("tur") == "altalta":
                    return adim if taraf == "F" else None
                if taraf == "F":
                    return None
                return _etiket_ureten(veri, adim["sol"] if taraf == "L" else adim["sag"] if taraf == "R" else adim["kaynak"], kaynak)
    except AdimHatasi:
        pass
    return None


def _etiket_solda(veri, adim):
    """Alt alta eklemenin kaynak kolonu SOL kaynakta zaten var mi (zincirleme: soldaki degerler oldugu gibi kalir). Kayitli "sol"
    degerine DEGIL, sol kaynagin bugunku kolonlarina bakilir (yukaridaki adim sonradan degismis olabilir)."""
    e = adim.get("etiket")
    if not e:
        return False
    try:
        return e["ad"] in ref_kolonlari(veri, adim["sol"], _sira(veri, adim.get("id")))
    except AdimHatasi:
        return False


def etiket_degerleri(veri, adim):
    """Alt alta eklemenin kaynak kolonunda gorulebilecek BUTUN degerler (zincirde yukaridaki adimlarinkiler de)."""
    e = adim.get("etiket")
    if not e:
        return []
    if _etiket_solda(veri, adim):
        ust = _etiket_ureten(veri, adim["sol"], e["ad"])
        return (etiket_degerleri(veri, ust) if ust else []) + [e["sag"]]
    return [e["sol"], e["sag"]]


def ureten(veri, ref, kolon):
    """URETILMIS kolonu (ozet degiskeni, yeni kolon, kaynak kolonu) ureten adim: (adimin adi, oradaki kolon adi) | None."""
    if ref["tur"] == "tablo":
        return None
    try:
        adim = _adim(veri, ref["id"])
        for c, taraf, kaynak in cikti_kolonlari(veri, adim):
            if c == kolon:
                if taraf == "F":
                    return (adim["ad"], c)
                return ureten(veri, adim["sol"] if taraf == "L" else adim["sag"] if taraf == "R" else adim["kaynak"], kaynak)
    except AdimHatasi:
        pass
    return None


def _yapi(veri, adim, sira):
    """Adimin yapisini sinar (kaynaklar duruyor mu, kullandigi kolonlar yerinde mi). Hata: AdimHatasi."""
    tip = _tip(adim)
    if tip != "birlestir":
        kolonlar = ref_kolonlari(veri, adim["kaynak"], sira)
        (donusum.duzelt_yapi if tip == "duzelt" else donusum.ozetle_yapi)(adim, kolonlar)
        return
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
    e = adim.get("etiket") if adim.get("tur") == "altalta" else None
    if e:
        if e["ad"] in [p[0] for p in adim["anahtar"]]:
            raise AdimHatasi("Kaynak kolonunun adı («%s») eşleşen kolonlardan biriyle aynı olamaz." % e["ad"])
        if e["ad"] in sol_k and _etiket_ureten(veri, adim["sol"], e["ad"]) is None:
            # (soldaki ayni adli kolon bir kaynak kolonu DEGIL: sayi / tarih olabilir, sabit metinle alt alta eklenemez)
            raise AdimHatasi("Sol kaynakta «%s» adında bir kolon zaten var; kaynağı yazan kolona başka bir ad verin." % e["ad"])
        if e["ad"] not in sol_k and not e.get("sol"):
            raise AdimHatasi("Sol kaynağın satırlarına yazılacak değeri girin (ör. KART).")
        if any(e["ad"].upper() == k.upper() for k in sol_k if k != e["ad"]):
            raise AdimHatasi("Kaynak kolonunun adı («%s») sol kaynaktaki bir kolonla yalnız harf büyüklüğüyle ayrışıyor; başka bir ad verin." % e["ad"])


def adim_dogrula(veri, govde):
    """Sayfadan gelen adimi dogrular ve sadelestirir (id varsa o adim degisir). Hata: AdimHatasi."""
    govde = govde if isinstance(govde, dict) else {}
    id_ = str(govde.get("id") or "")
    mevcut = [a for a in _adimlar(veri)]
    if id_ and not any(a["id"] == id_ for a in mevcut):
        raise AdimHatasi("Birleştirme adımı bulunamadı.")
    if not id_ and len(mevcut) >= ADIM_EN_COK:
        raise AdimHatasi("En çok %d adım tanımlanabilir." % ADIM_EN_COK)
    tip = str(govde.get("tip") or "birlestir")
    if tip not in TIPLER:
        raise AdimHatasi("Adım türü geçersiz.")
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
    if tip != "birlestir":
        kaynak = _ref(govde.get("kaynak"))
        if not (kaynak.get("ad") or kaynak.get("id")):
            raise AdimHatasi("Kaynağı seçin.")
        kolonlar = ref_kolonlari(veri, kaynak, sira)
        alanlar = (donusum.duzelt_dogrula if tip == "duzelt" else donusum.ozetle_dogrula)(govde, kolonlar)
        adim = dict(alanlar, id=id_, ad=ad, tip=tip, kaynak=kaynak)
        _yapi(veri, adim, sira)
        return adim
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
    etiket = None
    if tur == "altalta":
        e = govde.get("etiket") if isinstance(govde.get("etiket"), dict) else {}
        e_ad = re.sub(r"\s+", "_", str(e.get("ad") or "").strip())
        if e_ad:
            if not _CIKTI_AD.match(e_ad):
                raise AdimHatasi("Kaynak kolonunun adı harfle başlamalı; yalnız harf (Türkçe karakter olmadan), rakam ve _ içerebilir; en çok 30 karakter.")
            etiket = {"ad": e_ad, "sol": str(e.get("sol") or "").strip(), "sag": str(e.get("sag") or "").strip()}
            for deger, taraf in ((etiket["sol"], "Sol"), (etiket["sag"], "Sağ")):
                if deger and not ETIKET_DEGER.match(deger):
                    raise AdimHatasi("%s kaynağın satırlarına yazılacak değer en çok 30 karakter olmalı; yalnız harf, rakam, boşluk, nokta, - ve _ içerebilir." % taraf)
            if not etiket["sag"]:
                raise AdimHatasi("Sağ kaynağın satırlarına yazılacak değeri girin (ör. HAVALE).")
            if etiket["sol"] and etiket["sol"].upper() == etiket["sag"].upper():
                raise AdimHatasi("Sol ve sağ kaynağın değerleri aynı olamaz (satırın hangi kaynaktan geldiği anlaşılmaz).")
    if tur == "capraz":
        if anahtar:
            raise AdimHatasi("Çapraz birleştirmede anahtar seçilmez: her satır her satırla eşleşir.")
    elif not anahtar and tur == "altalta":
        raise AdimHatasi("En az bir kolon eşleşmesi seçin (alt alta eklenecek kolonlar; ör. müşteri numarası ve işlem tarihi).")
    elif not anahtar:
        raise AdimHatasi("En az bir anahtar eşleşmesi seçin (iki kaynağı bağlayan kolonlar; ör. müşteri numarası).")
    if len(anahtar) > (ALTALTA_KOLON_EN_COK if tur == "altalta" else ANAHTAR_EN_COK):
        raise AdimHatasi("En çok %d %s eşleşmesi seçilebilir." % ((ALTALTA_KOLON_EN_COK, "kolon") if tur == "altalta" else (ANAHTAR_EN_COK, "anahtar")))
    kolonlar = govde.get("kolonlar") if tur != "altalta" else None
    if kolonlar is not None:
        gorulen = []
        for k in kolonlar if isinstance(kolonlar, (list, tuple)) else []:
            k = str(k)
            if k not in gorulen and k not in [p[1] for p in anahtar]:
                gorulen.append(k)
        kolonlar = gorulen
    adim = {"id": id_, "ad": ad, "tip": "birlestir", "sol": sol, "sag": sag, "tur": tur, "anahtar": anahtar, "kolonlar": kolonlar}
    if etiket:
        adim["etiket"] = etiket
    _yapi(veri, adim, sira)
    if etiket and etiket["ad"] in ref_kolonlari(veri, sol, sira):
        etiket["sol"] = ""              # (kaynak kolonu solda ZATEN var: soldaki degerler oldugu gibi kalir)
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
        kullanan = [a["ad"] for a in _adimlar(veri) if ref in _girdiler(a)]
        if kullanan:
            raise AdimHatasi("Bu adımın çıktısını «%s» adımı kullanıyor; önce onu silin ya da kaynağını değiştirin."
                             % "», «".join(kullanan))
        veri["adimlar"] = [a for a in _adimlar(veri) if a["id"] != id_]
        (veri.get("adim_denetim") or {}).pop(id_, None)
    ks._guncelle(klasor, islev)
    with ks._KILIT:
        ks._ISLER.pop((klasor, IS_ON_EK + id_, "denetim"), None)


def tablo_hazirligi(veri, ad):
    """Tablonun HAZIRLIGI (Kaynak Tablolar'daki hazirlik adimlari): (yeni kolon tanimlari, on filtre). Birlestirme adimlari
    tabloyu BU HALIYLE okur: once yeni kolonlar (baska tablodan alinanlar dahil), sonra on filtre; ozet, sade veri seti ve
    orneklem isleriyle AYNI sira. Veritabani tablosunda ve hazirligi olmayan tabloda ([], [])."""
    t = (veri.get("tablo") or {}).get(ad) or {}
    if sunucu_tablo.sunucu_mu(ad):
        return [], []
    return ks.sade_turetleri(t), ks.ornek_filtresi(t)


def imza(veri, adim):
    """Adimin ve kullandigi onceki adimlarin imzasi (biri degisirse denetim «guncel degil» olur). Girdi tablonun HAZIRLIGI
    (yeni kolonlar, on filtre) da imzadadir: hazirlik degisirse adimin okudugu satirlar / kolonlar degisir."""
    alt, hazir = [], []
    for ref in _girdiler(adim):
        if ref["tur"] == "adim":
            try:
                alt.append(imza(veri, _adim(veri, ref["id"])))
            except AdimHatasi:
                alt.append("yok")
        else:
            turet, filtre = tablo_hazirligi(veri, ref["ad"])
            if turet or filtre:
                hazir.append([ref["ad"], turet, filtre])
    if _tip(adim) == "birlestir":       # (onceki surumle ayni imza: kayitli denetimler guncel kalsin)
        icerik = [adim["sol"], adim["sag"], adim["tur"], adim["anahtar"], adim.get("kolonlar"), alt]
        if adim.get("etiket"):
            icerik.append(adim["etiket"])
    else:
        icerik = [dict((k, v) for k, v in adim.items() if k not in ("id", "ad")), alt]
    if hazir:                           # (hazirligi olmayan tabloda imza eskisiyle ayni)
        icerik.append({"hazirlik": hazir})
    return hashlib.sha1(json.dumps(icerik, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _tabanlar(veri, ref, kume=None):
    """Kaynagin dayandigi tablolar (adimlarin icine kadar)."""
    kume = set() if kume is None else kume
    if ref["tur"] == "tablo":
        kume.add(ref["ad"])
    else:
        for g in _girdiler(_adim(veri, ref["id"])):
            _tabanlar(veri, g, kume)
    return kume


def motor(veri, adim):
    """("sql", baglanti): butun tablolar ayni baglantidaki sunucu tablolari; degilse ("pandas", None)."""
    tabanlar = set()
    for g in _girdiler(adim):
        _tabanlar(veri, g, tabanlar)
    if tabanlar and all(sunucu_tablo.sunucu_mu(t) for t in tabanlar):
        baglantilar = set(sunucu_tablo.ad_coz(t)[0] for t in tabanlar)
        if len(baglantilar) == 1:
            return "sql", baglantilar.pop()
    return "pandas", None


def _vt(veri, adim):
    """Adimin calisacagi veritabaninin tipi (SQL yolunda; degilse "")."""
    yol, baglanti = motor(veri, adim)
    return sunucu_tablo._tip(baglanti) if yol == "sql" else ""


# ===========================================================================
# SQL (butun kaynaklar ayni baglantidaki sunucu tablolari)
# ===========================================================================
def _guvenli(ad):
    if not sunucu_tablo._AD.match(str(ad)):
        raise AdimHatasi("«%s» kolon adı sunucu sorgusuna güvenle yazılamıyor (harf, rakam ve _ dışında karakter "
                         "içeriyor)." % ad)
    return str(ad)


def _sql_kaynak(veri, ref, girinti, vt=""):
    if ref["tur"] == "tablo":
        # veri["_sql_adlar"]: tablo -> sorguda yazilacak ad (Spark SQL'de tablolar gorunum adlariyla okunur;
        # bkz. fe_agent/baz_tarif.py)
        if veri.get("_sql_adlar") is not None:
            return veri["_sql_adlar"][ref["ad"]]
        _b, sema, tablo = sunucu_tablo.ad_coz(ref["ad"])
        return "%s.%s" % (sema, tablo)
    bos = "  " * (girinti + 1)
    return "(\n%s\n%s)" % (adim_sql(veri, _adim(veri, ref["id"]), girinti + 1, vt), bos[:-2])


def _sql_on(adim):
    return " AND ".join("L.%s = R.%s" % (_guvenli(a), _guvenli(b)) for a, b in adim["anahtar"])


def _sql_from(veri, adim, girinti=0, vt=""):
    bos = "  " * girinti
    if adim["tur"] == "capraz":
        return "%sFROM %s L\n%sCROSS JOIN %s R" % (bos, _sql_kaynak(veri, adim["sol"], girinti, vt), bos, _sql_kaynak(veri, adim["sag"], girinti, vt))
    return "%sFROM %s L\n%s%s JOIN %s R\n%s  ON %s" % (
        bos, _sql_kaynak(veri, adim["sol"], girinti, vt), bos, "LEFT" if adim["tur"] == "sol" else "INNER",
        _sql_kaynak(veri, adim["sag"], girinti, vt), bos, _sql_on(adim))


def _altalta_sql(veri, adim, girinti, vt, kolonlar=None):
    """ALT ALTA ekleme (UNION ALL): iki SELECT; kolonlar SOL kolonun adiyla. kolonlar: yalniz bu cikti kolonlari (None = hepsi)."""
    bos = "  " * girinti
    e = adim.get("etiket")
    sol_var = _etiket_solda(veri, adim)             # (kaynak kolonu solda zaten var)
    # (sabit metin her dalda AYNI tipte: bazi veritabanlari birlesimin tipini ilk daldan alir ve uzun degeri keser)
    sabit = lambda deger: "CAST('%s' AS VARCHAR(%d))" % (deger, ETIKET_GENISLIK)      # noqa: E731
    sol_s, sag_s = [], []
    for a, b in adim["anahtar"]:
        if kolonlar is None or a in kolonlar:
            sol_s.append("%s  L.%s" % (bos, _guvenli(a)))
            sag_s.append("%s  R.%s AS %s" % (bos, _guvenli(b), _guvenli(a)))
    if e and (kolonlar is None or e["ad"] in kolonlar):
        sol_s.append("%s  %s" % (bos, "L.%s" % _guvenli(e["ad"]) if sol_var else "%s AS %s" % (sabit(e["sol"]), _guvenli(e["ad"]))))
        sag_s.append("%s  %s AS %s" % (bos, sabit(e["sag"]), _guvenli(e["ad"])))
    if not sol_s:                                   # (yalniz satir sayisi isteniyorsa)
        sol_s, sag_s = ["%s  1 AS AMP_BIR" % bos], ["%s  1 AS AMP_BIR" % bos]
    return "%sSELECT\n%s\n%sFROM %s L\n%sUNION ALL\n%sSELECT\n%s\n%sFROM %s R" % (
        bos, ",\n".join(sol_s), bos, _sql_kaynak(veri, adim["sol"], girinti, vt), bos, bos, ",\n".join(sag_s), bos, _sql_kaynak(veri, adim["sag"], girinti, vt))


def adim_sql(veri, adim, girinti=0, vt=None):
    """Adimin ciktisini veren SELECT (ic ice alt sorgu; yalniz okur)."""
    vt = _vt(veri, adim) if vt is None else vt
    tip = _tip(adim)
    if tip != "birlestir":
        kaynak_sql = _sql_kaynak(veri, adim["kaynak"], girinti + 1, vt)
        if tip == "ozetle":
            return donusum.ozetle_sql(adim, kaynak_sql, vt, girinti)
        return donusum.duzelt_sql(adim, kaynak_sql, ref_kolonlari(veri, adim["kaynak"], _sira(veri, adim["id"])), vt, girinti)
    bos = "  " * girinti
    if adim["tur"] == "altalta":
        return _altalta_sql(veri, adim, girinti, vt)
    secim = []
    for cikti, taraf, kaynak in cikti_kolonlari(veri, adim):
        secim.append("%s  %s.%s%s" % (bos, taraf, _guvenli(kaynak), "" if cikti == kaynak else " AS %s" % _guvenli(cikti)))
    return "%sSELECT\n%s\n%s" % (bos, ",\n".join(secim), _sql_from(veri, adim, girinti, vt))


def denetim_sqlleri(veri, adim, vt=""):
    """Birlestirme adiminin denetim sorgulari (yalniz SELECT): {"sol", "sag", "sag_tekil", "eslesen", "cikti"}."""
    sol, sag = _sql_kaynak(veri, adim["sol"], 0, vt), _sql_kaynak(veri, adim["sag"], 0, vt)
    sol_an = [_guvenli(p[0]) for p in adim["anahtar"]]
    sag_an = [_guvenli(p[1]) for p in adim["anahtar"]]
    bos = lambda takma, kolonlar: "SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % " OR ".join("%s.%s IS NULL" % (takma, k) for k in kolonlar)
    if adim["tur"] == "altalta":
        return {"sol": "SELECT COUNT(*), 0 FROM %s L" % sol, "sag": "SELECT COUNT(*), 0 FROM %s R" % sag, "sag_tekil": "SELECT COUNT(*) FROM %s R" % sag,
                "eslesen": "SELECT COUNT(*) FROM %s L" % sol, "cikti": "SELECT COUNT(*) FROM (\n%s\n) X" % _altalta_sql(veri, adim, 1, vt)}
    if adim["tur"] == "capraz":
        return {"sol": "SELECT COUNT(*), 0 FROM %s L" % sol, "sag": "SELECT COUNT(*), 0 FROM %s R" % sag, "sag_tekil": "SELECT COUNT(*) FROM %s R" % sag,
                "eslesen": "SELECT COUNT(*) FROM %s L WHERE EXISTS (SELECT 1 FROM %s R)" % (sol, sag), "cikti": "SELECT COUNT(*)\n%s" % _sql_from(veri, adim, 0, vt)}
    return {
        "sol": "SELECT COUNT(*), %s FROM %s L" % (bos("L", sol_an), sol),
        "sag": "SELECT COUNT(*), %s FROM %s R" % (bos("R", sag_an), sag),
        "sag_tekil": "SELECT COUNT(*) FROM (SELECT DISTINCT %s FROM %s R WHERE %s) X" % (
            ", ".join("R.%s" % k for k in sag_an), sag, " AND ".join("R.%s IS NOT NULL" % k for k in sag_an)),
        "eslesen": "SELECT COUNT(*) FROM %s L WHERE EXISTS (SELECT 1 FROM %s R WHERE %s)" % (sol, sag, _sql_on(adim)),
        "cikti": "SELECT COUNT(*)\n%s" % _sql_from(veri, adim, 0, vt),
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
    """Denetim veritabaninda, TABLOLARIN TAMAMINDAN (adimin tipine gore)."""
    vt = sunucu_tablo._tip(baglanti)
    tip = _tip(adim)

    def tek(sql):
        return list(sunucu_tablo._calistir(baglanti, sql).itertuples(index=False, name=None))[0]
    cikti_kolon = len(cikti_kolonlari(veri, adim))
    if tip == "birlestir":
        sql = denetim_sqlleri(veri, adim, vt)
        sol, sag = tek(sql["sol"]), tek(sql["sag"])
        return _sonuc_kur(_tam(sol[0]), _tam(sol[1]), _tam(sag[0]), _tam(sag[1]), _tam(tek(sql["sag_tekil"])[0]),
                          _tam(tek(sql["eslesen"])[0]), _tam(tek(sql["cikti"])[0]), cikti_kolon)
    kaynak_sql = _sql_kaynak(veri, adim["kaynak"], 0, vt)
    if tip == "duzelt":
        sql = donusum.duzelt_denetim_sqlleri(adim, kaynak_sql, ref_kolonlari(veri, adim["kaynak"], _sira(veri, adim["id"])), vt)
        girdi, suzulmus, cikti = _tam(tek(sql["girdi"])[0]), _tam(tek(sql["suzulmus"])[0]), _tam(tek(sql["cikti"])[0])
        return {"girdi_satir": girdi, "suzulen": girdi - suzulmus, "tekrar": suzulmus - cikti, "cikti_satir": cikti, "cikti_kolon": cikti_kolon}
    sql = donusum.ozetle_denetim_sqlleri(adim, kaynak_sql, vt)
    g = tek(sql["girdi"])
    sonuc = {"girdi_satir": _tam(g[0]), "bos_anahtar": _tam(g[1]), "cikti_satir": _tam(tek(sql["cikti"])[0]), "cikti_kolon": cikti_kolon}
    sabit = 2
    if adim.get("zaman"):
        sonuc.update({"tarih_bos": _tam(g[2]), "pencere_ici": _tam(g[3]), "ref_sonrasi": _tam(g[4])})
        sabit = 5
    if adim.get("tarif"):
        # her dilimde ve her pencerede kac satir (sorgudaki S0, S1 ... kolonlari; sira degisken_uretim.denetim_kosullari ile ayni)
        from fe_agent import degisken_uretim
        sonuc["suzgec_satir"] = [{"tur": k["tur"], "kod": k["kod"], "metin": k["metin"], "satir": _tam(g[sabit + i])}
                                 for i, k in enumerate(degisken_uretim.denetim_kosullari(adim, vt))]
    return sonuc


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


def _altalta_uyumla(a, b, a_ad, b_ad):
    """Alt alta eklenecek iki kolonu ayni tipe getirir. TARIH kolonlari cozunurlukleri (saniye / mikrosaniye / nanosaniye) ya da
    tasiyicilari (tarih tipi / tarih nesnesi tutan genel kolon) farkli olsa da birlesir; SAYI ya da METIN kolonu tarih kolonuyla
    eklenmez (veritabani da eklemez). Saat dilimi tasiyan kolonda duvar saati kalir. Gerisi anahtar kolonlariyla ayni kural."""
    import datetime
    import numpy as np
    import pandas as pd
    tarih_mi = pd.api.types.is_datetime64_any_dtype
    if not (tarih_mi(a) or tarih_mi(b)):
        return _anahtar_uyumla(a, b, a_ad, b_ad)

    def uyusmaz():
        raise AdimHatasi("«%s» ve «%s» kolonlarının tipi uyuşmuyor (biri tarih, diğeri tarih değil ya da tarihe çevrilemeyen değerler "
                         "taşıyor); aynı tipte kolonlar seçin." % (a_ad, b_ad))

    def cevir(s):
        if tarih_mi(s):
            return s.dt.tz_localize(None) if getattr(s.dtype, "tz", None) is not None else s
        if not s.notna().any():
            return None                                 # (tamamen bos: oteki tarafin tipini alir)
        if s.dtype != object or s.dropna().map(lambda v: not isinstance(v, (datetime.date, np.datetime64))).any():
            uyusmaz()
        try:
            y = pd.to_datetime(s, errors="coerce")
        except Exception:       # pylint: disable=broad-except
            uyusmaz()
        if not tarih_mi(y) or int(y.notna().sum()) != int(s.notna().sum()):
            uyusmaz()
        return y
    ya, yb = cevir(a), cevir(b)
    if ya is None:
        ya = pd.Series(pd.NaT, index=a.index, dtype=yb.dtype)
    if yb is None:
        yb = pd.Series(pd.NaT, index=b.index, dtype=ya.dtype)
    # ortak cozunurluk: iki taraftan INCE olani (saniyenin kesri kaybolmasin); uzak tarih o cozunurluge sigmiyorsa bir kabasi
    sira = ["s", "ms", "us", "ns"]
    birim = lambda s: (lambda u: u if u in sira else "us")(np.datetime_data(s.dtype)[0])      # noqa: E731
    for i in range(max(sira.index(birim(ya)), sira.index(birim(yb))), -1, -1):
        try:
            return ya.astype("datetime64[%s]" % sira[i]), yb.astype("datetime64[%s]" % sira[i])
        except Exception:       # pylint: disable=broad-except
            continue
    raise AdimHatasi("«%s» ve «%s» tarih kolonları ortak bir tarih tipine getirilemedi (çok uzak bir tarih olabilir)." % (a_ad, b_ad))


def _altalta_pandas(sol, sag, adim, kolonlar):
    """ALT ALTA ekleme (pandas): once sol, sonra sag satirlar; kolonlar sol kolonun adiyla. Eslesen kolonlarin tipi uyusmali (SQL gibi)."""
    import pandas as pd
    es = dict((a, b) for a, b in adim["anahtar"])
    e = adim.get("etiket")
    istenen = [c for c, _t, _k in kolonlar]
    lt, rt = {}, {}
    for c in istenen:
        if c in es:
            lt[c], rt[c] = _altalta_uyumla(sol[c].reset_index(drop=True), sag[es[c]].reset_index(drop=True), c, es[c])
        elif e and c == e["ad"]:
            lt[c] = sol[c].reset_index(drop=True) if c in sol.columns else pd.Series([e["sol"]] * len(sol), dtype=object)
            rt[c] = pd.Series([e["sag"]] * len(sag), dtype=object)
    lt, rt = pd.DataFrame(lt, index=range(len(sol))), pd.DataFrame(rt, index=range(len(sag)))
    # (bos bir taraf ciktinin kolon tiplerini bozmasin: yalniz satiri olan taraflar eklenir)
    parcalar = [p for p in (lt, rt) if len(p)] or [lt]
    return pd.concat(parcalar, ignore_index=True)[istenen] if len(parcalar) > 1 else parcalar[0].reset_index(drop=True)[istenen]


def birlestir_pandas(sol, sag, adim, kolonlar):
    """Adimin ciktisi (pandas). kolonlar: cikti_kolonlari'nin (istenen kismi). Bos anahtar ESLESMEZ (SQL gibi)."""
    import pandas as pd
    if adim["tur"] == "altalta":
        return _altalta_pandas(sol, sag, adim, kolonlar)
    sol_al = [(c, k) for c, t, k in kolonlar if t == "L"]
    sag_al = [(c, k) for c, t, k in kolonlar if t == "R"]
    if adim["tur"] == "capraz":
        lt = sol[[k for _c, k in sol_al]].reset_index(drop=True)
        rt = sag[[k for _c, k in sag_al]].reset_index(drop=True)
        rt.columns = [c for c, _k in sag_al]
        return lt.merge(rt, how="cross")[[c for c, _t, _k in kolonlar]]
    lk, rk = _anahtar_tablolari(sol, sag, adim)
    anahtarlar = list(lk.columns)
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
    if adim["tur"] == "capraz":
        return _sonuc_kur(int(len(sol)), 0, int(len(sag)), 0, int(len(sag)), int(len(sol)) if len(sag) else 0, int(len(sol)) * int(len(sag)), cikti_kolon)
    if adim["tur"] == "altalta":
        return _sonuc_kur(int(len(sol)), 0, int(len(sag)), 0, int(len(sag)), int(len(sol)), int(len(sol)) + int(len(sag)), cikti_kolon)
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


def _hazir_oku(veri, ad, kolonlar, limit, okunan):
    """Tablonun `kolonlar`i, HAZIRLANMIS haliyle (tablo_hazirligi): kaynak kolonlar okunur (istenenler + istenen yeni kolonlarin
    ve filtrenin baktiklari), yeni kolonlar eklenir (baska tablodan alinan kolonun tablosu en cok HAZIR_DIGER_SATIR satir okunur), on filtre
    uygulanir. Hazirligi olmayan tabloda dogrudan okuma. okunan'a okunan HER tablo yazilir."""
    turet, filtre = tablo_hazirligi(veri, ad)
    kayit = lambda tablo, df: okunan.append({"ad": ks.gorunen_ad(tablo), "satir": int(len(df)), "tam": limit is None or len(df) < limit})  # noqa: E731
    if not turet and not filtre:
        df = _taban_oku(ad, list(kolonlar), limit)
        kayit(ad, df)
        return df
    from fe_agent import duzenleme, on_filtre
    yeni = set(duzenleme.adlar(turet))
    gerek = set(kolonlar) | set(k["kolon"] for k in filtre)
    kullan = []
    try:
        for td in reversed(turet):      # (istenen yeni kolonlar, onlarin baktigi yeni kolonlar ve SATIR CIKARAN kolon almalar)
            if td["ad"] in gerek or (duzenleme.tur(td) == "ekle" and td.get("yalniz_eslesen")):
                kullan.insert(0, td)
                gerek.update(duzenleme.kullanilan(td))
    except (KeyError, TypeError) as e:  # (kayitli tanim eksik / bozuk: ham hata yerine nedeni ve ne yapilacagi)
        raise AdimHatasi("«%s» tablosunun hazırlık adımlarından biri eksik tanımlı (%s): tabloyu Kaynak Tablolar'da açıp adımı düzeltin ya da silin."
                         % (ks.gorunen_ad(ad), e.__class__.__name__))
    t = (veri.get("tablo") or {}).get(ad) or {}
    fiz = [k for k in _sirali(list(t.get("kolonlar") or []) + sorted(gerek)) if k in gerek and k not in yeni]
    df = _taban_oku(ad, fiz, limit)
    kayit(ad, df)
    bellek = {}

    def digerler(oteki):
        if oteki not in bellek:
            al = _sirali([x for td in kullan if duzenleme.tur(td) == "ekle" and td["tablo"] == oteki for x in [sag for _sol, sag in td["anahtar"]] + [td["kolon"]]])
            # (oteki tablo yalniz eslesme + alinan kolonlarla, dar okunur: sinir bu yuzden daha genis; ilk satirlarla sinirli bir
            #  oteki tablo satirlarin cogunu «karsiligi yok» gosterirdi. Sinira takilirsa kapsam «tam degil» olur.)
            sinir = None if limit is None else max(limit, HAZIR_DIGER_SATIR)
            try:
                bellek[oteki] = _taban_oku(oteki, al, sinir)
            except Exception as e:  # pylint: disable=broad-except
                raise AdimHatasi("«%s» tablosunun başka tablodan aldığı kolonlar için «%s» tablosu okunamadı: %s"
                                 % (ks.gorunen_ad(ad), ks.gorunen_ad(oteki), re.sub(r"\s+", " ", str(e))[:200]))
            okunan.append({"ad": ks.gorunen_ad(oteki), "satir": int(len(bellek[oteki])), "tam": sinir is None or len(bellek[oteki]) < sinir})
        return bellek[oteki]
    try:
        df = duzenleme.pandas_uygula(df, kullan, digerler)
    except (RuntimeError, KeyError, TypeError, ValueError) as e:        # (or. oteki tabloda ayni anahtar icin birden cok satir)
        raise AdimHatasi("«%s» tablosunun hazırlık adımları uygulanamadı: %s" % (ks.gorunen_ad(ad), str(e) or e.__class__.__name__))
    for td in kullan:                   # (baska tablodan alinan kolon nesne tipinde gelir: sayi / tarih ise o tipe doner)
        if duzenleme.tur(td) == "ekle":
            df[td["ad"]] = df[td["ad"]].infer_objects()
    if filtre:
        df = df[on_filtre.pandas_maske(df, filtre)]
    return df[list(kolonlar)].reset_index(drop=True)


def _sirali(liste):
    cikti = []
    for k in liste:
        if k not in cikti:
            cikti.append(k)
    return cikti


def _duzelt_gereken(adim, kaynak_k, gereken):
    """Duzeltme adiminda kaynaktan okunacak kolonlar: istenen cikti kolonlari + islemlerin kullandiklari. Birebir
    ayni satirlar teke iniyorsa (anahtarsiz tekillestirme) BUTUN cikti kolonlari gerekir."""
    cikti = donusum.duzelt_cikti(adim, kaynak_k)
    t = adim.get("tekil")
    istenen = set(gereken)
    al = set(k for c, k in cikti if k is not None and ((t and not t.get("anahtar")) or c in istenen))
    al.update(k["kolon"] for k in adim.get("suz") or [])
    for y in adim.get("turet") or []:           # istenen (ya da birebir tekillestirmede butun) yeni kolonlarin kaynak kolonlari
        if y["ad"] in istenen or (t and not t.get("anahtar")):
            al.update(donusum.turet_kullanilan(y))
    if t:
        al.update(t.get("anahtar") or [])
        if t.get("sirala"):
            al.add(t["sirala"])
    return [k for k in kaynak_k if k in al]


def _df(veri, ref, gereken, limit, okunan):
    """Kaynagin ciktisi, yalniz `gereken` kolonlarla (pandas). okunan: [{"ad", "satir", "tam"}] (her okunan tablo)."""
    if ref["tur"] == "tablo":
        return _hazir_oku(veri, ref["ad"], list(gereken), limit, okunan)
    adim = _adim(veri, ref["id"])
    tip = _tip(adim)
    if tip == "birlestir":
        istenen = set(gereken)
        kolonlar = [c for c in cikti_kolonlari(veri, adim) if c[0] in istenen]
        sol, sag = _adim_girdileri(veri, adim, kolonlar, limit, okunan)
        return birlestir_pandas(sol, sag, adim, kolonlar)[list(gereken)]
    kaynak_k = ref_kolonlari(veri, adim["kaynak"], _sira(veri, adim["id"]))
    if tip == "duzelt":
        al = _duzelt_gereken(adim, kaynak_k, gereken)
        return donusum.duzelt_pandas(_df(veri, adim["kaynak"], al, limit, okunan), adim, al)[list(gereken)]
    return donusum.ozetle_pandas(_df(veri, adim["kaynak"], donusum.ozetle_kullanilan(adim), limit, okunan), adim)[list(gereken)]


def _adim_girdileri(veri, adim, kolonlar, limit, okunan):
    if adim["tur"] == "altalta":
        # (yalniz istenen cikti kolonlari; hicbiri istenmiyorsa satir saymak icin ilk eslesme)
        es = dict((a, b) for a, b in adim["anahtar"])
        e = adim.get("etiket")
        adlar = [c for c, _t, _k in kolonlar]
        istenen = [c for c in adlar if c in es]
        sol_al = istenen + ([e["ad"]] if e and e["ad"] in adlar and _etiket_solda(veri, adim) else [])
        return (_df(veri, adim["sol"], _sirali(sol_al or [adim["anahtar"][0][0]]), limit, okunan),
                _df(veri, adim["sag"], _sirali([es[c] for c in istenen] or [adim["anahtar"][0][1]]), limit, okunan))
    sol_al = [k for _c, t, k in kolonlar if t == "L"] + [p[0] for p in adim["anahtar"]]
    sag_al = [k for _c, t, k in kolonlar if t == "R"] + [p[1] for p in adim["anahtar"]]
    return (_df(veri, adim["sol"], _sirali(sol_al), limit, okunan),
            _df(veri, adim["sag"], _sirali(sag_al), limit, okunan))


# ===========================================================================
# DENETIM VE ONIZLEME
# ===========================================================================
def denetle(veri, adim):
    """Adimin denetimi. Doner: olculer (adimin tipine gore) + "tip" + "kapsam" ({"tam", "motor", "okunan"})."""
    _yapi(veri, adim, _sira(veri, adim["id"]))
    yol, baglanti = motor(veri, adim)
    tip = _tip(adim)
    if yol == "sql":
        sonuc = denetle_sql(veri, adim, baglanti)
        sonuc.update({"tip": tip, "kapsam": {"tam": True, "motor": "veritabanı", "okunan": []}})
        return sonuc
    okunan = []
    cikti_kolon = len(cikti_kolonlari(veri, adim))
    if tip == "birlestir":
        # (alt alta eklemede BUTUN kolonlar okunur ve eklenir: tipi uyusmayan kolon denetimde gorunsun)
        kol = cikti_kolonlari(veri, adim) if adim.get("tur") == "altalta" else []
        sol, sag = _adim_girdileri(veri, adim, kol, DENETIM_SATIR, okunan)
        if kol:
            _altalta_pandas(sol, sag, adim, kol)
        sonuc = olc_pandas(sol, sag, adim, cikti_kolon)
    elif tip == "duzelt":
        kaynak_k = ref_kolonlari(veri, adim["kaynak"], _sira(veri, adim["id"]))
        al = _duzelt_gereken(adim, kaynak_k, [])
        if not al:                      # hicbir kolon gerekmiyorsa (yalniz kolon secimi): satir saymak icin bir kolon okunur
            al = kaynak_k[:1]
        sonuc = {}
        donusum.duzelt_pandas(_df(veri, adim["kaynak"], al, DENETIM_SATIR, okunan), adim, al, sonuc)
        sonuc["cikti_kolon"] = cikti_kolon
    else:
        sonuc = donusum.ozetle_olc_pandas(_df(veri, adim["kaynak"], donusum.ozetle_kullanilan(adim), DENETIM_SATIR, okunan), adim)
        sonuc["cikti_kolon"] = cikti_kolon
    sonuc.update({"tip": tip, "kapsam": {"tam": all(o["tam"] for o in okunan), "motor": "ilk satırlar", "okunan": okunan,
                                         "sinir": DENETIM_SATIR}})
    return sonuc


def _denetim_calistir(klasor, id_):
    anahtar = IS_ON_EK + id_
    ks._is_yaz(klasor, anahtar, "denetim", durum="calisiyor", bas=time.time(), bit=None, hata="")
    try:
        veri = ks._oku(klasor)
        adim = _adim(veri, id_)
        sonuc = dict(denetle(veri, adim), imza=imza(veri, adim), zaman=time.time())
        ks.iptal_denetle(klasor, anahtar, "denetim")           # (iptal edildi: denetimin sonucu kaydedilmez)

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
            df = _df(veri, {"tur": "adim", "id": id_}, [c[0] for c in cikti_kolonlari(veri, adim)], ONIZLEME_OKUMA, okunan)
            kapsam = {"tam": all(o["tam"] for o in okunan), "motor": "ilk satırlar", "okunan": okunan,
                      "sinir": ONIZLEME_OKUMA}
    except AdimHatasi:
        raise
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("«%s» adımının ilk satırları getirilemedi: %s" % (adim["ad"], re.sub(r"\s+", " ", str(e))[:200]))
    return dict(ks._onizleme_kur(df), kapsam=kapsam)


def hedef_tanimli(veri):
    """Sayfadaki tablolardan birinde HEDEF kolonu belirtilmis mi (rol)."""
    return any(ks.roller(t)["hedef"]["kolonlar"] for t in (veri.get("tablo") or {}).values() if isinstance(t, dict))


def ozellik_listesi(durum, id_):
    """Ozetleme adiminin urettigi degiskenler: adi, (kodla yazilmis) aciklamasi, dayandigi butun kolonlar, SQL ifadesi
    (Oracle), yardimci kolonlarin anlami, kisaltilmamis adi. {"id", "imza", "liste"}."""
    veri = ks._oku(ks._klasor(durum))
    adim = _adim(veri, id_)
    if _tip(adim) != "ozetle":
        raise AdimHatasi("Değişken listesi yalnız özetleme adımında vardır.")
    return {"id": id_, "imza": imza(veri, adim), "liste": donusum.ozellik_bilgisi(adim)}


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
def _kolon_bilgisi(veri, ref, kolonlar):
    """{kolon: {"koken": [tablo, kolon], "tur", "bicim", "kategorik"}}: kolonun geldigi tablo kolonu ve onun kolon
    ozetinden turu (sayısal / metin / tarih), tarih bicimi ve kategorik olup olmadigi. Uretilmis degiskende yok."""
    from fe_agent import iskelet
    bilgi = {}
    for k in kolonlar:
        kk = koken(veri, ref, k)
        if not kk:
            continue
        o = ((((veri.get("tablo") or {}).get(kk[0]) or {}).get("ozet") or {}).get("kolon") or {}).get(kk[1]) or {}
        bilgi[k] = {"koken": [kk[0], kk[1]], "tur": o.get("kaynak_tur") or o.get("tur") or "",
                    "bicim": iskelet.bicim_bul(o) if o else "", "kategorik": o.get("tur") == "kategorik"}
    return bilgi


def kaynaklar(veri):
    """Kaynak olarak secilebilecekler ve kolonlari: [{"ref", "ad", "kolonlar", "bilgi"}] (tablolar, sonra adimlar)."""
    cikti = []
    for ad in ks.calisilan_tablolar(veri):
        kolonlar = list(((veri.get("tablo") or {}).get(ad) or {}).get("kolonlar") or [])
        ref = {"tur": "tablo", "ad": ad}
        cikti.append({"ref": ref, "ad": ks.gorunen_ad(ad), "kolonlar": kolonlar, "bilgi": _kolon_bilgisi(veri, ref, kolonlar)})
    bellek = {}
    for a in _adimlar(veri):
        try:
            kolonlar = [c[0] for c in cikti_kolonlari(veri, a, bellek)]
        except AdimHatasi:
            kolonlar = []
        ref = {"tur": "adim", "id": a["id"]}
        cikti.append({"ref": ref, "ad": a["ad"], "kolonlar": kolonlar, "bilgi": _kolon_bilgisi(veri, ref, kolonlar)})
    return cikti


def sonuc_ref(veri):
    """Baz tablonun kaynagi: (ref, neden). Adim varsa ciktisi baska adimda kullanilmayan TEK adim; adim yoksa
    sayfadaki TEK tablo. Belirlenemiyorsa ref None ve nedeni."""
    adimlar = _adimlar(veri)
    if not adimlar:
        tablolar_ = ks.calisilan_tablolar(veri)
        if len(tablolar_) == 1:
            return {"tur": "tablo", "ad": tablolar_[0]}, ""
        return None, ("Önce tablo ekleyin." if not tablolar_ else
                      "Birden çok tablo var; bunları adımlarla tek veriye indirin (birleştirme, düzeltme ya da özetleme adımı).")
    kullanilan = set(g["id"] for a in adimlar for g in _girdiler(a) if g["tur"] == "adim")
    sonuclar = [a for a in adimlar if a["id"] not in kullanilan]
    if len(sonuclar) != 1:
        return None, "Çıktısı başka adımda kullanılmayan %d adım var (%s); tek veri için bunları bir adımda daha birleştirin." % (
            len(sonuclar), ", ".join(a["ad"] for a in sonuclar))
    try:
        _yapi(veri, sonuclar[0], _sira(veri, sonuclar[0]["id"]))
        cikti_kolonlari(veri, sonuclar[0])
    except AdimHatasi as e:
        return None, "«%s» adımı bu haliyle kurulamıyor: %s" % (sonuclar[0]["ad"], e)
    return {"tur": "adim", "id": sonuclar[0]["id"]}, ""


def alan(klasor, veri):
    """Birlestirme sekmesinin adimlar bolumu icin: {"adimlar", "sonuclar", "kullanilmayan", "turler", "tipler", ...}."""
    adimlar, kullanilan_adim, kullanilan_tablo = [], set(), set()
    denetimler = veri.get("adim_denetim") or {}
    bellek = {}
    hedef_var = hedef_tanimli(veri)
    for i, a in enumerate(_adimlar(veri)):
        sorun, cikti_kolon, yol, tip = "", 0, "", _tip(a)
        try:
            _yapi(veri, a, i)
            cikti_kolon = len(cikti_kolonlari(veri, a, bellek))
            yol = "veritabanı" if motor(veri, a)[0] == "sql" else "ilk satırlar"
        except AdimHatasi as e:
            sorun = str(e)
        girdiler = _girdiler(a)
        for ref in girdiler:
            (kullanilan_adim if ref["tur"] == "adim" else kullanilan_tablo).add(ref.get("id") or ref.get("ad"))
        denetim = denetimler.get(a["id"])
        if denetim:
            denetim = dict(denetim, guncel=not sorun and denetim.get("imza") == imza(veri, a))
        kayit = dict(a, tip=tip, girdi_adlari=[ref_adi(veri, g) for g in girdiler], sorun=sorun, cikti_kolon=cikti_kolon,
                     motor=yol, denetim=denetim, **{"is": ks._is_durumu(klasor, IS_ON_EK + a["id"], "denetim")})
        if tip == "birlestir":
            kayit.update({"sol_ad": ref_adi(veri, a["sol"]), "sag_ad": ref_adi(veri, a["sag"]), "kolonlar": a.get("kolonlar")})
        elif tip == "ozetle":
            # uretilen degiskenlerin SAYISI her cevapta gider; LISTESI (ad, aciklama, dayandigi kolonlar, SQL) binlerce
            # satir olabilir: yalniz istenince gider (ozellik_listesi; arayuz "ozellik_imza" degisince yeniden ister)
            kayit["ozellik_sayisi"] = donusum.ozellik_sayisi(a)
            kayit["ozellik_imza"] = imza(veri, a)
            # HEDEF SIZINTISI riski: dayanak her satirin kendi referans tarihi degil (tek sabit tarih ya da kimligin son
            # islem gunu) ve sayfada hedef kolonu tanimli -> hedefin gozlendigi tarihten sonraki islemler de sayilabilir
            rt = ((a.get("zaman") or {}).get("referans") or {}).get("tur")
            kayit["referans_uyari"] = rt if rt in ("sabit", "son_olay") and hedef_var else ""
        adimlar.append(kayit)
    ref, neden = sonuc_ref(veri)
    return {"adimlar": adimlar,
            # SONUC: ciktisini baska adimin kullanmadigi adim(lar). Tek veri icin bir tane olmali.
            "sonuclar": [a["id"] for a in adimlar if a["id"] not in kullanilan_adim],
            "kullanilmayan": [ks.gorunen_ad(t) for t in ks.calisilan_tablolar(veri) if t not in kullanilan_tablo],
            "turler": TURLER, "tipler": TIPLER, "ek": EK, "islemler": donusum.ISLEMLER, "islevler": donusum.ISLEV_ADI,
            "bicimler": donusum.BICIMLER, "deger_tipleri": list(donusum.DEGER_TIPLERI),
            "ozellik_en_cok": donusum.OZELLIK_EN_COK,
            # GENIS TARIF (ozetleme): formun bildigi sabitler
            "tarif": degisken_uretim.alan_bilgisi(),
            # BAZ TABLO: hangi kaynaktan kurulacagi (ref) ya da neden kurulamadigi
            "baz": {"ref": ref, "ad": ref_adi(veri, ref) if ref else "", "neden": neden},
            "calisan": any((a["is"] or {}).get("durum") == "calisiyor" for a in adimlar)}
