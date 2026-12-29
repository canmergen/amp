# -*- coding: utf-8 -*-
"""fe_agent/baz_plan.py - «Kaynak Tablolar» sayfasi, BIRLESTIRME: KAYNAK TABLOLARDAN BAZ TABLO PLANI.

NE
  Sayfaya eklenen BUTUN kaynak tablolardan tek bir baz tabloya giden yolu BASTAN SONA planlar: baz tablonun satiri
  KIMLIK x DONEM'dir (her kimlik, her donem icin bir satir). Plan once KODLA kurulur (her veride calisan taban); dil
  modeli plani okur, SECIMLERI degistirir (hangi tablo ne tutuyor, hangi kolon olculur, hangi degerler ayri sayilir,
  hangi pencereler, sira kolonu, baska tablodan zenginlestirme) ve gerekcesini yazar. Dil modelinin her secimi KODLA
  dogrulanir; gecmeyen secim atilir, yerinde kodun secimi kalir (plan HER ZAMAN eksiksiz ve gecerlidir).

  Plan, sayfadaki adimlara DERLENIR (adim_birlestirme: duzeltme, birlestirme, ozetleme). Adimlar oneri olarak gorunur
  (baz_oneri ile ayni kayit: taslakta "baz_oneri"."oneri"); kullanici tek tusla hepsini ekler, adimlar denetlenir, baz
  tablo ve sozlugu olusturulur (baz_tarif).

TABLO SINIFLARI (kolon ozetinden KODLA; dil modeli degistirebilir)
  gozlem   : hedef kolonu tasiyan tablo. Baz tablonun satirlarini (kimlik x donem) bu tablo belirler.
  olay     : kimlik basina cok satir + GUN iceren tarih (islem, hareket). Saat / gun / ay pencereleriyle ozetlenir.
  donemlik : kimlik basina cok satir + YYYYAA donemi (aylik bakiye gibi). Ay pencereleriyle ozetlenir.
  varlik   : kimlik basina cok satir + gun iceren tarih + BASKA BIR TABLONUN baglandigi tekil anahtar (musterinin hesaplari,
             kartlari: her satir bir alt kimlik). Tarih «baslangic tarihi» sayilir: donemin bitimine KADAR var olan satirlar
             sayilir (o donemde henuz acilmamis hesap sayilmaz); pencere «butun gecmis»tir.
  coklu    : kimlik basina cok satir, tarih yok (musterinin urunleri gibi). Penceresiz ozetlenir.
  kimlik   : kimlik basina tek satir (musteri bilgisi). Kolonlari aynen tasinir; tarih kolonlarindan «kac gun once».
  kod      : ana kimligi tasimayan ama baska bir tabloyla ortak TEKIL anahtari olan tablo (kod / tanim tablosu, kopru).
             Olay tablosunu ZENGINLESTIRIR: kolonlari, ozetlemede suzgec boyutu olur (tablolarin birlesmesinden dogan bilgi).
  bagsiz   : hicbir tabloya baglanamayan tablo. Plana girmez; nedeni yazilir.

URETILEN DEGISKENLER (olay tablosu basina uc ozetleme adimi; ad on eki ayni)
  GENEL   : islem yapilan gun / ay sayisi, en yeni / en eski islem, sayi kolonlarinin ortalamasi, en kucugu, en buyugu,
            standart sapmasi, en yeni islemdeki deger, farkli alt kimlik sayisi, islemler arasi sure. Suzgecsiz.
  KIRILIM : satir sayisi ve toplamlar; kategorik kolonlarin degerleri, gunun saati, hafta sonu, zenginlestirilen
            kolonlar ve «bir onceki islemden hemen sonra» suzgecleriyle (her boyut tek basina).
  SIRALI  : «once X sonra Y»: bir onceki islemin turu x bu islemin turu.
  ORAN / FARK / DEGISIM URETILMEZ: model akisi baz tablodan kendisi uretir.
"""
import copy
import datetime
import re
import time

from fe_agent import adim_birlestirme as B
from fe_agent import metin_tema
from fe_agent import adim_donusum as D
from fe_agent import baz_oneri as BO
from fe_agent import kaynak_sayfa as ks
from fe_agent import sunucu_tablo
from fe_agent.akis_durum import AdimHatasi

SAAT_SECENEK = (1, 3, 6, 12, 24, 48, 72)
GUN_SECENEK = (1, 2, 3, 7, 14, 28, 30, 60, 90, 180, 365)
AY_SECENEK = (1, 2, 3, 6, 9, 12, 18, 24)
# GENISLIK: planin ne kadar cok degisken urettigi. Kod, degisken sayisi siniri asmayan EN GENIS duzeyi secer.
GENISLIK = {
    "dar": {"saat": (1, 24), "gun": (1, 7), "ay": (1, 3, 12), "gunluk": (1, 7, 30), "dilim_kolon": 2, "dilim_deger": 3, "olcu_kolon": 1, "gecmis": False},
    "orta": {"saat": (1, 6, 24), "gun": (1, 3, 7), "ay": (1, 3, 6, 12), "gunluk": (1, 3, 7, 30, 90), "dilim_kolon": 3, "dilim_deger": 4, "olcu_kolon": 2, "gecmis": True},
    "genis": {"saat": (1, 3, 6, 12, 24), "gun": (1, 3, 7, 14), "ay": (1, 3, 6, 12), "gunluk": (1, 3, 7, 14, 30, 90), "dilim_kolon": 4, "dilim_deger": 6, "olcu_kolon": 3, "gecmis": True}}
GENISLIK_SIRASI = ("genis", "orta", "dar")
DEGISKEN_EN_COK = 3000              # planin toplam degiskeni bunu asarsa daha dar duzey secilir
DEGISKEN_EN_COK_ORACLE = 950        # Oracle tablosunda en cok 1000 kolon olur
SINIFLAR = {"gozlem": "Gözlem (hedef)", "olay": "Olay", "donemlik": "Dönemlik", "varlik": "Varlık (alt kimlik)", "coklu": "Çoklu kayıt", "kimlik": "Kimlik", "kod": "Kod / tanım",
            "bagsiz": "Bağsız", "bos": "Boş"}
OZETLENEN = ("olay", "donemlik", "varlik", "coklu")
DILIM_TEKIL_EN_COK = 12             # bundan fazla farkli degeri olan kolon suzgec boyutu olmaz
SIRA_TEKIL_EN_COK = 6               # «once X sonra Y» icin tur kolonunun en cok farkli degeri
TASINAN_EN_COK = 40                 # kimlik tablosundan tasinan en cok kolon
TARIH_EN_COK = 3                    # kimlik tablosunda «kac gun once» uretilen en cok tarih kolonu
HIZLI_DK = 60                       # «bir onceki islemden hemen sonra»: dakika
DONEM_ADI = "DONEM"
# SORGUYA YAZILAMAYAN KOLON ADLARI plana girmez (not dusulur): harf / rakam / alt cizgi disinda karakter tasiyan adlar ve her
# veritabaninda ayrilmis olan sozcukler (adimlar kolon adini tirnaksiz yazar).
_YAZILIR_AD = re.compile(r"^[A-Za-z_][A-Za-z0-9_$#]{0,127}$")
_AYRILMIS = frozenset("""SELECT FROM WHERE GROUP ORDER BY HAVING JOIN ON AND OR NOT NULL CASE WHEN THEN ELSE END AS IN IS UNION ALL DISTINCT TABLE CREATE
INSERT UPDATE DELETE DROP LEFT RIGHT INNER OUTER FULL CROSS BETWEEN LIKE EXISTS INTO VALUES SET WITH OVER PARTITION LIMIT DESC ASC""".split())
# TABLOLAR ARASI OLAY AKISI: olay tarihi ayni bicimde olan olay tablolarinin satirlari ALT ALTA eklenir ve kimligin butun
# olaylari tek zaman sirasina dizilir. Uretilenler tek tek tablolardan CIKARILAMAYAN bilgilerdir: «once A tablosunda sonra B
# tablosunda» sayilari, kac farkli tabloda hareket oldugu, herhangi bir tabloda hareket olan gun sayisi, olaylar arasi sure.
AKIS_TABLO_EN_COK = 5
AKIS_KOLONU = "OLAYIN_TABLOSU"
_YUKLEME = re.compile(r"YUKLE|KAYIT|GUNCEL|INSERT|UPDATE|ETL|LOAD|SISTEM|CREATE|MODIF")
_TAM = re.compile(r"^\d+$")
_KIMLIK_ADI = re.compile(r"MUSTERI|MBB|KIMLIK|CUSTOMER|CIF|TCKN|VKN|_ID$|_NO$|^ID$|^NO$")
_ALT_ADI = re.compile(r"_ID$|_NO$|^ID_|NUMARA|KIMLIK|HESAP|KART|IBAN|ISYERI|SUBE|CIHAZ|KARSI|ALICI|GONDEREN")
_KARSI_ADI = re.compile(r"KARSI|ALICI|GONDEREN|IBAN|LEHDAR|MUHATAP")
_TUR_ADI = re.compile(r"TUR|TIP|TYPE|CESIT|HAREKET|ISLEM_KOD|KATEGORI")


# ===========================================================================
# GERCEKLER: tablolarin kodla olculen ozellikleri
# ===========================================================================
def _kolon_gercegi(ad, o, dag):
    from fe_agent import iskelet
    o = o or {}
    tk = o.get("takvim") or {}
    liste = dag if dag is not None else (o.get("en_sik") or [])
    try:
        liste = sorted(liste, key=lambda x: -float(x[1]))
    except Exception:           # pylint: disable=broad-except
        liste = list(liste)
    return {"ad": ad, "tur": o.get("tur") or "", "asil_tur": o.get("kaynak_tur") or o.get("tur") or "", "bicim": iskelet.bicim_bul(o),
            "saatli": bool(tk.get("saatli")) or any(re.search(r"\d{2}:\d{2}", str(o.get(x) or "")) and not re.search(r"00:00(:00)?$", str(o.get(x) or "")) for x in ("min", "max")),
            "tekil": o.get("tekil"), "yaklasik": bool(o.get("tekil_yaklasik")), "bos": float(o.get("bos") or 0.0),
            "gizli": BO._gizli(o), "kimlik_benzeri": bool(o.get("kimlik")) or o.get("metin_turu") == "kimlik",
            "tam": bool(o.get("tam")), "metin_tarih": bool(o.get("metin_tarih")), "negatif": float(o.get("negatif") or 0.0),
            "p95": o.get("p95"), "medyan": o.get("medyan"), "en_kucuk": o.get("min"), "en_buyuk": o.get("max"), "degerler": [str(x[0]) for x in liste], "ilk": str(tk.get("ilk") or (o.get("min") if o.get("tur") == "tarih" else "") or "")[:10],
            "son": str(tk.get("son") or (o.get("max") if o.get("tur") == "tarih" else "") or "")[:10], "ay": tk.get("ay")}


def _tekil_mi(t, kolon):
    """Kolon tabloda TEKIL mi (her dolu deger bir kez). Yaklasik sayimda %3 pay birakilir."""
    k = t["kolonlar"].get(kolon) or {}
    dolu = t["satir"] * (1.0 - k.get("bos", 0.0))
    if k.get("tekil") is None or dolu <= 0:
        return False
    return float(k["tekil"]) >= dolu * (0.97 if k.get("yaklasik") else 0.999)


def _ana_kimlik(tablolar):
    """Baz tablonun kimlik kolonlari: kullanicinin «Tekil Kimlik» rolu (en cok tabloda secilen); rol yoksa birden cok
    tabloda gecen kimlik benzeri kolon; tek tabloda en az farkli degerli (tekrar eden) kimlik benzeri kolon."""
    sayim = {}
    for t in tablolar.values():
        k = tuple(x.upper() for x in t["rol"].get("kimlik") or [])
        if k:
            sayim.setdefault(k, [0, t["rol"]["kimlik"]])[0] += 1
    if sayim:
        return list(sorted(sayim.values(), key=lambda x: -x[0])[0][1]), "rol"
    # ROL YOK: (1) birden cok tabloda ayni adla gecen, en az birinde TEKIL (kimlik tablosu) olan tam sayi / metin kolonu;
    # (2) tek tabloda adi kimlik gibi olan (MUSTERI, MBB, ..._NO, ..._ID), tekrar eden kolon. Bulunamazsa bos (kullanici secer).
    aday = {}
    for t in tablolar.values():
        for k, g in t["kolonlar"].items():
            if g["bicim"] or g["tur"] == "tarih" or (g["asil_tur"] == "sayısal" and not g["tam"]):
                continue
            a = aday.setdefault(k.upper(), {"ad": k, "tablo": 0, "tekil": False, "tekrar": False, "ad_puani": 0 if _KIMLIK_ADI.search(k.upper()) else 1})
            a["tablo"] += 1
            a["tekil"] = a["tekil"] or _tekil_mi(t, k)
            a["tekrar"] = a["tekrar"] or not _tekil_mi(t, k)
    cok = [a for a in aday.values() if a["tablo"] >= 2 and a["tekil"]]
    if cok:
        return [sorted(cok, key=lambda a: (-a["tablo"], a["ad_puani"]))[0]["ad"]], "tahmin"
    tek = [a for a in aday.values() if a["ad_puani"] == 0 and (a["tekrar"] or len(tablolar) > 1)]
    if tek:
        return [sorted(tek, key=lambda a: -a["tablo"])[0]["ad"]], "tahmin"
    return [], ""


def _kimlik_es(t, kimlik):
    """{ana kimlik kolonu: bu tablodaki karsiligi} | None (tablo ana kimligi tasimiyor)."""
    ust = dict((k.upper(), k) for k in t["sira"])
    es = dict((a, ust[a.upper()]) for a in kimlik if a.upper() in ust)
    return es if len(es) == len(kimlik) else None       # (adi farkli kimlik: gercekler'de, rolden ve DENETLENEREK eslenir)


def _aralik_ayrik(a, b):
    """Iki SAYI kolonunun deger araliklari hic kesismiyor mu (ozetten; olculemiyorsa False)."""
    try:
        return a.get("asil_tur") == "sayısal" and b.get("asil_tur") == "sayısal" and (float(a["en_kucuk"]) > float(b["en_buyuk"]) or float(a["en_buyuk"]) < float(b["en_kucuk"]))
    except (TypeError, ValueError, KeyError):
        return False


def _zaman_sec(t, haric):
    """Tablonun OLAY TARIHI kolonu: kullanicinin «Donem» rolu; yoksa yukleme / kayit tarihi olmayan, saat tasiyan, gun
    iceren, en cok gunu olan tarih kolonu. Doner: kolon | ""."""
    for k in t["rol"].get("donem") or []:
        if t["kolonlar"].get(k, {}).get("bicim"):
            return k
    aday = [g for k, g in t["kolonlar"].items() if g["bicim"] and k not in haric]
    if not aday:
        return ""
    sira = {"tarih": 0, "yyyymmdd": 1, "yyyymm": 2}
    return sorted(aday, key=lambda g: (1 if _YUKLEME.search(g["ad"].upper()) else 0, 0 if g["saatli"] else 1, sira[g["bicim"]], -(g.get("tekil") or 0), t["sira"].index(g["ad"])))[0]["ad"]


def _uyumlu(a, b):
    """Iki anahtar kolonu ayni turde mi (biri sayi biri metin olan anahtar eslesmez)."""
    sa, sb = a.get("asil_tur") == "sayısal", b.get("asil_tur") == "sayısal"
    return sa == sb or not a.get("asil_tur") or not b.get("asil_tur")


def gercekler(klasor, veri):
    """{"tablolar": {ad: gercek}, "kimlik": [...], "kimlik_kaynagi": "rol" | "tahmin" | "", "iliskiler": [...]}"""
    tablolar, notlar = {}, []
    for ad in ks.calisilan_tablolar(veri):
        t = (veri.get("tablo") or {}).get(ad) or {}
        ozet = t.get("ozet") or {}
        try:
            dag = ks._dagilim_oku(klasor, ad).get("kolon") or {}
        except Exception:       # pylint: disable=broad-except
            dag = {}
        rl = ks.roller(t)
        # tablonun YENI kolonlari (baska tablodan alinanlar dahil) Dataiku veri setinde plana GIRER: Birlestirme adimlari tabloyu
        # hazirlanmis haliyle okur (adim_birlestirme.tablo_hazirligi). Veritabani tablosunda yeni kolon okunamaz: plana girmez.
        turetilen = set(ks.turet_adlari(t)) if sunucu_tablo.sunucu_mu(ad) else set()
        yazilamaz = [k for k in (t.get("kolonlar") or []) if k not in turetilen and (not _YAZILIR_AD.match(str(k)) or str(k).upper() in _AYRILMIS)]
        sira = [k for k in (t.get("kolonlar") or []) if k not in turetilen and k not in yazilamaz]
        if yazilamaz:
            notlar.append("«%s» tablosunun şu kolonları plana girmedi (adı sorguya yazılamıyor: harf, rakam ve _ dışında karakter içeriyor ya da ayrılmış bir sözcük): %s. "
                          "Kullanılsın isterseniz kolonu kaynakta yeniden adlandırın." % (ks.gorunen_ad(ad).split(".")[-1], ", ".join("«%s»" % k for k in yazilamaz[:8])))
        if turetilen & set(t.get("kolonlar") or []):
            notlar.append("«%s» veritabanı tablosunun yeni (türetilen) kolonları plana girmez (%s): yeni kolon yalnız Dataiku veri setinde hesaplanır."
                          % (ks.gorunen_ad(ad).split(".")[-1], ", ".join(sorted(turetilen & set(t.get("kolonlar") or []))[:6])))
        tablolar[ad] = {"ad": ad, "gorunen": ks.gorunen_ad(ad).split(".")[-1], "satir": int(ozet.get("satir") or 0), "sira": sira, "ozet_var": "satir" in ozet, "dislanan": bool(yazilamaz),
                        "kolonlar": dict((k, _kolon_gercegi(k, (ozet.get("kolon") or {}).get(k), dag.get(k))) for k in sira),
                        "rol": dict((kod, [c for c in rl[kod]["kolonlar"] if c in sira]) for kod, _a in ks.ROLLER), "aciklama": str(t.get("tablo_aciklama") or "")[:600],
                        # serbest metin kolonlarinin KONULARI (fe_agent/metin_tema.py: kod saydi, dil modeli ayirdi, kod olctu)
                        "tema": dict((k, [x for x in (v.get("temalar") or []) if isinstance(x, dict) and x.get("ad") and x.get("sozcukler")])
                                     for k, v in metin_tema.tam_kayitlar(t).items() if k in sira)}        # (yalniz tablonun tamamindan sayilan konular)
    kimlik, kaynak = _ana_kimlik(tablolar)
    for t in tablolar.values():
        t["kimlik_es"] = _kimlik_es(t, kimlik) if kimlik else None
        t["kopru"] = None
    # ADI FARKLI KIMLIK: kullanicinin «Tekil Kimlik» rolu, DENETLENEREK ana kimlikle eslenir. Rol kolonu, ana kimligi tasiyan bir
    # tabloda AYRI bir kolon olarak geciyorsa o tablonun yabanci anahtaridir (uye isyeri, sube ...): ana kimlik DEGILDIR.
    tasiyan = [t for t in tablolar.values() if t["kimlik_es"]]
    for t in tablolar.values():
        rol = t["rol"].get("kimlik") or []
        if t["kimlik_es"] or not kimlik or len(rol) != len(kimlik):
            continue
        uygun = bool(tasiyan)
        for a, y in zip(kimlik, rol):
            yg = t["kolonlar"][y]
            if any(y.upper() in set(c.upper() for c in o["sira"]) for o in tasiyan):
                uygun = False
            for o in tasiyan[:1]:
                ag = o["kolonlar"][o["kimlik_es"][a]]
                if not _uyumlu(ag, yg) or _aralik_ayrik(ag, yg):
                    uygun = False
        if uygun:
            t["kimlik_es"] = dict(zip(kimlik, rol))
            notlar.append("«%s» tablosunda kimlik adı farklı: %s (Tekil Kimlik rolünden)." % (t["gorunen"], ", ".join("%s = %s" % (y, a) for a, y in zip(kimlik, rol))))
        else:
            notlar.append("«%s» tablosunun Tekil Kimlik rolündeki %s, baz tablonun kimliği (%s) sayılmadı: başka bir tablonun anahtarı ya da türü / değer aralığı uyuşmuyor."
                          % (t["gorunen"], ", ".join(rol), ", ".join(kimlik)))
    # KOPRU: ana kimligi tasimayan tablo, ana kimligi tasiyan bir tabloyla TEKIL ortak anahtar uzerinden kimlige baglanir
    iliskiler = []
    for x in tablolar.values():
        for l in tablolar.values():
            if l is x:
                continue
            ust = dict((k.upper(), k) for k in l["sira"])
            for xc in x["sira"]:
                lc = ust.get(xc.upper())
                if not lc or not _tekil_mi(l, lc) or not _uyumlu(x["kolonlar"][xc], l["kolonlar"][lc]):
                    continue
                lg, xg = l["kolonlar"][lc], x["kolonlar"][xc]
                if lg["bicim"] or (lg["asil_tur"] == "sayısal" and not lg["tam"]) or l["satir"] < 2:
                    continue                    # (tarih ya da ondalikli sayi kolonu anahtar sayilmaz: rastlanti tekillik)
                if _tekil_mi(x, xc):
                    continue                    # (iki tabloda da tekil: satir numarasi gibi; cok satir -> tek satir baglantisi degil)
                if _aralik_ayrik(xg, lg):
                    continue                    # (sayi anahtarlarin deger araliklari hic kesismiyor: baglanti yok)
                if x["kimlik_es"] and xc in x["kimlik_es"].values():
                    continue                    # (ana kimlik uzerinden baglanti: zenginlestirme degil, dogrudan birlestirme)
                iliskiler.append({"tablo": x["ad"], "kod_tablo": l["ad"], "anahtar": [[xc, lc]]})
                if not x["kimlik_es"] and l["kimlik_es"] and not x["kopru"]:
                    x["kopru"] = {"tablo": l["ad"], "anahtar": [[xc, lc]]}
    for t in tablolar.values():
        bagli = bool(t["kimlik_es"]) or bool(t["kopru"])
        anahtar = list((t["kimlik_es"] or {}).values()) + ([t["kopru"]["anahtar"][0][0]] if t["kopru"] else [])
        t["zaman"] = _zaman_sec(t, anahtar) if bagli else ""
        t["zaman_belirsiz"] = []
        gozlem = bool(t["rol"].get("hedef")) and bool(t["kimlik_es"])
        if gozlem and not any(t["kolonlar"].get(k, {}).get("bicim") for k in t["rol"].get("donem") or []):
            # GOZLEM TABLOSUNUN REFERANS TARIHI tahmin edilmez (yanlis kolon = hedef sizintisi): tek tarih kolonu varsa o (not dusulur);
            # birden cok varsa kullanici «Donem» rolunu secer
            aday = [k for k in t["sira"] if t["kolonlar"][k]["bicim"] and k not in anahtar and k not in (t["rol"].get("hedef") or [])]
            t["zaman"] = aday[0] if len(aday) == 1 else ""
            t["zaman_belirsiz"] = aday if len(aday) > 1 else []
            if len(aday) == 1:
                notlar.append("«%s» tablosunda gözlem tarihi olarak %s kullanıldı (Dönem rolü seçilmemiş; tablodaki tek tarih kolonu)." % (t["gorunen"], aday[0]))
        z = t["kolonlar"].get(t["zaman"]) or {}
        tekil = bool(t["kimlik_es"]) and len(t["kimlik_es"]) == 1 and _tekil_mi(t, list(t["kimlik_es"].values())[0])
        if t["ozet_var"] and not t["satir"]:
            t["sinif"] = "bos"
        elif gozlem:
            t["sinif"] = "gozlem"
        elif not bagli:
            t["sinif"] = "kod" if any(i["kod_tablo"] == t["ad"] for i in iliskiler) else "bagsiz"
        elif tekil:
            t["sinif"] = "kimlik"
        elif t["zaman"] and z.get("bicim") in D.GUN_BICIMLERI and any(i["kod_tablo"] == t["ad"] for i in iliskiler):
            t["sinif"] = "varlik"               # (baska tablo bu tablonun tekil anahtarina baglaniyor: satirlar alt kimliktir)
        elif t["zaman"]:
            t["sinif"] = "olay" if z.get("bicim") in D.GUN_BICIMLERI else "donemlik"
        else:
            t["sinif"] = "coklu"
    if len(kimlik) > 1:
        for t in tablolar.values():
            if t["sinif"] in ("olay", "donemlik", "varlik", "coklu") and t["kimlik_es"]:
                notlar.append("Kimlik birden çok kolon olduğundan «%s» tablosunun kimlik başına tek satır olup olmadığı kolon özetinden ölçülemedi; «%s» sayıldı. "
                              "Kimlik tablosuysa dil modeline yazın." % (t["gorunen"], SINIFLAR[t["sinif"]].lower()))
    return {"tablolar": tablolar, "kimlik": kimlik, "kimlik_kaynagi": kaynak, "iliskiler": iliskiler, "notlar": notlar}


# ===========================================================================
# KODUN PLANI
# ===========================================================================
def _kod(ham, dolu, en_uzun=3):
    """Tablo / kolon adindan kisa, tekil kod (harfle baslar): once sesli harfler duser."""
    s = re.sub(r"[^A-Z0-9]", "", str(ham or "").translate(D._TR).upper())
    s = re.sub(r"^[0-9]+", "", s) or "T"
    kisa = (s[0] + re.sub(r"[AEIOU]", "", s[1:]))[:en_uzun] if len(s) > en_uzun else s
    if len(kisa) < 2:
        kisa = (s + "X")[:2]
    aday, n = kisa, 2
    while aday in dolu:
        aday, n = kisa[:en_uzun - len(str(n))] + str(n), n + 1
    dolu.add(aday)
    return aday


def _olcu_adaylari(t, haric):
    """Olculecek SAYI kolonlari (kimlik benzeri, tarih bicimli ve anahtar olmayan), farkli degeri cok olan once."""
    aday = [g for k, g in t["kolonlar"].items() if g["tur"] == "sayısal" and not g["kimlik_benzeri"] and not g["bicim"] and k not in haric]
    return [g["ad"] for g in sorted(aday, key=lambda g: (-(g.get("tekil") or 0), t["sira"].index(g["ad"])))]


def _gecerli_degerler(g, n):
    tip = "sayı" if g["asil_tur"] == "sayısal" else "metin"
    cikti = []
    for v in g["degerler"]:
        try:
            d = D._deger_dogrula(v, tip)
        except AdimHatasi:
            continue
        if d not in cikti:
            cikti.append(d)
        if len(cikti) >= n:
            break
    return tip, cikti


def _dilim_adaylari(t, haric):
    """Suzgec boyutu olabilecek KATEGORIK kolonlar (kisisel veri degil, az degerli), az degerli olan once."""
    aday = []
    for k, g in t["kolonlar"].items():
        n = g.get("tekil") if g.get("tekil") is not None else len(g["degerler"])
        if g["tur"] == "kategorik" and not g["gizli"] and not g["bicim"] and k not in haric and 2 <= (n or 0) <= DILIM_TEKIL_EN_COK and g["degerler"]:
            aday.append((n, t["sira"].index(k), k))
    return [k for _n, _i, k in sorted(aday)]


def _pencereler(t, zaman, olcek, duzey):
    """Verinin TAKVIMINE sigan pencereler: {"saat": [...], "gun": [...], "ay": [...]}."""
    g = t["kolonlar"][zaman]
    gun_sayisi = ay_sayisi = None
    try:
        ilk, son = [datetime.date(*[int(x) for x in g[k].split("-")]) for k in ("ilk", "son")]
        gun_sayisi = (son - ilk).days + 1
        ay_sayisi = (son.year - ilk.year) * 12 + son.month - ilk.month + 1
    except Exception:           # pylint: disable=broad-except
        pass
    sig = lambda liste, sinir: [p for p in liste if sinir is None or p <= max(1, sinir)]      # noqa: E731
    if g["bicim"] == "yyyymm":
        return {"saat": [], "gun": [], "ay": sig(olcek["ay"], ay_sayisi)}       # (gunluk donemde de: ay farki referans gununun ayina gore, o ay HARIC)
    return {"saat": list(olcek["saat"]) if g["saatli"] and g["bicim"] == "tarih" else [],
            "gun": sig(olcek["gunluk"] if duzey != "ay" else olcek["gun"], gun_sayisi),
            "ay": sig(olcek["ay"], ay_sayisi) if duzey == "ay" else []}


def _sayi_dilimleri(t, kolon):
    """Olcu kolonunun SAYI DILIMLERI (sinirlar kolon ozetinden): eksi / arti (kolonda ikisi de varsa) ve yuzde 95'lik degerden buyukler."""
    import math
    og, cikti = t["kolonlar"][kolon], []
    if 0.0 < og["negatif"] < 1.0:
        cikti += [{"ust": "0", "kod": "EKSI", "etiket": "%s eksi olan" % kolon}, {"alt": "0", "kod": "ARTI", "etiket": "%s sıfır ya da artı olan" % kolon}]
    try:
        p95, medyan = float(og["p95"]), float(og["medyan"])
        if math.isfinite(p95) and math.isfinite(medyan) and p95 > medyan and p95 > 0:
            sinir = D._deger_dogrula(repr(round(p95, 2)) if p95 != int(p95) else str(int(p95)), "sayı")
            cikti.append({"alt": sinir, "kod": "BUYUK", "etiket": "%s en az %s olan (tablonun yüzde 95'lik değeri)" % (kolon, sinir)})
    except (TypeError, ValueError, OverflowError, AdimHatasi):
        pass
    return cikti


def _tablo_plani(g, t, olcek, duzey, kodlar):
    """Bir tablonun plandaki kaydi (kodun secimleri)."""
    sinif = t["sinif"]
    kayit = {"tablo": t["ad"], "sinif": sinif, "on_ek": _kod(t["gorunen"], kodlar)}
    if sinif in ("bagsiz", "kod", "gozlem", "bos"):
        return kayit
    anahtar = list((t["kimlik_es"] or {}).values())
    kopru = t["kopru"]
    haric = set(anahtar) | set([kopru["anahtar"][0][0]] if kopru else [])
    if sinif == "kimlik":
        tasinan = [k for k in t["sira"] if k not in haric and not t["kolonlar"][k]["gizli"] and not t["kolonlar"][k]["kimlik_benzeri"]]
        kayit.update({"kolonlar": tasinan[:TASINAN_EN_COK], "tarihler": [k for k in tasinan if t["kolonlar"][k]["bicim"] in D.GUN_BICIMLERI][:TARIH_EN_COK]})
        return kayit
    zaman = t["zaman"] if sinif != "coklu" else ""
    haric.add(zaman)
    # ZENGINLESTIRME: bu tablonun bir kolonu baska bir tablonun TEKIL anahtariysa o tablonun kategorik kolonlari suzgec boyutu olur
    zengin = []
    for i in g["iliskiler"]:
        if i["tablo"] != t["ad"] or (kopru and i["kod_tablo"] == kopru["tablo"]):
            continue
        l = g["tablolar"][i["kod_tablo"]]
        if l["sinif"] == "gozlem":
            continue
        al = [k for k in _dilim_adaylari(l, set([i["anahtar"][0][1]])) if k.upper() not in set(x.upper() for x in t["sira"])][:2]
        if al and not any(z["tablo"] == l["ad"] for z in zengin):
            zengin.append({"tablo": l["ad"], "anahtar": [list(i["anahtar"][0])], "kolonlar": al})
            haric.add(i["anahtar"][0][0])
    # KONULAR: serbest metin kolonunun konulari hazirsa (kaynak tablonun sayfasinda cikarilir) her konu bir dilim olur
    konular = [{"kolon": k, "temalar": [dict({"ad": x["ad"], "sozcukler": list(x["sozcukler"])[:12]}, **({"haric": list(x["haric"])} if x.get("haric") else {})) for x in tm[:6]]} for k, tm in (t.get("tema") or {}).items() if tm and k not in haric][:1]
    haric.update(x["kolon"] for x in konular)           # (konulari olan metin kolonu ayrica «deger» dilimi olmaz)
    olculer = _olcu_adaylari(t, haric)[:olcek["olcu_kolon"]]
    dilimler = []
    for k in _dilim_adaylari(t, haric)[:olcek["dilim_kolon"]]:
        tip, degerler = _gecerli_degerler(t["kolonlar"][k], olcek["dilim_deger"])
        if degerler:
            dilimler.append({"kolon": k, "tip": tip, "degerler": degerler})
    for z in zengin:
        for k in z["kolonlar"]:
            tip, degerler = _gecerli_degerler(g["tablolar"][z["tablo"]]["kolonlar"][k], olcek["dilim_deger"])
            if degerler:
                dilimler.append({"kolon": k, "tip": tip, "degerler": degerler, "tablo": z["tablo"]})
    # ALT KIMLIK: anahtar olmayan, tekrar eden kimlik benzeri kolon (hesap, kart, uye isyeri): farkli deger sayisi
    esit_sira = [k for k in t["sira"] if k not in haric and _tekil_mi(t, k)][:1]        # satir basina tekil kolon (islem no): esit zamanda sira
    def alt_mi(k):
        g_ = t["kolonlar"][k]
        return not g_["bicim"] and g_["tur"] != "tarih" and not _tekil_mi(t, k) and (g_.get("tekil") or 0) > DILIM_TEKIL_EN_COK \
            and (g_["asil_tur"] != "sayısal" or g_["tam"]) and bool(_ALT_ADI.search(k.upper()))
    alt = ([kopru["anahtar"][0][0]] if kopru else []) + [z["anahtar"][0][0] for z in zengin] + [k for k in t["sira"] if k not in haric and alt_mi(k)]
    alt = [k for i, k in enumerate(alt) if k not in alt[:i] and k not in anahtar][:3]
    # SAYI DILIMLERI (ilk olcu kolonunda; sinirlar kolon OZETINDEN, kod olctu): eksi / arti (kolonda ikisi de varsa: giden / gelen
    # ayrimi) ve tablonun yuzde 95'lik degerinden buyuk olanlar (buyuk islem)
    sayi_dilim = _sayi_dilimleri(t, olculer[0]) if olculer else []
    # KARSI TARAF: adi karsi taraf gibi olan alt kimlik (alici, gonderen, karsi, IBAN): en yogun / tekrar eden karsi taraf olculeri
    karsi = next((k for k in alt if _KARSI_ADI.search(k.upper())), "")
    kayit.update({"kimlik": dict(t["kimlik_es"] or {}), "kopru": copy.deepcopy(kopru), "zaman": zaman, "olcu_kolonlari": olculer, "dilimler": dilimler,
                  "alt_kimlikler": alt, "zengin": zengin, "sira": None, "saat": [], "gun": [], "ay": [], "sayi_dilim": sayi_dilim, "konular": konular, "karsi": karsi})
    if zaman:
        kayit.update(_pencereler(t, zaman, olcek, duzey))
        z = t["kolonlar"][zaman]
        # SIRA («once X sonra Y»): gun iceren tarih + (saat tasiyor ya da esit zamanda sirayi veren tekil kolon var) + az degerli tur kolonu
        kayit["gecmis"] = sinif == "varlik" or (sinif == "olay" and olcek.get("gecmis", False))      # «butun gecmis» penceresi
        if sinif == "varlik":
            kayit.update({"saat": [], "gun": [], "ay": []})
        elif z["bicim"] in D.GUN_BICIMLERI and (z["saatli"] or esit_sira):
            adaylar = [d for d in dilimler if not d.get("tablo") and len(t["kolonlar"][d["kolon"]]["degerler"]) <= SIRA_TEKIL_EN_COK]
            tur = next(iter(sorted(adaylar, key=lambda d: 0 if _TUR_ADI.search(d["kolon"].upper()) else 1)), None)      # (adi «tur / tip» olan once)
            kayit["sira"] = {"kolon": tur["kolon"] if tur else "", "degerler": list(tur["degerler"]) if tur else [], "esit_sira": esit_sira,
                             "sure": "dakika" if z["saatli"] and z["bicim"] == "tarih" else "gun"}
    return kayit


def _akis_plani(T, plan, istenen=None):
    """Tablolar arasi olay akisina girecek tablolar: {"tablolar": [ad ...], "etiket": {ad: kaynak degeri}} | None. Olay tarihi
    AYNI bicimde ve turde olan olay tablolari birlikte alinabilir (alt alta eklenen kolonlarin tipi uyusmali); en kalabalik grup secilir."""
    grup = {}
    for k in plan["tablolar"]:
        if k.get("haric") or k["sinif"] != "olay" or not k.get("zaman") or (istenen is not None and k["tablo"] not in istenen):
            continue
        z = T[k["tablo"]]["kolonlar"][k["zaman"]]
        if z["bicim"] in D.GUN_BICIMLERI and (T[k["tablo"]]["kimlik_es"] or k.get("kopru")):
            grup.setdefault((z["bicim"], z.get("asil_tur") or ""), []).append(k)
    en = max(grup.values(), key=lambda l: (len(l), sum(T[k["tablo"]]["satir"] for k in l))) if grup else []
    if len(en) < 2:
        return None
    en = sorted(en, key=lambda k: -T[k["tablo"]]["satir"])[:AKIS_TABLO_EN_COK]
    etiket, dolu = {}, set()
    for k in en:
        # (yalniz buyuk harf ve rakam: ayni andaki olaylar bu degere gore siralanir; alt cizgi her veritabaninda ayni yere siralanmaz)
        taban = re.sub(r"[^A-Z0-9]", "", T[k["tablo"]]["gorunen"].translate(D._TR).upper())[:20] or k["on_ek"]
        e, n = taban, 2
        while e in dolu:
            e, n = "%s%d" % (taban[:18], n), n + 1
        dolu.add(e)
        etiket[k["tablo"]] = e
    return {"tablolar": [k["tablo"] for k in en], "etiket": etiket}


def kod_plani(g, tercih=None):
    """Kodun plani (dil modeli olmadan): {"kimlik", "donem": {"duzey", "dahil"}, "izgara", "genislik", "tablolar", "notlar"}."""
    tercih = tercih or {}
    T = g["tablolar"]
    if not T:
        raise AdimHatasi("Önce en az bir tablo ekleyin.")
    if not g["kimlik"]:
        raise AdimHatasi("Baz tablonun kimlik kolonu belirlenemedi: tabloların «Roller» bölümünde Tekil Kimlik kolonunu seçin (ör. müşteri numarası).")
    ozetsiz = [t["gorunen"] for t in T.values() if not t["ozet_var"]]
    if ozetsiz:
        raise AdimHatasi("Plan kolon özetine dayanır; şu tabloların kolon özeti henüz yok: %s. Önce kolon özetini hesaplatın." % ", ".join(ozetsiz))
    genislik = tercih.get("genislik") if tercih.get("genislik") in GENISLIK else "orta"
    olcek = GENISLIK[genislik]
    gozlem = [t for t in T.values() if t["sinif"] == "gozlem"]
    zamanli = sorted([t for t in T.values() if t["sinif"] in ("olay", "donemlik") and t["kimlik_es"]], key=lambda t: (0 if t["sinif"] == "olay" else 1, -t["satir"]))
    belirsiz = [t for t in gozlem if t["zaman_belirsiz"]]
    if belirsiz:
        raise AdimHatasi("«%s» gözlem tablosunda birden çok tarih kolonu var (%s): gözlem tarihinin hangisi olduğunu tablonun «Roller» bölümünde Dönem olarak seçin. "
                         "Yanlış kolon (ör. hedefin gerçekleştiği tarih) hedef sızıntısına yol açar." % (belirsiz[0]["gorunen"], ", ".join(belirsiz[0]["zaman_belirsiz"])))
    kimlikler = [t for t in T.values() if t["sinif"] == "kimlik"]
    kimlikli = kimlikler + sorted([t for t in T.values() if t["kimlik_es"] and t["sinif"] not in ("kimlik", "gozlem")], key=lambda t: -t["satir"])
    kopru_zamanli = sorted([t for t in T.values() if t["sinif"] in ("olay", "donemlik") and not t["kimlik_es"]], key=lambda t: -t["satir"])
    notlar = list(g.get("notlar") or [])
    izgara = None
    ist = tercih.get("izgara") if isinstance(tercih.get("izgara"), dict) else {}
    if gozlem and ist.get("tur") in (None, "", "tablo"):
        gz = next((t for t in gozlem if t["ad"] == ist.get("tablo")), gozlem[0])
        izgara = {"tur": "tablo", "tablo": gz["ad"], "donem_kolon": gz["zaman"]}
    elif zamanli:
        tur = ist.get("tur") if ist.get("tur") in ("olan", "tam") else ("tam" if kimlikler else "olan")
        surucu = next((t for t in zamanli if t["ad"] == ist.get("tablo")), zamanli[0])
        izgara = {"tur": tur, "tablo": surucu["ad"], "donem_kolon": surucu["zaman"]}
        if tur == "tam":
            kt = next((t for t in kimlikli if t["ad"] == ist.get("kimlik_tablo")), kimlikler[0] if kimlikler else surucu)
            izgara["kimlik_tablo"] = kt["ad"]
    elif kopru_zamanli and kimlikli:
        # olay tablosu kimligi baska tablodan aliyor: donemler olay tablosundan, kimlikler kimligi tasiyan tablodan
        izgara = {"tur": "tam", "tablo": kopru_zamanli[0]["ad"], "donem_kolon": kopru_zamanli[0]["zaman"], "kimlik_tablo": kimlikli[0]["ad"]}
    else:
        kt = kimlikler[0] if kimlikler else sorted([t for t in T.values() if t["kimlik_es"]], key=lambda t: -t["satir"])[0]
        izgara = {"tur": "kimlik", "tablo": kt["ad"], "donem_kolon": ""}
        notlar.append("Tablolarda olay tarihi ya da dönem kolonu yok: baz tablonun satırı yalnız kimliktir (dönem yok).")
    duzey = "yok" if not izgara["donem_kolon"] else (tercih.get("duzey") if tercih.get("duzey") in ("ay", "gun") else "ay")
    if duzey == "gun" and T[izgara["tablo"]]["kolonlar"][izgara["donem_kolon"]]["bicim"] == "yyyymm":
        duzey = "ay"
        notlar.append("Dönem kolonu YYYYAA biçiminde: günlük dönem kurulamaz, aylık dönem kullanıldı.")
    varsayilan_dahil = izgara["tur"] != "tablo"         # gozlem tablosunda donem HARIC (hedef sizintisina karsi), digerlerinde donem dahil
    dahil = tercih.get("dahil") if isinstance(tercih.get("dahil"), bool) else varsayilan_dahil
    kodlar = set()
    plan = {"kimlik": list(g["kimlik"]), "donem": {"duzey": duzey, "dahil": bool(dahil)}, "izgara": izgara, "genislik": genislik, "notlar": notlar,
            "tablolar": [_tablo_plani(g, t, olcek, duzey, kodlar) for t in T.values()]}
    plan["akis"] = _akis_plani(T, plan)
    if izgara["tur"] in ("olan", "tam") and duzey != "yok":
        notlar.append("Verinin başladığı ilk dönemlerde uzun pencereler eksik geçmişle hesaplanır (ilk dönemde «son 6 ay» yalnız o dönemi görür); "
                      "modelde bu ilk dönemleri dışarıda bırakmayı düşünün.")
    if duzey != "yok" and any((k["sinif"] == "kimlik" and k.get("kolonlar")) or k["sinif"] == "coklu" or k.get("zengin") or k.get("kopru") for k in plan["tablolar"]):
        notlar.append("Tarihsiz bilgiler (kimlik tablosunun taşınan kolonları, tarihsiz tabloların özetleri, kod tablosundan eklenen kolonlar, kimlik eşlemeleri) BUGÜNKÜ "
                      "değerleriyle bütün dönemlere taşınır; dönemin referansından SONRAKİ bir değişikliği de yansıtabilir. Hedefle ilişkili olabilecek kolonları "
                      "(kapanış tarihi, güncel durum) plandan çıkarın.")
    if len(gozlem) > 1:
        notlar.append("Birden çok gözlem (hedef) tablosu var; baz tablonun satırlarını «%s» belirliyor. Plana girmeyen: %s."
                      % (T[izgara["tablo"]]["gorunen"], ", ".join(t["gorunen"] for t in gozlem if t["ad"] != izgara["tablo"])))
    kullanilan_kod = set(z["tablo"] for k in plan["tablolar"] for z in k.get("zengin") or []) | set(k["kopru"]["tablo"] for k in plan["tablolar"] if k.get("kopru"))
    for t in T.values():
        if t["sinif"] == "kod" and t["ad"] not in kullanilan_kod:
            notlar.append("«%s» kod tablosu plana girmedi: bağlandığı olay tablosu yok ya da süzgeç olabilecek az değerli bir kolonu yok." % t["gorunen"])
        if t["sinif"] == "bos":
            notlar.append("«%s» tablosu boş (hiç satır yok): plana girmedi." % t["gorunen"])
    if g["kimlik_kaynagi"] == "tahmin":
        notlar.append("Kimlik kolonu rollerden seçilmediği için kodla seçildi: %s. Yanlışsa tabloların «Roller» bölümünde Tekil Kimlik kolonunu seçin." % ", ".join(g["kimlik"]))
    for t in T.values():
        mt = [k for k, g_ in t["kolonlar"].items() if g_["metin_tarih"]]
        if mt and not t["zaman"]:
            notlar.append("«%s» tablosunda %s tarih gibi görünen METİN kolonu: zaman penceresi kurulamadı. Kaynak tablonun «Hazırlık Adımları» bölümünde tarihe çevirin." % (t["gorunen"], ", ".join(mt[:3])))
        if t["sinif"] == "bagsiz":
            notlar.append("«%s» tablosu plana girmedi: kimlik kolonunu (%s) taşımıyor ve başka bir tabloyla tekil ortak anahtarı yok." % (t["gorunen"], ", ".join(g["kimlik"])))
    return plan


# ===========================================================================
# DIL MODELININ SECIMLERI: kodun planinin ustune, DOGRULANARAK
# ===========================================================================
def _liste(v):
    return list(v) if isinstance(v, (list, tuple)) else []


def _pencere_al(ham, secenek, notlar_metni, birim, red, en_cok):
    cikti = []
    for p in _liste(ham):
        try:
            if isinstance(p, bool) or (isinstance(p, float) and p != int(p)):
                raise ValueError
            p = int(p)
        except (TypeError, ValueError, OverflowError):
            red.append("%s penceresi tam sayı değil (%s)" % (birim, str(p)[:20]))
            continue
        if not 1 <= p <= en_cok:
            red.append("%s penceresi 1 ile %d arasında olmalı (%s)" % (birim, en_cok, str(p)[:20]))
            continue
        if p not in secenek and not re.search(r"(?<!\d)%d(?!\d)" % p, notlar_metni):
            red.append("%d %s penceresi hazır seçeneklerde yok ve siz yazmadınız" % (p, birim))
            continue
        if p not in cikti:
            cikti.append(p)
    return sorted(cikti)


def plan_birlestir(g, plan, ham, notlar_metni=""):
    """Dil modelinin ham secimlerini (ham) kodun planina isler. Gecmeyen secim ATILIR (plan gecerli kalir). Doner:
    (yeni plan, reddedilenler [metin])."""
    plan, red = copy.deepcopy(plan), []
    ham = ham if isinstance(ham, dict) else {}
    T = g["tablolar"]
    ad_bul = dict((t["gorunen"].upper(), ad) for ad, t in T.items())
    ad_bul.update((ad.upper(), ad) for ad in T)
    d = ham.get("donem") if isinstance(ham.get("donem"), dict) else {}
    if plan["donem"]["duzey"] != "yok":
        if d.get("duzey") in ("ay", "gun"):
            plan["donem"]["duzey"] = d["duzey"]
        elif d.get("duzey"):
            red.append("dönem düzeyi geçersiz (%s)" % str(d["duzey"])[:20])
        if isinstance(d.get("dahil"), bool):
            plan["donem"]["dahil"] = d["dahil"]
    if isinstance(ham.get("genislik"), str) and ham["genislik"] in GENISLIK:
        plan["genislik"] = ham["genislik"]
    iz = ham.get("izgara") if isinstance(ham.get("izgara"), dict) else {}
    if iz.get("tur") in ("olan", "tam", "tablo") and plan["izgara"]["tur"] != "kimlik":
        ad = ad_bul.get(str(iz.get("tablo") or "").upper())
        t = T.get(ad) if ad else None
        if iz["tur"] == "tablo" and t and t["sinif"] == "gozlem":
            plan["izgara"] = {"tur": "tablo", "tablo": ad, "donem_kolon": t["zaman"]}
        elif iz["tur"] in ("olan", "tam") and t and t["sinif"] in ("olay", "donemlik") and (t["kimlik_es"] or iz["tur"] == "tam"):
            plan["izgara"] = {"tur": iz["tur"], "tablo": ad, "donem_kolon": t["zaman"]}
            if iz["tur"] == "tam":
                kt = T.get(ad_bul.get(str(iz.get("kimlik_tablo") or "").upper()) or "")
                plan["izgara"]["kimlik_tablo"] = kt["ad"] if kt and kt["kimlik_es"] else next((x["ad"] for x in T.values() if x["sinif"] == "kimlik"), None) \
                    or next((x["ad"] for x in sorted(T.values(), key=lambda x: -x["satir"]) if x["kimlik_es"]), ad)
        else:
            red.append("ızgara seçimi geçersiz (%s / %s)" % (str(iz.get("tur"))[:10], str(iz.get("tablo"))[:40]))
    if plan["izgara"]["donem_kolon"] and plan["donem"]["duzey"] == "gun" and T[plan["izgara"]["tablo"]]["kolonlar"][plan["izgara"]["donem_kolon"]]["bicim"] == "yyyymm":
        plan["donem"]["duzey"] = "ay"
        red.append("dönem kolonu YYYYAA biçiminde: günlük dönem kurulamaz")
    kayitlar = dict((k["tablo"], k) for k in plan["tablolar"])
    for x in _liste(ham.get("tablolar")):
        if not isinstance(x, dict):
            continue
        ad = ad_bul.get(str(x.get("tablo") or "").upper())
        if not ad:
            red.append("«%s» tablosu sayfada yok" % str(x.get("tablo"))[:40])
            continue
        k, t = kayitlar[ad], T[ad]
        on = "«%s»: " % t["gorunen"]
        if x.get("gerekce"):
            k["gerekce"] = str(x["gerekce"])
        if x.get("haric") is True and k["sinif"] not in ("gozlem",) and plan["izgara"]["tablo"] != ad and plan["izgara"].get("kimlik_tablo") != ad:
            k["haric"] = True
            continue
        if k["sinif"] not in OZETLENEN + ("kimlik",):
            continue
        kolonlar = t["kolonlar"]
        # SINIF: kod tabloyu yanlis siniflandiysa (or. iki kolonlu kimlikte kimlik tablosu «olay» sayildiysa) dil modeli duzeltir
        ys = x.get("sinif") if isinstance(x.get("sinif"), str) else ""
        if ys and ys != k["sinif"]:
            zb = (kolonlar.get(t["zaman"]) or {}).get("bicim")
            uygun = t["kimlik_es"] and ad not in (plan["izgara"]["tablo"], plan["izgara"].get("kimlik_tablo")) and (
                ys in ("kimlik", "coklu") or (ys in ("olay", "varlik") and zb in D.GUN_BICIMLERI) or (ys == "donemlik" and zb == "yyyymm"))
            if uygun:
                yeni = _tablo_plani(g, dict(t, sinif=ys), GENISLIK[plan["genislik"]], plan["donem"]["duzey"], set())
                yeni.update({"on_ek": k["on_ek"]}, **({"gerekce": k["gerekce"]} if k.get("gerekce") else {}))
                k.clear()
                k.update(yeni)
            else:
                red.append(on + "sınıf «%s» yapılamaz (tablo kimliği taşımıyor, baz tablonun satırlarını belirliyor ya da tarih kolonu uygun değil)" % ys[:20])
        if k["sinif"] == "kimlik":
            if x.get("kolonlar") is not None:
                secim = [c for c in _liste(x["kolonlar"]) if isinstance(c, str) and c in kolonlar and c not in (t["kimlik_es"] or {}).values() and not kolonlar[c]["gizli"]]
                red += [on + "«%s» kolonu taşınamaz (tabloda yok, kimlik kolonu ya da kişisel veri)" % str(c)[:40] for c in _liste(x["kolonlar"]) if c not in secim]
                k["kolonlar"] = secim[:TASINAN_EN_COK]
                k["tarihler"] = [c for c in k["tarihler"] if c in secim]
            continue
        anahtar = set((t["kimlik_es"] or {}).values())
        if x.get("zaman") and k["sinif"] != "coklu":
            z = str(x["zaman"])
            if z in kolonlar and kolonlar[z]["bicim"] and z not in anahtar:
                if z != k["zaman"]:
                    yeni_sinif = "olay" if kolonlar[z]["bicim"] in D.GUN_BICIMLERI else "donemlik"
                    k.update({"zaman": z, "sinif": yeni_sinif})
                    k.update(_pencereler(t, z, GENISLIK[plan["genislik"]], plan["donem"]["duzey"]))
                    if plan["izgara"]["tablo"] == ad and plan["izgara"]["tur"] in ("olan", "tam"):
                        plan["izgara"]["donem_kolon"] = z          # (donemler de AYNI tarih kolonundan: pencere ile donem ayri tarihlere bakmasin)
                    if k.get("sira") and not (kolonlar[z]["bicim"] in D.GUN_BICIMLERI and (kolonlar[z]["saatli"] or k["sira"]["esit_sira"])):
                        k["sira"] = None
            else:
                red.append(on + "«%s» olay tarihi olamaz (tabloda yok ya da tarih biçimi anlaşılmıyor)" % z[:40])
        if x.get("olcu_kolonlari") is not None:
            secim = []
            for c in _liste(x["olcu_kolonlari"]):
                c = str(c)
                if c in kolonlar and kolonlar[c]["asil_tur"] == "sayısal" and c not in anahtar and c != k["zaman"] and not kolonlar[c]["bicim"] \
                        and not kolonlar[c]["kimlik_benzeri"] and not kolonlar[c]["gizli"]:
                    if c not in secim:
                        secim.append(c)
                else:
                    red.append(on + "«%s» ölçülemez (tabloda yok, sayı kolonu değil ya da kimlik benzeri / kişisel veri)" % c[:40])
            k["olcu_kolonlari"] = secim[:4]
            k["sayi_dilim"] = _sayi_dilimleri(t, secim[0]) if secim else []     # (dilim sinirlari ILK olcu kolonunun ozetinden)
        if x.get("dilimler") is not None:
            secim = []
            for dl in _liste(x["dilimler"]):
                if not isinstance(dl, dict):
                    continue
                c = str(dl.get("kolon") or "")
                kaynak_t, zt = t, None
                if c not in kolonlar:           # zenginlestirilen kolon (baska tablodan)
                    zt = next((z for z in k.get("zengin") or [] if c in z["kolonlar"]), None)
                    kaynak_t = T[zt["tablo"]] if zt else None
                if kaynak_t is None or c in anahtar or kaynak_t["kolonlar"][c]["gizli"]:
                    red.append(on + "«%s» süzgeç boyutu olamaz (tabloda yok ya da kişisel veri)" % c[:40])
                    continue
                kg = kaynak_t["kolonlar"][c]
                tip = "sayı" if kg["asil_tur"] == "sayısal" else "metin"
                degerler = []
                for v in _liste(dl.get("degerler")):
                    v = str(v)
                    if v not in kg["degerler"] and not BO._notta_var(v, notlar_metni):
                        red.append(on + "«%s» kolonunda «%s» değeri görülmedi ve siz yazmadınız" % (c[:40], v[:40]))
                        continue
                    try:
                        v = D._deger_dogrula(v, tip)
                    except AdimHatasi:
                        red.append(on + "«%s» değeri yazılamıyor" % v[:40])
                        continue
                    if v not in degerler:
                        degerler.append(v)
                if degerler and not any(s["kolon"] == c for s in secim):
                    secim.append(dict({"kolon": c, "tip": tip, "degerler": degerler[:12]}, **({"tablo": zt["tablo"]} if zt else {})))
            k["dilimler"] = secim[:6]
        if x.get("alt_kimlikler") is not None:
            k["alt_kimlikler"] = [c for c in [str(c) for c in _liste(x["alt_kimlikler"])] if c in kolonlar and c not in anahtar and c != k["zaman"]][:3]
        if "sira" in x and k.get("zaman"):
            s = x["sira"]
            z = kolonlar[k["zaman"]]
            mevcut = k.get("sira") or {"esit_sira": [c for c in t["sira"] if c not in anahtar and c != k["zaman"] and _tekil_mi(t, c)][:1],
                                       "sure": "dakika" if z["saatli"] and z["bicim"] == "tarih" else "gun"}
            if s is False or s == "":
                k["sira"] = None
            elif isinstance(s, dict) and z["bicim"] in D.GUN_BICIMLERI:
                c = str(s.get("kolon") or "")
                if c in kolonlar and c not in anahtar and not kolonlar[c]["gizli"] and kolonlar[c]["degerler"]:
                    tip = "sayı" if kolonlar[c]["asil_tur"] == "sayısal" else "metin"
                    degerler = []
                    for v in [str(v) for v in _liste(s.get("degerler"))]:
                        if v not in kolonlar[c]["degerler"] and not BO._notta_var(v, notlar_metni):
                            continue
                        try:
                            v = D._deger_dogrula(v, tip)
                        except AdimHatasi:
                            continue
                        if v not in degerler:
                            degerler.append(v)
                    degerler = degerler or _gecerli_degerler(kolonlar[c], SIRA_TEKIL_EN_COK)[1]
                    k["sira"] = dict(mevcut, kolon=c, degerler=degerler[:SIRA_TEKIL_EN_COK], tip=tip)
                    if not (z["saatli"] or mevcut["esit_sira"]):
                        k.setdefault("uyari", []).append("Olay tarihi saat taşımıyor ve eşit zamanda sırayı veren tekil bir kolon yok: aynı gün yapılan "
                                                         "işlemlerin sırası «%s» değerine göre belirlenir." % c)
                else:
                    red.append(on + "«%s» sıra kolonu olamaz (tabloda yok, kişisel veri ya da değerleri bilinmiyor)" % c[:40])
        if isinstance(x.get("gecmis"), bool) and k.get("zaman") and kolonlar[k["zaman"]]["bicim"] in D.GUN_BICIMLERI and k["sinif"] != "varlik":
            k["gecmis"] = x["gecmis"]           # «butun gecmis» penceresi (referanstan onceki butun olaylar)
        for alan_, secenek, birim, en_cok in (("saat", SAAT_SECENEK, "saat", D.PENCERE_SAAT_EN_COK), ("gun", GUN_SECENEK, "gün", D.PENCERE_GUN_EN_COK),
                                              ("ay", AY_SECENEK, "ay", D.PENCERE_AY_EN_COK)):
            if x.get(alan_) is not None and k.get("zaman"):
                z = kolonlar[k["zaman"]]
                if not isinstance(x[alan_], (list, tuple)):
                    red.append(on + "%s pencereleri liste değil (%s)" % (birim, str(x[alan_])[:20]))
                    continue
                p = _pencere_al(x[alan_], secenek, notlar_metni, birim, red, en_cok)
                if not p and len(x[alan_]):
                    continue                    # (verilen pencerelerin HICBIRI gecmedi: kodun pencereleri kalir; bos liste = «bu pencereyi istemiyorum»)
                if alan_ == "saat" and p and z["bicim"] != "tarih":
                    red.append(on + "olay tarihi saat taşımıyor: saat penceresi kurulamaz")
                    p = []
                elif alan_ == "saat" and p and not z["saatli"]:
                    k["saat_zorla"] = True          # (kolon ozetinde saat gorulmedi; kullanici / dil modeli acikca istedi)
                    k.setdefault("uyari", []).append("«%s» kolonunun özetinde saat bilgisi görülmedi; saat yoksa saat pencereleri gün başına göre sayılır." % k["zaman"])
                if alan_ == "gun" and p and z["bicim"] not in D.GUN_BICIMLERI:
                    red.append(on + "olay tarihi gün içermiyor: gün penceresi kurulamaz")
                    p = []
                if alan_ == "ay" and p and plan["donem"]["duzey"] == "gun" and z["bicim"] != "yyyymm":
                    red.append(on + "günlük dönemde ay penceresi kurulmaz")
                    p = []
                k[alan_] = p
        if k.get("zaman") and not (k["saat"] or k["gun"] or k["ay"] or k.get("gecmis")):
            k.update(_pencereler(t, k["zaman"], GENISLIK[plan["genislik"]], plan["donem"]["duzey"]))
            red.append(on + "hiç pencere kalmadı: kodun pencereleri kullanıldı")
    if plan["izgara"]["donem_kolon"] and plan["donem"]["duzey"] == "gun" and T[plan["izgara"]["tablo"]]["kolonlar"][plan["izgara"]["donem_kolon"]]["bicim"] == "yyyymm":
        plan["donem"]["duzey"] = "ay"           # (olay tarihi degisince donem kolonu YYYYAA olduysa)
        red.append("dönem kolonu YYYYAA biçiminde: günlük dönem kurulamaz")
    # TABLOLAR ARASI OLAY AKISI: tablolarin son haliyle (sinif, olay tarihi, haric) yeniden; "akis": false kapatir, liste kisitlar
    ak, istenen = ham.get("akis"), None
    if ak is False:
        plan["akis"] = None
        return plan, red
    if isinstance(ak, (list, tuple)):
        istenen = set()
        for x in ak:
            ad = ad_bul.get(str(x or "").upper()) if isinstance(x, str) else None
            if ad:
                istenen.add(ad)
            else:
                red.append("olay akışı: «%s» tablosu sayfada yok" % str(x)[:40])
    elif ak not in (None, True):
        red.append("olay akışı seçimi geçersiz (false ya da tablo listesi olmalı)")
    plan["akis"] = _akis_plani(T, plan, istenen)
    if istenen is not None and not plan["akis"]:
        red.append("olay akışı: seçilen tablolardan en az ikisi aynı biçimde olay tarihi taşıyan olay tablosu olmalı; kodun seçimi kullanıldı")
        plan["akis"] = _akis_plani(T, plan)
    return plan, red


# ===========================================================================
# DERLEME: plan -> sayfanin adimlari
# ===========================================================================
class _Derleyici(object):
    def __init__(self, veri, g, plan):
        self.g, self.plan, self.T = g, plan, g["tablolar"]
        self.kopya = copy.deepcopy({k: v for k, v in veri.items() if k != "baz_oneri"})
        self.kayitlar, self.notlar, self.ek = [], [], {}
        self.akis_kaynak = {}                   # tablo -> (kimlik kolonlarini tasiyan kaynak, kimlik kolonlari, olay tarihi)
        self.dolu = set(str(a.get("ad") or "").upper() for a in B._adimlar(self.kopya)) | set(t["gorunen"].upper() for t in self.T.values()) \
            | set(ks.gorunen_ad(x).split(".")[-1].upper() for x in veri.get("tablolar") or [])       # (kenara alinan tablolar da)
        self.izg_k, self._izg_k_govde, self._izg_k_no = None, None, 0

    def ad(self, taban):
        taban = re.sub(r"[^A-Za-z0-9_]", "", str(taban).translate(D._TR)).upper()[:30] or "ADIM"
        if not taban[0].isalpha():
            taban = ("A" + taban)[:30]
        aday, n = taban, 2
        while aday.upper() in self.dolu:
            son = "_%d" % n
            aday, n = taban[:30 - len(son)] + son, n + 1
        self.dolu.add(aday.upper())
        return aday

    def ekle(self, govde, gerekce="", ek=None):
        """Adimi dogrular ve oneri kaydina yazar. Doner: (ref, cikti kolonlari [(cikti, taraf, kaynak)])."""
        govde = dict(govde, ad=self.ad(govde["ad"]))
        if len(B._adimlar(self.kopya)) >= B.ADIM_EN_COK:
            raise _CokAdim()
        adim = B.adim_dogrula(self.kopya, govde)
        adim["id"] = "o%d" % (len(self.kayitlar) + 1)
        cikti = B.cikti_kolonlari(self.kopya, adim)
        self.kopya["adimlar"] = list(B._adimlar(self.kopya)) + [adim]
        self.kayitlar.append({"no": len(self.kayitlar) + 1, "tip": B._tip(adim), "ad": adim["ad"], "gerekce": gerekce, "gecerli": True, "hata": "", "uyari": "",
                              "metin": BO.ne_yapar(self.kopya, adim, ek or self.ek), "govde": govde, "eklenen": "",
                              "kaynak": " + ".join(B.ref_adi(self.kopya, x) for x in B._girdiler(adim)),
                              "degisken": D.ozellik_sayisi(adim) if B._tip(adim) == "ozetle" else 0})
        return {"tur": "adim", "id": adim["id"]}, cikti

    def geri_al(self, n):
        """Son adimlari atar (bir tablonun derlemesi yarida kalinca)."""
        atilan = set(k["ad"].upper() for k in self.kayitlar[n:])
        del self.kayitlar[n:]
        if self._izg_k_no > n:                  # (izgara anahtari adimi da atildi: gerekince yeniden kurulur)
            self.izg_k, self._izg_k_no = None, 0
        self.kopya["adimlar"] = [a for a in B._adimlar(self.kopya) if str(a.get("ad") or "").upper() not in atilan or not str(a.get("id") or "").startswith("o")]
        self.dolu -= atilan

    # ---------------- izgara ----------------
    def izgara(self):
        """Kimlik x donem izgarasi. Kurar: self.izg (ref), self.izg_k (yalniz anahtarlar; ref), self.kimlik (kolon adlari),
        self.donem (kolon adi | ""), self.referans (ozetleme adimlarinin referansi | None)."""
        p, T = self.plan, self.T
        iz, duzey = p["izgara"], p["donem"]["duzey"]
        t = T[iz["tablo"]]
        tref = {"tur": "tablo", "ad": t["ad"]}
        zk = iz["donem_kolon"]
        z = t["kolonlar"].get(zk) or {}
        es = t["kimlik_es"]
        dolu = lambda kolonlar: [{"kolon": k, "islem": "dolu"} for k in kolonlar]       # noqa: E731
        adlar = lambda es_: dict((y, a) for a, y in es_.items() if a != y)                 # noqa: E731
        self.kimlik = list(p["kimlik"])
        kt_ = T[iz.get("kimlik_tablo") or iz["tablo"]]          # kimliklerin geldigi tablo: oteki tablolarin kimlik tipi bununla uyusmali
        self.kimlik_gercek = [kt_["kolonlar"][kt_["kimlik_es"][a]] for a in p["kimlik"]]
        if iz["tur"] == "tablo":
            # GOZLEM TABLOSU: satirlari oldugu gibi; anahtarlar ayri (tekil) bir adimda
            self.kimlik = [es[a] for a in p["kimlik"]]
            self.izg, self.donem = tref, zk
            if t.get("dislanan"):       # (adi sorguya yazilamayan kolon baz tabloya tasinamaz)
                self.izg, _c = self.ekle({"tip": "duzelt", "ad": "IZGARA", "kaynak": tref, "kolonlar": list(t["sira"])},
                                         "Gözlem tablosunun kullanılabilen kolonları (adı sorguya yazılamayan kolonlar dışarıda).")
            if zk:
                self.referans = {"tur": "kolon", "kolon": zk, "bicim": z["bicim"], "sonu": bool(p["donem"]["dahil"])}
                self.donem_bicim = z["bicim"]
            else:
                self.referans = None
            # (anahtar adimi ILK gerektiginde kurulur: hic kullanilmazsa bosta kalan adim tarifi bozar)
            self._izg_k_govde = ({"tip": "duzelt", "ad": "IZGARA_ANAHTAR", "kaynak": tref, "kolonlar": self.kimlik + ([zk] if zk else []),
                                  "suz": dolu(self.kimlik + ([zk] if zk else [])), "tekil": {"acik": True, "anahtar": []}},
                                 "Gözlem tablosunun kimlik ve dönem kolonları, tekrar etmeyecek biçimde: öteki tablolar bununla birleşir.")
            return
        if iz["tur"] == "kimlik":
            self.donem, self.referans = "", None
            self.izg, _c = self.ekle({"tip": "duzelt", "ad": "IZGARA", "kaynak": tref, "kolonlar": list(es.values()), "adlar": adlar(es), "suz": dolu(es.values()),
                                      "tekil": {"acik": True, "anahtar": []}}, "Baz tablonun satırları: her kimlik bir kez (tablolarda tarih / dönem kolonu yok).")
            self.izg_k = self.izg
            return
        self.donem = DONEM_ADI
        gunluk = duzey == "gun"
        self.donem_bicim = "yyyymmdd" if gunluk else "yyyymm"
        self.referans = {"tur": "kolon", "kolon": DONEM_ADI, "bicim": self.donem_bicim, "sonu": bool(p["donem"]["dahil"])}

        def donem_adimi(kaynak_ref, kimlik_es, ad_, gerekce):
            """Kaynaktan (kimlik +) DONEM, tekrar etmeyecek bicimde."""
            kim = list(kimlik_es.values()) if kimlik_es else []
            if z["bicim"] == "yyyymm":
                return self.ekle({"tip": "duzelt", "ad": ad_, "kaynak": kaynak_ref, "kolonlar": kim + [zk], "suz": dolu(kim + [zk]),
                                  "adlar": dict(adlar(kimlik_es or {}), **({zk: DONEM_ADI} if zk != DONEM_ADI else {})), "tekil": {"acik": True, "anahtar": []}}, gerekce)[0]
            turet = [dict({"ad": DONEM_ADI, "tur": "donem", "kolon": zk, "bicim": z["bicim"]}, **({"duzey": "gun"} if gunluk else {}))]
            if kim and zk.upper() != DONEM_ADI:
                return self.ekle({"tip": "duzelt", "ad": ad_, "kaynak": kaynak_ref, "kolonlar": kim, "suz": dolu(kim + [zk]), "adlar": adlar(kimlik_es),
                                  "turet": turet, "tekil": {"acik": True, "anahtar": []}}, gerekce)[0]
            # (yalniz donem isteniyor ya da tarih kolonunun adi DONEM: once donem uretilir, sonra tekrar etmeyen donemler kalir)
            ilk, _c = self.ekle({"tip": "duzelt", "ad": ad_ + "_HAM", "kaynak": kaynak_ref, "kolonlar": kim + [zk], "suz": dolu(kim + [zk]),
                                 "adlar": dict(adlar(kimlik_es or {}), **({zk: "OLAY_TARIHI"} if zk.upper() == DONEM_ADI else {})),
                                 "turet": turet}, "Olay tarihinden dönem üretilir.")
            return self.ekle({"tip": "duzelt", "ad": ad_, "kaynak": ilk, "kolonlar": (list(kimlik_es) if kimlik_es else []) + [DONEM_ADI],
                              "tekil": {"acik": True, "anahtar": []}}, gerekce)[0]
        if iz["tur"] == "olan":
            self.izg = donem_adimi(tref, es, "IZGARA", "Baz tablonun satırları: «%s» tablosunda işlemi olan her kimlik × dönem bir kez." % t["gorunen"])
        else:
            kt = T[iz.get("kimlik_tablo") or iz["tablo"]]
            kes = kt["kimlik_es"]
            kim, _c = self.ekle({"tip": "duzelt", "ad": "KIMLIKLER", "kaynak": {"tur": "tablo", "ad": kt["ad"]}, "kolonlar": list(kes.values()), "adlar": adlar(kes),
                                 "suz": dolu(kes.values()), "tekil": {"acik": True, "anahtar": []}}, "Baz tabloya girecek kimlikler: «%s» tablosundaki her kimlik bir kez." % kt["gorunen"])
            don = donem_adimi(tref, None, "DONEMLER", "Baz tabloya girecek dönemler: «%s» tablosunda görülen her dönem bir kez." % t["gorunen"])
            self.izg, _c = self.ekle({"tip": "birlestir", "ad": "IZGARA", "sol": kim, "sag": don, "tur": "capraz", "anahtar": [], "kolonlar": None},
                                     "Baz tablonun satırları: her kimlik × her dönem (işlemi olmayan dönem de satır olur; değişkenleri 0 / boş kalır).")
        self.izg_k = self.izg

    # ---------------- tablolar ----------------
    def _tekillestir(self, t, anahtar, kolonlar, ad_, gerekce):
        """Tablonun secili kolonlari, anahtar basina TEK satir (anahtar tekrar ederse birlestirme satir cogaltmasin)."""
        tref = {"tur": "tablo", "ad": t["ad"]}
        # hangi satirin kalacagi: once TARIH kolonu (en yeni satir), yoksa en cok farkli degeri olan kolon (esitlik en az olsun)
        aday = [k for k in t["sira"] if k not in anahtar]
        sirala = next(iter(sorted(aday, key=lambda k: (0 if t["kolonlar"][k]["bicim"] else 1, -(t["kolonlar"][k].get("tekil") or 0)))), None)
        if len(anahtar) == 1 and sirala:
            g_ = t["kolonlar"][anahtar[0]]
            dolu = t["satir"] * (1.0 - g_["bos"])
            if g_.get("tekil") is not None and not g_["yaklasik"] and float(g_["tekil"]) < dolu and not any("«%s» tablosunda %s" % (t["gorunen"], anahtar[0]) in n_ for n_ in self.notlar):
                self.notlar.append("«%s» tablosunda %s bazı satırlarda tekrar ediyor: anahtar başına %s kolonuna göre en yeni satır alınır (eşitlikte hangi satırın "
                                   "kalacağı belirsizdir; kesinlik için tabloyu önce tekilleştirin)." % (t["gorunen"], anahtar[0], sirala))
        tekil = {"acik": True, "anahtar": list(anahtar), "sirala": sirala, "yon": "son"} if sirala else {"acik": True, "anahtar": []}
        return self.ekle({"tip": "duzelt", "ad": ad_, "kaynak": tref, "kolonlar": list(anahtar) + [k for k in kolonlar if k not in anahtar], "tekil": tekil}, gerekce)[0]

    def _referansli(self, kaynak_ref, kaynak_kimlik, gereken, ad_, gorunen, gerekce=None):
        """Kaynagi izgaranin anahtarlariyla birlestirir (her donem icin kimligin BUTUN satirlari). Doner: (ref, {kaynak kolonu: ciktidaki adi})."""
        if self.izg_k is None:
            self.izg_k, _c = self.ekle(*self._izg_k_govde)
            self._izg_k_no = len(self.kayitlar)
        ref, cikti = self.ekle({"tip": "birlestir", "ad": ad_, "sol": self.izg_k, "sag": kaynak_ref, "tur": "sol",
                                "anahtar": [[a, y] for a, y in zip(self.kimlik, kaynak_kimlik)], "kolonlar": list(gereken)},
                               gerekce or "Her kimlik × dönem satırına «%s» tablosunun o kimliğe ait satırları eklenir; pencereler dönemin referansına göre süzülür." % gorunen)
        return ref, dict((kaynak, c) for c, taraf, kaynak in cikti if taraf == "R")

    def _tip_denetle(self, t):
        """Tablonun kimlik kolonlari izgaranin kimlik kolonlariyla AYNI turde mi (biri sayi biri metin olan anahtar eslesmez)."""
        for a, g_ in zip(self.plan["kimlik"], self.kimlik_gercek):
            y = t["kolonlar"][t["kimlik_es"][a]]
            if not _uyumlu(g_, y):
                raise AdimHatasi("kimlik kolonunun tipi uyuşmuyor («%s» burada %s, baz tablonun kimliği %s). Önce kolonun tipini dönüştürün (kaynak tablonun "
                                 "«Hazırlık Adımları» bölümü)." % (y["ad"], y["asil_tur"] or "bilinmiyor", g_["asil_tur"] or "bilinmiyor"))

    def ozetlenen(self, k):
        """Olay / donemlik / coklu tablonun adimlari. Doner: [(ozet ref, anahtar eslesmesi [[baz, ozet]])]."""
        T, t = self.T, self.T[k["tablo"]]
        self._tip_denetle(T[k["kopru"]["tablo"]] if k.get("kopru") else t)
        gorunen, on = t["gorunen"], k["on_ek"]
        ref = {"tur": "tablo", "ad": t["ad"]}
        if t.get("dislanan"):           # (adi sorguya yazilamayan kolon hicbir adima tasinmaz)
            ref, _c = self.ekle({"tip": "duzelt", "ad": on + "_SECILI", "kaynak": ref, "kolonlar": list(t["sira"])},
                                "«%s» tablosunun kullanılabilen kolonları (adı sorguya yazılamayan kolonlar dışarıda)." % gorunen)
        kimlik_y = [k["kimlik"][a] for a in self.plan["kimlik"]] if k.get("kimlik") else None
        if k.get("kopru"):
            # KOPRU: ana kimlik baska tablodan gelir (ortak tekil anahtarla)
            l = T[k["kopru"]["tablo"]]
            xc, lc = k["kopru"]["anahtar"][0]
            les = [l["kimlik_es"][a] for a in self.plan["kimlik"]]
            kp = self._tekillestir(l, [lc], les, on + "_KOPRU", "«%s» tablosundan %s → kimlik eşlemesi (anahtar başına tek satır)." % (l["gorunen"], lc))
            ref, cikti = self.ekle({"tip": "birlestir", "ad": on + "_KIMLIKLI", "sol": ref, "sag": kp, "tur": "ic", "anahtar": [[xc, lc]], "kolonlar": les},
                                   "«%s» tablosu kimlik kolonunu taşımıyor: kimlik «%s» tablosundan %s üzerinden gelir." % (gorunen, l["gorunen"], xc))
            es = dict((kaynak, c) for c, taraf, kaynak in cikti if taraf == "R")
            kimlik_y = [xc if y == lc else es[y] for y in les]      # (kimlik kolonu birlestirme anahtarinin kendisiyse soldaki adiyla)
        akis_ref = ref                          # (tablolar arasi olay akisi icin: kimlik kolonlarini tasiyan, zenginlestirilmemis kaynak)
        ek_ad = {}                              # (kod tablosu, kolon) -> zenginlestirilmis kaynaktaki adi
        for z in k.get("zengin") or []:
            l = T[z["tablo"]]
            xc, lc = z["anahtar"][0]
            zl = self._tekillestir(l, [lc], z["kolonlar"], "%s_%s_KOD" % (on, _kod(l["gorunen"], set())), "«%s» tablosunun süzgeçte kullanılacak kolonları (anahtar başına tek satır)." % l["gorunen"])
            ref, cikti = self.ekle({"tip": "birlestir", "ad": on + "_ZENGIN", "sol": ref, "sag": zl, "tur": "sol", "anahtar": [[xc, lc]], "kolonlar": list(z["kolonlar"])},
                                   "Tabloların birleşmesinden doğan bilgi: «%s» satırlarına «%s» tablosundan %s eklenir (%s üzerinden)." % (gorunen, l["gorunen"], ", ".join(z["kolonlar"]), xc))
            ek_ad.update(((z["tablo"], kaynak), c) for c, taraf, kaynak in cikti if taraf == "R")
        zaman = k.get("zaman") or ""
        zg = t["kolonlar"].get(zaman) or {}
        sira = k.get("sira") if zaman and zg.get("bicim") in D.GUN_BICIMLERI and k["sinif"] != "varlik" else None
        sure_ad = onceki_ad = ""
        if sira:
            ortak = {"anahtar": list(kimlik_y), "zaman": zaman, "bicim": zg["bicim"], "sira": list(sira.get("esit_sira") or [])}
            sure_ad = "ARA_%s" % ("DK" if sira["sure"] == "dakika" else "GUN")
            turet = [dict(ortak, ad=sure_ad, tur="sure", birim=sira["sure"])]
            if sira.get("kolon"):
                onceki_ad = ("ONCEKI_" + sira["kolon"])[:30]
                turet.append(dict(ortak, ad=onceki_ad, tur="onceki", kolon=sira["kolon"]))
            ref, _c = self.ekle({"tip": "duzelt", "ad": on + "_SIRA", "kaynak": ref, "turet": turet},
                                "Kimliğin işlemleri zaman sırasına dizilir: bir önceki işlemin değeri ve aradan geçen süre («önce X sonra Y» ve işlemler arası süre için).")
        dilimler = [d for d in k.get("dilimler") or [] if d.get("degerler")]
        dilim_kolon = lambda d: ek_ad.get((d.get("tablo"), d["kolon"]), d["kolon"])         # noqa: E731
        olculer = list(k.get("olcu_kolonlari") or [])
        konular = [x for x in k.get("konular") or [] if x["kolon"] in t["kolonlar"] and x.get("temalar")]
        gereken = [x for x in [zaman] + olculer + [dilim_kolon(d) for d in dilimler] + list(k.get("alt_kimlikler") or []) + [sure_ad, onceki_ad, (sira or {}).get("kolon") or ""]
                   + [x["kolon"] for x in konular] if x]
        gereken = [x for i, x in enumerate(gereken) if x not in gereken[:i] and x not in kimlik_y]
        donemli = bool(self.donem) and bool(zaman)          # (tarihsiz tablo kimlik basina ozetlenir; her doneme ayni deger eklenir)
        if donemli:
            kaynak, m = self._referansli(ref, kimlik_y, gereken, on + "_DONEMLI", gorunen)
            anahtar = self.kimlik + [self.donem]
        else:
            kaynak, m, anahtar = ref, dict((x, x) for x in gereken), list(kimlik_y)
        c = lambda kolon: m.get(kolon, kolon)                                                # noqa: E731
        zaman_govde = None
        gunlu = False
        if zaman and donemli:
            zaman_govde = {"kolon": c(zaman), "bicim": zg["bicim"], "referans": dict(self.referans)}
            gunlu = zg["bicim"] in D.GUN_BICIMLERI
        elif zaman:
            tarih = BO.referans_tarihi({"takvim": {"son": zg.get("son"), "duzey": "ay" if zg["bicim"] == "yyyymm" else "gün"}})
            self.ek = {"referans_son": zg.get("son") or "?"}
            if tarih is not None:
                zaman_govde = {"kolon": c(zaman), "bicim": zg["bicim"], "referans": {"tur": "sabit", "tarih": tarih.isoformat()}}
                gunlu = zg["bicim"] in D.GUN_BICIMLERI
        saat = list(k.get("saat") or []) if zaman_govde and (zg.get("saatli") or k.get("saat_zorla")) and zg.get("bicim") == "tarih" and k["sinif"] != "varlik" else []
        gun = list(k.get("gun") or []) if zaman_govde and gunlu else []
        ay = list(k.get("ay") or []) if zaman_govde and (self.plan["donem"]["duzey"] != "gun" or zg.get("bicim") == "yyyymm") else []
        gecmis = bool(k.get("gecmis")) and bool(zaman_govde) and donemli
        if zaman_govde and not (saat or gun or ay or gecmis):
            zaman_govde = None
        if donemli and not zaman_govde:
            # donemli baz tabloda tarihli tablo PENCERESIZ ozetlenmez: kimligin butun gecmisi (gelecek dahil) her doneme yazilirdi
            raise AdimHatasi("olay tarihi «%s» için dönemin referansına göre kurulabilen bir pencere yok" % zaman)
        pencere = lambda s, g_, a, tum=True: dict(zaman_govde, saat_pencereler=s, gun_pencereler=g_, pencereler=a, **({"gecmis": True} if gecmis and tum else {})) if zaman_govde else None      # noqa: E731
        cikti = []
        es = [[a, a] for a in anahtar] if donemli else [[a, y] for a, y in zip(self.kimlik, kimlik_y)]
        # ---- GENEL: suzgecsiz olculer ----
        genel = []
        if zaman_govde and gunlu:
            genel += [{"islev": "gun"}, {"islev": "son"}, {"islev": "ilk"}]
        if zaman_govde and ay:
            genel.append({"islev": "ay"})
        for o in olculer:
            genel += [{"kolon": c(o), "islev": i} for i in ("ortalama", "enk", "enb", "std")]
        if olculer and zaman_govde and gunlu:
            genel.append({"kolon": c(olculer[0]), "islev": "sonuncu"})
        karsi = k.get("karsi") if k.get("karsi") in (k.get("alt_kimlikler") or []) else ""
        genel += [{"kolon": c(a), "islev": "tekil"} for a in k.get("alt_kimlikler") or [] if a != karsi]
        if karsi:
            genel += [{"islev": "kt_say"}, {"islev": "kt_enb"}, {"islev": "kt_tekrar"}]
        if sure_ad:
            genel += [{"kolon": c(sure_ad), "islev": "ortalama"}, {"kolon": c(sure_ad), "islev": "enk"}] if sure_ad not in [c(o) for o in olculer] else []
        if genel:
            r, _c = self.ekle({"tip": "ozetle", "ad": on + "_GENEL", "kaynak": kaynak, "anahtar": anahtar, "olculer": genel,
                               "tarif": dict({"on_ek": on}, **({"karsi": {"kolon": c(karsi)}} if karsi else {})),
                               "zaman": pencere(saat, gun, ay)}, k.get("gerekce") or "«%s» tablosunun süzgeçsiz ölçüleri." % gorunen)
            cikti.append((r, es))
        # ---- KIRILIM: satir sayisi ve toplamlar, her suzgec boyutu tek basina ----
        boyutlar, kodlar = [], set()
        for d in dilimler:
            kk = _kod(d["kolon"], set(), 3)
            dl = []
            for v in d["degerler"]:
                kod = re.sub(r"[^A-Z0-9]", "", str(v).translate(D._TR).upper())[:8] or "D"
                if kod in kodlar or kod[0].isdigit():
                    kod = (kk + kod)[:8]
                kodlar.add(kod)
                dl.append({"degerler": [v], "kod": kod})
            boyutlar.append({"tur": "deger", "kolon": c(dilim_kolon(d)), "tip": d["tip"], "ad": d["kolon"], "dilimler": dl})
        if olculer and k.get("sayi_dilim"):
            boyutlar.append({"tur": "aralik", "kolon": c(olculer[0]), "ad": "%s büyüklüğü" % olculer[0], "dilimler": [dict(x) for x in k["sayi_dilim"]]})
        for x in konular:
            dl = []
            for tm in x["temalar"]:
                kod = re.sub(r"[^A-Z0-9]", "", str(tm["ad"]).translate(D._TR).upper())[:8] or "KONU"
                if kod in kodlar or kod[0].isdigit():
                    kod = ("K" + kod)[:8]
                kodlar.add(kod)
                dl.append(dict({"sozcukler": list(tm["sozcukler"]), "kod": kod, "etiket": "%s konulu" % str(tm["ad"]).lower()},
                               **({"haric": list(tm["haric"])} if tm.get("haric") else {})))
            boyutlar.append({"tur": "icerir", "kolon": c(x["kolon"]), "ad": x["kolon"], "dilimler": dl})
        if saat:
            boyutlar.append({"tur": "saat", "kolon": c(zaman), "ad": "Günün saati",
                             "dilimler": [{"bas": b, "bit": e, "kod": kod, "etiket": etiket} for b, e, kod, etiket in BO.SAAT_DILIMLERI.values()]})
        if zaman_govde and gunlu and k["sinif"] != "varlik":
            boyutlar.append({"tur": "haftasonu"})
        if sure_ad and sira["sure"] == "dakika":
            boyutlar.append({"tur": "aralik", "kolon": c(sure_ad), "ad": "Hemen ardından",
                             "dilimler": [{"ust": HIZLI_DK, "kod": "HIZLI", "etiket": "bir önceki işlemden sonraki %d dakika içinde yapılan" % HIZLI_DK}]})
        kirilim = [{"islev": "adet"}] + [{"kolon": c(o), "islev": "toplam"} for o in olculer]
        r, _c = self.ekle({"tip": "ozetle", "ad": on + "_KIRILIM", "kaynak": kaynak, "anahtar": anahtar, "olculer": kirilim,
                           "tarif": {"on_ek": on, "boyutlar": boyutlar, "capraz": 1}, "zaman": pencere(saat, gun, ay)},
                          "«%s» tablosunun satır sayısı ve toplamları; her süzgeç boyutu tek başına." % gorunen)
        cikti.append((r, es))
        # ---- SIRALI: «once X sonra Y» ----
        if onceki_ad and sira.get("degerler") and zaman_govde:
            tip = sira.get("tip") or ("sayı" if t["kolonlar"][sira["kolon"]]["asil_tur"] == "sayısal" else "metin")
            kod = lambda v, on_: (on_ + re.sub(r"[^A-Z0-9]", "", str(v).translate(D._TR).upper()))[:8]      # noqa: E731
            sb = [{"tur": "deger", "kolon": c(onceki_ad), "tip": tip, "ad": "Bir önceki işlem", "zorunlu": True,
                   "dilimler": [{"degerler": [v], "kod": kod(v, "O"), "etiket": "bir önceki işlemi %s = %s olan" % (sira["kolon"], v)} for v in sira["degerler"]]},
                  {"tur": "deger", "kolon": c(sira["kolon"]), "tip": tip, "ad": sira["kolon"],
                   "dilimler": [{"degerler": [v], "kod": kod(v, "S")} for v in sira["degerler"]]}]
            r, _c = self.ekle({"tip": "ozetle", "ad": on + "_SIRALI", "kaynak": kaynak, "anahtar": anahtar, "olculer": [{"islev": "adet"}],
                               "tarif": {"on_ek": on, "boyutlar": sb, "capraz": 2}, "zaman": pencere(saat[-1:], gun[-2:], ay[:2], False)},
                              "«Önce X sonra Y»: bir önceki işlemin %s değeri ile bu işlemin %s değeri birlikte sayılır (sıra önemlidir)." % (sira["kolon"], sira["kolon"]))
            cikti.append((r, es))
        if zaman:
            self.akis_kaynak[k["tablo"]] = (akis_ref, list(kimlik_y), zaman)
        return cikti

    def akis(self, parca_sayisi=0):
        """TABLOLAR ARASI OLAY AKISI (bkz. AKIS_KOLONU). Doner: [(ozet ref, anahtar eslesmesi)]. Plandaki akis kaydi DERLENEN
        uyelerle guncellenir (plana alinamayan tablo akistan duser; ikiden az tablo kalirsa akis kurulmaz)."""
        ak, T = self.plan.get("akis"), self.T
        if not ak:
            return []
        uye = [x for x in ak.get("tablolar") or [] if x in self.akis_kaynak]
        if len(uye) < 2:
            raise AdimHatasi("akıştaki tablolardan en az ikisi plana alınabilmeliydi")
        # adim siniri: alt alta eklemeler + sira + izgarayla birlesme + iki ozet + son birlestirmeler (parca basina bir adim)
        if len(B._adimlar(self.kopya)) + len(uye) + 3 + parca_sayisi + 2 > B.ADIM_EN_COK:
            raise AdimHatasi("sayfanın adım sınırına (%d) sığmıyor" % B.ADIM_EN_COK)
        ak = self.plan["akis"] = dict(ak, tablolar=uye)
        P = dict((k["tablo"], k) for k in self.plan["tablolar"])
        ref, kim0, z0 = self.akis_kaynak[uye[0]]
        zgler = [T[x]["kolonlar"][self.akis_kaynak[x][2]] for x in uye]
        zb = zgler[0]["bicim"]
        kaynak_ad = AKIS_KOLONU             # (ilk tablonun HICBIR kolonuyla cakismaz)
        dolu = set(x.upper() for x in B.ref_kolonlari(self.kopya, ref, len(B._adimlar(self.kopya))))
        while kaynak_ad.upper() in dolu:
            kaynak_ad = "A" + kaynak_ad[:29]
        adlar = ", ".join(T[x]["gorunen"] for x in uye)
        for i, x in enumerate(uye[1:]):
            r, kim, z = self.akis_kaynak[x]
            ref, _c = self.ekle({"tip": "birlestir", "ad": "AKIS" if i == len(uye) - 2 else "AKIS_%d" % (i + 1), "sol": ref, "sag": r, "tur": "altalta",
                                 "anahtar": [[a, b] for a, b in zip(kim0, kim)] + [[z0, z]],
                                 "etiket": {"ad": kaynak_ad, "sol": ak["etiket"][uye[0]] if i == 0 else "", "sag": ak["etiket"][x]}},
                                "Tablolar arası olay akışı: %s tablolarının olayları alt alta eklenir (kimlik, olay tarihi ve olayın geldiği tablo)." % adlar)
        saatli = zb == "tarih" and all(z.get("saatli") for z in zgler)
        sure_ad, onceki_ad = "OLAYLAR_ARASI_%s" % ("DK" if saatli else "GUN"), "ONCEKI_TABLO"
        ortak = {"anahtar": list(kim0), "zaman": z0, "bicim": zb, "sira": [kaynak_ad]}
        ref, _c = self.ekle({"tip": "duzelt", "ad": "AKIS_SIRA", "kaynak": ref, "turet": [dict(ortak, ad=sure_ad, tur="sure", birim="dakika" if saatli else "gun"),
                                                                                         dict(ortak, ad=onceki_ad, tur="onceki", kolon=kaynak_ad)]},
                            "Kimliğin BÜTÜN tablolardaki olayları tek zaman sırasına dizilir: bir önceki olayın hangi tablodan geldiği ve aradan geçen süre.")
        if not saatli:
            self.notlar.append("Tablolar arası olay akışında (%s) olay tarihi saat taşımayan tablo var: aynı gün içindeki olayların sırası bilinemez "
                               "(aynı günün olayları tablo adına göre sıralanır); «önce A sonra B» sayıları gün düzeyinde yorumlanmalıdır." % adlar)
        gereken = [z0, kaynak_ad, onceki_ad, sure_ad]
        k0 = P[uye[0]]
        if self.donem:
            kaynak, m = self._referansli(ref, kim0, gereken, "AKIS_DONEMLI", "", "Her kimlik × dönem satırına kimliğin bütün tablolardaki olayları eklenir; pencereler dönemin referansına göre süzülür.")
            anahtar = self.kimlik + [self.donem]
            zaman_govde = {"bicim": zb, "referans": dict(self.referans)}
            es = [[a, a] for a in anahtar]
        else:
            kaynak, m, anahtar = ref, {}, list(kim0)
            tarih = BO.referans_tarihi({"takvim": {"son": max([z.get("son") for z in zgler if z.get("son")] or [None]), "duzey": "gün"}})
            if tarih is None:
                raise AdimHatasi("olayların son tarihi bilinmiyor")
            self.ek = {"referans_son": max([z.get("son") for z in zgler if z.get("son")] or ["?"])}     # (adim metninde yazan «en son tarih»)
            zaman_govde = {"bicim": zb, "referans": {"tur": "sabit", "tarih": tarih.isoformat()}}
            es = [[a, y] for a, y in zip(self.kimlik, kim0)]
        c = lambda kolon: m.get(kolon, kolon)                                                # noqa: E731
        zaman_govde["kolon"] = c(z0)
        saat = list(k0.get("saat") or []) if saatli else []
        gun = list(k0.get("gun") or [])
        ay = list(k0.get("ay") or []) if self.plan["donem"]["duzey"] != "gun" else []
        if not (saat or gun or ay):
            raise AdimHatasi("ortak pencere yok")
        pencere = lambda s, g_, a: dict(zaman_govde, saat_pencereler=s, gun_pencereler=g_, pencereler=a)      # noqa: E731
        on = _kod("AKIS", set(k["on_ek"] for k in self.plan["tablolar"]))
        kapsam = "%s tablolarının olayları birlikte, tek zaman sırasında%s" % (adlar, "" if saatli else "; aynı günün olayları tablo adına göre sıralanır")
        r1, _c = self.ekle({"tip": "ozetle", "ad": "AKIS_GENEL", "kaynak": kaynak, "anahtar": anahtar,
                            "olculer": [{"islev": "gun"}, {"kolon": c(kaynak_ad), "islev": "tekil"}, {"kolon": c(sure_ad), "islev": "ortalama"}, {"kolon": c(sure_ad), "islev": "enk"}],
                            "tarif": {"on_ek": on, "kapsam": kapsam}, "zaman": pencere(saat, gun, ay)},
                           "Tablolar arası: herhangi bir tabloda hareket olan gün sayısı, kaç farklı tabloda hareket olduğu ve (tablo ayırmadan) olaylar arası süre.")
        kodlar = {}
        def kod(tablo, on_):
            v = ak["etiket"][tablo]
            aday = (on_ + re.sub(r"[^A-Z0-9]", "", v))[:6]          # (dilim kodu en cok 6 karakter)
            if aday in kodlar.values():
                aday = "%s%d" % (on_, uye.index(tablo) + 1)
            kodlar[(tablo, on_)] = aday
            return aday
        sb = [{"tur": "deger", "kolon": c(onceki_ad), "tip": "metin", "ad": "Bir önceki olayın tablosu", "zorunlu": True,
               "dilimler": [{"degerler": [ak["etiket"][x]], "kod": kod(x, "O"), "etiket": "bir önceki olayı «%s» tablosunda olan" % T[x]["gorunen"]} for x in uye]},
              {"tur": "deger", "kolon": c(kaynak_ad), "tip": "metin", "ad": "Olayın tablosu",
               "dilimler": [{"degerler": [ak["etiket"][x]], "kod": kod(x, "S"), "etiket": "«%s» tablosundaki" % T[x]["gorunen"]} for x in uye]}]
        if saatli and self.plan["genislik"] != "dar":
            sb.append({"tur": "aralik", "kolon": c(sure_ad), "ad": "Hemen ardından",
                       "dilimler": [{"ust": HIZLI_DK, "kod": "HIZLI", "etiket": "bir önceki olaydan sonraki %d dakika içinde olan" % HIZLI_DK}]})
        r2, _c = self.ekle({"tip": "ozetle", "ad": "AKIS_SIRALI", "kaynak": kaynak, "anahtar": anahtar, "olculer": [{"islev": "adet"}],
                            "tarif": {"on_ek": on, "boyutlar": sb, "capraz": len(sb), "kapsam": kapsam}, "zaman": pencere(saat[-1:], gun[-2:], ay[:2])},
                           "Tablolar arası «önce A sonra B»: bir önceki olayın tablosu ile bu olayın tablosu birlikte sayılır (sıra önemlidir).")
        return [(r1, es), (r2, es)]

    def kimlik_tablosu(self, k):
        """Kimlik tablosu: kolonlari aynen tasinir; tarih kolonlarindan «kac gun once»."""
        t = self.T[k["tablo"]]
        on = k["on_ek"]
        self._tip_denetle(t)
        kimlik_y = [t["kimlik_es"][a] for a in self.plan["kimlik"]]
        cikti = []
        tasinan = [x for x in k.get("kolonlar") or [] if x not in kimlik_y]
        if tasinan:
            r = self._tekillestir(t, kimlik_y, tasinan, on + "_BILGI", "«%s» tablosunun taşınan kolonları (kimlik başına tek satır)." % t["gorunen"])
            cikti.append((r, [[a, y] for a, y in zip(self.kimlik, kimlik_y)]))
        tarihler = [x for x in k.get("tarihler") or [] if x in tasinan] if (self.donem and self.referans) else []
        if tarihler:
            tr = self._tekillestir(t, kimlik_y, tarihler, on + "_TARIH", "«%s» tablosunun tarih kolonları (kimlik başına tek satır)." % t["gorunen"])
            kaynak, m = self._referansli(tr, kimlik_y, tarihler, on + "_TARIH_DONEMLI", t["gorunen"])
            kodlar = set()
            for x in tarihler:
                zg = t["kolonlar"][x]
                r, _c = self.ekle({"tip": "ozetle", "ad": "%s_%s_GUN" % (on, _kod(x, kodlar, 4)), "kaynak": kaynak, "anahtar": self.kimlik + [self.donem], "olculer": [{"islev": "son"}],
                                   "tarif": {"on_ek": (on + _kod(x, set(), 3))[:6]},
                                   "zaman": {"kolon": m.get(x, x), "bicim": zg["bicim"], "referans": dict(self.referans), "gecmis": True}},
                                  "%s tarihinin dönemin referansından kaç gün önce olduğu (referanstan sonraki tarih sayılmaz)." % x)
                cikti.append((r, [[a, a] for a in self.kimlik + [self.donem]]))
        return cikti

    def derle(self):
        self.izgara()
        parcalar = []
        for k in self.plan["tablolar"]:
            if k.get("haric") or k["sinif"] not in OZETLENEN + ("kimlik",):
                continue
            n = len(self.kayitlar)
            try:
                parcalar += self.kimlik_tablosu(k) if k["sinif"] == "kimlik" else self.ozetlenen(k)
            except AdimHatasi as e:
                self.geri_al(n)
                self.notlar.append("«%s» tablosu plana alınamadı: %s" % (self.T[k["tablo"]]["gorunen"], str(e)[:300]))
        n = len(self.kayitlar)
        try:
            parcalar += self.akis(len(parcalar))
        except (AdimHatasi, _CokAdim) as e:
            self.geri_al(n)
            self.plan["akis"] = None            # (plan metni kurulmayan akisi duyurmasin)
            self.notlar.append("Tablolar arası olay akışı kurulamadı: %s." % (str(e)[:300].rstrip(".") or "sayfanın adım sınırına (%d) sığmıyor" % B.ADIM_EN_COK))
        if not parcalar:
            raise AdimHatasi("Plandan hiçbir değişken çıkmadı: tabloların rollerini ve kolon özetlerini kontrol edin. %s" % " ".join(self.notlar))
        # SON: DONEMLI parcalar (anahtari izgaranin butun anahtarlari; her biri izgaranin HER satirini bir kez tasir) once kendi
        # aralarinda IKISER IKISER birlesir (sorgu derinligi parca sayisinin logaritmasi kadar artar; ic ice uzun zincir olmaz).
        # Sonra izgaraya (gozlem tablosuna) once kimlik duzeyindeki parcalar, en son donemli parcalarin birlesimi eklenir.
        tam = self.kimlik + ([self.donem] if self.donem else [])
        donemli = [(r, es) for r, es in parcalar if [x[0] for x in es] == tam and [x[1] for x in es] == tam and self.donem]
        kimlikli = [(r, es) for r, es in parcalar if (r, es) not in donemli]
        n = 0
        while len(donemli) > 1:
            yeni = []
            for i in range(0, len(donemli) - 1, 2):
                n += 1
                r, _c = self.ekle({"tip": "birlestir", "ad": "PARCA_%d" % n, "sol": donemli[i][0], "sag": donemli[i + 1][0], "tur": "sol", "anahtar": donemli[i][1], "kolonlar": None},
                                  "Aynı kimlik × dönem anahtarını taşıyan iki değişken grubu yan yana gelir.")
                yeni.append((r, donemli[i][1]))
            if len(donemli) % 2:
                yeni.append(donemli[-1])
            donemli = yeni
        sirali = kimlikli + donemli
        baz = self.izg
        for i, (r, es) in enumerate(sirali):
            son = i == len(sirali) - 1
            baz, _c = self.ekle({"tip": "birlestir", "ad": "BAZ_TABLO" if son else "BAZ_%d" % (i + 1), "sol": baz, "sag": r, "tur": "sol", "anahtar": es, "kolonlar": None},
                                "Baz tablo: bütün parçalar kimlik × dönem anahtarıyla birleşti." if son else "Kimlik düzeyindeki bilgiler baz tablonun satırlarına eklenir.")
        return self.kayitlar


class _CokAdim(Exception):
    """Derleme sirasinda sayfanin adim siniri doldu (bir tablonun atlanmasiyla gecistirilmez: plan butun olarak kurulamaz)."""


def derle(veri, g, plan):
    """Plan -> oneri adimlari. Doner: (adim kayitlari, notlar)."""
    d = _Derleyici(veri, g, plan)
    return d.derle(), d.notlar


DERINLIK_UYARI = 28                 # sorgu bundan derin ic iceyse not dusulur (SQL Server en cok 32 duzey alt sorguya izin verir)


def derinlik(adimlar):
    """Derlenen adimlarin SORGU derinligi (ic ice alt sorgu duzeyi; yaklasik): tablo 0; birlestirme girdilerinin en derini + 1;
    duzeltme + 2 (anahtarli tekillestirmede + 3); ozetleme + 2."""
    d = {}
    for a in adimlar:
        g = a["govde"]
        alt = lambda r: d.get(r.get("id"), 0) if r.get("tur") == "adim" else 0          # noqa: E731
        if g["tip"] == "birlestir":
            d["o%d" % a["no"]] = 1 + max(alt(g["sol"]), alt(g["sag"]))
        elif g["tip"] == "duzelt":
            d["o%d" % a["no"]] = (3 if (g.get("tekil") or {}).get("anahtar") else 2) + alt(g["kaynak"])
        else:
            d["o%d" % a["no"]] = 2 + alt(g["kaynak"])
    return max(d.values()) if d else 0


def _sinir(veri):
    """Planin toplam degisken siniri (Oracle tablosunda en cok 1000 kolon olur)."""
    try:
        from fe_agent import sunucu_tablo
        for ad in ks.calisilan_tablolar(veri):
            if sunucu_tablo.sunucu_mu(ad):
                tip = sunucu_tablo._tip(sunucu_tablo.ad_coz(ad)[0])
                if tip in ("Oracle",) + tuple(D._UST):          # Oracle 1000, SQL Server / Synapse 1024 kolon
                    return DEGISKEN_EN_COK_ORACLE
                if tip == "PostgreSQL":                         # PostgreSQL 1600 kolon
                    return 1500
    except Exception:           # pylint: disable=broad-except
        pass
    return DEGISKEN_EN_COK


def kur(klasor, veri, ham=None, notlar_metni=""):
    """Plani kurar ve derler. ham: dil modelinin secimleri (yoksa kodun plani). Genislik, degisken siniri asilmayacak
    bicimde daraltilir (kullanici / dil modeli genisligi ACIKCA sectiyse dokunulmaz). Doner: {"plan", "adimlar", "notlar",
    "red", "gercek", "degisken"}."""
    # KURAL: kullanici secmediyse tablonun bir bolumunden degisken karari verilmez. Plan kolon ozetine dayanir; olculeri hizli
    # taramadan gelen kolonu olan tabloyla plan KURULMAZ (kullanici o tabloda «Hızlı Taramayla Kur» dediyse kurulur).
    from fe_agent import ozet_aday
    bolum = [(ks.gorunen_ad(ad).split(".")[-1], len(ozet_aday.ozet_bolum(t_))) for ad, t_ in ((a_, (veri.get("tablo") or {}).get(a_)) for a_ in veri.get("tablolar") or [])
             if isinstance(t_, dict) and ozet_aday.ozet_bolum(t_)]
    if bolum:
        raise AdimHatasi("Plan kurulmadı: %s. Bu tablolarda kolon özetini tamamlayın (Genel Bakış: «Tamamını Tara»)."
                         % "; ".join("%s tablosunda %d kolonun ölçüleri hızlı taramadan" % b for b in bolum))
    g = gercekler(klasor, veri)
    sinir = _sinir(veri)
    ham = ham if isinstance(ham, dict) else None
    secili = ham["genislik"] if ham and isinstance(ham.get("genislik"), str) and ham["genislik"] in GENISLIK else None
    def dene(genislik, akissiz=False):
        plan = kod_plani(g, {"genislik": genislik, "duzey": ((ham or {}).get("donem") or {}).get("duzey") if isinstance((ham or {}).get("donem"), dict) else None})
        red = []
        if ham:
            plan, red = plan_birlestir(g, plan, dict(ham, genislik=genislik, **({"akis": False} if akissiz else {})), notlar_metni)
        elif akissiz:
            plan["akis"] = None
        try:
            adimlar, notlar = derle(veri, g, plan)
        except _CokAdim:
            raise AdimHatasi("Plan, sayfadaki %d adımla birlikte en çok adım sayısını (%d) aşıyor. Önce kullanılmayan eski adımları silin ya da tablo sayısını azaltın "
                             "(ör. bazı tabloları plandan çıkarmasını dil modeline yazın)." % (len(B._adimlar(veri)), B.ADIM_EN_COK))
        degisken = sum(a_["degisken"] for a_ in adimlar)
        # baz tablonun KOLON sayisi: uretilen degiskenler + tasinan kolonlar (veritabaninin kolon siniri bununla karsilastirilir)
        T_ = g["tablolar"]
        tasinan = sum(len(k.get("kolonlar") or []) for k in plan["tablolar"] if k["sinif"] == "kimlik" and not k.get("haric")) \
            + (len(T_[plan["izgara"]["tablo"]]["sira"]) if plan["izgara"]["tur"] == "tablo" else len(plan["kimlik"]) + 1)
        return {"plan": plan, "adimlar": adimlar, "notlar": list(plan["notlar"]) + notlar, "red": red, "gercek": g, "degisken": degisken, "sinir": sinir, "kolon": degisken + tasinan}
    son = None
    for genislik in ([secili] if secili else GENISLIK_SIRASI):
        son = dene(genislik)
        if son["kolon"] <= sinir:
            break
    # en dar duzeyde de sinir asiliyorsa ONCE tablolar arasi olay akisi cikarilir (tablolarin kendi degiskenleri kalir)
    if son["kolon"] > sinir and son["plan"].get("akis") and not isinstance((ham or {}).get("akis"), (list, tuple)):
        akissiz = dene(son["plan"]["genislik"], True)
        if akissiz["kolon"] <= sinir:
            akissiz["notlar"].append("Kolon sınırına (%d) sığması için tablolar arası olay akışı plandan çıkarıldı." % sinir)
            son = akissiz
    son["derinlik"] = derinlik(son["adimlar"])
    if son["derinlik"] > DERINLIK_UYARI:
        son["notlar"].append("Sorgu yaklaşık %d düzey iç içe kuruluyor; SQL Server en çok 32 düzey alt sorguya izin verir. Tablo sayısını azaltın ya da "
                             "tabloları önce ayrı veri seti olarak hazırlayıp planı onlarla kurun." % son["derinlik"])
    if son["kolon"] > sinir:
        son["notlar"].append("Plan %d değişken üretiyor (taşınan kolonlarla %d kolon); önerilen sınır %d. Pencereleri ya da süzgeç boyutlarını azaltmayı düşünün."
                             % (son["degisken"], son["kolon"], sinir))
    return son


# ===========================================================================
# METINLER: plan ozeti (ekrana ve dil modeline)
# ===========================================================================
def plan_metni(g, plan, degisken=None):
    """Planin duz Turkce ozeti (KODLA)."""
    T = g["tablolar"]
    iz, d = plan["izgara"], plan["donem"]
    gt = T[iz["tablo"]]["gorunen"]
    satir = {"tablo": "«%s» tablosunun satırları (gözlem tablosu)" % gt, "olan": "«%s» tablosunda işlemi olan her kimlik × dönem" % gt,
             "tam": "«%s» tablosundaki her kimlik × «%s» tablosunda görülen her dönem" % (T[iz.get("kimlik_tablo") or iz["tablo"]]["gorunen"], gt),
             "kimlik": "«%s» tablosundaki her kimlik (dönem yok)" % gt}[iz["tur"]]
    parca = ["Baz tablonun satırı: %s. Kimlik: %s." % (satir, ", ".join(plan["kimlik"]))]
    if d["duzey"] != "yok":
        parca.append("Dönem: %s; pencereler %s." % ("aylık" if d["duzey"] == "ay" else "günlük",
                                                   "dönemin bitimine kadar sayılır (dönem dahil)" if d["dahil"] else "dönemin başından önce sayılır (dönem hariç)"))
    for k in plan["tablolar"]:
        t = T[k["tablo"]]
        if k.get("haric"):
            parca.append("%s: plana alınmadı." % t["gorunen"])
            continue
        ek = []
        if k["sinif"] in OZETLENEN:
            if k.get("kopru"):
                ek.append("kimlik «%s» tablosundan gelir" % T[k["kopru"]["tablo"]]["gorunen"])
            if k.get("zaman"):
                pen = [("son %s saat" % ", ".join(str(x) for x in k["saat"])) if k["saat"] else "", ("son %s gün" % ", ".join(str(x) for x in k["gun"])) if k["gun"] else "",
                       ("son %s ay" % ", ".join(str(x) for x in k["ay"])) if k["ay"] else "", "bütün geçmiş" if k.get("gecmis") else ""]
                ek.append("olay tarihi %s; %s" % (k["zaman"], "; ".join(x for x in pen if x)))
            if k.get("olcu_kolonlari"):
                ek.append("ölçülen: %s" % ", ".join(k["olcu_kolonlari"]))
            if k.get("dilimler"):
                ek.append("ayrı sayılan: %s" % "; ".join("%s (%s)" % (x["kolon"], ", ".join(x["degerler"])) for x in k["dilimler"]))
            if (k.get("sira") or {}).get("kolon"):
                ek.append("«önce X sonra Y»: %s" % k["sira"]["kolon"])
            if k.get("sayi_dilim") and k.get("olcu_kolonlari"):
                ek.append("%s dilimleri: %s" % (k["olcu_kolonlari"][0], ", ".join(x["kod"].lower() for x in k["sayi_dilim"])))
            if k.get("konular"):
                ek.append("konular: %s" % "; ".join("%s (%s)" % (x["kolon"], ", ".join(tm["ad"] for tm in x["temalar"])) for x in k["konular"]))
            if k.get("karsi"):
                ek.append("karşı taraf: %s" % k["karsi"])
            for z in k.get("zengin") or []:
                ek.append("«%s» tablosundan %s eklenir" % (T[z["tablo"]]["gorunen"], ", ".join(z["kolonlar"])))
        elif k["sinif"] == "kimlik":
            ek.append("taşınan %d kolon" % len(k.get("kolonlar") or []))
            if k.get("tarihler"):
                ek.append("kaç gün önce: %s" % ", ".join(k["tarihler"]))
        parca.append("%s (%s)%s" % (t["gorunen"], SINIFLAR[k["sinif"]], (": " + "; ".join(ek) + ".") if ek else "."))
    if plan.get("akis"):
        parca.append("Tablolar arası olay akışı (%s): önce hangi tabloda sonra hangi tabloda işlem yapıldığı, kaç farklı tabloda hareket olduğu, hareket olan gün sayısı."
                     % ", ".join(T[x]["gorunen"] for x in plan["akis"]["tablolar"]))
    if degisken is not None:
        parca.append("Toplam %d değişken." % degisken)
    return " ".join(parca)


def bilgi_metni(g, plan):
    """Dil modeline giden: tablolarin KODLA olculen sinifi, baglantilari ve KODUN PLANI (JSON)."""
    import json
    T = g["tablolar"]
    satirlar = ["KİMLİK KOLONU: %s" % ", ".join(g["kimlik"])]
    for t in T.values():
        satirlar.append("TABLO %s | sınıf (kodla): %s | satır: %d%s%s" % (t["gorunen"], SINIFLAR[t["sinif"]], t["satir"], (" | olay tarihi adayı: %s" % t["zaman"]) if t["zaman"] else "",
                                                                        (" | kimlik «%s» tablosundan %s üzerinden gelir" % (T[t["kopru"]["tablo"]]["gorunen"], t["kopru"]["anahtar"][0][0])) if t["kopru"] else ""))
    for i in g["iliskiler"]:
        satirlar.append("BAĞLANTI: %s.%s = %s.%s (sağdaki tabloda tekil)" % (T[i["tablo"]]["gorunen"], i["anahtar"][0][0], T[i["kod_tablo"]]["gorunen"], i["anahtar"][0][1]))
    sade = {"donem": plan["donem"], "izgara": dict(plan["izgara"], tablo=T[plan["izgara"]["tablo"]]["gorunen"]), "genislik": plan["genislik"], "tablolar": []}
    for k in plan["tablolar"]:
        if k["sinif"] not in OZETLENEN + ("kimlik",):
            continue
        x = {"tablo": T[k["tablo"]]["gorunen"], "sinif": k["sinif"]}
        for alan_ in ("zaman", "olcu_kolonlari", "alt_kimlikler", "saat", "gun", "ay", "gecmis", "kolonlar"):
            if k.get(alan_):
                x[alan_] = k[alan_]
        if k.get("dilimler"):
            x["dilimler"] = [{"kolon": d["kolon"], "degerler": d["degerler"]} for d in k["dilimler"]]
        if k.get("sira"):
            x["sira"] = {"kolon": k["sira"]["kolon"], "degerler": k["sira"]["degerler"]}
        sade["tablolar"].append(x)
    if plan.get("akis"):
        sade["akis"] = [T[x]["gorunen"] for x in plan["akis"]["tablolar"]]
    return "\n".join(satirlar) + "\n\nKODUN PLANI (JSON):\n" + json.dumps(sade, ensure_ascii=False)


# ===========================================================================
# ISLEMLER
# ===========================================================================
def yaz(durum, not_metni="", kip="kod"):
    """Plani kurar, derler ve ONERI olarak kaydeder (baz_oneri ile ayni kayit; adimlar oradan eklenir). kip "llm": dil modeli
    kodun planini okuyup secimleri degistirir; secimleri dogrulanamazsa bir kez duzelttirilir; dil modeli hic yazamazsa
    KODUN PLANI kalir (nedeni yorumda)."""
    klasor = ks._klasor(durum)
    not_metni = re.sub(r"[ \t]+", " ", str(not_metni or "")).strip()[:BO.NOT_EN_UZUN]

    def not_ekle(veri):
        if not ks.calisilan_tablolar(veri):
            raise AdimHatasi("Önce en az bir tablo ekleyin.")
        kayit = veri.setdefault("baz_oneri", {})
        if not_metni:
            notlar = kayit.setdefault("notlar", [])
            if not notlar or notlar[-1] != not_metni:
                notlar.append(not_metni)
            del notlar[:-BO.NOT_EN_COK]
    ks._guncelle(klasor, not_ekle)
    veri = ks._oku(klasor)
    for ad_ in ks.calisilan_tablolar(veri):
        ks.ozet_gecerli_iste((veri.get("tablo") or {}).get(ad_), ad_)
    notlar = list((veri.get("baz_oneri") or {}).get("notlar") or [])
    notlar_metni = "\n".join(notlar)
    sonuc = kur(klasor, veri)
    yorum_ek, sorular, llm_yorum, kaynak_kip = [], [], "", "kod"
    if kip == "llm":
        from fe_agent import llm as llm_mod
        g = sonuc["gercek"]
        tablolar_metni = BO.bilgi_metni(klasor, veri)
        plan_bilgi = bilgi_metni(g, sonuc["plan"])
        secenek = "saat: %s; gün: %s; ay: %s" % tuple(", ".join(str(x) for x in s) for s in (SAAT_SECENEK, GUN_SECENEK, AY_SECENEK))
        ham, hata = llm_mod.baz_plan_oner(tablolar_metni, plan_bilgi, notlar, BO._onceki_metni((veri.get("baz_oneri") or {}).get("oneri")), secenek)
        kaynak_metin = "\n".join([tablolar_metni, plan_bilgi, secenek, notlar_metni])

        def gerekce_temizle(h):
            """Dil modelinin gerekcelerinde, ona verilmeyen bir sayi iceren cumle ATILIR (adimlara yazilmadan once)."""
            for x_ in _liste(h.get("tablolar")):
                if isinstance(x_, dict) and x_.get("gerekce"):
                    x_["gerekce"] = BO._temiz(x_["gerekce"], kaynak_metin, BO.GEREKCE_EN_UZUN)
            return h
        if isinstance(ham, dict):
            try:
                ham = gerekce_temizle(ham)
                aday = kur(klasor, veri, ham, notlar_metni)
                if aday["red"]:         # CIFT DIKIS: gecmeyen secimler dil modeline geri verilir, bir kez duzelttirilir
                    ham2, _h = llm_mod.baz_plan_oner(tablolar_metni, plan_bilgi, notlar, "", secenek, duzelt=aday["red"], onceki_cevap=ham)
                    if isinstance(ham2, dict):
                        try:                    # (ikinci tur kurulamazsa ilk turun gecerli plani KALIR)
                            aday2 = kur(klasor, veri, gerekce_temizle(ham2), notlar_metni)
                            if len(aday2["red"]) < len(aday["red"]):
                                aday, ham = aday2, ham2
                        except Exception:       # pylint: disable=broad-except
                            pass
                sonuc, kaynak_kip = aday, "llm"
                llm_yorum = BO._temiz(ham.get("yorum"), kaynak_metin, BO.YORUM_EN_UZUN)
                sorular = [s for s in (BO._temiz(s, kaynak_metin, BO.SORU_EN_UZUN) for s in _liste(ham.get("sorular"))[:BO.SORU_EN_COK]) if s]
            except AdimHatasi as e:
                yorum_ek.append("Dil modelinin seçimleriyle plan kurulamadı (%s); kodun planı gösteriliyor." % str(e)[:200])
            except Exception as e:      # pylint: disable=broad-except
                # dil modelinin cevabi beklenmeyen bir bicimdeyse (her alan dogrulanir; yine de) kodun plani kalir
                yorum_ek.append("Dil modelinin cevabı işlenemedi (%s); kodun planı gösteriliyor." % type(e).__name__)
        else:
            yorum_ek.append("Dil modeli plan yazamadı (%s); kodun planı gösteriliyor." % str(hata or "cevap okunamadı")[:200])
    g, plan = sonuc["gercek"], sonuc["plan"]
    yorum = " ".join(x for x in [llm_yorum, plan_metni(g, plan, sonuc["degisken"])] + sonuc["notlar"] + yorum_ek
                     + (["Dil modelinin alınmayan seçimleri: %s." % "; ".join(sonuc["red"][:12])] if sonuc["red"] else []) if x)
    oneri = {"yorum": yorum[:6000], "adimlar": sonuc["adimlar"], "sorular": sorular, "zaman": time.time(), "plan": plan, "kip": kaynak_kip,
             "degisken": sonuc["degisken"], "red": sonuc["red"][:40]}

    def islev(v):
        v.setdefault("baz_oneri", {})["oneri"] = oneri
    ks._guncelle(klasor, islev)
    return oneri
