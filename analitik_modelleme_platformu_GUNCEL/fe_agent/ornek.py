"""ANALIZ ORNEGI: buyuk veride bulgular (02.1) ve olcumler (02.2) egitim satirlarinin bir ORNEGINDE yapilir.

Ilke: ANALIZ ORNEKTE, UYGULAMA BUTUN SATIRLARDA. Duzeltmeler ve uretilen kolonlar butun satirlara
uygulanir; tekrar eden satir ve setler arasi ortak kayit gibi SATIR kurallari tablonun tamaminda calisir.

Egitim satiri ANALIZ_SATIR_EN_COK'u gecmiyorsa ornek ALINMAZ (hicbir sey degismez).
Ornek TABAKALIDIR ve her calistirmada AYNIDIR (sabit tohum):
  - hedefin her sinifindan ayni oranda; az gorulen sinif en az ANALIZ_SINIF_EN_AZ satirla (o kadar yoksa
    hepsi) temsil edilir. Az gorulen sinif boyle korununca siniflarin orani ornekte degisir: C-value
    (siralamaya bakar) bundan etkilenmez; hedef orani ve IV gibi sayilar ornege gore okunmalidir.
  - donem kolonu varsa her sinifin icinde donemlerin payi korunur (donem sirasiyla esit aralikli secim).
"""
import numpy as np
import pandas as pd

ANALIZ_SATIR_EN_COK = 300000
ANALIZ_SINIF_EN_AZ = 20000
ANALIZ_SINIF_EN_COK = 20          # hedefte bundan cok farkli deger varsa tabakalama yapilmaz (duz rastgele)
ANALIZ_TOHUM = 17


def analiz_ornegi(df, maske=None, hedef=None, donem=None, en_cok=None):
    """maske: analiz edilecek satirlar (None: hepsi). Doner: (ornek maskesi (bool dizi, df satirlari
    sirasinda), bilgi). Ornek alinmadiysa (satir <= en_cok) maske aynen doner ve bilgi None'dir.
    bilgi: {"satir", "ornek", "sinir", "sinif": {deger: [satir, ornek]}, "donem": donem korundu mu}."""
    n_df = len(df)
    m = np.ones(n_df, dtype=bool) if maske is None else np.asarray(pd.Series(maske).fillna(False), dtype=bool)
    en_cok = int(ANALIZ_SATIR_EN_COK if en_cok is None else en_cok)
    n = int(m.sum())
    if en_cok <= 0 or n <= en_cok:
        return m, None
    rs = np.random.RandomState(ANALIZ_TOHUM)
    konum = np.flatnonzero(m)
    rast = rs.rand(n)
    if hedef is not None and hedef in df.columns:
        y = pd.Series(df[hedef].to_numpy()[konum]).astype(object).where(lambda s_: s_.notna(), "(boş)")
        siniflar = y.value_counts()
        if len(siniflar) > ANALIZ_SINIF_EN_COK:
            y, siniflar = pd.Series(["hepsi"] * n), pd.Series({"hepsi": n})
    else:
        y, siniflar = pd.Series(["hepsi"] * n), pd.Series({"hepsi": n})
    oran = en_cok / float(n)
    pay = {c: int(min(nc, max(round(nc * oran), min(nc, ANALIZ_SINIF_EN_AZ if len(siniflar) > 1 else 0), 1)))
           for c, nc in siniflar.items()}
    fazla = sum(pay.values()) - en_cok
    for c in sorted(pay, key=lambda c_: -pay[c_]):           # az gorulen sinif korunduysa cok gorulenden dus
        if fazla <= 0:
            break
        dus = min(fazla, max(0, pay[c] - int(round(siniflar[c] * oran * 0.5))))
        pay[c] -= dus
        fazla -= dus
    donem_var = bool(donem) and donem in df.columns
    d = df[donem].to_numpy()[konum] if donem_var else None
    sec = np.zeros(n, dtype=bool)
    yv = y.to_numpy()
    for c, k in pay.items():
        ix = np.flatnonzero(yv == c)
        if k >= len(ix):
            sec[ix] = True
            continue
        if donem_var:
            # donem sirasiyla (ayni donem icinde rastgele) dizilip esit aralikla alinir: donem paylari korunur
            sira = ix[np.lexsort((rast[ix], pd.Series(d[ix]).astype(str).to_numpy()))]
            sec[sira[np.floor(np.arange(k) * (len(ix) / float(k))).astype(int)]] = True
        else:
            sec[ix[np.argsort(rast[ix])[:k]]] = True
    cikti = np.zeros(n_df, dtype=bool)
    cikti[konum[sec]] = True
    bilgi = {"satir": n, "ornek": int(sec.sum()), "sinir": en_cok, "donem": donem_var,
             "sinif": {str(c): [int(siniflar[c]), int(pay[c])] for c in siniflar.index}}
    return cikti, bilgi


def ornek_metni(bilgi, ne="Ölçümler", uygulanan="Üretilen kolonlar"):
    """Kartta gosterilen aciklama (sayilar kodun saydigi)."""
    if not bilgi:
        return ""
    b = lambda v: format(int(v), ",d").replace(",", ".")
    cok_sinif = len(bilgi.get("sinif") or {}) > 1
    return ("Büyük veri: %s Train (MS) satırlarının %s satırlık örneğinde yapıldı (Train %s satır; örnek sınırı %s). "
            "%sÖrnek her çalıştırmada aynıdır. %s bütün satırlara uygulanır."
            % (ne[0].lower() + ne[1:], b(bilgi["ornek"]), b(bilgi["satir"]), b(bilgi["sinir"]),
               ("Örnek hedefin her sınıfından%s alınır; az görülen sınıf korunur. "
                % (" ve her dönemden payı kadar" if bilgi.get("donem") else "")) if cok_sinif
               else ("Örnekte dönemlerin payı korunur. " if bilgi.get("donem") else ""),
               uygulanan))
