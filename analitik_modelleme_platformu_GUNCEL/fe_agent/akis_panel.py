# -*- coding: utf-8 -*-
"""fe_agent/akis_panel.py - Ust serit ozeti ve Ozet sayfasi govdesi."""

import pandas as pd

from fe_agent import akis_atif, sozluk_calisma
from fe_agent import motor as motor_mod
from fe_agent.akis_metin import (
    BIRLESTIREN_MODLAR, MOD_ADLARI, SOZLUK_URETEN_MODLAR, model_tipi_adi)
from fe_agent.akis_durum import hafiza_goster
from fe_agent.akis_durum import (
    sozluk_gorunen, cikarilan_kolonlar,
    AMP_SOZLUK_ADI, AMP_VERI_ADI, BOLME_ALAN_ACIKLAMA, BOLME_ALAN_BASLIK,
    BOLME_SATIR_BILGI,
    LINEAGE_ADI, SOZLUK_ADI, TRAIN_KULLANIMI_BASLIK, _ond, _sayi,
    BOLME_BOLUMLERI, BOLME_SATIRLARI,
    BOLME_SOZLUK, GAP_EN_COK, TEKRAR_EN_COK,
    bolme_ayarlari, bolme_etiket, bolme_kisitlari, bolme_ozeti,
    bolme_satir_degeri, bolme_secenek_listesi, bolme_uyarilari,
    KAT_EN_AZ, KAT_EN_COK, ORAN_EN_AZ, ORAN_EN_COK,
    test_donem_anahtari, set_basligi, segment_ozeti,
    test_donem_secenekleri,
)
from fe_agent.akis_kayit import ADIMLAR, adim_grubu, adim_sirasi, fazlar


# Sozluk YALNIZCA Mod C ve D'de platform tarafindan uretilir; A ve B'de
# kullanicinin hazir sozlugu secmesi beklenir (akis_metin'de tanimli).


def _baz_degisken_sayisi(bz, p):
    """Model adimlarinin kullandigi degisken sayisi.

    bz["kolon"] veri setinin kolon sayisidir (target/id/donem DAHIL);
    bz["kolonlar"] ise modele giren degiskenlerdir (bu uclu HARIC).
    Ust serit ile model ekrani ayni sayiyi gostermeli."""
    kolonlar = bz.get("kolonlar")
    if kolonlar is not None:
        return len(kolonlar)
    return bz.get("kolon") or p.get("kolon_baslangic", 0)


# ===========================================================================
# OZET VE DETAY
# ===========================================================================
# Degeri henuz uretilmemis alanin isareti. Arayuz bunu ∅ olarak cizer.
# ∅ kasitlidir: "bu veri HENUZ GELMEDI" demek. Bos birakmak ya da
# uydurma bir metin yazmak, gelmemis veriyle gelmis veriyi ayirt
# edilemez hale getirirdi. Ne bekledigi aciklama satirlarinda yazar.
BOS_DEGER = "-"


def _liste_adet(x):
    """Liste uzunlugu; liste degilse None. Eski oturumda bu alanlar
    metin olarak gelebiliyor ve len('ABC') sessizce 3 doner."""
    return len(x) if isinstance(x, (list, tuple, set)) else None


def _serit_veri_sozluk_karti(durum):
    """Uzerinde calisilan tablo VE sozlugu - TEK kart.

    Kart sag paneldeki "VERİ & SÖZLÜK" sekmesiyle ayni adi tasiyor ve
    tiklayinca oraya gidiyor - tiklamanin nereye goturdugu etiketten
    anlasiliyor.

    Tiklama veri seti BAGLANDIKTAN sonra acilir; sozluk henuz yoksa da
    sekme veri tarafini gosterebiliyor. Sozluk Mod B/C'de LLM tarafindan
    uretilir, o yuzden bos hali moda gore farkli konusur."""
    p = durum.get("profil") or {}
    kolon = _tam(p.get("kolon_baslangic") or p.get("kolon"))
    satir = _tam(p.get("satir"))
    veri_ad = durum.get("veri_seti")
    sozluk_ad = sozluk_gorunen(durum)
    # SERIT DE AYNI KAYNAKTAN: tanim sayisi ve kapsam sag paneldeki
    # kartla ayni hesaptan geliyor (sozluk_kapsami).
    _kolonlar, _tanimli, _tanimsiz = sozluk_kapsami(durum)
    tanim = len(_tanimli) if _kolonlar else _tam(p.get("sozluk_satir"))
    kapsam = (round(100.0 * len(_tanimli) / len(_kolonlar), 1)
              if _kolonlar else p.get("kapsam"))

    # --- alt satir: sozlugun durumu --------------------------------------
    if sozluk_ad:
        kaynak = sozluk_calisma.kaynak_etiketi(durum) or sozluk_ad
        alt = ("%s · %s tanım · %%%s kapsam"
               % (kaynak, _sayi(tanim), _ond(kapsam, 1))
               if tanim and kapsam is not None
               else ("%s · %s tanım" % (kaynak, _sayi(tanim)) if tanim
                     else str(kaynak)))
    elif durum.get("mod") in SOZLUK_URETEN_MODLAR:
        alt = "sözlük LLM tarafından üretilecek"
    elif durum.get("_sozluksuz"):
        alt = ("sözlük seçilmedi · %s tanım bu çalışmada oluşturuldu" % _sayi(tanim)
               if tanim else "sözlük seçilmedi · tanımlar bu çalışmada oluşturulacak")
    elif durum.get("mod") == "B":
        alt = "sözlük kaynak sözlüklerden kurulacak"
    else:
        alt = "sözlük seçilmedi"

    if not (veri_ad and kolon):
        return {"deger": BOS_DEGER, "bos": True,
                "ust": ("kaynak tablolardan oluşturulacak"
                        if durum.get("mod") in BIRLESTIREN_MODLAR
                        else "veri seti seçilmedi"),
                "alt": alt}

    return {"deger": "%s × %s" % (_sayi(satir or 0), _sayi(kolon)),
            "ust": veri_ad,
            "alt": alt,
            "hedef": "ozet",
            "ipucu": ("Veri setinin ve sözlüğün son hâlini görmek, "
                      "kategorileri düzenlemek için tıklayın.")}


def _uretim_kumeleri(durum):
    """kaynak -> uretilen adlar kumesi. Kaynak bilgisi yoksa bos."""
    harita = durum.get("uretilen_kaynak")
    if not isinstance(harita, dict):
        return {}
    kumeler = {}
    for anahtar in ("kural", "kesif"):
        adlar = harita.get(anahtar)
        if isinstance(adlar, (list, tuple, set)) and adlar:
            kumeler[anahtar] = set(adlar)
    return kumeler


# Eleme noktasinin cumle icindeki hali ("hazırlıkta −3").
NOKTA_ADI = {"hazırlık": "hazırlıkta", "sızıntı": "sızıntı kontrolünde",
             "kalite": "kalitede", "seçim": "seçimde"}


def _eleme_noktalari(durum):
    """Uretilen degiskenlerin elendigi noktalar, SIRASIYLA:
    [(ad, hayatta kalanlar kumesi)] - kumeler URETILEN ADLARLA.

    Once Veri Anlama ve Hazirlama (bos, sabit, kararsiz ya da SFA
    karariyla dusenler; baz set), sonra sizinti kontrolu, sonra aday set
    secimi. Baz sette SFA donusumuyle adi degisen degisken uretilen adina
    cevrilir. Hangi degiskenin NEREDE elendigini soyleyebilmek icin her
    nokta ayri gerekiyor."""
    noktalar = []
    bz = durum.get("baz") or {}
    kaynak = bz.get("kaynak") or {}
    if "uretilen_kolonlar" in bz:
        noktalar.append(("hazırlık", {kaynak.get(c, c)
                                      for c in bz.get("uretilen_kolonlar") or []}))
    gecti = (durum.get("kalite") or {}).get("gecti")
    if isinstance(gecti, (list, tuple, set)):
        noktalar.append(("sızıntı" if "aday" in (durum.get("kalite") or {})
                         else "kalite", set(gecti)))
    secilen = (durum.get("secim") or {}).get("secilen_liste")
    if isinstance(secilen, (list, tuple, set)):
        noktalar.append(("seçim", {kaynak.get(c, c) for c in secilen}))
    return noktalar


# Gosterim sirasi ALFABETIK DEGIL, akisin sirasi: once kural tabanli
# uretim calisir, sonra AI kesfi.
KAYNAK_SIRASI = ("kural", "kesif")
KAYNAK_ADI = {"kural": "kural", "kesif": "AI"}


def _kaynak_sirali(kumeler):
    return [(k, kumeler[k]) for k in KAYNAK_SIRASI if k in kumeler]


def _uretim_karti(durum):
    """YALNIZCA uretim: kural tabanli ve AI kac degisken uretti.

    Eleme bu kartta YOK. Akisin gercek sirasi once uretim, sonra eleme."""
    kumeler = _uretim_kumeleri(durum)
    uretilen = _liste_adet(durum.get("uretilen"))

    if not uretilen:
        return {"deger": BOS_DEGER, "bos": True,
                "ust": "kural tabanlı üretim + AI keşfi",
                "alt": "henüz değişken üretilmedi"}

    parcalar = ["%s %s" % (KAYNAK_ADI[k], _sayi(len(v)))
                for k, v in _kaynak_sirali(kumeler)]
    # Uretim, Veri Profili'nde temiz cikan ham kolonlar uzerine yapilir.
    temiz = _liste_adet(((durum.get("profil") or {}).get("profil_teshis") or {})
                        .get("temiz"))
    return {
        "deger": _sayi(uretilen),
        "ust": " · ".join(parcalar) if parcalar else "kaynak kırılımı yok",
        "alt": ("veri setindeki %s değişken üzerine üretildi" % _sayi(temiz)
                if temiz else "veri seti üzerine üretildi"),
        "ipucu": ("Kural tabanlı üretim ve AI keşfi adımlarında toplam %s "
                  "yeni değişken üretildi. Eleme bu kartta değil, ELEME "
                  "kartında." % _sayi(uretilen)),
    }


def _kaynak_eleme_metni(kumeler, noktalar):
    """'kural 180→38 · AI 132→16' - kaynak basina uretilen ve KALAN."""
    if not kumeler or not noktalar:
        return None
    son_kume = noktalar[-1][1]
    return " · ".join(
        "%s %s→%s" % (KAYNAK_ADI[k], _sayi(len(v)), _sayi(len(v & son_kume)))
        for k, v in _kaynak_sirali(kumeler))


def _nerede_elendi(kumeler, noktalar):
    """'kalitede −122 · seçimde −112' - hangi adimda kac aday dustu."""
    if not noktalar:
        return None
    onceki = set().union(*kumeler.values()) if kumeler else None
    parcalar = []
    for ad, kalan in noktalar:
        if onceki is None:
            break
        dusen = len(onceki - kalan)
        parcalar.append("%s −%s" % (NOKTA_ADI.get(ad, ad), _sayi(dusen)))
        onceki = onceki & kalan
    return " · ".join(parcalar) if parcalar else None


def _eleme_ipucu(kumeler, noktalar):
    """Uzerine gelince gorunen TAM dokum: kaynak x eleme noktasi."""
    if not kumeler or not noktalar:
        return None
    satirlar = []
    for k, v in _kaynak_sirali(kumeler):
        onceki, adimlar = set(v), []
        for ad, kalan in noktalar:
            dusen = len(onceki - kalan)
            onceki = onceki & kalan
            adimlar.append("%s %s elendi" % (NOKTA_ADI.get(ad, ad), _sayi(dusen)))
        satirlar.append("%s: %s üretildi, %s - geriye %s kaldı"
                        % (KAYNAK_ADI[k], _sayi(len(v)), ", ".join(adimlar),
                           _sayi(len(onceki))))
    return "  |  ".join(satirlar)


def _eleme_karti(durum):
    """BUTUN eleme hikayesi: featurelar nereden nereye geldi, NEREDE elendi.

    Iki koldan gelir ve tek hunide birlesir:
      ham kolonlar        -> profil -> SFA
      uretilen degiskenler -> hazirlik (Faz 03) -> sizinti -> aday set secimi
    """
    p = durum.get("profil") or {}
    t = p.get("profil_teshis") or {}
    sfa = durum.get("sfa") or {}

    ham = _tam(p.get("kolon_baslangic") or p.get("kolon"))
    # HEDEF, KIMLIK VE DONEM ADAY DEGIL: profil onlari aday listesine hic
    # almiyor.
    if ham is not None:
        m = durum.get("meta") or {}
        kolonlar = {str(k.get("ad")) for k in (p.get("kolon_ozet") or [])
                    if isinstance(k, dict)}
        meta = {m.get(k) for k in ("target", "id", "donem") if m.get(k)}
        # Kolon listesi bilinmiyorsa tanimli meta kolonlarinin hepsi dusulur
        ham = max(ham - len(meta & kolonlar if kolonlar else meta), 0)
    temiz = _liste_adet(t.get("temiz")) if t else None
    # SFA eleme yapmaz; kararlar onaylandiysa "modele girecek" sayisi
    sfa_gecen = _tam(sfa.get("kullanilan")) if sfa.get("onaylandi") else None
    uretilen = _liste_adet(durum.get("uretilen"))

    basamaklar = []
    if temiz is not None:
        basamaklar.append(("profil", temiz))
    if sfa_gecen is not None:
        basamaklar.append(("SFA", sfa_gecen))

    kumeler = _uretim_kumeleri(durum)
    noktalar = _eleme_noktalari(durum)
    kalite_gecen = _liste_adet((durum.get("kalite") or {}).get("gecti"))
    if kalite_gecen is not None:
        basamaklar.append(("sızıntı" if "aday" in (durum.get("kalite") or {})
                           else "kalite", kalite_gecen))
    secilen = (durum.get("secim") or {}).get("secilen")
    if secilen is not None:
        basamaklar.append(("final", _tam(secilen, 0)))

    if not basamaklar:
        # ADIM ADLARININ LISTESI DEGIL, KARTIN NE GOSTERECEGI.
        #
        # Kart doldugunda huniyi gosteriyor: kac degisken girdi, kac
        # tanesi kaldi, hangi adimda dustu. Bos hal de onu soylesin.
        return {"deger": BOS_DEGER, "bos": True,
                "ust": "kaç değişken, nerede elendi",
                "alt": "üretimden sonra başlar"}

    # Uretilenler ANCAK bir elemeye girdikten sonra huni girisine sayilir.
    giris = (ham or 0) + ((uretilen or 0) if noktalar else 0)
    cikis = basamaklar[-1][1]

    kaynak_metni = _kaynak_eleme_metni(kumeler, noktalar)
    nerede = _nerede_elendi(kumeler, noktalar)

    return {
        "deger": "%s → %s" % (_sayi(giris), _sayi(cikis)),
        # Ust satir: kaynak basina uretilen -> kalan. Kaynak bilgisi
        # yoksa (eski oturum) ham kolon basamaklari yazilir.
        "ust": kaynak_metni or " · ".join(
            "%s %s" % (ad, _sayi(n)) for ad, n in basamaklar),
        # Alt satir: eleme NEREDE oldu.
        "alt": nerede or ("%s aday elendi" % _sayi(max(giris - cikis, 0))),
        "ipucu": _eleme_ipucu(kumeler, noktalar) or (
            "Basamaklar: " + " · ".join("%s %s" % (ad, _sayi(n))
                                        for ad, n in basamaklar)),
    }


# Ust seritte gosterilecek model metrikleri: (durum anahtari, etiket, basamak)
MODEL_METRIKLERI = (("gini_test", "Gini Validasyon (OOT)", 3),
                    ("gini_oot", "Gini ek OOT", 3),
                    ("ks_test", "KS", 3),
                    ("gini_egitim", "Gini Train (MS)", 3))


def _model_karti(durum):
    """Modelin SONUCU: aday set buyuklugu ve olculen basari."""
    sc = durum.get("secim") or {}
    md = durum.get("model") or {}
    metrik = md.get("metrikler") or {}
    val = (durum.get("validasyon") or {}).get("metrikler") or {}
    metrik = {**metrik, **val}

    secilen = sc.get("secilen")
    if secilen is None:
        secilen = _liste_adet((durum.get("baz") or {}).get("kolonlar"))

    bulunan = [(etiket, _ond(metrik[a], b))
               for a, etiket, b in MODEL_METRIKLERI if metrik.get(a) is not None]

    if secilen is None and not bulunan:
        # "VALIDASYON" DEGIL "TEST".
        # Validasyon seti her calismada OLMAYABILIR: train/val ayrimi
        # yerine capraz dogrulama (CV) secilebiliyor ve o zaman ayri bir
        # val seti kurulmuyor. TEST seti ise her bolme turunde var
        # (zamansal ya da rastgele). Kartin basligi her zaman dogru olan
        # sey olmali.
        return {"deger": BOS_DEGER, "bos": True,
                "ust": "eğitim + test",
                "alt": "Gini ve KS sonuçları burada görünür"}

    if bulunan:
        return {"deger": "%s %s" % (bulunan[0][0], bulunan[0][1]),
                "ust": (" · ".join("%s %s" % x for x in bulunan[1:3])
                        or "%s değişkenli model" % _sayi(_tam(secilen, 0))),
                "alt": ("%s aday değişken" % _sayi(_tam(secilen, 0))
                        if secilen is not None else "")}

    delta = (md.get("delta") or {}).get("auc")
    return {"deger": "%s değişken" % _sayi(_tam(secilen, 0)),
            "ust": "aday değişken seti",
            "alt": ("Δ AUC %s" % _ond(delta, 4)) if delta is not None
                   else "model henüz eğitilmedi"}


def ozet(durum):
    """Ust serit: ÜRETİM · ELEME · MODEL.

    BICIM: kirmizi etiket, koyu deger, iki gri alt satir.

    Serit, dar bir kutuda uc satira sigdirilmis ozettir. Veri ve sozluk
    bilgisi sag paneldeki VERİ & SÖZLÜK sekmesinde TAM ve detayli duruyor;
    serit yalnizca oradan okunamayan seyi, yani akisin ILERLEYISINI
    gosteriyor.

    BOS HAL: deger ∅ ("bu veri henüz gelmedi"), aciklama satirlari o
    adimda ne yapilacagini yazar. Boylece ∅ tek basina bir bosluk degil,
    bekleyen bir adim anlatiyor."""
    return {
        # Secilmediyse cip cizilmez; None'i uc katmani bekliyor.
        "veri_seti_cip": durum.get("veri_seti") or None,
        "sozluk_cip": (sozluk_gorunen(durum)
                       or None),
        # SIRA AKISIN GERCEK SIRASI: degisken URETILIR, sonra ELENIR,
        # sonunda MODEL kurulur.
        "kartlar": [
            {"etiket": "ÜRETİM SONUÇLARI", **_uretim_karti(durum)},
            {"etiket": "ELEME SONUÇLARI", **_eleme_karti(durum)},
            {"etiket": "MODEL SONUÇLARI", **_model_karti(durum)},
        ],
    }


def _bolum(baslik, satirlar):
    return {"baslik": baslik, "satirlar": [s for s in satirlar if s]}

def detay(durum):
    m, p = durum.get("meta") or {}, durum.get("profil") or {}
    s, st = durum.get("sfa") or {}, durum.get("stabilite") or {}
    k, sc = durum.get("kalite") or {}, durum.get("secim") or {}
    md, bz = durum.get("model") or {}, durum.get("baz") or {}
    kt, b = durum.get("katalog") or {}, durum.get("bolme") or {}
    bl = durum.get("birlestirme") or {}
    t = p.get("profil_teshis") or {}

    bolumler = []

    if durum.get("mod"):
        # Etiketler TEK kaynaktan (MOD_SECENEKLERI -> MOD_ADLARI) turetilir.
        ad = MOD_ADLARI.get(durum["mod"], durum["mod"])
        bolumler.append(_bolum("ÇALIŞMA BAŞLANGICI",
                               [("Başlangıç", "%s - %s" % (durum["mod"], ad))]))

    if bl.get("ozet"):
        o = bl["ozet"]
        bolumler.append(_bolum("BİRLEŞTİRME", [
            ("İskelet Tablo", o.get("ana_tablo")),
            ("Anahtar", " + ".join(o.get("anahtar") or [])),
            ("Dönem Kolonu", o.get("donem_kolon") or "-"),
            ("Kaynak Tablo", _sayi(o.get("kaynak_sayisi", 0))),
            ("Eklenen Kolon", _sayi(o.get("eklenen_kolon", 0))),
            ("Point-in-time", _sayi(o.get("pit_kolon", 0))),
            ("Soy Kütüğü", bl.get("lineage") or LINEAGE_ADI),
        ]))

    if durum.get("sozluk_uretim"):
        o = durum["sozluk_uretim"]
        bolumler.append(_bolum("SÖZLÜK ÜRETİMİ", [
            ("Toplam Kolon", _sayi(o.get("toplam", 0))),
            ("Açıklanan", "%s  (%%%s)" % (_sayi(o.get("aciklamali", 0)),
                                          _ond(o.get("kapsam", 0)))),
            ("Dataset", SOZLUK_ADI),
        ]))

    if p.get("kolon"):
        bolumler.append(_bolum("KAYNAK VERİ", [
            ("Baz Veri Seti", durum.get("veri_seti")),
            ("Satır", _sayi(p["satir"])),
            ("Kolon", _sayi(p["kolon_baslangic"])),
            ("Sayısal / Kategorik", "%s / %s" % (
                _sayi(p.get("sayisal", 0)),
                _sayi(p["kolon_baslangic"] - p.get("sayisal", 0)))),
            ("Sözlük", sozluk_gorunen(durum)),
        ]))

    if m.get("target"):
        bolumler.append(_bolum("MODELLEME TANIMLARI", [
            ("Model Tipi", model_tipi_adi(durum)),
            ("Hedef", m.get("target")),
            ("Hedef Tipi", p.get("hedef_ozet")),
            ("Kimlik Kolonu", m.get("id")),
            ("Dönem Kolonu", m.get("donem") or "belirtilmedi"),
            ("Segment Kolonu", m.get("segment") or "belirtilmedi"),
        ]))

    if b.get("tur"):
        bolumler.append(_bolum("BÖLME STRATEJİSİ", [
            ("Tür", "zamansal" if b["tur"] == "zamansal" else "rastgele"),
            ("Validasyon (OOT) Dönemi", ", ".join(map(str, b.get("test_donemleri") or []))
             or b.get("oot_deger") or "-"),
            ("Train (MS) Satır", _sayi(b.get("train_satir", 0))),
            (set_basligi("test", b.get("tur")) + " Satır", _sayi(b.get("test_satir", 0))),
        ] + ([("Test (OOS) Satır", _sayi(((b.get("satir") or {}).get("val")) or 0))]
             if ((b.get("satir") or {}).get("val")) else []) + [
            ("Rastgelelik Tohumu", b.get("seed", "-")),
        ]))

    if t:
        # 02.1 kartiyla ayni sayilar (akis_faz02._profil_ozeti).
        try:
            from fe_agent.akis_faz02 import _profil_ozeti
            _oz = _profil_ozeti(durum)
            _sorunsuz, _bilgi = len(_oz["temiz"]), len(_oz["bilgi"])
        except Exception:
            _sorunsuz, _bilgi = len(t.get("temiz") or []), 0
        bolumler.append(_bolum("VERİ PROFİLİ", [
            ("Sorunsuz Kolon", _sayi(_sorunsuz)),
            ("Bilgi Notu Olan", _sayi(_bilgi)),
            ("Çoğu Boş Kolon", _sayi(len(t.get("cok_bos") or []))),
            ("Sabit", _sayi(len(t.get("sabit") or []))),
            ("Numara Gibi Kolon", _sayi(len(t.get("kimlik_gibi") or []))),
            ("Çok Çeşitli Yazı Kolonu", _sayi(len(t.get("yuksek_kardinalite") or []))),
            ("Tarih Kolonu", _sayi(len(t.get("tarih") or []))),
            ("Aynı İçerikli", _sayi(len(t.get("ayni_icerik") or []))),
        ]))

    if s.get("analiz_edilen") is not None:
        bolumler.append(_bolum("TEK DEĞİŞKEN ANALİZİ", [
            ("Analiz Edilen", _sayi(s["analiz_edilen"])),
            ("Modele Girecek", _sayi(s.get("kullanilan", 0)) if s.get("onaylandi") else "onay bekliyor"),
            ("Sızıntı Şüpheli", _sayi(len(s.get("sizinti") or []))),
        ]))

    if st and not st.get("atlandi"):
        bolumler.append(_bolum("STABİLİTE (PSI)", [
            ("Ölçülen", _sayi(st.get("olculen", 0))),
            ("Kararlı", _sayi(st.get("stabil", 0))),
            ("Kayma Gösteren", _sayi(len(st.get("kayan") or []))),
        ]))

    if bz.get("dataset"):
        bolumler.append(_bolum("ANALİTİK BAZ SET", [
            ("Dataset", bz["dataset"]),
            ("Kolon", "%s  →  %s" % (_sayi(p.get("kolon_baslangic", 0)),
                                     _sayi(bz["kolon"]))),
            ("Doldurma", bz.get("doldurma")),
        ]))

    uretilen = len(durum.get("uretilen") or [])
    if uretilen:
        blok = {x[0]: len(x[1]) for x in (durum.get("kod_bloklari") or [])}
        bolumler.append(_bolum("DEĞİŞKEN ÜRETİMİ", [
            ("Toplam Üretilen", _sayi(uretilen)),
        ] + [(ad, _sayi(n)) for ad, n in blok.items()]))

    if k and "aday" in k:
        bolumler.append(_bolum("SIZINTI KONTROLÜ", [
            ("Geçen Üretilen", _sayi(len(k.get("gecti") or []))),
            ("Hazırlıkta Düşen Üretilen",
             _sayi(sum(len(k.get(a) or []) for a in ("eksik", "sabit", "kararsiz", "sfa")))),
            ("Sızıntı Şüphelisi", _sayi(len(k.get("sizinti") or [])
                                        + len(k.get("ham_sizinti") or []))),
        ]))
    elif k:
        bolumler.append(_bolum("KALİTE KONTROLÜ", [
            ("Geçen", _sayi(len(k.get("gecti") or []))),
            ("Elenen", _sayi(uretilen - len(k.get("gecti") or []))),
        ]))

    if sc.get("secilen") is not None:
        bolumler.append(_bolum("ADAY DEĞİŞKEN SETİ", [
            ("Aday", _sayi(sc.get("aday", 0))),
            ("Seçilen", _sayi(sc["secilen"])),
            ("Önem Yöntemi", sc.get("onem_yontemi")),
        ]))

    if md and not md.get("hata"):
        bb, e, d = md.get("baseline", {}), md.get("enhanced", {}), md.get("delta", {})
        ds, ga = md.get("delta_std") or {}, md.get("delta_guven_araligi") or {}

        satirlar, gurultulu = [], []
        for etiket, anahtar in (("ROC-AUC", "auc"), ("Gini", "gini"), ("KS", "ks")):
            if bb.get(anahtar) is None and e.get(anahtar) is None:
                continue
            satir = "%s → %s   Δ %s" % (_ond(bb.get(anahtar), 4),
                                        _ond(e.get(anahtar), 4),
                                        _ond(d.get(anahtar), 4))
            if ds.get(anahtar) is not None:
                satir += " ± %s (std)" % _ond(ds[anahtar], 4)
            aralik = ga.get(anahtar)
            if aralik and len(aralik) == 2 and None not in aralik:
                satir += "   %%95 GA [%s ; %s]" % (_ond(aralik[0], 4),
                                                   _ond(aralik[1], 4))
                if float(aralik[0]) <= 0.0 <= float(aralik[1]):
                    gurultulu.append(etiket)
            satirlar.append((etiket, satir))

        if md.get("tekrar"):
            satirlar.append(("Tekrar", "%s farklı rastgelelik tohumu ile ölçüldü"
                             % _sayi(md["tekrar"])))
        if md.get("hedef_nan_dusen"):
            satirlar.append(("Hedefi boş olan satır",
                             "%s satır ölçüm dışı bırakıldı"
                             % _sayi(md["hedef_nan_dusen"])))

        # ONCE karsilastirma yapildi mi: yeni kolon yoksa iki model aynidir,
        # delta mekanik olarak sifirdir ve guven araligi [0,0] cikar. Bunu
        # gurultu yorumuna sokmak hic yapilmamis bir olcum hakkinda
        # istatistiksel hukum kurmak olurdu.
        if not md.get("karsilastirilabilir", True):
            satirlar.append(("Yorum", md.get("karsilastirma_notu")
                             or "Karşılaştırma yapılamadı."))
        # Guven araligi sifiri iceriyorsa katki gurultuden ayirt EDILEMEZ;
        # bunu ortu bas etmeden yaziyoruz.
        elif gurultulu:
            satirlar.append((
                "Yorum",
                "%s için %%95 güven aralığı sıfırı içeriyor: yeni "
                "değişkenlerin katkısı gürültüden ayırt edilemiyor."
                % " ve ".join(gurultulu)))
        elif ga:
            satirlar.append((
                "Yorum",
                "Güven aralıklarının hiçbiri sıfırı içermiyor: ölçülen "
                "katkı rastgelelik tohumu değişiminden ayırt edilebiliyor."))

        bolumler.append(_bolum("MODEL KARŞILAŞTIRMASI", satirlar))

    if kt.get("satir"):
        bolumler.append(_bolum("DEĞİŞKEN KATALOĞU", [
            ("Kayıt", _sayi(kt["satir"])),
            ("Seçili", _sayi(kt.get("secilen", 0))),
        ]))

    if not bolumler:
        bolumler = [_bolum("DURUM", [("Bilgi", "Henüz bir adım tamamlanmadı.")])]

    sira = adim_sirasi(durum.get("mod"))
    return {"bolumler": bolumler,
            "adim": ADIMLAR[sira[durum["i"]]]["baslik"],
            "adim_no": durum["i"] + 1,
            "toplam": len(sira)}


# ===========================================================================
# ANALIZ MERKEZI SEKMELERI
# ---------------------------------------------------------------------------
# validasyon.panel(durum) ile AYNI kalip: durumdan okur, ekranin cizecegi
# JSON'u doner. Hicbiri veri OKUMAZ / HESAPLAMAZ; gosterilen her sayi ilgili
# plan/uygula adiminda zaten hesaplanip durum'a yazilmistir.
#
# Ortak govde:
#   {"durum": "hazir" | "bekliyor",
#    "bekleme_notu": "...",            # yalnizca bekliyor
#    "kartlar": [{"baslik", "not", "satirlar": [{"etiket", "deger"}]}],
#    "tablo":   {"baslik", "kolonlar", "satirlar", "toplam", "gosterilen"}}
#
# Satir degeri None ise ekranda ∅ cikar; kartin "not" alani o satirin hangi
# adimdan sonra dolacagini soyler.
# ===========================================================================

# Panelde gosterilen tablo satiri sayisi (durum'da saklanan ilk N ile ayni).
PANEL_SATIR = 20


def _yuzde(x, b=1):
    """0.0473 -> '%4,7'. None -> None (ekranda ∅)."""
    if x is None:
        return None
    try:
        return "%" + _ond(100.0 * float(x), b)
    except Exception:
        return None


def _yuzde_dogrudan(x, b=2):
    """Zaten yuzde olarak saklanmis deger: 3.21 -> '%3,21'."""
    if x is None:
        return None
    try:
        return "%" + _ond(float(x), b)
    except Exception:
        return None


# --------------------------------------------------------------------------
# BASLIK BUYUK HARFI  -  kart basliklari ve satir etiketleri
# --------------------------------------------------------------------------
# YALNIZCA ETIKETLER: kart notu ve adim aciklamalari CUMLEDIR, onlara
# dokunulmaz.
#
# Turkce'de baglaclar kucuk kalir; ayrica kisaltmalar ve BUYUK yazilmis
# tablo adlari (MODELLEME_BAZ) oldugu gibi birakilir - str.title() onlari
# "Modelleme_Baz" yapardi.
KUCUK_KALAN = {"ve", "ile", "veya", "ya", "de", "da", "mi", "mı"}


def baslik_bicimi(metin):
    """Her kelimenin ilk harfi buyuk; baglaclar kucuk, BUYUK yazilmis
    sozcukler ve sayilar oldugu gibi."""
    if not metin:
        return metin
    kelimeler = str(metin).split(" ")
    cikti = []
    for i, k in enumerate(kelimeler):
        if not k:
            cikti.append(k)
            continue
        cekirdek = k.strip("()«»,.:;")
        # Zaten BUYUK yazilmis (kisaltma / tablo adi) ya da harf icermiyor
        if cekirdek and (cekirdek.upper() == cekirdek or not cekirdek.isalpha()):
            cikti.append(k)
            continue
        if i and cekirdek.lower() in KUCUK_KALAN:
            cikti.append(k.lower())
            continue
        # Turkce'ye duyarli buyutme: i -> İ
        bas = k[0].replace("i", "İ").upper()
        cikti.append(bas + k[1:])
    return " ".join(cikti)


def _kart(baslik, tanimlar, durum=None):
    """tanimlar: [(etiket, deger, "dolduran adim")]

    Degeri olmayan satirlar ∅ kalir ve kart notu hangi adimdan sonra
    dolacaklarini numarali ve kalin yazar (durum moda gore numarayi
    verir). Adim adi None ise o satir icin not uretilmez.

    BASLIK ve ETIKETLER tek yerde Baslik Buyuk Harfine cevriliyor: her
    kartta tek tek yazmak, bir kartin sessizce kuralin disinda kalmasina
    yol acardi."""
    baslik = baslik_bicimi(baslik)
    satirlar, bekleyen = [], []
    for etiket, deger, adim in tanimlar:
        satirlar.append({"etiket": baslik_bicimi(etiket), "deger": deger})
        if deger in (None, "") and adim and adim not in bekleyen:
            bekleyen.append(adim)

    kart = {"baslik": baslik, "satirlar": satirlar}
    if bekleyen:
        # Kartta satir sirasi akis sirasi degil (Mod C'de "Kayıt yeri"
        # satiri "Hedef değişken"den once geliyor); not AKIS SIRASIYLA.
        bekleyen.sort(key=_akis_sirasi)
        kart["not"] = "Boş satırlar %s %s sonra dolar." % (
            _ad_listesi([_ad_atfi(a, durum) for a in bekleyen]),
            "adımından" if len(bekleyen) == 1 else "adımlarından")
    return kart


def _ad_listesi(adlar):
    """A / A ve B / A, B ve C.

    Turkcede son ikisi "ve" ile,
    oncekiler virgulle baglanir."""
    if len(adlar) <= 1:
        return "".join(adlar)
    return "%s ve %s" % (", ".join(adlar[:-1]), adlar[-1])


def _ad_atfi(ad, durum):
    """Sol panel adini numarali, kalin atifa cevirir:
    **01.4 Örneklem ve Doğrulama Tasarımı**. Ad bu modun akisinda yoksa
    numarasiz, kalin."""
    for a in adim_sirasi((durum or {}).get("mod")):
        if sol_panel_adi(a) == ad:
            return akis_atif.adim(a, durum, satir=True)
    return "**%s**" % ad


def _bekleyen_panel(adim, kartlar=None, durum=None):
    veri = {"durum": "bekliyor",
            "bekleme_notu": "Bu bölüm %s adımından sonra dolar."
                            % _ad_atfi(adim, durum),
            "kartlar": kartlar or []}
    return veri


# --------------------------------------------------------------------------
# VERI sekmesi  (app.js'te data-tab="ozet")
# --------------------------------------------------------------------------
# ADIM ADLARI SOL PANELDEN OKUNUR.
# Kart notu "Boş satırlar «X» adımından sonra dolar" diyor; X sol
# paneldeki is akisinda AYNEN bulunmali. Ad, adim anahtarindan sol
# panelin kurallariyla (gruplu adim -> grup adi) uretilir; biri degisince
# oteki de degisir.
def sol_panel_adi(anahtar):
    """Adimin sol paneldeki is akisinda gorunen adi.

    Gruplu adimlar (kurulum, veri_sec, sozluk_uret, tanimlar,
    sozluk_tanim) sol panelde grubun adiyla TEK satirdir; app.js
    fazlariCiz ayni kurali uyguluyor."""
    _grup, grup_baslik = adim_grubu(anahtar)
    if grup_baslik:
        return grup_baslik
    return (ADIMLAR.get(anahtar) or {}).get("baslik") or anahtar


# Veri setini hangi adim getiriyor - moda gore. B ve D'de tablo
# birlestirme planindan uretiliyor; A ve C'de gruplu adimda seciliyor.
VERI_ADIMI_ANAHTARI = {"A": "kurulum", "B": "ham_veri",
                       "C": "veri_sec", "D": "birlestirme"}
# Sozlugu hangi adim getiriyor: A'da kurulumda secilir; B'de birlestirmede
# kaynak sozluklerden kurulur; C ve D'de veriden uretilir.
SOZLUK_ADIMI_ANAHTARI = {"A": "kurulum", "B": "ham_veri",
                         "C": "sozluk_uret", "D": "sozluk_uret"}


def _veri_adimi(durum):
    return sol_panel_adi(VERI_ADIMI_ANAHTARI.get(
        (durum or {}).get("mod"), "kurulum"))


def _sozluk_adimi(durum):
    return sol_panel_adi(SOZLUK_ADIMI_ANAHTARI.get(
        (durum or {}).get("mod"), "kurulum"))


TANIM_ADIMI = sol_panel_adi("tanimlar")
# AMP_VERISETI / AMP_SOZLUK teyit "Kaydet ve Devam Et" ile yaziliyor
# (bkz. akis_faz01.teyit_uygula); "Kayıt yeri" satiri o adimdan sonra dolar.
KAYIT_ADIMI = sol_panel_adi("teyit")
PROFIL_ADIMI = sol_panel_adi("veri_profili")
SFA_ADIMI = sol_panel_adi("sfa")
BOLME_ADIMI = sol_panel_adi("bolme")

# Sol paneldeki adlarin akis sirasi, uc modun birlesimi. Faz 01'de
# modlar farkli adim tasiyor ama ortak adimlarin sirasi aynı.
_AKIS_ADLARI = []
for _a in (["mod", "ham_veri", "birlestirme", "kurulum", "sozluk_birlestir", "veri_sec",
            "kaynak_sozluk", "sozluk_uret", "tanimlar", "sozluk_tanim",
            "tanimsiz_karar", "sozluk_kontrol", "donem", "parca", "aciklama", "kolon_ad", "teyit",
            "bolme"]
           + [a for a in adim_sirasi(None) if a != "mod"]):
    if sol_panel_adi(_a) not in _AKIS_ADLARI:
        _AKIS_ADLARI.append(sol_panel_adi(_a))
del _a


def _akis_sirasi(ad):
    """Adin sol paneldeki sirasi; listede yoksa en sona."""
    try:
        return _AKIS_ADLARI.index(ad)
    except ValueError:
        return len(_AKIS_ADLARI)


def _tam(x, yedek=None):
    """Sayiya cevrilemeyen degeri PATLAMADAN yedek'e dusurur.

    durum JSON'dan okunur; eski bir oturum dosyasinda ya da elle
    duzeltilmis bir kayitta sayisal alan metin gelebilir."""
    if x is None:
        return yedek
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return yedek


def _oran(pay, payda):
    """pay/payda - payda 0, None ya da metin ise None."""
    p, b = _tam(pay), _tam(payda)
    if p is None or not b:
        return None
    return p / float(b)


def _teyitten_sonra(durum):
    """Degisken Kontrolu kaydedildi mi (AMP_VERISETI yazildi mi)?"""
    amp = ((durum or {}).get("amp_cikti") or {}).get("veri") or {}
    return bool(amp.get("dataset") or amp.get("dosya"))


def _kalan_kolonlar(durum, p):
    """Degisken Kontrolu'nden sonra tabloda KALAN kolonlarin ozeti
    (surec disi dusenler haric, tip secimleri islenmis)."""
    from fe_agent import amp as amp_mod
    ozet = [o for o in (p.get("kolon_ozet") or []) if isinstance(o, dict)]
    dusen = set(amp_mod.dusen_kolonlar(durum, [o.get("ad") for o in ozet]))
    return [o for o in ozet if o.get("ad") not in dusen]


def _tip_dagilimi(p, durum=None):
    """'812 / 218 / 12' - sayisal / kategorik / tarih.

    Kategorik = kolon - sayisal - tarih.

    DEGISKEN KONTROLU'NDEN SONRA tabloda kalan kolonlar ve son tipleri
    sayilir: surec disi kolon duser, tipi degistirilen kolon yeni
    tipinde sayilir."""
    if durum is not None and _teyitten_sonra(durum) and p.get("kolon_ozet"):
        kalan = _kalan_kolonlar(durum, p)
        say = lambda t: sum(1 for o in kalan if o.get("tip") == t)
        return "%s / %s / %s" % (_sayi(say("sayısal")), _sayi(say("kategorik")),
                                  _sayi(say("tarih")))
    kolon = _tam(p.get("kolon_baslangic") or p.get("kolon"))
    if not kolon:
        return None
    sayisal = _tam(p.get("sayisal"), 0)
    tarih = _tam(p.get("tarih"), 0)
    kategorik = max(kolon - sayisal - tarih, 0)
    return "%s / %s / %s" % (_sayi(sayisal), _sayi(kategorik), _sayi(tarih))


def _duplicate_metni(p):
    adet = _tam(p.get("duplicate"))
    if adet is None:
        return None
    oran = _oran(adet, p.get("satir"))
    if oran is None:
        return _sayi(adet)
    return "%s  (%s)" % (_sayi(adet), _yuzde(oran, 2))


def _donem_araligi(p, durum=None):
    # Donem secildi ama tek degerli oldugu icin dusuruldu: bos (Ø) yerine
    # nedeni.
    dusen = (durum or {}).get("_donem_dusuruldu")
    if dusen:
        return "%s tek değerli olduğu için kullanılmadı" % dusen
    if not p.get("donem_min"):
        return None
    if p.get("donem_min") == p.get("donem_maks"):
        return "%s  (tek dönem)" % p["donem_min"]
    return "%s-%s  (%s dönem)" % (p["donem_min"], p["donem_maks"],
                                    _sayi(p.get("donem_adet") or 0))


# --------------------------------------------------------------------------
# KOKEN  -  veri seti ve sozluk NEREDEN geldi
# --------------------------------------------------------------------------
# Her kart iki satir konusuyor:
#   ad    -> platformun uzerinde calistigi seyin ADI (her modda ayni);
#            kaynak tablonun HAM ADI degil
#   köken -> NEREDEN geldigi, ORIJINAL ADIYLA birlikte, cumle olarak
#            (+ sozlukte teyit durumu)
# Adlar akis_durum'dan geliyor: burada bir ETIKET degil, GERCEKTEN
# yazilan tablonun adi duruyor (bkz. akis_faz01.amp_ciktilarini_yaz).
PLATFORM_VERI_ADI = AMP_VERI_ADI
PLATFORM_SOZLUK_ADI = AMP_SOZLUK_ADI


def _yeni_duzen_mi(durum):
    """Calisma BAZ / UPDT duzeninde mi (secim kopyasi <EK>_BAZ_VERI)?"""
    ham = (durum or {}).get("amp_ham") or {}
    # Kopya calisma kaynaginin BAZ verisini paylasir (BAZ hic degismez).
    return str(ham.get("dataset") or "").endswith("_BAZ_VERI")


def _platform_adlari(durum):
    """(veri, sozluk, baz veri, baz sozluk): yeni duzende UPDT ve BAZ adlari,
    eski calismada AMP_VERISETI / AMP_SOZLUK (baz adlari None)."""
    from fe_agent import amp as amp_mod
    if _yeni_duzen_mi(durum):
        return (amp_mod.updt_veri_adi(durum), amp_mod.updt_sozluk_adi(durum),
                (durum.get("amp_ham") or {}).get("dataset"),
                (durum or {}).get("baz_sozluk") or None)
    return PLATFORM_VERI_ADI, PLATFORM_SOZLUK_ADI, None, None


def _adim_gecildi(durum, anahtar):
    """anahtar adimi TAMAMLANDI mi? Adim o modun listesinde yoksa False.

    teyit_adiminda_mi ile ayni kaynaga (adim_sirasi) bakar; oradaki soru
    "su an bu adimda miyiz", buradaki "bu adimi geride mi biraktik"."""
    try:
        sira = adim_sirasi(durum.get("mod"))
        return int(durum.get("i") or 0) > list(sira).index(anahtar)
    except (IndexError, KeyError, TypeError, ValueError):
        return False


def _kaynak_tablolar(durum):
    """Mod C: birlestirme planindaki tablo adlari, iskelet basta.

    Plan kullanicinin onayladigi haliyle durum'da duruyor; lineage
    tablosunu okumaya gerek yok."""
    plan = (durum.get("birlestirme") or {}).get("plan")
    if not isinstance(plan, dict):
        return []
    adlar = []
    ana = plan.get("ana_tablo")
    if isinstance(ana, dict) and ana.get("ad"):
        adlar.append(str(ana["ad"]))
    for k in plan.get("kaynaklar") or []:
        if isinstance(k, dict) and k.get("ad") and str(k["ad"]) not in adlar:
            adlar.append(str(k["ad"]))
    return adlar


# Kart satiri tek satir; dort addan sonrasi sayiya dokuluyor. Tam liste
# lineage tablosunda duruyor ve adim metninde adresi veriliyor.
KOKEN_TABLO_SINIRI = 4


def _kayit_yeri(durum, anahtar):
    """AMP ciktisinin NEREYE yazildigi - sohbete geri donmeden bulunsun.

    Adin ne oldugunu bilmek yetmiyor; akistaki veri setine mi yoksa PROJE_HAFIZASI icindeki
    klasore mi yazildigi da lazim. Teyit kaydedilmeden once bos kalir
    ve kart "«Değişken Listesi ve Tip Kontrolü» adımından sonra dolar" notunu gosterir."""
    from fe_agent import akis_faz01
    kayit = ((durum or {}).get("amp_cikti") or {}).get(anahtar)
    return akis_faz01.amp_nerede(kayit)


def _veri_kokeni(durum):
    """Veri setinin nereden geldigi - tek satir, moda gore.

    ORIJINAL AD BURADA gecer, ayri bir "ad" satirinda degil: kullanici
    hangi tablodan gelindigini bilmeli ama onu bir baslik gibi degil,
    kokenin parcasi olarak gormeli."""
    if durum.get("mod") in BIRLESTIREN_MODLAR:
        adlar = _kaynak_tablolar(durum)
        if not durum.get("veri_seti"):
            # Birlestirme henuz CALISMADI: "Oluşturuldu" demek yanlis;
            # satir bos kalir ve kart notu hangi adimda dolacagini soyler.
            return None
        if not adlar:
            return "Kaynak Tablolardan Oluşturuldu"
        gorunen = ", ".join(adlar[:KOKEN_TABLO_SINIRI])
        if len(adlar) > KOKEN_TABLO_SINIRI:
            gorunen += " ve %s tablo daha" % _sayi(len(adlar) - KOKEN_TABLO_SINIRI)
        return "Kaynak Tablolardan Oluşturuldu: %s" % gorunen
    if durum.get("veri_seti"):
        return "Hazır Veri Seti Seçildi: %s" % durum["veri_seti"]
    return None


def _sozluk_kokeni(durum):
    """Sozlugun nereden geldigi + teyit durumu - tek satir, moda gore.

    Teyit durumu YALNIZCA uretilen sozluklerde yaziliyor: hazir sozlukte
    "teyit" adimi sozlugu dogrulamak degil, kolon tipi/surec disi karari
    vermek icin var."""
    mod = durum.get("mod")
    uretilen = mod in SOZLUK_URETEN_MODLAR
    if mod == "B":
        adlar = sorted(set((durum.get("kaynak_sozlukler") or {}).values()))
        if not (sozluk_gorunen(durum)):
            return None
        if not adlar:
            return "Kaynak Sözlük Seçilmedi; Tanımlar Bu Çalışmada Oluşturuldu"
        return "Kaynak Sözlüklerden Kuruldu: %s" % ", ".join(adlar)
    if durum.get("_sozluksuz"):
        return "Sözlük Seçilmedi; Tanımlar Bu Çalışmada Oluşturuldu"
    if not (sozluk_gorunen(durum)):
        return "Dil Modeli Tarafından Oluşturulacak" if uretilen else None
    if not uretilen:
        return "Hazır Sözlük Seçildi: %s" % sozluk_calisma.sozluk_adi(durum)
    koken = ("Sıfırdan, Dil Modeli Tarafından Oluşturuldu" if mod == "D"
             else "Veri Setinden Dil Modeli Tarafından Oluşturuldu")
    return "%s; %s" % (koken, "Teyit Edildi" if _adim_gecildi(durum, "teyit")
                       else "Teyit Edilecek")


def _hedef_tipi(p):
    if p.get("hedef_tip") == "binary":
        return "İki sınıflı (0/1)"
    ozet = p.get("hedef_ozet")
    return ozet or None


def _hedef_orani(p):
    """Pozitif oran ve sayilar; iki sinifli olmayan hedefte None."""
    if p.get("hedef_tip") != "binary" or p.get("event_rate") is None:
        return None
    oran = "%%%s" % _ond(p.get("event_rate"), 2)
    pozitif, satir = p.get("hedef_pozitif"), p.get("satir")
    if pozitif is None or not satir:
        return oran
    return "%s · %s / %s" % (oran, _sayi(pozitif), _sayi(satir))


def _segment_metni(p, durum):
    """"SEGMENT_KOD · 5 segment"; segment secilmediyse None."""
    seg = (durum.get("meta") or {}).get("segment")
    if not seg:
        return None
    adet = p.get("segment_adet")
    return "%s · %s segment" % (seg, _sayi(adet)) if adet else seg


def veri_paneli(durum):
    """VERI sekmesi. Tek seferde dolmaz: veri seti secilince boyutlar,
    tanimlar girilince hedef satirlari, profil calisinca null orani dolar."""
    p = durum.get("profil") or {}
    kolon = _tam(p.get("kolon_baslangic") or p.get("kolon"))
    satir = _tam(p.get("satir"))

    boyut = ("%s × %s" % (_sayi(satir), _sayi(kolon))
             if satir and kolon else None)
    amp =(durum.get("amp_cikti") or {}).get("veri") or {}
    if boyut and _teyitten_sonra(durum):
        dusen = _tam(amp.get("dusen_kolon"), 0) or 0
        boyut = "%s × %s" % (_sayi(satir), _sayi(max(kolon - dusen, 0)))
        if dusen:
            boyut += "  (%s süreç dışı düşürüldü)" % _sayi(dusen)

    kimlik_dup = _tam(p.get("duplicate_kimlik"))
    veri_adimi = _veri_adimi(durum)
    veri_kart = _kart("Veri Seti", [
        # HAM AD DEGIL platformun adi; hangi tablodan gelindigi
        # "Köken" satirinda, cumle icinde yaziyor.
        ("Veri Seti", _platform_adlari(durum)[0] if durum.get("veri_seti") else None,
         veri_adimi),
        ("Baz Veri", _platform_adlari(durum)[2],
         veri_adimi if not (durum.get("amp_ham") and not _yeni_duzen_mi(durum)) else None),
        ("Köken", _veri_kokeni(durum), veri_adimi),
        ("Kayıt Yeri", _kayit_yeri(durum, "veri"), KAYIT_ADIMI),
        ("Satır × Kolon", boyut, veri_adimi),
        # Veri setinin Dataiku'daki dosya boyutu ve tam veri islerinin
        # motoru (bkz. motor.py). Sohbette ayrica yazilmaz; ozet sag
        # panelde.
        ("Dosya Boyutu", motor_mod.boyut_metni(p.get("dosya_boyutu"))
         if p.get("motor") else None, veri_adimi),
        ("Motor", motor_mod.AD.get(p.get("motor")), veri_adimi),
        ("Sayısal / Kategorik / Tarih", _tip_dagilimi(p, durum), veri_adimi),
        ("Tekrarlı Satır", _duplicate_metni(p), veri_adimi),
        ("Kimlik Bazlı Tekrar",
         None if kimlik_dup is None else _sayi(kimlik_dup), TANIM_ADIMI),
        # Null orani veri seti profilinden (tam tablo), secimle birlikte dolar.
        ("Toplam Null Oranı", _yuzde(p.get("null_oran"), 2), veri_adimi),
        ("Model Tipi", model_tipi_adi(durum) or None, TANIM_ADIMI),
        ("Hedef Değişken",
         (durum.get("meta") or {}).get("target"), TANIM_ADIMI),
        # Oran sayilarla birlikte: "%3,21 · 12.345 / 384.567".
        ("Hedef Tipi", _hedef_tipi(p), TANIM_ADIMI),
        ("Hedef Oranı", _hedef_orani(p), TANIM_ADIMI),
        ("Dönem Aralığı", _donem_araligi(p, durum), TANIM_ADIMI),
        ("Segment", _segment_metni(p, durum), TANIM_ADIMI),
    ], durum)

    kartlar = [veri_kart]
    if not satir:
        return _bekleyen_panel(veri_adimi, kartlar, durum)
    return {"durum": "hazir", "kartlar": kartlar}


# --------------------------------------------------------------------------
# VERI & SOZLUK sekmesi  (app.js'te data-tab="ozet")
# --------------------------------------------------------------------------
# NEDEN AYRI BIR FONKSIYON
#   veri_paneli ayrica KULLANILIYOR (hazirlik_paneli ile birlikte
#   test edilebilir kucuk parca olarak). veri_sozluk_paneli onun ciktisini
#   ALIR, uzerine sozluk kartini ve feature tablosunu ekler. Boylece iki
#   sekme arasinda kart kopyalamak gerekmiyor.
#
# NEDEN TABLO BURADA URETILIYOR, VERI OKUNMUYOR
#   feature_tablo veri setinin BUTUN kolonlarini listeler - 1.042 satir
#   olabilir - ve her /analiz cagrisinda yeniden uretilir. Kaynagi
#   durum["profil"]["kolon_ozet"] (profil adiminda bir kez cikarildi),
#   sozluk calisma kopyasi (kucuk CSV, kisa omurlu onbellekli) ve
#   durum["sfa"]["ilk20"]. Hicbir yerde veri seti okunmaz.
# --------------------------------------------------------------------------

# IV / C degerleri durum'da yalnizca SFA'nin ilk N satiri icin duruyor
# (tam tablo dataset'te). Tabloda gorunmeyen satirlarin iv/c alani
# sozlesme geregi null kalir.
#
# UC KOLON: degisken, tip, sozluk tanimi.
#   Bu panel bolme oncesi SON TEYIT yuzeyi: kullanici burada kolonu
#   gorur, tanimini duzeltir, surec disina alir. DURUM satirin
#   govdesinde (surec disi satir soluk ciziliyor) ama kendi kolonu yok.
#   Baslik "DEĞİŞKEN": ekranin geri kalani ve sozluk bu kelimeyi
#   kullaniyor. NULL %% kolonu KARARIN VERILDIGI yerde, sohbetteki teyit
#   tablosunda - surec disi birakma karari orada veriliyor ve oran tam o
#   kutunun solunda duruyor. Satir govdesi null_oran'i tasiyor: satira
#   tiklaninca acilan detayda ve null esigi suzgecinde kullaniliyor.
FEATURE_KOLONLARI = ["DEĞİŞKEN", "TİP", "SÖZLÜK TANIMI"]

DURUM_TANIMLI = "tanımlı"
DURUM_YOK = "sözlükte yok"
DURUM_HARIC = "süreç dışı"


def _sozluk_kayitlari(durum):
    """Sozlukten {degisken: (tanim, kategori)} haritasi + kaynak bilgisi.

    Doner: (harita, kategoriler, tanim_sayisi, kopya_mi).
    Ayni degisken sozlukte iki kez geciyorsa ILK satir kazanir; ikincisi
    sessizce yutulmaz, kategori yazma tarafinda her iki satir da
    guncelleniyor (bkz. sozluk_calisma._uygula)."""
    tablo, kopya_mi = sozluk_calisma.sozluk_tablosu(durum)
    if tablo is None or not len(tablo):
        return {}, [], 0, kopya_mi

    ad_kolon = sozluk_calisma.degisken_kolonu_bul(tablo)
    tanim_kolon = sozluk_calisma.tanim_kolonu_bul(tablo)
    kat_kolon = sozluk_calisma.kategori_kolonu_bul(tablo)
    if ad_kolon is None:
        return {}, [], int(len(tablo)), kopya_mi

    harita, kategoriler = {}, []
    for _, r in tablo.iterrows():
        ad = str(r[ad_kolon]).strip()
        if not ad or ad in harita:
            continue
        # BOS TANIM "nan" DEGILDIR. Tanim hucresi duzenlenebilir
        # (kullanici yanlis bir tanimi silebilir); bos hucre bos tanimdir.
        tanim = ""
        if tanim_kolon:
            ham = r[tanim_kolon]
            tanim = "" if pd.isna(ham) else str(ham).strip()
        kategori = sozluk_calisma.kategori_sadelestir(
            r[kat_kolon] if kat_kolon else None)
        harita[ad] = (tanim or None, kategori)
        if kategori not in kategoriler:
            kategoriler.append(kategori)

    kategoriler = sorted(k for k in kategoriler
                         if k != sozluk_calisma.KATEGORISIZ)
    kategoriler.append(sozluk_calisma.KATEGORISIZ)
    return harita, kategoriler, int(len(tablo)), kopya_mi


def _sfa_haritasi(durum):
    """FEATURE -> (iv, c). Kaynak: durum["sfa"]["ilk20"]."""
    harita = {}
    for r in ((durum.get("sfa") or {}).get("ilk20") or []):
        if isinstance(r, dict) and r.get("FEATURE"):
            harita[str(r["FEATURE"])] = (r.get("IV"), r.get("C_VALUE"))
    return harita


def _kolon_listesi(durum, sozluk_harita):
    """Tabloda satir acilacak kolonlar, veri setindeki SIRAYLA.

    Once profil adiminin birakttigi kolon ozeti; o yoksa (veri seti henuz
    okunmadi) sozlukteki degiskenler. Ikisi de yoksa tablo bos kalir.
    01.2.3.1'de veri setinden cikarilan kolonlar listede olmaz."""
    cikan = cikarilan_kolonlar(durum)
    ozet = (durum.get("profil") or {}).get("kolon_ozet") or []
    if ozet:
        return [o for o in ozet if isinstance(o, dict) and o.get("ad")
                and str(o["ad"]) not in cikan]
    # Veri seti henuz profillenmedi: sozluk ne diyorsa onu goster.
    return [{"ad": ad, "tip": None, "null_oran": None, "tekil": None,
             "ornek": None} for ad in sozluk_harita if str(ad) not in cikan]


def _duzenleme_notu(durum, kopya_mi):
    """Tanim hucresi neden salt okunur? Duzenlenebilirse bos dize."""
    if kopya_mi:
        return ""
    if not sozluk_calisma.sozluk_adi(durum):
        return ("Sözlük henüz bağlanmadı; tanımlar salt okunur. "
                "%s adımında bir sözlük seçin."
                % akis_atif.adim("tanimlar", durum, satir=True))
    return ("Sözlük çalışma kopyası oluşturulamadı (proje hafızasına "
            "yazılamıyor); tanımlar salt okunur. Orijinal sözlüğe "
            "hiçbir koşulda yazılmaz.")


def feature_tablo(durum):
    """VERI & SOZLUK sekmesindeki duzenlenebilir degisken tablosu.

    Bicimleme YAPILMAZ: null_oran ham oran (0–1), iv/c yoksa None.
    Ekranin sanallastirdigi ham veridir.

    Satirda kategori, tekil ve ornek deger yok. "durum" alani surec disi
    satiri soluk cizmek ve onay kutusunu isaretli getirmek icin
    gerekiyor; kendi kolonu yok. iv/c SFA'dan gelir, tablonun degil
    satir detayinin verisidir."""
    sozluk_harita, _kategoriler, _, kopya_mi = _sozluk_kayitlari(durum)
    sfa_harita = _sfa_haritasi(durum)
    haric = set(durum.get("haric_kolonlar") or [])
    kolon_listesi = _kolon_listesi(durum, sozluk_harita)
    # 02.1 onayinda UPDT veriden cikan kolonlar Guncel listede yok.
    try:
        from fe_agent import amp as amp_mod
        dusen = amp_mod.updt_dusen_kolonlar(durum)
    except Exception:
        dusen = set()
    if dusen:
        kolon_listesi = [o for o in kolon_listesi if str(o.get("ad")) not in dusen]
    # 01.2.4 SONUCLARI HEMEN GORUNUR: yeni ad (01.2.4.4 onayi; AMP_VERISETI
    # 01.3'te bu adla yazilir) ve kolon karti (01.2.4.3 onayi). Tanim zaten
    # calisma kopyasindan (onayli aciklama oraya yazildi).
    yeni_ad = _uygulanacak_adlar(durum, [str(o.get("ad")) for o in kolon_listesi])
    kartlar = _onayli_kolon_kartlari(durum)
    # ESKI AD VE ESKI ACIKLAMA: UPDT veri yeni adla yazildiktan sonra kolon
    # yeni adla gelir; eski ad durumdaki eslemeden (ve kolon ozetinden),
    # eski aciklama sozlugun secim anindaki aciklamasindan (ILK_ACIKLAMA).
    eski_ad = {str(y): str(e) for e, y in (durum.get("_amp_yeniden_ad") or {}).items()}
    for o in kolon_listesi:
        if o.get("eski_ad") and str(o["eski_ad"]) != str(o.get("ad")):
            eski_ad.setdefault(str(o.get("ad")), str(o["eski_ad"]))
    ilk_tanim = _ilk_tanimlar(durum)

    satirlar = []
    for o in kolon_listesi:
        ad = str(o.get("ad"))
        tanim, _kategori = sozluk_harita.get(
            ad, (None, sozluk_calisma.KATEGORISIZ))
        if ad in haric:
            satir_durum = DURUM_HARIC
        elif ad in sozluk_harita:
            satir_durum = DURUM_TANIMLI
        else:
            satir_durum = DURUM_YOK
        iv, c = sfa_harita.get(ad, (None, None))
        satir = {
            "feature": ad,
            "tip": o.get("tip"),
            "tanim": tanim,
            "null_oran": o.get("null_oran"),
            "durum": satir_durum,
            "iv": iv,
            "c": c,
        }
        if yeni_ad.get(ad):
            satir["yeni_ad"] = yeni_ad[ad]
        eski = eski_ad.get(ad, "")
        if eski and eski != ad:
            satir["eski_ad"] = eski
        k = kartlar.get(ad) or (kartlar.get(eski) if eski else None)
        if k:
            satir["kart"] = k
        # Eski aciklama: secim anindaki aciklama (eski adla, yoksa adla);
        # yoksa kolon kartinin duzenleme oncesi aciklamasi. Yalniz guncel
        # tanimdan farkliysa.
        et = (ilk_tanim.get(eski.upper()) if eski else None) or ilk_tanim.get(ad.upper()) \
            or (k or {}).get("orijinal") or ""
        if et and et.strip() != str(tanim or "").strip():
            satir["eski_tanim"] = et
        satirlar.append(satir)

    # 02.1'de uretilen yeni kolonlar (cozum ve duzeltme bayraklari): UPDT
    # sozlukteki satirlariyla, listenin sonunda.
    try:
        from fe_agent import amp as amp_mod
        ek = amp_mod.updt_sozluk_ek(durum)
    except Exception:
        ek = []
    var = {str(s_["feature"]) for s_ in satirlar}
    # 01.4'un ekledigi bolme kolonu (_SPLIT): UPDT sozlukte oldugu gibi
    # panelde de, aciklamasiyla.
    try:
        from fe_agent import amp_pandas
        from fe_agent.akis_faz01 import SPLIT_ACIKLAMA
        if amp_mod.updt_split_var(durum):
            ek = [{"DEGISKEN": amp_pandas.SPLIT_KOLON, "TIP": "kategorik",
                   "ACIKLAMA": SPLIT_ACIKLAMA, "NULL_ORANI": 0.0,
                   "_uretilen": "01.4 Örneklem ve Doğrulama Tasarımı adımında eklendi"}] + list(ek)
    except Exception:
        pass
    # Listede zaten olan (kolon ozetinde gelen) uretilmis kolonun sozlukte
    # tanimi yoksa uretim aciklamasi yazilir.
    ek_harita = {str(x["DEGISKEN"]): x for x in ek}
    for s_ in satirlar:
        x = ek_harita.get(str(s_["feature"]))
        if x and not str(s_.get("tanim") or "").strip():
            s_["tanim"] = x.get("ACIKLAMA") or None
            s_["durum"] = DURUM_TANIMLI if s_.get("durum") != DURUM_HARIC else s_["durum"]
            s_["uretilen"] = x.get("_uretilen") or ("02.1 adımında %s kolonundan üretildi"
                                                    % x.get("KAYNAK_KOLON", ""))
    for x in ek:
        if str(x["DEGISKEN"]) in var:
            continue
        satirlar.append({"feature": str(x["DEGISKEN"]), "tip": x.get("TIP"),
                         "tanim": x.get("ACIKLAMA") or None, "null_oran": x.get("NULL_ORANI"),
                         "durum": DURUM_TANIMLI, "iv": None, "c": None,
                         "uretilen": x.get("_uretilen") or ("02.1 adımında %s kolonundan üretildi"
                                                            % x.get("KAYNAK_KOLON", ""))})

    return {
        "kolonlar": list(FEATURE_KOLONLARI),
        "satirlar": satirlar,
        "toplam": len(satirlar),
        # Sozluk tanimi YALNIZCA calisma kopyasina yazilabilir. Kopya
        # yoksa hucre salt-okunur olmali; aksi halde kullanici yazdigini
        # saniyor. Kopya kayipsa sozluk_tablosu onu YENIDEN KURMAYI
        # deniyor (bkz. sozluk_calisma._kopyayi_kurtar); buraya False
        # dusuyorsa gercekten yazacak yer yok.
        "duzenlenebilir": bool(kopya_mi),
        "duzenleme_notu": _duzenleme_notu(durum, kopya_mi),
        # PLATFORMUN ADI, ham ad degil: hemen yanindaki kart da
        # "Sözlük: AMP_SOZLUK" diyor. Hangi sozlukten gelindigi kartin
        # "Köken" satirinda yaziyor.
        "sozluk_kaynak": (_platform_adlari(durum)[1]
                          if sozluk_calisma.sozluk_adi(durum) else None),
        # Baz sozluk (yeni duzen): Veri ve Sözlük'te Güncel / Baz secimi.
        "sozluk_baz": _platform_adlari(durum)[3],
    }


def _ilk_tanimlar(durum):
    """{KOLON_BUYUK: aciklama}: sozlugun secim anindaki aciklamalari
    (calisma kopyasinin ILK_ACIKLAMA kolonu); yoksa {}."""
    try:
        ilk = sozluk_calisma.ilk_sozluk_df(durum)
    except Exception:
        return {}
    if ilk is None or not len(ilk):
        return {}
    cikti = {}
    for a, t in zip(ilk["DEGISKEN"], ilk["ACIKLAMA"]):
        if t is None or (isinstance(t, float) and t != t):
            continue
        t = str(t).strip()
        if t and t.lower() != "nan":
            cikti.setdefault(str(a).strip().upper(), t)
    return cikti


def _uygulanacak_adlar(durum, adlar):
    """{eski: yeni}: 01.2.4.4'te onaylanan ve AMP_VERISETI'ne uygulanacak
    adlar (rol ve surec disi kolonlar haric; bkz. amp.yeniden_ad_esleme)."""
    if not durum.get("kolon_yeni_ad"):
        return {}
    try:
        from fe_agent import amp as amp_mod
        return amp_mod.yeniden_ad_esleme(durum, adlar)
    except Exception:
        return {}


def _onayli_kolon_kartlari(durum):
    """{kolon: {"orijinal", "kart": {alan: metin}, "ek", "not"}}: 01.2.4.3'te
    onaylanan kolon kartlari (bos alanlar yok). Onay yoksa {}."""
    try:
        from fe_agent import akis_faz01
        onay = akis_faz01.aciklama_onayi(durum)
    except Exception:
        return {}
    cikti = {}
    for kolon, o in (onay or {}).items():
        if not isinstance(o, dict):
            continue
        x = {"orijinal": str(o.get("orijinal") or ""),
             "kart": {a: str(m) for a, m in (o.get("kart") or {}).items() if str(m or "").strip()},
             "ek": str(o.get("ek") or ""), "not": str(o.get("not") or "")}
        cikti[str(kolon)] = {a: v for a, v in x.items() if v}
    return cikti


def adim_0124_ozeti(durum):
    """VERI & SOZLUK sekmesinde Degisken Listesi'nin altinda 01.2.4'te
    onaylananlar (yalniz onaylanan bolumler doner):
      donem   : [{kalip, anlam, tur, degerler {deger: anlam}, ayrilan [deger]
                  (gruptan ayrilan degerler), kosullu {PARCA: anlam}}]
      parcalar: [{parca, anlam, tur, kolon}] (kolon: veri setinde kac
                  kolonun adinda geciyor)
      kolon_ad: {sira [yer adi], yazilis [{kalip, yazilis}], eklenen
                  [{anlam, kisaltma, tur, kolon}], degisen (kac kolonun adi
                  degisti)}
    Yer tutuculu metinler ic haliyle; ekran [sayı] gosterir."""
    cikti = {}
    bilgi = durum.get("donem_bilgisi") if isinstance(durum.get("donem_bilgisi"), dict) else {}
    if bilgi:
        try:
            from fe_agent.akis_faz01 import ZAMAN_TUR_ADI
            from fe_agent import donem_tur
        except Exception:
            ZAMAN_TUR_ADI = {}
        turler = durum.get("donem_turleri") or {}
        degerler = durum.get("donem_deger_anlam") or {}
        ayrilan = durum.get("donem_ayrilan") or {}
        kosul = durum.get("donem_kosul") or {}
        cikti["donem"] = [{"kalip": k, "anlam": str(a),
                           "tur": ("Kolona göre" if donem_tur.birimli_mi(k) else
                                   ZAMAN_TUR_ADI.get(turler.get(k) or "pencere", "")),
                           "degerler": dict(degerler.get(k) or {}),
                           "ayrilan": sorted(map(str, ayrilan.get(k) or [])),
                           "kosullu": dict(kosul.get(k) or {})}
                          for k, a in sorted(bilgi.items())]
    parca = durum.get("parca_bilgisi") if isinstance(durum.get("parca_bilgisi"), dict) else {}
    if parca:
        try:
            from fe_agent import parca as parca_mod
            tur_ad = {k: a for k, a, _c in parca_mod.TURLER}
            toklar = parca_mod.toklar
        except Exception:
            tur_ad, toklar = {}, (lambda ad: str(ad).upper().split("_"))
        ozet = (durum.get("profil") or {}).get("kolon_ozet") or []
        sayi = {}
        for o in ozet:
            if isinstance(o, dict) and o.get("ad"):
                for t in set(toklar(str(o["ad"]))):
                    sayi[t] = sayi.get(t, 0) + 1
        cikti["parcalar"] = sorted(
            [{"parca": p, "anlam": str(x.get("anlam") or ""),
              "tur": tur_ad.get(x.get("tur"), str(x.get("tur") or "")), "kolon": sayi.get(p, 0)}
             for p, x in parca.items() if isinstance(x, dict) and str(x.get("anlam") or "").strip()],
            key=lambda x: (-x["kolon"], x["parca"]))
    if "kolon_yeni_ad" in durum and isinstance(durum.get("_kolon_ad_karari"), dict):
        try:
            from fe_agent import parca as parca_mod
            yer_ad = dict(parca_mod.AD_YERLERI)
            sira = parca_mod.sira_temizle(durum["_kolon_ad_karari"].get("sira"))
        except Exception:
            yer_ad, sira = {}, []
        cikti["kolon_ad"] = {
            "sira": [yer_ad.get(y, y) for y in sira],
            "yazilis": [{"kalip": k, "yazilis": v}
                        for k, v in sorted((durum.get("donem_ad_yazilis") or {}).items())],
            "eklenen": list(durum.get("kolon_ad_eklenen") or []),
            "degisen": len(_uygulanacak_adlar(durum, [
                str(o["ad"]) for o in ((durum.get("profil") or {}).get("kolon_ozet") or [])
                if isinstance(o, dict) and o.get("ad")]))}
    return cikti


def sozluk_kapsami(durum):
    """Sozluk kapsami, VERI SETIYLE KARSILASTIRILARAK.

    Doner: (kolonlar, tanimli, tanimsiz)
      kolonlar : veri setinin kolon adlari (profil kolon ozetinden)
      tanimli  : bunlardan sozlukte DOLU bir aciklamasi olanlar
      tanimsiz : adi sozlukte hic gecmeyen YA DA aciklamasi BOS olanlar

    TEK KAYNAK: kapsam hesabi yapan her yer buradan geciyor.

    NEDEN "ADI GECIYOR" YETMIYOR
      Sozlukte satiri olup ACIKLAMASI BOS olan kolon tanimli sayilmaz:
      kullanici icin "tanım yok" demek, o kolonun ne oldugunu
      bilmiyor olmak demek. Sozlukte bos bir satir bunu degistirmiyor.

    Kolon ozeti henuz yoksa (veri seti okunmadan once) uc bos liste
    doner; cagiran taraf ∅ gosterir. 01.2.3.1'de veri setinden cikarilan
    kolonlar sayilmaz."""
    p = (durum or {}).get("profil") or {}
    ozet = p.get("kolon_ozet")
    cikan = cikarilan_kolonlar(durum)
    kolonlar = [str(o["ad"]) for o in (ozet if isinstance(ozet, list) else [])
                if isinstance(o, dict) and o.get("ad") and str(o["ad"]) not in cikan]
    if not kolonlar:
        return [], [], []
    harita, _kat, _adet, _kopya = _sozluk_kayitlari(durum)
    tanimli, tanimsiz = [], []
    for ad in kolonlar:
        kayit = harita.get(ad)
        # harita[ad] = (tanim or None, kategori) - bos tanim None gelir
        if kayit and kayit[0]:
            tanimli.append(ad)
        else:
            tanimsiz.append(ad)
    return kolonlar, tanimli, tanimsiz


def _sozluk_karti(durum):
    # KAPSAM CANLI HESAPLANIR ve VERI SETIYLE KARSILASTIRILIR. Uc satir da
    # ayni kaynaktan (sozluk_kapsami) geliyor, birlikte hareket ediyorlar.
    kolonlar, tanimli, tanimsiz = sozluk_kapsami(durum)
    # YALNIZCA SURECTE KALAN KOLONLAR sayilir; surec disi kolonlar
    # AMP_SOZLUK'te isaretiyle durur ama tabloda yoktur. Kac tane oldugu
    # Tanım Sayısı satirinda ayrica yazar.
    disi = set(map(str, durum.get("haric_kolonlar") or [])) & set(kolonlar)
    kolonlar = [k for k in kolonlar if k not in disi]
    tanimli = [k for k in tanimli if k not in disi]
    tanimsiz = [k for k in tanimsiz if k not in disi]
    kapsam = (round(100.0 * len(tanimli) / len(kolonlar), 1)
              if kolonlar else None)
    tanim_sayisi = None
    cikan = cikarilan_kolonlar(durum)
    if kolonlar or disi:
        tanim_sayisi = _sayi(len(tanimli)) + (
            "  · %s süreç dışı" % _sayi(len(disi)) if disi else "") + (
            "  · %s kolon çıkarıldı" % _sayi(len(cikan)) if cikan else "")

    sozluk_adimi = _sozluk_adimi(durum)
    return _kart("Değişken Sözlüğü", [
        # HAM AD DEGIL platformun adi; hangi sozlukten gelindigi
        # "Köken" satirinda, cumle icinde yaziyor.
        ("Sözlük",
         _platform_adlari(durum)[1] if sozluk_calisma.sozluk_adi(durum) else None,
         sozluk_adimi),
        ("Baz Sözlük", _platform_adlari(durum)[3],
         sozluk_adimi if not (durum.get("amp_ham") and not _yeni_duzen_mi(durum)) else None),
        ("Köken", _sozluk_kokeni(durum), sozluk_adimi),
        ("Kayıt Yeri", _kayit_yeri(durum, "sozluk"), KAYIT_ADIMI),
        ("Tanım Sayısı", tanim_sayisi,
         sozluk_adimi),
        ("Kapsam", _yuzde_dogrudan(kapsam, 1), sozluk_adimi),
        ("Sözlükte Olmayan Değişken Sayısı",
         _sayi(len(tanimsiz)) if kolonlar else None, sozluk_adimi),
    ] + _esitleme_satiri(durum, sozluk_adimi), durum)


def _esitleme_satiri(durum, sozluk_adimi):
    """Calisma kopyasinin veri setiyle esitlenmesi (bkz. sozluk_calisma.
    veri_setiyle_esitle): cikarilan ve eklenen satir sayisi."""
    e = durum.get("_sozluk_esitleme")
    if not isinstance(e, dict):
        return []
    parca = ["%s satır çıkarıldı" % _sayi(e.get("dusen", 0)),
             "%s kolon eklendi" % _sayi(e.get("eklenen", 0))]
    if e.get("duzeltilen"):
        parca.append("%s ad düzeltildi" % _sayi(e["duzeltilen"]))
    return [("Veri Setiyle Eşitleme", " · ".join(parca), sozluk_adimi)]


def teyit_adiminda_mi(durum):
    """Bolme oncesi sozluk teyidi adimi ACIK mi?

    Panelin o adimda NASIL cizilecegini belirliyor (bkz.
    veri_sozluk_paneli / kart_kat). Adim anahtarina bakar, kartin
    ekranda olup olmadigina degil: kullanici sekme degistirip geri
    gelse de ayni cevabi verir."""
    try:
        sira = adim_sirasi(durum.get("mod"))
        return sira[int(durum.get("i") or 0)] == "teyit"
    except (IndexError, KeyError, TypeError, ValueError):
        return False


def veri_sozluk_paneli(durum):
    """VERI & SOZLUK sekmesi: veri_paneli kartlari + sozluk karti + tablo.

    KARTLAR KATLANMAZ: sozluk teyidi SOHBET BLOGUNDA yapiliyor; bu panel
    yalnizca aciklama veriyor, burada gizlenecek bir karar yok."""
    temel = veri_paneli(durum)
    veri = dict(temel)
    veri["kartlar"] = list(temel.get("kartlar") or []) + [_sozluk_karti(durum)]
    tablo = feature_tablo(durum)
    # EXCEL INDIRME KAPISI: liste ancak sozluk teyidi KAYDEDILDIKTEN
    # sonra indirilebilir. Kaydedilmemis bir liste,
    # henuz verilmemis karari dosyaya yazmak olurdu. Bayrak tabloyla
    # birlikte geliyor ki panel her cizimde dogru durumu gostersin.
    tablo["excel_hazir"] = bool(durum.get("teyit"))
    try:
        tablo["ozet_0124"] = adim_0124_ozeti(durum)
    except Exception:
        tablo["ozet_0124"] = {}
    veri["feature_tablo"] = tablo
    return veri


# --------------------------------------------------------------------------
# EKSIK DEGER sekmesi
# --------------------------------------------------------------------------
def _en_yuksek_null(p, en_yuksek):
    """En cok bos kolon."""
    if en_yuksek is None:
        return None
    if not en_yuksek or not p.get("null_maks_kolon"):
        return "null içeren kolon yok"
    return "%s  -  %s" % (_yuzde(en_yuksek, 1), p["null_maks_kolon"])


def eksik_paneli(durum):
    """EKSIK DEGER sekmesi. Kaynak: veri_profili_uygula'nin durum'a yazdigi
    ilk 20 satir ve null dagilim ozeti; tam tablo dataset'te kalir."""
    p = durum.get("profil") or {}
    ilk20 = p.get("eksik_ilk20")
    if not p.get("null_ozet") and not ilk20:
        return _bekleyen_panel(PROFIL_ADIMI, durum=durum)

    n = p.get("null_ozet") or {}
    toplam_kolon = _tam(p.get("profil_kolon"), 0)
    nullu_olan = _tam(p.get("null_kolon_adet"))
    en_yuksek = p.get("null_maks")
    nullu_oran = _oran(nullu_olan, toplam_kolon)

    ozet_kart = _kart("Eksik değer özeti", [
        ("İncelenen Kolon", _sayi(toplam_kolon), PROFIL_ADIMI),
        ("Null İçeren Kolon",
         None if nullu_olan is None
         else "%s  (%s)" % (_sayi(nullu_olan),
                            _yuzde(nullu_oran, 1) if nullu_oran is not None
                            else "-"), PROFIL_ADIMI),
        ("Toplam Null Oranı", _yuzde(p.get("null_oran"), 2), PROFIL_ADIMI),
        ("En Yüksek Null Oranı", _en_yuksek_null(p, en_yuksek), PROFIL_ADIMI),
        ("Aşırı Null Eşiğini Aşan", _sayi(_tam(p.get("asiri_null_adet"), 0)),
         PROFIL_ADIMI),
    ], durum)

    dagilim_kart = _kart("Null oranı dağılımı", [
        ("Hiç Null Yok", _sayi(_tam(n.get("hic_null_yok"), 0)), PROFIL_ADIMI),
        ("Az  (≤ %5)", _sayi(_tam(n.get("az"), 0)), PROFIL_ADIMI),
        ("Orta  (%5-%50)", _sayi(_tam(n.get("orta"), 0)), PROFIL_ADIMI),
        ("Aşırı  (> %50)", _sayi(_tam(n.get("asiri"), 0)), PROFIL_ADIMI),
    ], durum)

    satirlar = [[r.get("FEATURE"), r.get("TYPE"),
                 _sayi(_tam(r.get("NULL_COUNT"), 0)),
                 _yuzde(r.get("NULL_RATIO"), 1) or "-",
                 _sayi(_tam(r.get("UNIQUE"), 0)),
                 r.get("DURUM") or ""]
                for r in (ilk20 or [])]

    return {
        "durum": "hazir",
        "kartlar": [ozet_kart, dagilim_kart],
        "tablo": {
            "baslik": "Null Oranına Göre İlk %d Kolon" % len(satirlar),
            "kolonlar": ["FEATURE", "TİP", "NULL", "NULL ORANI",
                         "TEKİL", "DURUM"],
            "satirlar": satirlar,
            "toplam": toplam_kolon,
            "gosterilen": len(satirlar),
        },
    }


# --------------------------------------------------------------------------
# HAZIRLIK sekmesi
# --------------------------------------------------------------------------
# eksik_paneli hem tek basina test ediliyor hem de bu sekme onu kaynak
# olarak kullaniyor; ayni kart kodu iki yerde tutulmaz.
# --------------------------------------------------------------------------
# Bolme degistirilince gecersiz kalan adimlarin durum anahtarlari.
# Profil BURADA YOK: profil tum satirlarda olculuyor, bolmeden etkilenmiyor.
# "uretilen": kural tabanli uretim winsor / sira parametrelerini Train
# (MS)'den ogreniyor; uretim de bolmeye bagli.
BOLME_BAGIMLI = ("uretilen", "sfa", "stabilite", "baz", "kalite", "secim", "model",
                 "final")
BOLME_BAGIMLI_ADI = {"uretilen": "Değişken Üretimi"}


def _bolme_kilidi(durum):
    """(kilitli, neden). Bolme uygulanmis VE bolmeye bagli bir adim
    calismissa form kilitlenir: degistirmek o analizleri gecersiz kilar."""
    b = durum.get("bolme") or {}
    if not b.get("kalici"):
        return False, ""
    # AKIS BOLME ADIMINDA YA DA GERISINDEYSE KILIT YOK. Kullanici "Geri
    # Dön" ile bu adima BILEREK dondu. Bolme yeniden uygulaninca SFA ve sonrasi zaten
    # yeniden hesaplanir. Kilit yalnizca akis bolmeyi GECMISKEN, sag
    # paneldeki formdan degistirmede gecerli.
    sira = adim_sirasi(durum.get("mod"))
    try:
        i = int(durum.get("i") or 0)
    except (TypeError, ValueError):
        i = 0
    if "bolme" in sira and i <= sira.index("bolme"):
        return False, ""
    calisan = [k for k in BOLME_BAGIMLI if durum.get(k)]
    if not calisan:
        return False, ""
    return True, ("Bölme uygulandı ve sonraki adımlar bu bölme üzerinde "
                  "çalıştı (%s). Bölmeyi değiştirmek bu analizleri geçersiz "
                  "kılar; devam etmeden önce onayınızı isterim."
                  % ", ".join(BOLME_BAGIMLI_ADI.get(k)
                              or ADIMLAR.get(k, {}).get("baslik") or k
                              for k in calisan))


def bolme_formu(durum):
    """Bolme Stratejisi kartinin ÖZEL AYARLAR formu.

    Alanlarin degerleri bolme_ayarlari()'ndan geliyor; form ile fiilen
    uygulanan bolme ayni kaynaktan okunmali, yoksa kullanici ekranda
    baska, veride baska bir bolme gorur.

    SECIM LISTESI: test donemleri somut seceneklerden seciliyor ve
    liste VERIDEN uretiliyor - yalnizca yapilabilir olanlar cikiyor.
    Tek secenek kaliyorsa alan "sabit" isaretleniyor ve on yuz onu
    acilir liste degil duz metin olarak ciziyor."""
    a = bolme_ayarlari(durum)
    m = durum.get("meta") or {}
    p = durum.get("profil") or {}
    satir = p.get("satir")
    kilitli, neden = _bolme_kilidi(durum)
    kisitlar = bolme_kisitlari(durum)
    hazir = durum.get("_hazir_bolme") if isinstance(
        durum.get("_hazir_bolme"), dict) else None

    def _kisit(alan, secenek=None):
        """O alanin (ve varsa o secenegin) kisit metni; yoksa bos dize."""
        for k in kisitlar:
            if k["alan"] == alan and (secenek is None
                                      or k["secenek"] == secenek):
                return k["metin"]
        return ""

    def _kilitli_secenekler(alan):
        return [k["secenek"] for k in kisitlar
                if k["alan"] == alan and k["secenek"]]

    # Her alan ETIKETINI ve ACIKLAMASINI da tasiyor: ekranda terimin
    # Turkcesi yaziyor ve altinda ne demek oldugu gunluk dille
    # anlatiliyor (bkz. akis_durum.BOLME_ALAN_ACIKLAMA).
    def _alan(ad, deger, **ek):
        kayit = {"deger": deger,
                 "etiket": BOLME_ALAN_BASLIK.get(ad, ad),
                 "aciklama": BOLME_ALAN_ACIKLAMA.get(ad, "")}
        kayit.update(ek)
        return kayit

    def _secim(ad, deger, secenekler, **ek):
        """Secim alani."""
        kayit = _alan(ad, deger, secenekler=secenekler, **ek)
        kayit["sabit"] = len(secenekler) <= 1
        return kayit

    # ---- 1. asama: test nasil ayrilsin --------------------------------
    test_kilit = _kilitli_secenekler("test_tanim")
    test_secenekleri = ["zamansal", "rastgele"]
    if hazir:
        test_secenekleri.insert(0, "hazir")
    test_tanim = _alan("test_tanim", a["test_tanim"],
                       secenekler=bolme_secenek_listesi(
                           "test_tanim", test_secenekleri, test_kilit),
                       kilitli_secenekler=test_kilit)
    test_tanim["not"] = _kisit("test_tanim")
    if hazir:
        test_tanim["not"] = (test_tanim["not"] + " " if test_tanim["not"]
                             else "") + _hazir_bolme_notu(hazir)

    # ---- test donemleri: SOMUT secenekler -----------------------------
    donem_secenekleri = test_donem_secenekleri(durum)
    donem_alani = _secim("oot_adet", test_donem_anahtari(a),
                         donem_secenekleri,
                         kilitli=not bool(m.get("donem"))
                                 or a["test_tanim"] != "zamansal")
    if not donem_secenekleri:
        donem_alani["not"] = ("Zamansal bölme için en az iki dönem "
                              "gerekiyor.")
    elif donem_alani["kilitli"] and a["test_tanim"] == "rastgele":
        donem_alani["not"] = ("Rastgele bölmede dönem bilgisi "
                              "kullanılmıyor.")

    # ---- oranlar: hazir yuzdeler --------------------------------------
    # ORAN SERBEST; sinir yalnizca matematiksel olan. Satir karsiligi on
    # yuzde ANINDA hesaplaniyor.
    # HAZIR CIPLER + "Özel": deger hazir ciplerden birine esitse o cip
    # secili, degilse "Özel" secili ve sayi kutusu aciliyor.
    test_oran = _alan("test_oran", int(round(100 * a["test_oran"])),
                      tip="yuzde", hazir=[10, 20, 30],
                      en_az=int(round(100 * ORAN_EN_AZ)),
                      en_cok=int(round(100 * ORAN_EN_COK)),
                      toplam_satir=satir,
                      kilitli=a["test_tanim"] != "rastgele")
    if test_oran["kilitli"]:
        # KILITLI ALAN SEBEBINI YAZAR.
        test_oran["not"] = ("Zamansal bölmede Validasyon (OOT) dönemlere göre "
                            "ayrılıyor; bu pay kullanılmıyor.")
    val_oran = _alan("val_oran", int(round(100 * a["val_oran"])),
                     tip="yuzde", hazir=[10, 20, 30],
                     en_az=int(round(100 * ORAN_EN_AZ)),
                     en_cok=int(round(100 * ORAN_EN_COK)),
                     toplam_satir=satir,
                     kilitli=not a["val_var"])
    if val_oran["kilitli"]:
        val_oran["not"] = ("Test (OOS) seti kapalı; açarsanız bu pay "
                           "kullanılır.")
    from fe_agent.akis_durum import VAL_TABAN_ADI, VAL_TABAN_ACIKLAMA
    val_taban = _alan("val_taban", a.get("val_taban") or "toplam",
                      secenekler=[{"anahtar": k, "etiket": VAL_TABAN_ADI[k],
                                   "aciklama": VAL_TABAN_ACIKLAMA[k]}
                                  for k in ("egitim", "toplam")],
                      kilitli=not a["val_var"] or a["test_tanim"] != "rastgele")

    birim_kisit = _kisit("birim", "kimlik")
    birim = _alan("birim", a["birim"],
                  secenekler=bolme_secenek_listesi(
                      "birim", ["satir", "kimlik"],
                      _kilitli_secenekler("birim")),
                  kilitli=not bool(m.get("id")))
    if birim_kisit:
        birim["not"] = birim_kisit

    # IKI SECENEKLI LISTE: "Koru / Koruma" ne secildigini okunur biçimde
    # soyluyor.
    katmanla = _alan("katmanla", "koru" if a["katmanla"] else "koruma",
                     secenekler=[
                         {"anahtar": "koru", "etiket": "Korunsun",
                          "aciklama": "Hedef oranı setler arasında "
                                      "benzer tutulur."},
                         {"anahtar": "koruma", "etiket": "Korunmasın",
                          "aciklama": "Kayıtlar hedefe bakılmadan "
                                      "dağıtılır."}])
    segment_katmanla = _alan(
        "segment_katmanla", "koru" if a.get("segment_katmanla", True) else "koruma",
        secenekler=[
            {"anahtar": "koru", "etiket": "Korunsun",
             "aciklama": "Her segmentin payı ve hedef oranı setlerde aynı tutulur."},
            {"anahtar": "koruma", "etiket": "Korunmasın",
             "aciklama": "Yalnızca genel hedef oranı korunur."}])
    katmanla_kisit = _kisit("katmanla")
    if katmanla_kisit:
        katmanla["not"] = katmanla_kisit

    # HAZIR BOLMEDE ince ayarlarin cogu ANLAMSIZ: setler tabloda yazili,
    # oran da birim de katmanlama da onu degistirmez. Kilitleniyor ki
    # kullanici etkisi olmayan bir kutuyu cevirip sonuc beklemesin.
    if a["test_tanim"] == "hazir":
        for kayit in (birim, katmanla, test_oran, donem_alani):
            kayit["kilitli"] = True
            kayit["not"] = ("Bölme veri setinde hazır olduğu için bu ayar "
                            "kullanılmıyor.")

    return {
        "duzenlenebilir": not kilitli,
        "alanlar": {
            "test_tanim": test_tanim,
            "oot_adet": donem_alani,
            "test_oran": test_oran,
            "train_kullanimi": _alan(
                "train_kullanimi", a["train_kullanimi"],
                secenekler=bolme_secenek_listesi(
                    "train_kullanimi", ["full", "val", "full_cv", "val_cv"]),
                basliklar=TRAIN_KULLANIMI_BASLIK),
            "birim": birim,
            "val_var": _alan("val_var",
                             "kullan" if a["val_var"] else "kullanma",
                             secenekler=[
                                 {"anahtar": "kullan", "etiket": "Kullan",
                                  "aciklama": "Eğitim verisinden ayrı bir "
                                              "değerlendirme seti ayrılır."},
                                 {"anahtar": "kullanma",
                                  "etiket": "Kullanma",
                                  "aciklama": "Ayrı bir validasyon seti "
                                              "açılmaz."}]),
            "seed_tur": _alan("seed_tur", a["seed_tur"],
                              secenekler=bolme_secenek_listesi(
                                  "seed_tur", ["sabit", "coklu"])),
            "tekrar": _alan("tekrar", a["tekrar"], tip="sayi",
                            hazir=[3, 5, 10],
                            en_az=2, en_cok=TEKRAR_EN_COK,
                            kilitli=a["seed_tur"] != "coklu"),
            "gap": _alan("gap", a["gap"], tip="sayi",
                         hazir=[0, 1, 2],
                         hazir_etiket={"0": "Yok", "1": "1 dönem",
                                       "2": "2 dönem"},
                         en_az=0, en_cok=GAP_EN_COK,
                         kilitli=a["test_tanim"] != "zamansal"),
            "val_oran": val_oran,
            "val_taban": val_taban,
            "cv": _alan("cv", a["cv"],
                        secenekler=bolme_secenek_listesi(
                            "cv", ["yok", "kfold", "zaman"],
                            _kilitli_secenekler("cv"))),
            "kat": _alan("kat", a["kat"], tip="sayi", hazir=[3, 5, 10],
                         en_az=KAT_EN_AZ, en_cok=KAT_EN_COK,
                         kilitli=a["cv"] == "yok",
                         **({"not": "Çapraz doğrulama kapalı."}
                            if a["cv"] == "yok" else {})),
            "katmanla": katmanla,
            "segment_katmanla": segment_katmanla,
            "seed": _alan("seed", a["seed"]),
            # Coklu tekrarin seed listesi; virgullu metin olarak gidip
            # geliyor (bkz. akis_durum._seed_listesi).
            "seedler": _alan("seedler", ", ".join(str(x) for x in a["seedler"]),
                             tip="metin", kilitli=a["seed_tur"] != "coklu"),
        },
        # Kimlik bazli gruplama OTOMATIK (kullaniciya sorulmuyor); ozet
        # satiri bilgi olarak yaziyor.
        "gruplama_kolonu": m.get("id") if a["birim"] == "kimlik" else None,
        "ozet": bolme_ozeti(durum),
        # Ozet GERCEK satir sayilarini mi tasiyor yoksa beklenen dagilimi
        # mi? On yuz bunu metinden anlayamaz; oneri modunda tahmini ozeti
        # HIC cizmiyor (plan listesi zaten ayni bilgiyi satir satir
        # yaziyor), kesin sayilari ise gosteriyor.
        "ozet_kesin": bool((durum.get("bolme") or {}).get("satir")),
        # Cubuktaki hedef oranlari: genel oran (bolme oncesi beklenen) ve
        # bolme uygulandiysa setlerin gercek oranlari.
        "hedef_orani": (p.get("event_rate") / 100.0
                        if p.get("hedef_tip") == "binary" and p.get("event_rate") is not None
                        else None),
        "set_hedef_oran": (durum.get("bolme") or {}).get("hedef_oran") or {},
        # Bolme uygulandiysa setlerin gercek satir sayisi (karttaki cubukta).
        "set_satir": ((durum.get("bolme") or {}).get("satir")
                      if isinstance((durum.get("bolme") or {}).get("satir"), dict) else {}),
        # SEGMENT TABLOSU (01.4): segment basina satir ve hedef orani;
        # bolme uygulandiysa set bazinda gercek sayilar.
        "segment": _segment_bilgisi(durum),
        "uyarilar": bolme_uyarilari(durum),
        "kisitlar": kisitlar,
        "kilitli": kilitli,
        "kilit_nedeni": neden,
    }


def _segment_bilgisi(durum):
    seg = (durum.get("meta") or {}).get("segment")
    if not seg:
        return None
    try:
        ozet = segment_ozeti(durum) or []
    except Exception:
        ozet = []
    return {"kolon": seg,
            "ozet": [{"ad": a, "satir": n, "pozitif": k} for a, n, k in ozet],
            "setler": (durum.get("bolme") or {}).get("segment_setler") or {}}


def _hazir_bolme_notu(hazir):
    """Tabloda bulunan bolmeyi tek cumlede anlatir."""
    sayim = hazir.get("sayim") or {}
    parcalar = []
    for ad in ("egitim", "val", "test", "oot"):
        n = sayim.get(ad)
        if n:
            parcalar.append("%s %s" % (set_basligi(ad, "hazir"), _sayi(int(n))))
    return ("Veri setinde hazır bölme bulundu (%s): %s. Kolonlara "
            "dokunulmaz, yalnızca okunur."
            % (", ".join(hazir.get("kolonlar") or []),
               " · ".join(parcalar) if parcalar else "-"))


def bolme_satirlari(durum, oneri_ayarlari=None):
    """Karsilastirma tablosunun satirlari.

    Her satir: {anahtar, etiket, bolum, ipucu, alanlar, salt, kosul,
                oneri}
      "alanlar" -> sag sutundaki kontrolleri kuran form alan adlari
      "salt"    -> kontrol yok, iki sutunda da ayni okunur deger
                   (Dönem Kolonu, Bölme Kolonu)
      "kosul"   -> satirin GORUNME kosulu; on yuz taslaktan aninda
                   hesapliyor (bkz. akis_durum.BOLME_SATIRLARI)
      "oneri"   -> ONERILEN panelin salt okunur degeri

    Satir basina "?" YOK: aciklamalar tek bir "Detaylar ve Terimler"
    alaninda."""
    a_oneri = dict(bolme_ayarlari(durum))
    if isinstance(oneri_ayarlari, dict):
        a_oneri.update(oneri_ayarlari)
        if "oot_tanim" in oneri_ayarlari:
            a_oneri["oot_tanim"] = oneri_ayarlari["oot_tanim"]

    satirlar = []
    segment_var = bool((durum.get("meta") or {}).get("segment"))
    for tanim in BOLME_SATIRLARI:
        if tanim["anahtar"] == "segment_katmanla" and not segment_var:
            continue
        kayit = {
            "anahtar": tanim["anahtar"],
            "etiket": tanim["etiket"],
            "bolum": tanim["bolum"],
            "alanlar": list(tanim["alanlar"]),
            "oneri": bolme_satir_degeri(tanim["anahtar"], a_oneri, durum),
            # "i" simgesinde acilan aciklama (bkz. akis_durum.BOLME_SATIR_BILGI)
            "bilgi": BOLME_SATIR_BILGI.get(tanim["anahtar"], "").replace(
                "{kolon_rolleri}", akis_atif.adim("tanimlar", durum)),
        }
        if tanim.get("salt"):
            kayit["salt"] = bolme_satir_degeri(tanim["anahtar"],
                                               bolme_ayarlari(durum), durum)
        if tanim.get("kosul"):
            kayit["kosul"] = {"alan": tanim["kosul"]["alan"],
                              "degerler": list(tanim["kosul"]["degerler"])}
        if tanim.get("kosul2"):
            kayit["kosul2"] = {"alan": tanim["kosul2"]["alan"],
                               "degerler": list(tanim["kosul2"]["degerler"])}
        satirlar.append(kayit)
    return satirlar


def bolme_sozlugu():
    """"Detaylar ve Terimler": soru - cevap listesi. Kullanicinin
    soracagi bicimde yazili ("Kat sayısı neyi değiştirir?")."""
    return [{"soru": soru, "cevap": cevap} for soru, cevap in BOLME_SOZLUK]


def bolme_ozet_karti(durum):
    """HAZIRLIK sekmesindeki SALT OKUNUR bolme ozeti.

    Secim "Bölme Stratejisi" adiminda, sohbet kartinda yapiliyor; burada
    yalnizca nasil ayarlandigi yaziyor."""
    a = bolme_ayarlari(durum)
    b = durum.get("bolme") or {}
    donemler = list(durum.get("_donemler") or [])

    satirlar = [("Bölme Türü", bolme_etiket("test_tanim", a["test_tanim"]),
                 BOLME_ADIMI)]
    if a["test_tanim"] == "zamansal":
        satirlar.append(("Validasyon (OOT) Dönemi",
                         "Son %d dönem%s" % (int(a["oot_tanim"]["adet"]),
                                             (" (%s)" % donemler[-1])
                                             if donemler else ""),
                         BOLME_ADIMI))
        if a["val_var"]:
            satirlar.append(("Test (OOS)", "eğitimin %%%d'i"
                             % round(100 * float(a["val_oran"])), BOLME_ADIMI))
    else:
        satirlar.append(("Train (MS) / Validasyon (OOT)",
                         "%%%d / %%%d"
                         % (round(100 * (1 - float(a["test_oran"]))),
                            round(100 * float(a["test_oran"]))),
                         BOLME_ADIMI))
        if a["val_var"]:
            from fe_agent.akis_durum import val_payi
            vp = val_payi(a)
            satirlar.append(("Test (OOS)", "%%%d (%s %%%d)" % (
                round(100 * vp), "kalan eğitimin" if a.get("val_taban") == "egitim" else "toplam verinin",
                round(100 * float(a["val_oran"]))), BOLME_ADIMI))
    satirlar.append(("Kalan Verinin Kullanımı",
                     bolme_etiket("train_kullanimi", a["train_kullanimi"]),
                     BOLME_ADIMI))
    if a["cv"] != "yok":
        satirlar.append(("Çapraz Doğrulama",
                         "%s · %d parça" % (bolme_etiket("cv", a["cv"]),
                                            int(a["kat"])),
                         BOLME_ADIMI))
    satirlar.append(("Bölme Birimi", bolme_etiket("birim", a["birim"]),
                     BOLME_ADIMI))
    satirlar.append(("Hedefe Göre Katmanlama",
                     "Açık" if a["katmanla"] else "Kapalı", BOLME_ADIMI))
    satirlar.append(("Rastgelelik Tohumu", str(a["seed"]), BOLME_ADIMI))
    satirlar.append(("Setler", bolme_ozeti(durum),
                     None if b.get("satir") else BOLME_ADIMI))

    kart = _kart(BOLME_ADIMI, satirlar, durum)
    kart["not"] = ("Ayarlar " + akis_atif.adim("bolme", durum) + " adımında, sohbet kartı "
                   "üzerinden değiştirilir.")
    return kart


def bolme_paneli(durum):
    """BÖLME & VALİDASYON sekmesinin bolme kismi: salt okunur bolme ozeti.
    Validasyon sonuclari ayri anahtarla gelir (validasyon.panel)."""
    veri = {"durum": "hazir", "kartlar": [bolme_ozet_karti(durum)]}
    veri["bolme_formu"] = dict(bolme_formu(durum), sadece_ozet=True)
    return veri


def hazirlik_paneli(durum):
    """HAZIRLIK paneli (bolme ozeti + eksik deger ozeti). Sag panelde
    ayri sekme olarak cizilmez; disaridan cagiranlar icin duruyor."""
    temel = eksik_paneli(durum)
    veri = dict(temel)
    veri["kartlar"] = (list(temel.get("kartlar") or [])
                       + [bolme_ozet_karti(durum)])
    # FORM BURADA CIZILMIYOR (bkz. bolme_ozet_karti). Alan listesi yine
    # gonderiliyor: ust seritteki set secici "Doğrulama" dugmesini
    # gosterip gostermeyecegini buradan okuyor.
    veri["bolme_formu"] = dict(bolme_formu(durum), sadece_ozet=True)
    return veri


# --------------------------------------------------------------------------
# SFA sekmesi
# --------------------------------------------------------------------------
def sfa_paneli(durum):
    """SFA sekmesi. Ozet kart + degisken ekrani (arayuz /sfa_degiskenler ve
    /sfa_degisken uclarindan ceker). SFA eleme yapmaz;
    kart kararlarin durumunu gosterir."""
    s = durum.get("sfa") or {}
    if s.get("analiz_edilen") is None:
        return _bekleyen_panel(SFA_ADIMI, durum=durum)

    olculen = _tam(s.get("analiz_edilen"), 0)
    b = s.get("iv_bantlari") or {}
    tam = s.get("tablo_dataset") or (
        hafiza_goster(s["tablo_yedek"]) if s.get("tablo_yedek") else None)
    ko = s.get("kararlar_ozet") or {}
    satirlar = [
        ("Ölçüm Seti", "Train (MS) · %s satır" % _sayi(s["train_satir"])
         if s.get("train_satir") else "Train (MS)", None),
        ("Ölçülen Değişken", _sayi(olculen), SFA_ADIMI),
        ("IV Dağılımı", "güçlü %s · orta %s · zayıf %s · etkisiz %s" % (
            _sayi(b.get("güçlü", 0)), _sayi(b.get("orta", 0)),
            _sayi(b.get("zayıf", 0)), _sayi(b.get("etkisiz", 0))), None),
        ("Sızıntı Şüphesi", _sayi(len(s.get("sizinti") or [])), SFA_ADIMI),
        ("Hassas Değişken", _sayi(len(s.get("hassas") or [])), SFA_ADIMI),
        ("Kararlar", "onaylandı" if s.get("onaylandi") else "onay bekliyor", None),
    ]
    if s.get("onaylandi"):
        satirlar.append(("Modele Girecek", _sayi(s.get("kullanilan") or 0), None))
    satirlar.append(("Tam Tablo", tam or "-", None))
    ozet_kart = _kart("Tek değişken analizi", satirlar, durum)
    ozet_kart["not"] = (
        "Ölçümler Train satırlarında. Eleme yapılmaz; her değişkenin modele "
        "hangi hâliyle gireceğine yapay zekâ karar verir, aşağıda değişken "
        "adına tıklayıp değiştirebilirsiniz.")
    veri = {"durum": "hazir", "kartlar": [ozet_kart]}
    if (s.get("aralik") or {}).get("dosya"):
        veri["aralik"] = {"degisken": (s.get("aralik") or {}).get("degisken"),
                          "ai_is": s.get("ai_is"), "onaylandi": bool(s.get("onaylandi")),
                          "girmeyen": len(ko.get("girmeyen") or [])}
    return veri


# ===========================================================================
# VERI VE SOZLUK KARSILASTIRMASI (Veri ve Sözlük sekmesi): veride olup
# sozlukte olmayan kolonlar, sozlukte olup veride olmayan degiskenler,
# yalniz harf buyuklugu farkli adlar ve sozlukte birden cok satiri olan
# degiskenler. Guncel: UPDT veri ile UPDT sozluk (yayinlanan hali); Baz: BAZ
# veri ile BAZ sozluk. Yalniz okur.
# ===========================================================================
def _sozluk_satirlari(tablo):
    """[(ad, aciklama)]: sozluk tablosunun degisken adlari ve aciklamalari."""
    if tablo is None or not len(tablo.columns):
        return []
    ad = sozluk_calisma.degisken_kolonu_bul(tablo)
    if ad is None:
        return []
    tanim = sozluk_calisma.tanim_kolonu_bul(tablo)
    cikti = []
    for i in range(len(tablo)):
        a = tablo[ad].iloc[i]
        if a is None or (isinstance(a, float) and a != a) or not str(a).strip():
            continue
        t = tablo[tanim].iloc[i] if tanim is not None else None
        t = "" if t is None or (isinstance(t, float) and t != t) else str(t).strip()
        cikti.append((str(a).strip(), t))
    return cikti


def veri_sozluk_karsilastir(veri_kolonlari, sozluk_satirlari):
    """Ad karsilastirmasi (bastaki ve sondaki bosluk yok sayilir). Doner:
    {"veri_sayi", "sozluk_sayi", "ortak", "veride_var", "sozlukte_var",
    "harf_farki", "tekrar"}."""
    veri = [str(k).strip() for k in veri_kolonlari]
    vset = set(veri)
    sozluk = {}
    tekrar = {}
    for a, t in sozluk_satirlari:
        if a in sozluk:
            tekrar[a] = tekrar.get(a, 1) + 1
            continue
        sozluk[a] = t
    sset = set(sozluk)
    v_buyuk = {}
    for k in veri:
        v_buyuk.setdefault(k.upper(), k)
    s_buyuk = {}
    for k in sozluk:
        s_buyuk.setdefault(k.upper(), k)
    harf = [{"veri": v_buyuk[u], "sozluk": s_buyuk[u]}
            for u in sorted(set(v_buyuk) & set(s_buyuk))
            if v_buyuk[u] != s_buyuk[u] and v_buyuk[u] not in sset and s_buyuk[u] not in vset]
    harf_veri = {x["veri"] for x in harf}
    harf_soz = {x["sozluk"] for x in harf}
    return {
        "veri_sayi": len(vset), "sozluk_sayi": len(sset), "ortak": len(vset & sset),
        "veride_var": [k for k in veri if k not in sset and k not in harf_veri],
        "sozlukte_var": [{"ad": a, "aciklama": sozluk[a]} for a in sozluk
                         if a not in vset and a not in harf_soz],
        "harf_farki": harf,
        "tekrar": [{"ad": a, "satir": n} for a, n in tekrar.items()],
    }


def veri_sozluk_eslesmesi(durum, kaynak="updt"):
    """Veri Seti ile Sözlük'ün karsilastirmasi. kaynak "updt" (Güncel) ya da
    "baz" (Baz). Doner: veri_sozluk_karsilastir + {"veri_ad", "sozluk_ad",
    "kaynak"} ya da {"hata"}."""
    from fe_agent import amp as amp_mod
    from fe_agent import akis_durum as ad_
    baz_veri = (durum.get("amp_ham") or {}).get("dataset") or ""
    if kaynak == "baz":
        if not baz_veri.endswith("_BAZ_VERI") or not durum.get("baz_sozluk"):
            return {"hata": "Baz veri ya da baz sözlük henüz yazılmadı."}
        veri_ad, sozluk_ad = baz_veri, durum["baz_sozluk"]
        veri = list(ad_._df_oku(veri_ad, limit=1).columns)
        sozluk_tablo = ad_._df_oku(sozluk_ad)
    else:
        df = ad_.modelleme_df(durum, limit=1)
        cikan = cikarilan_kolonlar(durum)
        veri = [c for c in df.columns if str(c) not in cikan]
        kayit = (durum.get("amp_cikti") or {}).get("veri") or {}
        veri_ad = kayit.get("dataset") or kayit.get("ad") or durum.get("veri_seti") or ""
        sozluk_tablo = sozluk_calisma.calisma_df(durum)
        if baz_veri.endswith("_BAZ_VERI"):
            sozluk_tablo = amp_mod.updt_sozluk_suz(durum, sozluk_tablo)
            sozluk_ad = amp_mod.updt_sozluk_adi(durum)
        else:
            sozluk_ad = sozluk_calisma.sozluk_adi(durum) or ""
    sonuc = veri_sozluk_karsilastir(veri, _sozluk_satirlari(sozluk_tablo))
    sonuc.update({"veri_ad": veri_ad, "sozluk_ad": sozluk_ad, "kaynak": kaynak})
    return sonuc
