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
  - arama        : veritabaninin kendi katalogundan (Oracle: ALL_TABLES ve
                   ALL_VIEWS; digerleri: INFORMATION_SCHEMA.TABLES)

HANGI BAGLANTILAR
  Baglanti adi kullanicidan istenmez. Kaynaklari:
    1. erisilen projelerdeki veri setlerinin tanimi (SQL tipindeki veri
       setinin "connection" alani),
    2. Dataiku'nun baglanti adlari listesi (surum destekliyorsa).

YETKI
  Sorgular webapp'in arka ucunun kimligiyle ve baglantinin veritabani
  hesabiyla calisir. Baglanti kullanilamiyorsa ya da tablo o hesaba kapaliysa
  veritabaninin verdigi neden ekrana yazilir.

AD
  Sayfada sunucu tablosunun adi "sql:<baglanti>:<SEMA>.<TABLO>" dur
  (Dataiku veri setlerinin "PROJE.TABLO" adiyla karismasin diye).

GUVENLIK
  SQL'e giren her ad (sema, tablo) harf / rakam / _ $ # disinda karakter
  iceremez; arama metni ayni kumeye indirgenir. Baska metin SQL'e girmez.
"""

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

_AD = re.compile(r"^[A-Za-z_][A-Za-z0-9_$#]{0,127}$")

_KILIT = threading.RLock()
_BILDIRILEN = {}            # baglanti adi -> tip (arka ucun veri seti taramasindan)
_BAGLANTI = {"zaman": 0.0, "liste": None}
_OKUNAN = {}                # (ad, limit) -> (zaman, df)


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
                   key=lambda b: (b["tip"] != "Oracle", b["ad"]))
    with _KILIT:
        _BAGLANTI.update(zaman=time.time(), liste=liste)
    return list(liste)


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


def oku(ad, limit):
    """Sunucu tablosunun ILK `limit` SATIRI (tablo bastan sona okunmaz). Kisa sure bellekte tutulur."""
    baglanti, sema, tablo = ad_coz(ad)
    limit = int(limit) if limit and int(limit) > 0 else 0
    if not limit:
        raise AdimHatasi("Sunucu tablosu baştan sona okunmaz; yalnız ilk satırları çekilir.")
    anahtar = (str(ad), limit)
    with _KILIT:
        kayit = _OKUNAN.get(anahtar)
        if kayit and time.time() - kayit[0] <= OKUMA_OMRU_SN:
            return kayit[1].copy()
    df = _ilk_satirlar(baglanti, _tip(baglanti), sema, tablo, limit)
    with _KILIT:
        while len(_OKUNAN) >= OKUMA_KAPASITE:
            _OKUNAN.pop(min(_OKUNAN, key=lambda k: _OKUNAN[k][0]), None)
        _OKUNAN[anahtar] = (time.time(), df)
    return df.copy()


def bul(sema, tablo, limit):
    """"SEMA.TABLO" hangi baglantida okunuyorsa: (ad, ilk satirlar). Hicbirinde okunamazsa nedenleriyle AdimHatasi."""
    liste = baglantilar()[:BAGLANTI_EN_COK]
    if not liste:
        raise AdimHatasi("«%s.%s» bir Dataiku veri seti değil; sunucuda aramak için kullanabileceğim bir veritabanı "
                         "bağlantısı da bulamadım. Bu projede o bağlantıyı kullanan en az bir veri seti olmalı." % (sema, tablo))
    nedenler = []
    for b in liste:
        try:
            df = _ilk_satirlar(b["ad"], b["tip"], sema, tablo, limit)
        except Exception as e:  # pylint: disable=broad-except
            nedenler.append("%s: %s" % (b["ad"], _hata_metni(e)))
            continue
        ad = ad_kur(b["ad"], sema, tablo)
        with _KILIT:
            _OKUNAN[(ad, int(limit))] = (time.time(), df)
        return ad, df.copy()
    raise AdimHatasi("«%s.%s» bir Dataiku veri seti değil ve sunucuda da okunamadı. %s"
                     % (sema, tablo, " | ".join(nedenler[:4])))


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


def ara(metin, haric=()):
    """Sunucudaki tablolari adindan arar. metin: "PARCA" ya da "SEMA.PARCA" ya da "SEMA.".
    Doner: {"sonuc": [{"ad", "sema", "tablo", "tur", "baglanti"}], "fazla", "baglanti_sayisi", "hatalar"}."""
    ham = re.sub(r"[^A-Za-z0-9_$#.]", "", str(metin or ""))
    sema_p, _, tablo_p = ham.rpartition(".")
    sema_p = sema_p.split(".")[-1]
    if len(sema_p) + len(tablo_p) < ARAMA_EN_AZ:
        raise AdimHatasi("Sunucuda aramak için tablo adından en az %d harf yazın (ŞEMA.TABLO biçiminde de yazabilirsiniz)."
                         % ARAMA_EN_AZ)
    liste = baglantilar()[:BAGLANTI_EN_COK]
    if not liste:
        raise AdimHatasi("Sunucuda aramak için kullanabileceğim bir veritabanı bağlantısı bulamadım. "
                         "Bu projede o bağlantıyı kullanan en az bir veri seti olmalı.")
    haric = set(haric or ())
    sonuc, hatalar, fazla = [], [], False
    for b in liste:
        try:
            df = _calistir(b["ad"], _arama_sql(b["tip"], sema_p, tablo_p, ARAMA_EN_COK + 1))
        except Exception as e:  # pylint: disable=broad-except
            hatalar.append({"baglanti": b["ad"], "hata": _hata_metni(e)})
            continue
        satirlar = list(df.itertuples(index=False, name=None))
        if len(satirlar) > ARAMA_EN_COK:
            fazla = True
            satirlar = satirlar[:ARAMA_EN_COK]
        for s in satirlar:
            sema, tablo = str(s[0]).strip(), str(s[1]).strip()
            if not _AD.match(sema) or not _AD.match(tablo):
                continue        # adi SQL'e guvenle yazilamayan tablo listelenmez
            ad = ad_kur(b["ad"], sema, tablo)
            if ad in haric:
                continue
            tur = str(s[2] if len(s) > 2 else "").upper()
            sonuc.append({"ad": ad, "sema": sema, "tablo": tablo, "baglanti": b["ad"],
                          "tur": "görünüm" if tur.startswith("V") else "tablo"})
    if len(sonuc) > ARAMA_EN_COK:
        fazla = True
        sonuc = sonuc[:ARAMA_EN_COK]
    return {"sonuc": sonuc, "fazla": fazla, "baglanti_sayisi": len(liste), "hatalar": hatalar,
            "en_cok": ARAMA_EN_COK}
