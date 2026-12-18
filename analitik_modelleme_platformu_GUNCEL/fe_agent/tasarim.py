# -*- coding: utf-8 -*-
"""fe_agent/tasarim.py - TASARIM TAHTASI sayfasi: kullanicinin serbest cizim tahtalari; istenirse dil modeli sema onerir.

NE
  Tahta = ad + OGELER (cizilen sekiller) + gorunum (kaydirma / yakinlastirma). Kullaniciya ozeldir, calismadan
  bagimsizdir (fe_agent/kisisel_kayit.py). Ekran her degisikligi kendiliginden kaydeder (kaydet). Cizimi ON YUZ yapar
  (app.js: TASARIM TAHTASI; dis kutuphane yok); burasi yalniz DOGRULAR ve SAKLAR.

OGE (dogrula): {"id", "tur", "renk", "kalin", ...}
  SEKILLER            : x, y, g, h, metin, dolgu          (kutu, elips, karo, ucgen, silindir, paralel, altigen, not;
                                                            metin ortada)
  yazi                : x, y, metin, boy                   (serbest yazi; boy: punto)
  ok / cizgi          : x1, y1, x2, y2, bas, son, metin    (bas / son: ucun BAGLI oldugu sekillerin kimligi ya da "";
                                                            bagli uc sekille birlikte tasinir; on yuz cizerken hesaplar)
  kalem               : noktalar [[x, y], ...]             (serbest cizim)
  Taninmayan tur, bozuk sayi ya da sinir disi deger ATILMAZ: istek REDDEDILIR (kayit sessizce eksilmesin).
  BICIM (istege bagli; VARSAYILAN degerdeyse kayda YAZILMAZ, boylece eski tahtalar oldugu gibi kalir):
    aci (donme, radyan), opak (10-100), kilit, grup (ayni gruptaki ogeler birlikte secilir), tarz (0 duz, 1 el cizimi,
    2 karalama), cizgi (kesik / nokta), tohum (el cizimi titremesinin tohumu: cizim her seferinde ayni ciksin),
    bag (baglanti: http / https), zemin (dolgu rengi), dolgu_tur (tarama / capraz / nokta), kose (keskin),
    yt (yazi tipi: el / kod), boy, hiza; ok / cizgide uc_bas, uc_son (ok ucu turu), egri (egri / dirsek), kavis.
    Bu alanlarda listede olmayan deger sessizce varsayilana doner (bicim, cizimin kendisi degildir).

DIL MODELI (dm): kullanici bir akisi / yapiyi yaziyla anlatir; dil modeli KUTULARI ve OKLARI JSON olarak verir
  ({"kutular": [{"no", "metin", "tur"}], "oklar": [{"kaynak", "hedef", "metin"}]}). Kod bunu dogrular (olmayan kutuya
  giden ok, kendine donen ok, tekrar atilir) ve YERLESIMI KOD hesaplar (yerlesim: katmanli, yukaridan asagi). Sonuc
  ONERIDIR: tahtaya kendiliginden cizilmez; ekranda sayilari gosterilir, kullanici «Tahtaya Ekle» der ya da vazgecer.
  Dil modeli sayi uretmez: kutu / ok yazilarinda kullanicinin yazisinda GECMEYEN sayi varsa kod listeler (yeni_sayilar).
"""
import json
import re
import time
import uuid

from fe_agent import hafiza_duzeni
from fe_agent import kisisel_kayit
from fe_agent.akis_durum import AdimHatasi

TAHTA_EN_COK = 200
AD_EN_UZUN = 80
OGE_EN_COK = 1500
NOKTA_EN_COK = 2000             # serbest cizimde bir ogedeki en cok nokta
METIN_EN_UZUN = {"kutu": 500, "elips": 500, "karo": 500, "ucgen": 500, "silindir": 500, "paralel": 500, "altigen": 500, "not": 1000,
                 "yazi": 2000, "ok": 200, "cizgi": 200}
KONUM_SINIRI = 200000.0         # koordinatlarin mutlak sinir degeri
BOYUT_EN_AZ = 4.0
KAYIT_EN_BUYUK = 3000000        # bir tahtanin JSON'u (harf)
TALIMAT_EN_UZUN = 2000
VARSAYILAN_AD = "Adsız Tahta"
SEKILLER = ("kutu", "elips", "karo", "ucgen", "silindir", "paralel", "altigen", "not")
CIZGILER = ("ok", "cizgi")
TURLER = SEKILLER + ("yazi",) + CIZGILER + ("kalem",)
RENKLER = ("siyah", "gri", "kirmizi", "mavi", "yesil", "sari", "turuncu", "mor", "pembe", "kahve", "turkuaz", "beyaz")
KALINLIKLAR = (1, 2, 4)
YAZI_BOYLARI = (12, 14, 18, 24, 32, 48)
UCLAR = ("yok", "ok", "acik", "nokta", "cubuk", "karo")      # ok: dolu ucgen; acik: iki cizgili (V) uc
_BAG = re.compile(r"^https?://[^\s\"'<>`]{1,2000}$", re.I)
_OGE_KIMLIK = re.compile(r"^[a-z0-9]{4,20}$")

# dil modelinin semasi
SEMA_KUTU_EN_COK = 24
SEMA_OK_EN_COK = 48
SEMA_METIN_EN_UZUN = 80
SEMA_OK_METIN_EN_UZUN = 30
SEMA_TURLER = {"kutu": "kutu", "karar": "karo", "baslangic": "elips", "bitis": "elips"}      # dil modelinin turu -> sekil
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


DEFTER = kisisel_kayit.Defter(hafiza_duzeni.TASARIM_BOLUMU, hafiza_duzeni.TASARIM_DIZINI, "Tahta", TAHTA_EN_COK, _ozet)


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
        secim("zemin", RENKLER)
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
        t = {"id": kimlik, "tur": tur, "renk": o.get("renk") if o.get("renk") in RENKLER else "siyah",
             "kalin": o.get("kalin") if o.get("kalin") in KALINLIKLAR else 2}
        if tur in SEKILLER:
            t.update(x=_sayi(o.get("x"), "x"), y=_sayi(o.get("y"), "y"), g=_sayi(o.get("g"), "genişlik", BOYUT_EN_AZ), h=_sayi(o.get("h"), "yükseklik", BOYUT_EN_AZ),
                     metin=_yazi(o.get("metin"), METIN_EN_UZUN[tur]), dolgu=bool(o.get("dolgu")))
        elif tur == "yazi":
            t.update(x=_sayi(o.get("x"), "x"), y=_sayi(o.get("y"), "y"), metin=_yazi(o.get("metin"), METIN_EN_UZUN[tur]),
                     boy=o.get("boy") if o.get("boy") in YAZI_BOYLARI else 18)
            t.pop("kalin")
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
        cikti.append(t)
    sekil = {t["id"] for t in cikti if t["tur"] in SEKILLER}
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
    return {"x": al("x", 0.0, -KONUM_SINIRI, KONUM_SINIRI), "y": al("y", 0.0, -KONUM_SINIRI, KONUM_SINIRI), "z": al("z", 1.0, 0.1, 4.0)}


# ===========================================================================
# KAYIT
# ===========================================================================
def liste(kullanici):
    """[{"id", "ad", "zaman", "oge"}], son degisen ustte."""
    return DEFTER.liste(kullanici)


def olustur(kullanici, ad=None):
    kayit = {"id": DEFTER.yeni_kimlik(), "ad": kisisel_kayit.temiz_ad(ad, AD_EN_UZUN, VARSAYILAN_AD), "ogeler": [], "gorunum": _gorunum(None), "olusturma": time.time()}
    return DEFTER.yaz(kullanici, kayit)["id"]


def ac(kullanici, kimlik):
    k = DEFTER.oku(kullanici, kimlik)
    return {"id": k["id"], "ad": k.get("ad") or VARSAYILAN_AD, "ogeler": list(k.get("ogeler") or []), "gorunum": _gorunum(k.get("gorunum")), "zaman": k.get("zaman")}


def kaydet(kullanici, kimlik, ad=None, ogeler=None, gorunum=None):
    """Yalniz verilen alanlar degisir. Hicbir sey degismediyse yazilmaz. gorunum tek basina degistiyse (kaydirma) de
    yazilir ama listedeki «son degisiklik» zamani ILERLEMEZ diye bir ayrim yapilmaz: tahta en son neredeyse orada acilir."""
    k = DEFTER.oku(kullanici, kimlik)
    yeni_ad = k.get("ad") if ad is None else kisisel_kayit.temiz_ad(ad, AD_EN_UZUN, VARSAYILAN_AD)
    yeni_oge = list(k.get("ogeler") or []) if ogeler is None else dogrula(ogeler)
    yeni_gor = _gorunum(k.get("gorunum")) if gorunum is None else _gorunum(gorunum)
    if yeni_ad == k.get("ad") and yeni_oge == list(k.get("ogeler") or []) and yeni_gor == _gorunum(k.get("gorunum")):
        return k
    k["ad"], k["ogeler"], k["gorunum"] = yeni_ad, yeni_oge, yeni_gor
    if len(json.dumps(k, ensure_ascii=False)) > KAYIT_EN_BUYUK:
        raise AdimHatasi("Tahta çok büyük; bir bölümünü başka tahtaya taşıyın (en çok serbest çizimler yer tutar).")
    return DEFTER.yaz(kullanici, k)


def sil(kullanici, kimlik):
    DEFTER.sil(kullanici, kimlik)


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
            h = KARO_H if tur[n] == "karar" else KUTU_H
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


def islem(kullanici, ad, govde):
    """Tasarim Tahtasi sayfasindan gelen tek istek. Doner: {"tahtalar", "acik"?, "oneri"?, "sinir"}."""
    govde = govde or {}
    kimlik = str(govde.get("id") or "")
    cikti = {}
    if ad == "olustur":
        kimlik = olustur(kullanici, govde.get("ad"))
    elif ad == "kaydet":
        kaydet(kullanici, kimlik, govde.get("ad"), govde.get("ogeler"), govde.get("gorunum"))
    elif ad == "sil":
        sil(kullanici, kimlik)
        kimlik = ""
    elif ad == "dm":
        cikti["oneri"] = dm(kullanici, kimlik, govde.get("talimat"))
    elif ad not in ("liste", "ac"):
        raise AdimHatasi("Bilinmeyen işlem.")
    cikti["tahtalar"] = liste(kullanici)
    if kimlik and ad != "kaydet":
        cikti["acik"] = ac(kullanici, kimlik)       # (kaydette tahta geri GONDERILMEZ: buyuk olabilir, ekrandaki hali gecerlidir)
    elif kimlik:
        k = next((x for x in cikti["tahtalar"] if x["id"] == kimlik), {})
        cikti["kayit"] = {"id": kimlik, "ad": k.get("ad"), "zaman": k.get("zaman")}
    cikti["sinir"] = {"ad": AD_EN_UZUN, "oge": OGE_EN_COK, "nokta": NOKTA_EN_COK, "talimat": TALIMAT_EN_UZUN, "tahta": TAHTA_EN_COK,
                      "metin": METIN_EN_UZUN, "renkler": list(RENKLER), "kalinliklar": list(KALINLIKLAR), "yazi_boylari": list(YAZI_BOYLARI),
                      "sekiller": list(SEKILLER), "uclar": list(UCLAR)}
    return cikti
