# -*- coding: utf-8 -*-
"""fe_agent/degisken_uretim.py - OZETLEME ADIMININ GENIS TARIFI: bir olay tablosundan (islem, hareket) anahtar basina
COK SAYIDA degisken.

NEDEN
  Ozetleme adimi (adim_donusum.py) olcu x tek kolonun degerleri x «son N gun / ay» carpimini uretir. Bir islem
  tablosundan modele girecek degiskenler bundan fazlasini ister: birden cok SUZGEC BOYUTUNUN carpimi (yon x kategori x
  saat dilimi), bas - bitis GUN ARALIKLARI (3 - 5 gun once), yeni olculer (gunluk ortalama, pay, son islemden beri gun)
  ve pencereler arasi ORAN / FARK. Bu dosya o tarifi dogrular, degiskenleri sayar ve adlandirir, SQL'ini ve pandas
  karsiligini uretir. Dil modeli KULLANILMAZ; sayilari kod hesaplar.

TARIF (adimin "tarif" alani; yoksa adim eski haliyle calisir, adlari degismez)
  on_ek     : degisken adlarinin basi (tablo kodu; or. "ISL").
  boyutlar  : SUZGEC BOYUTLARI. Her boyutun dilimleri vardir; degiskenler her boyuttan «hepsi» ya da bir dilim secilerek
              carpilir (2 boyut, 2 ve 3 dilim: (1 + 2) x (1 + 3) = 12 birlesim). Dilim turleri:
                esit      : iki kolon AYNI   (or. MBB = GONDEREN_TARAF_ID -> giden islem)
                deger     : kolon su degerlerden biri (or. PROJE_KODU icinde GDH)
                icerir    : metin kolonu su sozcuklerden birini iceriyor (buyuk / kucuk harf ayirmadan)
                saat      : zaman damgasinin saati su aralikta (or. 0 - 6: 00:00 - 05:59)
                haftasonu : olay tarihi cumartesi ya da pazar
  araliklar : GUN ARALIGI pencereleri: [bas, bit] = referanstan bas ile bit gun once (ikisi de DAHIL). [1, 3] «son 3 gun,
              referans gunu haric» ile aynidir; [0, 2] referans gununu de sayar.
  turevler  : PENCERELER ARASI degiskenler: {"tur": "oran" | "fark", "a": [bas, bit], "b": [bas, bit]}. Adet ve toplam
              olculerinde, her dilim birlesimi icin a / b (b sifirsa bos) ya da a - b.

OLCULER (adim_donusum.ISLEVLER'e eklenenler)
  gun           : islem yapilan FARKLI GUN sayisi.
  son / ilk     : penceredeki en YENI / en ESKI islemin referanstan kac gun once oldugu.
  gunluk_adet   : adet / pencerenin gun sayisi.        gunluk_toplam : toplam / pencerenin gun sayisi.
  pay_adet      : dilimin adedi / AYNI penceredeki butun satirlarin adedi (dilimsiz birlesimde uretilmez).
  pay_toplam    : dilimin toplami / ayni penceredeki toplam.

ADLAR
  ON_EK _ dilim kodlari (boyut sirasinda) _ pencere _ olcu. Oracle'da olusturulabilsin diye EN COK 30 KARAKTER, harfle
  baslar, yalniz buyuk harf / rakam / alt cizgi; ayni ad iki kez uretilmez. Adlar KENDILIGINDEN KISALTILMAZ (kisaltilmis
  ad okunmaz): en uzun ad 30 karakteri asiyorsa tarif kabul edilmez ve hangi adin kac karakter oldugu soylenir; on ek
  ya da dilim kodlari kisaltilir (ad_denetle).
  Pencere kodu: «son N gun» -> NG, aralik -> G<bas>_<bit>, «son N ay» -> NA.

SQL ve PANDAS AYNI SONUCU VERIR (testte sqlite ile karsilastirilir). Yardimci kolonlar ic sorguda bir kez hesaplanir:
  AMP_GUN_FARK (referans - olay, gun), AMP_GUN_NO (olay gununun sira numarasi), AMP_SAAT (olay saati).
"""
import itertools
import re

from fe_agent import adim_donusum as D
from fe_agent.akis_durum import AdimHatasi

OZELLIK_EN_COK = 990            # Oracle'da bir tablo / gorunum en cok 1000 kolon tasir (anahtarlara yer kalsin)
BOYUT_EN_COK = 4
DILIM_EN_COK = 12
ARALIK_EN_COK = 12
ARALIK_GUN_EN_COK = D.PENCERE_GUN_EN_COK
TUREV_EN_COK = 8
SOZCUK_EN_COK = 12
ETIKET_EN_UZUN = 60
GUN_NO_KOLONU = "AMP_GUN_NO"
SAAT_KOLONU = "AMP_SAAT"
_ON_EK = re.compile(r"^[A-Z][A-Z0-9]{1,5}$")
_KOD = re.compile(r"^[A-Z0-9]{1,8}$")
_SOZCUK = re.compile(r"^[A-Z0-9][A-Z0-9 .\-]{0,39}$")
DILIM_TURLERI = {"esit": "İki kolon aynı", "deger": "Kolonun değeri", "icerir": "Metin içeriyor", "saat": "Saat aralığı",
                 "haftasonu": "Hafta sonu"}
# yeni olculer: islev -> (ad kodu, aciklama, gereken)
YENI_ISLEVLER = {"gun": ("GUN", "işlem yapılan farklı gün sayısı"), "son": ("SON", "en yeni işlemin kaç gün önce olduğu"),
                 "ilk": ("ILK", "en eski işlemin kaç gün önce olduğu"), "gunluk_adet": ("GAD", "günlük ortalama satır sayısı"),
                 "gunluk_toplam": ("GTOP", "günlük ortalaması"), "pay_adet": ("PAD", "satır sayısının aynı penceredeki bütün satırlara oranı"),
                 "pay_toplam": ("PTOP", "toplamının aynı penceredeki toplama oranı")}
ISLEV_KODU = dict((k, v[0]) for k, v in D.ISLEVLER.items())
ISLEV_KODU.update((k, v[0]) for k, v in YENI_ISLEVLER.items())
KOLONSUZ = ("adet", "gun", "son", "ilk", "gunluk_adet", "pay_adet")       # olcu kolonu istemeyen islevler
GUN_ISTEYEN = ("gun", "son", "ilk")                                         # olay tarihi GUN icermeli
PENCERE_ISTEYEN = ("gunluk_adet", "gunluk_toplam")                          # gun penceresi olmadan uretilmez
TUREV_TABANI = {"adet": "adet", "toplam": "toplam"}                         # oran / fark bu olculerde uretilir
TUREV_KODU = {"oran": "ORN", "fark": "FRK"}


def alan_bilgisi():
    """Ekrandaki formun bildigi sabitler (hepsi buradan; arayuz kendi listesini tutmaz)."""
    return {"islevler": dict((k, ISLEV_ADI(k)) for k in YENI_ISLEVLER), "kolonsuz": list(KOLONSUZ), "dilim_turleri": DILIM_TURLERI,
            "turevler": {"oran": "Oran", "fark": "Fark"}, "turev_tabani": list(TUREV_TABANI), "gunluk": list(PENCERE_ISTEYEN),
            "pay": ["pay_adet", "pay_toplam"], "ozellik_en_cok": OZELLIK_EN_COK, "boyut_en_cok": BOYUT_EN_COK,
            "dilim_en_cok": DILIM_EN_COK, "aralik_en_cok": ARALIK_EN_COK, "turev_en_cok": TUREV_EN_COK, "ad_en_uzun": D.AD_EN_UZUN}


def tarifli(adim):
    return isinstance((adim or {}).get("tarif"), dict)


# ===========================================================================
# DOGRULAMA
# ===========================================================================
def _kod(ham, ne):
    kod = D._temiz(ham, 8)
    if not _KOD.match(kod or ""):
        raise AdimHatasi("%s kodu 1-8 karakter olmalı (harf ve rakam): «%s»." % (ne, str(ham)[:20]))
    return kod


def _etiket(ham):
    return re.sub(r"\s+", " ", str(ham or "")).strip()[:ETIKET_EN_UZUN]


def _aralik(ham):
    try:
        bas, bit = int(ham[0]), int(ham[1])
    except (TypeError, ValueError, IndexError):
        raise AdimHatasi("Gün aralığı iki sayı olmalı (başlangıç ve bitiş; ör. 3 ve 5).")
    if not 0 <= bas <= bit <= ARALIK_GUN_EN_COK:
        raise AdimHatasi("Gün aralığında başlangıç bitişten büyük olamaz ve ikisi de 0 ile %d arasında olmalı (%d - %d)."
                         % (ARALIK_GUN_EN_COK, bas, bit))
    return [bas, bit]


def dogrula(ham, kolonlar, adim):
    """Tarifi dogrular ve sade halini doner. adim: ozetleme adiminin dogrulanmis diger alanlari (anahtar, olculer,
    zaman). Hata: AdimHatasi (kullaniciya soylenir)."""
    ham = ham if isinstance(ham, dict) else {}
    on_ek = D._temiz(ham.get("on_ek") or "", 6)
    if not _ON_EK.match(on_ek or ""):
        raise AdimHatasi("Değişken adlarının ön eki 2-6 karakter olmalı ve harfle başlamalı (ör. ISL).")
    z = adim.get("zaman")
    gunlu = bool(z) and z["bicim"] in D.GUN_BICIMLERI and (z["referans"]["tur"] != "kolon" or z["referans"]["bicim"] in D.GUN_BICIMLERI)
    boyutlar, kodlar = [], set()
    for b in ham.get("boyutlar") or []:
        if not isinstance(b, dict):
            continue
        tur = str(b.get("tur") or "")
        if tur not in DILIM_TURLERI:
            raise AdimHatasi("Süzgeç boyutunun türü geçersiz.")
        boyut = {"tur": tur, "ad": _etiket(b.get("ad")) or DILIM_TURLERI[tur], "dilimler": []}
        if tur in ("deger", "icerir", "saat"):
            boyut["kolon"] = D._kolon_iste(b.get("kolon"), kolonlar, "Süzgeç kolonu")
        if tur == "deger":
            boyut["tip"] = "sayı" if b.get("tip") == "sayı" else "metin"
        if tur == "haftasonu":
            if not z or z["bicim"] not in D.GUN_BICIMLERI:
                raise AdimHatasi("Hafta sonu süzgeci için gün içeren bir olay tarihi kolonu seçilmeli.")
            dilimler = [{"kod": b.get("kod") or "HS", "etiket": "hafta sonu yapılan"}]
        else:
            dilimler = b.get("dilimler") or []
        for d in dilimler:
            if not isinstance(d, dict):
                continue
            dilim = {"kod": _kod(d.get("kod"), "Dilim"), "etiket": _etiket(d.get("etiket"))}
            if dilim["kod"] in kodlar:
                raise AdimHatasi("«%s» dilim kodu iki kez kullanılmış; her dilimin kodu ayrı olmalı." % dilim["kod"])
            if tur == "esit":
                dilim["kolon"] = D._kolon_iste(d.get("kolon"), kolonlar, "Karşılaştırılan kolon")
                dilim["kolon2"] = D._kolon_iste(d.get("kolon2"), kolonlar, "Karşılaştırılan kolon")
                if dilim["kolon"] == dilim["kolon2"]:
                    raise AdimHatasi("«%s» dilimi bir kolonu kendisiyle karşılaştırıyor." % dilim["kod"])
            elif tur == "deger":
                hamd = d.get("degerler")
                parcalar = hamd if isinstance(hamd, (list, tuple)) else [p.strip() for p in str(hamd or "").split(",")]
                degerler = []
                for p in parcalar:
                    if str(p).strip() != "":
                        v = D._deger_dogrula(p, boyut["tip"])
                        if v not in degerler:
                            degerler.append(v)
                if not degerler or len(degerler) > D.ICINDE_EN_COK:
                    raise AdimHatasi("«%s» dilimi için 1 ile %d arasında değer verin." % (dilim["kod"], D.ICINDE_EN_COK))
                dilim["degerler"] = degerler
            elif tur == "icerir":
                hams = d.get("sozcukler")
                parcalar = hams if isinstance(hams, (list, tuple)) else [p.strip() for p in str(hams or "").split(",")]
                sozcukler = []
                for p in parcalar:
                    s = re.sub(r"\s+", " ", str(p).translate(D._TR)).strip().upper()
                    if not s:
                        continue
                    if not _SOZCUK.match(s):
                        raise AdimHatasi("Aranan sözcük yalnız harf, rakam, boşluk, nokta ve tire içerebilir: «%s»." % str(p)[:40])
                    if s not in sozcukler:
                        sozcukler.append(s)
                if not sozcukler or len(sozcukler) > SOZCUK_EN_COK:
                    raise AdimHatasi("«%s» dilimi için 1 ile %d arasında sözcük verin." % (dilim["kod"], SOZCUK_EN_COK))
                dilim["sozcukler"] = sozcukler
            elif tur == "saat":
                try:
                    bas, bit = int(d.get("bas")), int(d.get("bit"))
                except (TypeError, ValueError):
                    raise AdimHatasi("Saat aralığı iki tam sayı olmalı (ör. 0 ve 6).")
                if not 0 <= bas < bit <= 24:
                    raise AdimHatasi("Saat aralığı 0 ile 24 arasında olmalı ve başlangıç bitişten küçük olmalı (%d - %d)." % (bas, bit))
                dilim["bas"], dilim["bit"] = bas, bit
            kodlar.add(dilim["kod"])
            boyut["dilimler"].append(dilim)
        if not boyut["dilimler"]:
            raise AdimHatasi("«%s» boyutu için en az bir dilim tanımlayın." % boyut["ad"])
        if len(boyut["dilimler"]) > DILIM_EN_COK:
            raise AdimHatasi("Bir boyutta en çok %d dilim olabilir." % DILIM_EN_COK)
        boyutlar.append(boyut)
    if len(boyutlar) > BOYUT_EN_COK:
        raise AdimHatasi("En çok %d süzgeç boyutu tanımlanabilir." % BOYUT_EN_COK)
    # CAPRAZ: en cok kac boyut BIRLIKTE suzulur (1: her boyut tek basina; bos: hepsi birbiriyle). Dort boyutun tam
    # carpimi hem degisken sayisini hem ad uzunlugunu sisirir; ornek veri setlerinde de boyutlar ikiser ikiser carpilir
    capraz = len(boyutlar)
    if ham.get("capraz") not in (None, "") and boyutlar:
        try:
            capraz = int(ham.get("capraz"))
        except (TypeError, ValueError):
            raise AdimHatasi("Birlikte süzülen boyut sayısı tam sayı olmalı.")
        if not 1 <= capraz <= len(boyutlar):
            raise AdimHatasi("Birlikte süzülen boyut sayısı 1 ile %d (boyut sayısı) arasında olmalı." % len(boyutlar))
    araliklar = []
    for a in ham.get("araliklar") or []:
        a = _aralik(a)
        if a not in araliklar:
            araliklar.append(a)
    if len(araliklar) > ARALIK_EN_COK:
        raise AdimHatasi("En çok %d gün aralığı tanımlanabilir." % ARALIK_EN_COK)
    if araliklar and not gunlu:
        raise AdimHatasi("Gün aralığı için gün içeren bir olay tarihi ve referans seçilmeli (tarih ya da YYYYAAGG).")
    tum = [[1, g] for g in ((z or {}).get("gun_pencereler") or [])] + araliklar
    turevler = []
    for t in ham.get("turevler") or []:
        if not isinstance(t, dict):
            continue
        tur = str(t.get("tur") or "")
        if tur not in TUREV_KODU:
            raise AdimHatasi("Pencereler arası değişkenin türü «oran» ya da «fark» olmalı.")
        a, b = _aralik(t.get("a")), _aralik(t.get("b"))
        if a == b:
            raise AdimHatasi("Oran / fark için iki AYRI gün aralığı seçin.")
        for x in (a, b):
            if x not in tum:
                raise AdimHatasi("Oran / fark yalnız tanımlı pencereler arasında kurulur: %d - %d gün aralığı pencerelerde yok." % (x[0], x[1]))
        kayit = {"tur": tur, "a": a, "b": b}
        if kayit not in turevler:
            turevler.append(kayit)
    if len(turevler) > TUREV_EN_COK:
        raise AdimHatasi("En çok %d oran / fark tanımlanabilir." % TUREV_EN_COK)
    if turevler and not any(o["islev"] in TUREV_TABANI for o in adim["olculer"]):
        raise AdimHatasi("Oran / fark için ölçülerde «satır sayısı» ya da bir «toplam» olmalı.")
    if adim.get("kirilim"):
        raise AdimHatasi("Geniş tarifte değer kırılımı «süzgeç boyutu» olarak tanımlanır; ayrıca değer kırılımı seçmeyin.")
    for o in adim["olculer"]:
        if o["islev"] in GUN_ISTEYEN and not gunlu:
            raise AdimHatasi("«%s» ölçüsü için gün içeren bir olay tarihi ve referans seçilmeli." % ISLEV_ADI(o["islev"]))
        if o["islev"] in PENCERE_ISTEYEN and not tum:
            raise AdimHatasi("«%s» ölçüsü için en az bir gün penceresi ya da gün aralığı tanımlayın." % ISLEV_ADI(o["islev"]))
        if o["islev"] in ("pay_adet", "pay_toplam") and not boyutlar:
            raise AdimHatasi("«%s» ölçüsü için en az bir süzgeç boyutu tanımlayın (pay, bir dilimin bütüne oranıdır)." % ISLEV_ADI(o["islev"]))
    if any(b["tur"] == "saat" for b in boyutlar) and any(b["tur"] == "saat" and b["kolon"] in adim["anahtar"] for b in boyutlar):
        raise AdimHatasi("Saat süzgecinin kolonu anahtar kolonlardan biri olamaz.")
    return {"on_ek": on_ek, "boyutlar": boyutlar, "capraz": capraz, "araliklar": araliklar, "turevler": turevler}


def ISLEV_ADI(islev):
    return D.ISLEV_ADI.get(islev) or {"gun": "İşlem yapılan gün sayısı", "son": "En yeni işlem (gün önce)", "ilk": "En eski işlem (gün önce)",
                                      "gunluk_adet": "Günlük ortalama satır sayısı", "gunluk_toplam": "Günlük ortalama (toplam / gün)",
                                      "pay_adet": "Satır sayısı payı", "pay_toplam": "Toplam payı"}[islev]


def kullanilan(adim):
    """Tarifin kaynaktan okudugu kolonlar (adimin diger kolonlarina eklenir)."""
    cikti = []
    for b in adim["tarif"]["boyutlar"]:
        if b.get("kolon"):
            cikti.append(b["kolon"])
        for d in b["dilimler"]:
            cikti += [d[x] for x in ("kolon", "kolon2") if d.get(x)]
    return cikti


# ===========================================================================
# DEGISKENLER: sayim, ad, aciklama
# ===========================================================================
def _pencereler(adim):
    """[{"birim": "ay" | "gun", "bas", "bit", "kod", "metin"}]; pencere yoksa [None]."""
    z, cikti = adim.get("zaman") or {}, []
    for p in z.get("pencereler") or []:
        cikti.append({"birim": "ay", "bas": 1, "bit": p, "kod": "%dA" % p, "metin": "Son %d ayda (referans ayı hariç)" % p})
    for g in z.get("gun_pencereler") or []:
        cikti.append({"birim": "gun", "bas": 1, "bit": g, "kod": "%dG" % g, "metin": "Son %d günde (referans günü hariç)" % g})
    for bas, bit in adim["tarif"]["araliklar"]:
        if any(c["birim"] == "gun" and c["bas"] == bas and c["bit"] == bit for c in cikti):
            continue
        metin = ("Referans gününde" if bit == 0 else "Referans günü dahil son %d günde" % (bit + 1)) if bas == 0 \
            else ("%d gün önce" % bas if bas == bit else "%d - %d gün önce" % (bas, bit))
        cikti.append({"birim": "gun", "bas": bas, "bit": bit, "kod": "G%d_%d" % (bas, bit), "metin": metin})
    return cikti or [None]


def _pencere_bul(adim, aralik):
    return next(p for p in _pencereler(adim) if p and p["birim"] == "gun" and [p["bas"], p["bit"]] == list(aralik))


def _dilim_metni(boyut, dilim):
    if dilim.get("etiket"):
        return dilim["etiket"]
    if boyut["tur"] == "esit":
        return "%s = %s olan" % (dilim["kolon"], dilim["kolon2"])
    if boyut["tur"] == "deger":
        return "%s %s olan" % (boyut["kolon"], ("= %s" % dilim["degerler"][0]) if len(dilim["degerler"]) == 1 else "şunlardan biri (%s)" % ", ".join(dilim["degerler"]))
    if boyut["tur"] == "icerir":
        return "%s içinde %s geçen" % (boyut["kolon"], " ya da ".join(dilim["sozcukler"]))
    if boyut["tur"] == "saat":
        return "saati %02d:00 - %02d:59 arasında olan" % (dilim["bas"], dilim["bit"] - 1)
    return "hafta sonu (cumartesi, pazar) yapılan"


def _birlesimler(adim):
    """Boyutlarin carpimi: her biri [(boyut, dilim) ...] (bos liste = dilimsiz, butun satirlar). "capraz": bir
    degiskende en cok kac boyut birlikte suzulur (verilmediyse hepsi)."""
    secenekler = [[None] + [(b, d) for d in b["dilimler"]] for b in adim["tarif"]["boyutlar"]]
    if not secenekler:
        return [[]]
    capraz = adim["tarif"].get("capraz") or len(secenekler)
    hepsi = ([x for x in secim if x is not None] for secim in itertools.product(*secenekler))
    return [secim for secim in hepsi if len(secim) <= capraz]


def _olcu_kodu(o, adim):
    """Olcunun addaki kodu: islev kodu; ayni islev birden cok kolonda kullaniliyorsa kolonun kisa adi da eklenir."""
    kod = ISLEV_KODU[o["islev"]]
    ayni = [x for x in adim["olculer"] if x["islev"] == o["islev"]]
    return kod if len(ayni) < 2 or not o.get("kolon") else "%s_%s" % (kod, D._temiz(o["kolon"], 8))


def _sigdir(parcalar, dilim_yeri, dolu):       # pylint: disable=unused-argument
    """Parcalari alt cizgiyle birlestirir. Ad D.AD_EN_UZUN'u asarsa sondan kesilir (dogrulamadan gecen tarifte asmaz:
    bkz. ad_denetle); ad tekil olana kadar sonuna sayi eklenir."""
    ad = "_".join(parcalar)[:D.AD_EN_UZUN].strip("_")
    taban, n = ad, 2
    while ad.upper() in dolu:
        son = "_%d" % n
        ad, n = taban[:D.AD_EN_UZUN - len(son)].strip("_") + son, n + 1
    dolu.add(ad.upper())
    return ad


def _olcu_metni(o):
    if o["islev"] == "adet":
        return "satır sayısı"
    if o["islev"] in YENI_ISLEVLER:
        metin = YENI_ISLEVLER[o["islev"]][1]
        return ("%s %s" % (o["kolon"], metin)) if o.get("kolon") else metin
    return "%s %s" % (o["kolon"], D.ISLEVLER[o["islev"]][1])


def ozellikler(adim):
    """Tarifli adimin urettigi degiskenler. adim_donusum.ozellikler ile AYNI alanlar ("ad", "kolon", "islev", "deger",
    "pencere", "pencere_gun", "aciklama") + "dilimler" [(boyut, dilim)], "p" (pencere kaydi | None), "turev"
    ({"tur", "a", "b"} | None), "kaynaklar" (dayandigi butun kolonlar)."""
    tarif, z = adim["tarif"], adim.get("zaman")
    dolu = set(k.upper() for k in adim.get("anahtar") or [])
    zaman_kolonlari = ([z["kolon"]] + ([z["referans"]["kolon"]] if z["referans"]["tur"] == "kolon" else [])) if z else []
    cikti = []

    def ekle(o, secim, p, turev=None):
        islev = o["islev"]
        dilim_kodlari = [d["kod"] for _b, d in secim]
        if turev:
            orta = [_olcu_kodu(o, adim), TUREV_KODU[turev["tur"]], _pencere_bul(adim, turev["a"])["kod"], _pencere_bul(adim, turev["b"])["kod"]]
        else:
            orta = ([p["kod"]] if p else []) + [_olcu_kodu(o, adim)]
        parcalar = [tarif["on_ek"]] + dilim_kodlari + orta
        ad = _sigdir(parcalar, set(range(1, 1 + len(dilim_kodlari))), dolu)
        tam_ad = "_".join(parcalar)
        kimde = " ve ".join(_dilim_metni(b, d) for b, d in secim)
        if turev:
            pa, pb = _pencere_bul(adim, turev["a"]), _pencere_bul(adim, turev["b"])
            metin = "%s%s: «%s» değerinin «%s» değerine %s" % ((kimde + " satırlarda ") if kimde else "", _olcu_metni(o),
                                                             pa["metin"].lower(), pb["metin"].lower(),
                                                             "oranı (payda sıfırsa boş)" if turev["tur"] == "oran" else "farkı")
        else:
            metin = " ".join(x for x in ((p["metin"] if p else ""), (kimde + " satırlarda") if kimde else "", _olcu_metni(o)) if x)
        kaynaklar = []
        for k in ([o["kolon"]] if o.get("kolon") else []) + [x for b, d in secim for x in (b.get("kolon"), d.get("kolon"), d.get("kolon2")) if x] \
                + (zaman_kolonlari if (p or turev or islev in GUN_ISTEYEN or any(b["tur"] == "haftasonu" for b, _d in secim)) else []):
            if k not in kaynaklar:
                kaynaklar.append(k)
        cikti.append({"ad": ad, "kolon": o.get("kolon") or "", "islev": islev, "deger": None,
                      "pencere": p["bit"] if p and p["birim"] == "ay" else None,
                      "pencere_gun": p["bit"] if p and p["birim"] == "gun" and p["bas"] == 1 else None,
                      "aciklama": "%s%s; %s başına." % (metin[0].upper(), metin[1:], ", ".join(adim["anahtar"])),
                      "dilimler": secim, "p": p, "turev": turev, "kaynaklar": kaynaklar, "tam_ad": tam_ad})
    birlesimler, pencereler = _birlesimler(adim), _pencereler(adim)
    for o in adim.get("olculer") or []:
        for secim in birlesimler:
            if o["islev"] in ("pay_adet", "pay_toplam") and not secim:
                continue            # pay, bir dilimin butune oranidir
            for p in pencereler:
                if o["islev"] in PENCERE_ISTEYEN and not (p and p["birim"] == "gun"):
                    continue        # gunluk ortalama yalniz gun penceresinde
                ekle(o, secim, p)
    for t in tarif["turevler"]:
        for o in adim.get("olculer") or []:
            if o["islev"] in TUREV_TABANI:
                for secim in birlesimler:
                    ekle(o, secim, None, t)
    return cikti


def ad_denetle(adim):
    """En uzun degisken adi D.AD_EN_UZUN'u (30; Oracle) asiyorsa AdimHatasi: hangi ad, kac karakter, ne kisaltilmali."""
    en_uzun = max(ozellikler(adim), key=lambda o: len(o["tam_ad"]))
    if len(en_uzun["tam_ad"]) > D.AD_EN_UZUN:
        raise AdimHatasi("En uzun değişken adı %d karakter oluyor (%s); adlar en çok %d karakter olabilir (Oracle). Ön eki ya da "
                         "dilim kodlarını kısaltın; aynı ölçünün kolon sayısını ya da birlikte süzülen boyut sayısını azaltın."
                         % (len(en_uzun["tam_ad"]), en_uzun["tam_ad"], D.AD_EN_UZUN))


# ===========================================================================
# SQL
# ===========================================================================
def _saat_sql(kolon, vt):
    if vt == "Oracle":
        return "TO_NUMBER(TO_CHAR(%s, 'HH24'))" % kolon
    if vt in D._UST:
        return "DATEPART(HOUR, %s)" % kolon
    return "EXTRACT(HOUR FROM %s)" % kolon


def _yardimcilar(adim):
    """Ic sorguda hesaplanacak yardimci kolonlar: {"fark": bool, "gun_no": bool, "saat": kolon | None}."""
    tarif, z = adim["tarif"], adim.get("zaman")
    gunlu = bool(z) and z["bicim"] in D.GUN_BICIMLERI
    fark = gunlu and (bool(z.get("gun_pencereler")) or bool(tarif["araliklar"]) or any(o["islev"] in ("son", "ilk") for o in adim["olculer"]))
    gun_no = gunlu and (any(b["tur"] == "haftasonu" for b in tarif["boyutlar"]) or any(o["islev"] == "gun" for o in adim["olculer"]))
    saat = next((b["kolon"] for b in tarif["boyutlar"] if b["tur"] == "saat"), None)
    return {"fark": bool(fark), "gun_no": bool(gun_no), "saat": saat}


def _kaynak_sql(adim, kaynak_sql, vt):
    y, z, ek = _yardimcilar(adim), adim.get("zaman"), []
    if y["fark"]:
        ek.append("%s AS %s" % (D._gun_fark_sql(adim, vt), D.GUN_FARK_KOLONU))
    if y["gun_no"]:
        ek.append("%s AS %s" % (D._gun_sql("K.%s" % D._guvenli(z["kolon"]), z["bicim"], vt), GUN_NO_KOLONU))
    saatler = []
    for b in adim["tarif"]["boyutlar"]:
        if b["tur"] == "saat" and b["kolon"] not in saatler:
            saatler.append(b["kolon"])
    for i, k in enumerate(saatler):
        ek.append("%s AS %s" % (_saat_sql("K.%s" % D._guvenli(k), vt), _saat_adi(adim, k)))
    return "(SELECT K.*, %s FROM %s K)" % (", ".join(ek), kaynak_sql) if ek else kaynak_sql


def _saat_adi(adim, kolon):
    saatler = []
    for b in adim["tarif"]["boyutlar"]:
        if b["tur"] == "saat" and b["kolon"] not in saatler:
            saatler.append(b["kolon"])
    i = saatler.index(kolon)
    return SAAT_KOLONU if i == 0 else "%s%d" % (SAAT_KOLONU, i + 1)


def _dilim_sql(adim, boyut, dilim, vt):
    g = D._guvenli
    if boyut["tur"] == "esit":
        return "K.%s = K.%s" % (g(dilim["kolon"]), g(dilim["kolon2"]))
    if boyut["tur"] == "deger":
        d = [D._sql_deger(v, boyut["tip"], vt) for v in dilim["degerler"]]
        return ("K.%s = %s" % (g(boyut["kolon"]), d[0])) if len(d) == 1 else "K.%s IN (%s)" % (g(boyut["kolon"]), ", ".join(d))
    if boyut["tur"] == "icerir":
        p = ["UPPER(K.%s) LIKE '%%%s%%'" % (g(boyut["kolon"]), s) for s in dilim["sozcukler"]]
        return p[0] if len(p) == 1 else "(%s)" % " OR ".join(p)
    if boyut["tur"] == "saat":
        return "K.%s BETWEEN %d AND %d" % (_saat_adi(adim, boyut["kolon"]), dilim["bas"], dilim["bit"] - 1)
    # haftasonu: gun sira numarasinin 7'ye bolumunden kalan 5 (cumartesi) ya da 6 (pazar); MOD yerine FLOOR (her veritabaninda ayni)
    return "(K.%s - 7 * FLOOR(K.%s / 7)) IN (5, 6)" % (GUN_NO_KOLONU, GUN_NO_KOLONU)


def _pencere_sql(adim, p, vt):
    if p["birim"] == "ay":
        return "%s BETWEEN 1 AND %d" % (D._ay_fark_sql(adim, vt), p["bit"])
    return "K.%s BETWEEN %d AND %d" % (D.GUN_FARK_KOLONU, p["bas"], p["bit"])


def _toplama_sql(islev, kolon, kosul, vt=None):
    """Temel toplamanin SQL ifadesi (kosul: satir kosulu ya da "")."""
    c = ("K.%s" % D._guvenli(kolon)) if kolon else ""
    ici = lambda deger: ("CASE WHEN %s THEN %s END" % (kosul, deger)) if kosul else deger
    if islev == "adet":
        return ("SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % kosul) if kosul else "COUNT(*)"
    if islev == "dolu":
        return ("SUM(CASE WHEN %s AND %s IS NOT NULL THEN 1 ELSE 0 END)" % (kosul, c)) if kosul else "COUNT(%s)" % c
    if islev == "toplam":
        return "COALESCE(SUM(%s), 0)" % ici(c)
    if islev == "ortalama":
        return "AVG(%s)" % ici(_ondalik(c, vt))
    if islev == "tekil":
        return "COUNT(DISTINCT %s)" % ici(c)
    if islev == "gun":
        return "COUNT(DISTINCT %s)" % ici("K.%s" % GUN_NO_KOLONU)
    if islev in ("son", "ilk"):
        return "%s(%s)" % ("MIN" if islev == "son" else "MAX", ici("K.%s" % D.GUN_FARK_KOLONU))
    return "%s(%s)" % ("MIN" if islev == "enk" else "MAX", ici(c))


def _ondalik(ifade_, vt):
    """Bolmenin payini ondalikli sayiya cevirir (tam sayi bolmesi olmasin). Spark'ta «* 1.0» sonucu DECIMAL yapar
    (kolon tipi ve duyarlik degisir); orada DOUBLE'a cevrilir. Diger lehcelerde «* 1.0»."""
    return ("CAST(%s AS DOUBLE)" % ifade_) if vt == "Spark" else "%s * 1.0" % ifade_


def _kosul_sql(adim, secim, p, vt):
    parca = [_dilim_sql(adim, b, d, vt) for b, d in secim] + ([_pencere_sql(adim, p, vt)] if p else [])
    return " AND ".join(parca)


def ifade(adim, o, vt):
    """Degiskenin SQL ifadesi (AS'siz)."""
    islev, kolon = o["islev"], o["kolon"]
    if o.get("turev"):
        a = _toplama_sql(TUREV_TABANI[islev], kolon, _kosul_sql(adim, o["dilimler"], _pencere_bul(adim, o["turev"]["a"]), vt))
        b = _toplama_sql(TUREV_TABANI[islev], kolon, _kosul_sql(adim, o["dilimler"], _pencere_bul(adim, o["turev"]["b"]), vt))
        return ("%s / NULLIF(%s, 0)" % (_ondalik(a, vt), b)) if o["turev"]["tur"] == "oran" else "%s - %s" % (a, b)
    kosul = _kosul_sql(adim, o["dilimler"], o["p"], vt)
    if islev in ("gunluk_adet", "gunluk_toplam"):
        return "%s / %d" % (_ondalik(_toplama_sql("adet" if islev == "gunluk_adet" else "toplam", kolon, kosul), vt), o["p"]["bit"] - o["p"]["bas"] + 1)
    if islev in ("pay_adet", "pay_toplam"):
        taban = "adet" if islev == "pay_adet" else "toplam"
        return "%s / NULLIF(%s, 0)" % (_ondalik(_toplama_sql(taban, kolon, kosul), vt), _toplama_sql(taban, kolon, _kosul_sql(adim, [], o["p"], vt)))
    return _toplama_sql(islev, kolon, kosul, vt)


def sql(adim, kaynak_sql, vt, girinti=0):
    bos = "  " * girinti
    secim = ["%s  K.%s" % (bos, D._guvenli(k)) for k in adim["anahtar"]]
    for o in ozellikler(adim):
        secim.append("%s  %s AS %s" % (bos, ifade(adim, o, vt), D._guvenli(o["ad"])))
    return "%sSELECT\n%s\n%sFROM %s K\n%sGROUP BY %s" % (bos, ",\n".join(secim), bos, _kaynak_sql(adim, kaynak_sql, vt), bos,
                                                        ", ".join("K.%s" % D._guvenli(k) for k in adim["anahtar"]))


def en_genis_gun(adim):
    """Gun pencerelerinin en genisi (bas, bit) ya da None: denetimde «pencere icinde kalan satir» bununla sayilir."""
    gunler = [p for p in _pencereler(adim) if p and p["birim"] == "gun"]
    return (min(p["bas"] for p in gunler), max(p["bit"] for p in gunler)) if gunler else None


# ===========================================================================
# PANDAS (SQL ile AYNI sonuc)
# ===========================================================================
def pandas(df, adim):
    import numpy as np
    import pandas as pd
    z, y = adim.get("zaman"), _yardimcilar(adim)
    fark_gun = D._gun_fark_pandas(df, z) if y["fark"] else None
    gun_no = D._gun_pandas(df[z["kolon"]], z["bicim"]) if y["gun_no"] else None
    fark_ay = None
    if z and z.get("pencereler"):
        olay = D._ay_pandas(df[z["kolon"]], z["bicim"])
        if z["referans"]["tur"] == "kolon":
            ref = D._ay_pandas(df[z["referans"]["kolon"]], z["referans"]["bicim"])
        else:
            d0 = D._tarih(z["referans"]["tarih"])
            ref = d0.year * 12 + d0.month
        fark_ay = ref - olay
    saatler, maskeler = {}, {}

    def dilim_maskesi(boyut, dilim):
        anahtar = dilim["kod"]
        if anahtar in maskeler:
            return maskeler[anahtar]
        if boyut["tur"] == "esit":
            a, b = df[dilim["kolon"]], df[dilim["kolon2"]]
            if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
                m = (a == b) & a.notna() & b.notna()
            else:
                m = (a.astype(str) == b.astype(str)) & a.notna() & b.notna()
        elif boyut["tur"] == "deger":
            c = df[boyut["kolon"]]
            if boyut["tip"] == "sayı":
                c = pd.to_numeric(c, errors="coerce")
                m = c.isin([D._py_deger(v, "sayı") for v in dilim["degerler"]]) & c.notna()
            else:
                m = c.where(c.isna(), c.astype(str)).isin([str(v) for v in dilim["degerler"]])
        elif boyut["tur"] == "icerir":
            c = df[boyut["kolon"]]
            ust = c.where(c.isna(), c.astype(str)).str.upper()
            m = pd.Series(False, index=df.index)
            for s in dilim["sozcukler"]:
                m |= ust.str.contains(s, regex=False, na=False)
        elif boyut["tur"] == "saat":
            if boyut["kolon"] not in saatler:
                saatler[boyut["kolon"]] = pd.to_datetime(df[boyut["kolon"]], errors="coerce").dt.hour
            h = saatler[boyut["kolon"]]
            m = (h >= dilim["bas"]) & (h <= dilim["bit"] - 1)
        else:
            m = (gun_no - 7 * np.floor(gun_no / 7)).isin([5, 6])
        maskeler[anahtar] = m.fillna(False).astype(bool)
        return maskeler[anahtar]

    def pencere_maskesi(p):
        f = fark_ay if p["birim"] == "ay" else fark_gun
        return ((f >= p["bas"]) & (f <= p["bit"])).fillna(False)

    def kosul(secim, p):
        m = pd.Series(True, index=df.index)
        for b, d in secim:
            m &= dilim_maskesi(b, d)
        if p:
            m &= pencere_maskesi(p)
        return m
    gecici = df[adim["anahtar"]].copy()
    islevler, sayisal, tabanlar = {}, {}, {}

    def taban(islev, kolon, m):
        """Temel toplamayi gecici tabloya ekler; kolonun adini doner (ayni toplama iki kez eklenmez)."""
        imza = (islev, kolon, id(m))
        if imza in tabanlar:
            return tabanlar[imza]
        ad = "T%d__" % len(tabanlar)
        tabanlar[imza] = ad
        if islev == "adet":
            gecici[ad], islevler[ad] = m.astype("int64"), "sum"
            return ad
        if islev == "gun":
            gecici[ad], islevler[ad] = gun_no.where(m), "nunique"
            return ad
        if islev in ("son", "ilk"):
            gecici[ad], islevler[ad] = fark_gun.where(m), ("min" if islev == "son" else "max")
            return ad
        c = df[kolon]
        if islev in ("toplam", "ortalama"):
            if kolon not in sayisal:
                sayisal[kolon] = pd.to_numeric(c, errors="coerce")
            c = sayisal[kolon]
        if islev == "dolu":
            gecici[ad], islevler[ad] = (m & c.notna()).astype("int64"), "sum"
        else:
            gecici[ad] = c.where(m)
            islevler[ad] = {"toplam": "sum", "ortalama": "mean", "enk": "min", "enb": "max", "tekil": "nunique"}[islev]
        return ad
    kosullar, plan = {}, []

    def k_(secim, p):
        imza = (tuple(d["kod"] for _b, d in secim), p["kod"] if p else "")
        if imza not in kosullar:
            kosullar[imza] = kosul(secim, p)
        return kosullar[imza]
    for o in ozellikler(adim):
        islev, kolon = o["islev"], o["kolon"]
        if o.get("turev"):
            t = TUREV_TABANI[islev]
            plan.append((o["ad"], o["turev"]["tur"], taban(t, kolon, k_(o["dilimler"], _pencere_bul(adim, o["turev"]["a"]))),
                         taban(t, kolon, k_(o["dilimler"], _pencere_bul(adim, o["turev"]["b"]))), None))
        elif islev in ("gunluk_adet", "gunluk_toplam"):
            plan.append((o["ad"], "bol", taban("adet" if islev == "gunluk_adet" else "toplam", kolon, k_(o["dilimler"], o["p"])), None,
                         o["p"]["bit"] - o["p"]["bas"] + 1))
        elif islev in ("pay_adet", "pay_toplam"):
            t = "adet" if islev == "pay_adet" else "toplam"
            plan.append((o["ad"], "oran", taban(t, kolon, k_(o["dilimler"], o["p"])), taban(t, kolon, k_([], o["p"])), None))
        else:
            plan.append((o["ad"], "ayni", taban(islev, kolon, k_(o["dilimler"], o["p"])), None, None))
    ham = gecici.groupby(adim["anahtar"], dropna=False, sort=False).agg(islevler).reset_index()
    cikti = ham[adim["anahtar"]].copy()
    yeni = {}
    for ad, tur, a, b, n in plan:
        if tur == "ayni":
            yeni[ad] = ham[a]
        elif tur == "bol":
            yeni[ad] = ham[a] * 1.0 / n
        elif tur == "oran":
            payda = ham[b].astype("float64")
            yeni[ad] = (ham[a].astype("float64") / payda.where(payda != 0)).astype("float64")
        else:
            yeni[ad] = ham[a] - ham[b]
    return pd.concat([cikti, pd.DataFrame(yeni, index=ham.index)], axis=1)
