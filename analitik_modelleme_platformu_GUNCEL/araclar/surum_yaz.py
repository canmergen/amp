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
son satir calismadiysa kirmizi uyari cizer (dosya yarim yapistirilmis). Ornekler damga satirindan ONCEKI icerikten secilir.

Kullanim (depo kokunden):
  python3 araclar/surum_yaz.py            # damgalari yazar (style.css / index.html / app.js degisince)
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


def main():
    yeni = dict(zip(("style.css", "index.html", "app.js"), hesapla()))
    farkli = [ad for ad, metin in yeni.items() if metin != _oku(ad)]
    if "--denetle" in sys.argv:
        if farkli:
            print("UYUMSUZ: %s (python3 araclar/surum_yaz.py calistirin)" % ", ".join(farkli))
            raise SystemExit(1)
        print("uyumlu")
        return
    for ad in farkli:
        with open(os.path.join(KOK, ad), "w", encoding="utf-8") as f:
            f.write(yeni[ad])
    print("yazildi: %s" % (", ".join(farkli) or "degisiklik yok"))


if __name__ == "__main__":
    main()
