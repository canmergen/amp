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

Kullanim (depo kokunden):
  python3 araclar/surum_yaz.py            # damgalari yazar (style.css / index.html / app.js degisince calistirilir)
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
    return (stil + "\n/* %s */\n:root { --amp-stil-surum: %s; }\n" % (NOT, s),
            html + "\n<!-- %s -->\n<span id=\"amp-html-surum\" data-surum=\"%s\" hidden></span>\n" % (NOT, h),
            JS_KALIP.sub("const AMP_DOSYA_SURUM = { stil: \"%s\", html: \"%s\" };" % (s, h), js))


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
