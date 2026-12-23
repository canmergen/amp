# -*- coding: utf-8 -*-
"""fe_agent/akis_faz01.py - Faz 01 - Calisma Kurulumu: mod, veri, sozluk, tanimlar, bolme."""

import copy
import datetime
import hashlib
import json
import re
import threading
import uuid
from collections import Counter
from concurrent import futures
import numpy as np
import pandas as pd
from fe_agent import niyet_kural
from fe_agent import llm as llm_mod
from fe_agent import birlestirme as birl_mod
from fe_agent import sozluk as sozluk_mod
from fe_agent import sozluk_calisma
from fe_agent import tanim_hafiza
from fe_agent import kisaltma as kisaltma_mod
from fe_agent import kisaltma_okuma
from fe_agent import donem as donem_mod
from fe_agent import donem_tur
from fe_agent import parca as parca_mod
from fe_agent import aciklama_duzen as aciklama_mod
from fe_agent import tip_donusum
from fe_agent import xlsx_yaz
from fe_agent import profil as profil_mod
from fe_agent import profil_kural
from fe_agent import amp as amp_mod
from fe_agent import spark_is
from fe_agent import kaynak_sayfa
from fe_agent import akis_atif
from fe_agent import veri_gecmisi
from fe_agent import kontrol_gecmisi

from fe_agent.akis_metin import (
    ACIK_MODLAR, ADIM_ADI, KARSILAMA, MOD_ADLARI, MOD_KALIP, MOD_SECENEKLERI,
    MODEL_TIPI_GORUNUR, model_tipi,
    MOD_SIRA, KONTROL_SECENEKLERI, KONTROL_SORUSU, KONTROL_ONCEKI_BASLIK,
    KONTROL_SORUSU_ONCEKI, KONTROL_ADIM_ADIM_BASLIK)
from fe_agent.akis_durum import hafiza_goster
from fe_agent.akis_durum import (
    cikarilan_kolonlar, secili_sozlukler, sozluk_gorunen, sozluk_kimligi,
    BAZ_ADI, LINEAGE_ADI, SOZLUK_ADI, SPLIT_KOLON, TEST_KIMLIK_LIMITI,
    AdimHatasi, _ad_haritasi,
    _dataset_var_mi, _df_oku, _liste, _nerede, _ond,
    _plan_adlari_cevir, _sayi, _yaz, bolme_ayarlari, bolme_hazirla,
    test_donem_anahtari,
    AMP_KLASOR, AMP_SOZLUK_ADI, AMP_SOZLUK_KOLONLARI, AMP_VERI_ADI,
    AMP_KART_KOLONLARI, BOLME_BOLUMLERI, bolme_kaydet, bolme_onerisi, bolme_ozeti,
    hazir_bolme_bul, kolon_ozeti_cikar, metin_yaz, modelleme_df,
    onbellek_temizle, sozluk_orijinal_oku, sozluk_oku, yeni_durum, amp_sahibi_yaz,
    donem_degeri, donem_serisi, donem_sirala,
    kucuk_segmentler, kucuk_segment_uyarisi, segment_ozeti,
    dataset_yaz, dosya_yaz, sahip_yaz, modelleme_kaynagi,
    ORNEK_MASKE, _ornek_metni, hazir_bolme_bul_profil,
    BOLME_KALICI_ALANLARI, SET_ADLARI, SPLIT_ETIKET, MIN_SET_SATIR,
    _zamansal_test_donemleri, set_basligi,
)


# Mod degisince KORUNAN anahtarlar: akis konumu, secilen mod ve webapp
# backend'inin oturum alanlari. Digerleri eski moda ait veridir.
_MOD_KORUNAN = ("i", "mod", "_oturum_id", "_tur_no", "_son_cevap", "_gecmis")

# yeni_durum()'da olmayan ama faz fonksiyonlarinin biraktigi gecici izler.
_MOD_GECICI = ("_donemler", "_aciklamasiz", "_dusurulecek", "_soru_gecmis",
               "_onceki_mod", "_mod_onay", "_tanimsiz_oneri",
               "_tanimsiz_oneri_kolonlar", "_dogrulama_karari",
               # Dusurulen donem kolonu ve platformun yazdirdigi tanim
               # kaydi: ikisi de o veri setine ait, mod degisince tablo
               # da degisir.
               "_donem_dusuruldu", "_sozluge_eklenen", "_bolme_mod",
               "_sozluk_esitleme", "_sozluk_esitleme_imza",
               "_hazir_bolme", "_tanim_duzeltmeleri", "_kontrol_kolonlar",
               "_tanim_duzeltmeleri_kaynak", "_kontrol_is", "_kontrol_basladi",
               "_kontrol_hafiza", "_sozluksuz",
               # Sozluk teyidi eski moda ait bir denetim kaydidir; mod
               # degisince veri seti de sozluk de degisir, damga
               # tasinmamali.
               "teyit")


# Aday olmak icin dolu hucrelerin en az bu kadari donem olarak cozulmeli
# (kural profil_kural'da; profil isi ayni esigi kullaniyor).
DONEM_COZULME_ORANI = profil_kural.DONEM_COZULME_ORANI


# Donem adayi hesabinin surumu. Kural degisince eski calismalarin
# profilindeki liste YENIDEN hesaplanir (bkz. _donem_adaylarini_hazirla).
DONEM_ADAY_SURUMU = 4
# Aday cikmadiginda nedeni yazilan kolonlar: ADI donem/tarih olan. Olcu parcasi tasiyan ad
# (genel olcu kisaltmalari: asagidaki kume) hic listelenmez.
_DONEM_AD_PARCALARI = {"DONEM", "DÖNEM", "PERIOD", "PERIYOD", "TARIH", "TARİH",
                       "DATE", "DT", "AY", "YIL", "YEAR", "MONTH", "SNAP",
                       "SNAPSHOT", "YYYYMM", "YYYYMMDD", "REF"}
_OLCU_PARCALARI = {"CNT", "COUNT", "SUM", "AMT", "AVG", "MEAN", "MIN", "MAX",
                   "STD", "RATIO", "ORAN", "ADET", "TUTAR", "SAYI", "NUM",
                   "FLAG", "FLG", "PCT", "DIFF", "CHG", "TOT", "TOTAL"}
_DONEM_AD_KOKLERI = ("DONEM", "DÖNEM", "TARIH", "TARİH", "PERIOD", "PERIYOD", "DATE")
DONEM_NEDEN_EN_FAZLA = 5


def _donem_adli_mi(ad):
    parcalar = {p for p in re.split(r"[^0-9A-Za-zÇĞİÖŞÜçğıöşü]+", str(ad).upper()) if p}
    if parcalar & _OLCU_PARCALARI:
        return False
    # Turkce ekli bicimler de: TARIHI, DONEMI, PERIODU ...
    return bool(parcalar & _DONEM_AD_PARCALARI) or any(
        p.startswith(k) for p in parcalar for k in _DONEM_AD_KOKLERI)


def _donem_neden_maddeleri(nedenler):
    """Aday cikmadiginda, ADI donem olan kolonlarin neden secilemedigi;
    her kolon ayri madde."""
    return ["%s: %s" % (k, v) for k, v in (nedenler or {}).items()
            if _donem_adli_mi(k)][:DONEM_NEDEN_EN_FAZLA]


def _donem_adaylarini_hazirla(durum):
    """Profilde donem adaylari yoksa BIR KEZ hesaplayip yazar; profili doner.

    Liste veri seti secilirken (_temel_profil) cikarilir; profilde eksikse
    ya da surumu farkliysa tablodan hesaplanir. Okuma onbellekten gelir;
    tablo okunamazsa liste bos kalir ve form "aday bulunamadi" der - tum
    kolonlara DUSULMEZ."""
    p = durum.get("profil") or {}
    if (isinstance(p.get("donem_adaylari"), list)
            and p.get("donem_adaylari_surum") == DONEM_ADAY_SURUMU):
        return p
    try:
        prof = _profil(durum)
        p = durum.get("profil") or p
        p["donem_adaylari"] = list(prof.get("donem_adaylari") or [])
        p["donem_nedenler"] = _donem_neden_maddeleri(prof.get("donem_nedenler"))
        p["donem_adaylari_surum"] = DONEM_ADAY_SURUMU
        p.pop("donem_hata", None)
    except Exception as e:
        # OKUMA HATASI KALICI YAZILMAZ (surum isareti konmuyor): Bir sonraki acilista yeniden denenir.
        p["donem_adaylari"] = []
        p["donem_hata"] = str(e)[:200]
    durum["profil"] = p
    return p


# ===========================================================================
# VERI SETI PROFILI (tam tablo, PySpark) - bkz. fe_agent/profil.py
# ===========================================================================
# Birinci fazin tam veriye bakan kararlari (tek deger, hedef / kimlik /
# donem adaylari, tip donusumu, kisisel veri, null orani, tekrarlanan
# satir) webapp'te pandas ile DEGIL, veri seti secildiginde bir kez
# calisan PySpark isinin profilinden okunur. Profil calismanin klasorunde: /<calisma>/profil.json.
def _profil(durum, taze=False):
    """Secili veri setinin profili. Calismada ayni veri seti icin profil
    varsa o okunur; yoksa (ya da taze=True) PySpark isi calistirilir.
    Profil AMP_VERISETI_HAM'DAN cikar (secim aninda alinan birebir kopya);
    eski calismada kopya yoksa kullanicinin tablosundan."""
    veri = amp_mod.amp_ham_kaynagi(durum) or durum.get("veri_seti")
    p = durum.get("profil") or {}
    if not taze and p.get("_profil_veri") == veri and p.get("_profil_kosu"):
        prof = profil_mod.profil_oku(amp_klasor_adi(durum), p["_profil_kosu"])
        if prof:
            return prof
    prof = profil_mod.profil_cikar(veri, amp_klasor_adi(durum),
                                   durum.get("_oturum_id") or "")
    ham = durum.get("amp_ham") or {}
    if ham and veri == amp_mod.amp_ham_kaynagi(durum):
        # Kopyanin yolu boyut olcmez: motor ve boyut secilen tablonunki;
        # profildeki ad kullanicinin sectigi veri seti.
        prof["motor"] = ham.get("motor") or prof.get("motor")
        prof["dosya_boyutu"] = ham.get("dosya_boyutu")
        prof["veri_seti"] = durum.get("veri_seti")
        metin_yaz(profil_mod.profil_yolu(amp_klasor_adi(durum)),
                  json.dumps(prof, ensure_ascii=False, default=str))
    _profil_isaretle(durum, prof, veri)
    return prof


def _secim_kopyasi(durum, df=None):
    """Veri seti SECILDI: kullanicinin tablosunun birebir kopyasi
    (AMP_VERISETI_HAM) alinir. Bundan sonra o tablo okunmaz."""
    onbellek_temizle(durum.get("veri_seti"))
    return amp_mod.amp_ham_yaz(durum, df)


def _profil_isaretle(durum, prof, veri):
    p = durum.get("profil") or {}
    p["_profil_veri"] = veri
    p["_profil_kosu"] = prof.get("kosu_id")
    durum["profil"] = p


def _bellekten_profil(durum, df, veri):
    """Tablo zaten bellekteyse (Mod B/D birlestirme sonucu) profil ayni
    kurallarla oradan cikarilir ve calismaya yazilir."""
    prof = profil_kural.yerel_profil(df, veri)
    prof["kosu_id"] = uuid.uuid4().hex
    yol = profil_mod.profil_yolu(amp_klasor_adi(durum))
    metin_yaz(yol, json.dumps(prof, ensure_ascii=False, default=str))
    profil_mod._ONBELLEK[yol] = (prof["kosu_id"], prof)
    _profil_isaretle(durum, prof, veri)
    return prof


def _profil_kolonlari(durum):
    """{kolon: kolon_profili}; profil okunamazsa bos."""
    try:
        return profil_mod.kolonlar(_profil(durum))
    except Exception:
        return {}


def _kolon_ozeti(prof):
    """kolon_ozeti_cikar'in profil karsiligi: {ad, tip, null_oran, tekil,
    ornek}. Kisisel veri tasiyan kolonun ornegi maskelenir."""
    ozet = []
    for k in prof.get("kolonlar") or []:
        ornek = None
        if k.get("dolu"):
            ornek = ORNEK_MASKE if (k.get("pii_ad") or k.get("pii_deger")) \
                else _ornek_metni(k.get("ornek"))
        ozet.append({"ad": k["ad"], "tip": k["kaynak_tip"],
                     "null_oran": k.get("null_oran"),
                     "tekil": k.get("tekil"), "ornek": ornek})
    return ozet


def _temel_profil(durum, prof):
    """Veri seti secildiginde BIR KEZ hesaplanan temel sayilar - PROFILDEN.

    Sonuclar durum["profil"] icine yazilir; Analiz Merkezi'ndeki VERI
    sekmesi ve modelleme tanimlari formu buradan beslenir."""
    p = durum.get("profil") or {}
    hucre = int(prof["satir"]) * int(prof["kolon"])
    bos = sum(int(k.get("bos") or 0) for k in prof.get("kolonlar") or [])
    p.update({
        "satir": int(prof["satir"]), "kolon": int(prof["kolon"]),
        "kolon_baslangic": int(prof["kolon"]),
        # Toplam null orani: tam tablo, butun hucreler (profilden, kesin).
        "null_oran": round(float(bos) / hucre, 4) if hucre else None,
        "sayisal": int(prof["sayisal"]),
        "tarih": int(prof["tarih"]),
        "duplicate": int(prof["duplicate"]),
        "kolon_ozet": _kolon_ozeti(prof),
        # Profili hangi motorun cikardigi ve veri setinin dosya boyutu
        # (bkz. motor.py); sag paneldeki Veri Seti kartinda gorunur.
        "motor": prof.get("motor"),
        "dosya_boyutu": prof.get("dosya_boyutu"),
    })
    p["hedef_adaylari"] = list(prof.get("hedef_adaylari") or [])
    p["kimlik_adaylari"] = list(prof.get("kimlik_adaylari") or [])
    p["donem_adaylari"] = list(prof.get("donem_adaylari") or [])
    p["donem_nedenler"] = _donem_neden_maddeleri(prof.get("donem_nedenler"))
    p["donem_adaylari_surum"] = DONEM_ADAY_SURUMU
    p.pop("donem_hata", None)
    _kimlik_duplicate(durum, prof, p)
    durum["profil"] = p
    return p


def _kimlik_duplicate(durum, prof, p):
    """Kimlik kolonu belliyse ayrica kimlik bazli tekrar sayisi.

    "Satirin tamami ayni" ile "ayni musteri iki kere" farkli sorunlardir;
    ikincisi panelde ayri satir olarak gosterilir. Tekrar = satir - bos
    dahil tekil deger sayisi (df.duplicated(subset=[kimlik]) ile ayni)."""
    kimlik = (durum.get("meta") or {}).get("id")
    kp = profil_mod.kolonlar(prof).get(kimlik) if kimlik else None
    if kp is not None:
        p["duplicate_kimlik"] = int(kp.get("tekrar") or 0)


def _mod_sifirla(durum):
    """Mod GERCEKTEN degistiginde eski moda ait veri/analiz alanlarini
    sifirlar.

    Bilinmeyen anahtarlar (webapp backend'inin kendi alanlari) AYNEN
    korunur; yalnizca bu akisin urettigi alanlar temizlenir."""
    taze = yeni_durum()
    for anahtar, deger in taze.items():
        if anahtar in _MOD_KORUNAN:
            continue
        durum[anahtar] = deger
    for anahtar in _MOD_GECICI:
        durum.pop(anahtar, None)
    onbellek_temizle()


# MOD DEGISIKLIGINDE ONAY YOK.
# Baska bir mod karti secilince o ana kadarki secimler (veri seti, sozluk,
# analizler) sessizce sifirlanir ve yeni mod yerlesir.
def _mod_yerlestir(durum, yeni_mod):
    durum["mod"] = yeni_mod
    durum["_onceki_mod"] = yeni_mod
    durum["_secenekler"] = []
    durum.pop("_mod_onay", None)


def mod_girdi(durum, mesaj):
    m = MOD_KALIP.search(mesaj or "")
    # Eski oturumlardan kalan onay bekleme alani temizlenir.
    durum.pop("_mod_onay", None)
    eski_mod = durum.get("mod") or durum.get("_onceki_mod")

    if not m:
        # Geri donuldugunde eski secim silinsin; faz agaci sifirlanir.
        # Hangi moddan gelindigi _onceki_mod'da saklanir: kullanici baska
        # bir mod secerse eski moda ait veri temizlenebilsin.
        if durum.get("mod"):
            durum["_onceki_mod"] = durum["mod"]
        durum["mod"] = None
        durum["_secenekler"] = MOD_SECENEKLERI
        # ADIMIN METNI KARSILAMA'DIR: ilk acilista da geri donuste de ayni
        # metin, tek yerden (backend._karsilama_govdesi bu donusu kullanir).
        return False, KARSILAMA

    secim = m.group(2).upper()
    yeni_mod = MOD_SIRA.get(secim, secim)

    if yeni_mod not in ACIK_MODLAR:
        # Kapali baslangic: kartta zaten tiklanamaz; yazarak da secilemez.
        durum["_secenekler"] = MOD_SECENEKLERI
        return False, ("«%s» başlangıcı şu an kapalı. Açık başlangıçlardan "
                       "birini seçin." % MOD_ADLARI.get(yeni_mod, yeni_mod))

    if eski_mod and eski_mod != yeni_mod:
        # Secilen kart uygulanir; onceki modun verisi sifirlanir.
        _mod_sifirla(durum)

    _mod_yerlestir(durum, yeni_mod)
    return True, None

def mod_uygula(durum):
    """Mod secildikten sonra EK METIN YOK; dogrudan sonraki adima gecilir.

    MODELLEME_BAZ ve MODELLEME_SOZLUK her zaman uretilir; uretildikleri
    adimda adlariyla raporlanir."""
    return ""

def mod_plan(durum):
    """Baslangic secimi otomatik adim oldugu icin ayri onay plani yok;
    akis_kayit.ADIMLAR["mod"]["plan"] bir plan fonksiyonu bekledigi icin
    ozeti dondurur. Pratikte cagrilmaz: akis_sohbet._adima_gir() plani
    yalnizca girdi fonksiyonu True dondugunde cagirir; mod_girdi ise bos
    mesajla True donmez (mesajda mod deseni yoksa mod=None yapip False
    doner)."""
    return mod_uygula(durum)

# ===========================================================================
# ADIM 1.2A — HAM TABLOLAR  (Mod A)
# ===========================================================================
# Tablo adi deseni: Turkce harf (\w + re.UNICODE), rakam, alt tire, nokta
# ve tire.
TABLO_ADI_KALIP = re.compile(r"^[\w.\-]+$", re.UNICODE)


# Tek satir, kalin degil; "en az iki tablo" kurali ayni cumlede.
KAYNAK_TABLO_METNI = (
    "Baz veri setini oluşturacak kaynak tabloları seçin (en az iki tablo). "
    "Kolonları aynı olan tablolar (ör. yıllara bölünmüş aynı tablo) alt alta "
    "eklenir; kolonları farklı olanlar için yapay zekâ hangi tablonun iskelet "
    "olacağını ve diğerlerinin hangi anahtarla bağlanacağını önerir.")


KAYNAK_SAYFA_METNI = (
    "Baz veri seti kaynak tablolardan bu adımda kurulur. Tabloları, kolon açıklamalarını ve "
    "tabloların özetini açılan Kaynak Tablolar sayfasında toplarsınız; sayfayı kapatırsanız "
    "eklediğiniz her şey saklanır.")
# Sayfadaki «Baz Tabloyu Oluştur» dugmesinin gonderdigi mesaj.
BAZ_OLUSTUR_KALIP = re.compile(r"^\s*baz\s+tablo(yu)?\s+olu[sş]tur", re.I)


def ham_veri_girdi(durum, mesaj, yeniden_sor=False):
    # «KAYNAK TABLOLAR MEVCUT» (B): bu adimin tamami Kaynak Tablolar SAYFASINDA yapilir
    # (fe_agent/kaynak_sayfa.py). Ayri Kaynak Sozlukleri ve Birlestirme Plani adimlari yoktur; adim,
    # baz tablo sayfada kuruldugunda biter (sayfa durum["kaynak_sayfa_bitti"] yazar). Baz tabloyu kuran
    # bolumler sayfaya eklenene kadar adim TAMAMLANMAZ: eski birlestirme yoluna gecilmez.
    if durum.get("mod") != "D":
        sayfa = {"tip": "kaynak_sayfa", "baslik": "Kaynak Tablolar", "etiket": "Kaynak Tablo Ara",
                 "secili": list(durum.get("ham_tablolar") or [])}
        if BAZ_OLUSTUR_KALIP.match(mesaj or ""):
            # Sayfadaki «Baz Tabloyu Oluştur»: tarif kurulabiliyorsa adim onaylanir; baz tabloyu ham_veri_uygula
            # kurar ve yazar. Kurulamiyorsa nedeni soylenir, sayfa acik kalir.
            from fe_agent import baz_tarif
            try:
                sayfa_verisi = kaynak_sayfa._oku(kaynak_sayfa._klasor(durum))
                tarif = baz_tarif.kur(sayfa_verisi)
                # KOLON ACIKLAMASI ZORUNLUDUR: baz tabloya giren bir kolonun aciklamasi eksikse adim ONAYLANMAZ (sayfa acik
                # kalir, hangi tablo / kolon oldugu yazar); ayni denetim baz_tarif.olustur'da da vardir.
                engel = baz_tarif.aciklama_engeli(baz_tarif.aciklama_denetimi(sayfa_verisi, tarif))
                if engel:
                    raise AdimHatasi(engel)
            except AdimHatasi as e:
                durum["_secim_alani"] = sayfa
                return False, "%s\n\n%s" % (e, KAYNAK_SAYFA_METNI)
            durum["ham_tablolar"] = [t["ad"] for t in tarif["tablolar"]]
            durum["kaynak_sayfa_bitti"] = True
            durum["_secim_alani"] = None
            return True, None
        if durum.get("kaynak_sayfa_bitti") and not yeniden_sor:
            durum["_secim_alani"] = None
            return True, None
        durum["_secim_alani"] = sayfa
        return False, KAYNAK_SAYFA_METNI
    metin = (mesaj or "").strip()
    # "tablolar: ..." oneki varsa kullanici ACIKCA tablo listesi veriyor
    # demektir; serbest bir cumleyi tablo listesi sanip uyari basmayalim.
    acik_liste = bool(re.match(r"^\s*tablolar\s*[:=]", metin, flags=re.I))
    ham = re.sub(r"^\s*tablolar\s*[:=]\s*", "", metin, flags=re.I)
    parcalar = [a.strip() for a in re.split(r"[,\n;]+", ham) if a.strip()]
    adaylar = [a for a in parcalar if TABLO_ADI_KALIP.match(a)]
    kabul_edilmeyen = [a for a in parcalar if not TABLO_ADI_KALIP.match(a)]
    if not (acik_liste or adaylar):
        kabul_edilmeyen = []      # serbest metin: adim girdisi degil

    # Kabul edilmeyen ad varsa gecerli olanlarla sessizce DEVAM ETMIYORUZ;
    # kullaniciya hangi adin neden dustugunu soyleyip secimi tazeletiyoruz.
    if yeniden_sor or kabul_edilmeyen or len(adaylar) < 2:
        durum["_secim_alani"] = {
            # (Yalniz eski «D» baslangici bu forma gelir; «B» yukarida Kaynak Tablolar sayfasina gider.)
            "tip": "liste",
            "baslik": "Kaynak Tablolar",
            "etiket": "Kaynak Tablo Ara",
            # Dugme etiketi Baslik Buyuk Harfi: her kelime buyuk baslar,
            # baglac ve edatlar ("ve, veya, ile, icin, mi, da, de") kucuk
            # kalir. Ayni kural butun rozet ve dugmelerde gecerli.
            "buton": "Tabloları Onayla",
            "min": 2,
            "sablon": "tablolar: {liste}",
            "secili": adaylar or list(durum.get("ham_tablolar") or []),
        }
        # Adimin metni KARSILAMA ile ayni ozende: ne istendigi ve
        # ardindan ne olacagi.
        soru = KAYNAK_TABLO_METNI
        if kabul_edilmeyen:
            # Sessizce atmak yerine nedenini soyle:
            soru = ("Şu adları tablo adı olarak kabul edemedim: %s\n\n"
                    "Tablo adında yalnızca harf, rakam, alt tire, nokta ve "
                    "tire olabilir.\n\n%s"
                    % (", ".join(kabul_edilmeyen), soru))
        return False, soru

    eksik = [a for a in adaylar if not _dataset_var_mi(a)]
    if eksik:
        return False, ("Erişemediğim tablolar: %s\n\n"
                       "Adlarını kontrol eder misiniz?" % ", ".join(eksik))

    durum["ham_tablolar"] = adaylar
    durum["_secim_alani"] = None
    return True, None

def _degerde(metin):
    """Cikti listesi degerinde ":" etiket ayiracina karismasin."""
    return str(metin).replace(": ", " · ").replace(":", " ·")


def _tablo_ozeti(tablolar):
    """Secilen tablolarin ozeti ("  Etiket : Deger"; arayuz hizali tablo
    cizer). Kolon sayisi tek satirlik okumadan. SATIR SAYISI BURADA
    SAYILMAZ: 135 milyon satirlik tabloyu webapp'e cekmek demek; kesin
    satir sayilari birlestirme isinde (Spark) hesaplanip yazilir."""
    satirlar = []
    for ad in tablolar:
        try:
            satirlar.append("  %s : %s kolon" % (ad, _sayi(_df_oku(ad, limit=1).shape[1])))
        except Exception as e:
            satirlar.append("  %s : okunamadı (%s)" % (ad, _degerde(str(e)[:80])))
    return ("%s kaynak tablo seçildi; satır sayıları birleştirmede "
            "hesaplanacak.\n%s" % (_sayi(len(tablolar)), "\n".join(satirlar)))


def ham_veri_plan(durum):
    """Kullanilmiyor (adim plan=None: form onaydir). Eski cagrilar icin."""
    return _tablo_ozeti(durum["ham_tablolar"])


def ham_veri_uygula(durum):
    if durum.get("mod") == "D" or not durum.get("kaynak_sayfa_bitti"):
        return _tablo_ozeti(durum["ham_tablolar"])
    return _baz_tarif_uygula(durum)


def _baz_tarif_uygula(durum):
    """«KAYNAK TABLOLAR MEVCUT» (B): sayfadaki adimlardan BAZ TABLOYU kurar, calismanin <EK>_BAZ_VERI veri setine
    yazar, tarifini saklar; ardindan profil ve sozluk (kaynak tablolarin aciklamalarindan ve uretilen degiskenlerin
    kodla yazilmis aciklamalarindan). Hata olursa adim yeniden sayfaya doner."""
    from fe_agent import baz_tarif
    ad = amp_mod.baz_veri_adi(durum)
    try:
        baz, tarif, oz = baz_tarif.olustur(durum, ad)
    except Exception:
        durum["kaynak_sayfa_bitti"] = False
        raise
    durum["veri_seti"] = ad
    durum["birlestirme"] = {"plan": None, "dataset": ad, "dosya": None, "tarif": True,
                            "ozet": {"satir": oz["satir"], "kolon": oz["kolon"]},
                            "ornekli": list(oz.get("ornekli") or []), "cekirdek": list(oz.get("cekirdek") or [])}
    onbellek_temizle()
    if baz is not None:
        # kucuk sonuc bellekte: kopya ve profil ayni tablodan (ayrica is calistirilmaz)
        ham = _secim_kopyasi(durum, baz)
        _temel_profil(durum, _bellekten_profil(durum, baz, ham.get("dosya") or ham.get("dataset")))
        ornek = baz
    else:
        _secim_kopyasi(durum)
        _temel_profil(durum, _profil(durum, taze=True))
        ornek = _df_oku(ad, limit=1)
    durum["kaynak_sozlukler"] = {}
    sozluk_not = _mod_b_sozlugu(durum, ornek, None, hazir=baz_tarif.sozluk(durum, tarif, [str(c) for c in ornek.columns]))
    satirlar = ["  Kaynak tablolar : %s" % _degerde(", ".join(t["gorunen"] for t in tarif["tablolar"]))]
    if tarif["adim_metni"]:
        satirlar.append("  Adımlar : %s" % _sayi(len(tarif["adim_metni"])))
    if tarif["ozellikler"]:
        satirlar.append("  Üretilen değişken : %s" % _sayi(len(tarif["ozellikler"])))
    satirlar.append("  Baz veri seti : %s satır × %s kolon" % (_sayi(oz["satir"]), _sayi(oz["kolon"])))
    satirlar.append("  Hesap : %s" % _degerde(baz_tarif.YOL_ADI.get(oz["yol"], oz["yol"])))
    # CALISMA VERISI: baz tablo ORNEKLEMDEN kurulduysa acikca yazar (tablonun tamami DEGILDIR)
    for o_ in oz.get("ornekli") or []:
        satirlar.append("  Çalışma verisi : %s tablosu ÖRNEKLEMİNDEN okundu (%s); baz tablo tablonun tamamı değildir"
                        % (_degerde(o_["tablo"]), _degerde(o_["ornek"])))
    for c_ in oz.get("cekirdek") or []:
        satirlar.append("  Örneklem kimlikleri : %s" % (
            "yalnız örnekleme seçilen kimlikler bırakıldı (karşı tarafların eksik verili kimlikleri atıldı)" if c_.get("durum") == "uygulandi"
            else "DİKKAT: sonuçta %s kolonu aynı adla olmadığı için karşı tarafların eksik verili kimlikleri AYIKLANAMADI; "
                 "baz tabloda kimlik kolonunu aynı adla tutun" % _degerde(", ".join(c_.get("kimlik") or []))))
    satirlar.append("  Kayıt : %s veri seti" % ad)
    # SON DENETIM (fe_agent/baz_denetim.py): tablo olustuktan sonra KODLA testler + dil modelinin yorumu (cift dikis)
    from fe_agent import baz_denetim
    dn = baz_denetim.calistir(kaynak_sayfa._oku(kaynak_sayfa._klasor(durum)), tarif, baz, oz, lambda n_: _df_oku(ad, limit=n_))
    durum["birlestirme"]["denetim"] = dn
    if dn.get("hata"):
        satirlar.append("\nSON DENETİM yapılamadı: %s. Baz tablo oluştu; denetim için adımı yeniden çalıştırabilirsiniz." % dn["hata"])
    else:
        satirlar.append("\nSON DENETİM (kodla hesaplandı): %s" % {"tamam": "sorun yok", "bak": "bakmanız gereken var", "hata": "DÜZELTİLMESİ GEREKEN VAR"}[dn["durum"]])
        satirlar += dn["satirlar"]
        satirlar.append("  Dil modelinin yorumu : %s" % (dn["yorum"] or "Alınamadı"))
    return ("Baz tablo oluşturuldu. Tarifi (hangi tablolardan, hangi adımlarla, hangi sorguyla) «%s» adıyla "
            "saklandı; başka bir çalışmada Kaynak Tablolar sayfasından yükleyip aynı veriyi yeniden "
            "üretebilirsiniz.\n%s" % (ad, "\n".join(satirlar))) + sozluk_not

# ===========================================================================
# ADIM 1.3A — BIRLESTIRME PLANI  (Mod B ve D)   <-- LLM
# ===========================================================================
# Sonuc iki yere yazilir (ad SABIT: MODELLEME_BAZ, kullanici degistiremez):
#   1) calismanin kendi klasoru: PROJE_HAFIZASI/v3/MODELLEME_BAZ.csv
#      -> calismanin KALICI kopyasi; baska calisma ezemez.
#   2) akistaki MODELLEME_BAZ veri seti -> sonraki fazlar ve Dataiku
#      senaryolari buradan okur. Veri seti ORTAK oldugu icin sahibi
#      kaydedilir; baska calisma uzerine yazarsa bu calisma (1)'i okur.


def _alt_alta_mi(semalar):
    """Secilen tablolarin HEPSI ayni kolonlara mi sahip (sira onemsiz)?
    Oyleyse bunlar ayni verinin parcalaridir (yil, donem ...) ve yan yana
    birlestirilmez, ALT ALTA eklenir."""
    kumeler = [frozenset(map(str, k)) for k in semalar.values()]
    return len(kumeler) >= 2 and all(k == kumeler[0] for k in kumeler)


def _alt_alta_uygula(durum, tablolar):
    """Ayni kolonlu tablolari kumede (Spark) alt alta MODELLEME_BAZ veri
    setine yazar. Doner: isin sonucu {tablolar: {ad: {satir, kolon}},
    satir, kolon}."""
    return amp_mod.baz_yaz(durum, tablolar)


def birlestirme_plan(durum):
    # Gercek semalar: anahtar = tam dataset adi
    semalar = {}
    for ad in durum["ham_tablolar"]:
        try:
            semalar[ad] = list(_df_oku(ad, limit=1).columns)
        except Exception:
            continue

    if len(semalar) < 2:
        durum["birlestirme"] = {}
        raise AdimHatasi("Seçilen tabloların en az ikisini okuyamadım; tablo "
                         "seçimini gözden geçirin.")

    # AYNI KOLONLU TABLOLAR ALT ALTA. Karar gerektirmez: onay beklenmeden uygulanir.
    if _alt_alta_mi(semalar):
        durum["birlestirme"] = {"plan": {"tur": "alt_alta",
                                         "tablolar": list(semalar)}}
        durum["_plan_otomatik"] = True
        return ""

    # LLM'e kisa adla gonderiyoruz: uzun proje onekleri hem baglami sisiriyor
    # hem de model oneki atip gecersiz ad uretebiliyor.
    kisa_to_tam, tam_to_kisa = _ad_haritasi(list(semalar.keys()))
    llm_semalar = {tam_to_kisa[t]: k for t, k in semalar.items()}

    # llm.birlestirme_plan_oner (plan, hata) doner. Hata YUTULMAZ:
    # kullaniciya gosterilir ve adim ilerlemez.
    ham_plan, llm_hata = llm_mod.birlestirme_plan_oner(
        llm_semalar, meta=durum.get("meta", {}))

    if llm_hata or not ham_plan:
        durum["birlestirme"] = {}
        raise AdimHatasi("Tabloları inceledim ama kullanılabilir bir birleştirme "
                         "planı çıkaramadım. Tablo seçimini değiştirip yeniden "
                         "deneyebilirsiniz.\n  Sebep : %s"
                         % _degerde(llm_hata or "Model tanımadığı tablo adları önerdi."))

    # Plani gercek adlara cevirip GERCEK semalara karsi dogruluyoruz
    ham_plan = _plan_adlari_cevir(ham_plan, kisa_to_tam)
    plan, hatalar = birl_mod.dogrula(ham_plan, semalar)

    if plan is None:
        durum["birlestirme"] = {}
        raise AdimHatasi("Yapay zekânın önerdiği birleştirme planı doğrulamayı "
                         "geçemedi. Tablo seçimini değiştirip yeniden "
                         "deneyebilirsiniz.\n  Sebep : %s%s"
                         % (_degerde(hatalar[0]) if hatalar else "-",
                            "".join("\n  %s" % _degerde(h) for h in hatalar[1:8])))

    durum["birlestirme"] = {"plan": plan}

    uyari = ""
    if hatalar:
        # birl_mod.dogrula gecersiz pencereli toplamalari plandan CIKARIYOR;
        # kullanici neyin dustugunu gormeli.
        uyari = "\n\n%s" % _liste(
            "Plandan çıkarıldı (doğrulamayı geçemedi):", hatalar, 8)

    return ("Birleştirme planı hazır:\n\n%s%s\n\n"
            "ÖNEMLİ: POINT-IN-TIME KURALI\n"
            "İşlem tablolarından toplama yaparken yalnızca gözlem döneminden "
            "ÖNCEKİ kayıtları kullanıyorum. Gözlem ayının kendisi dahil "
            "değil. Aksi halde model geleceği görür ve gerçekte olmayan bir "
            "performans gösterir.\n\n"
            "Planı uygulayayım mı?"
            % (birl_mod.plan_metni(plan), uyari))

def birlestirme_uygula(durum):
    plan = (durum.get("birlestirme") or {}).get("plan")
    if not plan:
        return "Uygulanacak plan yok."

    if plan.get("tur") == "alt_alta":
        tablolar = list(plan.get("tablolar") or [])
        oz = _alt_alta_uygula(durum, tablolar)
        onbellek_temizle()
        baz_ad = oz.get("dataset") or amp_mod.baz_veri_adi(durum)
        durum["veri_seti"] = baz_ad
        durum["birlestirme"].update({"dataset": baz_ad, "dosya": None,
                                     "ozet": {"satir": oz.get("satir"),
                                              "kolon": oz.get("kolon")}})
        _secim_kopyasi(durum)
        _temel_profil(durum, _profil(durum, taze=True))
        sozluk_not = ""
        if durum.get("mod") == "B":
            # Koken: her kolon ilk tablodaki ayni adli kolondan (hepsinde ayni).
            ornek = _df_oku(baz_ad, limit=1)
            kutuk = pd.DataFrame([{"KOLON": c, "KAYNAK_TABLO": tablolar[0],
                                   "KAYNAK_KOLON": c, "TUR": "alt alta"}
                                  for c in ornek.columns])
            sozluk_not = _mod_b_sozlugu(durum, ornek, kutuk)
        satirlar = ["  %s : %s satır × %s kolon"
                    % (ad, _sayi(t.get("satir")), _sayi(t.get("kolon")))
                    for ad, t in (oz.get("tablolar") or {}).items()]
        return ("Tablolar alt alta eklendi; kolonları aynı olduğu için yan "
                "yana birleştirilmedi.\n%s\n"
                "  Baz veri seti : %s satır × %s kolon\n"
                "  Kayıt : %s veri seti"
                % ("\n".join(satirlar), _sayi(oz.get("satir")),
                   _sayi(oz.get("kolon")), baz_ad)) + sozluk_not

    baz, kutuk, ozet = birl_mod.calistir(plan, lambda ad: _df_oku(ad))

    # Once ozet/kutuk durumda saklanir, tablo CSV
    # yedegine alinir, sonra anlasilir hata verilir.
    durum["birlestirme"]["ozet"] = ozet
    lineage_yazildi, lineage_yedek = _yaz(LINEAGE_ADI, kutuk, "/lineage.parquet")
    durum["birlestirme"]["lineage"] = lineage_yazildi

    # BAZ VERI: birlestirme sonucu calismaya ozel <EK>_BAZ_VERI veri setine
    # (Flow'da yoksa webapp kurar); ayri bir kopya alinmaz.
    ad = amp_mod.baz_veri_adi(durum)
    durum["birlestirme"]["dosya"] = None
    spark_is.veri_seti_hazirla(ad, durum["ham_tablolar"][0])
    if not dataset_yaz(ad, baz):
        durum["veri_seti"] = None
        raise AdimHatasi("Birleştirme hesaplandı ama sonucu %s veri setine "
                         "yazamadım." % ad)
    durum["birlestirme"]["dataset"] = ad
    durum["veri_seti"] = ad
    onbellek_temizle()

    # Mod B/D'de veri seti burada olusuyor ve tablo zaten bellekte;
    # profil (kolon ozeti, adaylar) ayni kurallarla buradan cikar.
    ham = _secim_kopyasi(durum, baz)
    _temel_profil(durum, _bellekten_profil(
        durum, baz, ham.get("dosya") or ham.get("dataset")))

    # Mod B: kaynak sozluklerden nihai sozluk. Ayri bir adim DEGIL: kaynak
    # sozlukler zaten secildi, kullanicinin verecegi bir karar yok.
    sozluk_not = ""
    if durum.get("mod") == "B":
        sozluk_not = _mod_b_sozlugu(durum, baz, kutuk)

    # birl_mod.calistir ozeti: kismi sonucta kullanici ACIKCA uyarilir.
    hata_not = ""
    if ozet.get("hatalar"):
        hata_not += "\n\n%s" % _liste("Uygulanamayan kaynaklar:",
                                      ozet["hatalar"], 6)
    if ozet.get("uyarilar"):
        hata_not += "\n\n%s" % _liste("Uyarılar:", ozet["uyarilar"], 8)

    if ozet.get("kismi"):
        baslik = ("UYARI: BİRLEŞTİRME KISMİ TAMAMLANDI\n%s\n"
                  "%s kaynağın %s tanesi uygulandı; tablo eksik kolonlarla "
                  "üretildi. Devam etmeden önce eksik kaynakları gözden "
                  "geçirmenizi öneririm.\n"
                  % (ozet.get("durum", ""),
                     _sayi(ozet.get("kaynak_sayisi", 0)),
                     _sayi(ozet.get("basarili_kaynak", 0))))
    else:
        baslik = "Birleştirme tamamlandı. %s\n" % ozet.get("durum", "")

    kopya_satiri = ("  Çalışma kopyası   : %s\n"
                    % hafiza_goster(durum["birlestirme"]["dosya"])
                    if durum["birlestirme"].get("dosya") else "")
    return ("%s\n"
            "  Modelleme tablosu : %s\n"
            "%s"
            "                      %s satır × %s kolon\n"
            "  İskeletten        : %s kolon\n"
            "  Eklenen           : %s kolon  (%s tanesi point-in-time)\n"
            "  Kaynak sayısı     : %s tablo  (%s başarılı, %s başarısız)\n\n"
            "Her kolonun hangi tablodan, hangi anahtarla ve hangi pencereyle "
            "geldiğini köken kütüğüne yazdım (%s); istediğiniz zaman "
            "denetleyebilirsiniz.%s"
            % (baslik, ad, kopya_satiri, _sayi(ozet["satir"]), _sayi(ozet["kolon"]),
               _sayi(ozet["baslangic_kolon"]), _sayi(ozet["eklenen_kolon"]),
               _sayi(ozet["pit_kolon"]), _sayi(ozet["kaynak_sayisi"]),
               _sayi(ozet.get("basarili_kaynak", 0)),
               _sayi(ozet.get("basarisiz_kaynak", 0)),
               _nerede(lineage_yazildi, lineage_yedek), hata_not)
            + sozluk_not)

# ===========================================================================
# ADIM 1.2B — VERI SETI  (Mod B)
# ===========================================================================
def _veri_sec_formu(durum, veri=None):
    """B secenegi formu. Onceki secim varsa alan dolu gelir."""
    durum["_secim_alani"] = {
        "tip": "form",
        "baslik": "Baz Veri Seti",
        "aciklama": "Modellemeye girecek baz veri setini seçin; baz sözlük "
                    "bu veri setinden oluşturulacak.",
        "buton": "Devam Et",
        "alanlar": [{"ad": "veri_seti", "etiket": "Baz Veri Seti",
                     "placeholder": "Baz veri seti ara",
                     "ipucu": "Hedef, kimlik ve tüm değişkenleri içeren tablo",
                     "deger": veri or durum.get("veri_seti") or ""}],
        "sablon": "veri seti {veri_seti}",
    }

def veri_sec_girdi(durum, mesaj, yeniden_sor=False):
    """yeniden_sor=True ('Değiştir'): mevcut degerlerle DOLU form acilir."""
    a = niyet_kural.alanlari_cikar(mesaj) if mesaj else {}
    veri = a.get("veri_seti")

    if yeniden_sor:
        _veri_sec_formu(durum, veri or durum.get("veri_seti"))
        return False, "Hangi veri setiyle çalışalım?"

    if not veri:
        _veri_sec_formu(durum)
        return False, "Hangi veri setiyle çalışalım?"

    if not _dataset_var_mi(veri):
        _veri_sec_formu(durum, veri)
        return False, ("'%s' adında bir tabloya erişemiyorum. "
                       "Adı kontrol edip yeniden seçin." % veri)

    durum["veri_seti"] = veri
    durum["_secim_alani"] = None
    return True, None

def veri_sec_plan(durum):
    _secim_kopyasi(durum)
    p = _temel_profil(durum, _profil(durum, taze=True))

    return ("Veri setini okudum:\n\n"
            "  %s\n"
            "  %s satır × %s kolon  (%s sayısal, %s kategorik)\n\n"
            "Sözlük bu veri setinden üretilecek. Devam edilsin mi?"
            % (durum["veri_seti"], _sayi(p["satir"]), _sayi(p["kolon"]),
               _sayi(p["sayisal"]), _sayi(p["kolon"] - p["sayisal"])))

def veri_sec_uygula(durum):
    """Form onaydir (plan=None): secimden sonra ozet yazilir, onay sorulmaz."""
    if not amp_mod.amp_ham_kaynagi(durum):
        _secim_kopyasi(durum)
    p = _temel_profil(durum, _profil(durum, taze=True))
    return ("Baz veri seti seçildi.\n"
            "  Veri seti : %s\n"
            "  Boyut : %s satır × %s kolon\n"
            "  Tipler : %s sayısal, %s kategorik"
            % (durum["veri_seti"], _sayi(p["satir"]), _sayi(p["kolon"]),
               _sayi(p["sayisal"]), _sayi(p["kolon"] - p["sayisal"])))

# ===========================================================================
# ADIM SOZLUK URETIMI  (Mod A ve B)   <-- LLM
# ===========================================================================
def sozluk_uret_plan(durum):
    p = durum.get("profil") or {}
    return ("Sözlüğü üreteceğim. Her kolon için:\n\n"
            "  • tip, null oranı, tekil değer sayısı\n"
            "  • sayısal kolonlarda dağılım özeti, kategoriklerde en sık "
            "görülen değerler\n"
            "  • bu profile bakarak yazılmış tek cümlelik açıklama\n"
            "  • kategori etiketi (gelir, bakiye, gecikme, davranış gibi)\n\n"
            "Kimlik benzeri ve uzun metin kolonlarının örnek değerleri "
            "paylaşılmaz; yalnızca kolon adı ve istatistikleri kullanılır.\n\n"
            "%s kolon işlenecek, bu birkaç dakika sürebilir. Başlayalım mı?"
            % _sayi(p.get("kolon", 0)))

def sozluk_uret_uygula(durum):
    prof = _profil(durum)

    # Burada ayrica 'haric' listesi VERILMIYOR. Kimlik/PII korumasi tek
    # yerde, sozluk.py icindeki _ornek_guvenli_mi()'de toplanmistir (kolon
    # adi deseni, deger deseni, tekil oran, uzun metin).
    profiller = sozluk_mod.profil_cikar_profilden(prof)

    # llm.sozluk_aciklama_uret (aciklamalar, hata) doner.
    # Sozluk yok: veri setinin adi, ONAYLI tanimlar ve ONAYLI kisaltmalar
    # (proje hafizasi) baglam olarak gider; boylece sozluksuz veri setinde
    # de kurumun kisaltma anlamlari ve yazimi kullanilir.
    try:
        _hafiza = tanim_hafiza.tanimlar(amp_klasor_adi(durum))
    except Exception:
        _hafiza = {}
    try:
        _kisa, _kisa_t = kisaltma_okuma.baglam_kisaltmalari(_hafiza)
    except Exception:
        _kisa, _kisa_t = {}, {}
    aciklamalar, llm_hata = llm_mod.sozluk_aciklama_uret(
        profiller, baglam={"veri_seti": durum.get("veri_seti") or "", "tanimlar": {},
                           "hafiza": _hafiza, "kisaltmalar": _kisa,
                           "kisaltmalar_tahmini": _kisa_t,
                           "tarz": llm_mod.yazim_tarzi(_hafiza)})
    if llm_hata and not aciklamalar:
        # Tek bir aciklama bile uretilemedi: adimi ilerletmiyoruz.
        raise AdimHatasi(
            "Değişken sözlüğü üretilemedi.\n\n  Sebep: %s\n\n"
            "Dil modeline erişim sağlandıktan sonra adımı yeniden "
            "çalıştırabilirsiniz." % llm_hata)

    tablo = sozluk_mod.tablo_olustur(profiller, aciklamalar)

    # BAZ SOZLUK: uretilen sozluk calismaya ozel <EK>_BAZ_SOZLUK veri
    # setine bir kez yazilir; sonraki okumalar oradan.
    hata = amp_mod.baz_sozluk_yaz(durum, tablo)
    if hata:
        durum["sozluk"], durum["sozluk_yedek"] = None, None
        raise AdimHatasi("Sözlük üretildi ama yazılamadı: %s Adımı tamamlamıyorum." % hata)

    oz = sozluk_mod.ozet(tablo)
    durum["sozluk"] = amp_mod.baz_sozluk_adi(durum)
    durum["sozluk_yedek"] = None
    durum.pop("sozlukler", None)
    durum["sozluk_uretim"] = oz

    # Sozluk burada da BAGLANIYOR (Mod B/C). Calisma kopyasi Mod A ile
    # ayni sekilde cikarilir; uretilen sozlukte kategori duzenleme bu
    # kopyaya dayanir.
    kopya_not = _calisma_kopyasi_kur(durum, tablo)

    p = durum.get("profil") or {}
    p["sozluk_satir"] = oz["toplam"]
    p["eslesen"] = oz["aciklamali"]
    p["kapsam"] = oz["kapsam"]
    durum["profil"] = p

    kirilim = "\n".join("  %-16s %s" % (k, _sayi(v))
                        for k, v in sorted(oz["kategoriler"].items(),
                                           key=lambda x: -x[1])[:8])

    # Kismi LLM hatasi: sonuc kullanilabilir ama sessizce gecilmez.
    llm_not = ("\n\nUYARI: bazı açıklamalar üretilemedi: %s" % llm_hata) \
        if llm_hata else ""
    yedek_not = ("\n\nNOT: %s veri setine yazamadım; sözlük yedek dosyadan "
                 "okunacak." % SOZLUK_ADI) if not yazildi else ""

    return ("Sözlük üretildi: %s kolonun %s tanesi açıklandı (%%%s).\n\n"
            "KATEGORİ DAĞILIMI\n%s\n\n"
            "Tablo %s. Açıklamaları inceleyip düzeltmek isterseniz doğrudan "
            "veri seti üzerinden düzenleyebilirsiniz.%s%s%s"
            % (_sayi(oz["toplam"]), _sayi(oz["aciklamali"]), _ond(oz["kapsam"]),
               kirilim or "  (kategori çıkarılamadı)",
               _nerede(yazildi, yedek), yedek_not, llm_not, kopya_not))

# ===========================================================================
# ADIM 1.2C — VERI VE SOZLUK  (Mod C)
# ===========================================================================
def _kurulum_formu(durum, veri=None, sozlukler=None):
    """A secenegi formu. Onceki secim varsa alanlar dolu gelir."""
    if sozlukler is None:
        sozlukler = secili_sozlukler(durum)
    durum["_secim_alani"] = {
        "tip": "form",
        "baslik": "Baz Veri Seti ve Baz Sözlük",
        "aciklama": "Modellemeye girecek baz veri setini seçin. Sözlüğünüz "
                    "varsa onu da seçin; yoksa alanı boş bırakın, kolon "
                    "tanımları %s adımında oluşturulur."
                    % akis_atif.adim("sozluk_tanim", durum),
        # Dugme etiketi SONRAKI EKRANIN adini soyler: bu form
        # gonderildiginde "Girdi doğrulama tamamlandı" karti acilir.
        "buton": "Girdileri Doğrula",
        "alanlar": [
            {"ad": "veri_seti", "etiket": "Baz Veri Seti",
             "placeholder": "Baz veri seti ara",
             "ipucu": "Hedef, kimlik ve tüm değişkenleri içeren tablo",
             "deger": veri or durum.get("veri_seti") or ""},
            # BIRDEN FAZLA SOZLUK: bir tablonun kolon aciklamalari farkli
            # sozluklerde olabilir. Secilenler kurulumda tek sozlukte
            # birlesir (bkz. _sozlukleri_birlestir).
            {"ad": "sozluk", "etiket": "Baz Sözlük", "coklu": True,
             "placeholder": "Sözlük ara", "zorunlu": False,
             "ipucu": "Kolon adlarını ve açıklamalarını içeren tablolar; "
                      "birden fazla seçilebilir",
             "degerler": list(sozlukler or []),
             # ESLESME: baz veri seti secilince o veri setinin en son
             # eslendigi sozlukler secili gelir (bkz. veri_gecmisi).
             "oneri_alani": "veri_seti",
             "oneriler": veri_gecmisi.sozluk_haritasi(),
             "oneri_notu": "Bu veri setiyle daha önce kullanıldığı için seçildi; "
                           "kutuya basıp başka sözlük ekleyebilir, × ile "
                           "çıkarabilirsiniz"},
        ],
        "sablon": "veri seti {veri_seti} ve sözlük {sozluk}",
    }

def _kolon_listesi_metni(kolonlar, en_fazla=8):
    kolonlar = [str(k) for k in kolonlar]
    ek = (" ve %d kolon daha" % (len(kolonlar) - en_fazla)
          if len(kolonlar) > en_fazla else "")
    return ", ".join(kolonlar[:en_fazla]) + ek


def _sozluk_denetle(sozluk_ad, veri_ad):
    """Sozlugun girdi olarak KABUL edilip edilemeyecegi. Hata metni ya da
    None doner.

    Denetimler, sonraki adimlarin sozlugu okurken kullandigi kurallarin
    AYNISI (sozluk_calisma.degisken_kolonu_bul / tanim_kolonu_bul):
      1. Aciklama kolonu var: ACIKLAMA / AÇIKLAMA / TANIM / DESCRIPTION.
      2. Kolon adi kolonu veri setinin kolonlarini gercekten tasiyor: en
         az bir veri kolonu sozlukte geciyor (buyuk/kucuk harf farksiz).
         Ad kolonu bilinen adlardan biri degilse ilk kolon varsayiliyor;
         eslesme yoksa bu varsayim yanlis demektir.
      3. Eslesen kolonlardan en az birinin aciklamasi dolu.
    Hepsi gecmeden adim ilerlemez; kart onayli gorunmez."""
    try:
        sz = _df_oku(sozluk_ad)
    except Exception as e:
        return "'%s' sözlüğü okunamadı: %s" % (sozluk_ad, str(e)[:160])
    try:
        veri_kolonlari = [str(c) for c in _df_oku(veri_ad, limit=5).columns]
    except Exception as e:
        return "'%s' veri seti okunamadı: %s" % (veri_ad, str(e)[:160])
    if sz is None or not len(sz.columns) or not len(sz):
        return "'%s' sözlüğü boş; içinde satır yok." % sozluk_ad

    sozluk_kolonlari = _kolon_listesi_metni(sz.columns)
    tanim_k = sozluk_calisma.tanim_kolonu_bul(sz)
    if tanim_k is None:
        return ("'%s' sözlüğünde açıklama kolonu bulunamadı. Kolonların "
                "açıklamasını taşıyan kolonun adı ACIKLAMA, TANIM ya da "
                "DESCRIPTION olmalı. Sözlüğün kolonları: %s."
                % (sozluk_ad, sozluk_kolonlari))

    ad_k = sozluk_calisma.degisken_kolonu_bul(sz)
    sozluk_adlari = {str(x).strip().upper() for x in sz[ad_k].dropna()}
    eslesen = [c for c in veri_kolonlari if c.strip().upper() in sozluk_adlari]
    if not eslesen:
        return ("'%s' sözlüğünde '%s' veri setinin kolon adlarını taşıyan "
                "bir kolon bulunamadı. Kolon adlarını taşıyan kolonun adı "
                "DEGISKEN, KOLON ya da VARIABLE olmalı (ya da sözlüğün ilk "
                "kolonu olmalı) ve içindeki adlar veri setindekilerle aynı "
                "yazılmalı. Sözlüğün kolonları: %s. Veri setinden örnek "
                "kolonlar: %s."
                % (sozluk_ad, veri_ad, sozluk_kolonlari,
                   _kolon_listesi_metni(veri_kolonlari, 5)))

    tanimlar = sz[tanim_k].fillna("").astype(str).str.strip()
    adlar = sz[ad_k].astype(str).str.strip().str.upper()
    dolu = set(adlar[tanimlar != ""])
    if not any(c.strip().upper() in dolu for c in eslesen):
        return ("'%s' sözlüğünde veri setiyle eşleşen %d kolonun hiçbirinin "
                "açıklaması dolu değil ('%s' kolonu boş)."
                % (sozluk_ad, len(eslesen), tanim_k))
    return None


# Formdan gelen birden fazla sozluk: "sözlük A + B" (normalize metinde).
SOZLUK_LISTE_KALIP = re.compile(
    r"\bsozluk(?:ler)?\s*[:=]?\s*([a-z0-9_.\-]+(?:\s*\+\s*[a-z0-9_.\-]+)+)")


def _sozluk_adlari(mesaj, a):
    """Mesajdaki sozluk adlari, secim sirasiyla ve tekrarsiz. Tek sozluk
    niyet_kural'in kalibiyla, birden fazlasi "A + B" bicimiyle okunur."""
    norm = niyet_kural.normalize(mesaj or "")
    m = SOZLUK_LISTE_KALIP.search(norm)
    adlar = (veri_gecmisi.adlara_ayir(mesaj[m.start(1):m.end(1)]) if m
             else [a["sozluk"]] if a.get("sozluk") else [])
    cikti = []
    for x in adlar:
        if x not in cikti:
            cikti.append(x)
    return cikti


def kurulum_girdi(durum, mesaj, yeniden_sor=False):
    """yeniden_sor=True ('Değiştir'): mevcut degerlerle DOLU form acilir."""
    a = niyet_kural.alanlari_cikar(mesaj) if mesaj else {}
    # Kayitli deger YALNIZCA mesaj en az bir alan iceriyorsa eksigi tamamlar.
    # Bos mesaj ya da "hayır" gibi alan icermeyen mesaj her zaman formu acar.
    veri = a.get("veri_seti") or (durum.get("veri_seti") if a else None)
    # SOZLUK ISTEGE BAGLI: form veri setini gonderip sozlugu gondermediyse
    # sozluk SECILMEDI demektir (eski secime dusulmez).
    sozlukler = _sozluk_adlari(mesaj, a)
    if not sozlukler and a and not a.get("veri_seti"):
        sozlukler = secili_sozlukler(durum)

    # METIN YOK, YALNIZ FORM: formun basligi ve aciklamasi ne istendigini
    # soyler. A/B/C kart tiklamasi sessiz gider; akis ayni sohbette
    # KESINTISIZ devam eder.
    if yeniden_sor:
        _kurulum_formu(durum, veri or durum.get("veri_seti"),
                       sozlukler or secili_sozlukler(durum))
        return False, ""

    if not veri:
        _kurulum_formu(durum, veri, sozlukler)
        return False, ""

    for ad in [veri] + sozlukler:
        if not _dataset_var_mi(ad):
            _kurulum_formu(durum, veri, sozlukler)
            return False, ("'%s' adında bir tabloya erişemiyorum. "
                           "Adı kontrol edip yeniden seçin." % ad)

    for ad in sozlukler:
        hata = _sozluk_denetle(ad, veri)
        if hata:
            _kurulum_formu(durum, veri, sozlukler)
            return False, "Girdiler onaylanmadı. " + hata

    durum["veri_seti"] = veri
    durum.pop("_sozluk_birlesim", None)
    if len(sozlukler) > 1:
        # BIRLESIK SOZLUK calismanin klasorune yazilir; okumalar oradan
        # (akis_durum.sozluk_orijinal_oku: sozluk None, sozluk_yedek dolu).
        tablo, oz = _sozlukleri_birlestir(sozlukler, veri)
        yedek = dosya_yaz(_amp_yolu(durum, "BIRLESIK_SOZLUK"), tablo)
        if not yedek:
            _kurulum_formu(durum, veri, sozlukler)
            return False, ("Girdiler onaylanmadı. Seçilen sözlükler "
                           "birleştirildi ama çalışma klasörüne yazılamadı.")
        durum["sozluk"], durum["sozluk_yedek"] = None, yedek
        durum["sozlukler"] = sozlukler
        durum["_sozluk_birlesim"] = oz
    else:
        durum["sozluk"] = sozlukler[0] if sozlukler else None
        durum["sozluk_yedek"] = None
        durum.pop("sozlukler", None)
    veri_gecmisi.sozluk_kaydet(veri, sozlukler)
    # SOZLUKSUZ: butun kolonlar 01.2.3'te tanimlanir (bkz.
    # akis_durum.sozluk_orijinal_oku: bos sozluk tabani).
    durum["_sozluksuz"] = not sozlukler
    durum["_secim_alani"] = None
    return True, None


def _sozlukleri_birlestir(adlar, veri_ad):
    """Birden fazla sozlugu tek tabloya indirger: DEGISKEN, ACIKLAMA,
    KATEGORI, KAYNAK (tanimin geldigi sozluk).

    Kolonlar ad kolonunda buyuk/kucuk harf farksiz eslesir. Bir kolonun
    tanimi SECIM SIRASINDAKI ilk sozlukten, tanimi dolu olandan alinir;
    ilk sozlukte bos, sonrakinde dolu ise sonrakinden. Veri setindeki bir
    kolonun sozluklerde birden fazla farkli dolu tanimi varsa (bosluk farki
    sayilmaz) ozetin "secenekler"ine sozluk sirasiyla yazilir; hangisinin
    kalacagi Sozluk Birlestirme adiminda sorulur. Girdi sozluklerine
    yazilmaz. Doner: (tablo, ozet)."""
    try:
        veri_kume = {str(c).strip().upper()
                     for c in _df_oku(veri_ad, limit=5).columns}
    except Exception:
        veri_kume = set()
    satirlar, sira, farkli = {}, [], []
    secenekler = {}                         # KOLON -> [{sozluk, tanim}]
    for ad in adlar:
        sz = _df_oku(ad)
        ad_k = sozluk_calisma.degisken_kolonu_bul(sz)
        tanim_k = sozluk_calisma.tanim_kolonu_bul(sz)
        kat_k = sozluk_calisma.kategori_kolonu_bul(sz)
        kolonlar = sz[ad_k].tolist()
        tanimlar = sz[tanim_k].tolist()
        katlar = sz[kat_k].tolist() if kat_k else [""] * len(sz)
        for kolon, tanim, kat in zip(kolonlar, tanimlar, katlar):
            if kolon is None or pd.isna(kolon) or not str(kolon).strip():
                continue
            kolon = str(kolon).strip()
            tanim = "" if tanim is None or pd.isna(tanim) else str(tanim).strip()
            kat = "" if kat is None or pd.isna(kat) else str(kat).strip()
            anahtar = kolon.upper()
            if tanim and anahtar in veri_kume:
                liste = secenekler.setdefault(anahtar, [])
                norm = " ".join(tanim.split())
                if all(" ".join(x["tanim"].split()) != norm for x in liste):
                    liste.append({"sozluk": ad, "tanim": tanim})
            mevcut = satirlar.get(anahtar)
            if mevcut is None:
                satirlar[anahtar] = {"DEGISKEN": kolon, "ACIKLAMA": tanim,
                                     "KATEGORI": kat, "KAYNAK": ad if tanim else ""}
                sira.append(anahtar)
            elif tanim and not mevcut["ACIKLAMA"]:
                mevcut.update(ACIKLAMA=tanim, KAYNAK=ad,
                              KATEGORI=mevcut["KATEGORI"] or kat)
    tablo = pd.DataFrame([satirlar[k] for k in sira],
                         columns=["DEGISKEN", "ACIKLAMA", "KATEGORI", "KAYNAK"])
    veride = tablo[tablo["DEGISKEN"].str.upper().isin(veri_kume)]
    secenekler = {satirlar[k]["DEGISKEN"]: secenekler[k] for k in sira
                  if len(secenekler.get(k) or []) > 1}
    return tablo, {
        "kaynaklar": [{"ad": ad, "kolon": int((veride["KAYNAK"] == ad).sum())}
                      for ad in adlar],
        "farkli": list(secenekler),
        "secenekler": secenekler}


def _birlesim_metni(durum):
    """Birden fazla sozluk secildiyse kurulum ciktisina eklenen ozet."""
    oz = durum.get("_sozluk_birlesim")
    if not oz:
        return ""
    satirlar = ["  %s : %s kolonun tanımı" % (k["ad"], _sayi(k["kolon"]))
                for k in oz.get("kaynaklar") or []]
    farkli = oz.get("farkli") or []
    if farkli:
        satirlar.append("  Farklı Tanımlı : %s kolon (%s)"
                        % (_sayi(len(farkli)), _kolon_listesi_metni(farkli)))
        satirlar.append("Farklı tanımlı kolonların hangi tanımla kalacağı %s "
                        "adımında sorulur." % akis_atif.adim("sozluk_birlestir", durum))
    return ("Seçilen sözlükler tek sözlükte birleştirildi. Bir kolonun tanımı "
            "yalnız bir sözlükte doluysa o tanım alındı.\n"
            + "\n".join(satirlar))

# ===========================================================================
# ADIM KAYNAK SOZLUKLERI  (Mod B)
# ===========================================================================
# Mod B: nihai (baz) veri seti YOK, ama onu olusturacak kaynak tablolar ve
# HER BIRININ SOZLUGU hazir. Burada her tabloya sozlugu eslenir; nihai
# sozluk birlestirmeden SONRA bu sozluklerden otomatik kurulur (bkz.
# kaynak_sozlugunden_kur): kaynak kolon tanimini aynen alir, toplama
# kolonlari kaynak tanim + fonksiyon + pencereyle tarif edilir.
#
# Ayni sozluk birden fazla tabloya secilebilir (ortak sozluk).
KAYNAK_SOZLUK_ONEK = "kaynak sözlükleri:"
KAYNAK_SOZLUK_AYRAC = " | "


def _kaynak_sozluk_formu(durum, secili=None):
    tablolar = list(durum.get("ham_tablolar") or [])
    secili = secili or durum.get("kaynak_sozlukler") or {}
    alanlar = [{"ad": "sozluk_%d" % i,
                "etiket": "%s Tablosunun Sözlüğü" % t,
                "placeholder": "Kaynak sözlük ara", "zorunlu": False,
                "deger": secili.get(t) or ""}
               for i, t in enumerate(tablolar)]
    durum["_secim_alani"] = {
        "tip": "form",
        "baslik": "Kaynak Sözlükler",
        "aciklama": "Sözlüğü olan kaynak tabloların sözlüğünü seçin; olmayanları "
                    "boş bırakın. Aynı sözlük birden fazla tablo için "
                    "seçilebilir. Baz sözlük birleştirmeden sonra seçilen "
                    "sözlüklerden kurulur; tanımı olmayan kolonlar %s "
                    "adımında tanımlanır." % akis_atif.adim("sozluk_tanim", durum),
        "bos_deger": "-",
        "buton": "Sözlükleri Onayla",
        "alanlar": alanlar,
        "sablon": KAYNAK_SOZLUK_ONEK + " " + KAYNAK_SOZLUK_AYRAC.join(
            "{%s}" % a["ad"] for a in alanlar),
    }


def _kaynak_sozluk_coz(durum, mesaj):
    """'kaynak sözlükleri: S1 | S2' -> {tablo: sozluk}; bicim tutmazsa None."""
    metin = (mesaj or "").strip()
    if not metin.lower().startswith(KAYNAK_SOZLUK_ONEK):
        return None
    degerler = [d.strip() for d in
                metin[len(KAYNAK_SOZLUK_ONEK):].split(KAYNAK_SOZLUK_AYRAC.strip())]
    tablolar = list(durum.get("ham_tablolar") or [])
    if len(degerler) != len(tablolar):
        return None
    return dict(zip(tablolar, degerler))


def kaynak_sozluk_girdi(durum, mesaj, yeniden_sor=False):
    """Metin yok, yalniz form (kurulum ile ayni dil)."""
    secim = None if yeniden_sor else _kaynak_sozluk_coz(durum, mesaj)
    if not secim and not yeniden_sor and not (mesaj or "").strip():
        # KAYNAK TABLOLAR SAYFASI: sozlukler ve kolon aciklamalari sayfada toplandiysa (onaylanan tablolar
        # sayfadakilerle ayni) bu form ayrica sorulmaz. Geri donulurse (yeniden_sor) form yine acilir.
        try:
            if sorted(kaynak_sayfa.tablolar(durum)) == sorted(durum.get("ham_tablolar") or []):
                secim = kaynak_sayfa.kaynak_sozlukler(durum)
                durum["kaynak_sozlukler"] = secim
                durum["_sozluksuz"] = not (secim or kaynak_sayfa.aciklama_sayisi(durum))
                durum["_secim_alani"] = None
                return True, None
        except Exception:           # pylint: disable=broad-except
            secim = None
    if not secim:
        _kaynak_sozluk_formu(durum)
        return False, ""

    # SOZLUK ISTEGE BAGLI: bos ("-") alan o tablonun sozlugu yok demektir.
    secim = {t: s for t, s in secim.items() if s and s.strip() not in ("-", "")}

    erisilemeyen = sorted({s for s in secim.values() if not _dataset_var_mi(s)})
    if erisilemeyen:
        _kaynak_sozluk_formu(durum, secim)
        return False, ("Erişemediğim sözlükler: %s\n\n"
                       "Adlarını kontrol eder misiniz?" % ", ".join(erisilemeyen))

    hatalar = []
    for tablo, sozluk in secim.items():
        hata = _sozluk_denetle(sozluk, tablo)
        if hata:
            hatalar.append("• %s: %s" % (tablo, hata))
    if hatalar:
        _kaynak_sozluk_formu(durum, secim)
        return False, ("Sözlükler onaylanmadı:\n" + "\n".join(hatalar))

    durum["kaynak_sozlukler"] = secim
    # Hicbir kaynak sozluk secilmediyse A'daki sozluksuz calisma ile ayni:
    # 01.2.3'te oneri gelen satirlar "Sözlüğe Ekle" isaretli gelir.
    durum["_sozluksuz"] = not secim
    durum["_secim_alani"] = None
    return True, None


def kaynak_sozluk_uygula(durum):
    adlar = sorted(set((durum.get("kaynak_sozlukler") or {}).values()))
    try:
        sayfada = kaynak_sayfa.aciklama_sayisi(durum)
    except Exception:               # pylint: disable=broad-except
        sayfada = 0
    ek = ("\nKaynak Tablolar sayfasında %s kolonun açıklaması var; baz sözlük kurulurken kullanılır."
          % _sayi(sayfada)) if sayfada else ""
    if not adlar:
        return ("Kaynak sözlük seçilmedi; %s" % (
            "açıklaması olmayan kolonlar %s adımında tanımlanacak." % akis_atif.adim("sozluk_tanim", durum)
            if sayfada else
            "kolon tanımları %s adımında oluşturulacak." % akis_atif.adim("sozluk_tanim", durum))) + ek
    return "Kaynak sözlükleri kaydedildi: %s" % ", ".join(adlar) + ek


def _tanim_haritasi(sozluk_df):
    """{kolon_adi_buyuk: (aciklama, kategori)} - bos tanimlar atlanir."""
    ad_k = sozluk_calisma.degisken_kolonu_bul(sozluk_df)
    tanim_k = sozluk_calisma.tanim_kolonu_bul(sozluk_df)
    kat_k = sozluk_calisma.kategori_kolonu_bul(sozluk_df)
    harita = {}
    if ad_k is None or tanim_k is None:
        return harita
    for _, r in sozluk_df.iterrows():
        ad = str(r[ad_k]).strip()
        tanim = r[tanim_k]
        if not ad or tanim is None or (isinstance(tanim, float) and np.isnan(tanim)):
            continue
        tanim = str(tanim).strip()
        if not tanim:
            continue
        kat = r[kat_k] if kat_k is not None else None
        kat = "" if kat is None or (isinstance(kat, float) and np.isnan(kat)) \
            else str(kat).strip()
        harita.setdefault(ad.upper(), (tanim, kat))
    return harita


def _turetilmis_tanim(kayit, kaynak_tanim):
    """Kutuk satirindan kolon tanimi. None: kaynakta tanim yok."""
    tablo = str(kayit.get("KAYNAK_TABLO") or "")
    kolon = str(kayit.get("KAYNAK_KOLON") or "")
    tur = str(kayit.get("TUR") or "")
    pencere = str(kayit.get("PENCERE") or "-")
    if tur == "işlem toplama":
        fonk = str(kayit.get("FONKSIYON") or "")
        m = re.search(r"\(([^)]*)\)", fonk)
        fonk_adi = m.group(1) if m else fonk
        if kolon == "(satır sayısı)":
            return "%s tablosundaki kayıt sayısı, %s." % (tablo, pencere)
        if not kaynak_tanim:
            return None
        return "%s — %s, %s (%s.%s)." % (kaynak_tanim.rstrip("."), fonk_adi,
                                         pencere, tablo, kolon)
    if not kaynak_tanim:
        return None
    if tur == "boyut":
        ek = (" (%s tablosundan, %s)" % (tablo, pencere) if pencere != "-"
              else " (%s tablosundan)" % tablo)
        return kaynak_tanim.rstrip(".") + ek + "."
    return kaynak_tanim


def kaynak_sozlugunden_kur(durum, baz, kutuk):
    """Mod B: nihai sozlugu kaynak sozluklerden ve koken kutugunden kurar.

    Her kolon icin kutuk "hangi tablonun hangi kolonundan, hangi
    fonksiyon ve pencereyle" geldigini soyluyor; tanim o tablonun
    sozlugunden okunuyor. Kaynakta tanimi olmayan kolon sozluge
    YAZILMAZ: "Eksik Sözlük Tanımları" adiminda tanimsiz olarak listelenir.
    Doner: (tablo_df, ozet_sozlugu)."""
    esleme = durum.get("kaynak_sozlukler") or {}
    haritalar, okunamayan = {}, []
    for ad in sorted(set(esleme.values())):
        try:
            haritalar[ad] = _tanim_haritasi(_df_oku(ad))
        except Exception as e:
            haritalar[ad] = {}
            okunamayan.append("%s (%s)" % (ad, str(e)[:60]))

    satirlar, gorulen = [], set()
    turetilen = 0
    sayfa_tanim = {}
    for _, k in kutuk.iterrows():
        kolon = str(k.get("KOLON"))
        if kolon in gorulen or kolon not in baz.columns:
            continue
        gorulen.add(kolon)
        tablo = str(k.get("KAYNAK_TABLO") or "")
        kaynak_kolon = str(k.get("KAYNAK_KOLON") or "")
        tanim, kat = haritalar.get(esleme.get(tablo), {}).get(
            kaynak_kolon.upper(), (None, ""))
        # KAYNAK TABLOLAR SAYFASINDAKI ACIKLAMA (elle, sozlukten ya da dil modelinden) once gelir:
        # kullanicinin sayfada gorup duzelttigi metin odur. Kategori sozlukten kalir.
        if tablo not in sayfa_tanim:
            sayfa_tanim[tablo] = kaynak_sayfa.tanim_haritasi(durum, tablo)
        if sayfa_tanim[tablo].get(kaynak_kolon.upper()):
            tanim = sayfa_tanim[tablo][kaynak_kolon.upper()][0]
        aciklama = _turetilmis_tanim(k, tanim)
        if not aciklama:
            continue
        toplama = str(k.get("TUR") or "") == "işlem toplama"
        turetilen += int(toplama)
        satirlar.append({
            "DEGISKEN": kolon,
            "ACIKLAMA": aciklama,
            "KATEGORI": kat or "tanımsız",
            "KAYNAK": "%s.%s" % (tablo, kaynak_kolon),
            "URETIM": ("kaynak sözlükten türetildi" if toplama
                       else "kaynak sözlük"),
        })
    tablo_df = pd.DataFrame(satirlar, columns=[
        "DEGISKEN", "ACIKLAMA", "KATEGORI", "KAYNAK", "URETIM"])
    return tablo_df, {"toplam": int(baz.shape[1]), "tanimli": len(satirlar),
                      "turetilen": turetilen, "okunamayan": okunamayan}


def _mod_b_sozlugu(durum, baz, kutuk, hazir=None):
    """Birlestirmeden sonra Mod B'nin sozluk isi. Doner: rapor metni. hazir: (tablo, ozet) verilirse sozluk
    kutukten kurulmaz, o kullanilir (baz tablo tariften kurulduysa; bkz. fe_agent/baz_tarif.sozluk)."""
    tablo, oz = hazir if hazir is not None else kaynak_sozlugunden_kur(durum, baz, kutuk)
    # BAZ SOZLUK: kaynak sozluklerden kurulan sozluk <EK>_BAZ_SOZLUK veri
    # setine bir kez yazilir.
    hata = amp_mod.baz_sozluk_yaz(durum, tablo)
    if hata:
        raise AdimHatasi("Kaynak sözlüklerden kurulan baz sözlük yazılamadı: %s" % hata)
    durum["sozluk"] = amp_mod.baz_sozluk_adi(durum)
    durum["sozluk_yedek"] = None
    durum.pop("sozlukler", None)
    durum["sozluk_uretim"] = {"kaynak": "kaynak sözlükleri", **oz}
    # Profil + kapsam SIMDI: baz zaten bellekte. Modelleme tanimlari
    # hedef/kimlik adaylarini, sozluk tanimlari tanimsiz listesini
    # buradan okuyor; tablo ikinci kez taranmiyor. Kopyadan ONCE: kopya
    # veri setinin kolon listesine esitleniyor (bkz. sozluk_calisma).
    _kapsam_hesapla(durum, _profil(durum), tablo)
    kopya_not = _calisma_kopyasi_kur(durum, tablo)
    tanimsiz = oz["toplam"] - oz["tanimli"]
    # (Sozluk yukarida veri setine yazildi; yazilamasaydi AdimHatasi atilirdi.)
    metin = ("\n\nDEĞİŞKEN SÖZLÜĞÜ\n"
             "  %s kolonun %s tanesi %s tanımlandı "
             "(%s).\n"
             "  Tablo: %s"
             % (_sayi(oz["toplam"]), _sayi(oz["tanimli"]),
                "kaynak tabloların açıklamalarından" if hazir is not None else "kaynak sözlüklerden",
                ("%s tanesi adımlarda üretilen değişken" if hazir is not None else "%s toplama kolonu türetildi")
                % _sayi(oz["turetilen"]),
                _nerede(durum["sozluk"], None)))
    if tanimsiz:
        metin += ("\n  Kaynağında tanımı olmayan %s kolon %s adımında "
                  "listelenecek." % (_sayi(tanimsiz),
                                     akis_atif.adim("sozluk_tanim", durum)))
    if oz["okunamayan"]:
        metin += "\n\n%s" % _liste("Okunamayan sözlükler:", oz["okunamayan"], 6)
    return metin + kopya_not


# ---------------------------------------------------------------------------
# GIRDI DOGRULAMA  —  tanimsiz kolonlar icin satir satir karar
# ---------------------------------------------------------------------------
# Tanimsiz kolonlarin HEPSI listelenir; sozluk_tanim_plan bu siniri
# kullanmaz. Sabit eski oturumlar ve disaridan cagiranlar icin duruyor.
EN_FAZLA_TANIMSIZ = 200

# Dil modeline TEK cagrida gonderilen kolon sayisi. Kolonlar bu boyda
# gruplara bolunur; bir grup patlarsa yalnizca o grubun kolonlari
# onerisiz kalir, digerleri gelir.
ONERI_GRUP = 25

# Tanim kontrolunde TEK grupta denetlenen kolon sayisi (bkz.
# llm.tanim_kontrol_orkestra: tarayici butun grubu, denetci ve hakem
# yalniz isaretlenenleri gorur).
KONTROL_GRUP = 25
# Ayni anda islenen kontrol grubu sayisi.
KONTROL_PARALEL = 3

# Sozlukte tanimi OLAN kolonlarin kontrolu.
KONTROL_BASLIK = "Düzeltme Önerileri"
KONTROL_BILGI = (
    "Sözlükte tanımı bulunan %s kolonun tanımı birden fazla dil modeliyle "
    "kontrol edilir: hızlı bir model tüm tanımları tarar, sorunlu "
    "gördüklerine ikinci bir model bağımsız bakar, son kararı hakem model "
    "verir. Yalnızca düzeltilmesi önerilen tanımlar listelenir.\n\n"
    "Uygula işaretlediğiniz düzeltmeler sözlüğün çalışma kopyasına yazılır; "
    "girdi sözlüğünüz değişmez. İşaretlemediğiniz tanım olduğu gibi kalır.\n\n"
    "Bir önceki adımda sözlüğe eklediğiniz tanımlar burada yeniden "
    "kontrol edilmez; onları siz onayladınız.")

# Kategorik kolondan modele giden en sik etiket sayisi ve etiket metninin
# kirpildigi uzunluk. Serbest metin tasiyan bir kolonun etiketleri promptu
# sisirir; 40 karakter kolonun ne oldugunu anlamaya yeter.
EN_SIK_ETIKET = 10
EN_UZUN_ETIKET = 40

# Kartin ustunde HER ZAMAN gorunen TEK not satiri: kac kolonun karara
# acildigi, varsayilan islem ve onerilerin dogrulanmamis oldugu.
TANIMSIZ_NOT_KALIP = ("Tanımı bulunmayan %s kolon aşağıda listelendi. Sözlüğe "
                      "eklemediğiniz kolonların veri setinden çıkarılıp "
                      "çıkarılmayacağı %s adımında sorulur. "
                      "Açıklama önerileri dil modeli tarafından üretildi, "
                      "doğrulanmamıştır.")

SOZLUKSUZ_NOT_KALIP = ("Baz sözlük seçilmediği için veri setinin %s kolonunun "
                       "tamamı listelendi. Onaylı tanımı olan kolonlar ondan, "
                       "diğerleri dil modeli önerisiyle dolar; öneri gelen "
                       "satırlar sözlüğe eklenecek şekilde işaretli gelir.")

# Hedef, kimlik ve donem kolonu modelin iskeletidir. Tanimsiz kalirlarsa
# model kartinda "bu kolon neydi" sorusunun cevabi hicbir yerde yazmaz;
# bu yuzden satirlari kilitli isaretli gelir ve aciklama bos birakilamaz.
ZORUNLU_NOT = ("Hedef değişken ve kimlik kolonu sözlükte tanımlı olmak "
               "zorundadır; dönem ve segment kolonu yalnızca seçildiyse. "
               "Bu satırların işareti kaldırılamaz; açıklamaları yazılmadan "
               "devam edilemez.")


def _kolon_ozet_haritasi(profil):
    """{kolon_adi: ozet_kaydi}. Profil bozuksa bos sozluk."""
    harita = {}
    for k in ((profil or {}).get("kolon_ozet") or []):
        if isinstance(k, dict) and k.get("ad") is not None:
            harita[str(k["ad"])] = k
    return harita


def _tekil_tamamla(prof, kolonlar, profil):
    """Karara konu olan kolonlarin tekil deger sayisini profile isler
    (kartta gosteriliyor, dil modeline giden metadata'da da var). Sayi
    veri seti profilinden: tam tablo, kesin."""
    hedef = {str(k) for k in (kolonlar or [])}
    if not hedef:
        return
    kol = profil_mod.kolonlar(prof)
    for k in (profil.get("kolon_ozet") or []):
        if not isinstance(k, dict) or str(k.get("ad")) not in hedef:
            continue
        if k.get("tekil") is not None:
            continue
        kp = kol.get(str(k["ad"]))
        k["tekil"] = int(kp["tekil"]) if kp is not None else None


def _etiket_kirp(deger):
    """Modele giden etiket metni. Uzun etiket promptu sisirir."""
    metin = str(deger).strip()
    if len(metin) > EN_UZUN_ETIKET:
        return metin[:EN_UZUN_ETIKET - 1] + "…"
    return metin


def _sayisal_ozet(kp):
    """Sayisal kolondan min / maks / ceyrekler (profilin kesin
    kantilleri). TEK TEK DEGER DONMEZ."""
    q = kp.get("kantiller")
    if not q:
        return {}
    try:
        q = [float(x) for x in q]
    except (TypeError, ValueError):
        return {}
    return {"min": round(q[0], 4),
            "maks": round(q[4], 4),
            "ceyrekler": [round(x, 4) for x in q[1:4]]}


def _tarih_ozet(kp):
    """Tarih kolonundan YALNIZ min/maks. Ceyrek de ornek de gitmez:
    bir tarih kolonunun ne oldugunu anlamak icin araligi yeter."""
    if kp.get("min") is None:
        return {}
    return {"min": str(kp["min"])[:19], "maks": str(kp["max"])[:19]}


def _kategorik_ozet(kp, satir):
    """Kategorik kolondan en sik EN_SIK_ETIKET etiket ve orani.

    ETIKETLER BILEREK GIDIYOR: bir kategorik kolonun ne oldugu ancak
    etiketlerinden anlasilir ("A/B/C" ile "EVET/HAYIR" ayni istatistigi
    verir, ayni anlami vermez). Giden sey yine de ham satir degil,
    sayimdan turetilmis bir dagilimdir.

    Kimlik benzeri, kisisel veri ya da uzun metin tasiyan kolonda HIC
    etiket gonderilmez. Bu kapi sozluk.ornek_guvenli_profil'de (ayni
    kurallar sozluk._ornek_guvenli_mi'de) duruyor."""
    guvenli, neden = sozluk_mod.ornek_guvenli_profil(kp, satir)
    if not guvenli:
        return {"not": neden}
    toplam = max(int(satir or 0), 1)
    return {"en_sik": [[_etiket_kirp(etiket), round(float(adet) / toplam, 4)]
                       for etiket, adet in
                       (kp.get("ust_degerler") or [])[:EN_SIK_ETIKET]]}


def _oneri_profilleri(prof, kolonlar, profil):
    """Dil modeline gidecek TURETILMIS ozetler - veri seti profilinden.

    Tablo OKUNMAZ; her sayi profil isinin tam tablodan cikardigi kesin
    sayilardir. Yalnizca sozlukte tanimi bulunmayan kolonlar icin."""
    ozet = _kolon_ozet_haritasi(profil)
    kol = profil_mod.kolonlar(prof)
    satir = int((prof or {}).get("satir") or 0)
    kayitlar = []
    for ad in kolonlar:
        k = ozet.get(ad) or {}
        tip = k.get("tip") or ""
        try:
            oran = float(k.get("null_oran") or 0.0)
        except (TypeError, ValueError):
            oran = 0.0
        tekil = k.get("tekil")
        kayit = {"ad": ad, "tip": tip, "null_oran": round(oran, 4),
                 "tekil": 0 if tekil is None else int(tekil), "satir": satir}

        kp = kol.get(ad)
        if kp is not None:
            if tip == "sayısal":
                kayit.update(_sayisal_ozet(kp))
            elif tip == "tarih":
                kayit.update(_tarih_ozet(kp))
            else:
                kayit.update(_kategorik_ozet(kp, satir))

        kayit["dagilim"] = _dagilim_metni(kayit)
        kayitlar.append(kayit)
    return kayitlar


def _dagilim_metni(kayit):
    """Turetilmis ozetin prompta yazilan hali.

    llm.sozluk_aciklama_uret profilden yalnizca `dagilim` (ya da `not`)
    alanini prompta yazar; ozet modele bu alandan ulasir. Icinde ham satir yok: sayisalda min/maks/ceyrek,
    kategorikte en sik etiket oranlari, tarihte aralik."""
    if kayit.get("ceyrekler"):
        q = kayit["ceyrekler"]
        return ("min %s · q1 %s · medyan %s · q3 %s · maks %s"
                % (kayit.get("min"), q[0], q[1], q[2], kayit.get("maks")))
    if kayit.get("en_sik"):
        return " · ".join("%s %%%s" % (etiket, round(oran * 100, 1))
                          for etiket, oran in kayit["en_sik"])
    if kayit.get("min") is not None:
        return "min %s · maks %s" % (kayit.get("min"), kayit.get("maks"))
    return ""


def _aciklama_baglami(durum):
    """Aciklama onerisine giden baglam: veri setinin adi ve kurumun
    sozlugundeki tanimli kolonlar (llm.benzer_ornekler bunlardan adi
    benzeyenleri secer). Sozluk yoksa / okunamazsa yalnizca ad.
    Ham veri gitmez; yalnizca sozlukteki aciklama metinleri."""
    baglam = {"veri_seti": durum.get("veri_seti") or "", "tanimlar": {},
              # Modelleme tanimlarinda secilen roller (kimlik, hedef ...).
              "roller": _zorunlu_etiketler(durum)}
    try:
        # AMP_SOZLUK (calisma kopyasi); kullanicinin sozlugu secimden
        # sonra okunmaz.
        baglam["tanimlar"] = _sozluk_tanimlari(sozluk_oku(durum))
    except Exception:
        pass
    # YAZIM TARZI kurumun sozlugundeki tanimlardan; ONAYLI TANIMLAR proje
    # genelindeki tanim hafizasindan (yalniz kullanicinin onayladiklari).
    baglam["tarz"] = llm_mod.yazim_tarzi(baglam["tanimlar"])
    try:
        baglam["hafiza"] = tanim_hafiza.tanimlar(amp_klasor_adi(durum))
    except Exception:
        baglam["hafiza"] = {}
    # KISALTMALAR: kesin (bu sozlukten daha once okunanlar) ve tahmini
    # (sozluk istatistigi, baska calismalar). Burada yalniz kayitli okuma
    # sonuclari kullanilir; dil modeli cagrilmaz.
    try:
        kaynak = dict(baglam["hafiza"])
        kaynak.update(baglam["tanimlar"])
        adlar = _veri_kolonlari(durum)
        kume = set(adlar)
        okunacak = {ad: t for ad, t in kaynak.items()
                    if (not kume or ad in kume) and str(t or "").strip()}
        baglam["kisaltmalar"], baglam["kisaltmalar_tahmini"] = \
            kisaltma_okuma.baglam_kisaltmalari(okunacak)
    except Exception:
        baglam["kisaltmalar"], baglam["kisaltmalar_tahmini"] = {}, {}
    # ONAYLI PARCA HAFIZASI KESIN: onceki calismalarda Ad Parcalari'nda
    # (01.2.4.2) onaylanan parca anlamlari ve eski onayli kisaltmalar.
    # Sozlukten okunanin ustune yazar; bu calismanin Ad Parcalari onayi
    # (asagida) hepsinin ustundedir. Baska anlamda kullanildigi not edilen
    # parca asagidaki DIKKAT bloguna gider.
    hafiza_parca = hafiza_parca_anlamlari()
    baglam["hafiza_parcalari"] = sorted(hafiza_parca)
    if hafiza_parca:
        baglam["kisaltmalar"] = dict(baglam["kisaltmalar"], **hafiza_parca)
        baglam["kisaltmalar_tahmini"] = {
            k: v for k, v in baglam["kisaltmalar_tahmini"].items() if k not in hafiza_parca}
    # Ad Parcalari'nda (01.2.4.2) onaylanan anlamlar KESIN.
    onayli = _onayli_anlamlar(durum)
    if onayli:
        baglam["kisaltmalar"] = dict(baglam["kisaltmalar"], **onayli)
        baglam["kisaltmalar_tahmini"] = {
            k: v for k, v in baglam["kisaltmalar_tahmini"].items() if k not in onayli}
    # YANLIS KISALTMA NOTU: hafizada genel anlamiyla duran ama bir veri
    # setinde baska anlamda kullanilmis kisaltma kesin degil DIKKAT olarak
    # gider (bu calismada Ad Parcalari'nda karar verildiyse o karar kesindir).
    try:
        notlar = kisaltma_mod.onayli_notlar()
    except Exception:
        notlar = {}
    dikkat = {}
    for k, (y, a) in notlar.items():
        if onayli and k in onayli:
            continue
        genel = baglam["kisaltmalar"].pop(k, None) or onayli_hafiza_anlami(k)
        dikkat[k] = ("genel anlamı '%s'; bir veri setinde '%s' anlamında kullanıldı "
                     "(yerine %s önerildi). Hangisi olduğunu kolon adı ve "
                     "örneklerden doğrula." % (genel or "?", a, y))
    baglam["kisaltmalar_dikkat"] = dikkat
    # DONEM PARCALARI KESIN: onayli donem kaliplari kolonun kendi
    # sayilariyla (bu calismanin Donem Bilgisi ya da hafiza).
    try:
        baglam["donem_parcalari"], baglam["donem_kaliplari"], baglam["donem_dikkat"] = \
            kolon_donem_parcalari(durum, _veri_kolonlari(durum))
    except Exception:
        baglam["donem_parcalari"], baglam["donem_kaliplari"], baglam["donem_dikkat"] = {}, {}, {}
    return baglam


def _kesin_parcalar(baglam, ad):
    """Kolon adinda gecen kesin anlamli parcalar [(bicim, anlam)]: istemle
    ayni eslestirme (llm._baglamli_govde)."""
    try:
        return list(kisaltma_mod.ad_anlamlari(llm_mod._normalize_ad_parcali(ad),
                                              baglam.get("kisaltmalar") or {}))
    except Exception:
        return []


def oneri_imzalari(baglam, adlar):
    """{kolon: imza}: kolona giden kesin parca, dikkat ve donem anlamlarinin
    ozeti. Hicbiri yoksa bos (onceki oneriler gecerli kalir)."""
    import hashlib
    donem = baglam.get("donem_parcalari") or {}
    dikkat = baglam.get("kisaltmalar_dikkat") or {}
    cikti = {}
    for a in adlar or ():
        ogeler = sorted(_kesin_parcalar(baglam, a))
        try:
            ogeler += sorted(("dikkat",) + tuple(x) for x in
                             kisaltma_mod.ad_anlamlari(llm_mod._normalize_ad_parcali(a), dikkat))
        except Exception:
            pass
        ogeler += [("donem", d, m) for d, m in (donem.get(a) or ())]
        ogeler += [("donem_dikkat", d, m) for d, m in ((baglam.get("donem_dikkat") or {}).get(a) or ())]
        cikti[a] = hashlib.md5(json.dumps(ogeler, ensure_ascii=False).encode("utf-8")).hexdigest()[:16] \
            if ogeler else ""
    return cikti


def tanim_hafiza_ozeti(baglam, adlar):
    """01.2.3 kartinin ust satiri icin: listelenen kolonlarin adlarinda gecen
    kesin parca anlamlari ve donem kaliplari sayisi."""
    parcalar, kalip = set(), set()
    haf = set(baglam.get("hafiza_parcalari") or ())
    donem = baglam.get("donem_parcalari") or {}
    dk = baglam.get("donem_kaliplari") or {}
    for a in adlar or ():
        for bicim, _an in _kesin_parcalar(baglam, a):
            # Yalniz hafizadan gelenler (sozlukten okunan sayilmaz).
            if str(bicim).upper() in haf or all(x in haf for x in str(bicim).upper().split("_")):
                parcalar.add(bicim)
        kalip.update(dk.get(a) or ())
    return {"parca": len(parcalar), "donem": len(kalip),
            "donem_kolon": sum(1 for a in adlar or () if donem.get(a))}


def _tanim_hafiza_cumlesi(oz):
    """01.2.3 kartinin notuna eklenen cumle: dil modeline kesin bilgi olarak
    giden hafiza (yoksa bos)."""
    oz = oz if isinstance(oz, dict) else {}
    p, d = int(oz.get("parca") or 0), int(oz.get("donem") or 0)
    parcalar = []
    if p:
        parcalar.append("%s parça anlamı" % _sayi(p))
    if d:
        parcalar.append("%s dönem kalıbı" % _sayi(d))
    if not parcalar:
        return ""
    return (" Tanımlar yazılırken hafızadaki onaylı %s dil modeline kesin "
            "bilgi olarak verildi." % " ve ".join(parcalar))


def hafiza_parca_anlamlari():
    """{PARCA: anlam}: hafizadaki onayli parca anlamlari (onceki
    calismalarin Ad Parcalari onaylari, eski onayli kisaltmalar, rakamsiz
    donem parcalari). Ek turundeki parcanin anlami nasil okunacagiyla."""
    try:
        haf = parca_mod.hafiza()
    except Exception:
        return {}
    cikti = {}
    for k, v in (haf or {}).items():
        an = str((v or {}).get("anlam") or "").strip() if isinstance(v, dict) else ""
        if not an:
            continue
        if (v.get("tur") or "") == "ek" or "[" in an:
            an = "%s (ek: [parça] yerine yanındaki parçanın anlamı gelir)" % an
        cikti[str(k).upper()] = an
    return cikti


def onayli_hafiza_anlami(kisa):
    try:
        return kisaltma_mod.onaylilar().get(kisa, "")
    except Exception:
        return ""


def _kalici_kisaltma_ogren(durum):
    """KENDINI GELISTIRME: bu veri setinin sozlugunden okunan anlamlar
    (tek anlamli kisaltmalar) ogrenilmis bilgiye yazilir
    (KISALTMA_OGRENILEN.json; onaysiz). Sonraki calismalarda sozlugun
    aciklamadigi parcalar icin tahmini kaynak olur. Hata akisi durdurmaz."""
    try:
        kolonlar, adlar = _kisaltma_girdisi(durum)
        kayit = {}
        for s in kisaltma_okuma.tablo(kolonlar, adlar)["satirlar"]:
            if s["bolum"] != "sozluk" or not s["anlam"]:
                continue
            for k in s["kisaltmalar"]:
                if not s["cok_anlamli"].get(k["kisaltma"]):
                    kayit[k["kisaltma"]] = {"anlam": s["anlam"], "kolon": k["kolon"],
                                            "kaynak": "sozluk"}
        kisaltma_mod.ogrenilenleri_kaydet(kayit, durum.get("veri_seti") or "")
    except Exception:
        pass


def _kisaltma_kaynagi(durum):
    """Kisaltma cikariminin kaynagi: sozlugun CALISMA KOPYASI (bir onceki
    adimda eklenenler dahil) + onayli tanim hafizasi."""
    kaynak = {}
    try:
        kaynak.update(tanim_hafiza.tanimlar(amp_klasor_adi(durum)))
    except Exception:
        pass
    try:
        kaynak.update(_sozluk_tanimlari(sozluk_oku(durum)))
    except Exception:
        pass
    # Veri setinin TANIMSIZ kolonlari da (bos tanimla).
    try:
        for k in (_profil(durum).get("kolonlar") or []):
            kaynak.setdefault(str(k.get("ad")), "")
    except Exception:
        pass
    return kaynak


def _veri_kolonlari(durum):
    try:
        return [str(k.get("ad")) for k in (_profil(durum).get("kolonlar") or [])]
    except Exception:
        return []


def _kisaltma_girdisi(durum):
    """Okumaya giden {kolon: tanim} (yalniz bu veri setinin tanimli
    kolonlari, HEPSI) ve veri setinin butun kolon adlari."""
    adlar = _veri_kolonlari(durum)
    kume = set(adlar)
    kolonlar = {ad: t for ad, t in _kisaltma_kaynagi(durum).items()
                if (not kume or ad in kume) and str(t or "").strip()}
    return kolonlar, adlar


# ---------------------------------------------------------------------------
# 01.2.4.4 KOLON ADLARI (yalniz kod): yeni ad onayli ad parcalarinin
# standart yazilislariyla, AD STANDARDI'ndaki yer sirasina gore kurulur.
# Onay aile duzeyinde (adi yalniz sayilarla ayrilan kolonlar tek satir):
# yeni ad ya da eski ad kalsin. Yeni adlar yalniz AMP kopyalarinda gecerli.
# ---------------------------------------------------------------------------
KOLON_AD_BASLIK = ADIM_ADI["kolon_ad"]
KOLON_AD_BILGI = (
    "Yeni adları kod kurar: her parça {parca}'nda onaylanan standart "
    "yazılışını alır, parçalar Ad Standardı'ndaki yer sırasına dizilir (aynı "
    "yerdekiler adda geçtikleri sırayla). Sayılı zaman parçaları (30D, "
    "H00_06) yazıldığı gibi kalır, yeri Zaman'dır. Harfler büyük, ayraç alt "
    "çizgidir.\n\n"
    "Ad Standardı: yerlerin sırası. Değiştirince bütün adlar yeniden kurulur; "
    "onaylayınca proje hafızasına yazılır ve sonraki çalışmalarda varsayılan "
    "olur.\n\n"
    "Dönem Yazılışları: Dönem Bilgisi'nde onaylanan kalıpların yeni "
    "addaki yazılışı (ör. [sayı]D için L[sayı]D: 30D yeni adda L30D). "
    "Değiştirince adlar hemen yeniden kurulur; boş bırakılırsa kalıp aynen "
    "kalır. Onaylayınca hafızaya yazılır, sonraki çalışmalarda dolu gelir.\n\n"
    "Son Kontrol: Parça Türleri: parçanın türü (konu, ölçü, istatistik "
    "gibi) yeni addaki yerini belirler ve {parca}'nda seçilmez. Adlar "
    "kurulunca dil modeli her parçanın türünü yeni addaki yerine ve Kolon "
    "Kartları'nda onaylanan açıklamaya bakarak denetler; açıkça yanlış olanı "
    "düzeltir, adlar düzeltilmiş türle kurulur. Uymayan düzeltmeyi "
    "değiştirebilir, başka bir parçanın türünü de değiştirebilirsiniz. Bu "
    "kontrol bitmeden onaylanmaz; onayda türler proje hafızasına yazılır.\n\n"
    "Ada Eklenecek Parçalar: Kolon Kartları'nda açıklamada olup adda karşılığı "
    "olmayan kısa bilgiler (ör. adda PER_DAY «günlük» var, açıklama «günlük "
    "ortalama» diyor). Her biri için kısaltmayı (önce onaylı ad parçalarından, "
    "yoksa dil modelinin önerisi) kontrol edip «Ekle» ya da «Ekleme» seçin ve "
    "onaylayın; eklenen kısaltma o bilginin geçtiği bütün kolonların adına, Ad "
    "Standardı'ndaki yerine yazılır.\n\n"
    "Satırlar ailedir: adı yalnız sayılarla ayrılan kolonlar (TXN_30D_CNT, "
    "TXN_90D_CNT) tek satırda onaylanır. Her ailede «Yeni Ad» ya da «Eski Ad "
    "Kalsın» seçilip onaylanır.\n\n"
    "Yeni adlar YALNIZ platformun kopyalarında geçerli olur: UPDT veri ve "
    "UPDT sözlük. Girdi veri setiniz ve sözlüğünüz değişmez; eski ad ile yeni "
    "ad UPDT sözlüğün Eski Ad kolonunda durur. Hedef, "
    "kimlik, dönem ve segment kolonları ve süreç dışı kolonlar yeniden "
    "adlandırılmaz.")
KOLON_AD_DUGME = {"bos": "Kolon Adlarını Onayla ve Devam Et"}


# DONEM YAZILISLARI: onayli donem kaliplarinin yeni adda yazilisi (ör.
# <N>D -> L<N>D: 30D yeni adda L30D). Burada (01.2.4.4) verilir, adlar
# hemen onunla kurulur; onayda proje hafizasina yazilir. Yazilis yoksa
# kalip aynen kalir. Kaynak sirasi: kartin gonderdigi, bu calismanin
# onceki karari, hafiza.
def _donem_kaliplari(durum):
    """Onayli donem kaliplari (yer tutuculu; gruptan ayrilan tek degerler
    haric)."""
    return [k for k in sorted(durum.get("donem_bilgisi") or {})
            if "<N" in k and donem_mod.kalip_deseni(k) is not None]


def _donem_kalip_gorunur(kalip):
    """Kalip ekrandaki gibi: <N2> "[2 haneli sayı]", <N> ve <NN> "[sayı]";
    birden cok sayi varsa numarali ("[sayı 1]D_[sayı 2]D")."""
    k = str(kalip or "")
    adet = len(re.findall(r"<N\d>|<NN?>", k))
    sayac = [0]

    def yaz(m):
        sayac[0] += 1
        no = " %d" % sayac[0] if adet > 1 else ""
        return "[%s haneli sayı%s]" % (m.group(1), no) if m.group(1) else "[sayı%s]" % no
    return re.sub(r"<N(\d)>|<NN?>", yaz, k)


def _donem_yazilis_karari(x):
    """Kartin gonderdigi {kalip: yazilis} (ic bicim, buyuk harf)."""
    if not isinstance(x, dict):
        return {}
    return {str(k).strip(): re.sub(r"\s+", "", str(v or "")).upper()
            for k, v in x.items() if str(k).strip()}


def _kolon_donem_turleri(durum):
    """{kolon: {deger: tur}} birimli donem parcalarinin kolondaki anlam turu
    ("" belirsiz). Kaynak 01.2.4.3'un onayi (kolonun turleri); onay yoksa
    (adim atlandi) sozluk tanimindaki ifadeden (kod)."""
    onay = aciklama_onayi(durum)
    cikti = {}
    if onay:
        for kolon, o in onay.items():
            if isinstance(o, dict) and isinstance(o.get("donem_turleri"), list):
                cikti[kolon] = {str(x.get("deger")): str(x.get("tur") or "")
                                for x in o["donem_turleri"] if isinstance(x, dict)}
        return cikti
    bilgi = durum.get("donem_bilgisi") if isinstance(durum.get("donem_bilgisi"), dict) else {}
    birimli = {k: (donem_mod.kalip_deseni(k), donem_tur.birim_anlami(a))
               for k, a in bilgi.items() if donem_tur.birimli_mi(k)}
    if not birimli:
        return {}
    try:
        tanimlar = sozluk_calisma.tanimlar_tam(durum) or _sozluk_tanimlari(sozluk_oku(durum))
    except Exception:
        tanimlar = {}
    for ad in _veri_kolonlari(durum):
        for p_ in parca_mod.toklar(ad):
            for k, (r_, birim) in birimli.items():
                if r_ is not None and r_.match(p_):
                    cikti.setdefault(ad, {})[p_] = donem_tur.metinden_tur(
                        str(tanimlar.get(ad) or ""), donem_tur.deger_sayisi(k, p_), birim) or ""
                    break
    return cikti


def _donem_yazilis_satirlari(durum, secim=None):
    """[{"kalip", "yazilis", "hata", "ornek", "ornek_yeni", "kolon"}]: kolon
    adlarinda gecen her onayli donem kalibi. ornek adlarda ilk gecen deger;
    iki parcali kalip yan yana iki parcayla aranir."""
    kaliplar = _donem_kaliplari(durum)
    if not kaliplar:
        return []
    if secim is None:
        onceki = durum.get("_kolon_ad_karari") if isinstance(durum.get("_kolon_ad_karari"), dict) else {}
        secim = onceki.get("donem_yazilis") if isinstance(onceki.get("donem_yazilis"), dict) else None
    haf = donem_mod.hafiza_ad()
    desen = {k: donem_mod.kalip_deseni(k) for k in kaliplar}
    ikili = {k for k in kaliplar if "_" in k}
    ornek, sayi = {}, Counter()
    # Kalibin gectigi kolonlar ve degerleri (ornek kolonlar icin, en cok
    # DONEM_YAZILIS_ADAY_ADET).
    adaylar = {}
    korunan = _korunan_kolonlar(durum)
    haric = set(map(str, durum.get("haric_kolonlar") or []))
    # Kolonun TEK parcali kaliplara bakilacak parcalari: iki parcali kalibin
    # (3D_6D, 3D_X2) parcalari bunlarda yok.
    tekli = []
    for ad in _veri_kolonlari(durum):
        if ad in korunan or ad in haric:
            continue
        t = parca_mod.toklar(ad)
        gorulen = set()
        ikide = set()
        for i in range(len(t) - 1):
            m = t[i] + "_" + t[i + 1]
            for k in ikili:
                if desen[k].match(m):
                    if k not in gorulen and len(adaylar.setdefault(k, [])) < DONEM_YAZILIS_ADAY_ADET:
                        adaylar[k].append((ad, m))
                    gorulen.add(k)
                    ikide.update((i, i + 1))
                    ornek.setdefault(k, m)
        for i, p in enumerate(t):
            if i in ikide:
                continue
            for k in kaliplar:
                if k not in ikili and desen[k].match(p):
                    if k not in gorulen and len(adaylar.setdefault(k, [])) < DONEM_YAZILIS_ADAY_ADET:
                        adaylar[k].append((ad, p))
                    gorulen.add(k)
                    ornek.setdefault(k, p)
        sayi.update(gorulen)
        tekli.append((ad, [p for i, p in enumerate(t) if i not in ikide]))
    cikti = []
    # YAZILISTA OLMAYAN BILGI: onayli anlamdaki yon (son, önce, sonra)
    # kalibin yazilisinda yoksa ve kullanici ya da hafiza bir yazilis
    # vermediyse yeni adda yazilis ONERILIR (dolu gelir, degistirilebilir).
    yon = yon_bilgisi()
    anlamlar = durum.get("donem_bilgisi") if isinstance(durum.get("donem_bilgisi"), dict) else {}
    # BIRIMLI KALIPLAR (<N>D): kalip x anlam turu satirlari; her kolon kendi
    # turunun yazilisiyla adlanir. Turu belirsiz kolonlarin satiri salt
    # okunur (donem kismi aynen kalir).
    kolon_tur = _kolon_donem_turleri(durum)
    turler_ozel = durum.get("donem_anlam_turleri") if isinstance(
        durum.get("donem_anlam_turleri"), dict) else {}
    haf_t = donem_tur.hafiza_turleri()
    for k in kaliplar:
        if not sayi.get(k) or not donem_tur.birimli_mi(k):
            continue
        birim = donem_tur.birim_anlami(anlamlar.get(k))
        ozel = {t: x for t, x in (turler_ozel.get(k) or {}).items()
                if t not in donem_tur.SABIT_KODLAR and isinstance(x, dict)}
        tanim = {x["tur"]: x for x in donem_tur.kalip_turleri(
            k, birim, ozel=ozel, haf=haf_t, haf_anlam=str(donem_mod.hafiza().get(k) or ""),
            haf_ad=str(haf.get(k) or ""))}
        say, orn, ady = Counter(), {}, {}
        # Turu kolon kolon say (butun kolonlar; aday listesi sinirli). Iki
        # parcali kalibin parcasi (3D_6D'deki 3D) burada sayilmaz: o kolonun
        # donemi iki parcali kalibin yazilisiyla adlanir; sayilsaydi turu
        # olmadigi icin "Belirsiz" satirina duserdi.
        for ad, parcalar in tekli:
            for p_ in parcalar:
                if desen[k].match(p_):
                    t_ = (kolon_tur.get(ad) or {}).get(p_, "") or donem_tur.BELIRSIZ
                    say[t_] += 1
                    orn.setdefault(t_, p_)
                    if len(ady.setdefault(t_, [])) < DONEM_YAZILIS_ADAY_ADET:
                        ady[t_].append((ad, p_))
                    break
        sira_t = [t_ for t_ in tanim if say.get(t_)] + ([donem_tur.BELIRSIZ]
                                                        if say.get(donem_tur.BELIRSIZ) else [])
        yazilislar_k = {}
        for t_ in sira_t:
            anahtar = "%s|%s" % (k, t_)
            o = orn.get(t_, "")
            if t_ == donem_tur.BELIRSIZ:
                cikti.append({"kalip": k, "anahtar": anahtar, "tur": t_, "tur_ad": "Belirsiz",
                              "tur_anlam": birim, "tur_kapsam": "yönü ve kapsamı belirlenmedi",
                              "tur_yon": "", "tur_bicim": "",
                              "belirsiz": True, "yazilis": "", "hata": "",
                              "ornek": o, "ornek_yeni": o, "kolon": say[t_],
                              "_adaylar": ady.get(t_, []), "anlam": birim, "yon_eksik": [],
                              "oneri": "", "oneri_dolu": False})
                continue
            secildi = secim is not None and anahtar in secim
            v = (secim or {}).get(anahtar) if secildi else tanim[t_]["yazilis"]
            v = re.sub(r"\s+", "", str(v or "")).upper()
            h = donem_mod.ad_sablonu_hatasi(k, v)
            yazilislar_k[t_] = v
            if not h:
                h = donem_tur.yazilis_birimli_hatasi(k, v)
            if not h:
                h = donem_tur.yazilis_cakismasi(k, yazilislar_k, t_)
            cikti.append({"kalip": k, "anahtar": anahtar, "tur": t_,
                          "tur_ad": tanim[t_]["ad"], "tur_anlam": tanim[t_]["anlam"],
                          "tur_kapsam": tanim[t_].get("kapsam") or "",
                          "tur_yon": tanim[t_].get("yon") or "",
                          "tur_bicim": tanim[t_].get("bicim") or "",
                          "belirsiz": False, "yazilis": v, "hata": h, "ornek": o,
                          "ornek_yeni": donem_mod.ad_sablonu_doldur(k, v, o) if v and not h and o else o,
                          "kolon": say[t_], "_adaylar": ady.get(t_, []),
                          "anlam": tanim[t_]["anlam"], "yon_eksik": [], "oneri": "",
                          "oneri_dolu": False})
    for k in kaliplar:
        if not sayi.get(k) or donem_tur.birimli_mi(k):
            continue
        secildi = secim is not None and k in secim
        v = (secim or {}).get(k) if secildi else haf.get(k)
        v = re.sub(r"\s+", "", str(v or "")).upper()
        eksik = yazilista_yok(k, anlamlar.get(k), yon)
        oneri = yazilis_onerisi(k, anlamlar.get(k), yon) if eksik else ""
        oneri_dolu = bool(not secildi and not v and oneri)
        if oneri_dolu:
            v = oneri
        h = donem_mod.ad_sablonu_hatasi(k, v)
        o = ornek.get(k, "")
        cikti.append({"kalip": k, "anahtar": k, "yazilis": v, "hata": h, "ornek": o,
                      "ornek_yeni": donem_mod.ad_sablonu_doldur(k, v, o) if v and not h and o else o,
                      "kolon": sayi[k], "_adaylar": adaylar.get(k, []),
                      "anlam": str(anlamlar.get(k) or ""),
                      "yon_eksik": [{"sozcuk": w, "tur": t, "harfler": yon["harfler"].get(t) or []}
                                    for w, t in eksik],
                      "oneri": oneri, "oneri_dolu": oneri_dolu})
    return cikti


DONEM_YAZILIS_ADAY_ADET = 200
DONEM_YAZILIS_ORNEK_ADET = 3


def _donem_yazilis_ornekleri(satirlar, aileler, durum):
    """Her donem yazilisi satirina ornek kolonlar: [[eski ad, deger, yeni ad,
    aciklama]] (en cok 3; once aciklamasi olan ve degeri farkli olanlar).
    Yeni ad bu kartin kurdugu ad (yazilis, standart sira, eklenecekler
    uygulanmis); aciklama 01.2.4.3'te onaylanan (yoksa sozlugun calisma
    kopyasindaki). Satirdaki ic "_adaylar" alani kalkar."""
    yeni = {e: y for kol in aileler.values() for e, y in kol}
    onay = aciklama_onayi(durum)
    tanim = None
    for x in satirlar:
        ad_dg = x.pop("_adaylar", [])
        if tanim is None and any(not (isinstance(onay.get(a), dict) and onay[a].get("son")) for a, _d in ad_dg):
            try:
                tanim = sozluk_calisma.tanimlar_tam(durum) or {}
            except Exception:
                tanim = {}
        liste = []
        for a, dg in ad_dg:
            o = onay.get(a) if isinstance(onay.get(a), dict) else {}
            ac = re.sub(r"\s+", " ", str(o.get("son") or (tanim or {}).get(a) or "")).strip()[:300]
            liste.append((a, dg, ac))
        x["ornekler"] = [[a, dg, yeni.get(a, a), ac] for a, dg, ac in _kosul_ornekleri(
            liste, DONEM_YAZILIS_ORNEK_ADET)]
    return satirlar


def _donem_ad_yazilislari(satirlar):
    """[(kalip, sablon)]: gecerli yazilisi olan kaliplar (adlari kurmak
    icin). Birimli kalipin satirlari burada degil: kolon basina (bkz.
    _kolon_yazilislari)."""
    return [(x["kalip"], x["yazilis"]) for x in satirlar
            if x["yazilis"] and not x["hata"] and not x.get("tur")]


def _kolon_yazilislari(durum, satirlar):
    """{kolon: [(deger, yeni yazilis)]}: birimli donem parcalari kolonun
    kendi turunun yazilisiyla (turu belirsiz ya da yazilisi gecersiz
    parca aynen). Kalibin genel kuralindan once uygulanir."""
    tur_yaz = {(x["kalip"], x["tur"]): x for x in satirlar if x.get("tur")}
    if not tur_yaz:
        return {}
    kolon_tur = _kolon_donem_turleri(durum)
    # Ayri yazilis (D<N>) ailesinden (<N>D) once denenir: aile deseni butun
    # yazilislara uyar.
    birimli = sorted({x["kalip"] for x in tur_yaz.values()},
                     key=lambda k: (donem_mod.aile_mi(k), k))
    desen = {k: donem_mod.kalip_deseni(k) for k in birimli}
    cikti = {}
    for ad in _veri_kolonlari(durum):
        for p_ in parca_mod.toklar(ad):
            for k in birimli:
                if desen[k] is None or not desen[k].match(p_):
                    continue
                t_ = (kolon_tur.get(ad) or {}).get(p_, "") or donem_tur.BELIRSIZ
                x = tur_yaz.get((k, t_))
                yeni = p_
                if x and x["yazilis"] and not x["hata"]:
                    yeni = donem_mod.ad_sablonu_doldur(k, x["yazilis"], p_)
                cikti.setdefault(ad, []).append((p_, yeni))
                break
    return cikti


# ADA EKLENECEK PARCALAR: Kolon Kartlari'nda dil modelinin buldugu,
# aciklamada olup adda ve kartta karsiligi olmayan kisa bilgi (PER_DAY
# "gunluk", aciklama "gunluk ortalama": ortalama). Burada kisaltmasiyla
# onaylanir ve ailenin butun kolonlarinin adina, Ad Standardi'ndaki yerine
# eklenir.
AD_EK_TUR_AD = {k: e for k, e, _c in parca_mod.TURLER}


def _ad_ek_anahtari(tur, anlam):
    return "%s|%s" % (tur, anlam)


def _anlam_sade(metin):
    m = str(metin or "").replace("I", "ı").replace("İ", "i").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]", " ", m)).strip()


def _ada_eklenecekler(durum):
    """Kolon Kartlari'nda onaylanan aciklamalarin ada eklenecek bilgileri:
    {anahtar: {"anlam", "tur", "kolonlar": [eski ad]}} (veri setindeki
    kolon sirasiyla; rol ve surec disi kolonlar haric)."""
    onay = aciklama_onayi(durum)
    if not onay:
        return {}
    korunan = _korunan_kolonlar(durum)
    haric = set(map(str, durum.get("haric_kolonlar") or []))
    cikti = {}
    for kolon in _veri_kolonlari(durum):
        if kolon in korunan or kolon in haric:
            continue
        for e in (onay.get(kolon) or {}).get("ad_eksik") or []:
            if not isinstance(e, dict) or not e.get("anlam") or not e.get("tur"):
                continue
            a = _ad_ek_anahtari(e["tur"], e["anlam"])
            cikti.setdefault(a, {"anlam": str(e["anlam"]), "tur": str(e["tur"]),
                                 "kolonlar": []})["kolonlar"].append(kolon)
    return cikti


def _ad_ek_bilinen(anlam, tur, kaynaklar):
    """Anlamin bilinen kisaltmasi: kaynaklar [(ad, {parca: {"anlam",
    "tur", "standart"}})] sirasiyla; ayni turdeki parca once. Doner:
    (kisaltma, kaynak) ya da ("", "")."""
    hedef = _anlam_sade(anlam)
    for kaynak, bilgi in kaynaklar:
        adaylar = []
        for p, o in (bilgi or {}).items():
            if not isinstance(o, dict) or _anlam_sade(o.get("anlam")) != hedef:
                continue
            k = str(o.get("standart") or p).upper()
            if parca_mod.STANDART_DESEN.match(k):
                adaylar.append((o.get("tur") != tur, k))
        if adaylar:
            return sorted(adaylar)[0][1], kaynak
    return "", ""


def _ad_ek_kaynaklari(durum):
    bilgi = durum.get("parca_bilgisi") if isinstance(durum.get("parca_bilgisi"), dict) else {}
    try:
        hafiza = parca_mod.hafiza()
    except Exception:
        hafiza = {}
    return [("parca", bilgi), ("hafiza", hafiza)]


def _ad_ek_onerileri(durum):
    """Bilinen kisaltmasi olmayan anlamlar icin dil modelinin onerisi (kart
    acilirken bir kez; durum["_ad_ek_oneri"]: {anahtar: kisaltma})."""
    ekler = _ada_eklenecekler(durum)
    if not ekler:
        return
    onbellek = durum.setdefault("_ad_ek_oneri", {})
    kaynaklar = _ad_ek_kaynaklari(durum)
    bilgi = kaynaklar[0][1]
    dil = llm_mod.adlandirma_dili({p: o.get("anlam") for p, o in bilgi.items() if isinstance(o, dict)})
    kullanilan = {str(o.get("standart") or p).upper() for p, o in bilgi.items() if isinstance(o, dict)}
    for a, e in ekler.items():
        if a in onbellek or _ad_ek_bilinen(e["anlam"], e["tur"], kaynaklar)[0]:
            continue
        try:
            yeni, _g, _t, hata = llm_mod.kisaltma_tek_oneri("", e["anlam"], "", dil, kullanilan)
        except Exception:
            yeni, hata = "", "hata"
        yeni = llm_mod.kisaltma_temizle(yeni)
        if yeni and parca_mod.STANDART_DESEN.match(yeni) and not hata:
            onbellek[a] = yeni


def _ad_ek_karari(liste):
    """Kartin gonderdigi [{"anahtar", "kisaltma", "secim", "onay"}] ->
    {anahtar: {"kisaltma", "secim", "onay"}}."""
    cikti = {}
    for x in liste if isinstance(liste, list) else []:
        if not isinstance(x, dict) or not str(x.get("anahtar") or ""):
            continue
        cikti[str(x["anahtar"])] = {
            # Kullanicinin yazdigi aynen (buyuk harf, harf ve rakam); gecersizse
            # oneriyle degistirilmez, kartta hata olarak gorunur.
            "kisaltma": re.sub(r"[^A-Z0-9]", "", str(x.get("kisaltma") or "").strip().upper()),
            "secim": "ekleme" if x.get("secim") == "ekleme" else "ekle",
            "onay": bool(x.get("onay"))}
    return cikti


def _ad_ek_satirlari(durum, ekler_karari):
    """Kartin "eklenecekler" satirlari ve kolon -> [[kisaltma, yer]]."""
    ekler = _ada_eklenecekler(durum)
    if not ekler:
        return [], {}
    kaynaklar = _ad_ek_kaynaklari(durum)
    onbellek = durum.get("_ad_ek_oneri") if isinstance(durum.get("_ad_ek_oneri"), dict) else {}
    satirlar, kolon_ek = [], {}
    for a, e in ekler.items():
        oneri, kaynak = _ad_ek_bilinen(e["anlam"], e["tur"], kaynaklar)
        if not oneri and onbellek.get(a):
            oneri, kaynak = onbellek[a], "dil_modeli"
        o = (ekler_karari or {}).get(a) or {}
        kisa = o["kisaltma"] if o.get("kisaltma") else oneri
        secim = o.get("secim") or "ekle"
        gecerli = bool(kisa) and bool(parca_mod.STANDART_DESEN.match(kisa))
        satirlar.append({"anahtar": a, "anlam": e["anlam"], "tur": e["tur"],
                         "tur_ad": AD_EK_TUR_AD.get(e["tur"], e["tur"]),
                         "kolon_sayisi": len(e["kolonlar"]), "ornek": e["kolonlar"][:3],
                         "kisaltma": kisa, "oneri": oneri, "kaynak": kaynak,
                         "secim": secim, "onay": bool(o.get("onay")), "gecerli": gecerli})
        if secim == "ekle" and gecerli:
            for k in e["kolonlar"]:
                kolon_ek.setdefault(k, []).append([kisa, parca_mod.ad_yeri(e["tur"])])
    return satirlar, kolon_ek


def _ek_birimli(birimler, ekler):
    """Ada eklenecek birimler (adda zaten olan kisaltma yeniden eklenmez)."""
    var = {p for m, _y in birimler for p in m.split(parca_mod.AYRAC)}
    return list(birimler) + [[m, y] for m, y in ekler or [] if m not in var]


def _aile_adlari(durum, bilgi, sira, kolon_ek, yazilislar, kolon_yaz=None):
    """{aile: [[eski ad, yeni ad]]}; adi degisen aileler once (veri
    setindeki sirayla), degismeyenler sonra. kolon_yaz: {kolon: [(deger,
    yeni)]} birimli donem parcalarinin kolona ozel yazilisi (once)."""
    desenler = _zaman_desenleri(durum)
    korunan = _korunan_kolonlar(durum)
    haric = set(map(str, durum.get("haric_kolonlar") or []))
    aileler = {}
    for ad in _veri_kolonlari(durum):
        if ad in korunan or ad in haric:
            continue
        a = aciklama_mod.aile_anahtari(ad)
        yaz_a = list((kolon_yaz or {}).get(ad) or []) + list(yazilislar or [])
        birimler = _ek_birimli(parca_mod.ad_birimleri(ad, bilgi, desenler, yaz_a), kolon_ek.get(ad))
        aileler.setdefault(a, []).append([ad, parca_mod.ad_kur(birimler, sira)])
    return dict(sorted(aileler.items(), key=lambda kv: not any(e != y for e, y in kv[1])))


# SON KONTROL (tur arka planda): 01.2.4.2'de tur ekranda secilmez. Yeni
# adlar kurulunca dil modeli her parcanin turune, yeni addaki yerine ve
# Kolon Kartlari'nda onaylanan aciklamaya bakar; acikca yanlis olan turu
# duzeltir. Duzeltme kendiliginden uygulanir (adlar ona gore kurulur);
# kullanici her duzeltmede turu geri alabilir ya da baska bir parcanin
# turunu degistirebilir. Onayda parca bilgisine ve hafizaya yazilir.
AD_TUR_ORNEK = 3


def _ad_tur_girdisi(durum, bilgi, sira, aileler):
    """Son kontrolun girdisi: Ek disindaki her parca icin anlam, tur ve en
    cok AD_TUR_ORNEK ailenin ilk kolonu ("ESKI → YENI") ile onayli
    aciklamasi."""
    onay = aciklama_onayi(durum)
    yer_ad = dict(parca_mod.AD_YERLERI)
    sira_ad = [yer_ad.get(k, k) for k in sira]
    ornek = {}
    for kolonlar in aileler.values():
        if not kolonlar:
            continue
        eski, yeni = kolonlar[0]
        o = onay.get(eski) if isinstance(onay.get(eski), dict) else {}
        ack = str(o.get("son") or o.get("orijinal") or "")
        for p in dict.fromkeys(parca_mod.toklar(eski)):
            if p in bilgi and len(ornek.setdefault(p, [])) < AD_TUR_ORNEK:
                ornek[p].append(("%s → %s" % (eski, yeni), ack))
    girdi = []
    for p, o in sorted(bilgi.items()):
        if (not isinstance(o, dict) or o.get("tur") == "ek" or not str(o.get("anlam") or "").strip()
                or not ornek.get(p)):
            continue
        girdi.append({"kip": "ad", "parca": p, "anlam": str(o["anlam"]),
                      "tur": str(o.get("tur") or "diger"), "ornekler": ornek[p], "birlikte": [],
                      "sira": sira_ad})
    return girdi


def _ad_tur_kontrolu(durum, bilgi, sira, aileler, baslat=True):
    """{"durum", "biten", "toplam", "hata", "oneriler": {parca: {"tur",
    "neden", "ornek"}}}. baslat=False: is baslatilmaz (onay, onceki
    kontrol)."""
    girdi = _ad_tur_girdisi(durum, bilgi, sira, aileler)
    if not girdi:
        return {"durum": "bitti", "biten": 0, "toplam": 0, "hata": "", "oneriler": {}}
    d = parca_mod.tur_durum(parca_mod.tur_imzasi(girdi))
    if d["durum"] == "yok" and baslat:
        d = parca_mod.tur_durum(parca_mod.tur_baslat(girdi))
    oneriler = {}
    for x in girdi:
        r = d["sonuc"].get(parca_mod._tur_anahtari(x)) or {}
        t = r.get("tur")
        if r.get("uygun") is False and t in parca_mod.TUR_KODLARI and t not in ("ek", x["tur"]):
            oneriler[x["parca"]] = {"tur": t, "neden": str(r.get("neden") or ""),
                                    "ornek": [a for a, _t in x["ornekler"]]}
    return {"durum": d["durum"], "biten": d.get("biten", 0), "toplam": d.get("toplam", 0),
            "hata": d.get("hata") or "", "oneriler": oneriler}


def _tur_karari(liste):
    """Kartin gonderdigi {parca: tur} (Ek ve gecersiz tur atilir)."""
    if not isinstance(liste, dict):
        return {}
    return {str(p): str(t) for p, t in liste.items()
            if str(t) in parca_mod.TUR_KODLARI and str(t) != "ek"}


def _kolon_ad_alani(durum, sira=None, ekler=None, turler=None, baslat=True, yazilis=None):
    """01.2.4.4 kartinin verisi: Ad Standardi, son kontrol (tur
    duzeltmeleri), ada eklenecek parcalar ve aileler; her ailede kolonlarin
    [eski ad, yeni ad] ikilileri. sira, ekler ve turler ({parca: tur})
    verilirse adlar onlarla kurulur (kartta degisince onizleme;
    kaydedilmez)."""
    bilgi = durum.get("parca_bilgisi") if isinstance(durum.get("parca_bilgisi"), dict) else {}
    korunan = _korunan_kolonlar(durum)
    st = parca_mod.ad_standardi()
    onceki = durum.get("_kolon_ad_karari") if isinstance(durum.get("_kolon_ad_karari"), dict) else {}
    if sira is None:
        sira = onceki.get("sira") if onceki.get("sira") else st["sira"]
    sira = parca_mod.sira_temizle(sira)
    if ekler is None:
        ekler = onceki.get("eklenecekler") if isinstance(onceki.get("eklenecekler"), dict) else {}
    if turler is None:
        turler = _tur_karari(onceki.get("turler"))
    ek_satirlar, kolon_ek = _ad_ek_satirlari(durum, ekler)
    donem_yazilis = _donem_yazilis_satirlari(durum, yazilis)
    yazilislar = _donem_ad_yazilislari(donem_yazilis)
    kolon_yaz = _kolon_yazilislari(durum, donem_yazilis)
    aileler = _aile_adlari(durum, bilgi, sira, kolon_ek, yazilislar, kolon_yaz)
    # Son kontrol: dil modelinin duzeltmesi kendiliginden; kullanicinin
    # secimi (turler) ondan once gelir. Ek turundeki parca degismez.
    son = _ad_tur_kontrolu(durum, bilgi, sira, aileler, baslat)
    secim = {}
    for p, o in son["oneriler"].items():
        secim[p] = o["tur"]
    for p, t in turler.items():
        if isinstance(bilgi.get(p), dict) and bilgi[p].get("tur") != "ek":
            secim[p] = t
    # Parcanin kendi turunu tekrarlayan secim (onerisi yoksa) degisiklik
    # degildir; kartta "sizin degisikliginiz" diye gorunmesin.
    secim = {p: t for p, t in secim.items() if p in son["oneriler"] or bilgi[p].get("tur") != t}
    etkin = dict(bilgi)
    for p, t in secim.items():
        if isinstance(bilgi.get(p), dict) and bilgi[p].get("tur") != t:
            etkin[p] = dict(bilgi[p], tur=t)
    if etkin != bilgi:
        aileler = _aile_adlari(durum, etkin, sira, kolon_ek, yazilislar, kolon_yaz)
    tur_ad = {k: a for k, a, _c in parca_mod.TURLER}
    son_kontrol = {
        "durum": son["durum"], "biten": son["biten"], "toplam": son["toplam"], "hata": son["hata"],
        "oneriler": [{"parca": p, "anlam": str(bilgi[p].get("anlam") or ""),
                      "eski": str(bilgi[p].get("tur") or ""), "oneri": o["tur"],
                      "neden": o["neden"], "ornek": o["ornek"]}
                     for p, o in sorted(son["oneriler"].items()) if isinstance(bilgi.get(p), dict)],
        "secim": secim,
        "parcalar": [{"parca": p, "anlam": str(o.get("anlam") or ""), "tur": str(o.get("tur") or "")}
                     for p, o in sorted(bilgi.items())
                     if isinstance(o, dict) and o.get("tur") != "ek" and str(o.get("anlam") or "").strip()],
        "turler": [{"kod": k, "ad": tur_ad[k]} for k in parca_mod.TUR_KODLARI if k != "ek"],
        # Onaylanmis kartta: onayda degisen turler (kolon_ad_uygula yazar).
        "uygulanan": list(durum.get("kolon_ad_tur_duzeltme") or [])}
    satirlar = []
    ok = onceki.get("aileler") if isinstance(onceki.get("aileler"), dict) else {}
    for a, kolonlar in aileler.items():
        o = ok.get(a) if isinstance(ok.get(a), dict) else {}
        satirlar.append({"aile": a, "kolonlar": kolonlar,
                         "secim": o.get("secim") if o.get("secim") in ("yeni", "eski") else "yeni",
                         "onay": bool(o.get("onay"))})
    return {"baslik": KOLON_AD_BASLIK,
            "bilgi": KOLON_AD_BILGI.replace("{parca}", akis_atif.adim("parca", durum)),
            "sira": sira, "standart_kayitli": st["kayitli"],
            "yerler": [{"kod": k, "ad": e} for k, e in parca_mod.AD_YERLERI],
            "satirlar": satirlar, "korunan": sorted(korunan & set(_veri_kolonlari(durum))),
            "eklenecekler": ek_satirlar, "son_kontrol": son_kontrol,
            "donem_yazilis": _donem_yazilis_ornekleri(donem_yazilis, aileler, durum),
            "_etkin_turler": {p: o["tur"] for p, o in etkin.items()
                              if isinstance(o, dict) and o is not bilgi.get(p)},
            "not": (durum.get("_onceki_notlari") or {}).get("kolon_ad", "")}


def kolon_ad_onizle(durum, sira, ekler=None, turler=None, yazilis=None):
    """Kartta Ad Standardi, ada eklenecek parcalar ya da parca turleri
    degisince adlar yeniden kurulur (kaydedilmez). ekler: kartin eklenecekler
    listesi; turler: {parca: tur}. Son kontrol surerken kart bununla
    yoklar."""
    alan = _kolon_ad_alani(durum, sira, _ad_ek_karari(ekler) if ekler is not None else None,
                           _tur_karari(turler) if turler is not None else None,
                           yazilis=_donem_yazilis_karari(yazilis) if yazilis is not None else None)
    return {"sira": alan["sira"], "eklenecekler": alan["eklenecekler"],
            "son_kontrol": alan["son_kontrol"], "donem_yazilis": alan["donem_yazilis"],
            "satirlar": [{"aile": s_["aile"], "kolonlar": s_["kolonlar"]} for s_ in alan["satirlar"]]}


def kolon_ad_plan(durum):
    if _kontrol_atlandi(durum):
        return _kontrol_atla_plani(durum)
    if _onceki_sirasi(durum, "kolon_ad") and _kolon_ad_onceki_dene(durum) is None:
        return ""
    try:
        _ad_ek_onerileri(durum)
    except Exception:
        pass
    try:
        alan = _kolon_ad_alani(durum)
    except Exception:
        alan = None
    if not alan or not alan["satirlar"]:
        durum["_plan_otomatik"] = True
        durum["_secim_alani"] = None
        durum["kolon_yeni_ad"] = {}
        return "Yeniden adlandırılacak kolon yok; bu adım atlandı."
    durum["_secim_alani"] = _adim_karti("kolon_ad", {"kolon_ad": alan}, KOLON_AD_DUGME, "")
    return ""


def _kolon_ad_karari(karar):
    """Kartin govdesinden {"sira", "aileler": {aile: {"secim", "onay"}}}."""
    k = (karar or {}).get("kolon_ad") if isinstance(karar, dict) else None
    k = k if isinstance(k, dict) else {}
    gelen = {str(x.get("aile")): x for x in (k.get("aileler") or []) if isinstance(x, dict)}
    return {"sira": parca_mod.sira_temizle(k.get("sira")),
            "aileler": {a: {"secim": "eski" if x.get("secim") == "eski" else "yeni",
                            "onay": bool(x.get("onay"))} for a, x in gelen.items()},
            "eklenecekler": _ad_ek_karari(k.get("eklenecekler")),
            "turler": _tur_karari(k.get("turler")),
            # Eski kayitta yok (None): yazilislar hafizadan gelir.
            "donem_yazilis": _donem_yazilis_karari(k.get("donem_yazilis"))
            if isinstance(k.get("donem_yazilis"), dict) else None}


def _kolon_ad_karari_isle(durum, kk):
    """Kolon adlari kararini denetler; yan etkisi yok. kk: _kolon_ad_karari.
    Doner: (esleme, alan, hatalar)."""
    sira, gelen = kk["sira"], kk["aileler"]
    alan = _kolon_ad_alani(durum, sira, kk.get("eklenecekler") or {}, kk.get("turler") or {},
                           baslat=False, yazilis=kk.get("donem_yazilis"))
    hatalar, satirlar = [], []
    for x in alan["donem_yazilis"]:
        if x["hata"]:
            hatalar.append("%s: %s" % (_donem_kalip_gorunur(x["kalip"]), x["hata"]))
    if alan["son_kontrol"]["durum"] == "calisiyor":
        hatalar.append("Son kontrol sürüyor: dil modeli parça türlerini yeni adlar ve onaylı "
                       "açıklamalarla karşılaştırıyor; bitince onaylayın.")
    ek_onaysiz = [e for e in alan["eklenecekler"] if not e["onay"]]
    if ek_onaysiz:
        hatalar.append("Ada eklenecek %s parça onaylanmadı." % _sayi(len(ek_onaysiz)))
    for e in alan["eklenecekler"]:
        if e["secim"] == "ekle" and not e["gecerli"]:
            hatalar.append("Ada eklenecek '%s': kısaltma geçersiz (büyük harfle başlar; en çok 12 "
                           "harf ve rakam)." % e["anlam"])
    eksik = [s_["aile"] for s_ in alan["satirlar"] if not (gelen.get(s_["aile"]) or {}).get("onay")]
    if eksik:
        hatalar.append("%s aile onaylanmadı." % _sayi(len(eksik)))
    for s_ in alan["satirlar"]:
        g = gelen.get(s_["aile"]) or {}
        yeni = g.get("secim") != "eski"
        for eski_ad, ad in s_["kolonlar"]:
            satirlar.append({"kolon": eski_ad, "yeni_ad": ad, "uygula": yeni})
    esleme, ad_hata = _kolon_adlarini_denetle(durum, satirlar)
    hatalar.extend(ad_hata)
    return esleme, alan, hatalar


def kolon_ad_uygula(durum):
    """Her aile onayli gelmelidir. Adlar Ad Standardi'yla arka uçta yeniden
    kurulur (on yuzden gelen ad kullanilmaz); "eski" secilen aile eski adini
    korur. Gecersiz ya da cakisan ad varsa adim gecmez. Sonuc
    durum["kolon_yeni_ad"] (amp.py okur); standart proje hafizasina."""
    karar = durum.pop("_dogrulama_karari", None)
    onceki = durum.pop("_onceki_uygula", None) == "kolon_ad"
    if _kontrol_atlandi(durum):
        durum["kolon_yeni_ad"] = {}
        durum["kolon_ad_eklenen"] = []
        return KONTROL_ATLANDI
    kk = _kolon_ad_karari(karar)
    durum["_kolon_ad_karari"] = kk
    sira, gelen = kk["sira"], kk["aileler"]
    esleme, alan, hatalar = _kolon_ad_karari_isle(durum, kk)
    if hatalar:
        raise AdimHatasi("Kolon adları onaylanamadı:\n" + "\n".join(hatalar))
    durum["kolon_yeni_ad"] = esleme
    # Ada eklenen parcalar (Degisken Listesi altindaki ozet icin).
    durum["kolon_ad_eklenen"] = [
        {"anlam": e["anlam"], "kisaltma": e["kisaltma"], "tur": e["tur_ad"], "kolon": e["kolon_sayisi"]}
        for e in alan.get("eklenecekler") or [] if e.get("secim") == "ekle" and e.get("gecerli")]
    hata = parca_mod.ad_standardi_kaydet(sira)
    # Donem yazilislari: bu calismada gecerli, hafizaya da (bos olan
    # hafizadan kalkar).
    durum["donem_ad_yazilis"] = {x["anahtar"]: x["yazilis"] for x in alan["donem_yazilis"]
                                 if x["yazilis"] and not x.get("belirsiz")}
    genel_yaz = [x for x in alan["donem_yazilis"] if not x.get("tur")]
    yaz_hata = donem_mod.hafizaya_ad_yaz({x["kalip"]: x["yazilis"] for x in genel_yaz}) \
        if genel_yaz else None
    # BIRIMLI KALIPLAR: yazilis tur kaydina; kalibin eski tek yazilisi
    # hafizadan kalkar (tur kaydinda durur). Yeni yazilis (L<N>D) kendi
    # kalibi olarak turun kesin anlamiyla da yazilir.
    tur_hata = _donem_tur_yazilis_hafizaya(alan["donem_yazilis"])
    yaz_hata = yaz_hata or tur_hata
    # YAZILISTA OLMAYAN BILGI hafizaya iki kayitla: yeni yazilis kendi
    # kalibi olarak kesin anlamiyla (L<N>D = "son <N> gün"), eski yazilisin
    # genel anlami ve bu veri setindeki anlami (bkz. donem_yon_hafizaya).
    yon_hata = donem_yon_hafizaya(durum, genel_yaz) if genel_yaz else None
    yaz_hata = yaz_hata or yon_hata
    # Son kontrolde degisen turler parca bilgisine ve hafizaya yazilir.
    bilgi = durum.get("parca_bilgisi") if isinstance(durum.get("parca_bilgisi"), dict) else {}
    degisen = {p: dict(bilgi[p], tur=t) for p, t in alan["_etkin_turler"].items()
               if isinstance(bilgi.get(p), dict)}
    tur_hata = None
    oneri = {o["parca"]: o for o in alan["son_kontrol"]["oneriler"]}
    # Kayit: onceki onaylardaki duzeltmeler (tur hala oyleyse) + bu onaydakiler.
    gecmis = {x["parca"]: x for x in durum.get("kolon_ad_tur_duzeltme") or []
              if isinstance(x, dict) and (bilgi.get(x.get("parca")) or {}).get("tur") == x.get("yeni")}
    for p, yeni in degisen.items():
        o = oneri.get(p) or {}
        gecmis[p] = {"parca": p, "anlam": str(bilgi[p].get("anlam") or ""),
                     "eski": str(bilgi[p].get("tur") or ""), "yeni": yeni["tur"],
                     "kaynak": "dil_modeli" if o.get("oneri") == yeni["tur"] else "siz",
                     "neden": (o.get("neden") or "") if o.get("oneri") == yeni["tur"] else ""}
    durum["kolon_ad_tur_duzeltme"] = [gecmis[p] for p in sorted(gecmis)]
    if degisen:
        durum["parca_bilgisi"] = dict(bilgi, **degisen)
        tur_hata = parca_mod.hafizaya_yaz(degisen)
    eski = sum(1 for s_ in alan["satirlar"] if (gelen.get(s_["aile"]) or {}).get("secim") == "eski")
    metin = "%s kolonun adı değişecek" % _sayi(len(esleme))
    if eski:
        metin += "; %s ailede eski ad kaldı" % _sayi(eski)
    if degisen:
        metin += "; %s parçanın türü düzeltildi" % _sayi(len(degisen))
    if durum["donem_ad_yazilis"]:
        metin += "; %s dönem yazılışı var" % _sayi(len(durum["donem_ad_yazilis"]))
    metin += ". Yeni adlar UPDT veri ve UPDT sözlükte geçerli olur."
    if hata:
        metin += " " + hata
    if tur_hata:
        metin += " " + tur_hata
    if yaz_hata:
        metin += " " + yaz_hata
    if isinstance(karar, dict):
        _kontrol_karar_yaz(durum, "kolon_ad", karar,
                           adlar={s_["aile"]: s_["kolonlar"] for s_ in alan["satirlar"]})
    (durum.get("_onceki_notlari") or {}).pop("kolon_ad", None)
    return _onceki_metni(metin) if onceki else metin


def _donem_tur_yazilis_hafizaya(satirlar):
    """01.2.4.4 onayinda birimli kaliplarin tur yazilislari hafizaya.
    Doner: hata ya da None."""
    tur_satir = [x for x in satirlar or [] if x.get("tur") and not x.get("belirsiz")
                 and not x.get("hata")]
    if not tur_satir:
        return None
    kayit, eski_ad, yeni_kalip, yeni_ztur = {}, {}, {}, {}
    try:
        haf = donem_mod.hafiza()
    except Exception:
        haf = {}
    haf_t = donem_tur.hafiza_turleri()
    for x in tur_satir:
        k = x["kalip"]
        # "Aynen" (bos yazilis) hafizada kalibin kendisi olarak durur;
        # sonraki calismada varsayilan harfe donmesin.
        kayit.setdefault(k, {})[x["tur"]] = {
            "ad": x.get("tur_ad") or "", "anlam": x.get("tur_anlam") or "",
            "yeni_adda": x["yazilis"] or k, "yon": x.get("tur_yon") or "",
            "bicim": x.get("tur_bicim") or ""}
        eski_ad[k] = ""
        y = str(x["yazilis"] or "")
        a = str(x.get("tur_anlam") or "")
        # Yazilis hafizada bu kalibin BASKA bir turune bagliysa (kullanici
        # simdi yeni ture verdi; ya da onceki surumun "sonra" kaydi) yeni
        # kalibin eski anlami da degisir.
        tasinan = any(t_ != x["tur"] and str((r_ or {}).get("yeni_adda") or "").upper() == y.upper()
                      for t_, r_ in (haf_t.get(k) or {}).items())
        if y and y != k and a and donem_mod.kalip_deseni(y) is not None \
                and not donem_mod.yer_tutucu_hatasi(y, a) \
                and (tasinan or not str(haf.get(y) or "").strip() or str(haf.get(y)).strip() == a):
            yeni_kalip[y] = a
            yeni_ztur[y] = {"nokta": "nokta", "uzunluk": "olcu"}.get(x.get("tur_bicim"), "pencere")
    # Bir yazilis bir kalipta tek ture baglanir: bu onayda baska ture
    # verilen yazilis, hafizadaki eski turunden kalkar.
    for k, v in kayit.items():
        verilen = {str(r_["yeni_adda"]).upper() for r_ in v.values()}
        for t_, r_ in (haf_t.get(k) or {}).items():
            if t_ not in v and str((r_ or {}).get("yeni_adda") or "").upper() in verilen:
                v[t_] = {"yeni_adda": ""}
    hata = donem_tur.hafizaya_turler_yaz(kayit)
    hata = hata or donem_mod.hafizaya_ad_yaz(eski_ad)
    if yeni_kalip and not hata:
        hata = donem_mod.hafizaya_yaz(yeni_kalip, turler=yeni_ztur)
    return hata


_AD_KALIP = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def _korunan_kolonlar(durum):
    return {str(v) for v in (durum.get("meta") or {}).values() if v}


def _kolon_adlarini_denetle(durum, satirlar):
    """[{"kolon", "yeni_ad", "uygula"}] -> ({eski: yeni}, [hata]).
    Kurallar: harfle baslar, yalniz harf/rakam/_; yeniden adlandirilmayan
    baska bir kolonun adi olamaz; iki kolon ayni yeni adi alamaz; rol
    kolonlari ve surec disi kolonlar adlandirilmaz."""
    korunan = _korunan_kolonlar(durum)
    haric = set(map(str, durum.get("haric_kolonlar") or []))
    mevcut = set(_veri_kolonlari(durum))
    esleme, hatalar = {}, []
    for s_ in satirlar or []:
        if not isinstance(s_, dict):
            continue
        ad = str(s_.get("kolon") or "").strip()
        yeni = str(s_.get("yeni_ad") or "").strip()
        if not ad or not s_.get("uygula") or not yeni or yeni == ad:
            continue
        if ad in korunan:
            hatalar.append("%s: hedef / kimlik / dönem / segment kolonu yeniden adlandırılmaz." % ad)
        elif ad in haric:
            hatalar.append("%s: süreç dışı kolon; yeniden adlandırılmaz." % ad)
        elif not _AD_KALIP.match(yeni):
            hatalar.append("%s: '%s' geçersiz (harfle başlamalı; yalnız harf, rakam, _)." % (ad, yeni))
        else:
            esleme[ad] = yeni
    kalan = mevcut - set(esleme)
    sayim = Counter(esleme.values())
    for ad, yeni in list(esleme.items()):
        if yeni in kalan:
            hatalar.append("%s: '%s' veri setinde zaten başka bir kolonun adı." % (ad, yeni))
            esleme.pop(ad)
        elif sayim[yeni] > 1:
            hatalar.append("%s: '%s' adını birden fazla kolon alıyor." % (ad, yeni))
            esleme.pop(ad)
    return esleme, hatalar


def _onayli_anlamlar(durum):
    """Ad Parcalari'nda kesinlesen parca anlamlari {PARCA: anlam}; ayni
    anlamda birlesen yazilislar standart yazilisin anlamini tasir. Adim
    henuz gecilmediyse None: cagiranlar varsayilan anlamlari kullanir."""
    bilgi = durum.get("parca_bilgisi")
    if not isinstance(bilgi, dict) or not bilgi:
        return None
    return {str(k): str(v.get("anlam") or "") for k, v in bilgi.items()
            if isinstance(v, dict) and str(v.get("anlam") or "").strip()}


# ---------------------------------------------------------------------------
# 01.2.4.1 DONEM BILGISI: kolon adlarindaki donem kaliplari; anlami dil modeli
# tanimlardan onerir, kullanici onaylar. Aciklama duzenlemesinin baglami.
# ---------------------------------------------------------------------------
DONEM_BASLIK = ADIM_ADI["donem"]
DONEM_YONERGE = [
    "Kalıplar sekmesinde kolon adlarındaki zaman bilgisi parçalarından "
    "yalnız zaman bilgisi olduğu kesin olanlar var: hafızadan gelenler ve "
    "dil modelinin yorumladıkları. Dil modeli anlamı önce adın yapısından "
    "kurar (D gün, M ay, Y yıl, H saat), sözlükteki örnek tanımları kanıt "
    "olarak sayar; tanımların çoğu uyuşmuyorsa ya da süre mi an mı olduğu "
    "belli değilse kalıp Adaylar sekmesine düşer. Adaylar sekmesinde "
    "adlarda bulunan öbür bütün kalıplar da durur, kalıp olma olasılığıyla: "
    "Orta (dil modeli zaman bilgisi dedi ama emin değil), Düşük (dil modeli "
    "zaman bilgisi değil dedi; nedeni yazar), Yorumlanmadı. Zaman "
    "bilgisi olanları \"Tabloya Al\" ile tabloya alın. Sayı içermeyen zaman "
    "parçaları (DAY, MONTH) burada değil, bir sonraki adımda Ad "
    "Parçaları'nda bütün kısaltmalarla birlikte gelir. Dil modeli çalışırken İptal "
    "ile durdurabilirsiniz; yorumlananlar kalır, kalanlar Adaylar'a düşer. "
    "Anlamları kontrol edip gerekirse düzeltin, dönem olmayanı \"Çıkar\" "
    "ile çıkarın. Listede olmayan bir kalıbı \"+ Dönem Kalıbı Ekle\" ile "
    "anlamıyla siz de ekleyebilirsiniz; kolon adlarında geçmese de "
    "hafızaya yazılır ve sonraki çalışmalarda kullanılır. Onaylayınca "
    "tablodaki satırlar hafızaya kaydedilir."]
DONEM_SUTUNLAR = (
    "Kalıp: kolon adındaki dönem parçasının biçimi; [sayı] adda sayının "
    "geldiği yer (30D, 7D: [sayı]D). Aynı harf ile sayının yazılışları tek "
    "satırdır ([sayı]M · M[sayı] · [sayı]_M · M_[sayı]: 3M, M3, 3_M, M_3); "
    "anlam hepsine uygulanır. Dil modeli tanımlara göre bir yazılışın "
    "farklı anlamda olduğunu bulursa o yazılış ayrı satırda durur "
    "(\"ailesinden ayrı anlamlı yazılış\"; \"Aileye Kat\" ile geri katılır).\n"
    "Tür: dil modeli önerir, siz değiştirebilirsiniz; seçili türün ne demek "
    "olduğu kutunun altında yazar. Pencere: sayı bir aralık, veri o "
    "aralıktaki bütün zamanlardan toplanır (H00_06: 00:00 ile 06:00 arası; "
    "L30D: bugünden önceki 1. ile 30. gün arası). Sayı ve birimden oluşan "
    "kalıpta ([sayı]D, D[sayı]) bu seçim yoktur: aralık mı tek gün mü olduğu "
    "her kolonun anlam türünden gelir (Anlam türleri). Zaman Noktası: sayı belirli "
    "bir an ya da sıra (M3: yılın 3. ayı ya da 3 ay önceki ay). Zaman "
    "Birimi: sayısız birim (DAY: gün). Zaman Ölçüsü: değerin kendisi bir "
    "süre (TMSNCFRST: ilk işlemden bu yana geçen süre).\n"
    "Adlarda Geçen: bu kalıpta geçen bütün değerler ve kaç kolonda geçtiği.\n"
    "Anlam: kalıbın anlamı, [sayı] her değerde o değerin sayısı olur; tür "
    "adı anlama yazılmaz. Üstündeki satır nereden geldiğini yazar: Dil "
    "modeli (kaç örnek tanımın bu anlamla uyuştuğu), Hafızadan, "
    "Düzenlendi, Kontrol edin ya da Dil modeli yorumluyor. Ad ile "
    "tanımların çoğu çelişirse bu da altında yazar.\n"
    "Değerleri Düzenle: sayı yer tutucusu olan kalıpta adlarda geçen "
    "değerler grup satırının altında listelenir. Her değerin durumu: Kalıba "
    "Uyar (anlamı kalıbın anlamından, sayısı yerine konarak gelir; 30D: 30 "
    "gün), Kendi Anlamı (değere özel, ör. 360D: 1 yıl) ya "
    "da Dönem Değil (gruba yanlış girmiş). Kalıba uyan bir değeri "
    "düzenlerseniz yazdığınızın biçimi kalıbın anlamı olur ve öbür "
    "değerlere yayılır (Geri al ile geri alınır); sayı içermeyen anlam o "
    "değerin kendi anlamı olur.\n"
    "Çıkar: satırı dönem bilgisinden çıkarır; çıkarılan satır kullanılmaz "
    "ve hafızaya yazılmaz. Hafızadan gelen bir kalıbı çıkarırsanız "
    "onaylayınca hafızadan da silinir.")
DONEM_DUGME = {"bos": "Dönem Bilgisini Onayla ve Devam Et"}


def _donem_kaynak(durum):
    # ROL KOLONLARI (hedef, kimlik, donem, segment) degisken degil; adlari
    # donem kalibi ya da kisaltma olarak taranmaz. Degerleri donem bicimli
    # (202501 gibi) DONEM ADAYI kolonlar da oyle: dönem kolonu secilmemis
    # olsa bile adlari bir degiskenin donem parcasi degildir. Aday listesi
    # profilde hazirsa kullanilir (burada hesaplanmaz).
    roller = set(zorunlu_tanimlar(durum))
    roller.update(map(str, (durum.get("profil") or {}).get("donem_adaylari") or []))
    # Surec disi birakilan (Tanimsiz Kolonlar'da cikarilan) kolonlar da
    # yorumlanmaz.
    roller.update(map(str, durum.get("haric_kolonlar") or []))
    adlar = [a for a in _veri_kolonlari(durum) if a not in roller]
    try:
        tanimlar = _kisaltma_kaynagi(durum)
    except Exception:
        tanimlar = {}
    return adlar, tanimlar



def _donem_parcalari(durum):
    """Kolon adlarindaki butun parcalar (yalniz liste; anlam yok). Elle
    eklenen kalibin adlarda kac kolonda gectigi de buradan sayilir."""
    adlar, tanimlar = _donem_kaynak(durum)
    return [{"parca": x["parca"], "kolon": x["kolon"], "donem": x["donem"],
             "ikili": x["ikili"], "ornekler": [a for a, _t in x["ornekler"]],
             "birlikte": x["birlikte"], "tek": x["tek"],
             "grup": x["grup"], "grup_kolon": x["grup_kolon"]}
            for x in donem_mod.parca_listesi(adlar, tanimlar)]


def _donem_isi(durum):
    """Dil modeli isinin girdisi: (adlar, tanimlar, hafiza, ayri yazilislar,
    kalip listesi, tarama listesi). Liste yalniz hafizadaki ayri
    yazilislarla kurulur (isin imzasi kararlarla degismesin)."""
    adlar, tanimlar = _donem_kaynak(durum)
    haf = donem_mod.hafiza()
    haf_ayri = donem_mod.hafiza_ayri()
    liste = donem_mod.kaliplar(adlar, tanimlar, ek=list(haf), ayri=haf_ayri)
    # Rakamsiz zaman parcalari (DAY, MONTH) burada taranmaz: Ad
    # Parcalari'nda butun kisaltmalarla birlikte yorumlanir.
    tara = []
    return adlar, tanimlar, haf, haf_ayri, liste, tara


def donem_iptal(durum):
    """Suren dil modeli yorumunu durdurur; gelenler kalir, yorumlanmayan
    kaliplar Olasi'ya duser. Kartin yeni verisini doner."""
    _a, _t, _h, _ay, liste, tara = _donem_isi(durum)
    if liste or tara:
        donem_mod.iptal(donem_mod._imza(liste, tara))
    return _donem_alani(durum)


# KANIT: dil modelinin anlamiyla uyusan ornek tanimlarin orani bundan
# azsa satir Olasi'ya duser (sozluk tanimlari kesin degil, oylanir).
DONEM_KANIT_ESIGI = 0.6


_KOSUL_PARCA = re.compile(r"^[A-Z][A-Z0-9]{0,19}$")


def _kosul_temizle(x):
    """Kartin gonderdigi kosullu anlamlar: {PARCA: anlam} (bos anlam ve
    gecersiz parca atilir)."""
    if not isinstance(x, dict):
        return {}
    cikti = {}
    for p, an in x.items():
        p = re.sub(r"\s+", "", str(p or "")).upper()
        an = re.sub(r"\s+", " ", str(an or "")).strip()
        if an and _KOSUL_PARCA.match(p):
            cikti[p] = an
    return cikti


# Kosul parcasi secim tablosunda butun adaylar (arama ile bulunur); ornek
# kolonlar (aciklamasiyla) yalniz en cok gecen KOSUL_ORNEKLI_ADET parcada
# (kart verisi sismesin).
KOSUL_ADAY_ADET = 300
KOSUL_ORNEKLI_ADET = 60
KOSUL_ORNEK_ADET = 3


def _kosul_ornekleri(liste, adet=KOSUL_ORNEK_ADET):
    """Parcanin ve kalibin birlikte gectigi kolonlardan ADET tanesi:
    once aciklamasi olan ve degeri farkli olanlar (kullanici kosullu
    anlami farkli sayilarla gorsun), sonra kalanlar; kolon sirasi korunur."""
    secilen, degerler = [], set()
    sirali = [x for x in liste if x[2]] + [x for x in liste if not x[2]]
    for x in sirali:
        if len(secilen) < adet and x[1] not in degerler:
            secilen.append(x)
            degerler.add(x[1])
    for x in sirali:
        if len(secilen) < adet and x not in secilen:
            secilen.append(x)
    return [list(x) for x in secilen]


def _kosul_adaylari(adlar, kalip, tanimlar=None):
    """Kalibin gectigi kolon adlarindaki harf parcalari: [[PARCA, kolon
    sayisi, ornek deger, ornekler]] (cok gecen once). Ornek deger:
    parcanin gectigi ilk addaki kalip degeri. Ornekler: parcanin ve
    kalibin birlikte gectigi en cok 3 kolon, [ad, kalip degeri, sozluk
    aciklamasi] (kart bilgi balonunda gosterir)."""
    r = donem_mod.kalip_deseni(kalip)
    if r is None:
        return []
    tanimlar = tanimlar if isinstance(tanimlar, dict) else {}
    ikili = "_" in str(kalip)
    say, ornek, kolonlar = Counter(), {}, {}
    for ad in adlar:
        t = donem_mod._toklar(ad)
        deger, yer = None, set()
        for i, p in enumerate(t):
            if ikili and i + 1 < len(t) and r.match(p + "_" + t[i + 1]):
                deger, yer = p + "_" + t[i + 1], {i, i + 1}
                break
            if not ikili and r.match(p):
                deger, yer = p, {i}
                break
        if deger is None:
            continue
        tanim = re.sub(r"\s+", " ", str(tanimlar.get(ad) or "")).strip()[:200]
        for i, p in enumerate(dict.fromkeys(t)):
            if p.isalpha() and len(p) > 1 and t.index(p) not in yer:
                say[p] += 1
                ornek.setdefault(p, deger)
                k = kolonlar.setdefault(p, [])
                if len(k) < 60:
                    k.append((str(ad), deger, tanim))
    return [[p, n, ornek[p], _kosul_ornekleri(kolonlar[p]) if i < KOSUL_ORNEKLI_ADET else []]
            for i, (p, n) in enumerate(sorted(say.items(), key=lambda kv: (-kv[1], kv[0]))
                                       [:KOSUL_ADAY_ADET])]


# ---------------------------------------------------------------------------
# YAZILISTA OLMAYAN BILGI: kalibin onayli anlami yazilisin tasimadigi bir
# yon bilgisi tasiyabilir ("<N>D" = "son <N> gün": "son" 30D'de yok). Anlam
# bu veri setinde dogrudur; ad onu 01.2.4.4'teki yeni yazilisla (L<N>D)
# tasir. Harfler hafizadaki onceki yazilislardan ogrenilir.
# ---------------------------------------------------------------------------
YON_KELIMELERI = {"son": "geri", "önce": "geri", "önceki": "geri", "öncesi": "geri",
                  "öncesine": "geri", "önceye": "geri", "geçmiş": "geri",
                  "sonra": "ileri", "sonraki": "ileri", "sonrası": "ileri",
                  "sonrasına": "ileri", "gelecek": "ileri"}
YON_ADI = {"geri": "geçmişe dönük (son, önce)", "ileri": "ileriye dönük (sonra)"}
# Hafizada ornegi yoksa: geri L (last), ileri N (next).
YON_VARSAYILAN_HARF = {"geri": "L", "ileri": "N"}
_YON_SOZCUK = re.compile(r"[a-zçğıöşü]+")


def _kucuk_tr(metin):
    return str(metin or "").replace("I", "ı").replace("İ", "i").lower()


def _yon_sozcukleri(anlam):
    """Anlamdaki yon sozcukleri, gectigi sirayla: [(sozcuk, tur)]."""
    gorulen, cikti = set(), []
    for w in _YON_SOZCUK.findall(_kucuk_tr(anlam)):
        t = YON_KELIMELERI.get(w)
        if t and w not in gorulen:
            gorulen.add(w)
            cikti.append((w, t))
    return cikti


def _yazilis_onekleri(kalip):
    """Kalibin sayi yer tutucularinin onundeki harf obekleri (L<N>D ->
    {"L"}, LAST<N>D -> {"LAST"})."""
    return set(re.findall(r"([A-Z]+)<N", str(kalip or "")))


def yon_harfleri():
    """{yon turu: Counter(harf)}: hafizadaki (kalip, anlam, yeni yazilis)
    uclerinden ogrenilen harfler."""
    harf = {"geri": Counter(), "ileri": Counter()}
    try:
        haf, ad = donem_mod.hafiza(), donem_mod.hafiza_ad()
    except Exception:
        haf, ad = {}, {}
    for k, y in (ad or {}).items():
        eklenen = _yazilis_onekleri(y) - _yazilis_onekleri(k)
        if not eklenen:
            continue
        for _w, t in _yon_sozcukleri((haf or {}).get(k)):
            harf[t].update(eklenen)
    return harf


def yon_bilgisi():
    """On yuz icin: sozcukler, her yon turunun taniyan harfleri ve onerilen
    harf."""
    harf = yon_harfleri()
    taniyan, oneri = {}, {}
    for t, v in YON_VARSAYILAN_HARF.items():
        taniyan[t] = sorted(set(harf[t]) | {v})
        oneri[t] = harf[t].most_common(1)[0][0] if harf[t] else v
    return {"kelimeler": dict(YON_KELIMELERI), "harfler": taniyan, "oneri": oneri,
            "adlar": dict(YON_ADI)}


def yazilista_yok(kalip, anlam, bilgi=None):
    """Anlamdaki yon bilgisinden kalibin yazilisinda olmayanlar:
    [(sozcuk, tur)]. Kalip o yonu taniyan bir harfle basliyorsa (L<N>D)
    eksik sayilmaz."""
    # YALNIZ SAYILI KALIP: yon yalniz sayinin hangi yone sayildigini
    # soyler (30D: son 30 gün mü, 30 gün sonra mı). Sayisiz kalipta
    # (TMSNCLST "son işlemden bu yana geçen süre", MONTH) "son", "ilk" gibi
    # sozcukler adin kendi harflerinde (LST, FRST) durur; bakilmaz.
    if "<N" not in str(kalip or ""):
        return []
    bilgi = bilgi or yon_bilgisi()
    onek = _yazilis_onekleri(kalip)
    return [(w, t) for w, t in _yon_sozcukleri(anlam)
            if not (onek & set(bilgi["harfler"].get(t) or ()))]


def yazilis_onerisi(kalip, anlam, bilgi=None):
    """Yeni adda yazilis onerisi: eksik ilk yonun harfi, birimli her sayi
    yer tutucusunun onune (<N>D -> L<N>D; <N>D_<N>D -> L<N>D_L<N>D;
    <N>D_X<N> -> L<N>D_X<N>). Eksik yoksa ya da yer yoksa ""."""
    bilgi = bilgi or yon_bilgisi()
    eksik = yazilista_yok(kalip, anlam, bilgi)
    if not eksik:
        return ""
    harf = bilgi["oneri"].get(eksik[0][1]) or ""
    yeni = re.sub(r"(?<![A-Z])(<N[^>]*>)(?=[A-Z])", lambda m: harf + m.group(1), str(kalip))
    return yeni if yeni != kalip else ""


def yon_genel_anlami(anlam):
    """Yazilisin kendi soyledigi: anlamdan yon sozcukleri cikarilmis hali
    ("son <N> gün" -> "<N> gün")."""
    w = set(YON_KELIMELERI)
    parca = [x for x in re.split(r"(\s+)", str(anlam or "")) if x]
    kalan = [x for x in parca if _kucuk_tr(x.strip(".,;")) not in w]
    return re.sub(r"\s+", " ", "".join(kalan)).strip()


def donem_yon_hafizaya(durum, yazilislar):
    """01.2.4.4 onayinda: anlami yazilisinda olmayan yon bilgisi tasiyan
    kalip (<N>D = "son <N> gün") yeni adda o bilgiyi tasiyan bir yazilisla
    (L<N>D) yazildiysa hafizaya:
      * yeni yazilis kendi kalibi olarak, ayni anlam ve turle (hafizada yoksa;
        varsa ustune yazilmaz);
      * eski kalibin genel anlami (yon sozcukleri cikarilmis: "<N> gün") ve
        bu veri setindeki anlami.
    Doner: hata ya da None."""
    anlamlar = durum.get("donem_bilgisi") if isinstance(durum.get("donem_bilgisi"), dict) else {}
    turler = durum.get("donem_turleri") if isinstance(durum.get("donem_turleri"), dict) else {}
    vs = str(durum.get("veri_seti") or "")
    yon = yon_bilgisi()
    try:
        haf = donem_mod.hafiza()
    except Exception:
        haf = {}
    yeni, yeni_tur, kayit = {}, {}, {}
    for x in yazilislar or []:
        k, y = str(x.get("kalip") or ""), str(x.get("yazilis") or "")
        a = str(anlamlar.get(k) or "").strip()
        if not (k and y and a) or y == k or not yazilista_yok(k, a, yon):
            continue
        if yazilista_yok(y, a, yon):
            continue                                    # yeni yazilis da tasimiyor
        kayit[k] = {"genel": yon_genel_anlami(a), "veri_seti": vs, "anlam": a}
        if donem_mod.kalip_deseni(y) is None or donem_mod.yer_tutucu_hatasi(y, a):
            continue
        if str(haf.get(y) or "").strip() and str(haf.get(y)).strip() != a:
            continue
        yeni[y] = a
        yeni_tur[y] = turler.get(k) or "pencere"
    hata = donem_mod.hafizaya_yaz(yeni, turler=yeni_tur) if yeni else None
    return hata or donem_mod.hafizaya_yon_yaz(kayit)


DONEM_TUR_ORNEK = 3
BIRIM_NOTU = ("Anlamdaki yön ya da takvim sırası (son, önce, sonraki, sonra, yılın [sayı]. "
              "ayı) kalıba değil kolona aittir: kalıbın anlamı birim olarak yazıldı; yön ve "
              "kapsam her kolonda açıklamasından belirlenir.")


def _donem_tur_sayimi(adlar, tanimlar, kaliplar):
    """Birimli kaliplarin ANLAM TURU sayimi, butun kolonlarin tanimlarindan
    (kesin sayim; orneklem yok). kaliplar: {kalip: (birim anlami, haric
    ikililer, ayrilan degerler)}. Doner: {kalip: {"sayim": {tur: kolon},
    "ornek": {tur: [[kolon, deger, tanim]]}}}; tanimda yon yoksa tur
    "belirsiz"."""
    desen = {k: donem_mod.kalip_deseni(k) for k in kaliplar}
    sonuc = {k: {"sayim": Counter(), "ornek": {}} for k in kaliplar}
    for ad in adlar:
        t = aciklama_mod.toklar(ad)
        tanim = str(tanimlar.get(ad) or "")
        for k, (birim, haric, ayrilan) in kaliplar.items():
            r_ = desen.get(k)
            if r_ is None:
                continue
            for i, p_ in enumerate(t):
                if not r_.match(p_) or p_ in ayrilan or donem_mod.haric_mi(t, i, haric):
                    continue
                tur = donem_tur.metinden_tur(tanim, donem_tur.deger_sayisi(k, p_), birim) \
                    or donem_tur.BELIRSIZ
                x = sonuc[k]
                x["sayim"][tur] += 1
                o = x["ornek"].setdefault(tur, [])
                if len(o) < DONEM_TUR_ORNEK:
                    o.append([ad, p_, tanim[:240]])
                break
    return {k: {"sayim": dict(v["sayim"]), "ornek": v["ornek"]} for k, v in sonuc.items()}


def _ozel_tur_temizle(kalip, liste):
    """Kartin gonderdigi ozel turler [{"tur", "ad", "anlam", "yon", "bicim"}]
    -> ({tur: {"ad", "anlam", "yon", "bicim"}}, [hata]). Kod kucuk harf,
    rakam, alt cizgi; anlamda kalibin yer tutucusu olmali; yon secilmeli,
    yonsuz degilse bicim de (pencere ya da nokta)."""
    cikti, hatalar = {}, []
    for x in liste if isinstance(liste, list) else []:
        if not isinstance(x, dict):
            continue
        kod = str(x.get("tur") or "").strip()
        ad = re.sub(r"\s+", " ", str(x.get("ad") or "")).strip()
        anlam = re.sub(r"\s+", " ", str(x.get("anlam") or "")).strip()
        if not kod or kod in donem_tur.SABIT_KODLAR or not donem_tur.OZEL_KOD.match(kod):
            continue
        if not ad or not anlam:
            hatalar.append("%s: eklenen türün adı ve anlamı dolu olmalı." % _donem_kalip_gorunur(kalip))
            continue
        yt = donem_mod.yer_tutucu_hatasi(kalip, anlam)
        if yt:
            hatalar.append("%s (%s türü): %s" % (_donem_kalip_gorunur(kalip), ad, yt))
            continue
        yon = str(x.get("yon") or "")
        bicim = donem_tur.sabit_bicim(yon) or str(x.get("bicim") or "")
        if yon not in donem_tur.YON_ADI or bicim not in ("pencere", "nokta", "uzunluk"):
            hatalar.append("%s (%s türü): yön ve biçim seçilmeli (geçmiş, gelecek, iki yönlü ya "
                           "da yönsüz; pencere ya da nokta)." % (_donem_kalip_gorunur(kalip), ad))
            continue
        cikti[kod] = {"ad": ad, "anlam": anlam, "yon": yon, "bicim": bicim}
    return cikti, hatalar


def _donem_alani(durum, baslat=True):
    """01.2.4.1 kartinin verisi (beklemez). baslat=False: dil modeli isi
    baslatilmaz (onceki onayli kontrol uygulanirken; yorumu gerekmez). Model surerken bicimden bulunan
    kaliplar "bekliyor" olarak gelir, yoklamayla dolar. BIRLIKTE: kalibin
    kolon adlarinda yan yana gectigi ikililer; HARIC: kalibin donem
    sayilmadigi ikililer (dil modeli ya da hafiza onerir, kullanici
    degistirir). KANIT: dil modelinin baktigi ve anlamla uyusan ornek
    tanim sayisi."""
    adlar, tanimlar, haf, haf_ayri, liste, tara = _donem_isi(durum)
    bh = donem_mod.birlikte_haritasi(adlar, tanimlar)
    if not (liste or tara):
        imza = ""
    elif baslat:
        imza = donem_mod.baslat(liste, tara)
    else:
        imza = donem_mod._imza(liste, tara)
    d = donem_mod.durum(imza)
    sonuc = d["sonuc"]
    haf_haric = donem_mod.hafiza_haric()
    haf_deger = donem_mod.hafiza_deger()
    haf_ayrilan = donem_mod.hafiza_ayrilan()
    haf_tur = donem_mod.hafiza_tur()
    haf_kosul = donem_mod.hafiza_kosul()
    haf_turler = donem_tur.hafiza_turleri()
    haf_ad_ = donem_mod.hafiza_ad()
    # ONCEKI KARAR: bu calismada verilmis karar (geri donus ya da 01.2.4
    # "Onceki Onayli Kontrol"un yukledigi karar). Yeni calismada kaliplar,
    # anlamlari ve «Ayır» ile ayrilan gruplar hafizadan gelir.
    karar_kayit = durum.get("donem_bilgisi_karari")
    onceki = {str(x.get("kalip")): x for x in (karar_kayit or []) if isinstance(x, dict)}
    ayrik = list(durum.get("donem_ayrik") or []) if "donem_bilgisi_karari" in durum \
        else sorted(donem_mod.hafiza_ayrik())
    calisiyor = d["durum"] == "calisiyor"
    # AYRI YAZILISLAR: hafizada, dil modelinin ayirdigi (ailesi listede) ve
    # onceki kararda ayri satir olan yazilislar kendi satirina gecer.
    aileler = {k["kalip"] for k in liste if k["tur"] == "aile"}
    model_ayri = {a["yazilis"]: a for fam, m in sonuc.items() if fam in aileler
                  for a in (m.get("ayri") or [])}
    ayri = set(haf_ayri) | set(model_ayri) | {
        k for k in onceki if donem_mod.aile_adi(k) and not donem_mod.aile_mi(k)
        and not onceki[k].get("elle")}
    if ayri != set(haf_ayri):
        liste = donem_mod.kaliplar(adlar, tanimlar, ek=list(haf), ayri=ayri)
    satirlar = []

    def satir(kalip, tur, kolon, degerler, ornekler, oneri, kaynak, soru, notu,
              model, varsayilan_cikar=False, haric_oneri=(), olasi=False, zaman_tur="",
              kanit=None, celiski="", **ek):
        """ANLAM: onceki karar varsa o; yoksa oneri (dil modeli ya da
        hafiza). ONERI ayri gider: on yuz duzenlenmis satiri buna gore
        boyar. CIKAR: kullanicinin cikardigi satir (onceki kararda)."""
        o = onceki.get(kalip)
        b = bh.get(kalip) or {}
        hk = donem_mod.hafiza_anahtari(kalip, haf, haf_ayri) or kalip
        # YALNIZ IKILI ICINDE GECEN kalip (tek basina 0 kolon): satir uyari
        # tasir (on yuz sari gosterir). Kendiliginden CIKARILMAZ: hep ayni
        # parcanin yaninda gecen bir kisaltma da kendi anlamini tasiyabilir.
        uyari = uyari_ayrinti = ""
        if b.get("birlikte") and not b.get("tek"):
            ikililer = ", ".join(ik for ik, _n in b["birlikte"])
            uyari = "Yalnız %s içinde geçiyor" % ikililer
            uyari_ayrinti = ("Kolon adlarında yalnız %s içinde geçiyor, tek başına "
                             "geçmiyor. Orada dönem bilgisi değilse çıkarın." % ikililer)
        # OLASI: zaman bilgisi olduğu kesin olmayan satır (dil modelinin
        # sorusu var ya da dil modeli bakmadı). Tabloya baştan girmez;
        # kartın Adaylar sekmesinde durur, kullanıcı alırsa tabloya gelir.
        # Dil modelinin emin olduğu (sorusuz) kalıp, yalnız ikililer içinde
        # geçse de tabloya gelir; uyarısı satırda yazar. Hafızadan gelen
        # (önceden onaylanmış) olası sayılmaz.
        if uyari and kaynak not in ("hafiza", "model") and not ek.get("bekliyor"):
            olasi = True
        dusuk = ek.get("olasilik") == "dusuk"
        # KANIT ZAYIF: dil modelinin anlamıyla örnek tanımların çoğu
        # uyuşmuyorsa satır Adaylar'a düşer; neden emin olunamadığı yazar.
        kn = kanit if isinstance(kanit, dict) else {}
        if kaynak == "model" and not dusuk and kn.get("bakilan", 0) >= 2 \
                and kn.get("uyan", 0) < DONEM_KANIT_ESIGI * kn["bakilan"]:
            olasi = True
            if not soru:
                soru = ("Örnek tanımlardan yalnız %d / %d tanesi bu anlamla uyuşuyor; "
                        "anlamı kontrol edin." % (kn.get("uyan", 0), kn["bakilan"]))
        anlam, cikar = oneri, (varsayilan_cikar or olasi)
        if o is not None:
            anlam = "" if o.get("donem_degil") else str(o.get("anlam") or "")
            cikar = bool(o.get("cikar"))
        birlikte = b.get("birlikte") or []
        gecerli = {ik for ik, _n in birlikte}
        haric = o.get("haric") if (o is not None and "haric" in o) else haric_oneri
        # DEGER ANLAMLARI: kalibin anlamindan farkli yazilmis deger anlamlari
        # (onceki karar, yoksa hafiza). Yazilmayan deger kalibin anlamindan
        # yer tutucusu doldurularak gelir (on yuz hesaplar).
        deger_anlam = o.get("deger_anlam") if (o is not None and "deger_anlam" in o) \
            else haf_deger.get(hk)
        gecen = {str(x.get("deger")) for x in degerler or []}
        # GRUPTAN AYRILANLAR: yanlis gruplanmis degerler kendi satirinda,
        # kendi anlamiyla (ya da donem degil). Onceki karar, yoksa hafiza.
        ayrilan = o.get("ayrilan") if (o is not None and "ayrilan" in o) \
            else haf_ayrilan.get(hk)
        ayrilan = {str(dg): {"anlam": str((x or {}).get("anlam") or ""),
                             "cikar": bool((x or {}).get("cikar"))}
                   for dg, x in (ayrilan or {}).items()
                   if isinstance(x, dict) and (not gecen or str(dg) in gecen)}
        deger_anlam = {str(dg): str(an) for dg, an in (deger_anlam or {}).items()
                       if str(an or "").strip() and (not gecen or str(dg) in gecen)
                       and str(dg) not in ayrilan}
        # ZAMAN TURU: onceki karar, hafiza, dil modeli; yoksa pencere.
        ztur = (o.get("zaman_tur") if o is not None else "") or haf_tur.get(hk) \
            or zaman_tur or "pencere"
        if ztur not in ZAMAN_TUR_ADI:
            ztur = "pencere"
        # KOSULLU ANLAMLAR: adda belirli parca gecerse kalibin anlami
        # ({PARCA: anlam}); onceki karar, yoksa hafiza. Adaylar: kalibin
        # gectigi adlardaki harf parcalari, ornek degerleriyle.
        kosullu = o.get("kosullu") if (o is not None and "kosullu" in o) else haf_kosul.get(hk)
        kosullu = {str(p_).upper(): str(a_) for p_, a_ in (kosullu or {}).items()
                   if str(a_ or "").strip()}
        # BIRIMLI KALIP (<N>D): anlam birimdir ("<N> gün"); yon kolona aittir
        # (anlam turleri; bkz. donem_tur.py). Eski anlamdaki yon atilir.
        birimli = donem_tur.birimli_mi(kalip)
        birim_notu = ""
        if birimli:
            yeni_anlam = donem_tur.birim_anlami(anlam)
            if yeni_anlam != anlam and anlam:
                birim_notu = BIRIM_NOTU
            anlam = yeni_anlam
            oneri = donem_tur.birim_anlami(oneri)
        r = {"kalip": kalip, "tur": tur, "kolon": kolon, "degerler": degerler,
             "birimli": birimli, "birim_notu": birim_notu,
             "kosullu": kosullu, "kosul_adaylari": _kosul_adaylari(adlar, kalip, tanimlar),
             "ornekler": ornekler, "anlam": anlam, "oneri": oneri,
             "soru": soru if anlam == oneri else "", "not": notu if anlam == oneri else "",
             "kaynak": kaynak, "model": model, "cikar": cikar,
             "hafizada": bool(haf.get(hk)), "birlikte": birlikte,
             "tek": b.get("tek", kolon), "haric": sorted(set(haric or ()) & gecerli),
             "haric_oneri": sorted(set(haric_oneri or ()) & gecerli), "uyari": uyari,
             "olasi": bool(olasi), "deger_anlam": deger_anlam, "ayrilan": ayrilan,
             "zaman_tur": ztur, "aileye_kat": bool(o is not None and o.get("aileye_kat")),
             "uyari_ayrinti": uyari_ayrinti,
             "kanit": kn if kn.get("bakilan") else None,
             "celiski": celiski if anlam == oneri else ""}
        if birimli:
            ozel = {}
            if o is not None:
                ozel, _h = _ozel_tur_temizle(kalip, o.get("ozel_turler"))
            r["ozel_turler"] = [{"tur": t_, "ad": x_["ad"], "anlam": x_["anlam"],
                                 "yon": x_["yon"], "bicim": x_["bicim"]}
                                for t_, x_ in sorted(ozel.items())]
            r["anlam_turleri"] = donem_tur.kalip_turleri(
                kalip, anlam, ozel=ozel, haf=haf_turler,
                haf_anlam=haf.get(hk) or "", haf_ad=haf_ad_.get(hk) or "")
        r.update(ek)
        # KALIP OLMA OLASILIĞI (Adaylar sekmesi): yüksek = tabloda, kesin;
        # orta = dil modeli zaman bilgisi dedi ama emin değil (soru, zayıf
        # kanıt, yalnız ikili içinde); düşük = dil modeli zaman bilgisi
        # değil dedi; bakılmadı = dil modeli yorumlayamadı (iptal, hata).
        if not r.get("olasilik"):
            r["olasilik"] = ("yuksek" if not olasi else
                             "bakilmadi" if not kaynak else "orta")
        satirlar.append(r)

    for k in liste:
        kalip = k["kalip"]
        m = sonuc.get(kalip) or {}
        hk = donem_mod.hafiza_anahtari(kalip, haf, haf_ayri)
        h = haf.get(hk) or "" if hk else ""
        dor = k.get("deger_ornek") or {}
        degerler = [{"deger": v, "kolon": n,
                     "ornek": [{"kolon": a, "tanim": str(t)[:240]} for a, t in dor.get(v) or []]}
                    for v, n in k["degerler"]]
        ornekler = [{"kolon": a, "tanim": t[:240]} for a, t in k["ornekler"]]
        # AILE: satirda adlarda gecen yazilislar; ayri yazilis satiri
        # ailesini tasir.
        ek = {}
        if k["tur"] == "aile":
            ek["yazilislar"] = list(k.get("yazilislar") or [])
        elif k["tur"] == "yazilis":
            ek["aile"] = donem_mod.aile_adi(kalip)
        if h:
            # HAFIZADAKI KALIP: dil modeli hafizadaki anlamin bu veri setinin
            # tanimlariyla uyusmasini sayar. Uyusuyorsa (ya da dil modeli
            # bakamadiysa) tabloya hafizadaki anlamiyla gelir; uyusmuyorsa
            # Adaylar'da, nedeniyle. Bakilana kadar "yorumlaniyor".
            if not m and calisiyor and kalip not in onceki:
                satir(kalip, k["tur"], k["kolon"], degerler, ornekler, h, "hafiza", "", "", "",
                      haric_oneri=haf_haric.get(hk) or (), bekliyor=True, **ek)
                continue
            uyusmaz, kn = "", {}
            if m and str(m.get("hafiza_anlam") or "") == h:
                kn = m.get("kanit") or {}
                if not m.get("donem", True):
                    uyusmaz = ("Dil modeli bu veri setinde zaman bilgisi olmadığını düşünüyor"
                               + (": " + m["not"] if m.get("not") else "."))
                elif kn.get("bakilan", 0) >= 2 and kn.get("uyan", 0) < DONEM_KANIT_ESIGI * kn["bakilan"]:
                    uyusmaz = ("Hafızadaki anlamla örnek tanımlardan yalnız %d / %d tanesi "
                               "uyuşuyor; anlamı kontrol edin." % (kn.get("uyan", 0), kn["bakilan"]))
            if uyusmaz:
                satir(kalip, k["tur"], k["kolon"], degerler, ornekler, h, "hafiza", uyusmaz, "",
                      m.get("model", ""), haric_oneri=haf_haric.get(hk) or (), olasi=True,
                      kanit=kn, celiski=m.get("celiski", ""), **ek)
            else:
                satir(kalip, k["tur"], k["kolon"], degerler, ornekler, h, "hafiza", "", "", "",
                      haric_oneri=haf_haric.get(hk) or (), **ek)
            continue
        if k["tur"] == "yazilis":
            # Dil modelinin ailesinden ayirdigi yazilis: anlami o cevaptan.
            a = model_ayri.get(kalip)
            satir(kalip, k["tur"], k["kolon"], degerler, ornekler,
                  (a or {}).get("anlam", ""), "model" if a else "", "", "",
                  (sonuc.get(ek["aile"]) or {}).get("model", ""),
                  zaman_tur=(a or {}).get("tur") or "", **ek)
            continue
        # YALNIZ KESİN OLANLAR TABLOYA. Dil modeli henüz bakmadıysa satır gösterilmez; dönem
        # değil dediyse hiç gösterilmez; sorusu varsa OLASI listesine gider.
        # Dil modeli cevap vermediyse biçimden bulunanlar olası gelir.
        # Kullanıcının önceki kararı (geri dönüş) her durumda korunur.
        donem_mi = m.get("donem", True)
        if not m:
            # Dil modeli henüz bakmadı: satır "yorumlanıyor" olarak görünür,
            # cevap gelince dolar (ya da dönem değilse kalkar).
            if calisiyor and kalip not in onceki:
                satir(kalip, k["tur"], k["kolon"], degerler, ornekler, "", "", "", "", "",
                      bekliyor=True, **ek)
                continue
            satir(kalip, k["tur"], k["kolon"], degerler, ornekler, "", "", "", "", "",
                  olasi=True, **ek)
            continue
        if not donem_mi and (kalip not in onceki or onceki[kalip].get("cikar")):
            # DİL MODELİNE GÖRE DÖNEM DEĞİL: tabloya girmez ama gizlenmez;
            # Adaylar sekmesinde düşük olasılıkla durur, kullanıcı alabilir.
            satir(kalip, k["tur"], k["kolon"], degerler, ornekler,
                  m.get("anlam") or "", "model", m.get("soru", ""), m.get("not", ""),
                  m.get("model", ""), haric_oneri=m.get("haric") or (), olasi=True,
                  zaman_tur=m.get("tur") or "", kanit=m.get("kanit"),
                  celiski=m.get("celiski", ""), olasilik="dusuk", **ek)
            continue
        # Yan yana iki donem parcasi (ikili) kendiliginden tabloya girmez:
        # Adaylar'da durur, kullanici alirsa tabloya gelir.
        satir(kalip, k["tur"], k["kolon"], degerler, ornekler,
              (m.get("anlam") or "") if donem_mi else "", "model",
              m.get("soru", ""), m.get("not", ""), m.get("model", ""),
              haric_oneri=m.get("haric") or (),
              olasi=bool(m.get("soru")) or (k["tur"] == "ikili" and kalip not in onceki),
              zaman_tur=m.get("tur") or "", kanit=m.get("kanit"),
              celiski=m.get("celiski", ""), **ek)
    # TARAMA: dil modelinin rakamsiz kisaltmalar arasindan buldugu donem
    # parcalari (kalip = kisaltmanin kendisi).
    tara_bilgi = {x["parca"]: x for x in tara}
    for p_, b in sorted(d.get("bulunan", {}).items()):
        x = tara_bilgi.get(p_)
        if not x:
            continue
        orn = x.get("ornekler") or ([x["ornek"]] if x["ornek"][0] else [])
        satir(p_, "tarama", x["kolon"], [{"deger": p_, "kolon": x["kolon"]}],
              [{"kolon": a_, "tanim": str(t_)[:240]} for a_, t_ in orn],
              b.get("anlam", ""), "model", b.get("soru", ""), b.get("not", ""),
              b.get("model", ""), haric_oneri=b.get("haric") or (),
              olasi=bool(b.get("soru")), zaman_tur=b.get("tur") or "",
              kanit=b.get("kanit"), celiski=b.get("celiski", ""))
    # Onceki kararda olup artik listede olmayan (tarama sonucu bu surecte
    # bellekte yok) satir korunur; kullanicinin karari kaybolmaz.
    tespit = {s_["kalip"] for s_ in satirlar}
    for kalip, o in onceki.items():
        if not o.get("elle") and kalip not in tespit and kalip in tara_bilgi \
                and d["durum"] != "calisiyor":
            x = tara_bilgi[kalip]
            satir(kalip, "tarama", x["kolon"], [{"deger": kalip, "kolon": x["kolon"]}], [],
                  "", "", "", "", "")
    # Kullanicinin elle ekledigi kaliplar (geri donuste korunur).
    tespit = {s_["kalip"] for s_ in satirlar}
    for kalip, o in onceki.items():
        if o.get("elle") and kalip not in tespit:
            satir(kalip, "elle", 0, [], [], "", "", "", "", "", elle=True)
    notlar = []
    if (durum.get("_onceki_notlari") or {}).get("donem"):
        notlar.append(durum["_onceki_notlari"]["donem"])
    if d.get("iptal"):
        notlar.append("Dil modelini durdurdunuz. Yorumlanan kalıplar tabloda; yorumlanmayanlar "
                      "Adaylar sekmesinde, anlamlarını siz yazabilirsiniz.")
    if d["hata"]:
        notlar.append("Dil modeli cevap vermedi; anlamları kendiniz yazabilirsiniz. (%s)"
                      % d["hata"][:200])
    try:
        parcalar = _donem_parcalari(durum)
    except Exception:
        parcalar = []
    # ANLAM TURU SAYIMI: birimli kaliplarda her turun kac kolonun taniminda
    # gectigi (butun tanimlar; yon yoksa belirsiz).
    birimli_satir = {r_["kalip"]: r_ for r_ in satirlar if r_.get("birimli")}
    if birimli_satir:
        sayim = _donem_tur_sayimi(adlar, tanimlar, {
            k: (r_["anlam"] or r_["oneri"], r_.get("haric") or [], set(r_.get("ayrilan") or {}))
            for k, r_ in birimli_satir.items()})
        for k, r_ in birimli_satir.items():
            r_["tur_sayim"] = sayim.get(k, {}).get("sayim", {})
            r_["tur_ornek"] = sayim.get(k, {}).get("ornek", {})
    # HAFIZA NOTU: yazilisi yon tasimayan kalibin genel anlami ve veri
    # setlerindeki anlamlari (bkz. donem_yon_kaydet).
    haf_genel, haf_vs = donem_mod.hafiza_genel(), donem_mod.hafiza_vs()
    vs_ad = str(durum.get("veri_seti") or "")
    for r in satirlar:
        hk = donem_mod.hafiza_anahtari(r["kalip"], haf, haf_ayri) or r["kalip"]
        if haf_genel.get(hk) or haf_vs.get(hk):
            r["hafiza_genel"] = haf_genel.get(hk, "")
            r["hafiza_vs"] = {a: b for a, b in (haf_vs.get(hk) or {}).items() if a != vs_ad}
    return {"baslik": DONEM_BASLIK, "yonerge": DONEM_YONERGE, "sutunlar": DONEM_SUTUNLAR,
            "satirlar": satirlar, "parcalar": parcalar, "ayrik": ayrik,
            "yon": yon_bilgisi(),
            "dm": "calisiyor" if calisiyor else ("hata" if d["durum"] == "hata" else "bitti"),
            "ilerleme": {"gecen": d["gecen"]} if calisiyor else None,
            "not": " ".join(notlar)}


def donem_alani(durum):
    """On yuz yoklamasi icin (beklemez)."""
    return _donem_alani(durum)


def donem_plan(durum):
    if _kontrol_atlandi(durum):
        return _kontrol_atla_plani(durum)
    if _onceki_sirasi(durum, "donem") and _donem_onceki_dene(durum) is None:
        return ""
    try:
        alan = _donem_alani(durum)
    except Exception:
        alan = None
    if not alan or (not alan["satirlar"] and not alan.get("parcalar")):
        durum["_plan_otomatik"] = True
        durum["_secim_alani"] = None
        durum["donem_bilgisi"] = {}
        return ("Kolon adlarında dönem bilgisi taşıyan parça bulunmadı; bu adım "
                "atlandı.")
    durum["_secim_alani"] = _adim_karti("donem", {"donem": alan}, DONEM_DUGME, "")
    return ""


def _donem_karari_isle(durum, karar, alan):
    """Donem kararini denetler ve isler; yan etkisi yok (durum, hafiza ve
    gecmis degismez). Gecersiz satir varsa AdimHatasi. Doner: islenmis
    karar (donem_uygula yazar; onceki onayli kontrolun kuru denemesi de
    bunu cagirir)."""
    gecerli = {s_["kalip"] for s_ in alan["satirlar"]}
    # Kolon adlarinda gecen degerler (deger anlami yalniz bunlara yazilir).
    adlarda = {s_["kalip"]: {str(x.get("deger")) for x in s_.get("degerler") or []}
               for s_ in alan["satirlar"]}
    parca_adlari = {str(p_.get("parca")) for p_ in alan.get("parcalar") or []}
    bh = donem_mod.birlikte_haritasi(*_donem_kaynak(durum))
    gelen = []
    if isinstance(karar, dict):
        # Elle eklenen kalip (karttaki listede olmayabilir) de gecer.
        gelen = [g for g in (karar.get("donem") or [])
                 if isinstance(g, dict) and (str(g.get("kalip")) in gecerli or g.get("elle"))]
    hatalar = []
    # AILEYE KATILAN: ailesinden ayrilmis yazilis satiri ("M<N>") ailesine
    # geri katildi; degerleri ailenin degeri sayilir, kendisi satir olmaz.
    aileler_gelen = {str(g.get("kalip")) for g in gelen if not g.get("aileye_kat")}
    katilan = {}                        # aile -> [yazilis]
    for g in gelen:
        k = str(g.get("kalip") or "")
        a = donem_mod.aile_adi(k)
        if g.get("aileye_kat") and a and a != k and a in aileler_gelen:
            katilan.setdefault(a, []).append(k)
    katilan_hepsi = {k for v in katilan.values() for k in v}
    bilgi, kayit, haric_harita, deger_harita, tur_harita = {}, [], {}, {}, {}
    kosul_harita = {}                           # kalip -> {PARCA: anlam}
    tur_kayit = {}                              # birimli kalip -> {tur: {"ad", "anlam"}}
    ayrilan_harita, ayrilan_bilgi = {}, {}      # grup -> uyeler; uye -> anlam
    gorulen = set()
    cikan = 0
    cikan_kaliplar = []
    for g in gelen:
        if str(g.get("kalip") or "") in katilan_hepsi:
            kayit.append({"kalip": str(g["kalip"]), "aileye_kat": True})
            continue
        elle = bool(g.get("elle"))
        cikar = bool(g.get("cikar"))
        kalip = re.sub(r"\s+", "", str(g.get("kalip") or "")).upper() if elle \
            else str(g["kalip"])
        anlam = re.sub(r"\s+", " ", str(g.get("anlam") or "")).strip()
        if elle and (cikar or (not kalip and not anlam)):
            continue                      # cikarilan ya da bos birakilmis elle satir
        if not kalip:
            hatalar.append("Elle eklenen satırda kalıp boş.")
            continue
        if kalip in gorulen:
            hatalar.append("%s: birden fazla satırda." % kalip)
            continue
        gorulen.add(kalip)
        # ELLE EKLENEN, ADLARDA GEÇMEYEN kalıp da kabul edilir:
        # bu çalışmada bir kolonu etkilemez, hafızaya yazılır; adında geçen
        # bir veri seti gelince tabloya anlamıyla gelir. Biçimi geçerli olmalı.
        if elle and not donem_mod.kalip_adlarda(kalip, alan.get("parcalar") or []) \
                and donem_mod.kalip_deseni(kalip) is None:
            hatalar.append("%s: geçerli bir kalıp değil (harf, rakam, <N>, <NN> ya da <N2>)." % kalip)
            continue
        # HARIC: yalniz kalibin gercekten birlikte gectigi ikililer gecer.
        ikililer = {ik for ik, _n in (bh.get(kalip) or {}).get("birlikte") or []}
        haric = sorted({str(x).strip().upper() for x in (g.get("haric") or [])} & ikililer)
        # DEGER ANLAMLARI: yalniz kaliba uyan degerler; kalibin anlamindan
        # uretilenle ayni olan yazilmaz (kalip anlami degisince o da degissin).
        desen = donem_mod.kalip_deseni(kalip)
        gecen = adlarda.get(kalip) or {x for x in parca_adlari if desen and desen.match(x)}
        for y in katilan.get(kalip, ()):
            gecen = set(gecen) | adlarda.get(y, set())
        deger_anlam = {}
        for dg, an in (g.get("deger_anlam") or {}).items() \
                if isinstance(g.get("deger_anlam"), dict) else ():
            dg = re.sub(r"\s+", "", str(dg or "")).upper()
            an = re.sub(r"\s+", " ", str(an or "")).strip()
            if not dg or not an or desen is None or not desen.match(dg) or dg not in gecen:
                continue
            if an == donem_mod.deger_anlami(kalip, anlam, dg):
                continue
            if donem_mod.yer_tutucu_hatasi(dg, an) and not cikar:
                hatalar.append("%s (%s): değerin anlamında yer tutucu olamaz; sayıyı "
                               "yazın." % (kalip, dg))
                continue
            deger_anlam[dg] = an
        # GRUPTAN AYRILANLAR: yalniz bu kalibin adlarda gecen degerleri.
        # Donem kalanin anlami dolu ve yer tutucusuz olmali; grup
        # cikarilsa da ayrilan kendi kararini tasir.
        ayrilan = {}
        ham_ayr = g.get("ayrilan") if isinstance(g.get("ayrilan"), dict) else {}
        for dg, x in ham_ayr.items():
            dg = re.sub(r"\s+", "", str(dg or "")).upper()
            if not isinstance(x, dict) or desen is None or not desen.match(dg) \
                    or dg not in gecen:
                continue
            an = re.sub(r"\s+", " ", str(x.get("anlam") or "")).strip()
            ay_cikar = bool(x.get("cikar"))
            if not ay_cikar:
                if not an:
                    hatalar.append("%s: gruptan ayrılan %s için anlam boş; yazın ya "
                                   "da çıkarın." % (kalip, dg))
                    continue
                if donem_mod.yer_tutucu_hatasi(dg, an):
                    hatalar.append("%s: gruptan ayrılan %s anlamında yer tutucu "
                                   "olamaz; sayıyı yazın." % (kalip, dg))
                    continue
                ayrilan_bilgi[dg] = an
            ayrilan[dg] = {"anlam": an, "cikar": ay_cikar}
            deger_anlam.pop(dg, None)
        if ayrilan:
            ayrilan_harita[kalip] = ayrilan
        zaman_tur = str(g.get("zaman_tur") or "")
        zaman_tur = zaman_tur if zaman_tur in ZAMAN_TUR_ADI else "pencere"
        # BIRIMLI KALIP: anlam birim (yon atilir); ozel anlam turleri.
        ozel = {}
        if donem_tur.birimli_mi(kalip):
            anlam = donem_tur.birim_anlami(anlam)
            ozel, oh = _ozel_tur_temizle(kalip, g.get("ozel_turler"))
            if not cikar:
                hatalar.extend(oh)
            tur_kayit[kalip] = dict(
                {t_: {"ad": donem_tur.TUR_ADI[t_], "anlam": donem_tur.tur_anlami(t_, anlam),
                      "yon": donem_tur.TUR_YON[t_], "bicim": donem_tur.TUR_BICIM[t_]}
                 for t_ in donem_tur.SABIT_KODLAR}, **ozel)
        # KOSULLU ANLAMLAR: {PARCA: anlam}; parca harf ve rakam, anlamin yer
        # tutuculari kalibin anlami gibi denetlenir.
        kosullu = _kosul_temizle(g.get("kosullu"))
        if not cikar:
            for p_, an in sorted(kosullu.items()):
                yt_ = donem_mod.yer_tutucu_hatasi(kalip, an)
                if yt_:
                    hatalar.append("%s (adda %s geçerse): %s" % (_donem_kalip_gorunur(kalip), p_, yt_))
        if cikar:
            kayit.append({"kalip": kalip, "anlam": anlam, "elle": False, "cikar": True,
                          "haric": haric, "deger_anlam": deger_anlam,
                          "ayrilan": ayrilan, "zaman_tur": zaman_tur, "kosullu": kosullu})
            cikan += 1
            cikan_kaliplar.append(kalip)
            continue
        if not anlam:
            hatalar.append("%s: anlam boş; anlamını yazın ya da satırı çıkarın." % kalip)
            continue
        yt = donem_mod.yer_tutucu_hatasi(kalip, anlam)
        if yt:
            hatalar.append("%s: %s" % (kalip, yt))
            continue
        kayit.append({"kalip": kalip, "anlam": anlam, "elle": elle, "cikar": False,
                      "haric": haric, "deger_anlam": deger_anlam, "ayrilan": ayrilan,
                      "zaman_tur": zaman_tur, "kosullu": kosullu,
                      "ozel_turler": [{"tur": t_, "ad": x_["ad"], "anlam": x_["anlam"],
                                       "yon": x_["yon"], "bicim": x_["bicim"]}
                                      for t_, x_ in sorted(ozel.items())]})
        bilgi[kalip] = anlam
        kosul_harita[kalip] = kosullu
        tur_harita[kalip] = zaman_tur
        haric_harita[kalip] = haric
        deger_harita[kalip] = deger_anlam
    for dg in ayrilan_bilgi:
        if dg in gorulen:
            hatalar.append("%s: hem gruptan ayrılmış hem ayrı bir satırda." % dg)
    if hatalar:
        raise AdimHatasi("Şu satırlar onaylanamadı:\n" + "\n".join(hatalar))
    return {"bilgi": bilgi, "kayit": kayit, "haric_harita": haric_harita,
            "deger_harita": deger_harita, "tur_harita": tur_harita, "kosul_harita": kosul_harita,
            "ayrilan_harita": ayrilan_harita, "ayrilan_bilgi": ayrilan_bilgi,
            "cikan": cikan, "cikan_kaliplar": cikan_kaliplar,
            "katilan": katilan, "katilan_hepsi": katilan_hepsi,
            "tur_kayit": {k: v for k, v in tur_kayit.items() if k in bilgi}}


def donem_uygula(durum):
    """Tabloda kalan (cikarilmamis) her satir bu calismanin donem bilgisine
    (durum["donem_bilgisi"]: {kalip: anlam}) ve kisaltma hafizasina yazilir
    (eklenir ya da guncellenir). Cikarilan satir kullanilmaz, hafizaya
    yazilmaz; hafizada duruyorsa HAFIZADAN DA SILINIR (hafizada yalniz
    onaylananlar durur). Bu tabloda olmayan, daha once
    onaylanmis kayitlara dokunulmaz. Geri donuste cikarilan satir cikarilmis
    olarak gelir. Kalan satirda anlam bos ya da yer tutucusu gecersizse
    onaylanmaz."""
    karar = durum.pop("_dogrulama_karari", None)
    onceki = durum.pop("_onceki_uygula", None) == "donem"
    if _kontrol_atlandi(durum):
        durum["donem_bilgisi"] = {}
        durum["donem_haric"] = {}
        durum["donem_deger_anlam"] = {}
        durum["donem_ayrilan"] = {}
        durum["donem_turleri"] = {}
        durum["donem_kosul"] = {}
        return KONTROL_ATLANDI
    alan = _donem_alani(durum, baslat=not onceki)
    k_ = _donem_karari_isle(durum, karar, alan)
    bilgi, kayit = k_["bilgi"], k_["kayit"]
    haric_harita, deger_harita, tur_harita = k_["haric_harita"], k_["deger_harita"], k_["tur_harita"]
    ayrilan_harita, ayrilan_bilgi = k_["ayrilan_harita"], k_["ayrilan_bilgi"]
    cikan, cikan_kaliplar = k_["cikan"], k_["cikan_kaliplar"]
    katilan, katilan_hepsi = k_["katilan"], k_["katilan_hepsi"]
    grup_bilgi = dict(bilgi)
    # Ayrilan uye calismada kendi kalibi olarak kullanilir (grubun deseni
    # onu kapsamaz, bkz. _aciklama_girdileri); hafizada grubun altinda durur.
    bilgi.update(ayrilan_bilgi)
    durum["donem_bilgisi"] = bilgi
    durum["donem_haric"] = {k: v for k, v in haric_harita.items() if v}
    durum["donem_deger_anlam"] = {k: v for k, v in deger_harita.items() if v}
    durum["donem_ayrilan"] = {k: sorted(v) for k, v in ayrilan_harita.items()}
    durum["donem_turleri"] = dict(tur_harita)
    durum["donem_kosul"] = {k: v for k, v in k_["kosul_harita"].items() if v}
    # ANLAM TURLERI (birimli kaliplar): {kalip: {tur: {"ad", "anlam"}}};
    # 01.2.4.3 her kolonun turunu bunlardan secer, 01.2.4.4 tur basina
    # yazilis verir.
    durum["donem_anlam_turleri"] = k_["tur_kayit"]
    durum["donem_bilgisi_karari"] = kayit
    # Ayrilan gruplar (kartta Ayir): sonraki acilista kendiliginden
    # birlesmesin. Hafizaya da yazilir (yeni calismada gelir): bu calismada
    # gorulen gruplarin isareti konur ya da kalkar.
    durum["donem_ayrik"] = sorted({str(x) for x in ((karar or {}).get("donem_ayrik") or [])
                                   if str(x).strip()}) if isinstance(karar, dict) else []
    gorulen_gruplar = {str(p_.get("grup")) for p_ in (alan.get("parcalar") or [])
                       if isinstance(p_, dict) and p_.get("grup")}
    ayrik_hata = donem_mod.hafizaya_ayrik_yaz(gorulen_gruplar, set(durum["donem_ayrik"]) & gorulen_gruplar)
    durum.pop("parca_bilgisi", None)
    # Ailesinden ayri satirda onaylanan yazilis ("M<N>") hafizada ayri
    # isaretlenir: sonraki calismada da aileye katilmaz.
    ayri = {k for k in grup_bilgi if donem_mod.aile_adi(k) and not donem_mod.aile_mi(k)}
    hata = donem_mod.hafizaya_yaz(grup_bilgi, haric_harita, deger_harita,
                                  {k: ayrilan_harita.get(k) or {} for k in grup_bilgi},
                                  tur_harita, ayri) if grup_bilgi else None
    # Kosullu anlamlar hafizaya (bos olan kalibin kosullulari kalkar).
    if grup_bilgi and not hata:
        hata = donem_mod.hafizaya_kosul_yaz({k: k_["kosul_harita"].get(k, {}) for k in grup_bilgi})
    # Anlam turlerinin adi ve anlami hafizaya (yazilis 01.2.4.4'te). Kartta
    # kaldirilan ozel tur hafizadan da kalkar.
    if k_["tur_kayit"] and not hata:
        haf_t = donem_tur.hafiza_turleri()
        yaz_t, eski_n = {}, []
        for k, v in k_["tur_kayit"].items():
            yaz_t[k] = {t_: dict(x_) for t_, x_ in v.items()}
            for t_ in (haf_t.get(k) or {}):
                if t_ not in donem_tur.SABIT_KODLAR and t_ not in v:
                    yaz_t[k][t_] = None
            # ONCEKI SURUMUN "sonra" KAYDI (bicim yok, yazilis N<N>D): o
            # surumde sonra hem "N gün sonra" hem "önümüzdeki N gün" icin
            # kullanildi; yazilis hangi anlamda ogretildigi belli degil.
            # Yazilis turden kalkar; hafizaya kendi kalibi olarak yazilmis
            # N<N>D ("<N> gün sonra") da silinir. Sonraki onayda sonraki
            # N, sonra A yazilisini alir.
            if donem_tur.eski_sonra_mi(k, (haf_t.get(k) or {}).get("sonra")):
                yaz_t[k].setdefault("sonra", {})["yeni_adda"] = ""
                y_ = str(haf_t[k]["sonra"]["yeni_adda"])
                if donem_tur.anlamdaki_tur(donem_mod.hafiza().get(y_) or "") == "sonra":
                    eski_n.append(y_)
        hata = donem_tur.hafizaya_turler_yaz(yaz_t)
        if eski_n and not hata:
            _n, hata = donem_mod.hafizadan_sil(eski_n)
    # Yeni adda yazilis bu adimda degil: 01.2.4.4 Kolon Adlari'nda verilir ve
    # onun onayinda hafizaya yazilir (hafizadaki yazilisa burada dokunulmaz).
    # Cikarilan aile, hafizada ailenin adina katilan yazilis kayitlariyla
    # birlikte silinir (ayri isaretli olanlar haric).
    haf_ayri = donem_mod.hafiza_ayri()
    haf_once = donem_mod.hafiza()
    uyeler = {k: [y for y in donem_mod.aile_uyeleri(k) if y not in haf_ayri and y not in grup_bilgi]
              for k in cikan_kaliplar}
    # Hafizada kaydi olan cikarilan kalip sayisi (aile kendi adiyla ya da
    # bir yazilisinin kaydiyla).
    silinecek = sum(1 for k in cikan_kaliplar
                    if k in haf_once or any(y in haf_once for y in uyeler[k]))
    _sayi_sil, sil_hata = donem_mod.hafizadan_sil(
        list(cikan_kaliplar) + [y for k in cikan_kaliplar for y in uyeler[k]])
    silinen = 0 if sil_hata else silinecek
    # Aileye katilan yazilisin hafizadaki ayri kaydi silinir; sonraki
    # calismada ailesiyle gelir.
    _n, kat_hata = donem_mod.hafizadan_sil(sorted(katilan_hepsi))
    metin = "%d dönem kalıbı onaylandı" % len(grup_bilgi)
    if grup_bilgi and not hata:
        metin += " ve hafızaya kaydedildi"
    disi_sayi = sum(1 for v in ayrilan_harita.values() for x in v.values() if x["cikar"])
    ozel_sayi = sum(len(v) for v in deger_harita.values()) + \
        sum(1 for v in ayrilan_harita.values() for x in v.values() if not x["cikar"])
    if ozel_sayi:
        metin += "; %d değerin kendi anlamı var" % ozel_sayi
    if disi_sayi:
        metin += "; %d değer dönem değil" % disi_sayi
    if katilan_hepsi:
        metin += "; %d yazılış ailesine katıldı" % len(katilan_hepsi)
    if cikan:
        metin += "; %d kalıp çıkarıldı" % cikan
        if silinen:
            metin += ", bunların %d tanesi hafızadan da silindi" % silinen
    hatalar = " ".join(h for h in (hata, sil_hata, kat_hata, ayrik_hata) if h)
    if isinstance(karar, dict):
        _kontrol_karar_yaz(durum, "donem", karar)
    (durum.get("_onceki_notlari") or {}).pop("donem", None)
    metin = metin + "." + (" " + hatalar if hatalar else "")
    return _onceki_metni(metin) if onceki else metin


def donem_anlam_oner(durum, kalip, kayitli=None):
    """KULLANICININ TABLOYA ALDIGI ya da ekledigi kalibin anlamini yazar
    (anlam kutusu bos kaldiginda kart ister). Hafizada anlami varsa o;
    yoksa dil modeli kalibin adlardaki degerlerine ve ornek tanimlara
    bakar ve "donem" false olsa bile anlam yazar. Calisma ve oturum dosyasi
    degismez. Doner: {"tamam", "anlam", "tur", "kanit", "not", "soru",
    "celiski", "kaynak", "model"} ya da {"tamam": False, "hata"}.
    kayitli: [{"kalip", "anlam"}] kullanicinin kaydettigi oteki satirlar;
    verilirse (cakisan anlam yeniden yaziliyor) hafiza atlanir ve dil
    modeli bunlardan farkli bir anlam yazar."""
    kalip = re.sub(r"\s+", "", str(kalip or "")).upper()
    if not kalip or donem_mod.kalip_deseni(kalip) is None:
        return {"tamam": False, "hata": "Geçerli bir kalıp yok."}
    kayitli = [(re.sub(r"\s+", "", str(x.get("kalip") or "")).upper(),
                re.sub(r"\s+", " ", str(x.get("anlam") or "")).strip())
               for x in (kayitli or []) if isinstance(x, dict)]
    kayitli = [(k_, a_) for k_, a_ in kayitli if k_ and a_ and k_ != kalip]
    haf = donem_mod.hafiza()
    hk = donem_mod.hafiza_anahtari(kalip, haf, donem_mod.hafiza_ayri())
    if hk and haf.get(hk) and not kayitli:
        return {"tamam": True, "anlam": haf[hk], "tur": donem_mod.hafiza_tur().get(hk) or "",
                "kanit": None, "not": "", "soru": "", "celiski": "", "kaynak": "hafiza",
                "model": ""}
    adlar, tanimlar = _donem_kaynak(durum)
    k = donem_mod.tek_kalip(adlar, tanimlar, kalip)
    if not k:
        return {"tamam": False, "hata": "%s kolon adlarında geçmiyor; anlamını siz yazın." % kalip}
    sonuc, hata = llm_mod.donem_yorumla([k], zorunlu_anlam=True, kayitli=kayitli)
    m = sonuc.get(k["kalip"]) or {}
    if not m.get("anlam"):
        return {"tamam": False, "hata": hata or "Dil modeli anlam yazmadı; anlamı siz yazın."}
    m["anlam"] = donem_mod.anlam_duzelt(k["kalip"], m["anlam"])
    return {"tamam": True, "anlam": m["anlam"], "tur": m.get("tur") or "",
            "kanit": m.get("kanit"), "not": m.get("not", ""), "soru": m.get("soru", ""),
            "celiski": m.get("celiski", ""), "kaynak": "model", "model": m.get("model", ""),
            "donem": bool(m.get("donem", True))}


def donem_kaydet(durum, g):
    """TEK SATIRI KAYDET: karttaki bir satiri (kalip, anlam, tur, haric
    ikililer, deger anlamlari, gruptan ayrilanlar) onayi beklemeden
    hafizaya yazar; sonraki acilista ve sonraki calismalarda "Hafizadan"
    gelir. Calismanin donem bilgisi onayla yazilir (bu cagri degistirmez).
    Doner: (tamam, mesaj, onceki): onceki kaydetmeden onceki hafiza kaydi
    (Kaydi Geri Al bunu yazar)."""
    g = g if isinstance(g, dict) else {}
    kalip = re.sub(r"\s+", "", str(g.get("kalip") or "")).upper()
    anlam = re.sub(r"\s+", " ", str(g.get("anlam") or "")).strip()
    if not kalip or donem_mod.kalip_deseni(kalip) is None:
        return False, "Geçerli bir kalıp yok.", None
    if donem_tur.birimli_mi(kalip):
        anlam = donem_tur.birim_anlami(anlam)
    if not anlam:
        return False, "%s: anlam boş; önce anlamı yazın." % kalip, None
    yt = donem_mod.yer_tutucu_hatasi(kalip, anlam)
    if yt:
        return False, "%s: %s" % (kalip, yt), None
    adlar, tanimlar = _donem_kaynak(durum)
    desen = donem_mod.kalip_deseni(kalip)
    ikililer = {ik for ik, _n in (donem_mod.birlikte_haritasi(adlar, tanimlar).get(kalip) or {})
                .get("birlikte") or []}
    haric = sorted({str(x).strip().upper() for x in (g.get("haric") or [])} & ikililer)
    deger_anlam, ayrilan = {}, {}
    for dg, an in (g.get("deger_anlam") or {}).items() \
            if isinstance(g.get("deger_anlam"), dict) else ():
        dg = re.sub(r"\s+", "", str(dg or "")).upper()
        an = re.sub(r"\s+", " ", str(an or "")).strip()
        if dg and an and desen.match(dg) and an != donem_mod.deger_anlami(kalip, anlam, dg) \
                and not donem_mod.yer_tutucu_hatasi(dg, an):
            deger_anlam[dg] = an
    for dg, x in (g.get("ayrilan") or {}).items() if isinstance(g.get("ayrilan"), dict) else ():
        dg = re.sub(r"\s+", "", str(dg or "")).upper()
        if isinstance(x, dict) and dg and desen.match(dg) and x.get("cikar"):
            ayrilan[dg] = {"anlam": "", "cikar": True}
            deger_anlam.pop(dg, None)
    zaman_tur = str(g.get("zaman_tur") or "")
    zaman_tur = zaman_tur if zaman_tur in ZAMAN_TUR_ADI else "pencere"
    kosullu = _kosul_temizle(g.get("kosullu"))
    for p_, an in sorted(kosullu.items()):
        yt_ = donem_mod.yer_tutucu_hatasi(kalip, an)
        if yt_:
            return False, "%s (adda %s geçerse): %s" % (kalip, p_, yt_), None
    ayri = {kalip} if donem_mod.aile_adi(kalip) and not donem_mod.aile_mi(kalip) else set()
    onceki = _donem_hafiza_kaydi(kalip)
    hata = donem_mod.hafizaya_yaz({kalip: anlam}, {kalip: haric}, {kalip: deger_anlam},
                                  {kalip: ayrilan}, {kalip: zaman_tur}, ayri) \
        or donem_mod.hafizaya_kosul_yaz({kalip: kosullu})
    if hata:
        return False, hata, None
    return True, "%s kaydedildi." % kalip, onceki


def _donem_hafiza_kaydi(kalip):
    """Kalibin hafizadaki kaydi (kaydetmeden onceki hal; geri almada
    yazilir). Hafizada yoksa anlam bos."""
    return {"kalip": kalip, "anlam": str(donem_mod.hafiza().get(kalip) or ""),
            "haric": list(donem_mod.hafiza_haric().get(kalip) or []),
            "deger_anlam": dict(donem_mod.hafiza_deger().get(kalip) or {}),
            "ayrilan": dict(donem_mod.hafiza_ayrilan().get(kalip) or {}),
            "zaman_tur": str(donem_mod.hafiza_tur().get(kalip) or ""),
            "kosullu": dict(donem_mod.hafiza_kosul().get(kalip) or {}),
            "ayri": kalip in donem_mod.hafiza_ayri()}


def donem_kayit_geri(durum, onceki):
    """KAYDI GERI AL: Kaydet'in hafizaya yazdigini geri alir. onceki:
    donem_kaydet'in dondurdugu, kaydetmeden onceki kayit. Hafizada kayit
    yoktuysa kalip hafizadan silinir; vardiysa eski hali yazilir.
    Calismanin donem bilgisi degismez. Doner: (tamam, mesaj)."""
    o = onceki if isinstance(onceki, dict) else {}
    kalip = re.sub(r"\s+", "", str(o.get("kalip") or "")).upper()
    if not kalip or donem_mod.kalip_deseni(kalip) is None:
        return False, "Geçerli bir kalıp yok."
    anlam = str(o.get("anlam") or "").strip()
    if not anlam:
        _n, hata = donem_mod.hafizadan_sil([kalip])
        return (False, hata) if hata else (True, "%s kaydı geri alındı (hafızadan silindi)." % kalip)
    tur = str(o.get("zaman_tur") or "")
    hata = donem_mod.hafizaya_yaz(
        {kalip: anlam}, {kalip: list(o.get("haric") or [])},
        {kalip: dict(o.get("deger_anlam") or {})}, {kalip: dict(o.get("ayrilan") or {})},
        {kalip: tur} if tur else None, {kalip} if o.get("ayri") else set()) \
        or donem_mod.hafizaya_kosul_yaz({kalip: dict(o.get("kosullu") or {})})
    return (False, hata) if hata else (True, "%s kaydı geri alındı (hafızadaki önceki hâli yazıldı)." % kalip)


def donem_hafiza_ekle(durum, kalip, anlam):
    """KOLON ADLARINDA GECMEYEN donem kalibini yalniz hafizaya yazar; bu
    calismayi etkilemez. Adinda bu kalip gecen bir veri seti geldiginde
    tabloya hafizadan, anlamiyla gelir. Adlarda geciyorsa reddedilir (tabloya
    eklenmeli). Doner: (tamam, mesaj)."""
    kalip = re.sub(r"\s+", "", str(kalip or "")).upper()
    anlam = re.sub(r"\s+", " ", str(anlam or "")).strip()
    if not kalip or not anlam:
        return False, "Kalıp ve anlam ikisi de dolu olmalı."
    if donem_mod.kalip_deseni(kalip) is None:
        return False, "%s geçerli bir kalıp değil." % kalip
    yt = donem_mod.yer_tutucu_hatasi(kalip, anlam)
    if yt:
        return False, "%s: %s" % (kalip, yt)
    adlar, tanimlar = _donem_kaynak(durum)
    if donem_mod.kalip_adlarda(kalip, donem_mod.parca_listesi(adlar, tanimlar)):
        return False, ("%s bu veri setinin kolon adlarında geçiyor; tabloya ekleyin "
                       "(onaylayınca hafızaya da yazılır)." % kalip)
    hata = donem_mod.hafizaya_yaz({kalip: anlam})
    if hata:
        return False, hata
    return True, ("%s hafızaya eklendi. Adında bu kalıp geçen bir veri setinde "
                  "tabloya anlamıyla gelir." % kalip)


# ---------------------------------------------------------------------------
# 01.2.4.2 AD PARCALARI: kolon adlarindaki rakamsiz parcalarin anlami, turu
# ve adlarda kullanilacak standart yazilisi. Anlami dil modeli adin
# yapisindan kurar, sozluk tanimlarini kanit olarak oylar; proje hafizasinda
# onaylisi olan parca dil modeline gitmez, oneri olarak dolu gelir. Yazimi
# birbirine yakin ya da anlami ayni olan parcalar Yazim Sorunlari'nda yan
# yana durur; kullanici ayni mi farkli mi oldugunu soyler. Her parca ve
# her cift onaylanmadan adim gecilmez. Sonuc durum["parca_bilgisi"]
# ({PARCA: {anlam, tur, standart}}): Kolon Kartlari ve Kolon Adlari
# bunu okur.
# ---------------------------------------------------------------------------
PARCA_BASLIK = ADIM_ADI["parca"]
PARCA_YONERGE = [
    "Kolon adlarındaki sayısız parçalar (kısaltmalar ve sözcükler) burada. "
    "Dil modeli her parçanın anlamını önce yazılışından ve yaygın kısaltma "
    "bilgisinden kurar, sözlükteki örnek tanımları kanıt olarak sayar; "
    "tanımların çoğu uyuşmuyorsa ya da emin değilse satır «Kontrol Edin» "
    "olarak işaretlenir. Proje hafızasında onaylı anlamı olan parça dil "
    "modeline gitmez, «Hafızadan» önerisiyle gelir; değiştirebilirsiniz.",
    "Her satırın anlamını ve adlarda kullanılacak standart yazılışını "
    "kontrol edip onaylayın. Parçanın türünü (konu, ölçü, istatistik gibi; "
    "kolon kartında hangi alana gideceğini ve yeni addaki yerini belirler) "
    "dil modeli seçer, ekranda gösterilmez; 01.2.4.4 Kolon Adları'nda dil "
    "modeli yeni adlara ve onaylı açıklamalara bakıp yanlış türü düzeltir. Yazım Sorunları sekmesinde yazımı "
    "birbirine yakın ya da anlamı aynı çıkan parçalar var: aynı şeyi "
    "anlatıyorlarsa «Aynı» deyip adlarda hangi yazılışın kullanılacağını "
    "seçin, değilse «Farklı» deyin.",
    "Bütün parçalar ve çiftler onaylanınca devam edilir; onaylananlar proje "
    "hafızasına yazılır ve sonraki çalışmalarda öneri olarak gelir."]
PARCA_SUTUNLAR = (
    "Parça: kolon adında geçen yazılış; altında kaç kolonda geçtiği ve en "
    "sık yanında duran parçalar. «i» dil modelinin baktığı örnek tanımları "
    "gösterir.\n"
    "Anlam: parçanın kendi anlamı, kısa ve küçük harfle (işlem, tutar, "
    "kredi kartı). Tanımda geçip parçada karşılığı olmayan bilgi buraya "
    "yazılmaz; o bilgi Kolon Kartları'nda kolonun kendisine eklenir. "
    "Üstündeki satır önerinin nereden geldiğini yazar.\n"
    "Ek parçalar (PER, BY): arkasındaki parçaya bağlanır; anlamda "
    "[parça] o parçanın yerini tutar ([parça]lık, [parça] başına).\n"
    "Standart: yeni kolon adlarında bu anlam için kullanılacak yazılış; "
    "büyük harf ve rakam, en çok 12 karakter. Varsayılan parçanın "
    "kendisidir. Anlamı farklı iki parça aynı standardı alamaz.\n"
    "Onay: satır kontrol edildi. Onaylı satırda bir şey değiştirirseniz "
    "onay kalkar.")
PARCA_DUGME = {"bos": "Ad Parçalarını Onayla ve Devam Et"}
PARCA_TUR_ADI = {k: a for k, a, _c in parca_mod.TURLER}
PARCA_KANIT_ESIGI = DONEM_KANIT_ESIGI


def _zaman_desenleri(durum):
    """Zaman Parcalari'nda onaylanan kaliplarin desenleri (bu parcalar Ad
    Parcalari'nda yer almaz)."""
    cikti = []
    ayrilan = durum.get("donem_ayrilan") or {}
    for k, v in (durum.get("donem_bilgisi") or {}).items():
        r = donem_mod.kalip_deseni(k)
        if r is not None and str(v or "").strip():
            # Gruptan ayrilan deger grubun deseniyle eslesmez: kendi anlami
            # varsa kendi kalibi olarak burada, donem degilse Ad
            # Parcalari'nda.
            cikti.append(_AyrilanliDesen(r, ayrilan[k]) if ayrilan.get(k) else r)
    return cikti


def _parca_listesi(durum):
    adlar, tanimlar = _donem_kaynak(durum)
    return parca_mod.parcalar(adlar, tanimlar, _zaman_desenleri(durum))


ESLER_ORNEK = 3


def _parca_alani(durum, baslat=True):
    """01.2.4.2 kartinin verisi (beklemez). baslat=False: dil modeli isi
    baslatilmaz (onceki onayli kontrol uygulanirken). Satir basina: parca, kolon
    sayisi, birlikte gectigi parcalar, onerinin kaynagi (hafiza ya da dil
    modeli), kanit, celiski ve soru, kullanicinin onceki karari. Ornek
    tanimlar karta gitmez (5000 kolonda kart sismesin): /parca_ornek ile
    satir satir okunur."""
    liste = _parca_listesi(durum)
    haf = parca_mod.hafiza()
    imza = (parca_mod.baslat(liste) if baslat else parca_mod._imza(liste)) if liste else ""
    d = parca_mod.durum(imza)
    sonuc = d["sonuc"]
    calisiyor = d["durum"] == "calisiyor"
    onceki = durum.get("parca_karari") if isinstance(durum.get("parca_karari"), dict) else {}
    satirlar = []
    for x in liste:
        p = x["parca"]
        h = haf.get(p) or {}
        m = sonuc.get(p) or {}
        kaynak, oneri = "", {"anlam": "", "tur": "", "standart": p}
        soru = celiski = notu = model = ""
        kanit = None
        if h.get("anlam"):
            kaynak = "hafiza"
            oneri = {"anlam": h["anlam"], "tur": h.get("tur") or "",
                     "standart": h.get("standart") or p}
        elif m:
            kaynak = "model"
            oneri = {"anlam": m.get("anlam") or "", "tur": m.get("tur") or "", "standart": p}
            soru, celiski, notu, model = (m.get("soru") or "", m.get("celiski") or "",
                                          m.get("not") or "", m.get("model") or "")
            kanit = m.get("kanit") if (m.get("kanit") or {}).get("bakilan") else None
        o = onceki.get(p) if isinstance(onceki.get(p), dict) else None
        r = {"parca": p, "kolon": x["kolon"], "tanimsiz": x["tanimsiz"],
             "birlikte": [[k, n] for k, n in x["birlikte"]],
             "oneri": oneri, "kaynak": kaynak, "model": model, "soru": soru,
             "celiski": celiski, "not": notu, "kanit": kanit,
             "bekliyor": bool(calisiyor and not kaynak and o is None),
             "anlam": oneri["anlam"], "tur": oneri["tur"], "standart": oneri["standart"],
             "onay": False}
        if o is not None:
            r.update(anlam=str(o.get("anlam") or ""), tur=str(o.get("tur") or ""),
                     standart=str(o.get("standart") or p), onay=bool(o.get("onay")))
        # KONTROL EDIN: dil modeli emin degil (soru), ad ile tanimlar
        # celisiyor ya da orneklerin cogu anlamla uyusmuyor.
        kn = kanit or {}
        zayif = kn.get("bakilan", 0) >= 2 and kn.get("uyan", 0) < PARCA_KANIT_ESIGI * kn["bakilan"]
        r["kontrol"] = bool(kaynak == "model" and (soru or celiski or zayif))
        if zayif and not soru:
            r["soru"] = ("Örnek tanımlardan yalnız %d / %d tanesi bu anlamla uyuşuyor; "
                         "anlamı kontrol edin." % (kn.get("uyan", 0), kn["bakilan"]))
        satirlar.append(r)
    # YAZIM SORUNLARI: yazimi yakin ciftler (kod) + anlami ayni cikanlar.
    haf_es = parca_mod.hafiza_esler()
    es_onceki = durum.get("parca_esler") if isinstance(durum.get("parca_esler"), dict) else {}
    ciftler = {}
    for a, b, neden in parca_mod.benzer_ciftler(liste):
        ciftler[parca_mod.es_anahtari(a, b)] = neden
    anlamlar = {}
    for r in satirlar:
        an = kisaltma_okuma.anahtar(r["anlam"])
        if an:
            anlamlar.setdefault(an, []).append(r["parca"])
    for uyeler in anlamlar.values():
        for i, a in enumerate(uyeler):
            for b in uyeler[i + 1:]:
                ciftler.setdefault(parca_mod.es_anahtari(a, b), "Önerilen anlamları aynı")
    # Onceki kararda olan cift (anlam degistiyse de) korunur.
    gecerli = {r["parca"] for r in satirlar}
    for k in es_onceki:
        a, _s, b = k.partition("|")
        if a in gecerli and b in gecerli:
            ciftler.setdefault(k, "Önceki kararınız")
    sayilar = {r["parca"]: r["kolon"] for r in satirlar}
    # Ciftte her parcanin ilk ESLER_ORNEK ornek kolonu ve tanimi (kartta "i":
    # ayni mi, hangi yazilis; ornekler satir basina karta gitmez).
    ornek_harita = {x["parca"]: [[a, str(t or "")[:240]] for a, t in (x["ornekler"] or [])[:ESLER_ORNEK]]
                    for x in liste}
    esler = []
    for k, neden in sorted(ciftler.items()):
        a, _s, b = k.partition("|")
        o = es_onceki.get(k) if isinstance(es_onceki.get(k), dict) else None
        hk = haf_es.get(k, "")
        # Varsayilan standart: daha cok kolonda gecen yazilis.
        std = a if sayilar.get(a, 0) >= sayilar.get(b, 0) else b
        e = {"anahtar": k, "a": a, "b": b, "neden": neden,
             "ornek": {a: ornek_harita.get(a, []), b: ornek_harita.get(b, [])},
             "karar": hk if hk in ("ayni", "farkli") else "", "standart": std,
             "kaynak": "hafiza" if hk in ("ayni", "farkli") else "", "onay": False}
        if o is not None:
            e.update(karar=str(o.get("karar") or ""), standart=str(o.get("standart") or std),
                     onay=bool(o.get("onay")))
        esler.append(e)
    notlar = []
    if (durum.get("_onceki_notlari") or {}).get("parca"):
        notlar.append(durum["_onceki_notlari"]["parca"])
    if d.get("iptal"):
        notlar.append("Dil modelini durdurdunuz. Yorumlanmayan parçaların anlamını siz yazın.")
    if d.get("hata"):
        notlar.append("Dil modeli bazı parçalara cevap vermedi; anlamlarını siz yazın. (%s)"
                      % d["hata"][:200])
    return {"baslik": PARCA_BASLIK, "yonerge": PARCA_YONERGE, "sutunlar": PARCA_SUTUNLAR,
            "turler": [{"kod": k, "ad": a, "aciklama": c} for k, a, c in parca_mod.TURLER],
            "satirlar": satirlar, "esler": esler,
            "dm": "calisiyor" if calisiyor else ("hata" if d["durum"] == "hata" else "bitti"),
            "ilerleme": {"gecen": d["gecen"], "biten": d.get("biten", 0),
                         "toplam": d.get("toplam", 0)} if calisiyor else None,
            "not": " ".join(notlar)}


def _parca_alani_sade(alan):
    """Onaylanmis kartin gecmise yazilan hali: yalniz kararlar (5000
    kolonda gecmis kaydi sismesin)."""
    a = dict(alan)
    a["satirlar"] = [{k: r.get(k) for k in ("parca", "kolon", "anlam", "tur", "standart",
                                            "onay", "kaynak")} for r in alan["satirlar"]]
    a["esler"] = [{k: e.get(k) for k in ("anahtar", "a", "b", "neden", "karar", "standart",
                                         "onay")} for e in alan["esler"]]
    a["sade"] = True
    return a


def parca_alani(durum):
    """On yuz yoklamasi icin (beklemez)."""
    return _parca_alani(durum)


def parca_iptal(durum):
    """Suren dil modeli yorumunu durdurur; gelenler kalir."""
    liste = _parca_listesi(durum)
    if liste:
        parca_mod.iptal(parca_mod._imza(liste))
    return _parca_alani(durum)


def parca_ornek(durum, parca):
    """Bir parcanin ornek kolonlari ve tanimlari (kartta "i")."""
    for x in _parca_listesi(durum):
        if x["parca"] == parca:
            return [{"kolon": a, "tanim": t} for a, t in x["ornekler"]]
    return []


def parca_plan(durum):
    if _kontrol_atlandi(durum):
        return _kontrol_atla_plani(durum)
    if _onceki_sirasi(durum, "parca") and _parca_onceki_dene(durum) is None:
        return ""
    try:
        alan = _parca_alani(durum)
    except Exception:
        alan = None
    if not alan or not alan["satirlar"]:
        durum["_plan_otomatik"] = True
        durum["_secim_alani"] = None
        durum["parca_bilgisi"] = {}
        return "Kolon adlarında yorumlanacak parça bulunmadı; bu adım atlandı."
    durum["_secim_alani"] = _adim_karti("parca", {"parca": alan}, PARCA_DUGME, "")
    return ""


def _es_gruplari(esler):
    """"ayni" denen ciftlerden gruplar: {parca: (grup uyeleri, standart)}.
    Ayni gruptaki ciftlerde farkli standart secildiyse hata."""
    ayni = [(e["a"], e["b"], "") for e in esler if e["karar"] == "ayni"]
    harita, hatalar = {}, []
    for grup in parca_mod.gruplar(ayni):
        uye = set(grup)
        secilen = {e["standart"] for e in esler
                   if e["karar"] == "ayni" and e["a"] in uye and e["standart"]}
        if len(secilen) > 1:
            hatalar.append("%s aynı anlamda; adlarda kullanılacak yazılış çiftlerde farklı "
                           "seçilmiş (%s). Birini seçin." % (", ".join(grup), ", ".join(sorted(secilen))))
            continue
        std = next(iter(secilen)) if secilen else grup[0]
        if std not in uye:
            hatalar.append("%s aynı anlamda; adlarda kullanılacak yazılış (%s) bu "
                           "parçalardan biri olmalı." % (", ".join(grup), std))
            continue
        for p in grup:
            harita[p] = (grup, std)
    return harita, hatalar


def _parca_karari_isle(alan, karar):
    """Ad parcalari kararini denetler ve isler; yan etkisi yok. Doner:
    (esler, satirlar, hatalar); "ayni" denen gruptakiler standart
    yazilisin satirini almis olarak.
    parca_uygula yazar; onceki onayli kontrolun kuru denemesi de bunu
    cagirir."""
    k = (karar or {}).get("parca") if isinstance(karar, dict) else None
    k = k if isinstance(k, dict) else {}
    gelen = {str(s.get("parca")): s for s in (k.get("satirlar") or []) if isinstance(s, dict)}
    gelen_es = {str(e.get("anahtar")): e for e in (k.get("esler") or []) if isinstance(e, dict)}
    hatalar = []
    satirlar = {}
    for r in alan["satirlar"]:
        p = r["parca"]
        g = gelen.get(p)
        if g is None:
            hatalar.append("%s: karar gelmedi." % p)
            continue
        s = {"anlam": re.sub(r"\s+", " ", str(g.get("anlam") or "")).strip(),
             "tur": str(g.get("tur") or ""),
             "standart": str(g.get("standart") or "").strip().upper(),
             "onay": bool(g.get("onay"))}
        # Tur ekranda secilmez (arka planda): anlamda [parça] varsa Ek;
        # gecersiz ya da bos tur Diger (01.2.4.4 son kontrolu duzeltir).
        if parca_mod.EK_YER.search(s["anlam"]):
            s["tur"] = "ek"
        elif s["tur"] not in parca_mod.TUR_KODLARI:
            s["tur"] = "diger"
        satirlar[p] = s
    esler = []
    for e in alan["esler"]:
        g = gelen_es.get(e["anahtar"]) or {}
        kr = str(g.get("karar") or "")
        # Standart: "ayni" denen grubun herhangi bir uyesi olabilir (A~B,
        # B~C ise A, B ya da C); grup duzeyinde denetlenir.
        std = str(g.get("standart") or "").strip().upper() or e["standart"]
        esler.append({"anahtar": e["anahtar"], "a": e["a"], "b": e["b"],
                      "karar": kr if kr in ("ayni", "farkli") else "",
                      "standart": std, "onay": bool(g.get("onay"))})
    grup, ghata = _es_gruplari(esler)
    hatalar.extend(ghata)
    # Ayni gruptakiler standart yazilisin satirini alir.
    for p, (uyeler, std) in grup.items():
        kaynak = satirlar.get(std) or satirlar.get(uyeler[0])
        if kaynak and p in satirlar and p != std:
            satirlar[p] = dict(satirlar[p], anlam=kaynak["anlam"], tur=kaynak["tur"],
                               standart=kaynak["standart"])
    eksik_onay = [p for p, s in satirlar.items() if not s["onay"]]
    if eksik_onay:
        hatalar.append("%d parça onaylanmadı (%s)." % (
            len(eksik_onay), ", ".join(eksik_onay[:12]) + (" ve diğerleri" if len(eksik_onay) > 12 else "")))
    eksik_es = ["%s / %s" % (e["a"], e["b"]) for e in esler if not e["karar"] or not e["onay"]]
    if eksik_es:
        hatalar.append("%d yazım çiftinde karar yok (%s)." % (
            len(eksik_es), ", ".join(eksik_es[:8]) + (" ve diğerleri" if len(eksik_es) > 8 else "")))
    for p, s in satirlar.items():
        if not s["anlam"]:
            hatalar.append("%s: anlam boş." % p)
        if s["anlam"] and s["tur"] == "ek" and parca_mod.ek_hatasi(s["anlam"]):
            hatalar.append("%s: %s" % (p, parca_mod.ek_hatasi(s["anlam"])))
        if not parca_mod.STANDART_DESEN.match(s["standart"]):
            hatalar.append("%s: standart yazılış '%s' geçersiz (büyük harfle başlar; yalnız "
                           "büyük harf ve rakam, en çok 12 karakter)." % (p, s["standart"]))
    # Anlami farkli iki parca ayni standardi alamaz (ayni gruptakiler alir).
    kim = {}
    for p, s in satirlar.items():
        kim.setdefault(s["standart"], set()).add(grup[p][1] if p in grup else p)
    for std, sahipler in sorted(kim.items()):
        if len(sahipler) > 1:
            hatalar.append("%s standardını birden fazla parça alıyor (%s); anlamları aynıysa "
                           "Yazım Sorunları'nda «Aynı» deyin, değilse birini değiştirin."
                           % (std, ", ".join(sorted(sahipler))))
    return esler, satirlar, hatalar


def parca_uygula(durum):
    """Kartta her parca ve her yazim cifti onayli gelmelidir. "Ayni" denen
    gruptaki parcalar standart yazilisin satirindaki anlami ve turu alir;
    hepsinin standardi o yazilistir. Sonuc durum["parca_bilgisi"] ve proje
    hafizasi (KISALTMA_HAFIZASI.json "parcalar", "parca_esler")."""
    karar = durum.pop("_dogrulama_karari", None)
    onceki = durum.pop("_onceki_uygula", None) == "parca"
    if _kontrol_atlandi(durum):
        durum["parca_bilgisi"] = {}
        return KONTROL_ATLANDI
    alan = _parca_alani(durum, baslat=not onceki)
    if alan["dm"] == "calisiyor" and not onceki:
        raise AdimHatasi("Dil modeli parçaları yorumlamayı bitirmedi; bitince ya da "
                         "İptal'den sonra onaylayın.")
    esler, satirlar, hatalar = _parca_karari_isle(alan, karar)
    # Geri donuste karar kaybolmasin: hatali da olsa saklanir.
    durum["parca_karari"] = satirlar
    durum["parca_esler"] = {e["anahtar"]: {"karar": e["karar"], "standart": e["standart"],
                                           "onay": e["onay"]} for e in esler}
    if hatalar:
        raise AdimHatasi("Ad parçaları onaylanamadı:\n" + "\n".join(hatalar))
    bilgi = {p: {"anlam": s["anlam"], "tur": s["tur"], "standart": s["standart"]}
             for p, s in satirlar.items()}
    durum["parca_bilgisi"] = bilgi
    hata = parca_mod.hafizaya_yaz(bilgi, {e["anahtar"]: e["karar"] for e in esler})
    ayni = sum(1 for e in esler if e["karar"] == "ayni")
    degisen = sum(1 for p, s in bilgi.items() if s["standart"] != p)
    metin = "%d parça onaylandı" % len(bilgi)
    if ayni:
        metin += "; %d yazım çifti aynı anlamda birleşti" % ayni
    if degisen:
        metin += "; %d parçanın adlarda yazılışı değişecek" % degisen
    metin += "."
    if hata:
        metin += " " + hata
    else:
        metin += " Onaylananlar proje hafızasına yazıldı."
    if isinstance(karar, dict):
        _kontrol_karar_yaz(durum, "parca", karar)
    (durum.get("_onceki_notlari") or {}).pop("parca", None)
    return _onceki_metni(metin) if onceki else metin


# ---------------------------------------------------------------------------
# 01.2.4 SOZLUK VE KOLON ADI KONTROLU: baslangic secimi gibi iki kartli
# secim. "atla" secilirse Donem Bilgisi, Aciklama Duzenleme, Kisaltma
# Sozlugu ve Yeni Kolon Adlari kendiliginden atlanir; aciklamalar ve kolon
# adlari oldugu gibi kalir.
# ---------------------------------------------------------------------------
KONTROL_ATLANDI = "Sözlük ve kolon adı kontrolü yapılmadığı için atlandı."


def _kontrol_atlandi(durum):
    return (durum or {}).get("sozluk_kontrol") == "atla"


def _kontrol_atla_plani(durum):
    durum["_plan_otomatik"] = True
    durum["_secim_alani"] = None
    # Secenegin adi ekrandakiyle ayni (onceki kontrol varken "Adım Adım
    # Kontrol Edilsin").
    try:
        yap = next(x["baslik"] for x in _kontrol_secenekleri(durum)[0] if x["deger"] == "yap")
    except Exception:
        yap = KONTROL_SECENEKLERI[0]["baslik"]
    return (KONTROL_ATLANDI + " Kontrol etmek için %s adımına dönüp «%s»i seçin."
            % (akis_atif.adim("sozluk_kontrol", durum), yap))


def sozluk_kontrol_girdi(durum, mesaj, yeniden_sor=False):
    """Uc secim: "onceki" (yalniz kayit varsa), "yap", "atla". Kartin harfi
    ("A"), sirasi ("1") ya da degerin kendisi secer."""
    m = str(mesaj or "").strip().lower()
    secenekler, oz = _kontrol_secenekleri(durum)
    harita = {}
    for n, x in enumerate(secenekler, 1):
        harita[x["rozet"].lower()] = harita[str(n)] = harita[x["deger"]] = x["deger"]
    secim = harita.get(m)
    if secim:
        durum["sozluk_kontrol"] = secim
        durum["_secenekler"] = []
        # Onceki kontrol her secildiginde alt adimlar bastan denenir.
        durum.pop("_onceki_denenen", None)
        durum.pop("_onceki_notlari", None)
        return True, None
    if not m and not yeniden_sor and durum.get("sozluk_kontrol") in ("yap", "atla", "onceki"):
        return True, None
    durum["_secenekler"] = secenekler
    return False, KONTROL_SORUSU_ONCEKI if oz else KONTROL_SORUSU


def sozluk_kontrol_uygula(durum):
    if _kontrol_atlandi(durum):
        hata = aciklama_geri_al(durum)
        metin = ("Açıklamalar ve kolon adları olduğu gibi kalacak; %s, %s, %s "
                 "ve %s atlanıyor." % tuple(
                     akis_atif.adim(a, durum)
                     for a in ("donem", "parca", "aciklama", "kolon_ad")))
        return metin + (" " + hata if hata else "")
    if _onceki_modu(durum):
        return ("Önceki onaylı kontrol uygulanıyor: onaylı adımlar denetlenip yeniden "
                "sorulmadan onaylanır, eksik kalan kısımdan devam edilir.")
    return ""


# ---------------------------------------------------------------------------
# ONCEKI ONAYLI KONTROL (01.2.4 "onceki"). Alt adimlarin kararlari proje
# hafizasinda veri seti ve sozluk(ler) basina tek dosyada tutulur
# (kontrol_gecmisi, KONTROL_GECMISI.json): onaylanan karar; Kolon
# Kartlari'nda onaylanan aciklamalar ve notlar (taslak tutulmaz). "onceki" secilince her alt adimin plani once kaydi
# dener (yalniz ilk giriste; geri donuste kart normal acilir):
#   * Onaylanmis karar adimin kendi denetiminden YAN ETKISIZ gecerse
#     (kuru deneme) adim sorulmadan onaylanir; sonuc metni "Önceki onaylı
#     karar uygulandı" diye baslar.
#   * Gecmezse (adlar, parcalar ya da girdiler degismis) ya da yalniz
#     taslak varsa kart onceki kararla dolu acilir; notta neden yazar.
# Calisma arsivden silinse de kayit kalir. B'de (birlestirme) kayit
# tutulmaz (bkz. _gecmis_anahtari).
# ---------------------------------------------------------------------------
ONCEKI_UYGULANDI = "Önceki onaylı karar uygulandı"


def _onceki_modu(durum):
    return (durum or {}).get("sozluk_kontrol") == "onceki"


def _kontrol_kimligi(durum):
    """(anahtar, veri seti, sozlukler) ya da None."""
    vs = _gecmis_anahtari(durum)
    if not vs:
        return None
    if durum.get("_sozluksuz"):
        sozlukler = []
    else:
        sozlukler = list(durum.get("sozlukler") or ([durum["sozluk"]] if durum.get("sozluk") else []))
    a = kontrol_gecmisi.anahtar(vs, sozlukler)
    return (a, vs, sozlukler) if a else None


def _kontrol_kaydi(durum):
    kim = _kontrol_kimligi(durum)
    return kontrol_gecmisi.oku(kim[0]) if kim else {}


def _kontrol_adim_kaydi(durum, adim):
    return ((_kontrol_kaydi(durum).get("adimlar") or {}).get(adim)) or {}


def _kontrol_karar_yaz(durum, adim, karar, **ek):
    kim = _kontrol_kimligi(durum)
    if kim and isinstance(karar, dict):
        kontrol_gecmisi.karar_yaz(kim[0], kim[1], kim[2], adim, karar, **ek)


def _kontrol_aciklama_yaz(durum, tamam=False, karar=None):
    """Kolon Kartlari'nin deposu (notlar, sonuclar, satir onaylari) kayda.
    tamam: adim onaylandi (karar: {} ya da {"atla": True}); degilse
    onceki onay kalkar. Depo yazmadan hemen once kopyalanir."""
    kim = _kontrol_kimligi(durum)
    if not kim:
        return
    try:
        d = aciklama_mod.depo(_aciklama_klasoru(durum))
    except Exception:
        return

    def uret():
        with aciklama_mod._KILIT:
            girdiler = list(d.girdiler.values())
            return {"depo": {a: dict(getattr(d, a)) for a in kontrol_gecmisi.DEPO_ALANLARI},
                    "onayli": sum(1 for g in girdiler if _aciklama_onayli(d, g)),
                    "toplam": len(girdiler)}
    alanlar = {"tamam": bool(tamam)}
    if karar is not None:
        alanlar["karar"] = karar
    kontrol_gecmisi.adim_yaz(kim[0], kim[1], kim[2], "aciklama", alanlar,
                             sil=() if karar is not None else ("karar",), uret=uret)


def kontrol_taslak(durum, adim, govde):
    """Kart acikken gonderilen son hal (onaylanmamis). KONTROL_GECMISI
    yalniz onayli kararlari tutar: taslak yazilmaz (kart istegi bozulmasin
    diye yanit doner)."""
    return {"tamam": True, "tutulmadi": True}


def _kontrol_secenekleri(durum):
    """Secenek kartlari ve kaydin ozeti (kayit yoksa None)."""
    secenekler = [dict(x) for x in KONTROL_SECENEKLERI]
    k = _kontrol_kaydi(durum)
    oz = kontrol_gecmisi.ozet(k) if k else None
    if oz and (oz["tamam"] or oz["taslak"]):
        secenekler.insert(0, {"deger": "onceki", "baslik": KONTROL_ONCEKI_BASLIK,
                              "aciklama": _onceki_aciklamasi(durum, oz)})
        for x in secenekler:
            if x["deger"] == "yap":
                x["baslik"] = KONTROL_ADIM_ADIM_BASLIK
    else:
        oz = None
    for n, x in enumerate(secenekler):
        x["rozet"] = "ABC"[n]
    return secenekler, oz


def _onceki_aciklamasi(durum, oz):
    zaman = oz["zaman"][:10].split("-")
    tarih = ".".join(reversed(zaman)) if len(zaman) == 3 else ""
    adlar = lambda xs: _ve_ile([ADIM_ADI[a] for a in xs])
    parca = []
    if oz["tamam"]:
        parca.append("%s onaylı" % adlar(oz["tamam"]))
    yarim = [a for a in oz["taslak"] if a != "aciklama"]
    if yarim:
        parca.append("%s yarım" % adlar(yarim))
    if "aciklama" in oz["taslak"] and oz["aciklama"]:
        parca.append("%s içinde %s / %s kolon onaylı" % (
            ADIM_ADI["aciklama"], _sayi(oz["aciklama"][0]), _sayi(oz["aciklama"][1])))
    return ("Bu veri seti ve sözlük için %skaydedilen kontrol: %s. Onaylı adımlar "
            "denetlenip yeniden sorulmadan onaylanır; tutmayan ya da yarım kalan adım "
            "önceki kararlarla dolu açılır, kaldığınız yerden devam edersiniz."
            % ("%s tarihinde " % tarih if tarih else "", "; ".join(parca)))


def _ve_ile(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " ve " + xs[-1]


def _onceki_sirasi(durum, adim):
    """Onceki modda bu alt adim ilk kez mi deneniyor? (Deneme bir kez:
    geri donuste kart normal acilir.)"""
    if not _onceki_modu(durum):
        return False
    denenen = durum.setdefault("_onceki_denenen", [])
    if adim in denenen:
        return False
    denenen.append(adim)
    return True


def _onceki_notu(durum, adim, metin=None):
    """Kartta gorunen onceki kontrol notu (yazilir ya da okunur)."""
    notlar = durum.setdefault("_onceki_notlari", {})
    if metin is not None:
        notlar[adim] = metin
    return notlar.get(adim, "")


def _onceki_oto(durum, adim, karar):
    """Kuru deneme gecti: adim sorulmadan onaylanir."""
    durum["_dogrulama_karari"] = copy.deepcopy(karar)
    durum["_onceki_uygula"] = adim
    durum["_plan_otomatik"] = True
    durum["_secim_alani"] = None
    _onceki_notu(durum, adim, "")


def _onceki_basarisiz(durum, adim, sorun):
    _onceki_notu(durum, adim, "Önceki onaylı karar kendiliğinden uygulanamadı: %s Önceki "
                              "kararlar kartta dolu; kontrol edip onaylayın." % sorun.strip())


ONCEKI_KARTLI = ("donem", "parca", "aciklama", "kolon_ad")
_ONCEKI_DUGME = {"donem": "DONEM_DUGME", "parca": "PARCA_DUGME",
                 "aciklama": "ACIKLAMA_DUGME", "kolon_ad": "KOLON_AD_DUGME"}


def onceki_karti(durum, adim):
    """Onceki onayli kontrolle KENDILIGINDEN onaylanan adimin karti,
    uygulanan kararlarla (kilitli gosterilir; kullanici neyin uygulandigini
    gorur). Dil modeli isi baslatilmaz. Kurulamazsa None."""
    if adim not in ONCEKI_KARTLI:
        return None
    try:
        dugme = dict(globals()[_ONCEKI_DUGME[adim]])
        if adim == "aciklama":
            k = _kontrol_adim_kaydi(durum, "aciklama")
            if (k.get("karar") or {}).get("atla"):
                return None
            d = aciklama_mod.depo(_aciklama_klasoru(durum))
            with aciklama_mod._KILIT:
                # Girdiler yalniz bellekte: arka uc yeniden baslayinca bos
                # gelir. Kartin satirlari onaylanan halden (dosyada) cizilir;
                # kolon sayisi da oradan.
                toplam = len(d.girdiler) or len(d.onay)
            if not toplam:
                return None
            kart = _adim_karti("aciklama", {"aciklama_duzen": _aciklama_karti(durum, toplam, "")},
                               dugme, ACIKLAMA_ATLA)
        else:
            bolum = karar_sonrasi_alan(durum, adim)
            if not bolum:
                return None
            kart = _adim_karti(adim, bolum, dugme, "")
        # Kararli hal zaten bu: on yuz yeniden kurmaya calismaz.
        kart["_kararli"] = True
        kart["onceki"] = True
        return kart
    except Exception:
        return None


def onceki_gecmisini_tazele(durum, gecmis):
    """Yenilemede onceki onayli kontrolle kendiliginden onaylanan 01.2.4
    adimlarinin bloguna uygulanan kararlarin karti eklenir (transkriptte
    yalniz metin var). Adimin "Önceki onaylı karar uygulandı" ile baslayan
    son kaydi; kartli kayda dokunulmaz. Transkript degismez: yeni liste."""
    if not _onceki_modu(durum):
        return gecmis
    yeni = None
    for adim in ONCEKI_KARTLI:
        son = None
        for i, k in enumerate(gecmis or []):
            if isinstance(k, dict) and k.get("rol") == "bot" and k.get("adim") == adim:
                son = i
        if son is None:
            continue
        k = gecmis[son]
        if k.get("ekran") or not str(k.get("metin") or "").startswith(ONCEKI_UYGULANDI):
            continue
        kart = onceki_karti(durum, adim)
        if not kart:
            continue
        if yeni is None:
            yeni = list(gecmis)
        k = dict(k)
        k["ekran"] = {"secim_alani": kart}
        k.pop("ekran_atlandi", None)
        yeni[son] = k
    return yeni if yeni is not None else gecmis


def _onceki_metni(metin):
    """Uygula metninin basina "Önceki onaylı karar uygulandı"."""
    return "%s. %s" % (ONCEKI_UYGULANDI, metin)


# -- Donem ------------------------------------------------------------------
def _donem_onceki_yukle(durum, govde):
    satirlar = []
    for g in govde.get("donem") or []:
        if not isinstance(g, dict):
            continue
        g = dict(g)
        if g.get("elle"):
            g["kalip"] = re.sub(r"\s+", "", str(g.get("kalip") or "")).upper()
            if not g["kalip"] or g.get("cikar"):
                continue
        satirlar.append(g)
    durum["donem_bilgisi_karari"] = satirlar
    durum["donem_ayrik"] = sorted({str(x) for x in (govde.get("donem_ayrik") or []) if str(x).strip()})


def _donem_onceki_dene(durum):
    """None: kendiliginden onaylandi. Degilse kart onceki kararla acilir."""
    k = _kontrol_adim_kaydi(durum, "donem")
    karar, taslak = k.get("karar"), k.get("taslak")
    if isinstance(karar, dict):
        _donem_onceki_yukle(durum, karar)
        try:
            alan = _donem_alani(durum, baslat=False)
            kararda = {str(g.get("kalip")) for g in karar.get("donem") or [] if isinstance(g, dict)}
            gecerli = {s_["kalip"] for s_ in alan["satirlar"]}
            yeni = sorted(s_["kalip"] for s_ in alan["satirlar"]
                          if not s_.get("olasi") and not s_.get("bekliyor")
                          and s_["kalip"] not in kararda)
            yok = sorted(str(g.get("kalip")) for g in karar.get("donem") or []
                         if isinstance(g, dict) and not g.get("elle")
                         and str(g.get("kalip")) not in gecerli)
            if yeni:
                raise AdimHatasi("önceki kararda olmayan %s kalıp var (%s)." % (
                    _sayi(len(yeni)), ", ".join(yeni[:8])))
            if yok:
                raise AdimHatasi("önceki karardaki %s kalıp artık kolon adlarında yok (%s)." % (
                    _sayi(len(yok)), ", ".join(yok[:8])))
            _donem_karari_isle(durum, karar, alan)
        except AdimHatasi as e:
            _onceki_basarisiz(durum, "donem", str(e))
            return False
        _onceki_oto(durum, "donem", karar)
        return None
    if isinstance(taslak, dict):
        _donem_onceki_yukle(durum, taslak)
        _onceki_notu(durum, "donem", "Önceki kontrolden kalan taslak getirildi; kaldığınız "
                                     "yerden devam edin.")
    return False


# -- Ad parcalari -------------------------------------------------------------
def _parca_onceki_yukle(durum, govde):
    k = govde.get("parca") if isinstance(govde.get("parca"), dict) else {}
    durum["parca_karari"] = {
        str(x.get("parca")): {"anlam": str(x.get("anlam") or ""), "tur": str(x.get("tur") or ""),
                              "standart": str(x.get("standart") or x.get("parca") or ""),
                              "onay": bool(x.get("onay"))}
        for x in k.get("satirlar") or [] if isinstance(x, dict) and x.get("parca")}
    durum["parca_esler"] = {
        str(e.get("anahtar")): {"karar": str(e.get("karar") or ""),
                                "standart": str(e.get("standart") or ""),
                                "onay": bool(e.get("onay"))}
        for e in k.get("esler") or [] if isinstance(e, dict) and e.get("anahtar")}


def _parca_onceki_dene(durum):
    k = _kontrol_adim_kaydi(durum, "parca")
    karar, taslak = k.get("karar"), k.get("taslak")
    if isinstance(karar, dict):
        _parca_onceki_yukle(durum, karar)
        try:
            alan = _parca_alani(durum, baslat=False)
            yeni = sorted(r["parca"] for r in alan["satirlar"] if r["parca"] not in durum["parca_karari"])
            if yeni:
                hatalar = ["önceki kararda olmayan %s parça var (%s)." % (
                    _sayi(len(yeni)), ", ".join(yeni[:8]))]
            else:
                _e, _s, hatalar = _parca_karari_isle(alan, karar)
        except AdimHatasi as e:
            hatalar = [str(e)]
        if hatalar:
            _onceki_basarisiz(durum, "parca", " ".join(hatalar[:3]))
            return False
        _onceki_oto(durum, "parca", karar)
        return None
    if isinstance(taslak, dict):
        _parca_onceki_yukle(durum, taslak)
        _onceki_notu(durum, "parca", "Önceki kontrolden kalan taslak getirildi; kaldığınız "
                                     "yerden devam edin.")
    return False


# -- Kolon adlari ---------------------------------------------------------------
def _kolon_ad_onceki_yukle(durum, govde, adlar):
    """Karar durumun kolon adi kararina yazilir; yeni adlari onaydaki
    hallerinden farkli aileler onaysiz gelir. Doner: farkli aile sayisi."""
    kk = _kolon_ad_karari(govde)
    adlar = adlar if isinstance(adlar, dict) else {}
    farkli = 0
    for s_ in _kolon_ad_alani(dict(durum, _kolon_ad_karari=kk), kk["sira"], baslat=False)["satirlar"]:
        a = kk["aileler"].get(s_["aile"])
        if a and a.get("onay") and adlar.get(s_["aile"]) != s_["kolonlar"]:
            a["onay"] = False
            farkli += 1
    durum["_kolon_ad_karari"] = kk
    return kk, farkli


def _kolon_ad_onceki_dene(durum):
    k = _kontrol_adim_kaydi(durum, "kolon_ad")
    karar, taslak = k.get("karar"), k.get("taslak")
    if isinstance(karar, dict):
        kk, farkli = _kolon_ad_onceki_yukle(durum, karar, k.get("adlar"))
        if farkli:
            _onceki_basarisiz(durum, "kolon_ad", "%s ailede yeni adlar önceki onaydaki "
                                                 "hâlinden farklı." % _sayi(farkli))
            return False
        _esleme, _alan, hatalar = _kolon_ad_karari_isle(durum, kk)
        if hatalar:
            _onceki_basarisiz(durum, "kolon_ad", " ".join(hatalar[:3]))
            return False
        _onceki_oto(durum, "kolon_ad", karar)
        return None
    if isinstance(taslak, dict):
        _kk, farkli = _kolon_ad_onceki_yukle(durum, taslak, k.get("taslak_adlar"))
        _onceki_notu(durum, "kolon_ad", "Önceki kontrolden kalan taslak getirildi; kaldığınız "
                                        "yerden devam edin." + (
            " %s ailede yeni adlar değiştiği için onay kaldırıldı." % _sayi(farkli)
            if farkli else ""))
    return False


# -- Kolon kartlari -------------------------------------------------------------
def _aciklama_onceki_yukle(durum, k):
    """Kayittaki depo calismanin deposuna eklenir (calismada olan kayit
    korunur: ayni calismaya donuste daha yenidir)."""
    depo_k = k.get("depo") if isinstance(k.get("depo"), dict) else {}
    if not depo_k:
        return False
    d = aciklama_mod.depo(_aciklama_klasoru(durum))
    with aciklama_mod._KILIT:
        for alan in kontrol_gecmisi.DEPO_ALANLARI:
            hedef = getattr(d, alan)
            for anah, deger in (depo_k.get(alan) or {}).items():
                hedef.setdefault(anah, deger)
    aciklama_mod.kaydet(d, zorla=True)
    return True


# ---------------------------------------------------------------------------
# 01.2.4.3 KOLON KARTLARI: her kolonun karti onayli ad parcalarindan kodla
# kurulur; aciklamasi kart ve sozluk tanimindan dil modeliyle anlami
# degistirilmeden yazilir (bkz. aciklama_duzen); her satir kullanici
# tarafindan onaylanir. Onaylanan metin sozlugun CALISMA KOPYASINA
# yazilir. Adima ya da oncesine donulunce yazilanlar geri alinir.
# ---------------------------------------------------------------------------
ACIKLAMA_BASLIK = ADIM_ADI["aciklama"]
ACIKLAMA_YONERGE = [
    "Her kolonun kartı onaylı ad parçalarından kurulur (konu, yön, nitelik, "
    "zaman, ölçü, istatistik, karşılaştırma, birim). Dil modeli kartı "
    "sözlükteki tanımla karşılaştırır, tanımda olup adda olmayan bilgiyi "
    "«Ek bilgi» olarak ayırır ve karttan tek, açık bir açıklama yazar. Satır, "
    "düzenlemesi bitince açılır.",
    "«Sizin Düzenlemeniz»de dil modelinin önerdiği açıklama durur; düzeltmek "
    "için orada değiştirin. Değiştirdiğiniz metin aynen kolonun açıklaması "
    "olur (dil modeli yeniden yazmaz); alanı boşaltırsanız öneri yeniden "
    "yazılır. Ailede «Ailedeki N Kolona da Uygula» metninizi sayıları "
    "değiştirerek bütün aileye yazar; her üyeyi ayrıca da düzeltebilirsiniz.",
    "Önce Toplu Sorular, sonra Anlamı Kayan Aileler görünür (açıklaması "
    "orijinalinden açıkça farklı anlama kayan aileler; doğru anlamı yazın ya "
    "da yeni açıklama doğru deyin). Bunlar bitince kolonlar sırayla açılır: "
    "önce sorunlular (Cevapsız Soru, Kontrol Notu), sonra sorunsuzlar "
    "(Aileler, Biçim Değişiklikleri, Değişenler). Bir aşama, öncekinin "
    "bütün kolonları onaylanınca açılır. "
    "Soru, ad notu ya da kontrol notu olan satırlar toplu onaylanmaz; tek tek "
    "bakıp onaylayın. Açıklama sonradan değişirse onay kalkar."]
ACIKLAMA_SUTUNLAR = (
    "Orijinal: sözlükteki açıklama. {sozluk_tanim}'nda eklediğiniz tanımlar ve "
    "{tanimsiz_karar}'da tanımsız bırakılan kolonlar bu listede yok; olduğu gibi kalır.\n"
    "Sizin Düzenlemeniz: dil modelinin önerisi; değiştirirseniz sizin metniniz aynen "
    "açıklama olur.\n"
    "Kart ve Açıklama: üstte kolonun kartı (onaylı parçalardan), altında "
    "onaylanınca sözlüğe yazılacak açıklama, dil modelinin kararı, varsa ek "
    "bilgi, sorusu, ad ve dağılım notu ve kod kontrolü.\n"
    "Onay: kolonun kartı ve açıklaması kontrol edildi.")
ACIKLAMA_DUGME = {"bos": "Kolon Kartlarını Onayla ve Devam Et"}
# Her kolon onaylanir; degistirmeden gecmek yok.
ACIKLAMA_ATLA = ""
# Istem ya da girdi bicimi degisince eski sonuclar yeniden uretilsin.
ACIKLAMA_SURUMU = 6
ACIKLAMA_EXCEL_ADI = "onerilen_sozluk.xlsx"
ROL_ADLARI = {"target": "hedef değişken", "id": "kimlik kolonu",
              "donem": "dönem kolonu", "segment": "segment kolonu"}


def _aciklama_klasoru(durum):
    return amp_klasor_adi(durum)


def _dagilim_satiri(p):
    if not p:
        return ""
    parca = [str(p.get("tip") or "")]
    try:
        parca.append("boş %%%s" % round(float(p.get("null_oran") or 0) * 100, 1))
    except (TypeError, ValueError):
        pass
    if p.get("tekil") not in (None, ""):
        parca.append("%s tekil" % p["tekil"])
    if p.get("dagilim"):
        parca.append(str(p["dagilim"])[:250])
    elif p.get("not"):
        parca.append("örnek değer paylaşılmadı (%s)" % p["not"])
    return " | ".join(x for x in parca if x)


class _AyrilanliDesen(object):
    """Grubun deseni; gruptan ayrilan degerlerle eslesmez."""

    def __init__(self, desen, ayrilan):
        self._desen, self._ayrilan = desen, set(ayrilan)

    def match(self, metin):
        return None if metin in self._ayrilan else self._desen.match(metin)


# Aciklama Duzenleme'ye giden parca satirinda zaman bilgisinin turu.
ZAMAN_TUR_ETIKETI = {"pencere": "zaman penceresi", "nokta": "zaman noktası",
                     "birim": "zaman birimi", "olcu": "zaman ölçüsü"}
# Turlerin kartta gorunen adlari.
ZAMAN_TUR_ADI = {"pencere": "Pencere", "nokta": "Zaman Noktası", "birim": "Zaman Birimi",
                 "olcu": "Zaman Ölçüsü"}


def _donem_parca_metni(k, anlam, degerler, deger, tur, turler=None):
    """Donem parcasinin istem satiri: degerin kendi anlami ya da kalibin
    anlami yer tutucusu degerin sayisiyla doldurulmus olarak, yaninda turu
    ("son 3 ay (zaman penceresi)"). Yer tutucu dil modeline gitmez.
    BIRIMLI kalipta (degerin kendi anlami yoksa) anlam birimdir ve yonu
    kolona gore degisir: secenekler (anlam turleri) istemde yazar; dil
    modeli bu kolondaki turu donem_turu ile bildirir. turler: {kalip: {tur:
    {"ad", "anlam"}}} (ozel turler)."""
    if donem_tur.birimli_mi(k) and not degerler.get(deger):
        # Pencere ya da nokta olusu da kolona gore degisir: kalibin zaman
        # turu etiketi yazilmaz; secenekler kapsamlariyla yazar.
        secenek = _donem_secenekleri(k, anlam, deger, turler)
        return "%s (zaman bilgisi); yönü ve kapsamı kolona göre değişir, donem_turu ile bildir: %s" % (
            donem_mod.deger_anlami(k, donem_tur.birim_anlami(anlam), deger),
            "; ".join("%s = %s [%s]" % (x["tur"], x["metin"], x["kapsam"]) if x.get("kapsam")
                      else "%s = %s" % (x["tur"], x["metin"]) for x in secenek))
    metin = degerler.get(deger) or donem_mod.deger_anlami(k, anlam, deger)
    return "%s (%s)" % (metin, ZAMAN_TUR_ETIKETI.get(tur, "zaman bilgisi"))


def _donem_secenekleri(k, anlam, deger, turler=None):
    """Birimli kalibin bu degerdeki anlam turleri: [{"tur", "ad", "metin",
    "kapsam"}] (sabit turler ve calismanin ozel turleri; metin ve kapsam
    sayi yerinde: "son 3 gün", "bugünden önceki 1., 2., 3. gün")."""
    birim = donem_tur.birim_anlami(anlam)
    ozel = {t: x for t, x in ((turler or {}).get(k) or {}).items()
            if t not in donem_tur.SABIT_KODLAR and isinstance(x, dict)}
    cikti = []
    sayi = donem_tur.deger_sayisi(k, deger)
    for t in list(donem_tur.SABIT_KODLAR) + sorted(ozel):
        sablon = donem_tur.tur_anlami(t, birim, ozel)
        if not sablon:
            continue
        # Takvim yalniz anlamliysa (yil biriminde dort haneli yil).
        if donem_tur.tur_bilgisi(t, ozel)[0] in donem_tur.TAKVIM_YONLERI \
                and not donem_tur.takvim_gecerli(birim, sayi):
            continue
        cikti.append({"tur": t, "ad": donem_tur.TUR_ADI.get(t) or str(ozel[t].get("ad") or t),
                      "metin": donem_mod.deger_anlami(k, sablon, deger),
                      "kapsam": donem_tur.tur_kapsami(t, birim, ozel,
                                                      donem_tur.deger_sayisi(k, deger))})
    return cikti


# Parca turu -> kolon karti alani (zaman turlerinin hepsi "zaman").
KART_ALANI = {"konu": "konu", "yon": "yon", "nitelik": "nitelik", "olcu": "olcu",
              "istatistik": "istatistik", "karsilastirma": "karsilastirma",
              "pencere": "zaman", "nokta": "zaman", "zaman_birim": "zaman", "sure": "zaman",
              "birim": "birim", "diger": "diger"}
KART_ADLARI = (("konu", "Konu"), ("yon", "Yön"), ("nitelik", "Nitelik"), ("zaman", "Zaman"),
               ("olcu", "Ölçü"), ("istatistik", "İstatistik"),
               ("karsilastirma", "Karşılaştırma"), ("birim", "Birim"), ("diger", "Diğer"))


def _donem_desenleri(bilgi, haric=None, deger=None, ayrilan=None, tur=None, kosul=None):
    """Onayli donem kaliplarinin desenleri: [(kalip, desen, anlam, haric
    ikililer, deger anlamlari, tur)] ve kosullu anlamlar {kalip: {PARCA:
    anlam}}. Kaynak bu calismanin Donem Bilgisi (01.2.4.1) ya da hafiza."""
    haric, deger, ayrilan, tur = haric or {}, deger or {}, ayrilan or {}, tur or {}
    desenler = []
    for k, v in (bilgi or {}).items():
        r = donem_mod.kalip_deseni(k)
        if r is not None and str(v or "").strip():
            # Gruptan ayrilan deger grubun deseniyle eslesmez.
            ayr = set(ayrilan.get(k) or ())
            if ayr:
                r = _AyrilanliDesen(r, ayr)
            desenler.append((str(k), r, str(v).strip(), set(haric.get(k) or ()),
                             dict(deger.get(k) or {}), tur.get(k) or "pencere"))
    # Daha ozel desen once: ailesinden ayrilan yazilis ("M<N>") ailesinden
    # ("<N>M"), tam basamakli <N2> ve <NN> (en az iki basamak) <N>'den once
    # eslesir.
    desenler.sort(key=lambda x: (donem_mod.aile_mi(x[0]),
                                 -len(re.findall(r"<N\d>", x[0])), -x[0].count("<NN>")))
    kosullar = {k: v for k, v in (kosul or {}).items() if isinstance(v, dict) and v}
    return desenler, kosullar


def _hafiza_donem_desenleri():
    """Onceki calismalarda onaylanip hafizaya yazilan donem kaliplari."""
    def _oku(f, bos):
        try:
            v = f()
            return v if isinstance(v, type(bos)) else bos
        except Exception:
            return bos
    return _donem_desenleri(_oku(donem_mod.hafiza, {}), _oku(donem_mod.hafiza_haric, {}),
                            _oku(donem_mod.hafiza_deger, {}), _oku(donem_mod.hafiza_ayrilan, {}),
                            _oku(donem_mod.hafiza_tur, {}), _oku(donem_mod.hafiza_kosul, {}))


def kolon_donem_parcalari(durum, adlar):
    """01.2.3 tanim onerisinin DONEM PARCALARI: {kolon: [(deger, metin)]};
    metin onayli kalibin anlami, kolonun kendi sayilariyla ("3D" -> "son 3
    gün (zaman penceresi)"), adda kosul parcasi geciyorsa kosullu anlam.
    Kaynak: bu calismanin Donem Bilgisi onaylandiysa o (hepsi kesin),
    yoksa hafiza. HAFIZADAN gelen ve anlami yazilisinda olmayan yon bilgisi
    tasiyan kalip ("<N>D" = "son <N> gün") KESIN DEGIL: dikkat haritasina,
    genel anlamiyla birlikte gider (baska veri setinde 30D "30 gün sonra"
    olabilir). Doner: (kesin harita, {kolon: [kaliplar]}, dikkat harita)."""
    hafizadan = not (isinstance(durum.get("donem_bilgisi"), dict) and durum.get("donem_bilgisi"))
    if not hafizadan:
        desenler, kosul = _donem_desenleri(
            durum.get("donem_bilgisi"), durum.get("donem_haric"), durum.get("donem_deger_anlam"),
            durum.get("donem_ayrilan"), durum.get("donem_turleri"), durum.get("donem_kosul"))
    else:
        desenler, kosul = _hafiza_donem_desenleri()
    if not desenler:
        return {}, {}, {}
    yon = yon_bilgisi() if hafizadan else None
    try:
        haf_vs = donem_mod.hafiza_vs() if hafizadan else {}
    except Exception:
        haf_vs = {}
    kosul_parcalari = {p_ for v in kosul.values() for p_ in v}
    harita, kaliplar, dikkat = {}, {}, {}
    for a in adlar or ():
        t = aciklama_mod.toklar(a)
        desen_a = desenler
        if kosul and any(p_ in kosul_parcalari for p_ in t):
            desen_a = [(k_, r_, donem_mod.kosullu_anlam(an_, kosul.get(k_), t), h_, dg_, tr_)
                       for k_, r_, an_, h_, dg_, tr_ in desenler]
        parcalar, ozet, _kart = _aciklama_parcalari(t, desen_a, {}, {})
        if parcalar:
            kesin, notlu = [], []
            for (deger, metin), (k, an) in zip(parcalar, ozet):
                eksik = yazilista_yok(k, an, yon) if hafizadan else []
                if not eksik:
                    kesin.append((deger, metin))
                    continue
                vs_ = ", ".join(sorted(haf_vs.get(k) or {}))
                notlu.append((deger, "%s; «%s» bilgisi %s yazılışında yok, önceki veri "
                                     "setlerinde%s bu anlamda kullanıldı; kolon açıklaması ve "
                                     "örneklerle doğrula, uymuyorsa yazılışın kendi anlamını "
                                     "kullan: %s"
                              % (metin, ", ".join(w for w, _t in eksik), deger,
                                 " (%s)" % vs_ if vs_ else "", yon_genel_anlami(metin))))
            if kesin:
                harita[a] = kesin
                kaliplar[a] = sorted({str(k) for (k, _an), (d, m) in zip(ozet, parcalar)
                                      if "<" in str(k) and (d, m) in kesin})
            if notlu:
                dikkat[a] = notlu
    return harita, kaliplar, dikkat


def _kolon_karti(kart_parcalari):
    """[(alan, metin)] -> {alan: "metin1, metin2"} (adda gectikleri
    sirayla; ayni metin bir kez)."""
    kart = {}
    for alan, metin in kart_parcalari:
        m = str(metin or "").strip()
        if not m:
            continue
        v = kart.setdefault(alan, [])
        if m not in v:
            v.append(m)
    return {a: ", ".join(kart[a]) for a, _e in KART_ADLARI if a in kart}


def _aciklama_parcalari(t, desenler, onayli, parca_notlari, turler=None, birimli=None):
    """Ad parcalarinin onayli anlamlari. onayli: Ad Parcalari'nin sonucu
    {PARCA: {"anlam", "tur", "standart"}}. Doner: (istem satirlari, aile
    karsilastirmasi icin donem degeri silinmis ozet, kolon kartinin
    parcalari [(alan, metin)]). EK turundeki parca (PER: "[parça]lık")
    kendi satirini almaz: arkasindaki parcanin anlamiyla birlesir ve onun
    alanina girer (PER_DAY -> zaman: günlük)."""
    parcalar, ozet, kullanildi, kart = [], [], set(), []      # kart: [(sira, alan, metin)]
    ekler = {}                                                # sira -> (parca, sablon, satir)
    for i, p in enumerate(t):
        if i in kullanildi:
            continue
        bulundu = False
        # Iki parcali deger: aralik (H00_06), harf_sayi (M_3), sayi_harf
        # (3_M) ya da iki donem parcasi (14D_28D: kalip <N>D_<N>D, anlami
        # "14 gün ile 28 gün arası"; parcalar tek tek "14 gün boyunca, 28
        # gün boyunca" olmasin). Desenler tam eslesir.
        if i + 1 < len(t):
            ikili = p + "_" + t[i + 1]
            for k, r, anlam, _haric, degerler, tur in desenler:
                if r.match(ikili):
                    parcalar.append((ikili, _donem_parca_metni(k, anlam, degerler, ikili, tur)))
                    kart.append((i, "zaman", degerler.get(ikili) or donem_mod.deger_anlami(k, anlam, ikili)))
                    ozet.append((k, anlam))
                    kullanildi.update((i, i + 1))
                    bulundu = True
                    break
        if bulundu:
            continue
        for k, r, anlam, haric, degerler, tur in desenler:
            # Kalip, haric tutulan ikilinin icinde donem sayilmaz.
            if r.match(p) and not donem_mod.haric_mi(t, i, haric):
                parcalar.append((p, _donem_parca_metni(k, anlam, degerler, p, tur, turler)))
                # BIRIMLI: kartta birim ("30 gün"); kolonun turu belli olunca
                # turun anlami yazilir (bkz. _donem_turu_coz).
                if donem_tur.birimli_mi(k) and not degerler.get(p):
                    b_metin = donem_mod.deger_anlami(k, donem_tur.birim_anlami(anlam), p)
                    kart.append((i, "zaman", b_metin))
                    if birimli is not None:
                        birimli.append({"deger": p, "kalip": k, "sira": i, "birim": b_metin,
                                        "birim_anlam": donem_tur.birim_anlami(anlam),
                                        "secenekler": _donem_secenekleri(k, anlam, p, turler)})
                else:
                    kart.append((i, "zaman", degerler.get(p) or donem_mod.deger_anlami(k, anlam, p)))
                ozet.append((k, anlam))
                bulundu = True
                break
        if bulundu or p.isdigit():
            continue
        o = onayli.get(p) if isinstance(onayli.get(p), dict) else {}
        # KULLANICININ PARCA CEVABI (Toplu Sorular) yalniz dil modelinin
        # anlamasi icindir: karta ve aciklamaya kopyalanmaz. Kartta parcanin
        # onayli anlami kalir; dil modeline anlamin yaninda gider.
        cevap = str(parca_notlari.get(p) or "").strip()
        cevap_eki = ("; kullanıcının açıklaması (yalnız anlamak için; açıklamaya ve "
                     "karta kopyalama): %s" % cevap) if cevap else ""
        if o.get("anlam") and o.get("tur") == "ek":
            ekler[i] = (p, o["anlam"], len(parcalar))
            parcalar.append((p, o["anlam"] + cevap_eki))
            ozet.append((p, o["anlam"] + cevap_eki))
        elif o.get("anlam"):
            tur_adi = PARCA_TUR_ADI.get(o.get("tur"), "")
            parcalar.append((p, o["anlam"] + (" (%s)" % parca_mod._kucuk(tur_adi) if tur_adi else "")
                             + cevap_eki))
            ozet.append((p, o["anlam"] + cevap_eki))
            kart.append((i, KART_ALANI.get(o.get("tur"), "diger"), o["anlam"]))
        elif cevap:
            parcalar.append((p, "anlamı onaylanmadı" + cevap_eki))
            ozet.append((p, cevap_eki))
    # Ekler sondan baslayarak arkasindaki parcaya baglanir (PER_BY_CUST:
    # once BY + CUST, sonra PER + o).
    for i in sorted(ekler, reverse=True):
        p, sablon, n = ekler[i]
        j = next((x for x, (sira, _a, _m) in enumerate(kart) if sira == i + 1), None)
        ek_cevap = parcalar[n][1][len(sablon):]
        if j is None:
            parcalar[n] = (p, "%s (ek; arkasında anlamı bilinen parça yok)%s" % (sablon, ek_cevap))
            continue
        _s, alan, metin = kart[j]
        birlesik = parca_mod.ek_uygula(sablon, metin)
        kart[j] = (i, alan, birlesik)
        parcalar[n] = (p, "%s (ek; arkasındaki parçayla: %s)%s" % (sablon, birlesik, ek_cevap))
    return parcalar, ozet, [(alan, metin) for _s, alan, metin in kart]


def _aciklama_girdileri(durum):
    """Her kolonun duzenleme girdisi (sirasi veri setininki). Girmeyenler:
      * surec disi kolonlar;
      * Tanimsiz Kolonlar adiminda "kalsin" denen kolonlar (sozlukte
        tanimlari bos kalir, oneri yeniden sorulmaz);
      * Eksik Sozluk Tanimlari'nda tanimi eklenen kolonlar (kullanici o
        tanimi yazdi ya da onayladi; yeniden onaya gelmez)."""
    d = aciklama_mod.depo(_aciklama_klasoru(durum))
    haric = set(map(str, durum.get("haric_kolonlar") or []))
    karar = durum.get("tanimsiz_karar") if isinstance(durum.get("tanimsiz_karar"), dict) else {}
    haric |= {str(k) for k, v in karar.items() if v == "kalsin"}
    haric |= {str(k) for k, v in (durum.get("_tanim_kararlari") or {}).items()
              if isinstance(v, dict) and v.get("islem") == "ekle"}
    adlar = [a for a in _veri_kolonlari(durum) if a not in haric]
    try:
        tanimlar = sozluk_calisma.tanimlar_tam(durum) or _sozluk_tanimlari(sozluk_oku(durum))
    except Exception:
        tanimlar = {}
    try:
        ozetler = {p["ad"]: p for p in _oneri_profilleri(_profil(durum), adlar,
                                                         durum.get("profil") or {})}
    except Exception:
        ozetler = {}
    desenler, donem_kosul = _donem_desenleri(
        durum.get("donem_bilgisi"), durum.get("donem_haric"), durum.get("donem_deger_anlam"),
        durum.get("donem_ayrilan"), durum.get("donem_turleri"), durum.get("donem_kosul"))
    donem_kosul_parcalari = {p_ for v in donem_kosul.values() for p_ in v}
    # Ad Parcalari'nda onaylanan anlamlar (kesin).
    onayli = durum.get("parca_bilgisi") if isinstance(durum.get("parca_bilgisi"), dict) else {}
    with aciklama_mod._KILIT:
        notlar = dict(d.notlar)
        parca_notlari = dict(d.parca_notlari)
        aile_notlari = dict(d.aile_notlari)
    aileler = {}
    for a in adlar:
        aileler.setdefault(aciklama_mod.aile_anahtari(a), []).append(a)
    roller = {}
    for rol, kolon in (durum.get("meta") or {}).items():
        if kolon and rol in ROL_ADLARI:
            roller[str(kolon)] = ROL_ADLARI[rol]
    sadece_desen = [x[1] for x in desenler]
    donem_turler = durum.get("donem_anlam_turleri") if isinstance(
        durum.get("donem_anlam_turleri"), dict) else {}
    girdiler = []
    for a in adlar:
        t = aciklama_mod.toklar(a)
        # KOSULLU ANLAM: adinda kosul parcasi gecen kolonda kalibin anlami
        # o kosulun anlamidir (ör. RATIO'lu kolonda 3D_7D "son 3 gün ile
        # son 7 gün").
        desen_a = desenler
        if donem_kosul and any(p_ in donem_kosul_parcalari for p_ in t):
            desen_a = [(k_, r_, donem_mod.kosullu_anlam(an_, donem_kosul.get(k_), t), h_, dg_, tr_)
                       for k_, r_, an_, h_, dg_, tr_ in desenler]
        birimli_p = []
        parcalar, ozet, kart_p = _aciklama_parcalari(t, desen_a, onayli, parca_notlari,
                                                     donem_turler, birimli_p)
        aile = aciklama_mod.aile_anahtari(a)
        kardes = [k for k in aileler.get(aile, []) if k != a][:aciklama_mod.KARDES_ADET]
        an = aile_notlari.get(aile) or {}
        aile_notu = ({"kolon": an.get("kolon"), "not": an.get("not")}
                     if an.get("not") and an.get("kolon") != a else None)
        kart = _kolon_karti(kart_p)
        # Donem sayisi denetimi: kartta zaman bilgisi varsa (donem anlami
        # sayilari doldurulmus olarak) yalniz kartta da gecen sayilar
        # aranir. Ör. 3D_X2 "son 3 gun ile son 3 ile 6 gun arasi": 2 kartta
        # yok, aciklamada da olmasi gerekmez.
        donem_s = aciklama_mod.donem_sayilari(a, sadece_desen)
        if str(kart.get("zaman") or "").strip():
            kart_s = {int(x) for v in kart.values() for x in re.findall(r"(?<!\d)\d+(?!\d)", str(v or ""))}
            donem_s = [x for x in donem_s if x in kart_s]
        g = {"kolon": a, "orijinal": str(tanimlar.get(a) or "").strip(),
             "not": notlar.get(a, ""), "aile_notu": aile_notu,
             "parcalar": parcalar, "parcalar_ozet": ozet, "kart": kart,
             "kardesler": [(k, str(tanimlar.get(k) or "").strip()) for k in kardes],
             "dagilim": _dagilim_satiri(ozetler.get(a)), "rol": roller.get(a, ""),
             "aile": aile, "aile_boyu": len(aileler.get(aile, [])),
             "donem_sayilari": donem_s, "donem_birimli": birimli_p}
        g["imza"] = aciklama_mod.imza(
            ACIKLAMA_SURUMU, a, g["orijinal"], g["not"], g["aile_notu"], g["parcalar"],
            g["kardesler"], g["dagilim"], g["rol"])
        girdiler.append(g)
    return girdiler


def _aciklama_ver(durum, oncelikli=(), devam=True, hatalari_yenile=False):
    girdiler = _aciklama_girdileri(durum)
    aciklama_mod.girdileri_ver(_aciklama_klasoru(durum), girdiler, oncelikli,
                               devam=devam, hatalari_yenile=hatalari_yenile)
    return girdiler


def _aciklama_karti(durum, toplam, uyari=""):
    return {"baslik": ACIKLAMA_BASLIK, "yonerge": ACIKLAMA_YONERGE,
            "sutunlar": ACIKLAMA_SUTUNLAR.replace(
                "{sozluk_tanim}", akis_atif.adim("sozluk_tanim", durum)).replace(
                "{tanimsiz_karar}", akis_atif.adim("tanimsiz_karar", durum)), "toplam": int(toplam), "surum": 1,
            "uyari": uyari or "",
            "onceki_not": (durum.get("_onceki_notlari") or {}).get("aciklama", "")}


DONEM_TUR_KAYNAK = {"secim": "Sizin seçiminiz", "aciklama": "Açıklamadan",
                    "model": "Dil modeli", "": ""}


def _donem_turu_coz(g, metin, model_turu=None, secim=None):
    """Kolonun birimli donem parcalarinin anlam turu, oncelik sirasiyla:
    kullanicinin secimi > aciklamadaki ifade (kod, kesin) > dil modelinin
    isareti > belirsiz. metin: kolonun guncel (ya da onayli) aciklamasi.
    Doner: [{"deger", "kalip", "tur", "kaynak", "birim", "metin",
    "secenekler"}]; tur belirsizse "" (metin birim)."""
    cikti = []
    for x in g.get("donem_birimli") or []:
        dg = str(x.get("deger") or "")
        gecerli = {o["tur"]: o for o in x.get("secenekler") or []}
        tur, kaynak = "", ""
        s_ = str((secim or {}).get(dg) or "")
        if s_ in gecerli:
            tur, kaynak = s_, "secim"
        if not tur:
            m_ = donem_tur.metinden_tur(metin, donem_tur.deger_sayisi(x.get("kalip"), dg),
                                        x.get("birim_anlam") or "")
            if m_ in gecerli:
                tur, kaynak = m_, "aciklama"
        if not tur:
            m_ = str((model_turu or {}).get(dg) or "")
            if m_ in gecerli:
                tur, kaynak = m_, "model"
        cikti.append({"deger": dg, "kalip": x.get("kalip") or "", "tur": tur, "kaynak": kaynak,
                      "kaynak_adi": DONEM_TUR_KAYNAK.get(kaynak, ""),
                      "birim": x.get("birim") or "",
                      "metin": gecerli[tur]["metin"] if tur else (x.get("birim") or ""),
                      "secenekler": list(x.get("secenekler") or [])})
    return cikti


def _kart_donem_turlu(kart, turler):
    """Kartin zaman alaninda birim metni ("30 gün") kolonun turuyle ("son
    30 gün") yazilir. Doner: yeni kart."""
    k = dict(kart or {})
    z = str(k.get("zaman") or "")
    for x in turler or []:
        if x.get("tur") and x.get("birim") and x["birim"] in z:
            z = z.replace(x["birim"], x["metin"], 1)
    if z:
        k["zaman"] = z
    return k


def _aciklama_satiri(d, g):
    """Kartin tek satiri (kilit altinda cagrilir)."""
    kolon = g["kolon"]
    durum_ = aciklama_mod.satir_durumu(d, kolon)
    r = d.sonuclar.get(kolon) if durum_ in ("hazir", "hata") else None
    an = d.aile_notlari.get(g.get("aile")) or {}
    satir = {"kolon": kolon, "orijinal": g.get("orijinal") or "",
             "not": d.notlar.get(kolon, ""), "durum": durum_, "rol": g.get("rol") or "",
             "aile_boyu": int(g.get("aile_boyu") or 1),
             "aileye_uygulandi": an.get("kolon") == kolon and bool(an.get("not")),
             "aile_notu_kaynagi": (an.get("kolon") if an.get("not") and an.get("kolon") != kolon
                                   else "")}
    satir["kart"] = dict(g.get("kart") or {})
    satir["aile"] = g.get("aile") or ""
    if r:
        for a in ("aciklama", "karar", "ek", "soru", "parca", "ad_notu", "dagilim_notu", "model",
                  "kaynak", "aile_kaynagi", "hata", "denetim"):
            satir[a] = r.get(a) or ""
        satir["kontrol"] = aciklama_mod.guncel_kontrol(g, r)
        satir["ad_eksik"] = [dict(o) for o in r.get("ad_eksik") or []]
        _degisim_yaz(satir)
    # Kolonun sorusuna verilen cevap (kartta soru ve cevabiyla).
    sc = aciklama_mod.soru_cevabi(d, kolon)
    if sc:
        satir["soru_cevabi"] = sc
    satir["elle"] = bool(d.elle.get(kolon))
    satir["onayli"] = _aciklama_onayli(d, g, durum_)
    # DONEM ANLAM TURU (birimli kaliplar): her parcanin bu kolondaki turu;
    # belirsizse kartta secilir. Kartin zaman alani turle yazilir.
    if g.get("donem_birimli"):
        son_metin, _r = _son_aciklama(d, g)
        satir["donem_turleri"] = _donem_turu_coz(
            g, son_metin, (r or {}).get("donem_turu"), d.donem_turleri.get(kolon))
        satir["kart"] = _kart_donem_turlu(satir["kart"], satir["donem_turleri"])
    return satir


def _degisim_yaz(satir):
    """Satira degisim turu ve ek bilginin aciklamada gecip gecmedigi."""
    satir["degisim"] = aciklama_mod.degisim_turu(satir.get("orijinal"), satir.get("aciklama"))
    # Metin aynen kaldiysa (yalniz sona nokta) dil modelinin "Yazım
    # düzeltildi." karari yaniltir.
    if satir["degisim"] == "aynen" and str(satir.get("karar") or "").startswith(("Yazım", "Netleştirildi")):
        satir["karar"] = "Aynen alındı."
    satir["ek_acikta"] = bool(satir.get("ek")) and aciklama_mod.ek_acikta(satir["ek"],
                                                                          satir.get("aciklama"))


def _aciklama_onayli(d, g, durum_=None):
    """Kolonun guncel aciklamasi kullanicinin onayladigiyla ayni mi
    (kilit altinda)? Dil modeli surerken onay yok."""
    durum_ = durum_ or aciklama_mod.satir_durumu(d, g["kolon"])
    if durum_ not in ("hazir", "hata"):
        return False
    k = d.kabul.get(g["kolon"])
    return k is not None and k == aciklama_mod._norm(_son_aciklama(d, g)[0])


def aciklama_onayla(durum, kolonlar, onay=True):
    """Satir onayi: kolonlarin guncel aciklamasi onaylandi (ya da onay
    kaldirildi). Dil modelinin henuz yazmadigi kolon onaylanmaz."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum), "kolon_sayisi": 0}
    d = aciklama_mod.depo(_aciklama_klasoru(durum))
    n = 0
    with aciklama_mod._KILIT:
        for kolon in kolonlar or []:
            g = d.girdiler.get(str(kolon))
            if not g:
                continue
            if onay:
                if aciklama_mod.satir_durumu(d, g["kolon"]) not in ("hazir", "hata"):
                    continue
                d.kabul[g["kolon"]] = aciklama_mod._norm(_son_aciklama(d, g)[0])
            else:
                d.kabul.pop(g["kolon"], None)
            d.dokun(g["kolon"])
            n += 1
    aciklama_mod.kaydet(d)
    _kontrol_aciklama_yaz(durum)
    return {"hata": "", "kolon_sayisi": n}


SORU_GOSTER = 8          # Toplu Sorular'da parca basina gosterilen farkli soru


def _sorular(d, girdiler, bilgi=None):
    """Toplu sorular: ayni parca hakkindaki sorular parca basina tek satir
    (kilit altinda). bilgi: onayli ad parcalari; satirda parcanin onayli
    anlami ("anlam") gosterilir: soru anlamin yetmedigi yeri sorar."""
    bilgi = bilgi if isinstance(bilgi, dict) else {}
    toklar = {g["kolon"]: set(aciklama_mod.toklar(g["kolon"])) for g in girdiler}
    gecen = set().union(*toklar.values()) if toklar else set()
    gruplar = {}
    for g in girdiler:
        r = aciklama_mod.guncel_sonuc(d, g["kolon"])
        if not r or not r.get("soru") or not r.get("parca"):
            continue
        k = gruplar.setdefault(r["parca"], {"sorular": {}, "kolonlar": []})
        # Ayni soru tek satir; her sorunun kendi kolonlari.
        k["sorular"].setdefault(r["soru"], []).append(g["kolon"])
        k["kolonlar"].append(g["kolon"])
    for p in d.parca_notlari:
        if p in gecen:
            gruplar.setdefault(p, {"sorular": {}, "kolonlar": []})
    cikti = []
    for p, k in gruplar.items():
        sorular = sorted(k["sorular"].items(), key=lambda kv: -len(kv[1]))
        cikti.append({"parca": p, "sorular": [{"soru": q, "kolon_sayisi": len(ks), "kolonlar": ks[:3]}
                                              for q, ks in sorular[:SORU_GOSTER]],
                      "soru_sayisi": len(sorular), "soru_kolon": len(k["kolonlar"]),
                      "kolon_sayisi": sum(1 for t in toklar.values() if p in t),
                      "ornek": k["kolonlar"][:3], "cevap": d.parca_notlari.get(p, ""),
                      "anlam": str((bilgi.get(p) or {}).get("anlam") or "")
                      if isinstance(bilgi.get(p), dict) else ""})
    cikti.sort(key=lambda x: (-x["soru_kolon"], x["parca"]))
    return cikti


def _aciklama_canli(durum):
    """Acik kart Aciklama Duzenleme mi? Degilse kart gecmisten (onaylanmis
    hal) salt okunur cizilir; is baslatilmaz."""
    alan = durum.get("_secim_alani")
    return isinstance(alan, dict) and alan.get("adim") == "aciklama"


def _onay_satirlari(d):
    """Onaylanan halin satirlari (kilit altinda)."""
    satirlar = []
    for kolon, o in d.onay.items():
        satirlar.append({"kolon": kolon, "orijinal": o.get("orijinal") or "",
                         "not": o.get("not") or "", "durum": "hazir", "rol": "",
                         "aile_boyu": 1, "aileye_uygulandi": False, "aile_notu_kaynagi": "",
                         "aciklama": o.get("son") or "", "karar": o.get("karar") or "",
                         "ek": o.get("ek") or "", "onayli": True,
                         "soru": o.get("soru") or "", "parca": "",
                         "ad_notu": o.get("ad_notu") or "",
                         "dagilim_notu": o.get("dagilim_notu") or "",
                         "kart": {k: v for k, v in (o.get("kart") or {}).items()
                                  if str(v or "").strip()},
                         "kontrol": [], "model": "", "kaynak": "onay",
                         "ad_eksik": [dict(x) for x in o.get("ad_eksik") or []]})
        satirlar[-1]["aile"] = o.get("aile") or ""
        _degisim_yaz(satirlar[-1])
    return satirlar


def aciklama_alani(durum, son=0):
    """Kartin yoklamasi (beklemez): son'dan sonra degisen satirlar, toplu
    sorular, sayaclar ve isin durumu. Kart acik degilse onaylanan hal."""
    klasor = _aciklama_klasoru(durum)
    d = aciklama_mod.depo(klasor)
    # son sorgudan metin olarak gelir ("0" dolu sayilmasin).
    try:
        son = int(son or 0)
    except (TypeError, ValueError):
        son = 0
    if not _aciklama_canli(durum):
        with aciklama_mod._KILIT:
            satirlar = _onay_satirlari(d)
        degisen = sum(1 for x in satirlar if x["degisim"] == "degisen")
        return {"dm": "bitti", "son": 0, "satirlar": satirlar if not son else [],
                "sorular": [], "salt_okunur": True, "hata": "", "ilerleme": None,
                "atlandi": bool((durum.get("aciklama_onay") or {}).get("atla")),
                "sayac": {"toplam": len(satirlar), "hazir": len(satirlar), "degisen": degisen,
                          "soru": sum(1 for x in satirlar if x["soru"]),
                          "ad": sum(1 for x in satirlar if x["ad_notu"] or x["dagilim_notu"]),
                          "kontrol": 0, "elle": sum(1 for x in satirlar if x["not"]),
                          "hata": 0, "bekleyen": 0, "onayli": len(satirlar),
                          "onaysiz": 0, "ek": sum(1 for x in satirlar if x["ek"] and not x["ek_acikta"]),
                          "yazim": sum(1 for x in satirlar if x["degisim"] == "yazim"),
                          "ek_degisim": sum(1 for x in satirlar if x["degisim"] == "ek")}}
    with aciklama_mod._KILIT:
        bos = not d.girdiler
    if bos:
        # Sunucu yeniden basladi: girdiler bellekte yok; yeniden kurulur ve
        # yarim kalan is kaldigi yerden surer.
        _aciklama_ver(durum, devam=True)
    is_ = aciklama_mod.is_durumu(klasor)
    with aciklama_mod._KILIT:
        girdiler = list(d.girdiler.values())
        satirlar = [_aciklama_satiri(d, g) for g in girdiler
                    if not son or d.sira.get(g["kolon"], 0) > son]
        sayac = {"toplam": len(girdiler), "hazir": 0, "degisen": 0, "soru": 0,
                 "ad": 0, "kontrol": 0, "elle": 0, "hata": 0, "bekleyen": 0,
                 "onayli": 0, "onaysiz": 0, "ek": 0, "yazim": 0, "ek_degisim": 0,
                 "donem_belirsiz": 0}
        for g in girdiler:
            kolon = g["kolon"]
            dr = aciklama_mod.satir_durumu(d, kolon)
            # Donem anlami belirsiz kolon (yazilmis kolonlarda).
            if g.get("donem_birimli") and dr in ("hazir", "hata"):
                son_m, r_s = _son_aciklama(d, g)
                if any(not x["tur"] for x in _donem_turu_coz(
                        g, son_m, (r_s or {}).get("donem_turu"), d.donem_turleri.get(kolon))):
                    sayac["donem_belirsiz"] += 1
            if _aciklama_onayli(d, g, dr):
                sayac["onayli"] += 1
            else:
                sayac["onaysiz"] += 1
            if d.notlar.get(kolon):
                sayac["elle"] += 1
            if dr in ("bekliyor", "isleniyor"):
                sayac["bekleyen"] += 1
            if dr == "hata":
                sayac["hata"] += 1
            r = aciklama_mod.guncel_sonuc(d, kolon)
            if not r:
                continue
            sayac["hazir"] += 1
            dt = aciklama_mod.degisim_turu(g.get("orijinal"), r.get("aciklama"))
            if dt in ("degisen", "yazim", "ek"):
                sayac["ek_degisim" if dt == "ek" else dt] += 1
            if r.get("soru"):
                sayac["soru"] += 1
            if r.get("ad_notu") or r.get("dagilim_notu"):
                sayac["ad"] += 1
            if aciklama_mod.guncel_kontrol(g, r):
                sayac["kontrol"] += 1
            if r.get("ek") and not aciklama_mod.ek_acikta(r["ek"], r.get("aciklama")):
                sayac["ek"] += 1
        sorular = _sorular(d, girdiler, durum.get("parca_bilgisi"))
        sira = d.sayac
    dm = "calisiyor" if is_["calisiyor"] else ("iptal" if is_["iptal"] and is_["bekleyen"]
                                               else "bitti")
    # Anlam kaymasi denetimi: dil modeli bitip cevapsiz toplu soru kalmayinca.
    kayma = _kayma_alani(klasor, d, girdiler, baslat=dm != "calisiyor" and not sayac["bekleyen"]
                         and not any(x["soru_kolon"] > 0 and not x["cevap"] for x in sorular))
    # gelecek: iptal aninda yolda olan cagrilar; sonuclari gelince satirlar
    # duzenlenmis olur, kart o zamana dek yoklamayi surdurur.
    return {"dm": dm, "son": sira, "satirlar": satirlar, "sorular": sorular, "kayma": kayma,
            "sayac": sayac, "hata": is_["hata"], "salt_okunur": False,
            "gelecek": is_["gelecek"] if dm == "iptal" else 0,
            "ilerleme": {"biten": is_["biten"], "toplam": is_["toplam"],
                         "gecen": is_["gecen"]} if is_["calisiyor"] else None}


# ANLAMI KAYAN AILELER: aciklamalar yazilip toplu sorular cevaplaninca dil
# modeli her ailenin bir kolonunda (ailesi olmayan kolonda kendisinde)
# orijinal aciklamayla yeni aciklamayi karsilastirir (llm.aciklama_kayma).
# Buyuk kayma kullaniciya aile basina sorulur; cevap ailenin hepsine aile
# notu olarak gider ve dil modeli aileyi yeniden yazar (ya da kullanici
# "Yeni Aciklama Dogru" der). Sonuc ve kararlar calismanin kaydinda
# (aciklama_duzen.kaymalar, kayma_kararlari): ayni aciklama yeniden
# sorulmaz.
KAYMA_PAKET = 8
_KAYMA_IS = {}                     # klasor -> {"durum", "biten", "toplam", "hata"}
_KAYMA_KILIT = threading.Lock()


def _kayma_imzasi(g, r):
    return aciklama_mod.imza(g.get("orijinal") or "", (r or {}).get("aciklama") or "")


def _kayma_adaylari(d, girdiler):
    """{aile: (temsilci girdi, sonuc, uye sayisi)}: butun uyeleri yazilmis
    aileler; temsilci orijinali dolu, dil modelinin yazdigi ilk uye (kilit
    altinda cagrilir)."""
    uyeler = {}
    for g in girdiler:
        uyeler.setdefault(g.get("aile") or g["kolon"], []).append(g)
    cikti = {}
    for a, gs in uyeler.items():
        if any(aciklama_mod.satir_durumu(d, g["kolon"]) in ("bekliyor", "isleniyor", "yok") for g in gs):
            continue
        for g in gs:
            r = aciklama_mod.guncel_sonuc(d, g["kolon"])
            if (r and r.get("aciklama") and r.get("kaynak") not in ("hata", "elle")
                    and str(g.get("orijinal") or "").strip()):
                cikti[a] = (g, r, len(gs))
                break
    return cikti


def _kayma_durumu(klasor):
    with _KAYMA_KILIT:
        return dict(_KAYMA_IS.get(klasor) or {"durum": "yok", "biten": 0, "toplam": 0, "hata": ""})


def _kayma_baslat(klasor, d, adaylar):
    """Sonucu guncel olmayan (aciklamasi degismis ya da hic bakilmamis) ve
    karari verilmemis ailelerin temsilcileri arka planda denetlenir."""
    with aciklama_mod._KILIT:
        isler = []
        for a, (g, r, _n) in adaylar.items():
            if a in d.kayma_kararlari:
                continue
            k = d.kaymalar.get(a) or {}
            if k.get("imza") == _kayma_imzasi(g, r):
                continue
            isler.append((a, g, r))
    with _KAYMA_KILIT:
        if (_KAYMA_IS.get(klasor) or {}).get("durum") == "calisiyor":
            return
        if not isler:
            if klasor not in _KAYMA_IS:
                _KAYMA_IS[klasor] = {"durum": "bitti", "biten": 0, "toplam": 0, "hata": ""}
            return
        k = _KAYMA_IS[klasor] = {"durum": "calisiyor", "biten": 0, "toplam": len(isler), "hata": ""}

    def paket(liste):
        girdi = [{"kolon": g["kolon"], "orijinal": g.get("orijinal") or "",
                  "aciklama": r.get("aciklama") or "",
                  "kart": {e: (g.get("kart") or {}).get(a_) for a_, e in KART_ADLARI}}
                 for _a, g, r in liste]
        try:
            sonuc, hata = llm_mod.aciklama_kayma(girdi)
        except Exception as e:
            sonuc, hata = {}, "%s: %s" % (type(e).__name__, str(e)[:200])
        with aciklama_mod._KILIT:
            for a, g, r in liste:
                x = sonuc.get(g["kolon"])
                if x:
                    d.kaymalar[a] = {"kolon": g["kolon"], "imza": _kayma_imzasi(g, r),
                                     "kayma": x["kayma"], "neden": x["neden"]}
        with _KAYMA_KILIT:
            k["biten"] += len(liste)
        return hata

    def calis():
        hatalar = []
        try:
            with futures.ThreadPoolExecutor(max_workers=aciklama_mod.PARALEL) as ex:
                for h in ex.map(paket, [isler[i:i + KAYMA_PAKET] for i in range(0, len(isler), KAYMA_PAKET)]):
                    if h:
                        hatalar.append(h)
        except Exception as e:
            hatalar.append("%s: %s" % (type(e).__name__, str(e)[:200]))
        aciklama_mod.kaydet(d, zorla=True)
        with _KAYMA_KILIT:
            k["hata"] = " ".join(dict.fromkeys(hatalar))
            k["durum"] = "bitti"
    threading.Thread(target=calis, daemon=True).start()


def _kayma_alani(klasor, d, girdiler, baslat):
    """Kartin "Anlami Kayan Aileler" verisi. baslat: dil modeli bitti ve
    cevapsiz toplu soru yok; denetim o zaman baslar (kilit disinda)."""
    with aciklama_mod._KILIT:
        adaylar = _kayma_adaylari(d, girdiler)
    if baslat:
        _kayma_baslat(klasor, d, adaylar)
    durum_ = _kayma_durumu(klasor)
    aileler = []
    with aciklama_mod._KILIT:
        boy = Counter(g.get("aile") or g["kolon"] for g in girdiler)
        gorulen = set()
        for a, (g, r, n) in adaylar.items():
            k = d.kaymalar.get(a) or {}
            kr = d.kayma_kararlari.get(a)
            if not kr and not (k.get("kayma") == "buyuk" and k.get("imza") == _kayma_imzasi(g, r)):
                continue
            gorulen.add(a)
            aileler.append({"anahtar": a, "kolon_sayisi": n, "kolon": g["kolon"],
                            "orijinal": g.get("orijinal") or "", "aciklama": r.get("aciklama") or "",
                            "neden": (kr or {}).get("neden") or k.get("neden") or "",
                            "karar": (kr or {}).get("karar") or "", "cevap": (kr or {}).get("cevap") or "",
                            "yaziliyor": False, "kosul": _kosul_onerisi_gorunur(d, a)})
        # Karari verilmis ama uyeleri yeniden yazilan aile de listede kalir.
        for a, kr in d.kayma_kararlari.items():
            if a in gorulen or a not in boy:
                continue
            ornek = kr.get("kolon") or ""
            g = d.girdiler.get(ornek) or {}
            aileler.append({"anahtar": a, "kolon_sayisi": boy[a], "kolon": ornek,
                            "orijinal": g.get("orijinal") or "", "aciklama": "",
                            "neden": kr.get("neden") or "", "karar": kr.get("karar") or "",
                            "cevap": kr.get("cevap") or "", "yaziliyor": True,
                            "kosul": _kosul_onerisi_gorunur(d, a)})
    aileler.sort(key=lambda x: (bool(x["karar"]), -x["kolon_sayisi"], x["anahtar"]))
    # Karari verilmemis kosullu anlam onerisi de karar bekler; hazirlanan
    # oneri varken kart yoklamayi surdurur.
    return dict(durum_, aileler=aileler,
                bekleyen=sum(1 for x in aileler if not x["karar"] or (
                    x["kosul"] and x["kosul"].get("durum") == "hazir" and not x["kosul"].get("karar"))),
                oneri_suruyor=any(x["kosul"] and x["kosul"].get("durum") == "calisiyor"
                                  for x in aileler))


def _kosul_onerisi_gorunur(d, aile):
    """Kartta gosterilecek oneri (kilit altinda); yoksa None. Kalip ve
    anlam ekrandaki gibi ([sayı 1]); ham hali kayit icin ayri."""
    o = d.kosul_onerileri.get(aile)
    if not o:
        return None
    o = dict(o)
    if o.get("kalip"):
        o["kalip_gorunur"] = _donem_kalip_gorunur(o["kalip"])
    return o


def aciklama_kayma_karari(durum, aile, karar, cevap=""):
    """Anlami kayan aile icin kullanicinin karari ("cevap" ya da "dogru";
    bos: karari kaldirir)."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum)}
    klasor = _aciklama_klasoru(durum)
    d = aciklama_mod.depo(klasor)
    aile = str(aile or "")
    karar = str(karar or "")
    if karar == "cevap" and not str(cevap or "").strip():
        return {"hata": "Önce ailenin doğru anlamını yazın."}
    with aciklama_mod._KILIT:
        k = d.kaymalar.get(aile) or {}
        kr = d.kayma_kararlari.get(aile) or {}
        kolon = k.get("kolon") or kr.get("kolon") or ""
        neden = k.get("neden") or kr.get("neden") or ""
    if not kolon:
        return {"hata": "Bu aile için anlam kayması kaydı yok."}
    hata = aciklama_mod.kayma_karari_yaz(klasor, aile, kolon, neden, karar, cevap)
    # KOSULLU ANLAM ONERISI: cevap Donem Bilgisi'ne kosullu anlam olarak
    # da kaydedilebilir mi (arka planda; kaydetmek kullanicinin karari).
    # Karar degisirse karari verilmemis oneri kalkar; kaydedilmis olan
    # Donem Bilgisi'nde kalir (kartta «Geri Al» ile ya da 01.2.4.1'de
    # degistirilir).
    if not hata:
        if karar == "cevap":
            _kosul_onerisi_baslat(durum, aciklama_mod.depo(klasor), aile, kolon, neden,
                                  str(cevap or "").strip())
        else:
            with aciklama_mod._KILIT:
                o = d.kosul_onerileri.get(aile) or {}
                if o.get("karar") != "kaydet":
                    d.kosul_onerileri.pop(aile, None)
            aciklama_mod.kaydet(d, zorla=True)
    _aciklama_ver(durum, oncelikli=[kolon], devam=True)
    _kontrol_aciklama_yaz(durum)
    return {"hata": hata or ""}


# ---------------------------------------------------------------------------
# ANLAMI KAYAN AILENIN CEVABINDAN KOSULLU ANLAM ONERISI
# Kullanici kayan ailenin dogru anlamini yazinca dil modeli cevabin bir
# donem kalibinin adda belirli bir parca gectiginde farkli anlam tasidigini
# gosterip gostermedigine bakar (ör. RATIO gecince <N>D_<N>D "son <N> gün
# ile son <N> gün"). Oneri KOD ILE DOGRULANIR: anlam kalibin yer
# tutuculariyla yazilmis olmali; ornek kolonun degeriyle doldurulunca
# cikan sayilar kullanicinin cevabinda (cevapta sayi yoksa orijinal
# aciklamada) gecmeli; parca adda gecmeli; genel anlamdan farkli olmali.
# Etkilenen oteki kolonlardan orijinal aciklamasindaki sayilarla tutmayan
# varsa kartta listelenir. Kaydet: calismanin donem bilgisine
# (durum["donem_kosul"], 01.2.4.1 karari) ve hafizaya yazilir; o kalibi ve
# parcayi tasiyan kolonlarin karti yeniden kurulur, aciklamalari yeniden
# yazilir.
# ---------------------------------------------------------------------------
_SAYI_RE = re.compile(r"(?<!\d)\d+(?!\d)")
KOSUL_ONERI_UYMAYAN_ADET = 5


def _sayilar(metin):
    return [int(x) for x in _SAYI_RE.findall(str(metin or ""))]


def _sayi_sirasi_uyar(dolu, kaynak):
    """Dolu anlamdaki sayilar kaynak metinde AYNI SIRAYLA geciyor mu (araya
    baska sayi girebilir)? "son 7 gün ile son 3 gün" "son 3 günün son 7
    güne oranı"na uymaz."""
    it = iter(_sayilar(kaynak))
    return all(any(n == k for k in it) for n in _sayilar(dolu))


def _ad_kalip_degerleri(ad, kaliplar):
    """Adda gecen donem kaliplari: [(kalip, deger, konumlar)]; daha genis
    bir kalibin icinde kalan eslesme atilir (3D_7D'deki 3D, <N>D)."""
    t = donem_mod._toklar(ad)
    bulunan = []
    for k in kaliplar:
        r = donem_mod.kalip_deseni(k)
        if r is None:
            continue
        ikili = "_" in str(k)
        for i, p in enumerate(t):
            if ikili and i + 1 < len(t) and r.match(p + "_" + t[i + 1]):
                bulunan.append((k, p + "_" + t[i + 1], {i, i + 1}))
                break
            if not ikili and r.match(p):
                bulunan.append((k, p, {i}))
                break
    return [b for b in bulunan if not any(b[2] < o[2] for o in bulunan)]


def _ad_harf_parcalari(ad, konumlar):
    t = donem_mod._toklar(ad)
    return list(dict.fromkeys(p for i, p in enumerate(t)
                              if i not in konumlar and p.isalpha() and len(p) > 1))


def _kalip_numarali(kalip):
    """Dil modeline: <N>D_<N>D -> <N1>D_<N2>D (tek sayili kalip aynen)."""
    yt = donem_mod._YT_KALIP.findall(kalip)
    if len(yt) < 2:
        return kalip
    sayac = iter(range(1, len(yt) + 1))
    return donem_mod._YT_KALIP.sub(
        lambda m: ("<NN%d>" if m.group(0) == "<NN>" else "<N%d>") % next(sayac), kalip)


def _kosul_onerisi_dogrula(m, kolon, cevap, bilgi, kosul, orijinaller):
    """Dil modelinin onerisi (m) dogrulanir. Doner: oneri sozlugu
    (durum: "hazir" | "zaten" | "yok" | "dogrulanamadi")."""
    kalip, parca = m.get("kalip") or "", m.get("parca") or ""
    if not m.get("kosul"):
        return {"durum": "yok", "neden": m.get("neden") or ""}
    kv = {k: (dg, yer) for k, dg, yer in _ad_kalip_degerleri(kolon, list(bilgi))}
    if kalip not in kv:
        return {"durum": "dogrulanamadi", "neden": "Önerilen kalıp bu kolonun adında geçmiyor."}
    deger, yer = kv[kalip]
    if parca not in _ad_harf_parcalari(kolon, set().union(*[y for _d, y in kv.values()])):
        return {"durum": "dogrulanamadi", "neden": "Önerilen parça bu kolonun adında geçmiyor."}
    ham = m.get("anlam") or ""
    if _SAYI_RE.search(re.sub(r"<[^<>]*>", "", ham)):
        return {"durum": "dogrulanamadi", "neden": "Önerilen anlamda sayı yer tutucu yerine rakamla yazılmış."}
    anlam = donem_mod.anlam_duzelt(kalip, ham)
    if not anlam or donem_mod.yer_tutucu_hatasi(kalip, anlam):
        return {"durum": "dogrulanamadi", "neden": "Önerilen anlamın yer tutucuları kalıba uymuyor."}
    dolu = donem_mod.deger_anlami(kalip, anlam, deger)
    if dolu == anlam or not _sayilar(dolu):
        return {"durum": "dogrulanamadi", "neden": "Önerilen anlamda kalıbın sayıları kullanılmamış."}
    mevcut = (kosul.get(kalip) or {}).get(parca) or ""
    genel = donem_mod.deger_anlami(kalip, bilgi[kalip], deger)
    if re.sub(r"\s+", " ", dolu).strip().lower() == re.sub(r"\s+", " ", genel).strip().lower():
        return {"durum": "yok", "neden": "Önerilen anlam kalıbın genel anlamıyla aynı."}
    # ORNEK KOLONUN SAYILARI: cevapta sayi varsa cevaptakiler, yoksa
    # orijinal aciklamadakiler.
    kaynak = cevap if _sayilar(cevap) else str(orijinaller.get(kolon) or "")
    if not _sayilar(kaynak):
        return {"durum": "dogrulanamadi",
                "neden": "Cevapta ve orijinal açıklamada sayı yok; anlam sayılarla doğrulanamadı."}
    if not _sayi_sirasi_uyar(dolu, kaynak):
        return {"durum": "dogrulanamadi",
                "neden": "Önerilen anlam %s için «%s» diyor; bu sayılar %s bu sırayla geçmiyor."
                         % (deger, dolu, "cevabınızda" if _sayilar(cevap) else "orijinal açıklamada")}
    # ETKILENEN KOLONLAR: kalip ve parca birlikte gecen kart kolonlari.
    etkilenen, uymayan = [], []
    for ad in orijinaller:
        kv_ = _ad_kalip_degerleri(ad, [kalip])
        if not kv_ or parca not in _ad_harf_parcalari(ad, kv_[0][2]):
            continue
        dg = kv_[0][1]
        d_ = donem_mod.deger_anlami(kalip, anlam, dg)
        etkilenen.append((ad, dg, d_))
        if ad != kolon and _sayilar(orijinaller.get(ad)) and not _sayi_sirasi_uyar(d_, orijinaller.get(ad)):
            uymayan.append([ad, d_, str(orijinaller.get(ad) or "")[:300]])
    return {"durum": "zaten" if mevcut == anlam else "hazir",
            "kalip": kalip, "parca": parca, "anlam": anlam, "neden": m.get("neden") or "",
            "deger": deger, "dolu": dolu, "genel": genel, "mevcut": mevcut,
            "kolon_sayisi": len(etkilenen),
            "ornekler": _kosul_ornekleri([e for e in etkilenen if e[0] != kolon]),
            "uymayan_sayisi": len(uymayan), "uymayan": uymayan[:KOSUL_ONERI_UYMAYAN_ADET]}


def _kosul_onerisi_baslat(durum, d, aile, kolon, neden, cevap):
    bilgi = {str(k): str(v) for k, v in (durum.get("donem_bilgisi") or {}).items()
             if str(v or "").strip()}
    kosul = {str(k): dict(v) for k, v in (durum.get("donem_kosul") or {}).items()
             if isinstance(v, dict)}
    with aciklama_mod._KILIT:
        onceki = d.kosul_onerileri.get(aile) or {}
        # Kaydedilmis oneri yeni cevapla degismez (once «Geri Al»).
        if onceki.get("karar") == "kaydet":
            return
        g = dict(d.girdiler.get(kolon) or {})
        r = dict(d.sonuclar.get(kolon) or {})
        orijinaller = {k: str(x.get("orijinal") or "") for k, x in d.girdiler.items()}
        kv = _ad_kalip_degerleri(kolon, list(bilgi))
        if not kv:
            d.kosul_onerileri.pop(aile, None)
            return
        d.kosul_onerileri[aile] = {"durum": "calisiyor", "cevap": cevap, "kolon": kolon, "karar": ""}
    t = donem_mod._toklar(kolon)
    konum = set().union(*[y for _k, _d, y in kv])
    donemler = []
    for k, dg, _y in kv:
        sirali = donem_mod._sirali_sayilar(k, dg) or []
        genel_anlam = donem_mod.kosullu_anlam(bilgi[k], kosul.get(k), t)
        donemler.append({"kalip": _kalip_numarali(k), "ham": k, "deger": dg,
                         "sayilar": ", ".join("<N%d>=%s" % (i + 1, n) for i, n in enumerate(sirali)),
                         "genel": donem_mod.deger_anlami(k, genel_anlam, dg)})
    girdi = {"kolon": kolon, "orijinal": g.get("orijinal") or "", "aciklama": r.get("aciklama") or "",
             "soru": neden, "cevap": cevap, "donemler": donemler,
             "parcalar": _ad_harf_parcalari(kolon, konum)}
    numara = {x["kalip"]: x["ham"] for x in donemler}

    def calis():
        try:
            m, hata = llm_mod.aciklama_kosul_cikar(girdi)
        except Exception as e:
            m, hata = {}, "%s: %s" % (type(e).__name__, str(e)[:200])
        if hata:
            sonuc = {"durum": "hata", "neden": hata}
        else:
            m["kalip"] = numara.get(m.get("kalip") or "", m.get("kalip") or "")
            sonuc = _kosul_onerisi_dogrula(m, kolon, cevap, bilgi, kosul, orijinaller)
        with aciklama_mod._KILIT:
            o = d.kosul_onerileri.get(aile) or {}
            if o.get("durum") != "calisiyor" or o.get("cevap") != cevap:
                return
            d.kosul_onerileri[aile] = dict(sonuc, cevap=cevap, kolon=kolon, karar="")
        aciklama_mod.kaydet(d, zorla=True)
    threading.Thread(target=calis, daemon=True).start()


# ---------------------------------------------------------------------------
# KOSUL ONERISI (01.2.4.1 Kosullari Duzenle): kalibin gectigi ve sozlukte
# aciklamasi olan BUTUN kolonlar (orneklem yok) paketler halinde dil
# modeline gider: aciklama kalibin genel anlamiyla ayni donemi mi anlatiyor
# (uyumlu / uyumsuz / belirsiz; uyumsuzsa dogru donem anlami). Sonra KOD
# parcalara baglar: bir parca icin oneri ancak
#   * o parcanin gectigi kontrol edilmis kolonlardan hicbiri uyumlu degilse
#     ve en az biri uyumsuzsa,
#   * secilen anlam (uyumsuz kolonlarda en cok onerilen) o parcanin butun
#     uyumsuz kolonlarinin aciklamasindaki sayilarla ayni sirayla tutuyorsa
# cikar. Ayni kolon kumesini kapsayan parcalardan biri gosterilir (otekiler
# "ayni kolonlarda" diye yazilir); baska bir onerinin kolonlarinin alt
# kumesi olan parca gosterilmez. Hicbir parcaya baglanamayan uyumsuz
# kolonlar ayrica listelenir (kullanici elle baksin). Sonuc bellekte,
# (kalip, anlam, kontrol edilen kolonlar ve aciklamalari) imzasiyla.
# ---------------------------------------------------------------------------
KOSUL_DENETIM_PAKET = 25
KOSUL_DENETIM_PARALEL = 4
KOSUL_DENETIM_ORNEK = 3
KOSUL_DENETIM_LISTE = 10
_KOSUL_DENETIM = {}                       # imza -> is
_KOSUL_DENETIM_KILIT = threading.Lock()


def _kosul_denetim_kolonlari(durum, kalip, kaliplar):
    """Kalibin gectigi ve aciklamasi olan kolonlar: [(ad, deger, aciklama,
    parcalar)], veri setindeki sirayla. Kalip adda daha genis bir kalibin
    icinde kaliyorsa (3D_7D'deki 3D) o kolon bu kalibin degildir."""
    adlar, tanimlar = _donem_kaynak(durum)
    kaliplar = list(dict.fromkeys([kalip] + [k for k in kaliplar if k]))
    cikti = []
    for ad in adlar:
        bul = [b for b in _ad_kalip_degerleri(ad, kaliplar) if b[0] == kalip]
        if not bul:
            continue
        tanim = re.sub(r"\s+", " ", str(tanimlar.get(ad) or "")).strip()
        _k, deger, yer = bul[0]
        cikti.append((str(ad), deger, tanim, _ad_harf_parcalari(ad, yer)))
    return cikti


def _kosul_denetim_grupla(kalip, anlam, kolonlar, sonuc):
    """Dil modelinin kolon kararlarindan parca onerileri (bkz. ustteki not)."""
    uyumlu, uyumsuz, belirsiz = {}, {}, set()
    for ad, deger, tanim, parcalar in kolonlar:
        x = sonuc.get(ad)
        if not x or not tanim:
            continue
        if x["uyum"] == "uyumlu":
            uyumlu[ad] = parcalar
            continue
        if x["uyum"] != "uyumsuz":
            belirsiz.add(ad)
            continue
        a = ""
        ham = x.get("anlam") or ""
        if ham and not _SAYI_RE.search(re.sub(r"<[^<>]*>", "", ham)):
            a = donem_mod.anlam_duzelt(kalip, ham)
            dolu = donem_mod.deger_anlami(kalip, a, deger) if a else ""
            if (not a or donem_mod.yer_tutucu_hatasi(kalip, a) or dolu == a
                    or not _sayi_sirasi_uyar(dolu, tanim)):
                a = ""
        uyumsuz[ad] = {"deger": deger, "tanim": tanim, "parcalar": parcalar, "anlam": a,
                       "neden": x.get("neden") or ""}
    bilgi = {ad: (deger, tanim) for ad, deger, tanim, _p in kolonlar}
    toplam = Counter(p for _a, _d, _t, ps in kolonlar for p in ps)
    adaylar = []
    for p in sorted({p for u in uyumsuz.values() for p in u["parcalar"]}):
        if any(p in ps for ps in uyumlu.values()):
            continue
        kume = frozenset(ad for ad, u in uyumsuz.items() if p in u["parcalar"])
        sayac = Counter(re.sub(r"\s+", " ", uyumsuz[ad]["anlam"]).strip()
                        for ad in kume if uyumsuz[ad]["anlam"])
        if not sayac:
            continue
        secilen, _n = max(sayac.items(), key=lambda kv: (kv[1], -len(kv[0])))
        dolular = [(ad, donem_mod.deger_anlami(kalip, secilen, bilgi[ad][0])) for ad in sorted(kume)]
        if not all(_sayi_sirasi_uyar(d, bilgi[ad][1]) for ad, d in dolular):
            continue
        adaylar.append((p, kume, secilen, dolular))
    # Ayni kumeyi kapsayanlar tek oneri; baska bir onerinin alt kumesi olan atilir.
    adaylar.sort(key=lambda x: (-len(x[1]), -toplam[x[0]], x[0]))
    oneriler, alinan = [], []
    for p, kume, secilen, dolular in adaylar:
        es = next((o for o in oneriler if o["_kume"] == kume), None)
        if es is not None:
            es["ayni"].append(p)
            continue
        if any(kume < o["_kume"] for o in oneriler):
            continue
        nedenler = Counter(uyumsuz[ad]["neden"] for ad in kume if uyumsuz[ad]["neden"])
        oneriler.append({
            "_kume": kume, "parca": p, "anlam": secilen, "ayni": [],
            "neden": nedenler.most_common(1)[0][0] if nedenler else "",
            "uyumsuz": len(kume), "toplam": toplam[p],
            "ayni_anlam": _kosul_ayni_anlam(kume, uyumsuz, secilen),
            "ornekler": [[ad, bilgi[ad][0], bilgi[ad][1][:300], d]
                         for ad, d in dolular[:KOSUL_DENETIM_ORNEK]]})
        alinan.append(kume)
    aciklanan = set().union(*alinan) if alinan else set()
    kalan = [ad for ad in uyumsuz if ad not in aciklanan]
    for o in oneriler:
        o.pop("_kume")
    return {"oneriler": {o["parca"]: o for o in oneriler},
            "kontrol": len([1 for _a, _d, t, _p in kolonlar if t]),
            "uyumlu": len(uyumlu), "uyumsuz": len(uyumsuz), "belirsiz": len(belirsiz),
            "aciklanamayan_sayisi": len(kalan),
            "aciklanamayan": [[ad, uyumsuz[ad]["deger"], uyumsuz[ad]["tanim"][:300],
                               donem_mod.deger_anlami(kalip, anlam, uyumsuz[ad]["deger"])]
                              for ad in kalan[:KOSUL_DENETIM_LISTE]]}


def _kosul_ayni_anlam(kume, uyumsuz, secilen):
    """Kumedeki uyumsuz kolonlardan kacinda dil modeli ayni anlami yazdi."""
    return sum(1 for ad in kume if re.sub(r"\s+", " ", uyumsuz[ad]["anlam"]).strip() == secilen)


def donem_kosul_onerisi(durum, kalip, anlam, kaliplar=None, yeniden=False):
    """01.2.4.1 Kosullari Duzenle onerileri. Ilk cagrida arka planda
    baslar ({"durum": "calisiyor", "biten", "toplam"}); bitince ayni
    cagri sonucu doner ({"durum": "hazir", "oneriler": {PARCA: {...}},
    ...}). Kalibin anlami ya da aciklamalar degisirse yeniden bakilir.
    Hata kalir ({"durum": "hata"}); yeniden=True (kartta «Yeniden Dene»)
    isi bastan baslatir. Calisma ve oturum dosyasi degismez."""
    kalip = re.sub(r"\s+", "", str(kalip or "")).upper()
    anlam = re.sub(r"\s+", " ", str(anlam or "")).strip()
    if not kalip or donem_mod.kalip_deseni(kalip) is None or not anlam:
        return {"durum": "yok"}
    if donem_mod.yer_tutucu_hatasi(kalip, anlam):
        return {"durum": "yok"}
    kaliplar = [re.sub(r"\s+", "", str(k or "")).upper() for k in (kaliplar or [])]
    kolonlar = _kosul_denetim_kolonlari(durum, kalip, kaliplar)
    bakilacak = [(ad, deger, tanim) for ad, deger, tanim, _p in kolonlar if tanim]
    if not bakilacak:
        return {"durum": "hazir", "oneriler": {}, "kontrol": 0, "uyumlu": 0, "uyumsuz": 0,
                "belirsiz": 0, "aciklanamayan_sayisi": 0, "aciklanamayan": []}
    imza = hashlib.sha1(json.dumps([kalip, anlam, bakilacak], ensure_ascii=False)
                        .encode("utf-8")).hexdigest()
    with _KOSUL_DENETIM_KILIT:
        is_ = _KOSUL_DENETIM.get(imza)
        if is_ is not None and yeniden and is_["durum"] == "hata":
            is_ = None
        if is_ is not None:
            if is_["durum"] == "hazir":
                return dict(is_["cikti"], durum="hazir")
            if is_["durum"] == "calisiyor":
                return {"durum": "calisiyor", "biten": is_["biten"], "toplam": is_["toplam"]}
            return {"durum": "hata", "hata": is_.get("hata") or ""}
        is_ = _KOSUL_DENETIM[imza] = {"durum": "calisiyor", "biten": 0, "toplam": len(bakilacak)}
    numarali = _kalip_numarali(kalip)
    girdi = [{"ad": ad, "deger": dg, "aciklama": tn,
              "sayilar": ", ".join("<N%d>=%s" % (i + 1, n)
                                   for i, n in enumerate(donem_mod._sirali_sayilar(kalip, dg) or [])),
              "genel": donem_mod.deger_anlami(kalip, anlam, dg)} for ad, dg, tn in bakilacak]

    def paket(liste):
        try:
            sonuc, hata = llm_mod.donem_kosul_denetle(numarali, liste)
        except Exception as e:
            sonuc, hata = {}, "%s: %s" % (type(e).__name__, str(e)[:200])
        with _KOSUL_DENETIM_KILIT:
            is_["biten"] += len(liste)
        return sonuc, hata

    def calis():
        sonuc, hatalar = {}, []
        try:
            with futures.ThreadPoolExecutor(max_workers=KOSUL_DENETIM_PARALEL) as ex:
                for s_, h in ex.map(paket, [girdi[i:i + KOSUL_DENETIM_PAKET]
                                            for i in range(0, len(girdi), KOSUL_DENETIM_PAKET)]):
                    sonuc.update(s_)
                    if h:
                        hatalar.append(h)
            if hatalar and not sonuc:
                raise RuntimeError(" ".join(dict.fromkeys(hatalar)))
            cikti = _kosul_denetim_grupla(kalip, anlam, kolonlar, sonuc)
            cikti["eksik"] = len(bakilacak) - len(sonuc)
            with _KOSUL_DENETIM_KILIT:
                is_.update(durum="hazir", cikti=cikti)
        except Exception as e:
            with _KOSUL_DENETIM_KILIT:
                is_.update(durum="hata", hata=str(e)[:300])
    threading.Thread(target=calis, daemon=True).start()
    return {"durum": "calisiyor", "biten": 0, "toplam": len(bakilacak)}


def _kosul_yaz(durum, kalip, parca, anlam):
    """Calismanin donem bilgisine (durum ve 01.2.4.1 karari) ve hafizaya
    kalibin PARCA kosulunu yazar (anlam bos: kosulu kaldirir). Doner: hata
    ya da None."""
    dk = {str(k): dict(v) for k, v in (durum.get("donem_kosul") or {}).items() if isinstance(v, dict)}
    v = dict(dk.get(kalip) or {})
    if anlam:
        v[parca] = anlam
    else:
        v.pop(parca, None)
    if v:
        dk[kalip] = dict(sorted(v.items()))
    else:
        dk.pop(kalip, None)
    durum["donem_kosul"] = dk
    for x in durum.get("donem_bilgisi_karari") or []:
        if isinstance(x, dict) and str(x.get("kalip")) == kalip:
            x["kosullu"] = dict(v)
    haf = donem_mod.hafiza()
    hk = donem_mod.hafiza_anahtari(kalip, haf, donem_mod.hafiza_ayri()) or kalip
    hv = dict(donem_mod.hafiza_kosul().get(hk) or {})
    if anlam:
        hv[parca] = anlam
    else:
        hv.pop(parca, None)
    return donem_mod.hafizaya_kosul_yaz({hk: hv})


def aciklama_kosul_karari(durum, aile, karar):
    """Anlami kayan ailenin kosullu anlam onerisine karar: "kaydet" (Donem
    Bilgisi'ne ve hafizaya yazar), "kaydetme" ya da "" (karari geri alir;
    kaydedildiyse onceki hali yazilir). Doner: {"hata", "kaydet"}: kaydet
    True ise cagiran oturum durumunu kaydeder."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum)}
    klasor = _aciklama_klasoru(durum)
    d = aciklama_mod.depo(klasor)
    aile, karar = str(aile or ""), str(karar or "")
    with aciklama_mod._KILIT:
        o = dict(d.kosul_onerileri.get(aile) or {})
    if o.get("durum") != "hazir":
        return {"hata": "Bu aile için kaydedilecek koşullu anlam önerisi yok."}
    kalip, parca, anlam = o["kalip"], o["parca"], o["anlam"]
    degisti = False
    if karar == "kaydet":
        if o.get("karar") == "kaydet":
            return {"hata": ""}
        if kalip not in (durum.get("donem_bilgisi") or {}):
            return {"hata": "%s Dönem Bilgisi'nde yok; koşullu anlam kaydedilemez."
                    % _donem_kalip_gorunur(kalip)}
        onceki = ((durum.get("donem_kosul") or {}).get(kalip) or {}).get(parca) or ""
        hata = _kosul_yaz(durum, kalip, parca, anlam)
        degisti = True
        o.update(karar="kaydet", onceki=onceki)
    elif karar == "kaydetme":
        hata = None
        o.update(karar="kaydetme")
    else:
        hata = None
        if o.get("karar") == "kaydet":
            # Kaydedilen anlam degismediyse onceki hali geri yazilir.
            simdiki = ((durum.get("donem_kosul") or {}).get(kalip) or {}).get(parca) or ""
            if simdiki == anlam:
                hata = _kosul_yaz(durum, kalip, parca, o.get("onceki") or "")
                degisti = True
        o.update(karar="")
        o.pop("onceki", None)
    with aciklama_mod._KILIT:
        d.kosul_onerileri[aile] = o
    aciklama_mod.kaydet(d, zorla=True)
    _aciklama_ver(durum, devam=True)
    _kontrol_aciklama_yaz(durum)
    return {"hata": hata or "", "kaydet": degisti}


def _kart_kapali(durum):
    return ("Bu kart artık düzenlenemez; değiştirmek için %s adımına dönün."
            % akis_atif.adim("aciklama", durum))


def aciklama_not_kaydet(durum, kolon, metin, tam=False):
    """Kullanicinin notu kaydedilir ve kolon beklemeden yeniden kontrol
    edilir. Not aileye uygulanmissa aile notu da guncellenir. tam: metin
    kartin "Düzenleme" alanindaki onerinin duzeltilmis hali; kolonun
    aciklamasi AYNEN odur (dil modeli yeniden yazmaz, bkz.
    aciklama_duzen.elle_yaz). Bos tam metin duzenlemeyi kaldirir; oneriyi
    dil modeli yeniden yazar."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum), "kolon_sayisi": 0}
    klasor = _aciklama_klasoru(durum)
    kolon = str(kolon or "").strip()
    if tam:
        hata = aciklama_mod.elle_yaz(klasor, kolon, metin)
        d = aciklama_mod.depo(klasor)
        with aciklama_mod._KILIT:
            g0 = d.girdiler.get(kolon) or {}
            an = d.aile_notlari.get(g0.get("aile")) or {}
        # Aileye uygulanmis duzenleme degisince uyeler de guncellenir.
        if an.get("elle") and an.get("kolon") == kolon:
            _n, _atlanan, h2 = aciklama_mod.aileye_elle_yaz(klasor, kolon, bool(str(metin or "").strip()))
            hata = h2 or hata
        _aciklama_ver(durum, oncelikli=[kolon], devam=False)
        _kontrol_aciklama_yaz(durum)
        return {"hata": hata or ""}
    hata = aciklama_mod.not_yaz(klasor, kolon, metin)
    d = aciklama_mod.depo(klasor)
    aile = aciklama_mod.aile_anahtari(kolon)
    with aciklama_mod._KILIT:
        an = d.aile_notlari.get(aile) or {}
    if an.get("kolon") == kolon:
        hata = aciklama_mod.aile_notu_yaz(klasor, aile, kolon, metin) or hata
    _aciklama_ver(durum, oncelikli=[kolon], devam=False)
    _kontrol_aciklama_yaz(durum)
    return {"hata": hata or ""}


def aciklama_donem_turu(durum, kolon, deger, tur, aileye=True):
    """KOLONUN DONEM ANLAMI: belirsiz (ya da degistirilen) birimli donem
    parcasinin turu secilir. aileye: ailenin (adi yalniz sayilarla ayrilan
    kolonlar) ayni yerdeki parcasi turu belirsiz olan uyelerine de. Secim
    kolonun notuna da yazilir; dil modeli aciklamayi bu yonle yeniden
    yazar. Bos tur secimi kaldirir."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum), "kolon_sayisi": 0}
    klasor = _aciklama_klasoru(durum)
    d = aciklama_mod.depo(klasor)
    kolon, deger, tur = str(kolon or "").strip(), str(deger or "").strip().upper(), \
        str(tur or "").strip()
    with aciklama_mod._KILIT:
        g = d.girdiler.get(kolon)
        if not g:
            return {"hata": "%s kolonu kartta yok." % kolon, "kolon_sayisi": 0}
        x = next((y for y in g.get("donem_birimli") or [] if y["deger"] == deger), None)
        if not x:
            return {"hata": "%s kolonunun adında %s dönem parçası yok." % (kolon, deger),
                    "kolon_sayisi": 0}
        if tur and tur not in {o["tur"] for o in x["secenekler"]}:
            return {"hata": "Geçersiz dönem anlamı.", "kolon_sayisi": 0}
        hedefler = [(kolon, x)]
        if aileye and g.get("aile"):
            for k2, g2 in d.girdiler.items():
                if k2 == kolon or g2.get("aile") != g.get("aile"):
                    continue
                x2 = next((y for y in g2.get("donem_birimli") or []
                           if y["sira"] == x["sira"] and y["kalip"] == x["kalip"]), None)
                if not x2:
                    continue
                son2, r2 = _son_aciklama(d, g2)
                coz = _donem_turu_coz(g2, son2, (r2 or {}).get("donem_turu"),
                                      d.donem_turleri.get(k2))
                if any(c["deger"] == x2["deger"] and not c["tur"] for c in coz):
                    hedefler.append((k2, x2))
    secimler, notlar = {}, {}
    for k_, x_ in hedefler:
        secimler[k_] = {x_["deger"]: tur}
        sec = next((o for o in x_["secenekler"] if o["tur"] == tur), None)
        if sec:
            notlar[k_] = "Adındaki %s bu kolonda «%s» anlamında%s." % (
                x_["deger"], sec["metin"], (" (%s)" % sec["kapsam"]) if sec.get("kapsam") else "")
    hata = aciklama_mod.donem_turu_yaz(klasor, secimler, notlar)
    if notlar:
        _aciklama_ver(durum, oncelikli=list(notlar), devam=False)
    _kontrol_aciklama_yaz(durum)
    return {"hata": hata or "", "kolon_sayisi": len(hedefler)}


def aciklama_soru_cevapla(durum, kolon, cevap):
    """KOLONUN SORUSUNA CEVAP: cevap soruyla birlikte dil modeline not
    olarak gider, kolon beklemeden yeniden yazilir. Bos cevap kaldirir."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum)}
    klasor = _aciklama_klasoru(durum)
    kolon = str(kolon or "").strip()
    d = aciklama_mod.depo(klasor)
    with aciklama_mod._KILIT:
        r = d.sonuclar.get(kolon) or {}
        soru = r.get("soru") or (d.soru_cevaplari.get(kolon) or {}).get("soru") or ""
    if not soru and str(cevap or "").strip():
        return {"hata": "%s kolonunda cevaplanacak soru yok." % kolon}
    hata = aciklama_mod.soru_cevabi_yaz(klasor, kolon, soru, cevap)
    _aciklama_ver(durum, oncelikli=[kolon], devam=False)
    _kontrol_aciklama_yaz(durum)
    return {"hata": hata or ""}


def aciklama_parca_cevapla(durum, parca, cevap):
    """Toplu soru cevabi: parcanin gectigi butun kolonlar yeniden duzenlenir."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum), "kolon_sayisi": 0}
    klasor = _aciklama_klasoru(durum)
    hata = aciklama_mod.parca_notu_yaz(klasor, parca, cevap)
    girdiler = _aciklama_ver(durum, devam=True)
    p = str(parca or "").strip().upper()
    adet = sum(1 for g in girdiler if p in aciklama_mod.toklar(g["kolon"]))
    _kontrol_aciklama_yaz(durum)
    return {"hata": hata or "", "kolon_sayisi": adet}


def aciklama_aileye_uygula(durum, kolon, uygula=True):
    """Kolonun notu ailesindeki (adi yalniz sayilarla ayrilan) kolonlara
    uygulanir ya da geri alinir."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum), "kolon_sayisi": 0}
    klasor = _aciklama_klasoru(durum)
    kolon = str(kolon or "").strip()
    d = aciklama_mod.depo(klasor)
    with aciklama_mod._KILIT:
        notu = d.notlar.get(kolon, "")
    if uygula and not notu:
        return {"hata": "Önce bu kolon için notunuzu yazın.", "kolon_sayisi": 0}
    with aciklama_mod._KILIT:
        elle = bool(d.elle.get(kolon))
    if elle:
        # Duzenlenen aciklama ailedeki kolonlara sayilari degistirilerek
        # aynen yazilir (dil modeline gitmez).
        adet, atlanan, hata = aciklama_mod.aileye_elle_yaz(klasor, kolon, uygula)
        _aciklama_ver(durum, devam=True)
        _kontrol_aciklama_yaz(durum)
        if atlanan:
            hata = ((hata + " ") if hata else "") + (
                "%s kolonda sayılar eşlenemediği için düzenleme yazılmadı: %s." % (
                    _sayi(len(atlanan)), ", ".join(atlanan[:6]) + (" ve diğerleri" if len(atlanan) > 6 else "")))
        return {"hata": hata or "", "kolon_sayisi": adet}
    aile = aciklama_mod.aile_anahtari(kolon)
    hata = aciklama_mod.aile_notu_yaz(klasor, aile, kolon, notu if uygula else "")
    girdiler = _aciklama_ver(durum, devam=True)
    adet = sum(1 for g in girdiler if g.get("aile") == aile and g["kolon"] != kolon)
    _kontrol_aciklama_yaz(durum)
    return {"hata": hata or "", "kolon_sayisi": adet}


def aciklama_iptal(durum):
    aciklama_mod.iptal(_aciklama_klasoru(durum))
    return {"hata": ""}


def aciklama_devam(durum):
    """Durdurulan isi ve dil modelinin duzenleyemedigi kolonlari yeniden
    baslatir."""
    if not _aciklama_canli(durum):
        return {"hata": _kart_kapali(durum), "kolon_sayisi": 0}
    _aciklama_ver(durum, devam=True, hatalari_yenile=True)
    return {"hata": ""}


def aciklama_plan(durum):
    if _kontrol_atlandi(durum):
        return _kontrol_atla_plani(durum)
    # Onceki onay calisma kopyasina yazildiysa geri alinir: "Orijinal" bu
    # adimdan onceki aciklamadir.
    uyari = aciklama_geri_al(durum) or ""
    # ONCEKI KONTROL: kayittaki depo (sonuclar, notlar, satir onaylari)
    # calismaya gelir; girdisi ayni kalan kolonlar yeniden yazilmaz ve onayi
    # gecerli kalir. Adim onaylanmissa ve butun kolonlar hala onayliysa
    # sorulmadan onaylanir.
    ilk = _onceki_sirasi(durum, "aciklama")
    k = _kontrol_adim_kaydi(durum, "aciklama") if ilk else {}
    if ilk and k.get("tamam") and (k.get("karar") or {}).get("atla"):
        _onceki_oto(durum, "aciklama", {"atla": True})
        return ""
    yuklendi = ilk and _aciklama_onceki_yukle(durum, k)
    girdiler = _aciklama_ver(durum, devam=True)
    if not girdiler:
        durum["_plan_otomatik"] = True
        durum["_secim_alani"] = None
        return "Düzenlenecek açıklama yok; bu adım atlandı."
    if yuklendi:
        klasor = _aciklama_klasoru(durum)
        d = aciklama_mod.depo(klasor)
        is_ = aciklama_mod.is_durumu(klasor)
        with aciklama_mod._KILIT:
            onayli = sum(1 for g in girdiler if _aciklama_onayli(d, g))
        suruyor = is_["calisiyor"] or is_["bekleyen"] or is_["ucusta"]
        if k.get("tamam") and onayli == len(girdiler) and not suruyor:
            _onceki_oto(durum, "aciklama", {})
            return ""
        if k.get("tamam"):
            notu = ("Önceki onaylı karar kendiliğinden uygulanamadı: %s kolonun girdisi "
                    "değişti ya da onayı yok. Önceki onaylar getirildi (%s / %s kolon "
                    "onaylı); kalan kolonları kontrol edip onaylayın."
                    % (_sayi(len(girdiler) - onayli), _sayi(onayli), _sayi(len(girdiler))))
        else:
            notu = ("Önceki kontrolden kalan onaylar getirildi (%s / %s kolon onaylı); "
                    "kaldığınız yerden devam edin." % (_sayi(onayli), _sayi(len(girdiler))))
        _onceki_notu(durum, "aciklama", notu)
    durum["_secim_alani"] = _adim_karti(
        "aciklama", {"aciklama_duzen": _aciklama_karti(durum, len(girdiler), uyari)},
        ACIKLAMA_DUGME, ACIKLAMA_ATLA)
    return ""


def _son_aciklama(d, g):
    """Onayda sozluge yazilacak metin: guncel duzenleme; yoksa kullanicinin
    notu; o da yoksa orijinal (kilit altinda)."""
    r = d.sonuclar.get(g["kolon"])
    if r and r.get("imza") == g["imza"] and r.get("kaynak") != "hata" and r.get("aciklama"):
        return r["aciklama"], r
    notu = d.notlar.get(g["kolon"], "")
    if notu:
        return llm_mod.tarza_uydur(llm_mod.aciklama_temizle(notu),
                                   {"nokta": True, "buyuk_bas": True}), None
    return g.get("orijinal") or "", None


def aciklama_uygula(durum):
    karar = durum.pop("_dogrulama_karari", None)
    onceki = durum.pop("_onceki_uygula", None) == "aciklama"
    if _kontrol_atlandi(durum):
        aciklama_geri_al(durum)
        return KONTROL_ATLANDI
    klasor = _aciklama_klasoru(durum)
    if isinstance(karar, dict) and karar.get("atla"):
        hata = aciklama_geri_al(durum)
        durum["aciklama_onay"] = {"atla": True}
        _kontrol_aciklama_yaz(durum, tamam=True, karar={"atla": True})
        metin = "Açıklamalar değiştirilmeden devam edildi." + (" " + hata if hata else "")
        return _onceki_metni(metin) if onceki else metin
    girdiler = _aciklama_girdileri(durum)
    d = aciklama_mod.depo(klasor)
    is_ = aciklama_mod.is_durumu(klasor)
    if is_["calisiyor"] or (is_["bekleyen"] and not is_["iptal"]):
        raise AdimHatasi(
            "Dil modeli %s kolonu henüz düzenlemedi. Bitmesini bekleyin ya da "
            "«İptal»e basın; iptal edilirse düzenlenmeyen kolonların orijinal "
            "açıklaması kalır." % _sayi(is_["bekleyen"] + is_["ucusta"]))
    with aciklama_mod._KILIT:
        onaysiz = [g["kolon"] for g in girdiler if not _aciklama_onayli(d, g)]
    if onaysiz:
        raise AdimHatasi("%s kolon onaylanmadı (%s). Her kolonun kartını ve açıklamasını "
                         "kontrol edip onaylayın." % (_sayi(len(onaysiz)), ", ".join(onaysiz[:10])
                                                      + (" ve diğerleri" if len(onaysiz) > 10 else "")))
    onay, yazilacak, sayi = {}, {}, Counter()
    with aciklama_mod._KILIT:
        for g in girdiler:
            son, r = _son_aciklama(d, g)
            kolon = g["kolon"]
            dturler = _donem_turu_coz(g, son, (r or {}).get("donem_turu"),
                                      d.donem_turleri.get(kolon)) if g.get("donem_birimli") else []
            if any(not x["tur"] for x in dturler):
                sayi["donem_belirsiz"] += 1
            onay[kolon] = {"orijinal": g.get("orijinal") or "", "son": son,
                           "not": d.notlar.get(kolon, ""),
                           "kart": _kart_donem_turlu(g.get("kart") or {}, dturler),
                           "donem_turleri": [{"deger": x["deger"], "kalip": x["kalip"],
                                              "tur": x["tur"], "kaynak": x["kaynak"]}
                                             for x in dturler],
                           "ek": (r or {}).get("ek") or "",
                           "aile": g.get("aile") or "",
                           "karar": (r or {}).get("karar") or "",
                           "ad_notu": (r or {}).get("ad_notu") or "",
                           "dagilim_notu": (r or {}).get("dagilim_notu") or "",
                           "ad_eksik": [dict(o) for o in (r or {}).get("ad_eksik") or []],
                           "soru": (r or {}).get("soru") or ""}
            if r is None:
                sayi["duzenlenmedi"] += 1
            if r is not None and r.get("soru"):
                sayi["soru"] += 1
            if aciklama_mod._norm(son) != aciklama_mod._norm(g.get("orijinal")):
                yazilacak[kolon] = son
                sayi["degisen"] += 1
    hata = sozluk_calisma.tanim_toplu_yaz(durum, yazilacak, sozluk_calisma.KAYNAK_ACIKLAMA_DUZEN)
    if hata:
        raise AdimHatasi("Açıklamalar sözlüğün çalışma kopyasına yazılamadı: %s" % hata)
    with aciklama_mod._KILIT:
        d.onay = onay
        d.yazilan = {k: [onay[k]["orijinal"], v] for k, v in yazilacak.items()}
    kayit_hata = aciklama_mod.kaydet(d, zorla=True)
    durum["aciklama_onay"] = {"tarih": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                              "kullanici": str(durum.get("_kullanici_ad") or ""),
                              "toplam": len(girdiler), "degisen": sayi["degisen"],
                              "soru": sayi["soru"], "duzenlenmedi": sayi["duzenlenmedi"]}
    metin = ("%s kolonun açıklaması düzeltildi, %s kolon aynen kaldı."
             % (_sayi(sayi["degisen"]), _sayi(len(girdiler) - sayi["degisen"])))
    if sayi["soru"]:
        metin += (" %s kolonda cevapsız soru vardı; o kolonlarda açıklama yalnız kesin "
                  "bilgiyle yazıldı." % _sayi(sayi["soru"]))
    if sayi["duzenlenmedi"]:
        metin += (" %s kolonu dil modeli düzenlemedi; notunuz varsa o, yoksa orijinal "
                  "açıklama kaldı." % _sayi(sayi["duzenlenmedi"]))
    if sayi["donem_belirsiz"]:
        metin += (" %s kolonda dönemin anlamı (son, önce, sonra, süre) belirlenmedi; bu "
                  "kolonların adında dönem kısmı değişmez." % _sayi(sayi["donem_belirsiz"]))
    _kontrol_aciklama_yaz(durum, tamam=True, karar={})
    (durum.get("_onceki_notlari") or {}).pop("aciklama", None)
    metin = metin + (" " + kayit_hata if kayit_hata else "")
    return _onceki_metni(metin) if onceki else metin


def aciklama_geri_al(durum):
    """Onaylanan duzeltmeler calisma kopyasindan geri alinir (yalniz o
    zamandan beri degismemis olanlar). Doner: hata metni ya da None."""
    durum.pop("aciklama_onay", None)
    try:
        d = aciklama_mod.depo(_aciklama_klasoru(durum))
    except Exception:
        return None
    with aciklama_mod._KILIT:
        yazilan = dict(d.yazilan)
        onay_var = bool(d.onay)
    if not yazilan:
        if onay_var:
            with aciklama_mod._KILIT:
                d.onay = {}
            aciklama_mod.kaydet(d, zorla=True)
        return None
    try:
        mevcut = sozluk_calisma.tanimlar_tam(durum)
    except Exception:
        mevcut = {}
    geri = {k: v[0] for k, v in yazilan.items()
            if isinstance(v, list) and len(v) == 2
            and aciklama_mod._norm(mevcut.get(k, "")) == aciklama_mod._norm(v[1])}
    hata = sozluk_calisma.tanim_toplu_yaz(durum, geri, sozluk_calisma.KAYNAK_ACIKLAMA_GERI)
    if hata:
        return "Açıklama düzeltmeleri geri alınamadı: %s" % hata
    with aciklama_mod._KILIT:
        d.yazilan = {}
        d.onay = {}
    aciklama_mod.kaydet(d, zorla=True)
    return None


def aciklama_onayi(durum):
    """Onaylanan aciklama duzenlemesi: {kolon: {"orijinal", "son", "kart",
    ...}}; onay yoksa {}."""
    try:
        d = aciklama_mod.depo(_aciklama_klasoru(durum))
    except Exception:
        return {}
    with aciklama_mod._KILIT:
        return dict(d.onay)


# ---------------------------------------------------------------------------
# ADIM KARTLARI
# ---------------------------------------------------------------------------
def _adim_karti(adim, alanlar, dugme, atla):
    kart = {"tip": "dogrulama", "baslik": "", "rozet": "", "ozet": [],
            "kapsam": None, "tanimsiz": None, "kontrol": None,
            "adim": adim, "atla": atla, "buton_kalip": dict(dugme),
            "oneri_is": "", "oneri_toplam": 0}
    kart.update(alanlar)
    return kart


ACIKLAMA_EXCEL_KOLONLARI = (["Kolon", "Yeni Ad", "Orijinal Açıklama", "Düzeltilmiş Açıklama",
                             "Karar", "Ek Bilgi", "Soru", "Ad Notu", "Dağılım Notu",
                             "Sizin Notunuz"] + [e for _a, e in KART_ADLARI])


def aciklama_excel(durum):
    """ONERILEN SOZLUK .xlsx (bayt): her kolonun orijinal ve duzeltilmis
    aciklamasi, karar, ek bilgi, notlar, kolon karti ve (varsa) yeni adi. Onay varsa
    onaylanan hal, yoksa kartin guncel hali. Ayni dosya calismanin
    klasorune de yazilir: PROJE_HAFIZASI/<calisma>/ONERILEN_SOZLUK.xlsx.
    Girdi veri setine ve sozluge yazilmaz. Doner: (bayt, yol ya da None)."""
    d = aciklama_mod.depo(_aciklama_klasoru(durum))
    yeni_ad = dict(durum.get("kolon_yeni_ad") or {})
    satirlar = []
    with aciklama_mod._KILIT:
        if d.onay:
            kaynak = [(k, o.get("orijinal") or "", o.get("son") or "", o)
                      for k, o in d.onay.items()]
        else:
            kaynak = []
            for g in d.girdiler.values():
                r = aciklama_mod.guncel_sonuc(d, g["kolon"]) or {}
                kaynak.append((g["kolon"], g.get("orijinal") or "", r.get("aciklama") or "",
                               dict(r, **{"not": d.notlar.get(g["kolon"], ""),
                                          "kart": g.get("kart") or {}})))
    for kolon, orijinal, son, o in kaynak:
        kart = o.get("kart") or {}
        satirlar.append([kolon, yeni_ad.get(kolon, ""), orijinal, son, o.get("karar") or "",
                         o.get("ek") or "", o.get("soru") or "", o.get("ad_notu") or "",
                         o.get("dagilim_notu") or "", o.get("not") or ""]
                        + [kart.get(a) or "" for a, _e in KART_ADLARI])
    veri = xlsx_yaz.tablo_xlsx(ACIKLAMA_EXCEL_KOLONLARI, satirlar, sayfa_adi="Önerilen Sözlük")
    yol = "/%s/ONERILEN_SOZLUK.xlsx" % amp_klasor_adi(durum)
    try:
        from fe_agent.akis_durum import _folder as _klasor
        _klasor().upload_stream(yol, veri)
    except Exception:
        yol = None
    return veri, yol


def acik_kart_tazele(durum):
    """Kayitli oturum geri yuklenirken acik kartin 01.2.4 bolumleri (Donem
    Bilgisi, Ad Parcalari, Kolon Kartlari, Kolon Adlari) guncel koddan
    YENIDEN kurulur (beklemez)."""
    secim = durum.get("_secim_alani")
    if not (isinstance(secim, dict)
            and (secim.get("kisaltma") is not None or secim.get("kolon_ad") is not None
                 or secim.get("birlesik") is not None or secim.get("donem") is not None
                 or secim.get("aciklama_duzen") is not None or secim.get("parca") is not None)):
        return False
    try:
        if secim.get("donem") is not None:
            secim["donem"] = _donem_alani(durum)
        if secim.get("parca") is not None:
            secim["parca"] = _parca_alani(durum)
        if secim.get("aciklama_duzen") is not None:
            eski_ = secim["aciklama_duzen"] if isinstance(secim["aciklama_duzen"], dict) else {}
            secim["aciklama_duzen"] = _aciklama_karti(durum, eski_.get("toplam") or 0,
                                                      eski_.get("uyari") or "")
        # Kaldirilan Kisaltma Sozlugu'nun bolumu (eski kayit).
        secim.pop("kisaltma", None)
        if secim.get("kolon_ad") is not None:
            secim["kolon_ad"] = _kolon_ad_alani(durum)
        secim.pop("birlesik", None)
        return True
    except Exception:
        return False


def _sozluk_tanimlari(sz):
    """Sozluk tablosu -> {kolon: aciklama} (bos aciklamalar atlanir)."""
    cikti = {}
    if sz is None or not len(sz.columns):
        return cikti
    # Sag paneldeki Sozluk Tanimi ile AYNI kolon bulucular.  Sozluk_calisma.degisken_kolonu_bul bilinen ad
    # yoksa ilk kolona duser - sozluk tablosunun ilk kolonu degisken adi.
    ad_kol = sozluk_calisma.degisken_kolonu_bul(sz)
    ack_kol = sozluk_calisma.tanim_kolonu_bul(sz)
    if ad_kol is None or ack_kol is None:
        return cikti
    for ad, ack in zip(sz[ad_kol].astype(str), sz[ack_kol]):
        ack = "" if ack is None or (isinstance(ack, float) and ack != ack) else str(ack).strip()
        if ack:
            cikti[ad.strip()] = ack
    return cikti


def _onceki_duzeltmeler(durum):
    """Onceki tanim kontrolu kararlari - YALNIZ ayni veri seti ve sozluk
    icin. Baska bir sozluk baglandiysa eski kararlar o sozluge ait
    degildir ve yok sayilir."""
    if durum.get("_tanim_duzeltmeleri_kaynak") != [durum.get("veri_seti"),
                                                   sozluk_kimligi(durum)]:
        return {}
    return dict(durum.get("_tanim_duzeltmeleri") or {})


def _kontrol_kolonlari(durum, prof):
    """Tanim kontrolune girecek kolonlar: veri setinde olup sozlugun
    CALISMA KOPYASINDA tanimi bulunanlar. Doner: (adlar, {ad: tanim},
    hata). Bir onceki adimda (sozluk_tanim) eklenen tanimlar GIRMEZ:
    onlari kullanici az once kendisi onayladi.

    Daha once karari verilmis (uygulanmis ya da reddedilmis) kolonlar
    yeniden denetlenmez; geri donuste o kararlar kartta aynen gelir."""
    try:
        sz = sozluk_oku(durum)
        tanimlar = _sozluk_tanimlari(sz)
    except Exception as e:
        return [], {}, ("Sözlük okunamadığı için tanımlar kontrol edilemedi "
                        "(%s)." % str(e)[:140])
    if not tanimlar:
        # SESSIZ "bulunmadi" DEGIL: sozlukte satir var ama tanim
        # okunamadiysa nedeni kartta yazar.
        kolonlar = ", ".join(str(c) for c in list(getattr(sz, "columns", []))[:10])
        if sz is not None and len(sz):
            return [], {}, (
                "Sözlükte %s satır var ama tanım metni okunamadı. Açıklama "
                "kolonu ACIKLAMA, TANIM ya da DESCRIPTION adlı olmalı; "
                "sözlüğün kolonları: %s." % (_sayi(len(sz)), kolonlar or "-"))
        return [], {}, ""
    normal = {sozluk_calisma._normalize_ad(a): t for a, t in tanimlar.items()}
    tanimsiz = set(_tanim_listesi(durum))
    karar = _onceki_duzeltmeler(durum)
    adlar, harita = [], {}
    veri_adlari = [str(k.get("ad")) for k in ((prof or {}).get("kolonlar") or [])
                   if isinstance(k, dict)]
    if not veri_adlari:
        veri_adlari = [str(o.get("ad")) for o in ((durum.get("profil") or {})
                                                  .get("kolon_ozet") or [])
                       if isinstance(o, dict)]
    eslesen = 0
    for ad in veri_adlari:
        t = tanimlar.get(ad) or normal.get(sozluk_calisma._normalize_ad(ad))
        if t:
            eslesen += 1
        if ad in tanimsiz or ad in karar:
            continue
        if t:
            adlar.append(ad)
            harita[ad] = t
    # Ad eslesmesi HIC yoksa sozluk okuma sorunu; eslesip hepsi bir onceki
    # adimda eklenmisse (sozluksuz calisma) kontrol edilecek bir sey yok.
    if not eslesen and not karar:
        return [], {}, (
            "Sözlükte %s tanım okundu ama hiçbiri veri setinin kolon adlarıyla "
            "eşleşmedi (veri seti: %s kolon). Örnek sözlük adları: %s."
            % (_sayi(len(tanimlar)), _sayi(len(veri_adlari)),
               ", ".join(list(tanimlar)[:5])))
    return adlar, harita, ""


def _tanimsiz_oneriler(durum, kolonlar, profil, prof=None):
    """Tanimsiz kolonlar icin dil modelinden ACIKLAMA onerisi.

    Doner: {kolon: {"aciklama": ...}}. Oneri alinamayan
    kolon sozlukte HIC GECMEZ; cagiran taraf orayi bos gosterir.

    KATEGORI ISTENMIYOR.
    Modelden yalnizca aciklama isteniyor; donen govdedeki kategori alani
    (llm.py'nin kendi semasi) OKUNMUYOR ve hicbir yere yazilmiyor.

    KAPSAM — SOZLUKTE TANIMI OLAN KOLON BURAYA HIC GIRMEZ. Cagiran taraf
    yalnizca tanimsiz kolonlari verir; tanimli kolonun adi da, profili de
    modele gitmez ve aciklamasi degismez. Bu hem maliyet hem guven
    meselesidir: mevcut sozluk kurumun ONAYLADIGI halidir, dil modelinin
    yeniden yazacagi bir metin degil. 1.000 kolonluk bir tabloda tanimli
    kolonlari da gondermek hem parayi hem de onaylanmis tanimlari harcar.

    MODELE NE GIDIYOR — yalniz TURETILMIS ozet: kolon adi, veri tipi,
    null orani, tekil deger sayisi; sayisaldan min/maks/ceyrekler,
    kategorikten en sik etiketler ve oranlari, tarihten min/maks. HAM
    SATIR YA DA TEK TEK DEGER GONDERILMEZ.

    GRUPLAMA — kolonlar ONERI_GRUP'erli bolunur, her grup TEK cagridir.
    Gruplar arasinda baglam TASINMAZ: her cagri kendi kolonlariyla
    baslar, model bir oncekinin izini surmez.

    HATA — grup bazinda yutulur. Bir grup patlarsa yalnizca o grubun
    kolonlari onerisiz kalir (oneri_kaynak "yok"); diger gruplarin
    onerileri gelir ve adim hicbir durumda durmaz. Oneri bir kolaylik,
    bir kapi degil: kullanici aciklamayi kendi yazar ya da kolonu haric
    tutar.

    ONBELLEK — kullanici geri donup adimi tazeledigi zaman ayni kolonlar icin
    modeli ikinci kez beklemek anlamsiz."""
    kolonlar = [str(k) for k in (kolonlar or [])]
    if not kolonlar:
        return {}

    onbellek = durum.get("_tanimsiz_oneri")
    if isinstance(onbellek, dict) \
            and durum.get("_tanimsiz_oneri_kolonlar") == kolonlar:
        return onbellek

    profiller = _oneri_profilleri(prof if prof is not None else _profil(durum),
                                  kolonlar, profil)
    baglam = _aciklama_baglami(durum)

    ham = {}
    grup_sayisi = 0
    dusen_grup = 0
    son_hata = ""
    for bas in range(0, len(profiller), ONERI_GRUP):
        grup = profiller[bas:bas + ONERI_GRUP]
        grup_sayisi += 1
        try:
            # Cagri yalnizca bu grubun profilleriyle kuruluyor, onceki
            # grubun kolonlari gonderilmiyor; baglam tasinmiyor.
            sonuc, _hata = llm_mod.aciklama_orkestra(grup, baglam)
        except Exception as e:
            # Bu grup onerisiz kalir, digerleri gelir. Sayaci kart ustunde yaziyoruz.
            dusen_grup += 1
            son_hata = "%s: %s" % (type(e).__name__, str(e)[:120])
            continue
        if isinstance(sonuc, dict):
            ham.update(sonuc)

    oneriler = {}
    for ad in kolonlar:
        kayit = ham.get(ad)
        if not isinstance(kayit, dict):
            continue
        aciklama = str(kayit.get("aciklama") or "").strip()
        if not aciklama:
            continue
        # YALNIZ ACIKLAMA: modelin donebilecegi kategori alani bilerek
        # okunmuyor (bkz. fonksiyon acikmasi).
        oneriler[ad] = {"aciklama": aciklama}

    durum["_tanimsiz_oneri"] = oneriler
    durum["_tanimsiz_oneri_kolonlar"] = kolonlar
    durum["_tanimsiz_oneri_hata"] = (
        "" if not dusen_grup else
        "%s gruptan %s tanesi için öneri alınamadı (%s). O kolonların "
        "açıklamasını kendiniz yazabilir ya da tanımsız bırakabilirsiniz."
        % (_sayi(grup_sayisi), _sayi(dusen_grup), son_hata))
    return oneriler


# ---------------------------------------------------------------------------
# ONERI ISI  —  oneriler ARKA PLANDA, grup grup uretilir
# ---------------------------------------------------------------------------
# NEDEN ARKA PLAN: 1.000 tanimsiz kolon ONERI_GRUP'erli bolununce 40
# ayri dil modeli cagrisi eder; hepsini tek istekte beklemek kullaniciyi
# dakikalarca bos ekranda tutar ve istek zaman asimina ugrar. Kart
# HEMEN aciliyor, satirlar oneriler geldikce doluyor.
#
# ACIKLAMA ALANLARI ONERILER BITENE KADAR KILITLI:
# yaridaki bir listede yazmaya baslayip ustune oneri dusmesi, kullanicinin
# yazdigini kaybetmesi demek olurdu.
#
# DURUM NESNESINE DOKUNULMAZ. Isci yalnizca bu kayda yazar; `durum` istek
# is parcaciginda okunup yaziliyor, ikisi ayni anda ellenirse kayip yazma
# olur. Sonuc, kullanici karti onayladiginda durum'a tasinir.
_ONERI_ISLER = {}
_ONERI_KILIT = threading.Lock()
ONERI_IS_SINIRI = 8          # ayni anda saklanan en fazla is sayisi


# ---------------------------------------------------------------------------
# 01.2.3 AILE DUZENI: adi yalniz sayilarla ayrilan kolonlar bir ailedir
# (TXN_GLN_3D_CNT, TXN_GLN_7D_CNT ...). Dil modeli aileden yalniz temsilcinin
# tanimini yazar; kardeslere sayilar degistirilerek aktarilir. Aktarim
# guvenli degilse kolon dil modeline kendi basina sorulur.
# ---------------------------------------------------------------------------
def tanim_aileleri(adlar, haric=()):
    """{aile anahtari: [kolonlar]}: en az iki kolonlu aileler, adlar
    sirasiyla. haric (rol kolonlari) aileye girmez."""
    haric = set(haric or ())
    gruplar = {}
    for a in adlar or ():
        if a in haric:
            continue
        k = aciklama_mod.aile_anahtari(a)
        if "#" in k:
            gruplar.setdefault(k, []).append(a)
    return {k: v for k, v in gruplar.items() if len(v) >= 2}


def aile_sirasi(adlar, haric=()):
    """Kolonlar aile aile: her aile ilk kolonunun yerinde, kardesleri
    hemen altinda (tablo ve paketler bu sirayla)."""
    aileler = tanim_aileleri(adlar, haric)
    uye = {a: k for k, v in aileler.items() for a in v}
    sira, gorulen = [], set()
    for a in adlar or ():
        if a in gorulen:
            continue
        k = uye.get(a)
        grup = aileler[k] if k else [a]
        for x in grup:
            if x not in gorulen:
                gorulen.add(x)
                sira.append(x)
    return sira


def tanim_aile_aktar(kaynak, tanim, hedef, donem_parcalari=None):
    """Kaynak kolonun tanimini hedef kardese sayilari degistirerek aktarir.
    Doner: (yeni tanim, "") ya da (None, neden). Guvenlik kurallari:
      1) adlar yalniz sayilarla ayrilmali ve sayi eslemesi tek anlamli olmali;
      2) tanimdaki her sayi kaynagin adinda gecmeli (3D_X2 icin "6 gün" gibi
         turetilmis sayi varsa aktarilmaz);
      3) degisen her sayi tanimda adda gectigi kadar gecmeli (sayi tanimda
         yoksa ya da "00:00" gibi tekrar ediyorsa aktarilmaz);
      4) donem parcalarinin onayli anlami da ayni sayi degisimiyle hedefinkine
         donmeli (H00_06 "gece", H06_12 "sabah" gibi degere ozel anlamda
         aktarilmaz)."""
    t = str(tanim or "").strip()
    if not t:
        return None, "kaynak tanım boş"
    harita = aciklama_mod.sayi_haritasi(kaynak, hedef)
    if not harita:
        return None, "adlar yalnız sayılarla ayrılmıyor"
    from collections import Counter
    ad_s = Counter(aciklama_mod._SAYI.findall(" ".join(aciklama_mod.toklar(kaynak))))
    t_s = Counter(aciklama_mod._SAYI.findall(t))
    disarida = [x for x in t_s if x not in ad_s]
    if disarida:
        return None, "tanımda adda geçmeyen sayı var (%s)" % ", ".join(sorted(disarida))
    for k in harita:
        if t_s.get(k, 0) != ad_s.get(k, 0):
            return None, "%s sayısı tanımda adda geçtiği kadar geçmiyor" % k
    dp = donem_parcalari or {}
    km = " | ".join(m for _d, m in (dp.get(kaynak) or ()))
    hm = " | ".join(m for _d, m in (dp.get(hedef) or ()))
    if (km or hm) and aciklama_mod.sayilari_degistir(km, harita) != hm:
        return None, "dönem anlamı değere özel"
    return aciklama_mod.sayilari_degistir(t, harita), ""


def _donem_birlesik(baglam):
    """Aile aktarimi denetimi icin kesin ve dikkat donem parcalari birlikte
    ({kolon: [(deger, metin)]})."""
    cikti = {}
    for a in ("donem_parcalari", "donem_dikkat"):
        for k, v in ((baglam or {}).get(a) or {}).items():
            cikti.setdefault(k, []).extend(v)
    return cikti


def tanim_aile_uygula(durum, kolon, aciklama, hedefler):
    """01.2.3 "Aileye Uygula": kullanicinin bir kolona yazdigi aciklama ayni
    ailedeki kolonlara sayilari degistirilerek. Doner: {"tamam", "metinler":
    {kolon: aciklama}, "atlanan": {kolon: neden}}. Kardes olmayan hedef
    atlanir; kayit degismez (karar kartin onayiyla gider)."""
    kolon = str(kolon or "")
    metin = str(aciklama or "").strip()
    if not kolon or not metin:
        return {"tamam": False, "hata": "Açıklama boş.", "metinler": {}, "atlanan": {}}
    anahtar = aciklama_mod.aile_anahtari(kolon)
    hedefler = [str(h) for h in (hedefler or []) if str(h) and str(h) != kolon]
    try:
        _kes, _k, _dik = kolon_donem_parcalari(durum, [kolon] + hedefler)
        donem_p = _donem_birlesik({"donem_parcalari": _kes, "donem_dikkat": _dik})
    except Exception:
        donem_p = {}
    metinler, atlanan = {}, {}
    for h in hedefler:
        if aciklama_mod.aile_anahtari(h) != anahtar:
            atlanan[h] = "aynı aileden değil"
            continue
        yeni, neden = tanim_aile_aktar(kolon, metin, h, donem_p)
        if yeni:
            metinler[h] = yeni
        else:
            atlanan[h] = neden
    return {"tamam": True, "metinler": metinler, "atlanan": atlanan}


def _oneri_isi_kirp():
    """Kayit sinirsiz buyumesin: en eski isler dusurulur."""
    if len(_ONERI_ISLER) <= ONERI_IS_SINIRI:
        return
    sirali = sorted(_ONERI_ISLER.items(), key=lambda p: p[1].get("baslangic", 0))
    for anahtar, _ in sirali[:len(_ONERI_ISLER) - ONERI_IS_SINIRI]:
        _ONERI_ISLER.pop(anahtar, None)


def _iptal_mi(is_id):
    with _ONERI_KILIT:
        kayit = _ONERI_ISLER.get(is_id)
        return kayit is None or bool(kayit.get("iptal"))


def _oneri_isi_calis(is_id, profiller, baglam=None, kontrol=None, aileler=None,
                     uye_profilleri=None):
    """Isci, IKI ASAMA:
      1) tanimsiz kolonlara aciklama onerisi (kart bu asama bitene kadar
         kilitli)
      2) tanimli kolonlarin tanim kontrolu (tanim_kontrol adimi; satirlar
         geldikce eklenir)
    Her iki asama da llm.Orkestra ile birden fazla model kullanir; model
    sagligi is boyunca tek orkestrada tutulur. Her gruptan sonra kayit
    tazelenir."""
    ork = llm_mod.Orkestra()
    dusen_grup = 0
    grup_sayisi = 0
    son_hata = ""
    # AILE: {temsilci: [kardesler]}; temsilcinin tanimi gelince kardeslere
    # aktarilir. Aktarilamayan kardes sonra kendi basina sorulur; temsilci
    # tanimsiz kalirsa siradaki kardes yeni temsilci olur.
    aileler = {k: list(v) for k, v in (aileler or {}).items() if v}
    uye_profilleri = dict(uye_profilleri or {})
    donem_p = _donem_birlesik(baglam)
    toplam = len(profiller) + sum(len(v) for v in aileler.values())
    sira = list(profiller)
    biten = 0
    while sira:
        if _iptal_mi(is_id):
            return
        grup, sira = sira[:ONERI_GRUP], sira[ONERI_GRUP:]
        bas = biten
        grup_sayisi += 1
        yeni = {}
        try:
            # Grup TEK orkestra turu: yazarlar paralel, gerekirse hakem.
            # Gruplar arasinda baglam tasinmaz.
            sonuc, hata = llm_mod.aciklama_orkestra(grup, baglam, ork)
            if hata and not sonuc:
                dusen_grup += 1
                son_hata = hata
            for ad, kayit_s in (sonuc or {}).items():
                if not isinstance(kayit_s, dict):
                    continue
                aciklama = str(kayit_s.get("aciklama") or "").strip()
                if aciklama:
                    # YALNIZ ACIKLAMA (+ hangi modellerden geldigi):
                    # kategori alani bilerek okunmuyor.
                    yeni[str(ad)] = {"aciklama": aciklama,
                                     "modeller": kayit_s.get("modeller") or "",
                                     "kaynak_bilgi": kayit_s.get("kaynak_bilgi") or "",
                                     "uyari": kayit_s.get("uyari") or ""}
        except Exception as e:
            # Bu grup onerisiz kalir, digerleri gelir. AMA SESSIZ DEGIL:
            # sayac ve son hata kart ustunde yaziliyor.
            dusen_grup += 1
            son_hata = "%s: %s" % (type(e).__name__, str(e)[:120])
        # Temsilcilerin tanimi kardeslere.
        aktarilan = {}
        for pr in grup:
            kardes = aileler.pop(pr["ad"], None)
            if not kardes:
                continue
            kayit_t = yeni.get(pr["ad"]) or {}
            if not kayit_t.get("aciklama"):
                # Temsilci tanimsiz kaldi: siradaki kardes temsilci olur.
                if kardes[0] in uye_profilleri:
                    aileler[kardes[0]] = kardes[1:]
                    sira.append(uye_profilleri[kardes[0]])
                continue
            for u in kardes:
                metin, _neden = tanim_aile_aktar(pr["ad"], kayit_t["aciklama"], u, donem_p)
                if metin:
                    aktarilan[u] = {"aciklama": metin, "modeller": kayit_t.get("modeller") or "",
                                    "kaynak": "aile", "aile_kaynagi": pr["ad"]}
                elif u in uye_profilleri:
                    sira.append(uye_profilleri[u])
        yeni.update(aktarilan)
        biten = bas + len(grup) + len(aktarilan)
        with _ONERI_KILIT:
            kayit = _ONERI_ISLER.get(is_id)
            if kayit is None or kayit.get("iptal"):
                return
            kayit["oneriler"].update(yeni)
            kayit["biten"] = min(biten, toplam)
            kayit["model_notu"] = ork.notu()

    kontrol = kontrol or []
    with _ONERI_KILIT:
        kayit = _ONERI_ISLER.get(is_id)
        if kayit is None:
            return
        kayit["durum"] = "bitti"
        kayit["biten"] = toplam
        kayit["hata"] = (
            "" if not dusen_grup else
            "%s gruptan %s tanesi için öneri alınamadı (%s). O kolonların "
            "açıklamasını kendiniz yazabilir ya da tanımsız bırakabilirsiniz."
            % (_sayi(grup_sayisi), _sayi(dusen_grup), son_hata))
        if kontrol:
            kayit["kontrol_durum"] = "calisiyor"

    # ---- 2) TANIM KONTROLU ---- (KONTROL_PARALEL grup ayni anda)
    gruplar = [kontrol[b:b + KONTROL_GRUP]
               for b in range(0, len(kontrol), KONTROL_GRUP)]
    if not gruplar:
        return
    sayac = {"dusen": 0, "son": "", "biten": 0}

    def _grup(grup):
        if _iptal_mi(is_id):
            return grup, {}, None
        try:
            return (grup,) + tuple(llm_mod.tanim_kontrol_orkestra(grup, baglam, ork))
        except Exception as e:
            return grup, {}, "%s: %s" % (type(e).__name__, str(e)[:120])

    with futures.ThreadPoolExecutor(max_workers=KONTROL_PARALEL) as havuz:
        for f in futures.as_completed([havuz.submit(_grup, g) for g in gruplar]):
            grup, yeni, hata = f.result()
            if hata:
                sayac["dusen"] += 1
                sayac["son"] = hata
            sayac["biten"] += len(grup)
            with _ONERI_KILIT:
                kayit = _ONERI_ISLER.get(is_id)
                if kayit is None:
                    return
                kayit["duzeltmeler"].update(yeni or {})
                kayit["kontrol_biten"] = min(sayac["biten"], len(kontrol))
                kayit["model_notu"] = ork.notu()
    if _iptal_mi(is_id):
        return
    with _ONERI_KILIT:
        kayit = _ONERI_ISLER.get(is_id)
        if kayit is None:
            return
        kayit["kontrol_durum"] = "bitti"
        kayit["kontrol_biten"] = len(kontrol)
        kayit["kontrol_hata"] = (
            "" if not sayac["dusen"] else
            "%s gruptan %s tanesi kontrol edilemedi (%s); o tanımlar olduğu "
            "gibi kalır." % (_sayi(len(gruplar)), _sayi(sayac["dusen"]), sayac["son"]))


def oneri_isi_baslat(kolonlar, profiller, baglam=None, kontrol=None, hazir=None,
                     hazir_duzeltme=None, aileler=None, uye_profilleri=None):
    """Arka plan onerisini (ve varsa tanim kontrolunu) baslatir.
    kontrol: tanimli kolonlarin profilleri + "mevcut" tanim.
    Doner: is kimligi."""
    is_id = uuid.uuid4().hex[:12]
    kontrol = list(kontrol or [])
    with _ONERI_KILIT:
        _ONERI_ISLER[is_id] = {
            "durum": "calisiyor" if profiller else "bitti",
            "oneriler": dict(hazir or {}),
            "toplam": len(profiller) + sum(len(v) for v in (aileler or {}).values()),
            "biten": 0,
            "hata": "", "kolonlar": list(kolonlar),
            "kontrol_durum": ("bekliyor" if profiller else "calisiyor")
                             if kontrol else "yok",
            "kontrol_toplam": len(kontrol), "kontrol_biten": 0,
            "duzeltmeler": dict(hazir_duzeltme or {}), "kontrol_hata": "",
            "model_notu": "",
            "baslangic": datetime.datetime.now().timestamp(),
        }
        _oneri_isi_kirp()
    if not profiller and not kontrol:
        return is_id
    isci = threading.Thread(
        target=_oneri_isi_calis, args=(is_id, profiller, baglam, kontrol, aileler,
                                       uye_profilleri),
        daemon=True)
    isci.start()
    return is_id


def oneri_isi_durumu(is_id):
    """Ilerleme + o ana kadarki oneriler ve duzeltmeler. Is yoksa None."""
    with _ONERI_KILIT:
        kayit = _ONERI_ISLER.get(str(is_id or ""))
        if kayit is None:
            return None
        return {"durum": kayit["durum"], "toplam": kayit["toplam"],
                "biten": kayit["biten"], "hata": kayit["hata"],
                "oneriler": dict(kayit["oneriler"]),
                "kontrol_durum": kayit.get("kontrol_durum") or "yok",
                "kontrol_toplam": kayit.get("kontrol_toplam") or 0,
                "kontrol_biten": kayit.get("kontrol_biten") or 0,
                "kontrol_hata": kayit.get("kontrol_hata") or "",
                "duzeltmeler": dict(kayit.get("duzeltmeler") or {}),
                "model_notu": kayit.get("model_notu") or "",
                "iptal": bool(kayit.get("iptal")),
                "gecen": int(max(0, datetime.datetime.now().timestamp()
                                 - (kayit.get("baslangic") or 0)))}


def oneri_isi_iptal(is_id, kullanici=False):
    """Isi durdurur: isci bir sonraki grupta durur. kullanici=True (kartta
    Iptal): is HEMEN bitmis sayilir, kart kilidi acilir; dil modelinde
    suren cagrinin cevabi kullanilmaz."""
    with _ONERI_KILIT:
        kayit = _ONERI_ISLER.get(str(is_id or ""))
        if kayit is not None:
            kayit["iptal"] = True
            if kullanici and kayit["durum"] == "calisiyor":
                kayit["durum"] = "bitti"
                kayit["hata"] = ("Öneriler durduruldu; gelmeyen açıklamaları kendiniz "
                                 "yazabilir ya da kolonları tanımsız bırakabilirsiniz.")


def _oneri_sonucunu_tasi(durum):
    """Isin urettigi onerileri durum'a tasir (onay aninda cagrilir).

    Denetim izi icin: hangi aciklama modelden geldi, kullanici neyi
    degistirdi. sozluk_calisma.satir_ekle bunu `oneri` alanina yaziyor."""
    kayit = oneri_isi_durumu(durum.get("_oneri_is"))
    if kayit is None:
        return
    durum["_tanimsiz_oneri"] = kayit["oneriler"]
    durum["_tanimsiz_oneri_kolonlar"] = list(durum.get("_oneri_kolonlar") or [])
    durum["_tanimsiz_oneri_hata"] = kayit["hata"]
    # Dil modeli onerileri onbellege (ayni veri setinde tekrar cagrilmasin).
    tanim_hafiza.oneri_ekle(
        {k: v for k, v in (kayit["oneriler"] or {}).items()
         if isinstance(v, dict) and v.get("kaynak") not in ("hafiza", "aile")},
        durum.get("veri_seti") or "", amp_klasor_adi(durum),
        imzalar=durum.get("_oneri_imza") or {})


def _kontrol_alani(durum, kontrol_sayisi):
    """Kartin TANIM KONTROLU bolumu. Satirlar canli akista yoklamayla
    gelir; burada yalnizca ONCEKI KARARLAR (geri donus) satir olarak
    doner. Kontrol edilecek de, onceki karar da yoksa None."""
    onceki = _onceki_duzeltmeler(durum)
    satirlar = []
    for ad, k in onceki.items():
        if not isinstance(k, dict):
            continue
        satirlar.append({"kolon": ad, "mevcut": k.get("mevcut") or "",
                         "oneri": k.get("oneri") or "",
                         "aciklama": k.get("aciklama") or k.get("oneri") or "",
                         "gerekce": k.get("gerekce") or "",
                         "islem": "uygula" if k.get("islem") == "uygula" else "red"})
    if not kontrol_sayisi and not satirlar:
        return None
    return {"baslik": KONTROL_BASLIK,
            "bilgi": KONTROL_BILGI % _sayi(kontrol_sayisi + len(satirlar)),
            "toplam": int(kontrol_sayisi), "satirlar": satirlar}


def _dogrulama_karti(durum, profil, gosterilen, kalan, oneriler):
    """Adimin ekranda gosterdigi yapilandirilmis karar karti.

    Baslik, sayilar ve karar satirlari kartin ICINDE; adim ayrica metin
    dondurmez (bkz. kurulum_plan)."""
    alan = {
        "tip": "dogrulama",
        # Kart "Eksik Sözlük Tanımları" adiminin blogunun icinde durur ve
        # alt baslik o adin kendisidir; kart ayrica baslik tasimaz.
        "baslik": "",
        # ROZET YOK. Girdiler bir onceki adimda onaylandi; bu
        # kart bir karar karti, blok durumu zaten "Yanıtınız Bekleniyor"
        # / "Tamamlandı" diyor.
        "rozet": "",
        # BAZ VERI SETI / BAZ SOZLUK kutulari ve KAPSAM CUBUGU YOK: ayni
        # bilgi (daha ayrintili) sag panelde. Cikarilan sozluk satirlarinin
        # sayisi kartin aciklamasinda.
        "ozet": [],
        "kapsam": None,
        "aciklama": _cikan_sozluk_notu(durum),
        "tanimsiz": None,
        "buton_kalip": {
            "haric": "%s Kolonu Tanımsız Bırak ve Devam Et",
            "ekle": "%s Kolonu Sözlüğe Ekle ve Devam Et",
            "karma": "Seçimleri Uygula ve Devam Et",
            "bos": "Devam Et",
        },
        # Kartta yalnizca birincil dugme var.
    }

    if not gosterilen:
        # Kapsam %100: karar verilecek bir sey yok, kart yalnizca ozet ve
        # kapsam gosterir.
        return alan

    ozet = _kolon_ozet_haritasi(profil)
    zorunlu_rol = _zorunlu_etiketler(durum)
    # Geri donuste ONCEKI KARARLAR: kullanicinin yazdigi aciklama ve
    # ekle/haric secimi kartta aynen geri gelir (bkz. sozluk_tanim_uygula).
    kararlar = durum.get("_tanim_kararlari") or {}
    tek_kume = {str(k) for k in (durum.get("_tek_degerli") or [])}
    # Aile anahtari (tabloda kardesler bir basligin altinda; Aileye Uygula).
    aile_uye = {a: k for k, v in tanim_aileleri(gosterilen, haric=zorunlu_rol).items()
                for a in v}
    satirlar = []
    for ad in gosterilen:
        oneri = (oneriler or {}).get(ad) or {}
        aciklama = str(oneri.get("aciklama") or "")
        rol = zorunlu_rol.get(ad)
        onceki = kararlar.get(ad) if isinstance(kararlar.get(ad), dict) else None
        # KATEGORI ALANI YOK. Kart dort kolon:
        # Degisken | Tip | Aciklama | Sozluge Ekle.
        satir = {
            "kolon": ad,
            "tip": (ozet.get(ad) or {}).get("tip") or "",
            # ZORUNLU SATIR "ekle" ile acilir ve isaret kaldirilamaz:
            # hedef, kimlik ve donem kolonu sozlukte tanimsiz kalamaz.
            "islem": "ekle" if rol else (
                (onceki or {}).get("islem")
                or ("ekle" if durum.get("_sozluksuz") and aciklama else "haric")),
            "oneri": aciklama,
            "oneri_kaynak": (oneri.get("kaynak") or "llm") if aciklama else "yok",
            "hafiza_veri_seti": oneri.get("hafiza_veri_seti") or "",
            "aile_kaynagi": oneri.get("aile_kaynagi") or "",
            "aile": aile_uye.get(ad, ""),
        }
        if not rol and ad in tek_kume:
            # TEK DEGERLI: sozluge eklenemez, surec disi kalir (kilitli).
            satir["islem"] = "haric"
            satir["kilitli"] = True
            satir["kilit_sebebi"] = TEK_DEGER_SEBEBI
        if onceki and onceki.get("aciklama"):
            # Kullanicinin daha once onayladigi metin; model onerisi bunu
            # EZMEZ. Oneri ile ayniysa satir "oneri", degilse "degisti".
            satir["onceki"] = str(onceki["aciklama"])
            satir["onceki_oneri"] = str(onceki.get("oneri") or "")
        if rol:
            satir["zorunlu"] = True
            satir["rol"] = rol
        satirlar.append(satir)

    # Zorunlu satirlar EN USTTE: kullanici onlari gormeden ilerleyemez.
    satirlar.sort(key=lambda s: 0 if s.get("zorunlu") else 1)

    alan["tanimsiz"] = {
        "baslik": "Sözlükte Tanımı Bulunmayan Kolonlar",
        "varsayilan": "haric",
        # TEK NOT. Kac kolon incelendigini de yaziyor ki bekleme suresi
        # anlamli gorunsun (bkz. TANIMSIZ_NOT_KALIP).
        "not": (SOZLUKSUZ_NOT_KALIP if durum.get("_sozluksuz")
                else TANIMSIZ_NOT_KALIP) % ((_sayi(len(satirlar)),) if durum.get("_sozluksuz")
                                            else (_sayi(len(satirlar)),
                                                  akis_atif.adim("tanimsiz_karar", durum)))
               + _tanim_hafiza_cumlesi(durum.get("_tanim_hafiza_ozeti")),
        # Sozluk secilmediyse oneri geldikce satir "Sözlüğe Ekle" isaretli
        # olur.
        "oneri_gelince_ekle": bool(durum.get("_sozluksuz")),
        "satirlar": satirlar,
        # Zorunlu kolonlarin acikca yazildigi uyari; on yuz devam
        # dugmesini bu listeye bakarak kapali tutuyor.
        # Uyari YALNIZCA listede gercekten zorunlu satir varsa: hedef
        # kolonu sozlukte zaten tanimliysa ortada bir kural yok.
        "zorunlu_not": (ZORUNLU_NOT
                        if any(x.get("zorunlu") for x in satirlar) else ""),
    }
    if kalan > 0:
        alan["tanimsiz"]["kalan"] = kalan
    # Oneri alinamayan grup varsa NEDENI ekranda yazar.
    oneri_hata = durum.get("_tanimsiz_oneri_hata") or ""
    if oneri_hata:
        alan["tanimsiz"]["oneri_hata"] = oneri_hata
    return alan


def _kapsami_cikar(durum, taze=False):
    """Veri seti profilini (PySpark isi) ve sozlugu okur, tanimsiz kolon
    listesini kurar. taze=True: profil isi veri seti icin YENIDEN calisir
    (veri seti secimi onaylandiginda: tablo o arada degismis olabilir).

    Sozluk tanimlari adimi modelleme tanimlarindan SONRA gelir
    (hedef/kimlik/donem kolonlarinin tanimi zorunlu, hangileri oldugu
    once bilinmeli); profil ise veri seti secilir secilmez cikarilir:
    `tanimlar` adimi hedef ve kimlik adaylarini bu profilden okur."""
    # SECIM TAZELENDIGINDE TABLO YENIDEN OKUNUR. Onbellek uzun
    # yasar (bkz. akis_durum.ONBELLEK_OMRU_SN); kullanici veri setini
    # Dataiku'da yeniden olusturup adimi tekrar calistirdiginda bayat
    # kopyayi okumamak icin bu iki kayit acikca dusuruluyor. Maliyeti
    # YOK: bu fonksiyon zaten profili ilk kez cikaran taraf, tabloyu
    # nasilsa okuyacakti.
    onbellek_temizle(durum.get("veri_seti"))
    for ad in secili_sozlukler(durum):
        onbellek_temizle(ad)
    prof = _profil(durum, taze=taze)
    # Secim aninda (taze) kullanicinin sozlugu okunur - AMP_SOZLUK (calisma
    # kopyasi) ondan kurulacak. Sonrasinda YALNIZ AMP_SOZLUK okunur.
    # sozluk_orijinal_oku: Mod B'de uretilen sozluk dataset'e yazilamazsa
    # CSV yedeginden okunur (durum["sozluk"] None kalir).
    sz = None
    if not taze:
        try:
            sz = sozluk_calisma.calisma_df(durum)
        except Exception:
            sz = None
    return _kapsam_hesapla(durum, prof, sz if sz is not None
                           else sozluk_orijinal_oku(durum))


def _kapsam_hesapla(durum, prof, sz):
    """Profil + kapsam + tanimsiz liste. Doner: (veri seti profili, p)."""
    ad_kolonu = sozluk_calisma.degisken_kolonu_bul(sz)
    sozluk_ad = set(sz[ad_kolonu].astype(str).str.strip()) if ad_kolonu is not None else set()
    # Calisma kopyasi, yalnizca buyuk/kucuk harf ya da Turkce karakterle
    # farkli yazilmis adlari veri setindeki yazima ceviriyor (aciklama
    # korunur); kapsam da ayni esleşmeyi saymali.
    sozluk_normal = {sozluk_calisma._normalize_ad(a) for a in sozluk_ad}

    adlar = [k["ad"] for k in prof.get("kolonlar") or []]
    aciklamasiz = [c for c in adlar if c not in sozluk_ad
                   and sozluk_calisma._normalize_ad(c) not in sozluk_normal]
    eslesen = len(adlar) - len(aciklamasiz)

    p = _temel_profil(durum, prof)
    p.update({
        "sozluk_satir": int(sz.shape[0]), "eslesen": eslesen,
        "kapsam": round(100.0 * eslesen / max(len(adlar), 1), 1),
    })
    # Profilin HANGI girdilerden cikarildigi: sozluk_tanim adimi ayni
    # veri seti ve sozluk icin profili yeniden CIKARMAZ, yalnizca tabloyu
    # okur.
    p["_kaynak"] = [durum.get("veri_seti"), sozluk_kimligi(durum)]
    durum["profil"] = p
    durum["_aciklamasiz"] = aciklamasiz
    # ORIJINAL sozlukte tanimsiz olanlar. _aciklamasiz, sozluk tanimlari
    # uygulaninca eklenenleri dusuyor; geri donuste kart bu ilk listeyle
    # ve kullanicinin onceki kararlariyla yeniden kuruluyor.
    durum["_aciklamasiz_ilk"] = list(aciklamasiz)
    return prof, p


def _tanim_listesi(durum):
    """Sozluk tanimlari kartinin kolonlari: ORIJINAL sozlukte tanimsiz
    olanlarin tamami (sonradan eklenenler dahil). Geri donuste ilk liste
    ve onceki kararlar (eklendi + aciklamasi / haric) geri gelir."""
    ilk = durum.get("_aciklamasiz_ilk")
    if isinstance(ilk, list):
        return [str(k) for k in ilk]
    # Eski calisma: ilk liste yok, eklenenlerden yeniden kurulur.
    kalan = [str(k) for k in (durum.get("_aciklamasiz") or [])]
    eklenen = [str(k) for k in (durum.get("_sozluge_eklenen") or [])]
    birlesik = list(dict.fromkeys(eklenen + kalan))
    sira = [str(o.get("ad")) for o in ((durum.get("profil") or {})
                                       .get("kolon_ozet") or [])
            if isinstance(o, dict)]
    if sira:
        yer = {ad: i for i, ad in enumerate(sira)}
        birlesik.sort(key=lambda a: yer.get(a, len(yer)))
    return birlesik


def _kapsam_hazir(durum):
    """Kapsam bu veri seti ve sozluk icin zaten cikarilmis mi?"""
    p = durum.get("profil") or {}
    return (p.get("_kaynak") == [durum.get("veri_seti"), sozluk_kimligi(durum)]
            and isinstance(durum.get("_aciklamasiz"), list))


def zorunlu_tanimlar(durum):
    """Sozlukte tanimi ZORUNLU olan kolonlar: hedef, kimlik, donem.

    Bu uc kolon modelin iskeletidir; tanimsiz kalirlarsa model kartinda
    "bu kolon neydi" sorusunun cevabi hicbir yerde yazmaz. Kullanici
    secimi yaptiysa tanimi da yazmak zorunda. Doner: sirali liste."""
    meta = durum.get("meta") or {}
    cikti = []
    for anahtar in ("target", "id", "donem", "segment"):
        ad = str(meta.get(anahtar) or "").strip()
        if ad and ad not in cikti:
            cikti.append(ad)
    return cikti


ZORUNLU_ETIKET = {"target": "hedef değişken", "id": "kimlik kolonu",
                  "donem": "dönem kolonu", "segment": "segment kolonu"}


def _zorunlu_etiketler(durum):
    """Kolon adi -> "hedef değişken" gibi rol etiketi."""
    meta = durum.get("meta") or {}
    harita = {}
    for anahtar, etiket in ZORUNLU_ETIKET.items():
        ad = str(meta.get(anahtar) or "").strip()
        if ad:
            harita.setdefault(ad, etiket)
    return harita


def _cikan_sozluk_notu(durum):
    """Kapsam satirina: veri setinde olmadigi icin sozlugun calisma
    kopyasindan cikarilan satir sayisi (girdi sozluk degismez)."""
    e = durum.get("_sozluk_esitleme")
    n = int((e or {}).get("dusen") or 0) if isinstance(e, dict) else 0
    return ("Sözlükteki %s satır veri setinde olmadığı için sözlüğün çalışma "
            "kopyasından çıkarıldı; girdi sözlüğünüz değişmedi." % _sayi(n)) \
        if n and not durum.get("_sozluksuz") else ""


def sozluk_tanim_plan(durum):
    """Sozlukte tanimi bulunmayan kolonlar. METIN DONDURMEZ.

    Bu adim bir sohbet turu degil, bir KARAR KARTIDIR: kapsam orani ve
    tanimsiz kolonlarin satir satir karari kartin icinde durur. Ustune
    bir de balon basmak ayni bilgiyi iki kere yazmak olurdu; bos metin
    akis_sohbet._bos_metin_yedegi tarafindan zaten destekleniyor
    (ekranda kart varken balon acilmaz).

    MODELLEME TANIMLARINDAN SONRA calisir: hedef, kimlik ve donem
    kolonlari tanimsizsa listenin BASINA alinir ve isaretleri
    kaldirilamaz.

    TANIMSIZ KOLONLARIN HEPSI LISTELENIR.

    ONERILER ARKA PLANDA. Kart HEMEN aciliyor; dil modeli onerileri
    grup grup uretiliyor ve on yuz yoklayarak satirlari dolduruyor
    (bkz. oneri_isi_baslat). Oneriler bitene kadar aciklama alanlari ve
    devam dugmesi kilitli kaliyor."""
    if _kapsam_hazir(durum):
        # Kapsam `kurulum` adiminda cikarildi; tekil sayilari ve oneri
        # ozetleri veri seti profilinden (tablo okunmaz).
        prof, p = _profil(durum), durum["profil"]
    else:
        prof, p = _kapsami_cikar(durum)
    aciklamasiz = _tanim_listesi(durum)

    try:
        _tek_degerli_hesapla(durum, prof)
    except Exception:
        pass
    tanimsiz_kume = set(aciklamasiz)
    zorunlu = [k for k in zorunlu_tanimlar(durum) if k in tanimsiz_kume]
    # Zorunlu kolonlar en ustte; gerisi AILE AILE (kardesler alt alta).
    gosterilen = zorunlu + aile_sirasi([k for k in aciklamasiz if k not in set(zorunlu)])

    # Onceki is varsa durdurulur: kullanici geri donup adimi tazeledi.
    oneri_isi_iptal(durum.get("_oneri_is"))

    # BAGLAM ONCE: kolon basina imza (kesin parca ve donem anlamlari);
    # baglam degistiyse ne biten is ne onbellekteki oneri kullanilir.
    baglam = _aciklama_baglami(durum)
    imzalar = oneri_imzalari(baglam, gosterilen)
    durum["_tanim_hafiza_ozeti"] = tanim_hafiza_ozeti(baglam, gosterilen)

    # Ayni kolon kumesi icin zaten TAMAMLANMIS bir is varsa yeniden
    # calistirilmaz; geri donup adimi tazelemek modeli ikinci kez
    # bekletmemeli.
    onceki = oneri_isi_durumu(durum.get("_oneri_is"))
    if onceki and onceki["durum"] == "bitti" \
            and durum.get("_oneri_kolonlar") == gosterilen \
            and durum.get("_oneri_imza") == imzalar:
        oneriler = onceki["oneriler"]
        durum["_tanimsiz_oneri_hata"] = onceki["hata"]
    else:
        _tekil_tamamla(prof, gosterilen, p)
        # ONCE ONAYLI TANIM HAFIZASI.
        # Ayni adli kolonun onayli tanimi varsa dil modeli CAGRILMAZ;
        # satir hafizadaki metinle dolu gelir ve kaynagi kartta yazar.
        # ROLU OLAN KOLON (kimlik, hedef, donem, segment) yalniz AYNI VERI
        # SETINDE onaylanmis tanimla dogrudan dolar. Baska veri setinden
        # gelen tanim rol kolonuna konmaz.
        roller = _zorunlu_etiketler(durum)
        veri_seti = durum.get("veri_seti") or ""
        try:
            hazir = {ad: {"aciklama": k["aciklama"], "kaynak": "hafiza",
                          "hafiza_veri_seti": k.get("veri_seti") or ""}
                     for ad, k in tanim_hafiza.bul(gosterilen, veri_seti, amp_klasor_adi(durum)).items()
                     if (ad not in roller or (k.get("veri_seti") or "") == veri_seti)
                     # TURKCE KAPISI: tamamen Turkce olmayan onayli tanim
                     # dogrudan doldurulmaz; dil modeli onu ONAYLI TANIM
                     # olarak gorup ayni anlami Turkce yazar.
                     and not llm_mod.turkce_sorunu(k["aciklama"])}
        except Exception:
            hazir = {}
        # ONERI ONBELLEGI: ayni veri setinin ayni kolonu icin dil modelinin
        # daha once verdigi oneri (onayli degil) - model yeniden cagrilmaz,
        # satir "Dil Modeli Onerisi" olarak gelir.
        try:
            for ad, k in tanim_hafiza.oneri_bul(
                    [g for g in gosterilen if g not in hazir], veri_seti,
                    amp_klasor_adi(durum), imzalar=imzalar).items():
                hazir[ad] = {"aciklama": k["aciklama"], "kaynak": "llm",
                             "modeller": k.get("modeller") or ""}
        except Exception:
            pass
        # AILELER: tanimi hazir olan bir kardes (onayli tanim, sonra
        # onbellekteki oneri) varsa kardeslere hemen aktarilir; kalan
        # ailede dil modeli yalniz temsilciyi yazar (bkz. tanim_aile_aktar).
        donem_p = _donem_birlesik(baglam)
        temsil, kardes_kume = {}, set()
        for uyeler in tanim_aileleri(gosterilen, haric=roller).values():
            kaynak = next((u for u in uyeler if (hazir.get(u) or {}).get("kaynak") == "hafiza"), None) \
                or next((u for u in uyeler if u in hazir), None)
            eksik = [u for u in uyeler if u not in hazir]
            if kaynak:
                for u in eksik:
                    metin, _neden = tanim_aile_aktar(kaynak, hazir[kaynak]["aciklama"], u, donem_p)
                    if metin:
                        hazir[u] = {"aciklama": metin, "kaynak": "aile", "aile_kaynagi": kaynak,
                                    "modeller": hazir[kaynak].get("modeller") or ""}
                eksik = [u for u in eksik if u not in hazir]
            if len(eksik) >= 2:
                temsil[eksik[0]] = eksik[1:]
                kardes_kume.update(eksik[1:])
        # Kalanlar dil modeline (tanimli kolonlarin kontrolu SONRAKI
        # ADIMDA, tanim_kontrol).
        kalan = [k for k in gosterilen if k not in hazir and k not in kardes_kume]
        profiller = _oneri_profilleri(prof, kalan, p)
        for pr in profiller:
            if pr["ad"] in roller:
                pr["rol"] = roller[pr["ad"]]
        uye_profilleri = {pr["ad"]: pr for pr in _oneri_profilleri(prof, sorted(kardes_kume), p)} \
            if kardes_kume else {}
        durum["_oneri_is"] = oneri_isi_baslat(gosterilen, profiller, baglam,
                                              hazir=hazir, aileler=temsil,
                                              uye_profilleri=uye_profilleri)
        durum["_oneri_kolonlar"] = list(gosterilen)
        durum["_oneri_imza"] = imzalar
        durum["_tanimsiz_oneri_hata"] = ""
        oneriler = dict(hazir)

    durum["_secim_alani"] = _dogrulama_karti(durum, p, gosterilen, 0, oneriler)
    # On yuz bu kimlikle yoklayip satirlari dolduruyor.
    durum["_secim_alani"]["oneri_is"] = durum.get("_oneri_is") or ""
    durum["_secim_alani"]["oneri_toplam"] = len(gosterilen)
    return ""

def _calisma_kopyasi_kur(durum, tablo=None):
    """Sozluk baglandi: oturuma ozel calisma kopyasini cikarir.

    NEDEN BURADA: kategori duzenlemesi ANINDA yaziyor ve orijinal sozluk
    dataset'ine ASLA dokunmuyor. Yazilacak bir kopya, sozluk baglanir
    baglanmaz hazir olmali; ilk duzenlemede olusturulsaydi PROJE_HAFIZASI
    erisilemedigi kullaniciya ancak o an, yaptigi duzenlemeyi
    kaybettirerek belli olurdu.

    Doner: kullaniciya eklenecek not metni ("" ise sorun yok). Kopya
    cikarilamazsa adim BASARISIZ SAYILMAZ — okuma orijinale duSER,
    yalnizca kategori duzenlemesi kapali kalir ve bu acikca yazilir."""
    yol, hata = sozluk_calisma.kopya_kur(durum, tablo)
    if yol:
        return ""
    return ("\n\nNOT: %s Sözlük okumaları orijinal tablodan yapılacak ve "
            "kategori düzenlemesi bu oturumda kapalı kalacak. Orijinal "
            "sözlüğe hiçbir koşulda yazılmaz." % hata)


def _zorunlu_eksikler(durum, karar):
    """Zorunlu tanimlardan aciklamasi yazilmamis olanlar.

    Doner: [(kolon, rol)]. Yalnizca SOZLUKTE TANIMSIZ olanlara bakar;
    zaten tanimli bir hedef kolonu icin ikinci bir aciklama istenmez."""
    tanimsiz = {str(k) for k in (durum.get("_aciklamasiz") or [])}
    roller = _zorunlu_etiketler(durum)
    if not roller:
        return []
    yazilan = {}
    if isinstance(karar, dict):
        for satir in (karar.get("ekle") or []):
            if isinstance(satir, dict) and satir.get("kolon"):
                yazilan[str(satir["kolon"])] = \
                    str(satir.get("aciklama") or "").strip()
    eksik = []
    for ad, rol in roller.items():
        if ad not in tanimsiz:
            continue                       # sozlukte zaten tanimli
        if not yazilan.get(ad):
            eksik.append((ad, rol))
    return sorted(eksik)


def _karar_oku(durum, tanimsiz):
    """On yuzden gelen karar govdesini SUZER. Doner: (haric, ekle).

    Govde istemciden geliyor; bu adimda tanimsiz olmayan hicbir kolon adi
    kabul edilmez. Aciklamasi bos gelen "ekle" satiri da kabul edilmez:
    bos tanimla sozluge girmis bir kolon, tanimsiz kolondan daha kotudur —
    tanimli gorunur ama anlami yoktur.

    Govde HIC gelmezse (eski istemci ya da kullanici yazarak onayladi)
    VARSAYILAN islem uygulanir: hepsi haric. Karar govdesinde adi hic
    gecmeyen kolonlar da ayni varsayilana duSER.

    "ekle" satirlari YALNIZ aciklama tasiyor. Kategori kartta
    sorulmuyor (tanimsiz bir kolona kategori atamak, kolonun ne oldugunu
    bilmeden onu bir kovaya koymaktir); govdede kategori gelse bile
    okunmuyor ve satir_ekle'ye bos kategori gidiyor."""
    izinli = {str(k) for k in (tanimsiz or [])}
    tek = {str(k) for k in (durum.get("_tek_degerli") or [])}
    karar = durum.pop("_dogrulama_karari", None)
    if not isinstance(karar, dict):
        return sorted(izinli), []

    ekle, gorulen = [], set()
    for satir in (karar.get("ekle") or []):
        if not isinstance(satir, dict):
            continue
        ad = str(satir.get("kolon") or "").strip()
        if ad not in izinli or ad in gorulen or ad in tek:
            continue
        aciklama = str(satir.get("aciklama") or "").strip()
        if not aciklama:
            continue
        gorulen.add(ad)
        ekle.append({"kolon": ad, "aciklama": aciklama})

    return sorted(izinli - gorulen), ekle


def kurulum_uygula(durum):
    """Veri seti ve sozluk secildi: kapsami cikar, calisma kopyasini kur.

    Tanimsiz kolon karari `sozluk_tanim` adiminda, MODELLEME
    TANIMLARINDAN SONRA verilir: hedef/kimlik/donem kolonlarinin tanimi
    zorunlu ve hangileri oldugu once bilinmeli.

    Burada yalnizca profil cikariliyor (tanimlar adimi hedef ve kimlik
    adaylarini buradan okuyor) ve sozluk calisma kopyasi kuruluyor.
    Profil TAZE cikarilir: veri seti secimi onaylandi, tablo bir onceki
    profilden bu yana degismis olabilir.

    AMP_VERISETI_HAM: secilen tablonun birebir kopyasi BURADA alinir;
    profil ve sonraki butun okumalar o kopyadan."""
    _secim_kopyasi(durum)
    _kapsami_cikar(durum, taze=True)
    # BAZ SOZLUK: secilen (birden coksa birlestirilmis) sozlugun birebir
    # kopyasi, bir kez. Sozluk secilmediyse bos sozluk.
    baz_not = ""
    try:
        hata = amp_mod.baz_sozluk_yaz(durum, sozluk_orijinal_oku(durum))
    except AdimHatasi as e:
        hata = str(e)
    if hata:
        baz_not = "\n\nNOT: Baz sözlük yazılamadı (%s)." % hata
    # Calisma kopyasi sozluk baglanir baglanmaz cikarilir: satir_ekle
    # yalnizca kopyaya yazar, kopya yoksa yazacak yer yoktur.
    return (_birlesim_metni(durum) + _calisma_kopyasi_kur(durum) + baz_not).strip()


def sozluk_tanim_uygula(durum):
    tanimsiz = _tanim_listesi(durum)
    if not isinstance(durum.get("_aciklamasiz_ilk"), list):
        durum["_aciklamasiz_ilk"] = list(tanimsiz)
    # Onerileri arka plan isinden durum'a tasi: denetim izi (hangi
    # aciklama modelden geldi) satir_ekle'ye buradan gidiyor.
    _oneri_sonucunu_tasi(durum)
    # ZORUNLU TANIM KAPISI. On yuz devam dugmesini zaten kapali tutuyor;
    # bu, govdeyi elle gonderen ya da eski bir istemci icin ikinci kapi.
    # Kart tekrar acilir, karar KAYBOLMAZ.
    karar = durum.get("_dogrulama_karari")
    eksik = _zorunlu_eksikler(durum, karar)
    if eksik:
        raise AdimHatasi(
            "Şu kolonlar sözlükte tanımlı olmak zorunda; açıklamalarını "
            "yazmadan devam edilemez:\n" +
            "\n".join("  • %s (%s)" % (ad, rol) for ad, rol in eksik))
    haric, ekle = _karar_oku(durum, tanimsiz)
    # KARARLAR SAKLANIR: geri donuste kart bunlarla yeniden kurulur.
    _oneri_harita = durum.get("_tanimsiz_oneri") or {}
    durum["_tanim_kararlari"] = dict(
        [(k, {"islem": "haric"}) for k in haric]
        + [(x["kolon"], {"islem": "ekle", "aciklama": x["aciklama"],
                         "oneri": ((_oneri_harita.get(x["kolon"]) or {})
                                   .get("aciklama") or "")})
           for x in ekle])

    # Calisma kopyasi kurulum adiminda cikarildi; burada bir kez daha
    # denenmesi zararsiz ve o adim atlanmissa (eski oturum) kurtarici.
    kopya_not = _calisma_kopyasi_kur(durum)

    oneriler = durum.get("_tanimsiz_oneri") or {}
    eklenen, basarisiz = [], []
    hafiza = []
    for satir in ekle:
        oneri = (oneriler.get(satir["kolon"]) or {}).get("aciklama") or ""
        # Kategori BOS gider: kart kategori sormuyor, uydurma bir kovaya
        # koymaktansa kategorisiz birakmak dogru.
        tamam, neden = sozluk_calisma.satir_ekle(
            durum, satir["kolon"], satir["aciklama"], "", oneri=oneri)
        if tamam:
            eklenen.append(satir["kolon"])
            ayni = bool(oneri) and oneri.strip() == satir["aciklama"]
            hafizadan = (oneriler.get(satir["kolon"]) or {}).get("kaynak") == "hafiza"
            hafiza.append({"kolon": satir["kolon"], "aciklama": satir["aciklama"],
                           "kaynak": (tanim_hafiza.KAYNAK_HAFIZA if ayni and hafizadan
                                      else tanim_hafiza.KAYNAK_LLM if ayni
                                      else tanim_hafiza.KAYNAK_KULLANICI)})
        else:
            # Yazilamayan tanim SESSIZCE surece dahil edilmez: kolon
            # varsayilana duser ve neden yazilamadigi kullaniciya soylenir.
            basarisiz.append((satir["kolon"], neden))
            haric.append(satir["kolon"])

    haric = sorted(set(haric) | platform_disi_kolonlar(durum))
    durum["haric_kolonlar"] = haric
    durum["_aciklamasiz"] = [k for k in tanimsiz if k not in set(eklenen)]
    # PLATFORMUN yazdirdigi tanimlarin kaydi. Kullanicinin kendi
    # sozlugunde bastan duran tanimlardan ayirt edilebilmesi icin
    # tutuluyor: yalnizca bu listedekiler geri alinabilir
    # (bkz. _donem_kolonunu_disla).
    durum["_sozluge_eklenen"] = sorted(
        set(str(k) for k in (durum.get("_sozluge_eklenen") or [])) | set(eklenen))

    # METIN DONDURMEZ: karttaki rozet ne yapildigini yazar.
    # Yalnizca ISTENENDEN FARKLI bir sey olduysa (bir tanim yazilamadi,
    # calisma kopyasi kurulamadi) metin doner — sessiz kalirsa kullanici
    # kolonun neden sureç disinda kaldigini bilemez.
    metin = ""
    if basarisiz:
        metin = ("Şu kolonlar sözlüğe eklenemedi ve süreç dışında "
                 "bırakıldı:\n" + "\n".join("  • %s: %s" % (a, n)
                                             for a, n in basarisiz))

    # ONAYLI TANIM HAFIZASI: kullanicinin onayladigi tanimlar calismanin
    # hafizasina (arka planda; yazilamazsa onay etkilenmez).
    tanim_hafiza.arka_planda_ekle(hafiza, durum.get("veri_seti") or "",
                                  durum.get("_kullanici_ad") or "", amp_klasor_adi(durum))
    return (metin + kopya_not).strip()


# ---------------------------------------------------------------------------
# 01.2.3.1 TANIMSIZ KOLONLAR: Eksik Sozluk Tanimlari'ndan sonra sozlukte
# hala tanimi olmayan kolonlar listelenir; her biri icin AMP_VERISETI'nden
# cikarilip cikarilmayacagi sorulur.
#   cikar : kolon haric_kolonlar'a girer; AMP_VERISETI'ne ve AMP_SOZLUK'e
#           yazilmaz (amp.dusen_kolonlar).
#   kalsin: kolon AMP_VERISETI'nde kalir; AMP_SOZLUK'te satiri tanimi bos
#           durur.
# Tek degerli kolonlar ve tek degerli donem kolonu her durumda cikar
# (kilitli). Sozlukte anlami olmadigi icin diger butun kolonlar da cikar
# isaretli gelir, degistirilebilir. Her satirda kolonun degerleri (en sik
# 10, adetleriyle), sayisal kolonda min, maks, medyan, ortalama, tarih
# kolonunda min, maks, medyan durur;
# hepsi tam tablo profilinden (orneklem yok). Karar AMP ciktilari
# Degisken Listesi ve Tip Kontrolu'nde yazilinca uygulanir; girdi veri
# seti ve sozluk degismez.
# ---------------------------------------------------------------------------
TANIMSIZ_KARAR_NOT = (
    "Sözlükte tanımı bulunmayan %s kolon. İşaretlediğiniz kolonlar UPDT veriden "
    "ve UPDT sözlükten çıkarılır. İşaretlemedikleriniz veri setinde kalır, "
    "UPDT sözlükte tanımları boş durur. Girdi veri setiniz ve sözlüğünüz değişmez.")
TANIMSIZ_KARAR_DUGME = {
    "cikar": "%s Kolonu Çıkar ve Devam Et",
    "kalsin": "Hepsi Veri Setinde Kalsın ve Devam Et",
}


def _tanimsiz_kalanlar(durum):
    """Eksik Sozluk Tanimlari'ndan sonra sozlukte hala tanimsiz olan
    kolonlar (veri seti sirasiyla). Rol kolonlari orada tanimlanmak
    zorunda oldugu icin listede olmaz."""
    roller = set(_zorunlu_etiketler(durum))
    return [str(k) for k in (durum.get("_aciklamasiz") or []) if str(k) not in roller]


def _tanimsiz_varsayilan(durum, ad):
    """Karar verilmemis satirin ilk hali: sozlukte anlami olmadigi icin
    cikar. Kullanici isaretini kaldirirsa kalsin."""
    return "cikar"


TANIMSIZ_DEGER_ADEDI = 10


def _tanimsiz_bilgi(kp):
    """Tanimsiz kolon satirinin bilgi alanlari - VERI SETI PROFILINDEN
    (tam tablo, kesin; orneklem yok). Tekrar orani: tekrar eden satirin
    butun satirlara orani (adedi de gider). Degerler: en sik 10 deger ve adedi (adet
    azalan, esitlikte deger artan). Sayisal kolonda ayrica min, maks,
    medyan (kantil 0,5) ve ortalama (sonlu degerlerin tamami); tarih
    kolonunda min, maks, medyan. Kisisel veri tasiyan kolonun degerleri
    ve istatistikleri gosterilmez (ornek degerdeki kural)."""
    if not kp:
        return {}
    sayisal = kp.get("tur") in profil_kural.SAYISAL_TURLER
    # Tekrar: degeri kendinden onceki bir satirla ayni olan satir adedi,
    # bos hucre de deger sayilir (df[kolon].duplicated().sum() ile ayni).
    # Tekrar orani: tekrar / satir (satir = dolu + bos).
    satir = int(kp.get("dolu") or 0) + int(kp.get("bos") or 0)
    tekrar = kp.get("tekrar")
    bilgi = {"sayisal": bool(sayisal), "tekil": kp.get("tekil"),
             "dolu": kp.get("dolu"), "tekrar": tekrar,
             "tekrar_oran": (float(tekrar) / satir) if tekrar is not None and satir else None}
    if kp.get("pii_ad") or kp.get("pii_deger"):
        bilgi["gizli"] = True
        return bilgi
    # Sayisal deger sayi olarak gider (ekranda yerel bicimle yazilir).
    bilgi["degerler"] = [[v if sayisal and isinstance(v, (int, float))
                          and not isinstance(v, bool)
                          else _ornek_metni(v), int(n)] for v, n in
                         (kp.get("ust_degerler") or [])[:TANIMSIZ_DEGER_ADEDI]]
    if sayisal:
        q = kp.get("kantiller") or []
        bilgi.update({"min": kp.get("min"), "max": kp.get("max"),
                      "medyan": q[2] if len(q) > 2 else None,
                      # Eski profilde ortalama yok: alan bos gelir.
                      "ortalama": kp.get("ortalama")})
    elif kp.get("tur") == profil_kural.TUR_TARIH:
        # Tarihte ortalama yok; eski profilde medyan yok (bos gelir).
        bilgi.update({"tarih": True, "min": kp.get("min"), "max": kp.get("max"),
                      "medyan": kp.get("medyan")})
    return bilgi


BOS_KOLON_SEBEBI = ("Bütün satırlar boş; modele bilgi katmaz, veri setinden "
                    "çıkarılmak zorunda.")
TEK_DEGER_DEGERLI_SEBEBI = ("Bütün satırlarda aynı değer (%s) var ve boş hücre yok; "
                            "modele bilgi katmaz, veri setinden çıkarılmak zorunda.")
# Gruplar tabloda bu sirayla, her biri bir basligin altinda.
SORUNLU_GRUPLAR = (
    ("bos", "Tamamen Boş Kolonlar",
     "Bütün satırları boş. Kilitli: her zaman çıkarılır."),
    ("tek", "Tek Değerli Kolonlar",
     "Bütün satırlarda aynı değer var, boş hücre yok. Boş hücre ayrı bir değer "
     "sayılır: bir değer ve boş hücreler iki değerdir, tek değerli sayılmaz. "
     "Kilitli: her zaman çıkarılır."),
    ("tanimsiz", "Sözlükte Tanımı Bulunmayan Kolonlar",
     "İşaretlediğiniz kolonlar çıkarılır; işaretlemedikleriniz veri setinde kalır, "
     "UPDT sözlükte tanımları boş durur."),
)


def _sorunlu_kolonlar(durum):
    """01.2.3.1'de sozluk tanimi olsa da listelenen ve hep cikan kolonlar:
    tamamen bos ve tek degerli (bos hucre ayri deger; bkz.
    _tek_degerli_hesapla). Rol kolonlari girmez. Doner: [ad] veri seti
    sirasiyla."""
    try:
        tek = set(_tek_degerli_hesapla(durum))
    except Exception:
        tek = set(map(str, durum.get("_tek_degerli") or []))
    roller = set(_zorunlu_etiketler(durum))
    sira = [str(a) for a in (_veri_kolonlari(durum) or [])]
    return [a for a in sira if a in tek and a not in roller] + \
        sorted(a for a in tek if a not in set(sira) and a not in roller)


def tanimsiz_karar_plan(durum):
    """Tanimsiz ve sorunlu kolonlar karti. METIN DONDURMEZ. Uc grup:
    tamamen bos, tek degerli (ikisi kilitli, hep cikar; sozlukte tanimi
    olsa da) ve sozlukte tanimi bulunmayan (isaretli gelir, kullanici
    karar verir). Hicbiri yoksa adim sorulmadan gecilir."""
    tanimsiz = _tanimsiz_kalanlar(durum)
    sorunlu = _sorunlu_kolonlar(durum)
    adlar = list(dict.fromkeys(sorunlu + tanimsiz))
    if not adlar:
        durum["_plan_otomatik"] = True
        durum["_secim_alani"] = None
        return ""
    kilitli = zorunlu_disi_kolonlar(durum) | set(sorunlu)
    donem = str(durum.get("_donem_dusuruldu") or "")
    onceki = durum.get("tanimsiz_karar") if isinstance(durum.get("tanimsiz_karar"), dict) else {}
    ozet = _kolon_ozet_haritasi(durum.get("profil") or {})
    kol = _profil_kolonlari(durum)
    sorunlu_kume = set(sorunlu)
    tanimsiz_kume = set(tanimsiz)
    satirlar = []
    for ad in adlar:
        k = ozet.get(ad) or {}
        kp = kol.get(ad) or {}
        satir = {"kolon": ad, "tip": k.get("tip") or "", "null_oran": k.get("null_oran"),
                 "islem": onceki.get(ad) if onceki.get(ad) in ("cikar", "kalsin")
                 else _tanimsiz_varsayilan(durum, ad)}
        satir.update(_tanimsiz_bilgi(kol.get(ad)))
        if ad in sorunlu_kume:
            bos = int(kp.get("dolu") or 0) == 0 and kp != {}
            satir["grup"] = "bos" if bos else "tek"
            if bos:
                sebep = BOS_KOLON_SEBEBI
            else:
                deger = ""
                if not (kp.get("pii_ad") or kp.get("pii_deger")) and kp.get("ust_degerler"):
                    deger = _ornek_metni(kp["ust_degerler"][0][0])
                sebep = TEK_DEGER_DEGERLI_SEBEBI % deger if deger else TEK_DEGER_SEBEBI
            satir["sorun"] = sebep
            satir["tanimsiz"] = ad in tanimsiz_kume
        else:
            satir["grup"] = "tanimsiz"
        if ad in kilitli:
            satir["islem"] = "cikar"
            satir["kilitli"] = True
            satir["kilit_sebebi"] = satir.get("sorun") or (
                DONEM_TEK_DEGER_SEBEBI if ad == donem else TEK_DEGER_SEBEBI)
        satirlar.append(satir)
    sira = {g: i for i, (g, _b, _a) in enumerate(SORUNLU_GRUPLAR)}
    satirlar.sort(key=lambda x: sira.get(x["grup"], 9))
    sayi = {g: sum(1 for x in satirlar if x["grup"] == g) for g, _b, _a in SORUNLU_GRUPLAR}
    durum["_secim_alani"] = {
        "tip": "dogrulama", "baslik": "", "rozet": "", "ozet": [], "kapsam": None,
        "aciklama": "", "tanimsiz": None, "adim": "tanimsiz_karar",
        "cikar": {"baslik": "Tanımsız ve Sorunlu Kolonlar",
                  "not": tanimsiz_karar_notu(sayi),
                  "gruplar": [{"anahtar": g, "baslik": b, "aciklama": a, "sayi": sayi[g]}
                              for g, b, a in SORUNLU_GRUPLAR if sayi[g]],
                  "satirlar": satirlar},
        "buton_kalip": dict(TANIMSIZ_KARAR_DUGME),
    }
    return ""


def tanimsiz_karar_notu(sayi):
    """Kartin not satiri: kac kolon, hangi gruptan, ne olacak."""
    parca = []
    if sayi.get("bos"):
        parca.append("%s kolon tamamen boş" % _sayi(sayi["bos"]))
    if sayi.get("tek"):
        parca.append("%s kolon tek değerli" % _sayi(sayi["tek"]))
    metin = ""
    if parca:
        metin += ("%s. Bu kolonlar modele bilgi katmaz; sözlükte tanımları olsa da "
                  "UPDT veriden ve UPDT sözlükten çıkarılır. "
                  % " ve ".join(parca))
    if sayi.get("tanimsiz"):
        metin += ("Sözlükte tanımı bulunmayan %s kolon var. İşaretlediğiniz kolonlar "
                  "çıkarılır; işaretlemedikleriniz veri setinde kalır, UPDT sözlükte "
                  "tanımları boş durur. " % _sayi(sayi["tanimsiz"]))
    return metin + "Girdi veri setiniz ve sözlüğünüz değişmez."


def tanimsiz_karar_uygula(durum):
    """Karar govdesi {"cikar": [kolon, ...]}: listedeki kolonlar cikar,
    kalan tanimsiz kolonlar veri setinde kalir. Govde gelmezse (yazarak
    onay) onceki karar, yoksa ilk hal uygulanir."""
    karar = durum.pop("_dogrulama_karari", None)
    sorunlu = _sorunlu_kolonlar(durum)
    adlar = list(dict.fromkeys(sorunlu + _tanimsiz_kalanlar(durum)))
    onceki = durum.get("tanimsiz_karar") if isinstance(durum.get("tanimsiz_karar"), dict) else {}
    if isinstance(karar, dict) and isinstance(karar.get("cikar"), list):
        cikar = {str(k) for k in karar["cikar"]} & set(adlar)
    else:
        cikar = {a for a in adlar
                 if (onceki.get(a) or _tanimsiz_varsayilan(durum, a)) == "cikar"}
    # Tamamen bos ve tek degerli kolonlar her zaman cikar (kilitli).
    cikar |= set(adlar) & (zorunlu_disi_kolonlar(durum) | set(sorunlu))
    kalsin = {a for a in adlar if a not in cikar}
    durum["tanimsiz_karar"] = {a: ("cikar" if a in cikar else "kalsin") for a in adlar}
    durum["haric_kolonlar"] = sorted(
        (set(map(str, durum.get("haric_kolonlar") or [])) - kalsin) | cikar)
    return ""


# ---------------------------------------------------------------------------
# 01.2.1.1 SOZLUK BIRLESTIRME: birden fazla sozluk secildiyse ve veri
# setindeki bir kolonun sozluklerde farkli tanimlari varsa her kolon icin
# hangi tanimin kalacagi sorulur (ya da kullanici kendisi yazar). Secim
# birlesik sozluge (BIRLESIK_SOZLUK) ve calisma kopyasina yazilir; girdi
# sozlukleri degismez. Cakisma yoksa adim sorulmadan gecilir.
# ---------------------------------------------------------------------------
BIRLESIM_NOT = (
    "Seçtiğiniz sözlüklerde %s kolonun tanımı farklı. Her kolon için kalacak tanımı "
    "seçin ya da kendiniz yazın. Seçtiğiniz tanım UPDT sözlüğe yazılır; girdi "
    "sözlükleriniz değişmez.")
BIRLESIM_DUGME = {"bos": "Tanımları Onayla ve Devam Et"}
BIRLESIM_KULLANICI = "Kullanıcı"


def _birlesim_secenekleri(durum):
    oz = durum.get("_sozluk_birlesim") if isinstance(durum.get("_sozluk_birlesim"), dict) else {}
    sec = oz.get("secenekler")
    return sec if isinstance(sec, dict) else {}


def _birlesim_secimi(onceki, secenekler):
    """Onceki karar gecerliyse o, degilse ilk sozlugun tanimi."""
    if isinstance(onceki, dict):
        if onceki.get("kaynak") in {x["sozluk"] for x in secenekler}:
            return {"kaynak": onceki["kaynak"], "metin": ""}
        if not onceki.get("kaynak") and str(onceki.get("metin") or "").strip():
            return {"kaynak": "", "metin": str(onceki["metin"]).strip()}
    return {"kaynak": secenekler[0]["sozluk"], "metin": ""}


def sozluk_birlestir_plan(durum):
    """Farkli tanimli kolonlar karti. METIN DONDURMEZ."""
    sec = _birlesim_secenekleri(durum)
    if not sec:
        durum["_plan_otomatik"] = True
        durum["_secim_alani"] = None
        return ""
    onceki = durum.get("sozluk_birlesim_karar")
    onceki = onceki if isinstance(onceki, dict) else {}
    satirlar = []
    for kolon, liste in sec.items():
        secim = _birlesim_secimi(onceki.get(kolon), liste)
        satirlar.append({"kolon": kolon, "secenekler": liste,
                         "kaynak": secim["kaynak"], "metin": secim["metin"]})
    durum["_secim_alani"] = {
        "tip": "dogrulama", "baslik": "", "rozet": "", "ozet": [], "kapsam": None,
        "aciklama": "", "tanimsiz": None, "adim": "sozluk_birlestir",
        "birlesim": {"baslik": "Farklı Tanımlı Kolonlar",
                     "not": BIRLESIM_NOT % _sayi(len(satirlar)),
                     "sozlukler": secili_sozlukler(durum),
                     "satirlar": satirlar},
        "buton_kalip": dict(BIRLESIM_DUGME),
    }
    return ""


def sozluk_birlestir_uygula(durum):
    """Karar govdesi {"birlesim": [{kolon, kaynak, metin}]}: kaynak bir
    sozluk adiysa o sozlugun tanimi, bossa kullanicinin yazdigi metin
    alinir. Govde gelmezse onceki karar, yoksa ilk sozlugun tanimi."""
    karar = durum.pop("_dogrulama_karari", None)
    sec = _birlesim_secenekleri(durum)
    if not sec:
        return ""
    gelen = {}
    if isinstance(karar, dict) and isinstance(karar.get("birlesim"), list):
        for x in karar["birlesim"]:
            if isinstance(x, dict) and str(x.get("kolon") or "") in sec:
                gelen[str(x["kolon"])] = {"kaynak": str(x.get("kaynak") or ""),
                                          "metin": str(x.get("metin") or "")}
    else:
        onceki = durum.get("sozluk_birlesim_karar")
        gelen = onceki if isinstance(onceki, dict) else {}
    secim, hatalar = {}, []
    for kolon, liste in sec.items():
        g = gelen.get(kolon)
        if isinstance(g, dict) and not g.get("kaynak") and not str(g.get("metin") or "").strip():
            hatalar.append("%s: tanımı boş; bir sözlüğün tanımını seçin ya da yazın." % kolon)
            continue
        s_ = _birlesim_secimi(g, liste)
        if s_["kaynak"]:
            tanim = next(x["tanim"] for x in liste if x["sozluk"] == s_["kaynak"])
        else:
            tanim = re.sub(r"\s+", " ", s_["metin"]).strip()
        secim[kolon] = {"kaynak": s_["kaynak"], "metin": s_["metin"], "tanim": tanim}
    if hatalar:
        raise AdimHatasi("Şu satırlar onaylanamadı:\n" + "\n".join(hatalar))
    yol = _amp_yolu(durum, "BIRLESIK_SOZLUK")
    try:
        tablo = sozluk_orijinal_oku(durum)
    except Exception as e:
        raise AdimHatasi("Birleşik sözlük okunamadı (%s)." % str(e)[:120])
    anahtar = tablo["DEGISKEN"].astype(str).str.upper()
    for kolon, x in secim.items():
        m = anahtar == kolon.upper()
        tablo.loc[m, "ACIKLAMA"] = x["tanim"]
        tablo.loc[m, "KAYNAK"] = x["kaynak"] or BIRLESIM_KULLANICI
    yedek = dosya_yaz(yol, tablo)
    if not yedek:
        raise AdimHatasi("Seçilen tanımlar birleşik sözlüğe yazılamadı; yeniden deneyin.")
    durum["sozluk_yedek"] = yedek
    durum["sozluk_birlesim_karar"] = {k: {"kaynak": v["kaynak"], "metin": v["metin"]}
                                      for k, v in secim.items()}
    # Calisma kopyasi secilen tanimlarla yeniden cikarilir (bu adim
    # kurulumun hemen ardinda; kopyada henuz baska duzenleme yok).
    kopya_not = _calisma_kopyasi_kur(durum)
    elle = sum(1 for v in secim.values() if not v["kaynak"])
    metin = "%s kolonun tanımı seçildi" % _sayi(len(secim))
    if elle:
        metin += "; %s tanesini siz yazdınız" % _sayi(elle)
    return (metin + "." + kopya_not).strip()


def karar_sonrasi_alan(durum, adim, hata=False):
    """Adim onaylaninca kartinin KARARLI hali: transkriptteki kart bununla
    guncellenir, sayfa yenilenince kart verilen kararlarla gelir (bkz.
    backend._biten_adimi_guncelle). Kartlari ureten fonksiyonlar onceki
    karari okur (Geri Don ile ayni); durumun kopyasi uzerinde calisilir.
    Doner: kartin secim alanina islenecek bolumler ({} ise yok). hata:
    kurulamazsa bos donmek yerine istisna (yenilemedeki kart nedenini
    yazar). Dil modeli isi baslatilmaz: kararlar yeter."""
    import copy as _copy
    try:
        kopya = _copy.deepcopy(durum)
        if adim == "tanimsiz_karar":
            tanimsiz_karar_plan(kopya)
            alan = kopya.get("_secim_alani") or {}
            return {"cikar": alan["cikar"]} if alan.get("cikar") else {}
        if adim == "sozluk_birlestir":
            sozluk_birlestir_plan(kopya)
            alan = kopya.get("_secim_alani") or {}
            return {"birlesim": alan["birlesim"]} if alan.get("birlesim") else {}
        if _kontrol_atlandi(kopya):
            return {}
        if adim == "donem":
            return {"donem": _donem_alani(kopya, baslat=False)}
        if adim == "parca":
            return {"parca": _parca_alani_sade(_parca_alani(kopya, baslat=False))}
        if adim == "kolon_ad":
            return {"kolon_ad": _kolon_ad_alani(kopya, baslat=False)}
    except Exception:
        if hata:
            raise
        return {}
    return {}


KARARLI_KARTLAR = ("donem", "parca", "kolon_ad")


def karar_alani(durum, adim):
    """YENILEMEDE BITEN ADIMIN KARTI: Donem Bilgisi, Ad Parcalari ve Kolon
    Adlari kartlari gecmisten cizilirken durumdaki GUNCEL kararlardan
    yeniden kurulur (transkriptteki kopya eski kalsa da). Yalniz bitmis
    adim. Doner: {"tamam", "alan"} ya da {"tamam": False, "hata"}."""
    from fe_agent.akis_kayit import adim_sirasi
    if adim not in KARARLI_KARTLAR:
        return {"tamam": False, "hata": ""}
    sira = adim_sirasi(durum.get("mod"))
    if adim not in sira or sira.index(adim) >= int(durum.get("i") or 0):
        return {"tamam": False, "hata": ""}
    try:
        return {"tamam": True, "alan": karar_sonrasi_alan(durum, adim, hata=True)}
    except Exception as e:
        return {"tamam": False, "hata": "%s: %s" % (type(e).__name__, str(e)[:300])}


def _tanim_duzeltmelerini_uygula(durum, satirlar, is_duzeltmeleri):
    """Tanim kontrolu kararlarini sozlugun CALISMA KOPYASINA isler.

    satirlar: on yuzden [{kolon, aciklama, uygula}]. Yalnizca bu adimda
    kontrole acilan ya da daha once karari verilmis kolonlar kabul edilir.
    Mevcut tanim ve model onerisi ISTEMCIDEN degil is kaydindan /
    onceki karardan okunur.

    Uygula isaretli -> kullanicinin son metni yazilir.
    Isaretsiz ve DAHA ONCE UYGULANMIS -> eski (mevcut) tanim geri yazilir.
    Doner: (hafiza_kayitlari, [(kolon, neden)])."""
    if not isinstance(satirlar, list):
        return [], []
    onceki = _onceki_duzeltmeler(durum)
    izinli = set(durum.get("_kontrol_kolonlar") or []) | set(onceki)
    hafiza, hatalar = [], []
    for s in satirlar:
        if not isinstance(s, dict):
            continue
        ad = str(s.get("kolon") or "").strip()
        if ad not in izinli:
            continue
        eski = onceki.get(ad) if isinstance(onceki.get(ad), dict) else {}
        is_k = is_duzeltmeleri.get(ad) or {}
        mevcut = eski.get("mevcut") if eski else is_k.get("mevcut")
        oneri = eski.get("oneri") if eski else is_k.get("oneri")
        gerekce = eski.get("gerekce") if eski else is_k.get("gerekce")
        if mevcut is None or not oneri:
            continue                        # sunucunun bilmedigi oneri
        aciklama = str(s.get("aciklama") or "").strip()
        kayit = {"mevcut": mevcut, "oneri": oneri, "gerekce": gerekce or "",
                 "aciklama": aciklama or oneri}
        if s.get("uygula") and aciklama:
            # Onceden uygulanmis olsa da YENIDEN yazilir: bu adim calisma
            # kopyasini orijinalden yeniden kuruyor (_calisma_kopyasi_kur).
            tamam, neden = sozluk_calisma.tanim_duzelt(durum, ad, aciklama,
                                                       oneri=oneri)
            if not tamam:
                hatalar.append((ad, neden))
                continue
            onceki[ad] = dict(kayit, islem="uygula")
            hafiza.append({"kolon": ad, "aciklama": aciklama,
                           "kaynak": tanim_hafiza.KAYNAK_DUZELTME
                           if aciklama == oneri else tanim_hafiza.KAYNAK_KULLANICI})
        else:
            if eski.get("islem") == "uygula":
                tamam, neden = sozluk_calisma.tanim_duzelt(
                    durum, ad, mevcut, geri_al=True)
                if not tamam:
                    hatalar.append((ad, neden))
                    continue
            onceki[ad] = dict(kayit, islem="red")
    durum["_tanim_duzeltmeleri"] = onceki
    durum["_tanim_duzeltmeleri_kaynak"] = [durum.get("veri_seti"),
                                           sozluk_kimligi(durum)]
    return hafiza, hatalar


# ===========================================================================
# SOZLUK TANIM KONTROLU  (sozluk_tanim'dan SONRA, teyit'ten ONCE)
# ===========================================================================
# Sozlukte tanimi
# OLAN kolonlarin tanimlari bu adimda birden fazla modelle denetlenir;
# yalniz duzeltilmesi onerilenler "Mevcut / Onerilen" karsilastirmasiyla
# kartta listelenir. Kontrol bitene kadar devam dugmesi kapali.
KONTROL_DUGME = {
    "bos": "Devam Et",
    "karma": "Seçilen Düzeltmeleri Uygula ve Devam Et",
    "haric": "Devam Et", "ekle": "Devam Et",
}


def _kontrol_basladi_mi(durum):
    """Kullanici bu veri seti + sozluk icin kontrolu BASLATTI mi?"""
    return durum.get("_kontrol_basladi") == [durum.get("veri_seti"),
                                             sozluk_kimligi(durum)]


def _kontrol_karti(durum, adlar, hata, basladi):
    kontrol = _kontrol_alani(durum, len(adlar)) or {
        "baslik": KONTROL_BASLIK, "bilgi": "", "toplam": 0, "satirlar": []}
    # Kontrol bitene kadar uygulama dugmesi kapali (bkz. app.js
    # kontrolIsle); "Kontrol Etmeden Devam Et" her zaman acik.
    kontrol["bekle"] = True
    kontrol["baslamadi"] = not basladi
    if hata:
        kontrol["hata"] = hata
    return {
        "tip": "dogrulama", "baslik": "", "rozet": "", "ozet": [],
        "kapsam": None, "tanimsiz": None, "kontrol": kontrol,
        # Kisaltma sozlugu ve kolon adi onerileri ayri adimlardadir
        # (01.2.4.3 - 01.2.4.4); bu kart yalniz tanim kontrolu.
        "buton_kalip": dict(KONTROL_DUGME),
        "oneri_is": (durum.get("_kontrol_is") or "") if basladi else "",
        "oneri_toplam": 0,
    }


def tanim_kontrol_plan(durum):
    """ISTEGE BAGLI ADIM. Kart once yalnizca kac tanimin
    kontrol edilebilecegini ve iki secenegi gosterir: "Tanımları Kontrol
    Et" (tanim_kontrol_baslat) ya da "Kontrol Etmeden Devam Et". Kullanici
    baslatmadikca hicbir dil modeli cagrilmaz. Geri donuste kontrol daha
    once baslatildiysa kaldigi yerden (onceki kararlarla) acilir."""
    if _kapsam_hazir(durum):
        prof = _profil(durum)
    else:
        prof, _p = _kapsami_cikar(durum)
    adlar, _tanim, hata = _kontrol_kolonlari(durum, prof)
    if not adlar and not hata and not _onceki_duzeltmeler(durum):
        # Kontrol edilecek MEVCUT tanim yok (sozluk secilmedi ya da butun
        # tanimlar bir onceki adimda eklendi): adim kendiliginden gecer.
        durum["_plan_otomatik"] = True
        durum["_secim_alani"] = None
        # Adim gecti: kalici kisaltma ogrenmesi (onaylanan tanimlardan).
        _kalici_kisaltma_ogren(durum)
        return ("Sözlükte kontrol edilecek mevcut tanım yok (tanımların "
                "tamamı bir önceki adımda onaylandı); bu adım atlandı.")
    if _kontrol_basladi_mi(durum):
        return tanim_kontrol_baslat(durum)
    durum["_kontrol_kolonlar"] = list(adlar)
    durum["_secim_alani"] = _kontrol_karti(durum, adlar, hata, False)
    return ""


def tanim_kontrol_baslat(durum):
    """Kontrolu baslatir (ya da ayni kolonlar icin bitmis olani kullanir)
    ve karti tazeler. Doner: "" (plan sozlesmesi); kart durum'da."""
    if _kapsam_hazir(durum):
        prof, p = _profil(durum), durum["profil"]
    else:
        prof, p = _kapsami_cikar(durum)
    adlar, tanim, hata = _kontrol_kolonlari(durum, prof)
    durum["_kontrol_basladi"] = [durum.get("veri_seti"), sozluk_kimligi(durum)]

    # Ayni kolonlar icin TAMAMLANMIS bir kontrol varsa yeniden calismaz.
    oneri_isi_iptal(durum.get("_kontrol_is"))
    onceki = oneri_isi_durumu(durum.get("_kontrol_is"))
    if not (onceki and onceki.get("kontrol_durum") in ("bitti", "yok")
            and durum.get("_kontrol_kolonlar") == adlar
            # Geri donup kisaltma sozlugu degistiyse kontrol yeniden calisir.
            and durum.get("_kontrol_kisaltma") == durum.get("kisaltma_sozluk")):
        # ONCE ONAYLI TANIM HAFIZASI.
        #   ayni  : sozlukteki tanim onayli tanimla birebir ayni -> kontrol
        #           EDILMEZ (zaten onaylandi)
        #   farkli: onayli tanim var ama sozluktekinden farkli -> dil modeli
        #           cagrilmadan, onayli tanim DOGRUDAN oneri olarak gelir
        #   kalan : hafizada yok -> dil modeli kontrolu
        try:
            hafiza = tanim_hafiza.bul(adlar, durum.get("veri_seti"), amp_klasor_adi(durum))
        except Exception:
            hafiza = {}
        ayni, hazir, kalan = [], {}, []
        for ad in adlar:
            h = hafiza.get(ad)
            # TURKCE KAPISI: onayli tanim tamamen Turkce degilse dogrudan
            # oneri olmaz, kolon dil modeli kontrolune gider. Sozlukteki
            # tanim Turkce degilse orada Turkceye cevrilmis haliyle
            # onerilir (onayli tanim Turkceyse zaten o onerilir).
            if not h or llm_mod.turkce_sorunu(h["aciklama"]):
                kalan.append(ad)
            elif llm_mod._ayni_metin(h["aciklama"], tanim.get(ad, "")):
                ayni.append(ad)
            else:
                hazir[ad] = {"mevcut": tanim.get(ad, ""), "oneri": h["aciklama"],
                             "gerekce": "Daha önce onaylanan tanım sözlüktekinden farklı.",
                             "modeller": "Onaylı Tanım Hafızası", "kaynak": "hafiza",
                             "hafiza_veri_seti": h.get("veri_seti") or ""}
        _tekil_tamamla(prof, kalan, p)
        kontrol = _oneri_profilleri(prof, kalan, p)
        roller = _zorunlu_etiketler(durum)
        # COGUNLUK AZINLIGI DUZELTIR: ogrenilen kisaltma
        # anlamiyla celisen tanim, denetciler "uygun" dese bile duzeltme
        # onerisi alir (bkz. llm.tanim_kontrol_orkestra, KISALTMA UYARISI).
        try:
            celiski = kisaltma_mod.celiskiler(_kisaltma_kaynagi(durum),
                                              _onayli_anlamlar(durum))
        except Exception:
            celiski = {}
        # BEKLENEN TANIM: 01.2.4.3'te onaylanan kisaltma
        # anlamlari satir basina gider; model kolon adindan beklenen tanimi
        # bunlarla kurup mevcut tanimla karsilastirir.
        onayli = _onayli_anlamlar(durum) or {}
        for k in kontrol:
            k["mevcut"] = tanim.get(k["ad"], "")
            # Kabul edilen birlestirme tek anlamla, sayi degerli kalip
            # sayisiyla (bkz. kisaltma.ad_anlamlari).
            parca_anlam = kisaltma_mod.ad_anlamlari(k["ad"], onayli)
            if parca_anlam:
                k["ad_anlamlari"] = parca_anlam
            if (durum.get("kolon_yeni_ad") or {}).get(k["ad"]):
                k["yeni_ad"] = durum["kolon_yeni_ad"][k["ad"]]
            if k["ad"] in celiski:
                k["celiski"] = " ".join(celiski[k["ad"]])
            if k["ad"] in roller:
                k["rol"] = roller[k["ad"]]
        durum["_kontrol_is"] = oneri_isi_baslat([], [], _aciklama_baglami(durum),
                                                kontrol, hazir_duzeltme=hazir)
        durum["_kontrol_hafiza"] = {"ayni": len(ayni), "farkli": len(hazir)}
        durum["_kontrol_kisaltma"] = durum.get("kisaltma_sozluk")
    durum["_kontrol_kolonlar"] = list(adlar)
    durum["_secim_alani"] = _kontrol_karti(durum, adlar, hata, True)
    durum["_secim_alani"]["kontrol"]["hafiza"] = dict(durum.get("_kontrol_hafiza") or {})
    return ""


def tanim_kontrol_uygula(durum):
    """Kartta Uygula isaretlenen duzeltmeleri calisma kopyasina yazar.
    Girdi sozlugune hicbir kosulda yazilmaz."""
    karar = durum.pop("_dogrulama_karari", None)
    if isinstance(karar, dict) and karar.get("atla"):
        # "Kontrol Etmeden Devam Et": dolu tanimlara dokunulmaz; suren
        # kontrol varsa durdurulur.
        oneri_isi_iptal(durum.get("_kontrol_is"))
        _kalici_kisaltma_ogren(durum)
        return ""
    # Mevcut tanim ve model onerisi IS KAYDINDAN (istemciden degil); karar
    # verildi, kalan kontrol varsa durdurulur.
    kayit = oneri_isi_durumu(durum.get("_kontrol_is")) or {}
    oneri_isi_iptal(durum.get("_kontrol_is"))
    satirlar = karar.get("kontrol") if isinstance(karar, dict) else None
    hafiza, hatalar = _tanim_duzeltmelerini_uygula(
        durum, satirlar, kayit.get("duzeltmeler") or {})
    tanim_hafiza.arka_planda_ekle(hafiza, durum.get("veri_seti") or "",
                                  durum.get("_kullanici_ad") or "", amp_klasor_adi(durum))
    _kalici_kisaltma_ogren(durum)
    if not hatalar:
        return ""
    return ("Şu tanım düzeltmeleri yazılamadı; sözlükteki tanım olduğu gibi "
            "kaldı:\n" + "\n".join("  • %s: %s" % (a, n) for a, n in hatalar))

# ===========================================================================
# MODELLEME TANIMLARI  (her modda)
# ===========================================================================
# Kolon listesi icin sema okumasi; tam tablo OKUNMAZ.
SEMA_LIMITI = 200

TANIM_KALIP = {
    "target": r"target\s*[:=]?\s*([a-z0-9_]+)",
    "id": r"\bid\s*[:=]?\s*([a-z0-9_]+)",
    # Bos opsiyonel alanda bir sonraki anahtar kelime deger sanilmasin.
    "donem": r"\bdonem\s*[:=]?\s*(?!segment\b)([a-z0-9_]+)",
    "segment": r"\bsegment\s*[:=]?\s*(?!donem\b)([a-z0-9_]+)",
}

# MODEL TIPI. Kolon Rolleri'nin ilk secimi; hedef degisken listesi buna
# gore degisir. Secim durum["problem"]'e yazilir, meta'ya DEGIL: meta'nin
# degerleri her yerde kolon adi olarak okunuyor.
PROBLEM_KALIP = r"\bproblem\s*[:=]?\s*(classification|regression|time_series|clustering)\b"
PROBLEM_HAZIR = {"classification"}
# Hazir olmayan tip kartta KAPALI (secilemez); yazarak girilse de
# reddedilir.
PROBLEM_HAZIR_DEGIL = (
    "Sonraki adımlar (tek değişken analizi, bölme, model ve başarı "
    "ölçütleri) şu an yalnız Sınıflandırma (Classification) için hazır.")
# "bilgi": kartin kosesindeki "i"de acilan metin. Hic bilmeyen icin
# yazildi: tip nedir, ne icin kullanilir, ornek. Kapali tipte de okunur.
PROBLEM_TIPLERI = [
    {"deger": "classification", "baslik": MODEL_TIPI_GORUNUR["classification"],
     "bilgi": "**Nedir?** Her kaydın iki gruptan hangisine gireceğini tahmin "
             "eder. Hedef değişken yalnız 0 ve 1 değerini alır: 1 olay oldu, 0 "
             "olmadı.\n\n"
             "**Ne için kullanılır?** Bir olayın olma olasılığını ölçmek ve "
             "kayıtları bu olasılığa göre sıralamak için. Model her kayda 0 ile "
             "1 arasında bir skor verir; skor yükseldikçe olayın olma olasılığı "
             "artar.\n\n"
             "**Örnek:** Bir müşterinin önümüzdeki 12 ayda kredisini ödeyememe "
             "olasılığı. Geçmişte ödeyemeyen müşterilerde hedef 1, ödeyenlerde "
             "0'dır; model yeni bir müşteri için bu olasılığı tahmin eder. "
             "Müşterinin ürünü bırakıp bırakmayacağı ya da bir kampanyaya "
             "yanıt verip vermeyeceği de aynı türdendir.",
     "aciklama": "Hedef iki sınıflıdır (0/1): bir olayın olup olmayacağı "
                 "tahmin edilir.",
     "hedef_ipucu": "0 ve 1 değeri alan kolonlar listelenir",
     "hedef_yok": "Yalnızca 0 ve 1 değeri alan kolon bulunamadı; tüm "
                  "kolonlar listeleniyor."},
    {"deger": "regression", "baslik": MODEL_TIPI_GORUNUR["regression"],
     "bilgi": "**Nedir?** Bir sayının kendisini tahmin eder. Hedef değişken bir "
             "miktardır: tutar, adet, süre gibi; iki değerle sınırlı değildir.\n\n"
             "**Ne için kullanılır?** Cevabı «olur mu, olmaz mı» değil «ne "
             "kadar» olan sorular için. Tahmin, kaydın öbür değişkenlerinden "
             "(gelir, yaş, geçmiş işlemler gibi) yapılır.\n\n"
             "**Örnek:** Bir müşterinin gelecek ay kredi kartıyla yapacağı "
             "toplam harcama tutarı. Model her müşteri için bir tutar verir "
             "(örneğin 12.500 TL); bir evin satış fiyatını tahmin etmek de "
             "regresyondur.\n\n"
             "**Şu an kapalı:** sonraki adımlar yalnız Sınıflandırma (Classification) için hazır.",
     "aciklama": "Hedef sayısaldır: bir miktarın değeri tahmin edilir.",
     "hedef_ipucu": "İkiden fazla farklı değer alan sayısal kolonlar listelenir",
     "hedef_yok": "İkiden fazla farklı değer alan sayısal kolon bulunamadı; "
                  "tüm kolonlar listeleniyor."},
    {"deger": "time_series", "baslik": MODEL_TIPI_GORUNUR["time_series"],
     "bilgi": "**Nedir?** Bir değerin geçmiş dönemlerdeki seyrinden gelecek "
             "dönemlerdeki değerini tahmin eder. Veri dönemlere (gün, ay, çeyrek) "
             "göre sıralıdır; bu yüzden dönem kolonu zorunludur.\n\n"
             "**Ne için kullanılır?** Planlama ve bütçe gibi ileriye dönük "
             "tahminler için. Regresyondan farkı: regresyon her kaydı kendi "
             "özelliklerinden tahmin eder, zaman serisi ise aynı değerin zaman "
             "içindeki eğilimini ve mevsimselliğini kullanır.\n\n"
             "**Örnek:** Son 36 ayın aylık mevduat hacminden önümüzdeki 6 ayın "
             "hacmini tahmin etmek; ya da her yıl aralıkta artan kart "
             "harcamasının gelecek aralıktaki tutarını öngörmek.\n\n"
             "**Şu an kapalı:** sonraki adımlar yalnız Sınıflandırma (Classification) için hazır.",
     "aciklama": "Hedef sayısaldır ve dönemlere bağlıdır: gelecek dönemlerin "
                 "değeri tahmin edilir. Dönem kolonu gerekir.",
     "hedef_ipucu": "İkiden fazla farklı değer alan sayısal kolonlar listelenir",
     "hedef_yok": "İkiden fazla farklı değer alan sayısal kolon bulunamadı; "
                  "tüm kolonlar listeleniyor."},
    {"deger": "clustering", "baslik": MODEL_TIPI_GORUNUR["clustering"],
     "bilgi": "**Nedir?** Hedef değişken yoktur. Model kayıtları birbirine "
             "benzerliklerine göre gruplara (kümelere) ayırır; gruplar önceden "
             "tanımlanmaz, veriden çıkar.\n\n"
             "**Ne için kullanılır?** Veride kendiliğinden oluşan grupları "
             "keşfetmek ve her gruba ayrı bir yaklaşım belirlemek için "
             "(segmentasyon).\n\n"
             "**Örnek:** Müşterileri harcama alışkanlıklarına göre ayırmak: sık "
             "ama az harcayanlar, seyrek ama çok harcayanlar, yalnız internetten "
             "işlem yapanlar gibi. Model grupları bulur; her grubun ne anlama "
             "geldiğini analist yorumlar.\n\n"
             "**Şu an kapalı:** sonraki adımlar yalnız Sınıflandırma (Classification) için hazır.",
     "aciklama": "Hedef değişken yoktur: kayıtlar benzerliklerine göre "
                 "gruplara ayrılır.",
     "hedef_ipucu": "Kümelemede hedef değişken seçilmez",
     "hedef_yok": ""},
]


def _gecmis_anahtari(durum):
    """Kolon rolleri gecmisinin anahtari: kullanicinin sectigi tablo. B'de
    baz veri seti platformun birlestirme ciktisi (her calismada ayni ad),
    bu yuzden orada gecmis tutulmaz."""
    if (durum or {}).get("mod") not in ("A", "C"):
        return None
    return durum.get("veri_seti") or None


def _onceki_roller(durum):
    anahtar = _gecmis_anahtari(durum)
    return veri_gecmisi.roller(anahtar) if anahtar else {}


def _sayisal_hedef_adaylari(durum, kimlik=()):
    """Regression ve zaman serisi hedefi: tam ya da ondalik sayi tipinde,
    ikiden fazla farkli deger alan kolonlar (profilden, tam tablo). Tam
    sayi tipindeki kimlik adaylari (musteri numarasi gibi) disarida."""
    try:
        kol = profil_mod.kolonlar(_profil(durum))
    except Exception:
        return []
    kimlik = set(kimlik)
    cikti = []
    for ad, kp in kol.items():
        if not kp or kp.get("tur") not in (profil_kural.TUR_TAM,
                                           profil_kural.TUR_ONDALIK):
            continue
        if kp.get("tur") == profil_kural.TUR_TAM and ad in kimlik:
            continue
        try:
            tekil = int(kp.get("tekil") or 0)
        except (TypeError, ValueError):
            continue
        if tekil > 2:
            cikti.append(str(ad))
    return cikti


def _hedef_adaylari(durum, problem, p=None):
    """Model tipine gore hedef degisken adaylari."""
    p = p or _donem_adaylarini_hazirla(durum)
    if problem == "classification":
        return list(p.get("hedef_adaylari") or [])
    if problem in ("regression", "time_series"):
        return _sayisal_hedef_adaylari(durum, p.get("kimlik_adaylari") or [])
    return []


# SEGMENT KOLONU (opsiyonel.). Az sayida
# farkli deger tasiyan kolon: urun, kanal, musteri tipi gibi.
SEGMENT_EN_AZ = 2
SEGMENT_EN_COK = 20
SEGMENT_BILGI = (
    "Segment kolonu veriyi alt gruplara ayıran kolondur (ürün, kanal, "
    "müşteri tipi gibi; 2–20 farklı değer).\n\n"
    "Seçerseniz her segmentin satır sayısı ve hedef (0/1) dağılımı ayrı "
    "görülür; ileride segment başına ayrı model ya da tek model ve segment "
    "kırılımında rapor bu kolona göre kurulur.\n\n"
    "Seçmezseniz veri tek parça olarak modellenir.")


def _segment_adaylari(durum, haric=()):
    """2-20 farkli deger tasiyan kolonlar (profilden, tam tablo)."""
    try:
        kol = profil_mod.kolonlar(_profil(durum))
    except Exception:
        return []
    cikti = []
    for ad, kp in kol.items():
        if ad in haric or not kp:
            continue
        try:
            tekil = int(kp.get("tekil") or 0)
        except (TypeError, ValueError):
            continue
        if SEGMENT_EN_AZ <= tekil <= SEGMENT_EN_COK:
            cikti.append(str(ad))
    return cikti

def _veri_seti_kolonlari(durum):
    """Secili veri setinin kolon adlari. Okunamazsa bos liste.

    ONCE PROFILDEN: kolon listesi `kurulum` adiminda zaten cikarildi
    (profil["kolon_ozet"]).
    Gercek bir Dataiku tablosunda her okuma onlarca saniye."""
    ozet = (durum.get("profil") or {}).get("kolon_ozet")
    if isinstance(ozet, list) and ozet:
        return [str(o["ad"]) for o in ozet
                if isinstance(o, dict) and o.get("ad")]
    if not durum.get("veri_seti"):
        return []
    try:
        return [str(c) for c in modelleme_df(durum, limit=SEMA_LIMITI).columns]
    except Exception:
        return []

def _tanimlar_formu(durum, meta=None):
    """Modelleme tanimlari formu. Onceki degerler varsa alanlar dolu gelir.

    Uc alan da SECILI VERI SETININ KOLONLARINDAN secilir.
"""
    m = dict(meta or durum.get("meta") or {})
    kolonlar = _veri_seti_kolonlari(durum)
    p = _donem_adaylarini_hazirla(durum)
    # ONCEKI ROLLER: adim ilk kez aciliyorsa (rol secilmemis) alanlar bu
    # tablonun en son onaylanan rolleriyle dolu gelir; yalniz hala o
    # alanin listesinde olan deger yazilir. Onaylanana kadar kaydedilmez.
    gecmis = {} if m.get("target") or m.get("id") else _onceki_roller(durum)

    # ADAY LISTELERI. Bos donerse TUM kolonlara dusulur ve nedeni
    # alanin altinda yazilir: veri setinde uygun kolon yoksa kullaniciyi
    # secim yapamaz halde birakmak dogru olmaz.
    # Kapali bir tip (bu kural gelmeden secilmis) secili gosterilmez.
    # Secilebilen tek tip varsa o secili gelir.
    problem = model_tipi(durum) or (gecmis.get("problem") or "")
    if problem not in PROBLEM_HAZIR:
        problem = next(iter(PROBLEM_HAZIR)) if len(PROBLEM_HAZIR) == 1 else ""
    kimlik_aday = [k for k in (p.get("kimlik_adaylari") or []) if k in kolonlar]

    # Kullanicinin onceki secimi listede yoksa yine de gorunmeli, aksi
    # halde form kendi dolu degerini gosteremez.
    def _ekle(liste, deger):
        if deger and deger in kolonlar and deger not in liste:
            return liste + [deger]
        return liste

    # Hedef ve kimlik olarak SECILMIS kolonlar donem listesine hic girmez
    # (bicim kontrolunden gecseler bile).
    secili = {m.get("target"), m.get("id")} - {None, ""}
    donem_aday = [k for k in (p.get("donem_adaylari") or [])
                  if k in kolonlar and k not in secili]
    # HEDEF LISTESI MODEL TIPINE GORE. On yuz tip degisince listeyi
    # buradan alir; secilen tipin listesine onceki hedef de eklenir.
    tipler = []
    for t in PROBLEM_TIPLERI:
        aday = [k for k in _hedef_adaylari(durum, t["deger"], p) if k in kolonlar]
        hedefsiz = t["deger"] == "clustering"
        liste = [] if hedefsiz else (
            (_ekle(aday, m.get("target")) if t["deger"] == problem else aday)
            if aday else kolonlar)
        tipler.append({
            "deger": t["deger"], "baslik": t["baslik"],
            "aciklama": t["aciklama"], "bilgi": t["bilgi"],
            "hazir": t["deger"] in PROBLEM_HAZIR,
            "not": "" if t["deger"] in PROBLEM_HAZIR else PROBLEM_HAZIR_DEGIL,
            "hedef": {"secenekler": liste, "ipucu": t["hedef_ipucu"],
                      "not": "" if (aday or hedefsiz) else t["hedef_yok"],
                      "yok": hedefsiz}})
    secili_tip = next((t for t in tipler if t["deger"] == problem), None)
    hedef_liste = secili_tip["hedef"]["secenekler"] if secili_tip else []
    kimlik_liste = _ekle(kimlik_aday, m.get("id")) if kimlik_aday else kolonlar
    # DONEM: yalnizca tarih ya da donem bicimli kolonlar (bkz.
    # profil_kural.donem_adayi_mi). Aday yoksa liste bos kalir ve nedeni yazilir;
    # tum kolonlara DUSULMEZ - kimlik ya da hedefin donem secilmesi
    # zamansal bolmeyi sessizce bozardi.
    donem_liste = _ekle(donem_aday, m.get("donem"))
    donem_maddeler = []
    if donem_aday:
        donem_not = ""
    elif p.get("donem_hata"):
        donem_not = ("Dönem kolonu aranamadı: tablo okunamadı. Sayfayı "
                     "yenileyince yeniden denenir.")
        donem_maddeler = [str(p["donem_hata"])]
    else:
        donem_not = "Uygun dönem kolonu bulunamadı."
        donem_maddeler = list(p.get("donem_nedenler") or [])

    segment_aday = [k for k in _segment_adaylari(
        durum, haric={m.get("target"), m.get("id"), m.get("donem")}) if k in kolonlar]
    segment_liste = _ekle(segment_aday, m.get("segment"))
    segment_not = "" if segment_aday else "2 ile 20 arası farklı değer alan kolon bulunamadı."

    hedef_not = secili_tip["hedef"]["not"] if secili_tip else ""

    dolan = []
    for ad, liste in (("target", hedef_liste), ("id", kimlik_liste),
                      ("donem", donem_liste), ("segment", segment_liste)):
        if gecmis.get(ad) and gecmis[ad] in liste and gecmis[ad] in kolonlar:
            m[ad] = gecmis[ad]
            dolan.append(ad)
    kimlik_not = ("" if kimlik_aday else
                  "Her satırda farklı değer alan kolon bulunamadı; tüm "
                  "kolonlar listeleniyor.")

    durum["_secim_alani"] = {
        "tip": "form",
        "baslik": ADIM_ADI["tanimlar"],
        # ACIKLAMA ADIMIN METNINI DE TASIR.
        "aciklama": "Önce model tipini seçin; hedef değişken listesi model "
                    "tipine göre değişir. Sonra hedef değişkeni ve kimlik "
                    "kolonunu seçin. Dönem ve segment kolonu isteğe bağlıdır: "
                    "dönem seçilirse veri zamana göre bölünebilir ve stabilite "
                    "ölçülebilir; segment seçilirse sonuçlar segment bazında "
                    "da gösterilir." + (
                        " Alanlar bu tablonun en son onaylanan kolon "
                        "rolleriyle dolu geldi; değiştirebilirsiniz."
                        if dolan else ""),
        # MODEL TIPI kartin ilk secimi; on yuz alanlarin ustunde cizer.
        "problem": {"etiket": "Model Tipi", "deger": problem, "tipler": tipler},
        # Kartta acilir listeler var. Yazarak girme yolu da calisir (bkz.
        # TANIM_KALIP), yalniz kartta gosterilmez.
        "buton": "Kolon Rollerini Onayla",
        "kolonlar": kolonlar,
        # ALAN BAZLI LISTE. "secenekler" varsa on yuz o alanda YALNIZCA
        # onu gosterir; yoksa ortak "kolonlar" listesine duser (eski
        # istemciyle uyum).
        "alanlar": [
            {"ad": "target", "etiket": "Hedef Değişken", "kaynak": "kolon",
             "deger": m.get("target") or "", "secenekler": hedef_liste,
             "ipucu": secili_tip["hedef"]["ipucu"] if secili_tip else
                      "Model tipini seçince listelenir",
             "not": hedef_not},
            {"ad": "id", "etiket": "Kimlik Kolonu", "kaynak": "kolon",
             "deger": m.get("id") or "", "secenekler": kimlik_liste,
             "ipucu": "Her satırda farklı değer alan kolonlar listelenir",
             "not": kimlik_not},
            {"ad": "donem", "etiket": "Dönem Kolonu",
             "kaynak": "kolon", "zorunlu": False,
             "deger": m.get("donem") or "", "secenekler": donem_liste,
             "ipucu": "Dönem bilgisi içeren kolonlar listelenir (202501, 2025-01 ya da tarih)",
             "not": donem_not, "not_maddeler": donem_maddeler},
            {"ad": "segment", "etiket": "Segment Kolonu",
             "kaynak": "kolon", "zorunlu": False,
             "deger": m.get("segment") or "", "secenekler": segment_liste,
             "ipucu": "2 ile 20 arası farklı değer alan kolonlar listelenir",
             "not": segment_not,
             "bilgi": SEGMENT_BILGI},
        ],
        "sablon": "problem {problem} target {target} id {id} donem {donem} "
                  "segment {segment}",
    }


def tanimlar_girdi(durum, mesaj, yeniden_sor=False):
    """yeniden_sor=True ('Değiştir'): mevcut degerlerle DOLU form acilir.

"""
    if yeniden_sor:
        _tanimlar_formu(durum)
        return False, ""

    norm = niyet_kural.normalize(mesaj)
    meta = dict(durum.get("meta") or {})
    # MODEL TIPI yalniz mesajda acikca geldiginde yazilir. Model tipi
    # tasimayan "target X id Y" (yazarak girme) Classification sayilir:
    # sonraki adimlari hazir olan tek tip o.
    pm = re.search(PROBLEM_KALIP, norm)
    if pm and pm.group(1) not in PROBLEM_HAZIR:
        # Kapali tip yazilarak girildi: kaydedilmez, form oldugu gibi kalir.
        _tanimlar_formu(durum, meta)
        return False, "%s şu an seçilemez. %s" % (
            MODEL_TIPI_GORUNUR[pm.group(1)], PROBLEM_HAZIR_DEGIL)
    if pm:
        durum["problem"] = pm.group(1)
    elif re.search(r"\btarget\b", norm) and model_tipi(durum) not in PROBLEM_HAZIR:
        durum["problem"] = "classification"
    problem = model_tipi(durum)
    if problem and problem not in PROBLEM_HAZIR:
        _tanimlar_formu(durum, meta)
        return False, ""
    problem = problem or "classification"
    for anahtar, kalip in TANIM_KALIP.items():
        m = re.search(kalip, norm)
        if m:
            meta[anahtar] = mesaj[m.start(1):m.end(1)]
    # FORMDAN GELEN MESAJDA bos birakilan opsiyonel alan TEMIZLENIR:
    if re.search(r"\btarget\b", norm):
        for anahtar in ("donem", "segment"):
            if not re.search(TANIM_KALIP[anahtar], norm):
                meta.pop(anahtar, None)

    # Mod A: birlestirme planindan anahtar ve donem otomatik doldurulur
    plan = (durum.get("birlestirme") or {}).get("plan") or {}
    ana = plan.get("ana_tablo") or {}
    if ana and "id" not in meta and ana.get("anahtar"):
        meta["id"] = ana["anahtar"][0]
    if ana and "donem" not in meta and ana.get("donem_kolon"):
        meta["donem"] = ana["donem_kolon"]

    if durum.get("veri_seti") and meta:
        try:
            # Kolon listesi profilden; veri setine gitmeye gerek yok
            # (bkz. _veri_seti_kolonlari).
            kolonlar = set(_veri_seti_kolonlari(durum))
            if not kolonlar:
                kolonlar = set(modelleme_df(durum, limit=5).columns)
            hatali = [(k, v) for k, v in meta.items() if v not in kolonlar]
            if hatali:
                for k, _ in hatali:
                    meta.pop(k, None)
                durum["meta"] = meta
                _tanimlar_formu(durum, meta)
                return False, ("Şu kolonları veri setinde bulamadım: %s"
                               % ", ".join("%s → %s" % x for x in hatali))
        except Exception:
            pass

    # ADAY DISI SECIM REDDEDILIR. Form yalnizca uygun kolonlari
    # listeler, ama serbest yazarak da girilebilir ("target X id Y");
    # kontrol bu yuzden burada tekrarlanir.
    p = _donem_adaylarini_hazirla(durum)
    aday_kurali = [
        ("target", _hedef_adaylari(durum, problem, p), "hedef değişken",
         "Sınıflandırmada yalnızca 0/1 değerli bir kolon olabilir"
         if problem == "classification" else
         "yalnızca ikiden fazla farklı değer alan sayısal bir kolon olabilir"),
        ("id", p.get("kimlik_adaylari"), "kimlik kolonu",
         "yalnızca tekrarsız (her satırda farklı) bir kolon olabilir"),
        ("donem", p.get("donem_adaylari"), "dönem kolonu",
         "yalnızca dönem bilgisi taşıyan (202501 gibi sayı, metin ya da "
         "kategori; 2025-01 ya da tarih) ve birden fazla değer taşıyan "
         "bir kolon olabilir"),
        ("segment", _segment_adaylari(durum), "segment kolonu",
         "yalnızca 2–20 farklı değer taşıyan bir kolon olabilir"),
    ]
    seg = meta.get("segment")
    if seg and seg in {meta.get("target"), meta.get("id"), meta.get("donem")}:
        meta.pop("segment", None)
        durum["meta"] = meta
        _tanimlar_formu(durum, meta)
        return False, ("Seçim uygun değil:\n  • %s segment kolonu olamaz; "
                       "hedef, kimlik ya da dönem olarak seçildi." % seg)
    uygunsuz = []
    for anahtar, adaylar, etiket, kural in aday_kurali:
        deger = meta.get(anahtar)
        # Aday listesi BOSSA kural uygulanmaz: veri setinde uygun kolon
        # yok demektir, secimi engellemek kullaniciyi kilitler.
        if deger and adaylar and deger not in adaylar:
            uygunsuz.append("%s (%s) %s" % (deger, etiket, kural))
            meta.pop(anahtar, None)

    if uygunsuz:
        durum["meta"] = meta
        _tanimlar_formu(durum, meta)
        return False, ("Seçim uygun değil:\n"
                       + "\n".join("  • " + u for u in uygunsuz))

    durum["meta"] = meta
    eksik = [k for k in ("target", "id") if k not in meta]
    if not eksik and _gecmis_anahtari(durum):
        veri_gecmisi.roller_kaydet(_gecmis_anahtari(durum), problem, meta)
    if eksik:
        _tanimlar_formu(durum, meta)
        # METIN YOK, YALNIZ FORM: kartin basligi ve aciklamasi ayni seyi
        # zaten soyluyor (bkz. _tanimlar_formu). Hangi alanin eksik oldugu
        # formda bos duran alandan gorulur. Ornek satir hic gosterilmiyor;
        # baska bir calismanin kolon adi hicbir yerde gecmiyor.
        return False, ""
    durum["_secim_alani"] = None
    return True, None

def _hedef_sayilari(kp):
    """Hedef kolonu icin (sayisal tekil deger sayisi, pozitif satir sayisi).

    Karsiligi: y = pd.to_numeric(df[hedef]); y.nunique(), (y > 0).sum().
    Sayisal kolonda bu sayilar profilde zaten var. Metin kolonda deger
    listesinden (en fazla 50 seviye) sayiya cevrilerek bulunur; listesi
    olmayan (cok seviyeli) metin kolonu iki sinifli olamaz."""
    if not kp:
        return 0, 0
    if kp.get("tur") in profil_kural.SAYISAL_TURLER:
        return int(kp.get("tekil") or 0), int(kp.get("pozitif") or 0)
    liste = kp.get("degerler")
    if liste is None:
        return int(kp.get("tekil") or 0), 0
    sayi = pd.to_numeric(pd.Series([v for v, _n in liste], dtype=object),
                         errors="coerce")
    tekil = int(sayi.dropna().nunique())
    pozitif = int(sum(n for (v, n), x in zip(liste, sayi.tolist())
                      if x == x and x > 0))
    return tekil, pozitif


def _donem_listesi_profilden(kp):
    """Donem kolonunun normallestirilmis TEKIL degerleri (tam tablo).

    Donem adayinda profil isi listeyi zaten cikariyor. Aday listesi bos
    oldugu icin aday disi bir kolon secildiyse (kural o zaman
    uygulanmiyor) 50 seviyeye kadar deger listesinden kurulur; daha cok
    seviyeli ve donem bicimi tasimayan bir kolon donem olamaz."""
    if kp.get("donem_degerleri") is not None:
        return list(kp["donem_degerleri"])
    if kp.get("degerler") is not None:
        return profil_kural.donem_degerleri(kp["tur"],
                                            [v for v, _n in kp["degerler"]])
    raise AdimHatasi(
        "%s dönem kolonu olarak kullanılamaz: %s farklı değer taşıyor ve "
        "değerleri dönem biçiminde değil (202501, 2025-01 ya da tarih)."
        % (kp.get("ad"), _sayi(kp.get("tekil") or 0)))


def tanimlar_uygula(durum):
    """Tanimlari uygular ve hedefin tipini/dagilimini cikarir.

    NEDEN BURADA, PLANDA DEGIL: bu adimin ayri bir "plan" asamasi YOK.
    Form doldurulup onaylandiginda karar verilmis olur.

    METIN DONDURMEZ — yalnizca DIKKAT EDILMESI GEREKEN bir sey varsa
    yazar. Sonraki adimin (bolme) dayandigi `_donemler` burada
    hesaplanir."""
    m = durum["meta"]
    prof = _profil(durum)
    kol = profil_mod.kolonlar(prof)
    p = durum.get("profil") or {}

    # HEDEF: tekil deger sayisi ve pozitif orani PROFILDEN (tam tablo,
    # kesin). pd.to_numeric(hedef) karsiligi: sayisal kolonda profilin
    # kendi sayilari; metin kolonda deger listesi sayiya cevrilir.
    tekil, pozitif = _hedef_sayilari(kol.get(m["target"]))
    satir = int(prof.get("satir") or 0)
    if tekil <= 2:
        oran = 100.0 * float(pozitif) / satir if satir else 0.0
        p["hedef_tip"] = "binary"
        # Event rate hedef_ozet metninin ICINE gomulu; panelin metni geri
        # ayristirmasi gerekmesin diye AYRI sayisal alan olarak da yazilir.
        p["event_rate"] = round(oran, 2)
        # Oranin yaninda sayilar da: "%3,21 pozitif
        # (12.345 / 384.567)".
        p["hedef_pozitif"] = int(pozitif)
        p["hedef_ozet"] = ("İki sınıflı (0/1) · %%%s pozitif (%s / %s)"
                           % (_ond(oran, 2), _sayi(pozitif), _sayi(satir)))
    else:
        p["hedef_tip"] = "surekli"
        p["event_rate"] = None
        p["hedef_ozet"] = "Sürekli · %s farklı değer" % _sayi(tekil)

    # Donem araligi: VERI sekmesi min/maks donemi buradan okur.
    p.pop("donem_min", None)
    p.pop("donem_maks", None)
    p.pop("donem_adet", None)
    _kimlik_duplicate(durum, prof, p)
    durum["profil"] = p

    # VERI SETINDE HAZIR DURAN BOLME. Tablo zaten okunmusken araniyor;
    # ayri bir okuma maliyeti yok. Bulunursa bolme kartinda ucuncu bir
    # secenek olarak cikar - dayatma degil, secenek.
    durum.pop("_hazir_bolme", None)
    try:
        hazir = hazir_bolme_bul_profil(prof)
    except Exception:
        hazir = None
    if hazir:
        durum["_hazir_bolme"] = hazir
        # BOLME KOLONLARI MODELE GIRMEZ: "bu satir test" bilgisini
        # tasiyan bir kolon, hedefi dolayli olarak sizdirir ve modelin
        # basarisini olmadigi kadar yuksek gosterir. Otomatik surec
        # disina aliniyor; kullanici isterse isareti kaldirabilir
        # (kilitli DEGIL) ama neden isaretlendigini bolme kartinda
        # okuyor.
        mevcut = {str(k) for k in (durum.get("haric_kolonlar") or [])}
        durum["haric_kolonlar"] = sorted(mevcut | set(hazir["kolonlar"]))

    donem = m.get("donem")
    donem_not = "belirtilmedi"
    durum.pop("_donem_dusuruldu", None)
    if donem and donem in kol:
        # Bolmeyle AYNI normallestirme ve ZAMAN sirasi (bkz.
        # birlestirme.donem_degeri / donem_sirala). Degerler profilden.
        donemler = donem_sirala(_donem_listesi_profilden(kol[donem]))
        durum["_donemler"] = donemler
        if donemler:
            p["donem_min"] = donemler[0]
            p["donem_maks"] = donemler[-1]
            p["donem_adet"] = len(donemler)
        donem_not = "%s: %s farklı dönem" % (donem, _sayi(len(donemler)))

        # TEK DEGERLI DONEM KOLONU DONEM KOLONU DEGILDIR. Bir tek degeri
        # olan kolon ne zamansal bolme kurar, ne
        # stabilite olcer, ne de modele bilgi tasir - her satirda ayni
        # sabiti tekrar eder.
        #
        # Bu yuzden tanim DUSURULUYOR ve kolon ZORUNLU surec disi
        # oluyor. Sessiz yapilmiyor: _donem_dusuruldu kullaniciya
        # gosterilen uyariyi ve kilidin sebebini tasiyor.
        if len(donemler) < 2:
            durum["_donem_dusuruldu"] = donem
            m.pop("donem", None)
            durum["meta"] = m
            durum["_donemler"] = []
            donem_not = "%s: tek değer taşıdığı için dönem kolonu sayılmadı" % donem
            _donem_kolonunu_disla(durum, donem)
    else:
        durum["_donemler"] = []

    # SEGMENT DAGILIMI (satir sayisi): profilin deger listesinden, tam tablo.
    p.pop("segment_dagilim", None)
    p.pop("segment_adet", None)
    seg = m.get("segment")
    if seg and seg in kol:
        liste = (kol[seg] or {}).get("degerler") or []
        p["segment_dagilim"] = [[str(v), int(n)] for v, n in liste]
        p["segment_adet"] = len(liste) or int((kol[seg] or {}).get("tekil") or 0)

    # UYARILAR: sessiz gecilmesi pahaliya patlayacak olanlar. Geri kalan
    # bilgi sag paneldeki Veri seti kartinda duruyor.
    uyari = []
    if p.get("hedef_tip") == "surekli":
        uyari.append("Hedef değişken iki sınıflı (0/1) değil (%s). "
                     "Sınıflandırma adımları bu hedefle "
                     "çalışmayabilir." % p["hedef_ozet"])
    elif p.get("event_rate") is not None:
        oran = float(p["event_rate"])
        if oran < 1.0 or oran > 99.0:
            uyari.append("Hedefin pozitif oranı %%%s: sınıflar çok dengesiz."
                         % _ond(oran, 2))
    # UYARI SIRASI: once dusurme (olduysa), sonra "donem yok" hali.
    # Dusurulen kolonda m["donem"] artik BOS oldugu icin ikisi ayni
    # kosula duser; dusurmeyi ayri yazmak zorunlu, yoksa kullanici
    # sectigi kolonun nereye gittigini goremez.
    dusurulen = durum.get("_donem_dusuruldu")
    if dusurulen:
        uyari.append("%s dönem kolonu olarak seçildi ama tek değer "
                     "taşıyor. Her satırda aynı sabiti tekrar ettiği için "
                     "dönem kolonu sayılmadı ve süreç dışına alındı; "
                     "listede işareti kaldırılamaz. Bölme rastgele "
                     "kurulacak, stabilite ölçümü bu çalışmada "
                     "yapılamayacak." % dusurulen)
    elif not donem:
        uyari.append("Dönem kolonu verilmedi: zamansal bölme ve "
                     "stabilite ölçümü bu çalışmada yapılamaz.")
    tekrar = p.get("duplicate_kimlik")
    if tekrar:
        uyari.append("Kimlik kolonunda %s satır tekrar ediyor; aynı kayıt "
                     "birden fazla satırda görünüyor." % _sayi(int(tekrar)))
    return "\n\n".join(uyari)

# ===========================================================================
# SOZLUK TEYIDI  (bolme oncesi son kontrol)
# ===========================================================================
# NEDEN AYRI BIR ADIM
#   Bolme, sizinti sinirini ceken adimdir: o cizgiden sonra degisken
#   listesi ve sozluk tanimlari artik kolayca degistirilemez. Kullanici o
#   ana kadar sag paneldeki VERI & SOZLUK sekmesini hic acmamis olabilir;
#   bir kolonu surec disina almak ya da bir tanimi duzeltmek icin SON
#   firsat burasi. Adim bir sey HESAPLAMIYOR, bir ani KAYDEDIYOR: neyin,
#   ne zaman ve hangi listeyle teyit edildigini.
#
# NEDEN plan=None
#   Formun kendisi onaydir (bkz. akis_sohbet._adima_gir). Kart
#   "son kez gozden gecirin" diyor; ayrica ozet onayi sorulmaz.
# TEYIT KARTI SOHBETTE. Karar sohbette, sag panel yalnizca aciklama
# veriyor. Liste kartin icinde: aciklamalar duzenlenebilir, surec disi
# birakilacak kolonlar isaretlenebilir.
TEYIT_ACIKLAMASI = ("Değişken listesini ve sözlük tanımlarını son kez "
                    "gözden geçirin. Açıklamaları buradan düzenleyebilir, "
                    "süreç dışında bırakmak istediğiniz kolonları "
                    "işaretleyebilirsiniz.")


def _teyit_sayilari(durum):
    """(degisken, haric, tanimli).

    VERI SETI OKUNMAZ: kolon listesi profil adiminin biraktigi
    kolon ozetinden, tanimlar sozlugun CALISMA KOPYASINDAN gelir —
    kullanicinin bu oturumda ekledigi/duzelttigi tanimlar da sayilsin.

    "tanimli" = veri setinde olup sozlukte DOLU bir aciklamasi olan
    kolon. Hesap akis_panel.sozluk_kapsami'nda, TEK YERDE duruyor: ayni
    soru sag paneldeki kapsam satirinda, bu ozette ve aciklamasiz
    kolonlarin isaretlenmesinde soruluyor.

    ONEMLI: sozlukte SATIRI olup aciklamasi BOS olan kolon tanimli
    SAYILMAZ - kullanici icin "tanım yok" demek o kolonun ne oldugunu
    bilmemek demek; bos bir sozluk satiri bunu degistirmiyor."""
    from fe_agent import akis_panel
    p = durum.get("profil") or {}
    kolonlar, tanimli, _tanimsiz = akis_panel.sozluk_kapsami(durum)

    # 01.2.3.1'de cikarilan kolonlar degisken listesinde yok; surec disi
    # sayilmaz.
    haric = {str(k) for k in (durum.get("haric_kolonlar") or [])} \
        - cikarilan_kolonlar(durum)
    degisken = len(kolonlar) or int(p.get("kolon") or 0)
    sayi = len(tanimli) if kolonlar else int(p.get("eslesen") or 0)
    return degisken, len(haric), sayi


def tanimsiz_kolonlari_isaretle(durum):
    """Aciklamasi olmayan kolonlari SUREC DISI olarak isaretler.

    Varsayilan DUSUR, ama karar
    kullanicinin: kutuyu kaldirirsa kolon veri setinde kalir.

    BIR KEZ CALISIR. Kart her tazelendiginde yeniden isaretleseydi,
    kullanicinin kaldirdigi kutu bir sonraki cizimde geri gelirdi -
    yani kullanicinin karari sessizce geri alinirdi. Damga durumda
    duruyor, "Geri Dön" ile geri gelindiginde de tekrar basmaz.

    Doner: yeni isaretlenen kolon adlari (bos liste = degisiklik yok)."""
    if durum.get("_tanimsiz_haric_uygulandi"):
        return []
    from fe_agent import akis_panel
    kolonlar, _tanimli, tanimsiz = akis_panel.sozluk_kapsami(durum)
    if not kolonlar:
        return []          # kolon ozeti yok: isaretlenecek bir sey bilinmiyor

    # Hedef / kimlik / donem ASLA otomatik dusurulmez: bunlar modelleme
    # tanimlarinda secildi ve tanimlari zaten zorunlu tutuluyor.
    korunan = {v for v in (durum.get("meta") or {}).values() if v}
    mevcut = {str(k) for k in (durum.get("haric_kolonlar") or [])}
    # Tanimsiz Kolonlar adiminda karari verilmis kolon o kararla kalir.
    karar = durum.get("tanimsiz_karar") if isinstance(durum.get("tanimsiz_karar"), dict) else {}
    yeni = [a for a in tanimsiz if a not in mevcut and a not in korunan and a not in karar]
    if yeni:
        durum["haric_kolonlar"] = sorted(mevcut | set(yeni))
    durum["_tanimsiz_haric_uygulandi"] = True
    return yeni


TEK_DEGER_SEBEBI = ("Tüm veri setinde tek bir değer taşıyor; modele bilgi "
                    "katmaz, süreç dışı kalmak zorunda.")


def _tek_degerli_hesapla(durum, prof=None):
    """TUM VERI SETINDE tek degerli kolonlar; durum["_tek_degerli"]'ye yazar.

    Bos hucre ayri deger: nunique(dropna=False). Hedef / kimlik / donem
    rolundeki kolonlar listeye girmez (kendi kurallari var). Ayni veri
    seti icin bir kez hesaplanir. Doner: liste."""
    kaynak = [durum.get("veri_seti"), sozluk_kimligi(durum)]
    if durum.get("_tek_degerli_kaynak") == kaynak \
            and isinstance(durum.get("_tek_degerli"), list):
        return durum["_tek_degerli"]
    if prof is None:
        prof = _profil(durum)
    korunan = {str(v) for v in (durum.get("meta") or {}).values() if v}
    # tekil_bos_dahil = nunique(dropna=False): bos hucre ayri deger.
    tek = sorted(str(k["ad"]) for k in prof.get("kolonlar") or []
                 if int(k["tekil_bos_dahil"]) <= 1 and str(k["ad"]) not in korunan)
    durum["_tek_degerli"] = tek
    durum["_tek_degerli_kaynak"] = kaynak
    return tek


def tek_degerlileri_isaretle(durum):
    """TEK DEGERLI kolonlari SUREC DISI isaretler.

    BOS HUCRE AYRI BIR DEGERDIR: herhangi bir tek deger + bos hucre
    ("A" ve bos, 1 ve bos ...) iki deger sayilir, kolon tek degerli
    DEGILDIR. Tek degerli = butun satirlarda ayni
    deger ve hic bos yok, ya da butun satirlar bos. Bir bayrak kolonu (1 = var, bos = yok) tam da boyledir ve
    modele bilgi tasir. Bu yuzden nunique(dropna=False).

    Her cizimde uygulanir; kullanici kutuyu kaldiramaz. Hedef / kimlik /
    donem otomatik dusurulmez.

    Doner: yeni isaretlenen kolon adlari."""
    # KILITLI: her cizimde uygulanir; kullanici kutuyu
    # kaldiramaz.
    try:
        tek = _tek_degerli_hesapla(durum)
    except Exception:
        return []          # okunamadi: bir sonraki cizimde yeniden denenir
    mevcut = {str(k) for k in (durum.get("haric_kolonlar") or [])}
    yeni = [a for a in tek if a not in mevcut]
    if yeni:
        durum["haric_kolonlar"] = sorted(mevcut | set(yeni))
    return yeni


TIP_ONERI_SURUMU = 3
# Sayisal bir kolonun KOD oldugunu (kategorik modellenmesi gerektigini)
# gosteren ad parcalari. Yalnizca ad + az sayida tam sayi deger birlikte
# varsa kategorik onerilir; ad tek basina yetmez.
_KOD_AD_PARCALARI = {"KOD", "KODU", "CODE", "CD", "TIP", "TIPI", "TYPE",
                     "SEGMENT", "SEG", "SINIF", "CLASS", "GRUP", "GROUP",
                     "KATEGORI", "CAT", "IL", "ILCE", "SUBE", "BRANCH",
                     "SEKTOR", "SECTOR", "MESLEK", "STATU", "STATUS"}


def _ad_parcalari(ad):
    return {p for p in re.split(r"[^0-9A-Za-zÇĞİÖŞÜçğıöşü]+", str(ad).upper()) if p}


def _tip_onerisi(kp, kaynak_tip, ad):
    """Tek kolon icin (kod, sebep) ya da (None, None).

    KURALLAR (sirasiyla, ilk tutan kazanir):
      1. Sayisal ya da metin, tum degerler YYYYAA  -> donem_ym6
         (tip tarih, yazim korunur). Tekil sayisi 600'u (50 yil) asan
         kolon donem sayilmaz.
      2. Tum degerler YYYYAAGG                     -> donem_ymd8
      3. Metin, tum degerler sayi                  -> sayisal (virgul
         iceren degerde ondalik virgul yolu once denenir). Basinda sifir
         olan deger varsa KOD sayilir (00123), donusturulmez.
      4. Metin, tum degerler tarih (YYYY-AA-GG / GG.AA.YYYY) -> tarih
      5. Sayisal, adi kod/tip/segment gibi ve tam sayi, en fazla 50
         farkli deger                              -> kategorik
    Her kural TAM KOLONLA denetlenir: kp veri seti profilinin kolon
    kaydi; donusumlerin uygunlugu profil isinde tum tablodan kesin
    hesaplandi (tip_donusum.denetle ile ayni kural)."""
    if not kp or not kp.get("dolu"):
        return None, None
    tekil = int(kp.get("tekil") or 0)

    def tutar(kod):
        return bool(((kp.get("donusum") or {}).get(kod) or {}).get("uygun"))

    if kaynak_tip in ("sayısal", "kategorik") and 2 <= tekil <= 600 \
            and tutar("donem_ym6"):
        return "donem_ym6", "Değerlerin tamamı YYYYAA (yıl-ay) biçiminde"
    if kaynak_tip in ("sayısal", "kategorik") and tekil >= 2 \
            and tutar("donem_ymd8"):
        return "donem_ymd8", "Değerlerin tamamı YYYYAAGG (tarih) biçiminde"

    if kaynak_tip == "kategorik":
        kod_gibi = bool(kp.get("kod_gibi"))
        if not kod_gibi:
            virgul_var = bool(kp.get("virgul_var"))
            sira = (("sayisal_virgul", "sayisal_nokta") if virgul_var
                    else ("sayisal_nokta", "sayisal_virgul"))
            for kod in sira:
                if tutar(kod):
                    return kod, "Metin olarak okunmuş ama değerlerin tamamı sayı"
        for kod in ("tarih_ymd", "tarih_dmy"):
            if tutar(kod):
                return kod, "Metin olarak okunmuş ama değerlerin tamamı tarih"

    if kaynak_tip == "sayısal" and (_ad_parcalari(ad) & _KOD_AD_PARCALARI) \
            and 2 <= tekil <= tip_donusum.KATEGORI_SEVIYE_SINIRI:
        tam = bool(kp.get("hepsi_tam"))
        if tam and tutar("kategorik_metin"):
            return ("kategorik_metin",
                    "Adı kod/tip/segment bildiriyor ve %d farklı tam sayı değer "
                    "var; sayı olarak değil kategori olarak modellenmeli" % tekil)
    return None, None


def tip_onerilerini_uygula(durum):
    """TIP ONERILERI - TUM VERI SETI. Kurallar: _tip_onerisi. Ornek: 202501 tutan PERIOD
    icin tarih (donem) onerilir, deger 202501 kalir.

    Oneriler SECILI gelir ve kartta kirmizi satirla gosterilir;
    kullanici degistirirse satir sari olur. Oneri bir kez uygulanir
    (surum isaretiyle): kullanici "Değişmesin"e cekerse geri gelmez.
    Surec disi, hedef ve kimlik kolonlarina dokunulmaz; donem kolonuna
    yalnizca tarih onerilir.

    Oneri kurala dayanir, dil modeline degil: tipin cevabi verinin
    kendisinde; modelin tahmini yalnizca yanilma payi ekler.

    YALNIZCA DONEM KOLONU. Model
    degiskenlerinin tip karari SFA'da (sfa_karar.tip_onerisi). Donem
    kolonu model degiskeni degil, bolmenin anahtari; onun tarih (donem)
    isareti burada kalir. Surum 3'e gecen calismada daha once model
    degiskenlerine yazilmis tip secimleri temizlenir.
    Doner: {kolon: kod}."""
    if durum.get("_tip_oneri_surum") == TIP_ONERI_SURUMU:
        return {}
    haric = {str(k) for k in (durum.get("haric_kolonlar") or [])}
    secilen = {k: v for k, v in (durum.get("tip_donusum") or {}).items()
               if _tip_rolu(durum, str(k)) == "donem"}
    if secilen != dict(durum.get("tip_donusum") or {}):
        durum["tip_donusum"] = secilen
        _tip_ozetini_tazele(durum)
        durum["_tip_oneri"] = {k: v for k, v in (durum.get("_tip_oneri") or {}).items()
                               if k in secilen}
    try:
        kol = profil_mod.kolonlar(_profil(durum))
    except Exception:
        return {}           # okunamadi: sonraki cizimde yeniden denenir
    oneriler, sebepler = {}, {}
    for ad, kp in kol.items():
        if ad in haric or ad in secilen:
            continue
        rol = _tip_rolu(durum, ad)
        if rol != "donem":
            continue
        kaynak_tip = _kaynak_tipi(durum, ad) or ""
        if kaynak_tip not in ("sayısal", "kategorik"):
            continue
        try:
            kod, sebep = _tip_onerisi(kp, kaynak_tip, ad)
        except Exception:
            kod, sebep = None, None
        if not kod:
            continue
        if rol == "donem" and tip_donusum.hedef_tip(kod) != "tarih":
            continue
        oneriler[ad] = kod
        sebepler[ad] = sebep
    if oneriler:
        secilen.update(oneriler)
        durum["tip_donusum"] = secilen
        _tip_ozetini_tazele(durum)
    # Daha once uretilmis oneriler korunur (kart onlari da kirmizi gosterir).
    eski = dict(durum.get("_tip_oneri") or {})
    eski.update(oneriler)
    durum["_tip_oneri"] = eski
    eski_s = dict(durum.get("_tip_oneri_sebep") or {})
    eski_s.update(sebepler)
    durum["_tip_oneri_sebep"] = eski_s
    durum["_tip_oneri_surum"] = TIP_ONERI_SURUMU
    return oneriler


def teyit_ozeti(durum):
    """Kartin tek satirlik ozeti: '1.042 değişken · 2 süreç dışı · ...'.

    ACIK ISIM: kart disindan da cagriliyor. Sag panelde bir kolon surec
    disina alininca (/haric_kolonlar) kartin sayilari degisiyor; uc bu
    fonksiyonla tazesini donuyor ki kart eski sayiyi gostermesin."""
    degisken, haric, tanimli = _teyit_sayilari(durum)
    return "%s değişken · %s süreç dışı · %s tanımlı" % (
        _sayi(degisken), _sayi(haric), _sayi(tanimli))


def _tip_secenekleri(durum, kolonlar, ad, kaynak_tip):
    """Kolonun UYGULANABILIR donusumleri (tam kolon, rol kilidi dusulmus).

    Uygunluk veri seti profilinden (tip_donusum.secenekler ile ayni
    liste ve sira; yalnizca uygun olanlar)."""
    donusum = (kolonlar.get(ad) or {}).get("donusum") or {}
    cikti = []
    for kod in tip_donusum.ADAYLAR.get(kaynak_tip, []):
        if not (donusum.get(kod) or {}).get("uygun"):
            continue
        if _tip_kilidi(durum, ad, kod):
            continue
        cikti.append({"kod": kod, "hedef": tip_donusum.DONUSUMLER[kod]["hedef"],
                      "etiket": tip_donusum.DONUSUMLER[kod]["etiket"],
                      "uygun": True, "sebep": ""})
    return cikti


# Hedef / kimlik / donem kolonlarinin tipi MODELLEME TANIMLARI adiminda
# zaten denetlendi: hedef 0-1 olmak zorunda, kimlik tekil olmak zorunda,
# donem siralanabilir olmak zorunda. Burada tip degistirilirse o
# denetimler gecersizlesir ama kullaniciya hicbir sey soylenmez - hedefi
# "kategorik"e cevirmek event rate hesabini sessizce bozardi. Bu yuzden
# uc kolonun donusumleri kilitli gosteriliyor, sebebiyle birlikte.
# Surec disi kutusunun kilit sebebi (tip kilidinden AYRI metin: orada
# "yalnizca tarihe cevrilebilir" diyoruz, burada hic birakilamiyor).
ROL_KILIT_SEBEBI = {
    "target": "hedef değişken süreç dışı bırakılamaz",
    "id": "kimlik kolonu süreç dışı bırakılamaz",
    "donem": "dönem kolonu süreç dışı bırakılamaz",
    "segment": "segment kolonu süreç dışı bırakılamaz",
}

# Tek degerli donem kolonunun kilit sebebi. Yukaridakilerin TERSI yonde
# bir kilit: bu kolon surec disi birakilmak ZORUNDA, iceri alinamaz.
DONEM_TEK_DEGER_SEBEBI = (
    "dönem kolonu olarak seçildi ama tek değer taşıyor; her satırda aynı "
    "sabiti tekrar ettiği için modele bilgi katmaz ve süreç dışı bırakılır")


def _donem_kolonunu_disla(durum, kolon):
    """Tek degerli donem kolonunu ZORUNLU surec disi yapar.

    Uc is birden yapiyor:
      1. haric_kolonlar'a ekler (veri setinden duser),
      2. kullanicinin bu kolon icin sectigi tip donusumunu iptal eder -
         disarida kalan bir kolonu cevirmenin anlami yok ve donusum
         dogrulamasi adimi bosuna durdururdu,
      3. PLATFORMUN kendi eklettigi sozluk aciklamasini siler: surec
         disinda kalan bir kolon icin platformun yazdirdigi tanimi
         sozlukte birakmak, kullanilmayan bir degiskeni tarif eden
         bir satir demektir.

         YALNIZCA PLATFORMUN EKLEDIGI SILINIR (durum["_sozluge_eklenen"]
         listesi). Kullanicinin KENDI sozlugunde bastan duran tanima
         DOKUNULMAZ: orijinal sozluk platformun silecegi bir sey degil
         ve calisma kopyasindan silmek de kullanicinin verisini sessizce
         atmak olurdu.

    NORMAL AKISTA 3. MADDE HIC CALISMAZ: "tanimlar" adimi "sozluk_tanim"
    adimindan ONCE gelir, yani dusurme karari tanim yazilmadan once
    verilir. Madde, kullanici geri donup dönem kolonunu sonradan
    degistirdiginde devreye giriyor."""
    kolon = str(kolon or "").strip()
    if not kolon:
        return
    mevcut = {str(k) for k in (durum.get("haric_kolonlar") or [])}
    mevcut.add(kolon)
    durum["haric_kolonlar"] = sorted(mevcut)

    # Surec disi kolonun tip donusumu anlamsiz; secili kalirsa teyit
    # adimindaki dogrulama bosuna calisir ve takilirsa adimi durdurur.
    secilen = dict(durum.get("tip_donusum") or {})
    if secilen.pop(kolon, None) is not None:
        durum["tip_donusum"] = secilen

    eklenen = [str(k) for k in (durum.get("_sozluge_eklenen") or [])]
    if kolon in eklenen:
        try:
            from fe_agent import sozluk_calisma
            sozluk_calisma.tanim_yaz(durum, kolon, "")
        except Exception:
            pass
        durum["_sozluge_eklenen"] = [k for k in eklenen if k != kolon]


def _donem_tek_deger_mi(durum, ad):
    """Bu kolon, tek deger tasidigi icin dusurulen donem kolonu mu?"""
    return bool(durum.get("_donem_dusuruldu")) \
        and str(durum["_donem_dusuruldu"]) == str(ad)


def zorunlu_disi_kolonlar(durum):
    """SUREC DISINDA KALMAK ZORUNDA olan kolonlar (kilitli).

    Tek deger tasidigi icin dusurulen donem kolonu ve tek degerli kolonlar.
"""
    ad = str((durum or {}).get("_donem_dusuruldu") or "").strip()
    disi = {ad} if ad else set()
    # TEK DEGERLI KOLONLAR da zorunlu disi. Liste TUM VERI
    # SETI uzerinden hesaplaniyor (bkz. _tek_degerli_hesapla); bolme
    # henuz yapilmadi, parca bazli bakmak anlamsiz.
    disi |= {str(k) for k in ((durum or {}).get("_tek_degerli") or [])}
    return disi


def platform_disi_kolonlar(durum):
    """Platformun KENDI surec disi biraktiklari.

    zorunlu_disi_kolonlar'a EK OLARAK veri setinde hazir duran bolme
    kolonlarini da kapsar. Fark: bunlar KILITLI DEGIL - kullanici
    isterse isareti kaldirabilir. O adim kullanicinin
    teyit kartinda isareti kaldirmasindan ONCE calisiyor, dolayisiyla
    burada eklemek kullanicinin kararini ezmiyor."""
    disi = set(zorunlu_disi_kolonlar(durum))
    hazir = (durum or {}).get("_hazir_bolme")
    if isinstance(hazir, dict):
        disi |= {str(k) for k in (hazir.get("kolonlar") or [])}
    return disi

TIP_KILIT_SEBEBI = {
    "target": "hedef değişken - tipi {kolon_rolleri} adımında belirlendi",
    "id": "kimlik kolonu - tipi {kolon_rolleri} adımında belirlendi",
    "donem": "dönem kolonu - yalnızca tarihe çevrilebilir",
    "segment": "segment kolonu - tipi {kolon_rolleri} adımında belirlendi",
}


def _tip_rolu(durum, ad):
    """Kolonun modelleme rolu ("target"/"id"/"donem"/"segment") ya da None."""
    m = durum.get("meta") or {}
    for rol in ("target", "id", "donem", "segment"):
        if m.get(rol) and str(m[rol]) == ad:
            return rol
    return None


def _tip_kilidi(durum, ad, kod):
    """Rol yuzunden kilitliyse sebep, degilse None.

    Donem kolonunda TARIHE cevirmek mesru ve sik gereken bir islem
    (202401 gibi sayisal donemler); kategorige cevirmek bolmeyi
    bozacagi icin kapali."""
    rol = _tip_rolu(durum, ad)
    if not rol:
        return None
    if rol == "donem" and tip_donusum.hedef_tip(kod) == "tarih":
        return None
    return TIP_KILIT_SEBEBI[rol].replace(
        "{kolon_rolleri}", akis_atif.adim("tanimlar", durum))


def teyit_satirlari(durum, teklif=True):
    """Teyit kartindaki degisken listesi: ad, tip, tanim, surec disi mi,
    tip donusum secenekleri ve secilmis donusum. teklif=False: tip donusum
    teklifleri kurulmaz, veri okunmaz (gecilmis adimin salt okunur karti;
    secilen donusumun etiketi satirda durur).

    ACIK ISIM: karar verildikten sonra (bir kolon surec disina alinip
    tanimi duzeltilince) kartin tazelenmesi gerekiyor."""
    from fe_agent import akis_panel
    tablo = akis_panel.feature_tablo(durum)
    haric = set(durum.get("haric_kolonlar") or [])
    tek_degerli = set(durum.get("_tek_degerli") or [])
    tip_oneri = durum.get("_tip_oneri") or {}
    # Sozluk tanimlari adiminda MODEL ONERISIYLE eklenen tanimlar.
    tanim_oneri = {k: str(v.get("oneri") or "")
                   for k, v in (durum.get("_tanim_kararlari") or {}).items()
                   if isinstance(v, dict) and v.get("islem") == "ekle"
                   and v.get("oneri")}
    # Tanim kontrolunde UYGULANAN model duzeltmeleri de model onerisidir.
    for k, v in _onceki_duzeltmeler(durum).items():
        if isinstance(v, dict) and v.get("islem") == "uygula" and v.get("oneri"):
            tanim_oneri[k] = str(v["oneri"])
    secilen = durum.get("tip_donusum") or {}
    # TAM TABLO: secenekler ornekle degil tam kolonla
    # hesaplaniyor; uygulanamayan secenek listede HIC gorunmuyor.
    tam = None
    if teklif:
        try:
            tam = profil_mod.kolonlar(_profil(durum))
        except Exception:
            tam = None
    # Orijinal sozluk tanimlari: kullanici bir tanimi degistirdiyse satir
    # sari gosterilir (bkz. app.js oneriVurgusu).
    # Kaynak: AMP_SOZLUK'ün secim anindaki aciklamasi (ILK_ACIKLAMA);
    # kullanicinin sozlugu secimden sonra okunmaz. Eski calismada kolon
    # yoksa orijinal sozluk.
    try:
        ilk = sozluk_calisma.ilk_sozluk_df(durum)
        orijinal = _tanim_haritasi(ilk if ilk is not None
                                   else sozluk_orijinal_oku(durum))
    except Exception:
        orijinal = {}
    # Yeni ad verilmis kolonun ilk aciklamasi ESKI adiyla durur.
    eski_ad = {str(y): str(e) for e, y in (durum.get("_amp_yeniden_ad") or {}).items()}
    # 01.2.4.4'te onaylanan YENI AD: liste kaydedilene (AMP_VERISETI
    # yazilana) kadar kolonlar eski adla durur; kart yeni adi gosterir,
    # kararlar (tanim, surec disi, tip) eski adla gider. Kayittan sonra
    # kolon zaten yeni adla gelir, eski ad eski_ad'dan.
    yeni_ad = akis_panel._uygulanacak_adlar(
        durum, [str(r.get("feature") or "") for r in tablo.get("satirlar") or []])
    satirlar = []
    for r in tablo.get("satirlar") or []:
        ad = str(r.get("feature") or "")
        # Secilmis donusum varsa gosterilen tip ZATEN hedef tip olmali
        # (_tip_ozetini_tazele bunu kolon_ozet'e de yaziyor, ama tablo
        # baska bir kaynaktan gelirse diye burada da garanti ediliyor.)
        kod = secilen.get(ad) or ""
        kaynak_tip = _kaynak_tipi(durum, ad) or (r.get("tip") or "")
        tip = (tip_donusum.hedef_tip(kod) or kaynak_tip) if kod else kaynak_tip
        donusumler = []
        if tam is not None and ad in tam:
            # Teklifler daima ORIJINAL tip uzerinden uretilir: secim
            # henuz veriye islenmedi, kolon hala kaynak tipinde duruyor.
            donusumler = _tip_secenekleri(durum, tam, ad, kaynak_tip)
        satirlar.append({
            "kolon": ad,
            "yeni_ad": yeni_ad.get(ad, ""),
            "eski_ad": eski_ad.get(ad, ""),
            "tip": tip,
            "kaynak_tip": kaynak_tip,
            "tanim": r.get("tanim") or "",
            # NULL ORANI KARARIN YANINDA: kullanici surec disi birakma
            # karari verirken cogu zaman tam da bu sayiya bakiyor
            # ("%98 boş kolonu zaten almayayım"). Sag panele bakip
            # geri donmek gerekmesin diye karar satirinda, kutunun
            # hemen solunda duruyor. 0-1 araligindaki oran; bicimleme
            # on yuzde.
            "null_oran": r.get("null_oran"),
            # "disi": isaretli ise kolon SUREC DISI. Dogrulama kartinda
            # kutu "sozluge ekle" demektir; burada tam tersi karar.
            "disi": ad in haric,
            # SUREC DISI BIRAKILAMAZ: hedef / kimlik / donem modelleme
            # tanimlarinda secildi.
            # KILIT IKI YONLU: rol kolonlari (hedef/kimlik/donem) DISARI
            # cikarilamaz; tek degerli oldugu icin dusurulen donem
            # kolonu ise ICERI alinamaz. Ikisi de "kutuya dokunma"
            # demek, sebepleri farkli - ipucunda yazan sebep de farkli.
            "disi_kilitli": bool(_tip_rolu(durum, ad))
                            or _donem_tek_deger_mi(durum, ad)
                            or ad in tek_degerli,
            "disi_kilit_sebebi": (
                DONEM_TEK_DEGER_SEBEBI if _donem_tek_deger_mi(durum, ad)
                else TEK_DEGER_SEBEBI if ad in tek_degerli
                else ROL_KILIT_SEBEBI.get(_tip_rolu(durum, ad), "")),
            # Neden isaretli geldigi (kilitli degil, kaldirilabilir).
            "disi_sebebi": "",
            # SISTEM ONERISI: kart satiri oneriyle ayniysa kirmizi,
            # kullanici degistirdiyse sari gosterir.
            "oneri_tip": tip_oneri.get(ad, ""),
            "oneri_tip_sebebi": (durum.get("_tip_oneri_sebep") or {}).get(ad, ""),
            "oneri_tanim": tanim_oneri.get(ad, ""),
            "tanim_orijinal": (orijinal.get(ad.upper())
                               or orijinal.get(eski_ad.get(ad, ad).upper())
                               or ("", ""))[0],
            "donusum": kod,
            # Kilitli (gecmisten cizilen) kartta acilir liste yok; orada
            # secimin ETIKETI yaziyor. Etiket satirda durmazsa, teklif
            # listesi saklanmadigi icin geri gelemezdi.
            "donusum_etiket": ((tip_donusum.DONUSUMLER.get(kod) or {})
                               .get("etiket", "") if kod else ""),
            "donusumler": donusumler,
        })
        if not teklif:
            satirlar[-1].pop("donusumler", None)
    return satirlar, bool(tablo.get("duzenlenebilir"))


def teyit_kartini_tazele(durum, kolon=None, tanim=None):
    """ACIK teyit kartinin govdesini durumdaki son kararlarla tazeler.

    NEDEN GEREKLI
      Kartin govdesi durum["_secim_alani"]'nda duruyor ve /durum onu
      OLDUGU GIBI donuyor. Ama karttaki uc karar - tip degisikligi,
      surec disi isareti, sozluk tanimi - kendi uclarindan geliyor.

    NEDEN KART BASTAN URETILMIYOR
      _teyit_karti her cagrildiginda 1.042 kolon icin alti donusum
      deniyor. Her onay kutusu tiklamasinda bunu yapmak kartin
      kendisini kullanilmaz hale getirirdi. Burada yalnizca DEGISEN
      alanlar yerinde yamaniyor; donusum TEKLIFLERI (secenek listesi)
      degismedigi icin ellenmiyor."""
    alan = durum.get("_secim_alani")
    if not isinstance(alan, dict) or alan.get("tip") != "teyit":
        return
    dg = alan.get("degiskenler")
    if not isinstance(dg, dict):
        return
    haric = {str(k) for k in (durum.get("haric_kolonlar") or [])}
    secilen = durum.get("tip_donusum") or {}
    hedef = None if kolon is None else str(kolon).strip()
    for s in dg.get("satirlar") or []:
        if not isinstance(s, dict):
            continue
        ad = str(s.get("kolon") or "")
        s["disi"] = ad in haric
        kod = secilen.get(ad) or ""
        s["donusum"] = kod
        s["donusum_etiket"] = ((tip_donusum.DONUSUMLER.get(kod) or {})
                               .get("etiket", "") if kod else "")
        s["tip"] = ((tip_donusum.hedef_tip(kod) or s.get("kaynak_tip") or "")
                    if kod else (s.get("kaynak_tip") or s.get("tip") or ""))
        if hedef and ad == hedef and tanim is not None:
            s["tanim"] = str(tanim)
    alan["ozet"] = teyit_ozeti(durum)


# ---------------------------------------------------------------------------
# EXCEL CIKTISI  -  degisken listesi
# ---------------------------------------------------------------------------
# NEDEN VAR
#   Sozluk teyidi kaydedildikten sonra elde 1.042 satirlik, uzerinde
#   calisilmis bir liste kaliyor: hangi kolon hangi tipte, sozlukte ne
#   yaziyor, hangisi surec disi. Bu liste yalnizca ekranda kalmamali -
#   kullanici onu ekibe gonderiyor, modelleme dokumanina ekliyor,
#   uzerinde offline calisiyor.
#
# IKI AYRI GORUNUM, TEK URETICI
#   Sohbetteki karar tablosu DORT kolon (Degisken, Tip, Sozluk Tanimi,
#   Surec Disi; tip degisikligi ve null orani SFA'da goruluyor); sag panel yalnizca UC kolon gosteriyor
#   (orada karar yok, aciklama var). Indirilen dosya da bakilan yerle
#   ayni olmali; aksi halde "ekranda gordugum tablo bu degil" denir.
TEYIT_EXCEL_ADI = "degisken_listesi.xlsx"
SOZLUK_EXCEL_ADI = "degisken_sozlugu.xlsx"

# YENI AD: AMP_VERISETI'ndeki adi (01.2.4.4 Kolon Adlari'nda degistiyse yeni
# ad, degismediyse ayni ad); "Değişken" kolonu ilk (eski) ad kalir.
TEYIT_EXCEL_KOLONLARI = ["Değişken", "Yeni Ad", "Tip", "Sözlük Tanımı", "Süreç Dışı"]
SOZLUK_EXCEL_KOLONLARI = ["Değişken", "Yeni Ad", "Tip", "Sözlük Tanımı"]

# Excel'de "evet/hayır" okunur; True/False Turkce bir tabloda yabanci.
_DISI_METNI = {True: "evet", False: "hayır"}


def _excel_satirlari(durum, genis):
    """(kolonlar, satirlar, yuzde_sutunlari) - genis=True ise karar
    tablosu, False ise sag panelin uc kolonu."""
    from fe_agent import akis_panel
    satirlar, _duzenlenebilir = teyit_satirlari(durum)
    yeni = akis_panel._uygulanacak_adlar(durum, [str(s["kolon"]) for s in satirlar])
    ad = lambda s: yeni.get(str(s["kolon"])) or s["kolon"]
    if not genis:
        return (list(SOZLUK_EXCEL_KOLONLARI),
                [[s["kolon"], ad(s), s["tip"], s["tanim"]] for s in satirlar],
                ())
    govde = [[s["kolon"], ad(s), s["tip"], s["tanim"], _DISI_METNI[bool(s.get("disi"))]]
             for s in satirlar]
    return list(TEYIT_EXCEL_KOLONLARI), govde, ()


def teyit_excel(durum, genis=True):
    """Degisken listesini .xlsx olarak uretir; bayt dizisi doner.

    genis=True  : sohbetteki karar tablosunun aynisi (dort kolon)
    genis=False : sag paneldeki aciklama tablosu (uc kolon)"""
    kolonlar, satirlar, yuzde = _excel_satirlari(durum, genis)
    return xlsx_yaz.tablo_xlsx(
        kolonlar, satirlar,
        sayfa_adi="Değişkenler" if genis else "Değişken Sözlüğü",
        yuzde_sutunlari=yuzde)


def teyit_excel_suzulmus(durum, adlar, genis=True):
    """Iki sayfali .xlsx: "Tümü" (teyit_excel ile ayni satirlar) ve
    "Filtrelenmiş" (panelde arama/suzme/siralamadan sonra gorunen
    degiskenler, ekrandaki sirayla). Listede olmayan ad atlanir."""
    kolonlar, satirlar, _yuzde = _excel_satirlari(durum, genis)
    yer = {}
    for r in satirlar:
        yer.setdefault(str(r[0]), r)
    suzulmus = [yer[str(a)] for a in (adlar or []) if str(a) in yer]
    return xlsx_yaz.sayfalar_xlsx([("Tümü", kolonlar, satirlar),
                                   ("Filtrelenmiş", kolonlar, suzulmus)])


def amp_klasor_adi(durum):
    """Calismanin kayit klasoru: "v3".

    SADE KAYIT.

        PROJE_HAFIZASI/v3/AMP_SOZLUK.parquet   (Flow'da dataset yoksa)
        PROJE_HAFIZASI/v3/sozluk_calisma.parquet
        PROJE_HAFIZASI/v3/profil.json

    Klasor adi "Çalışmalarım" listesindeki numarayla ayni.

    ESKI KAYITLAR: durumda _amp_klasor dolu olan calisma AMP/<_amp_klasor>/
    altina yazmaya devam eder."""
    eski = (durum or {}).get("_amp_klasor") if isinstance(durum, dict) else None
    if eski:
        return "%s/%s" % (AMP_KLASOR, eski)
    return re.sub(r"[^A-Za-z0-9_-]", "",
                  str((durum or {}).get("_oturum_id") or "")) or "calisma"


def _amp_yolu(durum, ad):
    """PROJE_HAFIZASI icinde calismanin kendi klasorunde dosya yolu."""
    return "/%s/%s.parquet" % (amp_klasor_adi(durum), ad)


def amp_ciktilarini_yaz(durum):
    """AMP_VERISETI ve AMP_SOZLUK'ü YAZAR. Doner: {"veri":..., "sozluk":...}

    Her deger: {"ad", "dataset", "dosya"} - "dataset" doluysa akista o
    adla bir veri seti var ve oraya yazildi; degilse "dosya" PROJE
    HAFIZASI icindeki Parquet yolu (yalnizca sozluk ve "yerel" motor).

    SPARK: AMP_VERISETI'ni
    kumede compute_AMP_VERISETI recipe'i yazar (amp_spark); recipe'i ve
    veri setini webapp kurar. Sonraki fazlar bu veri setini okur.

    NE ZAMAN: sozluk teyidi KAYDEDILDIGINDE. O an tablo son halini
    aliyor - tip donusumleri secildi, tanimlar yazildi, surec disi
    karari verildi. Daha once yazmak yarim bir tablo kaydetmek olurdu.

    KAYNAK TABLOYA DOKUNULMAZ: AMP_VERISETI platformun KENDI kopyasi;
    Mod A ve B'de kullanicinin orijinal tablosu oldugu gibi kalir."""
    sonuc = {}
    oz = amp_mod.amp_yaz(durum, _profil(durum))
    onbellek_temizle()
    sonuc["veri"] = _amp_veri_kaydi(oz)
    # UPDT VERI asamasi (bkz. akis_faz02.UPDT_ASAMALARI): teyit sonu.
    durum["updt_asama"] = "01.3"
    esleme = oz.get("yeniden_ad") or {}
    # Sozluk tablosu kolon ozeti yeni adlara cevrilmeden ONCE kurulur:
    # tanim ve kategori calisma kopyasinda eski adla duruyor.
    try:
        tablo, hata = _amp_sozluk_tablosu(durum, esleme, oz.get("kolon")), ""
    except Exception as e:
        tablo, hata = None, str(e)[:300]
    _yeniden_ad_isle(durum, esleme)
    # Tablo _SPLIT'siz yeniden yazildi: onceki bolme artik gecersiz.
    b = durum.get("bolme") or {}
    for k in BOLME_KALICI_ALANLARI:
        b.pop(k, None)
    durum["bolme"] = b
    return _amp_sozluk_ve_kayit(durum, sonuc, tablo, hata)


def _yeniden_ad_isle(durum, esleme):
    """UPDT veride uygulanan kolon adlari: durumda saklanir ve sag
    paneldeki kolon ozeti yeni adlara cevrilir (eski ad korunur). Eski ad
    UPDT sozlugun ESKI_AD kolonunda; ayri bir esleme tablosu yazilmaz."""
    durum["_amp_yeniden_ad"] = dict(esleme or {})
    p = durum.get("profil") or {}
    for satir in p.get("kolon_ozet") or []:
        ad = satir.get("eski_ad") or satir.get("ad")
        if ad in esleme:
            satir["eski_ad"] = ad
            satir["ad"] = esleme[ad]


def _yeniden_ad_geri_al(durum):
    """AMP silinince kolon ozeti kaynak tablonun adlarina doner."""
    for satir in (durum.get("profil") or {}).get("kolon_ozet") or []:
        if satir.get("eski_ad"):
            satir["ad"] = satir.pop("eski_ad")
    durum.pop("_amp_yeniden_ad", None)


def _amp_veri_kaydi(oz):
    """amp_yaz / amp_bolme_yaz sonucundan durum["amp_cikti"]["veri"]."""
    return {"ad": oz.get("dataset") or AMP_VERI_ADI, "dataset": oz.get("dataset"),
            "dosya": oz.get("dosya"), "taban": oz.get("taban"),
            "motor": oz.get("motor"),
            # UPDT VERI: teyit istegi ve kaynagi (BAZ veri); bolme UPDT'yi
            # Spark'ta BAZ'dan bu istekle yeniden kurar.
            "istek": oz.get("istek"), "kaynak": oz.get("kaynak"),
            "bolme_tarif": oz.get("bolme_tarif"),
            "satir": int(oz.get("satir") or 0), "kolon": int(oz.get("kolon") or 0),
            "dusen_kolon": len(oz.get("dusen") or []),
            # Tabloya yazilmayan kolonlarin adlari (kayit mesajinda
            # 01.2.3.1'de cikarilan ve 01.3'te surec disi ayri yazilir).
            "dusen_adlar": [str(k) for k in oz.get("dusen") or []]}


def _amp_sozluk_tablosu(durum, esleme, veri_kolon=None):
    """AMP_SOZLUK tablosu: AMP_VERISETI'ndeki kolonlarin BIREBIR aynisi
    (ayni adlar, ayni sira) ve aciklamalari. AMP_VERISETI'nden dusen
    surec disi kolonlar sozlukte de yer almaz. Kolon ozeti eski adlardayken
    cagrilir; yeniden adlandirma en son uygulanir.

    veri_kolon: AMP_VERISETI'nin kolon sayisi (biliniyorsa); tutmazsa
    AdimHatasi."""
    t_satirlar, _d = teyit_satirlari(durum)
    dusen = set(amp_mod.dusen_kolonlar(durum, [r_["kolon"] for r_ in t_satirlar]))
    t_satirlar = [r_ for r_ in t_satirlar if str(r_["kolon"]) not in dusen]
    satirlar = [[r_["kolon"], r_["tip"],
                 _DISI_METNI[bool(r_.get("kaynak_tip") and r_.get("tip") != r_.get("kaynak_tip"))],
                 r_["tanim"], r_.get("null_oran"), _DISI_METNI[bool(r_.get("disi"))]]
                for r_ in t_satirlar]
    tablo = pd.DataFrame(satirlar, columns=list(AMP_SOZLUK_KOLONLARI[:6]))
    from fe_agent import akis_panel
    harita, _kat, _adet, _kopya = akis_panel._sozluk_kayitlari(durum)
    tablo["KATEGORI"] = [
        ("" if (harita.get(str(k)) or (None, ""))[1] == sozluk_calisma.KATEGORISIZ
         else (harita.get(str(k)) or (None, ""))[1]) for k in tablo["DEGISKEN"]]
    # ESKI AD, DUZENLEME ONCESI ACIKLAMA VE ANLAM KARTI: Aciklama Duzenleme
    # onaylanmadiysa (ya da kontrol atlandiysa) orijinal = ACIKLAMA, kart bos.
    onay = aciklama_onayi(durum)
    tablo["ESKI_AD"] = tablo["DEGISKEN"].astype(str)
    tablo["ACIKLAMA_ORIJINAL"] = [
        (onay[str(k)].get("orijinal") or "") if str(k) in onay else a
        for k, a in zip(tablo["DEGISKEN"], tablo["ACIKLAMA"])]
    for alan, kolon in AMP_KART_KOLONLARI:
        tablo[kolon] = [str(((onay.get(str(k)) or {}).get("kart") or {}).get(alan) or "")
                        for k in tablo["DEGISKEN"]]
    tablo["EK_BILGI"] = [str((onay.get(str(k)) or {}).get("ek") or "") for k in tablo["DEGISKEN"]]
    # AILE: adi yalniz sayilarla ayrilan kolonlarin ortak anahtari (yeni
    # adlarla; ailesi tek kolon olan bos).
    aile_ad = {str(k): aciklama_mod.aile_anahtari(esleme.get(str(k), str(k)) if esleme else str(k))
               for k in tablo["DEGISKEN"]}
    boy = Counter(aile_ad.values())
    tablo["AILE"] = [aile_ad[str(k)] if boy[aile_ad[str(k)]] > 1 else "" for k in tablo["DEGISKEN"]]
    ao = durum.get("aciklama_onay") if isinstance(durum.get("aciklama_onay"), dict) else {}
    tablo["ONAY_KULLANICI"] = [str(ao.get("kullanici") or "") if str(k) in onay else ""
                               for k in tablo["DEGISKEN"]]
    tablo["ONAY_ZAMANI"] = [str(ao.get("tarih") or "") if str(k) in onay else ""
                            for k in tablo["DEGISKEN"]]
    tablo = tablo[list(AMP_SOZLUK_KOLONLARI)]
    if esleme:
        tablo["DEGISKEN"] = [esleme.get(str(k), k) for k in tablo["DEGISKEN"]]
    if veri_kolon is not None and int(veri_kolon) != len(tablo):
        raise AdimHatasi(
            "UPDT sözlük ile UPDT veri eşleşmedi: veri setinde %s kolon, "
            "sözlükte %s satır var." % (_sayi(veri_kolon), _sayi(len(tablo))))
    return tablo


SPLIT_ACIKLAMA = ("Kaydın örneklem seti (01.4 bölmesi): train Train (MS), val Test "
                  "(OOS), test ya da oot Validasyon (OOT); hiçbir sete girmeyen "
                  "kayıtta disarida. Örneklem ve Doğrulama Tasarımı adımında "
                  "platform tarafından eklenir; model değişkeni değildir.")


def _amp_sozluk_split_ekle(durum):
    """Bolme AMP_VERISETI'ne _SPLIT kolonunu ekledi: AMP_SOZLUK'e da ayni
    satir girer (onceki _SPLIT satiri degistirilir). Doner: not metni
    ("" ise sorun yok)."""
    yol = sozluk_calisma.amp_sozluk_yolu((durum or {}).get("_oturum_id"))
    try:
        tablo = sozluk_calisma._oku_yoldan(yol) if yol else None
    except Exception:
        tablo = None
    if tablo is None:
        return ("AMP_SOZLUK okunamadı; %s satırı sözlüğe eklenemedi." % SPLIT_KOLON)
    tablo = tablo[tablo["DEGISKEN"].astype(str) != SPLIT_KOLON]
    satir = {"DEGISKEN": SPLIT_KOLON, "TIP": "kategorik",
             "TIP_DEGISIKLIGI": _DISI_METNI[False], "ACIKLAMA": SPLIT_ACIKLAMA,
             "NULL_ORANI": 0.0, "SUREC_DISI": _DISI_METNI[True], "KATEGORI": "",
             "ESKI_AD": SPLIT_KOLON, "ACIKLAMA_ORIJINAL": SPLIT_ACIKLAMA}
    # Eski calismanin AMP_SOZLUK'ü yeni kolonlari tasimayabilir: satir
    # tablonun kendi kolonlarina gore kurulur.
    tablo = pd.concat([tablo, pd.DataFrame([satir]).reindex(columns=list(tablo.columns),
                                                             fill_value="")],
                      ignore_index=True)
    yeni_yol = sozluk_calisma.amp_sozluk_yaz(durum, tablo)
    if not yeni_yol:
        return ("Sözlük yazılamadı; %s satırı sözlüğe eklenemedi." % SPLIT_KOLON)
    sozluk_kayit = (durum.get("amp_cikti") or {}).get("sozluk")
    if isinstance(sozluk_kayit, dict):
        sozluk_kayit["satir"] = int(len(tablo))
    hata = amp_mod.updt_sozluk_yayinla(durum)
    return ("UPDT sözlük güncellenemedi (%s)." % hata) if hata else ""


def _amp_sozluk_ve_kayit(durum, sonuc, tablo, hata=""):
    """AMP_SOZLUK'ü CALISMA KLASORUNE yazar ve durumu kaydeder.

    Bundan sonra sozlugun TEK kaynagi AMP_SOZLUK'tür:
    okuma da yazma da (sag paneldeki tanim / kategori duzenlemeleri) bu
    dosyaya gider (bkz. sozluk_calisma.kopya_yolu). Kategori de tasinir."""
    if tablo is None:
        sonuc["sozluk"] = {"ad": AMP_SOZLUK_ADI, "dataset": None,
                           "dosya": None, "hata": hata or "sözlük tablosu kurulamadı"}
    else:
        yol = sozluk_calisma.amp_sozluk_yaz(durum, tablo)
        sonuc["sozluk"] = {"ad": AMP_SOZLUK_ADI, "dataset": None,
                           "dosya": yol, "satir": int(len(tablo))}
        if not yol:
            sonuc["sozluk"]["hata"] = "çalışma klasörüne yazılamadı"
        else:
            # UPDT SOZLUK: sozlugun bu andaki hali Flow'daki veri setine.
            durum.pop("_updt_sozluk_imza", None)
            yhata = amp_mod.updt_sozluk_yayinla(durum)
            if yhata:
                sonuc["sozluk"]["hata"] = yhata
            else:
                sonuc["sozluk"].update(ad=amp_mod.updt_sozluk_adi(durum),
                                       dataset=amp_mod.updt_sozluk_adi(durum))

    sonuc["klasor"] = amp_klasor_adi(durum)
    durum["amp_cikti"] = sonuc
    return sonuc


# Teyitten SONRA uretilen durum alanlari: AMP silinince hepsi gecersiz.
_AMP_SONRASI = ("sfa", "stabilite", "baz", "ogrenilen_donusum", "plan",
                "hipotez", "uretilen", "kod_bloklari", "kalite", "secim",
                "secim_tablo", "model", "katalog")


def _amp_klasoru():
    from fe_agent.akis_durum import _folder
    return _folder()


def amp_gecersiz_kil(durum):
    """Degisken Kontrolu'ne (teyit) ya da oncesine donuldu.

    AMP_VERISETI
    ve AMP_SOZLUK silinir, teyitten sonra uretilen butun sonuclar (bolme,
    profil teshisi, SFA, stabilite, baz set ve sonrasi) sifirlanir. Adimlar
    yeniden onaylandikca AMP yeniden yazilir ve akis oradan devam eder.
    Kullanicinin kaynak tablosuna ve sozlugune dokunulmaz.

    Doner: kullaniciya yazilacak tek satir ("" = silinecek bir sey yoktu)."""
    kayit = (durum.get("amp_cikti") or {}).get("veri") or {}
    if not durum.get("amp_cikti"):
        return ""
    _yeniden_ad_geri_al(durum)
    # Dosyalar: pandas yolunda AMP_VERISETI klasorde; AMP_SOZLUK her zaman.
    if kayit.get("dosya"):
        try:
            _amp_klasoru().delete_path(kayit["dosya"])
        except Exception:
            pass
    sozluk_calisma.amp_sozluk_sil(durum.get("_oturum_id"))
    ai = (durum.get("sfa") or {}).get("ai_is")
    if ai:
        try:
            from fe_agent import sfa_karar
            sfa_karar.ai_durdur(ai)
        except Exception:
            pass
    taze = yeni_durum()
    for anahtar in _AMP_SONRASI:
        durum[anahtar] = taze.get(anahtar, {})
    for anahtar in ("amp_cikti", "_aralik_ai", "donusum_plani", "_dusurulecek",
                    "updt_asama"):
        durum.pop(anahtar, None)
    p = durum.get("profil") or {}
    for anahtar in ("profil_teshis", "profil_dataset", "eksik_ilk20", "null_ozet"):
        p.pop(anahtar, None)
    b = durum.get("bolme") or {}
    for anahtar in tuple(BOLME_KALICI_ALANLARI) + ("test_donemleri",):
        b.pop(anahtar, None)
    durum["haric_kolonlar"] = [k for k in (durum.get("haric_kolonlar") or [])
                               if k != SPLIT_KOLON]
    try:
        from fe_agent import validasyon
        validasyon.temizle(durum)
    except Exception:
        pass
    durum.pop("_updt_sozluk_imza", None)
    onbellek_temizle()
    if kayit.get("dataset") and kayit.get("istek") is not None:
        return ("Bu adımdan sonraki bütün sonuçlar sıfırlandı; UPDT veri bu adım "
                "yeniden onaylanınca baz veriden yeniden yazılır.")
    return ("AMP_VERISETI ve AMP_SOZLUK silindi; bu adımdan sonraki bütün "
            "sonuçlar yeniden oluşturulacak.")


def amp_nerede(kayit):
    """Tek satirlik "nereye yazildi" metni; kayit yoksa None."""
    if not isinstance(kayit, dict):
        return None
    if kayit.get("dataset"):
        return "%s veri seti" % kayit["dataset"]
    if kayit.get("dosya"):
        return hafiza_goster(kayit["dosya"])
    return "yazılamadı (%s)" % (kayit.get("hata") or "bilinmeyen hata")


def teyit_kaydedildi_mi(durum):
    """Sozluk teyidi KAYDEDILDI mi? Excel indirme bu kapiya bagli:
    kaydedilmemis bir listeyi indirmek, kullanicinin henuz vermedigi
    karari dosyaya yazmak olurdu."""
    return bool((durum or {}).get("teyit"))


def tip_secimi_dogrula(durum, kolon, kod):
    """Kullanici bir donusum secti: TAM KOLONLA dogrula ve kaydet.

    Doner: {tamam, tip, mesaj}. tamam=False ise secim KAYDEDILMEZ ve
    mesaj neyin takildigini soyler; ug eski secime geri doner.

    Bos kod ("") secimi geri almak demektir ve daima kabul edilir."""
    kolon = str(kolon or "").strip()
    if not kolon:
        return {"tamam": False, "mesaj": "Kolon belirtilmedi."}

    secilen = dict(durum.get("tip_donusum") or {})
    if not (kod or "").strip():
        secilen.pop(kolon, None)
        durum["tip_donusum"] = secilen
        _tip_ozetini_tazele(durum)
        teyit_kartini_tazele(durum)
        return {"tamam": True, "tip": _kaynak_tipi(durum, kolon), "mesaj": ""}

    if not tip_donusum.gecerli_kod(kod):
        return {"tamam": False, "mesaj": "Tanınmayan dönüşüm: %s" % kod}

    # Rol kilidi UC'TA da denetleniyor: karttaki kilit yalnizca gorsel,
    # istek dogrudan da gonderilebilir.
    kilit = _tip_kilidi(durum, kolon, kod)
    if kilit:
        return {"tamam": False,
                "mesaj": "'%s' bu şekilde çevrilemiyor: %s." % (kolon, kilit)}

    try:
        kol = profil_mod.kolonlar(_profil(durum))
    except Exception as e:
        return {"tamam": False,
                "mesaj": "Veri seti profili okunamadı (%s)." % str(e)[:80]}
    if kolon not in kol:
        return {"tamam": False,
                "mesaj": "'%s' kolonu veri setinde yok." % kolon}

    uygun, sebep = _profil_donusum_karari(kol[kolon], kod)
    if not uygun:
        return {"tamam": False,
                "mesaj": "'%s' bu şekilde çevrilemiyor: %s." % (kolon, sebep)}

    secilen[kolon] = kod
    durum["tip_donusum"] = secilen
    _tip_ozetini_tazele(durum)
    teyit_kartini_tazele(durum)
    return {"tamam": True, "tip": tip_donusum.hedef_tip(kod), "mesaj": ""}


def _kaynak_tipi(durum, kolon):
    """Kolonun DONUSUMSUZ (profilden gelen) tipi.

    '_tip_kaynak' once bakilir: 'tip' alani secim yapildiktan sonra
    hedef tipi tasiyor, kaynak tip orada saklaniyor."""
    for o in ((durum.get("profil") or {}).get("kolon_ozet") or []):
        if isinstance(o, dict) and str(o.get("ad")) == kolon:
            return o.get("_tip_kaynak") or o.get("tip") or ""
    return ""


def _tip_ozetini_tazele(durum):
    """kolon_ozet'teki 'tip' alanini secilen donusumlere gore gunceller.

    NEDEN kolon ozetine yaziliyor: sag paneldeki feature tablosu, tip dagilimi karti
    ve sonraki fazlarin tip okumalari hep buradan besleniyor. Tek yerde
    guncellenince uc yuzey birden dogru tipi gosteriyor. Orijinal tip
    '_tip_kaynak'ta saklaniyor ki secim geri alinabilsin."""
    p = durum.get("profil") or {}
    ozet = p.get("kolon_ozet")
    if not isinstance(ozet, list):
        return
    secilen = durum.get("tip_donusum") or {}
    for o in ozet:
        if not isinstance(o, dict):
            continue
        ad = str(o.get("ad") or "")
        if "_tip_kaynak" not in o:
            o["_tip_kaynak"] = o.get("tip") or ""
        kod = secilen.get(ad)
        o["tip"] = (tip_donusum.hedef_tip(kod) if kod
                    else o["_tip_kaynak"]) or o.get("tip") or ""
    p["kolon_ozet"] = ozet
    durum["profil"] = p


def _teyit_karti(durum):
    """Degisken listesini TASIYAN teyit karti.

    Kullanici bolme oncesi son kez tanimlari gozden geciriyor; liste
    kartin icinde. Sag panele yonlendirme YOK: karar sohbette veriliyor,
    sag panel yalnizca aciklama gosteriyor."""
    # Aciklamasi olmayan kolonlar SUREC DISI isaretli acilir; kullanici
    # kutuyu kaldirip veri setinde tutabilir (bkz.
    # tanimsiz_kolonlari_isaretle). Kart kurulmadan ONCE calismali ki
    # satirlarin "disi" bayragi ile durumdaki liste ayni olsun.
    otomatik = tanimsiz_kolonlari_isaretle(durum)
    tek = tek_degerlileri_isaretle(durum)
    tip_onerilerini_uygula(durum)
    satirlar, duzenlenebilir = teyit_satirlari(durum)
    notlar = []
    if otomatik:
        notlar.append("Sözlükte açıklaması bulunmayan %s değişken süreç dışı "
                      "olarak işaretlendi; veri setinde kalmasını istediğiniz "
                      "varsa işareti kaldırın." % _sayi(len(otomatik)))
    # 01.2.3.1'de cikarilan kolon listede yok: onun icin not yazilmaz.
    tek_notu = _tek_deger_notu(durum)
    if tek_notu:
        notlar.append(tek_notu)
    durum["_secim_alani"] = _teyit_govdesi(durum, satirlar, duzenlenebilir, " ".join(notlar))


def _tek_deger_notu(durum):
    """Tek deger tasidigi icin surec disi birakilan kolonlarin notu (yoksa "")."""
    cik = cikarilan_kolonlar(durum)
    tek_hepsi = [k for k in durum.get("_tek_degerli") or [] if str(k) not in cik]
    if not tek_hepsi:
        return ""
    adlar = ", ".join(str(k) for k in tek_hepsi[:3]) + (
        " ve %s değişken daha" % _sayi(len(tek_hepsi) - 3)
        if len(tek_hepsi) > 3 else "")
    return ("%s tüm veri setinde tek bir değer taşıdığı için modele "
            "bilgi katmaz; süreç dışı bırakıldı ve kilitlendi." % adlar)


def _teyit_govdesi(durum, satirlar, duzenlenebilir, otomatik_not):
    return {
        "tip": "teyit",
        "baslik": ADIM_ADI["teyit"],
        "aciklama": TEYIT_ACIKLAMASI,
        "ozet": teyit_ozeti(durum),
        # Otomatik isaretleme SESSIZ YAPILMAZ: kullanici kartta neden
        # bazi kutularin isaretli geldigini gormeli, yoksa kendisinin
        # isaretledigini sanir ya da fark etmeden kolon kaybeder.
        "otomatik_not": otomatik_not,
        # "Kaydet": dugme bir onay degil, bir YAZMA
        # islemi yapiyor - tanimlar, tip secimleri ve surec disi karari
        # kaydediliyor ve ancak kaydedildikten sonra Excel'e indirilebilir
        # hale geliyor.
        "buton": "Kaydet ve Devam Et",
        "degiskenler": {
            "baslik": "Değişkenler ve Sözlük Tanımları",
            "not": ("İşaretlenen kolonlar süreç dışında bırakılır. "
                    "Açıklamalar sözlüğün çalışma kopyasına yazılır; "
                    "orijinal sözlük değişmez."),
            "satirlar": satirlar,
            "duzenlenebilir": duzenlenebilir,
        },
    }


def teyit_gecmis_karti(durum):
    """GECILMIS 01.3 adiminin karti, durumdaki son kararlarla (salt okunur).
    Veri okunmaz ve durum degismez: tip donusum teklifleri kurulmaz,
    kolonlar yeniden isaretlenmez. Kurulamazsa None."""
    try:
        satirlar, _duz = teyit_satirlari(durum, teklif=False)
    except Exception:
        return None
    if not satirlar:
        return None
    return _teyit_govdesi(durum, satirlar, False, _tek_deger_notu(durum))


def teyit_gecmisini_tazele(durum, gecmis):
    """Yenilemede 01.3 Degisken Listesi blogunun karti. Kartin govdesi cok
    kolonlu veride transkriptin saklama sinirina takilir ve yazilmaz (bkz.
    backend._gecmise_ekle, _gecmisi_kirp_boyuta); blok yalniz metinle
    kalirdi. Adim gecilmisse ve transkriptte karti yoksa kart durumdan
    kurulur. Transkript degismez: yeni liste doner."""
    from fe_agent.akis_kayit import adim_sirasi
    sira = adim_sirasi(durum.get("mod"))
    if "teyit" not in sira or sira.index("teyit") >= int(durum.get("i") or 0):
        return gecmis
    satirlar = [n for n, k in enumerate(gecmis or [])
                if isinstance(k, dict) and k.get("rol") == "bot" and k.get("adim") == "teyit"]
    if not satirlar or any((gecmis[n].get("ekran") or {}).get("secim_alani") for n in satirlar):
        return gecmis
    kart = teyit_gecmis_karti(durum)
    if not kart:
        return gecmis
    # Kart, canli akista durdugu yere (adimin ilk satiri; ozet metni onun
    # altinda) yazilir.
    hedef = next((n for n in satirlar if gecmis[n].get("ekran_atlandi")), satirlar[0])
    yeni = list(gecmis)
    k = dict(yeni[hedef])
    k["ekran"] = {"secim_alani": kart}
    k.pop("ekran_atlandi", None)
    yeni[hedef] = k
    return yeni


def teyit_girdi(durum, mesaj, yeniden_sor=False):
    """Kart bos mesajla acilir; herhangi bir onay mesaji adimi gecirir.

    Bu adimda DOLDURULACAK alan yok — tek dugme var. Mesaj geldiyse
    kullanici o dugmeye basmistir (ya da "onayla" yazmistir); ikisi de
    ayni karardir."""
    if yeniden_sor or not (mesaj or "").strip():
        _teyit_karti(durum)
        return False, ""
    durum["_secim_alani"] = None
    return True, None


def teyit_uygula(durum):
    """Teyit ANINI kaydeder ve AMP ciktilarini YAZAR.

    AMP_VERISETI ve AMP_SOZLUK burada yazilir; nereye yazildigi
    kullaniciya soylenir - "kaydedildi" deyip yeri sylememek, dosyayi aramaya
    birakmak olurdu.

    durum["teyit"] denetim kaydidir: TMD'nin veri bolumu bu satiri
    "Sözlük teyidi | <zaman> · N kolon süreç dışı" olarak yazar. Kullanici
    geri donup yeniden teyit ederse damga tazelenir — gecerli olan son
    teyittir."""
    # SON KAPI: secimler tek tek secildiklerinde tam veriyle dogrulandi,
    # ama arada veri seti degismis olabilir (Mod C'de birlestirme yeniden
    # calistirilabiliyor). Adimi gecmeden once hepsi bir kez daha
    # denetleniyor; takilan varsa adim GECMEZ - bolme sirasinda sessizce
    # atlanan bir donusum, kullanicinin gordugu tiple modelin gordugu
    # tipin ayrismasi demektir.
    _tip_secimlerini_dogrula(durum)

    degisken, haric, tanimli = _teyit_sayilari(durum)
    durum["teyit"] = {
        "zaman": datetime.datetime.now().isoformat(timespec="seconds"),
        "degisken": degisken, "haric": haric, "tanimli": tanimli,
        "tip_degisen": len(durum.get("tip_donusum") or {}),
    }

    # KAYDET: adin adi "Kaydet ve Devam Et" - gercekten bir sey
    # kaydediliyor. AMP_VERISETI ve AMP_SOZLUK bu noktada yaziliyor;
    # kullanici sonradan bu adlarla cekebilsin diye.
    cikti = amp_ciktilarini_yaz(durum)
    return ("Değişken listesi kaydedildi.\n"
            "  Modelleme tablosu : %s%s\n"
            "  Değişken sözlüğü  : %s"
            % (amp_nerede(cikti.get("veri")),
               _dusen_metni(durum, cikti.get("veri") or {}),
               amp_nerede(cikti.get("sozluk"))))


def _dusen_metni(durum, veri):
    """Kayit mesajinda tabloya yazilmayan kolonlar, nedenine gore ayri ve
    adlariyla: 01.2.3.1'de cikarilanlar ve 01.3'te surec disi
    birakilanlar. Bossa bos."""
    adlar = [str(k) for k in veri.get("dusen_adlar") or []]
    if not adlar:
        n = int(veri.get("dusen_kolon") or 0)
        return (" (%s kolon tabloya yazılmadı)" % _sayi(n)) if n else ""
    cik = cikarilan_kolonlar(durum)

    def liste(xs):
        return ", ".join(xs[:5]) + (" ve %s kolon daha" % _sayi(len(xs) - 5)
                                    if len(xs) > 5 else "")
    parca = []
    a = [k for k in adlar if k in cik]
    b = [k for k in adlar if k not in cik]
    if a:
        parca.append("01.2.3.1'de çıkardığınız %s kolon (%s)" % (_sayi(len(a)), liste(a)))
    if b:
        parca.append("süreç dışı %s kolon (%s)" % (_sayi(len(b)), liste(b)))
    return " (%s tabloya yazılmadı)" % " ve ".join(parca)


def _profil_donusum_karari(kp, kod):
    """(uygun, sebep): donusumun bu kolonda uygulanip uygulanamayacagi,
    profilin tam tablodan kesin sonucu. Kolonun kaynak tipine teklif
    edilmeyen bir donusum uygulanamaz."""
    if not tip_donusum.gecerli_kod(kod):
        return False, "tanınmayan dönüşüm (%s)" % kod
    sonuc = (kp.get("donusum") or {}).get(kod)
    if sonuc is None:
        return False, "bu kolon tipi için sunulan bir dönüşüm değil"
    return bool(sonuc.get("uygun")), sonuc.get("sebep") or None


def _tip_secimlerini_dogrula(durum):
    """Secilen tum donusumleri tam veriyle dogrular; takilan varsa
    AdimHatasi atar. Secim yoksa veri seti OKUNMAZ."""
    secilen = durum.get("tip_donusum") or {}
    if not secilen:
        return
    try:
        kol = profil_mod.kolonlar(_profil(durum))
    except Exception as e:
        raise AdimHatasi(
            "Tip değişiklikleri doğrulanamadı: veri seti profili okunamadı "
            "(%s)." % str(e)[:100])
    atlanan = {}
    for kolon, kod in secilen.items():
        if kolon not in kol:
            atlanan[kolon] = "kolon tabloda yok"
            continue
        uygun, sebep = _profil_donusum_karari(kol[kolon], kod)
        if not uygun:
            atlanan[kolon] = sebep
    if atlanan:
        raise AdimHatasi(
            "Seçtiğiniz tip değişikliklerinden bazıları artık "
            "uygulanamıyor; düzeltmeden devam edemem:\n"
            + "\n".join("  • %s - %s" % (k, s)
                        for k, s in sorted(atlanan.items())))


# ===========================================================================
# BOLME STRATEJISI
# ===========================================================================
# EKRAN SIRASI: once SEC, sonra ozeti gor, istersen
# detayi ac.
# TEK PARAGRAF, KART ICINDE DUZ METIN. Balon ya da ikinci bir kutu
# YOK.
# BASLIK ALTINDA TEK CUMLE. Ekranin geri kalani secimin kendisi.
BOLME_ACIKLAMA = (
    "Veri üç sete ayrılır: modelin öğrendiği Train (MS), model ayarlarının "
    "seçildiği Test (OOS) ve nihai ölçümün yapıldığı Validasyon (OOT). "
    "Aşağıdaki ayarlar veri yapınıza göre önerilen değerlerle dolu; "
    "değiştirmek için satırdaki seçeneğe tıklayın, açıklama için «i» "
    "simgesine gelin.")

# SUTUN BASLIKLARI. Mod SECIMI DEGIL: iki sutun ayni anda ekranda
# duruyor.
# IKI ALTERNATIF: birbirinin gercek alternatifi iki panel. Rozet yok;
# adi zaten "Önerilen Ayarlar".
BOLME_PANELLERI = (
    {"anahtar": "oneri", "etiket": "Önerilen Ayarlar",
     "aciklama": "Veri yapısına göre hazırlandı."},
    {"anahtar": "ozel", "etiket": "Özel Ayarlar",
     "aciklama": "Ayarları kendiniz belirleyin."},
)

BOLME_BUTON = "Bu Ayarları Seç"
BOLME_GEREKCE_ETIKET = "Öneri gerekçesi"
BOLME_SOZLUK_ETIKET = "Detaylar ve Terimler"


def _oneri_ayarlari(durum, ek):
    """Onerinin HAM degerleri, on yuzun gonderdigi bicimle ayni."""
    a = dict(bolme_ayarlari(durum))
    if isinstance(ek, dict):
        a.update(ek)
    return {
        "test_tanim": a.get("test_tanim"),
        "oot_adet": test_donem_anahtari(a),
        "test_oran": round(float(a.get("test_oran") or 0.20), 4),
        "gap": int(a.get("gap") or 0),
        "train_kullanimi": a.get("train_kullanimi"),
        "birim": a.get("birim"),
        "val_var": "kullan" if a.get("val_var") else "kullanma",
        "val_oran": round(float(a.get("val_oran") or 0.20), 4),
        "val_taban": a.get("val_taban") or "toplam",
        "cv": a.get("cv"),
        "kat": int(a.get("kat") or 5),
        "seedler": ", ".join(str(x) for x in (a.get("seedler") or [])),
        "katmanla": "koru" if a.get("katmanla") else "koruma",
        "seed_tur": a.get("seed_tur") or "sabit",
        "tekrar": int(a.get("tekrar") or 1),
        "seed": int(a.get("seed") or 42),
    }


def bolme_karti(durum, mod=None):
    """Bolme Stratejisi karti.

    EKRAN DUZENI: IKI ESIT SECILEBILIR PANEL

        baslik + tek cumle
        ┌ ● ÖNERİLEN AYARLAR ┐  ┌ ○ ÖZEL AYARLAR ┐
        │  ayni gruplar,     │  │  ayni gruplar,  │
        │  salt okunur cip   │  │  secilebilir cip│
        │  ▸ Öneri gerekçesi │  │                 │
        │  ▸ Detaylar...     │  │  ▸ Detaylar...  │
        │  [Bu Ayarları Seç] │  │ [Bu Ayarları Seç]│
        └────────────────────┘  └─────────────────┘

    SECIM EKRANI, FORM DEGIL. Iki panel surekli yan
    yana ve karsilastirilabilir duruyor; secili olan tam opaklikta ve
    kirmizi cerceveli, digeri soluk ve kontrolleri pasif. Panele
    herhangi bir yerden basmak onu secer. Panel kaybolmuyor, icerik
    degismiyor, accordion'a donusmuyor.

    Secenekler mumkun oldugunca CIP; acilir liste yalnizca secenek
    sayisi gercekten fazla oldugunda (kolon secimi).

    Oneri durum["bolme"]'ye BAKMAZ (bkz. akis_durum.bolme_onerisi)."""
    oneri = bolme_onerisi(durum)
    secili = mod if mod in ("oneri", "ozel") else (
        durum.get("_bolme_mod") or "oneri")
    durum["_bolme_mod"] = secili

    from fe_agent import akis_panel
    form = akis_panel.bolme_formu(durum)
    satirlar = akis_panel.bolme_satirlari(durum, oneri["ayarlar"])

    durum["_secim_alani"] = {
        "tip": "bolme",
        "baslik": ADIM_ADI["bolme"],
        "aciklama": BOLME_ACIKLAMA,
        "mod": secili,
        "paneller": [dict(x) for x in BOLME_PANELLERI],
        "bolumler": [dict(b) for b in BOLME_BOLUMLERI],
        "satirlar": satirlar,
        "oneri": {
            "etiket": BOLME_GEREKCE_ETIKET,
            "ozet": oneri["ozet"],
            "gerekce": oneri["detaylar"],
            "ayarlar": _oneri_ayarlari(durum, oneri["ayarlar"]),
        },
        "form": form,
        "sozluk": {"etiket": BOLME_SOZLUK_ETIKET,
                   "sorular": akis_panel.bolme_sozlugu()},
        "kisitlar": oneri["kisitlar"],
        "uyarilar": form.get("uyarilar") or [],
        "buton": BOLME_BUTON,
    }
    return durum["_secim_alani"]


def bolme_kartini_tazele(durum):
    """Acik bolme kartini YERINDE gunceller.

    /bolme_kaydet bir ayari degistirdiginde kartin ozeti, uyarilari ve
    kisitlari da degisir.

    MOD DURUMDAN OKUNUR (durum["_bolme_mod"]), ACIK KARTIN ESKI MODUNDAN
    DEGIL. Kart "oneri" moduyla acilir; kullanici bir ayari degistirip
    kaydedince uc noktasi modu "ozel" yapar. Burada eski kartin modu
    verilirse o kayit hemen "oneri"ye geri doner: sayfa yenilendiginde ya
    da adima geri donuldugunde taslak oneriyle dolar, kullanicinin secimi
    (ornegin Test (OOS) Seti: Kullan) ekrandan kaybolur ve onay dugmesi
    oneriyi kayitli ayarin ustune yazar."""
    alan = durum.get("_secim_alani")
    if not isinstance(alan, dict) or alan.get("tip") != "bolme":
        return None
    return bolme_karti(durum)


def bolme_oneriyi_uygula(durum):
    """Onerilen ayarlari durum["bolme"]'ye YAZAR. Doner: bolme_kaydet sonucu.

    Oneri bir metin degil, uygulanabilir bir ayar kumesi: "Önerilen
    Ayarları Uygula" dugmesi bu ayarlari gercekten kaydediyor."""
    sonuc = bolme_kaydet(durum, dict(bolme_onerisi(durum)["ayarlar"]))
    if sonuc.get("tamam"):
        durum["_bolme_mod"] = "oneri"
        bolme_kartini_tazele(durum)
    return sonuc


def bolme_girdi(durum, mesaj, yeniden_sor=False):
    """Kart bos mesajla acilir; onay mesaji adimi gecirir.

    Adimda DOLDURULACAK zorunlu alan yok: oneri zaten gecerli bir bolme
    tarif ediyor ve kullanici hic dokunmadan devam edebilir. Kartin
    dugmesine basmak da "onayla" yazmak da ayni karardir."""
    if yeniden_sor or not (mesaj or "").strip():
        bolme_karti(durum)
        return False, ""
    durum["_secim_alani"] = None
    return True, None


def _bolme_tarifi(durum, a, b, notlar):
    """Spark recipe'ine giden bolme tarifi (amp_spark.bolme_ekle).

    Kararlar bolme_hazirla ile AYNI kurallarla burada verilir; tablo
    okunmaz. Zamansal bolmenin test donemleri profildeki donem listesinden,
    val ve bosluk donemleri motorda donem basina satir sayisindan cikar."""
    m = durum.get("meta") or {}
    kol = profil_mod.kolonlar(_profil(durum))
    if a["test_tanim"] == "hazir":
        tanim = durum.get("_hazir_bolme")
        if not isinstance(tanim, dict):
            raise AdimHatasi(
                "Veri setinde hazır bölme kullanılacaktı ama bölme kolonu "
                "bulunamadı; %s adımını yeniden çalıştırın."
                % akis_atif.adim("bolme", durum))
        b["hazir_kolonlar"] = list(tanim.get("kolonlar") or [])
        return {"tur": "hazir", "bicim": tanim.get("tur"),
                "kolon": tanim.get("kolon"), "esleme": tanim.get("esleme") or {}}
    donem = m.get("donem")
    if a["test_tanim"] == "zamansal" and donem in kol:
        donemler = durum.get("_donemler") or _donem_listesi_profilden(kol[donem])
        durum["bolme"] = b
        test = _zamansal_test_donemleri(durum, pd.Series(donemler, dtype=object), a)
        b["test_donemleri"] = test
        return {"tur": "zamansal", "kolon": donem, "test_donemleri": test,
                "val_var": bool(a["val_var"]), "val_oran": a["val_oran"],
                "gap": a.get("gap")}
    oranlar = [["test", a["test_oran"]]]
    if a["val_var"]:
        from fe_agent.akis_durum import val_payi
        oranlar.append(["val", val_payi(a)])
    kimlik = m.get("id") if a["birim"] == "kimlik" else None
    if kimlik and kimlik in kol:
        pass        # kartta yaziyor: "Aynı <kimlik>: bir arada tutulur"
    else:
        if a["birim"] == "kimlik":
            notlar.append("Kimlik kolonu veri setinde bulunamadığı için bölme "
                          "satır bazında yapıldı.")
        kimlik = None
    return {"tur": "rastgele", "kimlik": kimlik, "katmanla": bool(a["katmanla"]),
            "hedef": m.get("target"), "oranlar": oranlar, "seed": a["seed"],
            # Hedef ve segment dagilimi korunuyorsa katman segment x hedef olur.
            "segment": m.get("segment") if a.get("segment_katmanla", True) else None}


def _bolme_uygula_spark(durum):
    """Bolmeyi Spark'ta uygular: AMP_VERISETI _SPLIT kolonuyla yeniden
    yazilir; set sayilari recipe'ten gelir. Tablo webapp'te okunmaz."""
    b = dict(durum.get("bolme") or {})
    a = bolme_ayarlari(durum)
    for k in ("test_tanim", "tur", "birim", "katmanla", "val_var", "val_oran", "val_taban",
              "test_oran", "cv", "kat", "oot_adet", "oot_tanim", "seed",
              "seed_tur", "tekrar", "gap"):
        b[k] = a[k]
    b.pop("oot_var", None)
    for k in BOLME_KALICI_ALANLARI:
        b.pop(k, None)
    b.pop("test_donemleri", None)
    notlar = []
    tarif = _bolme_tarifi(durum, a, b, notlar)
    b.setdefault("test_donemleri", [])

    # KAYNAK AMP_VERISETI'nin KENDISI; kaynak tabloya
    # geri donulmez.
    oz = amp_mod.amp_bolme_yaz(durum, tarif)
    onbellek_temizle()
    setler = oz.get("setler") or {}
    sayi = {ad: int((setler.get(SPLIT_ETIKET[ad]) or {}).get("satir") or 0)
            for ad in SET_ADLARI}
    b.update({"kalici": "kolon", "split_kolon": SPLIT_KOLON,
              "split_dataset": oz.get("dataset") or oz.get("dosya"), "satir": sayi,
              "train_satir": sayi["egitim"], "test_satir": sayi["test"],
              "toplam_satir": int(oz.get("satir") or 0),
              # {segment: {set_etiketi: {satir, pozitif}}} - 01.4 segment tablosu
              "segment_setler": oz.get("segment_setler") or {}})
    durum["amp_cikti"] = dict(durum.get("amp_cikti") or {})
    eski = (durum["amp_cikti"].get("veri") or {})
    kayit = _amp_veri_kaydi(oz)
    # Surec disi kolonlar teyitte dustu; bolme yeni kolon dusurmez.
    kayit["dusen_kolon"] = eski.get("dusen_kolon", kayit["dusen_kolon"])
    kayit["dusen_adlar"] = eski.get("dusen_adlar", kayit.get("dusen_adlar") or [])
    durum["amp_cikti"]["veri"] = kayit
    durum["updt_asama"] = "01"
    split_notu = _amp_sozluk_split_ekle(durum)
    if split_notu:
        notlar.append(split_notu)

    disarida = int((setler.get(amp_mod.DISARIDA) or {}).get("satir") or 0)
    if tarif["tur"] == "hazir":
        if disarida:
            notlar.append("Veri setindeki bölme kullanıldı (%s). %s satır hiçbir "
                          "sete işaretlenmemiş; bu satırlar modellemeye girmiyor."
                          % (", ".join(b["hazir_kolonlar"]), _sayi(disarida)))
        else:
            notlar.append("Veri setindeki bölme kullanıldı (%s); kolonlara "
                          "dokunulmadı." % ", ".join(b["hazir_kolonlar"]))
    elif tarif["tur"] == "zamansal" and a["val_var"] and not sayi["val"]:
        notlar.append("Zamansal bölmede Test (OOS) için ayrılabilecek dönem "
                      "kalmadı; eğitime en az bir dönem bırakıldı.")
    if (durum.get("meta") or {}).get("segment"):
        durum["bolme"] = b
        k = kucuk_segment_uyarisi(kucuk_segmentler(durum, a))
        if k:
            notlar.append(k)
    for ad in SET_ADLARI:
        n = sayi[ad]
        if 0 < n < MIN_SET_SATIR:
            notlar.append("%s seti yalnızca %s satır; %s satırın altındaki "
                          "sette ölçüm güvenilir değil."
                          % (set_basligi(ad, a["test_tanim"]), _sayi(n),
                             _sayi(MIN_SET_SATIR)))

    # _SPLIT bir degisken degildir; degisken havuzunun disinda kalmali.
    durum["haric_kolonlar"] = sorted(
        set(durum.get("haric_kolonlar") or []) | {SPLIT_KOLON})
    durum["bolme"] = b

    ikili = (durum.get("profil") or {}).get("hedef_tip") == "binary"
    # Setlerin GERCEK hedef oranlari: karttaki cubuk bunlari yazar.
    b["hedef_oran"] = {}
    # Yeni bolme: 02.1'de satir cikarilinca tutulan ilk sayim gecersiz.
    b.pop("satir_ilk", None)
    b.pop("satir_cikan", None)
    if ikili:
        for ad in SET_ADLARI:
            st = setler.get(SPLIT_ETIKET[ad]) or {}
            if st.get("satir"):
                b["hedef_oran"][ad] = float(st.get("pozitif") or 0) / int(st["satir"])
    durum["bolme"] = b

    def set_satiri(ad):
        st = setler.get(SPLIT_ETIKET[ad]) or {}
        n = int(st.get("satir") or 0)
        metin = "  %s : %s satır" % (set_basligi(ad, a["test_tanim"]), _sayi(n))
        if ikili and n:
            metin += " · hedef oranı %%%s" % _ond(100.0 * float(st.get("pozitif") or 0) / n, 2)
        if ad == "test" and tarif["tur"] == "zamansal" and b.get("test_donemleri"):
            metin += "  (dönem: %s)" % ", ".join(str(x) for x in b["test_donemleri"])
        return metin

    sira = ["egitim"] + (["val"] if sayi["val"] else []) + ["test"]
    satirlar = [set_satiri(ad) for ad in sira]
    if disarida and tarif["tur"] != "hazir":
        satirlar.append("  Hiçbir Sete Girmeyen : %s satır  (ara dönem)" % _sayi(disarida))
    ek = ("\n" + "\n".join(notlar)) if notlar else ""
    secilen_tipler = durum.get("tip_donusum") or {}
    if secilen_tipler:
        ek += ("\n%s kolon sözlük teyidindeki seçiminize göre dönüştürülmüş "
               "tiple işleniyor." % _sayi(len(secilen_tipler)))
    # "Bölme tanımlandı" ozeti YAZILMAZ: setler ve hedef oranlari kartin cubugunda. Yalnizca
    # dikkat isteyen notlar (kucuk set, ara donem, hazir bolme) yazilir.
    del satirlar
    return "\n".join(notlar)


def bolme_uygula(durum):
    """Bolmeyi uygular: AMP_VERISETI _SPLIT kolonuyla yeniden yazilir
    (Spark, bkz. amp_spark); set sayilari recipe'ten gelir."""
    return _bolme_uygula_spark(durum)
