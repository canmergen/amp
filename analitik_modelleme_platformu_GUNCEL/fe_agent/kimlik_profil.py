# -*- coding: utf-8 -*-
"""fe_agent/kimlik_profil.py - KIMLIK ICI PROFIL: tabloyu tekil kimlik basina TEK SATIRA indirmek icin neyin gerektigi.

Soru: «Bu tabloda ayni kimlik icin cok satir var; hangi kolonlar tekilligi bozuyor ve her biri icin ne yapilmali?»
Cevabi dil modeli DEGIL kod verir, iki adimda:
  1) OLCUM (fe_agent/ozet_spark.kimlik_profili; Spark, tek gecis): her kolon kac kimlikte birden cok farkli deger aliyor;
     kimlik basina kac satir var. Sonuc sayilardir.
  2) SINIF ve OZETLEME AILESI (bu modul; saf kurallar): kolon kimlik icinde SABIT ise oldugu gibi tasinir; DEGISIYORSA
     kolonun turune gore hangi ozetleme ailesinin uygulanacagi bellidir (tutar -> adet / toplam / ortalama; az degerli kod
     -> deger basina ayri degisken; tarih -> pencereler; kimlik benzeri -> farkli deger sayisi; serbest metin -> konular).
Dil modeli bu tabloyu GORUR (bilgi_metni) ve onun uzerinden SECER: hangi kirilim anlamli, hangi tarih referans, hangi
pencereler. Aile kurallari dil modelinin isini mekanik kisimdan kurtarir ve onerisinin denetlenebilir bir tabani olur.

OLCUMUN KAYNAGI (kayitta "kaynak"): "ornek" kimlik bazli orneklem veri seti (secilen kimliklerin BUTUN satirlari: kimlik
ici olculer KESIN, tabloya oranlar orneklemden); "hizli" kolon ozetinin hizli taramasinin dosyalari (bir kimligin butun
satirlari bu dosyalarda olmayabilir: «degisen» paylar ve kimlik basina satir EN AZ degerlerdir); "tam" tablonun tamami.
"""
from fe_agent import on_filtre

KAYNAKLAR = (("ornek", "Kimlik bazlı örneklem"), ("hizli", "Hızlı tarama"), ("tam", "Tablonun tamamı"))
KAYNAK_ADI = dict(KAYNAKLAR)
AILELER = (("anahtar", "Anahtar (tekil kimlik)"),
           ("tasi", "Olduğu gibi taşınır (anahtara eklenir)"),
           ("olcu", "Adet, toplam, ortalama, en küçük, en büyük"),
           ("kirilim", "Değer başına ayrı adet ve toplam"),
           ("zaman", "Pencereler; son ve ilk işlemden bu yana gün; işlem yapılan gün ve ay sayısı"),
           ("farkli", "Farklı değer sayısı; karşı tarafsa yoğunlaşma ve karşılıklı işlem"),
           ("konu", "Konulara göre adet"),
           ("kisisel", "Değeri değişken olmaz; başka bir kolonla aynı olup olmadığına bakılabilir"),
           ("olculmedi", "Ölçülemedi (kolonun tipi karşılaştırılamıyor)"))
AILE_ADI = dict(AILELER)
SINIFLAR = {"anahtar": "Anahtar", "sabit": "Sabit", "degisen": "Değişiyor", "olculmedi": "Ölçülemedi"}


def aile(o, tur, sinif):
    """Kolonun ozetleme ailesi. o: kolon ozeti kaydi (olmayabilir); tur: tablonun kolon turu; sinif: anahtar / sabit /
    degisen / olculmedi."""
    if sinif == "anahtar":
        return "anahtar"
    if sinif == "olculmedi":
        return "olculmedi"
    if sinif == "sabit":
        return "tasi"
    o = o or {}
    if o.get("metin_turu") == "kisisel":
        return "kisisel"
    if o.get("kimlik") or o.get("metin_turu") == "kimlik":
        return "farkli"
    t = o.get("tur")
    if t == "kategorik":
        # YYYYAA / YYYYAAGG gibi az farkli degerli tam sayi kolonu ozette «kategorik» gorunur ama bir TARIHTIR (donem):
        # deger basina degisken degil, pencere gerekir
        from fe_agent import iskelet
        return "zaman" if iskelet.bicim_bul(o) else "kirilim"
    if t == "sayısal":
        return "olcu"
    if t == "tarih":
        return "zaman"
    if t == "metin":
        return "konu" if o.get("metin_turu") == "serbest" else "farkli"
    a = on_filtre.aile(tur)
    return "olcu" if a == "sayi" else "zaman" if a == "tarih" else "farkli"


def satirlar(t, profil):
    """Tablonun (calisilan) kolonlari, profilin olcumuyle: [{"ad", "tur", "sinif", "sinif_adi", "degisen": kimlik sayisi,
    "pay": degisen / kimlik sayisi, "kismen_bos", "aile", "aile_adi"}] (tablodaki sirayla). Olcumu olmayan kolon (profilden
    sonra eklenmis) listede yer almaz."""
    kimlik = set(str(k).lower() for k in profil.get("kimlik") or [])
    olcum = profil.get("kolon") or {}
    olculemeyen = set(profil.get("olculemeyen") or [])
    n = int(profil.get("kimlik_sayisi") or 0)
    ozet = ((t.get("ozet") or {}).get("kolon")) or {}
    turler = t.get("tur") or {}
    cikti = []
    for k in t.get("kolonlar") or []:
        if str(k).lower() in kimlik:
            sinif, m = "anahtar", {}
        elif k in olculemeyen:
            sinif, m = "olculmedi", {}
        elif k in olcum:
            m = olcum[k]
            sinif = "degisen" if int(m.get("degisen") or 0) > 0 else "sabit"
        else:
            continue
        a = aile(ozet.get(k), turler.get(k), sinif)
        degisen = int(m.get("degisen") or 0)
        cikti.append({"ad": k, "tur": turler.get(k, ""), "sinif": sinif, "sinif_adi": SINIFLAR[sinif], "degisen": degisen,
                      "pay": round(float(degisen) / n, 6) if n and sinif in ("sabit", "degisen") else None,
                      "kismen_bos": int(m.get("kismen_bos") or 0), "aile": a, "aile_adi": AILE_ADI[a]})
    return cikti


def guncel(profil, kimlik, filtre):
    """Profil tablonun SIMDIKI tekil kimligi ve on filtresiyle mi hesaplandi."""
    return ([str(k).lower() for k in profil.get("kimlik") or []] == [str(k).lower() for k in kimlik or []]
            and on_filtre.imza(profil.get("filtre") or []) == on_filtre.imza(filtre or []))


def alan(t, profil, kimlik, filtre):
    """Sayfaya giden profil kaydi (yoksa None)."""
    if not isinstance(profil, dict) or not profil.get("kimlik_sayisi"):
        return None
    n, satir = int(profil["kimlik_sayisi"]), int(profil.get("satir") or 0)
    liste = satirlar(t, profil)
    return {"zaman": profil.get("zaman") or 0, "sure": profil.get("sure"), "kimlik": list(profil.get("kimlik") or []),
            "kaynak": profil.get("kaynak") or "tam", "kaynak_adi": KAYNAK_ADI.get(profil.get("kaynak"), KAYNAK_ADI["tam"]),
            "kesin": profil.get("kaynak") != "hizli", "kimlik_sayisi": n, "satir": satir,
            "cok_satirli": int(profil.get("cok_satirli") or 0), "cok_satirli_pay": round(float(profil.get("cok_satirli") or 0) / n, 6),
            "satir_ortalama": round(float(satir) / n, 2), "satir_medyan": profil.get("satir_medyan"), "satir_p95": profil.get("satir_p95"),
            "satir_en_cok": profil.get("satir_en_cok"), "tekil": int(profil.get("cok_satirli") or 0) == 0,
            "filtre_metin": on_filtre.metin(profil.get("filtre") or []), "guncel": guncel(profil, kimlik, filtre),
            "kolonlar": liste, "sabit": sum(1 for x in liste if x["sinif"] == "sabit"), "degisen": sum(1 for x in liste if x["sinif"] == "degisen")}


def _yuzde(oran):
    return ("%.2f" % (float(oran) * 100.0)).rstrip("0").rstrip(".")


def bilgi_metni(t, profil):
    """Dil modeline giden KIMLIK ICI PROFIL blogu (profil yoksa bos metin). Butun sayilar olcumden (kod hesapladi)."""
    a = alan(t, profil, profil.get("kimlik") if isinstance(profil, dict) else None, (profil or {}).get("filtre") if isinstance(profil, dict) else None)
    if not a:
        return ""
    bas = "KİMLİK İÇİ PROFİL (sistem ölçtü; kaynak: %s%s). Tekil kimlik: %s. Kimlik sayısı %d; kimlik başına satır: ortalama %s, medyan %s, en çok %s." % (
        a["kaynak_adi"].lower(), "" if a["kesin"] else "; bir kimliğin bütün satırları bu kaynakta olmayabilir, değerler EN AZ değerlerdir",
        ", ".join(a["kimlik"]), a["kimlik_sayisi"], ("%.2f" % a["satir_ortalama"]).rstrip("0").rstrip("."), a["satir_medyan"], a["satir_en_cok"])
    if a["tekil"]:
        return bas + "\n  Her kimliğin TEK satırı var: tablo zaten kimlik başına tek satır; özetleme gerekmez."
    sabit = [x["ad"] for x in a["kolonlar"] if x["sinif"] == "sabit"]
    satir = [bas, "  Kimlik içinde SABİT kolonlar (özetlenmez; anahtara eklenirse sonuçta taşınır): %s" % (", ".join(sabit) or "yok"),
             "  Kimlik içinde DEĞİŞEN kolonlar (kimlik başına tek satır için ÖZETLENMELİ; kolon | değiştiği kimliklerin payı | uygun özetleme):"]
    for x in a["kolonlar"]:
        if x["sinif"] == "degisen":
            satir.append("    - %s | %%%s | %s" % (x["ad"], _yuzde(x["pay"]), x["aile_adi"]))
    return "\n".join(satir)
