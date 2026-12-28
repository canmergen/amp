# TABLO SOYU sinamasi icin kucuk sunucu: sayfayi verir ve arka uc isteklerini GERCEK fe_agent koduyla cevaplar (kaynak_sayfa.islem,
# tasarim.islem). Depolama bellektedir; Dataiku taklittir. TEST VERISI uydurmadir (gosterim amaclidir).
# python3 soy_sunucu.py <harness klasoru> <kapi>
import sys, json, traceback, warnings; warnings.simplefilter("ignore")
from http.server import BaseHTTPRequestHandler, HTTPServer
import pandas as pd
from fe_agent import kaynak_sayfa as K, tasarim as T
from fe_agent.akis_durum import AdimHatasi
KLASOR, KAPI = sys.argv[1], int(sys.argv[2])
KOL = {"ISLEM": ["MUSTERI_NO", "DONEM", "TUTAR", "KANAL", "SUBE", "ACIKLAMA"], "KITLE": ["MUSTERI_NO", "DONEM", "HEDEF", "SEGMENT"], "ISLEM_HEDEFLI": ["MUSTERI_NO", "DONEM", "TUTAR", "HEDEF", "SEGMENT"], "URUN": ["MUSTERI_NO", "URUN_KODU"]}
EK = [{"ad": c, "tur": "ekle", "tablo": "KITLE", "kolon": c, "anahtar": [["MUSTERI_NO", "MUSTERI_NO"], ["DONEM", "DONEM"]], "yalniz_eslesen": True} for c in ("HEDEF", "SEGMENT")]
def tablo(ad, **ek):
    return dict({"kolonlar": list(KOL[ad]), "tur": dict((c, "tam sayı") for c in KOL[ad]), "aciklama": {}, "roller": {}, "tablo_aciklama": ""}, **ek)
HAZ = [{"tur": "ekle", "tablo": "KITLE", "anahtar": [["MUSTERI_NO", "MUSTERI_NO"], ["DONEM", "DONEM"]], "kolonlar": [{"kolon": "HEDEF", "ad": "HEDEF"}, {"kolon": "SEGMENT", "ad": "SEGMENT"}], "yalniz_eslesen": True}]
V = {"tablolar": ["ISLEM", "KITLE", "ISLEM_HEDEFLI", "URUN"], "adimlar": [], "tablo": {
    "ISLEM": tablo("ISLEM", ozet={"satir": 16000, "kolon": {}, "zaman": 1, "surum": K.OZET_SURUM}, sade_turet=EK, kenarda=True, hazirlik=HAZ,
                   sade_veri={"ad": "ISLEM_HEDEFLI", "satir": 928, "kolon": 5, "zaman": 1765000000}),
    "KITLE": tablo("KITLE"), "URUN": tablo("URUN"),
    "ISLEM_HEDEFLI": tablo("ISLEM_HEDEFLI", sade_kaynak={"tablo": "ISLEM", "zaman": 1765000000, "filtre_metin": "", "turet": ["HEDEF", "SEGMENT"], "ozet_kimlik": [],
                                                         "ekle": K.soy_ekleri(EK), "satir": 928})}}
V["tablo"]["ISLEM"]["kolonlar"] = ["MUSTERI_NO", "DONEM", "TUTAR", "HEDEF", "SEGMENT"]; V["tablo"]["ISLEM"]["tum_kolonlar"] = list(KOL["ISLEM"])
V["tablo"]["ISLEM"]["kolon_secim"] = {"mod": "tut", "kolonlar": ["MUSTERI_NO", "DONEM", "TUTAR"]}
V["tablo"]["ISLEM_HEDEFLI"]["sade_kaynak"]["adimlar"] = K.soy_adimlari(V["tablo"]["ISLEM"])
DEPO = {}
K._klasor = lambda durum: "deneme"; K._oku = lambda klasor: V; K._yaz = lambda klasor, veri: None
def _guncelle(klasor, islev): return islev(V)
K._guncelle = _guncelle
K.sunucu_tablo.sunucu_mu = lambda ad: False; K._dataset_var_mi = lambda a: True
K._satir_oku = lambda ad, limit, onbellek=True: pd.DataFrame({c: [1, 2, 3] for c in KOL.get(str(ad).split(".")[-1], ["X"])})
K._hafiza_dosya_oku = lambda yol: json.loads(DEPO[yol]) if yol in DEPO else None
def _hy(yol, metin): DEPO[yol] = metin; return True
K._hafiza_dosya_yaz = _hy
K._hafiza_dosya_sil = lambda yol: bool(DEPO.pop(yol, None) is not None) or True
DURUM = {"_oturum_id": "v1"}
KULLANICI = "deneme"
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
            if ad == "tasarim_islem":
                g.pop("_durum", None); g.pop("_calisma", None)
                if str(g.get("islem") or "") in ("calisma_sema", "tablo_akisi"): g["_durum"] = DURUM; g["_calisma"] = "v1"
                try: return self._yolla(dict(T.islem(KULLANICI, str(g.get("islem") or "liste"), g), tamam=True))
                except AdimHatasi as e: return self._yolla({"tamam": False, "hata": str(e), "tahtalar": T.liste(KULLANICI)})
            if ad == "datasetler": return self._yolla({"datasetler": list(KOL), "atlanan": [], "belirsiz_yetki": [], "kapsam": "erisim"})
            if ad == "mesaj": return self._yolla({"cevap": "", "metin": "", "secenekler": []})
            if ad == "__durum": return self._yolla({"V": V, "depo": sorted(DEPO)})
            if ad == "__ayar":                                  # (test: sayfa kaydini degistirir)
                exec(g.get("kod") or "", {"V": V, "K": K, "tablo": tablo, "EK": EK})
                return self._yolla({"tamam": True})
            return self._yolla({"tamam": False, "hata": "yok"})
        except Exception as e:
            sys.stderr.write("HATA %s %s\n%s\n" % (ad, g.get("islem"), traceback.format_exc())); sys.stderr.flush()
            return self._yolla({"tamam": False, "hata": "sinama sunucusu: %s" % e})
HTTPServer(("127.0.0.1", KAPI), Uc).serve_forever()
