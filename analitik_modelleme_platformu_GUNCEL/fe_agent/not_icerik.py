# -*- coding: utf-8 -*-
"""fe_agent/not_icerik.py - NOTUN BICIMLI ICERIGI: temizleme (izinli etiketler), duz metne cevirme, gorsel denetimi.

NE
  «Notlar» sayfasindaki not bicimli yazilir (baslik, kalin / italik, liste, yapilacak listesi, tablo, baglanti, gorsel).
  Ekran icerigi HTML olarak yollar; bu modul onu KAYDETMEDEN ONCE temizler: yalniz asagidaki etiketler ve nitelikler
  kalir, gerisi (betik, stil, olay nitelikleri, bilinmeyen etiket) atilir. Boylece kayda calisabilir kod giremez;
  baska yerden yapistirilan (Word, web sayfasi) icerik de sadelesir.

  IZINLI: p, br, h1-h3, strong / b, em / i, u, s, sup, sub, mark, span, code, pre, blockquote, ul, ol, li, hr,
          a (href: http, https, mailto; uygulama ici: amp:not/<kimlik>, amp:tahta/<kimlik>; data-sayfa="1": sayfa cipi), table / thead / tbody / tr / th / td, img (yalniz data-gorsel: notun kendi gorseli).
  NITELIK: a[href]; img[data-gorsel, data-en]; ul[data-tur="yap"] (yapilacak listesi); li[data-tik="0|1"];
           td / th[colspan, rowspan] (birlestirilmis hucre; 2 - 50);
           pre[data-dil] (kod blogunun dili: sql, python, r, json, kabuk);
           img[data-tahta] (nota gomulu Tasarim Tahtasi; yalniz tahtanin kimligi);
           blockquote[data-not (YAPISKAN NOT: sari, yesil, mavi, pembe, turuncu), data-yer (sag, sol, genis)];
           hr[data-sayfa="1"] (SAYFA SONU: Word / PDF'te yeni sayfa baslatir);
           p, h1-h3[data-hiza (orta, sag, iki), data-aralik (satir araligi), data-girinti (1-6)];
           span[data-yt (yazi tipi), data-boy (yazi boyu), data-renk (yazi rengi)]; mark[data-vurgu (vurgu rengi)];
           span[data-formul (FORMUL: LaTeX kaynagi, en cok FORMUL_UZUN harf; icindeki yazi da kaynaktir)].
           Degerler SABIT listelerden secilir (YAZI_TIPLERI, YAZI_BOYLARI, ...); listede olmayan deger ve baska her
           nitelik (style, class, on...) atilir. Hicbir niteligi kalmayan span acilir (yazisi kalir).

  duz_metin: icerigin yazi hali (arama, liste onizlemesi ve dil modeli icin). Dil modeli burada kullanilmaz.
"""
import hashlib
import html as html_mod
import re
from html.parser import HTMLParser

from fe_agent.akis_durum import AdimHatasi

ICERIK_EN_UZUN = 600000         # temizlenmis icerigin en cok karakteri
GORSEL_EN_BUYUK = 3 * 1024 * 1024     # bir gorselin en cok boyutu (bayt)
DERINLIK_EN_COK = 40
_GORSEL_KIMLIK = re.compile(r"^[a-f0-9]{16}$")
_TAHTA_KIMLIK = re.compile(r"^[a-f0-9]{8,32}$")       # nota gomulu tahtanin kimligi (kisisel_kayit kimlik bicimi)

IZINLI = frozenset("p br h1 h2 h3 strong b em i u s sup sub mark span code pre blockquote ul ol li hr a table thead tbody tr th td img".split())
# Bicim degerleri (ekrandaki listelerle AYNI: webapp/app.js NT_YT, NT_BOY, NT_RENK, NT_VURGU, NT_ARALIK)
YAZI_TIPLERI = frozenset("varsayilan arial calibri verdana tahoma times georgia courier consolas".split())
YAZI_BOYLARI = frozenset("varsayilan 10 11 12 14 16 18 20 24 28 36 48".split())
YAZI_RENKLERI = frozenset("varsayilan kirmizi turuncu yesil mavi mor gri".split())
VURGU_RENKLERI = frozenset("yesil mavi pembe gri".split())          # (nitelik yoksa sari)
SATIR_ARALIKLARI = frozenset(("1", "1.15", "1.5", "2"))
GIRINTILER = frozenset("123456")
HIZALAR = frozenset(("orta", "sag", "iki"))
ESLE = {"div": "p", "strike": "s", "del": "s", "h4": "h3", "h5": "h3", "h6": "h3"}
BOS = frozenset(("br", "hr", "img"))
# icerigiyle birlikte atilanlar (yazisi da alinmaz)
NOT_RENKLERI = frozenset("sari yesil mavi pembe turuncu".split())     # yapiskan notun rengi (blockquote[data-not])
NOT_YERLERI = frozenset(("sag", "sol", "genis"))                       # yapiskan notun yeri (nitelik yoksa satirda, dar)
KOD_DILLERI = frozenset(("sql", "python", "r", "json", "kabuk"))    # kod blogunun dil etiketi (pre[data-dil])
FORMUL_UZUN = 400                # bir formulun LaTeX kaynagi (span[data-formul])
BIRLESIM_EN_COK = 50            # bir tablo hucresinin kaplayabildigi en cok satir / sutun (colspan / rowspan)
ATILAN = frozenset("script style iframe object embed noscript template svg math head title meta link form select textarea button canvas audio video".split())
BLOK = frozenset("p h1 h2 h3 pre blockquote ul ol li table thead tbody tr th td hr".split())
PARAGRAF = frozenset(("p", "h1", "h2", "h3"))
# etiket -> (kapatilacak kardesler, aramayi durduran kapsayicilar)
_KARDES = {"li": (("li",), ("ul", "ol")), "tr": (("tr",), ("table", "thead", "tbody")), "td": (("td", "th"), ("tr", "table")), "th": (("td", "th"), ("tr", "table"))}
# (amp:not / amp:tahta: UYGULAMA ICI baglanti: kullanicinin baska bir notu / tahtasi; hedef acilirken sunucu sahipligi yine denetler)
_HREF = re.compile(r"^(?:(?:https?://|mailto:)[^\s\"'<>`]{1,2000}|amp:(?:not|tahta)/[a-f0-9]{8,32})$", re.I)


_IC_NOT = re.compile(r"^amp:not/([a-f0-9]{8,32})$", re.I)
_BAG_BUL = re.compile(r'<a href="amp:not/([a-f0-9]{8,32})"', re.I)


def baglar(icerik):
    """Temizlenmis icerikteki BASKA NOTLARA giden baglantilarin hedefleri (kimlikler; yinelenmeden, sirasiyla)."""
    cikti = []
    for k in _BAG_BUL.findall(str(icerik or "")):
        if k.lower() not in cikti:
            cikti.append(k.lower())
    return cikti


class _Temizleyici(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.cikti, self.yigin, self.atla, self.span_yigin = [], [], 0, []

    def _kapat(self, etiket):
        """Yigindaki en ustteki etiket'e kadar (o dahil) kapatir."""
        while self.yigin:
            t = self.yigin.pop()
            self.cikti.append("</%s>" % t)
            if t == etiket:
                return

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if self.atla or tag in ATILAN:
            if tag in ATILAN:
                self.atla += 1
            return
        tag = ESLE.get(tag, tag)
        if tag not in IZINLI:
            return
        a = dict((k.lower(), v if v is not None else "") for k, v in attrs)
        nitelik = ""
        if tag == "a":
            href = str(a.get("href") or "").strip()
            if not _HREF.match(href):
                return                      # gecersiz baglanti: etiket atilir, yazisi kalir
            nitelik = ' href="%s" target="_blank" rel="noopener noreferrer"' % html_mod.escape(href, quote=True)
            if a.get("data-sayfa") == "1" and _IC_NOT.match(href):      # SAYFA CIPI: baska bir nota giden baglanti (yazisi o notun adidir)
                nitelik += ' data-sayfa="1"'
        elif tag == "img":
            kimlik, tahta = str(a.get("data-gorsel") or ""), str(a.get("data-tahta") or "")
            if _GORSEL_KIMLIK.match(kimlik):
                nitelik = ' data-gorsel="%s"' % kimlik
            elif _TAHTA_KIMLIK.match(tahta):  # nota gomulu Tasarim Tahtasi: yalniz kimligi saklanir (resmi ekranda uretilir)
                nitelik = ' data-tahta="%s"' % tahta
            else:
                return                      # notun kendi gorseli / tahtasi degil (dis adres, gomulu veri): alinmaz
            if a.get("data-en") in ("25", "50", "75", "100"):
                nitelik += ' data-en="%s"' % a["data-en"]
        elif tag == "ul" and a.get("data-tur") == "yap":
            nitelik = ' data-tur="yap"'
        elif tag == "li" and a.get("data-tik") in ("0", "1"):
            nitelik = ' data-tik="%s"' % a["data-tik"]
        elif tag in PARAGRAF:
            for ad, izinli in (("data-hiza", HIZALAR), ("data-aralik", SATIR_ARALIKLARI), ("data-girinti", GIRINTILER)):
                if a.get(ad) in izinli:
                    nitelik += ' %s="%s"' % (ad, a[ad])
        elif tag == "span":
            for ad, izinli in (("data-yt", YAZI_TIPLERI), ("data-boy", YAZI_BOYLARI), ("data-renk", YAZI_RENKLERI)):
                if a.get(ad) in izinli:
                    nitelik += ' %s="%s"' % (ad, a[ad])
            formul = re.sub(r"\s+", " ", a["data-formul"]).strip()[:FORMUL_UZUN] if isinstance(a.get("data-formul"), str) else ""
            if formul:                      # FORMUL: yalniz LaTeX kaynagi saklanir (cizimi ekranda, her acilista kaynaktan kurulur)
                nitelik = ' data-formul="%s"' % html_mod.escape(formul, quote=True)
            self.span_yigin.append(bool(nitelik))
            if not nitelik:
                return                      # bicimi olmayan span: etiket atilir, yazisi kalir
        elif tag == "mark" and a.get("data-vurgu") in VURGU_RENKLERI:
            nitelik = ' data-vurgu="%s"' % a["data-vurgu"]
        elif tag == "blockquote" and a.get("data-not") in NOT_RENKLERI:     # yapiskan not: rengi ve yeri
            nitelik = ' data-not="%s"' % a["data-not"]
            if a.get("data-yer") in NOT_YERLERI:
                nitelik += ' data-yer="%s"' % a["data-yer"]
        elif tag == "hr" and a.get("data-sayfa") == "1":            # sayfa sonu
            nitelik = ' data-sayfa="1"'
        elif tag == "pre" and a.get("data-dil") in KOD_DILLERI:     # kod blogunun dil etiketi
            nitelik = ' data-dil="%s"' % a["data-dil"]
        elif tag in ("td", "th"):           # birlestirilmis hucre: kapladigi sutun / satir sayisi
            for ad in ("colspan", "rowspan"):
                v = str(a.get(ad) or "")
                if v.isdigit() and 2 <= int(v) <= BIRLESIM_EN_COK:
                    nitelik += ' %s="%d"' % (ad, int(v))
        if tag in BLOK:
            # acik paragraf / baslik icinde yeni blok baslamaz: once o kapanir (ic ice <p> olmaz)
            for i in range(len(self.yigin) - 1, -1, -1):
                if self.yigin[i] in PARAGRAF:
                    while len(self.yigin) > i:
                        self.cikti.append("</%s>" % self.yigin.pop())
                    break
        # kapanmamis kardes (<li>a<li>b, <td>1<td>2, <tr>..<tr>): yenisi acilmadan once eskisi kapanir
        kardes = _KARDES.get(tag)
        if kardes:
            for i in range(len(self.yigin) - 1, -1, -1):
                if self.yigin[i] in kardes[1]:
                    break
                if self.yigin[i] in kardes[0]:
                    while len(self.yigin) > i:
                        self.cikti.append("</%s>" % self.yigin.pop())
                    break
        if tag in BOS:
            self.cikti.append("<%s%s>" % (tag, nitelik))
            return
        if len(self.yigin) >= DERINLIK_EN_COK:
            return
        self.yigin.append(tag)
        self.cikti.append("<%s%s>" % (tag, nitelik))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        t = ESLE.get(tag.lower(), tag.lower())
        if t in IZINLI and t not in BOS and self.yigin and self.yigin[-1] == t and not self.atla:
            self._kapat(t)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ATILAN:
            self.atla = max(0, self.atla - 1)
            return
        if self.atla:
            return
        tag = ESLE.get(tag, tag)
        if tag == "span":
            if not self.span_yigin or not self.span_yigin.pop():
                return                      # acilisi atilmis (bicimsiz) span: kapanisi da atilir
        if tag in IZINLI and tag not in BOS and tag in self.yigin:
            self._kapat(tag)

    def handle_data(self, data):
        if not self.atla and data:
            self.cikti.append(html_mod.escape(data, quote=False))

    def sonuc(self):
        while self.yigin:
            self.cikti.append("</%s>" % self.yigin.pop())
        return "".join(self.cikti)


def temizle(icerik):
    """Icerigi (HTML) temizler: yalniz izinli etiketler ve nitelikler kalir. Cok uzunsa AdimHatasi."""
    ham = str(icerik or "").replace("\x00", "")
    if len(ham) > ICERIK_EN_UZUN * 4:
        raise AdimHatasi("Not çok uzun; kaydedilemedi.")
    t = _Temizleyici()
    try:
        t.feed(ham)
        t.close()
    except Exception:           # pylint: disable=broad-except
        raise AdimHatasi("Notun içeriği okunamadı.")
    temiz = re.sub(r"<(p|h[1-3])(?: data-[a-z]+=\"[a-z0-9.]+\")*></\1>", "", t.sonuc())      # ici bos paragraf / baslik (satir bosluklari <p><br></p> olarak kalir)
    if len(temiz) > ICERIK_EN_UZUN:
        raise AdimHatasi("Not çok uzun (en çok %s karakter); kaydedilemedi." % "{:,}".format(ICERIK_EN_UZUN).replace(",", "."))
    return temiz


class _Duzlestirici(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.cikti, self.listeler, self.hucre = [], [], 0

    def _satir(self):
        if self.cikti and not self.cikti[-1].endswith("\n"):
            self.cikti.append("\n")

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("ul", "ol"):
            self._satir()
            self.listeler.append(["yap" if a.get("data-tur") == "yap" else tag, 0])
        elif tag == "li":
            self._satir()
            tur = self.listeler[-1] if self.listeler else ["ul", 0]
            tur[1] += 1
            girinti = "  " * max(0, len(self.listeler) - 1)
            self.cikti.append(girinti + ("[x] " if a.get("data-tik") == "1" else "[ ] ") if tur[0] == "yap" else girinti + ("%d. " % tur[1] if tur[0] == "ol" else "- "))
        elif tag == "tr":
            self._satir()
            self.hucre = 0
        elif tag in ("td", "th"):
            if self.hucre:
                self.cikti.append(" | ")
            self.hucre += 1
        elif tag == "br":
            self.cikti.append("\n")
        elif tag == "hr":
            self._satir()
            self.cikti.append("---\n")
        elif tag == "img":
            self.cikti.append("[tahta]" if a.get("data-tahta") else "[görsel]")
        elif tag in BLOK:
            self._satir()

    def handle_endtag(self, tag):
        if tag in ("ul", "ol"):
            if self.listeler:
                self.listeler.pop()
            self._satir()
        elif tag in BLOK and tag not in ("td", "th", "thead", "tbody"):
            self._satir()

    def handle_data(self, data):
        self.cikti.append(data)


class _IsToplayici(HTMLParser):
    """Yapilacak listelerindeki (ul[data-tur="yap"]) maddeler: [(yazi, isaretli mi)]. Ic ice maddede her madde kendi yazisiyla."""

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.listeler, self.acik, self.isler = [], [], []      # listeler: acik ul / ol'lerin «yap mi» bilgisi; acik: acik maddeler

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("ul", "ol"):
            self.listeler.append(tag == "ul" and a.get("data-tur") == "yap")
        elif tag == "li" and self.listeler and self.listeler[-1]:
            self.acik.append({"yazi": [], "tik": a.get("data-tik") == "1", "derinlik": len(self.listeler)})
            self.isler.append(self.acik[-1])            # (nottaki SIRASIYLA: ust madde alt maddelerinden once)
        elif tag == "br" and self.acik:
            self.acik[-1]["yazi"].append(" ")

    def handle_endtag(self, tag):
        if tag == "li" and self.acik and self.acik[-1]["derinlik"] == len(self.listeler):
            self.acik.pop()
        elif tag in ("ul", "ol") and self.listeler:
            self.listeler.pop()

    def handle_data(self, data):
        if self.acik and self.acik[-1]["derinlik"] == len(self.listeler):
            self.acik[-1]["yazi"].append(data)


def isler(icerik):
    """Notun yapilacak listelerindeki maddeler, nottaki sirasiyla: [(yazi, isaretli mi)]. Bos madde alinmaz."""
    t = _IsToplayici()
    try:
        t.feed(str(icerik or ""))
        t.close()
    except Exception:           # pylint: disable=broad-except
        return []
    cikti = []
    for m in t.isler:
        yazi = re.sub(r"\s+", " ", "".join(m["yazi"]).replace("\xa0", " ")).strip()
        if yazi:
            cikti.append((yazi, m["tik"]))
    return cikti


def duz_metin(icerik):
    """Temizlenmis icerigin yazi hali: paragraf basina satir; madde «- », numara «1. », yapilacak «[ ] / [x] »;
    tablo hucreleri « | » ile; gorsel «[görsel]»."""
    d = _Duzlestirici()
    d.feed(str(icerik or ""))
    d.close()
    metin = "".join(d.cikti).replace("\xa0", " ").replace("\u200b", "")
    metin = "\n".join(s.rstrip() for s in metin.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", metin).strip()


def metinden_html(metin):
    """Duz metinden icerik: satir basina paragraf (bicimsiz eski notlar ve duz metin kayitlari icin)."""
    satirlar = str(metin or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "".join("<p>%s</p>" % (html_mod.escape(s, quote=False) if s.strip() else "<br>") for s in satirlar) if any(s.strip() for s in satirlar) else ""


def gorsel_kimlikleri(icerik):
    """Icerikte kullanilan gorsellerin kimlikleri (sirayla, tekrarsiz)."""
    cikti = []
    for k in re.findall(r'<img data-gorsel="([a-f0-9]{16})"', str(icerik or "")):
        if k not in cikti:
            cikti.append(k)
    return cikti


# (uzanti, mime, tanima). SVG ALINMAZ: icinde betik tasiyabilir.
def gorsel_turu(veri):
    """Gorselin turu ILK BAYTLARINDAN anlasilir (dosya adina / istemcinin dedigine guvenilmez). Doner: (uzanti, mime);
    taninmiyorsa None."""
    b = bytes(veri[:16])
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if b.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg"
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return "gif", "image/gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp", "image/webp"
    return None


def gorsel_kimligi(veri):
    """Gorselin kimligi iceriginden turetilir: ayni gorsel iki kez eklenirse tek dosya olur."""
    return hashlib.sha256(bytes(veri)).hexdigest()[:16]
