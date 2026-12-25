# -*- coding: utf-8 -*-
"""OZET KARSILASTIRMASI: ayni kolonlarin IKI veri setindeki kolon ozetlerini yan yana koyar ve farki olcer.

A: kaynak (or. ham tablo), B: ondan cikan veri seti (sade tablo ya da orneklem). Soru: B, A'yi ne kadar temsil ediyor;
fark hangi kolonda, ne kadar? Girdi yalniz HESAPLANMIS kolon ozetleridir (tam_ozet.kayit_kur kayitlari ve kategorik
kolonlarin deger sayimlari); veri okunmaz. Butun sayilar burada, kodla hesaplanir (dil modeli hesaplamaz).

OLCULER (kolonun turune gore):
  hepsi     : bos orani, farkli deger sayisi
  sayisal   : ortalama, medyan, standart sapma, en kucuk, en buyuk, sifir orani, negatif orani
              KAYMA = |ortalama_B - ortalama_A| / sapma_A   (standartlastirilmis ortalama farki)
  kategorik : deger basina pay (A, B, fark)
              KAYMA = PSI = toplam (pay_B - pay_A) * ln(pay_B / pay_A)   (bos satirlar ayri bir deger sayilir)
  tarih     : en eski, en yeni, kapsanan gun
  metin     : ortalama uzunluk, ortalama kelime

ISARET (fark «belirgin» sayilir): asagidaki esiklerden biri asilirsa. Esikler ekranda da yazar; sabitler buradadir.
Orneklem bilerek dengelendiyse (hedef dengesi) ya da B filtrelendiyse fark BEKLENEN bir sonuctur: isaret «yanlis» demek
degildir, «burada fark var» demektir.
"""
from __future__ import annotations

import math

ORAN_ESIK = 0.02        # pay olculeri (bos, sifir, negatif, kategori payi): fark bu kadar PUAN (0.02 = 2 puan) ve ustuyse
SMD_ESIK = 0.10         # sayi kolonu: ortalama / medyan farki, A'nin standart sapmasinin bu kati ve ustuyse
SAPMA_ORAN = 1.25       # sayi kolonu: standart sapmalarin orani bu kat ve ustuyse (ya da 1 / bu kat ve altiysa)
PSI_ESIK = 0.10         # kategorik kolon: PSI bu ve ustuyse (kayma var)
PSI_BUYUK = 0.25        # kategorik kolon: PSI bu ve ustuyse buyuk kayma
BAGIL_ESIK = 0.10       # metin uzunlugu / kelime sayisi ve tarih araligi: bagil fark bu ve ustuyse
PSI_TABAN = 1e-4        # PSI'da sifir payin yerine konan en kucuk pay (ln tanimli kalsin)
EN_COK_DEGER = 12       # kategorik kolonda dokulen deger sayisi (farki en buyuk olanlar)
BOS_ADI = "(boş)"
DIGER_ADI = "(diğer)"

ESIKLER = {"oran": ORAN_ESIK, "smd": SMD_ESIK, "sapma_oran": SAPMA_ORAN, "psi": PSI_ESIK, "psi_buyuk": PSI_BUYUK, "bagil": BAGIL_ESIK}


def _sayi(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) else f


def _yuvarla(v, hane=6):
    return None if v is None else round(v, hane)


def _olcu(kod, ad, bicim, a, b, fark=None, isaret=False, siddet=0.0):
    """Tek olcu satiri. bicim: "oran" (0-1 pay; fark PUAN olarak b - a) | "sayi" | "adet" | "metin"."""
    return {"kod": kod, "ad": ad, "bicim": bicim, "a": a, "b": b, "fark": fark, "isaret": bool(isaret), "siddet": round(float(siddet), 4)}


def _pay_olcusu(kod, ad, a, b):
    a, b = _sayi(a), _sayi(b)
    if a is None or b is None:
        return _olcu(kod, ad, "oran", a, b)
    fark = b - a
    return _olcu(kod, ad, "oran", _yuvarla(a), _yuvarla(b), _yuvarla(fark), abs(fark) >= ORAN_ESIK, abs(fark) / ORAN_ESIK)


def _bagil_olcu(kod, ad, a, b, bicim="sayi"):
    a, b = _sayi(a), _sayi(b)
    if a is None or b is None:
        return _olcu(kod, ad, bicim, a, b)
    fark = b - a
    bagil = abs(fark) / abs(a) if a else (0.0 if not fark else float("inf"))
    return _olcu(kod, ad, bicim, a, b, _yuvarla(fark), bagil >= BAGIL_ESIK, min(bagil / BAGIL_ESIK, 99.0))


def paylar(kayit, sayim, satir):
    """Kategorik kolonun deger -> pay sozlugu (pay: BUTUN satirlara gore; bos satirlar BOS_ADI altinda).
    sayim ([[deger, satir sayisi], ...]) varsa ondan; yoksa ozetteki en sik degerlerden (kalan DIGER_ADI altinda)."""
    bos = _sayi(kayit.get("bos")) or 0.0
    cikti = {}
    if sayim and satir:
        for d, adet in sayim:
            cikti[str(d)] = float(adet) / float(satir)
    else:
        for d, pay in kayit.get("en_sik") or []:
            cikti[str(d)] = float(pay)
        kalan = 1.0 - bos - sum(cikti.values())
        if kalan > 1e-9:
            cikti[DIGER_ADI] = kalan
    if bos > 0:
        cikti[BOS_ADI] = bos
    return cikti


def psi(pa, pb):
    """Iki pay sozlugu arasinda PSI (deger kumelerinin birlesimi uzerinden; olmayan deger PSI_TABAN payla)."""
    toplam = 0.0
    for d in set(pa) | set(pb):
        a, b = max(pa.get(d, 0.0), PSI_TABAN), max(pb.get(d, 0.0), PSI_TABAN)
        toplam += (b - a) * math.log(b / a)
    return toplam


def _sayisal(a, b):
    olculer, kayma = [], None
    ort_a, ort_b, std_a, std_b = _sayi(a.get("ort")), _sayi(b.get("ort")), _sayi(a.get("std")), _sayi(b.get("std"))

    def standart(kod, ad, x, y):
        x, y = _sayi(x), _sayi(y)
        if x is None or y is None:
            return _olcu(kod, ad, "sayi", x, y), None
        fark = y - x
        if std_a:
            smd = abs(fark) / std_a
        else:               # A'da sapma yok (tek deger): fark varsa belirgin
            smd = 0.0 if not fark else float("inf")
        return _olcu(kod, ad, "sayi", x, y, _yuvarla(fark), smd >= SMD_ESIK, min(smd / SMD_ESIK, 99.0)), smd

    o, kayma = standart("ort", "Ortalama", ort_a, ort_b)
    olculer.append(o)
    olculer.append(standart("medyan", "Medyan", a.get("medyan"), b.get("medyan"))[0])
    if std_a is not None and std_b is not None:
        if std_a > 0 and std_b > 0:
            oran = std_b / std_a
            buyuk = max(oran, 1.0 / oran)
            olculer.append(_olcu("std", "Standart sapma", "sayi", std_a, std_b, _yuvarla(std_b - std_a), buyuk >= SAPMA_ORAN,
                                 math.log(buyuk) / math.log(SAPMA_ORAN)))
        else:
            olculer.append(_olcu("std", "Standart sapma", "sayi", std_a, std_b, _yuvarla(std_b - std_a), std_a != std_b, 1.0 if std_a != std_b else 0.0))
    else:
        olculer.append(_olcu("std", "Standart sapma", "sayi", std_a, std_b))
    for kod, ad in (("min", "En küçük"), ("max", "En büyük")):        # uclar: bilgi (kucuk veri setinde dogal olarak daralir)
        x, y = _sayi(a.get(kod)), _sayi(b.get(kod))
        olculer.append(_olcu(kod, ad, "sayi", x, y, _yuvarla(y - x) if x is not None and y is not None else None))
    olculer.append(_pay_olcusu("sifir", "Sıfır oranı", a.get("sifir"), b.get("sifir")))
    olculer.append(_pay_olcusu("negatif", "Negatif oranı", a.get("negatif"), b.get("negatif")))
    kayma_k = None if kayma is None or math.isinf(kayma) else {"tur": "smd", "deger": _yuvarla(kayma, 4), "isaret": kayma >= SMD_ESIK}
    if kayma is not None and math.isinf(kayma):
        kayma_k = {"tur": "smd", "deger": None, "isaret": True}
    return olculer, kayma_k, None


def _kategorik(a, b, sayim_a, sayim_b, satir_a, satir_b):
    pa, pb = paylar(a, sayim_a, satir_a), paylar(b, sayim_b, satir_b)
    deger = psi(pa, pb)
    satirlar = []
    for d in set(pa) | set(pb):
        x, y = pa.get(d, 0.0), pb.get(d, 0.0)
        satirlar.append([d, _yuvarla(x), _yuvarla(y), _yuvarla(y - x), abs(y - x) >= ORAN_ESIK])
    satirlar.sort(key=lambda r: (-abs(r[3]), -r[1], r[0]))
    kayma = {"tur": "psi", "deger": _yuvarla(deger, 4), "isaret": deger >= PSI_ESIK, "buyuk": deger >= PSI_BUYUK}
    degerler = {"satirlar": satirlar[:EN_COK_DEGER], "toplam": len(satirlar),
                "yalniz_a": sum(1 for d in pa if d not in pb), "yalniz_b": sum(1 for d in pb if d not in pa),
                "tam": bool(sayim_a) and bool(sayim_b)}        # tam: iki tarafta da butun degerler sayildi (degilse en sik degerlerden)
    olcu = _olcu("psi", "PSI", "sayi", None, None, _yuvarla(deger, 4), deger >= PSI_ESIK, deger / PSI_ESIK)
    return [olcu], kayma, degerler


def _tarih(a, b):
    olculer = []
    for kod, ad in (("min", "En eski"), ("max", "En yeni")):
        x, y = a.get(kod), b.get(kod)
        olculer.append(_olcu(kod, ad, "metin", x, y, None, False))
    olculer.append(_bagil_olcu("gun", "Kapsanan gün", a.get("gun"), b.get("gun"), "adet"))
    return olculer, None, None


def _metin(a, b):
    return [_bagil_olcu("uz_ort", "Ortalama uzunluk", a.get("uz_ort"), b.get("uz_ort")),
            _bagil_olcu("kelime_ort", "Ortalama kelime", a.get("kelime_ort"), b.get("kelime_ort"))], None, None


def kolon_karsilastir(ad, a, b, sayim_a=None, sayim_b=None, satir_a=None, satir_b=None):
    """Tek kolon: {"ad", "tur", "tur_b", "durum", "olculer", "kayma", "degerler", "isaretli", "siddet", "ornek"}.
    durum: "fark" (en az bir olcu isaretli) | "ayni" | "bekliyor" (bir tarafta olculer henuz hesaplanmadi).
    ornek: [a, b] o taraftaki FARKLI DEGER SAYISI veri setinin tamamindan DEGIL (hizli taramadan ya da yaklasik): sayi bir
    alt sinirdir / yaklasiktir, ekranda «en az» diye yazilir. Kategorik kolonun degerleri tek tek sayildiysa kesindir."""
    tur_a, tur_b = a.get("tur") or "metin", b.get("tur") or "metin"
    cikti = {"ad": ad, "tur": tur_a, "tur_b": tur_b if tur_b != tur_a else "", "olculer": [], "kayma": None, "degerler": None,
             "ornek": [bool(a.get("ornekten")), bool(b.get("ornekten"))]}
    if a.get("bekliyor") or b.get("bekliyor"):
        cikti.update(durum="bekliyor", isaretli=[], siddet=0.0)
        return cikti
    olculer = [_pay_olcusu("bos", "Boş oranı", a.get("bos"), b.get("bos")),
               _olcu("tekil", "Farklı değer", "adet", a.get("tekil"), b.get("tekil"),
                     (b.get("tekil") - a.get("tekil")) if isinstance(a.get("tekil"), int) and isinstance(b.get("tekil"), int) else None)]
    kayma = degerler = None
    if tur_a == tur_b:
        if tur_a == "kategorik":
            ek, kayma, degerler = _kategorik(a, b, sayim_a, sayim_b, satir_a, satir_b)
        elif tur_a == "sayısal" and not a.get("kimlik") and not b.get("kimlik"):
            ek, kayma, degerler = _sayisal(a, b)
        elif tur_a == "tarih":
            ek, kayma, degerler = _tarih(a, b)
        elif tur_a == "metin":
            ek, kayma, degerler = _metin(a, b)
        else:
            ek = []
        olculer += ek
    isaretli = [o["ad"] for o in olculer if o["isaret"]]
    cikti.update(olculer=olculer, kayma=kayma, degerler=degerler, isaretli=isaretli,
                 durum="fark" if isaretli else "ayni", siddet=max([o["siddet"] for o in olculer if o["isaret"]] or [0.0]))
    return cikti


def karsilastir(ozet_a, ozet_b, sayim_a=None, sayim_b=None, kolonlar=None):
    """Iki kolon ozetinin karsilastirmasi.
    ozet_a / ozet_b: {"satir", "kolon": {ad: kayit}}; sayim_a / sayim_b: {"satir", "kolon": {ad: [[deger, adet]]}, "payda": {ad: satir}}
    (kategorik kolonlarin deger sayimlari; yoksa en sik degerlerden). kolonlar: B'nin kolon sirasi (yoksa ozet sirasi).
    Doner: {"satir": [a, b], "satir_oran", "kolonlar": [...], "ortak", "farkli", "bekleyen", "yalniz_a": [ad], "yalniz_b": [ad], "esikler"}.
    kolonlar: once farki olanlar (siddete gore, buyukten kucuge), sonra digerleri (verilen sirada)."""
    ka, kb = (ozet_a or {}).get("kolon") or {}, (ozet_b or {}).get("kolon") or {}
    sira = [k for k in (kolonlar or list(kb)) if k in kb]
    sira += [k for k in kb if k not in sira]
    sa, sb = sayim_a or {}, sayim_b or {}

    def payda(s, oz, ad):
        return (s.get("payda") or {}).get(ad) or s.get("satir") or (oz or {}).get("satir")

    satirlar = []
    for i, ad in enumerate(sira):
        if ad not in ka:
            continue
        k = kolon_karsilastir(ad, ka[ad], kb[ad], (sa.get("kolon") or {}).get(ad), (sb.get("kolon") or {}).get(ad),
                              payda(sa, ozet_a, ad), payda(sb, ozet_b, ad))
        k["sira"] = i
        satirlar.append(k)
    satirlar.sort(key=lambda k: (0 if k["durum"] == "fark" else 1, -k["siddet"], k["sira"]))
    na, nb = (ozet_a or {}).get("satir"), (ozet_b or {}).get("satir")
    return {"satir": [na, nb], "satir_oran": _yuvarla(float(nb) / float(na)) if na and nb is not None else None,
            "kolonlar": satirlar, "ortak": len(satirlar), "farkli": sum(1 for k in satirlar if k["durum"] == "fark"),
            "bekleyen": sum(1 for k in satirlar if k["durum"] == "bekliyor"),
            "yalniz_a": [k for k in ka if k not in kb], "yalniz_b": [k for k in sira if k not in ka], "esikler": dict(ESIKLER)}
