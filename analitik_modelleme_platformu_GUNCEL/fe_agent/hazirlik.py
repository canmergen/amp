# -*- coding: utf-8 -*-
"""fe_agent/hazirlik.py - HAZIRLIK ADIMLARI: tablonun, kolon ozetinden ONCE, kullanicinin belirledigi SIRAYLA uygulanan
adimlari (saf kurallar; veri okumaz).

Onceden iki ayri bolum vardi ve sirasi sabitti: once «yeni kolonlar», sonra «on filtre». Artik TEK bir sirali liste var;
her adim turu hic, bir kez ya da istendigi kadar kullanilir ve adimlar yukaridan asagi, eklendigi sirayla okunur:
    adim = {"tur": "kolon",  "tanim": <duzenleme tanimi>}           yeni kolon (fe_agent/duzenleme.py)
         | {"tur": "filtre", "kosullar": [<on_filtre kosullari>]}   satir filtresi (kosullar VE ile bagli; fe_agent/on_filtre.py)
KURAL: bir adim yalniz KAYNAK kolonlara ve KENDINDEN ONCEKI adimlarin urettigi yeni kolonlara bakabilir. Yeni kolon artik
onceki bir yeni kolondan da uretilebilir (zincir).

HESAP SIRASI: adimlarin hepsi satir satir calisir (yeni kolon o satirin degerlerinden hesaplanir, filtre o satira bakar; hicbiri
baska satirlara bakmaz). Bu yuzden «yeni kolonlar tanim sirasiyla, sonra butun filtreler» hesabi, adimlarin yazildigi sirayla
hesaplanmasiyla AYNI sonucu verir (filtre, baktigi kolon var oldugu surece nerede uygulanirsa uygulansin ayni satirlari birakir).
Isler bu yuzden iki duz liste alir: turetler(adimlar) (sirali) ve filtre(adimlar) (duz); adim sirasi ekrandaki okuma sirasidir
ve «adim ustundekilere bakar» kuralini belirler. Spark filtreyi okuma asamasina kendisi iter: hiz farki da olmaz.

Rol secimi (tekil kimlik, hedef, donem, segment) adim DEGILDIR: veriyi degistirmez, adimlarin urettigi SON kolon listesinden
secilir.
"""
from fe_agent import duzenleme, on_filtre

EN_COK_ADIM = 30
TUR_ADI = {"kolon": "Yeni kolon", "filtre": "Filtre"}


def _bakilan(adim):
    """Ham (dogrulanmamis) adimin baktigi kolon adlari (hata mesaji icin; bozuk girdide bos)."""
    try:
        if adim.get("tur") == "filtre":
            return [str(k.get("kolon") or "") for k in adim.get("kosullar") or [] if isinstance(k, dict)]
        t = adim.get("tanim") or {}
        if duzenleme.tur(t) == "kural":
            return [str(k.get("kolon") or "") for kural in t.get("kurallar") or [] for k in (kural or {}).get("kosullar") or [] if isinstance(k, dict)]
        return [str(t.get("kolon") or ""), str(t.get("kolon2") or "")]
    except Exception:           # pylint: disable=broad-except
        return []


def dogrula(adimlar, turler, kolonlar, kolon_olur=True):
    """Adimlari SIRAYLA dogrular; TEMIZ halini doner (bos filtre adimi atilir). Hata -> ValueError (mesaj kullaniciya gider;
    hangi adimda oldugu yazar). kolonlar: tablonun KAYNAK kolonlari; turler: onlarin turleri. kolon_olur False ise yeni kolon
    adimi kabul edilmez (sade tablonun kendi sekmesi, sunucu tablosu)."""
    if adimlar in (None, ""):
        return []
    if not isinstance(adimlar, (list, tuple)):
        raise ValueError("Hazırlık adımları liste olmalı.")
    if len(adimlar) > EN_COK_ADIM:
        raise ValueError("En çok %d hazırlık adımı tanımlanabilir." % EN_COK_ADIM)
    var = [str(k) for k in kolonlar or []]
    turler = dict((k, v) for k, v in (turler or {}).items() if k in var)
    sonraki = [str(((a or {}).get("tanim") or {}).get("ad") or "").strip() if isinstance(a, dict) and a.get("tur") == "kolon" else "" for a in adimlar]
    temiz, kolon_say, kosul_say = [], 0, 0
    for i, a in enumerate(adimlar):
        if not isinstance(a, dict) or a.get("tur") not in TUR_ADI:
            raise ValueError("%d. adım geçersiz." % (i + 1))
        try:
            if a["tur"] == "kolon":
                if not kolon_olur:
                    raise ValueError("Yeni kolon yalnız kaynak Dataiku veri setinde tanımlanır.")
                kolon_say += 1
                if kolon_say > duzenleme.EN_COK_TURET:
                    raise ValueError("En çok %d yeni kolon tanımlanabilir." % duzenleme.EN_COK_TURET)
                t = duzenleme.dogrula([a.get("tanim")], turler, var)[0]
                temiz.append({"tur": "kolon", "tanim": t})
                var = var + [t["ad"]]
                turler[t["ad"]] = duzenleme.cikti_turu(t, turler)
            else:
                k = on_filtre.dogrula(a.get("kosullar"), turler, var)
                if not k:
                    continue
                kosul_say += len(k)
                if kosul_say > on_filtre.EN_COK_KOSUL:
                    raise ValueError("Filtre adımlarında toplam en çok %d koşul yazılabilir." % on_filtre.EN_COK_KOSUL)
                temiz.append({"tur": "filtre", "kosullar": k})
        except ValueError as e:
            # adim, kendinden SONRA tanimlanan bir yeni kolona bakiyorsa neden budur: ne yapilacagi soylenir
            ileride = [b for b in _bakilan(a) if b and b not in var and b in sonraki[i + 1:]]
            if ileride:
                raise ValueError("%d. adım «%s» kolonuna bakıyor ama o kolon daha sonraki bir adımda üretiliyor. Bir adım yalnız üstündeki adımların "
                                 "ürettiği kolonlara bakabilir: adımı aşağı taşıyın ya da yeni kolonun adımını yukarı alın." % (i + 1, ileride[0]))
            raise ValueError("%d. adım: %s" % (i + 1, e))
    return temiz


def turetler(adimlar):
    """Yeni kolon tanimlari, adim sirasiyla (islerin «turet» listesi)."""
    return [dict(a["tanim"]) for a in adimlar or [] if a.get("tur") == "kolon"]


def filtre(adimlar):
    """Butun filtre adimlarinin kosullari, tek duz liste (islerin «filtre» listesi; hepsi VE ile bagli)."""
    return [dict(k) for a in adimlar or [] if a.get("tur") == "filtre" for k in a.get("kosullar") or []]


def eskiden(turet, filtre_):
    """Adim listesi olmayan ESKI kayit (yeni kolonlar + tek on filtre): ayni sonucu veren adimlar (once yeni kolonlar, sonra
    kosullarin hepsi tek filtre adiminda)."""
    adimlar = [{"tur": "kolon", "tanim": dict(t)} for t in turet or []]
    if filtre_:
        adimlar.append({"tur": "filtre", "kosullar": [dict(k) for k in filtre_]})
    return adimlar


def turet_degistir(adimlar, turet):
    """ESKI YAZIM (yeni kolonlarin TAM sirali listesi verilir; or. dil modelinin onerisi uygulanirken): adimlara islenir. Yeni
    kolon adimlarinin YERLERI korunur ve verilen liste o yerlere SIRAYLA yazilir (adi degisen kolon yerinde kalir); fazla gelen
    tanim SONA eklenir, fazla kalan yer silinir. Listede artik olmayan yeni kolona bakan filtre kosullari da duser (eski
    davranis: var olmayan kolonun kosulu sayilmazdi)."""
    turet = [t for t in turet or [] if isinstance(t, dict)]
    yeni_adlar = set(str(t.get("ad") or "").strip() for t in turet)
    cikan = set(a["tanim"]["ad"] for a in adimlar or [] if a.get("tur") == "kolon" and a["tanim"]["ad"] not in yeni_adlar)
    sira, cikti = list(turet), []
    for a in adimlar or []:
        if a.get("tur") == "kolon":
            if sira:
                cikti.append({"tur": "kolon", "tanim": sira.pop(0)})
        else:
            kalan = [k for k in a.get("kosullar") or [] if k.get("kolon") not in cikan]
            if kalan:
                cikti.append({"tur": "filtre", "kosullar": kalan})
    return cikti + [{"tur": "kolon", "tanim": t} for t in sira]


def filtre_degistir(adimlar, filtre_):
    """ESKI YAZIM (kosullarin TAM duz listesi verilir; TEMIZ bicimde): adimlara islenir. Var olan kosul kendi adiminda kalir,
    listede olmayan cikarilir, yeni gelenler SON adim filtreyse ona, degilse sona eklenen yeni bir filtre adimina yazilir."""
    kalan = [dict(k) for k in filtre_ or []]
    cikti = []
    for a in adimlar or []:
        if a.get("tur") != "filtre":
            cikti.append(a)
            continue
        tutulan = []
        for k in a.get("kosullar") or []:
            if k in kalan:
                kalan.remove(k)
                tutulan.append(k)
        if tutulan:
            cikti.append({"tur": "filtre", "kosullar": tutulan})
    if kalan:
        if cikti and cikti[-1].get("tur") == "filtre":
            cikti[-1] = {"tur": "filtre", "kosullar": list(cikti[-1]["kosullar"]) + kalan}
        else:
            cikti.append({"tur": "filtre", "kosullar": kalan})
    return cikti


def metin(adim):
    """Adimin okunur tek satiri."""
    if adim.get("tur") == "kolon":
        return "%s: %s" % (adim["tanim"]["ad"], duzenleme.aciklama(adim["tanim"]))
    return on_filtre.metin(adim.get("kosullar") or [])


def kolonlar_adimda(adimlar, kaynak):
    """Her adimin BAKABILDIGI kolonlar ([adim sirasi -> kolon adlari]): kaynak kolonlar + o adimdan ONCE uretilen yeni kolonlar.
    Son eleman: butun adimlardan sonraki kolon listesi (yeni adim ve roller icin)."""
    var, cikti = [str(k) for k in kaynak or []], []
    for a in adimlar or []:
        cikti.append(list(var))
        if a.get("tur") == "kolon":
            var = var + [a["tanim"]["ad"]]
    return cikti + [list(var)]
