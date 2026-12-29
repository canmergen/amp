# -*- coding: utf-8 -*-
"""fe_agent/baz_oneri.py - «Kaynak Tablolar» sayfasi, BIRLESTIRME: DIL MODELININ BAZ TABLO ONERISI.

NE
  Dil modeli, sayfaya eklenen tablolarin BILGISINE (tablo aciklamasi, tablo notlari, kolon ozeti, tarih
  kolonlarinin takvimi, kategorik kolonlarin degerleri, kolon aciklamalari, mevcut iskelet ve adimlar) ve
  KULLANICININ YAZDIKLARINA bakarak baz tabloya giden ADIMLARI onerir: hangi tablo hangi anahtarda tekillesir,
  hangi satirlar suzulur, hangi anahtarda ozetlenir, hangi olculer, hangi deger kirilimlari, hangi gun / ay
  pencereleri. Kullanici yazar, dil modeli oneriyi YENIDEN yazar (karsilikli konusma); begenilen adim tek tusla
  sayfanin ADIMLARINA eklenir (adim_birlestirme.kaydet) ve oradan denetlenir, baz tabloya girer.

DIL MODELI NE YAZAR, KOD NE YAPAR
  Dil modeli yalniz SECIM yapar (tablo, kolon, islev, deger, pencere) ve GEREKCE yazar. Onerdigi her adim
  sayfadaki adimlarla AYNI dogrulamadan gecer (adim_birlestirme.adim_dogrula); gecmeyen adim NEDENIYLE
  «alınamaz» gorunur, eklenemez.
    - tablo / kolon adlari  : sayfadakilerden biri olmali (uydurulan ad adimi gecersiz kilar)
    - suzgec / kirilim degeri: kolonun tabloda GORULEN degerlerinden ya da kullanicinin yazdiklarindan olmali
    - pencere uzunlugu      : hazir seceneklerden (GUN_SECENEK, AY_SECENEK) ya da kullanicinin yazdiklarindan
    - tarih bicimi          : kolon ozetinden KODLA bulunur
    - referans tarihi       : referans kolonu secilmediyse KODLA: verideki en son gunun ERTESI gunu (aylik
                              veride son ayin ertesi ayinin ilk gunu); takvimden okunur
    - «ne yapar» metni, uretilecek degisken sayisi: KODLA
    - gerekce / yorum / soru metinlerinde, dil modeline verilenlerde GECMEYEN bir sayi varsa o cumle atilir
  SAYI HESAPLAMAZ: butun sayilar (satir, tekil, bos, takvim) kolon ozetinden gelir; dil modeli yalniz okur.

KAYIT: taslakta (kaynak_sayfa.json) "baz_oneri": {"notlar": [...], "oneri": {...}}.
"""

import copy
import datetime
import re
import time

from fe_agent import adim_birlestirme as B
from fe_agent import adim_donusum as donusum
from fe_agent import kaynak_sayfa as ks
from fe_agent.akis_durum import AdimHatasi

GUN_SECENEK = (1, 2, 3, 7, 14, 28, 30, 60, 90, 180, 365)   # dil modelinin secebilecegi gun pencereleri (kullanici baskasini yazabilir)
SAAT_SECENEK = (1, 3, 6, 12, 24, 48, 72)         # saat pencereleri (olay tarihi saat tasiyorsa)
# GENIS TARIF (fe_agent/degisken_uretim.py): dil modeli SAYI yazmaz; saat dilimini ADIYLA, gun araliklarini YONTEMIYLE secer
SAAT_DILIMLERI = {"gece": (0, 6, "GECE", "gece (00:00 - 05:59) yapılan"), "sabah": (6, 12, "SABAH", "sabah (06:00 - 11:59) yapılan"),
                  "ogle": (12, 18, "OGLE", "öğle (12:00 - 17:59) yapılan"), "aksam": (18, 24, "AKSAM", "akşam (18:00 - 23:59) yapılan"),
                  "mesai": (9, 18, "MESAI", "mesai saatlerinde (09:00 - 17:59) yapılan")}
SERI_GUN_EN_COK, SERI_ADET_EN_COK = 90, 24      # ardisik esit dilim serisi: dilim uzunlugu (gun) ve dilim sayisi siniri
BANTLAR = {"es": "her «son N gün» penceresinin hemen öncesindeki aynı uzunlukta pencere", "ardisik": "ardışık pencerelerin arası"}
BIRLIKTE_VARSAYILAN = 2
SIZINTI_UYARISI = ("Referans tek bir sabit tarih ve sayfada hedef kolonu tanımlı: hedefin gözlendiği tarihten SONRAKİ işlemler de "
                   "sayılabilir (hedef sızıntısı). Her satırın kendi referans / gözlem tarihini taşıyan kolonu kullanın ya da işlem "
                   "tablosunu önce o tarihi taşıyan tabloyla birleştirin.")
REF_GUNU_UYARISI = ("Referans gününün işlemleri de sayılıyor ve sayfada hedef kolonu tanımlı: O gün hedef olaydan sonra yapılan işlem "
                    "varsa hedef sızar.")
AY_SECENEK = (1, 2, 3, 6, 12)                # ay pencereleri
NOT_EN_COK = 12
NOT_EN_UZUN = 4000
ADIM_EN_COK = 8                              # bir oneride en cok adim
KOLON_EN_COK = 300                           # dil modeline giden en cok kolon (tablo basina)
DEGER_EN_COK = 60                            # kategorik kolonun dil modeline giden en cok degeri (satir sayisi ve payiyla)
DEGER_KADEME = (DEGER_EN_COK, 30, 12, 6)     # metin butceyi asarsa kolon basina deger sayisi sirayla dusurulur
YORUM_EN_UZUN = 1500
GEREKCE_EN_UZUN = 600
SORU_EN_COK = 6
SORU_EN_UZUN = 300
ACIKLAMA_EN_UZUN = 220
_CUMLE_BOL = re.compile(r"(?<=[.!?])\s+")
_KISALTMA = re.compile(r"(?:^|[\s(«\"'/])(?:ör|örn|vb|vs|bkz|yak|no|dr|sn|tic|ltd|şti|md)\.$", re.I)


class _CUMLE(object):
    """Metni cumlelere boler. Kisaltmadan («ör.», «vb.», «bkz.») sonra BOLMEZ: yoksa «(ör. 12 ve 15)» ikiye ayrilir,
    sayili yarisi atilir ve yarim cumle («... (ör.») kalirdi."""

    @staticmethod
    def split(metin):
        cikti = []
        for parca in _CUMLE_BOL.split(metin):
            if cikti and _KISALTMA.search(cikti[-1]):
                cikti[-1] += " " + parca
            else:
                cikti.append(parca)
        return cikti
_TAM = re.compile(r"^\d+$")


# ===========================================================================
# DIL MODELINE GIDEN BILGI
# ===========================================================================
def _yuzde(oran):
    return ("%.2f" % (float(oran) * 100.0)).rstrip("0").rstrip(".")


def _degerler(klasor, veri):
    """{(tablo, kolon): tabloda GORULEN degerler (metin)}: kategorik kolonlarin butun degerleri (dagilim dosyasindan;
    yoksa ozetteki en sik degerler). Suzgec ve kirilim degerleri bunlarla dogrulanir."""
    cikti = {}
    for ad in ks.calisilan_tablolar(veri):
        t = (veri.get("tablo") or {}).get(ad) or {}
        try:
            dag = ks._dagilim_oku(klasor, ad).get("kolon") or {}
        except Exception:       # pylint: disable=broad-except
            dag = {}
        for k, o in ((t.get("ozet") or {}).get("kolon") or {}).items():
            if (o or {}).get("tur") != "kategorik":
                continue
            liste = dag.get(k) if dag.get(k) is not None else (o.get("en_sik") or [])
            cikti[(ad, k)] = set(str(x[0]) for x in liste)
    return cikti


def _gizli(o):
    """Degerleri dil modeline GITMEYEN kolon: kimlik benzeri ya da kisisel veri."""
    return bool((o or {}).get("kimlik")) or (o or {}).get("metin_turu") in ("kimlik", "kisisel")


def bilgi_metni(klasor, veri):
    """Dil modeline giden TABLOLAR blogu. Butun sayilar kolon ozetinden (kod hesapladi). Metin llm.BAZ_ONERI_BILGI_BUTCE'de
    kesildigi icin, tasarsa kolon basina yazilan deger sayisi kademeli dusurulur (sondaki tablolar sessizce dusmesin)."""
    from fe_agent import llm as llm_mod
    butce = int(getattr(llm_mod, "BAZ_ONERI_BILGI_BUTCE", 60000))
    metin = ""
    for en_cok in DEGER_KADEME:
        metin = _bilgi_metni(klasor, veri, en_cok)
        if len(metin) <= butce:
            break
    return metin


def _bilgi_metni(klasor, veri, deger_en_cok):
    from fe_agent import iskelet, tablo_yorum
    satirlar = []
    for ad in ks.calisilan_tablolar(veri):
        t = (veri.get("tablo") or {}).get(ad) or {}
        ozet = t.get("ozet") or {}
        try:                    # kategorik kolonlarin BUTUN degerleri (deger dagilimi dosyasi: satir sayisi ve payiyla)
            dag = ks._dagilim_oku(klasor, ad)
        except Exception:       # pylint: disable=broad-except
            dag = {}
        dag_kolon = dag.get("kolon") if isinstance(dag.get("kolon"), dict) else {}
        dag_payda = dag.get("payda") if isinstance(dag.get("payda"), dict) else {}
        bas = ["TABLO: %s" % ks.gorunen_ad(ad)]
        if ozet.get("satir"):
            bas.append("satır sayısı: %d" % int(ozet["satir"]))
        else:
            bas.append("kolon özeti henüz hesaplanmadı (satır sayısı, değerler ve takvim yok)")
        satirlar.append(" | ".join(bas))
        if t.get("tablo_aciklama"):
            satirlar.append("  tablo açıklaması: %s" % str(t["tablo_aciklama"])[:1500])
        rl = ks.roller(t)
        rol_metni = ["%s: %s" % (ad_, ", ".join(rl[kod]["kolonlar"]) if rl[kod]["kolonlar"] else "bu tabloda yok")
                     for kod, ad_ in ks.ROLLER if rl[kod]["kolonlar"] or rl[kod]["yok"]]
        if rol_metni:
            satirlar.append("  kullanıcının belirttiği kolonlar: %s" % "; ".join(rol_metni))
        for n_ in (t.get("tablo_notlar") or [])[-3:]:
            satirlar.append("  tablo notu (kullanıcı yazdı): %s" % str(n_)[:1000])
        for k in (t.get("kolonlar") or [])[:KOLON_EN_COK]:
            o = (ozet.get("kolon") or {}).get(k) or {}
            parca = [k, str(o.get("tur") or (t.get("tur") or {}).get(k, "") or "tip bilinmiyor")]
            if o.get("tekil") is not None:
                parca.append("farklı değer %s%s" % (o["tekil"], " (yaklaşık)" if o.get("tekil_yaklasik") else ""))
            if o.get("bos") is not None:
                parca.append("boş %%%s" % _yuzde(o["bos"]))
            if _gizli(o):
                parca.append("kimlik benzeri / kişisel veri (değerleri verilmez)")
            bicim = iskelet.bicim_bul(o)
            if bicim:
                parca.append("tarih biçimi: %s" % donusum.BICIMLER[bicim])
            tk = ks.takvim_metni(o)
            if tk:
                parca.append("TAKVİM: " + tk)
            if o.get("tur") == "kategorik" and not _gizli(o):
                # DEGERLERIN TAMAMI (kesilmez: en cok DEGER_EN_COK; kalani sayisiyla soylenir); dagilim dosyasi yoksa en sik degerler
                d_ = [x for x in (dag_kolon.get(k) or []) if isinstance(x, (list, tuple)) and len(x) == 2]
                pay_ = int(dag_payda.get(k) or ozet.get("satir") or 0)
                if d_ and pay_:
                    parca.append("değerlerin tamamı (değer: satır, pay): " + ", ".join("%s: %d (%%%s)" % (str(v)[:40], int(a), _yuzde(float(a) / pay_)) for v, a in d_[:deger_en_cok])
                                 + ((" ve %d değer daha" % (len(d_) - deger_en_cok)) if len(d_) > deger_en_cok else ""))
                elif o.get("en_sik"):
                    parca.append("değerler (en sık): " + ", ".join("%s (%%%s)" % (d, _yuzde(oran)) for d, oran in o["en_sik"]))
            acik = ((t.get("aciklama") or {}).get(k) or {}).get("metin") or ""
            if acik:
                parca.append("açıklama: %s" % str(acik)[:ACIKLAMA_EN_UZUN])
            # serbest metin kolonunun KONULARI (fe_agent/metin_tema.py; kod saydi, dil modeli ayirdi, kod olctu)
            from fe_agent import metin_tema
            tema = (metin_tema.tam_kayitlar(t).get(k) or {}).get("temalar")        # (yalniz tablonun tamamindan sayilan konular)
            if tema:
                parca.append("KONULAR (sistem ölçtü; konu: sözcükler): " + "; ".join("%s: %s" % (x["ad"], ", ".join(x["sozcukler"][:12])) for x in tema[:20]))
            satirlar.append("  - " + " | ".join(parca))
        if len(t.get("kolonlar") or []) > KOLON_EN_COK:
            satirlar.append("  (yalnız ilk %d kolon verildi)" % KOLON_EN_COK)
        # KIRILIMLAR (tablonun tamami; hesaplandiysa): hedef / segment / donem degerlerine gore adet, pay, hedef orani, toplamlar
        try:
            kir = ks.kirilim_kaydi(klasor, t, ad)
        except Exception:       # pylint: disable=broad-except
            kir = None
        satirlar += ["  " + x for x in tablo_yorum.kirilim_satirlari(kir, dict(ks.ROLLER))]
    return "\n".join(satirlar)


def denetim_metni(dn):
    """Adimin denetim sayilari, dil modeline (Python'un veride saydiklari; dil modeli yalniz okur)."""
    if not isinstance(dn, dict):
        return ""
    ad = {"girdi_satir": "kaynak satır", "cikti_satir": "çıktı satır", "bos_anahtar": "anahtarı boş satır", "tarih_bos": "tarihi boş satır",
          "pencere_ici": "en geniş pencereye giren satır", "suzulen": "süzülen satır", "tekrar": "tekrar eden satır", "eslesen": "eşleşen satır",
          "eslesmeyen": "eşleşmeyen satır", "sag_tekrar": "sağda anahtarı tekrar eden satır"}
    parca = ["%s %d" % (ad[k], int(dn[k])) for k in ad if isinstance(dn.get(k), (int, float))]
    for s in dn.get("suzgec_satir") or []:
        parca.append("%s «%s» (%s) %d satır" % ({"dilim": "dilim", "karsi": "karşı taraf"}.get(s["tur"], "pencere"), s["kod"], s["metin"], int(s["satir"])))
    if not (dn.get("kapsam") or {}).get("tam", True):
        parca.append("sayılar tablonun ilk satırlarından")
    return "; ".join(parca)


def mevcut_metni(veri):
    """Sayfada SIMDI tanimli iskelet ve adimlar (dil modeli bunlari bilerek onerir)."""
    from fe_agent import baz_tarif
    satirlar = []
    plan = (veri.get("iskelet") or {}) if isinstance(veri.get("iskelet"), dict) else {}
    if plan.get("tablo"):
        satirlar.append("İSKELET: tablo %s; anahtar %s; gözlem tarihi %s" % (ks.gorunen_ad(plan["tablo"]), ", ".join(plan.get("anahtar") or []) or "yok",
                                                                             plan.get("tarih") or "yok"))
    denetimler = veri.get("adim_denetim") or {}
    for i, a in enumerate(B._adimlar(veri)):
        try:
            satirlar.append("ADIM " + baz_tarif._adim_metni(veri, a, i + 1))
        except Exception:       # pylint: disable=broad-except
            satirlar.append("ADIM %d. %s" % (i + 1, a.get("ad") or ""))
        dm = denetim_metni(denetimler.get(a.get("id")))
        if dm:
            satirlar.append("  DENETİM (sistem veride saydı): " + dm)
    return "\n".join(satirlar) or "Henüz iskelet ya da adım tanımlanmadı."


# ===========================================================================
# ONERININ DOGRULANMASI
# ===========================================================================
def _temiz(metin, kaynak, en_uzun):
    """Dil modelinin yazdigi metin: bosluklar sadelesir; dil modeline verilenlerde GECMEYEN bir sayi iceren cumle atilir."""
    metin = re.sub(r"\s+", " ", str(metin or "")).strip()
    kalan = [c for c in _CUMLE.split(metin) if c and not ks._dayanaksiz_sayilar(c, kaynak)]
    return " ".join(kalan)[:en_uzun]


def _liste(v):
    return list(v) if isinstance(v, (list, tuple)) else ([] if v in (None, "") else [v])


def _kaynak_bul(veri, ad, onerilen, ne="Kaynak"):
    """Dil modelinin yazdigi kaynak adi -> ref. Sira: bu onerinin onceki adimi, sayfadaki tablo, sayfadaki adim."""
    ad_ = str(ad or "").strip()
    if not ad_:
        raise AdimHatasi("%s yazılmamış." % ne)
    if ad_.upper() in onerilen:
        return {"tur": "adim", "id": onerilen[ad_.upper()]}
    for t in ks.calisilan_tablolar(veri):
        if ad_.upper() in (str(t).upper(), ks.gorunen_ad(t).upper(), ks.gorunen_ad(t).split(".")[-1].upper()):
            return {"tur": "tablo", "ad": t}
    for a in B._adimlar(veri):
        if str(a.get("ad") or "").upper() == ad_.upper():
            return {"tur": "adim", "id": a["id"]}
    raise AdimHatasi("%s «%s» sayfada yok (tablo ya da önceki bir adım olmalı)." % (ne, ad_[:60]))


def _kolon_ozeti(veri, ref, kolon):
    """Kolonun GELDIGI tablo kolonu ve onun ozeti: ((tablo, kolon) | None, ozet kaydi)."""
    kk = B.koken(veri, ref, kolon)
    if not kk:
        return None, {}
    return kk, ((((veri.get("tablo") or {}).get(kk[0]) or {}).get("ozet") or {}).get("kolon") or {}).get(kk[1]) or {}


def _deger_tipi(o):
    tur = (o or {}).get("kaynak_tur") or (o or {}).get("tur")
    return "sayı" if tur == "sayısal" else "tarih" if tur == "tarih" and not (o or {}).get("sayi_tarih") else "metin"


def _notta_var(deger, notlar_metni):
    d = str(deger).strip()
    return bool(d) and re.search(r"(?<![\w])%s(?![\w])" % re.escape(d), notlar_metni, re.I) is not None


def _deger_denetle(veri, ref, kolon, degerler, gorulen, notlar_metni):
    """Dil modelinin yazdigi DEGERLER kolonun tabloda gorulen degerlerinden ya da kullanicinin yazdiklarindan mi."""
    kk, _o = _kolon_ozeti(veri, ref, kolon)
    bilinen = gorulen.get(kk) if kk else None
    for d in degerler:
        if (bilinen is not None and str(d) in bilinen) or _notta_var(d, notlar_metni):
            continue
        raise AdimHatasi("Dil modeli «%s» kolonu için tabloda görülmeyen ve sizin yazmadığınız bir değer yazdı (%s)." % (kolon, str(d)[:40]))


def _pencereler(ham, secenek, notlar_metni, birim):
    cikti = []
    for p in _liste(ham):
        p = str(p).strip()
        if not _TAM.match(p):
            raise AdimHatasi("Pencere uzunluğu tam sayı olmalı (%s)." % p[:20])
        if int(p) not in secenek and not _notta_var(p, notlar_metni):
            raise AdimHatasi("Dil modeli hazır seçeneklerde olmayan ve sizin yazmadığınız bir %s penceresi yazdı (%s)." % (birim, p))
        if int(p) not in cikti:
            cikti.append(int(p))
    return cikti


def bant_araliklari(gunler, yontem):
    """Gun pencerelerinden CAKISMAYAN gun araliklari (kodla; dil modeli sayi yazmaz).
      "es"      : her N icin [N + 1, 2N]   (son 3 gun -> 4 - 6; son 7 gun -> 8 - 14): ayni uzunlukta onceki pencere
      "ardisik" : ardisik pencerelerin arasi [N_i + 1, N_(i+1)]   (3 ve 7 -> 4 - 7; 7 ve 14 -> 8 - 14)"""
    g = sorted(set(int(x) for x in gunler or []))
    if yontem == "es":
        return [[n + 1, 2 * n] for n in g]
    if yontem == "ardisik":
        return [[a + 1, b] for a, b in zip(g, g[1:])]
    return []


def seri_araliklari(ham, gun_dahil=False):
    """ARDISIK ESIT DILIM SERISI: {"gun": G, "adet": N} -> [[1, G], [G + 1, 2G], ...] (N dilim; kodla, dil modeli sayi yazmaz).
    gun_dahil: ilk dilim referans gununu de kapsar ([0, G]; «son G gun» penceresiyle ayni kalsin diye). Gecersizse []."""
    if not isinstance(ham, dict):
        return []
    try:
        g, n = int(ham.get("gun")), int(ham.get("adet"))
    except (TypeError, ValueError):
        return []
    if not (1 <= g <= SERI_GUN_EN_COK and 1 <= n <= SERI_ADET_EN_COK):
        return []
    return [[(0 if gun_dahil and i == 0 else 1 + g * i), g * (i + 1)] for i in range(n)]


def _tur_islev(ham):
    """{"turler": [...], "islevler": [...]} (metin listeleri; icerigini degisken_uretim.dogrula suzer) ya da None."""
    if not isinstance(ham, dict):
        return None
    return {"turler": [str(i) for i in _liste(ham.get("turler"))][:10], "islevler": [str(i) for i in _liste(ham.get("islevler"))][:20]}


def _tarif_govdesi(veri, ref, x, govde, gorulen, notlar_metni):
    """Dil modelinin yazdigi suzgecler / bantlar / on ek -> genis tarif govdesi (yoksa None). Kodlari kod yazar."""
    from fe_agent import degisken_uretim as U
    suzgecler = [s for s in _liste(x.get("suzgecler")) if isinstance(s, dict)]
    yontem = str(x.get("bantlar") or "").strip().lower()
    yeni_olcu = any(o["islev"] in U.YENI_ISLEVLER for o in govde["olculer"])
    if not suzgecler and yontem not in BANTLAR and not yeni_olcu:
        return None
    boyutlar = []
    kr = govde.pop("kirilim", None)
    if kr:              # deger kirilimi genis tarifte «kolonun degeri» boyutudur: her deger bir dilim
        boyutlar.append({"tur": "deger", "kolon": kr["kolon"], "tip": kr["tip"], "dilimler": [{"etiket": "", "degerler": [d]} for d in kr["degerler"]]})
    for s in suzgecler:
        tur = str(s.get("tur") or "").strip().lower()
        if tur not in U.DILIM_TURLERI:
            raise AdimHatasi("Dil modeli bilinmeyen bir süzgeç türü yazdı (%s)." % tur[:30])
        if tur == "haftasonu":
            boyutlar.append({"tur": tur})
            continue
        b = {"tur": tur, "ad": str(s.get("ad") or "")[:60], "dilimler": []}
        if tur == "icerir" and s.get("diger") is True:
            b["diger"] = True           # «hicbir konuya girmeyen (dolu) aciklama» dilimi
        if str(s.get("pencere_en_az") or "").isdigit():
            b["pencere_en_az"] = int(s["pencere_en_az"])        # dilimler yalniz en az bu kadar gunluk pencerelerde uretilir
        if _liste(s.get("islevler")):
            b["islevler"] = [str(i) for i in _liste(s.get("islevler"))][:40]      # bu boyutun dilimlerinde yalniz bu olculer
        if tur == "deger" and s.get("taraf") in U.TARAF_YONU:
            b["taraf"] = s["taraf"]             # kolon islemin o tarafini anlatir (alicinin / gonderenin ozelligi)
        if tur == "deger" and s.get("ana") is True:
            b["ana"] = True                     # ANA KIRILIM: dilimlerinde her olcu, oteki boyutlarla ikili dilimler (degisken_uretim.dogrula suzer)
        o = None
        if tur not in ("esit", "soyad", "yon", "takvim"):
            b["kolon"] = str(s.get("kolon") or "")
            _kk, o = _kolon_ozeti(veri, ref, b["kolon"])
            if _gizli(o):
                raise AdimHatasi("«%s» kimlik benzeri / kişisel veri kolonu; süzgeç olarak kullanılmaz." % b["kolon"])
        if tur == "deger":
            b["tip"] = "sayı" if _deger_tipi(o) == "sayı" else "metin"
        for d in _liste(s.get("dilimler")):
            if tur == "saat":
                ad = str((d.get("ad") if isinstance(d, dict) else d) or "").strip().lower().translate(donusum._TR)
                if ad not in SAAT_DILIMLERI:
                    raise AdimHatasi("Saat dilimi şunlardan biri olmalı: %s (dil modeli «%s» yazdı)." % (", ".join(SAAT_DILIMLERI), ad[:20]))
                bas, bit, kod, etiket = SAAT_DILIMLERI[ad]
                b["dilimler"].append({"kod": kod, "etiket": etiket, "bas": bas, "bit": bit})
                continue
            if not isinstance(d, dict):
                continue
            dilim = {"kod": str(d.get("kod") or "")[:12], "etiket": str(d.get("etiket") or "")[:60]}
            if tur == "esit":
                dilim.update({"kolon": str(d.get("kolon") or ""), "kolon2": str(d.get("kolon2") or "")})
            elif tur == "soyad":
                # iki AD kolonunun son sozcugu (soyad) kodla karsilastirilir; adlar dil modeline GITMEZ (yalniz kolon adlari)
                dilim.update({"kolon": str(d.get("kolon") or ""), "kolon2": str(d.get("kolon2") or ""), "ayni": d.get("ayni") is not False and str(d.get("ayni")).lower() != "false"})
            elif tur == "deger":
                degerler = [str(v) for v in _liste(d.get("degerler")) if str(v).strip() != ""]
                _deger_denetle(veri, ref, b["kolon"], degerler, gorulen, notlar_metni)
                dilim["degerler"] = degerler
            elif tur == "yon":
                dilim["yon"] = str(d.get("yon") or "").strip().lower()
            elif tur == "takvim":       # takvim gunu dilimi ADIYLA secilir (degisken_uretim.TAKVIM_DILIMLERI); tarihleri kod bilir
                dilim["ad"] = str(d.get("ad") or "").strip().lower()
            elif tur == "aralik":       # sayi araligi (alt <= deger < ust) ya da yuvarlak deger (kat); sayilari motor dogrular
                dilim.update(dict((k_, d.get(k_)) for k_ in ("alt", "ust", "kat") if d.get(k_) is not None))
            elif tur == "kiyas":
                dilim.update({"kolon": str(d.get("kolon") or ""), "kolon2": str(d.get("kolon2") or ""), "islem": str(d.get("islem") or "")})
            else:
                dilim["sozcukler"] = [str(v) for v in _liste(d.get("sozcukler")) if str(v).strip() != ""]
                if _liste(d.get("haric")):          # (konuya ait olmayan tam sozcukler; motor dogrular: degisken_uretim.dogrula)
                    dilim["haric"] = [str(v) for v in _liste(d.get("haric")) if str(v).strip() != ""]
            b["dilimler"].append(dilim)
        boyutlar.append(b)
    birlikte = str(x.get("birlikte") or "").strip()
    gunler = (govde.get("zaman") or {}).get("gun_pencereler") or []
    # KARSI TARAF tanimi (karsi taraf olculeri icin): yalniz kolon ADLARI; kolonlari ve kurallari sunucu dogrular
    kh = x.get("karsi") if isinstance(x.get("karsi"), dict) else {}
    karsi = dict((k, str(kh[k])) for k in ("kolon", "gonderen", "alici", "kimlik", "gonderen_anahtar", "alici_anahtar") if kh.get(k)) or None
    if karsi:           # (ayni kisi sayilan kolon ciftleri ve yer tutucu degerler: kolonlari ve degerleri motor dogrular)
        if isinstance(kh.get("kendi"), (list, tuple)):
            karsi["kendi"] = [[str(c[0]), str(c[1])] for c in kh["kendi"] if isinstance(c, (list, tuple)) and len(c) == 2]
        if isinstance(kh.get("bos"), (list, tuple)):
            karsi["bos"] = [{"kolon": str(b.get("kolon") or ""), "tip": str(b.get("tip") or ""), "degerler": [str(v) for v in _liste(b.get("degerler"))]}
                            for b in kh["bos"] if isinstance(b, dict)]
    return {"on_ek": str(x.get("on_ek") or ""), "boyutlar": boyutlar,
            "capraz": int(birlikte) if birlikte in ("1", "2", "3") else BIRLIKTE_VARSAYILAN,
            "araliklar": bant_araliklari(gunler, yontem), "karsi": karsi,
            # (yalniz genel hesaplanan olcu islevleri: dilimlerle carpilmaz; degisken_uretim.dogrula suzer)
            "genel": [str(i) for i in _liste(x.get("genel"))][:40],
            # (yon boyutunda her olcu; yon x oteki boyut ikili dilimleri: degisken_uretim.dogrula suzer)
            "yon_tam": bool(x.get("yon_tam")),
            "yon_capraz": {"turler": [str(i) for i in _liste((x.get("yon_capraz") or {}).get("turler"))][:10],
                           "islevler": [str(i) for i in _liste((x.get("yon_capraz") or {}).get("islevler"))][:20],
                           "uzun": _tur_islev((x.get("yon_capraz") or {}).get("uzun"))}
            if isinstance(x.get("yon_capraz"), dict) else None,
            # (ana kirilim x oteki boyut ikili dilimleri, «hem A hem B» dilim ciftleri, varlik olculerinin tutar kolonu)
            "genel_kolon": [str(i) for i in _liste(x.get("genel_kolon"))][:20],
            "ana_capraz": {"turler": [str(i) for i in _liste((x.get("ana_capraz") or {}).get("turler"))][:10],
                           "kolonlar": [str(i) for i in _liste((x.get("ana_capraz") or {}).get("kolonlar"))][:20],
                           "islevler": [str(i) for i in _liste((x.get("ana_capraz") or {}).get("islevler"))][:20],
                           "uzun": _tur_islev((x.get("ana_capraz") or {}).get("uzun"))}
            if isinstance(x.get("ana_capraz"), dict) else None,
            "ortak": int(x.get("ortak")) if str(x.get("ortak") or "").isdigit() else 0,
            "varlik_tutar": str(x.get("varlik_tutar") or ""),
            # (gun araligi pencerelerinde hesaplanan olculer ve dilim turleri)
            "aralik": _tur_islev(x.get("aralik")),
            # (ardisik esit dilim serisi: son 360 gun 30'ar gunluk 12 dilim gibi; yalniz sayilan olculer ve dilim turleri)
            "seri": dict(_tur_islev(x.get("seri")), araliklar=seri_araliklari(x.get("seri"), bool((govde.get("zaman") or {}).get("gun_dahil"))))
            if seri_araliklari(x.get("seri")) else None,
            # (son N islem penceresi: islem sayilari, olculer ve gun ici sirayi veren saat kolonu; degisken_uretim.dogrula suzer)
            "son_islem": {"adetler": [n for n in _liste((x.get("son_islem") or {}).get("adetler"))][:12],
                          "islevler": [str(i) for i in _liste((x.get("son_islem") or {}).get("islevler"))][:20],
                          "saat_kolon": str((x.get("son_islem") or {}).get("saat_kolon") or "")}
            if isinstance(x.get("son_islem"), dict) else None}


def referans_tarihi(o):
    """Referans kolonu yokken kullanilan SABIT referans tarihi: verideki en son gunun ERTESI gunu (aylik veride son
    ayin ertesi ayinin ilk gunu). Kolon ozetindeki takvimden; takvim yoksa None."""
    tk = (o or {}).get("takvim") or {}
    try:
        son = datetime.date(*[int(x) for x in str(tk.get("son") or "")[:10].split("-")])
    except Exception:           # pylint: disable=broad-except
        return None
    if tk.get("duzey") == "ay":
        return datetime.date(son.year + (1 if son.month == 12 else 0), 1 if son.month == 12 else son.month + 1, 1)
    return son + datetime.timedelta(days=1)


def _govde(veri, x, onerilen, gorulen, notlar_metni, gun_dahil=False):
    """Dil modelinin yazdigi adim -> sayfadaki adim formunun govdesi (adim_dogrula'ya gider) ve ek bilgi."""
    tip = str(x.get("tip") or "")
    if tip not in B.TIPLER:
        raise AdimHatasi("Adım türü geçersiz (%s)." % tip[:30])
    govde, ek = {"tip": tip, "ad": str(x.get("ad") or "")}, {}
    if tip == "birlestir":
        govde.update({"sol": _kaynak_bul(veri, x.get("sol"), onerilen, "Sol kaynak"), "sag": _kaynak_bul(veri, x.get("sag"), onerilen, "Sağ kaynak"),
                      "tur": "ic" if x.get("tur") == "ic" else "sol",
                      "anahtar": [list(p) for p in _liste(x.get("anahtar")) if isinstance(p, (list, tuple)) and len(p) == 2], "kolonlar": None})
        return govde, ek
    ref = _kaynak_bul(veri, x.get("kaynak"), onerilen)
    govde["kaynak"] = ref
    if tip == "duzelt":
        suz = []
        for k in _liste(x.get("suz")):
            if not isinstance(k, dict):
                continue
            kolon, islem = str(k.get("kolon") or ""), str(k.get("islem") or "")
            kayit = {"kolon": kolon, "islem": islem}
            if islem not in ("bos", "dolu"):
                _kk, o = _kolon_ozeti(veri, ref, kolon)
                degerler = [str(d) for d in _liste(k.get("deger")) if str(d).strip() != ""]
                if not degerler:
                    raise AdimHatasi("«%s» süzgecinde değer yazılmamış." % kolon)
                _deger_denetle(veri, ref, kolon, degerler, gorulen, notlar_metni)
                kayit.update({"tip": _deger_tipi(o), "deger": degerler if islem == "icinde" else degerler[0]})
            suz.append(kayit)
        govde["suz"] = suz
        t = x.get("tekil")
        if isinstance(t, dict) and (t.get("anahtar") or t.get("birebir")):
            govde["tekil"] = {"acik": True, "anahtar": [str(k) for k in _liste(t.get("anahtar"))], "sirala": str(t.get("sirala") or ""),
                              "yon": "ilk" if t.get("yon") == "ilk" else "son"}
        if x.get("kolonlar"):
            govde["kolonlar"] = [str(k) for k in _liste(x.get("kolonlar"))]
        return govde, ek
    govde["anahtar"] = [str(k) for k in _liste(x.get("anahtar"))]
    govde["olculer"] = [{"kolon": str(o.get("kolon") or ""), "islev": str(o.get("islev") or "")} for o in _liste(x.get("olculer")) if isinstance(o, dict)]
    kr = x.get("kirilim")
    if isinstance(kr, dict) and kr.get("kolon"):
        kolon = str(kr["kolon"])
        _kk, o = _kolon_ozeti(veri, ref, kolon)
        degerler = [str(d) for d in _liste(kr.get("degerler")) if str(d).strip() != ""]
        if not degerler:
            raise AdimHatasi("«%s» kırılımı için değer seçilmemiş." % kolon)
        _deger_denetle(veri, ref, kolon, degerler, gorulen, notlar_metni)
        govde["kirilim"] = {"kolon": kolon, "tip": "sayı" if _deger_tipi(o) == "sayı" else "metin", "degerler": degerler}
    z = x.get("zaman")
    if isinstance(z, dict) and z.get("kolon"):
        from fe_agent import iskelet
        kolon = str(z["kolon"])
        _kk, o = _kolon_ozeti(veri, ref, kolon)
        bicim = iskelet.bicim_bul(o)
        if not bicim:
            raise AdimHatasi("«%s» kolonunun tarih biçimi kolon özetinden anlaşılamadı (tarih, YYYYAA ya da YYYYAAGG olmalı; kolon özeti "
                             "hesaplanmamış olabilir)." % kolon)
        rk = str(z.get("referans_kolon") or "").strip()
        if rk:
            _rkk, ro = _kolon_ozeti(veri, ref, rk)
            referans = {"tur": "kolon", "kolon": rk, "bicim": iskelet.bicim_bul(ro)}
            # referans kolonundaki DONEMIN bitimi (pencereler donemi de kapsar). Yalniz YYYYAA donem kolonunda: gozlem TARIHI
            # kolonunda kabul edilmez (gozlem gununun kalani pencereye girer: hedef sizintisi)
            if z.get("donem_sonu") is True and referans["bicim"] == "yyyymm":
                referans["sonu"] = True
        else:
            tarih = referans_tarihi(o)
            if tarih is None:
                raise AdimHatasi("Referans tarihi belirlenemedi: «%s» kolonunun takvimi yok. Kolon özeti tablonun tamamından hesaplanınca "
                                 "yeniden önerin ya da referans tarihi kolonunu yazın." % kolon)
            referans = {"tur": "sabit", "tarih": tarih.isoformat()}
            ek["referans_son"] = str((o.get("takvim") or {}).get("son") or "")[:10]
        govde["zaman"] = {"kolon": kolon, "bicim": bicim, "referans": referans,
                          "pencereler": _pencereler(z.get("ay"), AY_SECENEK, notlar_metni, "ay"),
                          "gun_pencereler": _pencereler(z.get("gun"), GUN_SECENEK, notlar_metni, "gün")}
        saat = _pencereler(z.get("saat"), SAAT_SECENEK, notlar_metni, "saat")
        if saat:
            govde["zaman"]["saat_pencereler"] = saat
        if z.get("gecmis") is True:         # BUTUN GECMIS penceresi (referanstan onceki butun satirlar)
            govde["zaman"]["gecmis"] = True
        # REFERANS GUNU DAHIL: yalniz CAGIRANIN parametresiyle (kullanicinin adaydaki secimi). Dil modelinin yazdigi adimda
        # okunmaz: sizinti riski tasiyan bu karari dil modeli veremez.
        if gun_dahil and bicim in donusum.GUN_BICIMLERI and not referans.get("sonu"):
            govde["zaman"]["gun_dahil"] = True
    tarif = _tarif_govdesi(veri, ref, x, govde, gorulen, notlar_metni)
    if tarif:
        govde["tarif"] = tarif
    return govde, ek


def ne_yapar(veri, adim, ek=None):
    """Adimin ne yaptigi, duz Turkce, KODLA (adimin dogrulanmis seciminden)."""
    ek = ek or {}
    tip = B._tip(adim)
    if tip == "birlestir" and adim["tur"] == "altalta":
        e = adim.get("etiket")
        return "%s ile %s satırları alt alta eklenir (eşleşen kolonlar: %s)%s." % (
            B.ref_adi(veri, adim["sol"]), B.ref_adi(veri, adim["sag"]), ", ".join(p[0] if p[0] == p[1] else "%s = %s" % (p[0], p[1]) for p in adim["anahtar"]),
            "; satırın hangi kaynaktan geldiği %s kolonunda yazar" % e["ad"] if e else "")
    if tip == "birlestir" and adim["tur"] == "capraz":
        return "%s ile %s çapraz birleşir: soldaki her satır sağdaki her satırla eşleşir (anahtarsız)." % (B.ref_adi(veri, adim["sol"]), B.ref_adi(veri, adim["sag"]))
    if tip == "birlestir":
        return "%s ile %s birleşir; anahtar: %s; %s." % (B.ref_adi(veri, adim["sol"]), B.ref_adi(veri, adim["sag"]),
                                                       ", ".join("%s = %s" % (p[0], p[1]) for p in adim["anahtar"]),
                                                       "soldaki bütün satırlar kalır" if adim["tur"] == "sol" else "yalnız eşleşen satırlar kalır")
    parca = []
    if tip == "duzelt":
        for k in adim.get("suz") or []:
            deger = "" if k["islem"] in ("bos", "dolu") else " " + (", ".join(str(d) for d in k["deger"]) if isinstance(k["deger"], list) else str(k["deger"]))
            parca.append("Süzgeç: %s %s%s." % (k["kolon"], donusum.ISLEMLER[k["islem"]], deger))
        t = adim.get("tekil")
        if t and t.get("anahtar"):
            parca.append("Tekilleştirme: %s başına tek satır kalır (%s kolonuna göre en %s satır)." % (", ".join(t["anahtar"]), t["sirala"],
                                                                                                     "eski" if t["yon"] == "ilk" else "yeni"))
        elif t:
            parca.append("Tekilleştirme: birebir aynı satırlar teke iner.")
        if adim.get("kolonlar") is not None:
            parca.append("Çıkışta kalan kolonlar: %s." % ", ".join(adim["kolonlar"]))
        for t_ in adim.get("turet") or []:
            parca.append("Yeni kolon %s." % donusum.turet_metni(t_))
        return " ".join(parca)
    parca.append("%s başına tek satır." % ", ".join(adim["anahtar"]))
    if adim.get("tarif"):
        from fe_agent import degisken_uretim as U
        parca.append("Ölçüler: %s." % "; ".join(U._olcu_metni(o) for o in U._olculer(adim)))
        t = adim["tarif"]
        kr = t.get("karsi")
        if kr:
            parca.append("Karşı taraf: %s (boş olan ve kimliğin kendisi olan satırlar sayılmaz)." % (kr["kolon"] if kr.get("kolon") else "%s = %s ise %s, %s = %s ise %s" % (
                kr["gonderen"], kr["kimlik"], kr["alici"], kr["alici"], kr["kimlik"], kr["gonderen"])))
        for b in t["boyutlar"]:
            parca.append("Süzgeç %s: %s." % (b["ad"] + ((" (%s)" % b["kolon"]) if b.get("kolon") else ""), "; ".join(U._dilim_metni(b, d) for d in b["dilimler"])))
        if len(t["boyutlar"]) > 1:
            parca.append("Bir değişkende en çok %d süzgeç boyutu birlikte." % t["capraz"])
        if any(b.get("zorunlu") for b in t["boyutlar"]):
            parca.append("Her değişkende süzülen boyut: %s." % ", ".join(b["ad"] for b in t["boyutlar"] if b.get("zorunlu")))
        if t["araliklar"]:
            parca.append("Gün aralıkları: %s gün önce." % ", ".join("%d - %d" % (a[0], a[1]) for a in t["araliklar"]))
    else:
        parca.append("Ölçüler: %s." % "; ".join("satır sayısı" if o["islev"] == "adet" else "%s %s" % (o["kolon"], donusum.ISLEVLER[o["islev"]][1])
                                                for o in adim["olculer"]))
    kr, z = adim.get("kirilim"), adim.get("zaman")
    if kr:
        parca.append("Değer kırılımı: %s (%s)." % (kr["kolon"], ", ".join(str(d) for d in kr["degerler"])))
    if z:
        pen = (["bütün geçmiş"] if z.get("gecmis") else []) + (["son %s saat" % ", ".join(str(p) for p in z["saat_pencereler"])] if z.get("saat_pencereler") else []) \
            + (["son %s gün%s" % (", ".join(str(p) for p in z["gun_pencereler"]), " (referans günü dahil)" if z.get("gun_dahil") else "")] if z.get("gun_pencereler") else []) \
            + (["son %s ay" % ", ".join(str(p) for p in z["pencereler"])] if z.get("pencereler") else [])
        r = z["referans"]
        ref_metni = ("referans: %s kolonu%s" % (r["kolon"], " (dönemin bitimi; dönem dahil)" if r.get("sonu") else "")) if r["tur"] == "kolon" else \
            "referans: kimliğin kendi son işlem tarihi" if r["tur"] == "son_olay" else \
            "referans: %s (verideki en son tarihin, %s, ertesi)" % (r["tarih"], ek.get("referans_son") or "?")
        parca.append("Pencereler: %s; olay tarihi %s; %s." % ("; ".join(pen), z["kolon"], ref_metni))
    return " ".join(parca)


def isle(klasor, veri, ham, notlar, kaynak, gun_dahil=False):
    """Dil modelinin ham onerisi -> dogrulanmis oneri kaydi. kaynak: dil modeline verilen metnin tamami (sayi denetimi).
    gun_dahil: gun pencereleri referans gununu de saysin (yalniz kodun adayindan, kullanicinin secimiyle gelir)."""
    notlar_metni = "\n".join(notlar or [])
    gorulen = _degerler(klasor, veri)
    kopya = copy.deepcopy({k: v for k, v in veri.items() if k != "baz_oneri"})
    onerilen, adimlar = {}, []
    for i, x in enumerate([a for a in _liste(ham.get("adimlar")) if isinstance(a, dict)][:ADIM_EN_COK]):
        kayit = {"no": i + 1, "tip": str(x.get("tip") or ""), "ad": re.sub(r"\s+", "_", str(x.get("ad") or "").strip())[:40],
                 "gerekce": _temiz(x.get("gerekce"), kaynak, GEREKCE_EN_UZUN), "gecerli": False, "hata": "", "uyari": "", "metin": "", "degisken": 0,
                 "govde": None, "eklenen": ""}
        try:
            govde, ek = _govde(kopya, x, onerilen, gorulen, notlar_metni, gun_dahil)
            adim = B.adim_dogrula(kopya, govde)
            adim["id"] = "o%d" % (i + 1)
            B.cikti_kolonlari(kopya, adim)                       # ciktisi kurulabiliyor mu (ad carpismasi vb.)
            kopya["adimlar"] = list(B._adimlar(kopya)) + [adim]
            onerilen[adim["ad"].upper()] = adim["id"]
            rt_ = ((adim.get("zaman") or {}).get("referans") or {}).get("tur") if B._tip(adim) == "ozetle" else ""
            if rt_ == "sabit" and B.hedef_tanimli(kopya):
                kayit["uyari"] = SIZINTI_UYARISI
            if B._tip(adim) == "ozetle" and (adim.get("zaman") or {}).get("gun_dahil") and B.hedef_tanimli(kopya):
                kayit["uyari"] = " ".join(x for x in (kayit["uyari"], REF_GUNU_UYARISI) if x)
            kayit.update({"gecerli": True, "ad": adim["ad"], "tip": B._tip(adim), "metin": ne_yapar(kopya, adim, ek), "govde": govde,
                          "kaynak": " + ".join(B.ref_adi(kopya, g) for g in B._girdiler(adim)),
                          "degisken": donusum.ozellik_sayisi(adim) if B._tip(adim) == "ozetle" else 0})
        except AdimHatasi as e:
            kayit["hata"] = str(e)[:400]
        except Exception as e:      # pylint: disable=broad-except
            kayit["hata"] = "Adım okunamadı: %s" % str(e)[:200]
        if kayit["tip"] not in B.TIPLER:
            kayit["tip"] = ""
        adimlar.append(kayit)
    sorular = [s for s in (_temiz(s, kaynak, SORU_EN_UZUN) for s in _liste(ham.get("sorular"))[:SORU_EN_COK]) if s]
    return {"yorum": _temiz(ham.get("yorum"), kaynak, YORUM_EN_UZUN), "adimlar": adimlar, "sorular": sorular, "zaman": time.time()}


# ===========================================================================
# ISLEMLER
# ===========================================================================
def _onceki_metni(oneri):
    """Bir onceki oneri, dil modeline (kullanicinin son yazdigina gore DUZELTSIN diye)."""
    if not oneri:
        return ""
    satirlar = ["YORUM: %s" % (oneri.get("yorum") or "")]
    for a in oneri.get("adimlar") or []:
        satirlar.append("%d. %s %s: %s%s" % (a["no"], B.TIPLER.get(a.get("tip"), a.get("tip") or "?"), a.get("ad") or "",
                                            a.get("metin") or "", (" [ALINAMADI: %s]" % a["hata"]) if a.get("hata") else ""))
    return "\n".join(satirlar)


def yaz(durum, not_metni=""):
    """Dil modeli oneriyi yazar (istek icinde). not_metni: kullanicinin yazdigi (birikir; her yazdirmada HEPSI gider)."""
    from fe_agent import llm as llm_mod
    klasor = ks._klasor(durum)
    not_metni = re.sub(r"[ \t]+", " ", str(not_metni or "")).strip()[:NOT_EN_UZUN]

    def not_ekle(veri):
        if not ks.calisilan_tablolar(veri):
            raise AdimHatasi("Önce en az bir tablo ekleyin.")
        kayit = veri.setdefault("baz_oneri", {})
        if not_metni:
            notlar = kayit.setdefault("notlar", [])
            if not notlar or notlar[-1] != not_metni:
                notlar.append(not_metni)
            del notlar[:-NOT_EN_COK]
    ks._guncelle(klasor, not_ekle)
    veri = ks._oku(klasor)
    for ad_ in ks.calisilan_tablolar(veri):          # tablo degistiyse (kolon ozeti gecersiz) oneri eski sayilara dayanmasin
        ks.ozet_gecerli_iste((veri.get("tablo") or {}).get(ad_), ad_)
    kayit = veri.get("baz_oneri") or {}
    notlar = list(kayit.get("notlar") or [])
    bilgi, mevcut, onceki = bilgi_metni(klasor, veri), mevcut_metni(veri), _onceki_metni(kayit.get("oneri"))
    ham, hata = llm_mod.baz_tablo_oner(bilgi, mevcut, notlar, onceki, GUN_SECENEK, AY_SECENEK)
    if not isinstance(ham, dict):
        raise AdimHatasi("Dil modeli öneri yazamadı: %s. Yazdıklarınız kaydedildi; yeniden deneyebilirsiniz." % str(hata or "cevap okunamadı")[:200])
    secenekler = " ".join(str(x) for x in GUN_SECENEK + AY_SECENEK)
    oneri = isle(klasor, veri, ham, notlar, "\n".join([bilgi, mevcut, onceki, secenekler] + notlar))
    if not (oneri["yorum"] or oneri["adimlar"] or oneri["sorular"]):
        raise AdimHatasi("Dil modeli bu bilgilerle bir öneri çıkaramadı. Tablonun ne tuttuğunu ve baz tabloda ne istediğinizi yazıp yeniden deneyin.")

    def islev(v):
        v.setdefault("baz_oneri", {})["oneri"] = oneri
    ks._guncelle(klasor, islev)
    return oneri


def _gercek_ref(veri, ref, oneri):
    """Onerideki «o1» gibi ONERI ICI kaynagi sayfaya EKLENMIS adimin kimligine cevirir."""
    if ref.get("tur") != "adim" or not re.match(r"^o\d+$", str(ref.get("id") or "")):
        return ref
    onceki = next((a for a in oneri["adimlar"] if "o%d" % a["no"] == ref["id"]), None)
    if not onceki or not onceki.get("eklenen") or not any(a["id"] == onceki["eklenen"] for a in B._adimlar(veri)):
        raise AdimHatasi("Bu adım «%s» adımının çıktısını kullanıyor; önce onu ekleyin." % ((onceki or {}).get("ad") or "önceki"))
    return {"tur": "adim", "id": onceki["eklenen"]}


def ekle(durum, no=None):
    """Onerilen adimi (no) ya da ALINABILEN HEPSINI (no None) sayfanin adimlarina ekler. Doner: eklenen adim kimlikleri."""
    klasor = ks._klasor(durum)
    eklenen = []
    while True:
        veri = ks._oku(klasor)
        oneri = (veri.get("baz_oneri") or {}).get("oneri") or {}
        mevcut = set(a["id"] for a in B._adimlar(veri))
        adaylar = [a for a in oneri.get("adimlar") or [] if a.get("gecerli") and a.get("eklenen") not in mevcut
                   and (no is None or a["no"] == int(no))]
        if not adaylar:
            if no is not None and not eklenen:
                raise AdimHatasi("Bu adım eklenemiyor (alınamaz durumda ya da zaten eklendi).")
            break
        a = adaylar[0]
        govde = copy.deepcopy(a["govde"])
        for alan_ in ("kaynak", "sol", "sag"):
            if alan_ in govde:
                govde[alan_] = _gercek_ref(veri, govde[alan_], oneri)
        id_ = B.kaydet(durum, govde)
        eklenen.append(id_)

        def islev(v, _no=a["no"], _id=id_):
            for x in ((v.get("baz_oneri") or {}).get("oneri") or {}).get("adimlar") or []:
                if x["no"] == _no:
                    x["eklenen"] = _id
        ks._guncelle(klasor, islev)
        if no is not None:
            break
    return eklenen


def sil(durum):
    """Oneriyi ve yazilanlari siler (sayfaya eklenmis adimlar DURUR)."""
    ks._guncelle(ks._klasor(durum), lambda v: v.pop("baz_oneri", None))


def not_sil(durum):
    ks._guncelle(ks._klasor(durum), lambda v: (v.get("baz_oneri") or {}).pop("notlar", None))


def alan(veri):
    """Sayfaya giden: {"notlar", "oneri": {"yorum", "sorular", "zaman", "adimlar": [{"no", "tip", "tip_adi", "ad", "kaynak",
    "metin", "degisken", "gerekce", "gecerli", "hata", "eklendi"}]}, "ozetsiz": kolon ozeti olmayan tablolar}."""
    kayit = veri.get("baz_oneri") or {}
    oneri = kayit.get("oneri")
    mevcut = set(a["id"] for a in B._adimlar(veri))
    cikti = {"notlar": list(kayit.get("notlar") or []), "oneri": None, "not_en_uzun": NOT_EN_UZUN,
             "ozetsiz": [ks.gorunen_ad(t) for t in ks.calisilan_tablolar(veri) if not (((veri.get("tablo") or {}).get(t) or {}).get("ozet") or {}).get("satir")]}
    if oneri:
        cikti["oneri"] = {"yorum": oneri.get("yorum") or "", "sorular": list(oneri.get("sorular") or []), "zaman": oneri.get("zaman") or 0,
                          "kip": oneri.get("kip") or "", "degisken": oneri.get("degisken") or 0,      # (baz tablo plani: "kod" | "llm"; fe_agent/baz_plan.py)
                          "adimlar": [{"no": a["no"], "tip": a.get("tip") or "", "tip_adi": B.TIPLER.get(a.get("tip"), "Bilinmiyor"), "ad": a.get("ad") or "",
                                       "kaynak": a.get("kaynak") or "", "metin": a.get("metin") or "", "degisken": a.get("degisken") or 0,
                                       "gerekce": a.get("gerekce") or "", "gecerli": bool(a.get("gecerli")), "hata": a.get("hata") or "",
                                       "uyari": a.get("uyari") or "", "eklendi": bool(a.get("eklenen") and a["eklenen"] in mevcut)} for a in oneri.get("adimlar") or []]}
    return cikti
