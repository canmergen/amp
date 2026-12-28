# -*- coding: utf-8 -*-
"""fe_agent/metin_tema.py - SERBEST METIN KOLONUNDAN KONULAR (tema): aciklama kolonunda ne yaziyor, hangi amacla.

NEDEN
  Islem aciklamasi gibi serbest metin kolonlari modele dogrudan giremez; ama icinde islemin AMACI yazar (kira, maas,
  borc, kripto ...). Tablo milyarlarca satir olabilir: satirlar dil modeline VERILMEZ. Iki adim:

  1) KOD SAYAR (say): metin sadelesir (buyuk harf, Turkce harf sade, noktalama bosluk; RAKAM iceren sozcukler atilir),
     sozcuklere ayrilir. Her sozcuk, ikili sozcuk obegi ve aciklamanin TAMAMI icin kac SATIRDA ve kac FARKLI KIMLIKTE
     gectigi sayilir. Az kimlikte gecenler (EN_AZ_KIMLIK) listeye GIRMEZ: tek kisiye ozel yazilar, adlar, hesap
     numaralari dil modeline gitmez. Sayim tablonun bir bolumunden yapilir (orneklem veri seti varsa o, yoksa ilk
     satirlar): sik gecen sozcukler orneklemde de ayni cikar.
  2) DIL MODELI yalniz bu SOZCUK LISTESINI gorur ve KONULARA ayirir (llm.metin_tema_oner): her konu, o konuyu anlatan
     sozcuklerdir. Anlami cikarilamayan / rastgele yazilmis sozcukleri «anlamsiz» diye ayirir; kisi adlarini konu yapmaz.
     Dil modelinin yazdigi her sozcuk KODLA dogrulanir (listedeki bir sozcugun basi olmali; degilse atilir).

  Sonra KOD OLCER (kapsam): her konuya ornekte kac satir ve kac kimlik dusuyor; hicbir konuya girmeyen dolu aciklama
  kac satir ve onlarda en sik gecen sozcukler neler (ikinci turda dil modeli eksik konuyu bunlardan tamamlar).

  Konular ozetleme adiminda «metin iceriyor» suzgec boyutuna yazilir (fe_agent/degisken_uretim.py): konu x pencere x olcu
  degiskenleri tablonun TAMAMINDAN, tek gecisle uretilir. «Hicbir konuya girmeyen» ayrica bir dilimdir.

DIL MODELI SAYI YAZMAZ: butun sayilar bu dosyada hesaplanir; yorumunda verilmeyen sayi gecen cumle atilir.

IKI YOL (baslat(..., yol=)):
  "dil"    : yukaridaki gibi (kod sayar, dil modeli konulara ayirir, kod dogrular ve olcer). Tabloya ozgu konulari bulur.
  "sozluk" : dil modeli KULLANILMAZ. HAZIR_KONULAR'daki (odeme aciklamalarinda sik gecen amaclar) sozcuklerden sayim listesinde
             GERCEKTEN gecenler konu olur (ayni dogrulama: temizle). Dil modeline ulasilamadiginda ya da hizli bir ilk tur icin.
  Kayitta "yol" alani hangisiyle cikarildigini soyler.
"""
import re
import threading
import time

from fe_agent.akis_durum import AdimHatasi

EN_AZ_KIMLIK = 5            # sozcuk / aciklama en az bu kadar FARKLI kimlikte (kimlik yoksa satirda) gecmeli
OKUNAN_SATIR = 300000       # sayim icin okunan en cok satir
SOZCUK_EN_COK = 500         # dil modeline giden en cok sozcuk
IKILI_EN_COK = 150
METIN_EN_COK = 250
KAPSAM_DISI_EN_COK = 60
TEMA_EN_COK = 30
TEMA_SOZCUK_EN_COK = 40
NOT_EN_COK = 8
NOT_EN_UZUN = 2000
# HAZIR SOZLUK: konu -> sozcuk BASLARI (sade yazim; eslesme sozcugun basindandir: «KIRA», «KIRASI»ni da bulur). Kisa ve baska
# anlama gelen kokler (MAL, OTO, TUR, DIS ...) bilerek yok. Listede olmasi yetmez: sozcuk sayim listesinde gecmiyorsa atilir.
HAZIR_KONULAR = (
    ("Kira", ("KIRA",)), ("Aidat", ("AIDAT", "APARTMAN")),
    ("Fatura", ("FATURA", "ELEKTRIK", "DOGALGAZ", "INTERNET", "TELEFON", "ABONELIK")),
    ("Maaş ve ücret", ("MAAS", "UCRET", "HAKEDIS", "BORDRO", "MESAI", "YEVMIYE")),
    ("Borç ve taksit", ("BORC", "ODUNC", "SENET", "TAKSIT")),
    ("Aile", ("HARCLIK", "ANNE", "BABA", "KARDES", "ESIME", "OGLUM", "KIZIM", "AILE", "NAFAKA", "COCUK")),
    ("Eğitim", ("OKUL", "KURS", "EGITIM", "DERSHANE", "UNIVERSITE", "KRES", "OGRENIM", "BURS")),
    ("Sağlık", ("HASTANE", "DOKTOR", "TEDAVI", "ILAC", "ECZANE", "MUAYENE", "AMELIYAT")),
    ("Ticaret", ("SIPARIS", "CARI", "TICARI", "IRSALIYE", "PROFORMA", "NAKLIYE", "KARGO", "MAL BEDELI", "HIZMET BEDELI", "URUN", "SATIS")),
    ("Şans oyunu", ("BAHIS", "KUMAR", "KUPON", "CASINO", "IDDAA", "RULET", "POKER", "SLOT")),
    ("Kripto ve yatırım", ("KRIPTO", "BITCOIN", "USDT", "COIN", "BORSA", "HISSE", "ALTIN", "DOVIZ", "YATIRIM")),
    ("Kredi ve kart", ("KREDI", "EKSTRE", "KART BORCU", "FAIZ")),
    ("Vergi ve resmi ödeme", ("VERGI", "SGK", "BAGKUR", "CEZA", "TAPU", "NOTER")),
    ("Araç", ("ARAC", "ARABA", "KASKO", "SIGORTA", "YAKIT", "BENZIN", "TAMIR")),
    ("Konut", ("KAPORA", "DEPOZITO", "EMLAK", "DAIRE", "TADILAT", "INSAAT")),
    ("Hediye ve bağış", ("HEDIYE", "DUGUN", "BAGIS", "YARDIM", "ZEKAT", "FITRE", "KURBAN")),
    ("Seyahat", ("BILET", "OTEL", "TATIL", "UCAK")),
    ("Market ve alışveriş", ("MARKET", "ALISVERIS", "GIDA", "MOBILYA", "GIYIM", "BEYAZ ESYA")),
    ("Avans ve prim", ("AVANS", "IKRAMIYE", "KOMISYON", "TEMETTU")),
    ("İade", ("IADE",)), ("Elden ve nakit", ("ELDEN", "NAKIT")),
    ("Hukuk ve icra", ("AVUKAT", "DAVA", "ICRA", "MAHKEME", "TAZMINAT")),
    ("Emeklilik ve sosyal ödeme", ("EMEKLI", "ENGELLI", "KIDEM", "ISSIZLIK")))
YOLLAR = {"dil": "Dil modeli", "sozluk": "Hazır sözlük"}
_RAKAM = re.compile(r"\d")
_BOSLUK = re.compile(r"\s+")


# ===========================================================================
# 1) SAYIM (kod)
# ===========================================================================
def _sade_seri(s):
    """Metin serisinin sade hali (degisken_uretim ile AYNI kural): buyuk harf, Turkce harf sade, noktalama bosluk."""
    from fe_agent import degisken_uretim as U
    return s.where(s.isna(), s.astype(str)).str.upper().str.translate(U._TR_BUYUK).str.replace(_BOSLUK, " ", regex=True).str.strip()


def _sozcukler_seri(sade):
    """Her satirin SOZCUKLERI (liste): rakam iceren ve tek harfli sozcukler atilir."""
    return sade.str.split(" ").apply(lambda l: [x for x in l if len(x) > 1 and not _RAKAM.search(x)] if isinstance(l, list) else [])


def say(df, kolon, kimlik=None):
    """df: [kimlik kolonlari..., kolon]. Doner: {"satir", "dolu", "kimlik", "kimlikli", "esik", "sozcuk": [[sozcuk, satir,
    kimlik]], "ikili": [...], "metin": [[sade aciklama, satir, kimlik]], "bicim": {"bos", "rakamli", "sozcuk_ort"}}.
    kimlik yoksa «kimlik» sayisi satir sayisidir ve esik satira uygulanir."""
    import pandas as pd
    kimlik = [k for k in (kimlik or []) if k in df.columns and k != kolon]
    sade = _sade_seri(df[kolon])
    dolu = sade.notna() & (sade != "")
    anahtar = df[kimlik].astype(str).agg("|".join, axis=1) if kimlik else pd.Series(range(len(df)), index=df.index)
    liste = _sozcukler_seri(sade.where(dolu))
    cikti = {"satir": int(len(df)), "dolu": int(dolu.sum()), "kimlik": int(anahtar[dolu].nunique()), "kimlikli": bool(kimlik), "esik": EN_AZ_KIMLIK,
             "bicim": {"bos": int((~dolu).sum()), "rakamli": int((sade.where(dolu).str.contains(_RAKAM, regex=True, na=False)).sum()),
                       "sozcuk_ort": round(float(liste[dolu].apply(len).mean()), 2) if int(dolu.sum()) else 0.0}}

    def tablo(ogeler, en_cok):
        """ogeler: satir basina oge listesi (seri). [[oge, satir, kimlik]] (kimlik esigini gecenler; coktan aza)."""
        uzun = pd.DataFrame({"oge": ogeler, "k": anahtar}).explode("oge").dropna(subset=["oge"])
        if uzun.empty:
            return []
        g = uzun.groupby("oge").agg(satir=("k", "size"), kimlik=("k", "nunique")).reset_index()
        g = g[g["kimlik"] >= EN_AZ_KIMLIK].sort_values(["kimlik", "satir", "oge"], ascending=[False, False, True]).head(en_cok)
        return [[str(o), int(s), int(k)] for o, s, k in zip(g["oge"], g["satir"], g["kimlik"])]
    tekil = liste.apply(lambda l: sorted(set(l)))                 # bir satirda ayni sozcuk bir kez sayilir
    cikti["sozcuk"] = tablo(tekil, SOZCUK_EN_COK)
    cikti["ikili"] = tablo(liste.apply(lambda l: sorted(set("%s %s" % (a, b) for a, b in zip(l, l[1:])))), IKILI_EN_COK)
    # aciklamanin TAMAMI (rakamlar # olur: tutar, tarih, hesap numarasi ayni kaliba duser)
    tam = sade.where(dolu).str.replace(r"\d+", "#", regex=True)
    cikti["metin"] = tablo(tam.apply(lambda x: [x] if isinstance(x, str) and 1 < len(x) <= 80 else []), METIN_EN_COK)
    return cikti


# ===========================================================================
# 2) DIL MODELININ YAZDIGININ DOGRULANMASI ve KAPSAM (kod)
# ===========================================================================
def temizle(ham, sayim):
    """Dil modelinin ham cevabi -> dogrulanmis konular. Her sozcuk sayim listesindeki bir sozcugun (ya da ikilinin) BASI
    olmali; degilse atilir. Bir sozcuk tek konuda kalir (ilk yazildigi). Doner: {"temalar": [{"ad", "aciklama",
    "sozcukler"}], "anlamsiz": [...], "atilan": [...], "yorum"}."""
    from fe_agent import degisken_uretim as U
    bilinen = [x[0] for x in sayim.get("sozcuk") or []] + [x[0] for x in sayim.get("ikili") or []]
    kullanilan, temalar, atilan = set(), [], []

    def gecerli(liste):
        cikti = []
        for s in U._sozcukler(liste if isinstance(liste, (list, tuple)) else [liste]):
            if len(s) < 2 or s in kullanilan:
                continue
            if not any(b == s or b.startswith(s) or (" " + s) in (" " + b) for b in bilinen):
                atilan.append(s)
                continue
            kullanilan.add(s)
            cikti.append(s)
        return cikti[:TEMA_SOZCUK_EN_COK]
    adlar = set()
    for t in (ham.get("temalar") if isinstance(ham, dict) and isinstance(ham.get("temalar"), list) else [])[:TEMA_EN_COK]:
        if not isinstance(t, dict):
            continue
        ad = _BOSLUK.sub(" ", str(t.get("ad") or "")).strip()[:30]
        sozcukler = gecerli(t.get("sozcukler") or [])
        if not ad or ad.upper() in adlar or not sozcukler:
            continue
        adlar.add(ad.upper())
        temalar.append({"ad": ad, "aciklama": _BOSLUK.sub(" ", str(t.get("aciklama") or "")).strip()[:200], "sozcukler": sozcukler})
    anlamsiz = gecerli((ham.get("anlamsiz") if isinstance(ham, dict) else None) or [])
    return {"temalar": temalar, "anlamsiz": anlamsiz, "atilan": atilan[:40],
            "yorum": _BOSLUK.sub(" ", str((ham or {}).get("yorum") or "")).strip()[:800] if isinstance(ham, dict) else ""}


def hazir(sayim):
    """HAZIR SOZLUKTEN konular (dil modeli yok): temizle ile AYNI dogrulamadan gecer (sayim listesinde gecmeyen sozcuk ve
    sozcugu kalmayan konu atilir). Doner: temizle'nin dondurdugu yapi."""
    return temizle({"temalar": [{"ad": ad, "aciklama": "", "sozcukler": list(sozcukler)} for ad, sozcukler in HAZIR_KONULAR], "anlamsiz": [], "yorum": ""}, sayim)


def kapsam(df, kolon, temalar, anlamsiz=None, kimlik=None):
    """Her konuya ORNEKTE kac satir ve kac kimlik dusuyor (sozcuk basindan eslesme: degisken_uretim ile ayni kural).
    Doner: {"temalar": [{"ad", "satir", "kimlik"}], "anlamsiz": {...} | None, "disi": {"satir", "kimlik"},
    "disi_sozcuk": [[sozcuk, satir, kimlik]]} (disi: metni dolu, hicbir konuya ve anlamsiza girmeyen)."""
    import pandas as pd
    kimlik = [k for k in (kimlik or []) if k in df.columns and k != kolon]
    sade = _sade_seri(df[kolon])
    dolu = (sade.notna() & (sade != "")).astype(bool)
    aranan = " " + sade.where(dolu, "") + " "
    anahtar = df[kimlik].astype(str).agg("|".join, axis=1) if kimlik else pd.Series(range(len(df)), index=df.index)

    def maske(sozcukler):
        m = pd.Series(False, index=df.index)
        for s in sozcukler:
            m |= aranan.str.contains(" " + s, regex=False)
        return m & dolu
    hepsi, cikti = pd.Series(False, index=df.index), {"temalar": [], "anlamsiz": None}
    for t in temalar:
        m = maske(t["sozcukler"])
        hepsi |= m
        cikti["temalar"].append({"ad": t["ad"], "satir": int(m.sum()), "kimlik": int(anahtar[m].nunique())})
    if anlamsiz:
        m = maske(anlamsiz)
        hepsi |= m
        cikti["anlamsiz"] = {"satir": int(m.sum()), "kimlik": int(anahtar[m].nunique())}
    disi = dolu & ~hepsi
    cikti["disi"] = {"satir": int(disi.sum()), "kimlik": int(anahtar[disi].nunique())}
    alt = say(df.loc[disi, kimlik + [kolon]], kolon, kimlik) if int(disi.sum()) else {"sozcuk": []}
    cikti["disi_sozcuk"] = alt["sozcuk"][:KAPSAM_DISI_EN_COK]
    return cikti


# ===========================================================================
# 3) DIL MODELINE GIDEN METIN
# ===========================================================================
def govde(tablo_adi, kolon, sayim, kolon_aciklama="", tablo_aciklama="", onceki=None, notlar=None):
    """Dil modeline giden veri blogu. Satirlar gitmez; yalniz sayim listeleri (esigi gecenler)."""
    s = ["TABLO: %s" % tablo_adi, "KOLON: %s" % kolon]
    if tablo_aciklama:
        s.append("TABLO AÇIKLAMASI: %s" % str(tablo_aciklama)[:800])
    if kolon_aciklama:
        s.append("KOLON AÇIKLAMASI: %s" % str(kolon_aciklama)[:300])
    birim = "kimlik" if sayim.get("kimlikli") else "satır"
    s.append("SAYIM (sistem saydı): okunan satır %d; açıklaması dolu %d; açıklaması boş %d; rakam içeren açıklama %d; açıklama başına ortalama "
             "sözcük %s. Listelere yalnız en az %d farklı %s içinde geçenler alındı."
             % (sayim["satir"], sayim["dolu"], sayim["bicim"]["bos"], sayim["bicim"]["rakamli"], sayim["bicim"]["sozcuk_ort"], sayim["esik"], birim))
    s.append("SÖZCÜKLER (sözcük | satır | %s):" % birim)
    s += ["  %s | %d | %d" % (a, b, c) for a, b, c in sayim.get("sozcuk") or []]
    if sayim.get("ikili"):
        s.append("İKİLİ SÖZCÜK ÖBEKLERİ (öbek | satır | %s):" % birim)
        s += ["  %s | %d | %d" % (a, b, c) for a, b, c in sayim["ikili"]]
    if sayim.get("metin"):
        s.append("EN SIK AÇIKLAMALAR (açıklamanın tamamı; rakamlar # | satır | %s):" % birim)
        s += ["  %s | %d | %d" % (a, b, c) for a, b, c in sayim["metin"]]
    if onceki and onceki.get("temalar"):
        s.append("ÖNCEKİ KONULARIN ve ölçülen kapsamı (konu: sözcükler | satır | %s):" % birim)
        for t in onceki["temalar"]:
            s.append("  %s: %s | %d | %d" % (t["ad"], ", ".join(t["sozcukler"]), int(t.get("satir") or 0), int(t.get("kimlik") or 0)))
        if onceki.get("disi"):
            s.append("HİÇBİR KONUYA GİRMEYEN dolu açıklama: %d satır. Bunlarda en sık geçen sözcükler (sözcük | satır | %s):"
                     % (int(onceki["disi"].get("satir") or 0), birim))
            s += ["  %s | %d | %d" % (a, b, c) for a, b, c in onceki.get("disi_sozcuk") or []]
    if notlar:
        s.append("KULLANICININ YAZDIKLARI (kesin bilgi; eskiden yeniye):")
        s += ["  %d) %s" % (i + 1, n) for i, n in enumerate(notlar)]
    return "\n".join(s)


# ===========================================================================
# 4) IS (arka planda): say -> dil modeli -> dogrula -> kapsam -> kaydet
# ===========================================================================
def _oku(veri, tablo, kolonlar):
    """Sayim icin satirlar: tablonun ORNEKLEM VERI SETI olusturulduysa o (tabloya yayilmis), yoksa tablonun ilk
    satirlari. Doner: (df, kapsam metni kodu: "ornek" | "ilk")."""
    from fe_agent import adim_birlestirme as B
    t = (veri.get("tablo") or {}).get(tablo) or {}
    orn = ((t.get("ornek_veri") or {}).get("ad")) if isinstance(t.get("ornek_veri"), dict) else None
    if orn and t.get("calisma_verisi", "ornek") == "ornek":       # (calisma verisi «tablonun tamami» secildiyse ilk satirlar)
        try:
            from fe_agent import iskelet
            return iskelet._kolon_oku(orn, list(kolonlar), OKUNAN_SATIR), "ornek"
        except Exception:       # pylint: disable=broad-except
            pass
    return B._df(veri, {"tur": "tablo", "ad": tablo}, list(kolonlar), OKUNAN_SATIR, []), "ilk"


def _calistir(klasor, tablo, kolon, yol="dil"):
    from fe_agent import kaynak_sayfa as ks
    from fe_agent import llm as llm_mod
    ks._is_yaz(klasor, tablo, "tema", durum="calisiyor", bas=time.time(), bit=None, hata="", asama="Sözcükler sayılıyor", kolon=kolon)
    try:
        veri = ks._oku(klasor)
        t = ks._tablo(veri, tablo)
        if kolon not in (t.get("kolonlar") or []):
            raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (ks.gorunen_ad(tablo), kolon))
        kimlik = [k for k in ks.roller(t)["kimlik"]["kolonlar"] if k != kolon]
        df, kaynak = _oku(veri, tablo, kimlik + [kolon])
        sayim = say(df, kolon, kimlik)
        if not sayim["sozcuk"]:
            raise AdimHatasi("«%s» kolonunda en az %d farklı %s içinde geçen sözcük bulunamadı (okunan %d satırın %d tanesi dolu). Kolon serbest "
                             "metin olmayabilir ya da okunan bölüm çok küçük." % (kolon, EN_AZ_KIMLIK, "kimlik" if kimlik else "satır", sayim["satir"], sayim["dolu"]))
        onceki = ((t.get("metin_tema") or {}).get(kolon) or {}) if isinstance(t.get("metin_tema"), dict) else {}
        notlar = list(onceki.get("notlar") or [])
        if yol != "sozluk":
            ks._is_yaz(klasor, tablo, "tema", asama="Dil modeli konuları ayırıyor")
        metin = govde(ks.gorunen_ad(tablo), kolon, sayim, ((t.get("aciklama") or {}).get(kolon) or {}).get("metin") or "", t.get("tablo_aciklama") or "",
                      onceki if onceki.get("temalar") else None, notlar)
        ks.iptal_denetle(klasor, tablo, "tema")
        if yol == "sozluk":
            sonuc = hazir(sayim)
            if not sonuc["temalar"]:
                raise AdimHatasi("Hazır sözlükteki konuların hiçbir sözcüğü «%s» kolonunda yeterince geçmiyor (en az %d farklı %s). Konuları dil modeline çıkartın."
                                 % (kolon, EN_AZ_KIMLIK, "kimlik" if kimlik else "satır"))
        else:
            ham, hata = llm_mod.metin_tema_oner(metin)
            ks.iptal_denetle(klasor, tablo, "tema")        # (iptal edildi: konular kaydedilmez)
            if not isinstance(ham, dict):
                raise AdimHatasi("Dil modeli konuları yazamadı: %s. Hazır sözlükle çıkarabilirsiniz." % str(hata or "cevap okunamadı")[:200])
            sonuc = temizle(ham, sayim)
            if not sonuc["temalar"]:
                raise AdimHatasi("Dil modelinin yazdığı konuların hiçbiri doğrulanamadı (sözcükleri sayım listesinde yok). Yeniden deneyin ya da ne beklediğinizi yazın.")
        ks._is_yaz(klasor, tablo, "tema", asama="Konuların kapsamı ölçülüyor")
        kp = kapsam(df, kolon, sonuc["temalar"], sonuc["anlamsiz"], kimlik)
        for tm, k_ in zip(sonuc["temalar"], kp["temalar"]):
            tm.update({"satir": k_["satir"], "kimlik": k_["kimlik"]})
        # yorum: dil modeline verilmeyen sayi iceren cumle atilir (sayi denetimi; tablo_yorum ile ayni kural)
        kaynak_metni = metin + " " + " ".join(str(x) for tm in sonuc["temalar"] for x in (tm["satir"], tm["kimlik"]))
        yorum = _sayisiz(sonuc["yorum"], kaynak_metni)
        kayit = {"zaman": time.time(), "yol": "sozluk" if yol == "sozluk" else "dil", "kaynak": kaynak, "okunan": sayim["satir"], "dolu": sayim["dolu"], "kimlikli": sayim["kimlikli"],
                 "kimlik": sayim["kimlik"], "esik": sayim["esik"], "bicim": sayim["bicim"], "sozcuk_sayisi": len(sayim["sozcuk"]),
                 "temalar": sonuc["temalar"], "anlamsiz": {"sozcukler": sonuc["anlamsiz"], "satir": (kp["anlamsiz"] or {}).get("satir", 0),
                                                           "kimlik": (kp["anlamsiz"] or {}).get("kimlik", 0)},
                 "disi": kp["disi"], "disi_sozcuk": kp["disi_sozcuk"], "atilan": sonuc["atilan"], "yorum": yorum, "notlar": notlar}

        def islev(v):
            t2 = (v.get("tablo") or {}).get(tablo)
            if t2 is not None:
                t2.setdefault("metin_tema", {})[kolon] = kayit
        ks._guncelle(klasor, islev)
        ks._is_yaz(klasor, tablo, "tema", durum="bitti", bit=time.time(), asama="")
    except AdimHatasi as e:
        ks._is_yaz(klasor, tablo, "tema", durum="hata", bit=time.time(), asama="", hata=str(e)[:500])
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("metin temaları çıkarılamadı (%s.%s): %s" % (tablo, kolon, traceback.format_exc()[-1500:]), flush=True)
        ks._is_yaz(klasor, tablo, "tema", durum="hata", bit=time.time(), asama="", hata=re.sub(r"\s+", " ", str(e))[:400] or e.__class__.__name__)


def _sayisiz(metin, kaynak):
    """Kaynakta GECMEYEN bir sayi iceren cumleyi atar."""
    bilinen = set(re.findall(r"\d+(?:[.,]\d+)?", str(kaynak)))
    cumleler = re.split(r"(?<=[.!?])\s+", str(metin or "").strip())
    return " ".join(c for c in cumleler if c and all(x in bilinen for x in re.findall(r"\d+(?:[.,]\d+)?", c)))


def baslat(durum, tablo, kolon, not_metni="", esli=False, yol="dil"):
    """Kolonun konularini cikarir (arka planda). not_metni: kullanicinin dil modeline yazdigi (birikir). yol: "dil" (dil
    modeli ayirir) | "sozluk" (hazir sozluk; dil modeli kullanilmaz)."""
    yol = "sozluk" if str(yol) == "sozluk" else "dil"
    from fe_agent import kaynak_sayfa as ks
    klasor = ks._klasor(durum)
    kolon = str(kolon or "")
    not_metni = _BOSLUK.sub(" ", str(not_metni or "")).strip()[:NOT_EN_UZUN]
    t = ks._tablo(ks._oku(klasor), tablo)
    if kolon not in (t.get("kolonlar") or []):
        raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (ks.gorunen_ad(tablo), kolon))
    with ks._KILIT:
        if (ks._ISLER.get((klasor, tablo, "tema")) or {}).get("durum") == "calisiyor":
            raise AdimHatasi("Bu tabloda konu çıkarımı sürüyor; bitmesini bekleyin.")
        ks._ISLER[(klasor, tablo, "tema")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None, "asama": "Sözcükler sayılıyor", "kolon": kolon}
    if not_metni:
        def islev(v):
            k = (v.get("tablo") or {}).get(tablo, {}).setdefault("metin_tema", {}).setdefault(kolon, {})
            notlar = k.setdefault("notlar", [])
            if not notlar or notlar[-1] != not_metni:
                notlar.append(not_metni)
            del notlar[:-NOT_EN_COK]
        ks._guncelle(klasor, islev)
    if esli:
        _calistir(klasor, tablo, kolon, yol)
    else:
        threading.Thread(target=_calistir, args=(klasor, tablo, kolon, yol), daemon=True).start()


def alan_kaydi(t):
    """Sayfaya giden: {kolon: konu kaydi} (sayim listeleri gitmez)."""
    kayit = t.get("metin_tema") if isinstance(t.get("metin_tema"), dict) else {}
    return dict((k, v) for k, v in kayit.items() if isinstance(v, dict) and v.get("temalar"))
