# -*- coding: utf-8 -*-
"""fe_agent/kolon_iliski.py - KOLONLAR ARASI BULGULAR (yalniz Python: pandas + numpy; dil modeli YOK).

NE YAPAR
  Bellekteki satirlardan (pandas DataFrame) kolonlar arasi iliskileri OLCER: ayni deger, ikisinden birine esit, tarihten
  turemis, tarihle basliyor, tarih sirasi, iceriyor, birebir esleme, belirliyor, toplam / fark. Her bulgu YAPILIDIR:
    {"tur", "kolonlar", "bakilan" (bakilan satir), "uyan" (iliskiye uyan satir), "oran", "gosterim" (kisa yazim),
     "metin" (dil modeline giden cumle), "zayif" (varsa: "az_satir" | "az_tekrar")}
  Butun sayilar burada hesaplanir; dil modeli yalniz bu bulgulari yorumlar (bkz. tablo_yorum.py).

DAYANAK (bulgular hangi satirlardan cikti; HER ZAMAN yazilir: "yontem")
  "rastgele": tablodan rastgele secilen satirlar (kolon ozeti hesaplanirken: Spark isinde ozet_spark, okuma yolunda Hazne)
  "tamami"  : tablonun tamami (tablo SATIR_EN_COK'tan kucukse)
  "ilk"     : tablonun ilk ILK_SATIR satiri (kolon ozeti bu ozellikten once hesaplanmissa; yorum isi kendisi okur)
  Bir iliski, tablonun tamamindan hesaplanmadikca «tablonun tamaminda gecerli» diye YAZILMAZ.

ESIKLER (az satir guclu iddia uretemesin)
  - bakilan satir GUCLU_SATIR'dan azsa bulgu «az satir» diye isaretlenir (zayif): atilmaz, ama kesin diye yazilmaz;
  - «belirliyor» / «birebir»: belirleyen kolonda 2 - BELIRLEME_TEKIL farkli deger, deger basina ortalama en az
    DEGER_BASINA_EN_AZ satir (altinda hic yazilmaz), DEGER_BASINA_SATIR'dan azsa zayif; uymayan satir payi en cok
    BELIRLEME_HATA ve belirlenen kolonun en sik degerini hep soylemenin hatasinin en cok BELIRLEME_KAZANC kati
    (belirlenen kolon neredeyse sabitse iliski sayilmaz);
  - «tarih sirasi»: bir tarih, digerinden sonra degilse (satirlarin en az TARIH_SIRA_ORAN'inda) yazilir;
  - «ayni deger»: az degerli iki kolon (ör. iki 0 / 1 bayragi) rastlantiyla da cogu satirda ayni olur; rastlantiyla
    beklenen esitlik RASTLANTI_ESIK'i asiyorsa gozlenen esitlik aradaki farkin en az ESIT_FAZLA'sini kapatmalidir.

KISISEL VERI
  Bulgu cumlelerinde yalniz kolon ADLARI ve satir SAYILARI vardir. Tek istisna birebir eslemenin ornek degerleridir;
  onlar da yalniz iki kolon da «ornek guvenli» ise yazilir (sozluk._ornek_guvenli_mi: kisisel veri, kimlik benzeri ve
  uzun metin kolonlarinin degeri yazilmaz).

Bu dosya Spark isinin surucusunde de calisir: yalniz pandas, numpy ve fe_agent.sozluk'e bakar.
"""
SURUM = 1
SATIR_EN_COK = 200000        # iliskiler en cok bu kadar satirda olculur
HUCRE_EN_COK = 4000000       # ... ve en cok bu kadar hucrede (cok kolonlu tabloda satir azalir)
SATIR_EN_AZ = 20000          # hucre butcesi satiri bunun altina indirmez
ILK_SATIR = 20000            # kolon ozetinde iliski yoksa yorum isinin okudugu ilk satir sayisi
KOLON_EN_COK = 60            # iliski bu kadar kolonda aranir (cift sayisi karesiyle buyur)
BULGU_EN_COK = 70
GUCLU_SATIR = 1000           # bakilan satir bundan azsa bulgu «az satir» (zayif)
ON_ELEME = 2000              # cok satirda pahali iliskiler once esit aralikli bu kadar satirda denenir
ESIT_ORAN = 0.2              # iki kolonun AYNI oldugu satir payi bundan azsa yazilmaz
ESIT_EN_AZ = 5               # ... ve en az bu kadar satirda ayni olmali
RASTLANTI_ESIK = 0.1
ESIT_FAZLA = 0.5
TUREME_ORAN = 0.9            # «X, D tarihinin yil-ayi» demek icin gereken pay
TARIH_SIRA_ORAN = 0.95       # iki tarihin sirasi ancak satirlarin bu kadarinda ayni yondeyse bulgudur (rastgele iki tarih yari yariya siralanir)
ICERME_ORAN = 0.6            # «A metni B degerini iceriyor» demek icin gereken pay
ICERME_UZUNLUK = 4           # icerilen degerin ortalama uzunlugu en az
BELIRLEME_TEKIL = 250        # «A, B'yi belirliyor» yalniz en cok bu kadar farkli degerli kolonlarda aranir
BELIRLEME_EN_AZ = 10         # ... ve ikisi de dolu en az bu kadar satirda
BELIRLEME_HATA = 0.001
BELIRLEME_KAZANC = 0.1
DEGER_BASINA_EN_AZ = 5
DEGER_BASINA_SATIR = 20
TOPLAM_KOLON = 12            # toplam / fark iliskisi en cok bu kadar sayi kolonunda aranir
TOPLAM_ORAN = 0.95
BASLAMA_ORAN = 0.95          # «A değeri B değeriyle başlıyor» demek icin gereken pay
BASLAMA_UZUNLUK = 2          # ... ve B degerinin ortalama uzunlugu en az
BOSLUK_ORAN = 0.95           # «birlikte boş» / «yalnız biri dolu» demek icin gereken pay
BOSLUK_DOLU_EN_AZ = 0.05     # «yalnız biri dolu»: iki kolon da satirlarin en az bu kadarinda dolu olmali
KOSUL_KOLON = 2              # «X yalnız Y = değer iken dolu»: kosul olarak denenen kolon (once kirilim rolundekiler)
KOSUL_DEGER = 8              # ... kosul kolonunun en cok bu kadar degeri olabilir
KOSUL_HEDEF = 8              # ... ve en cok bu kadar kolonun dolulugu denenir
YONTEMLER = ("rastgele", "tamami", "ilk")
TUR_ADLARI = {"ayni": "Aynı değer", "ikisinden_biri": "İkisinden birine eşit", "tarihten": "Tarihten türemiş",
              "tarihle_basliyor": "Tarihle başlıyor", "tarih_sirasi": "Tarih sırası", "icerir": "İçeriyor",
              "birebir": "Birebir eşleşme", "belirler": "Belirliyor", "toplam": "Toplam ya da fark",
              "ile_basliyor": "Değerle başlıyor", "birlikte_bos": "Birlikte boş", "biri_dolu": "Yalnız biri dolu",
              "degerde_dolu": "Değere göre dolu"}


# ===========================================================================
# YARDIMCILAR
# ===========================================================================
def binlik(n):
    return "{:,}".format(int(n)).replace(",", ".")


ZAYIF_NOTU = {"az_satir": "AZ SATIR: bakılan satır %s satırdan az; kesin sayılmaz" % binlik(GUCLU_SATIR),
              "az_tekrar": "AZ SATIR: değer başına düşen satır az; kesin sayılmaz"}


def pay_metni(uyan, bakilan):
    """Yuzde metni (virgullu, en cok iki basamak). Hepsi uymuyorsa «100» YAZILMAZ: asagi yuvarlanir."""
    if not bakilan:
        return "0"
    if uyan >= bakilan:
        return "100"
    return ("%.2f" % (int(10000.0 * uyan / bakilan) / 100.0)).rstrip("0").rstrip(".").replace(".", ",")


def hucre_metni(v):
    """Bir hucrenin karsilastirma metni (bos hucre bos metin; sayi ustel gosterimsiz; gece yarisi saati yazilmaz)."""
    if v is None:
        return ""
    if isinstance(v, float):
        if v != v:
            return ""
        if v in (float("inf"), float("-inf")):
            return str(v)
        if v == int(v):
            return str(int(v))
        m = repr(float(v))
        if "e" in m or "E" in m:
            from decimal import Decimal
            m = format(Decimal(m), "f")
        return m
    try:
        import decimal
        if isinstance(v, decimal.Decimal):
            if not v.is_finite():
                return ""
            return str(int(v)) if v == v.to_integral_value() else format(v.normalize(), "f")
    except Exception:           # pylint: disable=broad-except
        pass
    m = str(v)
    if m in ("NaT", "<NA>", "nan") and not isinstance(v, str):
        return ""
    return m[:-9] if m.endswith(" 00:00:00") else m


def _metinler(s):
    """Kolonun butun hucreleri metin olarak (numpy nesne dizisi): farkli degerler BIR KEZ cevrilir."""
    import numpy as np
    import pandas as pd
    try:
        kod, tekil = pd.factorize(s)
        m = np.array([hucre_metni(v) for v in tekil.tolist()] + [""], dtype=object)
        return m[kod]
    except Exception:           # pylint: disable=broad-except   (ör. liste / sozluk tutan kolon)
        return np.array([hucre_metni(v) for v in s.tolist()], dtype=object)


def _sade(m):
    """Buyuk / kucuk harf ve Turkce i farki gozetmeden karsilastirma icin."""
    return str(m).replace("İ", "i").replace("I", "i").replace("ı", "i").lower()


def tarih_serisi(s):
    """Kolon tarih gibi okunuyorsa (tarih tipi, «YYYY-AA-GG...» metni, YYYYAAGG tam sayisi) pandas tarih serisi; degilse None.
    Saat dilimi bilgisi atilir (iki tarih karsilastirilabilsin)."""
    t = _tarih_ham(s)
    try:
        if t is not None and getattr(t.dt, "tz", None) is not None:
            t = t.dt.tz_localize(None)
    except Exception:           # pylint: disable=broad-except
        return None
    return t


def _tarih_ham(s):
    import pandas as pd
    try:
        if pd.api.types.is_datetime64_any_dtype(s):
            return pd.to_datetime(s, errors="coerce")
        dolu = s.dropna()
        if not len(dolu):
            return None
        m = dolu.astype(str).str.strip()
        if pd.api.types.is_numeric_dtype(s):
            m = m.str.replace(r"\.0$", "", regex=True)
            if float(m.str.match(r"^(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])$").mean()) >= 0.98:
                return pd.to_datetime(s.dropna().astype("int64").astype(str).reindex(s.index), format="%Y%m%d", errors="coerce")
            return None
        if float(m.str.match(r"^\d{4}-\d{2}-\d{2}").mean()) >= 0.98:
            return pd.to_datetime(s.astype(str).where(s.notna()), errors="coerce")
    except Exception:           # pylint: disable=broad-except
        return None
    return None


def _sayi_dizisi(s):
    """Sayi kolonunun degerleri (float dizisi; bos NaN); sayi kolonu degilse None. Nesne tipinde gelen ondalikli sayi
    kolonu (veritabani / Spark) da sayidir."""
    import numbers
    import numpy as np
    import pandas as pd
    try:
        if pd.api.types.is_bool_dtype(s):
            return None
        if pd.api.types.is_numeric_dtype(s):
            return pd.to_numeric(s, errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
        if str(s.dtype) != "object":
            return None
        dolu = s.dropna()
        if not len(dolu):
            return None
        import decimal
        bak = dolu.iloc[:: max(1, len(dolu) // 500)]
        if all(isinstance(v, (numbers.Number, decimal.Decimal)) and not isinstance(v, bool) for v in bak):
            return pd.to_numeric(s.map(lambda v: None if v is None else float(v)), errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
    except Exception:           # pylint: disable=broad-except
        return None
    return None


def satir_siniri(kolon_sayisi):
    """Iliskilerin olculecegi en cok satir: SATIR_EN_COK; cok kolonlu tabloda hucre butcesine gore azalir."""
    kolon = max(1, min(int(kolon_sayisi or 1), KOLON_EN_COK))
    return int(min(SATIR_EN_COK, max(SATIR_EN_AZ, HUCRE_EN_COK // kolon)))


def _bulgu(tur, kolonlar, bakilan, uyan, gosterim, metin, oncelik, zayif="", ek=None):
    b = {"tur": tur, "kolonlar": [str(k) for k in kolonlar], "bakilan": int(bakilan), "uyan": int(uyan),
         "oran": round(float(uyan) / float(bakilan), 6) if bakilan else None, "gosterim": gosterim, "metin": metin}
    if ek:                      # (yapili ek bilgi: tarih yazimi, toplam / fark islemi; bkz. iliski_tam)
        b.update(ek)
    zayif = zayif or ("az_satir" if int(bakilan) < GUCLU_SATIR else "")
    if zayif:
        b["zayif"] = zayif
        b["metin"] += " [%s]" % ZAYIF_NOTU[zayif]
    return (oncelik - (10.0 if zayif else 0.0), b)


def gun_bulgusu(x, d, bakilan, uyan, saatli=True):
    """«x, d kolonunun tarih kismi» bulgusu (tur: tarihten, bicim: gun). saatli: d saat bilgisi tasiyor. Doner: (oncelik, bulgu)."""
    ek = "tarih kısmı" if saatli else "aynı gün"
    return _bulgu("tarihten", [x, d], bakilan, uyan, "%s = %s (%s)" % (x, d, ek),
                  "TARİHTEN TÜREMİŞ: %s, %s kolonunun %s: ikisi de dolu %s satırın %s tanesinde aynı gün (yüzde %s)"
                  % (x, d, "tarih kısmına eşit (saat atılmış)" if saatli else "gösterdiği günle aynı", binlik(bakilan), binlik(uyan), pay_metni(uyan, bakilan)),
                  5.0, ek={"bicim": "gun"})


# ===========================================================================
# BULGULAR
# ===========================================================================
def bul(df):
    """Verilen satirlarda kolonlar arasi bulgular (onemliden aza; en cok BULGU_EN_COK). Bir iliski turu hesaplanamazsa
    digerleri yine doner."""
    import numpy as np
    import pandas as pd
    n = int(len(df))
    kol, yer = [], {}
    for j, c in enumerate(df.columns):
        if str(c) not in yer and len(kol) < KOLON_EN_COK:     # (ayni adli iki kolon: ilki)
            yer[str(c)] = j
            kol.append(str(c))
    if n < ESIT_EN_AZ or len(kol) < 2:
        return []
    try:
        from fe_agent import sozluk
    except Exception:           # pylint: disable=broad-except
        sozluk = None
    adim = max(1, n // ON_ELEME)
    pi = np.arange(0, n, adim)[:ON_ELEME]              # on eleme satirlari (esit aralikli)
    on_eleme = len(pi) < n
    D, H, dolu, ndolu, kod, tekil, X, tarih, guvenli = {}, {}, {}, {}, {}, {}, {}, {}, {}
    for k in kol:
        s = df.iloc[:, yer[k]].reset_index(drop=True)
        D[k] = _metinler(s)
        dolu[k] = np.asarray(D[k] != "", dtype=bool)
        ndolu[k] = int(dolu[k].sum())
        H[k] = pd.util.hash_array(D[k])
        kd, tk = pd.factorize(pd.Series(D[k], dtype=object).where(dolu[k]))
        kod[k], tekil[k] = np.asarray(kd, dtype="int64"), list(tk)
        X[k] = _sayi_dizisi(s)
        t = tarih_serisi(s)
        if t is not None and int(t.notna().sum()) >= max(1, int(0.9 * ndolu[k])):
            tarih[k] = t.reset_index(drop=True)
        try:
            guvenli[k] = bool(sozluk._ornek_guvenli_mi(s.iloc[pi], len(pi), k)[0]) if sozluk is not None else False
        except Exception:       # pylint: disable=broad-except
            guvenli[k] = False
    nt = dict((k, len(tekil[k])) for k in kol)
    cikti = []                  # (oncelik, bulgu)
    esit = {}                   # kolon -> [(diger, esit satir maskesi)]
    tam_ayni = set()            # ikisi de dolu satirlarin (neredeyse) hepsinde ayni olan ciftler
    # ---- AYNI DEGER ----
    try:
        for i, a in enumerate(kol):
            for b in kol[i + 1:]:
                if nt[a] <= 1 and nt[b] <= 1:
                    continue
                ikisi = dolu[a] & dolu[b]
                nb = int(ikisi.sum())
                if nb < ESIT_EN_AZ:
                    continue
                e = int((ikisi & (H[a] == H[b])).sum())             # (ozetlerle hizli eleme; kesin sayim asagida)
                if e < ESIT_EN_AZ or float(e) / nb < ESIT_ORAN:
                    continue
                ayni = ikisi & np.asarray(D[a] == D[b], dtype=bool)
                e = int(ayni.sum())
                if e < ESIT_EN_AZ or float(e) / nb < ESIT_ORAN:
                    continue
                pa = pd.Series(D[a][ikisi]).value_counts(normalize=True)
                pb = pd.Series(D[b][ikisi]).value_counts(normalize=True)
                beklenen = float(pa.mul(pb, fill_value=0.0).sum())     # iki kolon iliskisiz olsaydi ayni cikacak satir payi
                if beklenen > RASTLANTI_ESIK and float(e) / nb - beklenen < ESIT_FAZLA * (1.0 - beklenen):
                    continue
                cikti.append(_bulgu("ayni", [a, b], nb, e, "%s = %s" % (a, b),
                                    "AYNI DEĞER: %s ile %s, ikisi de dolu %s satırın %s tanesinde aynı (yüzde %s)" % (a, b, binlik(nb), binlik(e), pay_metni(e, nb))
                                    + (" (HEPSİNDE aynı: biri diğerinin kopyası olabilir)" if e == nb else ""), 2.0 + float(e) / nb))
                esit.setdefault(a, []).append((b, ayni))
                esit.setdefault(b, []).append((a, ayni))
                if nb - e <= BELIRLEME_HATA * nb:
                    tam_ayni.add((a, b))
    except Exception:           # pylint: disable=broad-except
        pass                    # (bu ilişki türü hesaplanamadı: diğerleri yine döner)
    # ---- IKISINDEN BIRI: A her satirda B ya da C'ye esit (yone gore degisen kolon) ----
    try:
        for a, liste in esit.items():
            da = ndolu[a]
            kismi = [(b, mk) for b, mk in liste if int(mk.sum()) < da]
            for i, (b, mb) in enumerate(kismi):
                for c, mc in kismi[i + 1:]:
                    biri = int((mb | mc).sum())
                    if da >= ESIT_EN_AZ and biri >= 0.95 * da:
                        cikti.append(_bulgu("ikisinden_biri", [a, b, c], da, biri, "%s = %s ya da %s" % (a, b, c),
                                            "İKİSİNDEN BİRİ: %s, dolu %s satırın %s tanesinde %s kolonuna, %s tanesinde %s kolonuna eşit; %s satırda ikisinden birine eşit (yüzde %s)"
                                            % (a, binlik(da), binlik(int(mb.sum())), b, binlik(int(mc.sum())), c, binlik(biri), pay_metni(biri, da)), 4.0))
    except Exception:           # pylint: disable=broad-except
        pass
    # ---- TARIHTEN TUREMIS / TARIHLE BASLIYOR ----
    try:
        uz, on8 = {}, {}

        def on_sekiz(x):        # metnin ilk sekiz karakterinin ozeti (YYYYAAGG ile baslayan deger)
            if x not in on8:
                ms = pd.Series(D[x], dtype=object).astype(str)
                uz[x] = ms.str.len().to_numpy()
                on8[x] = pd.util.hash_array(ms.str.slice(0, 8).to_numpy(dtype=object))
            return uz[x], on8[x]
        for d, t in tarih.items():
            gecerli = t.notna().to_numpy()
            if not gecerli.any():
                continue
            y, m, g = (np.nan_to_num(getattr(t.dt, p).to_numpy(dtype="float64")).astype("int64") for p in ("year", "month", "day"))

            def yazim(sayi):
                dizi = np.full(n, "", dtype=object)
                dizi[gecerli] = sayi[gecerli].astype(str).astype(object)
                return dizi
            bicim = (("yıl-ay (YYYYAA)", yazim(y * 100 + m)), ("yıl-ay-gün (YYYYAAGG)", yazim(y * 10000 + m * 100 + g)), ("yıl (YYYY)", yazim(y)))
            bicim_kod = {"yıl-ay": "yil_ay", "yıl-ay-gün": "yil_ay_gun", "yıl": "yil"}
            ozet = [pd.util.hash_array(dz) for _ad, dz in bicim]
            for x in kol:
                if x == d or x in tarih:
                    continue
                ikisi = gecerli & dolu[x]
                nb = int(ikisi.sum())
                if nb < ESIT_EN_AZ:
                    continue
                for (ad, dz), hz in zip(bicim, ozet):
                    if float((ikisi & (H[x] == hz)).sum()) / nb < TUREME_ORAN:
                        continue
                    e = int((ikisi & np.asarray(D[x] == dz, dtype=bool)).sum())
                    if float(e) / nb >= TUREME_ORAN:
                        cikti.append(_bulgu("tarihten", [x, d], nb, e, "%s = %s (%s)" % (x, d, ad.split(" (")[0]),
                                            "TARİHTEN TÜREMİŞ: %s, %s tarihinin %s yazımına eşit: ikisi de dolu %s satırın %s tanesinde (yüzde %s)"
                                            % (x, d, ad, binlik(nb), binlik(e), pay_metni(e, nb)), 5.0, ek={"bicim": bicim_kod[ad.split(" (")[0]]}))
                        break
                else:
                    if X[x] is None:
                        uzunluk, ilk8 = on_sekiz(x)
                        e = int((ikisi & (uzunluk > 8) & (ilk8 == ozet[1])).sum())
                        if float(e) / nb >= TUREME_ORAN:
                            cikti.append(_bulgu("tarihle_basliyor", [x, d], nb, e, "%s, %s ile başlıyor" % (x, d),
                                                "TARİHLE BAŞLIYOR: %s değeri, %s tarihinin YYYYAAGG yazımıyla başlıyor: ikisi de dolu %s satırın %s tanesinde (yüzde %s)"
                                                % (x, d, binlik(nb), binlik(e), pay_metni(e, nb)), 5.0))
    except Exception:           # pylint: disable=broad-except
        pass
    # ---- TARIH SIRASI ----
    try:
        tl = [k for k in kol if k in tarih]
        saat_ = {}

        def saatli_mi(k):       # kolon saat bilgisi tasiyor mu (dolu degerlerin yuzde birinden cogunda gece yarisi degil)
            if k not in saat_:
                dolu_t = tarih[k].dropna()
                saat_[k] = bool(len(dolu_t)) and float((dolu_t != dolu_t.dt.normalize()).mean()) > 0.01
            return saat_[k]
        for i, a in enumerate(tl):
            for b in tl[i + 1:]:
                ta, tb = tarih[a], tarih[b]
                ikisi = (ta.notna() & tb.notna()).to_numpy()
                nb = int(ikisi.sum())
                if nb < ESIT_EN_AZ:
                    continue
                fark = (tb.dt.normalize() - ta.dt.normalize()).dt.days[ikisi]
                ayni_gun, a_once, b_once = int((fark == 0).sum()), int((fark > 0).sum()), int((fark < 0).sum())
                # AYNI GUN: biri otekinin TARIH KISMI (or. islem tarihi ile islemin zaman damgasi). Saat tasiyan kolon kaynaktir,
                # saatsiz olan ondan turemistir. Ikisi de saat tasiyorsa bu bulgu yazilmaz (iki ayri an).
                sa, sb = saatli_mi(a), saatli_mi(b)
                if float(ayni_gun) / nb >= TUREME_ORAN and not (sa and sb) and not any(o == b for o, _m in esit.get(a, [])):
                    x, d = (b, a) if sa else (a, b)
                    cikti.append(gun_bulgusu(x, d, nb, ayni_gun, sa or sb))
                    if ayni_gun == nb:
                        continue            # (her satirda ayni gun: «hangisi once» bulgusu bir sey soylemez)
                once, sonra = (a, b) if a_once >= b_once else (b, a)
                uyan = ayni_gun + max(a_once, b_once)
                if float(uyan) / nb < TARIH_SIRA_ORAN:
                    continue
                cikti.append(_bulgu("tarih_sirasi", [once, sonra], nb, uyan, "%s ≤ %s" % (once, sonra),
                                    "İKİ TARİH: %s ile %s, ikisi de dolu %s satırda: %s satırda aynı gün, %s satırda %s daha önce, %s satırda %s daha önce (%s, %s kolonundan sonra değil: yüzde %s); gün farkı en az %s, medyan %s, en çok %s"
                                    % (a, b, binlik(nb), binlik(ayni_gun), binlik(a_once), a, binlik(b_once), b, once, sonra, pay_metni(uyan, nb),
                                       binlik(int(fark.abs().min())), hucre_metni(round(float(fark.abs().median()), 3)).replace(".", ","), binlik(int(fark.abs().max()))), 3.5))
    except Exception:           # pylint: disable=broad-except
        pass
    # ---- ICERIYOR: A metni B degerini icinde tasiyor ----
    try:
        metinli = [k for k in kol if X[k] is None and k not in tarih and ndolu[k]]
        ort = dict((k, float(pd.Series(D[k], dtype=object).astype(str).str.len().sum()) / max(1, ndolu[k])) for k in kol)
        S, Sp = {}, {}

        def sade(k, hepsi):
            hedef = S if hepsi else Sp
            if k not in hedef:
                hedef[k] = [_sade(x) for x in (D[k] if hepsi else D[k][pi])]
            return hedef[k]

        def icerme(a, b, hepsi):
            sa, sb = sade(a, hepsi), sade(b, hepsi)
            ikisi = e = 0
            for x, y in zip(sa, sb):
                if x and y:
                    ikisi += 1
                    if y != x and y in x:
                        e += 1
            return ikisi, e
        for a in metinli:
            for b in kol:
                if b == a or b in tarih or ort[b] < ICERME_UZUNLUK or ort[a] <= ort[b] or nt[b] <= 1:
                    continue
                ikisi, e = icerme(a, b, not on_eleme)
                if ikisi < ESIT_EN_AZ:
                    continue
                if on_eleme:
                    if float(e) / ikisi < ICERME_ORAN - 0.1:
                        continue
                    ikisi, e = icerme(a, b, True)
                if float(e) / ikisi >= ICERME_ORAN:
                    cikti.append(_bulgu("icerir", [a, b], ikisi, e, "%s, %s değerini içeriyor" % (a, b),
                                        "İÇERİYOR: %s metni, %s kolonunun değerini içinde taşıyor: ikisi de dolu %s satırın %s tanesinde (yüzde %s)"
                                        % (a, b, binlik(ikisi), binlik(e), pay_metni(e, ikisi)), 3.0 + float(e) / ikisi))
    except Exception:           # pylint: disable=broad-except
        pass
    # ---- DEGERLE BASLIYOR: A degeri B degeriyle basliyor (kisa kodlar da; or. alt kod ust kodla, hesap numarasi sube koduyla) ----
    try:
        icerenler = set((b_["kolonlar"][0], b_["kolonlar"][1]) for _o, b_ in cikti if b_["tur"] == "icerir")

        def baslama(a, b, satirlar=None):
            da, db = (D[a], D[b]) if satirlar is None else (D[a][satirlar], D[b][satirlar])
            ikisi = e = 0
            for x, y in zip(da, db):
                if x and y:
                    ikisi += 1
                    if x != y and str(x).startswith(str(y)):
                        e += 1
            return ikisi, e
        for a in metinli:
            for b in kol:
                if b == a or b in tarih or (a, b) in icerenler or ort[b] < BASLAMA_UZUNLUK or ort[a] <= ort[b] or nt[b] <= 1:
                    continue
                ikisi, e = baslama(a, b, pi if on_eleme else None)
                if ikisi < ESIT_EN_AZ or float(e) / ikisi < BASLAMA_ORAN - (0.05 if on_eleme else 0.0):
                    continue
                if on_eleme:
                    ikisi, e = baslama(a, b)
                if float(e) / ikisi >= BASLAMA_ORAN:
                    cikti.append(_bulgu("ile_basliyor", [a, b], ikisi, e, "%s, %s değeriyle başlıyor" % (a, b),
                                        "DEĞERLE BAŞLIYOR: %s değeri, %s kolonunun değeriyle başlıyor: ikisi de dolu %s satırın %s tanesinde (yüzde %s)"
                                        % (a, b, binlik(ikisi), binlik(e), pay_metni(e, ikisi)), 3.2))
    except Exception:           # pylint: disable=broad-except
        pass
    # ---- BIRLIKTE BOS / YALNIZ BIRI DOLU: iki kolonun bosluk oruntusu ----
    try:
        def bosluk_bulgusu(tur, kolonlar, bakilan, uyan, gosterim, metin, oncelik):
            o, bb = _bulgu(tur, kolonlar, bakilan, uyan, gosterim, metin, oncelik)
            if n >= GUCLU_SATIR and bb.get("zayif"):       # (bakilan = bos satirlar: az olmasi dogaldir; okunan satir yeterliyse zayif degil)
                bb.pop("zayif")
                bb["metin"] = bb["metin"].rsplit(" [", 1)[0]
                o += 10.0
            return o, bb
        eksikli = [k for k in kol if n - ndolu[k] >= ESIT_EN_AZ and ndolu[k] >= ESIT_EN_AZ]
        for i, a in enumerate(eksikli):
            for b in eksikli[i + 1:]:
                ikisi_bos = int((~dolu[a] & ~dolu[b]).sum())
                biri_bos = (n - ndolu[a]) + (n - ndolu[b]) - ikisi_bos
                if ikisi_bos >= ESIT_EN_AZ and float(ikisi_bos) / biri_bos >= BOSLUK_ORAN:
                    cikti.append(bosluk_bulgusu("birlikte_bos", [a, b], biri_bos, ikisi_bos, "%s ile %s birlikte boş" % (a, b),
                                                "BİRLİKTE BOŞ: %s ile %s aynı satırlarda boş: en az birinin boş olduğu %s satırın %s tanesinde ikisi de boş (yüzde %s)"
                                                % (a, b, binlik(biri_bos), binlik(ikisi_bos), pay_metni(ikisi_bos, biri_bos)), 1.5))
                    continue
                yalniz = biri_bos - ikisi_bos
                if min(ndolu[a], ndolu[b]) >= BOSLUK_DOLU_EN_AZ * n and float(yalniz) / n >= BOSLUK_ORAN:
                    cikti.append(bosluk_bulgusu("biri_dolu", [a, b], n, yalniz, "%s ya da %s dolu (ikisi birden değil)" % (a, b),
                                                "YALNIZ BİRİ DOLU: %s ile %s birlikte dolu olmuyor: %s satırın %s tanesinde yalnız biri dolu (yüzde %s)"
                                                % (a, b, binlik(n), binlik(yalniz), pay_metni(yalniz, n)), 1.4))
    except Exception:           # pylint: disable=broad-except
        pass
    # ---- BELIRLIYOR / BIREBIR ----
    try:
        az = [k for k in kol if 2 <= nt[k] <= BELIRLEME_TEKIL and k not in tarih]

        def esleme(a, b, satirlar=None):
            """Ikisi de dolu satirlarda: (satir, A'ya gore en sik B'ye uyan satir, tersi, farkli A, farkli B, en sik A, en sik B, ciftler)."""
            ca, cb = (kod[a], kod[b]) if satirlar is None else (kod[a][satirlar], kod[b][satirlar])
            m = (ca >= 0) & (cb >= 0)
            nb = int(m.sum())
            if not nb:
                return (0, 0, 0, 0, 0, 0, 0, None)
            kb = nt[b]
            u, adet = np.unique(ca[m] * kb + cb[m], return_counts=True)
            ua, ub = u // kb, u % kb
            ma, mb = np.zeros(nt[a], dtype="int64"), np.zeros(kb, dtype="int64")
            np.maximum.at(ma, ua, adet)
            np.maximum.at(mb, ub, adet)
            sa, sb = np.bincount(ua, weights=adet, minlength=nt[a]), np.bincount(ub, weights=adet, minlength=kb)
            return (nb, int(ma.sum()), int(mb.sum()), int((sa > 0).sum()), int((sb > 0).sum()), int(sa.max()), int(sb.max()), (ua, ub, adet))

        def yeter(nb, uyan, hedef_tekil, hedef_en_sik, kaynak_tekil):
            hata = nb - uyan
            return (hedef_tekil >= 2 and kaynak_tekil >= 2 and float(nb) / kaynak_tekil >= DEGER_BASINA_EN_AZ
                    and hata <= BELIRLEME_HATA * nb and hata <= BELIRLEME_KAZANC * (nb - hedef_en_sik))

        def guc(nb, kaynak_tekil):
            return "az_satir" if nb < GUCLU_SATIR else "az_tekrar" if float(nb) / kaynak_tekil < DEGER_BASINA_SATIR else ""
        for i, a in enumerate(az):
            for b in az[i + 1:]:
                if (a, b) in tam_ayni:
                    continue    # (ayni deger bulgusu zaten soyluyor)
                if on_eleme:
                    nb, ab, ba = esleme(a, b, pi)[:3]
                    if nb < ESIT_EN_AZ or max(ab, ba) < 0.99 * nb:
                        continue
                nb, ab, ba, ta, tb, sa, sb, cift = esleme(a, b)
                if nb < BELIRLEME_EN_AZ:
                    continue
                a_b, b_a = yeter(nb, ab, tb, sb, ta), yeter(nb, ba, ta, sa, tb)
                if a_b and b_a:
                    uyan, ornek = min(ab, ba), ""
                    if uyan == nb and guvenli[a] and guvenli[b] and ta <= 8:
                        ua, ub, adet = cift
                        ornek = " (" + "; ".join("«%s» ↔ «%s»" % (str(tekil[a][x])[:30], str(tekil[b][y])[:30])
                                                  for x, y in sorted(zip(ua.tolist(), ub.tolist()), key=lambda c: (str(tekil[a][c[0]]), str(tekil[b][c[1]])))) + ")"
                    cikti.append(_bulgu("birebir", [a, b], nb, uyan, "%s ↔ %s" % (a, b),
                                        "BİREBİR: %s ile %s değerleri birebir eşleşiyor: ikisi de dolu %s satırın %s tanesinde (yüzde %s); %s farklı %s değeri, %s farklı %s değeri (biri diğerinin başka bir kodlaması olabilir)%s"
                                        % (a, b, binlik(nb), binlik(uyan), pay_metni(uyan, nb), binlik(ta), a, binlik(tb), b, ornek), 4.5, guc(nb, max(ta, tb))))
                elif a_b or b_a:
                    x, y, uyan, tx = (a, b, ab, ta) if a_b else (b, a, ba, tb)
                    cikti.append(_bulgu("belirler", [x, y], nb, uyan, "%s → %s" % (x, y),
                                        "BELİRLİYOR: %s değeri %s değerini tek başına belirliyor: ikisi de dolu %s satırın %s tanesinde (yüzde %s); %s farklı %s değeri"
                                        % (x, y, binlik(nb), binlik(uyan), pay_metni(uyan, nb), binlik(tx), x), 2.5, guc(nb, tx)))
    except Exception:           # pylint: disable=broad-except
        pass
    # ---- TOPLAM / FARK: A = B + C, A = B - C ----
    try:
        olcu = [k for k in kol if X[k] is not None and guvenli[k] and k not in tarih and nt[k] > 5][:TOPLAM_KOLON]

        def dene(a, b, c, satirlar=None):
            xa, xb, xc = (X[a], X[b], X[c]) if satirlar is None else (X[a][satirlar], X[b][satirlar], X[c][satirlar])
            gec = ~(np.isnan(xa) | np.isnan(xb) | np.isnan(xc))
            nb = int(gec.sum())
            if nb < BELIRLEME_EN_AZ:
                return nb, []
            xa, xb, xc = xa[gec], xb[gec], xc[gec]
            tol = 1e-6 * (1.0 + np.abs(xa))
            if float((np.abs(xa - xb) <= tol).sum()) / nb >= TOPLAM_ORAN or float((np.abs(xa - xc) <= tol).sum()) / nb >= TOPLAM_ORAN:
                return nb, []   # (A zaten B ya da C ile ayni: ucuncu kolon cogu satirda sifir)
            return nb, [(ad, int((np.abs(xa - deger) <= tol).sum())) for ad, deger in
                        (((b, "+", c), xb + xc), ((b, "-", c), xb - xc), ((c, "-", b), xc - xb))]
        uclu = {}               # ayni uc kolon tek bulgu (A = B + C ile B = A - C ayni seyi soyler): toplam yazimi yeglenir
        for a in olcu:
            for i, b in enumerate(olcu):
                for c in olcu[i + 1:]:
                    if a in (b, c):
                        continue
                    if on_eleme:
                        nb, sonuc = dene(a, b, c, pi)
                        if not any(float(e) / nb >= TOPLAM_ORAN - 0.05 for _ad, e in sonuc):
                            continue
                    nb, sonuc = dene(a, b, c)
                    for islem, e in sonuc:
                        ad = "%s %s %s" % islem
                        if float(e) / nb >= TOPLAM_ORAN and (frozenset((a, b, c)) not in uclu or islem[1] == "+"):
                            uclu[frozenset((a, b, c))] = _bulgu("toplam", [a, b, c], nb, e, "%s = %s" % (a, ad),
                                                                "TOPLAM / FARK: %s = %s: üçü de dolu %s satırın %s tanesinde (yüzde %s)" % (a, ad, binlik(nb), binlik(e), pay_metni(e, nb)), 5.0,
                                                                ek={"islem": list(islem)})
        cikti.extend(uclu.values())
    except Exception:           # pylint: disable=broad-except
        pass
    cikti.sort(key=lambda x: -x[0])
    gorulen, sirali = set(), []
    for _o, b in cikti:
        anahtar = (b["tur"], b["gosterim"])
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            sirali.append(b)
    return sirali[:BULGU_EN_COK]


def kur(df, yontem, kaynak="", filtreli=False):
    """Verilen satirlardan ILISKI KAYDI: {"surum", "yontem", "satir", "kolon", "kolon_toplam", "kaynak", "filtreli",
    "bulgular"}. yontem: YONTEMLER. kaynak: satirlarin nereden geldigi ("hizli": hizli taramanin okudugu dosyalar,
    "tablo", "okuma"; bilgi icin). filtreli: satirlar on filtreden gecenler."""
    return {"surum": SURUM, "yontem": yontem if yontem in YONTEMLER else "ilk", "satir": int(len(df)),
            "kolon": min(len(df.columns), KOLON_EN_COK), "kolon_toplam": int(len(df.columns)), "kaynak": str(kaynak or ""),
            "filtreli": bool(filtreli), "bulgular": bul(df)}


def sec(iliski, kolonlar):
    """Kayitli iliski kaydinin, YALNIZ verilen kolonlara dair bulgulari (tablodan kolon cikarildiysa onun bulgusu
    gitmez). Kayit yoksa / taninmiyorsa (kolon ozeti bu ozellikten once hesaplanmis) None."""
    if not isinstance(iliski, dict) or iliski.get("surum") != SURUM or iliski.get("yontem") not in YONTEMLER \
            or not isinstance(iliski.get("bulgular"), list) or not int(iliski.get("satir") or 0):
        return None
    var = set(str(k) for k in kolonlar)
    bulgular = [dict(b) for b in iliski["bulgular"]
                if isinstance(b, dict) and b.get("tur") in TUR_ADLARI and isinstance(b.get("kolonlar"), list)
                and len(b["kolonlar"]) >= 2 and all(str(k) in var for k in b["kolonlar"]) and b.get("metin")]
    return dict(iliski, bulgular=bulgular[:BULGU_EN_COK])


def dayanak_metni(iliski):
    """Dil modeline giden dayanak: (aciklama, cumlede kullanilacak soz). Sayilar binlik ayracli."""
    n = binlik(iliski.get("satir") or 0)
    ek = " (ön filtreden geçen satırlar)" if iliski.get("filtreli") else ""
    if iliski.get("yontem") == "tamami":
        return "tablonun TAMAMI: %s satır%s" % (n, ek), "tablonun tamamında (%s satır)" % n
    if iliski.get("yontem") == "rastgele":
        if iliski.get("kaynak") == "hizli":         # (cok buyuk tablo: yalniz hizli taramanin okudugu dosyalar)
            return ("hızlı taramanın okuduğu DOSYALARDAN rastgele seçilen %s satır%s; tablonun tamamı DEĞİL, okunmayan dosyalar farklı olabilir" % (n, ek),
                    "seçilen %s satırda" % n)
        return "tablodan RASTGELE seçilen %s satır%s; tablonun tamamı DEĞİL" % (n, ek), "rastgele %s satırda" % n
    return "tablonun İLK %s satırı; tablonun tamamı DEĞİL, ilk satırlar tablonun tamamını temsil etmeyebilir" % n, "ilk %s satırda" % n


def tam_sayimi(b, iliski=None):
    """Bulgunun TABLONUN TAMAMINDAKI sayimi: {"durum", "bakilan", "uyan", "neden"}.
    durum: "sayildi" (iliski_tam butun satirlarda saydi; ya da bulgu zaten tablonun tamamindan olculdu) |
           "sayilamadi" (kural Spark'ta ayni anlamla yazilamadi / sorgu calismadi; nedeni yazar) |
           "yok" (yalniz secilen satirlarda olculdu; tablonun tamaminda SAYILMADI)."""
    tam = b.get("tam") if isinstance(b.get("tam"), dict) else {}
    if tam.get("durum") == "sayildi":
        return {"durum": "sayildi", "bakilan": int(tam.get("bakilan") or 0), "uyan": int(tam.get("uyan") or 0), "neden": ""}
    if isinstance(iliski, dict) and iliski.get("yontem") == "tamami":
        return {"durum": "sayildi", "bakilan": int(b.get("bakilan") or 0), "uyan": int(b.get("uyan") or 0), "neden": ""}
    if tam.get("durum") == "sayilamadi":
        return {"durum": "sayilamadi", "bakilan": None, "uyan": None, "neden": str(tam.get("neden") or "")}
    return {"durum": "yok", "bakilan": None, "uyan": None, "neden": ""}


def tam_metni(b, iliski=None):
    """Dil modeline giden bulgu cumlesinin SONUNA eklenen, tablonun tamamina dair bilgi (sayilar kodun saydigidir)."""
    if isinstance(iliski, dict) and iliski.get("yontem") == "tamami":
        return ""               # (bulgunun kendisi tablonun tamamindan)
    t = tam_sayimi(b, iliski)
    if t["durum"] == "sayildi":
        uymayan = t["bakilan"] - t["uyan"]
        return (" | TABLONUN TAMAMINDA SAYILDI: %s satırın %s tanesinde (yüzde %s); %s" % (
            binlik(t["bakilan"]), binlik(t["uyan"]), pay_metni(t["uyan"], t["bakilan"]) if t["bakilan"] else "0",
            "uymayan satır YOK" if not uymayan else "%s satır UYMUYOR: «hep», «her zaman», «aynıdır», «kopyasıdır» YAZMA; uymayan satır sayısını söyle" % binlik(uymayan)))
    return (" | TABLONUN TAMAMINDA SAYILMADI: yalnız seçilen satırlarda ölçüldü. Bu ilişki için «hep», «her zaman», «aynıdır», «kopyasıdır», "
            "«sağlar» YAZMA; seçilen satırlarda görüldüğünü ve tablonun tamamında doğrulanmadığını söyle")


def sayfa_kaydi(iliski):
    """Yorumla birlikte saklanan ve sayfaya giden kayit: dayanak + yapili bulgular (dil modeline giden cumle haric).
    Her bulguda "tam": tablonun tamamindaki sayimi (tam_sayimi)."""
    return {"yontem": iliski.get("yontem"), "satir": int(iliski.get("satir") or 0), "kaynak": iliski.get("kaynak") or "",
            "filtreli": bool(iliski.get("filtreli")), "tam_satir": iliski.get("tam_satir"), "kolon": int(iliski.get("kolon") or 0),
            "bulgular": [{"tur": b["tur"], "ad": TUR_ADLARI[b["tur"]], "kolonlar": list(b["kolonlar"]), "gosterim": b.get("gosterim") or ", ".join(b["kolonlar"]),
                          "bakilan": int(b.get("bakilan") or 0), "uyan": int(b.get("uyan") or 0), "zayif": b.get("zayif") or "",
                          "tam": tam_sayimi(b, iliski)}
                         for b in iliski.get("bulgular") or []]}


# ===========================================================================
# OKUMA YOLU: parcalar gecerken tablonun RASTGELE satirlari
# ===========================================================================
class Hazne(object):
    """Kolon ozetinin okuma yolunda (tam_ozet.hesapla) tablonun parcalari gecerken RASTGELE satir tutar: her satira
    rastgele bir anahtar verilir, en kucuk anahtarli `sinir` satir kalir (her satir esit olasilikla). Tablo sinirdan
    kucukse hepsi kalir (yontem "tamami"). Hata verirse kapanir: ozet etkilenmez, iliski kaydi yazilmaz."""

    def __init__(self, tohum=20261204):
        import numpy as np
        self.rng = np.random.RandomState(tohum)
        self.df, self.anahtar, self.kolonlar, self.sinir, self.esik = None, None, None, None, None
        self.gorulen, self.kapali = 0, False

    def gor(self, parca):
        """Parcayi DEGISTIRMEDEN geri verir (uretecin arasina konur)."""
        if not self.kapali:
            try:
                self._ekle(parca)
            except Exception:   # pylint: disable=broad-except
                self.kapali, self.df = True, None
        return parca

    def _ekle(self, parca):
        import numpy as np
        import pandas as pd
        n = int(len(parca))
        if not n:
            return
        if self.kolonlar is None:
            self.kolonlar = list(parca.columns)[:KOLON_EN_COK]
            self.sinir = satir_siniri(len(self.kolonlar))
        self.gorulen += n
        anahtar = self.rng.random_sample(n)
        al = parca[[c for c in self.kolonlar if c in parca.columns]]
        if self.esik is not None:
            sec_ = anahtar < self.esik
            if not sec_.any():
                return
            al, anahtar = al[sec_], anahtar[sec_]
        self.df = al if self.df is None else pd.concat([self.df, al], ignore_index=True)
        self.anahtar = anahtar if self.anahtar is None else np.concatenate([self.anahtar, anahtar])
        if len(self.anahtar) > self.sinir:
            kalan = np.sort(np.argpartition(self.anahtar, self.sinir - 1)[:self.sinir])
            self.df, self.anahtar = self.df.iloc[kalan].reset_index(drop=True), self.anahtar[kalan]
            self.esik = float(self.anahtar.max())

    def bitir(self, filtreli=False):
        """Iliski kaydi; satir yoksa / hazne kapandiysa None."""
        if self.kapali or self.df is None or not len(self.df):
            return None
        try:
            return kur(self.df, "tamami" if self.gorulen <= self.sinir else "rastgele", kaynak="okuma", filtreli=filtreli)
        except Exception:       # pylint: disable=broad-except
            return None
