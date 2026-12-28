# -*- coding: utf-8 -*-
"""CALISMA OZETI: acik calismanin HER ADIMINDA ne yapilir ve NE YAPILDI, kisa satirlar halinde.

DIL MODELI YOK. Butun bilgiler calismanin kaydindan (durum) ve Kaynak Tablolar kaydindan okunur; sayilar Model
Ozeti'nin (dokuman.py) AYNI alanlarindan gelir: iki yerde farkli sayi cikmaz. Hicbir sey hesaplanip yuvarlanmaz,
kayitta olmayan bilgi yazilmaz (o satir hic cikmaz).

Kullanan yerler:
  tasarim.calisma_semasi  : Tasarim Tahtasi'nda «Calismadan Ciz» (her adim bir kart: ne yapilir + yapilanlar)
  notlar.calisma_ozeti    : Notlar'da «Calisma Ozeti Ekle» (ayni bilgiler tablo olarak)

fazlar(durum)  -> [{"no", "baslik", "ozet", "adimlar": [{"anahtar", "kod", "baslik", "aciklama", "hal", "yapilanlar"}]}]
                  hal: "tamam" (gecilen adim) | "aktif" (su anki adim) | "sirada". Yapilanlar yalniz tamamlanan ve su
                  anki adimda dolar (siradaki adimin kaydi olsa bile yazilmaz: eski bir denemeden kalmis olabilir).
kunye(durum, calisma) -> calismanin genel ozeti (satirlar).
"""
import re

SATIR_UZUN = 110            # bir «yapilan» satirinin en cok harfi (uzunu «…» ile kirpilir)
ADIM_SATIR_EN_COK = 8       # bir adimda en cok satir
TABLO_EN_COK = 5            # Kaynak Tablolar adiminda tek tek yazilan en cok tablo
AD_EN_COK = 4               # bir satirda sayilan en cok ad (kolon / tablo)
BOS = ("-", "", "belirtilmedi")


def _kirp(metin, sinir=SATIR_UZUN):
    metin = re.sub(r"\s+", " ", str(metin)).strip()
    return metin if len(metin) <= sinir else metin[:sinir - 1].rstrip() + "…"


def _adlar(adlar, ne=""):
    """['a', 'b', 'c', 'd', 'e', 'f'] -> 'a, b, c, d ve 2 <ne> daha'."""
    adlar = [str(a) for a in adlar if str(a).strip()]
    if len(adlar) <= AD_EN_COK:
        return ", ".join(adlar)
    return "%s ve %d %sdaha" % (", ".join(adlar[:AD_EN_COK]), len(adlar) - AD_EN_COK, (ne + " ") if ne else "")


def _binlik(v):
    try:
        return "{:,}".format(int(v)).replace(",", ".")
    except (TypeError, ValueError):
        return str(v)


class _Kaynak(object):
    """Model Ozeti'nin bolumleri (dokuman.URETICILER): istenince bir kez uretilir; bozuk kayit bos bolum sayilir."""

    def __init__(self, durum):
        self.durum = durum
        self._bolum = {}

    def bolum(self, ad):
        if ad not in self._bolum:
            try:
                from fe_agent import dokuman
                self._bolum[ad] = dokuman.URETICILER[ad](self.durum) or []
            except Exception:           # pylint: disable=broad-except
                self._bolum[ad] = []
        return self._bolum[ad]

    def tablo(self, ad, baslik=None, kolonlar=("Alan", "Değer")):
        """Bolumdeki tablonun satirlari (basligi ve kolonlari tutan ILK tablo)."""
        for b in self.bolum(ad):
            if isinstance(b, dict) and b.get("tur") == "tablo" and b.get("baslik") == baslik and tuple(b.get("kolonlar") or ()) == tuple(kolonlar):
                return [list(s) for s in b.get("satirlar") or [] if isinstance(s, (list, tuple))]
        return []

    def alanlar(self, ad, baslik=None, sec=None, haric=()):
        """«Alan: Deger» satirlari. sec verilirse YALNIZ o alanlar, o sirayla; degeri bos olan alan yazilmaz."""
        satirlar = [(str(s[0]), str(s[1])) for s in self.tablo(ad, baslik) if len(s) == 2 and str(s[1]).strip() not in BOS and s[0] not in haric]
        if sec is not None:
            sozluk = dict(satirlar)
            satirlar = [(e, sozluk[e]) for e in sec if e in sozluk]
        return ["%s: %s" % (e, d) for e, d in satirlar]


def _sz(d, a):
    v = (d or {}).get(a)
    return v if isinstance(v, dict) else {}


def _ls(v):
    return list(v) if isinstance(v, (list, tuple)) else []


# ---- adim adim «yapilanlar» (her islev: (durum, kaynak) -> satirlar) ------------------------------------------------
def _mod(durum, k):
    from fe_agent.akis_metin import MOD_ADLARI, model_tipi_adi
    cikti = []
    if durum.get("mod"):
        cikti.append("Başlangıç: %s" % MOD_ADLARI.get(durum["mod"], durum["mod"]))
    try:
        tip = model_tipi_adi(durum)
    except Exception:                   # pylint: disable=broad-except
        tip = None
    if tip:
        cikti.append("Model tipi: %s" % tip)
    return cikti


def _kaynak_tablolar(durum, k):
    """Kaynak Tablolar sayfasi: kac tablo var; her tabloda kac kolonla calisiliyor, roller, hazirlik adimi, sade veri
    seti ve orneklem. (Sunucunun kendi kaydindan; tablo okunmaz.)"""
    from fe_agent import kaynak_sayfa as ks
    veri = ks._oku(ks._klasor(durum))                                   # pylint: disable=protected-access
    tablolar = [t for t in _ls(veri.get("tablolar")) if isinstance(_sz(veri, "tablo").get(t), dict)]
    if not tablolar:
        return []
    cikti = ["Kaynak tablo: %d (%s)" % (len(tablolar), _adlar([ks.gorunen_ad(t) for t in tablolar], "tablo"))]
    for ad in tablolar[:TABLO_EN_COK]:
        t = veri["tablo"][ad]
        par = []
        try:
            sec = ks.kolon_secim(t)
            par.append("%d kolonun %d tanesiyle çalışılıyor" % (len(sec["tum"]), sec["kullanilan"]))
        except Exception:               # pylint: disable=broad-except
            pass
        try:
            r = ks.roller(t)
            for kod, rol_ad in ks.ROLLER:
                if r[kod]["kolonlar"]:
                    par.append("%s %s" % (rol_ad.lower() if rol_ad != "Tekil Kimlik" else "kimlik", _adlar(r[kod]["kolonlar"], "kolon")))
        except Exception:               # pylint: disable=broad-except
            pass
        try:
            n = len(ks.hazirlik_adimlari(t))
            if n:
                par.append("%d hazırlık adımı" % n)
        except Exception:               # pylint: disable=broad-except
            pass
        for alan, ne in (("sade_veri", "sade veri seti"), ("ornek_veri", "örneklem veri seti")):
            son = t.get(alan) if isinstance(t.get(alan), dict) else None
            if son and son.get("satir") is not None:
                par.append("%s %s satır" % (ne, _binlik(son.get("satir"))))
        if par:
            cikti.append("«%s»: %s" % (ks.gorunen_ad(ad), "; ".join(par)))
    if len(tablolar) > TABLO_EN_COK:
        cikti.append("Öteki %d tablo burada tek tek yazılmadı." % (len(tablolar) - TABLO_EN_COK))
    return cikti


def _veri_seti(durum, k):
    return k.alanlar("veri", sec=("Veri seti", "Satır sayısı", "Kolon sayısı", "Sayısal kolon", "Kategorik kolon", "Tarih kolonu"))


def _ham_veri(durum, k):
    cikti = []
    try:
        cikti = _kaynak_tablolar(durum, k)
    except Exception:                   # pylint: disable=broad-except
        cikti = []
    return cikti + k.alanlar("veri", sec=("Veri seti", "Satır sayısı", "Kolon sayısı"))


def _birlestirme(durum, k):
    return k.alanlar("veri", "Kaynak tabloların birleştirilmesi", haric=("Soy kütüğü",))


def _sozluk_uret(durum, k):
    return k.alanlar("veri", "Sözlük üretimi")


def _sozluk(durum, k):
    return k.alanlar("veri", sec=("Sözlük", "Sözlükteki tanım", "Sözlük kapsamı"))


def _kurulum(durum, k):
    return k.alanlar("veri", sec=("Veri seti", "Satır sayısı", "Kolon sayısı", "Sözlük", "Sözlük kapsamı"))


def _tanimlar(durum, k):
    return (k.alanlar("hedef", sec=("Hedef değişken", "Hedef tipi", "Dağılım", "Pozitif sınıf oranı"))
            + k.alanlar("veri", sec=("Kimlik kolonu", "Dönem kolonu", "Dönem aralığı", "Segment kolonu")))


def _teyit(durum, k):
    return k.alanlar("veri", sec=("Sözlük teyidi",))


def _bolme(durum, k):
    return k.alanlar("bolme", sec=("Ayrım yöntemi", "Bölme birimi", "Katmanlama", "Validasyon (OOT) dönemi", "Validasyon (OOT) oranı", "Test (OOS) oranı",
                                   "Train (MS) satırı", "Test (OOS) satırı", "Validasyon (OOT) satırı"))


def _profil_ayar(durum, k):
    try:
        from fe_agent import akis_faz02 as f2
        e = f2.profil_esikleri(durum) or {}
    except Exception:                   # pylint: disable=broad-except
        e = {}
    return ["Tesadüf Olasılığı sınırı: %s" % str(e["tesaduf"]).replace(".", ",")] if e.get("tesaduf") is not None else []


def _veri_profili(durum, k):
    return k.alanlar("kalite")


def _kural(durum, k):
    cikti = []
    g = _sz(durum, "geleneksel")
    if _ls(g.get("birimler")):
        cikti.append("İncelenen kolon grubu: %s" % _binlik(len(g["birimler"])))
    if _ls(g.get("uretilen")):
        cikti.append("Onaylanıp üretilen kolon: %s" % _binlik(len(g["uretilen"])))
    kural = _ls(_sz(durum, "uretilen_kaynak").get("kural"))
    if kural:
        cikti.append("Kural tabanlı üretilen değişken: %s" % _binlik(len(kural)))
    return cikti


def _kesif(durum, k):
    kesif = _ls(_sz(durum, "uretilen_kaynak").get("kesif"))
    cikti = ["AI keşfiyle üretilen değişken: %s" % _binlik(len(kesif))] if kesif else []
    if _ls(durum.get("uretilen")):
        cikti.append("Toplam üretilen değişken: %s" % _binlik(len(durum["uretilen"])))
    return cikti


def _sfa(durum, k):
    return k.alanlar("sfa", haric=("Tam tablo",))


def _stabilite(durum, k):
    st = _sz(durum, "stabilite")
    if st.get("atlandi"):
        return ["Stabilite analizi atlandı: karşılaştırılacak test seti ya da ölçülebilir değişken bulunamadı."]
    return k.alanlar("stabilite", sec=("Ölçülen değişken", "Kararlı", "Kayma gösteren", "Ölçülemeyen (ATLANDI)", "Karşılaştırma"))


def _baz(durum, k):
    return k.alanlar("uretim", sec=("Analitik baz set", "Baz set değişkeni (ham)", "Baz set değişkeni (üretilen)", "Eksik değer doldurma"))


def _kalite(durum, k):
    return k.alanlar("eleme", "Hazırlık ve sızıntı kontrolü") or k.alanlar("eleme", "Teknik kalite kapısı")


def _secim(durum, k):
    return k.alanlar("eleme", "Aday değişken seçimi", haric=("Hesaplama kapsamı",))


def _model(durum, k):
    md = _sz(durum, "model")
    if md.get("hata"):
        return ["Model karşılaştırması tamamlanamadı: %s" % md["hata"]]
    cikti = k.alanlar("performans", sec=("Baz model değişkeni", "Zengin model değişkeni", "Eklenen yeni değişken", "Eğitim satırı", "Test satırı"))
    for s in k.tablo("performans", "Baz model ile zengin modelin farkı", ("Metrik", "Baz", "Zengin", "Δ", "Δ std", "%95 GA")):
        if len(s) >= 4 and str(s[1]) not in BOS and str(s[2]) not in BOS:
            cikti.append("%s: baz %s, zengin %s (fark %s)" % (s[0], s[1], s[2], s[3]))
    return cikti


def _algoritma(durum, k):
    return k.alanlar("metodoloji", sec=("Algoritma", "Tekrar sayısı"))


def _final(durum, k):
    if not _sz(_sz(durum, "validasyon"), "metrikler"):
        return []
    cikti = k.alanlar("performans", sec=("Final model", "Genel sonuç"))
    for s in k.tablo("performans", "Set bazlı performans", ("Metrik", "MD / CV", "OOS", "OOT")):
        par = ["%s %s" % (ad, d) for ad, d in zip(("MD / CV", "OOS", "OOT"), s[1:4]) if str(d) not in BOS]
        if par:
            cikti.append("%s: %s" % (s[0], ", ".join(par)))
    return cikti


def _katalog(durum, k):
    d = _sz(_sz(durum, "defter_dosya"), "sayim")
    if not d:
        return []
    return ["Onaylanan değişken: %s (%s ham, %s üretilen)" % (_binlik(d.get("onaylanan", 0)), _binlik(d.get("onaylanan_ham", 0)), _binlik(d.get("onaylanan_uretilen", 0))),
            "Reddedilen değişken: %s" % _binlik(d.get("reddedilen", 0))]


URETICILER = {
    "mod": _mod, "ham_veri": _ham_veri, "birlestirme": _birlestirme, "veri_sec": _veri_seti, "sozluk_uret": _sozluk_uret, "kurulum": _kurulum,
    "sozluk_tanim": _sozluk, "tanimlar": _tanimlar, "teyit": _teyit, "bolme": _bolme, "profil_ayar": _profil_ayar,
    "veri_profili": _veri_profili, "kural": _kural, "kesif": _kesif, "sfa": _sfa, "stabilite": _stabilite, "baz": _baz, "kalite": _kalite,
    "secim": _secim, "model": _model, "algoritma": _algoritma, "final": _final, "katalog": _katalog,
}


def _aktif(durum):
    try:
        return max(0, int((durum or {}).get("i") or 0))
    except (TypeError, ValueError):
        return 0


def fazlar(durum):
    """Calismanin fazlari ve adimlari; tamamlanan ve su anki adimda kayittan okunan «yapilanlar» ile."""
    from fe_agent import akis_kayit as K
    durum = durum if isinstance(durum, dict) else {}
    mod, aktif, kaynak = durum.get("mod"), _aktif(durum), _Kaynak(durum)
    cikti = []
    for f in K.faz_agaci(mod, durum):
        adimlar = []
        for a in f["adimlar"]:
            hal = "tamam" if a["sira"] < aktif else "aktif" if a["sira"] == aktif else "sirada"
            yapilan = []
            if hal != "sirada" and a["anahtar"] in URETICILER:
                try:
                    yapilan = [_kirp(s) for s in URETICILER[a["anahtar"]](durum, kaynak) if str(s).strip()][:ADIM_SATIR_EN_COK]
                except Exception:       # pylint: disable=broad-except
                    yapilan = []
            adimlar.append({"anahtar": a["anahtar"], "kod": K.adim_kodu(a["anahtar"], mod) or a["no"], "baslik": a["baslik"],
                            "aciklama": re.sub(r"\s+", " ", a.get("aciklama") or "").strip(), "hal": hal, "yapilanlar": yapilan})
        cikti.append({"no": f["no"], "baslik": f["baslik"], "ozet": f.get("ozet") or "", "adimlar": adimlar})
    return cikti


def calisma_adi(calisma):
    """Calismanin EKRANDA yazan adi: «Çalışma 7». Numarasiz (eski bicim) kayitlarin kimligi rastgele harflerdir; kullaniciya
    bir sey soylemez, bu yuzden yazilmaz: «Eski Kayıt» (Arşiv listesindeki adiyla ayni)."""
    m = re.match(r"^v(\d{1,6})$", str(calisma or ""))
    return "Çalışma %s" % m.group(1) if m else ("Eski Kayıt" if calisma else "Çalışma")


def kunye(durum, calisma="", agac=None):
    """Calismanin genel ozeti: ilerleme + Model Ozeti'nin «Model ozeti» tablosundaki DOLU satirlar."""
    durum = durum if isinstance(durum, dict) else {}
    agac = agac if agac is not None else fazlar(durum)
    adimlar = [a for f in agac for a in f["adimlar"]]
    tamam = sum(1 for a in adimlar if a["hal"] == "tamam")
    su_an = next((a for a in adimlar if a["hal"] == "aktif"), None)
    cikti = ["İlerleme: %d adımın %d tanesi tamamlandı" % (len(adimlar), tamam)]
    if su_an:
        cikti.append("Şu anki adım: %s %s" % (su_an["kod"], su_an["baslik"]))
    cikti += _mod(durum, None)[:1]
    k = _Kaynak(durum)
    for s in k.tablo("yonetici_ozeti", "Model özeti", ("Konu", "Mevcut bilgi", "TMD'de beklenen netlik")):
        if len(s) >= 2 and s[0] != "Amaç" and str(s[1]).strip() not in BOS:
            cikti.append("%s: %s" % (s[0], s[1]))
    return [_kirp(s) for s in cikti]
