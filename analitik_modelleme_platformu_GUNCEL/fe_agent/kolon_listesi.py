# -*- coding: utf-8 -*-
"""fe_agent/kolon_listesi.py - KOLON ADI LISTESI: kullanicinin verdigi Excel / CSV / metin dosyasindaki adlari okur.

NE
  «Çalışılacak Kolonlar» bolumunde kullanici kolon adlarinin yazili oldugu bir dosya verir (Excel .xlsx, CSV, metin).
  Bu modul dosyadaki ADLARI cikarir; ekran onlari tablonun kolonlariyla esler ve eslesen kolonlari LISTELER. Kullanici
  sonra «Toplu işlem» dugmeleriyle o kolonlari topluca cikarir ya da yalniz onlari birakir. Dosya SAKLANMAZ; kaynak veri
  ve tablonun kendisi degismez. Dil modeli kullanilmaz; dosyadaki hicbir sey calistirilmaz.

NASIL OKUNUR
  .xlsx : ILK sayfadaki BUTUN dolu hucreler (adlar bir sutunda da, bir satirda da olabilir). Dosya bir zip arsividir;
          yalniz paylasilan yazilar ve ilk sayfa okunur (Python'un kendi zip ve XML okuyucusuyla; ek kutuphane gerekmez).
          Formul hucresinde dosyada kayitli SONUC okunur; formul calistirilmaz.
  metin : satirlar; her satir virgul, noktali virgul, sekme ya da dik cizgiyle hucrelere bolunur; tirnaklar atilir.
  Eski Excel (.xls) okunmaz: kullanicidan .xlsx ya da .csv istenir.
  Adlar dosyadaki sirayla, tekrarsiz doner (buyuk / kucuk harf farki tekrar sayilir).
"""
import base64
import binascii
import io
import re
import zipfile
from xml.etree import ElementTree

from fe_agent.akis_durum import AdimHatasi

DOSYA_EN_BUYUK = 5 * 1024 * 1024        # dosyanin en cok boyutu (bayt)
ACIK_EN_BUYUK = 40 * 1024 * 1024        # zip icinden acilan bir parcanin en cok boyutu
AD_EN_COK = 20000                       # okunan en cok ad
AD_EN_UZUN = 300
_AYRAC = re.compile(r"[,;\t|]")
_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _zip_parca(z, ad):
    """Zip icinden bir parca; yoksa None. Cok buyuk parca ve DTD / varlik tanimi iceren XML reddedilir."""
    try:
        bilgi = z.getinfo(ad)
    except KeyError:
        return None
    if bilgi.file_size > ACIK_EN_BUYUK:
        raise AdimHatasi("Excel dosyası çok büyük; kolon adlarını ayrı bir dosyaya alıp yeniden deneyin.")
    veri = z.read(ad)
    if b"<!DOCTYPE" in veri[:4096] or b"<!ENTITY" in veri[:4096]:
        raise AdimHatasi("Excel dosyası okunamadı.")
    return veri


def _xlsx_hucreleri(bayt):
    try:
        z = zipfile.ZipFile(io.BytesIO(bayt))
    except zipfile.BadZipFile:
        raise AdimHatasi("Excel dosyası okunamadı (bozuk ya da .xlsx değil).")
    with z:
        adlar = z.namelist()
        sayfalar = sorted((a for a in adlar if re.match(r"^xl/worksheets/sheet\d+\.xml$", a)), key=lambda a: int(re.findall(r"\d+", a)[-1]))
        if not sayfalar:
            raise AdimHatasi("Excel dosyasında sayfa bulunamadı.")
        try:
            ortak = []
            ham = _zip_parca(z, "xl/sharedStrings.xml")
            if ham:
                for si in ElementTree.fromstring(ham).iter(_NS + "si"):
                    ortak.append("".join(t.text or "" for t in si.iter(_NS + "t")))
            hucreler = []
            for c in ElementTree.fromstring(_zip_parca(z, sayfalar[0])).iter(_NS + "c"):
                tur, v = c.get("t"), c.find(_NS + "v")
                if tur == "inlineStr":
                    deger = "".join(t.text or "" for t in c.iter(_NS + "t"))
                elif v is None or v.text is None:
                    continue
                elif tur == "s":
                    try:
                        deger = ortak[int(v.text)]
                    except (ValueError, IndexError):
                        continue
                else:
                    deger = v.text
                hucreler.append(deger)
                if len(hucreler) > AD_EN_COK * 5:
                    break
        except ElementTree.ParseError:
            raise AdimHatasi("Excel dosyası okunamadı.")
    return hucreler


def _metin_hucreleri(bayt):
    for kod in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            metin = bayt.decode(kod)
            break
        except UnicodeDecodeError:
            continue
    if "\x00" in metin[:2000]:
        raise AdimHatasi("Bu dosya okunamadı; kolon adlarını Excel (.xlsx), CSV ya da metin dosyası olarak verin.")
    hucreler = []
    for satir in metin.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        hucreler.extend(_AYRAC.split(satir))
        if len(hucreler) > AD_EN_COK * 5:
            break
    return hucreler


def adlari_oku(dosya_adi, bayt):
    """Dosyadaki adlar. Doner: {"dosya", "adlar": [...], "hucre": dolu hucre sayisi, "kesildi": bool}."""
    bayt = bytes(bayt or b"")
    if not bayt:
        raise AdimHatasi("Dosya boş.")
    if len(bayt) > DOSYA_EN_BUYUK:
        raise AdimHatasi("Dosya çok büyük (en çok %d MB). Yalnız kolon adlarını içeren bir dosya verin." % (DOSYA_EN_BUYUK // (1024 * 1024)))
    if bayt[:4] == b"PK\x03\x04":
        hucreler = _xlsx_hucreleri(bayt)
    elif bayt[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise AdimHatasi("Eski Excel biçimi (.xls) okunamıyor; dosyayı .xlsx ya da .csv olarak kaydedip yeniden verin.")
    else:
        hucreler = _metin_hucreleri(bayt)
    adlar, gorulen, dolu = [], set(), 0
    for h in hucreler:
        ad = " ".join(str(h or "").replace("\xa0", " ").split()).strip("\"'`").strip()
        if not ad:
            continue
        dolu += 1
        ad = ad[:AD_EN_UZUN]
        anahtar = ad.upper()
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        if len(adlar) < AD_EN_COK:
            adlar.append(ad)
    if not adlar:
        raise AdimHatasi("Dosyada ad bulunamadı.")
    temiz_dosya = re.sub(r"[\x00-\x1f]", "", str(dosya_adi or "")).replace("\\", "/").split("/")[-1][:120] or "dosya"
    return {"dosya": temiz_dosya, "adlar": adlar, "hucre": dolu, "kesildi": len(gorulen) > len(adlar)}


def veriden_oku(dosya_adi, veri):
    """veri: base64 (istenirse «data:...;base64,» onekiyle)."""
    ham = str(veri or "")
    if ham.startswith("data:"):
        ham = ham.split(",", 1)[1] if "," in ham else ""
    if len(ham) > DOSYA_EN_BUYUK * 4 // 3 + 16:
        raise AdimHatasi("Dosya çok büyük (en çok %d MB). Yalnız kolon adlarını içeren bir dosya verin." % (DOSYA_EN_BUYUK // (1024 * 1024)))
    try:
        bayt = base64.b64decode(ham, validate=True)
    except (binascii.Error, ValueError):
        raise AdimHatasi("Dosya okunamadı.")
    return adlari_oku(dosya_adi, bayt)
