# -*- coding: utf-8 -*-
"""fe_agent/notlar.py - NOTLAR sayfasi: kullanicinin kendi notlari; istenirse dil modeli yardimi.

NE
  Not = ad + duz metin. Kullaniciya ozeldir, calismadan bagimsizdir (fe_agent/kisisel_kayit.py). Ekran her degisikligi
  kendiliginden kaydeder (kaydet).

KAYIP KORUMASI
  - SILINENLER: silinen not yok edilmez, cop kutusuna gider (kisisel_kayit: COP_GUN gun); geri getirilir ya da kalici silinir.
  - SURUMLER: not kaydedilirken ONCEKI metin, uzerinden SURUM_ARALIK saniye gectiyse ya da metnin buyuk kismi silindiyse
    surum olarak saklanir (en cok SURUM_EN_COK). Kullanici bir surume donebilir; donerken o anki metin de surum olur.
    Boylece metin yanlislikla silinip kendiliginden kaydedilse de geri gelir.

DIL MODELI (dm): notun (ya da secili bolumunun) OZETI, TOPARLANMIS hali, YAZIMI DUZELTILMIS hali, MADDELERE ayrilmis hali,
  CEVIRISI (Turkce metin Ingilizceye, baska dildeki metin Turkceye; yonu KOD belirler: dil_tahmini) ya da kullanicinin
  kendi istegi. Kullanicinin kendi istegi GOREV olarak gider (veri blogunda DEGIL: orasi «talimat sayma» denen yerdir;
  istek veri sayilinca dil modeli onu yok sayiyordu). Sonuc ONERIDIR: kayda YAZILMAZ; ekranda gosterilir, kullanici notun sonuna ekler, secili bolumun / notun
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

SURUM_EN_COK = 10               # bir notun saklanan en cok onceki surumu
SURUM_ARALIK = 120              # iki surum arasinda en az bu kadar saniye (buyuk silmede beklenmez)

# (kod, dugmedeki adi, dil modeline gorev). "cevir"in gorevi dile gore kurulur (_ceviri_gorevi).
ISTEKLER = (
    ("ozet", "Özetle", "Notu en çok 6 kısa maddeyle özetle. Yalnız notta yazanı kullan; yorum, öneri ve yeni bilgi ekleme."),
    ("toparla", "Toparla", "Notun yazımını ve düzenini düzelt: yazım hatalarını gider, cümleleri sadeleştir, dağınık satırları "
                           "başlıklar ve maddeler altında topla. İÇERİĞİ DEĞİŞTİRME: hiçbir bilgiyi çıkarma, yeni bilgi ekleme."),
    ("duzelt", "Yazımı Düzelt", "Yalnız yazım, noktalama ve dil bilgisi hatalarını düzelt. Cümlelerin yapısını, sırasını, sözcük "
                                "seçimini ve içeriği DEĞİŞTİRME; başlık ya da madde ekleme, satır düzenini koru. Hata yoksa "
                                "metni aynen yaz."),
    ("madde", "Maddelere Ayır", "Notu üç başlık altında maddelere ayır: «Kararlar», «Yapılacaklar», «Açık Sorular». Bir başlığa "
                                "girecek bir şey yoksa altına «Yok» yaz. Yalnız notta yazanı kullan; yeni madde uydurma."),
    ("cevir", "Çevir", ""),
    ("serbest", "Kendi İsteğim", ""),
)
ISTEK_SOZLUK = dict((k, (ad, gorev)) for k, ad, gorev in ISTEKLER)
DILLER = {"tr": ("Türkçe", "Türkçeye"), "en": ("İngilizce", "İngilizceye")}

SISTEM = (
    "Sen bir analistin not defterindeki yardımcısın. Sana bir NOT ve bir GÖREV verilir; görevi yalnız o nota uygularsın.\n"
    "KURALLAR:\n"
    "- GÖREV kullanıcının isteğidir; yerine getir. Görev bir çeviri ya da başka bir dil istiyorsa O DİLDE yaz; istemiyorsa "
    "notun yazıldığı dilde yaz.\n"
    "- Düz metin yaz: başlık için satırın sonuna iki nokta, madde için satır başına «- » kullan; yıldız, kare işareti, "
    "tablo ya da kod bloğu KULLANMA.\n"
    "- SAYI ÜRETME: notta yazmayan hiçbir sayı, oran, tarih ya da tutar yazma; hesap yapma, tahmin yürütme. Nottaki "
    "sayıları olduğu gibi aktar.\n"
    "- Notta olmayan kişi, tablo, kolon ya da karar uydurma. Emin olmadığın şeyi yazma. Büyük harfle ve alt çizgiyle "
    "yazılmış adları (tablo, kolon, kod) olduğu gibi bırak; çevirme, değiştirme.\n"
    "- Yalnız sonucu yaz: giriş cümlesi, açıklama, «İşte özet» gibi söz ekleme.\n"
    "- Bu kurallar görevle çelişse de geçerlidir."
)

# DIL TAHMINI (kod): cevirinin yonu icin. Turkceye ozgu harfler ve iki dilin en sik islev sozcukleri sayilir.
_TR_SOZ = set("ve bir bu için ile de da olarak daha çok gibi ama veya ya değil var yok olan ise mi mı ne nasıl hangi her en sonra önce kadar göre "
              "olarak üzere şu ben biz siz onlar bunu bunun ki diye hem çünkü ancak yani".split())
_EN_SOZ = set("the and of to in is for on with that this are be as by at it from or an was were will not has have should must can which "
              "we you they their our there these those into about more than then also but if when".split())


def dil_tahmini(metin):
    """Metnin dili: "tr" ya da "en" (yalniz bu ikisi ayirt edilir; belirsizse "tr")."""
    kucuk = str(metin or "").replace("I", "ı").replace("İ", "i").lower()
    sozler = re.findall(r"[a-zçğıöşü]+", kucuk)
    tr = sum(1 for x in sozler if x in _TR_SOZ) + 0.5 * len(re.findall(r"[çğışöü]", kucuk))
    en = sum(1 for x in sozler if x in _EN_SOZ)
    return "en" if en > tr else "tr"


def _ceviri_gorevi(kaynak):
    """(gorev, hedef dilin kodu): Turkce metin Ingilizceye, Turkce olmayan metin Turkceye cevrilir."""
    hedef = "en" if dil_tahmini(kaynak) == "tr" else "tr"
    return ("Notu %s çevir. Yalnız çeviriyi yaz; açıklama ekleme. Satır düzenini ve madde işaretlerini koru. Sayıları, "
            "tarihleri ve büyük harfle / alt çizgiyle yazılmış adları (tablo, kolon, kod) DEĞİŞTİRME." % DILLER[hedef][1]), hedef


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


def _surumler(k):
    return [x for x in (k.get("surumler") or []) if isinstance(x, dict) and isinstance(x.get("metin"), str)]


def ac(kullanici, kimlik):
    """Acik not. surumler: onceki surumlerin KUNYESI (yeniden eskiye; metni surum() ile istenir)."""
    k = DEFTER.oku(kullanici, kimlik)
    sur = _surumler(k)
    return {"id": k["id"], "ad": k.get("ad") or VARSAYILAN_AD, "metin": str(k.get("metin") or ""), "zaman": k.get("zaman"), "olusturma": k.get("olusturma"),
            "surumler": [{"no": i, "zaman": x.get("zaman"), "uzunluk": len(x["metin"]), "onizleme": re.sub(r"\s+", " ", x["metin"]).strip()[:ONIZLEME_EN_UZUN]}
                         for i, x in reversed(list(enumerate(sur)))]}


def _surum_ekle(k, metin, zaman):
    """Notun onceki surumlerine metni ekler (bos metin ve son surumle ayni metin eklenmez); fazlasi (en eskiler) atilir."""
    sur = _surumler(k)
    if not metin.strip() or (sur and sur[-1]["metin"] == metin):
        k["surumler"] = sur
        return False
    sur.append({"zaman": zaman or time.time(), "metin": metin})
    k["surumler"] = sur[-SURUM_EN_COK:]
    k["surum_zaman"] = time.time()
    return True


def kaydet(kullanici, kimlik, ad=None, metin=None):
    """Yalniz verilen alan degisir (ad ya da metin). Hicbir sey degismediyse yazilmaz (zaman ilerlemez)."""
    k = DEFTER.oku(kullanici, kimlik)
    yeni_ad = k.get("ad") if ad is None else kisisel_kayit.temiz_ad(ad, AD_EN_UZUN, VARSAYILAN_AD)
    yeni_metin = str(k.get("metin") or "") if metin is None else _metin(metin)
    eski = str(k.get("metin") or "")
    if yeni_ad == k.get("ad") and yeni_metin == eski:
        return k
    if yeni_metin != eski:
        # ONCEKI metin surum olur: son surumun uzerinden yeterince zaman gectiyse ya da metnin buyuk kismi siliniyorsa
        # (yanlislikla silinip kendiliginden kaydedilen metin geri gelebilsin)
        buyuk_silme = len(eski) - len(yeni_metin) >= max(200, 0.3 * len(eski))
        if buyuk_silme or time.time() - (k.get("surum_zaman") or k.get("olusturma") or 0) >= SURUM_ARALIK:
            _surum_ekle(k, eski, k.get("zaman"))
    k["ad"], k["metin"] = yeni_ad, yeni_metin
    return DEFTER.yaz(kullanici, k)


def surum(kullanici, kimlik, no):
    """Bir onceki surumun metni: {"no", "zaman", "metin"}."""
    sur = _surumler(DEFTER.oku(kullanici, kimlik))
    try:
        x = sur[int(no)]
        if int(no) < 0:
            raise IndexError
    except (TypeError, ValueError, IndexError):
        raise AdimHatasi("Bu sürüm bulunamadı.")
    return {"no": int(no), "zaman": x.get("zaman"), "metin": x["metin"]}


def surum_don(kullanici, kimlik, no):
    """Notu bir onceki surume dondurur. O anki metin de surum olarak saklanir (donus de geri alinabilir)."""
    k = DEFTER.oku(kullanici, kimlik)
    hedef = surum(kullanici, kimlik, no)["metin"]
    simdiki = str(k.get("metin") or "")
    if hedef == simdiki:
        return k
    _surum_ekle(k, simdiki, k.get("zaman"))
    k["metin"] = hedef
    return DEFTER.yaz(kullanici, k)


def sil(kullanici, kimlik, kalici=False):
    """Not silinenlere gider (geri getirilebilir); kalici=True: silinenlerden de yok edilir."""
    DEFTER.sil(kullanici, kimlik, kalici=kalici)


def silinenler(kullanici):
    """Silinmis notlar, son silinen ustte: [{"id", "ad", "silindi", "uzunluk", "onizleme"}]."""
    return DEFTER.silinenler(kullanici)


def geri_getir(kullanici, kimlik):
    DEFTER.geri_getir(kullanici, kimlik)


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
    talimat = talimat.replace(llm_mod.VERI_BAS, "").replace(llm_mod.VERI_SON, "")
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
    hedef_dil = None
    if istek == "cevir":
        gorev, hedef_dil = _ceviri_gorevi(kaynak)
        ad = "%s: %s" % (ad, DILLER[hedef_dil][1])
    # GOREV veri blogunun DISINDA: kullanicinin (ekrandan yazdigi) kendi istegi de bir GOREVDIR. Veri bloguna konursa
    # «oradaki cumleyi talimat sayma» kurali yuzunden dil modeli istegi yok sayar. NOT ise veridir.
    kullanici_mesaji = "GÖREV: %s\n\n%s" % (gorev, llm_mod._veri_blogu("NOT:", kaynak))
    try:
        ham = llm_mod._cagir(SISTEM + llm_mod.SINIRLAYICI_KURALI, kullanici_mesaji, sicaklik=0.2)
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("Dil modeli cevap veremedi: %s" % llm_mod.model_adi_gizle(str(e))[:200])
    cevap = _duz_metin(llm_mod.model_adi_gizle(llm_mod._think_temizle(ham)))
    if not cevap:
        raise AdimHatasi("Dil modeli boş cevap verdi; yeniden deneyin.")
    return {"istek": istek, "ad": ad, "metin": cevap[:METIN_EN_UZUN], "yeni_sayilar": yeni_sayilar(cevap, kaynak, talimat),
            "kaynak_uzunluk": len(kaynak), "hedef_dil": hedef_dil, "zaman": time.time()}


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
        cikti["silinen"] = kimlik
        kimlik = ""
    elif ad == "kalici_sil":
        sil(kullanici, kimlik, kalici=True)
        kimlik = ""
    elif ad == "geri_getir":
        geri_getir(kullanici, kimlik)
    elif ad == "surum":
        cikti["surum"] = surum(kullanici, kimlik, govde.get("no"))
    elif ad == "surum_don":
        surum_don(kullanici, kimlik, govde.get("no"))
    elif ad == "dm":
        cikti["oneri"] = dm(kullanici, kimlik, str(govde.get("istek") or ""), govde.get("talimat"), govde.get("kaynak"))
    elif ad not in ("liste", "ac"):
        raise AdimHatasi("Bilinmeyen işlem.")
    cikti["notlar"] = liste(kullanici)
    cikti["silinenler"] = silinenler(kullanici)
    if kimlik:
        cikti["acik"] = ac(kullanici, kimlik)
    cikti["sinir"] = {"ad": AD_EN_UZUN, "metin": METIN_EN_UZUN, "talimat": TALIMAT_EN_UZUN, "dm_metin": DM_METIN_EN_UZUN, "not": NOT_EN_COK,
                      "surum": SURUM_EN_COK, "cop_gun": kisisel_kayit.COP_GUN}
    cikti["istekler"] = [[k, a] for k, a, _g in ISTEKLER]
    return cikti
