# -*- coding: utf-8 -*-
"""fe_agent/tablo_yorum.py - KAYNAK TABLONUN DIL MODELI YORUMU («Kaynak Tablolar», 01 Ilk Satirlar + Kolon Ozeti ve 03).

IKI DAYANAK (ikisi de olmadan yorum BASLAMAZ)
  - ILK SATIRLAR: ornek degerler ve kolonlar arasi iliskiler (yalniz gorulen satirlar icin gecerli).
  - KOLON OZETI (tablonun tamami): her kolonun bos orani, farkli deger sayisi, araligi. «Her satirda farkli (benzersiz)»,
    «tek degerli», «tamami bos» HUKUMLERI YALNIZ BURADAN verilir (ozet_bulgulari): ilk 20 satirda benzersiz gorunen
    kolon tablonun tamaminda tekrar ediyor olabilir.

NE YAPAR
  Kullanici «Dil Modeline Yorumlat» deyince tablonun EKRANDA GORULEN ilk N satiri (20 / 100 / 500 / 1.000) okunur ve
  iki adim calisir:
    1) BULGULAR (bu dosya; yalniz Python): her kolonun profili (dolu / bos / farkli deger, sayi dagilimi, en sik degerler,
       tarih araligi, ozel degerler) ve KOLONLAR ARASI ILISKILER (ayni deger, bir kolonun digerinden turemesi, birinin
       digerini icermesi, biri digerini belirliyor mu, toplam / fark, tekrar eden satirlar). BUTUN SAYILAR BURADA hesaplanir.
    2) YORUM (dil modeli): bulgulari, varsa Tablo Aciklamasini, varsa kolon aciklamalarini ve varsa ONCEKI yorumu
       okuyup yazar: tablo ne tutuyor, her kolon ne, kolonlar arasi iliskiler, hassas bilgiler, veri kalitesi, modele
       girecek veri icin neler uretilebilir ve (onceki yorum varsa) oncekine gore ne degisti.
  Dil modeli SAYI HESAPLAMAZ: yazdigi her sayi kendisine verilen metinde gecmelidir; gecmeyen sayiyi tasiyan cumle
  ekrana cikmaz (bkz. _sayi_suz).

KISISEL VERI
  Kisisel veri / kimlik benzeri / uzun metin kolonlarinin HICBIR gercek degeri dil modeline gitmez (karar:
  sozluk._ornek_guvenli_mi; platformun kolon aciklamalarinda kullandigi ayni kural). O kolonlar icin yalniz sekil bilgisi
  gider: uzunluk, karakter turu, kelime sayisi, desen adi. Iliski satirlarinda yalniz kolon ADLARI ve satir sayilari vardir.

SAKLAMA (tablonun kaydinda)
  t["yorumlar"]    : [{"zaman", "satir", "aciklama" (o sirada kullanilan tablo aciklamasi), "aciklama_onay", "yorum"}]
                     son YORUM_EN_COK yorum durur: oncesi ve sonrasi okunabilir.
  t["kolon_yorum"] : {kolon: {"metin", "elle"}}; 03'te gorunur. Kullanici duzenlerse "elle" olur ve dil modeli artik o
                     kolonun yorumunu DEGISTIRMEZ (metni bosaltilirsa yeniden dil modelininki gelir).
KENDILIGINDEN YENILEME
  Yorum bir kez alindiysa ve Tablo Aciklamasi sonradan yazilir / degisirse yorum ayni satir sayisiyla kendiliginden
  yenilenir (bkz. aciklama_degisti); yeni yorum «oncekine gore ne degisti» bolumunu de tasir.
"""
import re
import threading
import time

from fe_agent.akis_durum import AdimHatasi

YORUM_EN_COK = 6            # tabloda saklanan yorum sayisi (eskisi duser)
KOLON_EN_COK = 120          # dil modeline giden en cok kolon
ILISKI_KOLON_EN_COK = 60    # kolonlar arasi iliski bu kadar kolonda aranir (cift sayisi karesiyle buyur)
ILISKI_EN_COK = 70          # dil modeline giden en cok iliski satiri
ESIT_ORAN = 0.2             # iki kolonun AYNI oldugu satir payi bundan azsa yazilmaz
ESIT_EN_AZ = 5              # ... ve en az bu kadar satirda ayni olmali
TUREME_ORAN = 0.9           # «X, D tarihinin yil-ayi» demek icin gereken pay
ICERME_ORAN = 0.6           # «A metni B degerini iceriyor» demek icin gereken pay
ICERME_UZUNLUK = 4          # icerilen degerin ortalama uzunlugu en az
BELIRLEME_TEKIL = 30        # «A, B'yi belirliyor» yalniz bu kadar farkli degerli kolonlarda aranir
BELIRLEME_EN_AZ = 10
TOPLAM_KOLON = 12           # toplam / fark iliskisi en cok bu kadar sayi kolonunda aranir
TOPLAM_ORAN = 0.95
EN_SIK = 8                  # guvenli kolonda gosterilen en sik deger sayisi
OZEL_DEGERLER = (-999999, -99999, -9999, -999, -99, -1, 999, 9999, 99999, 999999)
METIN_EN_UZUN = 700         # yorumdaki bir madde / kolon yorumu
OZET_EN_UZUN = 1800
MADDE_EN_COK = 30
ZAMAN_ASIMI = 240.0
OZET_GEREK = "Önce kolon özetini hesaplayın: yorum ilk satırlarla birlikte kolon özetine dayanır."
ONCEKI_BUTCE = 5000
ACIKLAMA_BUTCE = 3000
BOLUMLER = (("iliskiler", "Kolonlar Arası İlişkiler"), ("hassas", "Hassas Bilgiler"), ("kalite", "Veri Kalitesi"),
            ("uretilebilir", "Modele Girecek Veri İçin Üretilebilecekler"), ("degisim", "Öncekine Göre Değişen"))


# ===========================================================================
# 1) BULGULAR (yalniz Python; butun sayilar burada)
# ===========================================================================
def _metin(v):
    from fe_agent import kaynak_sayfa as ks
    return ks._hucre(v)


def _sade(m):
    """Buyuk / kucuk harf ve Turkce i farki gozetmeden karsilastirma icin."""
    return str(m).replace("İ", "i").replace("I", "i").replace("ı", "i").lower()


def _tarih_serisi(s):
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


def _karakter_turu(metinler):
    """Degerlerin karakter turu (deger yazilmaz): yalniz rakam / onaltilik / harf / harf ve rakam / karisik."""
    if not metinler:
        return ""
    if all(re.match(r"^-?\d+$", m) for m in metinler):
        return "yalnız rakam"
    if all(re.match(r"^[0-9A-Fa-f]+$", m) for m in metinler):
        return "rakam ve A-F harfleri (onaltılık kod görünümünde)"
    if all(re.match(r"^[^\W\d_]+(?:[ .'-][^\W\d_]+)*$", m, re.U) for m in metinler):
        return "yalnız harf (kelimeler)"
    if all(re.match(r"^[0-9A-Za-z]+$", m) for m in metinler):
        return "harf ve rakam (bitişik)"
    return "harf, rakam ve işaret karışık"


def _sayi_yaz(x):
    return _metin(round(float(x), 3))


def bulgular(df):
    """Okunan satirlardan dil modeline gidecek bulgular. Doner: {"satir", "kolon", "kolonlar": [satir metinleri],
    "iliskiler": [satir metinleri], "genel": [satir metinleri], "hassas": [kolon adlari]}."""
    import numpy as np
    import pandas as pd
    from fe_agent import sozluk
    n = int(len(df))
    kolonlar = [str(c) for c in df.columns][:KOLON_EN_COK]
    M, bilgi, satirlar, hassas, tarihler = {}, {}, [], [], {}
    for k in kolonlar:
        s = df[k]
        m = [_metin(v) for v in s.tolist()]
        M[k] = m
        dolu_m = [x for x in m if x != ""]
        dolu, tekil = len(dolu_m), len(set(dolu_m))
        sayisal = bool(pd.api.types.is_numeric_dtype(s)) and not pd.api.types.is_bool_dtype(s)
        try:
            guvenli, neden = sozluk._ornek_guvenli_mi(s, n, k)
        except Exception:       # pylint: disable=broad-except
            guvenli, neden = False, "denetlenemedi"
        t = _tarih_serisi(s)
        if t is not None and int(t.notna().sum()) >= max(1, int(0.9 * dolu)):
            tarihler[k] = t
        b = {"dolu": dolu, "tekil": tekil, "sayisal": sayisal, "guvenli": guvenli, "tarih": k in tarihler}
        bilgi[k] = b
        parca = ["%s | %s" % (k, "tarih" if k in tarihler else "sayı" if sayisal else "metin"), "dolu %d / %d satır" % (dolu, n), "farklı değer %d" % tekil]
        try:
            if not dolu:
                parca.append("HEPSİ BOŞ")
            elif tekil == 1:
                parca.append("TEK DEĞER (sabit)" + ((": " + dolu_m[0][:60]) if guvenli else ""))
            elif tekil == dolu:
                parca.append("her dolu satırda farklı")
            if k in tarihler:
                td = tarihler[k].dropna()
                parca.append("en erken %s, en geç %s" % (str(td.min())[:10], str(td.max())[:10]))
                saatli = int(((td.dt.hour != 0) | (td.dt.minute != 0) | (td.dt.second != 0)).sum())
                if saatli:
                    parca.append("saat bilgisi olan satır %d" % saatli)
            elif dolu and tekil > 1 and guvenli:
                if sayisal:
                    sn = pd.to_numeric(s, errors="coerce").dropna()
                    if len(sn):
                        q = sn.quantile([0, .25, .5, .75, 1]).tolist()
                        parca.append("en küçük %s, çeyrek %s, medyan %s, üst çeyrek %s, en büyük %s" % tuple(_sayi_yaz(x) for x in q))
                        b["olcu"] = True
                if not sayisal or tekil <= 12:
                    sayim = pd.Series(dolu_m).value_counts().head(EN_SIK)
                    parca.append("en sık değerler: " + ", ".join("«%s» %d satır" % (str(d)[:40], int(a)) for d, a in sayim.items()))
            elif dolu and not guvenli:
                hassas.append(k)
                uz = [len(x) for x in dolu_m]
                sekil = ["DEĞERLER PAYLAŞILMADI (%s)" % neden, "uzunluk %d - %d karakter" % (min(uz), max(uz)), _karakter_turu(dolu_m)]
                kelime = [len(x.split()) for x in dolu_m]
                if max(kelime) > 1:
                    sekil.append("kelime sayısı %d - %d" % (min(kelime), max(kelime)))
                parca += [x for x in sekil if x]
            if sayisal and dolu:
                sn = pd.to_numeric(s, errors="coerce").dropna()
                ozel = [(o, int((sn == o).sum())) for o in OZEL_DEGERLER if int((sn == o).sum())]
                if ozel and tekil > len(ozel):
                    parca.append("özel değer olabilir: " + ", ".join("%d (%d satır)" % x for x in ozel))
                    b["ozel"] = True
        except Exception:       # pylint: disable=broad-except
            pass                # (bu kolonun ayrintisi hesaplanamadi: temel bilgisi yine gider)
        satirlar.append("- " + " | ".join(parca))
    # ---- kolonlar arasi iliskiler ----
    ilk = kolonlar[:ILISKI_KOLON_EN_COK]
    D = dict((k, np.array(M[k], dtype=object)) for k in ilk)
    dolu_maske = dict((k, D[k] != "") for k in ilk)
    iliski = []                 # (oncelik, metin)
    esit = {}                   # kolon -> [(diger, esit satir maskesi)]
    try:
        for i, a in enumerate(ilk):
            for b_ in ilk[i + 1:]:
                if bilgi[a]["tekil"] <= 1 and bilgi[b_]["tekil"] <= 1:
                    continue
                ikisi = dolu_maske[a] & dolu_maske[b_]
                nb = int(ikisi.sum())
                if nb < ESIT_EN_AZ:
                    continue
                ayni = ikisi & (D[a] == D[b_])
                e = int(ayni.sum())
                if e >= ESIT_EN_AZ and float(e) / nb >= ESIT_ORAN:
                    iliski.append((2.0 + float(e) / nb, "AYNI DEĞER: %s ile %s, ikisi de dolu %d satırın %d tanesinde aynı" % (a, b_, nb, e)
                                   + (" (HEPSİNDE aynı: biri diğerinin kopyası olabilir)" if e == nb else "")))
                    esit.setdefault(a, []).append((b_, ayni))
                    esit.setdefault(b_, []).append((a, ayni))
    except Exception:           # pylint: disable=broad-except
        pass                    # (bu ilişki türü hesaplanamadı: diğerleri yine gider)
    try:
        for a, liste in esit.items():           # A her satirda B ya da C'ye esit (yone gore degisen kolon)
            kismi = [(b_, mk) for b_, mk in liste if int(mk.sum()) < int(dolu_maske[a].sum())]
            for i, (b_, mb) in enumerate(kismi):
                for c_, mc in kismi[i + 1:]:
                    da = int(dolu_maske[a].sum())
                    if da >= ESIT_EN_AZ and int((mb | mc).sum()) >= 0.95 * da:
                        iliski.append((4.0, "İKİSİNDEN BİRİ: %s, dolu %d satırın %d tanesinde %s kolonuna, %d tanesinde %s kolonuna eşit; %d satırda ikisinden birine eşit"
                                       % (a, da, int(mb.sum()), b_, int(mc.sum()), c_, int((mb | mc).sum()))))
    except Exception:           # pylint: disable=broad-except
        pass                    # (bu ilişki türü hesaplanamadı: diğerleri yine gider)
    try:
        for d, t in tarihler.items():           # tarihten tureyen kolonlar; iki tarihin sirasi
            if d not in D:
                continue
            gecerli = t.notna().values
            bicim = {"yıl-ay (YYYYAA)": t.dt.strftime("%Y%m"), "yıl-ay-gün (YYYYAAGG)": t.dt.strftime("%Y%m%d"), "yıl (YYYY)": t.dt.strftime("%Y")}
            for x in ilk:
                if x == d:
                    continue
                ikisi = gecerli & dolu_maske[x]
                nb = int(ikisi.sum())
                if nb < ESIT_EN_AZ:
                    continue
                for ad, seri in bicim.items():
                    dz = np.array(seri.fillna("").tolist(), dtype=object)
                    e = int((ikisi & (D[x] == dz)).sum())
                    if float(e) / nb >= TUREME_ORAN and x not in tarihler:
                        iliski.append((5.0, "TARİHTEN TÜREMİŞ: %s, %s tarihinin %s yazımına eşit: %d / %d satır" % (x, d, ad, e, nb)))
                        break
                else:
                    if not bilgi[x]["sayisal"] and x not in tarihler:
                        dz = t.dt.strftime("%Y%m%d").fillna("").tolist()
                        e = sum(1 for j in range(n) if ikisi[j] and len(D[x][j]) > 8 and D[x][j].startswith(dz[j]))
                        if float(e) / nb >= TUREME_ORAN:
                            iliski.append((5.0, "TARİHLE BAŞLIYOR: %s değeri, %s tarihinin YYYYAAGG yazımıyla başlıyor: %d / %d satır" % (x, d, e, nb)))
    except Exception:           # pylint: disable=broad-except
        pass                    # (bu ilişki türü hesaplanamadı: diğerleri yine gider)
    try:
        tl = [k for k in ilk if k in tarihler]
        for i, a in enumerate(tl):
            for b_ in tl[i + 1:]:
                ta, tb = tarihler[a], tarihler[b_]
                ikisi = (ta.notna() & tb.notna()).values
                nb = int(ikisi.sum())
                if nb < ESIT_EN_AZ:
                    continue
                fark = (tb.dt.normalize() - ta.dt.normalize()).dt.days[ikisi]
                iliski.append((3.5, "İKİ TARİH: %s ile %s, ikisi de dolu %d satırda: %d satırda aynı gün, %d satırda %s daha önce, %d satırda %s daha önce; gün farkı en az %d, medyan %s, en çok %d"
                               % (a, b_, nb, int((fark == 0).sum()), int((fark > 0).sum()), a, int((fark < 0).sum()), b_, int(fark.abs().min()), _sayi_yaz(fark.abs().median()), int(fark.abs().max()))))
    except Exception:           # pylint: disable=broad-except
        pass                    # (bu ilişki türü hesaplanamadı: diğerleri yine gider)
    try:
        metinli = [k for k in ilk if not bilgi[k]["sayisal"] and k not in tarihler and bilgi[k]["dolu"]]
        ort = dict((k, sum(len(x) for x in M[k] if x) / float(max(1, bilgi[k]["dolu"]))) for k in ilk)
        S = dict((k, [_sade(x) for x in M[k]]) for k in ilk)
        for a in metinli:                       # A metni B degerini iceriyor
            for b_ in ilk:
                if b_ == a or b_ in tarihler or ort[b_] < ICERME_UZUNLUK or ort[a] <= ort[b_] or bilgi[b_]["tekil"] <= 1:
                    continue
                ikisi = [j for j in range(n) if S[a][j] and S[b_][j]]
                if len(ikisi) < ESIT_EN_AZ:
                    continue
                e = sum(1 for j in ikisi if S[b_][j] in S[a][j] and S[b_][j] != S[a][j])
                if float(e) / len(ikisi) >= ICERME_ORAN:
                    iliski.append((3.0 + float(e) / len(ikisi), "İÇERİYOR: %s metni, %s kolonunun değerini içinde taşıyor: %d / %d satır" % (a, b_, e, len(ikisi))))
    except Exception:           # pylint: disable=broad-except
        pass                    # (bu ilişki türü hesaplanamadı: diğerleri yine gider)
    try:
        az = [k for k in ilk if 2 <= bilgi[k]["tekil"] <= BELIRLEME_TEKIL and k not in tarihler]
        belirler = set()
        for a in az:                            # A degeri B'yi belirliyor
            for b_ in az:
                if a == b_:
                    continue
                ikisi = [j for j in range(n) if M[a][j] != "" and M[b_][j] != ""]
                if len(ikisi) < BELIRLEME_EN_AZ:
                    continue
                esleme = {}
                for j in ikisi:
                    esleme.setdefault(M[a][j], set()).add(M[b_][j])
                if all(len(v) == 1 for v in esleme.values()) and len(set(M[b_][j] for j in ikisi)) > 1:
                    belirler.add((a, b_))
        for a, b_ in sorted(belirler):
            if (b_, a) in belirler:
                if a < b_:
                    ornek = ""
                    if bilgi[a]["guvenli"] and bilgi[b_]["guvenli"] and bilgi[a]["tekil"] <= 8:
                        cift = sorted(set((M[a][j], M[b_][j]) for j in range(n) if M[a][j] != "" and M[b_][j] != ""))
                        ornek = " (" + "; ".join("«%s» ↔ «%s»" % (x[:30], y[:30]) for x, y in cift) + ")"
                    iliski.append((4.5, "BİREBİR: %s ile %s değerleri birebir eşleşiyor (biri diğerinin başka bir kodlaması olabilir)%s" % (a, b_, ornek)))
            else:
                iliski.append((2.5, "BELİRLİYOR: görülen satırlarda %s değeri %s değerini tek başına belirliyor (%d farklı %s değeri, her birinde tek %s değeri)"
                               % (a, b_, bilgi[a]["tekil"], a, b_)))
    except Exception:           # pylint: disable=broad-except
        pass                    # (bu ilişki türü hesaplanamadı: diğerleri yine gider)
    try:
        olcu = [k for k in ilk if bilgi[k].get("olcu") and bilgi[k]["tekil"] > 5][:TOPLAM_KOLON]
        X = dict((k, pd.to_numeric(df[k], errors="coerce").values.astype(float)) for k in olcu)
        for a in olcu:                          # A = B + C, A = B - C
            for i, b_ in enumerate(olcu):
                for c_ in olcu[i + 1:]:
                    if a in (b_, c_):
                        continue
                    gec = ~(np.isnan(X[a]) | np.isnan(X[b_]) | np.isnan(X[c_]))
                    nb = int(gec.sum())
                    if nb < BELIRLEME_EN_AZ:
                        continue
                    tol = 1e-6 * (1.0 + np.abs(X[a][gec]))
                    for ad, deger in (("%s + %s" % (b_, c_), X[b_][gec] + X[c_][gec]), ("%s - %s" % (b_, c_), X[b_][gec] - X[c_][gec]), ("%s - %s" % (c_, b_), X[c_][gec] - X[b_][gec])):
                        e = int((np.abs(X[a][gec] - deger) <= tol).sum())
                        if float(e) / nb >= TOPLAM_ORAN:
                            iliski.append((5.0, "TOPLAM / FARK: %s = %s: %d / %d satır" % (a, ad, e, nb)))
    except Exception:           # pylint: disable=broad-except
        pass                    # (bu ilişki türü hesaplanamadı: diğerleri yine gider)
    # ---- genel ----
    genel = ["Görülen satır: %d (tablonun İLK %d satırı; tablonun tamamı DEĞİL). Kolon: %d." % (n, n, len(kolonlar))]
    if len(df.columns) > len(kolonlar):
        genel.append("Tablonun %d kolonundan ilk %d tanesi incelendi." % (len(df.columns), len(kolonlar)))
    if n:
        demet = list(zip(*[M[k] for k in kolonlar]))
        farkli = len(set(demet))
        genel.append("Bütün kolonları aynı olan (tam kopya) satır: %d." % (n - farkli))
        tekil_kolon = [k for k in kolonlar if bilgi[k]["tekil"] == n]
        if tekil_kolon and len(tekil_kolon) < len(kolonlar):
            kalan = [k for k in kolonlar if k not in tekil_kolon]
            f2 = len(set(zip(*[M[k] for k in kalan])))
            genel.append("GÖRÜLEN %d satırda her satırı farklı olan kolonlar (tablonun tamamında benzersiz olup olmadıkları için KOLON ÖZETİ'ne bak): %s. Bu kolonlar DIŞINDAKİ kolonlara göre %d satırın %d tanesi birbirinden farklı (kalan %d satır, başka bir satırla aynı içeriği taşıyor)."
                         % (n, ", ".join(tekil_kolon[:12]), n, f2, n - f2))
        bos = [k for k in kolonlar if not bilgi[k]["dolu"]]
        if bos:
            genel.append("Hepsi boş kolonlar: %s." % ", ".join(bos[:30]))
    iliski.sort(key=lambda x: -x[0])
    gorulen, sirali = set(), []
    for _o, m in iliski:
        if m not in gorulen:
            gorulen.add(m)
            sirali.append("- " + m)
    return {"satir": n, "kolon": len(kolonlar), "kolonlar": satirlar, "iliskiler": sirali[:ILISKI_EN_COK], "genel": genel, "hassas": hassas}


# ===========================================================================
# 2) DIL MODELINE GIDEN METIN ve CEVABIN TEMIZLENMESI
# ===========================================================================
def ozet_var(t):
    """Tablonun kolon ozeti var mi (en az bir kolonun olculeri gelmis): yorum ancak o zaman baslar."""
    o = t.get("ozet") if isinstance(t, dict) else None
    return isinstance(o, dict) and isinstance(o.get("kolon"), dict) \
        and any(isinstance(v, dict) and not v.get("bekliyor") for v in o["kolon"].values())


def _binlik(n):
    return ("%d" % int(n)).replace(",", ".") if abs(int(n)) < 1000 else "{:,}".format(int(n)).replace(",", ".")


def _yuzde(oran):
    return ("%.2f" % (float(oran) * 100.0)).rstrip("0").rstrip(".").replace(".", ",")


def ozet_dayanagi(ozet):
    """Yorumun dayandigi kolon ozeti: {"satir", "tam", "ornek", "kismi"} (yorumla birlikte saklanir, ekranda yazar)."""
    orn = ozet.get("ornek") if isinstance(ozet.get("ornek"), dict) else None
    return {"satir": int(ozet.get("satir") or 0), "tam": bool(ozet.get("tam")), "ornek": bool(orn and orn.get("kolon")),
            "kismi": bool(ozet.get("kismi"))}


HUKUMLER = {"farkli": "HER SATIRDA FARKLI (benzersiz)", "tekrar": "TEKRAR EDİYOR (benzersiz DEĞİL)", "tek": "TEK DEĞERLİ",
            "bos": "TAMAMI BOŞ", "belirsiz": "KESİN DEĞİL", "yok": "ölçüsü yok"}


def ozet_hukumleri(ozet, kolonlar):
    """Kolon ozetinden her kolonun HUKMU: {kolon: {"kod", "metin", "satir": dil modeline giden satir}}. Butun sayilar
    ozetten; burada hesap yok, yalniz karsilastirma. kod: farkli (bos yok ve farkli deger sayisi = satir sayisi),
    tekrar, tek, bos, belirsiz (farkli deger sayisi yaklasik / orneklemden / alt sinir), yok (olcusu gelmemis)."""
    satir, kol, cikti = int(ozet.get("satir") or 0), ozet.get("kolon") or {}, {}
    for ad in kolonlar:
        k = kol.get(ad)
        if not isinstance(k, dict) or k.get("bekliyor") or k.get("bos") is None:
            cikti[ad] = {"kod": "yok", "metin": HUKUMLER["yok"], "satir": "%s | ölçüsü yok" % ad}
            continue
        bos, tekil = float(k.get("bos") or 0.0), int(k.get("tekil") or 0)
        nitelik = "örneklemden" if k.get("ornekten") else "en az" if k.get("tekil_alt") else "yaklaşık" if k.get("tekil_yaklasik") else "kesin"
        parca = ["%s | %s | boş: yüzde %s" % (ad, k.get("tur") or "?", _yuzde(bos)), "farklı değer: %s (%s)" % (_binlik(tekil), nitelik)]
        if k.get("tur") == "tarih" and k.get("min") and k.get("max"):
            parca.append("aralık: %s ile %s" % (k["min"], k["max"]))
        if bos >= 1.0 or not tekil:
            kod, metin = "bos", "TAMAMI BOŞ"
        elif tekil == 1 and nitelik == "kesin":
            kod, metin = "tek", "TEK DEĞERLİ (dolu satırların hepsinde aynı değer)"
        elif nitelik != "kesin":
            kod, metin = "belirsiz", "her satırda farklı olup olmadığı KESİN DEĞİL (farklı değer sayısı %s)" % nitelik
        elif bos == 0.0 and tekil == satir:
            kod, metin = "farkli", "HER SATIRDA FARKLI (benzersiz)"
        else:
            kod, metin = "tekrar", "TEKRAR EDİYOR (benzersiz DEĞİL): %s satırda %s farklı değer" % (_binlik(satir), _binlik(tekil))
        cikti[ad] = {"kod": kod, "metin": metin, "satir": " | ".join(parca + [metin])}
    return cikti


def ozet_bulgulari(ozet, kolonlar):
    """KOLON OZETINDEN dil modeline giden satirlar: kapsam ve her kolonun hukmu (bkz. ozet_hukumleri)."""
    satir = int(ozet.get("satir") or 0)
    d = ozet_dayanagi(ozet)
    kapsam = ("tablonun TAMAMI" if d["tam"] else "tablonun yalnız İLK satırları") + ": %s satır" % _binlik(satir)
    s = ["KOLON ÖZETİ (%s). «Her satırda farklı (benzersiz)», «tek değerli», «boş» hükümlerini YALNIZ buradan ver:" % kapsam]
    if d["kismi"]:
        s.append("  (Özetin hesabı sürüyor: ölçüsü henüz gelmemiş kolon «ölçüsü yok» yazar.)")
    if d["ornek"]:
        s.append("  («örneklemden» yazan ölçü tablonun tamamından değil, bir örneklemden: kesin hüküm verme.)")
    h = ozet_hukumleri(ozet, kolonlar)
    return s + ["  " + h[ad]["satir"] for ad in kolonlar]


# ---------------------------------------------------------------------------
# HUKUM DENETIMI: yorumun cumleleri kolon ozetinin hukumleriyle CELISIYOR MU. Dil modeli «BASVURU_NO benzersizdir» yazmis
# ama ozet «TEKRAR EDIYOR» diyorsa o cumle yanlistir. Yalniz ACIK iddialar aranir (olumsuzlanmis ya da «olabilir» diye
# yumusatilmis cumle iddia sayilmaz): yanlis alarm, yorumun gereksiz yere yenilenmesi demektir.
# ---------------------------------------------------------------------------
_IDDIA = (
    ("benzersiz", re.compile(r"benzersiz|her sat[ıi]rda farkl[ıi]|e[şs]siz|\btekil\b|\bunique\b"),
     re.compile(r"de[ğg]il|tekrar|birden (çok|fazla)|olmayabilir|olup olmad|tekil (de[ğg]er )?say[ıi]s|farkl[ıi] de[ğg]er say[ıi]s|tekil kimlik (olarak )?se[çc]"),
     ("tekrar", "tek", "bos")),
    ("tek değerli", re.compile(r"tek de[ğg]erli|tek bir de[ğg]er|hep ayn[ıi] de[ğg]er|\bsabit(tir| bir| de[ğg]er| kolon)?\b"),
     re.compile(r"de[ğg]il|olmayabilir|olmayan"), ("farkli", "tekrar")),
    ("boş", re.compile(r"tamam[ıi] bo[şs]|hepsi bo[şs]|t[üu]m[üu] bo[şs]|hi[çc] dolu"), re.compile(r"de[ğg]il"), ("farkli", "tekrar", "tek")),
)


def _kucuk(metin):
    return str(metin).replace(u"İ", "i").replace("I", u"ı").lower()


def _cumle_celiskisi(cumle, kolonlar, hukum):
    """Cumlenin celistigi (kolon, iddia, hukum kodu) listesi. kolonlar: cumlenin hakkinda konustugu kolonlar."""
    k_ = _kucuk(cumle)
    cikti = []
    for ad, iddia, degil, celisen in _IDDIA:
        if not iddia.search(k_) or degil.search(k_):
            continue
        cikti += [(k, ad, hukum[k]) for k in kolonlar if hukum.get(k) in celisen]
    return cikti


def _gecen_kolonlar(cumle, adlar):
    return [k for k in adlar if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(k), cumle)]


def hukum_suz(yorum, hukum):
    """Yorumdan, kolon ozetinin hukumleriyle CELISEN cumleleri atar. hukum: {kolon: kod}.
    Doner: (temiz yorum, [«KOLON: benzersiz denmiş, özet TEKRAR EDİYOR diyor» ...])."""
    adlar = sorted(hukum, key=len, reverse=True)
    nedenler = []

    def suz(metin, ek_kolon=None):
        kalan = []
        for c in _CUMLE.split(str(metin or "")):
            if not c.strip():
                continue
            kolonlar = _gecen_kolonlar(c, adlar)
            if ek_kolon and ek_kolon in hukum and ek_kolon not in kolonlar and not kolonlar:
                kolonlar = [ek_kolon]           # kolon yorumunda baska kolon anilmayan cumle o kolon hakkindadir
            celiski = _cumle_celiskisi(c, kolonlar, hukum)
            if celiski:
                for k, iddia, kod in celiski:
                    n = "%s: «%s» denmiş, kolon özeti «%s» diyor" % (k, iddia, HUKUMLER[kod])
                    if n not in nedenler:
                        nedenler.append(n)
            else:
                kalan.append(c.strip())
        return " ".join(kalan)
    temiz = dict(yorum)
    temiz["ozet"] = suz(yorum.get("ozet"))
    temiz["kolonlar"] = [x for x in ({"ad": o.get("ad"), "yorum": suz(o.get("yorum"), o.get("ad"))} for o in yorum.get("kolonlar") or []) if x["yorum"]]
    for anahtar, _b in BOLUMLER:
        if isinstance(yorum.get(anahtar), list):
            temiz[anahtar] = [m for m in (suz(x) for x in yorum[anahtar]) if m]
    return temiz, nedenler


def govde(ad, bulgu, aciklama="", aciklama_onay=False, kolon_aciklama=None, onceki=None, ozet_satirlar=None):
    """Dil modeline giden veri metni (ilk satirlarin bulgulari + kolon ozeti + tablo aciklamasi + kolon aciklamalari +
    onceki yorum)."""
    from fe_agent import baz_oneri
    s = ["TABLO: %s" % ad, "GENEL:"] + ["  " + x for x in bulgu["genel"]]
    s += list(ozet_satirlar or ["KOLON ÖZETİ: YOK. Benzersizlik ve tek değer hükmü verme."])
    if aciklama:
        s.append("TABLO AÇIKLAMASI (%s): %s" % ("kullanıcı ONAYLADI: kesin bilgi" if aciklama_onay else "henüz onaylanmadı", str(aciklama)[:ACIKLAMA_BUTCE]))
    else:
        s.append("TABLO AÇIKLAMASI: YOK. Görülen satırlardan ve kolon özetinden yorumla.")
    s.append("GÖRÜLEN SATIRLARDA KOLONLAR (her satır: ad | tür | doluluk | farklı değer | veri bilgisi; sayılar YALNIZ görülen satırlar için):")
    s += ["  " + x for x in bulgu["kolonlar"]]
    ka = [(k, v) for k, v in (kolon_aciklama or {}).items() if v]
    if ka:
        s.append("KOLON AÇIKLAMALARI (03; kullanıcının ya da sözlüğün verdiği):")
        s += ["  - %s: %s" % (k, str(v)[:300]) for k, v in ka[:KOLON_EN_COK]]
    s.append("KOLONLAR ARASI BULGULAR (Python ile hesaplandı; kesin sayılar):")
    s += ["  " + x for x in bulgu["iliskiler"]] or ["  (belirgin bir ilişki bulunmadı)"]
    s.append("PENCERE SEÇENEKLERİ (platformda tanımlı; değişken önerirken yalnız bunları kullan): %s gün; %s ay."
             % (", ".join(str(x) for x in baz_oneri.GUN_SECENEK), ", ".join(str(x) for x in baz_oneri.AY_SECENEK)))
    if onceki:
        y = onceki.get("yorum") or {}
        parca = ["Özet: " + str(y.get("ozet") or "")]
        for anahtar, baslik in BOLUMLER[:4]:
            if y.get(anahtar):
                parca.append(baslik + ": " + " | ".join(str(x) for x in y[anahtar]))
        s.append("ÖNCEKİ YORUMUN (%d satır üzerinden; o sırada tablo açıklaması %s):" % (int(onceki.get("satir") or 0), "VARDI" if onceki.get("aciklama") else "YOKTU"))
        s.append("  " + "\n  ".join(parca)[:ONCEKI_BUTCE])
    else:
        s.append("ÖNCEKİ YORUMUN: YOK (ilk yorum; «degisim» boş liste olmalı).")
    return "\n".join(s)


_SAYI = re.compile(r"\d+(?:[.,]\d+)*")
_CUMLE = re.compile(r"(?<=[.!?])\s+")


def sayi_kumesi(kaynak):
    """Kaynak metinde gecen sayilar (TAM sayi parcasi olarak: «37», «1370»in icinde gecti diye sayilmaz). «0» ve «1»
    her zaman serbesttir (0 / 1 degerli kolon anlatimi)."""
    return set(_SAYI.findall(kaynak or "")) | {"0", "1"}


def _dayanaksiz(metin, sayilar):
    return [x for x in _SAYI.findall(metin or "") if x not in sayilar]


def _sayi_suz(metin, kaynak):
    """Dil modelinin yazdigi ve kaynakta GECMEYEN sayiyi tasiyan cumleler atilir (sayi yalniz Python'dan gelir)."""
    return " ".join(c for c in _CUMLE.split(str(metin or "")) if c.strip() and not _dayanaksiz(c, kaynak)).strip()


def _duzelt(metin, en_uzun):
    from fe_agent import llm as llm_mod
    m = re.sub(r"\s+", " ", str(metin or "")).strip()
    m = llm_mod.grup_de(llm_mod.kural_tabanli_de(llm_mod.model_adi_gizle(m)))
    return m[:en_uzun]


def temizle(ham, kolonlar, kaynak, onceki_var):
    """Dil modelinin cevabini dogrular ve sadelestirir. Doner: (yorum, dayanaksiz sayi listesi)."""
    ham = ham if isinstance(ham, dict) else {}
    fazla, kaynak = [], sayi_kumesi(kaynak)

    def metin(x, en_uzun=METIN_EN_UZUN):
        m = _duzelt(x, en_uzun)
        fazla.extend(_dayanaksiz(m, kaynak))
        return _sayi_suz(m, kaynak)

    def liste(x):
        cikti = []
        for oge in (x if isinstance(x, list) else [x] if isinstance(x, str) and x.strip() else [])[:MADDE_EN_COK]:
            m = metin(oge.get("metin") if isinstance(oge, dict) else oge)
            if m and m not in cikti:
                cikti.append(m)
        return cikti
    yorum = {"ozet": metin(ham.get("ozet"), OZET_EN_UZUN), "kolonlar": []}
    gecerli, gorulen = set(kolonlar), set()
    for oge in ham.get("kolonlar") if isinstance(ham.get("kolonlar"), list) else []:
        if not isinstance(oge, dict):
            continue
        ad = str(oge.get("ad") or "").strip()
        m = metin(oge.get("yorum"))
        if ad in gecerli and ad not in gorulen and m:
            gorulen.add(ad)
            yorum["kolonlar"].append({"ad": ad, "yorum": m})
    sira = dict((k, i) for i, k in enumerate(kolonlar))
    yorum["kolonlar"].sort(key=lambda x: sira[x["ad"]])
    for anahtar, _b in BOLUMLER:
        yorum[anahtar] = liste(ham.get(anahtar)) if (anahtar != "degisim" or onceki_var) else []
    return yorum, fazla


def bos_mu(yorum):
    return not (yorum.get("ozet") or yorum.get("kolonlar") or any(yorum.get(a) for a, _b in BOLUMLER))


# ===========================================================================
# 3) IS: okuma, bulgular, dil modeli, saklama
# ===========================================================================
def _aciklama(t):
    return re.sub(r"\s+", " ", str(t.get("tablo_aciklama") or "")).strip()[:ACIKLAMA_BUTCE]


def _calistir(klasor, durum, tablo, satir):
    from fe_agent import kaynak_sayfa as ks
    from fe_agent import llm as llm_mod
    ks._is_yaz(klasor, tablo, "yorum", durum="calisiyor", bas=time.time(), bit=None, hata="", asama="Satırlar okunuyor")
    try:
        t = ks._tablo(ks._oku(klasor), tablo)
        if not ozet_var(t):
            raise AdimHatasi(OZET_GEREK)
        ks.ozet_gecerli_iste(t, tablo)
        ozet = t["ozet"]
        df = ks._yeni_kolonlu(ks._satir_oku(tablo, satir, onbellek=satir == ks.ONIZLEME_SATIR).head(satir), ks.sade_turetleri(t))   # (yeni kolonlar da yorumlanir)
        if t.get("kolon_secim"):
            kalan = set(t.get("kolonlar") or [])
            df = df[[c for c in df.columns if str(c) in kalan]]
        if not len(df):
            raise AdimHatasi("Tabloda satır yok; yorumlanacak veri bulunamadı.")
        ks._is_yaz(klasor, tablo, "yorum", asama="Bulgular hesaplanıyor")
        bulgu = bulgular(df)
        kolonlar = [str(c) for c in df.columns][:KOLON_EN_COK]
        aciklama = _aciklama(t)
        onay = bool(t.get("tablo_onay")) and bool(aciklama)
        kolon_aciklama = dict((k, ((t.get("aciklama") or {}).get(k) or {}).get("metin") or "") for k in kolonlar)
        onceki = (t.get("yorumlar") or [None])[-1]
        veri_metni = govde(ks.gorunen_ad(tablo), bulgu, aciklama, onay, kolon_aciklama, onceki, ozet_bulgulari(ozet, kolonlar))
        kaynak = veri_metni + " " + " ".join(kolonlar)
        ks._is_yaz(klasor, tablo, "yorum", asama="Dil modeli yorumluyor")
        hukum = dict((k, v["kod"]) for k, v in ozet_hukumleri(ozet, kolonlar).items())
        yorum, hata, uyari = None, None, ""
        for _deneme in range(2):
            ham, hata = llm_mod.tablo_yorumla(veri_metni + uyari, zaman_asimi=ZAMAN_ASIMI)
            if ham is None:
                continue
            yorum, fazla = temizle(ham, kolonlar, kaynak, bool(onceki))
            # KOLON OZETIYLE CELISEN cumle (or. ozet «tekrar ediyor» derken «benzersiz») ekrana cikmaz
            yorum, celiski = hukum_suz(yorum, hukum)
            if not fazla and not celiski and not bos_mu(yorum):
                break
            # (verilmeyen sayi ya da ozetle celisen hukum yazdi: bir kez daha, uyarilarak; yine yazarsa o cumleler
            #  atilmis haliyle kalir)
            uyari = ""
            if fazla:
                uyari += "\nUYARI: önceki denemende girdide olmayan sayılar yazdın (%s). Girdide geçmeyen HİÇBİR sayı yazma." % ", ".join(sorted(set(fazla))[:8])
            if celiski:
                uyari += "\nUYARI: önceki denemende KOLON ÖZETİ ile çelişen hüküm yazdın (%s). Hükümleri YALNIZ KOLON ÖZETİ'nden al." % "; ".join(celiski[:8])
        ks.iptal_denetle(klasor, tablo, "yorum")       # (iptal edildi: yorum kaydedilmez)
        if yorum is None or bos_mu(yorum):
            raise AdimHatasi("Dil modeli yorumu yazamadı%s. Yeniden deneyebilirsiniz." % ((": " + str(hata)[:200]) if hata else ""))
        kayit = {"zaman": time.time(), "satir": int(bulgu["satir"]), "aciklama": aciklama, "aciklama_onay": onay, "yorum": yorum,
                 # yorumun dayandigi kolon ozeti (ekranda yazar) ve o siradaki hukumler (ozet yenilenince karsilastirilir)
                 "ozet": ozet_dayanagi(ozet), "hukum": hukum}

        def islev(veri):
            t2 = (veri.get("tablo") or {}).get(tablo)
            if t2 is None:
                return
            t2.setdefault("yorumlar", []).append(kayit)
            t2.pop("yorum_denetim", None)       # yeni yorum guncel ozetle yazildi: onceki denetim notu kalkar
            del t2["yorumlar"][:-YORUM_EN_COK]
            ky = t2.setdefault("kolon_yorum", {})
            for oge in yorum["kolonlar"]:               # (kullanicinin ELLE duzenledigi kolon yorumuna dokunulmaz)
                if not (ky.get(oge["ad"]) or {}).get("elle"):
                    ky[oge["ad"]] = {"metin": oge["yorum"], "elle": False}
        ks._guncelle(klasor, islev)
        ks._is_yaz(klasor, tablo, "yorum", durum="bitti", bit=time.time(), asama="")
    except Exception as e:      # pylint: disable=broad-except
        if not isinstance(e, AdimHatasi):
            import traceback
            print("01.1 tablo yorumu yazılamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        ks._is_yaz(klasor, tablo, "yorum", durum="hata", bit=time.time(), asama="",
                   hata=llm_mod.model_adi_gizle(str(e))[:400] or e.__class__.__name__)


def baslat(durum, tablo, satir=None, esli=False):
    """Yorum isini baslatir (arka planda). satir: gorulen satir sayisi (ONIZLEME_SECENEK'ten; gecersizse 20)."""
    from fe_agent import kaynak_sayfa as ks
    return _baslat(ks._klasor(durum), durum, tablo, satir, esli)


def _baslat(klasor, durum, tablo, satir, esli):
    from fe_agent import kaynak_sayfa as ks
    if not ozet_var(ks._tablo(ks._oku(klasor), tablo)):
        raise AdimHatasi(OZET_GEREK)
    ks.ozet_gecerli_iste(ks._tablo(ks._oku(klasor), tablo), tablo)       # tablo degistiyse once kolon ozeti yenilenir
    satir = ks.onizleme_satiri(satir)
    with ks._KILIT:
        if (ks._ISLER.get((klasor, tablo, "yorum")) or {}).get("durum") == "calisiyor":
            return False
        ks._ISLER[(klasor, tablo, "yorum")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None, "asama": ""}
    if esli:
        _calistir(klasor, durum, tablo, satir)
    else:
        threading.Thread(target=_calistir, args=(klasor, durum, tablo, satir), daemon=True).start()
    return True


def aciklama_degisti(durum, tablo, esli=False):
    """Tablo Aciklamasi yazildi / degisti: bu tablo icin daha once yorum alindiysa ve o yorum BASKA bir aciklamayla
    (ya da aciklamasiz) yazildiysa yorum ayni satir sayisiyla KENDILIGINDEN yenilenir. Doner: baslatildi mi."""
    from fe_agent import kaynak_sayfa as ks
    try:
        t = ks._tablo(ks._oku(ks._klasor(durum)), tablo)
    except AdimHatasi:
        return False
    son = (t.get("yorumlar") or [None])[-1]
    simdiki = _aciklama(t)
    if not son or not simdiki or simdiki == (son.get("aciklama") or "") or not ozet_var(t):
        return False
    return baslat(durum, tablo, son.get("satir"), esli=esli)


def ozet_degisti(klasor, tablo, esli=False):
    """KOLON OZETI yeniden hesaplandi: son yorum yeni ozetle DENETLENIR. Yorum HATALIYSA (asagidaki iki kontrolden biri)
    ayni satir sayisiyla kendiliginden yenilenir; degilse OLDUGU GIBI kalir ve denetlendigi kaydedilir.
      1) hukum degisti: yorum yazilirken «her satirda farkli» olan kolon artik «tekrar ediyor» (ya da tersi; tek deger,
         bos icin de ayni). «belirsiz» / «olcusu yok» hukumler karsilastirilmaz.
      2) metin celisiyor: yorumun bir cumlesi yeni ozetin hukmuyle celisiyor (bkz. hukum_suz). Kolon ozeti olmadan
         yazilmis eski yorumda yalniz bu kontrol yapilir.
    Yorumu olmayan tabloda hicbir sey yapilmaz (yorumu kullanici ister). Doner: "yenilendi" | "gecerli" | None."""
    from fe_agent import kaynak_sayfa as ks
    try:
        t = ks._tablo(ks._oku(klasor), tablo)
    except AdimHatasi:
        return None
    son = (t.get("yorumlar") or [None])[-1]
    if not son or not ozet_var(t):
        return None
    kolonlar = [str(k) for k in (t.get("kolonlar") or [])][:KOLON_EN_COK]
    yeni = dict((k, v["kod"]) for k, v in ozet_hukumleri(t["ozet"], kolonlar).items())
    eski = son.get("hukum") if isinstance(son.get("hukum"), dict) else {}
    kesin = ("farkli", "tekrar", "tek", "bos")
    nedenler = ["%s: yorum yazılırken «%s» idi, şimdi «%s»" % (k, HUKUMLER[eski[k]], HUKUMLER[yeni[k]])
                for k in kolonlar if eski.get(k) in kesin and yeni.get(k) in kesin and eski[k] != yeni[k]]
    nedenler += [n for n in hukum_suz(son.get("yorum") or {}, yeni)[1] if n not in nedenler]
    sonuc = "yenilendi" if nedenler else "gecerli"
    kayit = {"zaman": time.time(), "sonuc": sonuc, "neden": nedenler[:12], "yorum_zaman": son.get("zaman") or 0}

    def islev(veri):
        t2 = (veri.get("tablo") or {}).get(tablo)
        if t2 is not None:
            t2["yorum_denetim"] = kayit
    ks._guncelle(klasor, islev)
    if not nedenler:
        return sonuc
    try:
        _baslat(klasor, None, tablo, son.get("satir"), esli)
    except AdimHatasi:
        return None
    return sonuc


def kolon_yorum_yaz(durum, tablo, kolon, metin):
    """03'te kullanicinin bir kolonun yorumunu ELLE duzenlemesi. Bos metin: elle isareti kalkar (sonraki yorumlatmada
    dil modelininki gelir)."""
    from fe_agent import kaynak_sayfa as ks
    metin = re.sub(r"\s+", " ", str(metin or "")).strip()[:METIN_EN_UZUN * 2]

    def islev(veri):
        t = ks._tablo(veri, tablo)
        if kolon not in (t.get("kolonlar") or []):
            raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (ks.gorunen_ad(tablo), kolon))
        ky = t.setdefault("kolon_yorum", {})
        if metin:
            ky[kolon] = {"metin": metin, "elle": True}
        else:
            ky.pop(kolon, None)
    ks._guncelle(ks._klasor(durum), islev)


def alan_kaydi(t):
    """Sayfaya giden yorumlar (eskiden yeniye): [{"zaman", "satir", "aciklamali", "ozet": dayanagi | None, "yorum"}]."""
    return [{"zaman": y.get("zaman") or 0, "satir": int(y.get("satir") or 0), "aciklamali": bool(y.get("aciklama")),
             "ozet": y.get("ozet") if isinstance(y.get("ozet"), dict) else None, "yorum": y.get("yorum") or {}}
            for y in (t.get("yorumlar") or [])]
