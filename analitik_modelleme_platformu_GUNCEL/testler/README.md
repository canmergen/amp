# Testler

Platformun bu klasördeki testleri Dataiku olmadan, geliştirme makinesinde çalışır. Arka uç gerçek `fe_agent` kodudur; Dataiku (`dataiku_taklit/`) ve dil modeli taklittir. Test verileri uydurmadır (gösterim amaçlıdır); gerçek veri, tablo ya da kolon adı içermez.

## Çalıştırma

Depo kökünden:

```
testler/calistir.sh            # hepsi
testler/calistir.sh sunucu     # yalnız sunucu testleri (python3 + pandas yeter)
testler/calistir.sh spark      # gerçek (yerel) Spark testleri
testler/calistir.sh ekran      # gerçek tarayıcı testleri
```

Gerekeni bulunmayan bölüm atlanır ve atlandığı yazılır; hiçbir test sessizce geçmiş sayılmaz.

| Bölüm | Gereken | Ortam değişkeni |
|---|---|---|
| sunucu | `python3`, `pandas` | `AMP_PYTHON` (varsayılan `python3`) |
| spark | `pyspark` 3.5 ve `pandas` kurulu bir python, Java | `AMP_SPARK_PYTHON` (o python'un yolu) |
| ekran | `node`, `playwright` modülü ve Chromium | `NODE_PATH` (modülün klasörü) |

`AMP_TEST_CIKTI`: ekran görüntülerinin ve geçici dosyaların yazılacağı klasör (verilmezse geçici klasör açılır). `AMP_TEST_KAPI`: test sunucularının kapısı (varsayılan 5701 ve 5702).

Spark için örnek kurulum: `python3 -m venv ~/amp_spark && ~/amp_spark/bin/pip install pyspark==3.5.6 pandas`, sonra `AMP_SPARK_PYTHON=~/amp_spark/bin/python testler/calistir.sh`.

## Dosyalar

| Dosya | Neyi sınar | Denetim |
|---|---|---|
| `soy_test.py` | Üretilen tablonun soyu, adımları, akış şeması kaydı | 26 |
| `yorum_test.py` | Dil modelinin yorumu: sayılar tablonun tamamından (bağımsız pandas hesabıyla karşılaştırılır), kişisel veri gitmez, düzenleme, kullanıcının yorumu, sayım kaydı | 61 |
| `iliski_spark_test.py` | Kolonlar arası bulguların tablonun tamamında sayımı: Spark = pandas (dokuz ilişki türü) | 37 |
| `sayim_spark_test.py` | Adım başına çıkan satır: Spark sayımı = adımları sırayla uygulayan hesap = pandas | 49 |
| `sayim_uc_test.py` | Sayfa kaydından akış şemasına (gerçek Spark) | 13 |
| `soy_ui.js` | Sekme grubu, «Tablo Akışını Çiz» (tarayıcı) | 23 |
| `sayim_ui.js` | Şemada adım başına çıkan satır (tarayıcı) | 4 |
| `yorum_ui.js` | «Dil Modelinin Yorumu»: «Tablonun Tamamında Say» (gerçek Spark), «Düzenle», «Sizin Yorumunuz», yer değiştirme yok (tarayıcı) | 29 |

Yardımcılar: `harness_yap.py` (webapp dosyalarını tek sınama sayfasına koyar), `soy_sunucu.py` ve `yorum_sunucu.py` (sayfanın isteklerini gerçek kodla cevaplayan küçük sunucular; depolama bellektedir).

## Kapsam

Bu klasör yalnız buraya eklendiği günden sonraki işlerin testlerini taşır. `OKU_ONCE.md`'de adı geçen daha eski testler (`uygula_test`, `parca_ui.js` gibi) depoya alınmadan önce geçici klasörde yazılmıştı ve burada yoktur. Hiçbir test canlı Dataiku'yu ya da gerçek dil modelini çalıştırmaz.
