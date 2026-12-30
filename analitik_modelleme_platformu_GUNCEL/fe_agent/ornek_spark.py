# -*- coding: utf-8 -*-
"""fe_agent/ornek_spark.py - ORNEKLEMIN FIZIKSEL VERI SETI (Dataiku PySpark recipe'i).

Kolon ozeti cok buyuk tabloda bir ORNEKLEM secer (fe_agent/ozet_spark.py: donem ve segment kolonlarina gore, dosya
duzeyinde). Bu recipe AYNI dosyalari okuyup Dataiku veri seti olarak yazar: orneklem fiziksel bir tablo olur ve
sonraki adimlar onunla calisabilir. Cikti veri seti, girdinin BAGLANTISINDA kurulur (girdi nesne deposundaysa cikti
da oradadir).

Istek (proje degiskeni ISTEK_DEGISKENI): {"kosu_id", "cikti", "dosyalar": [orneklemin dosyalari]}.
Sonuc (sonuc klasoru, SONUC_DOSYA): {"kosu_id", "satir", "kolon", "dosya"} ya da {"hata"}.
Satir sayisi yazilan veri setinden SAYILIR.

ON FILTRE (istek["filtre"]; fe_agent/on_filtre.py): verildiyse ornek YALNIZ filtreden gecen satirlardan secilir (her
yontemde; kimlik bazli orneklemde karsi taraflarin ek satirlari da filtreye uyar). Filtre kolon secimiNDEN ONCE
uygulanir (filtre kolonu yazilan kolonlar arasinda olmak zorunda degildir). Kaynak veri degismez.

SADE TABLO (istek["yontem"] == "sade"; fe_agent/duzenleme.py): ORNEKLEME YAPILMAZ. Tablonun on filtreden gecen BUTUN
satirlari, kuralla turetilen kolonlar (istek["turet"]) eklenerek ve yalniz calisilan kolonlarla <TABLO>_SADE veri
setine yazilir. Sonuc: {"yontem": "sade", "satir", "kolon", "turet_sayim": {kolon: [[etiket, satir], ...]}}.

YONTEM kullanicinin sectigi STRATEJIDIR (kaynak_sayfa.ornek_stratejisi; her tabloda dogru yontem ayni degildir):
"dosya" (yukaridaki; ozetin dosyalari), "satir" (rastgele satir: satir_ornegi) ya da "kimlik" (asagidaki).

KIMLIK BAZLI ORNEKLEM (istek["yontem"] == "kimlik"; tablonun «Tekil Kimlik» rolu secili olmali)
  Rastgele satir / dosya orneklemi bir kimligin (ve bir alicinin) islemlerini BOLER: «bu aliciya gecen hafta 30 EFT
  geldi» orneklemde «3» gorunur; degisken gelistirmek icin ise yaramaz. Bu yontemde:
    1) KIMLIK secilir, satir degil: secilen kimligin tablodaki BUTUN satirlari alinir (CEKIRDEK satirlar).
    2) HEDEF DENGESI: kimligin hedefi (0 / 1; kimligin satirlarindaki en buyuk deger) bu tablonun kolonundan ya da ayri
       bir hedef tablosundan (kimlikle eslestirilir) okunur. Az olan sinifin orneklemdeki payi en az AZ_PAY (1 / 10)
       olacak bicimde sinif basina ayri oranla secilir (kimlik_plan). Hedefi bilinmeyen kimlik cekirdege alinmaz.
       Her cekirdek satir kimliginin AGIRLIGINI tasir (1 / secilme orani): olay orani agirlikla tabloya geri cevrilir.
    3) TARAFLAR: cekirdek satirlarda gecen her taraf degerinin (alici / gonderen) tabloda gectigi BUTUN satirlar da
       alinir (BAGLAM satirlar; hangi taraf kolonunda gectigine bakilmaz). Bu satirlarin kimligi orneklemde EKSIKTIR:
       yalniz taraf degiskenleri icindir; model gozlemi cekirdek kimliklerdir. Bos taraf degeri taraf sayilmaz.
    4) DONEM ICINDE DENGE (istek["donem"]; istege bagli): tekil kimlik DONEM kolonunu da iceriyorsa (ornekleme birimi kimlik -
       donem cifti) hedef dengesi HER DONEMDE AYRI kurulur (donem_planlari): hedeflenen satir donemlere tablodaki satir
       paylariyla bolusulur, her donem kendi sinif sayilariyla planlanir. Boylece az sinifin payi her donemde ayri ayri
       tutturulur; kucuk bir donem buyuk donemlerin arasinda kaybolmaz. Rapor donem basina sayilari da tasir.
  Yazilan veri setinde iki ek kolon: AMP_ORNEK_ROL ("cekirdek" / "baglam") ve AMP_ORNEK_AGIRLIK (baglamda bos).
  Tablo uc kez taranir (kimlik sayimi: yalniz kimlik / hedef kolonlari; taraf listesi; satirlarin yazilmasi).
  Sonuc: {"yontem": "kimlik", "satir", "kolon", "kimlikli_satir", "cekirdek_satir", "baglam_satir", "kimlik": {...},
  "hedef": {...}, "taraf": {...}} (sayilarin hepsi burada hesaplanir).
"""
import datetime
import json

ISTEK_DEGISKENI = "amp_ornek_istek"
SONUC_DOSYA = "/sonuc.json"
AZ_PAY = 0.1                # az olan hedef sinifinin orneklemdeki (cekirdek kimliklerdeki) en az payi
TOHUM = 20261215            # (secim yeniden uretilebilir olsun: ayni tablo, ayni kimlikler)
ROL_KOLONU = "AMP_ORNEK_ROL"
AGIRLIK_KOLONU = "AMP_ORNEK_AGIRLIK"
YAYIN_SINIRI = 5000000      # secilen kimlik / taraf listesi bundan kucukse birlestirmede butun dugumlere dagitilir
DONEM_EN_COK = 600          # donem icinde dengede en cok farkli donem (yanlis kolon secilirse plan tablosu sismesin)
EN_BUYUK_TARAF = 5          # raporda taraf kolonu basina en cok satirli kac tarafin SATIR SAYISI yazilir (degerleri yazilmaz)


def kimlik_plan(tablo_satir, sayim, hedef_satir, az_pay=AZ_PAY, az_hepsi=False):
    """Sinif basina SECILME ORANI (saf hesap; Spark gerekmez).
    sayim: {"1": hedefi 1 olan kimlik sayisi, "0": ..., "bos": hedefi bilinmeyen kimlik sayisi}. hedef_satir: cekirdek
    satirlar icin hedeflenen yaklasik satir sayisi (kimlik sayisina, kimlik basina ortalama satirla cevrilir).
    Doner: {"oran": {"1", "0", "bos"}, "az": "1" | "0" | None, "hedef_kimlik", "beklenen": {...}, "neden": metin}.
      - iki sinif da var ve az olanin dogal payi >= az_pay : iki sinif AYNI oranla (dogal oran korunur);
      - az olanin dogal payi < az_pay : az siniftan en cok hedefin az_pay'i kadar (yetmiyorsa HEPSI), cok siniftan
        onun (1 - az_pay) / az_pay kati -> az sinifin payi tam az_pay olur (orneklem hedeften KUCUK kalabilir);
      - hedef yok / tek sinif var : denge kurulamaz, kimlikler tek oranla secilir (nedeni yazar).
    az_hepsi (ve az_pay > 0): BUYUKLUGU AZ OLAN SINIF BELIRLER: az sinifin kimliklerinin HEPSI alinir, cok siniftan az
      sinifin payi tam az_pay olacak kadar ((1 - az_pay) / az_pay kati; yetmiyorsa hepsi) alinir; hedef_satir'a
      bakilmaz. Az sinifin tablodaki payi zaten az_pay'den buyukse BUTUN kimlikler alinir (nedeni yazar). Denge
      kurulamiyorsa (hedef yok / tek sinif) hedef_satir'a gore secilir."""
    n1, n0, nb = int(sayim.get("1") or 0), int(sayim.get("0") or 0), int(sayim.get("bos") or 0)
    toplam = n1 + n0 + nb
    if toplam <= 0:
        return {"oran": {"1": 0.0, "0": 0.0, "bos": 0.0}, "az": None, "hedef_kimlik": 0, "beklenen": {"1": 0, "0": 0, "bos": 0}, "neden": "Tabloda kimliği dolu satır yok."}
    ortalama = max(1.0, float(tablo_satir) / float(toplam))             # kimlik basina satir
    k = max(1.0, float(hedef_satir) / ortalama)                         # hedeflenen kimlik sayisi
    sinifli = n1 + n0
    neden, az = "", None
    if sinifli == 0:
        f = min(1.0, k / toplam)
        oran, neden = {"1": 0.0, "0": 0.0, "bos": f}, "Hedef bilinmiyor: hedef dengesi kurulamadı, kimlikler tek oranla seçildi."
    elif min(n1, n0) == 0:
        f = min(1.0, k / sinifli)
        oran, neden = {"1": f if n1 else 0.0, "0": f if n0 else 0.0, "bos": 0.0}, "Hedefte tek sınıf var: hedef dengesi kurulamadı, kimlikler tek oranla seçildi."
    else:
        az = "1" if n1 <= n0 else "0"
        cok = "0" if az == "1" else "1"
        n_az, n_cok = (n1, n0) if az == "1" else (n0, n1)
        k = min(k, float(sinifli))
        if az_hepsi and az_pay > 0:
            k_az = float(n_az)
            k_cok = min(float(n_cok), k_az * (1.0 - az_pay) / az_pay)
            oran, k = {az: 1.0, cok: k_cok / n_cok, "bos": 0.0}, k_az + k_cok
            if k_cok >= n_cok and float(n_az) / sinifli > az_pay:
                neden = "Az olan sınıfın tablodaki payı istenen paydan büyük: bütün kimlikler alındı."
        elif float(n_az) / sinifli >= az_pay:
            f = k / sinifli
            oran = {az: f, cok: f, "bos": 0.0}
        else:
            k_az = min(float(n_az), az_pay * k)
            k_cok = min(float(n_cok), k_az * (1.0 - az_pay) / az_pay)
            oran = {az: k_az / n_az, cok: k_cok / n_cok, "bos": 0.0}
    return {"oran": oran, "az": az, "hedef_kimlik": int(round(k)), "neden": neden,
            "beklenen": {"1": int(round(n1 * oran["1"])), "0": int(round(n0 * oran["0"])), "bos": int(round(nb * oran["bos"]))}}


def donem_planlari(donemler, hedef_satir, az_pay=AZ_PAY, az_hepsi=False):
    """DONEM ICINDE DENGE (saf hesap): her donem icin ayri kimlik_plan. donemler: {donem: {"sayim": {"1", "0", "bos"},
    "satir": o donemin kimligi dolu satir sayisi}}. hedef_satir donemlere tablodaki SATIR PAYLARIYLA bolusulur (her donem
    orneklemde tablodaki agirligiyla kalir); sinif oranlari donemin KENDI sayilarindan. Doner: {donem: kimlik_plan sonucu}."""
    toplam = float(sum(int(v.get("satir") or 0) for v in donemler.values()))
    return dict((d, kimlik_plan(int(v.get("satir") or 0), v.get("sayim") or {}, (float(hedef_satir) * int(v.get("satir") or 0) / toplam) if toplam else 0.0, az_pay, az_hepsi))
                for d, v in donemler.items())


def _dolu_metin(F, kolon):
    """Kolonun METIN hali; bos ve yalniz bosluk olan deger NULL (kimlik / taraf sayilmaz)."""
    m = F.trim(F.col("`%s`" % str(kolon).replace("`", "``")).cast("string"))
    return F.when(m == "", F.lit(None)).otherwise(m)


def kimlik_ornegi(df, kimlik, taraflar=(), hedef_satir=100000000, az_pay=AZ_PAY, hedef_kolon=None, hedef_df=None, hedef_kimlik=None,
                  hedef_df_kolon=None, tohum=TOHUM, az_hepsi=False, donem=None):
    """KIMLIK BAZLI, HEDEF DENGELI orneklem (modul basindaki aciklama). df: kaynak tablo. kimlik: kimlik kolonlari.
    hedef_kolon: hedef bu tablodaysa kolonu; hedef_df / hedef_kimlik / hedef_df_kolon: hedef ayri tablodaysa (kimlik
    kolonlari SIRAYLA eslestirilir; tipler metne cevrilerek). Doner: (orneklem DataFrame, rapor sozlugu, birakilacak
    onbellekler). Orneklem kaynak kolonlari + ROL_KOLONU + AGIRLIK_KOLONU tasir."""
    from pyspark.sql import functions as F
    kimlik, taraflar = list(kimlik), [t for t in (taraflar or []) if t in df.columns]
    kad = ["k%d__" % i for i in range(len(kimlik))]
    kaynak = df.select("*", *[_dolu_metin(F, k).alias(a) for k, a in zip(kimlik, kad)])
    dolu = None
    for a in kad:
        dolu = F.col(a).isNotNull() if dolu is None else (dolu & F.col(a).isNotNull())
    toplamalar = [F.count(F.lit(1)).alias("n__")]
    if hedef_kolon:
        toplamalar.append(F.max(F.col("`%s`" % hedef_kolon.replace("`", "``")).cast("double")).alias("h__"))
    kimlikler = kaynak.where(dolu).groupBy(*kad).agg(*toplamalar)
    hedef_kaynagi = "kolon" if hedef_kolon else "yok"
    if not hedef_kolon and hedef_df is not None and hedef_df_kolon and len(hedef_kimlik or []) == len(kimlik):
        hed = hedef_df.select(*[_dolu_metin(F, k).alias(a) for k, a in zip(hedef_kimlik, kad)],
                              F.col("`%s`" % hedef_df_kolon.replace("`", "``")).cast("double").alias("hh__")).groupBy(*kad).agg(F.max("hh__").alias("h__"))
        kimlikler = kimlikler.join(hed, on=kad, how="left")
        hedef_kaynagi = "tablo"
    elif not hedef_kolon:
        kimlikler = kimlikler.withColumn("h__", F.lit(None).cast("double"))
    # DONEM ICINDE DENGE: yalniz tekil kimligin PARCASI olan donem kolonlariyla (her kimligin tek donemi olur)
    donem = [d for d in (donem or []) if d in kimlik]
    kimlikler = kimlikler.withColumn("s__", F.when(F.col("h__") == 1, F.lit("1")).when(F.col("h__") == 0, F.lit("0")).otherwise(F.lit("bos")))
    kimlikler = kimlikler.withColumn("d__", F.concat_ws(" | ", *[F.col(kad[kimlik.index(d)]) for d in donem]) if donem else F.lit("")).persist()
    onbellek = [kimlikler]
    sayim, satir_sayim, donemler = {"1": 0, "0": 0, "bos": 0}, {"1": 0, "0": 0, "bos": 0}, {}
    for r in kimlikler.groupBy("d__", "s__").agg(F.count(F.lit(1)).alias("k"), F.sum("n__").alias("n")).collect():
        d_, s_ = str(r["d__"]), str(r["s__"])
        sayim[s_] += int(r["k"])
        satir_sayim[s_] += int(r["n"] or 0)
        kayit = donemler.setdefault(d_, {"sayim": {"1": 0, "0": 0, "bos": 0}, "satir": 0, "ornek": {"1": 0, "0": 0, "bos": 0}})
        kayit["sayim"][s_] += int(r["k"])
        kayit["satir"] += int(r["n"] or 0)
        if donem and len(donemler) > DONEM_EN_COK:
            raise RuntimeError("Dönem içinde denge için %d'den çok farklı dönem var (%s); dönem kolonu doğru seçilmemiş olabilir." % (DONEM_EN_COK, ", ".join(donem)))
    kimlikli_satir = sum(satir_sayim.values())
    if donem:
        planlar = donem_planlari(donemler, hedef_satir, az_pay, az_hepsi)
        parcalar = []
        for d_, p_ in planlar.items():
            for s_ in ("1", "0", "bos"):
                parcalar += [F.lit(d_ + "\x01" + s_), F.lit(float(p_["oran"][s_]))]
        oran = F.coalesce(F.create_map(*parcalar)[F.concat(F.col("d__"), F.lit("\x01"), F.col("s__"))], F.lit(0.0))
    else:
        plan = kimlik_plan(kimlikli_satir, sayim, hedef_satir, az_pay, az_hepsi)
        oran = F.when(F.col("s__") == "1", F.lit(plan["oran"]["1"])).when(F.col("s__") == "0", F.lit(plan["oran"]["0"])).otherwise(F.lit(plan["oran"]["bos"]))
    zar = F.pmod(F.xxhash64(*[F.col(a) for a in kad], F.lit(int(tohum))), F.lit(1000000)) / F.lit(1000000.0)
    secilen = kimlikler.withColumn("o__", oran).where((F.col("o__") > 0) & (zar < F.col("o__"))) \
        .select(*kad, F.col("s__"), F.col("d__"), (F.lit(1.0) / F.col("o__")).alias(AGIRLIK_KOLONU)).persist()
    onbellek.append(secilen)
    ornek_sayim, ornek_satir = {"1": 0, "0": 0, "bos": 0}, 0
    for r in secilen.groupBy("d__", "s__").count().collect():
        ornek_sayim[str(r["s__"])] += int(r["count"])
        if str(r["d__"]) in donemler:
            donemler[str(r["d__"])]["ornek"][str(r["s__"])] += int(r["count"])
    secilen_toplam = sum(ornek_sayim.values())
    donem_raporu = None
    if donem:
        # rapor: genel oran artik GERCEKLESEN orandir (secilen / tablodaki; sinif basina oran donemden doneme degisir)
        iki = sayim["1"] > 0 and sayim["0"] > 0
        kurulamayan = [d_ for d_, p_ in planlar.items() if p_["neden"]]
        plan = {"oran": dict((s_, (float(ornek_sayim[s_]) / sayim[s_]) if sayim[s_] else 0.0) for s_ in ("1", "0", "bos")),
                "az": ("1" if sayim["1"] <= sayim["0"] else "0") if iki else None,
                "neden": ("%d dönemde hedef dengesi kurulamadı (o dönemde hedef yok ya da tek sınıf var); ayrıntısı dönem tablosunda." % len(kurulamayan)) if kurulamayan else ""}

        def pay(sayilar, az_):
            ikisi = sayilar["1"] + sayilar["0"]
            return (float(sayilar[az_]) / ikisi) if az_ and ikisi else None
        donem_raporu = {"kolonlar": donem, "satirlar": [
            {"donem": d_, "tablo": donemler[d_]["sayim"], "ornek": donemler[d_]["ornek"], "satir": donemler[d_]["satir"], "az": planlar[d_]["az"],
             "az_pay_tablo": pay(donemler[d_]["sayim"], planlar[d_]["az"]), "az_pay_ornek": pay(donemler[d_]["ornek"], planlar[d_]["az"]), "neden": planlar[d_]["neden"]}
            for d_ in sorted(donemler)]}
    sec = secilen.select(*kad, AGIRLIK_KOLONU)
    isaretli = kaynak.join(F.broadcast(sec) if secilen_toplam <= YAYIN_SINIRI else sec, on=kad, how="left")
    kosul = F.col(AGIRLIK_KOLONU).isNotNull()
    taraf_sayisi = 0
    if taraflar and secilen_toplam:
        cekirdek = isaretli.where(F.col(AGIRLIK_KOLONU).isNotNull())
        parca = None
        for t in taraflar:
            p = cekirdek.select(_dolu_metin(F, t).alias("p__")).where(F.col("p__").isNotNull())
            parca = p if parca is None else parca.union(p)
        taraf_listesi = parca.distinct().persist()
        onbellek.append(taraf_listesi)
        taraf_sayisi = int(taraf_listesi.count())
        for i, t in enumerate(taraflar):
            ad = "p%d__" % i
            liste = taraf_listesi.withColumnRenamed("p__", ad)
            isaretli = isaretli.join(F.broadcast(liste) if taraf_sayisi <= YAYIN_SINIRI else liste, _dolu_metin(F, t) == F.col(ad), "left")
            kosul = kosul | F.col(ad).isNotNull()
    ornek = isaretli.where(kosul).select(*[F.col("`%s`" % c.replace("`", "``")) for c in df.columns],
                                         F.when(F.col(AGIRLIK_KOLONU).isNotNull(), F.lit("cekirdek")).otherwise(F.lit("baglam")).alias(ROL_KOLONU),
                                         F.col(AGIRLIK_KOLONU))
    sinifli_tablo, sinifli_ornek = sayim["1"] + sayim["0"], ornek_sayim["1"] + ornek_sayim["0"]
    az = plan["az"]
    rapor = {"yontem": "kimlik",
             "kimlik": {"kolonlar": kimlik, "tablo": sayim, "tablo_satir": satir_sayim, "ornek": ornek_sayim, "oran": plan["oran"],
                        "agirlik": dict((s_, (1.0 / plan["oran"][s_]) if plan["oran"][s_] > 0 else None) for s_ in ("1", "0", "bos")),
                        "az": az, "az_pay_hedef": az_pay, "az_hepsi": bool(az_hepsi),
                        "az_pay_tablo": (float(sayim[az]) / sinifli_tablo) if az and sinifli_tablo else None,
                        "az_pay_ornek": (float(ornek_sayim[az]) / sinifli_ornek) if az and sinifli_ornek else None,
                        "hedef_satir": int(hedef_satir), "neden": plan["neden"],
                        # donem: donem icinde denge kurulduysa donem basina sayilar ({"kolonlar", "satirlar": [...]}) | None
                        "donem": donem_raporu},
             "hedef": {"kaynak": hedef_kaynagi, "kolon": hedef_kolon or hedef_df_kolon or ""},
             "taraf": {"kolonlar": taraflar, "sayi": taraf_sayisi},
             "kimlikli_satir": int(kimlikli_satir)}          # tabloda kimligi DOLU satir (kimligi bos satir orneklenmez)
    return ornek, rapor, onbellek


def satir_ornegi(df, hedef_satir, tohum=TOHUM):
    """RASTGELE SATIR orneklemi: (orneklem, secilme orani, tablonun satir sayisi). Her satir ayni olasilikla secilir;
    tablo hedeften kucukse tamami alinir. Secim tohumla yeniden uretilebilir."""
    tablo_satir = int(df.count())
    oran = min(1.0, float(hedef_satir) / tablo_satir) if tablo_satir else 1.0
    return (df if oran >= 1.0 else df.sample(False, oran, int(tohum))), oran, tablo_satir


def kimlik_raporu(yazilan, rapor):
    """Yazilan orneklemden sayilar (rapora eklenir): cekirdek / baglam satir, taraf kolonu basina en cok satirli
    taraflarin SATIR SAYILARI (taraf degerleri yazilmaz)."""
    from pyspark.sql import functions as F
    roller = dict((str(r[ROL_KOLONU]), int(r["count"])) for r in yazilan.groupBy(ROL_KOLONU).count().collect())
    rapor.update(cekirdek_satir=roller.get("cekirdek", 0), baglam_satir=roller.get("baglam", 0), satir=sum(roller.values()),
                 kolon=len(yazilan.columns))
    en_buyuk = {}
    for t in rapor["taraf"]["kolonlar"]:
        try:
            en_buyuk[t] = [int(r["count"]) for r in yazilan.where(F.col("`%s`" % t.replace("`", "``")).isNotNull()).groupBy(F.col("`%s`" % t.replace("`", "``"))).count()
                           .orderBy(F.col("count").desc()).limit(EN_BUYUK_TARAF).collect()]
        except Exception:       # pylint: disable=broad-except
            en_buyuk[t] = []
    rapor["taraf"]["en_buyuk"] = en_buyuk
    return rapor


def turet_sayimi(df, turet):
    """Turetilen her kolonun etiketleri ve satir sayilari ({kolon: [[etiket, satir], ...]}, coktan aza): kurallarin ne
    yaptigi veri seti yazilir yazilmaz gorulsun (ör. «DIGER» cok cikiyorsa bir kural eksiktir)."""
    from fe_agent import duzenleme
    cikti = {}
    for t in turet or []:
        ad = t["ad"]
        if duzenleme.tur(t) not in duzenleme.SAYILAN_TURLER:        # (gun farki gibi cok degerli cikti sayilmaz)
            continue
        try:
            cikti[ad] = sorted(([str(r[ad]), int(r["count"])] for r in df.groupBy(ad).count().collect()), key=lambda x: (-x[1], x[0]))
        except Exception:       # pylint: disable=broad-except
            cikti[ad] = []
    return cikti


def oku(sql, df, dosyalar):
    """Orneklemin dosyalarindan DataFrame; kolonlar veri setininkiyle AYNI adlarla ve sirayla."""
    parca = sql.read.parquet(*dosyalar)
    dosya_kolon = dict((c.lower(), c) for c in parca.columns)
    eksik = [c for c in df.columns if c.lower() not in dosya_kolon]
    if eksik:
        raise RuntimeError("Veri setinin şu kolonları dosyalarda yok: %s" % ", ".join(eksik[:10]))
    return parca.select(*[parca[dosya_kolon[c.lower()]].alias(c) for c in df.columns])


def ozet_var(ozet):
    """Istekte kimlik basina ozetleme var mi (sorgusu hazir ya da kurulacak)."""
    return bool(isinstance(ozet, dict) and (ozet.get("sorgu") or ozet.get("sorgular") or ozet.get("kur")))


def ozet_sorgulari(ozet):
    """(sorgular, sabitle). Sorgu istekte hazir gelmediyse (uygulama metni tasimaz) tariften BURADA kurulur
    (degisken_uretim.is_sorgulari; uygulamanin dogrularken kullandigi islevle ayni)."""
    hazir = [s_ for s_ in (ozet.get("sorgular") or []) if s_] or ([ozet["sorgu"]] if ozet.get("sorgu") else [])
    if hazir:
        return hazir, bool(ozet.get("sabitle"))
    from fe_agent import degisken_uretim
    return degisken_uretim.is_sorgulari(ozet["kur"])


def ozet_calistir(sql, ozet):
    """Kimlik basina ozetlemenin sonucu (DataFrame). Tek sorgu oldugu gibi calisir. COK DEGISKENDE ozet["sorgular"] parca
    sorgularidir (her biri ayni anahtarla, degiskenlerin bir bolumu): parcalar ayri toplanir ve ANAHTARDA birlestirilir.
    - Her parca ayni satirlari ayni anahtarla topladigi icin anahtar birlesimleri parcalarda aynidir: birlestirme satir
      eklemez, dusurmez. Anahtarda bos deger olabilir, bu yuzden eslesme bosu da esit sayar.
    - Sonraki parcalarin anahtar kolonlari gecici adla okunur ve birlestirmeden sonra atilir.
    - sabitle (cok fazla degisken; sade_ozet.SABITLE_ESIK): her parca hesaplaninca SABITLENIR (localCheckpoint:
      sonuc yurutuculerde tutulur, plani kesilir). Boylece surucu ayni anda yalniz BIR parcanin ifadelerini tasir.
      Sabitlenmeden tek planda birlestirildiginde butun ifadeler ayni anda bellekte kalir: yaklasik 11.000 degiskende yerel
      Spark 3 GB ile dustu, sabitleyerek 2 GB ile calisti. Daha az degiskende sabitlenmez: plan kucuktur ve parca
      sonuclarini yurutuculerde tutmaya gerek kalmaz."""
    sorgular, sabitle = ozet_sorgulari(ozet)
    if len(sorgular) == 1:
        return sql.sql(sorgular[0])
    kimlik = [str(k_).lower() for k_ in ozet.get("kimlik") or []]
    sonuc = None
    for i, sorgu in enumerate(sorgular):
        parca = sql.sql(sorgu)
        if sabitle and hasattr(parca, "localCheckpoint"):
            parca = parca.localCheckpoint(True)         # (parca simdi hesaplanir; donen tablo yalniz sonucu okur)
        if sonuc is None:
            sonuc = parca
            continue
        gecici = dict((c, "AMP_P%d_%d" % (i, j)) for j, c in enumerate(parca.columns) if c.lower() in kimlik)
        if len(gecici) != len(kimlik):
            raise RuntimeError("Özetlemenin %d. parçasında anahtar kolonları bulunamadı." % (i + 1))
        parca = parca.toDF(*[gecici.get(c, c) for c in parca.columns])
        var = dict((c.lower(), c) for c in sonuc.columns)
        kosul = None
        for c, g in gecici.items():
            esit = sonuc[var[c.lower()]].eqNullSafe(parca[g])
            kosul = esit if kosul is None else (kosul & esit)
        sonuc = sonuc.join(parca, kosul, "inner").drop(*list(gecici.values()))
    return sonuc


def hedef_ekle(df, diger, tanim, diger_adi=""):
    """HEDEFI BASKA TABLODAN ALMA (kaynak_sayfa.hedef_ek): df'e, diger tablonun tanim["kolon"] kolonunu tanim["anahtar"]
    ([[df kolonu, diger kolonu], ...]) esleşmesiyle LEFT JOIN ile ekler (adi tanim["ad"]). df'in satir sayisi DEGISMEZ:
    diger tabloda ayni anahtar icin birden cok satir varsa (satirlar cogalirdi) nedeniyle durur. Anahtari bos olan ya da
    eslesmeyen satirda yeni kolon bostur. Kolon adlari buyuk / kucuk harf ayirmadan bulunur; tipleri farkli eslesme
    kolonlari metin olarak karsilastirilir."""
    from pyspark.sql import functions as F
    sol_ad, sag_ad = dict((c.lower(), c) for c in df.columns), dict((c.lower(), c) for c in diger.columns)
    ciftler = []
    for sol, sag in tanim.get("anahtar") or []:
        if str(sol).lower() not in sol_ad:
            raise RuntimeError("Hedefin eşleştiği «%s» kolonu yazılan tabloda yok (kolon seçiminde çıkarılmış ya da özetlemenin anahtarında değil)." % sol)
        if str(sag).lower() not in sag_ad:
            raise RuntimeError("Hedefin eşleştiği «%s» kolonu %s tablosunda yok." % (sag, diger_adi or "öteki"))
        ciftler.append((sol_ad[str(sol).lower()], sag_ad[str(sag).lower()]))
    if not ciftler:
        raise RuntimeError("Hedef için eşleşme kolonu tanımlı değil.")
    if str(tanim.get("kolon") or "").lower() not in sag_ad:
        raise RuntimeError("«%s» kolonu %s tablosunda yok." % (tanim.get("kolon"), diger_adi or "öteki"))
    ad = str(tanim.get("ad") or tanim["kolon"])
    if ad.lower() in sol_ad:
        raise RuntimeError("«%s» adında bir kolon tabloda zaten var; hedef başka tablodan eklenemez." % ad)
    gecici = ["AMP_HK_%d" % i for i in range(len(ciftler))]
    sag = diger.select(*([F.col(g).alias(a) for (_s, g), a in zip(ciftler, gecici)] + [F.col(sag_ad[str(tanim["kolon"]).lower()]).alias(ad)]))
    if sag.groupBy(*gecici).count().where(F.col("count") > 1).limit(1).count():
        raise RuntimeError("%s tablosunda aynı %s için birden çok satır var: left join satırları çoğaltırdı. Hedef tablosunu önce bu "
                           "kolonlar başına tek satıra indirin ya da eşleşme kolonlarına ayırt edici kolonu (ör. dönem) ekleyin."
                           % (diger_adi or "Öteki", " + ".join(g for _s, g in ciftler)))
    sol_tip, sag_tip = dict(df.dtypes), dict(sag.dtypes)
    kosul = None
    for (s, _g), a in zip(ciftler, gecici):
        esit = (df[s] == sag[a]) if sol_tip[s] == sag_tip[a] else (df[s].cast("string") == sag[a].cast("string"))
        kosul = esit if kosul is None else (kosul & esit)
    return df.join(sag, kosul, "left").drop(*gecici)


def recete_calistir():
    """PySpark recipe'inin tek satiri. Girdi: kaynak veri seti. Ciktilar: orneklem veri seti ve sonuc klasoru."""
    import dataiku
    from dataiku import recipe
    from dataiku import spark as dkuspark
    from pyspark import SparkContext
    from pyspark.sql import SQLContext

    girdiler = recipe.get_input_names_for_role("main")
    ciktilar = recipe.get_output_names_for_role("main")
    kisa = lambda ad: str(ad).split(".")[-1]         # noqa: E731
    try:
        istek = json.loads(dataiku.get_custom_variables().get(ISTEK_DEGISKENI) or "{}")
    except Exception:           # pylint: disable=broad-except
        istek = {}
    # (klasor ciktisi recipe'e KIMLIGIYLE gelir: veri seti istekteki ciktinin ADINDAN taninir, kalan cikti klasordur)
    from fe_agent import spark_is
    veri_cikti, klasor_cikti = spark_is.cikti_ayir(ciktilar, istek.get("cikti"))
    if not girdiler or len(veri_cikti) != 1 or len(klasor_cikti) != 1:
        raise RuntimeError("Örneklem recipe'inin girdisi (tablo; varsa hedef tablosu ve kolon alınan öteki tablolar), bir çıktı veri seti ve bir sonuç klasörü olmalı "
                           "(girdi %d; çıktılar: %s)." % (len(girdiler), ", ".join(kisa(c) for c in ciktilar) or "yok"))
    klasor = dataiku.Folder(kisa(klasor_cikti[0]))
    sonuc = {"kosu_id": istek.get("kosu_id"), "_baslangic": datetime.datetime.now().isoformat()}
    try:
        dosyalar = [str(d) for d in (istek.get("dosyalar") or []) if d]
        kimlikli = istek.get("yontem") == "kimlik" and bool(istek.get("kimlik"))
        satirli = istek.get("yontem") == "satir"
        sadeli = istek.get("yontem") == "sade"
        if kisa(istek.get("cikti") or "") != kisa(veri_cikti[0]) or not (dosyalar or kimlikli or satirli or sadeli):
            raise RuntimeError("Bu recipe için bekleyen bir örneklem isteği yok; örneklem veri setini Kaynak Tablolar sayfasından oluşturun.")
        sql = SQLContext(SparkContext.getOrCreate())
        hedef = istek.get("hedef") if isinstance(istek.get("hedef"), dict) else {}
        hedef_ek = istek.get("hedef_ek") if sadeli and isinstance(istek.get("hedef_ek"), dict) else None     # sade tabloda hedef baska tablodan
        ikinci = hedef.get("tablo") or (hedef_ek or {}).get("tablo")
        hedef_girdi = [g for g in girdiler if ikinci and kisa(g) == kisa(ikinci)]
        # ASIL tablo istekteki veri setidir (girdi sirasina guvenilmez; eski istekte yok: hedef tablosu olmayan ilk girdi)
        ana = ([g for g in girdiler if istek.get("veri_seti") and kisa(g) == kisa(istek["veri_seti"])]
               or [g for g in girdiler if g not in hedef_girdi[:1]] or girdiler)
        df = dkuspark.get_dataframe(sql, dataiku.Dataset(ana[0]))
        from fe_agent import duzenleme, on_filtre
        okunan_ = {}

        def digerler(ad_):
            """«Başka tablodan kolon» (yeni kolonlarin "ekle" turu): oteki tablo, recipe girdileri arasindan ADIYLA bulunur."""
            es = [g for g in girdiler if g != ana[0] and kisa(g) == kisa(ad_)]
            if not es:
                return None
            if es[0] not in okunan_:
                okunan_[es[0]] = dkuspark.get_dataframe(sql, dataiku.Dataset(es[0]))
            return okunan_[es[0]]
        # SIRA (her yontemde): YENI KOLONLAR (turet) -> ON FILTRE (yeni kolonlara da bakabilir) -> kolon secimi.
        # Yeni kolonlar kaynak kolonlardan hesaplanir; filtre yalniz kaynak kolonlara bakiyorsa sonuc eskisiyle aynidir.
        turet = istek.get("turet") if isinstance(istek.get("turet"), list) else []
        kaynak_df = df                  # (dosyalardan okuma kaynak kolonlarla yapilir: yeni kolonlar dosyalarda yoktur)
        df = duzenleme.spark_uygula(df, turet, digerler)
        filtre = istek.get("filtre") if isinstance(istek.get("filtre"), list) else []
        kosul = on_filtre.spark_kosul(df, filtre)      # ON FILTRE: evren daralir (kolon seciminden ONCE; her yontemde)

        def sec(d_):                    # kolon secimi: veri seti yalniz calisilan kolonlarla (ve yeni kolonlarla) yazilir
            if not istek.get("kolonlar"):
                return d_
            kalan = set(str(k).lower() for k in istek["kolonlar"]) | set(a_.lower() for a_ in duzenleme.adlar(turet))
            return d_.select(*[d_[c] for c in d_.columns if c.lower() in kalan])
        ham_df = df
        df = sec(df.where(kosul) if kosul is not None else df)
        if filtre:
            sonuc["filtre"] = {"kosul": len(filtre), "metin": on_filtre.metin(filtre)}
        if sadeli:
            # SADE TABLO: ornekleme yok; filtreden gecen butun satirlar (istenirse BUTUN kolonlari ayni olan satirlarin teki)
            # + yeni kolonlar + calisilan kolonlar
            suzulen = ham_df.where(kosul) if kosul is not None else ham_df
            if istek.get("tekrar"):
                suzulen = suzulen.dropDuplicates()
            sade = sec(suzulen)
            ozet = istek.get("ozet") if isinstance(istek.get("ozet"), dict) else None
            if ozet_var(ozet):
                # KIMLIK BASINA OZETLEME (fe_agent/sade_ozet.py): sorgu, yeni kolonlari eklenmis / suzulmus / kolonlari secilmis
                # veriyi gorunum adiyla okur; sonuc kimlik basina tek satirdir (anahtar + uretilen degiskenler)
                sade.createOrReplaceTempView(str(ozet.get("gorunum") or "AMP_SADE_GIRDI"))
                try:
                    # BUYUK TABLO: karistirma bolmesi sayisi satir sayisina gore yukseltilir (yalniz kumenin ayari daha
                    # kucukse; bolme basina dusen satir ve bellek azalir). Ayar okunamaz / yazilamazsa is oldugu gibi surer.
                    bolme_ = int(ozet.get("bolme") or 0)
                    if bolme_ > int(sql.getConf("spark.sql.shuffle.partitions", "200")):
                        sql.setConf("spark.sql.shuffle.partitions", str(bolme_))
                        sonuc["bolme"] = bolme_
                except Exception:       # pylint: disable=broad-except
                    pass
                sade = ozet_calistir(sql, ozet)
            if hedef_ek:
                # HEDEF BASKA TABLODAN: en son adim (ozetleme varsa ondan sonra); satir sayisi degismez
                if not hedef_girdi:
                    raise RuntimeError("Hedefin alınacağı tablo (%s) recipe girdileri arasında yok." % kisa(hedef_ek.get("tablo") or ""))
                sade = hedef_ekle(sade, dkuspark.get_dataframe(sql, dataiku.Dataset(hedef_girdi[0])), hedef_ek, kisa(hedef_girdi[0]))
            dkuspark.write_with_schema(dataiku.Dataset(veri_cikti[0]), sade)
            yazilan = dkuspark.get_dataframe(sql, dataiku.Dataset(veri_cikti[0]))
            sonuc.update({"yontem": "sade", "satir": int(yazilan.count()), "kolon": len(yazilan.columns), "turet_sayim": turet_sayimi(yazilan, turet)})
            sonuc["birlestirme"] = [dict(x) for x in duzenleme.EKLE_KARARLAR]       # (baska tablodan kolon: hangi yontemle birlestirildi, neden)
            if hedef_ek:
                # eklenen hedefin yazilan tablodaki degerleri (bos = eslesmeyen satir): [[deger | None, satir]], coktan aza
                hk_ = [c for c in yazilan.columns if c.lower() == str(hedef_ek.get("ad") or hedef_ek.get("kolon")).lower()]
                if hk_:
                    sonuc["hedef_sayim"] = [[None if r[hk_[0]] is None else str(r[hk_[0]]), int(r["count"])]
                                            for r in yazilan.groupBy(hk_[0]).count().orderBy("count", ascending=False).limit(12).collect()]
            if ozet and ozet.get("kimlik"):
                # SON DENETIM: yazilan tabloda anahtarin farkli birlesim sayisi (satir sayisina esitse kimlik basina tek satir)
                var_ = dict((c.lower(), c) for c in yazilan.columns)
                kim_ = [var_[str(k).lower()] for k in ozet["kimlik"] if str(k).lower() in var_]
                if len(kim_) == len(ozet["kimlik"]):
                    sonuc["tekil"] = int(yazilan.select(*kim_).distinct().count())
            sira = istek.get("sira") if isinstance(istek.get("sira"), list) else None
            if sira:
                # ADIM BASINA CIKAN SATIR (fe_agent/adim_sayim.py): tablo YAZILDIKTAN sonra, ayri bir geciste; hata vermez
                from fe_agent import adim_sayim
                try:
                    kapali = str(dataiku.get_custom_variables().get(adim_sayim.KAPATAN_DEGISKEN, "")).strip() == "0"
                except Exception:   # pylint: disable=broad-except
                    kapali = False
                sonuc["adim_sayim"] = adim_sayim.is_sayimi(kaynak_df, sira, digerler, turet, filtre, sonuc["satir"], bool(istek.get("tekrar")),
                                                           ozet_var(ozet), kapali)
            kapsam = istek.get("kapsam") if isinstance(istek.get("kapsam"), list) else None
            if kapsam:
                # OTEKI TABLOLARIN KAPSAMI (duzenleme.kapsam_say): kolon alinan her tablonun satirlarindan kacinin eslesme degeri
                # YAZILAN tabloda geciyor (tablo yazildiktan sonra, yalniz eslesme kolonlari okunur; hata vermez)
                sonuc["ek_kapsam"] = duzenleme.kapsam_say(yazilan, kapsam, digerler)
        elif kimlikli:
            hedef_df = dkuspark.get_dataframe(sql, dataiku.Dataset(hedef_girdi[0])) if hedef_girdi else None
            ornek, rapor, onbellek = kimlik_ornegi(df, [str(k) for k in istek["kimlik"]], [str(t) for t in istek.get("taraflar") or []],
                                                   int(istek.get("hedef_satir") or 100000000), AZ_PAY if istek.get("az_pay") is None else float(istek["az_pay"]),
                                                   hedef_kolon=str(hedef["kolon"]) if hedef.get("kolon") and not hedef.get("tablo") else None,
                                                   hedef_df=hedef_df, hedef_kimlik=[str(k) for k in hedef.get("kimlik") or []],
                                                   hedef_df_kolon=str(hedef.get("kolon") or "") if hedef_df is not None else None,
                                                   az_hepsi=bool(istek.get("az_hepsi")), donem=[str(k) for k in istek.get("donem") or []])
            dkuspark.write_with_schema(dataiku.Dataset(veri_cikti[0]), ornek)
            yazilan = dkuspark.get_dataframe(sql, dataiku.Dataset(veri_cikti[0]))
            sonuc.update(kimlik_raporu(yazilan, rapor))
            for o in onbellek:
                try:
                    o.unpersist()
                except Exception:   # pylint: disable=broad-except
                    pass
        elif satirli:
            # RASTGELE SATIR: her satir ayni olasilikla (her kimligin tek satiri olan tablolar icin)
            ornek, oran, tablo_satir = satir_ornegi(df, int(istek.get("hedef_satir") or 100000000))
            dkuspark.write_with_schema(dataiku.Dataset(veri_cikti[0]), ornek)
            yazilan = dkuspark.get_dataframe(sql, dataiku.Dataset(veri_cikti[0]))
            sonuc.update({"yontem": "satir", "satir": int(yazilan.count()), "kolon": len(yazilan.columns), "tablo_satir": tablo_satir, "oran": oran})
        else:
            okunan = duzenleme.spark_uygula(oku(sql, kaynak_df, dosyalar), turet, digerler)       # (dosyalar butun KAYNAK kolonlarla okunur; yeni kolonlar eklenir)
            dkuspark.write_with_schema(dataiku.Dataset(veri_cikti[0]), sec(okunan.where(on_filtre.spark_kosul(okunan, filtre)) if filtre else okunan))
            yazilan = dkuspark.get_dataframe(sql, dataiku.Dataset(veri_cikti[0]))
            sonuc.update({"satir": int(yazilan.count()), "kolon": len(yazilan.columns), "dosya": len(dosyalar)})
    except Exception as e:      # pylint: disable=broad-except
        import traceback
        sonuc["hata"] = str(e)[:500]
        sonuc["iz"] = traceback.format_exc()[-3000:]
    sonuc["_bitis"] = datetime.datetime.now().isoformat()
    klasor.upload_stream(SONUC_DOSYA, json.dumps(sonuc, ensure_ascii=False, default=str).encode("utf-8"))
    if sonuc.get("hata"):
        raise RuntimeError(sonuc["hata"])
