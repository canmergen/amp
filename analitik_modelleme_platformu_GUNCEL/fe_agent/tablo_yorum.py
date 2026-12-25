# -*- coding: utf-8 -*-
"""fe_agent/tablo_yorum.py - KAYNAK TABLONUN DIL MODELI YORUMU («Kaynak Tablolar», 01 Ilk Satirlar + Kolon Ozeti ve 03).

DAYANAKLAR (ilk ikisi olmadan yorum BASLAMAZ)
  - ILK SATIRLAR: ornek degerler (yalniz gorulen satirlar icin gecerli). Kolonlar arasi ILISKI buradan CIKARILMAZ:
    20 satirda neredeyse her iki kolon birebir esleniyor gorunur.
  - KOLON OZETI (tablonun tamami): her kolonun bos orani, farkli deger sayisi, araligi. «Her satirda farkli (benzersiz)»,
    «tek degerli», «tamami bos» HUKUMLERI YALNIZ BURADAN verilir (ozet_bulgulari): ilk 20 satirda benzersiz gorunen
    kolon tablonun tamaminda tekrar ediyor olabilir.
  - KOLONLAR ARASI BULGULAR (fe_agent/kolon_iliski.py; yalniz Python): iliskiler ve DAYANAGI (kac satira bakildi).
      1) kolon ozeti hesaplanirken tablodan RASTGELE secilen satirlarda olculmusse (ozet["iliski"]) o kullanilir;
      2) yoksa (ozet bu ozellikten once hesaplanmis) yorum isi tablonun ilk kolon_iliski.ILK_SATIR satirini okuyup
         orada olcer ve dayanagi «ilk N satır» diye yazar.
    Dayanak ve bulgular yorumla birlikte saklanir ve ekranda «Kolonlar Arası Bulgular» tablosunda gorunur.

NE YAPAR
  Kullanici «Dil Modeline Yorumlat» deyince tablonun EKRANDA GORULEN ilk N satiri (20 / 100 / 500 / 1.000) okunur ve
  iki adim calisir:
    1) BULGULAR (yalniz Python): her kolonun profili (dolu / bos / farkli deger, sayi dagilimi, en sik degerler,
       tarih araligi, ozel degerler; bu dosya) ve KOLONLAR ARASI BULGULAR (kolon_iliski.py). BUTUN SAYILAR Python'dan.
    2) YORUM (dil modeli): bulgulari, varsa Tablo Aciklamasini ve varsa kolon aciklamalarini okuyup yazar: tablo ne
       tutuyor, her kolon ne, kolonlar arasi bulgular ne anlama geliyor, hassas bilgiler, veri kalitesi, modele girecek
       veri icin neler uretilebilir.
  CIFT DIKIS (dil modeli yazar, kod denetler); denetimden gecmeyen CUMLE ekrana cikmaz:
    - sayi: yazdigi her sayi kendisine verilen metinde gecmelidir (_sayi_suz);
    - hukum: kolon ozetiyle celisen «benzersiz / tek degerli / bos» (hukum_suz);
    - iliski: KOLONLAR ARASI BULGULAR'da olmayan iliski, kolonun gereksiz olduguna dair hukum, girdide olmayan alt
      cizgili ad (kanit_suz).

KISISEL VERI
  Kisisel veri / kimlik benzeri / uzun metin kolonlarinin HICBIR gercek degeri dil modeline gitmez (karar:
  sozluk._ornek_guvenli_mi; platformun kolon aciklamalarinda kullandigi ayni kural). O kolonlar icin yalniz sekil bilgisi
  gider: uzunluk, karakter turu, kelime sayisi, desen adi. Iliski satirlarinda yalniz kolon ADLARI ve satir sayilari vardir.

SAKLAMA (tablonun kaydinda)
  t["yorumlar"]    : [{"zaman", "satir", "aciklama" (o sirada kullanilan tablo aciklamasi), "aciklama_onay", "yorum",
                       "iliski": kolonlar arasi bulgular ve dayanagi (kolon_iliski.sayfa_kaydi)}]
                     son YORUM_EN_COK yorum durur: oncesi ve sonrasi okunabilir.
  t["kolon_yorum"] : {kolon: {"metin", "elle"}}; 03'te gorunur. Kullanici duzenlerse "elle" olur ve dil modeli artik o
                     kolonun yorumunu DEGISTIRMEZ (metni bosaltilirsa yeniden dil modelininki gelir).
KENDILIGINDEN YENILEME
  Yorum bir kez alindiysa ve Tablo Aciklamasi sonradan yazilir / degisirse yorum ayni satir sayisiyla kendiliginden
  yenilenir (bkz. aciklama_degisti). Onceki yorum dil modeline VERILMEZ (dayanaksiz cumlesi yenisine tasinmasin).
"""
import re
import threading
import time

from fe_agent.akis_durum import AdimHatasi

YORUM_EN_COK = 6            # tabloda saklanan yorum sayisi (eskisi duser)
KOLON_EN_COK = 120          # dil modeline giden en cok kolon
EN_SIK = 8                  # guvenli kolonda gosterilen en sik deger sayisi
OZEL_DEGERLER = (-999999, -99999, -9999, -999, -99, -1, 999, 9999, 99999, 999999)
METIN_EN_UZUN = 700         # yorumdaki bir madde / kolon yorumu
OZET_EN_UZUN = 1800
MADDE_EN_COK = 30
ZAMAN_ASIMI = 240.0
OZET_GEREK = "Önce kolon özetini hesaplayın: yorum ilk satırlarla birlikte kolon özetine dayanır."
ACIKLAMA_BUTCE = 3000
# («Öncekine Göre Değişen» bolumu kaldirildi; eski kayitlarda duran "degisim" listesi okunmaz, ekrana cikmaz)
BOLUMLER = (("iliskiler", "Kolonlar Arası İlişkiler"), ("hassas", "Hassas Bilgiler"), ("kalite", "Veri Kalitesi"),
            ("uretilebilir", "Modele Girecek Veri İçin Üretilebilecekler"))


# ===========================================================================
# 1) BULGULAR (yalniz Python; butun sayilar burada)
# ===========================================================================
def _metin(v):
    from fe_agent import kaynak_sayfa as ks
    return ks._hucre(v)


def _tarih_serisi(s):
    from fe_agent import kolon_iliski
    return kolon_iliski.tarih_serisi(s)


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
    """GORULEN satirlardan dil modeline gidecek KOLON bulgulari. Doner: {"satir", "kolon", "kolonlar": [satir metinleri],
    "genel": [satir metinleri], "hassas": [kolon adlari]}. Kolonlar arasi iliskiler BURADA ARANMAZ (gorulen 20 satirda
    neredeyse her iki kolon iliskili gorunur): kolon_iliski.py, dayanagi belli satirlarda olcer."""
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
    return {"satir": n, "kolon": len(kolonlar), "kolonlar": satirlar, "genel": genel, "hassas": hassas}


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


COK_YAKLASIK = 3            # yaklasik farkli deger sayisi en az buysa kolon «tek degerli» OLAMAZ
HUKUMLER = {"farkli": "HER SATIRDA FARKLI (benzersiz)", "tekrar": "TEKRAR EDİYOR (benzersiz DEĞİL)", "tek": "TEK DEĞERLİ",
            "bos": "TAMAMI BOŞ", "belirsiz": "KESİN DEĞİL", "yok": "ölçüsü yok"}


def ozet_hukumleri(ozet, kolonlar):
    """Kolon ozetinden her kolonun HUKMU: {kolon: {"kod", "metin", "satir": dil modeline giden satir, "cok"}}. Butun
    sayilar ozetten; burada hesap yok, yalniz karsilastirma. kod: farkli (bos yok ve farkli deger sayisi = satir sayisi),
    tekrar, tek, bos, belirsiz (farkli deger sayisi yaklasik / orneklemden / alt sinir), yok (olcusu gelmemis).
    cok: kolonda EN AZ IKI farkli deger oldugu kesin (farkli deger sayisi yaklasik olsa da: orneklemde / alt sinirda
    gorulen deger tabloda vardir; yaklasik sayimda en az COK_YAKLASIK). «Sabit / tek degerli» iddiasi bununla celisir."""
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
        cok = kod in ("farkli", "tekrar") or (kod == "belirsiz" and tekil >= (2 if nitelik in ("örneklemden", "en az") else COK_YAKLASIK))
        cikti[ad] = {"kod": kod, "metin": metin, "satir": " | ".join(parca + [metin]), "cok": cok}
    return cikti


def cok_degerliler(hukumler):
    """ozet_hukumleri ciktisindan, en az iki farkli degeri oldugu KESIN olan kolonlar."""
    return set(k for k, v in hukumler.items() if v.get("cok"))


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
    # (kod «bos» ancak bos orani 1 ise verilir: «belirsiz» hukumlu kolon da BOS DEGILDIR)
    ("boş", re.compile(r"tamam[ıi] bo[şs]|tamamen bo[şs]|hepsi bo[şs]|t[üu]m[üu] bo[şs]|hi[çc] dolu|(t[üu]m|b[üu]t[üu]n|her) sat[ıi]r(lar)?(da|[ıi])? ?bo[şs]"),
     re.compile(r"de[ğg]il"), ("farkli", "tekrar", "tek", "belirsiz")),
)
COK_NEDEN = "kolon özetinde birden çok farklı değer var"


def _kucuk(metin):
    return str(metin).replace(u"İ", "i").replace("I", u"ı").lower()


def _cumle_celiskisi(cumle, kolonlar, hukum, cok=()):
    """Cumlenin celistigi (kolon, iddia, hukum kodu) listesi. kolonlar: cumlenin hakkinda konustugu kolonlar.
    cok: en az iki farkli degeri oldugu kesin kolonlar (hukmu «belirsiz» olsa da «tek degerli» iddiasiyla celisir)."""
    k_ = _kucuk(cumle)
    cikti = []
    for ad, iddia, degil, celisen in _IDDIA:
        if not iddia.search(k_) or degil.search(k_):
            continue
        cikti += [(k, ad, hukum[k]) for k in kolonlar
                  if hukum.get(k) in celisen or (ad == "tek değerli" and hukum.get(k) == "belirsiz" and k in cok)]
    return cikti


def _gecen_kolonlar(cumle, adlar):
    return [k for k in adlar if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(k), cumle)]


def hukum_suz(yorum, hukum, cok=()):
    """Yorumdan, kolon ozetinin hukumleriyle CELISEN cumleleri atar. hukum: {kolon: kod}. cok: bkz. _cumle_celiskisi.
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
            celiski = _cumle_celiskisi(c, kolonlar, hukum, cok)
            if celiski:
                for k, iddia, kod in celiski:
                    n = ("%s: «%s» denmiş, %s" % (k, iddia, COK_NEDEN)) if kod == "belirsiz" and iddia == "tek değerli" \
                        else "%s: «%s» denmiş, kolon özeti «%s» diyor" % (k, iddia, HUKUMLER[kod])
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


# ---------------------------------------------------------------------------
# KANIT DENETIMI: yorumun cumleleri KOLONLAR ARASI BULGULAR'a dayaniyor mu. Dil modeli iki kolon icin «birebir eşleşir»,
# «kopyasıdır», «belirler», «türetilmiştir» yazmis ama o cift bulgularda o turde yoksa cumle TAHMINDIR: atilir. Kolonun
# gereksiz olduguna dair hukum (karar kullanicinindir) ve girdide gecmeyen alt cizgili ad (uydurma degisken adi) da atilir.
# Yalniz ACIK iddia aranir: olumsuzlanmis, kosullu («eşitse») ya da soru («olup olmadığı») cumle iddia sayilmaz.
# ---------------------------------------------------------------------------
_TAM = "ayni_tam"               # «ayni» bulgusu, bakilan satirlarin hepsinde (kopya)
_ILISKI_SOZ = (                 # (iddia adi, desen, iddiayi tasiyabilen bulgu turleri)
    ("birebir", re.compile(r"birebir|bire bir|bire-bir|e[şs]le[şs](ir|iyor|mekte|ti[ğg]i|en|me\b|mesi|ti\b)"), ("birebir", _TAM)),
    ("kopya", re.compile(r"kopya|[öo]zde[şs]|t[ıi]pat[ıi]p|ayn[ıi]s[ıi]"), (_TAM,)),
    ("aynı", re.compile(r"ayn[ıi] de[ğg]er|ayn[ıi] bilgi|ayn[ıi]d[ıi]r|e[şs]ittir|[ae] e[şs]it\b|tekrar[ıi]d[ıi]r"), ("ayni", "ikisinden_biri", "tarihten", _TAM)),
    ("belirler", re.compile(r"belirl(er|iyor|emekte)|taraf[ıi]ndan belirlen|ba[ğg][ıi]ml[ıi]d[ıi]r"), ("belirler", "birebir", _TAM)),
    ("türetilmiş", re.compile(r"t[üu]re(mi[şs]|tilmi[şs]|tilir\b|tiliyor|tildi|di[ğg]i|yen\b)|hesaplanm[ıi][şs]|elde edilmi[şs]|olu[şs]turulmu[şs]"),
     ("tarihten", "tarihle_basliyor", "toplam", "icerir", _TAM)),
    ("toplam", re.compile(r"toplam[ıi]d[ıi]r|toplam[ıi]na e[şs]it|fark[ıi]d[ıi]r|fark[ıi]na e[şs]it"), ("toplam",)),
)
_ILISKI_DEGIL = re.compile(r"de[ğg]il|bulunmad[ıi]|yok(tur)?\b|olup olmad|\bise\b|e[şs]itse|ayn[ıi]ysa|ayn[ıi] m[ıi]|kar[şs][ıi]la[şs]t[ıi]r")
_YUMUSAK = re.compile(r"olabilir|kesin de[ğg]il|az sat[ıi]r|do[ğg]rulan|olas[ıi]|g[öo]r[üu]n[üu]yor")
_TAMAMI = re.compile(r"tablonun tamam[ıi]nda|t[üu]m tabloda|b[üu]t[üu]n tabloda|(t[üu]m|b[üu]t[üu]n|her) sat[ıi]r(lar)?da|her zaman|daima|istisnas[ıi]z")
_GEREKSIZ = re.compile(r"gereksiz|i[şs]e yaramaz|yarars[ıi]z|faydas[ıi]z|bilgi ta[şs][ıi]m(az|[ıi]yor)|katk[ıi] sa[ğg]lam(az|[ıi]yor)"
                       r"|de[ğg]er katm(az|[ıi]yor)|at[ıi]labilir|at[ıi]lmal[ıi]|[çc][ıi]kar[ıi]lmal[ıi]|elenebilir|elenmeli|d[üu][şs][üu]r[üu]lebilir"
                       r"|d[üu][şs][üu]r[üu]lmeli|kald[ıi]r[ıi]labilir|kald[ıi]r[ıi]lmal[ıi]")
_KULLANIM = re.compile(r"kullan[ıi]lamaz|kullan[ıi]lmamal[ıi]|kullan[ıi]lmaz\b")
_GEREKSIZ_DEGIL = re.compile(r"(gereksiz|yarars[ıi]z|faydas[ıi]z) de[ğg]il")
_ALT_CIZGILI = re.compile(r"(?<![^\W_])[^\W_]+(?:_[^\W_]+)+(?![^\W_])", re.U)


def _ad_sade(ad):
    """Ad karsilastirmasi icin: buyuk / kucuk harf ve Turkce i farki gozetilmez (ISLEM_NO = islem_no)."""
    return str(ad).replace(u"İ", "i").replace("I", "i").replace(u"ı", "i").lower()


def _alt_cizgili(metin):
    """Metindeki alt cizgili adlar (kolon adi bicimi), sadelestirilmis."""
    return set(_ad_sade(x) for x in _ALT_CIZGILI.findall(str(metin or "")))


def kanit_suz(yorum, kolonlar, iliski, hukum, hassas=(), girdi="", kurallar="abd"):
    """Yorumdan DAYANAKSIZ cumleleri atar. Doner: (temiz yorum, [neden ...]). kurallar: uygulanacak denetimler.
      a) ILISKI: cumle iki kolon arasinda iliski iddia ediyor (birebir, ayni, kopya, belirler, turetilmis, toplam) ama o
         kolon cifti KOLONLAR ARASI BULGULAR'da o turde yok; bulgu «az satir» (zayif) iken kesin yazilmis; ya da dayanak
         tablonun tamami degilken iliski «tablonun tamaminda / her satirda» diye yazilmis.
      b) HUKUM: kolon icin «gereksiz, ise yaramaz, atilabilir, kullanilamaz» denmis. Yalniz kolon ozetinde TEK DEGERLI /
         TAMAMI BOS olan ya da bir bulguda baska kolonla HEPSINDE ayni cikan (kopya) kolon icin soylenebilir; «kullanilamaz
         / kullanilmamali» kisisel veri kolonlari (hassas) icin de.
      d) AD: girdide (kolon adlari, tablo adi, aciklamalar) GECMEYEN alt cizgili ad (dil modelinin uydurdugu degisken adi).
    (c: kolon ozetiyle celisen «sabit / bos» iddiasi hukum_suz'dedir.)
    iliski: kolon_iliski kaydi (bulgular yapili). hukum: {kolon: kod}. Kolon yorumunda cumle o kolon hakkindadir."""
    from fe_agent import kolon_iliski
    adlar = sorted((str(k) for k in kolonlar), key=len, reverse=True)
    bulgular = [b for b in ((iliski or {}).get("bulgular") or []) if isinstance(b, dict)]
    tamami = (iliski or {}).get("yontem") == "tamami"
    tur = lambda b: {b.get("tur"), _TAM} if b.get("tur") == "ayni" and b.get("uyan") == b.get("bakilan") else {b.get("tur")}  # noqa: E731
    kopya = set(k for b in bulgular if _TAM in tur(b) and not b.get("zayif") for k in b["kolonlar"])
    karar_izinli = set(k for k, kod in hukum.items() if kod in ("tek", "bos")) | kopya
    bilinen = _alt_cizgili(girdi) | set(_ad_sade(k) for k in adlar)
    nedenler = []

    def neden(metin):
        if metin not in nedenler:
            nedenler.append(metin)
        return False

    def gecerli(c, ek_kolon):
        k_ = _kucuk(c)
        kol = _gecen_kolonlar(c, adlar)
        if ek_kolon and ek_kolon not in kol:
            kol = kol + [ek_kolon]
        # d) uydurma ad
        yabanci = sorted(x for x in _alt_cizgili(c) if x not in bilinen) if "d" in kurallar else []
        if yabanci:
            return neden("girdide olmayan ad: %s" % ", ".join(yabanci[:4]))
        # b) kolon hakkinda karar
        karar = bool(_GEREKSIZ.search(k_)) and not _GEREKSIZ_DEGIL.search(k_)
        if "b" in kurallar and (karar or _KULLANIM.search(k_)):
            izinli = karar_izinli if karar else karar_izinli | set(hassas)      # («kullanılmamalı» kisisel veri kolonuna denebilir)
            if not any(k in izinli for k in kol):
                return neden("%s: kolonun gereksiz olduğuna hükmedilmiş" % (", ".join(kol[:3]) or "kolon adı yok"))
        # a) iliski iddiasi
        iddia = [(ad, kabul) for ad, desen, kabul in _ILISKI_SOZ if desen.search(k_)] if "a" in kurallar else []
        if iddia and len(kol) >= 2 and not _ILISKI_DEGIL.search(k_):
            kabul = set(t for _ad, liste in iddia for t in liste)
            destek = [b for b in bulgular if len(set(b.get("kolonlar") or []) & set(kol)) >= 2 and tur(b) & kabul]
            ad = "%s: «%s» denmiş" % (", ".join(kol[:3]), iddia[0][0])
            if not destek:
                return neden(ad + ", KOLONLAR ARASI BULGULAR'da bu ilişki yok")
            if all(b.get("zayif") for b in destek) and not _YUMUSAK.search(k_):
                return neden(ad + ", bulgu az satıra dayanıyor (kesin yazılamaz)")
            sayim = [kolon_iliski.tam_sayimi(b, iliski) for b in destek]
            hepsi_sayildi = all(x["durum"] == "sayildi" for x in sayim)
            if not tamami and not hepsi_sayildi and _TAMAMI.search(k_):
                return neden(ad + ", ilişki tablonun tamamı için söylenmiş (tablonun tamamında sayılmadı)")
            # (tablonun tamaminda sayildi ve UYMAYAN satir var: «her satırda / her zaman / kopya» yazilamaz)
            if hepsi_sayildi and all(x["uyan"] < x["bakilan"] for x in sayim) and (_TAMAMI.search(k_) or any(i_ == "kopya" for i_, _l in iddia)):
                return neden(ad + ", tablonun tamamında uymayan satır var (kesin yazılamaz)")
        return True

    def suz(metin, ek_kolon=None):
        return " ".join(c.strip() for c in _CUMLE.split(str(metin or "")) if c.strip() and gecerli(c, ek_kolon))
    temiz = dict(yorum)
    temiz["ozet"] = suz(yorum.get("ozet"))
    temiz["kolonlar"] = [x for x in ({"ad": o.get("ad"), "yorum": suz(o.get("yorum"), o.get("ad"))} for o in yorum.get("kolonlar") or []) if x["yorum"]]
    for anahtar, _b in BOLUMLER:
        if isinstance(yorum.get(anahtar), list):
            temiz[anahtar] = [m for m in (suz(x) for x in yorum[anahtar]) if m]
    return temiz, nedenler


def govde(ad, bulgu, aciklama="", aciklama_onay=False, kolon_aciklama=None, iliski=None, ozet_satirlar=None):
    """Dil modeline giden veri metni (gorulen satirlarin kolon bulgulari + kolon ozeti + tablo aciklamasi + kolon
    aciklamalari + kolonlar arasi bulgular ve dayanagi). Onceki yorum VERILMEZ."""
    from fe_agent import baz_oneri, kolon_iliski
    s = ["TABLO: %s" % ad, "GENEL:"] + ["  " + x for x in bulgu["genel"]]
    s += list(ozet_satirlar or ["KOLON ÖZETİ: YOK. Benzersizlik ve tek değer hükmü verme."])
    if aciklama:
        s.append("TABLO AÇIKLAMASI (%s): %s" % ("kullanıcı ONAYLADI: kesin bilgi" if aciklama_onay else "henüz onaylanmadı", str(aciklama)[:ACIKLAMA_BUTCE]))
    else:
        s.append("TABLO AÇIKLAMASI: YOK. Görülen satırlardan ve kolon özetinden yorumla.")
    s.append("GÖRÜLEN SATIRLARDA KOLONLAR (her satır: ad | tür | doluluk | farklı değer | veri bilgisi; sayılar YALNIZ görülen satırlar için; buradan kolonlar arası İLİŞKİ ÇIKARMA):")
    s += ["  " + x for x in bulgu["kolonlar"]]
    ka = [(k, v) for k, v in (kolon_aciklama or {}).items() if v]
    if ka:
        s.append("KOLON AÇIKLAMALARI (03; kullanıcının ya da sözlüğün verdiği):")
        s += ["  - %s: %s" % (k, str(v)[:300]) for k, v in ka[:KOLON_EN_COK]]
    if iliski:
        dayanak, soz = kolon_iliski.dayanak_metni(iliski)
        s.append("KOLONLAR ARASI BULGULAR (Python ile hesaplandı. DAYANAK: %s. İlişkiyi yazarken «%s» de):" % (dayanak, soz))
        s += ["  - " + b["metin"] + kolon_iliski.tam_metni(b, iliski) for b in iliski.get("bulgular") or []] or ["  (bu satırlarda belirgin bir ilişki bulunmadı: ilişki YAZMA)"]
    else:
        s.append("KOLONLAR ARASI BULGULAR: YOK (hesaplanamadı). Kolonlar arası ilişki YAZMA.")
    s.append("PENCERE SEÇENEKLERİ (platformda tanımlı; değişken önerirken yalnız bunları kullan): %s gün; %s ay."
             % (", ".join(str(x) for x in baz_oneri.GUN_SECENEK), ", ".join(str(x) for x in baz_oneri.AY_SECENEK)))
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


def temizle(ham, kolonlar, kaynak):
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
        yorum[anahtar] = liste(ham.get(anahtar))
    return yorum, fazla


def bos_mu(yorum):
    return not (yorum.get("ozet") or yorum.get("kolonlar") or any(yorum.get(a) for a, _b in BOLUMLER))


# ===========================================================================
# 3) IS: okuma, bulgular, dil modeli, saklama
# ===========================================================================
def _aciklama(t):
    return re.sub(r"\s+", " ", str(t.get("tablo_aciklama") or "")).strip()[:ACIKLAMA_BUTCE]


def _iliski_dayanagi(klasor, tablo, t, ozet, df, kolonlar):
    """KOLONLAR ARASI BULGULAR ve dayanagi (kolon_iliski kaydi). Sirayla:
      1) kolon ozeti hesaplanirken RASTGELE satirlarda olculmus bulgular (ozet["iliski"]);
      2) yoksa (ozet bu ozellikten once hesaplanmis ya da o adim atlanmis): tablonun ilk kolon_iliski.ILK_SATIR satiri
         okunur, bulgular orada olculur (dayanak «ilk N satır»; tablo o kadar satirdan kucukse «tablonun tamamı»);
      3) o okuma da yapilamazsa ekranda gorulen satirlar (dayanak «ilk N satır»; az satir oldugu bulguda yazar).
    df: ekranda gorulen satirlar (yeni kolonlar eklenmis, kolon secimi uygulanmis)."""
    from fe_agent import kaynak_sayfa as ks
    from fe_agent import kolon_iliski
    kayitli = kolon_iliski.sec(ozet.get("iliski"), kolonlar)
    if kayitli is not None:
        return kayitli
    ilk = kolon_iliski.ILK_SATIR
    ks._is_yaz(klasor, tablo, "yorum", asama="İlişkiler için ilk %s satır okunuyor" % kolon_iliski.binlik(ilk))
    try:
        genis = ks._yeni_kolonlu(ks._satir_oku(tablo, ilk, onbellek=False).head(ilk), ks.sade_turetleri(t))
        genis = genis[[c for c in genis.columns if str(c) in set(kolonlar)]]
        okundu = len(genis) >= len(df)
    except Exception:           # pylint: disable=broad-except
        okundu = False
    if not okundu:
        return kolon_iliski.kur(df, "ilk", kaynak="gorulen")
    # (istenenden az satir geldiyse ve kolon ozetinin satir sayisi da bunu asmiyorsa okunan, tablonun tamamidir)
    tamami = len(genis) < ilk and int(ozet.get("satir") or 0) <= len(genis)
    return kolon_iliski.kur(genis, "tamami" if tamami else "ilk", kaynak="ilk")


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
        iliski = _iliski_dayanagi(klasor, tablo, t, ozet, df, kolonlar)
        aciklama = _aciklama(t)
        onay = bool(t.get("tablo_onay")) and bool(aciklama)
        kolon_aciklama = dict((k, ((t.get("aciklama") or {}).get(k) or {}).get("metin") or "") for k in kolonlar)
        veri_metni = govde(ks.gorunen_ad(tablo), bulgu, aciklama, onay, kolon_aciklama, iliski, ozet_bulgulari(ozet, kolonlar))
        kaynak = veri_metni + " " + " ".join(kolonlar)
        ks._is_yaz(klasor, tablo, "yorum", asama="Dil modeli yorumluyor")
        hukumler = ozet_hukumleri(ozet, kolonlar)
        hukum, cok = dict((k, v["kod"]) for k, v in hukumler.items()), cok_degerliler(hukumler)
        yorum, hata, uyari = None, None, ""
        for _deneme in range(2):
            ham, hata = llm_mod.tablo_yorumla(veri_metni + uyari, zaman_asimi=ZAMAN_ASIMI)
            if ham is None:
                continue
            yorum, fazla = temizle(ham, kolonlar, kaynak)
            # KOLON OZETIYLE CELISEN cumle (or. ozet «tekrar ediyor» derken «benzersiz») ekrana cikmaz
            yorum, celiski = hukum_suz(yorum, hukum, cok)
            # DAYANAKSIZ cumle (bulgularda olmayan iliski, kolon hakkinda karar, uydurma ad) ekrana cikmaz
            yorum, kanitsiz = kanit_suz(yorum, kolonlar, iliski, hukum, bulgu["hassas"], veri_metni)
            if not fazla and not celiski and not kanitsiz and not bos_mu(yorum):
                break
            # (verilmeyen sayi, ozetle celisen hukum ya da dayanaksiz cumle yazdi: bir kez daha, uyarilarak; yine yazarsa
            #  o cumleler atilmis haliyle kalir)
            uyari = ""
            if fazla:
                uyari += "\nUYARI: önceki denemende girdide olmayan sayılar yazdın (%s). Girdide geçmeyen HİÇBİR sayı yazma." % ", ".join(sorted(set(fazla))[:8])
            if celiski:
                uyari += "\nUYARI: önceki denemende KOLON ÖZETİ ile çelişen hüküm yazdın (%s). Hükümleri YALNIZ KOLON ÖZETİ'nden al." % "; ".join(celiski[:8])
            if kanitsiz:
                uyari += ("\nUYARI: önceki denemende dayanağı olmayan cümleler yazdın (%s). Kolonlar arası ilişkiyi YALNIZ KOLONLAR ARASI BULGULAR'dan "
                          "ve dayanağıyla yaz; bir kolonun gereksiz olduğuna hükmetme; girdide olmayan alt çizgili ad yazma." % "; ".join(kanitsiz[:8]))
        ks.iptal_denetle(klasor, tablo, "yorum")       # (iptal edildi: yorum kaydedilmez)
        if yorum is None or bos_mu(yorum):
            raise AdimHatasi("Dil modeli yorumu yazamadı%s. Yeniden deneyebilirsiniz." % ((": " + str(hata)[:200]) if hata else ""))
        from fe_agent import kolon_iliski
        kayit = {"zaman": time.time(), "satir": int(bulgu["satir"]), "aciklama": aciklama, "aciklama_onay": onay, "yorum": yorum,
                 # yorumun dayandigi kolon ozeti (ekranda yazar) ve o siradaki hukumler (ozet yenilenince karsilastirilir)
                 "ozet": ozet_dayanagi(ozet), "hukum": hukum,
                 # kolonlar arasi bulgular ve DAYANAGI (ekranda «Kolonlar Arası Bulgular» tablosu; dil modeli bunlari gordu)
                 "iliski": kolon_iliski.sayfa_kaydi(iliski)}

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
      3) iliski dayanaksiz: yeni ozet kolonlar arasi iliskileri RASTGELE satirlarda olcmusse (ozet["iliski"]) yorumun
         iliski cumleleri o bulgularla denetlenir (kanit_suz, yalniz iliski kurali). Yorum BASKA bir dayanakla (ilk
         satirlar; ya da bu ozellikten once, gorulen satirlardan) yazilmissa ve bulgularda olmayan bir iliski
         soyluyorsa yenilenir.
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
    hukumler = ozet_hukumleri(t["ozet"], kolonlar)
    yeni = dict((k, v["kod"]) for k, v in hukumler.items())
    eski = son.get("hukum") if isinstance(son.get("hukum"), dict) else {}
    kesin = ("farkli", "tekrar", "tek", "bos")
    nedenler = ["%s: yorum yazılırken «%s» idi, şimdi «%s»" % (k, HUKUMLER[eski[k]], HUKUMLER[yeni[k]])
                for k in kolonlar if eski.get(k) in kesin and yeni.get(k) in kesin and eski[k] != yeni[k]]
    nedenler += [n for n in hukum_suz(son.get("yorum") or {}, yeni, cok_degerliler(hukumler))[1] if n not in nedenler]
    from fe_agent import kolon_iliski
    olculen = kolon_iliski.sec(t["ozet"].get("iliski"), kolonlar)
    eski_iliski = son.get("iliski") if isinstance(son.get("iliski"), dict) else {}
    if olculen is not None and (eski_iliski.get("yontem"), eski_iliski.get("satir")) != (olculen["yontem"], olculen["satir"]):
        nedenler += [n for n in kanit_suz(son.get("yorum") or {}, kolonlar, olculen, yeni, kurallar="a")[1] if n not in nedenler]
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
    """Sayfaya giden yorumlar (eskiden yeniye): [{"zaman", "satir", "aciklamali", "ozet": dayanagi | None, "yorum",
    "iliski": kolonlar arasi bulgular ve dayanagi | None (bu ozellikten once yazilmis yorumda yok)}]."""
    return [{"zaman": y.get("zaman") or 0, "satir": int(y.get("satir") or 0), "aciklamali": bool(y.get("aciklama")),
             "ozet": y.get("ozet") if isinstance(y.get("ozet"), dict) else None, "yorum": y.get("yorum") or {},
             "iliski": y.get("iliski") if isinstance(y.get("iliski"), dict) and isinstance(y["iliski"].get("bulgular"), list) else None}
            for y in (t.get("yorumlar") or [])]
