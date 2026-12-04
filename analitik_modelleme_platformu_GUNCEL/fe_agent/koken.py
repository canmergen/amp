# -*- coding: utf-8 -*-
"""fe_agent/koken.py - «Kaynak Tablolar» sayfasi: TABLONUN KOKENI.

EKRANDA (guncel durum)
  Ekranda yalniz KAYNAK BILGISI alinir: kaynak sozluk, yapistirilan degisken
  aciklamalari ve genel aciklama. Kod alani ve koddan koken cikarimi ekrandan
  KALDIRILDI (kullanici istegi); asagidaki kod / esleme islevleri calisir
  durumdadir ama ekrandan cagrilmaz.

NE ICIN
  Sayfadaki tablo cogu zaman baska tablolardan URETILMISTIR (X -> Y -> Z -> A)
  ve sozlugu yalniz en bastaki tablonun (X) vardir. Kullanici tabloyu ureten
  KODLARI (SQL, Spark SQL, PySpark; uretim sirasiyla) ve en bastaki tablonun
  SOZLUGUNU verir. Buradan:

    1) dil modeli KODDAN her kolonun kokenini cikarir: hangi kaynak
       kolon(lar)dan, hangi islemle uretildi (llm.koken_cikar);
    2) kaynak kolonlarin kaynak sozlukteki tanimi KODLA bulunur (ad eslesmesi;
       dil modeli sozluk metni uretmez);
    3) kolon aciklamasi yazilirken koken ve kaynak tanim dil modeline gider
       (kaynak_sayfa._profil_zenginlestir -> llm._profil_satiri, KOKEN kurali).

KAYNAK DEGISKENLERIN ACIKLAMALARI iki yoldan verilir (ikisi birlikte de olur):
  - SOZLUK: bir veri seti ya da klasordeki dosya (kaydet: sozluk);
  - YAPISTIRILAN METIN: her satirda bir degisken, «AD: aciklama» (ayrac olarak
    sekme, iki nokta, esittir, noktali virgul, dikey cizgi ya da tire; Excel'den
    kopyalanan satirlar da okunur). tanim_ayristir KODLA ayristirir; okunamayan
    satir sayisi ekranda yazar. Ayni degisken ikisinde de varsa yapistirilan
    metin gecerlidir.
  GENEL ACIKLAMA: kaynak veriler ve tablonun nasil uretildigi hakkinda serbest
  metin; dil modeline kesin bilgi olarak gider (koken cikarimi, tablo ve kolon
  aciklamalari).
  Kod verilmemisse de calisir: tablonun bir kolonuyla AYNI ADLI kaynak
  degiskenin aciklamasi o kolonun aciklamasi yazilirken dil modeline gider.

DENETIM (dil modelinin yazdigi oldugu gibi kabul edilmez)
  - kaynak kolon adi KODLARDA geciyorsa (ya da kolonun kendi adiysa) kalir;
    gecmeyen ad atilir (uydurma ad eslemeye girmez);
  - islem metnindeki sayilar kodlarda (ya da kolon adinda) gecmiyorsa islem
    metni atilir (dil modeli sayi uretmez);
  - kullanicinin ELLE duzelttigi esleme kesindir, dil modeli degistirmez.

KAYIT: taslakta tablo kaydinin "koken" alani:
  {"kodlar": [{"ad", "kod"}], "sozluk", "sozluk_bilgi", "sozluk_metin":
   {KAYNAK KOLON (buyuk harf): tanim}, "tanim_metni" (yapistirilan), "tanimlar":
   {AD: tanim} (ayristirilmis), "tanim_okunamayan", "genel", "imza", "esleme":
   {kolon: {"kaynak":
   [..], "tablo", "islem", "izlendi", "elle"}}, "esleme_imza"}
  Kodlar degisirse (imza) eski esleme «guncel degil»
  sayilir ve aciklamalara GITMEZ (elle yazilanlar haric). Tablo hafizasinda
  da saklanir (kaynak_sayfa.hafiza_esle): ayni tablo baska bir calismaya
  eklenince geri gelir.
"""

import hashlib
import json
import re
import threading
import time

from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

KOD_EN_COK = 8               # zincirdeki en cok kod
KOD_EN_UZUN = 30000          # tek kodun en cok karakteri
TOPLAM_EN_UZUN = 60000       # butun kodlarin toplam karakteri (dil modelinin girdi siniri)
KOD_AD_EN_UZUN = 80
PARCA = 30                   # bir dil modeli cagrisinda kokeni sorulan kolon
ISLEM_EN_UZUN = 300
KAYNAK_EN_COK = 12
SOZLUK_METIN_EN_COK = 5000
TANIM_METNI_EN_UZUN = 80000  # yapistirilan degisken aciklamalarinin en cok karakteri
TANIM_EN_UZUN = 600          # bir degiskenin aciklamasinin en cok karakteri
GENEL_EN_UZUN = 8000         # genel aciklamanin en cok karakteri
GENEL_ISTEM_EN_UZUN = 3000   # genel aciklamanin kolon aciklamasi istemine giden bolumu
_AYRACLAR = ("\t", "|", ";", ":", "=", " - ", " – ", " — ")
_AD = re.compile(r"[A-Za-z_ÇĞİÖŞÜçğıöşü][A-Za-z0-9_ÇĞİÖŞÜçğıöşü]*")


def _buyuk(ad):
    return str(ad).strip().upper()


def kod_adlari(kodlar):
    """Kodlarda gecen butun adlar (buyuk harf): kaynak kolon adlari bunlardan biri olmalidir."""
    adlar = set()
    for k in kodlar or []:
        adlar.update(_buyuk(a) for a in _AD.findall(str(k.get("kod") or "")))
    return adlar


def imza(kodlar, sozluk=""):
    """Kodlarin imzasi (esleme KODDAN cikar: yalniz kodlar degisince «guncel degil» olur; sozluk / aciklama degisince olmaz)."""
    ham = json.dumps([[k.get("ad"), k.get("kod")] for k in kodlar or []], ensure_ascii=False)
    return hashlib.sha1(ham.encode("utf-8")).hexdigest()[:16]


def tanim_ayristir(metin):
    """Yapistirilan degisken aciklamalari -> ({AD (buyuk harf): aciklama}, okunamayan satir sayisi). Her satirda bir
    degisken: «AD <ayrac> aciklama». Ayrac: sekme, dikey cizgi, noktali virgul, iki nokta, esittir ya da tire. Excel'den
    kopyalanan cok hucreli satirda (AD, tip, aciklama ...) aciklama EN UZUN hucredir. AD bir kolon adi gibi olmali
    (harf / rakam / alt cizgi); baslik satiri ve duz yazi «okunamayan» sayilir."""
    tanimlar, okunamayan = {}, 0
    for satir in str(metin or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        satir = satir.strip()
        if not satir:
            continue
        ad, tanim = None, ""
        for ayrac in _AYRACLAR:
            if ayrac in satir:
                parca = [x.strip().strip("`\"'") for x in satir.split(ayrac)]
                if _AD.fullmatch(parca[0] or ""):
                    kalan = [x for x in parca[1:] if x]
                    # iki parcali ayracta (iki nokta gibi) aciklamanin icindeki ayrac da metne aittir
                    tanim = max(kalan, key=len) if ayrac in ("\t", "|", ";") and len(kalan) > 1 else satir.split(ayrac, 1)[1].strip()
                    ad = parca[0]
                    break
        if ad is None:
            m = re.match(r"^[`\"']?(%s)[`\"']?\s{2,}(\S.*)$" % _AD.pattern, satir)
            if m:
                ad, tanim = m.group(1), m.group(2)
        tanim = re.sub(r"\s+", " ", tanim or "").strip()[:TANIM_EN_UZUN]
        if ad is None or not tanim:
            okunamayan += 1
            continue
        tanimlar.setdefault(_buyuk(ad), tanim)
        if len(tanimlar) >= SOZLUK_METIN_EN_COK:
            break
    return tanimlar, okunamayan


def _tanimlar(kk):
    """Kaynak degisken aciklamalari: sozlukten gelenler + yapistirilanlar (yapistirilan gecerlidir)."""
    return dict(kk.get("sozluk_metin") or {}, **(kk.get("tanimlar") or {}))


def _kodlar_dogrula(ham):
    if not isinstance(ham, list):
        raise AdimHatasi("Kodlar okunamadı.")
    kodlar = []
    for i, k in enumerate(ham):
        kod = str((k or {}).get("kod") or "").replace("\r\n", "\n").strip() if isinstance(k, dict) else ""
        if not kod:
            continue
        if len(kod) > KOD_EN_UZUN:
            raise AdimHatasi("%d. kod %d karakter; bir kod en çok %d karakter olabilir. Kolonları üreten bölümü bırakıp "
                             "gerisini çıkarın." % (i + 1, len(kod), KOD_EN_UZUN))
        ad = re.sub(r"\s+", " ", str(k.get("ad") or "")).strip()[:KOD_AD_EN_UZUN] or "Kod %d" % (len(kodlar) + 1)
        kodlar.append({"ad": ad, "kod": kod})
    if len(kodlar) > KOD_EN_COK:
        raise AdimHatasi("En çok %d kod yazılabilir." % KOD_EN_COK)
    toplam = sum(len(k["kod"]) for k in kodlar)
    if toplam > TOPLAM_EN_UZUN:
        raise AdimHatasi("Kodların toplamı %d karakter; en çok %d karakter olabilir (dil modelinin girdi sınırı). "
                         "Kolonları üreten bölümleri bırakıp gerisini çıkarın." % (toplam, TOPLAM_EN_UZUN))
    return kodlar


def kaydet(durum, tablo, kodlar, sozluk="", aciklama_sutunu=None, tanim_metni="", genel=""):
    """Tabloyu ureten kodlari (uretim sirasiyla), kaynak degiskenlerin aciklamalarini (sozluk ve / ya da yapistirilan
    metin) ve genel aciklamayi kaydeder. Sozlukten yalniz kodlarda ya da tablonun kolonlarinda ADI GECEN kolonlarin
    tanimi alinir. Kodlar degistiyse eski esleme «guncel degil» olur. Doner: aciklamasi bulunan kaynak degisken sayisi."""
    klasor = ks._klasor(durum)
    if kodlar is None:          # (ekranda kod alani yok: kayitli kodlar varsa korunur)
        kodlar = list((ks._tablo(ks._oku(klasor), tablo).get("koken") or {}).get("kodlar") or [])
    kodlar = _kodlar_dogrula(kodlar)
    sozluk = str(sozluk or "").strip()
    tanim_metni = str(tanim_metni or "").replace("\r\n", "\n").strip()
    genel = str(genel or "").replace("\r\n", "\n").strip()
    if len(tanim_metni) > TANIM_METNI_EN_UZUN:
        raise AdimHatasi("Değişken açıklamaları %d karakter; en çok %d karakter olabilir." % (len(tanim_metni), TANIM_METNI_EN_UZUN))
    if len(genel) > GENEL_EN_UZUN:
        raise AdimHatasi("Genel açıklama %d karakter; en çok %d karakter olabilir." % (len(genel), GENEL_EN_UZUN))
    tanimlar, okunamayan = tanim_ayristir(tanim_metni)
    if tanim_metni and not tanimlar:
        raise AdimHatasi("Değişken açıklamalarından hiçbir satır okunamadı. Her satıra bir değişken yazın: «AD: açıklama» "
                         "(ayraç olarak sekme, iki nokta, eşittir, noktalı virgül ya da tire).")
    t = ks._tablo(ks._oku(klasor), tablo)
    if not kodlar and not sozluk and not tanimlar and not genel:
        raise AdimHatasi("En az bir değişken açıklaması ya da genel açıklama yazın ya da kaynak sözlüğü seçin.")
    harita, bilgi = {}, None
    if sozluk:
        hedef = sorted(kod_adlari(kodlar) | set(_buyuk(k) for k in t["kolonlar"]))
        try:
            sozluk, harita, bilgi = ks._sozluk_oku(sozluk, hedef, aciklama_sutunu)
        except AdimHatasi as e:
            raise AdimHatasi("Kaynak sözlük: %s (Bu sözlükte, kodlarda ya da tabloda geçen kolon adları aranır.)" % e)
        harita = dict(sorted(harita.items())[:SOZLUK_METIN_EN_COK])

    def islev(veri):
        t2 = ks._tablo(veri, tablo)
        eski = t2.get("koken") or {}
        t2["koken"] = {"kodlar": kodlar, "sozluk": sozluk, "sozluk_bilgi": bilgi, "sozluk_metin": harita,
                       "tanim_metni": tanim_metni, "tanimlar": tanimlar, "tanim_okunamayan": okunamayan, "genel": genel,
                       "imza": imza(kodlar), "esleme": dict(eski.get("esleme") or {}),
                       "esleme_imza": eski.get("esleme_imza") or ""}
    ks._guncelle(klasor, islev)
    return len(dict(harita, **tanimlar))


def oku(durum, tablo):
    """Kodlarin TAMAMI (duzenleme kutusu icin; sayfanin genel cevabinda tasinmaz)."""
    kk = ks._tablo(ks._oku(ks._klasor(durum)), tablo).get("koken") or {}
    return {"kodlar": [dict(k) for k in kk.get("kodlar") or []], "sozluk": kk.get("sozluk") or "",
            "sozluk_gorunen": ks.sozluk_gorunen(kk.get("sozluk")), "tanim_metni": kk.get("tanim_metni") or "", "genel": kk.get("genel") or ""}


def sil(durum, tablo):
    def islev(veri):
        ks._tablo(veri, tablo).pop("koken", None)
    ks._guncelle(ks._klasor(durum), islev)


def _kayit(kolon, ham, adlar, kod_metni):
    """Dil modelinin bir kolon icin yazdigi -> DENETLENMIS esleme kaydi."""
    kaynak = []
    for a in (ham.get("kaynak") or [])[:40]:
        ad = str(a).strip().strip("`\"'[] ").split(".")[-1].strip("`\"'[] ")
        if ad and (_buyuk(ad) in adlar or _buyuk(ad) == _buyuk(kolon)) and _buyuk(ad) not in [_buyuk(x) for x in kaynak]:
            kaynak.append(ad)
    kaynak = kaynak[:KAYNAK_EN_COK]
    islem = re.sub(r"\s+", " ", str(ham.get("islem") or "")).strip()[:ISLEM_EN_UZUN]
    if islem and ks._dayanaksiz_sayilar(islem, kod_metni + " " + str(kolon)):
        islem = ""              # kodda olmayan sayi yazilmis: islem metni kabul edilmez
    tablo = str(ham.get("tablo") or "").strip().strip("`\"'")[:120]
    if tablo and not all(_buyuk(p) in adlar for p in _AD.findall(tablo)):
        tablo = ""
    izlendi = bool(ham.get("izlendi", True)) and bool(kaynak or islem)
    return {"kaynak": kaynak if izlendi else [], "tablo": tablo if izlendi else "", "islem": islem if izlendi else "",
            "izlendi": izlendi, "elle": False}


def duzelt(durum, tablo, kolon, kaynak, islem):
    """Kullanici bir kolonun kokenini ELLE yazar / duzeltir (kesin; dil modeli degistirmez). kaynak: ad listesi ya da
    virgulle ayrilmis metin. Ikisi de bossa kolonun esleme kaydi silinir."""
    if isinstance(kaynak, str):
        kaynak = [x for x in re.split(r"[,;\n]+", kaynak)]
    kaynak = [re.sub(r"\s+", "", str(x))[:120] for x in (kaynak or []) if str(x).strip()][:KAYNAK_EN_COK]
    islem = re.sub(r"\s+", " ", str(islem or "")).strip()[:ISLEM_EN_UZUN]

    def islev(veri):
        t = ks._tablo(veri, tablo)
        if kolon not in t["kolonlar"]:
            raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (ks.gorunen_ad(tablo), kolon))
        kk = t.setdefault("koken", {"kodlar": [], "sozluk": "", "sozluk_bilgi": None, "sozluk_metin": {}, "imza": imza([], ""),
                                    "esleme": {}, "esleme_imza": ""})
        if kaynak or islem:
            kk.setdefault("esleme", {})[kolon] = {"kaynak": kaynak, "tablo": "", "islem": islem, "izlendi": True, "elle": True}
        else:
            (kk.get("esleme") or {}).pop(kolon, None)
    ks._guncelle(ks._klasor(durum), islev)


def _calistir(klasor, tablo):
    """Dil modeli KODDAN kolonlarin kokenini cikarir (PARCA'lik gruplarla); her grup bitince esleme yazilir. Elle
    yazilmis eslemelere dokunulmaz."""
    ks._is_yaz(klasor, tablo, "koken", durum="calisiyor", bas=time.time(), bit=None, hata="", asama="", yazilan=0)
    try:
        from fe_agent import llm as llm_mod
        t = ks._tablo(ks._oku(klasor), tablo)
        kk = t.get("koken") or {}
        kodlar = kk.get("kodlar") or []
        if not kodlar:
            raise AdimHatasi("Önce tabloyu üreten kodu yazıp kaydedin.")
        simdiki_imza = kk.get("imza") or imza(kodlar)
        hedef = [k for k in t["kolonlar"] if not ((kk.get("esleme") or {}).get(k) or {}).get("elle")]
        adlar, kod_metni = kod_adlari(kodlar), "\n".join(k["kod"] for k in kodlar)
        hatalar, yazilan = [], 0
        for b in range(0, len(hedef), PARCA):
            parca = hedef[b:b + PARCA]
            ks._is_yaz(klasor, tablo, "koken", asama="%d / %d kolon" % (b, len(hedef)))
            sonuc, hata = llm_mod.koken_cikar(kodlar, parca, genel=kk.get("genel") or "")
            if sonuc is None:
                hatalar.append(str(hata))
                continue
            gelen = {_buyuk(k): v for k, v in sonuc.items()}
            kayitlar = {k: _kayit(k, gelen.get(_buyuk(k)) or {"izlendi": False}, adlar, kod_metni) for k in parca}

            def islev(veri, kayitlar=kayitlar, ilk=(b == 0)):
                t2 = (veri.get("tablo") or {}).get(tablo)
                kk2 = (t2 or {}).get("koken")
                if not kk2 or (kk2.get("imza") or "") != simdiki_imza:
                    return -1           # is surerken kodlar degisti / koken silindi: bu sonuc yazilmaz
                es = kk2.setdefault("esleme", {})
                if ilk:                 # yeni cikarim: eski (elle olmayan) eslemeler kalkar
                    for k in [k for k, v in es.items() if not (v or {}).get("elle")]:
                        es.pop(k)
                n = 0
                for k, v in kayitlar.items():
                    if k in t2["kolonlar"] and not (es.get(k) or {}).get("elle"):
                        es[k] = v
                        n += 1
                kk2["esleme_imza"] = simdiki_imza
                return n
            n = ks._guncelle(klasor, islev)
            if n < 0:
                raise AdimHatasi("Köken çıkarılırken kodlar değişti; yeniden başlatın.")
            yazilan += n
            ks._is_yaz(klasor, tablo, "koken", yazilan=yazilan)
        if hatalar and not yazilan:
            ks._is_yaz(klasor, tablo, "koken", durum="hata", bit=time.time(), asama="", hata=hatalar[0][:400])
        else:
            ks._is_yaz(klasor, tablo, "koken", durum="bitti", bit=time.time(), asama="", yazilan=yazilan,
                       hata=("Bazı kolonların kökeni çıkarılamadı: %s" % hatalar[0][:300]) if hatalar else "")
    except Exception as e:      # pylint: disable=broad-except
        if not isinstance(e, AdimHatasi):
            import traceback
            print("01.1 köken çıkarılamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        ks._is_yaz(klasor, tablo, "koken", durum="hata", bit=time.time(), asama="", hata=str(e)[:400] or e.__class__.__name__)


def baslat(durum, tablo, esli=False):
    """Kolonlarin kokenini dil modeline cikartir (arka planda)."""
    klasor = ks._klasor(durum)
    t = ks._tablo(ks._oku(klasor), tablo)
    if not ((t.get("koken") or {}).get("kodlar")):
        raise AdimHatasi("Önce tabloyu üreten kodu yazıp kaydedin.")
    with ks._KILIT:
        if (ks._ISLER.get((klasor, tablo, "koken")) or {}).get("durum") == "calisiyor":
            return
        ks._ISLER[(klasor, tablo, "koken")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    if esli:
        _calistir(klasor, tablo)
    else:
        threading.Thread(target=_calistir, args=(klasor, tablo), daemon=True).start()


def _gecerli(kk, e):
    """Esleme kaydi aciklamalara gidebilir mi: elle yazildiysa her zaman; degilse kodlar degismediyse."""
    return bool(e) and bool(e.get("izlendi")) and (bool(e.get("elle")) or (kk.get("esleme_imza") or "") == (kk.get("imza") or ""))


def alan(t):
    """Sayfanin genel cevabi icin tablonun koken ozeti (kodlarin kendisi tasinmaz); koken yoksa None."""
    kk = t.get("koken") or {}
    if not kk:
        return None
    kodlar, es = kk.get("kodlar") or [], kk.get("esleme") or {}
    kolonlar = t.get("kolonlar") or []
    kayitlar = [es[k] for k in kolonlar if k in es]
    return {"kod": len(kodlar), "kod_adlari": [k["ad"] for k in kodlar], "karakter": sum(len(k["kod"]) for k in kodlar),
            "sozluk": kk.get("sozluk") or "", "sozluk_gorunen": ks.sozluk_gorunen(kk.get("sozluk")),
            "sozluk_kolon": len(kk.get("sozluk_metin") or {}),
            # yapistirilan degisken aciklamalari (okunan / okunamayan satir) ve genel aciklama (var mi)
            "tanim": len(kk.get("tanimlar") or {}), "tanim_okunamayan": int(kk.get("tanim_okunamayan") or 0), "genel": bool(kk.get("genel")),
            # ayni_ad: kokeni cikarilmamis ama AYNI ADLI kaynak degiskenin aciklamasi bulunan kolon sayisi
            "ayni_ad": len([1 for k in kolonlar if not _gecerli(kk, es.get(k)) and _tanimlar(kk).get(_buyuk(k))]),
            "izlenen": len([1 for e in kayitlar if e.get("izlendi")]), "izlenemeyen": len([1 for e in kayitlar if not e.get("izlendi")]),
            "bekleyen": len([1 for k in kolonlar if k not in es]), "elle": len([1 for e in kayitlar if e.get("elle")]),
            "guncel": not any(not e.get("elle") for e in kayitlar) or (kk.get("esleme_imza") or "") == (kk.get("imza") or ""),
            "en_cok": {"kod": KOD_EN_COK, "kod_karakter": KOD_EN_UZUN, "toplam_karakter": TOPLAM_EN_UZUN,
                       "tanim_karakter": TANIM_METNI_EN_UZUN, "genel_karakter": GENEL_EN_UZUN}}


def _ayni_ad(kk, k):
    """Kokeni (gecerli) cikarilmamis kolonda AYNI ADLI kaynak degiskenin aciklamasi varsa o; yoksa ""."""
    return _tanimlar(kk).get(_buyuk(k)) or ""


def kolon(t, k):
    """Kolon listesinde gorunen koken kaydi: {"kaynak": [{"ad", "tanim"}], "tablo", "islem", "izlendi", "elle",
    "guncel", "ayni_ad"}; esleme de ayni adli kaynak aciklamasi da yoksa None. ayni_ad: koddan cikarilmis bir esleme
    yok; tablonun kolonuyla AYNI ADLI kaynak degiskenin aciklamasi gosterilir."""
    kk = t.get("koken") or {}
    e = (kk.get("esleme") or {}).get(k)
    sm = _tanimlar(kk)
    if not e:
        ayni = _ayni_ad(kk, k)
        return {"kaynak": [{"ad": k, "tanim": ayni}], "tablo": "", "islem": "", "izlendi": True, "elle": False, "guncel": True,
                "ayni_ad": True} if ayni else None
    return {"kaynak": [{"ad": a, "tanim": sm.get(_buyuk(a)) or ""} for a in e.get("kaynak") or []], "tablo": e.get("tablo") or "",
            "islem": e.get("islem") or "", "izlendi": bool(e.get("izlendi")), "elle": bool(e.get("elle")),
            "guncel": bool(e.get("elle")) or (kk.get("esleme_imza") or "") == (kk.get("imza") or ""), "ayni_ad": False}


def profil(t, k):
    """Dil modeline giden koken (kolon aciklamasi yazilirken): gecerli esleme varsa {"kaynak": [{"ad", "tanim"}],
    "tablo", "islem", "elle"}; yoksa AYNI ADLI kaynak degiskenin aciklamasi ({"ayni_ad": True}); o da yoksa None."""
    kk = t.get("koken") or {}
    e = (kk.get("esleme") or {}).get(k)
    sm = _tanimlar(kk)
    if not _gecerli(kk, e):
        ayni = _ayni_ad(kk, k)
        return {"kaynak": [{"ad": k, "tanim": ayni}], "tablo": "", "islem": "", "elle": False, "ayni_ad": True} if ayni else None
    return {"kaynak": [{"ad": a, "tanim": sm.get(_buyuk(a)) or ""} for a in e.get("kaynak") or []], "tablo": e.get("tablo") or "",
            "islem": e.get("islem") or "", "elle": bool(e.get("elle"))}


def genel(t, en_uzun=GENEL_ISTEM_EN_UZUN):
    """Kullanicinin yazdigi genel aciklama (kolon aciklamasi istemine giden bolumu)."""
    return str((t.get("koken") or {}).get("genel") or "")[:en_uzun]


def kod_metni(t, en_uzun):
    """Tablo aciklamasi yazilirken dil modeline giden kod metni (uretim sirasiyla; en_uzun karakterde kesilir)."""
    kk = t.get("koken") or {}
    kodlar = kk.get("kodlar") or []
    bas = ("### GENEL AÇIKLAMA (kullanıcı yazdı; kesin bilgi)\n%s\n\n" % kk["genel"]) if kk.get("genel") else ""
    return (bas + "\n\n".join("### KOD %d: %s\n%s" % (i + 1, k["ad"], k["kod"]) for i, k in enumerate(kodlar)))[:en_uzun]
