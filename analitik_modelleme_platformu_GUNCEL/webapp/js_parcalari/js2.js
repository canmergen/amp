
/* 02.1.2 DİL MODELİ KARARLARININ TAMAMLANMASI: çok bulgulu tabloda kararlar
   profilin çıkarıldığı tek isteğe sığmaz. Kart, karar alınamayan bulgu
   kaldıkça /profil_karar_devam ucunu çağırır; her yanıtta tazelenmiş kartla
   yerinde yeniden çizilir. Sürerken seçim ve onay kapalıdır (yeniden çizimde
   seçimler kaybolmasın). durdu: kullanıcı durdurdu; bosTur: art arda yeni
   karar getirmeyen istek sayısı (2 olunca kendiliğinden durur); ucakta:
   yanıtı beklenen /profil_karar_devam isteği sayısı.
   SOHBET İSTEĞİYLE ÇAKIŞMAZ: bir /mesaj isteği sürerken (Geri Dön, onay,
   soru) yeni karar isteği başlatılmaz ve gelen yanıt karta uygulanmaz;
   istek bitince kart hâlâ yerindeyse kaldığı yerden sürer. Eski kartın
   süren isteği bitmeden yeni kart kendi isteğini başlatmaz. */
const PF_DEVAM = { durdu: false, bosTur: 0, hata: "", ucakta: 0 };
/* 02.1.2 AŞAMA GEÇİŞİ: yanıtı beklenen /profil_asama isteği var mı (çift
   tıklama ve iki isteğin üst üste binmesi önlenir). */
const PF_ASAMA = { ucakta: false };
/* 02.1.2 SÜZGEÇ: "yalnız kod ile dil modelinin ayrıştığı bulgular". Kart
   kararlar alındıkça ve aşama değiştikçe yeniden çizilir; süzgeç açıksa
   yeni kartta da açık gelir. */
const PF_SUZGEC = { fark: false, kurtar: false };
function profilKartiEkle(alan, blok, devamdan) {
    const kart = elYap("div", "secim-kart pf-kart");
    const kararModu = !!alan.karar_bekliyor && !(blok && blok.kilit);
    if (!devamdan) { PF_DEVAM.durdu = false; PF_DEVAM.bosTur = 0; PF_DEVAM.hata = ""; }
    const kartHazir = [];      // kart sayfaya eklendikten sonra çalışacaklar
    const farkAcicilar = [];   // süzgeç açılınca: kod ile dil modelinin ayrıştığı kontrolleri açar
    /* SÜZGEÇ AÇIKKEN TOPLU SEÇİM YALNIZ GÖRÜNENLERE UYGULANIR. Süzgeç yalnız
       kod ile dil modelinin ayrıştığı bulguları gösterir; "Dil Modelinin
       Kararlarını Seç", "Kodun Önerilerini Seç", "Hepsini Tut / Çıkar",
       "Hepsine Uygula" ve "Hepsini Önerilere Döndür" o sırada gizli duran
       bulgulara DOKUNMAZ. Düğmelerin yanındaki yazı da buna göre değişir
       (suzgecEtiketleri: [öğe, süzgeç kapalıyken, açıkken]). */
    const suzgecAcik = () => kart.classList.contains("pf-yalniz-fark");
    /* DAR SÜZGEÇ («kurtar»): kodun sayılara bakıp «Çıkar» dediği, dil modelinin kolonun anlamına bakıp
       «Tut» dediği bulgular. Genel süzgecin alt kümesidir (kartta pf-yalniz-fark + pf-yalniz-kurtar). */
    const kurtarAcik = () => kart.classList.contains("pf-yalniz-kurtar");
    const kurtarMi = c => !!(c && c.kod && c.kod.farkli && c.kod.secim === "cikar" && c.karar_oneri === "tut"
                             && c.karar_kaynak === "dil modeli" && !c.dm_gecersiz);
    const gorunurSatir = c => !suzgecAcik() || (!!(c && c.kod && c.kod.farkli) && (!kurtarAcik() || kurtarMi(c)));
    const gorunurGrup = g => !suzgecAcik() || (!!(g && g.kod && g.kod.farkli) && !kurtarAcik());
    const suzgecEtiketleri = [];
    const suzgecNotu = (el, normal, suzulmus) => { suzgecEtiketleri.push([el, normal, suzulmus]); el.textContent = normal; return el; };

    /* Karar durumu: kolon -> "tut" | "cikar". Bir kolon iki karar
       kontrolünde birden geçebilir; iki satır aynı kararı gösterir. */
    const kararlar = {};
    const kararCizenler = [];
    pfUyeKontroller(alan).filter(k => k.sonuc === "karar")
        .forEach(k => (k.kolonlar || []).forEach(c => { kararlar[c.ad] = c.karar || "tut"; }));
    const kararCiz = () => kararCizenler.forEach(f => f());
    /* Aynı içerikli gruplar: grup id -> kalacak kolon (dil modeli önerisi
       ya da önceki seçim). */
    const ayniSecim = {};
    const ayniOneri = {};
    pfUyeKontroller(alan).forEach(k => (k.gruplar || []).forEach(g => {
        ayniSecim[g.id] = g.secim || g.oneri;
        ayniOneri[g.id] = g.oneri;
    }));
    /* Çözümler: kolon -> çözüm kodu (önceki seçim ya da öneri). */
    const cozumSecim = {};
    const cozumOneri = {};
    pfUyeKontroller(alan).forEach(k => (k.kolonlar || []).forEach(c => {
        if (!c.cozum || (c.cozum.secenekler || []).length < 2) return;
        cozumSecim[c.ad] = c.cozum.secim || c.cozum.oneri;
        cozumOneri[c.ad] = c.cozum.oneri;
    }));
    /* Düzeltmeler (gizli eksik, negatif, uç değer): kontrol -> kolon ->
       düzeltme kodu (önceki seçim ya da öneri). */
    const duzSecim = {};
    pfUyeKontroller(alan).forEach(k => (k.kolonlar || []).forEach(c => {
        if (!c.duzeltme) return;
        (duzSecim[k.anahtar] = duzSecim[k.anahtar] || {})[c.ad] = c.duzeltme.secim || c.duzeltme.oneri;
    }));

    /* Başlık + i */
    const bas = elYap("div", "pf-bas");
    bas.appendChild(elYap("b", "pf-baslik", "Veri Profili"));
    const h = alan.haric || {};
    const disari = [];
    if (h.hedef) disari.push("hedef (" + h.hedef + ")");
    if (h.kimlik) disari.push("kimlik (" + h.kimlik + ")");
    if (h.donem) disari.push("dönem (" + h.donem + ")");
    const disariMetni = (disari.length ? disari.join(", ") + " kolonları" : "")
        + (h.surec_disi ? (disari.length ? " ve " : "") + "süreç dışı bırakılan "
                          + ftBinlik(h.surec_disi) + " kolon" : "");
    const bilgi = [
        ((alan.kapsam || {}).train
            ? "Kolon hakkında karar doğuran bütün kurallar yalnız Train (MS) satırlarına bakar (" + ftBinlik(alan.kapsam.train_satir)
              + " satır; tabloda " + ftBinlik(alan.kapsam.toplam) + "). Test ve Validasyon satırları karara karışmaz; böylece "
              + "sınama sonucu tarafsız kalır. Öğrenilen her şey (çözümler, kırpma sınırı) de Train'dendir; kararlar ve düzeltmeler "
              + "onayınızla bütün satırlara aynı şekilde uygulanır. Tablonun tamamına bakan kurallar: Tekrar Eden Satır, Setlerde "
              + "Ortak Kayıt ve Train Dışında Bozulan Kolonlar. "
              + ((alan.kapsam || {}).ornek_notu || "Örneklem kullanılmaz, sayımlar kesindir.")
            : "01.4'te Train dışında set ayrılmadığı için kurallar tablonun tamamına bakar. "
              + ((alan.kapsam || {}).ornek_notu || "Örneklem kullanılmaz, sayımlar kesindir.")),
        "Kuralların sonucu üç türlüdür. Değişken üretimine girmez: kolondan değişken üretilmez ve kolon "
            + tireSade(alan.dusme_metni || ((alan.dusme_atif || "") + " adımında veri setinden çıkarılır"))
            + ". Kararınıza bırakılır: kolonu siz tutar ya da çıkarırsınız; Çıkar dediğiniz kolon da onayınızla çıkarılır. Düzeltme seçilir: kolon üretime girer, seçtiğiniz düzeltme onayınızla veriye uygulanır; satır kurallarında fazla ya da çakışan satırlar çalışma tablosundan çıkar.",
        "Boş Yerine Başka Şey Yazılmış, Yazım Farkları, Eksi Olamayacak Değerler ve Aşırı Değerler kurallarında kolon üretime girer; her kolon için düzeltme seçersiniz. Tekrar Eden Satır ve Setlerde Ortak Kayıt kurallarında çıkarılacak satırları seçersiniz.",
        "Bulgular ve Kararlar beş kontrolde verilir (şeritteki Kontrol 1 … 5): 1) Kolon Kullanılabilir mi, 2) Kolon Güvenilir mi, 3) Aynı Bilgiyi Taşıyan Kolonlar, 4) Düzeltmeler, 5) Satırlar. Kuralların hepsi profil çıkarılırken bir kez hesaplanır; kararlar kontrol kontrol verilir. Bir kontrolü onaylayınca o kontrolde çıkan kolonlar sonraki kontrollere girmez: onlar için yeniden karar sorulmaz, dil modeline de sorulmaz. Birbirinin aynısı kolon grupları üçüncü kontrolde, kalan kolonlarla kurulur. «Önceki Kontrol» ile geri dönüp kararı değiştirebilirsiniz; o zaman sonraki kontroller yeniden onaylanır. Adım son kontrol onaylanınca tamamlanır. Her kontrol onaylandıkça değişken defteri (degisken_defteri.json) güncellenir.",
        "Kart nasıl okunur: «Kurallar» bölümünde kural grupları duruma göre kesimlere ayrılır (seçiminizi bekleyenler üstte; sonra kendiliğinden üretime girmeyenler, bilgi için gösterilenler, bulgu çıkmayanlar ve uygulanmayanlar). Her kural grubu tek satırdır: bulunan, ne olacağı ve kararı kimin verdiği. Satırı açınca grubun her kuralı kendi kutusunda durur; kutunun başında kuralın adı, kaç bulgu olduğu ve ne olacağı yazar, «Bu kural neye bakar?» ölçütü ve örneği açar. Tablo o kutunun içindedir.",
        "İki kaynak ayrı sütundadır. «Kodun Önerisi»: kod kolonun yalnız sayılarına bakar (bulgu, hedef oranı) ve kendi gerekçesini yazar. «Dil Modelinin Kararı»: kodun sayıyla cevaplayamadığı sorularda (kolon tahmin anında biliniyor mu, -1 ya da 0 gerçek değer mi, hangi kolon kalsın gibi) dil modeli kolonun anlamına bakar, kendi gerekçesini yazar; o kurallarda seçili gelen budur ve kodla aynı mı farklı mı yanında yazar. Sayıyla karar verilebilen «Tut / Çıkar» kurallarında (değişmeyen kolonlar, dönemden döneme bozulan, birbirini tutmayan, Train dışında bozulan) kararı kod verir: «Çıkar» dediği çıkar, «Tut» dediği kalır; dil modeline sorulmaz. Seçili olan hücre çerçevelidir; öteki hücredeki «Bunu seç» seçimi ona çevirir. «Seçiminiz» sütununda seçimi elle de değiştirirsiniz; altında seçimin hangi kaynaktan geldiği yazar. Dil modelinden karar alınamayan bulguda kodun önerisi seçilidir. Çok bulgulu tabloda kararlar birkaç istekte alınır: kart, karar alınmayan bulgu kaldıkça kendiliğinden sormaya devam eder ve her seferinde yenilenir; bu sürerken seçim ve onay kapalıdır, «Durdur» ile durdurabilir, «Kalanları Dil Modeline Sor» ile sürdürebilirsiniz.",
        "Tek tıkla toplu seçim: Karar Özeti kutusundaki «Dil Modelinin Kararlarını Seç» ve «Kodun Önerilerini Seç» düğmeleri bütün kurallara, her kuralın kutusundaki aynı düğmeler yalnız o kurala uygulanır; sonra tek tek değiştirebilirsiniz. Karar Özeti kutusundaki «Yalnız kod ile dil modelinin ayrıştığı bulguları göster» süzgeci kartın tamamını o bulgulara indirir: ayrışma olmayan satırlar, kurallar ve kontroller gizlenir; seçimleri değişmez. Satır kurallarında da (Tekrar Eden Satır, Setlerde Ortak Kayıt) kararı dil modeli verir. Bir kolon birden çok kuralda yakalandıysa Tut ya da Çıkar kararı kolon içindir: bir yerde değiştirdiğinizde öteki satırlarda da değişir. Profil yeniden çıkarılırsa yalnız öneriden farklı seçtikleriniz korunur, gerisi yeni öneriyi alır.",
        "Üretime girmeyen kolon düzeltilebiliyorsa çözüm önerilir: çok sayıda değerli kategori gruplanır, kod yapısındaki değerler ilk karakterleriyle gruplanır, çok boş kolondan dolu mu bayrağı, serbest metinden sözcük, skor ve konu kolonları üretilir. Seçtiğiniz çözümün ürettiği yeni kolon değişken üretimine girer, ham kolon girmez. Çözüm yoksa ya da Çıkar seçilirse kolon kullanılmaz.",
        disariMetni ? "İncelemeye alınmayanlar: " + disariMetni + "." : "",
        alan.kayit ? "Profil tablosunun tamamı: " + alan.kayit : ""
    ].filter(Boolean).join("\n\n");
    bas.appendChild(bolmeBilgiSimgesi(bilgi, "Veri Profili"));
    kart.appendChild(bas);
    /* BÜYÜK VERİ: kolon kontrolleri Train satırlarının örneğinde yapıldıysa kartın başında söylenir
       (metin ve sayılar sunucudan; örnek alınmadıysa not yoktur). */
    if ((alan.kapsam || {}).ornek_notu) {
        const on_ = elYap("div", "gl-olcum-uyari ornek pf-ornek-not");
        on_.append(elYap("b", "", "Kontroller örnekte yapıldı"), elYap("span", "", alan.kapsam.ornek_notu));
        kart.appendChild(on_);
    }

    /* AŞAMALAR (sunucu: akis_faz02.PROFIL_ASAMALARI). Bulgular ve Kararlar
       beş aşamadır; kart karar beklerken YALNIZ AÇIK AŞAMANIN kontrollerini
       ve o aşamaya giren kolonları gösterir. Bir aşamada çıkan kolon
       sonraki aşamalarda sorulmaz. Şerit hangi aşamada olunduğunu ve
       onaylananları gösterir; tablonun geneli (karolar, türler, eksik
       oranı, hedef dağılımı) yalnız ilk aşamada ve onaylanmış kartta durur.
       asamaNo 0: onaylanmış kart (bütün aşamalar). */
    const asama = (alan.asama && Number(alan.asama.toplam) > 0) ? alan.asama : null;
    const asamaNo = asama ? Number(asama.no || 0) : 0;
    const asamaSon = !!asama && asamaNo === Number(asama.toplam);
    /* Şerit. "bitti": SON aşamanın kartı onaylandı (adımın onay düğmesine
       basıldı ya da kart geçmişten kilitli çizildi); o zaman son aşama da
       «Onaylandı» görünür. Önceden kart yerinde kilitlenirken şerit yeniden
       çizilmiyor, son aşama «Şu an buradasınız» diye kalıyordu. */
    let seritCiz = () => {};
    /* Şeritte ÖNCEKİ bir kontrole basınca oraya dönülür (asamayaGit; aşama
       düğmeleri kurulurken bağlanır; sunucu: adlar[].git). İleriye şeritten
       gidilmez: dönülen kontrol ve sonrakiler yeniden onaylanır. Hata
       şeridin altında. */
    let asamayaGit = null;
    const seritHata = elYap("div", "pf-serit-hata");
    seritHata.hidden = true;
    /* ONAYLANMIŞ KARTTA GEZİNME (asamaNo 0, karar beklenmiyor): şeritteki
       bir kontrole basınca yalnız o kontrolün kural grupları görünür
       (gorunum = kontrol no; 0 = hepsi). Hiçbir şey değişmez, sunucuya
       istek gitmez: adım geri alınmadan neyin onaylandığına bakılır. */
    let gorunum = 0, seritBitti = false, gorunumSec = null;
    /* Şerit ve aşama bilgisi kartın başında DEĞİL, tablonun genelinden
       (karolar, türler, eksik değer oranına göre kolonlar) sonra, hemen
       «Kontroller» bölümünün üstünde durur: aşamalar kontrollerin
       aşamalarıdır. Sonraki aşamalarda tablonun geneli gizli olduğundan
       şerit yine kartın başına gelir. */
    const asamaUst = [];
    if (asama) {
        const serit = elYap("div", "pf-asamalar");
        serit.setAttribute("role", "list");
        serit.setAttribute("aria-label", "Kontroller (aşamalar)");
        /* HER AŞAMA BİR KONTROLDÜR ("Kontrol 1 … 5"). Altında kolon sayıları:
           onaylanan kontrolde "giren → kalan kolon" ve çıkan sayısı, açık
           kontrolde giren kolon; ince çubuk tablonun bütün kolonlarına göre
           kalanı (dolu) ve o kontrolde çıkanı (kırmızı) gösterir. Sıradaki
           kontrolde sayı yoktur (önceki kararlara bağlı). Önceden bu bilgi
           şeridin altında uzun bir paragraftı. */
        const kolonToplam = Number(asama.kolon_toplam || 0);
        const gezinir = !kararModu && asamaNo === 0;
        seritCiz = bitti => {
            seritBitti = bitti;
            serit.textContent = "";
            (asama.adlar || []).forEach(x => {
                const sonOnayli = bitti && asamaSon && Number(x.no) === asamaNo;
                const acik = Number(x.no) === asamaNo && !sonOnayli;
                const onayli = !!x.onayli || sonOnayli;
                const bakilan = gezinir && gorunum === Number(x.no);
                const oge = elYap("div", "pf-asama-oge" + (acik ? " acik" : "") + (onayli ? " onayli" : "")
                    + (bakilan ? " bakilan" : ""));
                oge.setAttribute("role", "listitem");
                if (acik) oge.setAttribute("aria-current", "step");
                if (x.aciklama) oge.title = x.aciklama;
                if (gezinir) {
                    oge.classList.add("tikla");
                    oge.tabIndex = 0;
                    oge.title = (x.aciklama ? x.aciklama + " " : "") + (bakilan
                        ? "Bütün kontrolleri göstermek için yeniden basın."
                        : "Yalnız bu kontrolün kurallarını görmek için basın.");
                    oge.setAttribute("aria-pressed", bakilan ? "true" : "false");
                    oge.onclick = () => { if (gorunumSec) gorunumSec(bakilan ? 0 : Number(x.no)); };
                    oge.onkeydown = e => {
                        if (e.key !== "Enter" && e.key !== " ") return;
                        e.preventDefault();
                        oge.onclick();
                    };
                }
                if (kararModu && x.git && !bitti) {
                    oge.classList.add("tikla");
                    oge.tabIndex = 0;
                    oge.title = (x.aciklama ? x.aciklama + " " : "") + "Bu kontrole dönmek için basın; bu kontrol ve sonrakiler yeniden onaylanır.";
                    oge.setAttribute("aria-label", "Kontrol " + x.no + ": " + x.ad + ". Bu kontrole dön.");
                    oge.onclick = () => { if (asamayaGit) asamayaGit(Number(x.no), oge); };
                    oge.onkeydown = e => {
                        if (e.key !== "Enter" && e.key !== " ") return;
                        e.preventDefault();
                        oge.onclick();
                    };
                }
                const ust = elYap("div", "pf-asama-ust");
                ust.appendChild(elYap("span", "pf-asama-no", onayli && !acik ? "✓" : String(x.no)));
                const yazi = elYap("span", "pf-asama-yazi");
                yazi.appendChild(elYap("span", "pf-asama-etiket", "Kontrol " + x.no));
                yazi.appendChild(elYap("span", "pf-asama-ad", x.ad));
                yazi.appendChild(elYap("span", "pf-asama-durum", bakilan ? "Onaylandı · Gösteriliyor"
                    : acik ? "Şu an buradasınız" : onayli ? "Onaylandı" : "Sırada"));
                ust.appendChild(yazi);
                oge.appendChild(ust);
                /* Sayılar ve çubuk. Son aşama yerinde onaylandıysa (sonOnayli)
                   o aşama kolon çıkarmaz: kalan = giren. */
                const giren = x.giren === null || x.giren === undefined ? null : Number(x.giren);
                let kalan = x.kalan === null || x.kalan === undefined ? null : Number(x.kalan);
                if (kalan === null && sonOnayli && giren !== null) kalan = giren;
                const sayi = elYap("div", "pf-asama-sayi");
                if (giren !== null && kalan !== null && !acik) {
                    const cikan = Math.max(0, giren - kalan);
                    sayi.appendChild(elYap("b", "", ftBinlik(giren)));
                    sayi.appendChild(elYap("span", "pf-asama-ok", "→"));
                    sayi.appendChild(elYap("b", "", ftBinlik(kalan)));
                    sayi.appendChild(elYap("span", "", "kolon"));
                    sayi.appendChild(elYap("span", "pf-asama-cikan" + (cikan ? "" : " yok"), cikan ? "−" + ftBinlik(cikan) : "çıkan yok"));
                } else if (giren !== null) {
                    sayi.appendChild(elYap("b", "", ftBinlik(giren)));
                    sayi.appendChild(elYap("span", "", "kolon giriyor"));
                } else {
                    sayi.classList.add("bos");
                    sayi.appendChild(elYap("span", "", "önceki kontrollere bağlı"));
                }
                oge.appendChild(sayi);
                /* Kontrolün ÜRETTİĞİ yeni kolonlar (bayrak, gün farkı, gruplama …):
                   «giren → kalan» yalnız incelenen kolonları sayar; bunlar onun
                   üstüne eklenir. Onaylanan ya da gösterilen kontrolde yazılır. */
                const yeniN = Number(((asama.yeni || {})[String(x.no)]) || 0);
                /* Çıkan gibi üretilen de HER kontrolde yazar (yoksa «yeni kolon yok»): durum tam görünsün. */
                if (giren !== null && kalan !== null && !acik && (onayli || !kararModu)) {
                    const y_ = elYap("div", "pf-asama-yeni" + (yeniN ? "" : " yok"), yeniN
                        ? "+" + (asama.yeni_kesin === false && Number(x.no) === 1 ? "en az " : "") + ftBinlik(yeniN) + " yeni kolon"
                        : "yeni kolon yok");
                    y_.title = "Bu kontrolde seçilen düzeltme ve çözümlerin ürettiği kolonlar (ör. 1 / 0 bayrak, gün farkı). Kalan kolonların üstüne eklenir.";
                    oge.appendChild(y_);
                }
                const cubuk = elYap("div", "pf-asama-cubuk");
                cubuk.setAttribute("aria-hidden", "true");
                if (kolonToplam > 0 && giren !== null) {
                    const kal = kalan !== null && !acik ? kalan : giren;
                    const dolu = elYap("i", "kalan"), dusen = elYap("i", "cikan");
                    dolu.style.width = (100 * kal / kolonToplam).toFixed(2) + "%";
                    dusen.style.width = (100 * Math.max(0, giren - kal) / kolonToplam).toFixed(2) + "%";
                    cubuk.append(dolu, dusen);
                }
                oge.appendChild(cubuk);
                serit.appendChild(oge);
            });
        };
        seritCiz(!!(blok && blok.kilit));
        asamaUst.push(serit);
        /* TOPLAM: başlangıç − çıkan + üretilen = şu anki kolon sayısı. Onaylanmış kartta son
           tablo; karar sürerken onaylanan kontrollere kadar. Hep yazar (yeni kolon 0 olsa da). */
        {
            const adlar_ = asama.adlar || [];
            const bilinen = adlar_.filter(x => x.giren !== null && x.giren !== undefined && x.kalan !== null && x.kalan !== undefined
                && (!kararModu || x.onayli));
            if (bilinen.length) {
                const ilk = Number(bilinen[0].giren), sonK = Number(bilinen[bilinen.length - 1].kalan);
                const yeniTop = bilinen.reduce((t, x) => t + Number(((asama.yeni || {})[String(x.no)]) || 0), 0);
                const hepsi = bilinen.length === adlar_.length;
                const son = elYap("div", "pf-asama-son");
                son.append(elYap("span", "pf-asama-son-ad", hepsi ? "Son tablo" : "Kontrol " + bilinen[bilinen.length - 1].no + " sonunda"),
                           elYap("b", "", ftBinlik(ilk)), elYap("span", "", "kolon"),
                           elYap("span", "pf-asama-son-cikan", "−"), elYap("b", "pf-asama-son-cikan", ftBinlik(Math.max(0, ilk - sonK))), elYap("span", "", "çıkan"),
                           elYap("span", "pf-asama-son-isaret", "+"), elYap("b", "pf-asama-son-yeni", ftBinlik(yeniTop)), elYap("span", "", "yeni"),
                           elYap("span", "", "="), elYap("b", "pf-asama-son-toplam", ftBinlik(sonK + yeniTop)), elYap("span", "", "kolon"),
                           elYap("span", "pf-asama-son-not", "(kimlik, hedef gibi rol kolonları ayrıca)"));
                asamaUst.push(son);
            }
        }
        asamaUst.push(seritHata);
        /* Açık kontrolün ne baktığı: tek kısa satır (sayılar şeritte). */
        if (asamaNo && asama.aciklama) asamaUst.push(elYap("div", "pf-asama-bilgi", asama.aciklama));
        if (asamaNo > 1) kart.classList.add("pf-asama-sonraki");
    }

    /* Sayılar */
    const karolar = elYap("div", "pf-karolar");
    /* Karonun altında pay (hesaptan): kolon karolarında incelenen kolonlara,
       satır karosunda tablonun bütün satırlarına oran. */
    const karo = (etiket, deger, sinif, pay) => {
        const k = elYap("div", "pf-karo" + (sinif ? " " + sinif : ""));
        k.appendChild(elYap("div", "pf-karo-deger", ftBinlik(deger)));
        k.appendChild(elYap("div", "pf-karo-etiket", etiket));
        if (pay) k.appendChild(elYap("div", "pf-karo-pay", pay));
        karolar.appendChild(k);
    };
    const kolonPayi = n => (Number(alan.kolon) > 0) ? pfYuzde(Number(n || 0) / Number(alan.kolon)) : "";
    const kps = alan.kapsam || {};
    /* Kontroller yalnız Train (MS) satırlarında (bölme varsa). */
    karo(kps.train ? "Satır (Train)" : "Satır", alan.satir, "",
         (kps.train && Number(kps.toplam) > 0) ? "Tablonun " + pfYuzde(Number(alan.satir || 0) / Number(kps.toplam)) : "");
    karo("İncelenen Kolon", alan.kolon, "", Number(alan.kolon) > 0 ? pfYuzde(1) : "");
    karo("Sorunsuz", alan.temiz, Number(alan.temiz) ? "tamam" : "", kolonPayi(alan.temiz));
    karo("Bilgi Notu Olan", alan.bilgi || 0, Number(alan.bilgi) ? "bilgi" : "", kolonPayi(alan.bilgi));
    if (kararModu) karo("Kararınızı Bekleyen", alan.bekleyen || 0, Number(alan.bekleyen) ? "karar" : "", kolonPayi(alan.bekleyen));
    karo("Üretime Girmeyen", alan.kusurlu, Number(alan.kusurlu) ? "sorun" : "", kolonPayi(alan.kusurlu));
    karolar.style.setProperty("--pf-karo-sayi", String(karolar.children.length));
    kart.appendChild(karolar);
    if (alan.esik_notu) kart.appendChild(elYap("div", "pf-not pf-esik-notu", alan.esik_notu));
    /* Profil eski kuralla çıkarıldıysa (bkz. akis_faz02.profil_eski_uyarisi)
       ne yapılacağını söyleyen sarı uyarı. */
    if (alan.eski_uyari) kart.appendChild(elYap("div", "pf-not pf-eski-uyari", alan.eski_uyari));

    /* KARAR VERİLERİ: kararlar sekmesinin satırları (Tut ya da Çıkar kolon
       bazında birleşik; düzeltmeler kontrol başına; çözümler; aynı içerikli
       gruplar). Öneri her satırda dil modelinin (alınamadıysa kuralın)
       kolon bazındaki önerisi. */
    const tcKolon = new Map();
    const duzKontrol = [];
    const cozumSatir = [];
    const grupKontrol = [];
    pfUyeKontroller(alan).forEach(k => {
        if (k.sonuc === "karar") (k.kolonlar || []).forEach(c => {
            let x = tcKolon.get(c.ad);
            if (!x) {
                x = { ad: c.ad, aciklama: c.aciklama, oneri: c.karar_oneri_kolon || c.karar_oneri || c.karar || "tut",
                      karar: c.karar, bulgular: [] };
                tcKolon.set(c.ad, x);
            }
            x.bulgular.push({ kontrol: k.ad, metin: c.bulgu, oneri: c.karar_oneri || x.oneri,
                              gerekce: c.karar_gerekce || "", kaynak: c.karar_kaynak || "",
                              llm: k.oneri_kaynagi === "dil modeli" });
        });
        const dk = (k.kolonlar || []).filter(c => c.duzeltme);
        if (dk.length) duzKontrol.push({ k: k, kolonlar: dk });
        (k.kolonlar || []).forEach(c => {
            if (c.cozum && (c.cozum.secenekler || []).length > 1) cozumSatir.push({ k: k, c: c });
        });
        if ((k.gruplar || []).length) grupKontrol.push(k);
    });
    const kararOneri = {};
    tcKolon.forEach(x => { kararOneri[x.ad] = x.oneri; });
    const duzOneri = {};
    duzKontrol.forEach(d => d.kolonlar.forEach(c => {
        (duzOneri[d.k.anahtar] = duzOneri[d.k.anahtar] || {})[c.ad] = c.duzeltme.oneri;
    }));
    const kararOgeSayisi = tcKolon.size + duzKontrol.reduce((t, d) => t + d.kolonlar.length, 0)
        + cozumSatir.length + grupKontrol.reduce((t, k) => t + k.gruplar.length, 0);
    /* Öneriden farklı seçim sayısı (Tut ya da Çıkar, grup, düzeltme, çözüm). */
    const farkSayisi = () => {
        let n = 0;
        Object.keys(kararOneri).forEach(a => { if (kararlar[a] !== kararOneri[a]) n++; });
        Object.keys(ayniSecim).forEach(g => { if (ayniSecim[g] !== ayniOneri[g]) n++; });
        Object.keys(duzOneri).forEach(a => Object.keys(duzOneri[a]).forEach(c => {
            if ((duzSecim[a] || {})[c] !== duzOneri[a][c]) n++;
        }));
        Object.keys(cozumOneri).forEach(a => { if (cozumSecim[a] !== cozumOneri[a]) n++; });
        return n;
    };

    /* ANALİZ ve KARARLAR AYNI YERDE: sekme yok. Kontrol satırı açılınca
       o kontrolün başlığı, kuralları ve her kuralın tablosu durur; karar
       orada verilir ve düzeltilir. Karar özeti Kontroller tablosunun
       üstündedir. Karar beklerken seçim isteyen kontroller açık gelir. */
    const analiz = kart;
    const kolonHucresi = (ad, aciklama) => {
        const td = elYap("td", "pf-kt-ad");
        td.appendChild(elYap("div", "pf-kolon-ad", ad));
        if (aciklama) td.appendChild(elYap("div", "pf-kolon-acik pf-kt-acik", aciklama));
        return td;
    };
    const secenekAdi = (secenekler, kod) => ((secenekler || []).find(o => o.kod === kod) || {}).ad || kod;
    /* İKİ KAYNAK, İKİ AYRI SÜTUN (bkz. akis_faz02._gorusu_karara_yaz):
       "Kodun Önerisi" kolonun yalnız sayılarına bakar; "Dil Modelinin Kararı"
       kolonun anlamına, takıldığı kurala ve kodun bulgusuna birlikte bakar
       ve seçili gelen odur. Her hücrede o kaynağın seçimi ve KENDİ gerekçesi
       yazar; seçili olan hücre işaretlidir, öteki "Bunu seç" ile seçilir.
       Dil modelinden karar alınamayan bulguda dil modeli hücresi "Karar
       alınamadı" der ve kodun önerisi seçilidir. */
    const dmKullanildi = Number((alan.gorus || {}).alinan) > 0 || pfUyeKontroller(alan).some(u =>
        (u.gruplar || []).some(g => g.kaynak === "dil modeli")
        || (u.kolonlar || []).some(c => (c.duzeltme || {}).kaynak === "dil modeli"
            || (c.cozum || {}).kaynak === "dil modeli" || c.karar_kaynak === "dil modeli"));
    /* DİL MODELİ KARARI OLMAYAN BULGUNUN NOTU duruma göre yazar. Kararlar
       dalga dalga alınır; sürerken henüz sırası gelmemiş bulguya "karar
       alınamadı" demek yanlıştı (alınamamış değil, henüz sorulmamış).
       dmSirada: karar alma kendiliğinden sürüyor (bkz. aşağıda ilerleme
       şeridi; koşul aynı). */
    const gsDurum = alan.gorus || {};
    const dmEksik = Number(gsDurum.gorussuz || 0);
    const dmSirada = kararModu && dmEksik > 0 && !alan.eski_uyari && !PF_DEVAM.durdu && PF_DEVAM.bosTur < 2
        && !PF_DEVAM.hata && (Number(gsDurum.alinan || 0) > 0 || !gsDurum.hata);
    const dmYokMetni = dmSirada ? "Sırada: dil modeli bu bulgunun kararını henüz vermedi. O zamana kadar kodun önerisi seçili."
        : dmEksik > 0 ? "Dil modelinden karar henüz alınmadı; kodun önerisi seçili."
            + (kararModu ? " «Kalanları Dil Modeline Sor» ile istenir." : "")
        : "Dil modeli kararı yok; kodun önerisi geçerli.";
    /* Satırın iki kaynağı: karar dil modelinden geldiyse satırın önerisi
       onundur ve kodunki kodNesne'dedir; gelmediyse öneri kodundur. */
    const kaynakCoz = (kodNesne, oneri, gerekce, kaynak, adi) => {
        if (kaynak === "dil modeli") return {
            dm: { secim: oneri, ad: adi(oneri), gerekce: gerekce },
            kod: kodNesne ? { secim: kodNesne.secim, ad: kodNesne.ad || adi(kodNesne.secim), gerekce: kodNesne.gerekce } : null,
            farkli: !!(kodNesne && kodNesne.farkli) };
        return { dm: null, farkli: false,
                 kod: { secim: oneri, ad: adi(oneri), gerekce: gerekce,
                        temel: kaynak === "satir" ? "Dayanak: satır sayımı"
                             : (kaynak === "kod" || kaynak === "hedef") ? "Dayanak: kolonun sayıları" : "Dayanak: sabit kural" } };
    };
    /* tur: "kod" | "dm"; veri: {secim, ad, gerekce, temel} ya da null;
       al(): geçerli seçim; yaz(kod): seçimi değiştirir; farkli: dil modeli
       hücresinde kodla aynı mı (null ise yazılmaz). */
    const kaynakHucresi = (tur, veri, al, yaz, farkli, yokMetni) => {
        const td = elYap("td", "pf-kay-hucre pf-kay-" + tur + "-hucre");
        if (!veri) {
            td.classList.add("bos");
            td.appendChild(elYap("div", "pf-kay-yok" + (tur === "dm" && dmSirada && !yokMetni ? " sirada" : ""),
                                 tur === "dm" ? (yokMetni || dmYokMetni) : "Kod bu bulguda öneri vermedi."));
            return td;
        }
        const ust = elYap("div", "pf-kay-ust");
        /* GEÇERSİZ SAYILAN KARAR (kodun denetiminden geçemedi): dil modelinin dediği üstü çizili
           görünür, neden geçersiz sayıldığı yazar; seçili gelen kodun önerisidir. */
        const gecersiz = tur === "dm" && veri.gecersiz;
        ust.appendChild(elYap("span", "pf-kay-cip" + (gecersiz ? " gecersiz" : ""), gecersiz ? veri.gecersiz.ad : veri.ad));
        if (gecersiz) ust.appendChild(elYap("span", "pf-kay-fark gecersiz", "Geçerli sayılmadı"));
        else if (tur === "dm" && farkli !== null && farkli !== undefined)
            ust.appendChild(elYap("span", "pf-kay-fark " + (farkli ? "farkli" : "ayni"), farkli ? "Koddan farklı" : "Kodla aynı"));
        td.appendChild(ust);
        if (gecersiz) td.appendChild(elYap("div", "pf-kay-denetim", veri.gecersiz.neden || ""));
        td.appendChild(pfGerekceYaz(elYap("div", "pf-kay-gerekce" + (veri.gerekce ? "" : " bos")),
                                    veri.gerekce || "Gerekçe verilmedi."));
        if (gecersiz) { td.classList.add("pf-kay-gecersiz"); return td; }
        if (veri.temel) td.appendChild(elYap("div", "pf-kay-temel", veri.temel));
        const alt = elYap("div", "pf-kay-alt");
        const isaret = elYap("span", "pf-kay-secili", kararModu ? "✓ Seçili" : "✓ Onaylanan");
        alt.appendChild(isaret);
        let btn = null;
        if (kararModu && typeof yaz === "function") {
            btn = elYap("button", "dg-toplu-btn pf-kay-sec", "Bunu seç");
            btn.type = "button";
            btn.setAttribute("aria-label", (tur === "dm" ? "Dil modelinin kararını seç: " : "Kodun önerisini seç: ") + veri.ad);
            btn.onclick = () => {
                if (kart.classList.contains("kilitli")) return;
                yaz(veri.secim);
                kararCiz();
            };
            alt.appendChild(btn);
        }
        td.appendChild(alt);
        kararCizenler.push(() => {
            const s = al() === veri.secim;
            td.classList.toggle("secili", s);
            isaret.hidden = !s;
            if (btn) { btn.hidden = s; btn.disabled = kart.classList.contains("kilitli"); }
        });
        return td;
    };
    /* "Seçiminiz" hücresinin altında seçimin hangi kaynaktan geldiği yazar;
       seçim satırın önerisinden (dil modelinin kararı, o yoksa kodun önerisi)
       farklıysa hücre sarı işaretlenir. varsayilan: kolon bazındaki öneri
       (Tut ya da Çıkar kolon içindir; başka kural Çıkar diyorsa Çıkar'dır). */
    const secimKaynagi = (r, td, kay, al, varsayilan, adi) => {
        const not = elYap("div", "pf-secim-kaynak");
        td.appendChild(not);
        kararCizenler.push(() => {
            const v = al();
            const dmE = !!kay.dm && !kay.dm.gecersiz && kay.dm.secim === v, kodE = !!kay.kod && kay.kod.secim === v;
            const vars = (typeof varsayilan === "function") ? varsayilan()
                : (kay.dm ? kay.dm.secim : (kay.kod || {}).secim);
            const farkli = v !== vars;
            let m, s;
            if (dmE) { m = kodE ? "dil modelinin kararı (kodla aynı)" : "dil modelinin kararı"; s = "dm"; }
            else if (kodE) { m = "kodun önerisi"; s = "kod"; }
            else if (!farkli) { m = "kolonun başka kuraldaki kararı"; s = "diger"; }
            else { m = "sizin seçiminiz"; s = "elle"; }
            /* Tut ya da Çıkar: seçim bu kuralın önerisiyle aynı ama kolonun
               önerisi başka bir kural yüzünden farklıysa bu da yazar. */
            const satirOneri = kay.dm ? kay.dm.secim : (kay.kod || {}).secim;
            if (farkli && v === satirOneri && adi) m += "; kolonun önerisi başka kural yüzünden " + adi(vars);
            not.textContent = (kararModu ? "Seçili: " : "Onaylanan: ") + m;
            not.className = "pf-secim-kaynak " + s + (farkli ? " farkli" : "");
            r.classList.toggle("pf-farkli", farkli);
        });
    };
    /* TEK TIKLA TOPLU SEÇİM: "dil modelinin kararları" ya da "kodun
       önerileri". Bir kuralın (üye kontrolün) satırlarına ya da bütün karta
       uygulanır. Dil modelinin kararı satırın önerisidir (oneri); kodun
       önerisi c.kod.secim (dil modelinden karar alınamadıysa öneri zaten
       kodundur). Tut / Çıkar kolon içindir: bütün kartta kolonun herhangi
       bir kuralı Çıkar diyorsa Çıkar; tek kuralda o kuralın dediği. */
    const kodDegeri = (c, oneri) => (c.kod && c.kod.secim) ? c.kod.secim : oneri;
    const uyeTopluSec = (u, kaynak) => {
        (u.kolonlar || []).forEach(c => {
            if (!gorunurSatir(c)) return;
            if (c.duzeltme && (c.duzeltme.secenekler || []).length > 1 && duzSecim[u.anahtar] && (c.ad in duzSecim[u.anahtar])) {
                const v = kaynak === "kod" ? kodDegeri(c, c.duzeltme.oneri) : c.duzeltme.oneri;
                if ((c.duzeltme.secenekler || []).some(o => o.kod === v)) duzSecim[u.anahtar][c.ad] = v;
            } else if (c.cozum && (c.cozum.secenekler || []).length > 1 && (c.ad in cozumSecim)) {
                const v = kaynak === "kod" ? kodDegeri(c, c.cozum.oneri) : c.cozum.oneri;
                if ((c.cozum.secenekler || []).some(o => o.kod === v)) cozumSecim[c.ad] = v;
            } else if (("karar" in c) && (c.ad in kararlar)) {
                kararlar[c.ad] = kaynak === "kod" ? kodDegeri(c, c.karar_oneri) : c.karar_oneri;
            }
        });
        (u.gruplar || []).forEach(g => {
            if (!gorunurGrup(g)) return;
            if (g.id in ayniSecim) ayniSecim[g.id] = (kaynak === "kod" && g.kod && g.kod.secim) ? g.kod.secim : g.oneri;
        });
    };
    const butunUyeler = () => {
        const cikti = [];
        (alan.kontroller || []).forEach(k => ((k.uye_kontroller && k.uye_kontroller.length) ? k.uye_kontroller : [k]).forEach(u => cikti.push(u)));
        return cikti;
    };
    const hepsiTopluSec = kaynak => {
        const uyeler = butunUyeler();
        uyeler.forEach(u => uyeTopluSec(u, kaynak));
        /* Tut / Çıkar: kolon bazında birleşik (bir kural Çıkar diyorsa Çıkar).
           Süzgeç açıkken yalnız görünen (ayrışan) satırı olan kolonlara yazılır. */
        const cik = {}, gorunen = new Set();
        uyeler.forEach(u => (u.kolonlar || []).forEach(c => {
            if (!("karar" in c) || !(c.ad in kararlar)) return;
            const v = kaynak === "kod" ? kodDegeri(c, c.karar_oneri) : c.karar_oneri;
            cik[c.ad] = cik[c.ad] || v === "cikar";
            if (gorunurSatir(c)) gorunen.add(c.ad);
        }));
        Object.keys(cik).filter(a => gorunen.has(a)).forEach(a => { kararlar[a] = kaynak === "kod" ? (cik[a] ? "cikar" : "tut") : (kararOneri[a] || (cik[a] ? "cikar" : "tut")); });
    };
    /* Üyede kodun önerisi dil modelinin kararından farklı kaç satır var. */
    const uyeFarkSayisi = u => (u.kolonlar || []).filter(c => c.kod && c.kod.farkli).length
        + (u.gruplar || []).filter(g => g.kod && g.kod.farkli).length;
    const uyeDmVar = u => (u.kolonlar || []).some(c => c.kod) || (u.gruplar || []).some(g => g.kod);
    const uyeKurtarSayisi = u => (u.kolonlar || []).filter(kurtarMi).length;
    const topluDugmeler = (not, dmSec, kodSec, fark, suzulmusNot) => {
        const ust = elYap("div", "pf-toplu pf-toplu-kaynak");
        ust.appendChild(suzgecNotu(elYap("span", "pf-toplu-not"), not, suzulmusNot || not));
        const b1 = elYap("button", "dg-toplu-btn pf-toplu-dm", "Dil Modelinin Kararlarını Seç");
        const b2 = elYap("button", "dg-toplu-btn pf-toplu-kod", "Kodun Önerilerini Seç");
        [[b1, dmSec], [b2, kodSec]].forEach(([b, f]) => {
            b.type = "button";
            b.onclick = () => { if (kart.classList.contains("kilitli")) return; f(); kararCiz(); };
            ust.appendChild(b);
        });
        ust.appendChild(elYap("span", "pf-toplu-fark", fark
            ? ftBinlik(fark) + " yerde ikisi farklı."
            : "İkisi her yerde aynı."));
        kararCizenler.push(() => { b1.disabled = b2.disabled = kart.classList.contains("kilitli"); });
        return ust;
    };
    /* Kuraldaki seçim isteyen bulgu sayısı: toplam, dil modelinin karar
       verdiği ve kodun önerisinden farklı olan. */
    const uyeSecimSay = u => {
        let toplam = 0, dm = 0;
        (u.kolonlar || []).forEach(c => {
            const kay = c.duzeltme ? (c.duzeltme.kaynak || "")
                : (c.cozum && (c.cozum.secenekler || []).length > 1) ? (c.cozum.kaynak || "")
                : u.sonuc === "karar" ? (c.karar_kaynak || "") : null;
            if (kay === null) return;
            toplam++;
            if (kay === "dil modeli") dm++;
        });
        let gerekmez = 0;
        (u.gruplar || []).forEach(g => {
            /* Adayı ikiden az olan grupta seçim yoktur (bkz. pfAyniTablosu). */
            if (g.aday !== undefined && g.aday !== null && Number(g.aday) < 2) { gerekmez++; return; }
            toplam++;
            if (g.kaynak === "dil modeli") dm++;
        });
        /* sorulmaz: kod sayılara bakıp «Tut» dediği için dil modeline hiç sorulmayan bulgular */
        return { toplam: toplam, dm: dm, fark: uyeFarkSayisi(u), gerekmez: gerekmez,
                 kurtar: uyeKurtarSayisi(u), sorulmaz: (u.kolonlar || []).filter(c => c.dm_sorulmaz).length };
    };
    /* KARAR ÖZETİ (Kontroller tablosunun üstünde): iki kaynağın ne olduğu,
       sayılar, dil modeli kararlarının ilerlemesi, bütün kurallarda tek
       tıkla seçim ve seçimlerin öneriden farkı. Kural kural döküm kapalı
       gelir (açılır kutu). */
    let oz = null;
    if (kararOgeSayisi) {
        oz = elYap("div", "pf-oneri-ozet pf-karar-ozeti");
        const gs = alan.gorus || {};
        const ozBas = elYap("div", "pf-oneri-ozet-bas");
        ozBas.appendChild(elYap("b", "", "Karar Özeti"));
        ozBas.appendChild(elYap("span", "pf-oneri-ozet-not", kararModu
            ? "Her bulguda bir karar seçili gelir. Satırı açınca kodun önerisi, dil modelinin kararı ve seçiminiz yan yana durur."
            : "Satırı açınca kodun önerisi, dil modelinin kararı ve onaylanan karar yan yana durur."));
        oz.appendChild(ozBas);
        /* İki kaynak: kim neye bakar (kartın her yerinde aynı iki rozet). */
        const lej = elYap("div", "pf-kay-lejant");
        const lejSatir = (tur, metin) => {
            const s = elYap("div", "pf-kay-lejant-satir");
            s.appendChild(pfKayRozet(tur));
            s.appendChild(elYap("span", "", metin));
            lej.appendChild(s);
        };
        lejSatir("kod", "Kodun önerisi. Kolonun yalnız sayılarına bakar: bulgu ve hedef oranı. Tablolarda «Kodun Önerisi» sütunundadır.");
        if (dmKullanildi)
            lejSatir("dm", "Dil modelinin kararı. Kodun sayıyla cevaplayamadığı sorularda kolonun anlamına bakar (tahmin anında biliniyor mu, -1 ya da 0 gerçek değer mi, hangi kolon kalsın gibi). Tablolarda «Dil Modelinin Kararı» sütunundadır; o kurallarda seçili gelen budur. Sayıyla karar verilebilen «Tut / Çıkar» kurallarında kararı kod verir; dil modeline sorulmaz.");
        oz.appendChild(lej);
        /* Sayılar: seçim isteyen bulgu, dil modelinin karar verdiği, kodla
           aynı, koddan farklı, karar alınamayan. Fark sayısı karttaki
           satırlardan sayılır (toplu seçim düğmesinin yanındakiyle aynı). */
        const kartSay = butunUyeler().reduce((t, u) => {
            const x = uyeSecimSay(u);
            return { toplam: t.toplam + x.toplam, dm: t.dm + x.dm, fark: t.fark + x.fark,
                     kurtar: t.kurtar + x.kurtar, sorulmaz: t.sorulmaz + x.sorulmaz };
        }, { toplam: 0, dm: 0, fark: 0, kurtar: 0, sorulmaz: 0 });
        const kartFark = kartSay.fark, kartKurtar = kartSay.kurtar, kartSorulmaz = kartSay.sorulmaz;
        let farkKutu = null;       // "Koddan farklı karar" kutucuğu: süzgecin kısayolu
        if (dmKullanildi) {
            /* Sayılar KARTTAKİ BULGULARDAN (satırlar ve gruplar) sayılır; alttaki
               süzgecin ve toplu seçim düğmelerinin saydığıyla aynıdır. Sunucunun
               sayımı (alan.gorus) dil modeline SORULAN her şeyi sayar: «0, boş
               yerine mi yazılmış» diye sorulup bulgu ÇIKMAYAN kolonlar da
               içindedir; kutucukta o sayı durunca «765 bulgu» yazıp altında 71
               bulgu gösteriyordu. Sunucu sayımı yalnız sıradaki (henüz
               sorulmamış) kararların sayısı için kullanılır. */
            const alinan = kartSay.dm, toplam = kartSay.toplam;
            const gsuz = (dmSirada && gs.gorussuz != null) ? Number(gs.gorussuz) : Math.max(0, toplam - alinan - kartSorulmaz);
            const sayilar = elYap("div", "pf-ozet-sayilar pf-gorus-ozet" + (kartFark ? " farkli" : ""));
            const sayi = (deger, etiket, sinif) => {
                const k = elYap("div", "pf-ozet-sayi" + (sinif ? " " + sinif : ""));
                k.appendChild(elYap("div", "pf-ozet-sayi-deger", ftBinlik(deger)));
                k.appendChild(elYap("div", "pf-ozet-sayi-etiket", etiket));
                sayilar.appendChild(k);
                return k;
            };
            sayi(toplam, "Seçim isteyen bulgu", "");
            sayi(alinan, "Dil modeli karar verdi", "dm");
            sayi(Math.max(0, alinan - kartFark), "Kodla aynı karar", "");
            farkKutu = sayi(kartFark, "Koddan farklı karar", kartFark ? "fark" : "");
            /* Kod «Tut» dediyse dil modeline sorulmaz: «karar alınmadı» sayısına girmez, ayrı yazar. */
            if (kartSorulmaz) sayi(kartSorulmaz, "Kararı kod verdi (sayısal kural), dil modeline sorulmadı", "");
            sayi(gsuz, dmSirada ? "Sırada, dil modeli kararı bekleniyor" : "Karar alınmadı, kodun önerisi seçili", gsuz ? "eksik" : "");
            oz.appendChild(sayilar);
        } else if (gs.hata && Number(gs.oge) > 0) {
            oz.appendChild(elYap("div", "pf-oneri-ozet-not pf-gorus-ozet farkli",
                "Dil modeline ulaşılamadı; " + ftBinlik(gs.oge) + " bulguda karar alınamadı. Kodun önerileri seçili. «Boş Yerine Sıfır Yazılmış» kuralı çalışmadı. Aşağıdaki düğmeyle yeniden sorabilirsiniz."));
        } else {
            oz.appendChild(elYap("div", "pf-oneri-ozet-not pf-gorus-ozet",
                "Dil modeli kararı alınmadı; her bulguda kodun önerisi seçili gelir."));
        }
        /* Karar alınamayan bulgu kaldıysa: kendiliğinden tamamlanır (ilerleme şeridi). */
        /* GEREKÇESİ EKSİK KARAR da tamamlanır (gs.tekrar): dil modeli seçimi
           yazıp gerekçeyi yazmadıysa karar geçerlidir ama gerekçesi yeniden
           istenir (sunucu: akis_faz02.GEREKCE_TEKRAR kez). */
        const gsuzK = Number(gs.gorussuz != null ? gs.gorussuz : 0), tekrarK = Number(gs.tekrar || 0);
        const kalanKarar = gsuzK + tekrarK;
        const kalanMetni = [gsuzK ? "Kalan " + ftBinlik(gsuzK) + " bulguda kodun önerisi seçili." : "",
            tekrarK ? ftBinlik(tekrarK) + " karar denetimden geçemedi (gerekçe yok, gerekçe seçimle ya da ölçümle çelişiyor, ya da aynı bulguya farklı karar); yeniden sorulacak." : ""]
            .filter(Boolean).join(" ");
        if (Number(gs.gerekcesiz || 0) > 0 && !tekrarK)
            oz.appendChild(elYap("div", "pf-oneri-ozet-not pf-gerekcesiz-not", ftBinlik(gs.gerekcesiz)
                + " kararda dil modeli gerekçesini yazmadı (yeniden soruldu, yine yazmadı); o satırlarda «gerekçe yazmadı» notu görünür."));
        /* GEÇERSİZ SAYILAN KARARLAR: kodun denetiminden geçemeyen ve yeniden sorulduğu halde düzelmeyen. */
        if (Number(gs.gecersiz || 0) > 0)
            oz.appendChild(elYap("div", "pf-oneri-ozet-not pf-gecersiz-not", ftBinlik(gs.gecersiz)
                + " kararda dil modelinin kararı geçerli sayılmadı (gerekçe yazmadı, gerekçesi seçimiyle ya da kodun ölçümüyle çelişti, ya da bulgusu aynı olan kardeş kolona farklı karar verdi). O satırlarda kodun önerisi seçili gelir; dil modelinin ne dediği satırda yazar."));
        if (!(kalanKarar > 0)) PF_DEVAM.t0 = 0;          // kararlar tamam: süre sayacı sıfırlanır
        if (kararModu && kalanKarar > 0 && !alan.eski_uyari) {
            const serit = elYap("div", "pf-devam");
            const metin = elYap("span", "pf-devam-metin", "");
            const dugme = elYap("button", "dg-toplu-btn pf-devam-btn", "");
            dugme.type = "button";
            /* KARARLAR EKSİKKEN ONAY AÇILMAZ: dil modeli bazı bulgularda yanıt vermediyse kullanıcı ya
               yeniden sorar ya da o bulgularda kodun önerisiyle devam etmeyi AÇIKÇA seçer. */
            const kodBtn = elYap("button", "dg-toplu-btn pf-devam-kod", "Kalan " + ftBinlik(gsuzK) + " Bulguda Kodun Önerisiyle Devam Et");
            kodBtn.type = "button";
            kodBtn.hidden = true;
            let tik = null;                 // süren isteğin saniye sayacı (kart donmuş görünmesin)
            serit.append(metin, dugme, kodBtn);
            oz.appendChild(serit);
            const toplamK = Number(gs.oge || 0), alinanK = Number(gs.alinan || 0);
            const sayac = ftBinlik(alinanK) + " / " + ftBinlik(toplamK);
            const dur = neden => {
                if (tik) { clearInterval(tik); tik = null; }
                PF_DEVAM.t0 = 0;
                kart.classList.remove("pf-karar-aliyor");
                serit.classList.remove("suruyor");
                const onayAcik = gsuzK === 0 || PF_DEVAM.kodla === true;
                metin.textContent = (neden ? neden + " " : "") + "Dil modeli kararı alınan bulgu: " + sayac
                    + ". " + (onayAcik ? kalanMetni
                        : ftBinlik(gsuzK) + " bulguda dil modelinden yanıt alınamadı. Onay kapalı: ya yeniden sorun ya da o bulgularda kodun önerisiyle devam etmeyi seçin."
                          + (tekrarK ? " " + ftBinlik(tekrarK) + " karar da yeniden sorulacaktı." : ""));
                dugme.textContent = "Kalanları Dil Modeline Sor";
                dugme.onclick = () => { PF_DEVAM.durdu = false; PF_DEVAM.bosTur = 0; PF_DEVAM.hata = ""; PF_DEVAM.kodla = false; baslat(); };
                kart.querySelectorAll("button.secim-onay, button.pf-asama-btn").forEach(b => { b.disabled = !onayAcik; });
                kodBtn.hidden = onayAcik;
                kodBtn.onclick = () => {
                    PF_DEVAM.kodla = true;
                    kodBtn.hidden = true;
                    kart.querySelectorAll("button.secim-onay, button.pf-asama-btn").forEach(b => { b.disabled = false; });
                    metin.textContent = "Dil modeli kararı alınan bulgu: " + sayac + ". Kalan " + ftBinlik(gsuzK) + " bulguda kodun önerisi seçili (sizin seçiminizle); onaylayabilirsiniz.";
                };
            };
            /* f'yi sohbet isteği (ve istenirse süren karar isteği) bitince çalıştırır;
               kart o sırada ekrandan kalktıysa ya da kilitlendiyse hiç çalıştırmaz. */
            const bosken = (f, ucagiBekle) => {
                if (!kart.isConnected || kart.classList.contains("kilitli")) return;
                if (mesgul || (ucagiBekle && PF_DEVAM.ucakta > 0)) { setTimeout(() => bosken(f, ucagiBekle), 400); return; }
                f();
            };
            const baslat = () => {
                kart.classList.add("pf-karar-aliyor");
                serit.classList.add("suruyor");
                /* Soru sayısı görünen bulgu sayısından büyük olabilir: «0 gerçek bir değer mi» sorusu her
                   kolon için sorulur, yalnız «boş yerine yazılmış» çıkanlar bulgu olur. */
                const sifirNot = Number(gs.sifir_aday || 0) > 0 ? " (soruların " + ftBinlik(gs.sifir_aday) + " tanesi «0 gerçek bir değer mi» sorusu; bulgu sayısına yalnız boş yerine yazılmış çıkanlar girer)" : "";
                const suren = "Dil modeli kararları alınıyor: " + sayac + sifirNot
                    + (tekrarK ? " (" + ftBinlik(tekrarK) + " karar denetimden geçemedi, yeniden soruluyor)" : "")
                    + (PF_DEVAM.bosTur === 1 ? ". Önceki istek yeni karar getirmedi; kalanlar 4'erli soruluyor"
                       : PF_DEVAM.bosTur >= 2 ? ". Önceki istekler yeni karar getirmedi; kalanlar teker teker soruluyor" : "")
                    + ". Bitince kart yenilenir; o zamana kadar seçim ve onay kapalıdır.";
                metin.textContent = suren;
                /* SAYAÇ: istek dakikalar sürebilir; kart donmuş görünmesin diye geçen süre yazar. Süre KENDİ
                   SATIRINDADIR ve baştan yazılır: her saniye değişen yazı şeridin yüksekliğini değiştirip
                   altındaki her şeyi oynatmasın. */
                /* TOPLAM SÜRE: kararlar art arda isteklerle alınır ve kart her istekte yenilenir; sayaç
                   istekten isteğe SIFIRLANMAZ (başlangıç PF_DEVAM.t0'da durur; durunca ya da bitince silinir). */
                if (!PF_DEVAM.t0) PF_DEVAM.t0 = Date.now();
                const t0 = PF_DEVAM.t0;
                const sureYaz = sn => " Geçen süre " + (sn >= 60 ? Math.floor(sn / 60) + " dk " : "") + (sn % 60) + " sn (kararlar parça parça alınır; sayı her parçada artar).";
                const sureEl = elYap("span", "pf-devam-sure", sureYaz(Math.round((Date.now() - t0) / 1000)));
                metin.appendChild(sureEl);
                if (tik) clearInterval(tik);
                tik = setInterval(() => {
                    if (!kart.isConnected || !serit.classList.contains("suruyor") || !sureEl.isConnected) { clearInterval(tik); tik = null; return; }
                    sureEl.textContent = sureYaz(Math.round((Date.now() - t0) / 1000));
                }, 1000);
                dugme.textContent = "Durdur";
                dugme.onclick = () => {
                    PF_DEVAM.durdu = true;
                    dugme.disabled = true;
                    metin.textContent = "Durduruluyor; süren istek bitince kart yenilenir (" + sayac + ").";
                };
                kart.querySelectorAll("button.secim-onay, button.pf-asama-btn").forEach(b => { b.disabled = true; });
                bosken(() => {
                PF_DEVAM.ucakta++;
                fetch(getWebAppBackendUrl("profil_karar_devam"), {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(ftKimlikGovdesi({}))
                })
                .then(r => r.json())
                .then(d => { PF_DEVAM.ucakta = Math.max(0, PF_DEVAM.ucakta - 1); bosken(() => {
                    if (d && d.tamam === true && d.secim_alani && d.secim_alani.tip === "profil") {
                        PF_DEVAM.bosTur = Number((d.sayim || {}).yeni || 0) > 0 ? 0 : PF_DEVAM.bosTur + 1;
                        PF_DEVAM.hata = "";
                        const yeni = profilKartiEkle(d.secim_alani, blok, true);
                        if (yeni && kart.parentNode) { kart.parentNode.insertBefore(yeni, kart); kart.remove(); }
                    } else {
                        PF_DEVAM.hata = (d && d.hata) || "Dil modelinden yanıt alınamadı.";
                        dugme.disabled = false;
                        dur(PF_DEVAM.hata);
                    }
                }); })
                .catch(() => {
                    PF_DEVAM.ucakta = Math.max(0, PF_DEVAM.ucakta - 1);
                    if (!kart.isConnected) return;
                    PF_DEVAM.hata = "Dil modeline ulaşılamadı.";
                    dugme.disabled = false;
                    dur(PF_DEVAM.hata);
                });
                }, true);
            };
            /* Kendiliğinden sürer; durdurulduysa, iki istek üst üste yeni
               karar getirmediyse ya da dil modeline hiç ulaşılamadıysa bekler. */
            /* Üç boş istek: 10'lu, 4'lü ve tekli parçalarla soruldu (sunucu boş istekten sonra parçayı küçültür). */
            const kendiliginden = !PF_DEVAM.durdu && PF_DEVAM.bosTur < 3 && !PF_DEVAM.hata
                && (alinanK > 0 || !gs.hata);
            kartHazir.push(() => (kendiliginden ? baslat() : dur(PF_DEVAM.hata
                || (PF_DEVAM.bosTur >= 3 ? "Dil modeli son üç istekte (10'lu, 4'lü ve tekli soruldu) yeni karar vermedi." : ""))));
        }
        /* TEK SÜZGEÇ, EN ÜSTTE: "yalnız kod ile dil modelinin ayrıştığı
           bulgular". Açıkken kartın tamamında yalnız ayrışan satırlar ve
           gruplar kalır; ayrışma olmayan kural kutuları, kontroller ve kesim
           başlıkları gizlenir, ayrışma olan kontroller açılır. Gizlenen
           bulguların seçimi değişmez ve onayda yine gönderilir. Önceden
           yalnız çok satırlı, ayrışma olan kuralın içinde ayrı ayrı vardı. */
        if (dmKullanildi && kartFark > 0) {
            /* Göze çarpsın diye kendi şeridinde, iki seçenekli düğme çifti
               (önceden küçük bir onay kutusuydu, gözden kaçıyordu). Ayrıca
               "Koddan farklı karar" kutucuğu da aynı süzgeci açıp kapatır. */
            const sz = elYap("div", "pf-suzgec");
            sz.setAttribute("role", "group");
            sz.setAttribute("aria-label", "Gösterilecek bulgular");
            sz.appendChild(elYap("span", "pf-suzgec-ad", "Gösterilecek bulgular"));
            const secenekler = elYap("div", "pf-suzgec-secenekler");
            const dugme = (sinif, metin, adet) => {
                const d = elYap("button", "pf-suzgec-btn " + sinif);
                d.type = "button";
                d.appendChild(elYap("span", "pf-suzgec-btn-ad", metin));
                d.appendChild(elYap("span", "pf-suzgec-adet", ftBinlik(adet)));
                secenekler.appendChild(d);
                return d;
            };
            const hepsiBtn = dugme("pf-suzgec-hepsi", "Bütün bulgular", kartSay.toplam);
            const farkBtn = dugme("pf-suzgec-fark", "Yalnız kod ile dil modelinin ayrıştığı bulgular", kartFark);
            /* ASIL SORU: kod sayılara bakıp «Çıkar» dedi, dil modeli anlamına bakıp «Tut» dedi mi? */
            const kurtarBtn = kartKurtar > 0 ? dugme("pf-suzgec-kurtar", "Kod «Çıkar», dil modeli «Tut» dedi", kartKurtar) : null;
            sz.appendChild(secenekler);
            const ipucuKapali = "Kod ile dil modeli " + ftBinlik(kartFark) + " bulguda farklı karar verdi. İkinci seçenek yalnız onları gösterir.";
            const ipucuAcik = "Öteki bulgular gizli; seçimleri değişmez, onayda onlar da gönderilir. Toplu seçim düğmeleri yalnız görünenlere uygulanır.";
            const ipucu = elYap("div", "pf-suzgec-ipucu", ipucuKapali);
            sz.appendChild(ipucu);
            oz.appendChild(sz);
            /* Kısayol: "Koddan farklı karar" kutucuğu. */
            let kisayol = null;
            if (farkKutu) {
                farkKutu.classList.add("pf-ozet-sayi-tikla");
                farkKutu.setAttribute("role", "button");
                farkKutu.tabIndex = 0;
                kisayol = elYap("div", "pf-ozet-sayi-ek", "");
                farkKutu.appendChild(kisayol);
            }
            const mesgul = () => kart.classList.contains("pf-karar-aliyor");
            const ipucuKurtar = "Yalnız kodun sayılara bakıp «Çıkar» dediği, dil modelinin kolonun anlamına bakıp «Tut» dediği bulgular görünür. Öteki bulgular gizli; seçimleri değişmez, onayda onlar da gönderilir.";
            const suzgecUygula = mod => {
                const kurtar = mod === "kurtar" && !!kurtarBtn;
                const acik = !!mod;
                PF_SUZGEC.fark = acik;
                PF_SUZGEC.kurtar = kurtar;
                kart.classList.toggle("pf-yalniz-fark", acik);
                kart.classList.toggle("pf-yalniz-kurtar", kurtar);
                hepsiBtn.classList.toggle("secili", !acik);
                farkBtn.classList.toggle("secili", acik && !kurtar);
                hepsiBtn.setAttribute("aria-pressed", acik ? "false" : "true");
                farkBtn.setAttribute("aria-pressed", acik && !kurtar ? "true" : "false");
                if (kurtarBtn) { kurtarBtn.classList.toggle("secili", kurtar); kurtarBtn.setAttribute("aria-pressed", kurtar ? "true" : "false"); }
                ipucu.textContent = kurtar ? ipucuKurtar : acik ? ipucuAcik : ipucuKapali;
                if (farkKutu) {
                    farkKutu.classList.toggle("secili", acik);
                    farkKutu.setAttribute("aria-pressed", acik ? "true" : "false");
                    kisayol.textContent = acik ? "Bütün bulguları göster" : "Yalnız bunları göster";
                }
                /* Dar süzgeçte görünen bulgu sayısı kuraldan kurala başkadır: yazıdan sayı çıkarılır. */
                suzgecEtiketleri.forEach(([el, normal, suzulmus]) => { el.textContent = !acik ? normal : kurtar ? String(suzulmus).replace(/görünen [\d.]+ bulgu/, "görünen bulgu") : suzulmus; });
                if (acik) farkAcicilar.forEach(f => f());
            };
            hepsiBtn.onclick = () => { if (!mesgul()) suzgecUygula(false); };
            farkBtn.onclick = () => { if (!mesgul()) suzgecUygula(true); };
            if (kurtarBtn) kurtarBtn.onclick = () => { if (!mesgul()) suzgecUygula("kurtar"); };
            if (farkKutu) {
                farkKutu.onclick = () => { if (!mesgul()) suzgecUygula(!PF_SUZGEC.fark); };
                farkKutu.onkeydown = e => {
                    if (e.key !== "Enter" && e.key !== " ") return;
                    e.preventDefault();
                    farkKutu.onclick();
                };
            }
            /* İlk çizim kapalı görünümle; önceki kartta açık bırakıldıysa
               kart sayfaya eklenince yeniden açılır. */
            const onceAcik = PF_SUZGEC.fark;
            suzgecUygula(false);
            PF_SUZGEC.fark = onceAcik;
            const onceKurtar = PF_SUZGEC.kurtar;
            kartHazir.push(() => { if (PF_SUZGEC.fark) suzgecUygula(onceKurtar ? "kurtar" : true); });
        }
        if (kararModu && dmKullanildi)
            oz.appendChild(topluDugmeler("Bütün kurallarda tek tıkla:", () => hepsiTopluSec("dm"), () => hepsiTopluSec("kod"), kartFark,
                                         "Yalnız görünen " + ftBinlik(kartFark) + " bulguda tek tıkla:"));
        const farkSatir = elYap("div", "pf-oneri-fark");
        const farkMetin = elYap("span", "", "");
        farkSatir.appendChild(farkMetin);
        const oneriAdi = dmKullanildi ? "dil modelinin kararından" : "kodun önerisinden";
        if (kararModu) {
            const geri = suzgecNotu(elYap("button", "dg-toplu-btn"), "Hepsini Önerilere Döndür", "Görünenleri Önerilere Döndür");
            geri.type = "button";
            geri.onclick = () => {
                if (kart.classList.contains("kilitli")) return;
                if (suzgecAcik()) {
                    /* Süzgeç açık: yalnız görünen bulgular öneriye döner. */
                    butunUyeler().forEach(u => {
                        (u.kolonlar || []).filter(gorunurSatir).forEach(c => {
                            if (c.duzeltme && duzOneri[u.anahtar] && (c.ad in duzOneri[u.anahtar])) duzSecim[u.anahtar][c.ad] = duzOneri[u.anahtar][c.ad];
                            else if (c.cozum && (c.ad in cozumOneri)) cozumSecim[c.ad] = cozumOneri[c.ad];
                            else if (("karar" in c) && (c.ad in kararOneri)) kararlar[c.ad] = kararOneri[c.ad];
                        });
                        (u.gruplar || []).filter(gorunurGrup).forEach(g => { if (g.id in ayniOneri) ayniSecim[g.id] = ayniOneri[g.id]; });
                    });
                    kararCiz();
                    return;
                }
                Object.keys(kararOneri).forEach(a => { kararlar[a] = kararOneri[a]; });
                Object.keys(ayniOneri).forEach(g => { ayniSecim[g] = ayniOneri[g]; });
                Object.keys(duzOneri).forEach(a => Object.keys(duzOneri[a]).forEach(c => { duzSecim[a][c] = duzOneri[a][c]; }));
                Object.keys(cozumOneri).forEach(a => { cozumSecim[a] = cozumOneri[a]; });
                kararCiz();
            };
            farkSatir.appendChild(geri);
            kararCizenler.push(() => {
                const f = farkSayisi();
                geri.hidden = !f;
                geri.disabled = kart.classList.contains("kilitli");
            });
        }
        kararCizenler.push(() => {
            const f = farkSayisi();
            farkSatir.classList.toggle("farkli", f > 0);
            farkMetin.textContent = kararModu
                ? (f ? "Seçimleriniz " + ftBinlik(f) + " yerde " + oneriAdi + " farklı." : "Seçimlerinizin hepsi seçili gelen öneriyle aynı.")
                : (f ? "Onaylanan kararlar " + ftBinlik(f) + " yerde " + oneriAdi + " farklı." : "Onaylanan kararların hepsi öneriyle aynı.");
        });
        oz.appendChild(farkSatir);
        /* Kural kural döküm (kapalı gelir). */
        const liste = elYap("ul", "pf-oneri-liste");
        const sayimMetni = (sayac, adi) => Object.keys(sayac).sort((a, b) => sayac[b] - sayac[a])
            .map(kod => adi(kod) + " " + ftBinlik(sayac[kod])).join(", ");
        if (tcKolon.size) {
            const sayac = {};
            tcKolon.forEach(x => { sayac[x.oneri] = (sayac[x.oneri] || 0) + 1; });
            const li = elYap("li");
            metinYaz(li, "**Tut ya da Çıkar:** " + ftBinlik(tcKolon.size) + " kolon. Seçili gelen: "
                + sayimMetni(sayac, kod => kod === "cikar" ? "Çıkar" : "Tut") + ".");
            liste.appendChild(li);
        }
        duzKontrol.forEach(d => {
            const sayac = {};
            d.kolonlar.forEach(c => { sayac[c.duzeltme.oneri] = (sayac[c.duzeltme.oneri] || 0) + 1; });
            const sec = [];
            d.kolonlar.forEach(c => (c.duzeltme.secenekler || []).forEach(o => { if (!sec.some(x => x.kod === o.kod)) sec.push(o); }));
            const li = elYap("li");
            metinYaz(li, "**" + d.k.ad + ":** " + ftBinlik(d.kolonlar.length) + (d.k.birim === "satır" ? " satır grubu" : " kolon")
                + ". Seçili gelen: " + sayimMetni(sayac, kod => secenekAdi(sec, kod)) + ".");
            liste.appendChild(li);
        });
        if (cozumSatir.length) {
            const sayac = {};
            const sec = [];
            cozumSatir.forEach(({ c }) => {
                sayac[c.cozum.oneri] = (sayac[c.cozum.oneri] || 0) + 1;
                (c.cozum.secenekler || []).forEach(o => { if (!sec.some(x => x.kod === o.kod)) sec.push(o); });
            });
            const li = elYap("li");
            metinYaz(li, "**Üretime girmeyen kolonların çözümü:** " + ftBinlik(cozumSatir.length) + " kolon. Seçili gelen: "
                + sayimMetni(sayac, kod => secenekAdi(sec, kod)) + ".");
            liste.appendChild(li);
        }
        grupKontrol.forEach(k => {
            const li = elYap("li");
            metinYaz(li, "**" + k.ad + ":** " + ftBinlik(k.gruplar.length) + " grup; her grupta kalacak kolon seçili.");
            liste.appendChild(li);
        });
        if (liste.children.length) {
            const dk = document.createElement("details");
            dk.className = "pf-dokum";
            const ds = document.createElement("summary");
            ds.textContent = "Kural kural döküm";
            dk.append(ds, liste);
            oz.appendChild(dk);
        }
    }

    /* Türler */
    const tr = alan.turler || {};
    const turParca = [["sayısal", "sayısal"], ["kategorik", "kategorik"], ["tarih", "tarih"]]
        .filter(([a]) => Number(tr[a] || 0) > 0)
        .map(([a, ad]) => ftBinlik(tr[a]) + " " + ad);
    if (turParca.length) {
        const ts = elYap("div", "pf-satir");
        ts.appendChild(elYap("span", "pf-satir-ad", "Türler"));
        ts.appendChild(elYap("span", "", turParca.join(" · ")));
        analiz.appendChild(ts);
    }

    /* Eksik değer dağılımı */
    const e = alan.eksik || {};
    const es = alan.eksik_esik || {};
    const azY = pfYuzde(es.az), asY = pfYuzde(es.asiri);
    /* "%5 ile sınır arası" dar bantlara bölünür (eksik_bant); eski profilde
       tek banttır. Renk tek tonun açıktan koyuya basamaklarıdır. */
    const bantlar = (alan.eksik_bant || []).filter(b => b && b.ust > b.alt);
    const bantToplam = bantlar.reduce((t, b) => t + Number(b.n || 0), 0);
    /* Dilim: [anahtar, ad, kolon sayısı, alt sınır (hariç), üst sınır (dahil)]. */
    const araDilim = (bantlar.length > 1 && bantToplam === Number(e.orta || 0))
        ? bantlar.map((b, i) => ["bant" + Math.min(4, Math.round((i + 1) * 4 / bantlar.length)),
                                 pfYuzde(b.alt) + " ile " + pfYuzde(b.ust) + " arası", Number(b.n || 0), Number(b.alt), Number(b.ust)])
        : [["orta", azY + " ile " + asY + " arası", Number(e.orta || 0), Number(es.az), Number(es.asiri)]];
    const dilimler = [
        ["yok", "Eksik yok", Number(e.yok || 0), -1, 0],
        ["az", azY + " ve altı", Number(e.az || 0), 0, Number(es.az)]
    ].concat(araDilim, [["asiri", asY + " üstü", Number(e.asiri || 0), Number(es.asiri), 2]]);
    const top = dilimler.reduce((t, d) => t + d[2], 0);
    const eb = elYap("div", "pf-bolum");
    const ebBas = elYap("div", "pf-bolum-bas");
    ebBas.appendChild(elYap("span", "pf-bolum-ad", "Eksik Değer Oranına Göre Kolonlar"));
    eb.appendChild(ebBas);
    if (top > 0) {
        const cubuk = elYap("div", "pf-cubuk");
        cubuk.setAttribute("role", "img");
        cubuk.setAttribute("aria-label", dilimler.map(d => d[1] + ": " + ftBinlik(d[2]) + " kolon").join(", "));
        /* PAYLAR HESAPTAN: her bandın payı = banttaki kolon / incelenen kolon;
           sabit bir sayı yoktur. ÇUBUK GENİŞLİĞİ: payı küçük bant (ör. %0,77)
           birebir oranla çizilince görünmüyor, geri kalan tek renk dev bir
           şerit oluyordu. Kolonu olan her bant en az CUBUK_EN_AZ genişlikte
           çizilir ve içinde GERÇEK payı yazar; kalan genişlik öteki bantlara
           paylarıyla orantılı dağıtılır. Kolonu olmayan bant çizilmez. Çubuk
           tabloyla aynı genişliktedir. */
        const payi = n => pfYuzde(n / top);
        const CUBUK_EN_AZ = 0.10;
        const dolu = dilimler.filter(d => d[2] > 0);
        const kucuk = dolu.filter(d => d[2] / top < CUBUK_EN_AZ);
        const buyukToplam = dolu.filter(d => d[2] / top >= CUBUK_EN_AZ).reduce((t, d) => t + d[2], 0);
        const kalanGenislik = Math.max(0, 1 - kucuk.length * CUBUK_EN_AZ);
        /* BANDA TIKLAYINCA O BANTTAKİ KOLONLAR: çubuktaki dilim ya da tablodaki
           satır tıklanınca tablonun altında küçük bir liste açılır (kolon, eksik
           oranı, eksik satır); aynı banda yeniden tıklanınca kapanır. */
        const eksikKol = Array.isArray(alan.eksik_kolonlar) ? alan.eksik_kolonlar : null;
        let acikBant = null;
        const bantTik = [];           // [anahtar, öğe]
        const liste = elYap("div", "pf-eksik-liste");
        liste.hidden = true;
        const bantAc = d => {
            const [a, ad, n, alt, ust] = d;
            acikBant = (acikBant === a) ? null : a;
            bantTik.forEach(([k, el]) => { el.classList.toggle("secili", k === acikBant); el.setAttribute("aria-expanded", k === acikBant ? "true" : "false"); });
            liste.textContent = "";
            liste.hidden = !acikBant;
            if (!acikBant) return;
            const bas = elYap("div", "pf-eksik-liste-bas");
            bas.appendChild(elYap("b", "", ad));
            bas.appendChild(elYap("span", "", ftBinlik(n) + " kolon, kolonların " + payi(n)));
            const kapat = elYap("button", "dg-toplu-btn pf-eksik-kapat", "Kapat");
            kapat.type = "button";
            kapat.onclick = () => bantAc(d);
            bas.appendChild(kapat);
            liste.appendChild(bas);
            if (a === "yok") {
                liste.appendChild(elYap("div", "pf-eksik-liste-not", n
                    ? "Bu " + ftBinlik(n) + " kolonun hiçbir satırı boş değil; listelenecek eksik değer yok."
                    : "Bu bantta kolon yok."));
                return;
            }
            if (!eksikKol) {
                liste.appendChild(elYap("div", "pf-eksik-liste-not", "Kolon listesi bu kartta yok; kart yenilenince gelir."));
                return;
            }
            const kol = eksikKol.filter(x => Number(x.oran) > alt + 1e-12 && Number(x.oran) <= ust + 1e-12);
            if (!kol.length) {
                liste.appendChild(elYap("div", "pf-eksik-liste-not", "Bu bantta kolon yok."));
                return;
            }
            const dokum = kol.some(x => x.ek);
            const sar = elYap("div", "pf-eksik-liste-sar");
            const t = elYap("table", "dg-tablo pf-eksik-kolon-tablo");
            const th = elYap("tr");
            ["Kolon", "Eksik oranı", "Eksik satır"].concat(dokum ? ["Boş hücre", "Boş yerine yazılmış"] : [])
                .forEach(b => th.appendChild(elYap("th", "", b)));
            const thead = elYap("thead"); thead.appendChild(th); t.appendChild(thead);
            const tb = elYap("tbody");
            kol.forEach(x => {
                const r = elYap("tr");
                r.appendChild(kolonHucresi(x.ad, x.aciklama));
                r.appendChild(elYap("td", "pf-eksik-pay", pfYuzde(x.oran)));
                r.appendChild(elYap("td", "pf-eksik-sayi", x.satir == null ? BOS_SIMGE : ftBinlik(x.satir)));
                if (dokum) {
                    r.appendChild(elYap("td", "pf-eksik-pay", x.ek ? pfYuzde(x.bos || 0) : pfYuzde(x.oran)));
                    r.appendChild(elYap("td", "pf-eksik-pay", x.ek ? pfYuzde(x.ek) + (x.deger ? " (" + x.deger + ")" : "") : BOS_SIMGE));
                }
                tb.appendChild(r);
            });
            t.appendChild(tb);
            sar.appendChild(t);
            liste.appendChild(sar);
        };
        const tiklanir = (el, d) => {
            el.classList.add("pf-bant-tik");
            el.setAttribute("role", "button");
            el.setAttribute("tabindex", "0");
            el.setAttribute("aria-expanded", "false");
            el.onclick = () => bantAc(d);
            el.onkeydown = ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); bantAc(d); } };
            bantTik.push([d[0], el]);
        };
        dolu.forEach(d => {
            const [a, ad, n] = d;
            const p = elYap("span", "pf-dilim pf-" + a);
            const gen = (n / top < CUBUK_EN_AZ) ? CUBUK_EN_AZ : (buyukToplam ? kalanGenislik * n / buyukToplam : kalanGenislik);
            p.style.flex = "0 0 calc(" + (gen * 100).toFixed(3) + "% - 2px)";
            p.title = ad + ": " + ftBinlik(n) + " kolon (" + payi(n) + "). Kolonları görmek için tıklayın.";
            p.appendChild(elYap("span", "pf-dilim-yazi", payi(n)));
            tiklanir(p, d);
            cubuk.appendChild(p);
        });
        cubuk.classList.add("pf-cubuk-dar");
        eb.appendChild(cubuk);
        if (kucuk.length && dolu.length > kucuk.length)
            eb.appendChild(elYap("div", "pf-cubuk-not", "Payı küçük bantlar görünsün diye en az genişlikte çizildi; dilimin içindeki ve tablodaki pay gerçek paydır."));
        /* Tablo: bant, kolon sayısı, pay (çubuğun okunur karşılığı). */
        const et = elYap("table", "dg-tablo pf-eksik-tablo");
        const eth = elYap("tr");
        ["Eksik değer oranı", "Kolon sayısı", "Kolonların payı"].forEach(b => eth.appendChild(elYap("th", "", b)));
        const ethead = elYap("thead"); ethead.appendChild(eth); et.appendChild(ethead);
        const etb = elYap("tbody");
        dilimler.forEach(d => {
            const [a, ad, n] = d;
            const r = elYap("tr", "pf-eksik-satir" + (n ? "" : " sifir"));
            if (n) tiklanir(r, d);
            const adTd = elYap("td", "pf-eksik-ad");
            const adIc = elYap("span", "pf-eksik-ad-ic");
            adIc.appendChild(elYap("span", "pf-renk pf-" + a));
            adIc.appendChild(elYap("span", "", ad));
            adTd.appendChild(adIc);
            r.appendChild(adTd);
            r.appendChild(elYap("td", "pf-eksik-sayi", ftBinlik(n)));
            r.appendChild(elYap("td", "pf-eksik-pay", payi(n)));
            etb.appendChild(r);
        });
        const etop = elYap("tr", "pf-eksik-toplam");
        etop.appendChild(elYap("td", "pf-eksik-ad", "Toplam"));
        etop.appendChild(elYap("td", "pf-eksik-sayi", ftBinlik(top)));
        etop.appendChild(elYap("td", "pf-eksik-pay", pfYuzde(1)));
        etb.appendChild(etop);
        et.appendChild(etb);
        eb.appendChild(et);
        eb.appendChild(elYap("div", "pf-cubuk-not pf-bant-ipucu", "Bir banda (çubukta ya da tabloda) tıklayınca o banttaki kolonlar ve eksik oranları açılır."));
        eb.appendChild(liste);
        /* Boş sayımına boş yerine yazılmış değer de katıldıysa (etkin boş). */
        if (Number((alan.etkin_bos || {}).kolon) > 0) {
            const eb2 = elYap("div", "pf-not");
            metinYaz(eb2, "**" + ftBinlik(alan.etkin_bos.kolon) + "** kolonda boş yerine yazılmış değer (-999 gibi sayı ya da «bilinmiyor» gibi yazı) boş sayıldı"
                + (Number(alan.etkin_bos.cok_bos) > 0 ? "; bunların **" + ftBinlik(alan.etkin_bos.cok_bos)
                    + "** tanesi yalnız bu yüzden «Boş Hücreler»de yakalandı." : "."));
            eb.appendChild(eb2);
        }
        if (alan.eksik_maks_kolon && Number(alan.eksik_maks) > 0) {
            const en = elYap("div", "pf-not");
            metinYaz(en, "Eksik değeri olan kolon: **" + ftBinlik(alan.eksik_kolon) + "**. En çok eksik olan: **"
                + alan.eksik_maks_kolon + "** (" + pfYuzde(alan.eksik_maks) + ").");
            eb.appendChild(en);
        }
    }
    analiz.appendChild(eb);

    /* KONTROLLER: KISA SATIRLAR, KESİMLERE AYRILMIŞ. Her kontrol tek kısa
       satırdır (ad, bulunan, ne olacak, kararı kim verdi); uzun açıklamalar
       (ölçüt, kapsam, örnek, neden bu değer) satır açılınca kuralın "Bu
       kural neye bakar?" kutusundadır. Kontroller duruma göre kesimlere
       ayrılır: seçim isteyenler üstte, sonra kendiliğinden üretime
       girmeyenler, bilgi, bulgu çıkmayanlar ve uygulanmayanlar.
       AÇILAN AYRINTI: kontrolün HER kuralı kendi kutusundadır; kutunun
       başında "Kural i/n", kuralın adı (kontrolün adıyla başlar), sayısı
       ve ne olacağı yazar. Tablo o kutunun içindedir ve kendi içinde
       kayar; hangi tablonun hangi kontrole ve kurala ait olduğu hep
       görünür. */
    const kb = elYap("div", "pf-bolum pf-kontroller");
    const kbBas = elYap("div", "pf-bolum-bas");
    /* Başlıkta toplam: kontrol sayısı ve altlarındaki kural sayısı. */
    /* AYAR kural değildir: «Tesadüf Olasılığı» kolon yakalamaz, dört kuralın
       kullandığı sınırdır. Kural tablosunda satır olarak durmaz, sayıma
       girmez; tablonun üstünde tek satırlık ayar notu olarak yazılır. */
    const pfKurallar = (alan.kontroller || []).filter(k => !k.ayar);
    const pfAyarlar = (alan.kontroller || []).filter(k => k.ayar);
    const pfKural = pfKurallar.reduce((t, k) => t + ((k.uye_kontroller || []).length || 1), 0);
    kbBas.appendChild(elYap("span", "pf-bolum-ad", "Kurallar"));
    if (pfKurallar.length)
        kbBas.appendChild(elYap("span", "pf-bolum-not", pfKurallar.length + " kural grubu, " + pfKural + " kural"));
    kb.appendChild(kbBas);
    if (oz) kb.appendChild(oz);
    /* SÜZGEÇ SABİT DURUR: «Gösterilecek bulgular» şeridi özet kutusunun içindeyken kutuyla birlikte kayıp
       gidiyordu. Kurallar bölümünün doğrudan çocuğu yapılır ve üstte yapışık kalır (style.css): kural
       listesinde aşağı inildikçe hep görünür. */
    const sabitSuzgec = oz ? oz.querySelector(":scope > .pf-suzgec") : null;
    if (sabitSuzgec) { sabitSuzgec.classList.add("pf-suzgec-sabit"); kb.appendChild(sabitSuzgec); }
    const ayarNotlari = pfAyarlar.map(k => {
        const n = elYap("div", "pf-ayar-notu");
        n.dataset.asama = String(k.asama_no || "");
        n.append(elYap("span", "pf-ayar-etiket", "Ayar"),
                 elYap("span", "pf-ayar-ad", k.ad + ": " + k.ayar),
                 elYap("span", "pf-ayar-metin", "Kural değildir, kolon çıkarmaz. Dört kural bir bulguyu, şans eseri olma ihtimali bu sınırın altındaysa gerçek sayar."),
                 bolmeBilgiSimgesi(k.bilgi, k.ad));
        kb.appendChild(n);
        return n;
    });
    const tablo = elYap("table", "dg-tablo pf-tablo pf-tablo-yeni");
    const cg = document.createElement("colgroup");
    ["pf-k-ad", "pf-k-bulunan", "pf-k-sonuc", "pf-k-kaynak", "pf-k-ac"].forEach(c => {
        const col = document.createElement("col"); col.className = c; cg.appendChild(col);
    });
    tablo.appendChild(cg);
    const thead = elYap("thead");
    const htr = elYap("tr");
    ["Kural Grubu", "Bulunan", "Ne Olacak", "Kararı Kim Verdi", ""].forEach(b => htr.appendChild(elYap("th", "", b)));
    thead.appendChild(htr);
    tablo.appendChild(thead);
    const tbody = elYap("tbody");

    const kararDugmesi = (ad) => {
        const grup = elYap("div", "pf-karar");
        grup.setAttribute("role", "group");
        grup.setAttribute("aria-label", ad + " kararı");
        const btnler = [["tut", "Tut"], ["cikar", "Çıkar"]].map(([d, etiket]) => {
            const b = elYap("button", "pf-karar-btn pf-karar-" + d, etiket);
            b.type = "button";
            b.onclick = () => {
                if (kart.classList.contains("kilitli")) return;
                kararlar[ad] = d;
                kararCiz();
            };
            grup.appendChild(b);
            return [d, b];
        });
        kararCizenler.push(() => btnler.forEach(([d, b]) => {
            const secili = kararlar[ad] === d;
            b.classList.toggle("secili", secili);
            b.setAttribute("aria-pressed", secili ? "true" : "false");
        }));
        return grup;
    };

    /* AÇILIR AÇIKLAMA: kural başlığındaki düğme altındaki paneli açar ve
       kapatır; panel ilk açılışta doldurulur. [düğme, panel] döner. */
    const acilir = (etiket, satirlar) => {
        const b = elYap("button", "pf-acilir-btn");
        b.type = "button";
        b.setAttribute("aria-expanded", "false");
        b.append(elYap("span", "pf-ok", "▸"), elYap("span", "", etiket));
        const panel = elYap("div", "pf-nedir-ic");
        panel.hidden = true;
        let dolu = false;
        b.onclick = () => {
            if (!dolu) { satirlar.forEach(x => panel.appendChild(metinYaz(elYap("div", "pf-esik-par"), x))); dolu = true; }
            panel.hidden = !panel.hidden;
            b.setAttribute("aria-expanded", panel.hidden ? "false" : "true");
            b.classList.toggle("acik", !panel.hidden);
        };
        return [b, panel];
    };
    /* Kuralın açıklaması (kapalı gelir): ölçüt, nasıl bakar, neden önemli,
       kapsam, örnek, yakalanırsa, eşik, neden bu değer. */
    const nedirKutusu = u => {
        const pr = u.parca || {};
        const satirlar = [
            u.kural ? "**Ölçüt:** " + u.kural : "",
            pr.nedir ? "**Nasıl bakar:** " + pr.nedir : "",
            pr.onemli ? "**Neden önemli:** " + pr.onemli : "",
            pr.kapsam ? "**Kapsam:** " + pr.kapsam : "",
            pr.ornek ? "**Örnek:** " + pr.ornek : "",
            pr.yakalanirsa ? "**Yakalanırsa:** " + pr.yakalanirsa : "",
            pr.esik_ne ? "**Eşik ne yapar:** " + pr.esik_ne : "",
            pr.gerekce ? "**Neden bu değer" + (pr.onerilen ? " (önerilen " + pr.onerilen + ")" : "") + ":** " + pr.gerekce : ""
        ].filter(Boolean);
        return satirlar.length ? acilir("Bu kural neye bakar?", satirlar) : null;
    };
    /* Seçeneklerin açıklaması (kapalı gelir). */
    const secenekKutusu = secenekler => acilir("Seçenekler ne yapar?",
        secenekler.map(o => "**" + o.ad + ":** " + (o.aciklama || "")));

    /* BİR KURALIN KUTUSU: başlık (kural adı, sayı, ne olacak), açıklama,
       seçim araçları ve tablo. Bulgu yoksa yalnız başlık ve açıklama. */
    const kuralKutusu = (k, u, sira, toplam) => {
        const uKol = u.kolonlar || [], uGrp = u.gruplar || [];
        const uBirim = u.birim || k.birim || "kolon";
        const satirK = uBirim === "satır";
        const uN = uGrp.length || uKol.length;
        const kk = elYap("div", "pf-kural-kutu" + (uN ? "" : " bos") + (uyeFarkSayisi(u) ? "" : " pf-farksiz") + (uyeKurtarSayisi(u) ? "" : " pf-kurtarsiz"));
        const bas = elYap("div", "pf-kural-bas pf-uye-baslik");
        bas.appendChild(elYap("span", "pf-kural-etiket", toplam > 1 ? "Kural " + sira + "/" + toplam : "Kural"));
        bas.appendChild(elYap("b", "pf-kural-ad", u.ad));
        if (u.uygulandi === false)
            bas.appendChild(elYap("span", "pf-kural-durum pasif", "Uygulanmadı" + (u.sebep ? ": " + u.sebep : "")));
        else if (!uN)
            bas.appendChild(elYap("span", "pf-kural-durum " + (u.ayar ? "bilgi" : "tamam"), u.ayar ? "Geçerli sınır " + u.ayar : "Bulgu yok"));
        else {
            bas.appendChild(elYap("span", "pf-uye-sayi", ftBinlik(uN) + (uGrp.length ? " grup" : satirK ? " satır grubu" : " " + uBirim)));
            if (u.ne_olacak) bas.appendChild(elYap("span", "pf-ne " + (PF_NE_OLACAK_SINIF[u.sonuc] || ""), u.ne_olacak));
        }
        kk.appendChild(bas);
        /* Açıklama düğmeleri başlık satırının sonunda; panelleri başlığın altında. */
        const acilirlar = elYap("span", "pf-kural-acilirlar");
        const nd = nedirKutusu(u);
        if (nd) { acilirlar.appendChild(nd[0]); kk.appendChild(nd[1]); }
        bas.appendChild(acilirlar);
        if (!uN) return { el: kk, secimli: false };
        const fark = uyeFarkSayisi(u);
        const arac = elYap("div", "pf-kural-arac");

        /* Aynı ve neredeyse aynı kolon grupları: kalacak kolon. */
        if (uGrp.length) {
            kk.appendChild(elYap("div", "pf-uye-not", "Her grupta bir kolon kalır, ötekiler çıkar. "
                + (uGrp.some(g => g.kaynak === "dil modeli")
                    ? "Dil modeli, açıklamasını en iyi anladığı ve ileride en iyi değişken üretebileceği kolonu tutar."
                    : u.anahtar === "yakin_icerik"
                    ? "Kod, hedefi daha iyi bilen kolonu önerir; eşitse sabit kural."
                    : "Kod sabit kuralla önerir: başka kurala takılmayan, en az düzeltme isteyen, adı kısa olan.")));
            if (kararModu && uyeDmVar(u)) {
                arac.appendChild(topluDugmeler("Bu kuralda tek tıkla:", () => uyeTopluSec(u, "dm"), () => uyeTopluSec(u, "kod"), fark,
                                               "Bu kuralın görünen " + ftBinlik(fark) + " bulgusunda tek tıkla:"));
                kk.appendChild(arac);
            }
            kk.appendChild(pfAyniTablosu(uGrp, ayniSecim, ayniOneri, kararModu, kart, kararCizenler, kararCiz, dmKullanildi, dmYokMetni));
            return { el: kk, secimli: true };
        }

        const tcVar = u.sonuc === "karar";
        const duzKol = uKol.filter(c => c.duzeltme);
        const czKol = uKol.filter(c => !c.duzeltme && c.cozum && (c.cozum.secenekler || []).length > 1);
        const secimli = tcVar || duzKol.length > 0 || czKol.length > 0;
        if (secimli && kararModu && uyeDmVar(u))
            arac.appendChild(topluDugmeler("Bu kuralda tek tıkla:", () => uyeTopluSec(u, "dm"), () => uyeTopluSec(u, "kod"), fark,
                                               "Bu kuralın görünen " + ftBinlik(fark) + " bulgusunda tek tıkla:"));
        let secenekler = [];
        if (tcVar && kararModu && uKol.length > 1) {
            const ust = elYap("div", "pf-toplu");
            ust.appendChild(suzgecNotu(elYap("span", "pf-toplu-not"), "Bu kuraldaki bütün kolonlar için:",
                                       "Bu kuralın görünen kolonları için:"));
            [["tut", "Hepsini Tut"], ["cikar", "Hepsini Çıkar"]].forEach(([d, et]) => {
                const bt = elYap("button", "dg-toplu-btn", et);
                bt.type = "button";
                bt.onclick = () => {
                    if (kart.classList.contains("kilitli")) return;
                    uKol.filter(gorunurSatir).forEach(c => { kararlar[c.ad] = d; });
                    kararCiz();
                };
                ust.appendChild(bt);
            });
            arac.appendChild(ust);
        }
        if (duzKol.length) {
            duzKol.forEach(c => (c.duzeltme.secenekler || []).forEach(o => {
                if (!secenekler.some(x => x.kod === o.kod)) secenekler.push(o);
            }));
            if (kararModu && duzKol.length > 1) {
                /* Toplu listenin seçili değeri: en çok önerilen seçim.
                   Kolonun seçeneklerinde olmayan seçim o kolona yazılmaz. */
                const sayac = {};
                duzKol.forEach(c => { sayac[c.duzeltme.oneri] = (sayac[c.duzeltme.oneri] || 0) + 1; });
                const sirali = Object.keys(sayac).sort((x, y) => sayac[y] - sayac[x]);
                const ilkOneri = sirali[0] || ((secenekler[0] || {}).kod);
                const ust = elYap("div", "pf-toplu");
                ust.appendChild(suzgecNotu(elYap("span", "pf-toplu-not"),
                    satirK ? "Bu kuraldaki bütün satır grupları için:" : "Bu kuraldaki bütün kolonlar için:",
                    satirK ? "Bu kuralın görünen satır grupları için:" : "Bu kuralın görünen kolonları için:"));
                const tsel = elYap("select", "pf-cozum-sec pf-toplu-sec");
                tsel.setAttribute("aria-label", u.ad + " toplu düzeltme");
                secenekler.forEach(o => {
                    const op = document.createElement("option");
                    op.value = o.kod;
                    op.textContent = o.ad + (o.kod === ilkOneri ? (sirali.length === 1 ? " (önerilen)" : " (çoğuna önerilen)") : "");
                    tsel.appendChild(op);
                });
                tsel.value = ilkOneri;
                const tb = elYap("button", "dg-toplu-btn", "Hepsine Uygula");
                tb.type = "button";
                tb.onclick = () => {
                    if (kart.classList.contains("kilitli") || !tsel.value) return;
                    duzKol.filter(gorunurSatir).forEach(c => {
                        if ((c.duzeltme.secenekler || []).some(o => o.kod === tsel.value))
                            duzSecim[u.anahtar][c.ad] = tsel.value;
                    });
                    kararCiz();
                };
                kararCizenler.push(() => { tsel.disabled = kart.classList.contains("kilitli"); });
                ust.append(tsel, tb);
                arac.appendChild(ust);
            }
        }
        if (czKol.length) {
            czKol.forEach(c => (c.cozum.secenekler || []).forEach(o => {
                if (!secenekler.some(x => x.kod === o.kod)) secenekler.push(o);
            }));
            kk.appendChild(elYap("div", "pf-uye-not",
                "Ham kolon üretime girmez; seçtiğiniz çözümün ürettiği yeni kolon girer. Çıkar seçilirse kolon kullanılmaz."));
        }
        if (tcVar && !secenekler.length)
            secenekler = [{ ad: "Tut", aciklama: "Kolon değişken üretimine girer." },
                          { ad: "Çıkar", aciklama: "Kolondan değişken üretilmez; kolon onayınızla veri setinden çıkarılır." }];
        if (secimli && secenekler.length) {
            const sk = secenekKutusu(secenekler);
            acilirlar.appendChild(sk[0]);
            kk.insertBefore(sk[1], bas.nextSibling);
        }

        /* SAYISAL KURAL: bu kuralın bütün bulgularında kararı kod verdiyse (dil modeline sorulmaz) «Dil
           Modelinin Kararı» sütunu hiç çizilmez; her satırda boş bir kutu durmasın. Kuralın başlığında yazar. */
        const hepsiSorulmaz = (u.kolonlar || []).length > 0 && (u.kolonlar || []).every(c => c.dm_sorulmaz);
        const ikiSutun = secimli && dmKullanildi && !hepsiSorulmaz;
        if (secimli && hepsiSorulmaz)
            kk.appendChild(elYap("div", "pf-uye-not pf-sayisal-not", "Bu kuralda kararı kod sayılara bakarak verir: «Çıkar» dediği çıkar, «Tut» dediği kalır. Dil modeline sorulmaz; seçimi satırda değiştirebilirsiniz."));
        const sutunlar = [[satirK ? "Satır Grubu" : "Kolon", "pf-kt-kolon", "", ""],
                          ["Bulgu", "pf-kt-bulgu", "Kodun ölçümü", ""]];
        if (secimli) {
            sutunlar.push(["Kodun Önerisi", "pf-kt-kod", "Yalnız sayılara bakar", "kod"]);
            if (ikiSutun) sutunlar.push(["Dil Modelinin Kararı", "pf-kt-dm", "Anlam, kural ve kodun bulgusu", "dm"]);
            sutunlar.push([kararModu ? "Seçiminiz" : "Onaylanan Karar", "pf-kt-secim", "", ""]);
        }
        const it = elYap("table", "dg-tablo pf-ic-tablo " + (secimli ? "pf-karar-tablo" + (ikiSutun ? " pf-iki-kaynak" : "")
                                                                      : "pf-ic-analiz pf-ic-bulgu"));
        const icg = document.createElement("colgroup");
        sutunlar.forEach(([, c]) => { const col = document.createElement("col"); col.className = c; icg.appendChild(col); });
        it.appendChild(icg);
        const ith = elYap("tr");
        sutunlar.forEach(([b, , alt, tur]) => {
            const th = elYap("th", tur ? "pf-th-" + tur : "");
            th.appendChild(elYap("div", "pf-th-ad", b));
            if (alt) th.appendChild(elYap("div", "pf-th-alt", alt));
            ith.appendChild(th);
        });
        const ithead = elYap("thead"); ithead.appendChild(ith); it.appendChild(ithead);
        const itb = elYap("tbody");
        const tcAdi = kod => kod === "cikar" ? "Çıkar" : "Tut";
        uKol.forEach(c => {
            const r = elYap("tr");
            r.appendChild(kolonHucresi(c.ad, satirK ? "" : c.aciklama));
            const bTd = elYap("td", "pf-bulgu", c.bulgu || "");
            /* Hedef oranının değer bantlarındaki gidişi (kodun ölçümü). */
            if (c.hedef_profil) bTd.appendChild(elYap("div", "pf-hedef-profil", tireSade(c.hedef_profil)));
            /* Çözümü olmayan ya da başka satırda çözülen kolon: bilgi. */
            if ((c.cozum && (c.cozum.secenekler || []).length < 2) || c.cozum_yok)
                bTd.appendChild(elYap("div", "pf-cozum-gerekce", "Uygun çözüm bulunmadı; kolon üretime girmez."));
            else if (c.cozum_baska)
                bTd.appendChild(elYap("div", "pf-cozum-gerekce", "Çözümü " + c.cozum_baska + " kuralında seçilir."));
            r.appendChild(bTd);
            if (secimli) {
                let kay = null, al = null, yaz = null, sTd = null, vars = null, adi = null;
                if (c.duzeltme) {
                    const sec = c.duzeltme.secenekler || [];
                    kay = kaynakCoz(c.kod, c.duzeltme.oneri, c.duzeltme.gerekce, c.duzeltme.kaynak, kod => secenekAdi(sec, kod));
                    al = () => duzSecim[u.anahtar][c.ad];
                    yaz = kod => { if (sec.some(o => o.kod === kod)) duzSecim[u.anahtar][c.ad] = kod; };
                    sTd = pfCozumHucresi(c.ad, c.duzeltme, duzSecim[u.anahtar], kararModu, kart, kararCizenler, kararCiz, true);
                } else if (c.cozum && (c.cozum.secenekler || []).length > 1) {
                    const sec = c.cozum.secenekler || [];
                    kay = kaynakCoz(c.kod, c.cozum.oneri, c.cozum.gerekce, c.cozum.kaynak, kod => secenekAdi(sec, kod));
                    al = () => cozumSecim[c.ad];
                    yaz = kod => { if (sec.some(o => o.kod === kod)) cozumSecim[c.ad] = kod; };
                    sTd = pfCozumHucresi(c.ad, c.cozum, cozumSecim, kararModu, kart, kararCizenler, kararCiz, true);
                } else if (tcVar) {
                    /* Tut ya da Çıkar KOLON bazındadır: kolon birden çok
                       kuralda yakalandıysa bütün satırları aynı kararı
                       gösterir; bir kural Çıkar diyorsa kolonun önerisi
                       Çıkar'dır. Bu satırın iki sütunu BU KURALIN önerisi
                       ve kararıdır; öteki kurallar Bulgu hücresinde yazar. */
                    const x = tcKolon.get(c.ad) || { oneri: c.karar_oneri || c.karar || "tut", bulgular: [] };
                    kay = kaynakCoz(c.kod, c.karar_oneri || x.oneri, c.karar_gerekce || "", c.karar_kaynak || "", tcAdi);
                    if (kay.dm && c.dm_gecersiz)
                        kay.dm.gecersiz = { ad: tcAdi(c.dm_gecersiz.secim), neden: c.dm_gecersiz.neden || "" };
                    al = () => kararlar[c.ad];
                    yaz = kod => { kararlar[c.ad] = kod; };
                    vars = () => x.oneri;
                    adi = tcAdi;
                    const diger = x.bulgular.filter(bl => bl.kontrol !== u.ad);
                    if (diger.length) bTd.appendChild(elYap("div", "pf-cozum-gerekce pf-oneri-diger",
                        "Bu kolon şu kurallarda da yakalandı: "
                        + diger.map(bl => bl.kontrol + " (" + tcAdi(bl.oneri) + ")").join(", ")
                        + ". Karar kolon içindir; bir kural Çıkar diyorsa kolonun önerisi Çıkar olur."));
                    sTd = elYap("td", "pf-karar-hucre");
                    if (kararModu) sTd.appendChild(kararDugmesi(c.ad));
                    else sTd.appendChild(elYap("span", "pf-karar-sonuc " + (c.karar === "cikar" ? "cikar" : "tut"),
                                               c.karar === "cikar" ? "Çıkarıldı" : "Tutuldu"));
                }
                if (kay) {
                    r.appendChild(kaynakHucresi("kod", kay.kod, al, yaz, null));
                    if (ikiSutun) r.appendChild(kaynakHucresi("dm", kay.dm, al, yaz, kay.kod ? kay.farkli : null,
                        c.dm_sorulmaz ? "Dil modeline sorulmadı: bu kuralda kararı kod sayılara bakarak verir." : null));
                    sTd.classList.add("pf-secim-hucre");
                    r.appendChild(sTd);
                    secimKaynagi(r, sTd, kay, al, vars, adi);
                    if (kay.farkli) r.classList.add("pf-kay-farkli");
                    if (kurtarMi(c)) r.classList.add("pf-kay-kurtar");
                } else {
                    r.appendChild(elYap("td", "pf-kay-hucre bos", BOS_SIMGE));
                    if (ikiSutun) r.appendChild(elYap("td", "pf-kay-hucre bos", BOS_SIMGE));
                    r.appendChild(elYap("td", "pf-karar-hucre", BOS_SIMGE));
                }
            }
            itb.appendChild(r);
        });
        it.appendChild(itb);
        if (arac.childNodes.length) kk.appendChild(arac);
        const kap = elYap("div", "pf-ic-kap" + (secimli ? " pf-karar-kap" : ""));
        kap.appendChild(it);
        kk.appendChild(kap);
        return { el: kk, secimli: secimli };
    };

    const KESIMLER = [
        ["secim", kararModu ? "Seçiminizi Bekleyen Kurallar" : "Karar Verilen Kurallar",
         kararModu ? "Her bulguda bir karar seçili gelir; satırı açıp değiştirebilirsiniz." : ""],
        ["girmez", "Kendiliğinden Üretime Girmeyenler", "Çözümü olmayan kolonlar; seçim gerekmez."],
        ["bilgi", "Bilgi İçin Gösterilenler", "Kolon üretime girer; işlem yapılmaz."],
        ["tamam", "Bulgu Çıkmayan Kurallar", ""],
        ["pasif", "Uygulanmayan Kurallar", "Gereken kolon ya da ayar olmadığı için çalışmadı."]];
    const kesimSatir = {};
    pfKurallar.forEach(k => {
        /* SATIR RENGİ: yeşil sorunsuz (bulgu yok), sarı size sorulur,
           kırmızı üretime girmez, mavi bilgi, gri uygulanmadı. Açılan
           ayrıntı satırı da aynı renkte. */
        const nBul = Number(k.sayi || 0);
        const renk = k.uygulandi === false ? "pf-r-pasif" : !nBul ? "pf-r-tamam"
            : k.sonuc === "girmez" ? "pf-r-sorun" : k.sonuc === "bilgi" ? "pf-r-bilgi" : "pf-r-dikkat";
        const birim = k.birim || "kolon";
        const tumUye = (k.uye_kontroller && k.uye_kontroller.length) ? k.uye_kontroller : [k];
        const say = tumUye.reduce((t, u) => {
            const s = uyeSecimSay(u);
            return { toplam: t.toplam + s.toplam, dm: t.dm + s.dm, fark: t.fark + s.fark,
                     gerekmez: t.gerekmez + (s.gerekmez || 0),
                     kurtar: t.kurtar + (s.kurtar || 0), sorulmaz: t.sorulmaz + (s.sorulmaz || 0) };
        }, { toplam: 0, dm: 0, fark: 0, gerekmez: 0, kurtar: 0, sorulmaz: 0 });
        const kesim = k.uygulandi === false ? "pasif" : !nBul ? "tamam"
            : say.toplam ? "secim" : k.sonuc === "girmez" ? "girmez" : "bilgi";
        const satir = elYap("tr", "pf-kontrol " + renk + (k.uygulandi === false ? " pf-uygulanmadi" : ""));
        satir.appendChild(pfKontrolHucresi(k.ad, k.kisa, ""));
        const bulunan = elYap("td", "pf-sonuc");
        const neOlacak = elYap("td", "pf-ne-olacak");
        const kimTd = elYap("td", "pf-kim");
        const acTd = elYap("td", "pf-ac-hucre");
        satir.append(bulunan, neOlacak, kimTd, acTd);

        let dg = null;
        if (k.uygulandi === false) {
            const p = elYap("span", "pf-durum pasif");
            p.append(elYap("span", "pf-durum-ikon", "○"), elYap("span", "", "Uygulanmadı"));
            bulunan.appendChild(p);
            neOlacak.appendChild(elYap("span", "pf-sebep", k.sebep || ""));
        } else if (!nBul) {
            const ok = elYap("span", "pf-durum tamam");
            ok.append(elYap("span", "pf-durum-ikon", "✓"), elYap("span", "", "Yok"));
            bulunan.appendChild(ok);
            /* Bulgu yoksa yapılacak bir şey yok. */
            neOlacak.appendChild(elYap("span", "pf-ne pf-sonuc-sessiz", "İşlem yok"));
        } else {
            const tur = k.sonuc === "girmez" ? "sorun" : (k.sonuc === "karar" || k.sonuc === "duzelt" ? "karar" : "bilgi");
            dg = elYap("button", "pf-durum " + tur);
            dg.type = "button";
            dg.setAttribute("aria-expanded", "false");
            dg.append(elYap("span", "pf-durum-ikon", tur === "bilgi" ? "i" : "!"),
                      elYap("span", "", ftBinlik(nBul) + " " + birim), elYap("span", "pf-ok", "▾"));
            bulunan.appendChild(dg);
            /* Bulunan kolonların incelenen kolonlardaki payı (hesaptan). */
            /* Aşamalı kartta payda o aşamaya GİREN kolon sayısıdır. */
            const payda = (asama && asamaNo && Number(asama.giren) > 0) ? Number(asama.giren) : Number(alan.kolon);
            if (birim === "kolon" && payda > 0) {
                const py = elYap("div", "pf-bulunan-pay", (asama && asamaNo ? "Giren kolonların " : "Kolonların ") + pfYuzde(nBul / payda));
                py.title = ftBinlik(nBul) + " / " + ftBinlik(payda) + " kolon";
                bulunan.appendChild(py);
            }
            neOlacak.appendChild(elYap("span", "pf-ne " + (PF_NE_OLACAK_SINIF[k.sonuc] || ""), k.ne_olacak || ""));
        }
        /* Kararı kim verdi: dil modeli kaç bulguda karar verdi, kaçında
           koddan farklı; karar alınamayan bulguda kodun önerisi seçili. */
        if (say.toplam) {
            const satirEkle = (tur, metin) => {
                const s = elYap("div", "pf-kim-satir");
                s.append(pfKayRozet(tur), elYap("span", "", metin));
                kimTd.appendChild(s);
            };
            if (say.dm) {
                satirEkle("dm", ftBinlik(say.dm) + " karar");
                kimTd.appendChild(elYap("div", "pf-kay-fark " + (say.fark ? "farkli" : "ayni"),
                    say.fark ? ftBinlik(say.fark) + " yerde koddan farklı" : "Hepsi kodla aynı"));
                /* Kodun «Tut» dediği bulgular dil modeline sorulmaz: «sırada» sayılmaz, ayrı yazar. */
                if (say.sorulmaz) satirEkle("kod", ftBinlik(say.sorulmaz) + " karar (sayısal kural; dil modeline sorulmaz)");
                if (say.dm + say.sorulmaz < say.toplam) satirEkle("kod", ftBinlik(say.toplam - say.dm - say.sorulmaz)
                    + (dmSirada ? " bulguda dil modeli kararı sırada" : " öneri (dil modeli kararı yok)"));
            } else {
                satirEkle("kod", say.sorulmaz && say.sorulmaz === say.toplam ? ftBinlik(say.toplam) + " karar (sayısal kural; dil modeline sorulmaz)"
                    : ftBinlik(say.toplam) + " öneri" + (say.sorulmaz ? " (" + ftBinlik(say.sorulmaz) + " tanesi sayısal kural: dil modeline sorulmaz)" : ""));
                if (dmSirada && say.toplam - say.sorulmaz > 0) kimTd.appendChild(elYap("div", "pf-kim-sirada", "Dil modeli kararı sırada"));
            }
        } else if (!say.gerekmez) kimTd.appendChild(elYap("span", "pf-kim-yok", BOS_SIMGE));
        if (say.gerekmez) kimTd.appendChild(elYap("div", "pf-kim-gerekmez",
            ftBinlik(say.gerekmez) + " grupta seçim gerekmez (tek aday)"));

        const acBtn = elYap("button", "dg-toplu-btn pf-ac");
        acBtn.type = "button";
        acBtn.setAttribute("aria-expanded", "false");
        const acYazi = elYap("span", "", "Aç");
        acBtn.append(acYazi, elYap("span", "pf-ok", "▾"));
        acBtn.setAttribute("aria-label", k.ad + " ayrıntısı");
        acTd.appendChild(acBtn);

        const detay = elYap("tr", "pf-detay " + renk);
        detay.hidden = true;
        const td = elYap("td");
        td.colSpan = 5;
        const dt = elYap("div", "pf-dt");
        /* BÜTÜN KURALLAR kendi kutusunda: bulgusu olan tablosuyla, olmayan
           tek satırla (karar, düzeltme ve çözüm kural bazındadır). */
        let secimVar = false;
        tumUye.forEach((u, i) => {
            const kutu = kuralKutusu(k, u, i + 1, tumUye.length);
            dt.appendChild(kutu.el);
            if (kutu.secimli) secimVar = true;
        });
        td.appendChild(dt);
        detay.appendChild(td);
        const ac = (acik) => {
            detay.hidden = !acik;
            [dg, acBtn].forEach(b => {
                if (!b) return;
                b.setAttribute("aria-expanded", acik ? "true" : "false");
                b.classList.toggle("acik", !!acik);
            });
            satir.classList.toggle("acik", !!acik);
            acYazi.textContent = acik ? "Kapat" : "Aç";
        };
        if (dg) dg.onclick = () => ac(detay.hidden);
        acBtn.onclick = () => ac(detay.hidden);
        /* Satırın boş yerine tıklamak da açar ve kapatır. */
        satir.onclick = ev => {
            if (ev.target.closest("button, a, input, select, .bolme-bilgi")) return;
            ac(detay.hidden);
        };
        /* Karar beklerken seçim isteyen kontrol açık gelir. */
        if (kararModu && secimVar) ac(true);
        /* Süzgeç için: kod ile dil modeli bu kontrolde ayrışıyor mu. */
        if (say.fark) farkAcicilar.push(() => ac(true));
        else { satir.classList.add("pf-farksiz"); detay.classList.add("pf-farksiz"); }
        if (!say.kurtar) { satir.classList.add("pf-kurtarsiz"); detay.classList.add("pf-kurtarsiz"); }
        satir.dataset.asama = detay.dataset.asama = String(k.asama_no || "");
        (kesimSatir[kesim] = kesimSatir[kesim] || []).push([satir, detay]);
    });
    const kesimKayit = [];     // [kesim başlık satırı, [[satır, ayrıntı], …]]: kontrol görünümü için
    KESIMLER.forEach(([a, ad, not]) => {
        const liste = kesimSatir[a] || [];
        if (!liste.length) return;
        const ks = elYap("tr", "pf-kesim pf-kesim-" + a
            + (liste.some(([s_]) => !s_.classList.contains("pf-farksiz")) ? "" : " pf-farksiz"));
        const ktd = elYap("td");
        ktd.colSpan = 5;
        ktd.appendChild(elYap("b", "pf-kesim-ad", ad));
        ktd.appendChild(elYap("span", "pf-kesim-sayi", ftBinlik(liste.length) + " kural grubu"));
        if (not) ktd.appendChild(elYap("span", "pf-kesim-not", not));
        ks.appendChild(ktd);
        tbody.appendChild(ks);
        liste.forEach(([s, d]) => { tbody.appendChild(s); tbody.appendChild(d); });
        kesimKayit.push([ks, liste, ktd.querySelector(".pf-kesim-sayi")]);
    });
    tablo.appendChild(tbody);
    const tsar = elYap("div", "pf-tablo-sar");
    tsar.appendChild(tablo);
    kb.appendChild(tsar);
    /* Onaylanmış kartta kontrol kontrol gezinme: şeridin altında «‹ Önceki»,
       «Bütün Kontroller», «Sonraki ›». Seçilen kontrolün dışındaki kural
       grupları ve boş kalan kesim başlıkları gizlenir. */
    if (asama && !kararModu && asamaNo === 0 && (asama.adlar || []).length) {
        const gez = elYap("div", "pf-gezinti");
        const dgm = (yazi, sinif) => { const b = elYap("button", "dg-toplu-btn pf-gezinti-btn " + sinif, yazi); b.type = "button"; gez.appendChild(b); return b; };
        const onceki = dgm("‹ Önceki", "pf-gezinti-onceki");
        const hepsi = dgm("Bütün Kontroller", "pf-gezinti-hepsi");
        const sonraki = dgm("Sonraki ›", "pf-gezinti-sonraki");
        const etiket = elYap("span", "pf-gezinti-etiket", "");
        gez.appendChild(etiket);
        const sonNo = Number(asama.toplam || (asama.adlar || []).length);
        gorunumSec = no => {
            gorunum = Math.max(0, Math.min(sonNo, Number(no) || 0));
            kesimKayit.forEach(([ks, liste, sayiEl]) => {
                let gorunen = 0;
                liste.forEach(([s, d]) => {
                    const dis = !!gorunum && Number(s.dataset.asama) !== gorunum;
                    s.classList.toggle("pf-asama-disi", dis);
                    d.classList.toggle("pf-asama-disi", dis);
                    if (!dis) gorunen++;
                });
                ks.classList.toggle("pf-asama-disi", !gorunen);
                if (sayiEl) sayiEl.textContent = ftBinlik(gorunen) + " kural grubu";
            });
            ayarNotlari.forEach(n => { n.hidden = !!gorunum && Number(n.dataset.asama) !== gorunum; });
            kart.classList.toggle("pf-kontrol-gorunumu", !!gorunum);
            const x = (asama.adlar || []).find(a => Number(a.no) === gorunum);
            etiket.textContent = x ? "Kontrol " + x.no + ": " + x.ad : "Bütün kontrollerin kuralları";
            onceki.disabled = gorunum <= 1;
            sonraki.disabled = gorunum >= sonNo;
            hepsi.classList.toggle("secili", !gorunum);
            hepsi.setAttribute("aria-pressed", gorunum ? "false" : "true");
            seritCiz(seritBitti);
        };
        onceki.onclick = () => gorunumSec(gorunum - 1);
        sonraki.onclick = () => gorunumSec(gorunum + 1);
        hepsi.onclick = () => gorunumSec(0);
        asamaUst.push(gez);
        gorunumSec(0);
    }
    asamaUst.forEach(x => analiz.appendChild(x));
    analiz.appendChild(kb);

    /* Hedef dağılımı */
    const hd = alan.hedef;
    if (hd && (hd.siniflar || []).length) {
        const hb = elYap("div", "pf-bolum");
        const hbBas = elYap("div", "pf-bolum-bas");
        hbBas.appendChild(elYap("span", "pf-bolum-ad", "Hedef Dağılımı (" + hd.kolon + ")"));
        hb.appendChild(hbBas);
        const st = elYap("table", "dg-tablo pf-hedef-tablo");
        const sth = elYap("tr");
        ["Sınıf", "Satır", "Pay"].forEach(b => sth.appendChild(elYap("th", "", b)));
        const sthead = elYap("thead"); sthead.appendChild(sth); st.appendChild(sthead);
        const stb = elYap("tbody");
        hd.siniflar.forEach(c => {
            const r = elYap("tr");
            r.append(elYap("td", "pf-kolon-ad", c.deger), elYap("td", "", ftBinlik(c.satir)),
                     elYap("td", "", pfYuzde(c.pay)));
            stb.appendChild(r);
        });
        st.appendChild(stb);
        const ssar = elYap("div", "pf-tablo-sar");
        ssar.appendChild(st);
        hb.appendChild(ssar);
        hb.appendChild(elYap("div", "pf-not", Number(hd.bos)
            ? "Hedefi boş satır: " + ftBinlik(hd.bos) + ". Bu satırlar modelde kullanılamaz."
            : "Hedefi boş satır yok."));
        if ((hd.donemler || []).length) {
            const siniflar = hd.siniflar.map(c => c.deger);
            const gosterilen = hd.ikili ? ["1"] : siniflar;
            const dt = elYap("table", "dg-tablo pf-hedef-tablo");
            const dth = elYap("tr");
            ["Dönem", "Satır"].concat(gosterilen.map(c => hd.ikili ? "Hedef = 1 oranı" : "Sınıf " + c + " payı"))
                .forEach(b => dth.appendChild(elYap("th", "", b)));
            const dthead = elYap("thead"); dthead.appendChild(dth); dt.appendChild(dthead);
            const dtb = elYap("tbody");
            hd.donemler.forEach(d => {
                const r = elYap("tr");
                r.append(elYap("td", "pf-kolon-ad", d.donem), elYap("td", "", ftBinlik(d.satir)));
                gosterilen.forEach(c => r.appendChild(elYap("td", "", pfYuzde((d.paylar || {})[c] || 0))));
                dtb.appendChild(r);
            });
            dt.appendChild(dtb);
            const dsar = elYap("div", "pf-tablo-sar pf-hedef-donem");
            dsar.appendChild(dt);
            hb.appendChild(elYap("div", "pf-alt-baslik", "Dönem Başına"));
            hb.appendChild(dsar);
        }
        analiz.appendChild(hb);
    }

    /* Karar düğmesi */
    if (kararModu) {
        const alt = elYap("div", "pf-karar-alt");
        const ozetEl = elYap("div", "pf-karar-ozet");
        const btn = elYap("button", "secim-onay", "Kararları Onayla ve Devam Et");
        btn.type = "button";
        const ozetYaz = () => {
            const adlar = Object.keys(kararlar);
            const cik = adlar.filter(a => kararlar[a] === "cikar").length;
            const gid = Object.keys(ayniSecim);
            const parca = [];
            if (adlar.length) parca.push(ftBinlik(adlar.length) + " kolon için karar: "
                + ftBinlik(adlar.length - cik) + " tutulacak, " + ftBinlik(cik) + " çıkarılacak.");
            if (gid.length) parca.push(ftBinlik(gid.length) + " birebir ya da neredeyse aynı kolon grubunda kalacak kolon seçildi.");
            const dz = Object.values(duzSecim).flatMap(m => Object.values(m));
            if (dz.length) {
                const birak = dz.filter(x => x === "birak").length;
                parca.push(ftBinlik(dz.length) + " düzeltme kararı: " + ftBinlik(dz.length - birak)
                    + " uygulanacak, " + ftBinlik(birak) + " olduğu gibi kalacak.");
            }
            const cz = Object.keys(cozumSecim);
            if (cz.length) {
                const cikC = cz.filter(a => cozumSecim[a] === "cikar").length;
                parca.push(ftBinlik(cz.length) + " kolon için çözüm: " + ftBinlik(cz.length - cikC)
                    + " kolon çözümle kullanılacak, " + ftBinlik(cikC) + " kolon çıkarılacak.");
            }
            const f = farkSayisi();
            parca.push(f ? "Öneriden farklı seçim: " + ftBinlik(f) + "." : "Bütün seçimler öneriyle aynı.");
            ozetEl.textContent = parca.join(" ");
        };
        kararCizenler.push(ozetYaz);
        btn.onclick = () => {
            if (mesgul || btn.disabled) return;
            const cikar = Object.keys(kararlar).filter(a => kararlar[a] === "cikar");
            const tut = Object.keys(kararlar).length - cikar.length;
            kart.classList.add("kilitli");
            btn.hidden = true;
            btn.disabled = true;
            kararCiz();
            seritCiz(true);                 // son aşama da «Onaylandı»
            geriAlKilit = () => {
                kart.classList.remove("kilitli");
                btn.hidden = false;
                btn.disabled = false;
                kararCiz();
                seritCiz(false);
            };
            const gidler = Object.keys(ayniSecim);
            const ozet = [Object.keys(kararlar).length
                    ? ftBinlik(tut) + " kolon tutuldu, " + ftBinlik(cikar.length) + " kolon çıkarıldı" : "",
                gidler.length ? ftBinlik(gidler.length) + " birebir ya da neredeyse aynı kolon grubunda seçim yapıldı" : "",
                Object.keys(cozumSecim).length ? ftBinlik(Object.keys(cozumSecim).filter(a => cozumSecim[a] !== "cikar").length)
                    + " kolon çözümle kullanılacak" : ""]
                .filter(Boolean).join("; ");
            gonder(ozet || "Kararlar onaylandı", false,
                   { dogrulama: { adim: "veri_profili", cikar: cikar, ayni: Object.assign({}, ayniSecim),
                                  cozum: Object.assign({}, cozumSecim),
                                  duzeltme: JSON.parse(JSON.stringify(duzSecim)) } });
        };
        /* AŞAMA DÜĞMELERİ. Son aşama dışında adım onaylanmaz: "Aşamayı Onayla
           ve Sonrakine Geç" açık aşamanın seçimlerini kaydeder ve sonraki
           aşamanın kartını getirir (/profil_asama; kart yerinde değişir).
           "Önceki Aşama" seçimleri kaydeder (onaylanmış saymaz) ve geri
           döner. Son aşamada adımın onay düğmesi durur. */
        const dugmeler = elYap("div", "pf-asama-dugmeler");
        const asamaHata = elYap("div", "pf-asama-hata");
        asamaHata.hidden = true;
        if (asama && asamaNo) {
            /* "asama": bu kartın gösterdiği aşama. Sunucudaki açık aşama başkaysa
               (yanıt yolda kaybolmuş, sayfa başka sekmede ilerlemiş) sunucu
               seçimleri KAYDETMEZ, güncel aşamanın kartını döndürür; yoksa bu
               aşamanın seçimleri görülmemiş bir aşamaya yazılıp onaylanırdı. */
            const gecisGovdesi = (yon, hedef) => ({ yon: yon, asama: asamaNo, hedef: hedef || undefined,
                cikar: Object.keys(kararlar).filter(a => kararlar[a] === "cikar"),
                ayni: Object.assign({}, ayniSecim), cozum: Object.assign({}, cozumSecim),
                duzeltme: JSON.parse(JSON.stringify(duzSecim)) });
            /* dugme: basılan aşama düğmesi ya da (hedef verildiyse) şeritteki
               kontrol kutusu; kutuda bekleme yazısı durum satırına yazılır,
               hata şeridin altında gösterilir. */
            const asamaGec = (yon, dugme, bekleme, hedef) => {
                if (mesgul || PF_ASAMA.ucakta || PF_DEVAM.ucakta > 0 || kart.classList.contains("kilitli")
                    || kart.classList.contains("pf-karar-aliyor")) return;
                PF_ASAMA.ucakta = true;
                PF_DEVAM.durdu = true;          // bu kartın kendiliğinden karar isteği başlamasın
                const seritten = !!hedef;
                const hataEl = seritten ? seritHata : asamaHata;
                asamaHata.hidden = true;
                seritHata.hidden = true;
                const yaziEl = seritten ? (dugme.querySelector(".pf-asama-durum") || dugme) : dugme;
                const eskiYazi = yaziEl.textContent;
                yaziEl.textContent = bekleme;
                kart.querySelectorAll("button.secim-onay, button.pf-asama-btn").forEach(b => { b.disabled = true; });
                kart.classList.add("pf-asama-geciyor");
                const geriAl = mesaj => {
                    PF_ASAMA.ucakta = false;
                    PF_DEVAM.durdu = false;
                    yaziEl.textContent = eskiYazi;
                    kart.classList.remove("pf-asama-geciyor");
                    kart.querySelectorAll("button.secim-onay, button.pf-asama-btn").forEach(b => { b.disabled = false; });
                    hataEl.textContent = mesaj;
                    hataEl.hidden = false;
                };
                fetch(getWebAppBackendUrl("profil_asama"), {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(ftKimlikGovdesi({ gecis: gecisGovdesi(yon, hedef) }))
                })
                .then(r => r.json())
                .then(d => {
                    if (!(d && d.tamam === true && d.secim_alani && d.secim_alani.tip === "profil")) {
                        geriAl((d && d.hata) || "Kontrol değiştirilemedi.");
                        return;
                    }
                    PF_ASAMA.ucakta = false;
                    if (!kart.isConnected) return;
                    const yeni = profilKartiEkle(d.secim_alani, blok, false);
                    if (yeni && kart.parentNode) {
                        kart.parentNode.insertBefore(yeni, kart);
                        kart.remove();
                        /* Şerit kartın başında olmayabilir (1. aşamada tablonun genelinden sonra). */
                        try { (yeni.querySelector(".pf-asamalar") || yeni).scrollIntoView({ block: "start" }); } catch (e) { /* eski tarayıcı */ }
                        const not = d.uyari && yeni.querySelector(seritten ? ".pf-serit-hata" : ".pf-asama-hata");
                        if (not) { not.textContent = d.uyari; not.hidden = false; }
                    }
                })
                .catch(() => geriAl("Sunucuya ulaşılamadı; kontrol değiştirilemedi."));
            };
            asamayaGit = (hedef, oge) => asamaGec("git", oge, "Açılıyor…", hedef);
            if (asamaNo > 1) {
                const geri = elYap("button", "dg-toplu-btn pf-asama-btn pf-asama-geri", "Önceki Kontrol");
                geri.type = "button";
                geri.onclick = () => asamaGec("geri", geri, "Önceki kontrol açılıyor…");
                dugmeler.appendChild(geri);
            }
            if (!asamaSon) {
                const ileri = elYap("button", "secim-onay pf-asama-btn pf-asama-ileri", "Kontrolü Onayla ve Sonrakine Geç");
                ileri.type = "button";
                ileri.onclick = () => asamaGec("ileri", ileri, "Kontrol kaydediliyor, sonraki kontrol açılıyor…");
                dugmeler.appendChild(ileri);
                btn.hidden = true;              // adımın onayı yalnız son aşamada
                btn.disabled = true;
                btn.classList.remove("secim-onay");
                btn.classList.add("pf-adim-onay-gizli");
            }
        }
        dugmeler.appendChild(btn);
        alt.append(ozetEl, dugmeler, asamaHata);
        kart.appendChild(alt);
    }
    kararCiz();

    if (alan.kayit) kart.appendChild(elYap("div", "pf-kayit", "Profil tablosu: " + alan.kayit));

    const kap = adimKabiAl(blok) || sohbetEl;
    /* Adım onaylanınca son kontrolün kartı yerinde kilitlenir; ardından
       biten adımın TAM kartı (bütün kontroller, gezinilebilir) gelir. İkisi
       üst üste durmasın: tam kart gelince kilitli kontrol kartı kaldırılır. */
    if (asama) kart.dataset.asamaKart = String(asamaNo);
    if (asama && !kararModu && asamaNo === 0)
        kap.querySelectorAll(".pf-kart.kilitli").forEach(e => {
            if (e.dataset.asamaKart && e.dataset.asamaKart !== "0") e.remove();
        });
    kap.appendChild(kart);
    kartHazir.forEach(f => f());
    return kart;
}

/* ==================== 02.3 AI DEĞİŞKEN KEŞFİ (kart) ====================
   02.1.2 ve 02.2 ile aynı mantık: tek tablo, kesimlere ayrılmış. Satır dil
   modelinin önerdiği bir değişkendir: adı, formülü, kodun ölçümü ve Üret /
   Üretme seçimi; açılınca gerekçe, kaynak kolonlar (sözlük açıklamasıyla),
   üretim kodu ve «Örnek Satırlar». Kesimler: üretilecekler, üretilmeyecekler
   (ölçüm yeni bilgi göstermedi ya da siz çıkardınız) ve listeye alınmayan
   öneriler (denetimden geçemeyen, daha önce üretilmiş ya da reddedilmiş;
   nedenleriyle). Onay: {"dogrulama": {"adim": "kesif", "sec": [ad, …]}}. */
const KS_ACIK = new Set();
function kesifKartiEkle(alan, blok) {
    const kart = elYap("div", "secim-kart pf-kart gl-kart ks-kart");
    const kilitli = !!alan.kilitli || !!(blok && blok.kilit);
    if (kilitli) kart.classList.add("kilitli");
    const hip = alan.hipotezler || [];
    const elenen = alan.elenen || [];
    const acikla = alan.kolon_aciklama || {};
    const ES = alan.esik || { artis: 0.02, iliski: 0.95 };
    const secim = {};
    const onceki = Array.isArray(alan.secim) ? new Set(alan.secim) : null;
    hip.forEach(h => { secim[h.ad] = onceki ? onceki.has(h.ad) : !!h.oneri; });
    const sayiYaz = (v, n) => v === null || v === undefined ? "-" : Number(v).toFixed(n).replace(".", ",");
    const artisYaz = v => v === null || v === undefined ? "-" : (v >= 0 || Math.abs(v) < 0.0005 ? "+" : "eksi ") + sayiYaz(Math.abs(v), 3);
    /* Modelde ölçüldüyse (02.2 ile aynı ölçüm) sonuç modeldeki artışa göre; ölçülemediyse IV'ye göre. */
    const DZ_ADI = alan.duzey_adi || {}, BR_ADI = alan.birlikte_adi || {}, DBR_ADI = alan.dogrusal_birlikte_adi || {}, AY_ADI = alan.agac_yok_adi || {};
    const yuzdeYaz = p_ => p_ === null || p_ === undefined ? "" : (p_ * 100 < 0.1 ? "%0,1'den az" : "%" + sayiYaz(p_ * 100, p_ * 100 < 10 ? 1 : 0));
    const dususYaz = v => v === null || v === undefined ? "-" : (v >= 0 || Math.abs(v) < 0.00005 ? "+" : "eksi ") + sayiYaz(Math.abs(v), 4);
    const degerlendir = m => {
        if (!m || m.hata) return ["", "Ölçülemedi"];
        if (m.iv === null || m.iv === undefined) return ["", "Ölçülmedi"];
        const dz_ = m.duzey;
        if (dz_ && (dz_.b || dz_.l || dz_.d !== "olculemedi" || (dz_.a !== "olculemedi" && dz_.a !== "olculmez"))) {
            const d = dz_.l ? dz_.l === "d" : dz_.d === "belirgin", a = dz_.b ? dz_.b === "d" : dz_.a === "belirgin";
            if (d && a) return ["gl-k-yeni", "İki modelde yeni bilgi"];
            if (d) return ["gl-k-yeni", "Doğrusal modelde yeni bilgi"];
            if (a) return ["gl-k-yeni", "Ağaç modelinde yeni bilgi"];
            if (dz_.b === "t") return ["gl-k-ayni", "Başka bir kolonun tekrarı"];
            return ["gl-k-zayif", "Modelde yeni bilgi yok"];
        }
        if (m.iliski !== null && m.iliski !== undefined && m.iliski >= ES.iliski) return ["gl-k-ayni", "Kaynakla aynı bilgi"];
        if (m.artis === null || m.artis === undefined) return m.iv >= ES.artis ? ["gl-k-yeni", "Hedefle ilişkili"] : ["gl-k-zayif", "Hedefle ilişkisi zayıf"];
        return m.artis >= ES.artis ? ["gl-k-yeni", "Yeni bilgi"] : ["gl-k-zayif", "Belirgin artış yok"];
    };
    const bas = elYap("div", "pf-bas");
    bas.appendChild(elYap("b", "pf-baslik", "AI Değişken Keşfi"));
    kart.appendChild(bas);
    kart.appendChild(elYap("div", "gl-amac", "Dil modeli, kural tabanlı üretimin kalıplarına girmeyen yeni değişkenler önerir. Her formül önce denetimden geçer, "
        + "sonra kod üretilecek kolonu Train satırlarında ölçer" + (alan.olcum_var ? "" : " (bu çalışmada hedef iki sınıflı olmadığı için ölçüm yok)")
        + ". Ölçümü yeni bilgi gösterenler «Üret» ile gelir; değiştirir ve onaylarsınız."));
    /* Sayılar */
    const karolar = elYap("div", "pf-karolar");
    const karoEl = {};
    [["one", "Önerilen Değişken", ""], ["uret", "Üretilecek", "tamam"], ["yeni", "Ölçümü Yeni Bilgi Gösteren", "bilgi"], ["dis", "Listeye Alınmayan Öneri", "karar"]].forEach(([a, et, sn]) => {
        const k = elYap("div", "pf-karo" + (sn ? " " + sn : ""));
        const d = elYap("div", "pf-karo-deger", "");
        k.append(d, elYap("div", "pf-karo-etiket", et));
        karolar.appendChild(k);
        karoEl[a] = d;
    });
    karolar.style.setProperty("--pf-karo-sayi", "4");
    kart.appendChild(karolar);
    const toplu = elYap("div", "pf-toplu ks-toplu");
    const govde = elYap("div", "ks-govde");
    kart.append(toplu, govde);
    const ORNEK = {};
    const ornekIste = ad => {
        if (ORNEK[ad]) return;
        ORNEK[ad] = { bekliyor: true };
        fetch(getWebAppBackendUrl("kesif_ornek"), { method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID, ad: ad }) })
            .then(r => r.json()).then(j => { ORNEK[ad] = (j && j.tamam === true && j.ornek) ? j.ornek : { hata: (j && j.hata) || "Örnek satırlar alınamadı." }; ciz(); })
            .catch(() => { ORNEK[ad] = { hata: "Sunucuya ulaşılamadı; örnek satırlar alınamadı." }; ciz(); });
    };
    const ornekGoster = new Set();
    const alt = elYap("div", "pf-karar-alt");
    const ozetEl = elYap("div", "pf-karar-ozet");
    alt.appendChild(ozetEl);
    let btn = null;
    function ciz() {
        const kilit = kart.classList.contains("kilitli");
        const uret = hip.filter(h => secim[h.ad]), yok = hip.filter(h => !secim[h.ad]);
        karoEl.one.textContent = ftBinlik(hip.length);
        karoEl.uret.textContent = ftBinlik(uret.length);
        karoEl.yeni.textContent = alan.olcum_var ? ftBinlik(hip.filter(h => degerlendir(h.olcum)[0] === "gl-k-yeni").length) : "-";
        karoEl.dis.textContent = ftBinlik(elenen.length);
        toplu.textContent = "";
        if (!kilit && hip.length) {
            toplu.appendChild(elYap("span", "pf-toplu-not", "Tek tıkla:"));
            [["Ölçüme Göre Önerilenleri Seç", h => !!h.oneri], ["Hepsini Üret", () => true], ["Hiçbirini Üretme", () => false]].forEach(([yazi, f]) => {
                const b = elYap("button", "dg-toplu-btn", yazi);
                b.type = "button";
                b.onclick = () => { if (kart.classList.contains("kilitli")) return; hip.forEach(h => { secim[h.ad] = !!f(h); }); ciz(); };
                toplu.appendChild(b);
            });
        }
        govde.textContent = "";
        const tablo = elYap("table", "dg-tablo pf-tablo pf-tablo-yeni gl-ad-tablo ks-tablo");
        const thead = elYap("thead"), htr = elYap("tr");
        ["Değişken", "Formül", "Kodun Ölçümü", "Seçiminiz", ""].forEach(b_ => htr.appendChild(elYap("th", "", b_)));
        thead.appendChild(htr); tablo.appendChild(thead);
        const tbody = elYap("tbody");
        const kesim = (ad, n, not, sinif) => {
            const ks = elYap("tr", "pf-kesim " + sinif);
            const td = elYap("td"); td.colSpan = 5;
            td.append(elYap("b", "pf-kesim-ad", ad), elYap("span", "pf-kesim-sayi", ftBinlik(n) + " değişken"), elYap("span", "pf-kesim-not", not));
            ks.appendChild(td); tbody.appendChild(ks);
        };
        const satir = (h, uretilecek) => {
            const acik = KS_ACIK.has(h.ad);
            const farkli = secim[h.ad] !== !!h.oneri;
            const tr = elYap("tr", "pf-kontrol ks-satir " + (uretilecek ? "pf-r-tamam" : "pf-r-bilgi") + (acik ? " acik" : ""));
            tr.dataset.ad = h.ad;
            const adTd = pfKontrolHucresi(h.ad, h.gerekce || "", h.onceki ? "Önceki turda üretildi" : "");
            const fTd = elYap("td", "ks-formul");
            const kd = document.createElement("code"); kd.className = "ks-ifade"; kd.textContent = h.ifade; fTd.appendChild(kd);
            const oTd = elYap("td", "gl-ad-olcum");
            const dgr = degerlendir(h.olcum), m = h.olcum || {};
            oTd.appendChild(elYap("div", "gl-ad-deger " + dgr[0], dgr[1]));
            /* MODELDEKİ ÖLÇÜM (02.2 ile aynı): kendi kaynak kolonlarıyla ve bütün kolonlarla aynı modelde. */
            if (!m.hata && m.duzey) {
                const olc = elYap("div", "gl-olc");
                const mSat = (ad_, artis, p_, duzey, yokMetni, etiket, yaz_, ipucu) => {
                    const d = elYap("div", "gl-olc-sat gl-olc-" + (duzey || "olculemedi"));
                    d.appendChild(elYap("span", "gl-olc-ad", ad_));
                    if (artis === null || artis === undefined) d.appendChild(elYap("span", "gl-olc-yok", yokMetni || "ölçülemedi"));
                    else {
                        d.appendChild(elYap("span", "gl-olc-artis", (yaz_ || artisYaz)(artis)));
                        if (p_ !== null && p_ !== undefined) d.appendChild(elYap("span", "gl-olc-sans", "şans " + yuzdeYaz(p_)));
                    }
                    d.appendChild(elYap("span", "gl-olc-duzey", etiket || DZ_ADI[duzey] || ""));
                    if (ipucu) d.title = ipucu;
                    olc.appendChild(d);
                };
                const bas_ = t => olc.appendChild(elYap("div", "gl-olc-bas", t));
                const bl = m.birlikte || {}, dg_ = bl.dog || null;
                if (m.duzey.b || m.duzey.l) {
                    bas_("Bütün kolonlarla aynı modelde");
                    if (dg_) mSat("Doğrusal", dg_.a !== null && dg_.a !== undefined ? dg_.a : null, dg_.a !== null && dg_.a !== undefined ? dg_.p : null,
                        dg_.k === "d" ? "belirgin" : "yok", "yok", DBR_ADI[dg_.k] || "", dususYaz,
                        "Kolon, tablodaki bütün sayısal kolonlarla kurulan doğrusal modele eklenince C-value artışı.");
                    if (bl.bk) mSat("Ağaç", bl.bk === "d" ? bl.bd : null, bl.bk === "d" ? bl.bp : null, bl.bk === "d" ? "belirgin" : "yok",
                        bl.bk === "t" ? "tekrar" : "yok", BR_ADI[bl.bk] || "", dususYaz,
                        "Kolon, tablodaki bütün sayısal kolonlarla aynı ağaç modelinde karıştırılınca C-value düşüşü.");
                }
                bas_("Kendi kaynak kolonlarıyla");
                mSat("Doğrusal", m.uyum, m.uyum_p, m.duzey.d, "ölçülemedi", "", null, "Kolon, kendi kaynak kolonlarıyla birlikte lojistik modelde.");
                mSat("Ağaç", m.agac, m.agac_p, m.duzey.a, m.agac_yok === "tek_kaynak" ? "ölçülmez" : "ölçülemedi", "", null,
                     m.agac === null || m.agac === undefined ? (AY_ADI[m.agac_yok] || "") : "Kolon, kendi kaynak kolonlarıyla birlikte ağaç modelinde.");
                oTd.appendChild(olc);
            }
            if (m.hata) oTd.appendChild(elYap("div", "gl-ad-olcum-alt", m.hata));
            else if (m.iv !== null && m.iv !== undefined) oTd.appendChild(elYap("div", "gl-ad-olcum-alt", "IV " + sayiYaz(m.iv, 3)
                + (m.kaynak_iv !== null && m.kaynak_iv !== undefined ? " · en iyi kaynak " + (m.kaynak_kolon || "") + " IV " + sayiYaz(m.kaynak_iv, 3) + " (" + artisYaz(m.artis) + ")" : "")
                + (m.iliski !== null && m.iliski !== undefined ? " · kaynakla ilişki " + sayiYaz(m.iliski, 2) : "")));
            const sTd = elYap("td", "pf-secim-hucre");
            const grup = elYap("div", "pf-karar");
            grup.setAttribute("role", "group");
            grup.setAttribute("aria-label", h.ad + " seçimi");
            const dU = elYap("button", "pf-karar-btn pf-karar-tut" + (secim[h.ad] ? " secili" : ""), "Üret");
            const dY = elYap("button", "pf-karar-btn pf-karar-cikar" + (secim[h.ad] ? "" : " secili"), "Üretme");
            dU.type = dY.type = "button";
            dU.disabled = dY.disabled = kilit;
            dU.onclick = e => { e.stopPropagation(); if (!kart.classList.contains("kilitli")) { secim[h.ad] = true; ciz(); } };
            dY.onclick = e => { e.stopPropagation(); if (!kart.classList.contains("kilitli")) { secim[h.ad] = false; ciz(); } };
            grup.append(dU, dY);
            sTd.appendChild(grup);
            sTd.appendChild(elYap("div", "pf-secim-kaynak" + (farkli ? " farkli" : ""), farkli ? "Öneriden farklı" : (h.oneri_neden || "")));
            const acTd = elYap("td", "pf-ac-hucre");
            const ac = elYap("button", "dg-toplu-btn pf-ac" + (acik ? " acik" : ""), acik ? "Kapat" : "Aç");
            ac.type = "button";
            const degis = () => { if (KS_ACIK.has(h.ad)) KS_ACIK.delete(h.ad); else KS_ACIK.add(h.ad); ciz(); };
            ac.onclick = e => { e.stopPropagation(); degis(); };
            tr.onclick = e => { if (e.target.closest("button, a, input, select")) return; degis(); };
            acTd.appendChild(ac);
            tr.append(adTd, fTd, oTd, sTd, acTd);
            tbody.appendChild(tr);
            if (!acik) return;
            const dr = elYap("tr", "pf-detay gl-ad-detay");
            const td = elYap("td"); td.colSpan = 5;
            const kutu = elYap("div", "pf-kural-kutu gl-ad-kutu");
            const acikEl = elYap("div", "gl-ad-acikla");
            const sat = (et, deger) => { if (!deger) return; const d = elYap("div", "gl-kat-sat"); d.append(elYap("b", "", et), elYap("span", "", deger)); acikEl.appendChild(d); };
            sat("Dil modelinin gerekçesi", h.gerekce);
            sat("Formül", h.ifade);
            sat("Kodun önerisi", h.oneri_neden);
            kutu.appendChild(acikEl);
            if ((h.kolonlar || []).length) {
                const kt = elYap("table", "dg-tablo gl-dg-tablo ks-kaynak");
                const kh = elYap("thead"), khr = elYap("tr");
                ["Kaynak Kolon", "Sözlük Açıklaması"].forEach(b_ => khr.appendChild(elYap("th", "", b_)));
                kh.appendChild(khr); kt.appendChild(kh);
                const kb = elYap("tbody");
                h.kolonlar.forEach(c => { const r = elYap("tr"); r.append(elYap("td", "gl-dg-kolon", c), elYap("td", acikla[c] ? "" : "gl-dg-yok", acikla[c] || "Açıklama yok")); kb.appendChild(r); });
                kt.appendChild(kb);
                kutu.appendChild(kt);
            }
            if (h.kod) { const kd2 = document.createElement("code"); kd2.className = "gl-ornek-kod"; kd2.textContent = h.kod; kutu.appendChild(kd2); }
            const ob = elYap("button", "dg-toplu-btn ks-ornek-btn", ornekGoster.has(h.ad) ? "Örnekleri Kapat" : "Örnek Satırlar");
            ob.type = "button";
            ob.title = "Train'den birkaç satırda kaynak değerleri ve kodun ürettiği değeri yan yana gösterir.";
            ob.onclick = () => { if (ornekGoster.has(h.ad)) ornekGoster.delete(h.ad); else { ornekGoster.add(h.ad); ornekIste(h.ad); } ciz(); };
            kutu.appendChild(ob);
            if (ornekGoster.has(h.ad)) kutu.appendChild(ornekTablosu(ORNEK[h.ad] || { bekliyor: true }));
            td.appendChild(kutu); dr.appendChild(td); tbody.appendChild(dr);
        };
        if (uret.length) { kesim("Üretilecek Değişkenler", uret.length, "Onaylayınca veri setine eklenir.", "ks-kesim-uret"); uret.forEach(h => satir(h, true)); }
        if (yok.length) { kesim("Üretilmeyecek Değişkenler", yok.length, "Ölçüm yeni bilgi göstermedi ya da siz çıkardınız; «Üret» ile ekleyebilirsiniz.", "ks-kesim-yok"); yok.forEach(h => satir(h, false)); }
        if (elenen.length) {
            const ks = elYap("tr", "pf-kesim ks-kesim-dis");
            const td = elYap("td"); td.colSpan = 5;
            td.append(elYap("b", "pf-kesim-ad", "Listeye Alınmayan Öneriler"), elYap("span", "pf-kesim-sayi", ftBinlik(elenen.length) + " öneri"), elYap("span", "pf-kesim-not", "Dil modeli önerdi ama kod listeye almadı; nedeni yanında."));
            ks.appendChild(td); tbody.appendChild(ks);
            elenen.forEach(x => {
                const tr = elYap("tr", "pf-kontrol ks-dis-satir pf-r-pasif");
                const ad = pfKontrolHucresi(x.ad, "", "");
                const nd = elYap("td", "pf-sebep", (x.tur === "tekrar" ? "Daha önce üretilmiş ya da reddedilmiş: " : "Denetimden geçemedi: ") + (x.neden || ""));
                nd.colSpan = 3;
                tr.append(ad, nd, elYap("td", "", ""));
                tbody.appendChild(tr);
            });
        }
        if (!hip.length && !elenen.length) { const r = elYap("tr"), t0 = elYap("td", "gl-not", "Öneri yok."); t0.colSpan = 5; r.appendChild(t0); tbody.appendChild(r); }
        tablo.appendChild(tbody);
        const sar = elYap("div", "pf-tablo-sar");
        sar.appendChild(tablo);
        govde.appendChild(sar);
        const fark = hip.filter(h => secim[h.ad] !== !!h.oneri).length;
        ozetEl.textContent = (kilitli ? "Onaylanan: " : "") + ftBinlik(hip.length) + " öneriden " + ftBinlik(uret.length) + " değişken üretilecek"
            + (fark ? "; " + ftBinlik(fark) + " seçim ölçüme göre öneriden farklı." : ".");
        if (btn) btn.hidden = kilit;
    }
    if (!kilitli) {
        btn = elYap("button", "secim-onay", "Kararları Onayla ve Üret");
        btn.type = "button";
        btn.onclick = () => {
            if (mesgul || btn.disabled) return;
            kart.classList.add("kilitli");
            btn.disabled = true;
            ciz();
            geriAlKilit = () => { kart.classList.remove("kilitli"); btn.disabled = false; ciz(); };
            const sec = hip.filter(h => secim[h.ad]).map(h => h.ad);
            gonder(ftBinlik(sec.length) + " değişken üretilsin", false, { dogrulama: { adim: "kesif", sec: sec } });
        };
        alt.appendChild(btn);
    }
    kart.appendChild(alt);
    ciz();
    (adimKabiAl(blok) || sohbetEl).appendChild(kart);
    return kart;
}

/* «Örnek Satırlar» tablosu (02.3): kaynak ve üretilen değerler yan yana. */
function ornekTablosu(v) {
    const kutu = elYap("div", "gl-ornek");
    if (v.bekliyor) { kutu.appendChild(elYap("div", "gl-not", "Örnek satırlar hesaplanıyor…")); return kutu; }
    if (v.hata) { kutu.appendChild(elYap("div", "gl-uyari", v.hata)); return kutu; }
    const ur = v.uretilen || [], ka = v.kaynak || [];
    kutu.appendChild(elYap("div", "gl-ornek-bas", "Train'den " + ftBinlik((v.satirlar || []).length) + " satır: kaynak kolonların değeri ve kodun ürettiği değer. "
        + "Satırlar üretilen kolonun en küçüğünden en büyüğüne seçilir; değerler veri setinizden okunur."));
    const sar = elYap("div", "pf-ic-kap gl-ornek-sar");
    const t = elYap("table", "dg-tablo gl-ornek-tablo");
    const th = elYap("thead"), hr = elYap("tr");
    if (v.kimlik) hr.appendChild(elYap("th", "", v.kimlik));
    ka.forEach(k_ => { const h_ = elYap("th", "gl-ornek-kaynak", ""); h_.append(elYap("div", "", k_), elYap("div", "pf-th-alt", "kaynak")); hr.appendChild(h_); });
    ur.forEach(u => { const h_ = elYap("th", "gl-ornek-uretilen", ""); h_.append(elYap("div", "", u), elYap("div", "pf-th-alt", "üretilen")); hr.appendChild(h_); });
    th.appendChild(hr); t.appendChild(th);
    const tb = elYap("tbody");
    const yaz = x => x === null || x === undefined ? "boş" : typeof x === "number" ? String(x).replace(".", ",") : String(x);
    (v.satirlar || []).forEach(r => {
        const tr_ = elYap("tr");
        r.forEach((x, i) => tr_.appendChild(elYap("td", (i >= r.length - ur.length ? "gl-ornek-uretilen" : "") + (x === null || x === undefined ? " gl-ornek-bos" : ""), yaz(x))));
        tb.appendChild(tr_);
    });
    t.appendChild(tb); sar.appendChild(t); kutu.appendChild(sar);
    return kutu;
}

/* ==================== 02.2 KURAL TABANLI DEĞİŞKEN ÜRETİMİ ====================
   Tek sütun. ÜSTTE süzgeç çubuğu: birim tipi (tek kolon, pencere ailesi,
   kolon çifti, kolon grubu, satır düzeyi), durum (üretilecek, üretilmeyecek,
   öneriden farklı), dönüşüm ve arama; çiplerdeki sayılar canlıdır. DÖRT
   sekme: Birimler (kararlar; birim açılınca kolonlar, sayılar, gerekçe,
   ölçüm, seçilebilen ve uygulanamayan dönüşümler), Üretim Planı (her birim
   ve dönüşüm bir satır: kolon sayısı, durum, öneren, ölçüm; satırdan
   çıkarılır ya da geri eklenir), Üretime Girmeyen (koda göre hiç girmeyen
   kolonlar ve nedeni) ve Dönüşümler (katalog). ALTTA sohbet: plan dil
   modeliyle tartışılır; önerdiği değişiklikler Uygula ile kararlara geçer.
   Onayla: son kararlar gönderilir ({"dogrulama": {"adim": "kural",
   "karar": {...}}}). */
const GL_ACIK = new Set();
/* Model sınamaları tablosunda bakılan dilim (en yüksek puanlı ilk %D); kart yeniden çizilince korunur. */
let GL_SINAMA_DILIM = "10";
/* 02.2 adım adım düzenin görünüm durumu (kart yeniden çizilince korunur):
   açık adım, açık dönüşümler, "bütün birimler" görünümü açık dönüşümler,
   ayrıntısı açık (birim|dönüşüm) çiftleri, sayfa sınırları, arama. */
/* Gini = 2 × C-value − 1 (gösterim; sunucu C-value saklar). */
const gini4 = c => c === null || c === undefined ? "-" : (2 * Number(c) - 1).toFixed(4).replace(".", ",");
const GL_ADIM = { no: 1, acik: new Set(), tum: new Set(), fark: new Set(), ayrinti: new Set(), ornek: new Set(), sayfa: {}, ara: "", uzman: false, sohbet: false, degerGerek: "" };
/* 02.2 bekleme kartı: dil modeli bütün birimlere karar verene (ve aileler
   arası ilişkileri önerene) kadar kararlar gösterilmez; ilerleme gösterilir,
   iş bitince kart kararlarla açılır. */
function gelenekselBekleKarti(alan, blok) {
    const kart = elYap("div", "secim-kart pf-kart gl-kart gl-bekle-kart");
    const bas = elYap("div", "pf-bas");
    bas.appendChild(elYap("b", "pf-baslik", "Kural Tabanlı Değişken Üretimi"));
    kart.appendChild(bas);
    const baslik = elYap("div", "gl-bekle-baslik", "");
    const cubuk = elYap("div", "gl-bekle-cubuk");
    const dolgu = elYap("div", "gl-bekle-dolgu");
    cubuk.appendChild(dolgu);
    const ayrinti = elYap("div", "gl-not", "");
    /* KOLON GRUPLARININ O ANKİ SAYISI: sunucudan her yoklamada gelir (iş yeni kolon çiftleri
       buldukça artar). Sabit yazı değildir. */
    const sayim = elYap("div", "gl-bekle-sayim", "");
    /* İŞİN EVRELERİ: sıradaki evre kalın, bitenler soluk. */
    const EVRELER = [["cift", "Aday çiftler", "Modelin birlikte kullandığı kolon çiftleri alınır; bütün kolon çiftleri taranır."],
                     ["olcum", "Ölçüm", "Her dönüşüm kendi kaynak kolonlarıyla doğrusal ve ağaç modelinde ölçülür."],
                     ["birlikte", "Birlikte ölçüm", "Üretilen kolonlar bütün kolonlarla aynı modelde denenir; tekrar edenler elenir."],
                     ["nesil", "Üst nesiller", "Yeni bilgi veren üretilmiş kolonlar yeniden girdi olur; onların dönüşümleri ve çiftleri ölçülür."],
                     ["birim", "Dil modeli", "Her dönüşüm için karar ve gerekçe (kodun ölçümüne ve kolonun anlamına bakar)."],
                     ["arasi", "Ek ilişkiler", "Dil modeli anlamca ilişkili ölçü çiftleri önerir; kod doğrular ve ölçer."]];
    const adimlar = elYap("ul", "gl-bekle-adimlar");
    const evreEl = {};
    EVRELER.forEach(([k, a, t]) => {
        const li = elYap("li", "");
        li.append(elYap("b", "", a + ": "), elYap("span", "", t));
        evreEl[k] = li;
        adimlar.appendChild(li);
    });
    kart.append(baslik, cubuk, ayrinti, sayim, adimlar);
    const ciz = b => {
        b = b || {};
        const gs = b.grup_sayim;
        sayim.textContent = gs && gs.toplam ? ftBinlik(gs.toplam) + " kolon grubu: " + ftBinlik(gs.kolon || 0) + " tek kolon, "
            + ftBinlik(gs.aile || 0) + " pencere ailesi, " + ftBinlik(gs.cift || 0) + " kolon çifti ve alt kırılım grubu"
            + (gs.satir ? ", " + ftBinlik(gs.satir) + " satır düzeyi" : "") + (gs.nesil ? ", " + ftBinlik(gs.nesil) + " üst nesil grubu" : "")
            + (b.evre === "cift" ? " (çiftler aranıyor; sayı artabilir)" : "") + "." : "";
        const sira_ = EVRELER.findIndex(x => x[0] === (b.evre || "birim"));
        const toplam = Number(b.toplam || 0), biten = Number(b.biten || 0);
        /* AYNI ANDA ÇALIŞAN EVRELER: dil modeli, hesap sürerken de çalışır (ağ beklemesi hesabı yavaşlatmaz).
           Sunucu hangi evrelerin aynı anda çalıştığını söyler; onlar da "çalışıyor" görünür. */
        const esz = new Set(Array.isArray(b.es_zamanli) ? b.es_zamanli : []);
        EVRELER.forEach(([k], i) => {
            evreEl[k].classList.toggle("aktif", i === sira_ || (i > sira_ && esz.has(k)));
            evreEl[k].classList.toggle("bitti", i < sira_);
        });
        const eszNot = (esz.has("birim") && toplam ? " Aynı anda dil modeli ilk neslin gruplarını değerlendiriyor: "
            + ftBinlik(biten) + " / " + ftBinlik(toplam) + "." : "")
            + (esz.has("arasi") ? " Aynı anda ek ilişkiler de soruluyor." : "");
        const oran = toplam ? Math.min(1, biten / toplam) : (b.evre === "arasi" ? 1 : 0);
        dolgu.style.width = Math.round(oran * 100) + "%";
        const dk = Math.floor((b.gecen || 0) / 60), sn = (b.gecen || 0) % 60;
        const sure = (dk ? dk + " dk " : "") + sn + " sn";
        if (b.evre === "cift") {
            dolgu.style.width = "0%";
            baslik.textContent = "Birlikte işe yarayan kolon çiftleri aranıyor";
            ayrinti.textContent = "Bütün kolonlarla bir ağaç modeli kuruluyor: modelin birlikte kullandığı kolon çiftleri alınıyor, "
                + "ayrıca bütün kolon çiftleri tek tek taranıyor (modelin açıklayamadığı ortak etki). Bulunanlar 3. adımın adayları olacak. Geçen süre " + sure + ".";
        } else if (b.evre === "birlikte") {
            const t = Number(b.birlikte_toplam || 0), n = Number(b.birlikte_biten || 0);
            dolgu.style.width = (t ? Math.round(100 * n / t) : 0) + "%";
            baslik.textContent = "Üretilen kolonlar bütün kolonlarla aynı modelde deneniyor: " + ftBinlik(n) + " / " + ftBinlik(t);
            ayrinti.textContent = "Üretilen kolonlar parti parti, bütün ham kolonlarla aynı ağaç modeline konuyor; yeni bilgi vermeyen ve "
                + "birbirinin tekrarı olan eleniyor, kalanlar çıkarılıp model yeniden kurularak sınanıyor. Geçen süre " + sure + ".";
        } else if (b.evre === "nesil") {
            dolgu.style.width = "100%";
            baslik.textContent = (b.nesil_no || 2) + ". nesil: üretilen kolonlar yeniden girdi oluyor";
            ayrinti.textContent = "Yeni bilgi veren üretilmiş kolonların kendi dönüşümleri (oranın logaritması gibi) ve başka kolonlarla çiftleri "
                + "(oran çarpı üçüncü bir kolon gibi) kuruluyor; " + (b.nesil_asama === "olcum" ? "şimdi ölçülüyorlar" : "şimdi aday çiftler aranıyor")
                + ". Önceki neslin yeni bilgi veren kolonları taban modeldedir. Geçen süre " + sure + "." + eszNot;
        } else if (b.evre === "olcum") {
            const t = Number(b.olcum_toplam || 0), n = Number(b.olcum_biten || 0);
            dolgu.style.width = (t ? Math.round(100 * n / t) : 0) + "%";
            baslik.textContent = "Dönüşümlerin modele katkısı ölçülüyor: " + ftBinlik(n) + " / " + ftBinlik(t);
            ayrinti.textContent = "Her dönüşümün ürettiği kolon doğrusal ve ağaç modeline eklenip ayırma gücündeki artış eğitim satırlarında"
                + (b.ornek_notu ? "" : ", örneklemesiz") + " ölçülüyor; dil modeli kararını bu sonuçlara göre verecek. Geçen süre " + sure + ".";
        } else if (b.evre === "arasi") {
            baslik.textContent = "Dil modeli aileler arası ilişkileri öneriyor";
            ayrinti.textContent = ftBinlik(biten) + " grubun kararı alındı. Geçen süre " + sure + ".";
        } else {
            baslik.textContent = "Dil modeli kolon gruplarını değerlendiriyor: " + ftBinlik(biten) + " / " + ftBinlik(toplam);
            const tur = Number(b.tur || 1);
            ayrinti.textContent = (tur === 1 ? "1. tur: gruplar 12'şerli parçalarla soruluyor."
                : tur === 2 ? "2. tur: cevapsız kalan gruplar 4'erli parçalarla yeniden soruluyor."
                : "3. tur: hâlâ cevapsız kalan gruplar teker teker soruluyor.")
                + " Geçen süre " + sure + ". Kart bütün kararlar gelince açılır." + eszNot;
        }
        /* BÜYÜK VERİ: ölçümler Train satırlarının örneğinde yapılıyorsa her evrede söylenir (metin sunucudan). */
        if (b.ornek_notu) ayrinti.textContent += " " + b.ornek_notu;
    };
    ciz(alan.bekliyor);
    let bitti = false, hataSayisi = 0;
    const yokla = () => {
        if (bitti || !document.body.contains(kart)) return;
        fetch(getWebAppBackendUrl("geleneksel_oneri_durum"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID })
        }).then(r => r.json()).then(j => {
            hataSayisi = 0;
            if (j.tamam && j.bitti && j.kart) {
                bitti = true;
                const gecici = elYap("div");
                kart.replaceWith(gecici);
                gelenekselKartiEkle(j.kart, Object.assign({}, blok || {}, { _yer: gecici }));
                return;
            }
            if (j.tamam) ciz(j.bekliyor);
            else ayrinti.textContent = j.hata || "Durum okunamadı; yeniden deneniyor.";
            setTimeout(yokla, 3000);
        }).catch(() => {
            hataSayisi += 1;
            ayrinti.textContent = "Durum okunamadı; yeniden deneniyor.";
            setTimeout(yokla, Math.min(30000, 3000 * (hataSayisi + 1)));
        });
    };
    setTimeout(yokla, 1500);
    if (blok && blok._yer) { blok._yer.replaceWith(kart); return; }
    (adimKabiAl(blok) || sohbetEl).appendChild(kart);
}

function gelenekselKartiEkle(alan, blok) {
    /* Yalnız İLK açılışta bekleme kartı; model türü değişimi gibi sonraki
       işlerde kart açık kalır, üstte ilerleme görünür. */
    if (alan.bekliyor && alan.bekliyor.ilk !== false && !alan.kilitli && !(blok && blok.kilit))
        return gelenekselBekleKarti(alan, blok);
    const kart = elYap("div", "secim-kart pf-kart gl-kart");
    const kilitli = !!alan.kilitli || !!(blok && blok.kilit);
    if (kilitli) kart.classList.add("kilitli");
    const katalog = {};
    (alan.katalog || []).forEach(k => { katalog[k.kod] = k; });
    const kodAdi = kod => (katalog[kod] || {}).ad || kod;
    /* Model türü ayrımı yok: üretilenler ağaç ve doğrusal modelin ikisine de
       uygun; birimde mümkün olan her dönüşüm seçilebilir. */
    const modelTuru = "hepsi";
    const gereksiz = c => false;
    const mumkunGor = b => (b.mumkun || []).filter(c => !gereksiz(c));
    const birimler = alan.birimler || [];
    const oneri = alan.oneri || {};
    const karar = {};
    const kopya = v => JSON.parse(JSON.stringify(v || {}));
    /* Karar: seçili dönüşümler (sec), parametreleri (param) ve seçili bir
       dönüşümün üretilmeyecek kolonları (haric: {dönüşüm: [kolon adı]}). */
    birimler.forEach(b => {
        const k = (alan.karar || {})[b.id] || oneri[b.id] || { sec: [], param: {} };
        karar[b.id] = { sec: (k.sec || []).slice(), param: kopya(k.param), haric: kopya(k.haric) };
    });
    const ayni = (a, b) => JSON.stringify((a || []).slice().sort()) === JSON.stringify((b || []).slice().sort());
    const haricAyni = (a, b, sec) => (sec || []).every(c => ayni((a || {})[c], (b || {})[c]));
    const farkli = id => !ayni(karar[id].sec, (oneri[id] || {}).sec)
        || JSON.stringify(karar[id].param || {}) !== JSON.stringify((oneri[id] || {}).param || {})
        || !haricAyni(karar[id].haric, (oneri[id] || {}).haric, karar[id].sec);
    /* Kolon bazında ölçüm: her dönüşümün ürettiği her kolonun adı, IV'si,
       kaynağa göre artışı, kaynakla ilişkisi ve doğrusal uyumu. Sunucudan
       ayrı istenir (kart hafif kalır): açılışta önerilen ve seçili bütün
       (birim, dönüşüm) çiftleri, birim açılınca o birimin öbür dönüşümleri.
       Satır: [ad, IV, artış, ilişki, doğrusal uyum, yeni bilgi mi (0 ya da 1)]. */
    const KOL = {};
    const kolIstenen = new Set();
    const kolSatir = (id, c) => (KOL[id] || {})[c] || null;
    const olculen = (b, c) => !!(((b.katki || {}).kodlar || {})[c]);
    const kodKolonSayisi = (b, c) => {
        const s = kolSatir(b.id, c);
        if (s) return s.length;
        const m = ((b.katki || {}).kodlar || {})[c];
        if (m && m.kolon_sayisi) return m.kolon_sayisi;
        const n = (b.kolonlar || []).length, g = (katalog[c] || {}).grup;
        if (b.tur === "satir") return 2;
        if (c === "yogunlasma") return 2 * (b.gruplar || [1]).length;
        if (g === "cift") return (b.ciftler || [1]).length;
        if (["oran", "fark", "norm", "buyume"].includes(c)) return n - 1;
        if (["egim", "dk", "ardisik", "en_yogun"].includes(c)) return 1;
        if (["oran_tum", "fark_tum"].includes(c)) return n * (n - 1) / 2;
        if (["donem", "donem_oran"].includes(c)) return n - 1;
        if (c === "donem_pay") return n;
        if (c === "onehot") return Math.min(Number(b.tekil || 0), 10);
        if (c === "segment") return 2 * n;
        return n;
    };
    const kolonSayisi = (b, sec, haric) => (sec || []).reduce((t, c) =>
        t + Math.max(0, kodKolonSayisi(b, c) - ((haric || {})[c] || []).length), 0);
    /* Bir dönüşüm eklenince dışarıda kalacak kolonlar: öneride varsa önerinin
       seçimi; yoksa ölçüme göre yeni bilgi taşımayanlar (en az bir kolon yeni
       bilgi taşıyorsa). Ölçüm satırları henüz gelmediyse null. */
    const varsayilanHaric = (b, c) => {
        const o = oneri[b.id] || {};
        if ((o.sec || []).includes(c)) return ((o.haric || {})[c] || []).slice();
        const s = kolSatir(b.id, c);
        if (!s) return olculen(b, c) ? null : [];
        const degersiz = s.filter(r => !r[5]).map(r => r[0]);
        return degersiz.length && degersiz.length < s.length ? degersiz : [];
    };
    const haricBekleyen = new Set();
    const kodEkle = (b, c) => {
        const k = karar[b.id];
        if (!k.sec.includes(c)) k.sec.push(c);
        const h = varsayilanHaric(b, c);
        if (h === null) { haricBekleyen.add(b.id + "|" + c); delete k.haric[c]; }
        else if (h.length) k.haric[c] = h; else delete k.haric[c];
    };
    const kodCikar = (b, c) => {
        const k = karar[b.id];
        k.sec = k.sec.filter(x => x !== c);
        delete k.param[c]; delete k.haric[c];
        haricBekleyen.delete(b.id + "|" + c);
    };
    const kolonIste = (istek, sonra) => {
        const temiz = {}, anahtarlar = [];
        Object.entries(istek || {}).forEach(([id, kodlar]) => {
            const yeni = kodlar.filter(c => !kolIstenen.has(id + "|" + c));
            yeni.forEach(c => { kolIstenen.add(id + "|" + c); anahtarlar.push(id + "|" + c); });
            if (yeni.length) temiz[id] = yeni;
        });
        if (!anahtarlar.length) return;
        fetch(getWebAppBackendUrl("geleneksel_kolonlar"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID, istek: temiz })
        }).then(r => r.json()).then(j => {
            if (!j.tamam) throw new Error("kolon");
            Object.entries(j.kolonlar || {}).forEach(([id, kodlar]) => { KOL[id] = Object.assign(KOL[id] || {}, kodlar); });
            if (document.body.contains(kart) && sonra) sonra();
        }).catch(() => { anahtarlar.forEach(a => kolIstenen.delete(a)); });   // sonraki çizimde yeniden denenir
    };
    /* Önerilen ya da seçili olup ölçüm satırı henüz istenmemiş çiftler. */
    const eksikKolonlar = () => {
        const istek = {};
        birimler.forEach(b => {
            const kodlar = Array.from(new Set(((oneri[b.id] || {}).sec || []).concat(karar[b.id].sec || [])))
                .filter(c => olculen(b, c) && !kolSatir(b.id, c) && !kolIstenen.has(b.id + "|" + c));
            if (kodlar.length) istek[b.id] = kodlar;
        });
        return istek;
    };
    /* Tek kolonu üretime alır ya da dışarıda bırakır. Dönüşüm seçili değilse
       yalnız bu kolonla eklenir; son kolon da çıkarılırsa dönüşüm kalkar. */
    const kolonDegistir = (b, c, ad, uret) => {
        if (kart.classList.contains("kilitli")) return;
        const k = karar[b.id], s = kolSatir(b.id, c) || [];
        if (!k.sec.includes(c)) {
            if (!uret) return;
            k.sec.push(c);
            const op = ((oneri[b.id] || {}).param || {})[c];
            if (op) k.param[c] = kopya(op);
            const oburleri = s.map(r => r[0]).filter(x => x !== ad);
            if (oburleri.length) k.haric[c] = oburleri; else delete k.haric[c];
            tumunuCiz();
            return;
        }
        const h = new Set(k.haric[c] || []);
        if (uret) h.delete(ad); else h.add(ad);
        if (s.length && s.every(r => h.has(r[0]))) kodCikar(b, c);
        else if (h.size) k.haric[c] = Array.from(h); else delete k.haric[c];
        tumunuCiz();
    };
    const TUR_ADI = { aile: "Pencere ailesi", kolon: "Tek kolon", cift: "Kolon çifti", grup: "Alt kırılım grubu", satir: "Satır düzeyi", ara: "Üretilmiş kolon" };
    const TUR_ACIK = {
        kolon: "Bir ailede olmayan tek kolon. Kendi dönüşümleri uygulanır.",
        aile: "Aynı ölçünün farklı pencereleri (son 3, 7, 30 gün gibi). Her pencereye kendi dönüşümü ve pencereler arası dönüşümler uygulanır.",
        cift: "Birlikte anlam taşıyan iki kolon ya da iki aile (gelen ve giden, tutar ve adet, alt kırılım ve toplam, dil modelinin önerdiği ilişki).",
        grup: "Aynı toplamın alt kırılımları (kanal, ürün gibi).",
        satir: "Bütün satır üzerinden hesaplanan değişkenler (satırdaki eksik sayısı).",
        ara: "Yeni bilgi veren üretilmiş bir kolon yeniden girdi oldu (üst nesil): kendi dönüşümleri denenir."
    };
    const CIFT_ADI = { yon: "gelen ve giden", ort: "tutar ve adet", pay: "alt kırılım ve toplam", arasi: "aileler arası",
                       kat: "kategorik birleşimi", kxs: "kategorik ve sayısal" };
    const ASAMA_ADI = alan.asama_adlari || { 1: "1. Kolonun kendi dönüşümü", 2: "2. Aile içi (pencere ve içerik)", 3: "3. Aileler arası" };
    const kodAsama = c => Number((katalog[c] || {}).asama || 3);
    const ASAMA_KISA = { 1: "1. aşama", 2: "2. aşama", 3: "3. aşama" };
    const PARAMLI = ["esik", "kova", "segment", "grup_oran"];
    const paramMetni = (c, param) => {
        const p = (param || {})[c] || {};
        if (c === "esik" && p.esik !== undefined) return " " + (p.yon === "<=" ? "≤ " : "≥ ") + String(p.esik).replace(".", ",");
        if (c === "kova" && (p.sinirlar || []).length) return " (" + p.sinirlar.map(v => String(v).replace(".", ",")).join("; ") + ")";
        if ((c === "segment" || c === "grup_oran") && p.segment) return " (" + p.segment + ")";
        return "";
    };
    const BULAN_ADI = { kod: "Kod", "dil modeli": "Dil modeli", sohbet: "Sohbet" };
    const kaynakAdi = o => !o ? "" : o.kaynak === "dil modeli" ? "Dil modeli" : o.kaynak === "sohbet" ? "Sohbet"
        : o.kaynak === "secenek yok" ? "Kod (seçenek yok)" : o.dm_yok ? "Kod (dil modeli cevap vermedi)" : "Kod";

    /* Başlık */
    const bas = elYap("div", "pf-bas");
    bas.appendChild(elYap("b", "pf-baslik", "Kural Tabanlı Değişken Üretimi"));
    bas.appendChild(bolmeBilgiSimgesi(
        "Kart dört adımdır. Adım 1 kolonun kendi dönüşümleri, Adım 2 aynı ölçünün pencereleri arası (aile içi), "
        + "Adım 3 farklı ölçüler arası dönüşümlerdir; Adım 4 özet ve onaydır. Her adımda satır bir dönüşümdür: ne "
        + "yaptığı, kaç grupta seçili olduğu, kaç yeni kolon ürettiği ve kimin önerdiği yazar. Satırı açınca "
        + "dönüşümün açıklaması ve uygulandığı gruplar gelir; her grupta kodun ölçümü, gerekçe ve Üret / Üretme "
        + "seçimi durur. «Ayrıntı» grubun bütün dönüşümlerini, kolon kolon seçimi ve değer girişini açar. Seçilmeyen "
        + "ve bu veride uygulanamayan dönüşümler ayrı kesimlerdedir, nedenleriyle. Adımlar arasında serbestçe "
        + "gezilir; kararlar dördüncü adımda bir kez onaylanır.\n\n"
        + "Kolon grubu: tek kolon, aynı ölçünün farklı pencereleri (pencere ailesi), anlamlı kolon çifti (gelen ve giden, "
        + "tutar ve adet, alt kırılım ve toplam), kolon grubu ya da satır düzeyi.\n\n"
        + "Hangi dönüşümün grupta uygulanabildiğine kod karar verir (tip, negatif değer, pencere sayısı, "
        + "hedef türü). Uygulanabilenlerden hangilerinin seçileceğine dil modeli aşama aşama karar verir: "
        + "1. aşama kolonun kendi dönüşümü, 2. aşama ailenin pencereleri arası, 3. aşama aileler arası "
        + "(aileler arası ilişkileri dil modeli önerir, kod doğrular). Kart, dil modeli bütün gruplara "
        + "karar verince açılır; üç denemede cevap alınamayan grupta kod önerisi kalır ve işaretlenir. "
        + "Dönüşüme tıklayarak ekleyip çıkarabilirsiniz.\n\n"
        + "Ölçüm kolon bazındadır: her dönüşümün üreteceği her kolon adıyla, kendi IV'siyle, kaynağa göre "
        + "artışıyla ve doğrusal uyumuyla listelenir; kolonlar tek tek üretime alınır ya da dışarıda "
        + "bırakılır. Seçili bir dönüşümde yeni bilgi taşımayan kolonlar öneride dışarıda gelir. Doğrusal "
        + "uyum, kolonun kaynağıyla birlikte doğrusal modele kattığı ayırma gücüdür (C-value artışı); kare "
        + "alma gibi sıralamayı değiştirmeyen dönüşümlerin katkısını IV göstermez, bu ölçüm gösterir.\n\n"
        + (alan.olcek_notu ? alan.olcek_notu + "\n\n" : "")
        + "Alttaki sohbette planı tartışabilirsiniz; dil modelinin önerdiği değişiklikler Uygula ile "
        + "kararlara geçer. Onayladığınızda seçilen dönüşümler üretilir, önceki üretim kaldırılır.\n\n"
        + "Öğrenilen her şey (dilim sınırları, segment ortalaması ve medyanı, frekans, WoE, hedef "
        + "ortalaması) yalnız Train (MS) satırlarından öğrenilir; WoE ve hedef ortalaması Train'de kat "
        + "dışı (5 kat) hesaplanır.",
        "Kural Tabanlı Değişken Üretimi"));
    kart.appendChild(bas);

    /* ---- KOLON VE BİRİM DAĞILIMI (kartın başında, grafik) ----
       1) Veri setindeki kolonlar: tek kolon biriminde, pencere ailesinde,
          üretime girmeyen. Dilime ya da lejanta basınca o kolonlar sözlük
          açıklamalarıyla listelenir (aile ve girmeme nedeni başlıklarıyla).
       2) Birimler: tek kolonlu ve birden fazla kolonlu (pencere ailesi,
          kolon çifti, kolon grubu, satır düzeyi). Dilime basınca aşağıdaki
          Birimler listesi o tipe süzülür.
       Sayılar ve yüzdeler karttaki veriden hesaplanır. Renk: yeşil tek
       kolon, mavi pencere ailesi (iki grafikte aynı), kırmızı üretime
       girmeyen; öteki çok kolonlu tipler mavinin açık tonları (kenarlı). */
    let dgSenk = null;
    {
        const acikla = alan.kolon_aciklama || {};
        const girmeyenler = (alan.girmeyen || []).filter(g => (g.kolonlar || []).length);
        const tekB = birimler.filter(b => b.tur === "kolon");
        const aileB = birimler.filter(b => b.tur === "aile");
        const nTek = tekB.length;
        const nAile = aileB.reduce((t, b) => t + (b.kolonlar || []).length, 0);
        const nDis = girmeyenler.reduce((t, g) => t + g.kolonlar.length, 0);
        const nKolon = nTek + nAile + nDis;
        const dg = elYap("div", "gl-dagilim");
        const yuzde = (n, t) => (t ? pfYuzde(n / t) : pfYuzde(0));
        /* Yığılmış yatay çubuk + lejant. dilim: {a, ad, n, sinif, grup}. */
        const grafik = (baslik, ozet, dilimler, toplam, birimAdi, sec) => {
            const blok = elYap("div", "gl-dg-blok");
            const bas_ = elYap("div", "gl-dg-bas");
            bas_.appendChild(elYap("b", "gl-dg-ad", baslik));
            bas_.appendChild(elYap("span", "gl-dg-toplam", ftBinlik(toplam) + " " + birimAdi));
            if (ozet) bas_.appendChild(elYap("span", "gl-dg-ozet", ozet));
            blok.appendChild(bas_);
            const cubuk = elYap("div", "gl-dg-cubuk");
            cubuk.setAttribute("role", "group");
            cubuk.setAttribute("aria-label", baslik);
            const lejant = elYap("div", "gl-dg-lejant");
            const ogeler = {};
            let sonGrup = null, grupEl = lejant;
            dilimler.forEach(d => {
                const ipucu = d.ad + ": " + ftBinlik(d.n) + " " + birimAdi + " (" + yuzde(d.n, toplam) + ")";
                const dl = elYap("button", "gl-dg-dilim " + d.sinif);
                dl.type = "button";
                dl.title = ipucu;
                dl.setAttribute("aria-label", ipucu);
                dl.style.flexGrow = String(Math.max(d.n, 0));
                if (!d.n) dl.hidden = true;
                /* Sayı HER dilimde yazar (küçük dilimde de). Çubuğun boyu ve yüksekliği aynı kalır;
                   yalnız çok dar dilim, sayısı sığacak kadar genişler (öteki dilimler o kadar daralır). */
                if (d.n) {
                    const yazi_ = ftBinlik(d.n);
                    dl.appendChild(elYap("span", "gl-dg-dilim-sayi", yazi_));
                    dl.style.minWidth = "calc(" + yazi_.length + "ch + 12px)";
                }
                dl.onclick = () => sec(d.a);
                cubuk.appendChild(dl);
                if (d.grup !== undefined && d.grup !== sonGrup) {
                    sonGrup = d.grup;
                    grupEl = elYap("div", "gl-dg-lj-grup");
                    grupEl.appendChild(elYap("span", "gl-dg-lj-grup-ad", d.grup));
                    lejant.appendChild(grupEl);
                }
                const lj = elYap("button", "gl-dg-lj" + (d.n ? "" : " bos"));
                lj.type = "button";
                lj.title = ipucu;
                lj.append(elYap("span", "gl-dg-kare " + d.sinif), elYap("span", "gl-dg-lj-ad", d.ad),
                          elYap("b", "gl-dg-lj-sayi", ftBinlik(d.n)), elYap("span", "gl-dg-lj-pay", yuzde(d.n, toplam)));
                lj.onclick = () => sec(d.a);
                grupEl.appendChild(lj);
                ogeler[d.a] = [dl, lj];
            });
            blok.append(cubuk, lejant);
            const isaretle = secili => {
                blok.classList.toggle("secimli", !!secili);
                Object.entries(ogeler).forEach(([a, els]) => els.forEach(e => {
                    e.classList.toggle("secili", a === secili);
                    e.setAttribute("aria-pressed", a === secili ? "true" : "false");
                }));
            };
            return [blok, isaretle];
        };
        /* 1) Kolonlar */
        const ayrinti = elYap("div", "gl-dg-ayrinti");
        ayrinti.hidden = true;
        let kolonSecili = "";
        const KOLON_DILIM = [
            { a: "tek", ad: "Tek başına kolon", n: nTek, sinif: "dg-tek", grup: "Değişken üretimine giren" },
            { a: "aile", ad: "Pencere ailesinde", n: nAile, sinif: "dg-aile", grup: "Değişken üretimine giren" },
            { a: "dis", ad: "Üretime girmeyen", n: nDis, sinif: "dg-dis", grup: "Girmeyen" }];
        const ayrintiCiz = () => {
            ayrinti.textContent = "";
            ayrinti.hidden = !kolonSecili;
            if (!kolonSecili) return;
            const d = KOLON_DILIM.find(x => x.a === kolonSecili);
            const ab = elYap("div", "gl-dg-ayrinti-bas");
            ab.appendChild(elYap("b", "", d.ad + ": " + ftBinlik(d.n) + " kolon"));
            const ara_ = document.createElement("input");
            ara_.type = "search";
            ara_.className = "gl-ara gl-dg-ara";
            ara_.placeholder = "Kolon adında ya da açıklamada ara";
            const kapat = elYap("button", "dg-toplu-btn", "Kapat");
            kapat.type = "button";
            kapat.onclick = () => kolonSec("");
            const gorunenEl = elYap("span", "gl-dg-gorunen", "");
            ab.append(ara_, gorunenEl, kapat);
            ayrinti.appendChild(ab);
            /* Gruplar: [başlık (boşsa başlıksız), [kolon adları]] */
            const gruplar = kolonSecili === "tek"
                ? [["sayisal", "Sayısal"], ["kategorik", "Kategorik"]].map(([t, ad]) => [ad, tekB.filter(b => b.tip === t).map(b => b.kolonlar[0])])
                    .concat([["", tekB.filter(b => b.tip !== "sayisal" && b.tip !== "kategorik").map(b => b.kolonlar[0])]])
                : kolonSecili === "aile"
                ? aileB.map(b => [b.ad + " · " + ftBinlik(b.kolonlar.length) + " pencere", b.kolonlar])
                : girmeyenler.map(g => [g.neden, g.kolonlar]);
            const sar = elYap("div", "gl-dg-liste");
            const tablo_ = elYap("table", "dg-tablo gl-dg-tablo");
            const th_ = elYap("tr");
            ["Kolon", "Sözlük Açıklaması"].forEach(b => th_.appendChild(elYap("th", "", b)));
            const thd = elYap("thead"); thd.appendChild(th_); tablo_.appendChild(thd);
            const tb = elYap("tbody");
            const kayit = [];      // [grup başlık satırı ya da null, [[satır, aranan metin], …], başlık metni]
            gruplar.filter(([, kol]) => kol.length).forEach(([bas__, kol]) => {
                let gs = null;
                if (bas__) {
                    gs = elYap("tr", "gl-dg-grup");
                    const gtd = elYap("td", "", "");
                    gtd.colSpan = 2;
                    gtd.appendChild(elYap("b", "", bas__));
                    /* Aile başlığı pencere sayısını zaten söyler. */
                    if (kolonSecili !== "aile") gtd.appendChild(elYap("span", "gl-dg-grup-sayi", ftBinlik(kol.length) + " kolon"));
                    gs.appendChild(gtd);
                    tb.appendChild(gs);
                }
                const satirlar = kol.map(k => {
                    const tr_ = elYap("tr");
                    tr_.appendChild(elYap("td", "gl-dg-kolon", k));
                    const a_ = acikla[k];
                    tr_.appendChild(elYap("td", a_ ? "" : "gl-dg-yok", a_ || "Açıklama yok"));
                    tb.appendChild(tr_);
                    return [tr_, (k + " " + (a_ || "")).toLocaleLowerCase("tr")];
                });
                kayit.push([gs, satirlar]);
            });
            tablo_.appendChild(tb);
            sar.appendChild(tablo_);
            ayrinti.appendChild(sar);
            const suzYaz = () => {
                const q = ara_.value.trim().toLocaleLowerCase("tr");
                let gorunen = 0;
                kayit.forEach(([gs, satirlar]) => {
                    let n = 0;
                    satirlar.forEach(([tr_, metin_]) => { const g_ = !q || metin_.includes(q); tr_.hidden = !g_; if (g_) n++; });
                    if (gs) gs.hidden = !n;
                    gorunen += n;
                });
                gorunenEl.textContent = q ? ftBinlik(gorunen) + " / " + ftBinlik(d.n) + " kolon" : "";
            };
            ara_.oninput = suzYaz;
            suzYaz();
        };
        let kolonIsaretle = null;
        const kolonSec = a => {
            kolonSecili = (a && a !== kolonSecili) ? a : "";
            kolonIsaretle(kolonSecili);
            ayrintiCiz();
        };
        const [kolonBlok, kIs] = grafik("Veri setindeki kolonlar", "Dilime basınca kolonlar açıklamalarıyla listelenir.",
            KOLON_DILIM, nKolon, "kolon", kolonSec);
        kolonIsaretle = kIs;
        dg.append(kolonBlok, ayrinti);
        /* DİLİME BASINCA KOLON LİSTESİ (ağaç modeli, doğrusal model, sağlamlık grafikleri): dilimdeki üretilmiş
           kolonlar sunucudan istenir (liste on binlerce kolon olabilir: en çok «sinir» satır gelir, arama
           sunucuda yapılır). Aynı dilime yeniden basınca kapanır. Sayılar ve ölçüm metni sunucudan. */
        const dilimPaneli = grafikKodu => {
            const panel = elYap("div", "gl-dg-ayrinti gl-dg-dilim-panel");
            panel.hidden = true;
            let secili = "", isaretle = () => {}, istekNo = 0, bekle = null;
            const ciz = () => {
                panel.textContent = "";
                panel.hidden = !secili;
                if (!secili) return;
                const ab = elYap("div", "gl-dg-ayrinti-bas");
                const baslik = elYap("b", "", "Kolonlar getiriliyor");
                const ara_ = document.createElement("input");
                ara_.type = "search";
                ara_.className = "gl-ara gl-dg-ara";
                ara_.placeholder = "Kolon adında, grupta, dönüşümde ya da tanımda ara";
                const gorunenEl = elYap("span", "gl-dg-gorunen", "");
                const kapat = elYap("button", "dg-toplu-btn", "Kapat");
                kapat.type = "button";
                kapat.onclick = () => sec("");
                ab.append(baslik, ara_, gorunenEl, kapat);
                const sar = elYap("div", "gl-dg-liste");
                panel.append(ab, sar);
                const getir = () => {
                    const no = ++istekNo, dilim_ = secili;
                    fetch(getWebAppBackendUrl("geleneksel_dilim_kolonlari"), {
                        method: "POST", headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ oturum_id: OTURUM_ID, grafik: grafikKodu, dilim: dilim_, ara: ara_.value.trim() })
                    }).then(r => r.json()).then(j => {
                        if (no !== istekNo || dilim_ !== secili) return;      /* eski isteğin cevabı */
                        sar.textContent = "";
                        if (!j || !j.tamam) {
                            baslik.textContent = "Kolonlar okunamadı";
                            sar.appendChild(elYap("div", "gl-not gl-dg-dilim-bos", (j && j.hata) || "Sunucu cevap vermedi."));
                            return;
                        }
                        baslik.textContent = j.ad + ": " + ftBinlik(j.toplam) + " kolon";
                        const gosterilen = (j.satirlar || []).length;
                        gorunenEl.textContent = (ara_.value.trim() ? ftBinlik(j.eslesen) + " / " + ftBinlik(j.toplam) + " kolon eşleşti. " : "")
                            + (j.eslesen > gosterilen ? "İlk " + ftBinlik(gosterilen) + " kolon gösteriliyor; aramayla daraltın." : "");
                        if (!gosterilen) {
                            sar.appendChild(elYap("div", "gl-not gl-dg-dilim-bos", j.toplam ? "Aramaya uyan kolon yok."
                                : "Bu dilimin kolon listesi bulunamadı (ölçüm dosyası bu oturumda yok ya da ölçüm yenilenmeli)."));
                            return;
                        }
                        const tablo_ = elYap("table", "dg-tablo gl-dg-tablo gl-dg-dilim-tablo");
                        const th_ = elYap("tr");
                        ["Üretilen Kolon", "Kolon Grubu", "Dönüşüm", "Tanım", "Ölçüm"].forEach(b => th_.appendChild(elYap("th", "", b)));
                        const thd = elYap("thead"); thd.appendChild(th_); tablo_.appendChild(thd);
                        const tb = elYap("tbody");
                        j.satirlar.forEach(r => {
                            const tr_ = elYap("tr");
                            tr_.append(elYap("td", "gl-dg-kolon", r.ad), elYap("td", "", r.grup || "-"), elYap("td", "", r.donusum || "-"),
                                elYap("td", r.tanim ? "" : "gl-dg-yok", r.tanim || "Tanım yok"), elYap("td", "", r.olcum || "-"));
                            tb.appendChild(tr_);
                        });
                        tablo_.appendChild(tb);
                        sar.appendChild(tablo_);
                    }).catch(() => {
                        if (no !== istekNo) return;
                        baslik.textContent = "Kolonlar okunamadı";
                        sar.textContent = "";
                        sar.appendChild(elYap("div", "gl-not gl-dg-dilim-bos", "Sunucuya ulaşılamadı; yeniden deneyin."));
                    });
                };
                ara_.oninput = () => { clearTimeout(bekle); bekle = setTimeout(getir, 350); };
                getir();
            };
            const sec = a => {
                secili = (a && a !== secili) ? a : "";
                isaretle(secili);
                ciz();
            };
            return { panel: panel, sec: sec, bagla: f => { isaretle = f; } };
        };
        /* 1b) BİRLİKTE ÖLÇÜMÜN SONUCU: üretilen (aday) kolonlar bütün ham kolonlarla aynı
               modelde denendi; kaçı yeni bilgi veriyor, kaçı tekrar, kaçı bilgi vermiyor ve
               modelin gücü ne kadar değişti. Sayılar kodun ölçümünden. */
        const br_ = alan.birlikte;
        if (br_ && Number(br_.aday || 0) > 0) {
            const nA = Number(br_.aday), nD = Number(br_.degerli || 0), nT = Number(br_.tekrar || 0);
            const cv = v => Number(v).toFixed(4).replace(".", ",");      /* (sayiYaz bu noktada henüz tanımlı değil) */
            const birPanel = dilimPaneli("agac");
            const [birBlok, birIs] = grafik("Üretilen kolonlar bütün kolonlarla aynı ağaç modelinde",
                (br_.taban_c !== null && br_.taban_c !== undefined && br_.son_c !== null && br_.son_c !== undefined
                    ? "Modelin sıralama gücü (Gini): yalnız ham kolonlarla " + gini4(br_.taban_c) + ", yeni bilgi verenler eklenince " + gini4(br_.son_c) + ". " : "")
                + "Tek sayısal kolonun dönüşümleri burada yoktur (ağaç onları kendisi bulur). Dilime basınca kolonlar listelenir.",
                [{ a: "d", ad: "Yeni bilgi veren", n: nD, sinif: "dg-tek" },
                 { a: "t", ad: "Başka üretilen kolonun tekrarı", n: nT, sinif: "dg-satir" },
                 { a: "y", ad: "Yeni bilgi vermeyen", n: Math.max(0, nA - nD - nT), sinif: "dg-dis" }],
                nA, "aday kolon", a => birPanel.sec(a));
            birPanel.bagla(birIs);
            dg.append(birBlok, birPanel.panel);
        }
        if (br_ && Number(br_.dog_aday || 0) > 0) {
            const nA = Number(br_.dog_aday), nD = Number(br_.dog_degerli || 0), nE = Number(br_.dog_elenen || 0);
            const cv = v => Number(v).toFixed(4).replace(".", ",");
            const dogPanel = dilimPaneli("dogrusal");
            const [dogBlok, dogIs] = grafik("Üretilen kolonlar bütün kolonlarla aynı doğrusal modelde",
                (br_.dog_taban_c !== null && br_.dog_taban_c !== undefined && br_.dog_son_c !== null && br_.dog_son_c !== undefined
                    ? "Modelin sıralama gücü (Gini): yalnız ham kolonlarla " + gini4(br_.dog_taban_c) + ", yeni bilgi verenler eklenince " + gini4(br_.dog_son_c) + ". " : "")
                + "Tek kolonun dönüşümleri (logaritma, kare gibi) burada denenir. Dilime basınca kolonlar listelenir.",
                [{ a: "d", ad: "Yeni bilgi veren", n: nD, sinif: "dg-tek" },
                 { a: "e", ad: "Bilgisini başka üretilmiş kolon veriyor", n: nE, sinif: "dg-satir" },
                 { a: "y", ad: "Yeni bilgi vermeyen", n: Math.max(0, nA - nD - nE), sinif: "dg-dis" }],
                nA, "aday kolon", a => dogPanel.sec(a));
            dogPanel.bagla(dogIs);
            dg.append(dogBlok, dogPanel.panel);
        }
        if (br_ && !Number(br_.aday || 0) && !Number(br_.dog_aday || 0) && br_.neden) {
            dg.appendChild(elYap("div", "gl-not", "Bütün kolonlarla aynı modelde ölçüm yapılamadı: " + br_.neden));
        }
        /* 1c) SAĞLAMLIK: üretilen her kolonun dağılımı eğitim ile öteki setler arasında kayıyor mu,
               riskle ilişkisinin yönü dönem içinde değişiyor mu, tek başına aşırı güçlü mü (sızıntı).
               Sağlam olmayan kolon ortak modele alınmaz ve üretilmez. Sayılar kodun ölçümünden. */
        const sg_ = br_ && br_.saglamlik;
        if (sg_ && Number(sg_.olculen || 0) > 0) {
            const nO = Number(sg_.olculen), nK = Number(sg_.kayan || 0), nY = Number(sg_.yon || 0), nS = Number(sg_.sizinti || 0), nI = Number(sg_.izle || 0);
            const setAd = (alan.katki_esik || {}).set_adi || {};
            const SET_SIRA = ["test", "val", "oot"];
            const setler_ = (sg_.setler || []).slice().sort((x, y) => SET_SIRA.indexOf(x) - SET_SIRA.indexOf(y)).map(x => setAd[x] || x);
            const sgPanel = dilimPaneli("saglamlik");
            const [sgBlok, sgIs] = grafik("Üretilen kolonların sağlamlığı",
                (setler_.length ? "Kolonun eğitimdeki dağılımı " + setler_.join(" ve ") + " satırlarındaki dağılımıyla karşılaştırıldı (hedefe bakılmaz). "
                    : "Eğitim dışında set olmadığı için dağılım kayması ölçülemedi. ")
                + (sg_.donem ? "Riskle ilişkinin yönü eğitim döneminin ilk ve son yarısında karşılaştırıldı. " : "")
                + "Kırmızı kolonlar ortak modele alınmaz ve üretilmez. Dilime basınca kolonlar listelenir.",
                [{ a: "s", ad: "Sağlam", n: Math.max(0, nO - nK - nY - nS - nI), sinif: "dg-tek" },
                 { a: "i", ad: "Küçük kayma (izlenir)", n: nI, sinif: "dg-sari" },
                 { a: "k", ad: "Dağılımı kayıyor", n: nK, sinif: "dg-dis" },
                 { a: "z", ad: "Yönü dönem içinde değişiyor", n: nY, sinif: "dg-dis" },
                 { a: "sz", ad: "Sızıntı şüphesi", n: nS, sinif: "dg-dis" }],
                nO, "aday kolon", a => sgPanel.sec(a));
            sgPanel.bagla(sgIs);
            dg.append(sgBlok, sgPanel.panel);
        }
        /* 1d) MODEL SINAMALARI: birlikte ölçüm tek model ayarıyla değil, denenen ayarların en
               iyisiyle yapılır; kalan kolonlar öteki ayarlarda, üçüncü bir model ailesinde
               (rastgele orman) ve yön kısıtlı ağaçta da sınanır. */
        if (br_ && ((br_.ayar || []).length || br_.orman || br_.yon)) {
            /* ÖLÇÜTLER. Gini = 2 × C-value − 1 (aynı sıralama bilgisi, bankacılıkta alışılan ölçek). KS, ortalama isabet
               (PR-AUC) ve dilim ölçütleri (yakalama, lift, yanlış alarm) sunucunun saydığı sayılardan (m0 / m1:
               {olay, satir, ks, pr, d: {"10": [alarm, doğru]}}). Dilim: en yüksek puanlı ilk %D. Hiçbir sayı burada üretilmez. */
            const gn = c => c === null || c === undefined ? null : 2 * Number(c) - 1;
            const cv = c => { const g_ = gn(c); return g_ === null ? "-" : g_.toFixed(4).replace(".", ","); };
            const o4 = v => v.toFixed(4).replace(".", ",");
            const dilimler = Object.keys((br_.taban_m || {}).d || {}).sort((a, b) => Number(a) - Number(b));
            if (dilimler.length && dilimler.indexOf(GL_SINAMA_DILIM) < 0) GL_SINAMA_DILIM = dilimler.indexOf("10") >= 0 ? "10" : dilimler[0];
            const dl = m => { const x = m && m.d && m.d[GL_SINAMA_DILIM];
                return x && Number(m.olay) > 0 && Number(x[0]) > 0 ? { alarm: Number(x[0]), dogru: Number(x[1]), olay: Number(m.olay), satir: Number(m.satir) } : null; };
            const OLCUTLER = [
                { ad: "Gini", al: (c, m) => gn(c), yaz: o4, yon: 1 },
                { ad: "KS", al: (c, m) => m && m.ks !== null && m.ks !== undefined ? Number(m.ks) : null, yaz: o4, yon: 1, ek: 1 },
                { ad: "Ortalama İsabet", al: (c, m) => m && m.pr !== null && m.pr !== undefined ? Number(m.pr) : null, yaz: o4, yon: 1, ek: 1 },
                { ad: "Yakalama", dilim: 1, al: (c, m) => { const x = dl(m); return x ? x.dogru / x.olay : null; },
                  yaz: v => "%" + (v * 100).toFixed(1).replace(".", ","), yon: 1, ek: 1 },
                { ad: "Lift", dilim: 1, al: (c, m) => { const x = dl(m); return x ? (x.dogru / x.alarm) / (x.olay / x.satir) : null; },
                  yaz: v => v.toFixed(2).replace(".", ","), yon: 1, ek: 1 },
                { ad: "Yanlış Alarm", dilim: 1, al: (c, m) => { const x = dl(m); return x && x.dogru > 0 ? (x.alarm - x.dogru) / x.dogru : null; },
                  yaz: v => v.toFixed(1).replace(".", ","), yon: -1, ek: 1 },
            ];
            const ekVar = !!br_.taban_m;          /* eski ölçümde yalnız Gini vardır: öteki sütunlar çizilmez */
            const gorunen = OLCUTLER.filter(o => !o.ek || ekVar);
            const sar_ = elYap("div", "gl-dg-blok gl-dg-salt gl-sinama");
            const sb_ = elYap("div", "gl-dg-bas");
            sb_.appendChild(elYap("b", "gl-dg-ad", "Model sınamaları"));
            sb_.appendChild(elYap("span", "gl-dg-ozet", "Yeni bilgi veren kolonlar başka model ayarlarında, başka model ailelerinde ve ilişki tek yöne zorlanarak da sınandı. "
                + "Her hücre: yalnız ham kolonlarla → yeni bilgi verenler eklenince."));
            sb_.appendChild(bolmeBilgiSimgesi([
                "Sayılar modelin kurulmadığı satırlarda ölçülür (satırlar ikiye bölünür; her yarıyı öbür yarıda kurulan model puanlar).",
                "**Gini:** bütün sıralamanın gücü. Gini = 2 × C-value − 1; ikisi aynı bilgiyi taşır, modelleri aynı sıraya dizer.",
                "**KS:** olay olan ve olmayan satırların puan dağılımları arasındaki en büyük fark.",
                "**Ortalama isabet (PR-AUC):** listenin üst kısmına bakar; hem olayların ne kadar üstte toplandığını hem aralarına ne kadar yanlış karıştığını tek sayıda ölçer. Olay oranı düşükken Gini'den daha ayırt edicidir.",
                "**Dilim ölçütleri** en yüksek puanlı ilk %D'lik satırlara bakar (D'yi tablonun üstünden seçersiniz).",
                "**Yakalama (capture):** o dilime düşen olayların bütün olaylara oranı.",
                "**Lift:** o dilimdeki olay oranının genel olay oranına bölümü (rastgele seçime göre kaç kat).",
                "**Yanlış alarm:** o dilimde 1 doğru yakalamaya karşı kaç yanlış.",
                "Dilim sabitken yakalama, lift ve yanlış alarm aynı sayımdan (dilimdeki olay sayısı) gelir: biri iyileşirse üçü de iyileşir. Farklı bilgi için dilimi değiştirin ya da Gini, KS ve ortalama isabete bakın.",
                "Kolonların «yeni bilgi veriyor» kararı ve ayar seçimi bu sürümde sıralama gücüne (Gini ile aynı ölçü) göre verilir; öteki ölçütler gösterimdir."
            ].join("\n\n"), "Model Sınamaları"));
            sar_.appendChild(sb_);
            const tb_ = elYap("table", "dg-tablo gl-sinama-tablo" + (ekVar ? " gl-sinama-olcut" : ""));
            const satirlar_ = [];
            const satirEkle = (ad, c0, c1, sonuc, sinif, m0, m1) => satirlar_.push({ ad: ad, c0: c0, c1: c1, sonuc: sonuc, sinif: sinif || "", m0: m0 || null, m1: m1 || null });
            const hucre = (o, r) => {
                const td = document.createElement("td");
                const v0 = o.al(r.c0, r.m0), v1 = o.al(r.c1, r.m1);
                const var0 = v0 !== null && isFinite(v0), var1 = v1 !== null && isFinite(v1);
                if (!var0 && !var1) { td.textContent = "-"; return td; }
                if (var0) td.appendChild(elYap("span", "gl-sn-once", o.yaz(v0) + (var1 ? " →" : "")));
                if (var1) {
                    const fark = var0 ? (v1 - v0) * o.yon : 0;
                    td.appendChild(elYap("span", "gl-sn-sonra" + (fark > 1e-9 ? " iyi" : fark < -1e-9 ? " kotu" : ""), (var0 ? " " : "") + o.yaz(v1)));
                }
                return td;
            };
            const tabloCiz = () => {
                tb_.textContent = "";
                const hr_ = document.createElement("tr");
                hr_.appendChild(elYap("th", "", "Model"));
                gorunen.forEach(o => hr_.appendChild(elYap("th", "", o.ad + (o.dilim ? " (İlk %" + GL_SINAMA_DILIM + ")" : ""))));
                hr_.appendChild(elYap("th", "", "Sonuç"));
                const thd_ = document.createElement("thead"); thd_.appendChild(hr_); tb_.appendChild(thd_);
                const gv_ = document.createElement("tbody");
                satirlar_.forEach(r => {
                    const r_ = document.createElement("tr");
                    if (r.sinif) r_.className = r.sinif;
                    r_.appendChild(elYap("td", "", r.ad));
                    gorunen.forEach(o => r_.appendChild(hucre(o, r)));
                    r_.appendChild(elYap("td", "", r.sonuc));
                    gv_.appendChild(r_);
                });
                tb_.appendChild(gv_);
            };
            if (ekVar && dilimler.length > 1) {
                const ds_ = elYap("div", "gl-sn-dilim");
                ds_.appendChild(elYap("span", "", "Dilim (en yüksek puanlı ilk):"));
                dilimler.forEach(d_ => {
                    const b_ = elYap("button", "gl-sn-dilim-btn" + (d_ === GL_SINAMA_DILIM ? " secili" : ""), "%" + d_);
                    b_.type = "button";
                    b_.setAttribute("aria-pressed", d_ === GL_SINAMA_DILIM ? "true" : "false");
                    b_.addEventListener("click", () => {
                        GL_SINAMA_DILIM = d_;
                        ds_.querySelectorAll("button").forEach(x => { const s_ = x === b_; x.classList.toggle("secili", s_); x.setAttribute("aria-pressed", s_ ? "true" : "false"); });
                        tabloCiz();
                    });
                    ds_.appendChild(b_);
                });
                const tm_ = br_.taban_m;
                if (Number(tm_.satir) > 0) ds_.appendChild(elYap("span", "gl-sn-dilim-not", "Ölçülen " + ftBinlik(Number(tm_.satir)) + " satırda " + ftBinlik(Number(tm_.olay))
                    + " olay (olay oranı %" + (100 * Number(tm_.olay) / Number(tm_.satir)).toFixed(2).replace(".", ",") + ")."));
                sar_.appendChild(ds_);
            }
            /* Ayar ile değişken seti SIRAYLA aranır: önce ham kolonlarda en iyi ayar seçilir; kalan kolonlarla
               başka bir ayar daha iyiyse ölçüm o ayara geçer (son seçilen ayar vurgulanır). */
            const degisti_ = br_.ayar_degisti;
            (br_.ayar || []).forEach(a => {
                const son_ = degisti_ ? !!a.sec2 : !!a.sec;
                satirEkle("Ağaç · " + a.ad + " (" + a.tanim + ")", a.c0, a.c1,
                    son_ ? (degisti_ ? "Seçilen ayar (yeni bilgi verenlerle en iyi)" : "Seçilen ayar (ham kolonlarda en iyi)")
                         : (degisti_ && a.sec ? "İlk seçilen (ham kolonlarda en iyi)" : "Denendi"), son_ ? "gl-sinama-sec" : "", a.m0, a.m1);
            });
            /* EVRİMSEL ARAMA: ayar ve değişken seti BİRLİKTE arandı (sıralı elemenin sonucu başlangıçtır). */
            if (br_.evrim) {
                const ev_ = br_.evrim;
                satirEkle("Evrimsel arama (ayar ve değişken seti birlikte; " + ftBinlik(ev_.deneme || 0) + " model, " + ftBinlik(ev_.nesil || 0) + " nesil, "
                    + ftBinlik(ev_.grup || 0) + " aday)", null, null,
                    ev_.kabul ? "Daha iyi set bulundu: Gini " + cv(ev_.c_once) + " → " + cv(ev_.c_sonra) + "; " + ftBinlik(ev_.eklenen || 0) + " kolon geri geldi, "
                        + ftBinlik(ev_.cikan || 0) + " kolon çıktı" + (ev_.ayar_sonra && ev_.ayar_sonra !== ev_.ayar_once ? "; ayar " + ev_.ayar_once + " → " + ev_.ayar_sonra : "")
                        + " (satırların " + ftBinlik(ev_.bolme || 0) + " ayrı bölünüşünün " + ftBinlik(ev_.bolme_iyi || 0) + " tanesinde daha iyi)"
                              : "Değişiklik yok: " + (ev_.neden || "daha iyisi bulunmadı") + " (sıralı eleme Gini " + cv(ev_.c_once) + ", bulunan en iyi " + cv(ev_.c_en) + ")",
                    "");
            }
            if (br_.tekrar_bolme) satirEkle("Tekrarlı bölme (satırlar " + ftBinlik(br_.tekrar_bolme.bolme || 0) + " ayrı biçimde ikiye bölündü)", null, null,
                ftBinlik(br_.tekrar_bolme.sinanan || 0) + " kolonun " + ftBinlik(br_.tekrar_bolme.elenen || 0) + " tanesi bölmelerin çoğunda yeni bilgi vermedi, elendi");
            if (br_.orman) satirEkle("Rastgele orman (başka model ailesi)", br_.orman.c0, br_.orman.c1,
                ftBinlik(br_.orman.n || 0) + " kolonun " + ftBinlik(br_.orman.d || 0) + " tanesi bu modelde de yeni bilgi veriyor", "", br_.orman.m0, br_.orman.m1);
            (br_.aileler || []).filter(a => a.ad !== "rastgele orman").forEach(a => satirEkle(a.ad.charAt(0).toLocaleUpperCase("tr") + a.ad.slice(1) + " (başka model ailesi)", a.c0, a.c1,
                ftBinlik(a.n || 0) + " kolonun " + ftBinlik(a.d || 0) + " tanesi bu modelde de yeni bilgi veriyor", "", a.m0, a.m1));
            if (br_.karma) satirEkle("Karma model (" + ftBinlik(br_.karma.aile || 0) + " modelin puanlarının ortalaması)", br_.karma.c0, br_.karma.c1,
                Number(br_.karma.c1) > Number(br_.karma.c0) ? "Yeni bilgi verenlerle Gini arttı" : "Yeni bilgi verenlerle Gini artmadı", "", br_.karma.m0, br_.karma.m1);
            if (br_.yon) satirEkle("Ağaç · yön kısıtlı (ilişki tek yöne zorlandı)", null, br_.yon.c,
                ftBinlik(br_.yon.n || 0) + " kolonun " + ftBinlik(br_.yon.d || 0) + " tanesi kısıtla da yeni bilgi veriyor", "", null, br_.yon.m);
            tabloCiz();
            sar_.appendChild(tb_);
            if ((br_.aile_kurulu_degil || []).length) sar_.appendChild(elYap("div", "gl-not", "Sunucuda kurulu olmadığı için denenmeyen boosting kütüphaneleri: "
                + br_.aile_kurulu_degil.join(", ") + ". Kurulursa bir sonraki ölçümde kendiliğinden denenir."));
            ["evrim_neden", "ayar_neden", "tekrar_bolme_neden", "orman_neden", "aile_neden", "aileler_neden", "yon_neden"].forEach(a => { if (br_[a]) sar_.appendChild(elYap("div", "gl-not", "Yapılamayan sınama: " + br_[a])); });
            dg.appendChild(sar_);
        }
        /* 1e) NESİLLER: yeni bilgi veren üretilmiş kolonlar yeniden girdi oldu; her nesil, önceki
               nesillerin yeni bilgi veren kolonları taban modeldeyken ölçüldü. */
        if (br_ && ((br_.nesil || []).length || br_.nesil_neden)) {
            const cv = v => v === null || v === undefined ? "-" : Number(v).toFixed(4).replace(".", ",");
            const sar_ = elYap("div", "gl-dg-blok gl-dg-salt gl-sinama gl-nesil");
            const sb_ = elYap("div", "gl-dg-bas");
            sb_.appendChild(elYap("b", "gl-dg-ad", "Nesiller: üretilen kolonlar yeniden girdi"));
            sb_.appendChild(elYap("span", "gl-dg-ozet", "1. nesil ham kolonlardan üretilir. Yeni bilgi verenler sonraki neslin girdisidir (oranın logaritması; oran çarpı üçüncü bir kolon). Her nesilde modelin ve taramanın seçtiği çiftlerin yanında rastgele çiftler de denenir. Her nesil, öncekilerin yeni bilgi veren kolonları modeldeyken ölçülür; yeni bilgi veren çıkmayınca durur."));
            sar_.appendChild(sb_);
            const tb_ = elYap("table", "dg-tablo gl-sinama-tablo gl-nesil-tablo");
            const hr_ = document.createElement("tr");
            ["Nesil", "Girdi Kolon", "Kurulan Grup", "Ağaçta Yeni Bilgi Veren", "Doğrusalda Yeni Bilgi Veren", "Rastgele Deneme", "Ağaç Gini"].forEach(x => hr_.appendChild(elYap("th", "", x)));
            const thd_ = document.createElement("thead"); thd_.appendChild(hr_); tb_.appendChild(thd_);
            const gv_ = document.createElement("tbody");
            const s1_ = document.createElement("tr");
            s1_.append(elYap("td", "", "1. nesil (ham kolonlardan)"), elYap("td", "", "-"), elYap("td", "", ftBinlik(birimler.filter(b => !b.katman).length)),
                elYap("td", "", ftBinlik(br_.degerli || 0) + " / " + ftBinlik(br_.aday || 0)), elYap("td", "", ftBinlik(br_.dog_degerli || 0) + " / " + ftBinlik(br_.dog_aday || 0)),
                elYap("td", "", "-"), elYap("td", "", gini4(br_.taban_c) + " → " + gini4(br_.son_c)));
            gv_.appendChild(s1_);
            (br_.nesil || []).forEach(x => {
                const r_ = document.createElement("tr");
                r_.append(elYap("td", "", x.no + ". nesil"), elYap("td", "", ftBinlik(x.ebeveyn || 0)), elYap("td", "", ftBinlik(x.grup || 0)),
                    elYap("td", "", ftBinlik(x.degerli || 0) + " / " + ftBinlik(x.aday || 0)), elYap("td", "", ftBinlik(x.dog_degerli || 0) + " / " + ftBinlik(x.dog_aday || 0)),
                    elYap("td", "", x.rastgele ? ftBinlik(x.rastgele) + " çift · " + ftBinlik(x.rastgele_degerli || 0) + " kolon yeni bilgi verdi" : "-"),
                    elYap("td", "", gini4(x.taban_c) + " → " + gini4(x.son_c)));
                gv_.appendChild(r_);
            });
            tb_.appendChild(gv_);
            sar_.appendChild(tb_);
            if (br_.nesil_neden) sar_.appendChild(elYap("div", "gl-not", "Üst nesiller üretilemedi: " + br_.nesil_neden));
            dg.appendChild(sar_);
        }
        /* 2) KOLONLAR NASIL BİRİME DÖNÜŞÜYOR: satır satır, kolon sayısı →
              birim sayısı. Birim: üzerinde dönüşüm kararı verilen şey. Tek kolon
              kendi başına bir birimdir; aynı ölçünün farklı pencereleri tek
              birimde (aile) toplanır; çift, grup ve satır düzeyi birimler
              aynı kolonları yeniden kullanır (kolon saymaz); üretime girmeyen
              kolon birim olmaz. Toplam satırı kolon ve birim sayılarını verir.
              Satıra basınca o birim tipinin adımı açılır. */
        const turB = t => birimler.filter(b => b.tur === t);
        const farkliKolon = bs => new Set(bs.reduce((l, b) => l.concat(b.kolonlar || []), [])).size;
        const AKIS = [
            { a: "kolon", ad: "Tek kolon", sinif: "dg-tek", kolon: nTek, kolonYazi: ftBinlik(nTek) + " kolon", birim: nTek,
              nasil: "Her kolon kendi başına bir grup." },
            { a: "aile", ad: "Pencere ailesi", sinif: "dg-aile", kolon: nAile, kolonYazi: ftBinlik(nAile) + " kolon", birim: aileB.length,
              nasil: "Aynı ölçünün farklı pencereleri (ör. son 3, 7, 30 gün) tek grupta toplanır"
                  + (aileB.length ? ": aile başına ortalama " + (nAile / aileB.length).toFixed(1).replace(".", ",") + " kolon." : ".") },
            { a: "cift", ad: "Kolon çifti", sinif: "dg-cift", kolon: 0, kolonYazi: turB("cift").length ? ftBinlik(farkliKolon(turB("cift"))) + " kolonu yeniden kullanır" : "-", birim: turB("cift").length,
              nasil: "Birbiriyle ilişkili iki aile ya da kolon (gelen ile giden, tutar ile adet). Yukarıdaki kolonlardan kurulur; yeni kolon saymaz." },
            { a: "grup", ad: "Kolon grubu", sinif: "dg-grup", kolon: 0, kolonYazi: turB("grup").length ? ftBinlik(farkliKolon(turB("grup"))) + " kolonu yeniden kullanır" : "-", birim: turB("grup").length,
              nasil: "Aynı toplamın alt kırılımları. Yukarıdaki kolonlardan kurulur; yeni kolon saymaz." },
            { a: "satir", ad: "Satır düzeyi", sinif: "dg-satir", kolon: 0, kolonYazi: turB("satir").length ? "bütün kolonlar" : "-", birim: turB("satir").length,
              nasil: "Satırdaki boş hücre sayısı gibi, bütün kolonlara birlikte bakan tek grup." },
            { a: "ara", ad: "Üretilmiş kolon (üst nesil)", sinif: "dg-grup", kolon: 0, kolonYazi: turB("ara").length ? ftBinlik(turB("ara").length) + " üretilmiş kolon" : "-", birim: turB("ara").length,
              nasil: "Yeni bilgi veren üretilmiş kolon yeniden girdi olur: kendi dönüşümleri denenir (başka kolonlarla çiftleri Kolon çifti satırında sayılır)." },
            { a: "dis", ad: "Üretime girmeyen", sinif: "dg-dis", kolon: nDis, kolonYazi: ftBinlik(nDis) + " kolon", birim: 0,
              nasil: "Kural tabanlı üretime girmez (kimlik, hedef, tarih, sabit gibi); grup olmaz." }];
        const akisBlok = elYap("div", "gl-dg-blok gl-dg-akis");
        const akisBas = elYap("div", "gl-dg-bas");
        akisBas.appendChild(elYap("b", "gl-dg-ad", "Kolonlar nasıl gruplanıyor"));
        akisBas.appendChild(elYap("span", "gl-dg-toplam", ftBinlik(nKolon) + " kolon, " + ftBinlik(birimler.length) + " kolon grubu"));
        akisBas.appendChild(elYap("span", "gl-dg-ozet", "Dönüşüm kararı kolon grubu başına verilir. Tek kolon tek başına bir gruptur; aynı ölçünün pencereleri (3, 7, 30 gün gibi) tek gruptur; iki ölçünün çifti ayrı bir gruptur. Bu yüzden grup sayısı kolon sayısından farklıdır. Satıra basınca o grup tipinin adımı açılır."));
        akisBlok.appendChild(akisBas);
        const at = elYap("table", "dg-tablo gl-akis-tablo");
        const acg = document.createElement("colgroup");
        [16, 15, 3, 22, 44].forEach(w => { const col = document.createElement("col"); col.style.width = w + "%"; acg.appendChild(col); });
        at.appendChild(acg);
        const ath = elYap("thead"), athr = elYap("tr");
        ["Grup tipi", "Kolon", "", "Grup", "Nasıl"].forEach(x => athr.appendChild(elYap("th", "", x)));
        ath.appendChild(athr); at.appendChild(ath);
        const atb = elYap("tbody");
        const enCokBirim = Math.max(1, ...AKIS.map(x => x.birim));
        AKIS.forEach(x => {
            if (!x.birim && !x.kolon) return;
            const r = elYap("tr", "gl-akis-satir" + (x.birim ? " tikla" : ""));
            r.dataset.tip = x.a;
            const t1 = elYap("td", "gl-akis-tip");
            t1.append(elYap("span", "gl-dg-kare " + x.sinif), elYap("span", "", x.ad));
            const t2 = elYap("td", "gl-akis-kolon" + (x.kolon ? "" : " soluk"), x.kolonYazi);
            const t3 = elYap("td", "gl-akis-ok", "→");
            const t4 = elYap("td", "gl-akis-birim");
            const cubuk = elYap("span", "gl-akis-cubuk gl-dg-kare " + x.sinif);
            cubuk.style.width = (x.birim ? Math.max(3, 100 * x.birim / enCokBirim) : 0).toFixed(1) + "%";
            const sayi_ = elYap("b", "", x.birim ? ftBinlik(x.birim) + " grup" : "grup olmaz");
            t4.append(elYap("span", "gl-akis-cubuk-kap", ""), sayi_);
            t4.firstChild.appendChild(cubuk);
            const t5 = elYap("td", "gl-akis-nasil", x.nasil);
            r.append(t1, t2, t3, t4, t5);
            if (x.birim) {
                r.tabIndex = 0;
                r.setAttribute("role", "button");
                r.setAttribute("aria-label", x.ad + ": " + ftBinlik(x.birim) + " grup. Adımı aç.");
                r.onclick = () => adimaGit(x.a === "kolon" ? 1 : x.a === "aile" ? 2 : 3);
                r.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); r.onclick(); } };
            }
            atb.appendChild(r);
        });
        const top = elYap("tr", "gl-akis-toplam");
        top.append(elYap("td", "gl-akis-tip", "Toplam"), elYap("td", "gl-akis-kolon", ftBinlik(nKolon) + " kolon"), elYap("td", "gl-akis-ok", "→"),
                   elYap("td", "gl-akis-birim", ""), elYap("td", "gl-akis-nasil", "Kolon toplamı: tek kolon + pencere ailesi + üretime girmeyen. Grup toplamı: üretime girmeyen dışındaki satırlar."));
        top.children[3].appendChild(elYap("b", "", ftBinlik(birimler.length) + " grup"));
        atb.appendChild(top);
        at.appendChild(atb);
        akisBlok.appendChild(at);
        dg.appendChild(akisBlok);
        dgSenk = () => {};
        kart.appendChild(dg);
    }

    /* ÖLÇÜM UYARISI: ölçümün tamamı yapılamadıysa, bazı birim ya da
       dönüşümlerde hata verdiyse ya da ağaç modeli kurulamıyorsa nedeni
       (sunucunun hata metni, dosya ve satırıyla) burada yazar. */
    {
        const os = alan.olcum_sorun || {};
        const uyari = (sinif, baslik, metin, kodlar) => {
            const u = elYap("div", "gl-olcum-uyari" + (sinif ? " " + sinif : ""));
            u.setAttribute("role", "alert");
            u.appendChild(elYap("b", "", baslik));
            if (metin) u.appendChild(elYap("span", "", metin));
            (kodlar || []).forEach(k_ => u.appendChild(elYap("code", "", k_)));
            kart.appendChild(u);
        };
        if (os.genel) uyari("", "Ölçüm yapılamadı",
            "Kod, dönüşümlerin modele katkısını ölçemedi; kodun önerileri ölçümsüz, yalnız veriye bakan kuraldan geliyor. Hata:", [os.genel]);
        if (Number(os.birim || 0) + Number(os.donusum || 0) > 0) uyari("", "Ölçüm bazı yerlerde hata verdi",
            ftBinlik(Number(os.birim || 0)) + " grupta ve " + ftBinlik(Number(os.donusum || 0)) + " dönüşümde ölçüm yapılamadı; ötekiler ölçüldü. En sık hatalar:",
            (os.ornekler || []).map(x => ftBinlik(x[1]) + " kez: " + x[0]));
        /* BÜYÜK VERİ: ölçümler Train satırlarının örneğinde yapıldıysa (metin ve sayılar sunucudan). */
        if (alan.ornek_notu) uyari("ornek", "Ölçümler örnekte yapıldı", alan.ornek_notu, []);
        if (os.agac_neden) uyari("bilgi", "Ağaç modeli ölçümü yapılamıyor",
            "Bu ortamda ağaç modeli kurulamadı; kodun kararları yalnız doğrusal model ölçümüne göre.", [os.agac_neden]);
        else if (Number(os.agac || 0) > 0) uyari("bilgi", "Ağaç modeli bazı dönüşümlerde kurulamadı",
            ftBinlik(Number(os.agac)) + " dönüşümde ağaç modeli ölçümü yapılamadı; o dönüşümlerde karar doğrusal model ölçümüne göre.", []);
    }

    /* Sayılar */
    const karolar = elYap("div", "pf-karolar");
    const karoEl = {};
    const karo = (anahtar, etiket, sinif) => {
        const k = elYap("div", "pf-karo" + (sinif ? " " + sinif : ""));
        const d = elYap("div", "pf-karo-deger", "");
        k.append(d, elYap("div", "pf-karo-etiket", etiket));
        karolar.appendChild(k);
        karoEl[anahtar] = d;
    };
    karo("birim", "Kolon Grubu");
    karo("uyg", "Üretilecek Grup", "tamam");
    karo("kolon", "Üretilecek Kolon", "bilgi");
    karo("dm", "Dil Modeli Kararı", "gl-karo-tik");
    karo("fark", "Önerilen / Seçili Dönüşüm", "karar");
    karolar.style.setProperty("--pf-karo-sayi", "5");
    kart.appendChild(karolar);
    /* Değişiklik günlüğü: her işlem anında yazılır (hangi dönüşüm, kaç
       birimde, eklendi ya da çıkarıldı), son 6 işlem görünür, her biri geri
       alınabilir. */
    const gunlukEl = elYap("div", "gl-gunluk");
    kart.appendChild(gunlukEl);
    const gunluk = [];
    let oncekiKarar = JSON.parse(JSON.stringify(karar));
    const gunlukYaz = () => {
        gunlukEl.textContent = "";
        if (!gunluk.length) { gunlukEl.hidden = true; return; }
        gunlukEl.hidden = false;
        gunlukEl.appendChild(elYap("div", "gl-gunluk-baslik", "Son değişiklikler"));
        gunluk.slice(-6).reverse().forEach(g_ => {
            const r = elYap("div", "gl-gunluk-satir");
            r.appendChild(elYap("span", "", g_.metin));
            if (!kart.classList.contains("kilitli")) {
                const gb = elYap("button", "dg-toplu-btn", "Geri al");
                gb.type = "button";
                gb.onclick = () => {
                    Object.entries(g_.once).forEach(([id, k]) => { karar[id] = JSON.parse(JSON.stringify(k)); });
                    gunluk.splice(gunluk.indexOf(g_), 1);
                    oncekiKarar = JSON.parse(JSON.stringify(karar));
                    tumunuCiz(true);
                };
                r.appendChild(gb);
            }
            gunlukEl.appendChild(r);
        });
    };
    const gunlukFark = () => {
        /* Önceki çizime göre fark: dönüşüm başına eklenen ve çıkarılan birimler. */
        const ekl = {}, cik = {}, once = {}, kolPar = [];
        birimler.forEach(b => {
            const a = new Set((oncekiKarar[b.id] || {}).sec || []), y = new Set(karar[b.id].sec || []);
            let degisti = false;
            y.forEach(c => { if (!a.has(c)) { (ekl[c] = ekl[c] || []).push(b); degisti = true; } });
            a.forEach(c => { if (!y.has(c)) { (cik[c] = cik[c] || []).push(b); degisti = true; } });
            /* Kolon bazında fark: iki durumda da seçili dönüşümlerde. */
            y.forEach(c => {
                if (!a.has(c)) return;
                const ha = new Set(((oncekiKarar[b.id] || {}).haric || {})[c] || []), hy = new Set((karar[b.id].haric || {})[c] || []);
                let kc = 0, ke = 0;
                hy.forEach(x => { if (!ha.has(x)) kc++; });
                ha.forEach(x => { if (!hy.has(x)) ke++; });
                if (kc) kolPar.push(kodAdi(c) + ": " + b.ad + " grubunda " + ftBinlik(kc) + " kolon çıkarıldı");
                if (ke) kolPar.push(kodAdi(c) + ": " + b.ad + " grubunda " + ftBinlik(ke) + " kolon eklendi");
                if (kc || ke) degisti = true;
            });
            if (degisti || JSON.stringify((oncekiKarar[b.id] || {}).param || {}) !== JSON.stringify(karar[b.id].param || {}))
                once[b.id] = oncekiKarar[b.id] || { sec: [], param: {}, haric: {} };
        });
        const par = [];
        const yaz = (h, fiil) => Object.entries(h).forEach(([c, bl]) => par.push(kodAdi(c) + ": "
            + (bl.length === 1 ? bl[0].ad : ftBinlik(bl.length) + " grup") + (fiil)));
        yaz(cik, " çıkarıldı"); yaz(ekl, " eklendi");
        kolPar.slice(0, 3).forEach(x => par.push(x));
        if (kolPar.length > 3) par.push("ve " + ftBinlik(kolPar.length - 3) + " kolon değişikliği daha");
        if (par.length) gunluk.push({ metin: par.join("; ") + ".", once });
        oncekiKarar = JSON.parse(JSON.stringify(karar));
    };
    /* Model türü değişiminden sonraki iş: kart açık, kararlar korunur; iş
       bitince öneriler güncellenir ve farklarınız yeni önerilerin üstüne
       uygulanır. */
    if (alan.bekliyor && alan.bekliyor.ilk === false && !kilitli) {
        const serit = elYap("div", "gl-serit", "");
        kart.appendChild(serit);
        const yaz = b => {
            b = b || {};
            serit.textContent = (b.evre === "olcum"
                ? "Yeni model türü için dönüşümlerin katkısı ölçülüyor: " + ftBinlik(b.olcum_biten || 0) + " / " + ftBinlik(b.olcum_toplam || 0) + " grup."
                : b.evre === "birlikte"
                ? "Üretilen kolonlar bütün kolonlarla aynı modelde deneniyor: " + ftBinlik(b.birlikte_biten || 0) + " / " + ftBinlik(b.birlikte_toplam || 0) + " grup."
                : "Yeni model türü için dil modeli önerileri alınıyor: " + ftBinlik(b.biten || 0) + " / " + ftBinlik(b.toplam || 0) + " grup.")
                + " Seçimleriniz korunuyor; iş bitince öneriler güncellenir ve sizin değişiklikleriniz yeni önerilerin üstüne uygulanır.";
        };
        yaz(alan.bekliyor);
        let bitti_ = false;
        const yokla = () => {
            if (bitti_ || !document.body.contains(kart)) return;
            fetch(getWebAppBackendUrl("geleneksel_oneri_durum"), {
                method: "POST", headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ oturum_id: OTURUM_ID, karar: karar })
            }).then(r => r.json()).then(j => {
                if (j.tamam && j.bitti && j.kart) {
                    bitti_ = true;
                    const gecici = elYap("div");
                    kart.replaceWith(gecici);
                    gelenekselKartiEkle(j.kart, Object.assign({}, blok || {}, { _yer: gecici }));
                    return;
                }
                if (j.tamam) yaz(j.bekliyor);
                setTimeout(yokla, 3000);
            }).catch(() => setTimeout(yokla, 6000));
        };
        setTimeout(yokla, 2000);
    }
    /* Karolar süzgeç kısayoludur: tıklanınca ilgili sekme ve süzgeç açılır. */
    const karoKisayol = (anahtar, baslik, uygula) => {
        const el = karoEl[anahtar].parentNode;
        el.title = baslik;
        el.style.cursor = "pointer";
        el.classList.add("gl-karo-tik");
        el.onclick = () => {
            suz.tip = ""; suz.kod = ""; suz.kodMod = "secili"; suz.oneren = ""; suz.durum = ""; ara.value = "";
            uygula(); listeCiz();
        };
    };
    karoKisayol("birim", "Bütün gruplar. Tıklayın: Gruplar sekmesi, süzgeçsiz.", () => { aktif = "birim"; });
    karoKisayol("uyg", "En az bir dönüşümü seçili gruplar. Tıklayın: Gruplar sekmesi, Üretilecek süzgeci.",
                () => { aktif = "birim"; suz.durum = "uret"; });
    karoKisayol("kolon", "Seçili dönüşümlerin üreteceği yaklaşık kolon sayısı. Tıklayın: Üretim Planı, seçili satırlar.",
                () => { aktif = "plan"; suz.durum = "uret"; });
    karoKisayol("fark", "", () => { aktif = "plan"; suz.durum = "fark"; });
    karoKisayol("dm", "Dil modelinin karar verdiği grup sayısı / dil modeline sorulan grup sayısı. Uygulanabilen dönüşümü "
                + "olmayan gruplar sorulmaz. Tıklayın: Üretim Planı, dil modelinin önerdiği satırlar.",
                () => { aktif = "plan"; suz.oneren = "dm"; });

    /* Düzen: tek sütun. Üstte süzgeç çubuğu ve sekmeler (Birimler, Üretim
       Planı, Üretime Girmeyen, Dönüşümler); sohbet altta, tam genişlikte.
       Dönüşümler tablosu (katalog) ayrı sekmededir, çalışma alanını daraltmaz. */
    const izgara = elYap("div", "gl-izgara");
    const sol = elYap("div", "gl-sol");
    const sag = elYap("div", "gl-sag");
    izgara.append(sol);
    kart.appendChild(izgara);
    kart.appendChild(sag);

    /* ---- Üstte bilgi: tek seferde, iki model türüne de uygun ---- */
    const mt = elYap("div", "gl-model");
    mt.appendChild(elYap("span", "gl-not", "Bu adım yalnız yeni bilgi taşıyan değişkenleri üretir; üretilenler ağaç ve "
        + "doğrusal modelin ikisinde de kullanılabilir. " + (alan.olcek_notu || "")));
    kart.insertBefore(mt, izgara);

    /* ---- SOL: Dönüşümler tablosu. Her dönüşüm: kullanılabilir mi ve neden,
       kaç birimde uygulanabilir, kaç birimde önerildi, şu an kaç birimde
       seçili (her değişiklikte güncellenir). Satıra tıklayınca ne yaptığı,
       örnek, bu verideki örnek, ne zaman işe yaradığı, iki model türündeki
       anlamı ve önerilmediyse nedeni açılır. Aşama ve durum süzgeçli. ---- */
    const aciklamaKutu = elYap("div", "gl-birim gl-sozluk");
    const asmUst = elYap("div", "gl-birim-ust gl-sozluk-ust");
    asmUst.append(elYap("span", "gl-birim-ad", "Dönüşümler"),
                  elYap("span", "gl-tur", ftBinlik((alan.katalog || []).length) + " dönüşüm; satıra tıklayınca ne yaptığı, örneği ve neden önerildiği ya da önerilmediği açılır"));
    aciklamaKutu.appendChild(asmUst);
    const katSuz = { asama: "", durum: "" };
    const suzSatir = (etiket, anahtar, secenekler) => {
        const r = elYap("div", "gl-kat-suz");
        r.appendChild(elYap("span", "gl-secim-grup-ad", etiket));
        secenekler.forEach(([v, t]) => {
            const b = elYap("button", "gl-suz-btn" + (katSuz[anahtar] === v ? " secili" : ""), t);
            b.type = "button";
            b.onclick = () => { katSuz[anahtar] = v; r.querySelectorAll("button").forEach(x => x.classList.toggle("secili", x === b)); katalogCiz(); };
            r.appendChild(b);
        });
        return r;
    };
    aciklamaKutu.appendChild(suzSatir("Aşama", "asama", [["", "Hepsi"], ["1", "Kendi dönüşümü"], ["2", "Aile içi"], ["3", "Aileler arası"]]));
    aciklamaKutu.appendChild(suzSatir("Durum", "durum", [["", "Hepsi"], ["evet", "Kullanılabilir"], ["hayir", "Kullanılamaz"], ["onerilmedi", "Kullanılabilir, önerilmedi"]]));
    const at = elYap("table", "dg-tablo gl-katalog");
    const acg = document.createElement("colgroup");
    [33, 17, 19, 15, 16].forEach(w => { const col = document.createElement("col"); col.style.width = w + "%"; acg.appendChild(col); });
    at.appendChild(acg);
    const ath = document.createElement("thead"), atr = document.createElement("tr");
    [["Dönüşüm", ""], ["Bu veride", "Bu veride kullanılabilir mi (üzerine gelince neden)"], ["Uygulanabilir", "Kaç grupta uygulanabilir"],
     ["Önerilen", "Kaç grupta önerildi"], ["Seçili", "Şu an kaç grupta seçili (her değişiklikte güncellenir)"]].forEach(([x, t]) => {
        const th_ = elYap("th", "", x); if (t) th_.title = t; atr.appendChild(th_); });
    ath.appendChild(atr); at.appendChild(ath);
    const atb = document.createElement("tbody");
    at.appendChild(atb);
    const katAcik = new Set();
    const katSayi = {};
    function katalogCiz() {
        atb.textContent = "";
        /* Canlı sayılar: önerilen ve şu an seçili birim, çıkarılan ve eklenen. */
        const say = {};
        birimler.forEach(b => {
            const os = new Set((oneri[b.id] || {}).sec || []), ks = new Set(karar[b.id].sec || []);
            os.forEach(c => { const x = say[c] = say[c] || { sec: 0, cik: 0, ekl: 0 }; if (!ks.has(c)) x.cik++; });
            ks.forEach(c => { const x = say[c] = say[c] || { sec: 0, cik: 0, ekl: 0 }; x.sec++; if (!os.has(c)) x.ekl++; });
        });
        Object.assign(katSayi, say);
        let sonGrup = "", gos = 0;
        (alan.katalog || []).slice().sort((a, b) => kodAsama(a.kod) - kodAsama(b.kod)).forEach(k => {
            const kul = k.kullanilabilir !== false && (k.uygulanabilir === undefined || k.uygulanabilir > 0);
            if (katSuz.asama && String(kodAsama(k.kod)) !== katSuz.asama) return;
            if (katSuz.durum === "evet" && !kul) return;
            if (katSuz.durum === "hayir" && kul) return;
            if (katSuz.durum === "onerilmedi" && !(kul && !k.onerilen)) return;
            gos++;
            const grupAdi = ASAMA_ADI[kodAsama(k.kod)] || "";
            if (grupAdi !== sonGrup) {
                sonGrup = grupAdi;
                const gr = document.createElement("tr");
                const gt = elYap("td", "gl-katalog-grup", grupAdi);
                gt.colSpan = 5; gr.appendChild(gt); atb.appendChild(gr);
            }
            const x = say[k.kod] || { sec: 0, cik: 0, ekl: 0 };
            const r = elYap("tr", "gl-kat-satir" + (katAcik.has(k.kod) ? " acik" : ""));
            const ad = elYap("td", "pf-kolon-ad gl-kat-ad");
            ad.append(elYap("span", "gl-kat-ok", katAcik.has(k.kod) ? "▾" : "▸"), elYap("span", "", " " + k.ad));
            const durum = elYap("td", kul ? "gl-k-evet" : "gl-k-hayir", kul ? "Kullanılabilir" : "Kullanılamaz");
            durum.title = k.neden || "";
            const secTd = elYap("td", "");
            secTd.appendChild(elYap("div", x.cik || x.ekl ? "gl-k-degisti" : "", ftBinlik(x.sec)));
            if (x.cik || x.ekl) secTd.appendChild(elYap("div", "gl-k-alt",
                [x.cik ? ftBinlik(x.cik) + " çıkarıldı" : "", x.ekl ? ftBinlik(x.ekl) + " eklendi" : ""].filter(Boolean).join(", ")));
            r.append(ad, durum, elYap("td", "", ftBinlik(k.uygulanabilir || 0)), elYap("td", "", ftBinlik(k.onerilen || 0)), secTd);
            r.onclick = () => { if (katAcik.has(k.kod)) katAcik.delete(k.kod); else katAcik.add(k.kod); katalogCiz(); };
            atb.appendChild(r);
            if (katAcik.has(k.kod)) {
                const dr = document.createElement("tr");
                const dt = elYap("td", "gl-kat-ayrinti");
                dt.colSpan = 5;
                const sat = (et, deger, sinif) => {
                    if (!deger) return;
                    const d = elYap("div", "gl-kat-sat" + (sinif ? " " + sinif : ""));
                    d.append(elYap("b", "", et), elYap("span", "", deger));
                    dt.appendChild(d);
                };
                sat("Ne yapar", k.ne_yapar);
                sat("Örnek", k.ornek);
                sat("Bu veride", k.bu_veride);
                sat("Ne zaman işe yarar", k.ne_zaman);
                sat("Model türleri", k.model_notu);
                sat(kul ? "Neden kullanılabilir" : "Neden kullanılamaz", k.neden, kul ? "" : "gl-uyari");
                if (k.olculen) sat("Ölçüm", "Ölçülen " + ftBinlik(k.olculen) + " grubun " + ftBinlik(k.degerli || 0) + " tanesinde yeni bilgi getiriyor (IV artışı en az 0,02 ve kaynakla ilişki 0,95 altı ya da doğrusal uyum artışı en az 0,01).");
                if (kul && !k.onerilen) sat("Neden önerilmedi", k.onerilmeme, "gl-uyari");
                if (kul) {
                    const db = elYap("button", "dg-toplu-btn", "Uygulanabilen grupları göster");
                    db.type = "button";
                    db.onclick = e => {
                        e.stopPropagation();
                        suz.kod = k.kod; suz.kodMod = "uygulanabilir"; suz.durum = ""; suz.tip = "";
                        ara.value = ""; aktif = "birim"; listeCiz();
                    };
                    dt.appendChild(db);
                }
                dr.appendChild(dt);
                atb.appendChild(dr);
            }
        });
        if (!gos) {
            const r = document.createElement("tr"); const td = elYap("td", "gl-not", "Süzgeçle eşleşen dönüşüm yok."); td.colSpan = 5; r.appendChild(td); atb.appendChild(r);
        }
    }
    const atSar = elYap("div", "gl-birim-ic gl-katalog-sar");
    atSar.appendChild(at);
    aciklamaKutu.appendChild(atSar);

    /* ---- Sekmeler: Birimler (kararlar), Üretim Planı (birim × dönüşüm),
       Üretime Girmeyen (kaynak kolonlar) ve Dönüşümler (katalog). ---- */
    const sekmeBar = elYap("div", "dg-sekmeler");
    sekmeBar.setAttribute("role", "tablist");
    const SEKMELER = [["birim", "Kolon Grupları"], ["plan", "Üretim Planı"], ["dis", "Üretime Girmeyen"], ["kat", "Dönüşümler"]];
    const sekmeDugme = {}, sekmeSayi = {};
    let aktif = "birim";
    SEKMELER.forEach(([ad, et]) => {
        const b = elYap("button", "dg-sekme", "");
        b.type = "button";
        b.setAttribute("role", "tab");
        sekmeSayi[ad] = elYap("span", "dg-sekme-sayi", "");
        b.append(elYap("span", "", et), sekmeSayi[ad]);
        b.onclick = () => { aktif = ad; listeCiz(); };
        sekmeBar.appendChild(b);
        sekmeDugme[ad] = b;
    });
    sol.appendChild(sekmeBar);
    /* ---- Süzgeç çubuğu (Birimler ve Üretim Planı): birim tipi, durum,
       dönüşüm ve arama. Çiplerdeki sayılar öbür süzgeçlere göre canlıdır.
       Birimler'de öğe birimdir, Üretim Planı'nda (birim, dönüşüm) satırıdır. ---- */
    const suz = { tip: "", durum: "uret", kod: "", kodMod: "secili", oneren: "" };
    /* Üretim Planı görünümü: kolon bazında (her satır üretilecek bir kolon)
       ya da dönüşüm bazında (her satır bir birimde bir dönüşüm). */
    let planGor = "kolon";
    const TUR_SIRA = ["kolon", "aile", "cift", "grup", "satir"];
    const suzgec = elYap("div", "gl-suzgec");
    const suzSatiri = etiket => {
        const r = elYap("div", "gl-suz-satir");
        r.appendChild(elYap("span", "gl-suz-ad", etiket));
        const ic = elYap("div", "gl-suz-cipler");
        r.appendChild(ic);
        suzgec.appendChild(r);
        return ic;
    };
    const gorunumCipler = suzSatiri("Görünüm");
    const tipCipler = suzSatiri("Grup tipi");
    const durumCipler = suzSatiri("Durum");
    const arac = suzSatiri("Dönüşüm");
    arac.classList.add("gl-arac");
    const secenek = (sel, v, t) => { const op = document.createElement("option"); op.value = v; op.textContent = t; sel.appendChild(op); return op; };
    const kodSel = document.createElement("select");
    kodSel.className = "gl-param-sec gl-kod-sec";
    kodSel.title = "Yalnız bu dönüşümün geçtiği grupları ya da satırları gösterir.";
    secenek(kodSel, "", "Bütün dönüşümler");
    [1, 2, 3].forEach(a => {
        const kodlar = (alan.katalog || []).filter(k => kodAsama(k.kod) === a && (k.uygulanabilir === undefined || k.uygulanabilir > 0));
        if (!kodlar.length) return;
        const og = document.createElement("optgroup");
        og.label = ASAMA_ADI[a] || "";
        secenek(og, "a:" + a, "Bu gruptaki bütün dönüşümler");
        kodlar.forEach(k => secenek(og, k.kod, k.ad));
        kodSel.appendChild(og);
    });
    kodSel.onchange = () => { suz.kod = kodSel.value; listeCiz(); };
    const kodModSel = document.createElement("select");
    kodModSel.className = "gl-param-sec gl-kodmod-sec";
    secenek(kodModSel, "secili", "seçili olduğu gruplar");
    secenek(kodModSel, "uygulanabilir", "uygulanabildiği gruplar");
    kodModSel.onchange = () => { suz.kodMod = kodModSel.value; listeCiz(); };
    const onerenSel = document.createElement("select");
    onerenSel.className = "gl-param-sec gl-oneren-sec";
    [["", "Öneren: hepsi"], ["dm", "Öneren: dil modeli"], ["kod", "Öneren: kod (ölçüm ya da kural)"], ["siz", "Sizin eklediğiniz"]]
        .forEach(([v, t]) => secenek(onerenSel, v, t));
    onerenSel.onchange = () => { suz.oneren = onerenSel.value; listeCiz(); };
    const ara = document.createElement("input");
    ara.type = "search";
    ara.className = "gl-ara";
    ara.placeholder = "Grup, kaynak kolon ya da üretilecek kolon adında ara";
    ara.oninput = () => listeCiz();
    const suzTemizle = elYap("button", "dg-toplu-btn", "Süzgeçleri Temizle");
    suzTemizle.type = "button";
    suzTemizle.onclick = () => {
        suz.tip = ""; suz.durum = ""; suz.kod = ""; suz.kodMod = "secili"; suz.oneren = "";
        ara.value = ""; listeCiz();
    };
    arac.append(kodSel, kodModSel, onerenSel, ara, suzTemizle);
    const kodEsler = c => !suz.kod || (suz.kod.startsWith("a:") ? String(kodAsama(c)) === suz.kod.slice(2) : c === suz.kod);
    const aramaEsler = b => {
        const q = ara.value.trim().toUpperCase();
        return !q || b.ad.toUpperCase().includes(q) || (b.kolonlar || []).some(x => String(x).toUpperCase().includes(q));
    };
    /* Birim süzgeci; haric verilen boyut sayılırken atlanır (canlı sayılar). */
    const birimEsler = (b, haric) => {
        const k = karar[b.id], n = (k.sec || []).length;
        if (haric !== "tip" && suz.tip && b.tur !== suz.tip) return false;
        if (haric !== "durum") {
            if (suz.durum === "uret" && !n) return false;
            if (suz.durum === "yok" && n) return false;
            if (suz.durum === "fark" && !farkli(b.id)) return false;
        }
        if (suz.kod) {
            /* Üretilmeyecek birimde seçili dönüşüm olmaz: uygulanabilenlere bakılır. */
            const havuz = (suz.kodMod === "uygulanabilir" || (haric !== "durum" && suz.durum === "yok")) ? mumkunGor(b) : (k.sec || []);
            if (!havuz.some(kodEsler)) return false;
        }
        return aramaEsler(b);
    };
    /* Üretim Planı satırları: önerilen ya da seçili her (birim, dönüşüm). */
    const planSatirlari = (haric, ham) => {
        const cikti = [];
        birimler.forEach(b => {
            if (haric !== "tip" && suz.tip && b.tur !== suz.tip) return;
            if (!ham && !aramaEsler(b)) return;
            const o = oneri[b.id] || {}, ks = karar[b.id].sec || [], os = o.sec || [];
            const kodEk = new Set((o.kod_ekledi || []).map(e => e.kod));
            const km = (b.katki || {}).kodlar || {};
            Array.from(new Set(os.concat(ks))).forEach(c => {
                if (!kodEsler(c)) return;
                const durum = os.includes(c) ? (ks.includes(c) ? "secili" : "cikan") : "eklenen";
                if (!ham && haric !== "durum") {
                    if (suz.durum === "uret" && durum === "cikan") return;
                    if (suz.durum === "yok" && durum !== "cikan") return;
                    if (suz.durum === "fark" && durum === "secili") return;
                }
                const onerenKod = !os.includes(c) ? "siz" : kodEk.has(c) ? "kod" : (o.kaynak === "dil modeli" || o.kaynak === "sohbet") ? "dm" : "kod";
                if (suz.oneren && onerenKod !== suz.oneren) return;
                const oneren = !os.includes(c) ? "Siz" : kodEk.has(c) ? "Kod (ölçüm)"
                    : o.kaynak === "dil modeli" ? "Dil modeli" : o.kaynak === "sohbet" ? "Sohbet" : "Kod (kural)";
                const a = String(kodAsama(c)), m = km[c];
                const ger = kodEk.has(c) ? (o.kod_ekledi.find(e => e.kod === c) || {}).neden
                    : (o.sayisiz ? "" : (o["g" + a] || "")) || (m ? "" : o.gerekce || "");
                cikti.push({ b, c, a, durum, oneren, m, ger });
            });
        });
        return cikti;
    };
    /* Kolon bazında plan: her satır bir kolon. Durum: secili (üretilecek,
       öneriyle aynı), eklenen (üretilecek, öneride yoktu), cikan (önerildi,
       üretilmeyecek), disarida (öneri de dışarıda bırakmıştı). Ölçüm satırı
       olmayan dönüşüm (eşik, iş kuralı aralıkları) tek satırda kalır. */
    const planKolonlari = haric => {
        const cikti = [];
        const q = ara.value.trim().toUpperCase();
        planSatirlari(haric, true).forEach(x => {
            const k = karar[x.b.id], o = oneri[x.b.id] || {};
            const s = kolSatir(x.b.id, x.c);
            const kh = new Set((k.haric || {})[x.c] || []), oh = new Set((o.haric || {})[x.c] || []);
            const kodSecili = x.durum !== "cikan", kodOnerili = x.durum !== "eklenen";
            const birimEslesti = !q || aramaEsler(x.b);
            const ekle = (r, n) => {
                if (!birimEslesti && !(r && String(r[0]).toUpperCase().includes(q))) return;
                const uret = kodSecili && !(r && kh.has(r[0]));
                const onerildi = kodOnerili && !(r && oh.has(r[0]));
                const durum = uret ? (onerildi ? "secili" : "eklenen") : (onerildi ? "cikan" : "disarida");
                if (haric !== "durum") {
                    if (suz.durum === "uret" && !uret) return;
                    if (suz.durum === "yok" && uret) return;
                    if (suz.durum === "fark" && uret === onerildi) return;
                }
                cikti.push({ b: x.b, c: x.c, a: x.a, m: x.m, ger: x.ger, oneren: x.oneren, kodDurum: x.durum, r, n, durum });
            };
            if (s && s.length) s.forEach(r => ekle(r, 1));
            else ekle(null, kodKolonSayisi(x.b, x.c));
        });
        return cikti;
    };
    const DURUM_SUZ = [["", "Hepsi", "Süzgeç yok."],
        ["uret", "Üretilecek", "Gruplar: en az bir dönüşümü seçili gruplar. Üretim Planı: üretilecek kolonlar ya da seçili dönüşümler."],
        ["yok", "Üretilmeyecek", "Gruplar: hiçbir dönüşümü seçili olmayan gruplar. Üretim Planı: dışarıda bırakılan kolonlar ya da çıkarılan dönüşümler."],
        ["fark", "Öneriden farklı", "Gruplar: seçimi öneriden farklı gruplar. Üretim Planı: sizin eklediğiniz ya da çıkardığınız satırlar."]];
    function suzgecCiz() {
        const plan = aktif === "plan";
        const ogeler = haric => plan ? (planGor === "kolon" ? planKolonlari(haric) : planSatirlari(haric))
            : birimler.filter(b => birimEsler(b, haric));
        /* Görünüm (yalnız Üretim Planı) */
        gorunumCipler.parentNode.hidden = !plan;
        gorunumCipler.textContent = "";
        [["kolon", "Kolon bazında", "Her satır üretilecek bir kolon: adı, kendi IV'si, kaynağa göre artışı ve doğrusal uyumu."],
         ["donusum", "Dönüşüm bazında", "Her satır bir grupta bir dönüşüm: kaç kolon üreteceği, en iyi kolonunun ölçümü ve gerekçesi."]]
            .forEach(([v, t, baslik]) => {
                const b = elYap("button", "gl-suz-btn" + (planGor === v ? " secili" : ""), t);
                b.type = "button"; b.title = baslik;
                b.onclick = () => { planGor = v; listeCiz(); };
                gorunumCipler.appendChild(b);
            });
        const cip = (kap, secili, metin, sayi, tikla, baslik) => {
            const b = elYap("button", "gl-suz-btn" + (secili ? " secili" : ""), metin);
            b.type = "button";
            b.appendChild(elYap("span", "gl-suz-say", ftBinlik(sayi)));
            if (baslik) b.title = baslik;
            b.disabled = !sayi && !secili;
            b.onclick = tikla;
            kap.appendChild(b);
        };
        /* Birim tipi */
        tipCipler.textContent = "";
        const tOge = ogeler("tip");
        const tSay = {};
        tOge.forEach(x => { const t = (x.b || x).tur; tSay[t] = (tSay[t] || 0) + 1; });
        cip(tipCipler, !suz.tip, "Hepsi", tOge.length, () => { suz.tip = ""; listeCiz(); });
        TUR_SIRA.filter(t => birimler.some(b => b.tur === t)).forEach(t =>
            cip(tipCipler, suz.tip === t, TUR_ADI[t], tSay[t] || 0, () => { suz.tip = suz.tip === t ? "" : t; listeCiz(); }, TUR_ACIK[t]));
        /* Durum */
        durumCipler.textContent = "";
        const dOge = ogeler("durum");
        const dSay = { "": dOge.length, uret: 0, yok: 0, fark: 0 };
        dOge.forEach(x => {
            if (plan) {
                if (x.durum === "secili" || x.durum === "eklenen") dSay.uret++; else dSay.yok++;
                if (x.durum === "eklenen" || x.durum === "cikan") dSay.fark++;
            }
            else { if ((karar[x.id].sec || []).length) dSay.uret++; else dSay.yok++; if (farkli(x.id)) dSay.fark++; }
        });
        DURUM_SUZ.forEach(([v, t, baslik]) =>
            cip(durumCipler, suz.durum === v, t, dSay[v], () => { suz.durum = v; listeCiz(); }, baslik));
        kodSel.value = suz.kod;
        kodModSel.value = suz.kodMod;
        onerenSel.value = suz.oneren;
        kodModSel.hidden = plan || !suz.kod;
        onerenSel.hidden = !plan;
        suzTemizle.hidden = !(suz.tip || suz.durum || suz.kod || suz.oneren || ara.value.trim());
    }
    sol.appendChild(suzgec);
    const altArac = elYap("div", "gl-alt-arac");
    const geriBtn = elYap("button", "dg-toplu-btn", "Hepsini Önerilere Döndür");
    geriBtn.type = "button";
    geriBtn.onclick = () => {
        if (kart.classList.contains("kilitli")) return;
        birimler.forEach(b => {
            const o = oneri[b.id] || { sec: [], param: {} };
            karar[b.id] = { sec: (o.sec || []).slice(), param: kopya(o.param), haric: kopya(o.haric) };
        });
        haricBekleyen.clear();
        tumunuCiz();
    };
    const sekmeNot = elYap("div", "gl-not", "");
    altArac.appendChild(sekmeNot);
    if (!kilitli) altArac.appendChild(geriBtn);
    sol.appendChild(altArac);
    const liste = elYap("div", "gl-liste");
    sol.appendChild(liste);

    const kaynakMetni = o => !o ? "" : o.kaynak === "dil modeli" ? "Öneriyi veren: Dil modeli"
        : o.kaynak === "sohbet" ? "Öneriyi veren: Sohbet (onayınızla eklenir)"
        : o.kaynak === "secenek yok" ? "Öneriyi veren: Kod. Bu model türünde bu grupta uygulanabilen dönüşüm yok; dil modeline sorulmadı."
        : o.dm_yok ? "Öneriyi veren: Kod, veriye bakan kural (dil modeli üç denemede cevap vermedi)"
        : "Öneriyi veren: Kod, veriye bakan kural";

    /* Kodun ölçtüğü katkı: her dönüşümün ürettiği kolonların en iyi IV'si,
       kaynağa göre artışı ve kaynakla sıra ilişkisi (eğitim satırları). */
    const ES = alan.katki_esik || { artis: 0.02, iliski: 0.95, dilim: 10 };
    const sayiYaz = (v, h) => v === null || v === undefined ? "-" : Number(v).toFixed(h).replace(".", ",");
    /* MODELDE ÖLÇÜM (kod hesaplar): dönüşümün düzeyi sunucudan gelir
       (b.kod_karar[kod]: k Üret / Üretme, n neden, d doğrusal düzeyi, a ağaç
       düzeyi). Ön yüz karar vermez, yalnız yazar. Düzeyler ölçüm nesnesine
       de işlenir (m._d, m._a, m._k). */
    const DUZEY_ADI = alan.duzey_adi || { belirgin: "belirgin artış", sans: "artış şans payı içinde", kucuk: "artış var ama çok küçük", yok: "artış yok", olculmez: "ölçülmez", olculemedi: "ölçülemedi" };
    const AGAC_YOK_ADI = alan.agac_yok_adi || {};
    birimler.forEach(b => Object.entries(b.kod_karar || {}).forEach(([c, kk]) => {
        const m = ((b.katki || {}).kodlar || {})[c];
        if (m) { m._d = kk.d; m._a = kk.a; m._k = kk.k; m._b = kk.b || null; m._l = kk.l || null; }
    }));
    const modelOlculdu = m => !!m && m._d !== undefined && (m._d !== "olculemedi" || (m._a !== "olculemedi" && m._a !== "olculmez"));
    const UYUM_ESIK = ES.uyum || 0.01;
    const uyumVar = m => !!m && (m._d !== undefined ? m._d === "belirgin" : (m.uyum !== null && m.uyum !== undefined && m.uyum >= UYUM_ESIK));
    const ivDegerlendir = m => {
        if (!m || m.iv === null || m.iv === undefined) return ["", "Ölçülemedi"];
        if (m.iliski !== null && m.iliski !== undefined && m.iliski >= ES.iliski) return ["gl-k-ayni", "Kaynakla aynı bilgi"];
        if (m.artis === null || m.artis === undefined) return m.iv >= ES.artis ? ["gl-k-yeni", "Hedefle ilişkili"] : ["gl-k-zayif", "Hedefle ilişkisi zayıf"];
        return m.artis >= ES.artis ? ["gl-k-yeni", "Yeni bilgi"] : ["gl-k-zayif", "Belirgin artış yok"];
    };
    /* Modelde ölçüldüyse değerlendirme modeldeki artışa göre; ölçülemediyse IV'ye göre. */
    const degerlendir = m => {
        if (!modelOlculdu(m)) return ivDegerlendir(m);
        /* Birlikte ölçüm yapıldıysa karar odur (bütün kolonlarla aynı modelde): doğrusal (_l) ve ağaç (_b). */
        const d = m._l ? m._l === "d" : m._d === "belirgin", a = m._b ? m._b === "d" : m._a === "belirgin";
        const bir_ = !!(m._l || m._b);
        if (d && a) return ["gl-k-yeni", bir_ ? "İki modelde yeni bilgi" : "İki modelde artış"];
        if (d) return ["gl-k-yeni", bir_ ? "Doğrusal modelde yeni bilgi" : "Doğrusal modelde artış"];
        if (a) return ["gl-k-yeni", bir_ ? "Ağaç modelinde yeni bilgi" : "Ağaç modelinde artış"];
        if (m._b === "t" && m._l !== "e") return ["gl-k-zayif", "Üretilen başka kolonun tekrarı"];
        if (m._b === "e" || m._l === "e") return ["gl-k-zayif", "Öteki üretilenler aynı bilgiyi veriyor"];
        if (bir_) return ["gl-k-zayif", "Bütün kolonlarla yeni bilgi yok"];
        if (m._d === "sans" || m._a === "sans") return ["gl-k-zayif", "Şans payı içinde"];
        if (m._d === "kucuk" || m._a === "kucuk") return ["gl-k-zayif", "Artış çok küçük"];
        return ["gl-k-zayif", "Modelde artış yok"];
    };
    /* Kolon satırı: [ad, iv, artış, ilişki, doğrusal artış, değerli, ek]. */
    const kolonDegerlendir = r => {
        const e = r[6];
        if (!e || ((e.dp === null || e.dp === undefined) && (e.ag === null || e.ag === undefined) && !e.at && !e.bk && !e.lk))
            return r[5] ? ["gl-k-yeni", "Yeni bilgi"] : ivDegerlendir({ iv: r[1], artis: r[2], iliski: r[3] });
        /* bk: birlikte ölçümün sonucu (d yeni bilgi, g kolonlar birlikte, t tekrar, e son elemede düştü, y yok). */
        const at = e.at && !e.bk;
        if (e.sz) return ["gl-k-engel", "Sızıntı şüphesi: üretilmez"];
        if (e.kr === "k") return ["gl-k-engel", "Dağılımı kayıyor: üretilmez"];
        if (e.kr === "z") return ["gl-k-engel", "Yönü değişiyor: üretilmez"];
        if (e.bk === "t" && !r[5]) return ["gl-k-zayif", "Tekrar" + (e.bt ? ": " + e.bt : "")];
        if (e.d && (e.a || at)) return ["gl-k-yeni", "İki modelde değerli"];
        if (e.d) return ["gl-k-yeni", "Doğrusal modelde değerli"];
        if (e.a) return ["gl-k-yeni", e.bk === "g" ? "Öteki kolonlarıyla birlikte değerli" : e.bk ? "Bütün kolonlarla birlikte değerli" : "Ağaç modelinde değerli"];
        if (at) return ["gl-k-yeni", "Ağaçta birlikte değerli"];
        if (e.bk === "e" || e.lk === "e") return ["gl-k-zayif", "Öteki üretilenler aynı bilgiyi veriyor"];
        return ["gl-k-zayif", "Modelde artış yok"];
    };
    const yuzdeYaz = p_ => p_ === null || p_ === undefined ? "" : (p_ * 100 < 0.1 ? "%0,1'den az" : "%" + sayiYaz(p_ * 100, p_ * 100 < 10 ? 1 : 0));
    /* Bir modeldeki artış tek satır: "+0,012 · şans %0,4". */
    const modelYaz = (artis, p_) => artis === null || artis === undefined ? "-"
        : artisYaz(artis) + (p_ === null || p_ === undefined ? "" : " · şans " + yuzdeYaz(p_));
    const OLCUM_BILGI = "**Bu sayıları kim hesaplar?** Hepsini kod hesaplar (Python); dil modeli hesap yapmaz, sayı yazmaz.\n\n"
        + "**Doğrusal model:** üretilen kolon, kendi kaynak kolonlarıyla birlikte lojistik modele girince ayırma gücü (C-value) ne kadar artıyor. Her kolon için ayrı ölçülür.\n\n"
        + "**Ağaç model:** dönüşümün ürettiği kolonların hepsi, grubun kaynak kolonlarıyla birlikte ağaç modeline (platformun model algoritması) girince C-value ne kadar artıyor. Kolonlar tek tek değer taşımasa da birlikte taşıyorsa burada görünür. Tek kolonun dönüşümünde ölçülmez: ağaç aynı bölmeleri ham kolonla kurar. Ağaca kolon başına sınırlı bölme hakkı verilir (gerçek modelde yüzlerce kolon aynı bütçeyi paylaşır); sınırsız bölmeyle ağaç iki kolonun oranını kendisi yaklaşık kurar ve her oran değersiz görünürdü.\n\n"
        + "**Uyum (yalnız doğrusal model):** modelin tahmin hatasının (log-loss) yüzde kaç azaldığı. Logaritma, karekök, Yeo-Johnson gibi dönüşümler değerlerin sırasını değiştirmez, bu yüzden tek kolonlu modelde C-value artmaz; yaptıkları şey ilişkinin biçimini düzeltmektir ve bu uyumda görünür. Doğrusal modelde C-value ya da uyum belirgin artıyorsa kod «belirgin artış» der (uyum eşiği %" + sayiYaz((ES.ll || 0.005) * 100, 1) + ").\n\n"
        + "**Bütün kolonlarla aynı modelde (kodun kararı buna göre):** üretilen kolon, veri setindeki bütün ham kolonlarla aynı modele konur. "
        + "Ağaç: kolon karıştırılır; C-value düşüyorsa model o kolondan yeni bilgi alıyordur. Sırası başka bir üretilen kolonla neredeyse aynı olan «tekrar» sayılır; kalanlar modelden çıkarılıp model yeniden kurularak sınanır. "
        + "Doğrusal: kolon, bütün ham kolonlarla kurulan lojistik modele eklenir; C-value ya da uyum iyileşiyorsa yeni bilgi veriyordur. Yeni bilgi veren kolon modelde kalır, sonraki kolon onun da üstüne ne kattığıyla ölçülür (aynı bilgiyi veren ikincisi elenir). "
        + "Çok sayıda aday aynı anda sınandığı için şans sınırı aday sayısına göre sıkılaşır. Bu ölçüm yapılamadıysa «Kendi kaynak kolonlarıyla» ölçümüne bakılır.\n\n"
        + "**Nasıl ölçülür?** Yalnız eğitim satırlarında" + (alan.ornek_notu ? " (büyük veride örneğinde)" : ", örneklemesiz") + ". Model satırların bir yarısında kurulur, öbür yarısında puanlanır; sonra tersi. Kurulduğu satırda ölçmek tesadüfi uyumu katkı gibi gösterirdi.\n\n"
        + "**Şans:** artışın şans eseri olma ihtimali (DeLong testi). Sınır " + yuzdeYaz(ES.sinir || 0.05) + " (02.1.1'deki Tesadüf Olasılığı).\n\n"
        + "**Kodun kararı:** artış en az " + sayiYaz(ES.abl || 0.002, 3) + ", şans ihtimali sınırın altında ve artış verinin iki yarısında da varsa «belirgin artış» sayılır; iki modelden birinde belirginse kod «Üret» der. Aynı bilgiyi veren dönüşümlerden yalnız biri önerilir.\n\n"
        + "**IV ve kaynakla sıra:** bilgi içindir; karar bunlara göre verilmez. Modelde ölçülemeyen dönüşümde (çok az satır gibi) IV'ye bakılır.";
    const artisYaz = v => v === null || v === undefined ? "-" : (v >= 0 || Math.abs(v) < 0.0005 ? "+" : "eksi ") + sayiYaz(Math.abs(v), 3);
    /* BİRLİKTE ÖLÇÜM (bütün kolonlarla aynı modelde). Düşüş küçük sayıdır: dört ondalık. */
    const BIRLIKTE_ADI = alan.birlikte_adi || {};
    const dususYaz = v => v === null || v === undefined ? "-" : (v >= 0 || Math.abs(v) < 0.00005 ? "+" : "eksi ") + sayiYaz(Math.abs(v), 4);
    const DBIRLIKTE_ADI = alan.dogrusal_birlikte_adi || {};
    /* Dönüşüm satırı: model başına "yeni bilgi veren / denenen kolon" ve en yüksek değişim. */
    const birlikteYaz = (bir, bd) => {
        if (!bir || !(bir.n || bir.ln)) return "-";
        const par = [];
        if (bir.ln) par.push("Doğrusal " + ftBinlik(bir.ld || 0) + " / " + ftBinlik(bir.ln) + (bir.ld && bir.la !== null && bir.la !== undefined ? " · " + dususYaz(bir.la) : ""));
        if (bir.n) par.push("Ağaç " + (bd === "t" ? "tekrar" : ftBinlik(bir.d || 0) + " / " + ftBinlik(bir.n) + (bir.en !== null && bir.en !== undefined && bir.d ? " · " + dususYaz(bir.en) : "")));
        return par.join("\n");
    };
    /* Kolon satırı. */
    const kolonBirlikteYaz = e => {
        const par = [];
        if (e.lk) par.push("Doğrusal " + (e.lk === "d" ? (e.la !== null && e.la !== undefined ? dususYaz(e.la) + " · şans " + yuzdeYaz(e.lp) : "yeni bilgi") : e.lk === "e" ? "aynı bilgi" : "yok"));
        if (e.bk) par.push("Ağaç " + (e.bk === "t" ? "tekrar" : (e.bd === null || e.bd === undefined) ? "yok"
            : (e.bd === 0 && e.bp === 1) ? "kullanmadı" : dususYaz(e.bd) + " · şans " + yuzdeYaz(e.bp)));
        return par.length ? par.join("\n") : "-";
    };
    /* Kolon satırının sağlamlık hücresi: [sınıf, metin]. Kayma (PSI) ve hangi sette, yön ve tek
       yönlülük; yeni bilgi veren kolonda kaç model ayarında, ormanda ve yön kısıtıyla sonuç. */
    const kolonSaglamYaz = e => {
        const par = [];
        const setAd = (alan.katki_esik || {}).set_adi || {};
        if (e.sz) par.push("Sızıntı şüphesi · C-value " + sayiYaz(e.c, 2));
        if (e.psi !== null && e.psi !== undefined) par.push("Kayma " + sayiYaz(e.psi, 2) + (e.pss ? " · " + (setAd[e.pss] || e.pss) : ""));
        if (e.yon) par.push((e.yon > 0 ? "Risk artan" : "Risk azalan") + (e.mono === null || e.mono === undefined ? "" : e.mono >= 0.75 ? " · tek yönlü" : " · dalgalı"));
        if (e.kr === "z") par.push("İlk yarı " + sayiYaz(e.ce, 2) + " · son yarı " + sayiYaz(e.cg, 2));
        const sn = [];
        if (e.kt) sn.push("Bölme " + e.kb + "/" + e.kt);
        if (e.at) sn.push("Ayar " + e.as + "/" + e.at);
        if (e.ab) sn.push("Aile " + e.ao + "/" + e.ab);
        else if (e.ok) sn.push("Orman " + (e.ok === "d" ? "✓" : "✗"));
        if (e.yk === 0 || e.yk === 1) sn.push("Yön kısıtı " + (e.yk ? "✓" : "✗"));
        if (sn.length) par.push(sn.join(" · "));
        if (e.ev) par.push("Evrimsel aramada geri geldi");
        else if (e.en === "evrim") par.push("Evrimsel aramada çıktı");
        const sinif = (e.sz || e.kr === "k" || e.kr === "z") ? " gl-s-engel" : e.kr === "i" ? " gl-s-izle" : "";
        return ["gl-cok-satir" + sinif, par.length ? par.join("\n") : "-"];
    };
    /* Birimde açık (kolonları görünen) dönüşümler: "id|kod" -> true / false;
       yoksa seçili dönüşüm açık, seçili olmayan kapalı gelir. */
    const kolAcik = {};
    function katkiTablosu(b, k) {
        const kt = b.katki || {};
        const sar = elYap("div", "gl-katki");
        sar.appendChild(elYap("div", "gl-alt-baslik", "Ölçüm ve kolon seçimi (eğitim satırları" + (alan.ornek_notu ? "nın örneği)" : ", örneklemesiz)")));
        sar.appendChild(elYap("div", "gl-not", (kt.kaynak_iv !== null && kt.kaynak_iv !== undefined
            ? "Kaynak kolonların en iyi IV'si " + sayiYaz(kt.kaynak_iv, 3) + " (" + (kt.kaynak_kolon || "") + "). " : "")
            + "Her dönüşümün ürettiği her kolon ayrı ölçülür. Karar modeldeki artışa göre verilir: «Doğrusal Model» kolonun kendi kaynaklarıyla birlikte "
            + "lojistik modelde C-value artışı; «Ağaç Model» dönüşümün kolonları birlikte eklenince ağaç modelindeki artış (kolon satırında: o kolon "
            + "karıştırılınca modelin kaybı). Yanındaki yüzde, artışın şans eseri olma ihtimalidir. IV ve kaynakla ilişki bilgi içindir. "
            + "Dönüşüm satırına tıklayınca kolonları açılır; seçili dönüşümde kutuyla tek tek üretime alınır ya da dışarıda bırakılır."));
        const t = elYap("table", "dg-tablo gl-katki-tablo gl-kolon-tablo");
        const kcg = document.createElement("colgroup");
        [20, 5, 5, 6, 6, 11, 11, 11, 11, 10, 4].forEach(w => { const col = document.createElement("col"); col.style.width = w + "%"; kcg.appendChild(col); });
        t.appendChild(kcg);
        const th = document.createElement("thead"), tr = document.createElement("tr");
        [["Dönüşüm ve Kolon", ""], ["Kolon", "Seçili dönüşümde üretilecek kolon sayısı bölü dönüşümün ürettiği kolon sayısı"], ["IV", ""],
         ["Kaynağa Göre", "Kolonun IV'si eksi kaynak kolonların en iyi IV'si"], ["Kaynakla İlişki", "Kaynak kolonlarla sıra ilişkisi (Spearman)"],
         ["Doğrusal Model", "Kendi kaynak kolonlarıyla birlikte lojistik modelde C-value artışı ve şans ihtimali"],
         ["Ağaç Model", "Grubun kaynak kolonlarıyla birlikte ağaç modelinde C-value artışı ve şans ihtimali"],
         ["Bütün Kolonlarla", "Kolon, bütün ham kolonlarla aynı ağaç modelinde karıştırılınca C-value düşüşü ve şans ihtimali; tekrar: sırası başka bir üretilen kolonla aynı"],
         ["Sağlamlık", "Kayma: kolonun eğitimdeki dağılımı ile öteki setlerdeki dağılımı arasındaki fark (PSI; hedefe bakılmaz). Yön: değer arttıkça risk artıyor mu. Yeni bilgi veren kolonda: kaç model ayarında değerli, rastgele ormanda ve yön kısıtıyla sonuç"],
         ["Değerlendirme", ""], ["Üret", "Kolon üretilecek mi"]]
            .forEach(([x, bas]) => { const h = elYap("th", "", x); if (bas) h.title = bas; tr.appendChild(h); });
        th.appendChild(tr); t.appendChild(th);
        const tb = document.createElement("tbody");
        Object.entries(kt.kodlar || {}).sort((a, b_) => kodAsama(a[0]) - kodAsama(b_[0]) || (b_[1].iv || 0) - (a[1].iv || 0)).forEach(([c, m]) => {
            const r = elYap("tr", "gl-kod-satir");
            let [sinif, metin] = degerlendir(m);
            /* Artış var ama kod önermiyor: aynı bilgiyi veren başka dönüşüm önerildi. */
            const kkS = (b.kod_karar || {})[c];
            if (kkS && !kkS.k && sinif === "gl-k-yeni") { sinif = "gl-k-ayni"; metin = "Başka dönüşümle aynı bilgi"; }
            const secili = (k.sec || []).includes(c);
            const satirlar = kolSatir(b.id, c);
            const toplam = satirlar ? satirlar.length : (m.kolon_sayisi || 0);
            const disarida = secili ? ((k.haric || {})[c] || []).length : 0;
            const anahtar = b.id + "|" + c;
            const acik = kolAcik[anahtar] !== undefined ? kolAcik[anahtar] : secili;
            const ad = elYap("td", "pf-kolon-ad gl-kod-ad");
            ad.append(elYap("span", "gl-kat-ok", acik ? "▾" : "▸"), elYap("span", "", " " + kodAdi(c) + (m.segment ? " (" + m.segment + ")" : "")));
            ad.title = "En iyi kolon: " + (m.kolon || "") + ". Tıklayın: kolonları " + (acik ? "gizle" : "göster") + ".";
            r.append(ad, elYap("td", "", secili ? ftBinlik(toplam - disarida) + " / " + ftBinlik(toplam) : ftBinlik(toplam)),
                     elYap("td", "", sayiYaz(m.iv, 3)), elYap("td", "", artisYaz(m.artis)),
                     elYap("td", "", sayiYaz(m.iliski, 2)), elYap("td", "", modelYaz(m.uyum, m.uyum_p)),
                     elYap("td", "", m.agac === null || m.agac === undefined ? (m.agac_yok === "tek_kaynak" ? "ölçülmez" : "-") : modelYaz(m.agac, m.agac_p)),
                     elYap("td", "gl-cok-satir", birlikteYaz(m.bir, m._b)),
                     elYap("td", (m.bir && m.bir.sk) ? "gl-s-engel" : "", (m.bir && m.bir.st)
                         ? (m.bir.sk ? ftBinlik(m.bir.sk) + " / " + ftBinlik(m.bir.st) + " sağlam değil" : "Sağlam") : "-"),
                     elYap("td", sinif, metin), elYap("td", secili ? "gl-k-evet" : "", secili ? "Seçili" : "Hayır"));
            /* (Yalnız listeyi çizmek yetmez: aynı tablo adım görünümündeki ayrıntıda da durur; orada satır açılmıyordu.) */
            r.onclick = () => { kolAcik[anahtar] = !acik; tumunuCiz(true, true); };
            tb.appendChild(r);
            if (!acik) return;
            if (!satirlar) {
                const br = elYap("tr", "gl-kolon-satir");
                const td = elYap("td", "gl-not", kolIstenen.has(anahtar) ? "Kolon ölçümleri yükleniyor." : "Kolon ölçümü yok.");
                td.colSpan = 11; br.appendChild(td); tb.appendChild(br);
                return;
            }
            /* Toplu seçim: bütün kolonlar ya da yalnız yeni bilgi taşıyanlar. */
            if (secili && !kilitli && satirlar.length > 1) {
                const ar = elYap("tr", "gl-kolon-satir gl-kolon-arac");
                const td = elYap("td", "");
                td.colSpan = 11;
                const degersiz = satirlar.filter(x => !x[5]).map(x => x[0]);
                const dugme = (metin_, baslik, uygula) => {
                    const bt = elYap("button", "dg-toplu-btn", metin_);
                    bt.type = "button"; bt.title = baslik;
                    bt.onclick = e => { e.stopPropagation(); if (kart.classList.contains("kilitli")) return; uygula(); tumunuCiz(); };
                    td.appendChild(bt);
                };
                dugme("Bütün kolonları üret", "Bu dönüşümün ürettiği " + ftBinlik(satirlar.length) + " kolonun hepsi üretilir.", () => { delete k.haric[c]; });
                if (degersiz.length && degersiz.length < satirlar.length)
                    dugme("Yalnız yeni bilgi taşıyanlar", ftBinlik(satirlar.length - degersiz.length) + " kolon üretilir, ölçüme göre yeni bilgi taşımayan "
                        + ftBinlik(degersiz.length) + " kolon dışarıda kalır.", () => { k.haric[c] = degersiz.slice(); });
                ar.appendChild(td); tb.appendChild(ar);
            }
            const hs = new Set((k.haric || {})[c] || []);
            satirlar.forEach(x => {
                const uret = secili && !hs.has(x[0]);
                const kr = elYap("tr", "gl-kolon-satir" + (secili && !uret ? " gl-kolon-disarida" : ""));
                const [ks, km] = kolonDegerlendir(x);
                const sec = elYap("td", "");
                const kutu = document.createElement("input");
                kutu.type = "checkbox";
                kutu.className = "gl-kolon-kutu";
                kutu.checked = uret;
                kutu.disabled = kilitli || !secili;
                kutu.title = !secili ? "Dönüşüm seçili değil; önce dönüşümü ekleyin." : uret ? "Üretilecek. Kaldırın: kolon dışarıda kalır." : "Dışarıda. İşaretleyin: kolon üretilir.";
                kutu.setAttribute("aria-label", x[0] + " kolonunu üret");
                kutu.onclick = e => e.stopPropagation();
                kutu.onchange = () => kolonDegistir(b, c, x[0], kutu.checked);
                sec.appendChild(kutu);
                kr.append(elYap("td", "gl-kolon-ad", x[0]), elYap("td", "", ""), elYap("td", "", sayiYaz(x[1], 3)),
                          elYap("td", "", artisYaz(x[2])), elYap("td", "", sayiYaz(x[3], 2)),
                          elYap("td", "", modelYaz(x[4], (x[6] || {}).dp)),
                          elYap("td", "", (x[6] || {}).ag !== null && (x[6] || {}).ag !== undefined ? modelYaz(x[6].ag, x[6].ap) : (x[6] || {}).at ? "birlikte" : "-"),
                          elYap("td", "gl-cok-satir", kolonBirlikteYaz(x[6] || {})),
                          elYap("td", ...kolonSaglamYaz(x[6] || {})),
                          elYap("td", ks, km), sec);
                tb.appendChild(kr);
            });
        });
        Object.entries(kt.olculmeyen || {}).forEach(([c, neden]) => {
            const r = document.createElement("tr");
            const td = elYap("td", "", "Ölçülmedi: " + neden);
            td.colSpan = 9;
            const secili = (k.sec || []).includes(c);
            r.append(elYap("td", "pf-kolon-ad", kodAdi(c)), td, elYap("td", secili ? "gl-k-evet" : "", secili ? "Seçili" : "Hayır"));
            tb.appendChild(r);
        });
        t.appendChild(tb);
        const ts = elYap("div", "gl-katki-sar");
        ts.appendChild(t);
        sar.appendChild(ts);
        if (!Object.keys(kt.kodlar || {}).length && !Object.keys(kt.olculmeyen || {}).length)
            sar.appendChild(elYap("div", "gl-not", "Bu grupta ölçülecek dönüşüm yok."));
        return sar;
    }

    const tipRozeti = b => {
        const r = elYap("span", "gl-tip gl-tip-" + b.tur, TUR_ADI[b.tur] || b.tur);
        r.title = TUR_ACIK[b.tur] || "";
        return r;
    };
    const birimSatiri = b => {
        const k = karar[b.id];
        const o = oneri[b.id] || {};
        const d = document.createElement("details");
        d.className = "gl-birim" + (farkli(b.id) ? " farkli" : "");
        d.open = GL_ACIK.has(b.id);
        d.addEventListener("toggle", () => {
            if (!d.open) { GL_ACIK.delete(b.id); return; }
            GL_ACIK.add(b.id);
            /* Birim açıldı: seçili olmayan dönüşümlerin kolon ölçümleri de istenir. */
            const kodlar = Object.keys((b.katki || {}).kodlar || {}).filter(c => !kolSatir(b.id, c));
            if (kodlar.length) kolonIste({ [b.id]: kodlar }, () => tumunuCiz(false, true));
        });
        const sm = document.createElement("summary");
        const ust = elYap("div", "gl-birim-ust");
        /* Birim tipi rozeti: tek kolon, pencere ailesi, kolon çifti ... */
        ust.appendChild(tipRozeti(b));
        ust.appendChild(elYap("span", "gl-birim-ad", b.ad));
        const tur = [b.tur === "aile" ? (b.kolonlar || []).length + " pencere"
                     : b.tur === "cift" ? (CIFT_ADI[b.cift] || "")
                     : b.tur === "grup" ? (b.kolonlar || []).length + " kolon" : "",
                     b.tip === "kategorik" ? "kategorik" : "",
                     b.bulan === "model" ? "ağaç modeli bu ikisini birlikte kullandı"
                     : b.bulan && b.bulan !== "kod" ? "grubu " + (b.bulan === "sohbet" ? "sohbet" : "dil modeli") + " buldu" : ""]
            .filter(Boolean).join(", ");
        if (tur) ust.appendChild(elYap("span", "gl-tur", tur));
        if (farkli(b.id)) ust.appendChild(elYap("span", "gl-fark", "Öneriden farklı"));
        const sayi = kolonSayisi(b, k.sec, k.haric);
        const mmSayi = mumkunGor(b).length;
        const sy = elYap("span", "gl-sayi", ftBinlik((k.sec || []).length) + " seçili · " + ftBinlik(mmSayi) + " uygulanabilir"
            + (sayi ? " · " + ftBinlik(sayi) + " kolon" : ""));
        sy.title = "Seçili dönüşüm sayısı, bu grupta uygulanabilen dönüşüm sayısı ve üretilecek kolon sayısı. "
            + "Uygulanabilen sayı gruba göre değişir: grup tipi (tek kolon, pencere ailesi, kolon çifti), negatif değer, "
            + "farklı değer sayısı, sıfırın payı, pencere sayısı ve ölçünün toplanabilir olması belirler. "
            + "Uygulanamayanlar ve nedenleri grubu açınca en altta yazar.";
        ust.appendChild(sy);
        sm.appendChild(ust);
        /* Çipler tıklanır: yeşil (seçili) tıklanınca kaldırılır; önerilip
           kaldırılan üstü çizili kalır, tıklanınca geri eklenir. */
        const cipler = elYap("div", "gl-cipler");
        const gorunen = Array.from(new Set((o.sec || []).filter(c => mumkunGor(b).includes(c)).concat(k.sec || [])))
            .sort((a, b_) => kodAsama(a) - kodAsama(b_));
        gorunen.forEach(c => {
            const secili = (k.sec || []).includes(c);
            const onerili = (o.sec || []).includes(c);
            const hn = secili ? ((k.haric || {})[c] || []).length : 0;
            const cp = elYap("button", "gl-cip gl-cip-tik" + (secili ? " secili" : " gl-cip-kaldirildi")
                + (secili && !onerili ? " gl-cip-eklendi" : ""),
                kodAdi(c) + paramMetni(c, secili ? k.param : o.param)
                + (hn ? " (" + ftBinlik(Math.max(0, kodKolonSayisi(b, c) - hn)) + " / " + ftBinlik(kodKolonSayisi(b, c)) + " kolon)" : ""));
            cp.type = "button";
            cp.disabled = kilitli;
            cp.title = (secili ? (onerili ? "Önerildi ve seçili." : "Sizin eklediğiniz.") + " Tıklayın: kaldır."
                : "Önerildi, kaldırdınız. Tıklayın: geri ekle.") + " " + (ASAMA_ADI[kodAsama(c)] || "");
            cp.setAttribute("data-asama", String(kodAsama(c)));
            cp.onclick = e => {
                e.preventDefault(); e.stopPropagation();
                if (kart.classList.contains("kilitli")) return;
                if (secili) kodCikar(b, c);
                else {
                    kodEkle(b, c);
                    if ((o.param || {})[c]) k.param[c] = JSON.parse(JSON.stringify(o.param[c]));
                }
                tumunuCiz();
            };
            cipler.appendChild(cp);
        });
        if (!gorunen.length) cipler.appendChild(elYap("span", "gl-cip-yok",
            o.secilmeyen || o.gerekce || "Dönüşüm seçilmedi"));
        sm.appendChild(cipler);
        d.appendChild(sm);
        const ic = elYap("div", "gl-birim-ic");
        const satir = (et, deger) => {
            if (!deger) return;
            const r = elYap("div", "gl-satir");
            r.append(elYap("span", "gl-satir-ad", et), elYap("span", "", deger));
            ic.appendChild(r);
        };
        satir("Kolonlar", (b.kolonlar || []).length > 12 ? b.kolonlar.slice(0, 12).join(", ") + " ve "
              + ftBinlik(b.kolonlar.length - 12) + " kolon daha" : (b.kolonlar || []).join(", "));
        if (b.gunler) satir("Pencereler", b.gunler.map(g => g + " gün").join(", "));
        satir("Açıklama", b.aciklama);
        satir("Sayılar", b.ozet);
        /* Uygulanabilen sayının neden birime göre değiştiği. */
        const topD = (alan.katalog || []).length, uymayan = Object.keys(b.imkansiz || {}).length;
        const baska = Math.max(0, topD - mmSayi - uymayan);
        satir("Uygulanabilen", ftBinlik(topD) + " dönüşümden " + ftBinlik(mmSayi) + " tanesi bu birimde uygulanabilir. "
            + (uymayan ? ftBinlik(uymayan) + " tanesi bu grubun verisine uymuyor (nedenleri en altta). " : "")
            + (baska ? ftBinlik(baska) + " tanesi başka grup tiplerine aittir." : ""));
        satir("Önerilen", (o.sec || []).map(c => kodAdi(c) + (((o.haric || {})[c] || []).length
            ? " (" + ftBinlik(o.haric[c].length) + " kolon dışarıda)" : "")).join(", ") || "Dönüşüm yok");
        if ((k.sec || []).length) {
            const sd = elYap("div", "gl-secili-acik");
            (k.sec || []).forEach(c => {
                const r = elYap("div", "gl-secili-satir");
                r.append(elYap("span", "gl-cip secili", kodAdi(c)), elYap("span", "", (katalog[c] || {}).ne_yapar || ""));
                sd.appendChild(r);
            });
            ic.appendChild(elYap("div", "gl-alt-baslik", "Seçili dönüşümler ne yapar"));
            ic.appendChild(sd);
        }
        /* Gerekçe: dil modelinin sayılı gerekçesi; sayısız (genel) cümleler
           gösterilmez, yerine kodun ölçümü yazar. */
        if (!o.sayisiz && (o.g1 || o.g2 || o.g3)) {
            if (o.g1) satir(ASAMA_KISA[1], ASAMA_ADI[1].replace(/^1\. /, "") + ": " + tireSade(o.g1));
            if (o.g2) satir(ASAMA_KISA[2], ASAMA_ADI[2].replace(/^2\. /, "") + ": " + tireSade(o.g2));
            if (o.g3) satir(ASAMA_KISA[3], ASAMA_ADI[3].replace(/^3\. /, "") + ": " + tireSade(o.g3));
        } else if (!o.sayisiz && o.gerekce && o.gerekce !== o.olcum) satir("Neden", tireSade(o.gerekce));
        if ((o.elenen || []).length) satir("Kod ayıkladı", o.elenen.map(e => kodAdi(e.kod) + ": " + e.neden).join(" "));
        if ((o.kod_ekledi || []).length) satir("Kod ekledi", o.kod_ekledi.map(e => kodAdi(e.kod) + ": " + e.neden).join(" "));
        if (o.olcum) satir(o.sayisiz || !(o.g1 || o.g2 || o.g3 || o.gerekce) ? "Neden" : "Ölçüm", tireSade(o.olcum));
        if (!o.sayisiz && o.secilmeyen && o.secilmeyen !== o.olcum_secilmeyen) satir("Seçilmeyenler", tireSade(o.secilmeyen));
        /* Seçilmeyenlerin ölçümü aşağıdaki tabloda; tabloyu yoksa metin. */
        if (o.olcum_secilmeyen && !b.katki) satir(o.sayisiz || !o.secilmeyen ? "Seçilmeyenler" : "Seçilmeyen ölçüm", tireSade(o.olcum_secilmeyen));
        if (b.katki) ic.appendChild(katkiTablosu(b, k));
        satir("", kaynakMetni(o));
        /* Seçilebilen dönüşümler: gruplu, tıklanınca ekle / çıkar */
        const gruplar = {};
        mumkunGor(b).slice().sort((a, b_) => kodAsama(a) - kodAsama(b_))
            .forEach(c => { const g = ASAMA_KISA[kodAsama(c)] || ""; (gruplar[g] = gruplar[g] || []).push(c); });
        const sec = elYap("div", "gl-secim");
        sec.appendChild(elYap("div", "gl-alt-baslik", "Uygulanabilen dönüşümler (tıklayın)"));
        Object.entries(gruplar).forEach(([g, kodlar]) => {
            const r = elYap("div", "gl-secim-grup");
            r.appendChild(elYap("span", "gl-secim-grup-ad", g));
            kodlar.forEach(c => {
                const btn = elYap("button", "gl-cip gl-cip-btn" + ((k.sec || []).includes(c) ? " secili" : ""), kodAdi(c));
                btn.type = "button";
                btn.title = ((katalog[c] || {}).ne_yapar || "") + ((katalog[c] || {}).ornek ? " Örnek: " + katalog[c].ornek : "");
                btn.disabled = kilitli;
                btn.onclick = () => {
                    if (kart.classList.contains("kilitli")) return;
                    const i = k.sec.indexOf(c);
                    if (i >= 0) kodCikar(b, c);
                    else {
                        /* Eşik, kova ve segment parametreyle eklenir (aşağıdaki satır). */
                        if (PARAMLI.includes(c)) {
                            const p = paramOku[c] && paramOku[c]();
                            if (!p) { if (paramOdak[c]) paramOdak[c](); return; }
                            k.param[c] = p;
                        }
                        kodEkle(b, c);
                    }
                    tumunuCiz();
                };
                r.appendChild(btn);
            });
            sec.appendChild(r);
        });
        ic.appendChild(sec);
        /* Parametreli dönüşümler: eşik değeri ve yönü, segment kolonu. */
        const paramOku = {}, paramOdak = {};
        if (mumkunGor(b).includes("esik") && !kilitli) {
            const r = elYap("div", "gl-param");
            r.appendChild(elYap("span", "gl-secim-grup-ad", "Eşik bayrağı"));
            const yon = document.createElement("select");
            yon.className = "gl-param-sec";
            [[">=", "değer ≥ eşik ise 1"], ["<=", "değer ≤ eşik ise 1"]].forEach(([v, t]) => {
                const op = document.createElement("option"); op.value = v; op.textContent = t; yon.appendChild(op);
            });
            const gi = document.createElement("input");
            gi.type = "text";
            gi.inputMode = "decimal";
            gi.className = "gl-param-giris";
            gi.placeholder = "Eşik (ör. 30)";
            const mevcut = (k.param || {}).esik;
            if (mevcut) { gi.value = String(mevcut.esik).replace(".", ","); yon.value = mevcut.yon || ">="; }
            paramOku.esik = () => {
                const v = pfEsikSayi(gi.value);
                return isFinite(v) ? { esik: v, yon: yon.value } : null;
            };
            paramOdak.esik = () => gi.focus();
            const gb_ = elYap("button", "dg-toplu-btn", (k.sec || []).includes("esik") ? "Güncelle" : "Ekle");
            gb_.type = "button";
            gb_.onclick = () => {
                const p = paramOku.esik();
                if (!p) { gi.focus(); return; }
                k.param.esik = p;
                if (!k.sec.includes("esik")) k.sec.push("esik");
                tumunuCiz();
            };
            r.append(yon, gi, gb_);
            ic.appendChild(r);
        }
        if (mumkunGor(b).includes("kova") && !kilitli) {
            const r = elYap("div", "gl-param");
            r.appendChild(elYap("span", "gl-secim-grup-ad", "Kova sınırları"));
            const gi = document.createElement("input");
            gi.type = "text";
            gi.className = "gl-param-giris gl-param-uzun";
            gi.placeholder = "Ör. 1; 30; 60; 90";
            if ((k.param.kova || {}).sinirlar) gi.value = k.param.kova.sinirlar.map(v => String(v).replace(".", ",")).join("; ");
            paramOku.kova = () => {
                const v = gi.value.split(";").map(x => pfEsikSayi(x)).filter(x => isFinite(x));
                return v.length ? { sinirlar: Array.from(new Set(v)).sort((a, b_) => a - b_) } : null;
            };
            paramOdak.kova = () => gi.focus();
            const gb_ = elYap("button", "dg-toplu-btn", (k.sec || []).includes("kova") ? "Güncelle" : "Ekle");
            gb_.type = "button";
            gb_.onclick = () => {
                const p = paramOku.kova();
                if (!p) { gi.focus(); return; }
                k.param.kova = p;
                if (!k.sec.includes("kova")) k.sec.push("kova");
                tumunuCiz();
            };
            r.append(gi, gb_);
            ic.appendChild(r);
        }
        ["segment", "grup_oran"].filter(c => mumkunGor(b).includes(c) && !kilitli).forEach(c => {
            const r = elYap("div", "gl-param");
            r.appendChild(elYap("span", "gl-secim-grup-ad", c === "segment" ? "Segment kolonu" : "Medyan segmenti"));
            const ss = document.createElement("select");
            ss.className = "gl-param-sec";
            (alan.segmentler || []).forEach(v => {
                const op = document.createElement("option"); op.value = v; op.textContent = v; ss.appendChild(op);
            });
            if ((k.param[c] || {}).segment) ss.value = k.param[c].segment;
            paramOku[c] = () => ss.value ? { segment: ss.value } : null;
            paramOdak[c] = () => ss.focus();
            const gb_ = elYap("button", "dg-toplu-btn", (k.sec || []).includes(c) ? "Güncelle" : "Ekle");
            gb_.type = "button";
            gb_.onclick = () => {
                k.param[c] = paramOku[c]();
                if (!k.param[c]) { ss.focus(); return; }
                if (!k.sec.includes(c)) k.sec.push(c);
                tumunuCiz();
            };
            r.append(ss, gb_);
            ic.appendChild(r);
        });
        const imk = Object.entries(b.imkansiz || {});
        /* Ağaç modelinde gereksiz olanlar tek satırda, ortak nedeniyle. */
        const agacta = (b.mumkun || []).filter(gereksiz);
        if (agacta.length) imk.push([null, (alan.agac_nedeni || "Ağaç modelinde gereksiz."), agacta]);
        if (imk.length) {
            const u = elYap("div", "gl-secim");
            u.appendChild(elYap("div", "gl-alt-baslik", "Uygulanamayan dönüşümler"));
            imk.forEach(([c, neden, liste]) => {
                const r = elYap("div", "gl-imkansiz");
                if (liste) {
                    const cl = elYap("span", "gl-cipler");
                    liste.forEach(x => cl.appendChild(elYap("span", "gl-cip pasif", kodAdi(x))));
                    const ic_ = elYap("div", "gl-imkansiz-grup");
                    ic_.append(cl, elYap("span", "", neden));
                    r.appendChild(ic_);
                } else r.append(elYap("span", "gl-cip pasif", kodAdi(c)), elYap("span", "", neden));
                u.appendChild(r);
            });
            ic.appendChild(u);
        }
        d.appendChild(ic);
        return d;
    };

    function listeCiz() {
        if (dgSenk) dgSenk();
        liste.textContent = "";
        const seciliD = birimler.reduce((t, b) => t + (karar[b.id].sec || []).length, 0);
        const disSayi = (alan.girmeyen || []).reduce((t, g) => t + (g.kolonlar || []).length, 0);
        sekmeSayi.birim.textContent = ftBinlik(birimler.length);
        sekmeSayi.plan.textContent = ftBinlik(planGor === "kolon"
            ? birimler.reduce((t, b) => t + kolonSayisi(b, karar[b.id].sec, karar[b.id].haric), 0) : seciliD);
        sekmeSayi.dis.textContent = ftBinlik(disSayi);
        sekmeSayi.kat.textContent = ftBinlik((alan.katalog || []).length);
        sekmeDugme.birim.title = "Kolon grubu: tek kolon, pencere ailesi, kolon çifti, alt kırılım grubu ya da satır düzeyi. Sayı: bütün gruplar.";
        sekmeDugme.plan.title = "Hangi kolon hangi gruptan hangi dönüşümle üretilecek. Sayı: kolon bazında görünümde üretilecek kolon, "
            + "dönüşüm bazında görünümde seçili (grup, dönüşüm) satırı.";
        sekmeDugme.dis.title = "Kural tabanlı üretime hiç girmeyen kaynak kolonlar ve nedeni. Sayı: kolon.";
        sekmeDugme.kat.title = "Dönüşümlerin ne yaptığı, örneği ve bu veride kaç grupta uygulanabildiği. Sayı: dönüşüm.";
        SEKMELER.forEach(([ad]) => {
            sekmeDugme[ad].classList.toggle("secili", ad === aktif);
            sekmeDugme[ad].setAttribute("aria-selected", ad === aktif ? "true" : "false");
        });
        const suzgecli = aktif === "birim" || aktif === "plan";
        suzgec.hidden = !suzgecli;
        altArac.hidden = aktif === "kat";
        geriBtn.hidden = kilitli || !suzgecli;
        if (suzgecli) suzgecCiz();
        if (aktif === "plan") { planCiz(); return; }
        if (aktif === "kat") { liste.appendChild(aciklamaKutu); return; }
        if (aktif === "dis") {
            sekmeNot.textContent = "Bu kolonlar kural tabanlı üretime hiç girmez; neden kod tarafından belirlenir.";
            (alan.girmeyen || []).forEach(g => {
                const d = document.createElement("details");
                d.className = "gl-birim";
                const sm = document.createElement("summary");
                const ust = elYap("div", "gl-birim-ust");
                ust.append(elYap("span", "gl-birim-ad", g.neden), elYap("span", "gl-sayi", ftBinlik((g.kolonlar || []).length) + " kolon"));
                sm.appendChild(ust);
                d.appendChild(sm);
                d.appendChild(elYap("div", "gl-birim-ic gl-kolon-liste", (g.kolonlar || []).join(", ")));
                liste.appendChild(d);
            });
            if (!(alan.girmeyen || []).length) liste.appendChild(elYap("div", "gl-not", "Yok"));
            return;
        }
        const gosterilen = birimler.filter(b => birimEsler(b));
        const kol = gosterilen.reduce((t, b) => t + kolonSayisi(b, karar[b.id].sec, karar[b.id].haric), 0);
        sekmeNot.textContent = "Gösterilen: " + ftBinlik(gosterilen.length) + " grup, " + ftBinlik(kol) + " yeni kolon. "
            + "Yeşil dönüşüme tıklayınca kaldırılır, üstü çizili olana tıklayınca geri eklenir. Grubu açınca gerekçe, her kolonun ölçümü, "
            + "kolon seçimi ve seçilebilen öbür dönüşümler görünür.";
        /* Çok birimde tarayıcı yorulmasın: ilk dilim çizilir, kalanı istenince. */
        const DILIM = 300;
        const ciz = bas => {
            gosterilen.slice(bas, bas + DILIM).forEach(b => liste.appendChild(birimSatiri(b)));
            if (gosterilen.length > bas + DILIM) {
                const db = elYap("button", "dg-toplu-btn gl-daha", "Sonraki " + ftBinlik(Math.min(DILIM, gosterilen.length - bas - DILIM))
                    + " grubu göster (" + ftBinlik(gosterilen.length - bas - DILIM) + " grup kaldı)");
                db.type = "button";
                db.onclick = () => { db.remove(); ciz(bas + DILIM); };
                liste.appendChild(db);
            }
        };
        ciz(0);
        if (!gosterilen.length) liste.appendChild(elYap("div", "gl-not", "Süzgeçle eşleşen grup yok."));
    }

    /* ---- Üretim Planı: her (birim, dönüşüm) bir satır. Birim tipi, dönüşüm,
       üretilecek kolon sayısı, durum, kim önerdi, ölçüm ve gerekçe. Sıra:
       ölçülen IV artışı yüksek olan üstte. Satırdan çıkarılır ya da geri
       eklenir. Süzgeç çubuğu aynen geçerlidir. ---- */
    function planKolonCiz() {
        const satirlar = planKolonlari();
        const say = { secili: 0, eklenen: 0, cikan: 0, disarida: 0 };
        let kol = 0;
        satirlar.forEach(x => { say[x.durum]++; if (x.durum === "secili" || x.durum === "eklenen") kol += x.n; });
        sekmeNot.textContent = "Her satır bir kolon; yeni bilgi taşıyanlar ve IV artışı yüksek olanlar üstte. Gösterilen: "
            + ftBinlik(satirlar.length) + " satır, " + ftBinlik(kol) + " kolon üretilecek; " + ftBinlik(say.eklenen)
            + " satırı siz eklediniz, " + ftBinlik(say.cikan) + " satırı siz çıkardınız, " + ftBinlik(say.disarida)
            + " satır ölçüme göre dışarıda.";
        const sar = elYap("div", "gl-ozet-sar");
        const t = elYap("table", "dg-tablo gl-ozet gl-plan gl-plan-kolon");
        const cg = document.createElement("colgroup");
        (kilitli ? [11, 14, 13, 23, 6, 7, 7, 10, 9] : [11, 14, 12, 20, 5, 7, 7, 10, 8, 6]).forEach(w => {
            const col = document.createElement("col"); col.style.width = w + "%"; cg.appendChild(col);
        });
        t.appendChild(cg);
        const th = document.createElement("thead"), tr = document.createElement("tr");
        [["Grup Tipi", ""], ["Kolon Grubu", ""], ["Dönüşüm", ""], ["Kolon", "Üretilecek kolonun adı"], ["IV", "Kolonun kendi IV'si (eğitim satırları)"],
         ["Kaynağa Göre", "Kolonun IV'si eksi kaynak kolonların en iyi IV'si"], ["Doğrusal Uyum", "Kaynak kolonla birlikte doğrusal modelin C-value artışı"],
         ["Değerlendirme", ""], ["Durum", "Üretilecek mi ve kimin kararı"]]
            .concat(kilitli ? [] : [["İşlem", ""]]).forEach(([x, bas]) => { const h = elYap("th", "", x); if (bas) h.title = bas; tr.appendChild(h); });
        th.appendChild(tr); t.appendChild(th);
        const tb = document.createElement("tbody");
        const DUR = { secili: "Üretilecek", eklenen: "Eklendi", cikan: "Çıkarıldı", disarida: "Dışarıda" };
        const KIM = x => x.durum === "secili" ? x.oneren : x.durum === "eklenen" ? "Siz eklediniz"
            : x.durum === "cikan" ? "Siz çıkardınız" : "Ölçüme göre";
        const sira = x => x.r ? [x.r[5] ? 1 : 0, x.r[2] !== null && x.r[2] !== undefined ? x.r[2] : (x.r[1] !== null && x.r[1] !== undefined ? x.r[1] - 10 : -99),
                                 x.r[4] !== null && x.r[4] !== undefined ? x.r[4] : -99] : [-1, -99, -99];
        satirlar.sort((x, y) => {
            const a = sira(x), b_ = sira(y);
            return b_[0] - a[0] || b_[1] - a[1] || b_[2] - a[2] || x.b.ad.localeCompare(y.b.ad) || kodAsama(x.c) - kodAsama(y.c);
        }).slice(0, 2000).forEach(x => {
            const uret = x.durum === "secili" || x.durum === "eklenen";
            const r = elYap("tr", uret ? "" : "gl-kolon-disarida");
            const tipTd = elYap("td", "");
            tipTd.appendChild(tipRozeti(x.b));
            const birimTd = elYap("td", "pf-kolon-ad", x.b.ad);
            birimTd.title = (x.b.kolonlar || []).slice(0, 30).join(", ");
            const donTd = elYap("td", "", kodAdi(x.c) + paramMetni(x.c, x.kodDurum === "cikan" ? (oneri[x.b.id] || {}).param : karar[x.b.id].param));
            if (x.ger) donTd.title = tireSade(x.ger);
            const [ks, km] = x.r ? kolonDegerlendir(x.r) : ["", "Ölçülmedi"];
            const durTd = elYap("td", "");
            durTd.append(elYap("div", x.durum === "cikan" ? "gl-uyari" : x.durum === "eklenen" ? "gl-k-evet" : x.durum === "disarida" ? "gl-k-ayni" : "", DUR[x.durum]),
                         elYap("div", "gl-k-alt", KIM(x)));
            r.append(tipTd, birimTd, donTd,
                     elYap("td", "gl-kolon-ad", x.r ? x.r[0] : ftBinlik(x.n) + " kolon (ölçülmedi)"),
                     elYap("td", "", x.r ? sayiYaz(x.r[1], 3) : "-"), elYap("td", "", x.r ? artisYaz(x.r[2]) : "-"),
                     elYap("td", "", x.r && x.r[4] !== null && x.r[4] !== undefined ? artisYaz(x.r[4]) : "-"),
                     elYap("td", ks, km), durTd);
            if (!kilitli) {
                const td = elYap("td", "");
                const ib = elYap("button", "dg-toplu-btn", uret ? "Çıkar" : "Ekle");
                ib.type = "button";
                ib.title = uret ? "Bu kolon üretilmez." : "Bu kolon üretilir.";
                ib.onclick = () => {
                    if (kart.classList.contains("kilitli")) return;
                    if (x.r) { kolonDegistir(x.b, x.c, x.r[0], !uret); return; }
                    if (uret) kodCikar(x.b, x.c);
                    else {
                        kodEkle(x.b, x.c);
                        const op = ((oneri[x.b.id] || {}).param || {})[x.c];
                        if (op) karar[x.b.id].param[x.c] = kopya(op);
                    }
                    tumunuCiz();
                };
                td.appendChild(ib);
                r.appendChild(td);
            }
            tb.appendChild(r);
        });
        t.appendChild(tb);
        sar.appendChild(t);
        liste.appendChild(sar);
        if (satirlar.length > 2000) liste.appendChild(elYap("div", "gl-not", "İlk 2.000 satır gösteriliyor; aramayla ya da süzgeçle daraltın."));
        if (!satirlar.length) liste.appendChild(elYap("div", "gl-not", "Süzgeçle eşleşen satır yok."));
    }

    function planCiz() {
        if (planGor === "kolon") { planKolonCiz(); return; }
        const satirlar = planSatirlari();
        const say = { secili: 0, cikan: 0, eklenen: 0 };
        let kol = 0;
        satirlar.forEach(x => {
            say[x.durum] = (say[x.durum] || 0) + 1;
            if (x.durum !== "cikan") kol += kolonSayisi(x.b, [x.c], karar[x.b.id].haric);
        });
        sekmeNot.textContent = "Her satır bir grupta üretilecek bir dönüşüm; IV artışı yüksek olan üstte. Gösterilen: "
            + ftBinlik(satirlar.length) + " satır, " + ftBinlik(kol) + " yeni kolon; " + ftBinlik(say.secili)
            + " önerildi ve seçili, " + ftBinlik(say.eklenen) + " sonradan eklendi, " + ftBinlik(say.cikan) + " önerildi ama çıkarıldı.";
        const sar = elYap("div", "gl-ozet-sar");
        const t = elYap("table", "dg-tablo gl-ozet gl-plan");
        const cg = document.createElement("colgroup");
        (kilitli ? [11, 18, 17, 6, 9, 10, 12, 17] : [11, 16, 16, 6, 8, 9, 11, 14, 9]).forEach(w => {
            const col = document.createElement("col"); col.style.width = w + "%"; cg.appendChild(col);
        });
        t.appendChild(cg);
        const th = document.createElement("thead"), tr = document.createElement("tr");
        [["Grup Tipi", ""], ["Kolon Grubu", ""], ["Dönüşüm", ""], ["Kolon", "Bu dönüşümün bu grupta üreteceği kolon sayısı (dışarıda bırakılanlar düşülür)"], ["Durum", ""],
         ["Öneren", ""], ["Ölçüm", "Dönüşümün en iyi kolonunun IV'si ve kaynak kolonlara göre artışı (eğitim satırları)"], ["Gerekçe", ""]]
            .concat(kilitli ? [] : [["İşlem", ""]]).forEach(([x, bas]) => { const h = elYap("th", "", x); if (bas) h.title = bas; tr.appendChild(h); });
        th.appendChild(tr); t.appendChild(th);
        const tb = document.createElement("tbody");
        const DUR = { secili: "Seçili", cikan: "Çıkarıldı", eklenen: "Eklendi" };
        const artis = x => (x.m && x.m.artis !== null && x.m.artis !== undefined) ? x.m.artis : (x.m && x.m.iv !== null && x.m.iv !== undefined ? x.m.iv - 10 : -99);
        satirlar.sort((x, y) => artis(y) - artis(x) || x.b.ad.localeCompare(y.b.ad) || kodAsama(x.c) - kodAsama(y.c)).slice(0, 2000).forEach(x => {
            const r = document.createElement("tr");
            const olc = x.m ? ("IV " + sayiYaz(x.m.iv, 3) + (x.m.artis !== null && x.m.artis !== undefined
                ? ", " + (x.m.artis >= 0 ? "+" : "eksi ") + sayiYaz(Math.abs(x.m.artis), 3) : "")
                + (uyumVar(x.m) ? ", doğrusal uyum " + artisYaz(x.m.uyum) : "")) : "-";
            const ger = x.ger || (x.m ? "Ölçüme göre " + (degerlendir(x.m)[1] || "").toLowerCase() + "." : "");
            const tipTd = elYap("td", "");
            tipTd.appendChild(tipRozeti(x.b));
            const birimTd = elYap("td", "pf-kolon-ad", x.b.ad);
            birimTd.title = (x.b.kolonlar || []).slice(0, 30).join(", ");
            const kolHn = x.durum === "cikan" ? 0 : ((karar[x.b.id].haric || {})[x.c] || []).length;
            const kolTd = elYap("td", "", kolHn ? ftBinlik(Math.max(0, kodKolonSayisi(x.b, x.c) - kolHn)) + " / " + ftBinlik(kodKolonSayisi(x.b, x.c))
                : ftBinlik(kodKolonSayisi(x.b, x.c)));
            if (x.m && x.m.kolon) kolTd.title = "En iyi kolon: " + x.m.kolon;
            r.append(tipTd, birimTd, elYap("td", "", kodAdi(x.c) + paramMetni(x.c, x.durum === "cikan" ? (oneri[x.b.id] || {}).param : karar[x.b.id].param)), kolTd,
                     elYap("td", x.durum === "cikan" ? "gl-uyari" : x.durum === "eklenen" ? "gl-k-evet" : "", DUR[x.durum]),
                     elYap("td", "", x.oneren), elYap("td", "", olc), elYap("td", "gl-ozet-neden", tireSade(ger)));
            if (!kilitli) {
                const td = elYap("td", "");
                const ib = elYap("button", "dg-toplu-btn", x.durum === "cikan" ? "Geri Ekle" : "Çıkar");
                ib.type = "button";
                ib.onclick = () => {
                    if (kart.classList.contains("kilitli")) return;
                    const k = karar[x.b.id], o = oneri[x.b.id] || {};
                    if (x.durum === "cikan") {
                        kodEkle(x.b, x.c);
                        if ((o.param || {})[x.c]) k.param[x.c] = JSON.parse(JSON.stringify(o.param[x.c]));
                    } else kodCikar(x.b, x.c);
                    tumunuCiz();
                };
                td.appendChild(ib);
                r.appendChild(td);
            }
            tb.appendChild(r);
        });
        t.appendChild(tb);
        sar.appendChild(t);
        liste.appendChild(sar);
        if (satirlar.length > 2000) liste.appendChild(elYap("div", "gl-not", "İlk 2.000 satır gösteriliyor; aramayla ya da süzgeçle daraltın."));
        if (!satirlar.length) liste.appendChild(elYap("div", "gl-not", "Süzgeçle eşleşen satır yok."));
    }

    /* ---- SAĞ: sohbet ---- */
    /* Başlık ve sohbeti temizleme: konuşma (sunucudaki geçmiş dahil) silinir,
       dil modeli önceki mesajları bağlam olarak görmez. Plan ve kararlar değişmez. */
    const sagBas = elYap("div", "gl-sag-baslik");
    sagBas.appendChild(elYap("span", "", "Plan Üzerine Sohbet"));
    const temizBtn = elYap("button", "gl-sohbet-temizle", "⟳ Yeni Sohbet");
    temizBtn.type = "button";
    temizBtn.title = "Ekrandaki mesajları siler. Konuşmaların kısa özeti (hafıza) çalışmanın klasöründe kalır; dil modeli önceki isteklerinizi oradan hatırlar. Kararlar değişmez.";
    temizBtn.onclick = () => {
        if (kart.classList.contains("kilitli") || temizBtn.disabled) return;
        temizBtn.disabled = true;
        fetch(getWebAppBackendUrl("geleneksel_sohbet_temizle"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID })
        }).then(r => r.json()).then(j => {
            if (!j.tamam) { bekle.textContent = j.hata || "Sohbet temizlenemedi."; return; }
            mesajlar.textContent = "";
            mesajlar.appendChild(elYap("div", "gl-not gl-bos", "Henüz mesaj yok."));
            bekle.textContent = "";
        }).catch(() => { bekle.textContent = "Sohbet temizlenemedi."; })
          .finally(() => { temizBtn.disabled = false; });
    };
    /* Hafızayı da sil: iki adımlı (ilk tıklamada onay istenir). */
    const hafizaBtn = elYap("button", "gl-sohbet-temizle", "Hafızayı Sil");
    hafizaBtn.type = "button";
    hafizaBtn.title = "Ekrandaki mesajları ve klasördeki konuşma özetini (hafızayı) siler. Dil modeli önceki konuşmaları hatırlamaz. Kararlarınız değişmez.";
    let hafizaOnay = null;
    hafizaBtn.onclick = () => {
        if (kart.classList.contains("kilitli") || hafizaBtn.disabled) return;
        if (!hafizaOnay) {
            hafizaBtn.textContent = "Silmeyi Onayla";
            hafizaBtn.classList.add("gl-sohbet-onay");
            hafizaOnay = setTimeout(() => { hafizaOnay = null; hafizaBtn.textContent = "Hafızayı Sil"; hafizaBtn.classList.remove("gl-sohbet-onay"); }, 5000);
            return;
        }
        clearTimeout(hafizaOnay); hafizaOnay = null;
        hafizaBtn.disabled = true;
        fetch(getWebAppBackendUrl("geleneksel_sohbet_temizle"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID, hafiza: true })
        }).then(r => r.json()).then(j => {
            if (!j.tamam) { bekle.textContent = j.hata || "Hafıza silinemedi."; return; }
            mesajlar.textContent = "";
            mesajlar.appendChild(elYap("div", "gl-not gl-bos", "Hafıza ve mesajlar silindi."));
            bekle.textContent = "";
            sonBekleyen = null; sonUygula = null;
        }).catch(() => { bekle.textContent = "Hafıza silinemedi."; })
          .finally(() => { hafizaBtn.disabled = false; hafizaBtn.textContent = "Hafızayı Sil"; hafizaBtn.classList.remove("gl-sohbet-onay"); });
    };
    if (!kilitli) {
        const dg = elYap("div", "gl-sag-dugmeler");
        dg.append(temizBtn, hafizaBtn);
        sagBas.appendChild(dg);
    }
    sag.appendChild(sagBas);
    sag.appendChild(elYap("div", "gl-not gl-sag-not", "Soru sorun ya da değişiklik isteyin: «eğim nedir», «gecikme "
        + "kolonlarına 30 gün eşik bayrağı ekle», «neden yaşta kare alma önerildi». Önerdiği değişiklikleri Uygula ile kararlara aktarırsınız."));
    const mesajlar = elYap("div", "gl-mesajlar");
    sag.appendChild(mesajlar);
    const birimAdi = {};
    birimler.forEach(b => { birimAdi[b.id] = b.ad; });
    const birimHarita = {};
    birimler.forEach(b => { birimHarita[b.id] = b; });
    /* Öneri uygulanırken de birimde bu model türünde seçilebilen kodlar alınır. */
    const degisiklikUygula = d => {
        /* Toplu değişiklik: kapsamdaki bütün birimlere aynı ekle / çıkar. */
        if (d.toplu) { (d.ids || []).forEach(id => degisiklikUygula(Object.assign({}, d, { toplu: false, id: id }))); return; }
        const k = karar[d.id];
        if (!k || !birimHarita[d.id]) return;
        const mm = new Set(mumkunGor(birimHarita[d.id]));
        (d.cikar || []).forEach(c => kodCikar(birimHarita[d.id], c));
        (d.ekle || []).filter(c => mm.has(c)).forEach(c => {
            if (!karar[d.id].sec.includes(c)) kodEkle(birimHarita[d.id], c);
            if ((d.param || {})[c]) karar[d.id].param[c] = d.param[c];
        });
    };
    let sonBekleyen = null, sonUygula = null;
    const mesajEkle = (m) => {
        /* Platformun sohbet balonları: bot solda kırmızı şeritli, kullanıcı sağda. */
        const sat = elYap("div", "satir gl-mesaj " + (m.rol === "kullanici" ? "kullanici" : "bot"));
        const kut = elYap("div", "balon gl-balon");
        sat.appendChild(kut);
        kut.appendChild(elYap("div", "gl-mesaj-metin", m.metin
            || (m.rol === "kullanici" ? "" : "Dil modeli bu mesaja cevap üretmedi.")));
        const deg = m.degisiklikler || [];
        if (deg.length) {
            const dl = elYap("div", "gl-oneriler");
            const durumlar = deg.map(() => "bekliyor");
            const satirlar = deg.map((d, i) => {
                const r = elYap("div", "gl-oneri");
                const t = [];
                if ((d.ekle || []).length) t.push("ekle: " + d.ekle.map(c => kodAdi(c) + paramMetni(c, d.param)).join(", "));
                if ((d.cikar || []).length) t.push("çıkar: " + d.cikar.map(kodAdi).join(", "));
                const metin = elYap("div", "gl-oneri-metin");
                metin.append(elYap("b", "", d.toplu ? "Toplu: " + ftBinlik((d.ids || []).length) + " grup ("
                    + (d.kapsam_metni || "bütün gruplar") + ")" : (birimAdi[d.id] || d.id)),
                    elYap("span", "", " · " + t.join(" · ")));
                if (d.toplu && d.atlanan) metin.appendChild(elYap("div", "gl-oneri-neden",
                    ftBinlik(d.atlanan) + " grupta bu model türünde gereksiz olduğu için eklenmez."));
                if (d.toplu && (d.ids || []).length) {
                    /* Hangi birimler: açılır liste. */
                    const bl = document.createElement("details");
                    bl.className = "gl-oneri-birimler";
                    const bs = document.createElement("summary");
                    bs.textContent = "Grupları göster (" + ftBinlik(d.ids.length) + ")";
                    bl.appendChild(bs);
                    bl.appendChild(elYap("div", "gl-oneri-neden", d.ids.slice(0, 300).map(i => birimAdi[i] || i).join(", ")
                        + (d.ids.length > 300 ? " ve " + ftBinlik(d.ids.length - 300) + " grup daha" : "")));
                    metin.appendChild(bl);
                }
                if (d.neden) metin.appendChild(elYap("div", "gl-oneri-neden", d.neden));
                const dug = elYap("div", "gl-oneri-dug");
                const u = elYap("button", "dg-toplu-btn", "Uygula");
                const v = elYap("button", "dg-toplu-btn", "Vazgeç");
                u.type = v.type = "button";
                const dur = elYap("span", "gl-oneri-durum", "");
                const ciz = () => {
                    u.hidden = v.hidden = durumlar[i] !== "bekliyor" || kart.classList.contains("kilitli") || (d.toplu && !(d.ids || []).length);
                    dur.textContent = durumlar[i] === "uygulandi" ? "Uygulandı" : durumlar[i] === "vazgecildi" ? "Vazgeçildi" : "";
                };
                u.onclick = () => { degisiklikUygula(d); durumlar[i] = "uygulandi"; ciz(); tumunuCiz(); };
                v.onclick = () => { durumlar[i] = "vazgecildi"; ciz(); };
                dug.append(u, v, dur);
                r.append(metin, dug);
                ciz();
                return { r, ciz };
            });
            satirlar.forEach(s => dl.appendChild(s.r));
            /* Son öneriler: kullanıcı "evet", "ekle bence de" gibi onay yazarsa
               bekleyenler buradan uygulanır. */
            sonBekleyen = () => deg.filter((d, i) => durumlar[i] === "bekliyor");
            sonUygula = () => {
                let n = 0;
                deg.forEach((d, i) => { if (durumlar[i] === "bekliyor") { degisiklikUygula(d); durumlar[i] = "uygulandi"; n++; } });
                satirlar.forEach(s => s.ciz());
                tumunuCiz();
                return n;
            };
            if (deg.length > 1 && !kilitli) {
                const hep = elYap("button", "dg-toplu-btn", "Hepsini Uygula");
                hep.type = "button";
                hep.onclick = () => {
                    deg.forEach((d, i) => { if (durumlar[i] === "bekliyor") { degisiklikUygula(d); durumlar[i] = "uygulandi"; } });
                    satirlar.forEach(s => s.ciz());
                    tumunuCiz();
                };
                dl.appendChild(hep);
            }
            kut.appendChild(dl);
        }
        mesajlar.appendChild(sat);
        mesajlar.scrollTop = mesajlar.scrollHeight;
    };
    (alan.sohbet || []).forEach(mesajEkle);
    if (!(alan.sohbet || []).length) mesajlar.appendChild(elYap("div", "gl-not gl-bos", "Henüz mesaj yok."));
    const giris = elYap("div", "gl-giris");
    const ta = document.createElement("textarea");
    ta.className = "gl-metin";
    ta.rows = 3;
    ta.placeholder = "Planla ilgili sorunuzu ya da isteğinizi yazın";
    const gb = elYap("button", "secim-onay gl-gonder", "Gönder");
    gb.type = "button";
    const bekle = elYap("div", "gl-not", "");
    let gidiyor = false;
    /* Kısa onay mesajı: "evet", "olur", "tamam", "ekle bence de", "uygula". */
    const ONAY = /^\s*(evet|olur|tamam|tamamdır|kabul|onayla|onaylıyorum|uygula|uygulayalım|ekle|ekleyelim|çıkar|çıkaralım|kaldır|yap|yapalım|katılıyorum|aynen)\b[\s\S]{0,25}$/i;
    const yolla = () => {
        const metin = ta.value.trim();
        if (!metin || gidiyor || kart.classList.contains("kilitli")) return;
        gidiyor = true;
        gb.disabled = true;
        const bos = mesajlar.querySelector(".gl-bos");
        if (bos) bos.remove();
        mesajEkle({ rol: "kullanici", metin: metin });
        ta.value = "";
        bekle.textContent = "Yanıt bekleniyor";
        /* Onay ve bekleyen öneri varsa öneriler burada uygulanır; sunucu
           yalnız konuşmayı kaydeder (dil modeli "ekledim" diyemez). */
        let uygulanan = 0;
        if (ONAY.test(metin) && sonBekleyen && sonBekleyen().length) uygulanan = sonUygula();
        fetch(getWebAppBackendUrl("geleneksel_sohbet"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID, mesaj: metin, karar: karar, uygulanan: uygulanan })
        }).then(r => r.json()).then(j => {
            if (j.tamam && j.kart) {
                /* Sohbette yeni aileler arası birim kuruldu: kart yeni birimle
                   yeniden çizilir (konuşma ve kararlar korunur). */
                const gecici = elYap("div");
                kart.replaceWith(gecici);
                gelenekselKartiEkle(j.kart, Object.assign({}, blok || {}, { _yer: gecici }));
                return;
            }
            if (j.tamam) mesajEkle({ rol: "model", metin: j.cevap, degisiklikler: j.degisiklikler || [] });
            else mesajEkle({ rol: "model", metin: j.hata || "Yanıt alınamadı." });
        }).catch(() => mesajEkle({ rol: "model", metin: "Yanıt alınamadı." }))
          .finally(() => { gidiyor = false; gb.disabled = false; bekle.textContent = ""; });
    };
    gb.onclick = yolla;
    ta.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); yolla(); } });
    giris.append(ta, gb);
    if (!kilitli) { sag.appendChild(giris); sag.appendChild(bekle); }



    /* ==================== ADIM ADIM DÜZEN ====================
       Kartın ana görünümü 02.1.2 ile aynı mantıktadır: üstte adım şeridi,
       altında o adımın tablosu. ÜÇ ÜRETİM ADIMI dönüşümün düzeyidir
       (katalogdaki aşama): 1) kolonun kendi dönüşümü, 2) aile içi (aynı
       ölçünün pencereleri arası), 3) aileler ve kolonlar arası. DÖRDÜNCÜ
       adım özet ve onaydır. Adımlar arasında serbestçe gezilir (sunucuya
       istek gitmez); kararlar tek seferde, dördüncü adımda onaylanır.
       HER ADIMDA SATIR BİR DÖNÜŞÜMDÜR (02.1.2'deki kural grubu gibi): ne
       yaptığı, kaç birimde seçili olduğu, kaç yeni kolon ürettiği, kimin
       önerdiği. Satır açılınca dönüşümün açıklaması ve uygulandığı birimler
       gelir: her birimde kodun ölçümü, gerekçe, öneren ve Üret / Üretme
       seçimi. Seçilmeyen ve bu veride uygulanamayan dönüşümler ayrı
       kesimlerdedir, nedenleriyle.
       Eski düzen (birim birim liste, süzgeçler, Üretim Planı, Dönüşümler
       sekmesi) kaybolmadı: dördüncü adımda «Uzman görünümü» altında durur;
       kolon seçimi ve parametre girişi birim satırındaki «Ayrıntı» ile de
       açılır (aynı birim kutusu). */
    const ADIMLAR = [
        { no: 1, ad: "Kolonun Kendi Dönüşümü",
          ne: "Her kolonun kendi dönüşümleri denenir: kare, küp, logaritma, karekök, 1 bölü değer, Yeo-Johnson, uç kırpma, yüzdelik sıra, dilim, sıfır ve işaret bayrağı, kategori kodlama. Başka kolona bakılmaz." },
        { no: 2, ad: "Aile İçi: Pencereler Arası",
          ne: "Aynı ölçünün farklı pencereleri (son 3, 7, 30 gün gibi) birbiriyle birleştirilir: bütün pencere çiftlerinde böl, çıkar, topla, çarp; ayrıca büyüme, eğilim, dalgalanma, dönem payı." },
        { no: 3, ad: "Aileler ve Kolonlar Arası",
          ne: "Farklı ölçüler birbiriyle birleştirilir: böl, çıkar, çarp, topla, birlikte risk puanı. Adaylar iki yoldan gelir: (1) bütün kolonlarla bir ağaç modeli kurulur, modelin birlikte kullandığı kolon çiftleri alınır; (2) bütün kolon çiftleri tek tek taranır, modelin açıklayamadığı ortak etkisi olan çiftler alınır. Ayrıca gelen ile giden, tutar ile adet gibi anlamca eşleşenler, segmente göre konum, kolonların birlikte çizdiği profil (küme, ana bileşen, tipik müşteriden uzaklık) ve satırdaki eksik sayısı."
              + (alan.model_cift ? " Bu veride: " + ftBinlik(Number(alan.model_cift.kolon || 0)) + " kolonda modelin birlikte kullandığı " + ftBinlik(Number(alan.model_cift.kolon_cifti || 0)) + " kolon çifti bulundu"
                  + ((alan.model_cift.tarama || {}).cift ? "; " + ftBinlik(Number(alan.model_cift.tarama.cift)) + " kolon çiftinin hepsi tarandı, " + ftBinlik(Number(alan.model_cift.tarama.belirgin || 0)) + " tanesinde modelin açıklayamadığı ortak etki var" : "")
                  + "; " + ftBinlik(Number(alan.model_cift.birim || 0)) + " ölçü çifti aday oldu" + (alan.model_cift.neden ? " (" + alan.model_cift.neden + ")" : "") + "." : "") },
        { no: 4, ad: "Özet ve Onay",
          ne: "Üç adımda seçilenlerin toplamı. Onayladığınızda seçili dönüşümler üretilir; önceki üretim kaldırılır." }];
    const amacEl = elYap("div", "gl-amac", "Bu adım elinizdeki kolonlardan yeni değişkenler üretir ve yalnız yeni bilgi taşıyanları önerir. "
        + "Üç adımda ilerler: önce her kolonun kendi dönüşümü, sonra aynı ölçünün pencereleri arası, sonra farklı ölçüler arası. "
        + "Her adımda öneri seçili gelir; değiştirir, en sonda bir kez onaylarsınız.");
    kart.insertBefore(amacEl, bas.nextSibling);
    const adimKap = elYap("div", "gl-adim-kap");
    const adimSerit = elYap("div", "pf-asamalar gl-adim-serit");
    adimSerit.setAttribute("role", "list");
    adimSerit.setAttribute("aria-label", "Adımlar");
    const adimBilgi = elYap("div", "pf-asama-bilgi", "");
    const adimArac = elYap("div", "gl-adim-arac");
    const adimAra = document.createElement("input");
    adimAra.type = "search";
    adimAra.className = "gl-ara gl-adim-ara";
    adimAra.placeholder = "Bu adımda grup ya da kolon adında ara";
    adimAra.value = GL_ADIM.ara || "";
    adimAra.oninput = () => { GL_ADIM.ara = adimAra.value; adimCiz(); };
    const adimOzet = elYap("span", "gl-adim-ozet", "");
    adimArac.append(adimOzet, adimAra);
    const adimGovde = elYap("div", "gl-adim-govde");
    const adimNav = elYap("div", "pf-asama-dugmeler gl-adim-nav");
    const navGeri = elYap("button", "dg-toplu-btn pf-asama-btn", "‹ Önceki Adım");
    const navIleri = elYap("button", "secim-onay pf-asama-btn gl-adim-ileri", "Sonraki Adım ›");
    navGeri.type = navIleri.type = "button";
    const adimaGit = no => {
        GL_ADIM.no = Math.max(1, Math.min(ADIMLAR.length, Number(no) || 1));
        adimCiz();
        try { adimSerit.scrollIntoView({ block: "start" }); } catch (e) { /* eski tarayıcı */ }
    };
    navGeri.onclick = () => adimaGit(GL_ADIM.no - 1);
    navIleri.onclick = () => adimaGit(GL_ADIM.no + 1);
    adimNav.append(navGeri, navIleri);
    adimKap.append(adimSerit, adimBilgi, adimArac, adimGovde, adimNav);
    kart.insertBefore(adimKap, karolar);
    /* Dördüncü adım: sayılar ve adım adım özet. */
    const ozetKap = elYap("div", "gl-ozet-kap");
    const ozetTablo = elYap("div", "gl-ozet-tablo");
    kart.insertBefore(ozetKap, karolar);
    /* Eski düzen (sekmeler, süzgeç çubuğu, birim listesi, Üretim Planı,
       katalog) KARTTA GÖSTERİLMEZ: düğümleri karttan çıkarılır. Kodu durur
       (birim kutusu «Ayrıntı»da kullanılır) ama listesi çizilmez. */
    mt.remove();
    izgara.remove();
    ozetKap.append(karolar, ozetTablo);
    /* Sohbet: her adımda erişilir, kapalı gelir. */
    const sohbetD = document.createElement("details");
    sohbetD.className = "gl-sohbet-ac";
    const sohbetBas = document.createElement("summary");
    sohbetBas.append(elYap("b", "", "Dil modeliyle tartışın"),
        elYap("span", "gl-not", " Planı sorun ya da değişiklik isteyin; önerdiği değişiklikler Uygula ile kararlara geçer."));
    sohbetD.appendChild(sohbetBas);
    sohbetD.open = !!GL_ADIM.sohbet;
    sohbetD.addEventListener("toggle", () => { GL_ADIM.sohbet = sohbetD.open; });
    kart.insertBefore(sohbetD, sag);
    sohbetD.appendChild(sag);

    /* (birim, dönüşüm) çiftinin durumu: seçili mi, önerildi mi, kim önerdi,
       gerekçesi ve kodun ölçümü. Öneren ve gerekçe Üretim Planı'ndaki
       mantıkla aynıdır (planSatirlari); önerilmeyen çiftin nedeni de yazar. */
    const ciftBilgi = (b, c) => {
        const o = oneri[b.id] || {}, ks = karar[b.id].sec || [], os = o.sec || [];
        const secili = ks.includes(c), onerili = os.includes(c);
        const kodEk = (o.kod_ekledi || []).find(e => e.kod === c);
        const elenen = (o.elenen || []).find(e => e.kod === c);
        const m = ((b.katki || {}).kodlar || {})[c];
        const a = String(kodAsama(c));
        const dm = o.kaynak === "dil modeli" || o.kaynak === "sohbet";
        /* İKİ KAYNAK: kk kodun kararı (ölçüme göre; sunucu hesaplar), dmK dil
           modelinin kararı (o.dm; kodun «Üretme» dediği dönüşümde kayıt
           yazmadıysa kodla aynı). dmVar: dil modeli bu birimde karar verdi mi.
           dmGecersiz: dil modelinin bu dönüşümde geçerli kararı yok; kodun
           «Üret» dediği dönüşüm için karar yazmamış (yazmadi) ya da koddan
           ayrılmış ama nedenini yazmamış (gecersiz). İkisinde de kodun
           önerisi geçerlidir (sunucu: geleneksel.dm_denetle). */
        const kk = (b.kod_karar || {})[c] || null;
        const dmVar = o.kaynak === "dil modeli" && !!o.dm;
        const dmKayit = dmVar ? (o.dm[c] || null) : null;
        const dmGecersiz = !!(dmKayit && (dmKayit.yazmadi || dmKayit.gecersiz));
        const dmK = dmVar && !dmGecersiz ? !!(dmKayit && dmKayit.karar === "uret") : null;
        const oneren = !onerili ? (secili ? "siz" : "") : kodEk ? "olcum" : o.kaynak === "dil modeli" ? (dmGecersiz ? "olcum" : "dm") : o.kaynak === "sohbet" ? "sohbet" : (m ? "olcum" : "kural");
        const kodK = kk ? !!kk.k : null;
        const fark = dmVar && kk !== null && dmK !== kodK;
        let ger = "";
        /* Dil modelinin gerekçesindeki sayılar kodun ölçümüyle tutmuyorsa
           (o.g_tutmuyor) sunucu gerekçeyi göndermez; yerine bu not yazar. */
        const tutmuyor = onerili && !kodEk && (o.g_tutmuyor || []).includes(Number(a));
        if (tutmuyor) ger = "Dil modelinin gerekçesi gösterilmiyor: yazdığı sayılar kodun bu grup için ölçtükleriyle tutmuyor. Seçim dil modelinindir; kodun ölçümü yandaki sütundadır.";
        else if (onerili) {
            ger = kodEk ? (kodEk.neden || "") : ((o.sayisiz ? "" : (o["g" + a] || "")) || (m ? "" : o.gerekce || ""));
            /* Gerekçe boş kalmasın: kodun önerisinde kodun kendi cümlesi; dil
               modeli sayısız genel cümle yazdıysa bunu söyleyen not. */
            if (!ger && !dm) ger = (o.dm_yok ? "Dil modelinden karar alınamadı; kod ölçüme göre önerdi. " : "Kod ölçüme göre önerdi. ") + (o.gerekce || "");
            if (!ger && dm && o.sayisiz) ger = "Dil modelinin gerekçesi gösterilmiyor: sayı içermeyen genel bir cümle yazdı. Kodun ölçümü yandaki sütundadır.";
        }
        else if (elenen) ger = "Kod ayıkladı: " + (elenen.neden || "ölçüm yeni bilgi göstermedi.");
        else if (secili) ger = "Siz eklediniz; öneride yoktu.";
        else ger = o.dm_yok ? "Dil modelinden karar alınamadı; kod da önermedi." : dm ? "Dil modeli bu grupta seçmedi." : "Kod bu grupta önermedi.";
        return { secili, onerili, oneren, ger, m, kk, kodK, dmVar, dmK, dmKayit, dmGecersiz, fark, o };
    };
    const ONEREN_ADI = { dm: "Dil modeli", sohbet: "sohbette", olcum: "ölçümle", kural: "kuralla", siz: "Siz" };
    /* Dönüşümü birimde seçer. Parametreli dönüşümde (eşik, kova, segment)
       değer öneriden alınır; öneride de yoksa eklenmez (false): değer birimin
       ayrıntısında girilir. */
    const adimUret = (b, c) => {
        const k_ = karar[b.id], o = oneri[b.id] || {};
        if (k_.sec.includes(c)) return true;
        if (PARAMLI.includes(c) && !(k_.param || {})[c]) {
            if ((o.param || {})[c]) k_.param[c] = kopya(o.param[c]);
            else return false;
        }
        kodEkle(b, c);
        return true;
    };
    const adimVerisi = a => (alan.katalog || []).filter(k => kodAsama(k.kod) === a).map(k => {
        const c = k.kod;
        const uyg = birimler.filter(b => (b.mumkun || []).includes(c));
        let sec = 0, one = 0, cik = 0, ekl = 0, kol = 0;
        const kim = {}, secB = [];
        uyg.forEach(b => {
            const x = ciftBilgi(b, c);
            if (x.onerili) one++;
            if (x.secili) {
                sec++; secB.push(b.id);
                kol += kolonSayisi(b, [c], karar[b.id].haric);
                kim[x.oneren] = (kim[x.oneren] || 0) + 1;
                if (!x.onerili) ekl++;
            } else if (x.onerili) cik++;
        });
        return { k, c, uyg, sec, one, cik, ekl, kol, kim, secB };
    });
    /* «Örnek Satırlar»: bir birimde bir dönüşümün kodun ürettiği değerleri,
       kaynak kolonlarla yan yana, Train'den birkaç satırda (sunucu:
       /geleneksel_ornek; üretimde kullanılan aynı fonksiyonla hesaplanır).
       Hesap gözle doğrulansın diye. Sonuç kart açıkken saklanır. */
    const ORNEK = {};
    const ornekIste = (b, c) => {
        const a_ = b.id + "|" + c;
        if (ORNEK[a_]) return;
        ORNEK[a_] = { bekliyor: true };
        fetch(getWebAppBackendUrl("geleneksel_ornek"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID, id: b.id, kod: c, param: (karar[b.id].param || {})[c] || null })
        }).then(r => r.json()).then(j => {
            ORNEK[a_] = (j && j.tamam === true && j.ornek) ? j.ornek : { hata: (j && j.hata) || "Örnek satırlar alınamadı." };
            adimCiz();
        }).catch(() => { ORNEK[a_] = { hata: "Sunucuya ulaşılamadı; örnek satırlar alınamadı." }; adimCiz(); });
    };
    const ornekKutusu = (b, c) => {
        const v = ORNEK[b.id + "|" + c] || { bekliyor: true };
        const kutu = elYap("div", "gl-ornek");
        if (v.bekliyor) { kutu.appendChild(elYap("div", "gl-not", "Örnek satırlar hesaplanıyor…")); return kutu; }
        if (v.hata) { kutu.appendChild(elYap("div", "gl-uyari", v.hata)); return kutu; }
        const ur = v.uretilen || [], ka = v.kaynak || [];
        kutu.appendChild(elYap("div", "gl-ornek-bas", "Train'den " + ftBinlik((v.satirlar || []).length) + " satır: kaynak kolonların değeri ve kodun ürettiği değer. "
            + "Satırlar üretilen ilk kolonun en küçüğünden en büyüğüne seçilir; değerler veri setinizden okunur."
            + (Number(v.toplam_uretilen) > ur.length ? " Bu dönüşüm bu grupta " + ftBinlik(v.toplam_uretilen) + " kolon üretir; ilk " + ftBinlik(ur.length) + " tanesi gösterilir." : "")));
        const sar = elYap("div", "pf-ic-kap gl-ornek-sar");
        const t = elYap("table", "dg-tablo gl-ornek-tablo");
        const th = elYap("thead"), hr = elYap("tr");
        if (v.kimlik) hr.appendChild(elYap("th", "", v.kimlik));
        ka.forEach(k_ => { const h_ = elYap("th", "gl-ornek-kaynak", ""); h_.append(elYap("div", "", k_), elYap("div", "pf-th-alt", "kaynak")); hr.appendChild(h_); });
        ur.forEach(u => { const h_ = elYap("th", "gl-ornek-uretilen", ""); h_.append(elYap("div", "", u), elYap("div", "pf-th-alt", "üretilen")); hr.appendChild(h_); });
        th.appendChild(hr); t.appendChild(th);
        const tb = elYap("tbody");
        const yaz = x => x === null || x === undefined ? "boş" : typeof x === "number" ? String(x).replace(".", ",") : String(x);
        (v.satirlar || []).forEach(r => {
            const tr_ = elYap("tr");
            r.forEach((x, i) => tr_.appendChild(elYap("td", (i >= r.length - ur.length ? "gl-ornek-uretilen" : "") + (x === null || x === undefined ? " gl-ornek-bos" : ""), yaz(x))));
            tb.appendChild(tr_);
        });
        t.appendChild(tb);
        sar.appendChild(t);
        kutu.appendChild(sar);
        ur.forEach(u => {
            const f = elYap("div", "gl-ornek-formul");
            f.appendChild(elYap("b", "", u + ": "));
            f.appendChild(elYap("span", "", (v.aciklama || {})[u] || ""));
            const ks = (v.kod_satiri || {})[u];
            if (ks) { const kd = document.createElement("code"); kd.className = "gl-ornek-kod"; kd.textContent = ks; f.appendChild(kd); }
            kutu.appendChild(f);
        });
        return kutu;
    };
    const adimEsler = (b, q) => !q || (b.ad + " " + (b.kolonlar || []).join(" ") + " " + (b.aciklama || "")).toLocaleLowerCase("tr").includes(q);
    const BIRIM_SAYFA = 50;

    function adimCiz() {
        const no = Math.max(1, Math.min(ADIMLAR.length, Number(GL_ADIM.no) || 1));
        GL_ADIM.no = no;
        const kilit = kart.classList.contains("kilitli");
        const veri = { 1: adimVerisi(1), 2: adimVerisi(2), 3: adimVerisi(3) };
        const oz = {};
        [1, 2, 3].forEach(a => {
            const bs = new Set();
            const t = { d: 0, kol: 0, cik: 0, ekl: 0, uyg: 0, b: 0 };
            veri[a].forEach(x => {
                if (x.uyg.length) t.uyg++;
                if (x.sec) t.d++;
                t.kol += x.kol; t.cik += x.cik; t.ekl += x.ekl;
                x.secB.forEach(id => bs.add(id));
            });
            t.b = bs.size;
            oz[a] = t;
        });
        const topKol = oz[1].kol + oz[2].kol + oz[3].kol;
        /* Şerit */
        adimSerit.textContent = "";
        ADIMLAR.forEach(A => {
            const acik = A.no === no;
            const oge = elYap("div", "pf-asama-oge tikla" + (acik ? " acik" : ""));
            oge.setAttribute("role", "listitem");
            oge.tabIndex = 0;
            oge.title = A.ne;
            if (acik) oge.setAttribute("aria-current", "step");
            oge.onclick = () => adimaGit(A.no);
            oge.onkeydown = e => { if (e.key !== "Enter" && e.key !== " ") return; e.preventDefault(); adimaGit(A.no); };
            const ust = elYap("div", "pf-asama-ust");
            ust.appendChild(elYap("span", "pf-asama-no", String(A.no)));
            const yazi = elYap("span", "pf-asama-yazi");
            yazi.appendChild(elYap("span", "pf-asama-etiket", "Adım " + A.no));
            yazi.appendChild(elYap("span", "pf-asama-ad", A.ad));
            yazi.appendChild(elYap("span", "pf-asama-durum", acik ? "Şu an buradasınız" : " "));
            ust.appendChild(yazi);
            oge.appendChild(ust);
            const sayi = elYap("div", "pf-asama-sayi");
            const cubuk = elYap("div", "pf-asama-cubuk");
            cubuk.setAttribute("aria-hidden", "true");
            const dolu = elYap("i", "kalan");
            if (A.no < 4) {
                const t = oz[A.no];
                sayi.append(elYap("b", "", ftBinlik(t.d)), elYap("span", "", "dönüşüm"), elYap("span", "pf-asama-ok", "→"),
                            elYap("b", "", ftBinlik(t.kol)), elYap("span", "", "yeni kolon"));
                dolu.style.width = (topKol ? 100 * t.kol / topKol : 0).toFixed(2) + "%";
            } else {
                sayi.append(elYap("span", "", "toplam"), elYap("b", "", ftBinlik(topKol)), elYap("span", "", "yeni kolon"));
                dolu.style.width = topKol ? "100%" : "0%";
            }
            cubuk.appendChild(dolu);
            oge.append(sayi, cubuk);
            adimSerit.appendChild(oge);
        });
        const A = ADIMLAR[no - 1];
        adimBilgi.textContent = A.ne;
        adimArac.hidden = no === 4;
        ozetKap.hidden = no !== 4;
        navGeri.hidden = no === 1;
        navIleri.hidden = no === 4;
        navIleri.textContent = no === 3 ? "Özete Geç ›" : "Sonraki Adım ›";
        if (btn) btn.hidden = kilit || no !== 4;
        adimGovde.textContent = "";
        if (no === 4) { ozetTabloCiz(oz, topKol, kilit); return; }
        const t = oz[no];
        adimOzet.textContent = "Bu adımda " + ftBinlik(t.uyg) + " dönüşüm uygulanabiliyor; " + ftBinlik(t.d) + " tanesi seçili, "
            + ftBinlik(t.b) + " grupta " + ftBinlik(t.kol) + " yeni kolon üretilecek.";
        const q = (GL_ADIM.ara || "").trim().toLocaleLowerCase("tr");
        const tablo = elYap("table", "dg-tablo pf-tablo pf-tablo-yeni gl-ad-tablo");
        const cg = document.createElement("colgroup");
        ["gl-ad-k-ad", "gl-ad-k-nerede", "gl-ad-k-kolon", "gl-ad-k-kim", "pf-k-ac"].forEach(c_ => { const col = document.createElement("col"); col.className = c_; cg.appendChild(col); });
        tablo.appendChild(cg);
        const thead = elYap("thead"), htr = elYap("tr");
        ["Dönüşüm", "Kaç Grupta", "Yeni Kolon", "Kim Önerdi / Neden", ""].forEach(b_ => htr.appendChild(elYap("th", "", b_)));
        thead.appendChild(htr); tablo.appendChild(thead);
        const tbody = elYap("tbody");
        const KES = [
            ["uret", "Üretilecek Dönüşümler", "En az bir grupta seçili.", veri[no].filter(x => x.sec > 0)],
            ["yok", "Seçilmeyen Dönüşümler", "Uygulanabiliyor ama hiçbir grupta seçili değil; satırı açıp ekleyebilirsiniz.", veri[no].filter(x => !x.sec && x.uyg.length)],
            ["olmaz", "Bu Veride Uygulanamayan Dönüşümler", "Gereken kolon ya da koşul yok.", veri[no].filter(x => !x.uyg.length)]];
        let gorunenSatir = 0;
        KES.forEach(([kes, ad, not, liste]) => {
            /* Arama: yalnız eşleşen birimi olan dönüşümler. */
            const gor = q ? liste.filter(x => x.uyg.some(b => adimEsler(b, q))) : liste;
            if (!gor.length) return;
            const ks = elYap("tr", "pf-kesim gl-ad-kesim-" + kes);
            const ktd = elYap("td");
            ktd.colSpan = 5;
            ktd.append(elYap("b", "pf-kesim-ad", ad), elYap("span", "pf-kesim-sayi", ftBinlik(gor.length) + " dönüşüm"), elYap("span", "pf-kesim-not", not));
            ks.appendChild(ktd);
            tbody.appendChild(ks);
            gor.forEach(x => {
                gorunenSatir++;
                const k = x.k, c = x.c;
                const acik = GL_ADIM.acik.has(c);
                const tr = elYap("tr", "pf-kontrol gl-ad-satir " + (kes === "uret" ? "pf-r-tamam" : kes === "yok" ? "pf-r-bilgi" : "pf-r-pasif") + (acik ? " acik" : ""));
                tr.dataset.kod = c;
                tr.appendChild(pfKontrolHucresi(k.ad, k.ne_yapar || "", ""));
                const nerede = elYap("td", "pf-sonuc");
                const kolTd = elYap("td", "pf-ne-olacak");
                const kimTd = elYap("td", "pf-kim");
                if (kes === "olmaz") {
                    nerede.appendChild(elYap("span", "pf-durum pasif", "Uygulanamıyor"));
                    kolTd.appendChild(elYap("span", "pf-ne pf-sonuc-sessiz", "—"));
                    kimTd.appendChild(elYap("span", "pf-sebep", k.neden || "Bu veride uygun grup yok."));
                } else {
                    const s1 = elYap("div", "gl-ad-sayi");
                    s1.append(elYap("b", "", ftBinlik(x.sec)), elYap("span", "", " / " + ftBinlik(x.uyg.length) + " grup"));
                    nerede.appendChild(s1);
                    if (x.cik || x.ekl) nerede.appendChild(elYap("div", "gl-ad-fark",
                        [x.cik ? ftBinlik(x.cik) + " grupta çıkardınız" : "", x.ekl ? ftBinlik(x.ekl) + " grupta eklediniz" : ""].filter(Boolean).join(", ")));
                    if (kes === "uret") {
                        const s2 = elYap("div", "gl-ad-sayi");
                        s2.append(elYap("b", "", ftBinlik(x.kol)), elYap("span", "", " yeni kolon"));
                        kolTd.appendChild(s2);
                        /* Rozetler ve yazılar iki sütunlu ızgarada alt alta hizalanır
                           (satırlar ayrı ayrı ortalanınca rozetler kayıyordu). */
                        const sira = ["dm", "sohbet", "olcum", "kural", "siz"].filter(o_ => x.kim[o_]);
                        const kap = elYap("div", "gl-ad-kim-kap");
                        sira.forEach(o_ => {
                            kap.appendChild(o_ === "dm" || o_ === "sohbet" ? pfKayRozet("dm") : o_ !== "siz" ? pfKayRozet("kod") : elYap("span", "pf-kay gl-ad-kim-siz", "Siz"));
                            kap.appendChild(elYap("span", "gl-ad-kim-yazi", (o_ === "dm" || o_ === "siz" ? "" : ONEREN_ADI[o_] + " ") + ftBinlik(x.kim[o_]) + " grup"));
                        });
                        kimTd.appendChild(kap);
                    } else {
                        kolTd.appendChild(elYap("span", "pf-ne pf-sonuc-sessiz", "Üretilmeyecek"));
                        kimTd.appendChild(elYap("span", "pf-sebep", x.one ? "Önerildi ama " + ftBinlik(x.one) + " grubun hepsinde çıkardınız."
                            : (k.onerilmeme || "Hiçbir grupta önerilmedi.")));
                    }
                }
                const acTd = elYap("td", "pf-ac-hucre");
                const ac = elYap("button", "dg-toplu-btn pf-ac" + (acik ? " acik" : ""), acik ? "Kapat" : "Aç");
                ac.type = "button";
                ac.setAttribute("aria-expanded", acik ? "true" : "false");
                const degis = () => { if (GL_ADIM.acik.has(c)) GL_ADIM.acik.delete(c); else GL_ADIM.acik.add(c); adimCiz(); };
                ac.onclick = e => { e.stopPropagation(); degis(); };
                tr.onclick = e => { if (e.target.closest("button, a, input, select")) return; degis(); };
                acTd.appendChild(ac);
                tr.append(nerede, kolTd, kimTd, acTd);
                tbody.appendChild(tr);
                if (acik) tbody.appendChild(donusumDetay(x, kes, q, kilit));
            });
        });
        if (!gorunenSatir) {
            const r = elYap("tr"), td = elYap("td", "gl-not", q ? "Aramayla eşleşen grup yok." : "Bu adımda dönüşüm yok.");
            td.colSpan = 5; r.appendChild(td); tbody.appendChild(r);
        }
        tablo.appendChild(tbody);
        const sar = elYap("div", "pf-tablo-sar");
        sar.appendChild(tablo);
        adimGovde.appendChild(sar);
    }

    /* Açılan dönüşüm: açıklaması, toplu seçim ve birim tablosu. */
    function donusumDetay(x, kes, q, kilit) {
        const k = x.k, c = x.c;
        const dr = elYap("tr", "pf-detay gl-ad-detay");
        const td = elYap("td");
        td.colSpan = 5;
        const kutu = elYap("div", "pf-kural-kutu gl-ad-kutu");
        const acikla = elYap("div", "gl-ad-acikla");
        const sat = (et, deger, sinif) => {
            if (!deger) return;
            const d = elYap("div", "gl-kat-sat" + (sinif ? " " + sinif : ""));
            d.append(elYap("b", "", et), elYap("span", "", deger));
            acikla.appendChild(d);
        };
        sat("Ne yapar", k.ne_yapar);
        sat("Örnek", k.ornek);
        sat("Ne zaman işe yarar", k.ne_zaman);
        sat("Bu veride", k.bu_veride);
        sat("Model türleri", k.model_notu);
        if (kes === "olmaz") sat("Neden uygulanamıyor", k.neden || "Bu veride uygun grup yok.", "gl-uyari");
        else {
            if (k.olculen) sat("Ölçüm", "Ölçülen " + ftBinlik(k.olculen) + " grubun " + ftBinlik(k.degerli || 0) + " tanesinde yeni bilgi getiriyor.");
            if (!x.one && k.onerilmeme) sat("Neden önerilmedi", k.onerilmeme, "gl-uyari");
        }
        kutu.appendChild(acikla);
        if (kes === "olmaz") { td.appendChild(kutu); dr.appendChild(td); return dr; }
        const ilgili = x.uyg.filter(b => { const y = ciftBilgi(b, c); return y.secili || y.onerili || y.kodK; });
        const ayrisan = x.uyg.filter(b => ciftBilgi(b, c).fark);
        if (!ayrisan.length) GL_ADIM.fark.delete(c);
        const yalnizFark = GL_ADIM.fark.has(c);
        const tum = !yalnizFark && (GL_ADIM.tum.has(c) || !ilgili.length);
        /* Görünüm: seçili ve önerilen birimler ya da uygulanabilen hepsi. */
        const arac = elYap("div", "gl-ad-arac");
        const gorS = elYap("div", "pf-suzgec-secenekler gl-ad-gor");
        const gorD = (yazi, n, secili, f) => {
            const d = elYap("button", "pf-suzgec-btn" + (secili ? " secili" : ""));
            d.type = "button";
            d.setAttribute("aria-pressed", secili ? "true" : "false");
            d.append(elYap("span", "pf-suzgec-btn-ad", yazi), elYap("span", "pf-suzgec-adet", ftBinlik(n)));
            d.onclick = f;
            gorS.appendChild(d);
        };
        gorD("Seçili ve önerilen gruplar", ilgili.length, !tum && !yalnizFark, () => { GL_ADIM.tum.delete(c); GL_ADIM.fark.delete(c); adimCiz(); });
        if (ayrisan.length) gorD("Yalnız kod ile dil modelinin ayrıştığı gruplar", ayrisan.length, yalnizFark, () => { GL_ADIM.fark.add(c); GL_ADIM.tum.delete(c); adimCiz(); });
        gorD("Uygulanabilen bütün gruplar", x.uyg.length, tum, () => { GL_ADIM.tum.add(c); GL_ADIM.fark.delete(c); adimCiz(); });
        arac.appendChild(gorS);
        if (!kilit) {
            const toplu = elYap("div", "pf-toplu gl-ad-toplu");
            toplu.appendChild(elYap("span", "pf-toplu-not", "Bu dönüşümde tek tıkla:"));
            const td_ = (yazi, f) => { const b_ = elYap("button", "dg-toplu-btn", yazi); b_.type = "button"; b_.onclick = () => { if (kart.classList.contains("kilitli")) return; f(); tumunuCiz(); }; toplu.appendChild(b_); };
            td_("Dil Modelinin Kararlarını Seç", () => x.uyg.forEach(b => {
                const o = oneri[b.id] || {};
                if ((o.sec || []).includes(c)) { adimUret(b, c); if ((o.haric || {})[c]) karar[b.id].haric[c] = kopya(o.haric[c]); }
                else if (karar[b.id].sec.includes(c)) kodCikar(b, c);
            }));
            td_("Kodun Önerilerini Seç", () => x.uyg.forEach(b => {
                const y = ciftBilgi(b, c);
                if (y.kodK === null) return;
                if (y.kodK) adimUret(b, c);
                else if (karar[b.id].sec.includes(c)) kodCikar(b, c);
            }));
            td_("Uygulanabilen Hepsinde Üret", () => x.uyg.forEach(b => adimUret(b, c)));
            td_("Hiçbirinde Üretme", () => x.uyg.forEach(b => { if (karar[b.id].sec.includes(c)) kodCikar(b, c); }));
            arac.appendChild(toplu);
        }
        kutu.appendChild(arac);
        /* Birim tablosu */
        const sira = b => { const y = ciftBilgi(b, c); return (y.secili ? 0 : y.onerili ? 1 : 2) * 10 - Math.min(9, Math.max(0, Number((y.m || {}).artis || 0) * 10)); };
        const satirlar = (yalnizFark ? ayrisan : tum ? x.uyg : ilgili).filter(b => adimEsler(b, q)).slice().sort((a_, b_) => sira(a_) - sira(b_));
        const sinir = GL_ADIM.sayfa[c] || BIRIM_SAYFA;
        const bt = elYap("table", "dg-tablo pf-karar-tablo gl-ad-birim");
        const bh = elYap("thead"), bhr = elYap("tr");
        [["Kolon Grubu", "", ""], ["Kodun Ölçümü", "Modele girince artış (kod hesaplar)", "olcum"], ["Kodun Önerisi", "Yalnız ölçüme bakar", "kod"],
         ["Dil Modelinin Kararı", "Anlam ve kodun ölçüm sonucu; sayı yazmaz", "dm"], ["Seçiminiz", "", ""]].forEach(([b_, alt_, tur_]) => {
            const th = elYap("th", tur_ === "kod" ? "pf-th-kod" : tur_ === "dm" ? "pf-th-dm" : "", "");
            const ust_ = elYap("div", "gl-th-ust", b_);
            if (tur_ === "olcum") ust_.appendChild(bolmeBilgiSimgesi(OLCUM_BILGI, "Kodun ölçümü"));
            th.appendChild(ust_);
            if (alt_) th.appendChild(elYap("div", "pf-th-alt", alt_));
            bhr.appendChild(th);
        });
        bh.appendChild(bhr); bt.appendChild(bh);
        const bb = elYap("tbody");
        satirlar.slice(0, sinir).forEach(b => {
            const y = ciftBilgi(b, c);
            const r = elYap("tr", "gl-ad-birim-satir" + (y.secili !== y.onerili ? " pf-farkli" : "") + (y.secili ? "" : " gl-ad-secilmedi") + (y.fark ? " pf-kay-farkli" : ""));
            r.dataset.birim = b.id;
            const t1 = elYap("td", "pf-kolon-hucre");
            t1.appendChild(tipRozeti(b));
            t1.appendChild(elYap("div", "pf-kolon-ad", b.ad));
            const alt1 = [b.tur === "aile" ? ftBinlik((b.kolonlar || []).length) + " pencere" : b.tur !== "kolon" && b.tur !== "satir" ? ftBinlik((b.kolonlar || []).length) + " kolon" : "", b.aciklama || ""].filter(Boolean).join(" · ");
            if (alt1) t1.appendChild(elYap("div", "pf-kolon-aciklama", alt1));
            const t2 = elYap("td", "gl-ad-olcum");
            if (y.m) {
                const m_ = y.m;
                const olc = elYap("div", "gl-olc");
                /* Bir model türü tek satır: ad, artış, şans ihtimali, sonuç işareti. */
                const mSat = (ad_, artis, p_, duzey, yokMetni, ipucu, uyum, uyumP, etiket, yaz_) => {
                    const d = elYap("div", "gl-olc-sat gl-olc-" + (duzey || "olculemedi"));
                    d.appendChild(elYap("span", "gl-olc-ad", ad_));
                    if (artis === null || artis === undefined) d.appendChild(elYap("span", "gl-olc-yok", yokMetni || "ölçülemedi"));
                    else {
                        d.appendChild(elYap("span", "gl-olc-artis", (yaz_ || artisYaz)(artis)));
                        if (p_ !== null && p_ !== undefined) d.appendChild(elYap("span", "gl-olc-sans", "şans " + yuzdeYaz(p_)));
                    }
                    /* Uyum (yalnız doğrusal): tahmin hatasındaki (log-loss) göreli azalma. Sırayı
                       koruyan dönüşümlerde (logaritma, karekök) C-value artmaz; değeri burada görünür. */
                    if (uyum !== null && uyum !== undefined) {
                        const u_ = elYap("span", "gl-olc-uyum", "uyum " + (uyum >= 0 || Math.abs(uyum) < 0.00005 ? "+" : "eksi ") + "%" + sayiYaz(Math.abs(uyum) * 100, 2)
                            + (uyumP !== null && uyumP !== undefined ? " · şans " + yuzdeYaz(uyumP) : ""));
                        d.appendChild(u_);
                    }
                    d.appendChild(elYap("span", "gl-olc-duzey", etiket || DUZEY_ADI[duzey] || ""));
                    if (ipucu) d.title = ipucu;
                    olc.appendChild(d);
                };
                const cYaz = c_ => c_ ? "C-value " + sayiYaz(c_[0], 3) + " → " + sayiYaz(c_[1], 3) + ". " : "";
                const bas_ = t => olc.appendChild(elYap("div", "gl-olc-bas", t));
                /* BÜTÜN KOLONLARLA AYNI MODELDE (kodun kararı buna göre): doğrusal ve ağaç. */
                const bir_ = m_.bir || {}, bd_ = m_._b, ld_ = m_._l;
                if ((bir_.n && bd_) || (bir_.ln && ld_)) {
                    bas_("Bütün kolonlarla aynı modelde");
                    if (bir_.ln && ld_) {
                        const gor = ld_ === "d" && bir_.la !== null && bir_.la !== undefined;
                        mSat("Doğrusal", gor ? bir_.la : null, gor ? bir_.lp : null, ld_ === "d" ? "belirgin" : "yok", ld_ === "d" ? "uyum arttı" : "yok",
                             "Üretilen kolonlar, bütün ham kolonlarla kurulan doğrusal modele eklendi. " + ftBinlik(bir_.ln) + " kolonun " + ftBinlik(bir_.ld || 0) + " tanesi yeni bilgi veriyor"
                             + (bir_.le ? ", " + ftBinlik(bir_.le) + " tanesinin bilgisini önce eklenen başka bir üretilmiş kolon veriyor" : "") + ". Sayı: C-value artışı.",
                             ld_ === "d" ? bir_.ll : null, ld_ === "d" ? bir_.llp : null, DBIRLIKTE_ADI[ld_] || "", dususYaz);
                    }
                    if (bir_.n && bd_) {
                        const gor = bd_ === "d" && bir_.en !== null && bir_.en !== undefined;
                        mSat("Ağaç", gor ? bir_.en : null, gor ? bir_.p : null, bd_ === "d" ? "belirgin" : "yok",
                             bd_ === "t" ? "tekrar" : "yok",
                             "Üretilen kolonlar bütün ham kolonlarla aynı ağaç modeline kondu. " + ftBinlik(bir_.n) + " kolonun " + ftBinlik(bir_.d || 0) + " tanesi yeni bilgi veriyor"
                             + (bir_.t ? ", " + ftBinlik(bir_.t) + " tanesi üretilen başka bir kolonun tekrarı" : "") + (bir_.e ? ", " + ftBinlik(bir_.e) + " tanesi son elemede düştü" : "")
                             + ". Sayı: kolon karıştırılınca C-value düşüşü.",
                             null, null, BIRLIKTE_ADI[bd_ === "d" && bir_.g ? "g" : bd_] || "", dususYaz);
                    }
                    bas_("Kendi kaynak kolonlarıyla");
                }
                mSat("Doğrusal", m_.uyum, m_.uyum_p, m_._d, "ölçülemedi",
                     cYaz(m_.uyum_c) + (m_.uyum_kolon ? "En iyi kolon: " + m_.uyum_kolon + ". " : "") + "Kolonun kendi kaynak kolonlarıyla birlikte lojistik modelde. Uyum: tahmin hatasındaki (log-loss) göreli azalma.",
                     m_.uyum_ll, m_.uyum_ll_p);
                mSat("Ağaç", m_.agac, m_.agac_p, m_._a, m_.agac_yok === "tek_kaynak" ? "ölçülmez" : "ölçülemedi",
                     m_.agac === null || m_.agac === undefined ? (AGAC_YOK_ADI[m_.agac_yok] || "") : cYaz(m_.agac_c) + "Dönüşümün kolonları birlikte, grubun kaynak kolonlarıyla ağaç modelinde.");
                const kiv = (b.katki || {}).kaynak_iv;
                olc.appendChild(elYap("div", "gl-ad-olcum-alt", [
                    "IV " + (kiv !== null && kiv !== undefined && m_.artis !== null && m_.artis !== undefined ? sayiYaz(kiv, 3) + " → " : "") + sayiYaz(m_.iv, 3),
                    m_.iliski !== null && m_.iliski !== undefined ? "kaynakla sıra " + sayiYaz(m_.iliski, 2) : "",
                    m_.bos ? "boş %" + sayiYaz(m_.bos * 100, m_.bos < 0.1 ? 1 : 0) : "",
                    (m_.kolon_sayisi || 0) > 1 ? ftBinlik(m_.degerli || 0) + " / " + ftBinlik(m_.kolon_sayisi) + " kolon değerli" : ""].filter(Boolean).join(" · ")));
                t2.appendChild(olc);
            } else {
                t2.appendChild(elYap("div", "gl-ad-deger", "Ölçülmedi"));
                const nd = ((b.katki || {}).olculmeyen || {})[c];
                if (nd) t2.appendChild(elYap("div", "gl-ad-olcum-alt" + (String(nd).startsWith("ölçüm hatası") ? " gl-ad-hata" : ""), nd));
                if ((b.katki || {}).hata) t2.appendChild(elYap("div", "gl-ad-hata", "Bu grupta ölçüm hata verdi: " + b.katki.hata));
            }
            /* İKİ KAYNAK, İKİ SÜTUN (02.1.2 ile aynı düzen): her hücrede o
               kaynağın kararı ve kendi gerekçesi; seçiminizle aynı olan hücre
               işaretli, öteki «Bunu seç» ile seçilir. */
            const kayHucre = (tur, kararV, yaz, yok) => {
                const td_ = elYap("td", "pf-kay-hucre pf-kay-" + tur + "-hucre");
                if (kararV === null || kararV === undefined) {
                    td_.classList.add("bos");
                    td_.appendChild(elYap("div", "pf-kay-yok", yok));
                    return td_;
                }
                const ust = elYap("div", "pf-kay-ust");
                ust.appendChild(elYap("span", "pf-kay-cip", kararV ? "Üret" : "Üretme"));
                if (tur === "dm" && y.kodK !== null) ust.appendChild(elYap("span", "pf-kay-fark " + (y.fark ? "farkli" : "ayni"), y.fark ? "Koddan farklı" : "Kodla aynı"));
                td_.appendChild(ust);
                yaz(td_);
                const alt_ = elYap("div", "pf-kay-alt");
                const ayni = y.secili === kararV;
                if (ayni) alt_.appendChild(elYap("span", "pf-kay-secili", kilit ? "✓ Onaylanan" : "✓ Seçili"));
                else if (!kilit) {
                    const bs = elYap("button", "dg-toplu-btn pf-kay-sec", "Bunu seç");
                    bs.type = "button";
                    bs.setAttribute("aria-label", (tur === "dm" ? "Dil modelinin kararını seç: " : "Kodun önerisini seç: ") + (kararV ? "Üret" : "Üretme"));
                    bs.onclick = () => {
                        if (kart.classList.contains("kilitli")) return;
                        if (kararV) { if (!adimUret(b, c)) { GL_ADIM.ayrinti.add(ayKey); GL_ACIK.add(b.id); GL_ADIM.degerGerek = ayKey; adimCiz(); return; } }
                        else kodCikar(b, c);
                        tumunuCiz();
                    };
                    alt_.appendChild(bs);
                }
                td_.appendChild(alt_);
                if (ayni) td_.classList.add("secili");
                return td_;
            };
            const ayKey = b.id + "|" + c;
            const t3 = kayHucre("kod", y.kodK, td_ => {
                td_.appendChild(elYap("div", "pf-kay-gerekce", (y.kk || {}).n || ""));
            }, "Kod bu dönüşümde öneri vermedi.");
            const dmYok = y.dmGecersiz && y.dmKayit.yazmadi ? "Dil modeli bu dönüşüm için karar yazmadı; kodun önerisi geçerli."
                : y.dmGecersiz ? "Dil modeli «" + (y.dmKayit.istenen === "uret" ? "Üret" : "Üretme") + "» dedi ama nedenini yazmadı" + (y.dmKayit.sayi ? " (gerekçesine ölçüm sayısı yazdığı için gösterilmiyor)" : "") + ". Koddan ayrılan karar gerekçesiz kabul edilmez; kodun önerisi geçerli."
                : y.o.kaynak === "sohbet" ? "Sohbette eklendi; dil modelinin bu grup için ayrı kararı yok."
                : y.o.dm_yok ? "Dil modelinden karar alınamadı; kodun önerisi seçili geldi."
                : "Dil modeli kararı yok; kodun önerisi geçerli.";
            const t4 = kayHucre("dm", y.dmK, td_ => {
                const g_ = elYap("div", "pf-kay-gerekce pf-kay-uclu");
                const k_ = y.dmKayit;
                const parca = (ad_, metin_) => { if (!metin_) return; const s_ = elYap("div", "pf-kay-parca"); s_.append(elYap("b", "", ad_ + ": "), elYap("span", "", tireSade(metin_))); g_.appendChild(s_); };
                if (!k_) g_.appendChild(elYap("div", "pf-kay-parca gl-dm-ortuk", y.kodK === false ? "Kodla aynı görüşte; ayrı gerekçe yazmadı." : "Bu dönüşümü seçmedi; gerekçe yazmadı."));
                else {
                    parca("Anlam", k_.anlam);
                    parca("Sonuç", k_.sonuc);
                    if (k_.sayi) g_.appendChild(elYap("div", "pf-kay-parca gl-dm-sayi", "Gerekçesine ölçüm sayısı yazdığı için o cümle gösterilmiyor; sayılar yalnız kodun ölçümünden gelir."));
                    if (k_.dustu) g_.appendChild(elYap("div", "pf-kay-parca gl-dm-sayi", "«Üret» dedi ama gereken değeri (eşik, aralık ya da segment) geçerli vermedi; üretilmiyor."));
                    if (!k_.anlam && !k_.sonuc && !k_.sayi && !k_.dustu) g_.appendChild(elYap("div", "pf-kay-parca gl-dm-ortuk", "Gerekçe verilmedi."));
                }
                td_.appendChild(g_);
            }, dmYok);
            const t5 = elYap("td", "pf-secim-hucre");
            const grup = elYap("div", "pf-karar");
            grup.setAttribute("role", "group");
            grup.setAttribute("aria-label", b.ad + " seçimi");
            const dU = elYap("button", "pf-karar-btn pf-karar-tut" + (y.secili ? " secili" : ""), "Üret");
            const dY = elYap("button", "pf-karar-btn pf-karar-cikar" + (y.secili ? "" : " secili"), "Üretme");
            dU.type = dY.type = "button";
            dU.disabled = dY.disabled = kilit;
            dU.setAttribute("aria-pressed", y.secili ? "true" : "false");
            dY.setAttribute("aria-pressed", y.secili ? "false" : "true");
            dU.onclick = () => {
                if (kart.classList.contains("kilitli") || y.secili) return;
                if (!adimUret(b, c)) { GL_ADIM.ayrinti.add(ayKey); GL_ACIK.add(b.id); GL_ADIM.degerGerek = ayKey; adimCiz(); return; }
                tumunuCiz();
            };
            dY.onclick = () => { if (kart.classList.contains("kilitli") || !y.secili) return; kodCikar(b, c); tumunuCiz(); };
            grup.append(dU, dY);
            t5.appendChild(grup);
            const durumMetni = y.secili
                ? ftBinlik(kolonSayisi(b, [c], karar[b.id].haric)) + " kolon" + paramMetni(c, karar[b.id].param)
                : "";
            const kaynakM = (y.dmK !== null && y.secili === y.dmK) ? "dil modelinin kararı" + (y.kodK === y.dmK ? " (kodla aynı)" : "")
                : (y.kodK !== null && y.secili === y.kodK) ? "kodun önerisi" : "sizin seçiminiz";
            const alt5 = elYap("div", "pf-secim-kaynak" + (y.secili !== y.onerili ? " farkli" : (y.dmK !== null && y.secili === y.dmK ? " dm" : "")),
                [durumMetni, "Seçili: " + kaynakM].filter(Boolean).join(" · "));
            if (alt5.textContent) t5.appendChild(alt5);
            const ay = elYap("button", "dg-toplu-btn gl-ad-ayrinti-btn", GL_ADIM.ayrinti.has(ayKey) ? "Ayrıntıyı Kapat" : "Ayrıntı");
            ay.type = "button";
            ay.title = "Grubun kolonları, bütün dönüşümleri, kolon kolon seçim ve parametre girişi.";
            ay.onclick = () => {
                if (GL_ADIM.ayrinti.has(ayKey)) GL_ADIM.ayrinti.delete(ayKey);
                else { GL_ADIM.ayrinti.add(ayKey); GL_ACIK.add(b.id); }
                adimCiz();
            };
            t5.appendChild(ay);
            const orn = elYap("button", "dg-toplu-btn gl-ad-ornek-btn", GL_ADIM.ornek.has(ayKey) ? "Örnekleri Kapat" : "Örnek Satırlar");
            orn.type = "button";
            orn.title = "Train'den birkaç satırda kaynak değerleri ve kodun ürettiği değeri yan yana gösterir; hesabı gözle doğrulayabilirsiniz.";
            orn.onclick = () => {
                if (GL_ADIM.ornek.has(ayKey)) GL_ADIM.ornek.delete(ayKey);
                else { GL_ADIM.ornek.add(ayKey); ornekIste(b, c); }
                adimCiz();
            };
            t5.appendChild(orn);
            r.append(t1, t2, t3, t4, t5);
            bb.appendChild(r);
            if (GL_ADIM.ornek.has(ayKey)) {
                ornekIste(b, c);
                const or_ = elYap("tr", "gl-ad-birim-ayrinti gl-ad-ornek-satir");
                const otd = elYap("td");
                otd.colSpan = 5;
                otd.appendChild(ornekKutusu(b, c));
                or_.appendChild(otd);
                bb.appendChild(or_);
            }
            if (GL_ADIM.ayrinti.has(ayKey)) {
                const ar = elYap("tr", "gl-ad-birim-ayrinti");
                const atd = elYap("td");
                atd.colSpan = 5;
                if (GL_ADIM.degerGerek === ayKey) {
                    atd.appendChild(elYap("div", "gl-ad-deger-gerek", "Bu dönüşüm bir değer ister (eşik, aralık ya da segment kolonu). Aşağıdaki grup kutusunda değeri girip «Ekle» deyin."));
                    GL_ADIM.degerGerek = "";
                }
                atd.appendChild(birimSatiri(b));
                ar.appendChild(atd);
                bb.appendChild(ar);
            }
        });
        if (!satirlar.length) {
            const r = elYap("tr"), t_ = elYap("td", "gl-not", q ? "Aramayla eşleşen grup yok." : "Gösterilecek grup yok.");
            t_.colSpan = 5; r.appendChild(t_); bb.appendChild(r);
        }
        bt.appendChild(bb);
        const bsar = elYap("div", "pf-ic-kap pf-karar-kap gl-ad-birim-sar");
        bsar.appendChild(bt);
        kutu.appendChild(bsar);
        if (satirlar.length > sinir) {
            const dv = elYap("button", "dg-toplu-btn gl-ad-devam", "Sonraki " + ftBinlik(Math.min(BIRIM_SAYFA, satirlar.length - sinir)) + " grup (kalan " + ftBinlik(satirlar.length - sinir) + ")");
            dv.type = "button";
            dv.onclick = () => { GL_ADIM.sayfa[c] = sinir + BIRIM_SAYFA; adimCiz(); };
            kutu.appendChild(dv);
        }
        td.appendChild(kutu);
        dr.appendChild(td);
        return dr;
    }

    /* Dördüncü adım: adım adım özet tablosu ve öneriye dönüş. */
    function ozetTabloCiz(oz, topKol, kilit) {
        ozetTablo.textContent = "";
        const t = elYap("table", "dg-tablo gl-ozet-adim");
        const th = elYap("thead"), hr = elYap("tr");
        ["Adım", "Seçili Dönüşüm", "Kolon Grubu", "Yeni Kolon", "Öneriden Fark", ""].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
        th.appendChild(hr); t.appendChild(th);
        const tb = elYap("tbody");
        let cikT = 0, eklT = 0;
        [1, 2, 3].forEach(a => {
            const x = oz[a], r = elYap("tr");
            cikT += x.cik; eklT += x.ekl;
            r.append(elYap("td", "pf-kolon-ad", "Adım " + a + ": " + ADIMLAR[a - 1].ad), elYap("td", "", ftBinlik(x.d) + " / " + ftBinlik(x.uyg)),
                     elYap("td", "", ftBinlik(x.b)), elYap("td", "gl-ozet-kolon", ftBinlik(x.kol)),
                     elYap("td", x.cik || x.ekl ? "gl-ad-fark" : "", x.cik || x.ekl
                        ? [x.cik ? ftBinlik(x.cik) + " çıkarıldı" : "", x.ekl ? ftBinlik(x.ekl) + " eklendi" : ""].filter(Boolean).join(", ") : "Öneriyle aynı"));
            const gt = elYap("td", "");
            const gb = elYap("button", "dg-toplu-btn", "Adıma Git");
            gb.type = "button";
            gb.onclick = () => adimaGit(a);
            gt.appendChild(gb);
            r.appendChild(gt);
            tb.appendChild(r);
        });
        const tr_ = elYap("tr", "gl-ozet-toplam");
        tr_.append(elYap("td", "pf-kolon-ad", "Toplam"), elYap("td", "", ftBinlik(oz[1].d + oz[2].d + oz[3].d)), elYap("td", "", ""),
                   elYap("td", "gl-ozet-kolon", ftBinlik(topKol)), elYap("td", "", ""), elYap("td", "", ""));
        tb.appendChild(tr_);
        t.appendChild(tb);
        ozetTablo.appendChild(t);
        /* ÜRETİLECEK KOLONLARIN LİSTESİ: her satır üretilecek bir kolon
           (adım, dönüşüm, birim, kodun ölçümü, öneren). Kolon adları kolon
           ölçümünden gelir; ölçümü olmayan dönüşüm (eşik, iş kuralı
           aralıkları) kolon sayısıyla tek satırdır. Kapalı gelir. */
        Object.assign(suz, { tip: "", durum: "uret", kod: "", oneren: "" });
        ara.value = "";
        const kolonlar_ = planKolonlari("");
        const toplamK = kolonlar_.reduce((t_, x) => t_ + (x.r ? 1 : Number(x.n) || 0), 0);
        const ld = document.createElement("details");
        ld.className = "gl-ozet-liste";
        ld.open = !!GL_ADIM.liste;
        ld.addEventListener("toggle", () => { GL_ADIM.liste = ld.open; });
        const lb = document.createElement("summary");
        lb.append(elYap("b", "", "Üretilecek kolonların listesi"), elYap("span", "gl-not", " " + ftBinlik(toplamK) + " kolon: adı, adımı, dönüşümü, grubu, kodun ölçümü ve öneren."));
        ld.appendChild(lb);
        const lic = elYap("div", "gl-ozet-liste-ic");
        const lara = document.createElement("input");
        lara.type = "search";
        lara.className = "gl-ara gl-ozet-liste-ara";
        lara.placeholder = "Kolon, grup ya da dönüşüm adında ara";
        lara.value = GL_ADIM.listeAra || "";
        const lsay = elYap("span", "gl-not", "");
        const lust = elYap("div", "gl-ozet-liste-ust");
        lust.append(lara, lsay);
        const lsar = elYap("div", "gl-dg-liste");
        const lt = elYap("table", "dg-tablo gl-ozet-liste-tablo");
        const lth = elYap("thead"), lhr = elYap("tr");
        ["Üretilecek Kolon", "Adım", "Dönüşüm", "Kolon Grubu", "Kodun Ölçümü", "Öneren"].forEach(b_ => lhr.appendChild(elYap("th", "", b_)));
        lth.appendChild(lhr); lt.appendChild(lth);
        const ltb = elYap("tbody");
        lt.appendChild(ltb);
        lsar.appendChild(lt);
        const ldevam = elYap("button", "dg-toplu-btn gl-ad-devam", "");
        ldevam.type = "button";
        const LISTE_SAYFA = 300;
        let lsinir = LISTE_SAYFA;
        const listeYaz = () => {
            GL_ADIM.listeAra = lara.value;
            const q_ = lara.value.trim().toLocaleLowerCase("tr");
            const gor = !q_ ? kolonlar_ : kolonlar_.filter(x => ((x.r ? x.r[0] : "") + " " + x.b.ad + " " + kodAdi(x.c)).toLocaleLowerCase("tr").includes(q_));
            ltb.textContent = "";
            gor.slice(0, lsinir).forEach(x => {
                const tr2 = elYap("tr", x.durum === "eklenen" ? "pf-farkli" : "");
                tr2.appendChild(elYap("td", "gl-dg-kolon", x.r ? x.r[0] : ftBinlik(x.n) + " kolon (adı üretimde belli olur)"));
                tr2.appendChild(elYap("td", "", "Adım " + x.a));
                tr2.appendChild(elYap("td", "", kodAdi(x.c) + paramMetni(x.c, karar[x.b.id].param)));
                tr2.appendChild(elYap("td", "", x.b.ad));
                const ot = elYap("td", "gl-ad-olcum");
                if (x.r) {
                    const dgr = kolonDegerlendir(x.r);
                    ot.appendChild(elYap("div", "gl-ad-deger " + dgr[0], dgr[1]));
                    ot.appendChild(elYap("div", "gl-ad-olcum-alt", "IV " + sayiYaz(x.r[1], 3) + (x.r[2] !== null && x.r[2] !== undefined ? " · kaynağa göre " + artisYaz(x.r[2]) : "")));
                } else ot.appendChild(elYap("div", "gl-ad-deger", "Ölçülmedi"));
                tr2.appendChild(ot);
                tr2.appendChild(elYap("td", "", x.oneren));
                ltb.appendChild(tr2);
            });
            if (!gor.length) { const r0 = elYap("tr"), t0 = elYap("td", "gl-not", q_ ? "Aramayla eşleşen kolon yok." : "Üretilecek kolon yok."); t0.colSpan = 6; r0.appendChild(t0); ltb.appendChild(r0); }
            lsay.textContent = q_ ? ftBinlik(gor.length) + " satır eşleşti" : "";
            ldevam.hidden = gor.length <= lsinir;
            ldevam.textContent = "Sonraki " + ftBinlik(Math.min(LISTE_SAYFA, gor.length - lsinir)) + " satır (kalan " + ftBinlik(Math.max(0, gor.length - lsinir)) + ")";
        };
        lara.oninput = () => { lsinir = LISTE_SAYFA; listeYaz(); };
        ldevam.onclick = () => { lsinir += LISTE_SAYFA; listeYaz(); };
        listeYaz();
        lic.append(lust, lsar, ldevam);
        ld.appendChild(lic);
        ozetTablo.appendChild(ld);
        if (!kilit && (cikT || eklT)) {
            const gs = elYap("div", "gl-ozet-geri");
            gs.appendChild(elYap("span", "", "Öneriden " + [cikT ? ftBinlik(cikT) + " seçim çıkarıldı" : "", eklT ? ftBinlik(eklT) + " seçim eklendi" : ""].filter(Boolean).join(", ") + "."));
            const gb = elYap("button", "dg-toplu-btn", "Hepsini Önerilere Döndür");
            gb.type = "button";
            gb.onclick = () => geriBtn.onclick();
            gs.appendChild(gb);
            ozetTablo.appendChild(gs);
        }
    }

    /* ---- Alt: özet ve onay ---- */
    const alt = elYap("div", "pf-karar-alt");
    const ozetEl = elYap("div", "pf-karar-ozet");
    alt.appendChild(ozetEl);
    let btn = null;
    if (!kilitli) {
        btn = elYap("button", "secim-onay", "Kararları Onayla ve Üret");
        btn.type = "button";
        btn.onclick = () => {
            if (mesgul || btn.disabled) return;
            kart.classList.add("kilitli");
            btn.hidden = true;
            btn.disabled = true;
            tumunuCiz();
            geriAlKilit = () => { kart.classList.remove("kilitli"); btn.hidden = false; btn.disabled = false; tumunuCiz(); };
            const n = birimler.filter(b => (karar[b.id].sec || []).length).length;
            const kol = birimler.reduce((t, b) => t + kolonSayisi(b, karar[b.id].sec, karar[b.id].haric), 0);
            gonder(ftBinlik(n) + " grupta " + ftBinlik(kol) + " kolon üretilsin", false,
                   { dogrulama: { adim: "kural", karar: JSON.parse(JSON.stringify(karar)) } });
        };
        alt.appendChild(btn);
    }
    /* Özet cümlesi ve onay düğmesi adımların hemen altında (günlük ve sohbetten önce). */
    kart.insertBefore(alt, gunlukEl);

    /* Her değişiklik sunucuya yazılır (kısa gecikmeyle): model türü
       değişince, kart yeniden çizilince ya da sayfa yenilenince seçimler
       kaybolmaz. */
    let kayitZaman = null, ilkCizim = true;
    const kararKaydet = () => {
        if (kilitli || kart.classList.contains("kilitli")) return;
        clearTimeout(kayitZaman);
        kayitZaman = setTimeout(() => {
            fetch(getWebAppBackendUrl("geleneksel_karar_kaydet"), {
                method: "POST", headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ oturum_id: OTURUM_ID, karar: karar })
            }).catch(() => { /* bir sonraki değişiklikte yeniden denenir */ });
        }, 600);
    };
    /* sessiz: yalnız yeniden çizim (kolon ölçümleri geldi); karar kaydedilmez,
       değişiklik günlüğüne yazılmaz. */
    function tumunuCiz(geriAlindi, sessiz) {
        if (!ilkCizim && !sessiz) kararKaydet();
        if (!ilkCizim && !geriAlindi && !sessiz) gunlukFark();
        ilkCizim = false;
        /* Önerilen ve seçili dönüşümlerin kolon ölçümleri eksikse istenir.
           Ölçüm gelince: ölçümü beklenirken eklenen dönüşümlerde yeni bilgi
           taşımayan kolonlar dışarıda bırakılır (kullanıcı tek tek değiştirebilir). */
        kolonIste(eksikKolonlar(), () => {
            let degisti = false;
            Array.from(haricBekleyen).forEach(a => {
                const i = a.indexOf("|"), id = a.slice(0, i), c = a.slice(i + 1);
                const b = birimHarita[id];
                if (!b || !kolSatir(id, c)) return;
                haricBekleyen.delete(a);
                if (!karar[id].sec.includes(c)) return;
                const h = varsayilanHaric(b, c);
                if (h && h.length) { karar[id].haric[c] = h; degisti = true; }
            });
            if (degisti) { oncekiKarar = JSON.parse(JSON.stringify(karar)); kararKaydet(); }
            tumunuCiz(false, true);
        });
        gunlukYaz();
        katalogCiz();
        const uyg = birimler.filter(b => (karar[b.id].sec || []).length).length;
        const kol = birimler.reduce((t, b) => t + kolonSayisi(b, karar[b.id].sec, karar[b.id].haric), 0);
        const dm = Object.values(oneri).filter(o => o.kaynak === "dil modeli" || o.kaynak === "sohbet").length;
        const sorulan = Object.values(oneri).filter(o => o.kaynak !== "secenek yok").length;
        const fk = birimler.filter(b => farkli(b.id)).length;
        karoEl.birim.textContent = ftBinlik(birimler.length);
        karoEl.uyg.textContent = ftBinlik(uyg);
        karoEl.kolon.textContent = ftBinlik(kol);
        karoEl.dm.textContent = ftBinlik(dm) + " / " + ftBinlik(sorulan);
        let onerilenD = 0, seciliD = 0, cikD = 0, eklD = 0;
        birimler.forEach(b => {
            const os = new Set((oneri[b.id] || {}).sec || []), ks = new Set(karar[b.id].sec || []);
            onerilenD += os.size; seciliD += ks.size;
            os.forEach(c => { if (!ks.has(c)) cikD++; }); ks.forEach(c => { if (!os.has(c)) eklD++; });
        });
        karoEl.fark.textContent = ftBinlik(onerilenD) + " / " + ftBinlik(seciliD);
        karoEl.fark.parentNode.title = ftBinlik(cikD) + " dönüşüm çıkarıldı, " + ftBinlik(eklD) + " eklendi. Tıklayın: Üretim Planı, öneriden farklı satırlar.";
        ozetEl.textContent = (kilitli ? "Onaylanan: " : "") + ftBinlik(uyg) + " grupta "
            + ftBinlik(kol) + " yeni kolon; önerilen " + ftBinlik(onerilenD) + " dönüşümden " + ftBinlik(cikD) + " tanesi çıkarıldı, "
            + ftBinlik(eklD) + " dönüşüm eklendi" + (fk ? " (" + ftBinlik(fk) + " grupta öneriden farklı)." : ".");
        geriBtn.disabled = kart.classList.contains("kilitli");
        adimCiz();
        if (izgara.isConnected) listeCiz();
    }
    tumunuCiz();
    if (blok && blok._yer) { blok._yer.replaceWith(kart); return; }
    (adimKabiAl(blok) || sohbetEl).appendChild(kart);
}

/* ==================== 02.1 Kontrol eşikleri formu ====================
   Profil çıkarılmadan önce eşikler sorulur: her kontrolün eşiği,
   değiştirilebilir kutuda; önerilen değer yanında. Kontrol hücresinde
   kısa açıklama ve neden önemli olduğu; Ölçüt (ne zaman yakalanır,
   kapsam, örnek), Yakalanırsa (kolona ne olur) ve Neden Bu Değer
   (önerilen değerin gerekçesi) ayrı sütunlarda, balonsuz. Önerilenden farklı
   satır vurgulanır. Gönderim: {"dogrulama": {"adim": "veri_profili",
   "esikler": {anahtar: ekrandaki sayı}}}. Kilitli halde (onaylandı ya da
   yenileme) kutular salt okunur. */
function pfEsikSayi(metin) {
    const t = String(metin == null ? "" : metin).trim().replace("%", "").replace(/\s+/g, "");
    if (!t) return NaN;
    /* Türkçe yazım: 1.000 binlik, 0,5 ondalık. */
    const sade = t.indexOf(",") >= 0 ? t.replace(/\./g, "").replace(",", ".")
        : (/^\d{1,3}(\.\d{3})+$/.test(t) ? t.replace(/\./g, "") : t);
    return /^-?\d+(\.\d+)?$/.test(sade) ? Number(sade) : NaN;
}

function pfEsikYaz(v) {
    const n = Number(v);
    if (!isFinite(n)) return "";
    return Number.isInteger(n) ? String(n) : String(n).replace(".", ",");
}

function profilEsikKartiEkle(alan, blok) {
    const kart = elYap("div", "secim-kart pf-kart pf-esik-kart");
    const kilitli = !!alan.kilitli || !!(blok && blok.kilit);
    if (kilitli) kart.classList.add("kilitli");

    const bas = elYap("div", "pf-bas");
    bas.appendChild(elYap("b", "pf-baslik", kilitli ? "Onaylanan Kontrol Eşikleri" : "Kontrol Eşikleri"));
    bas.appendChild(bolmeBilgiSimgesi(
        "Her kolon bu kontrollerden geçer. Eşik bir sınırdır: kolon bu sınırı aşarsa o kurala "
        + "«yakalanır». Sınırlar önerilen değerle dolu gelir; değiştirirseniz kontrol sizin "
        + "değerinizle yapılır.\n\n"
        + "Yakalanan kolona ne olacağı «Yakalanırsa» sütununda yazar:\n\n"
        + "**Üretime girmez:** kolon sonraki adımlarda kullanılmaz.\n\n"
        + "**Çözüm önerilir:** kolon olduğu gibi kullanılmaz; yerine geçecek yeni bir kolon önerilir "
        + "(değerleri gruplamak ya da «dolu mu, boş mu» kolonu gibi). Seçerseniz o kullanılır.\n\n"
        + "**Düzeltme önerilir:** kolon kullanılır; içindeki hatalı değerler için bir düzeltme önerilir.\n\n"
        + "**Kararınıza bırakılır:** kolonu tutmak ya da çıkarmak size sorulur; sistem bir öneri de verir.\n\n"
        + "**Bilgi için gösterilir:** bir şey değiştirilmez, yalnız dikkatinize sunulur.\n\n"
        + "Yüzdeler yüzde olarak yazılır (99 yazarsanız %99). Küsurat için virgül kullanılabilir.",
        "Kontrol Eşikleri"));
    kart.appendChild(bas);
    if (alan.kontroller)
        kart.appendChild(elYap("div", "pf-not", "Her kolon aşağıdaki kontrollerden geçer. Her kuralın yanında "
            + "neye baktığı, neden sorun olduğu, bir örnek, kolon yakalanırsa ne olacağı ve sınırı (eşik) yazar. Sınırlar önerilen "
            + "değerle dolu gelir; bir şey değiştirmeden onaylayabilirsiniz. «Üretime girmez», kolonun sonraki "
            + "adımlarda kullanılmayacağı demektir."));
    /* SAYIM: toplam kontrol, altındaki kural ve ayarlanabilir sınır sayısı. */
    if (alan.sayim) {
        const sy = alan.sayim;
        const st = elYap("div", "pf-not pf-ek-sayim");
        metinYaz(st, "Aşağıda bütün kontroller ve kuralları yer alır: toplam **" + sy.kontrol + " kontrol**, bunların "
            + "altında **" + sy.kural + " kural**. Numaralı başlık kontroldür; altındaki satırlar o kontrolün "
            + "kurallarıdır. **" + sy.esik + " sınır** ayarlanabilir; ayarlanacak sınırı olmayan kuralın "
            + "satırında «eşik yok» yazar, o kural da çalışır.");
        kart.appendChild(st);
    }
    const hataEl = elYap("div", "pf-esik-hata");
    hataEl.hidden = !alan.hata;
    hataEl.textContent = alan.hata || "";
    kart.appendChild(hataEl);

    /* DÜZEN: her kontrol bir kart; içinde o kontrolün kuralları (eşiği olan
       ve olmayan), eşikli kuralın altında onun öneri eşikleri (↳, içeride).
       Satır: Kural · Neye bakıyor · Yakalanırsa · Eşik · Önerilen (değer ve
       nereden geldiği: bu veriden ya da sabit kural). Eşiği olmayan
       kontroller en altta tek satır. */
    const girisler = [];
    const esikHarita = {};
    (alan.satirlar || []).forEach(r => { esikHarita[r.anahtar] = r; });
    const kontroller = alan.kontroller || (alan.satirlar || []).map((r, i) => ({
        no: i + 1, ad: r.kontrol, kisa: "", kurallar: [{ ad: r.kontrol, esik: r.anahtar, oneri: [] }] }));
    const govde = elYap("div", "pf-ek-govde");
    /* Sütun başlıkları her kontrolün kendi tablosunun üstünde. */
    const sutunBas = () => {
        const sb = elYap("div", "pf-ek-bas");
        ["Kural", "Neye bakıyor", "Yakalanırsa", "Eşik", "Önerilen"].forEach(t => sb.appendChild(elYap("span", "", t)));
        return sb;
    };
    const cumle = t => { t = String(t || "").trim(); return t && !/[.!?]$/.test(t) ? t + "." : t; };
    /* SATIR: açıklama i balonunda değil, satırın içinde. «Neye bakıyor»:
       nedir, neden sorun, kapsam, örnek. «Yakalanırsa»: renkli etiket ve
       altında ne olacağı. p: açıklama parçaları (nedir, onemli, kapsam,
       ornek, yakalanirsa, esik_ne). */
    const kuralSatiri = (ad, p, sonuc, r, ic, yedek) => {
        p = p || {};
        const sat = elYap("div", "pf-ek-kural" + (ic ? " ic" : ""));
        const adEl = elYap("div", "pf-ek-ad");
        adEl.appendChild(elYap("span", "", ad));
        sat.appendChild(adEl);
        const olEl = elYap("div", "pf-ek-olcut");
        olEl.appendChild(elYap("div", "", cumle(p.nedir || yedek)));
        [["Neden sorun: ", p.onemli], ["Kapsam: ", p.kapsam], ["Örnek: ", p.ornek]].forEach(x => {
            if (!x[1]) return;
            const d = elYap("div", "pf-ek-ornek");
            d.appendChild(elYap("b", "", x[0]));
            d.appendChild(document.createTextNode(cumle(x[1])));
            olEl.appendChild(d);
        });
        sat.appendChild(olEl);
        const sonEl = elYap("div", "pf-ek-sonuc-h");
        sonEl.appendChild(elYap("div", "pf-ek-sonuc pf-esik-sonuc-" + (ic ? "karar" : pfSonucSinifi(sonuc)),
                                ic ? "Yalnız sistemin önerisini değiştirir; karar sizde" : (sonuc || "")));
        const ayr = ic ? "" : (p.yakalanirsa || p.esik_ne || "");
        /* Ayrıntı etiketi tekrar ediyorsa («Üretime girmez») yazılmaz. */
        const duz = t => String(t || "").toLocaleLowerCase("tr").replace(/[.\s]+$/, "");
        if (ayr && duz(ayr) !== duz(sonuc)) sonEl.appendChild(elYap("div", "pf-ek-ornek", cumle(ayr)));
        sat.appendChild(sonEl);
        const td = elYap("div", "pf-ek-deger");
        const onr = elYap("div", "pf-ek-onerilen");
        if (!r) {
            td.appendChild(elYap("span", "pf-ek-yok", "eşik yok"));
            onr.textContent = "–";
            sat.append(td, onr);
            return sat;
        }
        const kutu = elYap("span", "pf-esik-kutu");
        kutu.appendChild(elYap("span", "pf-esik-birim on", r.birim === "yuzde" ? "%" : ""));
        const g = document.createElement("input");
        g.type = "text";
        g.inputMode = "decimal";
        g.className = "pf-esik-giris";
        g.value = pfEsikYaz(r.deger);
        g.setAttribute("aria-label", ad + " eşiği");
        g.disabled = kilitli;
        kutu.appendChild(g);
        kutu.appendChild(elYap("span", "pf-esik-birim son",
                               r.birim === "puan" || r.birim === "kat" ? r.birim_adi
                               : (r.birim === "sayi" && /satir|satır/i.test(r.anlam || "") ? "satır" : "")));
        td.appendChild(kutu);
        const uyari = elYap("div", "pf-esik-uyari");
        uyari.hidden = true;
        td.appendChild(uyari);
        onr.appendChild(elYap("b", "", r.varsayilan_metni || pfEsikYaz(r.varsayilan)));
        if (r.dayanak) onr.appendChild(elYap("span", "pf-ek-dayanak", r.dayanak));
        const ger = (r.parca || {}).gerekce;
        if (ger) onr.title = String(ger).replace(/\*\*/g, "");
        sat.append(td, onr);
        const denetle = () => {
            const v = pfEsikSayi(g.value);
            let mesaj = "";
            if (!isFinite(v)) mesaj = "Sayı yazın";
            else if (v < Number(r.en_az) || v > Number(r.en_cok))
                mesaj = pfEsikYaz(r.en_az) + " ile " + pfEsikYaz(r.en_cok) + " arasında olmalı";
            uyari.textContent = mesaj;
            uyari.hidden = !mesaj;
            sat.classList.toggle("hatali", !!mesaj);
            sat.classList.toggle("degisti", !mesaj && Math.abs(v - Number(r.varsayilan)) > 1e-9);
            return { ok: !mesaj, v: v };
        };
        g.addEventListener("input", () => { denetle(); ozetYaz(); });
        girisler.push({ r: r, g: g, denetle: denetle });
        return sat;
    };
    /* DÜZEN: başlık (en solda, kutunun dışında) → sütun başlıkları →
       kuralların tablosu. Bir kuralın öneri eşikleri o kuralla aynı
       grupta: altında «… kuralının öneri eşikleri» ara başlığı ve içeride. */
    /* GENEL AYAR: birden çok kontrolün kullandığı istatistik eşiği
       (Tesadüf olasılığı) kontrollerden önce, kendi bölümünde. */
    if ((alan.genel || []).some(a => esikHarita[a])) {
        const bolum = elYap("section", "pf-ek-bolum");
        const kb = elYap("div", "pf-ek-kbas");
        /* Genel ayar da numaralı (1): üç kuralın kolonu yakalayıp yakalamayacağını o belirler. */
        const gAd = (esikHarita[alan.genel[0]] || {}).kontrol || "Genel ayar";
        kb.appendChild(elYap("b", "", (alan.genel_no ? alan.genel_no + ". " : "") + gAd));
        kb.appendChild(elYap("span", "", "Sistemin «bu şans eseri olabilir» deme sınırı; üç kural bununla karar verir"));
        bolum.appendChild(kb);
        const kk = elYap("div", "pf-ek-kontrol");
        kk.appendChild(sutunBas());
        alan.genel.forEach(a => {
            const r = esikHarita[a];
            if (!r) return;
            const grup = elYap("div", "pf-ek-grup");
            grup.appendChild(kuralSatiri(r.kontrol, r.parca, r.sonuc, r, false, r.anlam));
            kk.appendChild(grup);
        });
        bolum.appendChild(kk);
        govde.appendChild(bolum);
    }
    kontroller.forEach(k => {
        const bolum = elYap("section", "pf-ek-bolum");
        const kb = elYap("div", "pf-ek-kbas");
        kb.appendChild(elYap("b", "", k.no + ". " + k.ad));
        if (k.kisa) kb.appendChild(elYap("span", "", k.kisa));
        bolum.appendChild(kb);
        const kk = elYap("div", "pf-ek-kontrol");
        kk.appendChild(sutunBas());
        (k.kurallar || []).forEach(u => {
            const r = u.esik ? esikHarita[u.esik] : null;
            const olcut = u.olcut || (r ? r.anlam + (/(se|sa)$/.test(r.anlam || "") ? " kolon yakalanır" : "") : "");
            const grup = elYap("div", "pf-ek-grup" + ((u.oneri || []).length ? " oneri-var" : ""));
            grup.appendChild(kuralSatiri(u.ad, u.parca || (r && r.parca), u.sonuc || (r && r.sonuc), r, false, olcut));
            const oneriler = (u.oneri || []).map(o => esikHarita[o]).filter(Boolean);
            if (oneriler.length) {
                grup.appendChild(elYap("div", "pf-ek-alt-bas", "↳ Kolon «" + u.ad + "» kuralına takılırsa sistem "
                    + "size ne önersin? Aşağıdaki sınır yalnız bu öneriyi belirler; kararı yine siz verirsiniz."));
                oneriler.forEach(ro => grup.appendChild(
                    kuralSatiri(ro.oneri_ad || ro.kontrol, ro.parca, "", ro, true, ro.anlam)));
            }
            kk.appendChild(grup);
        });
        bolum.appendChild(kk);
        govde.appendChild(bolum);
    });
    const sar = elYap("div", "pf-tablo-sar");
    sar.appendChild(govde);
    kart.appendChild(sar);

    const alt = elYap("div", "pf-karar-alt");
    const ozetEl = elYap("div", "pf-karar-ozet");
    function ozetYaz() {
        const sonuc = girisler.map(x => x.denetle());
        const degisen = sonuc.filter((x, i) => x.ok && Math.abs(x.v - Number(girisler[i].r.varsayilan)) > 1e-9).length;
        const hatali = sonuc.filter(x => !x.ok).length;
        ozetEl.textContent = hatali
            ? ftBinlik(hatali) + " eşik hatalı; düzeltmeden devam edilemez."
            : (degisen ? ftBinlik(degisen) + " eşik önerilenden farklı; kontroller bu değerlerle "
                         + (kilitli ? "yapıldı." : "yapılır.")
                       : (kilitli ? "Kontroller önerilen eşiklerle yapıldı." : "Bütün eşikler önerilen değerde."));
        ozetEl.classList.toggle("hatali", !!hatali);
        return { hatali: hatali, degisen: degisen };
    }
    alt.appendChild(ozetEl);
    if (!kilitli) {
        const dugmeler = elYap("div", "pf-esik-dugmeler");
        const vars = elYap("button", "dg-toplu-btn", "Önerilenlere Dön");
        vars.type = "button";
        vars.onclick = () => {
            if (kart.classList.contains("kilitli")) return;
            girisler.forEach(x => { x.g.value = pfEsikYaz(x.r.varsayilan); });
            ozetYaz();
        };
        const btn = elYap("button", "secim-onay", alan.buton || "Eşikleri Onayla ve Profili Çıkar");
        btn.type = "button";
        btn.onclick = () => {
            if (mesgul || btn.disabled) return;
            const oz = ozetYaz();
            if (oz.hatali) { const ilk = girisler.find(x => !x.denetle().ok); if (ilk) ilk.g.focus(); return; }
            const esikler = {};
            girisler.forEach(x => { esikler[x.r.anahtar] = x.denetle().v; });
            kart.classList.add("kilitli");
            girisler.forEach(x => { x.g.disabled = true; });
            dugmeler.hidden = true;
            geriAlKilit = () => {
                kart.classList.remove("kilitli");
                girisler.forEach(x => { x.g.disabled = false; });
                dugmeler.hidden = false;
            };
            const ozet = oz.degisen ? ftBinlik(oz.degisen) + " eşik değiştirilerek onaylandı"
                                    : "Eşikler varsayılan değerlerle onaylandı";
            gonder(ozet, false, { dogrulama: { adim: alan.adim || "profil_ayar", esikler: esikler } });
        };
        dugmeler.append(vars, btn);
        alt.appendChild(dugmeler);
    }
    kart.appendChild(alt);
    ozetYaz();

    (adimKabiAl(blok) || sohbetEl).appendChild(kart);
}

/* Kart aciklamasi KARTIN ICINDE DUZ METIN olarak duruyor. */
/* ==================== 01.1 KAYNAK TABLOLAR SAYFASI ====================
   «Kaynak Tablolar Mevcut» seçilince tablolar sohbet kartında değil AYRI BİR SAYFADA toplanır
   (sunucu: fe_agent/kaynak_sayfa.py, uç: /kaynak_islem). Tablo eklenince İLK 20 SATIRI gösterilir (tabloyu baştan
   sona tarayan iş yok). SAYFA YALNIZ SOHBET KUTUSUNU KAPLAR (başlangıç
   seçiminin durduğu alan): sol bar, üstteki iş akışı barı ve İş Akışı bölmesi yerinde kalır. Bu sürümde: tablo ekleme / çıkarma, tablo başına
   kolon açıklamaları (sözlük verisi, elle, dil modeli), kaynak özeti (tablonun tamamından) ve rol.
   GİZLE: sayfayı YALNIZ GİZLER (hiçbir şey geri alınmaz, başlangıç seçimine DÖNÜLMEZ): alttaki akış görünür, karttaki
   «Kaynak Tablolar Sayfasını Aç» sayfayı bıraktığı gibi (açık sekme, yazılanlar) geri getirir. Baz tabloyla devam
   edilecekse «Başlangıç Seçimi» adımının «Geri Dön»üne basılır: akış o adıma döner, sayfa o zaman kalkar.
   Sayılar ve öneri metinleri sunucudan; burada üretilmez. */
let KAYNAK_SAYFA_ACIK = null;                 /* kurulu sayfa: { kapat, gizle, goster, gizli } */
const KAYNAK_SAYFA_BOYU = 50;           /* açıklama tablosunda bir sayfadaki kolon */

function kaynakSayfaKartiEkle(alan, blok) {
    const kart = elYap("div", "secim-kart kts-kart");
    const kilitli = !!(blok && blok.kilit);
    kart.appendChild(elYap("div", "secim-aciklama", kilitli
        ? "Kaynak tablolar onaylandı" + ((alan.secili || []).length ? ": " + alan.secili.join(", ") + "." : ".")
        : "Kaynak tablolar bu alanda açılan sayfada eklenir: tablolar, ilk satırları ve kolon açıklamaları. "
          + "Sayfayı gizlerseniz eklediğiniz her şey yerinde durur."));
    if (!kilitli) {
        const ac = elYap("button", "secim-onay", "Kaynak Tablolar Sayfasını Aç");
        ac.type = "button";
        ac.onclick = () => kaynakSayfasiAc(alan, kart);
        kart.appendChild(ac);
    } else {
        kart.classList.add("kilitli");
    }
    (adimKabiAl(blok) || sohbetEl).appendChild(kart);
    sohbetKaydir();
    if (!kilitli) kaynakSayfasiAc(alan, kart);
}
