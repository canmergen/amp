# -*- coding: utf-8 -*-
"""fe_agent/sunucu_tablo.py - VERITABANI SUNUCUSUNDAKI TABLOLAR.

Dataiku'da VERI SETI OLARAK TANIMLI OLMAYAN, ama bir veritabani baglantisi
uzerinden SQL ile okunabilen tablolar (SEMA.TABLO). «Kaynak Tablolar»
sayfasinda bunlar da aranir, eklenir ve ilk satirlari gosterilir.

NASIL OKUNUR
  Dataiku'nun SQL calistiricisi (dataiku.SQLExecutor2) ile, baglantinin
  kendisi uzerinden. Sunucuya YALNIZ SELECT gider; hicbir sey yazilmaz,
  Dataiku akisinda veri seti ya da recete OLUSTURULMAZ.

  - ilk satirlar : SELECT * ... (yalniz ilk N satir; tablo bastan sona okunmaz)
  - arama        : TABLO LISTESI (katalog) baglanti basina BIR KEZ okunur,
                   bellekte ve calisma klasorunde tutulur; yazdikca oradan
                   suzulur (sunucuya her harfte sorgu gitmez). Liste hazir
                   degilken «Sunucuda Ara» dogrudan katalogu sorgular
                   (Oracle: ALL_TABLES ve ALL_VIEWS; digerleri:
                   INFORMATION_SCHEMA.TABLES).

HANGI BAGLANTILAR
  Baglanti adi kullanicidan istenmez. Kaynaklari:
    1. erisilen projelerdeki veri setlerinin tanimi (SQL tipindeki veri
       setinin "connection" alani),
    2. Dataiku'nun baglanti adlari listesi (surum destekliyorsa).

YETKI
  Sorgular webapp'in arka ucunun kimligiyle ve baglantinin veritabani
  hesabiyla calisir. KULLANILAMAYAN BAGLANTI (sorgu izni yok / baglanti yok)
  SESSIZCE ATLANIR ve bir sure yeniden denenmez; ekrana hata olarak yazilmaz.
  Hata yalniz hicbir baglanti kullanilamiyorsa (tek satir) gosterilir.

AYNI TABLO BIRDEN COK BAGLANTIDA
  Ayni SEMA.TABLO birden cok baglantidan gorunuyorsa BIR KEZ listelenir
  (once bu projenin kullandigi baglantilar).

AD
  Sayfada sunucu tablosunun adi "sql:<baglanti>:<SEMA>.<TABLO>" dur
  (Dataiku veri setlerinin "PROJE.TABLO" adiyla karismasin diye).

GUVENLIK
  SQL'e giren her ad (sema, tablo) harf / rakam / _ $ # disinda karakter
  iceremez; arama metni ayni kumeye indirgenir. Baska metin SQL'e girmez.
"""

import json
import re
import threading
import time

from fe_agent.akis_durum import AdimHatasi

ON_EK = "sql:"
# Dataiku'da SQL ile okunan veri seti / baglanti tipleri
SQL_TIPLERI = ("Oracle", "PostgreSQL", "MySQL", "SQLServer", "Teradata", "Snowflake", "Redshift", "BigQuery",
               "Greenplum", "Vertica", "SAPHANA", "Netezza", "Synapse", "Databricks", "Trino", "Athena", "JDBC")
_UST_TIPLER = ("SQLServer", "Synapse", "Teradata")      # SELECT TOP n

ARAMA_EN_AZ = 3             # sunucuda aramak icin en az harf
ARAMA_EN_COK = 200          # bir aramada gosterilen en cok tablo
BAGLANTI_EN_COK = 12        # bir islemde denenen en cok baglanti
BAGLANTI_OMRU_SN = 900.0
OKUMA_OMRU_SN = 900.0
OKUMA_KAPASITE = 6
HATA_EN_UZUN = 200

# TABLO LISTESI (katalog): baglanti basina bir kez okunur; KATALOG_OMRU_SN sonra arka planda tazelenir.
KATALOG_OMRU_SN = 12 * 3600.0
KATALOG_HATA_BEKLEME_SN = 600.0     # okunamayan baglanti bu sure sonra yeniden denenir
KATALOG_EN_COK = 400000             # bir baglantidan okunan en cok tablo (asarsa liste «eksik» sayilir)
KATALOG_DOSYA = "/_sunucu_tablo_listesi.json"
# Oracle'in kendi semalari listeye alinmaz
_ORACLE_SISTEM = ("SYS", "SYSTEM", "XDB", "MDSYS", "CTXSYS", "WMSYS", "ORDSYS", "ORDDATA", "OLAPSYS", "DBSNMP", "OUTLN",
                  "GSMADMIN_INTERNAL", "LBACSYS", "DVSYS", "AUDSYS", "APPQOSSYS", "OJVMSYS")

_AD = re.compile(r"^[A-Za-z_][A-Za-z0-9_$#]{0,127}$")

_KILIT = threading.RLock()
_BILDIRILEN = {}            # baglanti adi -> tip (arka ucun veri seti taramasindan)
_BAGLANTI = {"zaman": 0.0, "liste": None}
_OKUNAN = {}                # (ad, limit) -> (zaman, df)
_ONCELIKLI = set()          # bu projenin veri setlerinin kullandigi baglantilar (aramada once gelir)
_KAPALI = {}                # kullanilamayan baglanti -> zaman (KAPALI_OMRU_SN boyunca atlanir)
KAPALI_OMRU_SN = 3600.0
# Baglantinin KENDISI kullanilamiyor (tabloyla ilgili degil): sorgu izni yok ya da baglanti tanimli degil
_BAGLANTI_HATASI = re.compile(r"may not submit queries|connection\s+'?[^'\s]+'?\s+does not exist|not allowed to (use|query)", re.I)
_KATALOG = {}               # baglanti -> {"durum": "yukleniyor" | "hazir" | "hata", "zaman", "satirlar", "eksik", "hata"}
_KATALOG_DOSYA_OKUNDU = [False]


# ===========================================================================
# AD
# ===========================================================================
def sunucu_mu(ad):
    return str(ad or "").startswith(ON_EK)


def ad_kur(baglanti, sema, tablo):
    return "%s%s:%s.%s" % (ON_EK, baglanti, sema, tablo)


def ad_coz(ad):
    """"sql:<baglanti>:<SEMA>.<TABLO>" -> (baglanti, sema, tablo). Bicim bozuksa AdimHatasi."""
    govde = str(ad or "")[len(ON_EK):]
    baglanti, _, st = govde.rpartition(":")
    sema, _, tablo = st.partition(".")
    if not sunucu_mu(ad) or not baglanti or not _AD.match(sema) or not _AD.match(tablo):
        raise AdimHatasi("«%s» geçerli bir sunucu tablosu adı değil." % ad)
    return baglanti, sema, tablo


def sema_tablo(metin):
    """"SEMA.TABLO" yazildiysa (sema, tablo); degilse (None, None)."""
    parca = str(metin or "").strip().split(".")
    if len(parca) == 2 and _AD.match(parca[0]) and _AD.match(parca[1]):
        return parca[0], parca[1]
    return None, None


def gorunen(ad):
    """Ekranda gorunen ad ve yer: ("SEMA.TABLO", "bağlantı adı")."""
    baglanti, sema, tablo = ad_coz(ad)
    return "%s.%s" % (sema, tablo), baglanti


# ===========================================================================
# BAGLANTILAR
# ===========================================================================
def veri_setinden_bildir(tanim):
    """Bir veri seti taniminda SQL baglantisi varsa kaydeder (arka uc, veri seti listesini tararken cagirir)."""
    try:
        tip = str(tanim.get("type") or "")
        baglanti = str((tanim.get("params") or {}).get("connection") or "")
    except Exception:           # pylint: disable=broad-except
        return
    if baglanti and tip in SQL_TIPLERI:
        with _KILIT:
            if _BILDIRILEN.get(baglanti) != tip:
                _BILDIRILEN[baglanti] = tip
                _BAGLANTI["liste"] = None


def baglantilar(tazele=False):
    """Bilinen SQL baglantilari: [{"ad", "tip"}] (Oracle olanlar once)."""
    with _KILIT:
        if (not tazele and _BAGLANTI["liste"] is not None
                and time.time() - _BAGLANTI["zaman"] <= BAGLANTI_OMRU_SN):
            return list(_BAGLANTI["liste"])
        bulunan = dict(_BILDIRILEN)
    try:
        import dataiku
        istemci = dataiku.api_client()
        try:
            for d in istemci.get_default_project().list_datasets():
                tip = str(d.get("type") or "")
                baglanti = str((d.get("params") or {}).get("connection") or "")
                if baglanti and tip in SQL_TIPLERI:
                    bulunan.setdefault(baglanti, tip)
                    _ONCELIKLI.add(baglanti)
        except Exception:       # pylint: disable=broad-except
            pass
        adlar_al = getattr(istemci, "list_connections_names", None)
        if callable(adlar_al):
            for tip in SQL_TIPLERI:
                try:
                    for ad in adlar_al(tip) or []:
                        bulunan.setdefault(str(ad), tip)
                except Exception:   # pylint: disable=broad-except
                    continue
    except Exception:           # pylint: disable=broad-except
        pass
    liste = sorted(({"ad": a, "tip": t} for a, t in bulunan.items()),
                   key=lambda b: (b["ad"] not in _ONCELIKLI, b["tip"] != "Oracle", b["ad"]))
    with _KILIT:
        _BAGLANTI.update(zaman=time.time(), liste=liste)
    return list(liste)


def _kapali_mi(baglanti):
    with _KILIT:
        z = _KAPALI.get(baglanti)
        if z is None:
            return False
        if time.time() - z > KAPALI_OMRU_SN:
            _KAPALI.pop(baglanti, None)
            return False
        return True


def _baglanti_hatasi(baglanti, e):
    """Hata baglantinin KENDISIYLE ilgiliyse (izin yok / baglanti yok) baglantiyi bir sure kapatir. Doner: oyle mi."""
    if not _BAGLANTI_HATASI.search(str(e) or ""):
        return False
    with _KILIT:
        _KAPALI[baglanti] = time.time()
    return True


def kullanilabilir_baglantilar():
    """Aramada / eklemede denenecek baglantilar: kullanilamadigi gorulenler haric, en cok BAGLANTI_EN_COK."""
    return [b for b in baglantilar() if not _kapali_mi(b["ad"])][:BAGLANTI_EN_COK]


def _tip(baglanti):
    for b in baglantilar():
        if b["ad"] == baglanti:
            return b["tip"]
    return ""


# ===========================================================================
# SQL
# ===========================================================================
def _calistir(baglanti, sql):
    """Tek SELECT'i baglantida calistirir, pandas tablosu doner."""
    from dataiku import SQLExecutor2
    return SQLExecutor2(connection=baglanti).query_to_df(sql)


def _hata_metni(e):
    m = re.sub(r"\s+", " ", str(e) or e.__class__.__name__).strip()
    return m if len(m) <= HATA_EN_UZUN else m[:HATA_EN_UZUN - 1] + "…"


def _ilk_satir_sqlleri(tip, sema, tablo, n):
    hedef = "%s.%s" % (sema, tablo)
    rownum = "SELECT * FROM %s WHERE ROWNUM <= %d" % (hedef, n)
    ust = "SELECT TOP %d * FROM %s" % (n, hedef)
    limit = "SELECT * FROM %s LIMIT %d" % (hedef, n)
    if tip == "Oracle":
        return [rownum]
    if tip in _UST_TIPLER:
        return [ust]
    if tip == "JDBC":           # lehce bilinmiyor: sirayla denenir
        return [limit, rownum, ust]
    return [limit]


def _ilk_satirlar(baglanti, tip, sema, tablo, n):
    son = None
    for sql in _ilk_satir_sqlleri(tip, sema, tablo, int(n)):
        try:
            return _calistir(baglanti, sql)
        except Exception as e:  # pylint: disable=broad-except
            son = e
    raise son


def oku(ad, limit, onbellek=True):
    """Sunucu tablosunun ILK `limit` SATIRI (tablo bastan sona okunmaz). Kisa sure bellekte tutulur
    (onbellek=False: tutulmaz; buyuk okumalar icin)."""
    baglanti, sema, tablo = ad_coz(ad)
    limit = int(limit) if limit and int(limit) > 0 else 0
    if not limit:
        raise AdimHatasi("Sunucu tablosu baştan sona okunmaz; yalnız ilk satırları çekilir.")
    anahtar = (str(ad), limit)
    with _KILIT:
        kayit = _OKUNAN.get(anahtar) if onbellek else None
        if kayit and time.time() - kayit[0] <= OKUMA_OMRU_SN:
            return kayit[1].copy()
    df = _ilk_satirlar(baglanti, _tip(baglanti), sema, tablo, limit)
    if not onbellek:
        return df
    with _KILIT:
        while len(_OKUNAN) >= OKUMA_KAPASITE:
            _OKUNAN.pop(min(_OKUNAN, key=lambda k: _OKUNAN[k][0]), None)
        _OKUNAN[anahtar] = (time.time(), df)
    return df.copy()


def bul(sema, tablo, limit):
    """"SEMA.TABLO" hangi baglantida okunuyorsa: (ad, ilk satirlar). Hicbirinde okunamazsa nedenleriyle AdimHatasi."""
    if not baglantilar():
        raise AdimHatasi("«%s.%s» bir Dataiku veri seti değil; sunucuda aramak için kullanabileceğim bir veritabanı "
                         "bağlantısı da bulamadım. Bu projede o bağlantıyı kullanan en az bir veri seti olmalı." % (sema, tablo))
    liste = kullanilabilir_baglantilar()
    nedenler = []
    for b in liste:
        try:
            df = _ilk_satirlar(b["ad"], b["tip"], sema, tablo, limit)
        except Exception as e:  # pylint: disable=broad-except
            if not _baglanti_hatasi(b["ad"], e):            # kullanilamayan baglanti neden olarak yazilmaz
                nedenler.append("%s: %s" % (b["ad"], _hata_metni(e)))
            continue
        ad = ad_kur(b["ad"], sema, tablo)
        with _KILIT:
            _OKUNAN[(ad, int(limit))] = (time.time(), df)
        return ad, df.copy()
    raise AdimHatasi("«%s.%s» bir Dataiku veri seti değil ve sunucuda da okunamadı. %s"
                     % (sema, tablo, " | ".join(nedenler[:4]) or "Kullanabildiğim bir veritabanı bağlantısı yok."))


# ===========================================================================
# TABLO LISTESI (KATALOG)
# ===========================================================================
def _katalog_sql(tip, n):
    if tip == "Oracle":
        return ("SELECT OWNER, OBJECT_NAME, OBJECT_TYPE FROM ALL_OBJECTS WHERE OBJECT_TYPE IN ('TABLE', 'VIEW') "
                "AND OWNER NOT IN (%s) AND ROWNUM <= %d" % (", ".join("'%s'" % x for x in _ORACLE_SISTEM), n))
    govde = "TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE FROM INFORMATION_SCHEMA.TABLES"
    if tip in _UST_TIPLER:
        return "SELECT TOP %d %s" % (n, govde)
    return "SELECT %s LIMIT %d" % (govde, n)


def _kalici_oku():
    """Calisma klasorundeki tablo listesi ({baglanti: {"zaman", "satirlar", "eksik"}}); yoksa {}."""
    try:
        from fe_agent import spark_is
        from fe_agent.akis_durum import _folder
        veri = spark_is.json_oku(_folder(), KATALOG_DOSYA)
        return veri if isinstance(veri, dict) else {}
    except Exception:           # pylint: disable=broad-except
        return {}


def _kalici_yaz():
    try:
        from fe_agent.akis_durum import metin_yaz
        with _KILIT:
            veri = {b: {"zaman": k["zaman"], "eksik": bool(k.get("eksik")), "satirlar": k["satirlar"]}
                    for b, k in _KATALOG.items() if k.get("durum") == "hazir"}
        metin_yaz(KATALOG_DOSYA, json.dumps(veri, ensure_ascii=False))
    except Exception:           # pylint: disable=broad-except
        pass


def _katalog_yukle(b):
    """Bir baglantinin tablo listesini okur (tek sorgu). Onceki liste, yenisi gelene kadar kullanilir."""
    try:
        df = _calistir(b["ad"], _katalog_sql(b["tip"], KATALOG_EN_COK + 1))
        satirlar = []
        for s in df.itertuples(index=False, name=None):
            sema, tablo = str(s[0]).strip(), str(s[1]).strip()
            if _AD.match(sema) and _AD.match(tablo):        # adi SQL'e guvenle yazilamayan tablo listelenmez
                satirlar.append([sema, tablo, "V" if str(s[2] if len(s) > 2 else "").upper().startswith("V") else "T"])
        eksik = len(df) > KATALOG_EN_COK
        satirlar.sort()
        with _KILIT:
            _KATALOG[b["ad"]] = {"durum": "hazir", "zaman": time.time(), "satirlar": satirlar, "eksik": eksik, "hata": ""}
        _kalici_yaz()
    except Exception as e:      # pylint: disable=broad-except
        _baglanti_hatasi(b["ad"], e)
        with _KILIT:
            onceki = _KATALOG.get(b["ad"]) or {}
            if onceki.get("satirlar"):                      # eski liste kullanilmaya devam eder
                _KATALOG[b["ad"]] = dict(onceki, durum="hazir", hata=_hata_metni(e), deneme=time.time(), yukleniyor=False)
            else:
                _KATALOG[b["ad"]] = {"durum": "hata", "zaman": time.time(), "satirlar": [], "eksik": False,
                                     "hata": _hata_metni(e)}


def _katalog_calistir(tazele, esli):
    liste = kullanilabilir_baglantilar()
    with _KILIT:
        if not _KATALOG_DOSYA_OKUNDU[0]:
            _KATALOG_DOSYA_OKUNDU[0] = True
            for ad, k in _kalici_oku().items():
                if ad not in _KATALOG and isinstance(k, dict) and isinstance(k.get("satirlar"), list):
                    _KATALOG[ad] = {"durum": "hazir", "zaman": float(k.get("zaman") or 0), "satirlar": k["satirlar"],
                                    "eksik": bool(k.get("eksik")), "hata": ""}
        simdi = time.time()
        gereken = []
        for b in liste:
            k = _KATALOG.get(b["ad"])
            if k and k.get("yukleniyor"):
                continue
            if k and not tazele:
                if k["durum"] == "hazir" and simdi - max(k["zaman"], k.get("deneme") or 0) <= KATALOG_OMRU_SN:
                    continue
                if k["durum"] == "hata" and simdi - k["zaman"] <= KATALOG_HATA_BEKLEME_SN:
                    continue
            # eski liste (varsa) yenisi gelene kadar kullanilir
            _KATALOG[b["ad"]] = dict(k or {"durum": "yukleniyor", "zaman": simdi, "satirlar": [], "eksik": False, "hata": ""},
                                     yukleniyor=True)
            if not (k and k.get("durum") == "hazir"):
                _KATALOG[b["ad"]]["durum"] = "yukleniyor"
            gereken.append(b)
    # SIRAYLA okunur (ayni anda birden cok katalog taramasi veritabanini yormasin); once projenin kendi baglantilari.
    for b in gereken:
        _katalog_yukle(b)


def katalog_hazirla(tazele=False, esli=False):
    """Bilinen baglantilarin tablo listesini (yoksa ya da eskidiyse) ARKA PLANDA okur. Beklemez."""
    if esli:
        _katalog_calistir(tazele, True)
    else:
        threading.Thread(target=_katalog_calistir, args=(tazele, False), daemon=True).start()


def _katalog_durumu(baglanti):
    """(durum, satirlar): "hazir" (liste kullanilabilir), "yukleniyor", "hata" ya da "yok"."""
    with _KILIT:
        k = _KATALOG.get(baglanti)
        if not k:
            return "yok", []
        if k["durum"] == "hazir" and not k.get("eksik"):
            return "hazir", k["satirlar"]
        if k["durum"] == "hazir":
            return "eksik", []
        return k["durum"], []


def _bellekte_ara(satirlar, sema_p, tablo_p, n):
    """Tablo listesinde arama: adi yazilanla BASLAYAN once, sonra kisa adli olan. Doner: en cok n + 1 satir."""
    sema_b, tablo_b = sema_p.upper(), tablo_p.upper()
    bulunan = []
    for sema, tablo, tur in satirlar:
        if sema_b and sema.upper() != sema_b:
            continue
        tb = tablo.upper()
        if tablo_b and tablo_b not in tb:
            continue
        bulunan.append((not tb.startswith(tablo_b), len(tablo), sema, tablo, tur))
    bulunan.sort()
    return [(s[2], s[3], s[4]) for s in bulunan[:n + 1]]


# ===========================================================================
# ARAMA
# ===========================================================================
def _benzer(kolon, parca):
    """kolon LIKE '%PARCA%' (alt cizgi tek karakter joker'i sayilmasin diye kacirilir)."""
    return "UPPER(%s) LIKE '%%%s%%' ESCAPE '!'" % (kolon, parca.upper().replace("_", "!_"))


def _arama_sql(tip, sema_p, tablo_p, n):
    if tip == "Oracle":
        def kosul(ad_kolonu):
            k = []
            if sema_p:
                k.append("OWNER = '%s'" % sema_p.upper())
            if tablo_p:
                k.append(_benzer(ad_kolonu, tablo_p))
            return " AND ".join(k)
        return ("SELECT * FROM (SELECT OWNER, TABLE_NAME, 'T' AS TUR FROM ALL_TABLES WHERE %s "
                "UNION ALL SELECT OWNER, VIEW_NAME, 'V' AS TUR FROM ALL_VIEWS WHERE %s ORDER BY 1, 2) "
                "WHERE ROWNUM <= %d" % (kosul("TABLE_NAME"), kosul("VIEW_NAME"), n))
    k = []
    if sema_p:
        k.append("UPPER(TABLE_SCHEMA) = '%s'" % sema_p.upper())
    if tablo_p:
        k.append(_benzer("TABLE_NAME", tablo_p))
    govde = "TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE FROM INFORMATION_SCHEMA.TABLES WHERE %s ORDER BY 1, 2" % " AND ".join(k)
    if tip in _UST_TIPLER:
        return "SELECT TOP %d %s" % (n, govde)
    return "SELECT %s LIMIT %d" % (govde, n)


def ara(metin, haric=(), oneri=False):
    """Sunucudaki tablolari adindan arar. metin: "PARCA" ya da "SEMA.PARCA" ya da "SEMA.".

    Tablo listesi bellekteyse ORADAN suzulur (sunucuya sorgu gitmez). Degilse:
      - oneri=True (yazarken gelen istek) ve sema yazilmadiysa sunucu SORGULANMAZ (her harfte butun katalogu
        taramak cok uzun surer); "hazirlaniyor" doner, liste hazir olunca sonuc gelir,
      - aksi halde (sema yazildi ya da «Sunucuda Ara»ya basildi) katalog dogrudan sorgulanir.
    Doner: {"sonuc": [{"ad", "sema", "tablo", "tur", "baglanti"}], "fazla", "baglanti_sayisi", "hatalar",
            "hazirlaniyor"}."""
    ham = re.sub(r"[^A-Za-z0-9_$#.]", "", str(metin or ""))
    sema_p, _, tablo_p = ham.rpartition(".")
    sema_p = sema_p.split(".")[-1]
    if len(sema_p) + len(tablo_p) < ARAMA_EN_AZ:
        raise AdimHatasi("Sunucuda aramak için tablo adından en az %d harf yazın (ŞEMA.TABLO biçiminde de yazabilirsiniz)."
                         % ARAMA_EN_AZ)
    if not baglantilar():
        raise AdimHatasi("Sunucuda aramak için kullanabileceğim bir veritabanı bağlantısı bulamadım. "
                         "Bu projede o bağlantıyı kullanan en az bir veri seti olmalı.")
    liste = kullanilabilir_baglantilar()
    # sayfaya eklenmis tablolar (hangi baglantidan eklendiyse eklensin) sonuclarda gelmez
    haric_st = set()
    for h in haric or ():
        try:
            _b, hs, ht = ad_coz(h)
            haric_st.add((hs.upper(), ht.upper()))
        except AdimHatasi:
            continue
    sonuc, hatalar, fazla, hazirlaniyor = [], [], False, False
    gorulen, aranan = set(), 0
    for b in liste:
        durum, katalog = _katalog_durumu(b["ad"])
        if durum == "hazir":
            satirlar = _bellekte_ara(katalog, sema_p, tablo_p, ARAMA_EN_COK)
        elif oneri and not sema_p and durum in ("yok", "yukleniyor"):
            hazirlaniyor = True
            continue
        else:
            try:
                df = _calistir(b["ad"], _arama_sql(b["tip"], sema_p, tablo_p, ARAMA_EN_COK + 1))
            except Exception as e:  # pylint: disable=broad-except
                if not _baglanti_hatasi(b["ad"], e):
                    hatalar.append({"baglanti": b["ad"], "hata": _hata_metni(e)})
                continue
            satirlar = list(df.itertuples(index=False, name=None))
        aranan += 1
        if len(satirlar) > ARAMA_EN_COK:
            fazla = True
            satirlar = satirlar[:ARAMA_EN_COK]
        for s in satirlar:
            sema, tablo = str(s[0]).strip(), str(s[1]).strip()
            if not _AD.match(sema) or not _AD.match(tablo):
                continue        # adi SQL'e guvenle yazilamayan tablo listelenmez
            ad = ad_kur(b["ad"], sema, tablo)
            # AYNI SEMA.TABLO birden cok baglantidan gorunuyorsa BIR KEZ listelenir (ilk bulunan baglantiyla)
            anahtar = (sema.upper(), tablo.upper())
            if anahtar in gorulen:
                continue
            gorulen.add(anahtar)
            if anahtar in haric_st:
                continue
            tur = str(s[2] if len(s) > 2 else "").upper()
            sonuc.append({"ad": ad, "sema": sema, "tablo": tablo, "baglanti": b["ad"],
                          "tur": "görünüm" if tur.startswith("V") else "tablo"})
    if len(sonuc) > ARAMA_EN_COK:
        fazla = True
        sonuc = sonuc[:ARAMA_EN_COK]
    if hazirlaniyor or any(_katalog_durumu(b["ad"])[0] == "yok" for b in kullanilabilir_baglantilar()):
        katalog_hazirla()       # liste yoksa arka planda okunmaya baslar (beklenmez)
    # HATA yalniz hicbir baglantida aranamadiysa ve sonuc yoksa gosterilir (tek satir); bir baglanti sonuc
    # verdiyse digerlerinin hatasi ekrana yazilmaz.
    if aranan or sonuc or hazirlaniyor:
        hatalar = []
    elif not hatalar:
        hatalar = [{"baglanti": "", "hata": "Kullanabildiğim bir veritabanı bağlantısı yok (bilinen bağlantılara sorgu izni verilmemiş)."}]
    else:
        hatalar = hatalar[:1]
    return {"sonuc": sonuc, "fazla": fazla, "baglanti_sayisi": aranan, "hatalar": hatalar,
            "en_cok": ARAMA_EN_COK, "hazirlaniyor": hazirlaniyor}
