# -*- coding: utf-8 -*-
"""fe_agent/gosterge.py - GOSTERGE PANELI: kullanicinin kurdugu, kartlari SURUKLENIP BOYUTLANDIRILAN panolar.

NE
  Bir PANO bir tabloya baglidir ve KARTLARDAN olusur. Her kartin turu, (varsa) kolonu, genisligi (g: 1-4 sutun) ve
  yuksekligi (y: 1-3 satir) vardir; kartlarin SIRASI ekrandaki yeridir (kullanici surukleyip birakarak degistirir).
  Pano sifirdan (bos) ya da bir tablodan OTOMATIK (kalan kolonlarin her biri icin uygun kart) kurulur.

VERI NEREDEN
  Kartlarin sayilari tablonun KOLON OZETINDEN (kalici ozet hafizasi: kaynak_sayfa._ozet_hafiza_yolu) gelir: tablonun
  TAMAMINDAN, kodla hesaplanmis degerler (kategorik degerlerin sayimi, tarih kolonunun takvimi, bos orani, en kucuk /
  en buyuk; sayisal kolonun yuzdelikleri). Pano yeni bir hesap BASLATMAZ; ozet yoksa kart «ozet yok» der. Bir kolonun
  olculeri orneklemdense kartta "ornekten" isareti gelir. Dil modeli kullanilmaz; sayi uretilmez.

KART TURLERI (PALET: ekranin solundaki analiz listesi; karta surukleyip birakilir, sonra kolonu secilir)
  olcu    : sayi kutusu (satir, kolon sayisi; bir kolonun farkli deger sayisi, bos orani, ortalama, medyan, min, max)
  dagilim : cubuk grafik: kategorik kolonun degerleri (en cok DAGILIM_EN_COK deger; kalani «Diger»)
  pasta   : pasta grafik: kategorik kolonun degerlerinin payi (en cok PASTA_EN_COK dilim; kalani «Diger»)
  zaman   : sutun grafik: tarih kolonunun AY AY satir sayisi (takvimden)
  cizgi   : cizgi grafik: ayni veri, cizgiyle
  kutu    : kutu grafigi: sayisal kolonun dagilim ozeti (min, %1, %5, medyan, ortalama, %95, %99, maks)
  boslar  : kolonlarin bos oranlari (coktan aza)
  tablo   : kolon ozeti tablosu (kolon basina tur, farkli deger, bos orani, en kucuk, medyan, en buyuk)
  histogram, sacilim: PALETTE gorunur ama HENUZ CIZILEMEZ: kolon ozetinde aralik sayimlari ve iki kolonun birlikte
            dagilimi yok; tablonun tamaminda ayri bir sorgu gerekir (hazir=False; nedeni kartta yazar).
  Kolonu henuz secilmemis kart saklanir ("bekliyor"); kolonu kartin icinden secilir.

KAYIT: kalici klasorde /_gosterge_panelleri/dizin.json ve /_gosterge_panelleri/<id>.json.
"""
import json
import re
import time
import uuid

from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

KLASOR = "/_gosterge_panelleri"
DIZIN = KLASOR + "/dizin.json"
PANO_EN_COK = 100
KART_EN_COK = 60
AD_EN_UZUN = 60
G_EN_COK, Y_EN_COK = 4, 3
DAGILIM_EN_COK = 12
BOSLAR_EN_COK = 20
OTOMATIK_EN_COK = 12            # otomatik panoda bir turden en cok kart
DAGILIM_TURLERI, ZAMAN_TURLERI = ("dagilim", "pasta"), ("zaman", "cizgi")
PASTA_EN_COK = 6
TABLO_EN_COK = 200
TURLER = {"olcu": "Sayı Kutusu", "dagilim": "Çubuk Grafik", "pasta": "Pasta Grafik", "zaman": "Sütun Grafik", "cizgi": "Çizgi Grafik",
          "kutu": "Kutu Grafiği", "histogram": "Histogram", "sacilim": "Saçılım Grafiği", "boslar": "Boş Oranları", "tablo": "Kolon Özeti Tablosu"}
# PALET: [tur, ne gosterdigi, kolon ister mi, hazir mi]. hazir False: kolon ozetinde verisi yok (tam veri sorgusu gerekir).
PALET = (("olcu", "Tek sayı: satır, kolon, ortalama, medyan", True, True), ("dagilim", "Kategorik kolonun değerleri", True, True),
         ("pasta", "Kategorik kolonun değerlerinin payı", True, True), ("zaman", "Tarih kolonunda ay ay satır sayısı", True, True),
         ("cizgi", "Tarih kolonunda ay ay satır sayısı, çizgiyle", True, True), ("kutu", "Sayısal kolonun yüzdelikleri", True, True),
         ("histogram", "Sayısal kolonun aralıklara göre satır sayısı", True, False), ("sacilim", "İki sayısal kolonun birlikte dağılımı", True, False),
         ("boslar", "Kolonların boş oranları", False, True), ("tablo", "Bütün kolonların özet ölçüleri", False, True))
HAZIR_DEGIL = "Bu grafik için kolon özetinde veri yok: tablonun tamamında ayrı bir sorgu gerekir (henüz eklenmedi)."
OLCULER = {"satir": "Satır Sayısı", "kolon": "Kolon Sayısı", "tekil": "Farklı Değer Sayısı", "bos": "Boş Oranı", "ort": "Ortalama",
           "medyan": "Medyan", "min": "En Küçük", "max": "En Büyük"}
SAYISAL_OLCULER = ("ort", "medyan", "min", "max")
VARSAYILAN_BOYUT = {"olcu": (1, 1), "dagilim": (2, 2), "pasta": (2, 2), "zaman": (2, 2), "cizgi": (2, 2), "kutu": (2, 1), "histogram": (2, 2),
                    "sacilim": (2, 2), "boslar": (2, 2), "tablo": (4, 2)}
KUTU_ALANLARI = (("min", "En Küçük"), ("p1", "%1"), ("p5", "%5"), ("medyan", "Medyan"), ("ort", "Ortalama"), ("p95", "%95"), ("p99", "%99"),
                 ("max", "En Büyük"))


# ===========================================================================
# KAYIT
# ===========================================================================
def _yol(kimlik):
    if not re.match(r"^[a-f0-9]{8,32}$", str(kimlik or "")):
        raise AdimHatasi("Pano bulunamadı.")
    return "%s/%s.json" % (KLASOR, kimlik)


def _dizin():
    d = ks._hafiza_dosya_oku(DIZIN)
    return [x for x in d if isinstance(x, dict) and x.get("id")] if isinstance(d, list) else []


def liste():
    """Panolar (yeniden eskiye): [{"id", "ad", "tablo", "kart", "zaman"}]."""
    return sorted(_dizin(), key=lambda x: -(x.get("zaman") or 0))


def _oku(kimlik):
    p = ks._hafiza_dosya_oku(_yol(kimlik))
    if not isinstance(p, dict) or not p.get("id"):
        raise AdimHatasi("Pano bulunamadı; silinmiş olabilir.")
    return p


def _yaz(pano):
    pano["zaman"] = time.time()
    with ks._KILIT:
        dizin = [x for x in _dizin() if x["id"] != pano["id"]]
        if len(dizin) >= PANO_EN_COK:
            raise AdimHatasi("En çok %d pano saklanır; kullanmadığınız bir panoyu silin." % PANO_EN_COK)
        if not ks._hafiza_dosya_yaz(_yol(pano["id"]), json.dumps(pano, ensure_ascii=False, default=str)):
            raise AdimHatasi("Pano saklanamadı (hafıza klasörüne yazılamadı).")
        dizin.append({"id": pano["id"], "ad": pano["ad"], "tablo": ks.gorunen_ad(pano["tablo"]) if pano.get("tablo") else "",
                      "kart": len(pano.get("kartlar") or []), "zaman": pano["zaman"]})
        ks._hafiza_dosya_yaz(DIZIN, json.dumps(dizin, ensure_ascii=False))
    return pano


def sil(kimlik):
    with ks._KILIT:
        ks._hafiza_dosya_yaz(DIZIN, json.dumps([x for x in _dizin() if x["id"] != str(kimlik)], ensure_ascii=False))
        ks._hafiza_dosya_yaz(_yol(kimlik), "{}")


# ===========================================================================
# TABLONUN OZETI VE KOLONLARIN UYGUN KARTLARI
# ===========================================================================
def _ozet(tablo):
    """Tablonun kalici hafizadaki kolon ozeti (ham): {"ozet", "dagilim", "zaman", "kolonlar"}; yoksa None."""
    if not tablo:
        return None
    h = ks._hafiza_dosya_oku(ks._ozet_hafiza_yolu(tablo))
    return h if isinstance(h, dict) and isinstance(h.get("ozet"), dict) and isinstance(h["ozet"].get("kolon"), dict) else None


def _gizli(o):
    return bool((o or {}).get("kimlik")) or (o or {}).get("metin_turu") in ("kimlik", "kisisel")


def _uygun(kolon, o, h):
    """Kolona uygun kart turleri ve olculer: ([kart turleri], [olculer])."""
    turler, olculer = [], ["tekil", "bos"]
    if (o or {}).get("tur") == "kategorik" and not _gizli(o) and (h.get("dagilim") or {}).get(kolon):
        turler += list(DAGILIM_TURLERI)
    if ((h["ozet"].get("takvim_gun") or {}).get(kolon)):
        turler += list(ZAMAN_TURLERI)
    if (o or {}).get("tur") == "sayısal" and not _gizli(o) and o.get("max") is not None:
        turler += ["kutu", "histogram", "sacilim"]
        olculer += [x for x in SAYISAL_OLCULER if o.get(x) is not None]
    return turler, olculer


def kolon_bilgisi(h, kolonlar=None):
    """Panoda kullanilabilecek kolonlar: [{"ad", "tur", "kartlar", "olculer"}] (panonun kolon kisiti varsa yalniz onlar)."""
    if not h:
        return []
    izinli = set(kolonlar) if kolonlar else None
    cikti = []
    for k, o in h["ozet"]["kolon"].items():
        if izinli is not None and k not in izinli:
            continue
        turler, olculer = _uygun(k, o, h)
        cikti.append({"ad": k, "tur": (o or {}).get("tur") or "", "kartlar": turler, "olculer": olculer})
    return cikti


def otomatik_kartlar(h, kolonlar=None):
    """Tablodan OTOMATIK pano: satir ve kolon sayisi, tarih kolonlarinin aylik seyri, bos oranlari, kategorik kolonlarin
    dagilimi, sayisal kolonlarin dagilim ozeti (her turden en cok OTOMATIK_EN_COK)."""
    bilgi = kolon_bilgisi(h, kolonlar)
    kartlar = [{"tur": "olcu", "olcu": "satir"}, {"tur": "olcu", "olcu": "kolon"}]
    for tur in ("zaman", "boslar", "dagilim", "kutu"):
        if tur == "boslar":
            kartlar.append({"tur": "boslar"})
            continue
        kartlar += [{"tur": tur, "kolon": b["ad"]} for b in bilgi if tur in b["kartlar"]][:OTOMATIK_EN_COK]
    return kartlar[:KART_EN_COK - 1] + [{"tur": "tablo"}]        # (kolon ozeti tablosu en sonda)


def _kart_dogrula(k, bilgi, ozet_var):
    """Karti dogrular ve sadelestirir. Ozet yokken kolon turu sinanamaz (kart oldugu gibi saklanir)."""
    tur = str((k or {}).get("tur") or "")
    if tur not in TURLER:
        raise AdimHatasi("Kart türü geçersiz.")
    vg, vy = VARSAYILAN_BOYUT[tur]

    def tam(v, varsayilan, en_cok):
        try:
            return max(1, min(en_cok, int(v)))
        except (TypeError, ValueError):
            return varsayilan
    kart = {"id": str(k.get("id") or "")[:20] or uuid.uuid4().hex[:8], "tur": tur, "g": tam(k.get("g"), vg, G_EN_COK), "y": tam(k.get("y"), vy, Y_EN_COK)}
    kolon = str(k.get("kolon") or "")
    b = bilgi.get(kolon)
    if tur == "olcu":
        olcu = str(k.get("olcu") or "")
        if olcu not in OLCULER:
            raise AdimHatasi("Sayı kutusunun ölçüsü geçersiz.")
        kart["olcu"] = olcu
        if olcu not in ("satir", "kolon") and kolon:        # (kolon henuz secilmediyse kart «bekliyor» olarak saklanir)
            if ozet_var and (b is None or olcu not in b["olculer"]):
                raise AdimHatasi("«%s» kolonu için «%s» hesaplanamıyor." % (kolon, OLCULER[olcu]))
            kart["kolon"] = kolon
    elif tur not in ("boslar", "tablo") and kolon:
        if ozet_var and (b is None or tur not in b["kartlar"]):
            raise AdimHatasi("«%s» kolonu «%s» kartına uygun değil." % (kolon, TURLER[tur]))
        kart["kolon"] = kolon
        kolon2 = str(k.get("kolon2") or "")
        if tur == "sacilim" and kolon2:
            if ozet_var and (bilgi.get(kolon2) is None or tur not in bilgi[kolon2]["kartlar"] or kolon2 == kolon):
                raise AdimHatasi("«%s» kolonu saçılım grafiğinin ikinci kolonu olamaz." % kolon2)
            kart["kolon2"] = kolon2
    return kart


# ===========================================================================
# KART VERISI (sayilarin hepsi kolon ozetinden)
# ===========================================================================
def _sayi(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return int(f) if f == int(f) and abs(f) < 1e15 else f


def kart_verisi(kart, h, kolonlar=None):
    """Kartin cizilecek verisi; ozet / kolon yoksa {"sorun": neden}."""
    if not h:
        return {"sorun": "Bu tablonun kolon özeti henüz hesaplanmadı."}
    oz = h["ozet"]
    satir = int(oz.get("satir") or 0)
    izinli = [k for k in oz["kolon"] if not kolonlar or k in set(kolonlar)]
    tur, kolon = kart["tur"], kart.get("kolon") or ""
    kolonlu = tur not in ("boslar", "tablo") and not (tur == "olcu" and kart.get("olcu") in ("satir", "kolon"))
    if kolonlu and (not kolon or (tur == "sacilim" and not kart.get("kolon2"))):
        return {"bekliyor": True}                   # kolonu henuz secilmedi: kartin icinden secilir
    if tur in ("histogram", "sacilim"):
        return {"sorun": HAZIR_DEGIL}
    o = oz["kolon"].get(kolon) or {}
    if kolon and kolon not in oz["kolon"]:
        return {"sorun": "«%s» kolonunun özeti yok." % kolon}
    ornekten = bool(o.get("ornekten"))
    if tur == "olcu":
        olcu = kart["olcu"]
        deger = satir if olcu == "satir" else len(izinli) if olcu == "kolon" else o.get("tekil") if olcu == "tekil" else o.get(olcu)
        if deger is None:
            return {"sorun": "«%s» bu kolon için hesaplanmadı." % OLCULER[olcu]}
        return {"deger": _sayi(deger), "bicim": "oran" if olcu == "bos" else "sayi",
                "ornekten": ornekten and olcu in ("tekil", "ort", "medyan"), "yaklasik": bool(o.get("tekil_yaklasik")) and olcu == "tekil"}
    if tur in DAGILIM_TURLERI:
        dag = (h.get("dagilim") or {}).get(kolon)
        if not dag:
            return {"sorun": "«%s» kolonunun değerleri saklanmadı." % kolon}
        payda = int((oz.get("dagilim_payda") or {}).get(kolon) or satir) or 1
        en_cok = PASTA_EN_COK if tur == "pasta" else DAGILIM_EN_COK
        ilk = [[str(d), int(a), round(float(a) / payda, 6)] for d, a in dag[:en_cok]]
        kalan = sum(int(a) for _d, a in dag[en_cok:])
        dolu = sum(int(a) for _d, a in dag)
        return {"satirlar": ilk, "diger": [len(dag) - len(ilk), kalan, round(float(kalan) / payda, 6)] if kalan else None,
                "bos": [max(0, payda - dolu), round(float(max(0, payda - dolu)) / payda, 6)], "deger_sayisi": len(dag), "ornekten": ornekten}
    if tur in ZAMAN_TURLERI:
        gunler = (oz.get("takvim_gun") or {}).get(kolon)
        if not gunler:
            return {"sorun": "«%s» kolonunun takvimi yok." % kolon}
        aylar = {}
        for g, a in gunler:
            aylar[str(g)[:7]] = aylar.get(str(g)[:7], 0) + int(a)
        return {"aylar": [[ay, aylar[ay]] for ay in sorted(aylar)], "ilk": str(gunler[0][0])[:10], "son": str(gunler[-1][0])[:10]}
    if tur == "kutu":
        degerler = [[kod, ad, _sayi(o.get(kod))] for kod, ad in KUTU_ALANLARI if _sayi(o.get(kod)) is not None]
        if len(degerler) < 2:
            return {"sorun": "«%s» kolonunun dağılım ölçüleri hesaplanmadı." % kolon}
        return {"degerler": degerler, "ornekten": ornekten or bool(o.get("yuzdelik_ornekten"))}
    if tur == "tablo":
        # KOLON OZETI TABLOSU: kolon basina tur, farkli deger, bos orani, en kucuk, medyan, en buyuk (ozette olanlar)
        satirlar = []
        for k in izinli[:TABLO_EN_COK]:
            c = oz["kolon"][k] or {}
            gizli = _gizli(c)
            satirlar.append({"ad": k, "tur": c.get("tur") or "", "tekil": c.get("tekil"), "bos": c.get("bos"),
                             "min": None if gizli else c.get("min"), "medyan": None if gizli else c.get("medyan"),
                             "max": None if gizli else c.get("max"), "ornekten": bool(c.get("ornekten"))})
        return {"kolonlar": satirlar, "kolon_sayisi": len(izinli)}
    satirlar = sorted(([k, float(oz["kolon"][k].get("bos") or 0.0)] for k in izinli if oz["kolon"][k].get("bos") is not None), key=lambda x: (-x[1], x[0]))
    return {"satirlar": [[k, round(v, 6)] for k, v in satirlar[:BOSLAR_EN_COK]], "kolon_sayisi": len(satirlar)}


def kart_basligi(kart):
    if kart["tur"] == "olcu":
        return OLCULER[kart["olcu"]] + ((": " + kart["kolon"]) if kart.get("kolon") else "")
    if kart["tur"] == "sacilim" and kart.get("kolon") and kart.get("kolon2"):
        return "%s / %s" % (kart["kolon"], kart["kolon2"])
    return kart.get("kolon") or TURLER[kart["tur"]]


# ===========================================================================
# ISLEMLER
# ===========================================================================
def _ad(ad):
    ad = re.sub(r"\s+", " ", str(ad or "")).strip()
    if not ad or len(ad) > AD_EN_UZUN:
        raise AdimHatasi("Panonun adı 1-%d karakter olmalı." % AD_EN_UZUN)
    return ad


def _kartlari_kur(ham, h, kolonlar):
    bilgi = dict((b["ad"], b) for b in kolon_bilgisi(h, kolonlar))
    kartlar, gorulen = [], set()
    for k in (ham or [])[:KART_EN_COK]:
        kart = _kart_dogrula(k if isinstance(k, dict) else {}, bilgi, bool(h))
        while kart["id"] in gorulen:
            kart["id"] = uuid.uuid4().hex[:8]
        gorulen.add(kart["id"])
        kartlar.append(kart)
    return kartlar


def olustur(ad, tablo="", kolonlar=None, otomatik=False):
    """Yeni pano. tablo verilirse o tabloya baglanir; otomatik: tablonun (kalan) kolonlari icin kartlar hazir gelir.
    kolonlar: panonun kullanabilecegi kolonlar (tablonun konfigurasyonunda KALAN kolonlar; None = hepsi)."""
    tablo = str(tablo or "")
    h = _ozet(tablo)
    kolonlar = [str(k) for k in kolonlar] if kolonlar else None
    if otomatik and not h:
        raise AdimHatasi("Bu tablonun kolon özeti henüz hesaplanmadı; pano kolon özetinden kurulur. Önce kolon özetini hesaplayın.")
    pano = {"id": uuid.uuid4().hex[:12], "ad": _ad(ad), "tablo": tablo, "kolonlar": kolonlar,
            "kartlar": _kartlari_kur(otomatik_kartlar(h, kolonlar) if otomatik else [], h, kolonlar), "olusturma": time.time()}
    return _yaz(pano)["id"]


def kaydet(kimlik, ad=None, kartlar=None, tablo=None, kolonlar=None):
    """Panonun adini, tablosunu ve / veya kartlarini (sirasi ve boyutlariyla) kaydeder. Yalniz verilenler degisir."""
    pano = _oku(kimlik)
    if ad is not None:
        pano["ad"] = _ad(ad)
    if tablo is not None and str(tablo) != pano.get("tablo"):
        pano["tablo"], pano["kolonlar"], pano["kartlar"] = str(tablo), [str(k) for k in kolonlar] if kolonlar else None, []
    if kartlar is not None:
        pano["kartlar"] = _kartlari_kur(kartlar, _ozet(pano.get("tablo")), pano.get("kolonlar"))
    _yaz(pano)


def ac(kimlik):
    """Panonun cizilecek hali: {"pano": {"id", "ad", "tablo", "tablo_gorunen"}, "kartlar": [{..., "baslik", "tur_adi",
    "veri"}], "kolonlar": kullanilabilir kolonlar, "tablo": {"satir", "zaman", "ozet_var"}, "turler", "olculer"}."""
    pano = _oku(kimlik)
    h = _ozet(pano.get("tablo"))
    kartlar = [dict(k, baslik=kart_basligi(k), tur_adi=TURLER[k["tur"]], veri=kart_verisi(k, h, pano.get("kolonlar")))
               for k in pano.get("kartlar") or [] if k.get("tur") in TURLER]
    return {"pano": {"id": pano["id"], "ad": pano["ad"], "tablo": pano.get("tablo") or "",
                     "tablo_gorunen": ks.gorunen_ad(pano["tablo"]) if pano.get("tablo") else ""},
            "kartlar": kartlar, "kolonlar": kolon_bilgisi(h, pano.get("kolonlar")),
            "tablo": {"ozet_var": bool(h), "satir": int(h["ozet"].get("satir") or 0) if h else 0, "zaman": (h or {}).get("zaman") or 0},
            "turler": TURLER, "olculer": OLCULER, "g_en_cok": G_EN_COK, "y_en_cok": Y_EN_COK,
            # palet: soldaki analiz listesi (sirayla): [{"tur", "ad", "aciklama", "kolonlu", "hazir"}]
            "palet": [{"tur": t, "ad": TURLER[t], "aciklama": a, "kolonlu": kl, "hazir": hz} for t, a, kl, hz in PALET]}


def tablolar(durum):
    """Calismadaki tablolar (pano icin veri kaynagi secenekleri): [{"ad", "gorunen", "ozet_var", "kolonlar": kalan kolonlar}]."""
    try:
        veri = ks._oku(ks._klasor(durum))
    except Exception:           # pylint: disable=broad-except
        return []
    return [{"ad": t, "gorunen": ks.gorunen_ad(t), "ozet_var": bool(_ozet(t)),
             "kolonlar": list(((veri.get("tablo") or {}).get(t) or {}).get("kolonlar") or [])} for t in veri.get("tablolar") or []]


def islem(durum, ad, govde):
    """Gosterge paneli sayfasindan gelen tek istek. durum: acik calisma (yoksa None; tablo listesi bos doner)."""
    govde = govde or {}
    kimlik = str(govde.get("id") or "")
    cikti = {}
    if ad == "olustur":
        kolonlar = govde.get("kolonlar")
        tablo = str(govde.get("tablo") or "")
        if tablo and durum is not None and not kolonlar:
            kolonlar = next((t["kolonlar"] for t in tablolar(durum) if t["ad"] == tablo), None)
        kimlik = olustur(govde.get("ad"), tablo, kolonlar, bool(govde.get("otomatik")))
    elif ad == "kaydet":
        tablo = govde.get("tablo")
        kolonlar = next((t["kolonlar"] for t in tablolar(durum) if t["ad"] == tablo), None) if tablo and durum is not None else None
        kaydet(kimlik, govde.get("ad"), govde.get("kartlar"), tablo, kolonlar)
    elif ad == "sil":
        sil(kimlik)
        kimlik = ""
    elif ad not in ("liste", "ac"):
        raise AdimHatasi("Bilinmeyen işlem.")
    cikti["panolar"] = liste()
    if kimlik:
        cikti["acik"] = ac(kimlik)
    if durum is not None:
        cikti["tablolar"] = tablolar(durum)
    return cikti
