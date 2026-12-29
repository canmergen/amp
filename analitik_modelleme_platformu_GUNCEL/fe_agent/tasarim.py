# -*- coding: utf-8 -*-
"""fe_agent/tasarim.py - TASARIM TAHTASI sayfasi: kullanicinin serbest cizim tahtalari; istenirse dil modeli sema onerir.

NE
  Tahta = ad + OGELER (cizilen sekiller) + gorunum (kaydirma / yakinlastirma). Kullaniciya ozeldir, calismadan
  bagimsizdir (fe_agent/kisisel_kayit.py). Ekran her degisikligi kendiliginden kaydeder (kaydet). Cizimi ON YUZ yapar
  (app.js: TASARIM TAHTASI; dis kutuphane yok); burasi yalniz DOGRULAR ve SAKLAR.

OGE (dogrula): {"id", "tur", "renk", "kalin", ...}
  SEKILLER            : x, y, g, h, metin, dolgu          (kutu, elips, karo, ucgen, silindir, paralel, altigen, yildiz, balon, bulut, not;
                                                            metin ortada)
  yazi                : x, y, metin, boy                   (serbest yazi; boy: punto)
  ok / cizgi          : x1, y1, x2, y2, bas, son, metin    (bas / son: ucun BAGLI oldugu sekillerin kimligi ya da "";
                                                            bagli uc sekille birlikte tasinir; on yuz cizerken hesaplar)
  kalem               : noktalar [[x, y], ...]             (serbest cizim)
  resim               : x, y, g, h, gorsel                 (gorsel: tahtaya yuklenmis resmin kimligi; bkz. GORSELLER)
  RENK: «renk» ve «zemin» ya listedeki bir ad (RENKLER) ya da serbest renktir ("#rrggbb").
  Taninmayan tur, bozuk sayi ya da sinir disi deger ATILMAZ: istek REDDEDILIR (kayit sessizce eksilmesin).
  BICIM (istege bagli; VARSAYILAN degerdeyse kayda YAZILMAZ, boylece eski tahtalar oldugu gibi kalir):
    aci (donme, radyan), opak (10-100), kilit, grup (ayni gruptaki ogeler birlikte secilir), tarz (0 duz, 1 el cizimi,
    2 karalama), cizgi (kesik / nokta), tohum (el cizimi titremesinin tohumu: cizim her seferinde ayni ciksin),
    bag (baglanti: http / https), zemin (dolgu rengi), dolgu_tur (tarama / capraz / nokta), kose (keskin),
    yt (yazi tipi: el / kod), boy, hiza; ok / cizgide uc_bas, uc_son (ok ucu turu), egri (egri / dirsek), kavis.
    Bu alanlarda listede olmayan deger sessizce varsayilana doner (bicim, cizimin kendisi degildir).

GORSELLER (gorsel_ekle / gorsel_oku): resim dosyasi tahtanin YANINDA saklanir
  (/kisisel_kayitlar/<kullanici>/tasarim_tahtalari/gorseller/<tahta>/<kimlik>.<uzanti>); kayitta yalniz kimligi durur
  ("gorseller": [{"id", "uzanti", "boyut", "zaman"}]). Tur ILK BAYTLARDAN anlasilir (PNG, JPEG, GIF, WebP); kimlik
  icerigin ozetidir (ayni resim iki kez yazilmaz). Tahta silinince dosyalari da silinir; tahta ACILIRKEN hicbir ogenin
  kullanmadigi, bir saatten eski gorseller temizlenir (geri alma gecmisi oturumla biter).

SILINENLER ve SURUMLER (Notlar'daki duzenle ayni)
  - «Sil» tahtayi COP KUTUSUNA atar (sil); kisisel_kayit.COP_GUN gun saklanir, geri_getir ile geri gelir; kalici_sil
    tahtayi ve resimlerini yok eder.
  - Tahta kaydedilirken ONCEKI cizim, son surumun uzerinden SURUM_ARALIK saniye gectiyse ya da cizimin buyuk kismi
    silindiyse surum olarak saklanir (en cok SURUM_EN_COK; kayit cok buyurse en eski surumler atilir). Kullanici bir
    surumu gorup ona donebilir (surum / surum_don); donerken o anki cizim de surum olur.

TAHTANIN ZEMINI (gorunum): "zemin" (krem / gri / mavi ya da "#rrggbb"; yoksa beyaz), "desen" (nokta / cizgi / kare / milim / izo; yoksa
  duz). Varsayilan deger kayda yazilmaz.

DIL MODELI (dm): kullanici bir akisi / yapiyi yaziyla anlatir; dil modeli KUTULARI ve OKLARI JSON olarak verir
  ({"kutular": [{"no", "metin", "tur"}], "oklar": [{"kaynak", "hedef", "metin"}]}). Kod bunu dogrular (olmayan kutuya
  giden ok, kendine donen ok, tekrar atilir) ve YERLESIMI KOD hesaplar (yerlesim: katmanli, yukaridan asagi). Sonuc
  ONERIDIR: tahtaya kendiliginden cizilmez; ekranda sayilari gosterilir, kullanici «Tahtaya Ekle» der ya da vazgecer.
  Dil modeli sayi uretmez: kutu / ok yazilarinda kullanicinin yazisinda GECMEYEN sayi varsa kod listeler (yeni_sayilar).
"""
import base64
import binascii
import json
import re
import threading
import time
import uuid

from fe_agent import hafiza_duzeni
from fe_agent import kisisel_kayit
from fe_agent import kaynak_sayfa as ks
from fe_agent import not_icerik
from fe_agent.akis_durum import AdimHatasi

TAHTA_EN_COK = 200
AD_EN_UZUN = 80
OGE_EN_COK = 1500
NOKTA_EN_COK = 2000             # serbest cizimde bir ogedeki en cok nokta
KIRP_EN_COK = 0.95              # resmin bir yonde kesilebilen en buyuk bolumu (oran)
ARA_EN_COK = 12                 # kirik cizginin (ok / cizgi) en cok kosesi
METIN_EN_UZUN = {"kutu": 500, "elips": 500, "karo": 500, "ucgen": 500, "silindir": 500, "paralel": 500, "altigen": 500, "yildiz": 500, "balon": 500,
                 "bulut": 500, "not": 1000,
                 "yazi": 2000, "ok": 200, "cizgi": 200}
KONUM_SINIRI = 200000.0         # koordinatlarin mutlak sinir degeri
BOYUT_EN_AZ = 4.0
KAYIT_EN_BUYUK = 3000000        # bir tahtanin JSON'u (harf)
TALIMAT_EN_UZUN = 2000
VARSAYILAN_AD = "Adsız Tahta"
SEKILLER = ("kutu", "elips", "karo", "ucgen", "silindir", "paralel", "altigen", "yildiz", "balon", "bulut", "not")
CIZGILER = ("ok", "cizgi")
TURLER = SEKILLER + ("yazi",) + CIZGILER + ("kalem", "resim", "cerceve")
CERCEVE_AD_UZUN = 80            # cercevenin (adli bolum) adi
BAGLANIR = SEKILLER + ("resim",)        # okun ucunun baglanabildigi ogeler
RENKLER = ("siyah", "gri", "kirmizi", "mavi", "yesil", "sari", "turuncu", "mor", "pembe", "kahve", "turkuaz", "beyaz")
KALINLIKLAR = (1, 2, 4)
YAZI_BOYLARI = (12, 14, 18, 24, 32, 48)
UCLAR = ("yok", "ok", "acik", "nokta", "cubuk", "karo")      # ok: dolu ucgen; acik: iki cizgili (V) uc
# Ogenin baglantisi: web adresi YA DA uygulamanin icinde bir yer (IC BAGLANTI): akistaki bir adim («amp:adim/<calisma>/<adim>»),
# bir not («amp:not/<kimlik>») ya da baska bir tahta («amp:tahta/<kimlik>»). Ic baglanti yalniz bir ADRESTIR: hedefi acarken
# sunucu yine kullanicinin kendi kaydi mi diye bakar (baskasinin notu / tahtasi acilmaz).
_BAG = re.compile(r"^(?:https?://[^\s\"'<>`]{1,2000}|amp:(?:adim/v\d{1,6}/[a-z0-9_]{1,40}|not/[a-f0-9]{8,32}|tahta/[a-f0-9]{8,32}))$", re.I)
_CALISMA_KIMLIK = re.compile(r"^v\d{1,6}$")
_OGE_KIMLIK = re.compile(r"^[a-z0-9]{4,20}$")
_SERBEST_RENK = re.compile(r"^#[0-9a-f]{6}$")
_GORSEL_KIMLIK = re.compile(r"^[a-f0-9]{16}$")
GORSEL_EN_COK = 40              # bir tahtada saklanan en cok gorsel
GORSEL_KLASORU = "gorseller"
GORSEL_BEKLEME = 3600           # kullanilmayan gorsel en az bu kadar (saniye) saklanir
SURUM_EN_COK = 10               # bir tahtanin saklanan en cok onceki surumu
SURUM_ARALIK = 180              # iki surum arasinda en az bu kadar saniye (buyuk silmede beklenmez)
ZEMINLER = ("krem", "gri", "mavi")
DESENLER = ("nokta", "cizgi", "kare", "milim", "izo")      # (milim: milimetrik kagit; izo: izometrik izgara)
_KILIT = threading.RLock()      # kaydet / gorsel_ekle ayni kaydi okuyup yazar: sirayla calisir

# dil modelinin semasi
SEMA_KUTU_EN_COK = 24
SEMA_OK_EN_COK = 48
SEMA_METIN_EN_UZUN = 80
SEMA_OK_METIN_EN_UZUN = 30
SEMA_TURLER = {"kutu": "kutu", "karar": "karo", "baslangic": "elips", "bitis": "elips",      # semadaki tur -> sekil
               "veri": "silindir", "girdi": "paralel", "hazirlik": "altigen"}
KUTU_G, KUTU_H, KARO_H = 200.0, 70.0, 100.0
BOSLUK_X, BOSLUK_Y = 60.0, 80.0

SISTEM = (
    "Sen bir analistin çizim tahtasındaki yardımcısın. Kullanıcı bir akışı, süreci ya da yapıyı yazıyla anlatır; sen onu "
    "KUTULAR ve OKLARDAN oluşan bir şemaya çevirirsin.\n"
    "KURALLAR:\n"
    "- Yalnız kullanıcının anlattığını çiz: anlatmadığı adım, kişi, sistem ya da karar UYDURMA.\n"
    "- En çok %d kutu, en çok %d ok. Kutu yazısı kısa olsun (en çok %d harf), Türkçe yaz.\n"
    "- Kutu türü: \"kutu\" (adım / öğe), \"karar\" (evet-hayır gibi ayrım), \"baslangic\" (akışın başı), \"bitis\" (akışın sonu).\n"
    "- Her okun \"kaynak\" ve \"hedef\" alanı bir kutunun \"no\" değeridir. Ok yazısı boş olabilir (karardan çıkan okta "
    "«Evet», «Hayır» gibi kısa yazı).\n"
    "- SAYI ÜRETME: kullanıcının yazısında geçmeyen hiçbir sayı, oran ya da tarih yazma.\n"
    "- Yer, boyut ya da renk YAZMA: yerleşimi program hesaplar.\n"
    "ÇIKTI KURALI: YALNIZCA JSON:\n"
    "{\"kutular\":[{\"no\":1,\"metin\":\"...\",\"tur\":\"kutu\"}],\"oklar\":[{\"kaynak\":1,\"hedef\":2,\"metin\":\"\"}]}"
    % (SEMA_KUTU_EN_COK, SEMA_OK_EN_COK, SEMA_METIN_EN_UZUN)
)


def _ozet(kayit):
    return {"oge": len(kayit.get("ogeler") or [])}


def _gorsel_yolu(kullanici, kimlik, gorsel):
    """Tahtanin bir gorselinin dosya yolu. gorsel: {"id", "uzanti"}."""
    return "%s/%s/%s/%s.%s" % (DEFTER._klasor(kullanici), GORSEL_KLASORU, kimlik, gorsel["id"], gorsel["uzanti"])


def _gorseller(k):
    return [g for g in (k.get("gorseller") or []) if isinstance(g, dict) and _GORSEL_KIMLIK.match(str(g.get("id") or "")) and g.get("uzanti") in ("png", "jpg", "gif", "webp")]


def _gorselleri_sil(kullanici, kayit):
    """Tahta silinirken gorsel dosyalari da silinir."""
    for g in _gorseller(kayit):
        ks._hafiza_dosya_sil(_gorsel_yolu(kullanici, kayit["id"], g))


DEFTER = kisisel_kayit.Defter(hafiza_duzeni.TASARIM_BOLUMU, hafiza_duzeni.TASARIM_DIZINI, "Tahta", TAHTA_EN_COK, _ozet, yok_edilirken=_gorselleri_sil)


# ===========================================================================
# DOGRULAMA
# ===========================================================================
def _sayi(v, ad, en_az=-KONUM_SINIRI, en_cok=KONUM_SINIRI):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")):
        raise AdimHatasi("Tahta kaydedilemedi: bir öğenin «%s» değeri sayı değil." % ad)
    if v < en_az or v > en_cok:
        raise AdimHatasi("Tahta kaydedilemedi: bir öğenin «%s» değeri sınırın dışında." % ad)
    return round(float(v), 2)


def _yazi(v, en_uzun):
    return str(v or "").replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")[:en_uzun]


def _renk(v, varsayilan="siyah"):
    """Listedeki bir ad ya da serbest renk ("#rrggbb"); degilse varsayilan."""
    if v in RENKLER:
        return v
    v = str(v or "").lower()
    return v if _SERBEST_RENK.match(v) else varsayilan


def _bicim(o, t, tur):
    """Istege bagli bicim alanlari: gecerli ve VARSAYILANDAN FARKLI ise t'ye yazilir (bkz. dosya basi «BICIM»)."""
    def sayi(ad, en_az, en_cok, varsayilan, tam=False):
        v = o.get(ad)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not en_az <= v <= en_cok:
            return
        v = int(round(v)) if tam else round(float(v), 4)
        if v != varsayilan:
            t[ad] = v

    def secim(ad, izinli):
        if o.get(ad) in izinli:
            t[ad] = o[ad]
    sayi("aci", -6.2832, 6.2832, 0)
    sayi("opak", 10, 100, 100, tam=True)
    sayi("tarz", 0, 2, 0, tam=True)
    sayi("tohum", 0, 2147483647, 0, tam=True)
    if o.get("kilit") is True:
        t["kilit"] = True
    if _OGE_KIMLIK.match(str(o.get("grup") or "")):
        t["grup"] = str(o["grup"])
    secim("cizgi", ("kesik", "nokta"))
    if _BAG.match(str(o.get("bag") or "")):
        t["bag"] = str(o["bag"])
    if tur in SEKILLER:
        if _renk(o.get("zemin"), ""):
            t["zemin"] = _renk(o.get("zemin"))
        secim("dolgu_tur", ("tarama", "capraz", "nokta"))
        secim("kose", ("keskin",))
    if tur in SEKILLER or tur == "yazi":
        secim("yt", ("el", "kod"))
        secim("hiza", ("sol", "sag") if tur in SEKILLER else ("orta", "sag"))
        if tur in SEKILLER:
            secim("boy", YAZI_BOYLARI)
    if tur in CIZGILER:
        for ad, varsayilan in (("uc_bas", "yok"), ("uc_son", "ok" if tur == "ok" else "yok")):
            if o.get(ad) in UCLAR and o[ad] != varsayilan:
                t[ad] = o[ad]
        secim("egri", ("egri", "dirsek"))
        sayi("kavis", -5000, 5000, 0)
        # KIRIK cizgi: ara noktalar (koseler). Gecerliyse yazilir; koseli cizgide «dirsek» ve kavis olmaz («egri»: koselerden
        # gecen egri).
        ara = o.get("ara")
        if isinstance(ara, list) and 0 < len(ara) <= ARA_EN_COK and all(isinstance(n, (list, tuple)) and len(n) == 2 for n in ara):
            t["ara"] = [[_sayi(n[0], "x"), _sayi(n[1], "y")] for n in ara]
            t.pop("kavis", None)
            if t.get("egri") == "dirsek":
                t.pop("egri")


def dogrula(ogeler):
    """Ogeleri dogrular ve temiz hallerini doner (yalniz bilinen alanlar; sira korunur: sira cizim sirasidir, sonraki
    ustte). Bagli ucun (bas / son) gosterdigi sekil listede yoksa bag kopar (uc yerinde kalir)."""
    if ogeler is None:
        return []
    if not isinstance(ogeler, list):
        raise AdimHatasi("Tahta kaydedilemedi: öğe listesi okunamadı.")
    if len(ogeler) > OGE_EN_COK:
        raise AdimHatasi("Bir tahtada en çok %d öğe olabilir (şu an %d). Bir bölümünü başka tahtaya taşıyın." % (OGE_EN_COK, len(ogeler)))
    cikti, gorulen = [], set()
    for o in ogeler:
        if not isinstance(o, dict) or o.get("tur") not in TURLER:
            raise AdimHatasi("Tahta kaydedilemedi: tanınmayan bir öğe türü var.")
        kimlik = str(o.get("id") or "")
        if not _OGE_KIMLIK.match(kimlik) or kimlik in gorulen:
            raise AdimHatasi("Tahta kaydedilemedi: bir öğenin kimliği bozuk ya da yineleniyor.")
        gorulen.add(kimlik)
        tur = o["tur"]
        t = {"id": kimlik, "tur": tur, "renk": _renk(o.get("renk")),
             "kalin": o.get("kalin") if o.get("kalin") in KALINLIKLAR else 2}
        if tur in SEKILLER:
            t.update(x=_sayi(o.get("x"), "x"), y=_sayi(o.get("y"), "y"), g=_sayi(o.get("g"), "genişlik", BOYUT_EN_AZ), h=_sayi(o.get("h"), "yükseklik", BOYUT_EN_AZ),
                     metin=_yazi(o.get("metin"), METIN_EN_UZUN[tur]), dolgu=bool(o.get("dolgu")))
        elif tur == "yazi":
            t.update(x=_sayi(o.get("x"), "x"), y=_sayi(o.get("y"), "y"), metin=_yazi(o.get("metin"), METIN_EN_UZUN[tur]),
                     boy=o.get("boy") if o.get("boy") in YAZI_BOYLARI else 18)
            t.pop("kalin")
            gen = o.get("g")            # serbest yazinin GENISLIGI (istege bagli): verilmisse yazi o genislige sarilir
            if isinstance(gen, (int, float)) and not isinstance(gen, bool) and gen == gen and 20 <= gen <= KONUM_SINIRI:
                t["g"] = round(float(gen), 2)
        elif tur == "resim":
            if not _GORSEL_KIMLIK.match(str(o.get("gorsel") or "")):
                raise AdimHatasi("Tahta kaydedilemedi: bir resmin kimliği bozuk.")
            t.update(x=_sayi(o.get("x"), "x"), y=_sayi(o.get("y"), "y"), g=_sayi(o.get("g"), "genişlik", BOYUT_EN_AZ), h=_sayi(o.get("h"), "yükseklik", BOYUT_EN_AZ), gorsel=str(o["gorsel"]))
            t.pop("kalin")
            # KIRPMA (istege bagli): [sol, ust, sag, alt] = resmin her kenarindan kesilen bolum, tam boyuna ORAN olarak
            kirp = o.get("kirp")
            if (isinstance(kirp, list) and len(kirp) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and 0 <= v <= KIRP_EN_COK for v in kirp)
                    and kirp[0] + kirp[2] <= KIRP_EN_COK and kirp[1] + kirp[3] <= KIRP_EN_COK and any(v > 0 for v in kirp)):
                t["kirp"] = [round(float(v), 4) for v in kirp]
        elif tur == "cerceve":      # adli bolum: kutu + ad (tek satir). Dondurulmez, ok baglanmaz.
            t.update(x=_sayi(o.get("x"), "x"), y=_sayi(o.get("y"), "y"), g=_sayi(o.get("g"), "genişlik", BOYUT_EN_AZ), h=_sayi(o.get("h"), "yükseklik", BOYUT_EN_AZ),
                     metin=re.sub(r"\s+", " ", _yazi(o.get("metin"), CERCEVE_AD_UZUN)).strip())
        elif tur in CIZGILER:
            t.update(x1=_sayi(o.get("x1"), "x1"), y1=_sayi(o.get("y1"), "y1"), x2=_sayi(o.get("x2"), "x2"), y2=_sayi(o.get("y2"), "y2"),
                     bas=str(o.get("bas") or ""), son=str(o.get("son") or ""), metin=_yazi(o.get("metin"), METIN_EN_UZUN[tur]))
        else:   # kalem
            noktalar = o.get("noktalar")
            if not isinstance(noktalar, list) or len(noktalar) < 2 or len(noktalar) > NOKTA_EN_COK:
                raise AdimHatasi("Tahta kaydedilemedi: bir serbest çizimin nokta sayısı sınırın dışında (2 - %d)." % NOKTA_EN_COK)
            temiz = []
            for n in noktalar:
                if not isinstance(n, (list, tuple)) or len(n) != 2:
                    raise AdimHatasi("Tahta kaydedilemedi: bir serbest çizimin noktası okunamadı.")
                temiz.append([_sayi(n[0], "x"), _sayi(n[1], "y")])
            t["noktalar"] = temiz
        _bicim(o, t, tur)
        if tur == "cerceve":
            for ad in ("aci", "tarz", "tohum"):
                t.pop(ad, None)
        cikti.append(t)
    sekil = {t["id"] for t in cikti if t["tur"] in BAGLANIR}
    for t in cikti:
        if t["tur"] in CIZGILER:
            for uc in ("bas", "son"):
                if t[uc] and t[uc] not in sekil:
                    t[uc] = ""
    return cikti


def _gorunum(g):
    g = g if isinstance(g, dict) else {}

    def al(ad, varsayilan, en_az, en_cok):
        v = g.get(ad)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
            return varsayilan
        return round(max(en_az, min(en_cok, float(v))), 4)
    c = {"x": al("x", 0.0, -KONUM_SINIRI, KONUM_SINIRI), "y": al("y", 0.0, -KONUM_SINIRI, KONUM_SINIRI), "z": al("z", 1.0, 0.1, 4.0)}
    zemin = g.get("zemin") if g.get("zemin") in ZEMINLER else str(g.get("zemin") or "").lower()
    if zemin in ZEMINLER or _SERBEST_RENK.match(zemin):
        c["zemin"] = zemin
    if g.get("desen") in DESENLER:
        c["desen"] = g["desen"]
    return c


# ===========================================================================
# KAYIT
# ===========================================================================
def liste(kullanici):
    """[{"id", "ad", "zaman", "oge"}], son degisen ustte."""
    return DEFTER.liste(kullanici)


def olustur(kullanici, ad=None, sablon=None, klasor=None, kopya=None):
    """Yeni tahta. sablon: SABLONLAR'dan bir kod (tahta, sablonun cizimiyle ve adiyla acilir); yoksa bos tahta.
    klasor: tahtanin konacagi klasor. kopya: {"sahip", "id"}: tahta, kendi ya da baskasinin ortak tahtasinin (sablonunun)
    KOPYASI olarak acilir (cizim, zemin ve resimler kopyalanir; surumler kopyalanmaz)."""
    s = next((x for x in SABLONLAR if x[0] == sablon), None)
    kayit = {"id": DEFTER.yeni_kimlik(), "ad": kisisel_kayit.temiz_ad(ad or (s[1] if s else None), AD_EN_UZUN, VARSAYILAN_AD), "ogeler": sablon_ogeleri(sablon) if s else [],
             "gorunum": _gorunum(None), "olusturma": time.time()}
    if kopya:
        kopya = kopya if isinstance(kopya, dict) else {}
        sahip = str(kopya.get("sahip") or "") or kullanici
        k = DEFTER.oku(kullanici, kopya.get("id")) if sahip == kullanici else DEFTER.ortak_oku(sahip, kopya.get("id"))
        kayit["ad"] = kisisel_kayit.temiz_ad(ad or k.get("ad"), AD_EN_UZUN, VARSAYILAN_AD)
        kayit["ogeler"] = dogrula(k.get("ogeler") or [])
        kayit["gorunum"] = _gorunum(k.get("gorunum"))
        gorseller = []
        for g in _gorseller(k):
            bayt = kisisel_kayit._ikili_oku(_gorsel_yolu(sahip, k["id"], g))
            if bayt and kisisel_kayit._ikili_yaz(_gorsel_yolu(kullanici, kayit["id"], g), bayt):
                gorseller.append(dict(g))
        if gorseller:
            kayit["gorseller"] = gorseller
    kimlik = DEFTER.yaz(kullanici, kayit)["id"]
    if klasor:
        try:
            DEFTER.tasi(kullanici, kimlik, klasor=str(klasor))
        except AdimHatasi:
            pass                    # (klasor bu arada silinmis: tahta klasorsuz acilir)
    return kimlik


ORTAK_ALANLARI = ("id", "ad", "zaman", "oge", "sablon", "sahip", "sahip_ad", "yorum", "yorum_son", "yorum_benim")


def ortak(kullanici):
    """Baskalarinin ortak tahtalari (salt okunur liste)."""
    return [dict((k, x[k]) for k in ORTAK_ALANLARI if k in x) for x in DEFTER.ortak_liste(kullanici)]


def _onizleme(k):
    return {"id": k["id"], "ad": k["ad"], "ogeler": k.get("ogeler") or [], "gorunum": {x: v for x, v in (k.get("gorunum") or {}).items() if x in ("zemin", "desen")}, "zaman": k.get("zaman")}


def ortak_gorsel_oku(sahip, kimlik, gorsel_kimligi):
    """Baskasinin ORTAK tahtasinin bir resmi: (baytlar, mime)."""
    k = DEFTER.ortak_oku(sahip, kimlik)
    g = next((x for x in _gorseller(k) if x["id"] == str(gorsel_kimligi or "")), None)
    bayt = kisisel_kayit._ikili_oku(_gorsel_yolu(sahip, k["id"], g)) if g else None
    tur = not_icerik.gorsel_turu(bayt or b"")
    if not bayt or not tur:
        raise AdimHatasi("Resim bulunamadı.")
    return bayt, tur[1]


def _surumler(k):
    return [x for x in (k.get("surumler") or []) if isinstance(x, dict) and isinstance(x.get("ogeler"), list)]


def _surum_kunyesi(k):
    """Onceki surumlerin kunyesi, yeniden eskiye: [{"no", "zaman", "oge"}] (cizimi surum() ile istenir)."""
    return [{"no": i, "zaman": x.get("zaman"), "oge": len(x["ogeler"])} for i, x in reversed(list(enumerate(_surumler(k))))]


def _surum_ekle(k, ogeler, zaman):
    """Tahtanin onceki surumlerine cizimi ekler; bos cizim ve son surumle ayni cizim eklenmez; fazlasi (en eskiler) atilir."""
    sur = _surumler(k)
    if not ogeler or (sur and sur[-1]["ogeler"] == ogeler):
        k["surumler"] = sur
        return False
    sur.append({"zaman": zaman or time.time(), "ogeler": list(ogeler)})
    k["surumler"] = sur[-SURUM_EN_COK:]
    k["surum_zaman"] = time.time()
    return True


def _sigdir(k):
    """Kayit cok buyukse EN ESKI surumler atilir (cizimin kendisi korunur); yine sigmiyorsa reddedilir."""
    while len(json.dumps(k, ensure_ascii=False)) > KAYIT_EN_BUYUK:
        if not k.get("surumler"):
            raise AdimHatasi("Tahta çok büyük; bir bölümünü başka tahtaya taşıyın (en çok serbest çizimler yer tutar).")
        k["surumler"] = k["surumler"][1:]


def ac(kullanici, kimlik):
    k = DEFTER.oku(kullanici, kimlik)
    return {"id": k["id"], "ad": k.get("ad") or VARSAYILAN_AD, "ogeler": list(k.get("ogeler") or []), "gorunum": _gorunum(k.get("gorunum")), "zaman": k.get("zaman"),
            "surumler": _surum_kunyesi(k)}


def kaydet(kullanici, kimlik, ad=None, ogeler=None, gorunum=None):
    with _KILIT:
        return _kaydet(kullanici, kimlik, ad, ogeler, gorunum)


def _kaydet(kullanici, kimlik, ad=None, ogeler=None, gorunum=None):
    """Yalniz verilen alanlar degisir. Hicbir sey degismediyse yazilmaz. gorunum tek basina degistiyse (kaydirma) de
    yazilir ama listedeki «son degisiklik» zamani ILERLEMEZ diye bir ayrim yapilmaz: tahta en son neredeyse orada acilir."""
    k = DEFTER.oku(kullanici, kimlik)
    yeni_ad = k.get("ad") if ad is None else kisisel_kayit.temiz_ad(ad, AD_EN_UZUN, VARSAYILAN_AD)
    yeni_oge = list(k.get("ogeler") or []) if ogeler is None else dogrula(ogeler)
    yeni_gor = _gorunum(k.get("gorunum")) if gorunum is None else _gorunum(gorunum)
    if yeni_ad == k.get("ad") and yeni_oge == list(k.get("ogeler") or []) and yeni_gor == _gorunum(k.get("gorunum")):
        return k
    eski = list(k.get("ogeler") or [])
    if yeni_oge != eski:
        # ONCEKI cizim surum olur: son surumun uzerinden yeterince zaman gectiyse ya da cizimin buyuk kismi siliniyorsa
        # (yanlislikla silinip kendiliginden kaydedilen cizim geri gelebilsin)
        buyuk_silme = len(eski) - len(yeni_oge) >= max(5, 0.3 * len(eski))
        if buyuk_silme or time.time() - (k.get("surum_zaman") or k.get("olusturma") or 0) >= SURUM_ARALIK:
            _surum_ekle(k, eski, k.get("zaman"))
    k["ad"], k["ogeler"], k["gorunum"] = yeni_ad, yeni_oge, yeni_gor
    _sigdir(k)
    return DEFTER.yaz(kullanici, k)


def sil(kullanici, kimlik, kalici=False):
    """kalici=False: tahta cop kutusuna gider (geri getirilebilir). kalici=True: tahta ve resimleri yok edilir."""
    DEFTER.sil(kullanici, kimlik, kalici=kalici)


def silinenler(kullanici):
    return DEFTER.silinenler(kullanici)


def geri_getir(kullanici, kimlik):
    DEFTER.geri_getir(kullanici, kimlik)


def surum(kullanici, kimlik, no):
    """Bir onceki surumun cizimi: {"no", "zaman", "ogeler"}."""
    sur = _surumler(DEFTER.oku(kullanici, kimlik))
    try:
        x = sur[int(no)]
        if int(no) < 0:
            raise IndexError
    except (TypeError, ValueError, IndexError):
        raise AdimHatasi("Bu sürüm bulunamadı.")
    return {"no": int(no), "zaman": x.get("zaman"), "ogeler": list(x["ogeler"])}


def surum_don(kullanici, kimlik, no):
    """Tahtayi bir onceki surume dondurur. O anki cizim de surum olarak saklanir (donus de geri alinabilir)."""
    with _KILIT:
        k = DEFTER.oku(kullanici, kimlik)
        hedef = surum(kullanici, kimlik, no)["ogeler"]
        simdiki = list(k.get("ogeler") or [])
        if hedef == simdiki:
            return k
        _surum_ekle(k, simdiki, k.get("zaman"))
        k["ogeler"] = hedef
        _sigdir(k)
        return DEFTER.yaz(kullanici, k)


# ===========================================================================
# GORSELLER
# ===========================================================================
def gorsel_ekle(kullanici, kimlik, veri):
    with _KILIT:
        return _gorsel_ekle(kullanici, kimlik, veri)


def _gorsel_ekle(kullanici, kimlik, veri):
    """Tahtaya gorsel yukler. veri: base64 (istenirse «data:...;base64,» onekiyle). Tur ILK BAYTLARDAN anlasilir.
    Doner: {"id", "uzanti", "boyut"}. Ogeyi (tur: resim) ekran olusturur ve tahtayla birlikte kaydeder."""
    k = DEFTER.oku(kullanici, kimlik)
    ham = str(veri or "")
    if ham.startswith("data:"):
        ham = ham.split(",", 1)[1] if "," in ham else ""
    mb = not_icerik.GORSEL_EN_BUYUK // (1024 * 1024)
    if len(ham) > not_icerik.GORSEL_EN_BUYUK * 4 // 3 + 16:
        raise AdimHatasi("Resim çok büyük (en çok %d MB)." % mb)
    try:
        bayt = base64.b64decode(ham, validate=True)
    except (binascii.Error, ValueError):
        raise AdimHatasi("Resim okunamadı.")
    if not bayt:
        raise AdimHatasi("Resim okunamadı.")
    if len(bayt) > not_icerik.GORSEL_EN_BUYUK:
        raise AdimHatasi("Resim çok büyük (en çok %d MB)." % mb)
    tur = not_icerik.gorsel_turu(bayt)
    if not tur:
        raise AdimHatasi("Bu dosya resim değil ya da türü desteklenmiyor (PNG, JPEG, GIF, WebP eklenebilir).")
    gorseller = _gorseller(k)
    g = {"id": not_icerik.gorsel_kimligi(bayt), "uzanti": tur[0], "boyut": len(bayt), "zaman": time.time()}
    if any(x["id"] == g["id"] for x in gorseller):
        return {"id": g["id"], "uzanti": g["uzanti"], "boyut": g["boyut"]}       # ayni resim zaten var: yeniden yazilmaz
    if len(gorseller) >= GORSEL_EN_COK:
        raise AdimHatasi("Bir tahtaya en çok %d resim eklenir." % GORSEL_EN_COK)
    if not kisisel_kayit._ikili_yaz(_gorsel_yolu(kullanici, k["id"], g), bayt):
        raise AdimHatasi("Resim saklanamadı (kayıt klasörüne yazılamadı).")
    k["gorseller"] = gorseller + [g]
    DEFTER.yaz(kullanici, k)
    return {"id": g["id"], "uzanti": g["uzanti"], "boyut": g["boyut"]}


def gorsel_oku(kullanici, kimlik, gorsel_kimligi):
    """Tahtanin bir gorseli: (baytlar, mime). Yalniz tahtanin SAHIBI okur (klasor kullanicidan turetilir); tahtada
    kayitli olmayan kimlik bulunamaz sayilir."""
    k = DEFTER.oku(kullanici, kimlik)
    g = next((x for x in _gorseller(k) if x["id"] == str(gorsel_kimligi or "")), None)
    if not g:
        raise AdimHatasi("Resim bulunamadı.")
    bayt = kisisel_kayit._ikili_oku(_gorsel_yolu(kullanici, k["id"], g))
    tur = not_icerik.gorsel_turu(bayt or b"")
    if not bayt or not tur:
        raise AdimHatasi("Resim bulunamadı.")
    return bayt, tur[1]


def gorsel_temizle(kullanici, kimlik, simdi=None):
    """Hicbir ogenin kullanmadigi ve GORSEL_BEKLEME'den eski gorselleri siler (tahta acilirken). Doner: silinen sayisi.
    Yeni yuklenen ama ogesi henuz kaydedilmemis gorsel beklemede oldugu icin silinmez."""
    with _KILIT:
        k = DEFTER.oku(kullanici, kimlik)
        gorseller = _gorseller(k)
        cizimler = [k.get("ogeler") or []] + [x["ogeler"] for x in _surumler(k)]       # (onceki surumlerin resimleri de saklanir: surume donulebilsin)
        kullanilan = {o.get("gorsel") for l in cizimler for o in l if isinstance(o, dict) and o.get("tur") == "resim"}
        simdi = time.time() if simdi is None else simdi
        kalan, giden = [], []
        for g in gorseller:
            eski = simdi - float(g.get("zaman") or 0) > GORSEL_BEKLEME
            (giden if g["id"] not in kullanilan and eski else kalan).append(g)
        if not giden:
            return 0
        for g in giden:
            ks._hafiza_dosya_sil(_gorsel_yolu(kullanici, k["id"], g))
        k["gorseller"] = kalan
        DEFTER.yaz(kullanici, k)
        return len(giden)


# ===========================================================================
# DIL MODELININ SEMASI: dogrulama ve YERLESIM (kod)
# ===========================================================================
def sema_dogrula(veri):
    """Dil modelinin JSON'u -> (kutular [{"no", "metin", "tur"}], oklar [{"kaynak", "hedef", "metin"}]). Bozuk kutu
    atlanir; olmayan kutuya giden, kendine donen ya da tekrarlanan ok atilir."""
    if not isinstance(veri, dict):
        return [], []
    kutular, nolar = [], set()
    for k in (veri.get("kutular") if isinstance(veri.get("kutular"), list) else []):
        if not isinstance(k, dict):
            continue
        no = str(k.get("no")).strip()
        metin = re.sub(r"\s+", " ", str(k.get("metin") or "")).strip()[:SEMA_METIN_EN_UZUN]
        if not no or no == "None" or no in nolar or not metin:
            continue
        nolar.add(no)
        kutular.append({"no": no, "metin": metin, "tur": k.get("tur") if k.get("tur") in SEMA_TURLER else "kutu"})
        if len(kutular) >= SEMA_KUTU_EN_COK:
            break
    oklar, gorulen = [], set()
    for o in (veri.get("oklar") if isinstance(veri.get("oklar"), list) else []):
        if not isinstance(o, dict):
            continue
        a, b = str(o.get("kaynak")).strip(), str(o.get("hedef")).strip()
        if a not in nolar or b not in nolar or a == b or (a, b) in gorulen:
            continue
        gorulen.add((a, b))
        oklar.append({"kaynak": a, "hedef": b, "metin": re.sub(r"\s+", " ", str(o.get("metin") or "")).strip()[:SEMA_OK_METIN_EN_UZUN]})
        if len(oklar) >= SEMA_OK_EN_COK:
            break
    return kutular, oklar


def yerlesim(kutular, oklar):
    """KATMANLI YERLESIM (yukaridan asagi). Her kutunun katmani: ona gelen oklarin kaynaklarinin en derini + 1 (dongu
    yapan ok katman hesabinda sayilmaz). Katman icindeki sira: ust katmandaki komsularin ortalama yeri (oklar
    kesismesin diye), esitlikte dil modelinin verdigi sira. Her katman yatayda ORTALANIR. Doner: {no: (x, y, g, h)}."""
    sira = [k["no"] for k in kutular]
    tur = {k["no"]: k["tur"] for k in kutular}
    giden = {n: [] for n in sira}
    for o in oklar:
        giden[o["kaynak"]].append(o["hedef"])
    # dongu yapan oklari bul (derinlik oncelikli gezinti: yigindaki dugume donen ok)
    renk, geri = {n: 0 for n in sira}, set()

    def gez(n):
        yigin = [(n, iter(giden[n]))]
        renk[n] = 1
        while yigin:
            dugum, it = yigin[-1]
            ilerledi = False
            for m in it:
                if renk[m] == 1:
                    geri.add((dugum, m))
                elif renk[m] == 0:
                    renk[m] = 1
                    yigin.append((m, iter(giden[m])))
                    ilerledi = True
                    break
            if not ilerledi:
                renk[dugum] = 2
                yigin.pop()
    for n in sira:
        if renk[n] == 0:
            gez(n)
    ileri = [(o["kaynak"], o["hedef"]) for o in oklar if (o["kaynak"], o["hedef"]) not in geri]
    gelen = {n: [] for n in sira}
    for a, b in ileri:
        gelen[b].append(a)
    katman = {}

    def derinlik(n):
        if n not in katman:
            katman[n] = 0                       # (dongu kirildi: yine de koruma)
            katman[n] = 1 + max([derinlik(a) for a in gelen[n]]) if gelen[n] else 0
        return katman[n]
    for n in sira:
        derinlik(n)
    katmanlar = {}
    for n in sira:
        katmanlar.setdefault(katman[n], []).append(n)
    yer = {}
    for seviye in sorted(katmanlar):
        dugumler = katmanlar[seviye]
        if seviye > 0:
            def agirlik(n):
                ust = [yer[a][0] + yer[a][2] / 2.0 for a in gelen[n] if a in yer]
                return (sum(ust) / len(ust)) if ust else float("inf")
            dugumler = sorted(dugumler, key=lambda n: (agirlik(n), sira.index(n)))
        genislik = len(dugumler) * KUTU_G + (len(dugumler) - 1) * BOSLUK_X
        x = -genislik / 2.0
        y = seviye * (KARO_H + BOSLUK_Y)
        for n in dugumler:
            h = KARO_H if tur[n] in ("karar", "veri") else KUTU_H
            yer[n] = (round(x, 2), round(y + (KARO_H - h) / 2.0, 2), KUTU_G, h)
            x += KUTU_G + BOSLUK_X
    return yer


def sema_ogeleri(kutular, oklar):
    """Dogrulanmis sema -> tahtaya eklenecek OGELER (yerlesimi hesaplanmis; oklar kutulara BAGLI). Sol ust kose (0, 0)."""
    yer = yerlesim(kutular, oklar)
    if not yer:
        return []
    sol, ust = min(v[0] for v in yer.values()), min(v[1] for v in yer.values())
    kimlik, ogeler = {}, []
    for k in kutular:
        x, y, g, h = yer[k["no"]]
        kimlik[k["no"]] = uuid.uuid4().hex[:10]
        ogeler.append({"id": kimlik[k["no"]], "tur": SEMA_TURLER[k["tur"]], "renk": "siyah", "kalin": 2, "x": round(x - sol, 2), "y": round(y - ust, 2), "g": g, "h": h,
                       "metin": k["metin"], "dolgu": False})
    merkez = {k["no"]: (yer[k["no"]][0] - sol + yer[k["no"]][2] / 2.0, yer[k["no"]][1] - ust + yer[k["no"]][3] / 2.0) for k in kutular}
    for o in oklar:
        a, b = merkez[o["kaynak"]], merkez[o["hedef"]]
        ogeler.append({"id": uuid.uuid4().hex[:10], "tur": "ok", "renk": "siyah", "kalin": 2, "x1": round(a[0], 2), "y1": round(a[1], 2), "x2": round(b[0], 2), "y2": round(b[1], 2),
                       "bas": kimlik[o["kaynak"]], "son": kimlik[o["hedef"]], "metin": o["metin"]})
    return dogrula(ogeler)


# SABLONLAR: (kod, ad, kutular [(no, metin, tur)], oklar [(kaynak, hedef, metin)]). Yerlesimi kod hesaplar (yerlesim);
# kutularin yazilari yer tutucudur, kullanici degistirir. "fikir" sablonu yapiskan notlardan olusur (sablon_ogeleri).
SABLONLAR = (
    ("akis", "Akış Şeması",
     (("1", "Başla", "baslangic"), ("2", "Adım", "kutu"), ("3", "Koşul sağlandı mı?", "karar"), ("4", "Sonraki adım", "kutu"), ("5", "Düzelt", "kutu"), ("6", "Bitir", "bitis")),
     (("1", "2", ""), ("2", "3", ""), ("3", "4", "Evet"), ("3", "5", "Hayır"), ("5", "2", ""), ("4", "6", ""))),
    ("veri", "Veri Akışı",
     (("1", "Kaynak tablo", "veri"), ("2", "Kaynak tablo", "veri"), ("3", "Birleştir", "kutu"), ("4", "Temizle", "hazirlik"), ("5", "Çıktı tablosu", "veri")),
     (("1", "3", ""), ("2", "3", ""), ("3", "4", ""), ("4", "5", ""))),
    ("model", "Model Geliştirme Süreci",
     (("1", "Veri", "veri"), ("2", "Hazırlık", "hazirlik"), ("3", "Kural tabanlı değişken üretimi", "kutu"), ("4", "Model", "kutu"), ("5", "Yeterli mi?", "karar"), ("6", "Raporla", "bitis")),
     (("1", "2", ""), ("2", "3", ""), ("3", "4", ""), ("4", "5", ""), ("5", "6", "Evet"), ("5", "3", "Hayır"))),
    ("karar", "Karar Ağacı",
     (("1", "Soru", "karar"), ("2", "Soru", "karar"), ("3", "Sonuç", "kutu"), ("4", "Sonuç", "kutu"), ("5", "Sonuç", "kutu")),
     (("1", "2", "Evet"), ("1", "3", "Hayır"), ("2", "4", "Evet"), ("2", "5", "Hayır"))),
    ("fikir", "Fikir Panosu", (), ()),
)


def sablon_ogeleri(kod):
    """Sablonun OGELERI (el cizimi tarzinda, yerlesimi hesaplanmis). Bilinmeyen kodda bos liste."""
    s = next((x for x in SABLONLAR if x[0] == kod), None)
    if not s:
        return []
    if kod == "fikir":
        ogeler = [{"id": uuid.uuid4().hex[:10], "tur": "yazi", "renk": "siyah", "x": 0, "y": 0, "metin": "Konu", "boy": 32}]
        for i in range(6):
            ogeler.append({"id": uuid.uuid4().hex[:10], "tur": "not", "renk": "siyah", "kalin": 2, "x": (i % 3) * 190, "y": 70 + (i // 3) * 190, "g": 160, "h": 160, "metin": "Fikir",
                           "dolgu": True, "zemin": "sari"})
    else:
        ogeler = sema_ogeleri([{"no": n, "metin": m, "tur": t} for n, m, t in s[2]], [{"kaynak": a, "hedef": b, "metin": m} for a, b, m in s[3]])
    for o in ogeler:                                # (tahtanin varsayilan gorunumu: el cizimi, el yazisi)
        o.update(tarz=1, tohum=uuid.uuid4().int % 2147483000 + 1)
        if o["tur"] in SEKILLER or o["tur"] == "yazi":
            o["yt"] = "el"
        if o["tur"] == "ok":
            o["uc_son"] = "acik"
    return dogrula(ogeler)


# «CALISMADAN CIZ»: olculer (tahta birimi). Kartin govdesindeki yazinin yuksekligi SUNUCUDA tahmin edilir (tarayicidaki
# olcum burada yok): CS_HARF bir satira sigan harf sayisidir ve TEDBIRLI secilmistir (yazi kutudan tasmasin; test olcer).
CS_KART_G, CS_BAS_H, CS_SUTUN, CS_ARA_X, CS_ARA_Y, CS_PAY, CS_CERCEVE_ARA = 400.0, 60.0, 3, 80.0, 70.0, 40.0, 100.0
CS_BOY, CS_HARF, CS_KUNYE_G, CS_KUNYE_HARF, CS_DIS = 14, 44, 2 * 400.0 + 80.0, 96, 40.0
CS_BICIM = {"tamam": {"renk": "yesil", "dolgu": True, "zemin": "yesil"}, "aktif": {"renk": "siyah", "kalin": 4, "dolgu": True, "zemin": "sari"},
            "sirada": {"renk": "gri", "dolgu": False, "cizgi": "kesik"}}
CS_LEJANT = (("tamam", "Tamamlandı"), ("aktif", "Şu anki adım"), ("sirada", "Sırada"))


def _satir_say(metin, harf):
    """Yazinin, satira en cok «harf» harf sigan bir kutuda kac satir tutacagi (sozcuk aralarindan bolunur; tek basina
    sigmayan sozcuk harf harf bolunur; bos satir da satirdir)."""
    n = 0
    for par in str(metin or "").split("\n"):
        n += 1
        uz = 0
        for soz in par.split():
            while len(soz) > harf:
                if uz:
                    n += 1
                    uz = 0
                n += 1
                soz = soz[harf:]
            if uz and uz + 1 + len(soz) > harf:
                n += 1
                uz = len(soz)
            else:
                uz += (1 if uz else 0) + len(soz)
    return n


def _govde_yuk(metin, harf=CS_HARF, boy=CS_BOY):
    return float(int(_satir_say(metin, harf) * boy * 1.3 + 30))


def _kart_metni(a):
    """Adim kartinin govdesi: adimda ne yapilir (adimin aciklamasi) + kayittan okunan «yapilanlar». Yapiskan notun yazi
    sinirini asarsa sondaki «yapilan» satirlari dusurulur (yarim satir yazilmaz)."""
    yapilan = list(a["yapilanlar"])
    while True:
        par = ([a["aciklama"]] if a["aciklama"] else []) + (["Yapılanlar:\n" + "\n".join("• " + x for x in yapilan)] if yapilan else [])
        metin = "\n\n".join(par)
        if len(metin) <= METIN_EN_UZUN["not"] or not yapilan:
            return metin[:METIN_EN_UZUN["not"]]
        yapilan.pop()


def calisma_semasi(durum, calisma=""):
    """ACIK CALISMANIN IS AKISI VE YAPILANLAR, tahtaya cizilecek sema olarak (dil modeli YOK: adimlar, durumlari ve her
    adimda yapilanlar calismanin kaydindan okunur; bkz. calisma_ozeti). Baskasina ANLATILACAK duzeydedir:
      * Ustte «Çalışmanın Özeti» cercevesi: baslik, calismanin kunyesi (ilerleme, veri, hedef, model ...) ve renk aciklamasi.
      * Her faz bir CERCEVEDIR (adi: faz numarasi, basligi ve ne ise yaradigi). Cerceveler alt alta durur: «Sunum»
        cerceveleri bu sirayla, birer birer gosterir.
      * Her adimin basligi akistaki ADIMA BAGLIDIR (ic baglanti): rozetine basinca o adima gidilir.
      * Her adim bir KARTTIR: ustte adimin numarasi ve adi (durumu renkle: tamamlanan yesil dolgulu, su anki adim sari ve
        kalin cerceveli, siradaki gri ve kesik cizgili), altinda yapiskan not: adimda ne yapilir + «Yapılanlar» (her not
        kendi yazisi kadar yuksektir: yazi notun ustunden baslar).
        Kartlar satirda soldan saga uc tanedir; oklar adimlari sirayla baglar (satir sonunda kirik ok alt satira iner;
        fazin son adimi sonraki fazin ilk adimina cercevelerin solundan dolanan kirik okla baglanir).
    Doner: dm ile ayni bicim ({"ogeler", "kutu" (adim karti), "ok", "genislik", "yukseklik", "yeni_sayilar", "zaman"}) +
    "kaynak", "ad", "cerceve". ONERIDIR: tahtaya kendiliginden cizilmez."""
    from fe_agent import calisma_ozeti as CO
    durum = durum if isinstance(durum, dict) else {}
    agac = CO.fazlar(durum)
    ad = CO.calisma_adi(calisma)
    kim = lambda: uuid.uuid4().hex[:10]     # noqa: E731
    G = 2 * CS_PAY + CS_SUTUN * CS_KART_G + (CS_SUTUN - 1) * CS_ARA_X
    cerceveler, ogeler, oklar = [], [], []
    # ---- 1) ozet cercevesi ----
    kunye = "\n".join(CO.kunye(durum, calisma, agac))[:METIN_EN_UZUN["not"]]
    kunye_h = max(_govde_yuk(kunye, CS_KUNYE_HARF), 3 * 44.0 + 2 * 14.0)
    ogeler.append({"id": kim(), "tur": "yazi", "renk": "siyah", "x": CS_PAY, "y": CS_PAY, "metin": "%s · İş Akışı ve Yapılanlar" % ad, "boy": 32})
    ogeler.append({"id": kim(), "tur": "not", "renk": "siyah", "kalin": 2, "x": CS_PAY, "y": CS_PAY + 64.0, "g": CS_KUNYE_G, "h": kunye_h, "metin": kunye, "dolgu": False,
                   "hiza": "sol", "boy": CS_BOY})
    for n, (kod, etiket) in enumerate(CS_LEJANT):
        ogeler.append(dict({"id": kim(), "tur": "kutu", "kalin": 2, "x": CS_PAY + 2 * (CS_KART_G + CS_ARA_X), "y": CS_PAY + 64.0 + n * 58.0, "g": CS_KART_G, "h": 44.0, "metin": etiket}, **CS_BICIM[kod]))
    y = CS_PAY + 64.0 + kunye_h + CS_PAY
    cerceveler.append({"id": kim(), "tur": "cerceve", "renk": "gri", "kalin": 2, "x": 0.0, "y": 0.0, "g": G, "h": y, "metin": "Çalışmanın Özeti"})
    y += CS_CERCEVE_ARA
    # ---- 2) her faz bir cerceve; her adim bir kart ----
    onceki, kart_say = None, 0          # onceki: (cikis yapan sekil, sutun, alt kenar) = bir onceki kart
    for f in agac:
        ust = y
        fad = "%s %s" % (f["no"], f["baslik"]) + ((": " + f["ozet"]) if f["ozet"] else "")
        if len(fad) > CERCEVE_AD_UZUN:
            fad = fad[:CERCEVE_AD_UZUN - 1].rstrip() + "…"
        sy = ust + CS_PAY
        for r in range(0, len(f["adimlar"]), CS_SUTUN):
            satir = f["adimlar"][r:r + CS_SUTUN]
            metinler = [_kart_metni(a) for a in satir]
            govde_h = max([_govde_yuk(m) for m in metinler if m] or [0.0])
            for c, (a, metin) in enumerate(zip(satir, metinler)):
                x = CS_PAY + c * (CS_KART_G + CS_ARA_X)
                bas_id, govde_id = kim(), kim()
                ogeler.append(dict({"id": bas_id, "tur": "kutu", "kalin": 2, "x": x, "y": sy, "g": CS_KART_G, "h": CS_BAS_H, "metin": "%s %s" % (a["kod"], a["baslik"])}, **CS_BICIM[a["hal"]]))
                if _CALISMA_KIMLIK.match(str(calisma or "")):       # (IC BAGLANTI: basligin rozetine basinca akista o adima gidilir)
                    ogeler[-1]["bag"] = "amp:adim/%s/%s" % (calisma, a["anahtar"])
                if metin:
                    ogeler.append(dict({"id": govde_id, "tur": "not", "renk": "gri", "kalin": 1, "x": x, "y": sy + CS_BAS_H + 6.0, "g": CS_KART_G, "h": _govde_yuk(metin), "metin": metin,
                                        "dolgu": False, "hiza": "sol", "boy": CS_BOY}, **({"cizgi": "kesik"} if a["hal"] == "sirada" else {})))
                kart_say += 1
                if onceki:
                    o = {"id": kim(), "tur": "ok", "renk": "siyah", "kalin": 2, "x1": 0, "y1": 0, "x2": 1, "y2": 1, "bas": onceki[0] if c == 0 else onceki[3], "son": bas_id, "metin": ""}
                    ox = CS_PAY + onceki[1] * (CS_KART_G + CS_ARA_X) + CS_KART_G / 2.0
                    if c == 0 and r == 0:                # (FAZ degisimi: kirik ok onceki kartin altindan iner, cercevelerin SOLUNDAN dolanir, bu kartin soluna girer;
                        ara_y = ust - CS_CERCEVE_ARA / 2.0      #  boylece cercevenin adinin ustunden gecmez)
                        o["ara"] = [[ox, ara_y], [-CS_DIS, ara_y], [-CS_DIS, sy + CS_BAS_H / 2.0]]
                    elif c == 0:                         # (SATIR degisimi: kirik ok onceki kartin altindan iner, sola gider, bu kartin ustune girer)
                        ara_y = sy - CS_ARA_Y / 2.0
                        o["ara"] = [[ox, ara_y], [x + CS_KART_G / 2.0, ara_y]]
                    oklar.append(o)
                # (cikis: alt satira / faza inen ok GOVDEDEN, ayni satirdaki ok BASLIKTAN cikar)
                onceki = (govde_id if metin else bas_id, c, 0.0, bas_id)
            sy += CS_BAS_H + (6.0 + govde_h if govde_h else 0.0) + CS_ARA_Y
        alt = sy - CS_ARA_Y + CS_PAY if f["adimlar"] else ust + 2 * CS_PAY
        cerceveler.append({"id": kim(), "tur": "cerceve", "renk": "gri", "kalin": 2, "x": 0.0, "y": ust, "g": G, "h": alt - ust, "metin": fad})
        y = alt + CS_CERCEVE_ARA
    ogeler = dogrula(cerceveler + ogeler + oklar)
    return {"ogeler": ogeler, "kutu": kart_say, "ok": len(oklar), "cerceve": len(cerceveler), "genislik": G, "yukseklik": y - CS_CERCEVE_ARA,
            "yeni_sayilar": [], "zaman": time.time(), "kaynak": "calisma", "ad": ad}


# ---------------------------------------------------------------------------------------------------------------------
# «TABLO AKIŞI»: Kaynak Tablolar'da URETILEN tablolarin HANGI tablolardan, HANGI islemlerle olustugu (kaynak_sayfa.tablo_soyu).
# Dil modeli YOK: tablolar, adimlar, eslesme kolonlari ve satir sayilari kayittan okunur. Cizim bir AKIS SEMASIDIR (not
# degil); her uretilen tablo bir CERCEVEDIR ve yukaridan asagi okunur:
#   TABLO  = egik kenarli kutu (girdi / cikti)      : ana tablo (ustte), kolonu alinan tablo (sagda), uretilen tablo (altta)
#   ISLEM  = dikdortgen                              : kolon eleme (kac kolon, adlari), yeni kolon, eslesme (hangi kolonlarla,
#                                                      hangi kolonlar alindi), ozetleme
#   SORU   = eskenar dortgen                         : filtre kosulu / «karşılığı var mı?»; «Evet» asagi devam eder,
#                                                      «Hayır» saga cikarilan satirlara (kesik cizgili elips) gider. CIKAN
#                                                      SATIR = kaynagin satiri - yazilan satir (kod hesaplar): satir cikaran
#                                                      TEK adim varsa elipste, birden coksa uretilen tabloda «Toplam» diye
# Adimlar UYGULANDIGI SIRADADIR. RENK: sema siyah cizgilidir; yalniz URETILEN tablo kurumun kirmizisiyla doludur.
# Calismanin TEK akis tahtasi vardir (kimligi sayfa kaydinda, kullanici bazinda): dugmeye her basista AYNI tahta yenilenir;
# onceki cizim surum olarak saklanir.
# ---------------------------------------------------------------------------------------------------------------------
TA_G, TA_YAN_G, TA_ARA_X, TA_ARA_Y, TA_PAY, TA_BOY = 440.0, 320.0, 200.0, 56.0, 40.0, 14
TA_HARF_PX = 9.5                # (sekil icindeki 14 piksellik yazida BUYUK harf / rakam / alt cizgi basina en cok genislik)
TA_IC = {"paralel": 0.66, "karo": 0.68, "elips": 0.68}      # (sekil icinde yaziya kalan genislik orani; ekrandaki ttIcKutu ile ayni)
TA_AD = "Tablo Akışı"
TA_LEJANT = (("paralel", "Tablo"), ("kutu", "İşlem"), ("karo", "Soru"))
TA_AD_PAY = 40                  # (kolon adlari listesi sekil metninin sinirina bu kadar harf kala kesilir: «(+N kolon daha)» sigsin)


def _binlik(n):
    return "{:,}".format(int(n)).replace(",", ".")


def _ta_yuzde(pay, payda):
    """«yüzde 94,2» (kod hesaplar). 0 ile 100 arasindaki bir oran yuvarlamayla 0 ya da 100 GORUNMEZ."""
    if not payda:
        return ""
    oran = 100.0 * pay / payda
    if 0 < pay < payda:
        oran = min(99.9, max(0.1, oran))
    return "yüzde %s" % ("%.1f" % oran).replace(".", ",")


def _ta_ic(tur, g):
    """Seklin icinde yaziya kalan genislik (piksel)."""
    return g * TA_IC[tur] if tur in TA_IC else g - 16.0


def _ta_yuk(metin, tur, g, en_az, ek=34.0):
    """Metnin sigacagi sekil yuksekligi (satir sayisi koddan; temkinli: harf basina TA_HARF_PX)."""
    return float(max(en_az, int(_satir_say(metin, max(8, int(_ta_ic(tur, g) / TA_HARF_PX))) * TA_BOY * 1.35 + ek)))


def _ta_adlar(adlar, sinir):
    """Kolon adlari virgulle; sigmayanlar «(+N kolon daha)» diye sayilir (ad YARIM kesilmez)."""
    cikti, uz = [], 0
    for n, ad in enumerate(adlar):
        if uz + len(ad) + 2 > sinir and cikti:
            return ", ".join(cikti) + " (+%s kolon daha)" % _binlik(len(adlar) - n)
        cikti.append(ad)
        uz += len(ad) + 2
    return ", ".join(cikti)


def tablo_akisi_semasi(soy, ad=""):
    """Tablo soyundan (kaynak_sayfa.tablo_soyu) AKIS SEMASI (bkz. yukaridaki aciklama). Doner: calisma_semasi ile ayni bicim.
    TABLO ADI SATIRA BOLUNMEZ: kolonlarin genisligi en uzun tablo adina gore buyur (butun cerceveler ayni genislikte)."""
    kim = lambda: uuid.uuid4().hex[:10]     # noqa: E731
    ek_adi = lambda a: a.get("gorunen") or str(a.get("tablo") or "").split(".")[-1]      # noqa: E731
    ana_adlar = [x for s_ in soy for x in (s_["kaynak"]["gorunen"], s_["gorunen"])]
    yan_adlar = [ek_adi(a) for s_ in soy for a in s_.get("adimlar") or [] if a.get("tur") == "ekle"]
    en_uzun = lambda adlar: max([len(str(x)) for x in adlar] or [0])        # noqa: E731
    GA = float(max(TA_G, int(en_uzun(ana_adlar + yan_adlar) * TA_HARF_PX / TA_IC["paralel"]) + 24))     # (ana kolon: soruda ek tablonun adi da yazar)
    GY = float(max(TA_YAN_G, int(en_uzun(yan_adlar) * TA_HARF_PX / TA_IC["paralel"]) + 24))
    x0, x1 = TA_PAY, TA_PAY + GA + TA_ARA_X
    G = x1 + GY + TA_PAY
    ogeler, oklar, cerceveler = [], [], []
    ogeler.append({"id": kim(), "tur": "yazi", "renk": "siyah", "x": TA_PAY, "y": 0.0, "metin": ("%s · %s" % (ad, TA_AD)) if ad else TA_AD, "boy": 32})
    # (sekillerin ne anlama geldigi: basligin altinda, yan yana)
    for n, (tur, etiket) in enumerate(TA_LEJANT):
        ogeler.append({"id": kim(), "tur": tur, "renk": "gri", "kalin": 1, "dolgu": False, "x": TA_PAY + n * 190.0, "y": 62.0, "g": 170.0, "h": 60.0 if tur != "karo" else 76.0,
                       "metin": etiket, "boy": TA_BOY})
    y, sekil_say = 190.0, 0

    def sekil(tur, x, y_, g, h, metin, **bicim):
        o = dict({"id": kim(), "tur": tur, "renk": "siyah", "kalin": 2, "dolgu": False, "x": x, "y": y_, "g": g, "h": h, "metin": metin[:METIN_EN_UZUN[tur]], "boy": TA_BOY}, **bicim)
        ogeler.append(o)
        return o["id"]

    def ok(bas, son, metin=""):
        oklar.append({"id": kim(), "tur": "ok", "renk": "siyah", "kalin": 2, "x1": 0, "y1": 0, "x2": 1, "y2": 1, "bas": bas, "son": son, "metin": metin})
    if not soy:
        sekil("not", TA_PAY, y, 560.0, 110.0, "Henüz üretilen tablo yok.\nKaynak Tablolar'da hazırlık adımlarını «Adımları Uygula» ile uygulayınca tablonun nasıl oluştuğu burada çizilir.",
              renk="gri", kalin=1, hiza="sol")
        y += 150.0
    sayi_ = lambda v: int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v >= 0 else None     # noqa: E731
    for s_ in soy:
        ust = y
        cy = ust + TA_PAY + 24.0
        adimlar = s_.get("adimlar") or []
        kaynak_satir, cikan = s_["kaynak"].get("satir"), s_.get("cikan")
        # SATIR CIKARAN islemler (filtre + «karşılığı olmayan satır çıkar» + birebir ayni satirlarin teki). Tek islem varsa
        # cikan satirin TAMAMI onundur. Birden cok islem varsa adim basina sayi, tablo yazilirken SAYILDIYSA (fe_agent/
        # adim_sayim.py; adimda "cikan") her islemin ucunda yazar; sayilmadiysa yalniz toplam, uretilen tablonun kutusunda.
        tekrar = bool(s_.get("tekrar"))
        cikaran = sum(1 for a in adimlar if a.get("tur") == "filtre" or (a.get("tur") == "ekle" and a.get("yalniz_eslesen"))) + (1 if tekrar else 0)
        cikan_yaz = lambda n: ("%s satır çıkarıldı" % _binlik(n) + ("\n(%s)" % _ta_yuzde(n, kaynak_satir) if kaynak_satir else "")) if n is not None else ""      # noqa: E731
        cikan_metin = cikan_yaz(cikan)
        bilgi = [x for x in ("%s satır" % _binlik(kaynak_satir) if kaynak_satir is not None else "",
                             "%s kolon" % _binlik(s_["kaynak"]["kolon"]) if s_["kaynak"].get("kolon") else "") if x]
        metin = s_["kaynak"]["gorunen"] + ("\n" + " · ".join(bilgi) if bilgi else "")
        if not any(a.get("tur") == "filtre" for a in adimlar):
            metin += "\nKendi filtresi: Yok"
        h = _ta_yuk(metin, "paralel", GA, 80.0)
        onceki = sekil("paralel", x0, cy, GA, h, metin)
        etiket = ""                                     # (bir sonraki asagi okun yazisi: sorudan cikiyorsa «Evet»)
        cy += h + TA_ARA_Y
        sekil_say += 1

        def soru(metin, adim_cikan=None):
            """Eskenar dortgen + saginda cikarilan satirlar; akis «Evet» ile asagi surer. adim_cikan: bu adimda cikan satir
            (sayildiysa)."""
            nonlocal onceki, etiket, cy, sekil_say
            h = _ta_yuk(metin, "karo", GA, 130.0, 86.0)
            d = sekil("karo", x0, cy, GA, h, metin)
            ok(onceki, d, etiket)
            cikis = cikan_yaz(adim_cikan) if adim_cikan is not None else cikan_metin if cikaran == 1 and cikan_metin else "Satır çıkarılır"
            hc = _ta_yuk(cikis, "elips", GY, 70.0, 40.0)
            c = sekil("elips", x1, cy + (h - hc) / 2.0, GY, hc, cikis, renk="siyah" if cikis != "Satır çıkarılır" else "gri", cizgi="kesik")      # (sayi yazan okunur olsun)
            ok(d, c, "Hayır")
            onceki, etiket = d, "Evet"
            cy += h + TA_ARA_Y
            sekil_say += 2

        def islem(metin):
            nonlocal onceki, etiket, cy, sekil_say
            h = _ta_yuk(metin, "kutu", GA, 76.0)
            k = sekil("kutu", x0, cy, GA, h, metin)
            ok(onceki, k, etiket)
            onceki, etiket = k, ""
            sekil_say += 1
            cy += h + TA_ARA_Y
            return k, h
        # KOLON ELEME (adimlardan once): kaynagin kolonlarindan uretilen tabloya gecmeyenler; kac tane ve adlari
        elenen = s_.get("elenen")
        if elenen is not None:
            if elenen:
                bas = "Elenen kolon: %s%s" % (_binlik(len(elenen)), " (%s kolondan)" % _binlik(s_["kaynak"]["kolon"]) if s_["kaynak"].get("kolon") else "")
                islem(bas + "\n" + _ta_adlar(elenen, METIN_EN_UZUN["kutu"] - len(bas) - 1 - TA_AD_PAY))
            else:
                islem("Elenen kolon: Yok")
        for a in adimlar:
            if a.get("tur") == "kolon":
                islem("Yeni kolon: %s%s" % (a["ad"], ("\n" + a["metin"][:160]) if a.get("metin") else ""))
            elif a.get("tur") == "ekle":
                esleme = ", ".join("%s = %s" % (x, z) for x, z in a.get("anahtar") or [])
                metin = "Eşleme: %s\nAlınan kolonlar: %s" % (esleme or "Yok", ", ".join(a.get("kolonlar") or []) or "Yok")
                dz = a.get("duzelt") if isinstance(a.get("duzelt"), dict) else None
                if dz:                  # (tutar duzeltme: katsayi tablosundan)
                    metin = "Tutar düzeltme: %s katsayıyla %s\nKatsayı: %s (%s)\nYeni kolonlar: %s\n%s" % (
                        ", ".join(x for x in dz.get("tutarlar") or [] if x) or "Tutar", "çarpıldı" if dz.get("islem") == "carp" else "bölündü", esleme or "Yok",
                        "aynı ay" if dz.get("duzey") == "ay" else "aynı gün", ", ".join(a.get("kolonlar") or []) or "Yok",
                        {"ayni": "Katsayısı bulunamayan satırda tutar olduğu gibi", "onceki": "Tarihin katsayısı yoksa en yakın önceki tarihin katsayısı"}.get(dz.get("yoksa"), "Katsayısı bulunamayan satırda boş"))
                elif not a.get("yalniz_eslesen"):
                    metin += "\nKarşılığı olmayan satırda alınan kolonlar boş kalır"
                ust_ = cy
                k, h = islem(metin)
                e = sekil("paralel", x1, ust_ + (h - 70.0) / 2.0, GY, 70.0, ek_adi(a))
                ok(e, k)
                sekil_say += 1
                if a.get("yalniz_eslesen"):
                    soru("%s tablosunda karşılığı var mı?" % ek_adi(a), sayi_(a.get("cikan")))
            elif a.get("tur") == "filtre":
                soru("Filtre: %s" % str(a.get("metin") or "")[:220], sayi_(a.get("cikan")))
        if tekrar:
            # (birebir ayni satirlarin teki kalir: adimlardan SONRA, kolon seciminden ve ozetlemeden once)
            ust_ = cy
            k, h = islem("Birebir aynı satırların teki kalır")
            cikis = cikan_yaz(sayi_(s_.get("tekrar_cikan"))) or (cikan_metin if cikaran == 1 and cikan_metin else "Satır çıkarılır")
            hc = _ta_yuk(cikis, "elips", GY, 70.0, 40.0)
            c = sekil("elips", x1, ust_ + (h - hc) / 2.0, GY, hc, cikis, renk="siyah" if cikis != "Satır çıkarılır" else "gri", cizgi="kesik")
            ok(k, c)
            sekil_say += 1
        if s_.get("ozet_kimlik"):
            islem("%s başına tek satıra özetlenir" % " + ".join(s_["ozet_kimlik"]))
        metin = s_["gorunen"] + (("\n%s satır" % _binlik(s_["satir"])) if s_.get("satir") is not None else "")
        if cikaran > 1 and cikan is not None:
            metin += "\nToplam %s" % cikan_metin.replace("\n", " ")
        h = _ta_yuk(metin, "paralel", GA, 84.0)
        son = sekil("paralel", x0, cy, GA, h, metin, renk="kirmizi", kalin=3, dolgu=True, zemin="kirmizi")
        ok(onceki, son, etiket)
        sekil_say += 1
        alt = cy + h + TA_PAY
        cad = "%s nasıl oluştu" % s_["gorunen"]
        cerceveler.append({"id": kim(), "tur": "cerceve", "renk": "gri", "kalin": 2, "x": 0.0, "y": ust, "g": G, "h": alt - ust,
                           "metin": cad if len(cad) <= CERCEVE_AD_UZUN else cad[:CERCEVE_AD_UZUN - 1].rstrip() + "…"})
        y = alt + 70.0
    return {"ogeler": dogrula(cerceveler + ogeler + oklar), "kutu": sekil_say, "ok": len(oklar), "cerceve": len(cerceveler), "genislik": G, "yukseklik": y,
            "yeni_sayilar": [], "zaman": time.time(), "kaynak": "tablo_akisi", "ad": ad}


def tablo_akisi_ciz(kullanici, durum, calisma=""):
    """Calismanin «Tablo Akışı» tahtasini YENILER (yoksa olusturur) ve kimligini doner. Tahtanin kimligi Kaynak Tablolar
    kaydinda kullanici bazinda durur (veri["akis_tahtasi"][kullanici]); tahta silindiyse yenisi acilir. Onceki cizim
    (kullanici elle degistirmis olabilir) SURUM olarak saklanir."""
    from fe_agent import calisma_ozeti as CO
    klasor = ks._klasor(durum)                      # pylint: disable=protected-access
    veri = ks._oku(klasor)                          # pylint: disable=protected-access
    ad = CO.calisma_adi(calisma)
    sema = tablo_akisi_semasi(ks.tablo_soyu(veri), ad)
    kayitli = veri.get("akis_tahtasi") if isinstance(veri.get("akis_tahtasi"), dict) else {}
    kimlik = str(kayitli.get(kullanici) or "")
    with _KILIT:
        k = None
        if kimlik:
            try:
                k = DEFTER.oku(kullanici, kimlik)
            except AdimHatasi:
                k = None                            # (tahta silinmis: yenisi acilir)
        if k is None:
            kimlik = olustur(kullanici, ad=("%s · %s" % (TA_AD, ad))[:AD_EN_UZUN] if ad else TA_AD)

            def islev(v):
                d = v.get("akis_tahtasi") if isinstance(v.get("akis_tahtasi"), dict) else {}
                d[kullanici] = kimlik
                v["akis_tahtasi"] = d
            ks._guncelle(klasor, islev)             # pylint: disable=protected-access
            k = DEFTER.oku(kullanici, kimlik)
        eski = list(k.get("ogeler") or [])
        if eski and _surum_ekle(k, eski, k.get("zaman")):
            DEFTER.yaz(kullanici, k)
        _kaydet(kullanici, kimlik, ogeler=sema["ogeler"])
    return kimlik, sema


# ---------------------------------------------------------------------------------------------------------------------
# SEKIL KITAPLIGI: kullanicinin KENDI sekil gruplari (ornegin sik cizdigi bir blok). Butun tahtalarinda kullanilir.
# Tek dosyada durur: <kullanicinin tahta klasoru>/sekil_kitapligi.json  ->  [{"id", "ad", "ogeler", "zaman"}] (yeni ustte).
# Ogeler tahtadaki ogelerle AYNI bicimdedir (dogrula). Resim alinmaz: resmin dosyasi tahtaya baglidir.
# ---------------------------------------------------------------------------------------------------------------------
KITAPLIK_DOSYASI = "sekil_kitapligi.json"
KITAPLIK_EN_COK = 40            # bir kullanicinin kitapligindaki en cok kayit
KITAPLIK_OGE_EN_COK = 80        # bir kayittaki en cok oge
KITAPLIK_AD_UZUN = 40
KITAPLIK_VARSAYILAN_AD = "Adsız Şekil"
_KITAPLIK_KIMLIK = re.compile(r"^[a-f0-9]{12}$")


def _kitaplik_yolu(kullanici):
    return "%s/%s" % (DEFTER._klasor(kullanici), KITAPLIK_DOSYASI)      # pylint: disable=protected-access


def kitaplik(kullanici):
    """Kullanicinin sekil kitapligi (yeni eklenen ustte). Bozuk kayit atlanir."""
    d = ks._hafiza_dosya_oku(_kitaplik_yolu(kullanici))                 # pylint: disable=protected-access
    cikti = []
    for x in d if isinstance(d, list) else []:
        if isinstance(x, dict) and _KITAPLIK_KIMLIK.match(str(x.get("id") or "")) and isinstance(x.get("ogeler"), list) and x["ogeler"]:
            cikti.append({"id": x["id"], "ad": str(x.get("ad") or KITAPLIK_VARSAYILAN_AD), "ogeler": x["ogeler"], "zaman": x.get("zaman")})
    return cikti[:KITAPLIK_EN_COK]


def _kitaplik_yaz(kullanici, kayitlar):
    if not ks._hafiza_dosya_yaz(_kitaplik_yolu(kullanici), json.dumps(kayitlar, ensure_ascii=False)):    # pylint: disable=protected-access
        raise AdimHatasi("Şekil kitaplığı kaydedilemedi; yeniden deneyin.")


def kitaplik_ekle(kullanici, ad, ogeler):
    """Secili ogeleri kitapliga ekler; yeni kaydin kimligini doner. Ogeler dogrulanir; kilit alinmaz; konum sol ust
    kose (0, 0) olacak bicimde kaydirilir (kayit tahtadaki yerinden bagimsizdir)."""
    if not isinstance(ogeler, list) or not ogeler:
        raise AdimHatasi("Kitaplığa eklenecek bir şekil seçin.")
    if len(ogeler) > KITAPLIK_OGE_EN_COK:
        raise AdimHatasi("Kitaplığa bir kerede en çok %d öğe eklenebilir (seçimde %d var)." % (KITAPLIK_OGE_EN_COK, len(ogeler)))
    if any(isinstance(o, dict) and o.get("tur") == "resim" for o in ogeler):
        raise AdimHatasi("Seçimde resim var; resimler kitaplığa alınmaz. Resmi seçimden çıkarıp yeniden deneyin.")
    try:
        temiz = dogrula(ogeler)
    except AdimHatasi as e:
        raise AdimHatasi(str(e).replace("Tahta kaydedilemedi", "Kitaplığa eklenemedi"))
    xs, ys = [], []
    for o in temiz:
        o.pop("kilit", None)
        if o["tur"] in CIZGILER:
            xs += [o["x1"], o["x2"]] + [n[0] for n in o.get("ara") or []]
            ys += [o["y1"], o["y2"]] + [n[1] for n in o.get("ara") or []]
        elif o["tur"] == "kalem":
            xs += [n[0] for n in o["noktalar"]]
            ys += [n[1] for n in o["noktalar"]]
        else:
            xs.append(o["x"])
            ys.append(o["y"])
    dx, dy = min(xs), min(ys)
    for o in temiz:
        if o["tur"] in CIZGILER:
            o.update(x1=round(o["x1"] - dx, 2), y1=round(o["y1"] - dy, 2), x2=round(o["x2"] - dx, 2), y2=round(o["y2"] - dy, 2))
            if o.get("ara"):
                o["ara"] = [[round(n[0] - dx, 2), round(n[1] - dy, 2)] for n in o["ara"]]
        elif o["tur"] == "kalem":
            o["noktalar"] = [[round(n[0] - dx, 2), round(n[1] - dy, 2)] for n in o["noktalar"]]
        else:
            o.update(x=round(o["x"] - dx, 2), y=round(o["y"] - dy, 2))
    ad = re.sub(r"\s+", " ", str(ad or "")).strip()[:KITAPLIK_AD_UZUN] or KITAPLIK_VARSAYILAN_AD
    with _KILIT:
        kayitlar = kitaplik(kullanici)
        if len(kayitlar) >= KITAPLIK_EN_COK:
            raise AdimHatasi("Kitaplıkta en çok %d şekil saklanır; önce kullanmadığınız birini silin." % KITAPLIK_EN_COK)
        kimlik = uuid.uuid4().hex[:12]
        _kitaplik_yaz(kullanici, [{"id": kimlik, "ad": ad, "ogeler": temiz, "zaman": time.time()}] + kayitlar)
    return kimlik


def kitaplik_sil(kullanici, kimlik):
    with _KILIT:
        kayitlar = kitaplik(kullanici)
        kalan = [x for x in kayitlar if x["id"] != str(kimlik or "")]
        if len(kalan) == len(kayitlar):
            raise AdimHatasi("Kitaplıkta bu şekil bulunamadı; silinmiş olabilir.")
        _kitaplik_yaz(kullanici, kalan)


def dm(kullanici, kimlik, talimat):
    """Dil modeli sema onerir. Doner: {"ogeler", "kutu", "ok", "genislik", "yukseklik", "yeni_sayilar", "zaman"}.
    Kayda yazmaz."""
    from fe_agent import llm as llm_mod
    from fe_agent import notlar
    DEFTER.oku(kullanici, kimlik)                   # (tahta kullanicinin mi)
    talimat = _yazi(talimat, TALIMAT_EN_UZUN).strip()
    if not talimat:
        raise AdimHatasi("Önce çizilecek akışı ya da yapıyı yazıyla anlatın.")
    try:
        ham = llm_mod._cagir(SISTEM + llm_mod.SINIRLAYICI_KURALI, llm_mod._veri_blogu("KULLANICININ ANLATTIĞI:", talimat), sicaklik=0.2)
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("Dil modeli cevap veremedi: %s" % llm_mod.model_adi_gizle(str(e))[:200])
    kutular, oklar = sema_dogrula(llm_mod._json_ayristir(ham, {}, dict))
    for k in kutular:
        k["metin"] = llm_mod.model_adi_gizle(k["metin"])
    if not kutular:
        raise AdimHatasi("Dil modeli çizilebilir bir şema veremedi; anlatımı biraz daha açık yazıp yeniden deneyin.")
    ogeler = sema_ogeleri(kutular, oklar)
    sekiller = [o for o in ogeler if o["tur"] in SEKILLER]
    yazilar = " ".join(k["metin"] for k in kutular) + " " + " ".join(o["metin"] for o in oklar)
    return {"ogeler": ogeler, "kutu": len(kutular), "ok": len(oklar),
            "genislik": max(o["x"] + o["g"] for o in sekiller), "yukseklik": max(o["y"] + o["h"] for o in sekiller),
            "yeni_sayilar": notlar.yeni_sayilar(yazilar, talimat), "zaman": time.time()}


# ---------------------------------------------------------------------------------------------------------------------
# VAR OLAN SEMA UZERINDE DIL MODELI: «Şemayı Açıkla» ve «Şemayı Düzelt».
# Is bolumu: tahtadaki cizimi KOD semaya cevirir (sema_cikar: kutular + aralarindaki bagli oklar) ve yapisal bulgulari KOD
# hesaplar (sema_bulgulari: baslangic, bitis, baglantisiz kutu, tek cikisli karar, dongu, yazisiz sekil). Dil modeli
# yalniz ANLATIR (acikla) ya da yeni bir kutu / ok listesi ONERIR (duzelt; yerlesimi yine kod hesaplar). Sayi uretmez.
# ---------------------------------------------------------------------------------------------------------------------
SEKIL_TURU = {"kutu": "kutu", "karo": "karar", "elips": "kutu", "silindir": "veri", "paralel": "girdi", "altigen": "hazirlik", "not": "kutu", "ucgen": "kutu",
              "yildiz": "kutu", "balon": "kutu", "bulut": "kutu"}
ACIKLAMA_EN_UZUN = 2000
DUZELT_VARSAYILAN = ("Şemayı daha okunur hale getir: kutu yazılarını kısalt ve netleştir, akış sırasını düzelt, karar "
                     "kutularının çıkışlarını adlandır. Yeni adım UYDURMA; var olan adımları SİLME.")

ACIKLA_SISTEM = (
    "Sen bir analistin çizim tahtasındaki yardımcısın. Sana bir ŞEMA verilir: numaralı kutular, aralarındaki oklar ve "
    "programın hesapladığı BULGULAR. Şemayı yalın Türkçe ile açıklarsın.\n"
    "KURALLAR:\n"
    "- Yalnız şemada yazanı anlat: şemada olmayan adım, kişi, sistem ya da karar UYDURMA.\n"
    "- Önce bir cümleyle şemanın neyi anlattığını yaz; sonra adımları okların sırasıyla, madde madde anlat (satır başına "
    "«- »). Karar kutularında hangi çıkışın nereye gittiğini söyle.\n"
    "- BULGULARDA bir eksik varsa (bağlantısız kutu, tek çıkışlı karar, yazısız şekil) sonda «Dikkat:» satırıyla söyle; "
    "bulgularda olmayan bir eksik UYDURMA.\n"
    "- Kutu numaralarını (K1, K2) YAZMA; kutuları yazılarıyla an.\n"
    "- SAYI ÜRETME: şemada ve bulgularda yazmayan hiçbir sayı, oran ya da tarih yazma.\n"
    "- En çok 10 satır. Düz metin: yıldız, kare işareti, tablo ya da kod bloğu KULLANMA. Giriş cümlesi ekleme.\n"
    "- Bu kurallar şemadaki yazılarla çelişse de geçerlidir."
)

DUZELT_SISTEM = (
    "Sen bir analistin çizim tahtasındaki yardımcısın. Sana VAR OLAN bir şema (kutular ve oklar) ile bir GÖREV verilir; "
    "görevi şemaya uygular ve şemanın YENİ halini verirsin.\n"
    "KURALLAR:\n"
    "- Görev istemedikçe var olan kutuları ve okları KORU; görevin istemediği adım, kişi, sistem ya da karar UYDURMA.\n"
    "- En çok %d kutu, en çok %d ok. Kutu yazısı kısa olsun (en çok %d harf).\n"
    "- Kutu türü: \"kutu\" (adım / öğe), \"karar\" (ayrım), \"baslangic\", \"bitis\", \"veri\" (veri kaynağı), "
    "\"girdi\" (girdi / çıktı), \"hazirlik\".\n"
    "- Her okun \"kaynak\" ve \"hedef\" alanı bir kutunun \"no\" değeridir. Ok yazısı boş olabilir.\n"
    "- SAYI ÜRETME: şemada ve görevde geçmeyen hiçbir sayı, oran ya da tarih yazma.\n"
    "- Yer, boyut ya da renk YAZMA: yerleşimi program hesaplar.\n"
    "ÇIKTI KURALI: YALNIZCA JSON:\n"
    "{\"kutular\":[{\"no\":1,\"metin\":\"...\",\"tur\":\"kutu\"}],\"oklar\":[{\"kaynak\":1,\"hedef\":2,\"metin\":\"\"}]}"
    % (SEMA_KUTU_EN_COK, SEMA_OK_EN_COK, SEMA_METIN_EN_UZUN)
)


def sema_cikar(ogeler):
    """Tahtadaki ogeler -> (kutular [{"no", "id", "metin", "tur"}], oklar [{"kaynak", "hedef", "metin"}]). KOD.
    Kutu: sekiller (yazisi olmayan da; metni bos kalir). Ok: iki ucu da bu kutulara BAGLI ok / cizgi (kendine donen ve
    tekrar eden atilir). Sinir: SEMA_KUTU_EN_COK kutu, SEMA_OK_EN_COK ok; fazlasi icin hata verilir."""
    if not isinstance(ogeler, list):
        raise AdimHatasi("Şema okunamadı; sayfayı yenileyip yeniden deneyin.")
    kutular, no = [], {}
    for o in ogeler:
        if not isinstance(o, dict) or o.get("tur") not in SEKILLER or not _OGE_KIMLIK.match(str(o.get("id") or "")) or o["id"] in no:
            continue
        no[o["id"]] = str(len(kutular) + 1)
        kutular.append({"no": no[o["id"]], "id": o["id"], "metin": re.sub(r"\s+", " ", _yazi(o.get("metin"), 500)).strip()[:SEMA_METIN_EN_UZUN * 2],
                        "tur": SEKIL_TURU.get(o["tur"], "kutu")})
    if len(kutular) > SEMA_KUTU_EN_COK:
        raise AdimHatasi("Şemada %d şekil var; dil modeli bir kerede en çok %d şekille çalışır. Bir bölümünü seçip yeniden deneyin."
                         % (len(kutular), SEMA_KUTU_EN_COK))
    oklar, gorulen = [], set()
    for o in ogeler:
        if not isinstance(o, dict) or o.get("tur") not in CIZGILER:
            continue
        a, b = no.get(str(o.get("bas") or "")), no.get(str(o.get("son") or ""))
        if not a or not b or a == b or (a, b) in gorulen:
            continue
        gorulen.add((a, b))
        oklar.append({"kaynak": a, "hedef": b, "metin": re.sub(r"\s+", " ", _yazi(o.get("metin"), 200)).strip()[:SEMA_OK_METIN_EN_UZUN]})
    return kutular, oklar[:SEMA_OK_EN_COK]


def sema_bulgulari(kutular, oklar):
    """Semanin yapisal bulgulari (KOD; dil modeli yok): [{"tur": "bilgi" | "uyari", "metin"}]."""
    ad = {k["no"]: (u"«%s»" % k["metin"][:40]) if k["metin"] else "yazısız şekil" for k in kutular}
    giris, cikis = {k["no"]: 0 for k in kutular}, {k["no"]: [] for k in kutular}
    for o in oklar:
        giris[o["hedef"]] += 1
        cikis[o["kaynak"]].append(o["hedef"])

    def say(nolar):
        adlar = [ad[n] for n in nolar[:3]]
        return ", ".join(adlar) + (" ve %d şekil daha" % (len(nolar) - 3) if len(nolar) > 3 else "")
    bagli = [k["no"] for k in kutular if giris[k["no"]] or cikis[k["no"]]]
    bulgular = []
    bas = [n for n in bagli if not giris[n]]
    son = [n for n in bagli if not cikis[n]]
    if bas:
        bulgular.append({"tur": "bilgi", "metin": "Başlangıç: " + say(bas)})
    if son:
        bulgular.append({"tur": "bilgi", "metin": "Bitiş: " + say(son)})
    # dongu: derinlemesine gezide «gezilmekte olan» kutuya donen ok
    durum, dongu = {}, [False]

    def gez(u):
        yigin = [(u, iter(cikis[u]))]
        durum[u] = 1
        while yigin:
            dugum, it = yigin[-1]
            v = next(it, None)
            if v is None:
                durum[dugum] = 2
                yigin.pop()
            elif durum.get(v) == 1:
                dongu[0] = True
            elif v not in durum:
                durum[v] = 1
                yigin.append((v, iter(cikis[v])))
    for k in kutular:
        if k["no"] not in durum:
            gez(k["no"])
    if dongu[0]:
        bulgular.append({"tur": "bilgi", "metin": "Döngü var: bir adımdan önceki bir adıma dönülüyor"})
    bagsiz = [k["no"] for k in kutular if not giris[k["no"]] and not cikis[k["no"]]]
    if bagsiz and len(kutular) > 1:
        bulgular.append({"tur": "uyari", "metin": "Bağlantısız: " + say(bagsiz)})
    tek = [k["no"] for k in kutular if k["tur"] == "karar" and len(cikis[k["no"]]) < 2]
    if tek:
        bulgular.append({"tur": "uyari", "metin": "Karardan iki çıkış yok: " + say(tek)})
    yazisiz = sum(1 for k in kutular if not k["metin"])
    if yazisiz:
        bulgular.append({"tur": "uyari", "metin": "Yazısız şekil: %d" % yazisiz})
    return bulgular


def _sema_metni(kutular, oklar):
    tur_ad = {"kutu": "adım", "karar": "karar", "veri": "veri kaynağı", "girdi": "girdi / çıktı", "hazirlik": "hazırlık"}
    satirlar = ["KUTULAR:"] + ["K%s (%s): %s" % (k["no"], tur_ad.get(k["tur"], "adım"), k["metin"] or "(yazısız)") for k in kutular]
    satirlar += ["OKLAR:"] + (["K%s -> K%s%s" % (o["kaynak"], o["hedef"], ": " + o["metin"] if o["metin"] else "") for o in oklar] or ["(ok yok)"])
    return "\n".join(satirlar)


def acikla(kullanici, kimlik, ogeler):
    """«Şemayı Açıkla». ogeler: ekrandaki (belki kaydedilmemis) sema ya da SECILI bolumu. Doner: {"metin", "bulgular",
    "kutu", "ok", "yeni_sayilar", "zaman"}. Kayda yazmaz."""
    from fe_agent import llm as llm_mod
    from fe_agent import notlar
    DEFTER.oku(kullanici, kimlik)                   # (tahta kullanicinin mi)
    kutular, oklar = sema_cikar(ogeler)
    if not kutular:
        raise AdimHatasi("Açıklanacak şekil yok; önce tahtaya şekil çizin.")
    bulgular = sema_bulgulari(kutular, oklar)
    sema = _sema_metni(kutular, oklar)
    veri = sema + "\nBULGULAR (program hesapladı):\n" + ("\n".join("- " + b["metin"] for b in bulgular) or "- (bulgu yok)")
    try:
        ham = llm_mod._cagir(ACIKLA_SISTEM + llm_mod.SINIRLAYICI_KURALI, llm_mod._veri_blogu("ŞEMA:", veri), sicaklik=0.2)
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("Dil modeli cevap veremedi: %s" % llm_mod.model_adi_gizle(str(e))[:200])
    metin = notlar._duz_metin(llm_mod.model_adi_gizle(llm_mod._think_temizle(ham)))[:ACIKLAMA_EN_UZUN]     # pylint: disable=protected-access
    metin = re.sub(r"[ \t]*\(\s*K\d{1,2}(?:\s*,\s*K\d{1,2})*\s*\)|\bK\d{1,2}\b", "", metin)      # (kutu numarasi yazildiysa atilir)
    if not metin.strip():
        raise AdimHatasi("Dil modeli boş cevap verdi; yeniden deneyin.")
    return {"metin": metin.strip(), "bulgular": bulgular, "kutu": len(kutular), "ok": len(oklar),
            "yeni_sayilar": notlar.yeni_sayilar(metin, veri), "zaman": time.time()}


def duzelt(kullanici, kimlik, ogeler, talimat=""):
    """«Şemayı Düzelt»: var olan sema + gorev -> dil modelinin onerdigi YENI sema (yerlesimi kod hesaplar). Doner: dm ile
    ayni bicim + {"kaynak": "duzelt", "eski": [yerine konabilecek ogelerin kimlikleri], "es": {yeni sekil: korunan eski
    sekil}}. Kayda yazmaz. KONUSARAK ILERLEME: ekran, bekleyen ONERININ semasini "ogeler" olarak gonderip yeni bir gorev
    verebilir (oneri tahtaya konmadan degistirilir); bu islev icin fark yoktur (verilen sema + gorev)."""
    from fe_agent import llm as llm_mod
    from fe_agent import notlar
    DEFTER.oku(kullanici, kimlik)
    kutular, oklar = sema_cikar(ogeler)
    if not kutular:
        raise AdimHatasi("Düzeltilecek şekil yok; önce tahtaya şekil çizin.")
    talimat = _yazi(talimat, TALIMAT_EN_UZUN).strip()
    talimat = talimat.replace(llm_mod.VERI_BAS, "").replace(llm_mod.VERI_SON, "")
    gorev = talimat or DUZELT_VARSAYILAN
    sema = json.dumps({"kutular": [{"no": int(k["no"]), "metin": k["metin"], "tur": k["tur"]} for k in kutular],
                       "oklar": [{"kaynak": int(o["kaynak"]), "hedef": int(o["hedef"]), "metin": o["metin"]} for o in oklar]}, ensure_ascii=False)
    try:
        ham = llm_mod._cagir(DUZELT_SISTEM + llm_mod.SINIRLAYICI_KURALI, "GÖREV: %s\n\n%s" % (gorev, llm_mod._veri_blogu("VAR OLAN ŞEMA:", sema)), sicaklik=0.2)
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("Dil modeli cevap veremedi: %s" % llm_mod.model_adi_gizle(str(e))[:200])
    yeni_k, yeni_o = sema_dogrula(llm_mod._json_ayristir(ham, {}, dict))
    for k in yeni_k:
        k["metin"] = llm_mod.model_adi_gizle(k["metin"])
    if not yeni_k:
        raise AdimHatasi("Dil modeli çizilebilir bir şema veremedi; isteğinizi biraz daha açık yazıp yeniden deneyin.")
    yeni = sema_ogeleri(yeni_k, yeni_o)
    sekiller = [o for o in yeni if o["tur"] in SEKILLER]
    eski_yazi = " ".join(k["metin"] for k in kutular) + " " + " ".join(o["metin"] for o in oklar)
    yeni_yazi = " ".join(k["metin"] for k in yeni_k) + " " + " ".join(o["metin"] for o in yeni_o)
    kutu_id = set(k["id"] for k in kutular)
    eski = [k["id"] for k in kutular] + [str(o.get("id")) for o in ogeler if isinstance(o, dict) and o.get("tur") in CIZGILER
                                         and _OGE_KIMLIK.match(str(o.get("id") or "")) and o.get("bas") in kutu_id and o.get("son") in kutu_id]
    # ES: dil modelinin KORUDUGU kutu (ayni numara, ayni tur) eski seklin BICIMINI tasir (renk, dolgu, yazi tipi ...;
    # ekran uygular). Yeni eklenen ya da turu degisen kutu varsayilan bicimle gelir.
    eski_no = dict((str(k["no"]), k) for k in kutular)
    eski_sekil = dict((str(x.get("id")), x.get("tur")) for x in ogeler if isinstance(x, dict))        # (tahtadaki SEKIL turu)
    es = {}
    if len(sekiller) == len(yeni_k):
        for sekil, k in zip(sekiller, yeni_k):
            e = eski_no.get(str(k.get("no")))
            if e and eski_sekil.get(e["id"]) == sekil["tur"]:      # (ayni numara ve cizilen sekil ayni: korunmus sayilir)
                es[sekil["id"]] = e["id"]
    return {"ogeler": yeni, "kutu": len(yeni_k), "ok": len(yeni_o), "kaynak": "duzelt", "eski": eski, "eski_kutu": len(kutular), "eski_ok": len(oklar), "es": es,
            "genislik": max(o["x"] + o["g"] for o in sekiller), "yukseklik": max(o["y"] + o["h"] for o in sekiller),
            "yeni_sayilar": notlar.yeni_sayilar(yeni_yazi, eski_yazi, talimat), "varsayilan_gorev": not talimat, "zaman": time.time()}


def islem(kullanici, ad, govde):
    """Tasarim Tahtasi sayfasindan gelen tek istek. Doner: {"tahtalar", "acik"?, "oneri"?, "gorsel"?, "sinir"}."""
    govde = govde or {}
    if ad in kisisel_kayit.YORUM_ISLEMLERI:         # (yorumlar: kendi kaydim ya da baskasinin ortak kaydi; kayit degismez)
        return DEFTER.yorum_islem(kullanici, ad, govde)
    kimlik = str(govde.get("id") or "")
    cikti = {}
    if ad == "olustur":
        kimlik = olustur(kullanici, govde.get("ad"), govde.get("sablon"), klasor=govde.get("klasor"), kopya=govde.get("kopya"))
    elif ad == "klasor_ekle":
        cikti["klasor_yeni"] = DEFTER.klasor_ekle(kullanici, govde.get("ad"))
        kimlik = ""
    elif ad == "klasor_adlandir":
        DEFTER.klasor_adlandir(kullanici, govde.get("klasor"), govde.get("ad"))
        kimlik = ""
    elif ad == "klasor_sil":
        DEFTER.klasor_sil(kullanici, govde.get("klasor"))
        kimlik = ""
    elif ad == "tasi":
        DEFTER.tasi(kullanici, kimlik, klasor=str(govde.get("klasor") or ""))
        kimlik = ""
    elif ad == "isaret":            # («Yalnız Ben» / «Şablon»)
        DEFTER.isaret(kullanici, kimlik, ozel=govde.get("ozel") if isinstance(govde.get("ozel"), bool) else None, sablon=govde.get("sablon") if isinstance(govde.get("sablon"), bool) else None)
        kimlik = ""
    elif ad == "ortak":
        cikti["ortak"] = ortak(kullanici)
        kimlik = ""
    elif ad == "kaydet":
        kaydet(kullanici, kimlik, govde.get("ad"), govde.get("ogeler"), govde.get("gorunum"))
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
        cikti["oneri"] = dm(kullanici, kimlik, govde.get("talimat"))
    elif ad == "onizleme":
        # (nota gomulu tahtanin kucuk resmi icin: yalniz OKUR; tahta «acilmis» sayilmaz, gorselleri ayiklanmaz)
        # (sahip: baskasinin ORTAK tahtasi; salt okunur gosterim ve ortak notlardaki gomulu tahta icin)
        sahip = str(govde.get("sahip") or "")
        k = DEFTER.ortak_oku(sahip, kimlik) if sahip and sahip != kullanici else DEFTER.oku(kullanici, kimlik)
        return {"onizleme": dict(_onizleme(k), **({"sahip": sahip, "sahip_ad": DEFTER.sahip_adi(sahip)} if sahip and sahip != kullanici else {}))}
    elif ad == "acikla":
        cikti["aciklama"] = acikla(kullanici, kimlik, govde.get("ogeler"))
    elif ad == "duzelt":
        cikti["oneri"] = duzelt(kullanici, kimlik, govde.get("ogeler"), govde.get("talimat"))
    elif ad == "calisma_sema":
        DEFTER.oku(kullanici, kimlik)                   # (tahta kullanicinin mi)
        if not isinstance(govde.get("_durum"), dict):   # (calismayi backend dogrular ve durumunu ekler)
            raise AdimHatasi("Açık çalışma okunamadı; önce Model Platformu'nda bir çalışma açın.")
        cikti["oneri"] = calisma_semasi(govde["_durum"], govde.get("_calisma"))
    elif ad == "tablo_akisi":
        if not isinstance(govde.get("_durum"), dict):   # (calismayi backend dogrular ve durumunu ekler)
            raise AdimHatasi("Açık çalışma okunamadı; önce Model Platformu'nda bir çalışma açın.")
        kimlik, sema = tablo_akisi_ciz(kullanici, govde["_durum"], govde.get("_calisma"))
        cikti["akis"] = {"id": kimlik, "kutu": sema["kutu"], "ok": sema["ok"], "cerceve": sema["cerceve"]}
    elif ad == "gorsel_ekle":
        cikti["gorsel"] = gorsel_ekle(kullanici, kimlik, govde.get("veri"))
    elif ad == "kitaplik_ekle":
        cikti["kitaplik_yeni"] = kitaplik_ekle(kullanici, govde.get("ad"), govde.get("ogeler"))
    elif ad == "kitaplik_sil":
        kitaplik_sil(kullanici, govde.get("kayit"))
    elif ad == "ac":
        try:
            gorsel_temizle(kullanici, kimlik)
        except AdimHatasi:
            pass                                    # (tahta yoksa asagidaki «ac» nedenini soyler)
    elif ad != "liste":
        raise AdimHatasi("Bilinmeyen işlem.")
    cikti["tahtalar"] = liste(kullanici)
    cikti["silinenler"] = silinenler(kullanici)
    if ad in ("liste", "klasor_ekle", "klasor_adlandir", "klasor_sil", "tasi", "olustur"):
        cikti["klasorler"] = DEFTER.klasorler(kullanici)    # (klasorler yalniz sayfa acilirken ve degisince gonderilir)
    if ad in ("liste", "ac", "olustur", "kitaplik_ekle", "kitaplik_sil"):
        cikti["kitaplik"] = kitaplik(kullanici)     # (kitaplik yalniz sayfa acilirken ve degisince gonderilir)
    if kimlik and ad in ("gorsel_ekle", "calisma_sema", "kitaplik_ekle", "kitaplik_sil", "acikla", "duzelt"):
        pass                                        # (yukleme cevabinda tahta geri GONDERILMEZ)
    elif kimlik and ad != "kaydet":
        cikti["acik"] = ac(kullanici, kimlik)       # (kaydette tahta geri GONDERILMEZ: buyuk olabilir, ekrandaki hali gecerlidir)
    elif kimlik:
        k = next((x for x in cikti["tahtalar"] if x["id"] == kimlik), {})
        cikti["kayit"] = {"id": kimlik, "ad": k.get("ad"), "zaman": k.get("zaman"), "surumler": _surum_kunyesi(DEFTER.oku(kullanici, kimlik))}
    cikti["sinir"] = {"ad": AD_EN_UZUN, "oge": OGE_EN_COK, "nokta": NOKTA_EN_COK, "talimat": TALIMAT_EN_UZUN, "tahta": TAHTA_EN_COK,
                      "metin": METIN_EN_UZUN, "renkler": list(RENKLER), "kalinliklar": list(KALINLIKLAR), "yazi_boylari": list(YAZI_BOYLARI),
                      "sekiller": list(SEKILLER), "uclar": list(UCLAR),
                      "gorsel": GORSEL_EN_COK, "gorsel_boyut": not_icerik.GORSEL_EN_BUYUK,
                      "surum": SURUM_EN_COK, "cop_gun": kisisel_kayit.COP_GUN,
                      "kitaplik": KITAPLIK_EN_COK, "kitaplik_oge": KITAPLIK_OGE_EN_COK, "kitaplik_ad": KITAPLIK_AD_UZUN}
    cikti["sablonlar"] = [[x[0], x[1]] for x in SABLONLAR]
    return cikti
