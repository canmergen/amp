# -*- coding: utf-8 -*-
"""fe_agent/degisken_defteri.py - calismanin DEGISKEN DEFTERI (JSON).

Baz veri tamamlandigi andan itibaren HER ADIM SONUNDA yeniden yazilir
(PROJE_HAFIZASI/<calisma>/degisken_defteri.json):

  kalan     : o an veri setinde duran her degisken (ham + uretilen):
              anlami, nereden geldigi ve ozet bilgisi (01.2.3.1 tablosundaki
              alanlar: tip, bos orani, tekrar orani, tekil deger, en sik
              degerler, min, medyan, ortalama, max)
  cikarilan : calisma boyunca cikarilan ya da reddedilen her degisken (ham
              kolon ya da uretilip elenen): ayni bilgiler + hangi adimda,
              neden

AMAC: uretilmis ve uretilip reddedilmis butun degiskenler tek yerde durur;
02.3 AI Degisken Kesfi bu defteri okur ve AYNI degiskeni yeniden uretmez
(dil modeline "bunlari onerme" diye verilir; donen oneriler ayrica kodla
ad ve ifade imzasi uzerinden elenir).

KALICI KAYIT durum["defter"]: adimlar yeniden calistirildiginda adimin
kendi kayitlari silinir (akis_faz03._adim_temizle); defter silinmez.
  durum["defter"] = {"uretilen": {ad: kayit}, "red": {anahtar: kayit}}
Ham kolonlar ve sonraki elemeler (kalite, secim) her yazimda durumdan
turetilir; ayrica saklanmaz.
"""

import ast
import datetime
import hashlib
import json
import math
import re

# 3: uretilenlerde islem, hesap, kod satiri, olcum ve aciklamayi yazan; her degiskende basit analiz (IV).
DEFTER_SURUMU = 4
ISTATISTIK_DOSYA = "degisken_istatistik.json"
AYKIRI_KAT = 1.5            # aykiri deger: ceyrekler arasi acikligin bu kati kadar disarida
DEFTER_DOSYA = "degisken_defteri.json"
EN_SIK_ADET = 5
# Dil modeline giden liste siniri (istek boyu).
BILINEN_SINIR = 400

KAYNAK_ADI = {"ham": "Ham kolon", "cozum": "02.1 Veri Profili (çözüm)",
              "kural": "02.2 Kural Tabanlı Değişken Üretimi",
              "kesif": "02.3 AI Değişken Keşfi"}
ADIM_ADI = {"cozum": "02.1", "kural": "02.2", "kesif": "02.3"}

_DEGISMELI = (ast.Add, ast.Mult, ast.BitAnd, ast.BitOr, ast.And, ast.Or)
_DEGISMELI_FONK = {"MAX", "MIN", "TOPLA", "SUM", "ORT", "MEAN"}


# ---------------------------------------------------------------------------
# IFADE IMZASI: ayni hesabi yapan iki ifade ayni imzayi verir (bosluk,
# buyuk-kucuk harf, a + b ile b + a, a * b ile b * a farki silinir).
# ---------------------------------------------------------------------------
def _dugum(d):
    if isinstance(d, ast.Expression):
        return _dugum(d.body)
    if isinstance(d, ast.Name):
        return ("ad", d.id.upper())
    if isinstance(d, ast.Constant):
        v = d.value
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return ("sabit", str(v).upper())
        return ("sayi", repr(float(v)))
    if isinstance(d, ast.BinOp):
        sol, sag = _dugum(d.left), _dugum(d.right)
        if isinstance(d.op, _DEGISMELI):
            sol, sag = sorted((sol, sag), key=repr)
        return (type(d.op).__name__, sol, sag)
    if isinstance(d, ast.BoolOp):
        return (type(d.op).__name__,) + tuple(sorted((_dugum(x) for x in d.values), key=repr))
    if isinstance(d, ast.UnaryOp):
        return (type(d.op).__name__, _dugum(d.operand))
    if isinstance(d, ast.Compare):
        return ("kiyas", _dugum(d.left)) + tuple(
            (type(o).__name__, _dugum(c)) for o, c in zip(d.ops, d.comparators))
    if isinstance(d, ast.IfExp):
        return ("eger", _dugum(d.test), _dugum(d.body), _dugum(d.orelse))
    if isinstance(d, ast.Call):
        ad = _dugum(d.func)
        arg = [_dugum(a) for a in d.args]
        if ad[0] == "ad" and ad[1] in _DEGISMELI_FONK:
            arg = sorted(arg, key=repr)
        return ("fonk", ad) + tuple(arg) + tuple(
            (k.arg, _dugum(k.value)) for k in sorted(d.keywords, key=lambda k: str(k.arg)))
    if isinstance(d, ast.Subscript):
        return ("alt", _dugum(d.value), _dugum(d.slice))
    if isinstance(d, ast.Attribute):
        return ("oz", _dugum(d.value), d.attr.upper())
    if isinstance(d, (ast.Tuple, ast.List)):
        return ("liste",) + tuple(_dugum(x) for x in d.elts)
    return ("ham", ast.dump(d).upper())


def ifade_imza(ifade):
    """Ifadenin kanonik imzasi (metin). Ayristirilamazsa bosluksuz, buyuk
    harfli metin. Bos ifade: ""."""
    metin = str(ifade or "").strip()
    if not metin:
        return ""
    try:
        return repr(_dugum(ast.parse(metin, mode="eval")))
    except Exception:           # pylint: disable=broad-except
        return re.sub(r"\s+", "", metin).upper()


# ---------------------------------------------------------------------------
# OZET: 01.2.3.1 tablosundaki alanlar.
# ---------------------------------------------------------------------------
def _json_sayi(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _deger(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return bool(v)
    if isinstance(v, (int, float)):
        return _json_sayi(v)
    try:
        import numpy as np
        if isinstance(v, np.generic):
            return _deger(v.item())
    except Exception:           # pylint: disable=broad-except
        pass
    return str(v)[:120]


def sayisal_istatistik(x):
    """Sayisal degerlerin (numpy dizisi; bos ve sonsuz olmayanlar) dagilim ozeti: ortalama, standart sapma,
    min, %1, %5, %25, medyan, %75, %95, %99, max ve AYKIRI DEGERLER. Aykiri deger: %25'in altinda ya da
    %75'in ustunde, ceyrekler arasi acikligin AYKIRI_KAT (1,5) katindan uzak olan deger. Yazilanlar: alt ve
    ust sinir, sinirin altinda / ustunde kalan satir sayisi, toplam, en kucuk ve en buyuk aykiri deger.
    Ceyrekler arasi aciklik sifirsa (degerlerin cogu ayni) kural uygulanmaz, not dusulur."""
    import numpy as np
    x = np.asarray(x, dtype=float)
    if not len(x):
        return {}
    q = np.percentile(x, [1, 5, 25, 50, 75, 95, 99])
    oz = {"ortalama": _json_sayi(x.mean()), "std": _json_sayi(x.std()), "min": _json_sayi(x.min()),
          "p1": _json_sayi(q[0]), "p5": _json_sayi(q[1]), "p25": _json_sayi(q[2]), "medyan": _json_sayi(q[3]),
          "p75": _json_sayi(q[4]), "p95": _json_sayi(q[5]), "p99": _json_sayi(q[6]), "max": _json_sayi(x.max())}
    aciklik = float(q[4] - q[2])
    if aciklik > 0:
        alt, ust = float(q[2]) - AYKIRI_KAT * aciklik, float(q[4]) + AYKIRI_KAT * aciklik
        a_, u_ = x < alt, x > ust
        dis = x[a_ | u_]
        oz.update({"aykiri_alt_sinir": _json_sayi(alt), "aykiri_ust_sinir": _json_sayi(ust),
                   "aykiri_alt_adet": int(a_.sum()), "aykiri_ust_adet": int(u_.sum()), "aykiri_adet": int(len(dis)),
                   "aykiri_en_kucuk": _json_sayi(dis.min()) if len(dis) else None,
                   "aykiri_en_buyuk": _json_sayi(dis.max()) if len(dis) else None})
    else:
        oz["aykiri_not"] = "Çeyrekler arası açıklık sıfır (değerlerin çoğu aynı); aykırı değer kuralı uygulanmaz."
    return oz


def ozet_cikar(seri, en_sik=True, kapsam=None):
    """Bir kolonun (pandas Series) ozeti: tip, satir (toplam), dolu, bos adedi ve orani, tekil (farkli
    deger), tekrar adedi ve orani (daha once gorulmus degeri tasiyan satir), en sik degerler; sayisalda
    sayisal_istatistik'in alanlari (ortalama, std, min, yuzdelikler, max, aykiri degerler). kapsam: ozetin
    hangi satirlardan hesaplandigi (yazilir)."""
    import pandas as pd
    n = int(len(seri))
    bos = int(seri.isna().sum())
    dolu = seri.dropna()
    sayisal = pd.api.types.is_numeric_dtype(seri) and not pd.api.types.is_bool_dtype(seri)
    tekil = int(dolu.nunique())
    tekrar = max(0, n - tekil - (1 if bos else 0))      # daha once gorulmus degeri tasiyan satir (bos tek deger sayilir)
    oz = {"tip": "sayısal" if sayisal else ("mantıksal" if pd.api.types.is_bool_dtype(seri) else "kategorik"),
          "satir": n, "dolu": n - bos, "bos_adet": bos, "bos_oran": (bos / float(n)) if n else None,
          "tekil": tekil, "tekrar_adet": tekrar,
          "tekrar_oran": (float(tekrar) / n) if n else None}
    if kapsam:
        oz["kapsam"] = kapsam
    if en_sik:
        oz["en_sik"] = [[_deger(v), int(a)] for v, a in dolu.value_counts().head(EN_SIK_ADET).items()]
    if sayisal and len(dolu):
        import numpy as np
        x = pd.to_numeric(dolu, errors="coerce").to_numpy(dtype=float)
        x = x[np.isfinite(x)]
        if len(x):
            oz.update(sayisal_istatistik(x))
    return oz


def istatistik_yolu(durum):
    from fe_agent.akis_faz01 import amp_klasor_adi
    return "/%s/%s" % (str(amp_klasor_adi(durum)).strip("/"), ISTATISTIK_DOSYA)


_IST_BELLEK = {}


def istatistik_oku(durum):
    """Ham ve 02.1'de uretilen kolonlarin EK istatistikleri ({kolon: sayisal_istatistik alanlari + kapsam});
    veri profili yalniz ceyrekleri tutar, yuzdelikler ve aykiri degerler burada. Yoksa {}."""
    try:
        yol = istatistik_yolu(durum)
        if yol in _IST_BELLEK:
            return _IST_BELLEK[yol]
        from fe_agent import sfa_karar
        veri = sfa_karar.detay_oku(yol)
        return veri if isinstance(veri, dict) else {}
    except Exception:           # pylint: disable=broad-except
        return {}


def ham_istatistik_guncelle(durum, df, gizli=()):
    """Tablodaki SAYISAL kolonlarin ek istatistiklerini (yuzdelikler, std, aykiri degerler) hesaplar ve
    calisma klasorune yazar; daha once hesaplanmis kolon yeniden hesaplanmaz. Yalniz TANIMLAYICI
    istatistiktir (butun satirlardan): hicbir karar ve ogrenilen deger buna dayanmaz. gizli: kisisel veri
    tasiyan kolonlar (yazilmaz). Doner: yeni hesaplanan kolon sayisi."""
    import numpy as np
    import pandas as pd
    mevcut = dict(istatistik_oku(durum))
    gizli = set(map(str, gizli or ()))
    kol = [str(k) for k in df.columns if str(k) not in mevcut and str(k) not in gizli
           and pd.api.types.is_numeric_dtype(df[k]) and not pd.api.types.is_bool_dtype(df[k])]
    if not kol:
        return 0
    for k in kol:
        x = pd.to_numeric(df[k], errors="coerce").to_numpy(dtype=float)
        x = x[np.isfinite(x)]
        mevcut[k] = dict(sayisal_istatistik(x), kapsam="bütün satırlar") if len(x) else {"kapsam": "bütün satırlar"}
    try:
        yol = istatistik_yolu(durum)
        _IST_BELLEK[yol] = mevcut
        while len(_IST_BELLEK) > 6:
            _IST_BELLEK.pop(next(iter(_IST_BELLEK)))
        from fe_agent import sfa_karar
        sfa_karar.detay_yaz(yol, mevcut)
    except Exception as e:      # pylint: disable=broad-except
        print("Değişken istatistikleri yazılamadı: %s" % str(e)[:160], flush=True)
    return len(kol)


def _profil_ozeti(kp):
    """Veri seti profilindeki kolon kaydindan (profil_kural) ozet."""
    if not isinstance(kp, dict):
        return {}
    dolu, bos = int(kp.get("dolu") or 0), int(kp.get("bos") or 0)
    satir = dolu + bos
    tekrar = kp.get("tekrar")
    oz = {"tip": kp.get("tip") or kp.get("tur") or "", "satir": satir, "bos_adet": bos,
          "bos_oran": kp.get("null_oran") if kp.get("null_oran") is not None
          else ((bos / float(satir)) if satir else None),
          "tekil": kp.get("tekil"),
          "tekrar_oran": (float(tekrar) / satir) if tekrar is not None and satir else None}
    if kp.get("pii_ad") or kp.get("pii_deger"):
        # Kisisel veri tasiyan kolonun degerleri ve istatistikleri yazilmaz
        # (01.2.3.1'deki kural).
        oz["gizli"] = True
        return oz
    oz["en_sik"] = [[_deger(v), int(a)] for v, a in (kp.get("ust_degerler") or [])[:EN_SIK_ADET]]
    q = kp.get("kantiller") or []
    for ad, v in (("min", kp.get("min")), ("medyan", q[2] if len(q) > 2 else kp.get("medyan")),
                  ("ortalama", kp.get("ortalama")), ("max", kp.get("max"))):
        if v is not None:
            oz[ad] = _deger(v)
    return oz


# ---------------------------------------------------------------------------
# KALICI KAYIT (durum["defter"])
# ---------------------------------------------------------------------------
def _defter(durum):
    d = durum.get("defter")
    if not isinstance(d, dict):
        d = {}
    d.setdefault("uretilen", {})
    d.setdefault("red", {})
    # Uretilip SONRAKI adimlarda (03, 04) elenenler: {ad: {"adim", "neden"}}.
    # Kalicidir: geri donulup o adimlarin kaydi silinse de 02.3 bu
    # degiskenleri yeniden onermez / tasimaz.
    d.setdefault("elenen", {})
    durum["defter"] = d
    return d


def _simdi():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _kayit(kaynak, k):
    ifade = str(k.get("ifade") or "").strip()
    r = {"ad": str(k.get("ad") or "").strip(), "kaynak": kaynak,
         "ifade": ifade[:400], "imza": ifade_imza(ifade) if kaynak == "kesif" else "",
         "anlam": str(k.get("anlam") or k.get("gerekce") or k.get("aciklama") or "").strip()[:900],
         "kaynak_kolonlar": [str(x) for x in (k.get("kaynak_kolonlar") or k.get("kolonlar") or [])],
         "ozet": k.get("ozet") if isinstance(k.get("ozet"), dict) else {},
         "adim": ADIM_ADI.get(kaynak, ""), "zaman": _simdi()}
    # URETIMIN AYRINTISI (varsa): yapilan islem, kodun kesin tanimi, uretim kodu, aciklamayi
    # kimin yazdigi ve kodun olcumu (hedefle iliski, modele katki).
    for alan, sinir in (("islem", 120), ("hesap", 600), ("kod_satiri", 4000), ("aciklama_yazan", 20)):
        if k.get(alan):
            r[alan] = str(k[alan])[:sinir]
    if isinstance(k.get("olcum"), dict) and k["olcum"]:
        r["olcum"] = k["olcum"]
    return r


def _red_anahtari(kayit):
    return "%s|%s" % (kayit["kaynak"], kayit.get("imza") or kayit["ad"].upper())


def uretim_kaydet(durum, kaynak, kayitlar):
    """Bir adimin urettigi degiskenler: [{"ad", "ifade", "anlam" /
    "gerekce", "kaynak_kolonlar", "ozet"}]. Ayni degisken onceden
    reddedildiyse red kaydi silinir (yeniden uretildi)."""
    d = _defter(durum)
    for k in kayitlar or []:
        r = _kayit(kaynak, k)
        if not r["ad"]:
            continue
        d["uretilen"][r["ad"]] = r
        d["red"].pop(_red_anahtari(r), None)
        for a in [a for a, x in d["red"].items() if x.get("ad") == r["ad"] and x.get("kaynak") == kaynak]:
            d["red"].pop(a, None)


def red_kaydet(durum, kaynak, kayitlar, neden):
    """Onerilip / uretilip REDDEDILEN degiskenler. neden: metin ya da
    {ad: metin}."""
    d = _defter(durum)
    for k in kayitlar or []:
        r = _kayit(kaynak, k)
        if not r["ad"] or r["ad"] in d["uretilen"]:
            continue
        r["neden"] = str((neden.get(r["ad"]) if isinstance(neden, dict) else neden) or "")[:300]
        d["red"][_red_anahtari(r)] = r


def adim_yenilendi(durum, kaynak, uretilen_adlar, neden=None):
    """Adim yeniden calistirildi: o adimin onceden urettigi ama bu turda
    uretmedigi degiskenler reddedilenlere tasinir."""
    d = _defter(durum)
    yeni = set(map(str, uretilen_adlar or []))
    for ad in [a for a, r in d["uretilen"].items() if r.get("kaynak") == kaynak and a not in yeni]:
        r = d["uretilen"].pop(ad)
        r["neden"] = neden or "Adım yeniden çalıştırıldı; bu turda üretilmedi (seçilmedi)."
        r["zaman"] = _simdi()
        d["red"][_red_anahtari(r)] = r


def adim_silindi(durum, kaynak):
    """Adimin kolonlari BASKA bir adim yeniden calistigi icin dustu (02.2
    yenilenince 02.3 kolonlari tablodan duser): kayitlari silinir ama
    reddedilmis SAYILMAZ; ayni degisken yeniden onerilebilir."""
    d = _defter(durum)
    for ad in [a for a, r in d["uretilen"].items() if r.get("kaynak") == kaynak]:
        d["uretilen"].pop(ad)


def kural_secilmeyenler(durum):
    """02.2'de OLCULUP SECILMEYEN donusumler (birim x donusum): durumdaki
    olcum ozetinden (geleneksel.katki) turetilir, ayrica saklanmaz.
    [{"ad" (olcumdeki en iyi kolon), "kaynak": "kural", "anlam",
    "kaynak_kolonlar", "olcum": {"iv", "kolon_sayisi", "degerli"}, "neden"}]."""
    g = durum.get("geleneksel") if isinstance(durum.get("geleneksel"), dict) else {}
    katki = g.get("katki") if isinstance(g.get("katki"), dict) else {}
    if not katki or "karar" not in g:
        return []
    karar = g.get("karar") if isinstance(g.get("karar"), dict) else {}
    birim = {b.get("id"): b for b in (g.get("birimler") or []) if isinstance(b, dict)}
    try:
        from fe_agent import geleneksel as G
        kod_adi = {k: v["ad"] for k, v in G.KATALOG_HARITA.items()}
    except Exception:           # pylint: disable=broad-except
        kod_adi = {}
    uretilen = set(map(str, g.get("uretilen") or []))
    cikti = []
    # KOLON BAZINDA (olcum satirlari dosyadaysa): olculup URETILMEYEN her aday kolon ayri kayittir; adi,
    # kodun tanimi (hesap), formulu (kod satiri), ozet istatistikleri, olcumu ve neden uretilmedigi.
    try:
        from fe_agent import akis_faz03 as f3
        from fe_agent import geleneksel as G
        satirlar = f3.kolonlari_oku(durum) or {}
    except Exception:           # pylint: disable=broad-except
        satirlar = {}
    islenen = set()
    gorulen = set()
    for bid, kodlar in (satirlar.items() if isinstance(satirlar, dict) else ()):
        b = birim.get(bid) or {}
        if not b or bid not in katki:
            continue
        k_ = karar.get(bid) or {}
        secili = set(k_.get("sec") or [])
        for kod, rs in (kodlar or {}).items():
            if not isinstance(rs, list) or not rs:
                continue
            islenen.add((bid, kod))
            haric = set(map(str, (k_.get("haric") or {}).get(kod) or []))
            for r in rs:
                if not isinstance(r, (list, tuple)) or not r or str(r[0]) in uretilen or str(r[0]) in gorulen:
                    continue
                ad = str(r[0])
                gorulen.add(ad)
                ek = G._ek(r) or {}                      # pylint: disable=protected-access
                degerli = bool(G.kolon_degerli(r))
                if G.saglam_degil(ek):
                    neden = "Sağlam değil: %s; üretilmedi" % G.saglamlik_nedeni(ek)
                elif kod in secili and ad in haric:
                    neden = "Dönüşüm seçili; bu kolon dışarıda bırakıldı" + ("" if degerli else " (ölçüme göre yeni bilgi vermiyor)")
                elif degerli:
                    neden = "Ölçüme göre yeni bilgi veriyor ama seçilmedi"
                elif ek.get("bk") == "t":
                    neden = "Üretilen başka bir kolonun tekrarı%s; üretilmedi" % ((" (%s)" % ek["bt"]) if ek.get("bt") else "")
                else:
                    neden = "Ölçüme göre yeni bilgi vermiyor; üretilmedi"
                kayit = {"ad": ad, "kaynak": "kural", "ifade": "", "imza": "",
                         "anlam": str(ek.get("ta") or "%s dönüşümü (%s)" % (
                             kod_adi.get(kod, kod), ", ".join(map(str, (b.get("kolonlar") or [])[:4])) or bid)),
                         "kaynak_kolonlar": [str(x) for x in (ek.get("ky") or b.get("kolonlar") or [])][:8],
                         "ozet": dict(ek.get("oz") or {}), "adim": "02.2",
                         "islem": kod_adi.get(kod, kod), "hesap": str(ek.get("ta") or ""),
                         "kod_satiri": str(ek.get("ks") or ""), "neden": neden}
                try:
                    kayit["olcum"] = f3.kolon_olcum_ozeti(r)
                except Exception:           # pylint: disable=broad-except
                    kayit["olcum"] = {"iv": r[1] if len(r) > 1 else None}
                cikti.append(kayit)
    for bid, kb in katki.items():
        secili = set((karar.get(bid) or {}).get("sec") or [])
        b = birim.get(bid) or {}
        for kod, olc in ((kb or {}).get("kodlar") or {}).items():
            if (bid, kod) in islenen:
                continue                          # kolon bazinda yazildi
            if kod in secili or not isinstance(olc, dict) or not olc.get("kolon"):
                continue
            if str(olc["kolon"]) in uretilen:
                continue
            degerli = bool(olc.get("degerli"))
            cikti.append({
                "ad": str(olc["kolon"]), "kaynak": "kural", "ifade": "", "imza": "",
                "anlam": "%s dönüşümü (%s)" % (kod_adi.get(kod, kod),
                                               ", ".join(map(str, (b.get("kolonlar") or [])[:4])) or bid),
                "kaynak_kolonlar": [str(x) for x in (b.get("kolonlar") or [])][:8],
                "ozet": {}, "adim": "02.2",
                "olcum": {"iv": olc.get("iv"), "kolon_sayisi": olc.get("kolon_sayisi"),
                          "degerli": degerli},
                "neden": ("Ölçüldü ama seçilmedi" if degerli
                          else "Ölçüldü, katkısı sınırın altında kaldı; seçilmedi")})
    return cikti


def bilinenler(durum):
    """02.3 icin: {"uretilen": [kayit], "reddedilen": [kayit], "adlar":
    {AD}, "imzalar": {imza: ad}}. Uretilenlerde 02.1 cozum ve 02.2 kural
    kolonlari da vardir (defterde kaydi olmayanlar sozluk satirindan)."""
    d = _defter(durum)
    uretilen = dict(d["uretilen"])
    # Defterden once uretilmis (eski calisma) kolonlar: ad ve sozluk aciklamasi.
    try:
        ek = {str(x.get("DEGISKEN")): x
              for x in (list(((durum.get("geleneksel") or {}).get("sozluk_ek")) or [])
                        + list(((durum.get("profil") or {}).get("sozluk_ek")) or []))
              if isinstance(x, dict) and x.get("DEGISKEN")}
    except Exception:           # pylint: disable=broad-except
        ek = {}
    kaynaklar = durum.get("uretilen_kaynak") if isinstance(durum.get("uretilen_kaynak"), dict) else {}
    for ad in [str(a) for a in (durum.get("uretilen") or []) if a]:
        if ad in uretilen:
            continue
        kaynak = next((k for k, v in kaynaklar.items() if ad in (v or [])), "kural")
        x = ek.get(ad) or {}
        uretilen[ad] = {"ad": ad, "kaynak": kaynak, "ifade": "", "imza": "",
                        "anlam": str(x.get("ACIKLAMA") or "")[:400],
                        "kaynak_kolonlar": [s.strip() for s in str(x.get("KAYNAK_KOLON") or "").split(",") if s.strip()],
                        "ozet": {}, "adim": ADIM_ADI.get(kaynak, ""), "zaman": ""}
    red = list(d["red"].values()) + kural_secilmeyenler(durum)
    # Uretilip sonraki adimlarda elenenler de reddedilmis sayilir.
    for ad, e in d["elenen"].items():
        r = uretilen.pop(ad, None)
        if r is not None:
            red.append(dict(r, neden=e.get("neden") or "", eleme_adim=e.get("adim") or ""))
    imzalar = {}
    for r in list(uretilen.values()) + red:
        if r.get("imza"):
            imzalar.setdefault(r["imza"], r["ad"])
    return {"uretilen": list(uretilen.values()), "reddedilen": red,
            "adlar": {r["ad"].upper() for r in list(uretilen.values()) + red},
            "imzalar": imzalar}


def kesif_tasinacaklar(durum):
    """02.3 yeniden acildiginda listeye TASINACAK degiskenler: onceki turda
    02.3'te uretilmis, sonradan elenmemis ve ifadesi kayitli olanlar.
    [{"ad", "ifade", "gerekce"}]."""
    d = _defter(durum)
    return [{"ad": r["ad"], "ifade": r["ifade"], "gerekce": r.get("anlam") or ""}
            for r in d["uretilen"].values()
            if r.get("kaynak") == "kesif" and r.get("ifade") and r["ad"] not in d["elenen"]]


def kesif_notu(durum, sinir=BILINEN_SINIR):
    """Dil modeline giden satirlar: once reddedilenler (yeniden onerilmesi
    en olasi olanlar), sonra uretilenler. Satir: "AD = ifade | anlam"."""
    b = bilinenler(durum)

    def satir(r, ek=""):
        govde = r["ad"]
        if r.get("ifade"):
            govde += " = " + r["ifade"][:120]
        elif r.get("kaynak_kolonlar"):
            govde += " (kaynak: %s)" % ", ".join(r["kaynak_kolonlar"][:4])
        if r.get("anlam"):
            govde += " | " + r["anlam"][:100]
        return govde + ek
    red = [satir(r, " | reddedildi: %s" % (r.get("neden") or "-")[:80]) for r in b["reddedilen"]]
    ure = [satir(r) for r in b["uretilen"]]
    return red[:sinir], ure[:max(sinir - len(red), 0)]


def tekrar_mi(durum, ad, ifade, bilinen=None):
    """Oneri daha once uretilmis ya da reddedilmis mi? Doner: neden metni
    ya da ""."""
    b = bilinen or bilinenler(durum)
    if str(ad or "").upper() in b["adlar"]:
        return "aynı adla daha önce üretildi ya da reddedildi"
    onceki = b["imzalar"].get(ifade_imza(ifade))
    if onceki:
        return "aynı hesap daha önce %s adıyla üretildi ya da reddedildi" % onceki
    return ""


# ---------------------------------------------------------------------------
# DEFTERIN TAMAMI (durumdan turetilir) ve dosyaya yazim
# ---------------------------------------------------------------------------
def _anlamlar(durum):
    try:
        from fe_agent import akis_faz02
        return akis_faz02._aciklamalar(durum)      # pylint: disable=protected-access
    except Exception:           # pylint: disable=broad-except
        return {}


IV_DUZEY = ((0.02, "çok zayıf"), (0.1, "zayıf"), (0.3, "orta"), (None, "güçlü"))


def iv_duzeyi(iv):
    """IV'nin sozlu duzeyi (yaygin esikler: 0,02 / 0,1 / 0,3)."""
    if iv is None:
        return ""
    for ust, ad in IV_DUZEY:
        if ust is None or float(iv) < ust:
            return ad
    return ""


def _ham_ivler(durum):
    """{kolon: IV}: 02.2 olcumunun her kaynak kolon icin hesapladigi, hedefle
    iliski (yalniz egitim satirlari). Olcum yoksa bos."""
    g = durum.get("geleneksel") if isinstance(durum.get("geleneksel"), dict) else {}
    cikti = {}
    for kb in (g.get("katki") or {}).values():
        for k, v in ((kb or {}).get("kaynak_ivler") or {}).items():
            if v is not None:
                cikti[str(k)] = v
    return cikti


def _ham_cikarilanlar(durum):
    """{kolon: (adim, neden)}: ham kolonlarin ciktigi yer ve nedeni."""
    cikti = {}
    meta = {str(v) for v in (durum.get("meta") or {}).values() if v}
    # 02.1.2 ASAMALI DUZEN: asama onaylandikca o asamada cikan kolonlar,
    # hangi kuralda, kimin karariyla ve neden (asama_karar_kayitlari).
    asamali_tam = None
    try:
        from fe_agent import akis_faz02 as f2
        p_ = durum.get("profil") or {}
        if f2.profil_asamali(p_):
            ak = f2.asama_karar_kayitlari(durum)
            for k, r in ak["cikan"].items():
                if str(k) in meta:
                    continue
                cikti[str(k)] = ("02.1.2 Aşama %d (%s)" % (r["asama"], r["asama_adi"]),
                                 "%s: %s. %s" % (r["kural"], r["karar"], r["gerekce"]))
            asamali_tam = f2.ASAMA_SAYISI in ak["onayli"]
    except Exception:           # pylint: disable=broad-except
        asamali_tam = None
    # 02.1: uretime girmeyenler ve Çıkar denenler.
    try:
        from fe_agent import akis_faz02 as f2
        p = durum.get("profil") or {}
        t = p.get("profil_teshis") or {}
        if asamali_tam is False:
            raise LookupError("asamalar suruyor: yalniz onaylanan asamalar yazilir")
        karar = p.get("profil_karar") if isinstance(p.get("profil_karar"), dict) else {}
        neden = {}
        for anahtar, metin in (("cok_bos", "çoğu boş"), ("sabit", "hep aynı değer"),
                               ("kimlik_gibi", "numara gibi (her satırda farklı)"),
                               ("yuksek_kardinalite", "çok fazla farklı değer"),
                               ("tarih", "tarih kolonu (türevleri üretildi)"),
                               ("ayni_icerik", "başka bir kolonun aynısı")):
            for k in t.get(anahtar) or []:
                neden.setdefault(str(k), metin)
        if durum.get("updt_asama") in getattr(f2, "UPDT_ASAMALARI", ())[2:] or not f2.updt_modu(durum):
            for k in f2.kusurlu_kolonlar(durum):
                k = str(k)
                if k in meta or k in cikti:
                    continue
                cikti[k] = ("02.1", "Veri profili: " + (
                    neden.get(k) or ("kararınızla çıkarıldı" if karar.get(k) == f2.PROFIL_KARAR_CIKAR
                                     else "üretime girmez")))
    except Exception:           # pylint: disable=broad-except
        pass
    # 01.3: surec disi (haric_kolonlar; 01.2.3.1'de cikanlar ayri).
    try:
        from fe_agent.akis_durum import cikarilan_kolonlar, SPLIT_KOLON
        tanimsiz = cikarilan_kolonlar(durum)
    except Exception:           # pylint: disable=broad-except
        tanimsiz, SPLIT_KOLON = set(), "_SPLIT"
    for k in durum.get("haric_kolonlar") or []:
        k = str(k)
        if k in meta or k == SPLIT_KOLON:
            continue
        cikti[k] = (("01.2.3.1", "Tanımsız ya da bilgi taşımayan kolon (boş / tek değerli / "
                                 "sözlükte tanımı yok)") if k in tanimsiz
                    else ("01.3", "Süreç dışı bırakıldı"))
    return cikti


def _sonraki_elemeler(durum):
    """{degisken: (adim, neden)}: 03 ve 04'te elenenler (kalite, secim)."""
    cikti = {}
    kalite = durum.get("kalite") if isinstance(durum.get("kalite"), dict) else {}
    for etiket, anahtar in (("boş değer", "eksik"), ("sabit", "sabit"), ("kararsız (stabilite)", "kararsiz"),
                            ("SFA kararı", "sfa"), ("sızıntı", "sizinti")):
        for k in kalite.get(anahtar) or []:
            cikti.setdefault(str(k), ("03", "Elendi: " + etiket))
    kaynak_ad = (durum.get("baz") or {}).get("kaynak") or {}
    kaynak_ad = kaynak_ad if isinstance(kaynak_ad, dict) else {}
    secim = {}
    for r in durum.get("secim_tablo") or []:
        if isinstance(r, dict) and r.get("FEATURE"):
            ad = str(kaynak_ad.get(r["FEATURE"], r["FEATURE"]))
            if ad not in secim or (r.get("SECILDI") and not secim[ad].get("SECILDI")):
                secim[ad] = r
    for ad, r in secim.items():
        if not r.get("SECILDI"):
            cikti.setdefault(ad, ("04", "Aday sete seçilmedi: %s" % (r.get("GEREKCE") or "-")))
    return cikti


def kur(durum):
    """Defterin tamami (dict). Baz veri profili yoksa None.
    SURUM 2: "onaylanan" (o an veri setinde duran degiskenler), "reddedilen"
    (cikarilan ham kolonlar ve uretilip reddedilenler; adim ve nedeniyle) ve
    "rol" (hedef, kimlik, donem, segment: degisken degil). Her kayitta
    "aciklama" (sozluk aciklamasi / uretilenin anlami) ve "ozet" (tip, satir,
    bos adedi ve orani, tekil, en sik degerler, min, medyan, ortalama, max).
    02.1.2 asamalari onaylandikca kolonun o asamalardaki kararlari
    "kararlar" alanina yazilir (kural, karar, karari veren, gerekce)."""
    profil = durum.get("profil") or {}
    ham = [k for k in (profil.get("kolon_ozet") or []) if isinstance(k, dict) and k.get("ad") is not None]
    if not ham:
        return None
    anlam = _anlamlar(durum)
    yeni_ad = durum.get("kolon_yeni_ad") if isinstance(durum.get("kolon_yeni_ad"), dict) else {}
    meta = {str(v): k for k, v in (durum.get("meta") or {}).items() if v}
    rol_adi = {"target": "hedef", "id": "kimlik", "donem": "dönem", "segment": "segment"}
    ham_cikan = _ham_cikarilanlar(durum)
    ist = istatistik_oku(durum)
    ivler = _ham_ivler(durum)
    sonra = _sonraki_elemeler(durum)
    b = bilinenler(durum)
    try:
        from fe_agent import akis_faz02 as f2
        asama = f2.asama_karar_kayitlari(durum)
        asama_adlari = [{"no": x["no"], "ad": x["ad"], "onayli": x["no"] in asama["onayli"]}
                        for x in f2.PROFIL_ASAMALARI] if f2.profil_asamali(profil) else []
    except Exception:           # pylint: disable=broad-except
        asama, asama_adlari = {"onayli": [], "acik": 0, "cikan": {}, "kararlar": {}}, []
    onaylanan, reddedilen, rol = [], [], []
    ham_adlar = set()
    for kp in ham:
        eski = str(kp["ad"])
        ad = str(yeni_ad.get(eski) or eski)
        ham_adlar |= {eski, ad}
        kayit = {"ad": ad, "kaynak": "ham", "kaynak_adi": KAYNAK_ADI["ham"],
                 "aciklama": str(anlam.get(ad) or anlam.get(eski) or "")[:600],
                 "ozet": _profil_ozeti(kp)}
        ek_ist = ist.get(ad) or ist.get(eski)
        if isinstance(ek_ist, dict) and not kayit["ozet"].get("gizli"):
            # Yuzdelikler, std ve aykiri degerler (02.2 acilirken tablodan hesaplandi)
            for alan, v in ek_ist.items():
                kayit["ozet"].setdefault(alan, v)
            if kayit["ozet"].get("tekrar_oran") is not None and kayit["ozet"].get("satir"):
                kayit["ozet"].setdefault("tekrar_adet", int(round(kayit["ozet"]["tekrar_oran"] * kayit["ozet"]["satir"])))
        iv_ = ivler.get(ad, ivler.get(eski))
        if iv_ is not None:
            # BASIT ANALIZ: hedefle iliski (IV; 02.2'de, egitim satirlarinda hesaplandi).
            kayit["analiz"] = {"hedefle_iliski_iv": iv_, "duzey": iv_duzeyi(iv_)}
        if ad != eski:
            kayit["eski_ad"] = eski
        k21 = asama["kararlar"].get(ad) or asama["kararlar"].get(eski)
        if k21:
            kayit["kararlar"] = k21
        if eski in meta or ad in meta:
            kayit["rol"] = rol_adi.get(meta.get(eski) or meta.get(ad), "")
            rol.append(kayit)
            continue
        yer = ham_cikan.get(eski) or ham_cikan.get(ad) or sonra.get(ad) or sonra.get(eski)
        if yer:
            kayit["adim"], kayit["neden"] = yer
            reddedilen.append(kayit)
        else:
            onaylanan.append(kayit)

    def uretilen_kaydi(r):
        k_ = {"ad": r["ad"], "kaynak": r.get("kaynak") or "", "kaynak_adi": KAYNAK_ADI.get(r.get("kaynak"), ""),
              "aciklama": r.get("anlam") or "", "ifade": r.get("ifade") or "",
              "kaynak_kolonlar": r.get("kaynak_kolonlar") or [], "ozet": r.get("ozet") or {},
              "uretildigi_adim": r.get("adim") or ""}
        for alan in ("islem", "hesap", "kod_satiri", "aciklama_yazan", "olcum"):
            if r.get(alan):
                k_[alan] = r[alan]
        iv_ = (r.get("olcum") or {}).get("iv") if isinstance(r.get("olcum"), dict) else None
        if iv_ is not None:
            k_["analiz"] = {"hedefle_iliski_iv": iv_, "duzey": iv_duzeyi(iv_)}
            if (r.get("olcum") or {}).get("sonuc"):
                k_["analiz"]["modele_katki"] = r["olcum"]["sonuc"]
        return k_
    for r in b["uretilen"]:
        if r["ad"] in ham_adlar:
            continue
        kayit = uretilen_kaydi(r)
        yer = sonra.get(r["ad"])
        if yer:
            kayit["adim"], kayit["neden"] = yer
            reddedilen.append(kayit)
        else:
            onaylanan.append(kayit)
    for r in b["reddedilen"]:
        kayit = uretilen_kaydi(r)
        kayit["adim"], kayit["neden"] = r.get("eleme_adim") or r.get("adim") or "", r.get("neden") or ""
        if r.get("olcum"):
            kayit["olcum"] = r["olcum"]
        reddedilen.append(kayit)

    def say(liste, kaynak):
        return sum(1 for x in liste if x.get("kaynak") == kaynak)
    return {
        "surum": DEFTER_SURUMU,
        "tanim": "Değişken defteri. onaylanan: şu an veri setinde duran değişkenler (ham ve üretilen). "
                 "reddedilen: çalışma boyunca çıkarılan ham kolonlar ve üretilip reddedilen değişkenler; "
                 "hangi adımda ve neden. rol: hedef, kimlik, dönem ve segment kolonları (değişken değildir). "
                 "Her adım ve 02.1.2'nin her aşaması onaylandıkça yeniden yazılır. "
                 "Her kayıtta: aciklama (sözlük açıklaması; üretilende dil modelinin yazdığı anlam ve kodun "
                 "kesin tanımı), ozet (tip; satir: toplam satır; dolu; bos_adet ve bos_oran; tekil: farklı "
                 "değer sayısı; tekrar_adet ve tekrar_oran; en sık değerler; sayısalda ortalama, std, min, p1, "
                 "p5, p25, medyan, p75, p95, p99, max ve aykırı değerler: aykiri_alt_sinir, aykiri_ust_sinir, "
                 "aykiri_alt_adet, aykiri_ust_adet, aykiri_adet, aykiri_en_kucuk, aykiri_en_buyuk; aykırı "
                 "değer çeyrekler arası açıklığın 1,5 katından uzak olandır; kapsam: özetin hangi satırlardan "
                 "hesaplandığı), analiz (hedefle ilişki: IV ve düzeyi; üretilende modele katkının sonucu). "
                 "Üretilende ve 02.2'de ölçülüp üretilmeyen her aday kolonda ayrıca: islem (dönüşümün adı), "
                 "hesap (kodun kesin tanımı), kod_satiri (FORMÜL: kolonu üreten kod), kaynak_kolonlar ve olcum "
                 "(kodun ölçtüğü sayılar: kendi kaynak kolonlarıyla, bütün kolonlarla aynı modelde, sağlamlık). "
                 "ÖĞRENİLEN HER DEĞER (dilim sınırı, risk puanı haritası, küme merkezi, kategori ortalaması, "
                 "yüzdelik, izolasyon ormanı) YALNIZ EĞİTİM satırlarından hesaplanır ve formülün içinde sabit "
                 "olarak yazılıdır; Test, Doğrulama ve OOT satırlarına aynı formül uygulanır. Ölçümler de "
                 "yalnız eğitim satırlarında yapılır.",
        "veri_seti": durum.get("veri_seti"),
        "hedef": (durum.get("meta") or {}).get("target"),
        "guncelleme": _simdi(),
        "asama": durum.get("updt_asama") or "",
        # 02.1.2 asamalari: hangileri onaylandi (kararlari deftere islendi).
        "profil_asamalari": asama_adlari,
        "sayim": {"onaylanan": len(onaylanan), "reddedilen": len(reddedilen), "rol": len(rol),
                  "onaylanan_ham": say(onaylanan, "ham"),
                  "onaylanan_uretilen": len(onaylanan) - say(onaylanan, "ham"),
                  "reddedilen_ham": say(reddedilen, "ham"),
                  "reddedilen_uretilen": len(reddedilen) - say(reddedilen, "ham")},
        "onaylanan": onaylanan,
        "reddedilen": reddedilen,
        "rol": rol,
    }


def dosya_yolu(durum):
    from fe_agent.akis_faz01 import amp_klasor_adi
    return "/%s/%s" % (str(amp_klasor_adi(durum)).strip("/"), DEFTER_DOSYA)


def guncelle(durum):
    """Defteri kurar ve calisma klasorune yazar. Doner: (yol, sayim) ya da
    (None, None) (baz veri profili henuz yok). Icerik degismediyse yazmaz."""
    # Uretilen degiskenlerden sonraki adimlarda elenenler kalici kayda.
    try:
        d = _defter(durum)
        for ad, (adim, neden) in _sonraki_elemeler(durum).items():
            if ad in d["uretilen"]:
                d["elenen"][ad] = {"adim": adim, "neden": neden}
    except Exception:           # pylint: disable=broad-except
        pass
    defter = kur(durum)
    if defter is None:
        return None, None
    govde = dict(defter)
    govde.pop("guncelleme", None)
    imza = hashlib.md5(json.dumps(govde, ensure_ascii=False, sort_keys=True,
                                  default=str).encode("utf-8")).hexdigest()
    yol = dosya_yolu(durum)
    if durum.get("_defter_imza") == imza:
        return yol, defter["sayim"]
    from fe_agent.akis_durum import _folder
    _folder().upload_stream(yol, json.dumps(defter, ensure_ascii=False, indent=1, default=str).encode("utf-8"))
    durum["_defter_imza"] = imza
    durum["defter_dosya"] = {"yol": yol, "sayim": defter["sayim"], "zaman": defter["guncelleme"]}
    return yol, defter["sayim"]
