# -*- coding: utf-8 -*-
"""fe_agent/tablo_yorum.py - KAYNAK TABLONUN DIL MODELI YORUMU («Kaynak Tablolar», 2 Genel Bakis ve 03).

ANALIZIN DAYANAGI: TABLONUN TAMAMI (kolon ozeti olmadan yorum BASLAMAZ)
  - KOLON OZETI (tablonun tamami; tam_ozet / ozet_spark): dil modeline giden BUTUN kolon sayilari buradandir
    (ozet_ayrintisi + ozet_hukumleri): bos orani, farkli deger sayisi; kategorik kolonda DEGERLERI satir sayisi ve payiyla
    (dagilim dosyasindan: tablonun butun degerleri sayilmistir), sayi kolonunda dagilim (en kucuk, yuzdelikler, medyan,
    ortalama, en buyuk, standart sapma, sifir / negatif satir payi), tarih kolonunda aralik, metin kolonunda uzunluk ve
    turu; «her satirda farkli (benzersiz)», «tek degerli», «tamami bos» HUKUMLERI. Olcusu ORNEKLEMDEN gelen kolon
    (cok buyuk tabloda hizli tarama) «örneklemde» diye yazilir; tablonun tamami diye sunulmaz.
  - ORNEK DEGERLER (ekranda gorulen ilk N satir): YALNIZ kolonun ne tuttugunu anlamak icin birkac ornek deger
    (bulgular). Bu satirlardan dil modeline HICBIR SAYI gitmez: 20 satirin doluluk / dagilim sayisi tabloyu anlatmaz.
    SATIR SECIMI (kullanici secer; t["yorum_satir"] = {"yontem", "satir"}; kaynak_sayfa.yorum_satir_*):
      "ilk"    ilk N satir (tablo taranmaz);
      "hedef"  tablodan RASTGELE N satir, hedefin deger paylari tablodakiyle ayni (ozet tarifinin "satir" modu);
      "tabaka" tablodan RASTGELE N satir, hedef x donem x segment bilesimleri tablodaki paylariyla (kota once hedefe,
               sonra hedefin icinde donem x segmente dagitilir: ozet_spark.kota_dagit_kademeli);
      "tamami" kolonlar arasi bulgularin HEPSI yorumdan ONCE tablonun tamaminda sayilir; ornek degerler rastgele
               YORUM_TAMAMI_SATIR satirdan.
    Rastgele secim yorum isinin icinde bir Spark isidir (iptal edilebilir). SECILEN HAM SATIRLAR SAKLANMAZ: sonuc dosyasi
    okunur okunmaz silinir; t["yorum_satir_kayit"]'ta yalniz turetilmis veri (ornek deger metni, bulgu adaylari, secim
    bilgisi) durur. Secim / yapilandirma / ozet degismedikce tablo yeniden taranmaz. KENDILIGINDEN yenilemeler (aciklama,
    ozet, sayim degisince) tabloyu HIC taramaz: kayit varsa onu kullanir, yoksa ilk satirlara duser ve yorumun
    "secim"ine dustu = True yazar (ekranda sari cip). «Tablonun Tamamı»nda satirlari getiren Spark isi DUSERSE de yorum dusmez:
    ornek degerler ilk satirlardan alinir, sayim ve kirilimlar yine tablonun tamaminda yapilir; "secim"e dustu ile birlikte
    "neden" (isin hatasi) yazilir.
  - KOLONLAR ARASI BULGULAR (fe_agent/kolon_iliski.py + iliski_tam.py; yalniz Python / Spark): ADAY iliskiler secilen
    satirlarda bulunur (kolon ozeti hesaplanirken tablodan rastgele secilen satirlar; ozet eskiyse ilk
    kolon_iliski.ILK_SATIR satir), sonra her aday TABLONUN BUTUN SATIRLARINDA sayilir:
      1) kolon ozetinin tam taramasi sayar (ozet["iliski"] bulgularinda "tam");
      2) saymadiysa YORUM ISI sayar (ks.yorum_tam_say; ozet tarifinin "iliski" modu): «Dil Modeline Yorumlat» her satir
         seciminde sayilmamis bulgulari ve gecerli kaydi olmayan kirilimlari yorumdan ONCE tablonun tamaminda saydirir
         (TEK IS; ekranda ayri «say» dugmesi yok). Duzenleme blogundaki «Tablonun Tamamında Say» ayni sayimi tek basina
         calistirir (kaynak_sayfa.iliski_say_baslat). YALNIZ sayim calisir;
         sonuc t["iliski_tam"]'da durur ve tam_sayimi_isle ile bulgulara islenir; sayim bitince yorum kendiliginden
         yenilenir (sayim_degisti). Sayfaya giden kayitta (alan_kaydi -> _canli_iliski) yorumdan SONRA yapilan sayim da
         gorunur ve her bulgu "anahtar" tasir.
  - KOLONUN DEGERLERI (kolon_degerleri): ekrandaki «Değerler» sutununu KOD yazar (kolon ozeti + dagilim dosyasi;
    tablonun tamami): kategorik kolonun BUTUN degerleri (en cok DEGER_SAYFA) satir sayisi ve payiyla, sayi kolonunun
    olculeri, tarih kolonunun araligi. Kisisel veri kolonunda deger yazilmaz. Dil modeli degerleri KISALTAMAZ
    (llm.SISTEM_TABLO_YORUM kural 11): «(A, B, ...)» gibi liste kisaltma_suz ile atilir ve bir kez daha UYARI ile istenir.
  - KIRILIMLAR (kaynak_sayfa.kirilim_* + iliski_tam.kirilim; Spark, TEK tarama): hedef / segment / donem (ay) kolonlarinin
    HER DEGERI icin satir, pay, hedef orani ve sayi kolonlarinin dolu / toplam / ortalama / en kucuk / en buyuk degeri.
    Sayim isinin icinde hesaplanir (ayri is turu yok); icerik kirilim.json dosyasinda, kunyesi t["kirilim"]'da durur.
    Dil modeline kirilim_satirlari ile, platformun bu tabloda yapabilecegi islemler islem_satirlari ile verilir
    («YAPILABİLECEK İŞLEMLER»: baz tabloda oran / pay / fark URETILMEZ, yalniz ham ozetler). Dil modeli sayi hesaplamaz.
    Tablonun tamaminda sayilmamis bulgu icin dil modeli «hep / her zaman / aynıdır» yazamaz (govde ve kanit_suz).
  - TAM KOPYA SATIR tablonun tamaminda sayilmaz; «teki kalsın» ile yazilan tabloda olmadigi bilinir (genel_bilgi),
    otekilerde dil modeline «hukum verme» denir.

NE YAPAR
  «Dil Modeline Yorumlat»: ornek degerler icin SECILEN satirlar (ilk N / rastgele N / tablonun tamami) okunur; kolon ozeti, dagilim dosyasi,
  kolonlar arasi bulgular, varsa Tablo Aciklamasi, kolon aciklamalari ve KULLANICININ yorumlari / duzeltmeleri
  (kullanici_bilgisi: KESIN BILGI) tek metinde (govde) dil modeline verilir. Dil modeli yazar: tablo ne tutuyor, her
  kolon ne, bulgular ne anlama geliyor, hassas bilgiler, veri kalitesi, modele girecek veri icin neler uretilebilir.
  CIFT DIKIS (dil modeli yazar, kod denetler); denetimden gecmeyen CUMLE ekrana cikmaz:
    - sayi: yazdigi her sayi kendisine verilen metinde gecmelidir (_sayi_suz);
    - hukum: kolon ozetiyle celisen «benzersiz / tek degerli / bos» (hukum_suz);
    - iliski: KOLONLAR ARASI BULGULAR'da olmayan iliski, kolonun gereksiz olduguna dair hukum, girdide olmayan alt
      cizgili ad (kanit_suz).

KISISEL VERI
  Kisisel veri kolonunun (kolon adi / deger deseni: sozluk._ornek_guvenli_mi; ozetin «saklanmaz» dedikleri) ve ozetin
  tablonun tamaminda KIMLIK BENZERI buldugu kolonun HICBIR gercek degeri dil modeline gitmez (en kucuk / en buyuk dahil):
  yalniz sekil bilgisi (uzunluk, karakter turu, kelime sayisi). Iliski satirlarinda yalniz kolon ADLARI ve satir sayilari.

KULLANICININ DUZELTMELERI VE KENDI YORUMLARI (ekranda «Düzenle» ve «Sizin Yorumunuz»)
  - duzenle: SON yorumun ozeti, kolon yorumlari ve maddeleri duzeltilir / cikarilir. Dil modelinin yazdigi DEGISMEZ:
    duzeltme kayitta "elle" olarak ayri durur ({"ozet", "kolon": {ad: metin}, "<bolum>": {"<sira>": metin | ""}});
    geri alinir. Okunan metin: gecerli_yorum. Kolon duzeltmesi 03'teki kolon yorumuyla AYNI kayittir (kolon_yorum, elle).
  - not_yaz: kullanicinin tabloya yazdigi yorumlar (t["yorum_not"]; kalici, yorum yenilense de durur).
  - Ikisi de sonraki yorumlatmada dil modeline KESIN BILGI olarak gider; elle duzenlenen kolon yorumu yeni yorumda da
    kullanicininkidir. bekleyen: dil modelinin henuz okumadigi yorum / duzeltme sayisi.

SAKLAMA (tablonun kaydinda)
  t["yorumlar"]    : [{"zaman", "satir", "aciklama", "aciklama_onay", "yorum" (dil modelinin yazdigi), "elle" (kullanicinin
                       duzeltmeleri), "iliski" (bulgular ve dayanagi), "ozet" (ozet_dayanagi: tam mi, satir, orneklemden
                       kolon sayisi), "dayanak": "ozet" (kolon sayilari kolon ozetinden; eski kayitlarda yok), "kullanici",
                       "gordu"}]; YALNIZ SON yorum durur (YORUM_EN_COK = 1: tarihce
                     tutulmaz; eski kayitlardaki onceki yorumlar sayfaya gitmez ve ilk yeni yorumda silinir).
  t["kolon_yorum"] : {kolon: {"metin", "elle"}}; 03'te gorunur. "elle" ise dil modeli o kolonun yorumunu DEGISTIRMEZ.
  t["yorum_not"]   : [{"no", "metin", "zaman"}]
  t["iliski_tam"]  : {"zaman", "sure", "satir", "filtre", "turet", "bulgular": {anahtar: tam}} (kaynak_sayfa.iliski_tam_kaydi:
                     kolon ozetinden eskiyse ya da on filtre / yeni kolonlar degistiyse KULLANILMAZ)
KENDILIGINDEN YENILEME
  Tablo Aciklamasi sonradan yazilir / degisirse (aciklama_degisti) ve tablonun tamaminda sayim bitince (sayim_degisti)
  yorum ayni satir sayisiyla kendiliginden yenilenir. Onceki yorumun dil modeli metni yenisine VERILMEZ (dayanaksiz
  cumlesi tasinmasin); kullanicinin duzeltmeleri verilir.
"""
import re
import threading
import time

from fe_agent.akis_durum import AdimHatasi

YORUM_EN_COK = 1            # tabloda saklanan yorum sayisi: YALNIZ SONUNCUSU (tarihce tutulmaz; yenisi gelince eskisi duser)
KOLON_EN_COK = 120          # dil modeline giden en cok kolon
ORNEK_DEGER = 5             # guvenli kolonda gosterilen ornek deger sayisi (gorulen satirlardan; sayisiz)
DEGER_EN_COK = 60           # kategorik kolonda TABLONUN TAMAMINDAN dil modeline yazilan deger sayisi (satir sayisi ve payiyla)
DEGER_KADEME = (60, 30, 12, 6)     # dil modeline giden metin butceyi asarsa kolon basina deger sayisi sirayla dusurulur
DEGER_SAYFA = 60            # ayni degerlerin EKRANDA («Değerler» sutunu) yazilan en cok sayisi; kalani «N değer daha» diye soylenir
KIRILIM_METIN_DEGER = 30    # kirilimda bir kolonun dil modeline giden en cok degeri
KIRILIM_METIN_OLCU = 8      # kirilimda dil modeline giden en cok sayi kolonu
KIRILIM_BUTCE = 9000        # kirilim satirlarinin toplam uzunlugu (asarsa sayi kolonlari azaltilir)
NOT_EN_COK = 30             # kullanicinin bir tabloya yazabilecegi yorum sayisi
NOT_EN_UZUN = 1500
OZEL_DEGERLER = (-999999, -99999, -9999, -999, -99, -1, 999, 9999, 99999, 999999)
METIN_EN_UZUN = 1400        # yorumdaki bir madde / kolon yorumu (asarsa CUMLE sinirinda kesilir: yarim cumle kalmaz)
OZET_EN_UZUN = 1800
MADDE_EN_COK = 30
ZAMAN_ASIMI = 240.0
OZET_GEREK = "Önce kolon özetini hesaplayın: yorum ilk satırlarla birlikte kolon özetine dayanır."
ACIKLAMA_BUTCE = 3000
# («Öncekine Göre Değişen» bolumu kaldirildi; eski kayitlarda duran "degisim" listesi okunmaz, ekrana cikmaz)
BOLUMLER = (("iliskiler", "Kolonlar Arası İlişkiler"), ("hassas", "Hassas Bilgiler"), ("kalite", "Veri Kalitesi"),
            ("uretilebilir", "Modele Girecek Veri İçin Üretilebilecekler"))


# ===========================================================================
# 1) BULGULAR (yalniz Python; butun sayilar burada)
# ===========================================================================
def _metin(v):
    from fe_agent import kaynak_sayfa as ks
    return ks._hucre(v)


def _tarih_serisi(s):
    from fe_agent import kolon_iliski
    return kolon_iliski.tarih_serisi(s)


def _karakter_turu(metinler):
    """Degerlerin karakter turu (deger yazilmaz): yalniz rakam / onaltilik / harf / harf ve rakam / karisik."""
    if not metinler:
        return ""
    if all(re.match(r"^-?\d+$", m) for m in metinler):
        return "yalnız rakam"
    if all(re.match(r"^[0-9A-Fa-f]+$", m) for m in metinler):
        return "rakam ve A-F harfleri (onaltılık kod görünümünde)"
    if all(re.match(r"^[^\W\d_]+(?:[ .'-][^\W\d_]+)*$", m, re.U) for m in metinler):
        return "yalnız harf (kelimeler)"
    if all(re.match(r"^[0-9A-Za-z]+$", m) for m in metinler):
        return "harf ve rakam (bitişik)"
    return "harf, rakam ve işaret karışık"


def _sayi_yaz(x):
    return _metin(round(float(x), 3))


def bulgular(df):
    """GORULEN satirlardan dil modeline giden ORNEK DEGERLER. Doner: {"satir", "kolon", "kolonlar": [satir metinleri],
    "genel": [satir metinleri], "hassas": [degeri bu satirlarda paylasilmayan kolonlar], "kisisel": [KISISEL VERI
    kolonlari (kolon adi ya da deger deseni): tablonun tamamindan gelen degerleri de PAYLASILMAZ, bkz. ozet_ayrintisi]}.
    SAYI YOKTUR (doluluk, farkli deger, dagilim, kopya satir): analizin butun sayilari tablonun TAMAMINDAN hesaplanan kolon
    ozetinden gelir (ozet_ayrintisi). Buradaki satirlar yalniz kolonun NE TUTTUGUNU gosterir: guvenli kolonda birkac ornek
    deger; kisisel veri / kimlik benzeri / uzun metin kolonunda yalniz sekil (uzunluk, karakter turu). Kolonlar arasi
    iliskiler de BURADA ARANMAZ (kolon_iliski.py, dayanagi belli satirlarda olcer)."""
    import pandas as pd
    from fe_agent import sozluk
    n = int(len(df))
    kolonlar = [str(c) for c in df.columns][:KOLON_EN_COK]
    satirlar, hassas, kisisel = [], [], []
    for k in kolonlar:
        s = df[k]
        dolu_m = [x for x in (_metin(v) for v in s.tolist()) if x != ""]
        sayisal = bool(pd.api.types.is_numeric_dtype(s)) and not pd.api.types.is_bool_dtype(s)
        try:
            guvenli, neden = sozluk._ornek_guvenli_mi(s, n, k)
        except Exception:       # pylint: disable=broad-except
            guvenli, neden = False, "denetlenemedi"
        t = _tarih_serisi(s)
        tarih = t is not None and int(t.notna().sum()) >= max(1, int(0.9 * len(dolu_m)))
        parca = ["%s | %s" % (k, "tarih" if tarih else "sayı" if sayisal else "metin")]
        try:
            if not dolu_m:
                parca.append("örnek satırlarda değer yok")
            elif guvenli or (tarih and not str(neden).startswith("kişisel veri")):
                # (tarih kolonu ilk satirlarda her satiri farkli diye «kimlik benzeri» sayilmaz: tarih kimlik degildir)
                ornek = []
                for x in dolu_m:                    # (ilk gorulen farkli degerler; sayilari YAZILMAZ)
                    if x not in ornek:
                        ornek.append(x)
                    if len(ornek) >= ORNEK_DEGER:
                        break
                parca.append("örnek değerler: " + ", ".join("«%s»" % str(d)[:40] for d in ornek))
                if tarih:
                    td = t.dropna()
                    if bool(((td.dt.hour != 0) | (td.dt.minute != 0) | (td.dt.second != 0)).any()):
                        parca.append("saat bilgisi taşıyor")
            else:
                hassas.append(k)
                if str(neden).startswith("kişisel veri"):
                    kisisel.append(k)
                uz = [len(x) for x in dolu_m]
                sekil = ["DEĞERLER PAYLAŞILMADI (%s)" % neden, "uzunluk %d - %d karakter" % (min(uz), max(uz)), _karakter_turu(dolu_m)]
                kelime = [len(x.split()) for x in dolu_m]
                if max(kelime) > 1:
                    sekil.append("kelime sayısı %d - %d" % (min(kelime), max(kelime)))
                parca += [x for x in sekil if x]
        except Exception:       # pylint: disable=broad-except
            pass                # (bu kolonun ornegi cikarilamadi: adi ve turu yine gider)
        satirlar.append("- " + " | ".join(parca))
    genel = []
    if len(df.columns) > len(kolonlar):
        genel.append("Tablonun %d kolonundan ilk %d tanesi incelendi." % (len(df.columns), len(kolonlar)))
    return {"satir": n, "kolon": len(kolonlar), "kolonlar": satirlar, "genel": genel, "hassas": hassas, "kisisel": kisisel}


_HASSAS_NEDEN = re.compile(r"^- (.+?) \| [^|]+ \| DEĞERLER PAYLAŞILMADI \(([^|]*)\)(?: \||$)")


def bulgu_tazele(bulgu):
    """SAKLANAN BULGU ESKI KURALLA YAZILMIS OLABILIR: kolon ADI yuzunden «kişisel veri» sayilmis ama bugunku kuralla sayilmayan
    kolon (or. banka KODU) kisisel listesinden cikar. Ornek degerleri saklanmadigi icin satiri «değer yok» olur; degerleri kolon
    ozetinden yine gorulur. Tablo yeniden okunmaz. bulgu DEGISMEZ; yenisi doner."""
    from fe_agent import sozluk
    cikan = []
    satirlar = list(bulgu.get("kolonlar") or [])
    for i, satir in enumerate(satirlar):
        m = _HASSAS_NEDEN.match(str(satir))
        if not m or not m.group(2).strip().startswith("kişisel veri (kolon adı:"):
            continue
        try:
            hala = sozluk._pii_ad_mi(m.group(1))
        except Exception:       # pylint: disable=broad-except
            hala = True
        if not hala:
            cikan.append(m.group(1))
            satirlar[i] = " | ".join(str(satir).split(" | ")[:2] + ["örnek satırlarda değer yok"])
    if not cikan:
        return bulgu
    return dict(bulgu, kolonlar=satirlar, hassas=[k for k in bulgu.get("hassas") or [] if k not in cikan],
                kisisel=[k for k in bulgu.get("kisisel") or [] if k not in cikan])


def kisisel_iceren(bulgu, iliski):
    """METIN KOLONU KISISEL VERI TASIYOR MU: KOLONLAR ARASI BULGULAR'da «A, B değerini içeriyor» cikmis ve B kisisel veri
    kolonuysa A da kisisel veri tasir (or. aciklama metninin icinde ad soyad, kimlik numarasi). O kolonun ornek degerleri dil
    modeline GITMEZ, degerleri ekranda yazilmaz ve kolon «Hassas Bilgiler» tablosuna nedeniyle girer. Tablonun tamaminda
    sayilmis ve HIC uyan satir bulunmamis bulgu sayilmaz. bulgu: bulgular() ciktisi; DEGISMEZ. Doner: (yeni bulgu, {kolon:
    [icindeki kisisel kolonlar]})."""
    from fe_agent import kolon_iliski
    kisisel, icinde = list(bulgu.get("kisisel") or []), {}
    for b in (iliski or {}).get("bulgular") or []:
        if not isinstance(b, dict) or b.get("tur") != "icerir" or len(b.get("kolonlar") or []) != 2 or b.get("zayif"):
            continue
        a, ic = [str(x) for x in b["kolonlar"]]
        x = kolon_iliski.tam_sayimi(b, iliski)
        if ic not in kisisel or a in kisisel or (x.get("durum") == "sayildi" and not x.get("uyan")):
            continue
        if ic not in icinde.setdefault(a, []):
            icinde[a].append(ic)
    if not icinde:
        return bulgu, {}
    yeni = dict(bulgu, kolonlar=list(bulgu.get("kolonlar") or []), hassas=list(bulgu.get("hassas") or []), kisisel=kisisel)
    for a, liste in icinde.items():
        neden = "kişisel veri içeriyor: %s" % ", ".join(liste)
        for i, satir in enumerate(yeni["kolonlar"]):
            parca = str(satir).split(" | ")
            if parca[0] != "- " + a or len(parca) < 2:
                continue
            # (ornek degerler atilir; degeri zaten paylasilmayan kolonda uzunluk / karakter turu bilgisi kalir)
            ek = parca[3:] if len(parca) > 2 and parca[2].startswith("DEĞERLER PAYLAŞILMADI") else []
            yeni["kolonlar"][i] = " | ".join(parca[:2] + ["DEĞERLER PAYLAŞILMADI (%s)" % neden] + ek)
        if a not in yeni["hassas"]:
            yeni["hassas"].append(a)
        yeni["kisisel"].append(a)
    return yeni, icinde


_HEDEF_SOZ = re.compile(r"hedef\w*\s+(?:oran|pay|ortalama|de[ğg]i[şs]ken|kolon)")


def hedef_suz(yorum, hedefler, kolonlar):
    """HEDEF SIZINTISI: «Modele Girecek Veri İçin Üretilebilecekler»de HEDEF kolonunu kullanan fikir (or. «segment için hedef
    oranı») ekrana cikmaz: hedeften uretilen degisken modele cevabi verir. hedefler: hedef rolundeki kolonlar (rol secilmemisse
    yalniz «hedef oranı / hedef değişkeni» diye yazilmis fikir atilir). Doner: (temiz yorum, [atilan fikrin basi ...])."""
    liste = yorum.get("uretilebilir")
    if not isinstance(liste, list):
        return yorum, []
    hedefler = [str(h) for h in hedefler or [] if h]
    adlar = sorted((str(k) for k in kolonlar), key=len, reverse=True)
    kalan, atilan = [], []
    for m in liste:
        if any(h in _gecen_kolonlar(str(m), adlar) for h in hedefler) or _HEDEF_SOZ.search(_kucuk(str(m))):
            atilan.append(str(m)[:80])
        else:
            kalan.append(m)
    if not atilan:
        return yorum, []
    return dict(yorum, uretilebilir=kalan), atilan


# KOLON ADININ OKUNUSU (kodun yazdigi yedek kolon yorumu icin): adin parcalari bilinen sozcuklerse Turkce okunur. Parcalardan
# biri bilinmiyorsa ad OKUNMAZ (yarim okunus yanlis anlam verir).
_AD_SOZ = {
    "NO": "numarası", "NUM": "numarası", "NUMARA": "numarası", "NUMARASI": "numarası", "ID": "kimliği", "KOD": "kodu", "KODU": "kodu",
    "CODE": "kodu", "TARIH": "tarihi", "TARIHI": "tarihi", "DATE": "tarihi", "TUTAR": "tutarı", "TUTARI": "tutarı", "AMOUNT": "tutarı",
    "AD": "adı", "ADI": "adı", "NAME": "adı", "SOYAD": "soyadı", "SOYADI": "soyadı", "TIP": "tipi", "TIPI": "tipi", "TYPE": "tipi",
    "TUR": "türü", "TURU": "türü", "FLAG": "bayrağı", "FLG": "bayrağı", "DURUM": "durumu", "DURUMU": "durumu", "STATUS": "durumu",
    "SAYI": "sayısı", "SAYISI": "sayısı", "ADET": "adedi", "ADEDI": "adedi", "ORAN": "oranı", "ORANI": "oranı", "BASVURU": "başvuru",
    "MUSTERI": "müşteri", "CUSTOMER": "müşteri", "ISLEM": "işlem", "HESAP": "hesap", "ACCOUNT": "hesap", "BANKA": "banka", "SUBE": "şube",
    "ALICI": "alıcı", "GONDEREN": "gönderen", "KART": "kart", "KARTI": "kartı", "KREDI": "kredi", "URUN": "ürün", "ODEME": "ödeme",
    "KANAL": "kanal", "SEGMENT": "segment", "DONEM": "dönem", "PERIOD": "dönem", "YIL": "yıl", "AY": "ay", "GUN": "gün", "SAAT": "saat",
    "ZAMAN": "zaman", "TMSTMP": "zaman damgası", "TIMESTAMP": "zaman damgası", "BAKIYE": "bakiye", "LIMIT": "limit", "FAIZ": "faiz",
    "VADE": "vade", "TAKSIT": "taksit", "MESAJ": "mesaj", "MESSAGE": "mesaj", "ACIKLAMA": "açıklama", "INFO": "bilgi", "BILGI": "bilgi",
    "SEHIR": "şehir", "IL": "il", "ILCE": "ilçe", "ULKE": "ülke", "DOVIZ": "döviz", "ADRES": "adres", "TELEFON": "telefon", "SKOR": "skor",
    "SCORE": "skor", "PUAN": "puan", "TARAF": "taraf", "PROJE": "proje", "KAYNAK": "kaynak", "SOURCE": "kaynak",
    "TCKN": "TC kimlik numarası", "VKN": "vergi kimlik numarası", "IBAN": "IBAN", "REF": "referans", "REFERANS": "referans", "SIRA": "sıra",
    "MAAS": "maaş", "GELIR": "gelir", "TOPLAM": "toplam", "ANAPARA": "anapara", "HEDEF": "hedef", "TARGET": "hedef", "KULLANICI": "kullanıcı",
    "FIRMA": "firma", "SIRKET": "şirket", "SEKTOR": "sektör", "MESLEK": "meslek", "YAS": "yaş", "CINSIYET": "cinsiyet", "DOGUM": "doğum",
    "UYGULAMA": "uygulama", "SIPARIS": "sipariş", "FATURA": "fatura", "SOZLESME": "sözleşme", "POLICE": "poliçe", "KAYIT": "kayıt",
    "GRUP": "grup", "GRUBU": "grubu", "SINIF": "sınıf", "SINIFI": "sınıfı", "FIYAT": "fiyat", "FIYATI": "fiyatı", "MIKTAR": "miktar"}


def ad_okunusu(ad):
    """Kolon adinin Turkce okunusu («BASVURU_NO» -> «başvuru numarası»); parcalardan biri bilinmiyorsa ""."""
    parca = [p for p in re.split(r"[^A-Za-z0-9ÇĞİÖŞÜçğıöşü]+", str(ad).replace(u"İ", "I").upper()) if p]
    parca = [p.replace(u"Ç", "C").replace(u"Ğ", "G").replace(u"Ö", "O").replace(u"Ş", "S").replace(u"Ü", "U") for p in parca]
    if not parca or any(p not in _AD_SOZ for p in parca):
        return ""
    return " ".join(_AD_SOZ[p] for p in parca)


def kod_yorumu(ad, o, aciklama=""):
    """YEDEK KOLON YORUMU (kod yazar): dil modeli kolon icin yorum yazmadiysa (ya da yazdigi denetimden gecemediyse) kolon
    «Yok» diye KALMAZ. Sirayla: kolon aciklamasi (kullanicinin / sozlugun verdigi) ya da adinin okunusu; kolon ozetinden tipi
    ve dolulugu. Butun bilgiler kodun bildikleridir; kolonun anlami tahmin edilmez (adin okunusu «Adına göre» diye yazilir)."""
    from fe_agent import ozet_aday
    s = []
    if str(aciklama or "").strip():
        s.append(str(aciklama).strip()[:300].rstrip(".") + ".")
    else:
        okunus = ad_okunusu(ad)
        if okunus:
            s.append("Adına göre %s." % okunus)
    o = o if isinstance(o, dict) else {}
    tip = ozet_aday.kolon_tipi(ad, o)
    if tip.get("detay"):
        s.append("Tipi: %s." % tip["detay"])
    if o and not o.get("bekliyor") and o.get("bos") is not None and o.get("bos") != 1:
        bos = float(o.get("bos") or 0.0)
        s.append("Bütün satırlarda dolu." if bos <= 0 else "Bütün satırlarda boş." if bos >= 1 else "Satırların yüzde %s kadarı boş." % _yuzde(bos))
    return " ".join(s) or "Kolon özeti henüz hesaplanmadı."


# ===========================================================================
# DEGISKEN FIKIRLERI: dil modeli SECER, cumleyi KOD yazar
# ===========================================================================
# Dil modeli «Üretilebilecekler»de cumle yazmaz; her fikri bir KAYIT olarak verir: {"olcu", "kolon", "kosul_kolon", "kosul_deger",
# "pencere_gun", "pencere_ay", "pencere_neden", "neden"}. Kod kaydi denetler (olcu taninan biri mi, kolon o olcuye uygun mu,
# kosulun degeri kolonda var mi, hedef kullanilmis mi, pencere gecerli mi) ve cumleyi KENDISI kurar: her satir ayni duzende
# okunur, platformun uretemeyecegi fikir ekrana cikmaz. PENCERE: secenek listesindeki sureler dogrudan kabul edilir. Listede
# OLMAYAN bir sure ancak nedeni yazilmissa ve verinin gecmisine sigiyorsa kabul edilir (nedeni cumlenin sonunda yazar); degilse
# en yakin secenege cevrilir.
FIKIR_OLCU = {"toplam": "sayi", "ortalama": "sayi", "en_buyuk": "sayi", "en_kucuk": "sayi", "adet": "", "farkli": "kolon",
              "en_cok": "deger", "son_gun": "", "ilk_gun": ""}
_FIKIR_ES = {"sum": "toplam", "topla": "toplam", "avg": "ortalama", "mean": "ortalama", "max": "en_buyuk", "enb": "en_buyuk",
             "min": "en_kucuk", "enk": "en_kucuk", "count": "adet", "sayi": "adet", "say": "adet", "tekil": "farkli",
             "distinct": "farkli", "mod": "en_cok", "son": "son_gun", "ilk": "ilk_gun"}
FIKIR_NEDEN_EN_AZ = 15          # (liste disi pencerenin nedeni en az bu kadar karakter olmali)


def fikir_baglami(t, ozet, kolonlar, iliski=None, degerler=None, hedefler=(), sabit=()):
    """Fikir kayitlarinin denetlenecegi bilgiler (hepsi kodun bildikleri): sayi kolonlari, degeri yazilamayan (kisisel / kimlik)
    kolonlar, kosul kurulabilecek kolonlarin degerleri, olay tarihi, referans tarihi ve verinin gun olarak gecmisi.
    degerler: kolon_degerleri ciktisi."""
    from datetime import date
    from fe_agent import baz_oneri, ozet_aday
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    var = [k for k in kolonlar if isinstance(kol.get(k), dict)]
    gizli = set(k for k in var if kol[k].get("kimlik") or kol[k].get("saklanmaz") or kol[k].get("metin_turu") in ("kisisel", "kimlik"))
    gizli |= set(k for k, d in (degerler or {}).items() if isinstance(d, dict) and d.get("gizli"))
    kodlar = set(k for k in var if ozet_aday.kod_sayi_mu(k, kol[k]))
    tarih = [k for k in var if kol[k].get("tur") == "tarih"]
    ref, onceki = referans_bul(iliski, tarih, [k for k in tarih if (kol[k].get("takvim") or {}).get("saatli")])
    olay = onceki[0] if onceki else (tarih[0] if tarih and tarih[0] != ref else "")
    gecmis = 0
    tk = (kol.get(olay) or {}).get("takvim") or {}
    try:
        gecmis = (date.fromisoformat(str(tk.get("son"))[:10]) - date.fromisoformat(str(tk.get("ilk"))[:10])).days + 1
    except Exception:           # pylint: disable=broad-except
        gecmis = 0
    # DONEM / TARIH NITELIGINDEKI kategorik kolon KOSUL OLMAZ (zaman penceresi onu zaten kapsar: «son 30 günde dönemi 202603
    # olan satırlar» bir sey olcmez)
    donemsel = set(k for k in var if kol[k].get("tur") == "kategorik" and kol[k].get("takvim"))
    sabit = set(sabit or ())
    try:
        from fe_agent import kaynak_sayfa as ks_, kimlik_profil
        r_ = ks_.roller(t)
        donemsel |= set(r_["donem"]["kolonlar"] or [])
        p_ = t.get("kimlik_profil")
        if isinstance(p_, dict) and p_.get("kimlik_sayisi") and (p_.get("kaynak") or "tam") == "tam" \
                and kimlik_profil.guncel(p_, r_["kimlik"]["kolonlar"], ks_.ornek_filtresi(t)):
            sabit |= set(x["ad"] for x in kimlik_profil.satirlar(t, p_) if x["sinif"] == "sabit")
    except Exception:           # pylint: disable=broad-except
        pass
    # sabit: BASKA TABLODAN ALINAN ve kimlik ici profilde HER KIMLIKTE TEK DEGER tasiyan kolonlar. Ayni kimligin butun satirlarinda AYNI degeri tasir: kosul, farkli deger sayisi ya da
    # en cok gorulen deger olarak kullanilirsa degisken bir sey olcmez (kimligin ya butun satirlari girer ya hicbiri).
    return {"kolonlar": list(kolonlar), "hedef": set(hedefler or ()), "gizli": gizli, "sabit": sabit,
            "sayi": [k for k in var if kol[k].get("tur") == "sayısal" and k not in gizli and k not in kodlar],
            "deger": dict((k, [str(x[0]) for x in d.get("degerler") or []]) for k, d in (degerler or {}).items()
                          if isinstance(d, dict) and not d.get("gizli") and d.get("degerler") and k not in donemsel),
            "olay": olay, "ref": ref, "gecmis": gecmis, "zaman": bool(tarih),
            "gun": tuple(baz_oneri.GUN_SECENEK), "ay": tuple(baz_oneri.AY_SECENEK)}


def _fikir_sayi(x):
    try:
        return int(float(str(x).strip().replace(",", ".")))
    except Exception:           # pylint: disable=broad-except
        return 0


def _buyuk_bas(m):
    m = str(m or "").strip()
    return m[:1].upper() + m[1:] if m else ""


def fikir_kur(ham, b, neden_suz=None):
    """Dil modelinin fikir KAYITLARINDAN ekrana cikacak cumleler. ham: "uretilebilir" listesi. b: fikir_baglami.
    neden_suz: nedeni denetleyen islev (metin -> temiz metin; dayanaksiz cumle atilir). Doner: (cumleler, [reddedilenin
    nedeni ...], hedefi kullanan kayit sayisi, kayit bicimiyle gelen oge sayisi)."""
    cumleler, red, sizinti, kayit = [], [], 0, 0
    gorulen = set()
    for oge in (ham if isinstance(ham, list) else [])[:MADDE_EN_COK]:
        if not isinstance(oge, dict):
            continue
        kayit += 1
        olcu = str(oge.get("olcu") or "").strip().lower().replace(" ", "_").replace(u"ü", "u").replace(u"ç", "c").replace(u"ı", "i")
        olcu = _FIKIR_ES.get(olcu, olcu)
        kolon, kk, kd = (str(oge.get(a) or "").strip() for a in ("kolon", "kosul_kolon", "kosul_deger"))
        if olcu not in FIKIR_OLCU:
            red.append("«%s» diye bir ölçü yok" % (olcu or "boş"))
            continue
        if kolon in b["hedef"] or kk in b["hedef"]:
            sizinti += 1
            continue
        tur = FIKIR_OLCU[olcu]
        sabit = [k for k in ((kolon if tur else ""), kk) if k and k in b.get("sabit", ())]
        if sabit:
            red.append("%s: %s aynı kimliğin bütün satırlarında aynı değeri taşır (ölçü ya da koşul olmaz)" % (olcu, sabit[0]))
            continue
        if not tur:
            kolon = ""
        elif kolon not in b["kolonlar"]:
            red.append("%s: «%s» kolonu tabloda yok" % (olcu, kolon or "boş"))
            continue
        elif tur == "sayi" and kolon not in b["sayi"]:
            red.append("%s: %s sayı kolonu değil (toplanmaz, ortalaması alınmaz)" % (olcu, kolon))
            continue
        elif tur == "deger" and kolon in b["gizli"]:
            red.append("en_cok: %s kişisel veri / kimlik kolonu (değeri yazılamaz)" % kolon)
            continue
        if olcu in ("son_gun", "ilk_gun") and not b["zaman"]:
            red.append("%s: tabloda tarih kolonu yok" % olcu)
            continue
        if kk or kd:
            if kk not in b["deger"]:
                red.append("koşul: %s değer kırılımı yapılabilecek bir kolon değil" % (kk or "boş"))
                continue
            es = [d for d in b["deger"][kk] if d == kd] or [d for d in b["deger"][kk] if d.casefold() == kd.casefold()]
            if not es:
                red.append("koşul: %s kolonunda «%s» diye bir değer yok" % (kk, kd[:30]))
                continue
            kd = es[0]
        # PENCERE
        gun, ay, p_neden = _fikir_sayi(oge.get("pencere_gun")), _fikir_sayi(oge.get("pencere_ay")), ""
        if not b["zaman"] or olcu in ("son_gun", "ilk_gun"):
            gun = ay = 0
        elif gun > 0:
            ay = 0
            if gun not in b["gun"]:
                neden_ = _duzelt(oge.get("pencere_neden"), 200)
                sigar = not b["gecmis"] or gun <= b["gecmis"]
                if len(neden_) >= FIKIR_NEDEN_EN_AZ and sigar and gun <= 3660:
                    p_neden = neden_
                else:           # (nedeni yok ya da verinin gecmisine sigmiyor: en yakin secenek; gecmisi asan secenek de olmaz)
                    uygun = [g for g in b["gun"] if not b["gecmis"] or g <= b["gecmis"]] or list(b["gun"])
                    gun = min(uygun, key=lambda g: (abs(g - gun), g))
        elif ay > 0 and ay not in b["ay"]:
            ay = min(b["ay"], key=lambda a: (abs(a - ay), a))
        imza = (olcu, kolon, kk, kd, gun, ay)
        if imza in gorulen:
            continue
        gorulen.add(imza)
        # CUMLE
        kosul = ("%s kolonu «%s» olan " % (kk, kd)) if kk else ""
        if olcu in ("son_gun", "ilk_gun"):
            fark = (" (%s - %s, gün)" % (b["ref"], b["olay"])) if b["ref"] and b["olay"] else ""
            govde = "%s%s satırın referans tarihinden kaç gün önce olduğu%s" % (_buyuk_bas(kosul), "en yeni" if olcu == "son_gun" else "en eski", fark)
            govde = _buyuk_bas(govde)
        else:
            pencere = ("Son %d günde" % gun) if gun else ("Son %d ayda" % ay) if ay else ("Bütün geçmişte" if b["zaman"] else "Tablonun tamamında")
            ad_ = {"toplam": "%s toplamı", "ortalama": "%s ortalaması", "en_buyuk": "en büyük %s değeri", "en_kucuk": "en küçük %s değeri",
                   "farkli": "farklı %s sayısı", "en_cok": "en çok görülen %s değeri", "adet": "%s"}[olcu] % kolon
            if olcu == "adet":
                olcum = ("%ssatırların sayısı" % kosul) if kosul else "satır sayısı"
            elif not kosul:
                olcum = ad_
            else:
                olcum = kosul + ("satırlarda " if olcu in ("farkli", "en_cok") else "satırların ") + ad_
            govde = "%s %s" % (pencere, olcum)
        neden = _duzelt(oge.get("neden"), 240)
        if neden and neden_suz:
            neden = neden_suz(neden)
        cumle = govde + "."
        if p_neden:
            cumle += " Pencere: %s." % _buyuk_bas(p_neden).rstrip(".")
        if neden:
            cumle += " Neden: %s." % _buyuk_bas(neden).rstrip(".")
        cumleler.append(cumle)
    return cumleler, red, sizinti, kayit


def kod_fikirleri(b):
    """Dil modeli gecerli TEK fikir yazamadiysa bolum bos kalmaz: kodun kesin uretebildigi temel fikirler."""
    ham = [{"olcu": "adet", "pencere_gun": 30}, {"olcu": "son_gun"}]
    if b["sayi"]:
        ham += [{"olcu": "toplam", "kolon": b["sayi"][0], "pencere_gun": 30}, {"olcu": "ortalama", "kolon": b["sayi"][0], "pencere_gun": 90}]
    return fikir_kur(ham, b)[0]


# ===========================================================================
# VERI KALITESI: gozlemleri KOD yazar
# ===========================================================================
# Bu bolumdeki her gozlem bir SAYI KURALIDIR (bos orani, tek deger, ozel kod, uc deger, tutmayan kural). Dil modeli bunlari hem
# atliyor hem yanlis yaziyordu (bos orani binde bir olan kolona «yüksek boşluk»). Kod hicbirini atlamaz; sayilar kolon ozetinden,
# deger dagilimindan ve kolonlar arasi bulgularin tablonun tamamindaki sayimindan gelir.
KALITE_BOS = 0.20               # bos orani en az bu kadarsa yazilir
KALITE_UC_KAT = 10.0            # en buyuk deger 99. yuzdeligin en az bu kadar katiysa «uç değer»
KALITE_KURAL = 0.99             # kolonlar arasi kural satirlarin en az bu kadarinda tutuyorsa, tutmayan satirlar yazilir
KALITE_EN_COK = 24


def _pay_soz(adet, toplam):
    """«yüzde 4,2» / cok kucukse «yüzde 0,1'den az» (sifir gibi gorunmesin)."""
    if not toplam:
        return ""
    o = float(adet) / float(toplam)
    return "yüzde 0,1'den az" if 0 < o < 0.001 else "yüzde %s" % _yuzde(o)


KALITE_HATA = 0.999             # kural satirlarin en az bu kadarinda tutuyorsa tutmayan satirlar «veride hata olabilir» diye yazilir


def kural_ihlalleri(iliski, kolonlar):
    """Tablonun tamaminda sayilmis, satirlarin en az KALITE_KURAL kadarinda tutan ama HEPSINDE tutmayan kurallar:
    [(bulgu, tutmayan satir, sayilan satir, veride hata olabilir mi)]."""
    from fe_agent import kolon_iliski
    var, cikti = set(kolonlar), []
    for b in (iliski or {}).get("bulgular") or []:
        try:
            if b.get("zayif") or not b.get("gosterim") or not all(x in var for x in b.get("kolonlar") or []):
                continue
            sy = kolon_iliski.tam_sayimi(b, iliski)
            if sy.get("durum") != "sayildi" or not sy["bakilan"]:
                continue
            kalan, pay = int(sy["bakilan"]) - int(sy["uyan"]), float(sy["uyan"]) / float(sy["bakilan"])
            if kalan > 0 and pay >= KALITE_KURAL:
                cikti.append((b, kalan, int(sy["bakilan"]), pay >= KALITE_HATA and b.get("tur") != "icerir"))
        except Exception:       # pylint: disable=broad-except
            continue
    # (ayni iki kolonun «biri ötekinin tarih kısmı» kurali da tutmuyorsa «tarih sırası» AYRICA yazilmaz: ayni satirlar)
    gunluk = set(frozenset(x[0].get("kolonlar") or []) for x in cikti if x[0].get("tur") == "tarihten")
    return [x for x in cikti if not (x[0].get("tur") == "tarih_sirasi" and frozenset(x[0].get("kolonlar") or []) in gunluk)]


def duzeltme_onerisi(b):
    """Kurala uymayan az sayida satir icin duzenleme onerisi (bulgunun turunden; kod yazar). Girdi veri DEGISMEZ: oneri
    «Hazırlık Adımları»nda uretilen tabloya uygulanir."""
    tur, kol = b.get("tur"), list(b.get("kolonlar") or [])
    try:
        if tur == "ayni":
            return "Bu satırlarda hangi kolonun doğru olduğuna bakın. Yanlış olan «Hazırlık Adımları»nda ötekine eşitlenebilir."
        if tur == "tarihle_basliyor":
            # (numara / kimlik yeniden URETILMEZ: farkli olan, numaranin basindaki tarih ile tarih kolonudur)
            return ("Bu satırlarda %s değerinin başındaki tarih ile %s farklı. %s sonradan değişmiş olabilir. %s bir numara olduğu için "
                    "değiştirilmez." % (kol[0], kol[1], kol[1], kol[0]))
        if tur == "tarihten":
            return "%s kolonu bu satırlarda %s kolonundan yeniden üretilebilir." % (kol[0], kol[1])
        if tur == "tarih_sirasi":
            return "Bu satırlarda %s, %s tarihinden sonra. Satırlar «Hazırlık Adımları»nda süzülerek çıkarılabilir." % (kol[0], kol[1])
        if tur == "belirler":
            return "Bu satırlarda %s değeri, aynı %s değerinin çoğunlukla taşıdığı değerle düzeltilebilir." % (kol[1], kol[0])
        if tur == "birebir":
            return "Bu satırlarda eşleşme, aynı değerin çoğunlukla taşıdığı karşılıkla düzeltilebilir."
        if tur == "ikisinden_biri":
            return "Bu satırlarda %s iki kolona da eşit değil. Satırlar incelenmeli, gerekirse «Hazırlık Adımları»nda çıkarılabilir." % kol[0]
        if tur == "toplam":
            return "%s kolonu bu satırlarda öteki iki kolondan yeniden hesaplanabilir." % kol[0]
        if tur == "ile_basliyor":
            return "Bu satırlarda %s, %s değeriyle başlamıyor. Satırlar incelenmeli." % (kol[0], kol[1])
        if tur == "birlikte_bos":
            return "Bu satırlarda kolonlardan biri dolu, öteki boş. Boş olan tamamlanabilir ya da satırlar incelenmeli."
        if tur == "biri_dolu":
            return "Bu satırlarda iki kolon birden dolu ya da birden boş. Satırlar incelenmeli."
        if tur == "degerde_dolu":
            return "Bu satırlarda %s beklenenin tersine dolu ya da boş. Satırlar incelenmeli." % kol[0]
    except Exception:           # pylint: disable=broad-except
        pass
    return ""


DEGER_ADAY_EN_COK = 40          # «X yalnız Y = değer iken dolu» adayi (deger basina bir tane) en cok bu kadar sayilir


def deger_adaylari(ozet, kolonlar, dagilim=None, roller=None, disi=()):
    """«X yalnız Y = değer olan satırlarda dolu» ADAYLARI (kolon ozetinden ve deger dagilimindan; satir okunmaz).
    Y: once KIRILIM rolundeki kolonlar, sonra en az degerli kategorik kolonlar (en cok KOSUL_KOLON; her biri en cok KOSUL_DEGER
    degerli). X: satirlarinin bir bolumu bos olan kolonlar (adi bos deger de bos sayilir). Her (X, Y, deger) icin bir aday:
    tablonun tamaminda sayilir (iliski_tam.ifadeler), gun_adaylarini_ele (X, Y) basina TEK bulguda toplar. disi: kosul olmayacak
    kolonlar (baska tablodan alinanlar)."""
    from fe_agent import kolon_iliski
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    satir = int(ozet.get("satir") or 0)
    dag = (dagilim or {}).get("kolon") if isinstance((dagilim or {}).get("kolon"), dict) else {}
    payda = (dagilim or {}).get("payda") if isinstance((dagilim or {}).get("payda"), dict) else {}
    rol = lambda kod: [k for k in (((roller or {}).get(kod) or {}).get("kolonlar") or []) if k in kolonlar]    # noqa: E731
    olmaz = set(rol("kimlik") + rol("hedef") + rol("donem"))

    def degerler(k):
        return [(str(x[0]), int(x[1])) for x in (dag.get(k) or []) if isinstance(x, (list, tuple)) and len(x) == 2]

    def bos_pay(k):
        o, pay = float(kol[k].get("bos") or 0.0), int(payda.get(k) or satir or 0)
        if kol[k].get("tur") == "kategorik" and pay:
            o += sum(a for v, a in degerler(k) if not v.strip()) / float(pay)
        return o
    olculu = [k for k in kolonlar[:kolon_iliski.KOLON_EN_COK]
              if isinstance(kol.get(k), dict) and not kol[k].get("bekliyor") and not kol[k].get("ornekten") and kol[k].get("bos") is not None]
    kosul = []
    for k in olculu:
        if kol[k].get("tur") != "kategorik" or kol[k].get("takvim") or k in olmaz or (k in set(disi or ()) and k not in rol("kirilim")):
            continue
        d = [v for v, _a in degerler(k) if v.strip()]
        if 2 <= len(d) <= kolon_iliski.KOSUL_DEGER and int(kol[k].get("tekil") or 0) <= kolon_iliski.KOSUL_DEGER + 1:
            kosul.append((k, d))
    kosul.sort(key=lambda x: (0 if x[0] in rol("kirilim") else 1, len(x[1])))
    hedef = [k for k in olculu if k not in olmaz and 0.05 <= bos_pay(k) <= 0.95][:kolon_iliski.KOSUL_HEDEF]
    cikti = []
    for y, d in kosul[:kolon_iliski.KOSUL_KOLON]:
        for x in hedef:
            if x == y or len(cikti) + len(d) > DEGER_ADAY_EN_COK:
                continue
            for v in d:
                cikti.append({"tur": "degerde_dolu", "kolonlar": [x, y], "bakilan": 0, "uyan": 0, "oran": None, "aday": True, "islem": [v],
                              "gosterim": "%s dolu, %s = %s" % (x, y, v),
                              "metin": "DEĞERE GÖRE DOLU: %s kolonu «%s» olan satırlarda %s dolu" % (y, v, x)})
    return cikti


def gun_adaylari(ozet, kolonlar, iliski, en_cok=15):
    """«Biri ötekinin tarih kısmı» ADAY bulgulari (kolon ozetinden; satir okunmaz): tarih kolonu ciftleri (ikisi de saat
    tasiyanlar haric). Aday tablonun tamaminda sayilir; satirlarin cogunda tutmuyorsa atilir (gun_adaylarini_ele)."""
    from fe_agent import kolon_iliski
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    tarih = [k for k in kolonlar if isinstance(kol.get(k), dict) and kol[k].get("tur") == "tarih"]
    saatli = set(k for k in tarih if (kol[k].get("takvim") or {}).get("saatli"))
    var = set(frozenset(b.get("kolonlar") or []) for b in (iliski or {}).get("bulgular") or [] if b.get("tur") in ("tarihten", "ayni"))
    cikti = []
    for i, a in enumerate(tarih):
        for b in tarih[i + 1:]:
            if (a in saatli and b in saatli) or frozenset((a, b)) in var or len(cikti) >= en_cok:
                continue
            x, d = (b, a) if a in saatli else (a, b)
            aday = kolon_iliski.gun_bulgusu(x, d, 0, 0, d in saatli)[1]
            aday.pop("zayif", None)
            aday["metin"] = aday["metin"].split(":")[0] + ": " + "%s, %s kolonuyla aynı günü gösteriyor" % (x, d)
            aday["aday"] = True
            cikti.append(aday)
    # BOSLUK ORUNTUSU ADAYLARI (kolon ozetindeki bos oranlarindan): bos oranlari birbirine yakin iki kolon «birlikte boş»,
    # bos oranlarinin toplami bire yakin iki kolon «yalnız biri dolu» adayidir
    var2 = set((b.get("tur"), frozenset(b.get("kolonlar") or [])) for b in (iliski or {}).get("bulgular") or [])
    bos = dict((k, float(kol[k].get("bos") or 0.0)) for k in kolonlar[:kolon_iliski.KOLON_EN_COK]
               if isinstance(kol.get(k), dict) and kol[k].get("bos") is not None and 0.0 < float(kol[k].get("bos") or 0.0) < 1.0)
    eksikli, ek = list(bos), []
    for i, a in enumerate(eksikli):
        for b in eksikli[i + 1:]:
            if len(ek) >= 2 * en_cok:
                break
            if abs(bos[a] - bos[b]) <= 0.05 * max(bos[a], bos[b]) and ("birlikte_bos", frozenset((a, b))) not in var2:
                ek.append({"tur": "birlikte_bos", "kolonlar": [a, b], "bakilan": 0, "uyan": 0, "oran": None, "aday": True,
                           "gosterim": "%s ile %s birlikte boş" % (a, b), "metin": "BİRLİKTE BOŞ: %s ile %s aynı satırlarda boş" % (a, b)})
            elif 0.95 <= bos[a] + bos[b] <= 1.05 and min(1.0 - bos[a], 1.0 - bos[b]) >= kolon_iliski.BOSLUK_DOLU_EN_AZ \
                    and ("biri_dolu", frozenset((a, b))) not in var2:
                ek.append({"tur": "biri_dolu", "kolonlar": [a, b], "bakilan": 0, "uyan": 0, "oran": None, "aday": True,
                           "gosterim": "%s ya da %s dolu (ikisi birden değil)" % (a, b), "metin": "YALNIZ BİRİ DOLU: %s ile %s birlikte dolu olmuyor" % (a, b)})
    return cikti + ek


def gun_adaylarini_ele(iliski):
    """Sayilan adaylardan tutanlar bulgu olur (sayilari tablonun tamamindan), tutmayan ve sayilamayan atilir."""
    from fe_agent import kolon_iliski
    kalan, grup = [], {}
    for b in (iliski or {}).get("bulgular") or []:
        if b.get("aday") and b.get("tur") == "degerde_dolu":
            # (deger basina bir aday: (X, Y) basina toplanir; biri bile sayilamadiysa o cift yazilmaz)
            sy = kolon_iliski.tam_sayimi(b, iliski)
            g = grup.setdefault(tuple(str(k) for k in b.get("kolonlar") or []), {"tam": True, "deger": []})
            if sy.get("durum") != "sayildi" or not isinstance(b.get("islem"), (list, tuple)) or len(b["islem"]) != 1:
                g["tam"] = False
            else:
                g["deger"].append((str(b["islem"][0]), int(sy["bakilan"] or 0), int(sy["uyan"] or 0)))
            continue
        if b.get("aday"):
            sy = kolon_iliski.tam_sayimi(b, iliski)
            esik = kolon_iliski.TUREME_ORAN if b.get("tur") == "tarihten" else kolon_iliski.BOSLUK_ORAN
            if sy.get("durum") != "sayildi" or not sy.get("bakilan") or float(sy["uyan"]) / float(sy["bakilan"]) < esik:
                continue
            b.pop("aday", None)
            b["bakilan"], b["uyan"] = int(sy["bakilan"]), int(sy["uyan"])
            b["oran"] = round(float(sy["uyan"]) / float(sy["bakilan"]), 6)
            b["metin"] += ": %s %s satırın %s tanesinde (yüzde %s)" % (
                "ikisi de dolu" if b.get("tur") == "tarihten" else "en az birinin boş olduğu" if b.get("tur") == "birlikte_bos" else "bakılan",
                _binlik(b["bakilan"]), _binlik(b["uyan"]), _yuzde(b["oran"]))
        kalan.append(b)
    # «X YALNIZ Y = DEĞER İKEN DOLU»: Y'nin her degerinde X ya (hemen) hep dolu ya da (hemen) hep bos olmali; en az bir deger
    # dolu, en az bir deger bos. Bir X icin birden cok Y tutuyorsa en az degerli (en kaba) Y yazilir.
    en_iyi, tam_satir = {}, int((iliski or {}).get("tam_satir") or 0)
    for (x, y), g in grup.items():
        d = [o for o in g["deger"] if o[1] > 0]
        n = sum(a for _v, a, _d in d)
        if not g["tam"] or len(d) < 2 or not n or (tam_satir and n < 0.9 * tam_satir):
            continue
        if any(float(max(dl, a - dl)) / a < kolon_iliski.BOSLUK_ORAN for _v, a, dl in d):
            continue
        dolu_v = [v for v, a, dl in d if dl * 2 >= a]
        if not dolu_v or len(dolu_v) == len(d):
            continue
        uyan = sum(max(dl, a - dl) for _v, a, dl in d)
        sira = (len(d), len(dolu_v))
        if x not in en_iyi or sira < en_iyi[x][0]:
            en_iyi[x] = (sira, y, dolu_v, n, uyan)
    for x, (_s, y, dolu_v, n, uyan) in en_iyi.items():
        kalan.append({"tur": "degerde_dolu", "kolonlar": [x, y], "bakilan": n, "uyan": uyan, "oran": round(float(uyan) / n, 6),
                      "islem": list(dolu_v), "gosterim": "%s yalnız %s = %s iken dolu" % (x, y, ", ".join(dolu_v)),
                      "metin": "DEĞERE GÖRE DOLU: %s yalnız %s kolonu %s olan satırlarda dolu, öteki değerlerinde boş: %s satırın %s tanesinde (yüzde %s)"
                               % (x, y, " ya da ".join("«%s»" % v for v in dolu_v), _binlik(n), _binlik(uyan), _yuzde(float(uyan) / n)),
                      "tam": {"durum": "sayildi", "bakilan": n, "uyan": uyan}})
    if isinstance(iliski, dict):
        iliski["bulgular"] = kalan
    return iliski


def kod_kalite(ozet, kolonlar, dagilim=None, iliski=None, gizli=()):
    """Veri kalitesi gozlemleri (cumle listesi). gizli: degeri yazilamayan (kisisel / kimlik) kolonlar: bos orani yazilir,
    degerleri yazilmaz."""
    from fe_agent import kolon_iliski, ozet_aday
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    satir = int(ozet.get("satir") or 0)
    dag = (dagilim or {}).get("kolon") if isinstance((dagilim or {}).get("kolon"), dict) else {}
    payda = (dagilim or {}).get("payda") if isinstance((dagilim or {}).get("payda"), dict) else {}
    var = [k for k in kolonlar if isinstance(kol.get(k), dict) and not kol[k].get("bekliyor") and kol[k].get("bos") is not None]
    hukum = ozet_hukumleri(ozet, kolonlar)
    bos, tek, cok_bos, ozel, adsiz, uc, kural, tarih = [], [], [], [], [], [], [], []
    for ad in var:
        k = kol[ad]
        o = float(k.get("bos") or 0.0)
        kapsam = " (örneklemde)" if k.get("ornekten") else ""
        if o >= 1.0 or (hukum.get(ad) or {}).get("kod") == "bos":
            bos.append("%s kolonu bütün satırlarda boş." % ad)
            continue
        if (hukum.get(ad) or {}).get("kod") == "tek":
            tek.append("%s kolonu tek değer taşıyor." % ad)
        if o >= KALITE_BOS:
            cok_bos.append((o, "%s kolonunda satırların yüzde %s kadarı boş%s." % (ad, _yuzde(o), kapsam)))
        if ad in gizli or k.get("kimlik") or k.get("saklanmaz") or k.get("metin_turu") in ("kisisel", "kimlik"):
            continue
        try:
            if k.get("tur") == "kategorik":
                d = [x for x in (dag.get(ad) or []) if isinstance(x, (list, tuple)) and len(x) == 2]
                pay = int(payda.get(ad) or satir or 0)
                if len(d) > 1 and pay:
                    for v, a in d:
                        if _ozel_mi(v):
                            ozel.append("%s kolonunda «%s» değeri var: %s satır (%s)%s. «Bilinmiyor» anlamında özel bir kod olabilir."
                                        % (ad, str(v)[:20], _binlik(a), _pay_soz(a, pay), kapsam))
                        elif not str(v).strip():
                            adsiz.append("%s kolonunda adı boş bir değer var: %s satır (%s)%s." % (ad, _binlik(a), _pay_soz(a, pay), kapsam))
            elif k.get("tur") == "sayısal":
                for x, soz in ((k.get("min"), "en küçük"), (k.get("max"), "en büyük")):
                    if x is not None and _ozel_mi(x):
                        ozel.append("%s kolonunun %s değeri %s. Özel bir kod olabilir." % (ad, soz, _tr_sayi(x)))
                p99, enb = k.get("p99"), k.get("max")
                if not ozet_aday.kod_sayi_mu(ad, k) and p99 is not None and enb is not None and float(p99) > 0 \
                        and float(enb) >= KALITE_UC_KAT * float(p99):
                    uc.append("%s kolonunda en büyük değer %s, 99. yüzdelik %s. Uç değer var." % (ad, _tr_sayi(enb), _tr_sayi(p99)))
            elif k.get("tur") == "tarih":
                tk = k.get("takvim") if isinstance(k.get("takvim"), dict) else {}
                if int(tk.get("gecersiz") or 0) > 0:
                    tarih.append("%s kolonunda %s satırın tarihi okunamadı." % (ad, _binlik(tk["gecersiz"])))
                if int(tk.get("eksik_ay") or 0) > 0:
                    tarih.append("%s kolonunun aralığında %s ayda hiç satır yok." % (ad, _binlik(tk["eksik_ay"])))
        except Exception:       # pylint: disable=broad-except
            pass
    # KOLONLAR ARASI KURAL neredeyse her satirda tutuyor ama birkac satirda tutmuyor: o satirlar bozuk olabilir. Cok cok azinda
    # tutmuyorsa «veride hata olabilir» denir ve duzenleme onerisi yazilir.
    for b, kalan, bakilan, hata in sorted(kural_ihlalleri(iliski, var), key=lambda x: x[1]):
        m = "«%s» kuralı %s satırda tutmuyor (sayılan %s satırın %s)." % (b["gosterim"], _binlik(kalan), _binlik(bakilan), _pay_soz(kalan, bakilan).replace("az", "azı"))
        if hata:
            m += " Veride hata olabilir: Bu satırlar güncellenmeden kalmış olabilir."
            oneri = duzeltme_onerisi(b)
            if oneri:
                m += " Öneri: " + oneri
        kural.append(m)
    cok_bos.sort(key=lambda x: -x[0])
    return (bos + tek + [m for _o, m in cok_bos] + ozel + adsiz + uc + kural + tarih)[:KALITE_EN_COK]


# ===========================================================================
# KOLONLAR ARASI ILISKILER: cumleleri KOD yazar
# ===========================================================================
# Bulgulari kod olcer ve tablonun tamaminda sayar; ne anlama geldigi de bulgunun TURUNDEN bellidir (tarihten turemis kolon
# ayri bilgi tasimaz; biri otekini belirliyorsa belirlenen ust gruptur ...). Dil modeli bulgularin cogunu atliyor, bir kismini
# ters yaziyordu (ust grup / alt kirilim, kayit sahibi / karsi taraf). Kod her bulguyu yazar; sayilar sayimdan gelir.
KURAL_TAM = 0.999               # kural satirlarin en az bu kadarinda tutuyorsa «N satır dışında hepsinde» diye yazilir


def _ne_kadar(b, iliski):
    """Bulgunun ne kadar tuttugu: (soz, her satirda mi). Tablonun tamaminda sayildiysa oradaki sayilarla."""
    from fe_agent import kolon_iliski
    sy = kolon_iliski.tam_sayimi(b, iliski)
    sayildi = sy.get("durum") == "sayildi" and bool(sy.get("bakilan"))
    bak, uy = (int(sy["bakilan"]), int(sy["uyan"])) if sayildi else (int(b.get("bakilan") or 0), int(b.get("uyan") or 0))
    if not bak:
        return "", False
    if not sayildi:
        if uy >= bak:
            return "bakılan %s satırın hepsinde (tablonun tamamı sayılmadı)" % _binlik(bak), False
        return "bakılan satırların yüzde %s kadarında (tablonun tamamı sayılmadı)" % _yuzde(float(uy) / bak), False
    if uy >= bak:
        return "tablonun tamamında her satırda", True
    if float(uy) / bak >= KURAL_TAM:
        return "%s satır dışında hepsinde (tablonun tamamı sayıldı)" % _binlik(bak - uy), False
    return "satırların yüzde %s kadarında (tablonun tamamı sayıldı)" % _yuzde(float(uy) / bak), False


def kod_iliski(iliski, kolonlar, kisisel=(), ref=""):
    """Kolonlar arasi bulgularin duz Turkce cumleleri (bulgu basina bir madde; ayni metnin icerdigi kolonlar tek maddede).
    kisisel: kisisel veri kolonlari. ref: kodun buldugu referans tarihi kolonu (referans_bul)."""
    from fe_agent import kolon_iliski
    var = set(kolonlar)
    bulgular = [b for b in (iliski or {}).get("bulgular") or []
                if isinstance(b, dict) and len(b.get("kolonlar") or []) >= 2 and all(k in var for k in b["kolonlar"])]
    cikti, icerir, yutulan = [], {}, set()
    # «m, a ya da b kolonuna eşit» varsa «m = a» ve «m = b» bulgulari o maddenin icinde yazilir
    for b in bulgular:
        if b.get("tur") == "ikisinden_biri" and len(b["kolonlar"]) == 3:
            m, x, y = b["kolonlar"]
            for i, o in enumerate(bulgular):
                if o.get("tur") == "ayni" and set(o["kolonlar"]) in ({m, x}, {m, y}):
                    yutulan.add(i)
    # «birlikte boş» her satirda tutan ciftler TEK maddede gruplanir (bes kolonluk bir grup on ayri madde olmasin)
    ust, bos_grup = {}, []

    def kok(k_):
        while ust.get(k_, k_) != k_:
            k_ = ust[k_]
        return k_
    for i, b in enumerate(bulgular):
        if b.get("tur") == "birlikte_bos" and len(b["kolonlar"]) == 2 and not b.get("zayif") and _ne_kadar(b, iliski)[1]:
            x, y = b["kolonlar"]
            ust.setdefault(x, x)
            ust.setdefault(y, y)
            ust[kok(x)] = kok(y)
            yutulan.add(i)
    for k_ in [k for k in kolonlar if k in ust]:
        g_ = [o for o in bos_grup if kok(o[0]) == kok(k_)]
        if g_:
            g_[0].append(k_)
        else:
            bos_grup.append([k_])
    # TEKRAR YAZILMAZ: (1) iki kolonun «biri ötekinin tarih kısmı» bulgusu varsa «tarih sırası» ayrica yazilmaz; (2) biri otekini
    # belirliyorsa / birebir eslesiyorsa «aynı değer» o maddenin icinde yazilir; (3) referans tarihinden once gelen butun tarih
    # kolonlari TEK maddede yazilir.
    cift = lambda b_: frozenset(b_["kolonlar"])       # noqa: E731
    gunluk = set(cift(o) for o in bulgular if o.get("tur") == "tarihten" and o.get("bicim") == "gun")
    esleme = set(cift(o) for o in bulgular if o.get("tur") in ("belirler", "birebir"))
    ref_once = [o["kolonlar"][0] for o in bulgular
                if o.get("tur") == "tarih_sirasi" and ref and o["kolonlar"][1] == ref and not o.get("zayif") and _ne_kadar(o, iliski)[1]]

    def ayni_eki(kol_):
        for i_, o in enumerate(bulgular):
            if o.get("tur") == "ayni" and cift(o) == frozenset(kol_) and i_ not in yutulan:
                s2, t2 = _ne_kadar(o, iliski)
                if s2 and not t2:
                    return " İki kolon %s aynı değeri taşıyor." % s2
        return ""
    for i, b in enumerate(bulgular):
        try:
            tur, kol = b.get("tur"), list(b["kolonlar"])
            soz, tam = _ne_kadar(b, iliski)
            if not soz or (tur == "birlikte_bos" and i in yutulan):
                continue
            if (tur == "tarih_sirasi" and cift(b) in gunluk) or (tur == "ayni" and cift(b) in esleme and not tam):
                continue
            zayif = " Az satırda görüldü, kesin değil." if b.get("zayif") else ""
            if tur == "icerir":
                icerir.setdefault(kol[0], []).append((kol[1], soz.replace(" (tablonun tamamı sayıldı)", "").replace("tablonun tamamında ", "")))
                continue
            if tur == "ayni":
                if i in yutulan:
                    continue
                a, c = kol
                if tam:
                    m = "%s ile %s %s aynı değeri taşıyor. Biri ötekinin kopyası." % (a, c, soz)
                else:
                    m = ("%s ile %s %s aynı değeri taşıyor, kalan satırlarda farklı. Aynı olduğu ve olmadığı satırlar iki ayrı "
                         "durumu gösteriyor olabilir." % (a, c, soz))
            elif tur == "ikisinden_biri" and len(kol) == 3:
                a, x, y = kol
                pay = []
                for o in bulgular:
                    if o.get("tur") == "ayni" and set(o["kolonlar"]) in ({a, x}, {a, y}):
                        s2, _t = _ne_kadar(o, iliski)
                        pay.append("%s kolonuna %s" % ([k for k in o["kolonlar"] if k != a][0], s2))
                m = "%s %s ya %s ya da %s kolonuna eşit. Kayıt iki taraflı: %s hangisine eşitse o taraf kaydın sahibi, öteki karşı taraf." % (a, soz, x, y, a)
                if pay:
                    m += " %s %s eşit." % (a, ", ".join(pay))
            elif tur == "tarihten":
                x, d = kol
                parca = re.search(r"\(([^)]+)\)\s*$", str(b.get("gosterim") or ""))
                if b.get("bicim") == "gun" and parca and parca.group(1) == "tarih kısmı":
                    m = "%s %s %s kolonunun tarih kısmına eşit. %s işlemin saatini de taşıyor, %s ondan türetilmiş." % (x, soz, d, d, x)
                elif b.get("bicim") == "gun":
                    m = "%s ile %s %s aynı günü gösteriyor." % (x, d, soz)
                else:
                    m = "%s, %s tarihinin %s değeri (%s). %s kolonundan türetilmiş: Aynı tarihin kısa yazımı." % (
                        x, d, parca.group(1) if parca else "bir parçası", soz, d)
            elif tur == "tarihle_basliyor":
                x, d = kol
                m = "%s değeri %s %s tarihiyle başlıyor. %s o tarihe göre üretilmiş bir numara görünüyor." % (x, soz, d, x)
            elif tur == "tarih_sirasi":
                once, sonra = kol
                if once in ref_once and sonra == ref and len(ref_once) > 1:
                    if once != ref_once[0]:
                        continue
                    once = ", ".join(ref_once[:-1]) + " ve " + ref_once[-1]
                m = "%s %s %s tarihinden önce ya da aynı gün." % (once, soz, sonra)
                if ref and sonra == ref and tam:
                    m += " %s referans tarihi olarak kullanılabilir: Pencereler bu tarihten geriye sayılır." % sonra
            elif tur == "birebir":
                a, c = kol
                m = "%s ile %s %s birebir eşleşiyor: Birinin her değerine ötekinin tek bir değeri karşılık geliyor. Aynı bilginin iki ayrı yazımı." % (a, c, soz)
                m += ayni_eki(kol)
            elif tur == "belirler":
                x, y = kol
                m = "%s kolonu %s kolonunu %s belirliyor: %s bilinince %s de belli. %s üst grup, %s onun alt kırılımı." % (x, y, soz, x, y, y, x)
                m += ayni_eki(kol)
            elif tur == "toplam":
                m = "«%s» %s tutuyor. %s ötekilerden hesaplanmış." % (b.get("gosterim") or ", ".join(kol), soz, kol[0])
            elif tur == "ile_basliyor":
                x, y = kol
                m = "%s değeri %s %s değeriyle başlıyor. %s, %s üzerine kurulmuş bir kod görünüyor." % (x, soz, y, x, y)
            elif tur == "degerde_dolu":
                x, y = kol
                dv = [str(v) for v in (b.get("islem") or [])]
                if not dv:
                    continue
                m = "%s yalnız %s kolonu %s olan satırlarda değer taşıyor. Kural %s tutuyor. %s bu %s özgü bir bilgi." % (
                    x, y, " ya da ".join("«%s»" % v for v in dv), soz, x, "değere" if len(dv) == 1 else "değerlere")
            elif tur in ("birlikte_bos", "biri_dolu"):
                x, y = kol
                sy = kolon_iliski.tam_sayimi(b, iliski)
                sayildi = sy.get("durum") == "sayildi" and bool(sy.get("bakilan"))
                bak, uy = (int(sy["bakilan"]), int(sy["uyan"])) if sayildi else (int(b.get("bakilan") or 0), int(b.get("uyan") or 0))
                kac = "hepsinde" if uy >= bak else "%s tanesinde" % _binlik(uy)
                not_ = "tablonun tamamı sayıldı" if sayildi else "tablonun tamamı sayılmadı"
                if tur == "birlikte_bos":
                    m = ("%s ile %s birlikte boş kalıyor: En az birinin boş olduğu %s satırın %s ikisi de boş (%s). Aynı bilgi grubuna ait "
                         "görünüyorlar." % (x, y, _binlik(bak), kac, not_))
                else:
                    m = ("%s ile %s birlikte dolu olmuyor: %s satırın %s yalnız biri dolu (%s). Kaydın türüne göre biri ya da öteki "
                         "doluyor." % (x, y, _binlik(bak), kac, not_))
            else:
                m = "«%s» %s tutuyor." % (b.get("gosterim") or ", ".join(kol), soz)
            cikti.append(m + zayif)
        except Exception:       # pylint: disable=broad-except
            continue
    for g_ in bos_grup:
        cikti.append("%s birlikte boş kalıyor: Biri boşsa %s de boş (tablonun tamamı sayıldı). Aynı bilgi grubuna ait görünüyorlar."
                     % (" ile ".join(g_) if len(g_) == 2 else ", ".join(g_[:-1]) + " ve " + g_[-1], "öteki" if len(g_) == 2 else "ötekiler"))
    for a, liste in icerir.items():
        kis = [k for k, _s in liste if k in set(kisisel or ())]
        m = "%s metni şu kolonların değerini içeriyor: %s." % (a, ", ".join("%s (%s)" % (k, s_) for k, s_ in liste))
        if kis:
            m += " %s bu yüzden kişisel veri taşıyor." % a
        cikti.append(m)
    return cikti[:MADDE_EN_COK]


# ===========================================================================
# HASSAS BILGILER: cumleleri KOD yazar
# ===========================================================================
# Hangi kolonun kisisel veri oldugunu ve nedenini KOD bulur (kolon adi, deger deseni, metnin icinde gecen kisisel deger). Dil
# modeli bu kolonlarin degerini hic gormez; yazdigi cumle tahmindi. Kod her hassas kolon icin bir madde yazar.
_PII_TUR = (("kimlik numarası", ("TCKN", "TCKIMLIK", "TCNO", "KIMLIKNO", "VATANDASLIKNO", "TC", "TCK", "KIMLIK", "TC KIMLIK NO")),
            ("ad soyad", ("ADSOYAD", "SOYAD", "SOYADI", "AD", "ADI", "ISIM", "ISMI", "NAME", "SURNAME")),
            ("unvan", ("UNVAN", "UNVANI")), ("adres", ("ADRES", "ADRESI", "ADDRESS")),
            ("telefon numarası", ("TELEFON", "GSM", "CEPTEL", "TELNO", "TEL", "CEP", "PHONE")),
            ("e-posta adresi", ("EPOSTA", "EMAIL", "MAILADRES", "MAIL", "E-POSTA")),
            ("hesap numarası", ("IBAN", "HESAPNO")), ("kart numarası", ("KARTNO", "KREDIKARTI", "KART NUMARASI")))
_PII_NEDEN = re.compile(r"\((kolon adı|değer deseni):\s*([^)]+)\)")


def _pii_turu(neden):
    """«kişisel veri (kolon adı: TCKN)» -> ("kolon adı", "kimlik numarası"). Taninmayan belirtec oldugu gibi kalir."""
    m = _PII_NEDEN.search(str(neden or ""))
    if not m:
        return "", ""
    b = m.group(2).strip()
    anahtar = b.upper().replace("İ", "I").replace("Ş", "S").replace("Ö", "O").replace("Ü", "U").replace("Ç", "C").replace("Ğ", "G")
    return m.group(1), next((ad for ad, liste in _PII_TUR if anahtar in liste), b)


# ===========================================================================
# KOLON YORUMLARI: bilinenleri KOD yazar, dil modelinden yalniz ANLAM TAHMINI alinir
# ===========================================================================
# Kolonun rolu, nereden alindigi, doluluğu, dagiliminin sekli ve oteki kolonlarla iliskisi KODUN BILDIGI seylerdir; dil modeli
# bunlari yanlis yaziyordu (bos orani binde bir olan kolona «yüksek boşluk», ust grup / alt kirilim ters). Kodun BILEMEDIGI tek
# sey kolonun ANLAMIDIR (kisaltma bir ad neyi tutuyor): o, 03'teki aciklamadan (kullanici / sozluk) alinir; yoksa dil modelinin
# TEK cumlelik tahmini «Dil modelinin tahmini:» diye ayri yazilir; o da yoksa adin okunusu.
_OLGU = re.compile(r"bo[şs]|dolu|y[üu]zde|%|ortalama|medyan|[çc]arp[ıi]k|farkl[ıi] de[ğg]er|benzersiz|tekrar ed|kullan[ıi]l|segmentasyon"
                   r"|model i[çc]in|modele|modelin|de[ğg]i[şs]ken [üu]ret|a[ğg][ıi]rl[ıi]kta|yo[ğg]un|ili[şs]ki|belirl|birebir|e[şs]le[şs]|t[üu]ret"
                   r"|referans|pencere|temel al|hesaplama|sat[ıi]r|tablonun tamam")
KOLON_BASKIN = 0.60             # kategorik kolonda en sik deger en az bu paydaysa «tek bir değer ağırlıkta»
KOLON_CARPIK = 3.0              # ortalama medyanin en az bu kadar katiysa «sağa çarpık»
KOLON_BOS = 0.001               # bos orani en az bu kadarsa yazilir (binde bir)


def _gecen_kolon_var(metin):
    return bool(_ALT_CIZGILI.search(metin))


def anlam_cumlesi(metin):
    """Dil modelinin kolon yorumundan yalniz ANLAMI anlatan cumleler (en cok iki). Doluluk, dagilim, iliski, kullanim onerisi
    tasiyan cumle atilir: onlari kod yazar."""
    kalan = []
    for c in re.split(r"(?<=[.!?])\s+|\s*;\s*", str(metin or "")):
        c = c.strip()
        if not c:
            continue
        if _OLGU.search(_kucuk(c)):
            # «Müşteri kimliği, X ile ilişkilendirilir.»: virgulden onceki ad obegi anlamdir, kalani atilir
            bas = c.split(",")[0].strip()
            if bas == c or len(bas) < 6 or _OLGU.search(_kucuk(bas)) or _gecen_kolon_var(bas):
                continue
            c = bas
        kalan.append(_buyuk_bas(c.rstrip(".")) + ".")
    return " ".join(kalan[:2])


def kolon_olgulari(ad, ozet, dagilim=None, iliski=None, roller=None, alinan=None, kisisel=(), ref="", icinde=None):
    """Kolon hakkinda KODUN BILDIKLERI (cumle listesi): rol, nereden alindi, kisisel veri, doluluk, dagilimin sekli, ozel
    deger ve oteki kolonlarla (tablonun tamaminda sayilmis, hemen her satirda tutan) iliskisi."""
    from fe_agent import ozet_aday
    k = ((ozet.get("kolon") or {}).get(ad)) if isinstance(ozet.get("kolon"), dict) else None
    s = []
    rol = [ad_ for kod, ad_ in (("kimlik", "tekil kimlik"), ("hedef", "hedef"), ("donem", "dönem"))
           if ad in (((roller or {}).get(kod) or {}).get("kolonlar") or [])]
    if rol:
        s.append("%s olarak seçildi." % _buyuk_bas(" ve ".join(rol)))
    if ad in (((roller or {}).get("segment") or {}).get("kolonlar") or []):
        s.append("Segment olarak seçildi: Baz tabloya aynen taşınır.")
    if ad in (((roller or {}).get("kirilim") or {}).get("kolonlar") or []):
        s.append("Kırılım olarak seçildi: Her değeri için ayrı değişkenler üretilir, kolonun kendisi baz tabloda kalmaz.")
    if ref and ad == ref:
        s.append("Referans tarihi olarak kullanılabilir: Pencereler bu tarihten geriye sayılır.")
    for a in alinan or []:
        if ad in (a.get("kolonlar") or []) and a.get("anahtar"):
            s.append("%s tablosundan alındı: Aynı %s değerini taşıyan satırların hepsinde aynı." % (a.get("tablo") or "Başka", ", ".join(a["anahtar"])))
            break
    ic = (icinde or {}).get(ad)
    if ic:
        s.append("Metninde başka kolonlardaki kişisel veriler geçiyor, değerleri paylaşılmaz.")
    elif ad in set(kisisel or ()):
        s.append("Kişisel veri, değerleri paylaşılmaz.")
    if not isinstance(k, dict) or k.get("bekliyor") or k.get("bos") is None:
        return s
    bos = float(k.get("bos") or 0.0)
    if bos >= 1.0:
        return s + ["Bütün satırlarda boş."]
    if bos >= KOLON_BOS:
        s.append("Satırların yüzde %s kadarı boş." % _yuzde(bos))
    gizli = ad in set(kisisel or ()) or bool(k.get("kimlik") or k.get("saklanmaz") or k.get("metin_turu") in ("kisisel", "kimlik"))
    try:
        if (ozet_hukumleri(ozet, [ad]).get(ad) or {}).get("kod") == "tek":
            s.append("Tek değer taşıyor.")
        elif gizli:
            pass
        elif k.get("tur") == "kategorik":
            dag = ((dagilim or {}).get("kolon") or {}).get(ad) or []
            pay = int(((dagilim or {}).get("payda") or {}).get(ad) or ozet.get("satir") or 0)
            d = [x for x in dag if isinstance(x, (list, tuple)) and len(x) == 2]
            if len(d) > 1 and pay and max(float(a) for _v, a in d) / pay >= KOLON_BASKIN:
                s.append("Değerlerinden biri ağırlıkta.")
            ozel = [str(v)[:20] for v, _a in d if _ozel_mi(v)] if len(d) > 1 else []
            if ozel:
                s.append("«%s» özel bir kod olabilir." % ozel[0])
            if len(d) > 1 and any(not str(v).strip() for v, _a in d):
                s.append("Adı boş bir değeri var.")
        elif k.get("tur") == "sayısal":
            if ozet_aday.kod_sayi_mu(ad, k):
                s.append("Sayı olarak tutulan bir kod: Toplamı ve ortalaması anlam taşımaz.")
            else:
                ort, med = k.get("ort"), k.get("medyan")
                if ort is not None and med is not None and float(med) > 0 and float(ort) >= KOLON_CARPIK * float(med):
                    s.append("Sağa çarpık: Az sayıda çok büyük değer var.")
                if any(x is not None and _ozel_mi(x) for x in (k.get("min"), k.get("max"))):
                    s.append("Uçtaki değeri özel bir kod olabilir.")
    except Exception:           # pylint: disable=broad-except
        pass
    # OTEKI KOLONLARLA ILISKISI: yalniz tablonun tamaminda sayilmis ve her satirda tutan bulgular (kalani «Kolonlar Arası
    # İlişkiler»de sayilariyla yazar)
    for b in (iliski or {}).get("bulgular") or []:
        try:
            kol = list(b.get("kolonlar") or [])
            tur = b.get("tur")
            if tur == "degerde_dolu" and kol[:1] == [ad] and b.get("islem") and not b.get("aday"):
                if float(b.get("oran") or 0) >= KURAL_TAM:
                    s.append("Yalnız %s kolonu %s olan satırlarda değer taşıyor." % (kol[1], " ya da ".join("«%s»" % v for v in b["islem"])))
                continue
            if ad not in kol or b.get("zayif") or not _ne_kadar(b, iliski)[1]:
                continue
            if tur == "tarihten" and b.get("bicim") == "gun":
                if "(tarih kısmı)" in str(b.get("gosterim") or ""):
                    s.append(("%s kolonunun tarih kısmı." % kol[1]) if kol[0] == ad else ("Saati de taşıyor: %s bunun tarih kısmı." % kol[0]))
                else:
                    s.append("%s ile aynı günü gösteriyor." % [x for x in kol if x != ad][0])
            elif tur == "tarihten" and kol[0] == ad:
                s.append("%s tarihinden türetilmiş." % kol[1])
            elif tur == "tarihle_basliyor" and kol[0] == ad:
                s.append("Değeri %s tarihiyle başlıyor." % kol[1])
            elif tur == "ikisinden_biri" and len(kol) == 3 and kol[0] == ad:
                s.append("Her satırda ya %s ya da %s kolonuna eşit: Kaydın sahibini gösterir." % (kol[1], kol[2]))
            elif tur == "belirler":
                s.append(("%s kolonunun alt kırılımı." % kol[1]) if kol[0] == ad else ("%s kolonunun üst grubu." % kol[0]))
            elif tur == "birebir":
                s.append("%s ile birebir eşleşiyor." % [x for x in kol if x != ad][0])
            elif tur == "ayni" and len(kol) == 2:
                s.append("%s ile her satırda aynı değeri taşıyor." % [x for x in kol if x != ad][0])
        except Exception:       # pylint: disable=broad-except
            continue
    return s


_ALINAN_ACIK = re.compile(r"^(\S+) tablosunun «[^»]+» kolonu; eşleşme: ([^.;]+)[^.]*\.(.*)$")


def kolon_yorumu_kur(ad, olgular, aciklama="", tahmin=""):
    """Kolonun yorumu: anlam (03'teki aciklama) + kodun bildikleri + (aciklama yoksa) dil modelinin anlam tahmini ya da adin
    okunusu. Doner: (metin, yazan). yazan: "kod" | "model" | "ikisi"."""
    p = []
    acik = re.sub(r"\s+", " ", str(aciklama or "")).strip()
    olgular = list(olgular or [])
    # (kolon alma adiminin kendiliginden yazdigi aciklama: «T tablosunun «K» kolonu; eşleşme: A. ...» -> «T tablosundan A ile
    #  alındı.»; ayni bilgiyi tasiyan olgunun basi atilir)
    m_ = _ALINAN_ACIK.match(acik)
    if m_:
        acik = "%s tablosundan %s ile alındı.%s" % (m_.group(1), m_.group(2), (" " + m_.group(3).strip()) if m_.group(3).strip() else "")
    if " tablosundan " in acik:
        olgular = [re.sub(r"^.+? tablosundan alındı: ", "", o) for o in olgular]
    if acik:
        p.append(acik if acik[-1] in ".!?" else acik + ".")
    p += olgular
    yazan = "kod"
    if not acik:
        t = anlam_cumlesi(tahmin)
        if t:
            yazan = "ikisi" if p else "model"
            p.append("Dil modelinin tahmini: %s" % _buyuk_bas(t))
        else:
            okunus = ad_okunusu(ad)
            if okunus:
                p.insert(0, "Adına göre %s." % okunus)
    if not p:
        p.append("Hakkında bilinen bir şey yok. Anlamını «Düzenle» ile yazabilirsiniz.")
    return " ".join(p), yazan


# ===========================================================================
# TABLO OZETI: bilinenleri KOD yazar, dil modelinin yorumu ardindan eklenir
# ===========================================================================
OZET_MODEL_ON = "Dil modelinin yorumu:"
_YAZAN_AD = {"kod": "Kod", "model": "Dil modeli", "ikisi": "Kod ve dil modeli"}


def _gun_yaz(deger):
    """«2025-03-01...» -> «01.03.2025» (okunamazsa bos)."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(deger or ""))
    return "%s.%s.%s" % (m.group(3), m.group(2), m.group(1)) if m else ""


def kod_ozet(ozet, kolonlar, roller=None, alinan=None, kisisel=(), olay="", ref="", hata=0):
    """Tablo ozetinin KODUN BILDIGI kismi (cumle listesi): satir ve kolon sayisi, tablonun neyin basina satir tuttugu, verinin
    kapsadigi tarih araligi, referans tarihi, hedef, baska tablodan alinan kolonlar, kolon turleri ve kisisel veri sayisi."""
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    var = [k for k in kolonlar if isinstance(kol.get(k), dict)]
    s = []
    try:
        satir = int(ozet.get("satir") or 0)
    except Exception:           # pylint: disable=broad-except
        satir = 0
    s.append(("Tabloda %s satır ve %s kolon var." % (_binlik(satir), _binlik(len(kolonlar)))) if satir
             else ("Tabloda %s kolon var." % _binlik(len(kolonlar))))
    kimlik = [k for k in (((roller or {}).get("kimlik") or {}).get("kolonlar") or []) if k in kolonlar]
    if kimlik:
        try:
            h = (ozet_hukumleri(ozet, kimlik[:1]).get(kimlik[0]) or {}).get("kod")
        except Exception:       # pylint: disable=broad-except
            h = None
        if h == "tekrar":
            s.append("Tekil kimlik %s: Aynı değer birden çok satırda geçiyor, tablo bir kimlik için birden çok satır tutuyor." % kimlik[0])
        elif h == "farkli":
            s.append("Tekil kimlik %s: Her satırda farklı, tablo bir kimlik için tek satır tutuyor." % kimlik[0])
        else:
            s.append("Tekil kimlik %s." % kimlik[0])
    tk = (kol.get(olay) or {}).get("takvim") or {} if olay else {}
    ilk, son = _gun_yaz(tk.get("ilk")), _gun_yaz(tk.get("son"))
    if ilk and son:
        s.append("%s kolonuna göre veri %s ile %s arasını kapsıyor." % (olay, ilk, son))
    if ref:
        s.append("Referans tarihi %s: Değişken pencereleri bu tarihten geriye sayılır." % ref)
    hedef = [k for k in (((roller or {}).get("hedef") or {}).get("kolonlar") or []) if k in kolonlar]
    if hedef:
        s.append("Hedef kolonu %s." % ", ".join(hedef))
    kir_ = [k for k in (((roller or {}).get("kirilim") or {}).get("kolonlar") or []) if k in kolonlar]
    if kir_:
        s.append("Kırılım kolonu %s: Her değeri için ayrı değişkenler üretilir, kolonun kendisi baz tabloda kalmaz." % ", ".join(kir_))
    seg_ = [k for k in (((roller or {}).get("segment") or {}).get("kolonlar") or []) if k in kolonlar]
    if seg_:
        s.append("Segment kolonu %s: Baz tabloya aynen taşınır." % ", ".join(seg_))
    for a in (alinan or [])[:3]:
        al = [k for k in (a.get("kolonlar") or []) if k in kolonlar]
        if al and a.get("anahtar"):
            s.append("%s tablosundan %s ile alınan kolonlar: %s%s." % (a.get("tablo") or "Başka", ", ".join(a["anahtar"]), ", ".join(al[:6]),
                                                                   (" ve %s kolon daha" % _binlik(len(al) - 6)) if len(al) > 6 else ""))
    # (ekrandaki «Basit Tip» sutunuyla AYNI ayrim: ozet_aday.kolon_tipi)
    from fe_agent import ozet_aday
    say = {}
    for k in var:
        try:
            b_ = ozet_aday.kolon_tipi(k, kol[k], "", kimlik=k in kimlik, kisisel=k in set(kisisel or ()))["basit"].lower()
        except Exception:       # pylint: disable=broad-except
            b_ = kol[k].get("tur") or ""
        say[b_] = say.get(b_, 0) + 1
    tur = ["%s %s" % (_binlik(say[a]), a) for a in ("sayısal", "kategorik", "tarih", "metin", "kimlik") if say.get(a)]
    if tur:
        s.append("Kolon türleri: %s." % ", ".join(tur))
    n = len([k for k in kolonlar if k in set(kisisel or ())])
    if n:
        s.append("%s kolon kişisel veri taşıyor, değerleri dil modeline gönderilmez." % _binlik(n))
    if hata:                    # (kolonlar arasi kural cok cok az satirda tutmuyor)
        s.append("Veride hata olabilir: %s kural çok az satırda tutmuyor, ayrıntısı ve düzenleme önerisi Veri Kalitesi bölümünde." % _binlik(hata))
    return s


_OZET_TEKRAR = re.compile(r"\d[\d.,]*\s*(sat[ıi]r|kolon|s[üu]tun)|sat[ıi]rdan olu[şs]|ba[şs]ka tablodan|tablosundan al[ıi]n|e[şs]le[şs]tiril|al[ıi]nm[ıi][şs]t[ıi]r", re.I)


def ozet_birlestir(kod_cumleleri, model_metni):
    """Ozet: kodun cumleleri + «Dil modelinin yorumu: ...». Doner: (metin, yazan). Dil modelinin, kodun zaten yazdigini TEKRAR eden
    cumleleri (satir / kolon sayisi, baska tablodan alinan kolonlar) atilir."""
    kod = " ".join(c for c in kod_cumleleri or [] if c)
    model = re.sub(r"\s+", " ", str(model_metni or "")).strip()
    if model.startswith(OZET_MODEL_ON):
        model = model[len(OZET_MODEL_ON):].strip()
    if kod and model:
        model = " ".join(c for c in re.split(r"(?<=[.!?])\s+", model) if c.strip() and not _OZET_TEKRAR.search(_kucuk(c)))
    if kod and model:
        return "%s %s %s" % (kod, OZET_MODEL_ON, model), "ikisi"
    return (kod, "kod") if kod else (model, "model")


def kod_hassas(bulgu, kolonlar, icinde=None):
    """Hassas Bilgiler maddeleri («KOLON: ...»; ekran bastaki kolon adini ilk sutuna alir). icinde: kisisel_iceren'in ikinci
    ciktisi ({metin kolonu: [icinde degeri gecen kisisel kolonlar]})."""
    neden = hassas_nedenleri(bulgu)
    cikti = []
    for k in kolonlar:
        if k not in neden:
            continue
        ic = [x for x in (icinde or {}).get(k) or []]
        if ic:
            turler = []
            for x in ic:
                t_ = _pii_turu(neden.get(x))[1] or "kişisel veri"
                if t_ not in turler:
                    turler.append(t_)
            m = "Metnin içinde başka kolonlardaki kişisel veriler geçiyor (%s). Metnin kendisi dil modeline gönderilmez." % ", ".join(turler)
        else:
            nasil, tur = _pii_turu(neden[k])
            if nasil == "kolon adı":
                m = "Kişisel veri. Kolon adı %s tuttuğunu gösteriyor. Değerleri dil modeline gönderilmez." % tur
            elif nasil == "değer deseni":
                m = "Kişisel veri. Değerleri %s biçiminde. Değerleri dil modeline gönderilmez." % tur
            else:
                m = "Kişisel veri. Değerleri dil modeline gönderilmez."
        cikti.append("%s: %s Modele doğrudan girmemeli." % (k, m))
    return cikti[:MADDE_EN_COK]


def hassas_nedenleri(bulgu):
    """bulgular() ciktisindan KISISEL VERI kolonlari ve nedeni: {kolon: "kişisel veri (kolon adı: ...)" | "kişisel veri (değer
    deseni: ...)"}. Yalniz bulgu["kisisel"]: ornek satirlarda her satiri farkli diye degeri paylasilmayan sayi kolonu (tutar
    gibi) hassas DEGILDIR, buraya girmez."""
    kisisel, cikti = set(bulgu.get("kisisel") or []), {}
    for satir in bulgu.get("kolonlar") or []:
        m = _HASSAS_NEDEN.match(str(satir))
        if m and m.group(1) in kisisel:
            cikti[m.group(1)] = m.group(2).strip()
    for k in kisisel:
        cikti.setdefault(k, "kişisel veri")
    return cikti


def ozet_var(t):
    """Tablonun kolon ozeti var mi (en az bir kolonun olculeri gelmis): yorum ancak o zaman baslar."""
    o = t.get("ozet") if isinstance(t, dict) else None
    return isinstance(o, dict) and isinstance(o.get("kolon"), dict) \
        and any(isinstance(v, dict) and not v.get("bekliyor") for v in o["kolon"].values())


def _binlik(n):
    return ("%d" % int(n)).replace(",", ".") if abs(int(n)) < 1000 else "{:,}".format(int(n)).replace(",", ".")


def _yuzde(oran):
    return ("%.2f" % (float(oran) * 100.0)).rstrip("0").rstrip(".").replace(".", ",")


def ozet_dayanagi(ozet, kolonlar=None):
    """Yorumun dayandigi kolon ozeti: {"satir", "tam", "ornek", "kismi", "ornek_kolon", "olcusuz"} (yorumla birlikte
    saklanir, ekranda yazar). ornek_kolon: olculeri tablonun tamamindan degil ORNEKLEMDEN gelen kolon sayisi; olcusuz:
    olcusu henuz gelmemis kolon sayisi (ikisi de 0 ise yorumun butun kolon analizleri tablonun tamamindandir)."""
    orn = ozet.get("ornek") if isinstance(ozet.get("ornek"), dict) else None
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    adlar = list(kolonlar) if kolonlar is not None else list(kol)
    olcusuz = sum(1 for a in adlar if not isinstance(kol.get(a), dict) or kol[a].get("bekliyor") or kol[a].get("bos") is None)
    return {"satir": int(ozet.get("satir") or 0), "tam": bool(ozet.get("tam")), "ornek": bool(orn and orn.get("kolon")),
            "kismi": bool(ozet.get("kismi")), "ornek_kolon": sum(1 for a in adlar if isinstance(kol.get(a), dict) and kol[a].get("ornekten")),
            "olcusuz": olcusuz}


METIN_TURU = {"serbest": "serbest metin", "kimlik": "kimlik benzeri (neredeyse her satırda farklı)", "kisisel": "kişisel veri", "kisa": "kısa metin"}


def _tr_sayi(x):
    """Sayinin dil modeline giden yazimi: binlik ayraci nokta, ondalik ayraci VIRGUL (satir sayilariyla ayni duzen: «4.000»
    dort bindir; ondalik nokta kullanilsaydi «313.451» uc yuz on uc bin diye okunabilirdi). En cok iki ondalik basamak
    (mutlak degeri 1'den kucukse dort)."""
    f = float(x)
    if f == int(f) and abs(f) < 1e15:
        return _binlik(int(f))
    m = ("%.*f" % (2 if abs(f) >= 1 else 4, f)).rstrip("0").rstrip(".")
    tam, _n, kesir = m.partition(".")
    eksi, tam = tam.startswith("-"), tam.lstrip("-")
    return ("-" if eksi and (int(tam) or kesir) else "") + "{:,}".format(int(tam)).replace(",", ".") + (("," + kesir) if kesir else "")


def _ozel_mi(deger):
    try:
        f = float(str(deger).replace(",", "."))
    except Exception:           # pylint: disable=broad-except
        return False
    return f == int(f) and int(f) in OZEL_DEGERLER


def ozet_ayrintisi(ozet, kolonlar, dagilim=None, kisisel=None, deger_en_cok=None):
    """KOLON OZETINDEN her kolonun DAGILIM bilgisi: {kolon: [dil modeline giden parcalar]}. Butun sayilar ozetten ve
    kategorik kolonlarin dagilim dosyasindan (tablonun tamami; «ornekten» isaretli kolonda orneklem) gelir; burada yalniz
    bicimlenir ve pay hesaplanir (Python). dagilim: ks._dagilim_oku ciktisi ({"kolon": {ad: [[deger, satir]]}, "payda"}).
    DEGER PAYLASIMI: kisisel veri kolonunun (kisisel: gorulen satirlarda kolon adi / deger deseniyle taninanlar, bkz.
    bulgular; ozetin «saklanmaz» / «kisisel» dedikleri) ve ozetin TABLONUN TAMAMINDA kimlik benzeri buldugu kolonun
    HICBIR degeri (en kucuk / en buyuk dahil) yazilmaz: yalniz turu ve sekli. «Kimlik benzeri» karari burada ozettendir
    (gorulen 20 satirda her satiri farkli gorunen bir kod kolonu tablonun tamaminda birkac degerli olabilir)."""
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    satir = int(ozet.get("satir") or 0)
    dag = (dagilim or {}).get("kolon") if isinstance((dagilim or {}).get("kolon"), dict) else {}
    payda = (dagilim or {}).get("payda") if isinstance((dagilim or {}).get("payda"), dict) else {}
    en_cok = int(deger_en_cok or DEGER_EN_COK)      # (cok kolonlu tabloda metin butceyi asarsa _calistir dusurur)
    from fe_agent import ozet_aday
    cikti = {}
    for ad in kolonlar:
        k = kol.get(ad)
        if not isinstance(k, dict) or k.get("bekliyor") or k.get("bos") is None:
            continue
        p, tur = [], k.get("tur")
        gizli = bool(k.get("kimlik") or k.get("saklanmaz") or k.get("metin_turu") in ("kisisel", "kimlik"))
        acik = not gizli and ad not in (kisisel or ())
        kapsam = "örneklemde" if k.get("ornekten") else "tablonun tamamında"
        try:
            if tur == "kategorik":
                d = [x for x in (dag.get(ad) or []) if isinstance(x, (list, tuple)) and len(x) == 2]
                pay = int(payda.get(ad) or satir or 0)
                if not acik:
                    p.append("DEĞERLER PAYLAŞILMADI")
                elif d and pay:
                    yaz = ["«%s» %s satır (yüzde %s)" % (str(v)[:40], _binlik(a), _yuzde(float(a) / pay)) for v, a in d[:en_cok]]
                    p.append("değerleri (%s): %s%s" % (kapsam, ", ".join(yaz), (" ve %s değer daha" % _binlik(len(d) - en_cok)) if len(d) > en_cok else ""))
                    ozel = [(v, a) for v, a in d if _ozel_mi(v)]
                    if ozel and len(d) > len(ozel):
                        p.append("özel değer olabilir: " + ", ".join("%s (%s satır)" % (str(v)[:20], _binlik(a)) for v, a in ozel[:6]))
                elif k.get("en_sik"):
                    p.append("en sık değerler (%s): %s" % (kapsam, ", ".join("«%s» yüzde %s" % (str(v)[:40], _yuzde(o)) for v, o in k["en_sik"])))
            elif tur == "sayısal":
                if k.get("kimlik"):
                    p.append("KİMLİK BENZERİ (%s): dağılım ölçüleri hesaplanmaz" % k["kimlik"])
                elif not acik:
                    p.append("DEĞERLER PAYLAŞILMADI")
                elif ozet_aday.kod_sayi_mu(ad, k):
                    # SAYI TIPINDE KOD KOLONU (adindan): ortalama / medyan / yuzdelik bir sey soylemez, dil modeline verilmez
                    p.append("KOD KOLONU (sayı tipinde tutulan kod / numara: toplamı, ortalaması, medyanı anlamsızdır; büyüklük olarak yorumlama)")
                    if k.get("min") is not None and k.get("max") is not None:
                        p.append("kod aralığı (%s): %s - %s" % (kapsam, _tr_sayi(k["min"]), _tr_sayi(k["max"])))
                    uc = [x for x in (k.get("min"), k.get("max")) if x is not None and _ozel_mi(x)]
                    if uc:
                        p.append("özel değer olabilir: %s" % ", ".join(_tr_sayi(x) for x in uc))
                else:
                    olcu = [(ad_, k.get(a)) for ad_, a in (("en küçük", "min"), ("1. yüzdelik", "p1"), ("5. yüzdelik", "p5"), ("medyan", "medyan"),
                                                           ("ortalama", "ort"), ("95. yüzdelik", "p95"), ("99. yüzdelik", "p99"), ("en büyük", "max"),
                                                           ("standart sapma", "std"))]
                    olcu = ["%s %s" % (ad_, _tr_sayi(v)) for ad_, v in olcu if v is not None]
                    if olcu:
                        p.append("dağılım (%s): %s" % (kapsam, ", ".join(olcu)))
                    if k.get("yaklasik") or k.get("yuzdelik_ornekten"):
                        p.append("yüzdelikler %s" % ("örneklemden" if k.get("yuzdelik_ornekten") else "yaklaşık"))
                    for ad_, a in (("sıfır olan satır", "sifir"), ("negatif olan satır", "negatif")):
                        if k.get(a):
                            p.append("%s: yüzde %s" % (ad_, _yuzde(k[a])))
                    uc = [x for x in (k.get("min"), k.get("max")) if x is not None and _ozel_mi(x)]
                    if uc:
                        p.append("özel değer olabilir: %s" % ", ".join(_tr_sayi(x) for x in uc))
            elif tur == "tarih":
                if k.get("gun") is not None:
                    p.append("aralığın uzunluğu: %s gün" % _binlik(k["gun"]))
            else:
                if k.get("uz_min") is not None:
                    p.append("uzunluk %s - %s karakter (ortalama %s)" % (_binlik(k["uz_min"]), _binlik(k["uz_max"]), _tr_sayi(k.get("uz_ort") or 0)))
                    if k.get("kelime_ort") is not None:
                        p.append("ortalama kelime sayısı %s" % _tr_sayi(k["kelime_ort"]))
                if k.get("metin_turu") in METIN_TURU:
                    p.append(METIN_TURU[k["metin_turu"]])
                if k.get("saklanmaz"):
                    p.append("DEĞERLER SAKLANMAZ (%s)" % k["saklanmaz"])
        except Exception:       # pylint: disable=broad-except
            pass                # (bu kolonun ayrintisi bicimlenemedi: hukmu yine gider)
        if p:
            cikti[ad] = p
    return cikti


COK_YAKLASIK = 3            # yaklasik farkli deger sayisi en az buysa kolon «tek degerli» OLAMAZ
HUKUMLER = {"farkli": "HER SATIRDA FARKLI (benzersiz)", "tekrar": "TEKRAR EDİYOR (benzersiz DEĞİL)", "tek": "TEK DEĞERLİ",
            "bos": "TAMAMI BOŞ", "belirsiz": "KESİN DEĞİL", "yok": "ölçüsü yok"}


# Dil modeline hukumler BUYUK HARFLE verilir (gozden kacmasin). Yorumda aynen geri yazdiysa duz yaziya cevrilir.
_HUKUM_DUZ = (("KESİN DEĞİL", "kesin değil"), ("HER SATIRDA FARKLI", "her satırda farklı"), ("TEKRAR EDİYOR", "tekrar ediyor"),
              ("benzersiz DEĞİL", "benzersiz değil"), ("TEK DEĞERLİ", "tek değerli"), ("TAMAMI BOŞ", "tamamı boş"))


# GIRDININ ETIKETLERI YORUMA TASINMAZ: dil modeline giden metinde bulgular «BELİRLİYOR: ...», kolon ozeti «DEĞERLER SAKLANMAZ»
# gibi BUYUK HARFLI etiketlerle yazar. Zayif model bunlari yorumuna aynen (ve «cross-column bulgu» diye Ingilizce) tasiyabilir.
# Ekrana cikmadan: «Kolonlar arası bulgu 'ETİKET' gösteriyor ki / ile» girisi atilir (cumlenin kalani bulguyu zaten soyler),
# kalan etiketler kucuk harfe cevrilir, Ingilizce soz Turkcesiyle degisir.
_ETIKET_DUZ = (("AYNI DEĞER", "aynı değer"), ("AZ SATIR", "az satır"), ("BELİRLİYOR", "belirliyor"), ("BİREBİR", "birebir"),
               ("TARİHLE BAŞLIYOR", "tarihle başlıyor"), ("TARİHTEN TÜREMİŞ", "tarihten türemiş"), ("TOPLAM / FARK", "toplam / fark"),
               ("İKİ TARİH", "iki tarih"), ("İKİSİNDEN BİRİ", "ikisinden biri"), ("İÇERİYOR", "içeriyor"),
               ("DEĞERLE BAŞLIYOR", "değerle başlıyor"), ("BİRLİKTE BOŞ", "birlikte boş"), ("YALNIZ BİRİ DOLU", "yalnız biri dolu"),
               ("DEĞERE GÖRE DOLU", "değere göre dolu"),
               ("DEĞERLER SAKLANMAZ", "değerler saklanmaz"), ("DEĞERLER PAYLAŞILMADI", "değerler paylaşılmadı"), ("KİMLİK BENZERİ", "kimlik benzeri"))
_BULGU_SOZU = r"(?:kolonlar\s+aras[ıi]|cross[\s-]*column)\s+bulgu(?:su|lar[ıi])?"
_ETIKET_GIRIS = re.compile(_BULGU_SOZU + r"\s*[\"'«“‘`]\s*(?:%s)\s*[\"'»”’`]\s*(?:g[öo]steriyor\s+ki|ile|:|,)?\s*"
                           % "|".join(re.escape(b) for b, _d in _ETIKET_DUZ), re.I)
_ETIKET_TEK = [(re.compile(r"(?<![\w])%s(?![\w])" % re.escape(b), re.U), d) for b, d in _ETIKET_DUZ]
_YABANCI = re.compile(r"cross[\s-]*column", re.I)


def _buyuk_bas(metin):
    return (u"İ" if metin[:1] == "i" else "I" if metin[:1] == u"ı" else metin[:1].upper()) + metin[1:] if metin else metin


def _etiket_duz(metin):
    metin = str(metin or "")
    while True:
        m = _ETIKET_GIRIS.search(metin)
        if not m:
            break
        bas, son = metin[:m.start()], metin[m.end():]
        if not bas.strip() or bas.rstrip()[-1:] in ".!?":       # (giris cumlenin basindaydi: kalan cumle buyuk harfle baslar)
            son = _buyuk_bas(son)
        metin = bas + son
    for desen, duz in _ETIKET_TEK:
        metin = desen.sub(duz, metin)
    def yabanci(m):
        bas = metin[:m.start()]
        return "Kolonlar arası" if not bas.strip() or bas.rstrip()[-1:] in ".!?" else "kolonlar arası"
    return _YABANCI.sub(yabanci, metin)


def _hukum_duz(metin):
    for buyuk, duz in _HUKUM_DUZ:
        metin = metin.replace(buyuk, duz)
    return _etiket_duz(metin)


def ozet_hukumleri(ozet, kolonlar, ayrinti=None):
    """Kolon ozetinden her kolonun HUKMU: {kolon: {"kod", "metin", "satir": dil modeline giden satir, "cok"}}. Butun
    sayilar ozetten; burada hesap yok, yalniz karsilastirma. kod: farkli (bos yok ve farkli deger sayisi = satir sayisi),
    tekrar, tek, bos, belirsiz (farkli deger sayisi yaklasik / orneklemden / alt sinir), yok (olcusu gelmemis).
    cok: kolonda EN AZ IKI farkli deger oldugu kesin (farkli deger sayisi yaklasik olsa da: orneklemde / alt sinirda
    gorulen deger tabloda vardir; yaklasik sayimda en az COK_YAKLASIK). «Sabit / tek degerli» iddiasi bununla celisir."""
    satir, kol, cikti = int(ozet.get("satir") or 0), ozet.get("kolon") or {}, {}
    for ad in kolonlar:
        k = kol.get(ad)
        if not isinstance(k, dict) or k.get("bekliyor") or k.get("bos") is None:
            cikti[ad] = {"kod": "yok", "metin": HUKUMLER["yok"], "satir": "%s | ölçüsü yok" % ad}
            continue
        bos, tekil = float(k.get("bos") or 0.0), int(k.get("tekil") or 0)
        nitelik = "örneklemden" if k.get("ornekten") else "en az" if k.get("tekil_alt") else "yaklaşık" if k.get("tekil_yaklasik") else "kesin"
        parca = ["%s | %s | boş: yüzde %s" % (ad, k.get("tur") or "?", _yuzde(bos)), "farklı değer: %s (%s)" % (_binlik(tekil), nitelik)]
        if k.get("tur") == "tarih" and k.get("min") and k.get("max"):
            parca.append("aralık: %s ile %s" % (k["min"], k["max"]))
        if bos >= 1.0 or not tekil:
            kod, metin = "bos", "TAMAMI BOŞ"
        elif tekil == 1 and nitelik == "kesin":
            kod, metin = "tek", "TEK DEĞERLİ (dolu satırların hepsinde aynı değer)"
        elif nitelik == "yaklaşık" and satir and tekil * 2 < satir:
            # (yaklasik sayim satir sayisinin yarisina bile ulasmiyor: sayimin payi ne olursa olsun kolon tekrar ediyor)
            kod, metin = "tekrar", "TEKRAR EDİYOR (benzersiz DEĞİL): %s satırda yaklaşık %s farklı değer" % (_binlik(satir), _binlik(tekil))
        elif nitelik != "kesin":
            kod, metin = "belirsiz", "her satırda farklı olup olmadığı KESİN DEĞİL (farklı değer sayısı %s)" % nitelik
        elif bos == 0.0 and tekil == satir:
            kod, metin = "farkli", "HER SATIRDA FARKLI (benzersiz)"
        else:
            kod, metin = "tekrar", "TEKRAR EDİYOR (benzersiz DEĞİL): %s satırda %s farklı değer" % (_binlik(satir), _binlik(tekil))
        cok = kod in ("farkli", "tekrar") or (kod == "belirsiz" and tekil >= (2 if nitelik in ("örneklemden", "en az") else COK_YAKLASIK))
        # (ayrinti: ozet_ayrintisi; kolonun tablonun tamamindaki dagilimi hukumden ONCE yazilir)
        cikti[ad] = {"kod": kod, "metin": metin, "satir": " | ".join(parca + list((ayrinti or {}).get(ad) or []) + [metin]), "cok": cok}
    return cikti


def cok_degerliler(hukumler):
    """ozet_hukumleri ciktisindan, en az iki farkli degeri oldugu KESIN olan kolonlar."""
    return set(k for k, v in hukumler.items() if v.get("cok"))


def ozet_bulgulari(ozet, kolonlar, ayrinti=None):
    """KOLON OZETINDEN dil modeline giden satirlar: kapsam ve her kolonun olculeri, dagilimi (ayrinti: ozet_ayrintisi) ve
    hukmu (bkz. ozet_hukumleri). Yorumun kolon ANALIZI yalniz bu satirlara dayanir."""
    satir = int(ozet.get("satir") or 0)
    d = ozet_dayanagi(ozet, kolonlar)
    kapsam = ("tablonun TAMAMI" if d["tam"] else "tablonun yalnız İLK satırları") + ": %s satır" % _binlik(satir)
    s = ["KOLON ÖZETİ (%s; Python ile hesaplandı). Kolonların doluluğunu, farklı değer sayısını, dağılımını, değerlerinin payını ve "
         "«her satırda farklı (benzersiz)», «tek değerli», «boş» hükümlerini YALNIZ buradan yaz:" % kapsam]
    if d["kismi"]:
        s.append("  (Özetin hesabı sürüyor: ölçüsü henüz gelmemiş kolon «ölçüsü yok» yazar; o kolon için tablonun tamamına dair gözlem yazma.)")
    if d["ornek"]:
        s.append("  («örneklemden» / «örneklemde» yazan ölçü tablonun tamamından değil, bir örneklemden: «tablonun tamamında» deme, kesin hüküm verme.)")
    h = ozet_hukumleri(ozet, kolonlar, ayrinti)
    return s + ["  " + h[ad]["satir"] for ad in kolonlar]



def kolon_degerleri(ozet, kolonlar, dagilim=None, kisisel=None):
    """Her kolonun DEGERLERI, kodun yazdigi haliyle (ekrandaki «Değerler» sutunu; dil modelinin cumlesine BIRAKILMAZ: dil
    modeli degerleri kisaltarak yazabiliyor). Butun sayilar kolon ozetinden ve deger dagilimi dosyasindan (tablonun tamami;
    «ornekten» ise orneklem). Doner: {kolon: {"tur", "gizli", "ornekten", "tekil", "degerler": [[deger, satir, pay]],
    "kalan": yazilmayan deger sayisi, "olcu": [[ad, yazili sayi]], "aralik": [ilk, son]}}.
    gizli: kisisel veri / kimlik benzeri kolon (hicbir degeri yazilmaz; bkz. ozet_ayrintisi)."""
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    satir = int(ozet.get("satir") or 0)
    dag = (dagilim or {}).get("kolon") if isinstance((dagilim or {}).get("kolon"), dict) else {}
    payda = (dagilim or {}).get("payda") if isinstance((dagilim or {}).get("payda"), dict) else {}
    from fe_agent import ozet_aday
    cikti = {}
    for ad in kolonlar:
        k = kol.get(ad)
        if not isinstance(k, dict) or k.get("bekliyor") or k.get("bos") is None:
            continue
        tur = k.get("tur") or ""
        gizli = bool(k.get("kimlik") or k.get("saklanmaz") or k.get("metin_turu") in ("kisisel", "kimlik")) or ad in (kisisel or ())
        if not gizli:           # (kolon ADI kisisel veri diyorsa da yazilmaz: eski yorum kaydinda kisisel listesi yoktur)
            try:
                from fe_agent import sozluk
                gizli = bool(sozluk._pii_ad_mi(ad))
            except Exception:   # pylint: disable=broad-except
                gizli = False
        kayit = {"tur": tur, "gizli": gizli, "ornekten": bool(k.get("ornekten")), "tekil": int(k.get("tekil") or 0), "degerler": [], "kalan": 0,
                 "olcu": [], "aralik": []}
        try:
            if gizli:
                pass
            elif tur == "kategorik":
                d = [x for x in (dag.get(ad) or []) if isinstance(x, (list, tuple)) and len(x) == 2]
                pay = int(payda.get(ad) or satir or 0)
                if d and pay:
                    kayit["degerler"] = [[str(v)[:60], int(a), float(a) / pay] for v, a in d[:DEGER_SAYFA]]
                elif k.get("en_sik"):
                    kayit["degerler"] = [[str(v)[:60], None, float(o)] for v, o in k["en_sik"]]
                kayit["kalan"] = max(0, kayit["tekil"] - len(kayit["degerler"]))
            elif tur == "sayısal":
                # (sayi tipinde KOD kolonunda medyan / ortalama yazilmaz: anlamsiz)
                if ozet_aday.kod_sayi_mu(ad, k):
                    # (kod kolonu buyukluk degildir: yalniz kodlarin araligi yazilir; degerleri tek tek kolon ozetinde sayilmadi)
                    if k.get("min") is not None and k.get("max") is not None:
                        kayit["olcu"] = [["kod aralığı", "%s ile %s arası" % (_tr_sayi(k["min"]), _tr_sayi(k["max"]))]]
                else:
                    olculer = (("en küçük", "min"), ("medyan", "medyan"), ("ortalama", "ort"), ("en büyük", "max"))
                    kayit["olcu"] = [[ad_, _tr_sayi(k[a])] for ad_, a in olculer if k.get(a) is not None]
            elif tur == "tarih" and k.get("min") and k.get("max"):
                kayit["aralik"] = [str(k["min"]), str(k["max"])]
        except Exception:       # pylint: disable=broad-except
            pass
        cikti[ad] = kayit
    return cikti


# ---------------------------------------------------------------------------
# KISALTMA: dil modeli bir kolonun degerlerini «(A, B, ...)» diye KISALTARAK yazabiliyor (22 degerin ucu). Yarim liste okuyani
# yaniltir (sonraki adimlar ve kullanici kolonun butun degerlerini o sanir). Degerlerin TAMAMI kodla, «Değerler» sutununda
# yazilir; yorumda uc nokta gecen ayrac ici liste ATILIR, tek basina kalan uc nokta silinir.
# ---------------------------------------------------------------------------
_KISALTMA = re.compile(r"\.{3,}|…")
_KISALTMA_AYRAC = re.compile(r"\s*\([^()]*(?:\.{3,}|…)[^()]*\)")


def kisaltma_suz(yorum):
    """Yorumun her metninden kisaltilmis listeleri atar (YERINDE). Doner: kisaltma gorulen kolon adlari / bolum adlari."""
    gorulen = []

    def sade(m):
        m = _KISALTMA_AYRAC.sub("", m)
        m = re.sub(r"\s*,?\s*(?:\.{3,}|…)", "", m)
        return re.sub(r"\s+([.,;:])", r"\1", re.sub(r"\s+", " ", m)).strip()
    if _KISALTMA.search(yorum.get("ozet") or ""):
        gorulen.append("özet")
        yorum["ozet"] = sade(yorum["ozet"])
    for oge in yorum.get("kolonlar") or []:
        if _KISALTMA.search(oge.get("yorum") or ""):
            gorulen.append(oge["ad"])
            oge["yorum"] = sade(oge["yorum"])
    yorum["kolonlar"] = [o for o in yorum.get("kolonlar") or [] if o.get("yorum")]
    for anahtar, baslik in BOLUMLER:
        yeni = []
        for m in yorum.get(anahtar) or []:
            if _KISALTMA.search(m):
                gorulen.append(baslik)
                m = sade(m)
            if m:
                yeni.append(m)
        yorum[anahtar] = yeni
    return gorulen


def kirilim_satirlari(kir, rol_ad=None):
    """KIRILIMLAR: dil modeline giden satirlar (ks.kirilim_isle ciktisindan; yalniz bicim, hesap yok). Butce asilirsa sayi
    kolonlari azaltilir (satir adedi, pay ve hedef orani her zaman kalir)."""
    if not isinstance(kir, dict) or not kir.get("boyut"):
        return []
    rol_ad = rol_ad or {}
    h = kir.get("hedef") if isinstance(kir.get("hedef"), dict) else None

    def kur(olcu_adet, cift_satir=True):
        olcu = list(kir.get("olcu") or [])[:olcu_adet]
        s = ["KIRILIMLAR (tablonun TAMAMI: %s satır; Spark ile sayıldı, paylar ve ortalamalar Python ile hesaplandı. Kırılımsız (tablonun tamamı), "
             "hedef, segment, kırılım ve dönem kolonlarının HER DEĞERİ ve iki kolonun BİRLİKTE her bileşimi için satır adedi, satır payı%s%s. "
             "Bu sayıları AYNEN yazabilirsin; bunlardan yeni sayı HESAPLAMA):"
             % (_binlik(kir.get("satir") or 0), (", %s = %s olan satırların oranı" % (h["kolon"], h["deger"])) if h else "",
                ", sayı kolonlarının toplamı ve ortalaması" if olcu else "")]
        if h and h.get("oran") is not None:
            s.append("  tablonun tamamında (kırılımsız) %s = %s oranı yüzde %s (%s satır)" % (h["kolon"], h["deger"], _yuzde(h["oran"]), _binlik(h.get("satir") or 0)))
        if olcu and kir.get("toplam"):
            s.append("  tablonun tamamında sayı kolonları: " + "; ".join(
                "%s: dolu %s satır, toplam %s, ortalama %s, en küçük %s, en büyük %s" % (k, _binlik(x[0]), x[1], x[2], x[3], x[4])
                for k, x in zip(olcu, kir["toplam"]) if x and x[0]))
        for b in kir["boyut"]:
            if b.get("cift"):
                il, (ka, kb) = b.get("iliski") or {}, (b.get("kolonlar") or ["", ""])[:2]
                s.append("  %s ile %s BİRLİKTE (iki kolon; %s bileşim):" % (ka, kb, _binlik(b.get("deger_sayisi") or 0)))
                if il.get("tur") == "birebir":
                    s.append("    İLİŞKİ: BİREBİR. Her %s değeri tek bir %s değeriyle birlikte görülüyor: iki kolon aynı ayrımı taşır." % (ka, kb))
                elif il.get("tur") == "ic_ice":
                    s.append("    İLİŞKİ: İÇ İÇE. %s kolonunun her değeri %s kolonunun tek bir değerinin altında: %s üst gruptur, %s onun alt "
                             "kırılımıdır. %s ile kurulan ayrım %s bilgisini de taşır." % (il["alt"], il["ust"], il["ust"], il["alt"], il["alt"], il["ust"]))
                else:
                    s.append("    İLİŞKİ: İÇ İÇE DEĞİL. İki kolon ayrı bilgi taşır (birden çok %s değeriyle görülen %s değeri: %s; tersi: %s)."
                             % (kb, ka, _binlik(il.get("a_cok") or 0), _binlik(il.get("b_cok") or 0)))
                if not cift_satir:
                    continue
            else:
                s.append("  %s (%s kolonu%s) değerlerine göre:" % (b["kolon"], str(rol_ad.get(b.get("rol")) or b.get("rol") or "").lower(),
                                                                  "; ay düzeyinde" if b.get("ay") else ""))
            for d in (b.get("degerler") or [])[:KIRILIM_METIN_DEGER]:
                parca = ["%s: %s satır (yüzde %s)" % ("boş" if d.get("deger") is None else "«%s»" % str(d["deger"])[:40], _binlik(d["satir"]), _yuzde(d["pay"]))]
                if h and d.get("hedef") is not None:
                    parca.append("%s = %s oranı yüzde %s (%s satır)" % (h["kolon"], h["deger"], _yuzde(d["hedef"]), _binlik(d.get("hedef_satir") or 0)))
                for k, x in zip(olcu, d.get("olcu") or []):
                    if x and x[0]:
                        parca.append("%s toplam %s, ortalama %s" % (k, x[1], x[2]))
                s.append("    - " + " | ".join(parca))
            fazla = int(b.get("deger_sayisi") or 0) - min(len(b.get("degerler") or []), KIRILIM_METIN_DEGER)
            if fazla > 0:
                s.append("    (ve %s değer daha: burada yazmıyor)" % _binlik(fazla))
        return s
    adet = min(len(kir.get("olcu") or []), KIRILIM_METIN_OLCU)
    while True:
        s = kur(adet)
        if sum(len(x) + 1 for x in s) <= KIRILIM_BUTCE:
            return s
        if adet == 0:           # (hala sigmiyorsa «birlikte» kirilimlarin satirlari yazilmaz; İLİŞKİ satiri kalir)
            return kur(0, False)
        adet = adet // 2


def referans_bul(iliski, tarihler, saatli=()):
    """REFERANS TARIHI KOLONU (kodun buldugu): KOLONLAR ARASI BULGULAR'da baska tarih kolonlari «X ≤ R» diye ONDAN ONCE cikan ve
    kendisi hicbir bulguda once gelen tarafta olmayan tarih kolonu R (or. islem tarihi ≤ gozlem tarihi). Zayif (az satirli)
    bulgu sayilmaz. saatli: saat bilgisi tasiyan tarih kolonlari (islemin zaman damgasi): referans OLAMAZ. Doner: (R | "", [ondan
    once gelen tarih kolonlari])."""
    cift = [tuple(str(x) for x in b["kolonlar"]) for b in (iliski or {}).get("bulgular") or []
            if isinstance(b, dict) and b.get("tur") == "tarih_sirasi" and len(b.get("kolonlar") or []) == 2 and not b.get("zayif")]
    cift = [c for c in cift if c[0] in tarihler and c[1] in tarihler]
    once = set(a for a, _b in cift)
    aday = [k for k in tarihler if k not in once and k not in set(saatli) and any(b == k for _a, b in cift)]
    if len(aday) != 1:
        return "", []
    return aday[0], [a for a, b in cift if b == aday[0]]


def islem_satirlari(t, ozet, kolonlar, iliski=None):
    """YAPILABİLECEK İŞLEMLER: platformun bu tabloda yapabildikleri (roller, kolon turleri ve olcu katalogundan; kodun bildigi).
    Dil modeli degisken fikirlerini bunlara gore kurar: olmayan bir islemi onermesin, olanlari gozden kacirmasin."""
    from fe_agent import adim_donusum, degisken_uretim
    from fe_agent import kaynak_sayfa as ks
    r = ks.roller(t)
    kol = ozet.get("kolon") if isinstance(ozet.get("kolon"), dict) else {}
    var = [k for k in kolonlar if isinstance(kol.get(k), dict)]
    gizli = lambda o: bool(o.get("kimlik") or o.get("saklanmaz") or o.get("metin_turu") in ("kisisel", "kimlik"))     # noqa: E731
    from fe_agent import ozet_aday
    kodlar = [k for k in var if not gizli(kol[k]) and ozet_aday.kod_sayi_mu(k, kol[k])]     # (sayi tipinde kod: olcu degildir)
    sayi = [k for k in var if kol[k].get("tur") == "sayısal" and not gizli(kol[k]) and k not in kodlar]
    kat = [(k, int(kol[k].get("tekil") or 0)) for k in var if kol[k].get("tur") == "kategorik" and not gizli(kol[k]) and int(kol[k].get("tekil") or 0) >= 2]
    tarih = [k for k in var if kol[k].get("tur") == "tarih"]
    s = ["YAPILABİLECEK İŞLEMLER (platformun bu tabloda yapabildikleri; kod çıkardı. Değişken fikirlerini YALNIZ bunlarla kur):"]
    kimlik = [k for k in r["kimlik"]["kolonlar"] if k in kolonlar]
    s.append("  özetleme anahtarı: " + ("%s (tablo bu kolon başına tek satıra indirilebilir)" % ", ".join(kimlik) if kimlik
                                        else "tekil kimlik kolonu SEÇİLMEDİ (anahtar olarak uygun görünen kolonu sen söyle)"))
    donem = [k for k in r["donem"]["kolonlar"] if k in kolonlar]
    if donem or tarih:
        s.append("  zaman: %s%s. Pencereler PENCERE SEÇENEKLERİ'nden seçilir (son N gün / son N ay)."
                 % (("dönem kolonu " + ", ".join(donem)) if donem else "dönem kolonu seçilmedi", ("; tarih kolonları " + ", ".join(tarih[:20])) if tarih else ""))
    else:
        s.append("  zaman: tarih ya da dönem kolonu YOK (pencereli değişken üretilemez).")
    if tarih:
        ref, onceki = referans_bul(iliski, tarih, [k for k in tarih if (kol[k].get("takvim") or {}).get("saatli")])
        if ref:
            s.append("  REFERANS TARİHİ: %s (kod buldu: %s her satırda bu tarihten önce ya da aynı gün). Tablo kimlik başına özetlenirken "
                     "YALNIZ referans tarihinden önceki satırlar sayılır ve pencereler bu tarihten GERİYE sayılır. İki tarihin gün farkı "
                     "(%s - %s) üretilebilir: En yeni ve en eski işlemin referans tarihinden kaç gün önce olduğu. Değişken fikirlerinde en "
                     "az bir kayıt son_gun ölçüsü olsun." % (ref, ", ".join(onceki), ref, onceki[0]))
        else:
            s.append("  REFERANS TARİHİ: kolonlarda bulunamadı. Pencereler tablodaki en son günün ertesinden geriye sayılır (her kimlik için "
                     "aynı tarih); en yeni ve en eski işlemin o tarihten kaç gün önce olduğu üretilebilir.")
    if sayi:
        s.append("  sayı kolonları (%s): her biri için %s." % (", ".join(sayi[:40]), ", ".join(
            adim_donusum.ISLEV_ADI[a].lower() for a in ("toplam", "ortalama", "enk", "enb", "dolu", "tekil")) + ", " + ", ".join(
            degisken_uretim.YENI_ISLEVLER[a][1] for a in degisken_uretim.KOLONLU_YENI if a not in degisken_uretim.MT_ISLEVLER and a not in degisken_uretim.VR_ISLEVLER)))
    if kodlar:
        s.append("  sayı tipinde kod kolonları (%s): TOPLANMAZ, ortalaması alınmaz; farklı değer sayısı ve en çok görülen değer üretilebilir." % ", ".join(kodlar[:40]))
    if kat:
        s.append("  değer kırılımı yapılabilecek kolonlar (farklı değer sayısıyla): %s. Bir kolonun HER DEĞERİ için ayrı satır sayısı ve sayı "
                 "kolonlarının ayrı toplamı / ortalaması üretilebilir; kolonun farklı değer sayısı da ölçülür." % ", ".join("%s (%s)" % (k, _binlik(n)) for k, n in kat[:40]))
    s.append("  her kimlik için ayrıca: satır sayısı, %s." % ", ".join(degisken_uretim.YENI_ISLEVLER[a][1] for a in ("gun", "ay", "son", "ilk")))
    s.append("  çok değerli kod / ad kolonları (ürün, marka, işyeri, banka gibi) için ayrıca: %s. Bir kolon «ana kırılım» seçilirse her değerinde bütün "
             "ölçüler hesaplanır ve iki değerinde de görülen farklı değer sayısı üretilebilir (ör. hem sepete atılan hem satın alınan ürün)."
             % ", ".join(degisken_uretim.YENI_ISLEVLER[a][1] for a in degisken_uretim.VR_ISLEVLER if a != "vr_ortak"))
    s.append("  serbest metin (açıklama) kolonları için ayrıca: %s. Metnin kendisi baz tabloya yazılmaz." % ", ".join(v[1] for v in degisken_uretim.MT_ISLEVLER.values()))
    s.append("  süzgeç boyutları (birbiriyle çarpılabilir): iki kolonun aynı olması (ör. işlemin yönü), kolonun belirli değerleri, metin kolonunda "
             "belirli sözcükler, işlemin saat dilimi (gece, sabah, öğle, akşam), hafta sonu.")
    s.append("  ÜRETİLMEYEN: oran, pay, fark, günlük ortalama gibi TÜREV değişkenler baz tabloda üretilmez; baz tablo ham toplamaları taşır, "
             "türevleri model akışı onlardan üretir. Oran fikrini, hangi iki ham toplamadan çıkacağını söyleyerek yaz.")
    seg = [k for k in r["segment"]["kolonlar"] if k in kolonlar]
    kir = [k for k in (r.get("kirilim") or {}).get("kolonlar") or [] if k in kolonlar]
    hedef = [k for k in r["hedef"]["kolonlar"] if k in kolonlar]
    if seg or kir or hedef:
        s.append("  kullanıcının seçtikleri: %s." % "; ".join(x for x in ((("hedef kolonu " + ", ".join(hedef)) if hedef else ""),
                                                                           (("kırılım kolonları " + ", ".join(kir)) if kir else ""),
                                                                           (("segment kolonları " + ", ".join(seg)) if seg else "")) if x))
    if kir:
        s.append("  KIRILIM KOLONLARI İÇİN: her değeri ayrı bir dilimdir. Ölçüler (satır sayısı, sayı kolonlarının toplamı / ortalaması) "
                 "hem KIRILIMSIZ (bütün satırlar) hem HER DEĞER için ayrı, pencerelerle ve öteki süzgeçlerle (hafta sonu, saat dilimi) "
                 "çarpılarak üretilebilir. Kolonun kendisi baz tabloda kalmaz. KIRILIMLAR'da İÇ İÇE ya da BİREBİR yazan iki kolonu ayrı ayrı "
                 "çarpma: ayrımı alt kırılım kolonuyla kur. Satırı çok az olan değere ayrı dilim önerme.")
    if seg:
        s.append("  SEGMENT KOLONLARI İÇİN: bir kimlikte tek değer taşır, baz tabloya AYNEN taşınır. Segment değerleri için ayrı değişken ÖNERME.")
    return s


# ---------------------------------------------------------------------------
# HUKUM DENETIMI: yorumun cumleleri kolon ozetinin hukumleriyle CELISIYOR MU. Dil modeli «BASVURU_NO benzersizdir» yazmis
# ama ozet «TEKRAR EDIYOR» diyorsa o cumle yanlistir. Yalniz ACIK iddialar aranir (olumsuzlanmis ya da «olabilir» diye
# yumusatilmis cumle iddia sayilmaz): yanlis alarm, yorumun gereksiz yere yenilenmesi demektir.
# ---------------------------------------------------------------------------
_IDDIA = (
    ("benzersiz", re.compile(r"benzersiz|her sat[ıi]rda farkl[ıi]|e[şs]siz|\btekil\b|\bunique\b"),
     re.compile(r"de[ğg]il|tekrar|birden (çok|fazla)|olmayabilir|olup olmad|tekil (de[ğg]er )?say[ıi]s|farkl[ıi] de[ğg]er say[ıi]s|tekil kimlik (olarak )?se[çc]"),
     ("tekrar", "tek", "bos")),
    # (farkli deger sayisi kesin olmayan kolona da «her satirda farkli» denemez; «tekil ... numarasi» gibi TANIM sozu serbesttir)
    ("benzersiz", re.compile(r"benzersizdir|her sat[ıi]rda (farkl[ıi]|benzersiz)"),
     re.compile(r"de[ğg]il|olabilir|olmayabilir|olup olmad|g[öo]r[üu]n[üu]yor|farkl[ıi] de[ğg]er say[ıi]s"), ("belirsiz",)),
    ("tek değerli", re.compile(r"tek de[ğg]erli|tek bir de[ğg]er|hep ayn[ıi] de[ğg]er|\bsabit(tir| bir| de[ğg]er| kolon)?\b"),
     re.compile(r"de[ğg]il|olmayabilir|olmayan"), ("farkli", "tekrar")),
    # (kod «bos» ancak bos orani 1 ise verilir: «belirsiz» hukumlu kolon da BOS DEGILDIR)
    ("boş", re.compile(r"tamam[ıi] bo[şs]|tamamen bo[şs]|hepsi bo[şs]|t[üu]m[üu] bo[şs]|hi[çc] dolu|(t[üu]m|b[üu]t[üu]n|her) sat[ıi]r(lar)?(da|[ıi])? ?bo[şs]"),
     re.compile(r"de[ğg]il"), ("farkli", "tekrar", "tek", "belirsiz")),
)
COK_NEDEN = "kolon özetinde birden çok farklı değer var"


def _kucuk(metin):
    return str(metin).replace(u"İ", "i").replace("I", u"ı").lower()


def _cumle_celiskisi(cumle, kolonlar, hukum, cok=()):
    """Cumlenin celistigi (kolon, iddia, hukum kodu) listesi. kolonlar: cumlenin hakkinda konustugu kolonlar.
    cok: en az iki farkli degeri oldugu kesin kolonlar (hukmu «belirsiz» olsa da «tek degerli» iddiasiyla celisir)."""
    k_ = _kucuk(cumle)
    cikti = []
    for ad, iddia, degil, celisen in _IDDIA:
        if not iddia.search(k_) or degil.search(k_):
            continue
        cikti += [(k, ad, hukum[k]) for k in kolonlar
                  if hukum.get(k) in celisen or (ad == "tek değerli" and hukum.get(k) == "belirsiz" and k in cok)]
    return cikti


def _gecen_kolonlar(cumle, adlar):
    return [k for k in adlar if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(k), cumle)]


_DOLU = re.compile(r"tamam[ıi](nda)? dolu|tamamen dolu|hepsi dolu|t[üu]m[üu] dolu|(t[üu]m|b[üu]t[üu]n|her) sat[ıi]r(lar)?(da)? ?dolu"
                   r"|bo[şs] (de[ğg]er|sat[ıi]r|kay[ıi]t)\w* (yok|bulunm)|eksik de[ğg]er\w* (yok|bulunm)|eksiksiz")
_DOLU_DEGIL = re.compile(r"de[ğg]il|olmayabilir|dolu olan|dolu sat[ıi]r")
_COK_BOS = re.compile(r"y[üu]ksek (bo[şs]|eksik)|bo[şs](luk)? oran[ıi] y[üu]ksek|[çc]o[ğg]u(nlukla)? bo[şs]|b[üu]y[üu]k (k[ıi]sm[ıi]|b[öo]l[üu]m[üu]) bo[şs]")
COK_BOS_ESIK = 0.20             # («yüksek boşluk» ancak bos orani en az bu kadar olan kolona denebilir)


def az_boslar(ozet, kolonlar):
    """Bos orani BILINEN ve COK_BOS_ESIK'in altinda olan kolonlar: {kolon: oran}. «yüksek boşluk» iddiasi bunlarla celisir."""
    kol = (ozet or {}).get("kolon") or {}
    return dict((ad, float(kol[ad].get("bos") or 0.0)) for ad in kolonlar
                if isinstance(kol.get(ad), dict) and not kol[ad].get("bekliyor") and kol[ad].get("bos") is not None
                and float(kol[ad].get("bos") or 0.0) < COK_BOS_ESIK)


BOS_ESIK = 0.001                # (bos orani en az bu kadarsa kolon «tamamı dolu» DEGILDIR: binde bir)


def bos_oranlari(ozet, kolonlar):
    """Kolon ozetinden, bos orani BOS_ESIK'i gecen kolonlar: {kolon: oran} («tamamı dolu» iddiasi bunlarla celisir)."""
    kol = (ozet or {}).get("kolon") or {}
    cikti = {}
    for ad in kolonlar:
        k = kol.get(ad)
        if isinstance(k, dict) and not k.get("bekliyor") and k.get("bos") is not None and BOS_ESIK <= float(k.get("bos") or 0.0) < 1.0:
            cikti[ad] = float(k["bos"])
    return cikti


def hukum_suz(yorum, hukum, cok=(), bos=None, az_bos=None):
    """Yorumdan, kolon ozetinin hukumleriyle CELISEN cumleleri atar. hukum: {kolon: kod}. cok: bkz. _cumle_celiskisi.
    bos: {kolon: bos orani} (bos_oranlari): bu kolonlar icin «tamamı dolu», «boş değer yok» diyen cumle de atilir.
    Doner: (temiz yorum, [«KOLON: benzersiz denmiş, özet TEKRAR EDİYOR diyor» ...])."""
    adlar = sorted(hukum, key=len, reverse=True)
    nedenler = []
    bos = bos or {}

    def suz(metin, ek_kolon=None):
        kalan = []
        for c in _CUMLE.split(str(metin or "")):
            if not c.strip():
                continue
            kolonlar = _gecen_kolonlar(c, adlar)
            if ek_kolon and ek_kolon in hukum and ek_kolon not in kolonlar and not kolonlar:
                kolonlar = [ek_kolon]           # kolon yorumunda baska kolon anilmayan cumle o kolon hakkindadir
            celiski = _cumle_celiskisi(c, kolonlar, hukum, cok)
            k_ = _kucuk(c)
            dolu = [k for k in kolonlar if k in bos] if bos and _DOLU.search(k_) and not _DOLU_DEGIL.search(k_) else []
            az = [k for k in kolonlar if k in az_bos] if az_bos and _COK_BOS.search(k_) else []
            if az:                  # («yüksek boşluk» denmis, kolonun bos orani dusuk)
                for k in az:
                    n = "%s: «yüksek boşluk» denmiş, kolon özetinde boş oranı yüzde %s" % (k, _yuzde(az_bos[k]))
                    if n not in nedenler:
                        nedenler.append(n)
            elif dolu:
                for k in dolu:
                    n = "%s: «tamamı dolu» denmiş, kolon özetinde boş oranı yüzde %s" % (k, _yuzde(bos[k]))
                    if n not in nedenler:
                        nedenler.append(n)
            elif celiski:
                for k, iddia, kod in celiski:
                    n = ("%s: «%s» denmiş, %s" % (k, iddia, COK_NEDEN)) if kod == "belirsiz" and iddia == "tek değerli" \
                        else "%s: «%s» denmiş, kolon özeti «%s» diyor" % (k, iddia, HUKUMLER[kod])
                    if n not in nedenler:
                        nedenler.append(n)
            else:
                kalan.append(c.strip())
        return _hukum_duz(" ".join(kalan))
    temiz = dict(yorum)
    temiz["ozet"] = suz(yorum.get("ozet"))
    temiz["kolonlar"] = [x for x in ({"ad": o.get("ad"), "yorum": suz(o.get("yorum"), o.get("ad"))} for o in yorum.get("kolonlar") or []) if x["yorum"]]
    for anahtar, _b in BOLUMLER:
        if isinstance(yorum.get(anahtar), list):
            temiz[anahtar] = [m for m in (suz(x) for x in yorum[anahtar]) if m]
    return temiz, nedenler


# ---------------------------------------------------------------------------
# KANIT DENETIMI: yorumun cumleleri KOLONLAR ARASI BULGULAR'a dayaniyor mu. Dil modeli iki kolon icin «birebir eşleşir»,
# «kopyasıdır», «belirler», «türetilmiştir» yazmis ama o cift bulgularda o turde yoksa cumle TAHMINDIR: atilir. Kolonun
# gereksiz olduguna dair hukum (karar kullanicinindir) ve girdide gecmeyen alt cizgili ad (uydurma degisken adi) da atilir.
# Yalniz ACIK iddia aranir: olumsuzlanmis, kosullu («eşitse») ya da soru («olup olmadığı») cumle iddia sayilmaz.
# ---------------------------------------------------------------------------
_TAM = "ayni_tam"               # «ayni» bulgusu, bakilan satirlarin hepsinde (kopya)
_ILISKI_SOZ = (                 # (iddia adi, desen, iddiayi tasiyabilen bulgu turleri)
    ("birebir", re.compile(r"birebir|bire bir|bire-bir|e[şs]le[şs](ir|iyor|mekte|ti[ğg]i|en|me\b|mesi|ti\b)"), ("birebir", _TAM)),
    ("kopya", re.compile(r"kopya|[öo]zde[şs]|t[ıi]pat[ıi]p|ayn[ıi]s[ıi]"), (_TAM,)),
    ("aynı", re.compile(r"ayn[ıi] de[ğg]er|ayn[ıi] bilgi|ayn[ıi]d[ıi]r|e[şs]ittir|[ae] e[şs]it\b|tekrar[ıi]d[ıi]r"), ("ayni", "ikisinden_biri", "tarihten", _TAM)),
    ("belirler", re.compile(r"belirl(er|iyor|emekte)|taraf[ıi]ndan belirlen|ba[ğg][ıi]ml[ıi]d[ıi]r"), ("belirler", "birebir", _TAM)),
    ("türetilmiş", re.compile(r"t[üu]re(mi[şs]|tilmi[şs]|tilir\b|tiliyor|tildi|di[ğg]i|yen\b)|hesaplanm[ıi][şs]|elde edilmi[şs]|olu[şs]turulmu[şs]"),
     ("tarihten", "tarihle_basliyor", "toplam", "icerir", _TAM)),
    ("toplam", re.compile(r"toplam[ıi]d[ıi]r|toplam[ıi]na e[şs]it|fark[ıi]d[ıi]r|fark[ıi]na e[şs]it"), ("toplam",)),
)
_ILISKI_DEGIL = re.compile(r"de[ğg]il|bulunmad[ıi]|yok(tur)?\b|olup olmad|\bise\b|e[şs]itse|ayn[ıi]ysa|ayn[ıi] m[ıi]|kar[şs][ıi]la[şs]t[ıi]r")
_YUMUSAK = re.compile(r"olabilir|kesin de[ğg]il|az sat[ıi]r|do[ğg]rulan|olas[ıi]|g[öo]r[üu]n[üu]yor")
_TAMAMI = re.compile(r"tablonun tamam[ıi]nda|t[üu]m tabloda|b[üu]t[üu]n tabloda|(t[üu]m|b[üu]t[üu]n|her) sat[ıi]r(lar)?da|her zaman|daima|istisnas[ıi]z")
_GEREKSIZ = re.compile(r"gereksiz|i[şs]e yaramaz|yarars[ıi]z|faydas[ıi]z|bilgi ta[şs][ıi]m(az|[ıi]yor)|katk[ıi] sa[ğg]lam(az|[ıi]yor)"
                       r"|de[ğg]er katm(az|[ıi]yor)|at[ıi]labilir|at[ıi]lmal[ıi]|[çc][ıi]kar[ıi]lmal[ıi]|elenebilir|elenmeli|d[üu][şs][üu]r[üu]lebilir"
                       r"|d[üu][şs][üu]r[üu]lmeli|kald[ıi]r[ıi]labilir|kald[ıi]r[ıi]lmal[ıi]")
_KULLANIM = re.compile(r"kullan[ıi]lamaz|kullan[ıi]lmamal[ıi]|kullan[ıi]lmaz\b")
_GEREKSIZ_DEGIL = re.compile(r"(gereksiz|yarars[ıi]z|faydas[ıi]z) de[ğg]il")
_ALT_CIZGILI = re.compile(r"(?<![^\W_])[^\W_]+(?:_[^\W_]+)+(?![^\W_])", re.U)


# KISMEN DOGRU ILISKI: «aynı değerleri taşır» denmis ama satirlarin bir kisminda tutmuyor. Cumle bunu kendisi soyluyorsa kalir.
_KISMI = re.compile(r"k[ıi]sm[ıi]|[çc]o[ğg]u|baz[ıi]|y[üu]zde|%|genellikle|genelde|uymayan|hari[çc]|neredeyse|b[üu]y[üu]k oranda|d[ıi][şs][ıi]nda")
_SIRA_DEGIL = re.compile(r"de[ğg]il|yok(tur)?\b|\w+m[ae]z\b|\w+m[ae]mal[ıi]|m[ıiuü]yor|olmad[ıi]|hata|kontrol|varsa|sorun|incele|[şs][üu]phe|tutars[ıi]z")
_AYRILMA = r"(?:['’`]?n?[dt][ae]n|\s+\w+(?:[ıiuü]n?[dt][ae]n))\b"            # («X'den», «X tarihinden», «X kolonundan»)


def _sira_tersi(cumle, siralar, adlar, ek_kolon=None):
    """Cumle iki tarihin sirasini TERS yaziyorsa (once olan kolon, sonra olan kolon); degilse None. siralar: [(once, sonra)],
    KOLONLAR ARASI BULGULAR'in «iki tarih» bulgulari (once <= sonra). ek_kolon: kolon yorumunda yorumun kolonu (adi cumlede
    gecmese de cumlenin oznesidir)."""
    gecen_c = _gecen_kolonlar(cumle, adlar)
    for parca in re.split(r";", cumle):
        gecen, metin = _gecen_kolonlar(parca, adlar), parca
        for i, k in enumerate(gecen):           # (uzun ad once: kolon adlari simgeyle degisir, ekleri kalir)
            metin = re.sub(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(k), "@%d@" % i, metin)
        k_ = _kucuk(metin)
        if _SIRA_DEGIL.search(k_):
            continue
        baska = re.match(r"\s*@(\d+)@(?:\s+(?:kolonu|tarihi|alan[ıi]))?\s*,", k_)          # («Z, ...»: ozne baska kolon)

        def ozne(k):
            if k in gecen:
                return bool(re.search(r"@%d@(?!%s)" % (gecen.index(k), _AYRILMA), k_))
            return k == ek_kolon and not baska

        def yonlu(k, soz):                      # «k'den sonra» / «k tarihinden önce»
            return k in gecen and bool(re.search(r"@%d@%s\s+(?:her zaman\s+|hep\s+|daha\s+)?%s(?:d[ıi]r)?\b" % (gecen.index(k), _AYRILMA, soz), k_))

        def yalin(k, soz):                      # «k her zaman önce gelir» (karsilastirilan kolon yazilmamis)
            fiil = r"\b%s\s+(?:gel|ger[çc]ekle[şs]|ol[uarm]|yap[ıi]l)" % soz
            if k in gecen:
                return bool(re.search(r"@%d@(?!%s)[^@]*%s" % (gecen.index(k), _AYRILMA, fiil), k_))
            return k == ek_kolon and not gecen and bool(re.search(fiil, k_))
        for once, sonra in siralar:
            if (yonlu(sonra, "sonra") and ozne(once)) or (yonlu(once, "[öo]nce") and ozne(sonra)):
                return once, sonra
            digerleri = set(gecen_c) | ({ek_kolon} if ek_kolon else set())
            if once in digerleri and yalin(sonra, "[öo]nce") and not any((sonra, x) in siralar for x in digerleri):
                return once, sonra
            if sonra in digerleri and yalin(once, "sonra") and not any((x, once) in siralar for x in digerleri):
                return once, sonra
    return None


def _ad_sade(ad):
    """Ad karsilastirmasi icin: buyuk / kucuk harf ve Turkce i farki gozetilmez (ISLEM_NO = islem_no)."""
    return str(ad).replace(u"İ", "i").replace("I", "i").replace(u"ı", "i").lower()


def _alt_cizgili(metin):
    """Metindeki alt cizgili adlar (kolon adi bicimi), sadelestirilmis."""
    return set(_ad_sade(x) for x in _ALT_CIZGILI.findall(str(metin or "")))


def kanit_suz(yorum, kolonlar, iliski, hukum, hassas=(), girdi="", kurallar="abd"):
    """Yorumdan DAYANAKSIZ cumleleri atar. Doner: (temiz yorum, [neden ...]). kurallar: uygulanacak denetimler.
      a) ILISKI: cumle iki kolon arasinda iliski iddia ediyor (birebir, ayni, kopya, belirler, turetilmis, toplam) ama o
         kolon cifti KOLONLAR ARASI BULGULAR'da o turde yok; bulgu «az satir» (zayif) iken kesin yazilmis; ya da dayanak
         tablonun tamami degilken iliski «tablonun tamaminda / her satirda» diye yazilmis.
         «Aynı değerleri taşır» denmis ama iki kolon satirlarin bir kisminda farkliysa (cumle bunu soylemiyorsa) atilir;
         iki tarihin sirasini bulgunun TERSINE yazan cumle de atilir (_sira_tersi).
      b) HUKUM: kolon icin «gereksiz, ise yaramaz, atilabilir, kullanilamaz» denmis. Yalniz kolon ozetinde TEK DEGERLI /
         TAMAMI BOS olan ya da bir bulguda baska kolonla HEPSINDE ayni cikan (kopya) kolon icin soylenebilir; «kullanilamaz
         / kullanilmamali» kisisel veri kolonlari (hassas) icin de.
      d) AD: girdide (kolon adlari, tablo adi, aciklamalar) GECMEYEN alt cizgili ad (dil modelinin uydurdugu degisken adi).
    (c: kolon ozetiyle celisen «sabit / bos» iddiasi hukum_suz'dedir.)
    iliski: kolon_iliski kaydi (bulgular yapili). hukum: {kolon: kod}. Kolon yorumunda cumle o kolon hakkindadir."""
    from fe_agent import kolon_iliski
    adlar = sorted((str(k) for k in kolonlar), key=len, reverse=True)
    bulgular = [b for b in ((iliski or {}).get("bulgular") or []) if isinstance(b, dict)]
    tamami = (iliski or {}).get("yontem") == "tamami"
    tur = lambda b: {b.get("tur"), _TAM} if b.get("tur") == "ayni" and b.get("uyan") == b.get("bakilan") else {b.get("tur")}  # noqa: E731
    kopya = set(k for b in bulgular if _TAM in tur(b) and not b.get("zayif") for k in b["kolonlar"])
    karar_izinli = set(k for k, kod in hukum.items() if kod in ("tek", "bos")) | kopya
    bilinen = _alt_cizgili(girdi) | set(_ad_sade(k) for k in adlar)
    siralar, sira_tam = [], set()
    for b in bulgular:
        if b.get("tur") == "tarih_sirasi" and len(b.get("kolonlar") or []) == 2 and not b.get("zayif"):
            siralar.append(tuple(b["kolonlar"]))
            x = kolon_iliski.tam_sayimi(b, iliski)
            if (x["uyan"] == x["bakilan"]) if x.get("durum") == "sayildi" else b.get("uyan") == b.get("bakilan"):
                sira_tam.add(tuple(b["kolonlar"]))
    nedenler = []

    def neden(metin):
        if metin not in nedenler:
            nedenler.append(metin)
        return False

    def gecerli(c, ek_kolon):
        k_ = _kucuk(c)
        kol = _gecen_kolonlar(c, adlar)
        if ek_kolon and ek_kolon not in kol:
            kol = kol + [ek_kolon]
        # d) uydurma ad
        yabanci = sorted(x for x in _alt_cizgili(c) if x not in bilinen) if "d" in kurallar else []
        if yabanci:
            return neden("girdide olmayan ad: %s" % ", ".join(yabanci[:4]))
        # b) kolon hakkinda karar
        karar = bool(_GEREKSIZ.search(k_)) and not _GEREKSIZ_DEGIL.search(k_)
        if "b" in kurallar and (karar or _KULLANIM.search(k_)):
            izinli = karar_izinli if karar else karar_izinli | set(hassas)      # («kullanılmamalı» kisisel veri kolonuna denebilir)
            if not any(k in izinli for k in kol):
                return neden("%s: kolonun gereksiz olduğuna hükmedilmiş" % (", ".join(kol[:3]) or "kolon adı yok"))
        # a) tarih sirasi ters yazilmis (sira her satirda tutmuyorsa «bazı satırlarda» diyen cumle kalir)
        ters = _sira_tersi(c, siralar, adlar, ek_kolon) if "a" in kurallar and siralar else None
        if ters and (ters in sira_tam or not _KISMI.search(k_)):
            return neden("%s, %s tarihinden sonra değildir: Önce ya da aynı gündür (tarih sırası ters yazılmış)" % ters)
        # a) iliski iddiasi
        iddia = [(ad, kabul) for ad, desen, kabul in _ILISKI_SOZ if desen.search(k_)] if "a" in kurallar else []
        if iddia and len(kol) >= 2 and not _ILISKI_DEGIL.search(k_):
            kabul = set(t for _ad, liste in iddia for t in liste)
            destek = [b for b in bulgular if len(set(b.get("kolonlar") or []) & set(kol)) >= 2 and tur(b) & kabul]
            ad = "%s: «%s» denmiş" % (", ".join(kol[:3]), iddia[0][0])
            if not destek:
                return neden(ad + ", KOLONLAR ARASI BULGULAR'da bu ilişki yok")
            # KARISIK CUMLE («birebir eşleşir ve ... belirler»): her iddia AYRI denetlenir. Bulgu yalniz «belirler» diyorsa
            # «birebir» sozu dayanaksizdir (birebir: iki yonde de belirler). «eşleşir» tek basina baska anlamda da kullanilir:
            # yalniz acikca «birebir» yazilmissa aranir.
            if len(iddia) > 1 and re.search(r"bire[ -]?bir", k_):
                if not any(tur(b) & set(_l) for b in destek for i_, _l in iddia if i_ == "birebir"):
                    return neden("%s: «birebir» denmiş, bulgu yalnız tek yönlü (biri ötekini belirliyor)" % ", ".join(kol[:3]))
            # «aynı değer»: iki kolonun «aynı» bulgusu varsa ve satirlarin bir kisminda tutmuyorsa kesin yazilamaz. (Ayni cifti
            # baska turde bir bulgu, or. «belirler», desteklese de deger ayniligi soylenmis sayilmaz.)
            if any(i_ == "aynı" for i_, _l in iddia) and not _KISMI.search(k_):
                ayni = [b for b in destek if tur(b) & {"ayni", "ikisinden_biri", "tarihten"}]
                sayi = [(b, kolon_iliski.tam_sayimi(b, iliski)) for b in ayni if b.get("tur") == "ayni"]
                sayi = [(b, x if x.get("durum") == "sayildi" else b) for b, x in sayi]
                if sayi and len(sayi) == len(ayni) and all(x["uyan"] < x["bakilan"] for _b, x in sayi):
                    return neden("%s: Aynı değer satırların yalnız bir kısmında (%s satırın %s satırında). Cümlede «bir kısmında» ya da «çoğunda» denmeli"
                                 % (" ve ".join(sayi[0][0]["kolonlar"]), _binlik(sayi[0][1]["bakilan"]), _binlik(sayi[0][1]["uyan"])))
            if all(b.get("zayif") for b in destek) and not _YUMUSAK.search(k_):
                return neden(ad + ", bulgu az satıra dayanıyor (kesin yazılamaz)")
            sayim = [kolon_iliski.tam_sayimi(b, iliski) for b in destek]
            hepsi_sayildi = all(x["durum"] == "sayildi" for x in sayim)
            if not tamami and not hepsi_sayildi and _TAMAMI.search(k_):
                return neden(ad + ", ilişki tablonun tamamı için söylenmiş (tablonun tamamında sayılmadı)")
            # (tablonun tamaminda sayildi ve UYMAYAN satir var: «her satırda / her zaman / kopya» yazilamaz)
            if hepsi_sayildi and all(x["uyan"] < x["bakilan"] for x in sayim) and (_TAMAMI.search(k_) or any(i_ == "kopya" for i_, _l in iddia)):
                return neden(ad + ", tablonun tamamında uymayan satır var (kesin yazılamaz)")
        return True

    def suz(metin, ek_kolon=None):
        return " ".join(c.strip() for c in _CUMLE.split(str(metin or "")) if c.strip() and gecerli(c, ek_kolon))
    temiz = dict(yorum)
    temiz["ozet"] = suz(yorum.get("ozet"))
    temiz["kolonlar"] = [x for x in ({"ad": o.get("ad"), "yorum": suz(o.get("yorum"), o.get("ad"))} for o in yorum.get("kolonlar") or []) if x["yorum"]]
    for anahtar, _b in BOLUMLER:
        if isinstance(yorum.get(anahtar), list):
            temiz[anahtar] = [m for m in (suz(x) for x in yorum[anahtar]) if m]
    return temiz, nedenler


def govde(ad, bulgu, aciklama="", aciklama_onay=False, kolon_aciklama=None, iliski=None, ozet_satirlar=None, genel=None, kullanici=None,
          kirilim=None, islemler=None):
    """Dil modeline giden veri metni: tablonun TAMAMINDAN kolon ozeti (analizin kaynagi) + gorulen satirlardan ornek degerler
    (yalniz anlam icin) + tablo aciklamasi + kolon aciklamalari + kolonlar arasi bulgular ve dayanagi + kullanicinin kendi
    yorumlari ve duzeltmeleri (kullanici: kullanici_bilgisi; kesin bilgi). Onceki yorumun METNI verilmez."""
    from fe_agent import baz_oneri, kolon_iliski
    s = ["TABLO: %s" % ad, "GENEL:"] + ["  " + x for x in list(genel or []) + list(bulgu["genel"])]
    s += list(ozet_satirlar or ["KOLON ÖZETİ: YOK. Benzersizlik ve tek değer hükmü verme."])
    if aciklama:
        s.append("TABLO AÇIKLAMASI (%s): %s" % ("kullanıcı ONAYLADI: kesin bilgi" if aciklama_onay else "henüz onaylanmadı", str(aciklama)[:ACIKLAMA_BUTCE]))
    else:
        s.append("TABLO AÇIKLAMASI: YOK. Kolon özetinden ve örnek değerlerden yorumla.")
    if kullanici:
        s.append("KULLANICININ YORUMLARI VE DÜZELTMELERİ (KESİN BİLGİ: yorumunu bunlara göre kur, bunlarla çelişen hiçbir şey yazma):")
        s += ["  - " + x for x in kullanici]
    s.append("ÖRNEK DEĞERLER (%s; YALNIZ kolonun ne tuttuğunu anlamak için. Buradan sayı, oran, doluluk, farklı değer "
             "sayısı ve kolonlar arası İLİŞKİ ÇIKARMA):" % (bulgu.get("soz") or "tablonun ilk %s satırından" % _binlik(bulgu["satir"])))
    s += ["  " + x for x in bulgu["kolonlar"]]
    ka = [(k, v) for k, v in (kolon_aciklama or {}).items() if v]
    if ka:
        s.append("KOLON AÇIKLAMALARI (03; kullanıcının ya da sözlüğün verdiği):")
        s += ["  - %s: %s" % (k, str(v)[:300]) for k, v in ka[:KOLON_EN_COK]]
    if iliski:
        dayanak, soz = kolon_iliski.dayanak_metni(iliski)
        s.append("KOLONLAR ARASI BULGULAR (Python ile hesaplandı. ADAYLARIN BULUNDUĞU SATIRLAR: %s. Bulgunun sonunda «TABLONUN TAMAMINDA SAYILDI» "
                 "yazıyorsa ilişkiyi O sayılarla ve «tablonun tamamında» diyerek yaz; yazmıyorsa «%s» de):" % (dayanak, soz))
        s += ["  - " + b["metin"] + kolon_iliski.tam_metni(b, iliski) for b in iliski.get("bulgular") or []] or ["  (bu satırlarda belirgin bir ilişki bulunmadı: ilişki YAZMA)"]
    else:
        s.append("KOLONLAR ARASI BULGULAR: YOK (hesaplanamadı). Kolonlar arası ilişki YAZMA.")
    # (kirilim: kirilim_satirlari; islemler: islem_satirlari. Ikisi de kodun hesapladigi / bildigi)
    s += list(kirilim or ["KIRILIMLAR: HESAPLANMADI. Segment, hedef ya da dönem değerlerine göre adet, oran, toplam YAZMA."])
    s += list(islemler or [])
    s.append("PENCERE SEÇENEKLERİ (platformda tanımlı; değişken önerirken yalnız bunları kullan): %s gün; %s ay."
             % (", ".join(str(x) for x in baz_oneri.GUN_SECENEK), ", ".join(str(x) for x in baz_oneri.AY_SECENEK)))
    return "\n".join(s)


def genel_bilgi(t, ozet):
    """Tablonun TAMAMINA dair genel satirlar (kodun bildikleri): satir sayisi ve kopya satir durumu. Tam kopya satir tablonun
    tamaminda SAYILMAZ (butun kolonlara gore gruplama; cok buyuk tabloda pahali): yalniz tablo yazilirken «teki kalsin»
    secildiyse kopya olmadigi bilinir; aksi halde dil modeline kopya hakkinda hukum vermemesi soylenir."""
    d = ozet_dayanagi(ozet)
    s = ["Tablonun satır sayısı (%s): %s." % ("tablonun tamamı" if d["tam"] else "kolon özetinin okuduğu ilk satırlar", _binlik(d["satir"]))]
    sk = t.get("sade_kaynak") if isinstance(t.get("sade_kaynak"), dict) else {}
    if sk.get("tekrar"):
        s.append("Bu tablo yazılırken bütün kolonları aynı olan satırların teki bırakıldı: tablonun tamamında tam kopya satır YOK.")
    else:
        s.append("Bütün kolonları aynı olan (tam kopya) satırlar tablonun tamamında SAYILMADI: kopya satır olduğu ya da olmadığı hakkında hüküm verme.")
    return s


def alinan_satirlari(alinan, kolonlar, hedef=None):
    """BASKA TABLODAN ALINAN KOLONLAR (ks.alinan_kolonlar) icin GENEL'e eklenen satirlar: bu kolonlar SATIR duzeyinde degil
    eslesme kolonu duzeyinde bilgidir (ayni eslesme degerini tasiyan butun satirlarda ayni). Zayif model bunu veriden
    cikaramaz ve «hedefi 1 olan islemler» diye yazar; kod kesin bildigi icin acikca soyler. Eslesme kolonu ya da alinan
    kolon bu tabloda yoksa (elenmis) o satir yazilmaz. hedef: hedef rolundeki kolon (alinanlar arasindaysa ayrica uyarilir)."""
    var, s = set(kolonlar), []
    for a in alinan or []:
        anahtar = [k for k in a.get("anahtar") or [] if k in var]
        alan = [k for k in a.get("kolonlar") or [] if k in var]
        if not alan or len(anahtar) != len(a.get("anahtar") or []):
            continue
        an = " + ".join(anahtar)
        s.append("BAŞKA TABLODAN ALINAN KOLONLAR: %s. Bunlar %s tablosundan %s ile eşleştirilerek alındı (kod biliyor: kesin). SATIR düzeyinde "
                 "DEĞİL, %s düzeyinde bilgidir: aynı %s değerini taşıyan bütün satırlarda aynı değeri taşırlar. Bu kolonlar için «şu değerdeki "
                 "satırlar / işlemler» DEME; «%s değeri şöyle olanlar» de. Bu kolonların KOLON ÖZETİ ve KIRILIMLAR'daki payları SATIRLARIN "
                 "payıdır, farklı %s değerlerinin payı DEĞİLDİR (çok satırı olan %s daha çok sayılır)."
                 % (", ".join(alan), a.get("tablo") or "öteki tablo", an, an, an, an, an, an))
        if hedef and hedef in alan:
            s.append("HEDEF KOLONU (%s) da %s düzeyindedir: satırın (işlemin) değil %s değerinin sonucudur. «Hedefi şu olan işlemler» diye "
                     "yazma; hedef oranını satır oranı olarak verildiğini söyleyerek kullan." % (hedef, an, an))
    return s


# KOLON YORUMUNDA DEGER DOKUMU: zayif model kolonun NE oldugunu yazmak yerine ekrandaki «Değerler» sutununun sayilarini
# (paylar, satir sayilari, ortalama / medyan) cumleye doker. O cumleler ekrana cikmaz: sayilari kod zaten yaninda gosterir.
# TEK bir sayi (or. «çoğu satırda boş (yüzde 81)») ve kod degerlerinin anlami («1 gelen, 2 giden») dokum DEGILDIR.
_OLCU_SAYI = re.compile(r"%\s*\d|y[üu]zde\s+\d|\d[\d.,]*\s*%|\d[\d.,]*\s+(?:sat[ıi]r|kay[ıi]t|kez|adet|farkl[ıi] de[ğg]er)")
_ISTATISTIK = re.compile(r"(?:ortalama|medyan|ortanca|standart sapma|en k[üu][çc][üu]k|en b[üu]y[üu]k|en d[üu][şs][üu]k|en y[üu]ksek|minimum|maksimum)"
                         r"[^\W\d]*\s+(?:de[ğg]er[^\W\d]*\s+)?-?\d")       # (istatistik adi + HEMEN ardindan sayi)


def dokum_mu(cumle):
    """Cumle bir DEGER DOKUMU mu: iki ya da daha cok pay / satir sayisi, ya da sayisiyla yazilmis iki istatistik («ortalama
    X, medyan Y»), ya da birer tane ikisinden. Sayisiz nitelik («ortalaması medyanından yüksek») dokum degildir."""
    k = _kucuk(cumle)
    n, ist = len(_OLCU_SAYI.findall(k)), len(_ISTATISTIK.findall(k))
    return n >= 2 or ist >= 2 or (n >= 1 and ist >= 1)


def dokum_suz(yorum, kati=True):
    """KOLON YORUMLARINDAN deger dokumu cumlelerini atar (yerinde). kati=True: geriye cumle kalmayan kolon yorumu SILINIR
    (o kolon «eksik» olur ve yalniz anlami icin yeniden sorulur). kati=False: geriye cumle kalmiyorsa yorum OLDUGU GIBI
    kalir (hic yorum olmamasindan iyidir). Doner: dokumu atilan kolonlar."""
    atilan, kalan_liste = [], []
    for o in yorum.get("kolonlar") or []:
        cumleler = [c.strip() for c in _CUMLE.split(str(o.get("yorum") or "")) if c.strip()]
        temiz = [c for c in cumleler if not dokum_mu(c)]
        if len(temiz) < len(cumleler) and (temiz or kati):
            atilan.append(o.get("ad"))
            o = dict(o, yorum=" ".join(temiz))
        if o.get("yorum"):
            kalan_liste.append(o)
    yorum["kolonlar"] = kalan_liste
    return atilan


def gecerli_yorum(kayit):
    """Yorum kaydinin KULLANICININ DUZELTMELERI islenmis hali ({"ozet", "kolonlar", bolumler}). Duzeltmeler kayit["elle"]
    icindedir (bkz. duzenle): duzeltilen metin kullanicininkiyle degisir, cikarilan madde (bos metin) listeden duser. Dil
    modelinin yazdigi asil metin kayit["yorum"]da DEGISMEDEN durur."""
    kayit = kayit if isinstance(kayit, dict) else {}
    yr = kayit.get("yorum") if isinstance(kayit.get("yorum"), dict) else {}
    elle = kayit.get("elle") if isinstance(kayit.get("elle"), dict) else {}
    ek = elle.get("kolon") if isinstance(elle.get("kolon"), dict) else {}
    cikti = {"ozet": elle["ozet"] if isinstance(elle.get("ozet"), str) else (yr.get("ozet") or ""),
             "kolonlar": [{"ad": c["ad"], "yorum": ek.get(c["ad"]) or c.get("yorum") or ""} for c in yr.get("kolonlar") or [] if isinstance(c, dict) and c.get("ad")]}
    cikti["kolonlar"] = [c for c in cikti["kolonlar"] if c["yorum"]]
    for anahtar, _b in BOLUMLER:
        eb = elle.get(anahtar) if isinstance(elle.get(anahtar), dict) else {}
        cikti[anahtar] = [m for m in (eb.get(str(i), m0) for i, m0 in enumerate(yr.get(anahtar) or [])) if m]
    return cikti


GECMIS_EN_COK = 30          # (yorumdan yoruma tasinan madde duzeltmesi / cikarma sayisi; ture basina)


def madde_gecmisi(son):
    """Kullanicinin MADDE duzeltmeleri: {"duzelen": [[bolum, yeni metin]], "cikan": [[bolum, cikarilan asil metin]]}.
    SON yorumdaki duzeltmeler (kayit["elle"]) + onceki yorumlardan TASINANLAR (kayit["gecmis"]). Yorum her yeniden
    yazildiginda maddeler degisir (sira numarasi tasinamaz); bu yuzden duzeltmeler METIN olarak tasinir: dil modeline her
    yazimda kesin bilgi olarak gider ve cikarilan madde ayni metinle yeniden yazilirsa kod atar (bkz. cikan_suz)."""
    son = son if isinstance(son, dict) else {}
    yr = son.get("yorum") if isinstance(son.get("yorum"), dict) else {}
    elle = son.get("elle") if isinstance(son.get("elle"), dict) else {}
    duz, cik = [], []
    for anahtar, _baslik in BOLUMLER:
        eb = elle.get(anahtar) if isinstance(elle.get(anahtar), dict) else {}
        for i, m0 in enumerate(yr.get(anahtar) or []):
            if str(i) in eb:
                (duz if eb[str(i)] else cik).append([anahtar, eb[str(i)] or m0])
    g = son.get("gecmis") if isinstance(son.get("gecmis"), dict) else {}
    gecerli = set(a for a, _b in BOLUMLER)
    for ad, liste in (("duzelen", duz), ("cikan", cik)):
        for o in g.get(ad) or []:
            if isinstance(o, (list, tuple)) and len(o) == 2 and o[0] in gecerli and o[1] and list(o) not in liste:
                liste.append([str(o[0]), str(o[1])])
    return {"duzelen": duz[:GECMIS_EN_COK], "cikan": cik[:GECMIS_EN_COK]}


def cikan_suz(yorum, gecmis):
    """Kullanicinin CIKARDIGI madde dil modelince AYNI metinle yeniden yazildiysa atar (yerinde). Doner: atilan sayisi."""
    sade = lambda m: re.sub(r"[\W_]+", " ", _kucuk(m)).strip()     # noqa: E731
    n = 0
    for anahtar, _baslik in BOLUMLER:
        yasak = set(sade(m) for a, m in (gecmis or {}).get("cikan") or [] if a == anahtar)
        if yasak and isinstance(yorum.get(anahtar), list):
            kalan = [m for m in yorum[anahtar] if sade(m) not in yasak]
            n += len(yorum[anahtar]) - len(kalan)
            yorum[anahtar] = kalan
    return n


def kesin_aciklama(kayit):
    """03'teki kolon aciklamasinin dil modeline KESIN diye verilecek metni. Dil modelinin yazdigi, onaylanmamis aciklama: ""."""
    if not isinstance(kayit, dict):
        return ""
    if kayit.get("kaynak") == "dil modeli" and not kayit.get("onay"):
        return ""
    return str(kayit.get("metin") or "")


def kullanici_bilgisi(t):
    """Dil modeline KESIN BILGI olarak giden, kullanicinin yazdiklari: kendi yorumlari (t["yorum_not"]), elle duzenledigi
    kolon yorumlari (t["kolon_yorum"], "elle") ve SON yorumda duzelttigi / cikardigi ozet ve maddeler. Doner: [satir]."""
    s = ["Kullanıcının yorumu: %s" % n["metin"] for n in not_alani(t)]
    ky = t.get("kolon_yorum") if isinstance(t.get("kolon_yorum"), dict) else {}
    var = set(str(k) for k in (t.get("kolonlar") or []))
    s += ["%s kolonu için kullanıcının yazdığı yorum (bu kolonun anlamı budur): %s" % (k, v["metin"])
          for k, v in ky.items() if isinstance(v, dict) and v.get("elle") and v.get("metin") and k in var]
    son = (t.get("yorumlar") or [None])[-1] or {}
    yr = son.get("yorum") if isinstance(son.get("yorum"), dict) else {}
    elle = son.get("elle") if isinstance(son.get("elle"), dict) else {}
    if isinstance(elle.get("ozet"), str) and elle["ozet"]:
        s.append("Kullanıcının düzelttiği tablo özeti: %s" % elle["ozet"])
    baslik = dict(BOLUMLER)
    g = madde_gecmisi(son)
    s += ["Kullanıcının düzelttiği madde (%s): %s" % (baslik[a], m) for a, m in g["duzelen"]]
    s += ["Kullanıcının YANLIŞ bulup çıkardığı madde (%s; bunu yeniden YAZMA): %s" % (baslik[a], m) for a, m in g["cikan"]]
    return s[:NOT_EN_COK * 3]


_SAYI = re.compile(r"\d+(?:[.,]\d+)*")
_CUMLE_BOL = re.compile(r"(?<=[.!?])\s+")
# (ad _KISALTMA DEGIL: o ad yukarida «A, B, ...» kisaltilmis liste desenidir; ayni ad burada yeniden tanimlaninca kisaltma_suz
# calismaz oluyordu)
_KISALTMA_SONU = re.compile(r"(?:^|[\s(«\"'/])(?:ör|örn|vb|vs|bkz|yak|no|dr|sn|tic|ltd|şti|md)\.$", re.I)


class _CUMLE(object):
    """Metni cumlelere boler. Kisaltmadan («ör.», «vb.», «bkz.») sonra BOLMEZ: yoksa «(ör. 12 ve 15)» ikiye ayrilir,
    sayili yarisi atilir ve yarim cumle («... (ör.») kalirdi."""

    @staticmethod
    def split(metin):
        cikti = []
        for parca in _CUMLE_BOL.split(metin):
            if cikti and _KISALTMA_SONU.search(cikti[-1]):
                cikti[-1] += " " + parca
            else:
                cikti.append(parca)
        return cikti


def sayi_kumesi(kaynak):
    """Kaynak metinde gecen sayilar (TAM sayi parcasi olarak: «37», «1370»in icinde gecti diye sayilmaz). «0» ve «1»
    her zaman serbesttir (0 / 1 degerli kolon anlatimi)."""
    return set(_SAYI.findall(kaynak or "")) | {"0", "1"}


def _dayanaksiz(metin, sayilar):
    return [x for x in _SAYI.findall(metin or "") if x not in sayilar]


def _sayi_suz(metin, kaynak):
    """Dil modelinin yazdigi ve kaynakta GECMEYEN sayiyi tasiyan cumleler atilir (sayi yalniz Python'dan gelir)."""
    return " ".join(c for c in _CUMLE.split(str(metin or "")) if c.strip() and not _dayanaksiz(c, kaynak)).strip()


def _duzelt(metin, en_uzun):
    from fe_agent import llm as llm_mod
    m = re.sub(r"\s+", " ", str(metin or "")).strip()
    m = llm_mod.grup_de(llm_mod.kural_tabanli_de(llm_mod.model_adi_gizle(m)))
    if len(m) > en_uzun:        # (sinir asildi: son TAM cumlede kesilir; kelimenin / cumlenin ortasinda birakilmaz)
        kes = m[:en_uzun]
        son = max(kes.rfind(". "), kes.rfind("! "), kes.rfind("? "))
        m = kes[:son + 1] if son >= en_uzun // 2 else kes
    return m


def temizle(ham, kolonlar, kaynak):
    """Dil modelinin cevabini dogrular ve sadelestirir. Doner: (yorum, dayanaksiz sayi listesi)."""
    ham = ham if isinstance(ham, dict) else {}
    fazla, kaynak = [], sayi_kumesi(kaynak)

    def metin(x, en_uzun=METIN_EN_UZUN):
        m = _duzelt(x, en_uzun)
        fazla.extend(_dayanaksiz(m, kaynak))
        return _sayi_suz(m, kaynak)

    def liste(x):
        cikti = []
        for oge in (x if isinstance(x, list) else [x] if isinstance(x, str) and x.strip() else [])[:MADDE_EN_COK]:
            m = metin(oge.get("metin") if isinstance(oge, dict) else oge)
            if m and m not in cikti:
                cikti.append(m)
        return cikti
    yorum = {"ozet": metin(ham.get("ozet"), OZET_EN_UZUN), "kolonlar": []}
    gecerli, gorulen = set(kolonlar), set()
    for oge in ham.get("kolonlar") if isinstance(ham.get("kolonlar"), list) else []:
        if not isinstance(oge, dict):
            continue
        ad = str(oge.get("ad") or "").strip()
        m = metin(oge.get("yorum"))
        if ad in gecerli and ad not in gorulen and m:
            gorulen.add(ad)
            yorum["kolonlar"].append({"ad": ad, "yorum": m})
    sira = dict((k, i) for i, k in enumerate(kolonlar))
    yorum["kolonlar"].sort(key=lambda x: sira[x["ad"]])
    for anahtar, _b in BOLUMLER:
        yorum[anahtar] = liste(ham.get(anahtar))
    return yorum, fazla


def bos_mu(yorum):
    return not (yorum.get("ozet") or yorum.get("kolonlar") or any(yorum.get(a) for a, _b in BOLUMLER))


# ===========================================================================
# 3) IS: okuma, bulgular, dil modeli, saklama
# ===========================================================================
def _aciklama(t):
    return re.sub(r"\s+", " ", str(t.get("tablo_aciklama") or "")).strip()[:ACIKLAMA_BUTCE]


def _iliski_dayanagi(klasor, tablo, t, ozet, df, kolonlar):
    """KOLONLAR ARASI BULGULAR ve dayanagi (kolon_iliski kaydi). Sirayla:
      1) kolon ozeti hesaplanirken RASTGELE satirlarda olculmus bulgular (ozet["iliski"]);
      2) yoksa (ozet bu ozellikten once hesaplanmis ya da o adim atlanmis): tablonun ilk kolon_iliski.ILK_SATIR satiri
         okunur, bulgular orada olculur (dayanak «ilk N satır»; tablo o kadar satirdan kucukse «tablonun tamamı»);
      3) o okuma da yapilamazsa ekranda gorulen satirlar (dayanak «ilk N satır»; az satir oldugu bulguda yazar).
    df: ekranda gorulen satirlar (yeni kolonlar eklenmis, kolon secimi uygulanmis)."""
    from fe_agent import kaynak_sayfa as ks
    from fe_agent import kolon_iliski
    kayitli = kolon_iliski.sec(ozet.get("iliski"), kolonlar)
    if kayitli is not None:
        return kayitli
    ilk = kolon_iliski.ILK_SATIR
    ks._is_yaz(klasor, tablo, "yorum", asama="İlişkiler için ilk %s satır okunuyor" % kolon_iliski.binlik(ilk))
    try:
        genis = ks._yeni_kolonlu(ks._satir_oku(tablo, ilk, onbellek=False).head(ilk), ks.sade_turetleri(t))
        genis = genis[[c for c in genis.columns if str(c) in set(kolonlar)]]
        okundu = len(genis) >= len(df)
    except Exception:           # pylint: disable=broad-except
        okundu = False
    if not okundu:
        return kolon_iliski.kur(df, "ilk", kaynak="gorulen")
    # (istenenden az satir geldiyse ve kolon ozetinin satir sayisi da bunu asmiyorsa okunan, tablonun tamamidir)
    tamami = len(genis) < ilk and int(ozet.get("satir") or 0) <= len(genis)
    return kolon_iliski.kur(genis, "tamami" if tamami else "ilk", kaynak="ilk")


def tam_sayimi_isle(t, iliski):
    """Bulgulara, TEK BASINA yapilmis tablonun-tamami sayimini isler (ks.iliski_tam_kaydi; «Tablonun Tamamında Say»).
    Doner: ayni kayit (bulgular yerinde guncellenir)."""
    from fe_agent import kaynak_sayfa as ks
    if not isinstance(iliski, dict) or iliski.get("yontem") == "tamami":
        return iliski
    kayit = ks.iliski_tam_kaydi(t)
    for b in iliski.get("bulgular") or []:
        tam = kayit.get(ks.iliski_anahtari(b))
        # (gecerli kayit kolon ozetinden YENIDIR: yeniden sayilan bulguda o sayim gecer; sayilamadiysa ozetin sayimi durur)
        if isinstance(tam, dict) and (tam.get("durum") == "sayildi" or (b.get("tam") or {}).get("durum") != "sayildi"):
            b["tam"] = dict(tam)
            if not iliski.get("tam_satir") and (t.get("iliski_tam") or {}).get("satir"):
                iliski["tam_satir"] = int(t["iliski_tam"]["satir"])        # (sayimin gordugu satir sayisi: tablonun tamami)
    return iliski


def secim_sozu(bilgi):
    """Rastgele secilen satirlarin dil modeline giden tarifi (ornek degerlerin kaynagi)."""
    tb = [str(k) for k in (bilgi or {}).get("tabaka") or []]
    return "tablodan RASTGELE seçilen %s satırdan%s" % (_binlik((bilgi or {}).get("secilen") or 0),
                                                        " (%s değer payları tablodakiyle aynı tutularak)" % ", ".join(tb) if tb else "")


def secim_ozeti(secim, bilgi=None, dustu=False):
    """Yorumla saklanan SATIR SECIMI (ekranda kunye cipinde ve kanit cipinde yazar): {"yontem", "satir" (istenen), "tabaka"
    (oranlari korunan kolonlar), "istenen_tabaka", "toplam" (taranan satir), "secilen", "fark" (en buyuk pay farki; yuzde
    puan, yazi), "hedef" ({"kolon", "deger", "tablo", "secilen"}: iki degerli tek tabaka kolonunda AZ olan degerin tablodaki
    ve secilen satirlardaki payi, yazi) | None, "dustu" (kendiliginden yenilemede secim uygulanamadi: ilk satirlar)}."""
    cikti = {"yontem": secim["yontem"], "satir": int(secim["satir"])}
    if dustu:
        cikti["dustu"] = True
        if isinstance(dustu, str) and dustu != "kendiliginden":
            cikti["neden"] = dustu          # (satirlari getiren is dustu: nedeni; sayim yine tablonun tamaminda yapildi)
    if not isinstance(bilgi, dict):
        return cikti
    cikti.update({"tabaka": [str(k) for k in bilgi.get("tabaka") or []], "istenen_tabaka": [str(k) for k in bilgi.get("istenen_tabaka") or []],
                  "toplam": int(bilgi.get("toplam") or 0), "secilen": int(bilgi.get("secilen") or 0), "filtreli": bool(bilgi.get("filtreli")),
                  "tabaka_sayisi": int(bilgi.get("tabaka_sayisi") or 0), "fark": _tr_sayi(round(float(bilgi.get("fark") or 0), 2)), "hedef": None})
    paylar = bilgi.get("paylar") if isinstance(bilgi.get("paylar"), dict) else {}
    ilk = cikti["tabaka"][0] if cikti["tabaka"] else None       # (tabakanin ilk kolonu: hedef)
    p = paylar.get(ilk) if ilk else None
    if isinstance(p, list) and len(p) == 2 and cikti["toplam"] and cikti["secilen"]:
        az = min(p, key=lambda x: int(x.get("tablo") or 0))
        cikti["hedef"] = {"kolon": ilk, "deger": "boş" if az.get("deger") is None else str(az.get("deger"))[:40],
                          "tablo": _yuzde(float(az.get("tablo") or 0) / cikti["toplam"]), "secilen": _yuzde(float(az.get("secilen") or 0) / cikti["secilen"])}
    return cikti


def _bos_iliski(satir, kolonlar):
    from fe_agent import kolon_iliski
    return {"surum": kolon_iliski.SURUM, "yontem": "rastgele", "satir": int(satir), "kolon": min(len(kolonlar), kolon_iliski.KOLON_EN_COK),
            "kolon_toplam": len(kolonlar), "kaynak": "secim", "filtreli": False, "bulgular": []}


def _satir_kaydi_kur(ks, ki, klasor, tablo, secim, df, bilgi):
    """Tablodan getirilen satirlardan CIKARILANLARI (bulgular, iliski adaylari, secimin kaniti) tabloya yazar; ham satir
    saklanmaz. Doner: yazilan kayit."""
    ks._is_yaz(klasor, tablo, "yorum", asama="Bulgular hesaplanıyor")
    bulgu = dict(bulgular(df), soz=secim_sozu(bilgi))
    try:
        il_ = ki.kur(df, "rastgele", kaynak="secim", filtreli=bool(bilgi.get("filtreli")))
    except Exception:           # pylint: disable=broad-except
        il_ = None
    return ks.yorum_satir_kayit_yaz(klasor, tablo, secim, {"bulgu": bulgu, "kolonlar": [str(c) for c in df.columns][:KOLON_EN_COK], "iliski": il_, "bilgi": bilgi})


class _SecimDegisti(Exception):
    """Yorum SURERKEN kullanici satir secimini degistirdi: is yeni secimle BASTAN yurur (bkz. _calistir)."""


EKSIK_DENEME = 2                # (yorumu yazilmayan kolonlar icin dil modeline en cok bu kadar kez yeniden sorulur)
YENIDEN_EN_COK = 5              # (is surerken yazilan kullanici yorumu icin yorum en cok bu kadar kez arka arkaya yeniden yazilir)
SECIM_TUR_EN_COK = 6            # (ayni iste secim en cok bu kadar kez yeniden okunur; sonuncusu bitirilir)


def _calistir(klasor, durum, tablo, satir, kendiliginden=False):
    """Yorum isi. SATIR SECIMI IS SURERKEN DEGISEBILIR (yorum kendiliginden basladigi icin kullanici secimi is basladiktan sonra
    yapar): is iki noktada (tablonun tamamindaki sayim bittiginde ve dil modelinin cevabi geldiginde) kayitli secime bakar;
    basladigi secimden farkliysa yorumu KAYDETMEZ, yeni secimle bastan yurur. Tablonun tamamindaki sayim ve kirilimlar
    YINELENMEZ (sayilmis olan yeniden sayilmaz); yalniz satirlar yeniden okunur ve dil modeline yeniden sorulur."""
    from fe_agent import kaynak_sayfa as ks
    for yeniden_ in range(YENIDEN_EN_COK + 1):
        for tur_ in range(SECIM_TUR_EN_COK):
            try:
                _calistir_tek(klasor, durum, tablo, satir, kendiliginden, devam=tur_ > 0, son=tur_ == SECIM_TUR_EN_COK - 1)
                break
            except _SecimDegisti:
                continue
        # KULLANICI IS SURERKEN YAZDI (bkz. not_degisti): dil modeli onu OKUMADIYSA yorum bir kez daha, tablo taranmadan yazilir
        with ks._KILIT:
            k = ks._ISLER.get((klasor, tablo, "yorum")) or {}
            tekrar = bool(k.pop("yeniden", None)) and k.get("durum") == "bitti" and yeniden_ < YENIDEN_EN_COK
            if tekrar:
                k.update(durum="calisiyor", bas=time.time(), bit=None, hata="", asama="")
        if not tekrar:
            return
        kendiliginden = True


def _calistir_tek(klasor, durum, tablo, satir, kendiliginden=False, devam=False, son=False):
    """kendiliginden: yorum KULLANICI istemeden yenileniyor (aciklama / kolon ozeti / sayim degisti). O zaman tablo
    TARANMAZ: rastgele secimin kayitli sonucu varsa o kullanilir; yoksa bu yenileme ilk satirlarla yapilir (kayda yazilir).
    devam: ayni isin secim degistigi icin yeniden yuruyen turu (gecen sure sifirlanmaz). son: secime artik bakilmaz."""
    from fe_agent import kaynak_sayfa as ks
    from fe_agent import kolon_iliski as ki
    from fe_agent import llm as llm_mod
    if devam:
        ks._is_yaz(klasor, tablo, "yorum", asama="Satırlar okunuyor")
    else:
        ks._is_yaz(klasor, tablo, "yorum", durum="calisiyor", bas=time.time(), bit=None, hata="", asama="Satırlar okunuyor")
    try:
        t = ks._tablo(ks._oku(klasor), tablo)
        if not ozet_var(t):
            raise AdimHatasi(OZET_GEREK)
        ks.ozet_gecerli_iste(t, tablo)
        ozet = t["ozet"]
        # SATIR SECIMI (kullanicinin): ilk N / rastgele (hedef oraninda; hedef + donem + segment oraninda) / tablonun tamami
        secim, dustu, satir_kayit, tam_iste = ks.yorum_satir_secimi(t, satir), False, None, False
        secim0 = dict(secim)

        def secim_denetle():
            """Kullanici is surerken secimi degistirdiyse is yeni secimle bastan yurur (kendiliginden yenilemede bakilmaz)."""
            if not kendiliginden and not son and ks.yorum_satir_secimi(ks._tablo(ks._oku(klasor), tablo), satir) != secim0:
                raise _SecimDegisti()
        if secim["yontem"] != "ilk":
            satir_kayit = ks.yorum_satir_kaydi(t, secim, gevsek=kendiliginden)
            if satir_kayit is None and kendiliginden:
                secim, dustu = {"yontem": "ilk", "satir": ks.onizleme_satiri(secim["satir"])}, "kendiliginden"
            elif satir_kayit is None and secim["yontem"] == "tamami":
                # TABLONUN TAMAMI: analizin sayilari kolon ozetinden ve tablonun tamamindaki sayimdan gelir; rastgele satirlar
                # yalniz ORNEK DEGER icindir. Satirlari getiren is DUSERSE yorum dusmez: ornekler ilk satirlardan alinir,
                # sayim ve kirilimlar yine tablonun tamaminda yapilir; neden ekranda sari cipte yazar.
                try:
                    df_, bilgi_ = ks.yorum_satir_getir(klasor, tablo, t, secim)
                    if not len(df_):
                        raise AdimHatasi("Tabloda satır yok; yorumlanacak veri bulunamadı.")
                    satir_kayit = _satir_kaydi_kur(ks, ki, klasor, tablo, secim, df_, bilgi_)
                    del df_
                except AdimHatasi as e:
                    if ks.iptal_mi(klasor, tablo, "yorum") or "İptal edildi" in str(e) or "satır yok" in str(e) or ks.yorum_satir_engeli(t, tablo, "tamami"):
                        raise
                    secim, dustu, tam_iste = {"yontem": "ilk", "satir": ks.onizleme_satiri(satir)}, str(e)[:600] or "bilinmeyen hata", True
                    ks._is_yaz(klasor, tablo, "yorum", asama="Satırlar okunuyor")
        if secim["yontem"] == "ilk":
            n_ = secim["satir"]
            df = ks._yeni_kolonlu(ks._satir_oku(tablo, n_, onbellek=n_ == ks.ONIZLEME_SATIR).head(n_), ks.sade_turetleri(t))   # (yeni kolonlar da yorumlanir)
            if t.get("kolon_secim"):
                kalan = set(t.get("kolonlar") or [])
                df = df[[c for c in df.columns if str(c) in kalan]]
            if not len(df):
                raise AdimHatasi("Tabloda satır yok; yorumlanacak veri bulunamadı.")
            ks._is_yaz(klasor, tablo, "yorum", asama="Bulgular hesaplanıyor")
            bulgu = bulgular(df)
            kolonlar = [str(c) for c in df.columns][:KOLON_EN_COK]
            iliski = _iliski_dayanagi(klasor, tablo, t, ozet, df, kolonlar)
            secim_kayit = secim_ozeti(secim, None, dustu)
        else:
            if satir_kayit is None:         # (bu secimle satir secilmemis ya da eskimis: tablo TARANIR)
                df, bilgi = ks.yorum_satir_getir(klasor, tablo, t, secim)
                if not len(df):
                    raise AdimHatasi("Tabloda satır yok; yorumlanacak veri bulunamadı.")
                satir_kayit = _satir_kaydi_kur(ks, ki, klasor, tablo, secim, df, bilgi)
                del df                      # (ham satirlar bellekte de tutulmaz)
            bulgu, kolonlar = bulgu_tazele(dict(satir_kayit["bulgu"])), [str(c) for c in satir_kayit.get("kolonlar") or []]
            # ILISKI ADAYLARI: kolon ozetinin rastgele satirlarda olctukleri (daha cok satir); yoksa secilen satirlarda bulunanlar
            iliski = ki.sec(ozet.get("iliski"), kolonlar) or ki.sec(satir_kayit.get("iliski"), kolonlar) or _bos_iliski(bulgu["satir"], kolonlar)
            secim_kayit = secim_ozeti(secim, satir_kayit.get("bilgi"))
        # TEK IS (her satir seciminde): kolonlar arasi bulgularin sayilmamis olanlari ve gecerli kaydi olmayan KIRILIMLAR yorumdan
        # ONCE tablonun tamaminda sayilir (tek tarama; sayilmis olan yeniden sayilmaz). Kullanici ayrica «say» / «hesapla» demez.
        # Yorum kendiliginden yenilenirken (aciklama / kolon ozeti / sayim degisti) tablo TARANMAZ. Sayim DUSERSE yorum dusmez:
        # dil modeli sayilmamis iliskiyi «hep / her zaman» diye yazamaz (kanit_suz); nedeni kayitta ve ekranda sari cipte durur.
        # «BIRI OTEKININ TARIH KISMI» ADAYLARI (or. islem tarihi ile islemin zaman damgasi): kolon ozetindeki tarih kolonlarindan
        # kurulur, asagidaki sayimda tablonun tamaminda sayilir; tutmayan aday atilir.
        try:
            iliski["bulgular"] = list(iliski.get("bulgular") or []) + gun_adaylari(ozet, kolonlar, iliski)
        except Exception:       # pylint: disable=broad-except
            pass
        # «X YALNIZ Y = DEĞER İKEN DOLU» ADAYLARI (or. bir kod kolonu yalniz bir islem turunde dolu): kolon ozetinden ve deger
        # dagilimindan kurulur, ayni sayimda sayilir
        try:
            iliski["bulgular"] = list(iliski["bulgular"]) + deger_adaylari(
                ozet, kolonlar, ks._dagilim_oku(klasor, tablo), ks.roller(t),
                [k_ for a_ in ks.alinan_kolonlar(ks._oku(klasor), tablo) for k_ in a_.get("kolonlar") or []])
        except Exception:       # pylint: disable=broad-except
            pass
        sayim_hata = ""
        if not kendiliginden and not ks.sunucu_tablo.sunucu_mu(tablo):
            try:
                if ks.yorum_tam_say(klasor, tablo, iliski):
                    t = ks._tablo(ks._oku(klasor), tablo)
            except Exception as e:      # pylint: disable=broad-except
                if ks.iptal_mi(klasor, tablo, "yorum") or "İptal edildi" in str(e):
                    raise
                sayim_hata = llm_mod.model_adi_gizle(str(e)).split("\n\n")[0][:400] or e.__class__.__name__
                t = ks._tablo(ks._oku(klasor), tablo)
        secim_denetle()                 # (sayim bitti: secim degistiyse dil modeline sormadan once yeni secime gecilir)
        iliski = gun_adaylarini_ele(tam_sayimi_isle(t, iliski))
        # KISISEL VERI TASIYAN METIN KOLONU (bulgularda «A, B değerini içeriyor», B kisisel): ornek degerleri dil modeline gitmez
        bulgu, _icinde = kisisel_iceren(bulgu, iliski)
        hedefler = [h for h in (ks.roller(t)["hedef"]["kolonlar"] or []) if h in kolonlar]
        aciklama = _aciklama(t)
        onay = bool(t.get("tablo_onay")) and bool(aciklama)
        # KOLON ACIKLAMALARI dil modeline «kullanıcının ya da sözlüğün verdiği» diye gider. Dil modelinin DAHA ONCE kendi yazdigi
        # ve kullanicinin ONAYLAMADIGI aciklama gitmez: giderse onceki tahmin (yanlis da olsa) her yeniden yorumlatmada kesin
        # bilgi gibi geri gelir ve yorum sifirdan yazilmis olmaz.
        kolon_aciklama = dict((k, kesin_aciklama((t.get("aciklama") or {}).get(k))) for k in kolonlar)
        # ANALIZIN SAYILARI TABLONUN TAMAMINDAN: kolon ozeti + kategorik kolonlarin deger dagilimi (dosyasi yoksa yalniz ozet)
        try:
            dagilim = ks._dagilim_oku(klasor, tablo)
        except Exception:       # pylint: disable=broad-except
            dagilim = {}
        # KULLANICININ YAZDIKLARI dil modeline gitmeden HEMEN ONCE taze okunur (is uzun surer: bu arada yazilan da gider).
        # «yeniden» isareti o anda kalkar: bundan SONRA yazilan, is bitince bir kez daha yorumlatir (bkz. not_degisti).
        with ks._KILIT:
            (ks._ISLER.get((klasor, tablo, "yorum")) or {}).pop("yeniden", None)
        try:
            taze = ks._tablo(ks._oku(klasor), tablo)
        except AdimHatasi:
            taze = t
        kullanici = kullanici_bilgisi(taze)
        onceki = (taze.get("yorumlar") or [None])[-1] or {}
        gecmis = madde_gecmisi(onceki)          # (madde duzeltmeleri yorumdan yoruma METIN olarak tasinir)
        ozet_gordu = (onceki.get("elle") or {}).get("ozet") if isinstance(onceki.get("elle"), dict) else None
        # KIRILIMLAR (tablonun tamami; gecerli kaydi varsa) ve platformun bu tabloda yapabildikleri
        kir = ks.kirilim_kaydi(klasor, t, tablo)
        kir_satir, islem_satir = kirilim_satirlari(kir, dict(ks.ROLLER)), islem_satirlari(t, ozet, kolonlar, iliski)
        # METIN BUTCESI: dil modeline giden metin llm.TABLO_YORUM_BUTCE'de KESILIR; cok kolonlu tabloda deger listeleri
        # metni tasirirsa sondaki bolumler (kirilimlar, yapilabilecek islemler) sessizce duserdi. Tasarsa kolon basina
        # yazilan deger sayisi dusurulur (kalani «ve N değer daha» diye soylenir); ekrandaki «Değerler» sutunu hep tamdir.
        butce = int(getattr(llm_mod, "TABLO_YORUM_BUTCE", 60000)) - 2500
        # BASKA TABLODAN ALINAN KOLONLAR (uretilen tabloda; kod biliyor): satir duzeyinde degil eslesme kolonu duzeyinde
        try:
            alinan_ = ks.alinan_kolonlar(ks._oku(klasor), tablo)
            alinan_satir = alinan_satirlari(alinan_, kolonlar, (ks.roller(t)["hedef"]["kolonlar"] or [None])[0])
        except Exception:       # pylint: disable=broad-except
            alinan_, alinan_satir = [], []
        hedef_satir = ["HEDEF KOLONU: %s. Değişken fikirlerinde hedef kolonunu ve hedef oranını KULLANMA (hedef sızıntısı)."
                       % ", ".join(hedefler)] if hedefler else []
        for deger_siniri in DEGER_KADEME:
            ayrinti = ozet_ayrintisi(ozet, kolonlar, dagilim, set(bulgu["kisisel"]), deger_siniri)
            veri_metni = govde(ks.gorunen_ad(tablo), bulgu, aciklama, onay, kolon_aciklama, iliski, ozet_bulgulari(ozet, kolonlar, ayrinti),
                               genel_bilgi(t, ozet) + alinan_satir + hedef_satir, kullanici, kir_satir, islem_satir)
            if len(veri_metni) <= butce:
                break
        if len(veri_metni) > butce:
            # (en dusuk kademede de sigmadi: SONDAKI bolumler (kirilimlar, islemler, pencereler) korunur, ortasi kisalir)
            i = veri_metni.find("\nKIRILIMLAR")
            if 0 < i and len(veri_metni) - i < butce - 2000:
                son = veri_metni[i:]
                bas = veri_metni[:butce - len(son) - 80]
                veri_metni = bas[:bas.rfind("\n") if "\n" in bas else len(bas)] + "\n(Metin uzun olduğu için buradaki bölümün kalanı yazılmadı.)" + son
        kaynak = veri_metni + " " + " ".join(kolonlar)
        ks._is_yaz(klasor, tablo, "yorum", asama="Cevabı bekleniyor")
        hukumler = ozet_hukumleri(ozet, kolonlar)
        hukum, cok = dict((k, v["kod"]) for k, v in hukumler.items()), cok_degerliler(hukumler)
        bos_oran = bos_oranlari(ozet, kolonlar)
        az_bos = az_boslar(ozet, kolonlar)
        yorum, hata, uyari = None, None, ""
        # DEGISKEN FIKIRLERI: dil modeli kayit yazar, kod denetler ve cumleyi kurar (bkz. fikir_kur)
        fb = fikir_baglami(t, ozet, kolonlar, iliski, kolon_degerleri(ozet, kolonlar, dagilim, set(bulgu["kisisel"])), hedefler,
                           [k for a_ in alinan_ for k in a_.get("kolonlar") or []])
        kaynak_sayi = sayi_kumesi(kaynak)

        def neden_suz(m):               # (fikrin nedeni dil modelinin cumlesidir: oteki cumlelerle ayni denetimlerden gecer)
            y_, _c = hukum_suz({"ozet": _sayi_suz(m, kaynak_sayi), "kolonlar": []}, hukum, cok, bos_oran)
            y_, _k = kanit_suz(y_, kolonlar, iliski, hukum, bulgu["hassas"], veri_metni)
            return y_.get("ozet") or ""
        for _deneme in range(2):
            ham, hata = llm_mod.tablo_yorumla(veri_metni + uyari, zaman_asimi=ZAMAN_ASIMI)
            if ham is None:
                continue
            yorum, fazla = temizle(ham, kolonlar, kaynak)
            # KOLON OZETIYLE CELISEN cumle (or. ozet «tekrar ediyor» derken «benzersiz») ekrana cikmaz
            yorum, celiski = hukum_suz(yorum, hukum, cok, bos_oran, az_bos)
            # DAYANAKSIZ cumle (bulgularda olmayan iliski, kolon hakkinda karar, uydurma ad) ekrana cikmaz
            yorum, kanitsiz = kanit_suz(yorum, kolonlar, iliski, hukum, bulgu["hassas"], veri_metni)
            # HEDEF KOLONUNU KULLANAN degisken fikri ekrana cikmaz (hedef sizintisi)
            yorum, sizinti = hedef_suz(yorum, hedefler, kolonlar)
            # KISALTILMIS deger listesi («A, B, ...») ekrana cikmaz: degerlerin tamamini kod yazar
            kisa = kisaltma_suz(yorum)
            # KOLON YORUMUNDAKI DEGER DOKUMU ekrana cikmaz (sayilari kod yaninda gosterir). Yalniz dokumden olusan kolon
            # yorumu silinir: o kolon asagida «eksik» sayilir ve ANLAMI icin yeniden sorulur.
            dokum = dokum_suz(yorum)
            fikirler, fikir_red, f_siz, f_kayit = fikir_kur(ham.get("uretilebilir"), fb, neden_suz)
            bicim_yanlis = not f_kayit and bool(yorum.get("uretilebilir"))      # (kayit yerine cumle yazdi)
            yorum["uretilebilir"] = fikirler
            sizinti = list(sizinti) + ["hedef"] * f_siz
            fikir_az = len(fikirler) < 5 and bool(fikir_red or bicim_yanlis)
            if not fazla and not celiski and not kanitsiz and not kisa and not sizinti and not fikir_az and not bos_mu(yorum):
                break
            # (verilmeyen sayi, ozetle celisen hukum ya da dayanaksiz cumle yazdi: bir kez daha, uyarilarak; yine yazarsa
            #  o cumleler atilmis haliyle kalir)
            uyari = ""
            if kisa:
                uyari += ("\nUYARI: önceki denemende değerleri «...» ile KISALTARAK yazdın (%s). Üç nokta KULLANMA: bir kolonun değerlerini ya "
                          "TAMAMIYLA yaz ya da hiç sayma (değerlerin tamamını ve paylarını kod ekranda ayrıca yazar)." % ", ".join(sorted(set(kisa))[:8]))
            if fazla:
                uyari += "\nUYARI: önceki denemende girdide olmayan sayılar yazdın (%s). Girdide geçmeyen HİÇBİR sayı yazma." % ", ".join(sorted(set(fazla))[:8])
            if celiski:
                uyari += "\nUYARI: önceki denemende KOLON ÖZETİ ile çelişen hüküm yazdın (%s). Hükümleri YALNIZ KOLON ÖZETİ'nden al." % "; ".join(celiski[:8])
            if dokum:
                uyari += ("\nUYARI: önceki denemende kolon yorumlarında değerleri, payları ve ortalamaları sayıp döktün (%s). Kolon yorumunda "
                          "kolonun NE olduğunu yaz; sayıları kod ekranda ayrıca gösterir." % ", ".join(str(x) for x in dokum[:8]))
            if bicim_yanlis:
                uyari += ("\nUYARI: önceki denemende \"uretilebilir\" içine CÜMLE yazdın. Cümle YAZMA: her fikir bir KAYIT olsun "
                          "(olcu, kolon, kosul_kolon, kosul_deger, pencere_gun, pencere_ay, pencere_neden, neden).")
            if fikir_red:
                uyari += "\nUYARI: önceki denemende şu fikir kayıtları geçersizdi: %s. Kuralına uygun yaz." % "; ".join(fikir_red[:8])
            if sizinti:
                uyari += ("\nUYARI: önceki denemende değişken fikirlerinde HEDEF kolonunu kullandın (%d fikir). Hedeften üretilen değişken modele "
                          "cevabı verir. Değişken fikirlerinde hedef kolonunu ve hedef oranını KULLANMA." % len(sizinti))
            if kanitsiz:
                uyari += ("\nUYARI: önceki denemende dayanağı olmayan cümleler yazdın (%s). Kolonlar arası ilişkiyi YALNIZ KOLONLAR ARASI BULGULAR'dan "
                          "ve dayanağıyla yaz; bir kolonun gereksiz olduğuna hükmetme; girdide olmayan alt çizgili ad yazma." % "; ".join(kanitsiz[:8]))
        # EKSIK KOLON YORUMLARI: dil modeli her kolon icin kayit yazmak ZORUNDADIR ama zayif model bir bolumunu atlar (ya da
        # yazdigi cumleler denetimden gecemez). Atlananlar YALNIZ o kolonlar icin yeniden sorulur; gelenler ayni denetimlerden
        # gecer ve yoruma eklenir. Yine yazilmayan kolonun yorumunu KOD yazar (kod_yorumu): hicbir kolon «Yok» diye kalmaz.
        if yorum is not None and not bos_mu(yorum):
            secim_denetle()             # (secim degistiyse bu yorum zaten kaydedilmez: eksikler icin bosuna sorulmaz)
            for _ek in range(EKSIK_DENEME):
                yazilan = set(o["ad"] for o in yorum["kolonlar"])
                eksik = [k_ for k_ in kolonlar if k_ not in yazilan]
                if not eksik:
                    break
                ks.iptal_denetle(klasor, tablo, "yorum")
                ks._is_yaz(klasor, tablo, "yorum", asama="Eksik kolon yorumları isteniyor (%d kolon)" % len(eksik))
                adlar_ = []
                for k_ in eksik:
                    if sum(len(a) + 2 for a in adlar_) + len(k_) > 1500:
                        break
                    adlar_.append(k_)
                ek_istek = ("\nGÖREV (yalnız bu cevap için): önceki cevabında şu kolonların yorumu YOKTU: %s. Şimdi YALNIZ bu kolonlar için "
                            "\"kolonlar\" listesini yaz: her biri için bir kayıt, kurallar aynı. Her kolon için ÖNCE ne tuttuğunu (anlamını) "
                            "yaz; değerleri, payları, ortalamayı sayıp DÖKME. \"ozet\" boş metin, öteki listeler boş olsun."
                            % ", ".join(adlar_))
                ham2, _h2 = llm_mod.tablo_yorumla(veri_metni + ek_istek, zaman_asimi=ZAMAN_ASIMI)
                if ham2 is None:
                    break
                y2, _f2 = temizle({"kolonlar": ham2.get("kolonlar")}, kolonlar, kaynak)
                y2, _c2 = hukum_suz(y2, hukum, cok, bos_oran, az_bos)
                y2, _k2 = kanit_suz(y2, kolonlar, iliski, hukum, bulgu["hassas"], veri_metni)
                kisaltma_suz(y2)
                dokum_suz(y2, kati=False)       # (yine yalniz dokum yazdiysa oldugu gibi kalir: hic yorum olmamasindan iyidir)
                yeni_ = [o for o in y2.get("kolonlar") or [] if o.get("ad") in set(eksik) and o.get("yorum")]
                if not yeni_:
                    break
                sira0_ = dict((k_, i_) for i_, k_ in enumerate(kolonlar))
                yorum["kolonlar"] = sorted(yorum["kolonlar"] + yeni_, key=lambda o_: sira0_[o_["ad"]])
            # YORUMU HALA OLMAYAN KOLON «Yok» diye kalmaz: kod, kendi bildikleriyle (aciklama / adin okunusu, tip, doluluk) yazar
            yazilan = set(o["ad"] for o in yorum["kolonlar"])
            yedek_ = [{"ad": k_, "yorum": kod_yorumu(k_, (ozet.get("kolon") or {}).get(k_), kolon_aciklama.get(k_)), "kod": True}
                      for k_ in kolonlar if k_ not in yazilan]
            if yedek_:
                sira0_ = dict((k_, i_) for i_, k_ in enumerate(kolonlar))
                yorum["kolonlar"] = sorted(yorum["kolonlar"] + yedek_, key=lambda o_: sira0_[o_["ad"]])
        if yorum is not None:
            # VERI KALITESI, KOLONLAR ARASI ILISKILER ve HASSAS BILGILER: cumleleri KOD yazar (dil modelinin yazdigi kullanilmaz)
            try:
                yorum["kalite"] = kod_kalite(ozet, kolonlar, dagilim, iliski, fb["gizli"])
                yorum["iliskiler"] = kod_iliski(iliski, kolonlar, bulgu["kisisel"], fb["ref"])
                yorum["hassas"] = kod_hassas(bulgu, kolonlar, _icinde)
                # KOLON YORUMLARI: bilinenleri kod yazar; dil modelinin yazdigindan yalniz anlam tahmini kalir
                tahmin_ = dict((o_["ad"], o_.get("yorum") or "") for o_ in yorum.get("kolonlar") or [] if not o_.get("kod"))
                rol_ = ks.roller(t)
                yeni_kolon = []
                for k_ in kolonlar:
                    olgu_ = kolon_olgulari(k_, ozet, dagilim, iliski, rol_, alinan_, bulgu["kisisel"], fb["ref"], _icinde)
                    metin_, yazan_ = kolon_yorumu_kur(k_, olgu_, kolon_aciklama.get(k_), tahmin_.get(k_))
                    yeni_kolon.append(dict({"ad": k_, "yorum": metin_, "yazan": yazan_}, **({"kod": True} if yazan_ == "kod" else {})))
                yorum["kolonlar"] = yeni_kolon
            except Exception:   # pylint: disable=broad-except
                pass
            # OZET: bilinenleri kod yazar, dil modelinin yazdigi «Dil modelinin yorumu:» diye ardindan gelir
            yazan_kayit = {"bolum": {"iliskiler": "kod", "hassas": "kod", "kalite": "kod", "uretilebilir": "ikisi"}}
            try:
                yorum["ozet"], yazan_kayit["ozet"] = ozet_birlestir(
                    kod_ozet(ozet, kolonlar, ks.roller(t), alinan_, bulgu["kisisel"], fb["olay"], fb["ref"],
                             len([1 for x_ in kural_ihlalleri(iliski, kolonlar) if x_[3]])), yorum.get("ozet"))
            except Exception:   # pylint: disable=broad-except
                pass
            if not yorum.get("uretilebilir"):
                yorum["uretilebilir"] = kod_fikirleri(fb)      # (dil modeli gecerli tek fikir yazamadi: bolum bos kalmaz)
                yazan_kayit["bolum"]["uretilebilir"] = "kod"
            yorum["yazan"] = yazan_kayit                    # (ekranda ve Excel'de «Yazan»: kod / dil modeli / ikisi)
        if yorum is not None:
            cikan_suz(yorum, gecmis)    # (kullanicinin cikardigi madde ayni metinle yeniden yazildiysa ekrana cikmaz)
        ks.iptal_denetle(klasor, tablo, "yorum")       # (iptal edildi: yorum kaydedilmez)
        secim_denetle()                 # (cevap beklenirken secim degisti: bu yorum kaydedilmez, yeni secimle yeniden yazilir)
        if yorum is None or bos_mu(yorum):
            raise AdimHatasi("Dil modeli yorumu yazamadı%s. Yeniden deneyebilirsiniz." % ((": " + str(hata)[:200]) if hata else ""))
        kolon_iliski = ki
        kayit = {"zaman": time.time(), "satir": int(bulgu["satir"]), "aciklama": aciklama, "aciklama_onay": onay, "yorum": yorum,
                 # SATIR SECIMI: yorum hangi satirlarla yazildi (bkz. secim_ozeti)
                 "secim": secim_kayit,
                 # yorumun dayandigi kolon ozeti (ekranda yazar) ve o siradaki hukumler (ozet yenilenince karsilastirilir)
                 # dayanak "ozet": kolon ANALIZI tablonun tamamindan hesaplanan ozete dayanir (onceki surumlerde yorum,
                 # gorulen ilk satirlarin sayilarini da kullanirdi: o kayitlarda bu alan yoktur)
                 "ozet": ozet_dayanagi(ozet, kolonlar), "hukum": hukum, "dayanak": "ozet", "kullanici": len(kullanici),
                 # degerleri paylasilmayan (kisisel) kolonlar: ekrandaki «Değerler» sutunu da bunlarin degerini yazmaz
                 "kisisel": sorted(set(bulgu["kisisel"])),
                 # degeri paylasilmayan kolonlar ve NEDENI (kodun bildigi; ekranda «Hassas Bilgiler» tablosunda yazar)
                 "hassas": hassas_nedenleri(bulgu),
                 # dil modeli bu yorumu yazarken KIRILIMLARI gordu mu (gorduyse kirilimin zamani)
                 "kirilim": float(kir.get("zaman") or 0) if kir and len(veri_metni) <= butce else 0,
                 # dil modelinin BU yorumu yazarken gordugu elle kolon yorumlari (sonradan degisen / eklenen «bekleyen» sayilir)
                 "gordu": dict((k_, v_["metin"]) for k_, v_ in (t.get("kolon_yorum") or {}).items()
                               if isinstance(v_, dict) and v_.get("elle") and v_.get("metin") and k_ in set(kolonlar)),
                 # kolonlar arasi bulgular ve DAYANAGI (ekranda «Kolonlar Arası Bulgular» tablosu; dil modeli bunlari gordu)
                 "iliski": kolon_iliski.sayfa_kaydi(iliski)}
        if sayim_hata:          # (tablonun tamamindaki sayim bu yorumda yapilamadi: nedeni)
            kayit["sayim_hata"] = sayim_hata
        if gecmis["duzelen"] or gecmis["cikan"]:
            kayit["gecmis"] = gecmis
        if isinstance(ozet_gordu, str) and ozet_gordu:
            kayit["gordu_ozet"] = ozet_gordu    # (dil modelinin bu yorumu yazarken gordugu, kullanicinin ozeti)

        sira_ = dict((k_, i_) for i_, k_ in enumerate(kolonlar))

        def islev(veri):
            t2 = (veri.get("tablo") or {}).get(tablo)
            if t2 is None:
                return
            # KULLANICININ ELLE YAZDIGI OZET yeni yorumda da KULLANICININKI olarak durur (kolon yorumlari gibi; dil modelinin
            # yazdigi ozet kayitta kalir: «Dil Modelininkine Dön» ile gorulur). Kayit aninda okunur: cevap beklenirken
            # yazilan da tasinir.
            once_ = (t2.get("yorumlar") or [None])[-1]
            oz_ = (once_.get("elle") or {}).get("ozet") if isinstance(once_, dict) and isinstance(once_.get("elle"), dict) else None
            if isinstance(oz_, str) and oz_:
                kayit.setdefault("elle", {})["ozet"] = oz_
            t2.setdefault("yorumlar", []).append(kayit)
            t2.pop("yorum_denetim", None)       # yeni yorum guncel ozetle yazildi: onceki denetim notu kalkar
            del t2["yorumlar"][:-YORUM_EN_COK]
            ky = t2.setdefault("kolon_yorum", {})
            for oge in yorum["kolonlar"]:               # (kullanicinin ELLE duzenledigi kolon yorumuna dokunulmaz)
                if not (ky.get(oge["ad"]) or {}).get("elle"):
                    ky[oge["ad"]] = {"metin": oge["yorum"], "elle": False}
            # ELLE DUZENLENEN KOLON YORUMLARI yeni yorumda da KULLANICININKI olarak durur (dil modelinin o kolon icin yazdigi
            # asil metin kayitta kalir: «Dil Modelininkine Dön» ile gorulur)
            ek = dict((k_, v_["metin"]) for k_, v_ in ky.items() if isinstance(v_, dict) and v_.get("elle") and v_.get("metin") and k_ in sira_)
            if ek:
                var_ = set(o_["ad"] for o_ in yorum["kolonlar"])
                yorum["kolonlar"] += [{"ad": k_, "yorum": ""} for k_ in ek if k_ not in var_]
                yorum["kolonlar"].sort(key=lambda o_: sira_[o_["ad"]])
                kayit.setdefault("elle", {})["kolon"] = ek
        ks._guncelle(klasor, islev)
        ks._is_yaz(klasor, tablo, "yorum", durum="bitti", bit=time.time(), asama="")
    except _SecimDegisti:
        raise
    except Exception as e:      # pylint: disable=broad-except
        if not isinstance(e, AdimHatasi):
            import traceback
            print("01.1 tablo yorumu yazılamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        ks._is_yaz(klasor, tablo, "yorum", durum="hata", bit=time.time(), asama="",
                   hata=llm_mod.model_adi_gizle(str(e))[:400] or e.__class__.__name__)


def baslat(durum, tablo, satir=None, esli=False):
    """Yorum isini baslatir (arka planda). satir: gorulen satir sayisi (ONIZLEME_SECENEK'ten; gecersizse 20)."""
    from fe_agent import kaynak_sayfa as ks
    return _baslat(ks._klasor(durum), durum, tablo, satir, esli)


def _baslat(klasor, durum, tablo, satir, esli, kendiliginden=False):
    from fe_agent import kaynak_sayfa as ks
    if not ozet_var(ks._tablo(ks._oku(klasor), tablo)):
        raise AdimHatasi(OZET_GEREK)
    ks.ozet_gecerli_iste(ks._tablo(ks._oku(klasor), tablo), tablo)       # tablo degistiyse once kolon ozeti yenilenir
    satir = ks.onizleme_satiri(satir)
    if not kendiliginden:       # (kullanicinin sectigi satir secimi bu tabloda yapilamiyorsa is hic baslamaz; nedeni yazar)
        t_ = ks._tablo(ks._oku(klasor), tablo)
        engel = ks.yorum_satir_engeli(t_, tablo, ks.yorum_satir_secimi(t_, satir)["yontem"])
        if engel:
            raise AdimHatasi(engel + ". Satır seçimini değiştirin ya da eksik kolonu seçin.")
    with ks._KILIT:
        if (ks._ISLER.get((klasor, tablo, "yorum")) or {}).get("durum") == "calisiyor":
            return False
        ks._ISLER[(klasor, tablo, "yorum")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None, "asama": ""}
    if esli:
        _calistir(klasor, durum, tablo, satir, kendiliginden)
    else:
        threading.Thread(target=_calistir, args=(klasor, durum, tablo, satir, kendiliginden), daemon=True).start()
    return True


def ilk_yorum(klasor, tablo, esli=False):
    """YORUM KENDILIGINDEN BASLAR: «Genel Bakış» blogu onaylandiginda (3. blok acilir) ya da blok onayliyken kolon ozeti
    hesaplandiginda, tablonun HENUZ yorumu yoksa yorum isi kullanici dugmeye basmadan baslar (tam is: bulgular ve kirilimlar
    tablonun tamaminda sayilir, sonra dil modeli yorumlar). Yorumu olan tabloda hicbir sey yapilmaz. Doner: baslatildi mi."""
    from fe_agent import kaynak_sayfa as ks
    try:
        t = ks._tablo(ks._oku(klasor), tablo)
        if t.get("yorumlar") or not ozet_var(t) or ks.blok_onaylari(t).get("genel") != "onay":
            return False
        return bool(_baslat(klasor, None, tablo, None, esli))
    except AdimHatasi:
        return False


def aciklama_degisti(durum, tablo, esli=False):
    """Tablo Aciklamasi yazildi / degisti: bu tablo icin daha once yorum alindiysa ve o yorum BASKA bir aciklamayla
    (ya da aciklamasiz) yazildiysa yorum ayni satir sayisiyla KENDILIGINDEN yenilenir. Doner: baslatildi mi."""
    from fe_agent import kaynak_sayfa as ks
    try:
        t = ks._tablo(ks._oku(ks._klasor(durum)), tablo)
    except AdimHatasi:
        return False
    son = (t.get("yorumlar") or [None])[-1]
    simdiki = _aciklama(t)
    if not son or not simdiki or simdiki == (son.get("aciklama") or "") or not ozet_var(t):
        return False
    return _baslat(ks._klasor(durum), durum, tablo, son.get("satir"), esli, kendiliginden=True)


def ozet_degisti(klasor, tablo, esli=False):
    """KOLON OZETI yeniden hesaplandi: son yorum yeni ozetle DENETLENIR. Yorum HATALIYSA (asagidaki iki kontrolden biri)
    ayni satir sayisiyla kendiliginden yenilenir; degilse OLDUGU GIBI kalir ve denetlendigi kaydedilir.
      1) hukum degisti: yorum yazilirken «her satirda farkli» olan kolon artik «tekrar ediyor» (ya da tersi; tek deger,
         bos icin de ayni). «belirsiz» / «olcusu yok» hukumler karsilastirilmaz.
      2) metin celisiyor: yorumun bir cumlesi yeni ozetin hukmuyle celisiyor (bkz. hukum_suz). Kolon ozeti olmadan
         yazilmis eski yorumda yalniz bu kontrol yapilir.
      3) iliski dayanaksiz: yeni ozet kolonlar arasi iliskileri RASTGELE satirlarda olcmusse (ozet["iliski"]) yorumun
         iliski cumleleri o bulgularla denetlenir (kanit_suz, yalniz iliski kurali). Yorum BASKA bir dayanakla (ilk
         satirlar; ya da bu ozellikten once, gorulen satirlardan) yazilmissa ve bulgularda olmayan bir iliski
         soyluyorsa yenilenir.
    Yorumu olmayan tabloda hicbir sey yapilmaz (yorumu kullanici ister). Doner: "yenilendi" | "gecerli" | None."""
    from fe_agent import kaynak_sayfa as ks
    try:
        t = ks._tablo(ks._oku(klasor), tablo)
    except AdimHatasi:
        return None
    son = (t.get("yorumlar") or [None])[-1]
    if not son or not ozet_var(t):
        return None
    kolonlar = [str(k) for k in (t.get("kolonlar") or [])][:KOLON_EN_COK]
    hukumler = ozet_hukumleri(t["ozet"], kolonlar)
    yeni = dict((k, v["kod"]) for k, v in hukumler.items())
    eski = son.get("hukum") if isinstance(son.get("hukum"), dict) else {}
    kesin = ("farkli", "tekrar", "tek", "bos")
    nedenler = ["%s: yorum yazılırken «%s» idi, şimdi «%s»" % (k, HUKUMLER[eski[k]], HUKUMLER[yeni[k]])
                for k in kolonlar if eski.get(k) in kesin and yeni.get(k) in kesin and eski[k] != yeni[k]]
    nedenler += [n for n in hukum_suz(son.get("yorum") or {}, yeni, cok_degerliler(hukumler))[1] if n not in nedenler]
    from fe_agent import kolon_iliski
    olculen = kolon_iliski.sec(t["ozet"].get("iliski"), kolonlar)
    eski_iliski = son.get("iliski") if isinstance(son.get("iliski"), dict) else {}
    if olculen is not None and (eski_iliski.get("yontem"), eski_iliski.get("satir")) != (olculen["yontem"], olculen["satir"]):
        nedenler += [n for n in kanit_suz(son.get("yorum") or {}, kolonlar, olculen, yeni, kurallar="a")[1] if n not in nedenler]
    sonuc = "yenilendi" if nedenler else "gecerli"
    kayit = {"zaman": time.time(), "sonuc": sonuc, "neden": nedenler[:12], "yorum_zaman": son.get("zaman") or 0}

    def islev(veri):
        t2 = (veri.get("tablo") or {}).get(tablo)
        if t2 is not None:
            t2["yorum_denetim"] = kayit
    ks._guncelle(klasor, islev)
    if not nedenler:
        return sonuc
    try:
        _baslat(klasor, None, tablo, son.get("satir"), esli, kendiliginden=True)
    except AdimHatasi:
        return None
    return sonuc


def kolon_yorum_yaz(durum, tablo, kolon, metin):
    """03'te kullanicinin bir kolonun yorumunu ELLE duzenlemesi. Bos metin: elle isareti kalkar (sonraki yorumlatmada
    dil modelininki gelir)."""
    from fe_agent import kaynak_sayfa as ks
    metin = re.sub(r"\s+", " ", str(metin or "")).strip()[:METIN_EN_UZUN]

    def islev(veri):
        t = ks._tablo(veri, tablo)
        if kolon not in (t.get("kolonlar") or []):
            raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (ks.gorunen_ad(tablo), kolon))
        ky = t.setdefault("kolon_yorum", {})
        son = (t.get("yorumlar") or [None])[-1]
        asil = next((c.get("yorum") or "" for c in ((son or {}).get("yorum") or {}).get("kolonlar") or [] if c.get("ad") == kolon), "")
        if metin and metin != asil:
            ky[kolon] = {"metin": metin, "elle": True}
        elif asil:
            ky[kolon] = {"metin": asil, "elle": False}      # (bosaltildi / asil metne donduruldu: dil modelininki)
        else:
            ky.pop(kolon, None)
        if isinstance(son, dict):                           # («Dil Modelinin Yorumu» blogu da ayni duzeltmeyi gosterir)
            ek = son.setdefault("elle", {}).setdefault("kolon", {})
            if metin and metin != asil:
                ek[kolon] = metin
            else:
                ek.pop(kolon, None)
            _elle_sadelestir(son)
    ks._guncelle(ks._klasor(durum), islev)


# ===========================================================================
# 4) KULLANICININ DUZELTMELERI ve KENDI YORUMLARI
# Dil modelinin yorumu kullanicinin elinde duzeltilebilir bir TASLAKTIR. Iki ayri sey vardir:
#   - DUZELTME (duzenle): SON yorumun bir metni (ozet, bir kolonun yorumu, bir bolumun maddesi) degistirilir ya da madde
#     cikarilir. Dil modelinin yazdigi asil metin kayit["yorum"]da DEGISMEDEN durur; duzeltme kayit["elle"]dedir:
#       {"ozet": metin, "kolon": {ad: metin}, "<bolum>": {"<sira>": metin | "" (cikarildi)}}
#     «Dil Modelininkine Dön» o duzeltmeyi siler. Kolon yorumu duzeltmesi 03'teki kolon yorumuyla AYNI kayittir
#     (t["kolon_yorum"], "elle") ve kalicidir: dil modeli o kolonun yorumunu artik degistirmez.
#   - KULLANICININ YORUMU (not_yaz): t["yorum_not"] = [{"no", "metin", "zaman"}]; yorum surumlerinden bagimsiz, kalici.
# Ikisi de bir sonraki «Dil Modeline Yorumlat»ta dil modeline KESIN BILGI olarak gider (kullanici_bilgisi): yeni yorum
# onlara gore yazilir. Kullanicinin metni kodun sayi / hukum denetiminden GECMEZ (yazan kullanicidir) ve ekranda
# «Elle düzenlendi» / «Sizin yorumunuz» diye ayrica isaretlenir.
# ===========================================================================
def _elle_sadelestir(kayit):
    elle = kayit.get("elle")
    if not isinstance(elle, dict):
        kayit.pop("elle", None)
        return
    for a in list(elle):
        if isinstance(elle[a], dict) and not elle[a]:
            del elle[a]
    if not elle:
        kayit.pop("elle", None)


def duzenle(durum, tablo, zaman, alan, anahtar, metin, geri=False):
    """SON yorumun bir metnini duzeltir. alan: "ozet" | "kolon" (anahtar: kolon adi) | bir bolum anahtari (anahtar: maddenin
    sirasi). metin bos: madde / ozet CIKARILIR (kolonda: dil modelininkine doner). geri: duzeltme silinir (dil modelininki).
    zaman: duzenlenen yorumun zamani (sayfadaki yorum son yorum degilse AdimHatasi: arada yeni yorum yazilmis)."""
    from fe_agent import kaynak_sayfa as ks
    bolumler = [a for a, _b in BOLUMLER]
    if alan not in ["ozet", "kolon"] + bolumler:
        raise AdimHatasi("Düzenlenecek bölüm geçersiz.")
    metin = re.sub(r"\s+", " ", str(metin or "")).strip()[:OZET_EN_UZUN * 2 if alan == "ozet" else METIN_EN_UZUN]

    def islev(veri):
        t = ks._tablo(veri, tablo)
        liste = t.get("yorumlar") or []
        try:
            guncel = bool(liste) and abs(float(liste[-1].get("zaman") or 0) - float(zaman or 0)) < 1e-6
        except (TypeError, ValueError):
            guncel = False
        if not guncel:
            raise AdimHatasi("Yalnız son yorum düzenlenir; bu arada yeni bir yorum yazılmış.")
        y = liste[-1]
        yr = y.get("yorum") if isinstance(y.get("yorum"), dict) else {}
        elle = y.setdefault("elle", {})
        if alan == "ozet":
            if geri or metin == (yr.get("ozet") or ""):
                elle.pop("ozet", None)
            else:
                elle["ozet"] = metin
        elif alan == "kolon":
            ad = str(anahtar or "")
            if ad not in (t.get("kolonlar") or []):
                raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (ks.gorunen_ad(tablo), ad))
            asil = next((c.get("yorum") or "" for c in yr.get("kolonlar") or [] if c.get("ad") == ad), "")
            ek, ky = elle.setdefault("kolon", {}), t.setdefault("kolon_yorum", {})
            if geri or not metin or metin == asil:
                ek.pop(ad, None)
                if asil:
                    ky[ad] = {"metin": asil, "elle": False}
                else:
                    ky.pop(ad, None)
            else:
                ek[ad] = metin
                ky[ad] = {"metin": metin, "elle": True}
        else:
            try:
                i = int(anahtar)
            except (TypeError, ValueError):
                i = -1
            maddeler = yr.get(alan) or []
            if not 0 <= i < len(maddeler):
                raise AdimHatasi("Düzenlenecek madde bulunamadı.")
            eb = elle.setdefault(alan, {})
            if geri or metin == maddeler[i]:
                eb.pop(str(i), None)
            else:
                eb[str(i)] = metin
        _elle_sadelestir(y)
    ks._guncelle(ks._klasor(durum), islev)


def not_alani(t):
    """Kullanicinin bu tabloya yazdigi yorumlar (eskiden yeniye): [{"no", "metin", "zaman"}]."""
    return [{"no": int(n.get("no") or 0), "metin": str(n.get("metin") or ""), "zaman": n.get("zaman") or 0}
            for n in (t.get("yorum_not") if isinstance(t, dict) and isinstance(t.get("yorum_not"), list) else [])
            if isinstance(n, dict) and n.get("metin")]


def not_yaz(durum, tablo, no, metin):
    """Kullanicinin kendi yorumu: no yok -> EKLER; no var -> o yorumu DEGISTIRIR; metin bos -> SILER. Doner: yorumun
    numarasi (silindiyse None)."""
    from fe_agent import kaynak_sayfa as ks
    metin = re.sub(r"\s+", " ", str(metin or "")).strip()[:NOT_EN_UZUN]
    sonuc = [None]

    def islev(veri):
        t = ks._tablo(veri, tablo)
        notlar = [n for n in (t.get("yorum_not") or []) if isinstance(n, dict) and n.get("metin")]
        if no in (None, ""):
            if not metin:
                raise AdimHatasi("Yorum boş.")
            if len(notlar) >= NOT_EN_COK:
                raise AdimHatasi("Bir tabloya en çok %d yorum yazılır." % NOT_EN_COK)
            sonuc[0] = max([int(n.get("no") or 0) for n in notlar] + [0]) + 1
            notlar.append({"no": sonuc[0], "metin": metin, "zaman": time.time()})
        else:
            try:
                hedef = int(no)
            except (TypeError, ValueError):
                raise AdimHatasi("Yorum bulunamadı.")
            if not any(int(n.get("no") or 0) == hedef for n in notlar):
                raise AdimHatasi("Yorum bulunamadı.")
            if metin:
                for n in notlar:
                    if int(n.get("no") or 0) == hedef:
                        n.update(metin=metin, zaman=time.time())
                sonuc[0] = hedef
            else:
                notlar = [n for n in notlar if int(n.get("no") or 0) != hedef]
        if notlar:
            t["yorum_not"] = notlar
        else:
            t.pop("yorum_not", None)
    ks._guncelle(ks._klasor(durum), islev)
    return sonuc[0]


def not_degisti(durum, tablo, esli=False):
    """KULLANICI YORUMUNU YAZDI / DEGISTIRDI / SILDI («Sizin Yorumunuz»): bu tablonun yorumu varsa dil modeli yorumu yeni
    bilgiyle KENDILIGINDEN yeniden yazar. Tablo TARANMAZ: kolon ozeti, tablonun tamamindaki sayim ve kirilimlar kayitli
    halleriyle kullanilir; yalniz dil modeline yeniden sorulur. Yorum isi SURUYORSA is bitince bir kez daha yurur.
    Doner: "basladi" | "sirada" | "" (yorum yok / kolon ozeti yok: yazilan ilk yorumda okunur)."""
    from fe_agent import kaynak_sayfa as ks
    try:
        klasor = ks._klasor(durum)
        t = ks._tablo(ks._oku(klasor), tablo)
        son = (t.get("yorumlar") or [None])[-1]
        with ks._KILIT:
            k = ks._ISLER.get((klasor, tablo, "yorum")) or {}
            if k.get("durum") == "calisiyor":
                k["yeniden"] = True
                return "sirada"
        if not son or not ozet_var(t):
            return ""
        return "basladi" if _baslat(klasor, durum, tablo, son.get("satir"), esli, kendiliginden=True) else ""
    except AdimHatasi:
        return ""


def bekleyen(t):
    """SON yorumdan SONRA kullanicinin yazdigi ve dil modelinin henuz OKUMADIGI yorum / duzeltme sayisi (bir sonraki «Dil
    Modeline Yorumlat»ta kesin bilgi olarak gidecekler). Yorum yoksa: kullanicinin yorum sayisi."""
    notlar = not_alani(t)
    son = (t.get("yorumlar") or [None])[-1]
    if not isinstance(son, dict):
        return len(notlar)
    elle = son.get("elle") if isinstance(son.get("elle"), dict) else {}
    gordu = son.get("gordu") if isinstance(son.get("gordu"), dict) else {}
    n = sum(1 for x in notlar if float(x.get("zaman") or 0) > float(son.get("zaman") or 0))
    n += 1 if isinstance(elle.get("ozet"), str) and elle.get("ozet") != son.get("gordu_ozet") else 0
    n += sum(len(elle[a]) for a, _b in BOLUMLER if isinstance(elle.get(a), dict))
    n += sum(1 for k, v in (elle.get("kolon") or {}).items() if gordu.get(k) != v)
    return n


def sayim_degisti(klasor, tablo, esli=False):
    """Kolonlar arasi bulgular tablonun TAMAMINDA sayildi (ks.iliski_say_baslat): yorum alinmissa ayni satir sayisiyla
    KENDILIGINDEN yenilenir (dil modeli iliskileri artik tablonun tamamindaki sayilarla yazar). Doner: baslatildi mi."""
    from fe_agent import kaynak_sayfa as ks
    try:
        t = ks._tablo(ks._oku(klasor), tablo)
    except AdimHatasi:
        return False
    son = (t.get("yorumlar") or [None])[-1]
    if not son or not ozet_var(t):
        return False
    try:
        return bool(_baslat(klasor, None, tablo, son.get("satir"), esli, kendiliginden=True))
    except AdimHatasi:
        return False


def _canli_iliski(t, il):
    """Yorumla saklanan bulgu kaydinin SAYFAYA giden hali: her bulguya kimligi ("anahtar": «Say» dugmesi bununla ister) ve
    yorumdan SONRA yapilmis tablonun-tamami sayimi islenir (yorum yenilenmeyi beklerken de ekranda guncel sayi gorunur)."""
    from fe_agent import kaynak_sayfa as ks
    if not isinstance(il, dict) or not isinstance(il.get("bulgular"), list):
        return None
    kayit = ks.iliski_tam_kaydi(t) if il.get("yontem") != "tamami" else {}
    cikti = dict(il, bulgular=[])
    for b in il["bulgular"]:
        if not isinstance(b, dict):
            continue
        b = dict(b, anahtar=ks.iliski_anahtari(b))
        tam = kayit.get(b["anahtar"])
        simdiki = (b.get("tam") or {}).get("durum")
        if isinstance(tam, dict) and tam.get("durum") == "sayildi":
            b["tam"] = {"durum": "sayildi", "bakilan": int(tam.get("bakilan") or 0), "uyan": int(tam.get("uyan") or 0), "neden": ""}
            if not cikti.get("tam_satir") and (t.get("iliski_tam") or {}).get("satir"):
                cikti["tam_satir"] = int(t["iliski_tam"]["satir"])
        elif isinstance(tam, dict) and tam.get("durum") == "sayilamadi" and simdiki != "sayildi":
            b["tam"] = {"durum": "sayilamadi", "bakilan": None, "uyan": None, "neden": str(tam.get("neden") or "")}
        cikti["bulgular"].append(b)
    return cikti


def alan_kaydi(t, klasor=None, tablo=None):
    """Sayfaya giden yorum (YALNIZ SONUNCUSU; liste bicimi korunur: bos ya da tek ogeli): [{"zaman", "satir", "aciklamali", "ozet": dayanagi | None, "yorum", "dayanak",
    "elle": kullanicinin duzeltmeleri, "kullanici": yorum yazilirken dil modeline verilen kullanici bilgisi sayisi,
    "iliski": kolonlar arasi bulgular ve dayanagi | None (bu ozellikten once yazilmis yorumda yok),
    "deger": kolonlarin kodun yazdigi degerleri (kolon_degerleri; klasor ve tablo verildiyse, guncel kolon ozetinden),
    "kirilim": dil modeli bu yorumu yazarken gordugu kirilimin zamani (0: gormedi)}]."""
    cikti = _alan_kaydi(t)
    if cikti and klasor and tablo and ozet_var(t):
        from fe_agent import kaynak_sayfa as ks
        y = (t.get("yorumlar") or [])[-1]
        try:
            dagilim = ks._dagilim_oku(klasor, tablo)
        except Exception:       # pylint: disable=broad-except
            dagilim = {}
        kolonlar = list(cikti[-1].get("kolon_tum") or []) or [o["ad"] for o in ((y.get("yorum") or {}).get("kolonlar") or []) if isinstance(o, dict) and o.get("ad")]
        try:
            cikti[-1]["deger"] = kolon_degerleri(t["ozet"], kolonlar, dagilim, set(y.get("kisisel") or []))
        except Exception:       # pylint: disable=broad-except
            cikti[-1]["deger"] = {}
    return cikti


def _alan_kaydi(t):
    return [{"zaman": y.get("zaman") or 0, "satir": int(y.get("satir") or 0), "aciklamali": bool(y.get("aciklama")),
             "ozet": y.get("ozet") if isinstance(y.get("ozet"), dict) else None, "yorum": y.get("yorum") or {},
             # dayanak "ozet": kolon analizi tablonun tamamindan (kolon ozeti); elle: kullanicinin duzeltmeleri (bkz. duzenle)
             "dayanak": y.get("dayanak") or "", "elle": y.get("elle") if isinstance(y.get("elle"), dict) else {},
             "kullanici": int(y.get("kullanici") or 0),
             # YORUMUN KAPSADIGI BUTUN KOLONLAR (sirali; kayittaki hukumlerden): dil modelinin yorum YAZMADIGI kolon da ekranda
             # satir olarak durur. hassas: degeri paylasilmayan kolonlar ve nedeni (bu ozellikten once yazilmis yorumda yok)
             "kolon_tum": [str(k_) for k_ in (y.get("hukum") if isinstance(y.get("hukum"), dict) else {})],
             "hassas": dict((str(k_), str(v_ or "")) for k_, v_ in (y.get("hassas") if isinstance(y.get("hassas"), dict)
                                                                    else dict((k0_, "kişisel veri") for k0_ in y.get("kisisel") or [])).items()),
             # satir secimi (bu ozellikten once yazilmis yorumda yok: ilk satirlar)
             "secim": y.get("secim") if isinstance(y.get("secim"), dict) else None,
             "kirilim": float(y.get("kirilim") or 0), "sayim_hata": str(y.get("sayim_hata") or ""),
             "iliski": _canli_iliski(t, y.get("iliski"))}
            for y in (t.get("yorumlar") or [])[-YORUM_EN_COK:] if isinstance(y, dict)]


# ---------------------------------------------------------------------------
# EXCEL: «Dil Modelinin Yorumu» blogunun ekrandaki hali (kullanicinin duzeltmeleri islenmis; cikardiklari yok).
# ---------------------------------------------------------------------------
EXCEL_BOLUM = (("iliskiler", "Kolonlar Arası İlişkiler"), ("hassas", "Hassas Bilgiler"), ("kalite", "Veri Kalitesi"),
               ("uretilebilir", "Modele Girecek Veri İçin Üretilebilecekler"))


def _excel_sayi(v):
    """Yazili sayi («1.234,5») -> sayi (Excel'de toplanabilsin); sayi degilse metnin kendisi, bossa None."""
    if v is None or v == "" or isinstance(v, (int, float)):
        return None if v == "" else v
    m = str(v).strip()
    if re.fullmatch(r"-?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?", m):
        return float(m.replace(".", "").replace(",", "."))
    return m


def excel_sayfalari(durum, tablo):
    """Son yorumun Excel sayfalari: [(ad, kolonlar, satirlar, yuzde sutunlari)]. Sayfalar: Kolonlar (tip, degerler, yorum), Kolon
    Değerleri (kategorik kolonlarin degerleri satir satir), Yorum (ozet ve maddeler), Bulgular, Kırılımlar. Ekranda gosterilmeyen
    hicbir sey yazilmaz: kisisel veri / kimlik kolonunun degerleri «Paylaşılmaz» kalir. Yorum yoksa AdimHatasi."""
    from fe_agent import kaynak_sayfa as ks
    from fe_agent.akis_durum import AdimHatasi
    klasor = ks._klasor(durum)
    t = ks._tablo(ks._oku(klasor), tablo)
    liste = alan_kaydi(t, klasor, tablo)
    if not liste:
        raise AdimHatasi("İndirilecek yorum yok. Önce «Dil Modeline Yorumlat» deyin.")
    y = liste[-1]
    yr, elle, deger = y["yorum"], y["elle"], y.get("deger") or {}
    tipler = dict((r["ad"], r.get("tip") or {}) for r in ks.kolonlar(durum, tablo))
    asil = dict((o["ad"], o.get("yorum") or "") for o in yr.get("kolonlar") or [] if isinstance(o, dict) and o.get("ad"))
    kodlu = set(o["ad"] for o in yr.get("kolonlar") or [] if isinstance(o, dict) and o.get("ad") and o.get("kod"))
    yazan_k = dict((o["ad"], o.get("yazan")) for o in yr.get("kolonlar") or [] if isinstance(o, dict) and o.get("ad"))
    yz = yr.get("yazan") if isinstance(yr.get("yazan"), dict) else {}
    kolonlar = list(y.get("kolon_tum") or []) or list(asil)
    duzelt = elle.get("kolon") if isinstance(elle.get("kolon"), dict) else {}
    s_kolon, s_deger = [], []
    for ad in kolonlar:
        d, tip = deger.get(ad) or {}, tipler.get(ad) or {}
        if d.get("gizli"):
            metin = "Paylaşılmaz"
        elif d.get("degerler"):
            metin = " · ".join(str(x[0]) for x in d["degerler"]) + (" · %s değer daha" % _binlik(d["kalan"]) if d.get("kalan") else "")
            s_deger += [[ad, x[0], x[1], x[2]] for x in d["degerler"]]
        elif d.get("olcu"):
            metin = " · ".join("%s: %s" % (a, v) for a, v in d["olcu"])
        elif len(d.get("aralik") or []) == 2:
            metin = "%s ile %s arası" % tuple(d["aralik"])
        else:
            metin = "Yok"
        yorum = duzelt.get(ad) or asil.get(ad) or ""
        s_kolon.append([ad, tip.get("basit") or "Yok", tip.get("detay") or "Yok", metin, yorum or "Yok",
                        "Elle düzenlendi" if duzelt.get(ad) else _YAZAN_AD.get(yazan_k.get(ad) or ("kod" if ad in kodlu else "model"), "Dil modeli") if yorum else "Yok"])

    desen = [(ad, re.compile(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(ad))) for ad in kolonlar]
    s_yorum, anilan = [], set()
    ozet = elle["ozet"] if isinstance(elle.get("ozet"), str) else yr.get("ozet") or ""
    if ozet:
        s_yorum.append(["Özet", "Tablo", ozet, "Elle düzenlendi" if isinstance(elle.get("ozet"), str) else _YAZAN_AD.get(yz.get("ozet"), "Dil modeli")])
    hassas = y.get("hassas") or {}
    for anahtar, baslik in EXCEL_BOLUM:
        eb = elle.get(anahtar) if isinstance(elle.get(anahtar), dict) else {}
        for i, m in enumerate(yr.get(anahtar) or []):
            elle_mi = isinstance(eb.get(str(i)), str)
            m = eb[str(i)] if elle_mi else str(m)
            if not m:               # (kullanici cikardi)
                continue
            gecen = [ad for ad, ds in desen if ds.search(m)]
            if anahtar == "hassas":
                anilan.update(gecen)
                if m.strip() in gecen and hassas.get(m.strip()):        # (dil modeli yalniz kolon adini yazdi: nedeni kod yazar)
                    m = hassas[m.strip()]
            s_yorum.append([baslik, ", ".join(gecen) or "Yok", m, "Elle düzenlendi" if elle_mi else _YAZAN_AD.get((yz.get("bolum") or {}).get(anahtar), "Dil modeli")])
        if anahtar == "hassas":
            s_yorum += [[baslik, ad, neden or "Yok", "Kod"] for ad, neden in hassas.items() if ad not in anilan and ad in kolonlar]

    s_bulgu, il = [], y.get("iliski") or {}
    for b in il.get("bulgular") or []:
        tam = b.get("tam") or ({"durum": "sayildi", "bakilan": b.get("bakilan"), "uyan": b.get("uyan")} if il.get("yontem") == "tamami" else {})
        sayildi = tam.get("durum") == "sayildi"
        bakilan, uyan = [int((tam if sayildi else b).get(a) or 0) for a in ("bakilan", "uyan")]
        s_bulgu.append([b.get("ad") or "", b.get("gosterim") or ", ".join(b.get("kolonlar") or []),
                        "Tablonun tamamı" if sayildi else "Sayılamadı: Seçilen satırlar" if tam.get("durum") == "sayilamadi" else "Seçilen satırlar",
                        bakilan, uyan, max(0, bakilan - uyan), (float(uyan) / bakilan) if bakilan else None])

    s_bulgu.sort(key=lambda r: (2, 0) if not r[3] else (0, 0) if not r[5] else (1, r[5]))
    sayfalar = [("Kolonlar", ["Kolon", "Basit Tip", "Detaylı Tip", "Değerler", "Yorum", "Yazan"], s_kolon)]
    if s_deger:
        sayfalar.append(("Kolon Değerleri", ["Kolon", "Değer", "Satır", "Pay"], s_deger, (3,)))
    if s_yorum:
        sayfalar.append(("Tablo Yorumu", ["Bölüm", "Kolon", "Metin", "Yazan"], s_yorum))
    if s_bulgu:
        sayfalar.append(("Bulgular", ["İlişki", "Kolonlar", "Kapsam", "Bakılan Satır", "Uyan Satır", "Uymayan Satır", "Oran"], s_bulgu, (6,)))
        # KOLON × KOLON: butun kolon ciftleri (hucrede o ciftin bulgulari; bulgu yoksa «Yok»)
        mk = [str(k_) for k_ in kolonlar][:int(il.get("kolon") or 0) or 60]
        if len(mk) >= 2:
            cift = {}
            for b in il.get("bulgular") or []:
                kl = [str(k_) for k_ in b.get("kolonlar") or []]
                for x_ in kl[1:]:
                    for p_, q_ in ((kl[0], x_), (x_, kl[0])):
                        if b.get("ad") and b["ad"] not in cift.setdefault((p_, q_), []):
                            cift[(p_, q_)].append(b["ad"])
            sayfalar.append(("Kolon x Kolon", ["Kolon"] + mk,
                             [[p_] + ["" if p_ == q_ else (", ".join(cift.get((p_, q_)) or []) or "Yok") for q_ in mk] for p_ in mk]))
    kr = ks.kirilim_kaydi(klasor, t, tablo)
    if kr:
        hedef, olcu = kr.get("hedef") or None, list(kr.get("olcu") or [])
        basliklar = ["Kırılım Kolonu", "Değer", "Satır", "Pay"] + (["%s = %s Oranı" % (hedef["kolon"], hedef["deger"])] if hedef else [])
        for k in olcu:
            basliklar += ["%s %s" % (k, a) for a in ("Dolu Satır", "Toplam", "Ortalama", "En Küçük", "En Büyük")]

        def satir(kolon, ad, n, pay, h, ol):
            r = [kolon, ad, n, pay] + ([h] if hedef else [])
            for i in range(len(olcu)):
                o = list((ol or [])[i] or []) if i < len(ol or []) else []
                r += [_excel_sayi(v) for v in (o + [None] * 5)[:5]]
            return r
        s_kir = [satir("Tablonun tamamı", "Hepsi", kr.get("satir"), 1.0, (hedef or {}).get("oran"), kr.get("toplam"))]
        for b in kr["boyut"]:
            s_kir += [satir(b.get("kolon"), "Boş" if d.get("deger") is None else d["deger"], d.get("satir"), d.get("pay"), d.get("hedef"), d.get("olcu"))
                      for d in b.get("degerler") or []]
        sayfalar.append(("Kırılımlar", basliklar, s_kir, (3, 4) if hedef else (3,)))
    return sayfalar


def excel(durum, tablo):
    """Son yorumun .xlsx baytlari (bkz. excel_sayfalari)."""
    from fe_agent import xlsx_yaz
    return xlsx_yaz.sayfalar_xlsx(excel_sayfalari(durum, tablo))
