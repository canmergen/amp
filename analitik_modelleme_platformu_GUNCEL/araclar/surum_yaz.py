# -*- coding: utf-8 -*-
"""araclar/surum_yaz.py - WEBAPP DOSYA UYUMU: style.css ve index.html'in surum damgasini yazar.

Webapp dort dosyadir ve Dataiku'da AYRI sekmelere elle yapistirilir (HTML, CSS, JS, Python). Biri guncellenip oteki
unutulursa sayfa sessizce bozuk gorunur (ör. yeni app.js + eski style.css: yeni bolumlerin bicimi hic yuklenmez).
Bunu yakalamak icin:
  - style.css'in SONUNA  :root { --amp-stil-surum: s<ozet>; }
  - index.html'in SONUNA <span id="amp-html-surum" data-surum="h<ozet>" hidden></span>
  - app.js'e             const AMP_DOSYA_SURUM = { stil: "s<ozet>", html: "h<ozet>" };
yazilir. <ozet> dosyanin (damga satiri haric) iceriginin SHA-1 ozetinin ilk 10 hanesidir. app.js acilista ikisini
okur; bekledigiyle ayni degilse sayfanin ustunde kirmizi uyari cikar (hangi sekmenin eski oldugunu soyler). Damga
dosyanin SONUNDA oldugu icin yarim yapistirilan dosya da yakalanir.

JS TAMAMLIGI: app.js'in SONUNA  const AMP_JS_ORNEK = { f1: typeof f1, ... };  yazilir: dosyanin her yerinden (esit araliklarla)
secilmis ust duzey fonksiyonlar. app.js'in son satiri hepsinin tanimli oldugunu denetler; dosyanin basindaki zamanlayici
son satir calismadiysa kirmizi uyari cizer (bir parca unutulmus). Ornekler damga satirindan ONCEKI icerikten secilir.

JS PARCALARI (webapp/js_parcalari/js1.js, js2.js, ...): app.js GitHub'in sayfada gosteremeyecegi kadar buyuktur; indirilemeyen
bir bilgisayarda kopyalanabilsin diye AYNI dosya sirali parcalara bolunur. Parcalar sirayla (js1, js2, ...) ALT ALTA
yapistirilinca app.js'in BIREBIR aynisi olur (baslik / ek satir yok). Her parca PARCA_EN_COK bayti gecmeyecek sekilde
sirayla DOLDURULUR (esit bolunmez; son parca kalani tasir). Kesim yalniz UST DUZEY bir kapanis satirindan ("}", "};",
"});", "})();" tek basina, satir basinda) sonra yapilir: yorumun, metnin ya da bir fonksiyonun ortasinda kesilmez;
yapistirirken parcanin sonundaki satir sonu kaybolsa bile kod gecerli kalir. Parcalar bu aracla yazilir; elle degismez.

Kullanim (depo kokunden):
  python3 araclar/surum_yaz.py            # damgalari ve JS parcalarini yazar (style.css / index.html / app.js degisince)
  python3 araclar/surum_yaz.py --denetle  # yalniz denetler; uyumsuzsa 1 ile cikar
"""
import hashlib
import os
import re
import sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "webapp")
NOT = "DOSYA UYUMU (araclar/surum_yaz.py yazar; elle degistirmeyin)"
STIL_KALIP = re.compile(r"\n/\* DOSYA UYUMU[^\n]*\*/\n:root \{ --amp-stil-surum: s[0-9a-f]{10}; \}\n?\Z")
HTML_KALIP = re.compile(r"\n<!-- DOSYA UYUMU[^\n]*-->\n<span id=\"amp-html-surum\" data-surum=\"h[0-9a-f]{10}\" hidden></span>\n?\Z")
PARCA_KLASOR = "js_parcalari"
PARCA_EN_COK = 950000            # bir parcanin en buyuk boyu (bayt): GitHub'in sayfada gosterdigi sinirin (1 MB) altinda
PARCA_KESIM = ("}", "};", "});", "})();")
PARCA_AD = re.compile(r"^js(\d+)\.js$")
ORNEK_KALIP = re.compile(r"const AMP_JS_ORNEK = \{[^\n]*\};")
ORNEK_SAYI = 16                  # dosya boyunca esit araliklarla secilen ornek fonksiyon sayisi
FONKSIYON = re.compile(r"^(?:async )?function ([A-Za-z_$][\w$]*)\(", re.M)
JS_KALIP = re.compile(r"const AMP_DOSYA_SURUM = \{ stil: \"s[0-9a-f]{10}\", html: \"h[0-9a-f]{10}\" \};")


def _oku(ad):
    with open(os.path.join(KOK, ad), encoding="utf-8") as f:
        return f.read()


def _ozet(metin):
    return hashlib.sha1(metin.rstrip("\n").encode("utf-8")).hexdigest()[:10]


def hesapla():
    """Doner: (yeni style.css, yeni index.html, yeni app.js)."""
    stil = STIL_KALIP.sub("", _oku("style.css")).rstrip("\n")
    html = HTML_KALIP.sub("", _oku("index.html")).rstrip("\n")
    s, h = "s" + _ozet(stil), "h" + _ozet(html)
    js = _oku("app.js")
    if not JS_KALIP.search(js):
        raise SystemExit("app.js icinde AMP_DOSYA_SURUM satiri yok.")
    js = JS_KALIP.sub("const AMP_DOSYA_SURUM = { stil: \"%s\", html: \"%s\" };" % (s, h), js)
    return (stil + "\n/* %s */\n:root { --amp-stil-surum: %s; }\n" % (NOT, s),
            html + "\n<!-- %s -->\n<span id=\"amp-html-surum\" data-surum=\"%s\" hidden></span>\n" % (NOT, h),
            _ornekli(js))


def _ornekli(js):
    """AMP_JS_ORNEK satirini yazar: satirdan ONCEKI icerikte, esit araliklarla (her dilimin ilk ust duzey fonksiyonu)."""
    m = ORNEK_KALIP.search(js)
    if not m:
        raise SystemExit("app.js icinde AMP_JS_ORNEK satiri yok.")
    govde = js[:m.start()]
    bulunan = [(x.start(), x.group(1)) for x in FONKSIYON.finditer(govde)]
    adlar = []
    for k in range(ORNEK_SAYI):
        esik = len(govde) * k // ORNEK_SAYI
        aday = [ad for yer, ad in bulunan if yer >= esik]
        if aday and aday[0] not in adlar:
            adlar.append(aday[0])
    return js[:m.start()] + "const AMP_JS_ORNEK = { %s };" % ", ".join("%s: typeof %s" % (a, a) for a in adlar) + js[m.end():]


def parcala(js, en_cok=None):
    """app.js metnini sirali parcalara boler: [parca metni, ...]; "".join(parcalar) == js. Her parca en cok `en_cok` bayt
    (UTF-8) olacak sekilde DOLDURULUR; kesim yalniz ust duzey bir kapanis satirindan sonra yapilir (bkz. dosya basi). Sinira
    sigan boyle bir satir yoksa (tek bir ust duzey blok sinirdan buyuk) hata verir: sinir buyutulmeli ya da blok bolunmeli."""
    en_cok = en_cok or PARCA_EN_COK
    satirlar = js.split("\n")
    govde = [s + "\n" for s in satirlar[:-1]] + ([satirlar[-1]] if satirlar[-1] else [])
    boy = [len(s.encode("utf-8")) for s in govde]
    parcalar, bas = [], 0
    while bas < len(govde):
        toplam, son, i = 0, None, bas
        while i < len(govde) and toplam + boy[i] <= en_cok:
            toplam += boy[i]
            if govde[i].rstrip("\n") in PARCA_KESIM:
                son = i
            i += 1
        if i >= len(govde):
            son = len(govde) - 1                # kalan sigiyor: son parca
        if son is None:
            raise SystemExit("app.js %d. satirdan baslayan ust duzey blok %d bayttan buyuk: parcalanamadi." % (bas + 1, en_cok))
        parcalar.append("".join(govde[bas:son + 1]))
        bas = son + 1
    return parcalar


def _parca_durumu(js):
    """Doner: (yazilacak {dosya adi: metin}, silinecek eski parca adlari)."""
    klasor = os.path.join(KOK, PARCA_KLASOR)
    yeni = dict(("js%d.js" % (i + 1), p) for i, p in enumerate(parcala(js)))
    eski = sorted(a for a in (os.listdir(klasor) if os.path.isdir(klasor) else []) if PARCA_AD.match(a))
    yaz = {}
    for ad, metin in yeni.items():
        yol = os.path.join(klasor, ad)
        if not os.path.exists(yol) or open(yol, encoding="utf-8", newline="").read() != metin:
            yaz[ad] = metin
    return yaz, [a for a in eski if a not in yeni]


def main():
    yeni = dict(zip(("style.css", "index.html", "app.js"), hesapla()))
    farkli = [ad for ad, metin in yeni.items() if metin != _oku(ad)]
    yaz, sil = _parca_durumu(yeni["app.js"])
    if "--denetle" in sys.argv:
        if farkli or yaz or sil:
            print("UYUMSUZ: %s (python3 araclar/surum_yaz.py calistirin)" % ", ".join(farkli + ["%s/%s" % (PARCA_KLASOR, a) for a in sorted(yaz) + sil]))
            raise SystemExit(1)
        print("uyumlu")
        return
    for ad in farkli:
        with open(os.path.join(KOK, ad), "w", encoding="utf-8") as f:
            f.write(yeni[ad])
    klasor = os.path.join(KOK, PARCA_KLASOR)
    if yaz and not os.path.isdir(klasor):
        os.makedirs(klasor)
    for ad, metin in yaz.items():
        with open(os.path.join(klasor, ad), "w", encoding="utf-8", newline="") as f:
            f.write(metin)
    for ad in sil:                              # (app.js kuculduyse artan eski parca kalmaz)
        os.remove(os.path.join(klasor, ad))
    print("yazildi: %s" % (", ".join(farkli + ["%s/%s" % (PARCA_KLASOR, a) for a in sorted(yaz)] + ["silindi %s/%s" % (PARCA_KLASOR, a) for a in sil]) or "degisiklik yok"))


if __name__ == "__main__":
    main()
