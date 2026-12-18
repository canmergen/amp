# -*- coding: utf-8 -*-
"""fe_agent/notlar.py - NOTLAR sayfasi: kullanicinin kendi notlari; istenirse dil modeli yardimi.

NE
  Not = ad + duz metin. Kullaniciya ozeldir, calismadan bagimsizdir (fe_agent/kisisel_kayit.py). Ekran her degisikligi
  kendiliginden kaydeder (kaydet).

DIL MODELI (dm): notun (ya da secili bolumunun) OZETI, TOPARLANMIS hali, MADDELERE ayrilmis hali ya da kullanicinin
  kendi istegi. Sonuc ONERIDIR: kayda YAZILMAZ; ekranda gosterilir, kullanici notun sonuna ekler, secili bolumun / notun
  yerine koyar ya da vazgecer. Dil modeli sayi HESAPLAMAZ: cevapta notta (ve istekte) GECMEYEN sayi varsa kod bunlari
  ayri listeler ("yeni_sayilar") ve ekran uyarir (cift dikis: dil modeli yazar, kod denetler).
"""
import re
import time

from fe_agent import hafiza_duzeni
from fe_agent import kisisel_kayit
from fe_agent.akis_durum import AdimHatasi

NOT_EN_COK = 500
AD_EN_UZUN = 80
METIN_EN_UZUN = 200000          # bir notun en cok karakteri
TALIMAT_EN_UZUN = 1000
DM_METIN_EN_UZUN = 24000        # dil modeline bir kerede giden en cok karakter (uzun notta bolum secilir)
ONIZLEME_EN_UZUN = 140
VARSAYILAN_AD = "Adsız Not"

# (kod, dugmedeki adi, dil modeline gorev)
ISTEKLER = (
    ("ozet", "Özetle", "Notu en çok 6 kısa maddeyle özetle. Yalnız notta yazanı kullan; yorum, öneri ve yeni bilgi ekleme."),
    ("toparla", "Toparla", "Notun yazımını ve düzenini düzelt: yazım hatalarını gider, cümleleri sadeleştir, dağınık satırları "
                           "başlıklar ve maddeler altında topla. İÇERİĞİ DEĞİŞTİRME: hiçbir bilgiyi çıkarma, yeni bilgi ekleme."),
    ("madde", "Maddelere Ayır", "Notu üç başlık altında maddelere ayır: «Kararlar», «Yapılacaklar», «Açık Sorular». Bir başlığa "
                                "girecek bir şey yoksa altına «Yok» yaz. Yalnız notta yazanı kullan; yeni madde uydurma."),
    ("serbest", "Kendi İsteğim", ""),
)
ISTEK_SOZLUK = dict((k, (ad, gorev)) for k, ad, gorev in ISTEKLER)

SISTEM = (
    "Sen bir analistin not defterindeki yardımcısın. Sana bir NOT ve bir GÖREV verilir; görevi yalnız o nota uygularsın.\n"
    "KURALLAR:\n"
    "- Yalnız Türkçe yaz. Düz metin yaz: başlık için satırın sonuna iki nokta, madde için satır başına «- » kullan; "
    "yıldız, kare işareti, tablo ya da kod bloğu KULLANMA.\n"
    "- SAYI ÜRETME: notta yazmayan hiçbir sayı, oran, tarih ya da tutar yazma; hesap yapma, tahmin yürütme. Nottaki "
    "sayıları olduğu gibi aktar.\n"
    "- Notta olmayan kişi, tablo, kolon ya da karar uydurma. Emin olmadığın şeyi yazma.\n"
    "- Yalnız sonucu yaz: giriş cümlesi, açıklama, «İşte özet» gibi söz ekleme."
)


def _ozet(kayit):
    metin = str(kayit.get("metin") or "")
    return {"uzunluk": len(metin), "onizleme": re.sub(r"\s+", " ", metin).strip()[:ONIZLEME_EN_UZUN]}


DEFTER = kisisel_kayit.Defter(hafiza_duzeni.NOT_BOLUMU, hafiza_duzeni.NOT_DIZINI, "Not", NOT_EN_COK, _ozet)


def _metin(metin):
    metin = str(metin or "").replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    if len(metin) > METIN_EN_UZUN:
        raise AdimHatasi("Not çok uzun: bir not en çok %s karakter olabilir (şu an %s). Notu ikiye bölün."
                         % ("{:,}".format(METIN_EN_UZUN).replace(",", "."), "{:,}".format(len(metin)).replace(",", ".")))
    return metin


def liste(kullanici):
    """[{"id", "ad", "zaman", "uzunluk", "onizleme"}], son degisen ustte."""
    return DEFTER.liste(kullanici)


def olustur(kullanici, ad=None):
    kayit = {"id": DEFTER.yeni_kimlik(), "ad": kisisel_kayit.temiz_ad(ad, AD_EN_UZUN, VARSAYILAN_AD), "metin": "", "olusturma": time.time()}
    return DEFTER.yaz(kullanici, kayit)["id"]


def ac(kullanici, kimlik):
    k = DEFTER.oku(kullanici, kimlik)
    return {"id": k["id"], "ad": k.get("ad") or VARSAYILAN_AD, "metin": str(k.get("metin") or ""), "zaman": k.get("zaman"), "olusturma": k.get("olusturma")}


def kaydet(kullanici, kimlik, ad=None, metin=None):
    """Yalniz verilen alan degisir (ad ya da metin). Hicbir sey degismediyse yazilmaz (zaman ilerlemez)."""
    k = DEFTER.oku(kullanici, kimlik)
    yeni_ad = k.get("ad") if ad is None else kisisel_kayit.temiz_ad(ad, AD_EN_UZUN, VARSAYILAN_AD)
    yeni_metin = str(k.get("metin") or "") if metin is None else _metin(metin)
    if yeni_ad == k.get("ad") and yeni_metin == str(k.get("metin") or ""):
        return k
    k["ad"], k["metin"] = yeni_ad, yeni_metin
    return DEFTER.yaz(kullanici, k)


def sil(kullanici, kimlik):
    DEFTER.sil(kullanici, kimlik)


_SAYI = re.compile(r"\d+(?:[.,]\d+)*")


def yeni_sayilar(cevap, *kaynaklar):
    """Cevapta gecen ama kaynaklarda (not, istek) GECMEYEN sayilar, gorulme sirasiyla (en cok 20). Madde numarasi gibi
    satir basindaki «1.» / «2)» sayilari sayilmaz."""
    var = set()
    for k in kaynaklar:
        var.update(_SAYI.findall(str(k or "")))
    govde = re.sub(r"(?m)^\s*\d{1,2}[.)]\s", "", str(cevap or ""))
    cikti = []
    for s in _SAYI.findall(govde):
        if s not in var and s not in cikti:
            cikti.append(s)
    return cikti[:20]


def _duz_metin(cevap):
    """Dil modelinin cevabi duz metne: kod blogu cizgileri, kalin / baslik isaretleri atilir; madde isareti «- » olur."""
    satirlar = []
    for s in str(cevap or "").replace("\r", "").split("\n"):
        if s.strip().startswith("```"):
            continue
        s = re.sub(r"^\s{0,3}#{1,6}\s*", "", s)
        s = re.sub(r"^(\s*)[*•]\s+", r"\1- ", s)
        s = s.replace("**", "").replace("__", "")
        satirlar.append(s.rstrip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(satirlar)).strip()


def dm(kullanici, kimlik, istek, talimat="", metin=None):
    """Dil modeli yardimi. metin: ekrandaki (belki henuz kaydedilmemis) not ya da notun SECILI bolumu; verilmezse kayitli
    not. Doner: {"istek", "ad", "metin", "yeni_sayilar", "kaynak_uzunluk", "zaman"}. Kayda yazmaz."""
    from fe_agent import llm as llm_mod
    if istek not in ISTEK_SOZLUK:
        raise AdimHatasi("Bilinmeyen istek.")
    ad, gorev = ISTEK_SOZLUK[istek]
    talimat = re.sub(r"\s+", " ", str(talimat or "")).strip()[:TALIMAT_EN_UZUN]
    if istek == "serbest":
        if not talimat:
            raise AdimHatasi("Önce dil modelinden ne istediğinizi yazın.")
        gorev = talimat
    kaynak = _metin(DEFTER.oku(kullanici, kimlik).get("metin") if metin is None else metin).strip()
    if not kaynak:
        raise AdimHatasi("Not boş; dil modelinin üzerinde çalışacağı bir metin yok.")
    if len(kaynak) > DM_METIN_EN_UZUN:
        raise AdimHatasi("Bu metin dil modeli için çok uzun (%s karakter; en çok %s). Notun bir bölümünü seçip yeniden deneyin."
                         % ("{:,}".format(len(kaynak)).replace(",", "."), "{:,}".format(DM_METIN_EN_UZUN).replace(",", ".")))
    kullanici_mesaji = "%s\n\n%s" % (llm_mod._veri_blogu("GÖREV:", gorev) if istek == "serbest" else "GÖREV: " + gorev,
                                     llm_mod._veri_blogu("NOT:", kaynak))
    try:
        ham = llm_mod._cagir(SISTEM + llm_mod.SINIRLAYICI_KURALI, kullanici_mesaji, sicaklik=0.2)
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("Dil modeli cevap veremedi: %s" % llm_mod.model_adi_gizle(str(e))[:200])
    cevap = _duz_metin(llm_mod.model_adi_gizle(llm_mod._think_temizle(ham)))
    if not cevap:
        raise AdimHatasi("Dil modeli boş cevap verdi; yeniden deneyin.")
    return {"istek": istek, "ad": ad, "metin": cevap[:METIN_EN_UZUN], "yeni_sayilar": yeni_sayilar(cevap, kaynak, talimat),
            "kaynak_uzunluk": len(kaynak), "zaman": time.time()}


def islem(kullanici, ad, govde):
    """Notlar sayfasindan gelen tek istek. Doner: {"notlar", "acik"?, "oneri"?, "sinir"}."""
    govde = govde or {}
    kimlik = str(govde.get("id") or "")
    cikti = {}
    if ad == "olustur":
        kimlik = olustur(kullanici, govde.get("ad"))
    elif ad == "kaydet":
        kaydet(kullanici, kimlik, govde.get("ad"), govde.get("metin"))
    elif ad == "sil":
        sil(kullanici, kimlik)
        kimlik = ""
    elif ad == "dm":
        cikti["oneri"] = dm(kullanici, kimlik, str(govde.get("istek") or ""), govde.get("talimat"), govde.get("kaynak"))
    elif ad not in ("liste", "ac"):
        raise AdimHatasi("Bilinmeyen işlem.")
    cikti["notlar"] = liste(kullanici)
    if kimlik:
        cikti["acik"] = ac(kullanici, kimlik)
    cikti["sinir"] = {"ad": AD_EN_UZUN, "metin": METIN_EN_UZUN, "talimat": TALIMAT_EN_UZUN, "dm_metin": DM_METIN_EN_UZUN, "not": NOT_EN_COK}
    cikti["istekler"] = [[k, a] for k, a, _g in ISTEKLER]
    return cikti
