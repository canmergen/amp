# -*- coding: utf-8 -*-
"""fe_agent/baz_denetim.py - BAZ TABLONUN SON DENETIMI: tablo olustuktan sonra KODLA yapilan testler ve dil modelinin yorumu.

NEDEN
  Adimlar tek tek denetlenir (fe_agent/adim_birlestirme.py); ama modele girecek olan SON tablodur. Bu dosya son tabloya
  bakar: «cift dikis»in ikinci dikisi. Butun sayilar burada hesaplanir; dil modeli yalniz bu sonuclari YORUMLAR.

TESTLER (olc)
  1) SATIR = TEKIL KIMLIK. Baz tablonun her satiri bir gozlem olmali. Kimlik kolonlari adimlarin yapisindan bulunur
     (anahtar): son adim ozetlemeyse «anahtar»i; birlestirmeyse SOL kaynaginin kimligi (sag kaynak anahtarda tekil
     degilse satirlar COGALIR: bu test onu yakalar); duzeltmede tekillestirme anahtari; ham tabloda iskeletin anahtari
     ve gozlem tarihi, yoksa «Tekil Kimlik» (ve «Donem») rolleri.
  2) URETILEN DEGISKENLER (tek tek): hep bos; hep 0; hic degismeyen (tek deger); birbirinin AYNISI olan degiskenler.
  3) TUTARLILIK (degiskenler arasi; kurallar tarifin YAPISINDAN turetilir, ada bakilmaz):
       - SUZGEC: suzgecli deger suzgecsizi asamaz (adet, dolu, gun, ay, farkli deger sayisi; en buyuk / en kucuk).
       - PENCERE: dar pencerenin degeri onu kapsayan genis pencereyi asamaz (ayni olcu, ayni suzgec).
       - TOPLAM: ardisik iki gun penceresinin toplami ikisini kapsayan pencereye ESIT olmali (adet, dolu, toplam, gun).
     Bozulan kural, uretimde ya da birlestirmede bir hata oldugunu gosterir (olmamasi gerekir).

KAPSAM
  Tablo bellekteyse (kucuk sonuc) TAMAMI; degilse yazilan veri setinin ILK satirlari (en cok OKUNAN_SATIR satir ve
  OKUNAN_HUCRE hucre: 1.000 kolonlu tabloda 10.000 satir; mesajda yazar). Satir =
  tekil kimlik testi buyuk tabloda da TAMAMINDA yapilir (veritabaninda sorguyla; Spark'ta isin icinde).

Bu dosya tabloyu DEGISTIRMEZ; yalniz olcer.
"""
import re
import time

from fe_agent.akis_durum import AdimHatasi

OKUNAN_SATIR = 50000            # buyuk tabloda degisken testleri icin okunan en cok satir
OKUNAN_HUCRE = 10000000         # ... ve en cok hucre (satir x kolon): cok kolonlu tabloda daha az satir okunur (webapp bellegi)
OKUNAN_EN_AZ = 1000
AD_EN_COK = 12                  # sonucta adiyla tutulan en cok degisken / kural (sayilar tamdir)
SAYAC = ("adet", "dolu", "gun", "hafta", "ay", "tekil", "kt_say", "kt_yeni", "kt_enb", "kt_tekrar", "kt_karsi", "gn_enb", "gn_cift", "tk_enb", "mt_dolu", "mt_tekil", "mt_tekrar", "mt_rakam",
         "vr_say", "vr_tekrar", "vr_yeni", "vr_ortak")        # satir kumesi BUYUDUKCE azalmayan olculer
TOPLANAN = ("adet", "dolu", "toplam", "gun")            # AYRIK gun pencerelerinde toplanabilen olculer
YAKINLIK = 1e-6


# ===========================================================================
# 1) KIMLIK: baz tablonun satirini tekil kilmasi gereken kolonlar
# ===========================================================================
def anahtar(veri, ref):
    """(kolonlar | None, neden). kolonlar: baz tablodaki adlariyla."""
    from fe_agent import adim_birlestirme as B
    from fe_agent import kaynak_sayfa as ks
    bellek = {}

    def bul(r):
        if r["tur"] == "tablo":
            t = (veri.get("tablo") or {}).get(r["ad"]) or {}
            isk = veri.get("iskelet") if isinstance(veri.get("iskelet"), dict) else {}
            if isk.get("tablo") == r["ad"] and isk.get("anahtar"):
                return list(isk["anahtar"]) + ([isk["tarih"]] if isk.get("tarih") and isk["tarih"] not in isk["anahtar"] else [])
            rl = ks.roller(t)
            kimlik = list(rl["kimlik"]["kolonlar"])
            return (kimlik + [k for k in rl["donem"]["kolonlar"] if k not in kimlik]) if kimlik else None
        adim = B._adim(veri, r["id"])
        tip = B._tip(adim)
        cikti = B.cikti_kolonlari(veri, adim, bellek)
        if tip == "ozetle":
            return list(adim["anahtar"])
        if tip == "duzelt":
            tekil = adim.get("tekil") if isinstance(adim.get("tekil"), dict) else None
            if tekil and not tekil.get("anahtar"):
                return [c for c, _tr, _k in cikti]          # birebir ayni satirlar teke indi: ciktinin BUTUN kolonlari birlikte tekildir
            alt = list(tekil["anahtar"]) if tekil and tekil.get("anahtar") else bul(adim["kaynak"])
            taraf = "K"
        elif adim.get("tur") == "altalta":
            return None                                     # (alt alta eklemede tekil anahtar bilinmez)
        elif adim.get("tur") == "capraz":
            # CAPRAZ birlestirme (kimlik x donem izgarasi): anahtar = solun anahtari + sagin anahtari
            sol_, sag_ = bul(adim["sol"]), bul(adim["sag"])
            esl = dict((kaynak, c) for c, tr, kaynak in cikti if tr == "L")
            esr = dict((kaynak, c) for c, tr, kaynak in cikti if tr == "R")
            if not sol_ or not sag_ or not all(k in esl for k in sol_) or not all(k in esr for k in sag_):
                return None
            return [esl[k] for k in sol_] + [esr[k] for k in sag_]
        else:
            alt, taraf = bul(adim["sol"]), "L"
        if not alt:
            return None
        es = dict((kaynak, c) for c, tr, kaynak in cikti if tr == taraf)
        return [es[k] for k in alt] if all(k in es for k in alt) else None
    try:
        kolonlar = bul(ref)
    except (AdimHatasi, KeyError, TypeError):
        kolonlar = None
    if not kolonlar:
        return None, "Kimlik kolonu belirlenemedi: iskelet tablosunda «Tekil Kimlik» rolünü seçin ya da iskeleti tanımlayın."
    return kolonlar, ""


# ===========================================================================
# 2) URETILEN DEGISKENLERIN YAPISI ve ondan turetilen TUTARLILIK KURALLARI
# ===========================================================================
def degisken_bilgisi(veri, ref, kolonlar):
    """{baz kolonu: {"adim", "islev", "kolon", "dilim": frozenset, "p": (birim, bas, bit) | None}} (yalniz ozetleme
    adimlarinin URETTIGI degiskenler; birlestirmede adi degisenler baz tablodaki adiyla)."""
    from fe_agent import adim_birlestirme as B
    from fe_agent import adim_donusum as donusum
    bellek, ozellik, cikti = {}, {}, {}

    def bul(r, kolon):
        if r["tur"] == "tablo":
            return None
        adim = B._adim(veri, r["id"])
        for c, taraf, kaynak in B.cikti_kolonlari(veri, adim, bellek):
            if c != kolon:
                continue
            if taraf != "F":
                return bul(adim["sol"] if taraf == "L" else adim["sag"] if taraf == "R" else adim["kaynak"], kaynak)
            if B._tip(adim) != "ozetle":
                return None
            if adim["id"] not in ozellik:
                ozellik[adim["id"]] = dict((o["ad"], o) for o in donusum.ozellikler(adim))
            o = ozellik[adim["id"]].get(kolon)
            if not o:
                return None
            if o.get("dilimler") is not None:           # genis tarif
                boyutlar = adim["tarif"]["boyutlar"]
                dilim = frozenset((next(i for i, b in enumerate(boyutlar) if b is bb), d["kod"]) for bb, d in o["dilimler"])
                p = o.get("p")
                p = (p["birim"], int(p["bas"]), int(p["bit"])) if p else None
            else:                                       # eski bicim: deger kirilimi ve «son N ay / gun»
                dilim = frozenset([("kirilim", str(o["deger"]))]) if o.get("deger") is not None else frozenset()
                p = ("ay", 1, int(o["pencere"])) if o.get("pencere") else ("gun", 1, int(o["pencere_gun"])) if o.get("pencere_gun") else None
            return {"adim": adim["id"], "islev": o["islev"], "kolon": o.get("kolon") or "", "dilim": dilim, "p": p}
        return None
    for k in kolonlar:
        try:
            b = bul(ref, k)
        except (AdimHatasi, KeyError, StopIteration):
            b = None
        if b:
            cikti[k] = b
    return cikti


def kurallar(bilgi):
    """Yapidan turetilen tutarlilik kurallari: [{"tur": "suzgec" | "pencere" | "toplam", "kucuk", "buyuk", "yon",
    "parcalar"}]. suzgec / pencere: kucuk <= buyuk (yon "<="; en kucuk degerde ">="). toplam: parcalar toplami = buyuk."""
    grup = {}
    for ad, b in bilgi.items():
        grup.setdefault((b["adim"], b["islev"], b["kolon"]), {})[(b["dilim"], b["p"])] = ad
    cikti = []
    for (_adim, islev, _kolon), g in grup.items():
        yon = "<=" if islev in SAYAC or islev == "enb" else ">=" if islev == "enk" else None
        pencereler = sorted(set(p for _d, p in g if p))
        for (dilim, p), ad in g.items():
            if yon and not (p and p[0] == "islem"):             # (son N islemde gecmez: son 5 GIDEN islem, son 5 islemin alt kumesi degildir)
                for oge in dilim:                               # SUZGEC: bir suzgeci kaldirinca kume buyur
                    ust = g.get((dilim - frozenset([oge]), p))
                    if ust:
                        cikti.append({"tur": "suzgec", "kucuk": ad, "buyuk": ust, "yon": yon})
            if yon and p:
                for q in pencereler:                            # PENCERE: p, q'nun icinde
                    if q != p and q[0] == p[0] and q[1] <= p[1] and p[2] <= q[2] and (dilim, q) in g:
                        cikti.append({"tur": "pencere", "kucuk": ad, "buyuk": g[(dilim, q)], "yon": yon})
            if islev in TOPLANAN and p and p[0] == "gun":
                for q in pencereler:                            # TOPLAM: [a, b] + [b + 1, c] = [a, c]
                    if q[0] == "gun" and q[1] == p[2] + 1:
                        butun = ("gun", p[1], q[2])
                        if (dilim, q) in g and (dilim, butun) in g:
                            cikti.append({"tur": "toplam", "parcalar": [ad, g[(dilim, q)]], "buyuk": g[(dilim, butun)]})
    return cikti


# ===========================================================================
# 3) OLCUM (pandas)
# ===========================================================================
def olc(df, kimlik, bilgi, tam=True, satir=None, tam_tekil=None):
    """df: baz tablo (tamami ya da ilk satirlari). kimlik: kolonlar | None. bilgi: degisken_bilgisi. tam: df tablonun
    tamami mi. satir / tam_tekil: tablonun TAMAMININ satir ve tekil kimlik sayisi (df ornekse; yoksa None).
    Doner: {"kapsam", "tekil", "degisken", "tutarlilik"}."""
    import numpy as np
    import pandas as pd
    okunan = int(len(df))
    sonuc = {"zaman": time.time(), "kapsam": {"tam": bool(tam), "okunan": okunan, "satir": int(satir) if satir is not None else okunan}}
    # --- satir = tekil kimlik
    if not kimlik or any(k not in df.columns for k in kimlik):
        sonuc["tekil"] = {"durum": "yok", "kolonlar": list(kimlik or []), "satir": None, "tekil": None, "tam": False}
    else:
        if tam:
            n, t, tam_ = okunan, int(len(df.drop_duplicates(subset=list(kimlik)))), True
        elif tam_tekil is not None and satir is not None:
            n, t, tam_ = int(satir), int(tam_tekil), True
        else:
            n, t, tam_ = okunan, int(len(df.drop_duplicates(subset=list(kimlik)))), False
        bos = int(df[list(kimlik)].isna().any(axis=1).sum())
        sonuc["tekil"] = {"durum": "tamam" if n == t else "bozuk", "kolonlar": list(kimlik), "satir": n, "tekil": t, "fazla": n - t,
                          "bos_kimlik": bos, "tam": tam_}
    # --- uretilen degiskenler tek tek
    uretilen = [k for k in df.columns if k in bilgi]
    bos, sifir, sabit, imza = [], [], [], {}
    for k in uretilen:
        s = pd.to_numeric(df[k], errors="coerce")
        dolu = s.dropna()
        if not len(dolu):
            bos.append(k)
            continue
        if float(dolu.abs().max()) == 0.0:
            sifir.append(k)
        elif dolu.nunique() == 1 and len(dolu) == okunan:
            sabit.append(k)
        if okunan:
            imza.setdefault(pd.util.hash_pandas_object(s.round(9), index=False).sum(), []).append(k)
    ayni = []
    for adlar in imza.values():                 # ayni ozet: gercekten esit mi (ozet carpismasina karsi)
        kalan = [a for a in adlar if a not in sifir]
        while len(kalan) > 1:
            ilk = pd.to_numeric(df[kalan[0]], errors="coerce")
            es = [a for a in kalan[1:] if pd.to_numeric(df[a], errors="coerce").equals(ilk)]
            if es:
                ayni.append([kalan[0]] + es)
            kalan = [a for a in kalan[1:] if a not in es]
    sonuc["degisken"] = {"toplam": len(uretilen), "bos": len(bos), "bos_ad": bos[:AD_EN_COK], "sifir": len(sifir), "sifir_ad": sifir[:AD_EN_COK],
                         "sabit": len(sabit), "sabit_ad": sabit[:AD_EN_COK], "ayni": len(ayni), "ayni_ad": [g[:6] for g in ayni[:AD_EN_COK]]}
    # --- tutarlilik
    liste, bozuk = kurallar(dict((k, bilgi[k]) for k in uretilen)), []
    sayim = {"suzgec": 0, "pencere": 0, "toplam": 0}
    onbellek = {}

    def sayi(k):
        if k not in onbellek:
            onbellek[k] = pd.to_numeric(df[k], errors="coerce").to_numpy(dtype="float64")
        return onbellek[k]
    for kr in liste:
        sayim[kr["tur"]] += 1
        b = sayi(kr["buyuk"])
        if kr["tur"] == "toplam":
            a = sum(np.nan_to_num(sayi(p)) for p in kr["parcalar"])
            kotu = np.abs(a - np.nan_to_num(b)) > YAKINLIK * np.maximum(1.0, np.abs(np.nan_to_num(b)))
            metin = "%s = %s" % (" + ".join(kr["parcalar"]), kr["buyuk"])
        else:
            a = sayi(kr["kucuk"])
            ikisi = ~np.isnan(a) & ~np.isnan(b)
            kotu = ikisi & ((a > b + YAKINLIK) if kr["yon"] == "<=" else (a < b - YAKINLIK))
            metin = "%s %s %s" % (kr["kucuk"], kr["yon"], kr["buyuk"])
        n = int(kotu.sum())
        if n:
            bozuk.append({"tur": kr["tur"], "kural": metin, "satir": n})
    bozuk.sort(key=lambda x: -x["satir"])
    sonuc["tutarlilik"] = {"denenen": len(liste), "tur": sayim, "bozuk": len(bozuk), "bozuk_liste": bozuk[:AD_EN_COK]}
    return sonuc


def durum(sonuc):
    """"tamam" (hicbir sorun yok) | "bak" (bakilmasi gereken var) | "hata" (olmamasi gereken var)."""
    if (sonuc.get("tekil") or {}).get("durum") == "bozuk" or (sonuc.get("tutarlilik") or {}).get("bozuk"):
        return "hata"
    d = sonuc.get("degisken") or {}
    if (sonuc.get("tekil") or {}).get("durum") == "yok" or d.get("bos") or d.get("sifir") or d.get("sabit") or d.get("ayni"):
        return "bak"
    return "tamam"


# ===========================================================================
# 4) METIN (mesajda ve dil modeline giden; sayilar buradan)
# ===========================================================================
def _sayi(v):
    return ("{:,}".format(int(v))).replace(",", ".")


def _adlar(adlar, toplam):
    return ", ".join(adlar) + (" ve %s tane daha" % _sayi(toplam - len(adlar)) if toplam > len(adlar) else "")


def satirlar(sonuc):
    """Son denetimin okunur satirlari (mesaja yazilir; dil modeline de bunlar gider)."""
    kp, tk, dg, tt = sonuc["kapsam"], sonuc["tekil"], sonuc["degisken"], sonuc["tutarlilik"]
    kapsam = "tablonun tamamı (%s satır)" % _sayi(kp["okunan"]) if kp["tam"] else "ilk %s satır (tablo %s satır)" % (_sayi(kp["okunan"]), _sayi(kp["satir"]))
    s = ["  Değişken testlerinin kapsamı : %s" % kapsam]
    if tk["durum"] == "yok":
        s.append("  Satır = tekil kimlik : denetlenemedi (kimlik kolonu belirlenemedi; iskelet tablosunda «Tekil Kimlik» rolünü seçin)")
    else:
        nerede = "tablonun tamamında" if tk["tam"] else "okunan satırlarda"
        if tk["durum"] == "tamam":
            s.append("  Satır = tekil kimlik : Evet (%s; %s satır, %s tekil %s)" % (nerede, _sayi(tk["satir"]), _sayi(tk["tekil"]), " + ".join(tk["kolonlar"])))
        else:
            s.append("  Satır = tekil kimlik : HAYIR (%s; %s satır, %s tekil %s; %s satır fazla). Bir birleştirmede sağ kaynak anahtarda "
                     "tekil değil ya da kaynak tablo kimlikte tekrar ediyor." % (nerede, _sayi(tk["satir"]), _sayi(tk["tekil"]), " + ".join(tk["kolonlar"]), _sayi(tk["fazla"])))
        if tk.get("bos_kimlik"):
            s.append("  Kimliği boş satır : %s (okunan satırlarda)" % _sayi(tk["bos_kimlik"]))
    s.append("  Üretilen değişken : %s" % _sayi(dg["toplam"]))
    if dg["toplam"]:
        for kod, ad in (("bos", "Hep boş değişken"), ("sifir", "Hep 0 değişken"), ("sabit", "Hiç değişmeyen değişken")):
            s.append("  %s : %s" % (ad, ("%s (%s)" % (_sayi(dg[kod]), _adlar(dg[kod + "_ad"], dg[kod]))) if dg[kod] else "Yok"))
        s.append("  Birbirinin aynısı değişken : %s" % (("%s grup (%s)" % (_sayi(dg["ayni"]), "; ".join(" = ".join(g) for g in dg["ayni_ad"][:4]))) if dg["ayni"] else "Yok"))
        if tt["denenen"]:
            s.append("  Tutarlılık kuralı : %s denendi (süzgeç %s, pencere %s, toplam %s); bozulan %s"
                     % (_sayi(tt["denenen"]), _sayi(tt["tur"]["suzgec"]), _sayi(tt["tur"]["pencere"]), _sayi(tt["tur"]["toplam"]), _sayi(tt["bozuk"]) if tt["bozuk"] else "Yok"))
            for b in tt["bozuk_liste"][:6]:
                s.append("    Bozulan: %s (%s satırda)" % (b["kural"], _sayi(b["satir"])))
        else:
            s.append("  Tutarlılık kuralı : Yok (tarifte birbirini kapsayan süzgeç ya da pencere yok)")
    return s


def _sayisiz(metin, kaynak):
    """Kaynakta GECMEYEN bir sayi iceren cumleyi atar (dil modeli sayi yazmaz)."""
    bilinen = set(re.findall(r"\d+(?:[.,]\d+)*", str(kaynak)))
    cumleler = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", str(metin or "")).strip())
    return " ".join(c for c in cumleler if c and all(x in bilinen for x in re.findall(r"\d+(?:[.,]\d+)*", c)))


def yorumlat(sonuc, tarif_metni=""):
    """Dil modelinin yorumu ("" = alinamadi). Yalniz satirlar() ciktisini gorur; verilmeyen sayi iceren cumlesi atilir."""
    from fe_agent import llm as llm_mod
    metin = "\n".join(satirlar(sonuc))
    veri = ("BAZ TABLOYU KURAN ADIMLAR:\n%s\n\n" % tarif_metni if tarif_metni else "") + "SON DENETİM (sistem hesapladı):\n" + metin
    try:
        yorum, _hata = llm_mod.baz_denetim_yorum(veri)
    except Exception:           # pylint: disable=broad-except
        return ""
    return _sayisiz(yorum, veri)[:1200] if yorum else ""


# ===========================================================================
# 5) BAZ TABLO OLUSTUKTAN SONRA
# ===========================================================================
def okunacak_satir(kolon):
    """Buyuk tabloda degisken testleri icin okunacak satir: OKUNAN_SATIR'i ve OKUNAN_HUCRE'yi asmaz."""
    return max(OKUNAN_EN_AZ, min(OKUNAN_SATIR, OKUNAN_HUCRE // max(1, int(kolon))))


def tam_tekil_sql(tarif, kimlik):
    """Veritabani yolunda TABLONUN TAMAMINDA tekil kimlik sayisi (sorgu veritabaninda calisir). Olmazsa None."""
    from fe_agent import adim_birlestirme as B
    from fe_agent import sunucu_tablo
    try:
        kolonlar = ", ".join(B._guvenli(k) for k in kimlik)
        df = sunucu_tablo._calistir(tarif["baglanti"], "SELECT COUNT(*) FROM (SELECT %s FROM (\n%s\n) S GROUP BY %s) G" % (kolonlar, tarif["sorgu"], kolonlar))
        return B._tam(df.iloc[0, 0])
    except Exception:           # pylint: disable=broad-except
        return None


def calistir(veri, tarif, baz, ozet, oku, yorum=True):
    """baz: bellekteki tablo | None. ozet: {"satir", "kolon", "yol", "tekil"?}. oku(n): yazilan veri setinin ilk n satiri.
    Doner: sonuc (olc + "durum", "satirlar", "yorum"). Hata olursa {"hata": metin} (baz tablo yine olusmustur)."""
    try:
        kimlik, _neden = anahtar(veri, tarif["ref"])
        bilgi = degisken_bilgisi(veri, tarif["ref"], tarif["kolonlar"])
        if baz is not None:
            sonuc = olc(baz, kimlik, bilgi, tam=True)
        else:
            df = oku(okunacak_satir(len(tarif["kolonlar"])))
            tam = int(len(df)) >= int(ozet.get("satir") or 0)
            tekil = ozet.get("tekil")
            if tekil is None and kimlik and not tam and tarif.get("tur") == "veritabanı":
                tekil = tam_tekil_sql(tarif, kimlik)
            sonuc = olc(df, kimlik, bilgi, tam=tam, satir=ozet.get("satir"), tam_tekil=tekil)
        sonuc["durum"] = durum(sonuc)
        sonuc["satirlar"] = satirlar(sonuc)
        sonuc["yorum"] = yorumlat(sonuc, "\n".join(tarif.get("adim_metni") or [])) if yorum else ""
        return sonuc
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("baz tablonun son denetimi yapılamadı: %s" % traceback.format_exc()[-1500:], flush=True)
        return {"hata": re.sub(r"\s+", " ", str(e))[:300] or e.__class__.__name__}
