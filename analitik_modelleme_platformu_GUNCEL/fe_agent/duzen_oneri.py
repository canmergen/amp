# -*- coding: utf-8 -*-
"""fe_agent/duzen_oneri.py - DIL MODELININ DUZENLEME ONERISI (kaynak tablo basina).

Kullanici duzenlemeyi (hangi satirlar kalacak, hangi kolonlar cikacak, hangi yeni kolonlar eklenecek) elle kurmak
zorunda kalmasin: dil modeli tablonun aciklamasina, kolon aciklamalarina ve kolon ozetine (degerler, bos oranlari,
takvim) bakip NEYIN YAPILMASINI, NEYIN YAPILMAMASINI onerir. Kullanici begendigini uygular, begenmedigini uygulamaz,
istedigini yazip yeniden yazdirir; uygulanan oneri sekmenin ilgili bolumune yazilir ve orada elle de degistirilebilir.

IS BOLUMU: dil modeli yalniz SECER ve gerekcesini yazar. Sayi hesaplamaz, veri gormez (kimlik benzeri / kisisel veri
kolonlarinin degerleri ona hic gitmez). Her oneri burada KODLA dogrulanir (kolon var mi, kosul o kolonda kullanilabilir
mi, yazilan deger tabloda goruluyor mu) ve sade tablo isinde KODLA uygulanir (Spark / pandas / SQL: on_filtre, duzenleme).

ISLEM KATALOGU (dil modelinin secebildigi islemler; yenisi buraya ve llm.SISTEM_DUZEN_ONERI'ye eklenir):
  "filtre"       satir filtresi: yalniz kosulu saglayan satirlar kalir            -> sekmede «Hazırlık Adımları»
  "kolon_cikar"  kolon cikarma: kolon ozetine ve sonraki adimlara girmez          -> sekmede «Çalışılacak Kolonlar»
  "turet"        yeni kolon (fe_agent/duzenleme.py; "tur" alani): kuralla etiket, tarihten parca, iki tarih arasi gun,
                 araliklara bolme, seyrek degerleri toplama, ozel degeri bos sayma -> sekmede «Türetilen Kolonlar»
  "tekrar_at"    birebir ayni satirlarin teki kalir                               -> sekmede «Sade Veri Seti»
  "yapma"        bilerek YAPILMAMASI onerilen sey (islem degil; gerekcesiyle bilgi)
  "fikir"        KATALOG DISI fikir: dil modelinin yararli gordugu ama katalogda karsiligi OLMAYAN duzenleme (islem degil;
                 uygulanamaz). Iki asamali calisma: dil modeli ONCE yalniz hazir, denenmis islemlerden secer; SONRA bunlarin
                 disinda neler yapilabilecegini ayrica yazar. Bu liste katalogun bir sonraki eklerini gosterir: bir fikir
                 ancak kodu ve testi yazilip kataloga girince uygulanabilir olur (dil modeli kod calistirmaz).

Kayit (taslakta, tablonun "duzen_oneri" alani): {"notlar": [kullanicinin yazdiklari], "oneri": {"yorum", "sorular",
"zaman", "ogeler": [{"no", "tur", "metin", "gerekce", "gecerli", "hata", "govde"}]}}. «Uygulandı» durumu SAKLANMAZ:
sayfaya giderken tablonun SIMDIKI ayarlarindan okunur (kullanici bolumde elle degistirirse oneri de dogru gorunur).
"""
import copy
import re
import time

from fe_agent import baz_oneri, duzenleme, on_filtre
from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

KATALOG = (("filtre", "Satır filtresi"), ("kolon_cikar", "Kolon çıkarma"), ("turet", "Yeni kolon"), ("tekrar_at", "Tekrar eden satırları atma"),
           ("yapma", "Yapılmasın"), ("fikir", "Katalog dışı fikir"))
TURET_ALANLARI = ("ad", "kurallar", "diger", "kolon", "kolon2", "parca", "sinirlar", "tut", "degerler")     # ("turetme": turetme turu; yoksa kural)
ISLEM_OLMAYAN = ("yapma", "fikir")          # uygulanacak bir govdesi olmayan (yalniz bilgi) oneri turleri
KATALOG_ADI = dict(KATALOG)
OGE_EN_COK = 20
NOT_EN_COK = 12
NOT_EN_UZUN = 4000
YORUM_EN_UZUN = 1500
GEREKCE_EN_UZUN = 500
KONU_EN_UZUN = 200
SORU_EN_COK = 6
SORU_EN_UZUN = 300
OZET_GEREK = "Önce kolon özetini hesaplayın: öneri kolonların değerlerine, boş oranlarına ve takvimine dayanır."


def _tek(veri, tablo):
    """Yalniz bu tabloyu tasiyan taslak kopyasi (baz_oneri'nin tablo bilgisi tek tablo icin yazilsin; kenara alinmis
    kaynak tablo da gorunsun)."""
    t = dict((veri.get("tablo") or {}).get(tablo) or {})
    t.pop("kenarda", None)
    return {"tablolar": [tablo], "tablo": {tablo: t}}


def _sayi(x):
    return duzenleme._sayi_yaz(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x else str(x)


def sayi_bilgisi(t):
    """Dil modeline giden SAYI KOLONLARI blogu: aralik sinirlari ve ozel degerler icin dayanak. Yuzdelikler yalniz degerleri
    dil modeline gidebilen sayi kolonlarinda; kimlik benzeri kolonda YALNIZ kodun tanidigi ozel deger (or. -999) yazilir
    (kimlik degeri yazilmaz). Butun sayilar kolon ozetinden."""
    from fe_agent import tablo_yorum
    satirlar = []
    for k in t.get("kolonlar") or []:
        o = (((t.get("ozet") or {}).get("kolon")) or {}).get(k) or {}
        if o.get("tur") != "sayısal" and o.get("kaynak_tur") != "sayısal":
            continue
        ozel = [_sayi(v) for v in (o.get("min"), o.get("max")) if isinstance(v, (int, float)) and not isinstance(v, bool) and v in tablo_yorum.OZEL_DEGERLER]
        parca = []
        if not baz_oneri._gizli(o) and o.get("tur") == "sayısal":
            for ad, alan_ in (("en küçük", "min"), ("%1", "p1"), ("%5", "p5"), ("medyan", "medyan"), ("%95", "p95"), ("%99", "p99"), ("en büyük", "max")):
                if isinstance(o.get(alan_), (int, float)) and not isinstance(o.get(alan_), bool):
                    parca.append("%s %s" % (ad, _sayi(o[alan_])))
        if ozel:
            parca.append("özel değer olabilir («bilinmiyor / yok» anlamında): %s" % ", ".join(ozel))
        if parca:
            satirlar.append("  - %s | %s" % (k, " · ".join(parca)))
    return "\n".join(satirlar)


def bilgi_metni(klasor, veri, tablo):
    """Dil modeline giden TABLO blogu (aciklamalar, roller, kolonlarin ozeti; butun sayilar kolon ozetinden) ve ardindan
    sayi kolonlarinin yuzdelikleri / ozel degerleri."""
    metin = baz_oneri.bilgi_metni(klasor, _tek(veri, tablo))
    sayilar = sayi_bilgisi(ks._tablo(veri, tablo))
    return metin + ("\nSAYI KOLONLARI (yüzdelikler ve özel değerler):\n" + sayilar if sayilar else "")


def mevcut_metni(t):
    """Tablonun SIMDIKI duzenleme ayarlari (dil modeli ayni seyi yeniden onermesin, uzerine kursun)."""
    secim = ks.kolon_secim(t)
    cikan = [x["ad"] for x in secim["durum"] if not x["kullaniliyor"]]
    filtre, turet = ks.ornek_filtresi(t), ks.sade_turetleri(t)
    return "\n".join(["Satır filtresi: %s" % (on_filtre.metin(filtre) or "yok (tablonun bütün satırları)"),
                      "Çıkarılan kolonlar: %s" % (", ".join(cikan) or "yok"),
                      "Türetilen kolonlar: %s" % ("; ".join("%s = %s" % (x["ad"], duzenleme.aciklama(x)) for x in turet) or "yok")]
                     + (["Tekrar eden satırlar: atılıyor"] if ks.sade_tekrar(t) else []))


def _deger_denetle(kolon, degerler, gorulen, kaynak):
    """Dil modelinin yazdigi DEGERLER: kolonun tabloda gorulen degerlerinden ya da dil modeline verilen metinde /
    kullanicinin yazdiklarinda gecenlerden olmali (uydurulmus deger kosula girmez)."""
    bilinen = gorulen.get(kolon)
    for d in degerler:
        if (bilinen is not None and str(d) in bilinen) or baz_oneri._notta_var(d, kaynak):
            continue
        raise AdimHatasi("Dil modeli «%s» kolonu için tabloda görülmeyen ve sizin yazmadığınız bir değer yazdı (%s)." % (kolon, str(d)[:40]))


def _kosul_degerleri(k):
    return list(k.get("degerler") or []) + [k[a] for a in ("deger", "deger2") if k.get(a) not in (None, "")]


def _kosullar(t, ham, gorulen, kaynak):
    """Dil modelinin yazdigi kosullar -> temiz kosul listesi (on_filtre kurallariyla; degerler denetlenir)."""
    try:
        temiz = on_filtre.dogrula(ham, t.get("tur") or {}, ks.butun_kolonlar(t))      # (filtre yeni kolonlara da bakabilir)
    except ValueError as e:
        raise AdimHatasi(str(e))
    if not temiz:
        raise AdimHatasi("Koşul yazılmamış.")
    for k in temiz:
        _deger_denetle(k["kolon"], _kosul_degerleri(k), gorulen, kaynak)
    return temiz


def _oge(t, x, gorulen, kaynak, turet_adlari):
    """Tek onerinin (tur, govde, metin)'i; alinamiyorsa AdimHatasi (nedeni ekrana yazilir)."""
    tur = str(x.get("tur") or "")
    if tur == "filtre":
        kosul = x.get("kosul") if isinstance(x.get("kosul"), dict) else {a: x.get(a) for a in ("kolon", "islem", "deger", "deger2", "degerler")}
        temiz = _kosullar(t, [kosul], gorulen, kaynak)
        return tur, temiz[0], "Yalnız şu satırlar kalır: %s" % on_filtre.metin(temiz)
    if tur == "kolon_cikar":
        kolonlar, tum = [], ks._tum_kolonlar(t)
        for k in baz_oneri._liste(x.get("kolonlar")):
            if str(k) not in tum:
                raise AdimHatasi("«%s» kolonu tabloda yok." % str(k)[:60])
            if str(k) not in kolonlar:
                kolonlar.append(str(k))
        if not kolonlar:
            raise AdimHatasi("Çıkarılacak kolon yazılmamış.")
        r = ks.roller(t)
        for kod, ad in ks.ROLLER:
            for k in r[kod]["kolonlar"]:
                if k in kolonlar:
                    raise AdimHatasi("«%s» kolonu %s olarak seçili; çıkarılamaz." % (k, ad))
        if not [k for k in tum if k not in kolonlar]:
            raise AdimHatasi("Bütün kolonlar çıkarılamaz.")
        return tur, {"kolonlar": [k for k in tum if k in kolonlar]}, "Çıkarılır: %s" % ", ".join(k for k in tum if k in kolonlar)
    if tur == "turet":
        ham = dict((a, x.get(a)) for a in TURET_ALANLARI if x.get(a) is not None)
        ham["tur"] = str(x.get("turetme") or "kural")
        try:
            temiz = duzenleme.dogrula([ham], t.get("tur") or {}, ks._tum_kolonlar(t))[0]
        except ValueError as e:
            raise AdimHatasi(str(e))
        if temiz["ad"].lower() in turet_adlari:
            raise AdimHatasi("«%s» adında bir türetilen kolon bu öneride ya da tabloda zaten var." % temiz["ad"])
        tr = duzenleme.tur(temiz)
        if tr == "kural":
            for kural in temiz["kurallar"]:
                for k in kural["kosullar"]:
                    _deger_denetle(k["kolon"], _kosul_degerleri(k), gorulen, kaynak)
        elif tr == "seyrek":
            _deger_denetle(temiz["kolon"], temiz["tut"], gorulen, kaynak)
        elif tr == "ozel_bos":
            _deger_denetle(temiz["kolon"], temiz["degerler"], {temiz["kolon"]: None}, kaynak)      # (ozel deger: dil modeline verilen metinde gecmeli)
        elif tr == "aralik":
            # SINIRLARI dil modeli HESAPLAMAZ: her sinir ona verilen sayilardan (yuzdelikler) ya da kullanicinin yazdiklarindan olmali
            for sinir in temiz["sinirlar"]:
                if not baz_oneri._notta_var(duzenleme._sayi_yaz(sinir), kaynak):
                    raise AdimHatasi("Dil modeli «%s» için kendisine verilmeyen ve sizin yazmadığınız bir sınır yazdı (%s)." % (temiz["kolon"], duzenleme._sayi_yaz(sinir)))
        turet_adlari.add(temiz["ad"].lower())
        return tur, temiz, "Yeni kolon «%s». %s" % (temiz["ad"], duzenleme.aciklama(temiz).replace("Kuralla türetilen etiket (ilk sağlanan kural geçerli). ", ""))
    if tur == "tekrar_at":
        return tur, {"tekrar": True}, "Bütün kolonları aynı olan satırların yalnız biri kalır."
    if tur in ISLEM_OLMAYAN:
        konu = baz_oneri._temiz(x.get("konu"), kaynak, KONU_EN_UZUN)
        if not konu:
            raise AdimHatasi("Neyin yapılmaması gerektiği yazılmamış." if tur == "yapma" else "Fikrin ne olduğu yazılmamış.")
        return tur, None, konu
    raise AdimHatasi("Bu işlem katalogda yok (%s)." % (tur[:30] or "tür yazılmamış"))


def _ayni_turet(a, b):
    return dict(a) == dict(b)           # (ikisi de dogrulanmis temiz bicimde)


def uygulandi(t, oge):
    """Oneri tablonun SIMDIKI ayarlarinda var mi (kullanici bolumde elle degistirdiyse de dogru okunur)."""
    g = oge.get("govde")
    if not oge.get("gecerli") or not isinstance(g, dict):
        return False
    if oge["tur"] == "filtre":
        return g in ks.ornek_filtresi(t)
    if oge["tur"] == "kolon_cikar":
        kalan = set(t.get("kolonlar") or [])
        return bool(g.get("kolonlar")) and all(k not in kalan for k in g["kolonlar"])
    if oge["tur"] == "turet":
        return any(_ayni_turet(x, g) for x in ks.sade_turetleri(t))
    if oge["tur"] == "tekrar_at":
        return ks.sade_tekrar(t)
    return False


def isle(klasor, veri, tablo, ham, kaynak):
    """Dil modelinin ham onerisi -> dogrulanmis oneri kaydi. kaynak: dil modeline verilen metnin tamami ve
    kullanicinin yazdiklari (sayi ve deger denetimi buna karsi yapilir)."""
    t = ks._tablo(veri, tablo)
    gorulen = dict((k[1], v) for k, v in baz_oneri._degerler(klasor, _tek(veri, tablo)).items())
    # kimlik benzeri / kisisel veri kolonunun degerleri dil modeline GITMEDI: orada yazdigi deger tabloda gorulse bile
    # dayanaksizdir (yalniz kullanicinin yazdigi deger kabul edilir)
    for k_, o_ in (((t.get("ozet") or {}).get("kolon")) or {}).items():
        if baz_oneri._gizli(o_):
            gorulen[k_] = None
    turet_adlari = set(x["ad"].lower() for x in ks.sade_turetleri(t))
    ogeler = []
    for i, x in enumerate([o for o in baz_oneri._liste(ham.get("oneriler")) if isinstance(o, dict)][:OGE_EN_COK]):
        kayit = {"no": i + 1, "tur": str(x.get("tur") or ""), "metin": "", "gerekce": baz_oneri._temiz(x.get("gerekce"), kaynak, GEREKCE_EN_UZUN),
                 "gecerli": False, "hata": "", "govde": None}
        try:
            kayit["tur"], kayit["govde"], kayit["metin"] = _oge(t, x, gorulen, kaynak, turet_adlari)
            kayit["gecerli"] = True
        except AdimHatasi as e:
            kayit["hata"] = str(e)[:400]
        except Exception as e:      # pylint: disable=broad-except
            kayit["hata"] = "Öneri okunamadı: %s" % str(e)[:200]
        if kayit["tur"] not in KATALOG_ADI:
            kayit["tur"] = ""
        ogeler.append(kayit)
    sorular = [s for s in (baz_oneri._temiz(s, kaynak, SORU_EN_UZUN) for s in baz_oneri._liste(ham.get("sorular"))[:SORU_EN_COK]) if s]
    return {"yorum": baz_oneri._temiz(ham.get("yorum"), kaynak, YORUM_EN_UZUN), "ogeler": ogeler, "sorular": sorular, "zaman": time.time()}


def _onceki_metni(oneri):
    if not oneri:
        return ""
    satirlar = ["YORUM: %s" % (oneri.get("yorum") or "")]
    for o in oneri.get("ogeler") or []:
        satirlar.append("%d. %s: %s%s" % (o["no"], KATALOG_ADI.get(o.get("tur"), o.get("tur") or "?"), o.get("metin") or "",
                                          (" [ALINAMADI: %s]" % o["hata"]) if o.get("hata") else ""))
    return "\n".join(satirlar)


def yaz(durum, tablo, not_metni=""):
    """Dil modeli oneriyi yazar (istek icinde). not_metni: kullanicinin yazdigi (birikir; her yazdirmada HEPSI gider)."""
    from fe_agent import llm as llm_mod
    klasor = ks._klasor(durum)
    not_metni = re.sub(r"[ \t]+", " ", str(not_metni or "")).strip()[:NOT_EN_UZUN]

    def not_ekle(veri):
        t = ks._tablo(veri, tablo)
        if ks.ozetli_sade(t):
            raise AdimHatasi("Bu tablo kimlik başına özetlenmiş; düzenlemeyi üretildiği tabloda yapın.")
        if not (t.get("ozet") or {}).get("satir"):
            raise AdimHatasi(OZET_GEREK)
        if not_metni:
            notlar = t.setdefault("duzen_oneri", {}).setdefault("notlar", [])
            if not notlar or notlar[-1] != not_metni:
                notlar.append(not_metni)
            del notlar[:-NOT_EN_COK]
    ks._guncelle(klasor, not_ekle)
    veri = ks._oku(klasor)
    t = ks._tablo(veri, tablo)
    ks.ozet_gecerli_iste(t, tablo)          # tablo degistiyse (kolon ozeti gecersiz) oneri eski sayilara dayanmasin
    kayit = t.get("duzen_oneri") or {}
    notlar = list(kayit.get("notlar") or [])
    bilgi, mevcut, onceki = bilgi_metni(klasor, veri, tablo), mevcut_metni(t), _onceki_metni(kayit.get("oneri"))
    ham, hata = llm_mod.duzenleme_oner(bilgi, mevcut, notlar, onceki)
    if not isinstance(ham, dict):
        raise AdimHatasi("Dil modeli öneri yazamadı: %s. Yazdıklarınız kaydedildi; yeniden deneyebilirsiniz." % str(hata or "cevap okunamadı")[:200])
    oneri = isle(klasor, veri, tablo, ham, "\n".join([bilgi, mevcut, onceki] + notlar))
    if not (oneri["yorum"] or oneri["ogeler"] or oneri["sorular"]):
        raise AdimHatasi("Dil modeli bu bilgilerle bir öneri çıkaramadı. Tablonun ne tuttuğunu ve ne istediğinizi yazıp yeniden deneyin.")

    def islev(v):
        t2 = (v.get("tablo") or {}).get(tablo)
        if t2 is not None:
            t2.setdefault("duzen_oneri", {})["oneri"] = oneri
    ks._guncelle(klasor, islev)
    return oneri


def uygula(durum, tablo, no=None):
    """Oneriyi (no) ya da ALINABILEN ve henuz uygulanmamis HEPSINI (no None) tablonun ayarlarina yazar: filtre kosulu on
    filtreye eklenir, kolonlar calisilacak kolonlardan cikar, yeni kolon turetilen kolonlara eklenir. Doner: uygulanan
    oneri numaralari. Tek bir oneri uygulanamazsa nedeni AdimHatasi; «hepsi»nde uygulanamayan atlanir."""
    klasor = ks._klasor(durum)
    uygulanan = []
    veri = ks._oku(klasor)
    oneri = copy.deepcopy(((ks._tablo(veri, tablo).get("duzen_oneri") or {}).get("oneri")) or {})
    adaylar = [o for o in oneri.get("ogeler") or [] if o.get("gecerli") and o.get("tur") not in ISLEM_OLMAYAN and (no is None or o["no"] == int(no))]
    if no is not None and not adaylar:
        raise AdimHatasi("Bu öneri uygulanamıyor (alınamaz durumda ya da bir işlem değil).")
    for o in adaylar:
        t = ks._tablo(ks._oku(klasor), tablo)
        if uygulandi(t, o):
            continue
        try:
            g = o["govde"]
            if o["tur"] == "filtre":
                ks.ornek_filtre_kaydet(durum, tablo, ks.ornek_filtresi(t) + [g])
            elif o["tur"] == "kolon_cikar":
                secim = ks.kolon_secim(t)
                if secim["mod"] == "tut":
                    ks.kolon_secim_kaydet(durum, tablo, "tut", [k for k in secim["kolonlar"] if k not in g["kolonlar"]])
                else:
                    ks.kolon_secim_kaydet(durum, tablo, "cikar", [k for k in secim["tum"] if k in set(secim["kolonlar"] if secim["mod"] == "cikar" else []) | set(g["kolonlar"])])
            elif o["tur"] == "tekrar_at":
                ks.sade_tekrar_kaydet(durum, tablo, True)
            else:
                ks.sade_turet_kaydet(durum, tablo, ks.sade_turetleri(t) + [g])
            uygulanan.append(o["no"])
        except AdimHatasi:
            if no is not None:
                raise
    return uygulanan


def sil(durum, tablo):
    """Oneriyi ve yazilanlari siler (uygulanmis ayarlar DURUR)."""
    ks._guncelle(ks._klasor(durum), lambda v: ks._tablo(v, tablo).pop("duzen_oneri", None))


def not_sil(durum, tablo):
    ks._guncelle(ks._klasor(durum), lambda v: (ks._tablo(v, tablo).get("duzen_oneri") or {}).pop("notlar", None))


def alan(t):
    """Sayfaya giden: {"notlar", "not_en_uzun", "ozet_var", "oneri": {"yorum", "sorular", "zaman", "ogeler": [{"no", "tur",
    "tur_adi", "metin", "gerekce", "gecerli", "hata", "islem": uygulanabilir bir islem mi, "uygulandi"}]}}."""
    kayit = t.get("duzen_oneri") if isinstance(t.get("duzen_oneri"), dict) else {}
    oneri = kayit.get("oneri")
    cikti = {"notlar": list(kayit.get("notlar") or []), "oneri": None, "not_en_uzun": NOT_EN_UZUN, "ozet_var": bool((t.get("ozet") or {}).get("satir"))}
    if oneri:
        cikti["oneri"] = {"yorum": oneri.get("yorum") or "", "sorular": list(oneri.get("sorular") or []), "zaman": oneri.get("zaman") or 0,
                          "ogeler": [{"no": o["no"], "tur": o.get("tur") or "", "tur_adi": KATALOG_ADI.get(o.get("tur"), "Bilinmiyor"), "metin": o.get("metin") or "",
                                      "gerekce": o.get("gerekce") or "", "gecerli": bool(o.get("gecerli")), "hata": o.get("hata") or "",
                                      "islem": bool(o.get("gecerli")) and o.get("tur") not in ISLEM_OLMAYAN, "uygulandi": uygulandi(t, o)} for o in oneri.get("ogeler") or []]}
    return cikti
