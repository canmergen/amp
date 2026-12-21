# -*- coding: utf-8 -*-
"""fe_agent/kisisel_kayit.py - KULLANICININ KISISEL KAYITLARI: listesi (dizini) olan klasor.

NE
  «Notlar» (fe_agent/notlar.py) ve «Tasarım Tahtası» (fe_agent/tasarim.py) sayfalarinin ortak kayit duzeni. Kayitlar
  calismadan BAGIMSIZDIR. Her kullanicinin kendi klasoru vardir; kaydi yalniz SAHIBI degistirir ve siler.

ORTAK ALAN: uygulamayi kullanan herkes baskalarinin kayitlarini da GORUR (salt okunur; kopyasini kendi kayitlarina alir).
  Sahibi bir kaydi «Yalnız Ben» yaparsa ("ozel": True, listede) baskasi onu goremez, acamaz, gorselini okuyamaz.
  ESKI KAYITLAR (ortak alandan once yazilmis; listede "pay" isareti yok) «Yalnız Ben» baslar: sahibi kaldirana kadar gizlidir.
  "sablon": True isaretli kayit herkesin «Şablon» menusunde cikar. Kullanicilar /kisisel_kayitlar/kullanicilar.json
  dosyasinda tutulur ({"tarandi", "kullanicilar": [{"k": klasor adi, "ad": gorunen ad}]}); ozellikten ONCE kayit yazmis
  kullanicilar ilk okumada klasor taranarak eklenir (bir kez).

KAYIT (kalici klasorde; hafiza_duzeni.kisisel_klasor):
  /kisisel_kayitlar/<kullanici>/<bolum>/<KAYDIN ADI>.json      kaydin kendisi ({"id", "ad", "zaman", ...})
  /kisisel_kayitlar/<kullanici>/<bolum>/<dizin_adi>            liste: [{"id", "ad", "dosya", "zaman", ...ozet alanlari}]
  Dosyanin adi kaydin adidir (gosterge panolarindaki gibi); kayit yeniden adlandirilinca dosya da yeni adiyla yazilir,
  eskisi silinir. Dil modeli burada kullanilmaz.

KLASORLER (kullanicinin kendi gruplamasi): <bolum>/klasorler.json -> [{"id", "ad"}] (kullanicinin sirasiyla). Kaydin hangi
  klasorde oldugu ("klasor") ve hangi kaydin ALT SAYFASI oldugu ("ust") yalniz LISTEDE (dizin satirinda) tutulur: tasimak
  kaydin dosyasini yeniden yazmaz, «son degisiklik» zamanini ilerletmez. Klasor silinince icindeki kayitlar SILINMEZ,
  klasorsuz kalir. Var olmayan klasoru / ust kaydi gosteren satir klasorsuz / ustsuz sayilir.

SILINENLER (cop kutusu; sil(kalici=False)): kayit hemen yok edilmez; listede "silindi" zamaniyla isaretlenir, dosyasi
  yerinde kalir. Ana listede gorunmez, acilamaz; silinenler() ile listelenir, geri_getir() ile doner, sil(kalici=True) ile
  yok edilir. COP_GUN gunden eski ve COP_EN_COK'tan fazla silinmis kayit kendiliginden temizlenir (her silmede).
"""
import json
import re
import time
import uuid

from fe_agent import hafiza_duzeni
from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

COP_GUN = 30                    # silinen kayit bu kadar gun saklanir
COP_EN_COK = 50                 # bir kullanicinin bir bolumde saklanan en cok silinmis kaydi
KLASOR_DOSYASI = "klasorler.json"
KLASOR_EN_COK = 60              # bir kullanicinin bir bolumdeki en cok klasoru
KLASOR_AD_UZUN = 40
KULLANICI_DOSYASI = hafiza_duzeni.KISISEL_KLASOR + "/kullanicilar.json"
LISTE_ISARETLERI = ("klasor", "ust", "ozel", "sablon", "yorum", "yorum_son", "yorum_k", "pay")    # yalniz LISTEDE (dizin satirinda) duran alanlar: kayit yazilirken korunur
YORUM_EN_COK = 200              # bir kayitta saklanan en cok yorum
YORUM_UZUN = 1000               # bir yorumun en cok harfi
YORUM_ALINTI_UZUN = 300         # yorumun baglandigi (secili) yazinin saklanan en cok harfi
YORUM_ISLEMLERI = ("yorumlar", "yorum_ekle", "yorum_sil", "yorum_coz")
_YORUM_HEDEF = re.compile(r"^[A-Za-z0-9_-]{4,40}$")
_TANINAN = set()                # bu surecte kullanici listesine yazildigi bilinenler: (klasor adi, gorunen ad)
_KULLANICI = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
_KIMLIK = re.compile(r"^[a-f0-9]{8,32}$")


def _ikili_yaz(yol, veri):
    """Kayit klasorune ikili dosya (gorsel) yazar. Doner: yazildi mi."""
    try:
        from fe_agent.akis_durum import _folder
        _folder().upload_stream(yol, bytes(veri))
        return True
    except Exception:           # pylint: disable=broad-except
        return False


def _ikili_oku(yol):
    """Kayit klasorunden ikili dosya okur; yoksa / okunamazsa None."""
    try:
        from fe_agent.akis_durum import _folder
        with _folder().get_download_stream(yol) as s:
            return s.read()
    except Exception:           # pylint: disable=broad-except
        return None


def _yollar():
    """Kayit klasorundeki butun dosya yollari (kullanici taramasi icin); okunamazsa None."""
    try:
        from fe_agent.akis_durum import _folder
        return list(_folder().list_paths_in_partition() or [])
    except Exception:           # pylint: disable=broad-except
        return None


def _kullanici_kaydi():
    d = ks._hafiza_dosya_oku(KULLANICI_DOSYASI)
    d = d if isinstance(d, dict) else {}
    return {"tarandi": bool(d.get("tarandi")),
            "kullanicilar": [{"k": x["k"], "ad": str(x.get("ad") or x["k"])[:80]} for x in (d.get("kullanicilar") or [])
                             if isinstance(x, dict) and _KULLANICI.match(str(x.get("k") or ""))]}


def kullanici_tani(kullanici, ad=None):
    """Kullaniciyi ortak alanin kullanici listesine yazar (surec basina bir kez; gorunen adi degistiyse gunceller)."""
    if not _KULLANICI.match(str(kullanici or "")):
        return
    ad = re.sub(r"\s+", " ", str(ad or "")).strip()[:80] or kullanici
    if (kullanici, ad) in _TANINAN:
        return
    with ks._KILIT:
        d = _kullanici_kaydi()
        x = next((y for y in d["kullanicilar"] if y["k"] == kullanici), None)
        if not x:
            d["kullanicilar"].append({"k": kullanici, "ad": ad})
        elif x["ad"] != ad and ad != kullanici:
            x["ad"] = ad
        else:
            _TANINAN.add((kullanici, ad))
            return
        if ks._hafiza_dosya_yaz(KULLANICI_DOSYASI, json.dumps(d, ensure_ascii=False)):
            _TANINAN.add((kullanici, ad))


def kullanicilar():
    """Ortak alanin kullanicilari: [{"k", "ad"}]. Ilk okumada klasor taranir (ozellikten once kayit yazmis olanlar)."""
    with ks._KILIT:
        d = _kullanici_kaydi()
        if not d["tarandi"]:
            yollar = _yollar()
            if yollar is not None:
                var = {x["k"] for x in d["kullanicilar"]}
                kalip = re.compile(r"^/?%s/([a-z0-9][a-z0-9-]{0,47})/" % re.escape(hafiza_duzeni.KISISEL_KLASOR.strip("/")))
                for y in yollar:
                    m = kalip.match(str(y))
                    if m and m.group(1) not in var:
                        var.add(m.group(1))
                        d["kullanicilar"].append({"k": m.group(1), "ad": m.group(1)})
                d["tarandi"] = True
                ks._hafiza_dosya_yaz(KULLANICI_DOSYASI, json.dumps(d, ensure_ascii=False))
    return d["kullanicilar"]


def _yorum_alani(satir, kullanici):
    """Liste satirinda son yorumu yazanin kimligi yerine «son yorum benim mi» gonderilir (kimlik ekrana gitmez)."""
    if "yorum_k" in satir:
        satir["yorum_benim"] = satir.pop("yorum_k") == kullanici
    return satir


def temiz_ad(ad, en_uzun, varsayilan):
    """Kaydin adi: tek satir, bosluklari sade, en cok en_uzun karakter; bossa varsayilan."""
    ad = re.sub(r"\s+", " ", str(ad or "")).strip()[:en_uzun].strip()
    return ad or varsayilan


class Defter(object):
    """Bir kayit turunun (not, tasarim) klasoru.
    bolum     : klasorun adi (hafiza_duzeni.NOT_BOLUMU ...)
    dizin_adi : liste dosyasinin adi
    tekil     : ekrandaki adi, buyuk harfle ("Not", "Tahta"): hata metinlerinde gecer
    en_cok    : bir kullanicinin saklayabildigi en cok kayit
    ozet      : kayit -> listede tutulacak ek alanlar (dict); liste kaydi acmadan cizilebilsin diye
    yok_edilirken : (kullanici, kayit) -> None; kayit KALICI silinmeden hemen once cagrilir (kayda bagli baska dosyalar,
                ornegin notun gorselleri, burada silinir). Hata verirse silme yine surer."""

    def __init__(self, bolum, dizin_adi, tekil, en_cok, ozet=None, yok_edilirken=None):
        self.bolum, self.dizin_adi, self.tekil, self.en_cok, self.ozet, self.yok_edilirken = bolum, dizin_adi, tekil, en_cok, ozet, yok_edilirken

    def _yok_et(self, kullanici, yol):
        """Kaydin dosyasini siler; once yok_edilirken cagrilir."""
        if self.yok_edilirken:
            try:
                kayit = ks._hafiza_dosya_oku(yol)
                if isinstance(kayit, dict):
                    self.yok_edilirken(kullanici, kayit)
            except Exception:           # pylint: disable=broad-except
                pass
        ks._hafiza_dosya_sil(yol)

    def _klasor(self, kullanici):
        if not _KULLANICI.match(str(kullanici or "")):
            raise AdimHatasi("Kullanıcı kimliği alınamadı; sayfayı yenileyip yeniden deneyin.")
        return hafiza_duzeni.kisisel_klasor(kullanici, self.bolum)

    def _dizin(self, kullanici):
        d = ks._hafiza_dosya_oku("%s/%s" % (self._klasor(kullanici), self.dizin_adi))
        satirlar = [x for x in d if isinstance(x, dict) and x.get("id")] if isinstance(d, list) else []
        # ESKI KAYITLAR «Yalnız Ben» BASLAR: ortak alan ozelliginden ONCE yazilmis kayitta paylasim karari yoktur ("pay" yok);
        # boyle bir kayit, sahibi «Yalnız Ben»i KENDISI kaldirana kadar baskasina gorunmez. Karar burada, OKURKEN verilir
        # (ayri bir gecis adimi yoktur; sahibi hic girmemis olsa da eski kayitlari gizli kalir); listenin ilk yazilisinda
        # kalici olur. Yeni kayit "pay" ile yazilir ve varsayilan olarak ortak alandadir.
        for x in satirlar:
            if not x.get("pay"):
                x["ozel"] = True
                x["pay"] = 1
        return satirlar

    def liste(self, kullanici):
        """Kayitlar (silinmemisler), son degisen ustte."""
        return [_yorum_alani(dict((k, v) for k, v in x.items() if k not in ("dosya", "pay")), kullanici) for x in sorted(self._dizin(kullanici), key=lambda x: -(x.get("zaman") or 0)) if not x.get("silindi")]

    def silinenler(self, kullanici):
        """Silinmis (cop kutusundaki) kayitlar, son silinen ustte: [{"id", "ad", "zaman", "silindi", ...}]."""
        return [dict((k, v) for k, v in x.items() if k not in ("dosya", "pay")) for x in sorted(self._dizin(kullanici), key=lambda x: -(x.get("silindi") or 0)) if x.get("silindi")]

    def _yol(self, kullanici, kimlik, dizin=None, silinen=False):
        """Kaydin dosya yolu. Silinmis kayit yalniz silinen=True ile bulunur (ana listede acilamaz)."""
        yok = "%s bulunamadı; silinmiş olabilir." % self.tekil
        if not _KIMLIK.match(str(kimlik or "")):
            raise AdimHatasi(yok)
        dosya = next((x.get("dosya") for x in (self._dizin(kullanici) if dizin is None else dizin)
                      if x["id"] == str(kimlik) and x.get("dosya") and (silinen or not x.get("silindi"))), None)
        if not dosya or "/" in dosya:
            raise AdimHatasi(yok)
        return "%s/%s" % (self._klasor(kullanici), dosya)

    def oku(self, kullanici, kimlik, silinen=False):
        k = ks._hafiza_dosya_oku(self._yol(kullanici, kimlik, silinen=silinen))
        if not isinstance(k, dict) or not k.get("id"):
            raise AdimHatasi("%s bulunamadı; silinmiş olabilir." % self.tekil)
        return k

    def yeni_kimlik(self):
        return uuid.uuid4().hex[:12]

    def yaz(self, kullanici, kayit, zaman_koru=False):
        """Kaydi ve listeyi yazar; kayit["zaman"] simdiki zaman olur (zaman_koru=True: «son degisiklik» zamani
        ilerlemez; icerik degil yalniz etiket / sabitleme gibi bir ozellik degistiginde). Doner: kayit."""
        klasor = self._klasor(kullanici)
        if not (zaman_koru and kayit.get("zaman")):
            kayit["zaman"] = time.time()
        with ks._KILIT:
            tum = self._dizin(kullanici)
            dizin = [x for x in tum if x["id"] != kayit["id"]]
            if len([x for x in dizin if not x.get("silindi")]) >= self.en_cok:
                raise AdimHatasi("En çok %d kayıt saklanır; kullanmadığınız bir kaydı silin." % self.en_cok)
            eski = next((x.get("dosya") for x in tum if x["id"] == kayit["id"]), None)
            dosya = hafiza_duzeni.dizin_dosyasi(tum, kayit["id"], kayit.get("ad") or self.bolum, ayrilan=(self.dizin_adi, KLASOR_DOSYASI))
            if not ks._hafiza_dosya_yaz("%s/%s" % (klasor, dosya), json.dumps(kayit, ensure_ascii=False, default=str)):
                raise AdimHatasi("%s saklanamadı (kayıt klasörüne yazılamadı)." % self.tekil)
            satir = {"id": kayit["id"], "ad": kayit["ad"], "dosya": dosya, "zaman": kayit["zaman"]}
            if self.ozet:
                satir.update(self.ozet(kayit))
            onceki = next((x for x in tum if x["id"] == kayit["id"]), None) or {}
            for alan in LISTE_ISARETLERI:           # (klasor, ust kayit, ozel, sablon yalniz listede durur: yazarken KORUNUR)
                if onceki.get(alan):
                    satir[alan] = onceki[alan]
            satir["pay"] = 1                        # (paylasim karari bilinen kayit: yeni kayit ortak alanda baslar)
            dizin.append(satir)
            ks._hafiza_dosya_yaz("%s/%s" % (klasor, self.dizin_adi), json.dumps(dizin, ensure_ascii=False))
            if eski and eski.lower() != dosya.lower() and "/" not in eski:
                ks._hafiza_dosya_sil("%s/%s" % (klasor, eski))
        return kayit

    def sil(self, kullanici, kimlik, kalici=True):
        """kalici=True: kayit ve dosyasi yok edilir. kalici=False: cop kutusuna gider (geri getirilebilir)."""
        klasor = self._klasor(kullanici)
        with ks._KILIT:
            tum = self._dizin(kullanici)
            if kalici:
                try:
                    yol = self._yol(kullanici, kimlik, tum, silinen=True)
                except AdimHatasi:
                    yol = None
                tum = [x for x in tum if x["id"] != str(kimlik)]
                if yol:
                    self._yok_et(kullanici, yol)    # kaydin dosyasi da silinir (bos dosya birakilmaz)
                    ks._hafiza_dosya_sil(self._yorum_yolu(kullanici, kimlik))       # (yorumlari da)
            else:
                for x in tum:
                    if x["id"] == str(kimlik) and not x.get("silindi"):
                        x["silindi"] = time.time()
            # cop kutusunun bakimi: suresi dolanlar ve fazlasi (en eski silinenler) yok edilir
            cop = sorted((x for x in tum if x.get("silindi")), key=lambda x: -(x.get("silindi") or 0))
            at = [x for i, x in enumerate(cop) if i >= COP_EN_COK or time.time() - (x.get("silindi") or 0) > COP_GUN * 86400]
            for x in at:
                if x.get("dosya") and "/" not in x["dosya"]:
                    self._yok_et(kullanici, "%s/%s" % (klasor, x["dosya"]))
                if x.get("yorum"):
                    ks._hafiza_dosya_sil(self._yorum_yolu(kullanici, x["id"]))
            atilan = {x["id"] for x in at}
            ks._hafiza_dosya_yaz("%s/%s" % (klasor, self.dizin_adi), json.dumps([x for x in tum if x["id"] not in atilan], ensure_ascii=False))

    def geri_getir(self, kullanici, kimlik):
        """Cop kutusundaki kaydi geri getirir."""
        klasor = self._klasor(kullanici)
        with ks._KILIT:
            tum = self._dizin(kullanici)
            x = next((x for x in tum if x["id"] == str(kimlik) and x.get("silindi")), None)
            if not x:
                raise AdimHatasi("%s silinenler arasında bulunamadı." % self.tekil)
            if len([y for y in tum if not y.get("silindi")]) >= self.en_cok:
                raise AdimHatasi("En çok %d kayıt saklanır; kullanmadığınız bir kaydı silin." % self.en_cok)
            x.pop("silindi", None)
            x["zaman"] = time.time()
            ks._hafiza_dosya_yaz("%s/%s" % (klasor, self.dizin_adi), json.dumps(tum, ensure_ascii=False))

    # ---- klasorler ve alt sayfalar ---------------------------------------------------------------------------------
    def _klasor_yolu(self, kullanici):
        return "%s/%s" % (self._klasor(kullanici), KLASOR_DOSYASI)

    def klasorler(self, kullanici):
        """Kullanicinin klasorleri, kendi sirasiyla: [{"id", "ad"}]. Bozuk satir atlanir."""
        d = ks._hafiza_dosya_oku(self._klasor_yolu(kullanici))
        return [{"id": x["id"], "ad": str(x.get("ad") or "")} for x in (d if isinstance(d, list) else [])
                if isinstance(x, dict) and _KIMLIK.match(str(x.get("id") or "")) and str(x.get("ad") or "").strip()][:KLASOR_EN_COK]

    def _klasor_yaz(self, kullanici, liste):
        if not ks._hafiza_dosya_yaz(self._klasor_yolu(kullanici), json.dumps(liste, ensure_ascii=False)):
            raise AdimHatasi("Klasör kaydedilemedi; yeniden deneyin.")

    def _klasor_adi(self, ad, liste, haric=""):
        ad = re.sub(r"\s+", " ", str(ad or "")).strip()[:KLASOR_AD_UZUN].strip()
        if not ad:
            raise AdimHatasi("Klasöre bir ad verin.")
        if any(x["ad"].lower() == ad.lower() and x["id"] != haric for x in liste):
            raise AdimHatasi("«%s» adında bir klasör zaten var." % ad)
        return ad

    def klasor_ekle(self, kullanici, ad):
        """Yeni klasor (sona eklenir). Doner: kimligi."""
        with ks._KILIT:
            liste = self.klasorler(kullanici)
            if len(liste) >= KLASOR_EN_COK:
                raise AdimHatasi("En çok %d klasör açılabilir." % KLASOR_EN_COK)
            yeni = {"id": uuid.uuid4().hex[:12], "ad": self._klasor_adi(ad, liste)}
            self._klasor_yaz(kullanici, liste + [yeni])
        return yeni["id"]

    def klasor_adlandir(self, kullanici, kimlik, ad):
        with ks._KILIT:
            liste = self.klasorler(kullanici)
            k = next((x for x in liste if x["id"] == str(kimlik)), None)
            if not k:
                raise AdimHatasi("Klasör bulunamadı; silinmiş olabilir.")
            k["ad"] = self._klasor_adi(ad, liste, haric=k["id"])
            self._klasor_yaz(kullanici, liste)

    def klasor_sil(self, kullanici, kimlik):
        """Klasoru siler; icindeki kayitlar SILINMEZ, klasorsuz kalir."""
        with ks._KILIT:
            liste = self.klasorler(kullanici)
            if not any(x["id"] == str(kimlik) for x in liste):
                raise AdimHatasi("Klasör bulunamadı; silinmiş olabilir.")
            self._klasor_yaz(kullanici, [x for x in liste if x["id"] != str(kimlik)])
            tum = self._dizin(kullanici)
            if any(x.get("klasor") == str(kimlik) for x in tum):
                for x in tum:
                    if x.get("klasor") == str(kimlik):
                        x.pop("klasor")
                ks._hafiza_dosya_yaz("%s/%s" % (self._klasor(kullanici), self.dizin_adi), json.dumps(tum, ensure_ascii=False))

    def tasi(self, kullanici, kimlik, klasor=None, ust=None):
        """Kaydi bir klasore / bir ust kaydin altina tasir. klasor: klasorun kimligi ya da "" (klasorsuz); None: dokunma.
        ust: ust kaydin kimligi ya da "" (ust yok); None: dokunma. Kayit kendisinin ya da kendi alt sayfasinin altina
        tasinamaz. Kaydin dosyasi ve «son degisiklik» zamani DEGISMEZ."""
        with ks._KILIT:
            tum = self._dizin(kullanici)
            x = next((y for y in tum if y["id"] == str(kimlik) and not y.get("silindi")), None)
            if not x:
                raise AdimHatasi("%s bulunamadı; silinmiş olabilir." % self.tekil)
            if klasor is not None:
                if klasor and not any(k["id"] == str(klasor) for k in self.klasorler(kullanici)):
                    raise AdimHatasi("Klasör bulunamadı; silinmiş olabilir.")
                if klasor:
                    x["klasor"] = str(klasor)
                else:
                    x.pop("klasor", None)
            if ust is not None:
                if ust:
                    canli = {y["id"]: y for y in tum if not y.get("silindi")}
                    if str(ust) not in canli:
                        raise AdimHatasi("%s bulunamadı; silinmiş olabilir." % self.tekil)
                    d, gorulen = str(ust), set()
                    while d and d not in gorulen:           # (dongu olmasin: ust zincirinde kaydin kendisi gecemez)
                        if d == x["id"]:
                            raise AdimHatasi("Bir kayıt kendisinin ya da kendi alt sayfasının altına taşınamaz.")
                        gorulen.add(d)
                        d = (canli.get(d) or {}).get("ust") or ""
                    x["ust"] = str(ust)
                else:
                    x.pop("ust", None)
            ks._hafiza_dosya_yaz("%s/%s" % (self._klasor(kullanici), self.dizin_adi), json.dumps(tum, ensure_ascii=False))

    # ---- isaretler ve ortak alan -----------------------------------------------------------------------------------
    def isaret(self, kullanici, kimlik, ozel=None, sablon=None):
        """Kaydin LISTEDEKI isaretleri. ozel=True: yalniz sahibi gorur (yoksa ortak alanda herkes gorur). sablon=True:
        herkesin «Şablon» menusunde cikar. None: dokunma. Kaydin dosyasi ve «son degisiklik» zamani DEGISMEZ."""
        with ks._KILIT:
            tum = self._dizin(kullanici)
            x = next((y for y in tum if y["id"] == str(kimlik) and not y.get("silindi")), None)
            if not x:
                raise AdimHatasi("%s bulunamadı; silinmiş olabilir." % self.tekil)
            for alan, v in (("ozel", ozel), ("sablon", sablon)):
                if v is True:
                    x[alan] = True
                elif v is False:
                    x.pop(alan, None)
            ks._hafiza_dosya_yaz("%s/%s" % (self._klasor(kullanici), self.dizin_adi), json.dumps(tum, ensure_ascii=False))

    def ortak_liste(self, kullanici):
        """BASKA kullanicilarin ortak (silinmemis, «Yalnız Ben» yapilmamis) kayitlari; her satirda "sahip" (klasor adi) ve
        "sahip_ad". Klasor ve ust kayit bilgisi sahibinin kisisel duzenidir: gonderilmez. Son degisen ustte."""
        cikti = []
        for u in kullanicilar():
            if u["k"] == kullanici:
                continue
            try:
                satirlar = self._dizin(u["k"])
            except AdimHatasi:
                continue
            for x in satirlar:
                if x.get("silindi") or x.get("ozel"):
                    continue
                y = dict((k, v) for k, v in x.items() if k not in ("dosya", "klasor", "ust", "ozel", "pay"))
                y["sahip"], y["sahip_ad"] = u["k"], u["ad"]
                cikti.append(_yorum_alani(y, kullanici))
        return sorted(cikti, key=lambda x: -(x.get("zaman") or 0))

    def ortak_oku(self, sahip, kimlik):
        """Baska bir kullanicinin ORTAK kaydi (salt okunur). Silinmis ya da «Yalnız Ben» yapilmis kayit bulunamaz sayilir."""
        yok = "%s bulunamadı; sahibi silmiş ya da yalnız kendine açmış olabilir." % self.tekil
        if not _KULLANICI.match(str(sahip or "")) or not _KIMLIK.match(str(kimlik or "")):
            raise AdimHatasi(yok)
        tum = self._dizin(sahip)
        x = next((y for y in tum if y["id"] == str(kimlik)), None)
        if not x or x.get("silindi") or x.get("ozel"):
            raise AdimHatasi(yok)
        try:
            return self.oku(sahip, kimlik)
        except AdimHatasi:
            raise AdimHatasi(yok)

    def sahip_adi(self, sahip):
        return next((u["ad"] for u in kullanicilar() if u["k"] == sahip), sahip)

    # ---- yorumlar ---------------------------------------------------------------------------------------------------
    # Bir kayda (kendi kaydina ya da baskasinin ORTAK kaydina) herkes yorum yazabilir: salt okunur paylasim tek yonlu
    # kalmaz. Yorumlar kaydin SAHIBININ klasorunde durur (<bolum>/yorumlar/<kimlik>.json); kaydin kendisi ve «son
    # degisiklik» zamani DEGISMEZ. Sayi ve son yorum dizin satirinda tutulur (liste bunlari ek okuma yapmadan gosterir).
    def _yorum_yolu(self, sahip, kimlik):
        return "%s/yorumlar/%s.json" % (self._klasor(sahip), kimlik)

    def _yorum_sahibi(self, kullanici, sahip, kimlik):
        """Yetki: kendi kaydim ya da baskasinin ORTAK (silinmemis, «Yalnız Ben» yapilmamis) kaydi. Doner: sahip."""
        sahip = str(sahip or "") or kullanici
        yok = "%s bulunamadı; sahibi silmiş ya da yalnız kendine açmış olabilir." % self.tekil
        if not _KULLANICI.match(sahip) or not _KIMLIK.match(str(kimlik or "")):
            raise AdimHatasi(yok)
        x = next((y for y in self._dizin(sahip) if y["id"] == str(kimlik)), None)
        if not x or x.get("silindi") or (sahip != kullanici and x.get("ozel")):
            raise AdimHatasi(yok)
        return sahip

    def _yorum_oku(self, sahip, kimlik):
        d = ks._hafiza_dosya_oku(self._yorum_yolu(sahip, kimlik))
        return [x for x in d if isinstance(x, dict) and x.get("id")] if isinstance(d, list) else []

    def _yorum_yaz(self, sahip, kimlik, liste):
        if not ks._hafiza_dosya_yaz(self._yorum_yolu(sahip, kimlik), json.dumps(liste, ensure_ascii=False)):
            raise AdimHatasi("Yorum saklanamadı (kayıt klasörüne yazılamadı).")
        tum = self._dizin(sahip)
        x = next((y for y in tum if y["id"] == str(kimlik)), None)
        if x:
            for alan in ("yorum", "yorum_son", "yorum_k"):
                x.pop(alan, None)
            if liste:
                x["yorum"], x["yorum_son"], x["yorum_k"] = len(liste), liste[-1].get("zaman"), liste[-1].get("k")
            ks._hafiza_dosya_yaz("%s/%s" % (self._klasor(sahip), self.dizin_adi), json.dumps(tum, ensure_ascii=False))

    def _yorum_gorunum(self, kullanici, sahip, liste):
        cikti = []
        for x in liste:
            y = {"id": x["id"], "ad": x.get("ad") or x.get("k") or "", "metin": str(x.get("metin") or ""), "zaman": x.get("zaman"),
                 "benim": x.get("k") == kullanici, "silinebilir": x.get("k") == kullanici or sahip == kullanici}
            for alan in ("alinti", "sira", "hedef", "ust"):
                if x.get(alan) not in (None, ""):
                    y[alan] = x[alan]
            if not x.get("ust"):                    # (zincirin basi: «Çözüldü» yapilabilir)
                y["cozuldu"] = bool(x.get("cozuldu"))
                y["cozulebilir"] = y["silinebilir"]
            cikti.append(y)
        return cikti

    def yorumlar(self, kullanici, sahip, kimlik):
        """Kaydin yorumlari, eskiden yeniye. Her yorum: {"id", "ad", "metin", "zaman", "benim", "silinebilir"} ve varsa
        "alinti" + "sira" (yorumun baglandigi yazi ve o yazinin kayittaki kacinci gecisi), "hedef" (tahtada sekil
        kimligi), "ust" (yanitlanan yorum). Zincirin basinda "cozuldu" ve "cozulebilir" de vardir."""
        sahip = self._yorum_sahibi(kullanici, sahip, kimlik)
        return self._yorum_gorunum(kullanici, sahip, self._yorum_oku(sahip, kimlik))

    def yorum_ekle(self, kullanici, sahip, kimlik, metin, alinti=None, sira=None, hedef=None, ust=None):
        """Yorum ekler. alinti / sira: yorum kayittaki bir YAZIYA baglanir (kaydin icerigi DEGISMEZ: ekran alintiyi
        yazida arayip isaretler; yazi sonradan degisirse yorum alintisiyla kalir). hedef: tahtada bir sekil. ust: bir
        yorumun YANITI (yalniz zincirin basina yanit yazilir; yanit alinti tasimaz; cozulmus zincir yanitla yeniden acilir)."""
        sahip = self._yorum_sahibi(kullanici, sahip, kimlik)
        metin = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t\r\f\v]+", " ", str(metin or "")).strip())[:YORUM_UZUN].strip()
        if not metin:
            raise AdimHatasi("Önce yorumunuzu yazın.")
        with ks._KILIT:
            liste = self._yorum_oku(sahip, kimlik)
            if len(liste) >= YORUM_EN_COK:
                raise AdimHatasi("Bir kayıtta en çok %d yorum saklanır; eski yorumları silin." % YORUM_EN_COK)
            y = {"id": uuid.uuid4().hex[:12], "k": kullanici, "ad": self.sahip_adi(kullanici), "metin": metin, "zaman": time.time()}
            if ust:
                bas = next((x for x in liste if x["id"] == str(ust) and not x.get("ust")), None)
                if not bas:
                    raise AdimHatasi("Yanıtlanan yorum bulunamadı; silinmiş olabilir.")
                y["ust"] = bas["id"]
                bas.pop("cozuldu", None)
            else:
                al = re.sub(r"\s+", " ", str(alinti or "")).strip()[:YORUM_ALINTI_UZUN].strip()
                if al:
                    y["alinti"] = al
                    y["sira"] = sira if isinstance(sira, int) and not isinstance(sira, bool) and 0 <= sira < 10000 else 0
                if isinstance(hedef, str) and _YORUM_HEDEF.match(hedef):
                    y["hedef"] = hedef
            liste.append(y)
            self._yorum_yaz(sahip, kimlik, liste)
        return self._yorum_gorunum(kullanici, sahip, liste)

    def yorum_sil(self, kullanici, sahip, kimlik, yorum):
        """Yorumu YAZAN ya da kaydin SAHIBI siler. Zincirin basi silinince yanitlari da silinir."""
        sahip = self._yorum_sahibi(kullanici, sahip, kimlik)
        with ks._KILIT:
            liste = self._yorum_oku(sahip, kimlik)
            x = next((y for y in liste if y["id"] == str(yorum or "")), None)
            if not x:
                raise AdimHatasi("Yorum bulunamadı; silinmiş olabilir.")
            if x.get("k") != kullanici and sahip != kullanici:
                raise AdimHatasi("Bu yorumu yalnız yazan ya da kaydın sahibi silebilir.")
            liste = [y for y in liste if y is not x and y.get("ust") != x["id"]]
            self._yorum_yaz(sahip, kimlik, liste)
        return self._yorum_gorunum(kullanici, sahip, liste)

    def yorum_coz(self, kullanici, sahip, kimlik, yorum, cozuldu=True):
        """Zincir «Çözüldü» yapilir / yeniden acilir (zinciri baslatan ya da kaydin sahibi). Yorumlar SILINMEZ."""
        sahip = self._yorum_sahibi(kullanici, sahip, kimlik)
        with ks._KILIT:
            liste = self._yorum_oku(sahip, kimlik)
            x = next((y for y in liste if y["id"] == str(yorum or "") and not y.get("ust")), None)
            if not x:
                raise AdimHatasi("Yorum bulunamadı; silinmiş olabilir.")
            if x.get("k") != kullanici and sahip != kullanici:
                raise AdimHatasi("Bu yorumu yalnız yazan ya da kaydın sahibi çözüldü yapabilir.")
            if cozuldu:
                x["cozuldu"] = True
            else:
                x.pop("cozuldu", None)
            self._yorum_yaz(sahip, kimlik, liste)
        return self._yorum_gorunum(kullanici, sahip, liste)

    def yorum_islem(self, kullanici, ad, govde):
        """Sayfadan gelen yorum istegi. Doner: {"yorumlar", "yorum_sinir"}."""
        govde = govde or {}
        sahip, kimlik = str(govde.get("sahip") or ""), str(govde.get("id") or "")
        if ad == "yorum_ekle":
            liste = self.yorum_ekle(kullanici, sahip, kimlik, govde.get("metin"), alinti=govde.get("alinti"), sira=govde.get("sira"), hedef=govde.get("hedef"), ust=govde.get("ust"))
        elif ad == "yorum_coz":
            liste = self.yorum_coz(kullanici, sahip, kimlik, govde.get("yorum"), govde.get("cozuldu") is not False)
        elif ad == "yorum_sil":
            liste = self.yorum_sil(kullanici, sahip, kimlik, govde.get("yorum"))
        else:
            liste = self.yorumlar(kullanici, sahip, kimlik)
        return {"yorumlar": liste, "yorum_sinir": {"uzun": YORUM_UZUN, "en_cok": YORUM_EN_COK, "alinti": YORUM_ALINTI_UZUN}}

