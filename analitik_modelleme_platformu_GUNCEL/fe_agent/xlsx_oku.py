# -*- coding: utf-8 -*-
"""fe_agent/xlsx_oku.py - .xlsx ve .csv dosyasini TABLOYA cevirir (yalniz standart kutuphane + pandas).

NEDEN ELLE
  Dataiku kod ortaminda openpyxl kurulu OLMAYABILIR (bkz. xlsx_yaz.py). Bir
  .xlsx dosyasi zip icinde XML'dir; sozluk gibi kucuk, duz tablolari okumak
  icin gerekenler: sayfa adlari (workbook.xml), ortak metinler
  (sharedStrings.xml) ve sayfanin hucreleri (sheetN.xml).

NE OKUR
  Hucre DEGERLERI (metin, sayi, mantiksal). Bicim, formul metni, birlesik
  hucre, resim okunmaz; formulun hesaplanmis degeri (dosyada kayitliysa) okunur.
  Ilk dolu satir BASLIK sayilir. Butun degerler metin olarak doner (bos hucre
  None): bu modul sozluk okumak icindir, sayi tipine gerek yok.

SINIR
  Dosya EN_BUYUK_DOSYA, acilmis XML EN_BUYUK_XML baytla sinirlidir (asiri
  buyuk ya da bozuk dosya bellegi doldurmasin).
"""

import io
import re
import zipfile
import xml.etree.ElementTree as ET

EN_BUYUK_DOSYA = 20 * 1024 * 1024
EN_BUYUK_XML = 80 * 1024 * 1024
SATIR_EN_COK = 200000

_ANA = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_ILISKI = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


class DosyaHatasi(Exception):
    """Dosya okunamadi (kullaniciya soylenecek neden)."""


def _kolon_no(ref):
    """"C7" -> 2 (sifirdan baslayan kolon sirasi)."""
    n = 0
    for h in ref:
        if not h.isalpha():
            break
        n = n * 26 + (ord(h.upper()) - 64)
    return n - 1


def _xml(z, yol):
    try:
        bilgi = z.getinfo(yol)
    except KeyError:
        raise DosyaHatasi("dosyanın içinde beklenen bölüm yok (%s); geçerli bir .xlsx değil" % yol)
    if bilgi.file_size > EN_BUYUK_XML:
        raise DosyaHatasi("dosya çok büyük")
    return ET.fromstring(z.read(yol))


def _tablo_kur(satirlar):
    """[[deger, ...], ...] -> DataFrame (ilk dolu satir baslik; bos satirlar atilir)."""
    import pandas as pd
    dolu = [s for s in satirlar if any(v not in (None, "") for v in s)]
    if not dolu:
        return pd.DataFrame()
    genislik = max(len(s) for s in dolu)
    dolu = [list(s) + [None] * (genislik - len(s)) for s in dolu]
    baslik, gorulen = [], {}
    for i, b in enumerate(dolu[0]):
        ad = re.sub(r"\s+", " ", str(b)).strip() if b not in (None, "") else "KOLON_%d" % (i + 1)
        gorulen[ad] = gorulen.get(ad, 0) + 1
        baslik.append(ad if gorulen[ad] == 1 else "%s_%d" % (ad, gorulen[ad]))
    df = pd.DataFrame(dolu[1:], columns=baslik, dtype=object)
    df = df.astype(object).where(df.notna(), None)      # bos hucre None (NaN degil)
    return df.loc[:, [c for c in df.columns if df[c].notna().any() or not str(c).startswith("KOLON_")]]


def xlsx_sayfalari(veri):
    """.xlsx baytlari -> [(sayfa adi, DataFrame)] (dosyadaki sirayla)."""
    if len(veri) > EN_BUYUK_DOSYA:
        raise DosyaHatasi("dosya çok büyük (%d MB sınırı)" % (EN_BUYUK_DOSYA // (1024 * 1024)))
    try:
        z = zipfile.ZipFile(io.BytesIO(veri))
    except zipfile.BadZipFile:
        raise DosyaHatasi("geçerli bir .xlsx dosyası değil")
    try:
        ortak = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in _xml(z, "xl/sharedStrings.xml").findall(_ANA + "si"):
                ortak.append("".join(t.text or "" for t in si.iter(_ANA + "t")))
        hedefler = {r.get("Id"): r.get("Target") for r in _xml(z, "xl/_rels/workbook.xml.rels")}
        sayfalar = []
        for s in _xml(z, "xl/workbook.xml").iter(_ANA + "sheet"):
            hedef = hedefler.get(s.get(_ILISKI + "id")) or ""
            yol = hedef.lstrip("/") if hedef.startswith("/") else "xl/" + hedef
            if not hedef or yol not in z.namelist():
                continue
            satirlar = []
            for satir in _xml(z, yol).iter(_ANA + "row"):
                hucreler = []
                for i, c in enumerate(satir.findall(_ANA + "c")):
                    no = _kolon_no(c.get("r")) if c.get("r") else i
                    tip, v = c.get("t"), c.find(_ANA + "v")
                    if tip == "inlineStr":
                        deger = "".join(t.text or "" for t in c.iter(_ANA + "t"))
                    elif v is None or v.text is None:
                        deger = None
                    elif tip == "s":
                        try:
                            deger = ortak[int(v.text)]
                        except (ValueError, IndexError):
                            deger = None
                    elif tip == "b":
                        deger = "1" if v.text == "1" else "0"
                    else:
                        deger = v.text
                    if isinstance(deger, str):
                        deger = deger.strip() or None
                    while len(hucreler) <= no:
                        hucreler.append(None)
                    hucreler[no] = deger
                satirlar.append(hucreler)
                if len(satirlar) > SATIR_EN_COK:
                    raise DosyaHatasi("sayfada çok fazla satır var (%d sınırı)" % SATIR_EN_COK)
            sayfalar.append((str(s.get("name") or ""), _tablo_kur(satirlar)))
        return sayfalar
    except ET.ParseError:
        raise DosyaHatasi("dosyanın içeriği okunamadı (bozuk .xlsx)")
    finally:
        z.close()


def csv_tablosu(veri):
    """.csv baytlari -> DataFrame (ayrac ; , sekme arasindan kendiliginden; UTF-8 ya da Windows-1254)."""
    import pandas as pd
    if len(veri) > EN_BUYUK_DOSYA:
        raise DosyaHatasi("dosya çok büyük (%d MB sınırı)" % (EN_BUYUK_DOSYA // (1024 * 1024)))
    for kodlama in ("utf-8-sig", "cp1254"):
        try:
            metin = veri.decode(kodlama)
            break
        except UnicodeDecodeError:
            metin = None
    if metin is None:
        raise DosyaHatasi("dosyanın karakter kodlaması okunamadı")
    ilk = metin.split("\n", 1)[0]
    ayrac = max((";", ",", "\t", "|"), key=ilk.count)
    try:
        return pd.read_csv(io.StringIO(metin), sep=ayrac, dtype=str, keep_default_na=False, na_values=[""])
    except Exception as e:      # pylint: disable=broad-except
        raise DosyaHatasi("CSV okunamadı: %s" % str(e)[:120])


def tablolar(ad, veri):
    """Dosya adina gore: [(sayfa adi, DataFrame)]. Desteklenmeyen uzanti DosyaHatasi."""
    kucuk = str(ad).lower()
    if kucuk.endswith(".xlsx"):
        return xlsx_sayfalari(veri)
    if kucuk.endswith(".csv"):
        return [("", csv_tablosu(veri))]
    raise DosyaHatasi("yalnız .xlsx ve .csv dosyaları okunur")
