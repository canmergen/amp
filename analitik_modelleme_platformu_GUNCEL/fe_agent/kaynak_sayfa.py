# -*- coding: utf-8 -*-
"""fe_agent/kaynak_sayfa.py - 01.1 «Kaynak Tablolar Mevcut» SAYFASI (arka uc).

Baz tablo birden cok kaynak tablodan kurulacaksa kullanici tablolari bu
sayfada toplar. Sayfa adim adim buyuyecek (gozlem araligi, birlestirme,
hedef, onizleme); BU SURUMDE olanlar:

  1. KAYNAKLAR      : tablo ekleme / cikarma. Kaynak ya bir Dataiku veri setidir ya da veritabani
     SUNUCUSUNDAKI bir tablodur (veri seti olarak tanimli olmayan SEMA.TABLO; fe_agent/sunucu_tablo.py:
     baglanti uzerinden yalniz SELECT ile okunur, akista hicbir sey olusturulmaz).
  2. ILK SATIRLAR   : tablo eklenince ILK 20 SATIRI gosterilir (Dataiku'nun
     kendi goruntulemesi gibi: tablo bastan sona OKUNMAZ, yalniz ilk satirlar
     cekilir). Satirlar kaydedilmez; sayfa acildikca yeniden okunur.
  3. KOLON OZETI    : TABLONUN TAMAMINDAN (fe_agent/tam_ozet.py; arka planda, taslaga yazilir). Kolonlar turune gore:
     surekli sayisal (en kucuk / buyuk, yuzdelikler, ortalama, standart sapma, sifir / negatif orani), KATEGORIK
     (en cok 250 farkli deger; tam sayi kodlari dahil; butun degerleri ve oranlari istenince gorulur), metin
     (uzunluklar, ortalama kelime, metin turu: serbest metin dil isleme adayidir) ve tarih.
  4. KOLON ACIKLAMALARI (tablo basina):
       - tablonun ayri bir sozlugu varsa secilir, aciklamalar oradan dolar. Sozluk bir Dataiku veri seti ya da
         projedeki bir KLASORDE duran .xlsx / .csv dosyasi olabilir (fe_agent/xlsx_oku.py),
       - sozlukteki metin AYRI tutulur ve hep gorunur; yaninda ACIKLAMA: dil modelinin sozlugu esas alip
         duzenledigi metin ya da (sozluk yoksa / gecersizse) kendi yorumu. Kullanici kolona NOT yazip o kolonu
         tek basina yeniden yazdirir (notlar birikir), begenince ONAYLAR. Onayliya dil modeli ve sozluk dokunmaz,
       - her kolonun aciklamasi ELLE yazilabilir / duzeltilebilir,
       - aciklamasi olmayan kolonlari DIL MODELI yazar (istenirse).
     Oncelik: elle > sozluk > dil modeli. Kaynak her satirda gorunur.

TABLONUN TAMAMINA DOKUNAN TEK IS KOLON OZETIDIR. Sunucu tablosunda (ve SQL tablosuna dayanan veri setinde) toplamlar
VERITABANINDA hesaplanir; satirlar webapp'e cekilmez. Diger veri setlerinde tablo parca parca okunur (bellekte
tutulmaz). Ozet isleri sirayla calisir ve durdurulabilir. Ilk satirlar ve dil modelinin kolon profili yine tablonun
ilk satirlarindan cikar.

Dil modeli yalniz aciklama METNI yazar. Girdisi kolon adi ve tablonun ilk
satirlarindan TURETILMIS ozet (tip, bos orani, ornek); kimlik benzeri ve
kisisel veri kolonlarinin ornek degerleri gitmez (sozluk.profil_cikar).

TABLO HAFIZASI (calismalar arasi, kalici)
  Bir tablonun ACIKLAMASI, SOZLUK SECIMI ve KOLON ACIKLAMALARI (en son haliyle)
  calismadan bagimsiz olarak da saklanir: /kaynak_tablolar/<TABLO>/aciklamalar_ve_roller.json
  Ayni tablo BASKA bir calismada (yeni oturumda) eklenince bunlar kendiliginden
  gelir. Her degisiklikte guncellenir; tablo sayfadan cikarilinca SILINMEZ.
  Anahtar: Dataiku veri setinde adi, sunucu tablosunda SEMA.TABLO (baglantidan bagimsiz).

KAYIT: calismanin klasorunde kaynak_sayfa.json (taslak; sayfa kapatilip acilinca
kaldigi yerden surer). Dil modeli isi arka planda calisir; sayfa durumu yoklar.
"""

import copy
import json
import re
import threading
import time

from fe_agent import duzenleme
from fe_agent import hafiza_duzeni
from fe_agent import hazirlik
from fe_agent import metin_tema
from fe_agent import on_filtre
from fe_agent import sunucu_tablo
from fe_agent import tablo_izi
from fe_agent import tablo_yorum
from fe_agent.akis_durum import AdimHatasi, _dataset_var_mi, _df_oku, metin_yaz

DOSYA = "kaynak_sayfa.json"
SURUM = 1
ACIKLAMA_EN_UZUN = 600

ONIZLEME_SATIR = 20          # tablo eklenince gosterilen satir
ONIZLEME_SECENEK = (20, 100, 500, 1000)     # «İlk N Satır»da secilebilen satir sayilari (tablo yine bastan sona okunmaz)
ONIZLEME_HUCRE_EN_UZUN = 2000   # hucre degeri TAM gosterilir; yalniz bundan uzun metin (cok buyuk serbest metin) kisalir
# KOLON OZETI: TABLONUN TAMAMINDAN hesaplanir (fe_agent/tam_ozet.py): sunucu tablosunda ve SQL tablosuna dayanan veri
# setinde toplamlar veritabaninda; diger veri setlerinde tablo parca parca okunarak. Kolonlar turune gore ozetlenir:
# surekli sayisal, KATEGORIK (en cok 250 farkli deger; tam sayi kodlari dahil; butun degerleri ve satir sayilari
# ayri dosyada saklanir), metin (serbest metin / kimlik benzeri / kisisel veri / kisa metin) ve tarih.
ONERI_SATIR = 10000          # dil modelinin kolon profili, kolon tipi ve kisisel veri denetimi icin okunan ilk satir
OZET_SURUM = 3               # ozetin ICERIGI degisince artar: eski surumle hesaplanan ozet bir kez yeniden hesaplanir
OZET_DEGER_EN_UZUN = 40
# Dataiku sema tipi -> ekranda gorunen tip
_TIP_ADI = {"string": "metin", "bigint": "tam sayı", "int": "tam sayı", "smallint": "tam sayı", "tinyint": "tam sayı",
            "double": "ondalıklı", "float": "ondalıklı", "decimal": "ondalıklı", "boolean": "mantıksal",
            "date": "tarih", "dateonly": "tarih", "datetimenotz": "tarih"}
# "iyilestirme": dil modelinin SOZLUKTEKI tanimi esas alarak yazdigi metin; "dil modeli": sozluk yokken kendi yorumu
KAYNAK_ADI = {"elle": "Elle", "sozluk": "Sözlük", "dil modeli": "Dil modeli", "iyilestirme": "Sözlük + dil modeli",
              "kural": "Kural",           # kural: SADE tabloda kuralla turetilen kolonun kodla yazilan tanimi
              "tablo": "Başka tablo"}     # tablo: sayfadaki BASKA bir tablonun ayni adli kolonundan getirilen aciklama
# ---------------------------------------------------------------------------
# KOLON ACIKLAMASI ZORUNLUDUR: «KULLANDIGIN HER KOLON ACIKLANMIS OLSUN». Calisilan her kolonun (yeni kolonlar dahil)
# durumu kodla belirlenir (aciklama_durumu):
#   ""         ACIKLANMIS: metin gecerli (yer tutucu, kolon adinin tekrari, yalniz sayi, cok kisa DEGIL) ve ya ONAYLI ya da
#              kaynagi onaysiz da sayilanlardan (sozluk: sozlukteki tanim; kural: yeni kolonun kodla yazilan tanimi; elle:
#              kullanicinin yazdigi).
#   "yok"      aciklama yok
#   "gecersiz" metin aciklama niteliginde degil (_sozluk_metin_sinama)
#   "onay"     dil modelinin yazdigi ya da baska tablodan getirilen metin ONAY BEKLIYOR (onaylanmamis oneri sayilmaz)
# IKI KAPI: (1) «Tanımlar» blogu eksik kolon varken ONAYLANAMAZ (blok_onay_kaydet; «Şimdilik Geç» onaysiz ilerletir);
# (2) BAZ TABLO, baz tabloya giren ya da bir degiskenin girdisi olan kolonlardan biri eksikken OLUSTURULMAZ
# (baz_tarif.aciklama_denetimi; kesin engel). Bilinmeyen kolonun yeri «Çalışılacak Kolonlar»dan cikarilmaktir.
# Sozluge (veriye) DOKUNULMAZ: aciklamalar taslakta ve kalici hafizada tutulur.
# ---------------------------------------------------------------------------
ACIKLAMA_ONAYSIZ = ("sozluk", "kural", "elle")
ACIKLAMA_NEDEN = {"yok": "Açıklama yok", "gecersiz": "Açıklama geçersiz", "onay": "Onay bekliyor"}
ACIKLAMA_EKSIK_EN_COK = 60       # sayfaya adi giden en cok eksik kolon
NOT_EN_COK = 8               # bir kolon icin tutulan kullanici notu (dil modeline)
NOT_EN_UZUN = 1000           # (kullanici rahat yazabilsin; dil modeline tamami gider)
TABLO_ACIKLAMA_EN_UZUN = 1500   # tablo aciklamasi (dil modeli yazar)
TABLO_NOT_EN_COK = 12           # tablo icin kullanicinin dil modeline yazdiklari
TABLO_NOT_EN_UZUN = 4000
TABLO_SURUM = 2                 # 2: aciklamayi dil modeli yazar, kullanici onaylar (1: kullanici elle yaziyordu)
# SOZLUK DOSYASI: sozluk bir Dataiku veri seti olabilecegi gibi projedeki bir KLASORDE duran .xlsx / .csv de olabilir.
# Taslakta adi "dosya:<KLASOR>/<yol>"; ekranda "<KLASOR>/<yol>".
DOSYA_ON_EK = "dosya:"
SOZLUK_UZANTILARI = (".xlsx", ".csv")
SOZLUK_DOSYA_OMRU_SN = 120.0
_SOZLUK_DOSYA = {"zaman": 0.0, "liste": None}

_KILIT = threading.RLock()
_BELLEK = {}                # yol -> veri (dosya yazilamasa da ayni surecte gecerli)
_ISLER = {}                 # (klasor, tablo, tur) -> {"durum", "hata", "bas", "bit"}


# ===========================================================================
# KAYIT
# ===========================================================================
def _klasor(durum):
    from fe_agent.akis_faz01 import amp_klasor_adi
    return str(amp_klasor_adi(durum)).strip("/")


def _yol(klasor):
    return "/%s/%s" % (klasor, DOSYA)


def _oku(klasor):
    """Taslagin KOPYASI (cagiran degistirip _yaz ile kaydeder)."""
    yol = _yol(klasor)
    with _KILIT:
        if yol not in _BELLEK:
            veri = None
            try:
                from fe_agent import spark_is
                from fe_agent.akis_durum import _folder
                veri = spark_is.json_oku(_folder(), yol)
            except Exception:           # pylint: disable=broad-except
                veri = None
            _BELLEK[yol] = veri if isinstance(veri, dict) and veri.get("tablo") is not None \
                else {"surum": SURUM, "tablolar": [], "tablo": {}}
            while len(_BELLEK) > 8:
                _BELLEK.pop(next(iter(_BELLEK)))
        return copy.deepcopy(_BELLEK[yol])


def _yaz(klasor, veri):
    yol = _yol(klasor)
    with _KILIT:
        _BELLEK[yol] = copy.deepcopy(veri)
        metin_yaz(yol, json.dumps(veri, ensure_ascii=False, default=str))
        hafiza_esle(veri)


# ===========================================================================
# TABLO HAFIZASI (calismalar arasi)
# ===========================================================================
_HAFIZA_YAZILAN = {}        # anahtar -> son yazilan kayit (degismediyse yeniden yazilmaz)


def hafiza_anahtari(ad):
    """Tablonun hafiza anahtari: sunucu tablosunda SEMA.TABLO (hangi baglantidan eklenirse eklensin ayni)."""
    return gorunen_ad(ad).upper() if sunucu_tablo.sunucu_mu(ad) else str(ad)


def _hafiza_yolu(anahtar):
    """Tablonun aciklamalari ve rolleri: /kaynak_tablolar/<TABLO>/aciklamalar_ve_roller.json."""
    return hafiza_duzeni.tablo_dosyasi(anahtar, hafiza_duzeni.TABLO_ACIKLAMA)


def _hafiza_dosya_oku(yol):
    try:
        from fe_agent import spark_is
        from fe_agent.akis_durum import _folder
        return spark_is.json_oku(_folder(), yol)
    except Exception:           # pylint: disable=broad-except
        return None


def _hafiza_dosya_yaz(yol, metin):
    return bool(metin_yaz(yol, metin))


def _hafiza_dosya_sil(yol):
    try:
        from fe_agent.akis_durum import _folder
        _folder().delete_path(yol)
        return True
    except Exception:           # pylint: disable=broad-except
        return False


def hafiza_oku(ad):
    """Tablonun kalici kaydi: {"sozluk", "tablo_aciklama", "aciklama": {kolon: {"metin", "kaynak"}}, "zaman"}; yoksa None."""
    kayit = _hafiza_dosya_oku(_hafiza_yolu(hafiza_anahtari(ad)))
    return kayit if isinstance(kayit, dict) and isinstance(kayit.get("aciklama"), dict) else None


def hafiza_esle(veri):
    """Sayfadaki her tablonun aciklamasini, sozluk secimini ve kolon aciklamalarini kalici hafizaya yazar (yalniz
    degisen tablo yazilir). Tabloda artik olmayan kolonlarin eski aciklamalari hafizada KALIR."""
    for ad in veri.get("tablolar") or []:
        t = (veri.get("tablo") or {}).get(ad)
        if not t:
            continue
        anahtar = hafiza_anahtari(ad)
        with _KILIT:
            eski = _HAFIZA_YAZILAN.get(anahtar)
        if eski is None:
            eski = hafiza_oku(ad) or {}
        simdiki = set(t.get("kolonlar") or [])
        def kalan(alan):        # tabloda artik olmayan kolonlarin eski kaydi korunur
            return {k: v for k, v in (eski.get(alan) or {}).items() if k not in simdiki}
        aciklama = kalan("aciklama")
        for k, v in (t.get("aciklama") or {}).items():
            if v.get("metin"):
                aciklama[k] = {"metin": v["metin"], "kaynak": v.get("kaynak") or "elle", "onay": bool(v.get("onay"))}
        sozluk_metin = dict(kalan("sozluk_metin"), **{k: v for k, v in (t.get("sozluk_metin") or {}).items() if v})
        notlar = dict(kalan("notlar"), **{k: list(v) for k, v in (t.get("notlar") or {}).items() if v})
        if t.get("tablo_surum") != TABLO_SURUM:
            t = dict(t)
            _tablo_gocur(t)     # onceki surumde elle yazilmis tablo aciklamasi: hafizaya not olarak gecer
        kayit = {"ad": anahtar, "sozluk": t.get("sozluk") or "", "tablo_aciklama": t.get("tablo_aciklama") or "",
                 "tablo_onay": bool(t.get("tablo_onay")) and bool(t.get("tablo_aciklama")),
                 "tablo_notlar": list(t.get("tablo_notlar") or []), "tablo_surum": TABLO_SURUM,
                 "aciklama": aciklama, "sozluk_metin": sozluk_metin, "notlar": notlar, "sozluk_bilgi": t.get("sozluk_bilgi") or None,
                 "roller": {k: v for k, v in roller(t).items() if v["kolonlar"] or v["yok"]},     # donem / segment / tekil kimlik / hedef
                 "kolon_secim": {k: kolon_secim(t)[k] for k in ("mod", "kolonlar")} if kolon_secim(t)["mod"] != "hepsi" else {}}
        alanlar = ("sozluk", "tablo_aciklama", "tablo_onay", "tablo_notlar", "tablo_surum", "aciklama", "sozluk_metin", "notlar", "sozluk_bilgi", "roller", "kolon_secim")
        if {k: eski.get(k) or (None if k == "sozluk_bilgi" else type(kayit[k])()) for k in alanlar} == {k: kayit[k] for k in alanlar}:
            continue
        if not eski and not (kayit["sozluk"] or kayit["tablo_aciklama"] or kayit["tablo_notlar"] or aciklama or kayit["roller"]):
            continue            # hic bir sey yazilmamis yeni tablo: bos kayit olusturulmaz
        if _hafiza_dosya_yaz(_hafiza_yolu(anahtar), json.dumps(dict(kayit, zaman=time.time()), ensure_ascii=False)):
            with _KILIT:
                _HAFIZA_YAZILAN[anahtar] = kayit


def _guncelle(klasor, islev):
    """Taslagi kilit altinda okur, islev(veri) ile degistirir, yazar. Doner: islevin donusu."""
    with _KILIT:
        veri = _oku(klasor)
        cikti = islev(veri)
        _yaz(klasor, veri)
        return cikti


def _satir_oku(ad, limit, onbellek=True):
    """Tablonun ILK `limit` satiri: Dataiku veri seti ya da sunucu tablosu (ikisi de bastan sona okunmaz).
    onbellek=False: okunan satirlar bellekte TUTULMAZ (kolon ozetinin buyuk okumasi icin)."""
    if sunucu_tablo.sunucu_mu(ad):
        return sunucu_tablo.oku(ad, limit, onbellek=onbellek)
    return _df_oku(ad, limit=limit, onbellek=onbellek)


def _tablo(veri, tablo):
    t = (veri.get("tablo") or {}).get(tablo)
    if t is None:
        raise AdimHatasi("«%s» tablosu sayfada yok." % tablo)
    return t


# ===========================================================================
# TABLO EKLEME / CIKARMA
# ===========================================================================
def tablo_ekle(durum, ad):
    ad = str(ad or "").strip()
    if not ad:
        raise AdimHatasi("Eklenecek tabloyu seçin.")
    klasor = _klasor(durum)
    bas = None
    if sunucu_tablo.sunucu_mu(ad):
        sunucu_tablo.ad_coz(ad)                                 # bicim denetimi (arama sonucundan gelen ad)
    elif not _dataset_var_mi(ad):
        # Dataiku veri seti degil: SEMA.TABLO yazildiysa veritabani sunucusunda aranir (bilinen baglantilarda).
        sema, tablo = sunucu_tablo.sema_tablo(ad)
        if not sema:
            raise AdimHatasi("«%s» veri setine erişemedim; adını kontrol edin. Veritabanı sunucusundaki bir tablo "
                             "için ŞEMA.TABLO biçiminde yazın." % ad)
        ad, bas = sunucu_tablo.bul(sema, tablo, ONIZLEME_SATIR)
    if ad in (_oku(klasor).get("tablolar") or []):
        raise AdimHatasi("«%s» zaten eklendi." % gorunen_ad(ad))
    if bas is None:
        try:
            bas = _satir_oku(ad, ONIZLEME_SATIR)
        except AdimHatasi:
            raise
        except Exception as e:      # pylint: disable=broad-except
            raise AdimHatasi("«%s» tablosu okunamadı: %s" % (gorunen_ad(ad), str(e)[:160]))
    kolonlar = [str(c) for c in bas.columns]
    if not kolonlar:
        raise AdimHatasi("«%s» tablosunda kolon yok." % gorunen_ad(ad))
    turler = _tipler(ad, bas)

    # TABLO HAFIZASI: bu tablo daha once (baska bir calismada da olabilir) aciklandiysa en son hali geri gelir
    hafiza = hafiza_oku(ad)

    def islev(veri):
        veri.setdefault("tablolar", []).append(ad)
        t = veri.setdefault("tablo", {})[ad] = {"kolonlar": kolonlar, "tur": turler, "sozluk": "", "aciklama": {},
                                                "tablo_aciklama": "", "tablo_onay": False, "tablo_notlar": [],
                                                "tablo_surum": TABLO_SURUM}
        if hafiza:
            t["sozluk"] = str(hafiza.get("sozluk") or "")
            if hafiza.get("tablo_surum") == TABLO_SURUM:
                t["tablo_aciklama"] = re.sub(r"\s+", " ", str(hafiza.get("tablo_aciklama") or "")).strip()[:TABLO_ACIKLAMA_EN_UZUN]
                t["tablo_onay"] = bool(hafiza.get("tablo_onay")) and bool(t["tablo_aciklama"])
                t["tablo_notlar"] = [str(n)[:TABLO_NOT_EN_UZUN] for n in (hafiza.get("tablo_notlar") or []) if n][-TABLO_NOT_EN_COK:]
            elif _temiz_metin(hafiza.get("tablo_aciklama")):
                # onceki surumde ELLE yazilmis tablo aciklamasi: dil modeline yazilan ilk not sayilir
                t["tablo_notlar"] = [_temiz_metin(hafiza.get("tablo_aciklama"))[:TABLO_NOT_EN_UZUN]]
            for k in kolonlar:
                v = hafiza["aciklama"].get(k)
                if isinstance(v, dict) and v.get("metin"):
                    t["aciklama"][k] = {"metin": _temiz_metin(v["metin"]), "kaynak": v.get("kaynak") if v.get("kaynak") in KAYNAK_ADI else "elle",
                                        "onay": bool(v.get("onay"))}
            t["sozluk_metin"] = {k: _temiz_metin(v) for k, v in (hafiza.get("sozluk_metin") or {}).items() if k in kolonlar and v}
            t["notlar"] = {k: [_temiz_metin(n)[:NOT_EN_UZUN] for n in v][-NOT_EN_COK:] for k, v in (hafiza.get("notlar") or {}).items()
                           if k in kolonlar and isinstance(v, list) and v}
            if isinstance(hafiza.get("sozluk_bilgi"), dict):
                t["sozluk_bilgi"] = hafiza["sozluk_bilgi"]
            if isinstance(hafiza.get("roller"), dict) and hafiza["roller"]:
                t["roller"] = hafiza["roller"]          # (kolonlar okunurken dogrulanir: roller)
            hs = hafiza.get("kolon_secim") if isinstance(hafiza.get("kolon_secim"), dict) else {}
            if hs.get("mod") in ("tut", "cikar"):      # kolon secimi tabloya aittir: baska calismada da ayni kolonlarla gelir
                secim = {"mod": hs["mod"], "kolonlar": [k for k in kolonlar if k in set(hs.get("kolonlar") or [])]}
                kalan = _etkin_kolonlar(kolonlar, secim)
                if kalan and secim["kolonlar"]:
                    t["tum_kolonlar"], t["kolon_secim"], t["kolonlar"] = list(kolonlar), secim, kalan
            if t["aciklama"] or t["sozluk"] or t["tablo_aciklama"] or t["tablo_notlar"]:
                t["hafizadan"] = {"kolon": len(t["aciklama"]), "zaman": hafiza.get("zaman") or 0}
    _guncelle(klasor, islev)
    return ad, _onizleme_kur(bas)


# TABLONUN ROLLERI: kullanici tablo aciklamasiyla birlikte tablonun DONEM, SEGMENT, TEKIL KIMLIK ve HEDEF kolonlarini
# soyler (ya da «yok» der: o bilgi sonradan olusturulacak). Kolon ozeti (buyuk tabloda Spark isi ve orneklem) ancak tablo
# aciklamasi yazildiktan ve dort rol de cevaplandiktan sonra, kullanici baslatinca hesaplanir.
# SEGMENT ile KIRILIM AYRI rollerdir:
#   segment : bir kimlikte TEK deger tasir (or. musteri tipi). Baz tabloya AYNEN tasinir, degerleri icin ayri degisken uretilmez.
#   kirilim : ayni kimlikte BIRDEN COK deger alir (or. islem turu). HER DEGERI icin ayri degiskenler uretilir (baz tablo adayinda
#             «ana kırılım» olur); kolonun kendisi baz tabloda kalmaz. Bir kolon iki rolde birden olamaz (roller_kaydet).
# Hangisinin dogru oldugunu KOD OLCER (kimlik ici profil: kolon kimlik icinde sabit mi); rol olcume uymuyorsa sayfada sari uyari
# cikar (rol_uyarilari), rol kendiliginden DEGISMEZ.
ROLLER = (("kimlik", "Tekil Kimlik"), ("hedef", "Hedef"), ("donem", "Dönem"), ("segment", "Segment"), ("kirilim", "Kırılım"))     # (sira: akistaki gibi)
ROL_KOLON_EN_COK = {"donem": 6, "segment": 6, "kirilim": 6, "kimlik": 6, "hedef": 6}      # her rolde birden cok kolon secilebilir
ROL_IPUCU = {"segment": "Bir kimlikte tek değer taşıyan kolon (ör. müşteri tipi). Baz tabloya aynen taşınır",
             "kirilim": "Aynı kimlikte birden çok değer alan kolon (ör. işlem türü). Her değeri için ayrı değişkenler üretilir, kolonun kendisi baz tabloda kalmaz"}
# KOLON SECIMI (tablonun KONFIGURASYONU): tablonun hangi kolonlariyla calisilacagi. "hepsi": butun kolonlar; "tut": yalniz
# secilenler kalir; "cikar": secilenler cikarilir. Secim t["kolonlar"]i (calisilan kolonlar) belirler: ilk satirlar,
# kolon ozeti (cikarilan kolon HESAPLANMAZ), kolon aciklamalari, orneklem veri seti ve adimlar yalniz bunlari gorur.
# Tablonun butun kolonlari t["tum_kolonlar"]da durur (secim sonradan degistirilebilir).
SECIM_MODLARI = {"hepsi": "Bütün kolonlar kalsın", "tut": "Yalnız seçtiklerim kalsın", "cikar": "Seçtiklerim çıkarılsın"}


def turet_adlari(t):
    """Tablonun YENI (turetilen) kolonlarinin adlari (fe_agent/duzenleme.py; t["sade_turet"])."""
    return [str(x["ad"]) for x in (t.get("sade_turet") or []) if isinstance(x, dict) and x.get("ad")]


def _tum_kolonlar(t):
    """Tablonun KAYNAK (veri setinde duran) kolonlari; yeni kolonlar HARIC."""
    yeni = set(turet_adlari(t))
    return [k for k in (t.get("tum_kolonlar") or t.get("kolonlar") or []) if k not in yeni]


def butun_kolonlar(t):
    """Kaynak kolonlar + yeni kolonlar: on filtrenin ve rollerin bakabildigi kolonlar."""
    return _tum_kolonlar(t) + turet_adlari(t)


def _calisilan_kur(t, kaynak=None):
    """t["kolonlar"] = secime gore kalan KAYNAK kolonlar + YENI kolonlar (yeni kolon her zaman calisilan kolondur; kolon
    seciminde yer almaz). kaynak: kaynak kolonlar (verilmezse simdiki kayittan). Yeni kolon VARSA kaynak kolonlar
    t["tum_kolonlar"]a da yazilir (t["kolonlar"] artik yeni kolonlari da tasidigi icin kaynak liste ayri durmali)."""
    kaynak = list(kaynak if kaynak is not None else _tum_kolonlar(t))
    yeni = turet_adlari(t)
    if yeni or t.get("tum_kolonlar"):
        t["tum_kolonlar"] = kaynak
    t["kolonlar"] = _etkin_kolonlar(kaynak, t.get("kolon_secim")) + yeni


def _etkin_kolonlar(tum, secim):
    """Secime gore kalan kolonlar (tablodaki sirayla)."""
    secim = secim if isinstance(secim, dict) else {}
    secili = set(str(k) for k in secim.get("kolonlar") or [])
    if secim.get("mod") == "tut":
        return [k for k in tum if k in secili]
    if secim.get("mod") == "cikar":
        return [k for k in tum if k not in secili]
    return list(tum)


def kolon_secim(t):
    """Sayfaya giden secim: {"mod", "kolonlar": secilenler, "tum": butun kolonlar, "durum": KULLANILAN / CIKARILAN
    KOLONLAR tablosu ([{"ad", "tur", "kullaniliyor", "roller": [rol adlari]}], tablodaki sirayla), "kullanilan",
    "cikarilan": sayilari}."""
    tum = _tum_kolonlar(t)
    secim = t.get("kolon_secim") if isinstance(t.get("kolon_secim"), dict) else {}
    mod = secim.get("mod") if secim.get("mod") in SECIM_MODLARI else "hepsi"
    secili = [k for k in tum if mod != "hepsi" and k in set(secim.get("kolonlar") or [])]
    kalan = set(_etkin_kolonlar(tum, {"mod": mod, "kolonlar": secili}))
    r, turler = roller(t), t.get("tur") or {}
    durum = [{"ad": k, "tur": turler.get(k, ""), "kullaniliyor": k in kalan, "roller": [ad for kod, ad in ROLLER if k in r[kod]["kolonlar"]]} for k in tum]
    return {"mod": mod, "kolonlar": secili, "tum": tum, "durum": durum, "kullanilan": len(kalan), "cikarilan": len(tum) - len(kalan)}


def kolon_secim_kaydet(durum, tablo, mod, kolonlar):
    """Kolon secimini kaydeder ve calisilan kolonlari gunceller. ROL OLARAK SECILI KOLON HER ZAMAN KALIR: «yalniz
    sectiklerim kalsin» (tut) turunde listede olmasa da kendiliginden eklenir (yoksa ilk tiklamada, tek kolon secilmisken, rol
    kolonlari cikmis sayilir ve secim hic yapilamazdi); «sectiklerim cikarilsin» (cikar) turunde cikarilmak istenirse reddedilir."""
    klasor = _klasor(durum)
    mod = str(mod or "hepsi")
    if mod not in SECIM_MODLARI:
        raise AdimHatasi("Kolon seçimi türü geçersiz.")

    def islev(veri):
        t = _tablo(veri, tablo)
        tum = _tum_kolonlar(t)
        secili = []
        for k in (kolonlar or []) if mod != "hepsi" else []:
            if str(k) not in tum:
                raise AdimHatasi("«%s» kolonu tabloda yok." % str(k)[:60])
            if str(k) not in secili:
                secili.append(str(k))
        if mod != "hepsi" and not secili:
            raise AdimHatasi("En az bir kolon seçin ya da «%s» seçeneğini kullanın." % SECIM_MODLARI["hepsi"])
        if mod == "tut":
            secili += [k for kod, _ad in ROLLER for k in roller(t)[kod]["kolonlar"] if k in tum and k not in secili]
        secim = {"mod": mod, "kolonlar": [k for k in tum if k in secili]}
        kalan = _etkin_kolonlar(tum, secim)
        if not kalan:
            raise AdimHatasi("En az bir kolon kalmalı.")
        r = roller(t)
        for kod, ad in ROLLER:
            for k in r[kod]["kolonlar"]:
                if k not in kalan:
                    raise AdimHatasi("«%s» kolonu %s olarak seçili; çıkarmak için önce oradan kaldırın." % (k, ad))
        t["tum_kolonlar"], t["kolon_secim"], t["kolonlar"] = tum, secim, kalan + turet_adlari(t)
    _guncelle(klasor, islev)


def roller(t):
    """Tablonun rolleri: {rol: {"kolonlar": [...], "yok": bool}} (tabloda artik olmayan kolon dusurulur)."""
    ham = t.get("roller") if isinstance(t.get("roller"), dict) else {}
    kolonlar = set(t.get("kolonlar") or [])
    cikti = {}
    for kod, _ad in ROLLER:
        r = ham.get(kod) if isinstance(ham.get(kod), dict) else {}
        secili = [k for k in (r.get("kolonlar") or []) if k in kolonlar][:ROL_KOLON_EN_COK[kod]]
        cikti[kod] = {"kolonlar": secili, "yok": bool(r.get("yok")) and not secili}
    return cikti


def ozet_eksikleri(t):         # pylint: disable=unused-argument
    """Kolon ozetinden once verilmesi gerekenler: ARTIK YOK. Kolon ozeti ilk satirlarla birlikte, tablo eklenir
    eklenmez hesaplanabilir; dil modelinin yorumu, tablo aciklamasi ve roller ondan SONRA gelir (yorum ozete dayanir).
    Donem ve segment onceden secildiyse ozetin orneklemi yine onlara gore alinir."""
    return []


def roller_kaydet(durum, tablo, govde):
    """Rolleri kaydeder. govde: {rol: {"kolonlar": [...], "yok": bool}} (yalniz gonderilen roller degisir)."""
    klasor = _klasor(durum)
    govde = govde if isinstance(govde, dict) else {}

    def islev(veri):
        t = _tablo(veri, tablo)
        kolonlar = list(t.get("kolonlar") or [])
        yeni = roller(t)
        for kod, ad in ROLLER:
            if not isinstance(govde.get(kod), dict):
                continue
            secili = []
            for k in govde[kod].get("kolonlar") or []:
                if str(k) not in kolonlar:
                    raise AdimHatasi("«%s» kolonu tabloda yok." % str(k)[:60])
                if str(k) not in secili:
                    secili.append(str(k))
            if len(secili) > ROL_KOLON_EN_COK[kod]:
                raise AdimHatasi("%s için en çok %d kolon seçilebilir." % (ad, ROL_KOLON_EN_COK[kod]))
            yeni[kod] = {"kolonlar": secili, "yok": bool(govde[kod].get("yok")) and not secili}
        # (bir kolon hem segment hem kirilim OLAMAZ: son secildigi rolde kalir)
        for kod, oteki in (("segment", "kirilim"), ("kirilim", "segment")):
            if isinstance(govde.get(kod), dict) and not (kod == "segment" and isinstance(govde.get("kirilim"), dict)):
                yeni[oteki] = dict(yeni[oteki], kolonlar=[k for k in yeni[oteki]["kolonlar"] if k not in yeni[kod]["kolonlar"]])
        t["roller"] = yeni
    _guncelle(klasor, islev)


# ---------------------------------------------------------------------------
# BLOK ONAYLARI: sekme yukaridan asagi ADIM ADIM ilerler. Her blogun sonunda kullanici «Onayla» der (yeniden basinca onay geri
# alinir); bir blok ONAYLANMADAN sonraki blok ACILMAZ (sayfa kapatir). Hicbir onay kendiliginden verilmez: kaydi olmayan tablo
# onaysizdir. («Reddet» KALDIRILDI: onaylamamakla ayni sonucu veriyordu. Eski kayitlardaki "red" karari «karar yok» sayilir.)
#   yapi  (1 Yapilandirma): tekil kimlik / hedef / donem / segment secimi «boyle ilerlenecek» diye onaylanir. Kolonu secilmeyen
#          rol «Yok»tur: onayda "yok" isaretlenir (hafizaya ve dil modeline «bu tabloda yok» diye gider). Kayit: t["rol_onay"]
#          = onaylanan secimin IMZASI (rollerin kolonlari + hedefin baska tablodan alinma tanimi). Secim
#          degisince imza tutmaz: karar kendiliginden duser (yeniden sorulur), eski secime donulurse geri gelir.
#   genel, yorum, tanim, duzen (2 Genel Bakis, 3 Dil Modelinin Yorumu, 4 Tanimlar, 5 Duzenleme): «bu adim tamam, sonrakine
#          gec» karari; t["blok_onay"][blok]. YORUM blogu onceden Genel Bakis'in icindeydi: «yorum» karari OLMAYAN eski kayitta,
#          sonraki bir blok (tanim, duzen) zaten onaylanmis / gecilmisse yorum da onayli sayilir (kullanici o asamayi gecmisti;
#          acik bloklari kapanmaz). Yorum blogunun onayi yorum yazilmis olmasini ISTEMEZ (dil modeline ulasilamayabilir).
# Karar: "onay" | "" (henuz onaylanmadi); YALNIZ yapilandirmada ayrica "gec" («Şimdilik Geç»: kullanici once veriye bakmak
# istiyor). "gec" sonraki blogu ACAR ama ONAY DEGILDIR: kolonu secilmemis roller «yok» diye ISARETLENMEZ (hafizaya «bu tabloda
# yok» yazilmaz). Kayit: t["rol_gec"] = True; rol secimine bagli degildir (kullanici bakip donunce rolleri degistirir: bloklar
# acik kalir). «Onayla» gecisi kaldirir.
# ONAYDAN SONRA ROL DEGISIRSE karar "degisti" olur: onay DUSER (blok onayli gorunmez, yeniden onay istenir) ama sonraki bloklar
# ACIK KALIR. Neden: onaydan sonra hesaplanan kolon ozeti ve oteki sonuclar kayitta durur; blok kapanirsa kullanici bunlari
# «kaydolmamis» sanir (canlida goruldu). Kayit: t["rol_onay"] duruyor ama simdiki secimin imzasini tutmuyor.
# ---------------------------------------------------------------------------
BLOK_ONAY = ("yapi", "genel", "yorum", "tanim", "duzen")


def _rol_imza(t):
    h = hedef_ek(t)
    rl = roller(t)
    # (kirilim rolu SONRADAN eklendi: kolonu secilmemisse imzaya girmez, eski onaylar dusmez)
    return json.dumps([[kod, rl[kod]["kolonlar"]] for kod, _ad in ROLLER if kod != "kirilim" or rl[kod]["kolonlar"]]
                      + [[h["tablo"], h["kolon"], h["anahtar"]] if h else None], ensure_ascii=False)


def rol_uyarilari(t):
    """SEGMENT / KIRILIM rolu OLCUME uyuyor mu (kimlik ici profilden; profil yoksa ya da eskidiyse []):
      segment rolundeki kolon ayni kimlikte birden cok deger aliyorsa segment olamaz (degisen > 0 bir bolumden de KESINDIR);
      kirilim rolundeki kolon her kimlikte tek deger tasiyorsa deger basina degisken uretmez (yalniz tablonun TAMAMINDAN
      hesaplanan profilde soylenir). Doner: [{"rol", "kolon", "oneri": onerilen rol, "metin"}]. Rol kendiliginden degismez."""
    from fe_agent import kimlik_profil
    p = t.get("kimlik_profil")
    r = roller(t)
    if not isinstance(p, dict) or not p.get("kimlik_sayisi") or not kimlik_profil.guncel(p, r["kimlik"]["kolonlar"], ornek_filtresi(t)):
        return []
    sinif = dict((x["ad"], x) for x in kimlik_profil.satirlar(t, p))
    tam = (p.get("kaynak") or "tam") == "tam"
    cikti = []
    for k in r["segment"]["kolonlar"]:
        x = sinif.get(k)
        if x and x["sinif"] == "degisen":
            cikti.append({"rol": "segment", "kolon": k, "oneri": "kirilim",
                          "metin": "%s aynı kimlikte birden çok değer alıyor (%s kimlikte): Segment olamaz, kırılım olarak kullanılabilir"
                                   % (k, "{:,}".format(int(x["degisen"])).replace(",", "."))})
    for k in r["kirilim"]["kolonlar"]:
        x = sinif.get(k)
        if x and x["sinif"] == "sabit" and tam:
            cikti.append({"rol": "kirilim", "kolon": k, "oneri": "segment",
                          "metin": "%s her kimlikte tek değer taşıyor: Değer başına değişken üretmez, segment olarak aynen taşınır" % k})
    return cikti


def aciklama_durumu(t, kolon):
    """Kolonun aciklama durumu: "" (aciklanmis) | "yok" | "gecersiz" | "onay" (bkz. KOLON ACIKLAMASI ZORUNLUDUR)."""
    a = (t.get("aciklama") or {}).get(kolon)
    a = a if isinstance(a, dict) else {}
    metin = str(a.get("metin") or "").strip()
    if not metin:
        return "yok"
    if _sozluk_metin_sinama(kolon, metin):
        return "gecersiz"
    return "" if a.get("onay") or a.get("kaynak") in ACIKLAMA_ONAYSIZ else "onay"


def aciklama_eksikleri(t):
    """Calisilan kolonlardan ACIKLANMAMIS olanlar: [{"kolon", "neden"}] (tablonun kolon sirasiyla)."""
    cikti = []
    for k in t.get("kolonlar") or []:
        neden = aciklama_durumu(t, k)
        if neden:
            cikti.append({"kolon": k, "neden": neden})
    return cikti


def _eksik_metni(eksik, en_cok=6):
    """«A, B, C ve 4 kolon daha»."""
    adlar = [e["kolon"] if isinstance(e, dict) else str(e) for e in eksik]
    return ", ".join(adlar[:en_cok]) + ((" ve %d kolon daha" % (len(adlar) - en_cok)) if len(adlar) > en_cok else "")


def _ortak_aciklamalar(veri, tablo, t):
    """Bu tablonun ACIKLAMASI OLMAYAN kolonlari icin sayfadaki BASKA tablolarin AYNI ADLI (buyuk / kucuk harf ayirmadan),
    ACIKLANMIS kolonlari: {kolon: {"tablo", "metin"}} (ilk bulunan tablo)."""
    cikti = {}
    bos = [e["kolon"] for e in aciklama_eksikleri(t) if e["neden"] == "yok"]
    if not bos or not isinstance(veri, dict):
        return cikti
    for ad in veri.get("tablolar") or []:
        t2 = (veri.get("tablo") or {}).get(ad)
        if ad == tablo or not isinstance(t2, dict):
            continue
        harita = dict((str(k).upper(), k) for k in (t2.get("kolonlar") or []))
        for k in bos:
            k2 = harita.get(str(k).upper())
            if k not in cikti and k2 is not None and not aciklama_durumu(t2, k2):
                cikti[k] = {"tablo": ad, "metin": str(t2["aciklama"][k2]["metin"]).strip()}
    return cikti


def aciklama_eksik_alani(t, veri=None, tablo=None):
    """Sayfaya giden: {"sayi", "kolonlar": [{"kolon", "neden"}] (en cok ACIKLAMA_EKSIK_EN_COK), "nedenler": {neden: sayi},
    "neden_adi", "ortak": baska tablodan getirilebilecek kolon sayisi}."""
    eksik = aciklama_eksikleri(t)
    nedenler = {}
    for e in eksik:
        nedenler[e["neden"]] = nedenler.get(e["neden"], 0) + 1
    return {"sayi": len(eksik), "kolonlar": eksik[:ACIKLAMA_EKSIK_EN_COK], "nedenler": nedenler, "neden_adi": dict(ACIKLAMA_NEDEN),
            "ortak": len(_ortak_aciklamalar(veri, tablo, t)) if tablo else 0}


def aciklama_ortak_getir(durum, tablo):
    """Aciklamasi OLMAYAN kolonlara, sayfadaki baska tablolarin ayni adli ACIKLANMIS kolonlarinin metnini getirir (kaynak
    "tablo"; ONAYSIZ: kullanici bakip onaylar). Var olan aciklamaya dokunulmaz. Doner: getirilen kolon sayisi."""
    def islev(veri):
        t = _tablo(veri, tablo)
        bulunan = _ortak_aciklamalar(veri, tablo, t)
        acik = t.setdefault("aciklama", {})
        for k, b in bulunan.items():
            acik[k] = {"metin": b["metin"][:1500], "kaynak": "tablo", "onay": False, "tablo": b["tablo"]}
        return len(bulunan)
    return _guncelle(_klasor(durum), islev)


# ===========================================================================
# SIRADAKI ADIM: tablonun basinda TEK cumle ve TEK dugme («simdi ne yapmaliyim»). Sayfaya giden tablo kaydindan (durum
# alanlarindan) kodla yazilir; sayfa yalniz gosterir ve dugmeyle ilgili yere goturur. Metindeki {no} yerine sayfa, hedef
# bolumun numarasini yazar (numaralar tablodan tabloya degisir: bolumNo).
#   hedef: {"tur": "bolum", "bolum": mantiksal sira} | {"tur": "onay", "blok": kod} | {"tur": "sekme", "ad": tablo} |
#          {"tur": "birlestirme"} | {"tur": "eksik"} | None
# ===========================================================================
SONRAKI_BOLUM = {"rol": 4, "ozet": 6, "yorum": 16, "profil": 9, "ozetleme": 11, "sade": 12}


def sonraki_adim(x, sayfadakiler=(), digerleri=(), adim_var=False):
    """x: sayfaya giden tablo kaydi (kaynak_sayfa.sayfa). digerleri: sayfada KULLANILAN (kenarda olmayan) OTEKI tablolarin
    adlari; adim_var: Birlestirme sekmesinde kurulmus adim var mi. Doner: {"metin", "dugme", "hedef", "bekle": is suruyor mu}."""
    def c(metin, dugme="", bekle=False, **hedef):
        return {"metin": metin, "dugme": dugme, "hedef": hedef or None, "bekle": bool(bekle)}

    def surer(is_):
        return isinstance(is_, dict) and is_.get("durum") == "calisiyor"
    bo, sade = x.get("blok_onay") or {}, x.get("sade") or {}
    eksik = int((x.get("aciklama_eksik") or {}).get("sayi") or 0)
    kimlik = list((((x.get("roller") or {}).get("kimlik") or {}).get("kolonlar")) or [])
    profil = x.get("profil") or {}
    son = sade.get("son") if isinstance(sade.get("son"), dict) else None
    # ---- suren is: beklenir ----
    for is_, metin, bolum in ((sade.get("is"), "Sade tablo oluşturuluyor. Bitince bu satır yenilenir.", "sade"),
                              (profil.get("is"), "Kimlik içi profil hesaplanıyor. Bitince bu satır yenilenir.", "profil"),
                              (x.get("ozet_is"), "Kolon özeti hesaplanıyor. Bitince bu satır yenilenir.", "ozet"),
                              (x.get("tema_is"), "Konuların sayıları yenileniyor. Bitince bu satır yenilenir." if (x.get("tema_is") or {}).get("ne") == "say"
                               else "Metin kolonunun konuları çıkarılıyor. Bitince bu satır yenilenir.", "ozetleme"),
                              (x.get("yorum_is"), "Dil modeli tabloyu yorumluyor. Bitince bu satır yenilenir.", "yorum")):
        if surer(is_):
            return c(metin, "İlerlemeyi Gör", bekle=True, tur="bolum", bolum=SONRAKI_BOLUM[bolum])

    def baz():      # kimlik basina tek satirlik tablo: aciklamalar tamamsa baz tabloya
        if eksik:
            return c("%d kolonun açıklaması eksik: Baz tablo, açıklaması eksik kolonla oluşturulmaz. Eksikleri tamamlayın." % eksik, "Eksik Kolonları Göster", tur="eksik")
        if x.get("kenarda"):
            return c("Bu tablo kenarda: Baz tabloya girmez. Baz tabloyu bundan kuracaksanız «Geri Getir»e basın.", "Geri Getir", tur="geri")
        if digerleri and not adim_var:  # (adim yokken baz tablo TEK tablodan kurulur: adim_birlestirme.sonuc_ref)
            adlar = ", ".join("«%s»" % gorunen_ad(d) for d in list(digerleri)[:3]) + (" ve %d tablo daha" % (len(digerleri) - 3) if len(digerleri) > 3 else "")
            return c("Baz tablo tek tablodan kurulur. Sayfada kullanılan başka tablo var: %s. Kullanmayacaksanız kenara alın. Birleştirecekseniz «Birleştirme» sekmesinde adım kurun." % adlar,
                     "Öteki Tabloları Kenara Al", tur="kenara", adlar=list(digerleri))
        return c("Bu tablo baz tablo olmaya hazır: «Baz Tabloya Git»e, açılan sekmede «Baz Tabloyu Oluştur»a basın. Başka tabloyla birleştirecekseniz adımı aynı sekmede kurarsınız.",
                 "Baz Tabloya Git", tur="birlestirme")
    # ---- kimlik basina ozetlenmis sade tablo ----
    if ((x.get("sade_kaynak") or {}).get("ozet_kimlik")):
        return baz()
    # ---- kenardaki kaynak tablo: is sade tabloda surer ----
    if x.get("kenarda") and son and son.get("ad") in sayfadakiler and sade.get("guncel") is not False:
        return c("Bu tablo kenarda: Sonraki adımlar «%s» tablosunda sürer." % gorunen_ad(son["ad"]), "«%s» Sekmesine Git" % gorunen_ad(son["ad"]), tur="sekme", ad=son["ad"])
    # ---- kolonlari bir sade tabloya alindigi icin kenara alinmis tablo ----
    if x.get("kenarda") and x.get("kenar_yerine") in sayfadakiler:
        return c("Bu tablo kenarda: Kolonları «%s» tablosuna alındı, sonraki adımlar o tabloda sürer." % gorunen_ad(x["kenar_yerine"]),
                 "«%s» Sekmesine Git" % gorunen_ad(x["kenar_yerine"]), tur="sekme", ad=x["kenar_yerine"])
    # ---- elle kenara alinmis tablo (ya da yerine gecen tablo sayfadan cikmis). Sade tablosu OLAN kaynak buraya girmez:
    #      sade tablo eskidiyse / sayfadan ciktiysa is bu tabloda surer (asagidaki bloklar) ----
    if x.get("kenarda") and not son:
        return c("Bu tablo kenarda: Birleştirme adımlarına ve baz tabloya girmez. Kullanacaksanız «Geri Getir»e basın.", "Geri Getir", tur="geri")
    # ---- bloklar sirayla ----
    if bo.get("yapi") not in ("onay", "gec"):
        if not kimlik:
            return c("{no} bölümünde tekil kimlik kolonunu seçin: Baz tabloda her satır bir kimlik olur. Hedef, dönem, segment ve kırılım kolonu varsa onları da seçin, sonra bloğun sonundaki «Onayla»ya basın.",
                     "Kolon Seçimine Git", tur="bolum", bolum=SONRAKI_BOLUM["rol"])
        return c("Seçtiğiniz kolonları gözden geçirin, sonra Yapılandırma bloğunun sonundaki «Onayla»ya basın.", "Onaya Git", tur="onay", blok="yapi")
    if bo.get("genel") != "onay":
        if not x.get("ozet"):
            return c("Kolon özeti henüz yok: {no} bölümünde «Özeti Hesapla»ya basın.", "Kolon Özetine Git", tur="bolum", bolum=SONRAKI_BOLUM["ozet"])
        return c("Kolon özetine göz atın, sonra Genel Bakış bloğunun sonundaki «Onayla»ya basın.", "Onaya Git", tur="onay", blok="genel")
    if bo.get("yorum") != "onay":
        return c("Bu aşama isteğe bağlıdır: Dil modeline yorumlatabilir ya da doğrudan bloğun sonundaki «Onayla»ya basabilirsiniz.", "Onaya Git", tur="onay", blok="yorum")
    if bo.get("tanim") not in ("onay", "gec"):
        if eksik:
            return c("%d kolonun açıklaması eksik: Tamamlayıp «Onayla»ya basın. Sonra tamamlayacaksanız «Şimdilik Geç»e basın." % eksik, "Onaya Git", tur="onay", blok="tanim")
        return c("Açıklamalar tamam: Tanımlar bloğunun sonundaki «Onayla»ya basın.", "Onaya Git", tur="onay", blok="tanim")
    if not sade.get("olur"):
        return c("", "")
    oz = sade.get("ozetleme") if isinstance(sade.get("ozetleme"), dict) else {}
    if not kimlik:
        return c("Kimlik başına tek satırlık tablo için önce {no} bölümünde tekil kimlik kolonunu seçin.", "Kolon Seçimine Git", tur="bolum", bolum=SONRAKI_BOLUM["rol"])
    if not oz.get("profil_var"):
        return c("{no} bölümünde «Profili Hesapla»ya basın: Hangi kolonların kimlik içinde değiştiği ölçülür.", "Profile Git", tur="bolum", bolum=SONRAKI_BOLUM["profil"])
    if (profil.get("son") or {}).get("tekil") and not oz.get("yururlukte"):
        return baz()                    # tablo zaten kimlik basina tek satir: ozetleme gerekmez
    aday = oz.get("aday") if isinstance(oz.get("aday"), dict) else {}
    adim = aday.get("adim") if isinstance(aday.get("adim"), dict) else None
    if not oz.get("yururlukte"):
        if adim and not adim.get("gecerli"):
            return c("Özetleme adayı bu haliyle uygulanamıyor: {no} bölümündeki uyarıya bakın.", "Özetlemeye Git", tur="bolum", bolum=SONRAKI_BOLUM["ozetleme"])
        konu = any(s.get("konu") and s.get("durum") == "uygulanmaz" for s in aday.get("satirlar") or [])
        return c("{no} bölümünde kapsamı seçip «Uygula»ya basın." + (" Metin kolonundan konu değişkenleri de isterseniz önce o satırdaki «Konuları Çıkar»a basın." if konu else ""),
                 "Özetlemeye Git", tur="bolum", bolum=SONRAKI_BOLUM["ozetleme"])
    if adim and adim.get("gecerli") and not adim.get("uygulandi") and (oz.get("yururlukte") or {}).get("kaynak") == "kod":
        return c("Özetleme seçimi değişti: {no} bölümünde «Uygula»ya yeniden basın.", "Özetlemeye Git", tur="bolum", bolum=SONRAKI_BOLUM["ozetleme"])
    if not son:
        return c("{no} bölümünde «Sade Tabloyu Oluştur»a basın: Kimlik başına tek satırlık tablo yazılır.", "Sade Tabloya Git", tur="bolum", bolum=SONRAKI_BOLUM["sade"])
    if sade.get("guncel") is False:
        return c("Ayarlar değişti: {no} bölümünde «Sade Tabloyu Yeniden Oluştur»a basın.", "Sade Tabloya Git", tur="bolum", bolum=SONRAKI_BOLUM["sade"])
    if son.get("ad") in sayfadakiler:
        return c("Sade tablo hazır: Sonraki adımlar «%s» tablosunda sürer." % gorunen_ad(son["ad"]), "«%s» Sekmesine Git" % gorunen_ad(son["ad"]), tur="sekme", ad=son["ad"])
    return c("Sade tablo yazıldı ama sayfada yok: Yukarıdaki «Tabloyu Ekle» ile «%s» tablosunu ekleyin." % gorunen_ad(son["ad"]))


def blok_onaylari(t):
    """{blok: "onay" | ""; yapi ve tanim icin ayrica "gec"; yapi icin ayrica "degisti" (onaydan sonra rol secimi degisti: onay
    dustu, sonraki bloklar acik)} (bkz. yukaridaki aciklama; eski kayitlardaki "red" karari "" doner). TANIMLAR: onay ancak ACIKLANMAMIS kolon yokken gecerlidir; onaylandiktan sonra eksik cikarsa (yeni kolon, silinen
    aciklama; ya da onay bu kuraldan ONCE verildiyse) karar «şimdilik geçildi»ye doner: sonraki bloklar acik kalir ama blok
    onayli GORUNMEZ (hicbir onay kendiliginden verilmez)."""
    imza = _rol_imza(t)
    b = t.get("blok_onay") if isinstance(t.get("blok_onay"), dict) else {}
    cikti = {"yapi": "onay" if t.get("rol_onay") == imza else ("gec" if t.get("rol_gec") else ("degisti" if t.get("rol_onay") else ""))}
    for kod in BLOK_ONAY[1:]:
        cikti[kod] = "onay" if b.get(kod) == "onay" else ""
    if "yorum" not in b and (b.get("tanim") in ("onay", "gec") or b.get("duzen") == "onay"):
        cikti["yorum"] = "onay"         # (eski kayit: yorum blogu ayrilmadan once sonraki asamaya gecilmis)
    if b.get("tanim") == "gec" or (b.get("tanim") == "onay" and aciklama_eksikleri(t)):
        cikti["tanim"] = "gec"
    return cikti


def rol_onayli(t):
    """Rol secimi onayli mi."""
    return blok_onaylari(t)["yapi"] == "onay"


def blok_onay_kaydet(durum, tablo, blok, karar):
    """Bir blogun kararini kaydeder. karar: "onay" | "" (karari geri al); yapilandirmada ve tanimlarda ayrica "gec"
    (simdilik gec). TANIMLAR, aciklanmamis kolon varken ONAYLANAMAZ (nedeni ve ne yapilacagi yazilir)."""
    blok, karar = str(blok or ""), str(karar or "")
    if blok not in BLOK_ONAY or karar not in (("onay", "gec", "") if blok in ("yapi", "tanim") else ("onay", "")):
        raise AdimHatasi("Onay isteği geçersiz.")

    def islev(veri):
        t = _tablo(veri, tablo)
        if blok == "tanim" and karar == "onay":
            eksik = aciklama_eksikleri(t)
            if eksik:
                raise AdimHatasi("Tanımlar onaylanamaz: %d kolonun açıklaması eksik (%s). Açıklamaları tamamlayıp onaylayın, "
                                 "kullanmayacağınız kolonu «Çalışılacak Kolonlar»dan çıkarın ya da «Şimdilik Geç» ile ilerleyin."
                                 % (len(eksik), _eksik_metni(eksik)))
        if blok != "yapi":
            b = dict(t.get("blok_onay") or {}) if isinstance(t.get("blok_onay"), dict) else {}
            b.pop(blok, None)
            if karar:
                b[blok] = karar
            t["blok_onay"] = b
            return
        t.pop("rol_onay", None)
        t.pop("rol_red", None)          # (eski kayit)
        t.pop("rol_gec", None)
        if karar == "gec":
            t["rol_gec"] = True         # (roller OLDUGU GIBI kalir: «yok» isaretlenmez)
        elif karar == "onay":
            rl = roller(t)
            for kod, _ad in ROLLER:         # kolonu olmayan rol «yok» isaretlenir
                rl[kod]["yok"] = not rl[kod]["kolonlar"]
            t["roller"] = rl
            t["rol_onay"] = _rol_imza(t)
    _guncelle(_klasor(durum), islev)


def _tablo_gocur(t):
    """ONCEKI SURUM: tablo aciklamasini kullanici elle yaziyordu. O metin artik kullanicinin dil modeline YAZDIGI ilk
    not sayilir (aciklamayi dil modeli yazar); aciklama bosalir. Doner: degisti mi."""
    if t.get("tablo_surum") == TABLO_SURUM:
        return False
    eski = _temiz_metin(t.get("tablo_aciklama"))
    if eski:
        t["tablo_notlar"] = [eski[:TABLO_NOT_EN_UZUN]]
    t["tablo_aciklama"], t["tablo_onay"], t["tablo_surum"] = "", False, TABLO_SURUM
    return True


_SAYI_PARCASI = re.compile(r"\d+(?:[.,]\d+)*")


def _dayanaksiz_sayilar(metin, kaynak):
    """Metinde gecip kaynak metinde (kullanici notlari, tablo ve kolon adlari, aciklamalar) GECMEYEN sayilar."""
    return [x for x in _SAYI_PARCASI.findall(metin or "") if x not in (kaynak or "")]


def tablo_yaz(durum, tablo, not_metni=""):
    """TABLO ACIKLAMASI: dil modeli yazar (istek icinde; sonucu hemen doner). not_metni: kullanicinin dil modeline
    yazdigi (tablonun ne tuttugu, burada ne yapildigi ya da aciklamadan ne istedigi: «daha geniş yaz» gibi). Notlar
    birikir ve her yazdirmada HEPSI gider; su anki aciklama da gider (baslangic noktasi). Onayli aciklama yeniden
    yazdirilmaz (once onayi kaldirilir). Dil modelinin yazdigi sayi kullanicinin verdiklerinden degilse metin
    kabul edilmez. Doner: yeni aciklama."""
    from fe_agent import llm as llm_mod
    klasor = _klasor(durum)
    not_metni = re.sub(r"\s+", " ", str(not_metni or "")).strip()[:TABLO_NOT_EN_UZUN]
    ozet_gecerli_iste(_tablo(_oku(klasor), tablo), tablo)       # tablo degistiyse once kolon ozeti yenilenir

    def not_ekle(veri):
        t = _tablo(veri, tablo)
        _tablo_gocur(t)
        if t.get("tablo_onay"):
            raise AdimHatasi("Tablo açıklaması onaylı; güncellemek için önce onayı kaldırın.")
        if not_metni:
            notlar = t.setdefault("tablo_notlar", [])
            if not notlar or notlar[-1] != not_metni:
                notlar.append(not_metni)
            del notlar[:-TABLO_NOT_EN_COK]
    _guncelle(klasor, not_ekle)
    t = _tablo(_oku(klasor), tablo)
    notlar, simdiki = list(t.get("tablo_notlar") or []), t.get("tablo_aciklama") or ""
    kolonlar = []
    for k in t.get("kolonlar") or []:
        sm = (t.get("sozluk_metin") or {}).get(k) or ""
        acik = ((t.get("aciklama") or {}).get(k) or {}).get("metin") or ("" if _sozluk_metin_sinama(k, sm) else sm)
        kolonlar.append({"ad": k, "tip": (t.get("tur") or {}).get(k, ""), "aciklama": acik})
    kaynak = " ".join([gorunen_ad(tablo), simdiki] + notlar + [k["ad"] + " " + k["aciklama"] for k in kolonlar])
    # SIRA: ilk satirlar + kolon ozeti -> dil modelinin yorumu -> tablo aciklamasi. Aciklama yorumun ozetini ve kolon
    # ozetinin hukumlerini de okur (tablonun satir duzeyini dogru yazsin); kullanicinin notlari yine kesin bilgidir.
    son_yorum = tablo_yorum.gecerli_yorum((t.get("yorumlar") or [None])[-1])      # (kullanicinin duzeltmeleri islenmis hali)
    hukumler = []
    if tablo_yorum.ozet_var(t):
        h = tablo_yorum.ozet_hukumleri(t["ozet"], [k["ad"] for k in kolonlar])
        for kod in ("farkli", "tekrar", "tek", "bos"):
            adlar = [k for k, v in h.items() if v["kod"] == kod]
            if adlar:
                hukumler.append("%s: %s" % (tablo_yorum.HUKUMLER[kod], ", ".join(adlar[:60])))
    metin, hata = "", None
    for _deneme in range(2):
        metin, hata = llm_mod.tablo_aciklama_yaz(gorunen_ad(tablo), notlar, simdiki, kolonlar,
                                                 yorum=str(son_yorum.get("ozet") or ""), hukumler=hukumler)
        metin = re.sub(r"\s+", " ", str(metin or "")).strip()[:TABLO_ACIKLAMA_EN_UZUN]
        fazla = _dayanaksiz_sayilar(metin, kaynak) if metin else []
        if not fazla:
            break
        metin, hata = "", "sizin vermediğiniz bir sayı yazdı (%s)" % ", ".join(fazla[:3])
    if not metin:
        if hata:
            raise AdimHatasi("Dil modeli tablo açıklamasını yazamadı: %s. Yazdıklarınız kaydedildi; yeniden "
                             "deneyebilirsiniz." % str(hata)[:200])
        raise AdimHatasi("Dil modeli tablonun ne tuttuğunu kolonlardan çıkaramadı. Tablonun ne tuttuğunu ya da burada "
                         "ne yapıldığını yazıp yeniden deneyin.")

    def islev(veri):
        t2 = _tablo(veri, tablo)
        if t2.get("tablo_onay"):
            raise AdimHatasi("Tablo açıklaması bu sırada onaylandı; değiştirilmedi.")
        t2["tablo_aciklama"], t2["tablo_onay"] = metin, False
    _guncelle(klasor, islev)
    return metin


def tablo_onayla(durum, tablo, onay=True):
    """Tablo aciklamasini onaylar / onayini kaldirir. Onayli aciklama KESIN aciklamadir: dil modeli degistirmez;
    guncellemek icin once onay kaldirilir."""
    def islev(veri):
        t = _tablo(veri, tablo)
        _tablo_gocur(t)
        if onay and not t.get("tablo_aciklama"):
            raise AdimHatasi("Önce dil modeline tablo açıklamasını yazdırın.")
        t["tablo_onay"] = bool(onay)
    _guncelle(_klasor(durum), islev)


def tablo_not_sil(durum, tablo):
    """Kullanicinin tablo icin dil modeline yazdiklarini siler (aciklamaya dokunmaz)."""
    def islev(veri):
        t = _tablo(veri, tablo)
        _tablo_gocur(t)
        t["tablo_notlar"] = []
    _guncelle(_klasor(durum), islev)


def gorunen_ad(ad):
    """Ekranda gorunen tablo adi (sunucu tablosunda SEMA.TABLO)."""
    try:
        return sunucu_tablo.gorunen(ad)[0] if sunucu_tablo.sunucu_mu(ad) else str(ad)
    except AdimHatasi:
        return str(ad)


def _tipler(ad, bas):
    """{kolon: tip}: once veri setinin SEMASINDAN (tablo okunmaz); okunamazsa (ve sunucu tablosunda) ilk
    satirlarin tipinden."""
    try:
        if sunucu_tablo.sunucu_mu(ad):
            raise ValueError("sunucu tablosu")
        import dataiku
        sema = {str(k.get("name")): str(k.get("type") or "") for k in (dataiku.Dataset(ad).read_schema() or [])
                if isinstance(k, dict) and k.get("name")}
    except Exception:           # pylint: disable=broad-except
        sema = {}
    cikti = {}
    for k in bas.columns:
        ham = sema.get(str(k))
        if ham:
            cikti[str(k)] = _TIP_ADI.get(ham.lower(), ham)
            continue
        tip = str(bas[k].dtype)
        cikti[str(k)] = ("tarih" if "datetime" in tip else "mantıksal" if tip == "bool" else
                         "tam sayı" if tip.startswith(("int", "Int", "uint")) else
                         "ondalıklı" if tip.startswith("float") else "metin")
    return cikti


def _hucre(v):
    """Onizlemede bir hucrenin metni (bos hucre bos metin; uzun deger kisalir)."""
    try:
        if v is None or (isinstance(v, float) and v != v):
            return ""
        import pandas as pd
        if v is pd.NaT:
            return ""
    except Exception:           # pylint: disable=broad-except
        pass
    # SAYI TAM yazilir: ustel gosterim (1.2e+17, 1e-07) yok, basamak kirpma yok
    if isinstance(v, float) and v == v and v not in (float("inf"), float("-inf")):
        if v == int(v):
            m = str(int(v))
        else:
            m = repr(float(v))
            if "e" in m or "E" in m:
                from decimal import Decimal
                m = format(Decimal(m), "f")
    else:
        m = str(v)
    if m.endswith(" 00:00:00"):
        m = m[:-9]
    return m if len(m) <= ONIZLEME_HUCRE_EN_UZUN else m[:ONIZLEME_HUCRE_EN_UZUN - 1] + "…"


def _onizleme_kur(bas, satir=None):
    satir = int(satir or ONIZLEME_SATIR)
    bas = bas.head(satir)
    return {"kolonlar": [str(c) for c in bas.columns],
            "satirlar": [[_hucre(v) for v in r] for r in bas.itertuples(index=False, name=None)],
            "adet": int(len(bas)), "istenen": satir}


def onizleme_satiri(satir):
    """Istenen satir sayisi: yalniz ONIZLEME_SECENEK'teki degerler; verilmediyse / gecersizse ONIZLEME_SATIR."""
    try:
        satir = int(satir)
    except (TypeError, ValueError):
        return ONIZLEME_SATIR
    return satir if satir in ONIZLEME_SECENEK else ONIZLEME_SATIR


def onizleme(durum, tablo, satir=None):
    """Tablonun ILK SATIRLARI ({"kolonlar", "satirlar", "adet", "istenen"}). satir: kac satir (ONIZLEME_SECENEK).
    Tablo bastan sona okunmaz; satirlar kaydedilmez (her istekte kaynaktan; yalniz varsayilan sayidaki okuma kisa sure
    bellekte tutulur)."""
    t = _tablo(_oku(_klasor(durum)), tablo)
    satir = onizleme_satiri(satir)
    try:
        bas = _yeni_kolonlu(_satir_oku(tablo, satir, onbellek=satir == ONIZLEME_SATIR), sade_turetleri(t))      # (yeni kolonlar sonda)
        kalan = set(t.get("kolonlar") or [])
        # atlanan: ilk satirlarda GOSTERILMEYEN yeni kolonlar (baska tablodan alinanlar ve onlara bakanlar)
        return dict(_onizleme_kur(bas[[c for c in bas.columns if str(c) in kalan]] if t.get("kolon_secim") else bas, satir), atlanan=ilk_satir_atlanan(t))
    except Exception as e:      # pylint: disable=broad-except
        raise AdimHatasi("«%s» tablosunun ilk satırları okunamadı: %s" % (gorunen_ad(tablo), str(e)[:160]))


def tablo_cikar(durum, ad):
    klasor = _klasor(durum)

    def islev(veri):
        veri["tablolar"] = [t for t in veri.get("tablolar") or [] if t != ad]
        orn = (((veri.get("tablo") or {}).get(ad) or {}).get("ornek_veri") or {}).get("ad")
        if orn and ((veri.get("tablo") or {}).get(orn) or {}).get("ornek_kaynak") == ad:
            veri["tablo"].pop(orn, None)             # orneklemin gizli kaydi da gider
        (veri.get("tablo") or {}).pop(ad, None)
        from fe_agent import iskelet        # iskelet bu tabloysa plani ve denetimi de silinir
        iskelet.tablo_cikti(veri, ad)
    _guncelle(klasor, islev)
    with _KILIT:
        _ISLER.pop((klasor, ad, "oneri"), None)
        _ISLER.pop((klasor, ad, "yorum"), None)
        k = _ISLER.pop((klasor, ad, "ozet"), None)
        if k:
            k["dur"] = True                 # tablo cikarildi: calisan ozet isi de birakilir
        _DAGILIM.pop(_dagilim_yolu(klasor, ad), None)
        _KIRILIM.pop(_kirilim_yolu(klasor, ad), None)


# ===========================================================================
# KOLON OZETI
# ===========================================================================
def _sayi(v):
    """JSON'a yazilabilir sayi (6 anlamli basamak); sayi degilse None."""
    try:
        f = float(v)
    except Exception:           # pylint: disable=broad-except
        return None
    if f != f or f in (float("inf"), float("-inf")):
        return None
    if f == int(f) and abs(f) < 1e15:
        return int(f)
    return float("%.6g" % f)


def _sayisal_seri(s):
    """Kolon sayisalsa sayi serisi (bos olmayanlar), degilse None. Metin olarak duran rakamlar (kod gibi)
    sayiya CEVRILMEZ; yalniz gercekten sayi tipindeki degerler (Decimal dahil) sayilir."""
    import numbers
    import pandas as pd
    if pd.api.types.is_bool_dtype(s):
        return None
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce").dropna()
    dolu = s.dropna()
    if s.dtype == object and len(dolu):
        try:
            import decimal
            if all(isinstance(v, (numbers.Number, decimal.Decimal)) and not isinstance(v, bool) for v in dolu):
                return pd.to_numeric(dolu.map(float), errors="coerce").dropna()
        except Exception:       # pylint: disable=broad-except
            return None
    return None


def _tarih_nesneleri(dolu):
    """object tipindeki kolonun BUTUN dolu degerleri tarih nesnesiyse [datetime, ...]; degilse None.
    (Veritabanindan gelen tarih kolonunda 9999-12-31 gibi bir deger varsa pandas kolonu tarih tipine ceviremez;
    kolon nesne olarak kalir. Boyle kolon metin sayilmasin, tarih ozeti cikarilsin.)"""
    import datetime
    cikti = []
    for v in dolu:
        if isinstance(v, datetime.datetime):
            cikti.append(v.replace(tzinfo=None))
        elif isinstance(v, datetime.date):
            cikti.append(datetime.datetime(v.year, v.month, v.day))
        else:
            return None
    return cikti


_TARIH_METNI = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?$")


def _tarih_metinleri(dolu):
    """Butun dolu degerleri YYYY-AA-GG (istege bagli saatli) METIN olan kolon icin [datetime, ...]; degilse None.
    (Tarih kolonu veritabanindan metin olarak gelebilir; boyle kolonun da en erken / en gec tarihi cikarilir.)"""
    import datetime
    cikti = []
    for v in dolu:
        m = _TARIH_METNI.match(v.strip()) if isinstance(v, str) else None
        if not m:
            return None
        try:
            cikti.append(datetime.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4) or 0),
                                           int(m.group(5) or 0), int(m.group(6) or 0)))
        except ValueError:
            return None
    return cikti


def ozet_hesapla(bas):
    """Bellekteki tablonun kolon ozeti: {"satir", "kolon": {ad: {"tur", "bos", "tekil", ...}}} (tam_ozet.pandas_ozet).
    Sayfadaki ozet tablonun TAMAMINDAN, tam_ozet.hesapla ile cikar; bu islev kucuk okumalar ve testler icindir."""
    from fe_agent import tam_ozet
    return tam_ozet.pandas_ozet(bas)[0]


def _dagilim_metni(o):
    """Sayisal kolonun dil modeline giden dagilim satiri (sayilar ozet_hesapla'dan)."""
    return " · ".join("%s %s" % (ad, o[a]) for ad, a in (("min", "min"), ("%1", "p1"), ("%5", "p5"), ("medyan", "medyan"),
                                                           ("ortalama", "ort"), ("%95", "p95"), ("%99", "p99"),
                                                           ("maks", "max")) if o.get(a) is not None)


_DAGILIM = {}               # dagilim dosyasinin yolu -> icerik (ayni surecte yeniden okunmasin)
_OZET_SIRA = threading.Lock()   # ozet isleri SIRAYLA calisir (veritabanina ayni anda tek tablonun sorgulari gider)


def _dagilim_yolu(klasor, tablo):
    """Calismanin icinde tablonun deger dagilimlari: /<calisma>/kaynak_tablolar/<TABLO>/deger_dagilimlari.json."""
    return hafiza_duzeni.dagilim_yolu(klasor, tablo)


def _dagilim_oku(klasor, tablo):
    yol = _dagilim_yolu(klasor, tablo)
    with _KILIT:
        if yol in _DAGILIM:
            return _DAGILIM[yol]
    veri = None
    try:
        from fe_agent import spark_is
        from fe_agent.akis_durum import _folder
        veri = spark_is.json_oku(_folder(), yol)
    except Exception:           # pylint: disable=broad-except
        veri = None
    veri = veri if isinstance(veri, dict) else {}
    with _KILIT:
        _DAGILIM[yol] = veri
        while len(_DAGILIM) > 12:
            _DAGILIM.pop(next(iter(_DAGILIM)))
    return veri


# OZET HAFIZASI (calismalar arasi): kolon ozeti TABLOYA aittir, calismaya degil. Tablonun tamamindan hesaplanan ozet
# kalici hafizaya da yazilir; ayni tablo baska bir calismaya eklenince (ya da ayni tablonun ozeti o sirada baska bir
# calismada hesaplaniyorsa, bitince) YENIDEN HESAPLANMAZ, hafizadaki kullanilir. Ne zaman hesaplandigi ekranda yazar;
# «Yeniden Hesapla» her zaman bastan hesaplar.
# KISMI OZET: hesap ADIM ADIM ilerlerken (Spark yolu) o ana kadar gelen degerler. Yalniz bellekte durur (taslaga
# yazilmaz): is surerken ekranda gosterilir, is bitince (ya da durunca) kalkar ve yerini son ozet alir.
_OZET_KISMI = {}            # (klasor, tablo) -> {"ozet", "dagilim"}


def _kismi(klasor, tablo):
    """Is suruyorsa ve kismi sonuc geldiyse o; degilse None."""
    with _KILIT:
        k = _OZET_KISMI.get((klasor, tablo))
        return k if k and (_ISLER.get((klasor, tablo, "ozet")) or {}).get("durum") == "calisiyor" else None


def _gosterilen_ozet(klasor, tablo, t):
    """Ekranda gosterilecek ozet: hesap suruyorsa o ana kadar gelen degerler, degilse kayitli ozet."""
    k = _kismi(klasor, tablo)
    return k["ozet"] if k else t.get("ozet")


_OZET_CALISAN = {}          # sirayi tutan is: {"klasor", "tablo", "kayit", "bas"} (bekleyen is neyi bekledigini buradan yazar)


def _ozet_hafiza_yolu(ad):
    """Tablonun tamamindan hesaplanmis kolon ozeti: /kaynak_tablolar/<TABLO>/kolon_ozeti.json."""
    return hafiza_duzeni.tablo_dosyasi(hafiza_anahtari(ad), hafiza_duzeni.TABLO_OZET)


def _ozet_hafiza_oku(ad, kolonlar, filtre=None, turet=None):
    """Tablonun hafizadaki ozeti: {"ozet", "dagilim", "zaman", "iz"}; yoksa, eski surumse ya da istenen kolonlarin
    hepsi hafizadaki ozette yoksa None. Ozet tablonun TAMAMINDAN da ORNEKLEMDEN de olabilir (kapsami ozetin icinde
    yazar). Calismada daha az kolon secildiyse (konfigurasyon) ozet o kolonlara INDIRILIR; yeniden hesaplanmaz."""
    h = _hafiza_dosya_oku(_ozet_hafiza_yolu(ad))
    if not isinstance(h, dict) or not isinstance(h.get("ozet"), dict):
        return None
    kolonlar, var = list(kolonlar or []), list(h.get("kolonlar") or [])
    if h["ozet"].get("surum") != OZET_SURUM or not kolonlar or any(k not in var for k in kolonlar):
        return None
    # ON FILTRE: hafizadaki ozet BASKA bir filtreyle (ya da filtresiz) hesaplandiysa bu calismanin filtresine uymaz
    if on_filtre.imza(h["ozet"].get("filtre") or []) != on_filtre.imza(filtre or []):
        return None
    if list(h["ozet"].get("turet") or []) != list(turet or []):      # yeni kolonlar BASKA tanimlarla hesaplanmis
        return None
    if kolonlar != var:
        sec = set(kolonlar)
        h = dict(h, ozet=dict(h["ozet"]), dagilim={k: v for k, v in (h.get("dagilim") or {}).items() if k in sec}, kolonlar=kolonlar)
        for alan_ in ("kolon", "dagilim_payda", "takvim_gun"):
            if isinstance(h["ozet"].get(alan_), dict):
                h["ozet"][alan_] = {k: v for k, v in h["ozet"][alan_].items() if k in sec}
    return h


def _ozet_yaz(klasor, tablo, ozet, dagilim=None, hafizadan=None, iz=None):
    """Ozeti taslaga, KATEGORIK kolonlarin deger dagilimini (deger -> satir sayisi) ayri dosyaya yazar: dagilim
    buyuk olabilir, her istekte tasinmaz; kolon basina istenince okunur (dagilim). hafizadan: ozet kalici hafizadan
    alindiysa ASIL hesaplandigi zaman (yeniden hesaplanmadi); yeni hesaplanan ozet hafizaya da yazilir.
    iz: tablonun, ozet hesaplanirkenki PARMAK IZI (tablo_izi.olc): tablo sonradan degisti mi buna gore anlasilir."""
    zaman = time.time()
    ozet = dict(ozet)
    ozet.pop("iz", None)
    # payda: kolonun degerleri ORNEKLEMDEN sayildiysa satir sayilari orneklemdeki sayilardir; oran orneklemin buyuklugune
    # gore hesaplanir (kolon basina; tablonun tamamindan sayilan kolonda tablonun satir sayisi)
    payda = {str(k): int(v) for k, v in (ozet.pop("dagilim_payda", None) or {}).items() if v}
    # takvim: tarih niteligindeki kolonlarin gun basina satir sayilari (gun / ay / yil dokumu istenince bundan cikar)
    takvim_gun = ozet.pop("takvim_gun", None) or {}
    icerik = {"satir": int(ozet.get("satir") or 0), "zaman": zaman, "kolon": dagilim or {}, "payda": payda, "takvim": takvim_gun}
    yol = _dagilim_yolu(klasor, tablo)
    with _KILIT:
        _DAGILIM[yol] = icerik
    metin_yaz(yol, json.dumps(icerik, ensure_ascii=False, default=str))

    kolonlar = []

    def islev(veri):
        t = (veri.get("tablo") or {}).get(tablo)
        if t is not None:
            t["ozet"] = dict(ozet, zaman=zaman, surum=OZET_SURUM, hafizadan=bool(hafizadan), hesap_zaman=hafizadan or zaman, iz=iz)
            t.pop("ozet_dur", None)
            # ozet yeni hesaplandiysa tablo o anki haliyle olculdu: denetim «ayni» (olculemediyse «bilinmiyor»);
            # hafizadan geldiyse denetimi cagiran yapar (iz_denetle)
            if not hafizadan:
                t["iz_denetim"] = dict(tablo_izi.karsilastir(iz, iz) if iz else {"durum": "bilinmiyor", "farklar": [], "neden": ""}, zaman=zaman)
            kolonlar.extend(t.get("kolonlar") or [])
    _guncelle(klasor, islev)
    # TABLO HAFIZASI: ozet tablonun TAMAMINDAN da ORNEKLEMDEN de olsa yazilir (buyuk tabloda ozet hep orneklemdendir; yeni
    # calismada yeniden hesaplanmasin). Tek istisna: hafizada AYNI tablo haliyle (ayni parmak izi) hesaplanmis TAM bir
    # ozet varken orneklemden gelen ozet onun ustune yazilmaz.
    if not hafizadan and kolonlar:
        eski = _hafiza_dosya_oku(_ozet_hafiza_yolu(tablo))
        eski_tam = isinstance(eski, dict) and isinstance(eski.get("ozet"), dict) and eski["ozet"].get("tam") \
            and eski["ozet"].get("surum") == OZET_SURUM and all(k in (eski.get("kolonlar") or []) for k in kolonlar)
        if ozet.get("tam") or not (eski_tam and tablo_izi.ayni(eski.get("iz"), iz)):
            _hafiza_dosya_yaz(_ozet_hafiza_yolu(tablo), json.dumps(
                {"ad": hafiza_anahtari(tablo), "kolonlar": kolonlar, "zaman": zaman, "dagilim": dagilim or {}, "iz": iz,
                 "ozet": dict(ozet, zaman=zaman, surum=OZET_SURUM, hesap_zaman=zaman, dagilim_payda=payda, takvim_gun=takvim_gun)},
                ensure_ascii=False, default=str))
    # KOLON OZETI YENILENDI: dil modelinin yorumu varsa yeni ozetle denetlenir; hataliysa yenilenir, degilse kalir
    # Yorumu OLMAYAN tabloda «Genel Bakış» onayliysa yorum kendiliginden baslar (tablo_yorum.ilk_yorum).
    try:
        if tablo_yorum.ozet_degisti(klasor, tablo) is None:
            tablo_yorum.ilk_yorum(klasor, tablo)
    except Exception:           # pylint: disable=broad-except
        pass


def _ozet_hafizadan(klasor, tablo, en_erken=0.0):
    """Tablonun ozeti hafizada varsa (ve en_erken'den sonra hesaplandiysa) bu calismaya yazar. Doner: yazildi mi."""
    t = (_oku(klasor).get("tablo") or {}).get(tablo)
    if t is None:
        return False
    h = _ozet_hafiza_oku(tablo, t.get("kolonlar") or [], ornek_filtresi(t), sade_turetleri(t))
    if not h or float(h.get("zaman") or 0) < en_erken:
        return False
    _ozet_yaz(klasor, tablo, h["ozet"], h.get("dagilim") or {}, hafizadan=float(h.get("zaman") or 0) or time.time(), iz=h.get("iz"))
    return True


IZ_DENETIM_SN = 300.0       # ayni calismada tablonun parmak izi en sik bu aralikla yeniden olculur (sayfa her acilista ister)


def iz_denetle(klasor, tablo, zorla=False):
    """TABLO DEGISTI MI: tablonun SIMDIKI parmak izi, kolon ozeti hesaplanirkenki izle karsilastirilir; sonuc taslaga
    yazilir (t["iz_denetim"]: {"durum": "ayni" | "degisti" | "bilinmiyor", "farklar", "neden", "zaman", "devralindi"}).
      - Ozetin izi yoksa (bu ozellikten ONCE hesaplanmis ozet) simdiki iz DEVRALINIR: tablo o gunden beri degismedi
        sayilir (buyuk tabloda ozet bosuna yeniden hesaplatilmaz) ve bu acikca yazilir.
      - Tablo degistiyse ve hafizada tablonun SIMDIKI haliyle hesaplanmis bir ozet varsa (baska calismada yenilendi) o
        ozet alinir; yeniden hesap gerekmez.
    Doner: denetim kaydi | None (ozet yok)."""
    t = (_oku(klasor).get("tablo") or {}).get(tablo)
    if t is None or not isinstance(t.get("ozet"), dict):
        return None
    onceki = t.get("iz_denetim") if isinstance(t.get("iz_denetim"), dict) else None
    if onceki and not zorla and time.time() - float(onceki.get("zaman") or 0) < IZ_DENETIM_SN:
        return onceki
    simdi = tablo_izi.olc(tablo, taze=zorla)
    eski = t["ozet"].get("iz")
    devral = not isinstance(eski, dict)
    sonuc = tablo_izi.karsilastir(simdi if devral else eski, simdi)
    if sonuc["durum"] == "degisti":
        h = _ozet_hafiza_oku(tablo, t.get("kolonlar") or [])
        if h and tablo_izi.ayni(h.get("iz"), simdi) and float(h.get("zaman") or 0) > float(t["ozet"].get("hesap_zaman") or 0):
            _ozet_yaz(klasor, tablo, h["ozet"], h.get("dagilim") or {}, hafizadan=float(h.get("zaman") or 0) or time.time(), iz=h.get("iz"))
            sonuc, devral = tablo_izi.karsilastir(h.get("iz"), simdi), False
    kayit = dict(sonuc, zaman=time.time(), devralindi=devral and sonuc["durum"] == "ayni",
                 boyut=simdi.get("boyut"), dosya=simdi.get("dosya"))

    def islev(veri):
        t2 = (veri.get("tablo") or {}).get(tablo)
        if t2 is not None and isinstance(t2.get("ozet"), dict):
            if devral and simdi.get("olculdu"):
                t2["ozet"]["iz"] = simdi
            t2["iz_denetim"] = kayit
    _guncelle(klasor, islev)
    return kayit


def tablo_degisti(t):
    """Kolon ozeti hesaplandiktan sonra tablo DEGISTI (son denetime gore): ozet gecersiz, yeniden hesaplanmali."""
    return isinstance(t, dict) and isinstance(t.get("iz_denetim"), dict) and t["iz_denetim"].get("durum") == "degisti"


DEGISTI_METNI = "«%s» tablosu, kolon özeti hesaplandıktan sonra değişti; özet artık geçerli değil. Önce kolon özetini yeniden hesaplayın."


def ozet_gecerli_iste(t, tablo):
    """Kolon ozetine dayanan islerin (yorum, aciklama, oneri) basinda: tablo degistiyse AdimHatasi."""
    if tablo_degisti(t):
        raise AdimHatasi(DEGISTI_METNI % gorunen_ad(tablo))


def dagilim(durum, tablo, kolon):
    """KATEGORIK kolonun butun degerleri: {"kolon", "satir", "bos", "degerler": [[deger, satir sayisi, oran]]}
    (coktan aza; oran toplam satira gore). Sayilar kolon ozeti hesaplanirken cikar."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    kismi = _kismi(klasor, tablo)
    o = (((kismi["ozet"] if kismi else t.get("ozet")) or {}).get("kolon") or {}).get(kolon) or {}
    if o.get("tur") != "kategorik":
        raise AdimHatasi("«%s» kategorik bir kolon değil; değer dağılımı yok." % kolon)
    veri = {"satir": kismi["ozet"].get("satir"), "kolon": kismi["dagilim"], "payda": kismi["ozet"].get("dagilim_payda")} if kismi \
        else _dagilim_oku(klasor, tablo)
    degerler = (veri.get("kolon") or {}).get(kolon)
    if degerler is None:
        raise AdimHatasi("«%s» kolonunun değerleri bulunamadı; kolon özetini yeniden hesaplayın." % kolon)
    satir = int((veri.get("payda") or {}).get(kolon) or veri.get("satir") or 0)     # (kolon orneklemdense orneklemin satiri)
    return {"kolon": kolon, "satir": satir, "bos": max(0, satir - sum(int(a) for _d, a in degerler)),
            "degerler": [[d, int(a), round(float(a) / satir, 6) if satir else None] for d, a in degerler]}


TAKVIM_GUN_EN_COK = 1100         # takvim isteginde gun dokumunde donen en cok gun (en yeniler; tamami ay / yil dokumunde)


def takvim(durum, tablo, kolon):
    """Tarih niteligindeki kolonun TAKVIMI: {"kolon", "satir", "ozet", "yil": [[yil, satir, oran]], "ay": [["YYYY-AA",
    satir, oran]], "gun": [["YYYY-AA-GG", satir]] (en yeni TAKVIM_GUN_EN_COK gun), "gun_toplam", "eksik_ay": [..]}.
    Sayilar kolon ozeti hesaplanirken (tablonun tamamindan) cikar; burada yalniz dokulur."""
    from fe_agent import tam_ozet
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    kismi = _kismi(klasor, tablo)
    ozet = (kismi["ozet"] if kismi else t.get("ozet")) or {}
    o = (ozet.get("kolon") or {}).get(kolon) or {}
    if not o.get("takvim"):
        raise AdimHatasi("«%s» kolonunun takvimi yok (tarih niteliğinde değil ya da kolon özeti takvimsiz hesaplanmış; "
                         "kolon özetini yeniden hesaplayın)." % kolon)
    gunler = ((kismi["ozet"].get("takvim_gun") if kismi else _dagilim_oku(klasor, tablo).get("takvim")) or {}).get(kolon)
    if gunler is None:
        raise AdimHatasi("«%s» kolonunun takvim sayıları bulunamadı; kolon özetini yeniden hesaplayın." % kolon)
    satir = int(ozet.get("satir") or 0)
    dokum = tam_ozet.takvim_dokumu(gunler, satir)
    ay_duzey = o["takvim"].get("duzey") == "ay"
    return {"kolon": kolon, "satir": satir, "ozet": o["takvim"], "yil": dokum["yil"], "ay": dokum["ay"],
            "gun": [] if ay_duzey else [[g, int(a)] for g, a in gunler[-TAKVIM_GUN_EN_COK:]], "gun_toplam": 0 if ay_duzey else len(gunler)}


def takvim_metni(o):
    """Tarih kolonunun dil modeline giden takvim satiri (sayilari kod hesapladi; dil modeli yalniz okur). Takvim yoksa ""."""
    tk = (o or {}).get("takvim")
    if not tk:
        return ""
    parca = ["en erken %s" % tk["ilk"], "en geç %s" % tk["son"], "aylık veri (her ayda tek dönem)" if tk.get("duzey") == "ay" else "günlük veri",
             "%s farklı ay" % tk["ay"]]
    if tk.get("duzey") != "ay":
        parca += ["%s farklı gün" % tk["gun"], "aralıkta eksik gün %s" % (tk.get("eksik_gun") or 0)]
    parca.append(("aralıkta eksik ay %s (%s)" % (tk["eksik_ay"], ", ".join(tk.get("eksik_ay_liste") or []))) if tk.get("eksik_ay") else "aralıkta eksik ay yok")
    parca.append("bir aydaki satır en az %s, en çok %s" % (tk["ay_en_az"], tk["ay_en_cok"]))
    if tk.get("saatli"):
        parca.append("saat bilgisi var")
    if tk.get("gecersiz"):
        parca.append("tarih olmayan ya da 1900 - 2100 dışı satır %s" % tk["gecersiz"])
    return " · ".join(parca)


# SUREN SPARK ISININ KAYDI (taslakta, tablonun "ozet_kosu" alani): {"kosu", "bas", "iz"}. Kolon ozeti Dataiku isi
# olarak calisirken is baslamadan ONCE yazilir, is bitince (her sonucta) silinir. Webapp'in arka ucu is surerken yeniden
# baslarsa (HTML / kod kaydedilince olur) bellekteki is durumu silinir ama Dataiku'daki is surer: sayfa acilinca bu
# kayittan isin SURDUGU anlasilir ve ona YENIDEN BAGLANILIR (ozet_devam_dene); is o arada bittiyse sonucu dogrudan alinir.
def _kosu_yaz(klasor, tablo, kayit):
    def islev(veri):
        t2 = (veri.get("tablo") or {}).get(tablo)
        if t2 is not None:
            if kayit:
                t2["ozet_kosu"] = kayit
            else:
                t2.pop("ozet_kosu", None)
    try:
        _guncelle(klasor, islev)
    except Exception:           # pylint: disable=broad-except
        pass                    # (kayit yazilamadi: yalniz yeniden baglanma olmaz; hesap etkilenmez)


_DEVAM_ARANDI = set()       # (klasor, tablo): kaydi olmayan suren is bu surecte bir kez aranir


SAHIPSIZ_SONUC_SN = 3 * 24 * 3600      # sahipsiz kalmis BITMIS isin sonucu en cok bu kadar eskiyse kullanilir


def _sahipsiz_kosu(klasor, tablo, t=None):
    """Suren is KAYDI YOKKEN bu tablonun sahipsiz kalmis ozet isi: {"kosu", "bas"} | None. Uc durum (sirayla):
      1) isin kilidi hala bu calismada ve bu tablo icin (arka uc is surerken yeniden baslamis; kayit yazilamamis);
      2) KILITSIZ SUREN IS: son ozet istegi bu tablo icin ve Dataiku'da ozet isi HALA SURUYOR (webapp isi beklemeyi
         birakmis ya da kayit silinmis): ise yeniden baglanilir. Yeni is baslatmak o isi DURDURURDU (saatlerin hesabi);
      3) KILITSIZ BITMIS IS: son ozet isteginin sonucu yazilmis ama okunmamis: sonuc kullanilir (en cok SAHIPSIZ_SONUC_SN
         eski ve bu calismadaki ozetten YENI ise).
    2 ve 3 icin: kilit baska bir calismada ve taze ise (o calisma isi izliyor) dokunulmaz; istek baska kolonlarla
    calistiysa (kolon secimi farkli) kullanilmaz. t: tablonun taslak kaydi (kolon secimi, eldeki ozet)."""
    try:
        from fe_agent import ozet_spark, spark_is
        istek = spark_is.istek_kaydi("ozet")
        if istek.get("veri_seti") != tablo or not istek.get("kosu_id") or istek.get("mod"):
            return None                 # (mod: ayni recipe'in kimlik ici profil kosusu; ozet degildir)
        kosu = str(istek["kosu_id"])
        if on_filtre.imza(istek.get("filtre") or []) != on_filtre.imza(ornek_filtresi(t if isinstance(t, dict) else {})):
            return None                 # is BASKA bir on filtreyle calisti
        if list(istek.get("turet") or []) != sade_turetleri(t if isinstance(t, dict) else {}):
            return None                 # is BASKA yeni kolon tanimlariyla calisti
        kilit = spark_is.kilit_bilgisi("ozet")
        taze = 0 <= spark_is.kilit_yasi(kilit) < spark_is.sure()
        if kilit.get("sahip") == klasor and kilit.get("veri_seti") == tablo:
            if taze:
                return {"kosu": kosu, "bas": float(kilit["zaman"])}
        elif kilit.get("sahip") and taze:
            return None                 # baska bir calisma isi izliyor
        t = t if isinstance(t, dict) else {}
        istenen = sorted(str(k).lower() for k in (istek.get("kolonlar") or []))
        secili = sorted(str(k).lower() for k in (t.get("kolonlar") or [])) if t.get("kolon_secim") else []
        if istenen != secili:
            return None
        depo = spark_is.klasor("AMP_OZET")
        if spark_is.suren_is_var("ozet"):
            ilerleme = spark_is.json_oku(depo, ozet_spark.adim_yolu(tablo))
            gecen = float(ilerleme.get("gecen") or 0) if isinstance(ilerleme, dict) and ilerleme.get("kosu_id") == kosu else 0.0
            return {"kosu": kosu, "bas": time.time() - gecen}       # (baslangic: isin son yazdigi «gecen» sureden; yaklasik)
        sonuc = spark_is.json_oku(depo, ozet_spark.sonuc_yolu(tablo))
        if not isinstance(sonuc, dict) or sonuc.get("kosu_id") != kosu:
            return None
        import datetime
        bitis = datetime.datetime.fromisoformat(str(sonuc.get("_bitis"))).timestamp()
        eldeki = float(((t.get("ozet") or {}).get("hesap_zaman")) or 0)
        if not 0 <= time.time() - bitis < SAHIPSIZ_SONUC_SN or bitis <= eldeki:
            return None
        return {"kosu": kosu, "bas": bitis - float(sonuc.get("gecen") or 0)}
    except Exception:           # pylint: disable=broad-except
        return None


def ozet_devam_dene(klasor, tablo, t, ara=False):
    """Tablonun suren Spark isi kaydi var ama BU SUREC onu tanimiyorsa (arka uc yeniden basladi) isi «calisiyor» diye
    kaydeder ve arka planda yeniden baglanir. Her surecte kayit basina bir kez. ara: kayit yoksa isin kilidinden de
    aranir (Dataiku'ya sorulur; sayfa verisi kurulurken degil, kullanicinin isteginde). Doner: baglanildi mi."""
    with _KILIT:
        if (klasor, tablo, "ozet") in _ISLER:       # bu surec isi biliyor (suruyor ya da bitti)
            return False
        aranacak = ara and (klasor, tablo) not in _DEVAM_ARANDI
        if ara:
            _DEVAM_ARANDI.add((klasor, tablo))
    kosu = t.get("ozet_kosu") if isinstance(t.get("ozet_kosu"), dict) else None
    if (not kosu or not kosu.get("kosu")) and aranacak and not sunucu_tablo.sunucu_mu(tablo):
        kosu = _sahipsiz_kosu(klasor, tablo, t)
        if kosu:
            _kosu_yaz(klasor, tablo, dict(kosu))
    if not kosu or not kosu.get("kosu"):
        return False
    with _KILIT:
        if (klasor, tablo, "ozet") in _ISLER:
            return False
        _ISLER[(klasor, tablo, "ozet")] = {"durum": "calisiyor", "hata": "", "bas": float(kosu.get("bas") or time.time()), "bit": None,
                                           "asama": "süren Spark işi aranıyor", "dur": False, "yol": "is"}
    threading.Thread(target=_ozet_calistir, args=(klasor, tablo, dict(kosu)), daemon=True).start()
    return True


def _kismi_imza(ozet, dagilim):
    """Kismi ozetin ICERIK imzasi: gorev ilerlemesi, kalan sure ve haber suresi DISINDA her sey."""
    govde = {k: v for k, v in (ozet or {}).items() if k not in ("adimlar", "haber_sn")}
    adimlar = [{k: v for k, v in a.items() if k not in ("gorev", "kalan")} for a in (ozet or {}).get("adimlar") or []]
    try:
        return json.dumps([govde, adimlar, sorted((str(k), len(v or [])) for k, v in (dagilim or {}).items())], sort_keys=True, default=str)
    except Exception:           # pylint: disable=broad-except
        return str(time.time())


def _yeni_kolonlu(ornek, turet):
    """Ilk satirlara YENI kolonlari ekler (kolon tipleri ve kisisel veri denetimi onlari da gorsun). Tanimlar SIRAYLA, tek
    tek eklenir; eklenemeyen atlanir. BASKA TABLODAN alinan kolon ilk satirlarda HESAPLANMAZ (oteki tablo burada okunmaz):
    o kolon ve ona bakan yeni kolonlar atlanir (ilk_satir_atlanan)."""
    for x in turet or []:
        if duzenleme.tur(x) == "ekle":
            continue
        try:
            ornek = duzenleme.pandas_uygula(ornek, [x])
        except Exception:           # pylint: disable=broad-except
            pass
    return ornek


def ilk_satir_atlanan(t):
    """Ilk satirlarda GOSTERILMEYEN yeni kolonlar: baska tablodan alinanlar ve (zincirle) onlara bakanlar."""
    yok = []
    for x in sade_turetleri(t):
        try:
            bakilan = duzenleme.kullanilan(x)
        except Exception:       # pylint: disable=broad-except
            bakilan = []
        if duzenleme.tur(x) == "ekle" or any(k in yok for k in bakilan):
            yok.append(x["ad"])
    return yok


def _ozet_calistir(klasor, tablo, devam=None):
    from fe_agent import tam_ozet
    with _KILIT:        # isin kaydi: tablo sayfadan cikarilsa da (kayit listeden dusse de) «dur» isareti buradan okunur
        kayit = _ISLER.setdefault((klasor, tablo, "ozet"), {})
    kosu_yazildi = [bool(devam)]

    def dur():
        return bool(kayit.get("dur"))

    def kismi_yaz(ozet, dagilim):
        """Hesap surerken gelen degerler (ozet None: kismi sonuc kalkar). Is bittikten sonra gelen cagri yok sayilir."""
        with _KILIT:
            if ozet is None or kayit.get("durum") != "calisiyor":
                _OZET_KISMI.pop((klasor, tablo), None)
            else:
                # zaman yalniz ICERIK degisince ilerler: gorev ilerlemesi, kalan sure ve «haber yok» suresi 20-30 saniyede bir
                # yenilenir; onlar icin zaman degisseydi sayfa ozet bolumunu her seferinde bastan cizer, acik listeler kapanirdi
                imza = _kismi_imza(ozet, dagilim)
                onceki = _OZET_KISMI.get((klasor, tablo)) or {}
                zaman = onceki["ozet"]["zaman"] if onceki.get("imza") == imza else time.time()
                _OZET_KISMI[(klasor, tablo)] = {"ozet": dict(ozet, zaman=zaman, surum=OZET_SURUM), "dagilim": dagilim or {}, "imza": imza}
    with _KILIT:
        _OZET_KISMI.pop((klasor, tablo), None)
    _is_yaz(klasor, tablo, "ozet", durum="calisiyor", bas=float((devam or {}).get("bas") or time.time()), bit=None, hata="",
            asama="süren Spark işi aranıyor" if devam else "sırada bekliyor", ayrinti="", neden="")
    try:
        # SIRA: ozet isleri tek tek calisir. Beklerken «Durdur» hemen etki eder (sira gelmesi beklenmez).
        while not _OZET_SIRA.acquire(timeout=1.0):
            if dur():
                raise tam_ozet.Durduruldu()
        hazir = False
        try:
            with _KILIT:
                _OZET_CALISAN.update(klasor=klasor, tablo=tablo, kayit=kayit, bas=time.time())
            if dur():
                raise tam_ozet.Durduruldu()
            # Bu is sirada beklerken AYNI TABLONUN ozeti baska bir calismada hesaplandiysa o kullanilir.
            hazir = _ozet_hafizadan(klasor, tablo, en_erken=float(kayit.get("bas") or time.time()))
            if not hazir and devam:
                # YENIDEN BAGLANMA: yeni is baslatilmaz; suren isin bitmesi beklenir (ilerleme ve kismi sonuc ayni bicimde
                # gelir), bitmisse sonucu okunur. Parmak izi isin BASINDA alinan izdir (kayitta).
                t = (_oku(klasor).get("tablo") or {}).get(tablo) or {}
                ornek = _satir_oku(tablo, ONERI_SATIR)
                if t.get("kolon_secim") and t.get("kolonlar"):
                    ornek = ornek[[c for c in ornek.columns if str(c) in set(str(k) for k in t["kolonlar"])]]
                iz = devam.get("iz") if isinstance(devam.get("iz"), dict) else tablo_izi.olc(tablo, taze=True)
                # (suren is BASLARKENKI on filtreyle calisiyor: kayitta yazar; kayit eskiyse simdiki filtre)
                filtre_ = list(devam.get("filtre") or []) if "filtre" in devam else ornek_filtresi(t)
                turet_ = list(devam.get("turet") or []) if "turet" in devam else sade_turetleri(t)
                ornek = _yeni_kolonlu(ornek, turet_)
                ozet, dag = tam_ozet.spark_ozet(tablo, ornek, klasor, ilerleme=lambda m: _is_yaz(klasor, tablo, "ozet", asama=m),
                                                kismi=kismi_yaz, dur=dur, devam=devam)
                if dur() and not ozet.get("ornek"):
                    raise tam_ozet.Durduruldu()
            elif not hazir:
                _is_yaz(klasor, tablo, "ozet", asama="ilk satırlar okunuyor")
                t = (_oku(klasor).get("tablo") or {}).get(tablo) or {}
                ornek = _satir_oku(tablo, ONERI_SATIR)           # kolon tipleri ve kisisel veri denetimi icin
                # PARMAK IZI hesabin BASINDA alinir: hesap surerken tablo degisirse sonraki denetimde yakalanir
                iz = tablo_izi.olc(tablo, taze=True)
                filtre_ = ornek_filtresi(t)        # ON FILTRE: ozet yalniz bu satirlardan
                turet_ = sade_turetleri(t)          # YENI KOLONLAR: tablonun kolonu gibi ozetlenir (filtreden once eklenir)
                ornek = _yeni_kolonlu(ornek, turet_)

                def kosu_bildir(kosu, _iz=iz, baslama=None, _filtre=filtre_, _turet=turet_):
                    # baslama: Dataiku'nun isi baslatma suresi (ilk olculdugunde ikinci kez bildirilir; yeniden baglanmada kullanilir)
                    kosu_yazildi[0] = True
                    kosu_kaydi = {"kosu": kosu, "bas": float(kayit.get("bas") or time.time()), "iz": _iz, "filtre": list(_filtre), "turet": list(_turet)}
                    if baslama is not None:
                        kosu_kaydi["baslama"] = round(max(0.0, float(baslama)), 1)
                    _kosu_yaz(klasor, tablo, kosu_kaydi)
                ozet, dag = tam_ozet.hesapla(tablo, ornek, t.get("tur"), kosu_bildir=kosu_bildir, tam_tarama=bool(kayit.get("tam")), filtre=filtre_, turet=turet_,
                                             ilerleme=lambda m: _is_yaz(klasor, tablo, "ozet", asama=m), dur=dur, sahip=klasor,
                                             ayrinti=lambda m, n="": _is_yaz(klasor, tablo, "ozet", ayrinti=m, neden=n),
                                             kismi=kismi_yaz, spark_yolu=str(kayit.get("yol") or ""),
                                             # orneklem kullanicinin soyledigi DONEM ve SEGMENT kolonlarina gore secilir
                                             # (yeni kolon dosyalarda durmaz: dosya haritasiyla yayilan hizli tarama ona gore yayilamaz)
                                             katman={"donem": [k for k in roller(t)["donem"]["kolonlar"] if k not in turet_adlari(t)],
                                                     "segment": [k for k in roller(t)["segment"]["kolonlar"] if k not in turet_adlari(t)]},
                                             # KOLON SECIMI: cikarilan kolonlarin ozeti HESAPLANMAZ
                                             kolonlar=list(t.get("kolonlar") or []) if t.get("kolon_secim") else None)
        finally:
            with _KILIT:
                _OZET_CALISAN.clear()
            _OZET_SIRA.release()
        if not hazir:
            # ozetin HANGI on filtreyle hesaplandigi ozetle birlikte saklanir (veritabani yolunda filtre uygulanmaz: bos)
            ozet["filtre"] = [] if ozet.pop("filtre_uygulanmadi", None) else list(filtre_)
            ozet["filtre_istenen"] = list(filtre_)
            ozet["turet"] = list(turet_)            # (ozet hangi yeni kolon tanimlariyla hesaplandi)
            _ozet_yaz(klasor, tablo, ozet, dag, iz=iz)
        else:
            iz_denetle(klasor, tablo, zorla=True)
        _is_yaz(klasor, tablo, "ozet", durum="bitti", bit=time.time(), asama="")
    except tam_ozet.Durduruldu:
        def islev(veri):
            t2 = (veri.get("tablo") or {}).get(tablo)
            if t2 is not None:
                t2["ozet_dur"] = True       # kullanici durdurdu: sayfa yeniden acilinca kendiliginden baslamaz
        try:
            _guncelle(klasor, islev)
        except Exception:       # pylint: disable=broad-except
            pass
        _is_yaz(klasor, tablo, "ozet", durum="durduruldu", bit=time.time(), asama="", hata="")
    except tam_ozet.DevamYok:
        # yeniden baglanilacak is yok ve sonucu da yok: is, arka uc yeniden baslarken ya da Dataiku'da durmus
        _is_yaz(klasor, tablo, "ozet", durum="hata", bit=time.time(), asama="",
                hata="Önceki kolon özeti hesabı tamamlanmadan durmuş (Dataiku'da süren işi ve sonucu yok). Özeti yeniden hesaplayın.")
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("01.1 kolon özeti hesaplanamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        # Spark webapp icinde calistirilamadiysa hatanin tamami (asama, Python hatasi, ortam) ekranda acilir
        _is_yaz(klasor, tablo, "ozet", durum="hata", bit=time.time(), asama="",
                hata=re.sub(r"\s+", " ", str(e))[:500] or e.__class__.__name__,
                surec=hasattr(e, "asama") and hasattr(e, "ayrinti"), ayrinti=str(getattr(e, "ayrinti", "") or ""))
    finally:
        with _KILIT:
            _OZET_KISMI.pop((klasor, tablo), None)
        if kosu_yazildi[0]:         # is bitti (her sonucta): suren is kaydi kalkar
            _kosu_yaz(klasor, tablo, None)


# COK BUYUK TABLODA VARSAYILAN: HIZLI TARAMA + KESIN ADIMLAR; kalan olculerin tam taramasi ISTEGE BAGLI («Tamamını Tara»).
# Varsayilan hesap sunlari tablonun TAMAMINDAN, kesin verir: satir sayisi, bos orani, en kucuk / en buyuk (dosya
# bilgilerinden), kategorik kolonlarin BUTUN degerleri, tarih kolonlarinin takvimi. Ortalama, sapma, yuzdelik ve farkli deger
# sayisi hizli taramadan gelir («Yaklaşık»). NEDEN: bu tablo bir kez gorulup DUZENLENIR (on filtre, turetme, kolon secimi ->
# sade tablo); o kararlar icin gerekenler kesin adimlarda vardir. Kalan olculerin tam taramasi 16,7 milyar satirda
# TAHMINEN ~11 saat (2 yurutucu x 8 cekirdek; hizli taramanin suresinden dogrusal hesap) ve karara bir sey katmaz. Kesin olculer SADE tabloda (kucuk) hesaplanir.
# True: hizli taramadan sonra tablonun tamami da taranir.
OZET_TAM_TARAMA_VARSAYILAN = False


def ozet_baslat(durum, tablo, esli=False, zorla=False, yol="", yalniz_hafiza=False, tam=None):
    """Tablonun kolon ozetini TABLONUN TAMAMINDAN arka planda hesaplar ve taslaga yazar (isler sirayla calisir).
    Bu calismada guncel ozeti olmayan tablonun ozeti kalici hafizada varsa (baska bir calismada hesaplanmis) o
    kullanilir, is baslamaz. zorla («Yeniden Hesapla»): hafizaya bakilmaz, bastan hesaplanir.
    yol "is": Spark DATAIKU ISI olarak calisir (kullanici istedi); bos: webapp surecinin icinden (is acilmaz).
    tam: COK BUYUK tabloda hizli taramadan sonra tablonun tamami da taranir mi. None: OZET_TAM_TARAMA_VARSAYILAN
    (taranmaz); False: hizli taramadan sonra durulur (olculer yaklasik; kategorik degerler ve kesin olculer yine tablonun
    tamamindan); True («Tamamını Tara»): kalan olculer de tablonun tamamindan."""
    tam = OZET_TAM_TARAMA_VARSAYILAN if tam is None else bool(tam)
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    o = t.get("ozet") or {}
    # ARKA UC YENIDEN BASLADIYSA: bu tablonun Dataiku'da SUREN (ya da o arada bitmis) ozet isine yeniden baglanilir;
    # yeni is baslatilmaz. «Yeniden Hesapla» (zorla) bastan hesaplar.
    if not zorla and ozet_devam_dene(klasor, tablo, t, ara=True):
        return
    with _KILIT:
        calisiyor = (_ISLER.get((klasor, tablo, "ozet")) or {}).get("durum") == "calisiyor"
    if not zorla and not calisiyor:
        # bu calismada (guncel surumle) ozet YOKSA tablo hafizasindaki kullanilir (tam ya da orneklem); VARSA korunur
        alindi = o.get("surum") != OZET_SURUM and _ozet_hafizadan(klasor, tablo)
        if alindi or o.get("surum") == OZET_SURUM:
            # TABLO DEGISTI MI: ozetin parmak izi tablonun simdiki haliyle karsilastirilir (tablo okunmaz)
            try:
                iz_denetle(klasor, tablo)
            except Exception:       # pylint: disable=broad-except
                pass
        if alindi:
            return
    if yalniz_hafiza:           # hesap BASLATILMAZ (kullanici «Özeti Hesapla» ile baslatir)
        return
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "ozet")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "ozet")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None,
                                           "asama": "sırada bekliyor", "dur": False, "yol": "is" if yol == "is" else "", "tam": bool(tam)}
    if esli:
        _ozet_calistir(klasor, tablo)
    else:
        threading.Thread(target=_ozet_calistir, args=(klasor, tablo), daemon=True).start()


# ORNEKLEM VERI SETI: kolon ozetinin sectigi orneklem (ayni dosyalar) FIZIKSEL bir Dataiku veri seti olarak yazilir
# (fe_agent/ornek_spark.py; Dataiku isi). Veri seti kaynak tablonun baglantisinda kurulur.
def ornek_adi(tablo):
    """Orneklem veri setinin adi: <tablo>_ORNEK (yalniz harf, rakam ve _)."""
    return re.sub(r"[^A-Za-z0-9_]", "_", gorunen_ad(tablo).split(".")[-1])[:50] + "_ORNEK"


# KIMLIK BAZLI ORNEKLEM (fe_agent/ornek_spark.py): tablonun «Tekil Kimlik» rolu seciliyse orneklem veri seti rastgele
# dosyalardan DEGIL, kimlik bazinda kurulur: secilen kimligin butun satirlari; hedefte az olan sinif en az 1 / 10; secilen
# kimliklerin islemlerinde gecen KARSI TARAFLARIN (alici / gonderen; t["ornek_taraf"]) tablodaki butun satirlari.
# KARSI TARAF ISTEGE BAGLIDIR: tabloda ikinci bir taraf kimligi yoksa (tek kimlikli tablo; kimlik basina tek satir da
# olabilir) hic secilmez; orneklem yalniz secilen kimliklerin satirlarindan olusur.
ORNEK_TARAF_EN_COK = 6
# ORNEKLEM STRATEJISI: dogru orneklem TABLODAN TABLOYA degisir (her kimligin tek satiri olan tabloda rastgele satir yeter;
# islem tablosunda kimlik bazli gerekir). Orneklem veri seti olusturulmadan ONCE kullaniciya sorulur ve tabloyla saklanir
# (t["ornek_strateji"] = {"yontem", "az_pay", "hedef_satir"}); yontem secilmeden is baslamaz.
ORNEK_YONTEMLER = (
    ("kimlik", "Kimlik bazlı", "Kimlik seçilir: seçilen kimliğin bütün satırları alınır. Bir kimliğin birden çok satırı olan tablolar (işlem, hareket) için; kimlik başına tek satırlı tabloda da çalışır. Hedef dengesi yalnız bu yöntemde kurulur"),
    ("satir", "Rastgele satır", "Her satır aynı olasılıkla seçilir. Her kimliğin tek satırı olan tablolar (müşteri, başvuru) için; işlem tablosunda bir kimliğin satırlarını böler"),
    ("dosya", "Rastgele dosyalar", "Kolon özetinin hızlı taramasında okunan dosyalar alınır (dönem / segment rolü varsa onlara göre). En hızlısı; bir kimliğin satırlarını böler"))
# HEDEF DENGESI: hedefte az olan sinifin orneklemdeki EN AZ payi. Hazir secenekler YUZDE olarak gosterilir; kullanici
# %0 - %100 arasinda kendi degerini de yazabilir (0 = dengeleme yok; 1 = yalniz az olan sinifin kimlikleri).
ORNEK_AZ_PAYLAR = ((0.0, "Dengeleme yok"), (0.05, "%5"), (0.1, "%10"), (0.2, "%20"), (0.5, "%50"))
ORNEK_BUYUKLUKLER = (10000000, 50000000, 100000000, 500000000)
# AZ OLAN SINIFIN TAMAMI (yalniz kimlik bazli; hedef_satir = 0): buyuklugu satir hedefi degil AZ SINIF belirler: hedefte
# az olan sinifin butun kimlikleri alinir, oteki siniftan secilen yuzdeyi tutturacak kadar doldurulur.
ORNEK_AZ_HEPSI = 0
ORNEK_AZ_PAY_VARSAYILAN = 0.1
ORNEK_BUYUKLUK_VARSAYILAN = 100000000


def ornek_stratejisi(t):
    """Tablonun orneklem stratejisi: {"yontem": "" (SECILMEDI) | "kimlik" | "satir" | "dosya", "az_pay", "hedef_satir"}."""
    ham = t.get("ornek_strateji") if isinstance(t.get("ornek_strateji"), dict) else {}
    yontem = ham.get("yontem") if ham.get("yontem") in [y[0] for y in ORNEK_YONTEMLER] else ""
    az = ham.get("az_pay")
    az = az if isinstance(az, (int, float)) and not isinstance(az, bool) and 0.0 <= az <= 1.0 else ORNEK_AZ_PAY_VARSAYILAN
    buyukluk = ham.get("hedef_satir") if ham.get("hedef_satir") in ORNEK_BUYUKLUKLER or (ham.get("hedef_satir") == ORNEK_AZ_HEPSI and yontem == "kimlik" and not isinstance(ham.get("hedef_satir"), bool)) \
        else ORNEK_BUYUKLUK_VARSAYILAN
    st = {"yontem": yontem, "az_pay": float(az), "hedef_satir": int(buyukluk)}
    if ham.get("donem_denge") is True and yontem == "kimlik":       # (yalniz ACIKKEN yazilir: onceki orneklemlerin imzasi degismesin)
        st["donem_denge"] = True
    return st


def ornek_donem_dengesi(veri, tablo):
    """DONEM ICINDE DENGE (kimlik bazli orneklem; ornek_spark.donem_planlari): {"olur", "neden", "kolonlar": donem kolonlari,
    "secili"}. Hedef dengesi her donemde AYRI kurulur. Kosullar: donem kolonu secili, donem kolonlarinin HEPSI tekil kimligin
    parcasi (ornekleme birimi kimlik - donem cifti; yoksa bir kimlik birden cok doneme yayilir ve hangi doneme sayilacagi
    belirsizdir) ve hedef biliniyor."""
    t = (veri.get("tablo") or {}).get(tablo) or {}
    rl, st = roller(t), ornek_stratejisi(t)
    donem, kimlik = list(rl["donem"]["kolonlar"]), list(rl["kimlik"]["kolonlar"])
    neden = ""
    if not donem:
        neden = "Dönem kolonu seçili değil"
    elif [d for d in donem if d not in kimlik]:
        neden = "Dönem kolonu (%s) tekil kimliğin parçası değil: bir kimlik birden çok döneme yayılıyorsa hangi döneme sayılacağı belirsizdir. Tekil kimliğe dönem kolonunu ekleyin" % ", ".join(d for d in donem if d not in kimlik)
    elif not ornek_hedefi(veri, tablo):
        neden = "Hedef bilinmiyor: denge kurulamaz"
    return {"olur": not neden, "neden": neden, "kolonlar": donem, "secili": bool(st.get("donem_denge"))}


def ornek_yontem_durumu(t, tablo):
    """[{"kod", "ad", "aciklama", "olur", "neden"}]: her yontem bu tabloda secilebilir mi, degilse neden."""
    kimlik = bool(roller(t)["kimlik"]["kolonlar"])
    dosya = bool((t.get("ozet") or {}).get("ornek_dosyalar"))
    neden = {"kimlik": "" if kimlik else "Önce tablonun «Tekil Kimlik» kolonunu seçin",
             "dosya": "" if dosya else "Kolon özetinde hızlı tarama yok (yalnız çok büyük tabloda yapılır)", "satir": ""}
    return [{"kod": k, "ad": ad, "aciklama": ac, "olur": not neden[k], "neden": neden[k]} for k, ad, ac in ORNEK_YONTEMLER]


def ornek_strateji_kaydet(durum, tablo, govde):
    """Stratejinin gonderilen alanlarini kaydeder (yontem / az_pay / hedef_satir)."""
    klasor = _klasor(durum)
    govde = govde if isinstance(govde, dict) else {}

    def islev(veri):
        t = _tablo(veri, tablo)
        st = ornek_stratejisi(t)
        if "yontem" in govde:
            if govde["yontem"] not in [y[0] for y in ORNEK_YONTEMLER]:
                raise AdimHatasi("Örneklem yöntemi geçersiz.")
            st["yontem"] = govde["yontem"]
        if "az_pay" in govde:
            try:                                    # pay (0 - 1): hazir seceneklerden biri ya da kullanicinin yazdigi yuzde / 100
                az = float(govde["az_pay"])
            except (TypeError, ValueError):
                az = -1.0
            if isinstance(govde["az_pay"], bool) or not 0.0 <= az <= 1.0:      # (NaN da burada elenir)
                raise AdimHatasi("Hedef dengesi %0 ile %100 arasında olmalı.")
            st["az_pay"] = round(az, 4)
        if "hedef_satir" in govde:
            try:
                n = int(govde["hedef_satir"])
            except (TypeError, ValueError):
                n = 0
            if n not in ORNEK_BUYUKLUKLER and not (n == ORNEK_AZ_HEPSI and govde["hedef_satir"] in (0, "0") and st["yontem"] == "kimlik"):
                raise AdimHatasi("Örneklem büyüklüğü geçersiz.")
            st["hedef_satir"] = n
        if st["yontem"] != "kimlik" and st["hedef_satir"] == ORNEK_AZ_HEPSI:       # (az sinifin tamami yalniz kimlik bazlida)
            st["hedef_satir"] = ORNEK_BUYUKLUK_VARSAYILAN
        if "donem_denge" in govde:
            if govde["donem_denge"] in (True, 1, "1"):
                dd = ornek_donem_dengesi(veri, tablo)
                if st["yontem"] != "kimlik":
                    raise AdimHatasi("Dönem içinde denge yalnız kimlik bazlı örneklemde kurulur.")
                if not dd["olur"]:
                    raise AdimHatasi("Dönem içinde denge kurulamıyor: %s." % dd["neden"])
                st["donem_denge"] = True
            else:
                st.pop("donem_denge", None)
        if st["yontem"] != "kimlik":
            st.pop("donem_denge", None)
        t["ornek_strateji"] = st
    _guncelle(klasor, islev)


# ON FILTRE (fe_agent/on_filtre.py): orneklem secilmeden ONCE tablonun hangi satirlarinin evren sayilacagi. Tabloyla
# saklanir (t["ornek_filtre"]); kaynak veriyi degistirmez. Kolon turleri tablonun semasindan (t["tur"]).
def ornek_filtresi(t):
    """Tablonun (hala var olan kolonlara dayanan) on filtresi: temiz kosul listesi."""
    var = set(butun_kolonlar(t))     # (filtre YENI kolonlara da bakabilir: yeni kolonlar filtreden once eklenir)
    return [dict(k) for k in (t.get("ornek_filtre") or []) if isinstance(k, dict) and k.get("kolon") in var]


def ornek_filtre_kaydet(durum, tablo, filtre):
    """On filtreyi dogrulayip kaydeder (bos liste: filtre yok)."""
    klasor = _klasor(durum)

    def islev(veri):
        t = _tablo(veri, tablo)
        try:
            temiz = on_filtre.dogrula(filtre, t.get("tur") or {}, butun_kolonlar(t))
        except ValueError as e:
            raise AdimHatasi(str(e))
        # (kosullarin TAM listesi: hazirlik adimlarina islenir; var olan kosul adiminda kalir, yenisi sona eklenir)
        _hazirlik_yaz(tablo, t, hazirlik.filtre_degistir(hazirlik_adimlari(t), temiz), veri)
    _guncelle(klasor, islev)


def ornek_filtre_kolonlari(t):
    """[{"ad", "aile"}]: filtrede kullanilabilecek kolonlar ve aileleri (sayi / tarih / metin)."""
    tur = t.get("tur") or {}
    return [{"ad": k, "aile": on_filtre.aile(tur.get(k))} for k in butun_kolonlar(t)]


def ornek_ayar_imzasi(veri, tablo):
    """Orneklemi BELIRLEYEN ayarlarin kisa ozeti (strateji, filtre, karsi taraf, hedef, kimlik, kolon secimi): kayitli
    orneklem bu ayarlarla mi kuruldu, ekranda bununla anlasilir."""
    import hashlib
    t = (veri.get("tablo") or {}).get(tablo) or {}
    st = ornek_stratejisi(t)
    govde = {"st": st, "filtre": ornek_filtresi(t), "kolonlar": list(t.get("kolonlar") or []) if t.get("kolon_secim") else None}
    if sade_turetleri(t):               # (yalniz varsa: yeni kolonu olmayan tablolarin onceki imzasi degismesin)
        govde["turet"] = sade_turetleri(t)
    if st["yontem"] == "kimlik":
        govde.update(kimlik=list(roller(t)["kimlik"]["kolonlar"]), hedef=ornek_hedefi(veri, tablo), taraf=ornek_taraflari(t))
    else:
        govde["st"] = dict(st, az_pay=None)
    return hashlib.sha1(json.dumps(govde, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:12]


def ornek_hedefi(veri, tablo):
    """Kimlik bazli orneklemde HEDEFIN nereden okunacagi: {"kolon"} (bu tablonun hedef rolu) | {"tablo", "kimlik",
    "kolon"} (sayfadaki baska bir Dataiku veri seti: «hedef baska tablodan» tanimi (hedef_ek) ya da, o yoksa, hedef rolu
    ve AYNI SAYIDA kimlik kolonu secili tablo; kimlikler sirayla eslestirilir) | None (hedef yok: denge kurulamaz)."""
    t = (veri.get("tablo") or {}).get(tablo) or {}
    rl = roller(t)
    if rl["hedef"]["kolonlar"]:
        return {"kolon": rl["hedef"]["kolonlar"][0]}
    kimlik = rl["kimlik"]["kolonlar"]
    # HEDEF BASKA TABLODAN ALINIYORSA (hedef_ek) ve tekil kimlik kolonlarinin HEPSI eslesme kolonlarindaysa: orneklem hedefi o
    # tanimdan okur. Eslesmede kimlik disinda kolon da varsa (or. donem) kimligin hedefi o satirlarin EN BUYUGUDUR (herhangi
    # birinde 1 ise 1; ornek_spark.kimlik_ornegi kimlik basina boyle toplar).
    h = hedef_ek(t)
    if h and kimlik and not hedef_ek_denetle(veri, tablo, h) and all(k in [sol for sol, _sag in h["anahtar"]] for k in kimlik):
        esle = dict((sol, sag) for sol, sag in h["anahtar"])
        return {"tablo": h["tablo"], "kimlik": [esle[k] for k in kimlik], "kolon": h["kolon"]}
    for ad in veri.get("tablolar") or []:
        if ad == tablo or sunucu_tablo.sunucu_mu(ad):
            continue
        r2 = roller((veri.get("tablo") or {}).get(ad) or {})
        if r2["hedef"]["kolonlar"] and kimlik and len(r2["kimlik"]["kolonlar"]) == len(kimlik):
            return {"tablo": ad, "kimlik": list(r2["kimlik"]["kolonlar"]), "kolon": r2["hedef"]["kolonlar"][0]}
    return None


# ===========================================================================
# HEDEFI BASKA TABLODAN ALMA (t["hedef_ek"]): hedef kolonu bu tabloda yoksa, sayfadaki BASKA bir Dataiku veri setinden ORTAK
# KOLONLARLA (left join) alinir. Tanim bir AYARDIR: {"tablo": oteki tablo, "kolon": oradaki hedef kolonu, "anahtar": [[bu
# tablonun kolonu, oteki tablonun kolonu], ...], "ad": sade tabloda kolonun adi}. Ayri bir kopya YAZILMAZ: kolon SADE TABLO
# yazilirken (en son adim; ozetleme varsa ondan SONRA) eklenir ve sade tablonun hedef rolu olur. Kimlik bazli orneklem de
# hedefi bu tanimdan okur (eslesen kolonlar tekil kimlikle ayniysa). Is, oteki tabloda ayni anahtar icin birden cok satir
# varsa DURUR (left join satirlari cogaltirdi).
# ===========================================================================
HEDEF_EK_ANAHTAR_EN_COK = 6
_HEDEF_AD = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,29}$")


def _hedef_ek_adaylari(veri, tablo):
    """Hedefin alinabilecegi tablolar: sayfadaki OTEKI Dataiku veri setleri (bu tablonun sade tablosu ve gizli kayitlar haric)."""
    cikti = []
    for ad in veri.get("tablolar") or []:
        t2 = (veri.get("tablo") or {}).get(ad) or {}
        if ad == tablo or sunucu_tablo.sunucu_mu(ad) or soyundan(veri, ad, tablo) or t2.get("ornek_kaynak"):
            continue
        cikti.append(ad)
    return cikti


def hedef_ek_secenekleri(veri, tablo):
    """Sayfadaki formun secenekleri: [{"ad", "gorunen", "kolonlar": oteki tablonun (fiziksel) kolonlari, "hedef": oradaki hedef
    rolu kolonu ("" olabilir), "ortak": [[bu tablonun kolonu, oteki tablonun kolonu]] ADI AYNI olan kolonlar (buyuk / kucuk
    harf ayirmadan), "roller": {rol: o tablodaki o rolun kolonu ("" olabilir)}, "aile": {kolon: sayi | tarih | metin}}]."""
    t = (veri.get("tablo") or {}).get(tablo) or {}
    bu = list(t.get("kolonlar") or [])
    cikti = []
    for ad in _hedef_ek_adaylari(veri, tablo):
        t2 = veri["tablo"][ad]
        oteki = _tum_kolonlar(t2)
        # O TABLODAN «başka tablodan kolon» adimiyla ALINMIS kolonlar eslesme adayi DEGILDIR (adi iki tabloda da ayni diye
        # «ortak» sayilirdi: eslesme denetimi alinan kolonlari da aday sayip «en çok 6 aday» sinirina takiliyordu)
        alinan = set(str(x.get("ad")).lower() for x in sade_turetleri(t) if isinstance(x, dict) and duzenleme.tur(x) == "ekle" and x.get("tablo") == ad)
        kucuk = dict((str(c).lower(), c) for c in oteki if str(c).lower() not in alinan)
        hedef = [k for k in roller(t2)["hedef"]["kolonlar"] if k in oteki][:1]
        # o tabloda HER ROLUN (tekil kimlik, hedef, donem, segment) secili ilk kolonu: form o rolu alirken hazir getirir
        rol_kolon = dict((kod, ([k for k in roller(t2)[kod]["kolonlar"] if k in oteki] or [""])[0]) for kod, _ad in ROLLER)
        from fe_agent import on_filtre
        cikti.append({"ad": ad, "gorunen": gorunen_ad(ad), "kolonlar": oteki, "hedef": hedef[0] if hedef else "", "roller": rol_kolon,
                      "aile": dict((c, on_filtre.aile((t2.get("tur") or {}).get(c))) for c in oteki),         # (tutar duzeltme: katsayi adaylari sayi kolonlaridir)
                      "ortak": [[c, kucuk[str(c).lower()]] for c in bu if str(c).lower() in kucuk]})
    return cikti


def hedef_ek_denetle(veri, tablo, tanim, adimdan=False):
    """Tanimin SIMDIKI sayfayla gecerli olup olmadigi: "" (gecerli) ya da nedeni. adimdan: tanim bir hazirlik adimindan
    turetildi (hedef_adimi): kolon bu tabloda zaten vardir, ad denetimi yapilmaz."""
    t = (veri.get("tablo") or {}).get(tablo) or {}
    if tanim.get("tablo") not in _hedef_ek_adaylari(veri, tablo):
        return "Hedefin alındığı tablo (%s) artık sayfada yok." % gorunen_ad(tanim.get("tablo") or "")
    oteki, bu = _tum_kolonlar(veri["tablo"][tanim["tablo"]]), list(t.get("kolonlar") or [])
    if tanim.get("kolon") not in oteki:
        return "«%s» kolonu %s tablosunda artık yok." % (tanim.get("kolon"), gorunen_ad(tanim["tablo"]))
    for sol, sag in tanim.get("anahtar") or []:
        if sol not in bu:
            return "Eşleşme kolonu «%s» bu tablonun çalışılan kolonlarında yok." % sol
        if sag not in oteki:
            return "Eşleşme kolonu «%s» %s tablosunda artık yok." % (sag, gorunen_ad(tanim["tablo"]))
    if not adimdan and str(tanim.get("ad") or "").lower() in set(str(c).lower() for c in butun_kolonlar(t)):
        return "«%s» adında bir kolon bu tabloda zaten var." % tanim.get("ad")
    oz = t.get("sade_ozet") if isinstance(t.get("sade_ozet"), dict) and isinstance(t["sade_ozet"].get("adim"), dict) else None
    if oz:      # ozetlenmis sade tabloda yalniz anahtar ve uretilen degiskenler kalir: eslesme kolonlari anahtarda olmali
        eksik = [sol for sol, _sag in tanim.get("anahtar") or [] if sol not in (oz["adim"].get("anahtar") or [])]
        if eksik:
            return "Özetleme yürürlükte: hedefin eşleştiği kolonlar (%s) özetlemenin anahtarında olmalı." % ", ".join(eksik)
    return ""


def hedef_adimi(t):
    """HEDEF ROLUNUN kolonu bir «Başka tablodan kolon» hazirlik adimindan geliyorsa o almanin tanimi (hedef_ek bicimi) | None.
    Kimlik basina OZETLEME yururlukteyken sade tabloda satir duzeyindeki kolonlar kalmaz: hedef, bu tanimla ozetlemeden SONRA
    yeniden eklenir (sade_ek_ayarlar)."""
    hedef = roller(t)["hedef"]["kolonlar"][:1]
    if not hedef:
        return None
    for a in hazirlik_adimlari(t):
        if a.get("tur") == "ekle":
            for k in a.get("kolonlar") or []:
                if k.get("ad") == hedef[0]:
                    return {"tablo": a["tablo"], "kolon": k["kolon"], "anahtar": [[str(x), str(y)] for x, y in a["anahtar"]], "ad": k["ad"]}
    return None


def hedef_ek(t):
    """Tablonun kayitli tanimi (sade bicimde) | None. ESKI KAYIT: hedef artik hazirlik adimi olarak alinir (hedef_ek_kaydet);
    daha once kaydedilmis tanimlar oldugu gibi calisir (hedef sade tablo yazilirken eklenir)."""
    h = t.get("hedef_ek")
    if not isinstance(h, dict) or not h.get("tablo") or not h.get("kolon") or not h.get("anahtar"):
        return None
    return {"tablo": h["tablo"], "kolon": h["kolon"], "anahtar": [[str(a), str(b)] for a, b in h["anahtar"]], "ad": h.get("ad") or h["kolon"]}


ROL_SOZ = {"kimlik": ("Tekil kimlik", "tekil kimlik", "Tekil kimliğin"), "hedef": ("Hedef", "hedef", "Hedefin"),
           "donem": ("Dönem", "dönem", "Dönemin"), "segment": ("Segment", "segment", "Segmentin"),
           "kirilim": ("Kırılım", "kırılım", "Kırılımın")}       # (cumle basi, cumle ici, tamlayan)


def hedef_ek_kaydet(durum, tablo, govde, rol="hedef"):
    """Bir ROLUN kolonunu (varsayilan: hedef; tekil kimlik, donem ve segment de AYNI yoldan) baska tablodan ALIR: govde: {"tablo",
    "kolon", "anahtar": [[bu, oteki], ...], "ad"?}. Alma, ROLLERDEN SONRAKI hazirlik adimlarinin (ekranda 05) SONUNA «Başka
    tablodan kolon» adimi olarak yazilir ve alinan kolon O ROL olarak secilir: kolon tablonun kolonudur (o bolume eklenen sonraki
    adimlar ona bakabilir; kolon ozeti, orneklem ve sade tablo onu tasir). Ayri bir «hedef_ek» tanimi YAZILMAZ (hedef alinirken
    eski tanim varsa silinir)."""
    klasor = _klasor(durum)
    govde = govde if isinstance(govde, dict) else {}
    rol = str(rol or "hedef")
    if rol not in ROL_SOZ:
        raise AdimHatasi("Rol geçersiz.")
    Ad, ad_ic, tamlayan = ROL_SOZ[rol]

    def islev(veri):
        t = _tablo(veri, tablo)
        if not duzenlenir(tablo, t):
            raise AdimHatasi("%s başka tablodan yalnız kaynak Dataiku veri setlerinde alınır." % Ad)
        if roller(t)[rol]["kolonlar"]:
            raise AdimHatasi("Bu tabloda %s kolonu zaten seçili; başka tablodan almak için önce onu kaldırın." % ad_ic)
        oteki_ad = str(govde.get("tablo") or "")
        if oteki_ad not in _hedef_ek_adaylari(veri, tablo):
            raise AdimHatasi("%s alınacağı tabloyu seçin (sayfaya eklenmiş başka bir Dataiku veri seti olmalı)." % tamlayan)
        kolon = str(govde.get("kolon") or "")
        if not kolon:
            raise AdimHatasi("%s tablosundaki %s kolonunu seçin." % (gorunen_ad(oteki_ad), ad_ic))
        anahtar = []
        for cift in govde.get("anahtar") if isinstance(govde.get("anahtar"), (list, tuple)) else []:
            if isinstance(cift, (list, tuple)) and len(cift) == 2 and [str(cift[0]), str(cift[1])] not in anahtar:
                anahtar.append([str(cift[0]), str(cift[1])])
        if not anahtar:
            raise AdimHatasi("En az bir eşleşme kolonu seçin: iki tablonun satırları bu kolonlarla eşleştirilir.")
        if len(anahtar) > HEDEF_EK_ANAHTAR_EN_COK:
            raise AdimHatasi("En çok %d eşleşme kolonu seçilebilir." % HEDEF_EK_ANAHTAR_EN_COK)
        if kolon in [sag for _sol, sag in anahtar]:
            raise AdimHatasi("%s kolonu eşleşme kolonlarından biri olamaz." % Ad)
        ad = str(govde.get("ad") or kolon).strip()
        if not _HEDEF_AD.match(ad):
            raise AdimHatasi("%s kolonunun adı harfle başlamalı; yalnız harf, rakam ve alt çizgi; en çok 30 karakter." % Ad)
        if ad.lower() in set(str(c).lower() for c in butun_kolonlar(t)):
            raise AdimHatasi("«%s» adında bir kolon bu tabloda zaten var." % ad)
        # ADIM OLARAK: rollerden SONRAKI bolumun sonuna (butun adimlarin sonu; dogrulama ve tablonun kolonu olma: _hazirlik_yaz)
        _hazirlik_yaz(tablo, t, hazirlik_adimlari(t) + [{"tur": "ekle", "tablo": oteki_ad, "anahtar": anahtar, "kolonlar": [{"kolon": kolon, "ad": ad}], "sonra": True}], veri)
        if rol == "hedef":
            t.pop("hedef_ek", None)
        rl = roller(t)
        rl[rol] = {"kolonlar": [ad], "yok": False}            # (alinan kolon o roldur)
        t["roller"] = rl
    _guncelle(klasor, islev)


def hedef_ek_sil(durum, tablo):
    _guncelle(_klasor(durum), lambda v: _tablo(v, tablo).pop("hedef_ek", None))


def hedef_ek_alani(veri, tablo):
    """Sayfaya giden: {"olur", "tanim": {"tablo", "gorunen", "kolon", "ad", "anahtar"} | None, "neden": tanim gecersizse nedeni,
    "secenekler": hedef_ek_secenekleri}."""
    t = (veri.get("tablo") or {}).get(tablo) or {}
    olur = duzenlenir(tablo, t)
    h = hedef_ek(t) if olur else None
    return {"olur": olur, "tanim": dict(h, gorunen=gorunen_ad(h["tablo"])) if h else None, "neden": hedef_ek_denetle(veri, tablo, h) if h else "",
            "secenekler": hedef_ek_secenekleri(veri, tablo) if olur else []}


# ---------------------------------------------------------------------------
# ESLESME DENETIMI (ozet_spark.esleme_olc): «hangi ortak kolonlarla eslestirmeliyim?» sorusunun OLCUMU. Ortak kolonlarin her
# birlesimi icin oteki tabloda tekil mi ve bu tablonun kac satiri eslesiyor; kod en iyi birlesimi ONERIR ve tekil kimlik
# secimiyle celisen durumu soyler. Kayit: t["hedef_esleme"] (son olcum; oteki tablo, ciftler, kaynak, sayilar).
# ---------------------------------------------------------------------------
def hedef_esleme_yorumu(kayit, kimlik, oteki_ad="hedefin tablosu"):
    """Olcumun YORUMU (kod; saf): {"satirlar": [olcum + "tekil", "pay", "onerilen", "oteki_bulunan": oteki tablonun bu tabloda
    BULUNAN anahtar sayisi, "oteki_bulunmayan", "oteki_pay": bulunanlarin payi | None], "oneri": onerilen kolonlar | None,
    "notlar": [duz metin]}.
    ONERI:
      - TEKIL KIMLIK SECILIYSE oneri kimlige dayanir: kimlik kolonlarinin HEPSINI iceren ve oteki tabloda her anahtari tek satir
        olan EN AZ kolonlu birlesim (kimlik tek basina yetiyorsa KIMLIGIN KENDISI). Kimligi icermeyen bir birlesim daha cok
        satir eslestirse de ONERILMEZ: o eslesme satira baska bir kimligin degerini yazar (kimlik basina tek olan bilgi, kimlikle
        eslestirilir).
      - Tekil kimlik secili degilse (ya da kimligi iceren, tek satirli bir birlesim yoksa): oteki tabloda her anahtari tek satir
        olan birlesimler icinde bu tablonun en cok satiri eslesen (esitlikte az kolonlu).
    Oteki tablonun kapsami (oteki_*) ancak bu tablo BASTAN SONA okunduysa anlamlidir (hizli taramada bu tablo kismen okunur:
    sayfa o sutunlari gostermez)."""
    ana = int(kayit.get("ana_satir") or 0)
    kimlik = [str(k) for k in kimlik or []]
    satirlar_ = []
    for x in kayit.get("satirlar") or []:
        oa, ea = int(x.get("oteki_anahtar") or 0), int(x.get("eslesen_anahtar") or 0)
        satirlar_.append(dict(x, tekil=not x.get("oteki_coklu"), pay=(float(x.get("eslesen_satir") or 0) / ana) if ana else None, onerilen=False,
                              oteki_bulunan=ea, oteki_bulunmayan=max(0, oa - ea), oteki_pay=(float(ea) / oa) if oa else None))
    tekiller = [x for x in satirlar_ if x["tekil"] and x["oteki_anahtar"]]
    kimlikli = [x for x in tekiller if kimlik and set(kimlik) <= set(x["kolonlar"])]         # (kimligi iceren, tek satirli birlesimler)
    oneri, notlar = None, []
    if kimlikli:
        oneri = sorted(kimlikli, key=lambda x: (len(x["kolonlar"]), -int(x["eslesen_satir"])))[0]
        oneri["onerilen"] = True
        yalniz_kimlik = sorted(oneri["kolonlar"]) == sorted(kimlik)
        notlar.append("Önerilen eşleşme: %s%s. %s tablosunda her anahtar tek satır ve bu tablonun satırlarının %s kadarı eşleşiyor."
                      % (" + ".join(oneri["kolonlar"]), " (tekil kimliğiniz)" if yalniz_kimlik else "", oteki_ad, _yuzde_metni(oneri["pay"])))
        if oneri["pay"] is not None and oneri["pay"] < 0.5:
            notlar.append("Tekil kimliğinizle bu tablonun satırlarının yarısından azı eşleşiyor: iki tablonun kapsamı (dönem aralığı, kimlik kümesi) farklı olabilir; eşleşmeyen satırda alınan değer boş kalır.")
    elif tekiller:
        oneri = sorted(tekiller, key=lambda x: (-int(x["eslesen_satir"]), len(x["kolonlar"])))[0]
        oneri["onerilen"] = True
        notlar.append("Önerilen eşleşme: %s. %s tablosunda her anahtar tek satır ve bu tablonun satırlarının %s kadarı eşleşiyor."
                      % (" + ".join(oneri["kolonlar"]), oteki_ad, _yuzde_metni(oneri["pay"])))
        if oneri["pay"] is not None and oneri["pay"] < 0.5:
            notlar.append("En iyi eşleşmede bile bu tablonun satırlarının yarısından azı eşleşiyor: iki tablonun kapsamı (dönem aralığı, kimlik kümesi) farklı olabilir; eşleşmeyen satırda alınan değer boş kalır.")
    elif satirlar_:
        # tek satira EN YAKIN birlesim: oteki tablodaki anahtarlarinin en kucuk PAYI birden cok satirli olan
        en_az = sorted(satirlar_, key=lambda x: (float(x["oteki_coklu"]) / max(1, int(x["oteki_anahtar"])), -len(x["kolonlar"])))[0]
        notlar.append("%s tablosunda eşleşme kolonlarının hiçbir birleşiminde her anahtar tek satır değil (en iyisi %s: %d anahtar birden çok satırda). Alınan kolonların değeri o satırlarda aynıysa tek satır sayılır; farklıysa iş durur. "
                      "O durumda: o tabloyu önce bu kolonlar başına tek satıra indirin ya da iki tabloda ayırt edici bir kolonu (ör. dönem) eşleşmeye ekleyin."
                      % (oteki_ad, " + ".join(en_az["kolonlar"]), en_az["oteki_coklu"]))
    kim = [x for x in satirlar_ if kimlik and sorted(x["kolonlar"]) == sorted(kimlik)]
    if kimlik and kim and not kim[0]["tekil"]:
        notlar.append("Tekil kimliğiniz (%s) %s tablosunda tek başına ayırt edici değil: %d anahtar birden çok satırda. Eşleşmeye ayırt edici kolonu ekleyin%s."
                      % (" + ".join(kimlik), oteki_ad, kim[0]["oteki_coklu"], (" (önerilen: %s)" % " + ".join(oneri["kolonlar"])) if oneri else ""))
    elif kimlik and not kim:
        notlar.append("Tekil kimliğiniz (%s) eşleşme kolonlarının içinde değil: iki tablo kimlikle eşleştirilemiyor." % " + ".join(kimlik))
    return {"satirlar": satirlar_, "oneri": list(oneri["kolonlar"]) if oneri else None, "notlar": notlar}


def _yuzde_metni(oran):
    return "Yok" if oran is None else ("%" + ("%.1f" % (float(oran) * 100.0)).replace(".", ","))


def _hedef_esleme_calistir(klasor, tablo, oteki, kaynak, istek, devam=None):
    from fe_agent import ozet_spark
    alindi = False
    try:
        _is_yaz(klasor, tablo, "esleme", asama="sırada bekliyor")
        _sira_al(klasor, tablo, "esleme")
        alindi = True
        _is_yaz(klasor, tablo, "esleme", asama="")
        sonuc = _mod_isi_kos(klasor, tablo, "esleme", _ek_girdili([tablo, oteki], istek.get("turet")), dict(istek, oteki=oteki), ozet_spark.esleme_yolu(tablo), {"oteki": oteki, "kaynak": kaynak, "istek": istek}, devam, "Eşleşme denetimi")
        kayit = {"tablo": oteki, "ciftler": [list(c) for c in istek["ciftler"]], "kaynak": kaynak, "filtre": list(istek.get("filtre") or []), "turet": list(istek.get("turet") or []),
                 "ana_satir": int(sonuc.get("ana_satir") or 0), "oteki_satir": int(sonuc.get("oteki_satir") or 0), "satirlar": list(sonuc.get("satirlar") or []),
                 "zaman": time.time(), "sure": sonuc.get("gecen")}
        _guncelle(klasor, lambda veri: _tablo(veri, tablo).update(hedef_esleme=kayit))
        _is_yaz(klasor, tablo, "esleme", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        _is_yaz(klasor, tablo, "esleme", durum="hata", hata=str(e).split("\n\n")[0][:600], bit=time.time())
    finally:
        if alindi:
            _OZET_SIRA.release()


def hedef_esleme_baslat(durum, tablo, oteki, tam=False, esli=False, ek=None):
    """Eslesme denetimini arka planda hesaplar: bu tablo ile `oteki` tablonun eslesme adaylarinin her birlesimi. Adaylar: adi
    ayni olan BUTUN ortak kolonlar + ek ([[bu tablonun kolonu, oteki tablonun kolonu], ...]: kullanicinin tanimladigi FARKLI
    ADLI ciftler). Kaynak: hizli taramanin dosyalari (varsa; tam=True ise tablonun tamami). Oteki tablo her zaman tamamen okunur."""
    from fe_agent import ozet_spark
    klasor = _klasor(durum)
    veri = _oku(klasor)
    t = _tablo(veri, tablo)
    secenek = [x for x in hedef_ek_secenekleri(veri, tablo) if x["ad"] == str(oteki or "")] if duzenlenir(tablo, t) else []
    if not secenek:
        raise AdimHatasi("Eşleşme denetimi için hedefin alınacağı tabloyu seçin.")
    ciftler = [list(c) for c in secenek[0]["ortak"]]
    bu, oteki_kolonlar = list(t.get("kolonlar") or []), list(secenek[0]["kolonlar"])
    for cift in ek if isinstance(ek, (list, tuple)) else []:
        if not (isinstance(cift, (list, tuple)) and len(cift) == 2):
            continue
        sol, sag = str(cift[0]), str(cift[1])
        if sol not in bu:
            raise AdimHatasi("Eşleşme kolonu «%s» bu tablonun çalışılan kolonlarında yok." % sol[:60])
        if sag not in oteki_kolonlar:
            raise AdimHatasi("Eşleşme kolonu «%s» %s tablosunda yok." % (sag[:60], gorunen_ad(secenek[0]["ad"])))
        if [sol, sag] not in ciftler:
            ciftler.append([sol, sag])
    if not ciftler:
        raise AdimHatasi("Denetlenecek eşleşme yok: iki tabloda adı aynı olan kolon yok; farklı adlı kolonları eşleşme olarak ekleyin.")
    if len(ciftler) > ozet_spark.ESLEME_KOLON_EN_COK:
        raise AdimHatasi("En çok %d eşleşme adayı birlikte denetlenir (şu an %d: %s). Farklı adlı eşleşmelerden bazılarını çıkarın."
                         % (ozet_spark.ESLEME_KOLON_EN_COK, len(ciftler), ", ".join(a if a == b else "%s = %s" % (a, b) for a, b in ciftler)))
    dosyalar = [] if tam else list((t.get("ozet") or {}).get("ornek_dosyalar") or [])
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "esleme")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "esleme")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    istek = {"mod": "esleme", "ciftler": ciftler, "filtre": ornek_filtresi(t), "turet": sade_turetleri(t), "dosyalar": dosyalar}
    kaynak = "hizli" if dosyalar else "tam"
    if esli:
        _hedef_esleme_calistir(klasor, tablo, secenek[0]["ad"], kaynak, istek)
    else:
        threading.Thread(target=_hedef_esleme_calistir, args=(klasor, tablo, secenek[0]["ad"], kaynak, istek), daemon=True).start()


def hedef_esleme_alani(klasor, veri, tablo):
    """Sayfaya giden: {"is", "hizli_var": hizli taramanin dosyalari var mi, "son": {"tablo", "gorunen", "kaynak", "kesin", "zaman",
    "sure", "ana_satir", "oteki_satir", "guncel", "satirlar", "oneri", "notlar"} | None}."""
    t = (veri.get("tablo") or {}).get(tablo) or {}
    k = t.get("hedef_esleme") if isinstance(t.get("hedef_esleme"), dict) else None
    cikti = {"is": _is_durumu(klasor, tablo, "esleme"), "hizli_var": bool((t.get("ozet") or {}).get("ornek_dosyalar")), "son": None}
    if k and k.get("satirlar"):
        yorum = hedef_esleme_yorumu(k, list(roller(t)["kimlik"]["kolonlar"]), gorunen_ad(k.get("tablo") or ""))
        simdi = [x for x in hedef_ek_secenekleri(veri, tablo) if x["ad"] == k.get("tablo")]
        bu_ = list(t.get("kolonlar") or [])
        # guncel: olculen her eslesme kolonu iki tabloda hala var ve bu tablonun on filtresi / yeni kolonlari ayni
        guncel = bool(simdi) and all(a in bu_ and b in simdi[0]["kolonlar"] for a, b in k.get("ciftler") or []) \
            and on_filtre.imza(k.get("filtre") or []) == on_filtre.imza(ornek_filtresi(t)) and (k.get("turet") or []) == sade_turetleri(t)
        cikti["son"] = dict(yorum, tablo=k.get("tablo"), gorunen=gorunen_ad(k.get("tablo") or ""), kaynak=k.get("kaynak") or "tam", kesin=k.get("kaynak") != "hizli",
                            zaman=k.get("zaman") or 0, sure=k.get("sure"), ana_satir=int(k.get("ana_satir") or 0), oteki_satir=int(k.get("oteki_satir") or 0), guncel=guncel,
                            ciftler=[list(c) for c in k.get("ciftler") or []])
    return cikti


def ornek_taraf_kaydet(durum, tablo, kolonlar):
    """Kimlik bazli orneklemin KARSI TARAF kolonlari (alici / gonderen kimligi; ISTEGE BAGLI, bos liste = yok): secilen
    kimliklerin islemlerinde gecen her karsi taraf degerinin tablodaki butun satirlari da ornekleme alinir."""
    klasor = _klasor(durum)

    def islev(veri):
        t = _tablo(veri, tablo)
        var, kimlik, secili = list(t.get("kolonlar") or []), roller(t)["kimlik"]["kolonlar"], []
        for k in kolonlar if isinstance(kolonlar, (list, tuple)) else []:
            if str(k) not in var:
                raise AdimHatasi("«%s» kolonu tabloda yok." % str(k)[:60])
            if str(k) in kimlik:
                raise AdimHatasi("«%s» tekil kimlik kolonu; karşı taraf kolonu olarak seçilemez." % str(k)[:60])
            if str(k) not in secili:
                secili.append(str(k))
        if len(secili) > ORNEK_TARAF_EN_COK:
            raise AdimHatasi("En çok %d karşı taraf kolonu seçilebilir." % ORNEK_TARAF_EN_COK)
        t["ornek_taraf"] = secili
    _guncelle(klasor, islev)


def ornek_taraflari(t):
    """Tablonun (hala var olan) taraf kolonlari."""
    var = set(t.get("kolonlar") or [])
    return [k for k in (t.get("ornek_taraf") or []) if k in var]


# ===========================================================================
# SADE TABLO (<TABLO>_SADE; fe_agent/duzenleme.py, ornek_spark "sade" dali): buyuk kaynak tablo once DUZENLENIR, sonraki
# her sey duzenlenmis tabloyla yurur. Sade tablo = on filtreden gecen BUTUN satirlar (ornekleme YOK) + kuralla turetilen
# kolonlar + yalniz calisilan kolonlar. Fiziksel bir Dataiku veri setidir ve olusunca sayfaya AYRI BIR TABLO olarak
# eklenir (kendi sekmesi: ilk satirlar, kolon ozeti, aciklamalar, roller, orneklem hepsi onun uzerinde calisir).
# Kaynak tablonun aciklamalari, sozluk metinleri ve rolleri ortak kolonlar icin KOPYALANIR; turetilen kolonun aciklamasi
# kuralindan kodla yazilir. Kaynak tablo «kenara» alinir (t["kenarda"]): sekmesi durur ama birlestirme / baz tablo
# adimlarina ONERILMEZ (calisilan_tablolar); kullanici isterse geri alir.
# ===========================================================================
SADE_AD_KALIP = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")


# URETILEN TABLODAN YENIDEN TABLO URETME (ZINCIR): filtre / kolon alma ile yazilmis tablo SATIR DUZEYINDEDIR ve kaynak tablo
# gibi duzenlenir (yeni kolon, filtre, kimlik ici profil, kimlik basina ozetleme, yeni tablo). Boylece kaynak -> filtreli
# tablo -> kimlik basina ozet zinciri kurulur; her yeni tablo sekme seridinde uretildigi tablonun USTUNE oturur. KIMLIK
# BASINA OZETLENMIS tablo yeniden duzenlenmez (satiri artik kimliktir).
def ozetli_sade(t):
    sk = t.get("sade_kaynak") if isinstance(t, dict) else None
    return isinstance(sk, dict) and bool(sk.get("ozet_kimlik"))


def duzenlenir(tablo, t):
    return not sunucu_tablo.sunucu_mu(tablo) and not ozetli_sade(t)


def soyundan(veri, ad, tablo):
    """ad tablosu, tablo'dan (dogrudan ya da zincirle) uretilmis mi."""
    kayit, gorulen = veri.get("tablo") or {}, set()
    while ad and ad not in gorulen:
        gorulen.add(ad)
        ad = ((kayit.get(ad) or {}).get("sade_kaynak") or {}).get("tablo")
        if ad == tablo:
            return True
    return False


def sade_varsayilan_adi(tablo):
    return re.sub(r"[^A-Za-z0-9_]", "_", gorunen_ad(tablo).split(".")[-1])[:50] + "_SADE"


def sade_adi(tablo, t=None):
    """Sade veri setinin adi: kullanici ad verdiyse (t["sade_ad"]; sade_ad_kaydet) o, vermediyse <TABLO>_SADE."""
    ozel = str(t.get("sade_ad") or "").strip() if isinstance(t, dict) else ""
    return ozel or sade_varsayilan_adi(tablo)


def _sade_ad_engeli(veri, tablo, t, ad):
    """Verilen ad bu tablonun sade veri setine NEDEN verilemez ("" : verilebilir). VAR OLAN BIR VERI SETININ UZERINE YAZILMAZ:
    ad, sayfadaki baska bir tablonun ya da projedeki baska bir veri setinin adi olamaz. Tek istisna bu tablonun daha once
    yazdigi sade veri setidir (yeniden uygulanir)."""
    kisa = lambda a_: str(a_).split(".")[-1].upper()      # noqa: E731
    kendi = set()
    if isinstance(t.get("sade_veri"), dict) and t["sade_veri"].get("ad"):
        kendi.add(kisa(t["sade_veri"]["ad"]))
    for a_ in veri.get("tablolar") or []:
        t2 = (veri.get("tablo") or {}).get(a_) or {}
        if (t2.get("sade_kaynak") or {}).get("tablo") == tablo:
            kendi.add(kisa(a_))
    if kisa(ad) in kendi:
        return ""
    if kisa(ad) == kisa(gorunen_ad(tablo)) or any(kisa(gorunen_ad(a_)) == kisa(ad) for a_ in veri.get("tablolar") or []):
        return "«%s» adında bir tablo sayfada zaten var; var olan tablonun üzerine yazılmaz. Başka bir ad verin." % ad
    try:
        var = _dataset_var_mi(ad)
    except Exception:           # pylint: disable=broad-except
        var = False
    if var:
        return "Projede «%s» adında bir veri seti zaten var; var olan veri setinin üzerine yazılmaz. Başka bir ad verin." % ad
    return ""


def sade_ad_kaydet(durum, tablo, ad):
    """Sade veri setine kullanicinin verdigi adi kaydeder (bos ad: varsayilana doner). Doner: gecerli ad."""
    ad = str(ad or "").strip()
    klasor = _klasor(durum)
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "sade")) or {}).get("durum") == "calisiyor":
            raise AdimHatasi("Veri seti yazılırken adı değiştirilemez; iş bitince ya da iptal edince değiştirin.")

    def islev(veri):
        t = _tablo(veri, tablo)
        if not duzenlenir(tablo, t):
            raise AdimHatasi("Bu tablo için sade veri seti yazılmaz; ad verilemez.")
        if not ad or ad == sade_varsayilan_adi(tablo):
            t.pop("sade_ad", None)
            return sade_varsayilan_adi(tablo)
        if not SADE_AD_KALIP.match(ad):
            raise AdimHatasi("Veri setinin adı harfle başlamalı ve yalnız harf (Türkçe karakter olmadan), rakam ve alt çizgi "
                             "içermelidir; en çok 64 karakter (ör. ISLEM_HEDEFLI).")
        engel = _sade_ad_engeli(veri, tablo, t, ad)
        if engel:
            raise AdimHatasi(engel)
        t["sade_ad"] = ad
        return ad
    return _guncelle(klasor, islev)


def tablo_sirala(durum, sira):
    """Sayfadaki tablolarin (sekmelerin) SIRASINI degistirir. sira: tablo adlari (istenen sirayla). Listede olmayan tablo
    eski sirasiyla sona eklenir; sayfada olmayan ad yok sayilir (tablo eklenmez / cikarilmaz). Doner: yeni sira."""
    istenen = [str(a) for a in sira] if isinstance(sira, (list, tuple)) else []

    def islev(veri):
        var = list(veri.get("tablolar") or [])
        yeni = []
        for a in istenen:
            if a in var and a not in yeni:
                yeni.append(a)
        yeni += [a for a in var if a not in yeni]
        veri["tablolar"] = yeni
        return yeni
    return _guncelle(_klasor(durum), islev)


def sade_turetleri(t):
    """Tablonun kuralla turetilen kolon tanimlari (temiz liste)."""
    return [dict(x) for x in (t.get("sade_turet") or []) if isinstance(x, dict) and x.get("ad")]


def sade_turet_kaydet(durum, tablo, turet):
    """ESKI YAZIM: yeni kolonlarin TAM listesi (or. dil modelinin onerisi uygulanirken). Hazirlik adimlarina islenir: var olan
    yeni kolon yerinde kalir, yenisi sona eklenir."""
    klasor = _klasor(durum)

    def islev(veri):
        t = _tablo(veri, tablo)
        _hazirlik_yaz(tablo, t, hazirlik.turet_degistir(hazirlik_adimlari(t), turet if isinstance(turet, (list, tuple)) else []), veri)
    _guncelle(klasor, islev)


# ---------------------------------------------------------------------------
# HAZIRLIK ADIMLARI (fe_agent/hazirlik.py): yeni kolonlar ve filtreler TEK sirali listede; kullanici sirayi kendi belirler, her
# turu hic / bir / cok kez kullanir. Kayit: t["hazirlik"] (sirali adimlar). Islerin okudugu iki duz liste AYNI anda yazilir:
# t["sade_turet"] (yeni kolon tanimlari, adim sirasiyla) ve t["ornek_filtre"] (butun filtre adimlarinin kosullari). t["hazirlik"]
# OLMAYAN kayit eski kayittir: adimlari o iki listeden kurulur (once yeni kolonlar, sonra tek filtre adimi: ayni sonuc).
# ---------------------------------------------------------------------------
def hazirlik_adimlari(t):
    """Tablonun hazirlik adimlari (temiz; hala var olan kolonlara dayanan kosullarla)."""
    ham = t.get("hazirlik")
    if not isinstance(ham, list):
        return hazirlik.eskiden(sade_turetleri(t), ornek_filtresi(t))
    var, cikti = set(butun_kolonlar(t)), []

    def ekle(adim, a):
        if a.get("sonra"):              # (rollerden SONRAKI bolumun adimi: hazirlik.py «IKI BOLUM»)
            adim["sonra"] = True
        cikti.append(adim)
    for a in ham:
        if not isinstance(a, dict):
            continue
        if a.get("tur") == "kolon" and isinstance(a.get("tanim"), dict) and a["tanim"].get("ad"):
            ekle({"tur": "kolon", "tanim": dict(a["tanim"])}, a)
        elif a.get("tur") == "filtre":
            kalan = [dict(k) for k in a.get("kosullar") or [] if isinstance(k, dict) and k.get("kolon") in var]
            if kalan:
                ekle({"tur": "filtre", "kosullar": kalan}, a)
        elif a.get("tur") == "ekle" and a.get("tablo") and isinstance(a.get("kolonlar"), list) and a["kolonlar"]:
            # («yalniz_eslesen»: karsiligi olmayan satirlar CIKAR; sayfaya da gitmeli, yoksa ekran «boş kalsın» gosterir ve
            #  adim yeniden kaydedilince secim sessizce kaybolur)
            ekle(dict({"tur": "ekle", "tablo": a["tablo"], "anahtar": [[str(c[0]), str(c[1])] for c in a.get("anahtar") or []],
                       "kolonlar": [dict(k) for k in a["kolonlar"] if isinstance(k, dict)]}, **dict(({"yalniz_eslesen": True} if a.get("yalniz_eslesen") is True else {}),
                                                                                                    **dict(({"yedek": [[str(c[0]), str(c[1])] for c in a["yedek"]]} if a.get("yedek") else {}),
                                                                                                           **({"duzelt": dict(a["duzelt"])} if isinstance(a.get("duzelt"), dict) else {})))), a)
    return hazirlik.bolumle(cikti)


def ekle_tablolari(veri, tablo):
    """«Başka tablodan kolon al» adiminda kolon alinabilecek tablolar: {tablo adi: {"kolonlar": veri setindeki (fiziksel)
    kolonlari, "tur": kolon turleri}} (sayfadaki oteki Dataiku veri setleri; isler oteki veri setini OLDUGU GIBI okur)."""
    cikti = {}
    for ad in _hedef_ek_adaylari(veri, tablo):
        t2 = (veri.get("tablo") or {}).get(ad) or {}
        cikti[ad] = {"kolonlar": _tum_kolonlar(t2), "tur": dict(t2.get("tur") or {})}
    return cikti


def _ek_girdili(girdiler, turet):
    """Isin girdileri + «ekle» tanimlarinin okudugu oteki tablolar (yinelemeden)."""
    return list(girdiler) + [x for x in duzenleme.ekle_tablolari(turet) if x not in girdiler]


def _hazirlik_yaz(tablo, t, adimlar, veri=None):
    """Adimlari dogrulayip tabloya yazar (taslak kilidi altinda cagrilir). Hata -> AdimHatasi. veri: taslagin tamami («Başka
    tablodan kolon al» adimi oteki tablolari oradan gorur)."""
    kaynak, eski = _tum_kolonlar(t), turet_adlari(t)        # (kaynak kolonlar ESKI tanimlara gore ayrilir: sonra degisir)
    turler, acik = t.setdefault("tur", {}), t.setdefault("aciklama", {})
    try:
        temiz = hazirlik.dogrula(adimlar, dict((k, v) for k, v in turler.items() if k in kaynak), kaynak,
                                 kolon_olur=duzenlenir(tablo, t),
                                 tablolar=ekle_tablolari(veri, tablo) if isinstance(veri, dict) else None)
    except ValueError as e:
        raise AdimHatasi(str(e))
    turet = hazirlik.turetler(temiz)
    # YENI KOLON TABLONUN KOLONU OLUR: calisilan kolonlara eklenir (kolon ozeti, sonraki adimlar, roller, orneklem ve sade tablo
    # onu gorur); turu ve KODLA yazilan tanimi (kolon aciklamasi olarak) kaydedilir. Silinen yeni kolonun turu, aciklamasi
    # ve notlari da silinir. Kullanicinin onayladigi / elle degistirdigi aciklamaya dokunulmaz.
    for ad_ in eski:
        turler.pop(ad_, None)
        if (acik.get(ad_) or {}).get("kaynak") == "kural" or ad_ not in [x["ad"] for x in turet]:
            acik.pop(ad_, None)
    t["hazirlik"] = temiz
    t["sade_turet"] = turet
    t["ornek_filtre"] = hazirlik.filtre(temiz)
    for x in turet:
        turler[x["ad"]] = duzenleme.cikti_turu(x, turler)
        if x["ad"] not in acik:
            metin_ = duzenleme.aciklama(x)
            if duzenleme.tur(x) == "ekle" and isinstance(veri, dict):
                # baska tablodan alinan kolon: o tablodaki aciklamasi (varsa) tanima eklenir
                oteki_ = ((((veri.get("tablo") or {}).get(x["tablo"]) or {}).get("aciklama") or {}).get(x["kolon"]) or {}).get("metin")
                if oteki_:
                    metin_ = "%s Oradaki açıklaması: %s" % (metin_, str(oteki_).strip())
            acik[x["ad"]] = {"metin": metin_[:1500], "kaynak": "kural", "onay": False}
    _calisilan_kur(t, kaynak)


def hazirlik_kaydet(durum, tablo, adimlar):
    """Hazirlik adimlarinin TAM sirali listesini kaydeder (bos liste: adim yok)."""
    klasor = _klasor(durum)
    _guncelle(klasor, lambda veri: _hazirlik_yaz(tablo, _tablo(veri, tablo), adimlar, veri))


# ---------------------------------------------------------------------------
# YON ONERISI (kod; ESLESME OLCUMUNE dayanir): kullanici bu tablonun HEDEFINI baska tablodan aliyorsa, eslesme kolonlari OTEKI
# tabloda her anahtar icin TEK satirken BU tabloda yineleniyorsa (olay duzeyinde tablo), baz tablonun satirlarini oteki tablo
# belirlemelidir: hedef zaten o tablonun kolonudur, bu tablonun olaylari kimlik basina ozetlenip ona eklenir. Hedefi olay
# tablosuna tasimak her olaya ayni hedefi yazar ve baz tablonun satir duzeyini olaya indirir. Oneri YALNIZ olcum varken ve
# olcum bunu gosterirken cikar; UYGULAMA kullanicinin tiklamasiyla (yon_cevir): roller oteki tabloya tasinir, hedef bu tablonun
# adimindan cikar. Hicbir sey kendiliginden degismez.
# ---------------------------------------------------------------------------
def yon_onerisi(t, adim):
    """Adim icin yon onerisi | None: {"tablo", "gorunen", "kolonlar": oteki tablodaki hedef kolonlari, "adlar": bu tablodaki
    adlari, "anahtar": [[bu, oteki]], "satir": bu tablonun eslesme kolonlari dolu satiri, "anahtar_sayisi": bu tabloda farkli
    anahtar, "oteki_anahtar": oteki tabloda farkli anahtar (her biri tek satir), "kesin": olcum tablonun tamamindan mi}."""
    if not isinstance(adim, dict) or adim.get("tur") != "ekle":
        return None
    hedef = set(roller(t)["hedef"]["kolonlar"])
    alinan = [k for k in adim.get("kolonlar") or [] if k.get("ad") in hedef]
    k = t.get("hedef_esleme") if isinstance(t.get("hedef_esleme"), dict) else None
    if not alinan or not k or k.get("tablo") != adim.get("tablo"):
        return None
    anahtar = sorted([str(a), str(b)] for a, b in adim.get("anahtar") or [])
    olcum = [x for x in k.get("satirlar") or [] if sorted([str(a), str(b)] for a, b in x.get("ciftler") or []) == anahtar]
    if not olcum:
        return None
    x = olcum[0]
    dolu = int(k.get("ana_satir") or 0) - int(x.get("bos_satir") or 0)
    bu_anahtar, oteki_anahtar = int(x.get("ana_anahtar") or 0), int(x.get("oteki_anahtar") or 0)
    if x.get("oteki_coklu") or not oteki_anahtar or not bu_anahtar or bu_anahtar >= dolu:
        return None                 # (oteki tabloda anahtar tek satir degil ya da bu tabloda yinelenmiyor: yon dogru)
    return {"tablo": adim["tablo"], "gorunen": gorunen_ad(adim["tablo"]), "kolonlar": [q["kolon"] for q in alinan], "adlar": [q["ad"] for q in alinan],
            "anahtar": [[str(a), str(b)] for a, b in adim["anahtar"]], "satir": dolu, "anahtar_sayisi": bu_anahtar, "oteki_anahtar": oteki_anahtar,
            "kesin": k.get("kaynak") != "hizli"}


def yon_cevir(durum, tablo, sira):
    """Yon onerisini UYGULAR (kullanicinin tiklamasiyla): baz tablonun satirlarini OTEKI tablo belirler.
      - oteki tablo: alinan kolonlar HEDEF rolune eklenir; tekil kimligi secili degilse eslesme kolonlari tekil kimlik olur;
      - bu tablo: hedef rolunden alinan kolonlar cikar; tekil kimligi secili degilse eslesme kolonlari tekil kimlik olur;
      - adimdan alinan hedef kolonlari cikar (baska kolon kalmazsa adim silinir); o kolonlara bakan filtre kosullari silinir.
    Baska bir adim (yeni kolon / kolon alma) o kolona bakiyorsa NEDENIYLE durur. Doner: yapilanlarin ozeti."""
    klasor = _klasor(durum)
    ozet = {}

    def islev(veri):
        t = _tablo(veri, tablo)
        adimlar = hazirlik_adimlari(t)
        try:
            adim = adimlar[int(sira)] if 0 <= int(sira) < len(adimlar) else None
        except (TypeError, ValueError):
            adim = None
        o = yon_onerisi(t, adim)
        if not o:
            raise AdimHatasi("Bu adım için yön önerisi yok (eşleşme ölçümü yok ya da öneriyi desteklemiyor).")
        oteki = _tablo(veri, o["tablo"])
        sol, sag = [a for a, _b in o["anahtar"]], [b for _a, b in o["anahtar"]]
        eksik = [c for c in sag + o["kolonlar"] if c not in (oteki.get("kolonlar") or [])]
        if eksik:
            raise AdimHatasi("«%s» tablosunda şu kolonlar çalışılacak kolonlar arasında değil: %s. Önce o tabloda bu kolonları seçin."
                             % (gorunen_ad(o["tablo"]), ", ".join(eksik[:6])))
        cikan = set(o["adlar"])
        yeni, silinen_kosul, adim_silindi = [], 0, False
        for i, a in enumerate(adimlar):
            if i == int(sira):
                kalan = [q for q in a["kolonlar"] if q["ad"] not in cikan]
                if kalan:
                    yeni.append(dict(a, kolonlar=kalan))
                else:
                    adim_silindi = True
            elif a["tur"] == "filtre":
                kalan = [c for c in a["kosullar"] if c.get("kolon") not in cikan]
                silinen_kosul += len(a["kosullar"]) - len(kalan)
                if kalan:
                    yeni.append(dict(a, kosullar=kalan))
            else:
                bakan = set(duzenleme.kullanilan(a["tanim"])) if a["tur"] == "kolon" else set(s_ for s_, _g in a["anahtar"]) | set(k_["tutar"] for k_ in a.get("kolonlar") or [] if k_.get("tutar"))
                if bakan & cikan:
                    raise AdimHatasi("%d. hazırlık adımı %s kolonuna bakıyor: önce o adımı kaldırın ya da değiştirin." % (i + 1, ", ".join("«%s»" % c for c in sorted(bakan & cikan))))
                yeni.append(a)
        orl, rl = roller(oteki), roller(t)
        o_hedef = orl["hedef"]["kolonlar"] + [c for c in o["kolonlar"] if c not in orl["hedef"]["kolonlar"]]
        if len(o_hedef) > ROL_KOLON_EN_COK["hedef"]:
            raise AdimHatasi("«%s» tablosunda hedef için en çok %d kolon seçilebilir." % (gorunen_ad(o["tablo"]), ROL_KOLON_EN_COK["hedef"]))
        orl["hedef"] = {"kolonlar": o_hedef, "yok": False}
        if not orl["kimlik"]["kolonlar"]:
            orl["kimlik"] = {"kolonlar": list(sag), "yok": False}
            ozet["oteki_kimlik"] = list(sag)
        rl["hedef"] = {"kolonlar": [c for c in rl["hedef"]["kolonlar"] if c not in cikan], "yok": False}
        if not rl["kimlik"]["kolonlar"]:
            rl["kimlik"] = {"kolonlar": list(sol), "yok": False}
            ozet["bu_kimlik"] = list(sol)
        _hazirlik_yaz(tablo, t, yeni, veri)
        oteki["roller"], t["roller"] = orl, rl
        ozet.update({"tablo": o["gorunen"], "hedef": list(o["kolonlar"]), "adim_silindi": adim_silindi, "silinen_kosul": silinen_kosul})
    _guncelle(klasor, islev)
    return ozet


def hazirlik_alani(tablo, t, veri=None):
    """Sayfaya giden: {"adimlar": [adim + "metin" (okunur) + "bakabilir": o adimin bakabildigi kolonlar], "sonra": butun
    adimlardan sonraki kolonlar, "kolon_olur": yeni kolon / baska tablodan kolon adimi tanimlanabilir mi, "sinir", "hata":
    kayitli adimlar SIMDIKI sayfayla gecerli degilse nedeni (or. kolon alinan tablo sayfadan cikarildi)}. Kolon alinabilecek
    tablolar ve kolonlari tablonun `hedef_ek.secenekler` alanindadir (ayni liste)."""
    adimlar = hazirlik_adimlari(t)
    kaynak = _tum_kolonlar(t)
    bak = hazirlik.kolonlar_adimda(adimlar, kaynak)
    olur = duzenlenir(tablo, t)
    hata = ""
    if isinstance(veri, dict) and any(a.get("tur") == "ekle" for a in adimlar):
        try:
            hazirlik.dogrula(adimlar, dict((k, v) for k, v in (t.get("tur") or {}).items() if k in kaynak), kaynak, kolon_olur=olur, tablolar=ekle_tablolari(veri, tablo))
        except ValueError as e:
            hata = str(e)
    def zengin(i, a):
        d_ = dict(a, metin=hazirlik.metin(a), bakabilir=bak[i])
        yon = yon_onerisi(t, a)         # (hedef baska tablodan aliniyor ve olcum «satirlari o tablo belirlemeli» diyor)
        if yon:
            d_["yon"] = yon
        return d_
    return {"adimlar": [zengin(i, a) for i, a in enumerate(adimlar)], "sonra": bak[-1],
            "kolon_olur": olur, "hata": hata,
            "sinir": {"adim": hazirlik.EN_COK_ADIM, "kolon": duzenleme.EN_COK_TURET, "kural": duzenleme.EN_COK_KURAL, "kosul": on_filtre.EN_COK_KOSUL,
                      "ekle": duzenleme.EN_COK_EKLE, "anahtar": duzenleme.EN_COK_ANAHTAR, "yedek": duzenleme.EN_COK_YEDEK}}


# ===========================================================================
# KIMLIK ICI PROFIL (fe_agent/kimlik_profil.py, ozet_spark.kimlik_profili): secilen tekil kimlik icin her kolon kimlik
# icinde sabit mi, degisiyor mu; kimlik basina kac satir var. Kolon ozeti recipe'inin «profil» moduyla hesaplanir (ayri
# recipe kurulmaz); ozet isleriyle AYNI sirada calisir (_OZET_SIRA: ayni recipe ayni anda tek is calistirir).
# KAYNAK (onem sirasiyla; kullanici «tablonun tamami»ni ayrica isteyebilir):
#   ornek: kimlik bazli orneklem veri seti varsa o (secilen kimliklerin BUTUN satirlari: kimlik ici olculer kesin);
#   hizli: kolon ozetinin hizli taramasinin dosyalari (dakikalar; degerler en az degerlerdir);
#   tam  : tablonun tamami (kucuk tabloda varsayilan; cok buyuk tabloda saatler surebilir).
# Kayit: taslakta tablonun "kimlik_profil" alani.
# ===========================================================================
def profil_kaynagi(t, bolum=False):
    """(kaynak kodu, girdi veri seti | None (tablonun kendisi), dosyalar). VARSAYILAN TABLONUN TAMAMIDIR. bolum=True (kullanici
    ACIKCA secti): kimlik bazli orneklem veri seti varsa o, yoksa hizli taramanin okudugu dosyalar; ikisi de yoksa yine tamami.
    KURAL: kullanici secmediyse tablonun bir bolumunden degisken karari verilmez (bkz. ozet_aday.dayanak)."""
    if bolum:
        ov = t.get("ornek_veri") if isinstance(t.get("ornek_veri"), dict) else {}
        if ov.get("yontem") == "kimlik" and ov.get("ad"):
            return "ornek", str(ov["ad"]), []
        dosyalar = list((t.get("ozet") or {}).get("ornek_dosyalar") or [])
        if dosyalar:
            return "hizli", None, dosyalar
    return "tam", None, []


# OZET TARIFININ «MOD» ISLERI (kimlik ici profil, eslesme denetimi): SUREN ISIN KAYDI taslakta tutulur (tablonun "profil_kosu" /
# "esleme_kosu" alani: {"kosu", "bas", "arg"}). Arka uc is surerken yeniden baslarsa (HTML / kod kaydedilince olur) sayfa
# acilinca bu kayittan isin surdugu anlasilir ve ona YENIDEN BAGLANILIR (mod_isi_devam_dene); is o arada bittiyse sonucu alinir.
MOD_ISI_ALANI = {"profil": "profil_kosu", "esleme": "esleme_kosu", "iliski": "iliski_kosu", "kapsam": "kapsam_kosu"}
MOD_BEKLEME_SN = 20.0       # suren kolon ozeti isinin bitmesi bu aralikla yoklanir


def _mod_kosu_yaz(klasor, tablo, tur, kayit):
    alan_ = MOD_ISI_ALANI.get(tur)
    if not alan_:               # (yeniden baglanilmayan is: dil modeli yorumunun icindeki satir secimi / sayim)
        return

    def islev(veri):
        t2 = (veri.get("tablo") or {}).get(tablo)
        if t2 is not None:
            if kayit:
                t2[alan_] = kayit
            else:
                t2.pop(alan_, None)
    try:
        _guncelle(klasor, islev)
    except Exception:           # pylint: disable=broad-except
        pass                    # (kayit yazilamadi: yalniz yeniden baglanma olmaz; is etkilenmez)


def _mod_isi_kos(klasor, tablo, tur, girdiler, istek, sonuc_yolu, arg, devam, etiket, asama=""):
    """Ozet tarifinin mod isini calistirir ve sonucunu (sozluk) doner. devam (suren isin kaydi) verildiyse yeni is BASLATMAZ:
    suren ise yeniden baglanip bitmesini bekler, bittiyse sonucunu alir. Sonucun bu kosuya ait oldugu sonuc dosyasindaki kosu
    kimliginden dogrulanir."""
    import uuid
    from fe_agent import spark_is
    try:
        if devam:
            kosu = str(devam["kosu"])
            _is_yaz(klasor, tablo, tur, kosuyor=True)
            spark_is.devam_bekle("ozet", kosu, klasor)
        else:
            # ayni recipe'in SUREN bir isi varsa (arka uc yeniden basladiktan sonra sahipsiz kalmis kolon ozeti) baslatmak onu
            # durdururdu: is REDDEDILMEZ, o isin bitmesi BEKLENIR (ne beklendigi ekranda yazar), sonra baslar
            son_ = time.time() + spark_is.bekleme()
            while spark_is.suren_is_var("ozet"):
                if time.time() > son_:
                    raise AdimHatasi("Dataiku'da süren kolon özeti işi %d dakikada bitmedi; %s başlatılamadı. Özet bitince yeniden deneyin." % (spark_is.bekleme() // 60, etiket.lower()))
                _is_yaz(klasor, tablo, tur, asama="süren kolon özeti işinin bitmesi bekleniyor")
                bekle_son = time.time() + MOD_BEKLEME_SN
                while time.time() < bekle_son:             # (beklerken iptal edilirse hemen birakilir)
                    iptal_denetle(klasor, tablo, tur)
                    time.sleep(min(1.0, MOD_BEKLEME_SN))
            _is_yaz(klasor, tablo, tur, asama=asama)
            iptal_denetle(klasor, tablo, tur)
            kosu = uuid.uuid4().hex
            _mod_kosu_yaz(klasor, tablo, tur, {"kosu": kosu, "bas": time.time(), "arg": arg})
            _is_yaz(klasor, tablo, tur, kosuyor=True)
            try:
                kosu = spark_is.calistir("ozet", girdiler, istek, klasor, kosu_id=kosu)
            except AdimHatasi:
                # Is BASARISIZ bitti: tarif nedenini (kok nedeni onde) sonuc dosyasina yazmistir. Dataiku'nun is ozeti yigin
                # izinin basini verir ve isi «kolon ozeti» diye adlandirir; bu kosunun kendi hata kaydi varsa O gosterilir.
                try:
                    yazilan = spark_is.json_oku(spark_is.klasor("AMP_OZET"), sonuc_yolu)
                except Exception:           # pylint: disable=broad-except
                    yazilan = None
                if isinstance(yazilan, dict) and yazilan.get("kosu_id") == kosu and yazilan.get("hata"):
                    raise AdimHatasi("%s yapılamadı: %s" % (etiket, yazilan["hata"]))
                raise
        sonuc = spark_is.json_oku(spark_is.klasor("AMP_OZET"), sonuc_yolu)
        if not isinstance(sonuc, dict) or sonuc.get("kosu_id") != kosu:
            raise AdimHatasi("İş sürerken sayfanın arka ucu yeniden başladı; iş Dataiku'da sürmüyor ve sonucu da yazılmamış (durdurulmuş ya da başarısız bitmiş olabilir). Yeniden başlatın."
                             if devam else "%s işi bitti ama sonucu okunamadı." % etiket)
        if sonuc.get("hata"):
            raise AdimHatasi(str(sonuc["hata"]))
        return sonuc
    finally:
        _is_yaz(klasor, tablo, tur, kosuyor=False)
        _mod_kosu_yaz(klasor, tablo, tur, None)


def mod_isi_devam_dene(klasor, tablo, t):
    """Tablonun suren profil / eslesme denetimi isi kaydi var ama BU SUREC onu tanimiyorsa (arka uc yeniden basladi) isi
    «calisiyor» diye kaydeder ve arka planda yeniden baglanir. Bekleme sinirindan eski kayit silinir."""
    from fe_agent import spark_is
    for tur, alan_ in MOD_ISI_ALANI.items():
        kosu = t.get(alan_) if isinstance(t.get(alan_), dict) else None
        if not kosu or not kosu.get("kosu"):
            continue
        with _KILIT:
            if (klasor, tablo, tur) in _ISLER:      # bu surec isi biliyor (suruyor ya da bitti)
                continue
        bas = float(kosu.get("bas") or 0)
        if not 0 <= time.time() - bas < spark_is.bekleme():
            _mod_kosu_yaz(klasor, tablo, tur, None)
            continue
        with _KILIT:
            if (klasor, tablo, tur) in _ISLER:
                continue
            _ISLER[(klasor, tablo, tur)] = {"durum": "calisiyor", "hata": "", "bas": bas, "bit": None}
        arg = kosu.get("arg") if isinstance(kosu.get("arg"), dict) else {}
        if tur == "profil":
            hedef, argl = _profil_calistir, (klasor, tablo, arg.get("kaynak") or "tam", arg.get("girdi"), dict(arg.get("istek") or {}), dict(kosu))
        elif tur == "iliski":
            hedef, argl = _iliski_say_calistir, (klasor, tablo, dict(arg.get("istek") or {}), dict(kosu))
        elif tur == "kapsam":
            hedef, argl = _kapsam_calistir, (klasor, tablo, dict(arg.get("istek") or {}), dict(kosu))
        else:
            hedef, argl = _hedef_esleme_calistir, (klasor, tablo, arg.get("oteki") or "", arg.get("kaynak") or "tam", dict(arg.get("istek") or {}), dict(kosu))
        threading.Thread(target=hedef, args=argl, daemon=True).start()


def _profil_calistir(klasor, tablo, kaynak, girdi, istek, devam=None):
    from fe_agent import ozet_spark
    alindi = False
    try:
        _is_yaz(klasor, tablo, "profil", asama="sırada bekliyor")
        _sira_al(klasor, tablo, "profil")
        alindi = True
        _is_yaz(klasor, tablo, "profil", asama="")
        sonuc = _mod_isi_kos(klasor, tablo, "profil", _ek_girdili([girdi or tablo], istek.get("turet")), istek, ozet_spark.profil_yolu(girdi or tablo), {"kaynak": kaynak, "girdi": girdi, "istek": istek}, devam, "Kimlik içi profil")
        kayit = dict((a, sonuc.get(a)) for a in ("kimlik_sayisi", "satir", "cok_satirli", "satir_medyan", "satir_p95", "satir_en_cok", "kolon", "olculemeyen"))
        kayit.update({"kimlik": list(istek["kimlik"]), "kaynak": kaynak, "filtre": list(istek.get("filtre") or []), "zaman": time.time(), "sure": sonuc.get("gecen"),
                      "secildi": kaynak != "tam"})      # (tablonun bir bolumu yalniz kullanici ACIKCA sectiyse okunur)
        _guncelle(klasor, lambda veri: _tablo(veri, tablo).update(kimlik_profil=kayit))
        _is_yaz(klasor, tablo, "profil", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        _is_yaz(klasor, tablo, "profil", durum="hata", hata=str(e).split("\n\n")[0][:600], bit=time.time())
    finally:
        if alindi:
            _OZET_SIRA.release()


def profil_baslat(durum, tablo, bolum=False, esli=False):
    """Kimlik ici profili arka planda hesaplar: TABLONUN TAMAMINDAN. bolum=True: kullanici tablonun bir bolumunu secti
    (kimlik bazli orneklem ya da hizli taramanin dosyalari; profil_kaynagi)."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    if sunucu_tablo.sunucu_mu(tablo):
        raise AdimHatasi("Kimlik içi profil yalnız Dataiku veri setleri için hesaplanır.")
    kimlik = list(roller(t)["kimlik"]["kolonlar"])
    if not kimlik:
        raise AdimHatasi("Önce tekil kimlik kolonunu seçin: profil o kimliğe göre hesaplanır.")
    kaynak, girdi, dosyalar = profil_kaynagi(t, bolum)
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "profil")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "profil")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    istek = {"mod": "profil", "kimlik": kimlik, "kolonlar": list(t.get("kolonlar") or []), "filtre": ornek_filtresi(t), "dosyalar": dosyalar,
             "turet": sade_turetleri(t)}
    if esli:
        _profil_calistir(klasor, tablo, kaynak, girdi, istek)
    else:
        threading.Thread(target=_profil_calistir, args=(klasor, tablo, kaynak, girdi, istek), daemon=True).start()


def profil_alani(klasor, tablo, t):
    """Sayfaya giden: {"olur", "kimlik": tablonun simdiki tekil kimligi, "kaynak": simdi hesaplansa kullanilacak kaynak,
    "is", "son": profil kaydi | None}."""
    from fe_agent import kimlik_profil
    kimlik = list(roller(t)["kimlik"]["kolonlar"])
    kaynak, bolum = "tam", profil_kaynagi(t, True)[0]         # (bolum: kullanicinin SECEBILECEGI bolum; yoksa "tam")
    return {"olur": duzenlenir(tablo, t), "kimlik": kimlik, "kaynak": kaynak, "bolum": "" if bolum == "tam" else bolum,
            "bolum_adi": "" if bolum == "tam" else kimlik_profil.KAYNAK_ADI[bolum],
            "kaynak_adi": kimlik_profil.KAYNAK_ADI[kaynak], "is": _is_durumu(klasor, tablo, "profil"),
            "son": kimlik_profil.alan(t, t.get("kimlik_profil"), kimlik, ornek_filtresi(t))}


# ===========================================================================
# KOLONLAR ARASI BULGULARIN TABLONUN TAMAMINDA SAYILMASI, TEK BASINA (ozet tarifinin «iliski» modu; fe_agent/iliski_tam.py).
# Kolon ozeti bu sayimi yalniz tam taramada yapar; bulgular hizli taramadan / rastgele satirlardan / ilk satirlardan geldiyse
# (ya da bir bulgu o sirada sayilamadiysa) sayim ayrica calisir (Duzenleme blogundaki «Tablonun Tamamında Say»; dil modeli
# yorumu isi ayni sayimi KENDI icinde yapar: yorum_tam_say): yalniz sayim
# calisir, ozet YENIDEN HESAPLANMAZ. Ayni is KIRILIMLARI da hesaplar (istek["kirilim"]; kirilim_* islevleri). ADAYLAR: kolon ozetinin olctugu bulgular; yoksa son yorumun bulgulari (tablonun ilk satirlarinda olculmus).
# KAYIT (ozete dokunulmaz): t["iliski_tam"] = {"zaman", "sure", "satir", "filtre", "turet", "bulgular": {anahtar: tam}};
# yorum isi bulgulara bu sayimi isler (tablo_yorum.tam_sayimi_isle) ve sayim bitince yorum KENDILIGINDEN yenilenir.
# ===========================================================================
# ---------------------------------------------------------------------------
# KIRILIMLAR: hedef, segment ve donem kolonlarinin HER DEGERI icin tablonun TAMAMINDAN satir adedi, satir payi, hedef orani ve
# sayi kolonlarinin dolu sayisi / toplami / ortalamasi / en kucugu / en buyugu. Dil modeli «bu tablodan ne uretilebilir» diye
# karar verirken bunlari OKUR (tablo_yorum: KIRILIMLAR; baz_oneri: tablo bilgisi); hicbirini kendisi hesaplamaz.
#   HESAP   : Spark (iliski_tam.kirilim), «tablonun tamamında sayım» isinin icinde (ayri tarama yok). Ekranda ayri dugmesi yoktur:
#             «Dil Modeline Yorumlat» isi, gecerli kaydi yoksa kendisi hesaplatir (her satir seciminde).
#   BOYUT   : hedef kolonu (ilki), segment kolonlari, donem kolonu (ilki; AY duzeyinde). Hedef ve segmentte kolon ozetine
#             gore en cok KIRILIM_DEGER_EN_COK farkli deger (kimlik gibi cok degerli kolon boyut olmaz).
#   OLCU    : kolon ozetinin «sayısal» dedigi, kimlik benzeri / kisisel olmayan ve rol verilmemis kolonlar (ilk
#             KIRILIM_OLCU_EN_COK tanesi, tablodaki sirayla).
#   KAYIT   : icerik tablonun kendi dosyasinda (deger dagilimlarinin yaninda: kirilim.json; her istekte taslakla tasinmaz),
#             kunyesi taslakta: t["kirilim"] = {"zaman", "sure", "satir", "filtre", "turet", "imza"} ya da {"zaman", "hata"}.
#   ESKIME  : kolon ozeti yeniden hesaplandi, on filtre / yeni kolonlar degisti ya da roller (boyut / olcu) degisti.
# ---------------------------------------------------------------------------
KIRILIM_DEGER_EN_COK = 50
KIRILIM_OLCU_EN_COK = 12
_KIRILIM = {}               # kirilim dosyasinin yolu -> icerik (ayni surecte yeniden okunmasin)


def _kirilim_yolu(klasor, tablo):
    return _dagilim_yolu(klasor, tablo).rsplit("/", 1)[0] + "/kirilim.json"


def _ozet_gizli(o):
    """Degerleri paylasilmayan kolon (kimlik benzeri / kisisel veri / saklanmayan metin): olcu de boyut da olmaz."""
    return bool((o or {}).get("kimlik") or (o or {}).get("saklanmaz")) or (o or {}).get("metin_turu") in ("kisisel", "kimlik")


def kirilim_tarifi(t, kodlu=False):
    """Tablonun kirilim tarifi: {"boyut": [{"kolon", "rol", "ay"}], "olcu": [kolon], "hedef": kolon | None, "atlanan":
    [kolon] (farkli degeri cok oldugu icin boyut olamayan hedef / segment kolonlari)}. Roller ve kolon ozetinden kurulur.
    SAYI TIPINDE KOD KOLONU (ozet_aday.kod_sayi_mu: banka kodu gibi) olcu OLMAZ: toplami / ortalamasi anlamsizdir.
    kodlu=True: onceki kural (kod kolonlari da olcu); yalniz ESKI kaydin gecerliligini tanimak icin (bkz. kirilim_durumu)."""
    from fe_agent import ozet_aday
    r = roller(t)
    kol = (t.get("ozet") or {}).get("kolon") if isinstance(t.get("ozet"), dict) else None
    kol = kol if isinstance(kol, dict) else {}
    boyut, atlanan, hedef = [], [], None
    for rol, adaylar, ay in (("hedef", r["hedef"]["kolonlar"][:1], False), ("segment", r["segment"]["kolonlar"] + r["kirilim"]["kolonlar"], False), ("donem", r["donem"]["kolonlar"][:1], True)):
        for k in adaylar:
            o = kol.get(k) if isinstance(kol.get(k), dict) else {}
            if any(b["kolon"] == k for b in boyut):
                continue
            if not ay and (o.get("tekil") is None or int(o.get("tekil") or 0) > KIRILIM_DEGER_EN_COK or _ozet_gizli(o)):
                atlanan.append(k)
                continue
            boyut.append({"kolon": k, "rol": rol, "ay": ay})
            if rol == "hedef":
                hedef = k
    rollu = set(k for kod, _ad in ROLLER for k in r[kod]["kolonlar"])
    olcu = [str(k) for k in (t.get("kolonlar") or []) if k not in rollu and isinstance(kol.get(k), dict) and kol[k].get("tur") == "sayısal"
            and not _ozet_gizli(kol[k]) and not kol[k].get("bekliyor") and (kodlu or not ozet_aday.kod_sayi_mu(k, kol[k]))][:KIRILIM_OLCU_EN_COK]
    return {"boyut": boyut, "olcu": olcu, "hedef": hedef, "atlanan": atlanan}


def _kirilim_imzasi(tarif):
    return json.dumps([[(b.get("kolon"), b.get("rol"), bool(b.get("ay"))) for b in tarif.get("boyut") or []], list(tarif.get("olcu") or []), tarif.get("hedef")],
                      ensure_ascii=False, default=str)


def kirilim_engeli(t, tablo):
    """Kirilimin bu tabloda NEDEN hesaplanamadigi (hesaplanabiliyorsa "")."""
    if sunucu_tablo.sunucu_mu(tablo):
        return "Kırılım yalnız Dataiku veri setlerinde hesaplanır"
    if not isinstance(t.get("ozet"), dict) or not (t.get("ozet") or {}).get("kolon"):
        return "Önce kolon özeti hesaplanmalı"
    tarif = kirilim_tarifi(t)
    if not tarif["boyut"]:
        if tarif["atlanan"]:
            return "Seçilen hedef, segment ve kırılım kolonlarının farklı değeri çok (en çok %d olabilir): %s" % (KIRILIM_DEGER_EN_COK, ", ".join(tarif["atlanan"]))
        return "Kırılım için hedef, dönem, segment ya da kırılım kolonu seçilmeli (1.4 Tekil Kimlik, Hedef, Dönem, Segment ve Kırılım)"
    return ""


def _kirilim_oku(klasor, tablo):
    yol = _kirilim_yolu(klasor, tablo)
    with _KILIT:
        if yol in _KIRILIM:
            return _KIRILIM[yol]
    veri = None
    try:
        from fe_agent import spark_is
        from fe_agent.akis_durum import _folder
        veri = spark_is.json_oku(_folder(), yol)
    except Exception:           # pylint: disable=broad-except
        veri = None
    veri = veri if isinstance(veri, dict) else {}
    with _KILIT:
        _KIRILIM[yol] = veri
        while len(_KIRILIM) > 12:
            _KIRILIM.pop(next(iter(_KIRILIM)))
    return veri


def kirilim_durumu(t):
    """Kunyeye gore kirilimin durumu: "yok" | "hata" | "eski" (ozet / filtre / yeni kolon / rol degisti) | "var"."""
    k = t.get("kirilim") if isinstance(t.get("kirilim"), dict) else None
    if not k:
        return "yok"
    if k.get("hata"):
        return "hata"
    ayni = lambda x, y: json.dumps(x, sort_keys=True, ensure_ascii=False, default=str) == json.dumps(y, sort_keys=True, ensure_ascii=False, default=str)   # noqa: E731
    if float(k.get("zaman") or 0) < float(((t.get("ozet") or {}).get("zaman")) or 0) or not ayni(list(k.get("filtre") or []), ornek_filtresi(t)) \
            or not ayni(list(k.get("turet") or []), sade_turetleri(t)) or k.get("imza") not in (_kirilim_imzasi(kirilim_tarifi(t)), _kirilim_imzasi(kirilim_tarifi(t, kodlu=True))):
        return "eski"           # (ikinci imza: kod kolonlari olcu sayilirken hesaplanmis kayit; GECERLIDIR, fazlasi okunurken atilir)
    return "var"


def kirilim_kaydi(klasor, t, tablo):
    """Tablonun GECERLI kirilimi (kirilim_isle ciktisi); yoksa / eskidiyse / dosyasi okunamadiysa None."""
    if kirilim_durumu(t) != "var":
        return None
    icerik = _kirilim_oku(klasor, tablo)
    if not isinstance(icerik.get("boyut"), list) or float(icerik.get("zaman") or 0) != float((t.get("kirilim") or {}).get("zaman") or 0):
        return None
    return kirilim_rol_yaz(t, kirilim_olcu_suz(icerik, kirilim_tarifi(t)["olcu"]))


def kirilim_rol_yaz(t, icerik):
    """Kirilim kaydinda KIRILIM rolundeki kolonun boyutu «kirilim» diye adlanir (hesap ve imza rol "segment" ile tutar: kolon
    segmentten kirilima alininca yeniden sayim gerekmez). Icerik kopyalanir."""
    kir = set(roller(t)["kirilim"]["kolonlar"])
    if not kir or not isinstance(icerik, dict):
        return icerik
    boyut = [dict(b, rol="kirilim") if (b.get("rol") == "segment" and (set(b.get("kolonlar") or [b.get("kolon")]) & kir)) else b
             for b in icerik.get("boyut") or []]
    return dict(icerik, boyut=boyut)


def kirilim_olcu_suz(icerik, tut):
    """Kayitli kirilimdan, artik OLCU SAYILMAYAN sayi kolonlarini (sayi tipinde kod kolonu) cikarir: yeniden sayim gerekmez.
    icerik: kirilim_isle ciktisi; tut: gecerli tarifin olcu kolonlari. Degisen yoksa icerigin kendisi doner."""
    olcu = [str(k) for k in icerik.get("olcu") or []]
    sira = [i for i, k in enumerate(olcu) if k in set(tut)]
    if len(sira) == len(olcu):
        return icerik
    sec = lambda liste: [liste[i] for i in sira if i < len(liste)] if isinstance(liste, list) else liste     # noqa: E731
    cikti = dict(icerik, olcu=[olcu[i] for i in sira], toplam=sec(icerik.get("toplam")))
    cikti["boyut"] = [dict(b, degerler=[dict(d, olcu=sec(d.get("olcu"))) for d in b.get("degerler") or []]) for b in icerik.get("boyut") or []]
    return cikti


def _ondalik(v):
    import decimal
    if v is None or isinstance(v, bool):
        return None
    try:
        d = decimal.Decimal(str(v))
    except Exception:           # pylint: disable=broad-except
        return None
    return d if d.is_finite() else None


def kirilim_sayi_yaz(v):
    """Sayinin ekrana ve dil modeline giden yazimi (hesap yok; yalniz bicim): binlik nokta, ondalik virgul. Tam sayi kesirsiz;
    kesirli sayi en cok iki basamak (0,01'den kucukse dort anlamli basamak). Deger yoksa bos metin."""
    import decimal
    d = _ondalik(v)
    if d is None:
        return ""
    if d != d.to_integral_value():
        if abs(d) >= decimal.Decimal("0.01"):
            d = d.quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
        else:
            d = d.quantize(decimal.Decimal(1).scaleb(d.adjusted() - 3), rounding=decimal.ROUND_HALF_UP)
    if d == d.to_integral_value():
        m = "{:,}".format(int(d))
    else:
        m = "{:,f}".format(d).rstrip("0").rstrip(".")
    return m.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def kirilim_isle(ham, zaman):
    """Spark sonucunu (iliski_tam.kirilim) saklanan ve sayfaya / dil modeline giden hale getirir. Paylar, hedef orani ve
    ortalamalar BURADA, Python ile hesaplanir (kesirli sayilar decimal ile; yuvarlama yalniz yazimda).
    Doner: {"zaman", "satir", "olcu": [kolon], "hedef": {"kolon", "deger", "satir", "oran"} | None,
            "toplam": [[dolu, toplam, ortalama, en kucuk, en buyuk]] (tablonun tamami; yazili),
            "boyut": [{"kolon", "rol", "ay", "deger_sayisi", "kalan", "degerler": [{"deger" (None: bos), "satir", "pay",
                       "hedef" (olay degerinin payi; hedef dolu satirlarda) | None, "hedef_satir", "olcu": [[...]]}]}]}.
    Iki segment kolonunun BIRLIKTE kirilimi da ayni listede bir boyuttur ("cift": True, "kolonlar": [a, b], "iliski")."""
    satir = int(ham.get("satir") or 0)
    olcu = [str(k) for k in ham.get("olcu") or []]

    def olcu_yaz(liste):
        cikti = []
        for x in (liste or [])[:len(olcu)]:
            dolu, top = int(x[0] or 0), _ondalik(x[1])
            ort = (top / dolu) if (top is not None and dolu) else None
            cikti.append([dolu, kirilim_sayi_yaz(top), kirilim_sayi_yaz(ort), kirilim_sayi_yaz(x[2]), kirilim_sayi_yaz(x[3])])
        return cikti
    hedef = None
    hb = next((b for b in ham.get("boyut") or [] if ham.get("hedef") and b.get("kolon") == ham["hedef"]), None)
    if hb is not None:
        dolu = [(d[0], int(d[1] or 0)) for d in hb.get("degerler") or [] if d[0] is not None]
        if len(dolu) == 2 and int(hb.get("deger_sayisi") or 0) <= 3:       # (iki degerli hedef: AZ olan deger «olay»)
            hedef = {"kolon": ham["hedef"], "deger": str(min(dolu, key=lambda x: (x[1], str(x[0])))[0])}
    boyutlar = []
    for b in ham.get("boyut") or []:
        capraz = {}
        for d, h, n in b.get("hedef") or []:
            if h is not None:
                k = capraz.setdefault(d, [0, 0])
                k[0] += int(n or 0)
                if hedef and str(h) == hedef["deger"]:
                    k[1] += int(n or 0)
        degerler = []
        for d, n, ol in b.get("degerler") or []:
            n = int(n or 0)
            c = capraz.get(d)
            degerler.append({"deger": None if d is None else str(d), "satir": n, "pay": (float(n) / satir) if satir else 0.0,
                             "hedef": (float(c[1]) / c[0]) if (hedef and c and c[0]) else None, "hedef_satir": c[1] if (hedef and c) else None,
                             "olcu": olcu_yaz(ol)})
        if b.get("ay"):         # (donem: zaman sirasiyla; bos en sonda)
            degerler.sort(key=lambda x: (x["deger"] is None, x["deger"] or ""))
        boyutlar.append({"kolon": str(b.get("kolon")), "rol": b.get("rol") or "", "ay": bool(b.get("ay")), "deger_sayisi": int(b.get("deger_sayisi") or len(degerler)),
                         "kalan": max(0, int(b.get("deger_sayisi") or 0) - len(degerler)), "degerler": degerler})
    # IKI SEGMENT KOLONU BIRLIKTE: tek kolonlu kirilimla AYNI bicimde bir «boyut» (kolon: «A + B», deger: «a · b») ve
    # "iliski": ikisi IC ICE mi (ust: ust grup olan kolon, alt: onun alt kirilimi) / birebir / ayri.
    for c in ham.get("cift") or []:
        a, b_ = [str(k) for k in (c.get("kolonlar") or ["", ""])][:2]
        capraz = {}
        for da, db, h, n in c.get("hedef") or []:
            if h is not None:
                k = capraz.setdefault((da, db), [0, 0])
                k[0] += int(n or 0)
                if hedef and str(h) == hedef["deger"]:
                    k[1] += int(n or 0)
        degerler = []
        for da, db, n, ol in c.get("degerler") or []:
            n = int(n or 0)
            k = capraz.get((da, db))
            degerler.append({"deger": " · ".join("Boş" if v is None else str(v) for v in (da, db)), "parca": [None if da is None else str(da), None if db is None else str(db)],
                             "satir": n, "pay": (float(n) / satir) if satir else 0.0,
                             "hedef": (float(k[1]) / k[0]) if (hedef and k and k[0]) else None, "hedef_satir": k[1] if (hedef and k) else None,
                             "olcu": olcu_yaz(ol)})
        a_cok, b_cok = int(c.get("a_cok") or 0), int(c.get("b_cok") or 0)
        iliski = ({"tur": "birebir"} if not a_cok and not b_cok else {"tur": "ic_ice", "ust": a, "alt": b_} if not b_cok
                  else {"tur": "ic_ice", "ust": b_, "alt": a} if not a_cok else {"tur": "ayri", "a_cok": a_cok, "b_cok": b_cok})
        boyutlar.append({"kolon": "%s + %s" % (a, b_), "kolonlar": [a, b_], "cift": True, "rol": "segment", "ay": False, "iliski": iliski,
                         "deger_sayisi": int(c.get("bilesim") or len(degerler)), "kalan": max(0, int(c.get("bilesim") or 0) - len(degerler)), "degerler": degerler})
    # KIRILIMSIZ (tablonun tamami): olay degerinin tablodaki payi ve satiri
    if hedef and hb is not None:
        hs = sum(int(d[1] or 0) for d in hb.get("degerler") or [] if d[0] is not None)
        ho = sum(int(d[1] or 0) for d in hb.get("degerler") or [] if d[0] is not None and str(d[0]) == hedef["deger"])
        hedef.update(satir=ho, oran=(float(ho) / hs) if hs else None)
    return {"zaman": zaman, "satir": satir, "olcu": olcu, "hedef": hedef, "toplam": olcu_yaz(ham.get("toplam")), "boyut": boyutlar}


def kirilim_alani(klasor, t, tablo):
    """Sayfaya giden kirilim: {"olur", "engel", "durum": yok | var | eski | hata, "hata", "zaman", "sure", "tarif": {"boyut":
    [{"kolon", "rol"}], "olcu": [...], "atlanan": [...]}, "veri": kirilim_isle ciktisi | None}."""
    engel = kirilim_engeli(t, tablo)
    tarif = kirilim_tarifi(t) if not engel else {"boyut": [], "olcu": [], "atlanan": []}
    durum = kirilim_durumu(t)
    veri = kirilim_kaydi(klasor, t, tablo) if durum == "var" else None
    if durum == "var" and veri is None:
        durum = "yok"           # (kunye var ama dosyasi okunamadi: yeniden hesaplanir)
    k = t.get("kirilim") if isinstance(t.get("kirilim"), dict) else {}
    return {"olur": not engel and not tablo_degisti(t), "engel": engel, "durum": durum, "hata": str(k.get("hata") or ""), "zaman": k.get("zaman") or 0,
            "sure": k.get("sure"), "rol_ad": dict(ROLLER),
            "tarif": {"boyut": [{"kolon": b["kolon"], "rol": "kirilim" if b["kolon"] in roller(t)["kirilim"]["kolonlar"] else b["rol"]} for b in tarif["boyut"]], "olcu": list(tarif["olcu"]), "atlanan": list(tarif.get("atlanan") or [])},
            "veri": veri}


def iliski_anahtari(b):
    """Bulgunun kimligi (tur + kolonlar + gosterim): sayim sonucu bulguya bununla eslenir."""
    return "%s|%s|%s" % (b.get("tur") or "", ",".join(str(k) for k in b.get("kolonlar") or []), b.get("gosterim") or "")


def iliski_tam_kaydi(t):
    """Tablonun GECERLI tek basina sayim kaydi ({anahtar: tam}); yoksa / eskidiyse {}. Eskime: sayimdan SONRA kolon ozeti
    yeniden hesaplandi (ozetin kendi sayimi daha yeni) ya da on filtre / yeni kolonlar degisti (baska satirlar sayilmisti)."""
    k = t.get("iliski_tam") if isinstance(t.get("iliski_tam"), dict) else None
    if not k or not isinstance(k.get("bulgular"), dict):
        return {}
    if float(k.get("zaman") or 0) < float(((t.get("ozet") or {}).get("zaman")) or 0):
        return {}
    ayni = lambda x, y: json.dumps(x, sort_keys=True, ensure_ascii=False, default=str) == json.dumps(y, sort_keys=True, ensure_ascii=False, default=str)   # noqa: E731
    if not ayni(list(k.get("filtre") or []), ornek_filtresi(t)) or not ayni(list(k.get("turet") or []), sade_turetleri(t)):
        return {}
    return k["bulgular"]


def iliski_adaylari(t):
    """Tablonun tamaminda sayilacak bulgular (aday): kolon ozetinin olctukleri; yoksa son yorumun bulgulari."""
    from fe_agent import kolon_iliski
    kolonlar = [str(k) for k in (t.get("kolonlar") or [])]
    kayitli = kolon_iliski.sec((t.get("ozet") or {}).get("iliski"), kolonlar) if isinstance(t.get("ozet"), dict) else None
    if kayitli is not None:
        return kayitli["bulgular"], kayitli
    son = (t.get("yorumlar") or [None])[-1] or {}
    il = son.get("iliski") if isinstance(son.get("iliski"), dict) else {}
    var = set(kolonlar)
    return [dict(b) for b in il.get("bulgular") or [] if isinstance(b, dict) and all(str(k) in var for k in b.get("kolonlar") or [])], il


def iliski_eksikleri(t, denenen=True):
    """Tablonun tamaminda SAYILMAMIS bulgular (kullaniciya «say» denebilecekler). denenen=True: tek basina sayimin deneyip
    SAYAMADIKLARI da girer (kullanici yeniden deneyebilir); False: yalniz hic denenmemisler (kendiliginden sayimda ayni
    bulgu her seferinde yeniden denenmesin)."""
    from fe_agent import kolon_iliski
    bulgular, il = iliski_adaylari(t)
    if il.get("yontem") == "tamami":
        return []
    kayit = iliski_tam_kaydi(t)
    cikti = []
    for b in bulgular:
        tam = kayit.get(iliski_anahtari(b))
        if kolon_iliski.tam_sayimi(b, il)["durum"] == "sayildi" or (isinstance(tam, dict) and tam.get("durum") == "sayildi"):
            continue
        if tam is None or denenen:
            cikti.append(b)
    return cikti


def _iliski_say_kos(klasor, tablo, istek, devam, tur, asama=""):
    """Sayim isini calistirir ve sonucunu tabloya yazar (t["iliski_tam"]). tur: isin sayfadaki turu ("iliski": «Tablonun
    Tamamında Say»; "yorum": dil modeli yorumunun icinde, «Tablonun Tamamı» seciliyken). Sira CAGIRANDA alinmis olmalidir."""
    from fe_agent import ozet_spark
    sonuc = _mod_isi_kos(klasor, tablo, tur, _ek_girdili([tablo], istek.get("turet")), istek, ozet_spark.iliski_yolu(tablo), {"istek": istek}, devam,
                         "Kolonlar arası bulguların sayımı", asama=asama)
    iptal_denetle(klasor, tablo, tur)
    yeni = dict((iliski_anahtari(b), b["tam"]) for b in sonuc.get("bulgular") or [] if isinstance(b, dict) and isinstance(b.get("tam"), dict))
    zaman = time.time()
    # KIRILIM (istendiyse ayni iste hesaplandi): icerigi tablonun kendi dosyasina, kunyesi taslaga yazilir
    kunye = None
    if isinstance(istek.get("kirilim"), dict):
        if isinstance(sonuc.get("kirilim"), dict):
            icerik = kirilim_isle(sonuc["kirilim"], zaman)
            yol = _kirilim_yolu(klasor, tablo)
            with _KILIT:
                _KIRILIM[yol] = icerik
            metin_yaz(yol, json.dumps(icerik, ensure_ascii=False, default=str))
            kunye = {"zaman": zaman, "sure": sonuc.get("gecen"), "satir": icerik.get("satir"), "filtre": list(istek.get("filtre") or []),
                     "turet": list(istek.get("turet") or []), "imza": _kirilim_imzasi(istek["kirilim"])}
        else:
            kunye = {"zaman": zaman, "hata": str(sonuc.get("kirilim_hata") or "kırılım hesaplanamadı")[:300]}

    def islev(veri):
        t2 = _tablo(veri, tablo)
        if yeni or not kunye:
            onceki = iliski_tam_kaydi(t2)       # (gecerliyse onceki sayimlar durur: yalniz eksikler sayilmis olabilir)
            t2["iliski_tam"] = {"zaman": zaman, "sure": sonuc.get("gecen"), "satir": sonuc.get("satir"), "filtre": list(istek.get("filtre") or []),
                                "turet": list(istek.get("turet") or []), "bulgular": dict(onceki, **yeni)}
        if kunye:
            t2["kirilim"] = kunye
    _guncelle(klasor, islev)


def _iliski_istegi(t, bulgular, kirilim=None):
    """Sayim isinin istegi. kirilim (kirilim_tarifi): verilirse ayni iste segment / hedef / donem kirilimi da hesaplanir."""
    alanlar = ("tur", "kolonlar", "gosterim", "bicim", "islem")
    istek = {"mod": "iliski", "bulgular": [dict((a, b[a]) for a in alanlar if b.get(a) is not None) for b in bulgular],
             "filtre": ornek_filtresi(t), "turet": sade_turetleri(t)}
    if kirilim:
        istek["kirilim"] = kirilim
    return istek


def _iliski_say_calistir(klasor, tablo, istek, devam=None):
    from fe_agent import tablo_yorum
    alindi = False
    try:
        _is_yaz(klasor, tablo, "iliski", asama="sırada bekliyor", ne="kirilim" if istek.get("kirilim") and not istek.get("bulgular") else "bulgu",
                adet=len(istek.get("bulgular") or []))
        _sira_al(klasor, tablo, "iliski")
        alindi = True
        _is_yaz(klasor, tablo, "iliski", asama="")
        _iliski_say_kos(klasor, tablo, istek, devam, "iliski")
        _is_yaz(klasor, tablo, "iliski", durum="bitti", bit=time.time())
        try:
            tablo_yorum.sayim_degisti(klasor, tablo)        # (yorum varsa: yeni sayimlarla kendiliginden yenilenir)
        except Exception:       # pylint: disable=broad-except
            pass
    except Exception as e:      # pylint: disable=broad-except
        _is_yaz(klasor, tablo, "iliski", durum="hata", hata=str(e).split("\n\n")[0][:600], bit=time.time())
    finally:
        if alindi:
            _OZET_SIRA.release()


def iliski_say_baslat(durum, tablo, esli=False, anahtar=None, hepsi=False, kirilim=False):
    """Tablonun TAMAMINDA sayim isi (arka planda). Neyin sayilacagi:
      anahtar : YALNIZ o bulgu (iliski_anahtari; sayilmis ya da sayilamamis olsa da yeniden sayilir);
      hepsi   : bulgularin HEPSI yeniden sayilir;
      kirilim : bulgu sayilmaz; segment / hedef / donem KIRILIMI hesaplanir (kirilim_tarifi);
      hicbiri : tablonun tamaminda sayilmamis bulgular (denenip sayilamayanlar dahil).
    Sayilacak bir sey yoksa AdimHatasi."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    if sunucu_tablo.sunucu_mu(tablo):
        raise AdimHatasi("Tablonun tamamında sayım yalnız Dataiku veri setlerinde yapılır.")
    ozet_gecerli_iste(t, tablo)
    tarif = None
    if kirilim:
        engel = kirilim_engeli(t, tablo)
        if engel:
            raise AdimHatasi(engel + ".")
        secilen, tarif = [], kirilim_tarifi(t)
    else:
        adaylar, il = iliski_adaylari(t)
        if il.get("yontem") == "tamami":
            raise AdimHatasi("Bulgular zaten tablonun tamamında ölçüldü.")
        if anahtar:
            secilen = [b for b in adaylar if iliski_anahtari(b) == str(anahtar)]
            if not secilen:
                raise AdimHatasi("Bu bulgu güncel bulgular arasında yok. «Dil Modeline Yorumlat» ile yorumu yenileyin.")
        elif hepsi:
            secilen = list(adaylar)
        else:
            secilen = iliski_eksikleri(t)
        if not secilen:
            raise AdimHatasi("Tablonun tamamında sayılacak bulgu yok.")
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "iliski")) or {}).get("durum") == "calisiyor":
            raise AdimHatasi("Bu tabloda süren bir sayım var; bitmesini bekleyin ya da iptal edin.")
        _ISLER[(klasor, tablo, "iliski")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None,
                                            "ne": "kirilim" if kirilim else "bulgu", "adet": len(secilen)}
    istek = _iliski_istegi(t, secilen, tarif)
    if esli:
        _iliski_say_calistir(klasor, tablo, istek)
    else:
        threading.Thread(target=_iliski_say_calistir, args=(klasor, tablo, istek), daemon=True).start()


# ---------------------------------------------------------------------------
# YORUMUN SATIRLARI: dil modeli yorumunda hangi satirlara bakilacagini KULLANICI secer (t["yorum_satir"]: {"yontem", "satir"}).
#   "ilk"    : tablonun ilk N satiri (tablo taranmaz; aninda).
#   "hedef"  : tablodan RASTGELE N satir; hedef kolon(lar)inin deger paylari tablodakiyle ayni tutulur.
#   "tabaka" : RASTGELE N satir; hedef + donem + segment kolonlarinin her deger bilesimi tablodaki payi kadar satir alir.
#   "tamami" : tablonun TAMAMI. Dil modeli butun satirlari OKUYAMAZ; bu secenekte (a) ornek degerler tablodan oranlari
#              koruyan rastgele YORUM_TAMAMI_SATIR satirdan gelir, (b) kolonlar arasi bulgularin HEPSI yorumdan once tablonun
#              tamaminda sayilir. Kolon analizinin sayilari her secenekte tablonun tamamindan (kolon ozeti) gelir.
# Rastgele secim Spark isidir (tablo taranir; ozet_spark._satir_recetesi). HAM SATIR KAYDEDILMEZ: secilen satirlar okunur
# okunmaz sonuc dosyasi silinir; kayitta yalniz satirlardan CIKARILANLAR durur (t["yorum_satir_kayit"]: dil modeline giden
# ornek degerler, satirlarda bulunan iliskiler ve secimin kaniti). Secim ya da tablonun yapisi degismedikce yeniden taranmaz.
# ---------------------------------------------------------------------------
YORUM_YONTEMLERI = (("ilk", "İlk Satırlar"), ("hedef", "Rastgele: Hedef Oranında"), ("tabaka", "Rastgele: Hedef, Dönem ve Segment Oranında"),
                    ("tamami", "Tablonun Tamamı"))
YORUM_TAMAMI_SATIR = 1000


def yorum_satir_secimi(t, satir=None):
    """Tablonun yorum satiri secimi: {"yontem", "satir"}. Kayitli secim yoksa "ilk" ve `satir` (ekranin gosterdigi sayi)."""
    k = t.get("yorum_satir") if isinstance(t.get("yorum_satir"), dict) else {}
    yontem = k.get("yontem") if k.get("yontem") in dict(YORUM_YONTEMLERI) else "ilk"
    return {"yontem": yontem, "satir": YORUM_TAMAMI_SATIR if yontem == "tamami" else onizleme_satiri(k.get("satir") or satir)}


def yorum_tabakasi(t, yontem):
    """Oranlari korunacak kolonlar, SIRAYLA denenecek secenekler olarak ([[kolonlar], ...]). "tamami"da ilki cok grup
    verirse sonraki (daha kaba) secenege dusulur; "hedef" ve "tabaka"da tek secenek vardir (olmazsa hata)."""
    r = roller(t)
    h, d, s = list(r["hedef"]["kolonlar"]), list(r["donem"]["kolonlar"]), list(r["segment"]["kolonlar"])
    if yontem == "hedef":
        return [h]
    if yontem == "tabaka":
        return [h + d + s]
    if yontem == "tamami":
        cikti = []
        for aday in (h + d + s, h + d, h, []):
            if aday not in cikti:
                cikti.append(aday)
        return cikti
    return [[]]


def yorum_satir_engeli(t, tablo, yontem):
    """Secenegin bu tabloda NEDEN kullanilamadigi (kullanilabiliyorsa "")."""
    if yontem == "ilk":
        return ""
    if sunucu_tablo.sunucu_mu(tablo):
        return "Rastgele seçim ve tablonun tamamı yalnız Dataiku veri setlerinde yapılır"
    r = roller(t)
    if yontem in ("hedef", "tabaka") and not r["hedef"]["kolonlar"]:
        return "Tablonun hedef kolonu seçilmedi (Kolon Rolleri)"
    if yontem == "tabaka" and not (r["donem"]["kolonlar"] or r["segment"]["kolonlar"]):
        return "Tablonun dönem ya da segment kolonu seçilmedi (Kolon Rolleri)"
    return ""


def yorum_satir_sec(durum, tablo, yontem, satir):
    """Kullanicinin secimini kaydeder. Secim HEMEN uygulanir: suren yorum isi yeni secimi alir, is yoksa yorum yeni secimle
    baslar (bkz. sayfa istegi "yorum_satir_sec")."""
    yontem = str(yontem or "")
    if yontem not in dict(YORUM_YONTEMLERI):
        raise AdimHatasi("Satır seçimi geçersiz.")

    def islev(veri):
        t = _tablo(veri, tablo)
        engel = yorum_satir_engeli(t, tablo, yontem)
        if engel:
            raise AdimHatasi(engel + ".")
        t["yorum_satir"] = {"yontem": yontem, "satir": onizleme_satiri(satir)}
    _guncelle(_klasor(durum), islev)


def _yorum_satir_imzasi(t, secim, gevsek=False):
    """gevsek: oranlari korunan kolonlar (roller) imzaya GIRMEZ. Kendiliginden yenilemede roller degismis olsa da daha once
    secilmis satirlar AYNI tablonun rastgele satirlaridir; yalniz ornek deger icin kullanilirlar (tablo yeniden taranmaz)."""
    import hashlib
    govde = [secim["yontem"], int(secim["satir"]), None if gevsek else yorum_tabakasi(t, secim["yontem"]), ornek_filtresi(t), sade_turetleri(t),
             [str(k) for k in (t.get("kolonlar") or [])]]
    return hashlib.md5(json.dumps(govde, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def yorum_satir_kaydi(t, secim, gevsek=False):
    """Bu secimle daha once secilmis satirlardan CIKARILANLAR ({"bulgu", "iliski", "bilgi", ...}); yoksa / eskidiyse None.
    Eskime: secim, roller, on filtre, yeni kolonlar ya da kolon secimi degisti; ya da kolon ozeti yeniden hesaplandi (tablo
    degismis olabilir). gevsek=True: kolon ozetinin yenilenmis olmasi eskime sayilmaz (kendiliginden yenilemede tablo
    yeniden TARANMAZ)."""
    k = t.get("yorum_satir_kayit") if isinstance(t.get("yorum_satir_kayit"), dict) else None
    if not k or not isinstance(k.get("bulgu"), dict):
        return None
    if k.get("imza") != _yorum_satir_imzasi(t, secim) and not (gevsek and k.get("imza_gevsek") and k["imza_gevsek"] == _yorum_satir_imzasi(t, secim, gevsek=True)):
        return None
    if not gevsek and float(k.get("ozet_zaman") or 0) != float(((t.get("ozet") or {}).get("zaman")) or 0):
        return None
    return k


def yorum_satir_getir(klasor, tablo, t, secim):
    """Secilen satirlari TABLODAN getirir (Spark isi; dil modeli yorumu isinin icinde calisir, «İptal» ile durur).
    Doner: (pandas.DataFrame, bilgi: ozet_spark.tabaka_bilgisi + "filtreli"). Sonuc dosyasi okunur okunmaz SILINIR."""
    from fe_agent import ozet_spark, spark_is
    engel = yorum_satir_engeli(t, tablo, secim["yontem"])
    if engel:
        raise AdimHatasi(engel + ".")
    istek = {"mod": "satir", "satir": int(secim["satir"]), "tabaka_dene": yorum_tabakasi(t, secim["yontem"]),
             "hedef": list(roller(t)["hedef"]["kolonlar"]),      # (kota once hedefin degerlerine dagitilir: hedef orani kaymaz)
             "kolonlar": [str(k) for k in (t.get("kolonlar") or [])] if t.get("kolon_secim") else [],
             "filtre": ornek_filtresi(t), "turet": sade_turetleri(t)}
    yol, alindi, sonuc = ozet_spark.satir_yolu(tablo), False, None
    try:
        _is_yaz(klasor, tablo, "yorum", asama="Satır seçimi sırada bekliyor")
        _sira_al(klasor, tablo, "yorum")
        alindi = True
        sonuc = _mod_isi_kos(klasor, tablo, "yorum", _ek_girdili([tablo], istek.get("turet")), istek, yol, {"istek": istek}, None, "Satır seçimi",
                             asama="Satırlar tablodan rastgele seçiliyor")
    finally:
        if alindi:
            _OZET_SIRA.release()
        try:                    # HAM SATIR TUTULMAZ: sonuc dosyasi (basarili da olsa, yarim da kalsa) silinir
            spark_is.klasor("AMP_OZET").delete_path(yol)
        except Exception:       # pylint: disable=broad-except
            pass
    iptal_denetle(klasor, tablo, "yorum")
    df = ozet_spark.satir_cercevesi(sonuc.get("kolonlar") or [], sonuc.get("turler") or [], sonuc.get("satirlar") or [])
    return df, dict(sonuc.get("bilgi") or {}, filtreli=bool(sonuc.get("filtreli")), sure=sonuc.get("gecen"))


def yorum_satir_kayit_yaz(klasor, tablo, secim, kayit):
    """Secilen satirlardan cikarilanlari tabloya yazar (ham satir YOK). Doner: yazilan kayit."""
    cikti = {}

    def islev(veri):
        t2 = _tablo(veri, tablo)
        cikti.update(dict(kayit, imza=_yorum_satir_imzasi(t2, secim), imza_gevsek=_yorum_satir_imzasi(t2, secim, gevsek=True), ozet_zaman=float(((t2.get("ozet") or {}).get("zaman")) or 0), zaman=time.time(),
                          yontem=secim["yontem"], satir=int(secim["satir"])))
        t2["yorum_satir_kayit"] = dict(cikti)
    _guncelle(klasor, islev)
    return cikti


_ESKI_TIP_NEDENI = re.compile(r"\((?:float|double|boolean|decimal\([^()]*\))\) metin olarak kar[şs][ıi]la[şs]t[ıi]r[ıi]lam[ıi]yor")


def _yeniden_sayilir(tam):
    """Onceki surumun «kolonun tipi (double) metin olarak karşılaştırılamıyor» diye sayamadigi bulgu: o tipler artik kendiliginden
    metne cevrilir, bulgu yeniden sayilir. (Baska nedenle sayilamayan bulgu her yorumda yeniden denenmez: tablo bosuna taranirdi.)"""
    return isinstance(tam, dict) and tam.get("durum") == "sayilamadi" and bool(_ESKI_TIP_NEDENI.search(str(tam.get("neden") or "")))


def yorum_tam_say(klasor, tablo, iliski):
    """«Tablonun Tamamı»: verilen bulgulardan tablonun tamaminda SAYILMAMIS olanlari sayar (dil modeli yorumu isinin icinde).
    Doner: sayilan bulgu sayisi (0: hepsi zaten sayilmis ya da bulgu yok)."""
    from fe_agent import kolon_iliski
    if not isinstance(iliski, dict):
        return 0
    t = _tablo(_oku(klasor), tablo)
    kayit = iliski_tam_kaydi(t)
    eksik = [] if iliski.get("yontem") == "tamami" else [b for b in iliski.get("bulgular") or [] if kolon_iliski.tam_sayimi(b, iliski)["durum"] != "sayildi"
                                                                    and (iliski_anahtari(b) not in kayit or _yeniden_sayilir(kayit[iliski_anahtari(b)]))]
    # KIRILIM: hesaplanabiliyorsa ve gecerli kaydi yoksa ayni iste hesaplanir (tablo bir kez daha taranmasin)
    tarif = kirilim_tarifi(t) if not kirilim_engeli(t, tablo) and kirilim_kaydi(klasor, t, tablo) is None else None
    if not eksik and not tarif:
        return 0
    alindi = False
    try:
        _is_yaz(klasor, tablo, "yorum", asama="Tablonun tamamındaki sayım sırada bekliyor")
        _sira_al(klasor, tablo, "yorum")
        alindi = True
        _iliski_say_kos(klasor, tablo, _iliski_istegi(t, eksik, tarif), None, "yorum",
                        asama="Bulgular ve kırılımlar tablonun tamamında sayılıyor" if eksik and tarif else
                        "Kırılımlar tablonun tamamında hesaplanıyor" if tarif else "Bulgular tablonun tamamında sayılıyor")
    finally:
        if alindi:
            _OZET_SIRA.release()
    return len(eksik) + (1 if tarif else 0)


def yorum_satir_alani(t, tablo):
    """Sayfaya giden secim: {"yontem", "satir", "secenekler": [{"kod", "ad", "engel"}], "sayilar": [...]}."""
    secim = yorum_satir_secimi(t)
    return {"yontem": secim["yontem"], "satir": secim["satir"], "secili": isinstance(t.get("yorum_satir"), dict),
            "secenekler": [{"kod": kod, "ad": ad, "engel": yorum_satir_engeli(t, tablo, kod)} for kod, ad in YORUM_YONTEMLERI],
            "sayilar": list(ONIZLEME_SECENEK)}


def sade_tekrar(t):
    """Sade tabloda birebir AYNI satirlarin teki mi kalsin (tekrar eden satirlar atilsin mi)."""
    return bool(t.get("sade_tekrar"))


def sade_tekrar_kaydet(durum, tablo, tekrar):
    def islev(veri):
        t = _tablo(veri, tablo)
        if tekrar:
            t["sade_tekrar"] = True
        else:
            t.pop("sade_tekrar", None)
    _guncelle(_klasor(durum), islev)


def sade_ek_ayarlar(t):
    """Sade tablonun YALNIZ ACIKKEN yazilan ayarlari (kapaliyken anahtar hic yazilmaz: bu ayarlar eklenmeden once kurulmus
    sade tablolarin imzasi ve suren islerin istegi degismesin). ozet: kimlik basina ozetleme adiminin govdesi
    (fe_agent/sade_ozet.py; imzaya girer, ise sorgusu ayrica gider)."""
    ek = {"tekrar": True} if sade_tekrar(t) else {}
    if isinstance(t.get("sade_ozet"), dict) and isinstance(t["sade_ozet"].get("adim"), dict):
        ek["ozet"] = t["sade_ozet"]["adim"]
    if hedef_ek(t):                 # hedef baska tablodan (left join; sade tablo yazilirken en son eklenir)
        ek["hedef_ek"] = hedef_ek(t)
    elif ek.get("ozet") and hedef_adimi(t) and hedef_adimi(t)["ad"] not in (ek["ozet"].get("anahtar") or []):
        # OZETLEME yururlukte ve hedef bir hazirlik adimiyla alinmis: ozetlenmis tabloda satir duzeyindeki hedef KALMAZ
        # (ozetlemenin anahtarinda tasinmiyorsa); ayni tanimla ozetlemeden SONRA yeniden eklenir (eslesme kolonlari
        # ozetlemenin anahtarinda olmali)
        ek["hedef_ek"] = hedef_adimi(t)
    return ek


def sade_ayar_imzasi(t):
    """Sade tabloyu BELIRLEYEN ayarlarin ozeti (on filtre, turetilen kolonlar, kolon secimi; aciksa ek ayarlar)."""
    import hashlib
    govde = {"filtre": ornek_filtresi(t), "turet": sade_turetleri(t), "kolonlar": list(t.get("kolonlar") or []) if t.get("kolon_secim") else None}
    govde.update(sade_ek_ayarlar(t))
    return hashlib.sha1(json.dumps(govde, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:12]


def calisilan_tablolar(veri):
    """Sonraki adimlara (birlestirme, baz tablo onerisi, iskelet) ONERILEN tablolar: «kenara» alinanlar haric."""
    return [ad for ad in veri.get("tablolar") or [] if not ((veri.get("tablo") or {}).get(ad) or {}).get("kenarda")]


def kolonu_alinan_tablolar(veri, ad):
    """«ad» sade tablosuna KOLONU ALINMIS tablolar (zincir boyunca: kaynagi da bir sade tabloysa onunkiler de). Bu tablolarin
    kolonlari sade tablonun icindedir; sade tablo sayfaya eklenince kaynakla birlikte kenara alinirlar (bkz. _sade_tabloyu_ekle)."""
    cikti, gorulen, sira = [], set(), [ad]
    while sira:
        simdi = sira.pop(0)
        if simdi in gorulen:
            continue
        gorulen.add(simdi)
        sk = ((veri.get("tablo") or {}).get(simdi) or {}).get("sade_kaynak")
        if not isinstance(sk, dict):
            continue
        adlar = [str(e.get("tablo") or "") for e in (sk.get("ekle") or []) if isinstance(e, dict)]
        adlar += [str(a.get("tablo") or "") for a in (sk.get("adimlar") or []) if isinstance(a, dict) and a.get("tur") == "ekle"]
        for t_ in adlar:
            if t_ and t_ != ad and t_ not in cikti:
                cikti.append(t_)
        if sk.get("tablo"):
            sira.append(str(sk["tablo"]))
    return cikti


def kenara_al(durum, tablo, kenarda):
    """Tabloyu kenara alir / geri getirir (sekmesi durur; sonraki adimlara onerilmez)."""
    klasor = _klasor(durum)

    def islev(veri):
        t = _tablo(veri, tablo)
        if kenarda:
            t["kenarda"] = True
        else:
            t.pop("kenarda", None)
        t.pop("kenar_yerine", None)     # (elle degisti: «kolonlari su tabloya alindi» notu kalkar)
    _guncelle(klasor, islev)


# ===========================================================================
# TABLO SOYU: uretilen (sade) tablo HANGI tablolardan, NASIL olustu. Ekranda sekmenin altindaki «neyden üretildi» seridi ve
# Tasarim Tahtasi'ndaki «Tablo Akışı» cizimi buradan beslenir. Butun sayilar kayittan (kod); dil modeli yok.
# ===========================================================================
def soy_ekleri(turet):
    """«Başka tablodan kolon» tanimlari, tablo + eslesme bazinda gruplanmis:
    [{"tablo", "anahtar": [[bu tablonun kolonu, oteki tablonun kolonu]], "kolonlar": [alinan kolonun buradaki adi], "yalniz_eslesen"}]"""
    gruplar = []
    for x in turet or []:
        if not isinstance(x, dict) or duzenleme.tur(x) != "ekle" or not x.get("tablo"):
            continue
        anahtar = [[str(a[0]), str(a[1])] for a in (x.get("anahtar") or []) if isinstance(a, (list, tuple)) and len(a) == 2]
        g = next((g_ for g_ in gruplar if g_["tablo"] == x["tablo"] and g_["anahtar"] == anahtar and g_["yalniz_eslesen"] == bool(x.get("yalniz_eslesen"))), None)
        if g is None:
            g = {"tablo": str(x["tablo"]), "anahtar": anahtar, "kolonlar": [], "yalniz_eslesen": bool(x.get("yalniz_eslesen"))}
            gruplar.append(g)
        if x.get("ad") and x["ad"] not in g["kolonlar"]:
            g["kolonlar"].append(str(x["ad"]))
    return gruplar


def soy_adimlari(t):
    """Tablonun hazirlik adimlari, SIRASIYLA ve akis semasina yetecek kadar sade:
    [{"tur": "kolon", "ad", "metin"} | {"tur": "ekle", "tablo", "anahtar", "kolonlar": [ad], "yalniz_eslesen", "duzelt"?: {"islem", "duzey",
    "yoksa", "tutarlar"} (tutar duzeltme adimi)} | {"tur": "filtre", "metin"}]"""
    return soy_adim_listesi(hazirlik_adimlari(t))


def soy_adim_listesi(adimlar):
    """soy_adimlari'nin govdesi: hazirlik adimlari listesinden (tablo yazilirken ISE GIDEN liste de verilebilir)."""
    from fe_agent import on_filtre
    cikti = []
    for a in adimlar or []:
        if a.get("tur") == "kolon":
            try:
                metin = duzenleme.aciklama(a["tanim"])
            except Exception:           # pylint: disable=broad-except
                metin = ""
            cikti.append({"tur": "kolon", "ad": str(a["tanim"]["ad"]), "metin": str(metin or "")})
        elif a.get("tur") == "ekle":
            cikti.append(dict({"tur": "ekle", "tablo": str(a["tablo"]), "anahtar": [list(c) for c in a.get("anahtar") or []],
                               "kolonlar": [str(k.get("ad") or k.get("kolon")) for k in a.get("kolonlar") or []], "yalniz_eslesen": bool(a.get("yalniz_eslesen"))},
                              **({"yedek": True} if a.get("yedek") else {}),
                              **({"duzelt": dict(a["duzelt"], tutarlar=[str(k.get("tutar") or "") for k in a.get("kolonlar") or []])} if hazirlik.duzeltme_mi(a) else {})))
        elif a.get("tur") == "filtre":
            metin = on_filtre.metin(a.get("kosullar") or [])
            if metin:
                cikti.append({"tur": "filtre", "metin": metin})
    return cikti


def tablo_soyu(veri):
    """Sayfadaki URETILEN tablolar, sayfadaki sirayla:
    [{"ad", "gorunen", "kaynak": {"ad", "gorunen", "satir", "kolon", "sayfada"}, "elenen" (uretilen tabloya gecmeyen kaynak
      kolonlar; bilinmiyorsa None), "cikan" (cikarilan satir; bilinmiyorsa None), "ekler": [soy_ekleri ogesi + "gorunen", "sayfada"],
      "adimlar" (soy_adimlari; «ekle» adiminda ayrica "gorunen"), "filtre", "yeni_kolonlar", "ozet_kimlik", "satir", "zaman"}]
    Ekler tablo yazilirken kaydedilen tanimdan okunur (sade_kaynak["ekle"]); eski kayitta yoksa kaynagin SIMDIKI hazirlik
    adimlarindan (o zamandan beri degismis olabilir)."""
    tablolar, kayit = list(veri.get("tablolar") or []), veri.get("tablo") or {}
    cikti = []
    for ad in tablolar:
        t = kayit.get(ad) or {}
        sk = t.get("sade_kaynak")
        if not isinstance(sk, dict) or not sk.get("tablo"):
            continue
        kaynak = str(sk["tablo"])
        kt = kayit.get(kaynak) or {}
        sv = kt.get("sade_veri") if isinstance(kt.get("sade_veri"), dict) and kt["sade_veri"].get("ad") == ad else {}
        # ADIMLAR (sirasiyla): tablo yazilirken kaydedilen; eski kayitta yoksa kaynagin SIMDIKI adimlari
        try:
            adimlar = [dict(a) for a in sk["adimlar"]] if isinstance(sk.get("adimlar"), list) else soy_adimlari(kt)
        except Exception:               # pylint: disable=broad-except
            adimlar = []
        for a in adimlar:
            if a.get("tur") == "ekle":
                a["gorunen"] = gorunen_ad(a.get("tablo") or "")
        if sk.get("filtre_metin") and not any(a.get("tur") == "filtre" for a in adimlar):       # (eski kayit: filtre yalniz metin olarak durur)
            adimlar.append({"tur": "filtre", "metin": str(sk["filtre_metin"])})

        if isinstance(sk.get("ekle"), list):
            ekler = sk["ekle"]
        else:                           # (eski kayit: ekler adimlardan; adimlarda yoksa kaynagin kolon tanimlarindan)
            ekler = [{"tablo": a["tablo"], "anahtar": a.get("anahtar") or [], "kolonlar": list(a.get("kolonlar") or []), "yalniz_eslesen": bool(a.get("yalniz_eslesen"))}
                     for a in adimlar if a.get("tur") == "ekle" and a.get("tablo")] or soy_ekleri(sade_turetleri(kt))
        alinan = set(k for e in ekler for k in e.get("kolonlar") or [])
        def sayi(v):
            return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else None
        ozetli = bool(sk.get("ozet_kimlik"))
        # ELENEN KOLONLAR: kaynagin veri setindeki kolonlarindan uretilen tabloya GECMEYENLER (yazilirken kaydedilen; eski
        # kayitta iki tablonun SIMDIKI kolonlarindan). Ozetlenmis tabloda kolonlar ozet degiskenine donustugu icin yazilmaz.
        if ozetli:
            elenen, kaynak_kolon = None, None
        elif isinstance(sk.get("elenen"), list):
            elenen, kaynak_kolon = [str(k) for k in sk["elenen"]], sayi(sk.get("kaynak_kolon"))
        else:
            kalan = set(_tum_kolonlar(t))
            elenen = [k for k in _tum_kolonlar(kt) if k not in kalan] if kalan and _tum_kolonlar(kt) else None
            kaynak_kolon = len(_tum_kolonlar(kt)) or None
        kaynak_satir = sayi((kt.get("ozet") or {}).get("satir"))
        # ADIM BASINA SAYIM yapildiysa kaynagin satiri O ISIN saydigidir (adimlarin sayilariyla ayni taramadan: toplam tutar)
        sayim = sk.get("sayim") if isinstance(sk.get("sayim"), dict) else {}
        if sayi(sayim.get("kaynak")) is not None and any(sayi(a.get("cikan")) is not None for a in adimlar):
            kaynak_satir = sayi(sayim["kaynak"])
        tekrar = bool(sk["tekrar"]) if "tekrar" in sk else bool(sv.get("tekrar")) if sv else False
        satir = sayi(sk.get("satir")) if sayi(sk.get("satir")) is not None else sayi(sv.get("satir")) if sv else sayi((t.get("ozet") or {}).get("satir"))
        # CIKAN SATIR: kaynagin satiri - yazilan satir. Baska tablodan kolon almak satir COGALTMAZ (oteki tabloda eslesme
        # kolonlari tekil degilse is hata verir), bu yuzden fark tam olarak cikarilan satirdir; ozetlenmis tabloda yazilmaz.
        cikan = kaynak_satir - satir if not ozetli and kaynak_satir is not None and satir is not None and kaynak_satir >= satir else None
        cikti.append({"ad": ad, "gorunen": gorunen_ad(ad),
                      "kaynak": {"ad": kaynak, "gorunen": gorunen_ad(kaynak), "satir": kaynak_satir, "kolon": kaynak_kolon, "sayfada": kaynak in tablolar},
                      "elenen": elenen, "cikan": cikan,
                      "ekler": [dict(e, gorunen=gorunen_ad(e["tablo"]), sayfada=e["tablo"] in tablolar) for e in ekler if isinstance(e, dict) and e.get("tablo")],
                      "adimlar": adimlar,
                      "filtre": str(sk.get("filtre_metin") or ""), "yeni_kolonlar": [k for k in (sk.get("turet") or []) if k not in alinan],
                      "ozet_kimlik": list(sk.get("ozet_kimlik") or []),
                      # kapsam: kolon alinan oteki tablolarin satirlarindan kaci bu tabloda yer aldi (sayildiysa; kapsam_*)
                      "kapsam": dict(sk["kapsam"]) if isinstance(sk.get("kapsam"), dict) else None,
                      # tekrar: birebir ayni satirlarin teki kaldi mi; tekrar_cikan: o yuzden cikan satir (sayildiysa)
                      "tekrar": tekrar, "tekrar_cikan": sayi(sayim.get("tekrar_cikan")) if tekrar else None,
                      "sayim_neden": str(sayim.get("neden") or ""),
                      "satir": satir, "zaman": sk.get("zaman")})
    return cikti


# ---------------------------------------------------------------------------
# OTEKI TABLOLARIN KAPSAMI (duzenleme.spark_kapsam): uretilen tabloya kolon alinan her oteki tablonun (or. hedef kitle)
# satirlarindan KACI uretilen tabloda yer aldi, kaci almadi. «Çıkan satır» ana tablonun satirlarini sayar; bu sayim ters yonu
# soyler («oteki tablodaki her kimlik bulundu mu?»). Sayi IKI yerden gelir: tablo olusturulurken ISIN ICINDE (kendiliginden)
# ya da sonradan, tablo yeniden yazilmadan, «Say» dugmesiyle (ozet tarifinin «kapsam» modu). Kayit uretilen tablonun
# sade_kaynak["kapsam"] alanindadir: {"satirlar": [{"tablo", "ciftler", "satir", "bulunan", ... | "neden"}], "zaman", "sure"}.
# ---------------------------------------------------------------------------
def kapsam_ekleri(turet):
    """Kapsami sayilacak eslesmeler: «başka tablodan kolon» tanimlari, tablo + eslesme bazinda tekil
    ([{"tablo", "ciftler": [[bu tablonun kolonu, oteki tablonun kolonu]]}]). Tutar duzeltme (katsayi tablosu) sayilmaz."""
    cikti = []
    for x in turet or []:
        if not isinstance(x, dict) or duzenleme.tur(x) != "ekle" or not x.get("tablo") or duzenleme.duzelt(x):
            continue
        ciftler = [[str(a[0]), str(a[1])] for a in (x.get("anahtar") or []) if isinstance(a, (list, tuple)) and len(a) == 2]
        if ciftler and not any(e["tablo"] == str(x["tablo"]) and e["ciftler"] == ciftler for e in cikti):
            cikti.append({"tablo": str(x["tablo"]), "ciftler": ciftler})
    return cikti[:duzenleme.KAPSAM_EN_COK]


def _kapsam_soydan(s_):
    """Uretilen tablonun soy kaydindan (tablo_soyu ogesi) sayilacak eslesmeler (kapsam_ekleri ile ayni bicim)."""
    cikti = []
    adimlar = [a for a in (s_.get("adimlar") or []) if isinstance(a, dict) and a.get("tur") == "ekle" and a.get("tablo")]
    for a in adimlar or [e for e in (s_.get("ekler") or []) if isinstance(e, dict) and e.get("tablo")]:
        if a.get("duzelt"):
            continue
        ciftler = [[str(c[0]), str(c[1])] for c in (a.get("anahtar") or []) if isinstance(c, (list, tuple)) and len(c) == 2]
        if ciftler and not any(e["tablo"] == str(a["tablo"]) and e["ciftler"] == ciftler for e in cikti):
            cikti.append({"tablo": str(a["tablo"]), "ciftler": ciftler})
    return cikti[:duzenleme.KAPSAM_EN_COK]


def _kapsam_kaydi(sonuc):
    """Isin sonucundan ({"satirlar", "sn" | "gecen"}) kayda yazilacak hal; sayi tasimayan satir nedeniyle durur."""
    if not isinstance(sonuc, dict) or not isinstance(sonuc.get("satirlar"), list):
        return None
    satirlar = []
    for x in sonuc["satirlar"]:
        if not isinstance(x, dict) or not x.get("tablo"):
            continue
        k = {"tablo": str(x["tablo"]), "ciftler": [list(c) for c in x.get("ciftler") or []]}
        if all(isinstance(x.get(a), (int, float)) and not isinstance(x.get(a), bool) for a in ("satir", "bulunan")):
            k.update(dict((a, int(x.get(a) or 0)) for a in ("satir", "bulunan", "bulunmayan", "bos", "anahtar", "bulunan_anahtar")))
            k["bulunmayan"] = max(0, k["satir"] - k["bulunan"])
        else:
            k["neden"] = str(x.get("neden") or "sayılamadı")[:300]
        satirlar.append(k)
    sure = sonuc.get("gecen") if sonuc.get("gecen") is not None else sonuc.get("sn")
    return {"satirlar": satirlar, "zaman": time.time(), "sure": sure}


def _kapsam_calistir(klasor, tablo, istek, devam=None):
    from fe_agent import ozet_spark
    alindi = False
    try:
        _is_yaz(klasor, tablo, "kapsam", asama="sırada bekliyor")
        _sira_al(klasor, tablo, "kapsam")
        alindi = True
        _is_yaz(klasor, tablo, "kapsam", asama="")
        girdiler = [tablo] + [e["tablo"] for e in istek.get("ekler") or [] if e["tablo"] != tablo]
        sonuc = _mod_isi_kos(klasor, tablo, "kapsam", list(dict.fromkeys(girdiler)), istek, ozet_spark.kapsam_yolu(tablo), {"istek": istek}, devam, "Eşleşme sayımı")
        kayit = _kapsam_kaydi(sonuc)
        if not kayit or not kayit["satirlar"]:
            raise AdimHatasi("Eşleşme sayımı işi bitti ama sonucu okunamadı.")
        iptal_denetle(klasor, tablo, "kapsam")

        def islev(veri):
            sk = _tablo(veri, tablo).get("sade_kaynak")
            if isinstance(sk, dict):
                sk["kapsam"] = kayit
        _guncelle(klasor, islev)
        _is_yaz(klasor, tablo, "kapsam", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        _is_yaz(klasor, tablo, "kapsam", durum="hata", hata=str(e).split("\n\n")[0][:600], bit=time.time())
    finally:
        if alindi:
            _OZET_SIRA.release()


def kapsam_baslat(durum, tablo, esli=False):
    """URETILEN tablonun (tablo) kolon aldigi oteki tablolarin kapsamini arka planda sayar; tablo YENIDEN YAZILMAZ."""
    klasor = _klasor(durum)
    veri = _oku(klasor)
    if sunucu_tablo.sunucu_mu(tablo):
        raise AdimHatasi("Eşleşme sayımı yalnız Dataiku veri setleri için yapılır.")
    soy = [s_ for s_ in tablo_soyu(veri) if s_["ad"] == tablo]
    ekler = _kapsam_soydan(soy[0]) if soy else []
    if not ekler:
        raise AdimHatasi("Bu tabloda sayılacak eşleşme yok (başka tablodan kolon alınmamış).")
    eksik = [e["tablo"] for e in ekler if sunucu_tablo.sunucu_mu(e["tablo"])]
    if eksik:
        raise AdimHatasi("%s sunucu tablosu; eşleşme sayımı yalnız Dataiku veri setleriyle yapılır." % gorunen_ad(eksik[0]))
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "kapsam")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "kapsam")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    istek = {"mod": "kapsam", "ekler": ekler}
    if esli:
        _kapsam_calistir(klasor, tablo, istek)
    else:
        threading.Thread(target=_kapsam_calistir, args=(klasor, tablo, istek), daemon=True).start()


def nasil_olustu(s_, kayit=None):
    """Uretilen tablonun kartindaki «Nasıl oluştu» tablosu: her KAYNAK TABLO bir satir (ondan NE ALINDI, satirlar NASIL
    SUZULDU, KAC SATIR CIKTI). s_: tablo_soyu ogesi. kayit: {tablo: kayit} (ek tablonun satir / kolon sayisi icin). Doner:
      {"satirlar": [{"tablo", "rol": "ana" | "ek", "satir", "kolon" (kaynagin boyutu; bilinmiyorsa None),
                     "alinan": {"ozet": True} | {"sayi", "toplam" (ana), "adlar" (ek: alinan kolonlar), "alinmayan" (ana)},
                     "filtre": [metin] (ana) | "esleme": [[bu tablonun kolonu, oteki tablonun kolonu]], "yalniz_eslesen" (ek),
                     "eslesme_cikan" (ana): [{"tablo", "cikan" | None}] karsiligi olmayan satirlari CIKARAN eslesmeler,
                     "cikan" (YALNIZ ana): ana tablodan cikan satir = filtreler + bu eslesmeler (sayilmadiysa None),
                     "kapsam_olur" (ek): bu tablonun kapsami sayilabilir mi (eslesmesi var, tutar duzeltme degil),
                     "kapsam" (ek): {"satir": oteki tablonun satiri, "bulunan": eslesme degeri URETILEN tabloda gecen satir,
                                     "bulunmayan", "bos"} | {"neden"} | None (sayilmadi)}],
    SATIR YALNIZ ANA TABLODAN CIKAR: «karsiligi olmayan satirlar cikarilsin» eslesmesinde cikan satirlar ANA tablonun
    satirlaridir, o yuzden sayi ana tablonun satirinda yazar (oteki tablonun satirinda «cikan» yoktur: ondan yalniz kolon alinir).
       "yeni": kuralla olusturulan kolonlar, "ozet_kimlik", "tekrar", "tekrar_cikan", "toplam_cikan", "sayim_neden"}
    Butun sayilar kayittan (kod saydi). Satir cikaran TEK islem varsa toplam cikan satir onundur (akis cizimiyle ayni kural)."""
    kayit = kayit if isinstance(kayit, dict) else {}
    adimlar = [a for a in (s_.get("adimlar") or []) if isinstance(a, dict)]

    def sayi(v):
        return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else None
    tekrar = bool(s_.get("tekrar"))
    cikaran = sum(1 for a in adimlar if a.get("tur") == "filtre" or (a.get("tur") == "ekle" and a.get("yalniz_eslesen"))) + (1 if tekrar else 0)
    toplam = sayi(s_.get("cikan"))

    def adim_cikan(a):
        n = sayi(a.get("cikan"))
        return n if n is not None else toplam if cikaran == 1 else None
    kaynak = s_.get("kaynak") or {}
    elenen = s_.get("elenen")
    sayilan = [x for x in ((s_.get("kapsam") or {}).get("satirlar") or []) if isinstance(x, dict)] if isinstance(s_.get("kapsam"), dict) else []
    filtreler = [a for a in adimlar if a.get("tur") == "filtre"]
    fc = [adim_cikan(a) for a in filtreler]
    ana = {"tablo": str(kaynak.get("gorunen") or kaynak.get("ad") or ""), "rol": "ana", "satir": sayi(kaynak.get("satir")), "kolon": sayi(kaynak.get("kolon")),
           "alinan": {"ozet": True} if elenen is None else {"sayi": (sayi(kaynak.get("kolon")) - len(elenen)) if sayi(kaynak.get("kolon")) is not None else None,
                                                            "toplam": sayi(kaynak.get("kolon")), "alinmayan": [str(k) for k in elenen]},
           "filtre": [str(a.get("metin") or "") for a in filtreler], "eslesme_cikan": [],
           "filtre_cikan": 0 if not filtreler else sum(fc) if all(n is not None for n in fc) else None}
    ana["cikan"] = ana["filtre_cikan"]
    satirlar = [ana]
    ekle = [a for a in adimlar if a.get("tur") == "ekle" and a.get("tablo")]
    if not ekle:                        # (eski kayit: adimlarda yok, ekler tanimdan)
        ekle = [dict(e, tur="ekle") for e in (s_.get("ekler") or []) if isinstance(e, dict) and e.get("tablo")]
    for a in ekle:
        esleme = [[str(c[0]), str(c[1])] for c in (a.get("anahtar") or []) if isinstance(c, (list, tuple)) and len(c) == 2]
        yalniz = bool(a.get("yalniz_eslesen"))
        dz = dict(a["duzelt"]) if isinstance(a.get("duzelt"), dict) else None       # (tutar duzeltme: katsayi tablosu ayri satirda)
        onceki = next((x for x in satirlar if x["rol"] == "ek" and x["ad"] == a["tablo"] and x["esleme"] == esleme and x["yalniz_eslesen"] == yalniz and x.get("duzelt") == dz), None)
        if yalniz:                      # (cikan satirlar ana tablonun satirlaridir: ana satira yazilir)
            n, ad_ = adim_cikan(a), str(a.get("gorunen") or gorunen_ad(a["tablo"]))
            var_ = next((x for x in ana["eslesme_cikan"] if x["tablo"] == ad_), None)
            if var_ is None:
                ana["eslesme_cikan"].append({"tablo": ad_, "cikan": n})
            else:
                var_["cikan"] = None if var_["cikan"] is None or n is None else var_["cikan"] + n
            ana["cikan"] = None if ana["cikan"] is None or n is None else ana["cikan"] + n
        if onceki is not None:          # (ayni tablodan ayni eslesmeyle ikinci adim: tek satirda toplanir)
            onceki["alinan"]["adlar"] += [str(k) for k in (a.get("kolonlar") or []) if str(k) not in onceki["alinan"]["adlar"]]
            onceki["alinan"]["sayi"] = len(onceki["alinan"]["adlar"])
            continue
        ek = kayit.get(a["tablo"]) if isinstance(kayit.get(a["tablo"]), dict) else {}
        adlar = [str(k) for k in (a.get("kolonlar") or [])]
        satirlar.append({"tablo": str(a.get("gorunen") or gorunen_ad(a["tablo"])), "ad": str(a["tablo"]), "rol": "ek",
                         "satir": sayi((ek.get("ozet") or {}).get("satir")), "kolon": len(_tum_kolonlar(ek)) or None,
                         "alinan": {"sayi": len(adlar), "adlar": adlar}, "esleme": esleme, "yalniz_eslesen": yalniz,
                         "kapsam_olur": bool(esleme) and not dz, "kapsam": None})
        if dz:
            satirlar[-1]["duzelt"] = dz
        else:
            # OTEKI TABLONUN KAPSAMI: ayni tablo + ayni eslesme icin sayilan (is ya da «Say»); sayi yoksa nedeni
            kp = next((x for x in sayilan if x.get("tablo") == a["tablo"] and [list(c) for c in x.get("ciftler") or []] == esleme), None)
            if kp is not None:
                if sayi(kp.get("satir")) is not None and sayi(kp.get("bulunan")) is not None:
                    satirlar[-1]["kapsam"] = {"satir": sayi(kp["satir"]), "bulunan": sayi(kp["bulunan"]), "bulunmayan": max(0, sayi(kp["satir"]) - sayi(kp["bulunan"])),
                                              "bos": sayi(kp.get("bos")) or 0}
                    if satirlar[-1]["satir"] is None:
                        satirlar[-1]["satir"] = sayi(kp["satir"])
                else:
                    satirlar[-1]["kapsam"] = {"neden": str(kp.get("neden") or "")}
    for x in satirlar:
        x.pop("ad", None)
    return {"satirlar": satirlar, "yeni": [str(k) for k in (s_.get("yeni_kolonlar") or [])], "ozet_kimlik": [str(k) for k in (s_.get("ozet_kimlik") or [])],
            "tekrar": tekrar, "tekrar_cikan": (sayi(s_.get("tekrar_cikan")) if sayi(s_.get("tekrar_cikan")) is not None else toplam if cikaran == 1 else None) if tekrar else None,
            "toplam_cikan": toplam, "sayim_neden": str(s_.get("sayim_neden") or "")}


def alinan_kolonlar(veri, tablo):
    """URETILEN tabloya BASKA TABLODAN alinan kolonlar (tablo yazilirken kaydedilen adimlardan):
    [{"tablo": gorunen ad, "anahtar": [bu tablodaki eslesme kolonlari], "kolonlar": [alinan kolonlarin buradaki adi]}].
    «Başka tablodan kolon al» adimi oteki tabloda ayni eslesme degeri icin TEK deger ister (farkli deger varsa is durur);
    bu yuzden alinan kolon, ayni eslesme degerini tasiyan BUTUN satirlarda aynidir: satir duzeyinde degil eslesme kolonu
    duzeyinde bilgidir. GIRMEYENLER: tutar duzeltme adimi (yeni kolon satirin tutarindan hesaplanir) ve yedek eslesmesi
    olan adim (bos kalan deger baska kolonlarla doldurulur: kural bozulabilir)."""
    try:
        s_ = next((x for x in tablo_soyu(veri) if x.get("ad") == tablo), None)
    except Exception:           # pylint: disable=broad-except
        s_ = None
    if not s_:
        return []
    adimlar = [a for a in (s_.get("adimlar") or []) if isinstance(a, dict) and a.get("tur") == "ekle" and a.get("tablo")]
    if not adimlar:
        adimlar = [e for e in (s_.get("ekler") or []) if isinstance(e, dict) and e.get("tablo")]
    # (tablo bu isaret kaydedilmeden once yazildiysa yedek eslesme kaynagin SIMDIKI adimlarindan taninir)
    try:
        kt = (veri.get("tablo") or {}).get((s_.get("kaynak") or {}).get("ad")) or {}
        yedekli = set((str(a.get("tablo")), json.dumps([list(c) for c in a.get("anahtar") or []])) for a in hazirlik_adimlari(kt)
                      if a.get("tur") == "ekle" and a.get("yedek"))
    except Exception:           # pylint: disable=broad-except
        yedekli = set()
    cikti = []
    for a in adimlar:
        if a.get("duzelt") or a.get("yedek") or (str(a.get("tablo")), json.dumps([list(c) for c in a.get("anahtar") or []])) in yedekli:
            continue
        anahtar = [str(c[0]) for c in (a.get("anahtar") or []) if isinstance(c, (list, tuple)) and len(c) == 2]
        kolonlar = [str(k) for k in (a.get("kolonlar") or []) if k]
        if not anahtar or not kolonlar:
            continue
        ad = str(a.get("gorunen") or gorunen_ad(a["tablo"]))
        var_ = next((x for x in cikti if x["tablo"] == ad and x["anahtar"] == anahtar), None)
        if var_ is None:
            cikti.append({"tablo": ad, "anahtar": anahtar, "kolonlar": kolonlar})
        else:
            var_["kolonlar"] += [k for k in kolonlar if k not in var_["kolonlar"]]
    return cikti


def soy_alani(veri):
    """Her tablo icin sekmenin altindaki serit: {tablo: {"kaynaklar": [{"ad", "gorunen", "rol": "ana" | "ek", "sayfada"}],
    "uretilenler": [{"ad", "gorunen"}]}} (ikisi de bos olan tablo yazilmaz)."""
    alan_ = {}
    for s_ in tablo_soyu(veri):
        kaynaklar = [dict(s_["kaynak"], rol="ana")] + [{"ad": e["tablo"], "gorunen": e["gorunen"], "rol": "ek", "sayfada": e["sayfada"]} for e in s_["ekler"]]
        alan_.setdefault(s_["ad"], {"kaynaklar": [], "uretilenler": []})["kaynaklar"] = [{"ad": k["ad"], "gorunen": k["gorunen"], "rol": k["rol"], "sayfada": bool(k["sayfada"])} for k in kaynaklar]
        for k in kaynaklar:
            u = alan_.setdefault(k["ad"], {"kaynaklar": [], "uretilenler": []})["uretilenler"]
            if not any(x["ad"] == s_["ad"] for x in u):
                u.append({"ad": s_["ad"], "gorunen": s_["gorunen"]})
    return alan_


def _sade_tabloyu_ekle(durum, klasor, tablo, kayit):
    """Sade veri setini sayfaya tablo olarak ekler (zaten ekliyse kolonlarini yeniler); kaynak tablodan aciklama, sozluk
    metni ve rolleri kopyalar; turetilen kolonlarin aciklamasini kuralindan yazar; kaynak tabloyu kenara alir."""
    ad = kayit["ad"]
    yeni = ad not in (_oku(klasor).get("tablolar") or [])
    ozet_degisken = {}
    if kayit.get("ozet_adim"):          # kimlik basina ozetlenmis sade tablo: uretilen degiskenlerin tanimi koddan
        try:
            from fe_agent import sade_ozet
            ozet_degisken = dict((o["ad"], o["aciklama"]) for o in sade_ozet.degiskenler(_oku(klasor), tablo, kayit["ozet_adim"]))
        except Exception:               # pylint: disable=broad-except
            ozet_degisken = {}          # (kaynak tablo o arada degismis: aciklama yazilamaz, tablo yine eklenir)
    if yeni:
        tablo_ekle(durum, ad)
    else:
        bas = _satir_oku(ad, ONIZLEME_SATIR, onbellek=False)
        kolonlar_, turler_ = [str(c) for c in bas.columns], _tipler(ad, bas)

    def islev(veri):
        kaynak, ts = _tablo(veri, tablo), _tablo(veri, ad)
        if not yeni:                    # yeniden olusturuldu: kolonlar veri setinin simdiki haliyle
            ts["kolonlar"], ts["tur"] = list(kolonlar_), dict(turler_)
            ts.pop("tum_kolonlar", None); ts.pop("kolon_secim", None)
            ts["aciklama"] = dict((k, v) for k, v in (ts.get("aciklama") or {}).items() if k in kolonlar_)
            for r0 in (ts.get("roller") or {}).values():            # artik olmayan kolon rolde kalmaz (or. ozetleme eklendi)
                if isinstance(r0, dict):
                    r0["kolonlar"] = [k for k in (r0.get("kolonlar") or []) if k in kolonlar_]
        var = set(ts.get("kolonlar") or [])
        # (ADIMLAR: ise giden liste varsa ondan (is surerken kaynagin adimlari degismis olabilir); adim basina cikan satir
        #  sayildiysa adimlarin ustune yazilir)
        from fe_agent import adim_sayim
        soy_adim = soy_adim_listesi(kayit["sira"]) if isinstance(kayit.get("sira"), list) else soy_adimlari(kaynak)
        sayim = dict(kayit["adim_sayim"]) if isinstance(kayit.get("adim_sayim"), dict) else None
        if sayim and "kalan" in sayim and not adim_sayim.adimlara_yaz(soy_adim, sayim):
            sayim = {"neden": "sayılan adımlar şemadaki adımlarla eşleşmedi", "sn": sayim.get("sn")}
        ts["sade_kaynak"] = {"tablo": tablo, "zaman": kayit.get("zaman"), "filtre_metin": kayit.get("filtre_metin") or "",
                             "turet": [x["ad"] for x in kayit.get("turet") or []],
                             # (SOY: baska tablolardan alinan kolonlar yazildigi andaki tanimiyla; yazilan satir sayisi)
                             "ekle": soy_ekleri(kayit.get("turet") or []), "satir": kayit.get("satir"), "adimlar": soy_adim,
                             # (tekrar: birebir ayni satirlarin teki kaldi mi; sayim: adim basina sayimin ozeti ya da yapilamama nedeni)
                             "tekrar": bool(kayit.get("tekrar")), "sayim": sayim,
                             # (kaynagin veri setindeki kolonlarindan URETILEN tabloya GECMEYENLER ve kaynagin kolon sayisi)
                             "elenen": [k for k in _tum_kolonlar(kaynak) if k not in set(ts.get("kolonlar") or [])], "kaynak_kolon": len(_tum_kolonlar(kaynak)),
                             "ozet_kimlik": list(kayit.get("ozet_kimlik") or []) if kayit.get("ozet") else []}
        if isinstance(kayit.get("ek_kapsam"), dict):     # (kolon alinan oteki tablolarin bu tablodaki kapsami: isin saydigi)
            ts["sade_kaynak"]["kapsam"] = dict(kayit["ek_kapsam"])
        acik = ts.setdefault("aciklama", {})
        for k, v in (kaynak.get("aciklama") or {}).items():          # ortak kolonlar: kaynagin aciklamasi (ustune yazilmaz)
            if k in var and k not in acik and isinstance(v, dict) and v.get("metin"):
                acik[k] = dict(v)
        for x in kayit.get("turet") or []:                            # turetilen kolon: kuralindan, her olusturmada yenilenir
            if x["ad"] in var:
                acik[x["ad"]] = {"metin": duzenleme.aciklama(x)[:1500], "kaynak": "kural", "onay": False}
        he_ = kayit.get("hedef_ek") if isinstance(kayit.get("hedef_ek"), dict) else None
        if he_ and he_.get("ad") in var:                             # baska tablodan alinan hedef: tanimi koddan; sade tablonun HEDEF rolu
            acik[he_["ad"]] = {"metin": ("«%s» tablosunun «%s» kolonu; %s eşleşmesiyle (left join) eklendi. Eşleşmeyen satırda boştur."
                                         % (gorunen_ad(he_["tablo"]), he_["kolon"], ", ".join("%s = %s" % (a_, b_) for a_, b_ in he_["anahtar"])))[:1500], "kaynak": "kural", "onay": False}
        for ad_, metin_ in ozet_degisken.items():                    # ozetlemenin urettigi degisken: tanimi koddan
            if ad_ in var:
                acik[ad_] = {"metin": str(metin_)[:1500], "kaynak": "kural", "onay": False}
        if yeni:
            sm = dict((k, v) for k, v in (kaynak.get("sozluk_metin") or {}).items() if k in var)
            if sm:
                ts["sozluk_metin"] = sm
            if kaynak.get("sozluk") and not ts.get("sozluk"):
                ts["sozluk"] = kaynak["sozluk"]
            rl = {}
            for kod, _ad in ROLLER:
                r0 = ((kaynak.get("roller") or {}).get(kod) or {})
                kol_ = [k for k in (r0.get("kolonlar") or []) if k in var]
                if kol_ or r0.get("yok"):
                    rl[kod] = {"kolonlar": kol_, "yok": bool(r0.get("yok")) and not kol_}
            if rl and not ts.get("roller"):
                ts["roller"] = rl
            if kaynak.get("tablo_aciklama") and not ts.get("tablo_aciklama"):
                ek = " Bu tablo «%s» tablosunun düzenlenmiş halidir%s%s%s." % (
                    gorunen_ad(tablo), (": " + kayit["filtre_metin"]) if kayit.get("filtre_metin") else "",
                    ("; türetilen kolonlar: " + ", ".join(x["ad"] for x in kayit["turet"])) if kayit.get("turet") else "",
                    ("; her satırı bir %s (kimlik başına özetlendi)" % " + ".join(kayit.get("ozet_kimlik") or [])) if kayit.get("ozet") else "")
                ts["tablo_aciklama"], ts["tablo_onay"] = (str(kaynak["tablo_aciklama"]).rstrip() + ek)[:TABLO_ACIKLAMA_EN_UZUN], False
            kaynak["kenarda"] = True       # kaynak tablo kenara: sonraki adimlar sade tabloyla yurur (geri alinabilir)
            # KOLONU ALINAN TABLOLAR da kenara (zincir boyunca): kolonlari artik sade tablonun icinde. Sayfada «kullanılıyor»
            # kalirlarsa baz tablo «birden çok tablo var» diye OLUSTURULAMAZ. Geri alinabilir («Geri Getir»).
            for diger in kolonu_alinan_tablolar(veri, ad):
                dt = (veri.get("tablo") or {}).get(diger)
                if isinstance(dt, dict) and diger in (veri.get("tablolar") or []) and not dt.get("kenarda"):
                    dt["kenarda"], dt["kenar_yerine"] = True, ad
        if he_ and he_.get("ad") in var:    # baska tablodan alinan kolon sade tablonun HEDEF roludur (kullanici baska kolon secmediyse)
            rl_ = roller(ts)
            if not rl_["hedef"]["kolonlar"]:
                rl_["hedef"] = {"kolonlar": [he_["ad"]], "yok": False}
                ts["roller"] = rl_
    _guncelle(klasor, islev)


# SUREN SADE TABLO / ORNEKLEM ISININ KAYDI (taslakta, tablonun "sade_kosu" / "ornek_kosu" alani): {"kosu", "bas", "ad",
# "arg"}. Is baslamadan ONCE yazilir, is bitince (her sonucta) silinir. Arka uc is surerken yeniden baslarsa (HTML / kod
# kaydedilince olur) bellekteki is durumu silinir ama Dataiku'daki is surer: sayfa acilinca bu kayittan isin SURDUGU
# anlasilir ve ona YENIDEN BAGLANILIR (veri_isi_devam_dene); is o arada bittiyse sonucu dogrudan alinir. arg: is bitince
# tablonun kaydini (sade_veri / ornek_veri) kurmak icin gerekenler (isin baslatildigi andaki ayarlar).
VERI_ISI_ALANI = {"sade": "sade_kosu", "ornek": "ornek_kosu"}


def _veri_kosu_yaz(klasor, tablo, tur, kayit):
    alan_ = VERI_ISI_ALANI[tur]

    def islev(veri):
        t2 = (veri.get("tablo") or {}).get(tablo)
        if t2 is not None:
            if kayit:
                t2[alan_] = kayit
            else:
                t2.pop(alan_, None)
    try:
        _guncelle(klasor, islev)
    except Exception:           # pylint: disable=broad-except
        pass                    # (kayit yazilamadi: yalniz yeniden baglanma olmaz; is etkilenmez)


def _veri_isi_kos(klasor, tablo, tur, ad, girdiler, istek, arg, devam=None):
    """Sade tablo / orneklem Dataiku isini calistirir ve sonucunu doner. devam (suren isin kaydi) verildiyse yeni is
    BASLATMAZ: suren ise yeniden baglanip bitmesini bekler, bittiyse sonucunu alir. Sonucun bu kosuya ait oldugu tabloya
    ozel sonuc dosyasindaki kosu kimliginden dogrulanir."""
    import uuid
    from fe_agent import ornek_spark, spark_is
    try:
        iptal_denetle(klasor, tablo, tur)
        _is_yaz(klasor, tablo, tur, kosuyor=True, cikti=ad)
        if devam:
            kosu = str(devam["kosu"])
            spark_is.devam_bekle("ornek", kosu, klasor, cikti_adi=ad, istek_denetle=False)
            try:
                sonuc = spark_is.sonuc_oku("ornek", ornek_spark.SONUC_DOSYA, kosu, cikti_adi=ad)
            except AdimHatasi:
                raise AdimHatasi("İş sürerken sayfanın arka ucu yeniden başladı; iş Dataiku'da sürmüyor ve sonucu da yazılmamış (durdurulmuş ya da başarısız bitmiş olabilir). Yeniden oluşturun.")
        else:
            kosu = uuid.uuid4().hex
            _veri_kosu_yaz(klasor, tablo, tur, {"kosu": kosu, "bas": time.time(), "ad": ad, "arg": arg})
            kosu = spark_is.calistir("ornek", girdiler, istek, klasor, kosu_id=kosu, cikti_adi=ad)
            sonuc = spark_is.sonuc_oku("ornek", ornek_spark.SONUC_DOSYA, kosu, cikti_adi=ad)
        if sonuc.get("hata"):
            raise AdimHatasi(str(sonuc["hata"]))
        return sonuc
    finally:
        _is_yaz(klasor, tablo, tur, kosuyor=False)
        _veri_kosu_yaz(klasor, tablo, tur, None)


def _sahipsiz_veri_isi(klasor, tablo, ad, beklenen, eldeki_zaman=0.0):
    """Suren is KAYDI YOKKEN `ad` veri setinin sahipsiz kalmis isi: {"kosu", "bas"} | None. Kullanici «Oluştur» deyince
    sorulur: yeni is baslatmak ayni ciktiyi kuran suren isi DURDURURDU. Is ancak BUGUNKU AYARLARLA baslatildiysa
    (beklenen: gonderilecek istek; son yazilan istekle ayni olmali) sahiplenilir:
      1) Dataiku'da bu ciktiyi kuran is HALA SURUYOR: ona baglanilir;
      2) is bitmis, sonucu yazilmis ama okunmamis (en cok SAHIPSIZ_SONUC_SN eski, eldeki veri setinden YENI): sonuc alinir.
    Isin kilidi baska bir calismadaysa ve tazeyse (o calisma isi izliyor) dokunulmaz."""
    try:
        import datetime
        from fe_agent import ornek_spark, spark_is
        istek = spark_is.istek_kaydi("ornek")
        if istek.get("cikti") != ad or not istek.get("kosu_id"):
            return None
        duz = lambda v: json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)
        if any(duz(istek.get(a_)) != duz(v) for a_, v in beklenen.items()):
            return None                 # is BASKA ayarlarla calisti
        kosu = str(istek["kosu_id"])
        kilit = spark_is.kilit_bilgisi("ornek")
        bizim = kilit.get("sahip") == klasor
        if kilit.get("sahip") and not bizim and 0 <= spark_is.kilit_yasi(kilit) < spark_is.sure():
            return None                 # baska bir calisma isi izliyor
        if spark_is.suren_is_var("ornek", cikti_adi=ad):
            ayni = bizim and str(kilit.get("veri_seti") or "").split(", ")[0] == tablo and kilit.get("zaman")
            return {"kosu": kosu, "bas": float(kilit["zaman"]) if ayni else time.time()}    # (kilit yoksa baslangic bilinmez: simdi)
        depo = [a_ for a_, tur_ in spark_is.tanim_al("ornek", cikti_adi=ad)["ciktilar"] if tur_ == "KLASOR"][0]
        sonuc = spark_is.json_oku(spark_is.klasor(depo), ornek_spark.SONUC_DOSYA)
        if not isinstance(sonuc, dict) or sonuc.get("kosu_id") != kosu or sonuc.get("hata"):
            return None
        bitis = datetime.datetime.fromisoformat(str(sonuc.get("_bitis"))).timestamp()
        if not 0 <= time.time() - bitis < SAHIPSIZ_SONUC_SN or bitis <= float(eldeki_zaman or 0):
            return None
        return {"kosu": kosu, "bas": datetime.datetime.fromisoformat(str(sonuc.get("_baslangic"))).timestamp()}
    except Exception:           # pylint: disable=broad-except
        return None


def veri_isi_devam_dene(durum, klasor, tablo, t):
    """Tablonun suren sade tablo / orneklem isi kaydi var ama BU SUREC onu tanimiyorsa (arka uc yeniden basladi) isi
    «calisiyor» diye kaydeder ve arka planda yeniden baglanir. Bekleme sinirindan eski kayit silinir."""
    from fe_agent import spark_is
    for tur, alan_ in VERI_ISI_ALANI.items():
        kosu = t.get(alan_) if isinstance(t.get(alan_), dict) else None
        if not kosu or not kosu.get("kosu") or not kosu.get("ad"):
            continue
        with _KILIT:
            if (klasor, tablo, tur) in _ISLER:      # bu surec isi biliyor (suruyor ya da bitti)
                continue
        bas = float(kosu.get("bas") or 0)
        if not 0 <= time.time() - bas < spark_is.bekleme():
            _veri_kosu_yaz(klasor, tablo, tur, None)
            continue
        with _KILIT:
            if (klasor, tablo, tur) in _ISLER:
                continue
            _ISLER[(klasor, tablo, tur)] = {"durum": "calisiyor", "hata": "", "bas": bas, "bit": None}
        arg = kosu.get("arg") if isinstance(kosu.get("arg"), dict) else {}
        if tur == "sade":
            hedef, argl = _sade_calistir, (durum, klasor, tablo, kosu["ad"], dict(arg.get("istek") or {}), arg.get("imza") or "", dict(kosu))
        else:
            hedef, argl = _ornek_calistir, (klasor, tablo, kosu["ad"], [None] * int(arg.get("dosya") or 0), arg.get("kolonlar"), arg.get("kimlik_istek"),
                                            arg.get("satir_istek"), arg.get("filtre"), arg.get("imza") or "", dict(kosu), arg.get("turet"))
        threading.Thread(target=hedef, args=argl, daemon=True).start()


def _sade_istegi(ad, istek):
    return dict(istek, cikti=ad, yontem="sade")


def _sade_calistir(durum, klasor, tablo, ad, istek, imza, devam=None):
    try:
        he = istek.get("hedef_ek") if isinstance(istek.get("hedef_ek"), dict) else None
        sonuc = _veri_isi_kos(klasor, tablo, "sade", ad, _ek_girdili([tablo] + ([he["tablo"]] if he else []), istek.get("turet")), _sade_istegi(ad, istek), {"istek": istek, "imza": imza}, devam)
        kayit = {"ad": ad, "satir": int(sonuc.get("satir") or 0), "kolon": int(sonuc.get("kolon") or 0), "zaman": time.time(),
                 "filtre": list(istek.get("filtre") or []), "filtre_metin": on_filtre.metin(istek.get("filtre") or []),
                 "turet": list(istek.get("turet") or []), "turet_sayim": sonuc.get("turet_sayim") or {}, "imza": imza,
                 "tekrar": bool(istek.get("tekrar")),
                 # ozet: sade tablo KIMLIK BASINA ozetlendi mi; tekil: yazilan tabloda anahtarin farkli birlesim sayisi (satir
                 # sayisina esitse kimlik basina tek satir); ozet_adim: calisan ozetleme adiminin govdesi (uretilen
                 # degiskenlerin aciklamasi bundan yazilir)
                 "ozet": bool(istek.get("ozet")), "ozet_kimlik": list((istek.get("ozet") or {}).get("kimlik") or []),
                 "tekil": sonuc.get("tekil"), "ozet_adim": (istek.get("ozet") or {}).get("adim"),
                 # hedef_ek: hedef baska tablodan alindiysa tanimi; hedef_sayim: yazilan tabloda hedefin degerleri ([[deger | None, satir]])
                 "hedef_ek": he, "hedef_sayim": sonuc.get("hedef_sayim"),
                 # sira: ise giden sirali adim listesi (yalniz adim basina sayim istendiyse); adim_sayim: isin saydigi
                 # ({"kaynak", "kalan", ("tekrar_cikan"), "sn"} ya da {"neden", "sn"}; fe_agent/adim_sayim.py)
                 "sira": istek.get("sira") if isinstance(istek.get("sira"), list) else None,
                 "adim_sayim": sonuc.get("adim_sayim") if isinstance(sonuc.get("adim_sayim"), dict) else None,
                 # ek_kapsam: kolon alinan oteki tablolarin yazilan tablodaki kapsami (isin saydigi; _kapsam_kaydi)
                 "ek_kapsam": _kapsam_kaydi(sonuc.get("ek_kapsam"))}
        _guncelle(klasor, lambda veri: _tablo(veri, tablo).update(sade_veri=kayit))
        try:
            _sade_tabloyu_ekle(durum, klasor, tablo, kayit)
        except Exception as e:  # pylint: disable=broad-except
            # veri seti yazildi ama sayfaya eklenemedi: neden kayda yazilir (kullanici «Tabloyu Ekle» ile de ekleyebilir)
            _guncelle(klasor, lambda veri: _tablo(veri, tablo)["sade_veri"].update(ekleme_hata=str(e)[:300]))
        _is_yaz(klasor, tablo, "sade", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        _is_yaz(klasor, tablo, "sade", durum="hata", hata=str(e).split("\n\n")[0][:600], bit=time.time())


def sade_olustur(durum, tablo, esli=False):
    """Sade tabloyu (<TABLO>_SADE) arka planda olusturur ve sayfaya tablo olarak ekler."""
    klasor = _klasor(durum)
    veri = _oku(klasor)
    t = _tablo(veri, tablo)
    if sunucu_tablo.sunucu_mu(tablo):
        raise AdimHatasi("Sade tablo yalnız Dataiku veri setleri için oluşturulur.")
    if ozetli_sade(t):
        raise AdimHatasi("Bu tablo kimlik başına özetlenmiş; yeniden düzenlenmez. Değişikliği üretildiği tabloda (%s) yapın." % gorunen_ad(t["sade_kaynak"].get("tablo") or ""))
    filtre, turet = ornek_filtresi(t), sade_turetleri(t)
    kolonlar = list(t.get("kolonlar") or []) if t.get("kolon_secim") else None
    ek = sade_ek_ayarlar(t)
    if not filtre and not turet and not kolonlar and not ek:
        raise AdimHatasi("Önce bir kolon seçimi, yeni kolon, ön filtre ya da özetleme tanımlayın: hiçbiri yokken sade tablo kaynak tablonun kopyası olur.")
    try:
        turet = duzenleme.dogrula(turet, t.get("tur") or {}, _tum_kolonlar(t), ekle_tablolari(veri, tablo))      # (tablo degismis olabilir)
    except ValueError as e:
        raise AdimHatasi(str(e))
    ad, imza = sade_adi(tablo, t), sade_ayar_imzasi(t)
    if t.get("sade_ad"):                # (kullanicinin verdigi ad: var olan baska bir veri setinin uzerine yazilmaz)
        engel = _sade_ad_engeli(veri, tablo, t, ad)
        if engel:
            raise AdimHatasi(engel)
    istek = dict({"filtre": filtre, "turet": turet, "kolonlar": kolonlar}, **ek)
    # OTEKI TABLOLARIN KAPSAMI: kolon alinan tablo varsa is, tabloyu yazdiktan sonra onlarin satirlarindan kacinin yazilan
    # tabloda yer aldigini da sayar (duzenleme.kapsam_say). Yoksa anahtar hic yazilmaz.
    kapsam_ = kapsam_ekleri(turet)
    if kapsam_:
        istek["kapsam"] = kapsam_
    # ADIM BASINA CIKAN SATIR (fe_agent/adim_sayim.py): satir cikaran en az iki islem varsa adimlarin SIRALI listesi de gider
    # (is, tabloyu yazdiktan sonra adim basina sayar). Yoksa anahtar hic yazilmaz (istek eskisiyle ayni kalir).
    from fe_agent import adim_sayim
    sira_ = hazirlik_adimlari(t)
    if adim_sayim.gerekli(sira_, bool(ek.get("tekrar"))) and adim_sayim.uyumlu(sira_, turet, filtre):
        istek["sira"] = sira_
    if ek.get("ozet"):
        # KIMLIK BASINA OZETLEME: ise adimin TARIFI gider, is sorguyu kendisi kurar (yeni kolonlari eklenmis, suzulmus,
        # kolonlari secilmis veri uzerinde calisir). Sorgu metni tasinmaz: istek proje degiskenidir, sorgu cok uzundur.
        # Tablo degismis ve adim artik dogrulanmiyorsa burada (is «calisiyor» diye isaretlenmeden ONCE) reddedilir.
        from fe_agent import sade_ozet
        istek["ozet"] = sade_ozet.is_ayari(veri, tablo, tasima=True)
    if ek.get("hedef_ek"):
        neden = hedef_ek_denetle(veri, tablo, ek["hedef_ek"], adimdan=not hedef_ek(t))
        if neden:
            raise AdimHatasi("Hedef başka tablodan alınamıyor: %s %s" % (neden, "Tanımı düzeltin ya da kaldırın (1.4)." if hedef_ek(t) else "Hedefi alan hazırlık adımını (1.3, 1.5) ya da özetlemenin anahtarını (4.3) düzeltin."))
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "sade")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "sade")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    # kaydi olmayan SUREN / yeni bitmis is (ayni ayarlarla baslatilmis): yeni is baslatilmaz (o isi durdururdu), ona baglanilir
    devam = _sahipsiz_veri_isi(klasor, tablo, ad, _sade_istegi(ad, istek), (t.get("sade_veri") or {}).get("zaman"))
    if devam:
        _is_yaz(klasor, tablo, "sade", bas=devam["bas"])
    if esli:
        _sade_calistir(durum, klasor, tablo, ad, istek, imza, devam)
    else:
        threading.Thread(target=_sade_calistir, args=(durum, klasor, tablo, ad, istek, imza, devam), daemon=True).start()


def _ornek_istegi(tablo, ad, dosyalar, kolonlar, kimlik_istek, satir_istek, filtre, turet=None):
    """Orneklem isine gidecek (girdiler, istek): yonteme gore (rastgele satir / kimlik bazli / rastgele dosyalar). turet:
    yeni kolonlar (yalniz varsa istege yazilir: yeni kolonu olmayan tablonun istegi oncekiyle ayni kalir)."""
    ek = {"turet": list(turet)} if turet else {}
    if satir_istek:
        return [tablo], dict(satir_istek, cikti=ad, yontem="satir", kolonlar=kolonlar, filtre=filtre, **ek)
    if kimlik_istek:
        hedef = kimlik_istek.get("hedef") or {}
        return [tablo] + ([hedef["tablo"]] if hedef.get("tablo") else []), dict(kimlik_istek, cikti=ad, yontem="kimlik", kolonlar=kolonlar, filtre=filtre, **ek)
    return [tablo], dict({"cikti": ad, "dosyalar": dosyalar, "kolonlar": kolonlar, "filtre": filtre}, **ek)


def _ornek_calistir(klasor, tablo, ad, dosyalar, kolonlar=None, kimlik_istek=None, satir_istek=None, filtre=None, imza="", devam=None, turet=None):
    filtre = list(filtre or [])
    try:
        girdiler, istek = _ornek_istegi(tablo, ad, dosyalar, kolonlar, kimlik_istek, satir_istek, filtre, turet)
        arg = {"dosya": len(dosyalar), "kolonlar": kolonlar, "kimlik_istek": kimlik_istek, "satir_istek": satir_istek, "filtre": filtre, "imza": imza,
               "turet": list(turet or [])}
        sonuc = _veri_isi_kos(klasor, tablo, "ornek", ad, _ek_girdili(girdiler, turet), istek, arg, devam)
        kayit = {"ad": ad, "satir": int(sonuc.get("satir") or 0), "kolon": int(sonuc.get("kolon") or 0), "dosya": len(dosyalar), "zaman": time.time(),
                 "yontem": "satir" if satir_istek else "kimlik" if kimlik_istek else "dosya",
                 # filtre: orneklemin kuruldugu on filtre (okunur metniyle); imza: kuruldugu ayarlarin ozeti
                 "filtre": filtre, "filtre_metin": on_filtre.metin(filtre), "imza": imza}
        if satir_istek:
            kayit.update(tablo_satir=int(sonuc.get("tablo_satir") or 0), oran=sonuc.get("oran"))
        if kimlik_istek:        # rapor: sayilarin hepsi iste hesaplandi (kimlik / sinif sayilari, cekirdek / baglam satir, taraflar)
            kayit.update(yontem="kimlik", kimlik=sonuc.get("kimlik") or {}, hedef=dict(sonuc.get("hedef") or {}, tablo=gorunen_ad((kimlik_istek.get("hedef") or {}).get("tablo") or "") if (kimlik_istek.get("hedef") or {}).get("tablo") else ""),
                         taraf=sonuc.get("taraf") or {}, cekirdek_satir=int(sonuc.get("cekirdek_satir") or 0), baglam_satir=int(sonuc.get("baglam_satir") or 0),
                         kimlikli_satir=int(sonuc.get("kimlikli_satir") or 0))
        def yaz(veri):
            t_ = _tablo(veri, tablo)
            t_["ornek_veri"] = kayit
            _ornek_kaydi_ac(veri, tablo, kayit)     # orneklemin kolon ozeti icin gizli kayit (yenisi: eski ozet gecersiz)
        _guncelle(klasor, yaz)
        with _KILIT:
            _DAGILIM.pop(_dagilim_yolu(klasor, ad), None)
            _KIRILIM.pop(_kirilim_yolu(klasor, ad), None)
        _is_yaz(klasor, tablo, "ornek", durum="bitti", bit=time.time())
    except Exception as e:      # pylint: disable=broad-except
        _is_yaz(klasor, tablo, "ornek", durum="hata", hata=str(e).split("\n\n")[0][:600], bit=time.time())


def ornek_olustur(durum, tablo, esli=False):
    """Orneklem veri setini arka planda olusturur. Tablonun «Tekil Kimlik» rolu seciliyse KIMLIK BAZLI (kimligin butun
    satirlari, hedef dengesi, taraflarin butun satirlari; kolon ozeti gerekmez); degilse kolon ozetinin sectigi
    dosyalardan (cok buyuk tabloda secilir)."""
    klasor = _klasor(durum)
    veri = _oku(klasor)
    t = _tablo(veri, tablo)
    if sunucu_tablo.sunucu_mu(tablo):
        raise AdimHatasi("Örneklem veri seti yalnız Dataiku veri setleri için oluşturulur.")
    # STRATEJI ONCE SORULUR: yontem secilmeden is baslamaz (her tabloda dogru yontem ayni degildir)
    st = ornek_stratejisi(t)
    if not st["yontem"]:
        raise AdimHatasi("Önce örneklem stratejisini seçin: %s. Doğru yöntem tablodan tabloya değişir." % ", ".join(y[1].lower() for y in ORNEK_YONTEMLER))
    secilen = [y for y in ornek_yontem_durumu(t, tablo) if y["kod"] == st["yontem"]][0]
    if not secilen["olur"]:
        raise AdimHatasi("«%s» örneklemi bu tabloda kurulamıyor: %s." % (secilen["ad"], secilen["neden"]))
    kimlik_istek, satir_istek, dosyalar = None, None, []
    if st["yontem"] == "kimlik":
        az_hepsi = st["hedef_satir"] == ORNEK_AZ_HEPSI
        if az_hepsi and not ornek_hedefi(veri, tablo):
            raise AdimHatasi("«Az olan sınıfın tamamı» için hedef gerekir: bu tabloda ya da sayfadaki başka bir tabloda (aynı kimlik kolonuyla) «Hedef» kolonunu seçin.")
        if az_hepsi and not st["az_pay"] > 0:
            raise AdimHatasi("«Az olan sınıfın tamamı» seçiliyken hedef dengesi %0 olamaz: öteki sınıftan ne kadar alınacağını yüzde belirler.")
        kimlik_istek = {"kimlik": list(roller(t)["kimlik"]["kolonlar"]), "hedef": ornek_hedefi(veri, tablo), "taraflar": ornek_taraflari(t),
                        "hedef_satir": st["hedef_satir"] or ORNEK_BUYUKLUK_VARSAYILAN, "az_pay": st["az_pay"], "az_hepsi": az_hepsi}
        if st.get("donem_denge"):       # DONEM ICINDE DENGE: hedef dengesi her donemde ayri (kosullar is baslamadan denetlenir)
            dd = ornek_donem_dengesi(veri, tablo)
            if not dd["olur"]:
                raise AdimHatasi("Dönem içinde denge kurulamıyor: %s. Seçeneği kapatın ya da nedeni giderin." % dd["neden"])
            kimlik_istek["donem"] = list(dd["kolonlar"])
    elif st["yontem"] == "satir":
        satir_istek = {"hedef_satir": st["hedef_satir"] or ORNEK_BUYUKLUK_VARSAYILAN}
    else:
        dosyalar = list((t.get("ozet") or {}).get("ornek_dosyalar") or [])
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "ornek")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "ornek")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    ad = ornek_adi(tablo)
    kolonlar = list(t.get("kolonlar") or []) if t.get("kolon_secim") else None     # orneklem veri seti de yalniz calisilan kolonlarla
    filtre, imza = ornek_filtresi(t), ornek_ayar_imzasi(veri, tablo)               # on filtre: evren (her yontemde)
    # kaydi olmayan SUREN / yeni bitmis is (ayni ayarlarla baslatilmis): yeni is baslatilmaz (o isi durdururdu), ona baglanilir
    turet = sade_turetleri(t)           # YENI KOLONLAR: orneklem veri seti de onlari tasir (filtreden once eklenir)
    devam = _sahipsiz_veri_isi(klasor, tablo, ad, _ornek_istegi(tablo, ad, dosyalar, kolonlar, kimlik_istek, satir_istek, list(filtre or []), turet)[1], (t.get("ornek_veri") or {}).get("zaman"))
    if devam:
        _is_yaz(klasor, tablo, "ornek", bas=devam["bas"])
    if esli:
        _ornek_calistir(klasor, tablo, ad, dosyalar, kolonlar, kimlik_istek, satir_istek, filtre, imza, devam, turet)
    else:
        threading.Thread(target=_ornek_calistir, args=(klasor, tablo, ad, dosyalar, kolonlar, kimlik_istek, satir_istek, filtre, imza, devam, turet), daemon=True).start()


def ozet_durdur(durum, tablo):
    """Calisan ozet isini durdurur: o an calisan sorgu / okunan parca bitince is birakilir (onceki ozet durur)."""
    with _KILIT:
        k = _ISLER.get((_klasor(durum), tablo, "ozet"))
        if k and k.get("durum") == "calisiyor":
            k["dur"] = True
            k["asama"] = "durduruluyor"


# ===========================================================================
# KOLON ACIKLAMALARI
# ===========================================================================
def _temiz_metin(metin):
    return re.sub(r"\s+", " ", str(metin or "")).strip()[:ACIKLAMA_EN_UZUN]


def _proje_klasorleri():
    """Projedeki klasorler: [(ad, kimlik)]. Platformun kendi calisma klasoru haric."""
    import dataiku
    from fe_agent.akis_durum import ESKI_HAFIZA_FOLDER, HAFIZA_FOLDER
    cikti = []
    for f in dataiku.api_client().get_default_project().list_managed_folders():
        ad, kimlik = str(f.get("name") or f.get("id") or ""), str(f.get("id") or "")
        if kimlik and not {HAFIZA_FOLDER, ESKI_HAFIZA_FOLDER} & {ad, kimlik}:
            cikti.append((ad, kimlik))
    return cikti


def _klasor_yollari(kimlik):
    import dataiku
    return list(dataiku.Folder(kimlik).list_paths_in_partition() or [])


def _klasor_dosyasi(kimlik, yol):
    import dataiku
    with dataiku.Folder(kimlik).get_download_stream(yol) as akis:
        return akis.read()


def sozluk_dosyalari(tazele=False):
    """Projedeki klasorlerde duran sozluk adayi dosyalar (.xlsx / .csv):
    [{"ad": "dosya:KLASOR/yol", "gorunen": "KLASOR/yol", "klasor", "kimlik", "yol"}]."""
    with _KILIT:
        if (not tazele and _SOZLUK_DOSYA["liste"] is not None
                and time.time() - _SOZLUK_DOSYA["zaman"] <= SOZLUK_DOSYA_OMRU_SN):
            return list(_SOZLUK_DOSYA["liste"])
    liste = []
    try:
        for ad, kimlik in _proje_klasorleri():
            try:
                yollar = _klasor_yollari(kimlik)
            except Exception:   # pylint: disable=broad-except
                continue
            for yol in sorted(yollar):
                if str(yol).lower().endswith(SOZLUK_UZANTILARI):
                    gorunen = "%s/%s" % (ad, str(yol).lstrip("/"))
                    liste.append({"ad": DOSYA_ON_EK + gorunen, "gorunen": gorunen, "klasor": ad, "kimlik": kimlik, "yol": yol})
    except Exception:           # pylint: disable=broad-except
        liste = []
    with _KILIT:
        _SOZLUK_DOSYA.update(zaman=time.time(), liste=liste)
    return list(liste)


def _dosya_bul(metin):
    """Yazilan adi sozluk dosyasina cozer: "dosya:KLASOR/yol", "KLASOR/yol" ya da yalniz dosya adi (uzantili / uzantisiz).
    Bulunamazsa None; birden cok dosya uyuyorsa AdimHatasi."""
    m = str(metin or "").strip()
    if m.startswith(DOSYA_ON_EK):
        m = m[len(DOSYA_ON_EK):]
    m = m.strip("/").casefold()
    if not m:
        return None
    dosyalar = sozluk_dosyalari()
    tam = [d for d in dosyalar if d["gorunen"].casefold() == m]
    if tam:
        return tam[0]
    def kisa(d):
        ad = d["gorunen"].rsplit("/", 1)[-1].casefold()
        return ad, ad.rsplit(".", 1)[0]
    uyan = [d for d in dosyalar if m in kisa(d)]
    if len(uyan) > 1:
        raise AdimHatasi("«%s» adında birden çok dosya var (%s); klasörüyle birlikte seçin."
                         % (metin, ", ".join(d["gorunen"] for d in uyan[:4])))
    return uyan[0] if uyan else None


def sozluk_gorunen(ad):
    """Sozlugun ekranda gorunen adi (dosyada "KLASOR/yol")."""
    ad = str(ad or "")
    return ad[len(DOSYA_ON_EK):] if ad.startswith(DOSYA_ON_EK) else ad


_ACIKLAMA_ADI = re.compile(r"ACIKLAMA|AÇIKLAMA|TANIM|DESC|COMMENT|YORUM", re.I)
_ACIKLAMA_TR = re.compile(r"ACIKLAMA|AÇIKLAMA|TANIM", re.I)
_SAYI_METNI = re.compile(r"[-+]?\d+([.,]\d+)?")
_YER_TUTUCU = {"-", "--", "...", "?", ".", "yok", "n/a", "na", "tbd", "bilinmiyor", "açıklama yok", "aciklama yok", "tanım yok",
               "tanim yok", "none", "null", "nan", "boş", "bos"}


def _duz(metin):
    """Karsilastirma icin: buyuk harf, bosluk / alt cizgi / tire yok."""
    return re.sub(r"[\s_\-]+", "", str(metin or "")).upper()


def _sozluk_metin_sinama(kolon, metin):
    """Sozlukteki metin GERCEKTEN kolon aciklamasi mi? Degilse nedeni (kisa metin); oyleyse "".
    Kodla yapilan sinama: kolon adinin tekrari, yer tutucu, yalniz sayi, cok kisa."""
    m = str(metin or "").strip()
    if not m:
        return ""
    if m.lower() in _YER_TUTUCU:
        return "yer tutucu"
    if _SAYI_METNI.fullmatch(m):
        return "yalnız sayı"
    if _duz(m) == _duz(kolon):
        return "kolon adının tekrarı"
    if len(m) < 4:
        return "çok kısa"
    return ""


def _ad_sutunu(df, hedef):
    """Kolon adlarini tasiyan sutun: degerleri tablonun kolon adlariyla EN COK eslesen (basligi ne olursa olsun)."""
    en_iyi, ad_k = 0, None
    for c in df.columns:
        n = len({str(v).strip().upper() for v in df[c].dropna()} & hedef)
        if n > en_iyi:
            en_iyi, ad_k = n, c
    return ad_k, en_iyi


def _sutun_olculeri(df, ad_k, hedef):
    """Ad sutunu disindaki HER sutun icin, tablonun kolonlariyla eslesen satirlarda KODLA yapilan sinama:
    dolu orani, ortalama uzunluk ve kelime sayisi, tekillik, sayi orani, kolon adini tekrar etme orani.
    Doner: [{"ad", "uygun", "neden": [..], "puan", "ornek": [..], ...}] (aciklama olmaya uygun olanlar isaretli)."""
    adlar = df[ad_k].map(lambda v: "" if v is None or v != v else str(v).strip().upper())
    es = df[adlar.isin(hedef)]
    es_ad = adlar[es.index]
    n = max(1, len(es))
    cikti = []
    for c in df.columns:
        if c == ad_k:
            continue
        metin = es[c].map(lambda v: "" if v is None or v != v else str(v).strip())
        dolu = metin[metin != ""]
        k = max(1, len(dolu))
        o = {"ad": str(c), "dolu": len(dolu) / float(n),
             "uzunluk": float(dolu.str.len().mean()) if len(dolu) else 0.0,
             "kelime": float(dolu.map(lambda m: len(m.split())).mean()) if len(dolu) else 0.0,
             "tekil": dolu.nunique() / float(k),
             "sayisal": float(dolu.map(lambda m: bool(_SAYI_METNI.fullmatch(m))).sum()) / k,
             "ad_tekrar": float((dolu.map(_duz) == es_ad[dolu.index].map(_duz)).sum()) / k,
             "ornek": [m[:120] for m in dolu.head(3)]}
        neden = []
        if o["dolu"] < 0.3:
            neden.append("eşleşen satırların çoğunda boş")
        else:
            if o["sayisal"] >= 0.5:
                neden.append("değerleri sayı")
            if o["ad_tekrar"] >= 0.5:
                neden.append("kolon adının tekrarı")
            if o["uzunluk"] < 8 or o["kelime"] < 1.5:
                neden.append("değerleri çok kısa (kod ya da etiket)")
            if (len(dolu) >= 3 and dolu.nunique() == 1) or (len(dolu) >= 5 and o["tekil"] < 0.2):
                neden.append("aynı değer çoğu satırda tekrar ediyor")
        o["neden"], o["uygun"] = neden, not neden
        o["puan"] = o["dolu"] * min(o["uzunluk"], 120.0) * (0.5 + o["tekil"] / 2.0)
        cikti.append(o)
    return cikti


def _aciklama_sutunu_sec(ad_k, olculer, istenen=None):
    """Aciklama sutunu. Doner: (sutun adi, secen). secen: "kullanıcı" / "kural" / "dil modeli".
      - kullanici bir sutun sectiyse o (sinamadan gecmese de),
      - sinamadan gecen tek sutun varsa o,
      - birden cok varsa DIL MODELI basliklara ve ornek degerlere bakarak secer; secimi kodla dogrulanir
        (yalniz sinamadan gecmis adaylardan biri olabilir). Dil modeli secemezse: basligi aciklama / tanim olan,
        o da yoksa sinama puani en yuksek olan."""
    adlar = [o["ad"] for o in olculer]
    if istenen and istenen in adlar:
        return istenen, "kullanıcı"
    uygun = [o for o in olculer if o["uygun"]]
    if not uygun:
        return None, ""
    if len(uygun) == 1:
        return uygun[0]["ad"], "kural"
    try:
        from fe_agent import llm as llm_mod
        secilen, _hata = llm_mod.sozluk_sutunu_sec(str(ad_k), [{"ad": o["ad"], "ornek": o["ornek"]} for o in uygun])
    except Exception:           # pylint: disable=broad-except
        secilen = None
    if secilen in [o["ad"] for o in uygun]:
        return secilen, "dil modeli"
    # once basligi Turkce aciklama / tanim olan, sonra description / comment olan, sonra sinama puani en yuksek olan
    for desen in (_ACIKLAMA_TR, _ACIKLAMA_ADI):
        adli = [o for o in uygun if desen.search(o["ad"])]
        if adli:
            return max(adli, key=lambda o: o["puan"])["ad"], "kural"
    return max(uygun, key=lambda o: o["puan"])["ad"], "kural"


def _sozluk_oku(sozluk, kolonlar, aciklama_sutunu=None):
    """Sozlugu okur ve sutunlarini cozer. Doner: (kayitli ad, {KOLON: aciklama}, bilgi).
    bilgi: {"sayfa", "ad_sutunu", "aciklama_sutunu", "secen", "adaylar": [sinamadan gecen sutunlar],
            "elenen": [{"ad", "neden"}]}. Okunamazsa / kabul edilemezse AdimHatasi."""
    from fe_agent import xlsx_oku
    if not str(sozluk).startswith(DOSYA_ON_EK) and _dataset_var_mi(sozluk):
        try:
            adaylar = [("", _df_oku(sozluk))]
        except Exception as e:  # pylint: disable=broad-except
            raise AdimHatasi("«%s» sözlüğü okunamadı: %s" % (sozluk, str(e)[:160]))
        kayitli, gorunen = sozluk, sozluk
    else:
        dosya = _dosya_bul(sozluk)
        if dosya is None:
            raise AdimHatasi("«%s» adında bir veri seti ya da proje klasörlerinde bir sözlük dosyası (.xlsx, .csv) bulamadım; "
                             "adını kontrol edin." % sozluk_gorunen(sozluk))
        try:
            adaylar = xlsx_oku.tablolar(dosya["yol"], _klasor_dosyasi(dosya["kimlik"], dosya["yol"]))
        except xlsx_oku.DosyaHatasi as e:
            raise AdimHatasi("«%s» dosyası okunamadı: %s." % (dosya["gorunen"], e))
        except Exception as e:  # pylint: disable=broad-except
            raise AdimHatasi("«%s» dosyası okunamadı: %s" % (dosya["gorunen"], str(e)[:160]))
        kayitli, gorunen = dosya["ad"], dosya["gorunen"]
    hedef = {str(k).strip().upper() for k in kolonlar}
    # birden cok sayfa varsa tablonun kolonlariyla EN COK eslesen sayfa kullanilir
    secilen = None
    for sayfa, df in adaylar:
        if df is None or not len(df.columns) or not len(df):
            continue
        ad_k, eslesen = _ad_sutunu(df, hedef)
        if ad_k is not None and (secilen is None or eslesen > secilen[0]):
            secilen = (eslesen, sayfa, df, ad_k)
    if secilen is None:
        basliklar = ", ".join(str(c) for _s, df in adaylar for c in (df.columns if df is not None else []))[:300] or "yok"
        raise AdimHatasi("Sözlük kabul edilmedi: «%s» içinde bu tablonun kolon adlarını taşıyan bir sütun bulunamadı. "
                         "Kolon adları tablodakilerle aynı yazılmalı. Sözlüğün sütunları: %s." % (gorunen, basliklar))
    _eslesen, sayfa, df, ad_k = secilen
    olculer = _sutun_olculeri(df, ad_k, hedef)
    tanim_k, secen = _aciklama_sutunu_sec(ad_k, olculer, aciklama_sutunu)
    if tanim_k is None:
        raise AdimHatasi("Sözlük kabul edilmedi: «%s» içinde kolon açıklaması taşıyan bir sütun bulunamadı. Sınanan sütunlar: %s."
                         % (gorunen, "; ".join("%s (%s)" % (o["ad"], ", ".join(o["neden"])) for o in olculer[:12]) or "yok"))
    gercek = {str(c): c for c in df.columns}[tanim_k]
    harita = {}
    for ad, tanim in zip(df[ad_k], df[gercek]):
        if ad is None or tanim is None or ad != ad or tanim != tanim:
            continue
        ad, tanim = str(ad).strip().upper(), _temiz_metin(tanim)
        if ad in hedef and tanim:
            harita.setdefault(ad, tanim)
    bilgi = {"sayfa": str(sayfa or ""), "ad_sutunu": str(ad_k), "aciklama_sutunu": tanim_k, "secen": secen,
             "adaylar": [o["ad"] for o in olculer if o["uygun"]],
             "elenen": [{"ad": o["ad"], "neden": ", ".join(o["neden"])} for o in olculer if not o["uygun"]][:30]}
    return kayitli, harita, bilgi


def _elle_ya_da_onayli(a):
    return bool(a) and (bool(a.get("onay")) or a.get("kaynak") == "elle")


def sozluk_sec(durum, tablo, sozluk, aciklama_sutunu=None):
    """Tablonun sozlugu (Dataiku veri seti ya da klasordeki .xlsx / .csv). Sozlukteki metinler AYRI tutulur
    ("sozluk_metin": her zaman gorunur); onaylanmamis ve elle yazilmamis kolonlarin aciklamasi sozlukten dolar
    (sinamadan gecmeyen sozluk metni aciklama yapilmaz). sozluk bos: secim kalkar.
    Doner: sozlukte metni bulunan kolon sayisi."""
    klasor = _klasor(durum)
    sozluk = str(sozluk or "").strip()
    harita, bilgi = {}, None
    if sozluk:
        sozluk, harita, bilgi = _sozluk_oku(sozluk, _tablo(_oku(klasor), tablo)["kolonlar"], aciklama_sutunu)

    def islev(veri):
        t = _tablo(veri, tablo)
        acik = t.setdefault("aciklama", {})
        t["sozluk"], t["sozluk_bilgi"] = sozluk, bilgi
        t["sozluk_metin"] = {k: harita[k.upper()] for k in t["kolonlar"] if k.upper() in harita}
        for k in t["kolonlar"]:
            a, sm = acik.get(k), t["sozluk_metin"].get(k)
            gecerli = bool(sm) and not _sozluk_metin_sinama(k, sm)
            if _elle_ya_da_onayli(a):
                continue
            if a and a.get("kaynak") == "sozluk":
                if gecerli:
                    a["metin"] = sm
                else:
                    acik.pop(k, None)
            elif not a and gecerli:
                acik[k] = {"metin": sm, "kaynak": "sozluk", "onay": False}
        return len(t["sozluk_metin"])
    return _guncelle(klasor, islev)


def aciklama_yaz(durum, tablo, kolon, metin):
    """Elle yazilan aciklama (onaysiz; «Onayla» ile onaylanir). Bos metin: aciklama silinir (sozlukte gecerli bir
    tanim varsa o geri gelir). Onayli aciklama degistirilemez."""
    metin = _temiz_metin(metin)

    def islev(veri):
        t = _tablo(veri, tablo)
        if kolon not in t["kolonlar"]:
            raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (gorunen_ad(tablo), kolon))
        acik = t.setdefault("aciklama", {})
        if (acik.get(kolon) or {}).get("onay"):
            raise AdimHatasi("«%s» açıklaması onaylı; değiştirmek için önce onayı kaldırın." % kolon)
        if metin:
            acik[kolon] = {"metin": metin, "kaynak": "elle", "onay": False}
        else:
            acik.pop(kolon, None)
            sm = (t.get("sozluk_metin") or {}).get(kolon)
            if sm and not _sozluk_metin_sinama(kolon, sm):
                acik[kolon] = {"metin": sm, "kaynak": "sozluk", "onay": False}
    _guncelle(_klasor(durum), islev)


def sozluk_kullan(durum, tablo, kolon):
    """Kolonun aciklamasini sozlukteki metne dondurur (onaysiz)."""
    def islev(veri):
        t = _tablo(veri, tablo)
        sm = (t.get("sozluk_metin") or {}).get(kolon)
        if not sm:
            raise AdimHatasi("«%s» için sözlükte metin yok." % kolon)
        if ((t.get("aciklama") or {}).get(kolon) or {}).get("onay"):
            raise AdimHatasi("«%s» açıklaması onaylı; değiştirmek için önce onayı kaldırın." % kolon)
        t.setdefault("aciklama", {})[kolon] = {"metin": sm, "kaynak": "sozluk", "onay": False}
    _guncelle(_klasor(durum), islev)


def onayla(durum, tablo, kolon=None, onay=True, kolonlar=None):
    """Aciklamayi onaylar / onayini kaldirir. kolon None: aciklamasi olan butun kolonlar; kolonlar (liste) verildiyse YALNIZ
    onlar (ekranda suzulmus listenin toplu onayi). Onayli aciklamaya dil modeli ve sozluk DOKUNMAZ. Toplu onayda aciklama
    niteliginde olmayan metin ATLANIR. Doner: durumu degisen kolon sayisi."""
    onay = bool(onay)
    secili = set(str(k) for k in kolonlar) if isinstance(kolonlar, (list, tuple)) and not kolon else None

    def islev(veri):
        t = _tablo(veri, tablo)
        acik = t.setdefault("aciklama", {})
        if kolon and not (acik.get(kolon) or {}).get("metin"):
            raise AdimHatasi("«%s» için açıklama yok; önce açıklamayı yazın ya da dil modeline yazdırın." % kolon)
        if kolon and onay and _sozluk_metin_sinama(kolon, acik[kolon]["metin"]):
            raise AdimHatasi("«%s» açıklaması onaylanamaz (%s): kolonun ne tuttuğunu anlatan bir açıklama yazın."
                             % (kolon, _sozluk_metin_sinama(kolon, acik[kolon]["metin"])))
        n = 0
        for k in ([kolon] if kolon else [x for x in list(acik) if secili is None or x in secili]):
            a = acik.get(k)
            if onay and a and a.get("metin") and _sozluk_metin_sinama(k, a["metin"]):
                continue                # (toplu onay: aciklama niteliginde olmayan metin ONAYLANMAZ; eksik listesinde kalir)
            if a and a.get("metin") and bool(a.get("onay")) != onay:
                a["onay"] = onay
                n += 1
        return n
    return _guncelle(_klasor(durum), islev)


def not_sil(durum, tablo, kolon):
    """Kolonun dil modeline yazilmis notlarini siler."""
    def islev(veri):
        (_tablo(veri, tablo).get("notlar") or {}).pop(kolon, None)
    _guncelle(_klasor(durum), islev)


def kolonlar(durum, tablo):
    """Bir tablonun kolonlari: [{"ad", "tur", "metin", "kaynak", "onay", "sozluk", "sozluk_uyari", "notlar", "eksik", "eksik_neden", "ozet"}].
    sozluk: sozlukteki metin (aciklama baska olsa da HER ZAMAN doner); sozluk_uyari: o metin kolon aciklamasi
    niteliginde degilse nedeni. tur: veri setinin semasindan; tip: {"basit", "detay"} (ozet_aday.kolon_tipi: yorum
    tablosundaki iki tip sutunu); ozet: kolon ozeti hesaplandiysa."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    turler = t.get("tur") or {}
    if not turler:
        # Tipler kaydedilmeden once eklenmis tablo: tipler simdi bulunur ve taslaga yazilir (bir kez).
        try:
            turler = _tipler(tablo, _satir_oku(tablo, ONIZLEME_SATIR))
        except Exception:       # pylint: disable=broad-except
            turler = {}
        if turler:
            def islev(veri):
                _tablo(veri, tablo)["tur"] = turler
            try:
                _guncelle(klasor, islev)
            except AdimHatasi:
                pass
    cikti = []
    from fe_agent import ozet_aday
    ozet = (_gosterilen_ozet(klasor, tablo, t) or {}).get("kolon") or {}
    # SUNUCU TABLOSUNDA tip ilk 20 satirdan tahmin edilir (sema yok): ilk satirlari bos olan metin kolonu
    # «ondalıklı» gorunurdu. Kolon ozeti varsa tip ORADAN (cok daha fazla satir) duzeltilir.
    sunucu = sunucu_tablo.sunucu_mu(tablo)
    # TIP IPUCLARI: tekil kimlik rolundeki kolon «Kimlik»; son yorumun kisisel veri buldugu metin kolonu «Kişisel Veri»
    try:
        kimlik_ = set(roller(t)["kimlik"]["kolonlar"] or [])
        son_ = (t.get("yorumlar") or [None])[-1]
        kisisel_ = set((son_ or {}).get("kisisel") or [])
    except Exception:           # pylint: disable=broad-except
        kimlik_, kisisel_ = set(), set()
    for k in t["kolonlar"]:
        a = (t.get("aciklama") or {}).get(k) or {}
        o = ozet.get(k)
        tur = turler.get(k, "")
        o_tur = (o or {}).get("kaynak_tur") or (o or {}).get("tur")      # kategorik kolonda asil tip
        if sunucu and o:
            if o_tur in ("metin", "tarih"):
                tur = "tarih (metin)" if o.get("metin_tarih") else o_tur
            elif o_tur == "sayısal" and "tam" in o:
                tur = "tam sayı" if o["tam"] else "ondalıklı"
        sm = (t.get("sozluk_metin") or {}).get(k) or ""
        cikti.append({"ad": k, "tur": tur, "tip": ozet_aday.kolon_tipi(k, o, tur, kimlik=k in kimlik_, kisisel=k in kisisel_), "metin": a.get("metin") or "", "kaynak": a.get("kaynak") or "",
                      "onay": bool(a.get("onay")) and bool(a.get("metin")), "sozluk": sm,
                      "sozluk_uyari": _sozluk_metin_sinama(k, sm), "notlar": list((t.get("notlar") or {}).get(k) or []),
                      # eksik: kolon ACIKLANMIS sayilmiyorsa nedeni ("yok" | "gecersiz" | "onay"; bkz. aciklama_durumu);
                      # eksik_neden: metin aciklama niteliginde degilse kodun buldugu neden
                      "eksik": aciklama_durumu(t, k), "eksik_neden": _sozluk_metin_sinama(k, a.get("metin") or ""),
                      # yorum: dil modelinin veriye bakarak yazdigi kolon yorumu (tablo_yorum); yorum_elle: kullanici duzenledi
                      "yorum": ((t.get("kolon_yorum") or {}).get(k) or {}).get("metin") or "",
                      "yorum_elle": bool(((t.get("kolon_yorum") or {}).get(k) or {}).get("elle")),
                      # (kod: sayi tipinde KOD kolonu; Kolon Özeti'nde «Sayısal» yerine «Kod Kolonları» grubunda gorunur)
                      "ozet": dict(o, kod=True) if ozet_aday.kod_sayi_mu(k, o) else o})
    return cikti


def tanim_haritasi(durum, tablo):
    """{KOLON (buyuk harf): (aciklama, kategori)}: sayfadaki aciklamalar (baz sozluk kurulurken)."""
    try:
        t = (_oku(_klasor(durum)).get("tablo") or {}).get(tablo) or {}
    except Exception:           # pylint: disable=broad-except
        return {}
    return {k.upper(): (v["metin"], "") for k, v in (t.get("aciklama") or {}).items() if v.get("metin")}


def kaynak_sozlukler(durum):
    """{tablo: sozluk}: sayfada secilen sozlukler (bos olanlar yok)."""
    veri = _oku(_klasor(durum))
    return {t: (veri["tablo"].get(t) or {}).get("sozluk") for t in veri.get("tablolar") or []
            if (veri["tablo"].get(t) or {}).get("sozluk")}


def aciklama_sayisi(durum):
    veri = _oku(_klasor(durum))
    return sum(len((veri["tablo"].get(t) or {}).get("aciklama") or {}) for t in veri.get("tablolar") or [])


def tablolar(durum):
    try:
        return list(_oku(_klasor(durum)).get("tablolar") or [])
    except Exception:           # pylint: disable=broad-except
        return []


# ===========================================================================
# ARKA PLAN ISLERI
# ===========================================================================
def _is_yaz(klasor, tablo, tur, **alanlar):
    with _KILIT:
        k = _ISLER.setdefault((klasor, tablo, tur), {})
        if alanlar.get("durum") == "calisiyor":         # yeni is: onceki isin iptal isaretleri kalkar
            k.pop("iptal", None)
            k.pop("kosuyor", None)
        elif k.get("iptal"):
            if alanlar.get("durum") == "hata":          # kullanici IPTAL ETTI: is «hata» ile degil «iptal» ile biter
                alanlar = dict(alanlar, durum="iptal", hata="", asama="")
            elif "durum" not in alanlar:
                alanlar.pop("asama", None)              # («iptal ediliyor» yazisi isin ara asamalariyla ezilmez)
        k.update(alanlar)


# ---------------------------------------------------------------------------
# IPTAL: sayfada SUREN her is kullanicinin «İptal» demesiyle birakilir (is_iptal). Is «iptal» durumuyla biter (hata degil);
# onceki sonuc durur. Dataiku'da calisan Spark isi de durdurulur (kumede bosuna calismasin); dil modeli islerinde cevap
# beklenir ama SONUCU YAZILMAZ. Kolon ozetinin kendi durdurmasi vardir (ozet_durdur): ayni dugme onu cagirir.
# ---------------------------------------------------------------------------
IPTAL_TURLERI = ("ozet", "esleme", "profil", "iliski", "kapsam", "sade", "ornek", "oneri", "yorum", "tema", "denetim")       # (denetim: iskelet / birlestirme adimi; tablo yerine isin anahtari)
_IPTAL_SPARK = {"esleme": "ozet", "profil": "ozet", "iliski": "ozet", "kapsam": "ozet", "yorum": "ozet", "tema": "ozet", "sade": "ornek", "ornek": "ornek"}       # is turu -> Dataiku isinin adi
IPTAL_YOKLAMA_SN = 5.0
IPTAL_YOKLAMA_EN_COK = 24      # (Dataiku isi henuz baslamadiysa: baslayinca durdurulsun diye bu kadar kez yoklanir)


def iptal_mi(klasor, tablo, tur):
    with _KILIT:
        return bool((_ISLER.get((klasor, tablo, tur)) or {}).get("iptal"))


def iptal_denetle(klasor, tablo, tur):
    """Is iptal edildiyse AdimHatasi (isin govdesi adimlar arasinda cagirir; sonuc yazilmadan once de)."""
    if iptal_mi(klasor, tablo, tur):
        raise AdimHatasi("İptal edildi.")


def _sira_al(klasor, tablo, tur):
    """Ozet tarifinin sirasini alir; beklerken iptal edilirse birakir (AdimHatasi)."""
    while not _OZET_SIRA.acquire(timeout=1.0):
        iptal_denetle(klasor, tablo, tur)
    try:
        iptal_denetle(klasor, tablo, tur)
    except AdimHatasi:
        _OZET_SIRA.release()
        raise


def _iptal_spark_durdur(klasor, tablo, tur):
    """Iptal edilen isin Dataiku'daki Spark isini durdurur (is o an baslamamis olabilir: bitene kadar araliklarla yoklanir)."""
    from fe_agent import spark_is
    for _ in range(IPTAL_YOKLAMA_EN_COK):
        with _KILIT:
            k = dict(_ISLER.get((klasor, tablo, tur)) or {})
        if k.get("durum") != "calisiyor" or not k.get("iptal"):
            return
        if k.get("kosuyor"):
            try:
                spark_is.is_durdur(_IPTAL_SPARK[tur], cikti_adi=k.get("cikti") or None)
            except Exception:       # pylint: disable=broad-except
                pass
        time.sleep(IPTAL_YOKLAMA_SN)


def is_iptal(durum, tablo, tur):
    """Tablonun suren isini iptal eder (tur: IPTAL_TURLERI). Suren is yoksa hicbir sey yapmaz."""
    tur = str(tur or "")
    if tur not in IPTAL_TURLERI:
        raise AdimHatasi("İptal edilecek iş geçersiz.")
    if tur == "ozet":
        return ozet_durdur(durum, tablo)
    klasor = _klasor(durum)
    with _KILIT:
        k = _ISLER.get((klasor, tablo, tur))
        if not k or k.get("durum") != "calisiyor" or k.get("iptal"):
            return None
        k["iptal"] = True
        k["asama"] = "iptal ediliyor"
    if tur in _IPTAL_SPARK:
        threading.Thread(target=_iptal_spark_durdur, args=(klasor, tablo, tur), daemon=True).start()
    return None


def _is_durumu(klasor, tablo, tur):
    with _KILIT:
        k = dict(_ISLER.get((klasor, tablo, tur)) or {})
    if not k:
        return None
    bit = k.get("bit") or time.time()
    sonuc = {"durum": k.get("durum") or "", "hata": k.get("hata") or "", "asama": k.get("asama") or "",
             "sure": int(max(0, bit - (k.get("bas") or bit))), "sira": k.get("sira") or 0}
    if tur == "ozet":
        sonuc["ayrinti"] = k.get("ayrinti") or ""       # Spark isi calistirilamadiysa hatanin tamami (is surerken de)
        sonuc["neden"] = k.get("neden") or ""           # hata taninan bir nedense duz Turkce aciklamasi ve cozumu
        # surec: Spark WEBAPP ICINDE calistirilamadi (Dataiku isi acilmadi); kullanici isterse is olarak calistirir
        sonuc["surec"] = bool(k.get("surec"))
    if tur == "tema":
        sonuc["kolon"] = k.get("kolon") or ""
        sonuc["ne"] = k.get("ne") or "cikar"            # (cikar: konular cikariliyor | say: yalniz kapsam yeniden sayiliyor)
    if tur == "iliski":
        sonuc["ne"], sonuc["adet"] = k.get("ne") or "bulgu", int(k.get("adet") or 0)      # (kirilim | bulgu; sayilan bulgu sayisi)
    if tur == "ozet" and sonuc["durum"] == "calisiyor":
        # SIRADA BEKLIYORSA neyi bekledigi: sirayi tutan isin tablosu, asamasi ve ne zamandir calistigi
        with _KILIT:
            c = dict(_OZET_CALISAN)
            onde = dict(_ISLER.get((c.get("klasor"), c.get("tablo"), "ozet")) or {}) if c else {}
        if c and (c.get("klasor"), c.get("tablo")) != (klasor, tablo):
            kayit = c.get("kayit") or {}
            sonuc["onde"] = {"tablo": gorunen_ad(c["tablo"]), "ayni_tablo": hafiza_anahtari(c["tablo"]) == hafiza_anahtari(tablo),
                             "ayni_calisma": c["klasor"] == klasor, "asama": onde.get("asama") or kayit.get("asama") or "",
                             "birakildi": bool(kayit.get("dur")), "sure": int(max(0, time.time() - (c.get("bas") or time.time())))}
    return sonuc


# ===========================================================================
# DIL MODELI: ACIKLAMASI OLMAYAN KOLONLAR
# ===========================================================================
def _profiller(t, tablo, kolonlar):
    """Dil modeline giden kolon profilleri (yalniz istenen kolonlar). TURETILMIS OZET tablonun ILK SATIRLARINDAN
    (tablo bastan sona okunmaz). Kimlik benzeri ve kisisel veri kolonlarinin ornek degerleri gitmez
    (sozluk.profil_cikar). Sayisal kolonun dagilimi KOLON OZETINDEN (min, %1, %5, medyan, ortalama, %95, %99, maks):
    sayilari kod hesaplar, dil modeli yalniz okur. Satirlar okunamazsa yalniz kolon adi."""
    from fe_agent import sozluk as sozluk_mod
    istenen = set(kolonlar)
    try:
        bas = _satir_oku(tablo, ONERI_SATIR)
        profiller = [p for p in sozluk_mod.profil_cikar(bas) if p["ad"] in istenen]
        # dagilim: kayitli kolon ozeti varsa ORADAN (tablonun tamami); yoksa bu okumadan hesaplanir
        ozet = t.get("ozet") or ozet_hesapla(bas)
        for p in profiller:
            p["satir"] = int(len(bas))
            o = (ozet.get("kolon") or {}).get(p["ad"]) or {}
            if o.get("kimlik"):
                p.pop("dagilim", None)      # kimlik benzeri kolon: dagilim olculeri dil modeline gitmez (bir sey soylemez)
            elif p.get("dagilim") and o.get("tur") == "sayısal" and _dagilim_metni(o):
                p["dagilim"] = _dagilim_metni(o)
            if takvim_metni(o):         # tarih niteligindeki kolon: takvim (tablonun tamamindan) dagilimin yerine gider
                p["dagilim"] = "TAKVİM (tablonun tamamından): " + takvim_metni(o)
    except Exception:           # pylint: disable=broad-except
        profiller = []
    if not profiller:
        profiller = [{"ad": k, "tip": "", "null_oran": 0.0, "tekil": "",
                      "not": "ilk satırlar okunamadı; yalnız kolon adı"} for k in kolonlar]
    return profiller


def _baglam(klasor, tablo, tanimlar):
    from fe_agent import llm as llm_mod
    t_ = (_oku(klasor).get("tablo") or {}).get(tablo) or {}
    if t_.get("tablo_surum") != TABLO_SURUM:
        t_ = dict(t_)
        _tablo_gocur(t_)
    baglam = {"veri_seti": gorunen_ad(tablo), "tanimlar": dict(tanimlar),
              "tablo_aciklama": t_.get("tablo_aciklama") or "", "tablo_notlar": list(t_.get("tablo_notlar") or [])}
    try:
        from fe_agent import kisaltma_okuma, tanim_hafiza
        hafiza = tanim_hafiza.tanimlar(klasor)
        kisa, kisa_t = kisaltma_okuma.baglam_kisaltmalari(hafiza)
        ornek = dict(hafiza)
        ornek.update(baglam["tanimlar"])
        baglam.update({"hafiza": hafiza, "kisaltmalar": kisa, "kisaltmalar_tahmini": kisa_t,
                       "tarz": llm_mod.yazim_tarzi(ornek)})
    except Exception:           # pylint: disable=broad-except
        pass
    return baglam


def _profil_zenginlestir(t, profiller, simdiki=False):
    """Profillere sozlukteki tanimi (MEVCUT TANIM; sinamadan gecmediyse ZAYIF isaretiyle), kullanicinin notlarini ve
    (istenirse) su anki aciklamayi ekler."""
    acik = t.get("aciklama") or {}
    # tablonun TAMAMINDAN hukum (kolon ozeti varsa) ve dil modelinin tablo yorumundaki kolon yorumu (varsa)
    hukum = tablo_yorum.ozet_hukumleri(t["ozet"], [p["ad"] for p in profiller]) if tablo_yorum.ozet_var(t) else {}
    on_yorum = t.get("kolon_yorum") or {}
    for p in profiller:
        k = p["ad"]
        if (hukum.get(k) or {}).get("kod") not in (None, "yok"):
            p["hukum"] = hukum[k]["metin"]
        if (on_yorum.get(k) or {}).get("metin"):
            p["on_yorum"] = on_yorum[k]["metin"]
        sm = (t.get("sozluk_metin") or {}).get(k)
        if sm:
            p["mevcut"] = sm
            uyari = _sozluk_metin_sinama(k, sm)
            if uyari:
                p["mevcut_uyari"] = uyari
        notlar = (t.get("notlar") or {}).get(k) or []
        if notlar:
            p["notlar"] = list(notlar)
        a = acik.get(k) or {}
        if a.get("metin") and (simdiki or notlar) and a.get("metin") != sm:
            p["simdiki"] = a["metin"]
    return profiller


def _dm_kaynagi(t, kolon):
    """Dil modelinin yazdiginin etiketi: sozlukte GECERLI bir tanim varsa «Sözlük + dil modeli», yoksa «Dil modeli»."""
    sm = (t.get("sozluk_metin") or {}).get(kolon)
    if sm and not _sozluk_metin_sinama(kolon, sm):
        return "iyilestirme"
    return "dil modeli"


def _dm_metni(aciklamalar, kolon):
    kayit = (aciklamalar or {}).get(kolon)
    return _temiz_metin((kayit or {}).get("aciklama") if isinstance(kayit, dict) else kayit)


def _oneri_hedefleri(t):
    """Toplu yazdirmada dil modelinin yazacagi kolonlar: ONAYLANMAMIS ve ELLE YAZILMAMIS olanlar."""
    acik = t.get("aciklama") or {}
    return [k for k in t["kolonlar"] if not _elle_ya_da_onayli(acik.get(k))]


def _oneri_calistir(klasor, tablo):
    """TOPLU: onaylanmamis ve elle yazilmamis her kolonun aciklamasini dil modeli yazar. Sozlukte tanimi olan kolonda
    o tanimi esas alip duzeltir (sozluk metni AYRI durur, ekranda yan yana gorunur); olmayan kolonda kendi yorumunu
    yazar. Kullanicinin notlari da gider. Onayli ve elle yazilmis aciklamalar ORNEK olarak gider, degismez."""
    _is_yaz(klasor, tablo, "oneri", durum="calisiyor", bas=time.time(), bit=None, hata="", yazilan=0)
    try:
        from fe_agent import llm as llm_mod
        t = _tablo(_oku(klasor), tablo)
        hedef = _oneri_hedefleri(t)
        if not hedef:
            _is_yaz(klasor, tablo, "oneri", durum="bitti", bit=time.time())
            return
        ornek = {k: v["metin"] for k, v in (t.get("aciklama") or {}).items() if k not in set(hedef) and v.get("metin")}
        aciklamalar, hata = llm_mod.sozluk_aciklama_uret(
            _profil_zenginlestir(t, _profiller(t, tablo, hedef)), baglam=_baglam(klasor, tablo, ornek))
        iptal_denetle(klasor, tablo, "oneri")          # (iptal edildi: dil modelinin yazdiklari tabloya islenmez)

        def islev(v2):
            t2 = (v2.get("tablo") or {}).get(tablo)
            if t2 is None:
                return 0
            n = 0
            for kolon in hedef:
                metin = _dm_metni(aciklamalar, kolon)
                # is surerken onaylanan ya da elle yazilan kolonun ustune yazilmaz
                if metin and kolon in t2["kolonlar"] and not _elle_ya_da_onayli((t2.get("aciklama") or {}).get(kolon)):
                    t2.setdefault("aciklama", {})[kolon] = {"metin": metin, "kaynak": _dm_kaynagi(t2, kolon), "onay": False}
                    n += 1
            return n
        yazilan = _guncelle(klasor, islev)
        if hata and not yazilan:
            _is_yaz(klasor, tablo, "oneri", durum="hata", bit=time.time(), hata=str(hata)[:400])
        else:
            _is_yaz(klasor, tablo, "oneri", durum="bitti", bit=time.time(), yazilan=yazilan,
                    hata=("Bazı kolonlar yazılamadı: %s" % str(hata)[:300]) if hata else "")
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        print("01.1 kaynak açıklamaları yazılamadı (%s): %s" % (tablo, traceback.format_exc()[-1500:]), flush=True)
        _is_yaz(klasor, tablo, "oneri", durum="hata", bit=time.time(), hata=str(e)[:400] or e.__class__.__name__)


def oneri_baslat(durum, tablo, esli=False):
    """Onaylanmamis ve elle yazilmamis kolonlarin aciklamasini dil modeline yazdirir (arka planda)."""
    klasor = _klasor(durum)
    t = _tablo(_oku(klasor), tablo)
    ozet_gecerli_iste(t, tablo)
    if not _oneri_hedefleri(t):
        raise AdimHatasi("Dil modelinin yazacağı kolon yok: bütün açıklamalar onaylı ya da elle yazılmış.")
    with _KILIT:
        if (_ISLER.get((klasor, tablo, "oneri")) or {}).get("durum") == "calisiyor":
            return
        _ISLER[(klasor, tablo, "oneri")] = {"durum": "calisiyor", "hata": "", "bas": time.time(), "bit": None}
    if esli:
        _oneri_calistir(klasor, tablo)
    else:
        threading.Thread(target=_oneri_calistir, args=(klasor, tablo), daemon=True).start()


def kolon_yaz(durum, tablo, kolon, not_metni=""):
    """TEK KOLON: dil modeli bu kolonun aciklamasini yeniden yazar (istek icinde; sonucu hemen doner).
    not_metni: kullanicinin bu kolon icin dil modeline soyledigi (ek bilgi / duzeltme). Notlar birikir ve her yeniden
    yazdirmada HEPSI gider; dil modeli icin kesin bilgidir. Su anki aciklama da gider (baslangic noktasi).
    Onayli kolon yeniden yazdirilmaz (once onayi kaldirilir). Doner: yeni aciklama."""
    from fe_agent import llm as llm_mod
    klasor = _klasor(durum)
    not_metni = _temiz_metin(not_metni)[:NOT_EN_UZUN]
    ozet_gecerli_iste(_tablo(_oku(klasor), tablo), tablo)

    def not_ekle(veri):
        t = _tablo(veri, tablo)
        if kolon not in t["kolonlar"]:
            raise AdimHatasi("«%s» tablosunda «%s» kolonu yok." % (gorunen_ad(tablo), kolon))
        if ((t.get("aciklama") or {}).get(kolon) or {}).get("onay"):
            raise AdimHatasi("«%s» açıklaması onaylı; yeniden yazdırmak için önce onayı kaldırın." % kolon)
        if not_metni:
            notlar = t.setdefault("notlar", {}).setdefault(kolon, [])
            if not notlar or notlar[-1] != not_metni:
                notlar.append(not_metni)
            del notlar[:-NOT_EN_COK]
    _guncelle(klasor, not_ekle)
    t = _tablo(_oku(klasor), tablo)
    ornek = {k: v["metin"] for k, v in (t.get("aciklama") or {}).items() if k != kolon and v.get("metin")}
    aciklamalar, hata = llm_mod.sozluk_aciklama_uret(
        _profil_zenginlestir(t, _profiller(t, tablo, [kolon]), simdiki=True), baglam=_baglam(klasor, tablo, ornek))
    metin = _dm_metni(aciklamalar, kolon)
    if not metin:
        raise AdimHatasi("Dil modeli «%s» için açıklama yazamadı%s. Notunuz kaydedildi; yeniden deneyebilirsiniz."
                         % (kolon, (": %s" % str(hata)[:200]) if hata else ""))

    def islev(veri):
        t2 = _tablo(veri, tablo)
        if ((t2.get("aciklama") or {}).get(kolon) or {}).get("onay"):
            raise AdimHatasi("«%s» açıklaması bu sırada onaylandı; değiştirilmedi." % kolon)
        t2.setdefault("aciklama", {})[kolon] = {"metin": metin, "kaynak": _dm_kaynagi(t2, kolon), "onay": False}
    _guncelle(klasor, islev)
    return metin


# ===========================================================================
# SAYFANIN VERISI
# ===========================================================================
def _adim_nedenleri(oz):
    """Ozetin adimlari, ekrana gidecek haliyle:
      - kapsam: her adimin neyi okudugu ("hazirlik" | "hizli" | "tam"); hizli tarama yapilan ozette ekranda sutun olur;
      - hizli tarama yapilan ozette tablonun tamamini okuyan son uc adimin adi bunu soyler (TAM_ADIM_ADLARI);
      - NEDENI YAZILMAMIS atlanan tam tarama adimina nedeni eklenir (bu surumden once hesaplanmis ozet: tam tarama
        istenmedigi icin atlanan adimlarin nedeni kayda yazilmiyordu, ekranda yalniz «Atlandı» gorunuyordu).
    Kayit degismez (eski ozet yeniden hesaplanmadan dogru gorunur)."""
    from fe_agent import ozet_spark
    adimlar = [dict(a) for a in (oz.get("adimlar") or []) if isinstance(a, dict)]
    hizli = any(ozet_spark.ADIM_KAPSAM.get(a.get("kod")) == "hizli" for a in adimlar)
    tam = set(k for k, _ad in ozet_spark.ADIMLAR) - {"satir"}
    for a in adimlar:
        a["kapsam"] = ozet_spark.ADIM_KAPSAM.get(a.get("kod"), "tam")
        if hizli and a.get("kod") in ozet_spark.TAM_ADIM_ADLARI:
            a["ad"] = ozet_spark.TAM_ADIM_ADLARI[a["kod"]]
        if oz.get("tam_tarama") is False and a.get("durum") == "atlandi" and not a.get("not") and a.get("kod") in tam:
            a.update({"not": ozet_spark.TAM_TARAMA_ATLAMA[0], "ipucu": ozet_spark.TAM_TARAMA_ATLAMA[1], "bilerek": True})
    return adimlar


def _ozet_alani(oz, t):
    """Sayfaya giden kolon ozeti kaydi (ozet yoksa None)."""
    if not oz:
        return None
    return {"satir": int(oz.get("satir") or 0), "zaman": oz.get("zaman") or 0,
            "eski": oz.get("surum") != OZET_SURUM,
            # tam: tablonun tamamindan (onceki surumlerin ozeti yalniz ilk satirlardandi)
            "tam": bool(oz.get("tam")) and oz.get("satir_belli", True), "uyari": oz.get("uyari") or "",
            "uyari_ayrinti": oz.get("uyari_ayrinti") or "",
            "uyari_neden": oz.get("uyari_neden") or "",
            "motor": oz.get("motor") or "", "yaklasik": bool(oz.get("yaklasik")),
            # hafizadan: ozet bu calismada hesaplanmadi, tablonun kalici hafizasindan alindi
            "hafizadan": bool(oz.get("hafizadan")),
            # iz: tablo ozet hesaplandiktan sonra degisti mi ({"durum": "ayni" | "degisti" |
            # "bilinmiyor", "farklar", "neden", "zaman", "devralindi", "boyut", "dosya"} | None)
            "iz": t.get("iz_denetim") if isinstance(t.get("iz_denetim"), dict) else None,
            "hesap_zaman": oz.get("hesap_zaman") or oz.get("zaman") or 0,
            # kismi: hesap suruyor, degerler geldikce guncellenir. adimlar: hesabin adimlari ve
            # sureleri ([{"kod", "ad", "durum", "sure", "biten", "toplam"}]); is bitince de kalir
            "kismi": bool(oz.get("kismi")), "adimlar": _adim_nedenleri(oz),
            # haber_sn: is suruyor gorunuyor ama bu kadar saniyedir ilerleme yazmiyor (durmus olabilir)
            "haber_sn": int(oz.get("haber_sn") or 0) if oz.get("kismi") else 0,
            # ornek: ozet (ya da bir bolumu) RASTGELE ORNEKLEMDEN ({"satir", "yontem", "dosya",
            # "toplam_dosya", "tamam", "kolon": su an orneklemden gelen kolon sayisi, "yalniz"})
            "ornek": oz.get("ornek") or None,
            # kaynak: Spark isinin kac yurutucu / cekirdekle calistigi (yavasligin nedeni olabilir)
            "kaynak": oz.get("kaynak") or None,
            "toplam_sure": oz.get("toplam_sure"),
            # tam_tarama False: COK BUYUK tabloda tam tarama yapilmadi / yapilmayacak (olculer orneklemden;
            # kategorik degerler, takvim ve kesin olculer tablonun tamamindan). «Tamamını Tara» ile istenir.
            "tam_tarama": False if oz.get("tam_tarama") is False else None,
            # ON FILTRE: ozet hangi filtreyle hesaplandi (okunur metin; bos: filtresiz); filtre_guncel: tablonun SIMDIKI on
            # filtresiyle ayni mi; filtre_uygulanmadi: filtre vardi ama bu tabloda ozete uygulanamadi (veritabani tablosu)
            "filtre_metin": on_filtre.metin(oz.get("filtre") or []),
            "filtre_guncel": on_filtre.imza(oz.get("filtre") or []) == on_filtre.imza(ornek_filtresi(t)),
            "filtre_uygulanmadi": bool(oz.get("filtre_istenen")) and not oz.get("filtre"),
            # yeni kolonlar ozetten SONRA degistiyse (tanimi degisen / eklenen / silinen) ozet o kolonlar icin eskidir
            "turet_guncel": list(oz.get("turet") or []) == sade_turetleri(t)}


# ===========================================================================
# CALISMA VERISI: sonraki adimlar (baz tablo, metin konulari) tabloyu NEREDEN okur: tablonun tamamindan ("tam") ya da
# orneklem veri setinden ("ornek"). Tablo basina secilir (t["calisma_verisi"]); orneklem ilk kez olusturulunca
# kendiliginden "ornek" olur (kullanici geri alabilir). Orneklem veri seti yoksa hep "tam".
# ORNEKLEMIN GIZLI KAYDI: orneklem veri seti olusturulunca veri["tablo"][<X_ORNEK>] acilir ama veri["tablolar"]
# listesine GIRMEZ (sekmesi olmaz, baz tablo adimlarinda gorunmez). Orneklemin kolon ozeti bu kayit uzerinden, ana
# tabloninkiyle AYNI kodla hesaplanir ve gosterilir (D grubu). Orneklem yeniden olusturulunca kayit SIFIRLANIR (ozeti
# eskimistir).
# ===========================================================================
CALISMA_VERILERI = (("tam", "Tablonun tamamı"), ("ornek", "Örneklem"))


def calisma_verisi(t):         # pylint: disable=unused-argument
    """Sonraki adimlar tabloyu nereden okur: HER ZAMAN tablonun tamamindan ("tam"). Eskiden kullanici «Örneklem»i secebiliyor,
    orneklem ilk kez olusunca da secim kendiliginden orneklem oluyordu; secim ekrandan kaldirildi (baz tablo tablonun
    tamamindan kurulur; buyuk tabloyu kucultmenin yolu SADE tablodur). Orneklem veri seti ayri bir veri seti olarak kalir."""
    return "tam"


def calisma_tablosu(veri, ad):
    """Sonraki adimlarin OKUYACAGI veri seti: calisma verisi orneklemse orneklem veri seti, degilse tablonun kendisi."""
    t = (veri.get("tablo") or {}).get(ad) or {}
    return (t.get("ornek_veri") or {}).get("ad") if calisma_verisi(t) == "ornek" else ad


def calisma_verisi_kaydet(durum, tablo, secim):
    klasor = _klasor(durum)

    def islev(veri):
        t = _tablo(veri, tablo)
        if secim not in [c[0] for c in CALISMA_VERILERI]:
            raise AdimHatasi("Çalışma verisi geçersiz.")
        if secim == "ornek" and not (t.get("ornek_veri") or {}).get("ad"):
            raise AdimHatasi("Önce örneklem veri setini oluşturun (3 · Örneklem).")
        t["calisma_verisi"] = secim
    _guncelle(klasor, islev)


def _ornek_kaydi_ac(veri, tablo, kayit):
    """Orneklem veri setinin gizli kaydini (yeniden) acar. Ayni adla sayfaya EKLENMIS gercek bir tablo varsa dokunulmaz."""
    from fe_agent import ornek_spark
    ad = kayit["ad"]
    if ad in (veri.get("tablolar") or []):
        return
    ana = veri["tablo"][tablo]
    kolonlar, tur = list(ana.get("kolonlar") or []), dict(ana.get("tur") or {})
    ek = [ornek_spark.ROL_KOLONU, ornek_spark.AGIRLIK_KOLONU] if kayit.get("yontem") == "kimlik" else []
    turler = dict((k, tur.get(k, "")) for k in kolonlar)
    turler.update(dict(zip(ek, ("metin", "ondalıklı"))))
    veri["tablo"][ad] = {"kolonlar": kolonlar + ek, "tur": turler, "ornek_kaynak": tablo, "sozluk": "", "aciklama": {},
                         "tablo_aciklama": "", "tablo_onay": False, "tablo_notlar": [], "tablo_surum": TABLO_SURUM}


# ---------------------------------------------------------------------------
# OZET KARSILASTIRMASI (fe_agent/ozet_fark.py): ayni kolonlarin IKI veri setindeki kolon ozeti yan yana, farki olculmus.
#   "kaynak": bu tablo bir SADE tabloysa  kaynak tablo (A) <-> bu tablo (B)      -> filtre / duzenleme neyi degistirdi
#   "ornek" : bu tablonun ORNEKLEMI varsa bu tablo (A) <-> orneklem veri seti (B) -> orneklem tabloyu temsil ediyor mu
# Girdi yalniz HESAPLANMIS ozetlerdir (veri okunmaz); iki ozet de hazir olunca istenir (islem: ozet_karsilastir).
# ---------------------------------------------------------------------------
KARSILASTIRMA_TURLERI = ("kaynak", "ornek")


def _karsilastirma_cifti(veri, tablo, tur):
    """(A adi, B adi) | None."""
    t = (veri.get("tablo") or {}).get(tablo) or {}
    if tur == "kaynak":
        sk = t.get("sade_kaynak") if isinstance(t.get("sade_kaynak"), dict) else {}
        # kimlik basina OZETLENMIS sade tablo kaynagiyla karsilastirilmaz: kaynak satir duzeyinde, bu tablo kimlik duzeyinde
        # (ayni kolonun payi biri satira, oburu kimlige gore olur; fark «temsil etmiyor» anlamina gelmez)
        return (sk.get("tablo"), tablo) if sk.get("tablo") and not sk.get("ozet_kimlik") else None
    if tur == "ornek":
        b = (t.get("ornek_veri") or {}).get("ad")
        tb = (veri.get("tablo") or {}).get(b) if b else None
        return (tablo, b) if isinstance(tb, dict) and tb.get("ornek_kaynak") == tablo else None
    return None


def _karsilastirma_alani(veri, tablo, tur):
    """Sayfaya giden durum: {"tablo", "tur", "a", "b", "hazir", "eksik": [ozeti olmayan veri setleri], "imza"} | None
    (cift yoksa). imza: iki ozetin hesap zamani; degisince ekran karsilastirmayi yeniden ister."""
    cift = _karsilastirma_cifti(veri, tablo, tur)
    if not cift:
        return None
    ozetler = [((veri.get("tablo") or {}).get(ad) or {}).get("ozet") for ad in cift]
    dolu = [isinstance(o, dict) and bool(o.get("kolon")) and not o.get("kismi") for o in ozetler]
    return {"tablo": tablo, "tur": tur, "a": gorunen_ad(cift[0]), "b": gorunen_ad(cift[1]), "hazir": all(dolu),
            "eksik": [gorunen_ad(ad) for ad, var in zip(cift, dolu) if not var],
            "imza": ":".join(str((o or {}).get("zaman") or 0) for o in ozetler)}


def ozet_karsilastir(durum, tablo, tur):
    """Iki veri setinin kolon ozetlerinin karsilastirmasi (ozet_fark.karsilastir) + {"a", "b", "a_tam", "b_tam", "tur", "imza"}.
    a_tam / b_tam: o ozetin butun olculeri veri setinin TAMAMINDAN mi (degilse bir bolumu hizli taramadan: yaklasik)."""
    from fe_agent import ozet_fark
    klasor = _klasor(durum)
    veri = _oku(klasor)
    _tablo(veri, tablo)
    if tur not in KARSILASTIRMA_TURLERI:
        raise AdimHatasi("Bilinmeyen karşılaştırma türü: %s" % tur)
    bilgi = _karsilastirma_alani(veri, tablo, tur)
    if not bilgi:
        raise AdimHatasi("Bu tablo için karşılaştırılacak veri seti yok.")
    if not bilgi["hazir"]:
        raise AdimHatasi("Karşılaştırma için önce şu veri setlerinin kolon özeti hesaplanmalı: %s." % ", ".join(bilgi["eksik"]))
    a, b = _karsilastirma_cifti(veri, tablo, tur)
    ta, tb = veri["tablo"][a], veri["tablo"][b]
    sonuc = ozet_fark.karsilastir(ta["ozet"], tb["ozet"], _dagilim_oku(klasor, a), _dagilim_oku(klasor, b), kolonlar=tb.get("kolonlar"))
    tam = lambda o: bool(o.get("tam")) and not ((o.get("ornek") or {}).get("kolon"))
    sonuc.update(a=bilgi["a"], b=bilgi["b"], a_tam=tam(ta["ozet"]), b_tam=tam(tb["ozet"]), tur=tur, imza=bilgi["imza"])
    return sonuc


def _ornek_ozet_alani(klasor, veri, tablo, t):
    """D grubu: orneklemin gizli kaydinin sayfaya giden ozeti ({"ad", "gorunen", "kolon", "ozet", "ozet_is", ...}) | None."""
    ad = (t.get("ornek_veri") or {}).get("ad")
    to = (veri.get("tablo") or {}).get(ad) if ad else None
    if not isinstance(to, dict) or to.get("ornek_kaynak") != tablo:
        return None
    ozet_devam_dene(klasor, ad, to)
    return {"ad": ad, "gorunen": ad, "yer": "", "kolon": len(to.get("kolonlar") or []), "ornek_mi": True, "ozet_eksik": [],
            "ozet": _ozet_alani(_gosterilen_ozet(klasor, ad, to), to), "ozet_is": _is_durumu(klasor, ad, "ozet"), "ozet_dur": bool(to.get("ozet_dur")),
            "karsilastirma": _karsilastirma_alani(veri, tablo, "ornek")}


def alan(durum):
    """Sayfanin cizdigi her sey (kolon listeleri ve ilk satirlar haric: onlar tablo basina ayri istenir)."""
    from fe_agent import duzen_oneri, sade_ozet
    klasor = _klasor(durum)
    veri = _oku(klasor)
    tablolar_ = []
    # NASIL OLUSTU (uretilen tablonun kartinda): baska tablodan alinan kolonlar tablo tablo, kalan yeni kolonlar ayri
    soy = {}
    try:
        for s_ in tablo_soyu(veri):
            soy[s_["ad"]] = {"ekler": [{"tablo": e_["gorunen"], "kolonlar": list(e_.get("kolonlar") or [])} for e_ in s_["ekler"]],
                             "yeni": list(s_["yeni_kolonlar"]), "nasil": nasil_olustu(s_, veri.get("tablo"))}
    except Exception:           # pylint: disable=broad-except
        soy = {}
    bos_soy = {"ekler": [], "yeni": None, "nasil": None}
    for ad in veri.get("tablolar") or []:
        t = veri["tablo"].get(ad) or {}
        acik = t.get("aciklama") or {}
        sayim = {}
        for v in acik.values():
            sayim[v.get("kaynak")] = sayim.get(v.get("kaynak"), 0) + 1
        yer = ""
        if sunucu_tablo.sunucu_mu(ad):
            try:
                yer = "Sunucu tablosu, bağlantı: %s" % sunucu_tablo.gorunen(ad)[1]
            except AdimHatasi:
                yer = "Sunucu tablosu"
        ozet_devam_dene(klasor, ad, t)              # arka uc yeniden basladiysa suren Spark isine yeniden baglanilir
        veri_isi_devam_dene(durum, klasor, ad, t)   # (sade tablo ve orneklem isleri icin de)
        mod_isi_devam_dene(klasor, ad, t)           # (kimlik ici profil ve eslesme denetimi icin de)
        oz = _gosterilen_ozet(klasor, ad, t)        # hesap suruyorsa o ana kadar gelen degerler
        tablolar_.append({"ad": ad, "gorunen": gorunen_ad(ad), "yer": yer,
                          # roller: donem / segment / tekil kimlik / hedef; ozet_eksik: kolon ozetinden once verilmesi gerekenler
                          # blok_onay: bloklarin kararlari (sayfa bir blok onaylanmadan sonrakini acmaz: blok_onaylari)
                          # hazirlik: sirali hazirlik adimlari (yeni kolonlar ve filtreler; hazirlik_alani)
                          "hazirlik": hazirlik_alani(ad, t, veri),
                          "roller": roller(t), "rol_uyari": rol_uyarilari(t), "blok_onay": blok_onaylari(t), "ozet_eksik": ozet_eksikleri(t), "kolon_secim": kolon_secim(t),
                          # orneklem veri seti: olusturulabilir mi (ozette orneklem dosyalari var), adi, son olusturma, isi
                          # kimlikli: «Tekil Kimlik» rolu secili -> orneklem KIMLIK BAZLI kurulur (taraflar: secili taraf kolonlari;
                          # hedef: hedefin nereden okunacagi | None)
                          # strateji: kullanicinin sectigi yontem ("" = henuz secilmedi: is baslamaz), hedef dengesi ve buyukluk;
                          # yontemler / az_paylar / buyuklukler: secenekler (hepsi buradan; arayuz kendi listesini tutmaz)
                          "ornek_veri": {"olur": not sunucu_tablo.sunucu_mu(ad),
                                         "ad": ornek_adi(ad), "son": t.get("ornek_veri") or None, "is": _is_durumu(klasor, ad, "ornek"),
                                         "strateji": ornek_stratejisi(t), "yontemler": ornek_yontem_durumu(t, ad),
                                         "donem_denge": ornek_donem_dengesi(veri, ad),
                                         "az_paylar": [list(a) for a in ORNEK_AZ_PAYLAR], "buyuklukler": list(ORNEK_BUYUKLUKLER),
                                         # az_hepsi: «az olan sinifin tamami» buyukluk secenegi (yalniz kimlik bazlida)
                                         "az_hepsi": ORNEK_AZ_HEPSI,
                                         # ON FILTRE: kosullar, okunur metni, kullanilabilecek kolonlar (aileleriyle), aile basina
                                         # islemler (hepsi sunucudan); guncel: kayitli orneklem SIMDIKI ayarlarla mi kuruldu
                                         "filtre": ornek_filtresi(t), "filtre_metin": on_filtre.metin(ornek_filtresi(t)),
                                         "filtre_kolonlar": ornek_filtre_kolonlari(t),
                                         "filtre_islemler": dict((a_, [[k_, on_filtre.ISLEM_ADI[k_]] for k_ in l_]) for a_, l_ in on_filtre.AILE_ISLEMLERI.items()),
                                         "filtre_sinir": {"kosul": on_filtre.EN_COK_KOSUL, "deger": on_filtre.EN_COK_DEGER},
                                         "guncel": (not t.get("ornek_veri")) or not (t.get("ornek_veri") or {}).get("imza") or (t.get("ornek_veri") or {}).get("imza") == ornek_ayar_imzasi(veri, ad),
                                         "kimlikli": ornek_stratejisi(t)["yontem"] == "kimlik" and not sunucu_tablo.sunucu_mu(ad),
                                         "taraflar": ornek_taraflari(t), "taraf_en_cok": ORNEK_TARAF_EN_COK,
                                         "hedef": (lambda h: None if not h else {"kolon": h["kolon"], "tablo": gorunen_ad(h["tablo"]) if h.get("tablo") else ""})(ornek_hedefi(veri, ad))},
                          "kolon": len(t.get("kolonlar") or []), "sozluk": t.get("sozluk") or "",
                          "sozluk_gorunen": sozluk_gorunen(t.get("sozluk")), "sozluk_bilgi": t.get("sozluk_bilgi"),
                          "sozluk_kolon": len(t.get("sozluk_metin") or {}),
                          "onayli": len([1 for v in acik.values() if v.get("onay") and v.get("metin")]),
                          "dm_hedef": len(_oneri_hedefleri(t)) if t.get("kolonlar") else 0,
                          "tablo_aciklama": t.get("tablo_aciklama") or "",
                          "tablo_onay": bool(t.get("tablo_onay")) and bool(t.get("tablo_aciklama")),
                          "tablo_notlar": list(t.get("tablo_notlar") or []), "hafizadan": t.get("hafizadan"),
                          "aciklamali": len(acik), "kaynak_sayim": sayim,
                          # ACIKLAMASI EKSIK KOLONLAR (zorunluluk): sayi, adlar, nedenler; «Tanımlar» onayini ve baz tabloyu kapatir
                          "aciklama_eksik": aciklama_eksik_alani(t, veri, ad),
                          "oneri_is": _is_durumu(klasor, ad, "oneri"),
                          # dil modelinin tablo yorumu (01 / 03): isin durumu ve saklanan yorumlar (eskiden yeniye)
                          # yorum_hazir: kolon ozeti var (yorum ancak o zaman istenebilir)
                          "yorum_is": _is_durumu(klasor, ad, "yorum"), "yorumlar": tablo_yorum.alan_kaydi(t, klasor, ad),
                          # KULLANICININ KENDI YORUMLARI (kalici; dil modeline kesin bilgi olarak gider) ve son yorumdaki
                          # duzeltmeler yorumlar[i]["elle"]'dedir (bkz. tablo_yorum.duzenle)
                          "yorum_notlar": tablo_yorum.not_alani(t), "yorum_bekleyen": tablo_yorum.bekleyen(t),
                          # YORUMUN SATIRLARI: kullanicinin secimi (ilk N / rastgele: hedef / rastgele: hedef + donem + segment / tamami)
                          "yorum_satir": yorum_satir_alani(t, ad),
                          # kolonlar arasi bulgularin TABLONUN TAMAMINDA tek basina sayimi: isin durumu ve sayilabilecek bulgu sayisi
                          "iliski_is": _is_durumu(klasor, ad, "iliski"),
                          "iliski_say": {"olur": not sunucu_tablo.sunucu_mu(ad) and not tablo_degisti(t), "eksik": len(iliski_eksikleri(t))},
                          # SEGMENT / HEDEF / DONEM KIRILIMI (tablonun tamami; kod hesaplar, dil modeli okur)
                          "kirilim": kirilim_alani(klasor, t, ad),
                          # SERBEST METIN KOLONLARININ KONULARI (fe_agent/metin_tema.py): {kolon: {"temalar": [{"ad",
                          # "sozcukler", "satir", "kimlik"}], "disi", "anlamsiz", "kaynak", "okunan" ...}}; isin durumu
                          "metin_tema": metin_tema.alan_kaydi(t), "tema_is": _is_durumu(klasor, ad, "tema"),
                          "yorum_hazir": tablo_yorum.ozet_var(t) and not tablo_degisti(t),
                          # son yorumun yeni kolon ozetiyle denetimi: {"zaman", "sonuc", "neden", "yorum_zaman"} | None
                          "yorum_denetim": t.get("yorum_denetim") if isinstance(t.get("yorum_denetim"), dict) else None,
                          "ozet_is": _is_durumu(klasor, ad, "ozet"),
                          # eski: ozet su anki OZET_SURUM ile hesaplanmamis (sayfa bir kez yeniden hesaplatir)
                          # dur: kullanici hesabi durdurdu (sayfa kendiliginden yeniden baslatmaz)
                          "ozet_dur": bool(t.get("ozet_dur")),
                          "ozet": _ozet_alani(oz, t),
                          # CALISMA VERISI: sonraki adimlar bu tabloyu nereden okur ("tam" | "ornek"); secenekler sunucudan
                          "calisma": {"secim": calisma_verisi(t), "secenekler": [list(c) for c in CALISMA_VERILERI],
                                      "ornek_ad": (t.get("ornek_veri") or {}).get("ad") or "", "ornek_satir": (t.get("ornek_veri") or {}).get("satir")},
                          # SADE TABLO: turetilen kolon tanimlari, sinirlar, son olusturulan veri seti (etiket sayimlariyla), isi;
                          # guncel: sade tablo SIMDIKI ayarlarla mi kuruldu; tanim_var: filtre / turetme / kolon secimi var mi;
                          # sade_kaynak: bu tablo bir sade tabloysa kaynagi; kenarda: sonraki adimlara onerilmiyor
                          "sade": {"olur": duzenlenir(ad, t), "ad": sade_adi(ad, t),
                                   # ad_ozel: adi kullanici verdi; ad_varsayilan: vermeseydi yazilacak ad
                                   "ad_ozel": bool(t.get("sade_ad")), "ad_varsayilan": sade_varsayilan_adi(ad),
                                   "turet": sade_turetleri(t), "turet_sinir": {"kolon": duzenleme.EN_COK_TURET, "kural": duzenleme.EN_COK_KURAL},
                                   "diger": duzenleme.DIGER, "son": t.get("sade_veri") or None, "is": _is_durumu(klasor, ad, "sade"),
                                   "tanim_var": bool(ornek_filtresi(t) or sade_turetleri(t) or t.get("kolon_secim") or sade_ek_ayarlar(t)),
                                   # tekrar: birebir ayni satirlarin teki mi kalacak; turet_metin: her turetilen kolonun kodla yazilan tanimi
                                   "ozetleme": sade_ozet.alan(t) if duzenlenir(ad, t) else None,
                                   "tekrar": sade_tekrar(t), "turet_metin": dict((x["ad"], duzenleme.aciklama(x)) for x in sade_turetleri(t)),
                                   "turet_tur": dict((x["ad"], duzenleme.tur_adi(x)) for x in sade_turetleri(t)),
                                   "guncel": (not t.get("sade_veri")) or ((t.get("sade_veri") or {}).get("imza") == sade_ayar_imzasi(t)
                                                                           and (t.get("sade_veri") or {}).get("ad") == sade_adi(ad, t))},
                          "sade_kaynak": ({"tablo": gorunen_ad(t["sade_kaynak"].get("tablo") or ""), "filtre_metin": t["sade_kaynak"].get("filtre_metin") or "",
                                           "turet": list(t["sade_kaynak"].get("turet") or []),
                                           # (NASIL OLUSTU: baska tablodan alinan kolonlar tablo tablo, kalan yeni kolonlar ayri)
                                           "ekler": soy.get(ad, bos_soy)["ekler"], "yeni": soy.get(ad, bos_soy)["yeni"],
                                           # (her kaynak tablo bir satir: ne alindi, nasil suzuldu, kac satir cikti; nasil_olustu)
                                           "nasil": soy.get(ad, bos_soy).get("nasil"),
                                           # (kolon alinan oteki tablolarin kapsami: sayim isinin durumu; kapsam_baslat)
                                           "kapsam_is": _is_durumu(klasor, ad, "kapsam"),
                                           "ozet_kimlik": list(t["sade_kaynak"].get("ozet_kimlik") or [])} if isinstance(t.get("sade_kaynak"), dict) else None),
                          "kenarda": bool(t.get("kenarda")), "kenar_yerine": str(t.get("kenar_yerine") or ""),
                          # KIMLIK ICI PROFIL: tekil kimlik icin sabit / degisen kolonlar ve kimlik basina satir (kimlik_profil.alan)
                          "profil": profil_alani(klasor, ad, t),
                          # HEDEF BASKA TABLODAN (left join; sade tablo yazilirken eklenir): tanim, gecerliligi ve formun secenekleri
                          "hedef_ek": dict(hedef_ek_alani(veri, ad), esleme=hedef_esleme_alani(klasor, veri, ad)),
                          # DIL MODELININ DUZENLEME ONERISI (yalniz sade tablo olusturulabilen tabloda): notlar ve oneriler;
                          # her onerinin «uygulandi» durumu tablonun SIMDIKI ayarlarindan okunur
                          "duzen_oneri": duzen_oneri.alan(t) if duzenlenir(ad, t) else None,
                          # karsilastirma: bu tablo bir sade tabloysa kaynagiyla ozet karsilastirmasinin durumu (yoksa None)
                          "karsilastirma": _karsilastirma_alani(veri, ad, "kaynak"),
                          # ORNEKLEMIN KENDI KOLON OZETI (D grubu): orneklem veri setinin gizli kaydi | None
                          "ornek_ozet": _ornek_ozet_alani(klasor, veri, ad, t)})
    from fe_agent import adim_birlestirme, baz_oneri, iskelet, tam_ozet
    isk = iskelet.alan(klasor, veri)
    bir = adim_birlestirme.alan(klasor, veri)
    if (bir.get("baz") or {}).get("ref"):
        # BAZ TABLOYA GIREN kolonlardan aciklamasi eksik olanlar (kesin engel; «Baz Tabloyu Oluştur» bununla kapanir)
        from fe_agent import baz_tarif
        bir["baz"]["aciklama_eksik"] = baz_tarif.aciklama_eksik_alani(veri)
    try:                                # (SOY seridi: neyden uretildi / bundan ne uretildi; hesaplanamazsa serit cikmaz)
        soy_ = soy_alani(veri)
        for bir_ in tablolar_:
            if bir_["ad"] in soy_:
                bir_["soy"] = soy_[bir_["ad"]]
    except Exception:                   # pylint: disable=broad-except
        pass
    sayfadakiler = set(x["ad"] for x in tablolar_)
    kullanilan_ = [x["ad"] for x in tablolar_ if not x.get("kenarda")]
    for x in tablolar_:                 # SIRADAKI ADIM: tablonun basinda tek cumle + tek dugme (sonraki_adim)
        try:
            x["sonraki"] = sonraki_adim(x, sayfadakiler, [a_ for a_ in kullanilan_ if a_ != x["ad"]], bool(veri.get("adimlar")))
        except Exception:               # pylint: disable=broad-except
            x["sonraki"] = None         # (yalniz yonlendirme satiri: hesaplanamazsa sayfa onsuz acilir)
    return {"tablolar": tablolar_, "kaynak_adi": KAYNAK_ADI, "roller": [list(r) for r in ROLLER], "rol_en_cok": ROL_KOLON_EN_COK, "rol_ipucu": ROL_IPUCU, "secim_modlari": SECIM_MODLARI, "onizleme_satir": ONIZLEME_SATIR,
            "onizleme_secenek": list(ONIZLEME_SECENEK),
            # bu sayfa sakli bir tariften kurulduysa hangisinden ({"id", "ad"})
            "tarif_kaynagi": veri.get("tarif_kaynagi") or None,
            "kategori_tekil": tam_ozet.KATEGORI_TEKIL, "metin_turu": tam_ozet.METIN_TURU, "iskelet": isk, "birlestirme": bir,
            "baz_oneri": baz_oneri.alan(veri),
            "calisan": ((isk["is"] or {}).get("durum") == "calisiyor" or bir["calisan"]
                        or any((t[i] or {}).get("durum") == "calisiyor" for t in tablolar_ for i in ("oneri_is", "ozet_is", "yorum_is", "tema_is", "iliski_is")) or any(((t.get("ornek_veri") or {}).get("is") or {}).get("durum") == "calisiyor" for t in tablolar_)
                        or any(((t.get(i) or {}).get("is") or {}).get("durum") == "calisiyor" for t in tablolar_ for i in ("sade", "profil"))
                        or any((((t.get("hedef_ek") or {}).get("esleme") or {}).get("is") or {}).get("durum") == "calisiyor" for t in tablolar_)
                        or any((((t.get("sade_kaynak") or {}).get("kapsam_is")) or {}).get("durum") == "calisiyor" for t in tablolar_))}


def islem(durum, ad, govde):
    """Sayfadan gelen tek istek. Doner: {"alan", "kolonlar" (istenirse), "onizleme" (ilk satirlar)}."""
    govde = govde or {}
    tablo = str(govde.get("tablo") or "")
    cikti = {}
    if ad == "tablo_ekle":
        # eklenen tablonun ilk satirlari ayni cevapta; ad sunucu tablosunda "sql:..." olarak doner
        cikti["onizleme_tablo"], cikti["onizleme"] = tablo_ekle(durum, tablo)
        # kolon ozeti: baska bir calismada hesaplanmissa hafizadan gelir; HESAP burada baslamaz (tablo cok buyuk
        # olabilir): kullanici ilk satirlarin hemen altindaki «Özeti Hesapla» ile baslatir
        ozet_baslat(durum, cikti["onizleme_tablo"], yalniz_hafiza=True)
    elif ad == "ozet":
        # zorla: «Yeniden Hesapla» (hafizadaki kullanilmaz); yol "is": Spark Dataiku isi olarak (kullanici istedi)
        if govde.get("hafiza"):         # sayfanin kendiliginden istegi: yalniz hafizadaki ozet
            ozet_baslat(durum, tablo, yalniz_hafiza=True)
        else:
            ozet_baslat(durum, tablo, zorla=bool(govde.get("zorla")), yol=str(govde.get("yol") or ""),
                        tam=None if govde.get("tam") is None else bool(govde.get("tam")))
    elif ad == "ornek_olustur":
        ornek_olustur(durum, tablo)
    elif ad == "ornek_strateji_kaydet":
        ornek_strateji_kaydet(durum, tablo, govde.get("strateji"))
    elif ad == "sade_turet_kaydet":
        sade_turet_kaydet(durum, tablo, govde.get("turet"))
    elif ad == "profil":
        profil_baslat(durum, tablo, bolum=bool(govde.get("bolum")))
    elif ad == "sade_tekrar_kaydet":
        sade_tekrar_kaydet(durum, tablo, bool(govde.get("tekrar")))
    elif ad == "sade_olustur":
        sade_olustur(durum, tablo)
    elif ad == "sade_ad_kaydet":
        cikti["sade_ad"] = sade_ad_kaydet(durum, tablo, govde.get("ad"))
    elif ad == "tablo_sirala":
        cikti["sira"] = tablo_sirala(durum, govde.get("sira"))
    elif ad == "kenara_al":
        kenara_al(durum, tablo, bool(govde.get("kenarda")))
    elif ad == "calisma_verisi_kaydet":
        calisma_verisi_kaydet(durum, tablo, str(govde.get("secim") or ""))
    elif ad == "ornek_filtre_kaydet":
        ornek_filtre_kaydet(durum, tablo, govde.get("filtre"))
    elif ad == "ornek_taraf_kaydet":
        ornek_taraf_kaydet(durum, tablo, govde.get("kolonlar"))
    elif ad == "kolon_secim_kaydet":
        kolon_secim_kaydet(durum, tablo, govde.get("mod"), govde.get("kolonlar"))
    elif ad == "hazirlik_kaydet":
        hazirlik_kaydet(durum, tablo, govde.get("adimlar"))
    elif ad == "roller_kaydet":
        roller_kaydet(durum, tablo, govde.get("roller"))
    elif ad == "yon_cevir":
        cikti["yon"] = yon_cevir(durum, tablo, govde.get("sira"))
    elif ad == "blok_onay":
        blok_onay_kaydet(durum, tablo, govde.get("blok"), govde.get("karar"))
        if govde.get("blok") == "genel" and govde.get("karar") == "onay":
            # 3. BLOK ACILDI: tablonun yorumu yoksa dil modelinin yorumu KENDILIGINDEN baslar (tek is; dugmeye basilmaz)
            try:
                tablo_yorum.ilk_yorum(_klasor(durum), tablo)
            except Exception:       # pylint: disable=broad-except
                pass
    elif ad == "ozet_durdur":
        ozet_durdur(durum, tablo)
    elif ad == "is_iptal":
        is_iptal(durum, tablo, govde.get("tur"))
    elif ad == "dagilim":
        cikti["dagilim"] = dagilim(durum, tablo, str(govde.get("kolon") or ""))
    elif ad == "ozet_karsilastir":
        cikti["karsilastirma"] = ozet_karsilastir(durum, tablo, str(govde.get("tur") or ""))
    elif ad in ("iskelet_kaydet", "iskelet_denetle", "iskelet_oner"):
        # BIRLESTIRME 1. bolum (fe_agent/iskelet.py): iskelet, gozlem araligi, hedef
        from fe_agent import iskelet
        if ad == "iskelet_oner":
            cikti["oneri"] = iskelet.oner(durum)
        else:
            if ad == "iskelet_kaydet":
                iskelet.kaydet(durum, govde.get("plan"))
            iskelet.denetim_baslat(durum)
    elif ad in ("adim_kaydet", "adim_sil", "adim_denetle", "adim_onizle", "adim_sql", "adim_ozellikler"):
        # BIRLESTIRME 2. bolum (fe_agent/adim_birlestirme.py): adim adim birlestirme
        from fe_agent import adim_birlestirme
        id_ = str(govde.get("id") or "")
        if ad == "adim_kaydet":
            id_ = adim_birlestirme.kaydet(durum, govde.get("adim"))
            cikti["adim_id"] = id_
            adim_birlestirme.denetim_baslat(durum, id_)            # kaydedilen adim hemen denetlenir (arka planda)
        elif ad == "adim_sil":
            adim_birlestirme.sil(durum, id_)
        elif ad == "adim_denetle":
            adim_birlestirme.denetim_baslat(durum, id_)
        elif ad == "adim_onizle":
            cikti["adim_onizleme"] = adim_birlestirme.onizle(durum, id_)
        elif ad == "adim_ozellikler":
            cikti["adim_ozellikler"] = adim_birlestirme.ozellik_listesi(durum, id_)
        else:
            cikti["adim_sql"] = adim_birlestirme.sql_metni(durum, id_)
    elif ad == "metin_tema_yaz":
        # SERBEST METIN KOLONUNUN KONULARI: kod sozcukleri sayar, dil modeli konulara ayirir, kod kapsami olcer (arka planda)
        metin_tema.baslat(durum, tablo, str(govde.get("kolon") or ""), str(govde.get("not") or ""), yol=str(govde.get("yol") or "dil"))
    elif ad == "metin_tema_haric":
        # KONUNUN HARIC SOZCUGU: secim hemen kaydedilir, kapsam tablonun tamaminda kendiliginden yeniden olculur
        metin_tema.haric_degistir(durum, tablo, str(govde.get("kolon") or ""), str(govde.get("konu") or ""), str(govde.get("sozcuk") or ""), bool(govde.get("haric")))
    elif ad == "metin_tema_say":
        # (yeniden sayim yarim kaldiysa: iptal ya da hata) kapsami yeniden olc
        metin_tema.yeniden_say_baslat(durum, tablo, str(govde.get("kolon") or ""))
    elif ad in ("baz_oneri_yaz", "baz_oneri_ekle", "baz_oneri_sil", "baz_oneri_not_sil"):
        # DIL MODELININ BAZ TABLO ONERISI (fe_agent/baz_oneri.py): dil modeli adimlari onerir, kullanici yazar ve
        # yeniden yazdirir; begenilen adim sayfanin adimlarina eklenir
        from fe_agent import adim_birlestirme, baz_oneri
        if ad == "baz_oneri_yaz":
            baz_oneri.yaz(durum, govde.get("not"))
        elif ad == "baz_oneri_ekle":
            for id_ in baz_oneri.ekle(durum, govde.get("no")):
                adim_birlestirme.denetim_baslat(durum, id_)        # eklenen adim hemen denetlenir (arka planda)
        elif ad == "baz_oneri_sil":
            baz_oneri.sil(durum)
        else:
            baz_oneri.not_sil(durum)
    elif ad == "baz_plan_yaz":
        # BAZ TABLO PLANI (fe_agent/baz_plan.py): butun tablolardan kimlik x donem baz tablosuna giden adimlarin TAMAMI. Plan
        # kodla kurulur; kip "llm" ise dil modeli secimleri degistirir (her secim kodla dogrulanir). Sonuc oneri olarak saklanir;
        # adimlar baz_oneri_ekle ile eklenir.
        from fe_agent import baz_plan
        baz_plan.yaz(durum, govde.get("not"), "llm" if govde.get("kip") == "llm" else "kod")
    elif ad in ("duzen_oneri_yaz", "duzen_oneri_uygula", "duzen_oneri_sil", "duzen_oneri_not_sil"):
        # DIL MODELININ DUZENLEME ONERISI (fe_agent/duzen_oneri.py): dil modeli satir filtresi, kolon cikarma ve yeni kolon
        # onerir (ve neyin yapilmamasi gerektigini soyler); uygulanan oneri tablonun ilgili ayarina yazilir
        from fe_agent import duzen_oneri
        if ad == "duzen_oneri_yaz":
            duzen_oneri.yaz(durum, tablo, govde.get("not"))
        elif ad == "duzen_oneri_uygula":
            duzen_oneri.uygula(durum, tablo, govde.get("no"))
        elif ad == "duzen_oneri_sil":
            duzen_oneri.sil(durum, tablo)
        else:
            duzen_oneri.not_sil(durum, tablo)
    elif ad == "hedef_ek_kaydet":
        hedef_ek_kaydet(durum, tablo, govde.get("hedef_ek"), govde.get("rol") or "hedef")      # (govde["tablo"] bu tablodur; tanim ayri alanda gelir; rol: hangi rolun kolonu)
    elif ad == "hedef_ek_sil":
        hedef_ek_sil(durum, tablo)
    elif ad == "kapsam_say":
        # OTEKI TABLOLARIN KAPSAMI: uretilen tabloya kolon alinan tablolarin satirlarindan kaci bu tabloda yer aldi (Spark isi)
        kapsam_baslat(durum, tablo)
    elif ad == "hedef_esleme":
        # ESLESME DENETIMI: ortak kolonlarin her birlesimi icin oteki tabloda tekil mi, kac satir eslesiyor (Spark isi)
        hedef_esleme_baslat(durum, tablo, govde.get("oteki"), tam=("tam" not in govde) or bool(govde.get("tam")), ek=govde.get("ek"))     # (varsayilan: tablonun TAMAMI)
    elif ad in ("ozetleme_aday", "ozetleme_aday_sec", "ozetleme_aday_kapsam", "ozetleme_aday_sifirla", "ozetleme_aday_uygula", "ozetleme_aday_ozet_izin"):
        # OZETLEMENIN KOD ADAYI (fe_agent/ozet_aday.py): kimlik ici profilden kurallarla kurulan hazir ozetleme adimi (dil modeli
        # yok); kullanici kolonlari tek tek alir / cikarir, begenirse uygular
        from fe_agent import ozet_aday
        if ad == "ozetleme_aday":
            ozet_aday.hesapla(durum, tablo)
        elif ad == "ozetleme_aday_sec":
            ozet_aday.sec(durum, tablo, govde.get("kolon"), bool(govde.get("al")))
        elif ad == "ozetleme_aday_kapsam":
            ozet_aday.kapsam_sec(durum, tablo, govde.get("kapsam"))
        elif ad == "ozetleme_aday_sifirla":
            ozet_aday.sifirla(durum, tablo)
        elif ad == "ozetleme_aday_ozet_izin":     # (kullanici ACIKCA secti: hizli taramadan gelen olculerle de kurulsun / vazgecti)
            ozet_aday.ozet_izin(durum, tablo, bool(govde.get("ver", True)))
        else:
            ozet_aday.uygula(durum, tablo)
    elif ad in ("ozetleme_oner", "ozetleme_uygula", "ozetleme_kaldir", "ozetleme_sil", "ozetleme_not_sil"):
        # KIMLIK BASINA OZETLEME (fe_agent/sade_ozet.py): dil modeli tablonun ozetleme adimini onerir, kod dogrular ve kapsamini
        # denetler; uygulanan ozetleme sade tabloyu kimlik basina tek satira indirir
        from fe_agent import sade_ozet
        if ad == "ozetleme_oner":
            from fe_agent import ozet_aday
            eksik = ozet_aday.dayanak(_tablo(_oku(_klasor(durum)), tablo))       # (kural: tablonun bir bolumunden degisken karari verilmez)
            if eksik:
                raise AdimHatasi("Öneri istenmedi: %s." % ". ".join(d["metin"] for d in eksik))
            sade_ozet.oner(durum, tablo, govde.get("not"))
        elif ad == "ozetleme_uygula":
            sade_ozet.uygula(durum, tablo, govde.get("no"))
        elif ad == "ozetleme_kaldir":
            sade_ozet.kaldir(durum, tablo)
        elif ad == "ozetleme_sil":
            sade_ozet.sil(durum, tablo)
        else:
            sade_ozet.not_sil(durum, tablo)
    elif ad in ("tarif_goster", "tarif_kaydet", "tarif_liste", "tarif_yukle", "tarif_sil"):
        # BAZ TABLO TARIFI (fe_agent/baz_tarif.py): kaynak tablolardan baz tabloya giden yolun kodu; adiyla saklanir
        # ve baska bir calismaya yuklenir
        from fe_agent import baz_tarif
        if ad == "tarif_goster":
            cikti["tarif"] = baz_tarif.goster(durum)
        elif ad == "tarif_kaydet":
            cikti["tarif_id"] = baz_tarif.kaydet(durum, govde.get("ad"))
        elif ad == "tarif_yukle":
            cikti["yuklenen"] = baz_tarif.yukle(durum, str(govde.get("id") or ""))
            for t in cikti["yuklenen"].pop("eklenen"):
                ozet_baslat(durum, t, yalniz_hafiza=True)       # yeni gelen tablolarin kolon ozeti (yalniz hafizadan)
        elif ad == "tarif_sil":
            baz_tarif.sil(str(govde.get("id") or ""))
        cikti["tarifler"] = baz_tarif.liste()
    elif ad == "sunucu_ara":
        # oneri: yazarken gelen istek (tablo listesi hazir degilken sunucu her harfte sorgulanmaz)
        cikti["sunucu"] = sunucu_tablo.ara(govde.get("metin"), haric=tablolar(durum), oneri=bool(govde.get("oneri")))
    elif ad == "katalog_yenile":
        sunucu_tablo.katalog_hazirla(tazele=True)             # «Listeyi Yenile»: sunucudaki tablo listesi de tazelenir
    elif ad == "onizleme":
        cikti["onizleme"] = onizleme(durum, tablo, govde.get("satir"))
        cikti["onizleme_tablo"] = tablo
    elif ad == "tablo_cikar":
        tablo_cikar(durum, tablo)
    elif ad == "sozluk_sec":
        cikti["dolan"] = sozluk_sec(durum, tablo, govde.get("sozluk"), str(govde.get("aciklama_sutunu") or "") or None)
        if cikti["dolan"]:
            # sozluk uygulandi: dil modeli sozlukteki tanimlari esas alip DUZENLENMIS aciklamalari arka planda yazar
            # (sozluk metni ayri durur; ekranda yan yana gorunur). Onayli ve elle yazilmis kolonlara dokunmaz.
            try:
                oneri_baslat(durum, tablo)
            except AdimHatasi:
                pass
    elif ad == "tablo_yaz":
        cikti["yazilan"] = tablo_yaz(durum, tablo, govde.get("not"))
        tablo_yorum.aciklama_degisti(durum, tablo)          # (yorum alinmissa: yeni aciklamayla kendiliginden yenilenir)
    elif ad == "yorumla":
        # DIL MODELINE YORUMLAT: gorulen ilk N satirdan (govde "satir") tablo ve kolon yorumu; arka planda
        if not tablo_yorum.baslat(durum, tablo, govde.get("satir")):
            raise AdimHatasi("Dil modeli bu tabloyu şu anda yorumluyor; bitmesini bekleyin.")
    elif ad == "kolon_yorum_yaz":
        tablo_yorum.kolon_yorum_yaz(durum, tablo, str(govde.get("kolon") or ""), govde.get("metin"))
    elif ad == "yorum_duzenle":
        # DIL MODELININ YORUMUNU DUZENLE: ozet / kolon yorumu / bir bolumun maddesi (geri: dil modelininkine don)
        tablo_yorum.duzenle(durum, tablo, govde.get("zaman"), str(govde.get("alan") or ""), govde.get("anahtar"), govde.get("metin"),
                            geri=bool(govde.get("geri")))
    elif ad == "yorum_not_yaz":
        # KULLANICININ KENDI YORUMU: ekle (no yok) / degistir / sil (bos metin)
        cikti["not_no"] = tablo_yorum.not_yaz(durum, tablo, govde.get("no"), govde.get("metin"))
        # YAZILAN HEMEN ISLENIR: yorum varsa dil modeli yorumu buna gore yeniden yazar (tablo taranmaz)
        cikti["yorum_yenile"] = tablo_yorum.not_degisti(durum, tablo)
    elif ad == "yorum_okut":
        # DIL MODELINE OKUT: kullanicinin yorumlari ve duzeltmeleriyle yorum yeniden yazilir (tablo taranmaz)
        if not tablo_yorum.not_degisti(durum, tablo):
            raise AdimHatasi("Yorum yeniden yazılamadı: Önce «Dil Modeline Yorumlat» ile bir yorum alın.")
    elif ad == "iliski_say":
        # TABLONUN TAMAMINDA SAY: tek bulgu (anahtar) / hepsi / eksikler; kirilim: segment, hedef ve donem kirilimi
        iliski_say_baslat(durum, tablo, anahtar=govde.get("anahtar"), hepsi=bool(govde.get("hepsi")), kirilim=bool(govde.get("kirilim")))
    elif ad == "yorum_satir_sec":
        # YORUMUN SATIRLARI: ilk N / rastgele (hedef oraninda; hedef + donem + segment oraninda) / tablonun tamami
        yorum_satir_sec(durum, tablo, govde.get("yontem"), govde.get("satir"))
        # SECIM HEMEN UYGULANIR: yorum suruyorsa suren is yeni secimi kendisi alir (tablo_yorum._calistir); surmuyorsa yorum
        # yeni secimle simdi baslar (dugmeye basilmaz). Baslatilamiyorsa (or. kolon ozeti eskidi) secim yine kayitlidir.
        try:
            tablo_yorum.baslat(durum, tablo, govde.get("satir"))
        except AdimHatasi:
            pass
    elif ad == "tablo_onayla":
        tablo_onayla(durum, tablo, govde.get("onay", True))
    elif ad == "tablo_not_sil":
        tablo_not_sil(durum, tablo)
    elif ad == "kolon_yaz":
        cikti["yazilan"] = kolon_yaz(durum, tablo, str(govde.get("kolon") or ""), govde.get("not"))
    elif ad == "onayla":
        cikti["degisen"] = onayla(durum, tablo, str(govde.get("kolon") or "") or None, govde.get("onay", True), govde.get("kolonlar"))
    elif ad == "aciklama_ortak_getir":
        cikti["getirilen"] = aciklama_ortak_getir(durum, tablo)
    elif ad == "sozluk_kullan":
        sozluk_kullan(durum, tablo, str(govde.get("kolon") or ""))
    elif ad == "not_sil":
        not_sil(durum, tablo, str(govde.get("kolon") or ""))
    elif ad == "sozluk_dosyalari":
        cikti["dosyalar"] = [{"ad": d["ad"], "gorunen": d["gorunen"]} for d in sozluk_dosyalari(tazele=bool(govde.get("tazele")))]
    elif ad == "aciklama_yaz":
        aciklama_yaz(durum, tablo, str(govde.get("kolon") or ""), govde.get("metin"))
    elif ad == "oneri":
        oneri_baslat(durum, tablo)
    elif ad == "takvim":
        cikti["takvim"] = takvim(durum, tablo, str(govde.get("kolon") or ""))
    elif ad not in ("durum", "kolonlar"):
        raise AdimHatasi("Bilinmeyen işlem.")
    if ad == "durum" and not govde.get("yoklama"):
        try:
            # onceki surumde ELLE yazilmis tablo aciklamalari: dil modeline yazilan not sayilir (bir kez)
            if any((v or {}).get("tablo_surum") != TABLO_SURUM for v in (_oku(_klasor(durum)).get("tablo") or {}).values()):
                _guncelle(_klasor(durum), lambda veri: [_tablo_gocur(v) for v in (veri.get("tablo") or {}).values()])
        except Exception:       # pylint: disable=broad-except
            pass
        try:
            hafiza_esle(_oku(_klasor(durum)))                 # onceki surumde yazilmis aciklamalar da hafizaya alinir
        except Exception:       # pylint: disable=broad-except
            pass
        try:
            sunucu_tablo.katalog_hazirla()                    # sayfa acilinca sunucudaki tablo listesi arka planda okunur
        except Exception:       # pylint: disable=broad-except
            pass
    cikti["alan"] = alan(durum)
    if govde.get("adim_kaynak"):
        # birlestirme adimlarinin kaynak secenekleri ve kolonlari (yalniz istenince: her yoklamada gitmez)
        from fe_agent import adim_birlestirme
        cikti["kaynaklar"] = adim_birlestirme.kaynaklar(_oku(_klasor(durum)))
    if govde.get("kolonlar_tablo"):
        cikti["kolonlar"] = kolonlar(durum, str(govde["kolonlar_tablo"]))
    return cikti
