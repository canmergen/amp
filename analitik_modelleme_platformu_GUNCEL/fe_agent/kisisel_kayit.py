# -*- coding: utf-8 -*-
"""fe_agent/kisisel_kayit.py - KULLANICININ KISISEL KAYITLARI: listesi (dizini) olan klasor.

NE
  «Notlar» (fe_agent/notlar.py) ve «Tasarım Tahtası» (fe_agent/tasarim.py) sayfalarinin ortak kayit duzeni. Kayitlar
  calismadan BAGIMSIZDIR ve KULLANICIYA OZELDIR: her kullanici yalniz kendi klasorunu gorur.

KAYIT (kalici klasorde; hafiza_duzeni.kisisel_klasor):
  /kisisel_kayitlar/<kullanici>/<bolum>/<KAYDIN ADI>.json      kaydin kendisi ({"id", "ad", "zaman", ...})
  /kisisel_kayitlar/<kullanici>/<bolum>/<dizin_adi>            liste: [{"id", "ad", "dosya", "zaman", ...ozet alanlari}]
  Dosyanin adi kaydin adidir (gosterge panolarindaki gibi); kayit yeniden adlandirilinca dosya da yeni adiyla yazilir,
  eskisi silinir. Dil modeli burada kullanilmaz.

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
        return [x for x in d if isinstance(x, dict) and x.get("id")] if isinstance(d, list) else []

    def liste(self, kullanici):
        """Kayitlar (silinmemisler), son degisen ustte."""
        return [dict((k, v) for k, v in x.items() if k != "dosya") for x in sorted(self._dizin(kullanici), key=lambda x: -(x.get("zaman") or 0)) if not x.get("silindi")]

    def silinenler(self, kullanici):
        """Silinmis (cop kutusundaki) kayitlar, son silinen ustte: [{"id", "ad", "zaman", "silindi", ...}]."""
        return [dict((k, v) for k, v in x.items() if k != "dosya") for x in sorted(self._dizin(kullanici), key=lambda x: -(x.get("silindi") or 0)) if x.get("silindi")]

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
            dosya = hafiza_duzeni.dizin_dosyasi(tum, kayit["id"], kayit.get("ad") or self.bolum, ayrilan=(self.dizin_adi,))
            if not ks._hafiza_dosya_yaz("%s/%s" % (klasor, dosya), json.dumps(kayit, ensure_ascii=False, default=str)):
                raise AdimHatasi("%s saklanamadı (kayıt klasörüne yazılamadı)." % self.tekil)
            satir = {"id": kayit["id"], "ad": kayit["ad"], "dosya": dosya, "zaman": kayit["zaman"]}
            if self.ozet:
                satir.update(self.ozet(kayit))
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
