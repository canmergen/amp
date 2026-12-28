# DIL MODELININ YORUMU sinamasi icin kucuk sunucu: arka uc GERCEK fe_agent kodudur; tablonun tamaminda sayim GERCEK (yerel) Spark
# ile calisir (ozet_spark._iliski_recetesi + iliski_tam.dogrula). Dil modeli TAKLITTIR (girdisi kaydedilir). Depolama bellektedir.
# TEST VERISI uydurmadir (gosterim amaclidir).   <venv python> yorum_sunucu.py <harness klasoru> <kapi>
import sys, json, time, random, datetime, traceback, threading, warnings; warnings.simplefilter("ignore")
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pandas as pd
from pyspark.sql import SparkSession
from fe_agent import kaynak_sayfa as K, tablo_yorum as Y, tam_ozet, kolon_iliski, llm, spark_is, ozet_spark
from fe_agent.akis_durum import AdimHatasi
KLASOR, KAPI = sys.argv[1], int(sys.argv[2])
random.seed(7)
N = 6000
sehirler = [("Ankara", "ANK06"), ("Izmir", "IZM35"), ("Bursa", "BRS16"), ("Adana", "ADN01"), ("Konya", "KNY42")]
ilceler = dict(("ILCE%02d" % i, sehirler[i % 5]) for i in range(40))
rows = []
for i in range(N):
    g = datetime.date(2023, 1, 1) + datetime.timedelta(days=random.randrange(700))
    x, y = random.randrange(1, 5000), random.randrange(1, 900)
    ilce = "ILCE%02d" % random.randrange(40)
    sehir, kod = ilceler[ilce]
    urun = "URN%04d" % random.randrange(60)
    a = 100000 + i
    rows.append({"MUSTERI_NO": a, "MUSTERI_KOPYA": a if i % 53 else a + 1, "ISLEM_TARIHI": g.isoformat(), "DONEM": int(g.strftime("%Y%m")) if i % 301 else 199901,
                 "URUN_KODU": urun, "ACIKLAMA": ("odeme %s havale" % urun) if i % 5 else "nakit islem kaydi", "ANAPARA": x, "FAIZ": y,
                 "TOPLAM_TUTAR": x + y if i % 67 else x + y + 5, "ILCE": ilce, "SEHIR": sehir, "SEHIR_KODU": kod,
                 "KANAL": random.choice(["SUBE"] * 6 + ["MOBIL"] * 3 + ["ATM"]), "HEDEF": 1 if i % 20 == 0 else 0})
df = pd.DataFrame(rows)
ozet, dag = tam_ozet.pandas_ozet(df)
ozet.update(zaman=1000.0, surum=K.OZET_SURUM)
ozet["iliski"] = kolon_iliski.kur(df.sample(2500, random_state=3), "rastgele", kaynak="tablo")
DAG = {"satir": N, "zaman": 1000.0, "kolon": dag, "payda": {}}
V = {"tablolar": ["ISLEM"], "adimlar": [], "tablo": {"ISLEM": {"kolonlar": list(df.columns), "tur": {}, "aciklama": {}, "roller": {}, "tablo_aciklama": "", "ozet": ozet, "rol_gec": True}}}
DEPO, GIRDI, AYAR = {}, [], {"llm_bekle": 1.2, "say_bekle": 2.0}
K._klasor = lambda durum: "deneme"; K._oku = lambda klasor: V; K._yaz = lambda klasor, veri: None
K._guncelle = lambda klasor, islev: islev(V)
K.sunucu_tablo.sunucu_mu = lambda ad: False; K._dataset_var_mi = lambda a: True
K._satir_oku = lambda ad, limit, onbellek=True: df.head(int(limit)).copy()
K._dagilim_oku = lambda klasor, tablo: DAG
K._hafiza_dosya_oku = lambda yol: json.loads(DEPO[yol]) if yol in DEPO else None
def _hy(yol, metin): DEPO[yol] = metin; return True
K._hafiza_dosya_yaz = _hy
K._hafiza_dosya_sil = lambda yol: bool(DEPO.pop(yol, None) is not None) or True

# ---- dil modeli (TAKLIT): bilerek YANLIS iki kolon yorumu yazar (kullanici duzeltecek); sayi yazmaz ----
def taklit(veri_metni, model=None, zaman_asimi=None):
    GIRDI.append(veri_metni); time.sleep(AYAR["llm_bekle"])
    kesin = "KULLANICININ YORUMLARI VE DÜZELTMELERİ" in veri_metni
    return {"ozet": "Tablo, müşterilerin işlemlerini işlem başına bir satır olarak tutar." + (" Kullanıcının verdiği bilgilere göre yazıldı." if kesin else ""),
            "kolonlar": [{"ad": "MUSTERI_NO", "yorum": "Müşteri numarasıdır." if kesin else "İşlemin tutarıdır."}, {"ad": "HEDEF", "yorum": "Müşterinin segmentidir."},
                         {"ad": "KANAL", "yorum": "İşlemin yapıldığı kanaldır."}, {"ad": "TOPLAM_TUTAR", "yorum": "Anapara ile faizin toplamıdır."}],
            "iliskiler": ["MUSTERI_KOPYA çoğu satırda MUSTERI_NO ile aynı değeri taşır."], "hassas": ["MUSTERI_NO müşteriyi tanımlayan bir kimlik kolonudur."],
            "kalite": ["DONEM kolonunda öteki dönemlerden kopuk bir değer vardır.", "KANAL kolonunda boş değer yoktur."],
            "uretilebilir": ["TOPLAM_TUTAR kolonunun müşteri başına ortalaması harcama düzeyini gösterir."]}, None
llm.tablo_yorumla = taklit

# ---- Dataiku isi yerine YEREL SPARK: tarifin «iliski» modu oldugu gibi calisir ----
spark = SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "4").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
sdf = spark.createDataFrame(df.where(pd.notnull(df), None)).cache(); sdf.count()
class Klasor(object):
    def upload_stream(self, yol, veri): DEPO["ozet:" + yol] = veri.decode("utf-8") if isinstance(veri, bytes) else veri.read().decode("utf-8")
KL = Klasor()
def _calistir(tarif, girdiler, istek, klasor, kosu_id=None):
    son = time.time() + AYAR["say_bekle"]
    while time.time() < son:                       # (is surerken «İptal» denenebilsin)
        K.iptal_denetle("deneme", "ISLEM", "iliski"); time.sleep(0.2)
    ozet_spark._iliski_recetesi(sdf, istek, KL, "ISLEM", kosu_id, datetime.datetime.now().isoformat(), time.time())
    return kosu_id
spark_is.calistir = _calistir
spark_is.suren_is_var = lambda tarif: False
spark_is.klasor = lambda ad: KL
spark_is.json_oku = lambda klasor, yol: json.loads(DEPO["ozet:" + yol]) if ("ozet:" + yol) in DEPO else None
spark_is.durdur = lambda *a, **k: True
DURUM = {"_oturum_id": "v1"}
class Uc(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _yolla(self, govde, tur="application/json; charset=utf-8"):
        b = govde if isinstance(govde, bytes) else json.dumps(govde, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", tur); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/__be/"): return self._yolla({"tamam": False, "hata": "yok"})
        self._yolla(open(KLASOR + "/harness/index.html", "rb").read(), "text/html; charset=utf-8")
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try: g = json.loads(self.rfile.read(n) or b"{}")
        except Exception: g = {}
        ad = self.path.split("/__be/")[-1].split("?")[0]
        try:
            if ad == "kaynak_islem":
                try: return self._yolla(dict(K.islem(DURUM, str(g.get("islem") or "durum"), g), tamam=True))
                except AdimHatasi as e: return self._yolla({"tamam": False, "hata": str(e), "alan": K.alan(DURUM)})
            if ad == "datasetler": return self._yolla({"datasetler": ["ISLEM"], "atlanan": [], "belirsiz_yetki": [], "kapsam": "erisim"})
            if ad == "mesaj": return self._yolla({"cevap": "", "metin": "", "secenekler": []})
            if ad == "__durum": return self._yolla({"V": V, "girdi": GIRDI, "satir": N, "isler": dict(("|".join(k), v) for k, v in K._ISLER.items())})
            if ad == "__ayar":
                exec(g.get("kod") or "", {"V": V, "K": K, "AYAR": AYAR, "DEPO": DEPO})
                return self._yolla({"tamam": True})
            return self._yolla({"tamam": False, "hata": "yok"})
        except Exception as e:
            sys.stderr.write("HATA %s %s\n%s\n" % (ad, g.get("islem"), traceback.format_exc())); sys.stderr.flush()
            return self._yolla({"tamam": False, "hata": "sinama sunucusu: %s" % e})
print("hazir", flush=True)
ThreadingHTTPServer(("127.0.0.1", KAPI), Uc).serve_forever()
