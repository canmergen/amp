# -*- coding: utf-8 -*-
"""fe_agent/duzenleme.py - KAYNAK TABLONUN DUZENLENMESI: kuralla TURETILEN KOLONLAR (saf kurallar + Spark / pandas).

Buyuk kaynak tablo once DUZENLENIR, sonraki her sey duzenlenmis tabloyla (<TABLO>_SADE) yurur:
  ham tablo -> hazirlik adimlari (fe_agent/hazirlik.py: yeni kolonlar (bu modul) ve filtreler) -> kolon secimi -> <TABLO>_SADE
Kaynak veri degismez; SADE tablo ayri bir veri setidir (butun kimlikler; ornekleme YOK).

TURETILEN KOLON: baska kolonlarin degerlerine bakan kurallarla yazilan yeni bir ETIKET kolonu. Ör. islemin turu bir
kolonda, yonu baska bir kolonda kodluysa ikisinden «GIDEN_HAVALE / GELEN_HAVALE / GIDEN_EFT ...» diye tek kolon; sonraki
adimlarda havale ve EFT icin AYRI degiskenler bu kolona gore uretilir.
  turet = {"ad": "ISLEM_TURU", "kurallar": [{"etiket": "GIDEN_HAVALE", "kosullar": [on_filtre kosullari]}], "diger": "DIGER"}
    kurallar SIRAYLA denenir; ILK saglanan kuralin etiketi yazilir (bir kuralin kosullari VE ile baglidir);
    hicbiri saglanmazsa «diger» yazilir. Kosullar on filtreyle AYNI kurallarla calisir (bos deger davranisi dahil).
Ad Oracle'da olusturulabilir olmalidir (harfle baslar; harf, rakam, alt cizgi; en cok 30 karakter) ve tabloda olmamalidir.

spark_uygula ve pandas_uygula AYNI kurali uygular (testte birbirine karsi denetlenir). sql: kolonun CASE WHEN ifadesi.

TURETME TURLERI (kayitta "tur" alani; alan yoksa «kural»: eski kayitlar oyledir ve oyle kalir). Hepsi YENI bir kolon yazar,
kaynak kolon degismez; her birinin Spark, pandas ve SQL karsiligi buradadir:
  kural        yukaridaki kuralla etiket
  tarih_parca  tarih kolonundan parca: {"kolon", "parca": yil_ay | yil | ay | hafta_gunu | hafta_sonu | saat}
  gun_farki    iki tarih arasindaki gun: {"kolon", "kolon2"} -> kolon - kolon2 (gun; saat kismi atilir)
  aralik       sayi kolonunu araliklara boler: {"kolon", "sinirlar": [artan sayilar]} -> etiket (alt uc dahil, ust uc haric)
  seyrek       secilen degerler kalir, otekiler tek degerde toplanir: {"kolon", "tut": [degerler], "diger"}
  ozel_bos     ozel degerler (or. -999) BOS sayilir: {"kolon", "degerler": [...]} -> kolonun kendisi, o degerler bos
Bos deger her turde bos kalir (etiket yazilmaz); okunamayan tarih bos sayilir.

BASKA TABLODAN KOLON ("tur": "ekle"; hazirlik adimi «Başka tablodan kolon al»): {"ad", "tur": "ekle", "tablo": oteki tablo,
"kolon": oradaki kolon, "anahtar": [[bu tablonun kolonu, oteki tablonun kolonu], ...], "tip": oteki kolonun turu}. Yeni kolon,
oteki tabloda eslesme kolonlari AYNI olan satirin degeridir (LEFT JOIN): bu tablonun satir sayisi DEGISMEZ; karsiligi olmayan
(ya da eslesme kolonu bos olan) satirda bostur. Oteki tabloda ayni anahtar icin birden cok satir varsa hesap DURUR (satirlar
cogalirdi). Oteki tablonun verisi `digerler(tablo_adi)` ile istenir (Spark / pandas DataFrame); dogrulama `tablolar` ister
({tablo_adi: {"kolonlar": [...], "tur": {kolon: tur}}}): ikisi de yoksa bu tur kabul edilmez / hesaplanamaz. Ayni tablodan
ayni eslesmeyle ART ARDA alinan kolonlar TEK join ile eklenir.
  - Oteki tabloda ayni anahtar birden cok satirdaysa ama ALINAN kolonlarin degeri o satirlarda AYNIYSA tek satir sayilir (or.
    firma listesinde ayni firmanin birkac hesabi: firma numarasi yinelenir, firma turu aynidir). Degerler farkliysa hesap durur.
  - "yedek": [[bu tablonun kolonu, oteki tablonun kolonu], ...] (istege bagli): asil eslesmeyle karsiligi bulunamayan satirda
    SIRAYLA bu kolonlarla aranir (or. once hesap numarasi, olmazsa musteri numarasi, olmazsa vergi numarasi); ilk bulunan deger
    yazilir. Her yedek TEK kolon ciftidir. "yalniz_eslesen" ile birlikte kullanilmaz. Yedek kolonda ayni deger icin alinan
    degerler farkliysa hesap DURMAZ: o deger yedek eslesmede kullanilmaz (isin kaydina yazilir).

TUTARI KATSAYIYLA DUZELTME («ekle» taniminda "duzelt"; hazirlik adimi «Tutarı düzelt»; or. enflasyon duzeltmesi):
  {"ad", "tur": "ekle", "tablo": katsayi tablosu, "kolon": oradaki KATSAYI kolonu, "anahtar": [[bu tablonun TARIH kolonu, katsayi
   tablosunun TARIH kolonu]], "duzelt": {"kolon": bu tablonun TUTAR kolonu, "islem": "carp" | "bol", "duzey": "gun" | "ay",
   "yoksa": "bos" | "ayni" | "onceki"}}
  Yeni kolon = tutar x katsayi (carp) ya da tutar / katsayi (bol). Katsayi, tarihi AYNI GUN (gun) ya da AYNI AY (ay) olan
  satirdan alinir: iki tarih kolonu TARIH ANAHTARINA cevrilip karsilastirilir (gun: YYYYAAGG, ay: YYYYAA tam sayisi), boylece
  biri zaman damgasi oteki tarih, ya da biri metin / YYYYAAGG tam sayisi olsa da eslesir. Kaynak tutar kolonu DEGISMEZ.
  Katsayisi bulunamayan satirda yeni kolon BOS kalir ("yoksa": "ayni" ise tutar oldugu gibi yazilir). "yoksa": "onceki" ise
  tarihin katsayisi yokken (ya da bossa) EN YAKIN ONCEKI tarihin katsayisi alinir (katsayi tablosunun son tarihinden sonraki
  tarihler son katsayiyi alir; ilk tarihinden onceki ya da tarihi okunamayan satirda yeni kolon bos kalir). Katsayi 0 iken bolme
  bos verir. Katsayi tablosunda ayni gun / ay icin FARKLI katsayilar varsa hesap durur. Tek esleme kolonu cifti; "yalniz_eslesen"
  ve "yedek" ile birlikte kullanilmaz. SQL karsiligi iki tarih kolonunun da DATE oldugunu varsayar.
"""
import re

from fe_agent import on_filtre

EN_COK_TURET = 10
EN_COK_KURAL = 30
EN_UZUN_ETIKET = 60
EN_COK_SINIR = 20
EN_COK_TUT = 100
EN_COK_OZEL = 20
EN_COK_EKLE = 30            # baska tablodan alinan kolon (toplam)
EN_COK_ANAHTAR = 6          # bir eslesmede en cok kolon cifti
EN_COK_YEDEK = 4            # asil eslesme tutmazsa sirayla denenen yedek kolon cifti
AD_KALIP = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,29}$")
DIGER = "DIGER"
TURLER = (("kural", "Kuralla etiket"), ("tarih_parca", "Tarihten parça"), ("gun_farki", "İki tarih arası gün"), ("aralik", "Aralıklara bölme"),
          ("seyrek", "Seyrek değerleri toplama"), ("ozel_bos", "Özel değeri boş sayma"))
TUR_ADI = dict(TURLER + (("ekle", "Başka tablodan kolon"),))      # («ekle» yeni kolon adiminda secilmez: kendi adimi vardir)


def tur_adi(t):
    """Tanimin ekranda gorunen tur adi (katsayiyla duzelten «ekle» tanimi: «Tutar düzeltme»)."""
    return "Tutar düzeltme" if duzelt(t) else TUR_ADI[tur(t)]
TARIH_DUZEYLERI = (("gun", "aynı gün"), ("ay", "aynı ay"))                # (tutar duzeltmede katsayinin alinacagi tarih duzeyi)
DUZEY_ADI = dict(TARIH_DUZEYLERI)
DUZELT_ISLEMLERI = (("carp", "çarpılır"), ("bol", "bölünür"))
ISLEM_ADI = dict(DUZELT_ISLEMLERI)
DUZELT_YOKSA = ("bos", "ayni", "onceki")
DUZELT_TIP = "ondalıklı"
TARIH_PARCALARI = (("yil_ay", "yıl ve ay (YYYYAA)"), ("yil", "yıl"), ("ay", "ay (1 - 12)"), ("hafta_gunu", "haftanın günü (1 Pazartesi - 7 Pazar)"),
                   ("hafta_sonu", "hafta sonu mu (1 evet, 0 hayır)"), ("saat", "günün saati (0 - 23)"))
PARCA_ADI = dict(TARIH_PARCALARI)
SAYILAN_TURLER = ("kural", "tarih_parca", "aralik", "seyrek")      # ciktisi az degerli: veri seti yazilinca degerleri sayilir


def tur(t):
    return (t or {}).get("tur") or "kural"


def _sayi_yaz(x):
    return repr(int(x)) if float(x) == int(x) and abs(x) < 1e15 else repr(float(x))


def aralik_etiketleri(sinirlar):
    """[100, 1000] -> ["100_ALTI", "100_1000", "1000_USTU"]: alt uc DAHIL, ust uc HARIC."""
    m = [_sayi_yaz(x).replace("-", "EKSI").replace(".", "_") for x in sinirlar]
    return ["%s_ALTI" % m[0]] + ["%s_%s" % (m[i], m[i + 1]) for i in range(len(m) - 1)] + ["%s_USTU" % m[-1]]


def _kolon_iste(ham, var, ad, ne="kolon"):
    kolon = str((ham or {}).get(ne) or "")
    if kolon not in var:
        raise ValueError("«%s» için kaynak kolon %s." % (ad, "seçilmemiş" if not kolon else "tabloda yok (%s)" % kolon[:60]))
    return kolon


def _aile_iste(kolon, turler, aile, ad):
    if on_filtre.aile((turler or {}).get(kolon)) != aile:
        raise ValueError("«%s» için «%s» %s kolonu olmalı." % (ad, kolon, on_filtre.AILE_ADI[aile]))


def duzelt(t):
    """Tanimin tutar duzeltme bolumu ({"kolon", "islem", "duzey", "yoksa"}) | None."""
    d = (t or {}).get("duzelt")
    return d if isinstance(d, dict) and tur(t) == "ekle" else None


def _duzey(t):
    """Eslesmenin tarih duzeyi ("gun" | "ay") | None (degerler oldugu gibi karsilastirilir)."""
    return (duzelt(t) or {}).get("duzey") or None


def _onceki(t):
    """Tutar duzeltmede katsayisi olmayan tarih icin EN YAKIN ONCEKI tarihin katsayisi mi alinir."""
    return (duzelt(t) or {}).get("yoksa") == "onceki"


YOKSA_METNI = {"bos": "Katsayısı bulunamayan satırda boş.", "ayni": "Katsayısı bulunamayan satırda tutar olduğu gibi yazılır.",
               "onceki": "Tarihin katsayısı yoksa en yakın önceki tarihin katsayısı alınır; ondan önce de katsayı yoksa boş."}


def yoksa_metni(d):
    """Tutar duzeltmede «katsayi yoksa» seciminin okunur hali."""
    return YOKSA_METNI.get((d or {}).get("yoksa"), YOKSA_METNI["bos"])


def _ekle_dogrula(t, var, tablolar, ad, turler=None):
    """«Başka tablodan kolon» taniminin TEMIZ hali. tablolar: {tablo adi: {"kolonlar", "tur"}} (alinabilecek tablolar)."""
    if not isinstance(tablolar, dict):
        raise ValueError("«%s»: başka tablodan kolon yalnız hazırlık adımıyla alınır." % ad)
    tablo = str(t.get("tablo") or "")
    if tablo not in tablolar:
        raise ValueError("«%s» için kolonun alınacağı tablo %s." % (ad, "seçilmemiş" if not tablo else "sayfada yok (%s)" % tablo.split(".")[-1][:60]))
    oteki = [str(k) for k in (tablolar[tablo] or {}).get("kolonlar") or []]
    kolon = str(t.get("kolon") or "")
    if kolon not in oteki:
        raise ValueError("«%s» için alınacak kolon %s." % (ad, "seçilmemiş" if not kolon else "%s tablosunda yok (%s)" % (tablo.split(".")[-1], kolon[:60])))
    anahtar = []
    for cift in t.get("anahtar") if isinstance(t.get("anahtar"), (list, tuple)) else []:
        if isinstance(cift, (list, tuple)) and len(cift) == 2 and [str(cift[0]), str(cift[1])] not in anahtar:
            anahtar.append([str(cift[0]), str(cift[1])])
    if not anahtar:
        raise ValueError("«%s» için en az bir eşleşme kolonu seçin: iki tablonun satırları bu kolonlarla eşleştirilir." % ad)
    if len(anahtar) > EN_COK_ANAHTAR:
        raise ValueError("«%s» için en çok %d eşleşme kolonu seçilebilir." % (ad, EN_COK_ANAHTAR))
    for sol, sag in anahtar:
        if sol not in var:
            raise ValueError("«%s» için eşleşme kolonu «%s» bu tabloda yok." % (ad, sol[:60]))
        if sag not in oteki:
            raise ValueError("«%s» için eşleşme kolonu «%s» %s tablosunda yok." % (ad, sag[:60], tablo.split(".")[-1]))
    if kolon in [sag for _sol, sag in anahtar]:
        raise ValueError("«%s»: alınacak kolon eşleşme kolonlarından biri olamaz (o değer bu tabloda zaten var)." % ad)
    temiz = {"ad": ad, "tur": "ekle", "tablo": tablo, "kolon": kolon, "anahtar": anahtar, "tip": str(((tablolar[tablo] or {}).get("tur") or {}).get(kolon) or "metin")}
    if t.get("yalniz_eslesen") is True:         # KARSILIGI OLMAYAN SATIR CIKAR (yalniz iki tabloda da olan anahtarlar kalir)
        temiz["yalniz_eslesen"] = True
    # YEDEK ESLESME: asil eslesme tutmayan satirda sirayla denenen kolon ciftleri
    yedek = []
    for cift in t.get("yedek") if isinstance(t.get("yedek"), (list, tuple)) else []:
        if isinstance(cift, (list, tuple)) and len(cift) == 2 and [str(cift[0]), str(cift[1])] not in yedek:
            yedek.append([str(cift[0]), str(cift[1])])
    if yedek:
        if temiz.get("yalniz_eslesen"):
            raise ValueError("«%s»: yedek eşleşme yalnız «eşleşmeyen satır boş kalsın» seçeneğiyle kullanılır." % ad)
        if len(yedek) > EN_COK_YEDEK:
            raise ValueError("«%s» için en çok %d yedek eşleşme eklenebilir." % (ad, EN_COK_YEDEK))
        for sol, sag in yedek:
            if sol not in var:
                raise ValueError("«%s» için yedek eşleşme kolonu «%s» bu tabloda yok." % (ad, sol[:60]))
            if sag not in oteki:
                raise ValueError("«%s» için yedek eşleşme kolonu «%s» %s tablosunda yok." % (ad, sag[:60], tablo.split(".")[-1]))
            if sag == kolon:
                raise ValueError("«%s»: alınacak kolon yedek eşleşme kolonu olamaz." % ad)
            if anahtar == [[sol, sag]]:
                raise ValueError("«%s»: yedek eşleşme asıl eşleşmeyle aynı olamaz." % ad)
        temiz["yedek"] = yedek
    # TUTARI KATSAYIYLA DUZELTME: alinan kolon KATSAYIDIR; yeni kolon tutar x katsayi (ya da tutar / katsayi)
    if isinstance(t.get("duzelt"), dict):
        d = t["duzelt"]
        oteki_ad = tablo.split(".")[-1]
        if len(anahtar) != 1:
            raise ValueError("«%s»: tutar düzeltmede tek tarih kolonu eşleşir (bu tablonun tarihi = %s tablosunun tarihi)." % (ad, oteki_ad))
        if temiz.get("yalniz_eslesen") or yedek:
            raise ValueError("«%s»: tutar düzeltme satır çıkarmaz ve yedek eşleşme almaz." % ad)
        tutar = str(d.get("kolon") or "")
        if tutar not in var:
            raise ValueError("«%s» için düzeltilecek tutar kolonu %s." % (ad, "seçilmemiş" if not tutar else "tabloda yok (%s)" % tutar[:60]))
        if (turler or {}).get(tutar) and on_filtre.aile(turler[tutar]) != "sayi":
            raise ValueError("«%s» için «%s» sayı kolonu olmalı (düzeltilecek tutar)." % (ad, tutar))
        oteki_tur = ((tablolar[tablo] or {}).get("tur") or {}).get(kolon)
        if oteki_tur and on_filtre.aile(oteki_tur) != "sayi":
            raise ValueError("«%s» için %s tablosunun «%s» kolonu sayı olmalı (katsayı)." % (ad, oteki_ad, kolon))
        if tutar == anahtar[0][0]:
            raise ValueError("«%s»: tutar kolonu tarih kolonuyla aynı olamaz." % ad)
        if str(d.get("islem") or "") not in ISLEM_ADI:
            raise ValueError("«%s» için tutarın katsayıyla çarpılacağını mı bölüneceğini mi seçin." % ad)
        if str(d.get("duzey") or "") not in DUZEY_ADI:
            raise ValueError("«%s» için katsayının aynı günün mü aynı ayın mı satırından alınacağını seçin." % ad)
        temiz["duzelt"] = {"kolon": tutar, "islem": str(d["islem"]), "duzey": str(d["duzey"]), "yoksa": d.get("yoksa") if d.get("yoksa") in DUZELT_YOKSA else "bos"}
        temiz["tip"] = DUZELT_TIP
    return temiz


def _tek_dogrula(t, turler, var, tablolar=None):
    """Tek tanimin TEMIZ hali («kural» turunde "tur" alani yazilmaz: eski kayitlarla ayni bicim)."""
    ad, tr = str(t.get("ad") or "").strip(), tur(t)
    if tr not in TUR_ADI:
        raise ValueError("«%s» için türetme türü geçersiz." % ad)
    if tr == "ekle":
        return _ekle_dogrula(t, var, tablolar, ad, turler)
    if tr == "kural":
        kurallar = t.get("kurallar")
        if not isinstance(kurallar, (list, tuple)) or not kurallar:
            raise ValueError("«%s» için en az bir kural yazın." % ad)
        if len(kurallar) > EN_COK_KURAL:
            raise ValueError("«%s» için en çok %d kural yazılabilir." % (ad, EN_COK_KURAL))
        yeni = []
        for k in kurallar:
            etiket = str((k or {}).get("etiket") or "").strip() if isinstance(k, dict) else ""
            if not etiket or len(etiket) > EN_UZUN_ETIKET:
                raise ValueError("«%s» kolonunda kural etiketi %s." % (ad, "boş" if not etiket else "çok uzun"))
            kosullar = on_filtre.dogrula(k.get("kosullar"), turler, var)
            if not kosullar:
                raise ValueError("«%s» kolonunda «%s» etiketinin koşulu yok." % (ad, etiket))
            yeni.append({"etiket": etiket, "kosullar": kosullar})
        diger = str(t.get("diger") if t.get("diger") is not None else DIGER).strip()[:EN_UZUN_ETIKET] or DIGER
        return {"ad": ad, "kurallar": yeni, "diger": diger}
    kolon = _kolon_iste(t, var, ad)
    if tr == "tarih_parca":
        _aile_iste(kolon, turler, "tarih", ad)
        parca = str(t.get("parca") or "")
        if parca not in PARCA_ADI:
            raise ValueError("«%s» için tarihin hangi parçasının alınacağı geçersiz." % ad)
        return {"ad": ad, "tur": tr, "kolon": kolon, "parca": parca}
    if tr == "gun_farki":
        kolon2 = _kolon_iste(t, var, ad, "kolon2")
        _aile_iste(kolon, turler, "tarih", ad)
        _aile_iste(kolon2, turler, "tarih", ad)
        if kolon == kolon2:
            raise ValueError("«%s» için iki ayrı tarih kolonu seçin." % ad)
        return {"ad": ad, "tur": tr, "kolon": kolon, "kolon2": kolon2}
    if tr == "aralik":
        _aile_iste(kolon, turler, "sayi", ad)
        ham = t.get("sinirlar")
        if not isinstance(ham, (list, tuple)) or not ham:
            raise ValueError("«%s» için en az bir sınır yazın." % ad)
        try:
            sinirlar = sorted(set(on_filtre._sayi(x) for x in ham))
        except (TypeError, ValueError):
            raise ValueError("«%s» için sınırlar sayı olmalı." % ad)
        if len(sinirlar) > EN_COK_SINIR:
            raise ValueError("«%s» için en çok %d sınır yazılabilir." % (ad, EN_COK_SINIR))
        return {"ad": ad, "tur": tr, "kolon": kolon, "sinirlar": [int(x) if x == int(x) and abs(x) < 1e15 else x for x in sinirlar]}
    if tr == "seyrek":
        ham = t.get("tut")
        if not isinstance(ham, (list, tuple)) or not ham:
            raise ValueError("«%s» için kalacak en az bir değer yazın." % ad)
        tut = []
        for v in ham:
            m = "" if v is None else str(v)
            if m == "" or len(m) > on_filtre.EN_UZUN_DEGER:
                raise ValueError("«%s» için kalacak değer %s." % (ad, "boş" if m == "" else "çok uzun"))
            if m not in tut:
                tut.append(m)
        if len(tut) > EN_COK_TUT:
            raise ValueError("«%s» için en çok %d değer kalabilir." % (ad, EN_COK_TUT))
        diger = str(t.get("diger") if t.get("diger") is not None else DIGER).strip()[:EN_UZUN_ETIKET] or DIGER
        return {"ad": ad, "tur": tr, "kolon": kolon, "tut": tut, "diger": diger}
    # ozel_bos
    ham = t.get("degerler")
    if not isinstance(ham, (list, tuple)) or not ham:
        raise ValueError("«%s» için boş sayılacak en az bir değer yazın." % ad)
    a = on_filtre.aile((turler or {}).get(kolon))
    a = a if a == "sayi" else "metin"
    degerler = []
    for v in ham:
        d = on_filtre._deger(a, v, kolon)
        if d not in degerler:
            degerler.append(d)
    if len(degerler) > EN_COK_OZEL:
        raise ValueError("«%s» için en çok %d özel değer yazılabilir." % (ad, EN_COK_OZEL))
    return {"ad": ad, "tur": tr, "kolon": kolon, "degerler": degerler, "aile": a}


def dogrula(turet, turler, kolonlar=None, tablolar=None):
    """Turetilen kolonlari dogrular; TEMIZ halini doner. Hata -> ValueError (mesaj kullaniciya gider).
    SIRALI: bir tanim, kaynak kolonlara ve listede KENDINDEN ONCE gelen yeni kolonlara bakabilir (sonra gelene bakamaz).
    tablolar: «ekle» turu icin alinabilecek tablolar ({ad: {"kolonlar", "tur"}}); verilmezse o tur kabul edilmez."""
    if turet in (None, ""):
        return []
    if not isinstance(turet, (list, tuple)):
        raise ValueError("Türetilen kolonlar liste olmalı.")
    if len([t for t in turet if not (isinstance(t, dict) and t.get("tur") == "ekle")]) > EN_COK_TURET:
        raise ValueError("En çok %d kolon türetilebilir." % EN_COK_TURET)
    if len([t for t in turet if isinstance(t, dict) and t.get("tur") == "ekle"]) > EN_COK_EKLE:
        raise ValueError("Başka tablolardan en çok %d kolon alınabilir." % EN_COK_EKLE)
    var = [str(k) for k in (kolonlar if kolonlar is not None else (turler or {}).keys())]
    mevcut = set(k.lower() for k in var)
    turler = dict((k, v) for k, v in (turler or {}).items() if k in var)       # (kopya: yeni kolonlarin turu sirayla eklenir)
    temiz, adlar_ = [], set()
    for t in turet:
        if not isinstance(t, dict):
            raise ValueError("Türetilen kolon geçersiz.")
        ad = str(t.get("ad") or "").strip()
        if not AD_KALIP.match(ad):
            raise ValueError("«%s» kolon adı olamaz: harfle başlamalı; yalnız harf, rakam ve alt çizgi; en çok 30 karakter." % ad[:40])
        if ad.lower() in mevcut:
            raise ValueError("«%s» adında bir kolon tabloda zaten var; başka bir ad verin." % ad)
        if ad.lower() in adlar_:
            raise ValueError("«%s» adı iki kez kullanılmış." % ad)
        adlar_.add(ad.lower())
        temiz.append(_tek_dogrula(t, turler, var, tablolar))
        var = var + [ad]                              # (sonraki tanimlar bu yeni kolona da bakabilir)
        turler[ad] = cikti_turu(temiz[-1], turler)
    return temiz


def adlar(turet):
    return [t["ad"] for t in turet or []]


def cikti_turu(t, turler=None):
    """Yeni kolonun TURU (tablonun kolon turleri diliyle): etiket / aralik / seyrek deger metin; tarih parcasi ve gun farki
    tam sayi; ozel degeri bos sayma kaynak kolonun turu."""
    tr = tur(t)
    if tr == "ekle":
        return t.get("tip") or "metin"
    if tr in ("tarih_parca", "gun_farki"):
        return "tam sayı"
    if tr == "ozel_bos":
        return (turler or {}).get(t["kolon"]) or "metin"
    return "metin"


def kullanilan(t):
    """Tanimin baktigi kaynak kolonlar."""
    if tur(t) == "kural":
        return sorted(set(k["kolon"] for kural in t["kurallar"] for k in kural["kosullar"]))
    if tur(t) == "ekle":
        return [sol for sol, _sag in list(t["anahtar"]) + list(t.get("yedek") or [])] + ([duzelt(t)["kolon"]] if duzelt(t) else [])
    return [t["kolon"]] + ([t["kolon2"]] if t.get("kolon2") else [])


def yedek_metni(t):
    """Yedek eslesmelerin okunur eki ("" | "; olmazsa A = X, sonra B = Y")."""
    yedek = t.get("yedek") or []
    return ("; olmazsa " + ", sonra ".join(sol if sol == sag else "%s = %s" % (sol, sag) for sol, sag in yedek)) if yedek else ""


def aciklama(t):
    """Turetilen kolonun OKUNUR tanimi (kolon aciklamasi olarak da yazilir)."""
    tr = tur(t)
    if duzelt(t):
        d, (sol, sag) = duzelt(t), t["anahtar"][0]
        return "«%s» kolonunun düzeltilmiş hali: %s tablosunun «%s» katsayısıyla %s. Katsayı, «%s» ile %s olan satırdan alınır (%s). %s" % (
            d["kolon"], t["tablo"].split(".")[-1], t["kolon"], ISLEM_ADI[d["islem"]], sol, DUZEY_ADI[d["duzey"]], sag, yoksa_metni(d))
    if tr == "ekle":
        return "%s tablosunun «%s» kolonu; eşleşme: %s%s. %s" % (
            t["tablo"].split(".")[-1], t["kolon"], ", ".join(sol if sol == sag else "%s = %s" % (sol, sag) for sol, sag in t["anahtar"]), yedek_metni(t),
            "Karşılığı olmayan satırlar tablodan çıkarılır." if t.get("yalniz_eslesen") else "Karşılığı olmayan satırda boş.")
    if tr == "kural":
        kurallar = "; ".join("%s: %s" % (k["etiket"], on_filtre.metin(k["kosullar"]).replace(" · ", " ve ")) for k in t["kurallar"])
        return "Kuralla türetilen etiket (ilk sağlanan kural geçerli). %s; hiçbiri değilse: %s." % (kurallar, t["diger"])
    if tr == "tarih_parca":
        return "«%s» tarihinden %s." % (t["kolon"], PARCA_ADI[t["parca"]])
    if tr == "gun_farki":
        return "«%s» ile «%s» arasındaki gün sayısı (%s eksi %s)." % (t["kolon"], t["kolon2"], t["kolon"], t["kolon2"])
    if tr == "aralik":
        s, e = [_sayi_yaz(x) for x in t["sinirlar"]], aralik_etiketleri(t["sinirlar"])
        parca = ["%s: %s altı" % (e[0], s[0])] + ["%s: %s ve üstü, %s altı" % (e[i + 1], s[i], s[i + 1]) for i in range(len(s) - 1)] + ["%s: %s ve üstü" % (e[-1], s[-1])]
        return "«%s» aralıklara bölünür. %s." % (t["kolon"], "; ".join(parca))
    if tr == "seyrek":
        return "«%s» kolonunun değeri; şu değerler kalır, ötekiler «%s» yazılır: %s." % (t["kolon"], t["diger"], ", ".join(t["tut"]))
    return "«%s» kolonu; şu özel değerler boş sayılır: %s." % (t["kolon"], ", ".join(t["degerler"]))


def metin(turet):
    """Butun turetilen kolonlarin tek satirlik ozeti (bos listede bos metin)."""
    return " · ".join("%s (%s)" % (t["ad"], ("%d kural" % len(t["kurallar"])) if tur(t) == "kural" else tur_adi(t).replace("İ", "i").replace("I", "ı").lower()) for t in turet or [])


def _sql_metin(v):
    return "'%s'" % str(v).replace("'", "''")


def sql(t):
    """Kolonun SQL ifadesi (Oracle'da olusturulabilir). «ekle»: skaler alt sorgu; bu tablonun takma adi T olmalidir
    (FROM <tablo> T), oteki tablo D ile okunur."""
    tr = tur(t)
    if duzelt(t):
        d, (sol, sag) = duzelt(t), t["anahtar"][0]
        kes = "TRUNC(%s)" if d["duzey"] == "gun" else "TRUNC(%s, 'MM')"
        k = "(SELECT D.%s FROM %s D WHERE %s = %s)" % (t["kolon"], t["tablo"].split(".")[-1], kes % ("D.%s" % sag), kes % ("T.%s" % sol))
        if d.get("yoksa") == "onceki":      # (en yakin onceki tarihin DOLU katsayisi)
            k = "(SELECT MAX(D.%s) KEEP (DENSE_RANK LAST ORDER BY %s) FROM %s D WHERE %s <= %s AND D.%s IS NOT NULL)" % (
                t["kolon"], kes % ("D.%s" % sag), t["tablo"].split(".")[-1], kes % ("D.%s" % sag), kes % ("T.%s" % sol), t["kolon"])
        ifade = "T.%s * %s" % (d["kolon"], k) if d["islem"] == "carp" else "T.%s / NULLIF(%s, 0)" % (d["kolon"], k)
        return "CASE WHEN %s IS NULL THEN T.%s ELSE %s END" % (k, d["kolon"], ifade) if d.get("yoksa") == "ayni" else ifade
    if tr == "ekle":
        alt = lambda ciftler: "(SELECT D.%s FROM %s D WHERE %s)" % (t["kolon"], t["tablo"].split(".")[-1], " AND ".join("D.%s = T.%s" % (sag, sol) for sol, sag in ciftler))     # noqa: E731
        return alt(t["anahtar"]) if not t.get("yedek") else "COALESCE(%s)" % ", ".join([alt(t["anahtar"])] + [alt([c]) for c in t["yedek"]])
    if tr == "kural":
        return "CASE %s ELSE %s END" % (" ".join("WHEN %s THEN %s" % (on_filtre.sql(k["kosullar"]), _sql_metin(k["etiket"])) for k in t["kurallar"]),
                                        _sql_metin(t["diger"]))
    k = t["kolon"]
    if tr == "tarih_parca":
        return {"yil_ay": "TO_NUMBER(TO_CHAR(%s, 'YYYYMM'))", "yil": "EXTRACT(YEAR FROM %s)", "ay": "EXTRACT(MONTH FROM %s)",
                "hafta_gunu": "TRUNC(%s) - TRUNC(%s, 'IW') + 1", "hafta_sonu": "CASE WHEN %s IS NULL THEN NULL WHEN TRUNC(%s) - TRUNC(%s, 'IW') >= 5 THEN 1 ELSE 0 END",
                "saat": "TO_NUMBER(TO_CHAR(%s, 'HH24'))"}[t["parca"]].replace("%s", k)
    if tr == "gun_farki":
        return "TRUNC(%s) - TRUNC(%s)" % (k, t["kolon2"])
    if tr == "aralik":
        s, e = [_sayi_yaz(x) for x in t["sinirlar"]], aralik_etiketleri(t["sinirlar"])
        return "CASE WHEN %s IS NULL THEN NULL %s ELSE %s END" % (k, " ".join("WHEN %s < %s THEN %s" % (k, s[i], _sql_metin(e[i])) for i in range(len(s))), _sql_metin(e[-1]))
    if tr == "seyrek":
        return "CASE WHEN %s IS NULL THEN NULL WHEN TO_CHAR(%s) IN (%s) THEN TO_CHAR(%s) ELSE %s END" % (k, k, ", ".join(_sql_metin(v) for v in t["tut"]), k, _sql_metin(t["diger"]))
    return "CASE WHEN %s IN (%s) THEN NULL ELSE %s END" % (k, ", ".join(v if t.get("aile") == "sayi" else _sql_metin(v) for v in t["degerler"]), k)


def _spark_ifade(df, t):
    from pyspark.sql import functions as F
    tr = tur(t)
    if tr == "kural":
        ifade = None
        for k in t["kurallar"]:
            kosul = on_filtre.spark_kosul(df, k["kosullar"])
            ifade = F.when(kosul, F.lit(k["etiket"])) if ifade is None else ifade.when(kosul, F.lit(k["etiket"]))
        return ifade.otherwise(F.lit(t["diger"]))
    ad = dict((c.lower(), c) for c in df.columns)

    def kol(k):
        if str(k).lower() not in ad:
            raise RuntimeError("Türetilen «%s» kolonunun baktığı «%s» kolonu tabloda yok." % (t["ad"], k))
        return F.col("`%s`" % ad[str(k).lower()].replace("`", "``"))
    c = kol(t["kolon"])
    tipler = dict((a_.lower(), tp) for a_, tp in df.dtypes)

    def zaman(k_, ifade):
        """Kolon -> zaman damgasi. METIN kolonda tarihe cevrilemeyen deger BOS olur (pandas ikiziyle ayni): yeni Spark surumlerinde
        varsayilan kati kip bozuk metinde butun isi hatayla durdurur; «try» islevi varsa o kullanilir."""
        dene = getattr(F, "try_to_timestamp", None)
        if dene is not None and tipler.get(str(k_).lower()) == "string":
            return dene(ifade)
        return F.to_timestamp(ifade)
    if tr == "tarih_parca":
        g = F.to_date(zaman(t["kolon"], c))
        hg = ((F.dayofweek(g) + 5) % 7) + 1             # Spark: 1 Pazar ... 7 Cumartesi -> 1 Pazartesi ... 7 Pazar
        return {"yil_ay": F.year(g) * 100 + F.month(g), "yil": F.year(g), "ay": F.month(g), "hafta_gunu": hg,
                "hafta_sonu": F.when(g.isNull(), F.lit(None)).otherwise(F.when(hg >= 6, F.lit(1)).otherwise(F.lit(0))),
                "saat": F.hour(zaman(t["kolon"], c))}[t["parca"]].cast("int")
    if tr == "gun_farki":
        return F.datediff(F.to_date(zaman(t["kolon"], c)), F.to_date(zaman(t["kolon2"], kol(t["kolon2"])))).cast("int")
    if tr == "aralik":
        x, e = c.cast("double"), aralik_etiketleri(t["sinirlar"])
        ifade = F.when(x.isNull(), F.lit(None).cast("string"))
        for i, s in enumerate(t["sinirlar"]):
            ifade = ifade.when(x < F.lit(float(s)), F.lit(e[i]))
        return ifade.otherwise(F.lit(e[-1]))
    if tr == "seyrek":
        m = c.cast("string")
        return F.when(m.isNull(), F.lit(None).cast("string")).when(m.isin(list(t["tut"])), m).otherwise(F.lit(t["diger"]))
    if t.get("aile") == "sayi":
        return F.when(c.cast("double").isin([float(on_filtre._sayi(v)) for v in t["degerler"]]), F.lit(None)).otherwise(c)
    return F.when(c.cast("string").isin(list(t["degerler"])), F.lit(None)).otherwise(c)


def _ekle_gruplari(turet):
    """Listeyi SIRAYLA parcalar: [("tek", tanim)] ve [("ekle", [ayni tablodan AYNI eslesmeyle art arda alinan tanimlar])]."""
    cikti = []
    for t in turet or []:
        if tur(t) != "ekle":
            cikti.append(("tek", t))
        elif cikti and cikti[-1][0] == "ekle" and cikti[-1][1][0]["tablo"] == t["tablo"] and cikti[-1][1][0]["anahtar"] == t["anahtar"] \
                and bool(cikti[-1][1][0].get("yalniz_eslesen")) == bool(t.get("yalniz_eslesen")) and (cikti[-1][1][0].get("yedek") or []) == (t.get("yedek") or []) \
                and _duzey(cikti[-1][1][0]) == _duzey(t) and _onceki(cikti[-1][1][0]) == _onceki(t):
            cikti[-1][1].append(t)
        else:
            cikti.append(("ekle", [t]))
    return cikti


def _diger_iste(digerler, tablo, ad):
    diger = digerler(tablo) if callable(digerler) else (digerler or {}).get(tablo)
    if diger is None:
        raise RuntimeError("«%s» kolonunun alınacağı %s tablosu okunamadı (işin girdileri arasında yok)." % (ad, str(tablo).split(".")[-1]))
    return diger


def _ekle_ciftleri(sol_kolonlar, sag_kolonlar, grup, anahtar=None):
    """Eslesme ciftlerinin tablolardaki GERCEK adlari ([(sol, sag)]) ve alinacak kolonlarin gercek adlari; yoksa nedeniyle durur.
    anahtar: verilirse grubun asil eslesmesi yerine bu ciftler (yedek eslesme; o zaman alinan kolonlar tabloya ZATEN eklenmistir)."""
    oteki_adi = grup[0]["tablo"].split(".")[-1]
    sol_ad, sag_ad = dict((str(c).lower(), c) for c in sol_kolonlar), dict((str(c).lower(), c) for c in sag_kolonlar)
    ciftler = []
    for sol, sag in (grup[0]["anahtar"] if anahtar is None else anahtar):
        if str(sol).lower() not in sol_ad:
            raise RuntimeError("«%s» için eşleşme kolonu «%s» bu tabloda yok." % (grup[0]["ad"], sol))
        if str(sag).lower() not in sag_ad:
            raise RuntimeError("«%s» için eşleşme kolonu «%s» %s tablosunda yok." % (grup[0]["ad"], sag, oteki_adi))
        ciftler.append((sol_ad[str(sol).lower()], sag_ad[str(sag).lower()]))
    alinan = []
    for t in grup:
        if str(t["kolon"]).lower() not in sag_ad:
            raise RuntimeError("«%s» için alınacak «%s» kolonu %s tablosunda yok." % (t["ad"], t["kolon"], oteki_adi))
        if t["ad"].lower() in sol_ad and anahtar is None:
            raise RuntimeError("«%s» adında bir kolon tabloda zaten var; başka tablodan eklenemez." % t["ad"])
        alinan.append(sag_ad[str(t["kolon"]).lower()])
    return ciftler, alinan, oteki_adi


def _ekle_cok_satir(oteki_adi, ciftler, duzey=None):
    if duzey:
        return RuntimeError("%s tablosunda %s için birden çok FARKLI katsayı var (%s kolonu): hangisiyle düzeltileceği belli değil. %s"
                            % (oteki_adi, DUZEY_ADI[duzey], " + ".join(g for _s, g in ciftler),
                               "Katsayı tablosu günlükse tarih düzeyini «Aynı Gün» seçin; değilse tabloyu ay başına tek satıra indirin." if duzey == "ay"
                               else "Tabloyu gün başına tek satıra indirin."))
    return RuntimeError("%s tablosunda aynı %s için alınan kolonların değeri farklı olan birden çok satır var: hangisinin yazılacağı belli "
                        "değil, eşleşme bu tablonun satırlarını çoğaltırdı. O tabloyu önce bu kolonlar başına tek satıra indirin ya da "
                        "eşleşme kolonlarına ayırt edici kolonu (ör. dönem) ekleyin." % (oteki_adi, " + ".join(g for _s, g in ciftler)))


# ON SUZME («eşleşmeyen satır tablodan çıkarılsın» seceneginde): buyuk tablo (ör. 16 milyar satir) kucuk bir tabloyla (ör. 10
# milyon) eslestirilip cogu satiri atiliyorsa Spark iki tabloyu anahtara gore YENIDEN DIZER (butun satirlar, butun
# kolonlariyla tasinir): asil yavas kisim budur. Bunun yerine oteki tablonun anahtarlarinin 8 baytlik OZETI (xxhash64)
# bellege alinir (10 milyon anahtar ~80 MB) ve buyuk tablo OKUNURKEN tek geciste suzulur; asil birlestirme yalniz kalan
# satirlarla yapilir. SONUC DEGISMEZ: on suzme yalniz «eslesmesi mumkun olmayan» satirlari atar (ozet cakismasi fazladan satir
# birakabilir; onlari asil birlestirme ayiklar). BELLEK: ozet tablosu surucude ve her yurutucude durur (10 milyon anahtar icin
# yaklasik 0,5 GB). Guvenli olmadigi durumda YAPILMAZ (eski yol): anahtar sayisi siniri asiyorsa;
# eslesme kolonlari farkli SAYI tiplerindeyse ya da ondalikliysa (ayni deger farkli ozet verebilir). Sinir proje degiskeniyle
# degistirilir (amp_ekle_on_suzme_en_cok; 0: on suzme kapali).
# SURUCU -> YURUTUCU BAGLANTISI OLMAYAN ORTAM (canlida goruldu: «The Spark driver cannot call into the executors»): bir gorevin
# sonucu 1 MB'i gecerse surucu onu yurutucuden CEKMEK ister ve baglanamaz (120 sn bekleyip duser). Ozetler bu yuzden KUCUK
# PARCALAR halinde toplanir (parca basina EKLE_OZET_PARCA_SATIR satir ~ 0,25 MB): her gorev sonucunu surucuye dogrudan yollar.
EKLE_ON_SUZME_EN_COK = 15000000
EKLE_OZET_PARCA_SATIR = 12000
EKLE_OZET_AD = "AMP_EK_OZET"


def _ekle_on_suzme_siniri():
    try:
        import dataiku
        deger = (dataiku.get_custom_variables() or {}).get("amp_ekle_on_suzme_en_cok")
        return int(str(deger).strip()) if deger is not None and str(deger).strip() else EKLE_ON_SUZME_EN_COK
    except Exception:           # pylint: disable=broad-except
        return EKLE_ON_SUZME_EN_COK


def _spark_on_suz(df, sag, ciftler, gecici, sol_tip, sag_tip, sayisal, sinir=None):
    """df'i, anahtari `sag`da OLAMAYACAK satirlardan arindirir (bkz. yukaridaki aciklama). Yapilamiyorsa df'i OLDUGU GIBI doner."""
    from pyspark.sql import functions as F
    sinir = _ekle_on_suzme_siniri() if sinir is None else int(sinir)
    if sinir <= 0:
        return df
    sol_ifade, sag_ifade = [], []
    for (s_, _g), a in zip(ciftler, gecici):
        if sol_tip[s_] == sag_tip[a]:
            if sol_tip[s_] in ("float", "double"):
                return df               # (0.0 / -0.0 ve NaN: esit sayilan degerler farkli ozet verebilir)
            sol_ifade.append(df[s_]); sag_ifade.append(sag[a])
        elif sayisal(sol_tip[s_]) and sayisal(sag_tip[a]):
            return df                   # (farkli sayi tipleri sayi olarak karsilastirilir: ozetleri ayni cikmayabilir)
        else:
            sol_ifade.append(df[s_].cast("string")); sag_ifade.append(sag[a].cast("string"))    # (asil birlestirme de metin olarak karsilastirir)
    try:
        anahtar = sag.select(F.xxhash64(*sag_ifade).alias(EKLE_OZET_AD)).distinct()
        adet = anahtar.limit(sinir + 1).count()
        if adet > sinir:
            return df
        anahtar = anahtar.repartition(max(1, adet // EKLE_OZET_PARCA_SATIR + 1))        # (kucuk parcalar: bkz. yukaridaki aciklama)
        return df.join(F.broadcast(anahtar), F.xxhash64(*sol_ifade) == anahtar[EKLE_OZET_AD], "left_semi")
    except Exception:           # pylint: disable=broad-except
        return df


# ===========================================================================
# YAYINLAMALI BIRLESTIRME («broadcast»): oteki tablo BELLEGE SIGIYORSA surucude toplanir, her yurutucuye kopyalanir ve buyuk
# tablo OKUNURKEN satir satir ona bakilir. Buyuk tablo HIC yeniden dizilmez (shuffle yok, diske ara dosya yazilmaz): is tek
# geciste biter; ayrica on suzmeye gerek kalmaz (birlestirmenin kendisi okurken suzer). Sigmiyorsa eski yol: on suzme +
# siralamali birlestirme (iki taraf da anahtara gore yeniden dizilir).
# KARAR (kod verir, kayda yazar): oteki tablonun tahmini boyutu (satir sayisi x satir bayti; metin kolonlarinin ortalama
# uzunlugu OLCULUR) surucu ve yurutucu belleginin EKLE_YAYIN_ORAN kadarini ve surucunun sonuc sinirini (maxResultSize)
# gecmiyorsa yayinlanir. Proje degiskeni amp_ekle_yayin_en_cok_mb: sinir elle verilir (MB; 0: yayinlama KAPALI).
# Toplama KUCUK PARCALARLA yapilir (surucu -> yurutucu baglantisi olmayan ortam; bkz. on suzme aciklamasi).
# ===========================================================================
EKLE_YAYIN_ORAN = 0.25
EKLE_YAYIN_EN_COK_SATIR = 100000000
EKLE_YAYIN_PARCA_BAYT = 300000
EKLE_YAYIN_SURE_SN = 7200
EKLE_SIRALI_PARCA = 2000                # (siralamali yolda, buyuk tabloda: yeniden dizme parcasi en az bu kadar)
EKLE_SIRALI_BUYUK_BAYT = 20 * 1024 ** 3
EKLE_KARARLAR = []                      # (bu surecte verilen kararlar: isin sonucuna ve kayda yazilir)


def _bellek_bayt(metin):
    """Spark bellek yazimi («4g», «4096m», «512mb», «1073741824») -> bayt; anlasilmazsa None."""
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*([kmgt]?)b?\s*$", str(metin or "").lower())
    if not m:
        return None
    # (Spark: birimsiz bellek ayari bayt sayilir)
    return int(float(m.group(1)) * {"": 1, "k": 1024, "m": 1024 ** 2, "g": 1024 ** 3, "t": 1024 ** 4}[m.group(2)])


def _spark_bellekleri(spark):
    """(surucu bayt, yurutucu bayt, sonuc siniri bayt | 0: sinirsiz). Okunamayan deger Spark'in varsayilanidir (1 GB)."""
    gb = 1024 ** 3
    ayar = spark.sparkContext.getConf()
    try:
        surucu = int(spark.sparkContext._jvm.java.lang.Runtime.getRuntime().maxMemory())     # pylint: disable=protected-access
    except Exception:           # pylint: disable=broad-except
        surucu = _bellek_bayt(ayar.get("spark.driver.memory", "1g")) or gb
    if str(ayar.get("spark.master", "")).startswith("local"):
        yurutucu = surucu               # (yerel kip: yurutucu surucunun kendisidir)
    else:
        yurutucu = _bellek_bayt(ayar.get("spark.executor.memory", "1g")) or gb
    sonuc = _bellek_bayt(ayar.get("spark.driver.maxResultSize", "1g"))
    return surucu, yurutucu, gb if sonuc is None else sonuc


def _ekle_yayin_elle():
    """Proje degiskeni amp_ekle_yayin_en_cok_mb (MB) -> bayt; verilmemisse None (sinir bellekten hesaplanir)."""
    try:
        import dataiku
        deger = (dataiku.get_custom_variables() or {}).get("amp_ekle_yayin_en_cok_mb")
        return int(float(str(deger).strip()) * 1024 ** 2) if deger is not None and str(deger).strip() else None
    except Exception:           # pylint: disable=broad-except
        return None


def _mb(bayt):
    return int(round(bayt / float(1024 ** 2)))


def spark_yayin_karari(sag, elle=None):
    """`sag` (oteki tablonun eslesme + alinan kolonlari) yayinlanabilir mi? Doner: {"yayin", "neden", "satir", "satir_bayt",
    "tahmin", "sinir", "surucu", "yurutucu", "parca"}. Olculemezse yayin=False (eski yol)."""
    from pyspark.sql import functions as F
    k = {"yayin": False, "neden": "", "satir": None, "satir_bayt": None, "tahmin": None, "sinir": None, "surucu": None, "yurutucu": None, "parca": 1}
    try:
        elle = _ekle_yayin_elle() if elle is None else int(elle)
        if elle is not None and elle <= 0:
            k["neden"] = "yayınlama kapalı (amp_ekle_yayin_en_cok_mb = 0)"
            return k
        metin = [ad for ad, tip in sag.dtypes if tip in ("string", "binary")]
        q = lambda ad: F.col("`%s`" % ad.replace("`", "``"))        # noqa: E731
        olcu = sag.agg(F.count(F.lit(1)), *[F.avg(F.length(q(ad))) for ad in metin]).collect()[0]
        satir = int(olcu[0] or 0)
        # satir bayti (Spark'in satir bicimi): 8 baslik + kolon basina 8; metin: 8'in katina yuvarlanmis uzunluk; genis ondalik 16
        bayt = 8 + 8 * len(sag.dtypes) + sum(16 for _a, tip in sag.dtypes if tip.startswith("decimal") and int(re.findall(r"\d+", tip)[0]) > 18)
        bayt += sum(int((float(u or 0) + 7) // 8 * 8) for u in olcu[1:])
        surucu, yurutucu, sonuc = _spark_bellekleri(sag.sparkSession if hasattr(sag, "sparkSession") else sag.sql_ctx.sparkSession)
        tahmin = satir * bayt
        sinir = elle if elle is not None else int(EKLE_YAYIN_ORAN * min(surucu, yurutucu))
        k.update({"satir": satir, "satir_bayt": bayt, "tahmin": tahmin, "sinir": sinir, "surucu": surucu, "yurutucu": yurutucu,
                  "parca": max(1, tahmin // EKLE_YAYIN_PARCA_BAYT + 1)})
        if satir > EKLE_YAYIN_EN_COK_SATIR:
            k["neden"] = "öteki tablo %d satır; yayınlama için en çok %d satır" % (satir, EKLE_YAYIN_EN_COK_SATIR)
        elif tahmin > sinir:
            gerek = int(tahmin / EKLE_YAYIN_ORAN / 1024 ** 3) + 1
            k["neden"] = ("öteki tablo belleğe sığmıyor: tahmini %d MB, sınır %d MB (sürücü belleği %d MB, yürütücü belleği %d MB). "
                          "Yayınlamalı birleştirme için ikisi de en az %d GB olmalı" % (_mb(tahmin), _mb(sinir), _mb(surucu), _mb(yurutucu), gerek))
        elif sonuc and elle is None and 0.7 * tahmin > 0.9 * sonuc:
            k["neden"] = "öteki tablo sürücünün sonuç sınırını aşıyor: tahmini %d MB, spark.driver.maxResultSize %d MB" % (_mb(tahmin), _mb(sonuc))
        else:
            k["yayin"] = True
            k["neden"] = "öteki tablo belleğe sığıyor: tahmini %d MB, sınır %d MB" % (_mb(tahmin), _mb(sinir))
    except Exception as e:      # pylint: disable=broad-except
        k["neden"] = "öteki tablonun boyutu ölçülemedi (%s)" % str(e)[:200]
    return k


def _ekle_karar_yaz(oteki_adi, k):
    """Karari KAYDA (isin ciktisi) yazar ve EKLE_KARARLAR'a ekler."""
    satir = "AMP BİRLEŞTİRME YÖNTEMİ · %s · %s · %s" % (oteki_adi, "YAYINLAMALI (tek geçiş, yeniden dizme yok)" if k["yayin"] else "SIRALAMALI (ön süzme + yeniden dizme)", k["neden"])
    EKLE_KARARLAR.append({"tablo": oteki_adi, "yontem": "yayin" if k["yayin"] else "sirali", "neden": k["neden"], "satir": k["satir"],
                          "tahmin_mb": None if k["tahmin"] is None else _mb(k["tahmin"]), "sinir_mb": None if k["sinir"] is None else _mb(k["sinir"])})
    try:
        print(satir, flush=True)
    except Exception:           # pylint: disable=broad-except
        pass


def _sirali_parca_ayarla(df):
    """SIRALAMALI yolda, sol tablo cok buyukse yeniden dizme parcasi sayisini yukseltir (gorev basina dusen veri kuculur:
    yurutucu bellegi ve ag tamponu rahatlar). Kucuk tabloda DOKUNULMAZ (gereksiz cok dosya yazilmasin)."""
    try:
        spark = df.sparkSession if hasattr(df, "sparkSession") else df.sql_ctx.sparkSession
        boyut = int(str(df._jdf.queryExecution().optimizedPlan().stats().sizeInBytes()))      # pylint: disable=protected-access
        if boyut >= EKLE_SIRALI_BUYUK_BAYT and int(spark.conf.get("spark.sql.shuffle.partitions", "200")) < EKLE_SIRALI_PARCA:
            spark.conf.set("spark.sql.shuffle.partitions", str(EKLE_SIRALI_PARCA))
    except Exception:           # pylint: disable=broad-except
        pass


def _belirsiz_yaz(oteki_adi, ciftler):
    """YEDEK eslesmede atilan belirsiz anahtarlari isin kaydina yazar."""
    try:
        print("AMP YEDEK EŞLEŞME · %s · %s kolonunda aynı değer için alınan kolonların değeri farklı olan satırlar var: o değerler yedek "
              "eşleşmede kullanılmadı" % (oteki_adi, " + ".join(g for _s, g in ciftler)), flush=True)
    except Exception:           # pylint: disable=broad-except
        pass


def _spark_tarih_anahtari(df, kolon, duzey):
    """Kolonun TARIH ANAHTARI (bigint): gun -> YYYYAAGG, ay -> YYYYAA. Tarih / zaman damgasi kolonu dogrudan; metin kolon tarihe
    cevrilir (cevrilemeyen bos; yalniz rakamdan olusan 8 / 6 haneli metin tam sayi kuraliyla); sayi kolonu tam sayi kuraliyla.
    TAM SAYI KURALI (pandas ikiziyle ayni): 8 hane YYYYAAGG, 6 hane YYYYAA; ay 1 - 12, gun 1 - 31, yil 1000 - 9999. gun duzeyi:
    yalniz 8 hane. ay duzeyi: 6 hane ya da 8 hanenin ilk 6 hanesi. Uymayan deger BOS."""
    from pyspark.sql import functions as F
    c = F.col("`%s`" % kolon.replace("`", "``"))
    tip = dict(df.dtypes)[kolon]

    def sayidan(n):
        y8, a8, g8 = F.floor(n / 10000), F.floor(n / 100) % 100, n % 100
        sekiz = (n >= 10000101) & (n <= 99991231) & (a8 >= 1) & (a8 <= 12) & (g8 >= 1) & (g8 <= 31) & (y8 >= 1000)
        if duzey == "gun":
            return F.when(sekiz, n)
        alti = (n >= 100001) & (n <= 999912) & ((n % 100) >= 1) & ((n % 100) <= 12)
        return F.when(sekiz, F.floor(n / 100)).when(alti, n)

    def tarihten(z):
        g = F.to_date(z)
        return (F.year(g) * 10000 + F.month(g) * 100 + F.dayofmonth(g)) if duzey == "gun" else (F.year(g) * 100 + F.month(g))
    if tip in ("date", "timestamp", "timestamp_ntz"):
        return tarihten(c).cast("bigint")
    if tip in ("tinyint", "smallint", "int", "bigint", "float", "double") or tip.startswith("decimal"):
        x = c.cast("double")
        return sayidan(F.when(x == F.floor(x), x.cast("bigint"))).cast("bigint")
    m = F.trim(c.cast("string"))
    dene = getattr(F, "try_to_timestamp", None)
    rakam = m.rlike("^[0-9]{6}$|^[0-9]{8}$")
    z = dene(F.when(~rakam, m)) if dene is not None else F.to_timestamp(F.when(~rakam, m))
    return F.when(rakam, sayidan(F.when(rakam, m).cast("bigint"))).otherwise(tarihten(z)).cast("bigint")


def _spark_sag(diger, ciftler, alinan, adlar, gecici, oteki_adi, belirsiz_at=False, duzey=None):
    """Oteki tablonun eslesmeye giren hali: eslesme kolonlari <gecici>, alinan kolonlar <adlar> adlariyla; bir eslesme kolonu
    bos olan satir yok. Ayni anahtar birden cok satirdaysa ve alinan degerler o satirlarda AYNIYSA tek satira iner (DISTINCT;
    yalniz yinelenen anahtar varken uygulanir); degerler farkliysa nedeniyle durur. belirsiz_at (YEDEK eslesme): degerleri
    farkli olan anahtarlar durdurmaz, ESLESMEDEN CIKARILIR (hangisinin yazilacagi belli degil; or. listede «numarasi yok»
    anlamindaki ayni yer tutucu deger)."""
    from pyspark.sql import functions as F
    q = lambda ad: F.col("`%s`" % ad.replace("`", "``"))        # noqa: E731
    sag = diger.select(*([(_spark_tarih_anahtari(diger, g, duzey) if duzey else q(g)).alias(a) for (_s, g), a in zip(ciftler, gecici)] + [q(k).alias(a) for k, a in zip(alinan, adlar)]))
    dolu, tipler = None, dict(sag.dtypes)
    for a in gecici:                                    # (bir eslesme kolonu bos olan oteki satir hicbir satirla eslesmez)
        var = sag[a].isNotNull() & ~F.isnan(sag[a]) if tipler[a] in ("float", "double") else sag[a].isNotNull()         # (NaN da bostur)
        dolu = var if dolu is None else (dolu & var)
    sag = sag.where(dolu)
    cok = lambda d: bool(d.groupBy(*gecici).count().where(F.col("count") > 1).limit(1).count())        # noqa: E731
    if cok(sag):
        sag = sag.distinct()
        if cok(sag):
            if not belirsiz_at:
                raise _ekle_cok_satir(oteki_adi, ciftler, duzey)
            # (DISTINCT'ten sonra sayisi 1 olan anahtarin tek satiri vardir: first() o satirin degeridir)
            sag = sag.groupBy(*gecici).agg(F.count(F.lit(1)).alias("AMP_EY_N"), *[F.first(F.col(a), ignorenulls=False).alias(a) for a in adlar]) \
                     .where(F.col("AMP_EY_N") == 1).drop("AMP_EY_N")
            _belirsiz_yaz(oteki_adi, ciftler)
    return sag


def _spark_onceki_doldur(df, sag, gecici, adlar, duzey):
    """EN YAKIN ONCEKI TARIH: katsayi tablosu (sag) ilk ile son tarihi arasindaki HER tarih anahtarini tasiyacak sekilde
    genisletilir; katsayisi olmayan (ya da bos olan) anahtar kendinden onceki son DOLU katsayiyi alir (ileri doldurma).
    Boylece buyuk tabloyla eslesme yine ESITLIKLE yapilir (aralik birlestirmesi ya da buyuk tabloyu siralama yok).
    Anahtarlar tam sayidir (gun: YYYYAAGG, ay: YYYYAA): yil x ay (x 1 - 31 gun) carpimiyla uretilir, tarihe cevrilmez
    (takvimde olmayan 31 Subat gibi bir anahtar da bir onceki katsayiyi alir; pandas ikiziyle ayni).
    Doner: (genisletilmis sag, son anahtar | None). Son anahtardan SONRAKI tarihler eslesmede son anahtara indirilir."""
    from pyspark.sql import functions as F
    from pyspark.sql.window import Window
    a = gecici[0]
    q = lambda ad: F.col("`%s`" % ad.replace("`", "``"))        # noqa: E731
    sinir = sag.agg(F.min(q(a)).alias("lo"), F.max(q(a)).alias("hi")).collect()[0]
    if sinir["lo"] is None:                 # (katsayi tablosunda okunabilen tarih yok: hicbir satir eslesmez)
        return sag, None
    lo, hi = int(sinir["lo"]), int(sinir["hi"])
    bol = 10000 if duzey == "gun" else 100
    oturum = df.sparkSession if hasattr(df, "sparkSession") else df.sql_ctx.sparkSession
    takvim = oturum.range(lo // bol, hi // bol + 1).select(F.col("id").alias("y"), F.explode(F.sequence(F.lit(1), F.lit(12))).alias("m"))
    if duzey == "gun":
        takvim = takvim.select("y", "m", F.explode(F.sequence(F.lit(1), F.lit(31))).alias("g"))
        anahtar = F.col("y") * 10000 + F.col("m") * 100 + F.col("g")
    else:
        anahtar = F.col("y") * 100 + F.col("m")
    takvim = takvim.select(anahtar.cast("bigint").alias("AMP_TK")).where((F.col("AMP_TK") >= lo) & (F.col("AMP_TK") <= hi))
    tipler = dict(sag.dtypes)
    dolu = lambda ad: F.when(~F.isnan(q(ad)), q(ad)) if tipler[ad] in ("float", "double") else q(ad)       # noqa: E731   (NaN da bostur)
    pencere = Window.orderBy("AMP_TK").rowsBetween(Window.unboundedPreceding, Window.currentRow)
    genis = takvim.join(sag, takvim["AMP_TK"] == sag[a], "left")
    return genis.select(F.col("AMP_TK").alias(a), *[F.last(dolu(ad), ignorenulls=True).over(pencere).alias(ad) for ad in adlar]), hi


def _spark_kosul(df, sag, ciftler, gecici, duzey=None, ust=None):
    """Eslesme kosulu: ayni tipte ya da ikisi de sayiysa dogrudan (sayi olarak) karsilastirilir; degilse (or. biri metin) metin olarak.
    duzey verilmisse bu tablonun kolonu TARIH ANAHTARINA cevrilir (oteki tablonunki _spark_sag'da cevrilmistir). ust (en yakin
    onceki tarih): bu tablonun anahtari ust'ten buyukse ust sayilir (katsayi tablosunun son tarihinden sonraki tarihler)."""
    sol_tip, sag_tip = dict(df.dtypes), dict(sag.dtypes)
    if duzey:
        from pyspark.sql import functions as F
        kosul = None
        for (s_, _g), a in zip(ciftler, gecici):
            sol = _spark_tarih_anahtari(df, s_, duzey)
            if ust is not None:             # (LEAST bos degeri atlar: bos anahtar bos kalmali)
                sol = F.when(sol.isNotNull(), F.least(sol, F.lit(int(ust))))
            esit = sol == sag[a]
            kosul = esit if kosul is None else (kosul & esit)
        return kosul, sol_tip, sag_tip, None
    sayisal = lambda tip: tip in ("tinyint", "smallint", "int", "bigint", "float", "double") or tip.startswith("decimal")    # noqa: E731
    kosul = None
    for (s_, _g), a in zip(ciftler, gecici):
        dogrudan = sol_tip[s_] == sag_tip[a] or (sayisal(sol_tip[s_]) and sayisal(sag_tip[a]))
        esit = (df[s_] == sag[a]) if dogrudan else (df[s_].cast("string") == sag[a].cast("string"))
        kosul = esit if kosul is None else (kosul & esit)
    return kosul, sol_tip, sag_tip, sayisal


def _spark_yayin_hazirla(df, sag, oteki_adi):
    """Yayinlama kararini verir, kayda yazar; yayinlanacaksa oteki tabloyu kucuk parcalara boler. (sag, yayin mi)"""
    karar = spark_yayin_karari(sag)             # (YAYINLAMALI mi SIRALAMALI mi: bkz. yukaridaki aciklama)
    _ekle_karar_yaz(oteki_adi, karar)
    if karar["yayin"]:
        try:
            (df.sparkSession if hasattr(df, "sparkSession") else df.sql_ctx.sparkSession).conf.set("spark.sql.broadcastTimeout", str(EKLE_YAYIN_SURE_SN))
        except Exception:           # pylint: disable=broad-except
            pass
        sag = sag.repartition(int(karar["parca"]))              # (kucuk parcalarla toplanir)
    return sag, bool(karar["yayin"])


def _spark_yedek(df, diger, grup, cift, no):
    """YEDEK ESLESME: alinan kolonlar df'te vardir; bos kalanlar, <cift> kolonlariyla eslesen satirin degeriyle doldurulur
    (left join + COALESCE). Satir sayisi degismez."""
    from pyspark.sql import functions as F
    ciftler, alinan, oteki_adi = _ekle_ciftleri(df.columns, diger.columns, grup, anahtar=[cift])
    gecici, adlar = ["AMP_EY_%d" % no], ["AMP_EYD_%d_%d" % (no, i) for i in range(len(grup))]
    sag = _spark_sag(diger, ciftler, alinan, adlar, gecici, oteki_adi, belirsiz_at=True)
    sag, yayin = _spark_yayin_hazirla(df, sag, oteki_adi)
    kosul = _spark_kosul(df, sag, ciftler, gecici)[0]
    if not yayin:
        _sirali_parca_ayarla(df)
    cikti = df.join(F.broadcast(sag) if yayin else sag, kosul, "left")
    for t, a in zip(grup, adlar):
        cikti = cikti.withColumn(t["ad"], F.coalesce(F.col("`%s`" % t["ad"]), F.col(a)))
    return cikti.drop(*(gecici + adlar))


def spark_ekle(df, diger, grup):
    """grup: ayni tablodan ayni eslesmeyle alinan «ekle» tanimlari. df'e o kolonlari TEK left join ile ekler; df'in satir sayisi
    DEGISMEZ (oteki tabloda ayni anahtar icin alinan degerleri FARKLI birden cok satir varsa nedeniyle durur; anahtari bos olan
    oteki satirlar eslesmez, sayilmaz). Kolon adlari buyuk / kucuk harf ayirmadan bulunur; tipleri farkli eslesme kolonlari metin
    olarak karsilastirilir. Tanim "yalniz_eslesen" tasiyorsa KARSILIGI OLMAYAN SATIRLAR CIKAR (inner join; satir sayisi azalir).
    "yedek" eslesmeler asil eslesmeden SONRA sirayla uygulanir (bos kalan deger doldurulur)."""
    from pyspark.sql import functions as F
    ciftler, alinan, oteki_adi = _ekle_ciftleri(df.columns, diger.columns, grup)
    gecici = ["AMP_EK_%d" % i for i in range(len(ciftler))]
    duzey, ust = _duzey(grup[0]), None
    sag = _spark_sag(diger, ciftler, alinan, [t["ad"] for t in grup], gecici, oteki_adi, duzey=duzey)
    if duzey and _onceki(grup[0]):          # (katsayisi olmayan tarih: en yakin onceki tarihin katsayisi)
        sag, ust = _spark_onceki_doldur(df, sag, gecici, [t["ad"] for t in grup], duzey)
    sag, yayin = _spark_yayin_hazirla(df, sag, oteki_adi)
    kosul, sol_tip, sag_tip, sayisal = _spark_kosul(df, sag, ciftler, gecici, duzey, ust)
    if duzey:
        # TUTAR DUZELTME: katsayi yeni kolonun adiyla geldi; yerine tutar x katsayi (ya da tutar / katsayi) yazilir
        if not yayin:
            _sirali_parca_ayarla(df)
        cikti = df.join(F.broadcast(sag) if yayin else sag, kosul, "left").drop(*gecici)
        sol_ad = dict((c.lower(), c) for c in df.columns)
        for t in grup:
            d = duzelt(t)
            if str(d["kolon"]).lower() not in sol_ad:
                raise RuntimeError("«%s» için düzeltilecek «%s» kolonu tabloda yok." % (t["ad"], d["kolon"]))
            tutar = F.col("`%s`" % sol_ad[str(d["kolon"]).lower()].replace("`", "``")).cast("double")
            k = F.col("`%s`" % t["ad"]).cast("double")
            tutar, k = F.when(~F.isnan(tutar), tutar), F.when(~F.isnan(k), k)         # (sayi olmayan deger (NaN) BOSTUR; pandas ikiziyle ayni)
            deger = (tutar * k) if d["islem"] == "carp" else F.when(k != 0, tutar / F.when(k != 0, k))       # (0'a bolme: bos)
            if d.get("yoksa") == "ayni":
                deger = F.when(k.isNull(), tutar).otherwise(deger)
            cikti = cikti.withColumn(t["ad"], deger)
        return cikti
    if yayin:
        cikti = df.join(F.broadcast(sag), kosul, "inner" if grup[0].get("yalniz_eslesen") else "left").drop(*gecici)
    else:
        _sirali_parca_ayarla(df)
        if grup[0].get("yalniz_eslesen"):
            # (kosul, on suzmeden ONCEKI df'in kolonlariyla kuruldu: suzulmus df ayni kolonlari tasir, kosul gecerli kalir)
            return _spark_on_suz(df, sag, ciftler, gecici, sol_tip, sag_tip, sayisal).join(sag, kosul, "inner").drop(*gecici)
        cikti = df.join(sag, kosul, "left").drop(*gecici)
    if not grup[0].get("yalniz_eslesen"):
        for no, cift in enumerate(grup[0].get("yedek") or []):
            cikti = _spark_yedek(cikti, diger, grup, cift, no)
    return cikti


def spark_uygula(df, turet, digerler=None):
    """Turetilen kolonlari SIRAYLA ekler: bir tanim kaynak kolonlara ve kendinden ONCE eklenen yeni kolonlara bakabilir.
    digerler: «ekle» turu icin oteki tablonun DataFrame'ini veren islev (tablo adi -> DataFrame | None) ya da sozluk."""
    for ne, x in _ekle_gruplari(turet):
        if ne == "tek":
            df = df.select("*", _spark_ifade(df, x).alias(x["ad"]))
        else:
            df = spark_ekle(df, _diger_iste(digerler, x[0]["tablo"], x[0]["ad"]), x)
    return df


# ===========================================================================
# OTEKI TABLONUN KAPSAMI: kolon alinan (oteki) tablonun satirlarindan KACININ eslesme degeri bir tabloda (URETILEN tabloda)
# GECIYOR. «Çıkan satır» ana tablonun satirlarini sayar; bu sayim TERS YONU sayar: oteki tablonun (or. hedef kitle) hangi
# satirlari uretilen tabloda yer ALMADI (ana tabloda karsiligi yok ya da karsiligi olan satirlar filtreyle cikti).
# Iki tablo da YALNIZ eslesme kolonlariyla okunur; uretilen tablo once farkli eslesme degerlerine indirilir. Eslesme kurali
# kolon ekleyen birlestirmeyle AYNI (_spark_kosul). Yayinlama (broadcast) sayim boyunca KAPATILIR: surucu -> yurutucu
# baglantisi olmayan ortamda yayin icin toplanan gorev sonucu cekilemez (bkz. on suzme aciklamasi). Sonuc tek satirdir.
# ===========================================================================
KAPSAM_EN_COK = 12              # (bir tabloda en cok bu kadar oteki tablo eslesmesi sayilir)
_YAYIN_AYARI = "spark.sql.autoBroadcastJoinThreshold"


def spark_kapsam(df, diger, ciftler):
    """ciftler: [[df kolonu, diger kolonu], ...]. Doner: {"satir": diger'in satiri, "bulunan": eslesme degeri df'te GECEN satir,
    "bulunmayan" (= satir - bulunan), "bos": eslesme kolonu bos oldugu icin eslesemeyen satir (bulunmayanin icinde),
    "anahtar": diger'de farkli (dolu) eslesme degeri, "bulunan_anahtar"}. Kolon adlari buyuk / kucuk harf ayirmadan bulunur;
    olmayan kolon nedeniyle RuntimeError."""
    from pyspark.sql import functions as F
    sol_ad, sag_ad = dict((str(c).lower(), c) for c in df.columns), dict((str(c).lower(), c) for c in diger.columns)
    temiz = []
    for cift in ciftler or []:
        sol, sag = str(cift[0]), str(cift[1])
        if sol.lower() not in sol_ad:
            raise RuntimeError("eşleşme kolonu «%s» bu tabloda yok" % sol)
        if sag.lower() not in sag_ad:
            raise RuntimeError("eşleşme kolonu «%s» öteki tabloda yok" % sag)
        temiz.append((sol_ad[sol.lower()], sag_ad[sag.lower()]))
    if not temiz:
        raise RuntimeError("eşleşme kolonu yazılmamış")
    q = lambda ad: F.col("`%s`" % ad.replace("`", "``"))        # noqa: E731
    gecici = ["AMP_EK_%d" % i for i in range(len(temiz))]
    sag = diger.select(*[q(g).alias(a) for (_s, g), a in zip(temiz, gecici)])
    tipler, dolu = dict(sag.dtypes), None
    for a in gecici:                                    # (bir eslesme kolonu bos olan satir hicbir satirla eslesmez; NaN da bostur)
        var = (F.col(a).isNotNull() & ~F.isnan(F.col(a))) if tipler[a] in ("float", "double") else F.col(a).isNotNull()
        dolu = var if dolu is None else (dolu & var)
    sag = sag.groupBy(*gecici).agg(F.count(F.lit(1)).alias("AMP_KP_N"))
    sol_kolonlar = []
    for s_, _g in temiz:
        if s_ not in sol_kolonlar:
            sol_kolonlar.append(s_)
    sol = df.select(*[q(s_) for s_ in sol_kolonlar]).distinct()
    oturum, eski, degisti = None, None, False
    try:
        oturum = df.sparkSession if hasattr(df, "sparkSession") else df.sql_ctx.sparkSession
        eski = oturum.conf.get(_YAYIN_AYARI, None)
        oturum.conf.set(_YAYIN_AYARI, "-1")
        degisti = True
    except Exception:           # pylint: disable=broad-except
        pass                    # (ayar yazilamadi: sayim yine yapilir)
    try:
        t = sag.agg(F.sum("AMP_KP_N"), F.sum(F.when(dolu, F.col("AMP_KP_N")).otherwise(0)), F.sum(F.when(dolu, 1).otherwise(0))).collect()[0]
        dolu_sag = sag.where(dolu)
        kosul = _spark_kosul(sol, dolu_sag, temiz, gecici)[0]
        b = dolu_sag.join(sol, kosul, "left_semi").agg(F.sum("AMP_KP_N"), F.count(F.lit(1))).collect()[0]
    finally:
        if degisti:
            try:
                if eski is None:
                    oturum.conf.unset(_YAYIN_AYARI)
                else:
                    oturum.conf.set(_YAYIN_AYARI, eski)
            except Exception:   # pylint: disable=broad-except
                pass
    satir, dolu_satir, bulunan = int(t[0] or 0), int(t[1] or 0), int(b[0] or 0)
    return {"satir": satir, "bulunan": bulunan, "bulunmayan": satir - bulunan, "bos": satir - dolu_satir,
            "anahtar": int(t[2] or 0), "bulunan_anahtar": int(b[1] or 0)}


def kapsam_say(df, ekler, digerler):
    """Isin cagirdigi tek islev; HATA VERMEZ. ekler: [{"tablo", "ciftler": [[df kolonu, oteki tablonun kolonu]]}].
    Doner: {"satirlar": [{"tablo", "ciftler", + spark_kapsam'in sayilari | "neden"}], "sn"}."""
    import time
    bas, satirlar = time.time(), []
    for e in (ekler or [])[:KAPSAM_EN_COK]:
        if not isinstance(e, dict) or not e.get("tablo"):
            continue
        kayit = {"tablo": str(e["tablo"]), "ciftler": [[str(c[0]), str(c[1])] for c in (e.get("ciftler") or []) if isinstance(c, (list, tuple)) and len(c) == 2]}
        try:
            diger = digerler(kayit["tablo"]) if callable(digerler) else (digerler or {}).get(kayit["tablo"])
            if diger is None:
                raise RuntimeError("%s tablosu okunamadı (işin girdileri arasında yok)" % kayit["tablo"].split(".")[-1])
            kayit.update(spark_kapsam(df, diger, kayit["ciftler"]))
        except Exception as hata:       # pylint: disable=broad-except
            kayit["neden"] = str(hata).split("\n")[0][:300]
        satirlar.append(kayit)
    return {"satirlar": satirlar, "sn": int(round(time.time() - bas))}


def _metin_deger(v):
    """Spark'in sayiyi metne cevirmesiyle AYNI yazim (tam sayi degerli ondalik pandas'ta «5.0» gorunur)."""
    import pandas as pd
    if v is None or (isinstance(v, float) and v != v) or v is pd.NaT:
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def _pandas_seri(pdf, t):
    import pandas as pd
    tr = tur(t)
    if tr == "kural":
        s = pd.Series(t["diger"], index=pdf.index, dtype=object)
        atanmadi = pd.Series(True, index=pdf.index)
        for k in t["kurallar"]:
            m = on_filtre.pandas_maske(pdf, k["kosullar"]) & atanmadi
            s[m] = k["etiket"]
            atanmadi = atanmadi & ~m
        return s
    ad = dict((str(c).lower(), c) for c in pdf.columns)
    c = pdf[ad[str(t["kolon"]).lower()]]
    if tr == "tarih_parca":
        z = pd.to_datetime(c, errors="coerce")
        hg = z.dt.dayofweek + 1
        s = {"yil_ay": z.dt.year * 100 + z.dt.month, "yil": z.dt.year, "ay": z.dt.month, "hafta_gunu": hg,
             "hafta_sonu": (hg >= 6).astype(float).where(z.notna()), "saat": z.dt.hour}[t["parca"]]
        return s.astype("Int64")
    if tr == "gun_farki":
        a, b = pd.to_datetime(c, errors="coerce").dt.normalize(), pd.to_datetime(pdf[ad[str(t["kolon2"]).lower()]], errors="coerce").dt.normalize()
        return (a - b).dt.days.astype("Int64")
    if tr == "aralik":
        x, e = pd.to_numeric(c, errors="coerce"), aralik_etiketleri(t["sinirlar"])
        s = pd.Series(e[-1], index=pdf.index, dtype=object)
        for i in range(len(t["sinirlar"]) - 1, -1, -1):
            s[x < float(t["sinirlar"][i])] = e[i]
        s[x.isna()] = None
        return s
    if tr == "seyrek":
        tut = set(t["tut"])

        def sec(v):
            m = _metin_deger(v)
            return None if m is None else (m if m in tut else t["diger"])
        return pd.Series([sec(v) for v in c.tolist()], index=pdf.index, dtype=object)
    if t.get("aile") == "sayi":
        return c.where(~pd.to_numeric(c, errors="coerce").isin([float(on_filtre._sayi(v)) for v in t["degerler"]]))
    return c.where(~pd.Series([_metin_deger(v) for v in c.tolist()], index=pdf.index, dtype=object).isin(list(t["degerler"])))


def _bos_mu(v):
    import pandas as pd
    return v is None or (isinstance(v, float) and v != v) or v is pd.NaT or v is getattr(pd, "NA", None)


def _pandas_tarih_anahtari(seri, duzey):
    """_spark_tarih_anahtari'nin pandas ikizi: her satirin tarih anahtari (tam sayi) | None."""
    import pandas as pd

    def sayidan(n):
        if n is None:
            return None
        y8, a8, g8 = n // 10000, (n // 100) % 100, n % 100
        if 10000101 <= n <= 99991231 and 1 <= a8 <= 12 and 1 <= g8 <= 31 and y8 >= 1000:
            return n if duzey == "gun" else n // 100
        if duzey == "ay" and 100001 <= n <= 999912 and 1 <= n % 100 <= 12:
            return n
        return None

    def tarihten(z):
        if z is None or z is pd.NaT or z != z:
            return None
        return z.year * 10000 + z.month * 100 + z.day if duzey == "gun" else z.year * 100 + z.month
    if pd.api.types.is_datetime64_any_dtype(seri):
        return [tarihten(z) for z in seri.tolist()]
    if pd.api.types.is_numeric_dtype(seri) and not pd.api.types.is_bool_dtype(seri):
        return [sayidan(int(v)) if not _bos_mu(v) and float(v) == int(float(v)) else None for v in seri.tolist()]
    degerler = seri.tolist()
    metinler = [None if _bos_mu(v) else str(v).strip() for v in degerler]
    rakam = [m is not None and m.isdigit() and m.isascii() and len(m) in (6, 8) for m in metinler]
    tarihsel = [v if not _bos_mu(v) and not r else None for v, r in zip(degerler, rakam)]
    z = pd.to_datetime(pd.Series(tarihsel, dtype=object), errors="coerce").tolist() if any(v is not None for v in tarihsel) else [None] * len(degerler)
    return [sayidan(int(m)) if r else tarihten(t_) for m, r, t_ in zip(metinler, rakam, z)]


def _pandas_esle(pdf, diger, grup, anahtar=None):
    """(pdf satirlarinin eslesme anahtari | None, alinan kolon basina {anahtar: deger}, oteki tablodaki dolu anahtarlar).
    Ayni anahtar birden cok satirdaysa alinan degerler AYNI olmalidir; degilse nedeniyle durur. YEDEK eslesmede (anahtar
    verilmisse) durmaz: degerleri farkli olan anahtarlar eslesmeden cikarilir (spark ile ayni kural)."""
    import pandas as pd
    ciftler, alinan, oteki_adi = _ekle_ciftleri(pdf.columns, diger.columns, grup, anahtar)
    sayisal = pd.api.types.is_numeric_dtype
    # ayni tipte ya da ikisi de sayiysa dogrudan karsilastirilir (5 ile 5.0 esittir); degilse (or. biri metin) metin olarak
    metin_ = [not (str(pdf[s_].dtype) == str(diger[g].dtype) or (sayisal(pdf[s_]) and sayisal(diger[g]))) for s_, g in ciftler]

    def anahtarlar(cerceve, kolonlar_):
        """Her satirin eslesme anahtari (demet) | None (bir kolonu bos)."""
        cikti = []
        for satir in zip(*[cerceve[k].tolist() for k in kolonlar_]):
            cikti.append(None if any(_bos_mu(v) for v in satir) else tuple(_metin_deger(v) if m else v for v, m in zip(satir, metin_)))
        return cikti
    duzey = _duzey(grup[0]) if anahtar is None else None
    if duzey:                               # (tutar duzeltme: iki tarih kolonu TARIH ANAHTARI olarak karsilastirilir)
        anahtarlar = lambda cerceve, kolonlar_: [None if v is None else (v,) for v in _pandas_tarih_anahtari(cerceve[kolonlar_[0]], duzey)]     # noqa: E731
    sag_anahtar = anahtarlar(diger, [g for _s, g in ciftler])
    haritalar, belirsiz = [], set()
    for k in alinan:
        harita = {}
        for a, v in zip(sag_anahtar, diger[k].tolist()):
            if a is None:
                continue
            if a in harita and not ((_bos_mu(harita[a]) and _bos_mu(v)) or harita[a] == v):
                if anahtar is None:
                    raise _ekle_cok_satir(oteki_adi, ciftler, duzey)
                belirsiz.add(a)
            harita[a] = v
        haritalar.append(harita)
    if belirsiz:
        haritalar = [dict((a, v) for a, v in h.items() if a not in belirsiz) for h in haritalar]
        _belirsiz_yaz(oteki_adi, ciftler)
    return anahtarlar(pdf, [s_ for s_, _g in ciftler]), haritalar, set(a for a in sag_anahtar if a is not None)


def pandas_ekle(pdf, diger, grup):
    """spark_ekle ile AYNI kural, pandas ile: left join; satir sayisi ve sirasi degismez; bos anahtar eslesmez; tipleri farkli
    eslesme kolonlari metin olarak karsilastirilir. "yalniz_eslesen": anahtari oteki tabloda olmayan satirlar cikar (sira korunur).
    "yedek": bos kalan deger, sirayla yedek eslesmelerin degeriyle doldurulur."""
    import pandas as pd
    sol_anahtar, haritalar, var = _pandas_esle(pdf, diger, grup)
    bul = lambda harita, anahtarlar_: [None if a is None or _bos_mu(harita.get(a)) else harita[a] for a in anahtarlar_]        # noqa: E731
    if _onceki(grup[0]):                    # (en yakin onceki tarihin DOLU katsayisi; spark_ekle ile ayni kural)
        import bisect

        def bul(harita, anahtarlar_):       # noqa: F811
            dolu = sorted((a[0], v) for a, v in harita.items() if not _bos_mu(v))
            sirali = [a for a, _v in dolu]
            konum = [(-1 if a is None else bisect.bisect_right(sirali, a[0]) - 1) for a in anahtarlar_]
            return [dolu[i][1] if i >= 0 else None for i in konum]
    degerler = [bul(h, sol_anahtar) for h in haritalar]
    if not grup[0].get("yalniz_eslesen"):
        for cift in grup[0].get("yedek") or []:
            sol2, haritalar2, _var = _pandas_esle(pdf, diger, grup, [cift])
            degerler = [[v if v is not None else y for v, y in zip(d, bul(h2, sol2))] for d, h2 in zip(degerler, haritalar2)]
    cikti = pdf.copy()
    sol_ad = dict((str(c).lower(), c) for c in pdf.columns)
    for t, d in zip(grup, degerler):
        dz = duzelt(t)
        if dz:                              # TUTAR DUZELTME: tutar x katsayi (ya da tutar / katsayi; 0'a bolme bos)
            if str(dz["kolon"]).lower() not in sol_ad:
                raise RuntimeError("«%s» için düzeltilecek «%s» kolonu tabloda yok." % (t["ad"], dz["kolon"]))
            tutar = pd.to_numeric(pdf[sol_ad[str(dz["kolon"]).lower()]], errors="coerce").astype(float)
            k = pd.to_numeric(pd.Series(d, index=pdf.index, dtype=object), errors="coerce").astype(float)
            deger = tutar * k if dz["islem"] == "carp" else (tutar / k.where(k != 0))
            cikti[t["ad"]] = deger.where(k.notna(), tutar) if dz.get("yoksa") == "ayni" else deger
            continue
        cikti[t["ad"]] = pd.Series(d, index=pdf.index, dtype=object)
    if grup[0].get("yalniz_eslesen"):
        cikti = cikti[pd.Series([a is not None and a in var for a in sol_anahtar], index=pdf.index)]
    return cikti


def pandas_uygula(pdf, turet, digerler=None):
    """Ayni kural, pandas ile (kaynak tablo degismez: kopya doner). digerler: «ekle» icin oteki tablonun pandas DataFrame'i
    (islev ya da sozluk)."""
    cikti = pdf.copy()
    for ne, x in _ekle_gruplari(turet):
        if ne == "tek":
            cikti[x["ad"]] = _pandas_seri(cikti, x)        # (sirayla: onceki yeni kolonlar da gorulur)
        else:
            cikti = pandas_ekle(cikti, _diger_iste(digerler, x[0]["tablo"], x[0]["ad"]), x)
    return cikti


def daraltir(turet):
    """Tanimlar tablonun SATIR SAYISINI azaltir mi (karsiligi olmayan satirlari cikaran «ekle» var mi). Satir sayisini filtre
    gibi degistirdigi icin, «filtre yoksa» kisayollari (dosya bilgilerinden olcu gibi) bunu da filtre saymalidir."""
    return any(tur(t) == "ekle" and t.get("yalniz_eslesen") for t in turet or [])


def ekle_tablolari(turet):
    """Tanimlarin kolon aldigi OTEKI tablolar (sirali, tekil): islerin ek girdileri."""
    cikti = []
    for t in turet or []:
        if tur(t) == "ekle" and t.get("tablo") and t["tablo"] not in cikti:
            cikti.append(t["tablo"])
    return cikti
