# -*- coding: utf-8 -*-
"""fe_agent/hazirlik.py - HAZIRLIK ADIMLARI: tablonun, kolon ozetinden ONCE, kullanicinin belirledigi SIRAYLA uygulanan
adimlari (saf kurallar; veri okumaz).

Onceden iki ayri bolum vardi ve sirasi sabitti: once «yeni kolonlar», sonra «on filtre». Artik TEK bir sirali liste var;
her adim turu hic, bir kez ya da istendigi kadar kullanilir ve adimlar yukaridan asagi, eklendigi sirayla okunur:
    adim = {"tur": "kolon",  "tanim": <duzenleme tanimi>}           yeni kolon (fe_agent/duzenleme.py)
         | {"tur": "filtre", "kosullar": [<on_filtre kosullari>]}   satir filtresi (kosullar VE ile bagli; fe_agent/on_filtre.py)
         | {"tur": "ekle", "tablo": oteki tablo, "anahtar": [[bu tablonun kolonu, oteki tablonun kolonu], ...],
            "kolonlar": [{"kolon": oteki tablodaki kolon, "ad": bu tablodaki adi, "tip"}]}
                                                                    BASKA TABLODAN KOLON: eslesme kolonlari ayni olan satirin
                                                                    degerleri (left join; satir sayisi degismez; duzenleme «ekle»).
                                                                    "yalniz_eslesen": True ise KARSILIGI OLMAYAN SATIRLAR CIKAR
                                                                    (inner join): filtre gibi satir azaltir.
                                                                    "yedek": [[bu tablonun kolonu, oteki tablonun kolonu], ...]:
                                                                    asil eslesme tutmayan satirda sirayla denenen kolon ciftleri.
                                                                    TUTARI DUZELT (or. enflasyon): "duzelt": {"islem": carp | bol,
                                                                    "duzey": gun | ay, "yoksa": bos | ayni | onceki}; anahtar TEK tarih
                                                                    cifti, her kolonda "tutar": duzeltilecek tutar kolonu,
                                                                    "kolon": katsayi kolonu, "ad": yeni kolon (duzenleme «duzelt»).
KURAL: bir adim yalniz KAYNAK kolonlara ve KENDINDEN ONCEKI adimlarin urettigi yeni kolonlara bakabilir. Yeni kolon artik
onceki bir yeni kolondan da uretilebilir (zincir). Baska tablodan alinan kolon da yeni kolondur: sonraki adimlar ona bakabilir,
rol (tekil kimlik, hedef, donem, segment) olarak secilebilir; eslesme kolonu onceki bir adimin urettigi kolon olabilir.

HESAP SIRASI: adimlarin hepsi satir satir calisir (yeni kolon o satirin degerlerinden hesaplanir, filtre o satira bakar; hicbiri
baska satirlara bakmaz). Bu yuzden «yeni kolonlar tanim sirasiyla, sonra butun filtreler» hesabi, adimlarin yazildigi sirayla
hesaplanmasiyla AYNI sonucu verir (filtre, baktigi kolon var oldugu surece nerede uygulanirsa uygulansin ayni satirlari birakir).
Baska tablodan kolon alma da satir satirdir: oteki tabloda anahtar basina TEK satir oldugu icin (degilse hesap durur) her satir
kendi anahtarinin degerini alir, satir eklenmez / cikmaz; bu yuzden filtreden once ya da sonra yapilmasi sonucu degistirmez.
«Karsiligi olmayan satirlari cikar» secili adim da satir satirdir (satir, anahtari oteki tabloda varsa kalir): o da sirayi bozmaz.
Isler bu yuzden iki duz liste alir: turetler(adimlar) (sirali) ve filtre(adimlar) (duz); adim sirasi ekrandaki okuma sirasidir
ve «adim ustundekilere bakar» kuralini belirler. Spark filtreyi okuma asamasina kendisi iter: hiz farki da olmaz.

Rol secimi (tekil kimlik, hedef, donem, segment) adim DEGILDIR: veriyi degistirmez, adimlarin urettigi SON kolon listesinden
secilir.

IKI BOLUM (ekranda): adimlar rol seciminden ONCE (03) ve SONRA (05) olmak uzere iki bolumde gorunur. Liste yine TEKTIR ve
siralidir; rollerden sonraki bolumun adimlari "sonra": True tasir ve listenin SONUNDADIR (dogrula: once «sonra» olmayanlar, sonra
olanlar; sira korunur). Hesap ayni kalir (tek sirali liste); «sonra» yalniz adimin ekranda hangi bolumde durdugunu soyler. Rol
bolumunde baska tablodan alinan hedef, rollerden sonraki bolume adim olarak yazilir.
"""
from fe_agent import duzenleme, on_filtre

EN_COK_ADIM = 30
TUR_ADI = {"kolon": "Yeni kolon", "filtre": "Filtre", "ekle": "Başka tablodan kolon"}


def _bakilan(adim):
    """Ham (dogrulanmamis) adimin baktigi kolon adlari (hata mesaji icin; bozuk girdide bos)."""
    try:
        if adim.get("tur") == "filtre":
            return [str(k.get("kolon") or "") for k in adim.get("kosullar") or [] if isinstance(k, dict)]
        if adim.get("tur") == "ekle":
            return [str(c[0]) for c in list(adim.get("anahtar") or []) + list(adim.get("yedek") or []) if isinstance(c, (list, tuple)) and len(c) == 2] \
                + [str(k.get("tutar") or "") for k in adim.get("kolonlar") or [] if isinstance(k, dict) and k.get("tutar")]
        t = adim.get("tanim") or {}
        if duzenleme.tur(t) == "kural":
            return [str(k.get("kolon") or "") for kural in t.get("kurallar") or [] for k in (kural or {}).get("kosullar") or [] if isinstance(k, dict)]
        return [str(t.get("kolon") or ""), str(t.get("kolon2") or "")]
    except Exception:           # pylint: disable=broad-except
        return []


def _uretilen(adim):
    """Ham adimin urettigi kolon adlari (bozuk girdide bos)."""
    try:
        if adim.get("tur") == "kolon":
            return [str((adim.get("tanim") or {}).get("ad") or "").strip()]
        if adim.get("tur") == "ekle":
            return [str((k or {}).get("ad") or (k or {}).get("kolon") or "").strip() for k in adim.get("kolonlar") or [] if isinstance(k, dict)]
    except Exception:           # pylint: disable=broad-except
        pass
    return []


def _sonra(adim):
    return bool(isinstance(adim, dict) and adim.get("sonra"))


def _isaretli(adim, sonra):
    """Adimin, bolum isaretiyle hali ("sonra" yalniz True iken yazilir: eski kayitlar ve imzalar degismez)."""
    cikti = dict((k, v) for k, v in adim.items() if k != "sonra")
    if sonra:
        cikti["sonra"] = True
    return cikti


def bolumle(adimlar):
    """Adimlar, bolum sirasiyla: once rollerden ONCEKI bolumun adimlari, sonra rollerden SONRAKI bolumunkiler (her bolumde
    yazildiklari sira korunur)."""
    adimlar = list(adimlar or [])
    return [a for a in adimlar if not _sonra(a)] + [a for a in adimlar if _sonra(a)]


def duzeltme_mi(adim):
    """Adim «Tutarı düzelt» adimi mi («ekle» adiminin katsayiyla duzelten hali)."""
    return isinstance(adim, dict) and adim.get("tur") == "ekle" and isinstance(adim.get("duzelt"), dict)


def _ekle_dogrula(a, turler, var, tablolar):
    """«Başka tablodan kolon» adiminin TEMIZ hali (her kolon duzenleme «ekle» tanimi olarak dogrulanir)."""
    kolonlar = a.get("kolonlar")
    if not isinstance(kolonlar, (list, tuple)) or not kolonlar:
        raise ValueError("Alınacak en az bir kolon seçin.")
    temiz, adlar_ = [], set()
    for k in kolonlar:
        if not isinstance(k, dict):
            raise ValueError("Alınacak kolon geçersiz.")
        ad = str(k.get("ad") or k.get("kolon") or "").strip()
        if ad.lower() in adlar_:
            raise ValueError("«%s» adı iki kez kullanılmış." % ad)
        adlar_.add(ad.lower())
        tanim = dict({"ad": ad, "tur": "ekle", "tablo": a.get("tablo"), "kolon": k.get("kolon"), "anahtar": a.get("anahtar"), "yedek": a.get("yedek")},
                     **({"yalniz_eslesen": True} if a.get("yalniz_eslesen") is True else {}))
        if duzeltme_mi(a):                      # (tutar duzeltme: adimin islem / duzey secimi + bu kolonun tutari)
            tanim["duzelt"] = dict(a["duzelt"], kolon=k.get("tutar"))
        temiz.append(duzenleme.dogrula([tanim], turler, var, tablolar if isinstance(tablolar, dict) else {})[0])
    adim = {"tur": "ekle", "tablo": temiz[0]["tablo"], "anahtar": temiz[0]["anahtar"],
            "kolonlar": [dict({"kolon": t["kolon"], "ad": t["ad"], "tip": t["tip"]}, **({"tutar": t["duzelt"]["kolon"]} if t.get("duzelt") else {})) for t in temiz]}
    if temiz[0].get("duzelt"):
        adim["duzelt"] = dict((x, temiz[0]["duzelt"][x]) for x in ("islem", "duzey", "yoksa"))
    if a.get("yalniz_eslesen") is True:         # (karsiligi olmayan satirlar cikar: adimin BUTUN kolonlari icin gecerli)
        adim["yalniz_eslesen"] = True
    if temiz[0].get("yedek"):                   # (asil eslesme tutmazsa sirayla denenen kolon ciftleri: adimin BUTUN kolonlari icin)
        adim["yedek"] = [list(c) for c in temiz[0]["yedek"]]
    return adim


def ekle_tanimlari(adim):
    """«ekle» adiminin duzenleme tanimlari (kolon basina bir tanim; islerin «turet» listesine boyle girer)."""
    return [dict({"ad": k["ad"], "tur": "ekle", "tablo": adim["tablo"], "kolon": k["kolon"], "anahtar": [list(c) for c in adim["anahtar"]], "tip": k.get("tip") or "metin"},
                 **dict(({"yalniz_eslesen": True} if adim.get("yalniz_eslesen") else {}), **dict(({"yedek": [list(c) for c in adim["yedek"]]} if adim.get("yedek") else {}),
                                                                                               **({"duzelt": dict(adim["duzelt"], kolon=k.get("tutar"))} if duzeltme_mi(adim) else {}))))
            for k in adim.get("kolonlar") or []]


def dogrula(adimlar, turler, kolonlar, kolon_olur=True, tablolar=None):
    """Adimlari SIRAYLA dogrular; TEMIZ halini doner (bos filtre adimi atilir). Hata -> ValueError (mesaj kullaniciya gider;
    hangi adimda oldugu yazar). kolonlar: tablonun KAYNAK kolonlari; turler: onlarin turleri. kolon_olur False ise yeni kolon
    ve baska tablodan kolon adimi kabul edilmez (sade tablonun kendi sekmesi, sunucu tablosu). tablolar: kolon alinabilecek
    oteki tablolar ({ad: {"kolonlar", "tur"}})."""
    if adimlar in (None, ""):
        return []
    if not isinstance(adimlar, (list, tuple)):
        raise ValueError("Hazırlık adımları liste olmalı.")
    if len(adimlar) > EN_COK_ADIM:
        raise ValueError("En çok %d hazırlık adımı tanımlanabilir." % EN_COK_ADIM)
    adimlar = bolumle(adimlar)              # (rollerden sonraki bolumun adimlari sonda)
    var = [str(k) for k in kolonlar or []]
    turler = dict((k, v) for k, v in (turler or {}).items() if k in var)
    sonraki = [_uretilen(a) if isinstance(a, dict) else [] for a in adimlar]
    temiz, kolon_say, kosul_say, ekle_say = [], 0, 0, 0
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
                temiz.append(_isaretli({"tur": "kolon", "tanim": t}, _sonra(a)))
                var = var + [t["ad"]]
                turler[t["ad"]] = duzenleme.cikti_turu(t, turler)
            elif a["tur"] == "ekle":
                if not kolon_olur:
                    raise ValueError("Başka tablodan kolon yalnız kaynak Dataiku veri setinde alınır.")
                e = _ekle_dogrula(a, turler, var, tablolar)
                ekle_say += len(e["kolonlar"])
                if ekle_say > duzenleme.EN_COK_EKLE:
                    raise ValueError("Başka tablolardan en çok %d kolon alınabilir." % duzenleme.EN_COK_EKLE)
                temiz.append(_isaretli(e, _sonra(a)))
                for k in e["kolonlar"]:
                    var = var + [k["ad"]]
                    turler[k["ad"]] = k["tip"]
            else:
                k = on_filtre.dogrula(a.get("kosullar"), turler, var)
                if not k:
                    continue
                kosul_say += len(k)
                if kosul_say > on_filtre.EN_COK_KOSUL:
                    raise ValueError("Filtre adımlarında toplam en çok %d koşul yazılabilir." % on_filtre.EN_COK_KOSUL)
                temiz.append(_isaretli({"tur": "filtre", "kosullar": k}, _sonra(a)))
        except ValueError as e:
            # adim, kendinden SONRA tanimlanan bir yeni kolona bakiyorsa neden budur: ne yapilacagi soylenir
            ileride = [b for b in _bakilan(a) if b and b not in var and any(b in u for u in sonraki[i + 1:])]
            if ileride:
                raise ValueError("%d. adım «%s» kolonuna bakıyor ama o kolon daha sonraki bir adımda üretiliyor. Bir adım yalnız üstündeki adımların "
                                 "ürettiği kolonlara bakabilir: adımı aşağı taşıyın ya da yeni kolonun adımını yukarı alın." % (i + 1, ileride[0]))
            raise ValueError("%d. adım: %s" % (i + 1, e))
    return temiz


def turetler(adimlar):
    """Yeni kolon tanimlari, adim sirasiyla (islerin «turet» listesi): yeni kolon adimlarinin tanimlari ve baska tablodan
    alinan her kolonun «ekle» tanimi."""
    cikti = []
    for a in adimlar or []:
        if a.get("tur") == "kolon":
            cikti.append(dict(a["tanim"]))
        elif a.get("tur") == "ekle":
            cikti.extend(ekle_tanimlari(a))
    return cikti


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


def _sonraya_bakar(adim, adimlar):
    """Adim, rollerden SONRAKI bolumde uretilen bir kolona bakiyor mu (oyleyse o bolume yazilmalidir)."""
    sonra_uretilen = set(n for a in adimlar or [] if _sonra(a) for n in _uretilen(a) if n)
    return any(b in sonra_uretilen for b in _bakilan(adim) if b)


def turet_degistir(adimlar, turet):
    """ESKI YAZIM (yeni kolonlarin TAM sirali listesi verilir; or. dil modelinin onerisi uygulanirken): adimlara islenir. Yeni
    kolon adimlarinin YERLERI korunur ve verilen liste o yerlere SIRAYLA yazilir (adi degisen kolon yerinde kalir); fazla gelen
    tanim SONA eklenir, fazla kalan yer silinir. Listede artik olmayan yeni kolona bakan filtre kosullari da duser (eski
    davranis: var olmayan kolonun kosulu sayilmazdi). Baska tablodan kolon adimlari OLDUGU GIBI kalir (verilen listedeki «ekle»
    tanimlari o adimlarindir: sayilmaz). Adimin BOLUMU ("sonra") korunur; sona eklenen yeni tanim rollerden ONCEKI bolume
    yazilir, rollerden sonraki bolumde uretilen bir kolona bakiyorsa o bolume."""
    turet = [t for t in turet or [] if isinstance(t, dict) and duzenleme.tur(t) != "ekle"]
    yeni_adlar = set(str(t.get("ad") or "").strip() for t in turet)
    cikan = set(a["tanim"]["ad"] for a in adimlar or [] if a.get("tur") == "kolon" and a["tanim"]["ad"] not in yeni_adlar)
    sira, cikti = list(turet), []
    for a in adimlar or []:
        if a.get("tur") == "kolon":
            if sira:
                cikti.append(_isaretli({"tur": "kolon", "tanim": sira.pop(0)}, _sonra(a)))
        elif a.get("tur") == "ekle":
            cikti.append(a)
        else:
            kalan = [k for k in a.get("kosullar") or [] if k.get("kolon") not in cikan]
            if kalan:
                cikti.append(_isaretli({"tur": "filtre", "kosullar": kalan}, _sonra(a)))
    for t in sira:
        yeni = {"tur": "kolon", "tanim": t}
        cikti.append(_isaretli(yeni, _sonraya_bakar(yeni, cikti)))
    return bolumle(cikti)


def filtre_degistir(adimlar, filtre_):
    """ESKI YAZIM (kosullarin TAM duz listesi verilir; TEMIZ bicimde): adimlara islenir. Var olan kosul kendi adiminda kalir,
    listede olmayan cikarilir, yeni gelenler BOLUMUNUN son adimi filtreyse ona, degilse o bolumun sonuna eklenen yeni bir filtre
    adimina yazilir. Yeni kosulun bolumu: rollerden ONCEKI bolum; rollerden sonraki bolumde uretilen bir kolona bakiyorsa o bolum."""
    kalan = [dict(k) for k in filtre_ or []]
    cikti = []
    for a in bolumle(adimlar):
        if a.get("tur") != "filtre":
            cikti.append(a)
            continue
        tutulan = []
        for k in a.get("kosullar") or []:
            if k in kalan:
                kalan.remove(k)
                tutulan.append(k)
        if tutulan:
            cikti.append(_isaretli({"tur": "filtre", "kosullar": tutulan}, _sonra(a)))
    for sonra in (False, True):
        yeni = [k for k in kalan if _sonraya_bakar({"tur": "filtre", "kosullar": [k]}, cikti) == sonra]
        if not yeni:
            continue
        bolum = [i for i, a in enumerate(cikti) if _sonra(a) == sonra]
        if bolum and cikti[bolum[-1]].get("tur") == "filtre":
            cikti[bolum[-1]] = _isaretli({"tur": "filtre", "kosullar": list(cikti[bolum[-1]]["kosullar"]) + yeni}, sonra)
        else:
            cikti.insert(bolum[-1] + 1 if bolum else (len(cikti) if sonra else 0), _isaretli({"tur": "filtre", "kosullar": yeni}, sonra))
    return cikti


def metin(adim):
    """Adimin okunur tek satiri."""
    if adim.get("tur") == "kolon":
        return "%s: %s" % (adim["tanim"]["ad"], duzenleme.aciklama(adim["tanim"]))
    if duzeltme_mi(adim):
        d, (sol, sag) = adim["duzelt"], adim["anahtar"][0]
        return "%s: %s tablosunun %s katsayısıyla %s; katsayı %s ile %s olan satırdan (%s)%s" % (
            ", ".join("%s (%s adıyla)" % (k.get("tutar"), k["ad"]) for k in adim["kolonlar"]), str(adim["tablo"]).split(".")[-1], adim["kolonlar"][0]["kolon"],
            duzenleme.ISLEM_ADI[d["islem"]], sol, duzenleme.DUZEY_ADI[d["duzey"]], sag,
            {"ayni": "; katsayısı bulunamayan satırda tutar olduğu gibi", "onceki": "; tarihin katsayısı yoksa en yakın önceki tarihin katsayısı"}.get(d.get("yoksa"), "; katsayısı bulunamayan satırda boş"))
    if adim.get("tur") == "ekle":
        return "%s tablosundan %s; eşleşme: %s%s%s" % (
            str(adim["tablo"]).split(".")[-1], ", ".join(k["ad"] if k["ad"] == k["kolon"] else "%s (%s adıyla)" % (k["kolon"], k["ad"]) for k in adim["kolonlar"]),
            ", ".join(sol if sol == sag else "%s = %s" % (sol, sag) for sol, sag in adim["anahtar"]), duzenleme.yedek_metni(adim),
            "; karşılığı olmayan satırlar çıkarılır" if adim.get("yalniz_eslesen") else "")
    return on_filtre.metin(adim.get("kosullar") or [])


def kolonlar_adimda(adimlar, kaynak):
    """Her adimin BAKABILDIGI kolonlar ([adim sirasi -> kolon adlari]): kaynak kolonlar + o adimdan ONCE uretilen yeni kolonlar.
    Son eleman: butun adimlardan sonraki kolon listesi (yeni adim ve roller icin)."""
    var, cikti = [str(k) for k in kaynak or []], []
    for a in adimlar or []:
        cikti.append(list(var))
        if a.get("tur") == "kolon":
            var = var + [a["tanim"]["ad"]]
        elif a.get("tur") == "ekle":
            var = var + [k["ad"] for k in a.get("kolonlar") or []]
    return cikti + [list(var)]
