# -*- coding: utf-8 -*-
"""fe_agent/adim_sayim.py - ADIM BASINA CIKAN SATIR: uretilen tablo YAZILDIKTAN SONRA, satir cikaran her hazirlik adiminda
kac satirin ciktigini sayar (Tasarim Tahtasi'ndaki tablo akisi icin).

NEDEN AYRI BIR GECIS: tabloyu yazan is filtreleri okuma asamasina iterek calisir (cikacak satir hic islenmez); adim basina
sayi icin o satirlarin da gorulmesi gerekir. Yazan ise DOKUNULMAZ (ne hizi ne sonucu degisir). Sayim, tablo yazildiktan
sonra kaynak tabloyu YALNIZ gereken kolonlarla bir kez daha tarar ve TEK toplamada butun adimlarin sayisini verir:
    c0 = kaynagin satiri,  c_k = satir cikaran ilk k adimin HEPSINDEN gecen satir   ->   k. adimda cikan = c_(k-1) - c_k
Adimlar satir satir calistigi icin (hazirlik.py «HESAP SIRASI») "ilk k adimdan gecen" satirlar o adimlarin kosullarinin VE'sidir.
«Karsiligi olmayan satirlari cikar» adimi sayimda LEFT JOIN + «karsiligi var» bayragi olur (satir dusmez, bayrak sayilir);
eslesme kurallari yazan isle AYNI islevden gelir (duzenleme.spark_ekle).

NE ZAMAN: satir cikaran EN AZ IKI islem varsa (filtre adimi, «karsiligi olmayanlari cikar» adimi, birebir ayni satirlarin
teki). Tek islem varsa cikan satir zaten kaynak - yazilan'dir: sayim YAPILMAZ (ek tarama olmaz).
NE ZAMAN YAPILMAZ (nedeni sonuca yazilir; tablo yine yazilmistir): proje degiskeni amp_adim_sayim = 0; sayimda bakilacak oteki
tablo bellege sigmiyor (buyuk tablonun tamami yeniden dizilirdi); sayim hata verdi.
CIFT DIKIS: ozetleme ve «teki kalsin» yokken son sayi (c_m) YAZILAN tablonun satir sayisina ESIT olmalidir; «teki kalsin»
varken ondan kucuk olamaz. Tutmazsa sayilarin HEPSI atilir (yanlis sayi gosterilmez)."""
import json
import time

from fe_agent import duzenleme, hazirlik, on_filtre

BAYRAK = "AMP_SAY_%d"                   # (adimin «bu satir adimdan gecti mi» kolonu; yalniz sayimda, veri setine yazilmaz)
VAR_KOLON = "AMP_SAY_VAR"               # (oteki tabloya eklenen isaret: eslesen satirda dolu gelir)
KAPATAN_DEGISKEN = "amp_adim_sayim"     # (proje degiskeni; "0": sayim yapilmaz)


def cikaran_mi(adim):
    """Adim satir cikarir mi (filtre; «karşılığı olmayan satırları çıkar» secili baska tablodan kolon adimi)."""
    if not isinstance(adim, dict):
        return False
    if adim.get("tur") == "filtre":
        return bool(adim.get("kosullar"))
    return adim.get("tur") == "ekle" and adim.get("yalniz_eslesen") is True


def cikaranlar(sira):
    """Satir cikaran adimlarin listedeki yerleri (sirasiyla)."""
    return [i for i, a in enumerate(sira or []) if cikaran_mi(a)]


def gerekli(sira, tekrar=False):
    """Sayim gerekir mi: satir cikaran en az iki islem (adimlar + «teki kalsin») ve en az bir adim."""
    n = len(cikaranlar(sira))
    return n >= 1 and n + (1 if tekrar else 0) >= 2


def uyumlu(sira, turet, filtre):
    """Adim listesi, ise giden iki duz listeyle (yeni kolonlar, filtre) AYNI seyi mi anlatiyor."""
    try:
        yaz = lambda v: json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)        # noqa: E731
        return ([str(x["ad"]) for x in hazirlik.turetler(sira)] == [str(x["ad"]) for x in turet or []]
                and yaz(hazirlik.filtre(sira)) == yaz([dict(k) for k in filtre or []]))
    except Exception:           # pylint: disable=broad-except
        return False


def _sonra_bakilir(adim, sonrakiler):
    """«Başka tablodan kolon» adiminin getirdigi kolonlardan birine SONRAKI bir adim bakiyor mu (temkinli: adin, sonraki
    adimlarin tanimlarinda gecmesi yeter). Bakilmiyorsa sayimda o birlestirme yapilmaz (satir sayisini degistirmez)."""
    metin = json.dumps(sonrakiler, ensure_ascii=False, default=str).lower()
    return any(('"%s"' % str(k.get("ad") or k.get("kolon") or "").lower()) in metin for k in adim.get("kolonlar") or [])


def spark_say(kaynak_df, sira, digerler):
    """[c0, c1, ..., cm]: kaynagin satiri ve satir cikaran her adimdan SONRA kalan satir (adim sirasiyla). TEK toplama."""
    from pyspark.sql import functions as F
    df, bayraklar = kaynak_df, []
    once = len(duzenleme.EKLE_KARARLAR)
    try:
        for i, a in enumerate(sira):
            tur = a.get("tur")
            if tur == "kolon":
                if duzenleme.tur(a["tanim"]) == "ekle" and a["tanim"].get("yalniz_eslesen"):
                    raise ValueError("eski biçimde kaydedilmiş «karşılığı olmayan satırları çıkar» adımı sayılamıyor")
                df = duzenleme.spark_uygula(df, [a["tanim"]], digerler)
            elif tur == "ekle":
                tanimlar = hazirlik.ekle_tanimlari(a)
                if a.get("yalniz_eslesen") is True:
                    # (satir DUSMEZ: left join; oteki tablodaki isaret eslesen satirda dolu gelir)
                    bayrak = BAYRAK % i
                    diger = duzenleme._diger_iste(digerler, a["tablo"], tanimlar[0]["ad"]).withColumn(VAR_KOLON, F.lit(1))    # pylint: disable=protected-access
                    grup = [dict((k, v) for k, v in t.items() if k != "yalniz_eslesen") for t in tanimlar]
                    grup.append(dict(grup[0], ad=bayrak, kolon=VAR_KOLON))
                    df = duzenleme.spark_ekle(df, diger, grup)
                    df = df.withColumn(bayrak, F.col(bayrak).isNotNull())
                    bayraklar.append(bayrak)
                elif _sonra_bakilir(a, sira[i + 1:]):
                    df = duzenleme.spark_uygula(df, tanimlar, digerler)
            elif tur == "filtre" and a.get("kosullar"):
                bayrak = BAYRAK % i
                df = df.withColumn(bayrak, F.coalesce(on_filtre.spark_kosul(df, a["kosullar"]), F.lit(False)))     # (bos sonuc: satir gecmez)
                bayraklar.append(bayrak)
        sigmayan = [k for k in duzenleme.EKLE_KARARLAR[once:] if k.get("yontem") != "yayin"]
        if sigmayan:
            raise ValueError("%s tablosu belleğe sığmadığı için sayım yapılmadı (kaynak tablonun tamamı yeniden dizilirdi)" % sigmayan[0].get("tablo"))
    finally:
        del duzenleme.EKLE_KARARLAR[once:]          # (sayimin birlestirme kararlari isin kaydina karismaz)
    tum, ifadeler = None, [F.count(F.lit(1)).alias("c0")]
    for n, b in enumerate(bayraklar):
        tum = F.col(b) if tum is None else (tum & F.col(b))
        ifadeler.append(F.sum(F.when(tum, 1).otherwise(0)).alias("c%d" % (n + 1)))
    satir = df.agg(*ifadeler).collect()[0]
    return [int(satir[n] or 0) for n in range(len(ifadeler))]


def degerlendir(sayilar, yazilan, tekrar=False, ozetli=False):
    """Sayilari YAZILAN tabloyla sinar (bkz. «CIFT DIKIS»). Tutuyorsa {"kaynak", "kalan": [c1..cm] (, "tekrar_cikan")};
    tutmuyorsa nedeniyle ValueError."""
    sayilar = [int(x) for x in sayilar]
    if len(sayilar) < 2 or any(x < 0 for x in sayilar) or any(a < b for a, b in zip(sayilar, sayilar[1:])):
        raise ValueError("sayılar tutarsız")
    cikti = {"kaynak": sayilar[0], "kalan": sayilar[1:]}
    if ozetli:
        return cikti                    # (ozetleme satir sayisini degistirir: yazilan tabloyla sinanamaz)
    yazilan = int(yazilan)
    if tekrar:
        if sayilar[-1] < yazilan:
            raise ValueError("sayım yazılan tabloyla tutmadı (adımlardan geçen %d satır, yazılan %d satır)" % (sayilar[-1], yazilan))
        cikti["tekrar_cikan"] = sayilar[-1] - yazilan
    elif sayilar[-1] != yazilan:
        raise ValueError("sayım yazılan tabloyla tutmadı (adımlardan geçen %d satır, yazılan %d satır)" % (sayilar[-1], yazilan))
    return cikti


def is_sayimi(kaynak_df, sira, digerler, turet, filtre, yazilan, tekrar=False, ozetli=False, kapali=False):
    """Isin cagirdigi tek islev; HATA VERMEZ. Doner: degerlendir'in ciktisi + "sn" ya da {"neden", "sn"}."""
    bas = time.time()
    try:
        if kapali:
            raise ValueError("adım başına sayım kapalı (%s = 0)" % KAPATAN_DEGISKEN)
        if not gerekli(sira, tekrar):
            raise ValueError("satır çıkaran tek işlem var")
        if not uyumlu(sira, turet, filtre):
            raise ValueError("adım listesi işin ayarlarıyla uyuşmuyor")
        cikti = degerlendir(spark_say(kaynak_df, sira, digerler), yazilan, tekrar, ozetli)
    except Exception as e:      # pylint: disable=broad-except
        cikti = {"neden": str(e).split("\n")[0][:300]}
    cikti["sn"] = int(round(time.time() - bas))
    return cikti


def adimlara_yaz(adimlar, sayim):
    """Akis semasinin adimlarina (kaynak_sayfa.soy_adimlari) adim basina CIKAN satiri yazar ("cikan"). Satir cikaran adim sayisi
    sayimla ayni degilse hicbirine yazmaz. Doner: yazildi mi."""
    kalan = sayim.get("kalan") if isinstance(sayim, dict) else None
    hedef = [a for a in adimlar or [] if a.get("tur") == "filtre" or (a.get("tur") == "ekle" and a.get("yalniz_eslesen"))]
    if not isinstance(kalan, list) or len(kalan) != len(hedef) or not hedef:
        return False
    onceki = int(sayim["kaynak"])
    for a, k in zip(hedef, kalan):
        a["cikan"] = onceki - int(k)
        onceki = int(k)
    return True
