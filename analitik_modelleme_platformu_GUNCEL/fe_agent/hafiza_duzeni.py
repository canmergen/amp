# -*- coding: utf-8 -*-
"""fe_agent/hafiza_duzeni.py - AMP_KAYITLAR KLASORUNUN DUZENI (hangi dosya nerede durur, adi nedir).

NEDEN
  Platformun modulleri klasore kendi «mantiksal» yoluyla yazar (or. "/KONTROL_GECMISI.json", "/v7/calisma.json").
  Bu yollar zamanla birikti: kokte ne oldugu anlasilmayan dosyalar, alt cizgiyle baslayan klasorler, ozet (hash)
  adli dosyalar. Bu dosya o yollari TEK YERDE, bilmeyen birinin de okuyabilecegi bir klasor agacina cevirir:

      modulun yazdigi (mantiksal) yol  --fiziksel()-->  klasorde gercekten durdugu yol
      klasorde duran yol               --mantiksal()->  modulun bekledigi yol (dosya listelerken)

  Moduller DEGISMEZ: yine kendi yollarini kullanir; ceviri akis_durum.KorunanKlasor icinde yapilir (Duzen sinifi).
  Duzeni degistirmek icin yalniz buradaki KURALLAR degisir.

KLASOR AGACI (AMP_KAYITLAR)
  OKU_BENI.md                      klasorun icindekileri anlatan yazi (bu dosyadan uretilir)
  calismalar/                      her calisma kendi klasorunde: calisma_<numara>__<olusturma tarihi>
  ortak_bilgiler/                  butun calismalarin paylastigi bilgiler (kisaltmalar, kontrol gecmisi, tarifler)
  kaynak_tablolar/<TABLO>/         tablonun aciklamalari, rolleri ve kolon ozeti (calismalardan bagimsiz)
  gosterge_paneli/                 panolar ve tablolarin panolar icin yapilmis hesaplari
  sistem/                          platformun kendi isleyisi icin tuttugu dosyalar (elle degistirilmez)

CALISMA KLASORUNUN ADI
  Moduller calismayi numarasiyla bilir ("v7"). Klasorde adi calisma_07__2026-12-11 olur (numara + olusturma tarihi:
  silinen numara yeniden kullanilsa da hangi calisma oldugu belli olur). Ad klasorun KENDISINDEN okunur
  (calisma_klasoru): once bellekteki eslesme, yoksa klasorun dosya listesi; klasor henuz yoksa calisma listesindeki
  olusturma tarihiyle (o da yoksa bugunun tarihiyle) kurulur.

KURAL YAZIMI
  (mantiksal kalip, fiziksel kalip). Kalipta «{ad}» bir parcayi tutar; parcanin neye uyacagi PARCA sozlugunde yazar
  (yazmiyorsa: egik cizgi icermeyen bir ad). «{kalan}» alt klasorleriyle birlikte yolun geri kalanidir. «{v}» calisma
  numarasi, «{c}» calismanin klasordeki adidir. Kurallar SIRAYLA denenir; ilk uyan gecerlidir. Hicbirine uymayan yol
  OLDUGU GIBI kalir.

ESKI KLASORDEN AKTARIM (aktar / hazirla)
  Eski klasor (PROJE_HAFIZASI) YALNIZ OKUNUR; hicbir dosyasi silinmez ya da degistirilmez. Yeni klasor ilk kez
  kullanildiginda ise yarayan dosyalar yeni adlariyla kopyalanir; artik kullanilmayanlar kopyalanmaz (ATLANANLAR).
  Aktarim bitince sistem/klasor_duzeni.json yazilir (ne aktarildi, ne atlandi); bu dosya varken aktarim yinelenmez.
"""
import datetime
import hashlib
import json
import re
import threading
import time
import unicodedata

SURUM = 1
YENI_AD = "AMP_KAYITLAR"
ESKI_AD = "PROJE_HAFIZASI"
ISARET = "/sistem/klasor_duzeni.json"       # aktarimin yapildigini soyleyen dosya
OKU_BENI = "/OKU_BENI.md"
CALISMA_LISTESI = "/calismalar/calisma_listesi.json"
SUNUCU_ON_EK = "sql:"                       # sunucu_tablo.ON_EK ile ayni: "sql:<baglanti>:<SEMA>.<TABLO>"

_AD = r"[^/]+"
PARCA = {"kalan": r".+", "v": r"v\d{1,6}", "c": r"calisma_\d{1,7}__\d{4}-\d{2}-\d{2}", "uzanti": r"[A-Za-z0-9]+"}
_C = "/calismalar/{c}"

KURALLAR = [
    # --- CALISMA KLASORU -----------------------------------------------------------------------------------------
    ("/{v}/calisma.json", _C + "/calisma_durumu.json"),                 # calismanin butun durumu (adimlar, secimler)
    ("/{v}/ozet.json", _C + "/calisma_ozeti.json"),                     # «Çalışmalarım» listesindeki kisa ozet
    ("/{v}/kaynak_sayfa.json", _C + "/kaynak_tablolar/sayfa_taslagi.json"),
    ("/{v}/profil.json", _C + "/veri_profili/veri_profili.json"),
    ("/{v}/sozluk_calisma.{uzanti}", _C + "/sozluk/calisma_sozlugu.{uzanti}"),
    ("/{v}/AMP_SOZLUK.{uzanti}", _C + "/sozluk/onayli_sozluk.{uzanti}"),
    ("/{v}/BIRLESIK_SOZLUK.{uzanti}", _C + "/sozluk/birlesik_sozluk.{uzanti}"),
    ("/{v}/sozluk_degisiklik.{uzanti}", _C + "/sozluk/degisiklik_kaydi.{uzanti}"),
    ("/{v}/TANIM_HAFIZASI.json", _C + "/sozluk/onayli_tanimlar.json"),
    ("/{v}/ONERI_ONBELLEGI.{uzanti}", _C + "/sozluk/tanim_onerileri_onbellegi.{uzanti}"),
    ("/{v}/ACIKLAMA_DUZENLEME.json", _C + "/sozluk/aciklama_duzenleme_durumu.json"),
    ("/{v}/KISALTMA_OKUMA.json", _C + "/sozluk/kisaltma_okuma_sonuclari.json"),
    ("/{v}/sfa_aralik.json", _C + "/tek_degisken_analizi/aralik_onerileri.json"),
    ("/{v}/sfa_kararlar.json", _C + "/tek_degisken_analizi/kararlar.json"),
    ("/{v}/geleneksel_kolonlar.json", _C + "/kural_tabanli_degisken_uretimi/kolon_olcumleri.json"),
    ("/{v}/olcum_ara_kayit.json", _C + "/kural_tabanli_degisken_uretimi/olcum_ara_kaydi.json"),
    ("/{v}/geleneksel_sohbet_hafizasi.json", _C + "/kural_tabanli_degisken_uretimi/sohbet_gecmisi.json"),
    ("/{v}/degisken_istatistik.json", _C + "/degisken_defteri/degisken_istatistikleri.json"),
    # ciktilar: insanin acip bakacagi dosyalar (platform bunlari okumaz)
    ("/{v}/degisken_defteri.json", _C + "/ciktilar/degisken_defteri.json"),
    ("/{v}/uretim_kodu.py", _C + "/ciktilar/uretim_kodu.py"),
    ("/{v}/ONERILEN_SOZLUK.xlsx", _C + "/ciktilar/onerilen_sozluk.xlsx"),
    ("/{v}/profil.parquet", _C + "/ciktilar/veri_profili_tablosu.parquet"),
    ("/{v}/sfa.parquet", _C + "/ciktilar/tek_degisken_analizi_tablosu.parquet"),
    ("/{v}/psi.parquet", _C + "/ciktilar/stabilite_tablosu.parquet"),
    ("/{v}/{kalan}", _C + "/{kalan}"),
    ("/{v}/", _C + "/"),
    ("/{v}", _C),
    # --- ORTAK BILGILER ------------------------------------------------------------------------------------------
    ("/CALISMALAR.json", CALISMA_LISTESI),                              # hangi calisma kimin, ne zaman acildi
    ("/VERI_SETI_GECMISI.json", "/ortak_bilgiler/veri_seti_gecmisi/son_secimler.json"),
    ("/VERI_SETI_SAHIPLERI.json", "/ortak_bilgiler/veri_seti_gecmisi/veri_seti_sahipleri.json"),
    ("/KONTROL_GECMISI.json", "/ortak_bilgiler/kontrol_gecmisi/onayli_kontrol_sonuclari.json"),
    ("/KISALTMA_HAFIZASI.{uzanti}", "/ortak_bilgiler/kisaltma_sozlugu/onayli_kisaltmalar.{uzanti}"),
    ("/KISALTMA_OGRENILEN.json", "/ortak_bilgiler/kisaltma_sozlugu/ogrenilen_kisaltmalar.json"),
    # --- SISTEM --------------------------------------------------------------------------------------------------
    ("/_sunucu_tablo_listesi.json", "/sistem/sunucu_tablo_listesi/tablo_listesi.json"),
    ("/_isler/{ad}", "/sistem/is_kilitleri/{ad}"),
    ("/senaryo_{ad}", "/sistem/senaryo_aktarimi/senaryo_{ad}"),
    ("/{ad}.parquet", "/sistem/veri_setine_yazilamayan_tablolar/{ad}.parquet"),   # veri setine yazilamayan tablonun yedegi
    ("/{ad}.csv", "/sistem/veri_setine_yazilamayan_tablolar/{ad}.csv"),
    # --- ESKI BICIM CALISMALAR (numarali calismalardan onceki kayitlar; acilabilsinler diye tasinir) -------------
    ("/oturum_{ad}", "/calismalar/eski_bicim_calismalar/oturum_{ad}"),
    ("/AMP/{kalan}", "/calismalar/eski_bicim_calismalar/calisma_dosyalari/{kalan}"),
]

# Eski klasorden yeni klasore AKTARILMAYAN dosyalar: (kalip, neden). Hicbiri platform tarafindan okunmuyor.
ATLANANLAR = [
    (r"^/uretim_kodu\.py$", "butun calismalarin ustune yazdigi tek dosyaydi; artik her calisma kendi ciktilar klasorune yazar"),
    (r"^/v\d{1,6}/baz_tarif\.json$", "tarif zaten ortak_bilgiler/baz_tablo_tarifleri altinda duruyor (ayni bilginin kopyasi)"),
    (r"^/DONEM_BILGISI\.json$", "eski bicim; icerigi calisma durumuna tasinmisti"),
    (r"^/ONERI_ONBELLEGI\.[A-Za-z0-9]+$", "eski bicim onbellek; her calisma kendi onbellegini tutuyor"),
    (r"^/KONTROL_GECMISI/", "eski bicim; icerigi tek dosyada (onayli_kontrol_sonuclari.json) birlesmisti"),
    (r"^/_isler/", "gecici is kilidi; yeni klasorde yeniden olusur"),
    (r"^/senaryo_", "gecici senaryo aktarim dosyasi; yeni klasorde yeniden olusur"),
    (r"^/_kaynak_tablo_hafizasi/[a-f0-9]+_kup_zaman\.json$", "hesap zamani artik hesap_bilgisi.json icinde"),
    (r"^/(?!KISALTMA_HAFIZASI\.)[^/]+\.(parquet|csv)$", "veri setine yazilamadigi icin birakilmis eski tablo yedegi; hicbir yerde okunmuyor"),
]

OKU_BENI_METNI = u"""# AMP_KAYITLAR

Analitik Modelleme Platformu'nun tuttuğu bütün kayıtlar bu klasördedir. Dosyaları platform yazar ve okur;
elle değiştirmeyin. Bu yazı klasörün düzenini anlatır.

## calismalar/
Her çalışma kendi klasöründedir: `calisma_<numara>__<oluşturma tarihi>` (ekranda «Çalışmalarım» listesindeki numara).
`calisma_listesi.json` hangi çalışmanın kime ait olduğunu ve ne zaman açıldığını tutar.

Bir çalışma klasörünün içi:
- `calisma_durumu.json`: çalışmanın bütün durumu (hangi adımdasınız, seçimleriniz, sonuçlar).
- `calisma_ozeti.json`: «Çalışmalarım» listesinde görünen kısa özet.
- `kaynak_tablolar/`: Kaynak Tablolar sayfasının taslağı ve tablo başına kolonların değer dağılımları.
- `sozluk/`: çalışmanın veri sözlüğü (çalışma kopyası, onaylı sözlük, birleşik sözlük, onaylı tanımlar, değişiklik kaydı).
- `veri_profili/`: veri setinin kolon profili.
- `tek_degisken_analizi/`: aralık önerileri ve kolon başına verdiğiniz kararlar.
- `kural_tabanli_degisken_uretimi/`: kolon ölçümleri, yarıda kalan ölçümün ara kaydı, sohbet geçmişi.
- `degisken_defteri/`: üretilen değişkenlerin istatistikleri.
- `ciktilar/`: açıp bakabileceğiniz dosyalar (üretim kodu, değişken defteri, önerilen sözlük). Platform bunları okumaz.

`eski_bicim_calismalar/`: numaralı çalışmalardan önceki kayıt biçimiyle tutulmuş çalışmalar.

## ortak_bilgiler/
Bütün çalışmaların paylaştığı bilgiler.
- `kisaltma_sozlugu/`: onaylanmış ve platformun öğrendiği kısaltmalar.
- `kontrol_gecmisi/`: daha önce onaylanmış kontrol sonuçları (aynı kontrol yeniden sorulmasın diye).
- `veri_seti_gecmisi/`: son seçilen veri setleri ve veri setlerinin sahipleri.
- `baz_tablo_tarifleri/`: saklanan baz tablo tarifleri (her tarif kendi adıyla) ve `tarif_listesi.json`.
- `asistan_gorselleri.json`: asistan sohbetindeki yuvarlak görsellerin ayarı (yönetici kaydettiyse; yoksa varsayılan geçerlidir).

## kaynak_tablolar/
Tablo başına bir klasör (klasörün adı tablonun adıdır). Çalışmalardan bağımsızdır: aynı tablo başka çalışmaya
eklendiğinde buradaki bilgi kullanılır.
- `aciklamalar_ve_roller.json`: tablo ve kolon açıklamaları, kolon rolleri, notlar.
- `kolon_ozeti.json`: tablonun tamamından hesaplanmış kolon özeti.

## gosterge_paneli/
- `panolar/`: her pano kendi adıyla bir dosya; `pano_listesi.json` panoların listesi.
- `tablolar/<TABLO>/`: tablonun panolar için yapılmış hesabı.
  - `hesap_bilgisi.json`: hesabın kapsamı (tam veri / örneklem), zamanı, süresi, kullanılan kolonlar.
  - `donem_segment_gruplari.json`: hesabın bölündüğü dönem ve segment grupları, grup başına satır sayısı.
  - `kolon_sayimlari.json`: kolon başına sayımlar.
  - `kolon_ciftleri.json`: iki kolonun birlikte sayımları.
  - `korelasyon.json`: sayısal kolonların korelasyon toplamları.
  - `kolon_karsilastirmalari.json`: iki kolonun eşit / farklı satır sayımları.

## kisisel_kayitlar/
Kullanıcı başına bir klasör (klasörün adı kullanıcının adıdır). Çalışmalardan bağımsızdır; yalnız o kullanıcıya görünür.
- `notlar/`: «Notlar» sayfasındaki notlar; her not kendi adıyla bir dosya, `not_listesi.json` notların listesi.
- `tasarim_tahtalari/`: «Tasarım Tahtası» sayfasındaki tahtalar; her tahta kendi adıyla bir dosya, `tasarim_listesi.json` listesi.
  Tahtalara eklenen resimler `tasarim_tahtalari/gorseller/<tahta kimliği>/` altındadır.
- `tercihler.json`: kullanıcının kendi seçimleri (asistan sohbetinde kullandığı görsel).

## sistem/
Platformun kendi işleyişi için tuttuğu dosyalar.
- `klasor_duzeni.json`: eski klasörden (PROJE_HAFIZASI) hangi dosyaların aktarıldığı, hangilerinin neden aktarılmadığı.
- `is_kilitleri/`: aynı işin iki kez başlamasını önleyen kilitler.
- `sunucu_tablo_listesi/`: veritabanı tablolarının listesi (önbellek).
- `senaryo_aktarimi/`: Dataiku senaryolarıyla alışveriş dosyaları.
- `veri_setine_yazilamayan_tablolar/`: bir tablo veri setine yazılamadığında bırakılan yedek.
"""


class DuzenHatasi(RuntimeError):
    """Kayit klasoru kullanilamiyor (yok, acilamadi, aktarim bitmedi). Metni EKRANDA gosterilir: hangi asamada ne
    oldugunu soyler."""


def hata_ozeti(e):
    """Hatanin kisa ozeti: turu, metni ve olustugu yer (dosya:satir). Ekranda gosterilecek kadar kisa."""
    import os
    import traceback
    yer = ""
    try:
        son = traceback.extract_tb(e.__traceback__)[-1]
        yer = " [%s:%s]" % (os.path.basename(son.filename), son.lineno)
    except Exception:           # pylint: disable=broad-except
        pass
    return "%s: %s%s" % (type(e).__name__, str(e)[:300], yer)


# ===========================================================================
# KURALLAR: mantiksal <-> fiziksel
# ===========================================================================
def _derle(kalip):
    parca, son = [], 0
    for m in re.finditer(r"\{([a-z_0-9]+)\}", kalip):
        parca.append(re.escape(kalip[son:m.start()]))
        parca.append("(?P<%s>%s)" % (m.group(1), PARCA.get(m.group(1), _AD)))
        son = m.end()
    parca.append(re.escape(kalip[son:]))
    return re.compile("^" + "".join(parca) + "$")


_DERLENMIS = None


def _kurallar():
    global _DERLENMIS           # pylint: disable=global-statement
    if _DERLENMIS is None:
        _DERLENMIS = [(_derle(a), b, _derle(b), a) for a, b in KURALLAR]
    return _DERLENMIS


def _duz(yol):
    yol = str(yol or "")
    return yol if yol.startswith("/") else "/" + yol


def calisma_adi(no, tarih):
    """Calismanin klasordeki adi: calisma_07__2026-12-11."""
    return "calisma_%02d__%s" % (int(str(no).lstrip("v")), tarih)


_C_KALIP = re.compile(r"^calisma_0*(\d{1,6})__(\d{4}-\d{2}-\d{2})$")


def calisma_no(ad):
    """Klasor adindan calisma numarasi ("v7"); calisma klasoru degilse None."""
    m = _C_KALIP.match(str(ad or ""))
    return "v%d" % int(m.group(1)) if m else None


def _cozucu_yok(v):
    raise DuzenHatasi("%s çalışmasının klasör adı bilinmiyor." % v)


def fiziksel(yol, cozucu=None):
    """Modulun yazdigi yolun klasorde durdugu yer. cozucu(v): calismanin klasordeki adi."""
    yol = _duz(yol)
    for ifade, hedef, _ters, _kaynak in _kurallar():
        m = ifade.match(yol)
        if m:
            d = m.groupdict()
            if "v" in d:
                d["c"] = (cozucu or _cozucu_yok)(d["v"])
            return hedef.format(**d)
    return yol


def mantiksal(yol):
    """Klasorde duran yolun modullerin bekledigi karsiligi (kurallarda yoksa oldugu gibi)."""
    yol = _duz(yol)
    for _ifade, _hedef, ters, kaynak in _kurallar():
        m = ters.match(yol)
        if m:
            d = m.groupdict()
            if "c" in d:
                d["v"] = calisma_no(d["c"])
            return kaynak.format(**d)
    return yol


# ===========================================================================
# OKUNUR ADLAR (tablo, pano, tarif)
# ===========================================================================
_TR = {ord(a): b for a, b in zip(u"çğıöşüÇĞİÖŞÜ", u"cgiosuCGIOSU")}


def sade_ad(metin, en_uzun=80):
    """Klasor / dosya adi olabilecek sade ad: harf, rakam, nokta, tire, alt cizgi; alt cizgiyle baslamaz."""
    s = unicodedata.normalize("NFKD", (u"%s" % (metin if metin is not None else "")).translate(_TR))
    s = s.encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"_+", "_", re.sub(r"[^A-Za-z0-9.\-]+", "_", s)).strip("_.-")
    return s[:en_uzun].rstrip("_.-") or "adsiz"


def guvenli_ad(gorunen, anahtar=None):
    """Okunur ad; sadelestirme adi degistirdiyse (iki ayri ad ayni klasore dusmesin diye) kisa bir ek alir."""
    anahtar = u"%s" % (gorunen if anahtar is None else anahtar)
    s = sade_ad(gorunen)
    return s if s == anahtar else "%s__%s" % (s, hashlib.sha1(anahtar.encode("utf-8")).hexdigest()[:6])


def tablo_gorunen(tablo):
    """Tablonun ekranda gorunen adi (sunucu tablosunda SEMA.TABLO)."""
    s = u"%s" % tablo
    return s[len(SUNUCU_ON_EK):].rpartition(":")[2] if s.startswith(SUNUCU_ON_EK) else s


TABLO_ACIKLAMA = "aciklamalar_ve_roller.json"
TABLO_OZET = "kolon_ozeti.json"


def tablo_dosyasi(anahtar, dosya):
    """Tablonun calismalardan bagimsiz kaydi: /kaynak_tablolar/<TABLO>/<dosya>."""
    return "/kaynak_tablolar/%s/%s" % (guvenli_ad(anahtar), dosya)


def dagilim_yolu(klasor, tablo):
    """Calismanin icinde tablonun deger dagilimlari: /<calisma>/kaynak_tablolar/<TABLO>/deger_dagilimlari.json."""
    return "/%s/kaynak_tablolar/%s/deger_dagilimlari.json" % (str(klasor).strip("/"), guvenli_ad(tablo_gorunen(tablo), tablo))


PANO_KLASORU = "/gosterge_paneli/panolar"
PANO_DIZINI = "pano_listesi.json"
TARIF_KLASORU = "/ortak_bilgiler/baz_tablo_tarifleri"
TARIF_DIZINI = "tarif_listesi.json"
# KISISEL KAYITLAR (fe_agent/kisisel_kayit.py): kullanicinin notlari ve tasarim tahtalari. Calismadan bagimsizdir;
# her kullanicinin kendi klasoru vardir: /kisisel_kayitlar/<kullanici>/notlar/<NOT ADI>.json ve not_listesi.json.
KISISEL_KLASOR = "/kisisel_kayitlar"
NOT_BOLUMU, NOT_DIZINI = "notlar", "not_listesi.json"
TASARIM_BOLUMU, TASARIM_DIZINI = "tasarim_tahtalari", "tasarim_listesi.json"


def kisisel_klasor(kullanici, bolum):
    """Kullanicinin kisisel kayit klasoru: /kisisel_kayitlar/<kullanici>/<bolum>."""
    return "%s/%s/%s" % (KISISEL_KLASOR, kullanici, bolum)


def dizin_dosyasi(dizin, kimlik, ad, ayrilan=()):
    """Listesi (dizini) olan klasorde bu kaydin dosya adi: kaydin ADI. Ad degismediyse (ya da yalniz buyuk / kucuk
    harfi degistiyse) eski dosya adi korunur; ayni ada sahip baska kayit varsa sonuna _2, _3 eklenir.
    dizin: [{"id", "dosya"}]."""
    taban = sade_ad(ad)
    kullanilan = {str(x.get("dosya")).lower() for x in dizin if x.get("id") != kimlik and x.get("dosya")}
    kullanilan |= {str(a).lower() for a in ayrilan}
    mevcut = next((x.get("dosya") for x in dizin if x.get("id") == kimlik and x.get("dosya")), None)
    if mevcut and re.match(r"^%s(_\d+)?\.json$" % re.escape(taban), mevcut, re.I) and mevcut.lower() not in kullanilan:
        return mevcut
    aday, n = taban + ".json", 1
    while aday.lower() in kullanilan:
        n += 1
        aday = "%s_%d.json" % (taban, n)
    return aday


# ===========================================================================
# GOSTERGE PANELI: tablonun hesabi (kup) ayri dosyalarda
# ===========================================================================
KUP_HESAP = "hesap_bilgisi"
# (kupteki anahtar, dosya adi, bos degeri). hesap_bilgisi.json KUCUK kalir: pano her istekte yalniz onu okur.
KUP_BOLUM = (("gruplar", "donem_segment_gruplari", []), ("kolon", "kolon_sayimlari", {}), ("cift", "kolon_ciftleri", {}),
             ("kor", "korelasyon", {}), ("esit", "kolon_karsilastirmalari", {}))


def kup_dosyasi(anahtar, dosya):
    return "/gosterge_paneli/tablolar/%s/%s.json" % (guvenli_ad(anahtar), dosya)


def kup_parcala(kup):
    """Kupu dosyalarina boler: [(dosya, icerik)]; hesap bilgisi EN SONDA (o yazilinca hesap gecerli sayilir).
    Her bolum hesabin zamanini tasir: yarim yazilmis bir hesap okunurken fark edilir."""
    bolum = {a for a, _d, _b in KUP_BOLUM}
    parcalar = [(d, {"zaman": kup.get("zaman"), a: kup.get(a) or type(b)()}) for a, d, b in KUP_BOLUM]
    return parcalar + [(KUP_HESAP, {k: v for k, v in kup.items() if k not in bolum})]


def kup_birlestir(hesap, bolum_oku):
    """hesap_bilgisi + bolumler -> kup. bolum_oku(dosya): bolumun icerigi. Bolum eksikse ya da baska bir hesaba
    aitse None."""
    if not isinstance(hesap, dict) or not hesap.get("zaman"):
        return None
    kup = dict(hesap)
    for a, d, b in KUP_BOLUM:
        p = bolum_oku(d)
        if not isinstance(p, dict) or p.get("zaman") != hesap["zaman"]:
            return None
        kup[a] = p.get(a) or type(b)()
    return kup


# ===========================================================================
# CALISMANIN KLASORDEKI ADI
# ===========================================================================
_C_KILIT = threading.Lock()
_C_BELLEK = {}                  # "v7" -> [klasor adi, okundugu zaman, klasorde var mi]
C_SURE_VAR, C_SURE_YOK = 600.0, 20.0


def _calisma_klasorleri(yollar):
    """Dosya listesinden {"v7": klasor adi}. Ayni numarayla iki klasor varsa tarihi YENI olan gecerlidir."""
    bulunan = {}
    for y in yollar or []:
        p = _duz(y).split("/")
        if len(p) > 3 and p[1] == "calismalar":
            v = calisma_no(p[2])
            if v and p[2] > bulunan.get(v, ""):
                bulunan[v] = p[2]
    return bulunan


def taze_liste(klasor, *a, **k):
    """Klasorun dosya listesi, HER SEFERINDE depodan. dataiku.Folder listeyi nesnenin icinde saklar (partition_infos):
    ayni nesneyle ikinci kez sorulunca ilk liste doner; yazma / silme sonrasi bayat kalir."""
    try:
        if isinstance(getattr(klasor, "partition_infos", None), dict):
            klasor.partition_infos.clear()
    except Exception:           # pylint: disable=broad-except
        pass
    return klasor.list_paths_in_partition(*a, **k)


def yer_ozeti(e, en_cok=4):
    """Hatanin TURU ve platform kodunda gectigi yerler (dosya:satir islev). Hata metni ve iz ICERMEZ (yol, baglanti
    bilgisi tasiyabilir); ekranda gosterilebilir."""
    import os
    import traceback
    try:
        adimlar = []
        for f in traceback.extract_tb(e.__traceback__):
            dosya = "backend" if f.filename == "<string>" or f.filename.endswith("backend.py") else os.path.basename(f.filename)
            if dosya == "backend" or "fe_agent" in f.filename.replace("\\", "/"):
                adimlar.append("%s:%s %s" % (dosya, f.lineno, f.name))
        return "%s @ %s" % (type(e).__name__, " > ".join(adimlar[-en_cok:]) or "?")
    except Exception:           # pylint: disable=broad-except
        return type(e).__name__


def _json_oku(klasor, yol):
    try:
        with klasor.get_download_stream(yol) as s:
            return json.loads(s.read().decode("utf-8"))
    except Exception:           # pylint: disable=broad-except
        return None


def _tarih(metin):
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", str(metin or ""))
    return m.group(1) if m else None


def calisma_klasoru(klasor, v):
    """Calismanin (v7) klasordeki adi. klasor: HAM klasor (ceviri yapmayan)."""
    simdi = time.time()
    with _C_KILIT:
        k = _C_BELLEK.get(v)
        if k and simdi - k[1] < (C_SURE_VAR if k[2] else C_SURE_YOK):
            return k[0]
    try:
        bulunan = _calisma_klasorleri(taze_liste(klasor))
    except Exception:           # pylint: disable=broad-except
        if k:
            return k[0]         # liste alinamadi: bilinen ad
        raise
    with _C_KILIT:
        for vv, ad in bulunan.items():
            _C_BELLEK[vv] = [ad, simdi, True]
        if v in bulunan:
            return bulunan[v]
    kayit = _json_oku(klasor, CALISMA_LISTESI)
    tarih = _tarih(((kayit or {}).get(v) or {}).get("olusturma")) if isinstance(kayit, dict) else None
    ad = calisma_adi(v, tarih or datetime.date.today().isoformat())
    with _C_KILIT:
        _C_BELLEK[v] = [ad, simdi, False]
    return ad


def _calisma_isaretle(yol, var):
    """Calisma klasorune yazildi (var=True) ya da klasor silindi (var=False): bellekteki eslesme guncellenir."""
    m = re.match(r"^/(v\d{1,6})(/.*)?$", yol)
    if not m:
        return
    with _C_KILIT:
        if var:
            if m.group(1) in _C_BELLEK:
                _C_BELLEK[m.group(1)][2] = True
        elif m.group(2) in (None, "", "/"):
            _C_BELLEK.pop(m.group(1), None)


# ===========================================================================
# DUZEN: ham klasorun ustunde yol cevirisi
# ===========================================================================
class Duzen(object):
    """Ham klasorun (dataiku.Folder) ustunde mantiksal yol -> fiziksel yol cevirisi. Mantiksal ya da fiziksel yol
    verilebilir (ikisi de dogru yere gider)."""

    def __init__(self, klasor):
        self.klasor = klasor

    def mantiksal(self, yol):
        return mantiksal(yol)

    def fiziksel(self, yol):
        return fiziksel(mantiksal(yol), lambda v: calisma_klasoru(self.klasor, v))

    def oku(self, yol):
        return self.klasor.get_download_stream(self.fiziksel(yol))

    def yaz(self, yol, veri, islev="upload_stream"):
        m = mantiksal(yol)
        sonuc = getattr(self.klasor, islev)(self.fiziksel(m), veri)
        _calisma_isaretle(m, True)
        return sonuc

    def sil(self, yol):
        m = mantiksal(yol)
        try:
            return self.klasor.delete_path(self.fiziksel(m))
        finally:
            _calisma_isaretle(m, False)

    def _cevir(self, d):
        if not isinstance(d, dict):
            return d
        d = dict(d)
        for a in ("fullPath", "path"):
            if isinstance(d.get(a), str) and d[a]:
                d[a] = mantiksal(d[a])
        if isinstance(d.get("children"), list):
            d["children"] = [self._cevir(c) for c in d["children"]]
        return d

    def ayrinti(self, yol):
        """get_path_details. Kokte calisma klasorleri numaralariyla (v7) da gorunur: bos calisma klasorunu arayan
        kod onlari kokun cocuklari arasinda bekler."""
        m = mantiksal(yol)
        d = self._cevir(self.klasor.get_path_details(self.fiziksel(m)))
        if m == "/" and isinstance(d, dict):
            try:
                alt = self.klasor.get_path_details("/calismalar") or {}
            except Exception:       # pylint: disable=broad-except
                alt = {}
            ek = []
            for c in alt.get("children") or []:
                v = calisma_no(str((c or {}).get("name") or (c or {}).get("fullPath") or "").strip("/").split("/")[-1])
                if v and c.get("directory"):
                    ek.append(dict(self._cevir(c), name=v, fullPath="/" + v))
            d["children"] = list(d.get("children") or []) + ek
        return d

    def liste(self, *a, **k):
        gorulen, cikti = set(), []
        for y in taze_liste(self.klasor, *a, **k) or []:
            m = mantiksal(y)
            if m not in gorulen:
                gorulen.add(m)
                cikti.append(m)
        return cikti


class DuzenliKlasor(object):
    """dataiku.Folder gibi kullanilan, yollari duzenli yerlerine ceviren klasor (yalniz ceviri; akis_durum'daki
    KorunanKlasor buna silinen calisma korumasini ekler)."""

    def __init__(self, klasor):
        self._klasor = klasor
        self._duzen = Duzen(klasor)

    def __getattr__(self, ad):
        return getattr(self._klasor, ad)

    def upload_stream(self, yol, veri):
        return self._duzen.yaz(yol, veri, "upload_stream")

    def upload_data(self, yol, veri):
        return self._duzen.yaz(yol, veri, "upload_data")

    def get_download_stream(self, yol):
        return self._duzen.oku(yol)

    def delete_path(self, yol):
        return self._duzen.sil(yol)

    def get_path_details(self, yol="/"):
        return self._duzen.ayrinti(yol)

    def list_paths_in_partition(self, *a, **k):
        return self._duzen.liste(*a, **k)

    def fiziksel(self, yol):
        return self._duzen.fiziksel(yol)


# ===========================================================================
# ESKI KLASORDEN AKTARIM
# ===========================================================================
def _atlanma_nedeni(yol):
    for kalip, neden in ATLANANLAR:
        if re.match(kalip, yol):
            return neden
    return None


def _anahtar_adaylari(tablo):
    """Tablonun kalici kayit anahtari olabilecek yazimlar (kaynak_sayfa.hafiza_anahtari ile ayni kural)."""
    s = u"%s" % tablo
    g = tablo_gorunen(s)
    return [g.upper(), g, s] if s.startswith(SUNUCU_ON_EK) else [s]


def _ozet20(metin):
    return hashlib.sha1((u"%s" % metin).encode("utf-8")).hexdigest()[:20]


def aktar(eski, yeni):
    """ESKI klasordeki ise yarayan dosyalari YENI klasore yeni adlariyla kopyalar. Eski klasore DOKUNMAZ. Yeni
    klasorde zaten duran dosyanin ustune yazmaz (yarim kalan aktarim kaldigi yerden surer). Doner: rapor ya da
    (yeni klasorde aktarim isareti varsa) None."""
    try:
        yeni_var = {_duz(y) for y in taze_liste(yeni) or []}
    except Exception as e:      # pylint: disable=broad-except
        raise DuzenHatasi("%s klasörünün dosya listesi alınamadı (%s)." % (YENI_AD, hata_ozeti(e)))
    if ISARET in yeni_var:
        return None
    try:
        eski_yollar = sorted({_duz(y) for y in taze_liste(eski) or []})
    except Exception as e:      # pylint: disable=broad-except
        raise DuzenHatasi("%s klasörünün dosya listesi alınamadı (%s); kayıtlar aktarılmadan %s kullanılmaz."
                          % (ESKI_AD, hata_ozeti(e), YENI_AD))
    eski_var = set(eski_yollar)
    duzen = Duzen(yeni)
    rapor = {"aktarilan": [], "atlanan": [], "hata": [], "zaten_var": 0}

    def oku(yol):
        with eski.get_download_stream(yol) as s:
            return s.read()

    def j_oku(yol):
        try:
            return json.loads(oku(yol).decode("utf-8")) if yol in eski_var else None
        except Exception:       # pylint: disable=broad-except
            return None

    def koy(hedef, icerik, kaynak):
        """icerik: bayt ya da () -> bayt. Yeni klasorde yoksa yazar ve yazilani dogrular."""
        try:
            f = duzen.fiziksel(hedef)
            if f in yeni_var:
                rapor["zaten_var"] += 1
                return True
            veri = icerik() if callable(icerik) else icerik
            son = None
            for _deneme in range(3):
                try:
                    yeni.upload_stream(f, veri)
                    with yeni.get_download_stream(f) as s:
                        if len(s.read()) != len(veri):
                            raise IOError("yazılan dosyanın boyutu farklı")
                    son = None
                    break
                except Exception as e:      # pylint: disable=broad-except
                    son = e
                    time.sleep(0.3)
            if son is not None:
                raise son
            yeni_var.add(f)
            _calisma_isaretle(mantiksal(f), True)
            rapor["aktarilan"].append([kaynak, f])
            return True
        except Exception as e:  # pylint: disable=broad-except
            rapor["hata"].append([kaynak, hata_ozeti(e)])
            return False

    def atla(yol, neden):
        rapor["atlanan"].append([yol, neden])

    def metin(veri):
        return json.dumps(veri, ensure_ascii=False, default=str).encode("utf-8")

    # --- calismalar: klasor adlari (numara + olusturma tarihi) ---------------------------------------------------
    kayit = j_oku("/CALISMALAR.json")
    kayit = kayit if isinstance(kayit, dict) else {}
    mevcut = _calisma_klasorleri(yeni_var)
    tasinan_v, simdi = set(), time.time()
    for v in sorted({m.group(1) for m in (re.match(r"^/(v\d{1,6})/", y) for y in eski_yollar) if m}):
        if (kayit.get(v) or {}).get("silindi"):
            continue            # silinmis calismadan kalan dosyalar
        if "/%s/calisma.json" % v not in eski_var:
            continue            # calisma kaydi olmayan klasor (yarim kalmis / bosaltilmis)
        tasinan_v.add(v)
        ad = mevcut.get(v)
        if not ad:
            tarih = _tarih((kayit.get(v) or {}).get("olusturma"))
            if not tarih:
                try:
                    ms = (eski.get_path_details("/%s/calisma.json" % v) or {}).get("lastModified")
                    tarih = datetime.date.fromtimestamp(float(ms) / 1000.0).isoformat() if ms else None
                except Exception:           # pylint: disable=broad-except
                    tarih = None
            ad = calisma_adi(v, tarih or datetime.date.today().isoformat())
        with _C_KILIT:
            _C_BELLEK[v] = [ad, simdi + 3600.0, True]      # aktarim boyunca ad sabit kalsin
    if "/CALISMALAR.json" in eski_var:
        koy("/CALISMALAR.json", lambda: oku("/CALISMALAR.json"), "/CALISMALAR.json")

    # --- kaynak tablolarin kalici kaydi: ozet adli dosyalar tablonun adini tasiyan klasorlere --------------------
    bilinen = {}                # ozet (20) -> tablonun anahtari
    sayfalar = {}               # v -> kaynak tablolar sayfasi
    for v in tasinan_v:
        s = j_oku("/%s/kaynak_sayfa.json" % v)
        sayfalar[v] = s if isinstance(s, dict) else {}
        for t in sayfalar[v].get("tablolar") or []:
            for a in _anahtar_adaylari(t):
                bilinen.setdefault(_ozet20(a), a)
    ozetli = {}                 # ozet -> {ek: yol}
    for y in eski_yollar:
        m = re.match(r"^/_kaynak_tablo_hafizasi/([a-f0-9]{20})(_ozet|_kup|_kup_zaman)?\.json$", y)
        if m:
            ozetli.setdefault(m.group(1), {})[m.group(2) or ""] = y
    for h, dosyalar in sorted(ozetli.items()):
        icerik = {ek: j_oku(y) for ek, y in dosyalar.items() if ek != "_kup_zaman"}
        adaylar = [(icerik.get(ek) or {}).get("ad") for ek in ("", "_ozet") if isinstance(icerik.get(ek), dict)]
        if isinstance(icerik.get("_kup"), dict) and icerik["_kup"].get("tablo"):
            adaylar += _anahtar_adaylari(icerik["_kup"]["tablo"])
        adaylar.append(bilinen.get(h))
        ad = next((a for a in adaylar if a and _ozet20(a) == h), None)
        for ek, y in sorted(dosyalar.items()):
            if ek == "_kup_zaman":
                atla(y, _atlanma_nedeni(y))
            elif not ad:
                atla(y, "hangi tabloya ait olduğu dosyanın içinden okunamadı")
            elif ek in ("", "_ozet"):
                koy(tablo_dosyasi(ad, TABLO_ACIKLAMA if ek == "" else TABLO_OZET), lambda y=y: oku(y), y)
            else:
                kup = icerik.get("_kup")
                if not isinstance(kup, dict):
                    atla(y, "hesap dosyası okunamadı")
                    continue
                if not kup.get("zaman"):
                    kup["zaman"] = (j_oku(dosyalar.get("_kup_zaman")) or {}).get("zaman") if dosyalar.get("_kup_zaman") else None
                if not kup.get("zaman"):
                    atla(y, "hesabın zamanı okunamadı")
                    continue
                for dosya, parca in kup_parcala(kup):
                    if not koy(kup_dosyasi(ad, dosya), metin(parca), y):
                        break       # bolum yazilamadi: hesap bilgisi yazilmaz (hesap gecerli sayilmasin)

    # --- panolar ve baz tablo tarifleri: kimlik adli dosyalar kaydin adini tasiyan dosyalara ---------------------
    for eski_klasor, yeni_klasor, dizin_adi in (("/_gosterge_panelleri", PANO_KLASORU, PANO_DIZINI),
                                                ("/_baz_tarifleri", TARIF_KLASORU, TARIF_DIZINI)):
        eski_dizin = j_oku(eski_klasor + "/dizin.json")
        eski_dizin = [x for x in eski_dizin if isinstance(x, dict) and x.get("id")] if isinstance(eski_dizin, list) else []
        yeni_dizin = _json_oku(yeni, yeni_klasor + "/" + dizin_adi) if yeni_klasor + "/" + dizin_adi in yeni_var else None
        yeni_dizin = [x for x in yeni_dizin if isinstance(x, dict) and x.get("id")] if isinstance(yeni_dizin, list) else []
        dizinde = {x["id"] for x in eski_dizin}
        degisti = False
        for x in eski_dizin:
            y = "%s/%s.json" % (eski_klasor, x["id"])
            if any(z["id"] == x["id"] for z in yeni_dizin):
                continue
            k = j_oku(y)
            if not isinstance(k, dict) or not k:
                atla(y, "listede duruyor ama dosyası yok ya da boş")
                continue
            dosya = dizin_dosyasi(yeni_dizin, x["id"], k.get("ad") or x.get("ad") or x["id"], ayrilan=(dizin_adi,))
            if koy("%s/%s" % (yeni_klasor, dosya), lambda y=y: oku(y), y):
                yeni_dizin.append(dict(x, dosya=dosya))
                degisti = True
        for y in eski_yollar:
            m = re.match(r"^%s/([^/]+)\.json$" % re.escape(eski_klasor), y)
            if m and m.group(1) != "dizin" and m.group(1) not in dizinde:
                atla(y, "silinmiş kayıttan kalan dosya (listede yok)")
        if degisti:
            try:
                yeni.upload_stream(yeni_klasor + "/" + dizin_adi, metin(yeni_dizin))
                yeni_var.add(yeni_klasor + "/" + dizin_adi)
                rapor["aktarilan"].append([eski_klasor + "/dizin.json", yeni_klasor + "/" + dizin_adi])
            except Exception as e:          # pylint: disable=broad-except
                rapor["hata"].append([eski_klasor + "/dizin.json", str(e)[:200]])

    # --- geri kalan dosyalar -------------------------------------------------------------------------------------
    for y in eski_yollar:
        if re.match(r"^/(_kaynak_tablo_hafizasi|_gosterge_panelleri|_baz_tarifleri)/", y):
            if not re.match(r"^/_kaynak_tablo_hafizasi/[a-f0-9]{20}(_ozet|_kup|_kup_zaman)?\.json$|^/(_gosterge_panelleri|_baz_tarifleri)/[^/]+\.json$", y):
                atla(y, "tanınmayan dosya")
            continue
        neden = _atlanma_nedeni(y)
        if neden:
            atla(y, neden)
            continue
        m = re.match(r"^/(v\d{1,6})/(.+)$", y)
        if m:
            v = m.group(1)
            if v not in tasinan_v:
                atla(y, "silinmiş ya da çalışma kaydı olmayan çalışmanın dosyası")
                continue
            d = re.match(r"^kaynak_dagilim_([a-f0-9]{16})\.json$", m.group(2))
            if d:
                tablo = next((t for t in sayfalar[v].get("tablolar") or []
                              if hashlib.sha1((u"%s" % t).encode("utf-8")).hexdigest()[:16] == d.group(1)), None)
                if tablo is None:
                    atla(y, "sayfadan çıkarılmış tablonun değer dağılımı")
                else:
                    koy(dagilim_yolu(v, tablo), lambda y=y: oku(y), y)
                continue
            koy(y, lambda y=y: oku(y), y)
            continue
        if fiziksel(y, lambda v: v) == y:
            atla(y, "tanınmayan dosya (platform bu adla bir dosya kullanmıyor)")
            continue
        koy(y, lambda y=y: oku(y), y)
    return rapor


_HAZIR = False
_HAZIR_KILIT = threading.Lock()
_DENEME = [0]
DENEME_EN_COK = 2               # bu kadar denemede aktarilamayan dosya kalirsa platform yine de acilir (rapora yazilir)


def sifirla():
    """Kayit klasoru degisti (elle silindi, yeniden acildi): hazirlik ve bellekteki klasor adlari unutulur; sonraki
    kullanimda klasor bastan hazirlanir."""
    global _HAZIR               # pylint: disable=global-statement
    with _HAZIR_KILIT:
        _HAZIR = False
        _DENEME[0] = 0
    with _C_KILIT:
        _C_BELLEK.clear()


def hazirla(yeni, eski_ac):
    """Yeni klasor kullanilmadan once BIR KEZ: aktarim isareti yoksa eski klasordeki dosyalari aktarir ve isareti
    yazar. eski_ac(): eski klasor (ham) ya da projede yoksa None. Aktarim bitmeden klasor kullanilmaz (yarim
    aktarilmis kayitla calisilmasin diye hata atar; sonraki cagrida kaldigi yerden surer)."""
    global _HAZIR               # pylint: disable=global-statement
    if _HAZIR:
        return
    with _HAZIR_KILIT:
        if _HAZIR:
            return
        if isinstance(_json_oku(yeni, ISARET), dict):
            _HAZIR = True
            return
        try:                    # yazilabiliyor mu: klasorun kendisi de (depoda henuz yoksa) boylece olusur
            yeni.upload_stream(OKU_BENI, OKU_BENI_METNI.encode("utf-8"))
        except Exception as e:  # pylint: disable=broad-except
            raise DuzenHatasi("%s klasörüne yazılamadı (%s)." % (YENI_AD, hata_ozeti(e)))
        try:
            eski = eski_ac()
        except Exception as e:  # pylint: disable=broad-except
            raise DuzenHatasi("%s klasörü açılamadı (%s)." % (ESKI_AD, hata_ozeti(e)))
        try:
            rapor = aktar(eski, yeni) if eski is not None else {"aktarilan": [], "atlanan": [], "hata": [], "zaten_var": 0}
        except DuzenHatasi:
            raise
        except Exception as e:  # pylint: disable=broad-except
            raise DuzenHatasi("%s klasöründeki kayıtlar %s klasörüne aktarılırken beklenmeyen hata (%s)."
                              % (ESKI_AD, YENI_AD, hata_ozeti(e)))
        if rapor is None:       # isaret dosya listesinde gorunuyor (okunamadi ama var): aktarim yapilmis
            _HAZIR = True
            return
        if rapor["hata"] and _DENEME[0] < DENEME_EN_COK:
            _DENEME[0] += 1
            raise DuzenHatasi("%s klasöründen %d dosya aktarılamadı (ilk: %s -> %s). Yeniden denenecek."
                              % (ESKI_AD, len(rapor["hata"]), rapor["hata"][0][0], rapor["hata"][0][1]))
        isaret = {"surum": SURUM, "zaman": datetime.datetime.now().isoformat(timespec="seconds"),
                  "eski_klasor": ESKI_AD if eski is not None else None,
                  "aciklama": "Eski klasorden bu klasore aktarilan ve aktarilmayan dosyalar. Eski klasor degistirilmedi.",
                  "aktarilan_sayisi": len(rapor["aktarilan"]), "zaten_var": rapor["zaten_var"],
                  "aktarilan": rapor["aktarilan"], "aktarilmayan": rapor["atlanan"], "aktarilamayan": rapor["hata"]}
        try:
            yeni.upload_stream(ISARET, json.dumps(isaret, ensure_ascii=False, indent=1).encode("utf-8"))
        except Exception as e:  # pylint: disable=broad-except
            raise DuzenHatasi("%s klasörüne aktarım kaydı yazılamadı (%s)." % (YENI_AD, hata_ozeti(e)))
        _HAZIR = True
