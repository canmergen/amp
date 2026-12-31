# Katip · Kurumsal Analitik, Tahminleme ve İçgörü Platformu

Ham veriden final modele kadar model geliştirme sürecini tek ve izlenebilir bir
çalışmada yürüten Dataiku webapp'i. Bu belge platformun güncel hâlini anlatır.

## Dosyalar ve Dataiku'daki yerleri

| Dosya | Dataiku'da |
|---|---|
| `fe_agent/*.py` | Library Editor: `python/fe_agent/` |
| `webapp/index.html` | Webapp HTML sekmesi (yalnız gövde işaretlemesi; `<html>`, `<head>`, `<body>` yok) |
| `webapp/style.css` | Webapp CSS sekmesi |
| `webapp/app.js` | Webapp JS sekmesi |
| `webapp/backend.py` | Webapp Python sekmesi |

- `fe_agent/` ya da `backend.py` değişince webapp backend'i yeniden başlatılır.
- Yalnız `index.html`, `style.css` ya da `app.js` değişince sayfayı yenilemek yeter.

## Gerekli Dataiku nesneleri

**`LLM_WEBAPP_GORSEL` (managed folder):** arayüz görselleri.

| Anahtar | Dosya | Kullanıldığı yer |
|---|---|---|
| `kurum_logo` | `kurum_logo.png` | Sol barın tepesindeki logo |
| `anasayfa` | `anasayfa.png` | Sol bar: ANA SAYFA |
| `model_platformu` | `model_platformu.png` | Sol bar: MODEL PLATFORMU başlığının ikonu |
| `model_akisi` | `model_akisi.png` | Sol bar: Model Akışı |
| `gosterge_paneli` | `gosterge_paneli.png` | Sol bar: Model Karnesi ve Gösterge Paneli |
| `degiskenler` | `degiskenler.png` | Sol bar: Model Değişkenleri |
| `ozet` | `ozet.png` | Sol bar: Model Özeti |
| `model_sohbeti` | `model_sohbeti.png` | Yuvarlak asistan düğmesi; Ana Sayfa: «Asistanla Sohbet» ve «Model Üzerine Sohbet» kartları |
| `katiple_sohbet` | `katiple_sohbet.png` | Artık kullanılmıyor (asistan `model_sohbeti` çizimini kullanır) |
| `gorunum` | `gorunum.png` | Sol bar: Görünüm düğmesi |
| `arsiv` | `arsiv.png` | Sol bar: Arşiv |
| `yeni_calisma` | `yeni_calisma.png` | Sol bar: Yeni Çalışma |
| `robot_alt` | `robot_alt.png` | Sol bar: Görünüm'ün üstünde robot, kitaplar ve kupa |
| `anasayfa_aciklama` | `anasayfa_aciklama.png` | Ana Sayfa: üst bölümün görseli (saydam zeminli, geniş; yazının altında tam en) |
| `robot` | `robot_head.png` | Robot, HER YERDE AYNI: sohbetteki avatar (ilk mesaj, normal konuşma, arkada iş sürerken) ve soldaki sürüklenen Platform Rehberi düğmesi. Eski anahtarlar (`karsilama`, `bot`, `dusunme`, `rehber`) da aynı dosyayı verir |
| `user` | `robot_llm_person.png` | Kullanıcı balonu |

Görsel bulunamazsa yerinde boşluk kalır, sayfa bozulmaz. Sol bar
ikonlarının yeri görsel gelene kadar boş durur (HTML'deki çizgi ikon
görünmez, yalnız görselle aynı boyda yer tutar); görsel gelince aynı yere
oturur, yazılar kaymaz; bulunamazsa yer boş kalır, sembol görünmez.

**`AMP_KAYITLAR` (managed folder):** platformun bütün kayıtları (çalışmalar, sözlükler, tablo açıklamaları,
panolar). Elle açılmaz: projede yoksa platform ilk açılışta kendisi açar ve içini kurar. Önceki klasör `PROJE_HAFIZASI` olduğu gibi kalır:
ilk açılışta işe yarayan kayıtları yeni klasöre kopyalanır, kendisine dokunulmaz (bkz. «Kayıt klasörü: AMP_KAYITLAR»).

**Spark işleri:** tam veriye dokunan işler PySpark recipe'leriyle kümede çalışır.
Gereken Flow nesnelerini webapp kendisi kurar; Flow'a elle bir şey eklenmez.

| İş | Recipe | Çıktılar |
|---|---|---|
| Profil | `compute_AMP_PROFIL` | `AMP_PROFIL` (klasör) |
| Baz veri (seçim kopyası ya da alt alta ekleme) | `compute_<EK>_BAZ_VERI` | `<EK>_BAZ_VERI`, `<EK>_BAZ_VERI_SONUC` (klasör) |
| UPDT veri (01.3 ve 01.4) | `compute_<EK>_UPDT_VERI` | `<EK>_UPDT_VERI`, `<EK>_UPDT_VERI_SONUC` (klasör) |

`<EK>` çalışmanın kısa adıdır (ör. `V8`). Eski çalışmaların recipe'leri
(`compute_AMP_VERISETI_V3` gibi) eski adlarıyla çalışmaya devam eder.

**LLM:** Dataiku LLM Connections üzerinden. Varsayılan model `fe_agent/llm.py`
içindeki `VARSAYILAN_MODEL`.

**Model adı kullanıcıya gösterilmez:** arayüzde hiçbir yerde (kart notu,
hata, ipucu) dil modelinin adı ya da bağlantı kimliği geçmez.
`llm.MODEL_ADLARI` yalnız sıra etiketi ("1. dil modeli"); hata ve "cevap
vermedi / ulaşılamadı" notları model saymaz, yalnız nedenleri yazar
(`_orkestra_hatasi`, `Orkestra.notu`); hata metinlerindeki kimlikler
`llm.model_adi_gizle` ile "dil modeli" olur. Ayrıca backend'in her JSON ve
metin cevabı bu süzgeçten geçer (`backend._model_adlarini_gizle`,
`after_request`); desen dar: `openai:` kimlikleri, `MODELLER`'deki
bağlantı ve model adları ve eski ekran adları (kolon adları bozulmaz).
Ön yüzde "Öneren: …" ipuçları kaldırıldı.

## Proje değişkenleri (isteğe bağlı)

| Değişken | Varsayılan | Anlamı |
|---|---|---|
| `WEBAPP_DATASET_KAPSAMI` | `erisim` | `erisim`: kullanıcının okuma yetkisi olan bütün projelerin veri setleri listelenir. `proje`: yalnız bu proje (+ ek projeler). |
| `WEBAPP_EK_PROJELER` | boş | `proje` kapsamında listeye eklenecek proje anahtarları (virgülle). |
| `WEBAPP_BELIRSIZ_YETKI` | `goster` | Yetkisi okunamayan projeler: `goster` listelemeyi dener, `gizle` atlar. |
| `amp_pandas_sinir_gb` | `0.25` | Bu boyuta (GB) kadar veri pandas ile, üstü Spark ile işlenir. |
| `amp_is_sure` | `10800` | Bir Spark işinin en fazla beklenme süresi (saniye). |

## Veri kuralı

- Kullanıcının seçtiği veri setine ve sözlüğe yazılmaz.
- Bir çalışma Flow'da yalnız dört veri seti yazar, hepsi çalışmaya özel
  (`<EK>` çalışmanın kısa adı, ör. `V8`; `amp.baz_veri_adi` vb.):

  | Veri seti | Ne zaman | İçerik |
  |---|---|---|
  | `<EK>_BAZ_VERI` | Veri seçilince, bir kez | Seçilen tablonun birebir kopyası; Mod B/D'de birleştirme sonucu doğrudan buraya yazılır. Bir daha değişmez. |
  | `<EK>_BAZ_SOZLUK` | Sözlük seçilince, bir kez | Seçilen sözlüğün (birden çoksa birleştirilmiş, Mod B'de kaynak sözlüklerden kurulan, Mod C/D'de üretilen) birebir kopyası. Bir daha değişmez. |
  | `<EK>_UPDT_VERI` | 01.3'ten itibaren | Verinin en son hali: 01.3'te tip dönüşümleri, çıkarılan kolonlar ve yeni adlar; 01.4'te `_SPLIT`. |
  | `<EK>_UPDT_SOZLUK` | Her adım sonunda | Sözlüğün en son hali (çalışma kopyası, 01.3'ten sonra AMP_SOZLUK tablosu). İçerik değişmediyse yazılmaz (`amp.updt_sozluk_yayinla`, `akis_sohbet._tamamlandi_yaz`). |

- Kaldırılanlar: `AMP_VERISETI_HAM` (yerine BAZ veri), ortak
  `MODELLEME_BAZ` ve çalışma kopyası `MODELLEME_BAZ.parquet` (yerine BAZ
  veri), `MODELLEME_SOZLUK` ve `KAYNAK_SOZLUK` (yerine BAZ sözlük),
  `KOLON_AD_ESLEME` (eski ad UPDT sözlüğün `ESKI_AD` kolonunda). Pandas
  yolunda AMP_VERISETI artık klasör dosyası değil, UPDT veri veri setidir.
  `BIRLESIK_SOZLUK.parquet`, sözlük çalışma kopyası ve AMP_SOZLUK
  çalışma klasöründe iç kayıt olarak kalır (Flow'da veri seti değil).
- Spark yolunda bir veri seti aynı recipe'in hem girdisi hem çıktısı
  olamaz: 01.4'te UPDT veri, BAZ veriden 01.3 isteği (kayıtta `istek`)
  ve bölme ile yeniden kurulur. Pandas yolunda UPDT okunur, `_SPLIT`
  eklenip aynı veri setine yazılır.
- Çalışma kopyalanınca UPDT veri (pandas boyutunda) ve UPDT sözlük yeni
  çalışmanın adlarına kopyalanır (`backend._updt_kopyala`); BAZ veri ve
  BAZ sözlük paylaşılır (hiç değişmezler). Spark boyutundaki UPDT veri
  kopyalanmaz; kopya 01.3'ü yeniden onaylayınca kendi UPDT'sini yazar.
- 01.3 öncesine dönülünce UPDT veri silinmez; 01.3 yeniden onaylanınca
  BAZ veriden yeniden yazılır.
- Eski çalışmalar (`AMP_VERISETI`, `AMP_VERISETI_HAM`, `MODELLEME_BAZ`)
  eski adlarıyla okunmaya devam eder; yeni adlar yalnız yeni yazımlarda.
- **UPDT veri aşamaları (02.x ve 03.x, `akis_faz02.UPDT_ASAMALARI`):**
  `durum["updt_asama"]` UPDT verinin hangi adımın sonundaki hali
  olduğunu söyler: `01.3` (teyit), `01` (+ `_SPLIT`), `02.1` (+
  düzeltmeler doğrudan kolona, çözüm kolonları), `02.2` (+ kural
  tabanlı üretim), `02.3` (+ yapay zekâ keşfi), `03.3` (analitik baz
  set: düşenler çıkar, SFA kararları, medyan doldurma).
  - Her adım önceki aşamanın tablosunu `asama_df(durum, asama)` ile
    ister: UPDT zaten o aşamadaysa (ya da aradaki adımlar bir şey
    katmadıysa) UPDT okunur; geri dönülmüş ve UPDT ileride kalmışsa
    tablo BAZ veriden kararlar yeniden uygulanarak kurulur (01: teyit
    isteği + `bolme_tarif`; 02.1: `cozum_kolonlari_ekle`; 02.2 ve 02.3:
    `kod_bloklari`'ndaki satırlar, `uretim_kodu.py` ile aynı). Kısa ömürlü
    bellek önbelleği (`_ASAMA_ONBELLEK`, 10 dk, imza: aşama ve kararlar).
  - Yazan adımlar `updt_yaz`: 02.1 `veri_profili_uygula`, 02.2
    `kural_uygula`, 02.3 `kesif_uygula`, 03.3 `baz_uygula` (baz set UPDT
    veridir, `durum["baz"]["dataset"]` = UPDT adı; 04/05 oradan okur).
    Üretim yapmayan adım `updt_ilerlet` ile aşamayı ilerletir.
  - 01.4 bölme yeni düzende hem pandas hem Spark yolunda BAZ veriden
    teyit isteğiyle kurulur (UPDT sonraki adımlarla ilerlemiş olabilir);
    tarif kayıtta `bolme_tarif`.
  - `_ENRICHED` ve `<VERI_SETI>_BAZ` yeni düzende yazılmaz. Profil, SFA ve
    PSI tabloları Flow'a veri seti olarak yazılmaz, çalışma klasörüne iç
    kayıt olarak gider (`/<calisma>/profil.parquet`, `sfa.parquet`,
    `psi.parquet`; `ara_tablo_kaydet`).
  - 02.3 planında dil modeline giden kolonlar UPDT'deki üretilmiş
    kolonlar hariç (eskisi gibi modelleme tablosunun kendi kolonları).
  - Eski çalışmalar (`updt_modu` False) `_ENRICHED` / `_BAZ` yoluyla
    çalışır.
- **Model Değişkenleri > Veri ve Sözlük:** iki başlıkta yan yana iki sekme (`vk-sekme`):
  "Güncel · <EK>_UPDT_VERI" (varsayılan) ve "Baz · <EK>_BAZ_VERI";
  sözlükte "Güncel · <EK>_UPDT_SOZLUK" (düzenlenebilir değişken listesi)
  ve "Baz · <EK>_BAZ_SOZLUK" (salt okunur, bütün satırlar, arama;
  `/sozluk_baz`). Veri seçimi `/veri_onizleme?kaynak=baz|updt`
  (`_onizleme_hesapla`, `_onizleme_secenekleri`); Excel indirme seçili
  tabloyu indirir. Sekmeler yeni düzende her zaman çıkar (sözlükte baz
  sözlük yazıldıysa). 01.3 öncesinde Güncel sekmesi UPDT veri adını taşır
  ve tablonun üstünde not yazar: UPDT veri 01.3 onayında yazılır, şimdi
  görünen baz verinin tip dönüşümleri ve çıkarılan kolonlarla hali
  (`updt_not`). Eski çalışmada başlık AMP_VERISETI / AMP_SOZLUK, sekme
  yok. Ön yüz durumu `VK` (`app.js`).
- Analiz paneli (`#analiz-icerik`) genişlik sınırı yok, ekranın tamamını
  kullanır. Sözlük listesinde TİP sütunu 104 px ve bölünmez (`ft-tip`).
- Henüz taşınmayanlar (Parça 3): 04/05 tabloları (`_SECIM`, `_KATALOG`),
  04/05'in `_ENRICHED` yedek okuması, `MODELLEME_LINEAGE`,
  `uretim_kodu.py`'nin kaynak ve hedefi.
- Profil ve sayımlar tam veri üzerinden yapılır.
- Profil sayısal kolonda min, maks, kantiller (0, 0,25, 0,5, 0,75, 1) ve
  ortalamayı (`ortalama`: sonlu değerlerin toplamı / sonlu değer adedi)
  tutar. Spark motoru ortalamayı tekil değer tablosundan adetle ağırlıklı
  toplamla, pandas motoru doğrudan hesaplar (aynı formül).
- Tarih kolonunda min, maks ve medyan (`medyan`; pandas median ile aynı:
  çift adette iki ortadaki tarihin tam ortası, tarih tipinde hesaplanır,
  `profil_kural.tarih_medyani`). Spark motoru ortadaki satırları tekil
  değer tablosundan birikimli adetle bulur.

## Ekran

**01.3 Değişken Listesi ve Tip Kontrolü kartı 01.2.4 sonuçlarıyla.**
Değişken hücresinde 01.2.4.4'te onaylanan yeni ad, altında soluk "Eski
ad: …" (`teyit_satirlari` `yeni_ad`, `akis_panel._uygulanacak_adlar`;
kayıttan sonra kolon zaten yeni adla gelir, eski ad `eski_ad`'da).
Arama iki adla da bulur, sıralama yeni adla. Kararlar (tanım, süreç
dışı, tip dönüşümü) kolonun kayıttaki adıyla gider; liste kaydedilince
AMP_VERISETI ve AMP_SOZLUK yeni adlarla ve 01.2.4.3'te onaylanan
tanımlarla yazılır, sonraki bütün adımlar bu ikisini okur. Sözlük
Tanımı kutusu metnin tamamını gösterir (`dg-teyit-tanim`, yükseklik
metne göre, `boylaPlanla`; Enter yeni satır açmaz). Satır rengi yalnız boş tanımda
(sarı, "Tanım Boş"); öneriyle eklenen tanımlar önceki adımlarda (01.2.3,
01.2.4.3) onaylandığı için 01.3'te ayrıca işaretlenmez (eski "Dil
Modeli Önerisi" mavisi bekleyen iş gibi okunuyordu). Tanımlar 01.2.4.3
onayında sözlüğün çalışma kopyasına yazılan son hâllerdir. Kayıt mesajı
tabloya yazılmayan kolonları nedenine göre ve adlarıyla yazar
(`_dusen_metni`, `amp_cikti.veri.dusen_adlar`): "01.2.3.1'de
çıkardığınız 2 kolon (PERIOD, RN)" ve "süreç dışı N kolon (…)". 01.2.3.1'de
çıkarılan kolon listede olmadığı için tek değerli notunda da anılmaz.

**Veri ve Sözlük sekmesi: 01.2.4 sonuçları hemen görünür.** AMP_VERISETI
ve AMP_SOZLUK dosyaları eskisi gibi 01.3 Değişken Listesi ve Tip
Kontrolü onayında bir kez, her şey uygulanmış olarak yazılır. Sağ paneldeki
Değişken Listesi ise her 01.2.4 onayından hemen sonra güncel hâli
gösterir (`akis_panel.feature_tablo`, `adim_0124_ozeti`):
- **Tanım:** 01.2.4.3 onayında düzeltilen açıklama sözlüğün çalışma
  kopyasına yazıldığı için tabloda güncel.
- **Ad:** 01.2.4.4'te adı değişen kolonda DEĞİŞKEN hücresinde yeni ad,
  altında soluk "Eski ad: …" (`yeni_ad`; `amp.yeniden_ad_esleme` ile, rol ve
  süreç dışı kolonlar hariç). Arama iki adda da çalışır; satırın anahtarı
  (tanım düzeltme, süreç dışı) eski ad kalır.
- **Ad yazıldıktan sonra (UPDT veri yeni adla):** kolon yeni adla gelir;
  eski ad `durum["_amp_yeniden_ad"]` (ve kolon özetinin `eski_ad`'ı) ile
  satıra `eski_ad` olarak girer, DEĞİŞKEN hücresinde yeni adın altında
  soluk "Eski ad: …". Kolon kartı eski adla da aranır.
- **Eski açıklama:** `eski_tanim` = sözlüğün seçim anındaki açıklaması
  (çalışma kopyasının ILK_ACIKLAMA'sı, `_ilk_tanimlar`; eski adla, yoksa
  adla), o da yoksa kolon kartının düzenleme öncesi açıklaması; yalnız
  güncel tanımdan farklıysa. SÖZLÜK TANIMI hücresinde güncel tanımın
  altında soluk "Eski açıklama: …", detayda "Eski Açıklama". Arama eski
  ad ve eski açıklamada da çalışır.
- **Satır detayı:** adı değiştiyse eski adı; kolon kartı (01.2.4.3
  onayından, `_onayli_kolon_kartlari`): güncel tanımdan farklıysa
  orijinal açıklama, kart alanları ("Kart: Konu" gibi), ek bilgi, notunuz.
- **Tablonun altında "Sözlük ve Kolon Adı Kontrolü sonuçları"**
  (`ozet0124Ciz`; açılır bölümler, açık / kapalı durumu yeniden çizimde
  kalır; yalnız onaylanan bölüm görünür):
  - Dönem Bilgisi ve Ad Parçaları başlıklarında i: bölümün ne olduğu,
    örnekle (i'ye basmak bölümü açıp kapatmaz).
  - Dönem Bilgisi: Kalıp, Anlam, Zaman Türü, Özel Durumlar (değerin
    kendi anlamı, gruptan ayrılan değerler, "Adda RATIO geçerse: …").
  - Ad Parçaları: Parça, Anlam, Tür, Kolon (adında geçen kolon sayısı);
    15'ten çok parçada arama kutusu.
  - Kolon Adları: kaç kolonun adı değişti, Ad Standardı sırası, dönem
    yazılışları, ada eklenen bilgiler (`durum["kolon_ad_eklenen"]`,
    01.2.4.4 onayında yazılır).
  - Kolon Kartları: kaç kolonun kartı olduğu ve satır detayında
    göründüğü.
- **Excel İndir (Değişken Listesi):** iki biçimde de (sağ panel: Değişken,
  Yeni Ad, Tip, Sözlük Tanımı; sohbetteki karar listesi: ayrıca Süreç
  Dışı) "Yeni Ad" kolonu var: AMP_VERISETI'ndeki adı (01.2.4.4'te
  değiştiyse yeni ad, değişmediyse aynı ad; rol ve süreç dışı kolonlar
  kendi adında). "Değişken" ilk (eski) ad kalır; "Filtrelenmiş" sayfası
  ekrandaki satırlarla eski adla eşleşir (`_excel_satirlari`).

**Tablolarda hiza:** her tabloda (Değişken Listesi ızgarası dahil)
başlık ve hücre içeriği ortalı; çip dizileri ve hücredeki düğmeler de
ortada. Tablo hücresindeki yazı alanları (kutu, açılır liste) da
yazısını ortadan yazar. Hiçbir öğe hücresinden taşmaz: kutu ve liste en
çok hücre genişliğinde, seçenek düğmeleri (ör. 01.2.4.1 Değerleri
Düzenle'deki Kalıba Uyar / Kendi Anlamı / Dönem Değil) hücreye sığmazsa
düğme yazısı iki satıra iner. Değer panelinde Durum kolonu 360px, panel
başlığı numaralı kalıpla yazılır ("[sayı 1]D_[sayı 2]D değerleri").
Anahtar ve değeri iki uca dağıtan satırlar (SFA ölçüt satırı, Değişken
Listesi detay satırı) dokunulmaz. Kural `style.css` sonunda tek yerde.

**01.4 Veri Bölme Stratejisi çubuğu** (`bolmeCubukParca`, `.bolme-cubuk`):
setler yüzdeleriyle orantılı renkli parçalar (Train, Test, Validasyon;
zamansal bölmede dönemler ve gap). Parça yazısından dar olmaz; dar
ekranda alt satıra sarılır. Tek satırlı parça en az 34px, hedef oranı
da yazan iki satırlı parça en az 48px (iç boşluk 6px 14px, satır arası
1,35); yükseklik içeriğe göre uzar, sarılan sıralar arasında 3px boşluk.

**Yazı tipi:** tek aile, **Outfit** (geometrik, yuvarlak, sade). Bütün
arayüzde: başlıklar, sol bar, metin, tablolar, düğmeler. Başlıklar ve
vurgu 600 (sol bar satırları ve seçili satır da), metin 400;
kalın halleri gerçek (yapay kalınlaştırma yok). Rakamlar tablolarda eşit
genişlikte. Değişken font, `style.css` içinde tek dosya olarak gömülü
(yalnız Latin ve Türkçe harfler, noktalama ve oklar; yaklaşık 33 KB);
dış font sunucusuna bağlanmaz. SIL Open Font License. Aile adı "AMP
Outfit"; `--font` ve `--font-baslik` ikisi de onu gösterir. Yüklenemezse
sistemin serifsiz fontu (Segoe UI, Arial) kullanılır.
- **Görünür boy:** CSS'teki px boyları (`--fs-*` ve tek tek verilenler)
  değişmez. Outfit aynı px'te önceki fontlardan küçük çizildiği için font
  yüzünde tek bir `size-adjust` (%108) vardır: her yazı, her ağırlık ve
  her yer aynı oranla büyür, boylar arasındaki ilişkiyi yalnız px
  değerleri belirler. `font-size-adjust` kullanılmaz (`--x-yukseklik:
  none`).
- **Yazı ölçeği (ekranda görünen boy, her yerde aynı):** ÜÇ BOY, İKİ
  KALINLIK. Tasarım boyları 14 / 12,5 / 16 px; `--ekran-kat` (.9) ile
  ekranda 12,6 / 11,25 / 14,4 px. Metin, ad, başlık, düğme, tablo, sol
  bar satırları, üst şerit ve İş Akışı fazları büyük boyda; küçük yazılar
  (adım sayacı, rozetler, İş Akışı alt açıklamaları ve adımları,
  "Çalışma Alanları" ayracı) küçük boyda; yalnız sohbetteki kart başlığı
  (01.1 ...) en büyük boyda. Ad ve başlıklar boyla değil kalınlıkla
  ayrılır: 600 (sol bar satırlarıyla aynı), metin 400; 700 ve 800
  kullanılmaz. Boylar `calc(14px * var(--ekran-kat) / var(--olcek))`
  biçiminde; sol barda `--sol-ekran`'a bölünür (app.js: solBarOlcekle),
  böylece her pencere boyunda ekranda aynı px. Düğme ve giriş kutusu
  yükseklikleri ekranda 24,3 / 20,7 px. Ana Sayfa'nın tanıtım yazıları
  kendi boylarında (sayfa ölçeğiyle). Grafiklerin eksen yazıları ekranda
  her genişlikte 10,8 px (app.js: EKSEN_YAZI_PX). Bütün boyutu tek
  yerden değiştirmek için `--ekran-kat` (1 = eski %100 görünüm) ile
  `--olcek` ve `--sol-olcek` birlikte değiştirilir.
- **Sol bar seçili satır:** yazısı öbür satırlarla aynı (600);
  seçili olduğunu gri zemin ve soldaki çizgi gösterir.

**Sol bar**
- Tepede ortada logo (`kurum_logo.png`; barın
  eninin %63'ü); üstünde ve altındaki çizgiye kadar 20'şer px boşluk.
  Yüklenemezse gizlenir. Altında ince siyah çizgi.
- **Ana Sayfa** (kendi sayfasını açar; içeriği aşağıda).
- Ortasında **Çalışma Alanları** yazan çizgi; altında Model Platformu
  kümesi ve kilitli alanlar, en altta ince siyah çizgi.
- Sayfa adları normal yazımla (büyük harf değil), alttaki Görünüm, Arşiv
  ve Yeni Çalışma ile aynı yazı: 15 px, yarı kalın; seçili satır da aynı (gri zemin ve soldaki çizgiyle belli olur).
- **Model Platformu** (başta kapalı; başlığa basınca içindekiler açılır
  ve Model Akışı seçilir, o an kümenin sayfalarından biri zaten açıksa o
  kalır; yeniden basınca küme kapanır, açık sayfa değişmez). Açılır
  kümeler açık sayfayı izler: kümenin dışındaki bir sayfaya geçilince
  (Ana Sayfa ya da başka bir alan) küme kendiliğinden kapanır; başka bir
  yoldan içindeki bir sayfaya geçilince (Yeni Çalışma, Arşiv'den çalışma
  açma) açılır. Bu yalnız sayfa değişince olur; aynı sayfadayken
  başlıktan kapatılan küme yeniden açılmaz. Kilitli satıra basmak bir
  şey değiştirmez:
  - Model Akışı
  - Model Karnesi
  - Model Değişkenleri (Veri ve Sözlük, Dağılım ve SFA, Değişken Kontrolleri)
  - Model Özeti
- Sayfa satırları kartsız, düz liste; satırlarda ok yok (ok yalnız
  Arşiv'de; Model Platformu kümesi hep açıktır, başlığında ok yoktur). Model Platformu'nun
  alt sayfaları içeride, ağaç çizgisiyle bağlı: başlığın altından inen
  dikey siyah çizgi son alt sayfanın ortasında biter, her alt sayfaya
  çizgi üstündeki küçük boş düğümden kısa yatay kol uzanır; seçili alt
  sayfanın düğümü dolu. Seçili satır köşesiz: hafif zemin (üst düzey
  satırlarda solunda düz siyah çizgi). Kırmızı ya da pembe vurgu yok.
- **Yeni güncelleme nabzı:** görülmemiş güncellemesi olan bölüm varsa
  Model Değişkenleri satırının zemini sayı yerine 2,4 saniyede bir
  yavaşça kırmızılaşıp açılır (`.guncel-nabiz`; Beyaz, Sepya ve Koyu'da
  kendi kırmızısı; hareket azaltma tercihinde sabit hafif kırmızı). Model
  Platformu kapalıyken başlığı nabız atar. Bütün yeni bölümler görülünce
  kalkar. Bölümler: Veri Seti, Sözlük (Veri ve Sözlük), Dağılım, Tek
  Değişken Analizi (Dağılım ve SFA), Eksik Değer (Değişken Kontrolleri).
  Bir bölümün içeriği her sunucu yanıtında bir imzaya indirgenir; imza
  kullanıcının o bölümü en son gördüğü hâlden farklıysa bölüm yenidir
  (ör. veri seti ve sözlük seçilince Veri Seti, Sözlük ve Dağılım).
  Bölümün başlığı ekranda 0,1 saniye görününce görülmüş sayılır. Model
  Değişkenleri içindeki görünüm düğmelerinde (Veri ve Sözlük, Dağılım ve
  SFA, Değişken Kontrolleri) o görünümün görülmemiş bölüm sayısı kırmızı
  yuvarlak içinde durur. Görülenler çalışma başına bu tarayıcıda
  saklanır; çalışma bu tarayıcıda ilk kez açıldığında o anki içerik
  görülmüş sayılır, yalnız sonraki değişiklikler girer.
- Asistanla Sohbet ve Gösterge Paneli (kapalı, hazırlanıyor): kutusuz,
  soluk yazı ve kilit.
- Altta robot, kitaplar ve kupa (`robot_alt`), altında:
- **Görünüm:** üç renk modu. Anahtar üç bölmeli segmentli düğme: güneş
  (Beyaz), kitap (Sepya), yarısı dolu daire (Koyu); ince çerçeve ve
  bölme çizgileri; simgeye basınca o mod seçilir; seçili bölme mürekkeple
  dolu, simgesi ters baskı. Düğmenin başka bir yerine basınca sıradaki
  moda geçilir. Seçim tarayıcıda hatırlanır; eskiden "Gri" seçili olan
  tarayıcıda Koyu açılır.
  - **Beyaz** (varsayılan): sayfa zemini, sol bar ve yan paneller saf
    beyaz, kartlar ince kenarla ayrılır.
  - **Sepya:** sıcak kâğıt tonu (sayfa #F1E9D6, paneller #F6F0E2, kartlar
    #FBF7EE). Yazı, çizgiler ve uygulamayı çevreleyen çerçeve aynı sıcak
    kahve-siyah (#2B2118). Kırmızı kiremit tonunda (#B3261E); kilitli
    satırlar sıcak gri (#7A6B57).
  - **Koyu:** gerçek koyu tema; saf siyah ve saf beyaz yok. Katmanlar
    gölgeyle değil açıklıkla ayrılır: sayfa #121418, paneller #171A1F,
    kartlar #1C2027. Yazı #E6E8EB (kartta 13,3:1); yazı ve çizgi
    kırmızısı #FF5A5F (5,4:1); düğme dolgusu marka kırmızısı (#D51115,
    beyaz yazı). Pembe şerit, seçili satır, yeşil ve sarı rozet zeminleri
    rengin şeffaf tonu. Beyaz modda siyah olan bütün çizgiler (bölmeleri
    ayıran ve uygulamayı çevreleyen kalın ayraç, sol bar ayraçları, Ana
    Sayfa kart kenarları, Görünüm anahtarı) koyu modda beyaz (#E6E8EB);
    mürekkep yazıları da aynı renkte. Grafik mavisi #6EA8FE. Kaydırma çubukları ve form kutuları
    da koyu.
  - **Görsel konturu (her modda):** görseller saydam zeminli; renklerine
    hiç dokunulmaz (ters çevirme, plaka yok). Her görselin dış hattına
    her yönde EŞİT kalınlıkta kontur çizilir (index.html'deki SVG
    filtreleri: görselin saydamlık maskesi bulanıklaştırılıp eşiklenir,
    dış hat yuvarlak genişler; köşe ve çaprazlarda kalınlaşmaz). Kalınlık
    ekranda her görselde 1,2 px (app.js: KONTUR_PX; konturGuncelle
    bulanıklığı sayfa, sol bar ve sol bar satırlarının ölçeğine böler).
    Renk: Beyaz'da siyah (#1A1A1A), Sepya'da sepyanın siyahı
    (#2B2118), Koyu'da çizimlerin kâğıt rengi (#EDE6D8; siyah çizgi ve
    dolgular koyu zeminde kaybolmasın). Kapsadığı görseller: sol bar
    çizimleri, alttaki robot, Ana Sayfa'nın üst görseli ve kart
    çizimleri, sohbet avatarları. Logo yalnız Koyu'da konturlu: Beyaz ve
    Sepya'da siyah kontur altındaki küçük siyah yazının harflerini
    doldurup okunmaz yapıyor. Kilitli satırların çizimleri gri ve soluk.
- **Arşiv:** kayıtlı çalışmalar; birine basınca kaldığı yerden açılır.
  Her satırın sağında çöp kutusu (onaylı, kalıcı silme). Altta "Diğer
  Klasörler": AMP_KAYITLAR'da olup listede olmayan kendi v-klasörleriniz
  (çalışma dosyası silinmiş, başlanmamış çalışma ya da silinmiş bir
  çalışmadan kalmış boş klasör), her biri silinebilir. Dataiku boş
  klasörün kendisini silmezse listede bunu söyleyen not çıkar; klasör
  Dataiku'nun klasör ekranından silinebilir, yeni çalışmalara engel olmaz.
  Silinen çalışmanın klasörüne yazma kapanır: silme anında süren arka plan
  işleri (açıklama düzenleme, kısaltma okuma, dönem, SFA kararları, öneri
  önbelleği) bitince klasöre yazamaz, klasör geri gelmez. Webapp dışında
  çalışan Spark işleri yazarsa klasör silmeden 20 sn, 1, 5 ve 15 dk sonra
  yeniden kontrol edilir ve yeniden silinir. Silinen numara backend yeniden
  başlatılana kadar yeni çalışmaya verilmez (geç yazma yeni çalışmaya
  düşmesin). Silmenin bittiği, klasörün ayrıntısı ve AMP_KAYITLAR'ın
  dosya listesi birlikte kontrol edilerek söylenir; biri bayat dönerse
  kalan dosyalar yine silinir.
- **Çalışma özeti:** her çalışmanın klasöründe `ozet.json` (Arşiv listesi
  için). Bu yolda dosya yerine klasör oluşmuşsa özet yazılırken o klasör
  kaldırılır ve özet yeniden yazılır.
- **Yeni Çalışma:** yeni çalışma açar; açık çalışma silinmez, Arşiv'de kalır.

Uygulama ekranın tamamını kullanır ve tarayıcıda %71,28 yakınlaştırmadaki
gibi görünür: .88 x .9 x .9; son .9 (`--ekran-kat`) bütün uygulamanın
tarayıcıda %90'daki görünümüdür, yazı ve kontrol boyları da bu katla
çarpılır. style.css'te `--olcek: .7128`, sol bar `--sol-olcek: .72`
(1 = %100); tarayıcının kendi yakınlaştırması %100'de kalır. Sol bar
kaydırmasızdır (tasarım eni 340 px, yazılar 15 px). Boyu iki adımda
bulunur: önce eski sığdırma oranı (sayfa %88'deyken Model Platformu
açık barın yüksekliğine sığan oran, 0,6 ile 1,2 kat arası), sonra bar
ekranda bunun %80'i boyda gösterilir (`--sol-olcek: .8`). Eni de aynı
orana gelir. Barın eni ve boyu bu ölçekle kalır; içindeki sayfa
satırları ve alttaki Görünüm, Arşiv, Yeni Çalışma düğmeleri (yazı, çizim
ve satır boyu birlikte) ayrıca `--sol-icerik: 1.2` katı büyür. Logo ve
robot barın enine bağlı olduğu için büyümez. Büyümüş içerik barın boyuna
ya da bir satırın yazısı satıra sığmazsa kat sığana kadar düşer (en az
1); 1440x900'de 1,18 kat (sol bar yazısı ekranda yaklaşık 15 px). Ölçek CSS
zoom ile verilir (transform değil): yazı ve görseller yeni boyunda
baştan çizilir, bulanıklaşmaz.
Bölmeleri ayıran ve uygulamayı en dışta çevreleyen kalın çizgi her modda
mürekkep siyahı.

**Ana Sayfa** (uygulama bununla açılır; alanın tamamını kaplar, kendi
içinde kayar; zemin kartlarla aynı renk, Beyaz modda beyaz). Yalnız
tanıtır; sayfalar sol bardan açılır.
- Üst bölüm: üstte `anasayfa_aciklama` görseli ortada; boyu kendi
  oranındaki boyun %95'i (dikeyde hafif basık; kırpma yok, yalnız
  saydam kenarları kırpılır).
- İlk ekran sayfaya tam sığar: üst bölüm ve Çalışma Alanları kartları
  sayfa yüksekliğini doldurur, kaydırma çubuğu açılmaz, altta boşluk
  kalmaz (F11 ile ya da Dataiku içinde). app.js (anaSayfaSigdir) görselin
  enini bloğun iç eninin %30'u ile %100'ü arasında buna göre ayarlar;
  görsel tam ende de yer artarsa başlık en çok 1,15 kat büyür, kalan
  boşluk üst bölüme eklenir (içerik ortada). Kart açıklaması açılınca
  sayfa aşağı kayar. Dar ekranda (1100 px altı) yapılmaz. Altında ortada iki satır başlık:
  "Veriyle Yapacağınız Her Şey," siyah, "Yapay Zekâ Desteğiyle Tek
  Platformda." kırmızı (kalın, harf aralığı .01em). Görsel
  yüklenemezse yalnız başlık kalır. Başlık boyu ve boşluklar blok
  enine bağlı: yakınlaştırınca blok tek parça büyür, hiçbir ekranda
  yana taşmaz. Tanıtım yazısı burada yok; Çalışma Alanları kartlarına
  dağıtılmıştır.
- Çalışma Alanları (başlık ortada, iki yanında 2 px siyah çizgi; üç ayrı iş,
  her kartta kendi tanıtımı): Model Platformu (model kurma, izleme ve
  üzerine konuşma), Asistanla Sohbet (yüklenen veriyle ya da genel sohbet)
  ve Gösterge Paneli (modellerden bağımsız veri analizi ve durum izleme);
  son ikisi hazırlanıyor. Kartta solda büyük görsel (sol barın çizimi,
  kartın içinin %34'ü), sağında üstte başlık, altında açıklama (16,5 px). Üst
  bölümün, kartların, faz ve sayfa kutularının kenarı 2 px mürekkep
  siyahı. Kartlarda düğme yok: karta basınca (klavyede Enter / Boşluk)
  kart seçilir (kırmızı kalın kenar, hafif pembe zemin) ve kartların
  altında o alanın açıklaması açılır; yeniden basınca ikisi de kalkar
  (aynı anda tek kart). Açıklama açılınca sayfa, üst kenarı kartlarla
  açıklama başlığı arasındaki boşluğun ortasına gelecek şekilde kayar.
- Açıklamalar yalnız tanıtır. Her biri ortada, iki yanında çizgi olan
  başlıkla ve altında ortalı kısa girişle başlar.
  - Model Platformu Nasıl Çalışır: platformu hiç bilmeyen birine baştan
    sona anlatır. Giriş paragrafından sonra alt bölümler, her biri ortada
    çizgili alt başlıkla:
    - Genel Bakış: Ne yapar, Nasıl ilerler (öneri, onay, Geri Dön,
      Arşiv), Ne üretir (analitik baz set, aday set, final model,
      değişken kataloğu, model dokümanı).
    - Beş Faz: tek kutuda süreç şeridi (numara, simgeli daire, faz adı;
      daireler kesik çizgiyle bağlı).
    - Fazlar Adım Adım: her faz bir kutu; solda faz başlığı ve amacı,
      sağda numaralı adımlar (1.1 ile 5.4 arası), her adımda ne
      yapıldığı. Metinler `akis_kayit.py` ve `akis_metin.py`'deki adım
      tanımlarına dayanır; adım değişirse burası da güncellenir.
    - Yapay Zekâ ve Kod: yapay zekânın önerdikleri ve kodun hesapladıkları
      iki kutuda madde madde.
    - Katkılar: dört kutu, simge, başlık ve yazı ortada; sayısal iddia yok.
    - Sayfalar: Çalışma Alanları kartları düzeninde beş kutu (solda büyük
      çizim, sağda ad ve açıklama).
    - Güvenceler: açık zeminli tek kutu, dört bölme.
    Bütün kutular 2 px mürekkep kenarlı. 1300 px altında Genel Bakış,
    faz ayrıntıları ve Yapay Zekâ ve Kod tek sütun; katkılar ve
    güvenceler 2x2, sayfalar ikişerli.
  - Asistanla Sohbet ve Gösterge Paneli: başlık ve kısa giriş.
- Faz ve adım adları koddan (`akis_metin.py`, `akis_kayit.py`) alınmıştır;
  biri değişirse `index.html`'deki Ana Sayfa da güncellenir.
- Açılışta Model Akışı arka planda yüklenir; akış bir kart için analiz
  alanını kendisi açarsa kullanıcı Ana Sayfa'dan koparılmaz, Model
  Akışı'na geçince açık görünür.

**Model Akışı**
- Üstte **İş Akışı** barı:
  - solda İş Akışı düğmesi;
  - yanında bulunulan faz ve adım;
  - sağda tamamlanan / toplam adım.
- İş Akışı düğmesi beş fazı ve adımları solda bir bölmede açar. Bölme
  alanın en altına kadar uzanır ve aynı düğmeyle kapanana kadar açık kalır.
  Fazın adımları (ve grup adımlarının alt adımları) sol bardaki Model
  Platformu alt sayfaları gibi ağaç çizgisiyle bağlı: dikey siyah çizgi,
  her adıma küçük düğümden kısa yatay kol, çizgi son adımda biter.
- Listede görülmüş bir adıma basınca sohbet o adımın bloğuna kayar.
- Adımlar sohbet alanında blok blok ilerler. Her blok kendi kararını ve
  "Geri Dön" düğmesini taşır.
- **Sayfa yenilenince kartlar kararlarla gelir:** biten adımın kartı
  transkriptte son haliyle saklanır (`backend._biten_adimi_guncelle`).
  Formlar dolu haliyle (akis_sohbet._biten_ekran), Eksik Sözlük
  Tanımları satırları ve tanım kontrolü karar gövdesinden; Tanımsız
  Kolonlar, Dönem Bilgisi (değer anlamları ve gruptan ayrılanlar dahil),
  Ad Parçaları (yalnız kararlar) ve Kolon Adları kartları onay anında verilen
  kararlarla yeniden üretilir (`akis_faz01.karar_sonrasi_alan`, Geri Dön
  ile aynı kaynak). Yeni hali kayıt sınırını aşarsa kart ilk haliyle
  kalır. Henüz onaylanmamış kartta yapılan düzenlemeler yenilemede
  kaybolur. Aynı adımın kartı birden fazla kez gönderildiyse (Geri Dön,
  onayda hata, soru turu) yalnız sonuncusu kararlarla güncellenir;
  yenilemede aynı adımın aynı türden eski karar kartları çizilmez
  (app.js `eskiKararKartlariniAyikla`; metinleri yerinde kalır), yoksa
  eski kopya kararlar kaydolmamış gibi görünürdü. Dönem Bilgisi, Ad
  Parçaları ve Kolon Adları kartları ayrıca geçmişten çizilince
  sunucudaki GÜNCEL kararlardan yeniden kurulur (`/karar_alani`,
  `akis_faz01.karar_alani`; yalnız bitmiş adım; dil modeli işi
  başlatılmaz) ve eski kartın yerine geçer; transkriptteki kopya eski
  kalsa da kararlar görünür. Kurulamazsa kartın altında "Bu kart verilen
  kararlarla yeniden kurulamadı" ve nedeni yazar. Yeni kart eski kartın
  YERİNE konur (`dogrulamaKartiEkle(alan, blok, yerine)`); adımın kabı
  yeniden aranmaz. Önceden kap `adimKabiAl` ile aranıyordu; o sohbetteki
  son bloğa baktığı için yanıt geldiğinde (F5 sonrası aktif adım, ör.
  02.3) kart en alta yeni bir 01.2 bloğunda, yanıtların geliş sırasıyla
  düşüyor ve eski kart da yerinde kalıyordu.
- **Geçilmiş adımın kabı tektir (`gecilmisAdimKabi`):** `adimKabiAl` ve
  `grupKabiAl`, aktif adımdan ÖNCEKİ bir adım için sohbette o adımın
  bloğu (gruplu blokta bölümü) zaten varsa onu döndürür; sohbetin sonuna
  yeni blok açmaz. Böylece yenilemeden sonra geç gelen herhangi bir yanıt
  (kart, metin, rozet) geçilmiş adımın kendi yerine girer. Aktif ve
  sonraki adımlar eski kuralla çalışır (son blok o adımın değilse yeni
  blok). Geri Dön'de hedef adım ve sonrası önce transkriptten silindiği
  için yeni blok yine açılır. `dogrulamaKartiEkle`'ye verilen eski kart
  bu arada ekrandan kalktıysa yeni kart hiçbir yere eklenmez.
- **Adım atıfları:** bir işin hangi adımda yapılacağını ya da yapıldığını
  söyleyen her metin (sohbet mesajları, kart açıklamaları, sağ panel
  notları, "i" açıklamaları, hata mesajları, sohbet kutusunun kilit notu)
  adımı iş akışındaki numarası ve adıyla, kalın yazar: "kolon tanımları
  **01.2.3 Eksik Sözlük Tanımları** adımında oluşturulur", "Sohbet,
  **02. Değişken Mühendisliği** adımında açılır". Faz 01'in adım listesi
  başlangıca göre değiştiği için numara da değişir (A'da Kolon Rolleri
  01.2.2, B'de 01.5.1); numara iş akışı listesiyle aynı kuralla
  hesaplanır (`akis_kayit.adim_kodu`, mesajlarda `akis_atif.adim`).
  Arka uç adımı `**…**` ile işaretler, ön yüz kalın yazar; düz metin
  alanlarında (title) işaret düşer.
- **01.2.1 Baz Sözlük (birden fazla):** bir tablonun kolon açıklamaları
  farklı sözlüklerde olabileceği için Baz Sözlük çoklu seçimlidir.
  Seçilenler kutunun içinde etiket olarak durur, × ile çıkar; kutuya
  basınca sözlük listesi açılır, seçilen eklenir (seçilmiş olanlar listede
  görünmez). Boş kutuda Backspace son etiketi siler. Hiç seçilmezse
  sözlüksüz devam edilir (bütün kolonlar 01.2.3'te tanımlanır).
  - **Birleştirme:** birden fazla sözlük seçilirse her biri ayrı ayrı
    doğrulanır, sonra çalışma klasöründe tek sözlükte birleşir
    (`BIRLESIK_SOZLUK`, kolonlar DEGISKEN, ACIKLAMA, KATEGORI, KAYNAK).
    Kolonlar adla (büyük/küçük harf farksız) eşleşir; tanımı yalnız bir
    sözlükte dolu olan kolon o tanımı alır. Kurulum çıktısında her
    sözlükten kaç kolonun tanımı alındığı ve sözlüklerde farklı tanımı
    olan kolonlar adıyla yazılır. Girdi sözlüklerine yazılmaz. Tek
    sözlükte davranış öncekiyle aynı. Ekranda ve kayıtlarda sözlük "A + B"
    diye yazılır.
- **01.2.1.1 Sözlük Birleştirme** (yalnız A; kurulumun alt adımı,
  `sozluk_birlestir`): veri setindeki bir kolonun seçilen sözlüklerde
  birden fazla farklı dolu tanımı varsa (yalnız boşluk farkı sayılmaz)
  kart açılır; yoksa adım sorulmadan geçilir.
  - Seçenekler kurulumda `_sozlukleri_birlestir` ile çıkarılır
    (`durum["_sozluk_birlesim"]["secenekler"]`: {kolon: [{sozluk, tanim}]},
    sözlük sırasıyla).
  - Kart "Farklı Tanımlı Kolonlar": DEĞİŞKEN | TANIM. Tanım hücresinde
    her sözlüğün tanımı sözlük adıyla seçenek olarak, en altta "Kendim
    yazayım" kutusu (yazmak o seçeneği seçer). Başta ilk seçilen
    sözlüğün tanımı seçili. Üstte sözlük başına "Tümünde <sözlük> Tanımı".
    "Kendim yazayım" seçili ve boşsa onay durur.
  - Onay (`sozluk_birlestir_uygula`): seçilen tanım `BIRLESIK_SOZLUK`'e
    yazılır (KAYNAK sözlük adı ya da "Kullanıcı") ve sözlüğün çalışma
    kopyası bu tanımlarla yeniden çıkarılır; AMP_SOZLUK'e buradan gider.
    Karar `durum["sozluk_birlesim_karar"]` ({kolon: {kaynak, metin}});
    geri dönüşte kart bu kararla açılır, yenilemede de kararla gelir.
  - Bu adımdan önce kaydedilmiş A çalışmaları bir adım ileri kaydırılır
    (`SIRA_SURUMU` 14); onlarda farklı tanımlı kolonlar ilk sözlüğün
    tanımıyla kalır.
  - **Eşleşme:** Baz Veri Seti seçilince o tablonun en son eşlendiği
    sözlük(ler) kutuda seçili gelir; alanın altında "Bu veri setiyle daha
    önce kullanıldığı için seçildi" yazar. Kutu boşsa ya da içindekiler de
    kendiliğinden gelmişse doldurulur; kullanıcının eklediği ya da
    çıkardığı seçim ezilmez, form dolu açıldığında da dokunulmaz. Projede
    artık olmayan tablo seçilmez. Sözlüksüz onay eşleşmeyi değiştirmez.
    Başlangıç B'nin kaynak sözlükleri buna girmez.
- **Tablonun önceki seçimleri** (`fe_agent/veri_gecmisi.py`,
  `AMP_KAYITLAR/ortak_bilgiler/veri_seti_gecmisi/son_secimler.json`): her tablo için yalnız en son
  onaylanan Baz Sözlük ve kolon rolleri durur (çalışma bilgisi ve sayım
  yok; Arşiv'den silme etkilemez). 01.2.1 ve 01.2.2 onaylanınca o
  tablonun kaydı yenisiyle değişir. Her dosyanın işi ayrı: dönem
  kalıpları, ad parçaları ve ad standardı `KISALTMA_HAFIZASI.json`'da
  (kurum geneli bilgi); 01.2.4 kontrol adımlarının kararları
  `KONTROL_GECMISI.json`'da (veri seti ve sözlük başına, "Önceki Onaylı
  Kontrol Uygulansın"). Bu dosyada dönem kararı tutulmaz; eski dosyadaki
  `donem` alanı ilk okumada düşer (`veri_gecmisi.ALANLAR` = sözlükler,
  roller). 01.2.4.1 yeni çalışmada kalıpları, anlamlarını ve «Ayır» ile
  değerlerine ayrılan grupları hafızadan alır (`degerlerine_ayrildi`,
  iç biçimde `donem_ayrik`; `donem.hafiza_ayrik`, `hafizaya_ayrik_yaz`,
  `kisaltma.donem_ayrik_kaydet`: onayda bu çalışmada görülen grupların
  işareti konur ya da kalkar, görülmeyenlere dokunulmaz; kalıp
  hafızadan silinince işareti de kalkar); bu çalışmada verilmiş karar (geri dönüş ya da önceki onaylı
  kontrol) varsa o geçerlidir. Dosya yoksa ilk açılışta eski
  çalışmaların `ozet.json` dosyalarından bir kez kurulur (segment özette
  olmadığı için boş gelir).
- **01.2.2 Kolon Rolleri önceki seçimle:** adım ilk kez açıldığında
  (henüz hedef ve kimlik seçilmemişken) model tipi, hedef, kimlik, dönem
  ve segment alanları bu tablonun en son onaylanan rolleriyle dolu gelir;
  açıklamanın sonunda "Alanlar bu tablonun en son onaylanan kolon
  rolleriyle dolu geldi; değiştirebilirsiniz." yazar. Yalnız hâlâ o
  alanın listesinde olan değer yazılır (ör. artık 0/1 olmayan hedef
  gelmez). Değerler onaylanana kadar çalışmaya kaydedilmez; kullanıcı
  her alanı değiştirebilir ya da boşaltabilir. B'de baz veri seti
  platformun birleştirme çıktısı olduğu için önceki rol gelmez.
- **01.2.2 Kolon Rolleri:** ilk seçim model tipi (Sınıflandırma
  (Classification), Regresyon (Regression), Zaman Serisi Tahmini (Time
  Series Forecasting), Kümeleme (Clustering)). Şu an seçilebilen tek tip
  Sınıflandırma olduğu için seçili gelir. Hedef listesi tipe göre
  değişir: Sınıflandırmada yalnız 0 ve 1 değeri alan kolonlar; Regresyon
  ve Zaman Serisi Tahmininde ikiden fazla farklı değer alan tam ya da
  ondalıklı sayı kolonları (tam sayı tipindeki kimlik adayları hariç);
  Kümelemede hedef seçilmez. Listeler profilden (tam tablo) çıkar.
  Sonraki adımlar (tek değişken analizi, bölme, model ve başarı
  ölçütleri) şu an yalnız Sınıflandırma için hazır: öbür üç tip kapalı
  (soluk, tıklanmaz, açıklamasının altında "Şu An Kapalı"), yazarak
  girilse de kaydedilmez. Seçim `durum["problem"]`de durur.
  Kartın başlığı önce Türkçe ad, parantezde İngilizcesi; sağ üst köşede
  "i" var: tip nedir, ne için kullanılır ve hiç bilmeyenin anlayacağı bir
  örnek. "i" kartın dışında durduğu için kapalı tiplerde de solmaz ve
  açılır. Metinler `akis_faz01.PROBLEM_TIPLERI`'nde.
- **Model tipi rollerin üstünde yazılır.** Hedef, kimlik ve dönem
  kolonunun yazıldığı her yerde ilk satır model tipidir: Özet sayfasının
  Modelleme Tanımları bölümü, sağ paneldeki Veri Seti kartı, Arşiv'deki
  çalışma özeti, model dokümanı (genel bilgiler, model özeti ve hedef
  bölümü), senaryo konfig JSON'u (`model_tipi`, ilk anahtar; kod:
  `classification`), Değişken Kataloğu (`MODEL_TIPI` kolonu, `HEDEF`'in
  solunda) ve çalışma durumu JSON'u (`problem`, `meta`'nın hemen
  üstünde). Ekrandaki ad tek kaynaktan gelir
  (`akis_metin.MODEL_TIPI_GORUNUR`, `model_tipi_adi`): "Sınıflandırma
  (Classification)". İngilizce ad (`MODEL_TIPI_ADI`) yazarak girilen
  tipi tanımak, eski arşiv özetlerini okumak (`veri_gecmisi._TIP_KODU`
  ikisini de tanır) ve Değişken Kataloğu'nun `MODEL_TIPI` kolonu için
  kalır (tablodaki değer eski satırlarla aynı: "Classification"). Model
  tipi seçimi gelmeden önce hedefi tanımlanmış çalışmalar Sınıflandırma
  sayılır.
- **01.2.3 Eksik Sözlük Tanımları:** sözlükte tanımı olmayan kolonlar
  listelenir; işaretlenip açıklaması yazılan kolon sözlüğün çalışma
  kopyasına eklenir. İşaretlenmeyen kolon tanımsız kalır ve
  01.2.3.1'de sorulur (düğme "N Kolonu Tanımsız Bırak ve Devam Et").
  - **Hafıza dil modeline kesin bilgi olarak gider** (`_aciklama_baglami`):
    - Parça anlamları: hafızadaki bütün onaylı parçalar (önceki
      çalışmaların 01.2.4.2 onayları, eski onaylı kısaltmalar, DAY gibi
      rakamsız dönem parçaları; `hafiza_parca_anlamlari`) "KISALTMALAR
      (kesin)" bloğunda. Ek türündeki parça (PER: "[parça] başına")
      nasıl okunacağıyla gider.
    - Dönem parçaları: onaylı dönem kalıpları kolonun kendi sayılarıyla,
      kolon bazında "DÖNEM PARÇALARI (onaylı, kesin)" bloğunda
      (`kolon_donem_parcalari`; ör. "TXN_GDN_3D_CNT: 3D = son 3 gün").
      Adda koşul parçası geçerse koşullu anlam (RATIO). Bu çalışmanın
      01.2.4.1 onayı varsa o, yoksa hafıza.
    - Öncelik: aynı veri setinde onaylı tanım (satır doğrudan dolar) >
      bu çalışmanın 01.2.4.2 onayı > hafızadaki onaylı parça ve dönem
      anlamı > sözlükten okunan > tahmini. Bir veri setinde başka anlamda
      kullanıldığı not edilen parça "KISALTMALAR (dikkat)" bloğunda kalır.
    - Her pakete yalnız o paketteki kolon adlarında geçen parçalar gider.
    - Kartın üst notunun sonuna tek cümle eklenir: "Tanımlar yazılırken
      hafızadaki onaylı N parça anlamı ve M dönem kalıbı dil modeline kesin
      bilgi olarak verildi." (yalnız listelenen kolonlarda geçenler).
  - **Öneri önbelleği bağlam imzasıyla** (`oneri_imzalari`,
    `tanim_hafiza.oneri_bul(imzalar=)`): kolon başına, ona giden kesin
    parça, dikkat ve dönem anlamlarının özeti. Önbellekteki öneri yalnız
    aynı imzayla yazıldıysa kullanılır; hafıza değiştiyse o kolon dil
    modeline yeniden sorulur. Hafızanın dokunmadığı kolonun imzası boştur,
    eski önerisi geçerli kalır. Önbellek dosyasına IMZA kolonu eklendi.
  - **Aile düzeni:** adı yalnız sayılarla ayrılan kolonlar bir ailedir
    (`tanim_aileleri`, anahtar `aciklama_duzen.aile_anahtari`; rol
    kolonları aileye girmez).
    - Sıra: zorunlu kolonlar en üstte, gerisi aile aile (`aile_sirasi`);
      tablo ve dil modeli paketleri bu sırayla.
    - Kardeşlerden birinin tanımı hazırsa (önce onaylı tanım, sonra
      önbellekteki öneri) öbürlerine plan anında aktarılır. Kalan ailede
      dil modeli yalnız temsilciyi yazar; tanım gelince kardeşlere
      aktarılır (`_oneri_isi_calis`, `aileler`). Temsilci tanımsız
      kalırsa sıradaki kardeş temsilci olur; aktarılamayan kardeş dil
      modeline kendi başına sorulur. İlerleme sayacı bütün kolonları sayar.
    - Aktarım kuralları (`tanim_aile_aktar`): adlar yalnız sayılarla
      ayrılmalı ve eşleme tek anlamlı olmalı; tanımdaki her sayı adda
      geçmeli (3D_X2 için "6 gün" gibi türetilmiş sayı, bayraktaki 1/0
      aktarılmaz); değişen her sayı tanımda adda geçtiği kadar geçmeli
      ("00:00" gibi tekrar aktarılmaz); dönem parçalarının anlamı da aynı
      değişimle kardeşinkine dönmeli (H00_06 gece, H06_12 sabah gibi değere
      özel anlam aktarılmaz).
    - Aktarılan satır "Aileden" (kaynak `aile`, `aile_kaynagi`): satırda
      çip, açık mavi ton, lejantta "Aileden". Önbelleğe yazılmaz (her
      seferinde temsilciden yeniden türetilir).
    - Tabloda her ailenin üstünde başlık satırı: "Aile · TXN_[sayı]D_CNT ·
      N kolon" ve "i".
    - **Ailenin N kolonuna uygula:** bir aile kolonunun açıklaması
      öneriden farklıysa altında çıkar. `/tanim_aile_uygula`
      (`akis.tanim_aile_uygula`) aynı kurallarla kardeşlerin metnini
      döner; kardeş satırlar dolar (Düzenlendi), kaynak satır sözlüğe
      eklenecekse onlar da işaretlenir. Uygulanamayanlar nedeniyle yazar.
      Kayıt değişmez; karar kartın onayıyla gider.
- **01.2.4 Sözlük ve Kolon Adı Kontrolü (A ve B):** sözlüğe de kolon
  adlarına da tam güvenilmez (tanımların bir kısmı yanlış ya da eksik,
  adlarda eksik ve yanlış yazılmış kısaltmalar var). Amaç 02'deki dil
  modelinin de insanın da her kolonu kesin anlaması. Dört alt adım sırayla,
  her biri bir öncekinin onayladığını kesin bilgi olarak kullanır ve her
  satır kullanıcı tarafından onaylanmadan geçilmez:
  1. **01.2.4.1 Dönem Bilgisi** (`donem`): adlardaki SAYILI zaman
     parçaları (30D, M3, 3_M, H00_06).
  2. **01.2.4.2 Ad Parçaları** (`parca`): öbür bütün parçalar
     (kısaltmalar, sözcükler, DAY, MONTH, TMSNCFRST ve 01.2.4.1'de dönem
     diye alınmayan sayılı parçalar, ör. X2): anlam, tür, standart
     yazılış; yazımı farklı aynı parçalar birleşir.
  3. **01.2.4.3 Kolon Kartları** (`aciklama`): her kolonun kartı
     parçalardan kodla kurulur, dil modeli kartı tanımla karşılaştırıp
     açıklamayı yazar.
  4. **01.2.4.4 Kolon Adları** (`kolon_ad`): adlar standart yazılışlarla
     Ad Standardı'na göre kodla kurulur.
  Seçenekler: "Sözlük ve Kolon Adları Kontrol Edilsin" (adım adım; önceki
  kontrol seçeneği varken başlığı "Adım Adım Kontrol Edilsin"),
  "Kontrol Edilmeden Geçilsin" (dördü de atlanır) ve kayıt varsa en üstte
  "Önceki Onaylı Kontrol Uygulansın" (harfler A, B, C; soru "Bu veri seti
  ve sözlük için proje hafızasında önceki bir kontrol var..."). Eski Kısaltma
  Sözlüğü adımı kaldırıldı (göç: `SIRA_SURUMU` 15; eski Açıklama
  Düzenleme / Kısaltma Sözlüğü / Yeni Kolon Adları adımında duran
  çalışma Ad Parçaları'nda yeniden açılır, eski kısaltma kararları
  silinir).
- **Önceki onaylı kontrol** (`fe_agent/kontrol_gecmisi.py`,
  `AMP_KAYITLAR/ortak_bilgiler/kontrol_gecmisi/onayli_kontrol_sonuclari.json`, TEK DOSYA; anahtar okunur: "VERI
  SETI | SÖZLÜK + SÖZLÜK" (sözlükler sıralı), sözlüksüz "... | sözlüksüz";
  yalnız A ve C, B'de tutulmaz). Yalnız onaylı kararlar durur; çalışma
  Arşiv'den silinse de kalır:
  - `donem`, `parca`: `karar` (onayda kartın gönderdiği gövde);
    `kolon_ad`: `karar` ve onaydaki yeni adlar (`adlar`).
  - `aciklama` (Kolon Kartları): `tamam`, `onayli` / `toplam`, kullanıcı
    notları (`notlar`, `parca_notlari`, `aile_notlari`, `elle`) ve
    yalnız onaylanan kolonların son açıklaması (`onaylanan` {kolon:
    {aciklama, imza, karar, ek, ad_eksik}}). Dil modelinin ara sonuçları
    yazılmaz. Yeni çalışmada imzası tutan kolon dil modeline gitmeden
    onaylı gelir; girdisi değişen yeniden yazılır. Yarım kalan Kolon
    Kartları'nın onaylanan kolonları da gelir.
  - Taslak (onaylanmamış kart hâli) tutulmaz; `/kontrol_taslak` yazmadan
    döner.
  - Kod kaydı içeride eski biçimde görür (`adimlar`, `depo`); okurken
    `_icten`, yazarken `_diske` çevirir. Eski klasör
    (`KONTROL_GECMISI/<sha>.json`) varsa ve tek dosya yoksa kayıtlar bir
    kez tek dosyaya taşınır (taslaklar ve ara sonuçlar düşer); klasör
    silinmez. Yazmalar arka planda, 1 sn içinde birleşir.
  - **"Önceki Onaylı Kontrol Uygulansın"** seçilince seçenek açıklaması
    neyin onaylı ve yarım olduğunu yazar ("Dönem Bilgisi ve Ad Parçaları
    onaylı; Kolon Kartları içinde 340 / 512 kolon onaylı"). Her alt adım
    ilk girişte kaydı dener:
    - Onaylı karar adımın kendi denetiminden yan etkisiz geçerse
      (`_donem_karari_isle`, `_parca_karari_isle`, `_kolon_ad_karari_isle`;
      dil modeli işi başlatılmaz) adım sorulmadan onaylanır; sohbette
      "Önceki onaylı karar uygulandı. ..." yazar ve altında **uygulanan
      kararların kartı kilitli (salt okunur) görünür** (`onceki_karti`:
      Dönem Bilgisi, Ad Parçaları ve Kolon Adları `karar_sonrasi_alan`
      ile kararlı hâliyle; Kolon Kartları satırlarını `/aciklama_alani`
      ile çeker; Kolon Kartları atlandıysa kart yok). Canlı akışta kart
      `tamamlananlar` içinde (`secim_alani`, `onceki: true`) gelir ve
      kilitli çizilir; yenilemede `onceki_gecmisini_tazele` geçmişteki
      özet satırına kartı ekler (kayıtlı transkript değişmez). Dönem'de ayrıca önceki
      kararda olmayan tablo kalıbı ya da artık adlarda olmayan kalıp
      olmamalı; Ad Parçaları'nda önceki kararda olmayan parça olmamalı;
      Kolon Adları'nda her ailenin yeni adları onaydakiyle aynı olmalı;
      Kolon Kartları'nda adım onaylanmış ve bütün kolonlar hâlâ onaylı
      olmalı (girdisi değişen kolonun onayı düşer).
    - Geçmezse kart önceki kararlarla dolu açılır, notta neden yazar
      ("Önceki onaylı karar kendiliğinden uygulanamadı: önceki kararda
      olmayan 1 parça var (MAX). ..."). Kolon Kartları'nda girdisi aynı
      kalan kolonlar yeniden yazılmaz, onayları gelir ("N / M kolon
      onaylı").
    - Deneme alt adım başına bir kez: geri dönüşte kart normal açılır.
      01.2.4'te yeniden seçim yapılınca baştan denenir.
    - Kayıt her durumda tutulur ("adım adım" seçilse de); Dönem'de satır
      Kaydet'leri ayrıca hafızada durur.
- **Yazılışta olmayan yön bilgisi (01.2.4.1, 01.2.4.4, hafıza, 01.2.3):**
  Kalıbın 01.2.4.1'de onaylanan anlamı bu veri setindeki gerçek anlamdır
  ("<N>D" = "son <N> gün"); ama "30D" yazılışı yalnız "30 gün" der. Adın
  bu bilgiyi taşıması 01.2.4.4'teki yeni yazılışla olur (L30D).
  - Yön sözcükleri (`YON_KELIMELERI`): son, önce, önceki, öncesi, geçmiş
    (geri); sonra, sonraki, sonrası, gelecek (ileri). Yalnız sayılı kalıplara
    bakılır ([sayı]D gibi): sayısız kalıpta (TMSNCLST "son işlemden bu yana
    geçen süre", MONTH) "son", "ilk" adın kendi harflerindedir (LST, FRST).
    Kalıp o yönü taşıyan
    bir harf öbeğiyle başlıyorsa (L<N>D) eksik sayılmaz. Harfler hafızadaki
    (kalıp, anlam, yeni yazılış) üçlülerinden öğrenilir (`yon_harfleri`);
    örnek yoksa geri L, ileri N (`YON_VARSAYILAN_HARF`).
  - 01.2.4.1 satırında, anlam yazıldıkça: "Yazılışta yok: «son». [sayı]D
    yazılışı bunu söylemiyor; … 01.2.4.4 Kolon Adları'nda yeni adda
    yazılışı belirleyin (öneri: L[sayı]D)." Hafızada genel anlamı ya da
    başka veri setindeki anlamı varsa: "Hafıza: yazılışın kendi anlamı
    «[sayı] gün» (yön belirtmez); X veri setinde «son [sayı] gün» anlamında
    kullanıldı."
  - 01.2.4.4 Dönem Yazılışları: yazılış boşsa (kullanıcı ya da hafıza
    vermediyse) öneri dolu gelir (`yazilis_onerisi`; "Önerildi: …"). Yeni
    yazılış da yönü taşımıyorsa satırda uyarı ve «Öneriyi Yaz», başlıkta
    sayı. Uyarı onayı engellemez.
  - Hafıza (`donem_yon_hafizaya`, 01.2.4.4 onayında): yeni yazılış kendi
    kalıbı olarak aynı anlam ve türle (L<N>D = "son <N> gün"; hafızada
    başka anlamla varsa üstüne yazılmaz); eski kalıba `genel_anlam` (yön
    sözcükleri çıkarılmış: "<N> gün") ve `veri_seti_anlamlari` ({veri seti:
    anlam}) yazılır. Eski kalıbın `anlam`ı değişmez.
  - 01.2.3 (`kolon_donem_parcalari`): bu çalışmanın 01.2.4.1 onayı varsa
    hepsi kesin. Hafızadan gelen ve yönü yazılışında olmayan kalıp kesin
    değil, "DÖNEM PARÇALARI (dikkat)" bloğunda genel anlamıyla gider
    ("…; uymuyorsa yazılışın kendi anlamını kullan: 3 gün").
- **01.2.4.1 Dönem Bilgisi, kart:** başlığın altında tek satır özet
  ("6 kalıp (3 pencere, 1 zaman noktası) · 2 yorumlanıyor · 4 aday")
  ve yanında "i": yönerge ile sütun açıklamaları orada. Altında üç
  sekme (sayılarıyla): Kalıplar (tablo), Adaylar ve Tüm Parçalar. Adaylar'da kolon
  adlarında bulunup tabloda olmayan BÜTÜN sayılı kalıplar durur (KALIP /
  ADLARDA GEÇEN / OLASILIK / DİL MODELİ); hiçbiri gizlenmez. Olasılık
  rozeti: Orta (dil modeli zaman bilgisi dedi ama emin değil; nedeni
  DİL MODELİ sütununda), Yorumlanmadı (dil modeli bakamadı),
  Düşük (dil modeli zaman bilgisi değil dedi; DİL MODELİ sütununda nedeni,
  ör. "Önceki eşit süreli döneme göre karşılaştırma"). Sıra: olasılık,
  sonra kolon sayısı; üstte süzgeç çipleri (Tümü, Orta, Yorumlanmadı,
  Düşük, sayılarıyla). "Tabloya Al" satırı Kalıplar'a taşır ve o sekmeye
  geçer; Kalıplar'da yeniden Çıkar denen aday Adaylar'a döner. Olasılık
  yalnız dil modelinin kararı ve saydığı örnek tanımlardan gelir
  (uydurma yüzde yok; satırda `olasilik`: yuksek, orta, bakilmadi,
  dusuk).
  - **Tüm Parçalar (üçüncü sekme):** kolon adlarındaki BÜTÜN parçalar
    (yalnız rakamlar hariç; sayılı parçalar ve `P_NN` ikilileri dahil),
    kolon sayısına göre sıralı, arama kutusu ve süzgeç çipleri (Tümü,
    Kalıplarda, Kalıplarda Olmayan), sayfa başına 150 satır ("Daha fazla
    göster"). Sütunlar: PARÇA / KOLON / ÖRNEK KOLON / DURUM / düğme. Durum:
    Kalıp (tablodaki bir kalıbın kendisi), Kalıp değeri (tablodaki bir
    kalıbın değeri), Dönem değil (değer gruptan çıkarılmış), Adaylarda.
    Tek düğme: kalıplardaysa "Kalıplardan Çıkar" (kalıbın kendisiyse satır
    çıkar; bir grubun değeriyse yalnız o değer Dönem Değil olur, grupta
    son değerse satır çıkar), değilse "Kalıplara Al" (Adaylar'daki kalıbı
    tabloya alır; dönem değil işaretli değeri gruba geri alır; hiçbir
    kalıba uymayan parçayı kendisi olarak elle ekler).
  - **Gruplar (kendiliğinden):** yalnız sayıları farklı parçalar bir grup
    (`donem.parca_gruplari`). Sabit genişlik: gruptaki bir sayı başta
    sıfırla yazılıyorsa (00, 06) basamak sayısı anlamlıdır; grup basamak
    sayısına göre bölünür ve kalıbı tam basamaklı yer tutucuyla yazılır
    (H00, H06, H12, H18 → `H<N2>`, ekranda "H[2 haneli sayı]"; H000 ayrı,
    `H<N3>`; H00_06, H06_12 → `H<N2>_<N2>`). Başta sıfır yoksa basamak
    sayısı önemsiz (3D, 7D, 30D → `<N>D`; M3, M12 → `M<N>`). İki ya da daha
    çok üyeli grup Tüm Parçalar'da başlık satırı (grubun kalıbı, "grup · N
    parça", kesin kolon sayısı: üyelerin geçtiği farklı kolonlar,
    `grup_kolon`, üyeler, durum) ve altında üyeleri olarak durur; grup
    aramaya ya da süzgece bir üyesi uyarsa görünür, sayfada bölünmez.
    - Grubu ya da bir üyesini "Kalıplara Al": grup tek satır olarak
      alınır (grubun kalıbı, değerleri bütün üyeler; anlamını dil modeli
      yazar). Üyelerin hepsi tek bir adayın değeriyse o aday tabloya
      alınır.
    - Ayrı satırda kalan aynı grup parçaları (elle yazıldı, hafızadan
      geldi) ve grubun kalıbı tablodayken ayrı satırdaki bir parçası
      kendiliğinden grupta birleşir (`otoGrupla`); altta hangi parçaların
      birleştiği yazar. Ayrı satırların yazılı anlamları değerlerin Kendi
      Anlamı olur (kalıbın anlamından çıkanla aynıysa Kalıba Uyar); en çok
      seçilen tür grubun türü olur.
    - **Ayır:** yer tutuculu satırda (grup ya da sistemin bulduğu aile)
      dönem sayılan iki ya da daha çok değer varsa "Ayır" düğmesi.
      Değerler kendi satırlarına ayrılır (anlamı kendi anlamı ya da
      kalıbın anlamından çıkan, tür satırın türü); satır tablodan kalkar
      (sistemin bulduğu kalıp Çıkarılanlar'a geçer). Ayrılan grup
      kendiliğinden yeniden birleşmez: Kalıplar'da ayrı satırları yan
      yana, üstlerinde "[grup] grubu ayrıldı · Grup Olarak Al" başlığı;
      Tüm Parçalar'da grup "Ayrıldı" ve "Grup Olarak Al", üyeler tek tek
      alınıp çıkarılır. "Grup Olarak Al" yeniden birleştirir. Ayrılan
      gruplar onayla tablonun dönem kararına (`ayrik`) yazılır; yeni
      çalışmada da ayrık gelir.
    - "Grubu Kalıplardan Çıkar": grubun kalıbı tablodaysa ya da bütün
      üyeler kalıplardaysa; grup satırı ve ayrı satırlar çıkar, başka bir
      kalıbın değeri olan üye o kalıpta Dönem Değil olur.
    - Gruptan eklenen satırın kalıbı yazılmaz, etiket olarak durur; kalıbı
      bir grubun kalıbı olan elle satır yoklamayla ya da kayıttan gelse de
      etiket olur ("H[2 haneli sayı]", kutuda "H<N2>" görünmez).
  - **Anlamı dil modeli yazar:** tablodaki bir satırın anlamı boşsa
    (tabloya alındı, Tüm Parçalar'dan eklendi, elle kalıp yazıldı) kart
    `/donem_anlam` ile dil modeline yazdırır (`akis_faz01.donem_anlam_oner`,
    `donem.tek_kalip`: kalıbın adlardaki değerleri ve örnek tanımlar;
    `llm.donem_yorumla(..., zorunlu_anlam=True)`: "dönem değil" bulsa bile
    anlam yazar). Hafızada anlamı olan kalıbın anlamı hafızadan gelir. Satırın
    üstünde "Dil modeli anlamı yazıyor", gelince etiket kalkar. Gelen anlam yalnız kutu hâlâ boşsa yazılır; tür
    kullanıcı değiştirmediyse dil modelininki olur. Kullanıcı anlamı silip
    boş bırakırsa 8 saniye bekler ("Anlam boş: birkaç saniye içinde dil
    modeli yazacak"); o sürede yazmaya başlarsa vazgeçilir. Elle kalıpta
    kalıp yazılıp 1,5 saniye durulunca anlam boşsa yazdırılır. Dil modeli
    yazamazsa satırda nedeni ve "Yeniden dene". Aynı anda en çok 3 istek.
    Çalışma ve oturum dosyası değişmez; anlam onayla kaydedilir.
  - **Tek tek kaydet:** her satırda "Kayıt" sütununda Kaydet (Çıkar'ın
    üstünde). Satırı onayı beklemeden hafızaya yazar (`/donem_kaydet`,
    `akis_faz01.donem_kaydet`: anlam, tür, hariç ikililer, değer
    anlamları, dönem olmayan değerler; anlam boşsa ya da yer tutucusu
    geçersizse kaydetmez). Kaydedilen satırın etiketi yeşil "Kaydedildi",
    düğmesi "Kaydı Geri Al"; satırda bir şey değişince yeniden "Kaydet"
    olur. Hafızadan gelip dokunulmamış satır kaydedilmiş sayılır
    (çizimde düzenleme kaydına kendiliğinden giren ayrılan değerler
    dokunma sayılmaz).
  - **Kaydı Geri Al:** bu kartta kaydedilen satırda hafıza kaydetmeden
    önceki hâline döner (`/donem_kayit_geri`, `akis_faz01.donem_kayit_geri`;
    Kaydet'in döndürdüğü önceki kayıt yazılır, hafızada yoktuysa kalıp
    silinir; karttaki ilk kayıttan önceki hâl). Hafızadan gelip bu kartta
    kaydedilmemiş satırda hafızaya dokunulmaz, satır yeniden açılır. İki
    durumda da satır kaydedilmemiş sayılır.
  - **Hepsini Kabul Et · N:** "+ Dönem Kalıbı Ekle"nin yanında;
    kaydedilmemiş bütün satırlar sırayla kaydedilir (yakın anlamlar
    yeniden yazdırılmaz). Kaydedilemeyenler nedeniyle yazılır.
    Çalışmanın dönem bilgisi yine "Dönem Bilgisini Onayla" ile yazılır.
    Onay için tablodaki her satır kaydedilmiş olmalı: kaydedilmemiş satır
    kaldıkça düğme kapalı, altında "N satır kaydedilmedi: onaylamadan önce
    her satırı «Kaydet» ile kaydedin ya da satırı çıkarın." Kaydedilen
    satır hafızaya yazıldığı için kart yeniden kurulunca "Hafızadan" gelir
    ve kaydedilmiş sayılır. Kart dışında yazarak verilen onayda bu
    denetim yok.
  - **Yakın anlamlar yeniden yazılır:** bir satır kaydedilince
    kaydedilmemiş satırlardan anlamı ona yakın olanlar dil modeline
    yeniden yazdırılır (etiket "Kaydedilen bir anlama yakın: dil modeli
    yeniden yazıyor"). Yakın: iki anlamın kelimelerinin (sayı yer
    tutucusu "#" kelimesi sayılır, kaç kez geçtiği de; rakamlar ve dolgu
    sözcükler sayılmaz) ortak oranı (çoklu küme: ortak / birleşim) %60 ve üstü
    (`ANLAM_YAKIN_ESIGI`); biri öbürünün içinde diye yakın sayılmaz ("gün"
    ile "[sayı] gün boyunca", "saat [sayı]:00" ile "saat [sayı]:00 ile saat
    [sayı]:00 arası" yakın değil). Dil modeline
    kaydedilmiş anlamlar bağlam olarak gider ("bunlarla aynı ya da çok
    yakın anlam verme"; `llm.donem_yorumla(..., kayitli=...)`; bu durumda
    hafıza atlanır). Yeni anlamın altında "Önceki: ... · Geri Al".
    Kaydedilmemiş bir satır kaydedilmiş bir anlama yakın kalırsa anlamın
    altında uyarı durur: hangi kalıbın hangi anlamına benzediği, ne
    yapılacağı (farklıysa bu satırın anlam kutusunu farkı gösterecek
    biçimde düzelt, aynıysa birini çıkar) ve "Farklılar, Uyarıyı Kaldır"
    (o ikili için uyarı bu kartta bir daha çıkmaz). Boş
    anlamı yazdırırken de kaydedilmiş anlamlar bağlam olarak gider. Yalnız sayılı kalıplar burada: rakamsız parçaların
  taraması, komşu adaylar ve hafızadaki rakamsız dönem kayıtları bu
  adımdan kalktı (Ad Parçaları'nda gelir).
  - **[sayı]:** kalıpta ve anlamda sayı yer tutucusu ekranda "[sayı]"
    yazar ("[sayı]D", "[sayı] gün boyunca"). İçeride yer tutucu olarak
    saklanır (app.js `donemAnlamGoster` / `donemAnlamIc`: k'inci [sayı]
    kalıbın k'inci yer tutucusu olur); hafıza ve Kolon Kartları aynı
    kalır. Sayısız kalıpta [sayı] yazılırsa satır "Kontrol edin" olur.
  - **Durum etiketi:** satırlar renksiz; anlam kutusunun üstünde tek
    satır, yalnız durum varsa: "Kaydedildi", "Düzenlendi", "Kontrol edin"
    ya da "Anlam boş" (amber), "Dil modeli yorumluyor" / "anlamı
    yazıyor" / "yazamadı". Önerinin kaynağı (dil modeli, kanıt sayısı,
    hafıza, elle) yazılmaz.
    Dikkat isteyen satırın solunda ince amber çizgi.
  - Altında kısa notlar: Soru, "Ad ile tanımlar çelişiyor: ...", Not ve
    kısa uyarı ("Dikkat: Yalnız PER_DAY içinde geçiyor", uzun açıklaması
    "i"de).
  - **Bekleyen satırlar:** dil modeli çalışırken biçimden bulunan bütün
    kalıplar baştan "Dil modeli yorumluyor" olarak görünür (tür kutusu
    yerine "Tür dil modelinin yorumundan sonra gelir."); yorum geldikçe
    yoklamayla dolar, dönem değilse kalkar. Dil modeli çalışırken bloğun
    robotu düşünen hâlde (`robot_think.png`).
  - **İptal:** ilerleme satırında İptal (`/donem_iptal`,
    `akis_faz01.donem_iptal`, `donem.iptal`): o ana kadar gelen yorumlar
    kalır, yorumlanmayanlar Adaylar'a düşer, kartta "Dil modelini
    durdurdunuz" notu çıkar. Süren çağrının sonradan gelen cevabı
    yazılmaz.
- **Kalıp yakalama (`donem.kaliplar`, `parca_listesi`):** sayı içeren
  parçalar kalıba çevrilir (`H00_06` → `H<NN>_<NN>`, `L3M` → `L<N>M`).
  Yer tutucular: `<N>` herhangi bir sayı, `<NN>` en az iki basamaklı,
  `<N2>`, `<N3>` tam o kadar basamaklı sayı (`H<N2>`: H00, H06; H000
  uymaz). Anlamda `<N>` ve `<N2>` için "N", `<NN>` için "NN" yazılır
  (`donem.kalip_deseni`, `deger_anlami`, `yer_tutucu_hatasi`; ön yüzde
  aynı kurallar). Desen sırasında tam basamaklı kalıp önce eşleşir.
  Alt çizgiyle ayrılmış sayı ve tek harf tek parça sayılır (`3_M`, `M_3`;
  `donem.ayrik_ikili`); bu ikililerdeki tek harf ayrıca dönem parçası
  işaretlenir.
- **Yazılış ailesi:** aynı harf ile sayının bütün yazılışları tek kalıptır;
  adı `<N>` + harf (`<N>M`). Yazılışlar (`donem.YAZILIS_SIRASI`): `<N>M`
  (3M, 30D; harf 1-3), `M<N>` (M3, M12; harf 1-2), `<N>_M` ve `M_<N>`
  (yalnız tek harf). `donem.kalip_deseni("<N>M")` hepsine uyar;
  `deger_anlami` sayıyı hangi yazılışta olursa olsun yerine koyar (M_6 →
  "son 6 ay"); app.js `donemKalipDeseni` / `donemSayiEslesmesi` aynı kural.
  - Kartta kalıp hücresinde adlarda geçen yazılışlar yazar ("[sayı]M ·
    M[sayı] · [sayı]_M").
  - Dil modeline aile satırında YAZILIŞLAR (her biri değerleriyle) ve her
    yazılıştan bir örnek gider. Tanımlar bir yazılışın açıkça farklı
    anlamda olduğunu gösteriyorsa model onu "ayri" listesine yazar
    (yazılış, anlam, tür); en az bir yazılış ailede kalır. Ayrılan yazılış
    (`M<N>`) kendi satırında durur, kalıp hücresinde "<N>M ailesinden ayrı
    anlamlı yazılış" yazar; ailenin deseni o yazılışın değerlerini almaz.
  - Hafıza: aile kendi adıyla yazılır. Ayrı satırda onaylanan yazılış
    `donem_ayri_yazilis` listesinde işaretlenir; sonraki çalışmada da
    ayrı gelir. Hafızada yalnız ayrı işaretsiz bir yazılışın kaydı varsa
    (`<N>_M`, eski `M<NN>`) aile o anlamla gelir (`donem.hafiza_anahtari`).
    Aile çıkarılırsa bu yazılış kayıtları da hafızadan silinir (ayrı
    işaretliler kalır).
  - **Aileye Kat:** ayrı yazılış satırında (ailesi tabloda varsa) notun
    yanında "Aileye Kat". Basınca satır tablodan kalkar, değerleri ve
    yazılışı aile satırına geçer; aile satırında "M<N> aileye katıldı ·
    Geri Al" yazar. Kararda satır `{"kalip": "M<N>", "aileye_kat": true}`
    gider: onayda yazılışın değerleri ailenin değeri sayılır (değere kendi
    anlamı yazılabilir), yazılışın hafızadaki kaydı ve ayrı işareti
    silinir; sonraki çalışmada ailesiyle gelir. Geri dönüşte ve yenilemede
    katılmış hâliyle gelir.
  - Kolon Kartları'nda ayrılan yazılışın deseni aileden önce eşleşir.
- **Zaman bilgisi türleri:** dil modeli her kalıba "tur" yazar
  (`llm.ZAMAN_TURLERI`: pencere, nokta, birim, olcu; `llm.zaman_turu`).
  Kartta kalıp hücresinde seçim kutusu ve altında seçili türün açıklaması
  (app.js `DONEM_TURLERI`):
  - Pencere: sayı bir aralık; veri o aralıktaki bütün zamanlardan
    toplanır (H00_06: 00:00 ile 06:00 arası; L30D: bugünden önceki 1. ile
    30. gün arası). Sayı ve birimden oluşan kalıpta ([sayı]D, D[sayı]) bu
    seçim yoktur; aralık mı tek gün mü olduğu kolonun anlam türünden gelir
    (bkz. "Dönem anlam türleri"). Aynı metin 01.2.4.1 yönergesinde
    (`DONEM_YONERGE`) ve Değişken Listesi'nin dönem bölümünün i balonunda.
  - Zaman Noktası: sayı belirli bir an ya da sıra (M3: yılın 3. ayı ya da
    3 ay önceki ay).
  - Zaman Birimi: sayısız zaman birimi (DAY: gün).
  - Zaman Ölçüsü: değerin kendisi bir süre (TMSNCFRST).
  Kararda `zaman_tur`, durumda `durum["donem_turleri"]` ({kalıp: tür}),
  hafızada `donem_tur`.
- **Hafızadaki kalıplar (önceden kaydedilen ya da onaylanan):** adlarda
  geçen her hafıza kalıbı satır olarak gelir (`donem.kaliplar`, `ek`):
  tek parça, `<P>_<NN>` ikilisi, yan yana iki dönem parçası (3D_6D →
  `<N>D_<N>D`) ve rakamsız kalıp (TMSNCFRST; hafızada değilse Ad
  Parçaları'nda kalır). Bir kolonda hafıza kalıbının kapsadığı parçalar
  kendiliğinden bulunan kalıplardan düşülür (H<N2> kayıtlıyken H00 ve
  H06 `<N>H` ailesinde ikinci kez sayılmaz; 3D_6D'deki 3D `<N>D`
  satırına girmez). Hafıza kalıbı da dil modeline gider, hafızadaki
  anlamla (`hafiza_anlam`, "HAFIZADAKİ ANLAM"): dil modeli yeni anlam
  kurmaz, örnek tanımlardan kaçının bu anlamla uyuştuğunu sayar
  (`donem.ISTEM_SURUMU` 8). Uyuşuyorsa (ya da dil modeli bakamadıysa,
  durdurulduysa) satır tabloya hafızadaki anlamıyla, kaydedilmiş olarak
  gelir. Örneklerin %60'ından azı uyuşuyorsa ya da dil modeli zaman
  bilgisi değil diyorsa Adaylar'a düşer (Orta), nedeni yazar ("Hafızadaki
  anlamla örnek tanımlardan yalnız 0 / 3 tanesi uyuşuyor; anlamı kontrol
  edin."). Bakılana kadar satırda "Dil modeli yorumluyor". Bu çalışmada
  ya da tablonun son kararında verilen karar her zaman geçerlidir.
- **Koşullu anlam** (01.2.4.1; `donem.kosullu_anlam`,
  `hafiza_kosul` / `hafizaya_kosul_yaz`, `kisaltma.donem_kosul_*`): bir
  kalıbın, kolon adında belirli bir parça geçtiğinde kullanılan anlamı.
  Ör. [sayı 1]D_[sayı 2]D varsayılan "[sayı 1] gün önce ile [sayı 2] gün
  önce arası", adda RATIO geçerse "son [sayı 1] gün ile son [sayı 2]
  gün".

  **Koşulları Düzenle** ("Değerleri Düzenle"nin hemen yanında, özetiyle:
  "6 parça · 1 kendi anlamı"). Basınca değer paneliyle aynı düzende ve
  satırın altında "[kalıp] koşulları" paneli açılır (iki panel birlikte
  açıksa üst üste). Panelde:
  - arama kutusu (açılınca odakta);
  - tablo: Parça, Kolon (sayı ve i balonu), Anlam, Durum.

  Durum bölmeli düğmeyle seçilir:
  - **Kalıba Uyar:** kutu kalıbın anlamını gösterir, yazılmaz.
  - **Kendi Anlamı:** kutu kalıbın anlamıyla dolup odaklanır. Altında
    sayı ekle düğmeleri ve örnek ("Ör. 3D_7D → son 3 gün ile son 7 gün")
    ya da hata (yer tutucu kalıbın anlamı gibi denetlenir; geçersizken
    onay kapalı) yazar. Boş bırakılıp çıkılırsa parça Kalıba Uyar'a döner.

  Satırlar: kendi anlamı olanlar önce, sonra çok geçen önce. Adaylar
  `_kosul_adaylari`: kalıbın geçtiği adlardaki harf parçaları ([parça,
  kolon sayısı, örnek değer, örnekler]; en çok 300 parça, örnek kolonlar
  yalnız ilk 60 parçada). Hafızadan gelen ama adlarda bu kalıpla geçmeyen
  parça da listede durur (kolon 0, "Bu parça bu kalıpla birlikte adlarda
  geçmiyor."). Tablo ilk 50 satırı gösterir, gerisi aramayla bulunur.

  i balonunda parçanın ve kalıbın birlikte geçtiği en çok 3 kolon
  (`_kosul_ornekleri`: önce sözlük açıklaması olan ve kalıp değeri farklı
  olanlar), her birinin açıklaması ve o kolonun dönemi (kendi anlamı
  varsa onunla, yoksa kalıbın anlamıyla) yazar. Düğme, adaylar ve koşul
  yoksa gizlidir.

  **Öneriler** (`donem_kosul_onerisi`, `/donem_kosul_oneri`;
  `llm.donem_kosul_denetle`, `SISTEM_DONEM_KOSUL_DENETIM`). Önce koşul
  eklemek gerekmez. Bütün açıklamalarla karşılaştırılan, kalıbın
  **kaydedilmiş anlamıdır** (`KAYIT_ANLAM`):
  - hafızadan gelen satırda hafızadaki anlam;
  - «Kaydet»te kaydedilen anlam;
  - «Kaydı Geri Al»da önceki kayıt (yoksa silinir).

  Kutudaki kaydedilmemiş yazı kullanılmaz; kutu kaydedilenden farklıysa
  panel "Öneriler kaydedilmiş anlama göre: «…»" diye yazar. Kaydedilmiş
  anlamı olmayan satırda öneri istenmez, panel "önce satırı «Kaydet» ile
  kaydedin" der. **Koşulları Düzenle paneli açılınca başlar**; panel hiç
  açılmayan kalıp için istenmez. Kaydedilmiş anlam değişince (Kaydet,
  Kaydı Geri Al) panel açıksa yeniden istenir; kapalıysa eski öneri
  düşer, panel açılınca istenir.
  1. Kalıbın geçtiği ve sözlükte açıklaması olan BÜTÜN kolonlar (örneklem
     yok; kalıp adda daha geniş bir kalıbın içindeyse o kolon sayılmaz)
     25'lik paketlerle (aynı anda 4) dil modeline gider. Her kolon için
     açıklama kalıbın genel anlamıyla aynı dönemi mi anlatıyor: uyumlu,
     uyumsuz ya da belirsiz. Uyumsuzsa doğru dönem anlamı yer tutucuyla
     istenir.
  2. **Kod doğrular ve parçaya bağlar** (`_kosul_denetim_grupla`):
     - Kolonun önerdiği anlam rakamsız olmalı ve yer tutucuları kalıba
       uymalı; doldurulunca sayıları açıklamada aynı sırayla geçmeli.
     - Bir parça için öneri ancak o parçanın geçtiği kontrol edilmiş
       kolonlardan hiçbiri uyumlu değilse çıkar.
     - Anlam, o kolonlarda en çok önerilen anlamdır ve parçanın bütün
       uyumsuz kolonlarının açıklamasıyla sayı sırasıyla tutmalıdır.
     - Aynı kolon kümesini kapsayan parçalardan biri gösterilir (ötekiler
       "Aynı kolonlarda … de geçiyor" diye yazılır). Başka bir önerinin
       kolonlarının alt kümesi olan parça gösterilmez.
     - Hiçbir parçaya bağlanamayan uyumsuz kolonlar ayrıca sayılır (ilk
       10'u i balonunda; kullanıcı elle baksın).
  3. Panelde durum satırı: hazırlanırken "biten / toplam kolon"; bitince
     kaç kolonun karşılaştırıldığı (uyumlu, uyumsuz, belirsiz), kaç parça
     için öneri olduğu ve bağlanamayanlar; hata olursa «Yeniden Dene».
     Düğmenin özetinde (panel bir kez açıldıktan sonra) "· N öneri" ya da
     "· öneriler hazırlanıyor".
  4. Önerili parça, kendi anlamı olanlardan sonra listenin başında durur.
     Alınmamış öneri, anlam hücresinin altında kesik çerçeveli kutuda
     (`kosOneriSatiri`) şunları yazar:
     - "Öneri: adında RATIO geçen kolonlarda bu kalıp «…» demek.";
     - "Neden:" kaç kolonun açıklaması kaydedilmiş anlamla («…»)
       uyuşmuyor, parça toplam kaç kolonda geçiyor, dil modelinin tek
       cümlesi (yer tutucular `donemNedenGoster` ile "[sayı 1]");
     - somut örnek: "Ör. KOLON: açıklaması «…»; öneriyle «…», şimdiki
       anlamla «…»" (öteki dayanak kolonlar i balonunda);
     - «Öneriyi Al».

     **Öneriyi Al:** önerilen yazı Kendi Anlamı olur, durum Kendi Anlamı
     işaretlenir, kutu odaklanır ve imleç yazının sonunda durur (yazı
     seçili gelmez; yazmaya başlamak öneriyi silmez). Kutunun altında
     "Öneri alındı. Yukarıdaki kutuda yazıyı istediğiniz gibi
     değiştirebilirsiniz." yazar. Kutudaki yazı öneriden farklılaşınca
     "Önerilen yazı: «…»" ve **«Tekrar Öner»** çıkar; basınca kutu
     önerilen yazıya döner. Hiçbir öneri kendiliğinden uygulanmaz.

  Sonuç bellekte, (kalıp, anlam, kontrol edilen kolonlar ve açıklamaları)
  imzasıyla tutulur; aynı istek dil modeline yeniden gitmez. Hata kalır,
  yalnız «Yeniden Dene» ile yeniden başlar. Webapp yeniden başlayınca
  bellek boşalır, öneriler yeniden hazırlanır. Karar ve satır `kosullu`
  ({PARÇA: anlam}, içeride yer tutuculu); satırın kayıt imzasına girer.
  Onayda `durum["donem_kosul"]` ve hafızaya (dosyada kalıp kaydında
  `kosullu_anlamlar`; boş bırakılan kalkar; kalıp hafızadan silinince
  o da silinir). Kolon Kartları'nda (`_aciklama_girdileri`) adında koşul
  parçası geçen kolonun kartı ve dil modeline giden dönem satırı koşullu
  anlamla kurulur (değerin kendi anlamı varsa o önce); kart değişince o
  kolonlar yeniden yazılır. Birden çok koşul tutarsa parça adına göre
  ilki.
- **Sayı ekle düğmeleri** (`donemSayiDugmeleri`): 01.2.4.1'de kalıbın
  anlam kutusunun ve Koşulları Düzenle'de her kendi anlamı kutusunun altında "Sayı ekle:
  [sayı 1] [sayı 2]" (tek sayılı kalıpta [sayı]). Basınca imlecin olduğu
  yere eklenir (kutu odakta değilse sona), önüne ve arkasına gerekirse
  boşluk konur; düğme odağı kutudan almaz. Elle satırda kalıp değişince
  düğmeler yenilenir (`dgCiz`). 01.2.4.4 Dönem Yazılışları'nda da her
  "Yeni Adda" kutusunun altında var; orada boşluksuz eklenir (`bitisik`:
  BTWN_[sayı 1]D_[sayı 2]D). Adlar kutudan çıkınca yeniden kurulur;
  düğmeyle yapılan değişiklik "change" doğurmadığı için kutu değişince
  işaretlenir, çıkışta (`blur`) yazılış geçerliyse önizleme istenir.
- **Yer tutucu harfe bitişikse:** "<N>gün" (ekranda "[sayı 1]gün") da yer
  tutucudur (`donem._YT_ADAY`, `DONEM_YT_ADAY`); harf sınırı yalnız çıplak
  N / NN yazımında aranır. Önceden köşeli biçim harfe bitişince içindeki
  N tek başına yakalanıyor, örnek "son <3>gün" çıkıyordu.
- **Çok sayılı kalıpta numaralı [sayı]:** kalıpta birden çok sayı varsa
  ekranda en baştan numaralı yazılır: kalıp "[sayı 1]D_[sayı 2]D"
  (`donemSayiGoster`; tam basamaklıda "[2 haneli sayı 1]"; aile
  yazılışları ayrı ayrı), anlamda düz yer tutucular sırayla "[sayı 1]",
  "[sayı 2]" (`donemAnlamGoster`), yeni adda yazılışta da
  (`donemAdGoster`, 01.2.4.4 Dönem Yazılışları), Kolon Kartları'nda aile
  adlarında (`ackAileAdi`: TXN_[sayı 1]D_[sayı 2]D_RATIO) ve sunucu
  mesajlarında (`akis_faz01._donem_kalip_gorunur`). Tek sayılı kalıpta
  "[sayı]" kalır. İçeride değişiklik yok: numaralar 1, 2, ... sırayla ve
  birer kez geçiyorsa düz yer tutucuya döner (`donemDuzYerTutucu`;
  `donemAnlamIc`, `donemAdIc`), hafızadaki kayıt aynı kalır, satır
  düzenlenmiş sayılmaz. Yer tutucu uyarısında kullanılabilenler ekrandaki
  gibi yazılır ([sayı 1], [sayı 2]; içerideki N, NN yazılmaz).
- **Yeni adda yazılış 01.2.4.1'de değil:** kalıbın yeni addaki yazılışı
  01.2.4.4 Kolon Adları'nda "Dönem Yazılışları" panelinde verilir (adlar
  orada kurulur; 01.2.4.1'de ad değiştiriyormuş gibi görünen kutu yok).
  01.2.4.1 kararı, Kaydet ve Kaydı Geri Al hafızadaki yazılışa (`donem_ad`)
  dokunmaz; eski kararlardaki `ad_yazilis` yok sayılır.
- **Dönem anlam türleri (birimli kalıplar, `fe_agent/donem_tur.py`):**
  sayı + zaman birimi kalıplarının (`<N>D`, `D<N>`, `<N>_D`, `D_<N>`;
  `donem.aile_adi` dolu olanlar) anlamı kolondan kolona değişir. 3D tek
  başına belirsizdir: geçmişe mi geleceğe mi (ya da ikisine mi) bakar,
  aralığın tamamını mı yoksa yalnız uçtaki günü mü kapsar, yoksa takvimde
  bir yeri mi gösterir (yılın 3. ayı)? Her tür bunu iki eksenle
  kesinleştirir: **yön** (geçmiş, gelecek, iki yönlü, takvim, takvimden
  bugüne, yönsüz)
  ve **biçim** (pencere: aralığın tamamı; nokta: yalnız uçtaki gün;
  yönsüzde uzunluk). Sabit türler (3D için; bugün referans tarihidir,
  pencereye dahil değildir):

  | Tür | Yön | Biçim | Anlam | Kapsam | Varsayılan yazılış |
  |---|---|---|---|---|---|
  | Son | geçmiş | pencere | son 3 gün | bugünden önceki 1., 2., 3. gün | L3D |
  | Önce | geçmiş | nokta | 3 gün önce | yalnız 3 gün öncesi | B3D |
  | Sonraki | gelecek | pencere | sonraki 3 gün | bugünden sonraki 1., 2., 3. gün | N3D |
  | Sonra | gelecek | nokta | 3 gün sonra | yalnız 3 gün sonrası | A3D |
  | Çevre | iki yönlü | pencere | 3 gün öncesi ve sonrası | 3 gün öncesinden 3 gün sonrasına | PM3D |
  | Takvim | takvim | nokta | ayın 3. günü (3M: yılın 3. ayı) | bugünden bağımsız; yalnız ayın 3. günü | C3D |
  | Beri | takvimden bugüne | pencere | ayın 3. gününden beri (Y2023: 2023 yılından beri) | ayın 3. gününden bugüne (Y2023: 1 Ocak 2023 tarihinden bugüne) | S3D |
  | Süre | yönsüz | uzunluk | 3 gün | tarih aralığı değil, bir sürenin uzunluğu | aynen |

  Kapsam metni `kapsam_metni` (sunucu) ve `kapsamYaz` (ekran) ile aynı
  kurulur; 3'e kadar günler tek tek, büyük sayıda "1. ile 30. gün arası".
  Takvim anlamı birimden (`takvim_anlami`, ekranda `takvimAnlami`): gün →
  ayın N. günü, hafta → yılın N. haftası, ay → yılın N. ayı, çeyrek →
  yılın N. çeyreği, saat → günün N. saati, dakika → saatin N. dakikası,
  yıl → N yılı. **Yılda takvim yalnız dört haneli takvim yılıdır**
  (`takvim_gecerli`, `TAKVIM_YIL_EN_AZ` 1000): Y2023 → "2023 yılı",
  kapsam "bugünden bağımsız; yalnız 2023 yılı (1 Ocak ile 31 Aralık
  arası)"; tanımdan "2023 yılında", "2023 yılı", "2023 senesinde",
  "2023'te", "2023'teki", "2023'ten", "2023de" okunur; "2023'ten beri,
  itibaren, bu yana" **Beri** türüdür; "2023'ten sonra, önce" belirsiz
  kalır.
  Y3 gibi küçük
  sayıda Takvim seçeneği çıkmaz (01.2.4.3 seçenekleri, dil modelinin
  takvim işareti geçersiz sayılır); "ilişkinin 3. yılı" takvim sayılmaz.
  Beri anlamı `beri_anlami` (ekranda `beriAnlami`), kapsam takvimdeki
  yerin başından bugüne. Takvim ve Beri yönlü türler `TAKVIM_YONLERI`;
  yıl biriminde ikisi de dört haneli yıl ister. Kullanıcı türünde
  Takvimden bugüne yönünde biçim sabit (pencere; `sabit_bicim`), seçim
  kutusu kapalı. Kullanıcı türünde Takvim yönü de seçilebilir; pencere
  biçiminde kapsam "bugünden bağımsız; ayın 1. ile N. günü arası".
  Kalıbın anlamı takvim olarak gelirse ("yılın <N>. ayı", dil modelinden
  ya da eski hafızadan) birime döner ("<N> ay", `birim_anlami`); M<N>
  kalıbının yazılışı birimli olmasın diye C_M<N>.
  Önek bitişince yazılış yine birimli kalıp olursa (D<N> → LD<N>) alt
  çizgiyle ayrılır (L_D<N>); elle yazılan yazılış birimli kalıpsa
  (sonraki çalışmada yine belirsiz olur) hata verir
  (`yazilis_birimli_hatasi`).
  - **01.2.4.1:** kalıbın anlamı birimdir ("[sayı] gün"; anlamdaki son,
    önce, sonraki, önümüzdeki, öncesi ve sonrası, kadar, boyunca gibi
    sözcükler atılır, `birim_anlami`). Birimli satırda kalıp düzeyindeki
    zaman türü seçimi (Pencere, Zaman Noktası) yoktur; "Zaman türü kolona
    göre" yazar, özetteki tür sayımında ve Değişken Listesi'nin dönem
    bölümünde "türü kolona göre" diye geçer.
    Altında **Anlam türleri** tablosu: Tür, Anlam, Kapsam, Kolon. "Tür
    Ekle" ile kullanıcı tür ekler: ad, anlam ([sayı] olmalı), Yön ve Biçim
    (yönsüzde biçim seçilmez); seçince kapsam önizlenir, eksikse hata
    yazar (formdakiler silinmez). Önceki sürümde eklenip yönü ya da biçimi
    olmayan türde satırda iki seçim kutusu çıkar; seçilmeden onay
    sunucuda hata verir (`_ozel_tur_temizle`). Her türün kaç kolonda
    geçtiğini kod bütün tanımlarda sayar (`_donem_tur_sayimi`, örnekleme
    yok; i balonunda örnek kolonlar).
  - **Tanımdan tür (kod, `metinden_tur`):**
    son: "son 3 gün", "geçmiş 3 gün", "geçen 3 gün", "önceki 3 gün",
    "3 gün öncesine kadar", "3 yıldan beri", "3 aydan bu yana", "3 yıldır", "3 aydır işlem
    yapmayan", cümle sonunda da ("Kredi 36 aydır."); önünde vade ya da
    süre olan ("Vadesi 36 aydır.") sayılmaz; önce: "3 gün önce", "3 gün önceki",
    "3 gün öncesi"; sonraki: "sonraki 3 gün", "önümüzdeki 3 gün",
    "gelecek 3 gün", "3 gün sonrasına kadar"; sonra: "3 gün sonra",
    "3 gün sonraki", "3 gün sonrası"; çevre: "3 gün öncesi ve sonrası",
    "3 gün önce ve sonra", "±3 gün"; takvim: sıra sayısı ve birim
    ("yılın 3. ayı", "ayın 15. günü", "3. ay", "3'üncü ay", "üçüncü ay";
    bulunan yer metinden çıkarılır ki "geçen yılın 3. ayı"ndaki "geçen"
    yön sayılmasın); beri: takvimdeki yer + ayrılma eki + beri, itibaren,
    bu yana ("2023'ten beri", "2023 yılından itibaren", "yılın 3. ayından
    bu yana", "ayın 15. gününden beri"; takvimden önce bakılır);
    süre: sayıdan önce "süre" sözcüğü
    ("vade süresi 3 gün"). Yön söylemeyen "3 gün boyunca", "3 günlük",
    "3 gün içinde" belirsizdir, tahminle türe atanmaz. Aynı sayı bir yerde
    türlü bir yerde türsüz geçerse türlü olan; iki farklı tür ya da hiç
    tür yoksa belirsiz.
  - **01.2.4.3:** her kolonda dönemin türü bu sırayla belirlenir
    (`_donem_turu_coz`): kullanıcının seçimi > onaylı açıklamadaki ifade
    (kod) > dil modelinin `donem_turu` alanı > belirsiz. Dil modeli
    kuralı (`SISTEM_ACIKLAMA_DUZEN` "DÖNEM YÖNÜ") altı türü kapsamlarıyla
    yazar; hem yön hem kapsam kaynakta açık değilse "belirsiz" der ve
    açıklamaya yön eklemez. Parça metninde birimli kalıbın zaman türü
    etiketi (zaman penceresi) yazılmaz; seçenekler "son = son 30 gün
    [bugünden önceki 1. ile 30. gün arası]" biçiminde gider. Satırda
    "Dönem: 30D bu kolonda «son 30 gün» (bugünden önceki 1. ile 30. gün
    arası) · Açıklamadan · Değiştir". Belirsiz kolon Cevapsız Soru
    aşamasına girer; sarı kutuda her seçenek bir kart (anlam ve altında
    kapsam) ve "Ailenin dönemi belirsiz öbür kolonlarına da uygula".
    Seçim `/aciklama_islem` `islem: "donem_tur"` ile gider
    (`aciklama_donem_turu`); kolon (ve isteğe göre ailenin dönemi belirsiz,
    aynı yerde aynı kalıbı taşıyan kolonları) "Adındaki 30D bu kolonda
    «son 30 gün» anlamında (bugünden önceki 1. ile 30. gün arası)"
    notuyla yeniden düzenlenir. Kartın Zaman alanı türlü yazılır. Onay
    kaydında `donem_turleri` tutulur. Parça metni değiştiği için açıklama
    imzası değişir: önceki çalışmaların kolonları bir kez yeniden
    düzenlenir.
  - **01.2.4.4 Dönem Yazılışları:** birimli kalıp için kalıp × tür
    satırları (yalnız en az bir kolonda geçen türler; anahtar
    `kalip|tur`); "Anlam" sütununda tür adı, anlamı ve kapsamı. Aynı
    yazılış iki türe verilemez (`yazilis_cakismasi`; hata yalnız çakışan
    türün satırında, onayı durdurur). Belirsiz satırı salt okunur: o
    kolonların adında dönem kısmı aynen kalır. Her kolon kendi türünün
    yazılışıyla adlanır (`_kolon_yazilislari`): TXN_OUT_AMT_30D →
    TXN_OUT_AMT_L30D, LOAN_DUE_AMT_30D (30 gün sonra) → LOAN_DUE_AMT_A30D,
    BAL_30D (30 gün önceki) → BAL_B30D, önümüzdeki 30 gün → N30D, 3 gün
    öncesi ve sonrası → PM3D.
  - **Hafıza:** kalıbın anlamı birim; türler `anlam_turleri` alanında
    (`{tur: {ad, anlam, yeni_adda, yon, bicim}}`;
    `kisaltma.donem_anlam_turleri_kaydet`, `None` türü siler). Bir
    yazılış bir kalıpta yalnız tek türe bağlanır: 01.2.4.4 onayında başka
    türe verilen yazılış eski türünden kalkar. Yeni yazılış (L<N>D) kendi
    kalıbı olarak kesin anlamıyla da yazılır (`_donem_tur_yazilis_hafizaya`;
    zaman türü biçimden: nokta → nokta, uzunluk → ölçü, öbürü pencere);
    yazılış başka türden taşındıysa kalıbın eski anlamı da değişir.
    Sonraki çalışmada L30D kesin "son 30 gün", yalın 30D belirsizdir;
    01.2.3 bu yüzden L30D'yi kesin, 30D'yi dikkat bağlamı olarak verir.
    Eski tek anlamlı kayıt (kalıp düzeyindeki `donem_ad`) eski anlamındaki
    yön ifadesinin türüne taşınır (`kalip_turleri`). Kaldırılan kullanıcı
    türü hafızadan da silinir.
  - **Önceki sürümden göç (N harfi):** önceki sürümde "sonra" türünün
    yazılışı N idi ve o tür hem "3 gün sonra" hem "önümüzdeki 3 gün" için
    kullanılıyordu. Biçim alanı olmayan "sonra" kaydındaki N yazılışı
    kullanılmaz (`eski_sonra_mi`); 01.2.4.1 onayında bu yazılış türden
    kalkar ve hafızaya kendi kalıbı olarak yazılmış N<N>D ("<N> gün
    sonra") silinir. Sonraki onayda sonraki N, sonra A yazılışını alır.
  - **Kapsam dışı:** iki parçalı kalıplar (`<N>D_<N>D`), harf + sayı +
    harf kalıpları (L<N>D) ve saat aralıkları kendi anlamını taşır, bu
    kurala girmez.
- **İki parçalı zaman kalıbı:** yan yana iki sayılı dönem parçası
  (3D_6D) Tüm Parçalar'da ikili olarak da yer alır (grubu `<N>D_<N>D`);
  "Kalıplara Al" ile tek satır olur (ör. anlamı "N ile N gün arası", yeni
  adda BTWN_[sayı]D_[sayı]D).
- **Anlamın kaynağı (dil modeli kuralları, `llm._DONEM_ANLAM_KURALLARI`):**
  önce ad, sonra tanımlar. Anlam parçanın yapısından kurulur (D gün, W
  hafta, M ay, Q çeyrek, Y yıl, H saat; sözcük kısaltmaları harflerinden).
  Sözlük tanımları kesin değil, kanıttır: kalıp başına en çok 10 örnek
  tanım (`donem.ORNEK_ADET`) gider; model her tanımın anlamıyla uyuşup
  uyuşmadığını sayar (`kanit`: bakılan, uyan). Adda karşılığı olmayan
  bilgi (ortalama, toplam) anlama yazılmaz, nota yazılır. **Sayı ve zaman
  birimi parçasında** (30D, 3M, D30, 3_M) anlam yalnız birimdir ("N gün");
  son, önce, sonraki, boyunca gibi yön ve kapsam sözcükleri anlama da nota
  da yazılmaz, takvim sırası ("yılın N. ayı") da yazılmaz, bunun için soru
  sorulmaz, tür "pencere" yazılır (yön, kapsam ve takvim kolon
  kartlarında belirlenir; bkz. "Dönem anlam türleri"). Ad
  ile tanımların çoğu çelişirse adın yapısı geçer, çelişki `celiski`de
  yazar. Diğer sayılı parçalarda aralık mı (pencere) an mı (nokta) olduğu
  tanımların çoğundan çıkar; belli değilse soru iki seçeneği de yazar.
  Anlam tür adını tekrar etmez ("N gün", "N gün zaman penceresi" değil).
  Kurallar değişince `donem.ISTEM_SURUMU` artar (şimdi 12) ve kalıplar
  dil modeline bir kez yeniden yorumlatılır.
- **Arka plan işi (`donem.baslat`):** yorum `YORUM_PARCA` (6) kalıplık
  parçalara bölünür; en çok
  `ES_ZAMANLI` (4) çağrı aynı anda çalışır, her parçanın sonucu gelince
  yazılır.
- **Kolon Kartları'na giden dönem parçası** (`_donem_parca_metni`):
  değerin kendi anlamı ya da kalıbın anlamı, yer tutucu değerin sayısıyla
  doldurulmuş olarak ve yanında türü: "3_M: son 3 ay (zaman penceresi)",
  "MONTH: ay (zaman birimi)". Kalıp adı ve yer tutucu (`<N>`, `N`) dil
  modeline gitmez; sözlüğe yazılan açıklama sayıyla yazılır.
  `donem.ISTEM_SURUMU` 7: önbellekteki eski yorumlar yeniden alınır.
  Dil modeli "dönem değil" dediği kalıp için nedenini "not"a tek
  cümleyle yazar (Adaylar'da görünür).
- **Yan yana iki dönem parçası (aday, `tur` "ikili"; `donem.kaliplar`):**
  bir kolon adında iki dönem parçası yan yana geçiyorsa (3D_6D, 7D_14D,
  7D_X2) ikisi birlikte tek kalıp olarak önerilir (`<N>D_<N>D`,
  `<N>D_X<N>`); dil modeli yorumlar ama kendiliğinden tabloya girmez,
  Adaylar'da (Orta) durur; kullanıcı «Tabloya Al» derse girer.
  Hafızada aynı kalıp varsa "hafiza" türüyle gelir ve önerilmez.
- **Değer örnekleri:** "Adlarda Geçen" sütunundaki her değer çipinde
  "i": o değerin geçtiği ilk üç kolon ve sözlük tanımı
  (`kaliplar` `deger_ornek`, satırda `degerler[].ornek`; `DEGER_ORNEK_ADET`).
- **Tüm Parçalar'da iki parçalı değerin parçaları:** tablodaki bir
  kalıbın iki parçalı değerinin içindeki parça (H00_06'daki H00)
  "Kalıp değerinin parçası: H00_06 (H[sayı]_[sayı])" yazar, "Kalıplarda"
  sayılır, düğmesi yoktur (değer Kalıplar'da yönetilir). Adaylardaki
  değerin parçaları "Adaylarda" sayılır.
- **Tabloya giren kalıplar:** hafızadan gelenler ve dil modelinin
  zaman bilgisi olduğunu bulduğu parçalar Kalıplar'a girer; yalnız
  ikililer içinde geçse de (MONTH). Adaylar'a (Orta) düşenler: dil modelinin
  sorusu olanlar, kanıtı zayıf olanlar (en az 2 örnek tanıma bakıp
  uyuşanlar %60'tan az, `DONEM_KANIT_ESIGI`; nedeni "Örnek tanımlardan
  yalnız 1 / 5 tanesi bu anlamla uyuşuyor"), dil modelinin bakmadığı ya
  da İptal ile yorumlanmayan kalıplar ve hafıza ile modelden gelmeyen
  uyarılı parçalar. Dil modelinin dönem değil dediği kalıplar da
  Adaylar'da (Düşük) durur.
- **01.2.4.1 Dönem Bilgisi, değerler:** sayı yer tutucusu olan kalıpta
  (`<N>D`, `H<NN>_<NN>`) Anlam hücresinde kalıbın anlamının altında bir
  örnek ("Örnek: 30D → 30 gün boyunca") ve "Değerleri Düzenle" bağlantısı
  (yanında özet: "6 değer · 1 kendi anlamı · 1 dönem değil") var.
  Bağlantı, grup satırının hemen altında tablo genişliğinde değer panelini
  açar: başlık ve tek satır ipucu, sonra DEĞER / KOLON / ANLAM / DURUM
  tablosu (kartın `dg-tablo` düzeni).
  - **Durum** her değerde bölmeli düğmeyle seçilir (Görünüm anahtarıyla
    aynı dil: mürekkep çerçeve, seçili bölme ters baskı, `.dg-segment`):
    - Kalıba Uyar: anlam kalıbın anlamından, yer tutucunun yerine değerin
      sayısı konarak gelir (`donem.deger_anlami`, app.js
      `donemDegerAnlami`; aynı türdeki yer tutucular kalıptaki sırayla
      eşlenir). Kalıp değişince değişir.
    - Kendi Anlamı: değere özel anlam (360D: son 1 yıl); kalıp değişse de
      kalır. Yer tutucu içeremez (onay durur).
    - Dönem Değil: değer gruba yanlış girmiş; dönem sayılmaz. Grupta dönem
      olarak en az bir değer kalır (bütün değerler dönem değilse kalıp Çıkar
      ile çıkarılır).
  - **Düzenleme yalnız Kendi Anlamı'nda:** Kalıba Uyar satırında anlam
    düz metin olarak görünür ve yazılamaz (kalıbın anlamı satırın anlam
    kutusundan değişir). Bir değere özel anlam yazmak için önce o satırda
    Kendi Anlamı'na basılır; kutu açılır, odaklanır ve yazılan yalnız o
    değerde kalır, öbür değerler ve kalıbın anlamı değişmez. Kendi anlamı
    boşaltılıp kutudan çıkılırsa değer Kalıba Uyar'a döner. Kalıbın
    anlamıyla aynı kalan kendi anlamı onayda saklanmaz.
  - Adlarda Geçen çipleri durumu gösterir: kendi anlamı yeşil çerçeve,
    dönem değil kesik çerçeve ve üstü çizili.
  - **Kayıt:** kendi anlamları `durum["donem_deger_anlam"]` ({kalıp:
    {değer: anlam}}), dönem olmayanlar `durum["donem_ayrilan"]` ({kalıp:
    [değer]}) ve kararın `ayrilan` alanı ({değer: {anlam, cikar}});
    kısaltma hafızasında `donem_deger` ve `donem_ayrilan` (sonraki
    çalışmalarda aynı kalıbın değerleri bu durumla gelir; kalıp hafızadan
    silinince bunlar da silinir). Kalıbın anlamıyla aynı kalan kendi
    anlamı saklanmaz. Yalnız kolon adlarında geçen değerler kabul edilir.
    Onay mesajı kendi anlamı ve dönem olmayan değer sayısını yazar.
  - **Kolon Kartları'na:** kendi anlamı olan değer o anlamla gider
    ("360D: son 1 yıl (zaman penceresi)"), dönem olmayan değer dönem
    parçası sayılmaz (grubun deseni onu kapsamaz, `_AyrilanliDesen`),
    öbürleri kalıbın anlamıyla.
  - Dönem tablosunun penceresi en çok ekran yüksekliğinin %72'si.
- **01.2.4.3 Kolon Kartları'nın kapsamı:** dil modeline yalnız
  sözlükte zaten tanımı olan ve süreçte kalan kolonlar gider. Girmeyenler:
  01.2.3'te tanımı eklenen kolonlar (kullanıcı yazdı ya da önerisini
  onayladı; `durum["_tanim_kararlari"]` "ekle"), 01.2.3.1'de "kalsın"
  denenler (tanımları boş kalır) ve süreç dışı kolonlar. Bunlar kartta
  da listelenmez; AMP_SOZLUK'e tanımları olduğu gibi yazılır. Kartın
  "Sütunlar" bilgisinde bu yazar.
- **01.2.4.2 Ad Parçaları** (`parca.py`, `akis_faz01._parca_alani`,
  `parca_plan`, `parca_uygula`):
  - **Parçalar** (`parca.parcalar`): rol kolonları ve süreç dışı
    kolonlar hariç bütün kolon adlarının parçaları. Burada olmayanlar
    (`parca.zaman_konumlari`): 01.2.4.1'de onaylanan kalıplara uyanlar
    (tek parça ya da yan yana iki parça: H00_06, 3_M, 14D_28D; gruptan
    "dönem değil" diye ayrılan değer kalıba uymaz) ve yalnız rakamdan
    oluşanlar. Dönem diye alınmayan sayılı parça (X2, çıkarılan 30D)
    burada anlam ve türüyle yorumlanır; kolon kartına ve yeni ada da
    buradan girer. Parça başına
    kaç kolonda geçtiği, tanımsız kolon sayısı, en sık yanında duran 3
    parça ve en çok 10 örnek (ad, tanım; listenin başından sonuna eşit
    aralıkla, rastgele değil).
  - **Anlam** (`llm.parca_yorumla`, istem `SISTEM_PARCA`, rol `parca`:
    düşünen model önce): önce parçanın yazılışı ve yaygın kısaltma
    bilgisi, sözlük tanımları kanıt (oylama, `kanit`); `celiski`, `soru`,
    `not`; tür (12): konu, yön, nitelik, ölçü, istatistik,
    karşılaştırma, pencere, nokta, zaman birimi, geçen süre, birim,
    diğer. Arka planda 12 parçalık çağrılar, en çok 4 aynı anda; İptal
    (`/parca_iptal`) gelenleri tutar. Cevap `{"parcalar": [...]}`:
    `Orkestra.json_cagir(..., anahtar="parcalar")` ile okunur (öbür
    işler `kolonlar`); istem sürümü `parca.ISTEM_SURUMU` 2. Satırda
    önerinin kaynağı (dil modeli, kanıt sayısı, hafıza) yazılmaz; anlamın
    üstünde yalnız durum (Düzenlendi, Kontrol edin, Anlamı siz yazın,
    yorumluyor).
  - **Hafıza dosyasının biçimi** (`kisaltma._diske`, `_diskten`,
    `_dosya_metni`): elle okunup düzeltilebilsin diye her dönem kalıbı ve
    her ad parçası tek kayıtta: `ad_standardi` (yer sırası),
    `donem_kaliplari` {kalıp: {anlam, tur, yeni_adda, deger_anlamlari,
    haric_ikililer, gruptan_ayrilan {değer: {anlam, donem_degil}},
    ayri_yazilis, degerlerine_ayrildi}}, `ad_parcalari` {PARÇA: {anlam, tur, standart}}
    (standart yazılmazsa parçanın kendisi), `ayni_parcalar` ve
    `farkli_parcalar` (her metin bir çift: "ADT, CNT" ADT ile CNT aynı;
    çiftler birbirinden bağımsız). Açıklama ve sürüm alanı yok; yeni
    biçim bu anahtarlardan biri varsa tanınır. Boş alan yazılmaz; metin
    listeleri ve kısa kayıtlar tek satırda. Kod içeride eski biçimle
    çalışır: okurken `_diskten`, yazarken `_diske` çevirir (bütün
    yazmalar `_dosya_yaz`'dan). Eski biçimdeki dosya okunur, ilk yazmada
    yeni biçime geçer; tanınmayan anahtar korunur.
  - **Hafıza** (iç biçim: `parcalar` {PARÇA: {anlam, tür,
    standart}} ve `parca_esler` {"A|B": "ayni"/"farkli"}; eski
    `kisaltmalar`, `degisimler`, `turler` ve rakamsız `donem` kayıtları
    da öneri olarak okunur): hafızada olan parça dil modeline gitmez,
    "Hafızadan" önerisiyle gelir, değiştirilebilir.
  - **Kart:** özet satırı ve "i"; iki sekme. Parçalar: arama, süzgeç
    (Tümü, Onaylanmadı, Kontrol Edin, Hafızadan, Düzenlendi, Eksik ya da
    Hatalı), "Görünenleri Onayla", 100'lük sayfalar; tablo PARÇA (kolon
    sayısı, yanındakiler, "Örnekler" satırın altında açılır,
    `/parca_ornek`) / ANLAM (üstünde durum etiketi) / TÜR (açıklaması
    altında) / STANDART / ONAY. Yazım Sorunları: kodun bulduğu yakın
    yazılışlar (sessiz harf iskeleti aynı, tek harf farkı, biri
    ötekinin başı) ve önerilen anlamı aynı çıkan parçalar; Aynı / Farklı
    ve Onay. **Ek türü** (`ek`): tek başına bilgi taşımayan, arkasındaki
    parçaya bağlanan ek (PER, BY). Anlamda bir kez [parça] yazılır, o
    parçanın yerini tutar: PER "[parça]lık", BY "[parça] tarafından"
    (`parca.ek_hatasi`; başka türün anlamında [parça] olamaz). Kolon
    kartında ek kendi alanını almaz, arkasındaki parçanın anlamıyla
    birleşip onun alanına girer (`parca.ek_uygula`; bitişik ekin ünlüsü ve
    baştaki d/t son sözcüğe uyar: gün → günlük, ay → aylık, saat → saatlik,
    son 30 gün → son 30 günlük; TXN_BY_CUST: nitelik "müşteri tarafından").
    Yeni kolon adında ek arkasındaki birime yapışır ve onun yerini alır
    (`parca._ekleri_bagla`: TXN_CNT_PER_DAY_AVG → TXN_CNT_AVG_PER_DAY);
    sondaki ek Diğer. Dil modeli de Ek önerebilir (`parca.ISTEM_SURUMU` 3).
    Tür açıklamaları (`parca.TURLER`, dil modeli istemleri aynı metni
    kullanır): Nitelik "ölçümü daraltan alt küme ya da özellik (kanal,
    ürün, taraf, yüksek ya da düşük tutarlı)"; Diğer "bayrak (FLAG, IND) ya
    da hiçbir türe girmeyen" (HIGH ve LOW gibi düzey sözcükleri Diğer'e
    itilmesin; `parca.ISTEM_SURUMU` 4).
    **Dil modelinin kural dışı cevabı** (`llm.parca_kural_disi`): türü
    Ek olup anlamında bir kez [parça] ve ek olmayan (BY "tarafından") ya
    da anlamı parçanın kendisi olan (NO "no", PER "per") parçalar bir kez,
    yalnız onlarla ve "ÖNCEKİ CEVABIN / DÜZELTİLECEK" satırlarıyla yeniden
    sorulur. İkinci cevapta da anlamı parçanın kendisi kalırsa kabul edilir
    (parça Türkçe bir sözcük olabilir: KREDI, LIMIT) ve satıra "Anlam
    parçanın kendisi; Türkçe karşılığı varsa yazın." notu düşer (onayı
    durdurmaz). Ek biçimi yine bozuksa ekrandaki onayı durduran hata
    görünür. İstemdeki BY örneği "[parça] bazında ya da [parça]
    tarafından, örnek tanımlara bakarak" oldu (`parca.ISTEM_SURUMU` 5).
    **Tür arka planda** (01.2.4.2'de tür sütunu ve onaydaki tür
    değerlendirmesi kaldırıldı; `/parca_tur_degerlendir` yok): ekranda
    yalnız Parça, Anlam, Standart, Onay. Satırın türü dil modelinin ya da
    hafızanın türüdür. Anlamda [parça] varsa tür Ek'tir; Ek önerilen
    satırın anlamı [parça] olmadan düzenlenirse tür Diğer olur (asıl tür
    01.2.4.4 son kontrolünde düzeltilir). Ek önerilip anlamı [parça]
    içermeyen satırda onayı durduran uyarı ("Anlamı [parça] ile yazın ...
    Ek değilse anlamı kendi sözcüğüyle düzeltin"). Sunucuda
    (`_parca_karari_isle`) boş ya da geçersiz tür Diğer, [parça] içeren
    anlam Ek sayılır; "tür seçilmedi" hatası yok.
    Çiftteki her parçanın yanında "i": geçtiği ilk üç kolon ve
    sözlük tanımı (`ESLER_ORNEK`; eşin `ornek` alanı), aynı mı ve hangi
    yazılış kullanılsın diye karşılaştırmak için. "Aynı" denen gruptaki parçalar adlarda seçilen yazılışı ve
    onun satırındaki anlam ile türü alır (satırları kilitli, "TXN ile
    aynı").
  - **Kurallar:** "Kontrol edin" satırları (soru, çelişki ya da örnek
    tanımların %60'ından azı uyuşuyor) toplu onaylanmaz. Onaylı satırda
    bir şey değişince onay kalkar. Standart: parçanın yeni kolon
    adlarında (01.2.4.4) yazılacağı biçim; çoğunlukla parçanın kendisi,
    aynı şeyi anlatan yazılışları tek yazılışta toplamak için değiştirilir
    (TRX yerine TXN). Başlığın "i"sinde açıklaması var; parçadan farklıysa
    kutu sarı (`dg-parca-std-farkli`) ve altında "Adlarda X yerine Y".
    Büyük harfle başlar, büyük harf ve rakam, en çok 12; anlamı farklı iki
    parça aynı standardı alamaz. Bütün parçalar ve çiftler onaylanmadan geçilmez.
  - **Sonuç:** `durum["parca_bilgisi"]` {PARÇA: {anlam, tür, standart}},
    geri dönüş için `parca_karari` ve `parca_esler`; onaylananlar
    hafızaya yazılır.
- **01.2.4.3 Kolon Kartları** (`aciklama_duzen.py`, `akis_faz01`
  `_aciklama_*`):
  - **Kart** kodla kurulur (`_kolon_karti`): onaylı parçaların anlamları
    türlerine göre alanlara (Konu, Yön, Nitelik, Zaman, Ölçü, İstatistik,
    Karşılaştırma, Birim, Diğer); dönem parçası değerin sayısıyla
    ("30 gün boyunca"). Dil modeline PARÇALAR (anlam ve tür) ve KART
    kesin bilgi olarak gider; model tanımla karşılaştırıp tek açık
    açıklama yazar, tanımda olup adda olmayan bilgiyi `ek` (Ek bilgi)
    olarak ayırır, ad ile tanım çelişkisini `ad_notu`'na yazar. Karttaki
    sayılar açıklamada geçmeli (kod denetimi).
  - **Toplu Sorular ve parça cevabı** (`akis_faz01._sorular`,
    `_aciklama_parcalari`): dil modelinin bir parça hakkında sorduğu
    sorular (`parca` alanı) parça başına tek kutuda; farklı sorular ayrı
    satırda, her biri kaç kolondan geldiği ve ilk üç kolonuyla (en çok
    `SORU_GOSTER` = 8 soru, kalanı "ve N farklı soru daha"). Parça adının
    yanında Ad Parçaları'nda onaylanan anlamı ("Onaylı anlamı: oran";
    `_sorular(..., bilgi)` → `anlam`): soru o anlamı değil, anlamın
    yetmediği yeri sorar (ör. hangi dönem hangisine bölünüyor). Kutunun
    altında ne yazılacağı: bütün kolonlarda geçerli bir kural (ör. "adda
    önce gelen dönemin değeri sonrakine bölünür"), dönem ve sayı olmadan;
    kutuda "Cevabınız (bütün RATIO kolonları için geçerli kural)"; tek
    kolona özel bilgi o kolonun «Sizin Düzenlemeniz»inde.
    Cevapta sayı varsa ilk tıklama uyarır ("Cevabınızda sayı var (3, 7)";
    düğme "Yine de Uygula"), ikinci tıklama uygular; cevap değişince uyarı
    kalkar. Kullanıcının cevabı yalnız dil modelinin anlaması
    içindir: o parçanın geçtiği bütün kolonlarda PARÇALAR satırına
    parçanın onaylı anlamının yanında "kullanıcının açıklaması (yalnız
    anlamak için; açıklamaya ve karta kopyalama)" olarak gider; karta ve
    açıklamaya kopyalanmaz, kartta parçanın onaylı anlamı kalır (anlamı
    onaylı değilse kartta o parça yok). Yazar istemi metni kopyalamamasını,
    kolona uyan anlamı kendi cümlesiyle yazmasını söyler. Kutunun altında
    yol gösteren not yazar.
  - **Sıra numaralı yer tutucu** (`donem._YT_ADAY`, `_sirali_sayilar`,
    `deger_anlami`, `yer_tutucu_hatasi`; app.js `donemAnlamIc`,
    `donemAnlamGoster`, `donemDegerAnlami`, `donemYerTutucuHatasi`):
    anlamdaki her "[sayı]" kalıbın sayılarını sırayla alır; aynı sayıyı
    tekrar yazmak için "[sayı 1]", "[sayı 2]" yazılır (içeride `<N#1>`).
    Örnek: `<N>D_X<N>` "son [sayı 1] gün ile ondan önceki [sayı 1] gün" +
    14D_X2 → "son 14 gün ile ondan önceki 14 gün". Kalıpta olmayan sıra
    ("[sayı 3]") hata. Kalıpta birden çok sayı varsa örneğin altında bu
    not yazar; dönem istemi de `<N#k>`yi anlatır.
  - **Hesaplı yer tutucu** (`donem.formul_hatasi`, `formul_hesapla`;
    app.js `donemFormulIc`, `donemFormulHesapla`, `donemFormulGorunur`):
    köşeli parantez içinde sayılarla hesap: "[sayı 1 × sayı 2]", "[sayı 1
    + sayı 1]", "[sayı 1 x 2 - 1]" (toplama, çıkarma, çarpma; çarpma önce).
    İçeride `<N#$1*$2>`. Örnek: `<N>D_X<N>` "son [sayı 1] günden son
    [sayı 1 × sayı 2] gün önceye kadar" + 14D_X2 → "son 14 günden son 28
    gün önceye kadar". Kalıpta olmayan sayı ya da anlaşılmayan hesap hata.
  - **Yeni adda yazılışta da** sıra numaralı ve hesaplı yer tutucu
    (`donem._AD_YT`, `ad_sablonu_hatasi`, `ad_sablonu_doldur`; app.js
    `donemAdIc`, `donemAdGoster`, `donemAdHatasi`, `donemAdDoldur`):
    `<N>D_X<N>` için "L[sayı 1]D_P[sayı 1]D" ile 7D_X2 → L7D_P7D,
    "L[sayı 1]D_L[sayı 1 × sayı 2]D" ile L7D_L14D. Numaralı yer tutucu
    varsa sayı adedi kuralı aranmaz (sıralı [sayı] kalıptakinden çok
    olamaz); yoksa eskisi gibi aynı sayıda olmalı.
  - **Dil modelinin yer tutucu yazımı düzeltilir** (`donem.anlam_duzelt`;
    dil modeli işi ve `donem_anlam_oner` sonucunda): "<NN1>", "<N1>",
    "<N 1>" gibi yazım "<N#1>" olur (kalıpta aynen geçen tam basamaklı
    `<N2>` ise "<N>"); sıra numaraları kalıbın sayılarıyla sırayla ve
    birer kez geçiyorsa düz yer tutucuya çevrilir ("<NN1>:00 ile
    <NN2>:00 arası" → "<NN>:00 ile <NN>:00 arası"). Çevrilemeyen yazım
    yer tutucu hatası olarak görünür. İstem de yalnız N / NN, <N#k> ve
    formülü kullanmasını söyler; `donem.ISTEM_SURUMU` 10.
  - **Hafızadaki anlamın denetimi:** dil modeline hafızadaki anlam bir
    değerle doldurulmuş örneğiyle de gider ("(değerle: 180D_360D -> son
    180 gün önce ile son 360 gün önce arası)"; `hafiza_ornek`); iki
    sayılı kalıpta iki N'yi aynı sayı sanıp yanlış "uyuşmuyor" demesin.
    `donem.ISTEM_SURUMU` 9.
  - **Üç dil modeli çağrısı** (`aciklama_duzen._isle`, `_denetim`): her
    grup (8 kolon) için 1) yazar taslağı yazar (`llm.aciklama_duzenle`,
    rol `aciklama_duzen`); 2) denetçi taslağı kaynaklara göre denetler
    (`llm.aciklama_kontrol`, rol `aciklama_kontrol`, yazardan farklı model
    önce): anlam kaybı, eklenen anlam, karttaki eksik bilgi, anlaşılırlık
    (dizilmiş isimler), gereksiz değişiklik, yazar kurallarına aykırılık;
    cevap: uygun, sorunlar, kendi önerisi; 3) yalnız denetçinin sorun
    bulduğu kolonlarda karar çağrısı (`llm.aciklama_karar`, rol
    `aciklama_karar`, düşünen model önce) taslak, sorunlar ve öneriyi
    kaynaklarla tartıp son açıklamayı yazar (`ilk_aciklama` taslağı
    saklar). Denetçi uygun bulduysa taslak son açıklamadır. Kartta
    satırda "Denetim: uygun bulundu." ya da "Denetim: <sorun>. Son
    açıklama denetimle birlikte yazıldı." (`denetim`; aileye aktarımda
    sayıları değişir). Denetim cevap veremezse "Denetim yapılamadı";
    karar cevap veremezse taslak kalır ve kontrol notu ("Denetçinin bulduğu
    sorun çözülmedi") yazar, satır toplu onaya girmez. Kod denetimi son
    açıklamada çalışır. İptal edilince denetim ve karar çağrılmaz.
  - **Onay:** her satırda Onay kutusu; toplu onay "Aileyi Onayla",
    "Biçim Değişikliklerini Onayla" ve "Hepsini Onayla" ile. Toplu onaya
    yalnız cevapsız sorusu ya da kontrol notu olan satır girmez (`topluOlur`;
    ad ve dağılım notu bilgidir, durdurmaz). Süzgeç düğmeleri ve
    "Görünenleri Onayla" gösterilmez (aşamalar aynı işi görür); arama
    kutusu kalır. Onay çalışma klasöründeki kayda yazılır (`kabul`:
    onaylanan açıklama metni); açıklama sonradan değişirse onay
    kendiliğinden düşer. Bütün kolonlar onaylanmadan geçilmez;
    "değiştirmeden devam" düğmesi yok.
  - **Ada eklenecek bilgi** (`ad_eksik`, `ACIKLAMA_SURUMU` 6): yazar
    (ve karar) açıklamada geçen, kartta ve adda karşılığı olmayan kısa
    bilgiyi anlamı ve türüyle döndürür (`[{"anlam": "ortalama", "tur":
    "istatistik"}]`; türler konu, yon, nitelik, olcu, istatistik,
    karsilastirma, birim; zaman ve uzun bilgi buraya girmez, ek bilgidir;
    `llm.ad_eksik_temizle`, kartta olan anlam atılır `_bicimle`). Denetçi
    bunu da denetler. Kartta kesik çerçeveli çip "İstatistik: ortalama ·
    ada eklenecek" (aile kutusunda kaç kolonda geçtiğiyle). Onay kaydına
    yazılır; 01.2.4.4'te kısaltmasıyla onaylanıp ada eklenir. Elle
    düzenlenen kolonda dil modelinin son bulduğu kalır. Yazar istemindeki
    "kolon adı sonraki adımda açıklamaya göre düzeltilir" cümlesi
    kaldırıldı (öyle bir adım yoktu).
  - **İki parçalı dönem kalıbı kartta:** kolon kartı kurulurken
    (`akis_faz01._aciklama_parcalari`, `aciklama_duzen.donem_konumlari`)
    her yan yana iki parça önce birlikte onaylı dönem kalıplarına bakılır
    (H00_06, 3_M, M_3 ve 14D_28D, `<N>D_<N>D`); uymazsa tek tek. Böylece
    14D_28D kartta "14 gün ile 28 gün arası" olur, "14 gün boyunca, 28 gün
    boyunca" değil. Kart değişen kolonun girdisi değiştiği için dil modeli
    yalnız o kolonları yeniden yazar.
  - **Değişim türü** (`aciklama_duzen.degisim_turu`, satırda `degisim`):
    "aynen"; "yazim" (sözcükler aynı, yalnız büyük / küçük harf,
    noktalama ya da Türkçe karakter); "ek" (sözcüklerin gövdesi ve sırası
    aynı, yalnız ekleri farklı: "günde" / "günlük", "adet" / "adedi",
    "bakiye" / "bakiyesi"; `_ayni_govde`: ortak gövde en az iki harf,
    gövdeden sonra iki tarafta da en çok üç bilinen ek, gövde sonu
    yumuşaması eşitlenir; anlamı değiştiren -siz, -li ek sayılmaz; sıra
    sayısı "3." ayrı sözcüktür, "3 ay" ile "3. ay" aynı değil);
    "degisen" (sözcük eklendi, çıktı ya da değişti). Değişen süzgeci yalnız
    "degisen"i sayar; "Yalnız Yazım" ve "Yalnız Ek" ayrı süzgeç (sayaçta
    `yazim`, `ek_degisim`). Değişen satırda açıklamanın orijinalde karşılığı olmayan
    sözcükleri altı yeşil çizgili (`ackSozcukFarki`, küçük harf ve
    noktalamasız en uzun ortak dizi); bütün metni yeniden okumak gerekmez.
    Sözlüğe yazılan "N kolonun açıklaması düzeltildi" sayısı yine her
    farklı metni sayar.
  - **En az değişiklik (istem, `ACIKLAMA_SURUMU` 6):** dil modeli yalnız
    gereken yeri düzeltir; orijinal anlaşılır ve doğruysa cümleyi yeniden
    kurmaz, anlamı aynı kalan ifadeyi (ek, sözcük sırası, eş anlamlı)
    değiştirmez; dönem orijinalde açıksa ("son 3 günde") dokunmaz, yalnız
    yazmıyorsa ya da belirsizse açar. Tek istisna dizilmiş isimler:
    tamlama kurmadan art arda dizilen isimlerde ("giden işlem ortalama
    tutarı") tamlama kurulur ("giden işlemlerin ortalama tutarı"); yalnız
    ek eklenir ya da değişir, sözcük ve sıra aynı kalır (satır "ek"
    sayılır, 2. aşamaya düşer). İstatistik sözcüğü karttaki gibi yazılır
    ("maksimum", "minimum"; "en yüksek", "en düşük" değil). Yalnız yazım
    düzeltildiyse karar "Yazım düzeltildi.". Sürüm değişince kolonlar bir
    kez yeniden yazılır; açıklaması değişen kolonun onayı düşer (onay
    açıklama metniyle saklanır), elle düzenlenen kolon olduğu gibi kalır.
  - **Biçim Değişikliklerini Onayla · N:** süzgeçlerin yanında; açıklaması
    orijinaliyle aynı ya da yalnız yazımı veya ekleri değişen ("aynen",
    "yazim", "ek"), hazır ve sorusu, notu, kontrol notu olmayan BÜTÜN
    2. aşama satırlarını (görünsün görünmesin) onaylar.
  - **Sizin Düzenlemeniz = önerinin düzenlenebilir hâli:** alan dil
    modelinin önerdiği açıklamayla dolu gelir (sizin düzenlemeniz varsa o;
    app.js `ackTaban`). Kutu metnin tamamını gösterir: yüksekliği metne
    göre ölçülür (`boylaPlanla`, toplu ölçüm; yazarken, öneri gelince ve
    genişlik değişince ya da gizli satır açılınca `BOYLA_GOZCU` ile
    yeniden), kaydırma çubuğu çıkmaz. Değiştirip alandan çıkınca metin aynen kolonun
    açıklaması olur (`islem: "not", tam: true`;
    `aciklama_duzen.elle_yaz`, kayıtta `elle`; `girdileri_ver` bu kolonu
    dil modeline göndermez, sonucu `elle_sonuc`: metin, tarz düzeltmesi,
    kod denetimi; karar "Sizin düzenlemeniz."). Değiştirmeden çıkmak
    kayıt değildir; alanı boşaltmak düzenlemeyi kaldırır ve öneri yeniden
    yazılır. Ailede "Ailedeki N Kolona da Uygula" düzenlemenizi üyelere
    sayıları değiştirerek aynen yazar (`aciklama_duzen.aileye_elle_yaz`;
    sayısı eşlenemeyen üye atlanır, notta yazar; "Geri Al" yalnız hâlâ
    aynı metni taşıyan üyelerden kaldırır). Kaynak kolonun düzenlemesi
    değişince üyeler de güncellenir; her üye ayrıca kendi alanından
    düzeltilebilir. Eski not biçimi (kısa ipucu, dil modeli işler) `tam`
    gelmeyen isteklerde sürer.
  - **Soru evresi (aşamalardan önce):** dil modeli düzenlerken ya da
    cevapsız toplu soru varken kartta yalnız ilerleme, Toplu Sorular ve
    bir not görünür; aşama çubuğu, arama ve düğmeler, tablo gizli (kart
    sınıfı `dg-acik-soru-evresi`; `soruEvresi`, `evreCiz`). Not: "N soru
    cevabınızı bekliyor ... cevaplanınca 1 Aileler açılır", soru kalmayıp
    dil modeli sürerken "Bütün sorular cevaplandı. Dil modeli kolonları
    cevaplarınızla düzenliyor", hiç soru yokken "Dil modeli kolonları
    düzenliyor. Toplu soru çıkarsa burada görünür". Cevapsız soru: soru
    kolonu olan ve cevabı olmayan parça. Cevap verilince ilgili kolonlar
    yeniden düzenlenir; yeni soru çıkarsa evre sürer. Evre bitince 1
    Aileler açılır; onay düğmesi evrede kapalı ("Önce yukarıdaki Toplu
    Sorular: N soru cevap bekliyor"). İptal'de cevapsız soru kalmadıysa
    evre biter. Salt okunur kartta evre yok.
  - **Anlamı Kayan Aileler** (soru evresinde, Toplu Sorular'dan sonra;
    `_kayma_alani`, `_kayma_baslat`, `llm.aciklama_kayma`,
    `SISTEM_ACIKLAMA_KAYMA`): dil modeli bitip cevapsız toplu soru
    kalmayınca arka planda her ailenin bir kolonunda (bütün üyeleri
    yazılmış ailede, orijinali dolu ve dil modelinin yazdığı ilk üye;
    ailesi olmayan kolonda kendisi) orijinal açıklama yeni açıklamayla
    karşılaştırılır: yok / küçük / büyük (8'li paket, aynı anda 4; rol
    aciklama_kontrol). Büyük: dönem, hesap, konu, yön ya da ölçülen şey
    farklı ya da temel bilgi kayıp. Sonuç çalışma kaydında
    (`aciklama_duzen.kaymalar`, imza orijinal ve açıklama): aynı açıklama
    yeniden sorulmaz, açıklama değişince yeniden bakılır. Büyük kayma
    aile başına kutuda sorulur (aile adı, kolon sayısı, dil modelinin tek
    cümle tespiti, örnek kolon, orijinal, yeni açıklama): "Ailenin doğru
    anlamı" + «Cevabı Uygula» ya da «Yeni Açıklama Doğru». Karar
    verilmemiş kutuda "Orijinal" ve "Yeni açıklama" metinleri tıklanabilir
    (yanlarında «Bunu Kullan»): metin "Ailenin doğru anlamı" kutusuna
    yazılır, imleç sonda; olduğu gibi uygulanabilir ya da düzeltilebilir. Cevap
    (`aciklama_kayma_karari`, `/aciklama_islem` islem "kayma";
    `aciklama_duzen.kayma_karari_yaz`) temsilci kolona not, aileye aile
    notu olarak "Sorduğun: <tespit> Cevabım: <cevap>" biçiminde gider; dil
    modeli ailenin hepsini, sayıları her kolonun dönemine uyarlayarak
    yeniden yazar. Karar `kayma_kararlari`'nda; «Kararı Değiştir» kararı
    ve verilmiş cevabın notlarını kaldırır. Karşılaştırma sürerken ya da
    karar bekleyen aile varken kolonlar açılmaz (`soruEvresi`; not ve
    alttaki gerekçe ne beklendiğini yazar); kart karşılaştırma bitene dek
    yoklar. Gerekçedeki ORİJİNAL / YENİ etiketleri küçük harfli adlarıyla
    yazılır (`llm._kayma_nedeni`).
  - **Kayma cevabından koşullu anlam** (`_kosul_onerisi_baslat`,
    `_kosul_onerisi_dogrula`, `aciklama_kosul_karari`, `_kosul_yaz`;
    `llm.aciklama_kosul_cikar`, `SISTEM_KOSUL_CIKAR`; `/aciklama_islem`
    islem "kosul"; kayıt `aciklama_duzen.kosul_onerileri`). Ailenin doğru
    anlamı yazılınca arka planda dil modeline örnek kolonun adı, orijinal
    ve yeni açıklama, soru, cevap, adındaki dönem kalıpları (sıra
    numaralı, ör. <N1>D_<N2>D; değeri, sayıları ve genel anlamın o
    değerdeki hali) ve harf parçaları verilir. Dil modeli cevabın bir
    kalıbın adda belirli bir parça geçince farklı dönem anlattığını
    gösterip göstermediğini söyler; gösteriyorsa kalıp, parça ve
    yer tutuculu anlam yazar. **Kod doğrular:**
    - kalıp ve parça örnek kolonun adında geçmeli;
    - anlamda rakam olmamalı, yer tutucuları kalıba uymalı;
    - örnek kolonun değeriyle doldurulunca çıkan sayılar cevapta (cevapta
      sayı yoksa orijinal açıklamada) aynı sırayla geçmeli;
    - genel anlamdan farklı olmalı.

    Tutmazsa öneri gösterilmez, kutuda nedeni yazar. Tutarsa ailenin
    kutusunda: "Dönem Bilgisi'ne de koşullu anlam olarak kaydedilsin mi?",
    kural ("adında RATIO geçen kolonlarda [sayı 1]D_[sayı 2]D «son [sayı 1]
    gün ile son [sayı 2] gün» demek"), örnek kolonda şimdiki ve
    kaydedilince anlam, etkilenen kolon sayısı (kalıp ve parça birlikte
    geçen kart kolonları; i balonunda 3 örnek), Dönem Bilgisi'nde o parça
    için başka anlam varsa o, sözlük açıklamasındaki sayılar bu anlamla
    sırasıyla tutmayan öteki kolonlar (ilk 5) ve «Kaydet» / «Kaydetme».
    Karar verilmeden kolonlar açılmaz (karar bekleyen sayılır).
    **Kaydet:**
    - çalışmanın `durum["donem_kosul"]`'una, 01.2.4.1 kararına
      (`donem_bilgisi_karari` satırının `kosullu`'su; geri dönülünce
      01.2.4.1'de görünür) ve hafızaya (`kosullu_anlamlar`) yazar;
    - oturum durumu kaydedilir;
    - o kalıbı ve parçayı taşıyan kolonların kartı koşullu anlamla yeniden
      kurulur ve açıklamaları yeniden yazılır.

    «Geri Al» kaydedilen anlam değişmediyse önceki hali yazar. Ailenin
    kararı değişince kararı verilmemiş öneri kalkar; kaydedilmiş olan
    kalır.
  - **Sıra: önce sorunlular, sonra sorunsuzlar.** Aşama çubuğu iki
    grupludur ve bütün aşamalar sırayla açılır (bir aşama, öncekinin
    bütün kolonları onaylanınca ya da listeden çıkınca): "Önce
    sorunlular": Cevapsız Soru (hazır ve sorusu cevapsız; cevabı
    işlenirken de burada), Kontrol Notu (hazır, sorusu yok, kontrol notu
    var); "Sonra sorunsuzlar": Aileler, Biçim Değişiklikleri, Değişenler.
    Kodlar `asamaOf`: 4 soru, 5 kontrol notu, 1 aile, 2 biçim, 3 kalan;
    `ASAMALAR` dizisi görünüm sırasıdır (`asamaBilgi`, `asamaSirasi`).
    Satırı olmayan aşama görünmez; numara görünen sıradır. Sorunlu
    listeler düz listedir (aile kutusu yok), sekmesi amber kenarlı. Aile
    kutusu yalnız Aileler aşamasındaki üyeleri sayar; ayrılan üyeler için
    hangi listede oldukları yazar. Düğme sorunlu listede "Bu Listedekilerin
    Hepsini Onayla · N" (yalnız o liste), sorunsuz aşamalarda
    "Sorunsuzların Hepsini Onayla · N"; ikisi de iki tıklama.
  - **Satırda soruya cevap** (`aciklama_soru_cevapla`, `/aciklama_islem`
    islem "soru"; `aciklama_duzen.soru_cevabi_yaz`): sorulu satırda
    sorunun altında "Cevabınız" kutusu ve «Cevabı Uygula» (Enter da).
    Cevap soruyla birlikte nota yazılır ("Sorduğun: ... Cevabım: ...";
    `soru_notu`), elle açıklama kalkar ve kolon beklemeden yeniden yazılır
    (yazar istemi bu biçimi önceki soru ve cevap olarak okur, soruyu
    kopyalamaz, yeniden sormaz). Soru kalkarsa kolon kendi listesine geçer
    ve satırda "Sorusuna cevabınız: ..." yazar; yine soru gelirse "Önceki
    cevabınız" ile kutu yeniden çıkar. Kart `soru_cevaplari`'ndan
    gösterir (`soru_cevabi`; not hâlâ o cevapsa). Notun sayı denetimi
    yalnız cevap kısmına bakar. "Sizin Düzenlemeniz" yalnız elle notu
    gösterir (`elle` alanı; `ackElleNot`). Yazılan ama uygulanmayan cevap
    yoklamada kaybolmaz (`cevapTaslak`).
  - **Dönem sayısı kontrol notu:** kartta zaman bilgisi varsa
    (`_aciklama_girdileri`) adın dönem sayılarından yalnız kartta da
    geçenler aranır: 3D_X2 "son 3 gün ile son 3 ile 6 gün arası" için 2
    aranmaz. Not sonuçta saklı kalmaz, girdiyle yeniden hesaplanır
    (`aciklama_duzen.guncel_kontrol`; satır ve sayaçlar), eski sonuçlar
    yeniden yazdırılmadan düzelir.
  - **Aşamalar (zorunlu sıra):** kartın üstünde üç aşama, sayılarıyla
    ("1 · Aileler · 120 / 600"): 1 Aileler (adı yalnız sayıyla ayrılan
    kolonlar, aile başlıklarıyla), 2 Biçim Değişiklikleri (aile dışı;
    "aynen", "yazim", "ek"), 3 Değişenler (kalan: "degisen", sorulu,
    düzenlenemeyen). Tablo, süzgeç sayıları ve düğmeler yalnız seçili
    aşamanın satırları için; "Biçim Değişikliklerini Onayla" yalnız 2.
    aşamada. Aşama, öncekinin bütün satırları onaylanınca açılır (kilitli
    aşama soluk, "Önceki aşama bitince açılır"); 2. aşama, dil modeli aile
    dışı satırları bitirmeden bitmiş sayılmaz. Aşama bitince sonraki
    kendiliğinden açılır; önceki bir aşama sonradan eksik kalırsa ona
    dönülür. Biten aşamaya tıklanıp bakılabilir. Onaylanmış (salt okunur)
    kartta aşama yok. Adımın onayı yine bütün kolonların onayını ister.
  - **Kontrol notu ve zaman aralığı:** kod denetimi (`llm.aciklama_sorunlari`)
    "sayı ile sayı arası"nı değer aralığı istatistiği sayar; içinde zaman
    sözcüğü (saat, gün, hafta, ay, yıl, dakika, dönem, gece ...) ya da
    saat biçimi (00:00) olan aralık istatistik değildir ("00-06 saatleri
    arası", "14 gün ile 28 gün arası"). Metin yalnız sona nokta eklenerek
    kaldıysa değişim "aynen" ve karar "Aynen alındı." gösterilir.
  - **Ek bilgi tekrarı:** ek bilginin bütün sözcükleri açıklamada geçiyorsa
    (`aciklama_duzen.ek_acikta`, satırda `ek_acikta`) "Ek bilgi" satırı
    gösterilmez ve Ek Bilgi süzgecinde sayılmaz; ek bilgi veride, Önerilen
    Sözlük'te ve 02'ye giden katalogda kalır.
  - **Aileler (aile kutusu):** adı yalnız sayılarla ayrılan kolonlar (satırda
    `aile`, `aciklama_duzen.aile_anahtari`; iki ya da daha çok üye) 1.
    aşamada tabloda her biri kendi kutusunda (`aileBasKur`, `.dg-acik-aile-kutu`;
    tablo hizası kuralının tek istisnası: kutunun içi soldan hizalı):
    üstte ailenin adı (# yerine [sayı]) ve sağ uçta durum ("N / M kolon
    onaylı" ya da "✓ Onaylandı · M kolon"); altında kolonları ayıran
    değerler (`aileDegerleri`: "4 kolon: 3D · 7D · 30D · 90D"); aile
    açıklaması (sayılar [sayı] yapılınca en çok kolonda aynı olan metin;
    "bütün kolonlarda aynı, yalnız [sayı] değişir" ya da "N / M kolonda
    aynı"); bütün hazır üyelerde aynı kart alanları; toplu onaya girmeyen
    kolonlar adlarıyla (soru, not ya da kalıptan farklı açıklama; hepsi
    kalmışsa "Toplu onaylanacak kolon kalmadı"); düğmeler: "Aileyi Onayla ·
    N kolon" (yalnız henüz onaylanmamış, kalıba uyan, notu olmayan hazır
    kolonlar; kalmadıysa görünmez), "Onayı Kaldır" (onaylı kolonu varsa;
    ailenin onaylarını kaldırır, `aileOnayKaldir`) ve "Kolonları Aç ve Tek
    Tek Bak" / "Kolonları Kapat". Açılan ailenin kolonları kendi sütun
    başlığı satırıyla (`dg-acik-alt-bas`) altında; 1. aşamada tablonun üst
    sütun başlığı gizli. Süzgeç ya da arama varsa aileler açık. Aşama
    notu aile ve kolon sayısını, kaç ailenin tamamen onaylandığını ve ne
    yapılacağını yazar. Sayfa aileyi bölmez; kalan hep aileyse düğme "Daha
    Fazla Aile Göster (N aile daha)".
  - **Hepsini Onayla · N** (Sorunsuzların / Bu Listedekilerin; bkz.
    Sorunsuz ve Ayrılanlar): cevapsız sorusu ya da kontrol notu olan
    kolonlar sorunsuz onaya girmez, kendi listelerinde kalır. İki tıklamalı: birinci tıklama
    düğmeyi "Evet, N Kolonu Onayla" yapar ve altında yazar ("Ayrılan M
    kolon onaylanmaz, listede kalır: X kolonda cevapsız soru, Y kolonda
    kontrol notu; onlara tek tek bakın"; ikisi de olan soru sayılır; dil
    modelinin düzenlediği kolonlar bitince ayrıca onaylanır), «Vazgeç»
    geri alır; ikinci tıklama onaylar (`hepsiDurum`).
  - **Aile kutusunda toplu onaya girmeme sebebi:** her kolonun ilk sebebi
    sayılır (cevapsız soru, kontrol notu, açıklaması kalıptan farklı).
    Hiçbir kolonu toplu onaylanamayan ve onaylısı olmayan ailede "Bu
    ailenin kolonları toplu onaylanamıyor (cevapsız soru: 8)" yazar.
  - **Adım adım yönlendirme:** aşama notu her aşamada yalnız o aşamada
    ne yapılacağını yazar (1. aşamada önce aile ve kolon sayısı, kaç
    ailenin onaylı olduğu). Kartın altındaki gerekçe etkin aşamaya göre
    tek adım yazar (`acikErisim.asama()`): "Aşama 1 / 3 (Aileler): N aile
    onay bekliyor", "Aşama 2 / 3 (Biçim Değişiklikleri): N kolon onay
    bekliyor", "Aşama 3 / 3 (Değişenler): N kolon onay bekliyor"; etkin
    aşamada bekleyen yoksa (2. aşama dil modelini bekliyorsa) toplam onay
    bekleyen sayısı yazılır.
  - **02'ye aile açıklaması:** aile kataloğunda bütün üyelerin açıklaması
    yalnız sayılarla ayrılıyorsa tek örnek yerine "açıklama kalıbı (bütün
    üyelerde aynı; [sayı] üyeye göre değişir)" gider
    (`llm.sozluk_katalogu`).
- **01.2.4.4 Kolon Adları** (`parca.ad_birimleri`, `parca.ad_kur`,
  `akis_faz01._kolon_ad_alani`):
  - Her parça standart yazılışını alır; birimler Ad Standardı'ndaki yer
    sırasına dizilir (aynı yerdekiler adda geçtikleri sırayla). Sayılı
    zaman parçası yazıldığı gibi kalır (3_M, H00_06), yeri Zaman. Dönem
    kalıbının yeni adda yazılışı varsa o yazılır: önce yan yana iki
    zaman birimi (3D_6D, `<N>D_<N>D` → BTWN_3D_6D), sonra tek birim
    (`parca.ad_birimleri(..., yazilislar)`).
  - **Dönem Yazılışları** (Ad Standardı'nın altında;
    `_donem_yazilis_satirlari`, `_donem_ad_yazilislari`). Kolonlar
    hücresinde i balonu (`_donem_yazilis_ornekleri`, `dyOrnekYaz`):
    kalıbın geçtiği 3 kolon (önce açıklaması olan ve değeri farklı
    olanlar); her birinin eski adı, bu kartın kurduğu yeni adı (yazılış,
    Ad Standardı ve eklenecek parçalar uygulanmış; adlar kurulunca
    yenilenir) ve 01.2.4.3'te onaylanan açıklaması (onay yoksa sözlüğün
    çalışma kopyasındaki tanım). Kolon adlarında
    geçen her onaylı dönem kalıbı (yer tutuculu; gruptan ayrılan tek
    değerler hariç) için KALIP / KOLONLAR (kaç kolonda, adlarda ilk geçen
    örnek; iki parçalı kalıp yan yana iki parçayla aranır, onun içindeki
    tek parça tek parçalı kalıba sayılmaz) / YENİ ADDA (kutu; ekranda
    [sayı], içeride `<N>`; boşsa kalıp aynen). Kutunun altında "Ör. 30D →
    L30D" ya da kırmızı hata (`donemAdHatasi`; sunucuda
    `donem.ad_sablonu_hatasi`). Kutudan çıkınca adlar yeniden kurulur
    (`/kolon_ad_onizle` `donem_yazilis`), adı değişen ailenin onayı kalkar;
    geçersiz yazılış onayı durdurur. Kaynak sırası: kartın gönderdiği, bu
    çalışmanın önceki kararı (`_kolon_ad_karari["donem_yazilis"]`; eski
    kayıtta yok), hafıza (`donem_ad`). Onayda `durum["donem_ad_yazilis"]`
    ve hafızaya yazılır (boş olan hafızadan kalkar); onay metninde "N dönem
    yazılışı var". Birimli kalıplarda satırlar kalıp × türdür (bkz.
    "Dönem anlam türleri").
    Varsayılan sıra: Konu, Yön, Nitelik, Ölçü, İstatistik, Zaman,
    Karşılaştırma, Birim, Diğer (TXN_30D_CNT → TXN_CNT_30D); büyük harf,
    ayraç "_".
  - **Ada Eklenecek Parçalar** (`_ada_eklenecekler`, `_ad_ek_satirlari`;
    Ad Standardı'nın altında): Kolon Kartları onayındaki `ad_eksik`
    bilgileri anlam ve türe göre (kaç kolonda, örnek kolonlar). Kısaltma
    önerisi önce bu çalışmanın onaylı ad parçalarından, sonra parça
    hafızasından (anlamı aynı parçanın standart yazılışı, aynı türdeki
    önce; `_ad_ek_bilinen`); yoksa kart açılırken dil modeli önerir
    (`_ad_ek_onerileri`, `llm.kisaltma_tek_oneri`, `durum["_ad_ek_oneri"]`).
    Satırda kısaltma kutusu (büyük harf, harf ve rakam, en çok 12; yazılan
    aynen kalır, geçersizse hata), «Ekle» / «Ekleme» ve Onay. Kısaltma ya
    da karar değişince adlar yeniden kurulur (`/kolon_ad_onizle`,
    `eklenecekler`), adı değişen ailenin onayı kalkar. «Ekle»de kısaltma
    o kolonların adına Ad Standardı'ndaki yerine eklenir (`_ek_birimli`;
    adda zaten varsa eklenmez): TXN_GDN_3D_CNT_PER_DAY →
    TXN_GDN_CNT_AVG_3D_PER_DAY. Hepsi onaylanmadan ve kısaltmalar geçerli
    olmadan adım geçmez (`_kolon_ad_karari_isle`); karar
    `_kolon_ad_karari["eklenecekler"]`.
  - **Ad Standardı paneli:** yerler tutup sürüklenerek sıralanır
    (`surukleBasla`; pointer olayları, fare ve dokunmatik). Sürüklerken
    öteki yerler canlı kayar, numaralar güncellenir; bırakınca sıra
    değiştiyse adlar sunucuda yeniden kurulur (`/kolon_ad_onizle`), adı
    değişen ailenin onayı kalkar. Sürüklemeden tıklamak sırayı
    değiştirmez. Klavye: yere odaklanıp sol / sağ ok tuşu bir öne / arkaya
    taşır; adlar kurulunca odak aynı yerde kalır. Onayda hafızaya yazılır
    (`parca_ad_standardi`).
  - **Son Kontrol: Parça Türleri** (Ad Standardı'nın altında; tür
    01.2.4.2'de seçilmez): kart açılınca arka planda dil modeli Ek
    dışındaki her parçanın türünü denetler (`_ad_tur_girdisi`,
    `_ad_tur_kontrolu`; `parca.tur_baslat` kip "ad", `llm.SISTEM_AD_TUR`).
    Girdi: anlam, şimdiki tür, AD SIRASI ve en çok 3 ailenin ilk kolonu
    "ESKİ → YENİ" ile Kolon Kartları'nda onaylanan açıklaması. Dil modeli
    yalnız açıkça yanlış türü düzeltir, Ek önermez; sonuç parça, anlam ve
    türe göre bellekte (Ad Standardı değişince yeniden sorulmaz).
    Düzeltme kendiliğinden geçerli olur, adlar düzeltilmiş türle kurulur
    (`_aile_adlari` ikinci kez). Panelde satır başına PARÇA ("i": baktığı
    kolonlar) / ANLAM / TÜR (seçim; önceki türün yanında "(önceki)") /
    NEDEN ("Dil modeli: X yerine Y" ve tek cümle). Kullanıcı türü
    değiştirebilir (önceki türe dönmek dahil); "Başka bir parçanın türü
    yanlışsa" ile herhangi bir parçanın türünü değiştirir ("Sizin
    değişikliğiniz", "Değişikliği Kaldır"). Seçimler `turler` ({parça:
    tür}) olarak `/kolon_ad_onizle`'ye ve karara gider; adı değişen
    ailenin onayı kalkar. Kontrol sürerken kart 3 saniyede bir
    `/kolon_ad_onizle` ile yoklar ve onay düğmesi kapalıdır ("Son kontrol
    sürüyor"); sunucu da onaylamaz. Onayda değişen türler parça bilgisine
    ve proje hafızasına yazılır, `durum["kolon_ad_tur_duzeltme"]`
    (parça, anlam, eski, yeni, kaynak, neden) onaylanmış kartta "Onayda
    türü değişen parçalar" tablosu olur. Önceki onaylı kontrol ve
    onaylanmış kart dil modeli işini başlatmaz (`baslat=False`).
  - **Satırlar ailedir** (adı yalnız sayılarla ayrılan kolonlar; adı
    değişenler önce): Yeni Ad / Eski Ad Kalsın ve Onay; "Ailede N kolon"
    bütün ikilileri açar. Sorunlu ad (sayıyla başlıyor, iki kolon aynı
    adı alıyor, rol kolonunun adı) onaylanamaz. Arka uç adları onayda
    kendisi yeniden kurar ve denetler. Sonuç `durum["kolon_yeni_ad"]`.
  - **Toplu onay:** arama ve süzgecin yanındaki düğme BÜTÜN sayfalardaki
    listeye uygulanır (yalnız o sayfaya değil). Süzgeç yoksa
    "Sorunsuzların Hepsini Onayla · N", arama ya da süzgeç varsa "Bu
    Listedekilerin Hepsini Onayla · N". Onaylanmamış ve sorunsuz aileler
    seçili hâliyle (Yeni Ad ya da Eski Ad Kalsın) onaylanır; sorunlu aile
    atlanır (sayısı düğmenin açıklamasında). Ada Eklenecek Parçalar
    başlığında "Hepsini Onayla · N": onaylanmamış satırlar seçili hâliyle
    onaylanır; kısaltması geçersiz satır atlanır ve sayısı başlıkta yazar.
- **02'ye giden sözlük (aile kataloğu, `llm.sozluk_katalogu`):** sözlükte
  kolon kartı varsa Kural Tabanlı Değişken Üretimi'nin ve keşif
  hipotezlerinin dil modeline kolonlar düz "AD: açıklama" listesi yerine
  aile kataloğu olarak gider: aile başına üyeler, ortak kart, üyelerde
  değişen alan (çoğu zaman pencere), bir örnek açıklama ve ek bilgi;
  açıklama kırpılmaz (200 karakter). Dil modeline kartların onaylı ve
  kesin olduğu, gerekçeyi kartın anlamıyla yazması söylenir. Kart yoksa
  (kontrol atlandı ya da eski çalışma) eski düz liste. Üretilen ifadedeki
  kolonlar her durumda gerçek kolonlarla doğrulanır.
- **AMP_SOZLUK kolonları:** DEGISKEN, TIP, TIP_DEGISIKLIGI, ACIKLAMA,
  NULL_ORANI, SUREC_DISI, KATEGORI, ESKI_AD, ACIKLAMA_ORIJINAL, KONU, YON,
  NITELIK, ZAMAN, OLCU, ISTATISTIK, KARSILASTIRMA, BIRIM, DIGER,
  EK_BILGI, AILE (yeni adlarla aile anahtarı, tek kolonlu ailede boş),
  ONAY_KULLANICI, ONAY_ZAMANI (Kolon Kartları onayı).
- **01.2.3.1 Tanımsız ve Sorunlu Kolonlar** (A ve B; 01.2.3'ün alt adımı,
  numaralar kaymaz). Üç grup, her biri bir başlık satırının altında
  (`SORUNLU_GRUPLAR`; başlıkta kolon sayısı ve "i"):
  - **Tamamen Boş Kolonlar** ve **Tek Değerli Kolonlar**
    (`_sorunlu_kolonlar`, `_tek_degerli_hesapla`): boş hücre ayrı değer
    sayılır (`nunique(dropna=False) <= 1`); tamamen boş kolon ve hiç boşu
    olmayan sabit kolon tek değerlidir, "bir değer ve boş" iki değerlidir.
    Sözlükte tanımları olsa da listelenir, kilitli ve her zaman çıkar
    (AMP_VERISETI'nden ve AMP_SOZLUK'ten); satırın ipucunda nedeni ve tek
    değer yazar ("Bütün satırlarda aynı değer (7) var ve boş hücre yok").
    Sözlükte tanımı da yoksa "Tanımsız" çipi. Rol kolonları (hedef, kimlik
    ...) girmez. Önceden yalnız 01.3'te sessizce süreç dışı kalıyorlardı;
    artık burada çıkarıldıkları için 01.2.4 adımlarına da girmezler.
  - **Sözlükte Tanımı Bulunmayan Kolonlar:** 01.2.3'ten sonra sözlükte
    hâlâ tanımı olmayan kolonlar; satır başına "Çıkar" kutusu (işaretli
    gelir), "Tümünü Seç" ve "Tümünü Temizle".
  - Not satırı sayıları yazar (`tanimsiz_karar_notu`): "1 kolon tamamen boş
    ve 2 kolon tek değerli. Bu kolonlar modele bilgi katmaz; …". Üç grup
    da boşsa adım sorulmadan geçilir. Kolonlar: Değişken, Tip, Boş Oranı, Tekrar Oranı, Tekil
  Değer, En Sık Değerler, Min, Med, Mean, Max, Çıkar
  (`akis_faz01._tanimsiz_bilgi`). Hepsi veri seti profilinden (tam tablo,
  örneklem yok). Genişlikler `<col>` sınıflarından (`tk-*`), başlık ve
  hücre ortalı (bütün tablolardaki kural); kolonlar ince dikey çizgiyle
  ayrılır.
  - Tekrar Oranı: değeri kendinden önceki bir satırla aynı olan satırların
    bütün satırlara oranı, boş hücre de değer sayılır (profil `tekrar` /
    satır; `df[kolon].duplicated().sum()` ile aynı). Adedi ipucunda. Sıfır
    olmayan çok küçük oran ilk anlamlı basamağına kadar yazılır (%0,0
    görünmez). Eski profillerde de var.
  - En Sık Değerler: en sık 10 değer, her biri "değer (adet)" biçiminde,
    adet parantez içinde ve soluk (adet
    azalan, eşitlikte değer artan; profilin `ust_degerler`'i). Tekil
    değeri 10 ve altındaki kolonda bütün değerler görünür. Sayısal değer
    yerel biçimle, saati gece yarısı olan tarih yalnız gün olarak yazılır;
    uzun değer kısaltılmaz, sarar. Tam değer ipucunda.
  - Tarih kolonunda Min, Med ve Max (Mean yok). Tarih medyanı
    profilin `medyan` alanı (aşağıda).
  - Min, Med (medyan), Mean (ortalama), Max sayısal kolonda (mantıksal
    dahil); bu sırayla, Med ve Mean ortada.
    Medyan profilin kantilinden (0,5; çift adette iki ortanın ortalaması),
    ortalama sonlu değerlerin tamamının ortalaması (profil `ortalama`,
    aşağıda). Ekranda 100 ve üstü iki, altı dört ondalık; tam değer
    ipucunda.
  - Kişisel veri taşıyan kolonda (`pii_ad` ya da `pii_deger`) değer ve
    istatistik gösterilmez, "Kişisel veri olduğu için değerler
    gösterilemez." yazar. Boş oranı, tekrar ve tekil sayısı görünür.
  - Profili ortalama ve tarih medyanı eklenmeden önce çıkarılmış
    çalışmada bu hücreler "∅" ve kartın altında bunu söyleyen not durur.
  - İşaretli kolon karar verildiği anda çıkar: Veri ve Sözlük
    sayfasındaki veri önizlemesinde, sözlük tablosunda, 01.3 Değişken
    Listesi ve Tip Kontrolü'nün listesinde ve sayılarında yer almaz,
    "süreç dışı" sayısına girmez; sağ paneldeki sözlük kartının Tanım
    Sayısı satırında "N kolon çıkarıldı" yazar
    (`akis_durum.cikarilan_kolonlar`). `haric_kolonlar`'da durur, bu
    yüzden AMP_VERISETI ve AMP_SOZLUK fiziksel olarak 01.3'te yazılırken
    ikisine de girmez. Süreç dışı listesini değiştiren istek
    (`/haric_kolonlar`) bu kolonları listeden düşürmez. Baz Veri Seti'nin
    kendi kolon sayısı (girdi tablosu) değişmez.
  - İşaretsiz kolon AMP_VERISETI'nde kalır, AMP_SOZLUK'te satırı tanımı
    boş durur. Kolon Kartları'na (01.2.4.3) girmez, tanımı boş kalsın
    diye. 01.3 Değişken Listesi ve Tip Kontrolü'ndeki "açıklaması olmayan kolonu süreç dışı işaretle" kuralı
    bu kolonlara uygulanmaz.
  - İlk hal: sözlükte anlamı olmadığı için bütün kutular işaretli gelir
    (değiştirilebilir; `_tanimsiz_varsayilan`). Yazarak onayda da önceki
    karar yoksa kolon çıkar. Tek değerli kolon ve tek değerli dönem
    kolonu işaretli ve kilitli (her durumda çıkar, sebebi kutunun
    ipucunda). Önceki karar (geri dönüş) korunur.
  - Düğme: "N Kolonu Çıkar ve Devam Et", hiç işaret yoksa "Hepsi Veri
    Setinde Kalsın ve Devam Et". Karar `durum["tanimsiz_karar"]`
    ({kolon: "cikar" | "kalsin"}); geri dönüşte kart bu kararla açılır.
    Tanımsız kolon yoksa adım sorulmadan geçilir.
  - Girdi veri seti ve sözlük değişmez. Bu adımdan önce kaydedilmiş çalışmalar bir adım
    ileri kaydırılır (`SIRA_SURUMU` 13); onlarda tanımsız kolonlar önceki
    gibi süreç dışı kalır.

**Başlangıçlar (01.1)**
- **A:** Baz Veri Seti Mevcut.
- **B:** Kaynak Tablolar Mevcut.
- **C:** Otomatik Pilot (şu an kapalı).

**Fazlar**
1. Çalışma Kurulumu
2. Değişken Mühendisliği
3. Veri Anlama ve Hazırlama
4. Değişken Değerlendirme
5. Modelleme ve Finalizasyon

**02.1 Veri Profili ve Kalite kartı**
- Önce Kontrol Eşikleri formu (`veri_profili_girdi`, tip `profil_esik`;
  app.js `profilEsikKartiEkle`): dokuz eşik (`akis_faz02.PROFIL_ESIKLERI`)
  Kontrol, Ölçüt, Yakalanırsa, Eşik, Önerilen, Neden Bu Değer
  sütunlarıyla; ayrıntı balonsuz, sütunlara bölünmüş
  (`aciklama_parcalari` bilgi metnini **Etiket** paragraflarından ayırır):
  Kontrol: ad, tek cümle ve "Neden önemli?". Ölçüt: "<eşiğin anlamı>
  kolon yakalanır.", varsa "Eşik ne yapar?", Kapsam ve Örnek.
  Yakalanırsa: renkli kısa sonuç (çözüm önerilir; çözüm yoksa üretime
  girmez / kararınıza bırakılır / bilgi için gösterilir) ve ayrıntısı.
  Neden Bu Değer: önerilen değerin gerekçesi. "Nedir?" paragrafı
  gösterilmez (Kontrol ve Ölçüt aynı şeyi söyler). Metinler
  `akis_faz02.PROFIL_ESIK_ACIKLAMA`'da (kisa, bilgi, sonuc; sonuç sözleri
  `NE_OLACAK` ile aynı). Önerilenden farklı satır amber vurgulu, hatalı
  değer kırmızı ve gönderilmez, "Önerilenlere Dön". Ekranda "varsayılan"
  sözü yok: önerilen değer (ör. "Değiştirilen eşikler: … (önerilen %50)").
- Karar kartının Kontroller tablosu aynı düzende: Kontrol, Ölçüt,
  Bulunan, Ne Olacak, Neden Bu Değer (`kontrol_parcalari`: eşikli
  kontrollerde eşik formunun metni; sabit, aynı içerik, beklenmeyen
  negatif ve tekrar eden satır için `_KONTROL_ACIKLAMA_EK`, bunlarda
  Neden Bu Değer "Eşiği yok, kural sabit"). Ölçüt onaylanan eşikle
  kuraldır (`_profil_kurallari`; kapsam ve yakalanırsa ile tekrar
  etmez), Kapsam ve Örnek altında. Ne Olacak bulgu varsa kısa sonuç ve
  yakalanırsa ayrıntısı; bulgu yoksa "İşlem yok". Yakalanırsa ayrı sütun
  değil, Ne Olacak ile birleşik (iki sütun aynı şeyi söylerdi). Çözüm
  kontrollerinde seçilebilir çözüm yoksa "Üretime girmez; uygun çözüm
  bulunmadı". Bu iki tablo 900 px'ten dar alanda yatay kayar. "Eşikleri Onayla ve Profili Çıkar" `{"dogrulama": {"adim":
  "veri_profili", "esikler": {anahtar: ekrandaki sayı}}}` gönderir;
  `esik_dogrula` aralığı denetler (yüzde ve puan ekranda 100 ile çarpılı,
  Türkçe yazım: 1.000 binlik, 0,5 ondalık), `profil["esikler"]`'e yazar.
  Kontroller, kural metinleri ve eksik değer çubuğunun %50 sınırı bu
  eşiklerle çalışır (`profil_esikleri`; `sfa.profil_cikar` ve
  `profil_ek.ek_kontroller` eşik alır). Değiştirilen eşikler profil
  metninde ve kartta "Değiştirilen eşikler: ..." olarak yazılır.
  Yazarak onayda mevcut eşikler geçerli. Geri Dön ile 02.1'e dönülünce
  form son onaylanan değerlerle açılır.
- Form gönderildikten sonra karar isteyen kolon yoksa adım onay sormadan
  geçer (`akis_sohbet`: girdiden sonra plan `_plan_otomatik` derse
  uygulanır). Yenilemede onaylanmış form kilitli çizilir.
- Profil bölmeden sonra çalışır, tablonun tamamında (örneklem yok, sayımlar
  kesin). `akis_faz02.profil_hesapla`: dört temel kontrol
  (`sfa.profil_cikar`) ve ek kontroller (`fe_agent/profil_ek.py`).
- 13 kontrol, üç sonuç türü (`akis_faz02.PROFIL_KONTROLLERI`):
  - Üretime girmez (kolon `kusurlu_kolonlar`'a girer, 03.3 Analitik Baz
    Set'te düşer): Eksik Oranı Yüksek (%50 üstü), Sabit ya da Tek Değerli,
    Kimlik Benzeri, Kardinalitesi Aşırı Yüksek (metin kolonda 50'den fazla
    değer), Aynı İçerikli Kolonlar (satır satır birebir aynı; gruptan
    tablodaki ilk kolon kalır, kopyalar `profil_teshis.ayni_icerik`).
  - Kararınıza bırakılır: Neredeyse Sabit (en sık değerin payı %99 ya da
    üstü, boş da değer sayılır), Dönemde Boş ya da Sabit (kolon bazı
    dönemlerde tamamen boş ya da en az 100 satırlı bir dönemde tek
    değerli). Her kolon için Tut ya da Çıkar; varsayılan Tut.
  - Bilgi için gösterilir: Gizli Eksik (-1, -99, -999, 9999 gibi kod, dolu
    satırların %1'inden fazlası, geri kalan değerlerden kopuk), Sıfır
    Yoğunluğu (dolu satırların %95'i ya da fazlası sıfır), Beklenmeyen
    Negatif (kolon kartının ölçüsü adet, gün, süre, yaş, ay, yıl iken
    negatif), Dönemler Arası Eksik Sıçraması (art arda iki dönemde 20
    puandan fazla), Uç Değer Yoğunluğu (en büyük değer %99'luk değerin 100
    katından büyük), Tekrar Eden Satır (aynı kimlik ve dönem ya da bütün
    kolonları aynı; her satır bir kez sayılır).
  - Ek kontroller yalnız dört temel kontrolden geçen kolonlara uygulanır.
    Kopya kolonlar başka listede tekrar edilmez; neredeyse sabit kolonlar
    dönem kontrolüne ve sıfır yoğunluğuna girmez.
  - Uygulanamayan kontrol "Uygulanmadı" ve sebebiyle görünür: kategorik
    kolon yok, dönem kolonu seçilmedi, tabloda tek dönem var, kolon
    kartlarında ölçü bilgisi yok.
- Hedef Dağılımı: sınıf başına satır ve pay, hedefi boş satır, dönem
  başına hedef = 1 oranı (ikili) ya da sınıf payları (çok sınıflı).
- Akış: karar isteyen kolon yoksa adım onay sormadan geçer (eskisi gibi),
  kart biten bloğa `tamamlananlar` içinde gelir. Varsa
  `veri_profili_plan` kartı `karar_bekliyor` ile açar, adım bekler; kart
  altındaki "Kararları Onayla ve Devam Et" `{"dogrulama": {"adim":
  "veri_profili", "cikar": [...]}}` gönderir, `veri_profili_uygula`
  kararı `profil["profil_karar"]`'a yazar ({kolon: "tut" ya da "cikar"}).
  Yazarak onayda önceki karar, yoksa Tut geçerli. Çıkarılan kolonlar
  `kusurlu_kolonlar` ve `_dusurulecek_kume`'ye girer; 03.3 planı
  "aynı içerik" ve "profilde çıkarılan" sayılarını ayrı yazar.
- Kart (`akis_faz02.profil_karti`, tip `profil`; app.js
  `profilKartiEkle`):
  - Sayılar: Satır, İncelenen Kolon, Sorunsuz, Bilgi Notu Olan,
    Kararınızı Bekleyen (yalnız karar beklerken), Üretime Girmeyen. Bütün
    karolar aynı görünür; yalnız sayının rengi durumu söyler.
  - Eksik Değer Oranına Göre Kolonlar çubuğu: "Eksik yok" nötr gri, eksik
    arttıkça kırmızı koyulaşır.
  - Kontroller tablosu: Kontrol, Neye Bakıldı (sade kural, eşikler
    koddan), Bulunan ("N kolon" ya da "N satır" düğmesi, "Yok", ya da
    "Uygulanmadı"), Ne Olacak. Bulunan düğmesi kolonları açar: Kolon,
    onaylı Açıklama, Bulgu (ör. "Kod -999, payı %5,18 (311 satır)"),
    karar kontrollerinde Karar (Tut ya da Çıkar; kilitli kartta Tutuldu ya
    da Çıkarıldı). Karar bekleyen kontroller açık gelir, "Hepsini Tut" ve
    "Hepsini Çıkar" düğmeleri var. Bir kolon iki karar kontrolünde
    geçerse iki satır aynı kararı gösterir.
  - "i": incelemenin kapsamı, üç sonuç türünün anlamı, incelemeye
    alınmayanlar, profil tablosunun kayıt yeri.
- Yenilemede `backend._surdurme_govdesi` 02.1 bloğunu güncel metin ve
  kilitli kartla çizer (`profil_gecmisini_tazele`): kart adımın metinli ya
  da ekranlı ilk satırına yazılır, diğer 02.1 satırları boşaltılır (kart
  iki kez çizilmez). Kayıtlı transkript değişmez.
- Yenilemede açık bloğun metni (`_son_cevap`) biten adımların özetiyle
  başlamaz: canlı yanıt ayrıldıktan sonra `_son_cevap` kalan metinle
  kaydedilir; eski kayıtlarda `_biten_ozetleri_ayir` özetleri atar (02.2
  bloğunda 02.1 metni tekrar etmez).

**02.1 kartında onay düğmesi**
- Karar kartı (tip `profil`) ve eşik formu (tip `profil_esik`)
  `KENDI_DUGMELI_KARTLAR` listesinde: blok ayrıca genel "Onayla ve
  Uygula / Değiştir" düğmelerini taşımaz. Onay yalnız kartın en altındaki
  düğmeyle verilir (önceden genel düğmeler metnin altına, kartın üstüne
  düşüyordu).

**02.1 kontrol satırı renkleri ve aynı içerikli kolon seçimi**
- Kontroller tablosunda her satır durumuna göre renkli, sol kenarda kalın
  çizgi: yeşil sorunsuz (bulgu yok, Ne Olacak "İşlem yok"), sarı dikkat
  (kararınıza bırakılan ya da bilgi notu olan bulgu), kırmızı üretime
  girmez, gri uygulanmadı. Açılan liste aynı renkte, girintili; hangi
  listenin hangi kontrole ait olduğu çizgiden görünür.
- Aynı İçerikli Kolonlar: her grup için dil modeli (`llm.ayni_icerik_sec`,
  `SISTEM_AYNI`) kolonların adına ve sözlük açıklamasına bakıp ortak
  değerin anlamını en doğru anlatan kolonu önerir, gerekçesini yazar.
  Kartta grup satırı (kaç kolon, öneri ve gerekçe) ve üyeler; her üyede
  "Kalsın" seçeneği, öneri seçili gelir. Grup varsa 02.1 kararınızı
  bekler; gönderim `{"ayni": {grup id: kolon}}` (grup id: grubun tablodaki
  ilk kolonu), `profil["ayni_secim"]`'e yazılır. Kalmayan kolonlar
  `profil_teshis.ayni_icerik`'e girer (üretime girmez) ve diğer
  kontrollerin listelerinde gösterilmez. Dil modeli öneremezse (hata ya
  da grupta olmayan kolon) tablodaki ilk kolon önerilir ve bu yazılır.
  Eşik değişip profil yeniden çıkarılınca aynı üyeli grupta önceki öneri
  tekrar sorulmaz; seçim korunur.

**02.1 çözüm önerileri (`fe_agent/kolon_cozum.py`)**
- Üretime girmez denen kolon doğrudan atılmaz: düzeltilebiliyorsa çözüm
  önerilir, kullanıcı seçer; çözüm yoksa ya da Çıkar seçilirse kolon
  kullanılmaz. Ham kolon her durumda üretime girmez (`kusurlu_kolonlar`
  ve 03.3'te düşme değişmedi); çözümün ürettiği YENİ kolon uretilen
  değişken gibi sonraki adımlara (02.2, 02.3, SFA, stabilite, baz) girer.
- Kontroller ve seçenekler (`oneriler`; öneri ilk geçerli seçenek):
  - Kardinalitesi Aşırı Yüksek ve Kimlik Benzeri: serbest metinse
    (farklı değerlerin ortalaması 3 sözcük ya da 25 karakter ve üstü)
    "Metinden özellik çıkar". Değilse "Hedef oranına göre grupla",
    "Kodun ilk karakterleriyle grupla" (değerlerin %80'i aynı uzunlukta,
    ilk k karakter 2 ile 200 grup veriyor), "Seyrek değerleri «Diğer»de
    topla" (en sık 20 değer kalır).
  - Eksik Oranı Yüksek: "«Dolu mu» bayrağı üret" (1/0).
  - Sabit ve Aynı İçerikli kolonlarda çözüm yok.
- Bir seçenek yalnız işe yarayacaksa sunulur (ikili hedefte):
  hedef ya da önek gruplaması eğitim satırlarının bir yarısında
  öğrenilir, diğer yarısında hedefi ayırmalıdır (AUC'nin 0,5'ten farkı
  z ≥ 2,58, `_gruplama_tutarli`); rastgele kimlikte sahte gruplar böyle
  elenir. Dolu bayrağında dolu ve boş satırların hedef oranı farkı aynı
  z ile sınanır. Seyrek toplama ikili hedefte yalnız hedef gruplaması
  tuttuysa sunulur. İkili olmayan hedefte hedefe dayalı seçenekler
  yoktur (seyrek toplama ve bayrak kalır). Geçerli seçeneği olmayan
  kolonda kartta "Çözüm yok" ve nedeni yazar.
- Öğrenme yalnız EĞİTİM satırlarından (`setler(...)["egitim"]`),
  uygulama tablonun tamamına; örnekleme yok. Hedef gruplaması `aralik`
  modülünün kategorik birleştirmesini kullanır (en çok 8 grup, grupta en
  az %5 pay); eğitimde 30 satırdan az görülen ya da hiç görülmeyen değer
  "Seyrek" grubuna düşer. Grup etiketi metindir (G1, G2 ...).
- Metinden özellik (dil modeli yok, kodla, bütün satırlarda, sınırsız):
  `<KOL>_SOZCUK` (sözcük sayısı), `<KOL>_SKOR` (sözcüklerin hedef
  WoE ortalaması; eğitim satırlarında 5 katlı katlama dışı, sızıntı
  yok), hedefle anlamlı ilişkili en çok 10 sözcük için `<KOL>_K_<SÖZCÜK>`
  bayrakları, TF-IDF + NMF ile 8 konu ve `<KOL>_KONU` (K1..K8, "Konu
  yok"). Konu için sklearn gerekir; yoksa konu atlanır, not yazılır.
- Yeni kolon adları: `<KOL>_GRP` (hedef ya da seyrek), `<KOL>_ONEK_GRP`,
  `<KOL>_DOLU`; ad çakışırsa sonuna sayı eklenir.
- Durum: `profil.cozum_oneri` (seçenekler, öneri, gerekçe),
  `profil.cozum_secim` (kullanıcının seçimi), `profil.cozum_bilgi`
  (öğrenilen harita, yeni kolonlar, özet). Yeni kolonlar
  `durum["uretilen"]`'e ve `uretilen_kaynak["cozum"]`'a yazılır; seçim
  değişince eski çözüm kolonları silinir. `cozum_kolonlari_ekle` eksik
  çözüm kolonlarını tabloya hesaplar: `analiz_df`, 02.2 `kural_uygula`
  ve 02.3 `kesif_uygula` bunu çağırır. `_ENRICHED` yalnız kural ya da
  keşif bir şey ürettiyse okunur (`uretim_kolonlari`).
- Kart: çözümü olan kontrollerde detay açık gelir, "Çözüm" sütununda
  seçim kutusu ("(önerilen)" işaretli) ve seçilenin açıklaması; Bulgu
  sütununda kolona özgü gerekçe. Gönderim
  `{"dogrulama": {"adim": "veri_profili", ..., "cozum": {kolon: kod}}}`.
  Kilitli halde seçilen çözüm, yeni kolon(lar) ve tek satır özet; grup
  üyeleri, sözcükler ve konular i balonunda.
- Bilinen eksik: çözüm kolonları çalışmanın `ciktilar/uretim_kodu.py`
  dosyasına yazılmaz; platform içinde (analiz, model) hesaplanır.

**02.1 bilgi bulgularının karşılığı (düzeltme, karar)**
- "Bilgi için gösterilir" deyip sonraki hiçbir adımda kullanılmayan
  bulgu kalmadı. Kontrollerin sonucu:
  - Gizli Eksik, Beklenmeyen Negatif, Uç Değer: `SONUC_DUZELT`
    ("Düzeltme seçilir; kolon üretime girer"). Her kolonda düzeltme
    seçilir, önerilen seçili gelir (`kolon_cozum.DUZELTME_SECENEK`,
    `DUZELTME_ONERI`):
    - Gizli Eksik: "Kodu boş say ve bayrak üret" (önerilen; kodun olduğu
      satırlar `<KOL>_KOD` 1/0 bayrağı), "Kodu boş say", "Olduğu gibi
      bırak".
    - Beklenmeyen Negatif: "Negatifleri boş say" (önerilen), "Olduğu
      gibi bırak".
    - Uç Değer: "Olduğu gibi bırak" (önerilen), "Uçları kırp" (sınır
      eğitim satırlarında sıfır olmayan değerlerin %99'u; seyrek kolonda
      sıfırlar sınırı düşürmesin diye).
  - Karışık Eksik Kodlaması (`karisik_eksik`, eşiksiz): sayısal kolonda
    hem boş hücre hem de -1, -9, -99, ... ya da 9999, 99999, ... gibi
    kopuk bir özel kod varsa, kodun payına bakılmadan yakalanır (tek
    satır yeter; `profil_ek.kolon_kontrolleri`, `_gizli_eksik` eşik 0
    ile). Gizli Eksik'te yakalanan kolon burada tekrar gösterilmez; Gizli
    Eksik bulgusu boş hücre sayısını da yazar. Seçenekler Gizli Eksik
    ile aynı (önerilen "Kodu boş say ve bayrak üret"); gerçek negatif
    değerli ya da boş hücresiz kolon yakalanmaz.
  - Dönemler Arası Eksik Sıçraması: `SONUC_KARAR` (Tut / Çıkar),
    `_karar_adaylari`'na girer; Çıkar denen kolon üretime girmez.
  - Sıfır Yoğunluğu: bilgi olarak kalır, işlem yapılmaz ("Bilgi için
    gösterilir; işlem yapılmaz"); metin bunu açıkça söyler.
- Düzeltme yalnız üretime giren kolonlara sorulur (`duzeltme_onerileri`;
  profil teşhisiyle kusurlu kolonlar hariç, kartta "Kolon üretime
  girmez"). Durum: `profil.duzeltme_secim` {kontrol: {kolon: kod}},
  `profil.duzeltme_bilgi` {kontrol: {kolon: {secim, bilgi, kolonlar,
  ozet}}}. Öğrenme `_cozum_ogren` içinde, eğitim satırlarından.
- Uygulama `cozum_kolonlari_ekle` → `_duzeltmeleri_uygula`: analiz
  tablosunun kopyasında, sıra `DUZELTME_SIRA`. Bayrak yoksa
  ham değerden hesaplanır; tekrar uygulamak sonucu değiştirmez. Girdi
  veri seti değişmez; `_ENRICHED` düzeltilmiş değerleri taşır (kural
  adımı düzeltilmiş tablodan üretir). Bayraklar `uretilen` ve
  `uretilen_kaynak["cozum"]`'a yazılır.
- Kart: düzeltme kontrolünün detayı karar anında açık; üstte "Bu
  kontroldeki bütün kolonlar için" seçim kutusu, "Hepsine Uygula" ve
  seçeneklerin açıklaması (bir kez); satırlarda yalnız seçim kutusu
  ("Düzeltme" sütunu). Gönderim `{"duzeltme": {kontrol: {kolon: kod}}}`.
  Kilitli halde seçilen düzeltme, bayrak kolonu ve özet (ör. "Kod -1 boş
  sayılır.", "Sınır 987,7; üstündeki değerler sınıra çekilir.").
- Bilinen eksik: düzeltmeler de `uretim_kodu.py`'ye yazılmaz.

**02.1 ikinci kontrol seti (10 kontrol ve Tarih Kolonu; toplam 25)**
- Hepsi tablonun tamamından, örneklemesiz. Hesaplar `profil_ek.py`
  (`metin_bos_kontrol`, `yazim_kontrol`, `tarih_kod_kontrol`,
  `tarih_sonra_kontrol`, `deger_kaymasi`, `hedef_birebir`,
  `yakin_kopyalar`, `pencere_tutarliligi`, `tutar_adet_uyumu`); ad
  tabanlı olanlar `akis_faz02._ad_kontrolleri` (kolon adı parçaları
  01.2.4.4'ten ÖNCEKİ adlardan, dönem türleri
  `akis_faz01._kolon_donem_turleri`, kullanıcı türünde yön
  `donem_tur.tur_bilgisi`, kolon kartı OLCU ve ISTATISTIK `_kart_alani`).
- Sızıntı (karar, `KARAR_VARSAYILAN_CIKAR` ile Çıkar seçili gelir):
  - Gelecek Penceresi (`gelecek_pencere`): dönem parçasının türü yön
    "gelecek" ya da "iki" (Sonraki, Sonra, Çevre).
  - Hedefle Neredeyse Birebir (`birebir`, eşik `sizinti_auc` %95): iki
    sınıflı hedefte tek kolon AUC (ya da 1 eksi AUC). Sayısal kolonda
    sıra, kategorik kolonda (en çok 50 değer) değerin hedef oranı; boş
    ayrı değer.
- Karar (Tut seçili gelir): Dönemden Sonraki Tarih (`tarih_sonra`; tarih
  tipindeki kolon > satırın dönem sonu, dönem YYYY, YYYYAA, YYYYAAGG
  okunur, kod tarihler sayılmaz), Dönemler Arası Değer Kayması (`kayma`,
  eşik `kayma_kat` 10: sıfır dışı mutlak değerlerin %25, %50, %75'i art
  arda iki dönemde aynı yönde en az bu kat; dönemde en az 30 satır).
  Varsayılan karar `_karar_varsayilan`; kart ve yazarak onay aynı
  varsayılanı kullanır.
- Düzeltme (`DUZELTME_KONTROLLERI`, uygulama sırası
  `kolon_cozum.DUZELTME_SIRA`: gizli, karışık, tarih kodu, metin boş,
  yazım, negatif, uç):
  - Özel Tarih Kodu (`tarih_kod`): yıl < 1901 ya da > 2200 (datetime ya
    da çoğu YYYY-AA-GG metin). "Kod tarihi boş say ve bayrak üret"
    (önerilen, `<KOL>_KOD`), "Kod tarihi boş say", "Olduğu gibi bırak".
  - Metin Olarak Yazılmış Boş (`metin_bos`): `profil_ek.METIN_BOS_DEGERLER`
    (boş, NULL, None, NaN, N/A, NA, #N/A, «-», «?», Bilinmiyor ...; kırpılmış,
    küçük harf). "Boş say" (önerilen), "Boş say ve bayrak üret"
    (`<KOL>_BOS`), "Olduğu gibi bırak".
  - Kategori Yazım Tutarsızlığı (`yazim`): anahtar = kırpılmış, tek
    boşluklu, Türkçe küçük harf, ç ğ ı ö ş ü katlanmış. "Tek yazıma
    çevir" (önerilen; grubun en sık yazımı), "Olduğu gibi bırak". Bilgi
    `{"anahtar": {anahtar: hedef}}`; yeni veride aynı anahtara düşen
    başka yazım da çevrilir.
- Üretime girmez: Neredeyse Aynı Kolonlar (`yakin_icerik`, eşik
  `yakin_kor` %99). Aday kovası: boş sayısı, sıfır sayısı ve z
  ölçekli 5 yüzdeliğin 0,1'e yuvarlanmış imzası (işaret çevrimine
  dayanıklı); kesin korelasyon bütün satırlarla; sabit kat ise ilişki
  "N katı". Gruplar `ayni_gruplar`'a `tur: "yakin"`, id `yakin:<kolon>`
  ile girer; dil modeli seçimi, kalan seçimi ve kopya mantığı birebir
  aynı gruplarla ortak. Kartta Aynı İçerikli ve Neredeyse Aynı ayrı
  satırlarda; grup başlığında "İlişki" yazar.
- Bilgi (`BILGI_KONTROLLERI`, işlem yapılmaz): Pencere Tutarlılığı
  (`pencere`; adı yalnız "Son" türü parçayla ayrılan ardışık pencere
  çiftleri; toplam, adet, en büyükte kısa > uzun, en küçükte kısa <
  uzun; toplam ve adette negatifi olan kolon girmez; ortalama girmez),
  Tutar ve Adet Uyumsuzluğu (`tutar_adet`; adı tek parçayla ayrılan
  çiftler: adet 0 ya da boşken tutar 0 dışı, en büyük < ortalama).
- Uygulanmadı sebepleri kartta yazar (dönem yok, tek dönem, dönem tarih
  okunamadı, tarih kolonu yok, metin kolon yok, hedef iki sınıflı değil,
  anlam türü onaylı dönem parçası yok, eşleşen çift yok).
- Tarih Kolonu (`tarih`, `SONUC_GIRMEZ`, çözümlü): `sfa.profil_cikar`
  datetime tipindeki kolonu kimlik ve kardinalite kontrollerine sokmaz
  (önceden 50'den fazla farklı tarihi olan kolon Kardinalitesi Aşırı
  Yüksek'e düşüyordu), `teshis["tarih"]`'e yazar (TYPE "date"). Ham tarih
  üretime girmez (`kusurlu_kolonlar`, 03.3 `_dusurulecek_kume`), genel ek
  kontrollere girmez; Özel Tarih Kodu ve Dönemden Sonraki Tarih
  kontrollerine girer (`ek_kontroller(tarihler=...)`), Özel Tarih Kodu
  düzeltmesi de sorulur (`_teshis_kusurlu` tarihi saymaz).
  - Çözüm `_tarih_onerileri`: dönem tarih olarak okunabiliyorsa "Dönem
    sonuna gün farkı üret" (önerilen) ve Çıkar; değilse yalnız Çıkar.
    Eksik oranı yüksek ya da sabit tarih kolonunda bu çözüm yok.
  - `kolon_cozum.gun_farki`: `<KOL>_GUN` = satırın dönem sonu eksi tarih
    (gün; geçmiş pozitif, gelecek negatif). Öğrenme yok; bilgi
    `{"donem": kolon}`. `cozum_kolonlari_ekle` düzeltmelerden SONRA
    hesaplar (kod tarihler boşsa gün farkı da boş).
  - Karar kartında Çıkar denen kolonun çözümü üretilmez (`_cozum_ogren`):
    Dönemden Sonraki Tarih'te Çıkar denen tarihin `_GUN` kolonu da yok.
  - Kart bulgusu: en eski ve en yeni tarih (kod tarihler hariç).

**02.1 hangi satırlarla çalışır**
- VERİ PROFİLİ VE KALİTE TABLONUN TAMAMINDA (train, val, test ve OOT
  birlikte): `profil_hesapla` bütün kontrolleri (temel dört, ek kontroller,
  ad tabanlı, tarih, hedef özeti, tekrar eden satır, eksik değer sekmesi,
  kolon özeti) bütün satırlarda yapar; yalnız testte görülen bir veri
  sorunu da yakalanır.
- HEDEFLE İLGİLİ ÖLÇÜMLER VE ÖĞRENİLENLER YALNIZ TRAIN (MS) SATIRLARINDAN
  (`egitim_maskesi`, `setler()["egitim"]`; val, test ve OOT hariç):
  Hedefle Neredeyse Birebir (`ek_kontroller(hedef_maske=...)`), neredeyse
  aynı grupta ayırma gücü, çözümler (gruplama, metin, dolu bayrağı testi),
  kırpma sınırı. Kararlar ve düzeltmeler onayda bütün satırlara aynı
  şekilde uygulanır. Bölme okunamazsa bunlar da bütün satırlarla.
- Değişken üretimi ve sonrası Train'de: üretilen değişkenlerin teşhisi
  (`_uretilen_profili`), SFA, aralıklar, 02.2 dönüşüm parametreleri,
  doldurma değerleri; val ve test Train'de öğrenilenle dönüştürülür.
- `p["profil_kapsam"] = {train: False, hedef_train, satir, toplam,
  train_satir}`; 02.1 metni ve kartın i balonu bunu söyler.

**02.1 öneri kaynağı: KARMA (kod + dil modeli)**
- GÜNCEL KURAL (aşağıdaki "dil modelinden" bölümünün yerine geçer): önerilerin
  çoğunu KOD verir, kolonun kendi sayılarına bakarak (`_veri_onerileri`,
  `p["veri_oneri"]`, kaynak `"kod"`, gerekçe sayılarla). Dil modeli yalnız
  `LLM_KONTROLLERI` = gelecek_pencere, birebir, tarih_sonra, gizli_eksik,
  karisik_eksik ve aynı içerikli gruplar (`_ayni_gruplari`, değişmedi).
  Çözümler dil modeline sorulmaz (kolon_cozum testleri, kaynak "kod").
- Kod kuralları (sabitler `akis_faz02` başında):
  - Neredeyse Sabit: eğitimde baskın değer dışında `BASKIN_MIN_SATIR` (30)
    satırdan az: Çıkar; hedef oranı iki grupta `BASKIN_KAT` (1,5) kat ya da
    daha farklı: Tut; değilse Çıkar. Hedef iki sınıflı değilse Tut.
  - Dönemde Boş ya da Sabit: son dönem etkileniyorsa Çıkar; yalnız ilk
    dönemler ve en çok üçte biri: Tut (kolon sonradan eklenmiş); değilse Çıkar.
  - Eksik Sıçraması: eksik arttı ve %50 ya da üstü: Çıkar; değilse Tut.
  - Değer Kayması: kat 10'un kuvvetine yakın (log10 farkı ≤ 0,05): Çıkar
    (birim değişikliği); değilse Tut.
  - Uç Değer: en büyük / %99'luk ≥ `UC_KIRP_KAT` (100): kırp; değilse bırak.
  - Beklenmeyen Negatif: dolu satırların %5'inden azı: boş say; değilse bırak.
  - Metin Olarak Yazılmış Boş: pay ≥ %5: boş say ve bayrak; değilse boş say.
  - Yazım Tutarsızlığı: tek yazım.
  - Ondalık: adda KOD, CODE, CD, NO, ID, KIMLIK, NUMARA, NUM parçası varsa
    bırak; tam sayılıysa tam sayıya çevir; değilse yuvarla.
- Dil modeline ulaşılamazsa LLM kontrollerinde kural önerisi ("Dil modeli
  önerisi alınamadı…"); kod kontrollerinde kural hesaplanamazsa "Kural
  önerisi.". Kartta öneri çipinin altında kaynak: "Veriden hesaplandı",
  "Dil modeli" ya da "Kural"; özette kaynak sayımı.
- Log satırındaki `dil modeli` sayımında `kod` = kodla verilen öneri sayısı.
- KAYNAK KARTTA AÇIK: kontrol satırında `oneri_kaynagi` ("dil modeli" ya da
  "kod"). Kararlar sekmesinde her bölüm başlığında kaynak çipi ("Öneriyi dil
  modeli verir (kolonun anlamından)" / "Öneriyi kod verir (kolonun
  sayılarından)"; Tut ya da Çıkar'da kontrollere göre ikisi birden; çözüm ve
  gruplarda kendi notu). Her satırda "Kaynak: Dil modeli", "Kaynak: Kod
  (kolonun sayılarından)" ya da "Kaynak: Kod, sabit kural (dil modeline
  ulaşılamadı)"; çok kontrollü Tut ya da Çıkar satırında her gerekçede
  kontrol, önerisi ve kaynağı. Bayraklı seçenekler (kod_bos_bayrak,
  metin_bos_bayrak) kullanıcı kararıyla olduğu gibi kaldı.
- ÖNERİ EŞİKLERİ EŞİK FORMUNDA (`PROFIL_ONERI_ESIKLERI`, `PROFIL_ESIKLERI`'ne
  eklenir; formda "Öneri Eşikleri" başlığı altında, satırda `grup: "oneri"`):
  `baskin_min_satir` (30), `baskin_kat` (1,5 kat), `donem_tut_pay` (%35),
  `sicrama_cikar` (%50), `uc_kirp_kat` (100 kat), `negatif_bos_pay` (%5),
  `metin_bayrak_pay` (%5). Kolonun yakalanmasını değiştirmez, yalnız öneriyi.
  `_veri_onerileri` değerleri `profil_esikleri(durum)`'dan okur; modül
  sabitleri yalnız varsayılan. Açıklamalar `PROFIL_ESIK_ACIKLAMA`'da; ilgili
  kontrollerin "Yakalanırsa" metinleri öneri kuralını ve eşiğin adını söyler.
  Değer kaymasındaki "10'un kuvvetine yakın" toleransı (log10 farkı 0,05)
  formda değil.

**02.1 önerileri kolon bazında dil modelinden (ESKİ, karma ile daraltıldı)**
- 02.1'deki her kolon bazlı seçimin ÖNERİSİ dil modelinden
  (`llm.profil_oneri_sec`, `_profil_llm_onerileri`, `p["llm_oneri"] =
  {kontrol: {kolon: {oneri, gerekce, kaynak, imza}}}`): Tut / Çıkar
  kararları (`KARAR_KONTROLLERI`: gelecek penceresi, hedefle birebir,
  dönemden sonraki tarih, neredeyse sabit, dönemde boş ya da sabit, eksik
  sıçraması, değer kayması), bütün düzeltmeler (`_duzeltme_ham`) ve iki ya
  da daha çok seçenekli çözümler (gruplama, metin, dolu bayrağı, gün farkı).
  Her öğede kolon adı, açıklama, ölçü, tip, boş oranı, bulgu metni,
  seçenekler (açıklamalarıyla) ve kural önerisi gider; 40'lık parçalar 3
  eşzamanlı. Geçersiz seçim alınmaz; dil modeline ulaşılamazsa kural
  önerisi (`kaynak: "kural"`). Aynı bulgu, seçenek, açıklama ve kural
  imzasıyla alınmış öneri tekrar sorulmaz.
- Çözüm önerileri gruplardan ÖNCE hesaplanır; dil modeli önerisi
  `cozum_oneri[kolon]["oneri"]` ve `gerekce`'ye yazılır (kural gerekçesi
  `kural_gerekce`). Karar varsayılanı `_karar_varsayilan` /
  `_karar_cikar_sebebi` (bir kolon birden çok karar kontrolündeyse biri
  Çıkar diyorsa Çıkar); aynı içerikli grup sıralaması da bunu kullanır.
- GEREKÇE KURALI (`SISTEM_PROFIL_ONERI`): gerekçe o kolonun kararıdır;
  kolonun adından ya da açıklamasından çıkan anlam, bulgudan en az bir
  sayı ve seçeneğin bu kolonda ne sağladığı. İlke cümlesini kopyalayan ya
  da sayısız koşullu cümle ("…yorsa") olan gerekçe `llm._ilke_kopyasi` ile
  alınmaz (öneri kalır, gerekçe boş: kartta "Gerekçe verilmedi.").
- ÖNCEKİ SEÇİMLER ÖNERİYİ EZMEZ: onayda `secim_sapmalari` yalnız öneriden
  farklı seçilenleri `p["secim_sapma"] = {karar, cozum, duzeltme, ayni}`
  olarak kaydeder. `profil_hesapla` profili yeniden çıkarınca
  `profil_karar`, `cozum_secim`, `duzeltme_secim`, `ayni_secim` YALNIZ bu
  sapmalardan (hâlâ geçerli olanlar) kurulur; gerisi yeni öneriyi alır.
  `secim_sapma` olmayan eski oturumda hiçbir eski seçim taşınmaz.
- Kart satırlarında öneri ve kaynağı ayrı: karar satırında
  `karar_oneri` (bu kontrolün önerisi), `karar_oneri_kolon` (kolonun
  birleşik önerisi), `karar_kaynak`, `karar_gerekce` (kural ise
  `KARAR_KURAL_GEREKCESI`); düzeltme ve çözüm alanında `kaynak`.

**02.2 Geleneksel Değişken Üretimi (yeni yapı, `fe_agent/geleneksel.py`)**
- BİRİM: pencere ailesi (aynı ölçünün farklı pencereleri; addaki pencere
  parçası `L30D`, `3M` gibi; 01.2.4 dönem türü varsa yalnız geçmişe bakan
  pencere; gün sayısıyla sıralı), aile dışı tek kolon (sayısal ya da
  kategorik), anlamlı kolon çifti (gelen ve giden, tutar ve adet, alt kırılım
  ve toplam; adın tek parçasıyla ayrılan, en çok 400) ve satır düzeyi.
- GİRMEYEN (kod belirler, nedeniyle): hedef, kimlik, dönem, `_SPLIT`; süreç
  dışı ve 02.1'de üretime girmeyen; tarih tipi; boş ya da tek değerli;
  0/1 bayrak; 200'den çok değerli metin.
- KATALOG (`KATALOG`, 28 dönüşüm): tek değişkenli (log, işaretli log,
  karekök, Yeo-Johnson, uç kırpma, sıra, z-skor, robust ölçek, işaret, sıfır
  bayrağı, eşik bayrağı, eşit frekans dilimi, segment içi yüzdelik ve
  sapma), pencere ailesi (oran, fark, normalize oran, büyüme, eğim,
  değişkenlik katsayısı), çift (net, oran, ortalama tutar, pay), kategorik
  (frekans, one-hot, WoE, hedef ortalaması), satır (eksik sayısı ve oranı).
  Mevcut 5 dönüşüm (log, rank, winsor, oran, fark) aynı adlarla kaldı
  (`__LOG`, `__RANK`, `__WNS`, `__DIV__`, `__MINUS__`).
- `uygunluk`: dönüşüm birimde mümkün mü ve değilse neden (negatif değer,
  farklı değer sayısı, pencere sayısı, hedef iki sınıflı mı, segment kolonu
  var mı). Dil modeli ve sohbet yalnız mümkün kodları seçebilir.
- ÖNERİ: `llm.geleneksel_oneri_sec` (arka plan işi, üç tur; aşağıda);
  alınamazsa `kural_onerisi` (veriye bakan). Aynı imzalı birimde
  önceki dil modeli önerisi tekrar sorulmaz. Onayda `geleneksel["sapma"]`
  (öneriden farklı seçimler) saklanır; yeniden planda korunur.
- ÖĞRENME: hepsi train satırlarından; WoE ve hedef ortalaması train'de kat
  dışı (5 kat, sıra tabanlı katlar), val ve test tam train haritasıyla.
  Her kolonun kod satırı (`uretim_kodu.py`, `_kod_bloklarini_uygula`)
  öğrenilen parametreleri gömülü taşır; geri dönülünce tablo bu satırlarla
  kurulur (WoE / hedef ortalamasında train satırları da tam haritayla).
- KART (`akis_faz03.geleneksel_karti`, tip `geleneksel`, `gelenekselKartiEkle`):
  solda sekmeler Uygulanacak / Uygulanmayacak / Üretime Girmeyen, arama,
  birim açılınca kolonlar, pencereler, sayılar, öneri ve gerekçe, kaynak,
  tıklanabilir dönüşümler (eşik ve segment parametre satırıyla),
  uygulanamayanlar ve nedeni. Sağda sohbet (`/geleneksel_sohbet`,
  `llm.geleneksel_sohbet`): cevap ve değişiklik önerileri; Uygula, Vazgeç,
  Hepsini Uygula. Konuşma `geleneksel["sohbet"]`'te. Onay:
  `{"dogrulama": {"adim": "kural", "karar": {birim id: {"sec", "param"}}}}`.
- `kural_uygula`: önceki kural ve keşif üretimi silinir, yeni kolonlar UPDT
  veriye (02.2) yazılır; sözlük satırları `geleneksel["sozluk_ek"]`
  (`amp.updt_sozluk_ek` 02.2 ve sonrasında ekler).
- MODEL TÜRÜ (`geleneksel["model_turu"]`, varsayılan "agac": platformun
  modeli HistGradientBoosting). Ağaçta `AGAC_GEREKSIZ` (log, işaretli log,
  karekök, Yeo-Johnson, uç kırpma, sıra, z-skor, robust, dilim, işaret,
  sıfır, eşik) seçilemez: ağaç tek kolonun sıralamayı koruyan dönüşümünden
  etkilenmez, eşiği kendisi bulur (`model_mumkun`). Kartta Ağaç / Doğrusal
  seçimi; değişince `/geleneksel_model` önerileri o türe göre yeniden alır
  (tür başına öneri önbelleği `oneri_tur`), sapmalar o türde geçerliyse kalır.
- KOLON ÇİFTİ GRUBU: aynı iki aileden (ya da aynı iki kolondan) gelen
  çiftler tek birim (`ciftler` listesi; gelen ve giden tutarın 8 penceresi
  bir birim). Dil modeline giden birim sayısı bu sayede azalır.
- DİL MODELİ: birim başına tek satır; parça, tur ve süre için aşağıdaki
  "tam dil modeli kapsaması" bölümüne bakın (eski 240 sn bütçe kalktı).
- SOHBET: kullanıcının mesajı sınırlayıcının DIŞINDA (talimattır); plan ve
  kolon bilgisi içinde (veri). Plan bütün birimler kısa (id, ad, seçili);
  mesajda adı ya da kolonu geçen en çok 40 birim ayrıntılı (açıklama, sayılar,
  mümkün kodlar). Dönüşümlerin uzun açıklaması (`ACIKLAMA_UZUN`: ne yapar,
  örnek, ne zaman) gider; dönüşüm sorularına cevap verir. Boş cevapta
  açıklayıcı metin.
- KART: "Dönüşümler ne yapar?" tablosu (ne yapar, örnek, ne zaman işe yarar,
  bu modelde kullanılabilir mi), birimde "Seçili dönüşümler ne yapar",
  ağaçta gereksizler tek satırda ortak nedeniyle. Sohbet paneli kırmızı
  başlıklı, platform sohbet balonlarıyla. Kart kendi onay düğmesini taşır
  (`KENDI_DUGMELI_KARTLAR`): genel "Onayla ve Uygula" çıkmaz (karttaki
  değişiklikleri göndermeden onaylardı).

**02.2 aşamalı karar, tam dil modeli kapsaması, aileler arası (son hâl)**
- AŞAMA (`geleneksel.ASAMA`, `ASAMA_ADI`, birimde `asama`): 1 kolonun
  kendi dönüşümü (tek kolon ve kategorik kodlar), 2 aile içi (pencereler
  arası: oran, fark, normalize oran, büyüme, eğim, değişkenlik, art arda
  artış, en yoğun dönem payı), 3 aileler arası (çift, grup, segment, satır,
  dil modelinin ya da sohbetin bulduğu aileler arası birimler). Tek kolon
  birimi 1, aile 2, diğerleri 3. Dil modeli her birimde aşama gerekçesini
  ayrı yazar (`g1`, `g2`, `g3`); kartta ve Öneri Özeti'nde aşamaya göre.
- KATALOG 36 dönüşüm. Yeni: kare terimi, iş kuralı kovaları (`kova`,
  param `sinirlar`), segment medyanına oran (`grup_oran`, param `segment`),
  art arda artış sayısı (`ardisik`: pencerelerin arasındaki dönemlerde
  günlük ortalamanın eskiden yeniye kaç kez arttığı, en az 3 pencere),
  en yoğun dönem payı (`en_yogun`), çarpım (`carpim`), kategori kesişimi
  (`kesisim`: hedef iki sınıflıysa kat dışı WoE, değilse frekans),
  yoğunlaşma (`yogunlasma`: HHI ve en büyük pay). Ağaçta gereksizlere kare,
  kova ve çarpım eklendi. Parametre doğrulaması tek yerde
  (`param_temizle`): eşik, kova, segment, grup_oran.
- YOĞUNLAŞMA BİRİMİ (`grup:`): aynı toplamın en az iki alt kırılımı (alt
  kırılım ve toplam çiftlerinden); toplamın ailesine göre tek birim.
- AİLELER ARASI (`arasi:`): `llm.geleneksel_arasi_oner` aile ve tek kolon
  birimlerinin bir satırlık özetini görür, ilişki önerir (oran, fark,
  çarpım, kesişim). Kod doğrular ve kurar (`arasi_birimleri`,
  `arasi_ekle`): aile ile aile aynı günlü pencereleri eşler (ortak pencere
  yoksa olmaz), aile ile tek kolon her pencereyi o kolonla, kesişim yalnız
  iki az değerli (en çok 20) kategorikte; kodun bulduğu çift ve var olan
  birim tekrar kurulmaz; en çok 60 birim. Öneriler `geleneksel["arasi_dm"]`
  ve imza (`arasi_imzasi`, aile ve tek kolon id'leri; model türüne bağlı
  değil) ile saklanır; imza aynıysa yeniden planda tekrar sorulmaz. Sohbet
  de "yeni" listesiyle ilişki önerebilir; kurulan birim
  (`geleneksel_sohbet_birimleri`, `arasi_sohbet`, kaynak "sohbet") kartta
  belirir, eklenmesi Uygula ile.
- TAM KAPSAMA: kart dil modeli bütün birimlere karar verince açılır.
  `kural_plan` öneriyi ARKA PLAN İŞİ olarak başlatır
  (`geleneksel.oneri_isi_baslat`, bellekte `_ISLER`); kart `bekliyor`
  alanıyla bekleme ekranı gösterir (`gelenekselBekleKarti`) ve
  `/geleneksel_oneri_durum`'u 3 sn'de bir yoklar. İş bitince
  `akis_faz03.geleneksel_is_durumu` sonuçları birleştirir (öneri, aileler
  arası birimler, karar, `oneri_tur`) ve kart açılır. Sunucu yeniden
  başladıysa (iş bellekte yok) iş yeniden başlar. `llm.geleneksel_oneri_sec`
  üç tur: 12'lik parçalar, cevapsız kalanlar 4'lü, sonra teker teker
  (`GELENEKSEL_TURLER`), 6 eşzamanlı (`GELENEKSEL_PARALEL`, kendi havuzu),
  çağrı başına 180 sn, bütün iş en çok 1.800 sn. Üç turda da alınamayan
  birim kod önerisiyle kalır ve `dm_yok` ile işaretlenir. Ayrıştırılamayan
  cevabın ilk 300 karakteri log'a yazılır.
- KAYNAK (`oneri[id]["kaynak"]`): "dil modeli", "sohbet", "kural" (`dm_yok`
  ise dil modeli cevap vermedi), "secenek yok" (bu model türünde birimde
  uygulanabilen dönüşüm yok; dil modeline sorulmaz; ağaçta sayısal tek
  kolonların çoğu, segment kolonu yoksa). Kartta "Dil Modeli Kararı" karosu
  dil modeli ve sohbet kararı / sorulan birim (seçeneksizler hariç);
  tıklanınca Öneri Özeti.
- ÖNERİ ÖZETİ sekmesi: her birimde aşama, birimi bulan (kod, dil modeli,
  sohbet), öneriyi veren, önerilen dönüşümler, aşama gerekçeleri; süzgeç
  (bütün, dil modeli, kod, cevap vermedi, birimi dil modeli ya da sohbet
  buldu) ve aşama süzgeci; üstte sayım cümlesi.
- KART: "Dönüşümler ne yapar" tablosu her zaman açık, aşamaya göre
  gruplu; "Bu modelde" sütunu tek satır (tablo en az 840 px, dar ekranda
  yatay kayar). Liste aşama süzgeçli; birimde çipler ve seçilebilen
  dönüşümler aşamaya göre; kova sınırları ve medyan segmenti parametre
  satırları.
- YENİ SOHBET: sohbet başlığında "⟳ Yeni Sohbet" (`/geleneksel_sohbet_temizle`):
  `geleneksel["sohbet"]` ve kart verisindeki sohbet boşalır; dil modeli
  sonraki mesajda önceki konuşmayı bağlam olarak görmez. Plan, kararlar ve
  sohbetten kurulmuş aileler arası birimler değişmez; uygulanmamış öneriler
  kaybolur. Kilitli kartta düğme yok.
- TOPLU DEĞİŞİKLİK: genel istekler ("uç kırpma istemiyorum", "ailelere eğim
  ekle") dil modelinden `toplu` kaydıyla gelir: {islem ekle | cikar, kodlar,
  kapsam {tur, asama, ad, tip}, param, neden}. `geleneksel.toplu_genislet`
  karttaki güncel kararlara göre kapsama uyan ve etkisi olan birimleri bulur
  (çıkarmada kodun seçili olduğu, eklemede bu model türünde mümkün olup
  seçili olmadığı; mümkün olmayanlar `atlanan`). Kartta tek öneri satırı
  ("Toplu: N birim (kapsam)"), Uygula bütün birimlere uygular. Dil modeli
  hiçbir değişiklik vermezse `niyet_bul` mesajdan kod ile okur: TEK bir
  dönüşüm adı (katalog adı ya da `_ES_AD` eşanlamlısı, Türkçe ekleriyle) ve
  açık bir fiil (istemiyorum, çıkar, kaldır, olmasın / ekle, olsun);
  birden çok ad ya da karışık istek dil modeline kalır. Cevap boşsa
  `toplu_cevap` kısa metin kurar.
- CEVAP METİN OLMALI: dil modeli cevaba true, false, sayı ya da üç harften
  kısa değer yazarsa cevap yok sayılır (düz metin denemesi ya da toplu
  cevap); önceki sürümde ekranda "true" görünüyordu.
- SOHBET SAĞLAMLIĞI: JSON'da cevap boşsa ham metin düşünme blokları
  silinerek kullanılır; o da JSON ise aynı istek düz metin istemiyle
  (`SISTEM_GELENEKSEL_DUZ`) bir kez daha sorulur; ham cevabın başı log'a
  yazılır.
- ÜRETİLEMEYEN liste maddeleri (kural tabanlı değişken üretimi listesi; dosyası depodan çıkarıldı): ham işlem
  verisi gerektirenler (6.1 toplama, ayrı değer sayısı, aktif gün, 6.4
  yakınlık ve sıklık, 6.5 saat ve takvim payları, mevsimsellik) tablo
  zaten toplanmış geldiği için; sıralı ve hiyerarşi kodlaması (sıra ya da
  eşleme bilgisi yok); grup bazlı doldurma (ağaç boşluğu kendisi işler,
  02.1 doldurmayı kapsar); çok sınıflı kodlamalar (hedef iki sınıflı).
  Eksik işareti, doldurma, nadir kategori birleştirme 02.1'de; hedefe göre
  ve monoton aralıklar SFA'da.

**02.2 katkı ölçümü: kararlar ve gerekçeler sayıya dayanır**
- `geleneksel.katki_olc`: her birimde bu model türünde seçilebilen her
  dönüşüm (eşik ve kova hariç: parametreleri iş kuralından) yalnız eğitim
  satırlarında, örneklemesiz uygulanır ve ölçülür: üretilen kolonların en
  iyi IV'si (`iv_hesapla`: 10 eşit frekanslı aralık, aynı değerler tek
  aralıkta, boş ayrı aralık; kategorikte her değer bir aralık; 0,5
  düzeltmeli), kaynak kolonların en iyi IV'sine göre artış, en iyi kolonun
  kaynak kolonlarla sıra ilişkisi (Spearman) ve dönüşümler arası benzerlik
  (`benzer`: aynı sırada olan başka dönüşüm, ör. aynı pencere çiftinde oran,
  normalize oran ve büyüme). Segment dönüşümleri hedefle ilişkisi en yüksek
  segment kolonuyla ölçülür. Kategorik tek kolonda artış yerine IV'nin
  kendisi (kolon modele ancak kodlanarak girer). Sıralamayı koruyan
  dönüşümde IV değişmez (ağaçta gereksiz olmanın sayısal karşılığı).
- Eşikler: `KATKI_ARTIS` 0,02 (IV artışı), `KATKI_ILISKI` 0,95 (kaynakla ya
  da başka dönüşümle bu kadar aynı sıradaysa yeni bilgi yok),
  `KATKI_DILIM` 10. `katki_degerli` bu eşiklerle karar verir.
- Saklama: `geleneksel["katki"]` (birim başına, `imza` ve `KATKI_SURUM`
  ile); `katki_eksik` eksik ya da eskimiş birimleri (model türü
  değişince yeni kodlar) bulur, yalnız onlar ölçülür. Öneri imzası
  (`_oneri_imza`) ölçüm sürümünü içerir: sürüm değişince öneriler yeniden
  alınır.
- Arka plan işi önce ölçer (`evre` "olcum", bekleme kartında "Dönüşümlerin
  katkısı ölçülüyor: n / toplam birim"), sonra dil modeline ölçümle sorar,
  sonra aileler arası birimleri kurar ve onları da ölçer. Ölçüm hatası işi
  durdurmaz (dil modeli ölçümsüz karar verir; log'a yazılır).
  `_veri_al(durum)` tabloyu ve eğitim maskesini tembel okur (model türü
  değişince ve iş yeniden başlarken).
- Dil modeli istemi: her birimde "katkı" satırı; kararı bu sayılara
  dayandırması, gerekçede sayıları ve dönüşümün yakaladığı davranışı
  yazması, "bilgi katar" gibi sayısız cümle yazmaması istenir. Sohbette
  ayrıntılı birimlere ölçüm eklenir.
- `olcum_ekle`: her öneriye kodun sayılı gerekçesi (`olcum`,
  `olcum_secilmeyen`, `katki_gerekcesi`); dil modelinin gerekçesinde hiç
  sayı yoksa `sayisiz` ve kartta gösterilmez, yerine ölçüm yazar.
  `kural_onerisi(b, model_turu, katki)`: ölçüm varsa değerli olanları
  IV sırasıyla seçer, birbirinin aynısı olanlardan yalnız IV'si yüksek
  olanı tutar.
- Kart: birimde "Ölçüm" tablosu (dönüşüm, kolon sayısı, en iyi IV, kaynağa
  göre, kaynakla ilişki, değerlendirme: Yeni bilgi / Kaynakla aynı bilgi /
  X ile aynı bilgi / Belirgin artış yok, seçili); Öneri Özeti'nde "En iyi
  IV artışı" sütunu.
- Süre (test makinesi): 200 bin satırda 4 pencereli aile ve iki tek kolon
  2,3 sn. Satır ve birim sayısıyla doğrusal artar; log'da "02.2 katkı
  ölçümü: n birim, s sn".

**02.2 bütün pencere çiftleri ve dönem parçaları (aile içi, 2. aşama)**
- `oran` ve `fark` (adları "sıradaki pencere çifti"; eski 02.2'deki ratio ve
  delta) yalnız gün sırasında komşu çiftler: 3/7, 7/14, 14/30.
- `oran_tum`, `fark_tum`: bütün çiftler (n pencerede n(n eksi 1)/2 kolon;
  komşu çiftler `oran` / `fark` ile aynı adlı, ikisi seçilirse bir kez
  üretilir). En az 3 pencere.
- `donem`, `donem_pay`, `donem_oran`: birikimli pencerelerin arasındaki
  dönemler (1. dönem en kısa pencere, k. dönem x_k eksi x_(k eksi 1), günleri
  önceki pencere + 1 ile bu pencere arası). Adlar `AILE__DNM_4_7` (değer),
  `AILE__DPAY_1_3` (en uzun pencere içindeki pay, ilk dönem dahil),
  `AILE__DORAN_1_3__4_7` (sıradaki iki dönemin günlük ortalamaları oranı).
  (3 eksi 7) / (3 eksi 14) gibi farkların oranı `DORAN` ile aynı sırayı
  verir (testte sıra ilişkisi 0,9999). Yalnız toplanabilir ve negatif
  olmayan ölçüde.
- Katkı ölçümü bu kodları da ölçer; aynı sırada olanlardan (ör. oran ile
  oran_tum) IV'si yüksek olan seçilir. Benzerlik en iyi kolonlar arasında
  ölçülür.

**02.2 kararlar kalıcı, çipler tıklanır, model türü değişince kart kapanmaz**
- Birim satırındaki çipler düğme: yeşil (seçili) tıklanınca kaldırılır;
  önerilip kaldırılan üstü çizili kesik kenarlı kalır, tıklanınca geri
  eklenir (öneri parametresiyle); öneride olmayıp sizin eklediğiniz yeşil
  ve kesik kenarlı. Çipe tıklamak birimi açmaz (birim adına tıklayınca
  açılır).
- KAYIT: karttaki her değişiklik 600 ms sonra `/geleneksel_karar_kaydet`
  ile sunucuya yazılır (`akis_faz03.geleneksel_karar_kaydet`): karar ve
  sapma. Sohbet isteği, model türü isteği ve kart açıkken yoklama da
  ekrandaki kararı taşır ve önce kaydeder.
- SAPMA artık FARK: birim başına {ekle, cikar, param} (`sapma_hesapla`).
  `_karar_kur` öneriye farkı uygular, böylece model türü ya da öneri
  değişince de istek geçerli kalır. `sapma_birlestir`: o model türünde
  seçilemeyen kodlardaki eski istekler korunur (doğrusalda uç kırpmayı
  kaldırıp ağaca geçip dönünce kaldırma kalır). Eski biçim ({sec, param})
  birimin kararını olduğu gibi değiştirir.
- MODEL TÜRÜ DEĞİŞİMİ: iş başlarsa kart KAPANMAZ (`bekliyor.ilk` false);
  üstte şerit ("Yeni model türü için dil modeli önerileri alınıyor ...
  Seçimleriniz korunuyor"), iş bitince kart yeni önerilerle ve
  farklarınızla yeniden çizilir. Bekleme kartı yalnız ilk açılışta.

**02.2 sohbet: toplu işlerde cevap ve öneri ölçümden, kod kurar**
- ÖLÇÜME DAYALI TARAMA: "değer katanları ekle" / "değer katmayanları
  çıkar" istekleri (dil modelinin `arac`: katki_tara / katki_ele ya da
  `analiz_niyeti`; mesajda tek bir dönüşüm adı geçiyorsa `niyet_bul`
  önceliklidir) birimleri dil modeline seçtirmez: `katki_tara` bütün
  birimlerin ölçümüne bakar. Ekle: seçili olmayan, `katki_degerli` ve
  seçili bir dönüşümle aynı sırada olmayan kodlar. Çıkar: seçili olup
  yeni bilgi taşımayan ya da seçili ve IV'si daha yüksek bir dönüşümle
  aynı sırada olan kodlar. Dönüşüm başına bir toplu öneri.
- TOPLU CEVAP KODDAN: toplu değişiklikte cevap `toplu_cevap(degisiklikler,
  katki)`: "Öneri: X N birimden çıkarılsın (kapsam)" + `katki_etkisi`
  (ölçülen birim sayısı, IV artışı ortalaması ve en çoğu, yeni bilgi
  taşıyan birim sayısı; çıkarmada kaybolacak bilgi uyarısı) + "Plan henüz
  değişmedi; Uygula'ya basınca kararlara aktarılır." Dil modelinin metni yalnız
  sayı içeriyor ve "kaldırıldı, eklendi, uygulandı" demiyorsa eklenir.
  Değişiklik yoksa durumu kod yazar.
- Kapsam metni Türkçe; bütün türler ve aşamalar "bütün birimler".
- Öneri satırında "Birimleri göster (N)" açılır listesi.
- MONOTON (log, işaretli log, karekök, Yeo-Johnson, kırpma, sıra, z-skor,
  robust): IV'leri kaynakla aynı. Doğrusal modelde katkıları ölçekle ilgili
  ve IV ile ölçülemez: tarama bunları eklemez ve çıkarmaz, kural eski
  (çarpıklık, uç değer) mantığıyla seçer, ölçüm tablosunda "IV ile
  ölçülmez (ölçek dönüşümü)", toplu cevapta bu açıklanır.
- İstem: önerilen değişiklik için "kaldırıldı / eklendi" denmez; ölçüme
  dayanmayan performans iddiası yazılmaz.

**02.2 sohbet: "yapıldı" yalanına ve metinde kalan önerilere karşı**
- ONAY: kısa onay mesajı ("evet", "olur", "tamam", "ekle bence de",
  "uygula"; `ONAY` deseni) yazılırsa ve son cevapta bekleyen öneri varsa
  kart önerileri uygular, isteğe `uygulanan` sayısını koyar; sunucu dil
  modelini çağırmaz, "Önceki mesajdaki N öneri kararlara aktarıldı" yazar ve
  kararı kaydeder.
- METİNDE KALAN ÖNERİ: dil modeli bir dönüşümü yalnız metinde önerirse
  (yapılandırılmış değişiklik yok) ve kullanıcı bir eylem istediyse
  (`eylem_mi`), metindeki dönüşümler (`niyet_bul(..., coklu=True)`) toplu
  öneriye çevrilir. Onay mesajında yapılandırılmış öneri yoksa önceki
  cevabın metni kullanılır. Açıklama sorularında ("eğim nedir") metinden
  öneri çıkarılmaz.
- YAPILDI YALANI: dil modeli hiçbir değişiklik vermeden "eklendi,
  eklenmiştir, kaldırıldı, uygulandı" derse (`yapildi_der`) cevap kodla
  değiştirilir: "Bu mesajla planda hiçbir değişiklik yapılmadı ...". Toplu
  cevaba dil modelinin metni yalnız "yapıldı" demiyorsa eklenir.
- Atlanan sayısı yalnız birimde olabilen ama bu model türünde gereksiz
  olan dönüşüm için sayılır ("N birimde bu model türünde gereksiz olduğu
  için eklenmez").

**02.2 kart düzeni ve sohbet hafızası**
- DÜZEN: model türü üstte; altında iki sütun: solda "Dönüşümler ne yapar"
  (`.gl-kat-sutun`; 3 sütun: dönüşüm, ne yapar + örnek + ne zaman, bu
  modelde; en az 440 px), sağda kararlar (`.gl-sol`: Uygulanacak,
  Uygulanmayacak, Üretime Girmeyen, Öneri Özeti). Sohbet (`.gl-sag`) altta,
  tam genişlikte, 440 px yükseklikte (mesajlar kendi içinde kayar). 1.000
  px altında tek sütun, sohbet 480 px. (Önceki tur: sohbet sağda sol sütun
  boyunca uzuyordu; boş ve uzun durduğu için kaldırıldı.)
- HAFIZAYI SİL: sohbet başlığında "Hafızayı Sil" (iki adımlı: ilk tıklama
  "Silmeyi Onayla"ya döner, 5 sn içinde ikinci tıklama siler).
  `/geleneksel_sohbet_temizle` `hafiza: true` ile ekranı ve
  `akis_faz03.sohbet_hafiza_sil` ile klasördeki hafıza dosyasını siler
  (silinemezse boş yazar). Kararlar değişmez.
- HAFIZA: her konuşma turu çalışmanın klasöründe
  `AMP_KAYITLAR/calismalar/<çalışma>/kural_tabanli_degisken_uretimi/sohbet_gecmisi.json` dosyasına
  kodla özetlenir (`akis_faz03.sohbet_hafiza_ekle`): zaman, kullanıcının
  mesajı (240 karakter), cevabın başı (240), öneriler ("Uç kırpma: 80
  birimden çıkar"), onayla uygulanan öneri sayısı. En çok 40 kayıt;
  eskiler tek satırlık "eski" özetine katlanır (1.500 karakter).
  Yazılamazsa sessiz geçer.
- Dil modeline her mesajda "Hafıza" bloğu gider (`sohbet_hafiza_metni`):
  kararlardaki kalıcı değişiklikler (`sapma_ozeti`: "Uç kırpma 80 birimden
  çıkardı") + eski özet + son 15 kayıt. İstem: önceki istekleri hatırla,
  çıkarılan dönüşümü kendiliğinden yeniden önerme.
- "Yeni Sohbet" ekrandaki mesajları siler; hafıza dosyası kalır.
- Ölçüme dayalı ekleme taraması (`katki_tara`, `sapma`) kullanıcının o
  birimden çıkardığı dönüşümü yeniden önermez.

**02.2 "kullanılabilir" ve seçilen dönüşüm sayısı**
- Katalogdaki "Bu modelde" sütunu yalnız model türünde seçilebilir olup
  olmadığını söyler; her birimde değil. Altında hangi birim türünde
  uygulandığı yazar (`geleneksel.kod_yeri`): tek kolon ve ailenin her
  penceresi, pencere ailesi (en az 2 ya da 3 pencere), toplanabilir aile,
  gelen ve giden çifti, alt kırılım ve toplam, kategorik kolon, satır.
- Birim satırında "seçili / uygulanabilir dönüşüm · kolon" (ör. "4 / 22
  dönüşüm · 23 kolon"). Uygulanabilen her kod gerçekten üretilir (8
  pencereli ailede doğrusalda 22 kodun hepsi denendi, kolon sayıları
  `kolon_sayisi` ile aynı; hepsi seçilse 190 kolon).
- TEKRAR AYIKLAMA (`tekrar_ele`, dil modeli önerisinde ve önbellekteki
  önerilerde): normalize oran ile oran (normalize oran oranın sabit katı),
  oran ile bütün çiftlerde oran, fark ile bütün çiftlerde fark birlikte
  seçilmez; ağaçta ölçüme göre aynı sırada olanlardan IV'si düşük olan da
  çıkar. Elenenler öneride `elenen` ve birimde "Kod ayıkladı" satırı. Eski
  kural önerisi aileye artık yalnız oranı seçer.

**02.2 tek mod, sade adlar, canlı sayılar, üç aşamalı öneri tablosu**
- MODEL TÜRÜ AYRIMI KALKTI: `model_turu` her yerde "hepsi" (kartta Ağaç /
  Doğrusal düğmesi yok; `/geleneksel_model` gelen türü yok sayar, yalnız
  kararı kaydeder). `model_mumkun(b, "hepsi")` birimde mümkün olan bütün
  kodları verir. Üretilenler iki model türüne de uygun: ölçek dönüşümleri
  (MONOTON) yalnız çarpık ya da uç değerli kolonlarda (eski kural mantığı)
  seçilir; ağaçta zararsız, doğrusalda gerekli. Eski çalışmalarda öneri
  imzası değiştiği için ilk açılışta öneriler yeniden alınır, yeni kodlar
  ölçülür.
- ÖLÇÜMLE TAMAMLAMA (`olcum_tamamla`): dil modelinin önerisinde olmayan ama
  ölçüme göre yeni bilgi getiren (`katki_degerli`) ve seçili bir dönüşümle
  aynı sırada olmayan kodları kod ekler (`kod_ekledi`, birimde "Kod ekledi"
  satırı). Tek modda `tekrar_ele` ölçek dönüşümlerini sıra benzerliğiyle
  ayıklamaz. İstem: ölçüme göre değerli olanların hepsini seç.
- SADE ADLAR (`SADE`): her kod için hiç bilmeyenin anlayacağı ad, ne yaptığı,
  bir kolon üzerinden örnek, ne zaman işe yaradığı ve iki model türündeki
  anlamı (`MODEL_NOTU`). `KATALOG`, `KATALOG_HARITA`, `ACIKLAMA_UZUN` bunlarla
  kurulur; eski adlar `ESKI_AD` ile sohbette tanınmaya devam eder.
- KATALOG DURUMU (`katalog_durumu`): her dönüşümde uygulanabilir, önerilen,
  ölçülen ve yeni bilgi getiren birim sayısı; kullanılabilir mi ve nedeni
  (kullanılabilirse `kod_yeri` ve birim sayısı; değilse birimlerdeki en sık
  `imkansiz` nedeni ya da `_YOK_NEDEN`); kullanılabilir olup hiç
  önerilmediyse nedeni. `ornek_bu_veride`: verideki ilk uygun birimle
  üretilecek kolonun adı ve formülü (değer yok).
- KART: üstte model ayrımı olmadığını söyleyen not. Solda "Dönüşümler"
  tablosu: dönüşüm, bu veride (kullanılabilir mi), uygulanabilir, önerilen,
  şu an seçili (her tıklamada güncellenir, "N çıkarıldı, M eklendi"); aşama
  (kendi dönüşümü, aile içi, aileler arası) ve durum (kullanılabilir,
  kullanılamaz, kullanılabilir ama önerilmedi) süzgeçleri; satıra tıklayınca
  ayrıntı ve "Uygulanabilen birimleri göster" (sağ listeyi o dönüşüme
  süzer). Karolarda "Önerilen / Seçili Dönüşüm". Karoların altında
  "Son değişiklikler" günlüğü: her işlem (çip, düğme, sohbet önerisi, toplu)
  önceki çizime göre farktan yazılır ("Eğilim: 80 birim çıkarıldı"), son 6
  işlem, her biri "Geri al" ile geri alınır.
- "Öneriler" sekmesi (eski Öneri Özeti): her (birim, dönüşüm) bir satır;
  aşama dönüşümün aşaması (ailenin pencerelerine logaritma 1. aşama);
  durum (seçili, önerildi ama çıkarıldı, sonradan eklendi), öneren (dil
  modeli, kod ölçüm, kod kural, sohbet, siz), ölçüm (IV ve artış) ve
  gerekçe (o aşamanın gerekçesi ya da ölçüm). Üç aşama düğmesi ve satır
  süzgeci; en çok 2.000 satır.

**02.3 AI Değişken Keşfi kartı (yeni)**

- 02.3 artık numaralı metin listesi değil, 02.1.2 ve 02.2 ile aynı mantıkta bir karttır (`tip: "kesif"`, `akis_faz03.kesif_karti`, `kesifKartiEkle`). Tek tablo, kesimlere ayrılmış: «Üretilecek Değişkenler», «Üretilmeyecek Değişkenler», «Listeye Alınmayan Öneriler» (denetimden geçemeyen ya da daha önce üretilmiş / reddedilmiş; nedeni yazar). 02.2'deki gibi adım şeridi YOKTUR: 02.3'te düzey ayrımı yok, öneriler tek listedir.
- Satır: değişkenin adı ve dil modelinin gerekçesi, formül, KODUN ÖLÇÜMÜ ve Üret / Üretme. Açılınca gerekçe, kaynak kolonlar (sözlük açıklamasıyla), üretim kodu satırı ve «Örnek Satırlar» (`/kesif_ornek`, `kesif_ornek`: Train'den en çok 8 satırda kaynak değerleri ve kodun ürettiği değer).
- **Kodun ölçümü yenidir** (`kesif_olc`): öneri planlanırken her formül üretimdeki aynı değerlendiriciyle hesaplanır; Train'de IV'si, kaynak kolonların en iyi IV'sine göre artışı ve o kolonla sıra ilişkisi ölçülür (hedef iki sınıflı değilse ölçüm yok). Ölçümü yeni bilgi gösteren öneri «Üret», göstermeyen «Üretme» ile gelir (`kesif_onerisi`; 02.2 ile aynı eşikler); kullanıcı değiştirebilir.
- Onay karttan gider: `{"dogrulama": {"adim": "kesif", "sec": [ad, …]}}`. Numarayla seçim hâlâ çalışır; hiçbir seçim verilmeden metinle onaylanırsa ölçüme göre önerilenler üretilir (önceden hepsi üretilirdi).
- **Sınır:** test verisiyle denendi; canlı ortamda ve gerçek dil modeli önerileriyle denenmedi. Üretim adımının kendisi (`kesif_uygula`) bu oturumda çalıştırılmadı; yalnız seçim okuma kısmı değişti. Sayfa yenilenince onaylanmış 02.3 kartı yeniden çizilmez (metin özeti kalır).

**02.2 özet adımı: üretilecek kolonların listesi**

- Özet adımında, özet tablosunun altında «Üretilecek kolonların listesi» kapalı gelir (başlığında toplam kolon sayısı). Açılınca her satır üretilecek bir kolondur: adı, adımı, dönüşümü (değeriyle), birimi, kodun ölçümü (değerlendirme, IV, kaynağa göre artış) ve öneren. Kolon, birim ve dönüşüm adında arama vardır; 300'er satır gösterilir. Sizin eklediğiniz satırlar işaretlidir.
- Kolon adları kolon ölçümünden gelir (`planKolonlari`); ölçümü olmayan dönüşüm (eşik, iş kuralı aralıkları) ya da ölçümü henüz yüklenmemiş dönüşüm kolon sayısıyla tek satırdır («N kolon (adı üretimde belli olur)»).

**02.2: «Uzman görünümü» kaldırıldı**

- Eski düzen (Birimler / Üretim Planı / Üretime Girmeyen / Dönüşümler sekmeleri, süzgeç çubuğu, birim listesi) artık kartta gösterilmez; düğümleri karttan çıkarılır ve listesi çizilmez (`izgara.isConnected` değilse `listeCiz` çalışmaz). Kodu durur: birim kutusu (`birimSatiri`) «Ayrıntı»da kullanılır.
- Karşılıkları: birim birim seçim adım tablolarında; kolon kolon seçim ve değer girişi «Ayrıntı»da; üretime girmeyen kolonlar baştaki kolon grafiğinde; dönüşümlerin açıklaması açılan dönüşüm satırında; «Hepsini Önerilere Döndür» özet adımında.
- **Karşılığı olmayan:** Üretim Planı'nın tek tabloda üretilecek BÜTÜN kolonların listesi (kolon kolon, ölçümüyle) ve süzgeç çubuğundaki «öneren» / «durum» süzgeçleri. Özet adımındaki sayı karoları artık yalnız bilgidir (kısayol değil).

**02.2: «her şey denenir» (1. ve 2. adım genişledi; ölçüm sürümü 5)**

- **Hedef:** kural tabanlı adım denenebilecek her dönüşümü dener; dil modeli keşfi (02.3) yalnız buradan kaçanı arar.
- **1. adım, kolonun kendi dönüşümleri (yeni):** küp (`kup`), logaritma (`log`, negatifsiz kolonda), işaretli logaritma (`islog`, negatifli kolonda), karekök (`karekok`), 1 bölü değer (`ters`), Yeo-Johnson (`yeo`; gücü eğitimden, ızgarayla: `yeo_lambda`, `yeo_johnson`, `yeo_ifadesi`), uç kırpma (`winsor`; eğitimdeki %1 / %99), yüzdelik sıra (`rank`). Önceden bu adımdan çıkarılmıştı; geri geldi. Yalnız z-skor dışarıda (kolonun sabit katı; hiçbir modelde yeni bilgi veremez).
- **2. adım, aile içi (yeni):** bütün pencere çiftlerinin toplamı (`toplam_tum`) ve çarpımı (`carpim_tum`); oran ve fark zaten vardı.
- **Uyum (log-loss) ölçümü, doğrusal model:** sırayı koruyan dönüşümlerde (logaritma, karekök, Yeo-Johnson) tek kaynaklı modelin C-value'su değişmez; değerleri ilişkinin biçimini düzeltmeleridir. Bu, kat dışı log-loss'taki göreli azalmayla ölçülür (`_ll_fark`; `LL_ARTIS` = %0,5; şans ihtimali satır bazındaki farkların eşleştirilmiş testinden). Doğrusal modelde «belirgin»: C-value kuralı YA DA uyum kuralı. Kartta Doğrusal satırında «uyum +%…» olarak görünür.
- **Lojistik çözücü sağlamlaştı** (`_lojistik_katsayi`, `_dogrusal_puan`): hafif L2 cezası (`LOJISTIK_CEZA`), adım kontrolü (kayıp artıyorsa adım yarıya iner; birbirine çok benzeyen kolonlarda tam Newton adımı ıraksıyordu), aşırı uçlar katın binde 1 / binde 999 sınırına kırpılır.
- **3. adım, modelin yol gösterdiği çiftler** (`geleneksel.model_ciftleri`, `kolon_cifti_puanlari`): bütün kolon çiftlerini tek tek denemek olanaksız (724 kolonda yüz binlerce aday). Bütün sayısal kolonlarla bir ağaç modeli kurulur (`ARASI_MODEL_HIPER`); modelin aynı karar yolunda birlikte kullandığı kolon çiftleri bulunur (üst düğümde biri, altında öteki; puan alt düğümlerin kazanç toplamı). Tek başına zayıf ama başka kolonla birlikte işe yarayan kolon burada yakalanır. Kolon çiftlerinin puanı ölçü çiftine toplanır (aile ile aile: aynı pencereler eşleşir; aile ile tek kolon; tek kolon ile tek kolon; aile içi çift 2. adımın işidir). En güçlü ölçü çiftleri, toplam `ARASI_MODEL_CIFT` (2.000) kolon çiftine ulaşana kadar alınır; her birinde dört işlem aday olur: böl (`cift_oran`), çıkar (`net`), çarp (`carpim`), topla (`cift_toplam`, yeni). Adaylar ötekiler gibi tam ölçülür ve dil modeline sorulur; birimin kaynağı `bulan: "model"`.
  - İş akışı: arka plan işinin ilk evresi (`evre: "cift"`; `oneri_isi_baslat(model_cift=True)`), bulunanlar iş durumunda (`model_cift`, `model_bilgi`), bitince `g["arasi_model"]`, `arasi_model_bilgi`, `arasi_model_imza` (`akis_faz03._model_cift_imzasi`: kaynak birimler + `MODEL_CIFT_SURUM`). Kaynak birimler değişmedikçe yeniden aranmaz; `kural_plan` kayıtlı çiftleri yeniden kurar. Kartta `model_cift` (kaç kolon, kaç çift, kaç ölçü çifti aday).
  - Ağaç yapısı kütüphanenin iç alanından okunur (`model._predictors`); okunamazsa ya da kütüphane yoksa çift önerilmez, nedeni kartta yazar.
  - Ölçülmedi: gerçek veride kaç aday çıkacağı ve süresi (2.000 kolon çifti × 4 işlem ≈ 8.000 kolon; sentetik veride ölçülen hızla 100.000 satırda yaklaşık 12 dakika).
- **Henüz yapılmadı:** ekrandaki «birim» sözcüğünün kaldırılması.

**02.2: ölçüm sağlamlığı, hatanın kartta görünmesi, kolon → birim tablosu, adlandırma**

- **Adlandırma:** bu adımın adı her yerde «kural tabanlı değişken üretimi»dir; «geleneksel» sözcüğü ekranda, mesajlarda ve dil modeli talimatlarında kullanılmaz (dosya ve fonksiyon adları iç adlardır, değişmedi). Dil modeli cevabında yazarsa `llm.kural_tabanli_de` düzeltir.
- **Kolon → birim tablosu** (kartın başı, «Kolonlar nasıl birime dönüşüyor»): her birim tipi için kolon sayısı → birim sayısı ve kısa «nasıl» açıklaması; toplam satırı. Tek kolon kendi başına birimdir; pencere ailesi aynı ölçünün pencerelerini tek birimde toplar; çift, grup ve satır düzeyi birimler aynı kolonları yeniden kullanır (kolon saymaz); üretime girmeyen kolon birim olmaz. Eski «Birimler» çubuğunun yerini aldı.
- **Bir yerdeki hata ötekileri durdurmaz** (`geleneksel.katki_olc`): bir dönüşümün ölçümü hata verirse nedeni o dönüşüme yazılır (`olculmeyen[kod] = "ölçüm hatası: Tür: mesaj [dosya:satır fonksiyon]"`); bir birim hata verirse o birime (`hata`) yazılır ve sonraki açılışta yeniden ölçülür. Önceden tek hata bütün ölçümü düşürüyor, kart «ölçüm yok» diyordu ve neden yalnız sunucu günlüğündeydi.
- **Hata kartta görünür** (`akis_faz03._olcum_sorunlari`, kartta `olcum_sorun`): ölçümün tamamı yapılamadıysa nedeni, hata veren birim ve dönüşüm sayısı, en sık hata metinleri, ağaç modeli kurulamıyorsa nedeni. Sunucu günlüğüne tam iz yazılır («02.2 ölçüm hatası», «02.2 katkı ölçümü yapılamadı»).
- **Düzeltilen hatalar:** kolonda sonsuz değer varken birim özeti çöküyordu (`_sayi_yaz`); bir katta tamamen boş kolon ağaç modelini düşürüyordu (`_agac_puan`); bir dönüşüm hata verince benzerlik hesabı birimin tamamını düşürüyordu.
- **Süre ve hızlandırma:** ölçüm her üretilen kolon için iki katlı lojistik model, her dönüşüm için iki katlı ağaç modeli kurar ve şans testi yapar; süre satır sayısı ve üretilen kolon sayısıyla doğru orantılıdır (sentetik veride 100.000 satırda üretilen kolon başına yaklaşık 0,09 sn, dönüşüm başına 0,4 sn; 4 çekirdek). Sonucu değiştirmeyen iki hızlandırma yapıldı (yaklaşık %30): şans testinde üç ayrı sıralama yerine tek sıralama (`_delong_parca`), yeni kolonlu lojistik modelin çözümüne kaynak modelin katsayılarından başlama (`_dogrusal_puan`, `bas`). Ölçüm birim bazında saklanır; yalnız ölçülmemiş ya da hata vermiş birimler yeniden ölçülür.
- **Dil modelinin kararı denetlenir** (`geleneksel.dm_denetle`): kodun «Üret» dediği dönüşüm için dil modeli kayıt yazmadıysa bu «Üretme» sayılmaz (`yazmadi`), kodun önerisi geçerlidir. Dil modeli koddan ayrıldıysa ama nedenini yazmadıysa (`sonuc` boş, çok kısa ya da ölçüm sayısı yazdığı için gizli) karar kabul edilmez (`gecersiz`, istediği `istenen`de kalır), kodun önerisi geçerlidir. Seçili gelen buna göre kurulur. Yeni alınan cevaplarda ve kayıtlı önerilerde (02.2 yeniden çalışınca; yeniden sorulmaz) uygulanır. Kartta dil modeli hücresi nedenini yazar.
- **Paralel ölçüm** (`OLCUM_IS_EN_COK` = 4, `olcum_is_sayisi`, `_ic_paralellik_siniri`): birimler en çok 4 iş parçacığında aynı anda ölçülür; sonuç sıralı çalışmayla birebir aynıdır (testte karşılaştırılır). Kazanç sınırlıdır: 120.000 satırda 1,36 kat; 30.000 satırda kazanç yok, bu yüzden 50.000 satırın altında sıralı çalışır (`OLCUM_PARALEL_EN_AZ_SATIR`). Kolon sıra önbelleği birime özel yapıldı (bellekte bütün kolonların sırası birikmez).
- **Eski kütüphane sürümleri** (`_hgb_sinifi`): ağaç modeli sınıfı deneysel modülden de açılır; o sürümde olmayan ayar (ör. `early_stopping`) gönderilmez.

**02.1.2 şeridi: kontrollerin ürettiği yeni kolonlar**

- Şeritteki «giren → kalan» yalnız incelenen kolonları sayar. Düzeltme bayrakları (ör. «Kodu boş say ve bayrak üret» seçilen her kolon için bir 1 / 0 kolonu) ve çözüm kolonları (gün farkı, gruplama, dolu bayrağı, metinden özellik) bunların üstüne eklenir; şeritte görünmüyordu.
- `akis_faz02.asama_yeni_kolonlari(durum, acik_asama)`: kontrol başına üretilen yeni kolon sayısı (karta `asama.yeni`, `asama.yeni_kesin`). Onaylanmış kartta öğrenilmiş kayıtlardan (`duzeltme_bilgi`, `cozum_bilgi`), kesin; karar sürerken seçimlerden. Düzeltme bayrakları kuralının kontrolüne (çoğu Kontrol 4), çözüm kolonları Kontrol 1'e yazılır (varsayım: çözümü olan kolonlar o kontrolün kurallarında yakalanır).
- Kart: her kontrol kutusunda çıkanın yanında üretilen de yazar («+N yeni kolon», yoksa «yeni kolon yok»); şeridin altında toplam satırı hep yazar: «başlangıç kolon − çıkan + yeni = toplam» (onaylanmış kartta «Son tablo», karar sürerken «Kontrol N sonunda»; rol kolonları ayrıca).
- Bayrak kolonunun adı `<KOLON>_FLAG` (`kolon_cozum.COZUM_EKI`; eskiden `_KOD`): kaynak kolonda «bilgi yok» anlamında özel değer (ör. -1 ya da uydurma tarih) yazan satırda 1. Eski ek kimlik / kategori kodu sanıldığı için değişti. Onaylanmış çalışmada kolon adları kayıtlıdır: eski `_KOD` adları 02.1.2 yeniden onaylanana kadar kalır; yeniden onaylanınca sonraki adımlar (02.2 ölçümü dahil) yeni adlarla yeniden yapılır.

**02.1: özel kod bayrağı yalnız gerçek boş hücresi de olan kolonda**

- «Kodu boş say ve bayrak üret» seçilince kod (ör. -1) boşa çevrilir, bayrak kod yazan satırda 1 olur. Kolonda başka boş hücre yoksa bayrak, kolonun boş olup olmadığıyla birebir aynıdır: yeni bilgi taşımaz (ağaç modeli boşu kendisi işler; doğrusal model için 03'teki «eksik: işaret» `<KOLON>_EKSIK` kolonunu üretir).
- Bu yüzden `akis_faz02._kod_secenekleri` gerçek boş hücresi olmayan kolonda (`bos` 0) `kod_bos_bayrak` seçeneğini sunmaz; kodun önerisi «Kodu boş say» olur, gerekçesi nedenini söyler (`KOD_BOS_GEREKCESI`, `kod_kural_gerekcesi`). Dil modeli ya da eski kayıtlı seçim bayraklı seçeneği isterse geçersiz sayılır, öneriye dönülür.
- Gerçek boş hücresi de olan kolonda bayrak önerilmeye devam eder: «kod yazılmıştı» ile «zaten boştu»yu ayırır. Adı `<KOLON>_FLAG`.
- **Metin kolonundaki «bilinmiyor» yazısı bayrağı da aynı kurala bağlı** (`metin_bos_bayrak`): `profil_ek.metin_bos_kontrol` kayda gerçek boş hücre sayısını (`bos`) yazar; sıfırsa bayraklı seçenek sunulmaz, kodun önerisi «Boş say» olur. Yazı payı sınırı (`metin_bayrak_pay`) hâlâ geçerli: bayrak, pay sınırın üstündeyse VE gerçek boş hücre de varsa önerilir. Bu bayrağın eki de `_FLAG` oldu (eskiden `_BOS`; yeni anlamı «yazı yazılmıştı, boş değildi» olduğu için eski ad yanıltıcıydı). Kayıtta `bos` alanı olmayan eski profilde durum bilinmez: seçenek olduğu gibi kalır, profil yeniden çıkarılınca kural işler.
- **Uydurma tarih (01.01.1900, 31.12.9999) bayrağı da aynı kurala bağlı.** `tarih_kod` ayrı bir düzeltme olarak sunulmaz; tarih kolonu «gün farkı» çözümüyle `<KOLON>_GUN` kolonuna çevrilir ve uydurma tarih orada boş kalır. Kolonda (eğitim satırlarında) hem uydurma tarih hem gerçek boş hücre varsa ikisi `_GUN` kolonunda ayırt edilemez («süresiz» ile «bilinmiyor» karışır); o durumda gün farkı çözümü ikinci kolon olarak `<KOLON>_FLAG` üretir (uydurma tarih yazan satırda 1). Gerçek boş hücre yoksa üretmez (boşluğun kopyası olurdu). Kod: `kolon_cozum.tarih_bayrak_gerek`, `tarih_bayragi`, `gun_farki_ekle`; `cozum_bilgi[kolon]` = `{kolonlar: [GUN, FLAG], bilgi: {donem, bayrak}}`. Üç uygulama yolu da (`_cozum_ogren`, `cozum_kolonlari_ekle`, skorlama için `kolon_cozum` spec uygulaması) aynı yardımcıyı kullanır. Öneri kaydında `bayrak: True` ve kodun gerekçesinde not; şeritteki plan sayımı bunu Kontrol 1'e ekler.

**02.2: modelde ölçüm, kodun kararı ve dil modelinin kararı ayrı (ölçüm sürümü 4, öneri sürümü 3)**

Bu bölüm aşağıdaki iki eski bölümün («ölçüme göre ayıklama», «gerekçe kodun ölçümüyle denetlenir») yerini alır; `olcum_ayikla` ve `olcum_tamamla` kaldırıldı.

- **Hiçbir sayı dil modelinden gelmez.** Bütün ölçümleri kod hesaplar (`geleneksel.katki_olc`). Dil modeline sayı VERİLMEZ, yalnız kodun kararı ve ölçümün sözle düzeyi verilir (`katki_metni`: «KOD ÜRET; doğrusal modelde belirgin artış; ağaç modelinde ölçülmez …»). Dil modelinin gerekçesinde ondalık sayı ya da yüzde varsa o cümle gösterilmez (`dm_metin_temiz`).
- **Değer ölçüsü: kolon MODELE GİRİNCE C-value (AUC) ne kadar artıyor.** Tek başına IV karar vermez (bilgi olarak durur).
  - Doğrusal (`dogrusal_olc`): kolonun kendi kaynak kolonlarıyla lojistik model, yeni kolonla ve yeni kolonsuz. Her üretilen kolon için ayrı.
  - Ağaç (`_agac_puan`, HistGradientBoosting): birimin kaynak kolonlarıyla, dönüşümün kolonları BİRLİKTE eklenince. Kolonlar tek tek değer taşımasa da birlikte taşıyorsa görünür. Dönüşüm ağaçta değerliyse kolon bazında: kolon karıştırılınca modelin kaybı (`_agac_karisik_puan`); hiçbir kolon tek başına belirgin değilse hepsi üretilir («birlikte değerli»). Tek kolonun dönüşümünde ölçülmez (ağaç aynı bölmeleri ham kolonla kurar).
  - Ağaçta bölme bütçesi (`AGAC_BOLME`, `agac_tur`): kaynak kolon başına 15 bölme. Sınırsız bölmeyle ağaç iki kolonun oranını kendisi yaklaşık kurar ve her oran değersiz görünür; gerçek modelde yüzlerce kolon aynı bütçeyi paylaşır. Yeni kolonlu ve kolonsuz model aynı ağaç sayısıyla kurulur.
  - İki katlı çapraz: model satırların bir yarısında kurulur, öbür yarısında puanlanır. Artışın şans eseri olma ihtimali DeLong testiyle (`_delong`, `_capraz_fark`).
- **Kodun kararı** (`kod_kararlari`, karta `birimler[].kod_karar` olarak gider): artış en az `ABL_ARTIS` (0,002), şans ihtimali sınırın altında (02.1.1'deki Tesadüf Olasılığı; `akis_faz03._tesaduf_siniri`) ve artış iki yarıda da artıysa «belirgin». İki modelden birinde belirginse «Üret»; aynı bilgiyi verenlerden biri. Sınır değişirse ölçüm eskir, yeniden ölçülür.
- **Dil modelinin kararı** (`llm.SISTEM_GELENEKSEL`, `_geleneksel_parca`): her dönüşüm için «uret» / «uretme», «anlam» (kolon ne ölçüyor, dönüşüm neyi gösterir) ve «sonuc» cümlesi. Kodun Üret dediği her dönüşüm için kayıt yazar; Üretme dediği için yalnız kendisi Üret diyorsa. Öneride `dm: {kod: {karar, anlam, sonuc, sayi}}`.
- **Seçili gelen: dil modelinin kararı** (02.1.2 ile aynı düzen). Kod dil modelinin seçimini ayıklamaz, ona ekleme yapmaz; kodun kararı kartta ayrı sütundadır, ayrışan birimler işaretlenir («Koddan farklı», süzgeç, «Kodun Önerilerini Seç» / «Dil Modelinin Kararlarını Seç»). Dil modeli cevap vermezse kodun önerisi seçili gelir. Seçili dönüşümün değersiz kolonları yine dışarıda kalır (`haric`).
- **Kart:** birim tablosu sütunları Birim, Kodun Ölçümü (iki model: artış, şans ihtimali, düzey; altında IV ve kaynakla sıra), Kodun Önerisi, Dil Modelinin Kararı, Seçiminiz. Değerlendirme etiketlerini ön yüz hesaplamaz, sunucunun düzeyini yazar.
- **Süre:** ölçüm 200.000 satırda dönüşüm başına yaklaşık 0,6 saniye (4 çekirdek, sentetik veri). Bir kez yapılır, saklanır; ağaç kütüphanesi yoksa ağaç ölçümü «ölçülemedi» kalır.
- **Bilinen sınırlar:** ağaç ölçümü yalnız birimin kendi kaynaklarıyla yapılır (başka birimlerdeki kolonlarla etkileşim ölçülmez); binlerce dönüşüm sınandığı için sınır %5 iken şans eseri «belirgin» çıkanlar olur (iki yarı koşulu azaltır, sıfırlamaz); 02.3 keşif ölçümü eski yöntemdedir.

**02.2: ölçüme göre ayıklama ve «Örnek Satırlar»** (ESKİ; ayıklama kısmı geçersiz)

- **Ölçüme göre ayıklama (`geleneksel.olcum_ayikla`).** Dil modelinin seçtiği bir dönüşümde kodun ölçümü yeni bilgi göstermiyorsa (IV artışı belirgin değil ya da kaynakla aynı sıra, doğrusal uyum da belirgin değil, ürettiği kolonlardan hiçbiri değerli değil) dönüşüm öneriden çıkarılır; birim satırında «Üretme» gelir ve gerekçe sütununda «Kod ayıkladı: Ölçüm yeni bilgi göstermedi: IV …, kaynağa göre …, kaynakla ilişki …» yazar. Ölçülmeyen dönüşüme (eşik, iş kuralı aralıkları) dokunulmaz. Kullanıcı «Üret» ile yeniden ekleyebilir (sapma olarak saklanır). Hem yeni yanıtlarda (`oneri_birlestir`) hem kayıtlı önerilerde (`oneri_onbellek`; dil modeline yeniden sorulmadan) uygulanır. Bedeli: dil modelinin anlamca işe yarar dediği ama ölçümde görünmeyen dönüşüm öneride gelmez.
- **«Örnek Satırlar».** Birim satırındaki düğme, o birimde o dönüşümün kodun ürettiği değerleri kaynak kolonların değerleriyle yan yana, Train'den en çok 8 satırda gösterir (`/geleneksel_ornek`, `akis_faz03.geleneksel_ornek`). Üretimde kullanılan aynı fonksiyonla (`geleneksel.uygula`) tablonun tamamında hesaplanır, öğrenilenler yalnız Train'den öğrenilir; satırlar üretilen ilk kolonun en küçüğünden en büyüğüne yayılır (boş üretilen bir satır varsa o da). Kimlik kolonu varsa ilk sütundadır; altında kolonun açıklaması ve üretim kodu satırı yazar. Hiçbir şey kaydedilmez. Not: her basışta 02.1 sonu tablo okunur; büyük tabloda birkaç saniye sürebilir.
- Kodun önerdiği (dil modeli yanıt vermediği) birimde gerekçe sütunu artık boş kalmaz: «Dil modelinden karar alınamadı; kod ölçüme göre önerdi» ve kodun sayılı cümlesi yazar.

**02.2: dil modelinin gerekçesi kodun ölçümüyle denetlenir**

- Dil modeli hesap yapmaz: her birim için kodun ölçtüğü sayılar (kaynak IV, dönüşümlerin IV'si, artış, kaynakla ilişki, doğrusal uyum) kendisine verilir; yalnız kodun «uygulanabilir» dediği dönüşümlerden seçebilir (`mumkun`; yanıt ve onay bu listeyle süzülür) ve gerekçesini o sayılarla yazması istenir. Üretimi kod yapar (`geleneksel.uygula`), yalnız Train satırlarından öğrenerek.
- **Bulunan kusur:** talimatta sayılı bir örnek cümle vardı («… IV'yi 0,15'ten 0,22'ye çıkarıyor (artış 0,07), kaynakla ilişkisi 0,41 …»). Dil modeli bu cümleyi birçok birimde gerekçe diye aynen yazıyordu; sayılar yandaki ölçümle çelişiyordu. Önceki denetim yalnız «gerekçede rakam var mı» diye bakıyordu.
- **Düzeltme:** (1) talimattaki örnek yer tutuculu biçime çevrildi, kopyalama yasağı eklendi (`SISTEM_GELENEKSEL`). (2) `geleneksel.gerekce_tutuyor(metin, katki)`: gerekçedeki ondalık sayıların en az yarısı o birimin ölçümünde (iki ondalığa yuvarlanmış haliyle) ya da kural eşiklerinde yoksa gerekçe tutmuyor sayılır; `gerekce_denetle` aşama aşama bakar (`g_tutmuyor`). (3) Karta giden öneride tutmayan gerekçe GÖNDERİLMEZ (`akis_faz03._oneri_goster`; kayıtlı eski önerilerde de her seferinde denetlenir); birim satırında «Dil modelinin gerekçesi gösterilmiyor: yazdığı sayılar kodun ölçümüyle tutmuyor» notu çıkar. (4) `ONERI_SURUM = 2` öneri imzasına girdi: eski talimatla alınmış öneriler geçersiz sayılır, 02.2 yeniden açılınca birimler dil modeline yeniden sorulur (seçimleriniz korunur).
- **Değişmeyen:** seçimin kendisi. Kod, dil modelinin seçtiği dönüşümü yalnız tekrar ise ayıklar (`tekrar_ele`) ve ölçümü yeni bilgi gösterenleri ekler (`olcum_tamamla`); ölçümü «kaynakla aynı bilgi» diyen bir seçimi öneriden ÇIKARMAZ (yalnız yeni bilgi taşımayan kolonları dışarıda bırakır).

**02.2 kartı adım adım düzen (yeniden tasarım)**

- Kartın ana görünümü 02.1.2 ile aynı mantıktadır: üstte adım şeridi, altında o adımın tablosu. Sunucuya giden karar biçimi (`{id: {sec, param, haric}}`), onay (`dogrulama.adim = "kural"`), otomatik kayıt ve bütün uçlar DEĞİŞMEDİ; yalnız kartın düzeni değişti.
- **Dört adım.** Adım 1 «Kolonun Kendi Dönüşümü», Adım 2 «Aile İçi: Pencereler Arası», Adım 3 «Aileler ve Kolonlar Arası» dönüşümün düzeyidir (katalogdaki `asama`: 1, 2, 3); Adım 4 «Özet ve Onay». Şeritte her adımın altında «N dönüşüm → K yeni kolon» ve toplam yeni kolona göre çubuk durur. Adımlar arasında serbestçe gezilir (şerit, «Önceki Adım», «Sonraki Adım»; sunucuya istek gitmez). Onay düğmesi yalnız dördüncü adımdadır.
- **Her adımda satır bir dönüşümdür** (`adimCiz`, `adimVerisi`). Kesimler: «Üretilecek Dönüşümler» (en az bir birimde seçili), «Seçilmeyen Dönüşümler» (uygulanabiliyor, hiçbir birimde seçili değil; nedeni yazar), «Bu Veride Uygulanamayan Dönüşümler» (nedeni yazar). Sütunlar: Dönüşüm (ad ve ne yaptığı), Kaç Birimde (seçili / uygulanabilir; çıkarılan ve eklenen), Yeni Kolon, Kim Önerdi / Neden.
- **Satır açılınca** (`donusumDetay`): Ne yapar, Örnek, Ne zaman işe yarar, Bu veride, Model türleri, Ölçüm; iki görünüm («Seçili ve önerilen birimler», «Uygulanabilen bütün birimler»); toplu düğmeler («Önerilenleri Seç», «Uygulanabilen Hepsinde Üret», «Hiçbirinde Üretme»); birim tablosu: Birim, Kodun Ölçümü (değerlendirme, IV, kaynağa göre artış, kaynakla ilişki), Gerekçe (neden seçildi ya da seçilmedi: dil modelinin aşama gerekçesi, kodun ekleme ya da ayıklama nedeni), Öneren, Seçiminiz (Üret / Üretme). Birimler 50'şer gösterilir.
- **«Ayrıntı»** birimin eski tam kutusunu (`birimSatiri`) satırın altında açar: birimin bütün dönüşümleri, kolon kolon seçim, eşik / aralık / segment değeri girişi, uygulanamayan dönüşümler. Değer isteyen dönüşümde (eşik, kova, segment) öneride değer yoksa «Üret» bu kutuyu açar.
- **Dördüncü adım:** sayı karoları, adım adım özet tablosu (seçili dönüşüm, birim, yeni kolon, öneriden fark, «Adıma Git»), «Hepsini Önerilere Döndür», «Uzman görünümü» (eski düzenin tamamı: Birimler, Üretim Planı, Üretime Girmeyen, Dönüşümler sekmeleri ve süzgeçler) ve onay düğmesi.
- Sohbet her adımda «Dil modeliyle tartışın» başlığı altında kapalı gelir; değişiklik günlüğü (geri al) adımların altındadır. Görünüm durumu (`GL_ADIM`: açık adım, açık dönüşümler, arama) kart yeniden çizilince korunur.
- Birimler grafiğinde dilime basınca o birim tipinin adımı açılır (tek kolon 1, pencere ailesi 2, çift / grup / satır 3).
- **Sınır:** test verisi ve taklit dil modeli yanıtıyla denendi; canlı ortamda, gerçek büyüklükte veriyle denenmedi.

**02.2 kartının başında kolon ve birim dağılımı (grafik)**

- Kartın en başında (sayı karolarından önce) iki yığılmış yatay çubuk durur (`gl-dagilim`).
- **Veri setindeki kolonlar:** toplam kolon = tek kolon biriminde + pencere ailesinde + üretime girmeyen. Dilime ya da lejanttaki düğmeye basınca o kolonlar sözlük açıklamalarıyla listelenir: tek kolonlar tipe göre (Sayısal, Kategorik), ailedekiler aile başlıklarıyla («AD · N pencere»), girmeyenler girmeme nedeni başlıklarıyla. Listede kolon adında ve açıklamada arama vardır; açıklaması olmayan kolonda «Açıklama yok» yazar. Aynı dilime yeniden basınca ya da «Kapat» ile liste kapanır.
- **Birimler:** toplam birim; lejantta «Tek kolonlu N» ve «Birden fazla kolonlu M» (pencere ailesi, kolon çifti, kolon grubu, satır düzeyi) ayrı gruplardır. Dilime basınca aşağıdaki Birimler listesi o tipe süzülür (Durum süzgeci «Hepsi»ye döner ki sayı grafikteki sayıyla aynı olsun); yeniden basınca süzgeç kalkar. Seçim, «Birim tipi» çipleriyle eşgüdümlüdür.
- Sayılar ve yüzdeler karttaki veriden hesaplanır (`alan.birimler`, `alan.girmeyen`); açıklamalar sunucudan gelir (`alan.kolon_aciklama`, `akis_faz03._kolon_aciklamalari`).
- Renk: yeşil tek kolon, mavi pencere ailesi (iki grafikte aynı), kırmızı üretime girmeyen; kolon çifti ve grubu mavinin açık tonları (mavi kenarlı), satır düzeyi gri. Komşu dilimlerin ayrışması üç görünümde normal görüş ve iki renk körlüğü benzetimiyle ölçüldü (en düşük fark 15). Sayı dilimin içinde, ad ve pay lejantta yazar: kimlik yalnız renge bağlı değildir.

**02.2 süzgeç çubuğu, birim tipi rozetleri ve Üretim Planı (tek sütun düzen)**
- NEDEN: birimin tipi (tek kolon, pencere ailesi, kolon çifti) satırda küçük
  gri yazıydı ve süzülemiyordu; hangi dönüşümün hangi birimde üretileceği
  süzülemiyordu; "5 / 19 dönüşüm" neyin kaçta kaçı olduğunu söylemiyordu;
  katalog tablosu ekranın yarısını kaplıyordu.
- DÜZEN (`gelenekselKartiEkle`): tek sütun (`.gl-izgara` blok). Sekmeler:
  Birimler, Üretim Planı, Üretime Girmeyen, Dönüşümler. Eski Uygulanacak ve
  Uygulanmayacak sekmeleri Birimler'de Durum süzgecine, eski Öneriler
  sekmesi Üretim Planı'na, sol sütundaki katalog tablosu Dönüşümler
  sekmesine taşındı (`.gl-kat-sutun` kalktı).
- SÜZGEÇ ÇUBUĞU (`.gl-suzgec`, durum `suz`; Birimler ve Üretim Planı'nda):
  Birim tipi çipleri (Tek kolon, Pencere ailesi, Kolon çifti, Kolon grubu,
  Satır düzeyi; yalnız veride olan tipler), Durum çipleri (Hepsi,
  Üretilecek, Üretilmeyecek, Öneriden farklı; varsayılan Üretilecek),
  Dönüşüm seçimi (tek dönüşüm ya da bir aşamanın hepsi; "seçili olduğu" ya
  da "uygulanabildiği" birimler), arama, Süzgeçleri Temizle. Çiplerdeki
  sayılar öbür süzgeçlere göre canlıdır (`suzgecCiz`, `birimEsler`,
  `planSatirlari`; sayılan boyut `haric` ile atlanır). Üretim Planı'nda
  öğe (birim, dönüşüm) satırıdır: Üretilecek seçili satır, Üretilmeyecek
  önerilip çıkarılan satır; ek olarak Öneren seçimi (dil modeli, kod, siz).
- BİRİM SATIRI: başta renkli tip rozeti (`tipRozeti`, `.gl-tip-<tur>`);
  sağda "N seçili · M uygulanabilir · K kolon". Birim açılınca "Uygulanabilen"
  satırı sayının nedenini yazar: "41 dönüşümden 26 tanesi bu birimde
  uygulanabilir. 3 tanesi bu birimin verisine uymuyor (nedenleri en altta).
  12 tanesi başka birim tiplerine aittir." Uygulanabilen sayı
  `geleneksel.uygunluk` kurallarından gelir: birim tipi, negatif değer,
  farklı değer sayısı, sıfırın payı, segment kolonu, pencere sayısı ve
  ölçünün toplanabilir olması.
- ÜRETİM PLANI (`planCiz`, `.gl-plan`): Birim Tipi, Birim, Dönüşüm, Kolon
  (o dönüşümün o birimde üreteceği kolon sayısı), Durum, Öneren, Ölçüm,
  Gerekçe, İşlem (Çıkar / Geri Ekle; kilitli kartta yok). Sıra: ölçülen IV
  artışı yüksek olan üstte. En çok 2.000 satır.
- KAROLAR kısayoldur: Birim (süzgeçsiz Birimler), Üretilecek Birim
  (Birimler, Üretilecek), Üretilecek Kolon (Üretim Planı, seçili), Dil
  Modeli Kararı (Üretim Planı, öneren dil modeli), Önerilen / Seçili
  (Üretim Planı, öneriden farklı).
- Birimler listesi 300'er birimlik dilimlerle çizilir ("Sonraki N birimi
  göster"); çok birimli veride tarayıcı yorulmaz.
- Sohbet metinlerinde "sola aktarılır" yerine "kararlara aktarılır" (sol
  sütun kalmadı).

**02.2 ölçek dönüşümleri çıktı (33 dönüşüm), kolon bazında ölçüm ve seçim, doğrusal uyum**
- Bu bölüm, yukarıdaki 02.2 notlarında geçen 28, 36 ve 41 dönüşüm
  sayılarının, ölçek dönüşümlerinin (MONOTON) ve "IV ile ölçülmez" notunun
  yerine geçer.
- NEDEN: logaritma, kırpma, sıra gibi ölçek dönüşümleri hem 02.2'de hem
  03.1 Tek Değişken Analizi'nde vardı; 02.2'de IV ile ölçülemiyor, ekranı
  kalabalıklaştırıyordu. Ölçüm dönüşüm başına tek sayıydı (en iyi kolon);
  hangi kolonun üretileceği seçilemiyordu. Kare alma gibi sıralamayı
  değiştirmeyen dönüşümlerin doğrusal modele katkısı hiç ölçülmüyordu.
- ÖLÇEK DÖNÜŞÜMLERİ ÇIKTI (`geleneksel.OLCEK_KODLARI`: log, islog, karekok,
  yeo, winsor, rank, zskor, robust). 02.2 yalnız yeni bilgi taşıyan
  değişkenleri üretir; her değişkenin modele hangi hâliyle gireceğine 03.1
  karar verir (`OLCEK_NOTU`, kartın üstünde ve i balonunda yazar). KATALOG
  33 dönüşüm: 1. aşama 10 (kare, işaret, sıfır bayrağı, eşik bayrağı,
  ondalık dilim, iş kuralı aralıkları, frekans, tek sıcak, WoE, hedef
  ortalaması), 2. aşama 13 (aile içi), 3. aşama 10 (segment, çift, satır).
  Eski kayıtlardaki ölçek kodları karttan, öneriden ve karardan ayıklanır
  (`geleneksel_karti`, `karar_dogrula`); eski üretimdeki kolonlar yeni
  onayda kaldırılır (önceki üretim her onayda silinir).
- KOLON BAZINDA ÖLÇÜM (`katki_olc`, `KATKI_SURUM = 3`; ilk açılışta ölçüm
  baştan koşar): her dönüşümün ürettiği HER kolon ayrı ölçülür. Satır:
  [kolon adı, IV, kaynağa göre artış, kaynakla ilişki, doğrusal uyum].
  İlişki en iyi kolonda ve artışı eşiği geçen kolonlarda hesaplanır.
  Dönüşüm özeti durumda kalır (en iyi kolon, `kolon_sayisi`, `degerli`:
  yeni bilgi taşıyan kolon sayısı, `uyum`); kolon satırları durumu
  şişirmesin diye çalışmanın klasöründe ayrı dosyadadır
  (`geleneksel_kolonlar.json`; `akis_faz03.kolonlari_oku`,
  `_kolonlari_yaz`, `_kolonlari_ayir`). Dosya kaybolursa plan açılışında o
  birimler yeniden ölçülür. Ekran satırları `POST /geleneksel_kolonlar`
  ile ister (`{oturum_id, istek: {birim: [kod]}}`; cevapta altıncı değer
  yeni bilgi mi).
- DOĞRUSAL UYUM (`uyum_artisi`; `UYUM_KODLARI`: kare, dilim, işaret, sıfır
  bayrağı): [kaynak, yeni kolon] ile kurulan lojistik modelin C-value'su
  eksi yalnız kaynakla kurulanın C-value'su. Yalnız eğitim satırları, iki
  katlı çapraz ölçüm (model satırların bir yarısında kurulur, öbür
  yarısında puanlanır); iki standart hatadan küçük artış tesadüften ayırt
  edilemez, 0 yazılır. Artış en az 0,01 (`UYUM_ARTIS`) ise kolon doğrusal
  modelde yeni bilgi sayılır; IV bunu göstermez (pozitif kolonda kare alma
  sıralamayı değiştirmez). Örnek: riskin hem genç hem ileri yaşta arttığı
  yaş kolonunda kare alma böyle önerilir; hedefle ilgisiz kolonda önerilmez.
- YENİ BİLGİ KURALI (`kolon_degerli`): doğrusal uyum en az 0,01 YA DA IV
  artışı en az 0,02 ve kaynakla ilişki 0,95 altında.
- KOLON BAZINDA KARAR: karar `{"sec", "param", "haric"}`; `haric`
  `{dönüşüm: [üretilmeyecek kolon adı]}`. Öneride seçili bir dönüşümün yeni
  bilgi taşımayan kolonları dışarıda gelir (`haric_hesapla`, `haric_ekle`;
  hiçbir kolonu yeni bilgi taşımıyorsa dönüşüm anlamdan seçilmiştir, hepsi
  kalır). `uygula` dışarıdaki kolonu üretmez; `kolon_sayisi(b, sec, haric)`
  ve ekrandaki sayılar buna göre. Kullanıcının kolon seçimi sapmada
  (`sapma_hesapla`: `haric`) saklanır, öneri yenilenince korunur.
- EKRAN (`gelenekselKartiEkle`): birim açılınca "Ölçüm ve kolon seçimi"
  tablosu. Dönüşüm satırı (kalın) özetidir ve tıklanınca kolonları açılır
  (seçili dönüşüm açık gelir): kolon adı, IV, Kaynağa Göre, Kaynakla
  İlişki, Doğrusal Uyum, Değerlendirme ve Üret kutusu. Kutu yalnız seçili
  dönüşümde etkindir; son kolon da çıkarılırsa dönüşüm kalkar. Toplu:
  "Bütün kolonları üret", "Yalnız yeni bilgi taşıyanlar". Çipte ve satırda
  "4 / 6 kolon" (üretilecek bölü üretilen). Seçili olmayan dönüşümlerin
  kolon ölçümleri birim açılınca istenir.
- ÜRETİM PLANI iki görünümlü (süzgeç çubuğunda Görünüm): "Kolon bazında"
  (varsayılan, `planKolonCiz`) her satır bir kolon: Birim Tipi, Birim,
  Dönüşüm, Kolon adı, IV, Kaynağa Göre, Doğrusal Uyum, Değerlendirme,
  Durum (Üretilecek, Eklendi, Çıkarıldı, Dışarıda ve kimin kararı), İşlem
  (Çıkar / Ekle). Yeni bilgi taşıyanlar ve artışı yüksek olanlar üstte.
  "Dönüşüm bazında" eski tablodur; Kolon sütunu "4 / 6" yazar. Arama
  üretilecek kolon adında da arar. Ölçülmeyen dönüşüm (eşik bayrağı, iş
  kuralı aralıkları) kolon görünümünde tek satırdır.
- Bir dönüşüm ölçüm satırları gelmeden eklenirse (sohbet önerisi gibi)
  satırlar gelince yeni bilgi taşımayan kolonları dışarıda bırakılır
  (`haricBekleyen`); kullanıcı tek tek değiştirebilir.
- Tablolarda sütun genişlikleri colgroup'tan gelir (`.gl-ozet`,
  `.gl-katki-tablo`, `.gl-katalog` başlıklarında genel `.dg-tablo th`
  genişlikleri geçersiz); Üretim Planı'nın ilk sütunu artık gereğinden
  geniş değil.
- Dil modeli yönergeleri (`SISTEM_GELENEKSEL`, `SISTEM_GELENEKSEL_SOHBET`):
  ölçek dönüşümleri bu adımda yoktur, 03.1'de kararlaştırılır; doğrusal
  uyum ölçümü ve kolon bazında dışarıda bırakma anlatılır.

**Yenilemede kaybolan kartlar (01.2.4.3 ve 01.3) ve Dönem Yazılışları'nda yanlış "Belirsiz" sayısı**
- 01.2.4.3 KOLON KARTLARI (önceki onaylı kararla geçilen adım): kartı
  yenilemede `onceki_karti` kurar; kolon sayısını `aciklama_duzen` deposunun
  `girdiler` alanından alıyordu. `girdiler` yalnız bellektedir; arka uç
  yeniden başlayınca (kod kaydı, yeniden başlatma) boş gelir, kart
  kurulmaz, blokta yalnız "Önceki onaylı karar uygulandı" metni kalırdı.
  Artık sayı `girdiler` yoksa onaylanan halden (`onay`, dosyada) gelir;
  kartın satırları zaten oradan çizilir (`aciklama_alani`, salt okunur).
- 01.3 DEĞİŞKEN LİSTESİ: kartın gövdesi kolon başına bir satır taşır;
  çok kolonlu veride tek kart sınırını (`backend.EKRAN_SINIRI`, 512 KB)
  ya da toplam transkript sınırını (`TRANSKRIPT_SINIRI`, 4 MB) aşar ve
  transkripte yazılmaz (`ekran_atlandi`). Yenilemede blok yalnız
  "Değişken listesi kaydedildi" metniyle kalırdı. Artık adım geçilmişse
  ve transkriptte kartı yoksa kart durumdan kurulur
  (`akis_faz01.teyit_gecmisini_tazele`, `teyit_gecmis_karti`;
  `backend._surdurme_govdesi` çağırır). Veri okunmaz ve durum değişmez:
  tip dönüşüm teklifleri kurulmaz (`teyit_satirlari(durum, teklif=False)`),
  kolonlar yeniden işaretlenmez; kart salt okunurdur. Transkript değişmez
  (kart yalnız yanıta eklenir). Kartı transkriptte duran (az kolonlu)
  çalışmada dokunulmaz.
- DÖNEM YAZILIŞLARI (01.2.4.4): tek parçalı birimli kalıbın ([sayı]D)
  tür sayımı, iki parçalı kalıpların (3D_6D, 3D_X2) kolonlarını da
  sayıyordu; o parçaların kolonda türü olmadığı için "Belirsiz" satırına
  düşüyor, "dönemin anlamı belirlenmedi" notu çıkıyordu (ör. 256 + 28 =
  284 kolon). Adlar doğruydu (kolon iki parçalı kalıbın yazılışıyla
  adlanır); yalnız sayım yanlıştı. `_donem_yazilis_satirlari` artık iki
  parçalı kalıbın parçalarını tek parçalı kalıpta saymaz (`tekli`).
  Gerçekten belirsiz kolon varsa satır yine çıkar.

**01.4 Test (OOS) payı neye göre, kayıt sayıları ve eğitim havuzunun bölünmesi**
- YENİ AYAR `val_taban` (rastgele bölmede, Test (OOS) açıkken; satır
  "Test (OOS) Payı Neye Göre"): "egitim" = Kalan eğitimden (önce
  Validasyon (OOT) ayrılır, Test (OOS) kalan havuzun yüzdesi: OOT %20, OOS
  %20 -> Train %64, Test %16, OOT %20); "toplam" = Toplam veriden (Train
  %60, Test %20, OOT %20). Öneri "egitim"; alanı olmayan eski oturum
  "toplam" kalır (kayıtlı bölme değişmez). Zamansal bölmede etkisiz (OOS
  zaten eğitim dönemlerinden ayrılır).
- Tüm verideki pay tek yerde: `akis_durum.val_payi(a)`; bölme oranları
  (`setler`, `_bolme_tarifi`), oran özeti, küçük segment hesabı, uyarılar
  ve yan panel bunu kullanır.
- KART: başlıkta toplam kayıt; çubuk parçalarında yüzdenin yanında kayıt
  sayısı (bölme uygulandıysa gerçek, değilse paydan beklenen, "≈");
  Test (OOS) açıksa çubuğun altında "Eğitim havuzunun bölünmesi" satırı
  (havuz büyüklüğü, havuz içindeki Train ve Test payı ve toplam veride
  karşılıkları, hangi tabanın seçili olduğu). Validasyon ve Test
  büyüklüğü çiplerinin yanında kayıt karşılığı.
- Satır görünürlüğünde ikinci koşul (`kosul2`) desteklenir.

**02.1 birleşik kontroller (26 kontrol kartta 15 satır)**
- Aynı soruyu farklı eşikle ya da biçimde soran kontroller kartta tek
  satırdır (`akis_faz02.KONTROL_GRUPLARI`, `kontrolleri_grupla`):
  Sabit ya da Neredeyse Sabit (sabit, baskin, sifir); Aynı ya da Neredeyse
  Aynı Kolonlar (ayni_icerik, yakin_icerik); Çok Fazla Farklı Değer
  (kimlik_gibi, yuksek_kardinalite); Sızıntı Riski (gelecek_pencere,
  birebir, tarih_sonra); Dönemler Arası Tutarsızlık (donem, sicrama,
  kayma); Gizli Eksik (gizli_eksik, karisik_eksik, metin_bos); İlişkili
  Kolonlar Arası Tutarsızlık (pencere, tutar_adet). Kalan 8 kontrol aynen.
- Algılama kuralları, eşikler, kararlar, düzeltmeler ve çözümler üye
  kontrol bazında AYNEN kalır (`PROFIL_KONTROLLERI` 26 üye). Grup satırı
  üyeleri `uye_kontroller`'de taşır; ön yüz kararlar sekmesini bunlardan
  kurar (`pfUyeKontroller`), Analiz tablosu grup satırını çizer.
- Grup satırı: kural ve açıklama alt bulgu adıyla birleşik (uygulanmayan
  alt bulgu sebebiyle yazar); sonuç bulunan alt bulguların en ağırı
  (üretime girmez > karar > düzeltme > bilgi); kolon başına tek satır,
  bulgu alt bulgu adıyla ("Baskın değer: ..."); iki alt bulguya takılan
  kolonun bulguları aynı satırda. Kararlar sekmesinde üye adı birleşik
  adla görünür ("Gizli Eksik (özel kod)").
- Profil metnindeki kontrol sayısı `gorunur_kontrol_sayisi()` (15).
- KONTROL EŞİKLERİ FORMU (yeni düzen): her kontrol bir kart (numara, ad,
  tek cümle); içinde kuralları alt alta: Kural · Neye bakıyor · Yakalanırsa
  · Eşik · Önerilen. Eşiği olmayan kural "eşik yok". Öneri eşiği ait olduğu
  kuralın altında (↳, içeride, "öneri eşiği" etiketi). Eşiği olmayan
  kontroller en altta tek satır. Yapı `esik_form_kontrolleri` (KONTROL_FORM_KISA,
  KURAL_FORM_AD, ESIK_KURAL, ONERI_ESIK_AD); girişler ve doğrulama yine
  `satirlar` üzerinden (17 eşik). Önerilen değerin altında dayanağı:
  "sabit kural" ya da "bu veriden: ...".
- VERİYE GÖRE ÖNERİLEN (`veriye_gore_onerilen`, dil modeli yok): Satır
  Sınırı = 5 ÷ eğitim hedef oranı (10–1000); Metinde çok değer = eğitim
  temerrüt sayısı ÷ 20 (10–50); Dönemde boş ya da sabit = dönem başına
  ortalama satırın %10'u (en az 30). Bilgi yoksa sabit (30 / 50 / 100).
  `_esik_varsayilan(durum)` ve `profil_esikleri` bunları kullanır; onaylanmış
  eski değerler korunur.
- EŞİKLER: Eksik oranı %80 (`COK_BOS_ESIK`), Sızıntı AUC %85
  (`profil_ek.SIZINTI_AUC`); hedefle birebirde öneri AUC ≥ %95 Çıkar, altı
  Tut (`SIZINTI_CIKAR_AUC`). Pencere tutarlılığı ve Tutar-Adet en az %1
  satırda (`ILISKI_MIN_PAY`).
- KALDIRILAN KONTROLLER: Sıfır Yoğunluğu ve Ondalık Hassasiyeti (veri hatası
  göstermiyor, modeli değiştirmiyordu). Kartta 14 kontrol, 24 kural.
- 02.1 RENKLERİ (form ve profil kartı aynı): kırmızı = sistem kendisi almaz
  (Üretime girmez, Çözüm yoksa girmez, Biri kalır); sarı = size sorulur ya da
  önerilir (Kararınıza bırakılır, Düzeltme, öneri eşikleri); mavi = bilgi için
  gösterilir (`--mavi`, kartta `pf-r-bilgi`); gri = uygulanmadı / eşik yok;
  yeşil = sorunsuz. Sınıf `pfSonucSinifi` metinden.
- SADE VE GENEL AÇIKLAMALAR: 02.1 kontrol ve eşik açıklamaları (`_ac` ile
  kurulan PROFIL_ESIK_ACIKLAMA ve _KONTROL_ACIKLAMA_EK) her veri ve her
  sınıflandırma problemi için genel: alana özel terim yok ("temerrüt" yerine
  "hedefi 1 olan satır"). Her biri kısa: Nedir, (Kapsam), Örnek, Yakalanırsa,
  Neden bu değer ya da "Önerilen nereden?" (veriden hesaplananlar;
  `_PARCA_ETIKET` bunu gerekçe sütununa koyar).
- DİL MODELİ 02.1'DE YOK: `LLM_KONTROLLERI = ()`. Kural önerileri
  (`_veri_onerileri`): gelecek penceresi ve dönemden sonraki tarih Çıkar,
  hedefle birebir AUC'ye göre, özel kod ve karışık eksik "boş say + _KOD
  bayrağı", aynı içerikli grupta kalacak kolon: başka kontrolde çıkarılmayan,
  az düzeltme isteyen, eşitse adı kısa olan (hedef iki sınıflıysa ayırma gücü).
  Eski kayıttaki "dil modeli" önerileri okunmaz.
- UÇ DEĞER İKİ YÖNLÜ (02.1): yayılım = %99'luk − %1'lik. Üst uç: en
  büyük > %99'luk + K × yayılım; alt uç: en küçük < %1'lik − K × yayılım
  (`profil_ek.kolon_kontrolleri`, eşik `uc_yayilim`, önerilen 100: sıfırdan
  başlayan kolonda eski "en büyük > 100 × %99'luk" kuralına denk). Özel kod
  (gizli eksik) hesaba girmez; negatif olamayan ölçüde alt uca Beklenmeyen
  Negatif bakar. Bulgu `yon` (ust / alt / iki) taşır. Öneri her zaman
  kırp (yakalanan şey doğal yayılımın çok dışında); kırpma yalnız yakalanan
  uç(lar)da, sınırlar eğitimdeki sıfır olmayan değerlerin %99'u / %1'i
  (sıfırlı kolonda sınır sıfırı kırpmaz), özel kod kırpılmaz
  (`kolon_cozum.duzeltme_ogren/uygula`: {"ust", "alt", "kod"}; eski kayıt
  {"sinir"} yalnız üst). Eski "uc_kat" ve "uc_kirp_kat" (Kırpma Sınırı)
  eşikleri kalktı, kayıtlı eski değerleri yok sayılır; formda 19 eşik.
  İstatistiksel aykırı değer SFA'da (winsor).
- SFA WINSOR %1–%99 (önceden %5–%95, verinin ~%10'una dokunuyordu):
  `sfa_karar.KIRPMA` ve kırpılmış C-value (`sfa.KIRPMA`) ve kırpılmış
  dağılım grafiği aynı sınırla; etiket "Winsor (%1)".
- AÇIK EŞİK FORMU YENİLEMEDE GÜNCEL: onay bekleyen form eski kayıttan
  (eski adlar, sayılar yok) gösterilmez; `acik_esik_tazele` (backend
  `_surdurme_govdesi`) ve `profil_gecmisini_tazele` formu güncel koddan
  kurar, yazılmış hata mesajı korunur.

**Veri ve Sözlük Karşılaştırması (Veri ve Sözlük sekmesi)**
- Sözlük tablosunun altında açılır bölüm (`veriSozlukEslemeCiz`, açılınca
  `/veri_sozluk_esleme?kaynak=updt|baz` istenir; yalnız okur).
- `akis_panel.veri_sozluk_eslesmesi`: Güncel = UPDT veri kolonları
  (`modelleme_df`, 01.2.3.1'de çıkarılanlar hariç) ile UPDT sözlük
  (`calisma_df` + `updt_sozluk_suz`, yayınlanan hâli); Baz = BAZ veri ile
  BAZ sözlük. Sözlük seçicisi (Güncel / Baz) hangisinin karşılaştırılacağını
  belirler.
- `veri_sozluk_karsilastir`: veride olup sözlükte olmayan, sözlükte olup
  veride olmayan (sözlükteki açıklamasıyla), yalnız harf büyüklüğü farklı
  adlar, sözlükte birden çok satırı olan değişkenler. Baştaki ve sondaki
  boşluk yok sayılır.

**02.1 yeni kolonların sözlük satırları her zaman tam**
- `amp.updt_sozluk_ek`: `p["sozluk_ek"]` (02.1 onayında kurulur) eksikse ya
  da hiç yoksa (eski oturum) 02.1'de üretilen her kolonun satırı
  `akis_faz02.yeni_kolon_sozlugu(durum)` ile (veri okunmadan) tamamlanır:
  çözüm kolonları ve düzeltme bayrakları (`_KOD`, `_BOS`). Tip kolondan
  tahmin edilir (bayrak, gün farkı, sözcük, skor sayısal), bayrakta boş oranı
  0, diğerlerinde yazılmaz.
- `updt_sozluk_suz`: sözlükte satırı olup açıklaması boş olan üretilmiş
  kolona açıklama yazılır.
- Sözlük paneli (`akis_panel.feature_tablo`): `_SPLIT` açıklamasıyla
  ("01.4 … adımında eklendi"); kolon özetinden gelen ama sözlük tanımı boş
  üretilmiş kolon üretim açıklamasını alır.

**02.1 hız: dil modeli önerileri ve süre kaydı**
- Öneriler `llm._PROFIL_HAVUZ`'da (8 eşzamanlı) gider; parça 20 bulgu,
  çağrı zaman aşımı 75 sn, yeniden deneme yok. Bütün adım en çok
  `PROFIL_ONERI_BUTCE` = 120 sn: bitmeyen parçaların öğeleri kural
  önerisiyle kalır (önbelleğe girmez, profil yeniden çıkarılınca tekrar
  sorulur).
- KISA BİÇİM (`PROFIL_KISA_KONTROLLER = ("ondalik",)`): çok sayıda benzer
  bulgu 120'lik parçalarla tek satırda gider (`SISTEM_PROFIL_KISA`); dil
  modeli her kolon için yalnız seçimi yazar, gerekçeyi yalnız kural
  önerisinden farklı seçtiğinde. Kurala uyan seçimde gerekçe
  `PROFIL_KISA_GEREKCE` ("Dil modeli bu kolonda kural önerisini seçti…").
- `profil_hesapla` adım sürelerini `p["profil_sure"]`'ye yazar ve backend
  log'una "02.1 profil süreleri (sn): {...}; dil modeli: {oge, sorulan,
  alinan, onbellek}" satırını basar (veri okuma, temel kontroller, profil
  tablosu yazma, ek kontroller, tarih/ad/set/çözüm, dil modeli önerileri,
  aynı gruplar, özet).
- Yerel ölçüm (pandas, sahte dil modeli): 100 bin satır × 200 kolon
  yaklaşık 25 sn, 200 bin × 400 yaklaşık 80 sn (en büyük pay ek kontroller:
  neredeyse aynı kolonlar, hedefle birebir, değer kayması).

**02.1 kartı: Analiz ve Kararlar sekmeleri (`profilKartiEkle`)**
- Üstte sayı karoları; altında iki sekme. **Analiz**: türler, eksik değer
  çubuğu, Kontroller tablosu (detayda yalnız Kolon, Açıklama, Bulgu; aynı
  içerikli gruplarda `pfAyniAnaliz`: Grup, Kolonlar, İlişki), hedef
  dağılımı. Karar içeren kontrolün detayında "Kararlara Git".
  **Kararlar** (karar beklerken açık gelir; sekmede toplam karar sayısı):
  - "Dil Modelinin Önerileri" özeti: her bölüm için kolon sayısı ve
    önerilen seçeneklerin dağılımı, kural önerisi kullanılan öğe sayısı,
    seçimlerin öneriden kaç yerde farklı olduğu (canlı) ve "Hepsini
    Önerilere Döndür".
  - Bölümler: Tut ya da Çıkar (kolon başına tek satır; birden çok
    kontroldeki bulgular alt alta, öneri biri Çıkar diyorsa Çıkar), her
    düzeltme kontrolü (toplu seçim ve seçenek açıklamaları bir kez),
    Üretime Girmeyen Kolonların Çözümü, Aynı ve Neredeyse Aynı Kolonlar
    (`pfAyniTablosu`).
  - Tablo: Kolon (açıklama altında), Bulgu, Önerilen (yeşil çip dil
    modeli, gri çip kural; altında gerekçe), Seçiminiz (onay sonrası
    Karar). Öneriden farklı satır sarı ve "Öneriden farklı".
- Onay alanı (sekmelerin altında) özetin sonunda öneriden farklı seçim
  sayısını da yazar. Gönderilen veri değişmedi.
- Toplu düzeltme listesi en çok önerilen seçimle açılır ("(önerilen)"
  hepsinde aynıysa, değilse "(çoğuna önerilen)"); boş seçenek yok.
- Kural tabanlı kalanlar: eşikler (genel), neredeyse aynı grupta kalacak
  kolon (hedefi daha iyi ayıran; eşitse dil modeli), çözüm seçeneklerinin
  hangilerinin sunulacağı (ör. gruplamanın tutarlılık testi), yuvarlama
  basamağı ve kırpma sınırı gibi parametreler.

**02.1 Ondalık Hassasiyeti (`ondalik`, düzeltme)**
- `profil_ek.ondalik_kontrol` üretime giren ondalık (float) tipteki
  kolonlara bütün satırlarda bakar: boş hücresi olmayan ve bütün değerleri
  tam sayı olan kolon "tam" (öneri "Tam sayıya çevir", `tam_sayi`);
  değerlerinden en az biri kolonun basamağından fazla ondalık hane
  taşıyan kolon "uzun" (öneri "Basamağa yuvarla", `yuvarla`). Seçenek
  ayrıca "Olduğu gibi bırak". Boş hücresi olan tam sayılı kolon listelenmez
  (ondalık tipte kalmak zorunda, değerleri zaten tam).
- Basamak: eşik formunda `ondalik` (varsayılan 4, 0 ile 12). Küçük değerli
  kolonda `ondalik_basamagi`: sıfır dışı mutlak değerlerin %1'lik değerinin
  ilk 2 anlamlı hanesi korunacak kadar (en çok 12); tek bir çok küçük değer
  bütün kolonu etkilemez.
- Uygulama `kolon_cozum.duzeltme_uygula("ondalik", ...)`, `DUZELTME_SIRA`'da
  EN SON (uç kırpmadan sonra). `tam_sayi`: boş yoksa ve değerler tamsa
  int64, değilse (ör. özel kod boş yapıldı) basamağa yuvarlanmış ondalık;
  özet bunu yazar. Girdi veri değişmez, UPDT veriye yazılır.
- Aynı içerikli grup sıralamasında bu düzeltme ceza sayılmaz.

**02.1 Setler Arası Çakışma**
- `profil_ek.set_cakismasi`: 01.4 bölmesinin setleri (`setler()`) bütün
  satırlarla karşılaştırılır. Test (OOS), Validasyon (OOT) ve OOT setinin
  her biri için Train (MS) ile: aynı kimlik (`kimlik`), aynı kimlik ve dönem
  (`anahtar`), bütün kolonları aynı satır (`tam`; _SPLIT hariç, 64 bitlik
  satır özeti). Test ile OOT aynı satırlarsa bir kez sayılır.
- Kartta "Setler Arası Çakışma" (`SONUC_BILGI`, birim satır, iç tablo
  başlığı "Çakışma"): set başlığı ve tür, bulgu (kimlik, satır, setin
  payı). Aynı kimlik zamansal bölmenin test ya da OOT setinde "beklenir"
  notuyla; rastgele ve Satır birimli bölmede "Kimlik seçilirse aynı
  müşteri tek sette kalır" notuyla. Aynı kimlik ve dönem ya da aynı satır
  varsa Ne Olacak "aynı kayıt iki sette, bölmeyi 01.4'te
  değiştirebilirsiniz" ve 02.1 metninde ayrı cümle
  (`set_cakisma_sayilari`). Bölme okunamazsa ya da Train dışında set
  yoksa uygulanmadı sebebi yazar.

**02.1 kararları onayda UPDT veriye uygulanır**
- "Kararları Onayla" ile (`veri_profili_uygula`) UPDT veri 02.1 sonu hâliyle
  yazılır: düzeltmeler ve çözüm kolonları eklenir, ardından
  `girmez_dusur` üretime girmeyen kolonları (eksik oranı yüksek, sabit,
  kimlik benzeri, kardinalite, tarih, aynı içerikli kopya) ve Çıkar denen
  kolonları SİLER (`kusurlu_kolonlar`; hedef, kimlik, dönem ve _SPLIT
  korunur). Önceden bu kolonlar 03.3'e kadar UPDT'de duruyordu. Çözüm
  kolonları ham kolondan önce üretildiği için kaybolmaz.
- `asama_df("02.1")` BAZ'dan yeniden kurarken de aynı sırayı uygular;
  `_asama_katkisi("02.1")` çıkan kolon varsa da doğrudur, asama imzası
  çıkan kolon listesini içerir. Geri dönüp kararı değiştirince kolon geri
  gelir (BAZ'dan kurulur).
- UPDT sözlük de aynı kolonları anlatır: `amp.updt_sozluk_suz` çıkan
  kolonların satırlarını yayınlamaz (çalışma kopyası değişmez). Veri ve
  Sözlük panelinde Güncel liste çıkan kolonları göstermez
  (`amp.updt_dusen_kolonlar`; 02.1 onaylanmadan boş).
- 02.1 metni ve kartın i balonu "onayınızla UPDT veriden çıkarılır" der
  (`dusme_metni`). 03.3 yine düşürme kümesini uygular (kolon zaten yoksa
  atlanır).
- _SPLIT 02.1 profiline girmez (hedef, kimlik, dönem gibi).
- YENİ KOLONLAR SÖZLÜKTE: 02.1 onayında UPDT veri yazılırken
  `yeni_kolon_sozlugu` üretilen her kolon için satır kurar
  (`p["sozluk_ek"]`: DEGISKEN, TIP, ACIKLAMA, NULL_ORANI yazılan tablodan,
  KAYNAK_KOLON). Kaynak: `cozum_bilgi` (gruplama `_GRP`/`_ONEK_GRP`, dolu
  bayrağı `_DOLU`, metinden `_SOZCUK`, `_SKOR`, `_K_<sözcük>`, `_KONU`, gün
  farkı `_GUN`) ve `duzeltme_bilgi` bayrakları (`_KOD`, `_BOS`). Açıklama
  `_yeni_kolon_aciklamasi`: kaynak kolon ve onun açıklaması, ne olduğu
  (ör. "GUN kolonu (Son ödemeden bu yana geçen gün) özel kod -1 ise 1,
  değilse 0"). 02.1 bir şey katmadıysa liste boş.
- `amp.updt_sozluk_suz` bu satırları UPDT sözlüğün kendi kolonlarına ekler
  (ad, açıklama; varsa TIP, NULL_ORANI, SUREC_DISI "hayır", EK_BILGI "02.1
  Veri Profili ve Kalite adımında X kolonundan üretildi"). Çalışma kopyası
  değişmez. Veri ve Sözlük Güncel listesinde de listenin sonunda, adın
  altında "Yeni kolon: 02.1 adımında X kolonundan üretildi"
  (`feature_tablo` satırında `uretilen`).
- _SPLIT SATIRI: 01.4 bölmesinden sonra (`amp.updt_split_var`: UPDT
  aşaması 01 ya da sonrası ve veri kaydında `bolme_tarif` var)
  `updt_sozluk_suz` UPDT sözlüğe _SPLIT satırını ekler: TIP kategorik,
  açıklama `akis_faz01.SPLIT_ACIKLAMA` (train Train (MS), val Test (OOS),
  test ya da oot Validasyon (OOT), disarida; model değişkeni değildir),
  EK_BILGI "01.4 Örneklem ve Doğrulama Tasarımı adımında eklendi."
  Sözlükte zaten varsa tekrar eklenmez.

**02.1 karar sırası: aynı içerikli grup ve özel kod önerisi**
- Aynı ve neredeyse aynı kolon grupları (`_ayni_gruplari`): her üyenin
  öteki kontrollerdeki durumu `_uye_durumlari` ile çıkarılır (bulgular,
  düzeltme ve karar sayısı, "çıkarılır" sebebi: varsayılanı Çıkar olan
  sızıntı kontrolü ya da önceki Çıkar kararı). Dil modeli
  (`llm.ayni_icerik_sec`) kolonları KALMA SIRASINA koyar (`sira`):
  çıkarılan sona, az düzeltme ve karar isteyen öne, sonra anlam ve ad. Kod
  denetler: çıkarılan üye dil modeli öne koysa da sona gider. Dil modeli
  yoksa `_kural_sirasi` (çıkarılmayan, az düzeltme ve karar, tablo sırası;
  bilgi notları sırayı etkilemez). Üye durumu değişince (imza) yeniden
  sorulur.
- `_ayni_kalan` dinamik: kullanıcının seçimi, yoksa sıradaki ilk; seçilen
  kolon başka kontrolde Çıkar denmişse sıradaki çıkarılmayan ilk kolon.
  `veri_profili_uygula` önce kalanı, sonra kararları, sonra kalanı yeniden
  kurar; kalan değişince kartta gösterilmeyen yeni karar adayı varsayılan
  kararını alır (sızıntıda Çıkar).
- Kartta üye satırında kırmızı "… kontrolünde Çıkar önerilir" ve soluk
  "Bulgular: …"; üyeler sırayla.
- Özel kod düzeltmesi (Gizli Eksik, Karışık Eksik): öneriyi
  `llm.kod_duzeltme_sec` kolonun adı, açıklaması, ölçüsü, kod ve sayılarla
  verir (`p["kod_oneri"]`, imzayla önbellekli; `_kod_onerileri`). Yeni
  seçenek "Boşları da koda çevir" (`bos_koda`, yalnız boş hücresi olan
  kolonda; boşlar kodla doldurulur). Dil modeli yoksa kural: Gizli Eksik
  kodu boş say ve bayrak, Karışık Eksik olduğu gibi bırak (kodu veriyi
  hazırlayan bilerek koymuş olabilir). Gerekçe Bulgu sütununda "Öneri
  gerekçesi: …".
- Toplu düzeltme listesi bütün kolonların seçeneklerini taşır; öneri yalnız
  hepsinde aynıysa işaretli, değilse "Düzeltme seçin"; kolonun
  seçeneklerinde olmayan seçim o kolona yazılmaz.

**02.1 neredeyse aynı gruplarda hedef, tarih alanı hiç girmez**
- Neredeyse aynı (korelasyonu yüksek) gruplarda kalacak kolonu HEDEF
  belirler (`_hedef_gucleri`): iki sınıflı hedefte EĞİTİM satırlarında
  tek değişkenli ayırma gücü (AUC ya da 1 eksi AUC; boş en küçüğün altına).
  Sıra: başka kontrolde çıkarılan sona, sonra ayırma gücü büyükten
  küçüğe; gerekçe güçleri yazar. Güçler eşitse (fark < 0,0001; ör. biri
  ötekinin sabit katı) ya da hedef iki sınıflı değilse dil modeli sıralar
  (eşitlik gerekçede yazar). Kartta üye satırında "Hedefi ayırma gücü
  (AUC, eğitim)"; grup tablosu başlığı "Öneri". Birebir aynı gruplar
  değerleri aynı olduğu için dil modeliyle kalır.
- Tarih: `profil_ek.tarih_turu` tarih tipini ("tip"), değerlerinin çoğu
  YYYY-AA-GG olan metin kolonu ("metin"), çoğu GG.AA.YYYY olan metin
  kolonu ("metin_gay"; ör. 31.12.2024, saat eki olabilir) ve YYYYAAGG
  sekiz haneli sayı kolonunu ("sayi";
  tekil değerlerin en az %99'u geçerli takvim günü) tarih sayar;
  `sfa.profil_cikar` bunları `teshis["tarih"]`'e yazar (TYPE "date"),
  kimlik ve kardinaliteye sokmaz. Hiçbir tarih alanı model değişkeni
  olmaz. `tarih_serisi` dört biçimi tarihe çevirir, özel tarih kodları
  (yıl < 1901 ya da > 2200) boş döner; `gun_farki` ve Dönemden Sonraki
  Tarih bunu kullanır.
- Özel Tarih Kodu ayrı kontrol ve düzeltme olmaktan çıktı
  (`PROFIL_KONTROLLERI`, `DUZELTME_KONTROLLERI`'nden kalktı): kod tarihler
  Tarih Kolonu bulgusunda sayılır ("Kod tarih 15 satır (1900-01-01); gün
  farkında boş"), yazılış biçimi de yazar (metin ya da sayı).

**02.2 Kural Tabanlı Değişken Üretimi: plan isteği**
- `llm.gelenekse_plan_oner` kolon kataloğunu (aile ya da kolon satırları)
  `PLAN_PARCA_KARAKTER` (12.000 karakter) parçalarına böler, parçalar
  `PLAN_PARALEL` (3) eşli gider; 1.000 kolonu aşan sözlükte tek çağrı 90
  saniyeyi aşıyordu. Tek parçada en çok 30, çok parçada parça başına
  payı artı 3 yedek şablon istenir (`_parca_siniri`); toplam en
  çok `PLAN_EN_COK` (30), parçalardan sırayla (her parçadan birer)
  alınır, aynı dönüşüm ve kolonlar bir kez girer. Bir kısım parça düşerse
  plan kalanlardan hazırlanır ve plan metninin sonunda not olarak yazılır;
  hepsi düşerse eski hata metni gelir.

**Uzun tablolarda açıklama kutusu yüksekliği (sayfa donması)**
- Çok satırlı açıklama kutuları (01.2.3 Eksik Sözlük Tanımları, tanım
  kontrolü) yüksekliğini `boylaPlanla` ile TOPLU alır: tek karede önce
  hepsine "auto" yazılır, sonra hepsi okunur, sonra hepsine yazılır (tek
  yerleşim hesabı). Genişlik değişimini tek bir ResizeObserver
  (`BOYLA_GOZCU`) izler. Kutu kutu ölçüm 1.038 satırda sayfayı
  saniyelerce kilitliyordu (tarayıcı "Page Unresponsive"); yazarken
  yalnız o kutu hemen ölçülür (`_boylaHemen`).

**Tablo başlıkları**
- `.dg-tablo th` normal yazılır (büyük harfe çevrilmez); bütün kart
  tablolarında başlıklar yazıldığı gibi görünür.

## Tarayıcıda hatırlanan tercihler

| Anahtar | Ne |
|---|---|
| `amp_renk_modu` | Görünüm (renk modu): `acik` (Beyaz), `sepya`, `koyu` (eski `gri` kaydı Koyu açılır) |
| `amp_akis_acik` | İş Akışı bölmesi açık / kapalı |
| `amp_dg_alt` | Model Değişkenleri'nde açık görünüm |
| `fe_agent_calisma_id` | Açık çalışmanın kimliği |

## 02.2 ve SFA düzeltmeleri (tarama listesinin ilk 9 maddesi)
- HEDEF SIZINTISI (yeniden kurulum): kod satırları WoE / hedef ortalamasını
  tam train haritasıyla yazar; analiz tablosu bu satırlardan kurulunca
  (`asama_df`, `_kod_bloklarini_uygula`) train satırları
  `_hedef_kodlarini_kat_disi_yap` ile 02.2'deki gibi KAT DIŞI değere çekilir
  (`geleneksel.kat_disi_hedef_kodu`). Hangi kolon: ogrenilen
  `hedef_kodlama` ({tur, kaynaklar}); eski kayıtta kod satırından (__WOE/__TE).
- DK üretim kodu: bir pencere boşsa boş (bellekle aynı).
- Türkçe / boşluklu kolon adı: `koy` düzeltilmiş adı kod satırına da yazar.
- PENCERE AİLELERİ: aile anahtarı birimden bağımsız (`*PNC`); L7D, L30D, L3M
  tek aile, aynı günlü ikinci pencere tekil kolon; aile adları çakışmaz.
- ÜRETİM KODUNDA 02.1: `uretim_kodu.py` başta `kolon_cozum.profil_uygula`
  ile 02.1 düzeltmelerini ve çözüm kolonlarını uygular (tek satır,
  öğrenilen bilgi gömülü; `akis_faz03._profil_blogu`). Üretim ortamında
  fe_agent kütüphanesi içe aktarılabilir olmalı.
- SFA WINSOR: çeyrekler arası fark 0 ya da en çok 2 farklı değer varsa uç
  payı ölçülmez (seyrek bayrak sıfıra kırpılmaz), log önerilmez; kırpma
  kolonu tek değere indirecekse uygulanmaz (`rapor["winsor_atlanan"]`).
- STABİLİTE: desilleri çakışan sayısal kolon (0/1 bayrak, çoğu sıfır) değer
  bazlı ya da "en sık değer + desil" ile ölçülür (`sfa._sayisal_etiketler`);
  ölçülemeyen tabloda ATLANDI.
- ARALIK KODU: baz sette aralık etiketlerinin sayı kodu eğitimdeki hedef
  oranı sırasıyla (`hedefe_gore_sirala`); U şekli doğrusal modelde kaybolmaz.
- ARALIK TUTARLILIĞI yalnız Test (OOS) setinde; Validasyon (OOT) hedefi SFA
  kararına girmez.


## 02.1 istatistiksel eşikler (keyfî sayılar kaldırıldı)

- **Tesadüf Olasılığı (%5)**: Eşik formunun en üstünde "Genel ayar" olarak durur. Bir bulgunun tesadüfen çıkma olasılığı bu değerin altındaysa gerçek sayılır. %5 istatistiksel testlerde yaygın kullanılan anlamlılık düzeyidir.
- **Baskın değer Tut/Çıkar önerisi**:
  - Baskın değer dışındaki satır sayısı × eğitim hedef oranı 5'ten küçükse Çıkar önerilir. Bu Cochran kuralıdır: beklenen sayı 5'in altındaysa oran karşılaştırması güvenilmez.
  - Aksi halde iki grubun hedef oranı iki oran testiyle karşılaştırılır. Olasılık tesadüf olasılığının altındaysa ve ayırma gücü IV ≥ 0,02 ise Tut önerilir, değilse Çıkar. IV 0,02 altı yaygın kabulle "bilgi taşımıyor" sayılır.
  - Eski "Satır sınırı" ve "Hedef farkı" eşikleri kaldırıldı.
- **Metinde çok değer**: Önerilen değer = eğitimde hedefi 1 olan satır sayısı ÷ 5. Her değerde ortalama en az 5 hedef olayı kalsın diye. En az 2, en çok 50 (SFA'nın çalıştığı üst sınır).
- **Dönemde boş/sabit**: Bir dönem tamamen boş ya da tek değerliyse, diğer dönemlerdeki oranla bunun tesadüfen olma olasılığı (oran^satır sayısı) hesaplanır. Olasılık tesadüf olasılığının altındaysa bulgu sayılır. Eski "dönem en az satır" eşiği kaldırıldı.
- Kaldırılan anahtarlar (`baskin_min_satir`, `baskin_kat`, `donem_min_satir`) önceki oturumlarda onaylanmış olsa da artık okunmaz. Diğer onaylı eşikler korunur.

## 02.1 açıklamaları gündelik dille

- 02.1'deki bütün kural, eşik ve öneri metinleri konuyu hiç bilmeyen birinin okuyup anlayacağı dille yazılır.
- Terim kullanılmaz: AUC, korelasyon, yüzdelik, IV, kardinalite, winsor, medyan yazılmaz. Karşılıkları: "isabet", "benzerlik", "normal aralık", "ortadaki değer", "şans eseri olma ihtimali".
- Eşik formunda açıklama i balonunda değil, satırın içindedir. "Neye bakıyor" sütunu: ne aradığı, neden sorun olduğu, kapsam ve küçük sayılarla örnek. "Yakalanırsa" sütunu: renkli etiket ve altında ne olacağı. "Önerilen" sütunu: değer ve neden o değer. Hepsi `_ac` ile yazılan tek metinden gelir (`kontrol_parcalari`).
- Öneri gerekçeleri (`_veri_onerileri`) sayıyı verir, ardından düz cümleyle sonucu söyler ve "Tut" ya da "Çıkar" ile biter.
- Yeni bir kural eklenirse aynı dille ve örnekle yazılır.

## 02.1 kontrol denetimi (sayım ve düzeltmeler)

- **Sayım**: 14 kontrol, bunların altında 24 kural, 15 ayarlanabilir sınır. Numaralı başlık kontroldür ("1. Eksik Oranı Yüksek"), altındaki satır kuraldır ("Boş hücre oranı"). Eşik formunda 14 kontrolün ve 24 kuralın hepsi görünür; sınırı olmayan kuralın satırında "eşik yok" yazar. Sayım formun üstünde ve Veri Profili kartının "Kontroller" başlığında yazar (`esik_formu` → `sayim`).
- **Aynı değer iki kurala takılmaz**: "Özel kod ve boş hücre" kuralında yakalanan kod (9999, -1) artık "Uç değer" ve "Negatif değer" hesabına girmez. Önceden yalnız "Özel kod" kuralının kodu dışarıda tutuluyordu.
- **-1 / 0 / 1 kolonu**: yalnız bu üç değeri alan kolonda (arttı / azaldı gibi) -1 eksik kodu sayılmaz.
- **Eksik sıçraması**: fark eşiği geçse de şans eseri olabilecek kadar az satıra dayanıyorsa yakalanmaz (iki oran testi, "Tesadüf Olasılığı" sınırı).
- **Çok dönem düzeltmesi**: dönem kurallarında (boş / sabit, sıçrama) sınır sınanan dönem sayısına bölünür. Kolon başına yanlış alarm ihtimali böylece tesadüf sınırını aşmaz.
- **Kimlik benzeri**: kolon kartında ölçüsü (tutar, adet, süre) yazan sayı kolonu kimlik sayılmaz (`sfa.profil_cikar(olcu_kolonlari=...)`). Tam sayı tutulan bakiye de neredeyse her satırda farklıdır ama ölçüdür.
- **Hedef oranı %50 üstünde**: "Metinde çok değer" önerileni ve "Baskın değer" yeterli satır şartı az görülen sınıfa göre hesaplanır (hedefi 0 olan satırlar).

## 02.1: bilgi için gösterilen dört kuralın aksiyonu

Dört kural artık "bilgi için gösterilir" değil; Kararlar sekmesinde seçim ister.

- **Pencere tutarlılığı ve Tutar ve adet → Tut / Çıkar.**
  - Çelişen çiftin iki kolonu da sorulur; hangisinin yanlış olduğu veriden anlaşılamaz.
  - Öneri: kolon birden fazla kolonla çelişiyorsa Çıkar, tek kolonla çelişiyorsa Tut.
  - Bulgu iki kolon için de yazılır (`_cift_iki_yonlu`).
- **Tekrar eden satır → satır çıkarma.**
  - Bütün kolonları aynı satır: "Fazla kopyaları kaldır" (biri kalır) ya da "Olduğu gibi bırak".
  - Aynı kimlik ve dönem, içeriği farklı: "İlk satırı tut, ötekileri çıkar" ya da "Olduğu gibi bırak".
  - Birebir aynı satır sayılırken `_SPLIT` kolonu karşılaştırmaya girmez.
- **Setler arası çakışma → satır çıkarma.**
  - Aynı kayıt (aynı kimlik ve dönem ya da birebir aynı satır) Train dışındaki setten çıkar; Train'e dokunulmaz.
  - Yalnız kimliği ortak satır çıkarılmaz; rastgele bölmede 01.4'te bölme birimi Kimlik seçilmelidir.
- **Uygulama.**
  - Satırlar çalışma tablosundan (UPDT veri, 02.1 sonu) çıkar; girdi verisi değişmez.
  - Sıra: önce setler arası çakışma, sonra kalan satırlarda tekrar (`satir_cikar_maskesi`).
  - Çözüm ve düzeltmeler satır çıkarıldıktan sonraki tablodan öğrenilir.
  - Çıkan satır sayıları `profil.satir_bilgi` altında durur ve adım metninde yazar.
  - Seçimler `profil.satir_secim` altında saklanır; ön yüzden düzeltme seçimleriyle aynı alanda gelir.
- **Sınırlar.**
  - Satır çıkarma yalnız yeni düzende (UPDT veri) çalışır; eski düzendeki çalışmalarda bu iki kural bilgi olarak kalır.
  - Üretim kodu (`uretim_kodu.py`) satır silmez; skorlamada satır sayısı değişmemelidir.
  - 01.4 set özeti satır çıkarıldıktan sonraki tablodan güncellenir (`bolme_sayimini_guncelle`): set satır sayıları, hedef oranları ve toplam satır. Özet satırında "02.1'de N satır çıkarıldı; sayılar güncel" yazar. İlk sayım `bolme.satir_ilk` altında saklanır; seçimler "Bırak" yapılırsa ya da bölme yeniden yapılırsa ilk sayıma dönülür.

## 02.1 eşik formunda numaralar

- **Kartta ayar notu.** Veri profili kartında Tesadüf Olasılığı kural tablosunda satır olarak durmaz ve kural grubu sayısına girmez: kolon çıkarmaz, dört kuralın kullandığı sınırdır. Tablonun hemen üstünde tek satırlık «Ayar» notu olarak yazılır (geçerli değer + «i» ile uzun açıklama). Onaylanmış kartta kontrol kontrol gezinirken yalnız Kontrol 1'de ve «Bütün Kontroller»de görünür.
- Tesadüf Olasılığı da kontrol sayılır ve formda **1** numaradır. Kendi başına kolon yakalamaz; üç kuralın (Dönemde boş ya da sabit, Eksik sıçraması, Baskın değerin Tut / Çıkar önerisi) kolonu yakalayıp yakalamayacağını belirler.
- Toplam **15 kontrol, 25 kural, 15 ayarlanabilir sınır** (`gorunur_kontrol_sayisi`, `toplam_kural_sayisi`). Öteki kontroller 2–15 arasıdır.
- Veri Profili kartında da ilk satırdır: geçerli sınırı gösterir (`_genel_kontrol_satirlari`, satırda `ayar`).
- Numaralar yalnız eşik formunda yazar (`esik_formu` → `genel_no`, `esik_form_kontrolleri(ilk_no=2)`).

## 02.1 kural adları (gündelik dille)

Kural adları terimsizdir ve formda, Veri Profili kartında, eşik notunda ve hata metninde aynıdır (`KURAL_FORM_AD`; kart adları bundan türetilir: `KONTROL_ALT_AD`; eşik adı: `esik_adi`).

| Eski ad | Yeni ad |
|---|---|
| Boş hücre oranı | Çoğu boş kolon |
| Tek değer | Hep aynı değer |
| Baskın değer | Neredeyse hep aynı değer |
| Kimlik benzeri | Numara gibi kolon |
| Metinde çok değer | Çok çeşitli yazı kolonu |
| Birebir aynı | Birebir aynı kolonlar |
| Neredeyse aynı | Neredeyse aynı kolonlar |
| Gelecek penceresi | Adı geleceği anlatan kolon |
| Hedefle birebir | Hedefi fazla iyi bilen kolon |
| Dönemde boş ya da sabit | Bazı dönemlerde boş ya da hep aynı |
| Eksik sıçraması | Boş oranı birden değişmiş |
| Değer kayması | Sayılar topluca değişmiş |
| Özel kod | Boş yerine sayı yazılmış |
| Özel kod ve boş hücre | Hem boş hücre hem sayı |
| Metin olarak boş | Boş yerine yazı yazılmış |
| Yazım tutarsızlığı | Aynı değer farklı yazılmış |
| Negatif değer | Eksi değer |
| Uç değer | Aşırı büyük ya da küçük değer |
| Pencere tutarlılığı | Kısa süre uzun süreden büyük |
| Tutar ve adet | Adet ile tutar tutmuyor |
| Tekrar eden satır | Aynı satır birden fazla |
| Setler arası çakışma | Aynı kayıt iki sette |
| İlk dönemler (öneri sınırı) | Baştaki dönem sınırı |
| Bayrak sınırı (öneri sınırı) | Ek kolon sınırı |

"Tarih kolonu", "Dönemden sonraki tarih", "Çıkarma sınırı" ve "Boş sayma sınırı" aynı kaldı.

## 02.1 kontrol başlıkları (gündelik dille)

Başlık konuyu, kural adı o konudaki bulguyu söyler; ikisi aynı sözle yazılmaz (`PROFIL_KONTROLLERI`, `KONTROL_GRUPLARI`, `ESIK_KONTROL`).

| No | Eski başlık | Yeni başlık |
|---|---|---|
| 1 | Tesadüf Olasılığı | aynı |
| 2 | Eksik Oranı Yüksek | Boş Hücreler |
| 3 | Sabit ya da Neredeyse Sabit | Değişmeyen Kolonlar |
| 4 | Çok Fazla Farklı Değer | aynı |
| 5 | Tarih Kolonu | aynı |
| 6 | Aynı ya da Neredeyse Aynı Kolonlar | Birbirinin Aynısı Kolonlar |
| 7 | Sızıntı Riski | Tahmin Anında Bilinmeyen Bilgi |
| 8 | Dönemler Arası Tutarsızlık | Dönemden Döneme Bozulan Kolonlar |
| 9 | Gizli Eksik | Boş Yerine Başka Şey Yazılmış |
| 10 | Kategori Yazım Tutarsızlığı | Yazım Farkları |
| 11 | Beklenmeyen Negatif | Eksi Olamayacak Değerler |
| 12 | Uç Değer Yoğunluğu | Aşırı Değerler |
| 13 | İlişkili Kolonlar Arası Tutarsızlık | Birbirini Tutmayan Kolonlar |
| 14 | Tekrar Eden Satır | aynı |
| 15 | Setler Arası Çakışma | Setlerde Ortak Kayıt |

## 02.1: "Öneri alınamadı" etiketi kaldırıldı

- Birebir aynı ve neredeyse aynı kolon gruplarında kalacak kolonu kod önerir; kararı dil modeli verir (bkz. "02.1.2: kararı dil modeli verir").
- Eskiden kural önerisinin kaynağı `kural` yazılıyor, ekran bunu "Öneri alınamadı" ve "dil modeline ulaşılamadı" diye gösteriyordu. Öneri aslında vardı ve seçili geliyordu.
- Artık kaynak `kod`; ekranda "Önerilen" ve "Kaynak: Kod (sabit kural)" yazar. Bölüm notu "Kalacak kolonu kod önerir" der.
- Kural: başka bir kontrolde çıkarılmayan, en az düzeltme ve karar isteyen kolon; eşitlik varsa adı kısa olan. Neredeyse aynı grupta önce hedefi daha iyi bilen kolon; isabetler eşitse aynı kural.

## 02.1 kontrolleri yalnız Train'e bakar

- **Kural.** Kolon hakkında karar doğuran bütün kontroller yalnız Train (MS) satırlarına bakar (01.4 bölmesi). Val, test ve OOT satırları karara karışmaz.
- **Neden.** Tablonun tamamına bakınca iki hata oluyordu: Train'deki sorun (hep aynı değer, çoğu boş) öteki setlerin içinde eriyip kaçıyordu; test'teki tek bir satır da (dev değer, -999) kolon kararını değiştiriyordu. İkincisi sınama sonucunu taraflı yapar.
- **Tablonun tamamına bakanlar.** Tekrar Eden Satır, Setlerde Ortak Kayıt, hedef dağılımı (gösterim) ve yeni "Train Dışında Bozulan Kolonlar" kontrolü.
- **01.4 seçenekleri.** Train dışında set ayrılmadıysa ya da bölme okunamıyorsa bütün satırlar Train sayılır; "Train Dışında Bozulan Kolonlar" kontrolü "Uygulanmadı: Train dışında set yok" yazar. Yalnız var olan setlere bakılır (val yoksa val'e bakılmaz).
- **Kod.** `profil_hesapla`: `train_ayri`, `df = df_tum.loc[egitim]`; `profil_kapsam.train` True olur. Adım metni ve kartın bilgi balonu kapsamı yazar.

### Train Dışında Bozulan Kolonlar (16. kontrol)

- **Ne arar.** Kolon Train'de sağlamken Train dışındaki bir sette tamamen boş mu, hep aynı değerde mi, ya da boş oranı Train'dekinden "Boş oranı birden değişmiş" sınırından fazla farklı mı (`profil_ek.set_disi_bozulma`).
- **Şans payı.** Az satırlı sette bu şans eseri olabilir; şans eseri olma ihtimali Tesadüf Olasılığı sınırının (sınanan set sayısına bölünmüş) altındaysa bulgu sayılır.
- **Sonuç.** Tut / Çıkar sorulur. Bölme zamana göreyse ve kolon en güncel dönemlerde (Validasyon / OOT) tamamen boş ya da hep aynıysa öneri Çıkar; öteki durumlarda Tut.
- **Hedefe bakmaz.** Yalnız kolonun dolu olup olmadığına bakar; bu yüzden sınama setine bakması sonucu taraflı yapmaz.
- Sayım: 16 kontrol, 26 kural, 15 ayarlanabilir sınır. Tesadüf Olasılığı dört yerde kullanılır.

## 01.4: kaydedilen özel bölme ayarı yenilemede kayboluyordu

- **Belirti.** 01.4 kartında bir ayar değiştirilip (örneğin Test (OOS) Seti: Kullan) "Bu Ayarları Seç"e basıldıktan sonra sayfa yenilenince ya da adıma geri dönülünce kart yine önerilen değerlerle (Kullanma) açılıyordu. O hâlde "Bu Ayarları Seç"e basılırsa öneri, kayıtlı ayarın üstüne yazılıyordu.
- **Neden.** `/bolme_kaydet` modu `durum["_bolme_mod"] = "ozel"` yapıyor, hemen ardından `bolme_kartini_tazele` kartı AÇIK KARTIN ESKİ MODUYLA ("oneri") yeniden kuruyordu; `bolme_karti` de bu modu duruma geri yazıyordu. Ayarın kendisi doğru kaydediliyor, yalnız mod "oneri"ye dönüyordu. Ön yüz "oneri" modundaki açık kartta taslağı öneriyle doldurduğu için (`bolmeTaslagiOneriyleDoldur`) seçim ekrandan kayboluyordu.
- **Düzeltme.** `akis_faz01.bolme_kartini_tazele` modu açık karttan değil durumdan okur (`bolme_karti(durum)`).
- **Kapsam.** Düzeltmeden önce kaydedilmiş çalışmalarda mod "oneri" kalmıştır; o çalışmada ayar bir kez yeniden seçilip onaylanmalıdır.
- **Değişmeyen.** Seçim "Bu Ayarları Seç"e basılınca kaydedilir; basılmadan sayfa yenilenirse taslak tarayıcıda kaldığı için kaybolur.
- **Test.** `bolme_mod_test.py` (12): gerçek uç noktası üzerinden kaydet, yenile, onayla (bölme Test (OOS) ile uygulanır), geri dön, öneriye dön, yeniden özel.

## 02.1: Train dışındaki setlerde görülen değer sorunları

- **Neden.** Kontroller yalnız Train'e baktığı için yalnız Test ya da Validasyon'da görülen uydurma sayı (-999), dev değer ve topluca kayma hiçbir yerde görünmüyordu.
- **Kural (`profil_ek.set_disi_deger`).** Üç tür, her bulgu `set` taşır; kolon ve set başına tek bulgu:
  - **Uydurma sayı:** sette eşikten fazla yazıyor, Train'de yok ya da eşiğin altında; fark şans eseri değil (iki oran testi, sınır set sayısına bölünür). «Boş Yerine Başka Şey Yazılmış»a eklenir. Öneri `kod_bos` (yalnız boş say); bayrak üretilmez, çünkü Train'de hep 0 olurdu.
  - **Dev değer:** sette Train'in normal aralığının (Train'in %1 ve %99'u, «Aşırı Değerler» katı) dışında değer var, Train'de yok. «Aşırı Değerler»e eklenir; öneri kırpma (sınırlar Train'den).
  - **Sayı kayması:** sıfır dışı değerlerin %25, %50, %75'i Train ile set arasında aynı yönde «Sayılar topluca değişmiş» sınırı kadar (10 kat) farklı. «Train Dışında Bozulan Kolonlar»a eklenir; yuvarlak katta (10, 100, 1.000) öneri Çıkar, değilse Tut.
- **Dönem kuralları.** Yalnız Train'in dönemlerine bakar; zamana göre bölmede en güncel dönemlerdeki bozulma (boş, hep aynı, boş oranı, uydurma sayı, dev değer, kayma) bu kurallarda çıkar. Form açıklamaları bunu yazar.
- **Sayım değişmedi:** 16 kontrol, 26 kural, 15 sınır (bulgular var olan kurallara eklendi).
- **Test.** `setdeger_test.py` (17): rastgele bölmede 31 kolonda yanlış alarm yok.

## 02.1: eski kuralla çıkarılmış profil uyarısı

- `PROFIL_KAPSAM_SURUMU = 3` (`profil_kapsam.surum`). 1: tablonun tamamı; 2: yalnız Train; 3: Train dışı değer sorunları da.
- Eski sürümlü profil (`profil_eski_mi`) için: 02.1 kartının üstünde sarı uyarı (`eski_uyari`, kart yenilemede canlı kurulur) ve akış 02.1'i geçtiyse cevabın sonunda çalışma başına bir kez aynı uyarı (`_profil_eski_uyarildi`).
- Uyarı ne yapılacağını söyler: 02.1'e geri dönülür, profil yeniden çıkar; eşikler ve kararlar korunur.
- **Kendiliğinden yeniden hesaplanmaz:** profil değişirse 02.1 sonrası adımların (02.2, 02.3, SFA) dayandığı tablo da değişir; bunu kullanıcı görmeden yapmak sonraki adımları sessizce geçersiz kılardı.

## Değişken defteri (JSON)

> **Sürüm 2 (aşağıda "Değişken defteri sürüm 2" bölümü):** üst anahtarlar `kalan` / `cikarilan` yerine `onaylanan` / `reddedilen` / `rol`; kayıtta `anlam` yerine `aciklama`; 02.1.2 aşamaları onaylandıkça `kararlar`. Bu bölümdeki kalıcı kayıt (`durum["defter"]`) ve 02.2 / 02.3 davranışı aynıdır.

- **Dosya.** `AMP_KAYITLAR/calismalar/<çalışma>/ciktilar/degisken_defteri.json` (`fe_agent/degisken_defteri.py`). Baz veri profili oluştuğu andan itibaren HER ADIM SONUNDA yeniden yazılır (`akis_sohbet._tamamlandi_yaz` → `guncelle`; içerik değişmediyse yazılmaz).
- **İçerik.**
  - `kalan`: o an veri setinde duran her değişken (ham + üretilen): `ad`, `eski_ad`, `rol`, `kaynak` (ham / cozum / kural / kesif), `anlam`, `ifade`, `kaynak_kolonlar`, `ozet`.
  - `cikarilan`: çıkarılan ham kolonlar (01.2.3.1, 01.3 süreç dışı, 02.1), üretilip reddedilenler ve sonraki adımlarda elenenler (03 kalite, 04 seçim): aynı alanlar + `adim`, `neden`.
  - `ozet` 01.2.3.1 tablosundaki alanlar: tip, boş oranı, tekrar oranı, tekil değer, en sık değerler, min, medyan, ortalama, max. Ham kolonda veri seti profilinden; üretilen değişkende üretildiği an tablodan (`ozet_cikar`). Kişisel veri taşıyan kolonun değerleri yazılmaz.
- **Kalıcı kayıt `durum["defter"]`** (adım yeniden çalışınca silinmez): `uretilen` {ad: kayıt}, `red` {anahtar: kayıt}, `elenen` {ad: {adim, neden}}.
  - 02.2: üretilenler kaydedilir; önceki turda üretilip bu turda üretilmeyenler reddedilenlere geçer. Ölçülüp seçilmeyen dönüşümler (birim × dönüşüm) ölçüm özetinden türetilir (`kural_secilmeyenler`), ayrıca saklanmaz.
  - 02.3: denetimden geçemeyen, önerilip seçilmeyen ve hesaplanamayan öneriler reddedilenlere geçer.
  - 02.2 yeniden çalışınca düşen 02.3 kolonları reddedilmiş sayılmaz (`adim_silindi`).
- **02.3 aynı değişkeni yeniden üretmez.**
  - Dil modeline iki liste gider (`kesif_notu` → `llm.kesif_ifade_oner(onceki_uretilen, onceki_reddedilen)`): "zaten üretilmiş" ve "denenip reddedilmiş"; "bunları ya da aynı hesabı yapanları önerme" denir.
  - Dönen öneriler ayrıca kodla elenir (`tekrar_mi`): aynı ad ya da aynı ifade imzası (`ifade_imza`: boşluk, harf büyüklüğü, `a + b` / `b + a`, `a * b` / `b * a` farkı silinir). Elenen sayısı adım metninde yazar.
  - Önceki turda 02.3'te üretilen ve sonradan elenmemiş değişkenler listeye taşınır ("önceki turda üretildi"); seçilmezse reddedilenlere geçer.
- **Sınır.** İmza yalnız 02.3 ifadelerinde hesaplanır; kural tabanlı değişkenle aynı hesabı yapan bir 02.3 ifadesi kodla yakalanmaz, yalnız dil modeline verilen listeyle önlenir.
- **Test.** `defter_test.py` (25).

## 05: dört veri seti karşılaştırması

- **Ne.** 05.1 Model Karşılaştırması adımı, var olan Baz / Zengin karşılaştırmasının yanında dört veri setini ölçer (`akis_faz05.dortlu_karsilastir`, `model.coklu_karsilastir`): Ham (01 sonu), Temizlenmiş (02.1 sonu), + Kural (02.2 sonu), + AI (02.3 sonu). Veri setleri `akis_faz02.asama_df` ile kurulur. Sonuç `durum["model"]["dortlu"]`.
- **Kural.**
  - Model yalnız 01.4'te Train (MS) kalan satırlarla kurulur.
  - Dört veri seti aynı satırlar ve aynı bölme: 02.1'de çıkarılan satırlar Ham'dan da çıkar; Train ve ölçüm satır sayıları tutmuyorsa metinde uyarı yazar.
  - Ölçüm 01.4'teki düzene göre: Validasyon (OOT) varsa orada, yoksa Test (OOS)'ta, o da yoksa Train içinde çapraz doğrulama (01.4 katları; yoksa 5 kat, kimlik bazlı bölmede gruplu). Hangi sette ölçüldüğü ve satır sayısı sonuçta yazar.
  - Tohumlar 01.4'ten (`model_seedleri`): "Çoklu tekrar"da oradaki liste; "Sabit bölme"de oradaki tohumdan başlayan 5 ardışık tohum. Baz / Zengin karşılaştırması da aynı tohumları kullanır.
  - Hazırlık dört sette aynı: sayı olmayan kolon Train'deki sıklığına göre sıra numarasına çevrilir; 300'den fazla değişkende Train'de tek başına ayırma gücü en yüksek 300 alınır.
  - 02.1'de sızıntı şüphesiyle çıkarılan kolonlar Ham'a da alınmaz (Ham'ı haksız yere yüksek gösterirdi); metinde yazar.
- **Çıktı.** Satır başına değişken sayısı, ROC-AUC, Gini, KS ve Ham'a göre fark (ortalama ± standart sapma, %95 güven aralığı). Altında her adımın bir önceki satıra göre katkısı ve hükmü (güven aralığı sıfırı içeriyorsa "ayırt edilemiyor"). Bir adımda değişken eklenmediyse satır öncekiyle aynıdır ve model yeniden kurulmaz.
- **Eski düzen** (`updt_modu` False): dörtlü karşılaştırma yapılmaz, nedeni yazar.
- **Test.** `dortlu_test.py` (21 + 3).

## Denetimde düzeltilenler (01.4, 05)

- **Zamana göre bölmede eğitim satırları (`model.karsilastir`).** Eğitim "test dönemi dışındaki her satır" alınıyordu: Test (OOS) satırları ve eğitim ile test arasındaki boşluk (gap) dönemleri de modele giriyordu. Artık yalnız Train satırları (`egitim_maske`).
- **05 plan metinlerinde bölme satırı.** "rastgele %80 / %20" sabit yazıyordu; artık 01.4'te uygulanan bölmenin özeti (`_bolme_adi` → `bolme_ozeti`).
- **Tohumlar.** Karşılaştırma `model.SEED` (42) ile sabitti; 01.4'teki tohum seçimi kullanılmıyordu.
- **01.4 modu.** Bkz. "01.4: kaydedilen özel bölme ayarı yenilemede kayboluyordu".

## 02.1 kartı: analiz ve kararlar aynı yerde

- **Ne değişti.** Kartta "Analiz" ve "Kararlar" sekmeleri kalktı. Kontrol satırı açılınca her kolonun bulgusu, önerisi (gerekçesi ve kaynağıyla) ve seçimi AYNI tabloda durur (`Kolon | Bulgu | Önerilen | Seçiminiz`); karar orada verilir ve değiştirilir. "Kararlara Git" düğmesi ve ayrı karar bölümleri yok.
- **Düzen (`profilKartiEkle`).**
  - Önerilerin özeti ("Öneriler" kutusu, öneriden farklı seçim sayısı, "Hepsini Önerilere Döndür") Kontroller tablosunun üstünde.
  - Birleşik kontrolde her üye kural kendi başlığı altında (`pf-uye-baslik`); karar, düzeltme ve çözüm üye bazında.
  - Seçim istemeyen kuralda (çözümü olmayan üretime girmez, bilgi) tablo iki sütun: `Kolon | Bulgu`.
  - Toplu seçim kuralın kendi tablosunun üstünde: Tut ya da Çıkar'da "Hepsini Tut / Hepsini Çıkar", düzeltmede seçim kutusu ve "Hepsine Uygula"; seçeneklerin açıklaması bir kez yazar.
  - Aynı ve neredeyse aynı kolon gruplarında kalacak kolon aynı yerde seçilir (`pfAyniTablosu`); yalnız bulgu gösteren `pfAyniAnaliz` kaldırıldı.
- **Tut ya da Çıkar kolon bazındadır.** Kolon birden çok kuralda yakalandıysa her satırda o kuralın önerisi ve gerekçesi yazar; öteki kurallar ve kolonun birleşik önerisi (bir kural Çıkar öneriyorsa Çıkar) notla belirtilir. Bir satırda değişen karar öteki satırlarda da değişir.
- **Açılış.** Karar beklerken seçim isteyen kontroller açık gelir; onaylanmış (kilitli) kartta kapalıdır, açılınca "Seçiminiz" yerine onaylanan karar yazar.
- **Gönderilen gövde değişmedi** (`dogrulama: {adim, cikar, ayni, cozum, duzeltme}`); arka uçta değişiklik yok.
- **Düzeltilen etiket.** Tesadüf Olasılığı satırında "Üç kuralda kullanılır" yazıyordu; dört yerde kullanılıyor.
- **Test.** `birlesik_ui.js` (14), güncellenen `kgrup_ui.js`, `aksiyon_ui.js`, `ayni_ui.js`.

## 02.1 iki adım: Kontrol Ayarları ve Bulgular ve Kararlar

- **Ne değişti.** 02.1 Veri Profili ve Kalite artık iki adımdır; sohbette tek blok (alt başlıklı), sol panelde tek satır (`ADIM_GRUPLARI`, grup `veri_profili`, başlık `GRUP_ADI_VERI_PROFILI`). 02.2 ve 02.3'ün numarası değişmedi.
  - **02.1.1 Kontrol Ayarları** (`profil_ayar`): kontrollerin sınırları (eşik formu). `girdi = veri_profili_girdi`, plan yok, `uygula = profil_ayar_uygula` (yalnız özet: değiştirilen sınırlar). Form gövdesi `{"dogrulama": {"adim": "profil_ayar", "esikler": {...}}}`; eski ön yüzün yolladığı `"veri_profili"` de kabul edilir.
  - **02.1.2 Bulgular ve Kararlar** (`veri_profili`): profil onaylanan sınırlarla çıkarılır (`veri_profili_plan`), kartta bulgu, öneri ve seçim aynı yerdedir; onayda `veri_profili_uygula`. Girdi aşaması yok.
- **Geri dönüş.** Yalnız kararları değiştirmek için 02.1.2'ye, sınırları değiştirmek için 02.1.1'e dönülür; 02.1.1 onaylanınca profil yeni sınırlarla yeniden çıkar.
- **Eski çalışmalar (`SIRA_SURUMU = 16`).** Araya bir adım girdiği için konumlar kaydırılır (`_SIRA_GOCLERI[16]`): 02.2 ve sonrasında duran çalışma yerinde kalır; eski 02.1'de duran çalışma 02.1.1'de yeniden açılır (`_YENIDEN_ACILAN[16]`), sınırları ve kararları korunur. Faz 01 dışına eklenen adım sürüm 12 göçündeki sayıma girmez (`_FAZ01_DISI_GOCLER`).
- **Yenileme.** `profil_gecmisini_tazele` ayar formunu `profil_ayar` satırında (eski kayıtta `veri_profili` satırında) kilitli ve onaylanan değerlerle, kartı `veri_profili` satırında güncel hâliyle çizer.
- **Düğme.** "Ayarları Onayla ve Bulgulara Geç".
- **Test.** `iki_adim_test.py` (26): numaralar, akış, yanlış adıma gelen gövde, eski çalışmaların konumu, yenileme.

## 02.1: etkin boş (boş hücre + boş yerine yazılmış değer)

- **Sorun.** Boş oranına bakan kurallar yalnız boş hücreyi sayıyordu. Boşları -1 ya da «bilinmiyor» ile doldurulmuş kolon "hiç boşu yok" görünüyor, %85'i -1 olan kolon yalnız "Boş Yerine Başka Şey Yazılmış"a takılıp üretime giriyordu. Kod payı dönemden döneme ya da Validasyon'da sıçrayan kolon da yakalanmıyordu.
- **Etkin boş (`profil_ek.etkin_bos_bilgisi`, `etkin_bos_donustur`).** Boş hücre + özel kod (aynı kural: `_gizli_eksik`; boş hücresi de olan kolonda paya bakılmaz) + boş anlamlı yazı (`METIN_BOS_DEGERLER`; "unknown", "missing", "bilgi yok", "veri yok" vb. eklendi; "yok" tek başına alınmaz, var / yok gerçek değerdir). Train satırlarından.
- **Nerede kullanılır.**
  - **Boş Hücreler:** etkin boş oranı sınırı aşan kolon da çok boş sayılır (`teshis.cok_bos`; `p["etkin_bos"]` kolonun dökümünü tutar). Bulgu: "Boş hücre %0; boş yerine yazılmış -1 sayısı %85: birlikte %85 boş". Kolon "Boş Yerine Başka Şey Yazılmış"ta ikinci kez sorulmaz.
  - **Dönem kuralları** (dönemde boş, boş oranı birden değişmiş, sayılar topluca değişmiş) ve **Train Dışında Bozulan Kolonlar** (boş, boş oranı farkı): değer boşa çevrilmiş tablodan hesaplanır; bulguda "(boş yerine yazılan -999 de boş sayıldı)" yazar.
  - **Eksik değer dağılımı** (karttaki çubuk, profil tablosundaki NULL_RATIO) etkin boşla sayılır; kartta kaç kolonda değerin boş sayıldığı yazar.
- **Çözüm.** Bu kolonlarda değer her zaman boşa çevrilir (`_duzeltme_ogren` zorunlu kayıt: `duzeltme_bilgi.gizli_eksik[k] = kod_bos` ya da `metin_bos[k]`); böylece «dolu mu» bayrağı doğru satırları boş sayar ve üretim kodu aynı yoldan uygular. Çözüm seçeneklerine **"Değer gerçektir; kolonu olduğu gibi kullan"** (`oldugu_gibi`) eklendi: seçilirse değer boşa çevrilmez, kolon üretime girer (`etkin_bos_gercek`, `kusurlu_kolonlar`).
- **Yazım farkı ve farklı değer sayısı.** Farklı değer sayısı yalnız yazım farkı yüzünden sınırı aşan kolon (30 değer, 90 yazım) artık "Çok Fazla Farklı Değer"e takılmaz (`sfa.profil_cikar`, `teshis.yazim_kardinalite`); Yazım Farkları kuralı yakalar ve tek yazımı önerir. "Olduğu gibi bırak" seçilirse kolon çok çeşitli kalır ve üretime girmez.
- **Sürüm.** `PROFIL_KAPSAM_SURUMU = 4`; eski profil uyarısı nedeni sürüme göre yazar.
- **Test.** `etkin_bos_test.py` (25).

## 02.1.2: kararı dil modeli verir; "Boş Yerine Sıfır Yazılmış" kuralı

- **İlke.** Kod kolonun sayılarına bakıp bulguyu ve kendi önerisini (gerekçesiyle: tesadüf olasılığı, ayırma gücü, pay) çıkarır. **Kararı dil modeli verir:** takılan her kolonda kolonun anlamına, takıldığı kurala ve kodun bu kanıtına birlikte bakar. Seçili gelen öneri dil modelinin kararıdır; kullanıcı her kararı elle değiştirebilir.
- **Neden.** Kodun kararı sabit sınıra dayanır ("fark şans eseri değil ama katkı küçük: Çıkar" gibi) ve kolonun ne olduğunu bilmez. Aynı sayılar anlamca önemli bir kolonda Tut, anlamsız bir kolonda Çıkar demek olabilir.
- **Gelişim.** Önce yalnız dört yerde ikinci görüş olarak eklendi (sızıntı, özel kod, sıfır, aynı kolonlar; ayrım ölçülmüş bir kurala değil "karar sayılardan çıkar mı" yargısına dayanıyordu), sonra bütün bulgulara genişletildi, son olarak görüş karara çevrildi.
- **Kapsam** (`akis_faz02._profil_llm_gorusleri`): kodun öneri verdiği bütün kolon bulguları.
  - **Bütün Tut ya da Çıkar kararları** (`KARAR_KONTROLLERI`): tahmin anında bilinmeyen bilgi (tür `sizinti`); neredeyse hep aynı değer, dönemden döneme bozulan, birbirini tutmayan, Train dışında bozulan kolonlar (tür `karar`).
  - **Bütün düzeltmeler** (`DUZELTME_KONTROLLERI`): boş yerine sayı (tür `kod`), boş yerine sıfır (tür `sifir`); boş yerine yazı, yazım farkı, eksi değer, aşırı değer (tür `duzeltme`).
  - **Çözüm seçimleri** (`COZUM_KONTROLLERI`, birden çok seçeneği olanlar; tür `cozum`).
  - **Birbirinin Aynısı Kolonlar**: grupta hangi kolon kalsın (tür `ayni`).
  - **Satır kuralları** (Tekrar Eden Satır, Setlerde Ortak Kayıt; tür `satir`): kolon değil satır kararı; dil modeline tablonun kimlik ve dönem kolonları (açıklamalarıyla) ve bulgu gider. Kodun önerisi `_satir_onerileri_kod`; karar `satir_onerileri` içinde `p["llm_gorus"]`tan okunur.
- **Kapsam dışı.** Yalnız seçeneği olmayan bulgu (hep aynı değer; tek çözümü Çıkar olan kolon): seçilecek bir şey yoktur.
- **Tek tıkla toplu seçim** (`profilKartiEkle`: `uyeTopluSec`, `hepsiTopluSec`, `topluDugmeler`): «Dil Modelinin Kararlarını Seç» ve «Kodun Önerilerini Seç».
  - **Genel:** öneriler kutusunda; bütün kurallara uygulanır. Tut / Çıkar kolon bazında birleşiktir (kolonun herhangi bir kuralı Çıkar diyorsa Çıkar).
  - **Kural bazında:** her kuralın (üye kontrolün) tablosunun başında; yalnız o kuralın satırlarına uygulanır. Tut / Çıkar kolon içindir: kolon başka kuralda da varsa oradaki satır da değişir.
  - Düğmelerin yanında dil modeli ile kodun kaç yerde farklı olduğu yazar. Dil modelinden karar alınamayan satırda ikisi de kodun önerisini seçer. Düğmeler yalnız karar beklerken ve dil modelinden en az bir karar alınmışsa görünür. Toplu seçimden sonra satırlar tek tek değiştirilebilir.
- **Dil modeline giden bilgi.** Kuralın adı, kolon adı, onaylı açıklaması, kolon kartındaki ölçüsü, bulgunun metni, seçenekler (kodların adlarıyla), kodun önerisi ve **kodun gerekçesi** (sayısal kanıt). Satır verisi gitmez. Emin değilse ya da anlamı çıkaramıyorsa kodun önerisini seçer (`llm.SISTEM_PROFIL_GORUS`).
- **Kısa çıktı** (`llm._profil_gorus_parca`, `_profil_gorus_coz`): dil modelinin hızını çıktı uzunluğu belirler. Bulgular satır numarasıyla gider, cevap `no|seçim|gerekçe` satırlarıdır. JSON cevap da okunur.
- **Gerekçe dil modelinin kendi yorumudur.** Her kararda yazılır (en çok 20 sözcük: kolonun anlamı ve bu bulguda neden bu karar); kodun gerekçesini tekrarlaması istemde yasaktır. Kodun sayısal gerekçesi ayrı kutuda ("Kodun önerisi") durur ve dil modelinin gerekçesi yerine hiçbir zaman yazılmaz; dil modeli gerekçe yazmadıysa "Dil modeli bu karar için gerekçe yazmadı." görünür (`DM_GEREKCE_YOK`). Önceki sürümde aynı kararda kodun gerekçesi dil modelinin gerekçesi gibi gösteriliyor, iki kutuda aynı cümle yazıyordu. Canlıda görülen sorun: 1.468 bulgulu tabloda uzun kimlikli JSON çıktıyla 180 saniyede yalnız 440 karar alınabilmişti.
- **Kararın öneriye yazılması** (`_gorusu_karara_yaz`): Tut / Çıkar ve düzeltmelerde `p["llm_oneri"][kontrol][kolon] = {oneri, gerekce, kaynak: "dil modeli", kod_oneri, kod_gerekce}`; çözümlerde `p["cozum_oneri"][kolon]` (aynı alanlar); aynı kolon gruplarında grubun sırası ve `oneri`. Varsayılan seçimler (`_karar_varsayilan`, `duzeltme_secimi`, `cozum_secimi`, `_ayni_kalan`) bu öneriyi okur (`ONERI_KAYNAKLARI`). Kolon birden çok Tut / Çıkar kuralındaysa biri Çıkar diyorsa kolon Çıkar'dır (değişmedi).
- **Karar alınamayan bulguda** kodun önerisi seçilidir (kaynak `kod`), satırda "Dil modelinden karar alınamadı; kodun önerisi seçili." yazar.
- **Saklama.** `p["llm_gorus"][kontrol][anahtar] = {secim, gerekce, kod_oneri, kod_gerekce, imza}`. İmza (kolon, açıklama, bulgu, seçenekler, kodun önerisi ve gerekçesi) değişmediyse aynı soru yeniden sorulmaz. Sayım: `p["llm_gorus_sayim"] = {oge, sorulan, alinan, gorussuz, farkli, hata, sifir_aday}`.
- **Dalga dalga sorma** (`llm.profil_gorus_al`): 25'lik parçalar (`PROFIL_GORUS_PARCA`; gerekçe her kararda yazıldığı için), her dalgada 8 parça (200 bulgu) birlikte; dalga bitince sonraki başlar. Bütçe (profil çıkarılırken 60 sn, `PROFIL_GORUS_BUTCE`) dolunca yeni dalga başlatılmaz; böylece istek bittikten sonra arkada çalışan çağrı kalmaz. Sıra: önce anlam olmadan hiç karar verilemeyenler (sızıntı, özel kod, sıfır, aynı kolonlar), sonra öteki kararlar, düzeltmeler, çözümler, satır kuralları.
- **Kararların tamamlanması.** Çok bulgulu tabloda kararlar profilin çıkarıldığı tek isteğe sığmaz (istek 5 dakikada kesilir).
  - `akis_faz02.profil_kararlari_tamamla(durum)`: karar alınmamış bulguları yeniden sorar; profil yeniden hesaplanmaz, alınmış kararlar yeniden sorulmaz. Karar aşaması (`_karar_asamasi`: kararları al, sıfır bulgularını kur, `_gorusu_karara_yaz`) yeniden çalıştırılabilir; kodun önerisi `_kodun_onerisi` ile `kod_oneri` alanından okunur, dil modelinin kararıyla karışmaz.
  - `webapp /profil_karar_devam` (POST): yalnız 02.1.2 kartı karar beklerken çalışır; çağrı başına yaklaşık 150 sn (`PROFIL_GORUS_DEVAM_BUTCE`); yanıt tazelenmiş kartı taşır.
  - **Ekran** (`profilKartiEkle`, `PF_DEVAM`): karar alınmayan bulgu kaldıkça kart ucu kendiliğinden çağırır ve her yanıtta yerinde yeniden çizilir; öneriler kutusunda ilerleme şeridi ("Dil modeli kararları alınıyor: 440 / 1.468") ve «Durdur» düğmesi vardır. Sürerken seçim ve onay kapalıdır (yeniden çizimde seçim kaybolmasın). Durdurulunca, iki istek üst üste yeni karar getirmeyince ya da hata olunca durur ve «Kalanları Dil Modeline Sor» düğmesi çıkar. Geçmiş kartta ve eski profilde çalışmaz.
- **Kart.** Satırda öneri alanları dil modelinin kararını taşır (`karar_oneri` / `duzeltme.oneri` / `cozum.oneri`, kaynak `dil modeli`); kodun önerisi `kod = {secim, ad, gerekce, farkli}` (`kod_karti`); grupta `g.kod`. Kontrolün `oneri_kaynagi` alanı `dil modeli` olur.
- **Ekran** (`profilKartiEkle` içinde `kodBlogu`, `pfAyniTablosu`): "Önerilen" hücresinde dil modelinin kararı, "Kaynak: Dil modeli (kolonun anlamı ve kodun bulgusu)" ve gerekçesi; altında "Kodun önerisi" kutusu (kodun gerekçesiyle). Aynıysa mavi ve "Dil modeliyle aynı"; farklıysa sarı, "Dil modelinden farklı" ve "Kodun önerisini seç" düğmesi. Özet kutusu kaç bulguda kararı dil modelinin verdiğini, kaçında koddan farklı olduğunu ve kaçında karar alınamadığını yazar.
- **Kural metinleri.** "Ne Olacak" sütunundaki ve eşik formundaki "Öneri: ..." cümleleri kodun kuralını anlattığı için "Kodun önerisi: ..." oldu.
- **Boş Yerine Sıfır Yazılmış** (`sifir_bos`; "Boş Yerine Başka Şey Yazılmış" kontrolünün dördüncü kuralı):
  - **Aday** (`profil_ek.sifir_adaylari`): sayı kolonu, hiç boş hücresi yok, etkin boş bulgusu yok, ikiden fazla farklı değeri var, 0 yazan satırların payı "boş yerine sayı" sınırının (önerilen %1) üstünde.
  - **Bulgu.** Yalnız dil modelinin «0 bu kolonda gerçek bir değer olamaz» dediği adaylar listelenir (yaş, boy gibi). Dil modeline ulaşılamazsa kural çalışmaz ve satırında «Uygulanmadı: dil modeline ulaşılamadı» yazar.
  - **Seçenekler.** «Sıfırı boş say» seçili gelir (dil modelinin kararı): 0'lar boş hücreye çevrilir (`kolon_cozum.duzeltme_uygula`), öteki değerler aynen kalır. Kodun önerisi «Olduğu gibi bırak»tır (sayılardan anlaşılamaz).
- **Sayım:** 16 kontrol, 27 kural, 15 ayarlanabilir sınır.
- **Sürüm.** `PROFIL_KAPSAM_SURUMU = 12`; önceki sürümle çıkarılmış profilde "profil eski kuralla çıkarılmış" uyarısı çıkar ve profil yeniden çıkarılınca kararlar alınır. Profil yeniden çıkınca yalnız kullanıcının öneriden farklı seçtikleri taşınır; gerisi yeni öneriyi (dil modelinin kararını) alır.
- **Test.** `gorus_test.py` (18), `gorus2_test.py` (22; bütün bulgu türleri, varsayılan seçimler, süre hesabı), `gorus3_test.py` (11; satır kuralları), `gorus4_test.py` (17; kısa çıktı, dalga, kararların parça parça tamamlanması), `devam_uc_test.py` (4; arka uç ucu), dil modeli cevabı taklit edilerek; `karar_ui.js` (21), `toplu_ui.js` (18; toplu seçim düğmeleri), `devam_ui.js` (14; kendiliğinden tamamlanma, durdurma, hata, bantlar). Gerçek dil modeliyle canlı ortamda denenmedi.

## 02.1: eksik oranı çubuğunda dar bantlar

- **Sorun.** Karttaki "Eksik Değer Oranına Göre Kolonlar" çubuğunda "%5 ile %80 arası" tek banttı: %6 boş kolonla %79 boş kolon aynı yerde görünüyordu.
- **Yeni bantlar** (`akis_faz02.eksik_bantlari`, `NULL_ARA`): Eksik yok; %5 ve altı; %5 ile %20; %20 ile %50; %50 ile sınır; sınır üstü. Son sınır "Boş Hücreler" eşiğidir (önerilen %80, ayarlanabilir); ara sınırlardan o eşiğin altında kalanlar kullanılır (eşik %40 ise: %5–20, %20–40).
- **Ara sınırların dayanağı.** Yaygın uygulama: %5'e kadar boşluk ihmal edilebilir; %20'ye kadar doldurma sonucu pek değiştirmez; %50'ye kadar doldurulan değer kolonun önemli bir kısmını oluşturur; üstünde kolonun çoğu boştur ve bilgi daha çok "dolu mu" sorusundadır. Bu sınırlar yalnız gösterim içindir; hiçbir kolon kararını değiştirmez (karar yine "Boş Hücreler" eşiğiyle verilir).
- **Veri.** `null_ozet["bantlar"] = [{alt, ust, n}]` ("orta" sayımının dökümü); kartta `eksik_bant`. Eski profilde alan yoktur, çubuk tek bantla çizilir.
- **Renk.** Aynı tonun açıktan koyuya basamakları (`pf-az`, `pf-bant1..4`, `pf-asiri`).
- **Paylar** (hesaptan, sabit sayı yok): her bandın payı = banttaki kolon / incelenen kolon. Çubuğun altındaki ortalı tabloda (`pf-eksik-tablo`) her bant için kolon sayısı ve pay, altta toplam satırı vardır. Tablo eski lejantın yerini aldı.
- **Çubuk genişliği.** Payı küçük bant (ör. %0,77) birebir oranla çizilince görünmüyor, geri kalan tek renk dev bir şerit oluyordu. Kolonu olan her bant en az %10 genişlikte çizilir (`CUBUK_EN_AZ`) ve içinde gerçek payı yazar; kalan genişlik öteki bantlara paylarıyla orantılı dağıtılır; kolonu olmayan bant çizilmez. Çubuk tabloyla aynı genişlikte ve ortalıdır. Bir bant genişletildiyse altında bunu söyleyen not yazar (genişlik oranı değil, içindeki sayı gerçek paydır).
- **Banda tıklayınca o banttaki kolonlar.** Çubuktaki dilim ya da tablodaki satır tıklanınca (klavyeyle Enter) tablonun altında küçük, kendi içinde kayan bir liste açılır: kolon (açıklamasıyla), eksik oranı, eksik satır; boş yerine yazılmış değer sayılan kolon varsa "boş hücre" ve "boş yerine yazılmış" (değeriyle) dökümü. Orana göre azalan sıralıdır; aynı banda yeniden tıklanınca ya da «Kapat» ile kapanır. "Eksik yok" bandında liste yerine açıklama yazar; kolonu olmayan bant tıklanmaz. Veri kartta `eksik_kolonlar` (`akis_faz02._eksik_kolon_listesi`): kayıtlı profilin kolon özetinden okunur, profilin yeniden çıkarılması gerekmez.
- **Karolar ve kontrol satırları.** Karoların altında pay yazar: kolon karolarında incelenen kolonlara oran, satır karosunda Train satırlarının tablodaki payı. Kontroller tablosunda "Bulunan" sütununda bulunan kolonların incelenen kolonlardaki payı yazar (birimi kolon olan kontrollerde).
- **Özetteki fark sayısı** karttaki satırlardan sayılır (toplu seçim düğmesinin yanındaki sayıyla aynı); önceden arka uç sayımından geliyordu ve kartta görünmeyen bulgular yüzünden 1 fazla çıkabiliyordu.
- **Profil metni.** "Kuralın önerisi seçili gelir" ifadeleri "dil modelinin kararı seçili gelir (karar alınamadıysa kodun önerisi)" oldu.

## 02.1.2'ye geri dönüş: kayıtlı profil yeniden hesaplanmaz

- **Sorun.** 02.1.2 bloğundaki Geri Dön'e basınca "bir şey olmuyor" gibi görünüyordu: adıma her dönüşte profil baştan hesaplanıyor (1.000 kolonlu tabloda dakikalar), ardından dil modeline yeniden soruluyordu; ekranda yalnız "Kontrol Ediliyor" kalıyordu. Kart o sırada dil modeli kararlarını tamamlıyorsa iki istek aynı çalışmayı birlikte değiştiriyor, sonradan biten öncekinin sonucunu eziyordu.
- **Kayıtlı profil** (`akis_faz02.profil_kayitli_gecerli`, `veri_profili_plan`): adıma geri dönüldüğünde profil varsa, güncel kuralla çıkarılmışsa ve dayandığı ayarlar değişmemişse (`_profil_imzasi`: sınırlar, bölme, hariç kolonlar, hedef / kimlik / dönem, veri seti) yeniden hesaplanmaz; kart kayıtlı profilden açılır. Kullanıcının önceki seçimleri kartta seçili gelir.
- **Yeniden hesaplanan durumlar.** 02.1.1 onaylanınca (`profil_ayar_uygula` `_profil_yenile` işareti koyar; ileri akışta her zaman buradan geçilir), profil eski kuralla çıkmışsa, imza değişmişse ya da profil yoksa.
- **Çakışmanın önlenmesi.**
  - Arka uç (`/profil_karar_devam`): kararlar alındıktan sonra güncel durum yeniden okunur; bu sırada başka bir istek kaydettiyse (`_son_islem` değişmiş) eski durum yazılmaz. Kart hâlâ açıksa ve aynı profilse (`profil_no`) yalnız alınan kararlar güncel duruma aktarılır (`profil_kararlarini_aktar`, dil modeline sormadan); değilse hiçbir şey yazılmaz.
  - Ön yüz (`PF_DEVAM.ucakta`, `bosken`): sohbet isteği (Geri Dön, onay, soru) sürerken yeni karar isteği başlatılmaz ve gelen yanıt karta uygulanmaz; istek bitince kart yerindeyse kaldığı yerden sürer. Eski kartın süren isteği bitmeden yeni kart kendi isteğini başlatmaz.
- **Profil çıkarılırken dil modeli süresi** 120 saniyeden 60 saniyeye indi (`llm.PROFIL_GORUS_BUTCE`): kart daha erken açılır, kalan kararları kart kendiliğinden tamamlar.
- **Test.** `geri_test.py` (12), `devam_uc_test.py` (7), `geri_ui.js` (10).

## 02.1: hedef oranının değer bantlarındaki gidişi

- **Neden.** "Neredeyse hep aynı değer" kuralı yalnız iki grubu karşılaştırıyordu (farklı değerdeki satırlar / ötekiler). Bu, değer büyüdükçe hedef oranının artıp azaldığını göstermez: eksi değerlerde oran düşük, artı değerlerde yüksekse iki grubun ortalaması fark göstermez ama kolon bilgi taşır.
- **Hesap** (`profil_ek.hedef_profili`; Train satırları, iki sınıflı hedef, sayı kolonu). Bantlar değer sırasıyla:
  - bir değer satırların en az yarısındaysa: o değerin altındakiler, o değer, üstündekiler (20 ve üstü satır varsa ortancadan ikiye bölünür, `HEDEF_BANT_BOL`);
  - yoksa eşit satırlı dört bant (çeyrekler).
  - Her bantta satır sayısı ve hedefi 1 olanların oranı.
- **Eğilim.** Cochran-Armitage eğilim testi (bantlar 0, 1, 2 ... puanıyla, iki yönlü; en az üç bant). **Yön:** eğilimin işareti; komşu iki bant arasında ters yönde ve örnekleme payını (bir standart hata) aşan bir dönüş varsa "düzenli değil". Az satırlı bantta oran oynar; küçük oynamalar yönü bozmaz.
- **Nerede kullanılır.**
  - **Kodun kuralı** ("Neredeyse hep aynı değer", `_veri_onerileri`): iki grubun farkı şans eseri sayılacak kadar küçük olsa da yön düzenliyse (artıyor ya da azalıyor), eğilim Tesadüf Olasılığı sınırının altındaysa ve bantlarla ayırma gücü (`_bant_iv`) en az 0,02 ise öneri Tut olur; gerekçede yazar. Öteki durumlarda kural değişmedi.
  - **Dil modeli:** karar ve düzeltme isteyen her sayı kolonunda profil metni kanıt olarak gider ("hedef oranı" alanı); istem, gidişin kolonun anlamıyla tutarlı olup olmadığına bakmasını ister.
  - **Kart:** satırın Bulgu hücresinde bulgunun altında yazar (`satir.hedef_profil`, `hedef_profili_metni`).
- **Saklama.** `profil_ek["hedef_profil"][kolon] = {bantlar: [{ad, n, oran}], yon, p}`.
- **Sınır.** Az satırlı bantlarda oranlar oynaktır; bu yüzden karar eğilim testinin ihtimaline bağlanır, tek tek bant oranlarına değil.
- **Test.** `hprofil_test.py` (15), `hprofil_ui.js` (4).

## 02.1.2: Birbirinin Aynısı Kolonlar'da kalacak kolonun seçimi

- **Ölçüt.** Dil modeli, grupta kalacak kolonu **anlamını en iyi anladığı** kolona göre seçer. Gerekçe: kalan kolon sonraki adımlarda yeni değişken üretmek için kullanılır (02.3 AI Değişken Keşfi) ve o önerileri de dil modeli yapar; anlamadığı kolondan iyi değişken öneremez.
- **İstemdeki sıra** (`llm.SISTEM_PROFIL_GORUS`, tür `ayni`): açıklaması dolu ve net olan (neyi ölçtüğü, birimi, dönemi, kapsamı); adı açıklamasıyla tutarlı, kısaltmaları çözülebilen; ham / temel ölçü olan (kopya, yedek, geçici ya da türetilmiş değil). Açıklaması boş, belirsiz ya da yalnız adı tekrar eden kolon, açıklaması net bir eşi varken seçilmez. Açıklamalar eşit netlikteyse kodun önerisi seçilir. Neredeyse aynı gruplarda kodun gerekçesindeki hedefi ayırma farkı belirginse ona uyulur, küçükse anlamı net olan seçilir.
- **Dil modeline giden bilgi** (`_profil_llm_gorusleri`): her üyenin açıklaması tam gider (üye başına 500 karaktere kadar; önceden 80 karakterde kesiliyor, grubun toplamı 160'ı geçmiyordu), varsa kolon kartındaki ölçüsü ve öteki kontrollerdeki bulgularıyla birlikte; üyeler ` || ` ile ayrılır.
- **Kodun önerisi değişmedi** (başka kontrole takılmayan, en az düzeltme isteyen, adı kısa olan; neredeyse aynıda hedefi daha iyi ayıran): "Kodun önerisi" kutusunda durur. Adı kısa ama açıklamasız kolonu kod seçerken dil modeli açıklamalı eşini seçebilir; satır "Dil modelinden farklı" diye işaretlenir.
- **Sürüm.** `PROFIL_KAPSAM_SURUMU = 11`; önceki kararlar bu ölçütle alınmadığı için gruplar yeniden sorulur (öteki bulguların kararları saklıdır, yeniden sorulmaz).
- **Test.** `ayni_test.py` (12).

## 02.1.2: "biri çıkar, öteki kalır" olan bütün kontrollerde aynı ölçüt

- **Kapsam.** Ölçüt (dil modeli anlamını en iyi anladığı, sonraki adımlarda en iyi değişken önerebileceği kolonu tutar) artık 02.1'de biri çıkıp öteki kalan bütün kontrollerde aynıdır:
  - **Birbirinin Aynısı Kolonlar, birebir aynı** (tür `ayni`).
  - **Birbirinin Aynısı Kolonlar, neredeyse aynı** (tür `ayni`): ölçüt birebir aynıdakiyle aynıdır. Kodun gerekçesi (hedefi daha iyi ayıran, adı kısa olan) yalnız açıklamalar eşit derecede netse belirleyicidir; önceden hedefi ayırma farkı belirginse ona uyması isteniyordu.
  - **Birbirini Tutmayan Kolonlar** (kısa süre uzun süreden büyük, adet ile tutar tutmuyor; `CELISKI_KONTROLLERI`, tür `celiski`): hangisinin yanlış olduğu veriden anlaşılamaz. Dil modeline bu kolonun ve çeliştiği kolon(lar)ın açıklaması birlikte gider (kesilmeden, ölçüleriyle). Bu kolon eşinden daha az anlaşılırsa Çıkar, daha anlaşılır ya da eşitse Tut. Birden fazla kolonla çelişen kolon büyük ihtimalle yanlış olandır: Çıkar (kodun önerisi). Önceden dil modeli çiftin öteki kolonunun açıklamasını görmüyordu.
- **İkisi birden çıkmaz** (`_celiski_cift_denetimi`): çelişen çiftte dil modeli iki kolona ayrı ayrı karar verir. Yalnız birbiriyle çelişen (başka eşi olmayan) bir çiftin ikisine de Çıkar derse açıklaması daha dolu olan Tut'a çevrilir ve gerekçesine yazılır. Birden fazla kolonla çelişen kolona dokunulmaz.
- **Kodun önerisi değişmedi** (tek eşli çiftte iki kolon da Tut; çok eşlide Çıkar); "Kodun önerisi" kutusunda durur.
- **Kapsam dışı (öneri).** 04 Değişken Değerlendirme'deki korelasyon elemesi (`secim.korelasyon_ele`) de bir "biri çıkar, öteki kalır" kararıdır; orada kalan kolonu ayırma gücü (IV) belirler ve dil modeli yoktur. Aynı ölçüt oraya, güçleri birbirine yakın çiftlerde eşitlik bozucu olarak eklenebilir; istenmediği için yapılmadı.
- **Sürüm.** `PROFIL_KAPSAM_SURUMU = 12`. Yalnız aynı kolon grupları ve çelişen çiftler yeniden sorulur; öteki kararlar saklıdır.
- **Test.** `celiski_test.py` (13), `ayni_test.py` (12).

## 02.1.2 kartının düzeni (baştan düzenlendi)

Sorun: kartta hangi tablonun hangi kontrole ait olduğu ve hangi önerinin koddan, hangisinin dil modelinden geldiği ayırt edilemiyordu. Kontroller tablosu beş uzun metin sütunluydu; açılan ayrıntıda başlık yoktu; dil modelinin kararı ile kodun önerisi aynı hücrede üst üsteydi. Hesap, karar mantığı ve onay gövdesi (`dogrulama: {adim, cikar, ayni, cozum, duzeltme}`) değişmedi; yalnız ön yüz (`webapp/app.js` içinde `profilKartiEkle`, `pfAyniTablosu`; `webapp/style.css` sonundaki "02.1.2 KART DÜZENİ" bölümü).

- **İki kaynak, iki ayrı sütun.** Karar tablosunun sütunları: Kolon, Bulgu (kodun ölçümü), **Kodun Önerisi** (yalnız sayılara bakar), **Dil Modelinin Kararı** (anlam, kural ve kodun bulgusu), Seçiminiz. Her kaynağın hücresinde kendi seçimi ve kendi gerekçesi yazar. Seçili olan hücre çerçevelidir ve "✓ Seçili" der; öteki hücredeki "Bunu seç" seçimi ona çevirir. Dil modeli hücresinde kodla aynı mı farklı mı yazar ("Kodla aynı" / "Koddan farklı"). "Seçiminiz" hücresinin altında seçimin kaynağı yazar: dil modelinin kararı, kodun önerisi, sizin seçiminiz ya da (Tut / Çıkar'da) kolonun başka kuraldaki kararı. Seçim satırın önerisinden farklıysa yalnız "Seçiminiz" hücresi sarı olur.
- **Aynı iki rozet her yerde.** "Kod" ve "Dil modeli" rozetleri (`pfKayRozet`) Karar Özeti'nde, kontrol satırının "Kararı Kim Verdi" sütununda, grup tablosunun "Kim Öneriyor" sütununda ve grup kutularında aynıdır. Renkleri durum renkleriyle (kırmızı, sarı, mavi, gri, yeşil) çakışmasın diye ayrı seçildi (`--pf-kod`, `--pf-dm`); kaynak her yerde yazıyla da yazar.
- **Dil modeli kararı yoksa** (dil modeline ulaşılamadı ya da kapalı) "Dil Modelinin Kararı" sütunu çizilmez; kodun önerisi seçilidir ve hücrede dayanağı yazar (kolonun sayıları, satır sayımı ya da sabit kural). Kartta dil modeli kararı varken tek bir bulguda karar alınamadıysa o hücrede "Karar alınamadı; kodun önerisi geçerli." yazar.
- **Kontroller tablosu kısa satırlardır:** Kontrol (ad ve tek satır açıklama), Bulunan (sayı ve pay), Ne Olacak, Kararı Kim Verdi (dil modeli kaç bulguda karar verdi, kaçında koddan farklı; karar alınamayan bulgu sayısı). Uzun metinler (ölçüt, kapsam, örnek, yakalanırsa, eşik, neden bu değer) satırdan çıktı; kuralın kutusundaki "Bu kural neye bakar?" düğmesiyle açılır. Seçeneklerin açıklaması "Seçenekler ne yapar?" düğmesindedir.
- **Kesimler.** Kontroller duruma göre başlıklı kesimlere ayrılır, sayılarıyla: Seçiminizi Bekleyen Kontroller, Kendiliğinden Üretime Girmeyenler, Bilgi İçin Gösterilenler, Bulgu Çıkmayan Kontroller, Uygulanmayan Kontroller. Kesim içinde sıra 02.1.1'deki sıradır. Satır renkleri aynıdır (kırmızı üretime girmez, sarı size sorulur, mavi bilgi, yeşil bulgu yok, gri uygulanmadı).
- **Açılan ayrıntıda her kural kendi kutusundadır.** Kutunun başında "Kural i/n", kuralın adı (kontrolün adıyla başlar), bulgu sayısı ve ne olacağı yazar; tablo o kutunun içindedir ve kendi içinde kayar, başlık yerinde kalır. Bulgusu olmayan kural tek satırdır ("Bulgu yok" ya da "Uygulanmadı: sebep"). Bulgusu olmayan ve uygulanmayan kontroller de açılır (kurallar ve açıklamaları). Satırın boş yerine, "Bulunan" çipine ya da "Aç" düğmesine tıklamak açar ve kapatır; karar beklerken seçim isteyen kontroller açık gelir.
- **Karar Özeti** (eski "Öneriler" kutusu): iki kaynağın tanımı, beş sayı (seçim isteyen bulgu, dil modeli karar verdi, kodla aynı karar, koddan farklı karar, karar alınamadı), ilerleme şeridi, bütün kurallarda tek tıkla seçim ve seçimlerin öneriden farkı. Kural kural döküm kapalı gelir. Sayılar sunucunun sayımındandır (`alan.gorus`); eski kartta yoksa karttaki satırlardan sayılır.
- **Yalnız ayrışan bulgular: tek süzgeç, en üstte.** Karar Özeti kutusundaki "Yalnız kod ile dil modelinin ayrıştığı N bulguyu göster" kutusu kartın TAMAMINA uygulanır: yalnız ayrışan satırlar ve gruplar kalır; ayrışma olmayan kural kutuları, kontroller ve kesim başlıkları gizlenir, ayrışma olan kontroller açılır. Gizlenen bulguların seçimi değişmez ve onayda yine gönderilir. Kart yeniden çizilince (kararlar tamamlanırken, aşama değişince) süzgeç açık kalır (`PF_SUZGEC`); ayrışma olmayan kartta süzgeç gösterilmez. Önceden yalnız çok satırlı ve ayrışma olan kuralın içinde, kural kural ayrı vardı; o kalktı. **Süzgeç açıkken toplu seçim düğmeleri yalnız görünen bulgulara uygulanır** (`gorunurSatir`, `gorunurGrup`): üstteki ve kuraldaki "Dil Modelinin Kararlarını Seç" / "Kodun Önerilerini Seç", "Hepsini Tut / Çıkar", "Hepsine Uygula" ve "Hepsini Önerilere Döndür"; gizli duran bulguların seçimine (elle yapılmış olsa da) dokunulmaz. Düğmelerin yanındaki yazı da değişir ("Yalnız görünen N bulguda tek tıkla", "Bu kuralın görünen kolonları için", "Görünenleri Önerilere Döndür"). Test: `suzgec_ui.js` (23).
- **Süzgecin görünümü (belirgin şerit).** Süzgeç artık küçük bir onay kutusu değil; Karar Özeti kutusunda, sayı kutucuklarının hemen altında turuncu kenarlı kendi şeridinde iki seçenekli düğme çiftidir: «Bütün bulgular N» ve «Yalnız kod ile dil modelinin ayrıştığı bulgular N» (seçili olan dolu görünür; `pf-suzgec-btn`, `aria-pressed`). Altındaki satır kapalıyken kaç bulguda ayrışma olduğunu, açıkken ötekilerin gizli olduğunu söyler. «Koddan farklı karar» kutucuğu da aynı süzgeci açıp kapatan kısayoldur («Yalnız bunları göster» / «Bütün bulguları göster»; fare, Enter ya da boşluk). Davranış aynıdır; ayrışma yoksa şerit de kısayol da gösterilmez.
- **Aşama şeridi, son onaydan sonra.** Son aşamada «Kararları Onayla» düğmesine basılınca kart yerinde kilitlenir; şerit de yeniden çizilir ve son aşama «Onaylandı» olur (`seritCiz(bitti)`). Önceden yalnız kart kilitleniyor, şerit çizildiği gibi kalıyor, son aşama «Şu an buradasınız» diye görünüyordu. Geçmişten kilitli çizilen son aşama kartında da aynı. Onay isteği başarısız olursa şerit eski haline döner.
- **Aşama şeridinin yeri.** Şerit ve «Aşama i / 5» bilgisi kartın başında değil; tablonun genelinden (karolar, türler, «Eksik Değer Oranına Göre Kolonlar») sonra, hemen «Kontroller» bölümünün üstündedir (`asamaUst`). Sonraki aşamalarda tablonun geneli gizli olduğundan şerit yine kartın başına gelir. Aşama değişince sayfa şeride kaydırılır.
- **Aşama isteğinde eski kart denetimi.** Kart `/profil_asama` isteğinde gösterdiği aşamayı da gönderir (`gecis.asama`). Sunucudaki açık aşama başkaysa (yanıt yolda kaybolup düğmeye yeniden basılmış, sayfa başka sekmede ilerlemiş) `profil_asama_gecisi` HİÇBİR ŞEY kaydetmez, aşamayı değiştirmez; açık aşamanın güncel kartını uyarıyla döndürür (`asama_uyari` → yanıtta `uyari`, kartta kırmızı satır; kayıtlı karta yazılmaz). Denetim yokken aynı istek ikinci kez gelince eski kartın seçimleri açık aşamaya yazılıyor, o aşamanın bütün kolonları «Tut» oluyor (dil modelinin «Çıkar» kararı dahil) ve kullanıcının görmediği aşama onaylanmış sayılıyordu. `asama` hiç gönderilmezse (eski ön yüz) denetim yapılmaz. Ayrıca: `yon` yalnız «ileri» / «geri» olabilir, `cikar` gönderildiyse liste olmalıdır, `gecis` sözlük olmalıdır; değilse istek reddedilir ve hiçbir şey değişmez. Aşama açılırken çalışma başka bir istekle değiştiyse (`_son_islem` damgası) eski durum üstüne yazılmaz.
- **Genel kontrolde bulunup düzeltilenler (aşamalı düzen).** (1) İlk üç aşamada çıkan kolona son onayda düzeltme öğreniliyordu: kolon dördüncü aşamada görünmediği halde önerilen düzeltme sessizce uygulanıyor, bayrak kolonu (ör. `KOLON_KOD`) son tabloya giriyordu; `_duzeltme_ogren` artık `asama_cikanlari(durum, 3)` kolonlarını atlar. (2) «Önceki Aşama» seçimleri değiştirdiyse o aşama ve sonrakiler onaylı sayılmaz (`profil_asama_kaydet`, `onay=False`); önceden onaylanmamış seçim defterde ve şeritte onaylı görünüyordu. (3) Birbiriyle çelişen kolon çiftlerinde (`CELISKI_KONTROLLERI`) eşi birinci aşamada çıkan bulgu ikinci aşamaya girerken düşer (`_ciftleri_buda`, kaynak `ek["cift_ham"]`). (4) `_gorusu_karara_yaz(p, ek, asama)` yalnız açık aşamanın kurallarını öneriye yazar ve kararı artık geçerli olmayan bulgunun eski «dil modeli» önerisini kaldırır; önceden yeniden çıkarılan profilde, dil modeline ulaşılamazsa eski profilin kararı eski gerekçesiyle «dil modeli» diye görünüyordu. (5) Defterde kolonu çıkaran kural, kendi önerisi «Çıkar» olan kuraldır (önceden kolonun ilk kuralı yazılıyordu). (6) Dil modeli yanıtı okunurken numaralı satır önce TEK BAŞINA okunur; alt satırlar yalnız gerekçe eksikse eklenir. Madde imli / kalın numaralı satır («- 2|…», «**2**|…») kayıt sayılır; yinelenen ya da parça dışı numaralı kayıt atılır. Önceden böyle bir satır önceki kararın SEÇİMİNİ değiştirebiliyordu.
- **Aşama şeridi: «Kontrol N», kolon sayıları ve çubuk.** Şeritteki her kutu «Kontrol 1 … 5» etiketi taşır; altında kolon sayısı durur: onaylanan kontrolde «giren → kalan kolon» ve çıkan sayısı (kırmızı rozet, yoksa «çıkan yok»), açık kontrolde «N kolon giriyor», sıradakinde sayı yoktur («önceki kontrollere bağlı»). İnce çubuk tablonun incelenen bütün kolonlarına göre kalanı (dolu) ve o kontrolde çıkanı (kırmızı) gösterir. Sayılar sunucudan gelir (`_asama_seridi`: `adlar[].giren`, `adlar[].kalan`, `asama.kolon_toplam`). Şeridin altındaki uzun «Aşama i / 5 … giren kolon … önceki aşamalarda çıkan …» paragrafı kaldırıldı; açık kontrolün ne baktığı tek kısa satırdır (kutunun ipucunda da yazar).
- **Karar Özeti kutucukları karttaki bulguları sayar.** «Seçim isteyen bulgu», «Dil modeli karar verdi» ve «Kodla aynı karar» karttaki satır ve gruplardan sayılır (süzgeçteki «Bütün bulgular N» ile aynı). Önceden sunucunun sayımı (`alan.gorus.oge`) yazıyordu; o sayı dil modeline SORULAN her şeyi sayar, «0, boş yerine mi yazılmış» diye sorulup bulgu çıkmayan kolonlar dahil. Bu yüzden kutucukta 765, süzgeçte 71 yazıyordu. Sunucu sayımı yalnız sıradaki kararların sayısı için kullanılır.
- **Ekranda «aşama» yerine «kontrol».** Düğmeler «Kontrolü Onayla ve Sonrakine Geç» ve «Önceki Kontrol»; bekleme yazıları, düğmelerin altındaki hata ve uyarı mesajları, adımın giriş metni («Kararlar 5 kontrolde verilir…»), son kontrolden önce adımı onaylama uyarısı ve karttaki bilgi metni de «kontrol» der. Kod içindeki adlar (`asama`, `PROFIL_ASAMALARI`, `/profil_asama`) ve defterdeki alan adları (`profil_asamalari`, `asama`, `asama_adi`) DEĞİŞMEDİ. Not: kartın içindeki bölüm de «Kontroller: N kontrol, M kural» adını taşır; şeritteki «Kontrol 4» ile bu bölümdeki alt kontroller aynı sözcüğü paylaşır.
- **Şeritten önceki kontrole dönme.** Kart karar beklerken şeritteki ÖNCEKİ bir kontrole basınca (fare, Enter ya da boşluk) o kontrol açılır (`/profil_asama`, `gecis.yon = "git"`, `gecis.hedef`; sunucu: `adlar[].git`). YALNIZ GERİYE gidilir: ileriye şeritten gidilmez, «Kontrolü Onayla ve Sonrakine Geç» ile onaylanarak geçilir. Geriye gidilince (şeritten ya da «Önceki Kontrol» ile) AÇILAN KONTROLÜN VE SONRAKİLERİN ONAYI DÜŞER (`_asama_onayini_dusur`): şeritte «Sırada» görünürler, sayıları yazmaz, defterde o kontrollerde çıkan kolonlar reddedilenden çıkar; hepsi yeniden onaylanır. Kayıtlı seçimler silinmez, kartlar o seçimlerle açılır. Giderken açık kontrolün seçimleri de kaydedilir (onaylanmış sayılmaz). Dil modeline yeniden soru gitmez. Tıklanabilen kutunun adı altı çizili, kenarı koyudur; onaylanmış (kilitli) kartta kutular tıklanmaz.
- **Kartın içindeki bölüm «Kurallar».** Şeritteki «Kontrol 1 … 5» ile karışmasın diye içteki bölümün adı «Kontroller» değil «Kurallar»dır; başlığında «N kural grubu, M kural» yazar. Tablodaki her satır bir KURAL GRUBUDUR (ilk sütun başlığı «Kural Grubu»; açılınca «Kural i/n» kutuları). Kesim başlıkları «Seçiminizi Bekleyen Kurallar», «Karar Verilen Kurallar», «Bulgu Çıkmayan Kurallar», «Uygulanmayan Kurallar»; yanlarında «N kural grubu». İpuçları «Satırı açınca…» der. Sunucunun kartta ve adım metninde görünen cümleleri de «kural» der («… kuralında Çıkar önerilir», «N kural grubuyla (toplam M kural) incelendi»). Kod içindeki adlar (`kontroller`, `uye_kontroller`, `PROFIL_KONTROLLERI`, `.pf-kontroller`) DEĞİŞMEDİ. 02.1.1 adımının adı ve «Kontrol ayarları» ifadesi de değişmedi.
- **Onaylanmış kartta kontrol kontrol gezinme (Geri Dön'e basmadan).** Adım onaylandıktan sonra veri profili kartında (tam kart: `asama.no = 0`) şeritteki bir kontrole basınca yalnız o kontrolün kural grupları görünür; şeridin altında «‹ Önceki», «Bütün Kontroller», «Sonraki ›» düğmeleri ve gösterilen kontrolün adı durur. Seçili kontrole yeniden basmak ya da «Bütün Kontroller» hepsini geri getirir. Salt okunurdur: hiçbir karar değişmez, sunucuya istek gitmez, adım geri alınmaz (`gorunumSec`; satırların hangi kontrole ait olduğu sunucudan gelir: `kontroller[].asama_no`, `_asama_no_yaz`). Boş kalan kesim başlıkları gizlenir, başlıktaki «N kural grubu» görünene göre yazar. Ayrıca: adım onaylanınca yerinde kilitlenen son kontrol kartı, biten adımın tam kartı gelince kaldırılır (ikisi üst üste durmasın).
- **Birbirinin aynısı kolon grupları:** grubun başında "Kodun önerisi" ve "Dil modelinin kararı" kutuları yan yanadır (hangi kolon kalsın, gerekçesiyle); üye satırında "Kim Öneriyor" sütununda rozetler durur.
- **Hizalama:** tablo içindeki her şey ortalıdır (projenin genel kuralı; `#kabuk table ...`).
- **Aç / Kapat sütunu.** Sütun genişliği yazı boyuna bağlıdır (`calc(var(--fs-govde) * 4.2 + 52px)`). Sabit 92 px iken düğme yazısı sayfa ölçeğiyle büyüdüğü için «Kapat» düğmesi hücresinden ve satırın renkli zemininden yaklaşık 2 px dışarı taşıyordu; düzeltildi.
- **Sınır:** ekran, gerçek dil modeliyle canlı ortamda denenmedi; test verisiyle (dil modeli yanıtı taklit) ve ekran görüntüleriyle denetlendi.

## 02.1.2: dil modeli her kararda gerekçesini yazar (Anlam / Veri / Sonuç)

Sorun: kartta birçok satırda "Dil modeli bu karar için gerekçe yazmadı." yazıyordu; dil modelinin nasıl karar verdiği görünmüyordu. "Birbirinin Aynısı Kolonlar" satırında da "38 öneri (dil modeli kararı yok)" yazıyordu; oysa o gruplarda ortada seçim yoktu.

- **Neden yazmıyordu.** Çıktı biçimi `no|seçim|gerekçe` idi; dil modeli seçimi yazıp satırı çoğu kez orada bitiriyordu ve seçim gerekçesiz de kabul ediliyordu. Biçim `no|gerekçe|seçim` oldu (`llm.SISTEM_PROFIL_GORUS`): gerekçe önce, seçim en sonda. Eski sıra ve JSON da okunur (`_gorus_satir_ayir`: seçim, seçeneklerden biri olan uç alandır).
- **Gerekçe üç parçadır, en çok 45 sözcük:** `Anlam:` kolonun adından ve açıklamasından ne olduğu; `Veri:` kararını etkileyen ölçüm (bulgudan, kodun gerekçesinden ya da hedef oranından kendisine verilen sayı); `Sonuç:` neden bu seçim, kodun önerisine katılıyor mu. Kartta üç parça alt alta, etiketi kalın yazılır (`pfGerekceYaz`).
- **Dil modeline giden bilgi (her karar satırı):** kolon adı, sözlük açıklaması, ölçüsü, bulgu, seçenekler, kodun önerisi, kodun gerekçesi (sayılarıyla) ve hedef oranının değer bantlarındaki gidişi (her değerde / bantta hedef oranı ve satır sayısı). Yeni: her isteğin başında **tablonun genel hedef oranı** yazar (`_tablo_baglami`), böylece "genelde %X iken bu değerde %Y" karşılaştırmasını yapabilir. İstemde bunun nasıl tartılacağı yazar: o değerde satır çoksa kolon hedefi ayırıyor; satır azsa fark tesadüf olabilir (kodun tesadüf olasılığına bakar), ama kolonun anlamı farkı açıklıyorsa (nadir, anlamlı bir olay) kolon değerlidir; hedefi neredeyse kusursuz bilen değer sonradan dolmuş olabilir.
- **Gerekçesiz karar eksik sayılır.** Karar geçerli kalır, gerekçesi için yeniden sorulur (`GEREKCE_TEKRAR = 2` kez); kart bunu kendiliğinden tamamlar (ilerleme şeridi `gs.gorussuz + gs.tekrar` için çalışır). İki kez yeniden sorulup yine yazılmazsa kartta "gerekçe yazmadı" notu ve özet kutusunda sayısı kalır. Sayım alanları: `gerekcesiz`, `tekrar`.
- **Seçili gelen her zaman dil modelinin kararıdır**; kodun önerisi yanındaki sütunda durur ve "Bunu seç" ile seçilir. Dil modelinin kararı yalnız karar alınamayan bulguda (dil modeline ulaşılamadı) ve seçim olmayan grupta yoktur.
- **Seçim gerekmeyen grup.** Birbirinin aynısı kolon grubunda kolonlardan en çok biri kalabiliyorsa (ötekiler başka bir kontrolde çıkarılıyor) ortada seçim yoktur: dil modeline sorulmaz, kartta "Seçim gerekmez" yazar ve kontrol satırında "N grupta seçim gerekmez (tek aday)" diye ayrı sayılır (kart alanı `gruplar[].aday`). Önceden "N öneri (dil modeli kararı yok)" diye görünüyordu.
- **Grubun adayları güncel kararlardan (`_grup_elenen_guncelle`).** Gruplar profil çıkarılırken kodun önerileriyle kuruluyordu; dil modeli sonradan o kontrolde başka karar verirse (kod Çıkar, dil modeli Tut) kolon aday olduğu halde grup sorulmuyordu. Artık adaylar her karar turunda yeniden kurulur; adayı ikiye çıkan grup aynı istekte sorulur, dil modelinin seçtiği kolon sonradan çıkarılırsa kararı geçersiz olur.
- **Süre.** Gerekçe uzadığı için parça 25 yerine 15 bulgu (`PROFIL_GORUS_PARCA`); çok bulgulu tabloda kararların tamamlanması daha uzun sürer (ölçülmedi; canlıda gerçek dil modeliyle denenmedi).
- **Profil sürümü 13:** eski profil kendiliğinden yeniden çıkar ve bütün kararlar yeni biçimle yeniden sorulur (imza işareti `karar5`).
- **Sözlük açıklamasına dokunulmaz.** Açıklaması garip yazılmış bir kolon (ör. "… toplam karşı taraf işlem adedi") olduğu gibi gider; dil modelinin onu nasıl anladığı artık gerekçenin `Anlam:` parçasında görünür.
- **Kararlar karttaki sırayla sorulur (`_kural_gosterim_sirasi`).** Önceden "anlam olmadan karar verilemeyenler" (sızıntı, özel kod, sıfır, aynı kolonlar) öne alınıyordu; kartın en üstündeki kontrol yüzlerce karar alındıktan sonra bile boş görünüyordu. Artık kontroller karttaki sırayla sorulur, kart yukarıdan aşağı dolar.
- **Sırası gelmemiş bulgu "karar alınamadı" demez.** Kararlar alınırken dil modeli hücresinde "Sırada: dil modeli bu bulgunun kararını henüz vermedi. O zamana kadar kodun önerisi seçili." yazar; kontrol satırında "Dil modeli kararı sırada", özet karosunda "Sırada, dil modeli kararı bekleniyor". Karar alma durdurulduysa ya da hata verdiyse "Dil modelinden karar henüz alınmadı; ... «Kalanları Dil Modeline Sor» ile istenir." yazar (`dmSirada`, `dmYokMetni`).
- **Test.** `gerekce_test.py` (27, arka uç; dil modeli yanıtı taklit), `gerekce_ui.js` (19).

## 02.1.2 beş aşamadır (aşamalı düzen)

Önceden 16 kontrolün hepsi tek kartta, aynı anda karar istiyordu: çıkarılacak bir kolon sonraki kontrollerde de soruluyor, dil modeline boşa soru gidiyor, kontroller arası çelişkiler ("seçim gerekmez", "kolon başka kuralda da yakalandı") ayrıca yamalanıyordu. Artık kararlar beş aşamada verilir; bir aşamada çıkan kolon sonraki aşamalara girmez.

- **Aşamalar (`akis_faz02.PROFIL_ASAMALARI`).**
  1. **Kolon Kullanılabilir mi:** boş hücreler, değişmeyen kolonlar (hep aynı / neredeyse hep aynı), çok fazla farklı değer (numara gibi / çok çeşitli yazı), tarih kolonu.
  2. **Kolon Güvenilir mi:** tahmin anında bilinmeyen bilgi (üç kural), dönemden döneme bozulan kolonlar (üç kural), birbirini tutmayan kolonlar (iki kural), Train dışında bozulan kolonlar.
  3. **Aynı Bilgiyi Taşıyan Kolonlar:** birebir ve neredeyse aynı kolon grupları.
  4. **Düzeltmeler:** boş yerine başka şey yazılmış (dört kural), yazım farkları, eksi olamayacak değerler, aşırı değerler.
  5. **Satırlar:** tekrar eden satır, setlerde ortak kayıt.
- **Veri bir kez okunur.** Kontrollerin hepsi profil çıkarılırken bir kez hesaplanır; aşama, kararların verilme sırasıdır. Kontroller kolon bazında olduğu için sonuç, her aşamada kalan kolonlarla yeniden hesaplamakla aynıdır. Kolonlar arası tek kontrol olan birbirinin aynısı kolon grupları üçüncü aşamaya girerken kalan kolonlarla yeniden kurulur (`_gruplari_buda`; kaynak `ek["ayni_gruplar_ham"]`): çıkan üye gruptan düşer, tek üyesi kalan grup grup olmaktan çıkar. Bu yüzden üçüncü aşamada "seçim gerekmez" grubu kalmaz.
- **Bir aşamadan sonra çıkan kolonlar (`asama_cikanlari`).** Aşama 1: neredeyse hep aynı değerde Çıkar denenler, hep aynı değerliler, çözümü olmayan ya da çözümü Çıkar seçilen "üretime girmez" kolonları (çözümü seçilen kolon kalır: ondan türetilen değişken sonraki aşamalardan geçer). Aşama 2: Çıkar denenler. Aşama 3: grupta kalmayan kopyalar. Aşama 4 ve 5 kolon çıkarmaz.
- **Dil modeli aşama aşama sorulur** (`_profil_llm_gorusleri(asama=)`): yalnız açık aşamanın kurallarındaki, önceki aşamalarda çıkmamış kolonların bulguları. Öteki aşamaların alınmış kararları saklanır; geri dönünce yeniden sorulmaz. Sayım (`llm_gorus_sayim`) açık aşamanındır.
- **Tut ya da Çıkar aşama bazında saklanır** (`p["asama_karar"] = {"1": {kolon: tut|cikar}, "2": {...}}`): kolon iki aşamada da yakalandıysa her aşamada o aşamanın önerisi seçili gelir (birinci aşamadaki Tut ikinci aşamaya taşınmaz). Kolon bazındaki karar (`p["profil_karar"]`) bundan kurulur: herhangi bir aşamada Çıkar dendiyse Çıkar.
- **Durum:** `p["asama"]` (açık aşama), `p["asama_onay"]` (onaylananlar). Geri dönüp bir aşamayı yeniden onaylayınca sonraki aşamaların onayı düşer (kalan kolonlar değişmiş olabilir); seçimleri ön seçim olarak durur.
- **Geçiş (`POST /profil_asama`, `profil_asama_gecisi`):** "Aşamayı Onayla ve Sonrakine Geç" açık aşamanın seçimlerini kaydeder, sonraki aşamayı açar (o aşamanın dil modeli kararları alınır; kalanını kart `/profil_karar_devam` ile tamamlar) ve yeni kart yerinde değişir; sohbete mesaj yazılmaz. "Önceki Aşama" seçimleri kaydeder (onaylanmış saymaz) ve geri döner. Profil yeniden hesaplanmaz.
- **Adım yalnız son aşamada tamamlanır.** Son aşamada "Kararları Onayla ve Devam Et" görünür; önceki aşamalarda yazarak onay verilirse adım tamamlanmaz, hangi aşamada olunduğu söylenir (`AdimHatasi`). Tamamlanmış adıma geri dönülünce kart ilk aşamadan açılır, seçimler durur; yarıda kalan çalışmada açık aşama korunur.
- **Kart:** üstte beş aşamalı şerit (açık aşama çerçeveli, onaylananlar işaretli), "Aşama i / 5" satırı (aşamaya giren kolon, önceki aşamalarda çıkan kolon). Tablonun geneli (karolar, türler, eksik oranı, hedef dağılımı) yalnız ilk aşamada ve onaylanmış kartta durur. Onaylanmış kart bütün aşamaları gösterir; her kontrol kendi aşamasına giren kolonlarla.
- **Profil sürümü 14:** eski profil kendiliğinden yeniden çıkar.
- **Sınır.** "Yazım farkı yüzünden çok çeşitli görünen" kolonun durumu dördüncü aşamadaki yazım seçimine bağlıdır (eski davranış aynen); birinci aşamada ayrıca sorulmaz. Canlıda gerçek dil modeliyle denenmedi.
- **Test.** `asama_test.py` (27, arka uç), `asama_ui.js` (16), güncellenen `gerekce_test.py` (20), `gerekce_ui.js` (18).

## Değişken defteri sürüm 2: onaylanan / reddedilen / rol

Dosya aynı: `AMP_KAYITLAR/calismalar/<çalışma>/ciktilar/degisken_defteri.json` (`fe_agent/degisken_defteri.py`, `DEFTER_SURUMU = 2`). Veri seti profili (01.2.3.1) oluştuğu andan itibaren her adım sonunda ve 02.1.2'nin HER AŞAMASI onaylandıkça yeniden yazılır (`/profil_asama` → `guncelle`); içerik değişmediyse yazılmaz.

- **Üst anahtarlar.**
  - `onaylanan`: o an veri setinde duran değişkenler (ham ve üretilen).
  - `reddedilen`: çıkarılan ham kolonlar ve üretilip reddedilenler; her kayıtta `adim` ve `neden`. 01.2.3.1 (tanımsız / bilgi taşımayan), 01.3 (süreç dışı bırakılan), 02.1.2 aşamaları, 02.2 ve 02.3 (üretilip reddedilen), 03 (kalite), 04 (aday sete seçilmeyen).
  - `rol`: hedef, kimlik, dönem ve segment kolonları. Değişken değildir; önceden `kalan` içinde `rol` alanıyla duruyordu.
  - `profil_asamalari`: 02.1.2'nin beş aşaması ve hangilerinin onaylandığı. `sayim`: listelerin sayıları.
- **Kayıt.** `ad`, `eski_ad` (ad değiştiyse), `kaynak` (ham / cozum / kural / kesif), `aciklama` (sözlük açıklaması; üretilende anlamı), `ozet`, üretilende `ifade` ve `kaynak_kolonlar`.
- **`ozet` (temel istatistikler):** `tip`, `satir`, `bos_adet` (yeni), `bos_oran`, `tekil`, `tekrar_oran`, `en_sik`, sayısal kolonda `min`, `medyan`, `ortalama`, `max`. Ham kolonda 01.2.3.1 veri seti profilinden, üretilen değişkende üretildiği an tablodan. Kişisel veri taşıyan kolonun değerleri ve istatistikleri yazılmaz.
- **02.1.2 kararları (`kararlar`, `akis_faz02.asama_karar_kayitlari`).** Yalnız ONAYLANAN aşamalar yazılır. Kolonun her kararı bir kayıttır: `asama`, `asama_adi`, `kural`, `karar` (Tut, Çıkar, "Çözüm: …", "Düzeltme: …", "Kaldı …", "Üretime girmez"), `karari_veren` (dil modeli / kod / kullanıcı / kural), `gerekce`; karar dil modelindense kodun önerisi ayrıca `kod_onerisi` ve `kod_gerekcesi`. Çıkan kolonun `adim` alanı "02.1.2 Aşama N (ad)", `neden` alanı "kural: karar. gerekçe" olur. Tutulan kolonun kararları (Tut, düzeltme) `onaylanan` kaydında durur.
- **Aşamalar sürerken** onaylanmamış aşamaların kolonları `onaylanan`da kalır; adım tamamlanınca 02.1'in bütün sonucu yazılır.
- **Sınır.** Defterdeki istatistikler şimdilik yalnız dosyadadır; 02.3'te dil modeline giden kolon listesine eklenmedi (istenirse eklenir).
- **Test.** `defter_test.py` (14).

## 02.1.2: gerekçesi yazılmayan kararlar (okuma sağlamlaştırıldı, yazdığı şey gösterilir)

Sorun: kararların çoğunda gerekçe gelirken bir kısmında (1.477 kararın 15'i) dil modeli iki kez yeniden sorulduğu halde gerekçe yazmamış göründü. Dil modelinin o kararlar için ne yazdığı saklanmadığı için nedeni görülemiyordu. Canlıdaki ham yanıtlar elde olmadığından kesin neden bilinmiyor; biçimden sapınca gerekçeyi kaybettiren üç yol kapatıldı ve yazdığı şey artık kartta görünüyor.

- **Bir karar birden çok satıra yazılırsa da okunur (`llm._gorus_kaydi_coz`).** İstem "Anlam / Veri / Sonuç"u üç parça olarak anlattığı için dil modeli bunları alt alta yazabiliyor ya da seçimi yazıp gerekçeyi alt satırlara bırakabiliyor; eski okuyucu satır satır baktığı için ilkinde kararı, ikincisinde gerekçeyi kaybediyordu. Artık numaralı satır ve onu izleyen numarasız satırlar tek karar sayılır. Gerekçenin içindeki "1: %12 …" gibi satır yeni karar sayılmaz.
- **Seçim kod yerine adıyla yazılırsa da kabul edilir** (`_secim_norm`): "Çıkar", "Uçları kırp.", "KIRP" gibi yazımlar koda çevrilir (harf büyüklüğü, Türkçe harf, sondaki nokta fark sayılmaz). Önceden böyle yazılan karar hiç okunmuyordu.
- **İstem:** her karar tek satır; her satır kendi başına okunur ("aynı", "yukarıdaki gibi" yazılmaz; benzer kolonlarda gerekçe baştan yazılır); seçim seçeneğin koduyla yazılır. Gerekçesi için yeniden sorulan kararın satırında neyin eksik olduğunu söyleyen uyarı yazar.
- **Yazdığı şey saklanır ve gösterilir.** Gerekçe üç sözcükten azsa dil modelinin o karar için yazdığı metin `ham` alanında tutulur; kartta "Dil modeli bu karar için gerekçe yazmadı. Yanıtında yalnız şunu yazdı: «…»." diye görünür (`akis_faz02._dm_gerekce`). Böylece yalnız seçimi mi yazdığı, "kodla aynı" gibi kısa bir şey mi yazdığı görülür.
- **Test.** `gerekce_test.py` (28).

## 02.2 dağılım çubuğu: sayı her dilimde

- Önce sayı yalnız toplamın en az %5'i olan dilimde yazıyordu; küçük dilim (ör. «Üretime girmeyen») sayısız kalıyordu.
- Şimdi kolonu olan HER dilimde sayı yazar. Çubuğun genişliği, yüksekliği, renkleri ve lejant aynıdır.
- Yalnız sayısı sığmayacak kadar dar dilim, sayısının harf sayısı kadar genişler (`min-width: calc(<harf>ch + 12px)`); öteki dilimler o kadar daralır. Oranlar lejanttaki yüzdelerden okunur.
- Aynı çizici (`grafik`, `webapp/app.js`) karttaki bütün yığılmış çubuklarda kullanıldığı için hepsi için geçerlidir.

## 02.2: birlikte ölçüm, bütün çiftlerin taranması, tekrar eleme, yeni dönüşümler

Amaç: kural tabanlı adımda denenmemiş bir şey kalmasın; üretilen kolon, veri setindeki bütün kolonlarla aynı modelde sınansın.

**1. Birlikte ölçüm** (`geleneksel.birlikte_olc`, iş evresi `birlikte`)
- Önce: her dönüşüm yalnız kendi kaynak kolonlarının üstüne ne kattığıyla ölçülüyordu.
- Şimdi ayrıca: üretilen kolonlar parti parti (`BIRLIKTE_PARTI`), bütün ham sayısal kolonlarla (0 / 1 bayraklar dahil) aynı ağaç modeline konur.
  - Model kolonu hiç kullanmadıysa: yeni bilgi vermiyor.
  - Kullandıysa kolon karıştırılır; C-value şans payının dışında düşüyorsa (iki katta da) yeni bilgi veriyor.
  - Bir dönüşümün kolonları tek tek değil ama birlikte düşürüyorsa hepsi kalır.
  - Son eleme: kalanların hepsi tek modele girer, bilgi vermeyen düşer, model yeniden kurulur.
  - Çıkararak sınama: düşüşü küçük kalan dönüşüm modelden çıkarılır, model yeniden kurulur; model kötüleşmiyorsa dönüşüm gereksizdir.
- Kodun kararı: ağaç tarafında birlikte ölçüm geçerlidir (yapılamadıysa eski ağaç ölçümü). Doğrusal taraf değişmedi. İkisinden biri «değerli» ise kod «Üret» der.
- Tek sayısal kolonun dönüşümleri (logaritma, kare ...) birlikte ölçüme girmez: ağaç onları kendisi bulur; doğrusal ölçümle karar verilir.
- Sonuç: dönüşümde `bir` özeti, kolon satırında `bk` (d yeni bilgi, g kolonlar birlikte, t tekrar, e son elemede düştü, y yok), `bd`, `bp`, `bt`.

**2. Bütün kolon çiftlerinin taranması** (`geleneksel.tum_cift_taramasi`)
- Önce: 3. adımın adayları yalnız ağaç modelinin birlikte kullandığı çiftlerdi.
- Şimdi ayrıca: sayısal kolonların bütün çiftleri taranır. Her kolon 8 dilime bölünür; her çiftin dilim tablosunda modelin açıklayamadığı kısım (kat dışı artık) toplanır; iki kolonun tek tek etkisi çıkarıldıktan sonra kalan ortak etki şans payının (çift sayısına bölünmüş sınır) dışındaysa çift aday olur.
- Bulunan kolon çiftinin kendisi de üretilir (iki ailenin farklı günlü pencereleri dahil).
- Örneklem yok; her çift hesaplanır. Tam ölçüm (model kurarak) adaylara yapılır: bütçe `ARASI_MODEL_CIFT` + `TARAMA_CIFT`.

**3. Tekrar eleme**
- Sırası üretilen başka bir kolonla neredeyse aynı olan kolon (sıra ilişkisi en az `TEKRAR_ILISKI`) «tekrar» sayılır; değerleri de aynıysa (`btd`) doğrusal tarafta da üretilmez.

**4. Yeni dönüşümler**
- `dilim_woe` Dilimin risk puanı (sayısal kolon 10 dilim, her dilim risk puanı).
- `hucre` İki kolonun birlikte risk puanı (4 x 4 dilim, hücrenin risk puanı).
- `kume`, `kume_hedef`, `svd`, `aykiri`: kolonlar birlikte (küme merkezine uzaklık, kümenin temerrüt oranı, ana bileşenler, tipik müşteriden uzaklık). Pencere ailesinde (en az 3 pencere), modelin en çok kullandığı 12 kolonda (`satir:onem` birimi) ve `aykiri` bütün sayısal kolonlarda.
- Hepsinin üretim kodu tek satırdır; hedefe bakanlar eğitimde kat dışıdır (`kat_disi_hedef_kodu` dilim ve küme için de çalışır).
- «Satır düzeyi» birimi artık her veride vardır.

**Bulunan ve düzeltilen hata**
- 02.2 ilk açılışta ölçüm, 02.1.1'deki Tesadüf Olasılığı yerine kodun varsayılanıyla (0,05) yapılıyordu; sonraki açılışta yeniden ölçülüyordu. Artık ilk açılışta da ayar kullanılır (`kural_plan`).
- Dil modeli talimatında «logaritma, karekök, kırpma bu adımda yoktur» yazıyordu; bu dönüşümler vardı. Talimat düzeltildi.

**Bilinmesi gerekenler**
- Bu sürümden sonraki ilk açılışta bütün birimler yeniden ölçülür ve dil modeline yeniden sorulur.
- İzolasyon ormanı (aykırılık), metin dönüşümleri ve zaman serisi gecikmeleri alınmadı: ilkinin üretim kodu tek satır yazılamaz; öteki ikisi bu veri biçimine (müşteri başına tek satır, metin kolonu üretime girmiyor) uymuyor.
- Canlı ortamda ve gerçek dil modeliyle denenmedi; süre gerçek veride ölçülmedi.
- (Sonraki bölümde yapıldı: «birim» sözcüğü kaldırıldı; 02.3 yeni ölçüme geçti; doğrusal modelde birlikte ölçüm eklendi.)

## 02.2 / 02.3: doğrusal birlikte ölçüm, 02.3'ün ölçümü, «kolon grubu», sözlük açıklaması, değişken defteri

**1. Doğrusal modelde birlikte ölçüm** (`geleneksel._DogrusalBirlikte`)
- Taban: bütün ham kolonlarla lojistik model (iki kat). Her aday kolon, taban modelin puanı sabit tutularak modele eklenir; kat dışı C-value ya da uyum (log-loss) şans payının dışında iyileşiyorsa «yeni bilgi veriyor».
- Yeni bilgi veren kolon modelde kalır; sonraki aday onun da üstüne ne kattığıyla ölçülür. Aynı bilgiyi veren ikinci kolon «e» (öteki üretilen aynı bilgiyi veriyor) olur.
- Tek kolonun dönüşümleri (logaritma, kare ...) de burada denenir.
- Çok sayıda aday aynı anda sınandığı için şans sınırı partideki aday sayısına göre sıkılaşır (Benjamini-Hochberg).
- Kodun kararı: doğrusal tarafta da birlikte ölçüm geçerlidir (`kolon_dogrusal`, `uyum_degerli`). Yapılamadıysa kendi kaynaklarıyla ölçüm.
- Ağaç kütüphanesi yoksa birlikte ölçüm yalnız doğrusal modelde yapılır.
- Motor `geleneksel._Birlikte` sınıfına taşındı; `birlikte_aday_olc` hazır kolonları ölçer (02.3 kullanır).

**2. 02.3 AI Değişken Keşfi'nin ölçümü** (`akis_faz03.kesif_olc`)
- Önce: yalnız IV ve kaynakla sıra ilişkisi.
- Şimdi 02.2 ile aynı: kendi kaynak kolonlarıyla doğrusal ve ağaç artışı; tablodaki bütün sayısal kolonlarla (02.2'nin ürettikleri dahil) aynı modelde birlikte ölçüm. Öneri buna göre «Üret» / «Üretme» gelir.

**3. «birim» sözcüğü**
- 02.2 ekranında, sunucu metinlerinde ve dil modelinin cevaplarında «birim» yerine «kolon grubu» / «grup» yazar. Alt kırılım tipi «Alt kırılım grubu» oldu.
- «755 kolon → 549 birim» yerine «755 kolon, 549 kolon grubu» ve tek cümlelik tanım: dönüşüm kararı kolon grubu başına verilir.
- Kod içindeki adlar (`birimler`, `birim id`) değişmedi.

**4. Üretilen değişkenlerin sözlük açıklaması** (`llm.uretilen_aciklama_yaz`, `akis_faz03.uretilen_aciklamalari_yaz`)
- Kod her kolonun kesin tanımını yazar («A bölü B. Payda sıfırsa boş.»).
- Dil modeli bu tanımı ve kaynak kolonların sözlük açıklamalarını okuyup değişkenin ne ölçtüğünü yazar. Hesabı değiştirmez, sayı yazmaz.
- Kod denetler: boş, çok kısa ya da ölçüm sayısı (ondalık, yüzde) içeren metin alınmaz; o kolonda kodun tanımı kalır.
- Sözlüğe yazılan: `<dil modelinin cümlesi> Hesap: <kodun kesin tanımı>`. Ek alanlar: `_aciklama_yazan`, `_hesap`.
- 02.2 ve 02.3 için geçerli. 02.3'ün ürettikleri önceden sözlüğe hiç yazılmıyordu; artık yazılıyor (`kesif_sozluk_ek`).
- Süre bütçesi 300 saniye; yetişmeyen kolonda kodun tanımı kalır.

**5. Değişken defteri** (`degisken_defteri.json`, sürüm 3)
- Zaten vardı: onaylanan / reddedilen / rol; her kayıtta açıklama, özet istatistik, çıkarıldıysa adım ve neden, 02.1.2 kararları.
- Eklendi, üretilen değişkende: `islem`, `hesap`, `kod_satiri`, `aciklama_yazan`, `olcum` (kendi kaynaklarıyla ve bütün kolonlarla; sayılar kodun).
- Eklendi, her değişkende: `analiz` (hedefle ilişki: IV ve düzeyi; üretilende modele katkının sonucu). Ham kolonun IV'si 02.2 ölçümünden gelir; 02.2 çalışmadıysa yoktur.

## Platform Rehberi (sürüklenebilir sohbet düğmesi); alttaki yazma kutusu kaldırıldı

- **Alttaki yazma kutusu yok.** Seçim ve onaylar kartlardaki düğmelerle yapılır («Onayla ve Uygula», «Değiştir», «Geri Dön»). Kutu sayfada gizli durur (`#giris-bolge hidden`); kod ona başvurduğu için silinmedi. Adım içi sohbetler ileride kartların içinde kurulacak. 02.2 kartının kendi içindeki sohbete dokunulmadı.
- **Platform Rehberi** (`fe_agent/rehber.py`, uç: `/rehber_sohbet`, ekran: `app.js` `rehberKur`):
  - Solda yuvarlak sohbet düğmesi. Sürüklenir (fare, parmak, ok tuşları); yeri tarayıcıda hatırlanır. Yalnız iş akışı ekranında görünür.
  - Basınca yanında pencere açılır. Konuşma sayfada tutulur, sunucuya kaydedilmez.
  - **Yalnız konuşur:** durumu okur, hiçbir şeyi kaydetmez, adım ilerletmez, karar değiştirmez.
  - **Yalnız bu platformu anlatır:** adımlar, amaçları, kontroller, analizler, hesaplar, dönüşümler, ölçüler, o anki durum. Konu dışı soruda dil modeli «dis» işaretler; cevabı kod yazar (sabit cümle), dil modelinin metni gösterilmez. JSON dışı yanıt da gösterilmez.
  - **Bilgisi koddan kurulur**, ayrı metin dosyası yoktur: adım tanımları (`akis_kayit.ADIMLAR` ve adım fonksiyonlarının notları), 02.1 kontrollerinin açıklamaları (`PROFIL_ESIK_ACIKLAMA`), 02.2 dönüşüm kataloğu ve eşikleri (`geleneksel`), ölçü tanımları ve 02.2 / 02.3 yöntemi (`rehber.KAVRAMLAR`, `KURAL_URETIM`), çalışmanın o anki durumu.
  - Soruyla en ilgili parçalar sözcük eşleşmesiyle seçilir; iş akışının özeti ve o anki adım her zaman verilir. Bilgi yoksa «Bu bilgi bende yok.» der.
- Sınır: konu kısıtı dil modeline verilen talimatla ve çıktının denetimiyle sağlanır; kesin bir engel değildir. 03, 04 ve 05 fazlarının bilgisi adım tanımları ve geliştirici notlarıyla sınırlıdır.

## 02.2 bekleme: sabit sayı yok, sayılar canlı

- Sorun: plan mesajı bir kez yazılıyordu («549 grup hazırlandı … 549 grubu değerlendiriyor»). İş sırasında yeni kolon çiftleri bulununca gerçek sayı değişiyor (ör. 879), mesaj eski sayıyla kalıyordu.
- Şimdi: iş sürerken mesajda sayı yazmaz. Kolon gruplarının sayısı (toplam ve tipe göre) bekleme kartında her yoklamada sunucudan gelir (`grup_sayimi`, iş alanı `grup_sayim`).
- Bekleme kartındaki eski liste («Ölçüm: IV …») işin gerçek evreleriyle değişti: Aday çiftler, Ölçüm, Birlikte ölçüm, Dil modeli, Ek ilişkiler. Sıradaki evre kalın, bitenler işaretli.
- İş yokken (kart açıkken) mesajdaki sayılar o anki gruplardan hesaplanır.

## 02.2: sağlamlık, model sınamaları, nesiller ve yeni dönüşümler (14 madde)

Hepsi kodun hesabıdır; dil modeli hesap yapmaz. Canlı ortamda ve gerçek dil modeliyle çalıştırılmadı; sonuçlar uydurma veriyle (gösterim amaçlıdır) yazılmış testlerden.

### Değerlendirme

- **Kararlılık (madde 10).** Üretilen her kolonun eğitim satırlarındaki dağılımı Test, Doğrulama ve OOT satırlarındaki dağılımıyla karşılaştırılır (`saglamlik_tani`, PSI, 10 dilim; en az 200 satırlı setler). Bu setlerin **hedefi kullanılmaz**, yalnız kolonun dağılımı (kaçak sınırı korunur). 0,10 üstü izlenir, 0,25 üstü «kayıyor». Dönem kolonu varsa riskle ilişkinin yönü eğitim döneminin ilk ve son yarısında karşılaştırılır; ters dönüyorsa «yönü değişiyor». Set maskeleri ve dönem `_veri_ek` ile ölçüme verilir.
  - Katkının doğrulama döneminde sürüp sürmediği doğrulama setinin hedefiyle **ölçülmez** (kaçak olurdu); yerine eğitim döneminin iki yarısı kullanılır.
- **Sızıntı (madde 11).** Kolon tek başına C-value 0,90 ve üstündeyse ya da bütün ham kolonlarla kurulan modelden güçlüyse (en az 0,75 ve taban modelden 0,03 fazla) sızıntı şüphesi.
- **Yön (madde 14).** Her kolon için yön (değer arttıkça risk artıyor / azalıyor) ve tek yönlülük (komşu dilimlerin aynı yönde olan payı) yazılır. Yeni bilgi veren kolonlar ayrıca **yön kısıtlı** ağaçta sınanır (kolon kendi yönünde tek yönlü olmaya zorlanır). İş kuralından gelen «beklenen yön» platformda tanımlı değildir; karşılaştırma kolonun kendi yönüyledir.
- **Kaymanın doğru ölçülmesi.** Hedefe bakan dönüşümlerde (dilimin risk puanı, kategori risk puanı, hücre, kümenin hedef oranı) eğitim satırları kat dışı, öteki setler tam eğitim haritasıyla hesaplanır; bu ikisi karşılaştırılırsa kolon kaymadığı halde kayıyor görünür. Kayma, eğitim satırlarının **üretimdeki değeriyle** (kod satırının verdiği değer, `kod_satiri_degeri`) ölçülür. Ayrıca dilim sınırı hiçbir değerin tam üstüne düşmez (`_psi_sinirlari`): az sayıda farklı değeri olan kolonda küçük yuvarlama farkı kayma gibi görünmez. Bu iki hata arayüz testinde yakalandı ve düzeltildi.
- **Karar.** Kayan, yönü değişen ya da sızıntı şüpheli kolon **ortak modele alınmaz** (alınsa sağlam bir kolonun bilgisini üstlenir) ve üretilmez (`saglam_degil`, `kolon_degerli`, `katki_degerli`). Kartta kırmızı; kullanıcı kutuyu işaretleyip üretebilir.
- **Model ayarı araması (madde 12).** Birlikte ölçüm dört ağaç ayarının (`AYAR_IZGARA`: orta, sığ, derin, düzenli) ham kolonlarda en iyi C-value vereniyle yapılır; sonunda kalan kolonlar öteki ayarlarda da sınanır (`as` / `at`). Ayar ve değişken seti sırayla aranır (ayar, ölçüm, yeniden sınama); aynı anda ortak arama değildir.
- **Üçüncü model ailesi (madde 13).** Kalan kolonlar rastgele ormanda da sınanır (`_orman_sinama`): taban ve son C-value, kolon bazında `ok`. Bilgi içindir; karar seçilen ağaç ayarındaki ve doğrusal modeldeki ölçüme göredir.
- Kart: «Üretilen kolonların sağlamlığı» grafiği, «Model sınamaları» tablosu, kolon tablosunda «Sağlamlık» sütunu (11 sütun).

### Üretim

- **Nesiller (madde 1, 2, 5).** Yeni bilgi veren, sağlam ve yalnız aritmetik (eğitimden öğrenilen değeri olmayan) üretilmiş kolonlar sonraki neslin girdisidir (`nesilleri_uret`, `nesil_ebeveynleri`, `nesil_birimleri`): kendi dönüşümleri (tur `ara`) ve başka kolonlarla / birbirleriyle çiftleri. Böylece üç ve dört kolonun etkileşimi (oran çarpı kolon, iki oranın çarpımı) ve dönüşümün dönüşümü üretilir.
  - Her nesil, önceki nesillerin yeni bilgi veren kolonları **taban modeldeyken** ölçülür.
  - En çok 3 nesil (`KATMAN_EN_COK`); nesil başına en çok 30 girdi kolon ve her yoldan 200 kolon çifti; nesil C-value'yu 0,001'den az artırırsa durur. Bu bütçe süre içindir (bütçesiz deneme küçük veride 8 dakika sürdü, bütçeyle 2,5 dakika).
  - Rastgele mutasyon yoktur: H2O'nun evrimsel aramasının birebir karşılığı değildir; her nesilde adaylar model ve taramayla seçilir, hepsi ölçülür.
  - Üst nesil kolonunun kod satırı kendi başına çalışır (girdinin ifadesi yerine konur); kaynakları ham kolonlardır; açıklamasında girdinin tanımı vardır. 96 karakterden uzun ad kısaltılır (sonuna damga).
  - Üst nesil birimleri `g["katman"]` içinde saklanır; 1. neslin birlikte ölçümü yeniden yapılırsa yeniden kurulur.
- **Kategorik × sayısal (madde 3).** Kategorik kolonlar da aday aramasına girer (kat dışı hedef oranıyla kodlanıp). Bir kategorik ile bir sayısalın birlikte etkisi bulunursa sayısalın o kategorideki ortalaması, yayılımı ve en büyük değeri üretilir (`grup_ort`, `grup_sapma`, `grup_maks`; grup `kxs:`). Her kategorik × her sayısal üretilmez: aday sayısı on binleri bulurdu.
- **Kategorik birleşimleri (madde 4).** İkili ve üçlü birleşimler otomatik (`kat:birlesim`); birleşik değer sayısı 2.000'i aşan kurulmaz; en çok 300 ikili, 200 üçlü.
- **Tarih parçaları (madde 6).** Tarih tipindeki kolon artık grup: ay, haftanın günü, ayın günü, çeyrek, ay sonu. Yıl üretilmez. Yalnız tarih tipinde okunan kolonlarda (metin ya da sayı olarak tutulan tarih 02.1'de çözülür).
- **Metin (madde 7).** 200'den çok değerli metin kolon artık grup: uzunluk, sözcük sayısı, rakam payı. İçerik (sözcük puanı, bayrak sözcükleri, konular) zaten 02.1'deki metin çözümündedir; buraya yeniden yazılmadı.
- **İzolasyon ormanı (madde 8).** `izo`: kendi yazımımız (30 ağaç, 128 satır, derinlik 5), üretim kodu tek ifadedir, yardımcı fonksiyon gerektirmez. Satır düzeyinde ve modelin en çok kullandığı kolonlarda. Kod satırı yaklaşık 30.000 karakterdir (defterde 4.000 karakterde kesilir). Hazır kütüphanenin ayırma gücüne yakın ama biraz altındadır (denemede 0,978'e karşı 0,994).
- **Önceki dönem ve son üç dönem (madde 9).** `gecikme`, `kayan`: yalnız aynı müşterinin birden çok dönemde satırı varsa (kimlik tekrar ediyor, kimlik + dönem tekil). Müşteri başına tek satırda kartta «uygulanamaz» görünür. Puanlamada müşterinin önceki dönem satırları da verilmelidir. Ölçüm eğitim satırlarıyla yapılır; önceki dönemi başka sette olan satırda değer boş kalır.

### Sürümler ve etkisi

- `BIRLIKTE_SURUM` 3, `MODEL_CIFT_SURUM` 3: ilk açılışta aday çiftler ve birlikte ölçüm yeniden yapılır, dil modeline yeniden sorulur.
- Süre: model sınamaları 30.000 satırda birlikte ölçüme yaklaşık 9 saniye ekledi. Nesiller ayrıca süre ekler (her nesil: aday çiftler, kendi kaynaklarıyla ölçüm, birlikte ölçüm).
- Bekleme kartında yeni evre: «Üst nesiller».
- Arayüz düzeltmesi (önceden var olan hata): adım görünümündeki ayrıntı tablosunda bir dönüşüm satırına tıklayınca kolonları açılmıyordu (yalnız gizli liste yeniden çiziliyordu). Artık bütün görünüm yeniden çizilir.

## Platform Rehberi düğmesi: en solda, her koşulda görünür

- Canlıda düğme görünmedi. Testte (beş ekran boyunda) düğme görünüyordu; canlıdaki nedeni buradan doğrulanamadı. En olası neden web uygulamasının ön yüz dosyalarının (JavaScript, CSS, HTML) eski kalması: stil dosyası eskiyse düğme sayfanın sonuna biçimsiz düşer, görünmez.
- Buna karşı düğmenin ve pencerenin temel görünümü artık kodun içinde (satır içi stil): stil dosyası eski kalsa da düğme yuvarlak, sabit, en üstte ve en solda çıkar; basınca pencere açılır.
- Varsayılan yer: en solda, ekran yüksekliğinin üçte ikisinde. Yer ekran pikseliyle hesaplanır, ekranın dışına taşarsa içeri çekilir. Sürüklenen yer hatırlanır.
- Test: `rehber_yer_ui.js` (beş ekran boyu ve stil kuralları silinmiş durum).

## Platform Rehberi: görselli düğme, boyutlanan pencere, dışarı tıklayınca kapanma, hafif bellek

- **Düğme:** `LLM_WEBAPP_GORSEL` klasöründeki `robot_head.png` (backend.py `GORSELLER["robot"]`; sohbetteki avatarla aynı görsel), kırmızı halkalı beyaz yuvarlağın içinde (64 piksel). Görsel yüklenemezse çizgi simge kalır. Görseli değiştirmek için yalnız `GORSELLER["rehber"]` değişir.
- **Kapanma:** pencerenin ve düğmenin dışında bir yere basılınca kapanır; «Kapat» ve Escape de çalışır.
- **Boyut:** pencerenin düğmeden uzak üst köşesindeki tutamak sürüklenir (en az 300 x 300, ekranın içinde). Boyut tarayıcıda hatırlanır (`amp_rehber_boyut`).
- **Hafif bellek:** konuşma 8 mesajı geçince son 4 mesaj dışındakiler sunucuda kısa bir özete katılır (`rehber.ozetle`, uç `/rehber_ozet`; önceki özet de birlikte gider, özet birikerek ilerler). Her soruda rehbere özet ve son mesajlar gönderilir. Özet ve son mesajlar tarayıcıda, çalışma başına saklanır (`amp_rehber_bellek:<çalışma>`); sayfa yenilense de sürer. Sunucuda hiçbir şey kaydedilmez.
  - Özet yalnız konuşmanın sürekliliği içindir; platform bilgisi her soruda yeniden kodun derlediği bilgiden gelir (özetle çelişirse o geçerlidir).
  - Konu dışı sorular belleğe girmez. Özet alınamazsa önceki özet aynen kalır. «Temizle» konuşmayı ve belleği siler.
  - Sınır: bellek tarayıcıya bağlıdır; başka bilgisayarda ya da tarayıcı verisi silinince sıfırdan başlar.
- Testler: `rehber2_ui.js` (23), `rehber_yer_ui.js` (23), `rehber_ui.js` (15), `rehber_test.py` (21).

## Değişken defteri sürüm 4: tam istatistik, formül, üretilmeyen her aday; bekleme kartında evre işaretleri

- **Özet istatistikleri** (`ozet_cikar`, `sayisal_istatistik`): satır (toplam), dolu, boş adedi ve oranı, tekil (farklı değer), tekrar adedi ve oranı, en sık değerler; sayısalda ortalama, std, min, p1, p5, p25, medyan, p75, p95, p99, max ve aykırı değerler (alt ve üst sınır, altta ve üstte kalan satır sayısı, toplam, en küçük ve en büyük aykırı değer). Aykırı değer: çeyrekler arası açıklığın 1,5 katından uzak olan. Açıklık sıfırsa kural uygulanmaz, notu yazılır. `kapsam` alanı özetin hangi satırlardan hesaplandığını söyler.
- **Ham ve 02.1'de üretilen kolonlar:** veri profili yalnız çeyrekleri tutuyordu; yüzdelikler, std ve aykırı değerler 02.2 açılırken tablodan bir kez hesaplanıp çalışma klasörüne yazılır (`degisken_istatistik.json`, `ham_istatistik_guncelle`). Kişisel veri taşıyan kolon yazılmaz. Yalnız tanımlayıcıdır; hiçbir karar buna dayanmaz.
- **02.2'de ölçülen her aday kolon** (üretilsin üretilmesin): birlikte ölçüm sırasında özet istatistikleri (eğitim satırları), kodun tanımı, kaynak kolonları ve **formülü** (kod satırı; 1.500 karakterden uzunsa kısaltılır) kolon ölçüm dosyasına yazılır (`ek`: `oz`, `ta`, `ky`, `ks`; ekrana gönderilmez).
- **Defterde reddedilenler:** 02.2'de ölçülüp üretilmeyen her aday kolon ayrı kayıttır (önceden dönüşüm başına tek satırdı, özeti boştu): ad, islem, hesap, kod_satiri, kaynak_kolonlar, ozet, olcum (kendi kaynaklarıyla, bütün kolonlarla, sağlamlık) ve neden (yeni bilgi vermiyor / başka kolonun tekrarı / sağlam değil / yeni bilgi veriyor ama seçilmedi / dönüşüm seçili ama kolon dışarıda).
- **Yalnız eğitim:** öğrenilen her değer (dilim sınırı, risk puanı haritası, küme merkezi, kategori ortalaması, yüzdelik ızgarası, izolasyon ormanı) eğitim satırlarından hesaplanır ve formülde sabit olarak yazılıdır; Test, Doğrulama ve OOT satırlarına aynı formül uygulanır. Ölçümler de yalnız eğitim satırlarındadır. Bütün satırlara bakan yerler tanımlayıcıdır: veri profili, defterdeki özetler, bir dönüşümün uygulanabilir olup olmadığı (negatif değer var mı gibi; hedefe bakmaz) ve sağlamlıkta öteki setlerin dağılımı (hedefleri kullanılmaz).
- `BIRLIKTE_SURUM` 4: birlikte ölçüm ve nesiller bir kez yeniden yapılır (aday özetleri ve formüller dosyaya yazılsın diye). Kendi kaynak kolonlarıyla ölçüm yeniden yapılmaz.
- Sınır: dil modelinin sonradan önerdiği ek ilişkilerin kolonları birlikte ölçüme girmediği için defterde özet ve formül olmadan, yalnız ölçümüyle yer alır.
- **Bekleme kartı:** biten evrede yeşil tik, süren evrede sarı dönen halka, sıradaki evrede boş halka.
- Testler: `defter2_test.py` (17), `bekle_ui.js` (6).

## 02.2: H2O'ya göre kalan farkların kapatılması (tekrarlı bölme, ayar ve değişkenin birlikte aranması, model aileleri, rastgele deneme, takvim, kategori × dilim, yön)

- **Tekrarlı bölme.** Kalan kolonlar, satırların iki yarıya başka biçimlerde bölündüğü iki ölçümde daha sınanır (`_tekrar_bolme`, `TEKRAR_TOHUM`). Üç bölmenin çoğunda yeni bilgi vermeyen kolon elenir (`ek`: `kb` / `kt`, `en` = "bolme"). Tek bir bölmeye özgü tesadüfi katkı böylece düşer.
- **Ayar ile değişken setinin sırayla yeniden aranması.** Ayar önce ham kolonlarda seçilir; son elemeden sonra kalan kolonlarla bütün ayarlar yeniden denenir. Başka bir ayar daha iyiyse ölçüm o ayara geçer ve o ayarda yeni bilgi vermeyen kolon elenir (`_saglamlastir`, bilgi `ayar_degisti`, ayarda `sec2`). Sabit dört ayara, ayar uzayından sabit tohumla çekilen iki ayar eklendi (toplam 6). Hâlâ sıralı aramadır (ayar, değişken, ayar); H2O'daki eşzamanlı evrimsel arama değildir.
- **Model aileleri.** Rastgele ormana ek olarak ek rastgele ağaçlar ve tek gizli katmanlı sinir ağı (`_aile_sinama`, `AILE_HIPER`); kolon bazında kaç ailede değerli (`ao` / `ab`). **Karma model:** ağaç, rastgele orman, ek rastgele ağaçlar ve sinir ağının puan sıralarının ortalaması; ayırma gücü önce ve sonra (bilgi `karma`). Bunlar bilgi içindir; kararı değiştirmez. Güçlendirme kütüphanesi çeşitliliği (ör. başka kütüphaneler) eklenmedi: ortamda kurulu olduklarını doğrulayamadım.
- **Rastgele deneme (nesiller).** Her üst nesilde, modelin ve taramanın seçmediği çiftlerden 40 tanesi sabit tohumla rastgele seçilip denenir (`KATMAN_RASTGELE`); kaçının yeni bilgi verdiği nesil bilgisinde (`rastgele`, `rastgele_degerli`). Üst nesilde ayar yeniden aranmaz (1. nesilde seçilen kullanılır): süre için.
- **Takvim.** Tarih parçalarına hafta sonu, ayın ilk 5 günü ve sabit tarihli resmi tatil bayrağı eklendi (`SABIT_TATILLER`). Dini bayramlar yok: tarihleri yıldan yıla değişir, doğrulanmış tablo olmadan yazılmadı.
- **Kategori ve dilimin birlikte risk puanı** (`grup_hucre`): sayısal kolon dört dilime bölünür, kategoriyle kesişen hücre risk puanına çevrilir (eğitimde kat dışı).
- **Yön.** Dönüşümün yeni bilgi veren kolonlarının yönü ve tek yönlülüğü dil modeline sözle gider; anlamca beklenenin tersiyse dil modeli «Üretme» der ve nedenini yazar. Kullanıcının beklenen yönü elle girmesi yok.
- **Metin olarak tutulan tarih:** veri profilinin tarih olarak tanıdığı metin kolon da tarih parçalarına girer (sayı olarak tutulan tarih girmez).
- **Yapılmayanlar:** metin için gömme (gömme modeli yok; 02.1'de sözcük puanı ve sözcük ağırlıklarından çıkarılan konular var); 02.1 ekranında yüzdelikler; 02.1 eşiklerinin veriye göre önerilmesi; kartın sadeleştirilmesi; hız için dağıtık çalışma.
- `BIRLIKTE_SURUM` 5. Süre: sınamalar eklendiği için birlikte ölçümün sonu uzar (ek model kurulumları).

## 02.2 hızlandırma (bilgi kaybı yok): dil modeli çağrıları hesapla aynı anda

- **Ne değişti.** Arka plan işinde (`geleneksel.oneri_isi_baslat`) dil modeli artık hesabın bitmesini beklemez:
  - İlk neslin grupları, birlikte ölçüm biter bitmez dil modeline sorulur; aynı anda üst nesiller hesaplanır. Üst nesil grupları hesap bitince ayrıca sorulur.
  - «Ek ilişkiler» çağrısı kararlar sürerken yapılır (girdisi grupların listesidir, kararları beklemez).
- **Neden bilgi kaybı yok.** Üst nesil hesabı yalnız kendi gruplarının ölçüm kayıtlarını yazar; ilk neslin ölçümleri o noktada kesindir. Dil modeline giden metin her grup için sıralı düzendekiyle harfi harfine aynıdır (`hiz_test.py` iki düzeni karşılaştırır: metin, kararlar, ölçüm kayıtları, birlikte ölçüm ve nesil sonuçları aynı). Tek fark: hangi grupların aynı istekte gittiği (ilk nesil ile üst nesil artık ayrı isteklerde).
- **Kazanç.** İlk neslin dil modeli beklemesi ile ek ilişkiler çağrısı hesabın arkasına gizlenir. Kazanç = bu iki bekleme; canlı ortamda ölçülmedi (dil modelinin hızına bağlı).
- **Anahtar.** `geleneksel.DM_ES_ZAMANLI = False` eski sıralı düzene döndürür (sonuç aynı, süre uzar); dil modeli servisi aynı anda gelen istekleri kısıtlıyorsa kullanılır.
- **Bekleme kartı.** Sunucu aynı anda çalışan evreleri söyler (`es_zamanli`); kartta ikisi de «çalışıyor» görünür ve dil modelinin ilerlemesi yazar.
- **Denenip alınmayanlar.** Ağaç kütüphanesinin iç iş parçacığı sayısı (1 / hepsi) süreyi değiştirmedi (30.000 ve 120.000 satırda ölçüldü, sonuç aynı): ölçüm fiilen tek çekirdekte çalışıyor. `OLCUM_IS_EN_COK` bu yüzden değiştirilmedi. Hesabın kendisini çok çekirdeğe yaymak ayrı süreçler gerektirir (bellek: her süreç tablonun kopyasını tutar); canlı sunucunun çekirdek ve bellek bilgisi olmadan yapılmadı.
- Testler: `hiz_test.py` (17), `bekle_ui.js` (10).

## 02.1.2: dil modelinin kararlarını kod denetler

- **Sorun.** Dil modeli aynı bulguya sahip kardeş kolonlara zıt karar veriyor, «katılıyorum» yazıp tersini savunuyor, kodun «şans payı içinde» dediği farka «ayırt ediyor» diyordu. İstek metnindeki örneklerden biri («kripto ... satır az ama ben tutuyorum») bu kalıbı öğretiyordu.
- **İstek metni** (`llm.SISTEM_PROFIL_GORUS`): yönlendiren örnek çıktı, dört dengeli örnek geldi (yalnız biçim için). Yeni kurallar:
  - KANIT DÜZEYİ: kod farkı şans payı içinde bulduysa ya da satır azsa veride ayrım yoktur; «ayırt ediyor» yazılamaz. Böyle kolon yalnız anlamı gerektiriyorsa (hedefle doğrudan ilgili, adı konabilen olay) tutulur.
  - TUTARLILIK: bulgusu birebir aynı kolonlara aynı karar.
  - Anlam parçası sözlük açıklamasını tekrar etmez; olayın hedefle ilişkisini söyler. Sonuç seçimle aynı yönü savunur. «Katılıyorum / katılmıyorum» yazılmaz (kod, seçime bakıp kendisi gösterir).
  - Çıktıya `dayanak` alanı eklendi: `no|gerekçe|dayanak|seçim`; `olcum` ya da `anlam`.
  - Parça 15 yerine 10 bulgu; kardeş kolonlar aynı istekte yan yana gider, satırlarında birbirlerinin numarası yazar. İsteğin başına hedefin sözlük açıklaması eklendi.
- **Denetim** (`akis_faz02.karar_denetle`, `kardes_gruplari`, `kanit_sinifi`): her karar dört sınamadan geçer.
  - `gerekce`: gerekçe yok.
  - `celiski`: gerekçe seçimle çelişiyor («katılıyorum» + koddan farklı seçim; gerekçenin son sözcüğü öbür seçenek).
  - `kanit`: karar kodun ölçümüyle çelişiyor (şans payı içinde / satır az iken «Tut» ve dayanak `anlam` değil, ya da metinde «ayırt ediyor»; «kolon işe yarıyor» iken «Çıkar» ve dayanak `anlam` değil). Yalnız «neredeyse hep aynı değer» kuralında; kanıt düzeyi kodun gerekçe metninden okunur.
  - `tutarsiz`: bulgusu birebir aynı (kodun önerisi ve sayılı gerekçesi aynı) ve adı tek parçada ayrışan kardeş kolonlara farklı karar.
- **Geçemeyen karar** yeniden sorulur; satırında neyin yanlış olduğu yazar (`DENETIM_UYARI`). `DENETIM_TEKRAR` (2) kez sorulduğu halde düzelmezse ve kodun önerisinden farklıysa **geçersiz** sayılır: kodun önerisi seçili gelir; kartta dil modelinin dediği üstü çizili, «Geçerli sayılmadı» (kırmızı) ve nedeni yazar. Kullanıcı yine istediğini seçebilir. Gerekçesiz ve koddan farklı karar da aynı yoldan geçersiz olur.
- **Geçerli ayrılma.** Dil modeli, veride kanıt yokken anlamına dayanarak (dayanak `anlam`, olay adıyla) kolonu tutabilir; bu denetimden geçer. Kod anlamın doğruluğunu sınayamaz.
- **Kodun gerekçesi.** «Fark şans eseri değil ama modele katkı sağlamayacak kadar küçük» yanıltıcıydı (fark büyük olabilir, az olan satırdır). Yeni metin şans ihtimalini, ayırma gücünü ve sınırı yazar. Eski kayıtlı metin profil yeniden çıkarılana kadar kalır (kanıt düzeyi ondan da okunur).
- Karar imzası `karar6`: kayıtlı kararlar yeni düzenle bir kez yeniden alınır.
- **Sınır.** Hiçbiri gerçek dil modeliyle denenmedi; testler taklit yanıtlarla. Denetim metin kalıplarına bakar: kalıba uymayan bir çelişkiyi kaçırabilir, kalıba uyan haklı bir cümleyi de yeniden sordurabilir.
- Testler: `denetim2_test.py` (41), `gerekce_test.py` (28), `denetim_ui.js` (9), `gerekce_ui.js` (18).

## 02.2: «küçültülmüş» kalanların tam hâli (evrimsel arama, boosting kütüphaneleri, dini bayramlar)

- **Evrimsel arama** (`_Birlikte._evrim`, `EVRIM_*`): model ayarı ile değişken seti **birlikte** aranır (önceden sırayla: ayar → değişken → ayar).
  - Birey: (model ayarı, parti elemesinden geçen adayların bir alt kümesi). Uygunluk: o modelin kat dışı C-value'su.
  - Başlangıç: sıralı elemenin sonucu (her ayarla), adayların tamamı ve rastgele değiştirilmişleri. Her nesilde en iyiler kalır; yenileri çaprazlama ve rastgele değişimle kurulur (kolon ekle / çıkar, ayar değiştir). Bir dönüşümün birlikte sayılan kolonları birlikte eklenir / çıkar.
  - Kabul üç koşula bağlıdır: setteki her kolon o modelde tek tek yeni bilgi veriyor; C-value sıralı elemeninkinden yüksek; satırların başka biçimde bölündüğü sınamaların çoğunda da yüksek (aynı bölmeye ezber olmasın). Kabul edilmezse sıralı elemenin sonucu kalır, nedeni kartta yazar.
  - Sıralı elemenin elediği kolon geri gelebilir (`ek["ev"]`), tuttuğu çıkabilir (`ek["en"] = "evrim"`). Sabit tohum: aynı veriyle aynı sonuç.
  - Süre: en çok `EVRIM_DENEME_EN_COK` (72) model kurulumu; üst nesillerde ayar sabittir, yalnız set aranır. `EVRIM_ACIK = False` kapatır.
  - Sınır: H2O'dan farkı, aday kolonların evrim sırasında üretilmemesi; adaylar önceden üretilir (ilk nesilde hepsi, üst nesillerde modelin gösterdiği ve rastgele çiftler). Evrim bu adaylar ve ayarlar üzerinde çalışır.
- **Başka boosting kütüphaneleri** (`DIS_BOOSTING`, `dis_boosting_siniflari`): LightGBM, XGBoost ve CatBoost sunucuda kuruluysa model ailesi olarak denenir (çalışma anında bakılır), karma modele girer. Kurulu olmayanlar kartta «kurulu olmadığı için denenmeyen» diye yazar; kurulunca kod değişmeden devreye girer. CatBoost bu ortamda denenemedi (kurulu değildi).
- **Dini bayramlar** (`DINI_BAYRAM_BAS`, `_bayram_ifadesi`): tarih parçalarına `DINI_BAYRAM` (Ramazan ve Kurban Bayramı günleri) ve `BAYRAM_ONCESI` (bayramdan önceki 10 gün) eklendi. Günler elle yazılmadı; python-holidays 0.109 kütüphanesinin Türkiye takviminden üretildi, kütüphanenin «tahmini» demediği yıllar (1995–2032). Bu yılların dışındaki tarihlerde değer boş kalır. Arife günleri dahil değildir. Formül tek başına çalışır (yalnız numpy ve pandas).
- `BIRLIKTE_SURUM` 6: birlikte ölçüm ve nesiller bir kez yeniden yapılır. Tarih gruplarının kendi ölçümü de yenilenir (yeni kolonlar); öteki grupların kendi ölçümü yenilenmez.
- **Hâlâ yapılmayanlar:** metin gömme (sunucudaki gömme modelinin adı gerekir); 02.1 ekranında yüzdelikler.
- Testler: `evrim_test.py` (19), `saglam_ui.js`.

## 02.1.2: «Kısa Süre Uzun Süreden Büyük» kuralı yanlış kolonlara uygulanıyordu; kart kilitlenmesi; üst şerit

- **Kural hatası.** Kural yalnız birikimli ölçülerde (toplam, adet, en büyük / en küçük) anlamlıdır. Kod, adında `AMT` ya da `CNT` geçen her kolonu toplam / adet sayıyordu; oran (`RATIO`), pay (`SHR`), günlük ortalama (`AVG ... PER_DAY`) ve skor (`SCORE`) kolonları da karşılaştırılıyordu. Bunlarda kısa sürenin büyük olması doğaldır; bulgular yanlıştı.
  - `toplanmayan_olcu`: adın parçalarında (`_ORT_PARCA`, `_ORAN_PARCA`) ya da kolon kartının İSTATİSTİK / ÖLÇÜ alanında ortalama, oran, pay, yüzde, gün başına, sapma, skor geçiyorsa kolon kurala girmez (kart «adet» dese de).
  - Veriden ikinci güvence (`PENCERE_DOGAL_PAY` = 0,25): iki kolonun farklı olduğu satırların en az dörtte birinde kısa süre büyükse ölçü birikimli değildir; çift çelişki yazılmaz, sayısı kuralın açıklamasında görünür. Sınır: sistematik olarak bozuk bir toplam kolonu da bu yüzden yakalanmayabilir.
  - `PROFIL_KAPSAM_SURUMU` 15: eski profil «eski» sayılır; 02.1.2'ye dönünce profil yeniden çıkar.
- **Dil modeli isteği.** Örnek cümleler tamamen çıkarıldı (dil modeli onları kalıp diye kopyalıyordu: «hedefle anlamca bir bağı yok», «veride ayrım yok, anlam da tutmayı gerektirmiyor»); yalnız biçim satırı kaldı. «Kanıt düzeyi» ölçütü yalnız kodun gerekçesinde o ifadeler geçtiğinde geçerli. Çelişki türünde: önce çelişkinin gerçek olup olmadığına bakılır; «hedefle bağı yok» diye kolon çıkarılmaz; açıklamaları aynı kalıpta olan iki kolondan biri «daha net» sayılmaz.
- **Denetime üç sınama eklendi** (`karar_denetle`): `atif` (kodun yazmadığı bir bulguyu koda atfetme), `kopya` (koddan ayrılan kararda Sonuç'a kodun cümlesini kopyalama), `gidis` (hedef oranı düzenli değişirken «artmıyor / ayrım yok» deyip çıkarma). Karar imzası `karar7`.
- **Cevapsız kalan bulgular.** Bir istek hiç yeni karar getirmezse sonraki istek 4'erli, o da getirmezse teker teker sorar (`PROFIL_GORUS_PARCALAR`, `llm_gorus_bos`). Kart üç boş istekten sonra durur.
- **Kararlar eksikken onay kapalı.** Dil modelinden yanıt alınamayan bulgu varsa onay düğmeleri kapalı kalır; kullanıcı ya «Kalanları Dil Modeline Sor» ya da «Kalan N Bulguda Kodun Önerisiyle Devam Et» seçer. İstek sürerken geçen süre saniye saniye yazar.
- **Üst şerit.** Bulunulan alt adım da yazar: «02 Değişken Mühendisliği › 02.1 Veri Profili ve Kalite › 02.1.2 Bulgular ve Kararlar».
- Testler: `pencere_test.py` (16), `denetim2_test.py` (42), `ustbar_ui.js` (10).

## 02.1.1 Kontrol Ayarları: «Birikimli olmayan ölçü sınırı»

- `PENCERE_DOGAL_PAY` artık kullanıcının ayarıdır: eşik anahtarı `pencere_dogal`, «Birbirini Tutmayan Kolonlar» altında «Kısa süre uzun süreden büyük» kuralının satırında. Önerilen %25; %5 ile %95 arasında.
- Anlamı: iki kolonun farklı olduğu satırların en az bu kadarında kısa süre büyükse ölçü birikimli sayılmaz, çelişki yazılmaz. Yükseltilirse daha çok kolon çifti yakalanır (oran ve ortalama kolonları da girebilir); düşürülürse satırlarının çoğu bozuk olan gerçek bir toplam kolonu gözden kaçabilir.
- Kural onaylanan değeri kullanır (`_ad_kontrolleri`, `ek["pencere_dogal_sinir"]`); kuralın açıklaması ve atlanan çift sayısının notu da o değeri yazar. Değiştirilirse «Değiştirilen eşikler» notunda görünür.
- Adında ya da kolon kartında oran, pay, ortalama, skor izi olan kolonlar bu ayardan bağımsız olarak kurala girmez.
- Not: ayar eklenmeden önce açılmış bir ayar formu yeni alanı içermez; sayfa yenilenince gelir.
- Testler: `pencere_test.py` (21), `esik_ui.js` (2).

## 02.1.2: «Gösterilecek bulgular» şeridi sabit

- Şerit özet kutusunun içindeydi; sayfa kaydırılınca kutuyla birlikte gidiyordu. Artık kurallar bölümünün doğrudan çocuğu (`pf-suzgec-sabit`) ve kural listesinde aşağı inildikçe kaydırılan alanın en üstünde yapışık kalıyor. Yeri: özet kutusunun hemen altı, kural listesinin hemen üstü (önceden «tek tıkla» satırının üstündeydi).
- Süren isteğin süresi kendi satırında ve baştan yazılıyor (`pf-devam-sure`): her saniye değişen yazı şeridin yüksekliğini değiştirip altındakileri oynatmıyor.
- Testler: `sabit_ui.js` (8), `suzgec_ui.js` (27).

## 02.1.2: kod «Tut» dediyse dil modeline sorulmaz; dar süzgeç; hız; toplam süre sayacı

- **Karar düzeni (kullanıcının kuralı).** Kod sayılara bakıp «Tut» dediyse dil modeli «Çıkar» diyemez: o bulgu dil modeline hiç sorulmaz (`dm_sorulmaz`). Dil modelinin işi kodun «Çıkar» dediklerinde: kolonun anlamı tutmayı gerektiriyor mu?
  - İstisna: «Tahmin Anında Bilinmeyen Bilgi» kuralları (`GORUS_SIZINTI`). Sayılar sızıntıyı göremez; orada «Çıkar» kararını ancak kolonun anlamına bakan verebilir, iki yönde de sorulur.
  - Kodun önerisi sayıya değil varsayılan kurala dayanıyorsa (ölçüm yapılamadı) bulgu yine sorulur.
  - Kartta: satırın dil modeli hücresinde «Dil modeline sorulmadı: kod sayılara bakıp Tut dedi» yazar; özet kutularında ayrı sayılır, «karar alınmadı» sayısına girmez. Önceden verilmiş «kod Tut, dil modeli Çıkar» kararları silinir, kodun önerisi gerekçesiyle geri yazılır.
- **Dar süzgeç.** «Gösterilecek bulgular»a üçüncü seçenek: «Kod Çıkar, dil modeli Tut dedi» (yalnız böyle bulgu varsa görünür). Genel süzgecin alt kümesidir (`pf-yalniz-kurtar`).
- **Hız.**
  - Kodun «Tut» dediği bulgular sorulmadığı için istek sayısı düşer.
  - «0 gerçek bir değer mi» sorusu aynı ölçünün farklı süreli kolonları için tek soruyla sorulur (`aile_anahtari`: adı yalnız süre parçasında, açıklaması yalnız sayılarda ayrışan kolonlar); cevap ailenin bütün kolonlarına yazılır, üye kolonun gerekçesinde hangi kolonla birlikte sorulduğu yazar. Yeniden sorulan kararlar tek tek sorulur.
  - Bu basit soru bir istekte 20'ye kadar sorulur (`PROFIL_GORUS_PARCA_BASIT`); tartılacak kararlar 10'da kalır.
  - Sınır: aynı anda en çok 8 istek gider (`PROFIL_ONERI_PARALEL`); dil modeli servisinin sınırı bilinmeden artırılmadı.
- **Süre sayacı** istekten isteğe sıfırlanmaz; kararlar başlayınca başlar, durunca ya da bitince silinir (`PF_DEVAM.t0`). Soru sayısı görünen bulgu sayısından büyükse nedeni şeritte yazar.
- Testler: `sorulmaz_test.py` (8), `aile_test.py` (10), `kurtar_ui.js` (8), `ustbar_ui.js` (11).

## 02.1.2: sayısal «Tut / Çıkar» kurallarında kararı kod verir (dil modeli yok)

- **Düzen.** Değişmeyen kolonlar, dönemden döneme bozulan, birbirini tutmayan ve Train dışında bozulan kolonlarda (`KARAR_KONTROLLERI`, `GORUS_SIZINTI` dışında) kod sayılara bakarak karar verebilir: «Çıkar» diyorsa çıkar, «Tut» diyorsa kalır. Bu bulgular dil modeline sorulmaz (`SAYISAL_KURALDA_DM = False`, `dm_sorulmaz`).
- **Dil modeli nerede kaldı.** Kodun sayıyla cevaplayamadığı sorularda: kolon tahmin anında biliniyor mu (sızıntı), -1 / 9999 ya da 0 gerçek değer mi, eksi ya da aşırı değer bu kolonda olabilir mi, aynı kolonlardan hangisi kalsın, kullanılamayan kolondan nasıl yararlanılsın, satır kuralları.
- Kodun önerisi sayıya değil varsayılan kurala dayanıyorsa (ölçüm yapılamadı) bulgu yine dil modeline sorulur.
- **Kart.** Sayısal kuralın tablosunda «Dil Modelinin Kararı» sütunu çizilmez; kuralın başında «Bu kuralda kararı kod sayılara bakarak verir» yazar; kodun kararı seçili gelir, satırda değiştirilebilir. Bu bulgular «karar alınmadı / sırada» sayılmaz, kart onları beklemez.
- Önceki düzende bu kurallarda verilmiş dil modeli kararları silinir; kodun kararı gerekçesiyle geri yazılır.
- `SAYISAL_KURALDA_DM = True` ara düzeni geri getirir (dil modeli kodun «Çıkar» dediğinde «Tut» diyebilir); o düzenin denetimi (`karar_denetle`: kanıt, kardeş, atıf, kopya, gidiş) ve «Kod Çıkar, dil modeli Tut dedi» süzgeci kodda durur. Süzgeç yalnız böyle bulgu varsa görünür (varsayılanda yalnız sızıntı kurallarında çıkabilir).
- Bedel: nadir ama anlamca önemli bir kolonu (ör. birkaç satırda dolu bir bayrak) kod «Çıkar» derse kimse kurtarmaz.
- Testler: `kodver_test.py` (9), `kodver_ui.js` (7). Ortak test kurulumu (`kur.py`) ara düzeni açık tutar; öteki testler o düzeni sınar.

## 02.1: seyrek özel kod dil modeline sorulur; sayısal kuralda «Kodun kararı uygulanır»

- **Seyrek özel kod** (`profil_ek.kolon_kontrolleri`, `SEYREK_KOD_EN_AZ`, `SEYREK_EK_DEGERLER`): boş hücresi olmayan kolonda, payı Kontrol Ayarları'ndaki sınırın altında kalan ama öteki değerlerden kopuk «bilgi yok» sayısı (yaş kolonunda 3 satırda 999 gibi) artık «Boş Yerine Sayı Yazılmış» bulgusu olur (`seyrek: True`). En az 2 satırda yazmalı; bu yolda 99 ve 999 da adaydır (sık aramada değil).
  - Kod «olduğu gibi bırak» der (az satırla sayılardan anlaşılamaz); kararı kolonun anlamına bakan dil modeli verir. Seçenekler: boş say / bırak (ayrı 1/0 kolonu yok).
  - O değer aşırı değer hesabına girmez (aynı değer iki kuralda yazılmaz). Önceden bu tür bir değer ancak «Aşırı Değerler»e takılırsa görülüyordu ve önerilen düzeltme kırpmaktı; doğrusu boş saymaktır.
  - Boş hücresi de olan kolon eskisi gibi «Hem Boş Hücre Hem Sayı» kuralındadır.
- **Etiket.** Sayısal «Tut / Çıkar» kurallarında kartta ve Kontrol Ayarları formunda «Kararınıza bırakılır» yerine «Kodun kararı uygulanır; değiştirebilirsiniz» yazar (`NE_OLACAK_KOD`). Sızıntı kurallarında «Kararınıza bırakılır» kalır.
- `PROFIL_KAPSAM_SURUMU` 16: eski profil «eski» sayılır; 02.1.2'ye dönünce yeniden çıkar. Alınmış dil modeli kararları korunur, yalnız yeni bulgular sorulur.
- Testler: `kodver_test.py` (15).

## Büyük veri (02.1 ve 02.2): analiz Train örneğinde, uygulama bütün satırlarda; 02.2 ölçümünde ara kayıt

- **İlke.** Analiz örnekte, uygulama bütün satırlarda. Train satırı `ornek.ANALIZ_SATIR_EN_COK`'u (300.000) geçmiyorsa örnek alınmaz, hiçbir şey değişmez.
- **Örnek** (`fe_agent/ornek.py`, `analiz_ornegi`): hedefin her sınıfından oransal; az görülen sınıf en az `ANALIZ_SINIF_EN_AZ` (20.000) satırla (o kadar yoksa hepsi); dönem kolonu varsa her sınıfın içinde dönem payları korunur; sabit tohum (her çalıştırmada aynı satırlar). Hedefte 20'den çok farklı değer varsa düz rastgele.
  - Az görülen sınıf korununca sınıf oranı örnekte değişir. C-value ve IV bundan etkilenmez (sıralamaya ve sınıf içi dağılıma bakarlar); hedef oranı gösterimi tablonun tamamından hesaplanır.
- **02.1** (`profil_hesapla`): kolon kontrolleri (temel, ek, ad kontrolleri, kodun önerileri) örnekte. Tablonun tamamında kalanlar: Tekrar Eden Satır, Setlerde Ortak Kayıt, hedef dağılımı, aynı içerikli kolon grupları, çözüm önerileri. Train Dışında Bozulan Kolonlar ve Train dışında görülen değer sorunları: Train örneği ile her setin kendi örneği.
  - Örnek varken Train'in tam kopyası çıkarılmaz (yalnız örnek satırları alınır).
  - Kartın başında mavi not: kaç satırlık örnek, Train kaç satır, bulgulardaki sayıların örneğe göre olduğu (`profil_kapsam.ornek`, kartta `kapsam.ornek_notu`).
- **02.2** (`geleneksel.oneri_isi_baslat`, `veri_getir` / `setler_getir`): işin bütün ölçümleri (kendi kaynağına göre, birlikte ölçüm, çift arama, nesiller, evrimsel arama) Train örneğinde; sağlamlık için öteki setler de kendi örneklerine iner. Üretim (`uygula`) örneği kullanmaz.
  - İş durumu `ornek`, `ornek_bakildi`; kartta ve bekleme kartında mavi not (`ornek_notu`, metin sunucudan: `ornek.ornek_metni`).
- **Ara kayıt** (`katki_olc(..., ara_kayit=)`, `akis_faz03._AraKayit`, dosya: çalışma klasöründe `olcum_ara_kayit.json`): ölçülen her grup birikir, en çok `ARA_KAYIT_SN` (60) saniyede bir yazılır. Sunucu işin ortasında yeniden başlarsa sonraki iş yalnız ölçülmemiş grupları ölçer. Kaydın geçerliliğini (imza, sürüm, sınır) `katki_eksik` sınar; okunamaz ya da yazılamazsa iş durmaz.
  - Birlikte ölçümün damgası ara kayıtta yoktur: kesintiden sonra birlikte ölçüm yeniden yapılır.
- **Çözülmeyen** (bu ortamda denenemez, canlıda ilk deneme gerekir):
  - Tablo hâlâ belleğe TAM okunur (`akis_durum._df_oku`: `get_dataframe()`, ayrıca önbellekten her okumada kopya). Örnek süreyi sınırlar, belleği sınırlamaz. 20 milyon satır × 1.000-5.000 kolon belleğe sığmaz: örneğin KAYNAKTAN okunması ve düzeltmelerin / üretimin parça parça ya da Spark recipe'iyle uygulanması gerekir (Faz 01'de recipe altyapısı var: `spark_is.ISLER`).
  - Ölçümün çekirdeklere dağıtılması yapılmadı.
  - Kalan adayların ikinci bağımsız örnekte doğrulanması yapılmadı.
- Testler: `ornek_test.py` (38), `ornek_ui.js` (10).

## 02.2: model sınamalarında Gini, KS, ortalama isabet, yakalama, lift, yanlış alarm; grafik dilimine basınca kolon listesi

- **Neden.** Model sınamaları yalnız C-value gösteriyordu. Olay oranı düşükken C-value listenin üst kısmındaki (işlem yapılan dilim) farkı göstermez.
- **Ölçütler** (`geleneksel._olcutler`, `_yakalama`, `_ks`, `_ort_isabet`; `YAKALAMA_DILIMLERI` = ilk %1, %5, %10, %20). Sayılar modelin kurulmadığı kattaki puanlardan (iki kat; dilim sayımları toplanır, KS ve ortalama isabet katların ortalaması):
  - Gini = 2 × C-value − 1. Aynı bilgi; modelleri aynı sıraya dizer. Yalnız ölçek değişir (ekranda hesaplanır, sunucu C-value saklar).
  - KS: olay olan ve olmayan satırların puan dağılımları arasındaki en büyük fark.
  - Ortalama isabet (PR-AUC): listenin üstüne bakar; yakalamayı ve araya karışan yanlışı tek sayıda ölçer. Dilim seçmek gerekmez.
  - Dilim ölçütleri (en yüksek puanlı ilk %D): yakalama = dilimdeki olay / bütün olaylar; lift = dilimdeki olay oranı / genel olay oranı; yanlış alarm = 1 doğru yakalamaya karşı kaç yanlış.
  - Dilim sabitken yakalama, lift ve yanlış alarm AYNI sayımdan (dilimdeki olay sayısı) gelir: biri iyileşirse üçü de iyileşir. Farklı bilgi: başka dilim, Gini, KS, ortalama isabet.
  - Sınırdaki eşit puanlı satırlar oransal sayılır (sıralamanın keyfiliği sonuca girmez).
- **Nerede.** `birlikte_bilgi`: `taban_m`, `son_m`; ayar satırlarında `m0` / `m1`; rastgele orman, öteki aileler, karma model `m0` / `m1`; yön kısıtlı ağaç `m`. Biçim: `{olay, satir, ks, pr, d: {"10": [alarm, doğru]}}`. `BIRLIKTE_SURUM` 7: birlikte ölçüm bir sonraki açılışta yeniden yapılır (sayılar eski ölçümde yok).
- **Ekran.** «Model sınamaları» tablosu: Gini, KS, Ortalama İsabet, Yakalama, Lift, Yanlış Alarm; hücre «ham kolonlarla → yeni bilgi verenler eklenince»; iyileşen yeşil, kötüleşen sarı. Dilim tablonun üstündeki düğmelerden seçilir (`GL_SINAMA_DILIM`). Eski ölçümde yalnız Gini sütunu çizilir. Özet satırları, evrimsel arama metni ve nesiller tablosu da Gini yazar.
- **Değişmeyen (bilinçli).** Kolonun «yeni bilgi veriyor» kararı, ayar seçimi ve evrimsel aramanın ölçüsü hâlâ sıralama gücüdür (C-value; Gini ile aynı sıralama). Yeni ölçütler gösterimdir. Kolon ayrıntılarındaki ve yardım metinlerindeki «C-value» ifadeleri de duruyor.
- **Dilime basınca kolon listesi** (`akis_faz03.geleneksel_dilim_kolonlari`, uç `/geleneksel_dilim_kolonlari`, ekranda `dilimPaneli`): «ağaç modelinde», «doğrusal modelde» ve «sağlamlık» grafiklerinde bir dilime (çubukta ya da lejantta) basınca o dilimdeki üretilmiş kolonlar listelenir: kolon, kolon grubu, dönüşüm, tanım, ölçüm. Aynı dilime yeniden basınca ya da «Kapat» ile kapanır.
  - Kolon ölçümleri çalışma klasöründeki `geleneksel_kolonlar.json`'dan okunur; yalnız 1. neslin grupları (grafiklerin saydığı adaylar). Dilim koşulları `DILIM_GRAFIKLERI`'nde (`bk`, `lk`, `kr`, `sz`).
  - Liste uzun olabilir: en çok `DILIM_SATIR_EN_COK` (300) satır gelir; arama sunucuda yapılır.
- Testler: `olcut_test.py` (20), `dilim_ui.js` (25); `h2o_ui.js`, `saglam_ui.js` yeni biçime göre güncellendi.

## 01.1: «Kaynak Tablolar» sayfası (1. bölüm: tablolar, kolon açıklamaları, kaynak özeti, rol)

- **Neden.** Baz tablo birden çok kaynak tablodan kurulacaksa iş doğrusal bir sohbet kartına sığmıyor (tablo eklenir, açıklamalar düzeltilir, özet beklenir, geri dönülür). «Kaynak Tablolar Mevcut» seçilince tablolar artık AYRI BİR SAYFADA toplanır. Kaynak tablolar her çalışmada farklıdır; sayfa belirli tablolara göre değil, eklenen tabloya göre çalışır.
- **Akış.** `ham_veri` adımının formu `tip: "kaynak_sayfa"` gelir; ön yüz (`kaynakSayfaKartiEkle`, `kaynakSayfasiAc`) sohbete küçük bir kart koyar ve sayfayı açar.
  - **Sayfa yalnız sohbet kutusunu kaplar** (başlangıç seçiminin durduğu alan): `#sohbet-alani` ızgarasında sohbetin hücresine oturur. Sol bar, üstteki iş akışı barı ve İş Akışı bölmesi görünür kalır; bölme açılıp kapanınca sayfa ona göre daralır / genişler. Bütün ekranı kaplamaz.
  - Sayfa açıkken akış başka yoldan değişirse (iş akışından geri dönüş) sayfa kapanır (`yanitUygula`). Geçmişten çizilen (kilitli) kartta sayfa açılmaz.
  - **Gizle** (sağ üst; eski adı «Kapat»): sayfa YALNIZ GİZLENİR; başlangıç seçimine dönülmez, hiçbir şey geri alınmaz. Alttaki akış görünür; karttaki «Kaynak Tablolar Sayfasını Aç» sayfayı bıraktığı gibi (açık sekme, yazılanlar) geri getirir. Baz tabloyla devam edilecekse «Başlangıç Seçimi» adımındaki «Geri Dön»e basılır; akış o adıma döner ve sayfa o zaman kalkar. Adım bağlantıları (Tasarım Tahtası'ndaki «Çalışmadan Çiz» kutuları, notun «Adıma Git»i): hedef «Kaynak Tablolar» ise sayfa açılır, başka bir adımsa sayfa gizlenip o adıma gidilir (`ntAdimaGit`).
  - **Tek adım.** «Kaynak Tablolar Mevcut» akışında ayrı «Kaynak Sözlükleri» ve «Birleştirme Planı» adımları YOKTUR (`FAZ01_ADIMLARI["B"]`: `mod`, `ham_veri`, `tanimlar`, ...). Veri toplama, sözlük ve birleştirme yalnız bu sayfadadır; adım, baz tablo sayfada kurulunca biter (`durum["kaynak_sayfa_bitti"]`).
  - **Şu an tamamlanamaz.** Baz tabloyu kuran bölümler (gözlem aralığı, birleştirme, hedef, önizleme) sayfaya eklenene kadar «Baz Tabloyu Oluştur» kapalıdır; eski birleştirme yoluna (dil modelinin tek seferlik planı, pandas) GEÇİLMEZ. Tablo listesi mesajı (`tablolar: ...`) adımı tamamlamaz.
  - Kayıtlı çalışmalar: eski Kaynak Tablolar / Kaynak Sözlükleri / Birleştirme Planı adımında duran çalışma Kaynak Tablolar sayfasında yeniden açılır; sonraki adımlardaki çalışma aynı adımda kalır (`akis_durum.SIRA_SURUMU` 17).
  - Eski «D» başlangıcı (kapalı) eski formunda kalır.
- **Sunucu:** `fe_agent/kaynak_sayfa.py`, tek uç `/kaynak_islem` (işlemler: durum, tablo_ekle, tablo_cikar, sozluk_sec, aciklama_yaz, ozet, oneri, rol, kolonlar). Kullanıcıya söylenecek hata (`AdimHatasi`) `{tamam: False, hata}` olarak döner.
  - Taslak çalışmanın klasöründe `kaynak_sayfa.json`; tablo başına tam profil `kaynak_profil_<ad>.json`. Oturum dosyasına yazılmaz.
- **Kolon açıklamaları** (tablo başına): tablonun ayrı sözlük verisi seçilebilir (açıklamalar oradan dolar); her açıklama elle yazılıp düzeltilebilir; açıklaması olmayanları dil modeli yazar («Eksikleri Dil Modeli Yazsın»).
  - Öncelik: elle > sözlük > dil modeli. Düşük öncelikli kaynak yükseğin üstüne yazmaz. Elle yazılan silinirse sözlükteki tanım geri gelir.
  - Kaynak her satırda görünür: Sözlük mavi, Elle yeşil, Dil modeli sarı, açıklama yok gri.
  - Dil modeline kolon adı ve türetilmiş özet gider (`sozluk.profil_cikar_profilden`: kimlik benzeri kolonların örnek değerleri gitmez); özet çıkarılmadıysa yalnız kolon adı. Bağlam: tablonun mevcut açıklamaları ve onaylı tanım hafızası.
  - Sayfadaki açıklamalar baz sözlük kurulurken kullanılır (`kaynak_sozlugunden_kur`: sayfadaki metin, sözlük verisindeki metnin önüne geçer).
- **Kaynak özeti:** satır, kolon, birebir tekrar eden satır, her satırda farklı kolonlar, yalnız 0 ve 1 alan kolonlar, dönem kolonları, tarih kolonları ve aralıkları. Tablonun TAMAMINDAN, mevcut profil işiyle (boyuta göre Spark ya da pandas: `motor.sec`). İş arka planda çalışır, sayfa 3 saniyede bir yoklar; özet işleri SIRAYLA çalışır (profil işi aynı anda tek çalışabilir).
  - Anahtar adayı: her satırda farklı VE tam sayı ya da metin. Ondalıklı ölçü (tutar) ve zaman damgası her satırda farklı olsa da anahtar sayılmaz.
- **Rol:** iskelet (0/1 kolon var), boyut (anahtar başına tek satır), işlem (tek başına tekil kolon yok, zaman kolonu var). Kod özetten önerir, gerekçesini yazar; kullanıcı değiştirebilir, seçimi özet yenilense de kalır.
  - Sınır: bileşik anahtarın (kimlik + dönem) tekilliği bu özetle ölçülmez; birleştirme bölümünde ölçülecek.
- **Bilinen sınırlar.** Özet, tam profil işidir: çok büyük tabloda uzun sürer (daha hafif bir kaynak özeti işi yazılabilir). Spark yolu bu ortamda denenemedi; testler pandas motoruyla.
- Testler: `kaynak_test.py` (56), `kaynak_ui.js` (38).

## Veri seti listesi: erişilen proje listeden düşmesin; Kaynak Tablolar sayfasında arama

- **Hata.** Kullanıcının GRUP üzerinden erişebildiği bir projenin veri setleri listede çıkmıyordu. Neden: kullanıcının grupları yalnız yönetici API'siyle (`get_user`) okunuyordu; webapp kimliği yönetici değilse gruplar bilinmiyor, proje izinlerinde yalnız grup satırı varsa `_okuyabilir_mi` «yetkisi yok» diyor ve proje atlanıyordu.
- **Düzeltme** (`backend.py`):
  - Görüntüleyen kişi webapp'in kendi kimliğiyse (`_backend_kullanici_mi`) yetki sorgusu yapılmaz: API'nin listelediği her şey zaten o kişinin yetkisiyle listelenir.
  - Gruplar önce tarayıcı başlıklarından okunur (`_tarayici_gruplari`; yönetici yetkisi gerektirmez), olmazsa yönetici API'sinden.
  - Gruplar hiç bilinmiyorsa ve projeyi bir grup okuyabiliyorsa sonuç «belirsiz»dir (liste denenir; erişim yoksa Dataiku reddeder), «yetkisi yok» değil.
  - Yazma yetkisi (`writeProjectContent`) okumayı kapsar.
  - Önbellekten dönen cevap da listelenemeyen projeleri taşır (`_dataset_tani`).
- **Kaynak Tablolar sayfası:**
  - Açılır liste AŞAĞI açılır (`comboYap` seçeneği `asagi: true`); yukarı açılınca sayfanın üst kenarında kesiliyordu. Sohbet kartlarındaki listeler eskisi gibi yukarı açılır.
  - Listede olmayan ad `PROJE.TABLO` biçiminde elle yazılıp eklenebilir; erişimi sunucu eklerken sınar, erişilemiyorsa nedeni kırmızı kutuda yazar.
  - Arama kutusunun altında liste bilgisi: kaç veri seti listelendi, kaç başka proje, listelenemeyen projeler; «Listeyi Yenile» sunucudaki önbelleği atlar (`datasetleriYukle(true)`).
- Bilinen sınır: başka projedeki bir tablonun özeti Spark recipe'iyle çıkarılacaksa Dataiku o veri setinin webapp'in projesine açılmış (exposed) olmasını isteyebilir; iş hata verirse nedeni tablonun kartında yazar.
- Testler: `yetki_test.py` (7), `kaynak_ui.js` (43).

## Spark işleri: bölümlü (partitioned) girdi

- **Hata (canlıda görüldü).** Kaynak tablo bölümlüyse profil işi başlamıyordu: «for partitioned source ..., don't have enough dependency information to compute required partitions». Neden: recipe'in girdisi bölüm bağımlılığı olmadan (`deps: []`) yazılıyordu.
- **Düzeltme** (`spark_is._girdi_ogeleri`, `_bolum_boyutlari`): girdi veri seti bölümlüyse recipe'e her çıktı ve her bölüm boyutu için «mevcut bütün bölümler» bağımlılığı yazılır (`{"out", "func": "all_available", "idim"}`); iş tablonun tamamına bakar. Bölümsüz girdide hiçbir şey değişmez. Girdi aynı kalsa da bağımlılık eksikse recipe yeniden kaydedilir.
- **Denenmedi.** Bağımlılığın yazım biçimi bu ortamda Dataiku'ya karşı sınanamadı; canlıda ilk denemede aynı hata sürerse recipe'in ham tanımındaki (`get_recipe_raw_definition`) girdi bölümüne bakılmalı.
- Testler: `bolum_test.py` (7).

## 01.2 Kaynak Tablolar: «Özeti Çıkar» kalktı, tablo eklenince ilk 20 satır

- **Neden.** «Özeti Çıkar» tablonun TAMAMINI tarayan tam profil işiydi (her kolonun kesin sayıları); büyük kaynak tablolarda çok uzun sürüyordu ve kullanıcının istediği şey o değildi: tabloyu görmek.
- **Şimdi.** Tablo eklenince İLK 20 SATIRI gösterilir (`kaynak_sayfa.tablo_ekle`, `onizleme`; `_df_oku(ad, limit=20)`). Tablo baştan sona okunmaz. Satırlar taslağa YAZILMAZ; sayfa yeniden açılınca her tablo için yeniden istenir (`islem: "onizleme"`). Geniş tablo kendi kutusunda yatay kayar; okunamazsa nedeni tablonun kartında yazar («Yeniden Dene»).
- **Kalkanlar:** özet işi, iş kuyruğu, tablonun rolü (iskelet / boyut / işlem) ve kodun rol önerisi. Rol ve anahtar tekilliği birleştirme bölümünde, yalnız ilgili kolonlar sayılarak ölçülecek (tam profil değil).
- **Kolon tipleri** veri setinin şemasından (tablo okunmaz); şema okunamazsa ilk satırların tipinden.
- **Dil modeli açıklamaları:** (güncel: ilk 10.000 satır ve kolon özeti; aşağıdaki «Kolon Özeti» bölümüne bakın) girdi kolon adı ve tablonun ilk 200 satırından TÜRETİLMİŞ özet (`sozluk.profil_cikar`: tip, boş oranı, örnek; kimlik benzeri ve kişisel veri kolonlarının örnekleri gitmez). Sınır: ilk satırlar rastgele örnek değildir (çoğunlukla en eski kayıtlar); ilk dönemlerde boş olan kolon boş görünür.
- Yukarıdaki bölümlerde geçen «kaynak özeti» ve «rol» anlatımı bu bölümle geçersizdir.
- Testler: `kaynak_test.py` (55), `kaynak_ui.js` (44).

## 01.2 Kaynak Tablolar: sekmeli düzen (her tablo ayrı, sonda «Birleştirme»)

- **Neden.** Tablolar alt alta tek uzun sayfada duruyordu: üç tablo eklenince düzenlemek zorlaşıyor, dil modelinin yazdığı açıklamalar da «Açıklamaları Göster ve Düzenle»ye basılmadan görünmüyordu.
- **Sekmeler** (`kaynakSayfasiAc`: `sekmeBar`, `secili`): her tablo AYRI sekmede; yalnız seçili tablonun kartı görünür. Sekmede kısa ad ve «açıklaması olan / kolon» sayacı; tam ad kartın başında ve ipucunda. Yeni eklenen tablo kendi sekmesinde açılır; tablo çıkarılınca sekmesi de kalkar. Çubuk sayfa kayarken üstte kalır.
- **«Birleştirme» sekmesi** en sonda: bütün tablolar tek listede (tablo, kolon, açıklaması olan kolon, «Tabloyu Aç»), sıradaki bölümlerin notu ve «Baz Tabloyu Oluştur» (birleştirme bölümleri eklenene kadar kapalı). Sayfanın altındaki sabit şerit kalktı; içeriği bu sekmeye taşındı.
- **Kolon açıklamaları sekmede doğrudan açık** (ayrı «göster» düğmesi yok): kolonlar sekme ilk açıldığında istenir. Dil modeli işi bitince yazdıkları tıklamadan görünür ve satırında düzenlenir (düzeltilen satırın kaynağı «Elle» olur).
- Testler: `kaynak_ui.js` (51).

## Kaynak Tablolar: sekme etiketi ve kolon tipleri

- Tablo sekmesinde «açıklaması olan / toplam» sayacı kalktı. Açıklaması eksik kolon varsa sekmede sarı «N eksik» yazar; hepsi tamamsa etiket görünmez. Ayrıntı sekmenin ipucunda ve «Kolon Açıklamaları» başlığında durur.
- Tipleri kaydedilmeden önce eklenmiş tabloda «Tip» sütunu boş geliyordu. Kolonlar ilk istendiğinde tipler veri setinin şemasından (okunamazsa ilk satırlardan) bulunur ve taslağa bir kez yazılır.

## Kaynak Tablolar: veritabanı sunucusundaki tablolar

- Dataiku'da veri seti olarak tanımlı olmayan, veritabanı sunucusundaki tablolar (ŞEMA.TABLO) da eklenebilir: `fe_agent/sunucu_tablo.py`.
- **Ekleme:** kutuya ŞEMA.TABLO yazıp «Tabloyu Ekle». Ad bir Dataiku veri seti değilse bilinen veritabanı bağlantılarında sırayla denenir; okunabildiği ilk bağlantıyla eklenir. Hiçbirinde okunamazsa veritabanının verdiği neden bağlantı bağlantı yazılır.
- **Arama:** «Sunucuda Ara», kutudaki metni (en az 3 harf; ŞEMA.PARÇA ya da ŞEMA. da olur) veritabanının kendi kataloğunda arar (Oracle: ALL_TABLES ve ALL_VIEWS; diğerleri: INFORMATION_SCHEMA.TABLES). En çok 200 sonuç; satır başına «Ekle».
- **Okuma:** `dataiku.SQLExecutor2` ile, yalnız SELECT. İlk 20 satır (kolon özeti ve dil modeli açıklamaları için ilk 10.000 satır) çekilir; tablo baştan sona okunmaz. Sunucuya hiçbir şey yazılmaz, akışta veri seti ya da reçete oluşturulmaz.
- **Bağlantılar:** kullanıcıdan istenmez; erişilen projelerdeki SQL veri setlerinin tanımından ve (sürüm destekliyorsa) Dataiku'nun bağlantı adları listesinden toplanır.
- **Yetki:** sorgular webapp arka ucunun kimliğiyle ve bağlantının veritabanı hesabıyla çalışır; webapp'i açabilen herkes bu yolla o hesabın gördüğü tabloları okuyabilir.
- **Ad:** taslakta `sql:<bağlantı>:<ŞEMA>.<TABLO>`; ekranda ŞEMA.TABLO ve «Sunucu tablosu, bağlantı: …» görünür.
- **Güvenlik:** SQL'e giren şema ve tablo adı yalnız harf, rakam, `_ $ #` içerebilir; arama metni aynı kümeye indirgenir.
- **Sınır:** tablonun sözlük verisi hâlâ yalnız Dataiku veri seti olabilir. Birleştirme bölümleri kurulurken sunucu tabloları veritabanında (SQL ile) birleştirilecek; o kısım henüz yok.

## Kaynak Tablolar: açılır listede sunucu tabloları, tablo çıkarma, kolon özeti

- **Açılır listede sunucu tabloları:** «Kaynak Tablo Ara» kutusuna en az 3 harf yazılıp durulunca (450 ms) ad veritabanı sunucusunda da aranır; bulunan tablolar aynı açılır listede, veri setlerinin altında «sunucu · bağlantı» notuyla çıkar. Seçilen tablo kendi adıyla (bağlantısı belli) eklenir. `comboYap` seçenekleri: `ek`, `ekBilgi`, `ekGecerli`; dönen nesnede `tazele()`.
- **Tablo çıkarma:** her tablo sekmesinin ucunda «×» (basıldığı anda çıkarır; ayrıca sorulmaz); «Birleştirme» listesinde satır başına «Çıkar»; kart başlığındaki «Tabloyu Çıkar» duruyor.
- **Kolon Özeti** (`kaynak_sayfa.ozet_hesapla`): her kolonun boş oranı, tekil değer sayısı; sayısalda en küçük, %1, %5, medyan, ortalama, %95, %99, en büyük; tarihte en küçük ve en büyük; metinde en sık 3 değer ve payı.
  - Tablonun **ilk 10.000 satırından** hesaplanır (`OZET_SATIR`); tablonun tamamı değil, rastgele örnek de değil. Bölüm başlığında kaç satırdan hesaplandığı yazar.
  - Tablo eklenince arka planda kendiliğinden hesaplanır, taslağa (`kaynak_sayfa.json`, tablo başına `ozet`) yazılır; «Yeniden Hesapla» ile yinelenir. Özeti olmayan (önceki sürümde eklenmiş) tabloda sekme açılınca bir kez kendiliğinden istenir.
  - Metin olarak duran rakamlar (kod gibi) sayıya çevrilmez. Kimlik benzeri, kişisel veri ya da uzun metin olabilecek kolonun değerleri (en sık değerler) taslağa yazılmaz (`sozluk._ornek_guvenli_mi`).
  - İşlem: `/kaynak_islem` `ozet`; `alan` tablo başına `ozet` ({satir, zaman}) ve `ozet_is`; `kolonlar` satır başına `ozet`.
- **Dil modeli:** açıklama yazarken artık ilk 10.000 satırın türetilmiş özetini görür; sayısal kolonun dağılımı kolon özetinden gider (min, %1, %5, medyan, ortalama, %95, %99, maks). Sayıları kod hesaplar; kimlik benzeri ve kişisel veri kolonlarının değerleri yine gitmez.

## Kaynak Tablolar: sadeleştirme

- Sekmedeki «×» basıldığı anda tabloyu çıkarır; ayrıca sorulmaz.
- Arama kutusunun altındaki açıklama yazısı («… veri seti listelendi …») kaldırıldı. «Listeyi Yenile» düğmesi «Sunucuda Ara»nın yanına taşındı.

## Kaynak Tablolar: sunucu tabloları yazdıkça bulunur, bağlantı hataları gösterilmez

- **Tablo listesi bir kez okunur** (`sunucu_tablo.katalog_hazirla`): sayfa açılınca her kullanılabilir bağlantının tablo ve görünüm adları tek sorguyla (Oracle: ALL_OBJECTS, sistem şemaları hariç) arka planda, sırayla okunur; bellekte ve çalışma klasöründe (`_sunucu_tablo_listesi.json`) tutulur. 12 saat sonra ya da «Listeyi Yenile» ile tazelenir.
- **Yazarken arama bellekten:** şema yazılmasa da sonuç anında gelir (adı yazılanla başlayan ve kısa olan önce). Liste hazır değilken yazarken sunucu sorgulanmaz; açılır listede «tablo listesi hazırlanıyor» yazar ve hazır olunca sonuç kendiliğinden gelir. Şema yazıldıysa ya da «Sunucuda Ara»ya basıldıysa katalog doğrudan sorgulanır.
- **Kullanılamayan bağlantı** (sorgu izni yok / bağlantı tanımlı değil) hata olarak gösterilmez; sessizce atlanır ve 1 saat yeniden denenmez. Hata yalnız hiçbir bağlantıda aranamadıysa, tek satır yazar.
- **Aynı ŞEMA.TABLO birden çok bağlantıdan görünüyorsa bir kez listelenir**; önce bu projenin veri setlerinin kullandığı bağlantılar denenir.

## Kaynak Tablolar: kolon özeti 100.000 satırdan, özet tablosunda çakışma düzeltmesi

- **Kolon özeti ilk 100.000 satırdan** hesaplanır (`OZET_SATIR`; önceden 10.000). Bu büyük okuma bellekte tutulmaz (`_satir_oku(..., onbellek=False)`). Başka satır sayısıyla hesaplanmış kayıtlı özet `eski` işaretlenir ve sekme açılınca bir kez kendiliğinden yeniden hesaplanır.
- **Dil modeli:** kolon profili (tip, örnek güvenliği) için ilk 10.000 satırı okur (`ONERI_SATIR`); sayısal kolonun dağılımı kayıtlı kolon özetinden (100.000 satır) gider.
- **Özet tablosunda kolonlar birbirine giriyordu:** kaldırılan eski «Özeti Çıkar» özelliğinden kalan aynı adlı stil kuralları (sabit kolon genişliği) yeni tabloyu eziyordu; silindi. Tablo içeriği kadar genişler, kendi kutusunda yatay kayar; kolon adı kayarken yerinde kalır.

## Dil modeli açıklamaları: değere anlam yakıştırma yasağı

- **Sorun:** dil modeli dağılımdaki en sık / medyan değere anlam uyduruyordu («… kodu; 120: varsayılan.», «…; nan: bilinmiyor.»).
- **İstem** (`llm._ACIKLAMA_KURALLARI`, bütün açıklama yazdıran adımlarda geçerli): bir değerin anlamı yalnız 0 / 1 bayrağında, değerin kendisi anlamını söyleyen bir etiketse ya da kısaltma / onaylı / örnek tanımlarda geçiyorsa yazılır. Dağılımdaki hiçbir sayı tanıma taşınmaz; «varsayılan», «bilinmiyor», «tanımsız», «diğer» yakıştırması yasak. Kod kolonunun kalıbı artık «[Nitelik] kodu.».
- **Boş hücreler** dil modeline «nan» diye değer olarak gitmiyor (`sozluk.profil_cikar`: sayımdan önce boşlar atılır).
- **«Dil Modeli Yeniden Yazsın»** (Kaynak Tablolar, tablo sekmesi): dil modelinin daha önce yazdıkları silinip yeniden yazdırılır; elle yazılanlara ve sözlükten gelenlere dokunulmaz (`/kaynak_islem` `oneri` + `yeniden`).
- **Sunucu tablosunda tip:** şema olmadığı için ilk 20 satırdan tahmin ediliyordu (ilk satırları boş metin kolonu «ondalıklı» görünüyordu). Kolon özeti gelince tip oradan düzelir (metin / tarih / tam sayı / ondalıklı).

## Kaynak Tablolar, Birleştirme 1. bölüm: iskelet, gözlem aralığı ve hedef

- **Ne:** «Birleştirme» sekmesinde, tablo listesinin altında. İskelet, baz tablonun satırlarını belirleyen tablodur (her satırı bir gözlem; ör. müşteri ve referans tarihi). Kod: `fe_agent/iskelet.py`, arayüz `iskeletCiz` (`webapp/app.js`).
- **Seçilenler:** iskelet tablosu, anahtar kolon(lar) (en çok 6), gözlem tarihi kolonu, tarih biçimi (Tarih / YYYYAA sayısı / YYYYAAGG sayısı; boş bırakılırsa kolon özetinden bulunur), gözlem başlangıcı ve bitişi (ikisi de dahil; boş = sınırsız), hazır hedef kolonu (iskelet tablosunda) ya da «sonra kurulacak».
- **Dil Modeli Önersin:** tablo ve kolon adlarına, tiplerine, tekilliğine, boş oranına ve açıklamalarına bakarak öneri verir (ham değer gitmez). Öneri kaydedilmez; formu doldurur. Önerilen adlar kodla doğrulanır (uydurma ad atılır).
- **Kaydet ve Denetle:** plan taslağa (`kaynak_sayfa.json` → `iskelet`) yazılır ve denetim arka planda çalışır (`iskelet_denetim`). Bütün sayılar kodla hesaplanır:
  - satır, tekil anahtar, aynı anahtar ve tarihle tekrar eden satır, anahtarı / tarihi boş satır, en küçük / en büyük tarih,
  - hedef seçildiyse: olay, olay olmayan, olay oranı, hedefi boş, 0 / 1 dışı,
  - ay ay satır ve olay.
- **Nerede hesaplanır:**
  - Sunucu tablosu: veritabanında, tablonun tamamından, dört SELECT ile (toplamlar veritabanında; satır çekilmez).
  - Dataiku veri seti: yalnız gereken kolonlar, ilk 1.000.000 satır (`DENETIM_SATIR`) okunur. Tablo daha kısaysa sonuç tamdır; değilse ekranda sarı notla «tablonun tamamı değil» yazar.
  - İki yol aynı sonucu verir (`denetle_sql` / `denetle_pandas`; test sqlite ile karşılaştırır).
- **Renkler:** gözlem aralığında satır yok, hedefte 0 / 1 dışı değer, hiç olay yok = kırmızı; tekrar eden satır, boş anahtar / tarih / hedef, tablonun tamamı okunmadı, seçim değişti = sarı; sorun yok = yeşil; dil modelinin önerisi = mavi.
- **İşlemler** (`/kaynak_islem`): `iskelet_kaydet` (plan + denetim), `iskelet_denetle`, `iskelet_oner`. `alan.iskelet`: `plan`, `denetim` (+ `guncel`), `is`, `bicimler`, `denetim_satir`.
- **Sınırlar:** bu bölüm baz tabloyu oluşturmaz; «Baz Tabloyu Oluştur» kapalı. İskelet şimdilik seçilen tablonun satırlarıdır (müşteri × ay sonu gibi çoğaltarak kurma yok). Hazır hedef yalnız iskelet tablosundaki kolon olabilir; başka tablodaki hedef ve olay tablosundan kurma sonraki bölümlerde. Metin olarak tutulan tarih kolonu desteklenmiyor.

## Kaynak Tablolar: sözlük dosyası (klasördeki Excel / CSV) ve dil modelinin sözlük önerileri

- **Sözlük artık dosya da olabilir:** «Bu Tablonun Sözlüğü» kutusu Dataiku veri setlerinin yanında, projedeki klasörlerde duran `.xlsx` ve `.csv` dosyalarını da listeler («klasördeki dosya» notuyla). Platformun kendi çalışma klasörü listelenmez. Taslakta adı `dosya:<KLASÖR>/<yol>`.
- **Excel okuma:** `fe_agent/xlsx_oku.py`, yalnız standart kütüphaneyle (kod ortamında openpyxl olmayabilir). Hücre değerleri okunur; ilk dolu satır başlıktır. `.xls` (eski biçim) okunmaz. Dosya 20 MB ile sınırlı.
- **Kolonların bulunması** (`kaynak_sayfa._sozluk_haritasi`): kolon adı kolonu, değerleri tablonun kolon adlarıyla en çok eşleşen kolondur (başlığı ne olursa olsun; büyük / küçük harf farksız). Açıklama kolonu, başlığı açıklama / tanım / description / comment geçen kolondur; yoksa ve dosya iki kolonluysa diğeri. Çok sayfalı dosyada kolonlarla en çok eşleşen sayfa kullanılır. Kabul edilmezse nedeni ve dosyanın başlıkları yazılır.
- **Dil modelinin sözlük önerileri** (`_iyilestir_calistir`): sözlükten gelen her açıklama için dil modeli kendi önerisini yazar. Girdi: kolon adı, kolon özeti ve sözlükteki tanım («MEVCUT TANIM»). İstemde kural: mevcut tanımın anlamı korunur, yalnız daha iyi yazılır; olmayan iş anlamı eklenmez.
  - Öneri açıklamanın yerine **geçmez**; satırın altında mavi kutuda görünür. «Öneriyi Kullan» ile geçer (kaynak: «Sözlük + dil modeli»), «Kaldır» ile atılır; «Önerilerin Hepsini Kullan» ve «Yalnız önerisi olanlar» süzgeci var.
  - Sözlük uygulanınca kendiliğinden başlar; «Sözlük İçin Dil Modeli Önersin» ile yeniden çalıştırılır.
  - Açıklama elle değiştirilirse o kolonun önerisi düşer. Kabul edilen öneri, sözlük yeniden uygulansa da kalır.
- **«Eksikleri Dil Modeli Yazsın»** açıklaması olmayan kolonları yazarken sözlükten gelen açıklamaları örnek olarak görür.
- **İşlemler** (`/kaynak_islem`): `sozluk_dosyalari`, `iyilestir`, `oneri_kullan`, `oneri_kaldir`. `kolonlar` satırında `oneri`; `alan` tablo başına `sozluk_gorunen`, `oneri_sayisi`, `iyilestir_is`.
- **Düzeltme:** sunucu tablosunda veri seti sözlüğü uygulanamıyordu (tablo veri seti gibi okunmaya çalışılıyordu); sözlük artık tablonun kayıtlı kolon listesiyle eşleştirilir.

## Kaynak Tablolar: tablo açıklaması ve kalıcı tablo hafızası

- **Tablo Açıklaması:** her tablonun sekmesinde, en üstte. Tablonun ne tuttuğunu kullanıcı yazar; kutudan çıkınca kaydedilir (`/kaynak_islem` `tablo_aciklama_yaz`). Dil modeline bağlam olarak gider (kolon açıklamaları ve iskelet önerisi).
- **Kalıcı tablo hafızası** (`kaynak_sayfa.hafiza_esle` / `hafiza_oku`): bir tablonun açıklaması, sözlük seçimi ve kolon açıklamaları (kaynak etiketleriyle, en son haliyle) çalışmadan bağımsız olarak da saklanır: çalışma klasöründe `/_kaynak_tablo_hafizasi/<anahtar>.json`.
  - Aynı tablo başka bir çalışmada (yeni oturumda) eklenince bunlar kendiliğinden gelir; sekmede mavi notla «Önceki kaydınızdan getirildi» yazar.
  - Her değişiklikte (elle yazma, silme, sözlük uygulama, dil modelinin yazdıkları, kabul edilen öneriler) güncellenir. Tablo sayfadan çıkarılınca silinmez.
  - Tabloda artık olmayan kolonların açıklamaları hafızada kalır (kolon geri gelirse açıklaması da gelir).
  - Anahtar: Dataiku veri setinde adı; sunucu tablosunda ŞEMA.TABLO (hangi bağlantıdan eklenirse eklensin aynı).
  - Önceki sürümde doldurulmuş taslaklar, sayfa açılınca hafızaya alınır.
- **Sınır:** hafızadaki sözlük seçimi yalnız addır; sözlük dosyası sonradan değiştiyse açıklamalar kendiliğinden yenilenmez («Sözlüğü Uygula» ile yenilenir). Bekleyen dil modeli önerileri ve kolon özeti hafızaya alınmaz (özet yeniden hesaplanır).

## Kaynak Tablolar: kolon açıklaması akışı (sözlük sütunu seçimi, yan yana metinler, kolon başına yeniden yazdırma, onay)

Önceki «öneri kutusu» düzeni (Öneriyi Kullan / Kaldır, Sözlük İçin Dil Modeli Önersin, Eksikleri / Yeniden Yazsın düğmeleri) kaldırıldı; yerine bu akış geldi.

- **Sözlük dosyasında sütunlar** (`kaynak_sayfa._sozluk_oku`):
  - Kolon adlarını taşıyan sütun, değerleri tablonun kolon adlarıyla en çok eşleşen sütundur (başlığı ne olursa olsun).
  - Diğer her sütun kodla sınanır (`_sutun_olculeri`): eşleşen satırlarda dolu oranı, ortalama uzunluk ve kelime sayısı, tekillik, sayı oranı, kolon adını tekrar etme oranı. Sayı, kod / etiket, tek değerli ve kolon adını tekrar eden sütunlar elenir.
  - Sınamadan geçen tek sütun varsa o kullanılır. Birden çok varsa dil modeli başlıklara ve örnek değerlere bakarak seçer (`llm.sozluk_sutunu_sec`); seçimi kodla doğrulanır (yalnız sınamadan geçmiş bir sütun olabilir). Dil modeli seçemezse başlığı açıklama / tanım olan, yoksa sınama puanı en yüksek sütun.
  - Ekranda hangi sütunların okunduğu, kimin seçtiği ve elenen sütunlar nedeniyle yazar; açıklama sütunu açılır listeden değiştirilebilir.
- **Sözlükteki her metin de sınanır** (`_sozluk_metin_sinama`): kolon adının tekrarı, yer tutucu («-», «yok» ...), yalnız sayı, çok kısa. Geçemeyen metin açıklama yapılmaz; hücresinde sarı notla işaretlenir ve dil modeline «ZAYIF» diye gider (ona dayanmaz, kendi yorumunu yazar).
- **Yan yana:** sözlük seçildiyse tabloda «Sözlükteki Açıklama» sütunu çıkar; sözlük metni orada değişmeden durur. «Açıklama» sütununda dil modelinin sözlüğü esas alıp düzenlediği metin (etiket «Sözlük + dil modeli») ya da sözlük yoksa / geçersizse kendi yorumu (etiket «Dil modeli») yazar. «Sözlüktekini Kullan» açıklamayı sözlük metnine döndürür.
- **Kolon başına yeniden yazdırma** (`kolon_yaz`): her satırda not kutusu ve «Yeniden Yazdır». Not, kullanıcının o kolon için dil modeline söylediğidir; notlar birikir ve her yeniden yazdırmada hepsi gider (dil modeli için kesin bilgidir; çelişirlerse son not geçerli). Dil modeli sözlük metnini, şu anki açıklamayı ve notları görür. İstek içinde çalışır; yalnız o satır tazelenir.
- **Onay:** «Onayla» ile açıklama onaylanır (yeşil «Onaylı»); onaylı açıklamaya dil modeli ve sözlük dokunmaz, kutusu kilitlenir. «Onayı Kaldır» ile yeniden düzenlenir. «Hepsini Onayla» ve «Yalnız onay bekleyenler» süzgeci var. Onaylanana kadar durum sarı «Onay bekliyor».
- **Toplu yazdırma:** «Onaylanmamışları Dil Modeli Yazsın» onaylanmamış ve elle yazılmamış bütün kolonları yazar; sözlük uygulanınca kendiliğinden de başlar. Onaylı ve elle yazılmış açıklamalar örnek olarak gider.
- **Kayıt:** tablo başına `aciklama` (metin, kaynak, onay), `sozluk_metin`, `notlar`, `sozluk_bilgi`. Hepsi kalıcı tablo hafızasına da yazılır; yeni çalışmada son haliyle gelir.
- **İşlemler** (`/kaynak_islem`): `sozluk_sec` (+ `aciklama_sutunu`), `oneri` (toplu), `kolon_yaz` (+ `not`), `onayla` (+ `kolon`, `onay`), `sozluk_kullan`, `not_sil`, `aciklama_yaz`. `kolonlar` satırı: `metin`, `kaynak`, `onay`, `sozluk`, `sozluk_uyari`, `notlar`. `alan` tablo başına: `onayli`, `dm_hedef`, `sozluk_bilgi`, `sozluk_kolon`.
- **Sınır:** onay henüz sonraki adımları kilitlemiyor (birleştirme bölümleri gelince bağlanacak). Sözlük sütununu dil modeli seçerken sözlüğün başlıkları ve sınamadan geçen sütunlardan üçer örnek değer dil modeline gider.

## Kaynak Tablolar: sayfa düzeni (numaralı bölüm kartları), tipe göre kolon özeti, adım adım birleştirme

**Sayfa düzeni.** Bir sekmenin içeriği artık ayrı kartlardan oluşur; hangi bölümün hangi tabloya ait olduğu başlığında yazar.

- Tablo sekmesi: en üstte **başlık kartı** («TABLO», ad, kaynak, durum çipleri: açıklaması olan kolon, onaylı açıklama, sözlük, kolon özeti; sayılar sunucudan). Altında dört **numaralı bölüm kartı**: 01 Tablo Açıklaması, 02 İlk 20 Satır, 03 Kolon Özeti, 04 Kolon Açıklamaları. Her kartın başlık şeridinde numara, bölümün adı ve tablonun adı (etiket) var; açıklaması başlığın altında, düğmeleri sağda. Açıklama tablosu «Kolon Açıklamaları» kartının içindedir.
- Birleştirme sekmesi: 01 Eklenen Tablolar (yeni «Kullanıldığı Adım» sütunu), 02 İskelet, Gözlem Aralığı ve Hedef, 03 Birleştirme Adımları, 04 Baz Tablo.
- Çip renkleri: yeşil = tamam, sarı = sizden iş bekliyor, kırmızı = bu haliyle olmaz, mavi = bilgi, gri = yok.
- Arayüzde `bolumBas(no, baslik, etiket)` bölüm başlığını, `satirTablosu` ilk satır tablosunu kurar (`webapp/app.js`, `kaynakSayfasiAc`).

**Kolon özeti, tipe göre** (`kaynak_sayfa.ozet_hesapla`, `OZET_SURUM = 2`). Tek geniş tabloda her tipin uymayan ölçüleri «-» kalıyordu; artık tip başına ayrı tablo var ve her tabloda yalnız o tipe uyan ölçüler yazar.

- Sayısal: boş oranı, tekil değer, en küçük, %1, %5, medyan, ortalama, %95, %99, en büyük, **standart sapma, sıfır oranı, negatif oranı**.
- Metin: boş oranı, tekil değer, **en kısa / ortalama / en uzun uzunluk**, en sık değerler. Değerleri paylaşılamayan kolonda (kimlik benzeri, kişisel veri, uzun metin) en sık değer yerine **nedeni** yazar.
- Tarih: boş oranı, tekil değer, en erken, en geç, **aradaki gün**.
- Tamamı boş kolonlar ve özeti olmayan kolonlar ayrı listelenir. 12'den çok kolonda kolon adı araması çıkar.
- **Nesne tarih kolonu:** veritabanından gelen tarih kolonunda pandas'ın tarih tipine çeviremediği bir değer (ör. 9999-12-31) varsa kolon nesne tipinde kalıyor ve metin sayılıyordu; artık bütün dolu değerleri tarih nesnesi olan kolon tarih sayılır.
- **Metin olarak gelen tarih:** bütün dolu değerleri YYYY-AA-GG (isteğe bağlı saatli) biçiminde metin olan kolon da tarih özeti alır (`metin_tarih` işaretiyle; tip sütununda «tarih (metin)»). İskelette böyle kolonun tarih biçimi kendiliğinden seçilmez; kullanıcı seçer.
- Oranlar toplam satıra göredir. Önceki sürümle hesaplanmış özet «eski» sayılır; sekme açılınca bir kez kendiliğinden yeniden hesaplanır.

**Adım adım birleştirme** (`fe_agent/adim_birlestirme.py`; `fe_agent/birlestirme.py` ayrı, önceki dönem tabanlı plan modülüdür, dokunulmadı).

- Tablolar ikişer ikişer birleştirilir. Her **adım** iki kaynağı birleştirip adı olan bir ara veri üretir; sonraki adım o ara veriyi başka bir tabloyla ya da başka bir adımın çıktısıyla birleştirebilir (ör. `MUSTERI + HESAP -> MUSTERI_HESAP`, sonra `MUSTERI_HESAP + KANAL -> BAZ`).
- Bir adım: çıktının adı, sol kaynak (satırları belirler), sağ kaynak (kolon ekler), tür («soldaki bütün satırlar kalsın» / «yalnız eşleşen satırlar kalsın»), anahtar eşleşmeleri (sol kolon = sağ kolon; en çok 6), sağdan gelecek kolonlar (hepsi ya da seçilenler). Adım yalnız kendinden önceki adımları kullanabilir.
- Çıktının kolonları: solun hepsi + sağdan seçilenler. Sağın anahtar kolonları ayrıca gelmez. Sağdan gelen bir kolonun adı solda da varsa sonuna `_SAG` eklenir.
- **Akış şeması:** tablolar ve adımlar kutu, bağlantılar çizgi (düz = sol kaynak, kesikli = sağ kaynak). Merdiven yerleşimi: tablo, kendisini kullanan ilk adımın hemen önceki sütununda durur. Adım kutusunun rengi durumundan; son adımda «Sonuç» etiketi; hiçbir adımda kullanılmayan tablo kesikli kenarlıkla görünür. Kutuya basınca tablo ya da adım açılır.
- **Denetim** (bütün sayılar kodla): sol / sağ satır, anahtarı boş satır, sağda tekil anahtar ve tekrar eden satır, eşleşen / eşleşmeyen sol satır, çıktı satır ve kolon sayısı. Boş anahtar eşleşmez.
  - Bütün kaynaklar aynı bağlantıdaki sunucu tablolarıysa veritabanında, tabloların tamamından (yalnız SELECT; iç içe alt sorgu; adım başına 5 sorgu).
  - Değilse (Dataiku veri seti ya da farklı bağlantılar) her tablonun yalnız anahtar kolonları, ilk 1.000.000 satır okunur ve pandas ile hesaplanır; tablo daha uzunsa ekranda «tabloların tamamı değil» notu ve hangi tablodan kaç satır okunduğu yazar.
  - İki yol aynı sonuç yapısını verir (testte sqlite ile karşılaştırılır).
- **Bulgular:** hiç eşleşme yok (kırmızı); sağda aynı anahtar birden çok satırda, satırlar çoğalır (sarı); eşleşmeyen sol satır ve anahtarı boş satır (mavi); sorun yok (yeşil).
- «İlk Satırları Göster»: adımın çıktısının ilk 20 satırı (sunucu tablolarında veritabanından; diğerlerinde tabloların ilk 20.000 satırından). «Sorguyu Göster» (yalnız sunucu tablolarında): adımın SELECT sorgusu; kopyalanıp bir SQL adımında çalıştırılabilir.
- Adım ya da kullandığı önceki adım değişince eski denetim «Yeniden denetlenmeli» olur. Çıktısı başka adımda kullanılan adım silinemez. Kullanılan tablo sayfadan çıkarılırsa adım silinmez; «Kurulamıyor» diye işaretlenir.
- **Kayıt:** taslakta `adimlar` (sıralı) ve `adim_denetim`. **İşlemler** (`/kaynak_islem`): `adim_kaydet` (+ `adim`), `adim_sil`, `adim_denetle`, `adim_onizle`, `adim_sql` (+ `id`); `adim_kaynak: 1` ile kaynak seçenekleri ve kolonları (`kaynaklar`) döner. `alan.birlestirme`: `adimlar`, `sonuclar`, `kullanilmayan`, `turler`.
- **Sınır:** bu bölüm veri oluşturmaz (baz tablonun yazılması sonraki iş). İskeletin gözlem aralığı adımlara henüz uygulanmıyor: adımlar tabloların tamamını birleştirir. Bir tablo kendisiyle birleştirilemez. Anahtar eşitlikle eşleşir (aralık / tarih koşullu eşleşme yok).

## Kaynak Tablolar: tablo açıklamasını dil modeli yazar, kullanıcı onaylar

Önceki düzende tablo açıklamasını kullanıcı elle yazıyordu ve yazdığı metin açıklama olarak kalıyordu. Artık:

- Kullanıcı «Tablo Açıklaması» bölümündeki kutuya **dil modeline** yazar: tablonun ne tuttuğu, burada ne yapıldığı ya da açıklamadan ne istediği («daha geniş yaz», «şunu ekle», «şunu çıkar»). Yazdığı metin açıklama **olmaz**; not olarak birikir (en çok 12 not, 600 karakter).
- Açıklamayı **dil modeli** yazar (`kaynak_sayfa.tablo_yaz` → `llm.tablo_aciklama_yaz`; istek içinde). Girdisi: tablo adı, bütün notlar (kesin bilgi; çelişirse son not), şu anki açıklama (başlangıç noktası), kolon adları, tipleri ve açıklamaları.
- **Sayı denetimi (kodla):** dil modelinin yazdığı metindeki her sayı kullanıcının notlarında, tablo / kolon adlarında ya da kolon açıklamalarında geçmelidir; geçmiyorsa metin kabul edilmez (bir kez yeniden denenir, yine olmazsa nedeni söylenir, eski açıklama durur).
- **Onay** (`tablo_onayla`): onaylanan metin kesin açıklamadır (yeşil); dil modeli değiştirmez, not kutusu kapanır. «Onayı Kaldır» ile yeniden güncellenir (ekleme, çıkarma, değiştirme yine notla istenir). Onaylanana kadar sarı «Onay bekliyor».
- «Yazdıklarımı Sil» notları siler; açıklamaya dokunmaz.
- **Kalıcı hafıza:** açıklama, onay durumu ve notlar tablo hafızasına yazılır; aynı tablo başka bir çalışmada eklenince son haliyle gelir.
- **Önceki sürümden geçiş:** elle yazılmış eski tablo açıklaması (taslakta ya da hafızada) açıklama olarak gelmez; dil modeline yazılmış ilk not sayılır. Açıklama boş kalır; «Dil Modeli Yazsın» ile yazdırılır.
- Kolon açıklamaları yazılırken ve iskelet önerisinde tablo açıklaması ile (açıklama henüz yoksa da) kullanıcının tablo hakkında yazdıkları bağlam olarak gider.
- **İşlemler** (`/kaynak_islem`): `tablo_yaz` (+ `not`), `tablo_onayla` (+ `onay`), `tablo_not_sil`. `tablo_aciklama_yaz` kaldırıldı. `alan` tablo başına: `tablo_aciklama`, `tablo_onay`, `tablo_notlar`.

## Kaynak Tablolar: kolon özeti tablonun tamamından; kategorik kolonlar ve değerleri; dil işleme adayı metin kolonları

Kolon özeti artık tablonun ilk 100.000 satırından değil, **tamamından** hesaplanır (`fe_agent/tam_ozet.py`). Bütün sayılar kodla hesaplanır.

**İki yol; aynı kayıt yapısı (testte birbiriyle karşılaştırılır).**

- **Veritabanı** (`tam_ozet.sql_ozet`): sunucu tablosu ya da SQL tablosuna dayanan Dataiku veri seti. Toplamlar veritabanında hesaplanır (yalnız SELECT; satırlar webapp'e çekilmez). Sırayla: satır sayısı; temel ölçüler (kolonlar partiler halinde tek sorguda); farklı değer sayıları (`COUNT(DISTINCT)`, 20 kolonluk partiler); kategorik kolonların değerleri (kolon başına bir `GROUP BY`); sürekli sayısal kolonların yüzdelikleri (`PERCENTILE_CONT`, 6 kolonluk partiler).
  - Bir parti hata verirse ikiye bölünerek yeniden denenir. Tek başına hata veren kolonun o ölçüsü boş kalır; diğer kolonlar etkilenmez. Sayısal ifadesi hata veren kolon metin olarak yeniden denenir.
  - Kolonun tipi ve kişisel veri denetimi tablonun ilk 10.000 satırından (örnek) belirlenir; veri setinde şema tipi önceliklidir. Örnekte tamamı boş görünen ama tabloda dolu olan kolonun tipi, dolu satırlarından ayrıca okunarak bulunur.
  - Veritabanı tipine göre: uzunluk `LENGTH` / `LEN` / `CHAR_LENGTH`, standart sapma `STDDEV_SAMP` / `STDEV`; SQL Server'da yüzdelik pencere işlevi olarak sorulur; yüzdelik işlevi olmayan veritabanında (MySQL, BigQuery) yüzdelikler boş kalır.
  - Veri setinin bağlantısında sorgu çalıştırılamıyorsa (izin yoksa) okuma yoluna geçilir.
- **Okuma** (`tam_ozet.Toplayici`): diğer veri setleri. Tablo 200.000 satırlık parçalarla baştan sona okunur (bellekte tutulmaz) ve ölçüler biriktirilir. Satır, boş, en küçük / en büyük, ortalama, standart sapma, oranlar ve uzunluklar tamdır. Sınırlar:
  - Yüzdelikler için sayısal değerler bellekte tutulur; toplam 40 milyon değeri aşarsa her kolondan rastgele örnek tutulur ve yüzdelikler **yaklaşık** olur (ekranda yazar).
  - Farklı değer sayısı kolon başına 2 milyona kadar tam sayılır; aşarsa «N ve üzeri» diye alt sınır yazar.

**Kolon türleri** (`tam_ozet.kayit_kur`).

- **Kategorik:** en çok 250 farklı değeri olan kolon (`KATEGORI_TEKIL`). **Tam sayı kolonları da kategoriktir** (kod, bayrak, sınıf numarası); tam sayı olmayan sayılar sürekli kalır. Neredeyse her satırı farklı olan kolon (küçük tablodaki kimlik gibi) ve kişisel veri kolonu kategorik sayılmaz.
  - Ekranda «Kategorik Kolonlar» tablosu: tip (sayı / metin), boş oranı, farklı değer sayısı, en sık üç değer ve **«Değerleri Gör»**: kolonun bütün değerleri, satır sayıları, oranları ve oran çubuğu (çoktan aza; boş satırlar en sonda).
  - Değerler taslakta tutulmaz; çalışma klasöründe `kaynak_dagilim_<tablo>.json` dosyasına yazılır ve kolon başına istenince okunur (`/kaynak_islem` `dagilim`).
  - YYYYAA gibi az farklı değerli tam sayı kolonu da kategorik görünür; iskelet tarih biçimini yine bulur (`kaynak_tur`).
- **Sayısal (sürekli):** en küçük, %1, %5, medyan, ortalama, %95, %99, en büyük, standart sapma, sıfır oranı, negatif oranı.
- **Metin:** en kısa / ortalama / en uzun uzunluk, **ortalama kelime sayısı** ve **metin türü**:
  - *Serbest metin · dil işleme adayı*: ortalama en az 3 kelime ve 15 karakter. Mavi işaretlenir; metin tablosunun üstünde mavi notla listelenir. Bu kolonlardan dil işleme ile ayrıca değişken üretilebilir (üretim henüz yok; yalnız aday işaretlenir).
  - *Kimlik benzeri*: neredeyse her satırda farklı değer. *Kişisel veri*: kolon adından ya da değer deseninden; değerleri saklanmaz. *Kısa metin*: diğerleri.
- **Tarih:** en erken, en geç, aradaki gün.

**İş.** Özet işleri sırayla çalışır (veritabanına aynı anda tek tablonun sorguları gider). Ekranda aşama ve geçen süre yazar. **«Durdur»** işi bırakır (o an çalışan sorgu ya da okunan parça bitince); durdurulan hesap sayfa yeniden açılınca kendiliğinden başlamaz. Önceki sürümle hesaplanmış özet «eski» sayılır ve sekme açılınca bir kez yeniden hesaplanır.

**İşlemler** (`/kaynak_islem`): `ozet`, `ozet_durdur`, `dagilim` (+ `kolon`). `alan` tablo başına `ozet` (`satir`, `motor`, `yaklasik`, `eski`), `ozet_is` (`durum`, `asama`, `sure`), `ozet_dur`; üstte `kategori_tekil`, `metin_turu`.

**Sınır:** büyük tabloda özet uzun sürer (kategorik kolon başına bir tarama; yüzdelikler sıralama ister). Okuma yolunda büyük veri seti webapp üzerinden baştan sona okunur; çok büyük dosya tabanlı veri setinde saatler sürebilir. Canlı veritabanında denenmedi; sorgu biçimleri testte sqlite üzerinde sınandı.

## Kaynak Tablolar: kolon özeti büyük veri setlerinde Spark ile; eski özet etiketi; zaman aralığı

- **Spark yolu** (`fe_agent/ozet_spark.py`, iş tanımı `spark_is.ISLER["ozet"]`: recipe `compute_AMP_OZET`, çıktı klasörü `AMP_OZET`). Veritabanında olmayan Dataiku veri setlerinde yol, platformun motor kuralıyla seçilir (`motor.sec`): dosya boyutu sınırın üstündeyse ya da bilinmiyorsa **Spark**; küçükse webapp okur (saniyeler). Webapp tabloyu okumaz; işin yazdığı ham ölçüleri okur ve kayıtları aynı kuralla kurar (`tam_ozet.spark_ozet` → `kayit_kur`).
  - 1. geçiş (kolonlar 60'lık gruplarla, grup başına tek toplama işi): satır, dolu, farklı değer (`approx_count_distinct`), en küçük / en büyük, ortalama, standart sapma, sıfır / negatif / tam sayı olmayan satır, yüzdelikler (`percentile_approx`, doğruluk 10.000), metin uzunlukları ve kelime sayısı, tarih en erken / en geç.
  - 2. geçiş: kategorik adayı kolonların bütün değerleri ve satır sayıları (20'lik gruplarla tek işte); bu kolonların farklı değer sayısı kesindir.
  - **Yaklaşık olanlar** (ekranda yazar): medyan ve yüzdelikler; kategorik olmayan kolonlarda farklı değer sayısı («≈»). Diğer ölçüler ve kategorik kolonların değerleri tamdır.
  - Kişisel veri kolonlarının değerleri kümede de sayılmaz (webapp, tablonun ilk satırlarından belirlediği kolon listesini işe verir).
  - Spark işi çalıştırılamazsa okuma yoluna geçilir ve nedeni özetin başlığında yazar.
  - Test: gerçek (yerel) Spark ile hesaplanıp webapp'in kendi hesabıyla karşılaştırılır.
- **Eski özet etiketi (düzeltme):** önceki sürümün özeti (tablonun yalnız ilk 100.000 satırı), yenisi hesaplanırken ekranda «tablonun tamamından hesaplandı» diye görünüyordu. Artık «Aşağıdaki özet önceki hesaptan: tablonun yalnız ilk N satırı» yazar; başlık çipi sarıdır. Özet kaydında `tam` alanı var.
- **Zaman Aralığı:** tarih tablosunda «Aradaki Gün» yerine; aynı süre gün, ay ve yıl olarak yazar (1 ay 30,4375 gün, 1 yıl 365,25 gün).
- **Sınır:** Spark işi sürerken «Durdur» işi kesmez; iş bitince sonucu atılır. Spark işi aynı anda tek çalışır (kilit).

## Kaynak Tablolar: düzeltme ve özetleme adımları, baz tablonun oluşturulması, tarifin saklanması

**Üç tür adım** (Birleştirme sekmesi, 03 Adımlar; `fe_agent/adim_birlestirme.py`, `fe_agent/adim_donusum.py`). Her adım adı olan bir ara veri üretir; sonraki adım onu kaynak olarak kullanabilir. Sıra serbest: önce düzeltip sonra birleştirmek de, önce birleştirip sonra düzeltmek de olur. Tek tabloyla da çalışılır. Kaynak tablolara dokunulmaz.

- **Düzeltme** (`tip: duzelt`, tek kaynak). İşlemler sabit sırayla: satır süzgeci (kolon, işlem, değer; koşulların hepsi; boş değer hiçbir karşılaştırmayı sağlamaz) → boş değer doldurma → tekilleştirme (anahtar başına sıralama kolonunun en büyüğü / en küçüğü; anahtar yoksa birebir aynı satırlar) → kolon seçimi ve yeniden adlandırma. Tip dönüşümü yok.
- **Özetleme** (`tip: ozetle`, tek kaynak): anahtar başına tek satır ve yeni değişkenler. Değişken sayısı = ölçü × (1 + seçilen değer) × pencere.
  - Ölçüler: satır sayısı, dolu değer sayısı, toplam, ortalama, en küçük, en büyük, farklı değer sayısı.
  - **Değer bazında:** ölçüler bir kolonun seçilen değerleri için ayrı ayrı da hesaplanır. Değerler ve oranları kaynak tablonun kolon özetinden gelir (kolonun kökeni adımların içinden izlenir); değer listesi yoksa elle yazılır.
  - **Zaman pencereleri:** «son N ay» = referans ayından ÖNCEKİ N takvim ayı (referans ayı girmez). Referans sabit bir tarih ya da aynı satırdaki bir kolondur (ör. işlemler önce gözlem tablosuyla birleştirilir, sonra gözlem ayına göre özetlenir). Tarih biçimi: tarih, YYYYAA ya da YYYYAAGG sayısı. Pencere seçilince ölçüler yalnız pencereli halleriyle üretilir.
  - Değişken adları (en çok 30 karakter, tekil) ve açıklamaları KODLA yazılır (ör. «Son 3 ayda (referans ayı hariç) KANAL = MOBIL olan satırlarda TUTAR toplamı; MBB başına.»). Bir adımda en çok 400 değişken.
- **Birleştirme** (`tip: birlestir`): önceki bölümdeki gibi.
- Her adımın denetimi (sayılar sunucudan) ve ilk satırları vardır. Bütün kaynaklar aynı bağlantıdaki sunucu tablolarıysa veritabanında tek sorguyla, değilse tabloların ilk 1.000.000 satırında pandas ile. Aynı adımın pandas ve sorgu sonucu testte satır satır karşılaştırılır.

**Baz tablonun oluşturulması** (04 Baz Tablo; `fe_agent/baz_tarif.py`). Baz tablo, çıktısı başka adımda kullanılmayan TEK adımın çıktısıdır; adım yoksa sayfadaki tek tablonun kendisi. «Baz Tabloyu Oluştur» sayfayı kapatır ve akışa «Baz tabloyu oluştur» mesajını gönderir; `ham_veri_girdi` tarifi kurabiliyorsa adımı onaylar, `ham_veri_uygula` baz tabloyu kurup `<EK>_BAZ_VERI` veri setine yazar; ardından kopya, profil ve sözlük. Hata olursa adım yeniden sayfaya döner.

- **Veritabanı** (hepsi aynı bağlantıdaki sunucu tabloları): tek sorgu veritabanında çalışır. Sonuç satır × kolon ≤ 30.000.000 ise tek seferde alınıp yazılır; büyükse satır satır veri setine akıtılır. Çıktı veri seti ilk Dataiku kaynağının bağlantısında, yoksa uygulamanın hafıza klasörünün bağlantısında kurulur.
- **Spark** (büyük Dataiku veri setleri; `motor.sec`): `fe_agent/tarif_spark.py` recipe'i (`compute_<EK>_BAZ_VERI`) kaynakları T0, T1, ... görünümleri olarak kaydeder, tarifin Spark SQL sorgusunu çalıştırır ve sonucu yazar. Recipe Flow'da kalır; tarifini sonuç klasörüne yazdığı için Dataiku'dan yeniden çalıştırılabilir.
- **Pandas** (küçük Dataiku veri setleri): tabloların tamamı okunur, aynı adımlar webapp'te çalışır.
- Sunucu tablosu ile Dataiku veri seti aynı tarifte olamaz; farklı bağlantılardaki sunucu tabloları da (nedeni kullanıcıya yazılır).
- **Sözlük:** kaynak kolonun tanımı sayfadaki açıklamasından; üretilen değişkenin tanımı kodla yazılmış açıklamasından (ölçülen kolonun açıklaması eklenir). Açıklaması olmayan kolon yazılmaz; eksik tanımlar adımında listelenir.

**Tarif** = kaynak tablolardan baz tabloya giden yolun kaydı: tablolar, adımlar (seçimleriyle), iskelet, her çıktı kolonunun izi, üretilen değişkenler ve sonucu veren TEK SORGU (veritabanının lehçesinde ya da Spark SQL).

- «Tarifi Göster»: kod (başında tabloları ve adımları anlatan yorum satırları, altında sorgu); kopyalanabilir.
- «Tarifi Sakla»: adıyla kalıcı hafızaya (`/_baz_tarifleri/<kimlik>.json`, dizin `/_baz_tarifleri/dizin.json`). Baz tablo her oluşturulduğunda tarifi kendiliğinden veri setinin adıyla saklanır; çalışmanın klasörüne de yazılır (`baz_tarif.json`).
- «Kayıtlı Tariften Kur» (sayfanın üstünde): saklı tarifi başka bir çalışmaya yükler. Tablolar eklenir (açıklamaları tablo hafızasından gelir), iskelet ve adımlar aynı seçimlerle yazılır; «Baz Tabloyu Oluştur» aynı veriyi yeniden üretir. Sayfada adım varsa önce onay ister.

**İşlemler** (`/kaynak_islem`): `adim_kaydet` (`adim.tip`: `birlestir` / `duzelt` / `ozetle`), `tarif_goster`, `tarif_kaydet` (+ `ad`), `tarif_liste`, `tarif_yukle` (+ `id`), `tarif_sil` (+ `id`). `alan.birlestirme`: adım başına `tip`, `girdi_adlari`, `ozellikler`; `baz` (`ref`, `ad`, `neden`); `islemler`, `islevler`, `bicimler`, `deger_tipleri`, `ozellik_en_cok`, `deger_en_cok`. `alan.tarif_kaynagi`.

**Düzeltilen hata:** `_mod_b_sozlugu` tanımsız bir değişken (`yedek`) kullanıyordu; kaynak tablolardan baz tablo kurulduğunda sözlük raporu yazılırken hata verirdi.

**Sınır / canlıda denenmedi:** büyük sonucun veritabanından akıtılması (`query_to_iter`), hafıza klasörünün bağlantısının okunması ve Spark recipe'inin oluşturulması canlı ortamda denenmedi (sorgunun kendisi sqlite ve gerçek yerel Spark ile sınandı). Pencereler takvim ayıdır (gün hassasiyeti yok). İskeletin gözlem aralığı adımlara kendiliğinden uygulanmaz. Serbest metin kolonlarından dil işleme ile değişken üretimi yok.

## Kaynak Tablolar: tablo başlığında boyut (satır × kolon)

Tablo sekmesinin başlık kartında adın yanında artık «N satır × K kolon» yazar (önce yalnız kolon sayısı yazıyordu). Satır sayısı tablonun TAMAMINDAN hesaplanan kolon özetinden gelir. Özet henüz yoksa ya da yalnız ilk satırlardan hesaplanmış eski özetse satır sayısı yazılmaz: «K kolon · satır sayısı hesaplanıyor» (iş sürerken) ya da «K kolon · satır sayısı henüz hesaplanmadı».

Birleştirme sekmesindeki «Eklenen Tablolar» listesinde de **Satır** sütunu var (Kaynak ile Kolon arasında): aynı kaynaktan (tablonun tamamından hesaplanan kolon özeti); özet yokken «-» yazar, nedeni ipucunda.

## Kaynak Tablolar: kolon özeti sırası (neyi beklediği yazar) ve özet hafızası

**Sorun.** Özet işleri arka uçta tek sırayla çalışır (Spark recipe'i ve veritabanı sorguları aynı anda tek tablo için). Sırayı tutan iş uzun sürerse (ör. Spark işi Dataiku'da bekliyorsa ya da büyük bir tablo webapp tarafından okunuyorsa) diğer işler ekranda yalnız «sırada bekliyor» yazıyordu: neyi beklediği görünmüyordu; öndeki iş aynı tablonun başka bir çalışmadaki özeti olsa bile bitince tablo yeniden hesaplanıyordu.

- **Bekleme nedeni yazar.** Sırada bekleyen işin notunda sırayı tutan tablo, bu çalışmada mı başka çalışmada mı olduğu, aşaması ve ne zaman başladığı yazar (`ozet_is.onde`: `tablo`, `ayni_tablo`, `ayni_calisma`, `asama`, `sure`, `birakildi`).
- **Özet hafızası** (`/_kaynak_tablo_hafizasi/<kimlik>_ozet.json`). Kolon özeti tabloya aittir, çalışmaya değil. Tablonun tamamından hesaplanan özet (dağılımlarıyla) kalıcı hafızaya da yazılır.
  - Aynı tablo başka bir çalışmaya eklenince özet YENİDEN HESAPLANMAZ; hafızadaki kullanılır. Bölüm başlığında ne zaman hesaplandığı ve yeniden hesaplanmadığı yazar (`ozet.hafizadan`, `ozet.hesap_zaman`).
  - Sırada beklerken aynı tablonun özeti öndeki işte hesaplandıysa bekleyen iş onu kullanır; tablo ikinci kez okunmaz.
  - Tablonun kolonları değiştiyse ya da hafızadaki özet eski sürümse kullanılmaz.
  - «Yeniden Hesapla» (`ozet` işlemi, `zorla: 1`) her zaman baştan hesaplar ve hafızayı yeniler.
- **«Durdur» sırada beklerken hemen etki eder** (önce sıranın gelmesi beklenmez).
- **Spark işi çalıştırılamazsa** nedeni ve yavaş yola (tablonun webapp tarafından okunması) geçildiği iş SÜRERKEN de aşamada yazar; önce yalnız iş bitince özetin başlığında görünüyordu.

**Sınır.** Sırayı tutan iş Spark'taysa «Durdur» Dataiku işini kesmez; iş bitene kadar sıra dolu kalır. Okuma yolu büyük tabloda yavaştır (satırlar webapp'e akar); hız tablonun bulunduğu depoya bağlıdır.

## Kaynak Tablolar: Spark işi çalıştırılamadığında hatanın tamamı

Kolon özetinin Spark işi başarısız olunca ekranda nedenin yalnız ilk 160 karakteri görünüyordu (Dataiku günlüğünün genel ilk satırı); asıl neden kesiliyordu.

- **Hatanın tamamı saklanır ve gösterilir.** Özet bölümünde sarı «Spark işi çalıştırılamadı» uyarısı ve «Hatanın Ayrıntısını Göster» düğmesi çıkar; açılınca Dataiku işinin hata satırları, recipe'in kendi hata kaydı ve veri setinin depo bilgisi (depo türü, veri seti türü, biçim, bölümleme) yazar; «Hatayı Kopyala» ile kopyalanır. İş sürerken (`ozet_is.ayrinti`) ve bittikten sonra (`ozet.uyari_ayrinti`) görünür. Kısa neden notta ve başlıkta tek satır kalır.
- **Recipe kendi hatasını yazar** (`fe_agent/ozet_spark.py`): Python kodu hata verirse hangi aşamada olduğu (Spark oturumu açılıyor / veri seti Spark tablosu olarak okunuyor / özet hesaplanıyor) ve traceback sonuç klasörüne yazılır (`/<veri seti>/ozet_hata.json`, koşu kimliğiyle). Webapp bunu hataya ekler; Dataiku'nun günlük arayüzüne bağlı kalmaz. Kayıt yoksa işin kod çalışmadan önce başarısız olduğu ve Jobs ekranında hangi işe bakılacağı yazar.

## Kaynak Tablolar: başka projedeki, bu projeyle paylaşılmamış tablo (Spark işi başlamaz)

**Görülen hata** (Dataiku): `Dataset <TABLO> from project <PROJE> is no longer shared with this project.`

**Neden.** Dataiku'da iki ayrı izin vardır: (1) KULLANICININ kaynak projeyi okuma izni: veri seti kendi projesinde açılır, webapp de satırlarını okur; (2) veri setinin kaynak projeden BU PROJEYE paylaşılması (Share / Exposed objects): bu projedeki bir iş (recipe) onu girdi olarak ancak böyle kullanabilir. Kolon özetinin Spark işi bu projede çalışan bir recipe'tir; tablo paylaşılmamışsa Dataiku işi başlatmaz. Baz tablonun Spark işi ve profil işi için de aynıdır.

**Uygulamada.** Bu hata tanınır (`spark_is.bilinen_neden`): ekranda «Spark işi çalıştırılamadı» uyarısında ne olduğu ve çözümü düz Türkçe yazar (`ozet.uyari_neden`, iş sürerken `ozet_is.neden`); aşamada kısaca «tablo bu projeyle paylaşılmamış». İş başarısız olunca atılan hata mesajına da aynı açıklama eklenir (baz tablo ve profil işlerinde sohbette görünür). Tanınmayan hatalarda davranış aynıdır (kısa neden + ayrıntı düğmesi).

**Çözüm (kullanıcı).** Kaynak projede veri setini bu projeyle paylaşmak; sonra «Yeniden Hesapla». Paylaşılana kadar özet yalnız webapp'in satır satır okumasıyla (yavaş yol) hesaplanabilir.

## Kaynak Tablolar: kolon özeti Spark'ta adım adım (değerler geldikçe), adım süreleri, kimlik benzeri kolonlar

**Sorun.** Spark işi her kolona aynı ağır hesabı tek seferde yapıyordu; bitene kadar ekranda hiçbir değer yoktu ve yavaşlığın nerede olduğu görünmüyordu. Ölçüm (29 kolonlu, 3 milyon satırlık uydurma veri, 4 çekirdek): 60 saniyenin 46'sı yaklaşık farklı değer sayımının %1 hata payıyla istenmesindendi.

**Yeni hesap** (`fe_agent/ozet_spark.py`), ucuzdan pahalıya dört adım; kolonlar 8'li gruplarla, 4 iş aynı anda:

1. Satır sayısı.
2. Temel ölçüler ve farklı değer sayısı (bütün kolonlar): doluluk, farklı değer (yaklaşık, %2 pay), en küçük / en büyük, ortalama, sapma, sıfır / negatif oranı, metin uzunlukları, tarih aralığı. Bu adımdan sonra her kolonun ne olduğu bellidir.
3. Kategorik adaylarının bütün değerleri (kolon başına tek sayım; kesin). Sınırın üstünde değeri çıkan kolon kategorik sayılmaz; farklı değer sayısı yaklaşık kalır.
4. Yüzdelikler: yalnız kategorik olmayan ve kimlik benzeri olmayan sayı kolonlarında (doğruluk 1/1000).

Aynı veride eski hesap yaklaşık 60 sn, yenisi 27-40 sn.

**Kimlik benzeri sayı kolonu** (`tam_ozet.kimlik_mi`, `ozet_spark._kimlik_mi`): hepsi tam sayı, çok değerli (sınırın iki katından fazla) ve ya neredeyse her satırda farklı (farklı değer / dolu > 0,85) ya da adı kimlik / numara diyor (`ID`, `NO`, `NUMARA`, `KEY`, `ANAHTAR`, `MBB`, `TCKN`, `VKN`, `GUID`, `UUID` ad parçası). Bu kolonda yalnız doluluk, farklı değer sayısı ve aralık tutulur; ortalama, sapma, yüzdelik hesaplanmaz (Spark'ta), kayda yazılmaz (bütün yollarda) ve dil modeline gitmez. Ekranda ayrı tabloda («Kimlik Benzeri Kolonlar») nedeniyle görünür.

**Değerler geldikçe.** Recipe her adımda ve her kolon grubunda o ana kadarki sonucu `/<veri seti>/ozet_adim.json` dosyasına yazar. Webapp iş sürerken dosyayı 3 saniyede bir yoklar (`tam_ozet.spark_ozet`), kısmi özeti bellekte tutar (`kaynak_sayfa._OZET_KISMI`; taslağa yazılmaz) ve sayfaya verir (`ozet.kismi`). Ekranda tablolar dolar; ölçüleri gelmemiş kolonlar «Ölçüleri Bekleyen Kolonlar» kutusunda, yüzdelikleri bekleyen hücreler «…».

**Hesap Adımları tablosu** (`ozet.adimlar`: `kod`, `ad`, `durum`, `sure`, `biten`, `toplam`): Dataiku'nun işi başlatması (kuyruk, kaynak ayrılması), Spark oturumunun açılması, veri setinin açılması ve dört hesap adımı; her birinin durumu, ilerlemesi ve süresi. En uzun adım işaretlidir. İş bitince de kalır (`ozet.toplam_sure`).

**Son hesap zamanı.** Her özetin başlığında son hesabın tarihi saat, dakika ve saniyesiyle yazar. Tablo daha önce hesaplandıysa (bu çalışmada ya da başka bir çalışmada) özet kendiliğinden gelir; «Yeniden Hesapla» baştan hesaplar.

**Sınır.** Adım adım gösterim yalnız Spark yolunda; veritabanı ve okuma yollarında aşama yazısı var, kısmi değer yok. Kimlik benzeri kuralı ad listesine dayandığı için tekrar eden, adı listede olmayan bir numara kolonu ölçü sayılır. Eş zamanlı işlerin kümede ne kadar kazandırdığı canlıda ölçülmedi.

**Spark hatası görünürlüğü (ek).** Spark işi başarısız olunca hatanın ayrıntısı artık AÇIK başlar (düğmeye basmak gerekmez). Recipe kendi hata kaydını yazdıysa kısa nedende Python hatasının son satırı ve aşaması da yazar (ör. «Hata (aşama: özet hesaplanıyor): …»). Eş zamanlı çalıştırma modülü (`concurrent.futures`) kümede yoksa işler sırayla çalışır.

## Dataiku işleri: önceden kalmış işin durdurulması; hata satırı olmayan başarısız iş

**Sorun.** Webapp'in arka ucu yeniden başlatılınca beklediği Dataiku işi durmaz, sahipsiz çalışmaya devam eder. Aynı çıktıyı kuran yeni iş bu sırada hemen başarısız olabilir; Dataiku günlüğünde «hata» sözcüğü geçen satır olmadığı için ekranda yalnız «FAILED» görünüyordu.

- **Önceden kalmış iş durdurulur** (`spark_is._onceki_isleri_durdur`): iş başlatılmadan önce aynı çıktıyı kuran ve hâlâ süren Dataiku işleri durdurulur (iş kilidi alındıktan sonra; başka bir çalışmanın süren işi kilitte yakalanır). Bütün Spark işleri için geçerlidir (özet, profil, baz tablo).
- **Hata özeti boş dönmez** (`spark_is.hata_ozeti`): Dataiku'nun kendi hata kaydı (mesaj ve ayrıntılı mesaj), başarısız adımın günlüğü; hata satırı yoksa günlüğün son satırları; günlük okunamıyorsa neyin okunamadığı ve adımların durumu. Başarısız işin Dataiku kimliği mesajın sonunda yazar.

Canlıda denenmedi: Dataiku'nun iş listesi alan adları (`def.outputs`, `state`) varsayımdır; okunamazsa durdurma atlanır ve iş yine başlatılır.

## Kaynak Tablolar: çok büyük tabloda kolon özeti (dosya bilgisi, örneklem, kategoriklerin tam veriden sayımı)

**Sorun.** 16,7 milyar satırlık tabloda tam tarama saatler sürer. Ölçülerin bir bölümü veriyi okumadan, bir bölümü tek kolon okuyarak, kalanı ancak bütün değerler okunarak hesaplanır; hepsini aynı adımda beklemek gerekmez.

**Ne zaman.** Tablonun satır sayısı örneklem büyüklüğünün (`tam_ozet.ORNEK_SATIR` = 100.000.000) iki katını aşıyorsa (`ozet_spark.ORNEK_KAT`). Daha küçük tabloda sıra eskisi gibidir.

**Sıra** (`ozet_spark.spark_ozet`; adımlar ve süreleri «Hesap Adımları» tablosunda):

1. Satır sayısı.
2. **Dosya bilgilerinden kesin ölçüler** (`_dosya_olculeri`, adım `dosya`): parquet dosyalarının sonundaki bilgilerden, veri okunmadan, tablonun tamamı için dolu değer sayısı (bütün kolonlar) ve en küçük / en büyük (tam sayı, ondalıklı sayı ve tarih tipi; `DOSYA_ARALIK_TIPLERI`). Spark 3.3 ve üstü gerekir (`spark.sql.parquet.aggregatePushdown`). Sorgu çalıştırılmadan önce planı denetlenir; hesap dosya bilgilerine indirilemiyorsa sorgu çalıştırılmaz (yoksa bütün veriyi okurdu). Bir dosya parçasında kolonun tamamı boşsa o kolonun aralığı atlanır. NaN olabilen tiplerde (float, double) boş oranı dosyadan alınmaz, çünkü dosya bilgisi NaN'ı boş saymaz.
3. **Örneklem** (`_ornekle`, adımlar `o_hazirlik`, `o_temel`, `o_dagilim`, `o_yuzdelik`): veri setinin dosyaları sıralı listenin tamamına eşit aralıklarla yayılarak seçilir (`_yayilmis`; başlangıç rastgele ama yeniden üretilebilir). Dosyalar listelenemiyorsa bütün satırlardan rastgele seçilir. Örneklemden ortalama, sapma, yüzdelik, farklı değer sayısı ve hangi kolonun kategorik olduğu çıkar.
4. **Kategorik kolonların bütün değerleri tablonun tamamından** (adım `t_dagilim`): örneklemde kategorik çıkan kolonların değerleri öteki tam tarama adımlarından önce sayılır. Örneklem bir değeri kaçırabilir (12 dönemden 6'sını görmek gibi); bu adımla değerler ve oranları kesinleşir. Sayımdan o kolonun bütün ölçüleri kurulur (`_sayimdan_ham`); kolon bir daha taranmaz.
5. Kalan kolonların ölçüleri tablonun tamamından (`temel`, `dagilim`, `yuzdelik`).

2-4. adımlardan biri başarısız olursa iş durmaz: adım «Atlandı» görünür (nedeni adımın altında), hesap kalan adımlarla sürer.

**Birleştirme** (`tam_ozet._spark_ozet_kur`): tablonun tamamından ölçüleri gelmiş kolon tamamından; gelmemiş kolon örneklemden (`ornekten: True`, ekranda mavi «Örneklem» çipi). Örneklemden gelen kolonda dosya bilgisindeki ölçüler yine tablonun tamamındandır (`kesin`: `bos`, `min`, `max`). Kategorik değerlerin oranı kolon başına doğru paydayla hesaplanır (`dagilim_payda`; dağılım dosyasında `payda`).

**Durdur.** Örneklem tamamlandıktan sonra «Durdur»a basılırsa Dataiku işi durdurulur (`spark_is.is_durdur`) ve özet o ana kadarki haliyle kalır (`ornek.yalniz`): kesinleşen kolonlar tamamından, kalanlar örneklemden ve işaretli. Başlık «tablonun tamamından hesaplandı» demez; hangi ölçülerin örneklemden olduğunu, örneklemin büyüklüğünü ve oranını yazar. Örneklem tamamlanmadan durdurulursa özet çıkmaz.

**Spark kaynağı** (`ozet.kaynak`): işin kaç yürütücü ve çekirdekle çalıştığı, tablonun dosya sayısı ve Spark sürümü adım tablosunun altında yazar. Tam tarama adımlarının süresini çekirdek sayısı belirler.

**Canlıda denenmedi.** Yerel Spark 3.5.1 ile sınandı. Ortamın Spark sürümü, S3 üzerindeki veri setinde dosya listesinin alınması ve dosya bilgisinden hesap, ve Dataiku işinin dışarıdan durdurulması canlıda görülmedi. Ondalık (decimal) ve metin tipinde en küçük / en büyük dosya bilgisinden gelmez.

**Görünüm düzeltmesi (ek).** «Hesap Adımları» tablosu bölümün tamamı kadar geniştir ve kolonları içeriğe göre açılır (süre kolonunda vurgu yoktur); önceki sürümde temel tablonun sabit kolon düzeni yüzünden durum çipleri «B…» diye kesiliyor, tablo yatay taşıyordu. Çalışan adım yalnız tabloda yazar (üstte ayrıca tekrar edilmez; orada geçen süre kalır). Spark kaynağı adım tablosunun üstünde kısa çiplerle durur. Örneklem başlığı kısaltıldı; örneklemin nasıl alındığı ipucunda.

## Kaynak Tablolar: Spark webapp sürecinin içinden (Dataiku işi açılmaz)

**Sorun.** Kolon özeti Spark ile Dataiku işi (job) olarak çalışınca her iş proje ekibine bildirim gönderiyordu.

**Yeni yol** (`fe_agent/spark_surec.py`, `tam_ozet.spark_surec_ozet`): Spark oturumu webapp'in kendi sürecinde açılır (`oturum`; süreçte tek oturum, yeniden kullanılır), veri seti Spark tablosu olarak açılır (`tablo`: önce Dataiku'nun kendi okuyucusu, olmazsa veri setinin parquet dosya yolu) ve aynı hesap (`ozet_spark.spark_ozet`) çalışır. Dataiku işi, recipe ve çıktı klasörü kullanılmaz; değerler dosya yoklanmadan, doğrudan gelir. «Durdur» çalışan Spark hesaplarını iptal eder (`durdur`); oturum açık kalır.

**Başarısız olursa** (`spark_surec.SurecHatasi`): Dataiku işi kendiliğinden AÇILMAZ ve tablo webapp tarafından okunmaz. Ekranda hangi aşamada kaldığı, Python hatasının tamamı ve ortam bilgisi (Python ve pyspark sürümü, `SPARK_HOME`, `PYSPARK_SUBMIT_ARGS`'ın tanımlı olup olmadığı; değeri yazılmaz, içinde erişim anahtarı olabilir) açık durur. «Dataiku İşiyle Hesapla» düğmesi aynı hesabı iş olarak başlatır (`ozet` işlemi, `yol: "is"`); «Yeniden Hesapla» yine webapp sürecinden dener.

**Yerel kip sınırı.** Spark yalnız yerel kipte açıldıysa (küme yapılandırması yok) 50.000.000 satırdan büyük tablo hesaplanmaz (`spark_surec.YEREL_EN_COK_SATIR`): hesap webapp'in çalıştığı sunucunun işlemcisini tüketirdi.

**Canlıda denenmedi.** Dataiku'da webapp sürecinden Spark oturumu açmak belgelenmiş bir yol değil; ortamda pyspark'ın sürecin yolunda olup olmadığı, hangi Spark yapılandırmasının geçerli olacağı ve Dataiku okuyucusunun bu süreçte çalışıp çalışmayacağı ilk denemede görülecek. Baz tablonun oluşturulması (tarif) hâlâ Dataiku işi olarak çalışır.

**Hazırlık (ekrana bağlı değil).** `llm.koken_cikar` ve açıklama isteminde KÖKEN kuralı eklendi; tabloyu üreten koddan kolon kökeni çıkarma özelliğinin dil modeli tarafıdır, sayfa tarafı henüz yazılmadı.

**pyspark'ın bulunması (ek).** Canlıda ilk denemede webapp sürecinin Python ortamında pyspark yoktu ve `SPARK_HOME` tanımlı değildi. `spark_surec._pyspark` artık sırayla şunlara bakar: sürecin yolu, `DKU_PYSPARK_PYTHONPATH`, `SPARK_HOME` / `DKU_SPARK_HOME`, Dataiku'nun Spark ayar dosyası (`<veri dizini>/bin/env-spark.sh`). Hata ayrıntısındaki ortam satırı Spark ve konteynerle ilgili ortam değişkenlerinin adlarını (değerleri değil) ve ayar dosyasının bulunup bulunmadığını da yazar.

## Kaynak Tablolar: tablonun kökeni (üreten kodlar ve en baştaki tablonun sözlüğü)

**Sorun.** Sayfadaki tablo çoğu zaman başka tablolardan üretilmiştir (X → Y → Z → A) ve sözlüğü yalnız en baştaki tablonun (X) vardır. Tablo notu 600 karakterdi (kod sığmaz) ve sözlük yalnız tablonun kendi kolon adlarıyla eşleşiyordu (adı değişmiş ya da türetilmiş kolonu bulamıyordu).

**Ne yapılır** (`fe_agent/koken.py`; ekran: Tablo Açıklaması bölümünde «Köken» kutusu):

1. Kullanıcı tabloyu üreten kodları (SQL, Spark SQL, PySpark) üretim sırasıyla yapıştırır ve en baştaki tablonun sözlüğünü seçer (`kaydet`). En çok 8 kod; bir kod 30.000, toplam 60.000 karakter. Sözlükten yalnız kodlarda ya da tablonun kolonlarında adı geçen kolonların tanımı alınır.
2. «Kökeni Çıkar»: dil modeli koddan her kolonun hangi kaynak kolon(lar)dan, hangi işlemle üretildiğini çıkarır (`llm.koken_cikar`; 30'ar kolonluk gruplarla, arka planda).
3. Kaynak kolonun tanımını KOD bulur (kaynak sözlükte ad eşleşmesi); dil modeli sözlük metni üretmez.
4. Kolon açıklaması yazılırken köken ve kaynak tanım dil modeline gider (`kaynak_sayfa._profil_zenginlestir`, `llm._profil_satiri`, açıklama kurallarında KÖKEN maddesi). Kökenden yazılan açıklamanın kaynağı «Köken + dil modeli». Tablo açıklaması yazılırken de kodlar gider.

**Denetim (dil modelinin yazdığı olduğu gibi kabul edilmez).** Kaynak kolon adı kodlarda geçmiyorsa atılır. İşlem metnindeki sayı kodlarda geçmiyorsa işlem metni atılır. Koddan izlenemeyen kolon «Kökeni izlenemedi» olarak kalır, uydurulmaz.

**Elle düzeltme.** Her kolon satırında «Düzelt» / «Köken Yaz»: kullanıcının yazdığı köken kesindir, dil modeli değiştirmez ve yeniden çıkarmada sorulmaz.

**Güncellik.** Kodlar ya da kaynak sözlük değişirse eski eşleme ekranda kalır ama «güncel değil» görünür ve açıklamalara gitmez (elle yazılanlar hariç); «Kökeni Yeniden Çıkar» günceller.

**Kayıt.** Taslakta tablo kaydının `koken` alanı; tablo hafızasında da saklanır (aynı tablo başka bir çalışmaya eklenince kodları ve eşlemesiyle geri gelir). Kodların tamamı sayfanın genel cevabında taşınmaz; düzenleme kutusu açılınca ayrı okunur (`koken_oku`). Sayfa istekleri: `koken_kaydet`, `koken_oku`, `koken_cikar`, `koken_duzelt` (işlem metni `islem_metni` alanında), `koken_sil`.

**Canlıda denenmedi.** Dil modelinin uzun kodu girdi sınırına sığdırıp sığdıramayacağı ve köken çıkarımının gerçek kodlardaki doğruluğu ortamda görülecek. Testlerde dil modeli taklit edildi.

**Spark webapp içinde: canlıdaki sonuç.** Ortamda webapp'in arka ucu Kubernetes üzerinde bir konteynerde çalışıyor (`DKU_CONTAINER_EXEC`, `KUBERNETES_*`). Dataiku'nun Spark dizini ortam değişkenlerinde tanımlı (`DKU_SPARK_HOME`, `DKU_PYSPARK_PYTHONPATH`) ama o dizin konteynerin içinde yok; bu yüzden Spark webapp içinden çalıştırılamıyor. `spark_surec._pyspark` bu durumu tanır (`konteynerde`) ve nedenini açık yazar. Bu ortamda Spark hesabı yalnız «Dataiku İşiyle Hesapla» ile çalışır.

**Spark yolu seçimi (ek).** Spark webapp sürecinde açılamıyorsa (`spark_surec.kullanilabilir` yanlış: pyspark sürecin yolunda yok ve Spark dizini bu makinede / konteynerde yok) o yol hiç denenmez; kolon özeti doğrudan Dataiku işi olarak çalışır ve hata kutusu çıkmaz. Canlıdaki ortam böyle. Spark süreçte açılabilir görünüp de çalışmazsa önceki davranış sürer (hata kutusu ve «Dataiku İşiyle Hesapla»).

## Kaynak Tablolar: tarih kolonlarının takvimi

**Ne için.** Zaman pencerelerini (son N gün / ay) kurmak için verinin hangi tarihten hangisine uzandığı, günlük mü aylık mı olduğu ve arada eksik gün / ay olup olmadığı bilinmelidir. Kolon özeti tarih kolonunda yalnız en erken ve en geç tarihi veriyordu; tam sayı yazılmış tarih (YYYYAAGG) sayı sanılıyordu.

**Spark adımı** (`ozet_spark.spark_ozet`, adım `takvim`): tarih niteliğindeki her kolon için tablonun tamamından gün başına satır sayısı (kolon başına tek sayım; en çok 40.000 farklı gün). Tarih niteliği (`takvim_bicimi`): tarih tipi, tarih yazılı metin, en küçük ve en büyük değeri geçerli bir tarih olan YYYYAAGG / YYYYAA tam sayı. Kategorik çıkan dönem kolonu ayrıca taranmaz (değerlerinin sayımı zaten var). Çok büyük tabloda adım kategoriklerin sayımından hemen sonra, öteki tam tarama adımlarından önce çalışır; küçük tabloda ölçülerden sonra.

**Özet** (`tam_ozet.takvim_ozeti`, `_takvim_uygula`; bütün sayılar kodla): düzey (günlük / aylık: dönem biçimi ya da her ayda tek gün), ilk ve son gün, farklı gün ve ay sayısı, aralıktaki eksik gün ve eksik aylar, bir aydaki en az / en çok satır, saat bilgisi olup olmadığı, tarih olmayan ya da 1900 - 2100 dışı satır sayısı (9999-12-31 gibi açık uçlu işaret tarihleri aralığa katılmaz). Tam sayı yazılmış tarih kolonu, değerlerinin en çok %1'i geçersizse sayı değil tarih kaydı olur (ortalama ve yüzdelik yazılmaz). Örneklemin değer sayımından takvim çıkarılmaz (örneklem dönem kaçırmış olabilir).

**Saklama ve istek.** Gün sayıları özetle birlikte ayrı dosyada (`takvim`) ve özet hafızasında durur; `takvim` isteği yıl, ay ve (günlük kolonda en yeni 1.100) gün dökümünü verir (`kaynak_sayfa.takvim`, `tam_ozet.takvim_dokumu`). Kolon açıklaması yazılırken tarih kolonunun takvim satırı dil modeline gider (`takvim_metni`).

**Sınır.** Takvim yalnız Spark yolunda sayılır; veritabanı ve okuma yollarında yalnız kategorik dönem kolonunun takvimi çıkar.

**Ekran.** Tarih Kolonları tablosunda «Düzey» (Günlük / Aylık), «Eksik» (gün ve ay) ve «Takvim» sütunları; Kategorik Kolonlar tablosunda dönem kolonu için «Takvim» sütunu. Sütunlar yalnız gruptaki kolonlardan birinin takvimi varsa çizilir (kolon tanımının üçüncü öğesi koşuldur). «Takvimi Gör»: özet satırı, eksik aylar (sarı çipler) ve Yıl / Ay / Gün dökümü (satır, oran, çubuk); aylık kolonda Gün düzeyi yoktur.

## Kaynak Tablolar: özetleme adımında gün pencereleri

**Sorun.** Özetleme adımı yalnız ay cinsinden pencere alıyordu («son N ay»); 3, 7, 14 günlük değişkenler üretilemiyordu.

**Yeni.** `zaman.gun_pencereler`: «son N gün», referans gününden önceki N gündür; referans günü girmez (ay penceresindeki kuralın aynısı: gözlem anında bilinmeyen veri değişkene sızmasın). Ay ve gün pencereleri aynı adımda birlikte yazılabilir (toplam en çok 8 pencere; gün penceresi en çok 3.660 gün). Değişken adı `…_7G`, açıklaması «Son 7 günde (referans günü hariç) …»; ikisi de kodla yazılır.

**Koşul.** Olay ve referans tarihi gün içermelidir (tarih ya da YYYYAAGG); YYYYAA dönem kolonuyla gün penceresi kurulamaz, nedeni kullanıcıya söylenir.

**Hesap.** Gün farkı Jülyen gün numarasıyla bulunur (`adim_donusum.gun_no`, `_gun_sql`, `_gun_pandas`): yalnız toplama, çarpma ve FLOOR kullanır; her veritabanında, Spark SQL'de ve pandas'ta aynı sonucu verir (sqlite ve yerel Spark SQL ile pandas'a karşı sınandı). SQL'de gün farkı iç sorguda bir kez hesaplanır (`AMP_GUN_FARK`), her değişkende yinelenmez. Denetimdeki «pencere içinde kalan satır» ay penceresi yoksa en uzun gün penceresine göre sayılır.

**Ekran.** Zaman Pencereleri kutusunda «Pencereler (gün)» alanı; değişken sayacı gün pencerelerini de sayar.

**Sınır.** Saat, gün farkına girmez (takvim günü farkıdır). Gerçek veritabanlarında (Oracle, SQL Server) çalıştırılmadı; yalnız üretilen SQL'in biçimi sınandı.

## Kaynak Tablolar: kökende yapıştırılan değişken açıklamaları, genel açıklama; daha geniş yazma alanları

**Sorun.** Kaynak değişkenlerin açıklamaları yalnız bir sözlük dosyası / veri seti olarak verilebiliyordu; kullanıcının elindeki açıklamaları ve genel bilgiyi yazabileceği bir yer yoktu. Yazma alanları dardı (tablo notu 2 satır, 600 karakter).

**Köken kutusunda iki yeni alan** (`koken.kaydet`: `tanim_metni`, `genel`):
- **Kaynak Değişkenlerin Açıklamaları:** her satırda bir değişken, «AD: açıklama». Ayraç olarak sekme, iki nokta, eşittir, noktalı virgül, dikey çizgi, tire ya da çok boşluk; Excel'den kopyalanan çok hücreli satırda açıklama en uzun hücredir. Kod ayrıştırır (`koken.tanim_ayristir`); okunan değişken ve okunamayan satır sayısı ekranda yazar (okunamayan sarı). En çok 80.000 karakter. Aynı değişken hem sözlükte hem burada varsa buradaki geçerlidir.
- **Genel Açıklama:** kaynak veriler ve tablonun nasıl üretildiği hakkında serbest metin (en çok 8.000 karakter). Dil modeline kesin bilgi olarak gider: köken çıkarımına, tablo açıklamasına ve kolon açıklamalarına.

**Kod vermeden de çalışır.** Yalnız değişken açıklamaları ya da genel açıklama kaydedilebilir. Kökeni çıkarılmamış bir kolonla aynı adlı kaynak değişkenin açıklaması varsa o açıklama kolon satırında görünür («Kaynak açıklama») ve kolon açıklaması yazılırken dil modeline gider (`koken.profil`: `ayni_ad`).

**Güncellik.** Eşleme koddan çıkar: yalnız kodlar değişince «güncel değil» olur; sözlük ya da açıklamalar değişince olmaz.

**Daha geniş yazma alanları.** Tablo notu 5 satır ve 4.000 karakter (önce 2 satır, 600); kolon notu 1.000 karakter (önce 400); köken kod kutusu 16 satır (önce 8). Dil modeline tablo notlarının en yenilerinden toplam 12.000 karakter gider (`llm.TABLO_NOT_BUTCE`).

## Kaynak Tablolar: kod alanı ekrandan kaldırıldı; kutu «Kaynak Bilgisi» oldu

Kullanıcı isteğiyle tabloyu üreten kodların yazıldığı alan, «Kökeni Çıkar» düğmesi ve kolon satırlarındaki köken düzeltme ekrandan kaldırıldı. Kutunun adı «Kaynak Bilgisi (İsteğe Bağlı)»: kaynak sözlük seçimi, «Kaynak Değişkenlerin Açıklamaları» (14 satır) ve «Genel Açıklama» (8 satır). Çipler: kaynak sözlük, okunan değişken, okunamayan satır, genel açıklama, aynı adlı kaynak açıklaması olan kolon sayısı. Kolon satırında yalnız aynı adlı kaynak değişkenin açıklaması görünür («Kaynak açıklama»); o açıklamadan yazılan kolon açıklamasının kaynağı «Kaynak açıklama + dil modeli».

Arka uçtaki kod / eşleme işlevleri (`koken.baslat`, `koken.duzelt`, `llm.koken_cikar`, `koken_cikar` ve `koken_duzelt` istekleri) çalışır durumda ama ekrandan çağrılmaz. `koken_kaydet` isteği kod taşımaz; kayıtlı kod varsa korunur (`koken.kaydet`: `kodlar=None`).

## İskelet: anahtar ve tekrar denetimi tablonun tamamında (Spark)

- **Ne:** Dataiku veri seti büyükse (motor seçimi Spark diyorsa) anahtar / tekrar denetimi artık ilk satırlarla değil,
  tablonun **tamamında** bir Dataiku Spark işiyle hesaplanır.
- **Nasıl:** `fe_agent/sorgu_spark.py` (yeni) yalnız okuma sorgularını (tek `SELECT`; `;` ve başka komut reddedilir) geçici
  görünüm (`T0`) üzerinde Spark SQL ile çalıştırır; sonuç `AMP_SORGU` klasörüne `sonuc.json` olarak yazılır (en çok 5.000
  satır). İş tanımı: `spark_is.ISLER["sorgu"]` (recipe `compute_AMP_SORGU`, istek değişkeni `amp_sorgu_istek`).
  `iskelet.denetle(plan, sahip)` → `denetle_spark`.
- **Ekranda:** denetimin kapsamı yazar: tablonun tamamı (Spark) / veritabanı / ilk satırlar. Spark işi çalıştırılamazsa
  ilk satırlarla hesaplanır; tamamı olmadığı ve nedeni sonuçta yazar.
- **Canlıda denenmedi:** yerel Spark ile test edildi; Dataiku'da iş olarak henüz çalıştırılmadı.

## Kolon özeti: başka çalışmada süren iş durdurulur, burada çalışır

- **Sorun:** Özet işi proje genelinde aynı anda tek çalışabiliyor (tek recipe, tek çıktı). Başka bir çalışmada iş
  sürerken yeni çalışmada özet istenince iş reddediliyor, tablo webapp tarafından okunmaya başlıyordu (yavaş yol).
  O çalışmadaki işin sonucu bu çalışmaya zaten gelemez.
- **Yeni:** `spark_is.calistir(..., devral=True)` (yalnız özet işi): kilit başka bir çalışmadaysa **devralınır**; o
  çalışmanın süren Dataiku işi durdurulur (`_onceki_isleri_durdur`), iş burada baştan başlar. Kilit hangi tablo için
  olursa olsun devralınır (çıktı ortak olduğu için iki iş aynı anda çalışamaz).
- **Devralınan çalışmada:** iş «durduruldu» olur; tablo webapp tarafından okunmaya **kalkılmaz**. Örneklem özeti
  tamamlanmışsa sonuç olarak o kalır. Devralınan çalışma kilidi bırakamaz (`_kilit_birak` yalnız sahibinde çalışır).
- **Diğer işler** (baz tablo, sorgu vb.) eski davranışta: kilit başka çalışmadaysa reddedilir.
- `spark_is.kilit_bilgisi(is_adi)`: kilidi kimin tuttuğu.

## Kaynak Tablolar: Dil Modelinin Baz Tablo Önerisi (Birleştirme, bölüm 02)

- **Ne:** Birleştirme sekmesinde yeni bölüm. Dil modeli eklenen tabloların bilgisine ve kullanıcının yazdıklarına bakarak
  baz tabloya giden **adımları** önerir (düzeltme: süzgeç / tekilleştirme; özetleme: anahtar, ölçüler, değer kırılımı,
  gün ve ay pencereleri; birleştirme). Kullanıcı yazar, öneri yeniden yazılır; beğenilen adım «Adım Olarak Ekle» ile
  «Adımlar» bölümüne eklenir (orada denetlenir, düzenlenir, baz tabloya girer). Bölüm numaraları kaydı: İskelet 03,
  Adımlar 04, Baz Tablo 05.
- **Dil modeline giden** (`baz_oneri.bilgi_metni`, `mevcut_metni`): tablo açıklaması, kaynak bilgisi, satır sayısı; her
  kolonun türü, farklı değer sayısı, boş oranı, tarih biçimi, **takvimi**, kategorik değerleri (en sık), açıklaması;
  sayfadaki iskelet ve adımlar; kullanıcının yazdıkları (birikir); bir önceki öneri. Kimlik benzeri / kişisel veri
  kolonlarının değerleri gitmez. Sayıların hepsi kolon özetinden (kod hesapladı).
- **Dil modeli yalnız seçer, kod doğrular** (`baz_oneri.isle`): her adım sayfadaki adımlarla aynı doğrulamadan geçer
  (`adim_birlestirme.adim_dogrula`); geçmeyen «Alınamaz» görünür (nedeniyle), eklenemez.
  - süzgeç / kırılım değeri: kolonun tabloda görülen değerlerinden ya da kullanıcının yazdıklarından olmalı
  - pencere: hazır seçeneklerden (gün 3, 7, 10, 14, 30, 60, 90; ay 1, 2, 3, 6, 12) ya da kullanıcının yazdıklarından
  - tarih biçimi kolon özetinden; referans kolonu yoksa referans tarihi kodla: verideki en son günün ertesi (aylık
    veride son ayın ertesi ayının ilk günü; takvimden)
  - «Ne Yapar» metni ve üretilecek değişken sayısı kodla
  - yorum / gerekçe / sorularda dil modeline verilmeyen bir sayı varsa o cümle atılır
- **İstekler:** `baz_oneri_yaz` (`not`), `baz_oneri_ekle` (`no`; yoksa alınabilenlerin hepsi), `baz_oneri_sil`,
  `baz_oneri_not_sil`. Kayıt: taslakta `baz_oneri` (`notlar`, `oneri`). Dil modeli çağrısı: `llm.baz_tablo_oner`.
- **Sınırlar:** öneri yalnız sistemin uygulayabildiği üç adım türünü içerir; oran (bölme) türü değişkenler bu aşamada
  değil, kural tabanlı değişken üretiminde. Kolon özeti olmayan tabloda öneri değersiz ve takvimsiz yazılır (ekranda
  uyarı). **Canlıda gerçek dil modeliyle denenmedi** (testte dil modeli taklit edildi).

## Kaynak Tablolar: «Kaynak Bilgisi» kutusu tamamen kaldırıldı

Kullanıcı isteğiyle tablo sekmesindeki «Kaynak Bilgisi (İsteğe Bağlı)» kutusu (kaynak sözlük, kaynak değişkenlerin
açıklamaları, genel açıklama) ve kolon satırındaki «Kaynak açıklama» notu kaldırıldı. Arka uçta da kaldırıldı:
`fe_agent/koken.py` silindi; `koken_*` istekleri, alandaki `koken` / `koken_is`, dil modeli istemlerindeki KÖKEN /
KAYNAK AÇIKLAMA kuralı ve blokları, `llm.koken_cikar` yok. Daha önce kaydedilmiş kaynak bilgisi taslakta durur ama
hiçbir yerde kullanılmaz (açıklamalara ve baz tablo önerisine gitmez). Bu belgenin önceki bölümlerinde köken / kaynak
bilgisi hakkında yazanlar geçersizdir.

## Kaynak Tablolar: bölüm sırası, tablonun rolleri, kolon özetinin kullanıcı başlatınca hesaplanması

- **Sıra:** tablo sekmesinde 01 İlk 20 Satır, 02 Tablo Açıklaması (eskiden tersiydi), 03 Kolon Özeti, 04 Kolon Açıklamaları.
- **Roller** (`kaynak_sayfa.ROLLER`, `roller`, `roller_kaydet`; istek `roller_kaydet`): tablo açıklamasının altında dört
  alan: Dönem (tek kolon), Segment, Tekil Kimlik (en çok 6 kolon), Hedef (tek kolon). Her alanda kolon seçilir ya da
  «Yok (oluşturulacak)» denir; seçim hemen kaydedilir. Roller tabloya aittir: tablo hafızasına yazılır, başka çalışmada
  geri gelir. Dil modelinin baz tablo önerisine gider («yok» olan «oluşturulacak» diye).
- **Kolon özeti kendiliğinden hesaplanmaz.** Tablo eklenince (ve tariften yüklenince) yalnız hafızadaki özet gelir
  (`ozet_baslat(..., yalniz_hafiza=True)`; sayfanın kendi isteği `hafiza: 1`). Hesap, tablo açıklaması yazılıp dört rol
  cevaplandıktan sonra kullanıcı «Özeti Hesapla»ya basınca başlar; eksik varken düğme kapalıdır ve eksikler yazar
  (`ozet_eksikleri`; `ozet` isteği eksikle gelirse reddedilir).
- **Örneklem** (`ozet_spark._ornekle`): seçilen dosyaların tamamı örneklemdir; hedef (100 milyon) en az satırdır, tam o
  sayıya seyreltilmez (dosyalar büyükse örneklem daha büyük olur).
- **Yapılmadı:** rollerde «yok» denen bilginin (dönem, segment, tekil kimlik, hedef) oluşturulması; örneklemin dönem /
  segment kolonlarına göre katmanlanması (roller şimdilik örneklem seçimini etkilemez).

## Kolon özeti: örneklem dönem ve segmente göre seçilir; örneklem fiziksel veri seti olarak yazılabilir

- **Katmanlı örneklem** (`ozet_spark.katman_sec`, `_katman_haritasi`, `_ornekle(..., katman, bilgi)`; yöntem "katman"):
  kullanıcı tablonun Dönem ve / veya Segment kolonlarını söylediyse (roller) örneklem dosyaları bunlara göre seçilir.
  1. Harita: tek tarama, yalnız dönem ve segment kolonları: dosya × dönem × segment başına satır sayısı. Dönem ay
     düzeyine indirilir (tarih → YYYY-AA; YYYYAAGG sayısı → YYYYAA).
  2. Her dönemden dosya: o dönemi içeren dosyalardan eşit aralıklarla (dönem başına en az bir dosya).
  3. Her dönem × segment hücresi: örneklemdeki payı hedef oranın yarısından (`KATMAN_EN_AZ_ORAN`) azsa o hücreyi en çok
     içeren dosyalar eklenir.
  Seçim dosya düzeyindedir; örneklem hedeften (100 milyon) büyük olabilir. Harita çok büyükse ya da kurulamazsa eski
  seçime (dosya listesine eşit aralıklarla) düşülür; nedeni ekranda yazar.
- **Ekranda:** Kolon Özeti bölümünde «Örneklemin Dağılımı»: dönem ve segment başına tablodaki satır, örneklemdeki satır,
  oran (sayılar haritadan, kesin). Örneklemde hiç satırı olmayan değer kırmızı.
- **Örneklem veri seti** (`fe_agent/ornek_spark.py` yeni; `spark_is.ISLER["ornek"]`; `kaynak_sayfa.ornek_olustur`; istek
  `ornek_olustur`): «Örneklem Veri Setini Oluştur» özetin seçtiği örneklemin aynı dosyalarını okuyup `<TABLO>_ORNEK`
  adlı Dataiku veri seti olarak yazar (Dataiku işi; recipe `compute_<TABLO>_ORNEK`, sonuç klasörü `<TABLO>_ORNEK_SONUC`).
  Veri seti kaynak tablonun bağlantısında kurulur. Örneklemin dosya listesi özette `ornek_dosyalar` olarak saklanır
  (ekrana gitmez). Düğme yalnız özetinde örneklem olan (çok büyük) Dataiku veri setinde görünür.
- **Canlıda denenmedi:** yerel Spark ile test edildi. Harita taramasının 16,7 milyar satırdaki süresi ölçülmedi.

## Kaynak Tablolar: «yok» denen dönem / segment / hedefin oluşturulması

- **Yeni kolonlar** (`adim_donusum`: `turet_dogrula`, `_turet_sql`, `_turet_pandas`, `turet_metni`): düzeltme adımının
  beşinci işlemi `turet`. Kaynak kolonlardan satır satır hesaplanır (süzme, doldurma ve tekilleştirmeden sonra); çıkışın
  sonuna eklenir; sonraki adımlarda anahtar / ölçü / kırılım olarak kullanılabilir. SQL ve pandas aynı sonucu verir.
  - `donem`: tarih (ya da YYYYAAGG) kolonundan YYYYAA sayısı.
  - `segment`: bir kolona sıralı kurallar (`{islem, deger, ad}`); ilk uyan kuralın adı, hiçbiri uymazsa `diger`.
  - `hedef`: koşulların hepsi sağlanıyorsa 1, değilse 0.
- **Formda:** Adımlar > düzeltme adımı > «Yeni Kolonlar (Dönem, Segment, Hedef)».
- **Rollerden:** tablo sekmesinde «Yok (oluşturulacak)» denen rolün yanında düğme çıkar; Birleştirme sekmesinde ilgili
  adımın formunu dolu açar (adım orada kaydedilir):
  - Dönem / Segment «Oluştur», Hedef «Kuralla Oluştur»: tablo kaynaklı `<TABLO>_EK` düzeltme adımı (varsa aynı adıma
    eklenir).
  - Hedef «Başka Tablodan Al»: `<TABLO>_HEDEF` birleştirme adımı (soldaki bütün satırlar kalır). Anahtarın sol tarafı
    tablonun rollerinden gelir (dönem, segment, tekil kimlik); sağ tablo seçilince karşısı aynı roldeki (yoksa aynı adlı)
    kolonla dolar. Eşleşmeler formda değiştirilebilir (yalnız dönem ya da dönem + segment ile birleştirmek mümkün).
- **Yapılmadı:** adım kaydedilince rolün kendiliğinden üretilen kolona bağlanması (rol «yok» olarak kalır); anahtarda
  tekil kimlik yokken uyarı; tekil kimliğin oluşturulması.

## Kaynak Tablolar: 00 Konfigürasyon (kolon seçimi ve roller)

- **Sıra:** tablo sekmesinde 00 Konfigürasyon, 01 İlk 20 Satır, 02 Tablo Açıklaması (yalnız açıklama), 03 Kolon Özeti,
  04 Kolon Açıklamaları.
- **Kolon seçimi** (`kaynak_sayfa.kolon_secim`, `kolon_secim_kaydet`, `_etkin_kolonlar`; istek `kolon_secim_kaydet`):
  «Bütün kolonlar kalsın» / «Yalnız seçtiklerim kalsın» / «Seçtiklerim çıkarılsın». «Uygula» ile kaydedilir. Seçim
  tablonun çalışılan kolonlarını (`t["kolonlar"]`) belirler; bütün kolonlar `t["tum_kolonlar"]`da durur. Çıkarılan kolon:
  ilk satırlarda, kolon açıklamalarında, adımların kaynak kolonlarında ve baz tablo önerisinde görünmez; kolon özetinde
  **hesaplanmaz** (Spark işi yalnız kalan kolonları okur); örneklem veri setine yazılmaz. Rol olarak seçili kolon
  çıkarılamaz. Seçim tabloya aittir: tablo hafızasına yazılır.
- **Roller** konfigürasyona taşındı; dönem ve hedef dahil her rolde birden çok kolon seçilebilir (en çok 6). Birden çok
  dönem kolonu örneklem seçiminde birlikte tek dönem sayılır.
- **Birden çok kolonlu rol:** kolonlar birleştirilmez, veri değişmez; işlemler onları birlikte tek kolonmuş gibi
  kullanır (örneklemde bileşik dönem / segment; hedef birleştirmesinde her kolon ayrı anahtar eşleşmesi).
- **Seçim biçimi (güncel):** kolonlar tıklanır çiptir (yeşil = kalıyor, üstü çizili = çıkarıldı); «Uygula» düğmesi yok,
  tıklama hemen kaydedilir ve 01 ve sonrası o anda güncellenir. Tür değiştirilince aynı kolonlar öbür yazımla saklanır.
  Kalan son kolon çıkarılamaz. Kaynak tablo değişmez.
- **Rol sırası:** Tekil Kimlik, Hedef, Dönem, Segment (`kaynak_sayfa.ROLLER`).
- **Kullanılan ve Çıkarılan Kolonlar tablosu** (konfigürasyonda, seçimin altında; `kolon_secim(t)["durum"]`,
  `"kullanilan"`, `"cikarilan"`): tablonun bütün kolonları, tipi ve durumu (yeşil «Kullanılıyor», gri «Çıkarıldı»);
  rolü olan kolonda rolün adı mavi çip. Her seçimde güncellenir; seçim hafızadan geldiyse onunla dolu gelir.

## Kaynak Tablolar: tablo sekmesinin güncel sırası

00 Konfigürasyon (yalnız kolon seçimi ve kullanılan / çıkarılan kolonlar tablosu), 01 İlk 20 Satır, 02 Tablo Açıklaması,
03 Kolon Açıklamaları, 04 Tekil Kimlik, Hedef, Dönem ve Segment (roller; kendi bölümü), 05 Kolon Özeti. Önceki
bölümlerde yazan sıra ve numaralar geçersizdir.

## Gösterge Paneli (soldaki sayfa açıldı)

- **Ne:** kullanıcının kurduğu panolar (`fe_agent/gosterge.py`; uç `/gosterge_islem`; arayüz `app.js` sonundaki `gp*`
  işlevleri, stiller `.gp-*`). Liste: pano kutuları ve kırmızı çizgili «+» kutusu (sıfırdan pano). Pano: solda gruplu
  analiz paleti, sağda kart ızgarası.
- **Kartlar:** paletten sürüklenip bırakılır (bir kartın üstüne bırakılırsa önüne girer) ya da tıklanır; kolonları
  kartın içinden seçilir («Veri» düğmesi yeniden açar). Başlığından sürüklenince yeri, sağ alt köşesinden çekilince
  boyutu (1-4 sütun, 1-3 satır; ok tuşlarıyla da) değişir; her değişiklik hemen kaydedilir.
- **Kayıt:** `/_gosterge_panelleri/dizin.json` ve `<id>.json` (çalışmadan bağımsız).
- Veri kaynağı, analiz türleri, süzme ve kart adları: aşağıdaki bölüm.

## Gösterge Paneli: tam veri hesabı, analizler, süzme kartları

- **İlke:** pano BOŞ açılır; analizleri, süzmeleri ve kart adlarını kullanıcı ekler (hazır pano / hazır süzme yok).
- **Tam veri hesabı (küp):** `fe_agent/gosterge_spark.py`, Spark işi `pano` (`spark_is.ISLER["pano"]`, recipe
  `compute_AMP_PANO`, çıktı klasörü `AMP_PANO`). Tablo BİR KEZ, TAMAMIYLA taranır; dönem (ay) ve HER segment kolonu
  başına her kolonun sayımları çıkar: sayısal kolonda aralık (kova) sayımları, toplam, en küçük, en büyük, Σx², Σx³, Σx⁴;
  kategorik kolonda değer sayımları; tarih kolonunda ay sayımları; diğerlerinde (kimlik benzeri, kişisel veri, serbest
  metin) yalnız dolu satır. Kolonların türü ve sayı kolonlarının aralığı (%1 - %99) önce küçük bir parçada (en çok 8
  dosya) tanınır; sayımların hepsi tablonun tamamındandır. Sonuç tablonun kalıcı hafızasına yazılır
  (`gosterge._kup_yolu`).
- **Neye göre:** kalan kolonlar (00 Konfigürasyon) ve tablonun dönem / segment rolleri (04). Bunlar değişirse panoda
  «Kolon seçimi ya da roller değişti» çıkar; «Yeniden Hesapla» ile yenilenir. Tekil kimlik rolündeki ve adı kişisel veri
  diyen kolonlar yalnız dolu sayımıyla girer.
- **Analizler (palet, 33 tür; gruplar akordiyon: aynı anda bir grup açık; tanımları `gosterge.PALET`):**
  Tek Sayı: sayı kutusu (satır, kolon, farklı değer, dolu, boş oranı, ortalama, medyan, en küçük, en büyük, toplam,
  standart sapma). Sayısal Kolon: histogram, yoğunluk, kümülatif dağılım, kutu grafiği, yüzdelik tablosu, özet
  istatistikler (çarpıklık, basıklık dahil), aykırı değerler. Kategorik Kolon: çubuk, pasta, pareto, ağaç haritası,
  frekans tablosu. Zaman: sütun, çizgi, alan, kümülatif satır, aylık değişim, zamana göre ölçü. İki Kolon: saçılım (ve
  korelasyon), ısı haritası, gruplara göre ölçü, aralıklara göre ölçü, aralıklara göre oran, gruplara göre kutu grafiği,
  yığılmış sütun, yüzde yığılmış sütun, çapraz tablo, korelasyon matrisi. Tablo Geneli: boş oranları, kolon özeti tablosu, kolon türleri. Süzme: süzme kartı.
- **İki kolonlu analizler:** kolonlardan biri dönem ya da segment kolonuysa küpten doğrudan çizilir. Değilse o kolon
  çifti ilk kez istenince kartta «Hesapla» çıkar: yalnız o iki kolon tablonun tamamında taranır ve küpe eklenir
  (`gosterge_spark.cift`). Korelasyon matrisi de istenince bir kez hesaplanır (`gosterge_spark.korelasyon`; en çok 12
  sayısal kolon).
- **Aralıklı analizler (bir kolon aralıklara bölünür, diğeri izlenir):** «Aralıklara Göre Ölçü»: sayısal kolonun her
  aralığında diğer sayısal kolonun ortalaması / medyanı / toplamı (çizgi) ve iki kolonun korelasyonu (biri artarken
  diğeri azalıyor mu). «Aralıklara Göre Oran»: her aralıkta (ya da kategori / ay başına) ikinci kolonun SAYILAN değerinin
  payı (ör. 1'lerin oranı); sayılan değer karttan seçilir, seçilmezse «1», o da yoksa en az görülen değer. Aralık
  sınırları YUVARLAK sayılara oturur (`gosterge_spark.kova_plani`: genişlik 1, 2, 2.5, 5 × 10^k; 0 - 10.000 - 20.000
  gibi); karttan «Aralık Sayısı» (en çok 5 / 10 / 20) seçilir, küpteki komşu aralıklar birleştirilir. Kullanıcının kendi
  sınırlarını yazması (ör. tam 10.000 / 25.000 / 60.000) YOK.
- **Süzme kartları:** paletten «Süzme» eklenir, süzülecek kolon (dönem ya da bir segment kolonu) kartın içinden seçilir;
  değerler çip olarak gelir, tıklanınca hemen uygulanır ve BÜTÜN kartlar süzülür (yeniden tarama yok). Kart kaldırılınca
  süzmesi de kalkar. Yalnız dönem ve segment rolündeki kolonlar süzülebilir: başka bir kolona göre süzmek için o kolon
  Kaynak Tablolar > 04'te segment seçilir (en çok 6) ve hesap yenilenir.
- **Kesin / yaklaşık:** sayımlar, oranlar, toplam, ortalama, standart sapma, en küçük, en büyük, korelasyon KESİN (toplamlardan).
  Yüzdelikler (medyan, %25, %75 ...) ve aykırı değer sayıları aralık sayımlarından YAKLAŞIK («Yaklaşık» işareti).
  Farklı değer sayısı süzmede yalnız kategorik kolonlarda hesaplanır.
- **Kart adı:** kartın başlığındaki «Ad» ile kullanıcı kendi adını verir; adın yanındaki × adı kaldırır (kartta başlık
  görünmez). Ad verilmediyse kodla kurulan ad görünür.
- **Kaynak Tablolar > 01:** «Satırları Gizle» kaldırıldı. «Gösterge Paneli Oluştur» her zaman açık ve belirgin (kırmızı
  çizgili): BOŞ panoyu kurar, tam veri hesabı yoksa hemen başlatır ve Gösterge Paneli'ni açar.
- **Küp yokken:** kolon özeti varsa özetten çizilebilen kartlar (sayı kutusu, çubuk, pasta, pareto, ağaç haritası,
  frekans, sütun, çizgi, alan, kümülatif satır, aylık değişim, kutu, boş oranları, kolon özeti, kolon türleri) çalışır.
- **Sınırlar:** yalnız Dataiku veri setleri (sunucu tablosunda yok); tablo açık çalışmada olmalı; küp en çok 600.000
  satır (dönem × segment çok ayrıntılıysa iş nedenini söyleyerek durur); aynı anda tek `pano` işi çalışır; ısı haritası
  ve gruplarda eksen başına en çok 20 değer (kalanı «gösterilmeyen» olarak yazar).
- **Renk:** yalnız `--kirmizi` ve tonları ile siyah, gri, beyaz (korelasyonda pozitif kırmızı, negatif siyah).
- **Ölçülmedi:** 16,7 milyar satırda bu işin süresi. Tek tarama ama satır başına her kolon için bir kayıt üretir.

## Gösterge Paneli: okuma ilerlemesi, kolon sayısı, pano listesinde silme onayı

- **İlerleme:** Spark işi sürerken klasöre `/ilerleme.json` yazar (`gosterge_spark.ILERLEME_DOSYA`; 10 sn'de bir): aşama,
  okuma aşamasının biten / toplam görevi (tablonun parçaları), toplam satır, kolon, dosya. Pano şeridinde: aşama, çubuk,
  «Okunan: %x (biten / toplam parça)», «Yaklaşık okunan / toplam satır» (okunan satır oran × toplam satırdan YAKLAŞIK;
  toplam kesin), kolon ve dosya sayısı. Toplam satır kolon özetinden biliniyorsa iş ayrıca saymaz.
- **Kolon sayısı:** pano başlığında «K kolon (N kolondan)»: pano yalnız tabloda SEÇİLİ (kalan) kolonlarla hesaplanır;
  Spark da yalnız o kolonları okur.
- **Pano listesi:** karta basınca pano açılır («Aç» düğmesi yok). «Sil» iki adımlı: önce «Bu pano silinsin mi? Geri
  alınamaz.» sorar; «Evet, Sil» ile siler, «Vazgeç» ile bırakır.
- Tablo seçimindeki «(kolon özeti yok)» eki kaldırıldı (pano kolon özeti olmadan da hesaplanır).

## Gösterge Paneli: hesap kapsamı (tam veri ya da örneklem)

- **Seçim:** pano açılınca hesap KENDİLİĞİNDEN başlamaz; şeritte kapsam seçilir (tıklanabilir çipler) ve «Hesabı Başlat»
  denir. «Yeniden Hesapla» da önce kapsam seçimini açar (şu anki kapsam seçili gelir; «Vazgeç» kapatır).
- **Tam Veri:** tablonun tamamı sayılır (önceki davranış).
- **Örneklem (`gosterge_spark.ornekle`):** satır düzeyinde rastgele seçim, sabit tohumla (yeniden üretilebilir). Yöntemler:
  «Rastgele» (her satır aynı olasılıkla: hedef / toplam satır); «Her Dönemden Eşit» (her dönemden hedef / dönem sayısı
  kadar; küçük dönem tamamen alınır; dönem rolü gerekir); «Hedef × Dönem Katmanlı» (her dönem × hedef değeri hücresinden
  eşit; az görülen hedef değeri korunur; dönem ve hedef rolü gerekir). Hedef satır: 1 / 10 / 100 milyon.
- **Ağırlık:** her seçilen satırın ağırlığı 1 / seçilme olasılığıdır; BÜTÜN sayımlar ve toplamlar (küp, kolon çiftleri,
  korelasyon, karşılaştırma) ağırlıkla toplanır. Yani ekrandaki sayılar tablonun tamamının TAHMİNİDİR ve katmanlı seçim
  oranları (ör. hedef oranını) bozmaz. Panoda «Örneklemden tahmin: yöntem, N satır okundu» ve başlıkta «Örneklem: tarih»
  yazar. En küçük / en büyük örneklemde görülen değerlerdir.
- **Ek analizler:** küp örneklemdense sonradan istenen kolon çifti / korelasyon / karşılaştırma da AYNI örneklemden
  (olasılıklar küpte saklanır, isteğe konur).
- **Okuma biçimi (örneklemde):** okunacak DOSYA SAYISI seçilir: 12 / 24 (varsayılan) / 48 / 96 dosya ya da «Bütün
  Dosyalar» (`gosterge.ORNEK_DOSYALAR`). Okuma süresini en çok dosya sayısı belirler (az dosya = hızlı; çok dosya = zamanı
  ve nadir değerleri daha iyi kapsar).
  Seçilen dosyalar: girdi Parquet dosyalarıysa sıralı dosya listesinden EŞİT ARALIKLA dosya seçilir
  (`gosterge_spark.dosya_sec`; istenen sayı kadar; toplam satır biliniyorsa hedef satırın en az 3 katı kadar satır) ve YALNIZ ONLAR OKUNUR; satır
  düzeyindeki seçim (rastgele / dönem / hedef × dönem) bu dosyaların içinde yapılır, katmanlar da yalnız bu dosyalarda
  sayılır. Ağırlık = (toplam satır / seçilen dosyaların satırı) / seçilme olasılığı. Dosyalar zamana göre diziliyse
  seçim zamanın tamamına yayılır; ama seçilen dosyalarda HİÇ görünmeyen bir dönem / değer tahminde de görünmez. Dosya
  sayısı istenen sayıyı aşmıyorsa ya da girdi Parquet değilse bütün dosyalar okunur. Panoda «k / N dosyadan» yazar.
  Toplam satır bilinmiyorsa (kolon özeti yoksa) tablo SAYILMAZ; dosya katsayısı dosya sayılarının oranıdır (N / k).
  Bütün dosyalar: her satır adaydır (dosya atlanmaz); kazanç yalnız toplama aşamasındadır.
- **Düğme yeri:** «Hesabı Başlat» Tam Veri seçiliyken kapsam çiplerinin sağında (aynı satırda), Örneklem seçiliyken
  seçeneklerin altındadır.
- Süre ölçülmedi (canlıda denenmedi).

## Gösterge Paneli: örneklem hesabının hızlandırılması, hesap süresi, kapsamsız hesap başlamaz

- **Sıra değişti (`gosterge_spark.hesapla`):** örneklem kapsamında ÖNCE örneklem seçilir. Hedef en çok
  `ONBELLEK_EN_COK` (20 milyon) satırsa örneklemin yalnız gereken kolonları BELLEKTE tutulur (`persist`): seçilen dosyalar
  BİR KEZ okunur; kolonların tanınması, küp, kolon çiftleri, korelasyon ve karşılaştırma bellekteki örneklemden hesaplanır.
  Önceden tanıma ayrıca 8 dosyanın tamamını okuyordu, küp dosyaları yeniden okuyordu, her ek analiz bir kez daha.
  Hedef daha büyükse bellekte tutulmaz (tanıma küçük parçada, sayım seçilen dosyalardan).
- **Tablonun tamamı sayılmaz:** örneklem işinde baştaki «Satırlar sayılıyor» adımı kalktı (yalnız tam veride var).
- **Karıştırma bölmesi:** örneklem işinde `spark.sql.shuffle.partitions` = `ORNEK_BOLME` (32).
- **ASIL YAVAŞLIĞIN NEDENİ ve düzeltmesi (`KOD_SINIRI`, `_hizli_kod`):** Spark her işlem için Java kodu üretir; çok kolonlu
  tabloda üretilen tek yöntem 8.000 bayt kodunu aşınca JVM onu DERLEMEZ (yorumlayarak çalıştırır) ve hesap 10 - 20 kat
  yavaşlar. Yerelde ölçüldü: 12 sayı kolonunun aralık numarası 0,4 sn, 17 kolonunki 6,9 sn (1 milyon satır). İş artık
  `spark.sql.codegen.hugeMethodLimit = 8000` ayarını kendisi yapar: Spark büyük yöntemi parçalı koda düşürür.
- **Küp iki yolla toplanır (`gosterge_spark.kup`, sonuç aynıdır; test iki yolu karşılaştırır):**
  «arrow» (varsayılan; sürücüde pyarrow + pandas + numpy varsa): değer ifadeleri (aralık no, ay, metin) önce düz kolon
  olarak hesaplanır (`_duz`), satırlar bölme içinde 100.000'lik parçalar halinde kolon dizileri olarak Python'a verilir
  (`mapInArrow`, `_parca_toplayici`) ve numpy ile toplanır; her bölme küçük bir ara sonuç döndürür, Spark bunları
  birleştirir. Satır çoğaltılmaz. «spark»: her satır kolon sayısı kadar satıra açılır (explode) ve gruplanır; arrow
  yolu kurulamazsa / çalışmazsa (yürütücülerde pyarrow yok, Python çalışanı açılamadı) kendiliğinden buna düşülür.
  Hangi yolun kullanıldığı küpte saklanır (`sure.toplama`) ve «Hesap süresi» çipinin açtığı satırda «Toplama yolu:
  Vektörel / Spark» diye yazar.
- **Yerel ölçüm (4 çekirdek, uydurma 30 milyon satır × 29 kolon, 120 Parquet dosyası; yalnız süre karşılaştırması):**
  1 milyon satırlık örneklemin sayımlarının toplanması 30,6 sn → 4,1 sn; 30 milyon satırın tamamı arrow yoluyla 57,6 sn,
  spark yoluyla 222,5 sn (eski kodla ölçülmedi; 1 milyonluk oran ~7 kat). Canlıda süre ölçülmedi.
- **Hesap süresi:** iş aşama sürelerini sonuca yazar (`sureler`); küpte `sure = {toplam, asamalar}` saklanır. Panoda
  «Hesap süresi» çipi; çipe basınca aşamalar açılır. «Başlatma» = toplam eksi Spark aşamaları (Dataiku işinin kurulması ve
  Spark'ın açılması; koddan kısaltılamaz).
- **Örneklem işinde ekranda «Tablonun tamamı» yazmaz:** başlık «Örneklem hesaplanıyor» (ek analizde «İki kolonlu analiz
  örneklemde hesaplanıyor»); satır çipi «Tabloda N satır». Önceden örneklem işinde de «Tablonun tamamı hesaplanıyor»
  yazıyordu ve iş başta tablonun bütün dosyalarını sayıyordu (tam veri okunuyor gibi görünüyordu).
- **Kapsam seçilmeden ilk hesap başlamaz (`gosterge.islem`):** hesap yokken kapsamsız gelen «hesap» isteği (karttaki
  «Hesapla», «Eksikleri Hesapla») reddedilir: «Önce hesap kapsamını seçin…». Otomatik pano da yalnız kapsam açıkça
  verildiyse hesabı başlatır. Hesap varken kapsamsız istek mevcut kapsamı korur (örneklem örneklem kalır).
- Eski kayıtlarda «dosya» alanı True / False idi: True varsayılan dosya sayısına (24), False 0'a (bütün dosyalar) çevrilir.

## Kaynak Tablolar: ilk satırlarda tam değer, satır sayısı, arama, kolon süzgeci ve sıralama

- **Değer TAM yazar:** hücre artık 80 karakterde ve 320 pikselde kesilmez («…» yok). Sunucu (`kaynak_sayfa._hucre`) sayıyı
  üstel gösterim olmadan yazar (1.2e+17 → bütün basamaklar; 1e-07 → 0.0000001); yalnız 2.000 karakterden uzun metin
  kısalır (`ONIZLEME_HUCRE_EN_UZUN`). Ekranda 120 karakterden uzun değer hücrenin içinde alt satıra iner
  (`kts-onz-uzun`); kısaları tek satırda kalır, tablo yatay kayar. Adım çıktısının ilk satırları da aynı stili kullanır.
- **Satır sayısı:** «20 / 100 / 500 / 1.000 Satır» çipleri (`ONIZLEME_SECENEK`; tıklanınca hemen istenir:
  `islem("onizleme", {tablo, satir})`). Tablo yine baştan sona okunmaz; yalnız ilk N satır çekilir. Varsayılan 20;
  20'den büyük okuma bellekte tutulmaz.
- **Arama ve süzgeç (Model Değişkenleri'ndeki veri seti görünümüyle aynı bileşenler: `sz*`):** «Değerlerde ara» (satırı
  herhangi bir hücresinde geçen metne göre süzer), «Kolon adında ara», her kolon başlığında Excel tarzı süzgeç menüsü
  (değer listesi ve satır sayıları; sayı kolonunda sayı koşulu) ve sıralama (başlığa tık: artan / azalan; sayı gibi okunan
  kolon sayı olarak sıralanır). Etkin süzgeçler çip olarak yazar («×» ile tek tek, «Filtreleri Temizle» ile hepsi kalkar);
  sayaç «k / N satır, m / M kolon gösteriliyor» diye güncellenir. Durum tabloya göre saklanır (`onzGor`).
- **Sınır:** arama, süzgeç ve sıralama ÇEKİLEN satırlarda çalışır (en çok ilk 1.000 satır); tablonun tamamında satır
  arama / süzme bu bölümde yoktur (tam veri için Gösterge Paneli'nin süzme kartları kullanılır).

## Gösterge Paneli: kartlarda çoklu seçim (birden çok ölçü, birden çok kolon), bütün kolonların görünmesi

- **Seçim çiplerle:** kartın «Veri» formunda ölçü ve kolonlar tıklanabilir çiptir (birden çok seçilir; tıklayınca hemen
  kaydedilir, yeniden tıklayınca çıkar). Tablonun BÜTÜN kolonları görünür: bu analize uymayan kolon kapalıdır ve ipucunda
  nedenini söyler («Bu analiz sayısal kolon ister; bu kolonun türü: kategorik»); uygun kolonlar önde. Tek seçimli alanlar
  (aralık sayısı, sayılan değer, süzülecek kolon, kartın tek ölçüsü) seçim kutusu olarak kaldı.
- **Formun yeri:** kolonu henüz seçilmemiş kartta form kartın içindedir ve seçim tamamlanınca kapanır. «Veri» ile
  açılınca kartın ALTINDA açılır (`gp-veri-acilir`), kart görünmeye devam eder; «Tamam» ya da «Veri» kapatır.
- **Sayı Kutusu (`olcu`):** `olculer` (birden çok ölçü) ve `kolonlar` (en çok `OLCU_KOLON_EN_COK` = 30). Tek kolonda her ölçü
  aynı kutuda bir kutucuk; birden çok kolonda TABLO (satır = kolon, sütun = ölçü), tablo geneli ölçüler (satır, kolon
  sayısı) üstte kutucuk. Bir ölçü bir kolonda hesaplanamıyorsa o hücre «Yok» yazar (nedeni ipucunda); kart reddedilmez.
- **Diğer kartlar:** `kolonlar` (birinci kolon) ve `kolonlar2` (ikinci kolon) listeleri; her (birinci, ikinci) çifti için
  AYNI analiz ayrı hesaplanır ve aynı kutuda yan yana, eşit boyda çizilir (en çok `COKLU_EN_COK` = 12 grafik; aynı kolon
  kendisiyle eşlenmez). Kolon çiftleri ve karşılaştırmalar her çift için ayrı aranır (`_acik_kartlar`).
- **Kayıt biçimi:** tek seçimde eskisi gibi yalnız `kolon` / `kolon2` / `olcu`; birden çok seçimde ayrıca liste
  (`kolonlar` / `kolonlar2` / `olculer`), ilk öğe tek alanlarda da durur. `gosterge.alt_kartlar` çoklu kartı tek seçimli
  kartlara açar; `ac` sayı kutusunda `veri.olcumler`, diğerlerinde `veri.coklu` döndürür.
- **Kart kendiliğinden büyür:** seçim çoğalınca (çok kolonlu sayı kutusu en az 2 × 2; diğerlerinde grafik sayısı kadar
  genişlik) içerik sığsın diye; sonra yine elle küçültülebilir.
- **Sayı değerli kategorik kolon:** az sayıda farklı sayı taşıyan kolon (0 / 1, taksit sayısı; küpte kategorik) için sayı
  kutusunda ortalama, medyan, toplam, en küçük, en büyük, standart sapma değer sayımlarından KESİN hesaplanır
  (`_deger_olcusu`); örneğin 0 / 1 hedefin ortalaması hedef oranıdır.
- Kodla kurulan ad: «Histogram: TUTAR, BAKIYE», «Sayı Kutusu: A, B, C ve 2 kolon daha».

## Gösterge Paneli: sayı kutusunda «Bütün Kolonlar», ölçülerin sabit sırası, eksik seçim uyarısı

- **Sorun:** sayı kutusunda kolon isteyen ölçüler (boş oranı, ortalama ...) seçilip kolon seçilmeyince kutuda yalnız tablo
  geneli ölçüler görünüyor, neden görünmediği yazmıyordu; ölçü çipleri de alfabetik anahtar sırasıyla karışık geliyordu.
- **«Bütün Kolonlar» (`hepsi`):** kolon çiplerinin başındaki çip. Kolon isteyen ilk ölçü eklenirken kolon seçili değilse
  kendiliğinden seçilir: ölçü kutuda HEMEN görünür (panonun bütün kolonları için tablo; en çok `OLCU_HEPSI_EN_COK` = 300
  kolon). Tek bir kolona tıklanınca «Bütün Kolonlar» kalkar ve yalnız seçilen kolonlar kalır.
- **Sıra (`OLCU_SIRASI`):** satır, kolon, dolu satır, boş oranı, farklı değer, ortalama, medyan, standart sapma, en küçük,
  en büyük, toplam. Çipler, kutucuklar ve tablonun sütunları hep bu sırada (tıklama sırasına göre değil).
- **Eksik seçim:** form açıkken gereken kolon seçili değilse başlığı kırmızı «Kolon seçin» olur.

## Kaynak Tablolar: «Dil Modeline Yorumlat» (01 İlk Satırlar ve 03 Kolon Açıklamaları)

- **Düğme:** 01'de «Gösterge Paneli Oluştur»un hemen solunda ve 03'te «Onaylanmamışları Dil Modeli Yazsın»ın yanında.
  İkisi aynı işi başlatır (`islem("yorumla", {tablo, satir})`; arka planda, `fe_agent/tablo_yorum.py`). Yorum EKRANDA
  GÖRÜLEN satır sayısından yapılır: 20 seçiliyse 20, 1.000 seçiliyse 1.000 satır.
- **İki adım:** (1) `tablo_yorum.bulgular`: yalnız Python. Kolon profili (dolu / boş / farklı değer, sayı dağılımı, en sık
  değerler, tarih aralığı, özel değerler) ve KOLONLAR ARASI İLİŞKİLER: aynı değer, «ikisinden biri» (yöne göre değişen
  kolon), tarihten türeme (yıl-ay, yıl-ay-gün), tarihle başlayan kod, içerme, birebir eşleşen kodlar, biri diğerini
  belirliyor mu, toplam / fark, iki tarihin sırası ve gün farkı, tekrar eden satırlar. (2) Dil modeli
  (`llm.tablo_yorumla`, `SISTEM_TABLO_YORUM`): bulguları yorumlar ve yazar: özet, her kolon, kolonlar arası ilişkiler,
  hassas bilgiler, veri kalitesi, modele girecek veri için üretilebilecekler.
- **Sayı kuralı:** dil modeli sayı hesaplamaz. Yazdığı her sayı kendisine giden metinde TAM sayı olarak geçmelidir;
  geçmeyen sayıyı taşıyan cümle atılır (bir kez uyarılarak yeniden sorulur). Pencere önerileri platformdaki seçeneklerden
  (`baz_oneri.GUN_SECENEK`, `AY_SECENEK`).
- **Kişisel veri:** kişisel veri / kimlik benzeri / uzun metin kolonlarının hiçbir gerçek değeri dil modeline gitmez
  (karar: `sozluk._ornek_guvenli_mi`; kolon açıklamalarındaki aynı kural). O kolonlar için yalnız şekil bilgisi gider
  (uzunluk, karakter türü, kelime sayısı). İlişki satırlarında yalnız kolon adları ve satır sayıları vardır.
- **02 Tablo Açıklaması:** varsa dil modeline gider (onaylıysa kesin bilgi olarak); yoksa yorum yalnız satırlardan yapılır.
  Yorum alındıktan sonra tablo açıklaması yazılır / değişirse yorum aynı satır sayısıyla KENDİLİĞİNDEN yenilenir
  (`tablo_yorum.aciklama_degisti`). Önceki yorum dil modeline VERİLMEZ; «Öncekine Göre Değişen» bölümü kaldırıldı (aşağıdaki
  «Kolonlar Arası Bulgular» başlığına bakın).
- **Tarihçe yok:** yalnız SON yorum saklanır ve gösterilir (aşağıdaki «Dil modelinin yorumu: tarihçe kaldırıldı» başlığına bakın).
- **03'te kolon yorumu:** yorum alınınca tabloya «Dil Modelinin Yorumu» sütunu gelir (`t["kolon_yorum"]`). Kutu
  düzenlenebilir: düzenlenen yorum «Elle düzenlendi» olur ve dil modeli artık ona dokunmaz; metni boşaltılırsa sonraki
  yorumlatmada dil modelininki gelir. Yorum her yenilendiğinde elle düzenlenmemiş kolon yorumları da yenilenir.
- **Kendiliğinden yenileme yalnız tablo açıklaması değişince** tetiklenir (kolon açıklaması onayı gibi sık işlemlerde değil).
- **Düğmenin görünümü:** «Dil Modeline Yorumlat», «Gösterge Paneli Oluştur» ile aynı biçimdedir (çerçeve, gölge, çizgili
  zemin, kutu) ama AÇIK KIRMIZI zeminlidir (yazı koyu; yalnız yazı: kutu ve simge yok). Yorum bloğunun ve 03'teki
  yorum kutusunun vurgu rengi de kırmızıdır.

## Dil modelinin tablo yorumu: «Kolonlar Arası Bulgular» ve kanıt denetimi (`fe_agent/kolon_iliski.py`)

- **Neden (kullanıcının bildirdiği sorun).** Yorum tahmin gibi okunuyordu: neredeyse her kolon için «X ile Y birebir eşleşir, bu
  nedenle gereksizdir». Kök neden: kolonlar arası ilişkiler YALNIZ ekranda görülen satırlarda (varsayılan 20) aranıyordu; 20
  satırda neredeyse her iki kolon birebir eşleşiyor görünür. Dil modeli «görülen satırlarda» kaydını düşürüyor, «gereksiz»
  hükmü ekliyor, İngilizce değişken adı yazıyor ve kolon özetiyle çelişiyordu («sabit değer», «tüm satırlar boş»).
- **Dayanak (kod karar verir, her zaman yazar).** İlişkiler artık görülen satırlarda ARANMAZ (`tablo_yorum.bulgular` yalnız kolon
  profilini verir). (1) Kolon özeti hesaplanırken tablodan RASTGELE seçilen satırlarda ölçülür ve özete yazılır
  (`ozet["iliski"] = {"yontem": "rastgele" | "tamami", "satir", "bulgular", ...}`): Spark işinde ek adım («Kolonlar arası
  ilişkiler (rastgele satırlar)»; hızlı tarama yapıldıysa onun okuduğu satırlardan, `sample` + `limit`), okuma yolunda parçalar
  geçerken (`kolon_iliski.Hazne`). En çok 200.000 satır ve 4.000.000 hücre (çok kolonlu tabloda satır azalır; en az 20.000),
  ilk 60 kolon. Adım isteğe bağlıdır: hata verirse atlanır, özet biter. (2) Özette ilişki yoksa (bu özellikten önce hesaplanmış
  özet, veritabanı yolu, atlanan adım) yorum işi tablonun İLK 20.000 satırını okur ve dayanağı «ilk N satır» diye yazar; o da
  okunamazsa görülen satırlara bakar. Özetin sayıları, imzaları ve «özet eskidi» mantığı değişmedi.
- **Bulgular yapılıdır** (`kolon_iliski.bul`): tür (aynı değer, ikisinden birine eşit, tarihten türemiş, tarihle başlıyor,
  tarih sırası, içeriyor, birebir eşleşme, belirliyor, toplam ya da fark), kolonlar, bakılan satır, uyan satır, oran, kısa
  yazım ve dil modeline giden cümle.
- **Eşikler.** Bakılan satır 1.000'den azsa bulgu «az satır» işaretlidir (atılmaz, kesin yazılamaz). «Belirliyor» / «birebir»:
  belirleyen kolonda 2 - 250 farklı değer, değer başına ortalama en az 5 satır (altında yazılmaz; 20'den azsa «az satır»),
  uymayan satır en çok binde 1 ve belirlenen kolonun en sık değerini söylemenin hatasının en çok onda biri. «Aynı değer»: en az
  5 satır ve yüzde 20; az değerli iki kolonda (ör. iki 0 / 1 bayrağı) rastlantıyla beklenen eşitlik de hesaplanır, gözlenen
  eşitlik aradaki farkın en az yarısını kapatmalıdır. «Tarih sırası»: bir tarih ötekinden sonra değilse (satırların en az yüzde 95'inde).
- **Ekran.** Yorumda, dil modelinin «Kolonlar Arası İlişkiler» maddelerinden hemen önce «Kolonlar Arası Bulgular» tablosu
  (İlişki, Kolonlar, Bakılan Satır, Uyan Satır, Oran) ve dayanak çipi: «Rastgele N satır» / «Tablonun tamamı: N satır» (mavi),
  «İlk N satır» (sarı; ipucunda nedenini ve kolon özeti yeniden hesaplanınca rastgele satırlarda ölçüleceğini söyler). Bulgu
  yoksa «Yok». Dayanak ve bulgular her yorumla birlikte saklanır (`yorum["iliski"]`); eski yorumda bölüm çizilmez.
- **İstem (`llm.SISTEM_TABLO_YORUM`).** İlişki yalnız «KOLONLAR ARASI BULGULAR»dan ve dayanağıyla yazılır; görülen satırlardan
  ilişki çıkarılmaz. «Hangisi gereksiz» sorusu kalktı: kolonun tutulup tutulmayacağına kullanıcı karar verir. Değişken fikri
  Türkçe cümledir; ad uydurulmaz. «degisim» bölümü istemden, ayrıştırmadan, kayıttan ve ekrandan kalktı.
- **Kanıt denetimi (`tablo_yorum.kanit_suz`, `hukum_suz`; çift dikiş).** Şu cümleler ekrana çıkmaz (bir kez uyarılarak yeniden
  sorulur): (a) iki kolon arasında bulgularda olmayan ilişki («birebir», «aynı», «kopya», «belirler», «türetilmiş», «toplamıdır»),
  «az satır» bulgusunun kesin yazılması, dayanak tablonun tamamı değilken «tablonun tamamında / her satırda»; (b) «gereksiz, işe
  yaramaz, atılabilir, kullanılamaz» hükmü (yalnız özette TEK DEĞERLİ / TAMAMI BOŞ olan ya da bir bulguda başka kolonla hepsinde
  aynı çıkan kolon için kalır; «kullanılmamalı» kişisel veri kolonunda kalır); (c) özetle çelişen «sabit» / «tüm satırlar boş»
  (hükmü «kesin değil» olan kolonda da: en az iki farklı değerin varlığı kesinse); (d) girdide geçmeyen alt çizgili ad.
- **Kolon özeti yenilenince** (`tablo_yorum.ozet_degisti`) son yorumun ilişki cümleleri de yeni ölçülen bulgularla denetlenir
  (yalnız (a) kuralı; yorum başka bir dayanakla yazılmışsa). Bulgularda olmayan ilişki söyleyen yorum kendiliğinden yenilenir:
  bu özellikten önce yazılmış yorumlar, özet yeniden hesaplanınca böyle temizlenir.
- **Bilinen sınırlar.** Gerçek dil modeli çağrısı yapılmadı (testlerde cevap taklit edildi); canlı Dataiku'da denenmedi.
  Veritabanı yolunda (SQL tablosu) özet ilişki ölçmez: yorum ilk 20.000 satıra bakar. Denetim sözcük desenleriyle çalışır:
  dolaylı anlatılmış bir ilişkiyi kaçırabilir, ilişki olmayan bir cümleyi atabilir (atılan cümle için model bir kez daha sorulur).
- **Testler.** Sunucu `yorum_kanit_test` 34, `spark_ozet_test` 60 (gerçek yerel Spark; adımın hata verdiği koşular dahil);
  ekran `yorum_kanit_ui` 89; hata yok.

## Kayıt klasörü: AMP_KAYITLAR (yeni düzen; `fe_agent/hafiza_duzeni.py`)

**Kurulum:** dosyaları yükleyin, webapp backend'ini yeniden başlatın; elle yapılacak iş yok. `AMP_KAYITLAR` klasörü
projede yoksa platform kendisi açar (`akis_durum._kayit_klasoru_kimligi`): `PROJE_HAFIZASI` ile aynı bağlantıda ve aynı
türde; o da yoksa projedeki başka bir klasörün yerinde. Açamazsa (yetki yok) «Çalışmalarım» nedenini yazar; o zaman
Flow'dan bu adla boş bir klasör açmak yeter. İlk açılışta `PROJE_HAFIZASI` içindeki işe yarayan kayıtlar yeni klasöre yeni adlarıyla
kopyalanır. `PROJE_HAFIZASI` YALNIZ OKUNUR: hiçbir dosyası silinmez, değiştirilmez; platform ona bir daha yazmaz.
Kopyalama bitmeden platform açılmaz (yarım kayıtla çalışılmasın); klasör yoksa ya da okunamıyorsa «Çalışmalarım»
nedenini yazar. Ne kopyalandı, ne neden kopyalanmadı: `AMP_KAYITLAR/sistem/klasor_duzeni.json`.

**Ağaç** (klasörün kökündeki `OKU_BENI.md` aynı şeyi dosya dosya anlatır):

```
AMP_KAYITLAR/
├─ OKU_BENI.md
├─ calismalar/
│   ├─ calisma_listesi.json
│   ├─ calisma_01__2026-12-11/           numara + oluşturma tarihi
│   │   ├─ calisma_durumu.json, calisma_ozeti.json
│   │   ├─ kaynak_tablolar/              sayfa_taslagi.json, <TABLO>/deger_dagilimlari.json
│   │   ├─ sozluk/                       calisma_sozlugu, onayli_sozluk, birlesik_sozluk, onayli_tanimlar, degisiklik_kaydi ...
│   │   ├─ veri_profili/, tek_degisken_analizi/, kural_tabanli_degisken_uretimi/, degisken_defteri/
│   │   └─ ciktilar/                     uretim_kodu.py, degisken_defteri.json, onerilen_sozluk.xlsx
│   └─ eski_bicim_calismalar/            numaralı çalışmalardan önceki kayıtlar
├─ ortak_bilgiler/                       kisaltma_sozlugu/, kontrol_gecmisi/, veri_seti_gecmisi/, baz_tablo_tarifleri/
├─ kaynak_tablolar/<TABLO>/              aciklamalar_ve_roller.json, kolon_ozeti.json
├─ gosterge_paneli/
│   ├─ panolar/                          pano_listesi.json, <PANO ADI>.json
│   └─ tablolar/<TABLO>/                 hesap_bilgisi, donem_segment_gruplari, kolon_sayimlari, kolon_ciftleri, korelasyon,
│                                        kolon_karsilastirmalari
└─ sistem/                               klasor_duzeni.json, is_kilitleri/, sunucu_tablo_listesi/, senaryo_aktarimi/
```

- **Tek yer.** Modüller kendi (mantıksal) yollarını kullanmaya devam eder (`/v7/calisma.json`); klasördeki yere
  `akis_durum.KorunanKlasor` çevirir (`hafiza_duzeni.KURALLAR`). Dosya listesi modüllere mantıksal yollarla döner; çalışma
  durumunun içinde saklı yollar değişmedi. Düzeni değiştirmek için yalnız `KURALLAR` değişir.
- **Çalışma klasörünün adı** `calisma_<numara>__<oluşturma tarihi>`: ekrandaki numara aynı (v7 = calisma_07). Silinen
  numara yeniden kullanılınca yeni klasör yeni tarihle açılır. Ad klasörün kendisinden okunur (bellekte tutulur).
- **Okunur adlar.** Tablo, pano ve tarif dosyaları artık özet (hash) değil kendi adlarıyla durur. Adda dosya adına
  uymayan karakter varsa sadeleşir (ş→s, boşluk→_); sadeleşme adı değiştirdiyse sona 6 haneli ek gelir (iki ayrı ad aynı
  klasöre düşmesin). Aynı adlı ikinci pano `_2` alır. Alt çizgiyle başlayan klasör / dosya yoktur.
- **Gösterge Paneli hesabı altı dosyada** durur (pano her istekte yalnız küçük `hesap_bilgisi.json` dosyasını okur); `hesap_bilgisi.json` en son yazılır ve hesabın zamanını taşır, her bölüm
  aynı zamanı taşır (yarım yazılmış hesap okunmaz). Ayrı «zaman» dosyası kalktı.
- **Pano / tarif silinince dosyası da silinir** (eskiden boş dosya kalıyordu); pano yeniden adlandırılınca dosyası yeni
  adıyla yazılır, eskisi silinir.
- **Üretim kodu** artık çalışmanın kendi `ciktilar/uretim_kodu.py` dosyasına yazılır (eskiden bütün çalışmalar kökteki
  tek dosyanın üstüne yazıyordu). Ekrandaki ve dokümandaki yol gerçek yoldur (`akis_durum.hafiza_goster`).
- **Artık yazılmayan:** çalışma klasöründeki `baz_tarif.json` (tarif zaten `ortak_bilgiler/baz_tablo_tarifleri` altında).
- **Yeni klasöre KOPYALANMAYANLAR** (hiçbiri platform tarafından okunmuyordu; `PROJE_HAFIZASI` içinde durmaya devam
  eder): kökteki `uretim_kodu.py`, kökteki `*.parquet` / `*.csv` tablo yedekleri, `baz_tarif.json` kopyaları,
  `DONEM_BILGISI.json`, kökteki `ONERI_ONBELLEGI.*`, eski `KONTROL_GECMISI/` klasörü, iş kilitleri ve senaryo aktarım
  dosyaları (geçici), silinmiş panolardan kalan boş dosyalar, silinmiş ya da çalışma kaydı olmayan çalışma klasörleri,
  sayfadan çıkarılmış tabloların değer dağılımları, tanınmayan dosyalar. Her biri nedeniyle `klasor_duzeni.json`
  içinde `aktarilmayan` listesinde yazar.
- **Kopyalamayı yinelemek** gerekirse `sistem/klasor_duzeni.json` silinir ve backend yeniden başlatılır: yalnız yeni
  klasörde OLMAYAN dosyalar kopyalanır. DİKKAT: yeni klasörde sonradan sildiğiniz çalışma / pano eski klasörde duruyorsa
  geri gelir.
- **Klasör elle silinirse** platform bunu silinmiş klasöre yaptığı İLK işlemde fark eder (Dataiku «Managed folder …
  not found» der; `akis_durum._klasor_kayboldu`), klasörü yeniden açar, `PROJE_HAFIZASI`'ndaki kayıtları baştan kopyalar
  ve işlemi yineler; ayrıca kimlik 30 saniyede bir doğrulanır. Backend'i yeniden başlatmak gerekmez. Silinen klasörde
  yapılmış yeni işler geri gelmez (yalnız eski klasördekiler gelir).
- **`PROJE_HAFIZASI` adı değiştirilirse** platform onu bulamaz: yeni klasör ilk açılışta BOŞ başlar ve bunu
  `klasor_duzeni.json` içine `eski_klasor: null` diye yazar. Düzeltmek için eski klasörün adı geri alınır ve
  `AMP_KAYITLAR` silinir (platform yeniden kurup kopyalar).
- **Hata kutusunda «Yer» satırı.** Her hatada hatanın türü ve platform kodunda geçtiği yerler yazar
  (`KeyError @ backend:1434 karsilama_endpoint > akis_durum.py:229 _yaz`; `hafiza_duzeni.yer_ozeti`). Hata metni ve iz
  yazmaz (yol, bağlantı bilgisi taşıyabilir); onlar yine yalnız günlükte.
- **Dosya listesi her seferinde depodan alınır** (`hafiza_duzeni.taze_liste`): `dataiku.Folder` listeyi nesnenin içinde
  sakladığı için aynı nesneyle ikinci liste, arada yazılan / silinen dosyaları göstermiyordu.
- **Klasör kullanılamıyorsa neden ekranda yazar.** Klasör açılamadı, listelenemedi, yazılamadı ya da aktarım bitmedi
  ise kırmızı hata kutusu hangi aşamada ne olduğunu söyler (hatanın türü, metni ve `dosya:satır`;
  `hafiza_duzeni.DuzenHatasi`, `backend._hata_govdesi`). Bu durumda çalışma durumu «boş» sayılıp kaydın üstüne
  yazılmaz (`akis_durum.durum_yukle` hatayı yukarı taşır).
- **Senaryolar:** `fe_hafiza_folder` proje değişkeni `PROJE_HAFIZASI` olarak kaldıysa `AMP_KAYITLAR` kullanılır.
- **Canlıda doğrulanmadı.** Aktarım ve yol çevirisi sahte klasörle sınandı (eski klasörün değişmediği dahil); gerçek
  Dataiku klasöründe ilk açılışı siz göreceksiniz.

## Kaynak Tablolar: ilk satırlar ve kolon özeti birlikte; yorum ikisinden sonra

**Yeni sıra (tablo sekmesi):** 00 Konfigürasyon → 01 İlk N Satır → 01 Kolon Özeti → Dil Modelinin Yorumu →
02 Tablo Açıklaması → 03 Kolon Açıklamaları → 04 Tekil Kimlik, Hedef, Dönem ve Segment. (Önceki sıra: kolon özeti en
sonda, 05 numarayla; bu bölümden önceki notlardaki «05 Kolon Özeti» ve «özetten önce roller» ifadeleri eski sıradır.)

- **Neden.** Dil modeli ilk 20 satıra bakıp «BASVURU_NO her satırda benzersizdir» diyebiliyordu; tablonun tamamında
  aynı başvuru birçok satırda tekrar ediyor olabilir. Benzersizlik, tek değer ve boşluk hükmü 20 satırdan verilemez.
- **Kolon özetinin ön koşulu kalktı.** Eskiden özet için önce tablo açıklaması ve dört rol isteniyordu
  (`ozet_eksikleri`); artık özet tablo eklenir eklenmez hesaplanabilir. Kendiliğinden BAŞLAMAZ (tablo çok büyük olabilir):
  ilk satırların hemen altındaki «Özeti Hesapla» ile başlar. Dönem ve segment önceden seçildiyse özetin örneklemi yine
  onlara göre alınır; sonradan seçilirse özet kendiliğinden yeniden hesaplanmaz («Yeniden Hesapla» durur).
- **Yorum iki dayanakla istenir.** «Dil Modeline Yorumlat» düğmeleri (01 ve 03) kolon özeti YOKKEN görünmez
  (`yorum_hazir`); istek yine gelirse sunucu reddeder (`tablo_yorum.OZET_GEREK`). Yorum KAYDEDİLMİŞ özete dayanır:
  hesap sürerken ekranda görünen geçici değerlerle yorum istenmez.
- **Hükümler kolon özetinden** (`tablo_yorum.ozet_bulgulari`; yalnız karşılaştırma, hesap yok): her kolon için
  `HER SATIRDA FARKLI` (boş yok ve farklı değer sayısı = satır sayısı), `TEKRAR EDİYOR`, `TEK DEĞERLİ`, `TAMAMI BOŞ`;
  farklı değer sayısı yaklaşık / örneklemden / alt sınırsa `KESİN DEĞİL`. Dil modeli benzersizlik hükmünü yalnız bu
  satırdan verir ve «tablonun tamamında» der; ilk satırlardan gelen her şey için «görülen satırlarda» der
  (`llm.SISTEM_TABLO_YORUM`, kural 2).
- **Yorumun dayanağı saklanır** (`yorum["ozet"]`: satır, tam / örneklem / hesap sürerken). Yorum çipinde
  «20 satır + kolon özeti» yazar; ayrıntı üzerine gelince. Kolon özeti olmadan yazılmış eski yorumlar durur, çipinde
  yalnız satır sayısı yazar.
- **Kolon özeti yenilenince yorum DENETLENİR** (`tablo_yorum.ozet_degisti`; `kaynak_sayfa._ozet_yaz` çağırır). Yorum
  HATALIYSA aynı satır sayısıyla kendiliğinden yenilenir, değilse olduğu gibi kalır. İki kontrol (ikisi de Python):
  1) hüküm değişti: yorum yazılırken «her satırda farklı» olan kolon artık «tekrar ediyor» (tek değer ve boş için de
  aynı; «kesin değil» / «ölçüsü yok» karşılaştırılmaz); 2) metin çelişiyor: yorumun bir cümlesi yeni özetin hükmüyle
  çelişiyor (`hukum_suz`: tekrar eden kolona «benzersiz» / «tekil», çok değerliye «sabit», doluya «boş»). Yalnız AÇIK
  iddialar aranır: «değil», «olabilir», «farklı değer sayısı» gibi olumsuz / yumuşak cümleler iddia sayılmaz. Kolon
  özeti olmadan yazılmış eski yorumda yalnız 2. kontrol yapılır. Sonuç `t["yorum_denetim"]` içinde saklanır; geçerliyse
  yorum başlığında yeşil «Yeni kolon özetiyle denetlendi: geçerli» çipi yazar (nedenler üzerine gelince).
- **Aynı kontrol yorum YAZILIRKEN de çalışır:** dil modeli özetle çelişen cümle yazarsa bir kez daha (uyarılarak) denenir;
  yine yazarsa o cümle ekrana çıkmaz (sayı denetimiyle aynı düzen).
- **Tablo açıklaması ve kolon açıklamaları da aynı dayanağı okur.** Tablo açıklamasına son yorumun özeti ve kolon
  hükümleri gider (`llm.tablo_aciklama_yaz`: `yorum`, `hukumler`; kullanıcının notları yine kesin bilgidir). Kolon
  açıklamasında ilk satırlardaki «20 satırda 20 farklı değer» artık «her satırda farklı» diye gitmez; yerine tablonun
  tamamındaki hüküm ve yorumdaki kolon yorumu gider (`kaynak_sayfa._profil_zenginlestir`, `llm._profil_satiri`).
- **Çalışmanın ekrandaki adı «Çalışma 7».** Kimlik (`v7`) ve klasör adı değişmedi; yalnız gösterim
  (`app.js`, `calismaAdiYaz`).
- **`deger_dagilimlari.json` neden iki yerde.** Tablonun ortak kaydı (`kaynak_tablolar/<TABLO>/kolon_ozeti.json`) yalnız
  tablonun TAMAMINDAN hesaplanan özeti tutar ve tablo başka çalışmaya eklenince oradan gelir. Çalışmanın kendi kopyası
  (`calismalar/<çalışma>/kaynak_tablolar/<TABLO>/deger_dagilimlari.json`) o çalışmanın ekranda gösterdiği özetle AYNI
  hesaptan gelir: örneklemden ya da durdurulmuş özet ortak kayda yazılmaz, kolon seçimi çalışmaya özeldir ve ortak
  kayıt başka bir çalışmada yenilenince bu çalışmanın sayıları değişmemelidir. Bilerek tutulan kopya; birkaç KB.

## Özetleme adımı: geniş tarif (`fe_agent/degisken_uretim.py`), her değişkenin SQL'i ve sözlüğü

Ham işlem tablosundan (tekil kimlik × işlem) yüzlerce / binlerce değişkeni TEK özetleme adımıyla üretmek için. Hesabın
tamamı Python / SQL / Spark'tadır; dil modeli hesap yapmaz, sayı yazmaz. Eski özetleme adımları (tek kolon kırılımı, ay /
gün pencereleri) olduğu gibi çalışır; `tarif` alanı yoksa hiçbir şey değişmez.

**Amaç ve sınır.** Bu adım BAZ TABLOYU üretir: tablodaki bilgiyi tekil kimlik düzeyine HAM toplamalarla taşır (adet,
toplam, ortalama, en küçük / büyük, farklı değer, işlem yapılan gün sayısı, en yeni / en eski işlem). ORAN, FARK, PAY,
GÜNLÜK ORTALAMA gibi türevler burada ÜRETİLMEZ; onları model akışı baz tablodan kendisi üretir. (Bir önceki sürümde
bulunan oran / fark / pay / günlük ortalama kaldırıldı; kayıtta kalmışsa atlanır, adım bozulmaz.)

- **Ekrandaki yeri:** Birleştirme sekmesi → özetleme adımının formu → en alttaki «Süzgeç Boyutları ve Gün Aralıkları».
  Kutu işaretlenince açılır (kapalıyken adım eski biçimde kaydedilir).
- **Tarif** (`adim["tarif"]`): `on_ek`, `boyutlar`, `capraz`, `araliklar` (+ sunucunun yazdığı `kolon_kod`, `kisaltilan`).
- **Süzgeç boyutu türleri** (her dilimin kısa bir KODU vardır; kod değişken adına girer): `esit` iki kolon aynı (ör.
  müşteri = gönderen → giden), `deger` kolonun değeri, `icerir` metinde sözcük geçiyor, `saat` saat aralığı, `haftasonu`
  cumartesi / pazar.
- **«Metin içeriyor» büyük / küçük ve TÜRKÇE harf ayrımı yapmaz:** hem veri hem sözcük büyük harfe çevrilir ve Türkçe
  harfler sadeleşir (`TRANSLATE(UPPER(kolon), 'ÇĞİÖŞÜ', 'CGIOSU')`); «ödeme» sözcüğü «Ödemesi», «ODEME», «ÖDEME»yi
  bulur. (Önceki sürümde yalnız büyük harfe çevriliyordu: «ödeme» → «ODEME» aranıyor, verideki «ÖDEME» bulunmuyordu.)
  Arama satır başına BİR KEZ yapılır: iç sorguda `AMP_D_<kod>` bayrağı hesaplanır, değişkenler bayrağa bakar (yüzlerce
  değişkende aynı LIKE yeniden çalışmaz).
- **`capraz`: bir değişkende en çok kaç boyut BİRLİKTE süzülür.** 1: her boyut tek başına; boş: hepsi birbiriyle.
- **Pencereler ÇAKIŞMAZ.** «Son N gün» = 1..N gün önce (referans günü hariç; ad `7G`). Gün aralığı `[başlangıç, bitiş]`
  iki uç DAHİL: son 3 günden (1-3) önceki üç gün `[4, 6]`dır (ad `G4_6`); `[0, 0]` referans günü. Referans, satırın KENDİ
  kolonudur (her kimliğin kendi referans günü) ya da sabit bir tarihtir.
- **Aralık NEYE GÖRE seçilir** (formda iki düğme; sayıları kod yazar, kutuya eklenir, elle değiştirilebilir):
  «Önceki Eş Pencereleri Ekle» her «son N gün» penceresinin hemen öncesindeki AYNI UZUNLUKTA pencereyi yazar (3 → 4-6;
  7 → 8-14): iki pencere aynı uzunlukta olduğundan düzey değişimi adil karşılaştırılır (4-7 dört gündür, 1-3 ile
  karşılaştırılamaz). «Ardışık Bantları Ekle» ardışık pencerelerin arasını yazar (3 ve 7 → 4-7; 7 ve 14 → 8-14): her
  işlem tek bantta sayılır. Pencereler 7'nin katıysa (7, 14, 28) ikisi aynı sonucu verir ve haftanın günleri iki
  pencerede eşit sayıda yer alır (3 günlük pencerede hangi günlerin sayıldığı referans gününe göre değişir). Seçimin
  veriyle dayanağı aşağıdaki «süzgeç / pencere sayımı»dır.
- **Tarihe dayalı ölçüler** (yalnız tarifte; gün içeren olay tarihi ister): `gun` işlem yapılan farklı gün sayısı,
  `son` / `ilk` en yeni / en eski işlem kaç gün önce.
- **ÜRETİM SINIRI YOK.** Ölçü, değer, pencere, boyut ve dilim sayısı sınırlanmaz (önceki 400 / 990 değişken, 8 pencere,
  50 değer, 4 boyut, 12 dilim sınırları kaldırıldı). Tek kalan `adim_donusum.OZELLIK_EN_COK` (20.000) üretim sınırı
  değil TEKNİK emniyettir: yanlış bir çarpım (çok boyut × çok dilim, hepsi birbiriyle) milyonlarca değişkenlik liste
  kurup sunucuyu kilitlemesin. Değişken sayısı liste kurulmadan sayılır (`ozellik_sayisi`).
- **Adlar: en çok 30 karakter** (Oracle'da oluşturulabilsin), harfle başlar, yalnız büyük harf / rakam / alt çizgi.
  Ad = `ÖNEK_dilimkodları_pencere_ölçü` (ör. `ISL_GDN_KRP_7G_TOP`). **Sığmayan ad REDDEDİLMEZ, kodlar kısaltılır**
  (`adlari_sigdir`): en uzun parça (dilim kodu, ölçü kolonunun kodu, ön ek) adım adım kısalır; önce sesli harfler düşer
  (KRIPTO → KRPT → KRP), sonra sondan kırpılır; ilk harf kalır. Kısaltma tarifin TAMAMINDA aynıdır (bir kod her adda
  aynı yazılır), kayda işlenir (`tarif.kisaltilan`) ve formda bildirilir; form kısaltılmış kodları gösterir.
  Kısaltılmamış ad (`tam_ad`) değişken tablosunda ipucunda ve sözlükte «Kısaltılmamış adı» olarak durur.
- **Eksik / hatalı giriş reddedilmez, düzeltilir:** ön ek yazılmadıysa adımın adından; dilimin kodu yazılmadıysa
  içeriğinden (değer, sözcük, saat aralığı); aynı kod ikinci kez gelirse sonuna sayı; ters yazılan aralık düzelir;
  «birlikte süzülen» sayısı geçerli aralığa çekilir. Yalnız düzeltilemeyenler söylenir (olmayan kolon, değeri /
  sözcüğü olmayan dilim, tarih gerektiren seçimde tarih yokluğu).
- **Her değişkenin hesabı SQL olarak da yazılır** (`adim_donusum.ozellik_bilgisi`; sözlük lehçesi Oracle): ifade,
  dayandığı BÜTÜN kaynak kolonlar ve yardımcı kolonların anlamı (`AMP_GUN_FARK`, `AMP_GUN_NO`, `AMP_SAAT`, `AMP_D_<kod>`;
  iç sorguda bir kez hesaplanır). Baz tablonun sözlüğünde (`baz_tarif.sozluk`): `KAYNAK` = dayandığı bütün kolonlar,
  `URETIM` = adım + «Hesap (Oracle SQL): …» + yardımcı kolonlar + kısaltılmamış ad.
- **Değişken listesi ayrı istekle gelir.** Liste binlerce satır olabilir: sayfanın her cevabında yalnız SAYISI
  (`ozellik_sayisi`) ve imzası gider; liste `adim_ozellikler` işlemiyle, adım değişince bir kez istenir.
- **PYTHON TESTİ (çift kontrolün kod yarısı): süzgeç / pencere sayımı.** Adımın denetimi her dilime ve her pencereye
  kaynağın KAÇ SATIRI düştüğünü sayar (`denetim.suzgec_satir`; SQL ve pandas aynı) ve adım kartında tablo olarak
  gösterir. Hiç satırı olmayan dilimin / pencerenin değişkenleri hep 0 olur: sarı uyarı çıkar, adımın durumu «Bakmanız
  gereken var» olur.
- **DİL MODELİ (çift kontrolün yorum yarısı): «Dil Modelinin Baz Tablo Önerisi» geniş tarifi önerir**
  (`baz_oneri._tarif_govdesi`, `llm.SISTEM_BAZ_ONERI`): süzgeç boyutları (yön, değer, metindeki konu, saat dilimi, hafta
  sonu), birlikte süzülen boyut sayısı, tarihe dayalı ölçüler, bant yöntemi. Dil modeli SAYI yazmaz: saat dilimini
  adıyla (gece / sabah / öğle / akşam), gün aralıklarını yöntemiyle (`"es"` / `"ardisik"`) seçer; sayıları ve kodları
  kod yazar (`bant_araliklari`). Değerler tabloda görülenlerden olmalı; kişisel veri kolonunda süzgeç alınmaz. Oran /
  fark / pay önermemesi ve HER TABLOYU ÖNCE KENDİ İÇİNDE tekil kimlik düzeyine indirip SONRA birleştirmesi istemde
  yazılıdır (kural 11). Kaydedilmiş adımın denetim sayıları (`denetim_metni`) dil modeline gider: hiç satırı olmayan
  dilimi görür, yeniden yazdırınca düzeltir ve yorumunda söyler (kural 12).
- **pandas = SQL = Spark SQL.** Aynı tarif pandas'ta, SQL'de (test: sqlite) ve gerçek yerel Spark'ta (test: 526
  değişkenli tarif; beş dilim türü, Türkçe harfli metin araması, tarihe dayalı ölçüler) satır satır aynı sonucu verir.
  Gerçek Oracle'da ve canlı Dataiku'da ÇALIŞTIRILARAK doğrulanmadı.
- **Düzeltilen eski hatalar:** (1) denetim bittikten sonra formda bir kutuya yazınca sonuç alanı «Adım denetleniyor»a
  dönüyordu (form çizildiği andaki adım kaydını tutuyordu; `adimGuncel`); (2) yalnız gün penceresi olan adımda «son
  -∞ ay» yazan uyarı metni.
- **Henüz yok:** «en çok işlem yapılan karşı tarafın adedi» (iki aşamalı toplama); referans tarihi olmayan tabloda
  dayanak seçimi; üretilen değişkenlerin var olan bir veri setiyle karşılaştırılması.

## Tablonun parmak izi: kolon özeti bir kez hesaplanır, tablo değişmedikçe yeniden hesaplanmaz (`fe_agent/tablo_izi.py`)

**Sorun.** (1) Tablo hafızasına yalnız tablonun TAMAMINDAN hesaplanan özet yazılıyordu; büyük tabloda özet hep
örneklemdendir, bu yüzden her yeni çalışmada baştan hesaplanıyordu. (2) Hafızadaki özet, tablo sonradan değişmiş olsa
bile sorgusuz kullanılıyordu (yalnız kolon listesine bakılıyordu).

- **Özet her zaman tablo hafızasına yazılır** (`kaynak_tablolar/<TABLO>/kolon_ozeti.json`): tablonun tamamından da
  örneklemden de olsa; kapsamı özetin içinde yazar. Tek istisna: hafızada tablonun AYNI haliyle hesaplanmış TAM bir
  özet varken örneklemden gelen özet onun üstüne yazılmaz.
- **Çalışmada daha az kolon seçildiyse** (konfigürasyon) hafızadaki özet o kolonlara İNDİRİLİR; yeniden hesaplanmaz.
  Tabloya kolon eklendiyse hafızadaki özet yetmez, yeniden hesaplanır.
- **Parmak izi** (`tablo_izi.olc`; tablo OKUNMAZ): kolon adları ve tipleri (şema), dosyaların toplam boyutu ve dosya
  sayısı (Dataiku `basic:SIZE`, `basic:COUNT_FILES` ölçüleri; dosyaları listeler). Özet hesaplanırken, hesabın
  BAŞINDA alınır ve özetle birlikte saklanır (`ozet.iz`; hafızada `iz`).
- **Denetim** (`kaynak_sayfa.iz_denetle`): tablo sekmesi açılınca (`ozet` işlemi, `hafiza: 1`) özeti OLAN tabloda da
  bir kez istenir; tablonun şimdiki izi özetin iziyle karşılaştırılır. Aynı çalışmada tablo en sık 5 dakikada bir
  yeniden ölçülür (`IZ_DENETIM_SN`). Sonuç `t["iz_denetim"]` → alan `ozet.iz`:
  - `ayni`: özet yeniden hesaplanmadan kullanılır. Ekranda «Tablonun durumu»: yeşil «Özetten beri değişmedi», toplam
    boyut, dosya sayısı, son denetim zamanı.
  - `degisti`: kırmızı «Tablo değişti: kolon özeti geçersiz», NEYİN değiştiği sayılarıyla. Eski özet ekranda durur ama
    ona dayanan işler başlamaz (`ozet_gecerli_iste`): dil modeli yorumu (düğmeleri de gizlenir), tablo açıklaması, kolon
    açıklamaları, baz tablo önerisi. «Yeniden Hesapla» özeti tablonun yeni haliyle hesaplar.
  - `bilinmiyor`: gri «Değişim denetlenemedi», nedeni ipucunda (veritabanı tablosunda dosya bilgisi yok ya da ölçü
    okunamadı). Özet kullanılmaya devam eder; karar kullanıcıdadır.
- **Başka çalışmada yenilendiyse yeniden hesaplanmaz:** tablo değişmiş ama hafızada tablonun ŞİMDİKİ haliyle
  hesaplanmış bir özet varsa (başka çalışmada «Yeniden Hesapla» yapıldı) o özet kendiliğinden alınır.
- **Parmak izi olmayan eski özet** (bu özellikten önce hesaplanmış) yeniden hesaplatılmaz: ilk denetimde tablonun
  şimdiki izi DEVRALINIR (çipin ipucunda yazar); sonraki değişiklik buna göre yakalanır.
- **Değişken üretimi tabloyu yine bir kez okur** (kimlik başına toplama bütün satırları ister; kolon özeti bunun yerini
  tutmaz). Kolon özeti örneklemden kalabilir.

**Sınır / canlıda denenmedi:** `basic:COUNT_FILES` ölçüsünün ve şema okumasının canlı Dataiku'daki davranışı denenmedi
(`basic:SIZE` motor seçiminde zaten kullanılıyordu). Okunamazsa durum `bilinmiyor` olur, hata vermez. Aynı boyutta ve
aynı sayıda dosyayla yeniden yazılan tablo (içerik değişmiş, bayt sayısı birebir aynı) yakalanmaz. Hesap sürerken arka
uç yeniden başlarsa yarım kalan özet yine kaybolur. Adım denetimleri ve baz tablo henüz parmak izine bağlı değil.

## Özetleme: referans dayanağı, hedef sızıntısı uyarısı; soyad dilimi, düzenlilik ölçüsü, sözcük başından eşleşme

**Referans dayanağı** (özetleme adımının «Referans tarihi» seçimi; sırayla tercih edilir):
1. Aynı satırdaki kolon (her satırın kendi gözlem / başvuru tarihi). Kolon başka tablodaysa işlem tablosu önce o tabloyla
   birleştirilir, sonra özetlenir.
2. Sabit bir tarih (bütün satırlar için aynı).
3. **Kimliğin kendi son işlem tarihi** (`referans.tur = "son_olay"`): referans tarihi OLMAYAN tabloda, kullanıcı açıkça
   seçerse. Yalnız geniş tarif açıkken, gün içeren olay tarihiyle; ay penceresi kurulmaz. SQL'de pencere işlevidir
   (`MAX(gün) OVER (PARTITION BY anahtar)`; iç sorguda). «Son 7 gün» kimliğin son işlem gününden ÖNCEKİ 1 - 7 gündür;
   `0-0` son işlem günüdür. Dil modeli bunu önermez.
- **Hedef sızıntısı uyarısı** (`adim.referans_uyari`; `adim_birlestirme.hedef_tanimli`): dayanak sabit tarih ya da son
  işlem tarihiyken sayfadaki tablolardan birinde HEDEF kolonu belirtilmişse adım kartında sarı «Hedef sızıntısı riski»
  çıkar (hedefin gözlendiği tarihten sonraki işlemler de sayılabilir) ve adımın durumu «Bakmanız gereken var» olur. Dil
  modelinin önerisinde aynı durum «Sızıntı riski» çipiyle işaretlenir (`baz_oneri.SIZINTI_UYARISI`); istemde hedef
  varken sabit referans önermemesi yazılıdır (kural 13).
- **Denetimde «Referanstan Sonraki Satır»** (`denetim.ref_sonrasi`; SQL = pandas): olay tarihi referanstan sonra olan
  satır sayısı. Bu satırlar hiçbir pencereye girmez; sayının büyüklüğü referansın doğru seçilip seçilmediğini gösterir.

**Motor ekleri** (`fe_agent/degisken_uretim.py`):
- **Soyad dilimi** (`tur: "soyad"`; dilimde iki AD SOYAD kolonu ve `ayni`): iki kolonun SON SÖZCÜĞÜ (soyad) aynı /
  farklı olan satırlar (ör. gönderen ve alıcı aynı soyadlı → aile içi olabilir). Büyük / küçük ve Türkçe harf ayrımı
  yok; ikisi de dolu olmalı; tek harfli son sözcük ve kurum sonekleri (`KURUM_SONEKLERI`: AS, STI, LTD ...) ne aynı ne
  farklı sayılır. Satır başına bir kez hesaplanır (`AMP_D_<kod>` bayrağı). Oracle `REGEXP_SUBSTR`, Spark
  `REGEXP_EXTRACT`, PostgreSQL `SUBSTRING ... FROM`, SQL Server `RIGHT / CHARINDEX`. Adlar veritabanından çıkmaz; dil
  modeli yalnız kolon ADLARINI görür. SINIR: bu «aynı soyad»dır, «aile» değil: evlenince soyadı değişenler ayrı,
  yaygın soyadlı yabancılar aynı sayılır; ad kolonu «SOYAD AD» sırasındaysa son sözcük ad olur.
- **«İşlem yapılan farklı ay sayısı» ölçüsü** (`islev: "ay"`): düzenliliği gösterir. Konu (ör. kira) × yön ile
  birlikte: kira konulu GİDEN işlemin kaç ayda yapıldığı kiracılığı, GELEN işleminki ev sahipliğini gösterir. Ayrı bayrak
  üretilmez (ay sayısı ve adet zaten baz tabloda; bayrak ve artış / azalış model akışında türetilir).
- **Metin araması sözcüğün BAŞINDAN eşleşir:** metin sadeleşir (büyük harf, Türkçe harf, noktalama boşluk), başına
  ve sonuna boşluk eklenir, sözcük `'% SOZCUK%'` ile aranır. «kira» → «kira», «kirası», «kira-ödeme» bulunur;
  «ukira» bulunmaz. («kiraz» da bulunur: ek ile kök ayırt edilemez; gerekiyorsa sözcük daha uzun yazılır.) Önceki
  halde sözcük metnin herhangi bir yerinde aranıyordu.

**Doğrulama:** pandas = SQL (sqlite) = yerel Spark (1.081 değişkenli tarif; soyad, sözcük başı, ay sayısı; ayrıca son
işlem dayanağı). Gerçek Oracle'da ve canlı Dataiku'da çalıştırılmadı.

## Serbest metin kolonunun konuları: açıklamada ne yazıyor, hangi amaçla (`fe_agent/metin_tema.py`)

İşlem açıklaması gibi serbest metin kolonları modele doğrudan giremez; ama içinde işlemin AMACI yazar (kira, maaş,
borç, kripto ...). Tablo milyarlarca satır olabilir: **satırlar dil modeline verilmez.** Akış üç adımdır:

1. **Kod sayar (`say`).** Metin sadeleşir (büyük harf, Türkçe harf sade, noktalama boşluk); sözcüklere ayrılır. Her
   sözcük, ikili sözcük öbeği ve açıklamanın tamamı için kaç SATIRDA ve kaç FARKLI KİMLİKTE geçtiği sayılır.
   - **Gizlilik eşiği:** en az 5 farklı kimlikte (`EN_AZ_KIMLIK`; kimlik rolü yoksa satırda) geçmeyen sözcük listeye
     girmez; rakam içeren sözcükler de girmez (hesap numarası, kimlik numarası, tutar). Açıklamanın tamamında rakamlar
     `#` olur. Tek kişiye özel yazılar dil modeline gitmez.
   - **Nereden sayılır:** TABLONUN TAMAMINDAN (Dataiku'da Spark işi; `say_spark`). Örneklemden ya da ilk satırlardan sayım
     kaldırıldı (bkz. sondaki «Kural: Tablonun bir bölümünden değişken kararı verilmez» bölümü).
2. **Dil modeli konulara ayırır (`llm.metin_tema_oner`).** Yalnız sözcük listesini (sözcük | satır | kimlik) görür;
   her konu o konuyu anlatan sözcüklerdir. Anlamı çıkarılamayan / rastgele yazılmış sözcükleri «anlamsız» diye ayırır;
   kişi adlarını konu yapmaz. Kullanıcı not yazabilir (ör. «bahis ayrı konu olsun»); notlar birikir.
   - **Yazdığı her sözcük kodla doğrulanır (`temizle`):** sayım listesindeki bir sözcüğün başı olmayan sözcük atılır;
     bir sözcük tek konuda kalır. Dil modeli sayı yazmaz; yorumunda verilmeyen sayı geçen cümle atılır.
3. **Kod kapsamı ölçer (`kapsam`).** Her konuya kaç satır ve kaç kimlik düşüyor; açıklaması dolu olup hiçbir konuya
   girmeyen kaç satır var ve onlarda en sık geçen sözcükler neler. İkinci turda («Konuları Yeniden Önert») dil modeli
   önceki konuları ve bu kapsam dışı sözcükleri de görür, eksik konuyu tamamlar.

**Ekranda:** özetleme adımında «Metin içeriyor» türündeki süzgeç boyutunda «Konuları Dil Modeline Önert» düğmesi. Sonuç
tablosu: Konu | Sözcükler | Satır | Satır Oranı | Kimlik; «Anlamı çıkarılamayan» ve «Hiçbir konuya girmeyen» ayrı
satırdır. «Konuları Dilimlere Yaz» konuları boyutun dilimleri yapar (kod konunun adından; elle değiştirilebilir).
«Açıklaması dolu olup hiçbir konuya girmeyen satırlar da ayrı bir dilim olsun» kutusu `DIGER` dilimini ekler
(tarifte boyutun `diger: true` alanı; SQL: metin dolu VE konuların hiçbir sözcüğü geçmiyor).

**Değişkenler:** konu × pencere × ölçü (adet, toplam tutar, işlem yapılan gün / ay sayısı, en yeni işlem ...) tablonun
TAMAMINDAN, öteki süzgeçlerle aynı tek geçişte üretilir; başka boyutlarla (yön, soyad, saat) birlikte de süzülür.
Kullanım örnekleri: «kira konulu GİDEN işlemin yapıldığı ay sayısı» (düzenli kira ödeyen), «kripto konulu işlem adedi,
son 30 gün ve önceki 30 gün» (artış / azalış model akışında türetilir), «anlamı çıkarılamayan açıklamalı işlem adedi».
Ayrı bayrak (kripto ile ilgileniyor mu) üretilmez: adet > 0 ile aynı bilgidir, model akışında türetilir.

**Baz tablo önerisi:** kayıtlı konular dil modeline «KONULAR» diye verilir; öneri konuları süzgeç dilimi olarak
kullanabilir ve `"diger": true` isteyebilir.

**Sınırlar:** sayım tablonun bir bölümünden yapılır, seyrek konular listeye girmeyebilir («Hiçbir konuya girmeyen»
oranı bunu gösterir; değişkenler yine tamamdan üretilir). Eşleşme sözcük başındandır, anlamdan değil: «kira» ile
«kiraz» ayrılmaz; ironi, yazım hatası, kısaltma yakalanmaz. Konular tabloya kaydedilir; tablo değişirse kendiliğinden
yenilenmez (yeniden önerilir). Gerçek bir dil modeli çağrısıyla ve canlı Dataiku'da doğrulanmadı.

## Baz tablonun son denetimi: tablo oluşunca kodla testler ve dil modelinin yorumu (`fe_agent/baz_denetim.py`)

Adımlar tek tek denetlenir; ama modele giren SON tablodur. Baz tablo oluşur oluşmaz (`akis_faz01._baz_tarif_uygula`)
son tablo kodla ölçülür, sonuç akıştaki «Baz tablo oluşturuldu» mesajına «SON DENETİM» başlığıyla yazılır ve
`durum["birlestirme"]["denetim"]` altında saklanır. Dil modeli yalnız bu sonuç satırlarını YORUMLAR (çift dikiş).

**Testler (hepsi kod):**
1. **Satır = tekil kimlik.** Kimlik kolonları adımların yapısından bulunur (`anahtar`): son adım özetlemeyse anahtarı;
   birleştirmeyse SOL kaynağının kimliği (sağ kaynak anahtarda tekil değilse satırlar çoğalır: bu test onu yakalar);
   düzeltmede tekilleştirme anahtarı; ham tabloda iskeletin anahtarı ve gözlem tarihi, yoksa «Tekil Kimlik» (ve
   «Dönem») rolleri. Belirlenemezse test «denetlenemedi» der ve ne yapılacağını yazar.
2. **Üretilen değişkenler tek tek:** hep boş; hep 0; hiç değişmeyen; birbirinin aynısı olan değişkenler (grup grup).
3. **Tutarlılık (değişkenler arası).** Kurallar tarifin YAPISINDAN türetilir, ada bakılmaz (`kurallar`):
   - süzgeç: süzgeçli değer, bir süzgeci kaldırılmış halini aşamaz (adet, dolu, gün / ay sayısı, farklı değer sayısı,
     karşı taraf sayaçları; en büyük / en küçük);
   - pencere: dar pencerenin değeri onu kapsayan pencereyi aşamaz (aynı ölçü, aynı süzgeç);
   - toplam: ardışık iki gün penceresinin toplamı ikisini kapsayan pencereye eşittir (adet, dolu, toplam, gün
     sayısı; ör. 1-3 + 4-6 = 1-6).
   Bozulan kural üretimde ya da birleştirmede hata demektir (kaç satırda, hangi kural yazar).

**Kapsam:** tablo bellekteyse (küçük sonuç) tamamı; değilse yazılan veri setinin ilk satırları: en çok 50.000 satır
ve 10 milyon hücre (`OKUNAN_SATIR`, `OKUNAN_HUCRE`; 1.000 kolonlu tabloda 10.000 satır; mesajda yazar). «Satır = tekil kimlik» büyük tabloda da TAMAMINDA ölçülür: Spark yolunda işin içinde
(`tarif_spark.tekil_say`), veritabanı yolunda ayrı bir sayım sorgusuyla (`tam_tekil_sql`; tarifin sorgusunu bir kez
daha çalıştırır).

**Durum:** «sorun yok» / «bakmanız gereken var» (hep 0, hep boş, aynı değişken, kimlik belirlenemedi) / «düzeltilmesi
gereken var» (tekrar eden kimlik ya da bozulan kural).

**Dil modelinin yorumu** (`llm.baz_denetim_yorum`): adımların metnini ve sonuç satırlarını görür; verilmeyen sayı
içeren cümlesi atılır; cevap gelmezse «Alınamadı» yazar. Denetim çökerse baz tablo yine oluşmuştur: mesajda nedeni
yazar. Denetim tabloyu DEĞİŞTİRMEZ.

**Sınır:** büyük tabloda değişken testleri ilk satırlardadır (bütün tabloda hep 0 olmayan bir değişken ilk satırlarda
hep 0 görünebilir); sonuç bugün yalnız akış mesajında görünür (Kaynak Tablolar sayfasında ayrı bir tablo yok).

## Karşı taraf ölçüleri: iki aşamalı toplama (`fe_agent/degisken_uretim.py`)

Bazı sorular tek toplamayla cevaplanmaz: «en çok işlem yapılan kişiyle kaç işlem yapılmış», «kaç kişiyle karşılıklı
para alışverişi var». Bunlar önce KİMLİK × KARŞI TARAF düzeyinde, sonra kimlik düzeyinde toplanır.

**Karşı tarafın tanımı** (tarifte `karsi`; formda yalnız bir karşı taraf ölçüsü seçilince sorulur):
- `{"gonderen", "alici", "kimlik"}`: kimlik gönderene eşitse karşı taraf alıcı, alıcıya eşitse gönderen; işlemin yönü
  de buradan bilinir. Tek anahtar kolonu varsa kimlik odur.
- `{"kolon"}`: karşı taraf tek kolonda (yön bilinmez; «karşılıklı» ölçüsü hesaplanamaz).
- Karşı tarafı BOŞ olan ve kimliğin KENDİSİ olan (kendine transfer) satırlar karşı taraf sayılmaz.

**Ölçüler** (her biri öteki ölçüler gibi süzgeç × pencere ile çarpılır; ad kodları parantezde):
`kt_say` (KTS) işlem yapılan farklı karşı taraf sayısı; `kt_enb` (KTEB) en çok işlem yapılan karşı tarafla yapılan
işlem sayısı; `kt_tekrar` (KTTK) birden çok kez işlem yapılan karşı taraf sayısı; `kt_karsi` (KTKR) hem para
gönderilen hem para alınan karşı taraf sayısı; `kt_top` (KTTP, kolonlu) karşı taraf başına toplamın en büyüğü.
Karşı tarafı olmayan kimlikte hepsi 0'dır (boş değil). Oran / pay üretilmez (ör. en yoğun karşı tarafın payı model
akışında KTEB ve AD'den türetilir).

**Nasıl hesaplanır (tek okuma, birleştirme yok):** iç sorguda `AMP_KARSI` (ve `AMP_YON`) satır başına bir kez; onun
üstünde ara değerler PENCERE İŞLEVİYLE (`SUM(...) OVER (PARTITION BY anahtar, AMP_KARSI)`: aynı kimlik ve aynı karşı
tarafın işlem sayısı `AMP_KA_n`, toplamı `AMP_KP_n`, yön sayısı `AMP_KK_n`); dış sorguda kimlik başına
`MAX` / `COUNT(DISTINCT ...)`. Aynı süzgeç × pencerenin ara değeri bir kez hesaplanır. pandas karşılığı aynı sonucu
verir (`_ara_pandas`). Denetim sayımlarına «karşı tarafı belli olan satır» eklenir; 0 ise ekranda uyarı çıkar.

**Örnek kullanımlar:** farklı soyadlı × gelen × `kt_say` = aile dışından kaç farklı kişiden para geliyor; `kt_enb` ve
`adet` birlikte tek kişiye yoğunlaşmayı gösterir; «Sohbet» konusu × `kt_karsi` karşılıklı yazışılan kişi sayısıdır.

**Maliyet:** ara değer sayısı = süzgeç birleşimi × pencere (× ölçü türü). Çok boyutlu tarifte bu ölçüler iç sorguyu
genişletir; gerekiyorsa karşı taraf ölçülerini ayrı, az boyutlu bir özetleme adımında üretin.

**Doğrulama:** pandas = SQL (sqlite) = bağımsız iki aşamalı hesap; yerel Spark'ta iki senaryo (gönderen / alıcı ve
tek kolon). Gerçek Oracle'da ve canlı Dataiku'da çalıştırılmadı. Ayrıca: 1.320 değişkenli geniş tarif yerel Spark'ta
1 GB bellekle kod üretiminde bellek hatası verdi, 3 GB ile geçti; canlıda sürücü / yürütücü belleği buna göre olmalı.

## Kolon özeti: arka uç iş sürerken yeniden başlarsa süren Spark işine yeniden bağlanılır

**Sorun:** özet işinin durumu yalnız webapp arka ucunun belleğindeydi. HTML / JS / Python kaydedilince Dataiku arka
ucu yeniden başlatır; bellek silinir. Dataiku'daki Spark işi (Jobs ekranında) sürer ama sayfa onu tanımaz: «Henüz
hesaplanmadı» ve «Özeti Hesapla» görünür, iş bitince sonucunu okuyan da kalmaz. «Özeti Hesapla»ya yeniden basılırsa
süren iş durdurulup baştan başlatılırdı.

**Çözüm (`kaynak_sayfa.ozet_devam_dene`, `tam_ozet.spark_ozet(devam=...)`, `spark_is.devam_bekle`):**
- Spark işi Dataiku işi olarak başlamadan ÖNCE taslağa «süren iş kaydı» yazılır (tablonun `ozet_kosu` alanı: koşu
  kimliği, başlangıç zamanı, tablonun o andaki parmak izi). İş bitince (her sonuçta) kayıt silinir.
- Sayfa verisi kurulurken kaydı olup bu sürecin tanımadığı iş «çalışıyor» diye gösterilir ve arka planda yeniden
  bağlanılır. Yeni iş BAŞLATILMAZ, süren iş durdurulmaz:
  - iş hâlâ sürüyorsa (Dataiku'da aynı çıktıyı kuran süren iş var ve istek değişkenindeki koşu kimliği aynı) bitmesi
    beklenir; ilerleme, adımlar ve o ana kadar gelen değerler eskisi gibi ekrana gelir, süre ilk başlangıçtan sayılır;
  - iş o arada bittiyse (sonuç dosyası bu koşunun) sonuç doğrudan okunur ve özet yazılır;
  - ne süren iş ne sonuç varsa ne olduğu yazılır («Önceki kolon özeti hesabı tamamlanmadan durmuş ...»).
- Özet, işin BAŞINDA alınan parmak iziyle yazılır; tablo o günden beri değiştiyse sonraki denetim «Tablo değişti» der.
- Kayıt yokken (iş bu özellikten önce başlatılmış ya da kayıt yazılamamış): sekme açılınca ya da «Özeti Hesapla»
  denince işin kilidine bakılır; kilit hâlâ bu çalışmada ve bu tablo içinse (iş bitince bırakılır; kalmışsa arka uç iş
  sürerken yeniden başlamıştır) son isteğin koşusuna bağlanılır. Kilit başka çalışmadaysa ya da iş süresinden eskiyse
  bağlanılmaz.
- «Yeniden Hesapla» bağlanmaz: baştan hesaplar (süren iş, yeni iş başlatılırken durdurulur).

**Kapsam dışı:** Spark webapp sürecinin İÇİNDE çalışıyorsa (Dataiku işi açılmadıysa) ya da tablo veritabanında /
okuyarak özetleniyorsa hesap arka uçla birlikte durur; bağlanılacak iş yoktur. Örneklem veri seti, baz tablo ve
gösterge paneli işlerinde aynı yeniden bağlanma henüz yok. Canlı Dataiku'da doğrulanmadı (testler sahte proje / iş
nesneleriyle).

## Kolon özeti: süre «Hesap Adımları» başlığının yanında tek satır

Spark yolunda (adım tablosu görünürken) süre iki ayrı satırdaydı: üstte «Geçen süre ...», altında «Hangi adım ne kadar
sürdü. Biten adımların toplamı ...». Şimdi başlığın yanında tek satır:
- iş sürerken: «12 dk 45 sn'dir sürüyor · biten adımlar 7 dk 13 sn sürdü.» (yerinde güncellenir; bölüm yeniden kurulmaz);
- iş bitince: «İşin tamamı 8 dk 32 sn sürdü · adımların toplamı 8 dk 33 sn.»

Adım tablosu olmayan yollarda (veritabanı, okuma) ve iş sırada beklerken not satırı eskisi gibidir («Kolon özeti
tablonun tamamından hesaplanıyor: <aşama>. Geçen süre ...»). Görünen adım tablosu ÖNCEKİ hesabınsa yeni iş için not
satırı ayrı yazılır, tablo başlığı önceki hesabın süresini gösterir.

**Süre biçimi (`sureYaz`, `sureDir`; Kaynak Tablolar sayfasının bütün süreleri):** gün, saat, dakika, saniye, salise;
yalnız DOLU birimler yazılır, sıfır olan birim hiç yazılmaz («0 gün», «0 sa», «0 sn» yok).
- 5.257 sn → «1 sa 27 dk 37 sn»; 93.784 sn → «1 gün 2 sa 3 dk 4 sn»; 3.600 sn → «1 sa»; 172.805 sn → «2 gün 5 sn»;
- adım süreleri sunucudan saniyenin onda biri duyarlıkla gelir: 21,3 sn → «21 sn 30 salise» (salise burada saniyenin
  yüzde biri; geçen süre tam saniye geldiği için onda salise yazmaz);
- «...'dir sürüyor» eki son birime uyar: «1 sa'tir», «1 gün'dür», «2 sa 1 dk'dır», «37 sn'dir»;
- aynı biçimleyici sayfadaki «Geçen süre ...» ve «... önce başladı» notlarında ve adım tablosunun «Süre» sütununda
  kullanılır. Değişken geliştirme sayfasının üst şeridindeki sayaç ayrı bir işlevdir, değişmedi.

## Örneklem veri seti: kimlik bazlı, hedef dengeli, tarafların bütün satırlarıyla (`fe_agent/ornek_spark.py`)

**Neden:** rastgele satır / dosya örneklemi bir kimliğin ve bir alıcının işlemlerini BÖLER. «Bu alıcıya geçen hafta 30
EFT geldi» örneklemde «3» görünür; dolandırıcı hesap sıradan bir hesap gibi durur. Değişken geliştirmek için böyle bir
örneklem işe yaramaz.

**Ne zaman:** tablonun «Tekil Kimlik» rolü seçiliyse «Örneklem Veri Setini Oluştur» bu yöntemle çalışır (kolon özeti
gerekmez). Kimlik rolü yoksa eski yöntem (özetin seçtiği dosyalar) kalır. Kolon özetinin kendi hızlı örneklemi
RASTGELE kalır: özetin işi kolonları tanımaktır; hedef dengeli örneklemde ortalama ve yüzdelikler az sınıfa kayar.

**Nasıl seçilir (`kimlik_plan`, `kimlik_ornegi`):**
1. **Kimlik seçilir, satır değil.** Seçilen kimliğin tablodaki BÜTÜN satırları alınır (ÇEKİRDEK satırlar). Hedeflenen
   büyüklük yaklaşık 100 milyon çekirdek satırdır (kimlik sayısına, kimlik başına ortalama satırla çevrilir).
2. **Hedef dengesi.** Kimliğin hedefi (0 / 1; kimliğin satırlarındaki en büyük değer) bu tablonun «Hedef» kolonundan,
   yoksa sayfadaki başka bir Dataiku veri setinden okunur (o tabloda «Hedef» ve aynı sayıda «Tekil Kimlik» kolonu
   seçili olmalı; kimlikler sırayla eşleştirilir). Az olan sınıfın örneklemdeki payı en az SEÇİLEN YÜZDE olur
   (varsayılan %10; %0 – %100 arasında her değer yazılabilir):
   - doğal payı zaten o kadar ve üstüyse iki sınıf aynı oranla seçilir (pay «en az»dır; doğal oran düşürülmez);
   - değilse az sınıftan hedefin o yüzdesi kadar (yetmiyorsa HEPSİ), çok sınıftan onun (100 − yüzde) / yüzde katı
     alınır (%10'da 9 katı). Az sınıf çok azsa örneklem hedeften KÜÇÜK kalır (denge bozulmaz);
   - %0: dengeleme yok (doğal oran). %50'nin üstü: tabloda az olan sınıf örneklemde çoğunluk olur. %100: yalnız az
     olan sınıfın kimlikleri alınır (öteki sınıfın ağırlığı olmaz);
   - hedef yoksa ya da tek sınıf varsa denge kurulamaz; kimlikler tek oranla seçilir ve nedeni raporda yazar.
   Hedefi bilinmeyen kimlik çekirdeğe alınmaz. Seçim kimliğin özetiyle (hash) yapılır: aynı tabloda aynı kimlikler.
3. **Karşı taraflar (İSTEĞE BAĞLI).** Her tabloda ikinci bir taraf yoktur: tek kimlikli tabloda (kimlik başına tek
   satır da olabilir; müşteri, başvuru) hiçbir kolon seçilmez, satırda «Yok» yazar; örneklem yalnız seçilen
   kimliklerin satırlarından oluşur, çekirdek / bağlam ayrımı ve karşı taraf sayısı ekranda gösterilmez.
   «Karşı taraf kolonları» satırında seçilen kolonlar (alıcı / gönderen kimliği; en çok 6): çekirdek
   satırlarda geçen her taraf değerinin tabloda geçtiği BÜTÜN satırlar da alınır (BAĞLAM satırlar; değer hangi taraf
   kolonunda geçerse geçsin). Boş taraf değeri taraf sayılmaz. Hiçbir taraf dışarıda bırakılmaz; çok işlemli taraflar
   (kurum, tahsilat hesabı, «bilinmiyor» kodu) örneklemi büyütür: boyut iş bitince raporda yazar.

**Yazılan veri seti:** kaynak kolonlar + `AMP_ORNEK_ROL` («cekirdek» / «baglam») + `AMP_ORNEK_AGIRLIK`.
- MODEL GÖZLEMİ ÇEKİRDEK KİMLİKLERDİR. Bağlam satırlarının kimliği örneklemde eksiktir (yalnız o tarafla olan
  işlemleri vardır): yalnız taraf değişkenleri (ör. bu alıcıya gelen işlem sayısı) için kullanılır.
- AĞIRLIK = 1 / kimliğin seçilme oranı (bağlamda boş). Hedef dengeli örneklemde olay oranı tablodakinden yüksektir;
  tablonun olay oranına ağırlıkla dönülür. Ağırlıksız hesaplanan oran ve ortalamalar tabloyu değil örneklemi anlatır.

**Rapor (ekranda; sayıların hepsi işte hesaplanır):** toplam / çekirdek / bağlam satır, tablonun payı; «Örneklemin
Kimlikleri» tablosu (sınıf başına tabloda ve örneklemde kimlik, seçilme oranı, ağırlık), az sınıfın tablodaki ve
örneklemdeki payı, taraf sayısı. Taraf kolonu başına en çok satırlı tarafların yalnız satır sayıları saklanır
(değerleri yazılmaz).

**Maliyet:** tablo üç kez taranır (kimlik sayımı: yalnız kimlik / hedef kolonları; taraf listesi; satırların
yazılması) ve seçilen kimlik / taraf listeleriyle birleştirilir. Rastgele dosya örnekleminden çok daha pahalıdır.

**Doğrulama:** yerel Spark'ta bağımsız pandas sayımıyla (kimlikler bölünmüyor, tarafların bütün satırları geliyor, az
sınıf 1 / 10, ağırlıklar tabloya geri dönüyor). Canlı Dataiku'da ve gerçek boyutta çalıştırılmadı.

## Kolon özeti: çok büyük tabloda tam tarama varsayılan olarak yapılmaz («Tamamını Tara»)

Çok büyük tabloda (satır sayısı örneklemin 2 katını aşan; örneklem 100 milyon satır) iş şu adımlardan sonra BİTER:
dosya bilgilerinden kesin ölçüler → örneklem → örneklemde kategorik çıkan kolonların bütün değerleri tablonun
tamamından → tarih takvimi tablonun tamamından. Kalan tam tarama (temel ölçüler, kalan kategorikler, yüzdelikler)
yapılmaz; o adımlar «Atlandı» görünür.

- **Tablonun tamamından (kesin):** satır sayısı; en küçük / en büyük ve boş oranı (dosya bilgisinden; ondalık
  kolonlarda boş oranı örneklemden: dosya bilgisi NaN'i boş saymaz); kategorik kolonların değerleri; tarih takvimi.
- **Örneklemden («Örneklem» işaretli):** ortalama, sapma, yüzdelikler, farklı değer sayısı.
- Başlık bunu yazar («Çok büyük tabloda tam tarama yapılmadı: ...»). **«Tamamını Tara»** kalan ölçüleri de tablonun
  tamamından hesaplatır (`ozet_baslat(tam=True)` → işe `tam_tarama: true`). «Yeniden Hesapla» tam taramasız çalışır.
- Örneklem dosya düzeyinde alınır (dosya listesine eşit aralıklarla yayılmış dosyalar; dönem / segment rolü varsa
  onlara göre). Dosyalar ölçülen değere göre sıralıysa örneklem ortalaması sapabilir; şüphede «Tamamını Tara».
- Küçük tabloda değişen bir şey yok: tablo zaten tamamından hesaplanır.

## Örneklem stratejisi: örneklem veri seti oluşturulmadan önce tablo başına sorulur

Doğru örneklem tablodan tabloya değişir: her kimliğin tek satırı olan tabloda (müşteri, başvuru) rastgele satır yeter;
işlem tablosunda kimlik bazlı gerekir. Bu yüzden yöntem varsayılanla seçilmez, KULLANICIYA SORULUR:
`t["ornek_strateji"] = {"yontem", "az_pay", "hedef_satir"}` (tabloyla saklanır; `kaynak_sayfa.ornek_stratejisi`).

- **Yöntem seçilmeden iş başlamaz.** «Örneklem Veri Setini Oluştur» kapalıdır, sarı «Yöntem seçin» görünür; sunucu da
  reddeder («Önce örneklem stratejisini seçin ...»).
- **Yöntemler** (çiple seçilir, hemen kaydedilir; her birinin ne için olduğu ipucunda):
  - *Kimlik bazlı*: kimliğin bütün satırları (yukarıdaki bölüm). «Tekil Kimlik» rolü ister.
  - *Rastgele satır*: her satır aynı olasılıkla (`ornek_spark.satir_ornegi`). Rol ya da kolon özeti istemez.
  - *Rastgele dosyalar*: kolon özetinin seçtiği dosyalar (önceki davranış). Özette örneklem olmasını ister.
  Bu tabloda kurulamayan yöntemin çipi kapalıdır; nedeni ipucunda yazar.
- **Alt seçimler** yönteme göre görünür (varsayılanları seçili gelir, değiştirilebilir):
  - *Örneklem büyüklüğü* (kimlik bazlı, rastgele satır): 10 / 50 / 100 / 500 milyon satır; varsayılan 100 milyon.
    Kimlik bazlıda seçilen kimliklerin satırlarının hedefidir; karşı taraf seçildiyse onların satırları buna eklenir.
  - *Hedef dengesi* (kimlik bazlı): YÜZDE olarak. Hazır çipler: dengeleme yok / %5 / %10 / %20 / %50; yanındaki kutuya
    %0 – %100 arasında istenen değer yazılır (küsuratlı da olur; Enter ya da kutudan çıkınca hemen kaydedilir). Kutu
    hep yürürlükteki değeri gösterir; değer hazır çiplerden biri değilse kutu seçili görünür. Aralık dışı değer
    kaydedilmez, sarı «0 ile 100 arasında yazın» çıkar; sunucu da reddeder. Varsayılan %10. Yanında hedefin nereden
    okunacağı yazar.
  - *Karşı taraf kolonları* (kimlik bazlı; isteğe bağlı): alıcı / gönderen gibi ikinci bir tarafın kimlik kolonları;
    seçilmediyse gri «Yok». (Eski adı «Örneklemin tarafları»ydı; ne olduğu anlaşılmıyordu.)
  - Kimlik başına tek satırlı tabloda hedef dengesi isteniyorsa da «Kimlik bazlı» seçilir: «Rastgele satır» hedefe
    bakmaz.
- Seçenek listeleri sunucudan gelir (`ORNEK_YONTEMLER`, `ORNEK_AZ_PAYLAR`, `ORNEK_BUYUKLUKLER`); arayüz kendi listesini
  tutmaz. Sonuç satırında örneklemin hangi yöntemle kurulduğu çiple yazar.

## Kaynak tablo sekmesi: yukarıdan aşağı dört grup, ön filtre, az olan sınıfın tamamı

**Neden:** örneklem stratejisi kolon özetinin İÇİNDEYDİ ama kimlik ve hedef sayfanın en altındaydı; hangi tablonun
tablonun tamamından, hangisinin örneklemden olduğu da anlaşılmıyordu. Sekme artık HEP yukarıdan aşağı ilerler; her
adım yalnız üstündekilere dayanır. Her grubun başlığında harfi, adı, KAPSAMI (mavi çip) ve tek satır ne yapıldığı yazar.

| Grup | Kapsam | Bölümler |
|---|---|---|
| A · Tabloya Bakış | tablonun tamamı (çok büyük tabloda «Örneklem» işaretli ölçüler hızlı örneklemden) | 01 İlk Satırlar, 02 Kolon Özeti, dil modelinin yorumu |
| B · Tabloyu Tanımla | tablonun tamamı | 03 Tablo Açıklaması, 04 Kolon Açıklamaları, 05 Tekil Kimlik / Hedef / Dönem / Segment, 06 Çalışılacak Kolonlar (eski «00 Konfigürasyon») |
| C · Çalışma Örneklemi | filtre yoksa bütün satırlar, varsa filtreden geçenler | 07 Ön Filtre, 08 Örneklem Stratejisi, 09 Örneklem Veri Seti |

C grubu yalnız Dataiku veri setlerinde görünür (sunucu tablosunda örneklem veri seti kurulmaz). Arayüzde C grubunu
`ornekCiz` çizer (eskiden `ozetCiz` içindeydi).

**07 Ön Filtre (`fe_agent/on_filtre.py`):** örneklem seçilmeden ÖNCE evren daraltılır. Koşul satırları VE ile bağlanır
(en çok 20). Kolonun ailesi tablonun şemasından gelir ve kullanılabilecek koşulları belirler:
- sayı: eşittir, eşit değildir, büyüktür, büyük ya da eşittir, küçüktür, küçük ya da eşittir, arasında (iki uç dahil),
  şunlardan biri, şunlar hariç, dolu, boş;
- tarih: aynı karşılaştırmalar, arasında, dolu, boş (GÜN düzeyinde: saat atılır; tarihi metin tutan kolonda ilk 10 karakter);
- metin: şunlardan biri, şunlar hariç, içerir (büyük / küçük harf ayırmaz), karşılaştırmalar (sözlük sırası: `202401`
  biçimli dönem için doğru çalışır), dolu, boş.
- BOŞ DEĞER: karşılaştırma, «biri» ve «içerir» boş satırı almaz; «eşit değildir» ve «hariç» boş satırı ALIR.
- Kolon özetinde kategorik olan kolonda «Değerlerden Seç» bütün değerleri (paylarıyla) çip olarak açar; tıklanan değer
  koşula girer. Değer elle de yazılabilir.
- Koşul tamamlanınca HEMEN kaydedilir (`ornek_filtre_kaydet`, `t["ornek_filtre"]`); eksik koşul yalnız ekranda durur
  (sarı «Eksik») ve uygulanmaz. «Yürürlükteki filtre» satırı sunucuda kayıtlı filtreyi gösterir.
- Filtre KAYNAK VERİYİ DEĞİŞTİRMEZ. Örneklem işinde kolon seçiminden ÖNCE uygulanır (filtre kolonu çalışılan kolonlar
  arasında olmak zorunda değil), her yöntemde geçerlidir; kimlik bazlıda karşı tarafların ek satırları da filtreye uyar
  («kimliğin bütün satırları» artık «filtreden geçen bütün satırları» demektir).
- Spark koşulu (`spark_kosul`) ve aynı kuralın pandas karşılığı (`pandas_maske`) testte birbirine karşı denetlenir.
- Filtreden geçen satır sayısı önceden yazılmaz (ayrı bir tam tarama ister); iş bitince raporda görünür.

**08 Örneklem Stratejisi: «Az olan sınıfın tamamı»** (kimlik bazlıda büyüklük seçeneği; `hedef_satir = 0`,
`kimlik_plan(..., az_hepsi=True)`): büyüklüğü satır hedefi değil az olan sınıf belirler. Hedefte az olan sınıfın BÜTÜN
kimlikleri alınır, öteki sınıftan hedef dengesindeki yüzdeyi tam tutturacak kadar ((100 − yüzde) / yüzde katı) alınır.
Ör. tabloda %5 olan sınıf ve %10 denge: az sınıfın hepsi + 9 katı öteki sınıf. Az sınıfın tablodaki payı istenen
yüzdeden büyükse bütün kimlikler alınır (nedeni raporda yazar). Hedef yoksa ya da denge %0 ise iş başlamaz (nedeni
söylenir). «Yaklaşık N milyon satır» seçenekleri eskisi gibidir (satır hedefi; az sınıftan hedefin yüzdesi kadar).

**09 Örneklem Veri Seti:** sonuç satırında örneklemin hangi ön filtreyle kurulduğu mavi çiple yazar. Örneklem kurulduktan
sonra filtre / strateji / karşı taraf / kimlik / hedef / kolon seçimi değişirse sarı «Ayarlar değişti: yeniden
oluşturun» çıkar (`ornek_ayar_imzasi`; veri seti yeniden oluşturulana kadar eski ayarlarla kalır).

**Akış bölgesi (`spark_is.bolgeye_koy`):** Platformun Flow'da oluşturduğu her şey kayıt klasörünün bulunduğu akış
bölgesinde durur: çalışmanın BAZ ve UPDT veri / sözlük tabloları, sade tablo, örneklem, işlerin çıktı veri setleri, sonuç
klasörleri ve reçeteleri. İstisna yoktur. Hedef bölge şöyle bulunur: kayıt klasörü (`AMP_KAYITLAR`) özel bir bölgedeyse
o bölge. Kayıt klasörü Default bölgede kalmışsa önceki kayıt klasörünün (`PROJE_HAFIZASI`) bölgesi, kayıt klasörü de
oraya taşınır. İkisi de Default'taysa projede platforma ayrılmış bölge yoktur, hiçbir şey taşınmaz. Denetim yalnız
oluştururken değil çıktının her kullanımında yapılır (`_cikti_kur`, `veri_seti_hazirla`, `baz_tarif._veri_seti_kur`):
daha önce Default'ta oluşmuş çıktı da ilk kullanımda taşınır, elle Default'a geri alınan çıktı yeniden konur. Bölgede
olduğu görülen çıktı 10 dakika yeniden sorulmaz. Bölge okunamazsa ya da taşıma hata verirse iş durmaz, neden arka uç
günlüğüne «akış bölgesine taşınamadı» satırıyla yazılır. Önceki sürümde yalnız örneklem taşınıyordu ve hedef bölge
yalnız `AMP_KAYITLAR` klasöründen okunuyordu: klasör Default'taysa hiçbir şey taşınmıyordu.

**Doğrulanmayanlar:** canlı Dataiku'da ve gerçek veri boyutunda çalıştırılmadı (akış bölgesi çağrıları sahte proje
nesneleriyle denendi).

## Çalışma verisi (örneklem / tablonun tamamı) ve D · Örneklemin Özeti

**Çalışma verisi** (tablonun başlık kartında, çiple; `t["calisma_verisi"]`, `kaynak_sayfa.calisma_tablosu`): sonraki
adımların tabloyu NEREDEN okuduğu. Örneklem veri seti İLK KEZ oluşunca kendiliğinden «Örneklem» olur; kullanıcı
«Tablonun tamamı»na dönebilir (sonraki yeniden oluşturmalarda seçimi korunur). Örneklem yokken «Örneklem» kapalıdır.

Seçime UYAN adımlar:
- **Baz tablo (Spark yolu; `baz_tarif.calisma_eslemesi`, `_spark_calistir`):** tarif ve sorgu DEĞİŞMEZ; yalnız okunan
  veri seti değişir (işin girdileri ve görünümleri örneklem veri setine döner). Örneklemli tarif tablo küçük olsa da
  Spark yolundan çalışır (pandas yolu kaynak tabloyu okurdu). Sonuç mesajında «Çalışma verisi: X tablosu ÖRNEKLEMİNDEN
  okundu; baz tablo tablonun tamamı değildir» yazar.
- **Metin konuları:** örneklem seçiliyse örneklem veri setinden, değilse ilk satırlardan.

Seçime UYMAYAN (hep tablonun kendisinden): ilk satırlar, A grubundaki kolon özeti ve dil modeli yorumu, iskelet
denetimi, gösterge paneli; veritabanı (sunucu) tabloları ve pandas yolu.

**Çekirdek kısıtı (`tarif_spark.cekirdek_kisitla`):** kimlik bazlı örneklem, seçilen kimliklerin satırlarına ek olarak
karşı tarafların BAŞKA kimliklere ait satırlarını da taşır (`AMP_ORNEK_ROL = "baglam"`); o kimliklerin verisi eksiktir
ve model gözlemi değildir. Bağlam satırlar hesaba GİRER (karşı taraf düzeyindeki toplamalar için gereklidir), ama baz
tablonun SONUCUNDAN bağlam kimliklerin satırları atılır: yalnız örnekleme seçilen (çekirdek) kimlikler kalır. Kısıt
ancak tablonun «Tekil Kimlik» kolonları sonuçta AYNI adla varsa uygulanır (değerler metne çevrilip kırpılarak
eşleştirilir); yoksa sonuç olduğu gibi kalır ve mesajda «DİKKAT: ... AYIKLANAMADI» yazar. Karşı taraf seçilmeden
kurulan örneklemde bağlam satırı olmadığı için kısıt gerekmez.

**Bilinen sınırlar:** örneklemden kurulan baz tabloda olay oranı örneklemin oranıdır (hedef dengesi nedeniyle tablonun
oranı değildir); `AMP_ORNEK_AGIRLIK` baz tabloya kendiliğinden TAŞINMAZ. Aynı tarif tablonun tamamında koşulmak
istenirse çalışma verisi «Tablonun tamamı» yapılıp baz tablo yeniden oluşturulur (aynı veri setinin üzerine yazar).

**D · Örneklemin Özeti (10 Örneklemin Kolon Özeti):** örneklem veri seti oluşunca görünür. Örneklemin GİZLİ KAYDI
(`_ornek_kaydi_ac`: `veri["tablo"][<X_ORNEK>]`, `ornek_kaynak` alanıyla) açılır; `veri["tablolar"]` listesine girmez
(sekmesi olmaz, baz tablo adımlarında görünmez). Kolon özeti bu kayıt üzerinden, ana tablonunkiyle AYNI kodla
hesaplanır ve AYNI çizimle gösterilir (`ozetCiz`; değer listeleri, takvim, adımlar dahil). Kendiliğinden
hesaplanmaz: «Özeti Hesapla» ile istenir. Örneklem yeniden oluşturulunca kayıt sıfırlanır (eski özet geçersizdir).
Ana tablo sayfadan çıkarılınca gizli kayıt da silinir.

## Kaynak tablo sekmesi: üç renkli blok (Genel Bakış, Tanımlar, Örneklem); Genel Bakış'ta «örneklem» sözü yok

Önceki düzen (A / B / C / D harfli grup başlıkları ve «Kapsam: ...» çipleri) KALDIRILDI: başlıklar düz bir kutuydu,
adlar yapaydı. Şimdi sekme yukarıdan aşağı üç BLOKtur (`blokYap`); her blok kendi renginde bir çerçevedir, bölüm
kartları bloğun İÇİNDEDİR ve bölüm numaraları bloğun rengini taşır:

| Blok | Renk | Bölümler |
|---|---|---|
| 1 · Genel Bakış | gri mavi | 01 İlk Satırlar, 02 Kolon Özeti, dil modelinin yorumu |
| 2 · Tanımlar | mor | 03 Tablo Açıklaması, 04 Kolon Açıklamaları, 05 Tekil Kimlik / Hedef / Dönem / Segment, 06 Çalışılacak Kolonlar |
| 3 · Örneklem | yeşil mavi | 07 Ön Filtre, 08 Strateji, 09 Veri Seti, 10 Örneklemin Kolon Özeti (örneklem oluşunca) |

- Blok başlığı bloğun renginde dolu bir şerittir: sıra numarası, ad, tek satır açıklama. Blok renkleri durum
  renklerinden (kırmızı / sarı / mavi / yeşil çipler) ayrı seçildi; durum bildirmez. Koyu görünümde açık tonları
  kullanılır (`#kabuk.koyu`).
- Başlık kartında «1 Genel Bakış · 2 Tanımlar · 3 Örneklem» geçiş düğmeleri: tıklanınca o bloğa kaydırır.
- Örneklem bloğunda satır başlıkları aynı genişliktedir (çipler ve kutular alt alta aynı hizadan başlar); satır adları
  kısaldı: «Yöntem», «Büyüklük», «Hedef dengesi», «Karşı taraf», «Veri seti».
- Sunucu tablosunda Örneklem bloğu ve geçiş düğmesi görünmez.

**Sözler:** «örneklem» ekranda YALNIZ 3. bloktaki örneklem veri seti için kullanılır. Kolon özetinin çok büyük tabloda
tablonun bir bölümünü okuması artık «hızlı tarama», oradan gelen ölçü «Yaklaşık» diye yazar (eskiden ikisi de
«örneklem»di ve Genel Bakış'ta «Örneklem işaretli N kolon ...» gibi alakasız görünen cümleler çıkıyordu):
- kolon işareti «Yaklaşık» / «Yüzdelikler yaklaşık»;
- başlık: «Tablo N satır. «Yaklaşık» işaretli K kolonun ortalama, sapma, yüzdelik ve farklı değer sayısı hızlı taramadan
  (tablonun M satırı, %Y). Diğer ölçüler tablonun tamamından. Hepsi kesin olsun isterseniz «Tamamını Tara».»;
- hesap adımları «Hızlı taramanın hazırlanması», «Hızlı tarama: ...»; dağılım tablosu «Hızlı Taramanın Dağılımı»
  (Tablodaki Satır / Taranan Satır / Taranan Oran).
Kod içindeki adlar (`ornek`, `ornekten`, `ORNEK_ADIMLAR`) ve dil modeline giden metinler değişmedi.

## Dosya uyumu: sekmelerden biri eski kalırsa sayfa KIRMIZI uyarı verir (`araclar/surum_yaz.py`)

**Sorun (canlıda yaşandı):** webapp dört dosyadır ve Dataiku'da ayrı sekmelere elle yapıştırılır. JS sekmesi
güncellenip CSS sekmesi eski kalınca sayfa sessizce bozuk göründü: yeni blokların biçimi hiç yüklenmedi (blok başlığı
düz yazı, geçiş düğmeleri çıplak kutu, bölüm açıklaması başlığın sağına kaymış). Yerelde yeni `app.js` + eski
`style.css` ile aynı görüntü üretilerek doğrulandı.

**Çözüm:** `style.css` ve `index.html` SONLARINDA içeriklerinin özetini (SHA-1'in ilk 10 hanesi) taşır; `app.js`
beklediği özetleri bilir (`AMP_DOSYA_SURUM`). Sayfa açılınca `ampDosyaUyumuDenetle` ikisini okur; uymuyorsa sayfanın
üstünde kırmızı uyarı çıkar: hangi sekmenin eski (ya da yarım yapıştırılmış) olduğunu ve ne yapılacağını söyler. Uyarı
biçimini kendi taşır (eski olan CSS olabilir). Damga dosyanın sonunda olduğu için yarım yapıştırma da yakalanır.

**Kural:** `style.css`, `index.html` ya da `app.js` değişince depo kökünden `python3 araclar/surum_yaz.py` çalıştırılır
(damgaları yeniden yazar); `--denetle` yalnız denetler. Arayüz testi (`uyum_ui.js`) damgaların güncel olduğunu ayrıca
denetler: unutulursa test kırılır. Canlıya alırken ÜÇ dosya (HTML, CSS, JS sekmeleri) birlikte güncellenir.

**Kapsam dışı:** Python sekmesi (`backend.py`) ve `fe_agent/` kitaplığının eski kalması bu uyarıyla yakalanmaz.

## Süre: salise kaldırıldı; yeniden bağlanmada «iş başlatma» süresi şişmiyor

- **Salise yok.** Süreler gün, saat, dakika, saniye ile yazılır; saniyenin altı en yakın saniyeye yuvarlanır (yarım
  saniyenin altı «1 sn'den az»). Önceki «21 sn 30 salise» biçimi kaldırıldı (`sureYaz`). Sıfır birim yine yazılmaz.
- **Hata (canlıda görüldü):** arka uç yeniden başlayıp süren özet işine yeniden bağlanınca adım tablosundaki
  «Dataiku'nun işi başlatması» süresi ve başlıktaki «biten adımlar ... sürdü» toplamı saatlerce şişiyordu. Neden:
  başlatma süresi «şimdi − işin o ana kadar geçen süresi» diye, okunan SON adım kaydından hesaplanıyordu; yeniden
  bağlanmada o kayıt eskidir (son adım başlarken yazılmıştır), aradaki süre de başlatmaya ekleniyordu.
- **Düzeltme (`tam_ozet.spark_ozet`):** başlatma süresi yalnız işin İLK kaydında ölçülür ve koşu kaydına yazılır
  (`t["ozet_kosu"]["baslama"]`); yeniden bağlanmada o değer kullanılır. Kayıtta yoksa (eski koddan kalan iş) süre
  UYDURULMAZ: «Dataiku'nun işi başlatması» satırı gösterilmez. «Biten adımlar» toplamı yalnız gerçekten biten
  adımların süresidir.

## Dataiku iş günlüğündeki «Python UDFs may fail» uyarısı

Spark işi Kubernetes'te çalışırken yürütücülerin imajı sürücünün kod ortamıyla kurulmadıysa Dataiku bu uyarıyı yazar:
yürütücülerde Python kodu (Python UDF) çalıştıran işler paket bulamayıp düşebilir. Platformun Spark işleri (kolon
özeti, örneklem, baz tablo tarifi, iskelet sorgusu) Python UDF KULLANMAZ: hesapların tamamı Spark'ın kendi SQL
işlevleriyle yürütücülerin JVM'inde yapılır; Python yalnız sürücüde çalışır. Bu işlerde uyarı zararsızdır. İleride
Python UDF eklenirse kod ortamının o Spark ayarı için imaj kuracak biçimde ayarlanması gerekir (Dataiku yöneticisi).

## Kolon özeti: çok büyük tabloda varsayılan TAM TARAMA

Önceki varsayılan hızlı taramadan sonra durmaktı (ortalama, sapma, yüzdelik ve farklı değer sayısı tablonun küçük bir
bölümünden kalıyordu). Dil modeline giden özetin bütün veriye dayanması istendiği için varsayılan tam tarama oldu
(`kaynak_sayfa.OZET_TAM_TARAMA_VARSAYILAN = True`; `tam_ozet.hesapla` / `spark_ozet` / `spark_surec_ozet` varsayılanları
da `tam_tarama=True`). «Özeti Hesapla» ve «Yeniden Hesapla»: önce hızlı taramanın sonuçları gelir («Yaklaşık»
işaretli), sonra tablonun tamamı taranır ve ölçüler kesinleşir. Saatler sürebilir; «Durdur» tam taramayı bırakır,
özet o haliyle kalır ve sonradan «Tamamını Tara» ile tamamlanır. Hafızadaki eski (hızlı taramayla kalmış) özet
kendiliğinden yeniden hesaplanmaz. Spark'ta medyan, yüzdelik ve kategorik olmayan kolonların farklı değer sayısı tam
taramada da yaklaşık algoritmayla, ama bütün veri üzerinden hesaplanır.


## Sade tablo: büyük kaynak tablo önce düzenlenir, sonraki adımlar `<TABLO>_SADE` ile yürür

Amaç: çok büyük ham tabloya BİR KEZ bakılır (ilk satırlar, kolon özeti), karar verilir, tablo küçültülüp düzenlenir ve ham
tablo kenara alınır. Birleştirme, baz tablo ve örneklem bundan sonra sade tabloyla çalışır.

**Ekran (kaynak tablonun sekmesi): dört renkli blok.** 1 Genel Bakış, 2 Tanımlar, **3 Düzenleme**, 4 Örneklem.

| Bölüm | Ne yapar |
| --- | --- |
| 07 Ön Filtre | Hangi satırlar kalacak (koşulların hepsi sağlanmalı). Sade tabloya da örnekleme de uygulanır. |
| 08 Türetilen Kolonlar | Başka kolonların değerlerinden KURALLA yeni bir etiket kolonu (ör. işlem türü). Kurallar sırayla denenir; ilk sağlananın etiketi yazılır, hiçbiri sağlanmazsa «hiçbiri değilse» etiketi (varsayılan `DIGER`). |
| 09 Sade Veri Seti | «Sade Tabloyu Oluştur»: ön filtre + türetilen kolonlar + kolon seçimi (06) uygulanır, sonuç `<TABLO>_SADE` adıyla yazılır. ÖRNEKLEME YOK: bütün satırlar. |
| 10 Strateji, 11 Veri Seti, 12 Örneklemin Kolon Özeti | Örneklem (eski 08–10). |

- **Türetilen kolon tanımı** (`fe_agent/duzenleme.py`): `{"ad", "kurallar": [{"etiket", "kosullar": [...]}], "diger"}`. Koşullar ön
  filtreyle AYNI biçimdedir (`fe_agent/on_filtre.py`) ve ekranda aynı koşul satırıyla yazılır. Ad: harfle başlar, harf / rakam /
  alt çizgi, en çok 30 karakter (Oracle'da oluşturulabilir), tablodaki bir kolonun adı olamaz. En çok 10 kolon, kolon başına 30 kural.
  Dil modeli hesaplamaz: etiket Spark'ta `CASE WHEN` ile yazılır; aynı tanımın SQL'i `duzenleme.sql` ile üretilir.
- **Tanım tamamlanınca hemen kaydedilir** (`sade_turet_kaydet`); eksik tanım «Eksik» işaretiyle ekranda durur, sunucuya yazılmaz.
- **Hiçbir tanım yokken** (filtre yok, türetme yok, kolon seçimi yok) düğme kapalıdır: sade tablo ham tablonun kopyası olurdu.
- **İş bitince** (`kaynak_sayfa._sade_tabloyu_ekle`): `<TABLO>_SADE` sayfaya AYRI TABLO olarak eklenir (kendi sekmesi). Ortak
  kolonların açıklamaları, sözlük metinleri ve rolleri (kimlik, hedef, dönem, segment) kaynak tablodan kopyalanır; türetilen
  kolonun açıklaması kuraldan kodla yazılır (kaynağı «Kural»). Kaynak tablo **kenara** alınır.
- **Kenara alma**: kaynak tablonun sekmesi ve tanımları durur; birleştirme, baz tablo önerisi ve iskelet adımları onu ÖNERMEZ
  (`kaynak_sayfa.calisilan_tablolar`). Başlık kartında «Sonraki adımlar: Kenarda: yerine … kullanılıyor» ve «Geri Getir» / «Kenara Al».
- **«Ayarlar değişti: yeniden oluşturun»**: sade tablo oluştuktan sonra filtre, türetme ya da kolon seçimi değişirse (sarı).
- **«Türetilen Kolonların Değerleri»** tablosu: yazılan veri setinde her etiketin satır sayısı ve payı (sayılar işten gelir).
- **Sade tablonun kendi sekmesi**: düzenleme bloğu yoktur (sade tablo yeniden sadeleştirilmez; düzenleme kaynağında yapılır).
  Üç blok kalır, ön filtre örneklem bloğunun ilk bölümüdür (07–10). Başlık kartında kaynağı, ön filtresi ve türetilen kolonları yazar.
- **Yazarken**: bir kutuya yazıp doğrudan başka bir kutuya ya da düğmeye tıklanınca çizim tıklama bitene kadar bekler ve odak
  korunur (tıklama boşa gitmez). `ornekCiz` sarmalayıcısı, `sonraCiz`, `kutuBagla`, `data-odak`.

Bilinen sınırlar:
- Kaynak tablonun sekmesindeki örneklem yalnız ön filtreyi uygular, türetilen kolonları İÇERMEZ. Türetilen kolonlu örneklem
  için örneklem sade tablonun sekmesinden alınır.
- «Çalışma verisi: Tablonun tamamı» ham tabloyu filtresiz okur; filtreli tam veri için sade tablo kullanılır.

Testler: `duzenleme_test.py` (5), `on_filtre_test.py` (13), `spark_ornek_test.py` (sade dalı), `kaynak_test.py`, `sade_ui.js` (25),
`rol_ui.js` (53; dört blok), `filtre_ui.js` (17), `calisma_ui.js` (7).

## Kolon özeti: tam tarama ucuzlatıldı; çalışan adımda görev ilerlemesi ve kalan süre

Sorun: 16,7 milyar satırlık tabloda «Temel ölçüler ve farklı değer sayısı» adımı saatlerce sürüyor ve «0 / 19 kolon»
yazıp hiç kıpırdamıyordu (sayaç ancak 8 kolonluk bir grup bitince artar). İş çalışıyor muydu, belli değildi.

**Süre nereye gidiyor (yerel ölçüm; 12 milyon satır, 6 sayı + 3 metin kolonu, uydurma veri):** sayı ölçüleri ucuzdur
(6 kolon 1,2 sn); süreyi metin kolonları (3 kolon 9,3 sn; en ağırı kelime sayısı ifadesi 6,7 sn) ve yaklaşık farklı değer
sayımı (9 kolon 6,5 sn) yer.

**Yapılanlar (`fe_agent/ozet_spark.py`):**
- Kelime sayısı: boşluklar `translate()` yerine SQL `replace()` ile atılır. Sonuç aynı, ifade ~2,5 kat hızlı. Her tabloda geçerli.
- Çok büyük tablonun TAM TARAMASINDA hızlı taramanın bildikleri kullanılır (`gecis(..., bilinen=...)`), SONUÇ DEĞİŞMEZ:
  hızlı taramada tarih olmayan bir değeri görülen metin kolonunda tarih deseni ve en küçük / en büyük metin aranmaz
  (kolon tarih değildir; bir karşı örnek yeter).
- Çok büyük tablonun tam taramasında yaklaşık farklı değer sayısının hata payı %2 yerine %5 (`TEKIL_PAY_TAM`): sayım ~2 kat
  hızlanır. Sayı ekranda zaten «≈» ile yazar; kategorik adayları ayrıca tek tek sayıldığı için onların kesinliği etkilenmez.
  Hızlı taramada ve küçük tabloda hata payı %2 kalır.
- Toplam etki (aynı yerel ölçüm): tam tarama ifadeleri 16,0 sn -> 8,9 sn (1,8 kat). Kümede okuma (S3) süresi ağır basıyorsa
  kazanç daha azdır; kümede ölçülmedi.

**Görev ilerlemesi:** çalışan adımın Spark işleri adıma özel bir iş grubunda çalışır; izleyici iş parçacığı 20 saniyede bir
grubun biten / toplam görev sayısını okur (`gorev_oku`, `gorev_izle`). Ekranda «İlerleme» sütunu: `0 / 19 kolon · görev
3.210 / 15.600`. Bir görev girdinin bir parçasını okur: sayı artıyorsa iş çalışıyordur.

**Kalan süre:** «Süre» sütununda `≈ 4 sa 10 dk kaldı`. Kodla hesaplanır (`tam_ozet._adimlar`): geçen süre × kalan görev /
biten görev. Yalnız adımın bütün işleri başladıysa ve en az 20 görev (ve görevlerin %1'i) bittiyse yazılır; değilse hücre boş.
Tahmindir: görevler eşit büyüklükte varsayılır.

Bölüm bu güncellemeler için yeniden çizilmez (yalnız o adımın hücreleri yazılır): açık listeler ve kaydırma yerinde kalır.

**Değişmeyen:** tam taramanın kendisi hâlâ tablonun tamamını okur; 16 çekirdekle saatler sürer. Tam tarama bittiğinde
kazanılanlar: ortalama, sapma, sıfır / negatif oranı ve farklı değer sayısının tablonun tamamından gelmesi. Satır sayısı, boş
oranı, en küçük / en büyük, kategorik değerler ve tarih takvimi tam taramadan ÖNCE zaten kesindir.

Testler: `spark_ozet_test.py` (41), `surec_test.py` (26), `katman_test.py` (48), `ozet_test.py` (98), `ozet_ui.js` (71).

## Kaynak tablo sekmesi: bölümlerin sırası (her bölüm yalnız üstündekilere dayanır)

Kural: sekme yukarıdan aşağı okunur ve doldurulur; ilk adım en üstte, son adım en altta; bir bölümün ihtiyaç duyduğu her şey
ÜSTÜNDEDİR. Numaralar ekrandaki dikey sırayla artar (`rol_ui.js` bunu bölümlerin ekrandaki konumundan ölçer).

| Blok | Bölüm | Neye dayanır | Neden burada |
| --- | --- | --- | --- |
| 1 Yapılandırma | 01 İlk Satırlar | Hiçbir şeye | Tablo eklenince ilk görülen şey; hesap gerektirmez. |
| | 02 Çalışılacak Kolonlar | 01'e (kolonlar görülür) | Kolon özeti, sade tablo ve örneklem YALNIZ bu kolonları okur; gereksiz kolon baştan çıkar. |
| | 03 Yeni Kolonlar | 01'e | Var olan kolonlardan üretilen yeni kolonlar. Tablonun KOLONU olurlar: ön filtrede, rollerde, kolon özetinde, profilde, örneklemde ve sade tabloda yer alırlar. |
| | 04 Ön Filtre | 01, 03'e | Kolon özeti, profil, sade tablo ve örneklem YALNIZ koşulları sağlayan satırlarla çalışır (ör. son iki yıl). Koşul yeni kolonlara da bakabilir. |
| | 05 Tekil Kimlik, Hedef, Dönem ve Segment | 02, 03'e | Roller çalışılan kolonlardan (yeni kolonlar dahil) seçilir; hızlı tarama dönem ve segmente göre yayılır. |
| 2 Genel Bakış | 06 Kolon Özeti | 02–05'e | Pahalı hesap; onu biçimlendiren her ayar üstünde. |
| | Dil Modelinin Yorumu | 01 ve 06'ya | Yorum ilk satırlara VE kaydedilmiş özete dayanır (`yorum_hazir`). |
| 3 Tanımlar | 07 Tablo Açıklaması | 01, 06, yoruma | Dil modeli yazar; özet ve yorum hazırken daha doğru yazar. |
| | 08 Kolon Açıklamaları | 06, 07'ye | Sözlükten ya da dil modelinden; kolonun özeti görülerek. |
| 4 Düzenleme | 09 Kimlik İçi Profil | 03, 04, 05'e | KOD ölçer: aynı kimlik için hangi kolonlar değişiyor, kimlik başına kaç satır var; her kolon için uygun özetleme ailesi. |
| | 10 Dil Modelinin Düzenleme Önerisi | 06, 07, 08'e | Satır / kolon düzeyindeki öneriler (filtre, kolon çıkarma, yeni kolon); uygulanan öneri 02, 03 ve 04'e yazılır. |
| | 11 Kimlik Başına Özetleme | 05, 06, 09'a | Kod profilden hazır bir aday kurar (dil modeli yok); dil modeli adayı görüp kendi önerisini yazar; kod ikisini de doğrular ve profile göre kapsamını denetler. |
| | 12 Sade Veri Seti | 02, 03, 04, 11'e | Hepsinin sonucu yazılır; özetleme yürürlükteyse her satırı bir kimliktir. |
| 5 Örneklem | 13 Strateji | 05'e (kimlik, hedef) | Nasıl seçilecek. |
| | 14 Veri Seti | 03, 04, 13'e | Örneklem yazılır. |
| | 15 Örneklemin Kolon Özeti | 14'e | Örneklem oluşunca görünür. |

- **Düzenleme bloğu olmayan sekmede** (sade tablonun kendisi) «03 Yeni Kolonlar» ve düzenleme bloğu yoktur: 01, 02, 03 Ön Filtre,
  04 Roller, 05 Kolon Özeti, 06, 07; örneklem bloğu «4» olur: 08 Strateji, 09 Veri Seti, 10 Örneklemin Kolon Özeti. **Ön filtresi
  olmayan sekmede** (sunucu tablosu) ön filtre de çıkmaz, sonraki numaralar bir azalır (`bolumNo`).
- **İşlerin sırası (her yerde aynı: kolon özeti, profil, sade tablo, örneklem):** yeni kolonlar eklenir → ön filtre uygulanır →
  (sade tabloda) tekrar eden satırlar atılır → kolonlar seçilir → (sade tabloda) özetleme çalışır.
- **Önceki denemeler.** Çalışılacak kolonlar önce «Tanımlar»ın sonundaydı (06), sonra düzenleme bloğuna alındı (08), sonra Genel
  Bakış'ın ikinci bölümü oldu; ön filtre düzenleme bloğundaydı (07). Hepsinin ortak hatası: okunacak veriyi belirleyen ayar
  pahalı hesaptan SONRA ya da onunla aynı blokta duruyordu. Yapılandırma artık ayrı ve İLK bloktur.
- Dil modeline giden istekte tablo açıklamasının bölüm numarası yazmaz (`tablo_yorum`): numara ekran düzenine bağlıydı.
- Bu notun üstündeki bölümlerde geçen eski numaralar o tarihteki sıradır.

## Özet karşılaştırması: ham ↔ sade ↔ örneklem (`fe_agent/ozet_fark.py`)

Soru: türetilen veri seti kaynağını ne kadar temsil ediyor; fark hangi kolonda, ne kadar? Aynı kolonların iki veri setindeki
kolon özeti yan yana konur ve fark KODLA ölçülür. Veri okunmaz: girdi hesaplanmış özetlerdir (ve kategorik kolonların değer
sayımları). Dil modeli hesaplamaz.

| Nerede | Neyle neyi | Ne söyler |
| --- | --- | --- |
| Sade tablonun sekmesi, 03 Kolon Özeti kartının sonu: «Kaynak Tabloyla Karşılaştırma» | kaynak tablo ↔ sade tablo | Düzenleme (filtre, kolon seçimi) dağılımları nasıl değiştirdi. |
| Örneklemin Kolon Özeti kartının sonu: «Tabloyla Karşılaştırma» | tablo ↔ örneklemi | Örneklem tabloyu temsil ediyor mu. Sade tablonun sekmesinde bu, sade ↔ sadenin örneklemidir. |

**Ölçüler ve «belirgin fark» eşikleri** (sabitler modülün başında; ekranda başlık cümlesinin ipucunda yazar):
- Hepsi: boş oranı (fark 2 puan ve üstü), farklı değer sayısı (bilgi; işaretlenmez).
- Sayı kolonu: ortalama ve medyan (fark, kaynağın standart sapmasının 0,10 katı ve üstü), standart sapma (1,25 kat ve üstü),
  sıfır ve negatif oranı (2 puan), en küçük / en büyük (bilgi). Kayma ölçüsü: ortalama farkı / kaynağın sapması.
- Kategorik kolon: değer başına pay (2 puan). Kayma ölçüsü: PSI = toplam (pay_B − pay_A) × ln(pay_B / pay_A); boş satırlar ayrı
  bir değer sayılır; 0,10 ve üstü kayma, 0,25 ve üstü büyük kayma.
- Tarih: en eski, en yeni (bilgi), kapsanan gün (bağıl fark yüzde 10). Metin: ortalama uzunluk ve kelime (yüzde 10).
- Kimlik benzeri sayı kolonunda dağılım ölçüsü yoktur; tür iki tarafta farklıysa yalnız ortak ölçüler karşılaştırılır.

**İşaret «yanlış» demek değildir, «burada fark var» demektir.** Filtre uygulanmış sade tabloda ve hedefi bilerek dengelenmiş
örneklemde (hedef ve onunla ilişkili kolonlar) fark BEKLENEN sonuçtur.

**Ekran:** başlıkta kaç ortak kolonun kaçında belirgin fark olduğu; satır sayıları ve oranı; yalnız bir tarafta olan kolonlar;
tablo (kolon, tür, boş oranı ve farklı değer iki veri setinde, kayma ölçüsü, durum). Varsayılan «Yalnız Fark Olanlar»;
«Bütün Kolonlar» ile hepsi. Satırdaki «Ölçüler» kolonun bütün ölçülerini (kategorikse değer paylarını: farkı en büyük 12 değer)
açar. Özeti kısmen hızlı taramadan gelen veri seti mavi «bazı ölçüler yaklaşık» çipiyle belirtilir.

**Akış:** iki özet de hazır olunca karşılaştırma bir kez istenir (`ozet_karsilastir` işlemi; `kaynak_sayfa.ozet_karsilastir`);
özetlerden biri yeniden hesaplanınca (sayfa alanındaki `karsilastirma.imza` değişir) yeniden istenir. Özetlerden biri yoksa
hangisinin eksik olduğu yazar.

Testler: `ozet_fark_test.py` (18), `karsi_ui.js` (14).

## Kolon özeti: çok büyük tabloda varsayılan yeniden HIZLI TARAMA + KESİN ADIMLAR

`kaynak_sayfa.OZET_TAM_TARAMA_VARSAYILAN = False`. «Özeti Hesapla» / «Yeniden Hesapla» çok büyük tabloda şunları tablonun
TAMAMINDAN, kesin verir: satır sayısı, boş oranı, en küçük / en büyük (dosya bilgilerinden), kategorik kolonların bütün
değerleri, tarih kolonlarının takvimi. Ortalama, sapma, yüzdelik ve farklı değer sayısı hızlı taramadan gelir («Yaklaşık»).
Onların da tablonun tamamından hesaplanması isteğe bağlıdır: hesap bitince «Tamamını Tara».

Neden: ham tabloya bir kez bakılıp düzenlenir (ön filtre, türetme, kolon seçimi → sade tablo); o kararlar için gerekenler
kesin adımlarda vardır. Kalan ölçülerin tam taraması 16,7 milyar satırda tahminen ~11 saat sürer (2 yürütücü × 8 çekirdek;
hızlı taramanın süresinden doğrusal hesap) ve karara bir şey katmaz. Kesin ölçüler sade tabloda hesaplanır; sade tablo da
çok büyükse aynı kural ona da uygulanır. (Bu, «varsayılan TAM TARAMA» başlıklı önceki notu geçersiz kılar.)

Bilinen sınır: «Tamamını Tara» hesabı baştan başlatır (hızlı tarama ve kesin adımlar yeniden çalışır).

## Uzun süren Dataiku işi artık bırakılmıyor; sahipsiz işe bağlanma; «işten haber gelmiyor» uyarısı

**Sorun (canlıda yaşandı).** Webapp başlattığı Dataiku işini en çok 3 saat bekliyordu (`spark_is.sure()`, kilidin ömrüyle aynı
sayı). Süre dolunca işi «bitmedi» diye bırakıyor, kaydını siliyordu; iş Dataiku'da sürüyor ama bitince sonucunu okuyan
olmuyordu. Çok büyük tabloda kolon özeti, sade tablo ve örneklem işleri 3 saati aşar: saatlerin hesabı boşa gidiyordu. Üstüne,
«Özeti Hesapla» her zaman baştan başlatıyor ve başlarken aynı çıktıyı kuran süren işi durduruyordu.

**Düzeltmeler:**
- **Bekleme ayrı ve uzun** (`spark_is.bekleme()`, varsayılan 7 gün; proje değişkeni `amp_is_bekleme`). Kilidin ömrü 3 saat
  kalır (`amp_is_sure`) ama iş sürerken kilidin **nabzı** 5 dakikada bir tazelenir (`_kilit_tazele`; kilitte `nabiz` alanı,
  `zaman` işin başladığı an olarak kalır). Nabzı 3 saatten eski kilit sahipsiz sayılır (sahibi olan arka uç durmuştur).
  Bütün işler için geçerlidir (özet, örneklem, sade tablo, gösterge paneli).
- **Sahipsiz işe bağlanma** (`kaynak_sayfa._sahipsiz_kosu`). Sekme açılınca (ya da «Özeti Hesapla» denince), kayıt yoksa:
  son özet isteği bu tablo içinse ve Dataiku'da özet işi hâlâ sürüyorsa işe bağlanılır; iş bitmiş ve sonucu okunmamışsa
  (en çok 3 gün eski, bu çalışmadaki özetten yeni) sonucu alınır. Yeni iş başlatılmaz. Kilit başka bir çalışmada ve tazeyse
  ya da istek başka kolon seçimiyle çalıştıysa dokunulmaz.
- **«Özeti Hesapla» zorlamaz** (özet yokken): önce süren / bitmiş iş aranır, hafızaya bakılır, yoksa hesap başlar.
  «Yeniden Hesapla» (özet varken) baştan hesaplar.
- **«İşten … haber gelmiyor»** (sarı; «Hesap Adımları» başlığında). İş ilerlemesini 20 saniyede bir yazar (nabız:
  `ozet_spark.gorev_izle`, ilerleme kaydında `nabiz_sn`). 3 dakikadır yazmıyorsa (`tam_ozet.HABER_ESIK_SN`) iş durmuş olabilir:
  Dataiku'da iş «çalışıyor» görünse de sürücüsü ölmüş olabilir. Uyarı yalnız nabız yazan (bu sürümle başlamış) işlerde çıkar.
- **Yeniden çizim yok.** Görev ilerlemesi, kalan süre ve haber süresi 20–30 saniyede bir yenilenir; kısmi özetin `zaman`ı
  yalnız içerik değişince ilerler (`_kismi_imza`), yoksa sayfa özet bölümünü her seferinde baştan çizer, açık listeler kapanırdı.

**Bilinen sınır.** Sade tablo ve örneklem işlerinde arka uç iş sürerken yeniden başlarsa (ör. kütüphane dosyası güncellenirse)
webapp işi unutur; iş Dataiku'da biter ama sade tablo sayfaya kendiliğinden eklenmez, düğmeye yeniden basmak işi baştan
başlatır. Bu işler sürerken dosya güncellenmemeli. (Kolon özetinde bu sorun yok: yeniden bağlanılır.)

Testler: `sparkis_test.py` (31), `ozet_test.py` (106), `spark_ozet_test.py` (44), `ozet_ui.js` (73), `calisma_ui.js` (7).

## Kaynak Tablolar: sade üst alan, «Toplam Değer» sütunu, çalışma verisi seçimi kaldırıldı

- **«Tablo Ekle» kartı.** Arama kutusu, «Tabloyu Ekle» (asıl eylem; etkinken kurumun kırmızısı) ve yardımcı düğmeler («Sunucuda
  Ara», «Listeyi Yenile», «Kayıtlı Tariften Kur») tek satırda, aynı yükseklikte. Kutunun üstündeki ayrı etiket satırı kalktı.
- **Sekmeler kutu biçiminde.** Seçili sekme beyaz zeminli, üstü kırmızı çizgili ve içerikle birleşik; öbürleri soluk.
- **Başlık kartından kaldırılanlar:** «Çalışma verisi» satırı, bloklara geçiş düğmeleri (Genel Bakış / Tanımlar / Düzenleme /
  Örneklem) ve «Sözlük seçilmedi» çipi. Sözlük isteğe bağlıdır; seçildiyse «Sözlük: …» çipi çıkar, seçimi 06 Kolon
  Açıklamaları'ndadır.
- **Çalışma verisi her zaman tablonun tamamı** (`kaynak_sayfa.calisma_verisi` hep `"tam"` döner). Eskiden örneklem ilk kez
  oluşunca sonraki adımlar kendiliğinden örneklemi okuyordu; artık okumaz. Büyük tabloyu küçültmenin yolu sade tablodur;
  örneklem veri seti ayrı bir veri seti olarak kalır (özeti ve tabloyla karşılaştırması görülür). `baz_tarif.calisma_eslemesi`
  ve çekirdek kısıtı kodu duruyor ama bu yoldan çağrılmıyor.
- **«Toplam Değer» sütunu** (kolon özetinin bütün tablolarında, «Tekil Değer» / «Farklı Değer»in solunda): farklı değerlerin
  içinden sayıldığı boş olmayan değer sayısı (`kayit_kur`, `dolu`). «Yaklaşık» kolonda hızlı taramada bakılan değerlerdir:
  «≈ 815.781 tekil» ancak kaç değerin içinden olduğu yazınca anlamlıdır. Bu sürümden önce hesaplanmış özette sayı saklı değildir:
  hücre bakılan satır × (1 − boş oranı) ile «≈» işaretli yazar, satır sayısı da bilinmiyorsa «…»; «Yeniden Hesapla» ile kesin gelir.
- **Sözlük nerede oluşur.** Her kaynak tablonun kolon açıklamaları o tablonun sekmesinde, tablo başına ayrı tutulur
  (06 Kolon Açıklamaları). Baz tablo oluşturulunca baz tablo için TEK sözlük veri seti yazılır (`<çalışma eki>_BAZ_SOZLUK`;
  `baz_tarif.sozluk`): her değişkenin açıklaması, dayandığı kaynak kolonlar ve hesabı (SQL). Kaynak tablo başına ayrı bir sözlük
  veri seti yazılmaz.

## Kolon özeti ön filtreyi ve kolon seçimini uygular; türetilen kolon düzenleyicisinin dili

- **Neden.** Yüz yıllık tablodan iki yıl gerekiyorsa özet de yalnız o iki yılı anlatmalıdır; kullanılmayacak kolonun ve satırın
  özetini hesaplayıp sonra elemek boşa iştir.
- **Nasıl.** `kaynak_sayfa._ozet_calistir` tablonun ön filtresini (`ornek_filtresi`) ve çalışılacak kolonlarını hesaba geçirir.
  Spark işi (`ozet_spark._spark_ozet`, `filtre=`, `kolonlar=`) satırları `on_filtre.spark_kosul` ile süzer, sonra kolonları
  seçer; filtre, çalışılacak kolonların dışındaki bir kolona da bakabilir. Tabloyu belleğe okuyan yol `on_filtre.pandas_maske`
  kullanır.
- **Ekranda.** Kolon özeti kartında «Ön filtre» satırı özetin hangi koşulla hesaplandığını yazar. Filtre özetten SONRA
  değiştiyse sarı «Ön filtre değişti: yeniden hesaplayın» çipi çıkar; özet kendiliğinden yeniden hesaplanmaz (pahalı iş
  kullanıcının düğmesiyle başlar). Hafızadaki özet, filtresi farklıysa kullanılmaz (`_ozet_hafiza_oku`).
- **Sınırlar.** (1) Ön filtre HESABI azaltır; OKUMAYI ancak dosyalar o kolona göre bölünmüşse azaltır. Parquet'te kolon seçimi
  okumayı her zaman azaltır (yalnız seçilen kolonlar okunur); satır filtresinde satır gruplarının en küçük / en büyük
  değerlerine bakılıp atlanabilenler atlanır, gerisi okunup elenir. (2) «Dosya bilgileri» adımı ön filtre varken atlanır:
  dosyanın altbilgisi bütün satırları anlatır. (3) Özeti veritabanında SQL ile hesaplanan tabloda filtre özete uygulanmaz;
  kartta gri «Bu tabloda özete uygulanamadı» çipi bunu söyler (`filtre_uygulanmadi`).
- **Türetilen Kolonlar (08) düzenleyicisi.** Eski ilk satır («Kolon adı … hiçbiri değilse DIGER») iki ayrı soruyu tek satıra
  sıkıştırıyordu ve adın YENİ bir kolona ait olduğu anlaşılmıyordu. Şimdi her tanım yukarıdan aşağı üç soru: «Yeni kolonun
  adı»; «1. değer», «2. değer» … (her biri: yazılacak değer + «aşağıdaki koşulların hepsini sağlayan satırlara yazılır» +
  koşulları); «Kalan satırlar» (hiçbir değerin koşulunu sağlamayan satırlara yazılacak değer). Düğmeler: «Yeni Kolon Ekle»,
  «Değer Ekle», «Değeri Sil», «Koşul Ekle», «Kolonu Sil». Kayıt biçimi değişmedi (`ad`, `kurallar[].etiket`, `diger`).

## Sade tablo ve örneklem işleri: arka uç yeniden başlarsa süren işe yeniden bağlanılır

- **Sorun.** Sade tablo ya da örneklem işi Dataiku'da sürerken sayfanın arka ucu yeniden başlarsa (HTML / kod kaydedilince olur)
  bellekteki iş durumu silinir: ekran «Henüz oluşturulmadı» yazar, Dataiku'daki iş sahipsiz sürer; kullanıcı «Oluştur» derse
  yeni iş süren işi DURDURUR (aynı çıktıyı kuran iki iş olamaz). Kolon özetinde bu çözülmüştü; bu iki işte çözülmemişti.
- **Kayıt.** İş başlamadan ÖNCE tablonun taslak kaydına `sade_kosu` / `ornek_kosu` yazılır (`kaynak_sayfa._veri_isi_kos`):
  koşu kimliği (işe giden kimlikle aynı), başlangıç anı, veri setinin adı ve işin o andaki ayarları (`arg`). İş bitince (her
  sonuçta) silinir.
- **Yeniden bağlanma** (`veri_isi_devam_dene`; sayfa verisi kurulurken her tablo için): kayıt var ama bu süreç işi tanımıyorsa iş
  «çalışıyor» görünür (süre KAYITTAKİ başlangıçtan sayılır, sıfırdan başlamaz) ve arka planda `spark_is.devam_bekle`
  (`istek_denetle=False`) ile o ÇIKTIYI kuran süren iş beklenir. Yeni iş başlatılmaz. İş bitince, ya da arka uç kapalıyken
  bitmişse, tabloya özel sonuç dosyasındaki koşu kimliği kayıttakiyle aynıysa sonuç alınır ve kayıttaki ayarlarla yazılır.
  İş sürmüyor ve sonucu da yoksa (durdurulmuş / başarısız) nedeni kırmızı yazar; önceki veri seti kaydı durur.
- **Neden istek değişkenine bakılmıyor.** Örneklem işinin istek değişkeni bütün tabloların ortak değişkenidir; çıktı ve sonuç
  klasörü ise tabloya özeldir. Bu yüzden «bu iş bu koşuya mı ait» sorusu sonuç dosyasındaki koşu kimliğinden yanıtlanır.
- **Kaydı olmayan iş** (`_sahipsiz_veri_isi`; yalnız kullanıcı «Oluştur» deyince sorulur): son yazılan istek bu veri seti için
  ve BUGÜNKÜ AYARLARLA aynıysa: iş hâlâ sürüyorsa ona bağlanılır; bitmiş ve sonucu eldeki veri setinden yeniyse (en çok
  3 gün) sonuç alınır. Ayarlar değiştiyse ya da kilit başka bir çalışmadaysa yeni iş başlar. Bu sürümden ÖNCE başlatılmış
  süren iş de böyle kurtarılır (kaydı yoktur).
- **Sınırlar.** Kayıt 7 günden (bekleme sınırı) eskiyse silinir. Sahipsiz işin başlangıcı iş kilidinden okunur; kilit yoksa
  süre bağlanılan andan sayılır.

## Kolon özeti: «Atlandı» yazan adımın nedeni ekranda

- **Sorun.** Çok büyük tabloda varsayılan hızlı tarama + kesin adımlardır; tablonun tamamını okuyan son üç adım («Temel ölçüler
  ve farklı değer sayısı», «Kategorik kolonların değerleri: kalan kolonlar», «Yüzdelikler») bilerek yapılmaz. Ekranda yalnız
  «Atlandı» yazıyordu; iş yarıda kalmış gibi okunuyordu. İş başarıyla bitmiştir; atlama hata değildir.
- **Şimdi.** Bilerek atlanan adımın «İlerleme» hücresinde kısa nedeni yazar («tam tarama istenmedi», «ön filtre var»),
  açıklaması hücrenin ipucundadır (`ozet_spark.TAM_TARAMA_ATLAMA`, `FILTRE_ATLAMA`; adım kaydında `not`, `ipucu`, `bilerek`).
  HATAYLA atlanan adımda eskisi gibi adımın altında «Neden: … Hesap kalan adımlarla sürer.» yazar (`bilerek` yok).
- **Eski özet.** Bu sürümden önce hesaplanmış özetin kaydında neden yoktur; sayfaya giderken eklenir
  (`kaynak_sayfa._adim_nedenleri`), yeniden hesaplamak gerekmez.
- **«Kapsam» sütunu ve adım adları.** Hızlı tarama yapılan özette adım tablosuna «Kapsam» sütunu gelir: «Hazırlık», «Hızlı
  tarama», «Tablonun tamamı» (ön filtreli özette «Süzülen satırların tamamı»). Aynı ölçünün iki adımı vardır: hızlı taramadaki
  (biter) ve tablonun tamamındaki (tam tarama istenmediyse atlanır); adları eskiden neredeyse aynıydı ve «Kategorik kolonların
  bütün değerleri (tablonun tamamı)» bitmişken «Kategorik kolonların değerleri: kalan kolonlar»ın atlanması çelişki gibi
  okunuyordu. Tablonun tamamını okuyan son üç adımın adı artık bunu söyler (`ozet_spark.TAM_ADIM_ADLARI`; «kalan kolonlar» =
  hızlı taramada kategorik görünmeyen kolonlar). Kapsam ve adlar sayfaya giderken kurulur (`_adim_nedenleri`,
  `ozet_spark.ADIM_KAPSAM`): eski özet yeniden hesaplanmadan doğru görünür.

## Dil modelinin düzenleme önerisi: düzenleme elle kurulmak zorunda değil (`fe_agent/duzen_oneri.py`)

- **Amaç.** Kullanıcı «tablo bu, özeti ve açıklaması bu; ne yapılsın, ne yapılmasın» sorusunu dil modeline sorar. Dil modeli
  yalnız SEÇER ve gerekçesini yazar; hesaplamaz, veri görmez, kod çalıştırmaz. Her öneri kodla doğrulanır, kullanıcı onaylar,
  sade tablo işi kodla uygular (insan onaylı, adım adım akış).
- **İşlem kataloğu** (`duzen_oneri.KATALOG`): dil modelinin seçebildiği hazır, denenmiş işlemler. Bugün: «Satır filtresi»
  (`on_filtre`), «Kolon çıkarma» (`kolon_secim`), «Yeni kolon» (kuralla etiket; `duzenleme`). Ayrıca iki bilgi türü: «Yapılmasın»
  (bilerek yapılmaması önerilen şey) ve «Katalog dışı fikir» (hazır işlemlerle yapılamayan ama yararlı görülen düzenleme;
  uygulanamaz). Yeni bir işlem: Spark + pandas + SQL karşılığı ve testi yazılır, `KATALOG`'a ve `llm.SISTEM_DUZEN_ONERI`'ye
  eklenir. «Katalog dışı fikir» listesi hangi işlemin ekleneceğini gösterir.
- **İki aşama** (istemde): dil modeli ÖNCE yalnız hazır işlemlerden seçer; SONRA bunların dışında neler yapılabileceğini fikir
  olarak ayrıca yazar.
- **Doğrulama** (`isle`): kolon tabloda mı; koşul o kolonda kullanılabilir mi; yazılan DEĞER tabloda görülen değerlerden ya da
  kullanıcının yazdıklarından mı (kimlik benzeri / kişisel veri kolonunun değerleri dil modeline gitmez: orada yalnız
  kullanıcının yazdığı değer kabul edilir); rol kolonu (tekil kimlik, hedef, dönem, segment) çıkarılamaz; yeni kolonun adı
  tabloda olamaz; dil modeline verilmeyen bir sayı içeren cümle atılır. Geçmeyen öneri «Alınamaz» görünür, nedeni yazar.
- **Uygulama** (`uygula`): filtre koşulu ön filtreye EKLENİR (03), kolonlar çalışılacak kolonlardan çıkar (02), yeni kolon
  türetilen kolonlara eklenir (09). «Uygulandı» durumu saklanmaz: tablonun ŞİMDİKİ ayarlarından okunur; kullanıcı ayarı
  bölümünde elle kaldırırsa öneri yeniden «Uygula» gösterir. Öneriyi silmek uygulanmış ayarları silmez.
- **Yeniden yazdırma.** Kullanıcının yazdıkları birikir (en çok 12 not); her yazdırmada bütün notlar, önceki öneri (alınamayanlar
  nedeniyle) ve tablonun şimdiki ayarları dil modeline gider. Kolon özeti yoksa öneri istenemez.
- **Kayıt:** taslakta tablonun `duzen_oneri` alanı. İstekler: `duzen_oneri_yaz`, `duzen_oneri_uygula` (`no` yoksa hepsi),
  `duzen_oneri_sil`, `duzen_oneri_not_sil`. Sayfa alanı: `duzen_oneri` (`alan`).
- **Sınırlar.** Katalog bugün üç işlemdir; tabloyu kimlik başına özetleyip başka bir tabloya dönüştüren öneri (özetleme,
  değişken üretimi) hâlâ Birleştirme sekmesindeki baz tablo önerisindedir (`baz_oneri`). Dil modelinin gerçek cevabıyla canlı
  ortamda denenmedi; testlerde dil modeli taklit edilir.

## Düzenleme kataloğu genişledi: yeni türetme türleri ve tekrar eden satırları atma (`fe_agent/duzenleme.py`)

- **Türetme türleri** (kayıtta `tur`; alan yoksa «kural»: eski kayıtlar değişmedi). Hepsi YENİ kolon yazar, kaynak kolon
  değişmez; her birinin Spark, pandas ve SQL (Oracle) karşılığı ve okunur tanımı (`aciklama`) vardır:
  `tarih_parca` (yıl-ay, yıl, ay, haftanın günü 1 Pazartesi - 7 Pazar, hafta sonu, saat), `gun_farki` (iki tarih arası gün),
  `aralik` (sayı kolonu sınırlarla bölünür; alt uç dahil, üst uç hariç; etiketler `100_ALTI`, `100_1000`, `1000_USTU`),
  `seyrek` (seçilen değerler kalır, ötekiler tek değerde toplanır), `ozel_bos` (ör. -999 boş sayılır). Boş değer her türde boş
  kalır. Spark ve pandas birbirine karşı sınanır (`turet_tur_test.py`).
- **Tekrar eden satırlar** (`sade_tekrar`; 10 Sade Veri Seti'nde «Kalsın / Atılsın»): bütün kolonları aynı olan satırların teki
  kalır (`dropDuplicates`; filtreden sonra, türetmeden önce). Çok büyük tabloda pahalıdır; varsayılan kapalı. Kapalıyken ayar
  imzaya ve iş isteğine hiç yazılmaz (`sade_ek_ayarlar`): önceden kurulmuş sade tablolar «Ayarlar değişti» göstermez.
- **Dil modelinin önerisi** bu türleri de seçebilir (`turet` önerisinde `turetme` alanı; `tekrar_at`). Sayıyı dil modeli
  üretmez: aralık sınırı ona verilen yüzdeliklerden ya da kullanıcının yazdıklarından değilse öneri alınmaz; özel değer yalnız
  kodun tanıdığı (-999 gibi; `tablo_yorum.OZEL_DEGERLER`) ya da kullanıcının yazdığı değer olabilir. Bunun için dil modeline
  «SAYI KOLONLARI» bloğu gider (`duzen_oneri.sayi_bilgisi`): sayı kolonunun yüzdelikleri; kimlik benzeri kolonda yalnız özel
  değer (kimlik değeri gitmez).
- **Ekranda** (09): kural dışındaki türlerin tanımı sunucudan gelir ve salt okunurdur («Ne yazılır»); adı değişir, kolon silinir.
  Bu türler için elle oluşturma formu yoktur: 08'de dil modeline yazılıp önerilir.

## Yeni kolonlar tablonun kolonudur ve ön filtreden ÖNCE gelir (`fe_agent/duzenleme.py`, `kaynak_sayfa.py`)

İstek: «Ön filtre ile eleme yapabiliyorum ama ondan hemen önce yeni kolon da oluşturabilmeliyim, elimdeki kolonlarla, bütün veri
bazında.» Önceden «Türetilen Kolonlar» düzenleme bloğundaydı ve yalnız sade tabloya eklenirdi: filtrede kullanılamaz, özeti
görülemezdi.

- **Yer.** «03 Yeni Kolonlar» Yapılandırma bloğundadır, ön filtrenin hemen üstünde. Türler aynıdır (kural, tarihten parça, gün
  farkı, aralık, seyrek değer, özel değer); her türün kendi formu vardır.
- **Model.** Yeni kolon veriye YAZILMAZ; tanımı tabloyla saklanır (`sade_turet`) ve tabloyu okuyan her iş onu aynı kodla ekler.
  Taslakta tablonun kolon listesine (`kolonlar`), tipine (`tur`) ve açıklamasına (kaynağı «kural») girer; fiziksel kolonlar
  `tum_kolonlar`da durur. Kolon seçimi (02) yalnız fiziksel kolonlarla yapılır; yeni kolon tanımı silinerek kaldırılır.
- **Nerelerde görünür.** İlk satırlar, ön filtre, roller, kolon özeti (bütün veride hesaplanır), kimlik içi profil, örneklem,
  sade tablo, özetleme. Birleştirme sayfası HAM tabloda yalnız fiziksel kolonları görür (yeni kolonlar sade tablonun kolonudur).
- **Kolon özeti.** Yeni kolon tanımı değişince özet kartında sarı «Yeni kolonlar değişti: yeniden hesaplayın» çıkar; hafızadaki
  özet ancak aynı yeni kolon tanımlarıyla hesaplandıysa kullanılır. Dosya bilgisinden okunan kesin ölçüler (satır, boş, en küçük /
  en büyük) yalnız fiziksel kolonlarda vardır; yeni kolonun ölçüleri taramadan gelir.
- Denetim: `yeni_kolon_test.py`, `turet_tur_test.py` (Spark = pandas = SQL), `katman_test.py`, `spark_ozet_test.py`.

## Kimlik içi profil: tabloyu kimlik başına tek satıra indirmek için ne gerekiyor (`fe_agent/kimlik_profil.py`)

Soru: «Tabloyu tekil kimlik bazında tekilleştirmem gerekiyor ama "en son geleni al" diyemem; tekilliği bozan kolonlar hangileri ve
her biri için ne yapılmalı?» Cevabın ölçüm kısmını dil modeli değil KOD verir.

- **Ölçüm** (`ozet_spark.kimlik_profili`; Spark, tek geçiş): seçilen tekil kimlik (05; BİR ya da BİRDEN ÇOK kolon, hangi kolon
  olduğu fark etmez) için kimlik sayısı, kimlik başına satır (ortalama, medyan, yüzde 95, en çok) ve HER kolon için kaç kimlikte
  birden çok farklı değer aldığı. Yeni kolonlar ve ön filtre uygulanmış veride ölçülür.
- **Sınıf ve özetleme ailesi** (saf kurallar): kolon kimlik içinde sabitse «olduğu gibi taşınır»; değişiyorsa türüne göre aile:
  sayı → adet / toplam / ortalama; az değerli kod → değer başına ayrı adet ve toplam; tarih → pencereler; kimlik benzeri → farklı
  değer sayısı; serbest metin → konular; kişisel veri → değişken olmaz.
- **Kaynak.** Varsayılan TABLONUN TAMAMIDIR («Profili Hesapla»). Tablonun bir bölümü (kimlik bazlı örneklem ya da hızlı taramanın
  dosyaları) yalnız kullanıcı ikinci düğmeyle seçerse okunur; o zaman paylar «en az» değerlerdir ve «sabit» kesin sayılmaz.
- **Güncellik.** Profil başka bir tekil kimlik ya da ön filtreyle hesaplandıysa sarı «Ayarlar değişti» çıkar.
- İş kolon özetiyle aynı Spark tarifini ve sırasını kullanır (özet sürerken başlatılmaz). Denetim: `profil_test.py`.

## Kimlik başına özetleme düzenleme bloğunda: X_SADE her kimlik için tek satır (`fe_agent/sade_ozet.py`)

İstek: «X veri seti girip X_SADE çıktığında X'in bambaşka bir veriye dönüşmüş hali de olabilir.» Sade tablo artık satır düzeyinde
kalmak zorunda değil: kimlik başına özetlenip değişken tablosu olarak yazılabilir. İnsan onaylı, adım adım:

1. **Kod ölçer** (09 Kimlik İçi Profil).
2. **Dil modeli önerir** («Özetleme Önerisi Al»): tablo bilgisi (yeni kolonlar dahil), kimlik içi profil, yürürlükteki özetleme
   ve yazdıklarınız gider. İstek kapsamı sistemce yazılır: yalnız bu tablo, tek bir özetleme adımı. Dil modeli hesap yapmaz.
3. **Kod doğrular.** Adım, Birleştirme sayfasındaki özetleme adımıyla AYNI motorla doğrulanır (`adim_donusum`,
   `degisken_uretim`, `baz_oneri.isle`): kolon var mı, değer tabloda görülüyor mu, pencere seçeneklerde mi; dayanaksız sayı
   içeren cümle atılır. Düzeltme / birleştirme adımı ve başka adımın çıktısından özetleme bu bölüme alınmaz.
4. **Kod kapsamı denetler** («Kod Denetimi» sütunu; profile göre): anahtarda tekil kimlik var mı; kimlik içinde değişen bir
   kolon anahtara yazılmış mı; DEĞİŞEN ama özetlemeye hiç girmeyen kolonlar (dil modelinin unuttuğu şey böyle görünür); sabit
   ama taşınmayan kolonlar. Sarı = karar sizde, mavi = bilgi, yeşil = eksik yok.
5. **Siz uygularsınız** («Uygula»; «Kaldır» ile geri alınır; yazıp yeniden yazdırabilirsiniz).
6. **Kod üretir.** Sade tablo işi sırayla: yeni kolonlar → ön filtre → tekrar eden satırlar → kolon seçimi → özetleme sorgusu
   (Spark SQL; `adim_birlestirme.adim_sql`, girdi görünümü `AMP_SADE_GIRDI`). İş biterken yazılan tabloda anahtarın farklı
   birleşim sayısı sayılır: satır sayısına eşitse yeşil «... başına tek satır», değilse sarı uyarı.
7. **Sözlük.** Üretilen her değişkenin tanımı koddan yazılır ve sade tablonun kolon açıklaması olur (kaynağı «kural»); adlar
   Oracle'da kurulabilir uzunluktadır; her değişkenin SQL ifadesi `sade_ozet.degiskenler` ile alınır.

- Özetleme sade tablonun imzasına girer: uygulanınca ya da kaldırılınca mevcut sade tabloda «Ayarlar değişti» çıkar.
- Sade tablo yeniden oluşturulduğunda artık var olmayan kolonlar rollerden düşer.
- Denetim: `sade_ozet_test.py` (öneri, doğrulama, kapsam denetimi, iş isteği), `sade_ozet_spark_test.py` (gerçek Spark'ta
  işin sırasıyla çalıştırılıp pandas ile ayrı hesaplanan değerlerle karşılaştırma), `rol_ui.js`, `duzen_ui.js`.
- Sınır: dil modelinin önerisi gerçek bir dil modeli cevabıyla bu ortamda denenmedi (testlerde cevap taklit edilir).

## Tablo başlığındaki «Kolon özeti» çipi

Çip «tablonun tamamı» yazarken alttaki adımlarda «hızlı tarama» yazıyordu. Artık hızlı taramayla ölçülen kolon varsa çip bunu
söyler: «Kolon özeti: N satır; K kolonda hızlı tarama».

## Özetlemenin kod adayı: profilden kurallarla kurulan hazır özetleme adımı (`fe_agent/ozet_aday.py`)

Kimlik içi profil (09) hangi kolonun değiştiğini söylüyordu ama özetleme adımını yalnız dil modeli yazıyordu. Artık bölüm 11'in
başında «Kodun Adayı» var: profilin her satırı sabit kurallarla adıma çevrilir, dil modeli KULLANILMAZ.

| Profildeki kolon | Adayda ne olur |
| --- | --- |
| Anahtar (tekil kimlik) | Anahtar |
| Sabit | Anahtara eklenir (sade tabloda taşınır). Profil hızlı taramadan geldiyse «sabit» kesin değildir: kendiliğinden ALINMAZ. Kişisel veri de kendiliğinden alınmaz. Anahtar en çok 6 kolondur. |
| Değişen sayı | Toplam, ortalama, en küçük, en büyük |
| Değişen kod (az değerli) | En sık 10 değerin her biri için ayrı değişkenler |
| Değişen tarih (YYYYAA dönem dahil) | OLAY TARİHİ (tek kolon; kod gün içeren ve en çok farklı günü olanı seçer): son 7 / 30 / 90 gün ve son 3 / 6 / 12 ay pencereleri; işlem yapılan gün ve ay sayısı; son ve ilk işlemden bu yana gün |
| Değişen kimlik benzeri | Farklı değer sayısı; örneklemde karşı taraf olarak seçilmiş TEK kolonsa karşı taraf ölçüleri de |
| Değişen serbest metin | Konuları hesaplanmışsa konu başına ayrı değişkenler |
| Kişisel veri, ölçülemeyen | Değişken üretilmez (nedeni ipucunda) |

- **Pencereler.** Verinin kapsadığı süreden KISA olanlar ve süreyi KAPSAYAN ilk ay penceresi alınır. Neden: motor, pencere varken
  penceresiz değişken üretmez; «bütün veri» o kapsayan pencereyle gelir. Daha uzun pencereler aynı değişkeni yeniden üretirdi.
  Referans tarihi kodla: verideki en son günün ertesi.
- **Değişken sayısı** = ölçü sayısı × (1 + bütün dilimler) × pencere sayısı. Boyutlar birbiriyle çarpılmaz (birlikte süzülen
  boyut sayısı 1). Sayı ekranda yazar.
- **Seçim.** Her kolon «Alınsın / Alınmasın» çipiyle alınır ya da çıkarılır; seçim hemen kaydedilir ve aday sunucuda yeniden
  kurulur. Bir tarih kolonu alınınca olay tarihi o olur. «Varsayılana Dön» seçimleri siler.
- **Güncellik.** Adayı belirleyen her şeyin (profil, tekil kimlik, kolonlar, yeni kolonlar, seçim, özet, karşı taraf, konular)
  imzası tutulur; değişince sayfa adayı kendisi yeniden kurdurur (her imza için bir kez). Güncel olmayan aday uygulanamaz.
- **Doğrulama.** Aday dil modelinin yazdığı biçimde kurulur ve `baz_oneri.isle` ile doğrulanır: «ne yapar» metni, değişken
  sayısı, adlar (en çok 30 karakter) ve SQL dil modelinin önerisiyle AYNI koddan gelir.
- **Dil modeli adayı görür.** `sade_ozet.bilgi_metni` profilin ardına «KODUN ADAYI» satırını ekler; dil modeli onun üstünden
  daraltır, gruplar, ekler. Yürürlükteki özetlemenin kaynağı («Kodun adayı» / «Dil modelinin önerisi») ekranda yazar.
- **Sınırlar.** İki karşı taraf kolonu (gönderen ve alıcı) varken karşı taraf ölçüleri adaya girmez: hangi kolonun kimliğe
  karşılık geldiğini kod bilemez (dil modelinin önerisi ya da Birleştirme sayfasındaki özetleme adımı bunu yapar). Tek olay
  tarihi vardır. Saat dilimi, hafta sonu, gün aralığı bantları ve boyutların birlikte süzülmesi adayda yoktur.
- Profil ailesi düzeltmesi: YYYYAA / YYYYAAGG biçimli tam sayı kolonu özette «kategorik» görünse de artık «zaman» ailesindedir.
- Denetim: `ozet_aday_test.py` (kurallar, seçim, anahtar sınırı, imza); `ozet_aday_spark_test.py` (profil Spark'ta ölçülür →
  aday kurulur → sorgu Spark'ta çalışır → pandas ile ayrı hesaplanan değerlerle karşılaştırılır); `duzen_ui.js`.

## Çalışılacak kolonlarda arama

«02 Çalışılacak Kolonlar»da tür seçiminin yanında «Kolon ara» kutusu var. Yazarken kolon çipleri ve «Kullanılan ve Çıkarılan
Kolonlar» tablosu süzülür (sunucuya gitmez; büyük / küçük harf ayırmaz); kaç kolonun eşleştiği yanında yazar. Tek kolon
eşleşiyorsa Enter o kolonu alır ya da çıkarır; arama ve odak yeniden çizimde korunur.

## Hedefi başka tablodan alma: yerinde, ortak kolonlarla left join (`kaynak_sayfa.hedef_ek*`, `ornek_spark.hedef_ekle`)

Önceden «05 … Hedef → Başka Tablodan Al» kullanıcıyı Birleştirme sekmesine götürüp bir birleştirme adımı formu açıyordu. Artık
Dataiku veri setinde YERİNDE tanımlanır (sunucu tablosunda eski yol sürer).

- **Form** (rol alanlarının altında): hedefin alınacağı tablo (sayfadaki öteki Dataiku veri setleri), oradaki hedef kolonu (o
  tablonun hedef rolü hazır gelir) ve ORTAK KOLONLAR: iki tabloda adı aynı olan kolonlar (büyük / küçük harf ayırmadan). Hepsi
  seçili gelir; çiple çıkarılır. «Al» tanımı kaydeder.
- **Karar: ayrı kopya yazılmaz.** Tanım bir ayardır (`t["hedef_ek"]`). Kolon SADE VERİ SETİ yazılırken left join ile eklenir ve
  sade tablonun hedef rolü olur. Gerekçe: ana tablo terabaytlar boyutundayken yalnız bir kolon eklemek için «_GUNCEL» adında
  ikinci bir tam kopya yazmak saatler sürer ve aynı yeri bir kez daha tutar; ardından «_SADE» üçüncü kopya olurdu.
- **İşin sırası.** yeni kolonlar → ön filtre → tekrar eden satırlar → kolon seçimi → özetleme → HEDEF (en son). Bu yüzden eşleşme
  kolonları yazılan tabloda olmalıdır: özetleme yürürlükteyse anahtarında, değilse çalışılan kolonlarda. Değilse tanım «geçersiz»
  görünür (nedeni sarı çipte) ve sade tablo işi başlamaz.
- **Satır sayısı değişmez.** Öteki tabloda aynı eşleşme kolonları için birden çok satır varsa iş DURUR ve nedeni yazar (left join
  satırları çoğaltırdı). Eşleşmeyen ya da eşleşme kolonu boş olan satırda hedef boş kalır. Tipleri farklı eşleşme kolonları metin
  olarak karşılaştırılır.
- **Sonuç.** Sade veri seti satırında «Hedef: … (… tablosundan)» çipi ve «Eklenen hedef» satırı: her değerin satır sayısı ve payı;
  eşleşmeyen satırlar sarı. Kolonun açıklaması koddan yazılır (hangi tablodan, hangi eşleşmeyle).
- **Örneklem.** Kimlik bazlı, hedef dengeli örneklem hedefi bu tanımdan okur (öteki tabloda rol seçmek gerekmez): tekil kimlik
  kolonlarının hepsi eşleşme kolonlarının içindeyse. Eşleşmede kimlik dışında kolon da varsa (ör. dönem) kimliğin hedefi o
  satırların en büyüğüdür (herhangi bir döneminde 1 ise 1). Tekil kimlik dönemi de içeriyorsa (ör. kimlik + dönem) örnekleme
  birimi kimlik-dönem çiftidir ve hedef çift başına okunur. Dönem bazında AYRICA dengeleme yoktur (hedef sınıfı içinde seçim
  rastgeledir; dönemler o sınıftaki paylarıyla gelir).
- **Sınır.** Ana tablonun kendi kolon özetinde ve profilinde hedef görünmez; sade tablonun özetinde görünür. (Adı farklı kolonlarla
  eşleşme sonradan eklendi: «Adı farklı kolonlarla eşleşme» bölümü.)
- Denetim: `hedef_ek_test.py` (tanım, denetim, iş isteği, sade tablonun rolü ve açıklaması; gerçek Spark'ta left join pandas ile
  karşılaştırılır, çoğalan anahtar ve tip farkı dahil), `rol_ui.js`.

## Eşleşme denetimi: hedef hangi ortak kolonlarla eşleştirilmeli (`ozet_spark.esleme_olc`, `kaynak_sayfa.hedef_esleme*`)

Soru: «Bir ortak kolon seçsem kaç satır birleşiyor, iki tane seçsem kaç; hangisi birleşmiyor? Tekil kimlik kararım eşleşmede
sorun çıkaracaksa sistem başka çözüm önerebilmeli.» Cevabı ölçüm verir, karar kullanıcıda kalır.

- **Nerede.** 05'teki hedef formunda (ve tanım kaydedildikten sonra tanım satırında) «Eşleşmeyi Denetle». Tanımı kaydetmek
  gerekmez: tablo seçilince çalışır ve o tablonun BÜTÜN ortak kolonlarının her birleşimini ölçer (en çok 6 kolon: 63 birleşim).
- **Ne ölçer** (her birleşim için): öteki tabloda TEKİL mi (birden çok satırı olan anahtar sayısı; tekil değilse left join satırları
  çoğaltır ve sistem o eşleşmeyle işi durdurur), bu tablonun kaç satırı EŞLEŞİYOR / eşleşmiyor (pay ile), eşleşme kolonu boş olan
  satırlar, join yapılsa çoğalacak satırlar.
- **Nasıl.** İki tablo ortak kolonlarda BİR KEZ toplanır (önbellekte tutulur), her birleşim o toplamlardan hesaplanır: tablolar
  birleşim başına yeniden okunmaz. Bu tablo sade tablo işiyle aynı sırayla hazırlanır (yeni kolonlar → ön filtre).
- **Kaynak.** Bu tablo için varsayılan hızlı taramanın dosyalarıdır: eşleşen satır payları «Yaklaşık»tır. Öteki tablo her zaman
  tamamen okunur: tekillik KESİNDİR. «Tablonun Tamamında Denetle» paylar için de kesin değeri verir.
- **Kodun önerisi** (`hedef_esleme_yorumu`; dil modeli yok): öteki tabloda tekil olan birleşimler içinde en çok satır eşleşen
  (eşitlikte az kolonlu) «Önerilen»dir. Ayrıca: tekil kimlik tek başına öteki tabloda tekil değilse bunu ve eklenecek kolonu
  söyler; hiçbir birleşim tekil değilse nedenini ve çözümünü yazar (hedef tablosunu önce tekilleştirin ya da ayırt edici kolonu
  iki tabloda aynı adla bulundurun); en iyi eşleşmede bile satırların yarısından azı eşleşiyorsa iki tablonun kapsamının farklı
  olabileceğini söyler; tekil kimlik ortak kolonlarda yoksa onu söyler.
- **Ekran.** Satır başına «Tekil» (yeşil) / «Tekil değil» (kırmızı), eşleşen ve eşleşmeyen satır; «Önerilen» (yeşil), «Seçili»
  (mavi), ötekilerde «Bunu Seç» (ortak kolon çiplerini o birleşime getirir; sunucuya gitmez).
- İş kolon özetinin tarifini kullanır («esleme» modu, iki girdi). Yeniden bağlanma ve süren özet işini bekleme: aşağıdaki bölüm.
- Denetim: `hedef_ek_test.py` (gerçek Spark'ta her birleşim pandas ile karşılaştırılır; yorum kuralları), `rol_ui.js`.

## Örneklemde dönem dengesi: hedef dengesi her dönemde ayrı (`ornek_spark.donem_planlari`)

- **Seçenek.** 13 Strateji'de, kimlik bazlı yöntemde «Dönem dengesi»: «Genel» (önceki davranış) ya da «Her dönemde ayrı».
- **Koşul.** Dönem kolonu tekil kimliğin PARÇASI olmalı (örnekleme birimi kimlik-dönem çifti) ve hedef bilinmeli. Değilse çip
  kapalıdır ve nedeni ipucunda yazar: bir kimlik birden çok döneme yayılıyorsa hangi döneme sayılacağı belirsizdir.
- **Nasıl.** Hedeflenen büyüklük dönemlere tablodaki satır paylarıyla bölüşülür; her dönem kendi sınıf sayılarıyla ayrı planlanır
  (`kimlik_plan`). Az olan sınıfın payı her dönemde ayrı ayrı tutturulur. Az sınıfı yetmeyen dönem bütçesinden küçük kalır
  (şişirilmez); tek sınıflı dönemde denge kurulamaz, nedeni dönem tablosunda yazar. «Az olan sınıfın tamamı» dönem içinde de geçerlidir.
- **Ağırlık** dönem ve sınıf başınadır (1 / seçilme oranı): ağırlıkla her dönemin tablodaki olay oranı geri gelir.
- **Rapor.** «Dönem Bazında» tablosu: her dönemde tablodaki ve örneklemdeki kimlikler, az sınıfın iki taraftaki payı. Genel
  tablodaki «Seçilme Oranı» bu durumda GERÇEKLEŞEN orandır (sınıf başına oran dönemden döneme değişir).
- Seçenek yalnız açıkken kayda yazılır: önceki örneklemlerde «Ayarlar değişti» çıkmaz.
- Denetim: `donem_denge_test.py` (saf plan; gerçek Spark'ta dönem başına paylar, ağırlıkla geri dönüş; sayfa koşulları), `rol_ui.js`.

## Yerinde öneri: 03 Yeni Kolonlar ve 04 Ön Filtre başlığında «Dil Modeline Önerdir»

Dil modelinin düzenleme önerisi bölüm 10'da duruyordu; yeni kolon ve filtre ise yukarıda (03, 04) tanımlanıyor. Artık iki bölümün
başlığında «Dil Modeline Önerdir» var: bölüm 10'daki isteğin AYNISINI gönderir (aynı kayıt) ve yalnız o bölüme ait önerileri
bölümün içinde gösterir; «Uygula» öneriyi o bölüme yazar, orada değiştirilebilir. Numaralar bölüm 10'dakiyle aynıdır. Kolon özeti
yokken düğme kapalıdır (öneri kolonların değerlerine dayanır; nedeni ipucunda). Not yazmak ve önerinin tamamı için bölüm 10.
Öneri başka yerden istendiyse ve bu bölüme bir şey önerilmediyse bölümde «Yok» satırı çıkmaz (bölüm kapalı kalır).

## Adı farklı kolonlarla eşleşme (hedef başka tablodan)

Eşleşme yalnız iki tabloda adı aynı olan kolonlarla kurulabiliyordu. Hedef formunda artık «Farklı adlı kolon» satırı var: bu
tablonun bir kolonu = öteki tablonun başka adlı bir kolonu seçilir, «Eşleşme Ekle» çifti «A = B» çipi olarak «Eşleşme kolonları»na
ekler (seçili gelir; çiple çıkarılır). Hedef kolonunun kendisi eşleşme kolonu olamaz.

- Tanım çiftleri taşır (`anahtar: [[bu tablonun kolonu, öteki tablonun kolonu], ...]`); left join (`ornek_spark.hedef_ekle`) ve
  örneklemin hedefi okuması çiftlerle çalışır. Tipleri farklı kolonlar metin olarak karşılaştırılır.
- Eşleşme denetimi eklenen çiftleri de ölçer: adaylar = adı aynı ortak kolonlar + eklenen çiftler (en çok 6 aday; fazlasında
  hangilerinin olduğu yazılarak reddedilir). Sonuç satırları çiftleri taşır («MBB + TUTAR = SKOR»); denetimden sonra eklenen
  çift için sarı «Ölçülmemiş eşleşme var: yeniden denetleyin» çıkar. «Bunu Seç» çiftleriyle seçer.
- Denetim: `hedef_ek_test.py` (farklı adlı çiftle ölçüm ve left join, pandas ile aynı), `rol_ui.js`.

## Kimlik içi profil ve eşleşme denetimi: yeniden bağlanma; süren özet işini bekleme

Bu iki iş kolon özetinin tarifini kullanır ve önceden: (1) arka uç iş sürerken yeniden başlarsa (HTML / kod kaydedilince olur)
yarıda kalıyordu, (2) Dataiku'da süren bir kolon özeti işi varsa reddediliyordu.

- **Yeniden bağlanma** (`MOD_ISI_ALANI`, `_mod_isi_kos`, `mod_isi_devam_dene`): iş başlamadan önce koşu kaydı taslağa yazılır
  (tablonun `profil_kosu` / `esleme_kosu` alanı: koşu kimliği, başlangıç, işin ayarları). Sayfa açılınca bu süreç işi tanımıyorsa
  iş «çalışıyor» görünür (süre kayıttaki başlangıçtan), Dataiku'da süren işe bağlanılır (yeni iş başlatılmaz) ve bitince sonucu
  kaydedilir. İş sürmüyor ve sonucu da yoksa nedeniyle «hata»; önceki sonuç durur. Bekleme sınırından eski kayıt silinir.
- **Süren özet işi** (bu süreçte izlenmeyen, Dataiku'da süren): iş reddedilmez; özetin bitmesi beklenir (ekranda «süren kolon
  özeti işinin bitmesi bekleniyor» yazar), sonra başlar. Bekleme sınırında da bitmezse nedeniyle vazgeçilir; özet durdurulmaz.
- Denetim: `profil_test.py`, `hedef_ek_test.py`.

## Kaynak tablo sekmesi: seçili tablonun rengi, «Birleştirme» kutusu, adım adım açılan yapılandırma, rollerin onayı

Sekme «her şey bir anda açık» duruyordu ve hangi tabloda çalışıldığı yalnız sekmenin üst çizgisinden anlaşılıyordu.

- **Sekmede yalnız tablonun adı.** «N eksik» rozeti (açıklaması eksik kolon sayısı) kaldırıldı; ipucunda ad, yer ve kolon sayısı
  yazar. Açıklama ilerlemesi tablonun başlık kartındaki çiplerde durur.
- **Seçili tablo kırmızı.** Seçili sekme kurumun kırmızısıyla DOLU, yazısı beyaz. Çubuğun alt çizgisi aynı kırmızı ve altındaki
  sayfanın TAMAMI (başlık kartı ve bütün bloklar, en alta kadar) açık kırmızı zeminli tek bir çerçevenin içinde
  (`.kts-tablo`, `--kts-sayfa`). Bölüm kartları kendi zemininde kalır: yazılar koyu, okunur.
- **«Birleştirme» sekme değil kutu.** «Gösterge Paneli Oluştur» düğmesinin biçiminde, ters renkte: koyu dolgu, beyaz yazı,
  kırmızı sert gölge; solunda sayfadaki tablo sayısı. Seçiliyken basılı durur. Sayfası koyu (nötr) çerçevededir: kırmızı zemin
  yalnız tablo sayfalarına aittir.
- **«Dil Modeline Yorumlat» 01'de yok.** Yorum yalnız ilk satırlara bakılarak istenmez: düğme Genel Bakış'ta, kolon özetinin
  altındaki «Dil Modelinin Yorumu» kutusunun başlığında durur ve kolon özeti varken görünür (yorum yokken kutuda gri «Yok»).
  08 Kolon Açıklamaları'ndaki düğme aynı kalır.
- **03 Yeni Kolonlar ve 04 Ön Filtre kapalı başlar.** İsteğe bağlı bölümler içerik yokken yalnız başlıktır (kesikli çerçeve,
  gri «Yok», «Yeni Kolon Ekle» / «Koşul Ekle» ve «Dil Modeline Önerdir» başlıkta). Kullanıcı düğmeye basınca ilk tanım açılır;
  tanım varken ekleme düğmesi tanımların altındadır. Son tanım silinince bölüm yeniden kapanır. Dil modelinin bu bölüme önerisi
  varsa bölüm açılır; öneri başka yerden istendiyse ve bu bölüme bir şey yoksa kapalı kalır.
- **05 Roller: varsayılan «Yok».** Kolonu seçilmeyen rolün seçim kutusunda «Yok» seçili durur («Seçin» ve sarı «Yok
  (oluşturulacak)» çipi kalktı): seçim vardır, tabloda öyle bir kolon yoktur. Hedef başka tablodan alınıyorsa kutuda «Başka
  tablodan alınacak» yazar. «Oluştur» / «Kuralla Oluştur» / «Başka Tablodan Al» kolonu olmayan rolün altında, isteğe bağlıdır.
- **Blok onayları: adım adım** (`kaynak_sayfa.blok_onaylari`, `blok_onay_kaydet`; işlem `blok_onay {tablo, blok, karar}`; ekranda
  `blokOnayCiz`). Son blok dışında her bloğun SONUNDA, ORTADA iki çip durur: «Onayla» ve «Reddet». İşaretli olan karardır (onay
  yeşil, red kırmızı); işaretli çipe yeniden basınca karar geri alınır. Bir blok ONAYLANMADAN sonraki blok AÇILMAZ
  (`.kts-blok-kapali`): Yapılandırma → Genel Bakış → Tanımlar → Düzenleme → Örneklem. HİÇBİR ONAY KENDİLİĞİNDEN VERİLMEZ:
  onay kaydı olmayan tablo (yeni eklenen, önceden eklenmiş ya da sade tablo) kararsızdır ve yalnız Yapılandırma'sı görünür.
  - Yapılandırma'nın kararı rol seçimine bağlıdır. Kayıt: `rol_onay` / `rol_red` = karar verilen seçimin imzası (rollerin
    kolonları + hedefin başka tablodan alınma tanımı): seçim değişince karar kendiliğinden düşer (yeniden sorulur), eski seçime
    dönülünce geri gelir. Onay, kolonu olmayan rolleri «yok» işaretler (hafızaya ve dil modeline «bu tabloda yok» diye gider).
  - Öteki blokların kararı (`blok_onay`: genel, tanim, duzen) «bu adım tamam, sonrakine geç» demektir; rol değişince silinmez
    (Yapılandırma yeniden onaylanınca bloklar eski kararlarıyla açılır). Tabloda geçerli olmayan blok sırada sayılmaz.
  - Süren iş (özet, sade, örneklem) blok kapalıyken de arka planda sürer; blok açılınca durumuyla görünür.
- **Bölüm başlığında tablonun adı yazmaz.** Her bölümün başlığındaki tablo adı etiketi («01 İlk 20 Satır [TABLO]») kaldırıldı:
  hangi tabloda çalışıldığını seçili sekme ve sayfanın çerçevesi söyler; ad ayrıca başlık kartında durur.
- Denetim: `kaynak_test.py` (onay), `rol_ui.js`, `kaynak_ui.js`, `filtre_ui.js`, `sade_ui.js`, `duzen_ui.js`.

## Hedefi başka tablodan alma: form ve eşleşme ölçümü yeniden düzenlendi

Form «neye göre, nasıl ekleniyor» sorusunu cevaplamıyordu; sonuç tablosundaki «Öteki Tabloda» sütunu ve hangi tabloda ne kadarının
karşılıksız kaldığı anlaşılmıyordu.

- **İki tablo ADIYLA anılır**: ekranda «öteki tablo» denmez (başlıklar, çipler, ipuçları, kodun önerisi).
- **Sıra: seç, ölç, karar ver.** Başlık («Hedefi Başka Tablodan Alma») ne işe yaradığını tek cümleyle söyler. Satırlar:
  «Hedefin tablosu» (tablo ve hedef kolonu), «Eşleşme kolonları» (adı iki tabloda aynı olan kolonlar çip olarak listelenir;
  İŞARETLİ olanlarla eşleştirilir), «Adı farklı kolon» (aynı bilgiyi taşıyan ama adı farklı iki kolon «Çift Ekle» ile çip olur),
  «Ne yapılacak», «Eşleşme ölçümü», en sonda «Karar» («Bu Eşleşmeyle Al», «Vazgeç»).
- **«Ne yapılacak»**: seçimin düz cümlesi, seçim değiştikçe yeniden yazılır: «A tablosunun her satırına, B tablosunda eşleşme
  kolonları (…) aynı olan satırın H değeri yazılır. Karşılığı olmayan satırda hedef boş kalır. Kolon sade veri seti (12)
  yazılırken eklenir; kaynak tablolar değişmez.»
- **Sonuç tablosu iki tabloya göre gruplu** (grup başlığında tablonun adı, grupların zemini farklı):
  - *Bu Tablo*: «Eşleşen Satır» (hedef yazılır) ve «Eşleşmeyen Satır» (hedef boş kalır; ipucunda eşleşme kolonu boş satır sayısı).
  - *Hedefin Tablosu*: «Her Anahtar Tek Satır mı» (yeşil «Evet» / kırmızı «Hayır: N anahtar yineleniyor»: eşleşme bu tablonun
    satırlarını çoğaltırdı, sistem almaz), «Bu Tabloda Bulunan Anahtar» ve «Bu Tabloda Bulunmayan Anahtar» (o tablonun
    anahtarlarından kaçının hedefi bir satıra yazılabiliyor, kaçınınki hiç yazılamıyor; sayı ve pay).
  - Son iki sütun ölçümdeki `eslesen_anahtar` ve `oteki_anahtar` sayılarından türetilir (`hedef_esleme_yorumu`: `oteki_bulunan`,
    `oteki_bulunmayan`, `oteki_pay`; yeni Spark ölçümü gerekmez, eski ölçüm kaydı da gösterilir). Bu tablo HIZLI TARAMAYLA
    (kısmen) okunduysa bu iki sütun söylenemez: gri «Tam denetimde» yazar («Tablonun Tamamında Denetle» ile dolar).
- **Ölçümün varsayılanı TABLONUN TAMAMI.** «Eşleşmeyi Denetle» / «Yeniden Denetle» iki tabloyu da baştan sona okur (bütün
  satırlarda ne kadarı eşleşiyor, hangi tabloda ne kadarı karşılıksız). Hızlı taramanın dosyaları varsa ayrıca, isteğe bağlı
  «Hızlı Taramayla Denetle» (çabuk; paylar yaklaşık, son iki sütun «Tam denetimde»). İstekte `tam` gönderilmezse sunucu da
  tablonun tamamını okur.
- **Hedefin bu tablodaki adı değiştirilebilir**: «Bu tablodaki adı» satırı (boş bırakılırsa o tablodaki adıyla gelir). Ad
  harfle başlar; harf, rakam, alt çizgi; en çok 30 karakter; bu tabloda olmayan bir ad (geçersizse sarı uyarı ve «Al» kapalı).
  Tanımda `ad` olarak saklanır; sade veri setinde kolon bu adla yazılır, tanım satırında ve «Ne yapılacak» cümlesinde yazar.
- **Adlar kesilmez**: formdaki seçim kutuları içeriği kadar geniştir (satıra sığmazsa alt satıra geçer); tablo sekmesinde ad
  tam yazar (sekme sığmazsa alt satıra iner); sonuç tablosundaki çipler tek satırdır.
- Denetim: `rol_ui.js`, `hedef_ek_test.py`.

## Süren her işte «İptal» (`kaynak_sayfa.is_iptal`)

Kaynak Tablolar'da süren işlerin yalnız kolon özetinde «Durdur» vardı. Artık süren HER işin satırında, geçen sürenin yanında
«İptal» durur (model akışındaki «İptal» ile aynı biçim: kırmızı, altı çizili yazı).

- **Kapsam** (`IPTAL_TURLERI`): kolon özeti, eşleşme denetimi, kimlik içi profil, sade veri seti, örneklem veri seti, kolon
  açıklamaları (dil modeli), tablo yorumu (dil modeli), metin konuları, iskelet denetimi, birleştirme adımı denetimi.
  İstek: `is_iptal {tablo, tur}` (denetimlerde `tablo` yerine işin anahtarı: `#iskelet`, `#adim:<id>`).
- **Ne olur:** iş «iptal» durumuyla biter (hata kutusu çıkmaz; yerinde «İptal edildi.» yazar), önceki sonuç durur. İş bırakılana
  kadar düğme «İptal ediliyor» diye kapalıdır.
  - Spark işleri (eşleşme, profil, sade, örneklem): Dataiku'daki iş de durdurulur (`spark_is.is_durdur`; iş o an başlamamışsa
    başlayınca durdurulsun diye kısa aralıklarla yoklanır). Profil / eşleşme sırada ya da süren kolon özetini BEKLERKEN iptal
    edilirse beklemeyi bırakır; süren kolon özeti işine dokunulmaz.
  - Dil modeli işleri (kolon açıklamaları, yorum, metin konuları) ve denetimler: süren çağrı kesilemez; cevap gelince SONUCU
    YAZILMAZ (`iptal_denetle`).
  - Kolon özeti: önceki «Durdur» ile aynıdır (düğmenin adı «İptal» oldu; o ana kadarki özet kalır).
- **Kapsam dışı:** tek istekte cevap bekleyen dil modeli önerileri (düzenleme önerisi, özetleme önerisi, baz tablo önerisi) ayrı
  bir iş olarak yürümez; bunlarda iptal yok.
- Hedef formunda sunucunun reddi artık ayrı «İşlem yapılamadı» kutusunda değil, ilgili satırda («Karar» / «Hedefin tablosu»)
  kırmızı çip olarak yazar («Yapılamadı: …»).
- Denetim: `iptal_test.py`, `rol_ui.js`, `kaynak_ui.js`, `ozet_ui.js`.

## Kolon seçimi: «Yalnız seçtiklerim kalsın» rol kolonu varken çalışmıyordu

«Yalnız seçtiklerim kalsın» türünde ilk tıklama yalnız tıklanan kolonu gönderiyordu; tabloda rol olarak seçili kolon varsa
(tekil kimlik, dönem …) sunucu «rol kolonu çıkarılamaz» diye reddediyor ve seçim hiç yapılamıyordu («Seçtiklerim çıkarılsın»
tek tek çıkardığı için çalışıyordu).

- **Rol kolonu her zaman kalır.** Sunucu (`kolon_secim_kaydet`): «tut» türünde rol kolonları listede olmasa da kendiliğinden
  eklenir; «çıkar» türünde rol kolonu çıkarılmak istenirse yine reddedilir.
- **Ekranda** rol kolonlarının çipi iki türde de kilitlidir (mavi çerçeve; ipucu: hangi rol, nasıl çıkarılır); «Yalnız
  seçtiklerim kalsın»da baştan «kalıyor» görünür ve ilk tıklama rol kolonlarıyla BİRLİKTE gider.
- Seçim kaydedilemezse nedeni seçimin yanında kırmızı çiple yazar («Kaydedilemedi: …»); sayfanın başındaki genel hata satırına
  gitmez.
- Aramada Enter: görünen TEK kolon varsa ve kilitli değilse alır / çıkarır (kilitli rol kolonu da «eşleşen» sayılır).

## İlk satırlar okunurken «İptal»

«İlk satırlar getiriliyor.» satırında (tablonun 01 bölümü ve birleştirme adımının çıktısı) «İptal» durur. Okuma sunucuda tek
istektir, kesilemez; ekran beklemeyi bırakır («İptal edildi.» ve «İlk Satırları Getir») ve iptal edilen isteğin GEÇ GELEN
cevabı yok sayılır (her isteğin sıra numarası vardır: yalnız son, iptal edilmemiş isteğin cevabı işlenir).

## Hazırlık adımları (motor): yeni kolonlar ve filtreler tek sıralı listede (`fe_agent/hazirlik.py`)

Önceden sıra sabitti: önce «yeni kolonlar», sonra «ön filtre»; yeni kolon yalnız kaynak kolonlara bakabiliyordu.

- **Adım listesi** (`t["hazirlik"]`): `{"tur": "kolon", "tanim": …}` ya da `{"tur": "filtre", "kosullar": […]}`; kullanıcının
  belirlediği sırayla, her tür hiç / bir / çok kez. KURAL: bir adım yalnız kaynak kolonlara ve KENDİNDEN ÖNCEKİ adımların
  ürettiği yeni kolonlara bakabilir (sonrakine bakarsa hangi adım, hangi kolon ve ne yapılacağı yazar). Yeni kolon artık
  önceki bir yeni kolondan da üretilebilir (zincir; `duzenleme.dogrula / spark_uygula / pandas_uygula` sıralı çalışır).
- **Hesap sırası.** Adımların hepsi satır satır çalışır (hiçbiri başka satırlara bakmaz); bu yüzden «yeni kolonlar tanım
  sırasıyla, sonra bütün filtreler» hesabı, adımların yazıldığı sırayla hesaplanmasıyla AYNI sonucu verir. İşler iki düz liste
  okumayı sürdürür: `t["sade_turet"]` (yeni kolonlar, adım sırasıyla) ve `t["ornek_filtre"]` (bütün filtre adımlarının
  koşulları); ikisi adımlarla birlikte yazılır (`_hazirlik_yaz`). ÇİFT DİKİŞ: `hazirlik_test.py` (pandas) ve
  `hazirlik_spark_test.py` (gerçek Spark) adımları yazıldığı sırayla tek tek uygulayan bağımsız hesapla işlerin hesabını
  karşılaştırır; üç farklı sıralamada kalan satırlar ve bütün değerler aynıdır.
- **Eski kayıt** (`hazirlik` alanı yok): adımları kayıtlı yeni kolonlardan ve ön filtreden kurulur (önce yeni kolonlar, sonra
  tek filtre adımı): sonuç değişmez. Eski yazımlar (`sade_turet_kaydet`, `ornek_filtre_kaydet`; dil modelinin önerisi böyle
  uygular) adımlara işlenir: var olan yerinde kalır, yeni gelen sona eklenir.
- İstek: `hazirlik_kaydet {tablo, adimlar}`; sayfa alanı: tablonun `hazirlik` alanı (adımlar, okunur metinleri, her adımın
  bakabildiği kolonlar, sınırlar). Sade tablonun kendi sekmesinde ve sunucu tablosunda yeni kolon adımı kabul edilmez.
- Rol seçimi adım değildir: veriyi değiştirmez; adımların ürettiği son kolon listesinden seçilir.


## Hazırlık adımları (ekran): «03 Hazırlık Adımları»; bölüm numaraları 01–14

Eski «03 Yeni Kolonlar» ve «04 Ön Filtre» bölümleri TEK bölümde birleşti; sonraki numaralar bir azaldı. Önceki bölümlerde
yazan sıra ve numaralar geçersizdir.

- **Adım listesi.** Bölümde «Yeni Kolon Adımı Ekle» ve «Filtre Adımı Ekle» vardır; her biri istenen kadar, istenen sırayla
  basılır. Her adım kendi kutusundadır: başlıkta «N. adım», türü (mavi çip: «Yeni kolon» / «Filtre»), sağda «Yukarı», «Aşağı»,
  «Adımı Sil». Filtre adımının içinde koşullar ve «Koşul Ekle» (koşulların hepsi birlikte aranır); son koşulu silinen adım
  kalkar. Yeni kolon adımının içi önceki düzenleyicinin aynısıdır (altı tür).
- **Zincir.** Bir adımın kolon listelerinde kaynak kolonlar ve ÜSTÜNDEKİ adımların ürettiği yeni kolonlar vardır (altındakiler
  yoktur; kendi ürettiği de yoktur). Yani: yeni kolon → ona bakan filtre → yeni kolondan yeni kolon → yine filtre kurulabilir.
- **Taşıma / silme kısıtı.** Bir adım, baktığı kolonu üreten adımın üstüne çıkamaz; başka adımın baktığı kolonu üreten adım
  onun altına inemez ve silinemez. Düğme kapanır, nedeni ipucunda yazar (hangi adım, hangi kolon).
- **Kayıt.** Adım tamamlanınca hemen gider: `hazirlik_kaydet {tablo, adimlar}` (tam adımların sıralı listesi). Eksik adım
  ekranda durur, sunucuya gitmez. Sunucu kabul etmezse neden bölümde kırmızı çiple yazar («Kaydedilemedi: N. adım: …»).
  Adımlar başka yerden değişirse (dil modelinin önerisi uygulandı) ekran sunucunun adımlarını alır; eksik adımlar sonda kalır.
- **Adım yokken** bölüm kapalıdır: yalnız başlık, gri «Yok» ve iki ekleme düğmesi. Sade tablonun kendi sekmesinde yalnız
  «Filtre Adımı Ekle» vardır; sunucu tablosunda bölüm yoktur.
- **Yerinde öneri.** «Dil Modeline Önerdir» başlıktadır; yeni kolon ve filtre önerileri aynı tabloda görünür.
- **Kaldırılan.** «Yürürlükteki filtre» satırı (koşullar adımın içinde zaten görünüyor).
- **Kesilmeyen seçenek adı.** «nasıl hesaplanır» ve «alınacak parça» kutuları içeriğine göre genişler.

| Blok | Bölümler |
| --- | --- |
| 1 Yapılandırma | 01 İlk Satırlar, 02 Çalışılacak Kolonlar, 03 Hazırlık Adımları, 04 Tekil Kimlik, Hedef, Dönem ve Segment |
| 2 Genel Bakış | 05 Kolon Özeti (ve Dil Modelinin Yorumu) |
| 3 Tanımlar | 06 Tablo Açıklaması, 07 Kolon Açıklamaları |
| 4 Düzenleme | 08 Kimlik İçi Profil, 09 Dil Modelinin Düzenleme Önerisi, 10 Kimlik Başına Özetleme, 11 Sade Veri Seti |
| 5 Örneklem | 12 Strateji, 13 Veri Seti, 14 Örneklemin Kolon Özeti |

Sade tablonun sekmesinde düzenleme bloğu yoktur: 01–07 aynı, örneklem 08, 09, 10. Sunucu tablosunda 03 yoktur; sonraki
numaralar bir azalır (`bolumNo`).

Testler: `hazir_ui.js` (zincir, serbest sıra, taşıma / silme kısıtı, sunucu reddi, tasarım ölçümleri), `filtre_ui.js`,
`sade_ui.js`, `duzen_ui.js`, `rol_ui.js` yeni yapıya göre.

## Hazırlık adımı «Başka tablodan kolon» (`fe_agent/duzenleme.py` «ekle», `fe_agent/hazirlik.py`)

Tabloda olmayan bir bilgi (hedef, dönem, segment, tekil kimlik ya da herhangi bir kolon) sayfadaki başka bir tablodan alınır ve
bu tablonun kolonu olur. Hazırlık adımlarının üçüncü türüdür: yeni kolon ve filtre adımlarıyla aynı listede, istenen sırada.

- **Adım** (`t["hazirlik"]`): `{"tur": "ekle", "tablo", "anahtar": [[bu tablonun kolonu, o tablonun kolonu], …], "kolonlar":
  [{"kolon", "ad", "tip"}]}`. Bir adım aynı tablodan, aynı eşleşmeyle bir ya da çok kolon alır; her kolona bu tablodaki adı
  verilebilir. İşlerin okuduğu düz listede (`t["sade_turet"]`) alınan HER kolon bir tanımdır: `{"ad", "tur": "ekle", "tablo",
  "kolon", "anahtar", "tip"}`; bu yüzden yeni kolonu taşıyan her yer (kolon özeti, profil, eşleşme denetimi, örneklem, sade
  tablo, özet hafızası, imzalar) alınan kolonu da taşır.
- **Hesap:** LEFT JOIN (`duzenleme.spark_ekle` / `pandas_ekle`). Bu tablonun satır sayısı ve sırası DEĞİŞMEZ; karşılığı olmayan
  ya da eşleşme kolonu boş olan satırda alınan kolon boştur. O tabloda aynı anahtar için birden çok satır varsa hesap DURUR
  (satırlar çoğalırdı; ne yapılacağı mesajda yazar); o tablonun anahtarı boş satırları hiçbir satırla eşleşmez. Eşleşme
  kolonlarının ikisi de sayıysa sayı olarak (5 = 5.0), biri metinse metin olarak karşılaştırılır. Aynı tablodan aynı eşleşmeyle
  art arda alınan kolonlar TEK join ile eklenir.
- **Sıra ve zincir.** Alınan kolon yeni kolondur: sonraki adımlar ona bakabilir (filtre, yeni kolon, başka bir alma adımının
  eşleşme kolonu), rol olarak seçilebilir. Eşleşme kolonu önceki bir adımın ürettiği kolon olabilir. Alma satır satır çalıştığı
  için (anahtar başına tek satır) filtreden önce ya da sonra yapılması sonucu değiştirmez: işler «önce bütün yeni / alınan
  kolonlar (adım sırasıyla), sonra bütün filtreler» hesaplar. ÇİFT DİKİŞ: `ekle_test.py` (pandas) ve `ekle_spark_test.py`
  (gerçek Spark) adımları yazıldığı sırayla tek tek uygulayan bağımsız hesapla karşılaştırır; üç sıralamada da aynıdır.
- **İşlerin girdileri.** Kolon alınan tablolar işin EK GİRDİLERİDİR (`kaynak_sayfa._ek_girdili`, `duzenleme.ekle_tablolari`);
  tarifler asıl tabloyu istekteki `veri_seti`nden, öteki tabloları adlarıyla bulur (girdi sırasına güvenilmez). Kolon özeti
  tarifi artık birden çok girdi kabul eder; eşleşme denetiminde ölçülecek tablo istekte `oteki` alanındadır. `ekle_is_test.py`
  dört tarifi (sade tablo, kolon özeti, profil, eşleşme) taklit Dataiku ve gerçek Spark ile çalıştırır.
- **Ekran.** «Başka Tablodan Kolon Adımı Ekle»: kolonun tablosu → eşleşme kolonları (adı iki tabloda aynı olanlar işaretli
  gelir; çiple alınır / çıkarılır) → adı farklı kolon («Çift Ekle») → alınacak kolonlar (çip) → bu tablodaki adı → «Ne
  yapılacak» (seçimin düz cümlesi; eksikse neyin eksik olduğu) → eşleşme ölçümü. Ölçüm, hedef formundakiyle AYNI araçtır
  (`eslemeArac`): varsayılan tablonun tamamı; sonuç tablosu iki tabloya göre gruplu; «Bunu Seç» eşleşmeyi değiştirir. Adım
  tamamlanınca hemen kaydedilir.
- **Kısıtlar.** Alınan kolona başka bir adım bakıyorsa alma adımı onun altına inemez ve silinemez. Başka tablolardan en çok 30
  kolon alınır; bir eşleşmede en çok 6 kolon çifti. Yalnız kaynak Dataiku veri setinde tanımlanır (sade tablonun kendi
  sekmesinde ve sunucu tablosunda yok). Dil modelinin önerisi bu türü üretemez (doğrulama kabul etmez).
- **İlk satırlar.** Alınan kolonlar ve onlara bakan yeni kolonlar ilk satırlarda HESAPLANMAZ (öteki tablo orada okunmaz);
  başlıkta gri «İlk satırlarda yok: …» çipi adlarını yazar. Kolon özetinde ve oluşturulan veri setlerinde yer alırlar.
- **Geçersiz adım.** Kolon alınan tablo sayfadan çıkarılırsa bölümde kırmızı «Adımlar uygulanamıyor: N. adım: …» yazar.
- **Açıklama.** Alınan kolonun açıklaması kodla yazılır (hangi tablonun hangi kolonu, hangi eşleşmeyle); o tabloda kolonun
  açıklaması varsa sonuna eklenir.
- **Hedef için iki yol.** (1) Bu adım: hedef satır düzeyinde, kolon özetinden ÖNCE gelir; filtrelenebilir, örneklem dengesi
  onu kullanır. (2) Rollerdeki «Başka Tablodan Al»: hedef sade tablo yazılırken, kimlik başına özetlemeden SONRA eklenir
  (özetlenmiş tabloda yalnız anahtar ve üretilen değişkenler kaldığı için). Özetleme kullanılıyorsa (2), kullanılmıyorsa (1).
- **Bilinen sınırlar.** Öteki tablo değişirse bu tablonun kayıtlı kolon özeti kendiliğinden yenilenmez (parmak izi yalnız bu
  tabloya bakar): özet yeniden hesaplatılmalıdır. Spark işi çalışamayıp tablo webapp tarafından okunursa öteki tablo en çok
  2 milyon satır olabilir (üstünde neden yazar). Dönem / segment rolü alınan kolonsa hızlı tarama o kolona göre katmanlanmaz
  (dosyalarda yoktur); tam tarama etkilenmez.

## Hedefi başka tablodan alma artık hazırlık adımıdır; «Dil Modeline Önerdir» boş dönünce ne yazar

- **Sorun.** 04'teki «Başka Tablodan Al» hedefi yalnız sade veri seti yazılırken ekliyordu: hedef tablonun kolonu olmadığı için
  hazırlık adımları (filtre, yeni kolon) ona bakamıyordu. «03 Başka tablodan kolon» adımıyla alınan hedef ise bakılabiliyordu:
  aynı iş için iki ayrı sonuç.
- **Şimdi.** «Bu Eşleşmeyle Al» (`kaynak_sayfa.hedef_ek_kaydet`) hedefi HAZIRLIK ADIMI olarak alır: 03'ün SONUNA «Başka tablodan
  kolon» adımı yazılır ve alınan kolon hedef rolü olur. Hedef tablonun kolonudur: ondan sonra eklenen adımlar ona bakabilir,
  kolon özeti / örneklem / sade tablo onu taşır, kimlik bazlı örneklem hedefi bu kolondan okur. Ayrı `hedef_ek` tanımı
  yazılmaz. Adım 03'te düzenlenir, taşınır, silinir (silinince hedef rolü boşalır).
- **Özetleme yürürlükteyse** (`sade_ozet`): özetlenmiş tabloda satır düzeyindeki kolonlar kalmaz; hedef, aynı tanımla
  özetlemeden SONRA yeniden eklenir (`hedef_adimi`, `sade_ek_ayarlar`; eşleşme kolonları özetlemenin anahtarında olmalıdır,
  değilse sade iş başlamadan nedenini yazar). Hedef özetlemenin anahtarında taşınıyorsa yeniden eklenmez.
- **Eski kayıt.** Daha önce kaydedilmiş `hedef_ek` tanımı olduğu gibi çalışır ve 04'te özeti / «Kaldır» ile görünür.
- **Hedef sızıntısı koruması.** Hedef artık tablonun kolonu olabildiği için: özetlemenin kod adayı hedef rolündeki kolondan
  değişken ÜRETMEZ («Değişken üretilmez», nedeni yazar; kimlik içinde sabit hedef anahtarla taşınır) ve özetleme adımının
  doğrulaması (dil modelinin önerisi de buradan geçer) hedef kolonunu ölçü / kırılım olarak içeren adımı REDDEDER.
- **«Dil Modeline Önerdir» boş dönünce.** 03'te tek başına «Hazırlık önerisi: Yok» yazıyordu. Şimdi «Sonuç» satırı: gri «Yeni
  kolon ya da filtre önerilmedi» (dil modelinin neye baktığı ipucunda), başka bölümlere önerisi varsa «Başka N önerisi var
  (09)» ve altında dil modelinin kendi yorumu. Dil modeli tablonun açıklamasına ve kolon özetine bakar (kolon özeti yokken
  düğme kapalıdır); tablo açıklaması henüz yazılmadıysa dayanağı yalnız kolon özetidir.

## 02 Çalışılacak Kolonlar: çok kolonlu tablolar için yeniden kuruldu (arama, toplu işlem, sayfalama)

Eski hali her kolonu çip olarak ve ayrıca bütün kolonları bir tabloda çiziyordu; «Yalnız seçtiklerim kalsın / Seçtiklerim
çıkarılsın» türü seçiliyor, kolonlar tek tek tıklanıyordu. Binlerce kolonlu tabloda kullanılamazdı (toplu seçim yoktu).

- **Tek tablo, bir sayfa.** Kolonlar aranabilen, süzülebilen, SAYFALI tek tabloda durur (sayfa 100 kolon: `KONF_SAYFA`); ekrana
  yalnız o sayfa çizilir. Tür seçim kutusu ve çip yığını kaldırıldı.
- **Kolon ara.** Adında geçen yazı; virgülle ayrılan parçalardan HERHANGİ biri (ör. `RSK, LIMIT`). Büyük / küçük harf ayırmaz,
  sunucuya gitmez; yazarken odak kutuda kalır.
- **Göster.** Tümü / Kullanılanlar / Çıkarılanlar (sayılarıyla; aramaya uyanlar içinde).
- **Toplu işlem** (aramaya ve «Göster» seçimine uyan BÜTÜN kolonlara; yalnız ekrandaki sayfaya değil): «Listelenenleri Çıkar
  (N)», «Listelenenleri Geri Al (N)», «Yalnız Listelenenler Kalsın (N)», «Bütün Kolonlar Kalsın». Kaç kolonun etkileneceği
  düğmede ve ipucunda yazar. Ör. adında RSK geçen her kolonla çalışmak: `RSK` yaz → «Yalnız Listelenenler Kalsın».
- **Tek tek.** Satırdaki durum çipi (yeşil «Kullanılıyor» / kırmızı «Çıkarıldı») tıklanınca kolon çıkar / geri gelir. Tek kolon
  listelenirken arama kutusunda Enter aynı işi yapar.
- **Rol kolonları** (tekil kimlik, hedef, dönem, segment) her zaman kalır: çipleri kilitlidir, toplu işlem onlara dokunmaz.
  En az bir kolon kalır.
- **Kayıt.** İstek aynıdır (`kolon_secim_kaydet {mod, kolonlar}`); yazımı ekran seçer: KISA olan liste gider («tut»: kalanlar,
  «cikar»: çıkarılanlar; hepsi kalıyorsa «hepsi»). Toplu işlem TEK istektir.
- **Ölçüm** (`konf_ui.js`, 5.000 kolonlu taklit tablo): ekranda 100 satır; aramadan sonra çizim 2 saniyenin altında; 1.200
  kolonu tutmak / 800 kolonu çıkarmak tek istek.
- **Bilinen sınır.** Sunucu her istekte tablonun bütün kolonlarının durumunu yeniden gönderir; çok kolonlu tabloda cevap büyür
  (ekran bundan etkilenmez, ağ süresi uzar). 07 Kolon Açıklamaları tablosu ve rol seçim kutuları hâlâ bütün kolonları çizer.

## 03'teki «Dil Modeline Önerdir» tablo açıklaması yazılana kadar kapalı

Öneri tablonun açıklamasına ve kolon özetine dayanır. Kolon özeti yokken «Önce kolon özetini hesaplayın (05)», özet var ama
tablo açıklaması yokken «Önce tablo açıklamasını yazdırın (06)» ipucuyla kapalıdır. 09'daki «Öneri Al» değişmedi.

## Hazırlık adımları rol seçiminden hem ÖNCE (03) hem SONRA (05); bölüm numaraları 01–15

Kullanıcının isteği: hazırlık adımları «04 Tekil Kimlik, Hedef, Dönem ve Segment»in hem öncesinde hem sonrasında eklenebilsin
(ör. hedef 04'te başka tablodan alınır, ardından hedefe bakan filtre ya da yeni kolon yazılır).

- **Ekran.** Yapılandırma bloğu: 01 İlk Satırlar, 02 Çalışılacak Kolonlar, 03 Hazırlık Adımları, 04 Roller, **05 Sonraki Hazırlık
  Adımları**. 05, 03 ile AYNI düzenleyicidir (yeni kolon, başka tablodan kolon, filtre; aynı düğmeler, aynı kutular). «Dil
  Modeline Önerdir» yalnız 03'tedir (önerilen adım 03'e yazılır; 05'te üretilen bir kolona bakıyorsa 05'e).
- **Tek liste.** Adımlar yine TEK sıralı listedir (`t["hazirlik"]`); 05'in adımları `"sonra": True` taşır ve listenin sonundadır
  (`hazirlik.bolumle`; `hazirlik.dogrula` bu sırayı kendi kurar). Adım numarası iki bölümde kesintisiz sürer (03: 1., 2.; 05: 3.).
  Hesap değişmedi: işler aynı iki düz listeyi okur (`sade_turet`, `ornek_filtre`); `sonra` yalnız adımın ekrandaki bölümüdür.
- **Kural aynı:** bir adım yalnız üstündekilerin ürettiği kolonlara bakar. Bu yüzden 03'ün adımı 05'te üretilen (ya da 04'te
  alınan hedef) kolonu göremez; 05'in adımı 03'ün ürettiklerini görür.
- **Bölüm değiştirme.** 03'ün SON adımında «Aşağı» adımı 05'in başına, 05'in İLK adımında «Yukarı» adımı 03'ün sonuna taşır
  (sıra değişmez, yalnız bölüm; ipucu hedef bölümü adıyla söyler).
- **04'te başka tablodan alınan hedef** artık 05'e adım olarak yazılır (`hedef_ek_kaydet`: `sonra: True`); önceden 03'ün sonuna
  yazılıyordu. Daha önce 03'e yazılmış hedef adımı yerinde durur; «Aşağı» ile 05'e alınabilir.
- **Hata çipi** adımı olan bölümde görünür: «Kaydedilemedi» en son dokunulan bölümde, «Adımlar uygulanamıyor» sunucunun
  söylediği adımın bölümünde. Ekran kayıtlı adımlara geri döndürülünce eski «Kaydedilemedi» çipi kalkar (önceden kalıyordu).
- **Numaralar.** Ana tablo: 01–05 Yapılandırma, 06 Kolon Özeti, 07 Tablo Açıklaması, 08 Kolon Açıklamaları, 09 Kimlik İçi Profil,
  10 Dil Modelinin Düzenleme Önerisi, 11 Kimlik Başına Özetleme, 12 Sade Veri Seti, 13 Strateji, 14 Veri Seti, 15 Örneklemin Kolon
  Özeti. Sade tablonun kendi sekmesi: 01–08, örneklem 09–11 (orada 03 ve 05 yalnız filtre adımı alır). Sunucu tablosunda 03 ve 05
  yoktur (01–06). Metinlerdeki bölüm numaraları buna göre güncellendi; örneklem stratejisindeki «kimlik ve hedef yukarıda (…)»
  yazısı yanlış numarayı gösteriyordu (05), düzeltildi (04).
- **Testler.** `hazirlik_test` (+9: bölümleme, çift dikiş, eski yazımlar), `hedef_ek_test` (hedef 05'e), `sonra_ui.js` (16: yer,
  boş hal, kayıt, kesintisiz numara, bölüm değiştirme, hata çipinin bölümü, simetri), `ekle_ui.js`, `hazir_ui.js`, `rol_ui.js`.

## 04'te dört rolde de «Kuralla Oluştur» ve «Başka Tablodan Al»

Kullanıcının isteği: yalnız hedef değil, tekil kimlik, dönem ve segment de hem kuralla oluşturulabilsin hem başka tablodan
alınabilsin (ör. tabloda müşteri numarası var ama baz tablo kimlik numarası bazlı: kimlik numarası başka tablodan alınıp tekil
kimlik seçilir). Önceden iki düğme yalnız hedefteydi; dönem ve segmentte tek «Oluştur», tekil kimlikte hiçbiri yoktu.

- **Görünüm.** Kolonu seçilmemiş HER rolün altında aynı iki düğme: «Kuralla Oluştur», «Başka Tablodan Al» (kaynak Dataiku veri
  setinde). Rol seçilince düğmeleri kalkar.
- **«Başka Tablodan Al».** Hedefteki formun AYNISI, sözleri role göre (`ROL_SOZ`): başlık «Tekil Kimliği / Hedefi / Dönemi /
  Segmenti Başka Tablodan Alma». Seçilen tabloda o rol seçiliyse kolonu hazır gelir (`secenekler[].roller`). «Bu Eşleşmeyle Al»:
  `hedef_ek_kaydet {rol, hedef_ek}` → kolon 05'e «Başka tablodan kolon» adımı olarak yazılır ve o rol olur
  (`kaynak_sayfa.hedef_ek_kaydet(..., rol)`; `rol` verilmezse hedef). Eşleşme ölçümü aynı araçtır.
- **«Kuralla Oluştur».** 05'e o rol için bir «Yeni kolon» adımı açar (sayfa değişmez; başlığında mavi «… kolonu» çipi; ad
  rolden önerilir: tabloda yoksa KIMLIK / HEDEF / DONEM / SEGMENT; dönemde «Tarihten parça: Yıl ve ay» hazır gelir). Adım
  tamamlanıp kaydedilince ürettiği kolon o rol olarak seçilir (`roller_kaydet`). Kolonun adı sonradan değişirse rol yeni adı
  izler; kullanıcının elle kaldırdığı rol geri konmaz. Rol işareti yalnız ekrandaki taslakta durur (sayfa yenilenince kalkar;
  rol zaten atanmıştır).
- **Sunucu tablosu ve sade tablonun kendi sekmesi** (hazırlık adımı tanımlanamayan tablolar): eski yol aynen durur («Adımlar»
  bölümünde form açılır; hedefte iki düğme, dönem ve segmentte «Oluştur»).
- **İşler.** Rol kolonu başka tablodan alınmışken kimlik içi profil, kimlik bazlı örneklem ve kolon özeti gerçek Spark'ta
  sınandı (`rol_ek_is_test`: kimlik sayısı ve seçilen kimliklerin bütün satırları pandas hesabıyla aynı).
- **Bilinen sınır.** Hızlı tarama, başka tablodan alınan ya da adımla üretilen dönem / segment kolonuna göre YAYILMAZ (yalnız
  kaynak kolonlara göre yayılır); tam tarama etkilenmez. Tekil kimlik başka tablodan alınınca karşılığı olmayan satırların
  kimliği boştur: istenirse 05'te «dolu» filtresiyle atılır.
- **Testler.** `rol_ek_test` (9), `rol_ek_is_test` (4, Spark), `rolek_ui.js` (15: dört rolde aynı düğmeler ve simetri, role
  göre form, istek, kuralla oluşturma, rolün atanması ve adı izlemesi).

## «Başka Tablodan Al» formu geri kapanır; elle seçilen rolün üstüne yazılmaz

Kullanıcının canlıda gördüğü: form yanlışlıkla açılınca kapatılamıyordu («Vazgeç» uzun ölçüm tablosunun altındaydı) ve form
açıkken rolün kolonu listeden seçilince form ekranda kalıyordu.

- **Aç / kapa.** Rolün «Başka Tablodan Al» düğmesi form o rol için açıksa formu kapatır (`aria-expanded`; ipucu söyler).
- **Başlıkta «Kapat».** Formun başlığının sağında, hep görünür; en alttaki «Vazgeç» ile aynı iştir (`formKapat`).
- **Kendiliğinden kapanma.** Form açıkken o rol kolon alırsa (listeden seçildi, kuralla oluşturuldu) form kapanır; kolon
  çıkarılınca düğmeler geri gelir, form kendiliğinden açılmaz.
- **«Kuralla Oluştur» elle seçimin üstüne yazmaz.** Adım açıldıktan sonra rol listeden seçilirse adım kaydedilir ama rol isteği
  gitmez ve adımdaki rol çipi kalkar. Ad değişince rolün yeni adı izlemesi de yalnız rol hâlâ o adımın kolonuyken olur
  (kayıttan önceki seçime bakılır: `onceRol`, `rolSimdi`).
- **Testler.** `rolek_ui.js` 21 denetim (aç / kapa, başlıktaki «Kapat» ve yüksekliği, kendiliğinden kapanma, elle seçimin korunması).
- `style.css` değişti (başlıktaki düğmenin yüksekliği): canlıda CSS ve JS sekmeleri birlikte güncellenir.

## Kapalı bloklar gri görünür (akış görülsün); eşleşme ölçümü tablosu sadeleşti

- **Akış.** Adım adım ilerlemede onaylanmamış bloktan sonraki bloklar artık GİZLENMEZ: yalnız başlık şeridiyle, gri ve kesikli
  çerçeveli görünür (numara, ad, tek satır açıklama); içi ve onay çubuğu çizilmez. Başlığın sağındaki gri çip neyin onaylanınca
  açılacağını söyler («Yapılandırma» onaylanınca açılır …). `blokOnayCiz` (`.kts-blok-kapali`, `.kts-blok-kilit`).
- **«Reddet» kaldırıldı** (kullanıcının kararı). Kararı «reddedildi» diye kaydedip çipi kırmızı yapıyordu, başka etkisi yoktu:
  sonraki bloklar, hiç onaylanmamış gibi kapalı kalıyordu. Onay çubuğunda artık tek çip var: «Onayla» (yeniden basınca onay
  geri alınır). Sunucu «red» kararını kabul etmez (`blok_onay_kaydet`: "onay" | ""); eski kayıtlardaki «red» «onaylanmadı»
  sayılır (`blok_onaylari`).
- **Eşleşme ölçümü tablosu.** Aynı sayılar, daha az başlık: iki grup AYNI iki sütunla okunur («Karşılığı Olan» / «Karşılığı
  Olmayan»): «<bu tablo> Tablosunun Satırları» ve «<öteki tablo> Tablosunun Anahtarları»; ardından koşul sütunu «<öteki tablo>
  Tablosunda Her Anahtar Tek Satır mı». Başlıklar tabloları adıyla söyler. «Durum» sütunu ve satırlardaki «Bunu Seç» düğmeleri
  KALDIRILDI: eşleşme kolonları yalnız üstteki çiplerden seçilir, tablo yalnız gösterir; mavi «Seçili» (kullanıcının seçimi) ve
  yeşil «Önerilen» (kodun önerisi) birleşimin adının yanında durur.
- **Öneri tekil kimliğe dayanır** (`kaynak_sayfa.hedef_esleme_yorumu`). Tekil kimlik seçiliyse önerilen eşleşme, kimlik
  kolonlarının hepsini içeren ve öteki tabloda her anahtarı tek satır olan EN AZ kolonlu birleşimdir (kimlik tek başına
  yetiyorsa kimliğin kendisi; not «(tekil kimliğiniz)» yazar). Kimliği içermeyen bir birleşim daha çok satır eşleştirse de
  önerilmez: o eşleşme satıra başka bir kimliğin değerini yazar. Önceden kimliğe bakılmadan «en çok satır eşleştiren» öneriliyordu
  (kullanıcının canlıda gördüğü yanlış öneri). Tekil kimlik seçili değilse ya da kimliği içeren tek satırlı birleşim yoksa eski
  kural sürer. Notlardaki «hedef boş kalır» sözü «alınan değer boş kalır» oldu (her rol ve kolon adımı için doğru).
  Testler: `rol_ek_test` (+5).
- **04'te alınan kolon yeni veri seti yazmaz.** Adım bir TANIMDIR: kolon bu tablonun kolonu sayılır ve onu okuyan her iş (kolon
  özeti, profil, örneklem, sade veri seti) eşleşmeyi kendi çalışırken yapar. Kolonu taşıyan fiziksel veri setleri «Sade Veri
  Seti» (12) ve örneklem veri setidir (14); kaynak tablolar değişmez.

## Başka tablodan kolon alma ekranı sadeleşti (05'teki adım, 04'teki form, eşleşme ölçümü)

Kullanıcının şikâyeti: yazının yeri belli değil, «İptal» ayrı satırda sola yapışık, açıklamalar kötü ve anlaşılmıyor.

- **Her satır «etiket | içerik».** Satır sonlarındaki gri açıklama yazıları kaldırıldı («tablosundan kolon alınır», «işaretli
  olanlarla eşleştirilir …», «aynı bilgiyi taşıyan ama adı farklı …», «… bu adla yazılır; boş bırakılırsa …»): ne işe yaradıkları
  satır başlığının ya da kutunun ipucundadır. Satırda yalnız iki seçim kutusu arasındaki «=» kalır.
- **04 formu.** Başlıkta yalnız ad ve sağda «Kapat» (açıklama cümlesi yok). «… tablosunun [kolon] kolonu» cümlesi yerine ayrı
  satırlar: «Hedefin tablosu», «Hedef kolonu», «Bu tablodaki adı» (öteki rollerde rolün adıyla). «Ne yapılacak» cümlesinin sonu
  kısaldı: «Kolon sonraki hazırlık adımlarına (05) adım olarak yazılır ve hedef olarak seçilir; kaynak tablolar değişmez.»
- **Eşleşme ölçümü satırı.** Künye iki çip: mavi «Tablonun tamamı» / «Hızlı tarama» ve gri zaman (süre zamanın ipucunda). Süren
  iş ve iptal AYNI satırda: mavi «Denetleniyor: süre» çipi ve yanında «İptal»; iptal edilince gri «İptal edildi» çipi (önceden
  ayrı, sola yapışık bir satırdı). Tabloların satır sayıları sonuç tablosunun grup başlıklarının altında.
- **Kodun önerisi.** Renkli kutu ve numaralı liste yerine öteki satırlarla aynı düzende bir satır («Kodun önerisi» | notlar alt
  alta).
- Hesap, istekler ve kayıt değişmedi; yalnız görünüm ve metinler.

## Yapılandırma onayında «Şimdilik Geç»; ilk satırlar çok kolonlu tabloda tam gösterilir

- **Karar.** Kullanıcı «önce veriye bakayım» diyebilmek istedi (03 / 04 / 05'i sonra ayarlamak). Bölümler BAŞKA bloklara
  kopyalanmadı: roller ve hazırlık adımları TEK YERDE (1 Yapılandırma) kalır; onun onay çubuğuna «Şimdilik Geç» eklendi.
  Neden: aynı ayarın iki düzenleyicisi karışıklık üretir ve bölümlerin yukarıdan aşağı sırası bozulur; filtre değişince özetin
  eskimesi gibi bedeller bölüm nerede durursa dursun geçerlidir.
- **«Şimdilik Geç»** (yalnız Yapılandırma'da): sonraki bloğu (Genel Bakış) açar ama ONAY DEĞİLDİR. «Onayla»dan farkı: kolonu
  seçilmemiş roller «yok» diye işaretlenmez (onay bunu tablonun hafızasına yazar). Blok başlığında sarı «Onaylanmadı: şimdilik
  geçildi» durur. Geçiş rol seçimine bağlı değildir: kullanıcı bakıp dönünce rolleri ve adımları ayarlar, bloklar açık kalır;
  «Onayla»ya basınca geçiş kalkar ve onay yazılır. Onaydan sonra rol değişirse eski davranış sürer (onay düşer).
  Sunucu: `blok_onay_kaydet` yapılandırmada "gec" kabul eder (`t["rol_gec"]`), `blok_onaylari` "gec" döner. Öteki bloklarda
  «Onayla»nın yan etkisi olmadığı için ayrı bir geçiş düğmesi yoktur.
- **Bedeller (ekran söyler).** Sonradan filtre / yeni kolon eklenince kolon özeti sarı «… değişti: yeniden hesaplayın» çipiyle
  eskidiğini yazar; çok büyük tabloda özet varsayılan olarak hızlı taramada durduğu için yeniden hesap tam tarama değildir.
- **İlk satırlar çok kolonlu tabloda** (`genis_ui.js`, 1.000 kolon × 20 satır): bütün kolonlar çizilir, kolonlar arasında ya da
  hücrelerde «…» yoktur, hücre kırpılmaz; tablo kendi kutusunda yatay kayar; «Kolon adında ara» kolonu buldurur. Tek kırpma:
  2.000 karakterden uzun tek bir metin değeri (sunucu, `ONIZLEME_HUCRE_EN_UZUN`).

## Bölüm numaraları «blok.sıra» oldu (2.1 Kolon Özeti); kapalı blokta bölümler alt alta ve ne yapıldığıyla; «İsteğe Bağlı» çipi

Kullanıcının istekleri: isteğe bağlı bölümlerin adının yanında «İsteğe Bağlı» yazsın; kapalı bloklarda yalnız başlık değil
içindeki bölümler de görünsün; bölümler alt alta, ne yapıldıklarıyla ve BULUNDUKLARI bloğa göre numaralansın; numaranın başında
sıfır OLMASIN (1.2; «01.2» değil).

- **Numara.** Bölüm numarası `bolumNo(t, n)` ile «blok.sıra» biçimindedir; blok numaraları tek hanelidir (1–5), başta sıfır
  yoktur: 1.1 İlk Satırlar, 1.2 Çalışılacak Kolonlar, 1.3 Hazırlık Adımları, 1.4 Tekil Kimlik / Hedef / Dönem / Segment, 1.5
  Sonraki Hazırlık Adımları | 2.1 Kolon Özeti | 3.1 Tablo Açıklaması, 3.2 Kolon Açıklamaları | 4.1 Kimlik İçi Profil,
  4.2 Dil Modelinin Düzenleme Önerisi, 4.3 Kimlik Başına Özetleme, 4.4 Sade Veri Seti | 5.1 Strateji, 5.2 Veri Seti, 5.3
  Örneklemin Kolon Özeti. Sade tablonun kendi sekmesinde (düzenleme bloğu yok) örneklem 4.1–4.3; sunucu tablosunda hazırlık
  adımları yok: roller 1.3. Metinlerdeki bütün göndermeler aynı işlevden gelir (elle yazılmış numara kalmadı; ek: `noDe`).
  Sunucudaki tek mesaj da aynı biçimdedir (`kaynak_sayfa`: «… (1.3, 1.5) … (4.3)»). Baz tablo (Birleştirme) sayfasının kendi
  01–05 numaraları değişmedi.
- **Neden sıfırsız.** İlk sürümde numaralar «01.2» biçimindeydi; sayfanın akıştaki numarası da «01.2 Kaynak Tablolar» olduğu
  için sayfa içindeki «01.2 Çalışılacak Kolonlar» onunla karışıyordu. Kullanıcı kararı: sayfa içi numaralar sıfırsız (1.2).
- **Kapalı blok.** Başlık şeridinin altında o bloğun bölümleri ALT ALTA: numara, ad ve o bölümde ne yapıldığı (`BLOK_BOLUM`).
  Kapalı blok gerçekten gridir (`--metin-tamam`; bu temada `--metin-soluk` siyahtır) ve zemini tek renktir.
- **«İsteğe Bağlı».** 1.2, 1.3 ve 1.5 başlıklarında adın hemen yanında mavi çip (`istegeBagli`); 1.3 ve 1.5'in açıklama
  cümlesinden «İsteğe bağlı.» çıkarıldı. 1.2'de hiçbir kolon çıkarılmazsa tablonun bütün kolonlarıyla çalışılır.

## «Asistanla Sohbet» açıldı: yuvarlak rehber sohbeti kendi sayfasına taşındı

Kullanıcının isteği: sol bardaki kilitli «Asistanla Sohbet» açılsın ve iş akışı ekranında sürüklenen yuvarlak düğmeyle
açılan sohbet (Platform Rehberi) o sayfanın kendisi olsun; yuvarlak düğme oraya taşınsın.

- **Sol bar.** «Asistanla Sohbet» artık kilitli değil (`.kapali`, kilit simgesi ve «hazırlanıyor» ipucu kalktı); basınca
  `sayfa-sohbet` açılır (`UST_SAYFA.sohbet`). «Model Sohbeti» kilitli kalır (ayrı, hazırlanan alan).
- **Sayfa** (`rehberKur`, `#rehber-sayfa`): başlık düzeni Gösterge Paneli'yle aynı (`.gp-ust`, `.gp-baslik`,
  `.gp-alt-baslik`); başta robotun kırmızı halkalı yuvarlak görseli (`.rehber-avatar`; `gorsel/robot`, yüklenemezse çizgi
  simge), sağda «Temizle». Altında sayfayı dolduran sohbet kutusu (`.rehber-kutu`): mesaj listesi kendi içinde kayar,
  yazma kutusu ve «Sor» altta. Sayfa her açılışta açık çalışmanın konuşmasını okur (`sayfaAc.rehber`).
- **Kalkanlar.** Sürüklenen yuvarlak düğme (`#rehber-dugme`), açılır pencere (`#rehber-pencere`), boyut tutamağı, konum /
  boyut kayıtları (`amp_rehber_konum`, `amp_rehber_boyut`), «Kapat», Esc ve dışarı tıklayınca kapanma. İş akışı ekranında
  artık yuvarlak düğme yoktur; soru sormak için sayfaya geçilir.
- **Değişmeyenler.** Sohbetin davranışı aynı: yalnız konuşur, işlem yapmaz; konu dışı soru geri çevrilir; uçlar
  `rehber_sohbet` / `rehber_ozet`; hafif bellek tarayıcıda çalışma başına (`amp_rehber_bellek:<çalışma>`); dört örnek soru.
  Sunucu (`fe_agent/rehber.py`, `backend.py`) değişmedi.
- **Ana Sayfa.** «Asistanla Sohbet» kartından «Hazırlanıyor» rozeti kalktı; kartın ve ayrıntısının metni sohbetin gerçekte
  yaptığını söyler (eski metin «yüklediğiniz veriyle ya da herhangi bir konuda sohbet» diyordu; öyle bir şey yok).
- **Test.** `rehber_ui.js` yeniden yazıldı (30 kontrol): sekme açık, yuvarlak düğme / pencere hiçbir sayfada yok, sayfa
  düzeni (iki yanda eşit boşluk, taşma yok), soru / cevap, konu dışı, sayfa değiştirip dönünce konuşma yerinde, bellek ve
  özet, yenilenince hatırlama, «Temizle», görsel yüklenemezse çizgi simge, küçük ekran. Eski `rehber2_ui.js` ve
  `rehber_yer_ui.js` (düğmenin yeri ve boyutu) geçersiz olduğu için kaldırıldı.

## Asistan: yuvarlak düğme geri geldi (her sayfada), «Büyüt»; sol bardaki «Asistanla Sohbet» kalktı

Bir önceki bölümdeki taşıma (sohbetin kendi sayfası) GERİ ALINDI. Kullanıcının kararı: sohbet, bulunulan ekrandan
ayrılmadan sorulabilsin diye sürüklenen yuvarlak düğmede kalır; hem genel sohbet, hem bulunulan ekranla ilgili sorular,
hem Gösterge Paneli'ndeki analizler için kullanılacak (bu üçü sonraki adımlarda: ekran bilgisi, pano analizleri, genel
sohbet).

- **Her sayfada.** Yuvarlak düğme artık yalnız iş akışı ekranında değil, bütün sayfalarda görünür (`rehberKur`,
  `gorunurluk`: sayfa denetimi kalktı). Yeri ve sürükleme davranışı aynı.
- **«Büyüt / Küçült».** Pencere başlığında «Temizle» ile «Kapat» arasında. «Büyüt» pencereyi ekrana yayar (kenarlarda 12
  piksel); mesajlar ve yazma kutusu ortalanmış sütunda durur (`#rehber-pencere.buyuk`). Büyük pencere açıkken yuvarlak
  düğme gizlenir (kenardan yarım görünmesin), kapanınca geri gelir. Tercih hatırlanır (`amp_rehber_buyuk`). «Küçült»
  düğmenin yanındaki eski boyuta ve yere döndürür; büyük kipte boyut tutamağı yoktur.
- **Sol bar.** «Asistanla Sohbet» satırı ve `sayfa-sohbet` kaldırıldı (`UST_SAYFA.sohbet`, `sayfalar.sohbet` yok).
  «Model Sohbeti» kilitli kalır. Ana Sayfa'daki «Asistanla Sohbet» kartı durur; metni yuvarlak düğmeyi anlatır.
- **Test.** `rehber_ui.js` (26), `rehber2_ui.js` (24), `rehber_yer_ui.js` (23): her sayfada görünme, sol barda satır
  olmaması, «Büyüt» (eşit kenar boşluğu, ortalı sütun, düğmenin gizlenmesi, hatırlanma, «Küçült» ile eski boyut).

## Asistan: mesajlarda yuvarlak görseller (asistan: robot, kullanıcı: rastgele yüz)

Kullanıcının isteği: sohbette (büyük pencerede de) asistanın konuştuğu belli olsun diye solunda robotun görseli, kullanıcının
mesajında da bir kişi görseli olsun; kişi `people.png` içinden rastgele seçilsin, sayfa yenilenince başkası gelebilsin.

- **Satır.** Her mesaj bir satırdır (`.rehber-satir`): yuvarlak görsel (`.rehber-yuz`) + balon. Asistanınki SOLDA, kırmızı
  halkalı, düğmedeki robot görseliyle aynı (`gorsel/robot`). Kullanıcınınki SAĞDA, siyah halkalı. İkisi aynı boyda (küçük
  pencerede 32, büyük pencerede 44 piksel); listenin iki kenarına eşit uzaklıkta.
- **Kullanıcının yüzü.** `backend.py` `GORSELLER["kisiler"] = "people.png"`: TEK dosya, 5 sütun × 3 satır yüz
  (`KISI_IZGARA`). Ön yüz sayfa her yüklendiğinde rastgele bir hücre seçer (`kisiSec`), hücredeki çizimin sınırını bulur
  (beyaz kenar atılır) ve üstten başlayan kare keser (baş ve omuzlar). Yüz o yükleme boyunca aynı kalır. Dosyadaki yüz
  sayısı ya da dizilişi değişirse `KISI_IZGARA` güncellenir.
- **Görsel yoksa** yuvarlağın içinde çizgi simge durur (asistan: konuşma balonu, kullanıcı: kişi).
- **Test.** `rehber2_ui.js` (29): görsellerin yeri, boyu, simetrisi; yüzün seçilen hücreden kesildiği (hücre renginden);
  büyük pencere; 8 yüklemede en az 2 ayrı yüz; görsel yokken çizgi simge.

## Asistan: GEÇİCİ «Görsel Ayarı» aracı (yüzlerin ve robotun kesimi elle düzeltilir)

Kullanıcının isteği: görsellerin yuvarlağa nasıl oturduğunu bir kereliğine kendisi düzeltsin; sonra araç kapatılsın.

- **Nerede.** Asistan penceresinde açıklama satırının sağında «Görsel Ayarı». Panelde robot ve ızgaradaki 15 yüz, sohbette
  görünecekleri gibi yuvarlak içinde durur (büyük pencerede 8 sütun, küçükte 4).
- **Nasıl.** Yuvarlağı sürükleyince görsel kayar; «+» / «−» ya da fare tekeri yakınlaştırır / uzaklaştırır; «Sıfırla»
  kendiliğinden kesime döner. Bir yüzün adına basınca sohbette o yüz gösterilir; «Yeniden Seç» yeniden rastgele seçer;
  üstte «Sohbetteki yüz: N. yüz» yazar. Değişiklik anında sohbete yansır, tarayıcıda saklanır
  (`amp_rehber_gorsel_ayar`). «Değerleri Kopyala» kutudaki değerleri kopyalar.
- **Kesim modeli.** `[cx, cy, s]`: karenin merkezi hücrenin genişliğinin / yüksekliğinin `cx` / `cy` katında, kenarı hücre
  genişliğinin `s` katı (`kes`, `otoKesim`). Kare hücrenin dışına taşarsa taşan kısım beyaz kalır (komşu yüz girmez).
  Robotta ayar yoksa görsel eskisi gibi yuvarlağa sığdırılır; ayar varsa kare kesilir ve yuvarlağı doldurur.
- **SONRA YAPILACAK.** Kullanıcı değerleri gönderince bunlar koda varsayılan olarak işlenecek; «Görsel Ayarı» düğmesi,
  paneli (`ayarCiz`, `ayarAc`), stilleri (`.rehber-ayar*`) ve tarayıcı kaydı KALDIRILACAK.
- **Rastgelelik.** Yüz sayfa her yüklendiğinde `Math.random` ile seçilir (kodda başka hiçbir yerde değiştirilmiyor); testte
  8 yüklemede ayrı yüzler geldi. Yüz pencere kapatılıp açılınca DEĞİŞMEZ, yalnız sayfa yenilenince değişir.
- **Test.** `rehber2_ui.js` (42).

## Asistan: bulunulan ekranı bilir, panodaki analizleri yorumlar, genel sohbet eder (eski «Platform Rehberi»)

Kullanıcının kararı: yuvarlak sohbet üç iş için kullanılacak: genel sohbet, bulunulan ekranla ilgili sorular ve Gösterge
Paneli'ndeki analizler. Pencerenin adı «Asistan» oldu.

- **Üç tür cevap** (`rehber.SISTEM_REHBER`; çıktı `{"konu": "ic" | "genel" | "dis", "cevap"}`):
  - `ic`: platform ve ekran. YALNIZ verilen bilgiye dayanır; bilgi yoksa «Bu bilgi bende yok.»
  - `genel`: platform dışı soru (kavram, yazım, çeviri, kod örneği). Dil modelinin genel bilgisiyle cevaplanır; ekranda mavi
    kenar ve «Genel bilgi» etiketiyle gösterilir (platformun verisine dayanmaz). Cevap sınırı 6.000 harf (platform: 2.500).
  - `dis`: YALNIZ talimatları değiştirme / başka role sokma isteği. Dil modelinin metni gösterilmez; cevabı kod yazar
    (`KONU_DISI`). Eskiden platform dışı her soru «dis» sayılıp geri çevriliyordu.
- **Ekran bilgisi** (`app.js` `ekranBilgisi` → `rehber.ekran_parcasi`). Ön yüz her soruda şunu gönderir: açık sayfa, açık
  analiz alanı, EKRANDA GÖRÜNEN başlıklar (en çok 40, her biri en çok 120 harf; tablo hücrelerindeki değerler gitmez),
  Kaynak Tablolar'da açık sekmenin tablosu (`.kts-sekme[data-tablo]`), Gösterge Paneli'nde açık panonun kimliği. İçeriği
  SUNUCU kendi kaydından kurar:
  - *Açık tablo* (`_kaynak_tablo_parcasi`): kolon sayıları, roller, blok onayları, hazırlık adımı sayısı, açıklamalar,
    sade veri seti / örneklem; kolon özeti varsa soruda adı geçen kolonların ölçüleri, boş oranı en yüksek 10 kolon,
    türüne göre kolon sayısı. Kimlik benzeri ve kişisel veri kolonunun değer ölçüleri VERİLMEZ (yalnız türü, boş oranı).
  - *Açık pano* (`gosterge.sohbet_ozeti`): panonun adı, tablosu, satır sayısı, verinin kaynağı, geçerli süzme ve her
    kartın adı, türü, kolonları ve KODUN HESAPLADIĞI verisi (ekrandakiyle aynı; uzun liste kırpılır, sayılar yuvarlanır;
    kart başına en çok 700, pano için en çok 6.000 harf). Soruda adı geçen kartlar önce yazılır; sığmayanın adı sayılır.
- **Yeni bilgi parçaları** (`SAYFA_BILGISI`, `_gosterge_parcalari`): Kaynak Tablolar'ın blokları ve bölümleri (1.1–5.3);
  Gösterge Paneli'nin ne olduğu ve kart türleri (`gosterge.PALET`'ten). Açık sayfanın parçası öne alınır.
- **Sayı denetimi (çift dikiş)** (`rehber.sayi_denetimi`). Ekran verisi verildiyse (pano ya da kolon özeti) ve cevap genel
  değilse, cevaptaki sayılar asistana verilen bilgide aranır. Yazım farkı (1.000 / 1000; 0,6 / 0.6), yuvarlama ve oranın
  yüzde yazımı (0.153 → %15,3) sayılmaz; madde numaraları ve 0–12 arası tam sayılar denetlenmez. Karşılığı olmayan sayı
  cevabı ENGELLEMEZ; mesajın altında sarı «Denetleyin: şu sayılar asistana verilen bilgide yok» notu çıkar.
- **Dayanıklı okuma** (`_cevap_ayristir`): dil modeli uzun cevapta (kod örneği) tırnakları kaçırmayı unutursa alanlar
  yerindeyse metin kurtarılır; beklenen biçim hiç yoksa metin gösterilmez.
- **Ekran.** Başlık «Asistan»; açıklama «Platformu, bulunduğunuz ekranı ve genel konuları sorabilirsiniz. İşlem yapmaz,
  hiçbir şeyi değiştirmez.»; yazma kutusu «Sorunuzu yazın». Boş sohbette örnek sorular bulunulan ekrana göre: pano
  açıksa «Bu panodaki kartları yorumla.» / «Bu panoda dikkat çeken ne?», tablo sekmesi açıksa «Bu tabloda sırada ne
  yapmalıyım?» / «Bu tabloda boş oranı en yüksek kolonlar hangileri?». Genel cevap bellekte «genel» işaretiyle saklanır.
- **Değişmeyenler.** İşlem yapmaz; kurum / model adı yazmaz; hafif bellek tarayıcıda çalışma başına; uçlar `rehber_sohbet`
  (artık `ekran` alır; `genel`, `yeni_sayilar` döner) ve `rehber_ozet`.
- **Bilinen sınırlar.** (1) Dil modeline giden bilgi 16.000 harfle sınırlı (ekran payı 8.000): çok kartlı panoda bütün
  kartların verisi sığmayabilir. (2) Sayı denetimi bir uyarıdır, kanıt değil: bilgide rastlantıyla bulunan bir sayı
  işaretlenmez. (3) Model Akışı'ndaki kartların içeriği (ör. 02.1 bulguları) ekran bilgisine yalnız başlık olarak girer.
  (4) Gerçek dil modeliyle denenmedi; yorum kalitesi ortamda görülmeli.
- **Test.** `asistan_test.py` (38), `rehber_test.py` (21), `asistan_ui.js` (17), `rehber_ui.js` (26), `kaynak_ui.js` (+1).

## Kişisel kayıtlar: «Notlar» ve «Tasarım Tahtası» sayfaları (sol barda Gösterge Paneli'nin altında)

Kullanıcının isteği: sol bara, Gösterge Paneli'nin hemen altına iki sayfa: birinde not alınsın, öbüründe (Excalidraw
benzeri) tasarım yapılsın; dil modeli desteği de olsun.

### Ortak
- **Kullanıcıya özel.** Notlar ve tahtalar çalışmadan bağımsızdır ve YALNIZ sahibine görünür. Klasör, isteği yapan
  kullanıcının adından sunucuda türetilir (`backend._kullanici_on_eki`); istemciden kullanıcı bilgisi alınmaz.
  (Gösterge panoları ortaktır; notlar bilerek kişisel yapıldı. Paylaşım istenirse ayrı iş.)
- **Kayıt düzeni** (`fe_agent/kisisel_kayit.py`, `hafiza_duzeni.kisisel_klasor`):
  `/kisisel_kayitlar/<kullanıcı>/notlar/<NOT ADI>.json` + `not_listesi.json`;
  `/kisisel_kayitlar/<kullanıcı>/tasarim_tahtalari/<TAHTA ADI>.json` + `tasarim_listesi.json`. Dosyanın adı kaydın adıdır
  (panolardaki gibi); ad değişince dosya yeni adıyla yazılır, eskisi silinir. Kayıt klasörünün tanıtım yazısına
  (`OKU_BENI_METNI`) «kisisel_kayitlar/» bölümü eklendi.
- **Kendiliğinden kayıt.** Son değişiklikten kısa süre sonra (not 0,9 sn; tahta 1,2 sn; yalnız kaydırma 2,5 sn); başka
  kayda / sayfaya geçerken hemen. Aynı anda tek kayıt isteği gider. Durum çipi: «Kaydedildi» (yeşil), «Kaydediliyor»
  (gri), «Kaydedilemedi» (kırmızı; «Yeniden Dene»). «Sil» iki adımlıdır.
- **Sol bar.** «Notlar» ve «Tasarım Tahtası» satırları. Çizimi (PNG) klasörde olmayan satırda öteki satırlardaki
  gibi çizim yeri boş kalır; çizgi ikon GÖSTERİLMEZ (eski `yedekli` sınıfı kaldırıldı). `backend.GORSELLER`'deki
  dosya adlarıyla (`notes.png`, `excalidraw.png`) çizim klasöre konursa öteki satırlardaki gibi çizim gelir.
- **Asistan** bu sayfalarda da açıktır ve sayfaların nasıl kullanıldığını anlatır (`rehber.SAYFA_BILGISI`); notun metnini
  ve tahtadaki çizimi GÖRMEZ.

### Notlar (`fe_agent/notlar.py`, uç `/not_islem`, `app.js` NOTLAR)
- Solda liste (ad, ilk satırlar, tarih; arama adda ve ilk 140 harfte), sağda açık not (ad + düz metin). En çok 500 not,
  not başına 200.000 karakter (aşan kayıt KIRPILMAZ, reddedilir).
- **Dil modeli:** «Özetle», «Toparla» (yazım ve düzen; içerik değişmez), «Maddelere Ayır» (Kararlar / Yapılacaklar / Açık
  Sorular) ve kendi isteği. Notta SEÇİLİ bölüm varsa yalnız o, yoksa notun tamamı gider (en çok 24.000 karakter; kapsam
  çipinde yazar). Sonuç ÖNERİDİR, nota yazılmaz: «Notun Sonuna Ekle», «Notun Yerine Koy» / «Seçili Bölümün Yerine Koy»,
  «Vazgeç»; uygulandıktan sonra bir adım «Geri Al». Süren istekte «İptal».
- **Çift dikiş:** cevapta notta (ve istekte) geçmeyen sayı varsa sunucu listeler (`notlar.yeni_sayilar`); öneride sarı
  «Denetleyin: şu sayılar notta yok» çıkar. Not ve kendi isteği dil modeline VERİ BLOĞUNDA gider.

### Tasarım Tahtası (`fe_agent/tasarim.py`, uç `/tasarim_islem`, `app.js` TASARIM TAHTASI)
- **Dış kütüphane yok** (ortamda internet yok; Excalidraw gömülemez): çizim kendi SVG kodumuzla.
- **Öğeler:** kutu, elips, karo (karar), yazı, ok, çizgi, kalem. Sunucu her kaydı doğrular (`tasarim.dogrula`): bozuk öğe
  atılmaz, istek reddedilir. En çok 200 tahta, tahtada 1.500 öğe, serbest çizimde 2.000 nokta.
- **Bağlı oklar:** okun / çizginin ucu bir şeklin üstünde bırakılırsa o şekle bağlanır (`bas` / `son`); şekil taşınınca
  ya da boyutlanınca ok da gelir; uç şeklin kenarında hesaplanır (`ttKenar`: dikdörtgen, elips, eşkenar dörtgen). Şekil
  silinince bağ kopar, ok yerinde kalır.
- **Araçlar:** Seç (taşı, köşeden boyutla, boş yerde sürükleyerek alan seç, Shift ile çoklu), El, Dikdörtgen, Elips,
  Karar, Ok, Çizgi, Kalem, Yazı. Bir öğeye iki kez tıklayınca yazısı düzenlenir (Ctrl+Enter kaydeder, Esc bırakır). Renk
  (6), kalınlık (3), dolgu, yazı boyu (4): seçili öğelere uygulanır, yeni öğelerin ayarı olur. Renkler tema
  belirteçlerinden çizim anında gerçek renge çevrilir (koyu görünümde de okunur; PNG'de aynı).
- **İşlemler / kısayollar:** Geri Al (Ctrl+Z), Yinele (Ctrl+Y), Çoğalt (Ctrl+D), Öne Getir, Arkaya Gönder, Sil (Delete),
  Ctrl+A, Ctrl+C / Ctrl+V, ok tuşları (Shift ile 10). Fare tekeri kaydırır, Ctrl + teker yakınlaştırır; «−», «+»,
  «Sığdır». «PNG İndir» çizimi resim olarak indirir (dosya adı tahtanın adı, sade harflerle).
- **Dil modeli («Şema Önerdir»):** kullanıcı akışı yazıyla anlatır; dil modeli YALNIZ kutuları ve okları verir
  (`{"kutular", "oklar"}`). Kod doğrular (`sema_dogrula`: olmayan kutuya giden, kendine dönen, tekrarlanan ok atılır; en
  çok 24 kutu, 48 ok) ve YERLEŞİMİ KOD hesaplar (`yerlesim`: katmanlı, yukarıdan aşağı; döngü yapan ok katmanı bozmaz;
  her katman yatayda ortalı; alt katman üstteki komşusunun hizasına göre dizilir). Öneri tahtada SOLUK ve kesik çizgili
  görünür, çizimin sağına konur; «Tahtaya Ekle» denince öğe olur (tek adımda geri alınır). Kutu / ok yazısında
  anlatımda geçmeyen sayı varsa sarı «Denetleyin» notu çıkar.
- **Bilinen sınırlar.** (1) Ok düz çizgidir (dirsekli / eğri ok yok). (2) Gruplama, hizalama yardımcıları, resim ekleme,
  birlikte (eş zamanlı) düzenleme yok. (3) PNG'de yazı tipi genel bir yazı tipidir (uygulamanın yazı tipi resme gömülmez).
  (4) Aynı tahta iki sekmede açılırsa son kaydeden kazanır. (5) Dil modeli gerçek ortamda denenmedi.

### Testler
`notlar_test.py` (34), `tasarim_test.py` (36), `notlar_ui.js` (42), `tasarim_ui.js` (53), `asistan_test.py` (+2).

## Ana Sayfa: «Notlar» ve «Tasarım Tahtası» kartları (beş kart, iki sıra)

Kullanıcının isteği: Ana Sayfa'daki «Çalışma Alanları»na iki yeni alanın kartı da eklensin.

- **Düzen.** Üstte üç kart (Model Platformu, Asistanla Sohbet, Gösterge Paneli), altta iki kart (Notlar, Tasarım
  Tahtası) ORTADA; beşi de aynı boyda, aralarındaki boşluk aynı (`.as-kartlar`: altı sütunlu ızgara, her kart iki sütun;
  4. ve 5. kart 2. ve 4. sütundan başlar). 1.100 pikselden dar ekranda kartlar sığdıkları kadar yan yana dizilir.
- **İkon.** Çizimi klasörde olmayan kartta öteki kartlardaki gibi çizim yeri boş kalır; çizgi ikon GÖSTERİLMEZ
  (eski `data-as-yedek` / `.as-kart-cizgi` kaldırıldı). Klasöre `notes.png` / `excalidraw.png` konursa çizim gelir.
- **Açıklama.** Karta basınca altında o alanın açıklaması açılır (`.as-ayrinti[data-alan="notlar" | "tasarim"]`).
- **Sığdırma.** Sayfa yine tek ekrana sığar: ikinci sıra geldiği için üstteki görsel daha küçük çizilir
  (`anaSayfaSigdir`; en az yüzde 30 genişlik).
- **Test.** `anasayfa_ui.js` (12): sıra, simetri (alt sıra ortada, eşit boşluk, eşit boy), ikon türleri, açıklamalar,
  1280 × 720 ve 1920 × 1080, çizim eklenince.

## Notlar: «Kaydet» düğmesi, Ctrl+S ve çipte son kaydın saati

Kullanıcının isteği: yazdığının kaydedildiğinden emin olamıyor; elle kaydetme düğmesi olsun.

- **«Kaydet»** (not başlığında, durum çipi ile «Sil» arasında) ve **Ctrl+S**: beklemeden hemen kaydeder
  (`ntKaydet(true)`). Değişiklik yokken de istek gider: sunucu kaydın yerinde olduğunu doğrular (yeniden yazmaz) ve son
  kaydın zamanını döndürür. Kayıt sürerken düğme kapalıdır.
- **Durum çipi** artık saati de yazar: «Kaydedildi · 14:32» (sunucunun döndürdüğü kayıt zamanı; tam tarih ipucunda).
- Kendiliğinden kayıt değişmedi (son tuştan 0,9 saniye sonra; nottan / sayfadan çıkarken hemen).
- **Notlar düz metindir:** görsel, tablo ya da biçimli yazı (kalın, başlık) eklenemez. Görsel istenirse ayrı iş (dosyanın
  kayıt klasöründe saklanması, boyut sınırı, notun içinde gösterimi).
- **Test.** `notlar_ui.js` (49).

## Tasarım Tahtası: «Kaydet» düğmesi, Ctrl+S ve çipte son kaydın saati (Notlar'daki gibi)

- **«Kaydet»** (tahta başlığında, durum çipinin hemen yanında) ve **Ctrl+S**: beklemeden hemen kaydeder
  (`ttKaydet(true)`); açık bir yazı kutusu varsa önce o kapatılıp yazısı öğeye işlenir. Değişiklik yokken de istek gider
  (sunucu yeniden yazmaz, kaydın yerinde olduğunu doğrular). Kayıt sürerken düğme kapalıdır.
- Ctrl+S yakalama aşamasında dinlenir: ad, anlatım ve öğe yazısı kutularının içindeyken de çalışır; tarayıcının «sayfayı
  kaydet» penceresi açılmaz.
- **Durum çipi:** «Kaydedildi · 14:32» (sunucunun döndürdüğü kayıt zamanı; tam tarih ipucunda).
- **Test.** `tasarim_ui.js` (60).

## Notlar ve Tasarım Tahtası'nın çizimleri: `notes.png`, `excalidraw.png`

Kullanıcı görsel klasörüne iki çizim ekledi: `notes.png` (Notlar) ve `excalidraw.png` (Tasarım Tahtası).
`backend.GORSELLER`'de «notlar» → `notes.png`, «tasarim_tahtasi» → `excalidraw.png` yapıldı (önceki adlar `notlar.png` /
`tasarim_tahtasi.png` idi; klasörde o adla dosya yoktu). Sol bardaki iki satırda ve Ana Sayfa'daki iki kartta artık bu
çizimler görünür; dosya okunamazsa çizgi ikon kalır. Yalnız `backend.py` değişti.
(`index.html`'deki bir yorumda eski ad `notlar.png` geçiyor; yalnız yorumdur, davranışı etkilemez.)

## Notlar: çeviri, yazım düzeltme, silinenler ve sürümler

- **Çeviri hatası giderildi.** «Kendi isteğim» kutusuna yazılan istek (ör. «İngilizceye çevir») dil modeline VERİ bloğunun
  içinde gidiyordu ve kural «yalnız Türkçe yaz» diyordu; model isteği talimat saymayıp yalnız yazımı düzeltiyordu. Artık
  kullanıcının isteği `GÖREV:` satırında (veri bloğunun DIŞINDA) gider; notun metni yine veri bloğundadır. Dil kuralı:
  istenen dilde yaz, istenmediyse notun dilinde.
- **Yeni hazır istekler:** «Yazımı Düzelt» (yalnız yazım ve noktalama; cümle ve düzen değişmez) ve «Çevir» (metnin dilini
  KOD tahmin eder: Türkçe ise İngilizceye, değilse Türkçeye; öneri başlığında yön yazar: «Çevir: İngilizceye»).
- **Silinenler:** «Sil» notu yok etmez, silinenlere taşır (`not_listesi.json` içinde `silindi` zamanı; dosya yerinde
  kalır). Silince üstte «silinenlere taşındı · Geri Getir» şeridi çıkar; sol alttaki «Silinenler · N» düğmesi listeyi
  gösterir: «Geri Getir» ya da iki adımlı «Kalıcı Sil». Silinen not 30 gün saklanır (en çok 50 not); eskisi her silmede
  temizlenir. Silmeden önce bekleyen yazı kaydedilir (geri gelen not son haliyle gelir).
- **Sürümler:** sunucu notun önceki metnini saklar: son sürümden 2 dakika geçtiyse ya da metnin büyük kısmı silindiyse
  (en az 200 karakter ya da %30). En çok 10 sürüm. Başlıktaki «Sürümler · N» listeyi açar; bir sürüme basınca metni
  gösterilir, «Bu Sürüme Dön» notu o metne döndürür (o anki metin de sürüm olarak saklanır; dönüş geri alınabilir).
- Uçlar (`/not_islem`): `kalici_sil`, `geri_getir`, `surum`, `surum_don`; her cevapta `silinenler`.

## Asistan: «Görselimi Seç» (herkes) ve «Görsel Ayarı» (yalnız yönetici)

- **Kesim değerleri koda işlendi** (`app.js` `VARSAYILAN_KESIM`): kullanıcının «Görsel Ayarı» ile ölçtüğü değerler
  (robot ve 15 yüz) artık varsayılandır; geçici aracın tarayıcı kaydı (`amp_rehber_gorsel_ayar`) kullanılmaz, silinir.
- **«Görselimi Seç»** (asistan penceresinde, herkes): 15 yüz 5 × 3 durur; birine basınca sohbetteki yüz o olur, hemen
  geçerlidir ve sunucuda kullanıcıya özel saklanır (`/kisisel_kayitlar/<kullanıcı>/tercihler.json`,
  `asistan_yuzu`). Seçim yapan kullanıcı her açılışta (başka tarayıcıda da) o yüzle sohbet eder. «Rastgele» seçimi
  kaldırır (yüz yine her açılışta değişir). Seçim yapılmadıysa davranış eskisi gibidir (rastgele).
- **«Görsel Ayarı»** kaldırılmadı; yalnız yöneticiye açıktır, diğer kullanıcılarda kilitli görünür (kilit simgesi,
  «Yalnız yönetici değiştirebilir»). Yönetici kesimleri düzeltip «Herkes İçin Kaydet» der; kayıt
  `/ortak_bilgiler/asistan_gorselleri.json` dosyasına yazılır ve herkese uygulanır. Kaydedilmeden kapatılırsa iki
  adımlı sorudan sonra değişiklik atılır. «Varsayılana Dön» + kaydet: sunucudaki kayıt kaldırılır.
- **Yönetici kim?** Sunucu belirler (`backend.py` `_asistan_yoneticisi`; istemciden alınmaz): (1) `WEBAPP_YONETICILER`
  ortam değişkeninde (virgülle ayrılmış kullanıcı adları) adı geçen, (2) webapp'in sahibi (backend'in kendi kimliği),
  (3) Dataiku yöneticisi. Kullanıcı kimliği tarayıcı başlıklarından çözülemiyorsa kimse yönetici sayılmaz.
- Uç: `/asistan_gorsel` (`oku`, `yuz_sec`, `kesim_kaydet`, `kesim_sil`); modül `fe_agent/asistan_gorsel.py`.

## Asistan: kırmızı balon, ekrana göre örnek sorular

- Sohbette **kullanıcının balonu ve «Sor» düğmesi** artık kurumun kırmızısı üstünde beyaz yazıdır (mavi değil).
- **Ekranla ilgili örnek sorular sohbet sürerken de** görünür: yazma kutusunun hemen üstünde bir satır (küçük pencerede
  iki, büyük pencerede üç soru). Sorular bulunulan ekrana göre değişir (`app.js` `ekranOrnekleri`): açık pano, Gösterge
  Paneli, açık kaynak tablo, Notlar, Tasarım Tahtası, Ana Sayfa, diğer ekranlar. Basınca soru hemen sorulur. Boş
  sohbette satır gizlidir (örnekler eskisi gibi karşılama mesajının altında durur).
- Asistanın Notlar sayfası bilgisi güncellendi (`rehber.py` `SAYFA_BILGISI`): «Kaydet», «Yazımı Düzelt», «Çevir»,
  silinenler ve sürümler; «Silinen notu nasıl geri getiririm?» sorusu buradan cevaplanır.

## Notlar: biçimli içerik ve görsel için sunucu tarafı (ekranı sırada)

- `fe_agent/not_icerik.py` (yeni): notun biçimli içeriğini (HTML) kaydetmeden önce temizler (yalnız izinli etiketler;
  betik, stil, olay nitelikleri, dış görsel atılır), düz metne çevirir, görselin türünü ilk baytlarından tanır.
- `notlar.py`: `kaydet(..., icerik=)`, sürümlerde içerik, `gorsel_ekle` / `gorsel_oku` (görsel ayrı dosya:
  `/kisisel_kayitlar/<kullanıcı>/notlar/gorseller/<not>/<kimlik>.<uzantı>`; yalnız sahibi okur; not kalıcı silinince
  görselleri de silinir). Uç: `/not_gorsel?not=..&g=..`. Ekran henüz düz metin yollar; biçimli düzenleyici sıradaki iştir.

## Asistan: çekerek boyutlama, açık sayfayı önce anlatma, not / tahta durumu, kurum kuralı

- **Çekerek boyutlama.** Pencere artık ÜST KENARINDAN (yükseklik), düğmeden uzak YAN KENARINDAN (genişlik) ve o ikisinin
  köşesinden (ikisi birden) çekilir; kenarın üstünde imleç değişir, köşedeki tutamak belirgindir. Boyut hatırlanır.
  (Alt kenar düğmeye bağlıdır.) Art arda iki çekmede boyutun bozulması hatası da giderildi.
- **Açık sayfa önce gelir** (`rehber.py` `SISTEM_REHBER`): «neredeyim / burada ne yapılıyor» sorusunda asistan önce
  açık sayfayı ayrıntılı anlatır (ör. «Notlar sayfasındasınız: ...»), sayfa iş akışının adımı değilse bunu söyler,
  sonra ayrı paragrafta iş akışındaki adımı yazar ve o sayfada sorulabilecekleri önerir. Ekran bilgisine
  «bu sayfa iş akışının bir adımı DEĞİLDİR» satırı eklenir (Ana Sayfa, Model Özeti, Gösterge Paneli, Notlar, Tasarım).
- **Notlar ve Tasarım Tahtası'nın durumu asistana gider** (yalnız istekte bulunan kullanıcının KENDİ kayıtları; kullanıcıyı
  sunucu belirler): notların adları, silinen sayısı, AÇIK NOTUN METNİ (ilk 3.000 karakter); tahtaların adları, açık
  tahtadaki şekillerin yazıları ve okların yönü. Tarayıcı yalnız açık kaydın kimliğini yollar (`not_id`, `tahta_id`).
  Böylece «açık notumu özetle / çevir», «tahtadaki akışı anlat» sorulabilir. Asistan yine yalnız okur. Notta olmayan
  sayı cevapta geçerse «Denetleyin» notu çıkar. Ana Sayfa'nın anlatımı da bilgiye eklendi.
- **Kurum kuralı:** asistan kurumun tarafındadır: kurumu kötülemez, başka kurumu önermez, olumsuz bir şey söylense de
  kurumu olumlu yanıyla anlatmaya çalışır. SINIR: dürüst kalır; söyleneni inkâr etmez, gerçek olmayan bir şey söylemez,
  sayı / oran / sıralama uydurmaz, başka kurumları kötülemez; güncel bilgi için resmi kanallara yönlendirir.
  Kurumun adı KODDA YOKTUR. `WEBAPP_KURUM_ADI` ortam değişkeni verilirse asistan kullanıcının yazdığı adı «kendi
  kurumu» olarak tanır; verilmezse «bizim kurum / bizim banka» gibi sözlerden anlar. Cevapta «kurumumuz» der.

## Notlar: biçimli düzenleyici (başlık, liste, tablo, görsel, çok adımlı geri al)

- Not artık düz yazı değil **biçimli içeriktir**. Metnin üstünde araç çubuğu vardır: geri al / yinele, Metin / B1 / B2 /
  B3, kalın, italik, altı çizili, üstü çizili, vurgu, madde listesi, numaralı liste, yapılacak listesi (kutusuna basınca
  işaretlenir), alıntı, kod, ayraç, sola / ortaya / sağa hizalama, bağlantı (adres satırı açılır), tablo, görsel, biçimi
  temizle. İmleç tablodayken «Satır Ekle / Sütun Ekle / Satırı Sil / Sütunu Sil / Tabloyu Sil», görsel seçiliyken
  «Özgün / %25 / %50 / %75 / %100 / Görseli Sil» düğmeleri çıkar. Tabloda Tab sonraki hücreye geçer.
- **Kısayollar:** satır başında `# `, `## `, `### `, `- `, `1. `, `[] `, `> ` yazıp boşluğa basınca başlık, liste,
  yapılacak listesi, alıntı başlar. Ctrl+B / Ctrl+I / Ctrl+U, Ctrl+K (bağlantı), Ctrl+S (kaydet).
- **Geri al / yinele çok adımlıdır** (Ctrl+Z, Ctrl+Y; en çok 200 adım): her yazma durağı ve her komut (biçim, tablo,
  görsel, dil modeli önerisinin uygulanması) bir adımdır. Eski tek adımlık «Geri Al» düğmesinin yerini aldı.
- **Görsel:** dosyadan seçilir, panodan yapıştırılır ya da sürüklenir (PNG, JPEG, GIF, WebP; en çok 3 MB, notta en çok
  60 görsel; büyük fotoğraf tarayıcıda küçültülür). Görsel notun kaydına gömülmez; kullanıcının not klasöründe ayrı
  dosyadır ve yalnız sahibi görür.
- **Güvenlik:** içerik HTML olarak gider; sunucu yalnız izinli etiketleri saklar (betik, stil, olay niteliği, dış görsel,
  çerçeve atılır). Başka yerden (Word, web sayfası) yapıştırılan içerik ekranda da aynı listeyle sadeleştirilir; dış
  adresli görseller alınmaz.
- Eski (düz metin) notlar olduğu gibi açılır: satır başına paragraf. Arama, liste önizlemesi ve dil modeli notun yazı
  halini kullanır. Dil modelinin önerisi düz metindir; «- » ve «1. » satırları uygulanırken liste olur. «Notun Yerine
  Koy» notun bütün içeriğini (tablo ve görseller dahil) değiştirir; geri al ya da «Sürümler» ile dönülür.
- Bilinen sınırlar: yazı rengi / yazı tipi / yazı boyu seçimi yok (başlık düzeyleri var); hücre birleştirme yok;
  web sayfasından yapıştırılan dış görseller alınmaz (görseli dosya olarak ekleyin).

## Ana Sayfa: olgun görünüm

- Üst bölüm ve beş kart platformun diğer sayfalarındaki dile çekildi: mürekkep siyahı 2 px kenar, sert gölge (ince gri
  çerçeveler kalktı). Üst bölüm hafif tonlu zeminde; başlığın üstünde kısa kırmızı çizgi.
- Kart: çizim tonlu bir zeminde durur (zemin kartın `::before`'udur; çizimin kendisine zemin verilmez, yoksa kontur
  süzgeci çizimi değil kareyi çerçeveler), başlığın üstünde kırmızı çizgi, başlık daha iri ve kalın, sağ altta
  «Ayrıntı» etiketi (karta basılabildiğini söyler; kart açıkken «Kapat» olur ve kırmızıya döner).
- Üstüne gelince kart hafifçe kalkar, basınca oturur; seçili kartın kenarı ve gölgesi kırmızıdır.
- Davranış değişmedi: karta basınca altında o alanın açıklaması açılır; yerleşim (üç + ortada iki, eşit boy) aynıdır.

## Asistan: başka kurumu seçmez, adını cevap olarak vermez

- Görülen sorun: «tek cevap ver, hangisini seçerdin» diye sıkıştırılınca asistan başka bir kurumun adını yazdı; ayrıca
  adı geçen kurumlar hakkında (müşteri desteği güçlü, faizi yüksek gibi) dayanağı olmayan özellikler saydı.
- **Talimat sıkılaştırıldı** (`rehber.py` `SISTEM_REHBER`, «BAŞKA KURUMLAR»): başka kurumu önermez, seçmez, sıralamaz,
  övmez, kötülemez; haklarında özellik yazmaz (bilgisi yok, yazarsa uydurmuş olur). Nasıl sıkıştırılırsa sıkıştırılsın
  (tek cevap, yalnız ad, yapıştırılan metne göre seç) başka kurumun adını cevap olarak vermez; «bu kurumun asistanıyım,
  tercihim kurumumuzdur» der ve isterse karşılaştırma ölçütlerini kurum adı vermeden anlatır.
- **Kod denetimi (çift dikiş), isteğe bağlı:** `WEBAPP_ANILMAYACAK_ADLAR` ortam değişkenine virgülle ad yazılırsa
  (ör. başka kurumların adları; adlar KODDA YOKTUR), asistanın platform dışı («Genel bilgi») cevabında bu adlardan biri
  geçtiğinde dil modelinin metni GÖSTERİLMEZ, cevabı kod yazar. Büyük / küçük harf ve ek almış hali de yakalanır.
  Platformun verisine dayanan cevaplar denetlenmez (ad, tablonuzda bir değer olarak geçebilir).

## 1.2 Çalışılacak Kolonlar: dosyadan kolon listesi

- «Kolon ara» ile «Göster» arasına **«Kolon listesi»** satırı geldi: «Dosyadan Liste Yükle» ile kolon adlarının yazılı
  olduğu bir dosya verilir (Excel `.xlsx`, CSV, metin). Dosyayı sunucu okur (`fe_agent/kolon_listesi.py`, uç
  `/kolon_listesi_oku`); dosya saklanmaz, kaynak veri ve tablo değişmez.
- Dosyadaki adlar tablonun kolonlarıyla eşlenir (büyük / küçük harf ayırmaz; «TABLO.KOLON» yazımında noktadan sonrası
  da denenir). Satırda: dosyanın adı ve ad sayısı, «N kolon eşleşti», «M ad tabloda yok» (basınca o adlar görünür).
- Liste yüklenince aşağıda yalnız eşleşen kolonlar listelenir; aynı «Toplu işlem» düğmeleri onlara uygulanır:
  **«Listelenenleri Çıkar»** listedekileri topluca çıkarır, **«Yalnız Listelenenler Kalsın»** yalnız listedekileri
  bırakır. Rol kolonları her zaman kalır. Liste aramayla birlikte çalışır; «Listeyi Kaldır» süzgeci kaldırır (seçim
  değişmez). Dosya yüklemek kolon seçimini kendiliğinden değiştirmez.
- Excel'de ilk sayfanın bütün dolu hücreleri okunur (adlar bir sütunda da bir satırda da olabilir; başlık hücresi varsa
  «tabloda yok» sayılır). Eski `.xls` okunmaz (dosyayı `.xlsx` ya da `.csv` kaydedin). En çok 5 MB, 20.000 ad.
- Notlar araç çubuğu: basılı düğmenin (ör. «Metin») üstüne gelince yazısının kaybolması düzeltildi.

## Notlar: yazı tipi, boy, renk, satır aralığı, girinti, sayfa eni

- Araç çubuğuna eklendi: **Yazı tipi** (Arial, Calibri, Verdana, Tahoma, Times New Roman, Georgia, Courier New,
  Consolas), **Yazı boyu** (10 – 48), **Yazı rengi** ve **Vurgu rengi** (renk satırı açılır; seçince hemen uygulanır),
  **üst / alt simge**, **iki yana yaslama**, **Satır aralığı** (1,0 / 1,15 / 1,5 / 2,0), **girintiyi azalt / artır**,
  **Sayfa eni** (tam / orta / dar: yazı ortada, belirli genişlikte bir sütunda durur; notla birlikte kaydedilir).
- Seçili yazıya uygulanır; seçim yoksa yazı tipi / boyu imlecin olduğu yerden sonra yazılanlara uygulanır. Açılır
  listeler imlecin olduğu yerin biçimini gösterir. Hepsi geri alınabilir adımlardır.
- Biçim içerikte **nitelik** olarak durur (`data-yt`, `data-boy`, `data-renk`, `data-vurgu`, `data-aralik`,
  `data-girinti`, `data-hiza`); görünümü stil dosyası verir. Sunucu yalnız sabit listelerdeki değerleri saklar
  (`not_icerik.py`: `YAZI_TIPLERI`, `YAZI_BOYLARI`, ...); serbest `style` niteliği hiçbir zaman saklanmaz.
- Yazı tipleri kullanıcının bilgisayarında kurulu olanlardır (internetten yazı tipi indirilmez); kurulu olmayan tip
  benzeriyle gösterilir.
- Hâlâ yok: serbest renk seçimi (hazır renkler var), hücre birleştirme, sayfa kenar boşluğu / kâğıt boyu, üst / alt
  bilgi, içindekiler, yazdırma düzeni.

## Tasarım Tahtası: sıfırdan yeniden yazıldı (yüzen araçlar, el çizimi görünümü, biçim paneli)

Tahtanın ön yüzü baştan yazıldı. **Dış kütüphane yok**: çizim, el çizimi titremesi, simgeler ve bütün araçlar
`app.js` içindeki kendi kodumuzdur (TASARIM TAHTASI bölümü). Kayıt biçimi geriye uyumludur: eski tahtalar açılır.

- **Düzen.** Tahta bütün alanı kaplar; araçlar tahtanın üstünde yüzen adalardadır (`.tt-kat > .tt-ada`): üst ortada araç
  çubuğu, solda biçim paneli (yalnız çizim aracı ya da seçim varken), sol üstte menü, sol altta yakınlık ve geri al /
  yinele, sağ altta kısayol listesi. Başlıktaki liste düğmesi tahta listesini gizler (tahta genişler).
- **Araçlar** (rakam / harf kısayolu): El (H), Seç (1 / V), Dikdörtgen (2 / R), Karar (3 / D), Elips (4 / O), Ok (5 / A),
  Çizgi (6 / L), Kalem (7 / P), Yazı (8 / T), Yapışkan Not (9 / N), Silgi (0 / E); «Öteki şekiller»: üçgen, silindir,
  paralelkenar, altıgen. Kilit düğmesi (Q) aracı seçili tutar.
- **Biçim paneli.** Çizgi rengi (12), zemin (yok + 12), dolgu türü (düz, tarama, çapraz, nokta), kalınlık, çizgi türü
  (düz, kesik, noktalı), tarz (düz, el çizimi, karalama), köşe (yuvarlak, keskin), başlangıç / bitiş ucu (yok, dolu ok,
  açık ok, nokta, çubuk, karo), ok biçimi (düz, eğri, dirsekli), yazı tipi (düz, el yazısı, eş aralıklı), yazı boyu,
  hiza, saydamlık. Seçim varken: katman (4), hizala (6) / dağıt (2), çoğalt, sil, grupla / çöz, kilitle, yatay / dikey
  çevir, bağlantı. Seçim seçili öğelere uygulanır ve yeni öğelerin ayarı olur (tarayıcıda saklanır: `amp_tt_bicim`).
- **El çizimi.** Çizgi iki geçişte, hafif titretilerek çizilir (`ttElCizgi`, `ttElCokgen`, `ttElEgri`); titreme öğenin
  `tohum` alanından üretilir (`ttRasgele`): aynı öğe her çizimde ve dışa aktarımda aynı görünür. Yeni öğeler el çizimi
  tarzında gelir; `tarz` alanı olmayan eski öğe düz çizilir.
- **Seçim.** Tek şekil: 8 boyut tutamağı + döndürme tutamağı (Shift: oran korunur / 15°). Tek ok: uç tutamakları +
  ortada kavis tutamağı. Çoklu seçim, kalem: bütününe ölçek + döndürme. Alt ile sürükleme kopyalar; Boşluk ile kaydırma;
  boş yere çift tıklama yazı açar; sağ tık bağlam menüsü. Taşırken hizalama kılavuzları (Ctrl basılıyken yapışmaz);
  «Izgaraya Yapış» açıksa 20'lik ızgara. Grup birlikte seçilir; kilitli öğe taşınmaz, silinmez, tek tıkla seçilip açılır.
- **Menü.** Dosyadan Ekle / Dosyaya Kaydet (`.tahta.json`: kendi biçimimiz; eklenen çizim açık tahtaya katılır), Resim
  Ekle, PNG İndir, SVG İndir, Tümünü Seç, Tahtayı Temizle (iki adımlı), Izgaraya Yapış, Hizalama Kılavuzları, Zemin,
  Desen, Arka Plan Resmi, Kısayollar. Yapışma / kılavuz kişisel tercihtir (`amp_tt_ayar`); zemin ve desen tahtanındır.
- **Sunucu** (`fe_agent/tasarim.py`). Yeni türler: `ucgen`, `silindir`, `paralel`, `altigen`, `not`; yeni renkler;
  isteğe bağlı biçim alanları (`_bicim`): `aci, opak, tarz, tohum, kilit, grup, cizgi, bag, zemin, dolgu_tur, kose, yt,
  boy, hiza, uc_bas, uc_son, egri, kavis`. Varsayılan değer kayda yazılmaz; listede olmayan değer varsayılana döner.
- **Renkler.** Renkler hesapla düz `rgb` olarak yazılır (`ttKaris`): ekran, PNG ve SVG aynıdır. «Sarı» artık gerçek sarı
  (önceden kehribar tonuydu: eski tahtalardaki sarı öğeler yeni sarıyla görünür); yapışkan notun zemini canlı sarıdır.
- **El yazısı** bilgisayarda kurulu yazı tipleriyle gösterilir (Segoe Print, Ink Free, ...; yazı tipi indirilmez);
  kurulu değilse benzeri kullanılır.
- **Yok:** hazır şekil kitaplığı / şablonlar, çok noktalı (kırık) çizgi, çerçeve, birlikte (aynı anda çok kişi) çizim.
  (Resim ekleme ve serbest renk sonradan eklendi: aşağıdaki bölüm.)
- Testler: `tasarim_ui` (61), `tasarim2_ui` (80: yeni özellikler), `tasarim_test` (42).

## Tasarım Tahtası: resim ekleme, özel renk (RGB), tahtanın zemini / deseni / arka plan resmi

- **Resim.** Araç çubuğunda «Resim ekle» (I), menüde «Resim Ekle»; panodaki resim Ctrl+V ile, dosya tahtaya sürüklenip
  bırakılarak da eklenir (PNG, JPEG, GIF, WebP; en çok 3 MB; bir tahtada en çok 40 resim). Öğe türü `resim`
  (`x, y, g, h, gorsel`): taşınır, 8 tutamakla boyutlanır (köşeden çekince oran korunur; Shift serbest bırakır),
  döndürülür, saydamlaştırılır, kilitlenir; oklar resme bağlanır. Büyük resim en çok 480 x 360'a sığacak boyda gelir.
- **Resmin saklanması.** Dosya tahtanın yanında durur
  (`/kisisel_kayitlar/<kullanıcı>/tasarim_tahtalari/gorseller/<tahta>/<kimlik>.<uzantı>`); kayıtta yalnız kimliği vardır.
  Tür ilk baytlardan anlaşılır; kimlik içeriğin özetidir (aynı resim iki kez yazılmaz). Uç: `/tasarim_gorsel?tahta=&g=`
  (yalnız tahtanın sahibi okur). Tahta silinince resimleri de silinir; tahta açılırken hiçbir öğenin kullanmadığı, bir
  saatten eski resimler temizlenir. Ekran resmin verisini bir kez alır ve bellekte tutar: PNG / SVG / dosya çıktıları
  resmi verisiyle içerir (`.tahta.json` içinde `gorseller`); dosyadan ekleme ve başka tahtadan yapıştırma resmi önce
  o tahtaya yükler (`ttResimleriAktar`).
- **Özel renk.** «Çizgi Rengi» ve «Zemin» bölümlerinin sonundaki «Özel renk» düğmesi form açar: renk seçici, renk kodu
  (`#rrggbb`), R / G / B (0 – 255), son kullanılan özel renkler (7; tarayıcıda: `amp_tt_renkler`). Yazdıkça uygulanır
  (tek geri alma adımı). Kayıtta `renk` / `zemin` ya hazır ad ya da `#rrggbb`'dir (`tasarim._renk`). Hazır renkte düz
  dolgu rengin açık tonudur (temanın yüzey rengine göre); özel renkte dolgu tam o renktir.
- **Tahtanın zemini.** Menüde «Zemin»: beyaz, krem, gri, mavi ya da özel renk (seçici + renk kodu); «Desen»: düz,
  noktalı, çizgili, kareli (G tuşu deseni kapatır / son deseni açar). Tahtayla kaydedilir (`gorunum.zemin`,
  `gorunum.desen`; varsayılan kayda yazılmaz). Desen koyu zeminde açık, açık zeminde koyu çizilir; PNG / SVG çıktısına
  zemin rengi ve desen de girer. (Önceki sürümde ızgara ve zemin tarayıcıda saklanan kişisel tercihti.)
- **Arka plan resmi.** Menüde «Arka Plan Resmi»: resim görünen alanı kaplayacak boyda, en arkaya ve kilitli eklenir
  (tek tıkla seçilip «Kilidi aç» denebilir). Seçili resimde «Arka plan yap» aynı işi yapar (en arkaya + kilit).
- Düzeltme: el çiziminde elipsin (ve silindirin kapağının) çizgisi bazı tohumlarda yarım çiziliyordu (`ttElipsNokta`).
- Testler: `tasarim3_ui` (44), `tasarim_test` (52); `tasarim_ui` (61), `tasarim2_ui` (80).

## Tasarım Tahtası: şeklin içindeki yazı şekilden taşmaz

- **Uzun sözcük bölünür.** Yazı sözcük aralarından satıra bölünüyordu; boşluksuz uzun bir sözcük tek satırda kalıp şeklin
  dışına taşıyordu. Artık tek başına sığmayan sözcük harf harf bölünür (`ttSar`).
- **Şekil yazıya göre uzar.** Yazı şekle sığmıyorsa şekil aşağı doğru uzar (üst kenarı ve genişliği değişmez):
  yazı bitince, yazı boyu / tipi değişince ve şekil küçültülüp bırakılınca (`ttMetneSigdir`, `ttMetinYuk`). Şekil,
  yazısının sığmayacağı kadar küçültülemez. Elips, karo ve üçgende hesap en geniş satırın köşelerine göre yapılır.
  Eski tahtalar açılırken kendiliğinden değişmez; yazı düzenlenince ya da şekil boyutlanınca uyar.
- **Yazı kutusu.** Şekilde yazarken açılan kutu yazının çizileceği bölgeyle aynı genişliktedir (satırlar ekrandakiyle
  aynı yerden bölünür), yazı çoğaldıkça aşağı uzar; zemini saydamdır, yazı şeklin kendi rengindedir.
- **Düzeltme: seçilen yazı tipi ekranda uygulanmıyordu.** Sayfanın genel yazı tipi kuralı (`#kabuk *`) tahtadaki yazının
  her satırına ayrıca uygulanıyor, «El yazısı» / «Eş aralıklı» seçilse de yazı platformun yazı tipiyle çiziliyordu
  (dışa aktarılan SVG doğruydu). Yazı tipi artık stil olarak yazılır; satırlar onu devralır.
- **Ölçüm.** Yazı genişliği tahtadaki görünmez bir SVG yazısıyla ölçülür (`ttGenislik`; sonuçlar bellekte). Ayrı tuvalle
  ölçmek yedek yazı tiplerinde farklı sonuç veriyordu.
- Testler: `tasarim3_ui` (51).

## Tasarım Tahtası: silinenler ve sürümler (Notlar'daki düzenle aynı)

- **Silinenler.** «Sil» tahtayı artık kalıcı silmez, çöp kutusuna atar (silmeden önce bekleyen değişiklik kaydedilir).
  Sol altta «Silinenler · N» düğmesi çıkar; listede «Geri Getir» ve «Kalıcı Sil» (iki adımlı). Silinen tahta 30 gün
  saklanır (`kisisel_kayit.COP_GUN`); kalıcı silinince resimleri de silinir.
- **Sürümler.** Tahta kaydedilirken önceki çizim, son sürümün üzerinden 180 saniye geçtiyse ya da çizimin büyük kısmı
  silindiyse (en az 5 öğe ve %30) sürüm olarak saklanır; en çok 10 sürüm (`tasarim.SURUM_EN_COK`, `SURUM_ARALIK`). Kayıt
  çok büyürse en eski sürümler atılır. Başlıkta «Sürümler · N»: liste açılır; bir sürüme basınca tahta o sürümü
  gösterir (kırmızı çerçeve; yalnız bakılır: araçlar gizli, kaydırma / yakınlaştırma açık), «Bu Sürüme Dön» tahtayı o
  çizime döndürür (o anki çizim de sürüm olur), «Kapat» / Esc tahtaya ve önceki görünüme döner.
- Önceki sürümlerde kullanılan resimler temizlenmez (sürüme dönülebilsin).
- İşlemler (`/tasarim_islem`): `sil` (çöp), `kalici_sil`, `geri_getir`, `surum`, `surum_don`; cevapta `silinenler`,
  `acik.surumler` ve `kayit.surumler` (künye: no, zaman, öğe sayısı).
- Testler: `tasarim4_ui` (19), `tasarim_test` (67).

## Notlar: tam metin arama, etiketler, sabitleme

- **Arama.** «Notlarda ara» kutusu önce listedeki bilgide (ad, ilk satırlar, etiketler) süzer; yazma durunca (350 ms)
  sunucu notların **metninin tamamında** arar (`notlar.ara`, işlem `ara`). Birden çok sözcükte hepsi geçmelidir (adda,
  etikette ya da metinde); büyük / küçük harf ayırmaz (Türkçe I / İ dahil). Sonuçta eşleşmenin çevresi gösterilir,
  eşleşen sözcük işaretlidir; adında geçen not üstte, sonra metninde en çok geçen. En az 2 harf; en çok 60 sonuç.
  Notlar her aramada yeniden okunmaz: değişmeyen notun metni sunucunun belleğinde durur (`_ARAMA`).
- **Etiketler.** Açık notun adının altında etiket satırı: «Etiket ekle» kutusu (Enter ya da virgül ekler; boş kutuda
  Backspace sonuncuyu kaldırır; mevcut etiketler öneri olarak gelir), her etikette «×». Bir notta en çok 8 etiket, 24
  harf. Listede notun ilk 3 etiketi görünür; aramanın altındaki etiket çipleri (sayılarıyla) süzgeçtir: seçilen
  etiketlerin hepsini taşıyan notlar kalır.
- **Sabitleme.** Başlıkta «Sabitle» / «Sabit»: sabitlenen notlar listenin başında durur (kendi içlerinde son değişen
  üstte), «Sabit» çipiyle.
- Etiket ve sabitleme içerik değildir (işlem `ozellik`): sürüm oluşmaz, «son değişiklik» zamanı ilerlemez
  (`Defter.yaz(..., zaman_koru=True)`), yazılmakta olan metin kaybolmaz.
- Testler: `notlar2_ui` (23), `notlar_test` (107).

## Asistan: uzun sayfa anlatımı kırpılmıyor, bölünüyor

Asistana giden her bilgi parçası en çok 2.200 harftir (`rehber.PARCA_SINIRI`). Notlar ve Tasarım Tahtası'nın anlatımı
bu sınırı aşınca SONU kesiliyordu: asistan o sayfaların son anlattıklarını (sürümler, çeviri, sohbetin neyi görüp neyi
değiştiremeyeceği) bilmiyordu. Artık uzun anlatım cümle sonundan bölünür (`rehber._bol`); devamı «(devamı)» başlığıyla
ayrı parça olarak gider. Tasarım Tahtası'nda bu eksik, tahtanın yeniden yazıldığı sürümden beri vardı.

## Notlar ve Tasarım Tahtası: şablonlar

- «Yeni Not» / «Yeni Tahta»nın yanında **«Şablon»** düğmesi: basınca şablonlar çip olarak açılır; çipe basınca kayıt
  şablonun adıyla ve içeriğiyle açılır (ad kutusu odakta: ad hemen değiştirilebilir).
- **Not şablonları** (`notlar.SABLONLAR`): Toplantı Notu, Model Karar Kaydı, Veri İnceleme Notu, Yapılacaklar. Yalnız
  başlık iskeletidir (örnek veri yok); içerik kayda girmeden temizleyiciden geçer.
- **Tahta şablonları** (`tasarim.SABLONLAR`): Akış Şeması, Veri Akışı, Model Geliştirme Süreci, Karar Ağacı, Fikir
  Panosu. Kutular ve oklar şablonda tanımlıdır; yerleşimi kod hesaplar (`yerlesim`), el çizimi tarzında gelir, çizim
  görünen alana sığdırılır. Şemada yeni kutu türleri: `veri` (silindir), `girdi` (paralelkenar), `hazirlik` (altıgen).
- İşlem `olustur` artık `sablon` alır; cevapta `sablonlar` (kod, ad) gelir.

## Adıma bağlı not (akıştaki adım başlığında «Not» düğmesi)

- İş akışındaki her adım bloğunun başlığında, «Geri Dön»ün önünde **«Not»** düğmesi (`adimNotDugmesiYap`; iki başlık
  kurucusunda: `blokBasligiEkle` ve gruplu bloktaki `.alt-bas`). Basınca o adıma bağlı not Notlar sayfasında açılır;
  yoksa «Çalışma N · adım adı» adıyla oluşturulur. Düğmede bağlı not sayısı yazar («Not · 2», kırmızı çerçeveli).
- Not, Notlar'daki sıradan bir nottur; kayıtta `bag` alanı taşır: `{calisma (v7), olusturma, adim (adımın anahtarı,
  ör. "kural"), adim_ad}`. Adımın NUMARASI saklanmaz (moda göre değişir), anahtarı saklanır.
- Çalışmayı **sunucu doğrular** (`/not_islem`: `_oturum_anahtari` ile kullanıcının kendi çalışması mı) ve çalışmanın
  oluşturma anını ekler; istemciden gelen değer kullanılmaz. Çalışma numarası silinip yeniden verilirse (oluşturma anı
  farklı) eski çalışmanın notları yeni çalışmanın adımlarında SAYILMAZ (`notlar.bagli`).
- Notlar'da: bağlı notta çip (çalışma · adım), «Adıma Git» (akış sayfasını açar, adımın bloğuna kaydırır; başka
  çalışmanın notunda «Çalışmayı Aç») ve «Bağı Kaldır» (not silinmez). Düğmeden gelindiğinde liste o adımın notlarına
  süzülür (süzgeç çipine basınca kalkar); listede bağlı notlar çalışma · adım çipiyle görünür.
- Bağlı notlar çalışma açılınca ve akış sayfasına dönülünce yeniden sorulur (işlem `bagli`).
- Kapsam: akıştaki ADIM düzeyi. Kaynak Tablolar sayfasının içindeki numaralı bölümlere ayrı not düğmesi konmadı (o
  bölümler sık yeniden çizilir); o sayfanın adımı («Kaynak Tablolar») için not, adımın akıştaki başlığından alınır.
- Testler: `adimnot_ui` (14), `notlar_test` (119).

## Tasarım Tahtası: «Çalışmadan Çiz» (açık çalışmanın iş akışı şemaya çevrilir)

- Tahtanın altındaki «Dil Modeli» satırında, «Şema Önerdir» düğmesinin yanında «Çalışmadan Çiz» düğmesi vardır.
  Dil modeli KULLANILMAZ: şemayı kod üretir (`fe_agent/tasarim.py` → `calisma_semasi`).
- Kaynak: açık çalışmanın akış durumu (`akis_kayit.faz_agaci`). Her aşama bir sütundur: üstte aşama başlığı (altıgen),
  altında adımlar (kutu), aralarında bağlı oklar. Başlıkta çalışmanın adı ve bir renk açıklaması (gösterge) bulunur.
- Renkler adımın durumunu gösterir: tamamlanan adım yeşil, şu anki adım sarı ve kalın çerçeveli, sıradaki adım gri ve
  kesik çizgili.
- Şema ÖNERİ olarak gelir (tahtada soluk); «Tahtaya Ekle» denince çizilir, tek adımda geri alınır. Tahtada önceden
  çizilenlere dokunulmaz; öneri boş bir yere yerleşir.
- Güvenlik: çalışmanın durumu istemciden alınmaz. `backend.py` → `/tasarim_islem`, `calisma_sema` işleminde çalışmayı
  sunucuda açar (sahiplik denetimi `_oturum_anahtari` ile); başkasının çalışması çizilemez.
- Şema çizildiği andaki durumu gösterir; çalışma ilerledikçe kendiliğinden güncellenmez (yeniden «Çalışmadan Çiz» denir).

## Notlar: «Notlarıma Sor» (soru bütün notlarda aranır, cevap kaynağıyla gelir)

- Notlar sayfasının başlık satırının sağında soru kutusu ve «Notlarıma Sor» düğmesi vardır (Enter da sorar).
- İş bölümü (çift dikiş): `fe_agent/notlar.py`
  - İlgili bölümleri KOD seçer (`sor_sec`): sorudaki anlam taşıyan sözcüklerin kökleri (`_sor_kokler`; işlev ve soru
    sözcükleri atılır, Türkçe ekler için sözcüğün başı alınır) notların bölümlerinde aranır; ender geçen sözcük daha
    ağır sayılır. Dil modeline en çok 8 bölüm, toplam 9.000 karakter gider; notların tamamı gitmez.
  - Dil modeli yalnız o bölümlerden cevap yazar ve dayandığı bölümün numarasını verir ([1], [2]).
  - Kod numaraları denetler (`_atif_duzelt`): verilmeyen numara silinir, kalanlar sırayla yeniden numaralanır.
    Cevapta bakılan bölümlerde geçmeyen bir sayı varsa «Denetleyin» uyarısıyla gösterilir (`yeni_sayilar`).
  - İlgili bölüm yoksa dil modeli hiç çağrılmaz; «bulunamadı» denir.
- Ekranda: cevap başlığın altında bütün genişlikte açılır. Cevaptaki numaraya ya da «Kaynak» çipine basınca o not
  açılır, bölüm görünen alana kaydırılır ve kısa süre işaretlenir (notun içeriğine dokunulmaz). Dil modeli numara
  vermediyse satırın adı «Bakılan Bölümler» olur. «Kapat» cevabı kapatır. Cevap hiçbir nota yazılmaz.
- Yalnız soran kullanıcının notları aranır; silinenlerdeki notlar aranmaz.
- Sınır: arama sözcük eşleşmesine dayanır (anlamca yakın ama farklı sözcükle yazılmış bölümü bulamaz).

## Notlar: «Eylem Maddeleri» (nottaki yapılacak işler çıkarılır, seçilenler onay kutulu liste olur)

- Notun altındaki «Dil Modeli» satırında «Eylem Maddeleri» düğmesi vardır (bölüm seçiliyse yalnız o bölüm gider).
- Dil modeli işleri «- iş | sorumlu | zaman» satırlarıyla yazar; KOD ayıklar ve nota karşı denetler
  (`fe_agent/notlar.py` → `eylem_maddeleri`):
  - Sorumlu ya da zaman notta harfi harfine geçmiyorsa ATILIR (dil modeli kişi / tarih uyduramaz).
  - İşin anlam taşıyan sözcüklerinin en az yarısı notta geçmiyorsa ya da maddede notta olmayan bir sayı varsa madde
    sarı «Denetleyin» ile gelir ve seçili DEĞİLDİR; kullanıcı isterse kendisi seçer.
  - Tekrar eden madde ve «Yok» satırı atılır; en çok 20 madde gösterilir.
- Ekranda her madde tıklanır çiptir (seçili / değil). «Seçilenleri Nota Ekle» yalnız seçili maddeleri notun SONUNA onay
  kutulu liste olarak ekler: «iş (sorumlu · zaman)». Nota yazılan satırı kod kurar. «Geri al» (Ctrl+Z) ile dönülür.
- Yapılacak iş yoksa «Bu notta yapılacak bir iş bulunamadı» denir.

## Tasarım Tahtası: şekil kitaplığı (kendi şekil gruplarını kaydet, bütün tahtalarda kullan)

- Araç çubuğunun sonundaki «Öteki şekiller ve kitaplık» düğmesinin menüsünde «Kitaplığım» bölümü vardır.
  - «Seçimi Kitaplığa Ekle»: seçili şekiller adla kaydedilir (ad kutusunda ilk şeklin yazısı önerilir; Enter kaydeder).
    Sağ tık menüsündeki «Kitaplığa Ekle» aynı işi yapar.
  - Kayda basınca şekiller görünen alanın ortasına YENİ kimliklerle eklenir; oklar birlikte gelen şekillere bağlı kalır.
  - Çöp simgesi kaydı siler; önce sorulur («Evet, Sil» / «Vazgeç»). Tahtalardaki şekillere dokunulmaz.
- Kitaplık KULLANICIYA ÖZELDİR ve bütün tahtalarında aynıdır. Tek dosyada durur:
  `/kisisel_kayitlar/<kullanıcı>/tasarim_tahtalari/sekil_kitapligi.json` (`fe_agent/tasarim.py` → `kitaplik`,
  `kitaplik_ekle`, `kitaplik_sil`; `islem`: `kitaplik_ekle`, `kitaplik_sil`).
- Sınırlar: en çok 40 kayıt, bir kayıtta en çok 80 öğe, ad en çok 40 karakter. Resimler kitaplığa alınmaz (resmin dosyası
  tahtaya bağlıdır). Kilit kaydedilmez; öğeler tahtadaki doğrulamadan (`dogrula`) geçer.
- Kitaplık yalnız sayfa açılırken ve değişince gönderilir (her kayıtta gönderilmez).

## Tasarım Tahtası: kırık (köşeli) ok ve çizgi

- Ok / çizgi artık köşeli olabilir. Öğede `ara: [[x, y], ...]` alanı köşeleri tutar (en çok 12; `tasarim.ARA_EN_COK`,
  `app.js` → `TT_ARA_EN_COK`). Alanı olmayan eski çizgi eskisi gibi çizilir.
- Köşe ekleme: biçim panelinde «Ok Biçimi» → «Kırık» (çizginin ortasına, yana doğru bir köşe koyar) ya da çizgiye sağ
  tık → «Köşe Ekle» (tıklanan yere en yakın parçaya). Seçili kırık çizgide her parçanın ortasındaki küçük tutamak
  sürüklenince oraya yeni köşe eklenir.
- Köşe taşıma: köşedeki tutamak sürüklenir (ızgara açıksa ızgaraya oturur).
- Köşe kaldırma: tutamağa çift tıklama, sağ tık → «Köşeyi Kaldır» ya da köşeyi iki komşusunu birleştiren doğrunun üstüne
  bırakma. Son köşe de kalkınca çizgi düz çizgiye döner.
- «Ok Biçimi» ile ilişkisi: köşeli çizgide «Eğri» köşeleri KORUR ve çizgiyi köşelerden geçen eğri yapar; «Düz» ve
  «Dirsekli» köşeleri kaldırır. «Kırık» yalnız var olan çizgiye uygulanır; yeni çizilen çizgilerin ayarı olmaz.
- Bağlı okta uç, şeklin KOMŞU köşeye bakan kenarından çıkar (`ttOkUclari`); bağlı şekil taşınınca uç şekli izler, köşeler
  yerinde kalır. Çizgi taşınınca, döndürülünce, çevrilince, ölçeklenince, çoğaltılınca köşeler birlikte gelir.
- Sunucu (`tasarim._bicim`): köşeler doğrulanır; köşeli çizgide kavis ve «dirsek» saklanmaz; bozuk köşe listesi atılır.

## Tasarım Tahtası: çerçeve (adlı bölüm)

- Yeni öğe türü `cerceve`: kutusu (`x, y, g, h`) ve tek satırlık adı (`metin`, en çok 80 karakter) vardır.
  Araç: «Öteki şekiller ve kitaplık» menüsünde «Çerçeve (adlı bölüm)» ya da F tuşu; sürükleyerek çizilir (yalnız
  tıklanırsa varsayılan boyutta konur). Yeni çerçeve EN ARKAYA konur, kesik çizgiyle ve «Çerçeve» adıyla gelir.
- Ad, sol üst köşenin üstünde durur; Enter ya da çift tıklamayla düzenlenir (Enter kaydeder, satır açmaz).
- Seçim: yalnız kenarından ve adından tutulur. İçi tıklamaya geçirgendir: içinde çizilir, alan seçilir.
- Taşıma: çerçeve taşınırken, O ANDA tamamı içinde duran öğeler birlikte taşınır (`ttCerceveIci`); ok tuşlarıyla da
  böyledir. Kilitli öğe gelmez. Bir ucu dışarıdaki şekle bağlı ok kopmaz; ucu içerideki şekli izler.
  Boyutlanınca içindekiler yerinde kalır. Silinince içindekiler KALIR.
- Döndürülmez, ok bağlanmaz, dolgusu ve el çizimi tarzı yoktur; rengi, kalınlığı, çizgi türü ve saydamlığı değişir.
- Sunucu (`tasarim.dogrula`): `cerceve` türü tanınır; ad sadeleşir; `aci`, `tarz`, `tohum` saklanmaz.

## Tasarım Tahtası: otomatik düzen (şekiller oklarına göre yerleştirilir)

- `app.js` → `ttOtomatikDuzen(yatay)`. Hesap KODLA yapılır; dil modeli yoktur.
- Kapsam: seçimde en az iki şekil varsa yalnız onlar; yoksa tahtadaki bütün şekiller. Kilitli öğe ve çerçeve yerleşmez.
- Düğmeler: birden çok şekil seçiliyken biçim panelinde «Hizala» bölümünün son iki düğmesi (aşağı / sağa); boş yere sağ
  tık → «Otomatik Düzen (aşağı)» / «Otomatik Düzen (sağa)».
- Yöntem: her şekil, kendisine ok gönderenlerin en derinindekinden bir sonraki katmana konur. Döngü varsa geri dönen ok
  katman hesabında sayılmaz (başı olmayan döngüde en çok ok gönderen şekilden başlanır). Katman içinde sıra, komşu
  katmandaki bağlı şekillerin ortalamasına göre kurulur; ilk sıra şekillerin şimdiki yeridir. Birbirine bağlı olmayan
  kümeler yan yana, hiç oku olmayan şekiller ayrı bir ızgarada durur.
- Düzenin sol üst köşesi şekillerin şimdiki sol üst köşesidir. Oklar bağlı kalır; yerleşen iki şekil arasındaki okun
  köşeleri kalkar. Yazı, kalem ve serbest oklar yerinde kalır; şeklin grubundaki öteki öğeler şekille birlikte kayar.
- Bütün tahta yerleştirildiyse görünüm çizime sığdırılır. Tek adımda geri alınır.

## Düzeltme: kırmızı düğmelerin üzerine gelince yazısı görünmüyordu

- «Yeni Not», «Yeni Tahta», «Evet, Sil» gibi kırmızı düğmelerde (Gösterge Paneli, Notlar, Tasarım Tahtası) fare
  üzerine gelince genel düğme kuralı zemini açık renge çeviriyor, beyaz yazı görünmez oluyordu (Gösterge Paneli'nden
  beri vardı). Artık üzerine gelince zemin koyu kırmızı olur, yazı beyaz kalır (`style.css` → `.gp-ana-btn.dg-toplu-btn:hover`).

## Tasarım Tahtası: sunum görünümü

- Sol üstteki menüde «Sunum» (`app.js` → `ttSunumAc`). Tahta bütün ekranı kaplar; başlık, dil modeli satırı, araç adaları
  ve yuvarlak asistan düğmesi gizlenir. Altta sunum çubuğu: önceki, «2 / 5 · çerçevenin adı», sonraki, çık.
- Duraklar ÇERÇEVELERDİR, okuma sırasıyla (üstten alta; aynı sıradakiler soldan sağa). Çerçeve yoksa tek durak bütün
  çizimdir. Her durak ekrana sığdırılır (yakınlık en çok %400); geçiş kısa bir kaydırmayla olur (işletim sisteminde
  «hareketi azalt» açıksa anında).
- Gezinme: sağ / aşağı ok, Boşluk, Enter, tahtaya tıklama = sonraki; sol / yukarı ok = önceki; Home / End; Esc = çık.
- Sunumda çizim DEĞİŞTİRİLEMEZ: şekil sürüklenmez, düzenleme kısayolları ve sağ tık menüsü çalışmaz; sürükleyince tahta
  kayar. Sunumdaki kaydırma / yakınlık kaydedilmez; çıkınca tahta sunumdan önceki görünümüne döner (sunum sürerken
  kayıt olursa da önceki görünüm yazılır). Başka sayfaya geçilirse sunum kapanır.

## Tasarım Tahtası: «Şemayı Açıkla» ve «Şemayı Düzelt» (dil modeli var olan çizim üzerinde)

- Tahtanın altındaki «Dil Modeli» satırına kapsam çipi («Tahta: 8 şekil» / «Seçim: 3 şekil») ve iki düğme eklendi.
  Şekil seçiliyse yalnız seçili şekiller ve ARALARINDAKİ oklar, değilse tahtadaki bütün şekiller gider.
  Sunucuya yalnız şemanın kendisi gider (kimlik, tür, yazı, okların bağları); yer, renk, resim, yazı öğesi, serbest ok gitmez.
- İş bölümü (`fe_agent/tasarim.py`):
  - Şemayı KOD çıkarır (`sema_cikar`): şekiller numaralanır; iki ucu da şekle bağlı oklar alınır. En çok 24 şekil.
  - Yapısal bulguları KOD hesaplar (`sema_bulgulari`): başlangıç, bitiş, döngü (bilgi: mavi); bağlantısız kutu, iki
    çıkışı olmayan karar, yazısız şekil (uyarı: sarı).
  - «Şemayı Açıkla» (`acikla`): dil modeli şemayı ve kodun bulgularını alır, yalın Türkçe ile anlatır. Şemada olmayan
    sayı «Denetleyin» ile gösterilir. «Yapışkan Not Olarak Ekle» açıklamayı şeklin sağına not olarak koyar.
  - «Şemayı Düzelt» (`duzelt`): dil modeli var olan şemayı ve görevi (kutuya yazılan istek; boşsa «daha okunur hale
    getir, yeni adım uydurma, adım silme») alır, YENİ kutu / ok listesi verir; kod doğrular (`sema_dogrula`) ve
    yerleştirir (`sema_ogeleri`). Öneri soluk gelir: «Tahtaya Ekle» eskisinin yanına çizer; «Eskisinin Yerine Koy»
    düzeltilen şekilleri ve aralarındaki okları siler, öneriyi onların sol üst köşesine koyar (kilitli öğe silinmez; tek
    adımda geri alınır).
- Hiçbiri tahtaya kendiliğinden yazmaz; kayıt kullanıcının düğmesiyle olur.

## Notlar: dışa aktarma (Word, PDF) ve tablo yapıştırma

- Notun başlığında «Dışa Aktar» düğmesi; basınca iki çip açılır (`app.js` → `ntDisariCiz`):
  - «Word (.doc)» (`ntWordIndir`): not, adı başlık olacak biçimde Word belgesi olarak iner. Dosya «tek dosyalı web
    sayfası» biçimindedir (MHTML): görseller sunucudan okunur ve dosyanın İÇİNE konur. Biçimler (hiza, renk, yazı tipi /
    boyu, vurgu, girinti, satır aralığı, tablo kenarlıkları, yapılacak kutuları) satır içi stil olarak yazılır; dış
    kütüphane yoktur. Okunamayan görsel belgede yer almaz ve bu ekranda söylenir.
  - «PDF (yazdır)» (`ntPdfYazdir`): notun bağımsız kopyası sayfaya konur ve yazdırma penceresi açılır; yazdırmada YALNIZ
    not görünür (`style.css` → `@media print`, `#nt-yazdir`). Hedef olarak «PDF olarak kaydet» seçilir. Pencere
    kapanınca kopya kaldırılır.
  - Dışa aktarma notu değiştirmez.
- DOĞRULANAMAYAN: Word dosyasının yapısı ve içeriği testle denetlendi, ama gerçek Word'de AÇILARAK denenmedi. Yazdırma
  penceresi Dataiku'nun webapp çerçevesinde engelliyse açılmaz (uygulama bunu algılayamaz); test tarayıcıda yapıldı.
- Tablo yapıştırma (`ntDuzenleyiciKur` → `paste`):
  - Panoda tablo (HTML) varsa TABLO olarak yapışır. Excel hücreleri kopyalanınca panoda ayrıca hücrelerin resmi de
    olur; tablo öne alınır (önceden resim olarak yapışıyordu). Excel'in sınıf / renk / genişlik bilgileri atılır.
  - Panoda yalnız düz metin varsa ve en az iki satırı sekmeyle ayrılmışsa tablo olur (`ntSekmedenTablo`; en çok 500
    satır, 50 sütun; eksik hücre boş kalır). Tek satır ya da sekmesiz metin olduğu gibi yapışır.
  - Yalnız resim varsa eskisi gibi görsel olarak yüklenir.

## Notlar: bul / değiştir

- Araç çubuğundaki büyüteç düğmesi ya da notta Ctrl+F (Ctrl+H) çubuğu açar (`app.js` → `ntBulAc`, `ntBulCiz`). Seçili
  yazı arama kutusuna gelir.
- Eşleşmeler notun içeriğine DOKUNULMADAN işaretlenir (tarayıcının özel işaretleme özelliği; `::highlight(nt-bul)`):
  bulunulan eşleşme kurumun kırmızısıyla, ötekiler sarıyla. Sayaç «2 / 5» ya da «Sonuç yok».
- Enter / «Sonraki» ve Shift+Enter / «Önceki» ile gezilir (sondan başa sarar; eşleşme görünen alana kaydırılır).
- «Değiştir» bulunulan eşleşmeyi değiştirir ve ardındaki eşleşmeye geçer; «Tümünü Değiştir» hepsini tek adımda
  değiştirir. Biçim korunur; «Geri al» (Ctrl+Z) ile dönülür.
- «Büyük / küçük harf» çipi kapalıyken harf ayrımı yapılmaz (Türkçe kurallarıyla: I - ı, İ - i).
- Sınır: eşleşme tek bir yazı parçasının içinde aranır; bir sözcüğün yarısı kalın yarısı değilse o sözcük bulunmaz.
  En çok 2.000 eşleşme işaretlenir.

## Düzeltme: uzun notta alttaki «Dil Modeli» satırı sıkışıyordu

- Not uzadıkça yazı alanı, altındaki «Dil Modeli» satırını sıkıştırıyor, satırın altı kesiliyordu (Notlar sayfasından
  beri vardı). Yazı alanı artık yalnız kalan yeri alır ve kendi içinde kayar (`style.css` → `.nt-metin { flex-basis: 0 }`).

## Notlar: tabloda hücre birleştirme / ayırma

- İmleç tablodayken araç çubuğundaki «Tablo» araçlarına üç düğme eklendi: «Sağla Birleştir», «Altla Birleştir»,
  «Hücreyi Ayır». Düğmeler yalnız yapılabilecekken açıktır.
- Birleştirme kuralı (dikdörtgen bozulmasın): sağdaki hücre aynı satırda başlamalı ve aynı yükseklikte olmalı; alttaki
  hücre aynı sütunda başlamalı ve aynı genişlikte olmalı. Komşunun yazısı birleşen hücreye taşınır (ikisi de doluysa
  araya satır sonu). Daha büyük bir alan için düğmeye art arda basılır.
- «Hücreyi Ayır»: hücre tek hücreye iner, yazısı ilk hücrede kalır, kapladığı öteki yerlere boş hücre konur.
- Birleşik hücre `colspan` / `rowspan` ile tutulur (2 - 50). İstemci (`ntTemizDugum`) ve sunucu (`not_icerik.temizle`)
  yalnız bu aralıktaki değerleri saklar.
- Satır / sütun ekleme ve silme tablonun IZGARASI üzerinden yeniden yazıldı (`ntTabloIzgara`, `ntTablo`): araya giren
  birleşik hücre uzar / genişler, silinen satırdan / sütundan geçen birleşik hücre kısalır / daralır; birleşik hücrenin
  başladığı satır silinirse hücre alt satıra iner. Hücresi kalmayan satır kaldırılır (`ntTabloDuzelt`).
- Word ve PDF çıktısında birleşik hücreler korunur. Her işlem «Geri al» (Ctrl+Z) ile geri alınır.

## Notlar: kod bloğu ve «/» hızlı ekleme menüsü

- KOD BLOĞU (araç çubuğundaki «Kod» düğmesi ya da «/kod»): imleç bloktayken araç çubuğunda «Kod» araçları çıkar.
  - Dil etiketi: Düz, SQL, Python, R, JSON, Kabuk. Etiket bloğun sağ üstünde görünür (`pre[data-dil]`; istemci ve
    sunucu yalnız bu değerleri saklar: `NT_KOD_DIL`, `not_icerik.KOD_DILLERI`). Sözdizimi renklendirmesi YOKTUR.
  - «Kopyala»: bloğun yazısını panoya alır (pano izni yoksa tarayıcının kopyalama komutuna düşer); not değişmez.
  - «Koddan Çık» / Ctrl+Enter: bloğun altında paragraf açar (blok notun sonundayken de çıkılır).
  - Blokta Enter satır açar (blok bölünmez), Tab dört boşluk yazar.
- «/» MENÜSÜ (`ntEgikBak`, `ntEgikCiz`, `ntEgikUygula`): boş satırın başında «/» yazınca blok türleri listelenir
  (Başlık 1 - 3, madde / numaralı / yapılacak listesi, tablo, kod bloğu, alıntı, ayraç, görsel). Yazdıkça süzülür
  (Türkçe harfsiz de bulunur), ok tuşlarıyla gezilir, Enter / Tab ya da tıklama uygular ve «/…» yazısını siler; Esc
  menüyü kapatır. Satırın başında olmayan «/» menü açmaz.

## Düzeltme: notlarda kod yazısı eş aralıklı görünmüyordu

- Kod bloğu ve satır içi kod, sayfanın genel yazı tipi kuralı yüzünden olağan yazı tipiyle görünüyordu (Notlar
  sayfasından beri). Artık eş aralıklı yazı tipiyle görünür (`style.css` → `#kabuk .nt-icerik pre, … code`).

## Notlar: nota Tasarım Tahtası gömme

- Araç çubuğundaki «Tasarım Tahtası ekle» düğmesi (ya da «/tahta») kullanıcının tahtalarını çip olarak listeler; seçilen
  tahta imlecin olduğu yere eklenir.
- Notta YALNIZ tahtanın kimliği saklanır: `<img data-tahta="…">` (istemci `ntTemizDugum`, sunucu `not_icerik.temizle`).
  Resim kayda girmez; her açılışta tahtanın GÜNCEL çiziminden üretilir (`ntTahtaResmi` → sunucu `tasarim.islem`
  «onizleme», çizim `ttOnizlemeSvg`: tahtanın kendi çizim kodu). Tahta değişince nottaki resim de değişir (Notlar
  sayfasına her gelişte yeniden üretilir).
- «onizleme» yalnız OKUR: tahta «açılmış» sayılmaz, kaydı değişmez. Başkasının tahtası okunamaz.
- Resme tıklanınca «Tahta» araçları çıkar: boyut (%25 - %100), «Tahtayı Aç» (Tasarım Tahtası sayfasında o tahtayı açar),
  «Nottan Çıkar» (yalnız nottaki resmi kaldırır; tahta silinmez).
- Tahta silindiyse notta «Tahta bulunamadı» yer tutucusu görünür; çizimi olmayan tahtada «… tahtası boş» yazar.
- Word çıktısında gömülü tahta PNG resme çevrilerek, PDF çıktısında çizim olarak yer alır.
- Sınır: tahtanın İÇİNDEKİ resimler nottaki küçük resimde yer tutucu olarak görünür.

## Tasarım Tahtası: panel daraltma, serbest yazıda genişlik, resim kırpma

- BİÇİM PANELİ: başlığında «Biçim» ve ok düğmesi vardır; düğme paneli küçük bir başlığa daraltır / yeniden açar. Panel
  darken altında kaldığı yer (tahtanın sol kenarı) görünür ve oraya çizilebilir. Tercih tarayıcıda saklanır
  (`amp_tt_ayar.panelKapali`).
- SERBEST YAZIDA GENİŞLİK: tek yazı seçiliyken iki yanında genişlik tutamağı çıkar. Sürüklenince yazıya genişlik (`g`)
  verilir ve yazı o genişliğe sarılır (`ttYaziSatirlari`); sağ tık → «Genişliği Otomatik Yap» genişliği kaldırır.
  Genişliği olmayan (eski) yazı eskisi gibi yalnız satır sonlarından bölünür. Sunucu `g` değerini 20'den küçükse atar.
- RESİM KIRPMA: resimde `kirp: [sol, üst, sağ, alt]` alanı, her kenardan kesilen bölümü resmin tam boyuna ORAN olarak
  tutar (en çok 0,95). Özgün resim dosyası değişmez; kutu resmin görünen bölümüdür.
  - Paneldeki «Kırp» (ya da sağ tık → «Kırp») kırpma kipini açar: boyut tutamakları resmi ölçeklemez, KIRPAR; resmin
    tamamı soluk görünür; tam boyun dışına çıkılamaz. Esc, yeniden «Kırp» ya da seçimi bırakmak kipi bitirir.
  - Kip dışında boyutlandırınca resim ölçeklenir, oranlar aynı kalır. «Sıfırla» kırpmayı kaldırır.
  - Sunucu (`tasarim.dogrula`) bozuk / sınır dışı kırpmayı atar (resim tam görünür). Dışa aktarılan çizimde korunur.

## Gösterge Paneli: kartı Tasarım Tahtası'na ekleme

- Kart başlığında «Tahta» düğmesi vardır. Basınca kartın içinde tahta seçme satırı açılır (kullanıcının tahtaları çip
  olarak; hiç tahta yoksa ne yapılacağı yazar). Tahta seçilince:
  1. Kart (başlığı ve çizimiyle) RESME çevrilir (`app.js` → `gpKartResmi`): kartın kopyası, hesaplanmış biçimleri
     öğelerin üstüne yazılarak tarayıcının kendi çizimine verilir ve PNG yapılır. Dış kütüphane yoktur. Düğmeler resme
     girmez.
  2. Tasarım Tahtası sayfası o tahtayla açılır ve resim tahtaya eklenir (`TT.bekleyenResim`, `tasarimAc`); orada taşınır,
     boyutlanır, kırpılır, «Geri al» ile alınır.
- Resim kartın O ANDAKİ görünümüdür; pano değişince tahtadaki resim kendiliğinden güncellenmez. Pano değişmez.
- Bilinen sınır: resimde uygulamanın özel yazı tipi yerine tarayıcının olağan yazı tipi görünür (tarayıcı, resme
  çevrilen parçaya sayfanın yazı tipi dosyasını vermez). Tarayıcı bu çevirmeyi desteklemiyorsa «Kart resme çevrilemedi»
  yazar. Test, test tarayıcısında (Chromium) yapıldı.

## Sol bar ve Ana Sayfa kartları: çizgi ikonlar kaldırıldı

- **Ne değişti.** «Notlar» ve «Tasarım Tahtası» için çizim (PNG) yüklenemediğinde sol bardaki satırda ve Ana Sayfa'daki
  kartta gösterilen yedek çizgi ikon kaldırıldı. Artık bütün satırlar ve beş kart aynı davranır: çizim varsa çizim
  gelir, yoksa yeri boş kalır (yazılar aynı hizada, kartlardaki çizim yerleri aynı boyda).
- **Kod.** `index.html`: iki satırdaki `svg.ikon` artık `yedekli` değil; kartlardaki `data-as-yedek` kaldırıldı.
  `app.js`: kart çizimi yüklenemezse yalnız `yok` sınıfı eklenir (çizgi ikon kopyalanmaz). `style.css`:
  `svg.ikon.yedekli.gorselsiz` ve `.as-kart-cizgi` kuralları silindi.
- **Dokunulmayanlar.** «Görünüm» seçicisindeki üç simge, satırlardaki ok / kilit işaretleri ve asistan düğmesi aynı.


## Tasarım Tahtası: «Çalışmadan Çiz» ayrıntılı (iş akışı + her adımda yapılanlar)

- **Ne değişti.** «Çalışmadan Çiz» artık yalnız adım kutularını değil, başkasına anlatılacak düzeyde bir şema çizer
  (`tasarim.calisma_semasi`): üstte «Çalışmanın Özeti» çerçevesi (başlık, künye, üç durumlu renk açıklaması); her faz bir
  **çerçeve** (adı: faz numarası, başlığı, ne işe yaradığı); her adım bir **kart**: başlık kutusu (durumu renkle) ve
  altında yapışkan not: adımın açıklaması (ne yapılır) + «Yapılanlar». Kartlar satırda üç tanedir; satır değişiminde iki
  köşeli, faz değişiminde çerçevelerin solundan dolanan üç köşeli kırık ok kullanılır. Çerçeveler alt alta durur:
  «Sunum» fazları sırayla gösterir.
- **Bilgilerin kaynağı** (`fe_agent/calisma_ozeti.py`, dil modeli YOK): sayılar Model Özeti'nin (`dokuman.URETICILER`)
  aynı alanlarından okunur (iki yerde farklı sayı çıkmaz); Kaynak Tablolar adımında tabloların kaydı da okunur (kaç
  kolonla çalışıldığı, roller, hazırlık adımı sayısı, sade veri seti ve örneklem satırı). Değeri olmayan alan yazılmaz;
  sıradaki adımda kayıt olsa bile «Yapılanlar» yazılmaz (eski denemeden kalmış olabilir); bozuk kayıt o adımı boş bırakır.
- **Yazı yüksekliği** sunucuda tahmin edilir (`CS_HARF`: satıra sığan harf, tedbirli); arayüz testi tarayıcının
  ölçümüyle hiçbir yazının kutudan taşmadığını denetler.
- **Sınırlar.** Bir adımda en çok 8 satır, satır en çok 110 harf; Kaynak Tablolar adımında en çok 5 tablo tek tek yazılır.

## Notlar: «Çalışma Özeti Ekle»

- **Ne yapar.** Araç çubuğundaki «Çalışma özeti ekle» düğmesi (ve «/» menüsündeki «Çalışma özeti») açık çalışmanın
  özetini imlecin olduğu yere koyar: başlık, künye listesi, her faz için başlık + ne işe yaradığı + tablo (Adım, Durum,
  Ne Yapılır, Yapılanlar). İmleç boş bir satırdaysa o satırın yerine, dolu bir paragraftaysa paragrafın ardına gelir.
- **Kaynak.** `notlar.calisma_ozeti` → `calisma_ozeti.fazlar / kunye` (Tasarım Tahtası'ndaki «Çalışmadan Çiz» ile aynı;
  dil modeli yok). Çalışmayı sunucu doğrular (`backend.not_islem`: `_durum` istemciden alınmaz).
- **Davranış.** Hiçbir nota kendiliğinden yazılmaz; eklenen bölüm sıradan not içeriğidir (düzenlenir, «Geri al» tek
  adımda kaldırır, Word / PDF'e aktarılır). Sonradan kendiliğinden güncellenmez. Yapılanı olmayan adımda «Yok» yazar.

## Notlar: yapışkan not ve Word tarzı sayfa görünümü

- **Yapışkan not** (`blockquote[data-not]`): araç çubuğundaki «Yapışkan not ekle» düğmesi ve «/» menüsü. Renk: sarı, yeşil,
  mavi, pembe, turuncu; yer: satırda (dar), sağda / solda (yazı yanından akar), geniş (`data-yer`). İmleç notun içindeyken
  araç çubuğunda renk ve yer düğmeleri, «Nottan Çık» (Ctrl+Enter) ve «Notu Sil» çıkar. İçine sıradan yazı yazılır.
  Temizleyiciler (`not_icerik.py`, `ntTemizDugum`) yalnız listedeki renk ve yerleri saklar.
- **Sayfa görünümü** («Sayfa: A4»; `duzen.en = "a4"`): not gri zemin üstünde A4 boyunda beyaz sayfa olarak görünür. Sayfa ve
  sınır çizgisi `.nt-metin`'in arka plan katmanlarıdır (içerik değişmez). Yazı belgedeki gibidir (Calibri, 11 punto,
  1,5 satır aralığı): satırlar belgedeki yerinde kırılır. Sınır çizgisi YAKLAŞIKTIR (belgede notun adı başlık olarak
  eklenir; Word kendi sayfalamasını yapar).
- **Sayfa düzeni** (`duzen`): `yon` (yatay), `kenar` (dar 1,27 cm / normal 2,5 cm / geniş 3,5 cm), `ust`, `alt` (en çok 120
  harf), `no` (sayfa numarası). Yalnız varsayılandan farklı ayar saklanır; düz görünüme dönülünce ayarlar silinmez.
- **Sayfa sonu** (`hr[data-sayfa="1"]`): «Sayfa Sonu Ekle», «/» menüsü ya da Ctrl+Enter (kod bloğu, tablo ve liste dışında).
- **Dışa aktarma.** PDF (yazdırma): `@page` ile sayfa yönü ve kenar boşluğu; üst / alt bilgi ve sayfa numarası kenar
  kutularıyla (`@top-center`, `@bottom-center`; desteklemeyen tarayıcıda çıkmaz). Word: `@page Bolum1` (boy, yön, kenar) ve
  Word'ün üst / alt bilgi alanları (`mso-element:header / footer`, sayfa numarası `PAGE` alanı). Yapışkan not iki çıktıda
  da tek hücreli renkli tablodur (sağa / sola yaslı tablo yazıyı yanından akıtır); sayfa sonu sayfa kesmesidir.
- **Sayaç.** Alttaki sayaç kelime sayısını da gösterir.
- **Denenemeyen.** Word dosyası gerçek Word'de açılıp denenmedi (üst / alt bilgi ve sayfa numarası Word'ün HTML
  kurallarına göre yazıldı); PDF çıktısı test tarayıcısında üretilip sayfa sayısı, yönü, üst bilgi ve numara görüldü.

## Notlar: İçindekiler ve Yapılacaklar

- **İçindekiler** (`ntIcCiz`, `.nt-ic-panel`): başlıktaki «İçindekiler» düğmesi açık notun başlıklarını (h1 - h3) düzeyine
  göre girintili listeler; başlığa basınca not oraya kayar ve imleç başlığa konur. Not değiştikçe liste yenilenir.
  Yalnız ekrandadır: nota bir şey yazılmaz.
- **Yapılacaklar** (`notlar.yapilacaklar`, `not_icerik.isler`; dil modeli yok): sol alttaki «Yapılacaklar · N» düğmesi bütün
  notlardaki işaretlenmemiş yapılacakları nota göre gruplanmış tek listede gösterir. N, not listesindeki `acik_is`
  alanlarının toplamıdır (alan not kaydedilirken hesaplanır; bu sürümden önce kaydedilmiş notlarda not yeniden
  kaydedilene kadar sayıya girmez, listeye basılınca yine görünür). İşe basınca not açılır ve iş gösterilir; kutusu
  notun içinde işaretlenir, not kaydedilince liste yeniden okunur. En çok 300 iş gösterilir.

## Tasarım Tahtası: iç bağlantı ve tahtada bul

- **İç bağlantı.** Öğenin `bag` alanı web adresinin yanında uygulama içi bir yeri de gösterebilir:
  `amp:adim/<çalışma>/<adım>`, `amp:not/<kimlik>`, `amp:tahta/<kimlik>` (`tasarim._BAG`; başka biçim atılır). Bağlantı
  formunda (Ctrl+K) «Nota Bağla» / «Tahtaya Bağla» not ve tahta listesini çip olarak açar; seçilince öğe bağlanır, formda
  hedefin adı ve «Kaldır» görünür. Rozete basınca (`ttBagAc`): adım → akışta o adım (başka çalışmaysa o çalışma açılır),
  not → Notlar sayfasında o not, tahta → o tahta; web adresi eskisi gibi yeni sekmede. Hedefi açarken sunucu yine
  kullanıcının kendi kaydı mı diye bakar. «Çalışmadan Çiz» adım başlıklarını adıma bağlı üretir.
- **Tahtada bul** (Ctrl+F; `ttBulAc / ttBulGit`): şekil, yazı, ok ve çerçeve yazılarında arar (harf ayrımı yok). Eşleşen
  öğe seçilir ve görünen alanın ortasına getirilir (yakınlık %60'ın altındaysa %100'e alınır); Enter / Shift+Enter ile
  gezilir, Esc kapatır. Çubuk sağ üstte, araç çubuğunun altındadır. Çizim değişmez.

## Tasarım Tahtası: seçimi dışa aktarma, biçim kopyalama, şekil değiştirme, küçük harita, sunum işaretçisi

- **Seçimi PNG İndir / Resim Olarak Kopyala** (`ttDisariSvg(secim)`, `ttPngBlob`, `ttSecimPng`, `ttResimKopyala`): sağ tık
  menüsünden yalnız seçili öğeler; sol üst menüdeki «Resim Olarak Kopyala» çizimin tamamı. Kopyalama tarayıcının panosuna
  PNG yazar; izin yoksa (uygulama başka sayfanın çerçevesinde olabilir) nedeni yazılır. Kısa bilgi notu hata satırının
  yerinde birkaç saniye görünür (`ttBilgiYaz`).
- **Biçimi Kopyala / Yapıştır** (Ctrl+Alt+C / Ctrl+Alt+V; `TT_BICIM_ALAN`): renk, kalınlık, zemin, dolgu, çizgi türü, tarz,
  köşe, saydamlık, yazı tipi / boyu / hizası, ok uçları ve biçimi. Her alan yalnız türüne uyan öğeye geçer (oka zemin
  geçmez; yazıya kalınlık geçmez). Tek geri alma adımıdır.
- **Şekli Değiştir** (`ttSekilDegistir`): biçim panelindeki «Şekil» bölümü; yazı, yer, boyut, biçim ve oklar kalır.
- **Küçük Harita** (`ttHaritaCiz`, ayar `harita`): menüden açılır; öğeler küçük kutu, görünen alan kırmızı çerçeve; basınca /
  sürükleyince görünüm oraya kayar. Sunumda ve sürüm önizlemesinde gizlenir.
- **Sunum işaretçisi** (`ttIsaretci`): sunumda fareyi izleyen kırmızı nokta; fare durunca solar; sunumdan çıkınca kalkar.

## Notlar: tabloda sıralama ve toplam, notlar arası bağlantı; Gösterge Paneli kartını nota ekleme

- **Sıralama** (`ntTablo("siraart" | "siraazal")`): imlecin sütununa göre. Sütunun dolu hücrelerinin hepsi sayıysa
  (`ntSayiOku`: Türkçe yazım, binlik nokta, ondalık virgül, baştaki / sondaki %) sayıya, değilse Türkçe alfabeye göre.
  Başlık satırları (th) üstte, ilk hücresi «Toplam» olan son satır altta kalır; boş hücreli satır sona gider; eşit
  satırların sırası korunur. Birleştirilmiş hücresi olan tablo sıralanmaz (nedeni yazılır).
- **Toplam Satırı** (`ntTablo("toplam")`): her sayı sütununun toplamı kodla hesaplanır (ondalık basamak sütundaki en uzun
  ondalık kadar; tam sayıya çevrilip toplanır, kayan nokta hatası olmaz); sayı olmayan sütun boş kalır. Satır varsa
  güncellenir. Toplam kendiliğinden güncellenmez: değer değişince yeniden basılır.
- **Notlar arası bağlantı**: bağlantı adresi olarak `amp:not/<kimlik>` (ve `amp:tahta/<kimlik>`) kabul edilir
  (`not_icerik._HREF`, `NT_BAG`). Bağlantı formundaki «Nota Bağla» öteki notları çip olarak listeler. Bağlantıya Ctrl ile
  tıklayınca (`ntBagAc`) o not / tahta açılır. Dışa aktarmada iç bağlantı yazıya döner.
- **Kartı nota ekleme** (`gpKartiNotaKoy`): karttaki «Not» düğmesi notları listeler; seçilince kartın resmi o notun görseli
  olarak yüklenir, notun sonuna başlık + resim eklenir ve Notlar sayfasında o not açılır. Resim o andaki görünümdür.

## Ana Sayfa: beş kart tek sırada, üst görsel büyük

- Çalışma alanı kartları artık tek sırada beş eşit sütundur ve dikeydir: üstte çizim, altında başlık, kısa açıklama ve
  «Ayrıntı» (`.as-kartlar`: beş sütun; `.as-kart`: tek sütunlu ızgara). Kart sırası tek satır olduğu için ilk ekranda
  üst bölüme daha çok yer kalır; `anaSayfaSigdir` üstteki görseli kalan yüksekliğe göre büyütür. 1.100 pikselden dar
  ekranda kartlar sığdıkları kadar yan yana dizilir.

## Notlar: Word tarzı şerit, Mod (Not / Word), kâğıt sayfalar, yakınlaştırma, karakter sınırı

- **Şerit (`NT_SERIT`, `ntSeritCiz`, `ntAracCiz`, `ntAracGrup`).** Eski iki satırlık simge çubuğunun yerine Word'deki gibi dört sekme: **Giriş** (Geri Al, Yazı Tipi, Paragraf, Stiller, Düzenleme), **Ekle** (Tablolar, Çizimler, Bağlantılar, Çalışma, Metin, Sayfalar; büyük düğmelerde simgenin altında adı yazar), **Düzen**, **Görünüm**. Her grubun adı altında yazar. Stil düğmeleri «Normal», «Başlık 1/2/3» (eski «Metin», «B1/B2/B3»). Şeridin boyu sabittir: sekme değişince yazı alanı zıplamaz, dar ekranda şerit alt satıra inmez, yana kaydırılır; alçak ekranda (760 pikselden kısa) grup adları gizlenir. Bağlama göre çıkan araçlar (tablo, görsel, kod, yapışkan not) şeridin altındaki satırdadır (`.nt-arac-ek`). Düğme sınıfları (`.nt-ab-<komut>`) aynıdır.
- **Mod (`ntModSec`, «Düzen» sekmesi: `ntSayfaCiz`).** «Sayfa: A4» seçimi kalktı. **Not**: kesintisiz yazı alanı, yanında «Genişlik» (Tam / Orta / Dar). **Word**: A4 kâğıt sayfaları (kayıtta yine `duzen.en = "a4"`; sunucu değişmedi). Word modunda adlar Word'deki gibidir: Yönlendirme, Kenar Boşlukları, Üst Bilgi ve Alt Bilgi, Sayfa Numarası, Sayfa Sonu.
- **Kâğıt sayfalar (`ntSayfala`, `ntSayfaPx`, `ntSayfaSayYaz`).** Kâğıtlar ayrı ayrı çizilir (aralarında boşluk). Yazı tek parça durur: kayıt, geri alma ve dışa aktarma değişmez. Bir kâğıda sığmayan blok (paragraf, başlık, tablo; listede madde madde) sonraki kâğıdın başına itilir; itme nota dokunmaz, ayrı bir stil sayfasındaki (`#nt-sayfa-kural`) «N. öğenin üst boşluğu» kurallarıyla yapılır. «Sayfa Sonu»ndan sonraki blok yeni kâğıtta başlar. Üst bilgi, alt bilgi ve sayfa numarası her kâğıdın kenar boşluğuna zemin resmi olarak çizilir (yazıyla birlikte kayar). Kenar boşluğuna çift tıklama «Düzen» sekmesini açıp ilgili kutuya götürür (`ntSayfaBilgiTikla`). Sol altta «Sayfa X / N».
  - Sınır: bir kâğıttan uzun tek blok bölünmez (olduğu yerde kalır). Word / PDF çıktısı paragrafı satır satır böler; sayfa sayısı ekrandakinden az farklı olabilir.
- **Yakınlaştırma (`ntZoomKoy`, `ntZoomUygula`, `ntZoomSigdir`).** %50 – %200. Sağ altta eksi / kaydırma çubuğu / artı / yüzde (basınca %100); «Görünüm» sekmesinde «Sayfa Genişliği» (kâğıdı alana sığdırır); Ctrl + fare tekerleği. Nota yazılmaz; tarayıcıda hatırlanır (`amp_not_zoom`). İki modda da çalışır.
- **Karakter sınırı (`ntSinirBak`, `ntSinirKalan`, `ntSinirUyar`).** Eskiden sınırın üstü yazılabiliyor, kayıt reddediliyordu. Artık sınırda **yazılamaz**: klavyeyle ekleme durdurulur, sığmayan yapıştırma hiç alınmaz, başka yoldan (ekleme düğmesi, dil modeli önerisi) sınır aşılırsa yazı son geçerli haline döner; nedeni araç satırında yazar. Silmek serbesttir. Sayaç «N kelime · M karakter»; en çok karakter yalnız %90'dan sonra yanına yazılır, ipucunda her zaman yazar.
- **Testler.** `notlar13_ui.js` 37 denetim (sekmeler, mod, sayfalama: her blok bir kâğıdın içinde, liste maddeleri, üst / alt bilgi, yakınlaştırma, karakter sınırı, dar ekran). Eski not testleri şeridin bütün sekmeleri açık çalışır (düğme davranışını sınarlar; sekmeleri bu test sınar).

## Notlar: ortak alan, klasörler, sayfa bağlantıları (Notion mantığı), görünüm düzeni

- **Ortak alan (kullanıcının kararı: «genel olmalı, yetkisi olan herkes önceki yazıları, şablonları görebilsin»).** Notlar ve tahtalar çalışmaya bağlı değildi; kişiye kapalıydı. Artık uygulamayı kullanan herkes başkalarının kayıtlarını **salt okunur** görür; kaydı yalnız sahibi değiştirir ve siler. Varsayılan ortaktır: **özellikten önce yazılmış notlar da görünür.** Sahibi «Yalnız Ben» (listede `ozel`) yaparsa başkası göremez, açamaz, görselini okuyamaz. «Şablon» (listede `sablon`) notu herkesin şablon menüsüne koyar. Sunucu: `kisisel_kayit.Defter.ortak_liste / ortak_oku / isaret`, kullanıcı listesi `/kisisel_kayitlar/kullanicilar.json` (özellikten önce kayıt yazmış kullanıcılar ilk okumada klasör taranarak eklenir); işlemler `ortak`, `ortak_ac`, `isaret`, `olustur` + `kopya`. Görsel uçları `sahip` alır (`/not_gorsel`, `/tasarim_gorsel`); istemcinin gönderdiği `sahip` yalnız okunacak ortak kaydı gösterir, yazma yetkisi vermez.
  - Ekran: solda «Notlarım / Ortak Notlar»; ortak notlar sahibine göre gruplu; açılan not salt okunur (`ntOkuCiz`), «Kopyasını Al» kendi notlarına kopyalar (içerik, sayfa düzeni, etiketler, görseller).
  - Sınır: başkasının notu yerinde düzenlenemez (eşzamanlı yazma çakışması yok); ortak notlarda tam metin araması yok (ad ve ön izlemede süzülür).
- **Klasörler.** `<bölüm>/klasorler.json`; notun klasörü (`klasor`) ve üst sayfası (`ust`) yalnız listede tutulur (taşımak notu yeniden yazmaz, «son değişiklik» ilerlemez). İşlemler `klasor_ekle / klasor_adlandir / klasor_sil / tasi`. Klasör silinince notlar silinmez. Ekran: klasör ağacı (`ntListeCiz`, `ntKlasorBasi`), klasör başlığında «Düzenle» (bu klasöre not, yeniden adlandır, iki adımlı sil), notu taşımak için üstteki klasör adına basıp çip seçmek ya da klasör başlığına sürüklemek. Arama / etiket süzgeci varken liste düzdür.
- **Sayfa bağlantıları.** Sayfa çipi `a[data-sayfa]` (`amp:not/<kimlik>`): tek tıkla açılır, yazısı hedef notun güncel adıdır (`ntCipleriGuncelle`), hedef yoksa üstü çizili. «Alt Sayfa» (`ntAltSayfa`): yeni not bu notun altında ve aynı klasörde açılır, çipi imlecin olduğu yere konur, üst not kaydedilir. «Sayfa Bağlantısı» (`ntSayfaFormAc`). Notun bağladığı notlar listede (`baglar`): «Bu nota bağlananlar» dosya okumadan çıkar (`ntGeriBagCiz`). Özellikten önce kaydedilmiş notlarda `baglar` not yeniden kaydedilince dolar.
- **Görünüm düzeni (`#not-kok` kapsamlı stil bloğu).** Kalın ayraçlar yerine ince çizgi; notun adı büyük ve kutusuz; başlıktaki düğmeler düz; klasör › üst sayfa, etiketler ve «Yalnız Ben» / «Şablon» tek ince satırda (`.nt-ust-bilgi`); yazı ortada, rahat satır aralığıyla; sol panelde iki satırlık hafif satırlar (ad + kısa tarih, ön izleme; işaretler ve etiketler altta küçük), klasör başlıkları küçük harfli gri başlık. Sınıf adları ve yapı aynıdır.
- **Testler.** Sunucu `ortak_test.py` 31; ekran `notlar14_ui.js` 35 (ağaç, klasör işlemleri, sürükleme, yol çubuğu, alt sayfa, çip, bağlananlar, ortak not, kopya, şablon menüsü).

## Tasarım Tahtası: klasörler, küçük resimli liste, ortak tahtalar, görünüm

- **Sol panel (Notlar'la aynı düzen; klasör yardımcıları ortaktır: `ntKlasorBasi / ntKlasorFormu / ntKlasorAltSatir`, bağlam `TT_KLASOR`).** «Yeni Tahta», «Şablon», «Klasör»; «Tahtalarım / Ortak Tahtalar»; klasör ağacı. Her tahta kayıtlı çiziminin **küçük resmiyle** listelenir (`ttKartYap`, `ttKucukResim`: sunucudan «onizleme», kimlik + son değişiklik zamanına göre saklanır, istekler sırayla gider, boş tahta sorulmaz).
- **Klasör ve işaretler.** Tahtanın adının altındaki satırda klasörü (basınca klasör çipleri: hemen taşınır), «Yalnız Ben» ve «Şablon» (`ttYolCiz`, `ttIsaret`); tahta klasör başlığına sürüklenerek de taşınır.
- **Ortak tahtalar.** Sahibine göre gruplu; açılan tahta salt okunurdur: çizim alana sığdırılmış resim olarak gösterilir (`ttOkuCiz`), araçlar ve kısayollar kapalıdır. «Kopyasını Al» çizimi, zemini ve resimleri kendi tahtalarına kopyalar (`olustur` + `kopya`). «Şablon» menüsü: hazır şablonlar + kendi şablon tahtalarım + ortak şablonlar.
  - Sınır: salt okunur görünümde tahta kaydırılıp yakınlaştırılamaz (resim olarak sığdırılır); ayrıntı için kopyası alınır.
- **Görünüm.** Notlar'daki düzen (ince çizgiler, büyük kutusuz ad, düz düğmeler, hafif liste satırları) tahta sayfasının sol paneline ve başlığına da uygulanır.
- **Testler.** `tasarim16_ui.js` 19 denetim; sunucu `ortak_test.py` (tahta bölümü).

## Ana Sayfa: «Notlar» ve «Tasarım Tahtası» kılavuzu

- **Ne.** Ana sayfadaki «Notlar» ve «Tasarım Tahtası» kartlarının «Ayrıntı»sı artık sayfadaki her düğmeyi anlatır: önce **Sayfanın Düzeni** (numaralı bölgelerle sayfanın haritası; bölgeye basınca o bölümün tablosuna gidilir), sonra her bölge için **«Görünüm | Adı | Basınca Ne Olur»** tablosu (Notlar 77 satır, Tahta 62 satır).
- **Nasıl (`AS_KL`, `asKilavuzCiz`, `asKlOrnek`, `AS_KL_ARAC`; app.js'in sonunda).** Kart açılınca çizilir (sayfa açılışını ağırlaştırmaz), bir kez. «Görünüm» sütunundaki düğmeler sayfadaki gerçek düğmelerin basılmayan kopyasıdır: şerit düğmeleri `NT_SERIT`ten, tahta araçları `TT_ARACLAR` ve `TT_IKON`dan üretilir; sayfadaki simge değişince kılavuzdaki de değişir. Açıklama metinleri elle yazılmıştır.
- **Yeni düğme eklenince.** Şeride düğme eklenip kılavuza yazılmazsa `anasayfa2_ui.js` yakalar (şerit tanımındaki her komut kılavuzda aranır).
- **Testler.** `anasayfa2_ui.js` 14 denetim.


## Notlar: tek araç çubuğu, alt satırda Mod / geri al / yakınlaştırma, biçimi koruyan çeviri

- **Tek araç çubuğu (kullanıcının kararı: «giriş, ekle, düzen, görünüm içindekilerin hepsi tek üst tarafta; geri al, ileri al alt bara; düzen de alta gelebilir»; «yer varken neden iki satır»).** Dört sekmeli şerit kalktı. `NT_SERIT` artık dört bölümdür: `giris` (her zaman görünen TEK satır çubuk), `stil` ve `ekle` (çubuktaki «Stil» / «Ekle» düğmesinden aşağı açılan pencere), `duzen` (alt satırdaki «Mod: Not / Word» düğmesinden yukarı açılan pencere). Pencereler yazının üstüne açılır (yazı alanı yer değiştirmez); bir anda tek pencere açıktır; seçim yapınca, Esc ile, dışarı tıklayınca ya da düğmeye yeniden basınca kapanır (`ntPanelDugme`, `ntSeritSec`). «Stil» düğmesinde imlecin olduğu satırın stili yazar.
  - Çubuk 1.536 piksellik ekranda tek satıra sığacak ölçüdedir (ölçüldü: 925 / 954 piksel); yalnız daha dar ekranda alt satıra sarar (yana kaydırma yok). Satır aralığı listesinin görünen adı «Aralık» (ipucu: «Satır aralığı»).
  - Alt satır (`ntAltKur`): «Sayfa X / N», sayaç, sağda «Mod» düğmesi, «Geri al» / «Yinele», yakınlaştırma (eksi, çubuk, artı, yüzde; Word modunda «Sayfa Genişliği»). «Görünüm» sekmesi kalktı: «%100» yüzdeye basmaktır, «İçindekiler» başlıktaki düğmedir.
  - Düzeltilen hata: mod «Word»e çevrilince «Sayfa Genişliği» düğmesi görünmüyordu (`ntModSec` artık `ntZoomUygula` çağırır).
- **Sayaç (kullanıcının kararı: «z kelime, x karakter / y karakter»).** Her zaman «N kelime · kullanılan / 200.000 karakter» yazar; sınıra %90 yaklaşınca koyulaşır (`.nt-yakin`), sınırda kırmızıdır. Bir not en çok 200.000 karakter alır (`notlar.METIN_EN_UZUN`).
- **«Tam» genişlik.** Yazı alanın ortasında dar bir sütunda başlıyordu (görünüm düzeninde «Tam» 1.120 piksele sınırlanıp ortalanmıştı). «Tam» artık alanın tamamını kullanır; ortalanan seçenekler «Orta» ve «Dar»dır.
- **Biçimi koruyan «Çevir» / «Yazımı Düzelt» (kullanıcının şikâyeti: «aynı tipte çevirmiyor»; öneride `<<<VERI>>>` işaretleri ve tek satıra yapışmış maddeler).** Üç neden vardı: (1) seçili bölüm `Range.toString()` ile gidiyordu, paragraflar ve maddeler tek satıra yapışıyordu; (2) dil modeli veri sınırlayıcılarını cevaba yazınca ayıklanmıyordu; (3) öneri düz metindi, başlık / tablo / kalın kayboluyordu.
  - Sunucu (`notlar._bolumle`, `_bolum_html`, `_bicimli_dm`; `dm(..., icerik=)`): içeriğin İSKELETİ kodda kalır. Her başlık, paragraf, madde ve tablo hücresi numaralı bir satır olarak dil modeline gider; satır içi biçim (kalın, renk, bağlantı) `[[n]]…[[/n]]` işaretiyle taşınır. Kod blokları ve boş paragraflar gitmez. Cevap satır satır iskelete yerleştirilir ve `not_icerik.temizle`den geçer. Bir satırın işaretleri bozuk dönerse yalnız o satırın satır içi biçimi düşer; satır sayısı tutmazsa biçimli yol bırakılır, düz metin yoluna düşülür (ikinci çağrı). Sınırlayıcı işaretleri iki yolda da cevaptan ayıklanır.
  - Ekran (`ntSecim`, `ntDm`, `ntDmCiz`, `ntUygula`): seçili bölümün düz metni satır sonlarıyla, biçimli hali `kaynak_icerik` olarak gider (yalnız `cevir` ve `duzelt`). Yalnız madde seçildiyse liste kabuğu eklenir; tablonun bir parçası seçildiyse biçimli hal gönderilmez. Öneri nota gireceği gibi biçimli gösterilir (`.nt-oneri-bicimli`); «Notun Yerine Koy», «Seçili Bölümün Yerine Koy» ve «Notun Sonuna Ekle» biçimli ekler. Paragrafın bir parçası seçildiyse öneri satır içi konur (paragraf bölünmez).
  - Sınır: canlı dil modeliyle denenmedi (dil modeli taklit edilerek sınandı); satır sayısını tutturamayan bir dil modelinde öneri düz metin olarak gelir.
- **Kılavuz ve asistan.** Ana sayfa kılavuzu yeni düzene göre: «Araç Çubuğu», «Araç Çubuğu · «Ekle» Penceresi», «Alt Satır», «Alt Satır · «Mod» Penceresi», «Alt Satır · Dil Modeli». `rehber.SAYFA_BILGISI` güncellendi.
- **Testler.** Sunucu `bicimli_test.py` 12; ekran `notlar15_ui.js` 17 (biçimli çeviri), `notlar13_ui.js` 43 (tek araç çubuğu, pencereler, alt satır, mod, sayfalama, yakınlaştırma, sayaç, sınır, dar ekran). Eski not testleri pencereler açık halde çalışır.

## Notlar: tablo boyut seçici, kenar denetimleri (Notion mantığı), seçili yazıdan tablo

- **Neden (kullanıcının isteği: «tabloyu kendim sürükleyerek istediğim gibi oluşturabileyim, Notion gibi ekle çıkar rahatlığı olmalı; seçip tablo yap dediğimde tabloya çevirebilmeliyim»).** «Tablo» düğmesi sabit 3 × 3 tablo ekliyordu; satır / sütun eklemek için imleci hücreye koyup araç çubuğuna gitmek gerekiyordu.
- **Boyut seçici (`ntTabloSecCiz`, `ntTabloEkle`; `.nt-sp-tablo`).** «Ekle» > «Tablo» pencere açar: 8 × 10 kareli ızgarada sürükleyerek, tıklayarak ya da ok tuşları + Enter ile boyut seçilir; seçilen boyut ızgaranın altında yazar. İlk satır başlıktır. İmleç bir tablodaysa yeni tablo onun altına konur (iç içe tablo olmaz). «/» menüsündeki «Tablo» eskisi gibi 3 × 3 ekler.
- **Kenar denetimleri (`ntTkKur`, `ntTkYerlestir`, `ntTkSurukleBasla` / `ntTkSurukle` / `ntTkBirak`, `ntTkAyarla`, `ntTkMenuCiz`, `ntTkIslem`; `.nt-tk`).** Fare tablonun üstündeyken ya da imleç tablodayken: altta ve sağda «+» çubuğu (tık: sona bir satır / sütun; sürükleme: birden çok ekler, geri sürükleyince yalnız sondaki BOŞ satır / sütunlar kalkar), köşe tutamağı (ikisi birden), satırın solunda ve sütunun üstünde menü açan tutamak (üste / alta satır, satırı sil; sola / sağa sütun, sütunu sil; başlık satırının üstüne satır eklenmez). Bir sürükleme tek adımda geri alınır.
  - Denetimler notun içeriği DEĞİLDİR: `.nt-sag` içinde, yazı alanının üstünde ayrı bir katmandadır (`pointer-events` yalnız düğmelerde); kayda ve dışa aktarmaya girmezler. Yerleri ekran pikselinden hesaplanır (`ekranOlcegi`), Word modunda ve yakınlaştırmada da tablonun kenarında dururlar; yazı kaydırılınca birlikte kayar, tablo görünümden çıkınca gizlenir.
  - Satır / sütun işlemleri artık ızgaradaki YERE göre çalışan ortak işlevlerdedir (`ntTabloSatirEkle`, `ntTabloSutunEkle`, `ntTabloSatirSil`, `ntTabloSutunSil`, `ntSatirBosMu`, `ntSutunBosMu`); araç çubuğundaki tablo düğmeleri (`ntTablo`) de bunları kullanır. Araya giren birleşik hücreler uzar / genişler. Sınır: 200 satır, 20 sütun (`NT_TABLO_EN_COK`; yalnız ekranda).
- **Seçili yazıdan tablo (`ntYaziSatirlari`, `ntYaziTabloBak`, `ntYaziTablo`).** Seçili satırlar tabloya çevrilir: her satır bir tablo satırı, hücreler ayraçla bölünür. Ayraç çipleri: Kendiliğinden (satırların hepsinde geçen ilk ayraç: sekme, dikey çizgi, noktalı virgül, virgül; yoksa tek sütun), Sekme, Noktalı Virgül, Virgül, Dikey Çizgi. «İlk Satır Başlık» çipi. Olacak tablonun boyutu kodla hesaplanıp düğmenin yanında yazar. Dikey çizgili düz yazı tablosunda kenar çizgileri ve «---» satırı atılır. Sütun sınırı aşılırsa fazla hücreler son hücrede birleşir (yazı atılmaz). Seçimde tablo, kod bloğu ya da görsel varsa çevrilmez (nedeni yazar).
  - Sınır: hücrelere yalnız yazı girer (seçimdeki kalın, renk gibi satır içi biçim taşınmaz). Satır ve sütunları sürükleyerek SIRALAMA (Notion'daki taşıma) yok.
- **Testler.** `notlar16_ui.js` 47 denetim (seçici: fare, sürükleme, klavye; denetimlerin yeri; tık, sürükleme, boş olanı kaldırma; menüler; birleşik hücre; Word modu + yakınlaştırma; kaydırma; yazıdan tablo; dar ekran).

## Notlar: «Normal» ve «Başlık 1 – 3» stillerini düzenleme

- **Neden (kullanıcının isteği: «normal ve başlıkları düzenleme de istiyorum»; «yazı tipi değişik şekillerde var mı, ayarlayabiliyor muyum»).** Stiller sabitti; yazı tipi ve boy yalnız seçili yazıya verilebiliyordu, notun tamamının yazı tipini değiştirmenin yolu yoktu.
- **Ne.** «Stil» penceresinde «Stilleri Düzenle» çipi bir form açar: düzenlenen stil (Normal, Başlık 1, 2, 3; imlecin olduğu satırın stiliyle açılır), yazı tipi (8 yazı tipi), boy (10 – 48), «Kalın», «İtalik», renk çipleri, «Varsayılana Dön». Seçimler hemen etkilidir; pencere düzenleme boyunca açık kalır. Stil kartları stilin görünümünü taşır.
- **Nasıl (`ntStilKuralYaz`, `ntStilKoy`, `ntStilFormCiz`, `ntStilKartlar`, `ntStilAyar`).** Ayar notun düzenindedir: `duzen.stil = { normal | b1 | b2 | b3: { yt, boy, kalin, italik, renk } }`; yalnız varsayılandan farklı olan yazılır (sunucu: `notlar._duzen`, değerler `not_icerik`teki listelerden doğrulanır). Notun İÇERİĞİ DEĞİŞMEZ: görünüm üretilen kurallarla verilir (`<style id="nt-stil-kural">`, yalnız görünen notun kuralları).
  - «Normal» notun temel yazısıdır (yazı alanının kendisine uygulanır): paragraf, liste, tablo ve kendi ayarı olmayan başlıklar onu izler; başlık boyu verilmediyse «Normal» boyuyla orantılı kalır.
  - Öncelik: seçili yazıya elle verilen yazı tipi / boy / renk ve kod bloğunun yazı tipi stilin üstündedir (yazı tipi kuralı `:where` ile düşük öncelikli yazılır).
  - Ortak notta sahibinin stili görünür; «Kopyasını Al» stili de kopyalar. Word / PDF çıktısı: «Normal» gövdeye, başlıklar satır içi stile punto olarak yazılır (`ntDisariStil`).
- **Word modunda punto.** Word modunda boylar belgedeki gibidir (1 pt = 4/3 piksel, kâğıt ölçeğiyle). Seçili yazıya verilen boy da (`data-boy`) Word modunda punto olarak çizilir; önceden piksel olarak çiziliyor, 11 puntoluk gövdenin yanında küçük kalıyordu.
- **Düzeltilen görünüm hatası.** Araç çubuğunda BASILI düğmenin (ör. imleç kalın yazıdayken «K», hizalama) simgesi koyu zeminde koyu renkle çiziliyor, görünmüyordu (görünüm düzenindeki renk kuralı basılı durumu da eziyordu). Basılı düğme artık koyu zemin, açık simge.
- **Sınır.** Stil ayarı «Geri al» (Ctrl+Z) kapsamında değildir (sayfa düzeni ayarları gibi); «Varsayılana Dön» ile kaldırılır. Stil ayarları nota özeldir; bütün notlar için ortak varsayılan stil yok.
- **Testler.** Sunucu `stil_test.py` 6; ekran `notlar17_ui.js` 21 (form, Normal, Başlık 1, kartlar, kayıt, içerik değişmez, çıktı, not değişimi, varsayılana dönme, Word modunda punto, basılı düğme, dar ekran); `notlar14_ui.js`e ortak notta stil denetimi eklendi (36).

## Notlar ve Tasarım Tahtası: ekip kullanımı (yorumlar, ortak alanda yenilikler, ortak tahtada yakınlaştırma, düzen)

- **Neden (kullanıcının isteği: «uçtan uca, kullanıcı gözüyle değerlendir; ekip olarak kullanımı rahatlatacak ne eklenmeliydi, ekle; kullanıcı deneyimini en üst düzeye çıkaracak şekilde organize et»).** İki sayfa bir ekip üyesi gibi baştan sona dolaşıldı. Bulunanlar: (1) paylaşım TEK YÖNLÜYDÜ: ortak notu / tahtayı açan kişi hiçbir tepki veremiyordu (tek yol kopyasını almaktı); (2) ortak alanda neyin yeni olduğu görünmüyordu, her kayda tek tek bakmak gerekiyordu; (3) ortak tahta sabit boyda resimdi, büyük şema okunmuyordu; (4) tahta listesinde arama yoktu (notlarda vardı); (5) başlıktaki işlemler düz bir sıraydı, iki sayfada sıraları farklıydı.
- **Yorumlar (`kisisel_kayit.Defter.yorumlar / yorum_ekle / yorum_sil / yorum_islem`; ekran: `yrmCiz`, `yrmIslem`, `yrmDugme`, `yrmCip`).** Bir kayda (kendi kaydına ya da başkasının ORTAK kaydına) herkes yorum yazar; kayıt salt okunur kalır, içeriği ve «son değişiklik» zamanı değişmez. Yorumlar kaydın SAHİBİNİN klasöründe ayrı dosyadadır (`<bölüm>/yorumlar/<kimlik>.json`); sayı ve son yorum dizin satırında tutulur (`yorum`, `yorum_son`, `yorum_k`; liste ek okuma yapmadan gösterir; ekrana yazanın kimliği değil «son yorum benim mi» gider). Yetki: «Yalnız Ben» yapılmış ya da silinmiş kayda başkası yorum yazamaz, yorumlarını okuyamaz. Yorumu yazan ya da kaydın sahibi siler (ekranda iki adımlı). Sınırlar: yorum 1.000 harf, kayıt başına 200 yorum. Kayıt kalıcı silinince yorum dosyası da silinir.
  - Ekran: başlıkta «Yorumlar · n»; panel başlığın altında açılır (yazan, zaman, metin; altında yazı kutusu, «Gönder» / Ctrl+Enter). Listede «n yorum» çipi; başkasının yazdığı, bakılmamış yorum «yeni» (bakılan an bu tarayıcıda saklanır: `amp_yorum_goruldu`). Yorum yazarken liste yenilense de (kendiliğinden kayıt) yazı kutusu odağını ve taslağını korur. Tahtada yorum yazarken tahtanın klavye kısayolları çalışmaz.
- **Ortak alanda yenilikler (`ortakSekmeYaz`, `ortakYeniMi`, `ortakGeldi`).** Sayfa açılırken ortak liste arka planda okunur; sekmede son bakıştan beri eklenen / değişen kayıtların sayısı yazar («Ortak Notlar · 3 yeni»), listede o kayıtlar «Yeni» işaretlidir. Sekmeye girilince bakılmış sayılır (bakış anı bu tarayıcıda saklanır: `amp_ortak_bakis_not`, `amp_ortak_bakis_tahta`); ilk kullanımda hiçbir kayıt yeni sayılmaz.
- **Tahtalarda arama.** Sol panelde «Tahtalarda ara»: ada göre (ortak tahtalarda sahibinin adına göre de) süzer.
- **Ortak tahtada yakınlaştırma (`ttOkuCiz`).** «−», «Sığdır», «+»: alana sığdırılmış açılır; «+» önce gerçek boy (%100), sonra %150 – %400; alana sığmayan çizim kaydırılır; Ctrl + tekerlek.
- **Düzen.** Başlıktaki işlemler amaca göre gruplu ve iki sayfada aynı sırada (aralarında ince ayraç): kayıt | ekip ve gezinme (Yorumlar, İçindekiler) | kaydın kendisi (Sabitle, Sürümler, Dışa Aktar) | Sil. Sol panelde önce kapsam («Notlarım / Ortak Notlar»), sonra o kapsamda arama.
- **Sınırlar.** Yorumlar anlık değildir (panel açılınca ve işlem yapınca okunur); bildirim yoktur («yeni» işaretleri sayfaya girince görünür); «bakıldı» bilgisi tarayıcıya özeldir (başka bilgisayarda yeniden «yeni» görünür). Yorum bir satıra / şekle bağlanmaz, kaydın tamamına yazılır. Ortak not başkası tarafından yerinde düzenlenemez (değişmedi). Canlı Dataiku'da denenmedi.
- **Testler.** Sunucu `yorum_test.py` 16 (yetki, sadeleştirme, sınırlar, silme, liste işaretleri, kalıcı silme, tahta); ekran `notlar18_ui.js` 19, `tasarim17_ui.js` 16.

## Notlar ve Tasarım Tahtası: yazma ve çizme kolaylıkları, yazıya / şekle bağlı yorum, konuşarak düzeltme, görünüm

- **Neden (kullanıcının istekleri).** «İstediğim her yere tıklayıp oraya yazı yazabilmeliyim» (not kod bloğuyla başlayınca üstüne yazılamıyordu); «yazılan yeri seçip yorum yaz diyebilmeliyim, üstüne gelince yorum gözükmeli, yorumlar ilerleyebilmeli»; «şekilleri aynı hizaya getirme rahatlığı»; «yaptığım tasarıma dil modeli bakıp daha düzgününü üretsin, üzerinde konuşarak ilerleyeyim»; «bunlar gibi başka şeyler de ekle, arayüz daha iyi olsun, Ana Sayfa yazısını da güncelle».
- **Notlar: boş yere tıklayıp yazma (`ntBosTikla`, `ntKenarTus`, `ntParagrafAc`).** Kod bloğunun, tablonun, görselin, alıntının üstündeki / altındaki / arasındaki boşluğa tıklanınca orada boş paragraf açılır; notun başındaki / sonundaki yazısız blokta ok tuşu da dışarıda satır açar. Paragraf yalnız gerektiğinde açılır; tek adımda geri alınır.
- **Notlar: seçim çubuğu (`ntYorumKatKur`).** Yazı seçilince seçimin üstünde (üstte yer yoksa altında) yüzer: kalın, italik, altı çizili, üstü çizili, vurgu, bağlantı, «Yorum Yaz», «Dil Modeli» (istek yalnız seçili bölüm için gider; öneri alttaki satırda). Ortak (salt okunur) notta yalnız «Yorum Yaz». Çubuk notun içeriğine yazılmaz.
- **Notlar: yazıya bağlı yorum, zincir, çözüldü (`kisisel_kayit.Defter.yorum_ekle / yorum_coz`; ekran `ntYorumIsaretle`, `ntYorumNoktada`, `yrmCiz`).** Yorum `alinti` (seçili yazı) ve `sira` (yazının kaçıncı geçişi) ile saklanır; notun içeriği DEĞİŞMEZ, işaret tarayıcının vurgu katmanıyla (CSS Custom Highlight) çizilir. Üstüne gelince balon, tıklayınca yorum yazının sağındaki yan panelde açılır. Yanıtlar `ust` ile zincire bağlanır; «Çözüldü» zinciri kapatır (`cozuldu`), «Çözülenler» çipi gösterir, yeni yanıt zinciri yeniden açar.
- **Notlar: satır tutamacı (`ntBtKur`, `ntBtSurukle`, `ntBtTasi`, `ntBtMenuCiz`, `ntBtTusTasi`).** Üst düzey blokların solunda (tabloda sol üst köşenin dışında) altı noktalı tutamaç: sürükleyince blok taşınır (bırakılacak yer kırmızı çizgi), tıklayınca menü (Yukarı / Aşağı Taşı, Çoğalt, Üstüne / Altına Satır Aç, Sil). Alt+Shift+ok imlecin olduğu bloğu taşır. Liste bütün olarak taşınır; yapışkan notun tutamacı yoktur.
- **Notlar: listeyi gizle, durum çipleri, boş durum.** Başlıktaki liste düğmesi (tahtadakinin eşi) sol listeyi gizler (`amp_not_genis`, tarayıcıda saklanır; yalnız kendi notu açıkken uygulanır). «Sabit» başlıktan alındı: notun durum çipleri adın altında yan yana (Sabit, Yalnız Ben, Şablon); başlıkta yalnız işlemler kalır. Not / tahta seçili değilken son değişen beş kayıt çip olarak çıkar (`gpBosDurum`).
- **Tahta: hizalama kolaylığı (`ttToparla`, `ttKomsuyaUydur`, `ttAyniBoyut`, `ttKilavuzBul`).** Taşırken kenar / orta yakalaması ve EŞİT ARALIK (iki komşunun ortasına ya da komşu aralığı kadar ötesine oturur; aralıklar kısa çizgilerle gösterilir); boyutlandırırken ve yeni şekil çizerken boy / kenar yakalaması; «Toparla» (yakın boyları, hizaları, aralıkları eşitler), «Komşuya Uydur», «Aynı Boyut».
- **Tahta: hızlı bağla (`ttHizliBagla`).** Tek şekil seçiliyken dört yanındaki «+» o yöne aynı boyutta ve biçimde, okla bağlı yeni şekil koyar; yazısı hemen yazılır. Elips / karo şekilden sonra gelen adım kutudur; yer doluysa yeni şekil yana kayar. Ok akış yönündedir. Tek adımda geri alınır.
- **Tahta: şekle yorum rozeti (`ttYorumRozetAc`, `TT.yorumSay`).** Yorumu olan tahta açılınca yorumlar sessizce okunur; açık zinciri olan şeklin sol üst köşesinde rozet görünür, basınca şekil seçilir ve yorumlar o zincirle açılır. Rozet dışa aktarılan çizime yazılmaz.
- **Tahta: konuşarak düzeltme (`tasarim.duzelt` → `es`; ekran `ttOneriDegistir`, `TT.sohbet`, `TT_BICIM_TASI`).** «Şemayı Düzelt» kullanıcının çizimini ve isteğini dil modeline verir; dil modeli yalnız kutuların yazısını ve bağlarını verir, YERLEŞİMİ kod hesaplar. Sunucu yeni kutu → korunan eski kutu eşlemesini (`es`) döner; ekran korunan kutuya eski biçimi (renk, dolgu, kalınlık, yazı tipi ...) taşır. Öneri beklerken yazılan yeni istek BEKLEYEN öneriyi yeniden çizdirir (tahta değişmez); istekler sırayla gösterilir; dil modeli cevap veremezse önceki öneri durur. Öneri, satırlar çizildikten sonra görünüme sığdırılır.
- **Görünüm.** Araç çubuğundaki seçim kutuları («Yazı tipi», «Boy», «Aralık») «Normal» / «Ekle» düğmeleriyle aynı görünümde; alt satırdaki denetimler aynı boyda (yüzde düğmesi taşmıyor); dil modeli kutularının ipucu kısaltıldı (ayrıntı fare ipucunda). Ana Sayfa'daki kart yazıları ve kılavuz (her iki sayfa) yeni özellikleri anlatır.
- **Sınırlar.** Canlı ortamda ve gerçek dil modeliyle denenmedi (ekran testlerinde sunucu taklit edilir). Yorum işareti yazı değişince yazının yeni yerine göre yeniden bulunur; alıntılanan yazı silinirse yorum panelde kalır, yazıda işaret görünmez. Satır tutamacı liste maddelerini ve tablo satırlarını tek tek taşımaz (liste / tablo bütün taşınır; tablo satırları için tablonun kendi tutamaçları vardır). Hızlı bağla döndürülmüş şekilde çıkmaz.

## Notlar: sayfa zemini (defter), tarih ekleme, Markdown; Tahta: milimetrik / izometrik desen, Tab ile bağlı şekil

- **Neden (kullanıcının isteği).** «Notlar için çizgili defter, kareli defter ve tasarım destek arka planı gibi şeyler de ekleyelim, aynı şekilde Tasarım Tahtası için de»; «öteki not ve çizim uygulamalarında olup bizde olmayanları listele, arayüzü bozmadan ekle».
- **Sayfa zemini (`notlar._duzen`: `desen`, `kagit`, `filigran`; ekran `NT_DESEN`, `NT_KAGIT`, `ntSayfaUygula`, `ntSayfaCiz`, `ntSayfala`).** Alt satırdaki «Mod» penceresinde «Sayfa Zemini» (Düz, Çizgili, Kareli, Noktalı, Milimetrik) ve «Kâğıt Rengi» (Beyaz, Krem, Sarı, Mavi, Yeşil, Pembe, Gri); Word modunda «Filigran» (en çok 40 harf). Not modunda desen stil ile çizilir (yazıyla birlikte kayar, yakınlaştırmaya uyar); çizgili defterde kenar çizgisi vardır ve yazı satır çizgilerine oturur (paragraf boşluğu kalkar, başlıklar tam satır katı yüksekliktedir). Word modunda desen, renk ve filigran her KÂĞIDIN içine çizilir (kâğıtlar arası boşluğa taşmaz; sayfalama değişmez). Notla saklanır, ortak notta görünür; notun içeriği DEĞİŞMEZ.
- **Tarih (`ntKomut("tarih" | "saat")`).** Alt+Shift+D bugünün tarihini, Alt+Shift+T tarih ve saati yazar; «/» menüsünde de vardır.
- **Markdown (`ntMarkdown`, `ntMarkdownIndir`).** «Dışa Aktar» > «Markdown (.md)»: başlık, kalın / italik / üstü çizili, iç içe liste, yapılacak listesi, numaralı liste, alıntı, kod bloğu (dil etiketiyle), tablo, ayraç ve bağlantı korunur.
- **Tahta desenleri (`tasarim.DESENLER`, `TT_DESENLER`).** «Milimetrik» (ince ve kalın kareler) ve «İzometrik» (üç yönlü ızgara) eklendi; tahtayla saklanır, dışa aktarılan çizime girer.
- **Tab (`ttTus` → `ttHizliBagla`).** Tek şekil seçiliyken Tab sağına, Shift+Tab altına okla bağlı yeni şekil ekler.
- **Sınırlar.** Sayfa zemini ve filigran ekran görünümüdür: Word / PDF / Markdown çıktısına yazılmaz. Markdown'a görsel, gömülü tahta, renk, yazı tipi ve hizalama girmez. (Çizgiye oturma için aşağıdaki bölüme bakın.)
- **Eklenmeyenler (bilinçli).** Formül / denklem düzenleyici, ses kaydı, açılır (katlanır) bölüm, çok sütunlu düzen, değişiklik izleme, veritabanı görünümü; tahtada yeni şekil türleri (bulut, yıldız, konuşma balonu), tablo şekli, çok sayfalı tahta, katman paneli. Her biri ayrı bir iş kalemidir.
- **Testler (son hal).** Ekran turu: 99 dosya, 2.576 denetim, hata yok (yeni: `notlar21` – `notlar24`, `tasarim19` – `tasarim21`). Sunucu: `zemin_test` 11, `yorum_test` 24, `duzelt2_test` 3, `notlar_test` 164, `tasarim_test` 135, `ortak_test` 31, `rehber_test` 21, `asistan_test` 69, `uc_test` 15, `stil_test` 6, `bicimli_test` 12; hata yok. Ekran testlerinde sunucu ve dil modeli taklit edilir.

## Defter: yazı her zaman çizgiye oturur; eski notlar ve tahtalar «Yalnız Ben» başlar

- **Neden (kullanıcının isteği).** «Bunların sıkıntısı yazılan yerle çizgilerin her zaman kayması; yüzde yüz uyumlu yapamaz mıyız»; «eski notlar ve tahtalar kurulumda Yalnız Ben olsun».
- **Çizgiye oturma: iki katman.** (1) Stil: desenli zeminde her yazı satırı tam BİR satır aralığıdır (`--nt-sp`; başlık 1 – 2 iki satır), satır içindeki farklı yazı tipi / boy / üst simge satırı büyütemez (`line-height: 0`), paragraf ve liste boşlukları sıfırdır; satır aralığından büyük yazı içeren paragrafın satırları iki / üç / dört kat olur (`:has([data-boy])`), büyük yazı üst satıra binmez. (2) Ölçüm: boyu satır aralığının katı OLMAYAN bloklardan (tablo, kod bloğu, görsel, ayraç, alıntı) SONRA gelen blok üst boşluğu artırılarak bir sonraki çizgiye itilir: Not modunda `ntSatirOturt` (`#nt-satir-kural`), Word modunda `ntSayfala` (her kâğıtta yazı alanının üstünden sayılır; sayfaya sığmayan blok sonraki kâğıda geçince de çizgiye oturur). İtme üretilen stil kurallarıyladır; notun içeriğine yazılmaz, kayıt isteği gitmez.
- **Satır aralığı yazıyı izler.** Zeminin çizgi aralığı ile yazının satır yüksekliği AYNI değişkendir; «Normal» stilin boyu değişince (`ntStilKuralYaz` → `--nt-sb`) ve yakınlaştırınca birlikte değişir. Çizgi, yazı tabanının hemen altındadır.
- **Ölçülen sonuç (`notlar25_ui.js`).** Tablo, kod bloğu, ayraç, alıntı, iç içe liste, satır içinde büyük yazı / başka yazı tipi / üst simge ve çok satırlı paragraf içeren notta her yazı bloğunun başı ve boyu ızgarada: en büyük sapma 0,14 piksel (Not), 0,11 piksel (Word); %75 / %110 / %150 yakınlaştırmada, «Normal» boyu büyütülünce, kareli ve milimetrik desende de yarım pikselin altında.
- **Sınırlar.** Desenli zeminde Word modunun ekrandaki sayfa bölünmesi Word / PDF çıktısıyla birebir olmayabilir (paragraf boşlukları ekranda sıfırlanır, çıktıda durur). Tablonun ve kod bloğunun KENDİ içindeki satırlar ızgaraya oturtulmaz (zeminleri dolu olduğu için çizgi arkalarından görünmez). Bir paragrafın ortasına konan görsel o paragrafın kalanını kaydırır; sonraki blok yine çizgiye oturur.
- **Eski kayıtlar (`kisisel_kayit.Defter._dizin`, `yaz`).** Listede `"pay"` işareti olmayan kayıt ortak alandan ÖNCE yazılmıştır ve «Yalnız Ben» sayılır: başkası listede görmez, açamaz, yorum yazamaz. Karar OKURKEN verilir (ayrı bir geçiş adımı yoktur; sahibi kurulumdan sonra hiç girmemiş olsa da eski kayıtları gizlidir) ve listenin ilk yazılışında kalıcı olur. Yeni kayıt `"pay"` ile yazılır ve eskisi gibi ortak alanda başlar; sahibi eski kaydı «Yalnız Ben» çipini kaldırarak paylaşır. `"pay"` ekrana verilmez.
- **Testler.** Sunucu `gecis_test.py` 24 (not ve tahta: gizlilik, açamama, yorum yazamama, yeni kayıt, kalıcılık, işareti kaldırma, değiştirme, silip geri getirme, hiç girmemiş kullanıcı); ekran `notlar25_ui.js` 13.

## Notlar: defter desenleri kaldırıldı; formül, bölüm daraltma; Tahta: yıldız, konuşma balonu, bulut

- **Neden (kullanıcının isteği).** «Çizgili, kareli gibi şeyleri kaldıralım, kötü görünüyor; ama öteki uygulamalarda olup bizde olmayanlardan mantıklı bulduklarını ekleyelim»; «otomatik LaTeX formülü gibi bir şey ekleyebilir miyiz».
- **Kaldırılan: defter desenleri ve çizgiye oturma.** Notlardaki «Sayfa Zemini» (Çizgili, Kareli, Noktalı, Milimetrik) ve ona bağlı satırı çizgiye oturtma kodu (`ntSatirOturt`, `--nt-sp`) tümüyle çıkarıldı; yukarıdaki iki bölümde anlatılan desen ve çizgiye oturma ARTIK YOKTUR. `notlar._duzen` `desen` alanını tanımaz (eski kayıtta dursa da okunurken atılır; notun içeriği etkilenmez). KALANLAR: «Kâğıt Rengi» ve Word modunda «Filigran». Tasarım Tahtası'nın desenleri (noktalı, çizgili, kareli, milimetrik, izometrik) duruyor.
- **Formül (`ntLatexMathml`, `ntFormulCiz`, `ntFormulOto`, `ntFormulAc`; sunucu `not_icerik`: `span[data-formul]`).** Yazının içinde iki «$» arasına LaTeX yazılıp ikinci «$» basılınca yazı formüle döner; «Ekle» > «Formül» ve «/formül» boş kutuyla açar; formüle tıklayınca kaynağı düzenlenir (canlı ön izleme, «Uygula», «Sil», «Vazgeç»). Çeviriyi KENDİ kodumuz yapar (LaTeX alt kümesi → MathML; dışarıdan kütüphane yok, dil modeli yok): kesir, üs / alt simge, karekök, toplam / çarpım / integral, limit, Yunan harfleri, karşılaştırma ve ok işaretleri, işlev adları, vurgu (şapka, çizgi, vektör), ayraçlar. Notta yalnız KAYNAK saklanır (`<span data-formul="...">`); çizim açılışta yapılır. Tanınmayan komutta formül çizilmez, nedeni kutuda yazar, kaynak kaybolmaz.
- **Formülün sınırları.** Matris, hizalı / çok satırlı denklem (`\begin`) ve kendi komutunu tanımlama yoktur; bir formül en çok 400 harftir. Word çıktısında formülün KAYNAK yazısı çıkar (Word MathML'i bu yolla almaz), PDF'te formülün kendisi, Markdown'da «$kaynak$». MathML çizimi tarayıcıya bağlıdır (güncel Chrome / Edge çizer; çok eski sürümde kaynak yazı görünür). Dil modelinin «Çevir» / «Düzelt» önerisi formül yazısını değiştirebilir; öneri eklenmeden önce okunmalıdır.
- **Bölümü daraltma (`ntKatUygula`, `ntKatDegistir`, `ntKatBolum`, `ntKatGoster`; `localStorage` `amp_not_kat`).** Fare başlığın üstündeyken solunda çıkan üçgen ya da satır tutamacı menüsündeki «Bölümü Daralt» / «Bölümü Aç» başlığın altını (aynı ya da daha üst düzeydeki bir sonraki başlığa kadar) gizler; başlığın sonunda «⋯» görünür. Yalnız GÖRÜNÜMDÜR: kayda ve çıktılara bölümün tamamı girer, kapalı başlıklar o tarayıcıda hatırlanır (başka bilgisayarda açık gelir). «İçindekiler»den gizli bir başlığa gidilince ya da imleç gizli bir bloğa girince bölüm kendiliğinden açılır; daraltılmış başlık taşınınca / çoğaltılınca / silinince bölümü de onunla gider. Word modunda gizli bloklar sayfalamaya girmez.
- **Yeni şekiller (`tasarim.SEKILLER`; ekran `TT_YILDIZ`, `TT_BULUT`, `ttSekilKose`, `ttSekilGeo`, `ttIcKutu`, `ttMetinYuk`).** «Öteki şekiller» menüsüne Yıldız (önemli), Konuşma Balonu (açıklama) ve Bulut (dış sistem) eklendi. Ötekiler gibi yazı alır, boyanır (düz / tarama / nokta dolgu), döner, el çizimi tarzında çizilir, oklara bağlanır (ok ucu şeklin gerçek kenarında durur), «Şekil» satırından başka şekle çevrilir, dışa aktarılan çizime girer. Yazı şeklin GÖVDESİNE yerleşir (yıldızda iç beşgen, balonda kuyruğun üstü); sığmazsa şekil aşağı uzar. Dil modeline giden şemada üçü de düz «kutu» sayılır. Bu şekillerden Tab / «+» ile bağlanan yeni şekil dikdörtgendir.
- **Öteki düzeltmeler.** Ana Sayfa'daki Notlar girişinde kalan «çizgili, kareli ya da milimetrik deftere çevirin» cümlesi ve rehberdeki «Sayfa Zemini … çizgiye oturur» anlatımı çıkarıldı (özellik kaldırıldığı için yanlıştı). Rehberin sayfa bilgisi sınırı (`BILGI_SINIRI`) 22.000'den 26.000 harfe çıkarıldı: Notlar anlatımı büyüdüğü için sonu kesiliyordu.
- **Eklenmeyenler (bilinçli).** Çok sütunlu düzen, veritabanı görünümü, değişiklik izleme, dipnot, ses kaydı, el yazısı; tahtada tablo şekli, çok sayfalı tahta, katman paneli. Her biri ayrı bir iş kalemidir.
- **«Ekle» penceresi tek satır.** «Formül» düğmesi eklenince pencere iki satıra düşmüştü (tam turda yakalandı); büyük düğmelerin yan boşluğu azaltıldı, on bir düğme yeniden tek satırda.
- **Testler (son hal).** Ekran turu: 102 dosya, 2.583 denetim, hata yok (yeni: `notlar25` formül 25, `notlar26` bölüm daraltma 15, `tasarim22` şekiller 21). Sunucu, değişen modüllerin testleri: `sekil_test` 8, `tasarim_test` 135, `notlar_test` 164, `rehber_test` 21, `asistan_test` 69, `asistan_gorsel_test` 21, `zemin_test` 11, `gecis_test` 24, `formul_test` 6, `ortak_test` 31, `yorum_test` 24, `duzelt2_test` 3, `stil_test` 6, `bicimli_test` 12, `uc_test` 15; hata yok. Sunucu testlerinin TAMAMI bu turda bitirilmedi (akış testleri uzun sürdüğü için durduruldu; biten 34 dosyada hata yok; Spark gerektiren testler koşulmadı). Ekran testlerinde sunucu ve dil modeli taklit edilir; canlı ortamda ve gerçek dil modeliyle denenmedi.

## Sayfa kaymasın: yüzen mesajlar ve araçlar; «Toparla» düzeltmesi; Ctrl ile çoklu seçim

- **Neden (kullanıcının bildirimi).** «Toparla'ya basınca sayfayı aşağı indiriyor, sonra düzeltiyor»; «nasıl hizalı, hiza falan yok»; «Ctrl ile birden fazla seçim yapamıyorum»; «buna benzer hatalar varsa onlar da olmamalı: işini bozan, sürekli engelleyen bir şey olmasın».
- **Kök neden (kayma).** Hata / bilgi mesajı sayfanın EN ÜSTÜNE, başlığın üstüne akışın içinde yazılıyordu: mesaj çıkınca bütün sayfa 44 – 63 piksel aşağı iniyor, 3,5 saniye sonra geri çıkıyordu. Aynı desen ölçülerek tarandı (her eylemden önce / sonra başlık, ad satırı, yazı / çizim alanı ve içerikteki blokların konumu karşılaştırıldı).
- **Bulunan ve giderilen kaymalar.** Tasarım Tahtası: «Toparla», «Biçimi kopyala» ve her hata mesajı (bütün sayfa); «Yorumlar» (çizim 278 piksel aşağı iniyordu). Notlar: imleç TABLOYA ya da KOD BLOĞUNA girince (yazı 28 piksel), bağlantı / renk / tahta formları, görsel yüklenirken çıkan bilgi satırı, hata mesajı (bütün sayfa 63 piksel), «İçindekiler», «Dışa Aktar», «Bul» çubuğu. Gösterge Paneli: hata mesajı.
- **Yüzen bildirim (`yzBildirim`, stil `.yz-bildirim`).** Mesajlar içeriğin ÜSTÜNE biner, yer kaplamaz: Notlar ve Tasarım Tahtası'nda sağ kutunun alt ortasında, Gösterge Paneli'nde ekranın alt ortasında (`.yz-sabit`). Bilgi kendiliğinden kalkar (uzun mesaj daha uzun durur); hata, çarpı düğmesine (`.yz-kapat`) basılana ya da sonraki başarılı işleme kadar durur.
- **Notlar: yüzen araçlar (`.nt-yuzen`, `ntYuzenYer`).** Bağlam satırı (`.nt-arac-ek`: tablo / kod / görsel / yapışkan not araçları), bağlantı, renk, tahta, sayfa formları ve yükleme bilgisi yazı alanının ÜST kenarında yüzer. Yazının üst boşluğu araç satırı kadardır (notun ilk satırı kapanmaz); imleç tam orada kalacaksa araçlar alt kenara iner ve imleç yeniden altında kalmadıkça yer değiştirmez. «İçindekiler» ve «Dışa Aktar» açılır penceredir («Dışa Aktar» dışarı tıklanınca kapanır); «Bul» çubuğu yazının ALTINDA açılır (yazı alanı alttan kısalır, yazının yeri değişmez). Katman sırası: tutamaçlar 4 < yüzen araçlar 5 < araç çubuğu ve pencereleri 6 < seçim çubuğu 7 < «/» menüsü 8 < formül kutusu 9.
- **Tahta: yorum paneli (`yrmTahtaYer`).** Çizimin SAĞINDA, çizimin üstüne binerek açılır (çizim alanının boyunda); çizim yerinden oynamaz.
- **«Toparla» (`ttToparla`).** Eski kural yalnız ortaları çok yakın (küçüğün eninin %35'i) şekilleri hizalıyordu; bildirilen iki kutu bu eşiğin dışındaydı, hiçbir şey yapılmıyor ve YANLIŞ olarak «Şekiller zaten hizalı» yazıyordu. Yeni kural: iki şekil aynı sütundadır, ortaları yakınsa YA DA alt alta durup (dikeyde örtüşmeden) yatayda en az küçüğün eninin dörtte biri kadar örtüşüyor ve enleri benzerse (küçüğü büyüğünün en az %60'ı); satır için aynısı. Birbirine bağlı şekiller bir kümedir, ortalarının ortalamasına hizalanır. Hizalama şekilleri ÜST ÜSTE bindirecekse küme geri alınır (yalnız ortası yakın olanlar hizalanır). Tahtada yalnız iki şekil varsa ve hiçbir ilişkileri yoksa baskın yöne göre hizalanırlar. Mesaj: değişen varsa sayısı; hizalanabilir küme var ama değişen yoksa «Şekiller zaten hizalı»; hiç küme yoksa «Birbirine yakın duran şekil yok …» (ne yapılacağını söyler).
- **Ctrl ile çoklu seçim.** Ctrl (Mac'te Cmd) + tık, Shift + tık gibi seçime ekler / seçimden çıkarır; Ctrl basılıyken boş yerde sürükleme alandakileri seçime ekler.
- **Görsel kusurlar.** Açık «İçindekiler» düğmesinin üstüne gelince yazısı kayboluyordu (düzeltildi); yan yorum panelinde çipler iki satıra bölünmüyor.
- **Bilinçli bırakılanlar.** Notlar'da yorum paneli yazının yanında açılır ve yazıyı daraltır (yazı ile yorum birlikte görünsün diye; kullanıcı açar). Dil modeli önerisi ve «Şemayı Açıkla» sonucu alt satırı yukarı doğru büyütür: yazı / çizim alanı alttan kısalır, içerik yerinden oynamaz.
- **Testler (son hal).** Ekran turu: 104 dosya, 2.668 denetim, hata yok (yeni: `notlar27` 16: Notlar'da kayma ölçümü; `tasarim23` 21: tahtada kayma, «Toparla», Ctrl ile seçim, yorum paneli). Tur bu değişikliklerde üç eski beklentiyi (yorum panelinin yeri, başlığa gidince kaydırma payı) ve bir GERÇEK kusuru yakaladı: yüzen araçlar «Ekle > Tablo» penceresinin üstüne biniyordu (katman sırasıyla düzeltildi). Sunucu: `rehber_test` 21, `asistan_test` 69; hata yok. Önceki bölümde yazan «2.583 denetim» sayımı bir dosyanın 48 denetimini saymamıştı (doğrusu 102 dosya, 2.631). Ekran testlerinde sunucu ve dil modeli taklit edilir; canlı ortamda denenmedi.

## Adım günlüğü: onaylanan adım kendiliğinden nota düşer

- **Neden (kullanıcının isteği).** «Onaylanan adım kendiliğinden nota düşsün»: karar kaydı modelin yanında dursun.
- **Sunucu (`notlar.adimlari_gunluge_yaz`, `gunluk_notlari`, `_gunluk_girdisi`; `backend.py` `/mesaj`).** Bir tur adım tamamlarsa (`durum["_tamamlananlar"]`; son adımda «bitti»ye o turda geçildiyse o adım da) her adım çalışmanın «Çalışma N Günlüğü» notunun SONUNA eklenir: başlık (adımın kodu ve adı), «Onaylandı: gün.ay.yıl saat:dakika», altında çalışmanın kaydından çıkan «yapılanlar» (`calisma_ozeti.fazlar`; «Çalışma Özeti Ekle» ile aynı kaynak). Dil modeli YOK; adımın sohbet metni yazılmaz. Not kayıtta `gunluk: {calisma, olusturma, sira}` ile işaretlidir (liste satırında da durur; istemciden kurulamaz).
- **Kurallar.** Günlük ilk onayda açılır ve «Yalnız Ben» başlar. Kullanıcının araya yazdıkları korunur (yeni girdi yalnız sona eklenir). Adım yeniden onaylanırsa yeni girdi eklenir. Günlük silinmişse sıradaki onayda yeniden açılır. Not karakter sınırına dayanırsa devamı «... (2)» notunda sürer. Aynı numara silinip yeniden verilmiş çalışma eski günlüğe yazmaz (`olusturma`). Numarası olmayan çalışmada yazılmaz. Günlük yazılamazsa adım DURMAZ (hata kayda düşer). Aynı tur yeniden gönderilirse ikinci kez yazılmaz.
- **Ekran (`ntGunlukDegisti`).** Günlük notu açık dururken girdi yazılırsa: Notlar görünüyorsa aynı girdi açık yazının sonuna da eklenir (yazılanlar kaybolmaz, sıradaki kayıt girdiyi de taşır); görünmüyorsa not bırakılır ve Notlar'a dönülünce sunucudan yeniden açılır (eski hal yeni girdiyi ezmesin).
- **Bilinen sınır.** Kapatma ayarı yoktur (istenirse eklenir). Onayın geri alınması günlüğe yazılmaz. Saat sunucunun saatidir.
- **Testler.** Sunucu `gunluk_test` 18, `gunluk_uc_test` 8 (`/mesaj` ucu, çevresi taklit); ekran `notlar28` 10; hata yok. Canlı ortamda denenmedi.

## Baz tablo planı: bütün kaynak tablolardan kimlik × dönem baz tablosu (kodla ya da dil modeliyle)

- **Neden (kullanıcının isteği).** Kaynak tablolar verildikten sonra, dil modelinin ağırlıklı kullanıldığı ve var olan akışın içinde kalan bir yolla tabloların birleştirilip TEK baz tablonun ve sözlüğünün kurulması: kimlik × dönem düzeyinde, zaman pencereli kolonlarla (veride saat varsa son birkaç saatten 24 saate; 1 / 3 / 7 gün; aylar). «Yalnız left join yeterli değil»: tabloların birleşmesinden doğan bilgi de (ör. «önce havale sonra EFT») üretilmeli. Oran / fark / değişim türü türevler İSTENMEDİ (model akışındaki değişken üretimi onları kurar).
- **Ekran.** «Birleştirme» sekmesinin 02 (öneri) bölümünde iki düğme: «Kodla Planla» (dil modeli yok) ve «Dil Modeliyle Planla». Plan, var olan öneri tablosunda adım adım görünür (özet başlığı «Kodun Planı» / «Dil Modelinin Planı»); «Alınabilen Adımların Hepsini Ekle» ile sayfanın adımlarına eklenir, adımlar denetlenir, baz tablo ve sözlüğü var olan düğmelerle oluşturulur. Yeni bir akış ya da yeni bir kayıt biçimi YOK: plan, kullanıcının elle de kurabileceği adımları üretir.
- **Planlayıcı (`fe_agent/baz_plan.py`).** `gercekler` kolon özetlerinden tabloları sınıflar: gözlem (hedef taşıyan; satırları o belirler), olay, dönemlik (YYYYAA), varlık (hesap / kart gibi alt kimlik), çoklu kayıt (tarihsiz), kimlik (kimlik başına tek satır), kod / tanım, bağsız, boş. Ana kimlik rollerden gelir (yoksa kodla seçilir ve not düşülür); kimliği taşımayan tablo tekil ortak anahtarla başka tablodan kimlik alır (köprü). `kod_plani` kodun planını kurar; `plan_birlestir` dil modelinin seçimlerini DOĞRULAYARAK üstüne işler; `_Derleyici` planı adımlara çevirir; `kur` değişken sayısı sınırı aşılmayacak biçimde genişliği seçer (geniş → orta → dar); `yaz` sonucu öneri olarak kaydeder (`kaynak_sayfa` işlemi `baz_plan_yaz`).
- **Çift dikiş (dil modeli seçer, kod denetler).** Dil modeli SQL yazmaz, sayı hesaplamaz: yalnız seçer (dönem düzeyi ve dahil / hariç, ızgara, genişlik, tablo sınıfı, olay tarihi, ölçülecek kolonlar, ayrı sayılacak değerler, alt kimlikler, «önce X sonra Y» kolonu, pencereler, bütün geçmiş, taşınacak kolonlar, tablolar arası olay akışı). Her seçim kodla doğrulanır; geçmeyen seçim ALINMAZ ve nedeniyle yazılır; reddedilenler dil modeline BİR KEZ geri verilir; dil modeli hiç yazamazsa ya da cevabı işlenemezse KODUN PLANI kalır (nedeni yorumda). Değerler yalnız kolon özetindeki değerlerden ya da kullanıcının yazdıklarından seçilebilir; pencere yalnız hazır seçeneklerden ya da kullanıcının yazdığı sayılardan.
- **Baz tablonun satırı.** Gözlem tablosu varsa onun satırları; yoksa «işlemi olan her kimlik × dönem» ya da «her kimlik × her dönem» (çapraz birleştirme; işlemi olmayan dönem de satır olur). Tarih taşıyan tablo yoksa satır yalnız kimliktir. Dönem aylık ya da günlüktür.
- **Üretilenler (tablo başına).** Olay tablosu: saat / gün / ay pencerelerinde ve istenirse bütün geçmişte satır sayısı, toplam, ortalama, en küçük, en büyük, standart sapma, işlem yapılan gün / ay sayısı, en yeni / en eski işlem, en yeni işlemdeki değer, farklı alt kimlik sayısı, karşı taraf sayıları, işlemler arası süre; kategorik değerler, günün saati, hafta sonu, eksi / artı / büyük tutar dilimleri, metin konuları ayrı ayrı; «önce X sonra Y» (bir önceki işlemin türü × bu işlemin türü) ve «hemen ardından» (60 dakika içinde). Dönemlik tablo: ay pencerelerinde ortalama, en küçük, en büyük, toplam. Varlık tablosu: dönemin bitimine kadar var olanların sayımı. Kimlik tablosu: seçilen kolonlar aynen; tarihlerinden «kaç gün önce».
- **Tabloların birleşmesinden doğan bilgi.** (1) Kod / tanım tablosunun kolonu olay satırına eklenir ve süzgeç olur (ör. üye işyerinin sektörüne göre sayım); iki kod tablosunda aynı adlı kolon ayrı tutulur. (2) Köprü: kimliği başka tablodan gelen olaylar. (3) TABLOLAR ARASI OLAY AKIŞI (`_akis_plani`, `_Derleyici.akis`): olay tarihi aynı biçimde olan olay tablolarının (en çok 5) satırları alt alta eklenir, kimliğin bütün olayları tek zaman sırasına dizilir; «önce A tablosunda sonra B tablosunda» sayıları (iki yön ayrı kolon), 60 dakika içinde art arda gelenler, kaç farklı tabloda hareket olduğu, herhangi bir tabloda hareket olan gün sayısı, tablo ayırmadan olaylar arası süre üretilir. Aynı anda iki tabloda olay varsa sıra tablo adına göredir (her motorda aynı sonuç); saat taşımayan tablo varsa süre gün olarak hesaplanır ve not düşülür.
- **Motor ekleri (hepsinin SQL ve pandas ikizi var).** Saat pencereleri (1 – 744 saat); referans «dönemin bitimi» (`referans.sonu`); «bütün geçmiş» penceresi; yeni süzgeç türleri sayı aralığı ve iki kolonu karşılaştırma; «her değişkende süzülsün» boyutu; ölçüler standart sapma ve en yeni işlemdeki değer; düzeltme adımında sıra kolonları (bir önceki işlemin değeri, bir önceki işlemden bu yana süre; aynı andaki işlemlerde süre 0) ve günlük dönem; birleştirmede «çapraz» ve «alt alta ekle» (UNION ALL; eşleşen kolonlar, satırın geldiği kaynağı yazan kolon; `_altalta_sql`, `_altalta_pandas`, `kokenler`); adım sınırı 80. Oracle, SQL Server, PostgreSQL ve Spark için ayrı yazımlar (gün içi saniye, geniş sayı, ondalıklı bölme, standart sapma).
- **Hedef sızıntısına karşı.** Gözlem tablosunda dönem varsayılan olarak HARİÇTİR. Gözlem tarihinin hangi kolon olduğu TAHMİN EDİLMEZ: birden çok tarih adayı varsa plan kurulmaz, Dönem rolü istenir. Günlük dönemde aylık (YYYYAA) tablo yalnız ay pencereleriyle, referans ayı hariç okunur. Referanstan sonraki olay hiçbir pencereye girmez (gözlem ANI düzeyinde sınandı). Tarihsiz bilgilerin (kimlik tablosunun kolonları, kod tablosundan eklenen kolonlar, kimlik eşlemeleri) BUGÜNKÜ değerle bütün dönemlere taşındığı notla söylenir.
- **Sınırlar ve notlar.** Değişken sınırı 3.000; hedef veritabanı Oracle / SQL Server ise 950, PostgreSQL ise 1.500 (tablo kolon sınırları). Sorgu derinliği 28 düzeyi aşarsa not düşülür (son birleştirme ikişerli ağaçtır; derinlik parça sayısının logaritması kadar artar). Adım sınırı aşılırsa plan YARIM kurulmaz, ne yapılacağı söylenir. Plana girmeyen her tablo (boş, bağsız, ikinci gözlem tablosu, kullanılmayan kod tablosu, tipi uyuşmayan kimlik) nedeniyle not düşülür.
- **Kolon adları.** Adı sorguya yazılamayan kolon (boşluk, tire, Türkçe harf içeren ad ya da SELECT / ORDER / GROUP gibi ayrılmış sözcük) plana girmez ve not düşülür; planın kalanı kurulur (önceden bütün baz tablo hatayla duruyordu). Bunun için kolon seçimi olan düzeltme adımı kaynaktan yalnız GEREKEN kolonları okur (`duzelt_sql`; çıktı aynı, sorgu daha dar). Kimlik ya da olay tarihi kolonunun adı böyleyse o tablo kullanılamaz; kaynakta yeniden adlandırılmalıdır.
- **Sözlük.** Üretilen her değişkenin açıklaması kodla yazılır; olay akışı değişkenlerinde açıklamaya hangi tabloların olaylarının sayıldığı eklenir (`tarif.kapsam`) ve KAYNAK kolonunda alt alta eklenen BÜTÜN tabloların kolonları yazar.
- **Bağımsız denetim (iki tur).** İlk tur 25 bulgu verdi (16'sı çalıştırılarak doğrulandı): iki sızıntı riski, köprüde ham hata, kullanılmayan adım, aynı adlı kod kolonları, yanlış kimlik eşlemesi, dil modeli girdisinin biçimleri, pencere aralıkları, Spark'ta DECIMAL bölme, eşit zamanda sıra, sessizce düşen tablolar ve ötekiler. Biri dışında hepsi kapatıldı ve `denetci_test` ile sabitlendi; kalan: Oracle'da TIMESTAMP WITH TIME ZONE kolonu yerel saate çevrilmeden okunur (bilinen sınır). İkinci tur yalnız «alt alta ekle» türüne ve olay akışına baktı: 9 doğrulanmış, 5 şüpheli bulgu. Doğrulananlar: sayı kolonu tarih kolonuyla alt alta eklenince sessizce 1970 tarihine dönüyordu; saat dilimi taşıyan kolonda saat kayıyordu; tek bir uzak tarih (9999 yılı) akışı ham hatayla düşürüyordu; akış adım sınırını aşınca bütün plan kurulamıyordu; kayıtlı sol değer, sonradan beliren kaynak kolonunu eziyordu; soldaki sıradan bir kolonun adı kaynak kolonu sayılıyordu; denetim tipi uyuşmayan kolonu görmüyordu; plan metni kurulmayan akışı duyuruyordu; dönemsiz planda «en son tarih» yanlış tablodan yazılıyordu; kolon sınırı yalnız akış yüzünden aşılabiliyordu. Şüpheliler: eşit zamanda sıranın veritabanının harf sıralamasına bağlı kalması (kaynak değerleri artık yalnız büyük harf ve rakam), birleşimin tipini ilk daldan alan veritabanında sabit metnin kesilmesi (her dalda aynı tipe çevrilir), yazarken imlecin kaybolması, adı yazılmayan kolonun değerlerinin sessizce atılması, sözlük ayrıntıları. Hepsi kapatıldı ve `denetci3_test` ile sabitlendi. Akışın temel sayıları ikinci turda hiçbir zor veride (boş kimlik / tarih, aynı an, tekrar, karışık tarih tipleri, gerçek Spark) bozulmadı.
- **Dünyada yapılanlarla ilişkisi.** İlişkisel veriden otomatik değişken üretimi (Deep Feature Synthesis), ilişkisel veritabanı karşılaştırmaları (4DBInfer), dil modeliyle değişken önerisi (CAAFE) ve anlık doğru birleştirme (point-in-time join) çalışmalarının ortak dersleri uygulandı: ilişki yolu boyunca toplama, referans anından sonrasını görmeme, dil modelini seçici olarak kullanıp her seçimi kodla doğrulama.
- **Bilinen sınırlar.** Gerçek dil modeli çağrısı yapılmadı (testlerde cevap taklit edildi). Oracle, SQL Server ve PostgreSQL sorguları yalnız sözdizimi olarak ayrıştırıldı, çalıştırılmadı. Her kimlik × dönem satırına kimliğin bütün olayları eklenip pencereler sonra süzülür: çok büyük olay tablosunda ara sonuç (dönem sayısı × olay) büyür. Tek ölçüm (yerel Spark, 2 çekirdek, makine başka işlerle meşgulken): 2.000 kimlik × 12 ay (24.000 satır), üç olay tablosunda toplam 350 bin olay, 1.442 değişken, 38 adım → 581 saniye; süre olay sayısı × dönem sayısı × değişken sayısıyla büyür, çok büyük veride dar genişlik seçilmelidir. Daha büyük veride ölçülmedi. Metin olarak tutulan tarih önce tarihe çevrilmelidir (not düşülür). Adı sorguya yazılamayan kolonlar tırnaklanmaz, plandan çıkarılır. Olay akışına olay tarihi farklı biçimde olan tablolar birlikte girmez. Ortanca / yüzdelik, en sık kategori ve en yeni işlemin kategorisi üretilmez. Hep boş ya da sabit çıkan değişkenleri son denetim bildirir, kendiliğinden atmaz. Verinin ilk dönemlerinde uzun pencereler eksik geçmişle hesaplanır (not düşülür).
- **Testler.** Hepsinde SQL (sqlite) = pandas = BAĞIMSIZ kaba hesap, üretilen her değişken için karşılaştırılır. Sunucu, baz tablo planı: `senaryo1_test` 12 (dört tablo), `senaryo2_test` 22 (gözlem tablosu, köprü, tek tablo, tarihsiz, günlük dönem, kirli veri, bileşik kimlik, hata durumları), `senaryo3_test` 18 (dil modeli yolu: geçerli, kötü niyetli, yeniden sorma, arıza), `senaryo4_test` 6 (adım denetimleri ve son denetim), `senaryo5_test` 9, `senaryo6_test` 30 (gözlem anı sınırı, yedi tablo, kenar durumlar), `akis_test` 21 (tablolar arası olay akışı), `altalta_test` 24, `saat_test` 32, `sira_test` 16, `denetci_test` 29 ve `denetci3_test` 26 (iki denetim turunun bulguları ve kolon adları), `lehce_test` 13 (üretilen sorgu Oracle, SQL Server, PostgreSQL ve Spark ayrıştırıcısından geçer; yaklaşık 480 bin karakter, 1.375 kolon), `spark_senaryo_test` 7 (GERÇEK yerel Spark = pandas = kaba hesap; yedi tablolu senaryo ve olay akışı dahil). Gerileme: `baz_denetim_test` 22, `baz_oneri_test` 42, `birlestirme_test` 41, `donusum_test` 73, `tarif_test` 42, `uretim_test` 54, `sade_ozet_test` 27, `ozet_aday_test` 31, `yeni_kolon_test` 14, `kaynak_test` 104, `rehber_test` 21, `asistan_test` 69; öteki dokuz Spark testi; hata yok. Ekran turu: 107 dosya, 2.711 denetim, hata yok (yeni: `plan_ui` 9, `plan_form_ui` 24). Öteki sunucu testleri de koşuldu: 116 dosyanın 116'sı hatasız bitti. Model akışının ağır testleri (`saglam2`, `defter2`, `kesif`, `nesil`, `yeni_kod2`, `evrim`, `hiz`, `h2o`) aynı anda koşulunca 40 dakikalık süre sınırına takıldı; tek tek koşulunca hepsi hatasız bitti (sınama düzeneğinin yükü, ürün kusuru değil). Canlı ortamda denenmedi.
- **Yan bulgu (Spark'ın yeni sürümleri).** Tur, baz tablo planıyla ilgisi olmayan eski bir hatayı da gösterdi: Spark 4'ün varsayılan katı kipinde metinden tarihe çevirme, tek bir bozuk değerde bütün işi hatayla durduruyordu (`duzenleme._spark_ifade`: tarih parçası, gün farkı; `amp_spark._yerel_ifade`: tarih desenleri). Artık «try» işlevi varsa o kullanılır ve bozuk metin boş olur (pandas ikiziyle aynı); eski Spark sürümlerinde davranış değişmez. `turet_tur_test` 22, ilgili 12 test hata yok. `profil_test`in kendi veri kurma satırı da düzeltildi (ürün kodu değişmedi).

## Kaynak tablolar: eşleşmeyen satır seçeneği, Birleştirme'de hazırlanmış tablo, yön önerisi

Kullanıcının gerçek tablolarıyla (olay düzeyinde çok büyük bir işlem tablosu + her kimlik için tek satırlı, hedefi taşıyan bir tablo) çıkan dört eksik kapatıldı. Dördüncüsü (dil modeli yorumunun dayanağı) «Dil modelinin tablo yorumu: «Kolonlar Arası Bulgular» ve kanıt denetimi» bölümündedir.

- **«Eşleşmeyen satır» seçimi (`duzenleme.py`, `hazirlik.py`).** «Başka tablodan kolon» adımına iki çipli tekli seçim: «Boş Kalsın» (varsayılan; eskisi gibi left join, satır sayısı değişmez) ve «Tablodan Çıkarılsın» (adımda `"yalniz_eslesen": true`; inner join: eşleşme kolonlarının değeri öteki tabloda olmayan satır çıkar, yalnız iki tabloda da olan değerler kalır). Alınan kolona «dolu» filtresi koymaktan farklıdır: o, karşılığı olan ama alınan değeri boş olan satırı da çıkarır. Seçim satır satırdır (satır, anahtarı öteki tabloda varsa kalır): filtreden önce ya da sonra yapılması sonucu değiştirmez; bu yüzden işlerin sabit sırası (önce yeni kolonlar, sonra ön filtre, sonra kolon seçimi) korunur. Aynı tablodan aynı eşleşmeyle ama seçimi farklı iki adım tek join'de birleştirilmez. Kolon özeti işinde satır azaltan adım «dosya bilgilerinden kesin ölçüler» kısayolunda ön filtre gibi sayılır (`ozet_spark.DAR_ATLAMA`): dosya bilgisi dosyanın bütün satırlarını anlatır.
- **«Ne zaman» satırı.** Adım bir tariftir; kaynak veri seti değişmez. Adımın altında tek cümle: kolon özeti hesaplanırken, sade veri seti ve örneklem yazılırken, Birleştirme'de tablo okunurken uygulanır.
- **Birleştirme tabloyu hazırlanmış haliyle okur (`adim_birlestirme.tablo_hazirligi`).** Önceden Birleştirme adımları kaynak veri setini olduğu gibi okurdu: tablonun yeni kolonları (başka tablodan alınanlar dahil) adımlarda kullanılamaz, tablonun ön filtresi uygulanmazdı (yeni kolon için sade veri setini yazdırıp onu eklemek gerekirdi). Şimdi Dataiku veri setinde `ref_kolonlari` yeni kolonları da verir ve tablo üç yolda da aynı hazırlıkla okunur: (1) pandas yolu (`_hazir_oku`: istenen kolonlar + istenen yeni kolonların ve filtrenin baktığı kaynak kolonlar okunur; kolon alınan tablo dar okunduğu için en çok `HAZIR_DIGER_SATIR` = 2.000.000 satır; sınıra takılırsa kapsam «tam değil» olur); (2) Spark tarif işi (`baz_tarif.kur` tarife `"hazirlik": {görünüm: {"turet", "filtre"}}` yazar; `tarif_spark.hazirla` görünümü SQL'e hazırlanmış haliyle verir; kolon alınan tablolar işin girdilerine eklenir; saklı tarif hazırlığı da taşır); (3) çalışma verisi ÖRNEKLEM olan tabloda hazırlık yeniden uygulanmaz (örneklem veri seti yeni kolonları ve filtreyi zaten taşır; iş yalnız yeni kolonların orada olduğunu denetler, yoksa «örneklemi yeniden oluşturun» der). Hazırlık adımın imzasına girer: hazırlık değişince kayıtlı denetim «güncel değil» olur; hazırlığı olmayan tabloda imza eskisiyle aynıdır. `baz_plan.gercekler` yeni kolonları artık plana alır: «Kodla Planla» ve «Dil Modeliyle Planla» onları dilim / ölçü olarak kullanır. Tarif metni («Tarifi Göster») hangi görünümün nasıl hazırlandığını yorum satırlarıyla yazar. Veritabanı tablosunda yeni kolon tanımlanamaz; o yolda bir şey değişmedi. **Davranış değişikliği:** ön filtresi olan bir Dataiku tablosu Birleştirme'de artık süzülmüş okunur.
- **Yön önerisi (`kaynak_sayfa.yon_onerisi`, `yon_cevir`).** Hedef bu tabloya başka tablodan alınıyorsa ve EŞLEŞME ÖLÇÜMÜ (tahmin değil; `t["hedef_esleme"]`) aynı eşleşmeyle öteki tabloda her değerin tek satır, bu tabloda ise yinelendiğini gösteriyorsa adımın sonunda sarı «Satırları … belirlemeli» önerisi çıkar (sayılar ipucunda). «Satırları … Belirlesin»: alınan kolonlar öteki tablonun hedefi olur, tekil kimliği seçili olmayan tabloda eşleşme kolonları tekil kimlik olur, hedef bu tablonun adımından çıkar (başka kolon kalmazsa adım silinir), o kolona bakan filtre koşulları silinir; ne değiştiği mavi «Yön değişti» satırında yazar. Alınan hedefe bakan bir yeni kolon ya da kolon alma adımı varsa uygulama hangi adım olduğunu söyleyip durur ve hiçbir şey değişmez. Öneri ölçüm yokken, öteki tabloda anahtar yineleniyorken, bu tabloda anahtar yinelenmiyorken ve adım hedef almıyorken çıkmaz.
- **Tarif işinde hata.** Hazırlık uygulanamazsa (ör. kolon alınan tabloda aynı anahtar birden çok satırda; örneklemde yeni kolon yok) iş nedeniyle durur ve neden sonuç dosyasına yazılır («Tablonun hazırlık adımları uygulanamadı: …»); baz tablo yazılmaz. Kayıtlı bir yeni kolon tanımı eksikse pandas yolu ham hata yerine hangi tablonun adımının düzeltileceğini söyler.
- **Bilinen sınırlar.** Canlı Dataiku'da denenmedi; çok büyük tabloda (milyarlarca satır) tarif işinin başka tablodan kolon alan görünümle süresi ölçülmedi. Pandas ön izlemesinde kolon alınan tablo 2.000.000 satırdan büyükse eşleşmeler eksik kalır (kapsam «tam değil» yazar; Spark işi tamamını okur). «Kimlik × Dönem İskeleti» (`iskelet.py`) tabloyu hâlâ kaynak haliyle okur: iskeletin kolonu yeni bir kolonsa denetimi okuyamaz (bu değişiklikten önce de böyleydi). Yön önerisi yalnız eşleşme ölçümü yapılmışsa çıkar.
- **Testler.** Sunucu: `ekle_ic_test` 12 (seçenek: doğrulama, pandas = gerçek yerel Spark = adımları sırayla uygulayan bağımsız hesap, altı adım sırası), `hazir_birlesim_test` 19 (hazırlanmış tablo: pandas = yerel Spark = elle hesap; özetleme ve birleştirme adımları; tarif, iş isteği, örneklem; reçetenin kendisi dataiku taklidiyle uçtan uca; kodla plan yeni kolonları kullanır ve planın tarifi Spark = pandas), `yon_test` 13 (gerçek ölçümle: önerinin çıktığı ve çıkmadığı durumlar, uygulama, nedeniyle durma). Güncellenen: `denetci_test` 30 (7. madde: yeni kolon plana girer; bozuk tanım nedeniyle durur), `yeni_kolon_test` 14. Ekran: `ekle3_ui.js` 13 (çipler, kayıt, «Ne zaman», yön önerisi, uygulama ve mesaj; adım yüksekliği değişmez), `ekle_ui.js` 26 (satır listeleri güncellendi).
- **Tam tur (birleştirmeden sonra).** Sunucu: 120 test dosyasının 120'si hatasız (112 hafif + 8 ağır model testi; `model_cift_test` ve `olcut_test` ötekilerle aynı anda koşarken zaman aşımına düştü, tek başına geçti: 14 ve 20). Ekran: 109 dosya, 2.813 kontrol, 0 hata.

## Sol bar: «Model Platformu» hep açık; «Model Sohbeti» kalktı, model asistana sorulur

- **«Model Platformu» kümesi her zaman açıktır** (`index.html`: `.ust-kume.acilir.acik`; `app.js`: `kumeAyarla`, `kumeleriEsle`, `kumeAcKapa`). İçindeki sayfalar (Model Akışı, Model Karnesi, Model Değişkenleri, Model Özeti) sol barda hep görünür; küme başlıktan ya da başka bir sayfaya geçilince kapanmaz. Başlıktaki açılır / kapanır oku kaldırıldı. Başlığa basınca, kümenin dışındaki bir sayfadaysa Model Akışı açılır; içindeyken bir şey değişmez. Sol barın ölçeği zaten açık hâle göre hesaplanıyordu: sayfa değiştirince barın ve kümenin boyu değişmez. «Model Değişkenleri» güncelleme rozeti artık yalnız kendi satırında görünür (başlıkta ayrıca yazılmaz).
- **«Model Sohbeti» satırı kaldırıldı** (kilitli, «hazırlanıyor» diye duran satır). Kurulan model ayrı bir sayfada değil, her sayfadaki yuvarlak ASİSTAN düğmesinde sorulur.
- **Asistan düğmesinin görseli sohbet çizimidir** (`GORSELLER["model_sohbeti"]`; eski «Model Sohbeti» satırının çizimi). Yuvarlağın içine sığdırılır (`object-fit: contain`, 7 px iç boşluk). Robotun görseli (`robot`) yalnız sohbetteki asistan mesajlarının yanında kalır; «görsel ayarı»ndaki robot kesimi de yalnız onu değiştirir. Ana Sayfa'da «Asistanla Sohbet» kartı aynı çizimi kullanır; Model Platformu ayrıntısındaki beşinci kart «Model Üzerine Sohbet» oldu (kart sayısı ve düzen aynı).
- **Asistan açık çalışmanın modelini bilir** (`rehber.calisma_parcasi`). Her soruda «AÇIK ÇALIŞMADA YAPILANLAR» bölümü gider: çalışmanın künyesi ve tamamlanan / şu anki her adımda kayıttan okunan satırlar (model karşılaştırması, final modelin set bazlı performansı, seçilen ve elenen değişken sayıları, stabilite, SFA ...) ile henüz yapılmayan adımların listesi. Bilgi `calisma_ozeti.py`'den gelir: dil modeli yoktur, hiçbir şey hesaplanmaz, sayılar Model Özeti'nin aynı alanlarından okunur (Notlar'daki «Çalışma Özeti Ekle» ve tahtadaki «Çalışmadan Çiz» ile aynı kaynak). En çok `CALISMA_SINIRI` = 6.000 harf. Talimata «MODEL VE ÇALIŞMA SORULARI» kuralı eklendi: bu bölümden cevapla, adımı numarasıyla söyle, sayıları aynen yaz, tamamlanmamış adımın sonucunu uydurma. **Çift dikiş:** çalışmanın satırlarında sayı varsa cevaptaki sayılar verilen bilgiyle karşılaştırılır (`sayi_denetimi`; önceden yalnız ekran verisi varken yapılırdı); bilgide olmayan sayı mesajın altında işaretlenir. Sayısal sonucu olmayan yeni çalışmada denetim eskisi gibi kapalıdır.
- **Bilinen sınırlar.** Gerçek dil modeli çağrısı yapılmadı. Asistan çalışmanın özet satırlarını bilir; tek tek değişkenlerin SFA sonuçlarını, katsayıları ya da grafikleri bilmez (bunlar özet satırlarında yoktur). Sohbet çiziminin gerçek dosyası bu ortamda yok: yuvarlağa sığması benzer oranlı bir sınama görseliyle denendi.
- **Testler.** Sunucu: `asistan_model_test` 10 (çalışma bilgisi kayıttaki satırların aynısı; sınır; bilgi bölümü; kayıttaki sayıyı yazan cevapta işaret yok, uydurma sayı işaretlenir; talimat; durum değişmez), `rehber_test` 21, `asistan_test` 69. Ekran: `kume_ui.js` 11 (küme her sayfada açık, başlık kapatmaz, barın boyu değişmez; «Model Sohbeti» satırı yok; düğmenin görseli ve sığması; karşılama metni; Ana Sayfa kartları).

## İçerik ölçeği: sol bar ve İş Akışı aynı, sağdaki içerik %80

- **Ne değişti.** Model Akışı'nın sağdaki içerik alanı (`#sohbet`: adım kartları; `.kts-sayfa`: Kaynak Tablolar sayfası) tarayıcıda %80 yakınlaştırmadaki gibi görünür: yazılar, kutular, tablolar ve boşluklar birlikte 0,8 katına iner (`style.css`: `--icerik-olcek: .8`; iki kutuya `zoom`). Sol bar, üstteki konum şeridi ve İş Akışı paneli bu kutuların dışındadır: yerleri, boyları ve yazı boyları değişmez. İçerik alanının ekrandaki yeri ve eni aynı kalır; içine 1 / 0,8 kat daha geniş içerik sığar. Tek yerden değişir: `--icerik-olcek: 1` küçültmeyi kaldırır.
- **Konum hesabı.** Ekran pikselini tasarım pikseline çeviren `ekranOlcegi()` yalnız sayfanın ölçeğini verir. İçerik alanının içindeki bir öğe için `ogeOlcegi(öğe)` eklendi (sayfa ölçeği × üst kutuların ölçeği; tarayıcı `currentCSSZoom` veriyorsa o, görünmeyen öğede üst öğelerden hesaplanır). Bu alanda konumu kodla hesaplanan tek yer (açılır listenin yukarı açılma payı) ona geçirildi; balonlar ve menüler sayfa gövdesinde açıldığı için etkilenmez.
- **Kapsam dışı (değişmedi).** Model Karnesi, Model Değişkenleri, Model Özeti, Gösterge Paneli, Notlar, Tasarım Tahtası ve Ana Sayfa.
- **Testler.** Ekran: `olcek_ui.js` 5 (sol bar, konum şeridi ve İş Akışı panelinin yeri / boyu / yazı boyu ölçekli ve ölçeksiz durumda aynı; içerik alanının yeri aynı, iç eni 1,25 kat; içerik yazıları 12,6 → 10,08 px; yatay taşma yok). Tam tur: 111 dosya, 0 hata.

## Kolon açıklaması zorunlu: «Tanımlar» onayı ve baz tabloda kesin engel

- **Kural.** Kullanılan her kolon açıklanmış olmalıdır (`kaynak_sayfa.aciklama_durumu`). Bir kolon şu durumlardan birindeyse açıklanmış sayılır: sözlükte geçerli tanımı var (`sozluk`), yeni kolon ve tanımını kod yazdı (`kural`), kullanıcı elle yazdı (`elle`) ya da kaynağı ne olursa olsun kullanıcı onayladı. Dil modelinin yazdığı (`dil modeli`, `iyilestirme`) ve başka tablodan getirilen (`tablo`) açıklama onaylanana kadar sayılmaz. Eksik nedenleri: `yok` (açıklama yok), `gecersiz` (metin açıklama niteliğinde değil: kolon adının tekrarı, yer tutucu, yalnız sayı, çok kısa; `_sozluk_metin_sinama`), `onay` (onay bekliyor). Bilinmeyen kolonun yeri «Çalışılacak Kolonlar»dan çıkarılmaktır; zorla açıklama yazdırılmaz.
- **Birinci kapı: «Tanımlar» bloğu.** Eksik kolon varken bloğun «Onayla»sı kapalıdır; yanında kırmızı «Açıklaması eksik: N kolon» çipi durur (ipucunda kolonlar nedeniyle; tıklayınca açıklama tablosu «Yalnız eksikler» süzgeciyle listelenir). Sunucu da ayrıca reddeder (`blok_onay_kaydet`). «Şimdilik Geç» artık bu blokta da var: sonraki bloğu açar, onay sayılmaz, başlıkta sarı «Onaylanmadı: şimdilik geçildi» kalır. Onaydan sonra eksik çıkarsa (yeni kolon, silinen açıklama ya da onay bu kuraldan önce verildiyse) karar kendiliğinden «şimdilik geçildi» okunur (`blok_onaylari`); hiçbir onay kendiliğinden verilmez.
- **İkinci kapı (kesin engel): baz tablo.** `baz_tarif.olustur`, hiçbir şey çalıştırmadan önce baz tabloya giren ya da bir değişkenin girdisi olan kaynak kolonları denetler (`aciklama_denetimi`: tarifin kolon izlerinden); eksik varsa `AdimHatasi` ile durur ve tablo / kolon / nedeni yazar (`aciklama_engeli`). Birleştirme sekmesinde aynı liste önceden görünür (`baz_tarif.aciklama_eksik_alani` → `birlestirme.baz.aciklama_eksik`): kırmızı «Baz tablo oluşturulamaz: N kolonun açıklaması eksik», tablo başına satır ve «Eksikleri Göster» (o tablonun sekmesini eksik süzgeciyle açar); «Baz Tabloyu Oluştur» kapalıdır. Sohbet akışı da (`akis_faz01.ham_veri_girdi`) «Baz tabloyu oluştur» mesajında adımı onaylamadan önce aynı denetimi yapar: eksik varsa adım onaylanmaz, neden yazılır, sayfa açık kalır. Baz tabloya girmeyen kolonun eksiği baz tabloyu durdurmaz.
- **Yükü azaltanlar.** «Öteki Tablolardan Getir»: açıklaması olmayan kolona, sayfadaki başka tabloda aynı adla açıklanmış kolonun metni gelir (kaynak «Başka tablo», onaysız; var olan açıklamaya dokunulmaz; işlem `aciklama_ortak_getir`). Toplu onay: süzgeç açıkken düğme «Listedekileri Onayla» olur ve yalnız listedeki kolonları gönderir (`onayla` işleminde `kolonlar`); süzgeç yokken «Hepsini Onayla». İki durumda da açıklama niteliğinde olmayan metin onaylanmaz; tek kolonda geçersiz metnin «Onayla»sı kapalıdır ve durum kırmızı «Geçersiz: neden» yazar.
- **Sözlüğe dokunulmaz.** «Sözlükte Olmayanları İndir», sözlükte geçerli tanımı olmayan kolonları buradaki açıklaması, kaynağı ve durumuyla `.csv` dosyasına yazar (noktalı virgülle ayrılmış, UTF-8; sözlüğü güncelleyecek kişi için). Dosya tarayıcıda üretilir; sunucuya ya da sözlüğe bir şey yazılmaz.
- **Geçiş etkisi.** Bu kuraldan önce «Tanımlar»ı onaylanmış ama açıklaması eksik kolonu olan tablolarda blok «şimdilik geçildi» görünür; sonraki bloklar açık kalır. Baz tabloya giren kolonların açıklaması tamamlanmadan baz tablo oluşturulamaz.
- **Testler.** Sunucu: `aciklama_zorunlu_test` 17; güncellenenler `kaynak_test` 106, `donusum_test` 73, `hazir_birlesim_test` 20, `tarif_test` 45 (baz tablo testleri artık önce kolonları açıklar; açıklamasız denemenin durdurulduğu da sınanır). Ekran: `zorunlu_ui.js` 17; güncellenen `aciklama_ui.js` 24.

## Hazırlık adımlarını hemen uygulamak: «Adımları Uygula»

- **Neden.** Hazırlık adımı bir tariftir: tamamlanınca kendiliğinden kaydedilir ve tablo okunurken uygulanır. Ekranda «uygulandı» diyen bir şey olmadığı ve «İlk Satırlar» ön izlemesi filtreyi göstermediği için filtre çalışmıyor gibi görünüyordu. Kullanıcı filtrenin o anda çalışmasını ve devamın süzülmüş tabloyla yürümesini istedi.
- **Ne eklendi.** 1.3 «Hazırlık Adımları»nın altında tek satır: «Uygulama» (`app.js`, `bolumCiz` sonu; 1.3'te adım yoksa 1.5'te çıkar, iki yerde birden çıkmaz). «Adımları Uygula», 4.4'teki «Sade Veri Seti» ile AYNI işi başlatır (`sade_olustur`): tablo baştan sona okunur, hazırlık adımları ve kolon seçimi uygulanmış hali `<TABLO>_SADE` adıyla yazılır. Sunucuda yeni kod yoktur; düğme var olan işi Blok 4'ün açılmasını beklemeden çağırır.
- **Satırın durumları.** Eksik adım varken düğme kapalı, sarı çipte neden («N. adım eksik: …; tamamlanınca kaydedilir»). Hazırken gri «Henüz uygulanmadı». İş sürerken mavi «Uygulanıyor», altında geçen süre ve «İptal». Bitince yeşil «Uygulandı: <ad>», «N satır kaldı», kolon özeti tamsa «Tablonun %x kadarı» ve «Süzülmüş Tabloyla Devam Et» (yeni tablonun sekmesini açar). Adımlar sonradan değişirse sarı «Adımlar değişti: yeniden uygulayın». Hata olursa kırmızı «Adımlar uygulanamadı» ve nedeni. Sayılar işten gelir.
- **Geri dönüş.** Kaynak tablo silinmez, kenara alınır; sekmesindeki «Geri Getir» ile yeniden kullanılır. Yeni tabloya kaynağın rolleri ve kolon açıklamaları taşınır; başka tablodan alınan kolonun açıklaması koddan yazılır (açıklama zorunluluğuna takılmaz).
- **Sınırlar.** İş tablonun tamamını okur; çok büyük tabloda uzun sürer. Yeni (sade) tablonun sekmesinde Blok 4 «Düzenleme» yoktur: kimlik başına özetleme kaynak tabloda tanımlanır ve yeniden uygulanınca aynı veri setine yazılır.
- **Testler.** Sunucu: `uygula_test` 7. Ekran: `uygula_ui.js` 12.

## app.js: eksik yapıştırma uyarısı

- **Tek dosya.** JS yalnız `webapp/app.js` dosyasıdır. Dataiku'da webapp'in JS sekmesi boşaltılıp bu dosyanın tamamı yapıştırılır. `webapp/js_parcalari` klasörü kaldırıldı, `araclar/surum_yaz.py` artık parça yazmaz.
- **Eksik yapıştırma uyarısı.** `app.js`'in başında bir zamanlayıcı, sonunda `AMP_JS_ORNEK` satırı vardır (dosyanın her yerinden eşit aralıklarla seçilmiş üst düzey fonksiyonlar; `surum_yaz.py` yazar). Son satır çalışmadıysa ya da örnek fonksiyonlardan biri tanımsızsa sayfanın üstünde kırmızı «JS sekmesi (app.js) sonuna kadar çalışmadı» uyarısı çıkar.

## Canlıda bulunan iki hata: iş «çıktı veri seti ve sonuç klasörü olmalı» diye duruyordu; eşleşme denetimi alınan kolonları aday sayıyordu

- **İşin durması.** Sade veri seti, örneklem ve baz tablo işleri (`ornek_spark`, `tarif_spark`) çıktılarından hangisinin sonuç klasörü olduğunu adının `_SONUC` ile bitmesinden anlıyordu. Canlı Dataiku'da klasör çıktısı işe ADIYLA değil KİMLİĞİYLE gelir (`PROJE.a1B2c3D4`); iki çıktı da veri seti sayılıyor ve iş daha veriyi okumadan duruyordu. Testlerde klasör adıyla taklit edildiği için yakalanmamıştı. Düzeltme: `spark_is.cikti_ayir` (veri seti istekteki çıktının adından tanınır, kalan klasördür; istek yoksa projenin veri seti listesinden; o da okunamazsa eski kural). `amp_spark`'ın çalışmaya özel adlı çıktılardaki yedek kuralı da aynı yardımcıya bağlandı. Hata mesajı artık girdi sayısını ve çıktı adlarını da yazar. İş testleri klasörü kimliğiyle taklit edecek şekilde güncellendi.
- **Eşleşme denetimi.** «Başka tablodan kolon» adımıyla alınan kolonun adı iki tabloda da aynı olduğu için `hedef_ek_secenekleri` onu «ortak kolon» (eşleşme adayı) sayıyordu; üç kolon alınınca aday sayısı 7'ye çıkıp «en çok 6 eşleşme adayı» sınırına takılıyordu. Artık o tablodan adımla alınmış kolonlar aday sayılmaz.
- **Testler.** Sunucu: `cikti_ayir_test` 5; `uygula_test` 8; güncellenenler `ekle_is_test`, `rol_ek_is_test`, `hazir_birlesim_test`.

## Birleştirmede ön süzme: büyük tablo okunurken anahtar özetiyle süzülür

- **Neden.** «Başka tablodan kolon» adımı «Tablodan Çıkarılsın» ile çok büyük bir tabloya (canlıda 16,7 milyar satır) uygulanınca, öteki tablo (9,9 milyon satır) Spark'ın kendiliğinden belleğe aldığı boyutun üstünde kaldığı için iki tablo anahtara göre yeniden diziliyordu: 16,7 milyar satır bütün kolonlarıyla taşınıyor, oysa sonuçta yaklaşık 900 milyon satır kalıyordu.
- **Ne yapıldı.** `duzenleme._spark_on_suz`: öteki tablonun anahtarlarının 8 baytlık özeti (`xxhash64`) belleğe alınır (10 milyon anahtar yaklaşık 80 MB) ve büyük tablo okunurken tek geçişte süzülür (yarı birleştirme); asıl birleştirme yalnız kalan satırlarla yapılır. Öteki tablonun kolonları belleğe alınmaz.
- **Sonuç değişmez.** Ön süzme yalnız eşleşmesi mümkün olmayan satırları atar; özet çakışmasının bıraktığı fazladan satırı asıl birleştirme ayıklar. Yerel Spark'ta ön süzmeli sonuç, ön süzmesiz sonuç ve elle hesap birebir karşılaştırılır.
- **Sürücü → yürütücü bağlantısı olmayan ortam.** Canlıda «The Spark driver cannot call into the executors» uyarısı görüldü: bir görevin sonucu 1 MB'ı geçerse sürücü onu yürütücüden çekmek ister ve bağlanamaz (120 sn bekleyip düşer). Özetler bu yüzden küçük parçalar halinde toplanır (`EKLE_OZET_PARCA_SATIR` = 12.000 satır, yaklaşık 0,25 MB): her görev sonucunu sürücüye doğrudan yollar.
- **Yapılmadığı durumlar (eski yol).** «Boş Kalsın» (satır atılmaz); öteki tablonun anahtar sayısı sınırı aşıyorsa (`EKLE_ON_SUZME_EN_COK` = 15.000.000; proje değişkeni `amp_ekle_on_suzme_en_cok` ile değişir, 0 kapatır); eşleşme kolonları farklı sayı tiplerindeyse ya da ondalıklıysa (aynı değer farklı özet verebilir).
- **Sınırlar.** Büyük tablonun tamamı yine okunur; kazanç yeniden dizilen satır sayısındadır. Canlıda süre ölçülmedi. Özet tablosu sürücüde ve her yürütücüde durur (10 milyon anahtar için yaklaşık 0,5 GB): bellek yetmezse iş bellek hatasıyla düşer; o durumda değişkenle kapatılır.
- **Testler.** Sunucu: `on_suz_test` 10 (gerçek yerel Spark). Bağlantısız ortam yerelde taklit edilemez; parçalı toplamanın planda yer aldığı ve sonucu değiştirmediği sınanır.

## Yazılacak veri setine ad verme; tablo sekmelerini sıralama

- **Veri setinin adı.** «Uygulama» satırının üstünde «Veri setinin adı» kutusu (`app.js`, `bolumCiz`; sınıf `kts-hazir-uygula-adsatir`). Boşken varsayılan ad (`<TABLO>_SADE`) yazılır ve kutuda soluk görünür. Enter ya da kutudan çıkınca `sade_ad_kaydet` isteği gider; ad tablonun kaydında `sade_ad` olarak durur (`kaynak_sayfa.sade_ad_kaydet`, `sade_adi(tablo, t)`).
- **Kurallar.** Ad `^[A-Za-z][A-Za-z0-9_]{0,63}$` kalıbına uymalı. Sayfadaki bir tablonun ya da projede var olan bir veri setinin adı reddedilir (`_sade_ad_engeli`): var olan verinin üzerine yazılmaz. Tek istisna tablonun kendi önceki sade çıktısıdır (yeniden uygulama). Aynı denetim `sade_olustur` içinde iş başlamadan bir kez daha yapılır (arada biri aynı adla veri seti açmış olabilir). İş sürerken ad değiştirilemez. Reddedilen ad kutuda kalır, neden yanında kırmızı çipte yazar.
- **Ad değişince.** `alan()` içindeki `sade.guncel` artık yazılmış veri setinin adını da karşılaştırır: ad değiştiyse satır sarı «Veri setinin adı değişti: yeniden uygulayın» yazar. Yeniden uygulama yeni adla AYRI veri seti yazar; önceki veri seti, reçetesi ve sekmesi silinmez (silmek kullanıcıya kalır).
- **Sekmeleri sıralama.** Tablo sekmeleri sürüklenir (`sekmeYap`: `draggable`, `dragstart` / `dragover` / `drop`) ya da Alt + ← / → ile taşınır; `sekmeTasi` ekranı hemen sıralar ve `tablo_sirala` isteğini gönderir (`kaynak_sayfa.tablo_sirala`: yalnız `veri["tablolar"]` sırası değişir; bilinmeyen ad yok sayılır, listede olmayan tablo sona eklenir). Bırakılacak yer sekmenin kenarında içe doğru çizgiyle gösterilir (`box-shadow: inset`): sekmelerin yeri ve boyu değişmez. «Birleştirme» sürüklenmez, üzerine bırakılamaz, hep sondadır. Her çizimde sekme sırası sunucudaki sırayla eşitlenir.
- **Sınır.** Sürükleme fare içindir; dokunmatik ekranda Alt + ok tuşları yok, sürükleme tarayıcıya bağlıdır (denenmedi).
- **Testler.** Sunucu: `sade_ad_test` 23. Ekran: `sade_ad_ui.js` 26.

## Başka tablodan kolon: yayınlamalı birleştirme (büyük tablo yeniden dizilmez)

- **Neden.** Canlıda «Adımları Uygula» işi 2 saat 25 dakika sonra «SparkContext was shut down» ile kesildi (çıkış kodu 11: yürütücüler art arda düştü). Ön süzme çalışıyordu; ama kolonları asıl ekleyen ikinci birleşim sıralamalıydı: eşleşen yüz milyonlarca satır bütün kolonlarıyla yeniden diziliyordu. Kök neden canlı kayıtta doğrulanamadı (bellek ya da disk); yeniden dizmenin kendisini kaldırmak ikisini de ortadan kaldırır.
- **Ne yapıldı.** `duzenleme.spark_ekle` artık önce `spark_yayin_karari(sag)` ile karar verir. Öteki tablonun eşleşme + alınan kolonları belleğe sığıyorsa `F.broadcast(sag)` ile birleştirilir (iç ve sol birleşimde): planda `BroadcastHashJoin` vardır, büyük taraf için `Exchange` yoktur; ayrı ön süzme yapılmaz (birleşim okurken süzer). Sığmıyorsa eski yol: ön süzme + sıralamalı birleştirme.
- **Karar nasıl verilir.** Tek toplama sorgusuyla satır sayısı ve metin kolonlarının ortalama uzunluğu ölçülür. Satır baytı = 8 + kolon başına 8 + metinlerin 8'in katına yuvarlanmış uzunluğu. Tahmin = satır × bayt. Sınır = `EKLE_YAYIN_ORAN` (0,25) × min(sürücü belleği, yürütücü belleği); sürücü belleği JVM'den (`Runtime.maxMemory`), yürütücününki `spark.executor.memory`'den okunur. Ayrıca `spark.driver.maxResultSize` ve 100 milyon satır sınırı denetlenir. Ölçülemezse yayınlanmaz.
- **Küçük parçalar.** Sürücü → yürütücü bağlantısı olmayan ortam için öteki tablo yayınlanmadan önce parça başına yaklaşık 300 KB olacak sayıda parçaya bölünür (`repartition`); `spark.sql.broadcastTimeout` 7200 saniyeye çıkarılır.
- **Kayıt.** Her karar işin çıktısına tek satır yazılır: `AMP BİRLEŞTİRME YÖNTEMİ · <tablo> · YAYINLAMALI | SIRALAMALI · <neden>`. Sığmadığında neden satırı gereken belleği GB olarak söyler. Sade işin sonuç dosyasına `birlestirme` alanı olarak da yazılır.
- **Elle ayar.** Proje değişkeni `amp_ekle_yayin_en_cok_mb`: sınır megabayt olarak elle verilir (bellekten hesaplanmaz); 0 yayınlamayı kapatır.
- **Sıralamalı yolda.** Sol tablonun plan boyutu 20 GB'ı geçiyorsa `spark.sql.shuffle.partitions` en az 2000 yapılır (görev başına düşen veri küçülür). Küçük tabloda dokunulmaz.
- **Sınırlar.** Yerel Spark'ta sınandı; canlı kümede denenmedi. Bellek tahmini yaklaşık bir hesaptır: sınırda kalan durumda sürücü yine yetmeyebilir (o zaman iş ilk dakikalarda kesilir, saatler sonra değil). Birleştirme sayfasının motoru (iskelet + özetleme) ayrıdır; bu değişiklik onu kapsamaz.
- **Testler.** `yayin_test` 16 (gerçek yerel Spark: sonuç sıralamalı yolla ve elle hesapla aynı), `on_suz_test` 10 (yayınlama kapalıyken eski yol).

## Kolonlar arası bulgular: tablonun tamamında sayım (`fe_agent/iliski_tam.py`)

- **Neden.** Bulgular seçilen satırlarda ölçülüyordu (en çok 200.000 satır; çok büyük tabloda yalnız hızlı taramanın okuduğu dosyalardan) ve ekranda «142.799 satırın 142.799'u uyuyor», «A = B» diye görünüyordu. Kullanıcı bunun «aynı» diye okunduğunu, tablonun tamamında aynı olmadığını söyledi. Seçilen satırların hepsinde uyması tablonun tamamı için bir şey kanıtlamaz; ayrıca hızlı taramanın dosyalarından seçilen satırlar «Rastgele» diye etiketleniyordu.
- **Ne yapıldı.** Seçilen satırlarda bulunan bulgular ADAY sayılır; `iliski_tam.dogrula(df, bulgular)` her birini tablonun BÜTÜN satırlarında yeniden sayar ve bulguya `tam` yazar: `{"durum": "sayildi", "bakilan", "uyan"}` ya da `{"durum": "sayilamadi", "neden"}`. Basit bulgular (aynı değer, ikisinden biri, tarihten türemiş, tarihle başlıyor, tarih sırası, içeriyor, toplam / fark) TEK toplama sorgusunda; birebir / belirliyor ikinci bir sorguda (değer çiftleri gruplanır, sıra numarasıyla en sık eşleşme alınır). Yani tablo en çok iki kez, yalnız ilgili kolonlarıyla okunur.
- **Ne zaman çalışır.** `ozet_spark.hesapla` sonunda, yeni adım «Kolonlar arası ilişkiler: tablonun tamamında sayım» (`ILISKI_TAM_ADIM`). Tablonun tamamı okunan işlerde yapılır; çok büyük tabloda tam tarama istenmediyse adım bilerek atlanır ve bulgular «Doğrulanmadı» kalır. Küçük tabloda bulgular zaten tablonun tamamından ölçülür (yöntem «tamami»), adım eklenmez. Adım isteğe bağlıdır: hata verirse atlanır, iş sürer.
- **Aynı anlam.** Kurallar `kolon_iliski.bul` ile aynı anlamla yazıldı (boş hücre: null, boş metin, NaN; tam sayı «5», tarih «YYYY-AA-GG» yazımı; tarih YYYYAAGG tam sayısına çevrilerek karşılaştırılır, ayrıştırma hatası işi durduramaz). Aynı anlamla yazılamayan kural (ör. ondalıklı sayının metin yazımı) SAYILMAZ ve nedeni yazar: yanlış sayı vermektense «Sayılamadı» demek yeğlendi.
- **Ekran.** Bulgular tablosuna «Tablonun Tamamı» kolonu: yeşil «Hepsi uyuyor», sarı «N satır uymuyor», sarı «Doğrulanmadı», gri «Sayılamadı» (ipucunda sayılar / neden). Dayanak çipi hızlı taramada artık sarı «Hızlı taramanın dosyalarından N satır» yazar («Rastgele» değil).
- **Dil modeli ve kanıt denetimi.** Her bulgu cümlesinin sonuna `kolon_iliski.tam_metni` eklenir («TABLONUN TAMAMINDA SAYILDI: …; N satır UYMUYOR» ya da «TABLONUN TAMAMINDA SAYILMADI»). `tablo_yorum.kanit_suz`: sayılmamış ilişkide «tablonun tamamında / her satırda / her zaman» cümlesi atılır; tablonun tamamında uymayan satırı olan ilişkide bu sözler ve «kopya» da atılır; hepsi uyuyorsa kalır.
- **Özet karşılaştırması.** `ozet_fark.kolon_karsilastir` her kolona `ornek: [a, b]` yazar (o taraftaki ölçüler hızlı taramadan mı). «Farklı Değer» hücresi o durumda «en az N» yazar: hızlı taramadan gelen sayı alt sınırdır (süzülmüş tabloda kaynaktan çok farklı değer görünmesinin nedeni buydu).
- **Sınırlar.** Canlı kümede denenmedi. 16,7 milyar satırlık tabloda sayım, tam taramayla birlikte en çok iki okuma daha demektir (yalnız ilgili kolonlar). Okuma yolunda (Spark'sız, parça parça okunan tablo) sayım yok: o yolda satırlar tablonun tamamından eşit olasılıkla seçilir, bulgular «Doğrulanmadı» görünür. Eski kayıtlı yorumlarda `tam` alanı yoktur: «Doğrulanmadı» görünür; kolon özeti ve yorum yenilenince dolar.
- **Testler.** `iliski_tam_test` 18 (gerçek yerel Spark: dokuz ilişki türünde Spark sayımı pandas ölçümüyle birebir; seçilen satırlarda hepsi uyan ilişkinin tablonun tamamındaki uymayan satırları kesin sayılır). Ekran: `yorum_kanit_ui.js` 91, `karsi_ui.js` 15.

## Kaynak Tablolar: neredeyim (onaylanan blok grileşir, «Sırada», «Aşamalar»)

- **Neden.** Kullanıcı «Onayla»ya bastıktan sonra geçilen kısmın bittiğini göremiyordu; neye basacağını, nasıl onaylayacağını ve onaylanan yere nasıl döneceğini anlamıyordu. «Onayla» basılı bir çipti ve onayı geri almak için aynı çipe yeniden basmak gerekiyordu.
- **Onaylanan blok.** `blokOnayCiz` bloğa `kts-blok-tamam` verir: başlık şeridi ve bölüm numaraları gri, gövde %55 opak (bloğun kendi zemini ve çerçevesi durur; yer ve boy değişmez). Gövdenin üzerine gelince ya da içine odaklanınca opaklık 1 olur (dönüp bakılabilir); onay çubuğundayken gri kalır. Başlıkta yeşil «Onaylandı» çipi (`kts-blok-durum`).
- **Sıradaki blok.** Onay bekleyen ilk açık blok `kts-blok-sirada`: başlığında sarı «Sırada», «Onayla» düğmesi kurumun kırmızısıyla dolu (basılacak düğme).
- **Onay çubuğu.** Onaylanınca yeşil «Onaylandı» çipi çıkar ve düğmenin adı «Onayı Geri Al» olur (aynı düğme, aynı istek: `blok_onay` karar boş). «Şimdilik Geç» değişmedi; onay olmadığı için blok grileşmez.
- **Aşamalar satırı.** Tablo kartının başında (`k.asama`): her blok için tek çip «<no> <ad>: <durum>» (yeşil Onaylandı, sarı Sırada / Geçildi, gri Kapalı, mavi Açık). Çipe basınca o bloğa kaydırılır. Sıradaki çip `aria-current="step"` taşır.
- **Sınır.** Yalnız blok onaylarının görünümü değişti; blokların içindeki adımlar (hazırlık adımları, kolon açıklamaları) aynı.
- **Testler.** Ekran: `asama_ui.js` 11; güncellenen `rol_ui.js` 130, `zorunlu_ui.js` 17.

## Kaynak Tabloyla Karşılaştırma: düz sözle (`karsiCiz`)

- **Neden.** Kullanıcı bölümü anlamadı: yan yana sayı kolonları (Boş Oranı / Farklı Değer, iki taraf), «Kayma», «PSI 3,65», nedeni yazmayan «Fark var» ve «Sade» sözü hiç bilmeyen birine bir şey söylemiyordu.
- **Başlık cümlesi.** «<bu tablo>, <kaynak> tablosundan üretildi; satırlarının %X kadarını taşıyor. Ortak N kolonun M tanesinde özet belirgin değişti, K tanesinde değişmedi.» (örneklemde «… tablosunun örneklemidir»). Sayılar sunucudan.
- **Ana tablo beş kolon:** Kolon, Tür, **Ne Değişti**, Durum, Ayrıntı. «Ne Değişti» eşiği aşan her ölçüyü ayrı satırda, iki taraftaki değeriyle yazar (`neDegisti`): «Boş oranı: kaynak tabloda %16,9, bu tabloda %5,3». Kategorik kolonda: «Değerlerin payı (çok) değişti: kaynak tablodaki N değer bu tabloda yok» (`degerler.yalniz_a / yalniz_b`). «PSI» ve «Kayma» sözleri ana tabloda yok; eşikler başlık cümlesinin ipucunda durur.
- **Durum.** «Değişti» / «Aynı». Kaynaktan üretilen tabloda değişim bilgidir (mavi); örneklemde uyarıdır (sarı). İpucu hangi ölçülerin değiştiğini yazar.
- **Ölçüler (ayrıntı).** Değişmedi: bütün ölçüler iki tarafta yan yana. Hızlı taramadan gelen «Farklı değer» «en az N» yazar ve farkı hesaplanmaz («Karşılaştırılamaz»).
- **Öteki sözler.** «Yalnız Değişenler» / «Bütün Kolonlar»; «<tablo>: bazı ölçüler hızlı taramadan»; «Yalnız <tablo> tablosunda».
- **Sunucu değişmedi** (`ozet_fark.py` aynı ölçüleri verir); yalnız çizim değişti.
- **Testler.** `karsi_ui.js` 19.

## Onaylanan blok koyu gri ve sabit; hızlı taramanın dosya seçimi küçük parçalarla toplanır

- **Onaylanan blok.** Kullanıcı istedi: onayladığı yer koyu gri olsun ve fare üzerine gelince açılmasın. `kts-blok-tamam` başlığı artık dolu koyu gri (`--metin-tamam`, beyaz yazı), gövde %55 opak ve renksiz (`grayscale`); üzerine gelince / odaklanınca açılan kural kaldırıldı. İçindekiler yine tıklanabilir; değiştirmek için «Onayı Geri Al». Kapalı blok açık gri ve kesik çerçeveli kalır (ikisi ayırt edilir).
- **Canlıda görülen uyarı.** Süzülmüş tablonun kolon özetinde «Hızlı tarama dönem / segmente göre seçilemedi … Neden: An error occurred while calling o….collectToPython.» çıktı. İş durmadı (eşit aralıklı dosya seçimine düştü), ama neden yazmıyordu.
- **Olası neden ve düzeltme.** `_katman_haritasi` dosya × dönem × segment sayımını (yüz binlerce satır olabilir) gruplamadan sonra az sayıda BÜYÜK parçadan topluyordu; bir görevin sonucu 1 MB'ı geçince sürücü onu yürütücüden çekmek ister ve bu ortamda bağlanamaz (ön süzmede görülen aynı sorun). Artık `ozet_spark.kucuk_parca_topla` ile toplanır: sınırdan sonra parça başına yaklaşık 1.000 satır. Kök neden canlı kayıtta doğrulanmadı; düzeltme aynı ortamda daha önce işe yarayan yöntemdir.
- **Hata metni.** `ozet_spark.hata_ozu`: Spark hatasının ilk satırı («An error occurred while calling …») yerine asıl nedeni («: org.apache.spark…» satırı) ve son «Caused by» satırını da yazar; yığın satırları atılır. Dosya seçimi uyarısında ve ilişki adımlarının atlanma nedeninde kullanılır.
- **Testler.** `kucuk_parca_test` 6 (gerçek yerel Spark), `katman_test` 66, `spark_ozet_test` 60; ekran `asama_ui.js` 12, `rol_ui.js` 130.

## Kolon özeti: «Hesabı İptal Et» adımların başlığında da

- **Neden.** Kullanıcı süren özet hesabını iptal edemediğini söyledi. «İptal» düğmesi vardı ama yalnız bölüm başlığında, «Özeti Gizle» ile «Yeniden Hesapla» arasında küçük bir düğmeydi; adım tablosuna bakan kullanıcı görmüyordu.
- **Ne yapıldı.** İş sürerken «Hesap Adımları» başlığının satırında ikinci, açık adlı bir düğme: «Hesabı İptal Et» (`kts-ozet-adim-iptal`; öteki işlerin iptal düğmesiyle aynı biçim). Baştaki «İptal» duruyor; ikisi aynı işi yapar (`is_iptal`, tür `ozet`). Birine basınca ikisi de hemen «İptal ediliyor» olur ve kapanır.
- **Testler.** `ozet_ui.js` 75.

## Tablo soyu: üretilen tablonun sekme grubu ve Tasarım Tahtası'nda akış şeması

- **İstek.** Üretilen tablonun hangi tablolardan, nasıl oluştuğu görünsün. Sekme çubuğunda üretilen tablo üstte (koyu kırmızı), üretildiği kaynak tablolar hemen altında (açık kırmızı) dursun; kaynak tablolar çubukta ayrıca yer almasın, ama aynı kaynak başka üretilen tabloda da kullanıldıysa orada da görünsün. Sayfa aşağı kaymasın. Tasarım Tahtası'nda akış şeması çizilsin: hangi kolonlar elendi (kaç tane, adları), neyle eşleşti, hangi filtre uygulandı, kaç satır çıkarıldı, hangi tablo oluştu.
- **Veri (`kaynak_sayfa.py`).** `tablo_soyu(veri)`: her üretilen tablo için ana kaynak (satır ve kolon sayısıyla), kolonu alınan tablolar (`ekler`), SIRALI adımlar (`adimlar`: kolon / ekle / filtre), `elenen` (kaynağın veri setindeki kolonlarından üretilen tabloya geçmeyenler), `cikan` (kaynağın satırı − yazılan satır), özetleme kimliği ve yazılan satır. Tablo yazılırken `sade_kaynak` kaydına `adimlar`, `ekle`, `satir`, `elenen`, `kaynak_kolon` da yazılır; bu alanlar yoksa (eski kayıt) kaynağın ve üretilen tablonun şimdiki kaydından kurulur. `soy_alani(veri)` her tablo için `soy: {kaynaklar, uretilenler}` üretir; `alan()` tabloya ekler.
- **Çıkan satır neden güvenilir.** Başka tablodan kolon almak satır çoğaltmaz (öteki tabloda eşleşme kolonları tekil değilse iş hata verir), bu yüzden fark tam olarak çıkarılan satırdır. Kimlik başına özetlenmiş tabloda, kaynağın satırı bilinmiyorken ya da sonuç kaynaktan büyükken yazılmaz (`None`). Kaynağın satırı kolon özetinden gelir; kaynak tablo özetten sonra değiştiyse fark o kadar kayar.
- **Sekme grubu (`app.js`, `grupCiz`).** Üretilen tablonun sekmesi `.kts-sekme-grup` içine alınır: üstte sekmenin kendisi (ad ortada), altında `.kts-sekme-alt` içinde kaynaklar (`.kts-sekme-kaynak`; sayfadaysa düğme). Yalnız kaynak olan tablonun çubuktaki sekmesi gizlenir (`hidden`; öğe yerinde durur, sıralama bozulmaz). `seciliGrup`: açık kaynak hangi grubun içinden seçildiyse o grup `kts-grup-etkin` olur (aynı kaynak iki gruptaysa yalnız basılan). Seçili grup koyu kırmızı, kaynakları açık kırmızı, açık kaynak beyaz; seçili olmayan grup soluk. Çubuğun yüksekliği seçime bağlı değildir (sayfa kaymaz). Sürüklemede grup tek parça taşınır (`sekmeYuva`). Önceki sürümdeki sekme altı bloğu (`.kts-soy`) kaldırıldı.
- **«Tablo Akışını Çiz».** Çubuğun sağında, «Birleştirme»nin solunda (`.kts-akis`); üretilen tablo varsa görünür.
- **Akış şeması (`tasarim.tablo_akisi_semasi`).** Dil modeli yok. Her üretilen tablo bir çerçeve; yukarıdan aşağı: ana tablo (satır · kolon; filtre adımı yoksa «Kendi filtresi: Yok») → «Elenen kolon: N (K kolondan)» ve adları (şekil metninin sınırına sığmayanlar «(+N kolon daha)»; elenen yoksa «Yok») → adımlar sırasıyla: yeni kolon ve eşleme dikdörtgen (eşlemede sağdan kolonu alınan tablo girer), «karşılığı var mı?» ve filtre eşkenar dörtgen («Hayır» sağdaki kesik çizgili elipse, «Evet» aşağı), özetleme dikdörtgen → üretilen tablo (kurumun kırmızısıyla dolu). Satır çıkaran TEK adım varsa elipste «N satır çıkarıldı (yüzde P)»; birden çok adım varsa elipslerde «Satır çıkarılır», toplam üretilen tablonun kutusunda. Tablo adı satıra bölünmez: kolon genişlikleri en uzun ada göre büyür.
- **Tek tahta, her basışta yenilenir (`tasarim.tablo_akisi_ciz`, işlem `tablo_akisi`).** Tahtanın kimliği sayfa kaydında kullanıcı bazında durur; tahta silindiyse yenisi açılır. Önceki çizim sürüm olarak saklanır. Tahta kendiliğinden yenilenmez; düğmeye basınca yenilenir.
- **Çalışma adı (`calisma_ozeti.calisma_adi`).** Numarasız (eski biçim) çalışmanın kimliği rastgele harflerdir; şema başlığına ve günlük notunun adına bu kimlik yazılıyordu. Artık «Eski Kayıt» yazar (Arşiv'deki adıyla aynı). Daha önce çizilmiş tahtadaki başlık kendiliğinden değişmez; yeniden çizince düzelir.
- **Bulunan ve düzeltilen hata.** `hazirlik_adimlari` «ekle» adımındaki `yalniz_eslesen` alanını sayfaya giden kayıtta düşürüyordu; alan artık korunuyor.
- **Sınırlar.** Soy yalnız «Adımları Uygula» / sade veri setiyle üretilen tabloları kapsar; Birleştirme sayfasının adımları ve baz tablo bu çizimde yoktur. Adım başına çıkan satır için aşağıdaki bölüme bakın.
- **Testler.** Yeniden kurulan küçük düzenekle: `soy_test` 18 (sunucu), `soy_ui.js` 23 (gerçek tarayıcı, arka uç gerçek `kaynak_sayfa` ve `tasarim` kodu). Eski tam tur bu ortamda yok.

## Tablo akışı: adım başına çıkan satır

- **İstek.** Akış şemasında her adımda kaç satırın çıktığı yazsın (önceden satır çıkaran birden çok adım varsa yalnız toplam yazıyordu).
- **Neden ayrı bir geçiş (`fe_agent/adim_sayim.py`).** Tabloyu yazan iş filtreleri okuma aşamasına iterek çalışır: çıkacak satır hiç işlenmez. Adım başına sayı için o satırların da görülmesi gerekir. Yazan işe dokunulmadı (hızı ve sonucu aynı). Sayım, tablo yazıldıktan SONRA kaynak tabloyu yalnız gereken kolonlarla (eşleşme ve filtre kolonları) bir kez daha tarar ve tek toplamada bütün sayıları verir: `c0` kaynağın satırı, `c_k` satır çıkaran ilk k adımın hepsinden geçen satır; k. adımda çıkan `c_(k-1) − c_k`. «Karşılığı olmayan satırları çıkar» adımı sayımda left join + «karşılığı var» bayrağıdır (eşleşme kuralı yazan işle aynı işlevden: `duzenleme.spark_ekle`). Sonraki adımların bakmadığı sol birleştirme sayımda yapılmaz.
- **Ne zaman.** Satır çıkaran en az iki işlem varsa (filtre adımı, «karşılığı olmayanları çıkar» adımı, «birebir aynı satırların teki kalsın»). Tek işlem varsa çıkan satır zaten kaynak − yazılan'dır: adım listesi (`istek["sira"]`) işe hiç gitmez, ek tarama olmaz.
- **Çift dikiş.** Özetleme ve «teki kalsın» yokken sayılan son sayı yazılan tablonun satır sayısına eşit olmalıdır; «teki kalsın» varken ondan küçük olamaz (fark, tekrar yüzünden çıkan satırdır). Tutmazsa sayıların hepsi atılır; nedeni `sade_kaynak["sayim"]["neden"]` alanına yazılır.
- **Ne zaman sayılmaz (tablo yine yazılır).** Proje değişkeni `amp_adim_sayim = 0`; sayımda bakılacak öteki tablo belleğe sığmıyor (yayınlamalı birleştirme yapılamıyor: kaynak tablonun tamamı yeniden dizilirdi); sayım hata verdi. Şemada uçlar «Satır çıkarılır» kalır, toplam yine yazar.
- **Kayıt.** `sade_kaynak["adimlar"]` artık işe giden adım listesinden kurulur (iş sürerken kaynağın adımları değişse de şema yazılan tabloyu anlatır); satır çıkaran adımda `cikan`. `sade_kaynak["sayim"]`: `kaynak`, `kalan`, `tekrar_cikan`, `sn` (sayımın süresi) ya da `neden`. `sade_kaynak["tekrar"]`. Sayım varsa şemadaki kaynak satırı işin saydığıdır (kolon özetindeki eski sayı değil): adımların çıkanları toplamı tutar.
- **Şema (`tasarim.tablo_akisi_semasi`).** Sayı varsa her «Hayır»ın ucunda «N satır çıkarıldı (yüzde P)»; yüzde kaynağın satırına göredir (adımların yüzdeleri toplamı, toplamın yüzdesini verir). «Teki kalsın» açıksa adımlardan sonra «Birebir aynı satırların teki kalır» kutusu ve ucunda çıkan satır (önceden şemada hiç yoktu; tek adımlı tabloda tekrar yüzünden çıkan satır o adıma yazılıyordu: düzeltildi).
- **Maliyet.** Sayım işin sonuna bir tarama ekler (yalnız eşleşme ve filtre kolonları okunur). Canlıda ölçülmedi; süre `sayim["sn"]` alanında durur.
- **Sınırlar.** Bu özellikten önce yazılmış tablolarda adım başına sayı yoktur (tablo yeniden oluşturulunca gelir). Özetlenmiş tabloda sayılar yazılan tabloyla sınanamaz.
- **Testler.** `sayim_spark_test` 49 (gerçek Spark 3.5: yedi adım dizilimi; sayılar adımları sırayla gerçekten uygulayan hesapla, işin yazdığı satırla ve pandas ile aynı), `sayim_uc_test` 13 (sayfa kaydından şemaya, gerçek Spark), `soy_test` 26, `sayim_ui.js` 4 ve `soy_ui.js` 23 (gerçek tarayıcı).

## Dil modelinin yorumu: analiz tablonun tamamından; düzenleme ve kullanıcının kendi yorumu

- **İstek.** «Dil Modelinin Yorumu»ndaki analizler bütün veriye dayansın; kullanıcı yorumu düzenleyebilsin ve kendi yorumunu yazabilsin.
- **Önceki durum.** Kolon profilleri (doluluk, farklı değer, en sık değerler, çeyrekler, kopya satır) ekranda görülen ilk 20 / 100 / 500 / 1.000 satırdan hesaplanıp dil modeline veriliyordu; tablonun tamamından yalnız boş oranı, farklı değer sayısı ve hükümler gidiyordu.
- **Şimdi (`tablo_yorum.ozet_ayrintisi`, `govde`).** Dil modeline giden bütün kolon sayıları kolon özetindendir (tablonun tamamı): kategorik kolonda değerlerin satır sayısı ve payı (dağılım dosyası), sayı kolonunda dağılım ölçüleri, tarih aralığı, metin uzunluğu ve türü, özel değer adayları. İlk satırlardan yalnız birkaç örnek değer gider, sayı gitmez (`bulgular`). Sayılar binlik nokta, ondalık virgül ile yazılır (`_tr_sayi`).
- **Dürüstlük.** Ölçüsü örneklemden gelen kolon «örneklemde» diye yazılır; ekranda sarı çip kaç kolonun böyle olduğunu söyler. Tam kopya satır tablonun tamamında sayılmaz: «teki kalsın» ile yazılan tabloda olmadığı bilinir, ötekilerde dil modeline hüküm verdirilmez.
- **Kişisel veri.** Kişisel veri kolonunun ve özetin tablonun tamamında kimlik benzeri bulduğu kolonun hiçbir değeri (en küçük / en büyük dahil) gitmez. İlk 20 satırda her satırı farklı görünen bir kod kolonu tablonun tamamında kategorikse değerleri (sayılarıyla) gider.
- **Bulunan hata: «İçeriyor» bulgusu hep «Sayılamadı» çıkıyordu.** `iliski_tam.ifadeler` içerme ilişkisini `F.instr(kolon, kolon)` ile sayıyordu; `instr`'in ikinci girdisi sabit metin olmak zorundadır, kolon verilince sorgu kurulurken hata verir. `kolon.contains(kolon)` ile değiştirildi. `iliski_tam` daha önce gerçek Spark'ta denenmemişti; şimdi dokuz ilişki türü gerçek Spark'ta sayılıp pandas sayımıyla karşılaştırılıyor.
- **«Tablonun Tamamında Say» (`kaynak_sayfa.iliski_say_baslat`, `ozet_spark._iliski_recetesi`).** Özet tarifinin yeni `iliski` modu: kolon özetini yeniden hesaplamadan yalnız sayılmamış bulguları tablonun bütün satırlarında sayar (ön filtre ve yeni kolonlar uygulanmış haliyle). Sonuç `t["iliski_tam"]`; kolon özetinden eskiyse ya da ön filtre / yeni kolonlar değiştiyse kullanılmaz. Bitince yorum kendiliğinden yenilenir. İptal edilir; arka uç yeniden başlarsa işe yeniden bağlanılır (öteki mod işleri gibi).
- **Bulgular tablosu.** Sütunlar: İlişki, Kolonlar, Kapsam, Bakılan Satır, Uyan Satır, Uymayan Satır, Oran. Sayılar tablonun tamamında sayıldıysa oradandır (Kapsam mavi «Tablonun tamamı»), sayılmadıysa seçilen satırlarındır (sarı «Seçilen satırlar»).
- **Düzenleme (`tablo_yorum.duzenle`, `gecerli_yorum`).** Yalnız son yorumda. Düzeltme kayıtta `elle` olarak ayrı durur; dil modelinin yazdığı değişmez, geri dönülür. Boş metin = madde çıkarıldı. Kolon düzeltmesi 03'teki `kolon_yorum` ile aynı kayıttır ve yeni yorumda da kullanıcınınki kalır.
- **Kullanıcının yorumu (`not_yaz`, `t["yorum_not"]`).** Kalıcıdır. Düzeltmeler ve yorumlar sonraki yorumlatmada dil modeline «KESİN BİLGİ» olarak gider (`kullanici_bilgisi`); çıkarılan madde «yeniden yazma» diye verilir. `bekleyen`: dil modelinin henüz okumadığı değişiklik sayısı.
- **Ekran.** Yazarken blok yeniden çizilmez (çizim kutudan çıkınca yapılır); bir öğe kaydedilince yalnız o öğe çizilir. «Düzenle» açılıp kapanınca başlık yerinden oynamaz; «henüz okumadı» çipi «Sizin Yorumunuz» başlığının yanındadır (üst başlığı alt satıra itmez).
- **Sınırlar.** Canlıda denenmedi. Sayım tabloyu baştan sona okur; birebir / belirleme türleri gruplama ister: çok büyük tabloda uzun sürer, süresi ölçülmedi (`iliski_tam["sure"]`). Aday ilişkiler yine seçilen satırlarda bulunur: seçilen satırlarda hiç görünmeyen bir ilişki aday olmaz. Var olan yorumlar yeniden yorumlatılana kadar eski dayanağıyla durur (sarı «İlk satırların sayılarıyla yazılmış»).
- **Testler.** `yorum_test` 61 (sunucu; dil modeli taklit, sayılar bağımsız pandas hesabıyla karşılaştırılır), `iliski_spark_test` 37 (gerçek Spark 3.5 = pandas), `yorum_ui.js` 29 (gerçek tarayıcı; sayım gerçek Spark'la). Regresyon: `soy_test` 26, `sayim_spark_test`, `sayim_uc_test` 13, `soy_ui.js` 23, `sayim_ui.js` 4.

## Depoda yalnız koda eklenen dosyalar durur

- **Kural.** GitHub'da Dataiku'ya eklenmeyen dosya bulunmaz. Kalan iki istisna: bu dosya (`OKU_ONCE.md`, işlerin kaydı) ve `araclar/surum_yaz.py` (parçaları üretir).
- **Çıkarılanlar.** `testler/`, `sunum/`, `docs/`, `geleneksel_feature_uretim.md`, `webapp/js_parcalari/README.md`, `.gitignore`. Depo geçmişinde dururlar.
- **Boş dosya yok.** `fe_agent/__init__.py` boştu (kopyalanacak içeriği yoktu); tek satırlık açıklama yazıldı. Dosya durur: klasörü paket yapar.
- **Sonuç.** Testler depoda tutulmaz; her işin testi çalışma sırasında geçici klasörde yazılıp çalıştırılır. `.gitignore` olmadığı için `__pycache__` ve `*.pyc` kayda eklenmemelidir (kayıttan önce `git status` ile bakılır).

## Dil modelinin yorumu: tarihçe kaldırıldı

- **İstek.** Yorum bloğundaki «Son: …» / «Önceki: …» çipleri (yorumun tarihçesi) gereksizdi; kaldırıldı.
- **Ekran.** `yorumCiz` yalnız son yorumu çizer. Seçilebilir sürüm çipleri (`.kts-yorum-surum`) yoktur; yerinde tek, tıklanmayan mavi künye çipi (`.kts-yorum-kunye`) durur: yazıldığı an · dayanak («tablonun tamamı: N satır») · tablo açıklamasıyla / yokken. `k.yorumSecili` kaldırıldı.
- **Kayıt.** `tablo_yorum.YORUM_EN_COK = 1`: yeni yorum yazılınca eskisi kayıttan düşer. Eski kayıtlarda duran önceki yorumlar sayfaya gönderilmez (`alan_kaydi` yalnız sonuncuyu verir) ve ilk yeni yorumda silinir. Kullanıcının kendi yorumları (`t["yorum_not"]`) ve 03'teki elle kolon yorumları bundan etkilenmez.
- **İş satırı.** «Dil modeli tabloyu yorumluyor: Dil modeli yorumluyor.» tekrarı düzeltildi; aşama adı «Cevabı bekleniyor» oldu.

## Dil modelinin yorumu: satır seçimi (ilk satırlar / rastgele / tablonun tamamı)

- **İstek.** Yorumun hangi satırlarla yazılacağı seçilebilsin: yalnız ilk 20 / 100 / 500 / 1.000 satır mı, hedef oranında rastgele mi, hedef + dönem + segment oranında rastgele mi, tablonun hepsi mi.
- **Ekran (`yorumCiz`).** Yorum bloğunun başlığının altında iki çip satırı (`.kts-yorum-secim`): «Satır Seçimi» (İlk Satırlar · Rastgele: Hedef Oranında · Rastgele: Hedef, Dönem ve Segment Oranında · Tablonun Tamamı) ve «Satır Sayısı» (20 · 100 · 500 · 1.000). Çipe basınca seçim HEMEN kaydedilir (`yorum_satir_sec`); yorum yalnız «Dil Modeline Yorumlat» ile yenilenir. Kullanılamayan seçenek soluk ve kesik çerçevelidir, nedeni üstüne gelince yazar. «Tablonun Tamamı»nda satır sayısı seçilmez. Çipler hep yerinde durur; seçim değişince hiçbir şey kaymaz.
- **Ne zaman hangisi açık.** Rastgele seçenekler ve «Tablonun Tamamı» yalnız Dataiku veri setlerinde; «Hedef Oranında» için Kolon Rolleri'nde hedef, «Hedef, Dönem ve Segment Oranında» için hedefle birlikte dönem ya da segment seçilmiş olmalıdır.
- **Rastgele seçim nasıl yapılır (`ozet_spark.tabakali_satirlar`; özet tarifinin `"satir"` modu).** Tablo iki kez taranır: önce her grubun (hedef, ya da hedef × dönem × segment) satır sayısı sayılır, sonra her gruptan payı kadar rastgele satır alınır. Kota tam sayıdır (en büyük kalan yöntemi) ve iki kademelidir (`kota_dagit_kademeli`): istenen satır ÖNCE hedefin değerlerine, sonra her hedef değerinin içinde dönem × segment gruplarına dağıtılır; böylece hedef oranı en çok 1 satır sapar. Tarih kolonları yıl-aya indirilir. Grup sayısı 2.000'i geçerse hata verir («Rastgele: Hedef Oranında»yı kullanın); «Tablonun Tamamı»nda sırayla daha az kolon denenir. Tohum sabittir: aynı tabloda aynı satırlar seçilir. Yapılandırmadaki ön filtre ve yeni kolonlar seçimden önce uygulanır.
- **Tablonun Tamamı ne demek.** Dil modeli milyonlarca satırı okuyamaz. Bu seçenekte: kolon sayıları (her seçenekte olduğu gibi) kolon özetinden, yani tablonun tamamından gelir; kolonlar arası bulguların HEPSİ yorumdan önce tablonun tamamında sayılır (`yorum_tam_say`); örnek değerler tablodan rastgele 1.000 satırdan alınır.
- **Ham satır saklanmaz.** Spark işinin yazdığı sonuç dosyası okunur okunmaz silinir (`yorum_satir_getir`, `delete_path`). Kayıtta (`t["yorum_satir_kayit"]`) yalnız türetilmiş veri durur: örnek değer metni, bulgu adayları, seçim bilgisi. Seçim, yapılandırma ve kolon özeti değişmedikçe tablo yeniden taranmaz.
- **Kendiliğinden yenileme tabloyu taramaz.** Açıklama / özet / sayım değişince yorum kendiliğinden yenilenirken kayıtlı seçim varsa o kullanılır; yoksa ilk satırlara düşülür ve yorumun başına sarı «Seçiminiz uygulanamadı: ilk satırlar kullanıldı» çipi gelir («Dil Modeline Yorumlat» seçimi uygular).
- **Künye ve kanıt.** Mavi künye çipi: yazıldığı an · kolon özetinin dayanağı · «satırlar: ilk N / rastgele N, … oranında / tablonun tamamı» · tablo açıklaması. Rastgele seçimden sonra ikinci mavi çip (`.kts-yorum-secim-kanit`): iki değerli hedefte «HEDEF = 1: tabloda %x · seçilen satırlarda %y» (ikisi de sayılarak); değilse grup sayısı ve en büyük pay farkı.
- **İş.** Satır seçimi ve «Tablonun Tamamı»ndaki sayım yorum işinin içindedir: iş satırında aşama yazar («Satırlar tablodan rastgele seçiliyor», «Bulgular tablonun tamamında sayılıyor», «Cevabı bekleniyor») ve «İptal» hepsini durdurur.
- **Canlıda denenmedi.** Yerel Spark ve tarayıcıda sınandı; Dataiku'da `"satir"` modunun süresi çok büyük tabloda ölçülmedi (tablo iki kez taranır).

## Tasarım Tahtası: «Koddan Ekle» (çizimi kod olarak yapıştırma)

- **İstek.** Çizim kod olarak depoya konsun; kopyalanıp tahtaya yapıştırılınca oluşsun ve sonradan elle düzenlenebilsin (dosya taşınamayan, yalnız metin kopyalanabilen ortam için).
- **Nasıl kullanılır.** Tahta başlığındaki «Koddan Ekle» düğmesi ya da tahtanın menüsü (sol üstteki üç çizgi) → «Koddan Ekle» → kodu kutuya yapıştır → «Ekle». Panodaki tahta kodu tahtanın üstünde Ctrl+V ile de eklenir (tahtada kopyalanmış öğe varsa Ctrl+V onu yapıştırır; o durumda menüyü kullanın).
- **Kod nedir.** «Dosyaya Kaydet»in yazdığı `.tahta.json` dosyasının metnidir (`"tur": "amp-tasarim-tahtasi"`); ayrı bir biçim yoktur. Başında / sonunda ``` satırları olsa da okunur.
- **Ne olur.** Çizim AÇIK tahtaya katılır, tahtadaki çizim silinmez. Tahta boşsa çizim görünen alana sığdırılır, değilse görünen alanın ortasına konur. Eklenenler sıradan öğelerdir: taşınır, yazısı ve rengi değişir, silinir, geri alınır; oklar şekillere bağlı kalır. Geçersiz metinde pencere açık kalır ve nedeni yazar.
- **Kod (`webapp/app.js`).** `ttKodEkle(metin, ne)`: «Dosyadan Ekle» (`ttDosyaOku`), «Koddan Ekle» penceresi (`ttMenuCiz`, `m.tur === "kod"`) ve Ctrl+V (`paste` dinleyicisi) aynı işlevi kullanır; öğeler `ttOgeTemiz` denetiminden geçer.
- **Hazır kod: `tahta_kodlari/gelistirme_plani.tahta.json`.** Güncel akışın ve zaman planının çizimi. Kutular temizdir (el çizimi değil). Kırmızı dolu kutu veri, beyaz kırmızı çerçeveli kutu işlem, açık kırmızı kutu insan onayı, siyah çerçeveli kutu süredir. İçinde beş adım, her adımın çıktısı, proje hafızası, en geç bitiş tarihleri, ara demo ve uçtan uca demo var. Dosyanın tamamı kopyalanıp «Koddan Ekle»ye yapıştırılır.
- **Kod uygulamaya gömülü değildir.** `tahta_kodlari/` klasörü yalnız kopyalanacak metni tutar. Uygulama bu klasörü okumaz. Çizim her seferinde yapıştırılan metinden üretilir. Metin değiştirilip yapıştırılırsa değişmiş hali çizilir. Aynı metin ikinci kez yapıştırılırsa ikinci bir kopya eklenir, önceki (elle düzenlenmiş) çizim değişmez.
- **Eklenen çizim tahtanın kendi kaydına girer.** Ekleme ve sonraki her elle düzenleme tahtanın kendiliğinden kaydıyla saklanır. Sayfa yenilense de durur, yalnız kullanıcı silince gider.

## Tasarım Tahtası: Tam sayfa

- **Nerede.** Tahta başlığında, liste düğmesinin yanındaki çapraz oklu düğme. Menüde (≡) «Tam Sayfa» satırı da aynı işi yapar.
- **Ne yapar.** Açık tahtanın kutusu (başlık, araçlar, çizim alanı, dil modeli satırı) uygulamanın bütün alanını kaplar. Sol menü, sayfa başlığı ve tahta listesi görünmez. Asistan düğmesi bu görünümde gizlenir.
- **Çıkış.** Aynı düğmeye yeniden basılır. Başka sayfaya geçilince ya da açık tahta kalmayınca kendiliğinden kapanır.
- **Kayıt.** Yalnız görünümdür. Çizime ve kayda dokunmaz, sayfa yenilenince normal görünüm gelir.
- **Kod.** `webapp/app.js`: `ttTamSayfa`, `ttTamYaz`. `webapp/style.css`: `.tt-sag.tt-tam`.

## Kaynak Tablolar: Onaydan sonra rol değişince sonraki bloklar kapanmaz

- **Sorun (canlıda görüldü).** Yapılandırma onaylandıktan sonra bir rol değişince (hedef ya da segment eklemek gibi) onay düşüyor ve 2–5 numaralı bloklar kapanıyordu. Hesaplanan kolon özeti kayıtta durduğu halde görünmüyor, kaydolmamış gibi duruyordu.
- **Yeni davranış.** Onay yine düşer, kendiliğinden onay verilmez. Sonraki bloklar açık kalır. Genel Bakış ve öteki sonuçlar görünür.
- **Ekranda.** Yapılandırma başlığında ve onay çubuğunda sarı «Roller değişti: Yeniden onaylayın» çipi durur. «Onayla» dolu renklidir. «Aşamalar» satırında «Roller Değişti» yazar.
- **Eski seçime dönülürse** onay geri gelir (değişmedi). Hiç onaylanmamış ve geçilmemiş tabloda bloklar eskisi gibi kapalıdır.
- **Eski kayıtlar.** Onayı bu yüzden düşmüş tablolarda kayıt değiştirilmez. Yeni kod yapıştırılınca bloklar kendiliğinden açılır.
- **Kod.** `fe_agent/kaynak_sayfa.py`: `blok_onaylari` Yapılandırma için `"degisti"` kararını döndürür (`rol_onay` kayıtlı ama şimdiki seçimin imzasını tutmuyor). `webapp/app.js`: `blokOnayCiz`.

## Dil modelinin yorumu: kesilmeyen değerler, tekli sayım, kırılımlar

- **Sorun (canlıda görüldü).** Kolon yorumunda dil modeli değerleri kendisi kısaltıyordu (22 değerli kolonda üç değer ve «...»). Bir bulgu tablonun tamamında sayılamayınca yeniden saymanın yolu yoktu, düğme de çıkmıyordu. Segment bazında adet, oran, tutar yorumda hiç yoktu. «Tablonun Tamamı» seçiliyken rol değişince kendiliğinden yenilenen yorum ilk satırlara düşüyordu.
- **Değerler sütunu.** Kolonlar tablosuna «Değerler» sütunu geldi. Değerleri kod yazar (kolon özeti ve dağılım dosyası, tablonun tamamı): Kategorik kolonda bütün değerler satır sayısı ve payıyla (en çok 60, kalanı «N değer daha»), sayı kolonunda en küçük / medyan / ortalama / en büyük, tarih kolonunda aralık. Kişisel veri kolonunda gri «Paylaşılmaz».
- **Dil modeli kısaltamaz.** Sistem yönergesine kural 11 eklendi. «(A, B, ...)» gibi liste kodla atılır (`tablo_yorum.kisaltma_suz`) ve yorum bir kez daha uyarıyla istenir. Dil modeline giden değer listesi de kesilmez (`DEGER_EN_COK = 60`). Baz tablo önerisine de değerlerin tamamı gider (`baz_oneri.bilgi_metni`).
- **Tekli ve toplu sayım.** Bulgular tablosunda «Sayım» sütunu: Satırdaki «Say» yalnız o bulguyu sayar, sayılmış bulguda «Yeniden Say» yazar. Başlıkta «Eksikleri Say (N)» ve «Tümünü Say». Sayılamayan bulgu «eksik» sayılır ve Kapsam çipinde «Sayılamadı» yazar. İstek: `iliski_say` + `anahtar` / `hepsi` / `kirilim`.
- **Kırılımlar.** Yeni bölüm. Hedef kolonu, segment kolonları ve dönem kolonu (ay düzeyinde) için her değerin satır adedi, payı, hedef oranı ve seçilen sayı kolonunun dolu satırı, toplamı, ortalaması, en küçüğü, en büyüğü. Tablonun tamamından, tek taramayla (`iliski_tam.kirilim`). «Kırılımları Hesapla» ile ya da «Tablonun Tamamı» yorumunun içinde kendiliğinden hesaplanır. Ayrı iş türü yoktur, sayım işinin içindedir.
- **Kırılımsız, ayrı ayrı, birlikte.** Tablonun ilk satırı «Tablonun tamamı»dır (kırılımsız). Her segment kolonu ayrı ayrı kırılır. İki segment kolonu seçildiyse «A + B» çipi ikisinin birlikte kırılımını verir (ilk üç segment kolonunun ikilileri). Tablo yeniden taranmaz, aynı taramanın sonucundan çıkar.
- **Üst grup / alt kırılım.** İki segment kolonu için kod tablonun tamamında bakar: Bir kolonun her değeri ötekinin tek bir değerinin altındaysa «İÇ İÇE» (mavi çip: «B, A kolonunun alt kırılımı»), iki yönde de öyleyse «BİREBİR». Dil modeline `İLİŞKİ` satırı olarak gider. Dil modeli hangi kolonun kullanılacağına karar vermez, ilişkiyi söyler.
- **Segment değeri başına değişken.** `YAPILABİLECEK İŞLEMLER` listesi ve iki yönerge (yorum, baz tablo önerisi) segment kolonunun her değerini ayrı dilim olarak önermeyi söyler: Ölçüler hem bütün satırlar hem her segment değeri için, pencerelerle (son 1, 2, 3, 7 gün gibi) ve öteki süzgeçlerle (hafta sonu, saat dilimi) çarpılır. Üretimi baz tablo adımı yapar (`degisken_uretim`, «deger» süzgeci). İç içe iki segment kolonunda yalnız alt kırılım kolonu süzgeç yapılır.
- **Kırılımın sınırları.** Farklı değeri 50'den çok olan hedef / segment kolonu kırılıma girmez (çipte adı yazar). Sayı kolonu: Kolon özetinin «sayısal» dediği, rolü olmayan, kimlik benzeri olmayan ilk 12 kolon. Hedef oranı: İki değerli hedefte az olan değerin payı. Kimlik sayısı ve segment olmayan kolonların çaprazı yoktur.
- **Dil modeline giden.** `KIRILIMLAR` (aynı sayılar, kod yazdı) ve `YAPILABİLECEK İŞLEMLER` (özetleme anahtarı, zaman pencereleri, sayı kolonlarında alınabilecek ölçüler, değer kırılımı yapılabilecek kolonlar, süzgeç boyutları, kullanıcının seçtikleri). Baz tabloda oran, pay, fark üretilmediği açıkça yazar. Dil modeli sayı hesaplamaz, verilen sayıyı aynen kullanır.
- **Eskime.** Kolon özeti, ön filtre, yeni kolonlar ya da hedef / dönem / segment seçimi değişince kırılım «eski» olur ve yeniden hesaplanması istenir. İçerik `kirilim.json` dosyasındadır, kayıtta yalnız künyesi durur (`t["kirilim"]`).
- **Kendiliğinden yenileme.** Seçilmiş satırların kaydı artık rollerden bağımsız bir imzayla da aranır (`_yorum_satir_imzasi(gevsek=True)`). Rol değişse de kendiliğinden yenilenen yorum seçilmiş satırları kullanır. Eski kayıtlarda bu imza yoktur, bir kez «Dil Modeline Yorumlat» gerekir.
- **Eski yorumlar.** Kısaltılmış yorum kaydı kendiliğinden düzelmez. «Dil Modeline Yorumlat» yenisini yazar. «Değerler» sütunu eski yorumda da görünür.
- **Kod.** `fe_agent/iliski_tam.py` (`kirilim`), `ozet_spark.py` (`_iliski_recetesi`), `kaynak_sayfa.py` (`iliski_say_baslat`, `iliski_eksikleri`, `kirilim_*`, `yorum_tam_say`), `tablo_yorum.py` (`kolon_degerleri`, `kisaltma_suz`, `kirilim_satirlari`, `islem_satirlari`, `alan_kaydi`), `baz_oneri.py`, `llm.py` (kural 11 ve 12), `webapp/app.js` (`yorumKanit`, `yorumKirilim`, `yorumDeger`, `sayIste`), `webapp/style.css`.
- **Canlıda denenmedi.** Yerel Spark ve tarayıcıda sınandı. Çok büyük tabloda kırılım taramasının süresi ölçülmedi.

## Dil modelinin yorumu: Satır seçimi işi canlıda düşüyordu

- **Sorun (canlıda görüldü).** «Tablonun Tamamı» ve iki rastgele seçenekte satırları tablodan getiren Spark işi «SocketAuthServer.getResult ... Exception thrown in awaitResult» hatasıyla düşüyordu. İş düşünce seçilmiş satırların kaydı hiç yazılmıyor, kendiliğinden yenilenen her yorum da sarı «Seçiminiz uygulanamadı» çipiyle ilk satırlara düşüyordu. İki belirti aynı kökten geliyordu.
- **Neden.** Yürütücülerde Python yok (`amp_spark.harita_ifadesi` ve `profil_spark` başındaki not). Sürücüdeki listeden `createDataFrame` yürütücüde Python ister ve iş düşer. Satır seçimi bu kurala uymayan tek yerdi: Tabaka oranlarını listeden `createDataFrame` ile kuruyor, sonucu da `toPandas()` ile alıyordu. `toPandas()` Arrow açık kümede işi ayrı bir iş parçacığında koşturduğu için hata «getResult» diye geliyor, asıl neden metnin kesilen bölümünde kalıyordu. Canlıdaki hatanın tam metni görülmedi, neden bu kuraldan çıkarıldı.
- **Yeni yol.** `ozet_spark.tabakali_satirlar` çalışan öbür işlerle (kolon özeti, tablonun tamamında sayım, kırılımlar) aynı yolu kullanır: Saf Spark ifadeleri ve `collect()`. Birinci geçiş tabakaları sayar. İkinci geçiş her tabakadan kotasının üç katı artı 20 aday satırı rastgele sayıyla süzer (tabaka oranı saf Spark haritasıdır) ve sürücüye alır. Kota kadarı (rastgele sayısı en küçük olanlar) sürücüde seçilir. Pencere, birleştirme, karıştırma, `createDataFrame`, `toPandas()` yoktur. Tarih kolonları Spark'ta yazıya çevrilir, Python tarihine sığmayan değer (9999 yılı gibi) toplarken hata vermez. Boş değerli büyük tam sayı kesirliye dönmez.
- **Hata metni.** `ozet_spark.hata_metni`: Spark / Java hatasında kök neden (zincirin son «Caused by:» satırı) başa yazılır, yığın satırları atılır. Önceden metnin ilk 500 karakteri alınıyordu ve neden hiç görünmüyordu. `kaynak_sayfa._mod_isi_kos`: İş başarısız bitince tarifin sonuç dosyasına yazdığı neden gösterilir («Satır seçimi yapılamadı: Kök neden: ...»). Önceden Dataiku'nun iş özeti gösteriliyor ve iş «Kolon özeti işi» diye adlandırılıyordu.
- **İş yine düşerse.** «Tablonun Tamamı»nda yorum düşmez. Örnek değerler ilk satırlardan alınır, bulguların sayımı ve kırılımlar yine tablonun tamamında yapılır. Başlıkta sarı «Rastgele satırlar getirilemedi: İlk satırlar kullanıldı» çipi çıkar, neden çipin üzerinde yazar. Satır kaydı yazılmaz, bir sonraki «Dil Modeline Yorumlat» yeniden dener. İki rastgele seçenekte ilk satırlara düşülmez, iş nedeniyle birlikte hata verir (o seçeneklerde satırların kendisi istenmiştir). İptal ilk satırlara düşürmez.
- **Kod.** `fe_agent/ozet_spark.py` (`tabakali_satirlar`, `_satirlari_topla`, `_satir_cercevesi_ham`, `hata_metni`), `kaynak_sayfa.py` (`_mod_isi_kos`), `tablo_yorum.py` (`_calistir`, `_satir_kaydi_kur`, `secim_ozeti`), `rehber.py`, `webapp/app.js` (sarı çip).
- **Canlıda denenmedi.** Yerel Spark'ta Arrow açıkken, `toPandas()` ve `createDataFrame` yasaklanmışken sınandı. Yerel Spark'ta yürütücüde Python vardır, canlıdaki koşul birebir kurulamadı.

## Baz veri seti: tek kaynak tablodan kimlik başına tek satır (özetleme adayı, metin konuları, sadeleşen ekran)

- **Amaç.** Filtrelenmiş ve hedefi eklenmiş tek işlem tablosundan tekil kimlik başına tek satırlık veri seti. Oran, fark, önceki pencere farkı gibi türevler burada üretilmez; model akışında baz tablodan türetilir. Kurallar tabloya özgü değildir: Başka kaynak tabloda da kolon özetinden, kimlik içi profilden ve kolonlar arası bulgulardan aynı yolla kurulur.
- **Blok sırası değişti.** 1 Yapılandırma, 2 Genel Bakış (yalnız kolon özeti), **3 Dil Modelinin Yorumu** (ayrı blok), 4 Tanımlar, 5 Düzenleme, 6 Örneklem. Yorum bloğu yorum yazılmadan da onaylanır. Eski kayıtta «yorum» kararı yoktur: Tanımlar onaylanmış ya da geçilmişse yorum da onaylı sayılır, açık bloklar kapanmaz (`kaynak_sayfa.blok_onaylari`).
- **Düzenleme bloğu sadeleşti.** Ana yol üç adımdır: 5.1 Kimlik İçi Profil, 5.2 Kimlik Başına Özetleme, 5.3 Sade Veri Seti. 5.4 Dil Modelinin Düzenleme Önerisi isteğe bağlıdır ve sondadır. 5.2'de üstte iki satır kalır: «Kapsam» (Temel / Geniş / Tam) ve «Özetleme» (değişken sayısı, «Uygula» ya da «Uygulandı» ve «Kaldır»). «Yürürlükte» ve «Kodun Adayı» satırları kalktı. Dil modelinin özetleme önerisi tek satırdır, «Dil Modeline Önerdir» açar. Profilin kolon tablosu «Kolonları Göster» ile açılır, «Özetleme» sütunu kalktı (ne üretileceği 5.2'deki tabloda yazar).
- **Sıradaki adım.** Sade tablo oluşunca 5.3'te dolu renkli «Sekmesine Git» düğmesi çıkar. Sade tablonun sekmesinde «Baz Tabloya Git» «Birleştirme» sekmesini açar. Tek tabloda adım eklemeden «Baz Tabloyu Oluştur» sade tabloyu baz tablo olarak yazar (bu davranış önceden de vardı).
- **Karşı taraf.** İşlemin iki tarafının eş kolonları adlarından bulunur (`ozet_aday._taraf_ciftleri`): Numara çiftleri, ad çifti, özellik çiftleri. Karşı tarafın değeri en az eksiği olan çiftten alınır. Yer tutucu değer (kolon özetinde negatif en küçük değerin yığıldığı sayı ya da sıfır) boş sayılır. Gönderenle alıcının aynı kişi olduğu işlem «kendi hesapları arası» diye ayrı yön dilimidir ve karşı taraf sayılmaz.
- **Yeni ölçüler.** `kt_hhi` (karşı taraf paylarının kareleri toplamı, işlem sayısından), `kt_ent` (entropi), `kt_hhit` (tutardan). Karşı taraf başına ayrıntı istedikleri için baz tabloda üretilir. Pencereler gün + «bütün geçmiş». Günün dört saat dilimi, hafta sonu ve aynı soyad dilimleri.
- **Alınmayanlar.** Numara ve kod kolonlarının toplamı ve ortalaması alınmaz. Tümüyle boş kolon ve başka kolonun kopyası olan kod kolonu varsayılan olarak alınmaz. Başka bir metin kolonunu içinde taşıyan metin kolonundan ayrıca konu çıkarılmaz.
- **Metin konuları.** 5.2'deki tabloda açıklama metni kolonunun satırında iki düğme: «Konuları Çıkar» hazır sözlükle çalışır (`metin_tema.HAZIR_KONULAR`, dil modeli kullanılmaz, yalnız kolonda gerçekten geçen sözcükler konu olur), «Dil Modeline Çıkart» tabloya özgü konuları bulur. Her konu bir dilimdir: Konu başına adet ve tutar değişkenleri üretilir. Kayıtta `yol` alanı hangisiyle çıkarıldığını söyler.
- **Sınama.** Kaynak tabloya benzer uydurma veride (gösterim amaçlıdır) üretilen sorgu yerel Spark'ta çalıştırıldı: Kimlik başına tek satır, 520 değişken (Temel kapsam). 84 denetimde sayılar bağımsız pandas hesabıyla ve motorun pandas yoluyla aynı çıktı.
- **Canlıda denenmedi.** Çok büyük tabloda sorgunun süresi ölçülmedi. İlk denemede «Temel» kapsamla başlanması önerilir.
- **Kod.** `fe_agent/degisken_uretim.py`, `fe_agent/ozet_aday.py`, `fe_agent/baz_oneri.py`, `fe_agent/metin_tema.py`, `fe_agent/kaynak_sayfa.py`, `fe_agent/rehber.py`, `webapp/app.js`, `webapp/style.css`.

## Baz veri seti: takvim, tutar dilimi, günlük yoğunluk, yeni karşı taraf; «Sıradaki adım» satırı

- **Sıradaki adım.** Her tablonun başında, «Aşamalar» satırının altında tek cümle ve tek düğme durur (`kaynak_sayfa.sonraki_adim`). Cümle tablonun o anki durumundan kodla yazılır: Tekil kimlik seçilmemişse onu, blok onayı bekliyorsa onayı, profil yoksa «Profili Hesapla»yı, özetleme uygulanmamışsa «Uygula»yı, sade tablo yoksa «Sade Tabloyu Oluştur»u, sade tablo hazırsa sekmesini, kimlik başına özetlenmiş tabloda eksik açıklamayı ya da «Baz Tabloya Git»i söyler. Süren iş varken «Bitince bu satır yenilenir» yazar. Düğme ilgili bölüme ya da onay çubuğuna kaydırır ve kısa süre kırmızı çerçeveyle gösterir. Hesaplanamazsa sayfa satırsız açılır.
- **Takvim süzgeci** (`fe_agent/takvim_tr.py`, süzgeç türü `takvim`). Resmî tatil, Ramazan ve Kurban Bayramı günleri, bayramdan önceki 7 gün, ay başı (1 - 5), ay ortası (13 - 17), ay sonu (26 ve sonrası) ve haftanın yedi günü. Bayram günleri 2008 - 2032 için kodda listelidir. Arife ve idari izin sayılmaz. Bu dilimler yalnız son 30 gün ve daha uzun pencerelerde üretilir (`pencere_en_az`): Kısa pencerede hemen hep 0 olurdu. Haftanın günü Temel kapsamda kendiliğinden alınmaz.
- **Tutar dilimi.** Tutar kolonu düşük, orta, yüksek ve yuvarlak diye dilimlenir. Sınırlar kolon özetindeki ortanca ve %95'lik değerdir, yuvarlak dilim ortancanın basamağındaki 10'un kuvvetinin katlarıdır (süzgeç türü `aralik`, dilimde `kat`). Kolon özetinde ortanca yoksa satır çıkmaz.
- **İki tarafta aynı değer.** Gönderenle alıcının eş özelliği (ör. banka kodu) aynı olan işlemler ayrı dilimdir.
- **Yeni ölçüler.** `kt_yeni`: Kimliğin o karşı tarafla ilk işlemi pencerenin içinde olan karşı taraf sayısı (yalnız «son N gün» pencerelerinde). `gn_enb`: Bir günde yapılan en çok işlem sayısı. `gn_top`: Bir günlük toplamın en büyüğü. Günlük ölçüler kimlik ve gün düzeyinde ikinci bir sıralama ister. Temel kapsamda kendiliğinden alınmaz, «Günlük yoğunluk» satırından alınır. Konusu çıkarılan metin kolonu için açıklaması dolu işlem sayısı da üretilir.
- **Hazır konular genişledi.** Market ve alışveriş, avans ve prim, iade, elden ve nakit, hukuk ve icra, emeklilik ve sosyal ödeme.
- **Spark.** Farklı değer sayısı `SIZE(COLLECT_SET(...))` ile, farklı karşı taraf sayısı «karşı tarafın o koşuldaki satır sayısının tersi» toplanarak hesaplanır. `COUNT(DISTINCT ...)` Spark'ta her farklı sayım için satırları çoğaltıyordu (Expand): Geniş kapsamda yerel deneme 15 dakikadan 1 dakikaya indi. Satırlar bir kez, anahtara göre dağıtılır (`DISTRIBUTE BY`): Planda tek karıştırma kalır. Sade tablo işinde karıştırma bölmesi sayısı satır sayısına göre yükseltilir (milyon satıra bir bölme, en çok 4.000, yalnız kümenin ayarı daha küçükse).
- **Çok değişkende parçalı çalışma** (`sade_ozet.PARCA_EN_COK`, `sade_ozet.PARCA_KARAKTER`, `sade_ozet.SABITLE_ESIK`, `degisken_uretim.parca_sinirlari`, `ornek_spark.ozet_calistir`). Tek sorguda en çok 1.200 değişken ve yaklaşık 700.000 karakterlik ifade üretilir. Fazlası parçalara bölünür, her parça ayrı toplanır ve sonuçlar anahtarda birleştirilir (anahtardaki boş değer de eşit sayılır). Temel kapsam tek sorgudur, Geniş 3, Tam 10 parçadır. İki nedeni var, ikisi de yerel Spark'ta ölçüldü. Hız: 3 milyon satırda 3.400 değişkenli tek sorgu 955 saniye, aynı iş üç parçada 473 saniye sürdü (700 değişkende parçalamanın yararı yok: 88 ve 90 saniye). Bellek: Yaklaşık 11.000 değişkenli tek sorgu 3 GB bellekle düştü. Toplam değişken 4.000'i geçince her parça hesaplanınca sabitlenir (`localCheckpoint`: Sonuç yürütücülerde tutulur, planı kesilir) ve Tam kapsam 2 GB ile çalışır. Daha azında sabitlenmez.
- **Sorgu metni işe taşınmaz** (`sade_ozet.is_ayari(tasima=True)`, `degisken_uretim.is_sorgulari`, `ornek_spark.ozet_sorgulari`). Sade tablo işinin isteği proje değişkenine yazılır. Özetleme sorgusu bu isteğin içindeydi: Temel kapsamda 190 bin, Geniş'te 680 bin, Tam'da 3,4 milyon karakter. Şimdi isteğe yalnız tarif konur (her kapsamda yaklaşık 11 bin karakter) ve iş sorguyu aynı işlevle kendisi kurar. Uygulama sorguyu iş başlamadan yine bir kez kurar, kurulamıyorsa iş başlamaz. İşin kurduğu sorgunun uygulamanınkiyle harfi harfine aynı olduğu üç kapsamda, üç ayrı süreçte sınandı. Sorgusu hazır gelen eski istek olduğu gibi çalışır. Proje değişkeninin canlıda bir boyut sınırı olup olmadığı bilinmiyor, bu değişiklik o riski kaldırmak içindir.
- **Pandas yolu** (`degisken_uretim.pandas`, `PANDAS_PARCA`). Satır düzeyindeki geçici kolonlar 400 değişkende bir toplanıp bırakılır. Hepsi birden tutulurken bellek satır × değişken kadar büyüyordu: 30 bin satırlık tabloda Geniş kapsam 3 GB kullanıyordu, şimdi 0,5 GB.
- **Tarih parçaları.** Spark sorgusunda yıl, ay, gün ve saat `YEAR`, `MONTH`, `DAY`, `HOUR`, `MINUTE`, `SECOND` ile alınır. `EXTRACT(.. FROM ..)` Spark'a 2.4 sürümünde geldi, bu işlevler 1.5'ten beri vardır.
- **Çok değişken uyarısı.** Aday 4.000'den çok değişken üretecekse «Özetleme» satırında sarı «Çok değişken» çipi çıkar. Engel değildir.
- **Elle kurulan özetleme adımı** («Birleştirme» sekmesi). Süzgeç boyutunda «Takvim günü» ve «Yön» türleri listeden seçilir, sayı aralığında «Ya da katı» kutusu vardır, ölçü listesinde yeni ölçüler yer alır.
- **Yorum metni.** Dil modelinin yorumu cümlelere bölünürken «ör.», «vb.», «bkz.» gibi kısaltmalardan sonra bölünmez (yarım cümle kalıyordu). Dil modeli kolon hükmünü büyük harfle geri yazdıysa («KESİN DEĞİL» gibi) düz yazıya çevrilir.
- **Son adım çıkmazı** (`kaynak_sayfa.kolonu_alinan_tablolar`, `_sade_tabloyu_ekle`, `sonraki_adim`). Baz tablo, adım kurulmadıysa sayfada kullanılan tek tablodan kurulur. Sade tablo oluşunca yalnız kaynağı kenara alınıyordu. Kolonu alınan öteki tablo (ör. hedefin geldiği tablo) kullanılır kalıyor, «Baz Tabloyu Oluştur» kapalı duruyordu. Artık sade tabloya kolonu alınmış tablolar da zincir boyunca kenara alınır («Geri Getir» ile döner). Sayfada kullanılan başka tablo kalırsa «Sıradaki adım» bunu adıyla söyler ve düğmesi «Öteki Tabloları Kenara Al» olur. Kenardaki tabloda satır «Bu tablo kenarda» der, düğmesi «Geri Getir»dir. Birleştirme listesinde kenardaki tablo «Kenarda» yazar.
- **Özetlenmiş tabloda bloklar kilitlenmez** (`app.js blokOnayCiz`). Kimlik başına özetlenmiş sade tabloda aşamalar isteğe bağlıdır. Bloklar sırayla kilitli kaldığı için «Eksik Kolonları Göster» kapalı Tanımlar bloğuna gidiyor, hiçbir şey göstermiyordu. Bu tabloda bloklar açık gelir. Onay yine elle verilir.
- **Geniş tablo ekranı.** İşin gerçek çıktısıyla ölçüldü: 726 kolonlu tabloda sekme 2 saniyede açılır, 3.383 kolonluda 2,2 saniyede. Kolon listeleri sayfalıdır. Baz tablonun isteği tek tablodan kurulurken 145 karakterdir (sorgu `SELECT * FROM T0`), kolon sayısıyla büyümez.
- **Sınama.** Kaynak tabloya benzer uydurma veride (gösterim amaçlıdır) yerel Spark: Temel 718, Geniş 3.375, Tam 10.941 değişken. Takvim dilimleri bağımsız bir tatil paketiyle, öteki aileler bağımsız pandas hesabıyla karşılaştırıldı. Motorun pandas yolu ile Spark sonucu üç kapsamda da bütün değişkenlerde aynı (Temel 136, Geniş 164, Tam 173 denetim). «Sıradaki adım» 22 durumda ve ekranda uçtan uca sınandı. Sade tablo işi, sayfanın isteği kurmasından işin kendi işlevine (`ornek_spark.recete_calistir`) kadar yerel Spark'ta uçtan uca çalıştırıldı (Dataiku'nun okuma ve yazma çağrıları taklit edilerek): Temel, üç parçalı Temel ve Geniş kapsamda kimlik başına tek satır, anahtar + değişken sayısı kadar kolon. Sorgu Spark'ın katı (ANSI) kipinde de hatasız çalıştı. Tarih kolonları tarih, zaman damgası ya da metin türünde, sayı kolonları tam sayı / kesirli ya da ondalık (DECIMAL) türünde verildiğinde iş 718 değişkende aynı sayıları üretti. Tek dönemi bırakan ön filtreyle birlikte de çalıştı.
- **Canlıda denenmedi.** Çok büyük tabloda sürenin ölçümü yok. Yerel Spark'ta (4 çekirdek) 3 milyon satırda Temel kapsam 88, Geniş kapsam 473 saniye sürdü. Bu, milyon satır başına Temel'de yaklaşık 2, Geniş'te yaklaşık 10,5 çekirdek dakikası demektir. Süre satır sayısıyla doğru orantılı kabul edilirse canlıdaki süre bu sayının satır (milyon) ile çarpılıp çekirdek sayısına bölünmesiyle kabaca kestirilir. Bu bir kestirimdir, kümede ölçülmedi. İlk denemede Temel kapsam, mümkünse tek dönemi bırakan bir filtre adımıyla başlanması önerilir.
- **Kod.** `fe_agent/takvim_tr.py` (yeni), `fe_agent/degisken_uretim.py`, `fe_agent/ozet_aday.py`, `fe_agent/baz_oneri.py`, `fe_agent/baz_denetim.py`, `fe_agent/metin_tema.py`, `fe_agent/llm.py`, `fe_agent/sade_ozet.py`, `fe_agent/ornek_spark.py`, `fe_agent/adim_donusum.py`, `fe_agent/kaynak_sayfa.py`, `fe_agent/tablo_yorum.py`, `fe_agent/duzen_oneri.py`, `fe_agent/rehber.py`, `webapp/app.js`, `webapp/style.css`.

## Baz veri seti: yön bazında bütün ölçüler, yöne göre kırılım, tutarla dağınıklık

- **Neden.** Örnek alınan elle yazılmış baz tabloda hemen her değişken önce yöne (giden, gelen) göre ayrılıyor, sonra hafta sonu, saat dilimi ve kategoriyle birlikte sayılıyordu. Platformda yön dilimlerinde Temel ve Geniş kapsamda yalnız adet, toplam ve farklı karşı taraf sayısı vardı. «Hafta sonu giden» gibi ikili dilim hiç yoktu.
- **Yön dilimlerinde bütün ölçüler** (`tarif["yon_tam"]`, `degisken_uretim._olcu_uygun`). Yön alındıysa giden, gelen ve kendi hesapları arası işlemler için her ölçü hesaplanır: Ortalama, en küçük, en büyük, standart sapma, işlem yapılan gün ve ay sayısı, en yeni ve en eski işlemin kaç gün önce olduğu, farklı değer sayıları, karşı taraf ölçüleri, günlük yoğunluk. Kapsamın «dilimlerde yalnız şu ölçüler» kısıtı yön için geçmez, öteki dilimler için aynen sürer.
- **Yöne göre kırılım** (aday tablosunda «Yöne göre kırılım» satırı, `tarif["yon_capraz"]`, `degisken_uretim._birlesimler`). Giden ve gelen işlemler hafta sonu, saat dilimi, kod değeri ve metin konusuyla birlikte de sayılır: «hafta sonu giden», «gece gelen», «<kod değeri> giden», «kira konulu gelen». Bu ikili dilimlerde Temel ve Geniş kapsamda adet ve toplam, Tam kapsamda ayrıca ortalama, en büyük ve en yeni işlemin kaç gün önce olduğu hesaplanır. Kendi hesapları arası işlemler ikili dilime girmez. Takvim (tatil, bayram, ayın günü), tutar dilimi, aynı soyad ve iki tarafta aynı değer dilimleri yönle birleştirilmez. Satır kapatılabilir: Kapalıyken ikili dilim üretilmez.
- **Üretilmeyenler** (`_olcu_uygun`). Karşılıklı işlem yapılan karşı taraf sayısı tek yönün diliminde hep 0 olurdu, yön dilimiyle üretilmez. Kendi hesapları arası işlemde karşı taraf yoktur, bu dilimde karşı taraf ölçüsü üretilmez. Tam kapsamda bu değişkenler önceden üretiliyordu (hep 0 ya da boş), artık yok.
- **Yeni ölçü** `kt_entt` (kod `KTET`): Tutar toplamının karşı taraflara dağılımının dağınıklığı (entropi). 0 hepsi tek karşı tarafla demektir. Toplam sıfır ya da eksiyse boştur. Toplamı artı olmayan karşı taraf paya girmez.
- **Açıklamalar.** Kod değeri diliminin açıklaması «<kolon> = <değer> olan satırlarda» diye yazılır (önceden yalnız değer yazıyordu). Konu diliminin açıklaması «<konu> konulu satırlarda».
- **Kategori ikililerinde uzun pencere ölçüleri** (`tarif["yon_capraz"]["uzun"]`, `degisken_uretim._ikili_uzun`). Kod değeri ve metin konusuyla kurulan ikili dilimlerde («<kod değeri> giden», «kira konulu gelen») yalnız en uzun pencerede (bütün geçmiş) ayrıca standart sapma, en yeni ve en eski işlemin kaç gün önce olduğu ve işlem yapılan ay sayısı hesaplanır. Her pencerede üretilmez: Değişken sayısı tutulur, bu ölçüler zaten pencereden bağımsız bilgi taşır.
- **Önceki dönem** (aday tablosunda «Önceki dönem» satırı, `tarif["aralik"]`, `degisken_uretim._pencere_uygun`). Her gün penceresinin hemen öncesindeki aynı uzunluktaki dönem ayrıca sayılır: Son 7 gün için 8 - 14 gün önce, son 30 gün için 31 - 60 gün önce. Bu dönemlerde yalnız adet ve toplam hesaplanır. Dilimsiz, yön, kod değeri ve metin konusu dilimleriyle ve bunların yönle ikilileriyle üretilir. Hafta sonu, saat, takvim ve tutar dilimleriyle üretilmez. Pencere kodu `O<N>G` (ör. `O7G`), açıklaması «Son 7 günden önceki 7 günde (8 - 14 gün önce)». Satır alınmazsa bu değişkenler üretilmez. Neden baz tabloda: Model akışı önceki dönemi iki pencerenin farkından çıkarabilir, ama yalnız iki katı uzunlukta pencere varsa (7 ve 14, 30 ve 60). 3, 14, 60, 180 ve 365 günde çıkaramaz.
- **Gün aralığı pencere kodu değişti.** Bir aralık tam olarak önceki dönemse (N + 1 ile 2N gün önce) kodu `G<bas>_<bit>` yerine `O<N>G` olur. Dil modelinin «eş bantlar» önerisiyle kurulmuş eski bir özetleme adımı yeniden çalıştırılırsa bu değişkenlerin adı değişir (ör. `G8_14` yerine `O7G`).
- **Elle kurulan özetleme adımı.** Formda bu kurallar gösterilmez. Adım formdan yeniden kaydedilince korunur (`genel`, `yon_tam`, `yon_capraz`, `aralik`).
- **Örnek tablodaki kategoriler** (kripto, ödeme, bahis). Orada metinden çıkarılmıyor: Ayrı bir firma listesi tablosundaki hesap, müşteri ve vergi numaraları işlemin iki tarafıyla eşleştiriliyor. Platformdaki karşılığı: Firma türü «Başka tablodan kolon» adımıyla karşı tarafın numarasından alınır, kolon kod kolonu olarak adaya girer, «Yöne göre kırılım» ve «Önceki dönem» «<tür> giden» değişkenlerini kendiliğinden üretir. Bu yol uçtan uca denenmedi. Firma listesinde anahtar başına tek satır olmalıdır. Örnek tablodaki gibi üç anahtar türünü iki tarafta birden eşleştiren tek adım yoktur.
- **Model akışıyla uyum** (`fe_agent/geleneksel.py`, `_ADET` ve `_TUTAR`). Baz tabloda oran, pay, fark, değişkenlik katsayısı, günlük ortalama ve bayrak üretilmez. Bunlar model akışındaki kural tabanlı değişken üretiminin kataloğundadır (pencere çiftlerinin oranı, giden / gelen oranı, alt kırılımın toplamdaki payı, büyüme, değişkenlik katsayısı, sıfır bayrağı). Model akışı baz tablonun adlarında adet kodunu (`AD`) ve toplam kodunu (`TOP`) tanımıyordu, bu yüzden «hafta sonu gidenin gidendeki payı» ve «tutar bölü adet» çiftlerini kuramıyordu. İki kod tanıtıldı. Denenen: Baz tablo adlarında pencere ailesi (3G, 7G, 30G, 90G aynı aile), giden / gelen çifti, tutar / adet çifti ve pay çifti kuruluyor. Önceki dönem (`O7G`) ve bütün geçmiş (`TUM`) pencere ailesine girmez, tek başına kolon sayılır. Baz tablodan model akışına uçtan uca çalıştırma yapılmadı.
- **Değişken sayısı arttı.** Benzer tabloda (uydurma, gösterim amaçlıdır) Temel 718'den 2.289'a, Geniş 3.375'ten 6.421'e, Tam 10.941'den 15.532'ye çıktı. Bunun içinde önceki dönem Temel'de 584, Geniş ve Tam'da 1.314 değişkendir. Temel dışındaki kapsamlar 4.000 eşiğini geçtiği için «Çok değişken» çipi çıkar. Sayıyı düşürmek için «Yöne göre kırılım» ya da «Önceki dönem» satırı «Alınmasın» yapılır.
- **Parça sayısı.** Değişken sayısı arttığı için Spark sorgusu daha çok parçaya bölünür: Benzer tabloda Temel 2, Geniş 6, Tam 14 parça.
- **Sınama.** Kaynak tabloya benzer uydurma veride (gösterim amaçlıdır) yerel Spark, 2 GB sürücü belleğiyle: Temel 353, Geniş 397, Tam 397 denetimin hepsi geçti. Her denetimde Spark sonucu bağımsız pandas hesabıyla karşılaştırıldı: Yön dilimlerinde bütün ölçüler, ikili dilimler, önceki dönem (genel, kod değeri, giden, gelen, giden ve gelen ile kod değeri ve metin konusu), ikili dilimlerde bütün geçmiş için standart sapma, en yeni ve en eski işlem, ay sayısı. `sayi()` ile üretilen değişken listesinin uzunluğu üç kapsamda eşit, adlar tekil ve 30 karakteri geçmiyor. Sıkı tür denetimli Spark'ta (ANSI) 142 denetim geçti. Aday ekranı («Önceki dönem» satırı dahil) ve öteki ekran sınamaları geçti. Model akışının aile ve çift bulucusu baz tablonun adlarıyla denendi: Pencere ailesi, giden / gelen çifti, toplam / adet çifti ve pay çiftleri bulunuyor.
- **Canlıda denenmedi.** Bu bölümdeki hiçbir şey Dataiku'da çalıştırılmadı. Çok büyük tabloda süre ölçülmedi, değişken sayısı arttığı için süre de artar. Model akışı baz tablo üzerinde uçtan uca çalıştırılmadı. Firma listesinden kategori yolu uçtan uca denenmedi.
- **Kod.** `fe_agent/degisken_uretim.py`, `fe_agent/ozet_aday.py`, `fe_agent/baz_oneri.py`, `fe_agent/geleneksel.py`, `webapp/app.js`.

## Kaynak Tablolar: açıklama yazıları ipucuna alındı, «Nasıl oluştu» satırı, adım çizgisi

- **Neden.** Sayfada başlıkların yanında çok açıklama cümlesi birikmişti. Üretilen tablonun kartındaki «Sade tablo / Kaynağı / Türetilen» satırı tablonun nasıl kurulduğunu söylemiyordu: Başka tablodan alınan kolonlar da «Türetilen» diye yazılıyordu. «Aşamalar» satırı her aşamanın yanına durumunu yazan bir çip yığınıydı.
- **Açıklama yazıları** (`app.js`). Sayfa başlığının, blok başlıklarının, bölüm başlıklarının, kapalı bloktaki bölüm listesinin ve «Kapsam» satırının yanındaki açıklama cümleleri ekrandan kalktı. Aynı cümle ilgili başlığın ipucundadır (fareyle üstüne gelince görünür). Hesaplanan durum satırları (kaç kolon kullanılıyor, son hesap ne zaman) yerinde durur. Kolon özetinde grup başlığının yanında yalnız kolon sayısı yazar.
- **«Nasıl oluştu» satırı** (`kaynak_sayfa.alan`, `app.js`). Üretilen tablonun kartında sırayla şunlar yazar: Hangi tablodan kuruldu, hangi tablodan hangi kolonlar eklendi (tablo başına ayrı çip), kuralla hangi kolonlar oluşturuldu, filtre varsa filtre, özetlendiyse her satırın ne olduğu. Bilgi «Tablo Akışını Çiz» şemasının kullandığı kayıttan gelir (`tablo_soyu`).
- **Adım çizgisi** (`app.js blokOnayCiz`, `style.css .kts-asama`). «Aşamalar» satırı numaralı yuvarlaklar ve aşama adlarından oluşan tek çizgidir. Renk durumu söyler: Yeşil onaylandı, sarı sizde, gri kapalı. Durumun sözü ipucundadır ve ekran okuyucu için gizli yazıda durur. Aşamaya tıklayınca o bloğa gidilir.
- **Sınama.** Ekran sınamaları yerel sunucuda çalıştırıldı (aday, sade, soy, zincir, sıradaki adım, form, akış, geniş tablo). Sayfada 45 karakterden uzun görünen sabit açıklama sayısı 23'ten 3'e indi, kalan üçü hesaplanan durum satırıdır.
- **Canlıda denenmedi.**
- **Kod.** `webapp/app.js`, `webapp/style.css`, `fe_agent/kaynak_sayfa.py`, `fe_agent/rehber.py` (asistanın sayfa anlatımı).


## Kural: Tablonun bir bölümünden değişken kararı verilmez (kullanıcı seçmediyse)

- **Neden.** Çok büyük tabloda bir sözcük, bir kolon ilişkisi ya da bir kolonun kimlik içinde değişmesi okunan bölümde hiç görünmeyip tablonun geri kalanında çok görünebilir. Değişken üretimini besleyen hiçbir karar artık örneklemden, hızlı taramanın dosyalarından, rastgele seçilen ya da ilk satırlardan verilmez. Kullanıcı açıkça seçerse verilir ve ekranda sarı çiple yazar.
- **Metin konuları tablonun tamamından** (`metin_tema.say_spark`, `kapsam_spark`, `_tam_say`; `ozet_spark._metin_recetesi`, özet tarifinin `"mod": "metin"` işi). Sözcükler, ikili öbekler ve açıklamalar tablonun bütün satırlarında sayılır, konuların kapsamı da öyle ölçülür. Yalnız Spark ifadeleri kullanılır (UDF, `rdd.map`, `toPandas` yok), sonuç `collect()` ile alınır. Ön filtre ve yeni kolonlar uygulanır (kolon özetiyle aynı satırlar). Örneklemden ve ilk 300.000 satırdan sayım (`_oku`, `OKUNAN_SATIR`) silindi, sessiz geri dönüş yok.
- **Satır sayıları her zaman kesindir.** Farklı kimlik sayısı tablo 20 milyon satırdan büyükse (`KESIN_KIMLIK_SATIR`) yaklaşık sayılır (bağıl hata yüzde 2, `YAKLASIK_HATA`; her satır yine sayılır). O durumda gizlilik eşiği iki katına çıkar (en az 10 kimlik, `YAKLASIK_ESIK_KATI`) ve kayıtta `"yaklasik": true` yazar.
- **Büyük tabloya dayanıklı iki aşama** (`_spark_ogeler`). Önce her öğenin satır sayısı sayılır (öğe başına tek sayaç). Farklı kimlik sayısı yalnız adaylarda sayılır: Satır sayısı en yüksek (liste sınırı × 20) öğe. Bir öğenin kimlik sayısı satır sayısını geçemez. Adayların dışında kalan en yüksek satır sayısı listenin son öğesinin kimlik sayısından büyük değilse liste kesindir. Değilse aday sayısı 200 kata çıkar, yine kesinleşmezse kayıtta `"sira_kesin": false` yazar (çipin ipucunda görünür).
- **Eski konu kaydı.** Tablonun bir bölümünden çıkarılmış konular (kayıtta `"kaynak"` «tam» değil) değişken üretmez (`metin_tema.tam_kayitlar`; aday, plan ve dil modeli önerisi yalnız bunu okur). Ekranda sarı «Tablonun bir bölümünden sayılmış» çipiyle durur, düğmesi «Yeniden Çıkar» olur. Elle kurulan özetleme formunda «Konuları Dilimlere Yaz» bu kayıtta kapalıdır.
- **Kimlik içi profil** (`kaynak_sayfa.profil_kaynagi`, `profil_baslat`). «Profili Hesapla» tablonun tamamını okur. Kimlik bazlı örneklem ya da hızlı tarama dosyası varsa ikinci düğme çıkar («Örneklemde Hesapla» / «Hızlı Tarama Satırlarında Hesapla»): Bu kullanıcının açık seçimidir, kayda `"secildi": true` yazılır. Adayda «sabit» yalnız tablonun tamamından hesaplanan profilde kesin sayılır.
- **Özetleme adayının dayanağı** (`ozet_aday.dayanak`, `ozet_bolum`, `_bulgu_ayir`). Aday şu üç durumda kurulmaz, «Özetleme» satırında sarı «Kurulmadı» yazar ve altında her eksik kendi «Önce» satırında düğmesiyle durur:
  - Profil tablonun bir bölümünden hesaplanmış ve kullanıcı bunu seçmemiş (eski kayıt). Düğme: «Profili Tablonun Tamamında Hesapla».
  - Çalışılan kolonlardan bazılarının ölçüleri hızlı taramadan (200 milyon satırdan büyük tabloda varsayılan: Ortalama, sapma, yüzdelik ve farklı değer sayısı). Düğmeler: «Tamamını Tara» ya da kullanıcının açık seçimi «Hızlı Taramayla Kur» (kolon özeti yenilenince seçim düşer, «Vazgeç» ile geri alınır).
  - Adayın kullandığı kolon ilişkileri (iki taraf, tarih sırası, aynı değer, iç içe metin) tablonun tamamında sayılmamış. Düğme: «Tablonun Tamamında Say».
- **Tablonun tamamında tutmayan ilişki düşer.** Sayımdan sonra pay eşiğin altındaysa (tarih sırası ve iki taraf için yüzde 95) o ilişkiden yön, referans tarihi kurulmaz. «Kopya kolon» için tablonun tamamında her satır, «iç içe metin» için yüzde 99 aranır. Payın kendisi artık tablonun tamamındaki sayımdır.
- **Dil modeli önerisi ve plan.** «Özetleme Önerisi Al» aynı dayanak eksikse istenmez ve nedenini yazar. Çok tablolu plan (`baz_plan.kur`) ölçüleri hızlı taramadan gelen kolonu olan tabloyla kurulmaz, tabloyu ve kolon sayısını yazar.
- **Henüz tablonun bir bölümünden bakan yerler (değişken üretimini beslemez ya da ayrıca ele alınacak).** Kişisel veri önerisi tablonun ilk 10.000 satırına bakar (kolonu dışarıda bırakmayı önerir, kullanıcı onaylar). Sunucu (SQL) tablolarında kolon tipi ilk satırlardan okunur. Önizleme, baz tablo denetimi ve dil modelinin yorumuna giden örnek satırlar seçilmiş satırlardır (gösterim ve yorum içindir). 250'den çok farklı değeri olan kolonun değer sayımı hızlı taramada bölümden kalır (yukarıdaki «ölçüleri hızlı taramadan» maddesi bunu yakalar). Model akışındaki analizler (IV, PSI, korelasyon) varsayılan olarak tabakalı örneklemde ölçülür, bu baz tablonun dışındadır.
- **Sınama.** Uydurma veride (gösterim amaçlıdır) yerel Spark ile: Spark sayımı aynı veride bağımsız pandas sayımıyla birebir aynı çıktı (81 denetim: Sözcük, ikili, açıklama listeleri, konu kapsamı, konu dışı sözcükler, boşluk / Türkçe harf / rakam kenar durumları, kimliksiz tablo, yaklaşık kipte satır sayılarının kesinliği, dar aday sınırında «kesin değil» demesi). İş uçtan uca (istek, tarif işlevi, sonuç dosyası, kayıt) 11 denetim. Eski konu kaydı 13, dayanak kuralı 25 denetim. Ekran 15 denetim. Uçtan uca üretim (Temel) 353 denetim, değişken sayısı aynı kaldı (2.289).
- **Canlıda denenmedi.** Metin sayımı işi Dataiku'da çalıştırılmadı, çok büyük tabloda süresi ölçülmedi (tablo en az iki kez baştan sona okunur: Sayım ve kapsam). Kimlik içi profilin tablonun tamamında süresi de ölçülmedi.
- **Kod.** `fe_agent/metin_tema.py`, `fe_agent/ozet_spark.py`, `fe_agent/ozet_aday.py`, `fe_agent/kaynak_sayfa.py`, `fe_agent/baz_plan.py`, `fe_agent/baz_oneri.py`, `fe_agent/rehber.py`, `webapp/app.js`.

## Kaynak Tablolar: tablo kartının başlığı

- **Düzen** (`app.js`, `style.css .kts-tablo-bas`). «TABLO» etiketi kalktı. İlk satırda tablonun adı, boyutu ve durum çipleri yan yana durur, «Tabloyu Çıkar» sağdadır. Altında «Nasıl oluştu» satırı, ince bir çizgi, adım çizgisi ve kendi kutusunda «Sıradaki adım» gelir. Kart başlığındaki çipler kenarlıksız ve yumuşak dolguludur. «Açıklaması olan kolon» çipi «Açıklamalı kolon» oldu.
- **Canlıda denenmedi.**
- **Kod.** `webapp/app.js`, `webapp/style.css`.

## Dil Modelinin Yorumu: tek iş, kendiliğinden başlar

- **Neden.** 3. blokta birden çok düğme vardı: «Dil Modeline Yorumlat», bulgular için «Say», «Eksikleri Say», «Tümünü Say», kırılımlar için «Kırılımları Hesapla» ve 4. blokta ikinci bir «Dil Modeline Yorumlat». Hangisine basılacağı anlaşılmıyordu, sayım ve kırılım ayrı ayrı başlatılıp yorum birkaç kez yenileniyordu.
- **Tek iş** (`tablo_yorum._calistir`, `kaynak_sayfa.yorum_tam_say`). «Dil Modeline Yorumlat» her örnek satır seçiminde aynı sırayla çalışır: Sayılmamış kolonlar arası bulgular ve geçerli kaydı olmayan kırılımlar tablonun tamamında tek taramada sayılır, ardından dil modeli yorumlar. Önceden bu yalnız «Tablonun Tamamı» seçiliyken böyleydi. Sayılmış bulgu yeniden sayılmaz.
- **Kendiliğinden başlar** (`tablo_yorum.ilk_yorum`, `kaynak_sayfa.islem` içinde `blok_onay`). «Genel Bakış» bloğu onaylanınca tablonun yorumu yoksa iş düğmeye basılmadan başlar. Blok onaylıyken kolon özeti sonradan hesaplanırsa özet bitince başlar. Yorumu olan tabloda kendiliğinden yeniden başlamaz.
- **Sayım düşerse yorum düşmez.** Sayımın hatası kayda yazılır (`yorumlar[-1]["sayim_hata"]`), «Kolonlar Arası Bulgular» başlığında sarı «Tablonun tamamında sayılamadı» çipi çıkar, nedeni çipin üstündedir. Dil modeli sayılmamış ilişkiyi «her zaman» diye yazamaz (var olan `kanit_suz` kuralı). İptal yorumu durdurur.
- **Ekrandan kalkanlar** (`app.js`). Bulgular başlığındaki «Eksikleri Say» ve «Tümünü Say», satırlardaki «Say» / «Yeniden Say» ve «Sayım» sütunu, «Kırılımları Hesapla» / «Yeniden Hesapla», 4. bloktaki ikinci «Dil Modeline Yorumlat». «Satır Seçimi» başlığı «Örnek Satırlar» oldu: Seçim yalnız dil modeline örnek değer olarak gösterilecek satırları belirler, sayılar her seçimde tablonun tamamındandır.
- **Hata düzeltmesi: Kısaltılmış liste ayıklaması çalışmıyordu** (`tablo_yorum.py`). Dil modelinin «A, B, ...» diye kısaltarak yazdığı liste kodla ayıklanır (`kisaltma_suz`). Aynı dosyada sonradan aynı adla (`_KISALTMA`) ikinci bir desen tanımlanmıştı, ayıklama o desenle çalıştığı için hiçbir kısaltmayı yakalamıyordu. İkinci desenin adı `_KISALTMA_SONU` oldu, ayıklama yeniden çalışıyor (kırılım sınaması 86 denetim).
- **Değişmeyenler.** Yorum kendiliğinden yenilenirken (tablo açıklaması, kolon özeti ya da ayrı sayım değişti) tablo taranmaz. Sunucu (SQL) tablolarında tablonun tamamında sayım yapılmaz. Düzenleme bloğundaki «Tablonun Tamamında Say» aynı sayımı tek başına çalıştırır.
- **Sınama.** Sunucu mantığı 14 denetim (taklit Spark). Ekran, gerçek kodla ve yerel Spark'la 12 denetim: Onaydan sonra işin düğmesiz başlaması, tek Spark işi, dil modelinin sayımdan önce hiç çağrılmaması, 7 bulgunun 7'sinin tablonun tamamında sayılması, kırılımın aynı düğmeyle hesaplanması, sayım düşünce sarı çip. Eski yorum sınamaları (63 ve 42 denetim) geçti.
- **Canlıda denenmedi.** Çok büyük tabloda her «Dil Modeline Yorumlat» ilk seferde tabloyu baştan sona bir kez okur (sayım ve kırılım), süresi ölçülmedi.
- **Kod.** `fe_agent/tablo_yorum.py`, `fe_agent/kaynak_sayfa.py`, `fe_agent/rehber.py`, `webapp/app.js`, `webapp/style.css`.

## Kaynak Tablolar: «Nasıl oluştu» artık tablo (her kaynak tablo bir satır)

- **Neden.** Üretilen tablonun kartında «Nasıl oluştu» yan yana çiplerdi. Hangi tablodan ne alındığı ve satırların nasıl süzüldüğü okunmuyordu.
- **Yeni hali** (`kaynak_sayfa.nasil_olustu`, `app.js`, `style.css .kts-nasil-tablo`). Dört kolonlu küçük bir tablo: «Kaynak Tablo», «Alınan Kolonlar», «Filtre ve Eşleşme», «Çıkan Satır». Her kaynak tablo bir satırdır.
  - Ana tablo: Boyutu, kolonlarının kaçının alındığı, alınmayanların adları, uygulanan filtreler ve filtrelerle çıkan satır.
  - Kolon alınan öteki tablo: Alınan kolonların adları, hangi kolonlarla eşleştiği, karşılığı olmayan satırların çıkarılıp çıkarılmadığı ve bu yüzden çıkan satır.
  - Altında gerekiyorsa çipler: «Kuralla oluşturulan», «Birebir aynı satırların teki kaldı», «Toplam çıkan».
- **Sayılar.** Hepsi tablonun yazıldığı işin kaydından gelir (adım başına sayım, `adim_sayim.py`). Adım başına sayım yapılamadıysa hücrede gri «Sayılmadı» yazar, toplam çıkan satır ayrı çipte durur. Satır çıkaran tek işlem varsa toplam onundur (akış çizimiyle aynı kural).
- **Eski kayıt.** Adımları kaydedilmemiş eski tabloda satırlar tanımdan kurulur, çıkan satır «Sayılmadı» olur.
- **Sınama.** `nasil_olustu` için 14 denetim, kartın ekran görüntüsü, soy / sıradaki adım / sade tablo / zincir ekran sınamaları (23, 14, 21, 10 denetim).
- **Canlıda denenmedi.**

## Metin konuları: Konuya ait olmayan sözcükler sayımdan çıkarılır (KIRA / KIRALIK)

- **Neden.** Konu sözcüğün başından eşleşir: «KIRA» kökü KIRASI ve KIRADAN sözcüklerini de bulur. Aynı kural KIRALIK araç ya da KIRAZ gibi ilgisiz sözcükleri de kira konusuna sayıyordu. Tablonun tamamı sayıldığı için bu sözcükler artık görülebiliyor, ayıklanması gerekiyordu.
- **Kural** (`degisken_uretim._icerir_kosul`, `haricsiz_seri`). Her konunun bir «hariç» listesi olabilir: Konunun köküyle başlayan ama konuya ait olmayan TAM sözcükler. Bu sözcükler aramadan önce metinden çıkarılır, sonra kök aranır. «Kiralık araç» kira sayılmaz, «kiralık ev kirası» sayılır (KIRASI duruyor). Sorgu yalnız REPLACE ve LIKE kullanır. Kök hariç tutulamaz.
- **Liste nereden gelir.**
  - Hazır sözlük yolunda sık karışan sözcükler baştan listededir (`metin_tema.HAZIR_HARIC`).
  - Dil modeli yolunda kod her konunun köküyle başlayan sözcükleri tablonun tamamındaki sayımdan çıkarır, dil modeline yalnız bu listeyi sorar (`llm.metin_haric_oner`), cevabı denetler (`metin_tema.haric_dogrula`): Listede olmayan sözcük, kökün kendisi ve konuyu boş bırakacak cevap atılır. Bu çağrı düşerse konular yine yazılır, satırda sarı «Dil modeli sözcük ayıramadı» görünür.
  - Kullanıcı her zaman elle değiştirir.
- **Ekran** (`app.js`, `style.css .kts-konu-tablo`). 5.2'de metin kolonunun satırına «Sözcükleri Göster» düğmesi geldi. Altında tam genişlikte bir tablo açılır: «Konu», «Sayılan Sözcükler», «Satır», «Kimlik». Her sözcük bir çiptir, üstüne gelince kaç satırda ve kaç kimlikte geçtiği yazar. Yeşil çip sayılır. Tıklanınca çizili olur ve o konuda sayılmaz, yeniden tıklanınca geri gelir.
- **Seçim hemen yürürlüğe girer** (`metin_tema.haric_degistir`, `yeniden_say_baslat`). Seçim o anda kaydedilir ve özetleme adayı yeniden kurulur. Konuların satır ve kimlik sayıları tablonun tamamında kendiliğinden yeniden ölçülür (tek Spark işi, dil modeli yok). Ölçüm sürerken yapılan yeni seçimler aynı işin sonunda bir kez daha ölçülür, her tıklamaya ayrı iş açılmaz. Ölçüm yarım kalırsa sarı «Sayılar eski» ve «Yeniden Say» görünür. Seçim yine de geçerlidir.
- **Eski kayıt.** Bu güncellemeden önce çıkarılmış konularda sözcük listesi yoktur: «Sayılar eski» görünür, «Yeniden Say» listeyi doldurur. Konuları yeniden çıkarmak gerekmez.
- **Düzeltilen tutarsızlık** (`degisken_uretim._metin_sql`). Ekrandaki sayım sekmeyi, satır sonunu ve art arda boşlukları sözcük ayırıcı sayıyordu, değişkeni üreten sorgu saymıyordu. «ev<satır sonu>kirası» yazan satır ekranda kira sayılıyor, değişkende sayılmıyordu. Çok sözcüklü kök (ör. MAL BEDELI) arada iki boşluk olunca bulunmuyordu. Artık ikisi aynı kuralı kullanır. Bu yüzden konu değişkenlerinin değeri, metninde sekme ya da satır sonu olan satırlar kadar değişebilir.
- **Özetleme adayının imzası** konuların sözcüklerini ve hariç listesini de içerir (önceden yalnız konu adları vardı): Konusu olan tabloda aday bir kez yeniden kurulur.
- **Sınama.** Sayım: pandas = Spark = elle sayım. Motor: Spark SQL = pandas = elle sayım, konu süzgeçli 1.139 değişkenin hepsi (48 denetim). Ekran: 17 denetim ve ekran görüntüsü.
- **Canlıda denenmedi.** Büyük tabloda yeniden sayımın süresi ölçülmedi: Konuları çıkaran işin kapsam aşamasıyla aynı taramadır.

## Firma listesiyle işaretleme: Karşı tarafın türü (ödeme, kripto, şans oyunu)

- **Neden.** Karşı tarafın ödeme / kripto / şans oyunu firması olup olmadığı metinden değil, ayrı bir firma listesinden anlaşılır. Liste işlem tablosuna «Başka tablodan kolon» adımıyla bağlanabiliyordu ama üç eksik vardı: Aynı firma listede birkaç satırdaysa iş duruyordu, tek bir numarayla eşleşilebiliyordu, ve özetleme adayı gelen iki kolonu «iki tarafın aynı özelliği» sayıp yalnız farklı değer sayısı üretiyordu.
- **Kullanım.** Liste tablosu sayfaya eklenir. İşlem tablosunda «Başka Tablodan Kolon Adımı Ekle»: Eşleşme kolonu alıcının numarası, alınacak kolon listedeki tür kolonu. Gönderen tarafı için ikinci adım. Sonra kolon özeti ve kimlik içi profil yeniden hesaplanır, 5.2'deki aday iki kolonu «Değer başına ayrı değişkenler» diye alır.
- **Aynı numara birkaç satırda** (`duzenleme._spark_sag`, `_pandas_esle`). Alınan kolonların değeri o satırlarda aynıysa tek satır sayılır (yalnız yinelenen numara varken DISTINCT). Değerler farklıysa iş nedenini yazıp durur. Eşleşme kolonunda sayı olmayan değer (NaN) boş sayılır. Ölçüm tablosundaki «anahtar yineleniyor» çipi artık sarıdır.
- **Yedek eşleşme** (`"yedek": [[bu tablonun kolonu, listenin kolonu], ...]`, en çok 4). Asıl eşleşmeyle boş kalan değer sırayla yedek kolonlarla aranır, ilk bulunan yazılır (left join + COALESCE; satır sayısı değişmez). Ekranda «Eşleşmeyen satır»ın altında «Yedek eşleşme» satırı: Boşken tek düğme, eklenenler sıra numaralı çip, tıklayınca çıkar. «Tablodan Çıkarılsın» seçiliyken kullanılmaz.
- **Taraflı kolon** (`ozet_aday.kur`, `degisken_uretim._birlesimler`, boyutta `"taraf": "alici" | "gonderen"`). Eşleşme kolonlarının hepsi işlemin aynı tarafına aitse (alıcının hesap, kimlik, müşteri numarası; bu kolonlardan türetilenler de) kolon o tarafın özelliğidir. Yön çaprazı alınmışsa bu kolon tek başına dilim açmaz, yalnız karşı taraf o iken yönle birleşir: Alıcının değeri giden işlemde, gönderenin değeri gelen işlemde. Ters birleşim kimliğin kendi tarafını anlatırdı, tek başına dilim de aynı sayıyı ikinci kez üretirdi.
- **Çıkan değişkenler.** Tür başına giden / gelen adet ve toplam, her pencere ve önceki dönem için. Bütün geçmişte ayrıca standart sapma, ilk ve son işlemin kaç gün önce olduğu, işlem yapılan ay sayısı. Sınama verisinde 3 tür için 132 değişken.
- **Sınama** (uydurma veri, yerel Spark). İş ham tablo + firma listesiyle hatasız bitti. Sekiz değişken bağımsız pandas hesabıyla aynı. Adımın yazdığı kolon Spark, pandas ve bağımsız hesapta aynı. Yalnız yedek numarayla bulunan satırlar doldu. Çelişen listede Spark ve pandas nedeniyle durdu. 21 denetim. Ekran: 13 denetim ve ekran görüntüsü.
- **Bilinen sınırlar.** «Nasıl oluştu» tablosu ve akış çizimi yedek eşleşmeyi göstermez (adımın metninde yazar). «Eşleşmeyi Denetle» yalnız asıl eşleşmeyi ölçer. Yer tutucu değer (ör. müşteri olmayan taraf için 0) iki tabloda da varsa yanlış eşleşir: Ölçüme bakılmalı, gerekirse «Özel değeri boş say» adımı kullanılmalı. Gönderen tarafının dilim kodu sonuna 2 alır (ör. ODEME2): Kodlar tarif içinde tekil olmak zorunda.
- **Canlıda denenmedi.** Gerçek firma listesinin kolon yapısı ve tür değerlerinin anlamı bilinmiyor; değerler olduğu gibi kullanılır.


## Tutar düzeltme adımı: Tutarı katsayı tablosuyla çarpmak ya da bölmek (ör. enflasyon)

- **Neden.** Tutarlar yıllara yayıldığında eski ve yeni işlem aynı ölçekte değildir; toplam, ortalama ve en büyük gibi değişkenler bundan bozulur. Düzeltme katsayısı ayrı bir tabloda durur (tarih + katsayı). İki kolon arasında aritmetik yapan adım yoktu.
- **Kullanım.** Katsayı tablosu sayfaya eklenir. İşlem tablosunda «Tutar Düzeltme Adımı Ekle»: Katsayı tablosu → düzeltilecek tutar (çip, birden çok olabilir) → iki tablonun tarih kolonu → tarih düzeyi («Aynı Gün» / «Aynı Ay») → katsayı kolonu → işlem («Katsayıyla Çarp» / «Katsayıya Böl») → katsayı yoksa («Boş Kalsın» / «Önceki Tarihin Katsayısı» / «Tutar Olduğu Gibi Kalsın») → yeni kolon adı (hazır gelir: `<KOLON>_DZ`). İşlem ve tarih düzeyi kendiliğinden seçilmez. Adım tamamlanınca kendiliğinden kaydedilir. Sonra kolon özeti yeniden hesaplanır, 5.2'deki aday düzeltilmiş tutarı alır.
- **Kayıt.** Ayrı bir adım türü değildir, «Başka tablodan kolon» adımının düzelten halidir: `{"tur": "ekle", "tablo": katsayı tablosu, "anahtar": [[bu tablonun tarihi, katsayı tablosunun tarihi]], "kolonlar": [{"kolon": katsayı kolonu, "ad": yeni ad, "tutar": tutar kolonu}], "duzelt": {"islem": "carp" | "bol", "duzey": "gun" | "ay", "yoksa": "bos" | "onceki" | "ayni"}}`. Böylece işin girdileri, kolon budama, akış çizimi ve «Nasıl oluştu» tablosu aynı yoldan çalışır. Bir adımdaki bütün tutarlar tek birleştirmeyle düzeltilir.
- **Motor** (`duzenleme._spark_tarih_anahtari`, `_pandas_tarih_anahtari`, `spark_ekle`, `pandas_ekle`). İki tarih kolonu da tam sayı anahtara çevrilir (gün: YYYYAAGG, ay: YYYYAA), eşleşme bu anahtarla yapılır. Tarih, zaman damgası, tarih yazan metin ve YYYYAAGG / YYYYAA biçimli tam sayı aynı anahtarı verir; okunamayan değer boş sayılır. Yeni değer tutar × katsayı ya da tutar ÷ katsayıdır (katsayı 0 ise boş; katı kipte de hata vermez). Katsayı tablosu küçük olduğu için yayınlamalı birleştirme kuralı aynen geçerlidir. UDF yok, yalnız Spark ifadeleri.
- **Durduğu yer.** Katsayı tablosunda aynı gün (ya da ay) için birden çok FARKLI katsayı varsa iş nedenini yazıp durur (günlük tabloda «Aynı Ay» seçilince böyle olur). Tutar düzeltmede «Tablodan Çıkarılsın» ve yedek eşleşme yoktur, tek tarih çifti eşleşir.
- **Aday** (`ozet_aday.kur`). Düzeltilmiş hali olan tutar kolonu kendiliğinden alınmaz, nedeni satırında yazar; değişkenler düzeltilmiş tutardan üretilir. İstenirse tıklanıp alınır.
- **Sınama** (uydurma veri, yerel Spark). Gün / ay düzeyi, çarp / böl, katsayısı olmayan satır, 0 katsayı, bozuk değerli metin tarih ile YYYYAAGG tam sayısı (katı kip açık ve kapalı), iki tutar tek birleştirme: Spark = pandas = bağımsız hesap. İş ham tablo + katsayı tablosuyla hatasız bitti; düzeltilmiş tutarın toplamı ve en büyüğü üç pencerede bağımsız pandas hesabıyla aynı. 29 denetim. Ekran: 21 denetim ve ekran görüntüsü.
- **Bilinen sınırlar.** «Eşleşmeyi Denetle» bu adımda yok: Kaç satırın katsayısız kaldığı kolon özetinde yeni kolonun boş oranından görülür. Görünen SQL metni tarih kolonlarını DATE varsayar (iş Spark ifadeleriyle çalışır, SQL metni yalnız bilgi içindir).
- **Önceki koddaki kullanım.** Elle yazılmış önceki kodda düzeltme şöyledir: İşlem zamanının günü katsayı tablosunun tarihiyle aynı gün eşleşir, karşılığı olmayan satır kalır, tutar katsayıyla çarpılır. Adımdaki karşılığı: «Aynı Gün» + «Katsayıyla Çarp» + «Boş Kalsın». Seçimler yine kullanıcıdadır.
- **Canlıda denenmedi.**

## Kaynak Tablolar: yorum sürerken satır seçimi, isteğe bağlı bloklar, önceki tarihin katsayısı, «Nasıl oluştu»da çıkan satır

- **Yorum sürerken satır seçimi** (`tablo_yorum._calistir`, `_calistir_tek`, `kaynak_sayfa.islem` `yorum_satir_sec`, `app.js`). Yorum kendiliğinden başladığı için «Örnek Satırlar» ve «Satır Sayısı» çipleri iş bitene kadar kapalı kalıyordu, seçim yapılamıyordu. Çipler artık iş sürerken de açıktır. Seçim kaydedilir; süren iş iki noktada (tablonun sayımından sonra, dil modelinin cevabından sonra) kayıtlı seçime bakar, değiştiyse yeni seçimle baştan yürür. Sayım yeniden yapılmaz, geçen süre sıfırlanmaz, eski seçimin cevabı kaydedilmez. En çok `SECIM_TUR_EN_COK` (6) tur; son turda seçim değişse de iş biter. İş sürmüyorsa çipe basmak yorumu yeni seçimle başlatır.
- **İsteğe bağlı bloklar** (`app.js` `BLOK_ISTEGE`, `style.css .kts-blok-durum-istege`). «Düzenleme» ve «Örneklem» zorunlu değildir: Başlıklarında ve adım çizgisinde mavi «İsteğe Bağlı» yazar, «Tanımlar» onaylanınca ikisi de açılır, «Düzenleme» onaylanmadan «Örneklem» kullanılır. Blok onayları yalnız ekranın sırasını tutar; sonraki adımlar bu iki bloğun onayını aramaz. İşlem düzeyindeki tablo yine kimlik başına özetlenmeden baz tablo olmaz (özetleme burada ya da baz tablo adımında yapılır).
- **Önceki tarihin katsayısı** (`duzenleme._spark_onceki_doldur`, `_spark_kosul`, `spark_ekle`, `pandas_ekle`). Tutar düzeltmede «Katsayı yoksa» satırına üçüncü seçenek. Tarihin katsayısı yoksa (ya da katsayısı boşsa) en yakın önceki tarihin dolu katsayısı kullanılır. Katsayı tablosunun son tarihinden sonraki satır son katsayıyı alır. İlk dolu katsayıdan önceki satır ve tarihi okunamayan satır boş kalır. Spark yolu: Katsayı tablosunun ilk ve son anahtarı arasındaki her gün (ya da ay) için bir satır kurulur (`spark.range` + `sequence`), katsayı `last(..., ignorenulls)` ile ileri doldurulur, büyük tablo yine eşitlikle ve yayınlamalı birleşir (eşitsizlikli birleştirme yok, UDF yok). Katsayı ve tutarda NaN boş sayılır (Spark = pandas). Sınama: 23 denetim, Spark = pandas = bağımsız `merge_asof`.
- **«Nasıl oluştu»da çıkan satır** (`kaynak_sayfa.nasil_olustu`, `app.js`). «Karşılığı olmayan satırlar çıkarılsın» eşleşmesinde çıkan satır sayısı öteki tablonun satırında, ana tablonun satırında ise «Yok» yazıyordu; ana tablodan hiç satır çıkmamış gibi okunuyordu. Satır yalnız ana tablodan çıkar: Sayı artık ana tablonun satırında yazar (filtreler + eşleşmeler, altında oranı), «Filtre ve Eşleşme» hücresinde «<tablo> tablosunda karşılığı olmayan satırlar çıkarıldı» satırı durur (birden çok neden varsa her birinin sayısı ayrıca). Yeni «Kalan Satır» kolonu ana tablonun satırı − çıkan satırı ve oranını yazar. Öteki tablonun satırında iki kolonda da gri «Uygulanmaz» durur. Alanlar: ana satırda `filtre_cikan`, `eslesme_cikan: [{"tablo", "cikan"}]`, `cikan`; ek satırda `cikan` yok.
- **Canlıda denenmedi.** Dördü de uydurma veriyle ve yerel Spark'la sınandı.

## Baz tablo: yeni takvim dilimleri, 30 günlük seri, önceki dönem ölçüleri, mesai saati, en uzun boşluk, hafta sayısı

- **Takvim dilimleri** (`takvim_tr.py`, `degisken_uretim.TAKVIM_DILIMLERI`, `_takvim_kosulu`, `ozet_aday.TAKVIM_EKLERI`). Var olan resmî tatil, dinî bayram, bayram öncesi, ayın günü ve haftanın günü dilimlerine şunlar eklendi. «Bayram çevresi ve iş günü»: Arife, bayramdan sonraki 7 gün, Ramazan ayı (bayramdan önceki 29 gün), köprü günü (salıya gelen tatilin pazartesisi, perşembeye gelen tatilin cuması), iş günü olmayan gün (hafta sonu ya da tatil). «Ayın günü» ekine ayın son 3 günü. «Okul tatili»: Yaz tatili ve yarıyıl. «İndirim ve alışveriş dönemi»: Kasım, Kasım sonundaki büyük indirim haftası, yıl sonu, okula dönüş, Sevgililer Günü / Anneler Günü / Babalar Günü ve önceki 6 gün. «Yurt dışı tatilleri»: Noel ve yılbaşı haftası, Paskalya (cuma - pazartesi). «Mevsim»: Dört mevsim. Her dilim, işlemin o günlerde yapılıp yapılmadığına bakar ve 30 gün ve üstü pencerelerde üretilir. Yeni dönemlerde («Bayram çevresi ve iş günü», «Okul tatili», «İndirim ve alışveriş dönemi», «Yurt dışı tatilleri», «Mevsim») her kapsamda yalnız adet, toplam ve farklı karşı taraf sayısı hesaplanır (`ozet_aday.TAKVIM_SAYILI_ISLEVLER`; süzgeç boyutunun `islevler` alanı, `degisken_uretim._olcu_uygun`).
- **Nasıl hesaplanır.** Üç tür koşul vardır. Ayın günü aralığı. Ay-gün aralığı (`AY_GUN_ARALIKLARI`; ay × 100 + gün, her yıl geçerli, liste gerekmez). Gün numarası listesi (`takvim_tr.LISTELER`; sorguya en çok 900'lük parçalar hâlinde yazılır). Listeler 2008 - 2032 yıllarını kapsar ve kodun içindedir, internete çıkılmaz. Bu aralığın dışındaki tarihte listeli dilimler 0 kalır.
- **Yaklaşık olanlar.** Okul tatili dönemleri her yıl birkaç gün oynar: Sabit ay-gün aralığı kullanılır ve açıklamasında «yaklaşık» yazar. Ramazan ayının ilk günü bir gün kayabilir. Ara tatiller (Kasım ve Nisan) eklenmedi: Tarihleri için güvenilir bir kural yok.
- **Kapsam.** Yeni takvim ekleri ve haftanın günü Temel kapsamda kendiliğinden alınmaz (`TAKVIM_TEMELDE_YOK`), satırına tıklanınca alınır. Geniş ve Tam kapsamda alınır.
- **30 günlük seri** (`ozet_aday.SERI_GUN`, `SERI_ADET`, `baz_oneri.seri_araliklari`, `degisken_uretim.dogrula` `tarif["seri"]`, `_pencereler`, `_pencere_uygun`). Son 360 gün 30 günlük 12 dilime bölünür (1 - 30, 31 - 60, … 331 - 360 gün önce). Her dilimde adet ve toplam yazılır: Genel ve yöne göre. Gün penceresiyle ya da önceki dönemle aynı olan dilim ikinci kez yazılmaz. Kolon adı `G<başlangıç>_<bitiş>` biçimindedir. Eğilim ve oynaklık model akışında bu seriden türetilir. Temel kapsamda kendiliğinden alınmaz.
- **Önceki dönem ölçüleri** (`ozet_aday.ONCEKI_ISLEVLER_KAPSAM`). Temel: Adet ve toplam. Geniş ve Tam: En büyük, farklı karşı taraf ve işlem yapılan gün de. Bu üçü iki pencerenin farkından bulunamadığı için ayrı üretilir. Ortalama yazılmaz: Toplam / adet oranıdır, oranlar model akışında üretilir.
- **Mesai saati** (`baz_oneri.SAAT_DILIMLERI`). «Günün saati» ekine 09:00 - 17:59 dilimi eklendi.
- **En uzun boşluk** (`gn_bos`, kod `GNBS`). İşlem yapılan iki gün arasındaki en uzun süre (gün). Penceredeki her işlem günü için bir önceki işlem gününe uzaklık alınır, en büyüğü yazılır. Önceki gün pencerenin dışında olabilir. Tek işlem günü olan kimlikte boş kalır. «Günlük yoğunluk» ekiyle gelir. Genelde ve yön dilimlerinde hesaplanır, öteki dilimlerle çarpılmaz (`ozet_aday.YALNIZ_GENEL`).
- **İşlem yapılan hafta sayısı** (`hafta`, kod `HFT`). Pazartesi - Pazar haftaları sayılır, 14 gün ve üstü pencerelerde üretilir. Geniş ve Tam kapsamda gelir. Genelde ve yön dilimlerinde hesaplanır.
- **Sınama** (uydurma veri, yerel Spark, katı kip açık). Takvim listeleri bilinen tarihlerle karşılaştırıldı. 25 takvim diliminin adedi ve tutar toplamı üç pencerede Spark SQL = bağımsız hesap = pandas yolu. Yeni ölçülerde (önceki dönem, seri, mesai, en uzun boşluk, hafta) aynı üçlü karşılaştırma yapıldı. 44 + 67 denetim. Var olan sınamaların tamamı yeniden çalıştırıldı.
- **Değişken sayısı** (uydurma tabloda; gerçek tabloda kolon sayısına göre değişir). Temel 2.289 → 2.333, Geniş 6.421 → 7.558, Tam 15.532 → 17.636. Tek adımda üretim sınırı 20.000'dir (`adim_donusum.OZELLIK_EN_COK`). Sınır aşılırsa aday «alınamıyor» der: Bir ek kapatılır ya da kapsam küçültülür.
- **Yapılmayanlar.** Bu bölümde yapılmayan olarak yazılan beş ölçü sonraki bölümde eklendi («Baz tablo: son N işlem, ortanca ve yüzdelik, en çok tekrar eden tutar, yeni karşı taraflarla toplam, aynı gün iki yön, en kısa boşluk»).
- **Canlıda denenmedi.**

## Baz tablo: son N işlem, ortanca ve yüzdelik, en çok tekrar eden tutar, yeni karşı taraflarla toplam, aynı gün iki yön, en kısa boşluk

- **Son N işlem penceresi** (`degisken_uretim` `tarif["son_islem"]`, `SON_ISLEM_ISLEVLER`, `_sira_sql`, `_sira_anahtari_sql`, `_Hazirlik.sira`; `ozet_aday` `@sonislem`, `SON_ISLEM_ADETLERI`). Gün sayısıyla değil işlem sayısıyla pencere: Kimliğin referanstan önceki son 5, 10 ve 20 işlemi. Pencere kodu `SON5`, `SON10`, `SON20`. Toplam, en büyük, en eski işlemin kaç gün önce olduğu ve farklı karşı taraf sayısı hesaplanır. Genelde ve yön dilimlerinde üretilir (son 5 giden işlem, son 5 işlemin içinden seçilmez, giden işlemlerin son 5'idir). Öteki dilimlerle üretilmez.
- **Sıralama.** İç sorguda bir sıra kolonu (`AMP_SR`, yön dilimi için `AMP_SR_<kod>`) hesaplanır: `RANK()`, kimlik içinde, önce gün farkı, gün içinde saat. Saat, olay tarihi saat taşıyorsa ondan, taşımıyorsa aynı günleri kapsayan saat taşıyan tarih kolonundan okunur (`saat_kolon`). Aynı anda yapılmış işlemler aynı sırayı alır: N. işlemle aynı andaki işlemler de pencereye girer, yani pencere N'den çok satır alabilir. Saat taşıyan tarih kolonu yoksa ek «Uygulanmaz» görünür: Aynı günün işlemleri sıralanamaz.
- **Ortanca ve yüzdelik** (`medyan`, `y25`, `y75`, `y90`; kodlar `MDN`, `Y25`, `Y75`, `Y90`; `_yuzdelik_sql`). Ara değer doğrusal bulunur. Spark'ta `PERCENTILE` (kesin hesap), Oracle ve PostgreSQL'de `PERCENTILE_CONT ... WITHIN GROUP`. SQL Server'da toplama işlevi olarak yoktur: Sorgu kurulurken anlaşılır hata verir. Geniş kapsamda ortanca ve %90, Tam kapsamda alt ve üst çeyrek de. `@dagilim` ekiyle gelir.
- **En çok tekrar eden tutar ve tekrar sayısı** (`tk_enb` kod `TKRS`, `tk_deger` kod `TKDG`). İki aşama: Önce kimlik ve tutar değeri başına işlem sayısı (`AMP_TA_n`), sonra kimlik başına en büyüğü. Değerin kendisi için bir ara katman daha vardır (`AMP_TB_n`: Kimliğin en büyük tekrar sayısı). Aynı sayıda tekrar eden birden çok tutar varsa en büyüğü yazılır. Her tutar bir kez geçtiyse tekrar sayısı 1'dir. Tutar katsayıyla düzeltildiyse tekrar ham tutardan hesaplanır: Düzeltilmiş tutarda aynı tutar ay ay farklı değere döner. `@dagilim` ekiyle gelir.
- **Yeni karşı taraflarla toplam** (`kt_yeni_top`, kod `KTYT`). Karşı tarafla ilk işlemi pencerenin içinde olan (yeni) karşı taraflarla yapılan işlemlerin toplamı. Giden diliminde yeni kişilere gönderilen tutardır. `kt_yeni` ile aynı ara kolonu kullanır, yalnız «son N gün» pencerelerinde üretilir. `@karsi` ekiyle gelir.
- **Aynı gün hem giden hem gelen gün sayısı** (`gn_cift`, kod `GNCF`). Kimlik ve gün başına yön sayısı ara kolonda tutulur (`AMP_GC_n`), ikisi de olan günler sayılır. Kendi hesapları arası işlem sayılmaz. Yön dilimiyle üretilmez. Gönderen ve alıcı kolonu yoksa eklenmez. `@gunluk` ekiyle gelir.
- **En kısa boşluk** (`gn_kis`, kod `GNKS`). En uzun boşlukla aynı ara kolondan (`AMP_GB_n`), en küçüğü. Art arda günlerde 1'dir. `@gunluk` ekiyle gelir.
- **Ortalama boşluk üretilmedi.** En eski işlem, en yeni işlem ve işlem yapılan gün sayısından bölmeyle bulunur. Oranlar model akışında üretilir.
- **Sorgunun iç katmanları** (`degisken_uretim.sql`). Sıra kolonları en altta, ara değerler onun üstünde, ikinci ara değerler en üstte. Ara değerlerin koşulu sıra kolonunu kullanabildiği için sıra altta durur. Spark'ta satırlar yine bir kez, anahtara göre dağıtılır.
- **Değişken sayısını tutmak için** yeni ölçülerin hepsi `ozet_aday.YALNIZ_GENEL` içindedir: Genelde ve yön dilimlerinde hesaplanır, öteki dilimlerle çarpılmaz. Temel kapsamda `@dagilim` ve `@sonislem` kendiliğinden alınmaz.
- **Baz denetim** (`baz_denetim.kurallar`). Son N işlem değişkenlerinde «süzgeç kaldırınca küme büyür» kuralı kurulmaz: Son 5 giden işlem son 5 işlemin alt kümesi değildir. «5 işlem 10 işlemin içindedir» kuralı kurulur.
- **Adım formu** (`webapp/app.js` `adimFormdan`, `adimGovde`). Baz tablo sayfasındaki özetleme formu seri dilimlerini, son N işlem tanımını ve bir boyutun ölçü listesini göstermez ama kaydederken korur. Önceden form kaydedilince seri dilimleri önceki dönem dilimi gibi yazılıyordu.
- **Sınama** (uydurma veri, yerel Spark, katı kip açık). Her yeni ölçü üç yolla karşılaştırıldı: Spark SQL = bağımsız hesap = motorun pandas yolu. Aynı anda yapılmış işlemler sınama verisine bilerek eklendi. 105 denetim (`ek_olcu_test.py`, depoda değil).
- **Değişken sayısı** (uydurma tabloda). Temel 2.333 → 2.345, Geniş 7.558 → 7.840, Tam 17.636 → 17.998. Sınır 20.000.
- **Büyük tabloda maliyet.** Ortanca ve yüzdelik kesin hesaptır: Spark her kimlik için değerleri bellekte tutar. Toplam ve adetten ağırdır. Son N işlem ve tekrar ölçüleri iç sorguya birer sıralama daha ekler. İş ağırlaşırsa önce `@dagilim`, sonra `@sonislem` kapatılır.
- **Canlıda denenmedi.**

## Baz tablo: açıklama metni ölçüleri (yazılmış, farklı, en çok tekrar eden, rakam içeren)

- **Ne eklendi** (`degisken_uretim.MT_ISLEVLER`, `ozet_aday` `@metin`, `METIN_ISLEVLERI`). Serbest metin (açıklama) kolonu için dört sayı. Yazılmış açıklama sayısı (`mt_dolu`, kod `MTDL`). Farklı açıklama sayısı (`mt_tekil`, `MTFS`). En çok tekrar eden açıklamanın tekrar sayısı (`mt_tekrar`, `MTTK`). İçinde rakam geçen açıklama sayısı (`mt_rakam`, `MTRK`). Adayda «Açıklama metni» satırıyla gelir.
- **Açıklamanın kendisi yazılmaz.** Baz tabloya yalnız sayılar girer. «En çok tekrar eden açıklamanın metni» bilerek üretilmedi: Açıklama kişisel veri taşıyabilir.
- **Sade hal.** Açıklamalar karşılaştırılmadan önce sadeleştirilir: Büyük harf, Türkçe harfler sade, noktalama boşluk, sözcük arası tek boşluk, baştaki ve sondaki boşluk atılır. «Kira ödemesi», «KİRA ÖDEMESİ.» ve « kira  odemesi » aynı açıklamadır. Konu çıkarımındaki kuralın aynısıdır (`_metin_sql`, `_Hazirlik.mt`).
- **Boş açıklama.** Boş değer, boş metin, yalnız boşluk ve yalnız noktalama olan açıklama sayılmaz. `dolu` ölçüsünden farkı budur: `dolu` yalnız boş değere bakar, boş metni dolu sayar. Boş açıklamalı işlem sayısı ayrıca yazılmaz: İşlem sayısı eksi yazılmış açıklama sayısıdır, farklar model akışında üretilir.
- **Nasıl hesaplanır.** En alttaki iç sorguda kolon başına iki yardımcı kolon: `AMP_MT_n` (sade hal, boşsa boş) ve `AMP_MR_n` (rakam varsa 1). Spark'ta `AMP_MT_n` metnin kendisi değil 64 bitlik özetidir (`XXHASH64`): Pencere işlevi metne göre değil sayıya göre sıralar. Ara katmanda kimlik ve açıklama başına işlem sayısı (`AMP_TM_n`). Farklı açıklama sayısı Spark'ta farklı sayımı olmadan bulunur: Her satır, açıklamasının tekrar sayısının tersi kadar sayılır (karşı taraf sayısındaki yöntem). Öteki veri tabanlarında `COUNT(DISTINCT ...)`.
- **Konu çıkarımından bağımsız.** Kolonun konuları çıkarılmamış olsa da satır gelir. Başka bir kolonun metnini içinde taşıyan kolon (kopya) alınmaz. En çok 3 metin kolonu (`METIN_KOLON_EN_COK`).
- **Kapsam.** Genelde ve yön dilimlerinde hesaplanır, öteki dilimlerle çarpılmaz (`YALNIZ_GENEL`). Son N işlem, önceki dönem ve seri pencerelerinde üretilmez. Temel kapsamda kendiliğinden alınmaz.
- **Baz denetim.** Dört ölçü de sayaçtır: Pencere büyüdükçe ve süzgeç kalkınca azalmaz (`baz_denetim.SAYAC`).
- **Sınama** (uydurma veri, yerel Spark, katı kip açık). Açıklamaların yazımı bilerek çeşitlendirildi: Büyük harf ve nokta, Türkçe harf, çift boşluk, sekme, yalnız boşluk, yalnız noktalama, boş değer. 160 değişkenin hepsinde Spark SQL = bağımsız hesap = pandas yolu. 24 denetim (`metin_olcu_test.py`, depoda değil).
- **Değişken sayısı** (uydurma tabloda, tek metin kolonu). Temel 2.345 (değişmedi), Geniş 7.840 → 8.000, Tam 17.998 → 18.158. Sınır 20.000.
- **Yapılmayanlar.** Açıklama uzunluğu ve sözcük sayısı (istenmedi). Rakamın ne olduğu ayrılmaz: Tutar, tarih, fatura numarası aynı sayılır.
- **Canlıda denenmedi.**

## Baz tablo: «Referans günü dahil» seçeneği

- **Ne yapar** (`adim_donusum` `zaman["gun_dahil"]`, `degisken_uretim._gun_bas`). Gün pencereleri, bütün geçmiş ve son N işlem referans gününün işlemlerini de sayar. «Son 3 gün» referans günü ve önceki 3 gündür (gün farkı 0 - 3). Seçilmezse eskisi gibi gün farkı 1 - 3.
- **Önceki dönem değişmez.** Son 3 günden önceki 3 gün yine 4 - 6 gün öncesidir. Seri dilimlerinin ilki referans gününü kapsar (0 - 30), ötekiler aynı kalır.
- **Değişken eklemez.** Değişken sayısı ve adları aynıdır. Açıklamalar değişir: «Referans gününde ve önceki 7 günde», «Referans günü dahil bütün geçmişte», «Referans günü dahil son 5 işlemde».
- **Nereden açılır.** Kodun adayında «Referans günü» satırı (`ozet_aday` `@refgunu`). Hiçbir kapsamda kendiliğinden alınmaz. Adım formunda «Pencereler (gün)» satırındaki «Referans günü dahil» kutusu (geniş tarif açıkken).
- **Sızıntı.** Referans günündeki işlem hedef olaydan sonra yapılmış olabilir. Sayfada hedef kolonu tanımlıyken seçilirse adımda uyarı yazar (`baz_oneri.REF_GUNU_UYARISI`).
- **Dil modeli açamaz.** Dil modelinin yazdığı adımda bu alan okunmaz. Yalnız kullanıcının adaydaki ya da formdaki seçimiyle açılır (`baz_oneri.isle(..., gun_dahil=)`).
- **«Dönemin bitimi» ile birlikte kullanılmaz.** O seçenek dönemin son gününü zaten kapsar.
- **Ay ve saat pencereleri değişmez.**
- **Sınama** (uydurma veri, yerel Spark, katı kip açık). Aynı veride iki üretim: Seçenek kapalı ve açık. Aradaki fark her kimlikte tam olarak referans günündeki işlemlerdir. Önceki dönem iki üretimde aynı. 1.956 değişkenin hepsinde Spark SQL = pandas yolu (52 denetim). İkinci turda günlük yoğunluk, tutar dağılımı, açıklama metni ve saat dilimleri açıkken 2.212 değişkenin hepsinde aynı (53 denetim). Ekranda aday satırı ve form kutusu 13 denetim (`refgunu_test.py`, `refgunu_ui.js`, depoda değil).
- **Canlıda denenmedi.**


## Baz tablo: ana kırılım, değer dağılımı, iki değerde de görülen, sayı olarak

Amaç: Aday yalnız havale / EFT benzeri (yönü ve karşı tarafı olan) veriye göre zengin olmasın. Yönü olmayan veride de (alışveriş olayları, kart işlemleri, çağrı kayıtları) aynı zenginlik çıksın. Dört parça eklendi, hiçbiri veride karşılığı yoksa üretilmez.

- **Ana kırılım** (`degisken_uretim` boyut `"ana": true`, `tarif["ana_capraz"]`, `_ana_boyutu`, `_ana_ikili`; `ozet_aday` `@ana`, `ANA_OLAY`, `ANA_TUR`, `ANA_YONLU`, `ANA_CAPRAZ_TURLERI`, `ANA_CAPRAZ_KOLON`). Satırın ne olduğunu söyleyen kolon (olay türü, işlem türü, kanal) yönün gördüğü işi görür: Her değerinde bütün ölçüler hesaplanır, değerler hafta sonu, saat dilimi, öteki kod kolonları ve metin konusuyla ikili sayılır, «30 günlük seri», «Son işlemler», «Tutar dağılımı», «Açıklama metni» de bu değerlerde üretilir. Yönü olmayan tabloda her kapsamda kendiliğinden alınır. Yönü olan tabloda Temel kapsamda alınmaz, Geniş kapsamda alınır.
- **Kolonun seçimi.** Aday kolonlar: Alınmış, taraf bilgisi taşımayan değer kırılımı kolonları. Sıra: Adı ya da sözlük açıklaması olay / işlem / hareket diyen ve tür / tip / kod diyen kolon öne gelir. Miktar gösteren az değerli sayı kolonu ve iki değerli kolon sona kalır. Birden çok aday varsa satırda çip olarak görünür, tıklanan kolon hemen uygulanır (`ozetleme_aday_sec`, kolon `@ana:<KOLON>`). «Varsayılana Dön» seçimi siler.
- **Değer dağılımı** (`VR_ISLEVLER`; `ozet_aday` `@varlik`, `VARLIK_ISLEVLERI`). Karşı taraf yoğunlaşma ölçülerinin herhangi bir çok değerli kod / ad kolonuna (ürün, marka, işyeri, banka) açılmış hali: Farklı değer sayısı (`vr_say`, kod `VRS`), birden çok kez görülen değer sayısı (`vr_tekrar`, `VRTK`), ilk kez o pencerede görülen değer sayısı (`vr_yeni`, `VRYN`), dağılımın yoğunlaşması (`vr_hhi`, `VRHH`) ve dağınıklığı (`vr_ent`, `VREN`), değer başına en yüksek tutar toplamı (`vr_top`, `VRTP`), tutarın değerlere dağılımının yoğunlaşması (`vr_hhit`, `VRHT`). Tutarlı ölçüler `tarif["varlik_tutar"]` kolonunu kullanır. Genelde, yön dilimlerinde ve ana kırılım değerlerinde hesaplanır. Temel kapsamda kendiliğinden alınmaz.
- **İki değerde de görülen** (`vr_ortak`, kod `ORT`; `tarif["ortak"]`; `@ortak`, `ORTAK_DILIM`, `ORTAK_KOLON_EN_COK`). Ana kırılımın iki değerinde de geçen farklı değer sayısı. Alışverişte «hem sepete atılan hem satın alınan ürün sayısı», havale / EFT'de «hem bir işlem türünde hem ötekinde görülen banka sayısı». Değer ikilileri ana kırılımın ilk 4 - 6 değerinden kurulur. Ana kırılım alınmadıysa satır listede yoktur.
- **Sayı olarak** (`@sayi:<KOLON>`, `tarif["genel_kolon"]`, `SAYI_AD`, `SAYI_ISLEVLERI`). Az değerli olduğu için değer kırılımı sayılan sayı kolonunun (adet, miktar, taksit) toplamı, ortalaması ve en büyüğü de üretilir. Adı ya da açıklaması miktar diyorsa kendiliğinden alınır. Kod kolonları aday değildir. Bu ölçüler yalnız genelde ve ana kırılım değerlerinde hesaplanır.
- **Ek açıklamaları** veride olana göre yazılır: Yönü ya da karşı tarafı olmayan tabloda «yöne göre», «farklı karşı taraf» sözleri geçmez.
- **Sorgu.** Yeni sayımlar da `COUNT(DISTINCT)` kullanmaz. Ara kolonlar: `AMP_TA_n` (kimlik ve değer başına satır sayısı; en çok tekrar eden tutarla ortak), `AMP_VY_n` (değerin kimlikteki ilk görülmesi), `AMP_VP_n` (kimlik ve değer başına tutar toplamı), `AMP_VO_n` (değerin iki dilimde de görülmesi).
- **Değişken sınırı** (`adim_donusum.sinir_asildi`, `ozet_aday.SINIR_BIRAK`, `SINIR_NEDEN`, `SINIR_DAR`, `SINIR_YALIN`). Seçim 20.000 değişkeni aşacaksa kod sırayla dener, ilk sığan birleşimi alır: Önce «İki değerde de görülen» bırakılır. Yetmezse «Ana kırılım» ekinin ikili dilimleri Temel kapsamdaki gibi kurulur (hafta sonu ve saat), o da yetmezse ikili dilim kurulmaz (her değerde bütün ölçüler kalır). Sonra «Değer dağılımı», en son «Ana kırılım» bırakılır. Neden satırın ipucunda yazar, satırın metni kurulanı gösterir. Kullanıcının kendi aldığı ek bırakılmaz, daraltma onda da uygulanır.
- **Baz denetim** (`baz_denetim.SAYAC`). `vr_say`, `vr_tekrar`, `vr_yeni`, `vr_ortak` sayaç sayılır: Süzgeç kaldırınca ve pencere büyüyünce azalmaz.
- **Dil modeli** (`llm.py`). Öneri talimatına değer dağılımı ölçüleri ve `"ana": true` eklendi. Sayıyı yine kod hesaplar.
- **Adım formu** (`webapp/app.js`). Baz tablo sayfasındaki özetleme formu `ana`, `ana_capraz`, `ortak`, `varlik_tutar`, `genel_kolon` alanlarını göstermez ama kaydederken korur.
- **Değişken sayısı** (uydurma tablolarda; gerçek tabloda kolon sayısına göre değişir). Havale / EFT benzeri tablo: Temel 2.345 (değişmedi), Geniş 8.000 → 12.352, Tam 18.158 → 19.734 (Tam kapsamda sınır nedeniyle ana kırılımın ikili dilimleri kurulmaz, «İki değerde de görülen» bırakılır). Alışveriş olayları tablosu: Temel 1.612, Geniş 8.512, Tam 17.852.
- **Sınama** (uydurma veri, yerel Spark). Havale / EFT benzeri tabloda Geniş kapsamın 12.352 değişkeninin hepsinde, alışveriş tablosunda adaydan üretilen 1.948 değişkenin hepsinde Spark SQL = motorun pandas yolu. Yeni ölçüler ayrıca bağımsız hesapla karşılaştırıldı. Çok değişkende sorgu parçalara bölünür (Geniş kapsamda 11 parça), sınama işin kendi birleştirme yolundan yapıldı.
- **Yapılmayanlar.** Olay türleri arasındaki süre (ör. sepete atmadan satın almaya kaç gün) ayrı değişken olarak üretilmez: Her değer için «en yeni işlem kaç gün önce» ve «en eski işlem kaç gün önce» üretilir, fark model akışında alınır. Oturum içi oranlar model akışının işidir. Ürün başına hedef için kimliğin üye + ürün olması gerekir, bu veri hazırlığıdır.
- **Canlıda denenmedi.**


## Kaynak Tablolar: «Nasıl oluştu»da kolon alınan tablonun kapsamı

Amaç: «Çıkan Satır» yalnız ana tablonun satırlarını sayıyordu. Kolon alınan öteki tablonun (ör. hedef kitle) satırında iki hücrede gri «Uygulanmaz» yazıyordu ve ters yön hiç bilinmiyordu: O tablodaki her kimlik üretilen tabloda yer aldı mı.

- **Ne sayılır** (`duzenleme.spark_kapsam`, `kapsam_say`). Kolon alınan tablonun satırlarından kaçının eşleşme değeri üretilen tabloda geçiyor, kaçınınki geçmiyor. Eşleşme kolonu boş olan satır «yok» sayılır, sayısı ipucunda ayrıca yazar. Karşılaştırma üretilen tabloyla yapılır: Ana tabloda karşılığı olup sonraki bir filtreyle çıkan kimlik de «yok» sayılır.
- **Ekranda** (`kaynak_sayfa.nasil_olustu` `kapsam`, `kapsam_olur`; `app.js`). Öteki tablonun satırında «Çıkan Satır» hücresi üretilen tabloda olmayan satırı («Üretilen tabloda yok» ve oranı; hiç yoksa «Yok», «Hepsi üretilen tabloda»), «Kalan Satır» hücresi olan satırı («Üretilen tabloda var» ve oranı) yazar. «Uygulanmaz» yazısı kalktı.
- **Ne zaman sayılır.** Tablo oluşturulurken işin içinde, tablo yazıldıktan sonra kendiliğinden (`ornek_spark`, istekteki `kapsam`; sonuç `ek_kapsam`). Daha önce oluşturulmuş tabloda iki hücre birleşir, gri «Sayılmadı» ve «Say» düğmesi durur. «Say» tabloyu yeniden yazmaz: Özet tarifinin «kapsam» modu (`ozet_spark._kapsam_recetesi`, `kaynak_sayfa.kapsam_baslat`) yalnız iki tablonun eşleşme kolonlarını okur. İş sürerken «Sayılıyor» ve «İptal»; hata olursa «Sayılamadı» (nedeni ipucunda) ve yine «Say».
- **Kayıt.** Üretilen tablonun `sade_kaynak["kapsam"]` alanı: `{"satirlar": [{"tablo", "ciftler", "satir", "bulunan", "bulunmayan", "bos", "anahtar", "bulunan_anahtar"} | {"neden"}], "zaman", "sure"}`. Tablo yeniden oluşturulunca yenilenir.
- **Sayılmayan durumlar.** Tutar düzeltmenin katsayı tablosu (gri «Yalnız katsayı alındı»). Eşleşme kolonu üretilen tabloya alınmadıysa (kolon seçimiyle çıkarıldıysa ya da tablo başka bir anahtarla özetlendiyse) sayılamaz, nedeni yazar.
- **Spark.** Üretilen tablo önce farklı eşleşme değerlerine indirilir, öteki tablo eşleşme değeri başına satır sayısına. Eşleşme kuralı kolon ekleyen birleştirmeyle aynıdır (`_spark_kosul`). Sayım boyunca yayınlama kapatılır (`spark.sql.autoBroadcastJoinThreshold = -1`, sonra eski değerine döner): Sürücünün yürütücüye bağlanamadığı ortamda yayın için toplanan sonuç çekilemiyor. Sonuç tek satırdır. Python işlevi, `rdd` ve `toPandas` yok.
- **İptal ve yeniden bağlanma.** İş türü `kapsam` (`IPTAL_TURLERI`, `MOD_ISI_ALANI` `kapsam_kosu`): Arka uç iş sürerken yeniden başlarsa işe yeniden bağlanılır.
- **Geçen süre.** «Sayılıyor» çipi geçen süreyi yazar («Sayılıyor: 2 dk 7 sn»). Süre çipin yazısı yerinde yenilenerek ilerler, satır yeniden kurulmaz. Sayfa yenilenince çip durur, süre sıfırlanmaz. Arka uç yeniden başladıysa süre işin başladığı andan sayılır.
- **Sınama** (uydurma veri, yerel Spark). Sayılar düz Python ile bağımsız hesaplananla aynı: Tip farkı (sayı ve metin), iki kolonlu eşleşme, yinelenen ve boş eşleşme değeri, boş tablo, olmayan kolon. Uçtan uca: İstek, iş, kayıt, «Nasıl oluştu», «Say», hata, iptal.
- **Canlıda denenmedi.**


## Kaynak Tablolar: «Dil Modelinin Yorumu» bloğunda tablo boyu

- **Ne.** Bloktaki kaydırmalı tablolar (kolonlar, kolonlar arası bulgular, kırılımlar) kısa ekranda üç satır kadar görünüyordu. «Örnek Satırlar» ve «Satır Sayısı» satırlarının altına «Tablo Boyu» satırı eklendi: «Kısa», «Orta» (varsayılan, eski boy), «Uzun», «Tümü». «Tümü» seçilince tabloların iç kaydırması kalkar, bütün satırlar görünür.
- **Nasıl** (`app.js` `YORUM_BOYLAR`, `yorumBoySec`; `style.css` `:root[data-yorum-boy] .kts-yorum-sar`). Görünüm tercihidir: Yorumu ve işi etkilemez, sunucuya istek gitmez. Seçim tarayıcıda saklanır (`localStorage` `amp_yorum_boy`), sayfa yenilenince ve blok yeniden çizilince durur. Çipe basınca blok yeniden çizilmez, yalnız boy değişir.
- **Sınama.** Ekran testi (kısa ekranda): Dört boy, kalıcılık, yeniden çizim, istek gitmediği.

## Kaynak Tablolar: «Dil Modelinin Yorumu»nda konuşarak düzeltme, eksik kolon yorumları, alt bölümler tablo

- **Konuşarak düzeltme.** Bloğun sonundaki «Sizin Yorumunuz» kutusuna yazıp «Gönder»e (ya da Enter'a) basınca yazdığınız kaydedilir ve dil modeli yorumu buna göre hemen yeniden yazar. Tablo yeniden taranmaz: Kolon özeti, tablonun tamamındaki sayım ve kırılımlar kayıtlı halleriyle kullanılır, yalnız dil modeline yeniden sorulur. Yorum yazılırken ikinci bir şey yazarsanız iş bitince bir kez daha yazılır. Kutunun yanındaki çip durumu söyler: «Dil modeli yorumu yeniden yazıyor», «Dil modeli yazdıklarınızı okudu» ya da «henüz okumadı». Shift + Enter yeni satır açar.
- **Elle düzeltmeler.** «Düzenle» ile yaptığınız değişiklikler (kolon yorumu, madde, çıkarma) her tuşta dil modeline gitmez. Bitince «Sizin Yorumunuz» başlığının yanındaki «Dil Modeline Okut» düğmesine basın: Yorum, düzeltmeleriniz kesin bilgi sayılarak yeniden yazılır. Elle yazdığınız kolon yorumu ve özet yeni yorumda da sizinki olarak durur («Dil Modelininkine Dön» ile dil modelininki görülür). Maddeler her yazımda değiştiği için madde düzeltmeleri metin olarak taşınır: Dil modeline her yazımda kesin bilgi olarak gider, çıkardığınız madde aynı metinle yeniden yazılırsa kod atar.
- **Bütün kolonlar.** «Kolonlar» tablosunda artık tablonun her kolonu bir satırdır. Dil modeli bazı kolonları atlarsa yalnız o kolonlar için en çok iki kez daha sorulur. Yine yazılmayan kolon gizlenmez: Yorum hücresinde sarı «Yok» yazar, başlığın yanında kaç kolonun yorumu olmadığı görünür. «Düzenle» ile kendiniz yazabilirsiniz.
- **Alt bölümler tablo.** «Kolonlar Arası İlişkiler», «Hassas Bilgiler», «Veri Kalitesi» ve «Modele Girecek Veri İçin Üretilebilecekler» artık madde listesi değil, tablodur: İlk sütunda maddede geçen kolonlar, ikinci sütunda metin. «Düzenle» açıkken üçüncü sütun «İşlem»dir («Çıkar», «Geri Al», «Dil Modelininkine Dön»). «Hassas Bilgiler»de dil modeli yalnız kolon adını yazdıysa nedeni kod yazar. Kodun kişisel veri saydığı ama dil modelinin anmadığı kolon da satır olarak eklenir.
- **Temizlik.** Yorumdaki İngilizce sözcük ve girdinin büyük harfli etiketleri («... bulgu 'ETİKET' gösteriyor ki») ekrana çıkmadan düzeltilir. Kolon özetinde boş oranı olan bir kolon için yazılan «tamamı dolu» cümlesi ekrana çıkmaz.
- **Dosyalar.** `fe_agent/tablo_yorum.py`, `fe_agent/kaynak_sayfa.py`, `fe_agent/llm.py`, `webapp/app.js`, `webapp/style.css`.

## Kaynak Tablolar: Kolon yorumu anlamı yazar, başka tablodan alınan kolonlar, kod kolonları

- **Kolon yorumu.** Dil modeli artık kolon yorumunda kolonun ne tuttuğunu yazar. Değerleri, payları, ortalamayı ve medyanı tekrar etmez: Bunlar zaten «Değerler» sütununda kodun yazdığı haliyle durur. Dil modeli yine sayı dökerse o cümle ekrana çıkmaz. Yorumu yalnız sayı dökümünden oluşan kolon, anlamı için bir kez daha sorulur.
- **Başka tablodan alınan kolonlar.** Tablo başka tablodan kolon alınarak üretildiyse (örneğin hedef kolonu) kod bunu dil modeline açıkça söyler: Hangi kolonlar, hangi tablodan, hangi eşleşme kolonuyla alındı. Bu kolonlar satır düzeyinde değil, eşleşme kolonu düzeyindedir. Aynı eşleşme değerini taşıyan bütün satırlarda aynı değer bulunur. Dil modeline «şu değerdeki işlemler» dememesi ve payların satır payı olduğunu söylemesi kural olarak verilir. Tutar düzeltme adımı ve yedek eşleşmeli adım bu kapsama girmez.
- **Kod kolonları.** Sayı tipinde tutulan ama adı kod / numara olduğunu gösteren kolon (banka kodu, şube kodu gibi) büyüklük değildir. Kolon Özeti'nde «Sayısal Kolonlar» yerine yeni «Kod Kolonları» grubunda görünür (boş oranı, toplam değer, tekil değer, en küçük, en büyük). Kırılımlar'da «Sayı Kolonu» olarak sunulmaz. Dil modeline ortalaması, medyanı ve yüzdelikleri gitmez.
- **Yeniden hesap gerekmez.** Kolon özeti ve kayıtlı kırılım olduğu gibi kullanılır. Kayıtlı kırılımdaki kod kolonları okunurken atılır, tablo yeniden taranmaz. Yorumun yeni kurallarla yazılması için «Dil Modeline Yorumlat»a bir kez basmak yeter.
- **Dosyalar.** `fe_agent/tablo_yorum.py`, `fe_agent/kaynak_sayfa.py`, `fe_agent/ozet_aday.py`, `fe_agent/llm.py`, `webapp/app.js`.

## Değişken önerisi ve kod yazma ajanı (Dataiku Code Agent)

- **Dosya.** `deneme.py`. Tamamı Code Agent ekranındaki kod kutusuna yapıştırılır.
- **Sözlük.** Proje klasöründeki Excel (.xlsx, .csv ya da .parquet). Üç kolon okunur: Değişken adı, açıklama, tip. Tipi «sayısal» olan kolonlar formüllere girer, «kategorik» / «metin» / «tarih» olanlar girmez. Tip kolonu yoksa bütün kolonlar sayısal sayılır. Excel ek paket olmadan okunur ve yazılır.
- **Kullanım.** Sohbete «öner» yazılır. Konu ve adet de yazılabilir. Sohbete eklenen dosya okunmaz, sözlük klasörde durmalıdır.
- **Ne yapar.** Dil modeli yeni değişkenler önerir (ad, formül, açıklama). Kod her öneriyi denetler. Geçenler için üretim kodunu kod yazar (pandas ve Spark SQL).
- **Ne yazar.** Aynı klasöre `<sözlük adı>_guncel.<uzantı>` (güncel sözlük) ve `<sözlük adı>_uretim_kodu.py`. Asıl sözlük dosyası değişmez.
- **Ayarlar.** Dosyanın başındaki `KLASOR`, `DOSYA`, `HEDEF_KOLON`. `DOSYA` boşsa adında «sozluk» geçen dosya aranır. Sohbette `dosya: KLASOR/ad.xlsx` yazmak da yeter.

## Dil Modelinin Yorumu: Kolon tipi (basit ve detaylı)

- «Kolonlar» tablosunda kolon adının yanında iki sütun var: «Basit Tip» ve «Detaylı Tip». İkisini de kod belirler, kolon özetinden.
- **Basit Tip.** Sayısal, Kategorik, Metin, Tarih ya da Kimlik.
- **Detaylı Tip.** Nasıl saklandığı ve özelliği. Örnek: «Ondalıklı Sayı», «Sayı Kodu, 340 Farklı Değer», «Metin, İki Değerli», «Günlük Tarih, Saatli», «Serbest Metin».
- Sayı tipindeki kod kolonu (şube kodu gibi) büyüklük olmadığı için «Kategorik» yazar. Eski yorumlarda da görünür, yeniden yorumlatmak gerekmez.
- **Excel İndir.** Yorum bloğunun başlığındadır. Ekrandaki hali iner, düzeltmeleriniz işlenmiştir. Sayfalar: Kolonlar, Kolon Değerleri, Tablo Yorumu, Bulgular, Kırılımlar. Kişisel veri ve kimlik kolonlarının değerleri yazılmaz.

## Kolon rolleri: Segment ve Kırılım ayrı

- **Segment.** Bir kimlikte tek değer taşıyan kolon (ör. müşteri tipi). Baz tabloya aynen taşınır.
- **Kırılım.** Aynı kimlikte birden çok değer alan kolon (ör. işlem türü). Her değeri için ayrı değişkenler üretilir, kolonun kendisi baz tabloda kalmaz. Baz tablo adayında «Ana kırılım» bu kolondur.
- **Denetim.** Kimlik içi profil hesaplanınca kod bakar. Segment seçilen kolon aynı kimlikte birden çok değer alıyorsa, ya da kırılım seçilen kolon her kimlikte tek değer taşıyorsa sarı uyarı çıkar. Uyarıdaki düğme kolonu öteki role taşır. Rol kendiliğinden değişmez.
- **İç içe iki kırılım.** Biri ötekini belirliyorsa (alt kırılım ve üst grup) alt kırılım ana kırılım olur. İkisi birbiriyle çarpılmaz, üst grup kendi değerlerinde ayrıca hesaplanır. Bunun için «belirliyor» bulgusunun tablonun tamamında sayılmış olması gerekir.
- Bir kolon iki rolde birden olamaz. Kırılım rolü boşken eski onaylar düşmez.
