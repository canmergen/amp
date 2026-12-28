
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

function kaynakSayfasiAc(alan, kart) {
    if (KAYNAK_SAYFA_ACIK) { KAYNAK_SAYFA_ACIK.goster(); return; }        /* (gizlenmişse bıraktığı gibi geri gelir) */
    const sayfa = elYap("div", "kts-sayfa");
    sayfa.setAttribute("role", "region");
    sayfa.setAttribute("aria-label", "Kaynak Tablolar");
    /* Sohbet kutusunun ızgara hücresine oturur (style.css: .kts-sayfa); alan bulunamazsa gövdeye, tam ekran. */
    const yuva = document.getElementById("sohbet-alani");

    let veri = null;                /* sunucunun alanı */
    const kol = {};                 /* tablo -> [{ad, tur, metin, kaynak}] */
    const gorunum = {};             /* tablo -> { acik, ara, eksik, sayfa } */
    const kartlar = {};             /* tablo -> { kok, bas, onz, acikBas, acikGovde } */
    const onz = {};                 /* tablo -> { durum: "yukleniyor" | "hazir" | "hata", veri: {kolonlar, satirlar, adet, istenen}, hata } */
    const onzSatir = {};            /* tablo -> istenen satır sayısı (seçenekler sunucudan: onizleme_secenek) */
    let onzSira = 0;                /* ilk satır isteklerinin sıra numarası (iptal edilen / eskiyen isteğin cevabı yok sayılır) */
    const onzGor = {};              /* tablo -> { arama, kolonAra, kolonSz: {kolon: süzgeç}, satirKol, yon }: çizimler arasında korunur */
    let yoklama = null, kapandi = false;

    /* ---- üst şerit ---- */
    const ust = elYap("div", "kts-ust");
    const ustSol = elYap("div", "kts-ust-sol");
    ustSol.appendChild(elYap("b", "kts-baslik", "Kaynak Tablolar"));
    ustSol.appendChild(elYap("span", "kts-alt-baslik", "Baz tabloyu oluşturacak tabloları ekleyin; her tablonun ilk satırlarını ve kolon açıklamalarını burada görürsünüz."));
    const kapatBtn = elYap("button", "dg-toplu-btn kts-kapat", "Gizle");
    kapatBtn.type = "button";
    kapatBtn.title = "Sayfayı gizle: eklediğiniz her şey yerinde durur, «Kaynak Tablolar Sayfasını Aç» ile geri gelir. Baz tabloyla devam etmek için «Başlangıç Seçimi» adımındaki «Geri Dön»e basın.";
    ust.append(ustSol, kapatBtn);

    const hataEl = elYap("div", "gl-olcum-uyari kts-hata");
    hataEl.setAttribute("role", "alert");
    hataEl.hidden = true;
    const hataYaz = m => { hataEl.textContent = ""; hataEl.hidden = !m; if (m) hataEl.append(elYap("b", "", "İşlem yapılamadı"), elYap("span", "", m)); };

    /* ---- tablo ekleme ---- */
    const ekle = elYap("div", "kts-ekle");
    /* SUNUCU ÖNERİLERİ: yazılan ad (en az 3 harf) veritabanı sunucusunda da aranır; bulunan tablolar AYNI açılır
       listede, veri setlerinin altında «sunucu» notuyla çıkar. Yazma durunca aranır; eski cevap yenisini ezmez. */
    let oneri = { metin: "", sonuc: [], durum: "" }, oneriZaman = null, oneriNo = 0;
    const oneriAd = r => r.sema + "." + r.tablo;
    const oneriBul = yazi => { const y = ftSade(yazi || ""); return y ? (oneri.sonuc.find(r => ftSade(oneriAd(r)) === y) || null) : null; };
    const combo = comboYap("Kaynak Tablo Ara", () => ekleDurumu(), "",
        { kaynak: alan.kaynak, asagi: true, haric: () => (veri ? veri.tablolar.map(t => t.ad) : []),
          ek: f => {
              const y = ftSade(f || "");
              if (y.replace(/\./g, "").length < 3) return [];
              const var_ = new Set(veri ? veri.tablolar.map(t => t.ad) : []);
              return oneri.sonuc.filter(r => !var_.has(r.ad) && ftSade(oneriAd(r)).includes(y)).slice(0, 40)
                  .map(r => ({ deger: oneriAd(r), not: "sunucu · " + r.baglanti }));
          },
          ekBilgi: () => oneri.durum === "ariyor" ? "Veritabanı sunucusunda aranıyor."
              : oneri.durum === "hazirlaniyor" ? "Sunucudaki tablo listesi hazırlanıyor; hazır olunca yazdıkça burada çıkacak. Şemasını biliyorsanız ŞEMA.TABLO yazın."
              : "",
          ekGecerli: y => !!oneriBul(y) });
    const ekleBtn = elYap("button", "secim-onay kts-ekle-btn", "Tabloyu Ekle");
    ekleBtn.type = "button";
    /* SUNUCUDA ARA: Dataiku'da veri seti olarak tanımlı olmayan, veritabanı sunucusundaki tablolar (ŞEMA.TABLO)
       kutuya yazılan metinle sunucunun kendi kataloğunda aranır; sonuçlar altta listelenir. */
    const sunucuBtn = elYap("button", "dg-toplu-btn kts-sunucu-btn", "Sunucuda Ara");
    sunucuBtn.type = "button";
    sunucuBtn.title = "Yazdığınız adı veritabanı sunucusundaki tablolarda ara (en az 3 harf; ŞEMA.TABLO da yazılabilir)";
    /* «TABLO EKLE» KARTI: başlık + arama kutusu + «Tabloyu Ekle» (asıl eylem) solda; yardımcı düğmeler sağda, hepsi aynı
       yükseklikte tek satırda. (Kutunun üstünde ayrı etiket satırı yok: başlık kartın kendisinde.) */
    ekle.append(elYap("b", "kts-ekle-bas", "Tablo Ekle"), combo.kok, ekleBtn, elYap("span", "kts-ekle-ara", ""), sunucuBtn);
    const sunucuKutu = elYap("div", "kts-bolum kts-sunucu");
    sunucuKutu.hidden = true;
    let sunucu = null;              /* { durum: "ariyor" | "hazir", metin, veri: {sonuc, fazla, baglanti_sayisi, hatalar, en_cok} } */
    /* LİSTEDE OLMAYAN AD DA EKLENEBİLİR (PROJE.TABLO biçiminde elle): liste eksik kalabilir; erişimi sunucu
       eklerken sınar ve erişilemiyorsa nedenini yazar. */
    const elleAd = () => /^[\p{L}\p{N}_.\-]{2,}$/u.test(combo.giris.value.trim());
    const sunucuMetni = () => combo.giris.value.trim().replace(/[^A-Za-z0-9_$#.]/g, "");
    const oneriAra = metin => {
        const no_ = ++oneriNo;
        fetch(getWebAppBackendUrl("kaynak_islem"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID, islem: "sunucu_ara", metin: metin, oneri: true })
        }).then(r => r.json()).catch(() => null).then(j => {
            if (kapandi || no_ !== oneriNo) return;
            const sn_ = (j && j.tamam && j.sunucu) || {};
            /* tablo listesi henüz hazır değilse (ilk okuma sürüyor) aynı metin kısa aralıkla yeniden sorulur */
            oneri = { metin: sn_.hazirlaniyor ? "" : metin, sonuc: sn_.sonuc || [], durum: sn_.hazirlaniyor ? "hazirlaniyor" : "hazir" };
            if (sn_.hazirlaniyor) { clearTimeout(oneriZaman); oneriZaman = setTimeout(() => { if (sunucuMetni() === metin) oneriAra(metin); }, 2500); }
            combo.tazele(); ekleDurumu();
        });
    };
    combo.giris.addEventListener("input", () => {
        clearTimeout(oneriZaman);
        const metin = sunucuMetni();
        if (metin.replace(/\./g, "").length < 3) { oneriNo++; oneri.durum = ""; return; }
        if (metin === oneri.metin && oneri.durum === "hazir") return;
        if (oneri.durum !== "hazirlaniyor") oneri.durum = "ariyor";
        combo.tazele();
        oneriZaman = setTimeout(() => oneriAra(metin), 200);
    });
    const ekleDurumu = () => {
        ekleBtn.disabled = !(combo.gecerli() || elleAd());
        sunucuBtn.disabled = sunucuMetni().replace(/\./g, "").length < 3 || !!(sunucu && sunucu.durum === "ariyor");
    };
    /* «Listeyi Yenile»: veri seti listesi sunucudaki önbellek atlanarak yeniden okunur. (Listeyle ilgili açıklama
       yazısı kaldırıldı; liste yüklenirken ya da okunamadığında durum açılır listenin içinde yazar.) */
    const yenileBtn = elYap("button", "dg-toplu-btn kts-yenile", "Listeyi Yenile");
    yenileBtn.type = "button";
    yenileBtn.title = "Veri seti listesini yeniden oku (yeni oluşturulan ya da yeni erişim verilen tablolar için)";
    yenileBtn.onclick = () => {
        yenileBtn.disabled = true;
        DATASET_DURUMU = "yukleniyor";
        datasetleriYukle(true).then(() => { yenileBtn.disabled = false; });
        istek("katalog_yenile");            /* sunucudaki tablo listesi de arka planda yeniden okunur */
        sozlukDosyaYukle(true);             /* klasörlerdeki sözlük dosyaları da */
    };
    ekle.appendChild(yenileBtn);

    const liste = elYap("div", "kts-liste");
    const bos = elYap("div", "gl-not kts-bos", "Henüz tablo eklenmedi. Yukarıdan arayıp ekleyin.");

    /* ---- SEKMELER: her tablo AYRI sekmede görünür (tek tek incelenir ve düzenlenir); en sonda «Birleştirme»
       sekmesi: tabloların hepsi orada, tek seferde birleştirilecek. ---- */
    const BIR = "#birlestirme";
    let secili = "", bekleyenSecim = "";
    const sekmeBar = elYap("div", "dg-sekmeler kts-sekmeler");
    sekmeBar.setAttribute("role", "tablist");
    sekmeBar.setAttribute("aria-label", "Kaynak tablolar");
    sekmeBar.hidden = true;
    const sekmeDugme = {};          /* tablo adı ya da BIR -> düğme */
    const sekmeSec = ad => { secili = ad; ciz(); };
    const sekmeYap = (ad, etiket, ipucu) => {
        const b_ = elYap("button", "dg-sekme kts-sekme", "");
        b_.type = "button";
        b_.dataset.tablo = ad;                  /* (asistan: açık sekmenin tablosu; ekranBilgisi) */
        b_.setAttribute("role", "tab");
        b_.title = ipucu || etiket;
        /* tablo sekmesinde YALNIZ tablonun adı yazar; «Birleştirme» kutusunda ayrıca sayfadaki tablo sayısı */
        if (ad === BIR) b_.appendChild(elYap("span", "dg-sekme-sayi", ""));
        b_.appendChild(elYap("span", "kts-sekme-ad", etiket));
        b_.onclick = () => sekmeSec(ad);
        /* SIRALAMA: tablo sekmesi SÜRÜKLENEREK ya da Alt + ← / → ile yer değiştirir («Birleştirme» hep sonda). Sıra sunucuda
           saklanır (tablo_sirala); bırakılacak yer sekmenin kenarındaki çizgiyle gösterilir (sekmeler kaymaz). */
        if (ad !== BIR) {
            b_.draggable = true;
            b_.setAttribute("aria-keyshortcuts", "Alt+ArrowLeft Alt+ArrowRight");
            const iz_ = () => sekmeBar.querySelectorAll(".kts-sekme-suruklenen, .kts-sekme-birak-once, .kts-sekme-birak-sonra").forEach(x => x.classList.remove("kts-sekme-suruklenen", "kts-sekme-birak-once", "kts-sekme-birak-sonra"));
            const sonraMi = e => { const r_ = b_.getBoundingClientRect(); return e.clientX > r_.left + r_.width / 2; };
            b_.addEventListener("dragstart", e => { sekmeSuruklenen = ad; b_.classList.add("kts-sekme-suruklenen"); try { e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", ad); } catch (h) { /* eski tarayıcı */ } });
            b_.addEventListener("dragend", () => { sekmeSuruklenen = ""; iz_(); });
            b_.addEventListener("dragover", e => {
                if (!sekmeSuruklenen || sekmeSuruklenen === ad) return;
                e.preventDefault();
                const sn_ = sonraMi(e);
                b_.classList.toggle("kts-sekme-birak-once", !sn_); b_.classList.toggle("kts-sekme-birak-sonra", sn_);
            });
            b_.addEventListener("dragleave", () => b_.classList.remove("kts-sekme-birak-once", "kts-sekme-birak-sonra"));
            b_.addEventListener("drop", e => {
                if (!sekmeSuruklenen || sekmeSuruklenen === ad) return;
                e.preventDefault();
                const kim_ = sekmeSuruklenen, sn_ = sonraMi(e);
                sekmeSuruklenen = ""; iz_();
                sekmeTasi(kim_, ad, sn_);
            });
            b_.addEventListener("keydown", e => {
                if (!e.altKey || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
                e.preventDefault();
                const s_ = sekmeSirasi().filter(a => a === ad || !sekmeDugme[a].hidden), i_ = s_.indexOf(ad), j_ = i_ + (e.key === "ArrowLeft" ? -1 : 1);       /* (grubun içinde duran kaynak tablonun gizli sekmesi atlanır) */
                if (i_ < 0 || j_ < 0 || j_ >= s_.length) return;
                sekmeTasi(ad, s_[j_], e.key === "ArrowRight");
                b_.focus();
            });
        }
        /* TABLOYU ÇIKAR: sekmenin ucundaki «×». Basıldığı anda tablo çıkarılır (ayrıca sorulmaz). */
        if (ad !== BIR) {
            const x_ = elYap("span", "kts-sekme-cikar", "×");
            x_.setAttribute("role", "button");
            x_.tabIndex = 0;
            x_.title = "Tabloyu çıkar";
            x_.setAttribute("aria-label", "Tabloyu çıkar");
            const bas_ = e => {
                e.stopPropagation(); e.preventDefault();
                if (x_.classList.contains("bekliyor")) return;      /* çift basışta ikinci istek gitmesin */
                x_.classList.add("bekliyor");
                istek("tablo_cikar", { tablo: ad }).then(() => x_.classList.remove("bekliyor"));
            };
            x_.onclick = bas_;
            x_.onkeydown = e => { if (e.key === "Enter" || e.key === " ") bas_(e); };
            b_.appendChild(x_);
        }
        sekmeDugme[ad] = b_;
        return b_;
    };
    let sekmeSuruklenen = "";
    const sekmeSirasi = () => Array.from(sekmeBar.querySelectorAll(".kts-sekme")).map(e => e.dataset.tablo).filter(a => a && a !== BIR);
    /* `ad` sekmesini `hedef` sekmesinin önüne (sonra: arkasına) koyar: ekranda HEMEN, sunucuda kalıcı */
    const sekmeTasi = (ad, hedef, sonra) => {
        const once_ = sekmeSirasi(), s_ = once_.filter(a => a !== ad), i_ = s_.indexOf(hedef);
        if (i_ < 0) return;
        s_.splice(i_ + (sonra ? 1 : 0), 0, ad);
        if (JSON.stringify(s_) === JSON.stringify(once_)) return;
        s_.forEach(a => sekmeBar.insertBefore(sekmeYuva(a), akisKap));
        istek("tablo_sirala", { sira: s_, sessiz: 1 });
    };
    const birDugme = sekmeYap(BIR, "Birleştirme", "Tablolar burada adım adım birleştirilir");
    birDugme.classList.add("kts-sekme-bir");
    sekmeBar.appendChild(birDugme);         /* tablo sekmeleri bunun ÖNÜNE eklenir: Birleştirme hep en sonda */

    /* ÜRETİLEN TABLONUN SEKMESİ BİR GRUPTUR: üstte tablonun adı (sekmenin kendisi), HEMEN ALTINDA üretildiği kaynak tablolar
       ayrı ayrı, tıklanabilir küçük sekmeler halinde yan yana (ilki ana tablo, sonrakiler kolonu alınan tablolar). Grubun
       içinde duran kaynak tablonun çubukta AYRICA sekmesi olmaz (gizlenir); aynı kaynak birden çok üretilen tabloda
       kullanıldıysa HER grubun içinde yer alır. Grup seçili değilken öbür sekmeler gibi soluktur; seçiliyken (üretilen
       tablo ya da içindeki bir kaynak açıkken) üstü koyu kırmızı, içindeki kaynaklar açık kırmızıdır; açık olan kaynak
       beyazdır. Çubuğun yüksekliği seçime göre DEĞİŞMEZ (sayfa kaymaz). Sürükleyerek sıralamada grup tek parça taşınır.
       «Tablo Akışını Çiz» (çubuğun sağında, «Birleştirme»nin yanında; üretilen tablo varsa görünür): bütün üretilen tabloların
       nasıl oluştuğu Tasarım Tahtası'nda AKIŞ ŞEMASI olarak çizilir (çalışmanın TEK akış tahtası; her basışta yenilenir,
       önceki çizim sürüm olarak kalır). */
    const grupEl = {};                      /* üretilen tablo → { kap, alt, imza } */
    let seciliGrup = "";                    /* açık kaynak tablo HANGİ grubun içinden seçildi (aynı kaynak iki grupta olabilir) */
    const sekmeYuva = ad => (grupEl[ad] ? grupEl[ad].kap : sekmeDugme[ad]);
    const akisKap = elYap("div", "kts-akis"); akisKap.hidden = true;
    const akisHata = elYap("span", "kts-cip kirmizi kts-akis-hata", ""); akisHata.hidden = true;
    const akisDugme = elYap("button", "dg-toplu-btn kts-akis-ciz", "Tablo Akışını Çiz");
    akisDugme.type = "button";
    akisDugme.title = "Hangi tabloya hangi eleme, eşleme ve filtre uygulanıp hangi tablonun oluştuğu Tasarım Tahtası'nda akış şeması olarak çizilir. Bu çalışmanın tek akış tahtası vardır: her basışta yenilenir, önceki çizim sürüm olarak kalır";
    akisDugme.onclick = () => {
        const bitir = hata => { akisDugme.disabled = false; akisDugme.textContent = "Tablo Akışını Çiz"; akisHata.textContent = hata || ""; akisHata.hidden = !hata; };
        akisDugme.disabled = true; akisDugme.textContent = "Çiziliyor"; akisHata.hidden = true;
        ttIstek("tablo_akisi", { calisma: OTURUM_ID }).then(j => {
            if (j && j.tamam && j.akis && j.akis.id) { bitir(""); if (j.acik) ttAcikKoy(j.acik); TT.bekleyenAc = j.akis.id; TT.bekleyenSigdir = true; sayfaAc("tasarim"); }
            else bitir((j && j.hata) || "Sunucu cevap vermedi.");
        }).catch(() => bitir("Sunucuya ulaşılamadı; yeniden deneyin."));
    };
    akisKap.append(akisHata, akisDugme);
    sekmeBar.insertBefore(akisKap, birDugme);
    const grupCiz = () => {
        const tablolar = veri.tablolar || [], bul = ad => tablolar.find(x => x.ad === ad);
        const uretilen = tablolar.filter(t => sekmeDugme[t.ad] && t.soy && (t.soy.kaynaklar || []).length), uAd = uretilen.map(t => t.ad), icte = {};
        Object.keys(grupEl).forEach(ad => { if (uAd.indexOf(ad) < 0) {             /* artık üretilen tablo değil: sekme grubundan çıkar */
            if (sekmeDugme[ad]) sekmeBar.insertBefore(sekmeDugme[ad], grupEl[ad].kap);
            grupEl[ad].kap.remove(); delete grupEl[ad];
        } });
        uretilen.forEach(t => {
            let g_ = grupEl[t.ad];
            if (!g_) {
                g_ = grupEl[t.ad] = { kap: elYap("div", "kts-sekme-grup"), alt: elYap("div", "kts-sekme-alt"), imza: "" };
                g_.kap.dataset.tablo = t.ad;
                sekmeBar.insertBefore(g_.kap, sekmeDugme[t.ad]);
                g_.kap.append(sekmeDugme[t.ad], g_.alt);
            }
            const kaynaklar = t.soy.kaynaklar.map(x => { const kt = bul(x.ad); return { ad: x.ad, rol: x.rol, acik: !!kt, etiket: kt ? kisaAd(kt) : (x.gorunen || x.ad), tam: kt ? gorunenAd(kt) : (x.gorunen || x.ad) }; });
            kaynaklar.forEach(x => { if (x.acik && uAd.indexOf(x.ad) < 0) icte[x.ad] = 1; });
            const imza = JSON.stringify(kaynaklar);
            if (g_.imza !== imza) {
                g_.imza = imza; g_.alt.textContent = "";
                kaynaklar.forEach(x => {
                    const c_ = elYap(x.acik ? "button" : "span", "kts-sekme-kaynak " + (x.rol === "ana" ? "kts-kaynak-ana" : "kts-kaynak-ek"), x.etiket);
                    c_.dataset.tablo = x.ad;
                    c_.title = x.tam + " · " + (x.rol === "ana" ? "ana tablo: satırlar bu tablodan geldi" : "bu tablodan kolon alındı") + (x.acik ? "" : " · bu tablo sayfada değil");
                    if (x.acik) { c_.type = "button"; c_.setAttribute("role", "tab"); c_.onclick = () => { seciliGrup = t.ad; sekmeSec(x.ad); }; }
                    g_.alt.appendChild(c_);
                });
            }
        });
        /* grubun içinde duran kaynak tablonun çubukta ayrıca sekmesi olmaz */
        Object.keys(sekmeDugme).forEach(ad => { if (ad !== BIR) sekmeDugme[ad].hidden = !!icte[ad]; });
        /* HANGİ GRUP SEÇİLİ: üretilen tablo açıksa kendi grubu; kaynak açıksa içinden seçildiği grup (yoksa onu içeren ilk grup) */
        const icerir = ad => !!grupEl[ad] && Array.from(grupEl[ad].alt.children).some(c => c.dataset.tablo === secili && c.tagName === "BUTTON");
        if (grupEl[secili]) seciliGrup = secili;
        else if (!icerir(seciliGrup)) seciliGrup = uAd.find(icerir) || "";
        uAd.forEach(ad => {
            const etkin = ad === seciliGrup;
            grupEl[ad].kap.classList.toggle("kts-grup-etkin", etkin);
            Array.from(grupEl[ad].alt.children).forEach(c => { const sc = etkin && c.dataset.tablo === secili; c.classList.toggle("secili", sc); if (c.tagName === "BUTTON") c.setAttribute("aria-selected", sc ? "true" : "false"); });
        });
        akisKap.hidden = !uAd.length;
        sekmeBar.classList.toggle("kts-sekmeler-akisli", !!uAd.length);
    };

    /* ---- BİRLEŞTİRME sekmesi. VERİ TOPLAMA, SÖZLÜK VE BİRLEŞTİRME YALNIZ BU SAYFADA: ayrı «Kaynak Sözlükleri» ve
       «Birleştirme Planı» adımları yok. Dört numaralı bölüm: 01 Eklenen Tablolar, 02 İskelet, 03 Adımlar (düzeltme,
       özetleme, birleştirme; akış şemasıyla görünür), 04 Baz Tablo. Baz tablo buradan oluşturulur: «Baz Tabloyu
       Oluştur» sayfayı kapatır ve akışa «Baz tabloyu oluştur» mesajını gönderir; sunucu adımları tabloların
       tamamında çalıştırıp sonucu veri olarak yazar (fe_agent/baz_tarif.py). ---- */
    const birPanel = elYap("section", "kts-tablo kts-bir");
    birPanel.setAttribute("role", "tabpanel");
    birPanel.hidden = true;
    const birBas = elYap("div", "kts-tablo-bas");
    birBas.append(elYap("b", "kts-tablo-ad", "Birleştirme"), elYap("span", "kts-tablo-bilgi", "Eklediğiniz tablolar burada adım adım (düzeltme, özetleme, birleştirme) baz tabloya dönüşür; son adımın çıktısı baz tablo olur."));
    const birOzet = elYap("div", "kts-bolum kts-bir-ozet");
    const bazKutu = elYap("div", "kts-baz");
    const onayBtn = elYap("button", "secim-onay kts-onay", "Baz Tabloyu Oluştur");
    onayBtn.type = "button";
    onayBtn.disabled = true;
    const onayNot = elYap("span", "kts-onay-not", "");
    const altSag = elYap("div", "kts-alt-sag");
    altSag.append(onayNot, onayBtn);
    const birAlt = elYap("div", "kts-bolum kts-bir-alt");
    const birAltIc = elYap("div", "kts-bir-alt-ic");
    birAltIc.append(bazKutu, altSag);
    const iskEl = elYap("div", "kts-bolum kts-isk");
    const adimEl = elYap("div", "kts-bolum kts-adimlar");
    const oneriEl = elYap("div", "kts-bolum kts-oneri");
    birPanel.append(birBas, birOzet, oneriEl, iskEl, adimEl, birAlt);

    /* ---- BAZ TABLO TARİFİ. Tarif = kaynak tablolardan baz tabloya giden yolun kodu (tablolar, adımlar, tek sorgu).
       «Tarifi Göster» kodu getirir; «Tarifi Sakla» adıyla kalıcı hafızaya yazar. Baz tablo oluşturulunca tarifi
       kendiliğinden de saklanır. «Kayıtlı Tariften Kur» (üstte) saklı bir tarifi BU çalışmaya yükler: tablolar,
       iskelet ve adımlar aynı seçimlerle gelir; «Baz Tabloyu Oluştur» aynı veriyi yeniden üretir. ---- */
    let tarifler = null, tarifAcik = false, tarifMesgul = "", tarifOnay = "", tarifGoster = null, tarifAd = "", tarifNot = null, tarifImza = "", bazImza = "", tarifNo = 0;
    const tarifKutu = elYap("div", "kts-bolum kts-tarifler");
    tarifKutu.hidden = true;
    const tarifBtn = elYap("button", "dg-toplu-btn kts-tarif-btn", "Kayıtlı Tariften Kur");
    tarifBtn.type = "button";
    tarifBtn.title = "Daha önce saklanan bir baz tablo tarifini bu çalışmaya yükler: tablolar ve adımlar aynı seçimlerle gelir";
    tarifBtn.onclick = () => { tarifAcik = !tarifAcik; tarifOnay = ""; tarifCiz(); if (tarifAcik) istek("tarif_liste"); };
    ekle.appendChild(tarifBtn);
    const zamanMetni = z => { try { return new Date(Number(z) * 1000).toLocaleString("tr-TR", { dateStyle: "short", timeStyle: "short" }); } catch (e) { return ""; } };
    /* gün.ay.yıl saat:dakika:saniye (kolon özetinin EN SON ne zaman hesaplandığı; emin olmak için saniyesiyle) */
    const tarihSaat = z => { try { return new Date(Number(z) * 1000).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit" }); } catch (e) { return ""; } };
    const tarifCiz = () => {
        const adimVar = !!(veri && ((veri.birlestirme || {}).adimlar || []).length);
        const imza_ = JSON.stringify([tarifAcik, tarifler, tarifMesgul, tarifOnay, adimVar]);
        if (imza_ === tarifImza) return;
        tarifImza = imza_;
        tarifKutu.textContent = "";
        tarifKutu.hidden = !tarifAcik;
        if (!tarifAcik) return;
        const bas = elYap("div", "kts-bolum-bas");
        bas.append(elYap("b", "", "Kayıtlı Tarifler"), elYap("span", "kts-onz-bilgi", "Tarif, kaynak tablolardan baz tabloya giden yolun kaydıdır: hangi tablolar, hangi adımlar, hangi sorgu. "
            + "Yüklediğiniz tarifin tabloları ve adımları bu çalışmaya aynı seçimlerle gelir; sonra «Baz Tabloyu Oluştur» ile aynı veriyi yeniden üretirsiniz."));
        const kapa = elYap("button", "dg-toplu-btn kts-tarif-kapat", "Kapat");
        kapa.type = "button";
        kapa.onclick = () => { tarifAcik = false; tarifCiz(); };
        bas.appendChild(kapa);
        tarifKutu.appendChild(bas);
        if (!tarifler) { tarifKutu.appendChild(elYap("div", "gl-not kts-is", "Tarifler getiriliyor.")); return; }
        if (!tarifler.length) { tarifKutu.appendChild(elYap("div", "gl-not kts-tarif-yok", "Henüz saklanmış tarif yok. Baz tablo oluşturulduğunda tarifi kendiliğinden saklanır; Birleştirme sekmesindeki «Tarifi Sakla» ile de adıyla saklayabilirsiniz.")); return; }
        const sar = elYap("div", "kts-isk-sar");
        const tb = elYap("table", "dg-tablo kts-sunucu-tablo kts-tarif-tablo"), hr = elYap("tr"), gv = elYap("tbody");
        ["Tarif", "Saklandığı Zaman", "Kaynak Tablolar", "Adım", "Kolon", "Üretilen Değişken", ""].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
        const thd = elYap("thead"); thd.appendChild(hr);
        tarifler.forEach(t_ => {
            const tr_ = elYap("tr");
            const yb = elYap("button", "dg-toplu-btn kts-tarif-yukle", tarifOnay === t_.id ? "Mevcut Adımların Yerine Yükle" : "Bu Çalışmaya Yükle");
            yb.type = "button";
            yb.disabled = !!tarifMesgul;
            yb.title = tarifOnay === t_.id ? "Sayfadaki adımlar ve iskelet silinir, yerine tarifinkiler gelir; tablolar kalır" : "Tarifin tablolarını ve adımlarını bu çalışmaya getirir";
            yb.onclick = () => {
                if (adimVar && tarifOnay !== t_.id) { tarifOnay = t_.id; tarifCiz(); return; }
                tarifMesgul = t_.id; tarifCiz();
                istek("tarif_yukle", { id: t_.id, adim_kaynak: 1 }).then(j => {
                    tarifMesgul = ""; tarifOnay = "";
                    if (j && j.tamam) { tarifAcik = false; Object.keys(adimForm).forEach(k_ => delete adimForm[k_]); Object.keys(adimK).forEach(k_ => { adimK[k_].formImza = ""; adimK[k_].sonucImza = ""; }); sekmeSec(BIR); }
                    else ciz();
                });
            };
            const sb = elYap("button", "dg-toplu-btn kts-tarif-sil", "Sil");
            sb.type = "button";
            sb.disabled = !!tarifMesgul;
            sb.title = "Tarifi kalıcı hafızadan siler (oluşturulmuş veri setlerine dokunmaz)";
            sb.onclick = () => { tarifMesgul = t_.id; tarifCiz(); istek("tarif_sil", { id: t_.id }).then(() => { tarifMesgul = ""; ciz(); }); };
            const td = elYap("td", "kts-bir-dugme"); td.append(yb, sb);
            tr_.append(elYap("td", "gl-dg-kolon", t_.ad), elYap("td", "", zamanMetni(t_.zaman)), elYap("td", "", (t_.tablolar || []).join(", ")), elYap("td", "", ftBinlik(t_.adim)), elYap("td", "", ftBinlik(t_.kolon)), elYap("td", "", ftBinlik(t_.ozellik)), td);
            gv.appendChild(tr_);
        });
        tb.append(thd, gv); sar.appendChild(tb);
        tarifKutu.appendChild(sar);
    };
    /* 04 BAZ TABLO: neyden kurulacağı (ya da neden kurulamadığı), tarif düğmeleri ve «Baz Tabloyu Oluştur». */
    const bazCiz = () => {
        const bir = veri.birlestirme || {}, baz = bir.baz || {}, adimlar = bir.adimlar || [];
        const acik_ = !!adimForm[YENI], kirli_ = adimlar.some(a => adimForm[a.id] && adimKirli(a.id, a));
        const denetimsiz = adimlar.filter(a => !a.sorun && !(a.denetim && a.denetim.guncel)).map(a => a.ad);
        const engel = !baz.ref ? (baz.neden || "Baz tablonun hangi kaynaktan kurulacağı belli değil.") : acik_ ? "Açık olan yeni adımı kaydedin ya da ondan vazgeçin." : kirli_ ? "Kaydedilmemiş değişikliği olan adım var; «Kaydet ve Denetle»ye basın." : "";
        /* KESİN ENGEL: baz tabloya giren (ya da bir değişkenin girdisi olan) kolonlardan açıklaması eksik olan varsa oluşturulmaz
           (sunucu da ayrıca denetler: baz_tarif.olustur) */
        const ae_ = baz.ref && baz.aciklama_eksik && baz.aciklama_eksik.sayi ? baz.aciklama_eksik : null;
        onayBtn.disabled = !!engel || !!ae_;
        onayBtn.title = engel || (ae_ ? "Baz tabloya giren " + ftBinlik(ae_.sayi) + " kolonun açıklaması eksik; önce açıklamaları tamamlayın" : "") || "Sayfa kapanır; adımlar tabloların tamamında çalıştırılır, baz tablo veri olarak yazılır ve çalışma sonraki adıma geçer";
        onayNot.textContent = engel || ae_ ? "" : "Sayfa kapanır; baz tablo veri olarak yazılır.";
        const imza_ = JSON.stringify([baz, acik_, kirli_, denetimsiz, tarifGoster ? tarifGoster.no : 0, tarifMesgul, tarifNot, veri.tarif_kaynagi || 0, adimlar.length]);
        if (imza_ === bazImza) return;
        bazImza = imza_;
        bazKutu.textContent = "";
        if (baz.ref) bazKutu.appendChild(iskBulgu("tamam", "Baz tablo «" + baz.ad + "» " + (baz.ref.tur === "adim" ? "adımının çıktısından" : "tablosundan") + " kurulacak",
            adimlar.length ? "Adımlar tabloların tamamında çalıştırılır ve sonuç çalışmanın baz veri setine yazılır." : "Adım yok: tablo olduğu gibi baz tablo olur. Düzeltmek ya da değişken üretmek için yukarıdan adım ekleyin."));
        else bazKutu.appendChild(iskBulgu("bilgi", "Baz tablo henüz kurulamıyor", engel));
        if (baz.ref && engel) bazKutu.appendChild(iskBulgu("bilgi", "Önce kaydedin", engel));
        if (ae_) {
            const u_ = iskBulgu("kts-baz-eksik", "Baz tablo oluşturulamaz: " + ftBinlik(ae_.sayi) + " kolonun açıklaması eksik",
                "Baz tabloya giren ya da bir değişkenin girdisi olan her kolon açıklanmış olmalıdır. Tablonun «Tanımlar» bloğunda açıklamaları tamamlayıp onaylayın ya da kullanmayacağınız kolonu «Çalışılacak Kolonlar»dan çıkarın.");
            ae_.tablolar.forEach(x => {
                const st_ = elYap("div", "kts-baz-eksik-satir"), ad_ = String(x.gorunen || x.tablo).split(".").pop();
                st_.append(elYap("b", "", ad_), elYap("span", "kts-baz-eksik-kolon", eksikYazi(x.kolonlar, ae_.neden_adi, 8) + (x.sayi > 8 ? " ve " + ftBinlik(x.sayi - 8) + " kolon daha" : "")),
                           kucukDugme("Eksikleri Göster", "kts-baz-eksik-git", () => eksikGoster(x.tablo), "«" + ad_ + "» sekmesi açılır; açıklama tablosu yalnız eksik kolonlarla listelenir"));
                u_.appendChild(st_);
            });
            bazKutu.appendChild(u_);
        }
        if (baz.ref && denetimsiz.length) bazKutu.appendChild(iskBulgu("bilgi", "Denetlenmemiş adım var", denetimsiz.join(", ") + ". Baz tabloyu oluşturmadan önce bu adımları «Kaydet ve Denetle» ile denetlemeniz önerilir."));
        if (veri.tarif_kaynagi) bazKutu.appendChild(iskBulgu("ornek", "Kayıtlı tariften kuruldu", "Adımlar «" + veri.tarif_kaynagi.ad + "» tarifinden yüklendi; isterseniz değiştirebilirsiniz."));
        const dg = elYap("div", "kts-isk-dugme kts-baz-dugme");
        const gb = kucukDugme(tarifGoster ? "Tarifi Gizle" : "Tarifi Göster", "kts-tarif-goster", () => {
            if (tarifGoster) { tarifGoster = null; bazCiz(); return; }
            tarifGoster = { durum: "yukleniyor", no: ++tarifNo }; bazCiz();
            istek("tarif_goster", { sessiz: 1 }).then(j => { tarifGoster = j && j.tamam && j.tarif ? { durum: "hazir", veri: j.tarif, no: ++tarifNo } : { durum: "hata", hata: hataMetni(j), no: ++tarifNo }; bazCiz(); });
        }, "Kaynak tablolardan baz tabloya giden yolun kodunu gösterir (adımlar ve tek sorgu)");
        gb.disabled = !baz.ref;
        const kb = kucukDugme("Tarifi Sakla", "kts-tarif-sakla", () => {
            tarifMesgul = "sakla"; tarifNot = null; bazCiz();
            istek("tarif_kaydet", { ad: tarifAd, sessiz: 1 }).then(j => { tarifMesgul = ""; tarifNot = j && j.tamam ? ["yesil", "«" + tarifAd.trim() + "» adıyla saklandı"] : ["kirmizi", hataMetni(j)]; bazCiz(); });
        }, "Tarifi yazdığınız adla kalıcı hafızaya yazar; aynı adlı tarif varsa yenisiyle değişir");
        const adG = metinGiris(tarifAd, "Tarifin adı (ör. Kredi kartı baz tablosu)", v => { tarifAd = v; kb.disabled = !baz.ref || !v.trim() || !!tarifMesgul; }, "kts-tarif-ad");
        adG.maxLength = 60; adG.setAttribute("aria-label", "Saklanacak tarifin adı");
        kb.disabled = !baz.ref || !tarifAd.trim() || !!tarifMesgul;
        dg.append(gb, adG, kb);
        if (tarifNot) dg.appendChild(elYap("span", "kts-cip " + tarifNot[0] + " kts-tarif-not", tarifNot[1]));
        bazKutu.appendChild(dg);
        if (tarifGoster) {
            if (tarifGoster.durum === "yukleniyor") bazKutu.appendChild(elYap("div", "gl-not kts-is", "Tarif getiriliyor."));
            else if (tarifGoster.durum === "hata") bazKutu.appendChild(iskBulgu("", "Tarif gösterilemedi", tarifGoster.hata || ""));
            else {
                const t_ = tarifGoster.veri;
                bazKutu.appendChild(elYap("div", "gl-not kts-tarif-bilgi", ftBinlik(t_.tablo) + " tablo, " + ftBinlik(t_.adim) + " adım; sonuç " + ftBinlik(t_.kolon) + " kolon (" + ftBinlik((t_.ozellikler || []).length)
                    + " tanesi adımlarda üretilen değişken). Çalışacağı yer: " + t_.calisma_yeri + ". Aşağıdaki kod yalnız okur (SELECT); baz tablo bu sorgunun sonucudur."));
                const pre = elYap("pre", "kts-adim-sql kts-tarif-kod", t_.kod);
                pre.tabIndex = 0;
                const kop = kucukDugme("Kodu Kopyala", "kts-adim-sql-kopyala kts-tarif-kopyala", () => {
                    const bitti = ok => { kop.textContent = ok ? "Kopyalandı" : "Kopyalanamadı; metni seçip kopyalayın"; setTimeout(() => { kop.textContent = "Kodu Kopyala"; }, 2500); };
                    try { navigator.clipboard.writeText(t_.kod).then(() => bitti(true), () => bitti(false)); } catch (e) { bitti(false); }
                });
                bazKutu.append(pre, kop);
            }
        }
    };
    onayBtn.onclick = () => {
        if (mesgul || onayBtn.disabled) return;
        kapat();
        gonder("Baz tabloyu oluştur");
    };

    const govde = elYap("div", "kts-govde");
    govde.append(hataEl, ekle, sunucuKutu, tarifKutu, sekmeBar, bos, liste, birPanel);
    sayfa.append(ust, govde);

    /* ---- sunucu ---- */
    const istek = (islem, ek) => {
        const g = Object.assign({ oturum_id: OTURUM_ID, islem: islem }, ek || {});
        return fetch(getWebAppBackendUrl("kaynak_islem"), {
            method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(g)
        }).then(r => r.json()).then(j => {
            if (kapandi) return j;
            if (j && j.alan) veri = j.alan;
            if (j && j.kolonlar && g.kolonlar_tablo) kol[g.kolonlar_tablo] = j.kolonlar;
            if (j && j.kaynaklar) { adimKaynak = j.kaynaklar; adimKaynakNo++; }        /* birleştirme adımlarının kaynak seçenekleri */
            if (j && j.tarifler) tarifler = j.tarifler;
            /* adımlar ya da tablolar değişince gösterilen tarif eskir */
            if (["adim_kaydet", "adim_sil", "tablo_ekle", "tablo_cikar", "tarif_yukle"].indexOf(islem) >= 0) tarifGoster = null;
            /* eklenen tablo kendi sekmesinde açılır (sunucu tablosunun adı sunucudan gelir) */
            if (islem === "tablo_ekle" && j && j.tamam && j.onizleme_tablo) bekleyenSecim = j.onizleme_tablo;
            /* (iptal edilmiş ya da yerine yenisi istenmiş ilk satır isteğinin cevabı işlenmez) */
            const onzGecersiz = islem === "onizleme" && g.onz_no && (onz[g.tablo] || {}).no !== g.onz_no;
            if (onzGecersiz) { /* yok sayılır */ }
            else if (j && j.tamam && j.onizleme && j.onizleme_tablo) onz[j.onizleme_tablo] = { durum: "hazir", veri: j.onizleme };
            else if (islem === "onizleme") onz[g.tablo] = { durum: "hata", hata: (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi." };
            if (islem === "onizleme" || g.sessiz) { /* hatası kendi yerinde yazar (tablonun kartı, adımın formu, tarif kutusu) */ }
            else if (!j || !j.tamam) hataYaz((j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.");
            else if (islem !== "durum") hataYaz("");
            ciz();
            return j;
        }).catch(() => { if (!kapandi) hataYaz("Sunucuya ulaşılamadı; yeniden deneyin."); return null; });
    };

    /* SÜRE: gün, saat, dakika, saniye; yalnız DOLU birimler yazılır («0 gün», «0 sa» yazılmaz). Saniyenin altı YAZILMAZ
       (en yakın saniyeye yuvarlanır; salise gösterilmez). 5257 → «1 sa 27 dk 37 sn»; 93784 → «1 gün 2 sa 3 dk 4 sn»;
       21,3 → «21 sn»; yarım saniyenin altı → «1 sn'den az». */
    const sureYaz = sn => {
        sn = Number(sn || 0);
        if (!(sn > 0)) return "0 sn";
        const tam = Math.round(sn);
        if (!tam) return "1 sn'den az";
        const gun = Math.floor(tam / 86400), saat = Math.floor(tam % 86400 / 3600), dk = Math.floor(tam % 3600 / 60), san = tam % 60, parca = [];
        if (gun) parca.push(ftBinlik(gun) + " gün");
        if (saat) parca.push(saat + " sa");
        if (dk) parca.push(dk + " dk");
        if (san) parca.push(san + " sn");
        return parca.join(" ");
    };
    /* «…'dir sürüyor» eki SON BİRİME göre gelir (gündür, saattir, dakikadır, saniyedir): sıfır birim yazmadan dil doğru kalır. */
    const sureDir = sn => { const m = sureYaz(sn), son = m.split(" ").pop(); return m + "'" + ({ "gün": "dür", "sa": "tir", "dk": "dır", "sn": "dir" }[son] || "dir"); };
    const gor = ad => (gorunum[ad] = gorunum[ad] || { ara: "", eksik: false, sayfa: 0 });
    /* BÖLÜM BAŞLIĞI: her bölüm ayrı, NUMARALI bir karttır. Sıra: numara, başlık, esnek boşluk. Tablonun adı başlıkta YAZMAZ:
       hangi tabloda çalışıldığını seçili (kırmızı) sekme ve sayfanın açık kırmızı çerçevesi söyler. Açıklama satırını ve
       düğmeleri çağıran ekler (açıklama başlığın altına, düğmeler sağa yerleşir: style.css). */
    /* SÜREN İŞ SATIRI: işin ne yaptığı ve geçen süre; yanında «İptal» (model akışındaki «İptal» ile aynı biçim). Basılınca iş
       sunucuda iptal edilir (kaynak_sayfa.is_iptal: Dataiku'daki Spark işi de durdurulur; dil modeli işinin sonucu yazılmaz);
       iş bırakılana kadar düğme «İptal ediliyor» diye kapalı durur. İptal edilen işin yerinde «İptal edildi.» yazar. */
    const iptalDugme = (tablo, tur, is_) => {
        const ediliyor = !!is_ && is_.asama === "iptal ediliyor";
        const b_ = elYap("button", "islem-iptal kts-is-iptal", ediliyor ? "İptal ediliyor" : "İptal");
        b_.type = "button"; b_.disabled = ediliyor;
        b_.title = ediliyor ? "İş bırakılıyor" : "Süren işi iptal eder; önceki sonuç varsa durur";
        b_.onclick = () => { b_.disabled = true; b_.textContent = "İptal ediliyor"; istek("is_iptal", { tablo: tablo, tur: tur, sessiz: 1 }); };
        return b_;
    };
    const isSatiri = (sinif, metin, tablo, tur, is_) => {
        const d_ = elYap("div", "gl-not kts-is " + sinif);
        d_.append(elYap("span", "kts-is-metin", metin), iptalDugme(tablo, tur, is_));
        return d_;
    };
    const iptalNotu = sinif => elYap("div", "gl-not kts-is-iptal-not " + sinif, "İptal edildi.");
    const bolumBas = (no, baslik) => {
        const bas = elYap("div", "kts-bolum-bas");
        bas.append(elYap("span", "kts-bolum-no", no), elYap("b", "", baslik));
        bas.appendChild(elYap("span", "kts-bolum-yay", ""));
        return bas;
    };
    /* İSTEĞE BAĞLI bölüm: başlığın HEMEN YANINDA mavi çip (açıklama cümlesinin içinde değil); ipucu boş bırakılınca ne olduğunu söyler */
    const istegeBagli = (bas, ipucu) => { const c_ = elYap("span", "kts-cip mavi kts-bolum-istege", "İsteğe Bağlı"); c_.title = ipucu; bas.insertBefore(c_, bas.children[2] || null); return bas; };
    { const b4 = bolumBas("05", "Baz Tablo");
      b4.appendChild(elYap("span", "kts-ozet-bilgi", "Adımların sonucu, modelin kurulacağı baz tablo olur. Nasıl kurulduğu (tarif) kod olarak saklanır; başka bir çalışmada yeniden kullanılabilir."));
      birAlt.append(b4, birAltIc); }
    /* SATIR TABLOSU: ilk satırlar (tablonun ya da bir birleştirme adımının çıktısının). Geniş tablo kendi kutusunda kayar. */
    const satirTablosu = (v_, etiket) => {
        const sar = elYap("div", "kts-onz-sar");
        sar.tabIndex = 0;
        sar.setAttribute("aria-label", etiket);
        const tb = elYap("table", "dg-tablo kts-onz-tablo");
        const hr = elYap("tr");
        v_.kolonlar.forEach(c => hr.appendChild(elYap("th", "", c)));
        const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
        const gv = elYap("tbody");
        v_.satirlar.forEach(r => {
            const tr_ = elYap("tr");
            r.forEach(v => { const td = document.createElement("td"); td.textContent = v === "" ? "" : v; if (v === "") td.className = "kts-onz-bos"; else if (String(v).length > ONZ_UZUN) td.className = "kts-onz-uzun"; tr_.appendChild(td); });
            gv.appendChild(tr_);
        });
        tb.appendChild(gv);
        sar.appendChild(tb);
        return sar;
    };
    /* İLK SATIRLARIN TABLOSU (Model Değişkenleri'ndeki veri seti görünümüyle aynı mantık): hücre değeri TAM yazar
       (kırpma yok; çok uzun değer hücrenin içinde alt satıra iner). Satır sayısı seçilir (çip; sunucudan yeniden
       istenir); DEĞERLERDE arama, KOLON adında arama, her kolonda Excel tarzı süzgeç (değer listesi / koşul) ve
       sıralama (başlığa tık ya da süzgeç menüsü). Süzgeçler çip olarak yazar; hepsi çekilen satırlarda çalışır. */
    const ONZ_UZUN = 120;           /* bundan uzun değer hücrenin içinde alt satıra iner (kısaları tek satırda; tablo yatay kayar) */
    const onizlemeTablosu = (ad, v_, bilgiEl) => {
        const g = onzGor[ad] || (onzGor[ad] = { arama: "", kolonAra: "", kolonSz: {}, satirKol: null, yon: 1 });
        const kolonlar = v_.kolonlar, satirlar = v_.satirlar, istenen = v_.istenen || (veri && veri.onizleme_satir) || 20;
        Object.keys(g.kolonSz).forEach(k => { if (kolonlar.indexOf(k) < 0) delete g.kolonSz[k]; });
        if (g.satirKol !== null && kolonlar.indexOf(g.satirKol) < 0) g.satirKol = null;
        const sayisal = kolonlar.map((_, i) => szSayisalMi(satirlar.map(r => r[i])));
        const kutu = elYap("div", "kts-onz-kutu"), arac = elYap("div", "kts-onz-arac");
        /* satır sayısı: tıklanabilir çip; hemen uygulanır */
        const sec = elYap("div", "gp-suz-cipler kts-onz-satir-sec");
        sec.setAttribute("role", "group"); sec.setAttribute("aria-label", "Gösterilecek satır sayısı");
        ((veri && veri.onizleme_secenek) || [istenen]).forEach(n => {
            const b = elYap("button", "gp-suz-cip" + (n === istenen ? " secili" : ""), ftBinlik(n) + " Satır");
            b.type = "button"; b.setAttribute("aria-pressed", n === istenen ? "true" : "false");
            b.onclick = () => { if (n === istenen) return; onzSatir[ad] = n; onizlemeIste(ad); };
            sec.appendChild(b);
        });
        arac.appendChild(sec);
        const giris = (sinif, yer, alan) => {
            const a = document.createElement("input");
            a.type = "search"; a.className = "ft-ara " + sinif; a.placeholder = yer; a.setAttribute("aria-label", yer); a.value = g[alan];
            let z = null;
            a.oninput = () => { clearTimeout(z); z = setTimeout(() => { g[alan] = a.value; tabloCiz(); }, 150); };
            arac.appendChild(a);
            return a;
        };
        const araEl = giris("kts-onz-ara", "Değerlerde ara", "arama"), kolEl = giris("kts-onz-kolon-ara", "Kolon adında ara", "kolonAra");
        const ciplar = elYap("div", "sz-ciplar"), sar = elYap("div", "kts-onz-sar");
        sar.tabIndex = 0; sar.setAttribute("aria-label", ad + " tablosunun ilk satırları");
        kutu.append(arac, ciplar, sar);
        const tabloCiz = () => {
            const aktif = Object.keys(g.kolonSz).filter(k => szAktif(g.kolonSz[k])).map(k => [kolonlar.indexOf(k), g.kolonSz[k], k]);
            const q = ftSade(g.arama).trim(), kq = ftSade(g.kolonAra).trim();
            const gecer = (r, haric) => aktif.every(x => x[2] === haric || szUyar(r[x[0]], x[1])) && (!q || r.some(v => v !== "" && ftSade(v).indexOf(q) >= 0));
            const idx = satirlar.map((_, i) => i).filter(i => gecer(satirlar[i]));
            if (g.satirKol !== null) { const ki = kolonlar.indexOf(g.satirKol); idx.sort((a, b) => voKarsilastir(satirlar[a][ki], satirlar[b][ki], g.yon) || a - b); }
            const kolIdx = kolonlar.map((_, i) => i).filter(i => !kq || ftSade(kolonlar[i]).indexOf(kq) >= 0);
            if (bilgiEl) bilgiEl.textContent = (idx.length < satirlar.length ? ftBinlik(idx.length) + " / " : "") + ftBinlik(satirlar.length) + " satır, "
                + (kolIdx.length < kolonlar.length ? ftBinlik(kolIdx.length) + " / " : "") + ftBinlik(kolonlar.length) + " kolon gösteriliyor. Tablo baştan sona okunmaz; yalnız ilk satırlar çekilir.";
            const ogeler = [];
            if (g.arama.trim()) ogeler.push({ etiket: "Değer araması: " + g.arama.trim(), kaldir: () => { g.arama = ""; araEl.value = ""; tabloCiz(); } });
            if (g.kolonAra.trim()) ogeler.push({ etiket: "Kolon araması: " + g.kolonAra.trim(), kaldir: () => { g.kolonAra = ""; kolEl.value = ""; tabloCiz(); } });
            aktif.forEach(x => ogeler.push({ etiket: x[2] + ": " + szOzet(x[1]), kaldir: () => { delete g.kolonSz[x[2]]; tabloCiz(); } }));
            szCiplarCiz(ciplar, ogeler, () => { g.arama = ""; g.kolonAra = ""; g.kolonSz = {}; araEl.value = ""; kolEl.value = ""; tabloCiz(); });
            const x0 = sar.scrollLeft;
            sar.textContent = "";
            if (!kolIdx.length) { sar.appendChild(elYap("div", "ft-bos", "Aramayla eşleşen kolon yok.")); return; }
            const tb = elYap("table", "dg-tablo kts-onz-tablo"), hr = elYap("tr");
            kolIdx.forEach(i => {
                const k = kolonlar[i], h = elYap("th", "kts-onz-bas"), ic = elYap("span", "kts-onz-bas-ic");
                ic.appendChild(elYap("span", "sz-etiket", k + (g.satirKol === k ? (g.yon === 1 ? " ▲" : " ▼") : "")));
                ic.appendChild(szDugme(k, szAktif(g.kolonSz[k]), b => szMenuAc(b, {
                    baslik: k, degerler: satirlar.filter(r => gecer(r, k)).map(r => r[i]), sayisal: sayisal[i], mevcut: g.kolonSz[k],
                    sirala: yon => { g.satirKol = k; g.yon = yon; tabloCiz(); },
                    uygula: sz => { if (sz) g.kolonSz[k] = sz; else delete g.kolonSz[k]; tabloCiz(); }
                })));
                h.appendChild(ic);
                h.title = k + " · satırları bu kolona göre sırala"; h.tabIndex = 0;
                const sirala = () => { if (g.satirKol === k) g.yon = -g.yon; else { g.satirKol = k; g.yon = 1; } tabloCiz(); };
                h.onclick = sirala;
                h.onkeydown = ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); sirala(); } };
                h.setAttribute("aria-sort", g.satirKol === k ? (g.yon === 1 ? "ascending" : "descending") : "none");
                hr.appendChild(h);
            });
            const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
            const gv = elYap("tbody");
            idx.forEach(ri => {
                const r = satirlar[ri], tr_ = elYap("tr");
                kolIdx.forEach(i => { const v = r[i], td = document.createElement("td"); td.textContent = v; if (v === "") td.className = "kts-onz-bos"; else if (String(v).length > ONZ_UZUN) td.className = "kts-onz-uzun"; tr_.appendChild(td); });
                gv.appendChild(tr_);
            });
            tb.appendChild(gv); sar.appendChild(tb);
            if (!idx.length) sar.appendChild(elYap("div", "ft-bos", "Süzgeçlerle eşleşen satır yok."));
            sar.scrollLeft = x0;
        };
        tabloCiz();
        return kutu;
    };

    /* ---- İLK SATIRLAR: tablo eklenince ilk 20 satırı gösterilir (sunucu tabloyu baştan sona okumaz; satırlar
       kaydedilmez, sayfa açıldıkça yeniden istenir). Geniş tablo kendi kutusunda yatay kayar. ---- */
    /* ---- DİL MODELİNİN TABLO YORUMU (01 ve 03). Sunucu GÖRÜLEN ilk N satırdan kolon bulgularını Python ile hesaplar; KOLONLAR
       ARASI BULGULARI ise dayanağı belli satırlarda ölçer (kolon özetinin rastgele satırları; yoksa tablonun ilk satırları).
       Dil modeli bunları ve varsa 02 Tablo Açıklamasını okuyup yazar; ilişkiyi yalnız o bulgulardan yazabilir (sunucu denetler).
       Yorumlar saklanır: öncekiler çipten seçilip okunur. Tablo açıklaması sonradan yazılırsa yorum kendiliğinden yenilenir.
       Kolon yorumları 03'te görünür ve düzenlenebilir. (Eski kayıtlardaki «degisim» bölümü artık gösterilmez.) ---- */
    const YORUM_BOLUM = [["iliskiler", "Kolonlar Arası İlişkiler"], ["hassas", "Hassas Bilgiler"], ["kalite", "Veri Kalitesi"],
                         ["uretilebilir", "Modele Girecek Veri İçin Üretilebilecekler"]];
    /* KOLONLAR ARASI BULGULAR (kodun ölçtüğü; yorumla birlikte saklanır): dayanağı çipte, bulgular tabloda. Dayanak:
       rastgele satırlar / tablonun tamamı (mavi: bilgi) ya da ilk satırlar (sarı: tablonun tamamını temsil etmeyebilir). */
    const YORUM_ZAYIF = { az_satir: ["Az satır", "Bakılan satır 1.000 satırdan az: bulgu kesin sayılmaz"],
                          az_tekrar: ["Az satır", "Değer başına düşen satır az: bulgu kesin sayılmaz"] };
    const yorumOran = b => {
        if (!b.bakilan) return "Yok";
        if (b.uyan >= b.bakilan) return "%100";
        const y = Math.floor(1000 * b.uyan / b.bakilan) / 10;           /* (aşağı yuvarlanır: hepsi uymuyorsa %100 yazmaz) */
        return ftOran(y / 100);
    };
    const yorumKanit = (il, bolum) => {
        const d = bolum("kts-yorum-kanit", "Kolonlar Arası Bulgular"), bas = elYap("div", "kts-yorum-kanit-bas");
        bas.appendChild(d.firstChild);
        /* DAYANAK: hızlı taramanın okuduğu dosyalardan seçilen satırlar tablonun tamamından rastgele seçilmiş DEĞİLDİR (okunmayan
           dosyalar farklı olabilir): «rastgele» diye sunulmaz, sarıdır. Her bulgunun tablonun tamamındaki sayımı son kolondadır. */
        const ilk = il.yontem === "ilk", tam = il.yontem === "tamami", hizli_ = !ilk && !tam && il.kaynak === "hizli";
        const cip = elYap("span", "kts-cip kts-yorum-dayanak " + (ilk || hizli_ ? "sari" : "mavi"),
            (tam ? "Tablonun tamamı: " : ilk ? "İlk " : hizli_ ? "Hızlı taramanın dosyalarından " : "Rastgele ") + ftBinlik(il.satir) + " satır");
        cip.title = (ilk ? "Bulgular tablonun ilk satırlarında ölçüldü; ilk satırlar tablonun tamamını temsil etmeyebilir. Kolon özeti yeniden hesaplanınca ilişkiler rastgele satırlarda ölçülür; sonraki yorum onlara dayanır"
            : tam ? "Bulgular tablonun bütün satırlarında ölçüldü"
            : hizli_ ? "Bulgular, hızlı taramanın okuduğu dosyalardan seçilen satırlarda ölçüldü; bu satırlar tablonun tamamını temsil etmeyebilir. «Bakılan Satır» ve «Uyan Satır» yalnız bu satırlar içindir; tablonun tamamındaki durum son kolondadır"
            : "Bulgular, kolon özeti hesaplanırken tablodan rastgele seçilen satırlarda ölçüldü. «Bakılan Satır» ve «Uyan Satır» yalnız bu satırlar içindir; tablonun tamamındaki durum son kolondadır")
            + (il.filtreli ? ". Ön filtreden geçen satırlar" : "") + ". Sayıları kod hesapladı";
        bas.appendChild(cip);
        d.appendChild(bas);
        const liste = il.bulgular || [];
        if (!liste.length) { const yok = elYap("span", "kts-cip gri kts-yorum-kanit-yok", "Yok"); yok.title = "Bu satırlarda kolonlar arasında belirgin bir ilişki ölçülmedi"; bas.appendChild(yok); return; }
        const sar = elYap("div", "kts-yorum-sar"), tb = elYap("table", "dg-tablo kts-yorum-tablo kts-kanit-tablo"), hr = elYap("tr");
        ["İlişki", "Kolonlar", "Bakılan Satır", "Uyan Satır", "Oran", "Tablonun Tamamı"].forEach(x => hr.appendChild(elYap("th", "", x)));
        /* TABLONUN TAMAMI: ilişki bütün satırlarda SAYILDIYSA uymayan satır sayısı (kod saydı); sayılmadıysa «Doğrulanmadı»
           (seçilen satırların hepsinde uysa bile tablonun tamamı için bir şey söylemez). */
        const tamCip = b => {
            const t_ = b.tam || (tam ? { durum: "sayildi", bakilan: b.bakilan, uyan: b.uyan } : { durum: "yok" });
            let c_;
            if (t_.durum === "sayildi") {
                const uymayan = (t_.bakilan || 0) - (t_.uyan || 0);
                c_ = !t_.bakilan ? elYap("span", "kts-cip gri kts-kanit-tam", "Bakılacak satır yok")
                    : uymayan > 0 ? elYap("span", "kts-cip sari kts-kanit-tam", ftBinlik(uymayan) + " satır uymuyor") : elYap("span", "kts-cip yesil kts-kanit-tam", "Hepsi uyuyor");
                c_.title = "Tablonun tamamında " + ftBinlik(t_.bakilan || 0) + " satıra bakıldı; " + ftBinlik(t_.uyan || 0) + " tanesi uyuyor. Kod saydı";
            } else if (t_.durum === "sayilamadi") {
                c_ = elYap("span", "kts-cip gri kts-kanit-tam", "Sayılamadı");
                c_.title = "Bu ilişki tablonun tamamında sayılamadı" + (t_.neden ? ": " + t_.neden : "") + ". Yalnız seçilen satırlarda ölçüldü";
            } else {
                c_ = elYap("span", "kts-cip sari kts-kanit-tam", "Doğrulanmadı");
                c_.title = "Bu ilişki yalnız seçilen satırlarda ölçüldü; tablonun tamamında sayılmadı. Seçilen satırların hepsinde uyması tablonun tamamında uyduğunu göstermez. Kolon özeti tablonun tamamıyla hesaplanınca sayılır";
            }
            return c_;
        };
        const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
        const gv = elYap("tbody");
        liste.forEach(b => {
            const tr_ = elYap("tr"), ad = elYap("td", "", b.ad || "");
            const z = YORUM_ZAYIF[b.zayif];
            if (z) { const zc = elYap("span", "kts-cip sari kts-kanit-zayif", z[0]); zc.title = z[1]; ad.append(" ", zc); }
            const tdT = elYap("td", ""); tdT.appendChild(tamCip(b));
            tr_.append(ad, elYap("td", "gl-dg-kolon", b.gosterim || (b.kolonlar || []).join(", ")), elYap("td", "", ftBinlik(b.bakilan)), elYap("td", "", ftBinlik(b.uyan)), elYap("td", "", yorumOran(b)), tdT);
            gv.appendChild(tr_);
        });
        tb.appendChild(gv); sar.appendChild(tb); d.appendChild(sar);
    };
    const yorumIste = ad => {
        const k = kartlar[ad];
        if (!k) return;
        const n = (onz[ad] && onz[ad].veri && onz[ad].veri.istenen) || onzSatir[ad] || (veri && veri.onizleme_satir) || 20;
        k.yorumHata = ""; k.yorumSecili = null;
        istek("yorumla", { tablo: ad, satir: n, sessiz: true }).then(j => { if (!(j && j.tamam)) { k.yorumHata = (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi."; k.yorumImza = ""; ciz(); } });
    };
    const yorumCiz = (t, k) => {
        const is_ = t.yorum_is || {}, liste = t.yorumlar || [], calisiyor = is_.durum === "calisiyor";
        /* YORUM İKİ DAYANAKLA istenir: ilk satırlar VE kolon özeti. «Dil Modeline Yorumlat» 01'de (ilk satırlarda) YOKTUR:
           Genel Bakış'ta, kolon özetinin hemen altındaki yorum kutusunda ve kolon açıklamalarında durur; kolon özeti yokken
           görünmez (20 satıra bakıp «benzersiz» demesin: o hüküm tablonun tamamından hesaplanan özetten gelir). */
        const yorumDugme = b => { b.hidden = !t.yorum_hazir && !calisiyor; b.disabled = calisiyor; b.textContent = calisiyor ? "Yorumlanıyor" : "Dil Modeline Yorumlat";
            b.title = calisiyor ? "Dil modeli yorumluyor" : "Dil modeli, kolon özetinden ve görülen ilk satırlardan tabloyu ve kolonları yorumlar; tablo açıklaması varsa onu da okur"; };
        if (k.yorumBtn03) yorumDugme(k.yorumBtn03);
        /* iş bitti: kolon yorumları 03'e HEMEN yansısın; en yeni yorum seçilsin */
        if (k.yorumOnceki === "calisiyor" && !calisiyor) { k.yorumSecili = null; istek("kolonlar", { tablo: t.ad, kolonlar_tablo: t.ad }).then(() => tabloCiz(t.ad)); }
        k.yorumOnceki = is_.durum || "";
        const el = k.yorumKutu;
        if (!el) return;
        const den_ = t.yorum_denetim || null;
        const imza_ = JSON.stringify([is_.durum || "", is_.hata || "", is_.sure || 0, is_.asama || "", liste.map(y => y.zaman), k.yorumSecili || 0, k.yorumHata || "", den_ ? den_.zaman : 0, !!t.yorum_hazir]);
        if (imza_ === k.yorumImza && el.isConnected) return;
        k.yorumImza = imza_;
        el.textContent = "";
        const hata_ = !calisiyor && (k.yorumHata || (is_.durum === "hata" ? is_.hata : ""));
        el.hidden = !calisiyor && !liste.length && !hata_ && !t.yorum_hazir && is_.durum !== "iptal";
        if (el.hidden) return;
        /* başlık: ad, (yorum yokken «Yok»), yorumların çipleri ve en sağda «Dil Modeline Yorumlat» */
        const bas = elYap("div", "kts-yorum-bas");
        bas.appendChild(elYap("b", "kts-yorum-baslik", "Dil Modelinin Yorumu"));
        const iste_ = elYap("button", "dg-toplu-btn kts-yorum-iste", "");
        iste_.type = "button"; iste_.onclick = () => yorumIste(t.ad);
        yorumDugme(iste_);
        el.appendChild(bas);
        if (calisiyor) el.appendChild(isSatiri("kts-yorum-is", "Dil modeli tabloyu yorumluyor" + (is_.asama && is_.asama !== "iptal ediliyor" ? ": " + is_.asama : "") + ". Geçen süre " + sureYaz(is_.sure) + ".", t.ad, "yorum", is_));
        else if (is_.durum === "iptal") el.appendChild(iptalNotu("kts-yorum-iptal"));
        if (hata_) { const h_ = elYap("div", "gl-olcum-uyari kts-is-hata kts-yorum-hata"); h_.append(elYap("b", "", "Dil modeli yorumlayamadı"), elYap("span", "", hata_)); el.appendChild(h_); }
        if (!liste.length) { const y0 = elYap("span", "kts-cip gri kts-yorum-yok", "Yok"); y0.title = "Bu tablo için henüz yorum istenmedi"; bas.append(y0, iste_); return; }
        const son = liste[liste.length - 1].zaman;
        const sec = liste.some(y => y.zaman === k.yorumSecili) ? k.yorumSecili : son, y = liste.find(x => x.zaman === sec), yr = y.yorum || {};
        /* yorumlar (yeniden eskiye): tıklanabilir çip; seçilen okunur (öncesi ve sonrası karşılaştırılabilir) */
        const cipler = elYap("div", "gp-suz-cipler kts-yorum-surum");
        cipler.setAttribute("role", "group"); cipler.setAttribute("aria-label", "Gösterilecek yorum");
        liste.slice().reverse().forEach(x => {
            const b = elYap("button", "gp-suz-cip" + (x.zaman === sec ? " secili" : ""),
                (x.zaman === son ? "Son: " : "Önceki: ") + gpTarih(x.zaman) + " · " + ftBinlik(x.satir) + " satır" + (x.ozet ? " + kolon özeti" : "") + " · " + (x.aciklamali ? "tablo açıklamasıyla" : "tablo açıklaması yokken"));
            if (x.ozet) b.title = "Kolon özeti: " + (x.ozet.tam ? "tablonun tamamı, " : "tablonun ilk satırları, ") + ftBinlik(x.ozet.satir) + " satır" + (x.ozet.ornek ? "; bir bölüm ölçü yaklaşık (hızlı taramadan)" : "") + (x.ozet.kismi ? "; hesap sürerken alındı" : "");
            else b.title = "Bu yorum kolon özeti olmadan, yalnız ilk satırlardan yazılmıştı";
            b.type = "button"; b.setAttribute("aria-pressed", x.zaman === sec ? "true" : "false");
            b.onclick = () => { k.yorumSecili = x.zaman; yorumCiz(t, k); };
            cipler.appendChild(b);
        });
        bas.appendChild(cipler);
        /* KOLON ÖZETİ YENİLENDİ: son yorum yeni özetle denetlendi ve geçerli bulundu (yeşil: sorun yok). Hatalı bulunan
           yorum kendiliğinden yenilenir; yenisi gelene kadar nedeni sarı yazar. */
        if (den_ && den_.yorum_zaman === son && sec === son) {
            const dc = elYap("span", "kts-cip kts-yorum-denetim " + (den_.sonuc === "gecerli" ? "yesil" : "sari"),
                den_.sonuc === "gecerli" ? "Yeni kolon özetiyle denetlendi: geçerli" : "Yeni kolon özetiyle çelişiyor: yenileniyor");
            dc.title = (den_.sonuc === "gecerli" ? "Kolon özeti yenilendi; yorumdaki hükümler yeni özetle çelişmiyor. Denetim: " : "Denetim: ") + gpTarih(den_.zaman)
                + ((den_.neden || []).length ? ". " + den_.neden.join("; ") : "");
            bas.appendChild(dc);
        }
        bas.appendChild(iste_);
        const bolum = (sinif, baslik) => { const d = elYap("div", "kts-yorum-bolum " + sinif); d.appendChild(elYap("b", "kts-yorum-bolum-ad", baslik)); el.appendChild(d); return d; };
        if (yr.ozet) bolum("kts-yorum-ozet", "Özet").appendChild(elYap("p", "", yr.ozet));
        const maddeler = (anahtar, baslik) => { if (!(yr[anahtar] || []).length) return; const ul = elYap("ul", "kts-yorum-liste"); yr[anahtar].forEach(m => ul.appendChild(elYap("li", "", m))); bolum("kts-yorum-" + anahtar, baslik).appendChild(ul); };
        if ((yr.kolonlar || []).length) {
            const sar = elYap("div", "kts-yorum-sar"), tb = elYap("table", "dg-tablo kts-yorum-tablo"), hr = elYap("tr");
            hr.append(elYap("th", "", "Kolon"), elYap("th", "", "Yorum"));
            const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
            const gv = elYap("tbody");
            yr.kolonlar.forEach(c => { const tr_ = elYap("tr"); tr_.append(elYap("td", "gl-dg-kolon", c.ad), elYap("td", "", c.yorum)); gv.appendChild(tr_); });
            tb.appendChild(gv); sar.appendChild(tb);
            bolum("kts-yorum-kolonlar", "Kolonlar").appendChild(sar);
        }
        /* kodun ölçtüğü bulgular, dil modelinin onlar hakkındaki yorumundan HEMEN ÖNCE (eski yorumda kayıt yoktur: çizilmez) */
        if (y.iliski && Array.isArray(y.iliski.bulgular)) yorumKanit(y.iliski, bolum);
        YORUM_BOLUM.forEach(x => maddeler(x[0], x[1]));
    };
    /* İLK SATIRLAR OKUNURKEN «İptal»: okuma sunucuda kesilemez (tek istek); ekran beklemeyi bırakır ve GEÇ GELEN CEVAP
       YOK SAYILIR (her isteğin sıra numarası vardır: yalnız son, iptal edilmemiş isteğin cevabı işlenir). */
    const onizlemeIste = ad => {
        if (onz[ad] && onz[ad].durum === "yukleniyor") return;
        const no_ = ++onzSira;
        onz[ad] = { durum: "yukleniyor", no: no_ };
        onizlemeCiz(ad);
        istek("onizleme", Object.assign({ tablo: ad, onz_no: no_ }, onzSatir[ad] ? { satir: onzSatir[ad] } : {}));
    };
    const onizlemeIptal = ad => { onz[ad] = { durum: "iptal" }; onizlemeCiz(ad); };
    const onizlemeCiz = ad => {
        const k = kartlar[ad];
        if (!k) return;
        const el = k.onz, o = onz[ad] || {}, g_ = gor(ad);
        el.textContent = "";
        const bas = bolumBas(bolumNo(veri && veri.tablolar.find(x => x.ad === ad), 1) || "1.1", "İlk " + ftBinlik((o.veri && o.veri.istenen) || onzSatir[ad] || (veri && veri.onizleme_satir) || 20) + " Satır");
        const bilgiEl = elYap("span", "kts-onz-bilgi", o.veri ? ftBinlik(o.veri.adet) + " satır, " + ftBinlik(o.veri.kolonlar.length) + " kolon gösteriliyor. Tablo baştan sona okunmaz; yalnız ilk satırlar çekilir."
            : "");
        bas.appendChild(bilgiEl);
        if (o.veri && (o.veri.atlanan || []).length) {
            /* BAŞKA TABLODAN ALINAN kolonlar (ve onlara bakan yeni kolonlar) ilk satırlarda hesaplanmaz: adları gri çiple */
            const l_ = o.veri.atlanan, c_ = elYap("span", "kts-cip gri kts-onz-atlanan", "İlk satırlarda yok: " + l_.slice(0, 4).join(", ") + (l_.length > 4 ? " +" + ftBinlik(l_.length - 4) : ""));
            c_.title = "Başka tablodan alınan kolonlar ve onlardan üretilen yeni kolonlar ilk satırlarda hesaplanmaz (öteki tablo burada okunmaz); kolon özetinde ve oluşturulan veri setlerinde yer alır: " + l_.join(", ");
            bas.appendChild(c_);
        }
        if (o.veri) {
            /* GÖSTERGE PANELİ: bu tablonun KALAN kolonlarıyla bir pano kurar, tablonun TAMAMINDA hesabı başlatır ve
               Gösterge Paneli'nde açar (kolon özeti gerekmez; panoda dönem ve segmente göre süzülür) */
            const t_ = veri && veri.tablolar.find(x => x.ad === ad);
            if (t_) {
                const pano = elYap("button", "kts-onz-pano");
                pano.type = "button";
                pano.append(elYap("span", "kts-onz-pano-arti", "+"), elYap("span", "kts-onz-pano-ad", "Gösterge Paneli Oluştur"));
                pano.title = "Bu tablonun kalan kolonlarıyla bir pano kurar; tablonun tamamında hesabı başlatır ve Gösterge Paneli'nde açar";
                pano.onclick = () => { pano.disabled = true; gostergeTablodanOlustur(ad, kisaAd(t_), (kol[ad] || []).map(r => r.ad)).then(j => { pano.disabled = false; if (j && !j.tamam) hataYaz(j.hata === true ? j.cevap : j.hata); }); };
                bas.appendChild(pano);
            }
        }
        el.appendChild(bas);
        if (o.durum === "hata") {
            const h_ = elYap("div", "gl-olcum-uyari kts-is-hata");
            h_.append(elYap("b", "", "İlk satırlar okunamadı"), elYap("span", "", o.hata || ""));
            el.appendChild(h_);
            const yeniden = elYap("button", "dg-toplu-btn kts-onz-yeniden", "Yeniden Dene");
            yeniden.type = "button";
            yeniden.onclick = () => onizlemeIste(ad);
            el.appendChild(yeniden);
            return;
        }
        if (o.durum === "iptal") {
            el.appendChild(iptalNotu("kts-onz-iptal"));
            const yeniden = elYap("button", "dg-toplu-btn kts-onz-yeniden", "İlk Satırları Getir");
            yeniden.type = "button";
            yeniden.onclick = () => onizlemeIste(ad);
            el.appendChild(yeniden);
            return;
        }
        if (!o.veri) {
            const d_ = elYap("div", "gl-not kts-is kts-onz-is");
            const ib_ = elYap("button", "islem-iptal kts-is-iptal", "İptal");
            ib_.type = "button"; ib_.title = "Beklemeyi bırakır; ilk satırları sonra yeniden isteyebilirsiniz"; ib_.onclick = () => onizlemeIptal(ad);
            d_.append(elYap("span", "kts-is-metin", "İlk satırlar getiriliyor."), ib_);
            el.appendChild(d_);
            return;
        }
        if (!o.veri.adet) { el.appendChild(elYap("div", "gl-not", "Tabloda satır yok.")); return; }
        el.appendChild(onizlemeTablosu(ad, o.veri, bilgiEl));
        /* dil modelinin yorumu ilk satırların değil KOLON ÖZETİNİN altındadır (ikisine birden dayanır); düğmeleri
           yeniden kurulduğu için durumu yenilenir */
        const ty_ = veri && veri.tablolar.find(x => x.ad === ad);
        if (ty_) yorumCiz(ty_, k);
    };

    /* ---- KOLON ÖZETİ. Sunucu TABLONUN TAMAMINDAN hesaplar (sunucu tablosunda veritabanında, diğerlerinde tablo baştan
       sona okunarak; başlıkta yazar). Bütün sayılar sunucudan gelir. TÜRE GÖRE AYRI TABLO: sürekli sayısal, KATEGORİK
       (en çok 250 farklı değer; tam sayı kodları dahil), metin ve tarih kolonları ayrı tablolarda; her tabloda yalnız o
       türe UYAN ölçüler var. Kategorik kolonda «Değerleri Gör» bütün değerleri, satır sayılarını ve oranlarını açar
       (istenince sunucudan gelir). Metin kolonlarında METİN TÜRÜ yazar: serbest metin dil işleme adayıdır. ---- */
    const ozetSayi = x => {
        if (x === null || x === undefined || x === "") return "";
        if (typeof x !== "number") return String(x);
        if (Number.isInteger(x)) return ftBinlik(x);
        const m = Math.abs(x), p = m.toFixed(m >= 100 ? 2 : 4).replace(/0+$/, "").replace(/\.$/, "").split(".");
        return (x < 0 ? "-" : "") + ftBinlik(Number(p[0])) + (p[1] ? "," + p[1] : "");
    };
    const ozetOran = x => (x === null || x === undefined ? "" : ftOran(x));
    const ozetTekil = o => (o.tekil_yaklasik
        ? { duz: "≈ " + ftBinlik(o.tekil), ipucu: "Yaklaşık (Spark ile hızlı sayım; hata payı yaklaşık yüzde bir). Kategorik kolonlarda sayı kesindir" }
        : ftBinlik(o.tekil) + (o.tekil_alt ? " ve üzeri" : ""));
    /* ZAMAN ARALIĞI: en erken ile en geç tarih arası; AYNI süre gün, ay ve yıl olarak (1 ay = 30,4375 gün, 1 yıl = 365,25 gün). */
    const ozetOndalik = x => { const y = Math.round(x * 10) / 10, t_ = Math.trunc(y); return ftBinlik(t_) + (y === t_ ? "" : "," + Math.round(Math.abs(y - t_) * 10)); };
    const ozetAralik = o => (o.gun === null || o.gun === undefined || o.gun === "" ? ""
        : { duz: ftBinlik(o.gun) + " gün · " + ozetOndalik(o.gun / 30.4375) + " ay · " + ozetOndalik(o.gun / 365.25) + " yıl",
            ipucu: "En erken ile en geç tarih arasındaki süre; aynı süre gün, ay ve yıl olarak (1 ay 30,44 gün, 1 yıl 365,25 gün sayılır)" });
    const ozetEnSik = o => ((o.en_sik || []).length ? o.en_sik.map(e => e[0] + " (" + ftOran(e[1]) + ")").join(" · ") : "");
    /* TOPLAM DEĞER: farklı değerlerin İÇİNDEN sayıldığı boş olmayan değer sayısı. «Yaklaşık» kolonda hızlı taramada bakılan
       değerlerdir (tablonun tamamı değil): «≈ 815.781 tekil» ancak kaç değerin içinden olduğu bilinince anlamlıdır. */
    let ozetTaban = { satir: 0, ornek: 0 };          /* çizilen özetin satır sayıları (eski özette toplam değer bundan türetilir) */
    const ozetToplam = o => {
        const ipucu = o.ornekten ? "Hızlı taramada bakılan boş olmayan değer sayısı; tekil değer bunların içinden sayıldı (tablonun tamamı değil)"
                                 : "Boş olmayan değer sayısı; tekil değer bunların içinden sayıldı";
        if (o.dolu !== null && o.dolu !== undefined) return { duz: ftBinlik(o.dolu), ipucu: ipucu };
        /* bu sürümden ÖNCE hesaplanmış özet: sayı saklanmamış; bakılan satır × (1 − boş oranı) ile yaklaşık yazılır */
        const taban = o.ornekten ? ozetTaban.ornek : ozetTaban.satir;
        if (!taban || o.bos === null || o.bos === undefined) return { gri: "…", ipucu: "Özet yeniden hesaplanınca gelir" };
        return { duz: "≈ " + ftBinlik(Math.round(taban * (1 - o.bos))), ipucu: ipucu + ". Yaklaşık: bakılan satır sayısı ile boş oranından (özet yeniden hesaplanınca kesin yazar)" };
    };
    const OZET_ORTAK = [["Boş Oranı", o => ozetOran(o.bos)], ["Toplam Değer", ozetToplam], ["Tekil Değer", ozetTekil]];
    /* HESAP SÜRERKEN yüzdelikleri henüz gelmemiş sayı kolonu: hücrede «…» (hesaplanıyor). */
    const ozetYuzde = a => o => ((o.bekleyen || []).indexOf("yuzdelik") >= 0 ? { gri: "…", ipucu: "Hesaplanıyor: yüzdelikler son adımda gelir" } : ozetSayi(o[a]));
    const OZET_GRUP = [
        { tur: "sayısal", sinif: "sayisal", baslik: "Sayısal Kolonlar", sec: o => o.tur === "sayısal" && !o.kimlik, kolonlar: OZET_ORTAK.concat([["En Küçük", o => ozetSayi(o.min)], ["%1", ozetYuzde("p1")], ["%5", ozetYuzde("p5")],
            ["Medyan", ozetYuzde("medyan")], ["Ortalama", o => ozetSayi(o.ort)], ["%95", ozetYuzde("p95")], ["%99", ozetYuzde("p99")], ["En Büyük", o => ozetSayi(o.max)],
            ["Standart Sapma", o => ozetSayi(o.std)], ["Sıfır Oranı", o => ozetOran(o.sifir)], ["Negatif Oranı", o => ozetOran(o.negatif)]]) },
        { tur: "kategorik", sinif: "kategorik", baslik: "Kategorik Kolonlar", kolonlar: [["Tip", o => (o.kaynak_tur === "sayısal" ? "Sayı" : "Metin")], ["Boş Oranı", o => ozetOran(o.bos)], ["Toplam Değer", ozetToplam], ["Farklı Değer", o => ftBinlik(o.tekil)],
            ["En Sık Değerler", ozetEnSik], ["Bütün Değerler", () => ({ dugme: true })],
            ["Takvim", o => (o.takvim ? { takvim: true } : { gri: "-", ipucu: "Dönem kolonu değil" }), rs => rs.some(r => r.ozet && r.ozet.takvim)]] },
        /* KİMLİK BENZERİ sayı kolonu (müşteri numarası gibi): ortalama, sapma, yüzdelik bir şey söylemez; hesaplanmaz. */
        { tur: "kimlik", sinif: "kimlik", baslik: "Kimlik Benzeri Kolonlar", sec: o => o.tur === "sayısal" && !!o.kimlik,
          kolonlar: OZET_ORTAK.concat([["En Küçük", o => ozetSayi(o.min)], ["En Büyük", o => ozetSayi(o.max)], ["Neden Kimlik Benzeri", o => o.kimlik || ""]]) },
        { tur: "metin", sinif: "metin", baslik: "Metin Kolonları", kolonlar: OZET_ORTAK.concat([["En Kısa Uzunluk", o => ozetSayi(o.uz_min)], ["Ortalama Uzunluk", o => ozetSayi(o.uz_ort)], ["En Uzun Uzunluk", o => ozetSayi(o.uz_max)],
            ["Ortalama Kelime", o => ozetSayi(o.kelime_ort)],
            ["Metin Türü", o => (o.metin_turu === "serbest" ? { mavi: ((veri.metin_turu || {}).serbest || "Serbest metin") + " · dil işleme adayı", ipucu: "Ortalama kelime sayısı yüksek: içinde serbest yazı var. Bu kolondan dil işleme ile ayrıca değişken üretilebilir" }
                : o.metin_turu === "kisisel" ? { gri: ((veri.metin_turu || {}).kisisel || "Kişisel veri"), ipucu: "Değerleri saklanmaz ve dil modeline gitmez: " + (o.saklanmaz || "") }
                : o.metin_turu ? ((veri.metin_turu || {})[o.metin_turu] || o.metin_turu) : "")]]) },
        /* TAKVİM (tablonun tamamından): veri günlük mü aylık mı, aralıkta eksik gün / ay var mı; dökümü düğmeyle açılır.
           Kolon tanımının üçüncü öğesi (varsa) koşuldur: sütun yalnız gruptaki kolonlardan biri için doluysa çizilir. */
        { tur: "tarih", sinif: "tarih", baslik: "Tarih Kolonları", kolonlar: OZET_ORTAK.concat([["En Erken", o => o.min || ""], ["En Geç", o => o.max || ""], ["Zaman Aralığı", ozetAralik],
            ["Düzey", o => (o.takvim ? (o.takvim.duzey === "ay" ? "Aylık" : "Günlük") : { gri: "-", ipucu: "Takvim hesaplanmadı" }), rs => rs.some(r => r.ozet && r.ozet.takvim)],
            ["Eksik", o => (!o.takvim ? { gri: "-", ipucu: "Takvim hesaplanmadı" } : o.takvim.duzey === "ay" ? ftBinlik(o.takvim.eksik_ay) + " ay" : ftBinlik(o.takvim.eksik_gun || 0) + " gün · " + ftBinlik(o.takvim.eksik_ay) + " ay"), rs => rs.some(r => r.ozet && r.ozet.takvim)],
            ["Takvim", o => (o.takvim ? { takvim: true } : { gri: "-", ipucu: "Takvim hesaplanmadı" }), rs => rs.some(r => r.ozet && r.ozet.takvim)]]) }
    ];
    const ozetDolu = r => !!r.ozet && !r.ozet.bekliyor && r.ozet.bos !== 1 && r.ozet.bos !== null && r.ozet.bos !== undefined;
    /* TARİH KOLONUNUN TAKVİMİ: özet satırı, eksik aylar ve YIL / AY / GÜN dökümü (satır sayısı, oran, çubuk). Sayılar
       sunucudan (tablonun tamamından); düzey düğmeyle değişir. */
    const takvimKutusu = (kolon, d_, g_, yenile) => {
        const kutu = elYap("div", "kts-dag kts-takvim");
        if (!d_ || d_.durum === "yukleniyor") { kutu.appendChild(elYap("div", "gl-not kts-is", "Takvim getiriliyor.")); return kutu; }
        if (d_.durum === "hata") { kutu.appendChild(iskBulgu("", "Takvim getirilemedi", d_.hata || "")); return kutu; }
        const v_ = d_.veri, o = v_.ozet, aylik = o.duzey === "ay";
        kutu.appendChild(elYap("div", "gl-not kts-dag-bilgi kts-takvim-bilgi", "«" + kolon + "»: " + o.ilk + " ile " + o.son + " arası; " + (aylik ? "aylık veri" : "günlük veri") + "; " + ftBinlik(o.ay) + " farklı ay"
            + (aylik ? "" : ", " + ftBinlik(o.gun) + " farklı gün; aralıkta eksik gün " + ftBinlik(o.eksik_gun || 0)) + "; aralıkta eksik ay " + ftBinlik(o.eksik_ay) + "."
            + (o.saatli ? " Saat bilgisi var." : "") + (o.gecersiz ? " Tarih olmayan ya da 1900 - 2100 dışı " + ftBinlik(o.gecersiz) + " satır aralığa katılmadı." : "")));
        if (o.eksik_ay) {
            const e_ = elYap("div", "kts-takvim-eksik");
            e_.appendChild(elYap("b", "", "Eksik aylar"));
            (o.eksik_ay_liste || []).forEach(a_ => e_.appendChild(elYap("span", "kts-cip sari", a_)));
            if (o.eksik_ay > (o.eksik_ay_liste || []).length) e_.appendChild(elYap("span", "kts-ozet-grup-sayi", "ve " + ftBinlik(o.eksik_ay - o.eksik_ay_liste.length) + " ay daha"));
            kutu.appendChild(e_);
        }
        g_.takvimDuzey = g_.takvimDuzey || {};
        const duzeyler = [["yil", "Yıl"], ["ay", "Ay"]].concat(aylik ? [] : [["gun", "Gün"]]);
        const secili = duzeyler.some(x => x[0] === g_.takvimDuzey[kolon]) ? g_.takvimDuzey[kolon] : "ay";
        const sekme = elYap("div", "kts-isk-dugme kts-takvim-sekme");
        duzeyler.forEach(x => {
            const b_ = elYap("button", "dg-toplu-btn kts-takvim-duzey" + (x[0] === secili ? " secili" : ""), x[1]);
            b_.type = "button";
            b_.setAttribute("aria-pressed", x[0] === secili ? "true" : "false");
            b_.onclick = () => { g_.takvimDuzey[kolon] = x[0]; yenile(); };
            sekme.appendChild(b_);
        });
        kutu.appendChild(sekme);
        const satirlar = secili === "gun" ? v_.gun.map(r => [r[0], r[1], v_.satir ? r[1] / v_.satir : null]) : v_[secili];
        if (secili === "gun" && v_.gun_toplam > v_.gun.length)
            kutu.appendChild(elYap("div", "gl-not kts-takvim-not", "En yeni " + ftBinlik(v_.gun.length) + " gün gösteriliyor (toplam " + ftBinlik(v_.gun_toplam) + " gün); tamamı ay ve yıl dökümünde."));
        const sar = elYap("div", "kts-dag-sar");
        sar.tabIndex = 0;
        sar.setAttribute("aria-label", kolon + " kolonunun takvimi");
        const tb = elYap("table", "dg-tablo kts-dag-tablo kts-takvim-tablo"), hr = elYap("tr"), gv = elYap("tbody");
        [secili === "yil" ? "Yıl" : secili === "ay" ? "Ay" : "Gün", "Satır", "Oran", ""].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
        const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
        const enCok = Math.max.apply(null, satirlar.map(r => r[1]).concat([1]));
        satirlar.forEach(r => {
            const tr_ = elYap("tr"), cubuk = elYap("td", "kts-dag-cubuk"), ic = elYap("span", "");
            ic.style.width = Math.max(1, Math.round(100 * r[1] / enCok)) + "%";
            cubuk.appendChild(ic);
            tr_.append(elYap("td", "kts-ozet-kolon", r[0]), elYap("td", "", ftBinlik(r[1])), elYap("td", "", r[2] === null || r[2] === undefined ? "-" : ftOran(r[2])), cubuk);
            gv.appendChild(tr_);
        });
        tb.appendChild(gv); sar.appendChild(tb); kutu.appendChild(sar);
        return kutu;
    };
    /* KATEGORİK KOLONUN DEĞERLERİ: değer, satır sayısı, oran ve oran çubuğu (çoktan aza); boş satırlar en sonda. */
    const dagilimKutusu = (kolon, d_) => {
        const kutu = elYap("div", "kts-dag");
        if (!d_ || d_.durum === "yukleniyor") { kutu.appendChild(elYap("div", "gl-not kts-is", "Değerler getiriliyor.")); return kutu; }
        if (d_.durum === "hata") { kutu.appendChild(iskBulgu("", "Değerler getirilemedi", d_.hata || "")); return kutu; }
        const v_ = d_.veri, satirlar = v_.degerler.slice();
        kutu.appendChild(elYap("div", "gl-not kts-dag-bilgi", "«" + kolon + "»: " + ftBinlik(satirlar.length) + " farklı değer, " + ftBinlik(v_.satir) + " satır. Oranlar toplam satıra göre."));
        if (v_.bos > 0) satirlar.push(["(boş)", v_.bos, v_.satir ? v_.bos / v_.satir : null, true]);
        const sar = elYap("div", "kts-dag-sar");
        sar.tabIndex = 0;
        sar.setAttribute("aria-label", kolon + " kolonunun değerleri ve oranları");
        const tb = elYap("table", "dg-tablo kts-dag-tablo");
        const hr = elYap("tr");
        ["Değer", "Satır", "Oran", ""].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
        const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
        const gv = elYap("tbody");
        const enCok = Math.max.apply(null, satirlar.map(r => r[1]).concat([1]));
        satirlar.forEach(r => {
            const tr_ = elYap("tr", r[3] ? "kts-dag-bos" : "");
            const cubuk = elYap("td", "kts-dag-cubuk"), ic = elYap("span", "");
            ic.style.width = Math.max(1, Math.round(100 * r[1] / enCok)) + "%";
            cubuk.appendChild(ic);
            tr_.append(elYap("td", "kts-ozet-kolon", r[0]), elYap("td", "", ftBinlik(r[1])), elYap("td", "", r[2] === null || r[2] === undefined ? "-" : ftOran(r[2])), cubuk);
            gv.appendChild(tr_);
        });
        tb.appendChild(gv); sar.appendChild(tb); kutu.appendChild(sar);
        return kutu;
    };
    /* ================================================================================================================
       DÜZENLEME ve ÖRNEKLEM blokları (yukarıdan aşağı): 03 ve 05 HAZIRLIK ADIMLARI (yapılandırmada) -> 09 PROFİL -> 10 ÖNERİ -> 11 ÖZETLEME ->
       12 SADE VERİ SETİ -> 13 ÖRNEKLEM STRATEJİSİ -> 14 ÖRNEKLEM VERİ SETİ. Buraya gelindiğinde veri görülmüş ve tablo tanımlanmıştır (kimlik,
       hedef, dönem). Seçimlerin hepsi hemen kaydedilir; seçenek listeleri ve sayılar sunucudan gelir. Kaynak veri hiçbir
       adımda değişmez. Sade tablonun kendi sekmesinde düzenleme bloğu yoktur: ön filtre örneklem bloğunun ilk bölümü olur.
       ================================================================================================================ */
    /* YAZARKEN ÇİZİM: düzenleme / örneklem bölümleri her değişiklikte yeniden çizilir. Yazı kutusundan çıkarken (başka bir
       kutuya ya da düğmeye tıklarken) çizim TIKLAMA BİTENE kadar bekler (yoksa tıklanan öğe çizimde yenilenir ve tıklama
       boşa gider); çizimden sonra odak aynı kutuya geri verilir, kutuda henüz işlenmemiş yazı varsa o da korunur. */
    let ktsBasili = false;
    document.addEventListener("pointerdown", () => { ktsBasili = true; }, true);
    ["pointerup", "pointercancel"].forEach(o_ => document.addEventListener(o_, () => { ktsBasili = false; }, true));
    /* ---------------- 10 DİL MODELİNİN DÜZENLEME ÖNERİSİ (fe_agent/duzen_oneri.py) ----------------
       Düzenleme elle kurulmak zorunda değil: dil modeli tablonun açıklamasına, kolon açıklamalarına ve kolon özetine bakıp
       NEYİN YAPILMASINI (satır filtresi, kolon çıkarma, yeni kolon), NEYİN YAPILMAMASINI önerir; hazır işlemlerin dışında
       yararlı gördüğünü «katalog dışı fikir» olarak ayrıca yazar. Her öneri sunucuda KODLA doğrulanır: geçmeyen «Alınamaz»
       görünür (nedeniyle). «Uygula» öneriyi ilgili bölüme yazar (çalışılacak kolonlar, ön filtre, türetilen kolonlar); orada
       elle de değiştirilir. «Ne Yapar» metni sunucudan (kodla). Kullanıcı yazar, öneri yeniden yazılır. */
    const ONERI_RENK = { filtre: "mavi", kolon_cikar: "mavi", turet: "mavi", yapma: "gri", fikir: "gri" };
    const duzenOneriCiz = (t, k) => {
        const el = k.oneriBolum, bo = t.duzen_oneri;
        if (!el) return;
        el.hidden = !bo;
        if (!bo) return;
        const g_ = gor(t.ad), mesgul = g_.oneriMesgul || "";
        const iste = (islem, ek) => {
            if (g_.oneriMesgul) return Promise.resolve(null);
            g_.oneriMesgul = islem; g_.oneriHata = ""; duzenOneriCiz(t, k);
            return istek(islem, Object.assign({ tablo: t.ad, sessiz: 1 }, ek || {})).then(j => {
                g_.oneriMesgul = "";
                g_.oneriHata = j && j.tamam ? "" : (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
                ciz();
                return j;
            });
        };
        if (!k.oneriK) {
            const K_ = k.oneriK = {};
            const bas = bolumBas(bolumNo(t, 10), "Dil Modelinin Düzenleme Önerisi");
            bas.appendChild(elYap("span", "kts-ozet-bilgi", "Dil modeli tablonun açıklamasına ve kolon özetine bakıp neyin yapılmasını, neyin yapılmamasını önerir. Uyguladığınız öneri ilgili bölüme yazılır (" + bolumNo(t, 2) + ", " + bolumNo(t, 3) + "); orada değiştirebilirsiniz."));
            K_.govde = elYap("div", "kts-oneri-govde kts-duzen-oneri-govde");
            K_.notlar = elYap("div", "kts-notlar kts-oneri-notlar");
            K_.giris = document.createElement("textarea");
            K_.giris.className = "kts-acik-giris kts-oneri-not kts-duzen-oneri-not"; K_.giris.rows = 3;
            K_.giris.placeholder = "İsteğe bağlı: dil modeline yazın. Ör. yalnız son iki yıl gerekiyor; havale ve EFT ayrı ayrı izlenecek. Ya da: şu öneriyi çıkar, şunu ekle";
            K_.giris.setAttribute("aria-label", "Düzenleme önerisi için dil modeline yazılacak not");
            K_.yazBtn = elYap("button", "secim-onay kts-oneri-yaz kts-duzen-oneri-yaz", "Öneri Al"); K_.yazBtn.type = "button";
            K_.hepsiBtn = elYap("button", "dg-toplu-btn kts-duzen-oneri-hepsi", "Uygulanabilenlerin Hepsini Uygula"); K_.hepsiBtn.type = "button";
            K_.silBtn = elYap("button", "dg-toplu-btn kts-duzen-oneri-sil", "Öneriyi Sil"); K_.silBtn.type = "button";
            K_.silBtn.title = "Öneriyi ve yazdıklarınızı siler; uyguladığınız ayarlar durur";
            const dg = elYap("div", "kts-isk-dugme kts-oneri-dugme");
            dg.append(K_.yazBtn, K_.hepsiBtn, K_.silBtn);
            el.append(bas, K_.govde, K_.notlar, K_.giris, dg);
        }
        const K_ = k.oneriK, o = bo.oneri;
        const uygulanabilir = o ? o.ogeler.filter(x => x.islem && !x.uygulandi).length : 0;
        K_.yazBtn.onclick = () => {
            const not_ = K_.giris.value.trim();
            iste("duzen_oneri_yaz", { not: not_ }).then(j => {
                /* yazılan sunucuda saklandıysa kutu boşalır (dil modeli yazamasa da yazılan durur) */
                const t2 = veri && veri.tablolar.find(x => x.ad === t.ad), notlar = (t2 && t2.duzen_oneri && t2.duzen_oneri.notlar) || [];
                if (j && (!not_ || j.tamam || notlar.slice(-1)[0] === not_)) K_.giris.value = "";
            });
        };
        K_.hepsiBtn.onclick = () => iste("duzen_oneri_uygula", {});
        K_.silBtn.onclick = () => iste("duzen_oneri_sil", {});
        K_.giris.maxLength = bo.not_en_uzun || 4000;
        K_.yazBtn.textContent = mesgul === "duzen_oneri_yaz" ? "Dil Modeli Yazıyor" : o ? "Yeniden Yazdır" : "Öneri Al";
        K_.yazBtn.disabled = !!mesgul || !bo.ozet_var;
        K_.yazBtn.title = bo.ozet_var ? "" : "Önce kolon özetini hesaplayın (" + bolumNo(t, 6) + "): öneri kolonların değerlerine ve boş oranlarına dayanır";
        K_.hepsiBtn.hidden = uygulanabilir < 2; K_.hepsiBtn.disabled = !!mesgul;
        K_.silBtn.hidden = !(o || (bo.notlar || []).length); K_.silBtn.disabled = !!mesgul;
        const imza_ = JSON.stringify([bo, mesgul, g_.oneriHata || ""]);
        if (imza_ === k.oneriImza) return;
        k.oneriImza = imza_;
        K_.notlar.textContent = "";
        K_.notlar.hidden = !(bo.notlar || []).length;
        if ((bo.notlar || []).length) {
            K_.notlar.appendChild(elYap("span", "", "Dil modeline yazdıklarınız: " + bo.notlar.map((n_, i_) => (i_ + 1) + ") " + n_).join("  ")));
            const ns_ = elYap("button", "dg-toplu-btn kts-duzen-oneri-not-sil", "Yazdıklarımı Sil"); ns_.type = "button"; ns_.disabled = !!mesgul;
            ns_.onclick = () => iste("duzen_oneri_not_sil", {});
            K_.notlar.appendChild(ns_);
        }
        const g = K_.govde;
        g.textContent = "";
        if (mesgul === "duzen_oneri_yaz") g.appendChild(elYap("div", "gl-not kts-is kts-oneri-calisiyor", "Dil modeli öneriyi yazıyor."));
        if (g_.oneriHata) { const h_ = elYap("div", "gl-olcum-uyari kts-is-hata kts-duzen-oneri-hata"); h_.append(elYap("b", "", "Öneri alınamadı"), elYap("span", "", g_.oneriHata)); g.appendChild(h_); }
        if (!o) return;
        if (o.yorum) { const y_ = elYap("div", "gl-olcum-uyari ornek kts-oneri-yorum"); y_.append(elYap("b", "", o.kip === "kod" ? "Kodun Planı" : o.kip === "llm" ? "Dil Modelinin Planı" : "Dil Modelinin Yorumu"), elYap("span", "", o.yorum)); g.appendChild(y_); }
        if (o.ogeler.length) {
            const sar = elYap("div", "kts-isk-sar kts-oneri-sar");
            const tb = elYap("table", "dg-tablo kts-oneri-tablo kts-duzen-oneri-tablo");
            const hr = elYap("tr");
            ["No", "Öneri", "Ne Yapar", "Gerekçe", "Durum"].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
            const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
            const gv = elYap("tbody");
            o.ogeler.forEach(a => {
                const tr_ = elYap("tr", a.gecerli ? "" : "kts-oneri-alinmaz");
                const tdT = elYap("td", "kts-duzen-oneri-tur");
                tdT.appendChild(elYap("span", "kts-cip " + (ONERI_RENK[a.tur] || "gri"), a.tur_adi));
                tr_.append(elYap("td", "", String(a.no)), tdT, elYap("td", a.gecerli ? "kts-oneri-metin" : "kts-oneri-hata", a.gecerli ? a.metin : (a.hata || "Öneri doğrulanamadı.")),
                           elYap("td", a.gerekce ? "kts-oneri-gerekce" : "kts-oneri-gerekce kts-ozet-yok", a.gerekce || "Gerekçe yazılmadı"));
                const tdD = elYap("td", "kts-oneri-durum");
                if (!a.gecerli) { const c_ = elYap("span", "kts-cip kirmizi", "Alınamaz"); c_.title = "Sistem bu öneriyi bu haliyle alamaz; nedenini yazıp öneriyi yeniden yazdırabilirsiniz"; tdD.appendChild(c_); }
                else if (a.tur === "fikir") { const c_ = elYap("span", "kts-cip gri", "Katalogda yok"); c_.title = "Bu düzenlemenin kodu henüz yazılmadı; sistem uygulayamaz. Kataloga eklenince uygulanabilir olur"; tdD.appendChild(c_); }
                else if (!a.islem) { const c_ = elYap("span", "kts-cip gri", "Bilgi"); c_.title = "Uygulanacak bir işlem değil; dil modelinin yapılmamasını önerdiği şey"; tdD.appendChild(c_); }
                else if (a.uygulandi) tdD.appendChild(elYap("span", "kts-cip yesil", "Uygulandı"));
                else { const b_ = elYap("button", "dg-toplu-btn kts-duzen-oneri-uygula", "Uygula"); b_.type = "button"; b_.disabled = !!mesgul; b_.title = "Öneriyi ilgili bölüme yazar; orada değiştirebilir ya da kaldırabilirsiniz"; b_.onclick = () => iste("duzen_oneri_uygula", { no: a.no }); tdD.appendChild(b_); }
                tr_.appendChild(tdD);
                gv.appendChild(tr_);
            });
            tb.appendChild(gv); sar.appendChild(tb); g.appendChild(sar);
        }
        if (o.sorular.length) {
            const s_ = elYap("div", "gl-olcum-uyari bilgi kts-oneri-sorular");
            s_.appendChild(elYap("b", "", "Dil Modelinin Soruları"));
            const ol = elYap("ol", "kts-oneri-soru-liste");
            o.sorular.forEach(x => ol.appendChild(elYap("li", "", x)));
            s_.appendChild(ol); g.appendChild(s_);
        }
    };
    /* ---------------- 11 KİMLİK BAŞINA ÖZETLEME (fe_agent/sade_ozet.py) ----------------
       Tablo, seçilen tekil kimlik başına TEK SATIRA indirilir. Dil modeli özetleme adımını önerir (hesap yapmaz); kod doğrular,
       kimlik içi profile göre KAPSAMINI denetler (değişen ama özetlemeye girmeyen kolon, anahtarda olmayan kimlik ...). Uygulanan
       özetleme sade veri seti (12) yazılırken çalışır. */
    const ozetlemeCiz = (t, k) => {
        const el = k.ozetlemeBolum, bo = (t.sade || {}).ozetleme;
        if (!el) return;
        el.hidden = !bo;
        if (!bo) return;
        const g_ = gor(t.ad), mesgul = g_.ozetlemeMesgul || "";
        const iste = (islem, ek) => {
            if (g_.ozetlemeMesgul) return Promise.resolve(null);
            g_.ozetlemeMesgul = islem; g_.ozetlemeHata = ""; ozetlemeCiz(t, k);
            return istek(islem, Object.assign({ tablo: t.ad, sessiz: 1 }, ek || {})).then(j => {
                g_.ozetlemeMesgul = "";
                g_.ozetlemeHata = j && j.tamam ? "" : (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
                ciz();
                return j;
            });
        };
        if (!k.ozetlemeK) {
            const K_ = k.ozetlemeK = {};
            const bas = bolumBas(bolumNo(t, 11), "Kimlik Başına Özetleme");
            bas.appendChild(elYap("span", "kts-ozet-bilgi", "Tablo, seçtiğiniz tekil kimlik (" + bolumNo(t, 4) + ") başına tek satıra indirilir. Dil modeli özetlemeyi önerir, kod doğrular ve profile (" + bolumNo(t, 9) + ") göre denetler; uyguladığınız özetleme sade veri seti (" + bolumNo(t, 12) + ") yazılırken çalışır."));
            K_.yururluk = elYap("div", "kts-ozet-kaynak kts-ozetleme-yururluk");
            K_.aday = elYap("div", "kts-aday");
            K_.oneriBas = elYap("div", "kts-alt-bas kts-ozetleme-oneri-bas");
            K_.oneriBas.appendChild(elYap("b", "", "Dil Modelinin Önerisi"));
            K_.govde = elYap("div", "kts-oneri-govde kts-ozetleme-govde");
            K_.notlar = elYap("div", "kts-notlar kts-oneri-notlar");
            K_.giris = document.createElement("textarea");
            K_.giris.className = "kts-acik-giris kts-oneri-not kts-ozetleme-not"; K_.giris.rows = 3;
            K_.giris.placeholder = "İsteğe bağlı: dil modeline yazın. Ör. havale ve EFT için ayrı değişkenler olsun; son 30 ve 90 gün ayrı ayrı. Ya da: şu ölçüyü çıkar, şunu ekle";
            K_.giris.setAttribute("aria-label", "Özetleme önerisi için dil modeline yazılacak not");
            K_.yazBtn = elYap("button", "secim-onay kts-oneri-yaz kts-ozetleme-yaz", "Özetleme Önerisi Al"); K_.yazBtn.type = "button";
            K_.silBtn = elYap("button", "dg-toplu-btn kts-ozetleme-sil", "Öneriyi Sil"); K_.silBtn.type = "button";
            K_.silBtn.title = "Öneriyi ve yazdıklarınızı siler; uyguladığınız özetleme durur";
            const dg = elYap("div", "kts-isk-dugme kts-oneri-dugme");
            dg.append(K_.yazBtn, K_.silBtn);
            el.append(bas, K_.yururluk, K_.aday, K_.oneriBas, K_.govde, K_.notlar, K_.giris, dg);
        }
        const K_ = k.ozetlemeK, o = bo.oneri, yr = bo.yururlukte, ad_ = bo.aday || {};
        /* KODUN ADAYI ayarlar değişince (profil, kimlik, kolonlar, seçim ...) sunucuda yeniden kurulur: sayfa bunu kendisi ister
           (her ayar imzası için bir kez; kurulamazsa nedeni bölümde yazar, yeniden istenmez) */
        if (ad_.gerek && !mesgul && g_.adayIstenen !== ad_.imza) { g_.adayIstenen = ad_.imza; iste("ozetleme_aday", {}); return; }
        K_.yazBtn.onclick = () => {
            const not_ = K_.giris.value.trim();
            iste("ozetleme_oner", { not: not_ }).then(j => {
                const t2 = veri && veri.tablolar.find(x => x.ad === t.ad), notlar = (t2 && t2.sade && t2.sade.ozetleme && t2.sade.ozetleme.notlar) || [];
                if (j && (!not_ || j.tamam || notlar.slice(-1)[0] === not_)) K_.giris.value = "";
            });
        };
        K_.silBtn.onclick = () => iste("ozetleme_sil", {});
        K_.giris.maxLength = bo.not_en_uzun || 4000;
        K_.yazBtn.textContent = mesgul === "ozetleme_oner" ? "Dil Modeli Yazıyor" : o ? "Yeniden Yazdır" : "Özetleme Önerisi Al";
        K_.yazBtn.disabled = !!mesgul || !bo.ozet_var || !bo.kimlik_var;
        K_.yazBtn.title = !bo.kimlik_var ? "Önce tekil kimlik kolonunu seçin (" + bolumNo(t, 4) + "): tablo o kimlik başına tek satıra indirilir"
            : !bo.ozet_var ? "Önce kolon özetini hesaplayın (" + bolumNo(t, 6) + "): öneri kolonların değerlerine ve takvimine dayanır"
            : !bo.profil_var ? "Kimlik içi profil (" + bolumNo(t, 9) + ") hesaplanmadı: öneri alınabilir ama hangi kolonların kimlik içinde değiştiği dil modeline gitmez ve kapsam denetimi yapılamaz" : "";
        K_.silBtn.hidden = !(o || (bo.notlar || []).length); K_.silBtn.disabled = !!mesgul;
        const imza_ = JSON.stringify([bo, mesgul, g_.ozetlemeHata || ""]);
        if (imza_ === k.ozetlemeImza) return;
        k.ozetlemeImza = imza_;
        /* YÜRÜRLÜKTEKİ ÖZETLEME */
        const y_ = K_.yururluk;
        y_.textContent = "";
        y_.appendChild(elYap("b", "", "Yürürlükte"));
        if (!yr) y_.appendChild(elYap("span", "kts-cip gri kts-ozetleme-yok", "Yok"));
        else {
            y_.append(elYap("span", "kts-cip yesil kts-ozetleme-anahtar", yr.anahtar.join(" + ") + " başına tek satır"), elYap("span", "kts-cip gri kts-ozetleme-degisken", ftBinlik(yr.degisken) + " değişken"),
                      elYap("span", "kts-cip gri kts-ozetleme-kaynak", yr.kaynak === "kod" ? "Kodun adayı" : "Dil modelinin önerisi"));
            const m_ = elYap("span", "kts-ozetleme-metin", yr.metin); m_.title = yr.metin;
            const kb_ = elYap("button", "dg-toplu-btn kts-ozetleme-kaldir", "Kaldır"); kb_.type = "button"; kb_.disabled = !!mesgul;
            kb_.title = "Özetlemeyi kaldırır: sade veri seti yeniden satır düzeyinde yazılır (öneri durur)";
            kb_.onclick = () => iste("ozetleme_kaldir", {});
            y_.append(m_, kb_);
        }
        /* KODUN ADAYI (fe_agent/ozet_aday.py): profildeki her kolon ailesine göre hazır özetleme adımına çevrilir (dil modeli yok).
           Kolon tek tek alınır / çıkarılır (çip; hemen kaydedilir, aday sunucuda yeniden kurulur). Metinler ve sayılar sunucudan. */
        {
            const A = K_.aday, am = ad_.adim;
            A.textContent = "";
            const ab_ = elYap("div", "kts-alt-bas kts-aday-bas");
            ab_.append(elYap("b", "", "Kodun Adayı"), elYap("span", "kts-ozet-bilgi", "Profildeki her kolon, özetleme ailesine göre; dil modeli kullanılmaz."));
            A.appendChild(ab_);
            const oz_ = elYap("div", "kts-ozet-kaynak kts-aday-ozet");
            oz_.appendChild(elYap("b", "", "Aday"));
            if (!bo.kimlik_var || !ad_.profil) { const c_ = elYap("span", "kts-cip gri kts-aday-yok", "Yok"); c_.title = !bo.kimlik_var ? "Önce tekil kimlik kolonunu seçin (" + bolumNo(t, 4) + ")" : "Önce kimlik içi profili hesaplayın (" + bolumNo(t, 9) + "): aday, hangi kolonların kimlik içinde değiştiğine göre kurulur"; oz_.appendChild(c_); }
            else if (mesgul === "ozetleme_aday" || (ad_.gerek && !am)) oz_.appendChild(elYap("span", "kts-cip gri kts-aday-kuruluyor", "Kuruluyor"));
            else if (am && !am.gecerli) { const c_ = elYap("span", "kts-cip kirmizi kts-aday-alinmaz", "Alınamaz"); c_.title = "Aday bu seçimle doğrulanamadı; bir kolonu çıkarıp yeniden deneyin"; oz_.append(c_, elYap("span", "kts-aday-hata", am.hata || "Aday doğrulanamadı.")); }
            else if (am) {
                const m_ = elYap("span", "kts-ozetleme-metin kts-aday-metin", am.metin); m_.title = am.metin;
                oz_.append(elYap("span", "kts-cip gri kts-aday-degisken", ftBinlik(am.degisken) + " değişken"), m_);
                if (am.uyari) { const u_ = elYap("span", "kts-cip sari kts-aday-uyari", "Hedef sızıntısı riski"); u_.title = am.uyari; oz_.appendChild(u_); }
                if (am.uygulandi) oz_.appendChild(elYap("span", "kts-cip yesil kts-aday-uygulandi", "Uygulandı"));
                else { const b_ = elYap("button", "dg-toplu-btn kts-aday-uygula", "Adayı Uygula"); b_.type = "button"; b_.disabled = !!mesgul || !!ad_.gerek; b_.title = "Adayı yürürlüğe alır: sade veri seti kimlik başına tek satır yazılır"; b_.onclick = () => iste("ozetleme_aday_uygula", {}); oz_.appendChild(b_); }
            }
            if (ad_.secim_var) { const b_ = elYap("button", "dg-toplu-btn kts-aday-sifirla", "Varsayılana Dön"); b_.type = "button"; b_.disabled = !!mesgul; b_.title = "Seçimlerinizi siler; aday kodun kurallarına döner"; b_.onclick = () => iste("ozetleme_aday_sifirla", {}); oz_.appendChild(b_); }
            A.appendChild(oz_);
            if ((ad_.satirlar || []).length) {
                const sar = elYap("div", "kts-isk-sar kts-oneri-sar");
                const tb = elYap("table", "dg-tablo kts-oneri-tablo kts-aday-tablo"), hr = elYap("tr"), thd = elYap("thead"), gv = elYap("tbody");
                ["Kolon", "Kimlik İçinde", "Adayda Ne Olur", "Seçim"].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
                const RENK_ = { anahtar: "mavi", sabit: "yesil", degisen: "sari", olculmedi: "gri" };
                ad_.satirlar.forEach(x => {
                    const tr_ = elYap("tr", x.durum === "alinmadi" || x.durum === "uygulanmaz" ? "kts-aday-disi" : "");
                    const tdS = elYap("td", ""), tdM = elYap("td", "kts-oneri-metin kts-aday-ne", x.metin), tdC = elYap("td", "kts-aday-secim");
                    tdS.appendChild(elYap("span", "kts-cip " + (RENK_[x.sinif] || "gri"), x.sinif_adi));
                    if (x.neden) tdM.title = x.neden;
                    if (x.degisir) {
                        const gr_ = elYap("div", "gl-cipler kts-aday-cipler"); gr_.setAttribute("role", "group"); gr_.setAttribute("aria-label", x.ad + " adaya alınsın mı");
                        [[true, "Alınsın"], [false, "Alınmasın"]].forEach(sc_ => {
                            const sec_ = (x.durum === "alindi") === sc_[0];
                            const b_ = elYap("button", "gl-cip gl-cip-tik" + (sec_ ? " secili" : ""), sc_[1]);
                            b_.type = "button"; b_.disabled = !!mesgul; b_.setAttribute("aria-pressed", sec_ ? "true" : "false"); b_.title = x.neden || "";
                            b_.onclick = () => { if (!sec_) iste("ozetleme_aday_sec", { kolon: x.ad, al: sc_[0] ? 1 : 0 }); };
                            gr_.appendChild(b_);
                        });
                        tdC.appendChild(gr_);
                    } else { const c_ = elYap("span", "kts-cip " + (x.durum === "anahtar" ? "mavi" : "gri"), x.durum_adi); c_.title = x.neden || ""; tdC.appendChild(c_); }
                    tr_.append(elYap("td", "gl-dg-kolon", x.ad), tdS, tdM, tdC);
                    gv.appendChild(tr_);
                });
                thd.appendChild(hr); tb.append(thd, gv); sar.appendChild(tb); A.appendChild(sar);
            }
        }
        K_.notlar.textContent = "";
        K_.notlar.hidden = !(bo.notlar || []).length;
        if ((bo.notlar || []).length) {
            K_.notlar.appendChild(elYap("span", "", "Dil modeline yazdıklarınız: " + bo.notlar.map((n_, i_) => (i_ + 1) + ") " + n_).join("  ")));
            const ns_ = elYap("button", "dg-toplu-btn kts-ozetleme-not-sil", "Yazdıklarımı Sil"); ns_.type = "button"; ns_.disabled = !!mesgul;
            ns_.onclick = () => iste("ozetleme_not_sil", {});
            K_.notlar.appendChild(ns_);
        }
        const g = K_.govde;
        g.textContent = "";
        if (mesgul === "ozetleme_oner") g.appendChild(elYap("div", "gl-not kts-is kts-oneri-calisiyor", "Dil modeli özetlemeyi yazıyor."));
        if (g_.ozetlemeHata) { const h_ = elYap("div", "gl-olcum-uyari kts-is-hata kts-ozetleme-hata"); h_.append(elYap("b", "", "İşlem yapılamadı"), elYap("span", "", g_.ozetlemeHata)); g.appendChild(h_); }
        if (!o) return;
        if (o.yorum) { const yo_ = elYap("div", "gl-olcum-uyari ornek kts-oneri-yorum"); yo_.append(elYap("b", "", "Dil Modelinin Yorumu"), elYap("span", "", o.yorum)); g.appendChild(yo_); }
        if (o.adimlar.length) {
            const sar = elYap("div", "kts-isk-sar kts-oneri-sar");
            const tb = elYap("table", "dg-tablo kts-oneri-tablo kts-ozetleme-tablo");
            const hr = elYap("tr");
            ["No", "Ne Yapar", "Değişken", "Kod Denetimi", "Gerekçe", "Durum"].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
            const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
            const gv = elYap("tbody");
            o.adimlar.forEach(a => {
                const tr_ = elYap("tr", a.gecerli ? "" : "kts-oneri-alinmaz");
                tr_.append(elYap("td", "", String(a.no)), elYap("td", a.gecerli ? "kts-oneri-metin" : "kts-oneri-hata", a.gecerli ? a.metin : (a.hata || "Öneri doğrulanamadı.")),
                           elYap("td", "", a.gecerli ? ftBinlik(a.degisken) : "Yok"));
                /* KOD DENETİMİ: profile göre eksikler (sarı: size bırakılan karar; mavi: bilgi; yeşil: eksik yok; gri: ölçüm yok) */
                const tdK = elYap("td", "kts-ozetleme-denetim"), dn = a.denetim;
                const satir_ = (renk, metin, ipucu) => { const c_ = elYap("span", "kts-cip " + renk, metin); c_.title = ipucu; tdK.appendChild(c_); };
                if (!a.gecerli || !dn) satir_("gri", "Yok", "Alınamayan öneri denetlenmez");
                else {
                    if (dn.kimlik_eksik.length) satir_("sari", "Anahtarda tekil kimlik yok: " + dn.kimlik_eksik.join(", "), "Seçtiğiniz tekil kimlik kolonu anahtarda değil: sonuç kimlik başına tek satır olmaz");
                    if (dn.anahtarda_degisen.length) satir_("sari", "Kimlik içinde değişen kolon anahtarda: " + dn.anahtarda_degisen.join(", "), "Bu kolon aynı kimlik için birden çok değer alıyor; anahtarda kalırsa aynı kimlik birden çok satır olur");
                    if (dn.girmeyen.length) satir_("sari", "Özetlemeye girmeyen değişen kolonlar: " + dn.girmeyen.join(", "), "Bu kolonlar kimlik içinde değişiyor ama özetlemede hiç kullanılmıyor: bilgisi sade tabloya taşınmaz. Gerekiyorsa dil modeline yazıp yeniden yazdırın");
                    if (dn.tasinmayan.length) satir_("mavi", "Taşınmayan sabit kolonlar: " + dn.tasinmayan.join(", "), "Bu kolonlar kimlik içinde sabit ama anahtarda değil: sade tabloda yer almaz");
                    if (!dn.profil) satir_("gri", "Profil hesaplanmadı", "Kimlik içi profil (" + bolumNo(t, 9) + ") olmadan değişen / sabit kolonlar denetlenemez");
                    else if (!dn.kimlik_eksik.length && !dn.anahtarda_degisen.length && !dn.girmeyen.length && !dn.tasinmayan.length) satir_("yesil", "Eksik yok", "Kimlik içinde değişen her kolon özetlemeye giriyor; sabit kolonlar taşınıyor");
                }
                tr_.append(tdK, elYap("td", a.gerekce ? "kts-oneri-gerekce" : "kts-oneri-gerekce kts-ozet-yok", a.gerekce || "Gerekçe yazılmadı"));
                const tdD = elYap("td", "kts-oneri-durum");
                if (!a.gecerli) { const c_ = elYap("span", "kts-cip kirmizi", "Alınamaz"); c_.title = "Sistem bu öneriyi bu haliyle alamaz; nedenini yazıp öneriyi yeniden yazdırabilirsiniz"; tdD.appendChild(c_); }
                else if (a.uygulandi) tdD.appendChild(elYap("span", "kts-cip yesil", "Uygulandı"));
                else { const b_ = elYap("button", "dg-toplu-btn kts-ozetleme-uygula", "Uygula"); b_.type = "button"; b_.disabled = !!mesgul; b_.title = "Bu özetlemeyi yürürlüğe alır: sade veri seti kimlik başına tek satır yazılır"; b_.onclick = () => iste("ozetleme_uygula", { no: a.no }); tdD.appendChild(b_); }
                tr_.appendChild(tdD);
                gv.appendChild(tr_);
            });
            tb.appendChild(gv); sar.appendChild(tb); g.appendChild(sar);
        }
        if (o.sorular.length) {
            const s_ = elYap("div", "gl-olcum-uyari bilgi kts-oneri-sorular");
            s_.appendChild(elYap("b", "", "Dil Modelinin Soruları"));
            const ol = elYap("ol", "kts-oneri-soru-liste");
            o.sorular.forEach(x => ol.appendChild(elYap("li", "", x)));
            s_.appendChild(ol); g.appendChild(s_);
        }
    };
    /* EŞLEŞME ÖLÇÜMÜ (ortak araç; fe_agent/ozet_spark.esleme_olc; sayılar ve öneri sunucudan): «hedefi başka tablodan alma» formu
       ve hazırlık adımı «Başka tablodan kolon al» AYNI ölçümü ve AYNI sonuç tablosunu kullanır. Ortak kolonların her birleşimi için
       öteki tabloda tekil mi (değilse left join satırları çoğaltır: iş durur) ve bu tablonun kaç satırı eşleşiyor.
       o: { kutu: satırların ve sonuç tablosunun eklendiği öge; satir(baslik): kutuya eklenmiş yeni satır; mesgul(): düğmeler kapalı mı;
            hata(m): sunucunun reddi (boş metin: temiz); sonra(): istek bitince yeniden çizim;
            soz: { tablo: sütun grubunun başlığı, tablosu / Tablosu: cümle içi / cümle başı adı, yazilir, bos, hicbir: ipucu cümleleri } } */
    const esCiftAd = c => (c[0] === c[1] ? c[0] : c[0] + " = " + c[1]), esAnh = c => c[0] + "\u0001" + c[1];
    const ES_SOZ_HEDEF = { tablo: "Hedefin Tablosu", tablosu: "hedefin tablosu", Tablosu: "Hedefin tablosu", yazilir: "hedef bu satırlara yazılır", bos: "hedef boş kalır", hicbir: "o hedefler hiçbir satıra yazılmaz" };
    const ES_SOZ_KOLON = { tablo: "Kolonun Tablosu", tablosu: "kolonun tablosu", Tablosu: "Kolonun tablosu", yazilir: "alınan kolonlar bu satırlara yazılır", bos: "alınan kolonlar boş kalır", hicbir: "o satırların değerleri hiçbir satıra yazılmaz" };
    const eslemeArac = (t, o) => {
        const es_ = (t.hedef_ek || {}).esleme || {}, esIs = es_.is || {}, esMesgul = esIs.durum === "calisiyor";
        /* eşleşme çifti: [bu tablonun kolonu, öteki tablonun kolonu]; adları aynıysa tek adla, farklıysa «A = B» diye yazılır */
        const ciftAd = esCiftAd, anh = esAnh, buAd = kisaAd(t), S = o.soz;
        const hDugme = (metin, sinif, basildi, ipucu) => { const b_ = elYap("button", "dg-toplu-btn " + sinif, metin); b_.type = "button"; b_.disabled = !!o.mesgul(); b_.title = ipucu || ""; b_.onclick = basildi; return b_; };
        const esIste = (oteki, tam, ek) => { o.hata(""); istek("hedef_esleme", { tablo: t.ad, oteki: oteki, tam: tam ? 1 : 0, ek: ek || [], sessiz: 1 }).then(j => {
            o.hata(j && j.tamam ? "" : (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi."); o.sonra(); }); };
        /* ÖLÇÜM DÜĞMELERİ: VARSAYILAN bu tablonun TAMAMIDIR (bütün satırlarda ne kadarı eşleşiyor, hangi tabloda ne kadarı
           karşılıksız); hızlı taramanın dosyaları varsa ayrıca «Hızlı Taramayla Denetle» (çabuk, yaklaşık; isteğe bağlı). */
        const esDugmeler = (kutu, oteki, olur, ek) => {
            const b1 = hDugme(es_.son && es_.son.tablo === oteki ? "Yeniden Denetle" : "Eşleşmeyi Denetle", "kts-hedef-esleme-btn", () => esIste(oteki, true, ek),
                              olur ? "İki tablo da baştan sona okunur: bütün satırlarda kaç satır eşleşiyor, hangi tabloda ne kadarı karşılıksız kalıyor. Çok büyük tabloda uzun sürebilir" : "Önce tabloyu seçin; en az bir eşleşme kolonu olmalı (adı aynı olan ya da sizin eklediğiniz)");
            b1.disabled = !!o.mesgul() || esMesgul || !olur;
            kutu.appendChild(b1);
            if (es_.hizli_var) { const b2 = hDugme("Hızlı Taramayla Denetle", "kts-hedef-esleme-hizli", () => esIste(oteki, false, ek), "Bu tablo yalnız hızlı taramada okunan dosyalarından ölçülür: çabuk biter; eşleşen satır payları yaklaşıktır ve " + S.tablosu + "ndaki anahtarların bu tabloda bulunup bulunmadığı söylenemez"); b2.disabled = b1.disabled; kutu.appendChild(b2); }
        };
        /* EŞLEŞME ÖLÇÜMÜ: düğmeler ve son ölçümün künyesi tek satırda; altında iki tabloya göre gruplu sonuç tablosu ve kodun önerisi */
        const esCiz = (oteki, otekiAd, secili_, adaylar_, olur, ek) => {
            const r_ = o.satir("Eşleşme ölçümü");
            r_.classList.add("kts-hedef-esleme-son");
            esDugmeler(r_, oteki, olur, ek);
            const sn = es_.son && es_.son.tablo === oteki ? es_.son : null;
            if (!sn && !esMesgul) { const c_ = elYap("span", "kts-cip gri kts-hedef-esleme-yok", "Henüz ölçülmedi"); c_.title = "Ölçüm isteğe bağlıdır: hangi eşleşmeyle kaç satırın eşleştiğini ve hangi tabloda ne kadarının karşılıksız kaldığını gösterir"; r_.appendChild(c_); }
            if (sn) {
                /* KÜNYE: iki çip (neyin okunduğu, ne zaman); süre zamanın ipucunda, tabloların satır sayıları sonuç tablosunun başlığında */
                const kc_ = elYap("span", "kts-cip mavi kts-hedef-esleme-kaynak", sn.kesin ? "Tablonun tamamı" : "Hızlı tarama");
                kc_.title = buAd + " tablosu " + (sn.kesin ? "baştan sona okundu" : "hızlı taramada okunan dosyalarından ölçüldü");
                const zc_ = elYap("span", "kts-cip gri kts-hedef-esleme-zaman", tarihSaat(sn.zaman));
                zc_.title = "Ölçümün yapıldığı zaman" + (sn.sure ? "; " + sureYaz(sn.sure) + " sürdü" : "");
                r_.append(kc_, zc_);
                if (!sn.kesin) { const c_ = elYap("span", "kts-cip sari kts-hedef-esleme-yaklasik", "Yaklaşık"); c_.title = buAd + " tablosu hızlı taramada okunan dosyalarından ölçüldü: eşleşen satır payları tablonun tamamı için yaklaşık değerdir. " + sn.gorunen + " tablosu baştan sona okunur: «Her Anahtar Tek Satır mı» sütunu kesindir"; r_.appendChild(c_); }
                if (sn.guncel === false) r_.appendChild(elYap("span", "kts-cip sari kts-hedef-esleme-eski", "Ayarlar değişti: yeniden denetleyin"));
                else if (sn.ciftler && (adaylar_ || []).some(a => !sn.ciftler.some(m => anh(m) === anh(a)))) { const c_ = elYap("span", "kts-cip sari kts-hedef-esleme-olculmedi", "Ölçülmemiş eşleşme var: yeniden denetleyin"); c_.title = "Sonradan eklediğiniz eşleşme bu ölçümde yok"; r_.appendChild(c_); }
            }
            /* SÜREN İŞ ve İPTAL bu satırın İÇİNDE (ayrı bir satır değil): mavi «Denetleniyor: süre» ve yanında «İptal»; iptal edilince gri çip */
            if (esMesgul) {
                const c_ = elYap("span", "kts-cip mavi kts-hedef-esleme-is", "Denetleniyor" + (esIs.asama && esIs.asama !== "iptal ediliyor" ? " (" + esIs.asama + ")" : "") + ": " + sureYaz(esIs.sure));
                c_.title = "Eşleşme denetimi sürüyor; sayfadan ayrılsanız da sürer";
                r_.append(c_, iptalDugme(t.ad, "esleme", esIs));
            } else if (esIs.durum === "iptal") { const c_ = elYap("span", "kts-cip gri kts-hedef-esleme-iptal", "İptal edildi"); c_.title = "Son denetim iptal edildi" + (sn ? "; önceki ölçümün sonucu aşağıda duruyor" : ""); r_.appendChild(c_); }
            else if (esIs.durum === "hata") o.kutu.appendChild(iskBulgu("", "Eşleşme denetlenemedi", esIs.hata || ""));
            if (!sn) return;
            /* SONUÇ TABLOSU: her satır bir eşleşme (kolon birleşimi). İKİ GRUP AYNI İKİ SÜTUNLA okunur («Karşılığı Olan» /
               «Karşılığı Olmayan»): önce BU tablonun SATIRLARI (öteki tabloda karşılığı olan / olmayan; olmayanda alınan değer boş
               kalır), sonra ÖTEKİ tablonun ANAHTARLARI (bu tabloda karşılığı olan / olmayan; ancak bu tablo BAŞTAN SONA okunduysa
               söylenebilir: hızlı taramada gri «Tam denetimde»). Ardından KOŞUL: öteki tabloda her anahtar tek satır mı (değilse
               eşleşme bu tablonun satırlarını çoğaltır: sistem almaz). Grup başlıkları tabloları ADIYLA söyler.
               SEÇİM tabloda yapılmaz: eşleşme kolonları yukarıdaki çiplerden seçilir; tablo yalnız GÖSTERİR (birleşimin adının
               yanında mavi «Seçili» = sizin seçiminiz, yeşil «Önerilen» = kodun önerisi). */
            const sar = elYap("div", "kts-isk-sar"), tb = elYap("table", "dg-tablo kts-hedef-esleme-tablo"), h1 = elYap("tr"), h2 = elYap("tr"), thd = elYap("thead"), gv = elYap("tbody");
            const th = (m, sinif, satirSay, kolonSay, ipucu) => { const e_ = elYap("th", sinif || "", m); if (satirSay) e_.rowSpan = satirSay; if (kolonSay) e_.colSpan = kolonSay; if (ipucu) e_.title = ipucu; return e_; };
            /* (grup başlığının altında o tablonun satır sayısı: payların neyin payı olduğu başlıkta okunur) */
            const grupBas = (ad_, alt_, sinif, ipucu) => { const e_ = th(ad_, sinif, 0, 2, ipucu); e_.appendChild(elYap("span", "kts-es-toplam", alt_)); return e_; };
            h1.append(th("Eşleşme Kolonları", "", 2),
                      grupBas(buAd + " Tablosunun Satırları", ftBinlik(sn.ana_satir) + " satır", "kts-es-grup kts-es-grup-bu", buAd + " tablosunun satırları: " + sn.gorunen + " tablosunda karşılığı olanlar ve olmayanlar"),
                      grupBas(sn.gorunen + " Tablosunun Anahtarları", ftBinlik(sn.oteki_satir) + " satır", "kts-es-grup kts-es-grup-oteki", sn.gorunen + " tablosunun anahtarları (eşleşme kolonlarının farklı değer birleşimleri): " + buAd + " tablosunda karşılığı olanlar ve olmayanlar"),
                      th(sn.gorunen + " Tablosunda Her Anahtar Tek Satır mı", "kts-es-tek", 2, 0, S.Tablosu + "nda eşleşme kolonlarının her değeri tek satırda mı. Değilse eşleşme " + buAd + " tablosunun satırlarını çoğaltır: sistem o eşleşmeyi almaz"));
            h2.append(th("Karşılığı Olan", "kts-es-bu", 0, 0, buAd + " tablosunun, " + sn.gorunen + " tablosunda karşılığı olan satırları: " + S.yazilir),
                      th("Karşılığı Olmayan", "kts-es-bu", 0, 0, buAd + " tablosunun, " + sn.gorunen + " tablosunda karşılığı olmayan satırları: bu satırlarda " + S.bos),
                      th("Karşılığı Olan", "kts-es-oteki", 0, 0, sn.gorunen + " tablosundaki anahtarlardan " + buAd + " tablosunda da bulunanlar"),
                      th("Karşılığı Olmayan", "kts-es-oteki", 0, 0, sn.gorunen + " tablosundaki anahtarlardan " + buAd + " tablosunda hiç bulunmayanlar: " + S.hicbir));
            const ayni = (a, b) => a.length === b.length && a.every(x => b.some(y => anh(x) === anh(y)));
            const sayiPay = (n, pay) => ftBinlik(n) + (pay === null || pay === undefined ? "" : " (" + ftOran(pay) + ")");
            const tamda = () => { const c_ = elYap("span", "kts-cip gri kts-es-tamda", "Tam denetimde"); c_.title = buAd + " tablosu hızlı taramada kısmen okundu: " + S.tablosu + "ndaki anahtarların bu tabloda bulunup bulunmadığı ancak tablonun tamamı okununca söylenebilir («Yeniden Denetle» tablonun tamamını okur)"; return c_; };
            sn.satirlar.forEach(x => {
                const xc = x.ciftler || x.kolonlar.map(c => [c, c]);
                const tr_ = elYap("tr", x.tekil ? "" : "kts-hedef-esleme-coklu"), tdT = elYap("td", "kts-es-tek"), tdA = elYap("td", "gl-dg-kolon kts-es-ad", xc.map(ciftAd).join(" + "));
                const tc_ = elYap("span", "kts-cip " + (x.tekil ? "yesil" : "kirmizi"), x.tekil ? "Evet" : "Hayır: " + ftBinlik(x.oteki_coklu) + " anahtar yineleniyor");
                tc_.title = x.tekil ? sn.gorunen + " tablosunda bu kolonlar için her anahtar tek satırda (" + ftBinlik(x.oteki_anahtar) + " anahtar)"
                    : sn.gorunen + " tablosunda " + ftBinlik(x.oteki_coklu) + " anahtar birden çok satırda: eşleşme bu tablonun " + ftBinlik(x.cogalan_satir) + " satırını çoğaltırdı; sistem bu eşleşmeyle işi durdurur";
                tdT.appendChild(tc_);
                if (ayni(xc, secili_ || [])) { const c_ = elYap("span", "kts-cip mavi kts-hedef-esleme-secili", "Seçili"); c_.title = "Yukarıda işaretlediğiniz eşleşme kolonları: satırlar bununla eşleştirilir"; tdA.appendChild(c_); }
                if (x.onerilen) { const c_ = elYap("span", "kts-cip yesil kts-hedef-esleme-onerilen", "Önerilen");
                    c_.title = "Kodun önerisi. Tekil kimlik seçiliyse: kimliği içeren ve " + S.tablosu + "nda her anahtarı tek satır olan en az kolonlu eşleşme. Seçili değilse: her anahtarı tek satır olan eşleşmeler içinde bu tablonun en çok satırı eşleşen. Karar sizindir: eşleşme kolonlarını yukarıdaki çiplerden seçersiniz";
                    tdA.appendChild(c_); }
                const tdE = elYap("td", "kts-es-bu", sayiPay(x.eslesen_satir, x.pay)), tdY = elYap("td", "kts-es-bu", sayiPay(x.eslesmeyen_satir, x.pay === null || x.pay === undefined ? null : 1 - x.pay));
                tdY.title = "Bu satırlarda " + S.bos + (x.bos_satir ? "; " + ftBinlik(x.bos_satir) + " satırın eşleşme kolonu boş" : "");
                const tdB = elYap("td", "kts-es-oteki"), tdN = elYap("td", "kts-es-oteki");
                if (sn.kesin && x.oteki_bulunan !== undefined) { tdB.textContent = sayiPay(x.oteki_bulunan, x.oteki_pay); tdN.textContent = sayiPay(x.oteki_bulunmayan, x.oteki_pay === null || x.oteki_pay === undefined ? null : 1 - x.oteki_pay); }
                else { tdB.appendChild(tamda()); tdN.appendChild(tamda()); }
                tr_.append(tdA, tdE, tdY, tdB, tdN, tdT);
                gv.appendChild(tr_);
            });
            thd.append(h1, h2); tb.append(thd, gv); sar.appendChild(tb); o.kutu.appendChild(sar);
            if ((sn.notlar || []).length) {
                /* KODUN ÖNERİSİ: öteki satırlarla AYNI düzende (etiket | içerik); her not ayrı satır */
                const n_ = o.satir("Kodun önerisi"), g_ = elYap("div", "kts-es-notlar");
                n_.classList.add("kts-hedef-esleme-not");
                sn.notlar.forEach(m => g_.appendChild(elYap("div", "kts-es-not", m)));
                n_.appendChild(g_);
            }
        };
        return { ciz: esCiz, mesgul: esMesgul };
    };
    const ornekCiz = (t, k) => {
        const o_ = document.activeElement, ad_ = o_ && o_.dataset && k.kok.contains(o_) ? o_.dataset.odak || "" : "";
        const yazi_ = ad_ && o_.tagName === "INPUT" && o_.type === "text" && o_.value !== o_.dataset.ilk ? o_.value : null;
        ornekCizIc(t, k);
        if (!ad_ || document.activeElement === o_) return;
        const y_ = Array.from(k.kok.querySelectorAll("[data-odak]")).find(x => x.dataset.odak === ad_);
        if (!y_ || y_.disabled) return;
        if (yazi_ !== null) y_.value = yazi_;
        y_.focus({ preventScroll: true });
        if (y_.tagName === "INPUT" && y_.type === "text") y_.setSelectionRange(y_.value.length, y_.value.length);
    };
    const ornekCizIc = (t, k) => {
        const is_ = t.ozet_is || {}, ov_ = t.ornek_veri || {}, ovIs = ov_.is || {}, g_ = gor(t.ad);
        k.blokOrnek.hidden = !ov_.olur;                              /* (sunucu tablosunda örneklem veri seti kurulmaz) */
        k.hazirBolum.hidden = k.hazirSonraBolum.hidden = !ov_.olur;  /* (hazırlık adımları da: sunucu tablosunun özeti veritabanında hesaplanır) */
        if (k.blokDuzen) k.blokDuzen.hidden = !ov_.olur;             /* (düzenleme bloğu sade tablonun kendi sekmesinde kurulmaz) */
        if (!ov_.olur) return;
        const no_ = { s: bolumNo(t, 13), v: bolumNo(t, 14) };
        const imza = JSON.stringify([ov_, t.sade || 0, t.profil || 0, (t.ozet || {}).satir || 0, is_.durum || "", (kol[t.ad] || []).map(r => [r.ad, (r.ozet && r.ozet.tur) || ""]),
                                     t.duzen_oneri || 0, g_.oneriMesgul || "", g_.oneriHata || "", g_.yerindeOneri || "", t.hazirlik || 0, g_.hazirHata || "", g_.yonMesaj || "", !!g_.yonMesgul, g_.ekleHata || "", (t.hedef_ek || {}).secenekler || 0, (t.hedef_ek || {}).esleme || 0, !!t.tablo_aciklama]);
        if (k.ornekImza === imza) return;
        k.ornekImza = imza;
        const mesgulOv = ovIs.durum === "calisiyor";
        /* YERİNDE ÖNERİ (03 Hazırlık Adımları): bölümün başlığındaki «Dil Modeline Önerdir» düğmesi, bölüm 09'daki
           önerinin AYNISINI ister (aynı istek, aynı kayıt) ve yalnız O BÖLÜME ait önerileri bölümün içinde gösterir; «Uygula»
           öneriyi o bölüme yazar. Kolon özeti yokken düğme kapalıdır (öneri kolonların değerlerine dayanır). */
        const yerindeOneri = (el_, bas_, turler_, bolumAdi) => {
            const bo = t.duzen_oneri, tur_ = turler_.join("+");
            if (!bo) return;
            const mesgul_ = g_.oneriMesgul || "";
            const iste_ = (islem, ek) => {
                if (g_.oneriMesgul) return;
                g_.oneriMesgul = islem; g_.oneriHata = ""; g_.yerindeOneri = tur_; ciz();
                istek(islem, Object.assign({ tablo: t.ad, sessiz: 1 }, ek || {})).then(j => {
                    g_.oneriMesgul = ""; g_.oneriHata = j && j.tamam ? "" : (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
                    ciz();
                });
            };
            const b_ = elYap("button", "dg-toplu-btn kts-yerinde-oneri-btn", mesgul_ === "duzen_oneri_yaz" && g_.yerindeOneri === tur_ ? "Dil Modeli Yazıyor" : "Dil Modeline Önerdir");
            b_.type = "button"; b_.disabled = !!mesgul_ || !bo.ozet_var || !t.tablo_aciklama;
            /* (öneri tablonun açıklamasına ve kolon özetine dayanır: ikisi de yokken düğme KAPALI, nedeni ipucunda) */
            b_.title = !bo.ozet_var ? "Önce kolon özetini hesaplayın (" + bolumNo(t, 6) + "): öneri kolonların değerlerine ve boş oranlarına dayanır"
                : !t.tablo_aciklama ? "Önce tablo açıklamasını yazdırın (" + bolumNo(t, 7) + "): öneri tablonun ne tuttuğuna ve kolon özetine dayanır"
                : "Dil modeli tablonun açıklamasına ve kolon özetine bakıp düzenleme önerir; bu bölüme ait öneriler burada görünür (hepsi bölüm 09'da)";
            b_.onclick = () => iste_("duzen_oneri_yaz", {});
            bas_.appendChild(b_);
            if (g_.oneriHata && g_.yerindeOneri === tur_) { const h_ = elYap("div", "gl-olcum-uyari kts-is-hata kts-yerinde-oneri-hata"); h_.append(elYap("b", "", "Öneri alınamadı"), elYap("span", "", g_.oneriHata)); el_.appendChild(h_); }
            const o_ = bo.oneri;
            if (!o_) return;
            const ogeler = o_.ogeler.filter(x => turler_.indexOf(x.tur) >= 0);
            if (!ogeler.length && g_.yerindeOneri !== tur_) return;         /* (öneri başka yerden istendi ve bu bölüme bir şey yok: bölüm kapalı kalır) */
            const ab_ = elYap("div", "kts-alt-bas kts-yerinde-oneri-bas");
            ab_.appendChild(elYap("b", "", "Dil Modelinin Önerisi"));
            el_.appendChild(ab_);
            if (!ogeler.length) {
                /* BU BÖLÜME öneri yok: ne olduğu açıkça yazar (dil modeli neye baktı ipucunda); başka bölümlere önerisi varsa kaç tane
                   olduğu ve dil modelinin kendi yorumu da gösterilir */
                const r_ = elYap("div", "kts-ozet-kaynak kts-yerinde-oneri-yok"), c_ = elYap("span", "kts-cip gri", bolumAdi);
                c_.title = "Dil modeli tablonun açıklamasına ve kolon özetine baktı; bu bölüme yazılacak bir düzenleme önermedi";
                r_.append(elYap("b", "", "Sonuç"), c_);
                if (o_.ogeler.length) { const d_ = elYap("span", "kts-cip mavi kts-yerinde-oneri-baska", "Başka " + ftBinlik(o_.ogeler.length) + " önerisi var (" + bolumNo(t, 10) + ")"); d_.title = "Dil modelinin öteki önerileri (kolon çıkarma, yapılmaması gerekenler, fikirler) bölüm " + noDe(t, 10) + " (Düzenleme bloğu) listelenir"; r_.appendChild(d_); }
                el_.appendChild(r_);
                if (o_.yorum) { const y_ = elYap("div", "kts-ozet-kaynak kts-yerinde-oneri-yorum"); y_.append(elYap("b", "", "Dil modelinin yorumu"), elYap("span", "kts-yerinde-oneri-yorum-metin", o_.yorum)); el_.appendChild(y_); }
                return;
            }
            const sar = elYap("div", "kts-isk-sar kts-oneri-sar"), tb = elYap("table", "dg-tablo kts-oneri-tablo kts-yerinde-oneri-tablo"), hr = elYap("tr"), thd = elYap("thead"), gv = elYap("tbody");
            ["No", "Ne Yapar", "Gerekçe", "Durum"].forEach(x => hr.appendChild(elYap("th", "", x)));
            ogeler.forEach(a => {
                const tr_ = elYap("tr", a.gecerli ? "" : "kts-oneri-alinmaz"), tdD = elYap("td", "kts-oneri-durum");
                if (!a.gecerli) { const c_ = elYap("span", "kts-cip kirmizi", "Alınamaz"); c_.title = "Sistem bu öneriyi bu haliyle alamaz; nedenini bölüm " + noDe(t, 10) + " yazıp öneriyi yeniden yazdırabilirsiniz"; tdD.appendChild(c_); }
                else if (a.uygulandi) tdD.appendChild(elYap("span", "kts-cip yesil", "Uygulandı"));
                else { const u_ = elYap("button", "dg-toplu-btn kts-yerinde-oneri-uygula", "Uygula"); u_.type = "button"; u_.disabled = !!mesgul_; u_.title = "Öneriyi bu bölüme yazar; burada değiştirebilir ya da kaldırabilirsiniz"; u_.onclick = () => iste_("duzen_oneri_uygula", { no: a.no }); tdD.appendChild(u_); }
                tr_.append(elYap("td", "", String(a.no)), elYap("td", a.gecerli ? "kts-oneri-metin" : "kts-oneri-hata", a.gecerli ? a.metin : (a.hata || "Öneri doğrulanamadı.")),
                           elYap("td", a.gerekce ? "kts-oneri-gerekce kts-oneri-metin" : "kts-oneri-gerekce kts-ozet-yok", a.gerekce || "Gerekçe yazılmadı"), tdD);
                gv.appendChild(tr_);
            });
            thd.appendChild(hr); tb.append(thd, gv); sar.appendChild(tb); el_.appendChild(sar);
        };
        const yenidenCiz = () => { k.ornekImza = null; ornekCiz(t, k); };
        const sonraCiz = () => {                     /* yazı kutusundaki değişiklikten sonra: basılı tıklama bitince çiz */
            if (g_.cizimBekliyor) return;
            g_.cizimBekliyor = true;
            const ciz = () => { g_.cizimBekliyor = false; yenidenCiz(); };
            if (!ktsBasili) { setTimeout(ciz, 0); return; }
            const birak = () => { document.removeEventListener("pointerup", birak, true); document.removeEventListener("pointercancel", birak, true); setTimeout(ciz, 0); };
            document.addEventListener("pointerup", birak, true); document.addEventListener("pointercancel", birak, true);
        };
        /* yazı kutusu: değer değişince (Enter ya da kutudan çıkış) BİR KEZ işlenir; «odak» çizimler arasında kutunun kimliğidir */
        const kutuBagla = (i_, odak, deger, isle) => {
            i_.dataset.odak = odak; i_.dataset.ilk = deger;
            const bak = () => { if (i_.value !== i_.dataset.ilk) { i_.dataset.ilk = i_.value; isle(i_.value); } };
            i_.onchange = bak; i_.onblur = bak;
        };
        const secYap = (secenekler, secili, bos, etiket, degisti) => {
            const sc_ = document.createElement("select");
            sc_.setAttribute("aria-label", etiket); sc_.disabled = mesgulOv;
            if (bos) { const o0 = document.createElement("option"); o0.value = ""; o0.textContent = bos; sc_.appendChild(o0); }
            secenekler.forEach(x => { const o_ = document.createElement("option"); o_.value = x[0]; o_.textContent = x[1]; sc_.appendChild(o_); });
            sc_.value = secili || "";
            sc_.onchange = () => degisti(sc_.value);
            return sc_;
        };
        /* ================= YAPILANDIRMA: 03 ve 05 HAZIRLIK ADIMLARI · 4 DÜZENLEME: 09 KİMLİK İÇİ PROFİL -> 10 ÖNERİ (duzenOneriCiz) -> 12 SADE VERİ SETİ =================
           Büyük kaynak tablo önce DÜZENLENİR: hazırlık adımları (yeni kolonlar ve filtreler, sırayla), kolon
           seçimi (02). Sonuç «<TABLO>_SADE» veri setidir (örnekleme YOK: bütün satırlar); oluşunca sayfaya AYRI TABLO olarak
           eklenir ve sonraki adımlar onunla yürür. Koşul satırı (kolon, koşul türü, değer) filtrede ve kurallarda AYNIDIR. */
        const sd_ = t.sade || {}, sdIs = sd_.is || {}, sdMesgul = sdIs.durum === "calisiyor";
        const fKolon = ov_.filtre_kolonlar || [], fAile = {}, fIslem = ov_.filtre_islemler || {}, sinir = ov_.filtre_sinir || {};
        fKolon.forEach(c => { fAile[c.ad] = c.aile; });
        const degersiz = i_ => i_ === "dolu" || i_ === "bos", listeli = i_ => i_ === "biri" || i_ === "haric";
        const kosulTam = c => !!c.kolon && !!c.islem && (degersiz(c.islem) ? true : listeli(c.islem) ? (c.degerler || []).length > 0
            : c.islem === "arasi" ? String(c.deger).trim() !== "" && String(c.deger2).trim() !== "" : String(c.deger).trim() !== "");
        const govde = c => (degersiz(c.islem) ? { kolon: c.kolon, islem: c.islem } : listeli(c.islem) ? { kolon: c.kolon, islem: c.islem, degerler: c.degerler.slice() }
            : c.islem === "arasi" ? { kolon: c.kolon, islem: c.islem, deger: String(c.deger), deger2: String(c.deger2) } : { kolon: c.kolon, islem: c.islem, deger: String(c.deger) });
        const taslakYap = c => ({ kolon: c.kolon, islem: c.islem, deger: c.deger === undefined ? "" : c.deger, deger2: c.deger2 === undefined ? "" : c.deger2, degerler: (c.degerler || []).slice() });
        const bosKosul = () => ({ kolon: "", islem: "", deger: "", deger2: "", degerler: [] });
        g_.filtreAcik = g_.filtreAcik || {}; g_.dagilim = g_.dagilim || {};
        const duzMesgul = mesgulOv || sdMesgul;
        /* KOŞUL SATIRI: el'e ekler. c: taslak koşul; baslik: satır başlığı; anahtar: değer listesinin açık / kapalı durumu için;
           degisti(): koşul değişti (kaydet + yeniden çiz); sil(): koşul silinir. */
        const kosulSatiri = (el, c, baslik, anahtar, degisti, sil, kolonlar_) => {
            const r_ = elYap("div", "kts-ozet-kaynak kts-filtre-kosul");
            r_.setAttribute("role", "group"); r_.setAttribute("aria-label", baslik);
            r_.appendChild(elYap("b", "", baslik));
            const ks_ = secYap((kolonlar_ || fKolon).map(x => [x.ad, x.ad]), c.kolon, "Kolon seçin", baslik + ": kolon", v => {
                c.kolon = v;
                const izinli = (fIslem[fAile[v]] || []).map(x => x[0]);
                if (izinli.indexOf(c.islem) < 0) c.islem = izinli[0] || "";
                c.deger = ""; c.deger2 = ""; c.degerler = []; g_.filtreAcik[anahtar] = false;
                degisti();
            });
            ks_.classList.add("kts-filtre-kolon"); ks_.disabled = duzMesgul; ks_.dataset.odak = anahtar + ":kolon";
            r_.appendChild(ks_);
            const aile_ = fAile[c.kolon] || "";
            if (c.kolon) {
                const is2 = secYap(fIslem[aile_] || [], c.islem, "", baslik + ": koşul türü", v => { c.islem = v; if (!listeli(v)) g_.filtreAcik[anahtar] = false; degisti(); });
                is2.classList.add("kts-filtre-islem"); is2.disabled = duzMesgul; is2.dataset.odak = anahtar + ":islem";
                r_.appendChild(is2);
            }
            const kutu = (alan, yer) => {
                const i_ = document.createElement("input");
                i_.type = aile_ === "tarih" ? "date" : "text"; i_.className = "ft-esik-kutu kts-filtre-deger"; i_.disabled = duzMesgul;
                if (aile_ === "sayi") i_.inputMode = "decimal";
                i_.placeholder = yer; i_.value = c[alan] || ""; i_.setAttribute("aria-label", baslik + ": " + yer);
                kutuBagla(i_, anahtar + ":" + alan, i_.value, v => { c[alan] = v; degisti(true); });
                return i_;
            };
            if (c.kolon && c.islem && !degersiz(c.islem)) {
                if (listeli(c.islem)) {
                    (c.degerler || []).forEach(v => {
                        const c_ = elYap("span", "kts-isk-cip kts-filtre-secili", v), x_ = elYap("button", "kts-isk-cip-x", "×");
                        x_.type = "button"; x_.disabled = duzMesgul; x_.title = v + " değerini çıkar"; x_.setAttribute("aria-label", x_.title);
                        x_.onclick = () => { c.degerler = c.degerler.filter(q => q !== v); degisti(); };
                        c_.appendChild(x_); r_.appendChild(c_);
                    });
                    const ek_ = document.createElement("input");
                    ek_.type = "text"; ek_.className = "ft-esik-kutu kts-filtre-deger kts-filtre-ekle-kutu"; ek_.disabled = duzMesgul;
                    ek_.placeholder = "Değer yazıp Enter"; ek_.setAttribute("aria-label", baslik + ": değer ekle");
                    kutuBagla(ek_, anahtar + ":ekle", "", v0 => { const v = aile_ === "metin" ? v0 : v0.trim(); if (v !== "" && c.degerler.indexOf(v) < 0) { c.degerler.push(v); degisti(true); } });
                    r_.appendChild(ek_);
                    /* kategorik kolonda (kolon özetinde değer listesi olan) değerler listeden seçilir */
                    const kr_ = (kol[t.ad] || []).find(q => q.ad === c.kolon);
                    if (kr_ && kr_.ozet && kr_.ozet.tur === "kategorik") {
                        const lb_ = elYap("button", "dg-toplu-btn kts-filtre-liste-btn", g_.filtreAcik[anahtar] ? "Değer Listesini Gizle" : "Değerlerden Seç");
                        lb_.type = "button"; lb_.disabled = duzMesgul; lb_.dataset.odak = anahtar + ":liste";
                        lb_.title = "Kolonun kolon özetinde sayılan bütün değerleri; tıklanan değer koşula girer";
                        lb_.onclick = () => {
                            g_.filtreAcik[anahtar] = !g_.filtreAcik[anahtar];
                            if (g_.filtreAcik[anahtar] && !(g_.dagilim[c.kolon] && g_.dagilim[c.kolon].durum === "hazir")) {
                                g_.dagilim[c.kolon] = { durum: "yukleniyor" };
                                const kolon_ = c.kolon;
                                istek("dagilim", { tablo: t.ad, kolon: kolon_, sessiz: 1 }).then(j => {
                                    g_.dagilim[kolon_] = j && j.tamam && j.dagilim ? { durum: "hazir", veri: j.dagilim } : { durum: "hata", hata: (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi." };
                                    yenidenCiz();
                                });
                            }
                            yenidenCiz();
                        };
                        r_.appendChild(lb_);
                    }
                }
                else if (c.islem === "arasi") r_.append(kutu("deger", aile_ === "tarih" ? "başlangıç" : "en az"), elYap("span", "kts-filtre-ayrac", "–"), kutu("deger2", aile_ === "tarih" ? "bitiş" : "en çok"));
                else r_.appendChild(kutu("deger", aile_ === "sayi" ? "sayı" : aile_ === "tarih" ? "tarih" : "değer"));
            }
            if (!kosulTam(c)) { const e_ = elYap("span", "kts-cip sari kts-filtre-eksik", "Eksik"); e_.title = "Kolon, koşul ve değer tamamlanınca geçerli olur; o zamana kadar uygulanmaz"; r_.appendChild(e_); }
            const sil_ = elYap("button", "dg-toplu-btn kts-filtre-sil", "Koşulu Sil");
            sil_.type = "button"; sil_.disabled = duzMesgul; sil_.dataset.odak = anahtar + ":sil";
            sil_.onclick = sil;
            r_.appendChild(sil_);
            el.appendChild(r_);
            /* değer listesi: bütün değerler çip olarak (satırdaki payıyla); seçili olan yeşil */
            if (g_.filtreAcik[anahtar] && listeli(c.islem)) {
                const dg_ = g_.dagilim[c.kolon] || {}, pn_ = elYap("div", "kts-ozet-kaynak kts-filtre-liste");
                pn_.setAttribute("role", "group"); pn_.setAttribute("aria-label", c.kolon + " kolonunun değerleri");
                if (dg_.durum === "hazir") {
                    (dg_.veri.degerler || []).slice(0, sinir.deger || 250).forEach(dv => {
                        const ad_ = String(dv[0]), sc_ = c.degerler.indexOf(ad_) >= 0;
                        const b_ = elYap("button", "gl-cip gl-cip-tik" + (sc_ ? " secili" : ""), ad_ + (dv[2] === null || dv[2] === undefined ? "" : " (" + ftOran(dv[2]) + ")"));
                        b_.type = "button"; b_.disabled = duzMesgul; b_.setAttribute("aria-pressed", sc_ ? "true" : "false"); b_.title = ftBinlik(dv[1]) + " satır";
                        b_.onclick = () => { c.degerler = sc_ ? c.degerler.filter(q => q !== ad_) : c.degerler.concat([ad_]); degisti(); };
                        pn_.appendChild(b_);
                    });
                }
                else pn_.appendChild(elYap("span", "kts-cip " + (dg_.durum === "hata" ? "sari" : "gri"), dg_.durum === "hata" ? "Değer listesi alınamadı: " + dg_.hata : "Değerler getiriliyor"));
                el.appendChild(pn_);
            }
        };
        /* ---------------- 03 ve 05 HAZIRLIK ADIMLARI (yapılandırma; sunucu: fe_agent/hazirlik.py) ----------------
           Yeni kolonlar ve filtreler TEK sıralı listededir: kullanıcı «Adım Ekle» ile istediği türden adımı istediği kadar ekler;
           adımlar yukarıdan aşağı, eklendiği sırayla okunur (yukarı / aşağı taşınır, silinir). KURAL: bir adım yalnız kaynak
           kolonlara ve ÜSTÜNDEKİ adımların ürettiği yeni kolonlara bakabilir; kolon listeleri buna göre daralır.
             Yeni kolon adımı: tablonun kolonlarından hesaplanan yeni kolon (altı tür: fe_agent/duzenleme.py); tablonun kolonu olur.
             Filtre adımı    : koşulların hepsini sağlayan satırlar kalır (koşul satırı filtrede ve kurallarda AYNIDIR).
           İKİ BÖLÜM: adımlar rol seçiminden (04) ÖNCE (03) ve SONRA (05) olmak üzere iki bölümde durur. Liste TEKTİR ve sıralıdır;
           05'in adımları `sonra` işareti taşır ve listenin sonundadır (adım numarası iki bölümde kesintisiz sürer). 03'ün son adımı
           «Aşağı» ile 05'in başına, 05'in ilk adımı «Yukarı» ile 03'ün sonuna geçer. 04'te başka tablodan alınan hedef 05'e yazılır.
             Başka tablodan kolon adımı: sayfadaki başka bir tablodan, eşleşme kolonlarıyla (left join; satır sayısı değişmez; «Eşleşmeyen satır: Tablodan Çıkarılsın» seçilirse inner join)
                               bir ya da çok kolon alınır; alınan kolonlar tablonun kolonu olur (sonraki adımlar, roller, kolon
                               özeti, örneklem ve sade tablo onları görür). Eşleşme ölçümü hedef formundakiyle AYNI araçtır (eslemeArac).
           Adım TAMAMLANINCA hemen kaydedilir (`hazirlik_kaydet`: tam adımların sıralı listesi); eksik adım ekranda durur.
           Adım yokken bölüm KAPALIDIR (yalnız başlık; ekleme düğmeleri başlıkta). Kaynak veri değişmez. */
        {
            const hz_ = t.hazirlik || { adimlar: [], sinir: {}, kolon_olur: false };
            const hSinir = hz_.sinir || {}, kolonOlur = !!hz_.kolon_olur && !!sd_.olur;
            const TUR_ = [["kural", "Koşullara göre değer"], ["tarih_parca", "Tarihten parça"], ["gun_farki", "İki tarih arası gün"], ["aralik", "Aralıklara bölme"], ["seyrek", "Seyrek değerleri toplama"], ["ozel_bos", "Özel değeri boş sayma"]];
            const PARCA_ = [["yil_ay", "Yıl ve ay (YYYYAA)"], ["yil", "Yıl"], ["ay", "Ay (1 - 12)"], ["hafta_gunu", "Haftanın günü (1 Pazartesi - 7 Pazar)"], ["hafta_sonu", "Hafta sonu mu (1 / 0)"], ["saat", "Günün saati (0 - 23)"]];
            const liste_ = m_ => String(m_ || "").split(";").map(x => x.trim()).filter(x => x !== "");
            const sayiMi = x => /^-?\d+([.,]\d+)?$/.test(x);
            const kuralTaslak = r_ => ({ etiket: r_.etiket || "", kosullar: (r_.kosullar || []).map(taslakYap) });
            const turetTaslak = x => ({ ad: x.ad || "", tur: x.tur || "kural", diger: x.diger === undefined ? (sd_.diger || "DIGER") : x.diger, kurallar: (x.kurallar || []).map(kuralTaslak),
                kolon: x.kolon || "", kolon2: x.kolon2 || "", parca: x.parca || "", sinirlar: (x.sinirlar || []).join("; "), tut: (x.tut || []).join("; "), degerler: (x.degerler || []).join("; ") });
            /* «ekle» taslağı: tablo; ek: eşleşme çiftleri (kayıtlı olanlar ve kullanıcının eklediği FARKLI ADLI çiftler); secili: işaretli
               çiftlerin anahtarı; kolonlar: [{kolon: o tablodaki kolon, ad: bu tablodaki adı ("" = aynı adla)}] */
            /* (sonra: adım rollerden SONRAKİ bölümdedir (05); işaret yalnız o adımlarda durur) */
            const bolumlu = (d_, a) => { if (a.sonra) d_.sonra = true; return d_; };
            /* (karşılığı olmayan satırlar çıkarılsın: yalnız seçiliyken gövdeye yazılır; taslakta yalnizEslesen, sunucuda yalniz_eslesen) */
            const eslesenli = (d_, var_) => { if (var_) d_.yalniz_eslesen = true; return d_; };
            const adimTaslak = a => bolumlu(a.tur === "kolon" ? { tur: "kolon", x: turetTaslak(a.tanim) }
                : a.tur === "ekle" ? { tur: "ekle", tablo: a.tablo || "", ek: (a.anahtar || []).map(c => [c[0], c[1]]), secili: (a.anahtar || []).map(esAnh),
                                       kolonlar: (a.kolonlar || []).map(q => ({ kolon: q.kolon, ad: q.ad && q.ad !== q.kolon ? q.ad : "" })), yeniSol: "", yeniSag: "", yalnizEslesen: a.yalniz_eslesen === true }
                : { tur: "filtre", kosullar: (a.kosullar || []).map(taslakYap) }, a);
            const ekSecenek = (t.hedef_ek || {}).secenekler || [];              /* kolon alınabilecek tablolar (hedef formuyla aynı liste) */
            /* eşleşme ADAYLARI: adı iki tabloda aynı olan kolonlar + taslaktaki çiftler; işaretli olanlar adımın eşleşmesidir */
            const ekAday = a => { const y = ekSecenek.find(q => q.ad === a.tablo); return y ? y.ortak.concat(a.ek.filter(e => !y.ortak.some(c => esAnh(c) === esAnh(e)))) : a.ek.slice(); };
            const ekSecili = a => ekAday(a).filter(c => a.secili.indexOf(esAnh(c)) >= 0);
            g_.hazir = g_.hazir || [];
            /* KOLONLAR: kaynak kolonlar (sunucudaki yeni kolonlar hariç) ve her adımın BAKABİLDİĞİ kolonlar (kaynak + üstündeki
               adımların ürettiği, kaydedilmiş yeni kolonlar: ailesi sunucudan) */
            const sunucuYeni = {};
            hz_.adimlar.forEach(a => { if (a.tur === "kolon") sunucuYeni[a.tanim.ad] = 1; else if (a.tur === "ekle") (a.kolonlar || []).forEach(q => { sunucuYeni[q.ad] = 1; }); });
            const kaynakKol = fKolon.filter(c => !sunucuYeni[c.ad]);
            const yeniAd = a => (a.tur === "kolon" ? String(a.x.ad).trim() : "");
            /* adımın ÜRETTİĞİ kolon adları: yeni kolon adımında tek ad; başka tablodan kolon adımında alınan her kolonun bu tablodaki adı */
            const uretilen = a => (a.tur === "kolon" ? [yeniAd(a)] : a.tur === "ekle" ? a.kolonlar.map(q => String(q.ad || "").trim() || q.kolon) : []).filter(Boolean);
            const bakabilir = i => { const once = {}; g_.hazir.slice(0, i).forEach(a => uretilen(a).forEach(n => { once[n] = 1; })); return fKolon.filter(c => !sunucuYeni[c.ad] || once[c.ad]); };
            const kolAile = (i, a_) => bakabilir(i).filter(c => !a_ || c.aile === a_).map(c => [c.ad, c.ad]);
            /* ad geçerli mi: kalıba uyar, kaynak kolonun adı değil, başka bir adımın (ya da aynı adımın başka kolonunun: qi) ürettiği ad değil */
            const adKalip = /^[A-Za-z][A-Za-z0-9_]{0,29}$/;
            const baskaAdlar = (i, qi) => { const l = []; g_.hazir.forEach((y, yi) => uretilen(y).forEach((n, ni) => { if (!(yi === i && (qi === undefined || ni === qi))) l.push(n.toLowerCase()); })); return l; };
            const adVar = (a_, i, qi) => kaynakKol.some(c => c.ad.toLowerCase() === a_.toLowerCase()) || baskaAdlar(i, qi).indexOf(a_.toLowerCase()) >= 0;
            const adGecerli = (a_, i, qi) => adKalip.test(a_) && !adVar(a_, i, qi);
            const kuralTam = r_ => String(r_.etiket).trim() !== "" && r_.kosullar.length > 0 && r_.kosullar.every(kosulTam);
            const turTam = x => x.tur === "kural" ? x.kurallar.length > 0 && x.kurallar.every(kuralTam)
                : x.tur === "tarih_parca" ? !!x.kolon && !!x.parca
                : x.tur === "gun_farki" ? !!x.kolon && !!x.kolon2 && x.kolon !== x.kolon2
                : x.tur === "aralik" ? !!x.kolon && liste_(x.sinirlar).length > 0 && liste_(x.sinirlar).every(sayiMi)
                : x.tur === "seyrek" ? !!x.kolon && liste_(x.tut).length > 0
                : !!x.kolon && liste_(x.degerler).length > 0;
            const ekleEksik = (a, i) => (!a.tablo ? "Kolonun alınacağı tabloyu seçin" : !ekSecili(a).length ? "En az bir eşleşme kolonu işaretleyin" : !a.kolonlar.length ? "Alınacak en az bir kolon seçin"
                : uretilen(a).some((n, qi) => !adGecerli(n, i, qi)) ? "Alınan kolonların bu tablodaki adlarını düzeltin" : "");
            const adimTam = (a, i) => (a.tur === "kolon" ? adGecerli(yeniAd(a), i) && turTam(a.x) : a.tur === "ekle" ? !ekleEksik(a, i) : a.kosullar.some(kosulTam));
            const turetGovde = x => {
                const ad_ = String(x.ad).trim(), dg_ = String(x.diger).trim() || (sd_.diger || "DIGER");
                if (x.tur === "kural") return { ad: ad_, diger: dg_, kurallar: x.kurallar.map(r_ => ({ etiket: String(r_.etiket).trim(), kosullar: r_.kosullar.map(govde) })) };
                if (x.tur === "tarih_parca") return { ad: ad_, tur: x.tur, kolon: x.kolon, parca: x.parca };
                if (x.tur === "gun_farki") return { ad: ad_, tur: x.tur, kolon: x.kolon, kolon2: x.kolon2 };
                if (x.tur === "aralik") return { ad: ad_, tur: x.tur, kolon: x.kolon, sinirlar: liste_(x.sinirlar) };
                if (x.tur === "seyrek") return { ad: ad_, tur: x.tur, kolon: x.kolon, tut: liste_(x.tut), diger: dg_ };
                return { ad: ad_, tur: x.tur, kolon: x.kolon, degerler: liste_(x.degerler) };
            };
            const adimGovde = a => bolumlu(a.tur === "kolon" ? { tur: "kolon", tanim: turetGovde(a.x) }
                : a.tur === "ekle" ? eslesenli({ tur: "ekle", tablo: a.tablo, anahtar: ekSecili(a), kolonlar: a.kolonlar.map(q => ({ kolon: q.kolon, ad: String(q.ad || "").trim() || q.kolon })) }, a.yalnizEslesen)
                : { tur: "filtre", kosullar: a.kosullar.filter(kosulTam).map(govde) }, a);
            const yalin = a => bolumlu(a.tur === "kolon" ? { tur: "kolon", tanim: a.tanim } : a.tur === "ekle" ? eslesenli({ tur: "ekle", tablo: a.tablo, anahtar: a.anahtar, kolonlar: (a.kolonlar || []).map(q => ({ kolon: q.kolon, ad: q.ad })) }, a.yalniz_eslesen === true)
                : { tur: "filtre", kosullar: a.kosullar }, a);
            /* TASLAK: sunucudaki adımlar + ekranda henüz tamamlanmamış adımlar. Sunucudaki liste değişince: taslaktaki TAM adımların
               yerine sunucunun adımları SIRAYLA konur (eksik adımlar ve eksik koşullar yerinde kalır); sayılar tutmuyorsa (adımlar
               başka yerden değişti: ör. dil modelinin önerisi uygulandı) sunucunun adımları alınır, eksikler sona eklenir. */
            const sunucuH = JSON.stringify(hz_.adimlar.map(yalin));
            if (g_.hazirSunucu !== sunucuH) {
                const eski = g_.hazir, tamlar = eski.map((a, i) => adimTam(a, i));
                let j = 0;
                g_.hazir = tamlar.filter(Boolean).length === hz_.adimlar.length
                    ? eski.map((a, i) => { if (!tamlar[i]) return a; const s_ = adimTaslak(hz_.adimlar[j++]); if (a.tur === "filtre" && s_.tur === "filtre") s_.kosullar = s_.kosullar.concat(a.kosullar.filter(c => !kosulTam(c)));
                        /* (başka tablodan kolon: kullanıcının eklediği ama işaretlemediği çiftler ve yarım seçim ekranda kalır) */
                        if (a.tur === "ekle" && s_.tur === "ekle" && a.tablo === s_.tablo) { a.ek.forEach(e => { if (!s_.ek.some(c => esAnh(c) === esAnh(e))) s_.ek.push(e); }); s_.yeniSol = a.yeniSol; s_.yeniSag = a.yeniSag; }
                        if (a.rol) { s_.rol = a.rol; s_.rolAtanan = a.rolAtanan; }                 /* (04'ten açılan adımın rol işareti) */
                        return s_; })
                    : hz_.adimlar.map(adimTaslak).concat(eski.filter((a, i) => !tamlar[i]));
                g_.hazir = g_.hazir.filter(a => !a.sonra).concat(g_.hazir.filter(a => a.sonra));       /* (05'in adımları hep sonda) */
                g_.hazirSunucu = sunucuH;
            }
            /* 04'TEKİ «Kuralla Oluştur»: o rol için 05'e bir «Yeni kolon» adımı açılır (`rol` işareti taslakta durur; adım
               kaydedilince ürettiği kolon o rol olarak seçilir: hKaydet). Dönem için «Tarihten parça: yıl ve ay» hazır gelir. */
            if (g_.rolAdimIste) {
                const kod_ = g_.rolAdimIste, S_ = ROL_SOZ[kod_];
                g_.rolAdimIste = null;
                if (S_ && kolonOlur && !g_.hazir.some(a => a.rol === kod_) && g_.hazir.length < (hSinir.adim || 30) && g_.hazir.filter(a => a.tur === "kolon").length < (hSinir.kolon || 10)) {
                    const a = { tur: "kolon", x: turetTaslak(kod_ === "donem" ? { tur: "tarih_parca", parca: "yil_ay" } : { kurallar: [{ etiket: "", kosullar: [] }] }), sonra: true, rol: kod_ };
                    if (a.x.tur === "kural") a.x.kurallar[0].kosullar = [bosKosul()];
                    /* (ad önerisi: tabloda yoksa rolün adı) */
                    if (!fKolon.some(c => c.ad.toLowerCase() === S_.oneri.toLowerCase()) && !g_.hazir.some(y => (y.tur === "kolon" && String(y.x.ad).trim().toLowerCase() === S_.oneri.toLowerCase()))) a.x.ad = S_.oneri;
                    g_.hazir.push(a);
                }
                g_.rolAdimOdak = kod_;
            }
            /* rolün ŞİMDİKİ kolonları (sayfanın son verisinden; bu çizimdeki `t` eskimiş olabilir) */
            const rolSimdi = kod_ => ((((veri && veri.tablolar.find(x => x.ad === t.ad)) || t).roller || {})[kod_] || {}).kolonlar || [];
            /* (rol bu arada elle seçildiyse, henüz kaydedilmemiş adımın rol işareti kalkar) */
            g_.hazir.forEach(a => { if (a.rol && a.rolAtanan === undefined && rolSimdi(a.rol).length) delete a.rol; });
            const hKaydet = () => {
                const tam = g_.hazir.map((a, i) => (adimTam(a, i) ? adimGovde(a) : null)).filter(Boolean);
                /* (ekran kayıtlı adımlarla aynı: gönderilecek bir şey yok; önceki «kaydedilemedi» de artık geçerli değil) */
                if (JSON.stringify(tam) === JSON.stringify(hz_.adimlar.map(a => adimGovde(adimTaslak(a))))) { g_.hazirHata = ""; return; }
                g_.hazirHata = "";
                /* (04'ten açılan adımların rolleri: kayıttan ÖNCEKİ seçim; elle seçilmiş / kaldırılmış rolün üstüne yazılmaz) */
                const onceRol = {};
                g_.hazir.forEach(a => { if (a.rol) onceRol[a.rol] = rolSimdi(a.rol).slice(); });
                istek("hazirlik_kaydet", { tablo: t.ad, adimlar: tam, sessiz: 1 }).then(j => {
                    g_.hazirHata = j && j.tamam ? "" : (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
                    if (g_.hazirHata) { yenidenCiz(); return; }
                    /* 04'ten «Kuralla Oluştur» ile açılan adım KAYDEDİLDİ: ürettiği kolon o rol olarak seçilir. Rol bu arada ELLE
                       seçildiyse dokunulmaz (adımın rol işareti kalkar). Kolonun adı sonradan değişirse rol yeni adı izler: yalnız
                       rol hâlâ bu adımın kolonuyken (kullanıcının elle kaldırdığı / değiştirdiği rol geri konmaz). */
                    const rl_ = {};
                    g_.hazir.forEach((a, i) => {
                        if (!(a.rol && a.tur === "kolon" && adimTam(a, i))) return;
                        const n_ = yeniAd(a), o_ = onceRol[a.rol] || [];
                        if (a.rolAtanan === undefined) { if (!o_.length) { rl_[a.rol] = { kolonlar: [n_] }; a.rolAtanan = n_; } else delete a.rol; }
                        else if (a.rolAtanan !== n_) { if (o_.length === 1 && o_[0] === a.rolAtanan) rl_[a.rol] = { kolonlar: [n_] }; a.rolAtanan = n_; }
                    });
                    if (Object.keys(rl_).length) istek("roller_kaydet", { tablo: t.ad, roller: rl_, sessiz: 1 }).then(() => { k.rolImza = ""; k.ornekImza = null; ciz(); });
                });
            };
            const yazi = (deger, yer, etiket, sinif, odak, isle) => {
                const i_ = document.createElement("input");
                i_.type = "text"; i_.className = "ft-esik-kutu kts-filtre-deger " + sinif; i_.disabled = duzMesgul; i_.placeholder = yer; i_.value = deger || "";
                i_.setAttribute("aria-label", etiket);
                kutuBagla(i_, odak, i_.value, isle);
                return i_;
            };
            const dugme = (metin, sinif, odak, basildi, ipucu) => { const b_ = elYap("button", "dg-toplu-btn " + sinif, metin); b_.type = "button"; b_.disabled = duzMesgul; b_.dataset.odak = odak; b_.onclick = basildi; if (ipucu) b_.title = ipucu; return b_; };
            const secim = (secenekler, deger, yer, etiket, sinif, odak, isle) => { const s_ = secYap(secenekler, deger, yer, etiket, isle); s_.classList.add("kts-filtre-kolon", sinif); s_.disabled = duzMesgul; s_.dataset.odak = odak; return s_; };
            const ara = m_ => elYap("span", "kts-turet-ara", m_);
            /* bir adım başka bir adımın ürettiği yeni kolona bakıyor mu (taşıma ve silme buna göre kapanır) */
            const bakar = (a, ad_) => !!ad_ && (a.tur === "filtre" ? a.kosullar.some(c => c.kolon === ad_)
                : a.tur === "ekle" ? ekSecili(a).some(c => c[0] === ad_)
                : a.x.tur === "kural" ? a.x.kurallar.some(r_ => r_.kosullar.some(c => c.kolon === ad_)) : a.x.kolon === ad_ || a.x.kolon2 === ad_);
            /* SAYILAR (sınırlar iki bölümün TOPLAMINA uygulanır) */
            const kolonSay = g_.hazir.filter(a => a.tur === "kolon").length, kosulSay = g_.hazir.reduce((n, a) => n + (a.tur === "filtre" ? a.kosullar.length : 0), 0);
            const dolu_ = g_.hazir.length >= (hSinir.adim || 30);
            const ekleSay = g_.hazir.reduce((n, a) => n + (a.tur === "ekle" ? a.kolonlar.length : 0), 0);
            const onceSay = () => g_.hazir.filter(a => !a.sonra).length;
            const SONRA_AD = "Sonraki Hazırlık Adımları";
            /* sunucunun «N. adım ...» hatası hangi bölümün adımını söylüyor (kayıtlı adımlara göre) */
            const hataSonra = m_ => { const e_ = /^(\d+)\. adım/.exec(m_ || ""), a_ = e_ && hz_.adimlar[+e_[1] - 1]; return !!(a_ && a_.sonra); };
            /* BİR BÖLÜM: sonra false -> 03 (rol seçiminden önce), true -> 05 (rol seçiminden sonra). İkisi AYNI düzenleyicidir. */
            const bolumCiz = (el, sonra) => {
            el.textContent = "";
            const buBolum = g_.hazir.filter(a => !!a.sonra === sonra), od_ = sonra ? "hs" : "h";
            const hDegisti = yazi_ => { g_.hazirHataSonra = sonra; g_.yonMesaj = ""; hKaydet(); if (yazi_) sonraCiz(); else yenidenCiz(); };
            const tasi = (i, j) => { const x_ = g_.hazir[i]; g_.hazir[i] = g_.hazir[j]; g_.hazir[j] = x_; g_.filtreAcik = {}; hDegisti(); };
            /* yeni adım BU bölümün sonuna: 03'te ilk «sonra» adımının önüne, 05'te listenin sonuna */
            const adimEkle = a => { if (sonra) { a.sonra = true; g_.hazir.push(a); } else g_.hazir.splice(onceSay(), 0, a); yenidenCiz(); };
            /* EKLEME DÜĞMELERİ: bölümde adım yokken başlıkta, varken adımların altında */
            const kolonEkle = dugme("Yeni Kolon Adımı Ekle", "kts-hazir-ekle kts-turet-ekle", od_ + ":kolonekle", () => {
                const a = { tur: "kolon", x: turetTaslak({ kurallar: [{ etiket: "", kosullar: [] }] }) };
                a.x.kurallar[0].kosullar = [bosKosul()]; adimEkle(a);
            }, "Tablonun kolonlarından (ve üstteki adımların ürettiği kolonlardan) hesaplanan yeni bir kolon ekler");
            kolonEkle.disabled = duzMesgul || dolu_ || kolonSay >= (hSinir.kolon || 10);
            const filtreEkle = dugme("Filtre Adımı Ekle", "kts-hazir-ekle kts-filtre-ekle", od_ + ":filtreekle", () => adimEkle({ tur: "filtre", kosullar: [bosKosul()] }),
                "Satırları süzen bir adım ekler: koşulların hepsini sağlayan satırlar kalır");
            filtreEkle.disabled = duzMesgul || dolu_ || kosulSay >= (hSinir.kosul || 20);
            const almaEkle = dugme("Başka Tablodan Kolon Adımı Ekle", "kts-hazir-ekle kts-alma-ekle", od_ + ":almaekle", () => {
                const y = ekSecenek[0], gor_ = {}; bakabilir(sonra ? g_.hazir.length : onceSay()).forEach(c => { gor_[c.ad] = 1; });
                adimEkle({ tur: "ekle", tablo: y.ad, ek: [], secili: y.ortak.filter(c => gor_[c[0]]).map(esAnh), kolonlar: [], yeniSol: "", yeniSag: "" });
            }, ekSecenek.length ? "Sayfadaki başka bir tablodan, eşleşme kolonlarıyla kolon alır; alınan kolon bu tablonun kolonu olur (satır sayısı değişmez; istenirse eşleşmeyen satırlar çıkarılır)"
                                : "Sayfada kolon alınabilecek başka bir tablo yok: önce o tabloyu sayfaya ekleyin («Kaynak Tablo Ara»)");
            almaEkle.disabled = duzMesgul || dolu_ || !ekSecenek.length || ekleSay >= (hSinir.ekle || 30);
            const hb = bolumBas(bolumNo(t, sonra ? 5 : 3), sonra ? SONRA_AD : "Hazırlık Adımları");
            istegeBagli(hb, "Bu bölümü boş bırakabilirsiniz: adım eklenmezse tablo olduğu gibi kullanılır");
            hb.appendChild(elYap("span", "kts-ozet-bilgi", sonra
                ? (kolonOlur ? bolumNo(t, 3) + "'teki adımların devamıdır: kimlik, hedef, dönem ve segment seçiminden sonra eklenir. " + bolumNo(t, 4) + "'te kuralla oluşturulan ya da başka tablodan alınan kolon buraya adım olarak yazılır."
                             : bolumNo(t, 3) + "'teki filtre adımlarının devamıdır: kimlik, hedef, dönem ve segment seçiminden sonra eklenir.")
                : kolonOlur
                ? "Tabloya yeni kolon ekleyen, başka tablodan kolon alan ve satırları süzen adımlar; eklediğiniz sırayla, yukarıdan aşağı okunur. Bir adım yalnız üstündeki adımların ürettiği kolonlara bakabilir; kaynak veri değişmez."
                : "Satırları süzen adımlar: kolon özeti ve örneklem yalnız koşulların hepsini sağlayan satırlarla çalışır; kaynak veri değişmez."));
            if (!buBolum.length) {
                const y_ = elYap("span", "kts-cip gri kts-hazir-yok", "Yok"); y_.title = sonra ? "Bu bölümde hazırlık adımı tanımlanmadı" : "Hazırlık adımı tanımlanmadı: tablo olduğu gibi kullanılır";
                hb.appendChild(y_);
                if (kolonOlur) hb.append(kolonEkle, almaEkle);
                hb.appendChild(filtreEkle);
            }
            el.appendChild(hb);
            if (!sonra) yerindeOneri(el, hb, kolonOlur ? ["turet", "filtre"] : ["filtre"], kolonOlur ? "Yeni kolon ya da filtre önerilmedi" : "Filtre önerilmedi");
            /* yön önerisi uygulandı: ne değiştiği (mavi bilgi; sonraki değişiklikte kalkar) */
            if (g_.yonMesaj && !!g_.yonMesajSonra === sonra) { const r_ = elYap("div", "kts-ozet-kaynak kts-hazir-yon-satir"), c_ = elYap("span", "kts-cip mavi kts-hazir-yon-mesaj", "Yön değişti"); c_.title = g_.yonMesaj; r_.append(c_, elYap("span", "kts-hazir-yon-metin", g_.yonMesaj)); el.appendChild(r_); }
            /* hata, adımı olan bölümde görünür: kaydedilemeyen değişiklik en son dokunulan bölümde */
            if (g_.hazirHata) { if (!!g_.hazirHataSonra === sonra) { const r_ = elYap("div", "kts-ozet-kaynak kts-hazir-hata-satir"), c_ = elYap("span", "kts-cip kirmizi kts-hazir-hata", "Kaydedilemedi: " + g_.hazirHata); c_.title = g_.hazirHata; r_.appendChild(c_); el.appendChild(r_); } }
            /* kayıtlı adımlar ŞİMDİKİ sayfayla geçerli değilse (ör. kolon alınan tablo sayfadan çıkarıldı): nedeni (sunucudan) */
            else if (hz_.hata && hataSonra(hz_.hata) === sonra) { const r_ = elYap("div", "kts-ozet-kaynak kts-hazir-hata-satir"), c_ = elYap("span", "kts-cip kirmizi kts-hazir-gecersiz", "Adımlar uygulanamıyor: " + hz_.hata); c_.title = "Adımı düzeltin ya da silin; bu haliyle kolon özeti ve veri setleri hesaplanamaz"; r_.appendChild(c_); el.appendChild(r_); }
            g_.hazir.forEach((a, i) => {
                if (!!a.sonra !== sonra) return;
                const turAdi_ = a.tur === "kolon" ? "Yeni kolon" : a.tur === "ekle" ? "Başka tablodan kolon" : "Filtre";
                const kutu_ = elYap("div", "kts-hazir-adim " + (a.tur === "kolon" ? "kts-hazir-kolon kts-turet-kolon" : a.tur === "ekle" ? "kts-hazir-alma kts-ekle-kutu" : "kts-hazir-filtre"));
                kutu_.setAttribute("role", "group"); kutu_.setAttribute("aria-label", (i + 1) + ". adım: " + turAdi_.toLocaleLowerCase("tr")); kutu_.dataset.sira = String(i);
                const o_ = "h" + i, x = a.x;
                /* ADIM BAŞLIĞI: sıra, tür; sağda yukarı / aşağı / sil */
                const ab_ = elYap("div", "kts-ozet-kaynak kts-hazir-adim-bas");
                ab_.append(elYap("b", "", (i + 1) + ". adım"), elYap("span", "kts-cip mavi kts-hazir-tur", turAdi_));
                /* (04'teki «Kuralla Oluştur» ile açılan adım: hangi rolün kolonu olacağı) */
                if (a.rol && ROL_SOZ[a.rol]) { const c_ = elYap("span", "kts-cip mavi kts-hazir-rol", ROL_SOZ[a.rol].Ad + " kolonu");
                    c_.title = a.rolAtanan ? "Bu adımın ürettiği kolon " + bolumNo(t, 4) + "'te " + ROL_SOZ[a.rol].ad + " olarak seçildi" : "Adım tamamlanıp kaydedilince ürettiği kolon " + bolumNo(t, 4) + "'te " + ROL_SOZ[a.rol].ad + " olarak seçilir";
                    ab_.appendChild(c_); }
                const onceki = i > 0 ? g_.hazir[i - 1] : null, sonraki = i < g_.hazir.length - 1 ? g_.hazir[i + 1] : null;
                /* (engel: bakılan kolonun ADI; yoksa boş) */
                const yukariEngel = onceki ? (uretilen(onceki).find(n => bakar(a, n)) || "") : "", asagiEngel = sonraki ? (uretilen(a).find(n => bakar(sonraki, n)) || "") : "";
                /* BÖLÜM DEĞİŞTİRME: 05'in ilk adımı «Yukarı» ile 03'ün sonuna, 03'ün son adımı «Aşağı» ile 05'in başına geçer
                   (adımların sırası değişmez: yalnız bölüm işareti; bu yüzden engel olmaz) */
                const bolumYukari = sonra && (!onceki || !onceki.sonra), bolumAsagi = !sonra && (!sonraki || !!sonraki.sonra);
                const bolumGec = () => { if (a.sonra) delete a.sonra; else a.sonra = true; g_.filtreAcik = {}; hDegisti(); };
                const yk_ = dugme("Yukarı", "kts-hazir-yukari", o_ + ":yukari", bolumYukari ? bolumGec : () => tasi(i, i - 1),
                    bolumYukari ? "Adımı " + bolumNo(t, 3) + " Hazırlık Adımları bölümünün sonuna taşır" : !onceki ? "İlk adım" : yukariEngel ? "Bu adım üstündeki adımın ürettiği «" + yukariEngel + "» kolonuna bakıyor: onun üstüne çıkamaz" : "Adımı bir yukarı taşır");
                yk_.disabled = duzMesgul || (!bolumYukari && (!onceki || !!yukariEngel));
                const as_ = dugme("Aşağı", "kts-hazir-asagi", o_ + ":asagi", bolumAsagi ? bolumGec : () => tasi(i, i + 1),
                    bolumAsagi ? "Adımı " + bolumNo(t, 5) + " " + SONRA_AD + " bölümünün başına taşır" : !sonraki ? "Son adım" : asagiEngel ? "Altındaki adım bu adımın ürettiği «" + asagiEngel + "» kolonuna bakıyor: onun altına inemez" : "Adımı bir aşağı taşır");
                as_.disabled = duzMesgul || (!bolumAsagi && (!sonraki || !!asagiEngel));
                let bakanNo = -1, bakilanAd = "";
                g_.hazir.forEach((b_, bi) => { if (bakanNo < 0 && bi > i) { const n_ = uretilen(a).find(n => bakar(b_, n)); if (n_) { bakanNo = bi; bakilanAd = n_; } } });
                const sl_ = dugme("Adımı Sil", "kts-filtre-sil kts-hazir-sil" + (a.tur === "kolon" ? " kts-turet-sil" : ""), o_ + ":sil", () => { g_.hazir.splice(i, 1); g_.filtreAcik = {}; hDegisti(); },
                    bakanNo >= 0 ? (bakanNo + 1) + ". adım bu adımın ürettiği «" + bakilanAd + "» kolonuna bakıyor: önce onu değiştirin ya da silin" : "Adımı siler");
                sl_.disabled = duzMesgul || bakanNo >= 0;
                const sag_ = elYap("span", "kts-hazir-adim-dugme");
                sag_.append(yk_, as_, sl_);
                ab_.appendChild(sag_);
                kutu_.appendChild(ab_);
                if (a.tur === "ekle") {
                    /* ---- BAŞKA TABLODAN KOLON: tablo -> eşleşme kolonları -> alınacak kolonlar (adlarıyla) -> ne yapılacak -> eşleşme ölçümü ---- */
                    const secenek = ekSecenek.find(q => q.ad === a.tablo), gorunur = {};
                    bakabilir(i).forEach(c => { gorunur[c.ad] = 1; });
                    const adaylar = ekAday(a).filter(c => gorunur[c[0]]), seciliC = adaylar.filter(c => a.secili.indexOf(esAnh(c)) >= 0), sagAnahtar = seciliC.map(c => c[1]);
                    const satirE = (baslik, sinif) => { const r_ = elYap("div", "kts-ozet-kaynak kts-ekle-satir " + (sinif || "")); r_.appendChild(elYap("b", "", baslik)); kutu_.appendChild(r_); return r_; };
                    const r1 = satirE("Kolonun tablosu", "kts-ekle-tablo-satir");
                    r1.append(secim(ekSecenek.map(q => [q.ad, q.gorunen]), a.tablo, "Tablo seçin", (i + 1) + ". adım: kolonun alınacağı tablo", "kts-ekle-tablo", o_ + ":tablo", v => {
                                  const y = ekSecenek.find(q => q.ad === v); a.tablo = v; a.ek = []; a.kolonlar = []; a.yeniSol = ""; a.yeniSag = ""; a.secili = y ? y.ortak.filter(c => gorunur[c[0]]).map(esAnh) : []; hDegisti(); }));
                    if (a.tablo && !secenek) { const c_ = elYap("span", "kts-cip sari kts-ekle-tablo-yok", "Tablo sayfada yok"); c_.title = "Kolonun alındığı tablo sayfadan çıkarılmış: tabloyu yeniden ekleyin ya da adımı silin"; r1.appendChild(c_); }
                    if (secenek) {
                        /* EŞLEŞME KOLONLARI: adı iki tabloda aynı olanlar kendiliğinden listelenir; İŞARETLİ olanlarla eşleştirilir */
                        const r2 = satirE("Eşleşme kolonları", "kts-ekle-ortak");
                        r2.firstChild.title = "Satırlar işaretli kolonlarla eşleştirilir. Adı iki tabloda aynı olan kolonlar kendiliğinden listelenir";
                        if (!adaylar.length) { const c_ = elYap("span", "kts-cip sari kts-ekle-ortak-yok", "Adı aynı olan kolon yok"); c_.title = "İki tabloda adı aynı olan kolon yok. Aşağıdan adı farklı kolonları eşleşme olarak ekleyin"; r2.appendChild(c_); }
                        else {
                            const gr_ = elYap("div", "gl-cipler kts-ekle-cipler"); gr_.setAttribute("role", "group"); gr_.setAttribute("aria-label", (i + 1) + ". adım: eşleşme kolonları");
                            adaylar.forEach(c => {
                                const var_ = a.secili.indexOf(esAnh(c)) >= 0;
                                const b_ = elYap("button", "gl-cip gl-cip-tik kts-ekle-anahtar" + (var_ ? " secili" : ""), esCiftAd(c));
                                b_.type = "button"; b_.disabled = duzMesgul; b_.setAttribute("aria-pressed", var_ ? "true" : "false"); b_.dataset.odak = o_ + ":an:" + esAnh(c);
                                b_.title = (c[0] === c[1] ? "İki tabloda adı aynı olan kolon. " : "Bu tablonun " + c[0] + " kolonu, " + secenek.gorunen + " tablosunun " + c[1] + " kolonu. ")
                                    + (var_ ? "Satırlar bu kolonla eşleştirilir. Tıklayın: çıkar" : "Eşleşmede kullanılmıyor. Tıklayın: ekle");
                                b_.onclick = () => { a.secili = var_ ? a.secili.filter(q => q !== esAnh(c)) : a.secili.concat([esAnh(c)]);
                                                     const sag_ = ekSecili(a).map(q => q[1]); a.kolonlar = a.kolonlar.filter(q => sag_.indexOf(q.kolon) < 0); hDegisti(); };
                                gr_.appendChild(b_);
                            });
                            r2.appendChild(gr_);
                        }
                        /* ADI FARKLI KOLON: aynı bilgiyi taşıyan ama iki tabloda adı farklı olan kolonlar çift olarak eklenir (çip olur) */
                        const r2b = satirE("Adı farklı kolon", "kts-ekle-farkli");
                        r2b.firstChild.title = "Aynı bilgiyi taşıyan ama iki tabloda adı farklı olan kolonlar: ikisini seçip «Çift Ekle» ile eşleşme kolonlarına ekleyin";
                        const yeni_ = [a.yeniSol || "", a.yeniSag || ""];
                        const ce_ = dugme("Çift Ekle", "kts-ekle-cift-ekle", o_ + ":ciftekle", () => { a.ek.push(yeni_.slice()); a.secili.push(esAnh(yeni_)); a.kolonlar = a.kolonlar.filter(q => q.kolon !== yeni_[1]); a.yeniSol = ""; a.yeniSag = ""; hDegisti(); },
                                          "Seçtiğiniz iki kolonu eşleşme kolonlarına çift olarak ekler (işaretli gelir)");
                        ce_.disabled = duzMesgul || !yeni_[0] || !yeni_[1] || adaylar.some(c => esAnh(c) === esAnh(yeni_)) || seciliC.length >= (hSinir.anahtar || 6);
                        r2b.append(secim(bakabilir(i).map(c => [c.ad, c.ad]), yeni_[0], kisaAd(t) + " tablosunun kolonu", (i + 1) + ". adım: eşleşecek kolon (bu tablo)", "kts-ekle-sol", o_ + ":sol", v => { a.yeniSol = v; yenidenCiz(); }), ara("="),
                                   secim(secenek.kolonlar.map(c => [c, c]), yeni_[1], secenek.gorunen + " tablosunun kolonu", (i + 1) + ". adım: eşleşecek kolon (kolonun tablosu)", "kts-ekle-sag", o_ + ":sag", v => { a.yeniSag = v; yenidenCiz(); }), ce_);
                        /* ALINACAK KOLONLAR: o tablonun kolonları (eşleşme kolonları hariç: o değer bu tabloda zaten var); çiple alınır / çıkarılır */
                        const r3 = satirE("Alınacak kolonlar", "kts-ekle-kolonlar");
                        const gk_ = elYap("div", "gl-cipler kts-ekle-cipler"); gk_.setAttribute("role", "group"); gk_.setAttribute("aria-label", (i + 1) + ". adım: alınacak kolonlar");
                        secenek.kolonlar.filter(c => sagAnahtar.indexOf(c) < 0).forEach(c => {
                            const var_ = a.kolonlar.some(q => q.kolon === c), dolu2 = !var_ && ekleSay >= (hSinir.ekle || 30);
                            const b_ = elYap("button", "gl-cip gl-cip-tik kts-ekle-kolon" + (var_ ? " secili" : ""), c);
                            b_.type = "button"; b_.disabled = duzMesgul || dolu2; b_.setAttribute("aria-pressed", var_ ? "true" : "false"); b_.dataset.odak = o_ + ":kol:" + c;
                            b_.title = var_ ? "Bu kolon alınıyor. Tıklayın: çıkar" : dolu2 ? "Başka tablolardan en çok " + ftBinlik(hSinir.ekle || 30) + " kolon alınabilir" : "Tıklayın: bu kolonu al";
                            b_.onclick = () => { a.kolonlar = var_ ? a.kolonlar.filter(q => q.kolon !== c) : a.kolonlar.concat([{ kolon: c, ad: "" }]); hDegisti(); };
                            gk_.appendChild(b_);
                        });
                        r3.appendChild(gk_);
                        /* BU TABLODAKİ ADI: boş bırakılan o tablodaki adıyla gelir; değiştirilebilir */
                        if (a.kolonlar.length) {
                            const r4 = satirE("Bu tablodaki adı", "kts-ekle-adlar");
                            a.kolonlar.forEach((q, qi) => {
                                const son_ = String(q.ad || "").trim() || q.kolon;
                                const k_ = yazi(q.ad, q.kolon, (i + 1) + ". adım: " + q.kolon + " kolonunun bu tablodaki adı", "kts-ekle-ad", o_ + ":ad:" + q.kolon, v => { q.ad = v.trim(); hDegisti(true); });
                                k_.maxLength = 30; k_.title = q.kolon + " kolonu bu tabloya bu adla yazılır. Boş bırakırsanız o tablodaki adıyla gelir";
                                r4.append(elYap("span", "kts-turet-ara kts-ekle-ad-kolon", q.kolon), k_);
                                if (!adGecerli(son_, i, qi)) { const u_ = elYap("span", "kts-cip sari kts-ekle-ad-uyari", adVar(son_, i, qi) ? "Bu ad tabloda var" : "Ad geçersiz"); u_.title = "Harfle başlamalı; yalnız harf, rakam ve alt çizgi; en çok 30 karakter; bu tablodaki bir kolonun adı olamaz"; r4.appendChild(u_); }
                            });
                        }
                        /* KARŞILIĞI OLMAYAN SATIR: boş kalsın (satır sayısı değişmez) ya da tablodan çıkarılsın (yalnız iki tabloda da olanlar kalır) */
                        const r4b = satirE("Eşleşmeyen satır", "kts-ekle-karsiliksiz");
                        const gs_ = elYap("div", "gl-cipler kts-ekle-cipler"); gs_.setAttribute("role", "radiogroup"); gs_.setAttribute("aria-label", (i + 1) + ". adım: eşleşmeyen satır");
                        [[false, "Boş Kalsın", "Karşılığı olmayan satır tabloda kalır, alınan kolonları boş olur; satır sayısı değişmez"],
                         [true, "Tablodan Çıkarılsın", "Eşleşme kolonlarının değeri " + secenek.gorunen + " tablosunda olmayan satırlar tablodan çıkarılır; yalnız iki tabloda da olanlar kalır"]].forEach(s_ => {
                            const var_ = !!a.yalnizEslesen === s_[0];
                            const b_ = elYap("button", "gl-cip gl-cip-tik kts-ekle-karsiliksiz-cip" + (var_ ? " secili" : ""), s_[1]);
                            b_.type = "button"; b_.disabled = duzMesgul; b_.setAttribute("role", "radio"); b_.setAttribute("aria-checked", var_ ? "true" : "false"); b_.dataset.odak = o_ + ":karsiliksiz:" + (s_[0] ? "cikar" : "bos"); b_.title = s_[2];
                            b_.onclick = () => { if (var_) return; a.yalnizEslesen = s_[0]; hDegisti(); };
                            gs_.appendChild(b_);
                        });
                        r4b.appendChild(gs_);
                    }
                    /* NE YAPILACAK: seçimin düz cümlesi; eksikse neyin eksik olduğu */
                    const r5 = satirE("Ne yapılacak", "kts-ekle-ozet"), eksik_ = ekleEksik(a, i);
                    if (eksik_) { const u_ = elYap("span", "kts-cip sari kts-ekle-eksik", "Eksik"); u_.title = eksik_ + "; tamamlanınca kaydedilir"; r5.append(u_, ara(eksik_)); }
                    else r5.appendChild(elYap("span", "kts-ekle-ozet-metin", kisaAd(t) + " tablosunun her satırına, " + secenek.gorunen + " tablosunda eşleşme kolonları (" + seciliC.map(esCiftAd).join(", ") + ") aynı olan satırın "
                        + a.kolonlar.map(q => { const n_ = String(q.ad || "").trim(); return n_ && n_ !== q.kolon ? q.kolon + " (" + n_ + " adıyla)" : q.kolon; }).join(", ") + (a.kolonlar.length > 1 ? " değerleri" : " değeri")
                        + " yazılır. " + (a.yalnizEslesen ? "Karşılığı olmayan satırlar tablodan çıkarılır; bu tablonun satır sayısı azalır." : "Karşılığı olmayan satırda boş kalır; bu tablonun satır sayısı değişmez.")));
                    /* NE ZAMAN UYGULANIR: adım bir tariftir; kaynak veri seti değişmez, tablo her okunduğunda uygulanır */
                    if (secenek) satirE("Ne zaman", "kts-ekle-zaman").appendChild(elYap("span", "kts-ekle-zaman-metin", "Kolon özeti hesaplanırken, sade veri seti ve örneklem yazılırken, Birleştirme'de bu tablo okunurken. Kaynak veri seti değişmez."));
                    /* EŞLEŞME ÖLÇÜMÜ: hedef formundakiyle AYNI araç (hangi eşleşmeyle kaç satır eşleşiyor, hangi tabloda ne kadarı karşılıksız) */
                    if (secenek) {
                        eslemeArac(t, { kutu: kutu_, satir: b_ => satirE(b_, "kts-ekle-olcum"), mesgul: () => duzMesgul, hata: m => { g_.ekleHata = m; }, sonra: () => { k.ornekImza = null; ciz(); }, soz: ES_SOZ_KOLON })
                            .ciz(a.tablo, secenek.gorunen, seciliC, adaylar, adaylar.length > 0, a.ek.filter(e => !secenek.ortak.some(c => esAnh(c) === esAnh(e))));
                        if (g_.ekleHata) { const c_ = elYap("span", "kts-cip kirmizi kts-ekle-hata", "Denetlenemedi: " + g_.ekleHata); c_.title = g_.ekleHata; (kutu_.querySelector(".kts-hedef-esleme-son") || r5).appendChild(c_); }
                    }
                    /* YÖN ÖNERİSİ (sunucudan; eşleşme ölçümüne dayanır): HEDEF bu adımla alınıyor, eşleşme kolonları öteki tabloda tek
                       satır, bu tabloda yineleniyor: baz tablonun satırlarını öteki tablo belirlemeli. Yalnız KAYDEDİLMİŞ adımda. */
                    const govdeM_ = eksik_ ? "" : JSON.stringify(adimGovde(a));
                    const sIx_ = eksik_ ? -1 : hz_.adimlar.findIndex(s_ => JSON.stringify(adimGovde(adimTaslak(s_))) === govdeM_);
                    const yon_ = sIx_ >= 0 ? hz_.adimlar[sIx_].yon : null;
                    if (yon_) {
                        const ry = satirE("Yön önerisi", "kts-ekle-yon");
                        const yc_ = elYap("span", "kts-cip sari kts-ekle-yon-cip", "Satırları " + yon_.gorunen + " belirlemeli");
                        yc_.title = "Eşleşme ölçümü" + (yon_.kesin ? "" : " (hızlı tarama)") + ": " + kisaAd(t) + " tablosunda eşleşme kolonları dolu " + ftBinlik(yon_.satir) + " satırda " + ftBinlik(yon_.anahtar_sayisi)
                            + " farklı değer var (değerler yineleniyor); " + yon_.gorunen + " tablosunda " + ftBinlik(yon_.oteki_anahtar) + " değerin her biri tek satır";
                        const yb_ = dugme("Satırları " + yon_.gorunen + " Belirlesin", "kts-ekle-yon-uygula", o_ + ":yon", () => {
                            g_.yonMesgul = true; g_.yonMesaj = ""; yenidenCiz();
                            istek("yon_cevir", { tablo: t.ad, sira: sIx_, sessiz: 1 }).then(j => {
                                g_.yonMesgul = false;
                                if (!(j && j.tamam)) { g_.hazirHata = (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi."; g_.hazirHataSonra = sonra; yenidenCiz(); return; }
                                const y = j.yon || {}, p_ = [(y.hedef || []).join(", ") + " artık " + (y.tablo || "") + " tablosunun hedefi"];
                                if (y.oteki_kimlik) p_.push((y.tablo || "") + " tablosunun tekil kimliği: " + y.oteki_kimlik.join(", "));
                                if (y.bu_kimlik) p_.push("bu tablonun tekil kimliği: " + y.bu_kimlik.join(", "));
                                p_.push(y.adim_silindi ? "kolon alma adımı kaldırıldı" : "hedef kolon alma adımından çıkarıldı");
                                if (y.silinen_kosul) p_.push("o kolona bakan " + ftBinlik(y.silinen_kosul) + " filtre koşulu kaldırıldı");
                                g_.yonMesaj = p_.join("; ") + "."; g_.yonMesajSonra = sonra; g_.hazirHata = ""; k.rolImza = ""; k.ornekImza = null; ciz();
                            });
                        }, "Hedef ve (seçili değilse) tekil kimlik rolleri " + yon_.gorunen + " tablosuna taşınır; hedef bu tablonun kolon alma adımından çıkarılır. Bu tablonun satırları Birleştirme'de kimlik başına özetlenip " + yon_.gorunen + " tablosuna eklenir");
                        yb_.disabled = duzMesgul || !!g_.yonMesgul;
                        ry.append(yc_, elYap("span", "kts-ekle-yon-metin", yon_.gorunen + " tablosunda her eşleşme değeri tek satır, " + kisaAd(t) + " tablosunda yineleniyor. Hedef " + yon_.gorunen
                            + " tablosunun kolonu: baz tablonun satırlarını o tablo belirlerse hedef her satıra bir kez yazılır."), yb_);
                    }
                    el.appendChild(kutu_);
                    return;
                }
                if (a.tur === "filtre") {
                    a.kosullar.forEach((c, ci) => kosulSatiri(kutu_, c, (ci + 1) + ". koşul", o_ + "_" + ci, hDegisti, () => { a.kosullar.splice(ci, 1); if (!a.kosullar.length) g_.hazir.splice(i, 1); g_.filtreAcik = {}; hDegisti(); }, bakabilir(i)));
                    const ke_ = elYap("div", "kts-ozet-kaynak kts-filtre-ekle-satir");
                    const kb_ = dugme("Koşul Ekle", "kts-hazir-kosul-ekle", o_ + ":kosulekle", () => { a.kosullar.push(bosKosul()); yenidenCiz(); }, "Bu adıma bir koşul daha ekler (koşulların hepsi birlikte aranır)");
                    kb_.disabled = duzMesgul || kosulSay >= (hSinir.kosul || 20);
                    ke_.appendChild(kb_);
                    kutu_.appendChild(ke_);
                    el.appendChild(kutu_);
                    return;
                }
                const br_ = elYap("div", "kts-ozet-kaynak kts-turet-bas");
                const adK_ = yazi(x.ad, "ör. ISLEM_TURU", (i + 1) + ". adım: yeni kolonun adı", "kts-turet-ad", o_ + ":ad", v => { x.ad = v.trim(); hDegisti(true); });
                adK_.title = "Tabloya eklenecek yeni kolonun adı; tablodaki bir kolonun adı olamaz";
                br_.append(elYap("b", "", "Yeni kolonun adı"), adK_, ara("nasıl hesaplanır"),
                           secim(TUR_, x.tur, "", (i + 1) + ". adım: yeni kolon nasıl hesaplanır", "kts-turet-tur-sec", o_ + ":tur", v => { x.tur = v; g_.filtreAcik = {}; if (v === "kural" && !x.kurallar.length) x.kurallar = [{ etiket: "", kosullar: [bosKosul()] }]; hDegisti(); }));
                const adS_ = String(x.ad).trim();
                if (adS_ && !adGecerli(adS_, i)) { const var_ = adVar(adS_, i);
                    const u_ = elYap("span", "kts-cip sari kts-turet-ad-uyari", var_ ? "Bu ad tabloda var" : "Ad geçersiz"); u_.title = "Harfle başlamalı; yalnız harf, rakam ve alt çizgi; en çok 30 karakter; tablodaki bir kolonun adı olamaz"; br_.appendChild(u_); }
                else if (!adimTam(a, i)) { const u_ = elYap("span", "kts-cip sari kts-turet-eksik", "Eksik"); u_.title = "Yeni kolonun adı ve aşağıdaki alanlar tamamlanınca kaydedilir"; br_.appendChild(u_); }
                kutu_.appendChild(br_);
                if (x.tur === "kural") {
                    x.kurallar.forEach((r_, ri) => {
                        const kr2 = elYap("div", "kts-ozet-kaynak kts-turet-kural");
                        kr2.append(elYap("b", "", (ri + 1) + ". değer"), yazi(r_.etiket, "ör. GIDEN_HAVALE", (i + 1) + ". adım: yeni kolona yazılacak " + (ri + 1) + ". değer", "kts-turet-etiket", o_ + "_" + ri + ":etiket", v => { r_.etiket = v.trim(); hDegisti(true); }),
                                   ara("aşağıdaki koşulların hepsini sağlayan satırlara yazılır"),
                                   dugme("Koşul Ekle", "kts-turet-kosul-ekle", o_ + "_" + ri + ":kosulekle", () => { r_.kosullar.push(bosKosul()); yenidenCiz(); }),
                                   dugme("Değeri Sil", "kts-filtre-sil kts-turet-kural-sil", o_ + "_" + ri + ":sil", () => { x.kurallar.splice(ri, 1); g_.filtreAcik = {}; hDegisti(); }));
                        kutu_.appendChild(kr2);
                        r_.kosullar.forEach((c, ci) => kosulSatiri(kutu_, c, "koşul " + (ci + 1), o_ + "_" + ri + "_" + ci, hDegisti, () => { r_.kosullar.splice(ci, 1); g_.filtreAcik = {}; hDegisti(); }, bakabilir(i)));
                    });
                    const kl_ = elYap("div", "kts-ozet-kaynak kts-turet-kalan");
                    kl_.append(elYap("b", "", "Kalan satırlar"), yazi(x.diger, "DIGER", (i + 1) + ". adım: hiçbir değerin koşulunu sağlamayan satırlara yazılacak değer", "kts-turet-diger", o_ + ":diger", v => { x.diger = v; hDegisti(true); }),
                               ara("hiçbir değerin koşulunu sağlamayan satırlara yazılır"));
                    kutu_.appendChild(kl_);
                    const ke_ = elYap("div", "kts-ozet-kaynak kts-filtre-ekle-satir");
                    const kb2 = dugme("Değer Ekle", "kts-turet-kural-ekle", o_ + ":kuralekle", () => { x.kurallar.push({ etiket: "", kosullar: [bosKosul()] }); yenidenCiz(); });
                    kb2.disabled = duzMesgul || x.kurallar.length >= (hSinir.kural || 30);
                    ke_.appendChild(kb2);
                    kutu_.appendChild(ke_);
                } else {
                    /* tek satırlık türler: bakılan kolon(lar) ve türün alanı; listeler «;» ile ayrılır */
                    const ar_ = elYap("div", "kts-ozet-kaynak kts-turet-kalan kts-turet-alan");
                    const kolS = (aile_, alan_, bas_) => secim(kolAile(i, aile_), x[alan_], "Kolon seçin", (i + 1) + ". adım: " + bas_, "kts-turet-" + (alan_ === "kolon" ? "kaynak" : "kaynak2"), o_ + ":" + alan_, v => { x[alan_] = v; hDegisti(); });
                    const liste = (alan_, yer_, bas_) => yazi(x[alan_], yer_, (i + 1) + ". adım: " + bas_, "kts-turet-liste kts-turet-" + alan_, o_ + ":" + alan_, v => { x[alan_] = v; hDegisti(true); });
                    if (x.tur === "tarih_parca") ar_.append(elYap("b", "", "Tarih kolonu"), kolS("tarih", "kolon", "tarih kolonu"), ara("alınacak parça"),
                        secim(PARCA_, x.parca, "Parça seçin", (i + 1) + ". adım: tarihin parçası", "kts-turet-parca", o_ + ":parca", v => { x.parca = v; hDegisti(); }));
                    else if (x.tur === "gun_farki") ar_.append(elYap("b", "", "Sonraki tarih"), kolS("tarih", "kolon", "sonraki tarih"), ara("eksi önceki tarih"), kolS("tarih", "kolon2", "önceki tarih"), ara("gün olarak yazılır"));
                    else if (x.tur === "aralik") ar_.append(elYap("b", "", "Sayı kolonu"), kolS("sayi", "kolon", "sayı kolonu"), ara("sınırlar"), liste("sinirlar", "ör. 100; 1000; 10000", "sınırlar (noktalı virgülle)"), ara("alt uç dahil, üst uç hariç"));
                    else if (x.tur === "seyrek") ar_.append(elYap("b", "", "Kolon"), kolS("", "kolon", "kolon"), ara("kalacak değerler"), liste("tut", "ör. HVL; EFT", "kalacak değerler (noktalı virgülle)"), ara("ötekilere yazılır"),
                        yazi(x.diger, "DIGER", (i + 1) + ". adım: öteki değerlere yazılacak değer", "kts-turet-diger", o_ + ":diger", v => { x.diger = v; hDegisti(true); }));
                    else ar_.append(elYap("b", "", "Kolon"), kolS("", "kolon", "kolon"), ara("boş sayılacak değerler"), liste("degerler", "ör. -999", "boş sayılacak değerler (noktalı virgülle)"));
                    kutu_.appendChild(ar_);
                    /* kaydedilmiş tanımın sunucunun (kodun) yazdığı okunur hali: girilenle sonucun aynı olduğu görülür */
                    const tn_m = adimTam(a, i) && (sd_.turet_metin || {})[adS_];
                    if (tn_m) { const tn_ = elYap("div", "kts-ozet-kaynak kts-turet-kalan kts-turet-tanim"); tn_.append(elYap("b", "", "Ne yazılır"), elYap("span", "kts-turet-tanim-metin", tn_m)); kutu_.appendChild(tn_); }
                }
                el.appendChild(kutu_);
            });
            if (buBolum.length) {
                const te_ = elYap("div", "kts-ozet-kaynak kts-filtre-ekle-satir kts-hazir-ekle-satir");
                if (kolonOlur) te_.append(kolonEkle, almaEkle);
                te_.appendChild(filtreEkle);
                el.appendChild(te_);
            }
            /* ADIMLARI UYGULA: hazırlık adımları (ve kolon seçimi) uygulanmış tablo HEMEN yeni veri seti olarak yazılır (4.4'teki «Sade
               Veri Seti» ile AYNI iş ve aynı veri seti); bitince tablo sayfaya ayrı sekme olarak gelir, sonraki adımlar onunla yürür.
               Kaynak tablo silinmez, kenara alınır (geri getirilebilir). Eksik ya da kaydedilmemiş adım varken kapalıdır; nedeni
               yanında yazar. Satır TEK yerde durur: 03'te adım varsa orada, yoksa 05'te. */
            if (buBolum.length && sd_.olur && (!sonra || !onceSay())) {
                const ss_ = sd_.son, guncel_ = !!ss_ && sd_.guncel !== false, eksikSira = g_.hazir.findIndex((a, i) => !adimTam(a, i));
                const eksikA = eksikSira >= 0 ? g_.hazir[eksikSira] : null;
                const neden = eksikA ? (eksikSira + 1) + ". adım eksik" + (eksikA.tur === "ekle" && ekleEksik(eksikA, eksikSira) ? ": " + ekleEksik(eksikA, eksikSira) : "") + "; tamamlanınca kaydedilir"
                    : g_.hazirHata ? "Adımlar kaydedilemedi" : sdMesgul ? "" : mesgulOv ? "Örneklem işi sürüyor; bitince uygulayın" : guncel_ ? "" : "";
                /* YAZILACAK VERİ SETİNİN ADI: boş bırakılırsa varsayılan (<TABLO>_SADE). Kutudan çıkınca / Enter ile kaydedilir. Var
                   olan bir veri setinin ya da sayfadaki bir tablonun adı kabul edilmez (sunucu denetler; üzerine yazılmaz). */
                const ar_ = elYap("div", "kts-ozet-kaynak kts-hazir-uygula-adsatir");
                ar_.appendChild(elYap("b", "", "Veri setinin adı"));
                const ag_ = yazi(g_.sadeAdTaslak !== undefined ? g_.sadeAdTaslak : (sd_.ad_ozel ? sd_.ad : ""), sd_.ad_varsayilan || sd_.ad, "Yazılacak veri setinin adı", "kts-hazir-uygula-ad", od_ + ":sadead", v => {
                    const ad_ = v.trim();
                    g_.sadeAdHata = ""; g_.sadeAdTaslak = ad_;
                    istek("sade_ad_kaydet", { tablo: t.ad, ad: ad_, sessiz: 1 }).then(j => {
                        if (j && j.tamam) { g_.sadeAdTaslak = undefined; g_.sadeAdHata = ""; } else g_.sadeAdHata = hataMetni(j);
                        /* (cevapla gelen YENİ tablo kaydıyla çizilir: bu işlevin elindeki `t` isteğin öncesine aittir) */
                        k.ornekImza = null; ornekCiz(veri.tablolar.find(x => x.ad === t.ad) || t, k);
                    });
                });
                ag_.maxLength = 64;
                ag_.title = "Boş bırakırsanız «" + (sd_.ad_varsayilan || sd_.ad) + "» adıyla yazılır. Harfle başlamalı; yalnız harf (Türkçe karakter olmadan), rakam ve alt çizgi. Var olan bir veri setinin adı verilemez";
                ar_.appendChild(ag_);
                if (g_.sadeAdHata) ar_.appendChild(elYap("span", "kts-cip kirmizi kts-hazir-uygula-ad-hata", g_.sadeAdHata));
                else ar_.appendChild(elYap("span", "kts-cip " + (sd_.ad_ozel ? "mavi" : "gri") + " kts-hazir-uygula-ad-durum", sd_.ad_ozel ? "Sizin verdiğiniz ad" : "Varsayılan ad"));
                el.appendChild(ar_);
                const ur_ = elYap("div", "kts-ozet-kaynak kts-hazir-uygula");
                ur_.appendChild(elYap("b", "", "Uygulama"));
                const ub_ = elYap("button", "dg-toplu-btn kts-hazir-uygula-btn", ss_ ? "Adımları Yeniden Uygula" : "Adımları Uygula");
                ub_.type = "button";
                ub_.disabled = !!neden || sdMesgul || guncel_;
                ub_.title = neden ? neden : guncel_ ? "Adımlar bu haliyle uygulandı; adımları değiştirirseniz yeniden uygulayabilirsiniz"
                    : "Hazırlık adımları (" + bolumNo(t, 3) + ", " + bolumNo(t, 5) + ") ve kolon seçimi (" + bolumNo(t, 2) + ") şimdi uygulanır: tablo baştan sona okunur, süzülmüş hali «" + sd_.ad
                      + "» adıyla yeni veri seti olarak yazılır (Dataiku işi; çok büyük tabloda uzun sürer). Yeni tablo sayfaya ayrı sekme olarak gelir; bu tablo silinmez, kenara alınır";
                ub_.onclick = () => { ub_.disabled = true; istek("sade_olustur", { tablo: t.ad }); };
                ur_.appendChild(ub_);
                if (neden) ur_.appendChild(elYap("span", "kts-cip sari kts-hazir-uygula-neden", neden));
                else if (sdMesgul) ur_.appendChild(elYap("span", "kts-cip mavi kts-hazir-uygula-durum", "Uygulanıyor"));
                else if (!ss_) ur_.appendChild(elYap("span", "kts-cip gri kts-hazir-uygula-durum", "Henüz uygulanmadı"));
                else {
                    if (guncel_) ur_.appendChild(elYap("span", "kts-cip yesil kts-hazir-uygula-durum", "Uygulandı: " + ss_.ad));
                    else {
                        const adD_ = ss_.ad !== sd_.ad;
                        const dc_ = elYap("span", "kts-cip sari kts-hazir-uygula-durum", adD_ ? "Veri setinin adı değişti: yeniden uygulayın" : "Adımlar değişti: yeniden uygulayın");
                        dc_.title = adD_ ? "Önceki uygulama «" + ss_.ad + "» adıyla yazıldı; şimdi «" + sd_.ad + "» adıyla yazılacak (önceki veri seti silinmez)" : "«" + ss_.ad + "» önceki adımlarla yazıldı; şimdiki adımlar farklı";
                        ur_.appendChild(dc_);
                    }
                    ur_.appendChild(elYap("span", "kts-cip gri kts-hazir-uygula-satir", ftBinlik(ss_.satir) + " satır kaldı"));
                    if (t.ozet && t.ozet.tam && t.ozet.satir && !t.ozet.filtre_metin) ur_.appendChild(elYap("span", "kts-cip gri kts-hazir-uygula-pay", "Tablonun " + ftOran(ss_.satir / t.ozet.satir) + " kadarı"));
                }
                if (ss_ && !sdMesgul) {
                    const var_ = veri.tablolar.some(x => x.ad === ss_.ad);
                    const gb_ = elYap("button", "dg-toplu-btn kts-hazir-uygula-git", "Süzülmüş Tabloyla Devam Et");
                    gb_.type = "button"; gb_.disabled = !var_;
                    gb_.title = var_ ? "«" + ss_.ad + "» sekmesi açılır; rolleri ve sonraki adımları o tabloda sürdürürsünüz. Bu tablo kenarda durur; «Geri Getir» ile dönebilirsiniz"
                        : "«" + ss_.ad + "» sayfada yok; yukarıdaki «Tabloyu Ekle» ile ekleyin";
                    gb_.onclick = () => sekmeSec(ss_.ad);
                    ur_.appendChild(gb_);
                }
                el.appendChild(ur_);
                if (sdMesgul) el.appendChild(isSatiri("kts-hazir-uygula-is", "Adımlar uygulanıyor: «" + sd_.ad + "» yazılıyor. Geçen süre " + sureYaz(sdIs.sure) + ".", t.ad, "sade", sdIs));
                else if (sdIs.durum === "iptal") el.appendChild(iptalNotu("kts-hazir-uygula-iptal"));
                else if (sdIs.durum === "hata") el.appendChild(iskBulgu("", "Adımlar uygulanamadı", sdIs.hata || ""));
            }
            el.classList.toggle("kts-bolum-kapali", el.children.length === 1);     /* (yalnız başlık: kapalı görünüm) */
            };
            bolumCiz(k.hazirBolum, false);
            bolumCiz(k.hazirSonraBolum, true);
            /* 04'ten açılan adım: ekrana getirilir, ad kutusu odaklanır */
            if (g_.rolAdimOdak) {
                const i_ = g_.hazir.findIndex(a => a.rol === g_.rolAdimOdak);
                g_.rolAdimOdak = null;
                const kutu_ = i_ >= 0 ? Array.from(k.hazirSonraBolum.querySelectorAll(".kts-hazir-adim")).find(e => e.dataset.sira === String(i_)) : null;
                if (kutu_) setTimeout(() => { kutu_.scrollIntoView({ block: "center", behavior: "smooth" }); const y_ = kutu_.querySelector(".kts-turet-ad"); if (y_) y_.focus({ preventScroll: true }); }, 60);
            }
        }
        /* ---------------- 09 KİMLİK İÇİ PROFİL (fe_agent/kimlik_profil.py) ----------------
           «Tabloyu tekil kimlik başına tek satıra indirmek için hangi kolonlar özetlenmeli?» sorusunun ÖLÇÜMÜ: seçilen tekil
           kimlik için her kolon kimlik içinde sabit mi, değişiyor mu; kimlik başına kaç satır var. Sayılar ve «Özetleme»
           sütunu sunucudan (kodla; dil modeli değil). Kaynak: kimlik bazlı örneklem > hızlı tarama > tablonun tamamı. */
        if (sd_.olur && k.profilBolum) {
            const el = k.profilBolum, pf_ = t.profil || {}, pIs = pf_.is || {}, ps_ = pf_.son, pMesgul = pIs.durum === "calisiyor";
            el.textContent = "";
            const bas = bolumBas(bolumNo(t, 9), "Kimlik İçi Profil");
            bas.appendChild(elYap("span", "kts-ozet-bilgi", "Seçtiğiniz tekil kimlik için hangi kolonlar kimlik içinde sabit, hangileri değişiyor. Değişen kolonlar, tablo kimlik başına tek satıra inerken özetlenmesi gerekenlerdir."));
            const kimlikVar = (pf_.kimlik || []).length > 0;
            const pb_ = elYap("button", "dg-toplu-btn kts-profil-btn", ps_ ? "Yeniden Hesapla" : "Profili Hesapla"); pb_.type = "button";
            pb_.disabled = pMesgul || !kimlikVar || is_.durum === "calisiyor";
            pb_.title = !kimlikVar ? "Önce tekil kimlik kolonunu seçin (" + bolumNo(t, 4) + ")" : "Kaynak: " + (pf_.kaynak_adi || "") + (pf_.kaynak === "tam" ? " (tablo baştan sona okunur)" : "");
            pb_.onclick = () => { pb_.disabled = true; istek("profil", { tablo: t.ad }); };
            bas.appendChild(pb_);
            if (pf_.kaynak && pf_.kaynak !== "tam") {
                const pt_ = elYap("button", "dg-toplu-btn kts-profil-tam", "Tablonun Tamamında Hesapla"); pt_.type = "button"; pt_.disabled = pb_.disabled;
                pt_.title = "Tablo baştan sona okunur; çok büyük tabloda saatler sürebilir";
                pt_.onclick = () => { pt_.disabled = true; istek("profil", { tablo: t.ad, tam: 1 }); };
                bas.appendChild(pt_);
            }
            el.appendChild(bas);
            if (pMesgul) el.appendChild(isSatiri("kts-profil-is", "Kimlik içi profil hesaplanıyor" + (pIs.asama && pIs.asama !== "iptal ediliyor" ? " (" + pIs.asama + ")" : "") + ". Geçen süre " + sureYaz(pIs.sure) + ".", t.ad, "profil", pIs));
            else if (pIs.durum === "iptal") el.appendChild(iptalNotu("kts-profil-iptal"));
            else if (pIs.durum === "hata") el.appendChild(iskBulgu("", "Kimlik içi profil hesaplanamadı", pIs.hata || ""));
            const kr_ = elYap("div", "kts-ozet-kaynak kts-profil-kimlik");
            kr_.appendChild(elYap("b", "", "Tekil kimlik"));
            if (kimlikVar) pf_.kimlik.forEach(c => kr_.appendChild(elYap("span", "kts-cip mavi", c)));
            else kr_.appendChild(elYap("span", "kts-cip sari", "Seçilmedi"));
            if (!ps_) kr_.appendChild(elYap("span", "kts-cip gri kts-profil-yok", "Henüz hesaplanmadı"));
            el.appendChild(kr_);
            if (ps_) {
                const sn_ = elYap("div", "kts-ozet-kaynak kts-profil-son");
                sn_.append(elYap("b", "", "Ölçüm"), elYap("span", "kts-cip mavi", "Kaynak: " + ps_.kaynak_adi), elYap("span", "kts-cip gri", tarihSaat(ps_.zaman)));
                if (ps_.sure) sn_.appendChild(elYap("span", "kts-cip gri", sureYaz(ps_.sure)));
                if (!ps_.kesin) { const c_ = elYap("span", "kts-cip sari kts-profil-enaz", "En az değerler"); c_.title = "Hızlı tarama tablonun bir bölümünü okur: bir kimliğin bütün satırları okunmamış olabilir. Değişen kimlik payları ve kimlik başına satır gerçekte daha yüksek olabilir; «sabit» görünen kolon tablonun tamamında değişiyor olabilir"; sn_.appendChild(c_); }
                if (ps_.filtre_metin) { const c_ = elYap("span", "kts-cip mavi", "Ön filtre: " + ps_.filtre_metin); c_.title = ps_.filtre_metin; sn_.appendChild(c_); }
                if (ps_.guncel === false) sn_.appendChild(elYap("span", "kts-cip sari kts-profil-eski", "Tekil kimlik ya da ön filtre değişti: yeniden hesaplayın"));
                el.appendChild(sn_);
                const st_ = elYap("div", "kts-ozet-kaynak kts-profil-satir");
                st_.append(elYap("b", "", "Kimlik başına satır"), elYap("span", "kts-cip gri", ftBinlik(ps_.kimlik_sayisi) + " kimlik"), elYap("span", "kts-cip gri", ftBinlik(ps_.satir) + " satır"),
                           elYap("span", "kts-cip gri", "Ortalama " + ozetSayi(ps_.satir_ortalama)), elYap("span", "kts-cip gri", "Medyan " + ftBinlik(ps_.satir_medyan)),
                           elYap("span", "kts-cip gri", "%95: " + ftBinlik(ps_.satir_p95)), elYap("span", "kts-cip gri", "En çok " + ftBinlik(ps_.satir_en_cok)));
                st_.appendChild(ps_.tekil ? elYap("span", "kts-cip yesil kts-profil-tekil", "Her kimliğin tek satırı var")
                                          : elYap("span", "kts-cip sari kts-profil-tekil", "Kimliklerin " + ftOran(ps_.cok_satirli_pay) + " kadarının birden çok satırı var"));
                el.appendChild(st_);
                const ab_ = elYap("div", "kts-alt-bas kts-profil-bas");
                ab_.append(elYap("b", "", "Kolonlar"), elYap("span", "kts-ozet-bilgi", ftBinlik(ps_.sabit) + " kolon kimlik içinde sabit, " + ftBinlik(ps_.degisen) + " kolon değişiyor."));
                const sar_ = elYap("div", "kts-isk-sar"), tb_ = elYap("table", "dg-tablo kts-profil-tablo"), hr_ = elYap("tr"), gv_ = elYap("tbody"), thd_ = elYap("thead");
                ["Kolon", "Tip", "Kimlik İçinde", "Değiştiği Kimlikler", "Özetleme"].forEach(b_ => hr_.appendChild(elYap("th", "", b_)));
                const RENK_ = { anahtar: "mavi", sabit: "yesil", degisen: "sari", olculmedi: "gri" };
                (ps_.kolonlar || []).forEach(x_ => {
                    const tr2 = elYap("tr"), tdS = elYap("td", "");
                    tdS.appendChild(elYap("span", "kts-cip " + (RENK_[x_.sinif] || "gri"), x_.sinif_adi));
                    tr2.append(elYap("td", "gl-dg-kolon", x_.ad), elYap("td", "", x_.tur || "Yok"), tdS,
                               elYap("td", "", x_.sinif === "degisen" ? ftOran(x_.pay) + " (" + ftBinlik(x_.degisen) + " kimlik)" : "Yok"), elYap("td", "kts-profil-aile", x_.aile_adi));
                    gv_.appendChild(tr2);
                });
                thd_.appendChild(hr_); tb_.append(thd_, gv_); sar_.appendChild(tb_);
                el.append(ab_, sar_);
            }
        }
        /* ---------------- 12 SADE VERİ SETİ ---------------- */
        if (sd_.olur) {
            const el = k.sadeBolum;
            el.textContent = "";
            const ozY_ = (sd_.ozetleme || {}).yururlukte;
            const bas = bolumBas(bolumNo(t, 12), "Sade Veri Seti");
            bas.appendChild(elYap("span", "kts-ozet-bilgi", "Kolon seçimi (" + bolumNo(t, 2) + ") ve hazırlık adımları (" + bolumNo(t, 3) + ", " + bolumNo(t, 5) + ") uygulanmış tablo «" + sd_.ad + "» adıyla yazılır (örnekleme yok: bütün satırlar)" + (ozY_ ? "; özetleme (" + bolumNo(t, 11) + ") yürürlükte: her satırı bir " + ozY_.anahtar.join(" + ") : "") + ". Oluşunca sayfaya ayrı tablo olarak eklenir; sonraki adımlar onunla yürür."));
            const sb_ = elYap("button", "dg-toplu-btn kts-sade-btn", sd_.son ? "Sade Tabloyu Yeniden Oluştur" : "Sade Tabloyu Oluştur");
            sb_.type = "button";
            sb_.disabled = sdMesgul || mesgulOv || is_.durum === "calisiyor" || !sd_.tanim_var;
            sb_.title = !sd_.tanim_var ? "Önce bir kolon seçimi (" + bolumNo(t, 2) + "), hazırlık adımı (" + bolumNo(t, 3) + ", " + bolumNo(t, 5) + "), başka tablodan hedef (" + bolumNo(t, 4) + ") ya da özetleme (" + bolumNo(t, 11) + ") tanımlayın (" + noDe(t, 10) + "ki öneriyi de uygulayabilirsiniz): hiçbiri yokken sade tablo kaynak tablonun kopyası olur"
                : "Kaynak tablo baştan sona okunur ve «" + sd_.ad + "» veri seti yazılır (Dataiku işi; çok büyük tabloda saatler sürebilir)";
            sb_.onclick = () => { sb_.disabled = true; istek("sade_olustur", { tablo: t.ad }); };
            bas.appendChild(sb_);
            el.appendChild(bas);
            if (sdMesgul) el.appendChild(isSatiri("kts-sade-is", "Sade tablo «" + sd_.ad + "» oluşturuluyor. Geçen süre " + sureYaz(sdIs.sure) + ".", t.ad, "sade", sdIs));
            else if (sdIs.durum === "iptal") el.appendChild(iptalNotu("kts-sade-iptal"));
            else if (sdIs.durum === "hata") el.appendChild(iskBulgu("", "Sade tablo oluşturulamadı", sdIs.hata || ""));
            /* TEKRAR EDEN SATIRLAR: bütün kolonları aynı olan satırların teki mi kalsın (seçim hemen kaydedilir; çok büyük tabloda pahalı) */
            const tk_ = elYap("div", "kts-ozet-kaynak kts-sade-tekrar");
            tk_.appendChild(elYap("b", "", "Tekrar eden satırlar"));
            const tg_ = elYap("div", "gl-cipler kts-sade-tekrar-cipler"); tg_.setAttribute("role", "group"); tg_.setAttribute("aria-label", "Tekrar eden satırlar");
            [[false, "Kalsın"], [true, "Atılsın"]].forEach(sc_ => {
                const b_ = elYap("button", "gl-cip gl-cip-tik" + (!!sd_.tekrar === sc_[0] ? " secili" : ""), sc_[1]);
                b_.type = "button"; b_.disabled = duzMesgul; b_.setAttribute("aria-pressed", !!sd_.tekrar === sc_[0] ? "true" : "false");
                b_.title = sc_[0] ? "Bütün kolonları aynı olan satırların yalnız biri kalır (çok büyük tabloda pahalı bir işlemdir)" : "Satırlar olduğu gibi kalır";
                b_.onclick = () => { if (!!sd_.tekrar !== sc_[0]) istek("sade_tekrar_kaydet", { tablo: t.ad, tekrar: sc_[0] ? 1 : 0 }); };
                tg_.appendChild(b_);
            });
            tk_.appendChild(tg_);
            el.appendChild(tk_);
            const ss_ = sd_.son, sr_ = elYap("div", "kts-ozet-kaynak kts-sade-son");
            sr_.appendChild(elYap("b", "", "Veri seti"));
            if (!ss_) sr_.appendChild(elYap("span", "kts-cip gri", "Henüz oluşturulmadı"));
            else {
                sr_.append(elYap("span", "kts-cip yesil", ss_.ad), elYap("span", "kts-cip gri", ftBinlik(ss_.satir) + " satır"));
                if (t.ozet && t.ozet.tam && t.ozet.satir && !t.ozet.filtre_metin) sr_.appendChild(elYap("span", "kts-cip gri", "Tablonun " + ftOran(ss_.satir / t.ozet.satir) + " kadarı"));
                sr_.append(elYap("span", "kts-cip gri", ftBinlik(ss_.kolon) + " kolon"), elYap("span", "kts-cip gri", tarihSaat(ss_.zaman)));
                if ((ss_.filtre || []).length) { const fc_ = elYap("span", "kts-cip mavi kts-sade-filtre-cip", "Ön filtre: " + ss_.filtre_metin); fc_.title = ss_.filtre_metin; sr_.appendChild(fc_); }
                /* KİMLİK BAŞINA ÖZETLENDİYSE SON DENETİM (sayılar işten): yazılan tabloda anahtarın farklı birleşim sayısı = satır sayısı mı */
                if (ss_.hedef_ek) { const hc_ = elYap("span", "kts-cip mavi kts-sade-hedef-cip", "Hedef: " + ss_.hedef_ek.ad + " (" + (ss_.hedef_ek.tablo || "").split(".").pop() + " tablosundan)"); hc_.title = "Eşleşme: " + (ss_.hedef_ek.anahtar || []).map(c => c[0] === c[1] ? c[0] : c[0] + " = " + c[1]).join(", ") + " (left join)"; sr_.appendChild(hc_); }
                if (ss_.ozet) {
                    const kim_ = (ss_.ozet_kimlik || []).join(" + "), tek_ = ss_.tekil;
                    const oc_ = elYap("span", "kts-cip kts-sade-tekil " + (tek_ === null || tek_ === undefined ? "gri" : tek_ === ss_.satir ? "yesil" : "sari"),
                        tek_ === null || tek_ === undefined ? kim_ + " başına özetlendi" : tek_ === ss_.satir ? kim_ + " başına tek satır" : kim_ + " başına tek satır değil: " + ftBinlik(tek_) + " farklı kimlik");
                    oc_.title = tek_ === null || tek_ === undefined ? "Tekillik ölçülemedi" : tek_ === ss_.satir ? "Yazılan tabloda her " + kim_ + " tam bir satır (" + ftBinlik(tek_) + " kimlik, " + ftBinlik(ss_.satir) + " satır)"
                        : "Yazılan tabloda " + ftBinlik(ss_.satir) + " satır ama " + ftBinlik(tek_) + " farklı kimlik var: anahtarda kimlik dışında, kimlik içinde değişen bir kolon var";
                    sr_.appendChild(oc_);
                }
                if (sd_.guncel === false) { const gc_ = elYap("span", "kts-cip sari kts-sade-eski", "Ayarlar değişti: yeniden oluşturun"); gc_.title = "Bu veri seti önceki filtre / türetme / kolon seçimiyle kuruldu; şimdiki ayarlar farklı"; sr_.appendChild(gc_); }
                if (ss_.ekleme_hata) { const hc_ = elYap("span", "kts-cip sari kts-sade-ekleme", "Sayfaya eklenemedi"); hc_.title = "Veri seti yazıldı ama sayfaya tablo olarak eklenemedi: " + ss_.ekleme_hata + ". Yukarıdaki «Tabloyu Ekle» ile ekleyebilirsiniz"; sr_.appendChild(hc_); }
            }
            el.appendChild(sr_);
            /* BAŞKA TABLODAN EKLENEN HEDEFİN DEĞERLERİ (sayılar işten): her değerin satır sayısı ve payı; eşleşmeyen (boş) satırlar sarı */
            if (ss_ && ss_.hedef_ek && (ss_.hedef_sayim || []).length) {
                const hr_ = elYap("div", "kts-ozet-kaynak kts-sade-hedef");
                hr_.appendChild(elYap("b", "", "Eklenen hedef"));
                ss_.hedef_sayim.forEach(x_ => {
                    const bos_ = x_[0] === null;
                    const c_ = elYap("span", "kts-cip " + (bos_ ? "sari" : "gri"), (bos_ ? "Eşleşmeyen" : ss_.hedef_ek.ad + " = " + x_[0]) + ": " + ftBinlik(x_[1]) + " satır" + (ss_.satir ? " (" + ftOran(x_[1] / ss_.satir) + ")" : ""));
                    if (bos_) c_.title = "Bu satırların eşleşme kolonları öteki tabloda bulunamadı (ya da boş): hedefi boş kaldı";
                    hr_.appendChild(c_);
                });
                el.appendChild(hr_);
            }
            /* TÜRETİLEN KOLONLARIN DEĞERLERİ: yazılan veri setinde her etiketin satır sayısı ve payı (sayılar işten) */
            const sayim_ = ss_ && ss_.turet_sayim ? Object.keys(ss_.turet_sayim).filter(a_ => (ss_.turet_sayim[a_] || []).length) : [];
            if (sayim_.length) {
                const ab_ = elYap("div", "kts-alt-bas kts-sade-sayim-bas");
                ab_.append(elYap("b", "", "Türetilen Kolonların Değerleri"), elYap("span", "kts-ozet-bilgi", "Yazılan veri setinde her değerin satır sayısı ve payı."));
                const sar_ = elYap("div", "kts-isk-sar"), tb_ = elYap("table", "dg-tablo kts-sade-sayim-tablo"), hr_ = elYap("tr"), gv_ = elYap("tbody"), thd_ = elYap("thead");
                ["Yeni Kolon", "Değer", "Satır", "Pay"].forEach(b_ => hr_.appendChild(elYap("th", "", b_)));
                sayim_.forEach(a_ => ss_.turet_sayim[a_].forEach(x_ => {
                    const tr2 = elYap("tr");
                    tr2.append(elYap("td", "gl-dg-kolon", a_), elYap("td", "", String(x_[0])), elYap("td", "", ftBinlik(x_[1])), elYap("td", "", ss_.satir ? ftOran(x_[1] / ss_.satir) : "Yok"));
                    gv_.appendChild(tr2);
                }));
                thd_.appendChild(hr_); tb_.append(thd_, gv_); sar_.appendChild(tb_);
                el.append(ab_, sar_);
            }
        }
        /* ================= 5 · ÖRNEKLEM: 11 STRATEJİ -> 12 VERİ SETİ -> 13 ÖRNEKLEMİN KOLON ÖZETİ ================= */
        {
            const el = k.stratejiBolum;
            el.textContent = "";
            const sb = bolumBas(no_.s, "Strateji");
            sb.appendChild(elYap("span", "kts-ozet-bilgi", "Örneklemin nasıl seçileceği. Doğru yöntem tablodan tabloya değişir; kimlik ve hedef yukarıda (" + bolumNo(t, 4) + ") seçilir."));
            el.appendChild(sb);
            /* KİMLİK BAZLI ÖRNEKLEMİN KARŞI TARAF KOLONLARI (İSTEĞE BAĞLI): tabloda ikinci bir tarafın kimliği (alıcı / gönderen)
               varsa seçilir; seçilen kimliklerin işlemlerinde geçen her karşı tarafın tablodaki bütün satırları da örnekleme girer.
               Tek kimlikli tabloda seçilmez: «Yok» yazar, örneklem yalnız seçilen kimliklerin satırlarından oluşur. */
            /* ÖRNEKLEM STRATEJİSİ: doğru örneklem tablodan tabloya değişir; örneklem oluşturulmadan ÖNCE sorulur. Seçenekler sunucudan;
               seçim çiple yapılır ve hemen kaydedilir (tabloyla saklanır). Yönteme göre alt seçimler: büyüklük, hedef dengesi, taraflar. */
            if (ov_.olur) {
                const st_ = ov_.strateji || {}, mesgulOv = ovIs.durum === "calisiyor";
                const stKaydet = (satir_, g_) => { satir_.querySelectorAll("button").forEach(e => { e.disabled = true; }); istek("ornek_strateji_kaydet", { tablo: t.ad, strateji: g_ }); };
                const cipSatiri = (sinif, baslik, secenekler, secili, kaydet) => {
                    const r_ = elYap("div", "kts-ozet-kaynak kts-ornek-strateji " + sinif);
                    r_.setAttribute("role", "group"); r_.setAttribute("aria-label", baslik);
                    r_.appendChild(elYap("b", "", baslik));
                    secenekler.forEach(o_ => {
                        const c_ = elYap("button", "gl-cip gl-cip-tik" + (o_.deger === secili ? " secili" : ""), o_.ad);
                        c_.type = "button"; c_.disabled = mesgulOv || o_.kapali; c_.title = o_.ipucu || ""; c_.setAttribute("aria-pressed", o_.deger === secili ? "true" : "false");
                        c_.onclick = () => { if (o_.deger !== secili) kaydet(r_, o_.deger); };
                        r_.appendChild(c_);
                    });
                    return r_;
                };
                const ry_ = cipSatiri("kts-ornek-yontem", "Yöntem", (ov_.yontemler || []).map(y => ({ deger: y.kod, ad: y.ad, kapali: !y.olur, ipucu: y.olur ? y.aciklama : y.neden + ". " + y.aciklama })), st_.yontem || "",
                    (r_, v) => stKaydet(r_, { yontem: v }));
                if (!st_.yontem) { const sc_ = elYap("span", "kts-cip sari kts-ornek-sor", "Yöntem seçin"); sc_.title = "Doğru örneklem tablodan tabloya değişir; yöntem seçilmeden örneklem veri seti oluşturulmaz"; ry_.appendChild(sc_); }
                el.appendChild(ry_);
                if (st_.yontem === "kimlik" || st_.yontem === "satir") el.appendChild(cipSatiri("kts-ornek-buyukluk", "Büyüklük",
                    (st_.yontem === "kimlik" ? [{ deger: ov_.az_hepsi, ad: "Az olan sınıfın tamamı", ipucu: "Büyüklüğü satır hedefi değil az olan sınıf belirler: hedefte az olan sınıfın BÜTÜN kimlikleri alınır, öteki sınıftan hedef dengesindeki yüzdeyi tutturacak kadar doldurulur" }] : [])
                    .concat((ov_.buyuklukler || []).map(n_ => ({ deger: n_, ad: "Yaklaşık " + ftBinlik(n_ / 1000000) + " milyon satır", ipucu: st_.yontem === "kimlik" ? "Seçilen kimliklerin satırları için yaklaşık hedef" + ((ov_.taraflar || []).length ? "; karşı tarafların satırları buna eklenir" : "") : "Yaklaşık satır sayısı" }))),
                    st_.hedef_satir, (r_, v) => stKaydet(r_, { hedef_satir: v })));
                if (st_.yontem === "kimlik") {
                    /* HEDEF DENGESİ: hazır seçenekler yüzde olarak (sunucudan); kullanıcı %0 – %100 arasında KENDİ değerini de yazar
                       (kutu hep güncel değeri gösterir; hazır seçeneklerden biriyse çipi de seçilidir). */
                    const dengeIpucu = "Hedefte az olan sınıfın (0 ya da 1) örneklemdeki kimlikler içindeki EN AZ payı. Tablodaki payı zaten bu kadarsa sınıflar doğal oranıyla kalır";
                    const rd_ = cipSatiri("kts-ornek-denge", "Hedef dengesi", (ov_.az_paylar || []).map(a_ => ({ deger: a_[0], ad: a_[1], ipucu: a_[0] ? dengeIpucu : "Sınıflar doğal oranıyla kalır" })),
                        st_.az_pay, (r_, v) => stKaydet(r_, { az_pay: v }));
                    const yk_ = document.createElement("input"), yuzde_ = Math.round(Number(st_.az_pay || 0) * 10000) / 100;
                    yk_.type = "number"; yk_.className = "ft-esik-kutu bf-sayi bf-yuzde-kutu kts-ornek-denge-kutu";
                    yk_.min = "0"; yk_.max = "100"; yk_.step = "any"; yk_.value = String(yuzde_); yk_.disabled = mesgulOv;
                    if (!(ov_.az_paylar || []).some(a_ => a_[0] === st_.az_pay)) yk_.classList.add("secili");
                    yk_.setAttribute("aria-label", "Hedef dengesi yüzdesi (0 – 100)"); yk_.title = dengeIpucu + ". %0: dengeleme yok; %100: yalnız az olan sınıfın kimlikleri";
                    yk_.onchange = () => {
                        const v_ = yk_.value.trim() === "" ? NaN : Number(yk_.value), eski_ = rd_.querySelector(".kts-ornek-denge-hata");
                        if (eski_) eski_.remove();
                        if (!(v_ >= 0 && v_ <= 100)) { rd_.insertBefore(elYap("span", "kts-cip sari kts-ornek-denge-hata", "0 ile 100 arasında yazın"), rd_.querySelector(".kts-ornek-hedef")); return; }
                        if (Math.round(v_ * 100) / 100 !== yuzde_) stKaydet(rd_, { az_pay: Math.round(v_ * 100) / 10000 });
                    };
                    rd_.append(yk_, elYap("span", "bf-yuzde-im", "%"));
                    const hc_ = elYap("span", "kts-cip " + (ov_.hedef ? "gri" : "sari"), ov_.hedef ? "Hedef: " + (ov_.hedef.tablo ? ov_.hedef.tablo + " tablosundan " : "") + ov_.hedef.kolon : "Hedef seçili değil");
                    hc_.classList.add("kts-ornek-hedef");
                    hc_.title = ov_.hedef ? "Kimliğin hedefi buradan okunur (kimliğin satırlarındaki en büyük değer)"
                        : "Hedef dengesi kurulamaz: örneklem kimlik bazlı olur ama sınıflar dengelenmez. Bu tabloda ya da sayfadaki başka bir tabloda (aynı kimlik kolonuyla) «Hedef» kolonunu seçin";
                    rd_.appendChild(hc_);
                    el.appendChild(rd_);
                    /* DÖNEM DENGESİ: hedef dengesi tablonun tamamında mı, HER DÖNEMDE AYRI mı kurulsun (tekil kimlik dönemi de
                       içeriyorsa seçilebilir; koşul ve nedeni sunucudan). Seçim çiple yapılır ve hemen kaydedilir. */
                    const dd_ = ov_.donem_denge || {};
                    el.appendChild(cipSatiri("kts-ornek-donem-denge", "Dönem dengesi", [
                        { deger: false, ad: "Genel", ipucu: "Hedef dengesi tablonun tamamında kurulur; dönemler o sınıftaki paylarıyla gelir (küçük bir dönem az temsil edilebilir)" },
                        { deger: true, ad: "Her dönemde ayrı", kapali: !dd_.olur, ipucu: dd_.olur ? "Hedef dengesi her dönemde (" + (dd_.kolonlar || []).join(" + ") + ") ayrı kurulur: az olan sınıfın payı her dönemde ayrı ayrı tutturulur. Büyüklük dönemlere tablodaki satır paylarıyla bölüşülür"
                                                                                               : (dd_.neden || "Bu tabloda kurulamaz") + ". Dönem içinde denge için örnekleme birimi kimlik ve dönem çifti olmalıdır" }],
                        !!dd_.secili, (r_, v) => stKaydet(r_, { donem_denge: v ? 1 : 0 })));
                }
            }
            if (ov_.kimlikli) {
                const tr_ = elYap("div", "kts-ozet-kaynak kts-ornek-taraf"), secili_ = ov_.taraflar || [], kimlik_ = ((t.roller || {}).kimlik || {}).kolonlar || [];
                const tKaydet = liste => { tr_.querySelectorAll("button, select").forEach(e => { e.disabled = true; }); istek("ornek_taraf_kaydet", { tablo: t.ad, kolonlar: liste }); };
                const tarafIpucu = "Tabloda ikinci bir tarafın kimliği (alıcı, gönderen gibi) varsa seçin: seçilen kimliklerin işlemlerinde geçen her karşı tarafın tablodaki bütün satırları da örnekleme alınır. Böyle bir kolon yoksa boş bırakın";
                tr_.setAttribute("role", "group"); tr_.setAttribute("aria-label", "Karşı taraf kolonları"); tr_.title = tarafIpucu;
                tr_.appendChild(elYap("b", "", "Karşı taraf"));
                if (!secili_.length) { const yok_ = elYap("span", "kts-cip gri kts-ornek-taraf-yok", "Yok"); yok_.title = "Karşı taraf seçilmedi: örneklem yalnız seçilen kimliklerin satırlarından oluşur"; tr_.appendChild(yok_); }
                secili_.forEach(c => {
                    const c_ = elYap("span", "kts-isk-cip", c), x_ = elYap("button", "kts-isk-cip-x", "×");
                    x_.type = "button"; x_.title = c + " kolonunu çıkar"; x_.setAttribute("aria-label", x_.title); x_.onclick = () => tKaydet(secili_.filter(q => q !== c));
                    c_.appendChild(x_); tr_.appendChild(c_);
                });
                if (secili_.length < (ov_.taraf_en_cok || 6)) {
                    const sec_ = document.createElement("select");
                    sec_.className = "kts-ornek-taraf-sec"; sec_.setAttribute("aria-label", "Karşı taraf kolonu ekle");
                    sec_.title = tarafIpucu;
                    const ilk_ = document.createElement("option"); ilk_.value = ""; ilk_.textContent = "Kolon ekle (isteğe bağlı)"; sec_.appendChild(ilk_);
                    (kol[t.ad] || []).map(r => r.ad).filter(c => secili_.indexOf(c) < 0 && kimlik_.indexOf(c) < 0).forEach(c => { const o_ = document.createElement("option"); o_.value = c; o_.textContent = c; sec_.appendChild(o_); });
                    sec_.onchange = () => { if (sec_.value) tKaydet(secili_.concat([sec_.value])); };
                    tr_.appendChild(sec_);
                }
                el.appendChild(tr_);
            }
        }
        /* ---------------- 14 ÖRNEKLEM VERİ SETİ ---------------- */
        {
            const el = k.ornekBolum;
            el.textContent = "";
            const bas = bolumBas(no_.v, "Veri Seti");
            bas.appendChild(elYap("span", "kts-ozet-bilgi", "Filtre ve stratejiyle seçilen satırlar «" + ov_.ad + "» adıyla Dataiku veri seti olarak yazılır."));
            if (ov_.olur) {
                const ob_ = elYap("button", "dg-toplu-btn kts-ornek-veri-btn", ov_.son ? "Örneklem Veri Setini Yeniden Oluştur" : "Örneklem Veri Setini Oluştur");
                ob_.type = "button";
                /* STRATEJİ ÖNCE SORULUR: yöntem seçilmeden (ya da seçilen yöntem bu tabloda kurulamıyorsa) düğme kapalıdır */
                const sy_ = (ov_.yontemler || []).find(y => y.kod === (ov_.strateji || {}).yontem);
                ob_.disabled = ovIs.durum === "calisiyor" || is_.durum === "calisiyor" || !sy_ || !sy_.olur;
                ob_.title = !sy_ ? "Önce yukarıdan (" + no_.s + ") örneklem stratejisini seçin: doğru yöntem tablodan tabloya değişir" : !sy_.olur ? sy_.neden
                    : sy_.ad + " örneklem «" + ov_.ad + "» adıyla, kaynak tablonun bağlantısında Dataiku veri seti olarak yazılır (Dataiku işi çalışır). " + sy_.aciklama;
                ob_.onclick = () => { ob_.disabled = true; istek("ornek_olustur", { tablo: t.ad }); };
                bas.appendChild(ob_);
            }
            el.appendChild(bas);
            if (ovIs.durum === "calisiyor") el.appendChild(isSatiri("kts-ornek-veri-is", "Örneklem veri seti «" + ov_.ad + "» oluşturuluyor. Geçen süre " + sureYaz(ovIs.sure) + ".", t.ad, "ornek", ovIs));
            else if (ovIs.durum === "iptal") el.appendChild(iptalNotu("kts-ornek-veri-iptal"));
            else if (ovIs.durum === "hata") el.appendChild(iskBulgu("", "Örneklem veri seti oluşturulamadı", ovIs.hata || ""));
            if (ov_.son) {
                const sn_ = ov_.son, kb_ = sn_.yontem === "kimlik";
                const od_ = elYap("div", "kts-ozet-kaynak kts-ornek-veri-son");
                od_.append(elYap("b", "", "Veri seti"), elYap("span", "kts-cip yesil", sn_.ad));
                const ya_ = (ov_.yontemler || []).find(y => y.kod === sn_.yontem);
                if (ya_) od_.appendChild(elYap("span", "kts-cip mavi kts-ornek-yontem-cip", ya_.ad));
                od_.appendChild(elYap("span", "kts-cip gri", ftBinlik(sn_.satir) + " satır"));
                if (sn_.yontem === "satir" && sn_.tablo_satir) od_.appendChild(elYap("span", "kts-cip gri", "Tablonun " + ftOran(sn_.satir / sn_.tablo_satir) + " kadarı"));
                if (kb_ && ((sn_.taraf || {}).kolonlar || []).length) {      // çekirdek / bağlam ayrımı yalnız karşı taraf seçildiyse vardır
                    const cc_ = elYap("span", "kts-cip gri", "Çekirdek " + ftBinlik(sn_.cekirdek_satir) + " satır"); cc_.title = "Seçilen kimliklerin bütün satırları: model gözlemleri bunlardır";
                    const bc_ = elYap("span", "kts-cip gri", "Bağlam " + ftBinlik(sn_.baglam_satir) + " satır"); bc_.title = "Seçilen kimliklerin işlemlerinde geçen karşı tarafların öteki satırları: yalnız karşı taraf değişkenleri içindir; bu satırların kimliği örneklemde eksiktir";
                    od_.append(cc_, bc_);
                }
                if (kb_) {
                    if (sn_.kimlikli_satir) od_.appendChild(elYap("span", "kts-cip gri", "Tablonun " + ftOran(sn_.satir / sn_.kimlikli_satir) + " kadarı"));
                }
                od_.append(elYap("span", "kts-cip gri", ftBinlik(sn_.kolon) + " kolon"), elYap("span", "kts-cip gri", tarihSaat(sn_.zaman)));
                if ((sn_.filtre || []).length) { const fc_ = elYap("span", "kts-cip mavi kts-ornek-filtre-cip", "Ön filtre: " + sn_.filtre_metin); fc_.title = "Bu veri seti yalnız şu koşulları sağlayan satırlardan seçildi: " + sn_.filtre_metin; od_.appendChild(fc_); }
                if (ov_.guncel === false) { const gc_ = elYap("span", "kts-cip sari kts-ornek-eski", "Ayarlar değişti: yeniden oluşturun"); gc_.title = "Bu veri seti önceki filtre / strateji ile kuruldu; şimdiki ayarlar farklı. Veri seti «Yeniden Oluştur» denene kadar eski haliyle kalır"; od_.appendChild(gc_); }
                el.appendChild(od_);
                /* KİMLİK RAPORU (sayıların hepsi işten): sınıf başına tabloda ve örneklemde kimlik, seçilme oranı, ağırlık */
                const km_ = kb_ && sn_.kimlik;
                if (km_ && km_.tablo) {
                    const sy_ = x => (x === null || x === undefined ? "Yok" : String(Math.round(Number(x) * 100) / 100).replace(".", ","));
                    const azAd = km_.az ? "Hedef = " + km_.az : "";
                    const ab_ = elYap("div", "kts-alt-bas kts-ornek-kimlik-bas");
                    ab_.append(elYap("b", "", "Örneklemin Kimlikleri"), elYap("span", "kts-ozet-bilgi", (km_.kolonlar || []).join(" + ") + " başına"
                        + (km_.az && km_.az_pay_tablo !== null && km_.az_pay_ornek !== null ? " · az olan sınıf (" + azAd + ") tabloda " + ftOran(km_.az_pay_tablo) + ", örneklemde " + ftOran(km_.az_pay_ornek) : "")
                        + (((sn_.taraf || {}).kolonlar || []).length ? " · " + ftBinlik(sn_.taraf.sayi) + " karşı taraf" : "") + "." + (km_.neden ? " " + km_.neden : "")));
                    const sar_ = elYap("div", "kts-isk-sar kts-ornek-kimlik-sar");
                    const tb_ = elYap("table", "dg-tablo kts-ornek-kimlik-tablo"), hr_ = elYap("tr"), gv_ = elYap("tbody"), thd_ = elYap("thead");
                    ["Sınıf", "Tablodaki Kimlik", "Örneklemdeki Kimlik", "Seçilme Oranı", "Ağırlık"].forEach(b_ => hr_.appendChild(elYap("th", "", b_)));
                    [["1", "Hedef = 1"], ["0", "Hedef = 0"], ["bos", "Hedefi bilinmeyen"]].forEach(r_ => {
                        const tk_ = (km_.tablo || {})[r_[0]] || 0;
                        if (!tk_ && r_[0] === "bos") return;
                        const tr2 = elYap("tr");
                        tr2.append(elYap("td", "gl-dg-kolon", r_[1]), elYap("td", "", ftBinlik(tk_)), elYap("td", "", ftBinlik((km_.ornek || {})[r_[0]] || 0)),
                                   elYap("td", "", ftOran(((km_.oran || {})[r_[0]]) || 0)), elYap("td", "", sy_((km_.agirlik || {})[r_[0]])));
                        gv_.appendChild(tr2);
                    });
                    thd_.appendChild(hr_); tb_.append(thd_, gv_); sar_.appendChild(tb_);
                    el.append(ab_, sar_);
                    /* DÖNEM BAZINDA (dönem içinde denge kurulduysa; sayılar işten): her dönemde tablodaki ve örneklemdeki kimlikler,
                       az olan sınıfın payı. Dengesi kurulamayan dönemin nedeni ipucunda. */
                    const dn_ = km_.donem;
                    if (dn_ && (dn_.satirlar || []).length) {
                        const db_ = elYap("div", "kts-alt-bas kts-ornek-donem-bas");
                        db_.append(elYap("b", "", "Dönem Bazında"), elYap("span", "kts-ozet-bilgi", "Hedef dengesi her dönemde (" + (dn_.kolonlar || []).join(" + ") + ") ayrı kuruldu."));
                        const ds_ = elYap("div", "kts-isk-sar kts-ornek-kimlik-sar"), dt_ = elYap("table", "dg-tablo kts-ornek-kimlik-tablo kts-ornek-donem-tablo"), dh_ = elYap("tr"), dg_ = elYap("tbody"), dth_ = elYap("thead");
                        ["Dönem", "Tabloda Hedef = 1", "Tabloda Hedef = 0", "Örneklemde Hedef = 1", "Örneklemde Hedef = 0", "Az Sınıf Tabloda", "Az Sınıf Örneklemde"].forEach(b_ => dh_.appendChild(elYap("th", "", b_)));
                        dn_.satirlar.forEach(x_ => {
                            const r2 = elYap("tr"), py_ = v => (v === null || v === undefined ? "Yok" : ftOran(v));
                            const a1 = elYap("td", "", py_(x_.az_pay_tablo)), a2 = elYap("td", "", py_(x_.az_pay_ornek));
                            if (x_.neden) { a1.title = x_.neden; a2.title = x_.neden; }
                            r2.append(elYap("td", "gl-dg-kolon", x_.donem), elYap("td", "", ftBinlik((x_.tablo || {})["1"] || 0)), elYap("td", "", ftBinlik((x_.tablo || {})["0"] || 0)),
                                      elYap("td", "", ftBinlik((x_.ornek || {})["1"] || 0)), elYap("td", "", ftBinlik((x_.ornek || {})["0"] || 0)), a1, a2);
                            dg_.appendChild(r2);
                        });
                        dth_.appendChild(dh_); dt_.append(dth_, dg_); ds_.appendChild(dt_);
                        el.append(db_, ds_);
                    }
                }
            }
            if (!ov_.son && ovIs.durum !== "calisiyor" && ovIs.durum !== "hata") { const yk_ = elYap("div", "kts-ozet-kaynak kts-ornek-veri-yok"); yk_.append(elYap("b", "", "Veri seti"), elYap("span", "kts-cip gri", "Henüz oluşturulmadı")); el.appendChild(yk_); }
        }
    };
    /* ================================================================================================================
       ÖZET KARŞILAŞTIRMASI (kolon özeti kartının SONUNDA): aynı kolonların iki veri setindeki özeti yan yana, fark ölçülmüş.
         sade tablonun sekmesinde     : kaynak tablo  <->  sade tablo   (düzenleme neyi değiştirdi)
         örneklemin kolon özetinde    : tablo         <->  örneklem     (örneklem tabloyu temsil ediyor mu)
       Bütün sayılar sunucudan (fe_agent/ozet_fark.py); burada yalnız biçimlenir. Karşılaştırma iki özet de hazır olunca bir kez
       istenir; özetlerden biri yeniden hesaplanınca (imza değişir) yeniden istenir. Kendi kabında çizilir: özet bölümü yeniden
       kurulunca kap yerine geri konur (açık ayrıntılar kaybolmaz).
       ================================================================================================================ */
    /* (roller DÜZ SÖZLE: 0 kaynak tarafın adı, 1 bu tarafın adı, 2 başlık, 3 «…da», 4 «…daki», 5 «…da» (bu taraf), 6 bu tarafın ne olduğu) */
    const KARSI_ROL = { kaynak: ["Kaynak Tablo", "Bu Tablo", "Kaynak Tabloyla Karşılaştırma", "kaynak tabloda", "kaynak tablodaki", "bu tabloda", "tablosundan üretildi"],
                        ornek: ["Tablo", "Örneklem", "Tabloyla Karşılaştırma", "tabloda", "tablodaki", "örneklemde", "tablosunun örneklemidir"] };
    const karsiCiz = (t, k) => {
        const kr_ = t.karsilastirma, g_ = gor(t.ad);
        if (!kr_ || g_.ozetKapali) { if (k.karsiEl) k.karsiEl.remove(); k.karsiImza = ""; return; }
        if (!k.karsiEl) k.karsiEl = elYap("div", "kts-karsi");
        if (k.ozet.lastChild !== k.karsiEl) k.ozet.appendChild(k.karsiEl);
        const st = g_.karsi = g_.karsi || { durum: "", imza: "", mod: "fark", acik: {} };
        if (kr_.hazir && st.imza !== kr_.imza && st.istenen !== kr_.imza) {
            st.istenen = kr_.imza; st.durum = st.veri ? st.durum : "yukleniyor";
            const imza_ = kr_.imza;
            istek("ozet_karsilastir", { tablo: kr_.tablo, tur: kr_.tur, sessiz: 1 }).then(j => {
                if (j && j.tamam && j.karsilastirma) Object.assign(st, { durum: "hazir", veri: j.karsilastirma, imza: imza_, hata: "" });
                else Object.assign(st, { durum: "hata", veri: null, imza: imza_, hata: (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi." });
                k.karsiImza = ""; karsiCiz(t, k);
            });
        }
        const imza = JSON.stringify([kr_, st.durum, st.imza, st.mod, st.acik, st.hata || ""]);
        if (k.karsiImza === imza) return;
        k.karsiImza = imza;
        const el = k.karsiEl, rol = KARSI_ROL[kr_.tur] || KARSI_ROL.kaynak, v = kr_.hazir && st.durum === "hazir" ? st.veri : null;
        const yenile = () => { k.karsiImza = ""; karsiCiz(t, k); };
        el.textContent = "";
        const bas = elYap("div", "kts-alt-bas kts-karsi-bas"), bilgi = elYap("span", "kts-ozet-bilgi", "");
        bas.append(elYap("b", "", rol[2]), bilgi);
        el.appendChild(bas);
        const satirYap = baslik => { const r_ = elYap("div", "kts-ozet-kaynak kts-karsi-satir"); r_.appendChild(elYap("b", "", baslik)); el.appendChild(r_); return r_; };
        if (!kr_.hazir) {
            bilgi.textContent = kr_.a + " ile " + kr_.b + " karşılaştırılır.";
            const r_ = satirYap("Durum"), c_ = elYap("span", "kts-cip gri kts-karsi-eksik", "Önce kolon özeti hesaplanmalı: " + (kr_.eksik || []).join(", "));
            c_.title = "Karşılaştırma iki veri setinin de hesaplanmış kolon özetine dayanır";
            r_.appendChild(c_);
            return;
        }
        if (!v) {
            bilgi.textContent = kr_.a + " ile " + kr_.b + " karşılaştırılır.";
            const r_ = satirYap("Durum");
            r_.appendChild(elYap("span", "kts-cip " + (st.durum === "hata" ? "sari" : "gri"), st.durum === "hata" ? "Karşılaştırma alınamadı: " + st.hata : "Karşılaştırma getiriliyor"));
            return;
        }
        const es_ = v.esikler || {}, sayi_ = x => String(x).replace(".", ",");
        /* DÜZ SÖZLE ÖZET: bu veri seti kaynağın ne kadarı; ortak kolonların kaçında özet değişti, kaçında değişmedi (sayılar koddan) */
        bilgi.textContent = v.b + ", " + v.a + " " + rol[6] + (v.satir_oran !== null && v.satir_oran !== undefined ? "; satırlarının " + ftOran(v.satir_oran) + " kadarını taşıyor" : "") + ". Ortak " + ftBinlik(v.ortak) + " kolonun "
            + ftBinlik(v.farkli) + " tanesinde özet belirgin değişti, " + ftBinlik(Math.max(0, v.ortak - v.farkli - (v.bekleyen || 0))) + " tanesinde değişmedi" + (v.bekleyen ? ", " + ftBinlik(v.bekleyen) + " tanesi hesaplanıyor" : "") + ".";
        bilgi.title = "Belirgin fark eşikleri: pay ölçülerinde (boş, sıfır, negatif, değer payı) " + sayi_(Math.round(es_.oran * 1000) / 10) + " puan; ortalama ve medyanda kaynağın standart sapmasının "
            + sayi_(es_.smd) + " katı; standart sapmada " + sayi_(es_.sapma_oran) + " kat; kategorik kolonda PSI " + sayi_(es_.psi) + " (" + sayi_(es_.psi_buyuk) + " ve üstü büyük kayma); metin uzunluğu ve tarih aralığında yüzde " + sayi_(Math.round(es_.bagil * 100));
        [["fark", "Yalnız Değişenler"], ["hepsi", "Bütün Kolonlar"]].forEach(m => {
            const b_ = elYap("button", "gl-cip gl-cip-tik" + (st.mod === m[0] ? " secili" : ""), m[1]);
            b_.type = "button"; b_.setAttribute("aria-pressed", st.mod === m[0] ? "true" : "false");
            b_.onclick = () => { st.mod = m[0]; yenile(); };
            bas.appendChild(b_);
        });
        const sr_ = satirYap("Satır");
        sr_.append(elYap("span", "kts-cip gri", v.a + ": " + (v.satir[0] === null ? "Yok" : ftBinlik(v.satir[0]))), elYap("span", "kts-cip gri", v.b + ": " + (v.satir[1] === null ? "Yok" : ftBinlik(v.satir[1]))));
        if (v.satir_oran !== null && v.satir_oran !== undefined) { const c_ = elYap("span", "kts-cip gri kts-karsi-oran", ftOran(v.satir_oran)); c_.title = v.b + " satır sayısı / " + v.a + " satır sayısı"; sr_.appendChild(c_); }
        [[v.a_tam, v.a], [v.b_tam, v.b]].forEach(x => {
            if (x[0]) return;
            const c_ = elYap("span", "kts-cip mavi kts-karsi-yaklasik", x[1] + ": bazı ölçüler hızlı taramadan");
            c_.title = "Bu veri setinin kolon özetinde ortalama, sapma, yüzdelik ve farklı değer sayısı tablonun tamamından değil, hızlı taramadan geliyor; karşılaştırma o değerlerle yapıldı";
            sr_.appendChild(c_);
        });
        [[v.yalniz_a, "Yalnız " + v.a + " tablosunda"], [v.yalniz_b, "Yalnız " + v.b + " tablosunda"]].forEach(x => {
            if (!(x[0] || []).length) return;
            const r_ = satirYap(x[1]);
            x[0].slice(0, 12).forEach(ad_ => r_.appendChild(elYap("span", "kts-cip gri", ad_)));
            if (x[0].length > 12) { const c_ = elYap("span", "kts-cip gri", "+" + ftBinlik(x[0].length - 12)); c_.title = x[0].slice(12).join(", "); r_.appendChild(c_); }
        });
        /* biçimler: oran -> yüzde; fark (oran) -> puan; sayi -> özet tablolarındaki sayı biçimi; adet -> binlik */
        const yaz = (bicim, x) => (x === null || x === undefined || x === "" ? "Yok" : bicim === "oran" ? ftOran(x) : bicim === "adet" ? ftBinlik(Math.round(x)) : bicim === "metin" ? String(x) : ozetSayi(x) || "0");
        const isaretli_ = x => (x > 0 ? "+" : x < 0 ? "−" : "");
        const farkYaz = (bicim, x) => (x === null || x === undefined ? "Yok" : bicim === "oran" ? isaretli_(x) + sayi_((Math.abs(x) * 100).toFixed(1)) + " puan"
            : isaretli_(x) + (bicim === "adet" ? ftBinlik(Math.abs(Math.round(x))) : ozetSayi(Math.abs(x)) || "0"));
        /* DURUM: «Değişti» kaynaktan ÜRETİLEN tabloda BİLGİDİR (süzme / özetleme özeti değiştirir: mavi); ÖRNEKLEMDE uyarıdır
           (örneklem tabloyu temsil etmeli: sarı). «Aynı» yeşil. */
        const durumCip = (isaret, ipucu) => { const c_ = elYap("span", "kts-cip " + (isaret ? (kr_.tur === "ornek" ? "sari" : "mavi") : "yesil"), isaret ? "Değişti" : "Aynı"); if (ipucu) c_.title = ipucu; return c_; };
        /* NE DEĞİŞTİ: eşiği aşan her ölçü DÜZ SÖZLE, iki taraftaki değeriyle (ör. «Boş oranı: kaynak tabloda %16,9, bu tabloda %5,3»);
           kategorik kolonda dağılımın değiştiği ve kaynaktaki kaç değerin burada olmadığı. Sayılar koddan. */
        const neDegisti = c => {
            const satirlar_ = [];
            (c.olculer || []).filter(o => o.isaret).forEach(o => {
                if (o.kod === "psi") {
                    const dg_ = c.degerler || {}, buyuk_ = (c.kayma || {}).buyuk || (o.fark !== null && o.fark >= (es_.psi_buyuk || 0.25));
                    satirlar_.push("Değerlerin payı " + (buyuk_ ? "çok değişti" : "değişti") + (dg_.yalniz_a ? ": " + rol[4] + " " + ftBinlik(dg_.yalniz_a) + " değer " + rol[5] + " yok" : "")
                        + (dg_.yalniz_b ? (dg_.yalniz_a ? "; " : ": ") + rol[5].replace(/d[ae]$/, m_ => m_ + "ki") + " " + ftBinlik(dg_.yalniz_b) + " değer " + rol[3] + " yok" : ""));
                } else satirlar_.push(o.ad + ": " + rol[3] + " " + yaz(o.bicim, o.a) + ", " + rol[5] + " " + yaz(o.bicim, o.b));
            });
            return satirlar_;
        };
        const kolonlar_ = (v.kolonlar || []).filter(c => st.mod === "hepsi" || c.durum === "fark");
        const sar = elYap("div", "kts-isk-sar kts-karsi-sar"), tb = elYap("table", "dg-tablo kts-dag-tablo kts-karsi-tablo"), hr = elYap("tr"), thd = elYap("thead"), gv = elYap("tbody");
        ["Kolon", "Tür", "Ne Değişti", "Durum", "Ayrıntı"].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
        thd.appendChild(hr); tb.append(thd, gv); sar.appendChild(tb);
        if (!kolonlar_.length) {
            const tr_ = elYap("tr"), td_ = elYap("td", "kts-karsi-bos", "");
            td_.colSpan = 5;
            td_.appendChild(elYap("span", "kts-cip " + (v.ortak ? "yesil" : "gri"), v.ortak ? "Özeti belirgin değişen kolon yok" : "Ortak kolon yok"));
            tr_.appendChild(td_); gv.appendChild(tr_);
        }
        kolonlar_.forEach(c => {
            const ol_ = {}; (c.olculer || []).forEach(o => { ol_[o.kod] = o; });
            const tr_ = elYap("tr");
            const tdD = elYap("td", ""), tdA = elYap("td", ""), tdN = elYap("td", "kts-karsi-ne");
            if (c.durum === "bekliyor") tdN.textContent = "Hesaplanıyor";
            else { const ns_ = neDegisti(c); if (!ns_.length) tdN.textContent = "Belirgin değişiklik yok"; else ns_.forEach(m_ => tdN.appendChild(elYap("div", "kts-karsi-ne-satir", m_))); }
            if (c.durum === "bekliyor") { const c_ = elYap("span", "kts-cip gri", "Bekliyor"); c_.title = "Bu kolonun ölçüleri henüz hesaplanmadı"; tdD.appendChild(c_); }
            else tdD.appendChild(durumCip(c.durum === "fark", c.durum === "fark" ? "Belirgin değişen ölçüler: " + (c.isaretli || []).map(x_ => (x_ === "PSI" ? "değerlerin payı" : x_)).join(", ") : "Hiçbir ölçü belirgin değişmedi"));
            if (c.durum !== "bekliyor") {
                const ab_ = elYap("button", "dg-toplu-btn kts-karsi-ayrinti-btn", st.acik[c.ad] ? "Gizle" : "Ölçüler");
                ab_.type = "button"; ab_.setAttribute("aria-expanded", st.acik[c.ad] ? "true" : "false"); ab_.setAttribute("aria-label", c.ad + ": " + (st.acik[c.ad] ? "ölçüleri gizle" : "ölçüleri göster"));
                ab_.onclick = () => { if (st.acik[c.ad]) delete st.acik[c.ad]; else st.acik[c.ad] = 1; yenile(); };
                tdA.appendChild(ab_);
            }
            const orn_ = c.ornek || [false, false];
            tr_.append(elYap("td", "kts-ozet-kolon", c.ad), elYap("td", "", c.tur + (c.tur_b ? " / " + c.tur_b : "")), tdN, tdD, tdA);
            gv.appendChild(tr_);
            if (!st.acik[c.ad] || c.durum === "bekliyor") return;
            /* AYRINTI: kolonun bütün ölçüleri (ve kategorikse değer payları) iki veri setinde yan yana */
            const tr2 = elYap("tr", "kts-karsi-ayrinti"), td2 = elYap("td", ""), kutu = elYap("div", "kts-karsi-ayrinti-kutu");
            td2.colSpan = 5;
            const altTablo = (basliklar, satirlar_) => {
                const t2 = elYap("table", "dg-tablo kts-dag-tablo kts-karsi-alt"), h2 = elYap("tr"), th2 = elYap("thead"), g2 = elYap("tbody");
                basliklar.forEach(b_ => h2.appendChild(elYap("th", "", b_)));
                satirlar_.forEach(x => { const r2 = elYap("tr"); x.forEach(h_ => { const td_ = elYap("td", ""); if (h_ instanceof Node) td_.appendChild(h_); else td_.textContent = h_; r2.appendChild(td_); }); g2.appendChild(r2); });
                th2.appendChild(h2); t2.append(th2, g2);
                return t2;
            };
            /* (FARKLI DEĞER hızlı taramadan geliyorsa sayı bir ALT SINIRDIR: «en az» yazılır; o durumda fark hesaplanmaz) */
            const enAz_ = (o, yan, deger) => (o.kod === "tekil" && orn_[yan] && deger !== null && deger !== undefined ? "en az " : "") + yaz(o.bicim, deger);
            kutu.appendChild(altTablo(["Ölçü", v.a, v.b, "Fark", "Durum"], (c.olculer || []).filter(o => o.kod !== "psi").map(o => [o.ad, enAz_(o, 0, o.a), enAz_(o, 1, o.b),
                o.kod === "tekil" && (orn_[0] || orn_[1]) ? "Karşılaştırılamaz" : o.bicim === "metin" ? (o.a === o.b ? "Aynı" : "Farklı") : farkYaz(o.bicim, o.fark), durumCip(o.isaret)])));
            if (c.degerler) {
                const dg_ = c.degerler, ab2 = elYap("div", "kts-alt-bas kts-karsi-deger-bas");
                ab2.append(elYap("b", "", "Değer Payları"), elYap("span", "kts-ozet-bilgi", dg_.toplam > dg_.satirlar.length ? "Farkı en büyük " + ftBinlik(dg_.satirlar.length) + " değer; toplam " + ftBinlik(dg_.toplam) + " değer." : ftBinlik(dg_.toplam) + " değer."));
                if (!dg_.tam) { const c_ = elYap("span", "kts-cip gri", "En sık değerlerden"); c_.title = "Değerlerin tam sayımı iki veri setinde de yok; paylar özetteki en sık değerlerden alındı"; ab2.appendChild(c_); }
                kutu.append(ab2, altTablo(["Değer", v.a + " payı", v.b + " payı", "Fark", "Durum"], dg_.satirlar.map(x => [String(x[0]), ftOran(x[1]), ftOran(x[2]), farkYaz("oran", x[3]), durumCip(x[4])])));
            }
            td2.appendChild(kutu); tr2.appendChild(td2); gv.appendChild(tr2);
        });
        el.appendChild(sar);
        /* satır başlıkları (Satır, Yalnız …) AYNI genişlikte: çipler aynı hizadan başlar (veri seti adı uzun olabilir) */
        const bl_ = Array.from(el.querySelectorAll(":scope > .kts-karsi-satir > b")), enGenis = Math.max.apply(null, bl_.map(x => x.offsetWidth).concat([0]));
        if (enGenis) bl_.forEach(x => { x.style.minWidth = enGenis + "px"; });
    };
    const ozetCiz = (t, k) => { ozetCizIc(t, k); karsiCiz(t, k); };
    /* BÖLÜM NUMARASI «blok.sıra» biçimindedir (ör. 2.1; başta sıfır YOK: sayfanın akıştaki numarası «01.2» ile karışmasın): bölüm, BULUNDUĞU bloğa göre numaralanır (kapalı blokta da açık blokta da
       aynı numara). n: bölümün mantıksal sırası (aşağıdaki listedeki sayı). Tabloda olmayan bölüm ve blok sırada sayılmaz:
       sunucu tablosunda hazırlık adımları (3, 5) yoktur; düzenleme bloğu yalnız kaynak Dataiku veri setinde vardır.
         1 ilk satırlar, 2 çalışılacak kolonlar, 3 hazırlık adımları, 4 roller, 5 sonraki hazırlık adımları | 6 kolon özeti |
         7 tablo açıklaması, 8 kolon açıklamaları | 9 profil, 10 düzenleme önerisi, 11 özetleme, 12 sade veri seti |
         13 strateji, 14 örneklem veri seti, 15 örneklemin kolon özeti */
    const bolumNo = (t, n) => {
        const olur = !!(t && (t.ornek_veri || {}).olur), duzenli = !!(t && (t.sade || {}).olur);
        const bloklar = [[1, 2, 3, 4, 5].filter(x => olur || (x !== 3 && x !== 5)), [6], [7, 8]].concat(duzenli ? [[9, 10, 11, 12]] : [], [[13, 14, 15]]);
        for (let b = 0; b < bloklar.length; b++) { const i = bloklar[b].indexOf(n); if (i >= 0) return (b + 1) + "." + (i + 1); }
        return "";
    };
    /* (numaraya Türkçe ek: 1.3'te, 4.2'de: son rakama göre) */
    const noDe = (t, n) => { const m = bolumNo(t, n); return m + "'" + (/[345]$/.test(m) ? "te" : "de"); };
    /* KAPALI BLOKTA OKUNAN BÖLÜMLER: [mantıksal sıra, ad, o bölümde NE YAPILDIĞI] (blokOnayCiz) */
    const BLOK_BOLUM = {
        genel: [[6, "Kolon Özeti", "Her kolonun türü, boş oranı ve değer dağılımı hesaplanır; dil modeli özeti yorumlar."]],
        tanim: [[7, "Tablo Açıklaması", "Tablonun ne tuttuğu yazılır: dil modeli yazar, siz düzeltir ve onaylarsınız."],
                [8, "Kolon Açıklamaları", "Her kolonun ne anlama geldiği yazılır: dil modeli önerir, siz düzeltir ve onaylarsınız."]],
        duzen: [[9, "Kimlik İçi Profil", "Tekil kimlik başına kaç satır olduğu ve hangi kolonların kimlik içinde değiştiği ölçülür."],
                [10, "Dil Modelinin Düzenleme Önerisi", "Dil modeli çıkarılacak kolonları, yeni kolonları ve filtreleri önerir; uygun bulduklarınızı uygularsınız."],
                [11, "Kimlik Başına Özetleme", "Tablo tekil kimlik başına tek satıra indirilir."],
                [12, "Sade Veri Seti", "Kolon seçimi, hazırlık adımları ve özetleme uygulanmış tablo yeni bir veri seti olarak yazılır."]],
        ornek: [[13, "Strateji", "Örneklemin nasıl seçileceği belirlenir."], [14, "Veri Seti", "Örneklem veri seti oluşturulur."],
                [15, "Örneklemin Kolon Özeti", "Örneklemin kolon özeti hesaplanır."]] };
    const ozetCizIc = (t, k) => {
        const el = k.ozet, g_ = gor(t.ad), is_ = t.ozet_is || {}, satirlar = kol[t.ad] || [];
        const var_ = !!t.ozet && satirlar.some(r => r.ozet);
        /* Yalnız içerik değişince yeniden çizilir (yoklama sırasında kutunun kaydırması sıfırlanmasın): imzada özetin
           kendisi de var, çünkü yeni sayılar iş bittikten SONRA, kolonlar yeniden okununca gelir. */
        /* Spark işi çalıştırılamadıysa hatanın TAMAMI: iş sürerken işin kaydından, bitince özetten */
        const sparkAyrinti = (is_.durum === "calisiyor" ? is_.ayrinti : "") || (t.ozet || {}).uyari_ayrinti || "";
        if (sparkAyrinti && g_.sparkAcik === undefined) g_.sparkAcik = true;        /* hatanın ayrıntısı AÇIK başlar (ayrıca basmak gerekmez) */
        /* hata TANINAN bir nedense (ör. tablo bu projeyle paylaşılmamış) sunucunun yazdığı açıklama ve çözüm */
        const sparkNeden = (is_.durum === "calisiyor" ? is_.neden : "") || (t.ozet || {}).uyari_neden || "";
        const imza = [is_.durum || "", is_.asama || "", is_.durum === "calisiyor" ? is_.sure || 0 : 0, (t.ozet || {}).zaman || 0, ((t.ozet || {}).iz || {}).durum || "", ((t.ozet || {}).iz || {}).zaman || 0, var_ ? 1 : 0, g_.ozetKapali ? 1 : 0, is_.hata || "",
                      JSON.stringify(satirlar.map(r => [r.ad, r.ozet || 0])), sparkAyrinti ? 1 : 0, g_.sparkAcik ? 1 : 0, sparkNeden, JSON.stringify(((t.ozet || {}).adimlar || []).map(a => [a.kod, a.durum, a.biten, a.sure, a.not || ""])),
                      JSON.stringify([(t.ozet || {}).ornek || 0, (t.ozet || {}).kaynak || 0]), is_.surec ? 1 : 0, (t.ozet_eksik || []).join(","),
                      [(t.ozet || {}).filtre_metin || "", (t.ozet || {}).filtre_guncel === false ? 0 : 1, (t.ozet || {}).filtre_uygulanmadi ? 1 : 0, (t.ozet || {}).turet_guncel === false ? 0 : 1].join("~")].join("|");
        /* ÇALIŞAN ADIMIN GÖREV İLERLEMESİ (biten / toplam Spark görevi) ve kalan süre tahmini: 20 saniyede bir yenilenir.
           Bölüm bunun için YENİDEN ÇİZİLMEZ (açık listeler ve kaydırma yerinde kalır): yalnız o adımın hücreleri yazılır.
           Sayılar sunucudan; kalan süre sunucuda kodla hesaplanır. */
        /* BİLEREK ATLANAN ADIM (tam tarama istenmedi, ön filtre var): kısa nedeni İlerleme hücresinde, açıklaması ipucunda */
        const adimIlerleme = a => a.durum === "atlandi" && a.bilerek && a.not ? a.not : ((a.toplam > 1 ? ftBinlik(a.biten) + " / " + ftBinlik(a.toplam) + " kolon" : "")
            + (a.durum === "calisiyor" && a.gorev ? (a.toplam > 1 ? " · " : "") + "görev " + ftBinlik(a.gorev.biten) + " / " + ftBinlik(a.gorev.toplam) : ""));
        const adimSuresi = a => (a.durum === "calisiyor" && a.kalan ? "≈ " + sureYaz(a.kalan) + " kaldı" : a.sure === null || a.sure === undefined ? "" : sureYaz(a.sure));
        const adimHucreYaz = (a, h_) => { h_.il.textContent = adimIlerleme(a); h_.il.title = a.durum === "atlandi" && a.bilerek ? (a.ipucu || "") : ""; h_.su.textContent = adimSuresi(a); h_.su.title = a.durum === "calisiyor" && a.kalan ? "Tahmin: geçen süre × kalan görev / biten görev" : ""; };
        /* İŞTEN HABER YOK: iş «çalışıyor» görünür ama ilerleme yazmıyorsa (sürücüsü ölmüş olabilir) sarı uyarı; süre sunucudan */
        const haberYaz = () => {
            const e_ = k.ozetHaberEl, h_ = is_.durum === "calisiyor" ? Number((t.ozet || {}).haber_sn || 0) : 0;
            if (!e_ || !e_.isConnected) return;
            e_.hidden = !h_;
            e_.textContent = h_ ? "İşten " + sureDir(h_) + " haber gelmiyor" : "";
        };
        const gorevYaz = () => {
            ((t.ozet || {}).adimlar || []).forEach(a => {
                const h_ = (k.ozetAdimHucre || {})[a.kod];
                if (h_ && h_.il.isConnected) adimHucreYaz(a, h_);
            });
            haberYaz();
        };
        if (k.ozetImza === imza) { gorevYaz(); return; }
        const suresiz = imza.replace(/^([^|]*\|)[^|]*\|[^|]*/, "$1");          /* aşama ve geçen süre dışındaki her şey */
        const yalnizSure = k.ozetImzaSuresiz === suresiz && !!k.ozetIsNot;
        k.ozetImza = imza;
        k.ozetImzaSuresiz = suresiz;
        /* SIRADA BEKLİYORSA neyi beklediği yazar: sırayı tutan işin tablosu, hangi çalışmada olduğu, aşaması ve süresi. */
        const ondeMetni = () => {
            const o = is_.onde;
            if (!o) return "";
            return " Bekleme nedeni: özet işleri sırayla çalışır ve önce «" + o.tablo + "» tablosunun özeti hesaplanıyor (" + (o.ayni_calisma ? "bu çalışmada" : "başka bir çalışmada")
                + (o.asama ? "; aşaması: " + o.asama : "") + "; " + sureYaz(o.sure) + " önce başladı)."
                + (o.birakildi ? " O iş durduruldu; o an çalışan adımı bitince sıra boşalır." : o.ayni_tablo ? " Aynı tablo olduğu için o iş bitince sonucu burada da kullanılır; yeniden hesaplanmaz." : "");
        };
        /* SÜRE TEK SATIRDA: bu hesabın adım tablosu görünüyorsa (Spark yolu; değerler geldikçe dolan kısmi özet) çalışan adım
           orada yazar; süre «Hesap Adımları» başlığının yanında tek satırdır: iş ne zamandır sürüyor ve biten adımlar ne kadar
           sürdü. İş bitince: işin tamamı ve adımların toplamı. Adım tablosu yoksa (ya da ÖNCEKİ hesabınsa) ayrı not satırı. */
        const adimlarS_ = (t.ozet || {}).adimlar || [];
        const adimCanli_ = is_.durum === "calisiyor" && !!(t.ozet || {}).kismi && adimlarS_.length > 0;
        const sureMetni = sn => (sn === null || sn === undefined ? "" : sureYaz(sn));
        const adimSure = () => {
            const bitenler_ = adimlarS_.filter(a => a.sure !== null && a.sure !== undefined), biten_ = bitenler_.reduce((x, a) => x + Number(a.sure), 0);
            if (adimCanli_) return sureDir(is_.sure) + " sürüyor" + (bitenler_.length ? " · biten adımlar " + sureMetni(biten_) + " sürdü" : "") + ".";
            return ((t.ozet || {}).toplam_sure ? "İşin tamamı " + sureMetni(t.ozet.toplam_sure) + " sürdü · adımların toplamı " + sureMetni(biten_) : "Adımların toplamı " + sureMetni(biten_)) + ".";
        };
        const isMetni = () => (adimCanli_ ? adimSure() : "Kolon özeti tablonun tamamından hesaplanıyor" + (is_.asama ? ": " + is_.asama : "") + ". Geçen süre " + sureYaz(is_.sure) + "." + ondeMetni());
        /* yalnız aşama ya da geçen süre değiştiyse bölüm yeniden kurulmaz (açık değer listeleri ve kaydırma yerinde kalır) */
        if (yalnizSure && k.ozetIsNot.isConnected) { k.ozetIsNot.textContent = isMetni(); gorevYaz(); return; }
        if (g_.ozetZaman !== ((t.ozet || {}).zaman || 0)) { g_.ozetZaman = (t.ozet || {}).zaman || 0; g_.dagilim = {}; g_.dagilimAcik = {}; g_.takvim = {}; g_.takvimAcik = {}; }
        g_.dagilim = g_.dagilim || {}; g_.dagilimAcik = g_.dagilimAcik || {}; g_.takvim = g_.takvim || {}; g_.takvimAcik = g_.takvimAcik || {};
        el.textContent = "";
        k.ozetIsNot = null;
        /* (aynı çizim ÖRNEKLEMİN özeti için de kullanılır: D grubu; numara ve başlık çağırandan) */
        const bas = bolumBas(k.ozetNo || bolumNo(t, 6), k.ozetBaslik || "Kolon Özeti");
        /* Önceki sürümlerin özeti tablonun yalnız İLK SATIRLARINDANDI: yenisi hesaplanana kadar ekranda kalır ve öyle
           olduğu AÇIKÇA yazar. */
        const oz_ = t.ozet;
        /* ÇOK BÜYÜK TABLO: bir bölüm kolonun ölçüleri ÖRNEKLEMDEN (geçici ya da tam tarama durdurulduysa kalıcı). Hangi
           ölçünün nereden geldiği açıkça yazar; sayılar sunucudan. */
        const orn_ = oz_ && oz_.ornek;
        const ornYuzde = orn_ && oz_.satir ? String(Math.round(orn_.satir / oz_.satir * 10000) / 100).replace(".", ",") : "";
        /* (ekranda «örneklem» DENMEZ: o söz 3. bloktaki örneklem veri seti içindir. Burada: hızlı tarama, «Yaklaşık») */
        const ornTanim = orn_ ? "tablonun " + ftBinlik(orn_.satir) + " satırı, %" + ornYuzde : "";
        const ornKesin = " Diğer ölçüler tablonun tamamından.";
        const ozBilgi = elYap("span", "kts-ozet-bilgi", "");
        if (orn_) ozBilgi.title = orn_.yontem === "dosya" ? "Hızlı tarama: tablonun " + ftBinlik(orn_.toplam_dosya) + " dosyasından, listenin tamamına eşit aralıklarla yayılmış " + ftBinlik(orn_.dosya) + " dosya okundu"
            : "Hızlı tarama: tablonun bütün satırlarından rastgele seçilen satırlar okundu";
        bas.appendChild(ozBilgi);
        const eksik_ = t.ozet_eksik || [];
        ozBilgi.textContent = (!oz_ ? (is_.durum === "calisiyor" ? "" : eksik_.length ? "Henüz hesaplanmadı. Önce şunları verin: " + eksik_.join(", ") + "." : "Henüz hesaplanmadı.")
            : oz_.kismi && orn_ && oz_.tam_tarama === false ? "Hesap sürüyor. Tablo " + ftBinlik(oz_.satir) + " satır." + (orn_.kolon ? " «Yaklaşık» işaretli " + ftBinlik(orn_.kolon) + " kolonun ölçüleri hızlı taramadan (" + ornTanim + ")." : "")
                + ornKesin + " Kategorik değerler ve tarih takvimi sayılınca iş biter."
            : oz_.kismi && orn_ ? "Hesap sürüyor. Tablo " + ftBinlik(oz_.satir) + " satır." + (orn_.kolon ? " «Yaklaşık» işaretli " + ftBinlik(orn_.kolon) + " kolonun ölçüleri hızlı taramadan (" + ornTanim + "); tam tarama ilerledikçe kesinleşir." : "")
                + ornKesin + (orn_.tamam && orn_.kolon ? " Beklemek istemezseniz «Durdur»: özet bu haliyle kalır." : "")
            : oz_.kismi ? "Hesap sürüyor: değerler geldikçe aşağıdaki tablolar dolar ve güncellenir." + (oz_.tam ? " Tablo " + ftBinlik(oz_.satir) + " satır." : "")
            : orn_ && orn_.kolon ? (oz_.hafizadan ? "Önceki hesap kullanılıyor. " : "") + (oz_.hesap_zaman ? "Son hesap: " + tarihSaat(oz_.hesap_zaman) + ". " : "")
                + "Tablo " + ftBinlik(oz_.satir) + " satır. «Yaklaşık» işaretli " + ftBinlik(orn_.kolon) + " kolonun ortalama, sapma, yüzdelik ve farklı değer sayısı hızlı taramadan (" + ornTanim + ")."
                + ornKesin + (oz_.tam_tarama === false ? "" : " Tam tarama durduruldu.") + " Hepsi kesin olsun isterseniz «Tamamını Tara»."
            : !oz_.tam ? "Aşağıdaki özet önceki hesaptan: tablonun yalnız ilk " + ftBinlik(oz_.satir) + " satırı. Tablonun tamamı hesaplanınca yenilenecek."
            : (oz_.hafizadan ? "Önceki hesap kullanılıyor: bu tablonun özeti daha önce hesaplanmıştı, yeniden hesaplanmadı. Son hesap: " + tarihSaat(oz_.hesap_zaman) + ". Güncellemek için «Yeniden Hesapla»ya basın. "
                             : oz_.hesap_zaman ? "Son hesap: " + tarihSaat(oz_.hesap_zaman) + ". " : "")
              + (t.ornek_mi ? "Örneklem veri setinin" : "Tablonun") + " tamamından hesaplandı: " + ftBinlik(oz_.satir) + " satır (" + (oz_.motor === "veritabanı" ? "veritabanında" : oz_.motor === "spark" ? "Spark ile" : "tablo baştan sona okunarak") + ")."
                + (!oz_.yaklasik ? "" : oz_.motor === "spark" ? " Medyan, yüzdelikler ve kategorik olmayan kolonlarda farklı değer sayısı yaklaşık; diğer ölçüler tam."
                    : " Medyan ve yüzdelikler, değerlerin tamamı belleğe sığmadığı için rastgele bir örnekten yaklaşık hesaplandı; diğer ölçüler tam.")
                + (oz_.uyari ? " " + oz_.uyari : ""));
        const govde_ = elYap("div", "kts-ozet-govde");
        if (var_ && !g_.ozetKapali && satirlar.length > 12) {
            const ara_ = document.createElement("input");
            ara_.type = "search"; ara_.className = "gl-ara kts-ozet-ara"; ara_.placeholder = "Kolon adında ara"; ara_.value = g_.ozetAra || "";
            ara_.setAttribute("aria-label", gorunenAd(t) + " kolon özetinde ara");
            let bekle_ = null;
            ara_.oninput = () => { clearTimeout(bekle_); bekle_ = setTimeout(() => { g_.ozetAra = ara_.value; govdeCiz_(); }, 200); };
            bas.appendChild(ara_);
        }
        if (var_) {
            const gizle = elYap("button", "dg-toplu-btn kts-ozet-gizle", g_.ozetKapali ? "Özeti Göster" : "Özeti Gizle");
            gizle.type = "button";
            gizle.onclick = () => { g_.ozetKapali = !g_.ozetKapali; ozetCiz(t, k); };
            bas.appendChild(gizle);
        }
        /* HESABI İPTAL: iki yerde AYNI iş: bölüm başlığında «İptal» ve (kullanıcının baktığı yerde) «Hesap Adımları» başlığında
           «Hesabı İptal Et». Birine basınca ikisi de «İptal ediliyor» olur. */
        const ozetIptalIpucu = () => (orn_ && orn_.tamam ? "Tam tarama bırakılır; özet o ana kadarki haliyle kalır (kesinleşmeyen ölçüler hızlı taramadan, «Yaklaşık» işaretli)"
            : "Hesap bırakılır (o an çalışan sorgu bitince); önceki özet varsa durur");
        const ozetIptalEt = () => {
            el.parentNode && k.kok.querySelectorAll(".kts-ozet-durdur, .kts-ozet-adim-iptal").forEach(b_ => { b_.disabled = true; b_.textContent = "İptal ediliyor"; });
            istek("is_iptal", { tablo: t.ad, tur: "ozet" });
        };
        if (is_.durum === "calisiyor") {
            const durdur = elYap("button", "dg-toplu-btn kts-ozet-durdur", is_.asama === "durduruluyor" ? "İptal ediliyor" : "İptal");
            durdur.type = "button";
            durdur.title = ozetIptalIpucu();
            durdur.disabled = is_.asama === "durduruluyor";
            durdur.onclick = ozetIptalEt;
            bas.appendChild(durdur);
        }
        /* TAMAMINI TARA: çok büyük tabloda özet örneklemden sonra durur (ölçüler örneklemden; kategorik değerler, takvim ve kesin
           ölçüler tablonun tamamından). Kalan ölçülerin tablonun tamamından hesaplanması isteğe bağlıdır. */
        if (oz_ && !oz_.kismi && orn_ && orn_.kolon) {
            const tamB = elYap("button", "dg-toplu-btn kts-ozet-tam", "Tamamını Tara");
            tamB.type = "button";
            tamB.disabled = is_.durum === "calisiyor";
            tamB.title = "«Yaklaşık» işaretli kolonların ortalama, sapma, yüzdelik ve farklı değer sayısı da tablonun tamamından hesaplanır; çok büyük tabloda saatler sürebilir";
            tamB.onclick = () => { tamB.disabled = true; k.ozetIstendi = 1; istek("ozet", { tablo: t.ad, zorla: 1, tam: 1 }); };
            bas.appendChild(tamB);
        }
        const yeniden = elYap("button", "dg-toplu-btn kts-ozet-yeniden", t.ozet ? "Yeniden Hesapla" : "Özeti Hesapla");
        yeniden.type = "button";
        yeniden.disabled = is_.durum === "calisiyor" || eksik_.length > 0;
        yeniden.title = eksik_.length ? "Önce şunları verin: " + eksik_.join(", ") : "Çok büyük tabloda satır sayısı, boş oranı, en küçük / en büyük, kategorik değerler ve tarih takvimi tablonun tamamından (kesin); ortalama, sapma, yüzdelik ve farklı değer sayısı hızlı taramadan («Yaklaşık») gelir. Onlar da kesin olsun isterseniz hesap bitince «Tamamını Tara»";
        /* «Yeniden Hesapla» baştan hesaplar (zorla). «Özeti Hesapla» (özet yokken) ÖNCE bu tablonun Dataiku'da süren ya da o arada
           bitmiş özet işini arar ve ona bağlanır; yoksa hesabı başlatır. (Zorla başlatmak süren işi durdururdu.) */
        yeniden.onclick = () => { yeniden.disabled = true; k.ozetIstendi = 1; istek("ozet", t.ozet ? { tablo: t.ad, zorla: 1 } : { tablo: t.ad }); };
        bas.appendChild(yeniden);
        el.appendChild(bas);
        /* ÖN FİLTRE: özet hangi filtreyle hesaplandı (sunucudan). Filtre özetten SONRA değiştiyse özet eski filtresiyle durur ve
           bunu söyler (kendiliğinden yeniden hesaplanmaz: hesap pahalı olabilir). */
        /* YENİ KOLONLAR özetten sonra değiştiyse (eklendi, silindi, tanımı değişti) özet o kolonlar için eskidir */
        if (oz_ && oz_.turet_guncel === false) {
            const yr_ = elYap("div", "kts-ozet-kaynak kts-ozet-turet");
            const c_ = elYap("span", "kts-cip sari kts-ozet-turet-eski", "Yeni kolonlar değişti: yeniden hesaplayın");
            c_.title = "Özet yeni kolonların önceki tanımlarıyla hesaplandı; yeni kolonların özeti ve onlara bakan ön filtre için yeniden hesaplayın";
            yr_.append(elYap("b", "", "Yeni kolonlar"), c_);
            el.appendChild(yr_);
        }
        if (oz_ && (oz_.filtre_metin || oz_.filtre_guncel === false || oz_.filtre_uygulanmadi)) {
            const fr_ = elYap("div", "kts-ozet-kaynak kts-ozet-filtre");
            fr_.appendChild(elYap("b", "", "Ön filtre"));
            const fc_ = elYap("span", "kts-cip " + (oz_.filtre_metin ? "mavi" : "gri") + " kts-filtre-metin", oz_.filtre_metin || "Filtresiz hesaplandı");
            fc_.title = oz_.filtre_metin ? "Bu özet yalnız şu koşulları sağlayan satırlardan hesaplandı: " + oz_.filtre_metin : "Bu özet tablonun bütün satırlarından hesaplandı";
            fr_.appendChild(fc_);
            if (oz_.filtre_uygulanmadi) { const c_ = elYap("span", "kts-cip gri kts-ozet-filtre-yok", "Bu tabloda özete uygulanamadı"); c_.title = "Veritabanı tablosunun özeti veritabanında hesaplanır; ön filtre o hesaba uygulanmaz. Sade tablo ve örneklem filtreyi uygular"; fr_.appendChild(c_); }
            else if (oz_.filtre_guncel === false) { const c_ = elYap("span", "kts-cip sari kts-ozet-filtre-eski", "Ön filtre değişti: yeniden hesaplayın"); c_.title = "Özet önceki ön filtreyle hesaplandı; şimdiki filtre farklı"; fr_.appendChild(c_); }
            el.appendChild(fr_);
        }
        /* TABLO DEĞİŞTİ Mİ: özet hesaplanırkenki parmak iziyle (kolonlar, dosyaların toplam boyutu, dosya sayısı) tablonun
           şimdiki hali karşılaştırılır; tablo OKUNMAZ. Sonuç sunucudan (ozet.iz). Değiştiyse özet geçersizdir. */
        const iz_ = oz_ && oz_.iz;
        if (iz_ && is_.durum !== "calisiyor") {
            const boyutYaz = b_ => { const bir_ = ["bayt", "KB", "MB", "GB", "TB"]; let v = Number(b_), i_ = 0; while (v >= 1024 && i_ < bir_.length - 1) { v /= 1024; i_++; }
                return (i_ ? String(Math.round(v * 100) / 100).replace(".", ",") : ftBinlik(v)) + " " + bir_[i_]; };
            if (iz_.durum === "degisti") {
                const fm = (iz_.farklar || []).map(f_ => f_.ne === "boyut" ? "toplam boyut " + boyutYaz(f_.eski) + " iken " + boyutYaz(f_.yeni) + " oldu (" + ftBinlik(f_.eski) + " → " + ftBinlik(f_.yeni) + " bayt)"
                    : f_.ne === "dosya" ? "dosya sayısı " + ftBinlik(f_.eski) + " iken " + ftBinlik(f_.yeni) + " oldu"
                    : [(f_.eklenen || []).length ? "eklenen kolon: " + f_.eklenen.join(", ") : "", (f_.cikan || []).length ? "çıkan kolon: " + f_.cikan.join(", ") : "", (f_.tip || []).length ? "tipi değişen kolon: " + f_.tip.join(", ") : ""].filter(Boolean).join("; "));
                const u_ = iskBulgu("", "Tablo değişti: kolon özeti geçersiz", "Özet hesaplandıktan sonra " + fm.join("; ") + ". Dil modeli yorumu ve açıklamalar eski özete dayanmasın diye kapalı. «Yeniden Hesapla»ya basın.");
                u_.classList.add("kts-ozet-iz-degisti");
                el.appendChild(u_);
            } else {
                const d_ = elYap("div", "kts-ozet-kaynak kts-ozet-iz");
                d_.appendChild(elYap("b", "", "Tablonun durumu"));
                if (iz_.durum === "ayni") {
                    const c_ = elYap("span", "kts-cip yesil", "Özetten beri değişmedi");
                    c_.title = iz_.devralindi ? "Özet, tablonun parmak izi saklanmaya başlamadan önce hesaplanmıştı; parmak izi bu denetimde alındı ve sonraki değişiklikler buna göre yakalanır"
                        : "Kolonlar, dosyaların toplam boyutu ve dosya sayısı özet hesaplanırkenkiyle aynı; özet yeniden hesaplanmadan kullanılır";
                    d_.appendChild(c_);
                    if (iz_.boyut !== null && iz_.boyut !== undefined) d_.appendChild(elYap("span", "kts-cip gri", boyutYaz(iz_.boyut)));
                    if (iz_.dosya !== null && iz_.dosya !== undefined) d_.appendChild(elYap("span", "kts-cip gri", ftBinlik(iz_.dosya) + " dosya"));
                } else {
                    const c_ = elYap("span", "kts-cip gri", "Değişim denetlenemedi");
                    c_.title = "Tablonun değişip değişmediği anlaşılamadı" + (iz_.neden ? ": " + iz_.neden : "") + ". Tablo değiştiyse «Yeniden Hesapla»ya basın";
                    d_.appendChild(c_);
                }
                const z_ = elYap("span", "kts-cip gri", tarihSaat(iz_.zaman)); z_.title = "Son denetim";
                d_.appendChild(z_);
                el.appendChild(d_);
            }
        }
        if (is_.durum === "calisiyor" && !adimCanli_) { k.ozetIsNot = elYap("div", "gl-not kts-is", isMetni()); el.appendChild(k.ozetIsNot); }
        /* HESAP ADIMLARI: her adımın durumu, ilerlemesi ve süresi (yavaşlığın nerede olduğu buradan görünür). İş sürerken
           canlı; bittikten sonra da kalır. */
        const adimlar_ = (oz_ && oz_.adimlar) || [];
        if (adimlar_.length) {
            const ab = elYap("div", "kts-alt-bas kts-ozet-adim-bas");
            const sb_ = elYap("span", "kts-ozet-bilgi kts-ozet-sure", adimSure());
            if (adimCanli_) k.ozetIsNot = sb_;          /* iş sürerken süre burada, yerinde güncellenir (bölüm yeniden kurulmaz) */
            ab.append(elYap("b", "", "Hesap Adımları"), sb_);
            k.ozetHaberEl = elYap("span", "kts-cip sari kts-ozet-haber", "");
            k.ozetHaberEl.title = "İş çalışırken 20 saniyede bir ilerleme yazar. Yazmıyorsa durmuş olabilir: Dataiku'da Jobs ekranından işin günlüğüne bakın. Durmuşsa «Hesabı İptal Et»e basın; hızlı tarama bittiyse o ana kadarki özet kalır";
            const hs_ = is_.durum === "calisiyor" ? Number(oz_.haber_sn || 0) : 0;
            k.ozetHaberEl.hidden = !hs_;
            k.ozetHaberEl.textContent = hs_ ? "İşten " + sureDir(hs_) + " haber gelmiyor" : "";
            ab.appendChild(k.ozetHaberEl);
            if (is_.durum === "calisiyor") {
                const ai_ = elYap("button", "islem-iptal kts-is-iptal kts-ozet-adim-iptal", is_.asama === "durduruluyor" ? "İptal ediliyor" : "Hesabı İptal Et");
                ai_.type = "button"; ai_.title = ozetIptalIpucu(); ai_.disabled = is_.asama === "durduruluyor"; ai_.onclick = ozetIptalEt;
                ab.appendChild(ai_);
            }
            /* SPARK KAYNAĞI: iş kaç yürütücü / çekirdekle çalışıyor (süre çekirdek sayısıyla ters orantılı) */
            const ky = oz_.kaynak;
            let kaynakEl = null;
            if (ky && ky.cekirdek) {
                const parca = ["Toplam " + ftBinlik(ky.cekirdek) + " çekirdek"];
                if (ky.yerel) parca.push("Tek makine (yerel kip)");
                else if (ky.yurutucu !== null && ky.yurutucu !== undefined) parca.push(ftBinlik(ky.yurutucu) + " yürütücü" + (ky.yurutucu_cekirdek ? " × " + ftBinlik(ky.yurutucu_cekirdek) + " çekirdek" : ""));
                if (ky.yurutucu_bellek && !ky.yerel) parca.push("Yürütücü belleği " + ky.yurutucu_bellek);
                if (ky.dinamik) parca.push("Kaynak işe göre değişiyor" + (ky.dinamik_en_cok ? " (en çok " + ftBinlik(ky.dinamik_en_cok) + " yürütücü)" : ""));
                if (ky.dosya) parca.push(ftBinlik(ky.dosya) + " dosya");
                if (ky.surum) parca.push("Spark " + ky.surum);
                kaynakEl = elYap("div", "kts-ozet-kaynak");
                kaynakEl.appendChild(elYap("b", "", "Spark Kaynağı"));
                parca.forEach(x => kaynakEl.appendChild(elYap("span", "kts-cip gri", x)));
                kaynakEl.appendChild(elYap("span", "kts-ozet-bilgi", "Süreyi çekirdek sayısı belirler."));
            }
            const ADIM_DURUM = { bitti: ["yesil", "Bitti"], calisiyor: ["mavi", "Çalışıyor"], atlandi: ["gri", "Atlandı"], durduruldu: ["gri", "Durduruldu"] };
            const sar = elYap("div", "kts-isk-sar kts-ozet-adim-sar");
            const tb = elYap("table", "dg-tablo kts-ozet-adim-tablo"), hr = elYap("tr"), gv = elYap("tbody");
            /* KAPSAM sütunu (yalnız hızlı tarama yapılan özette): her adımın tablonun ne kadarını okuduğu. Aynı ölçünün iki adımı
               olabilir: biri hızlı taramadan (bitti), biri tablonun tamamından (tam tarama istenmediyse atlandı). */
            const kapsamVar = adimlar_.some(a => a.kapsam === "hizli");
            const KAPSAM = { hazirlik: "Hazırlık", hizli: "Hızlı tarama", tam: oz_ && oz_.filtre_metin ? "Süzülen satırların tamamı" : "Tablonun tamamı" };
            ["Adım"].concat(kapsamVar ? ["Kapsam"] : [], ["Durum", "İlerleme", "Süre"]).forEach(b_ => hr.appendChild(elYap("th", "", b_)));
            const thd = elYap("thead"); thd.appendChild(hr);
            k.ozetAdimHucre = {};
            adimlar_.forEach(a => {
                const tr_ = elYap("tr"), td2 = elYap("td", "");
                const ad_ = ADIM_DURUM[a.durum] || ["gri", "Bekliyor"];
                td2.appendChild(elYap("span", "kts-cip " + ad_[0], ad_[1]));
                const td3 = elYap("td", "kts-ozet-adim-ilerleme", ""), td4 = elYap("td", "kts-ozet-adim-sure", "");
                const td1 = elYap("td", "gl-dg-kolon", a.ad);
                if (a.not && !a.bilerek) td1.appendChild(elYap("div", "kts-ozet-adim-not", "Neden: " + a.not + ". Hesap kalan adımlarla sürer."));
                tr_.append.apply(tr_, [td1].concat(kapsamVar ? [elYap("td", "kts-ozet-adim-kapsam", KAPSAM[a.kapsam] || "")] : [], [td2, td3, td4]));
                gv.appendChild(tr_);
                adimHucreYaz(a, { il: td3, su: td4 });
                if (a.kod) k.ozetAdimHucre[a.kod] = { il: td3, su: td4 };
            });
            tb.append(thd, gv); sar.appendChild(tb);
            el.appendChild(ab);
            if (kaynakEl) el.appendChild(kaynakEl);
            el.appendChild(sar);
        }
        /* ÖRNEKLEMİN DAĞILIMI: örneklem dönem / segment kolonlarına göre seçildiyse her dönemden ve segmentten tabloda ve
           örneklemde kaç satır olduğu (sayılar sunucudan; dosya haritasından kesin). */
        const kt_ = orn_ && orn_.katman;
        if (kt_) {
            const kb_ = elYap("div", "kts-alt-bas kts-katman-bas");
            /* (örneklem veri seti kimlik bazlıysa iki ayrı örneklem vardır: bu tablo ÖZETİN hızlı örneklemini anlatır) */
            kb_.append(elYap("b", "", "Hızlı Taramanın Dağılımı"), elYap("span", "kts-ozet-bilgi", ftBinlik(kt_.toplam_dosya) + " dosyadan " + ftBinlik(kt_.dosya) + " dosya; " + ftBinlik(kt_.satir) + " satır."
                + (kt_.eksik_hucre ? " " + ftBinlik(kt_.eksik_hucre) + " dönem ve segment bileşiminin dosyası kalmadığı için hedeflenen paya ulaşılamadı." : "")));
            el.appendChild(kb_);
            const kutu_ = elYap("div", "kts-katman-kutu");
            [["donem", "Dönem" + (kt_.donem_kolon ? " (" + kt_.donem_kolon + ")" : "")], ["segment", "Segment" + ((kt_.segment_kolon || []).length ? " (" + kt_.segment_kolon.join(" / ") + ")" : "")]].forEach(d_ => {
                const liste = kt_[d_[0]];
                if (!liste || !liste.length) return;
                const sar = elYap("div", "kts-isk-sar kts-isk-ay-sar kts-katman-sar");
                const tb = elYap("table", "dg-tablo kts-isk-ay kts-katman-tablo kts-katman-" + d_[0]);
                const hr = elYap("tr");
                [d_[1], "Tablodaki Satır", "Taranan Satır", "Taranan Oran"].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
                const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
                const gv = elYap("tbody");
                liste.forEach(r_ => {
                    const tr_ = elYap("tr", r_[2] ? "" : "kts-katman-yok");
                    tr_.append(elYap("td", "", r_[0]), elYap("td", "", ftBinlik(r_[1])), elYap("td", "", ftBinlik(r_[2])), elYap("td", "", r_[1] ? ftOran(r_[2] / r_[1]) : ftOran(0)));
                    gv.appendChild(tr_);
                });
                tb.appendChild(gv); sar.appendChild(tb); kutu_.appendChild(sar);
            });
            el.appendChild(kutu_);
        } else if (orn_ && orn_.katman_hata) el.appendChild(iskBulgu("bilgi", "Hızlı tarama dönem / segmente göre seçilemedi", "Dosya listesine eşit aralıklarla yayılmış seçim kullanıldı. Neden: " + orn_.katman_hata));
        if (sparkAyrinti) {
            /* SPARK HATASI: kısa nedeni notta / başlıkta yazar; tamamı (Dataiku işinin hata satırları ve veri setinin
               depo bilgisi) düğmeyle açılır, kopyalanabilir. */
            const sb = elYap("div", "gl-olcum-uyari bilgi kts-bulgu kts-spark-hata");
            sb.append(elYap("b", "", "Spark işi çalıştırılamadı"), elYap("span", "", (sparkNeden ? sparkNeden + " " : "") + (is_.durum === "calisiyor" ? "Bu yüzden tablo webapp tarafından baştan sona okunuyor" : "Bu yüzden tablo webapp tarafından baştan sona okundu")
                + "; bu yol büyük tabloda çok yavaştır. " + (sparkNeden ? "" : "Hatanın tamamı aşağıda açılır; ") + "Neden giderilince «Yeniden Hesapla» özeti Spark ile hesaplar."));
            const ab_ = elYap("button", "dg-toplu-btn kts-spark-ayrinti-btn", g_.sparkAcik ? "Hatanın Ayrıntısını Gizle" : "Hatanın Ayrıntısını Göster");
            ab_.type = "button";
            ab_.onclick = () => { g_.sparkAcik = !g_.sparkAcik; ozetCiz(t, k); };
            el.append(sb, ab_);
            if (g_.sparkAcik) {
                const pre = elYap("pre", "kts-adim-sql kts-spark-ayrinti", sparkAyrinti);
                pre.tabIndex = 0;
                const kop = elYap("button", "dg-toplu-btn kts-adim-sql-kopyala kts-spark-kopyala", "Hatayı Kopyala");
                kop.type = "button";
                kop.onclick = () => {
                    const bitti = ok => { kop.textContent = ok ? "Kopyalandı" : "Kopyalanamadı; metni seçip kopyalayın"; setTimeout(() => { kop.textContent = "Hatayı Kopyala"; }, 2500); };
                    try { navigator.clipboard.writeText(sparkAyrinti).then(() => bitti(true), () => bitti(false)); } catch (e) { bitti(false); }
                };
                el.append(pre, kop);
            }
        }
        if (is_.durum === "durduruldu") el.appendChild(elYap("div", "gl-not kts-ozet-durduruldu", "Hesap iptal edildi." + (t.ozet ? " Aşağıdaki özet önceki hesaptan." : " «Özeti Hesapla» ile yeniden başlatabilirsiniz.")));
        if (is_.durum === "hata") {
            const h_ = elYap("div", "gl-olcum-uyari kts-is-hata");
            h_.append(elYap("b", "", "Kolon özeti hesaplanamadı"), elYap("span", "", is_.hata || ""));
            el.appendChild(h_);
            if (is_.surec) {
                /* Spark WEBAPP İÇİNDE çalıştırılamadı: Dataiku işi kendiliğinden AÇILMADI. Hatanın tamamı açık durur;
                   kullanıcı isterse aynı hesabı Dataiku işi olarak başlatır. */
                const sn_ = elYap("div", "gl-olcum-uyari bilgi kts-bulgu kts-surec-not");
                sn_.append(elYap("b", "", "Dataiku işi açılmadı"), elYap("span", "", "Hatanın tamamı aşağıda. «Dataiku İşiyle Hesapla» aynı hesabı Dataiku işi olarak çalıştırır."));
                const ib_ = elYap("button", "dg-toplu-btn kts-surec-is-btn", "Dataiku İşiyle Hesapla");
                ib_.type = "button";
                ib_.onclick = () => { ib_.disabled = true; k.ozetIstendi = 1; istek("ozet", { tablo: t.ad, zorla: 1, yol: "is" }); };
                el.append(sn_, ib_);
                if (is_.ayrinti) { const pre_ = elYap("pre", "kts-adim-sql kts-spark-ayrinti kts-surec-ayrinti", is_.ayrinti); pre_.tabIndex = 0; el.appendChild(pre_); }
            }
        }
        if (!var_ || g_.ozetKapali) return;
        el.appendChild(govde_);
        const grupBas = (baslik, adet, not_) => {
            const gb = elYap("div", "kts-ozet-grup-bas");
            gb.append(elYap("b", "", baslik), elYap("span", "kts-ozet-grup-sayi", ftBinlik(adet) + " kolon" + (not_ ? " · " + not_ : "")));
            return gb;
        };
        const cipListe = rs => { const l_ = elYap("div", "kts-ozet-bos-liste"); rs.forEach(r => l_.appendChild(elYap("span", "kts-cip gri", r.ad))); return l_; };
        const GRUP_NOT = { kategorik: "en çok " + ftBinlik(veri.kategori_tekil || 250) + " farklı değeri olan kolonlar; tam sayı kodları da kategoriktir",
                           kimlik: "numara / kimlik niteliğinde; ortalama, sapma ve yüzdelikler hesaplanmaz, dil modeline de gitmez" };
        const govdeCiz_ = () => {
            govde_.textContent = "";
            const q = (g_.ozetAra || "").trim().toLocaleLowerCase("tr");
            const uyan = satirlar.filter(r => !q || r.ad.toLocaleLowerCase("tr").includes(q));
            ozetTaban = { satir: Number((t.ozet || {}).satir || 0), ornek: Number(((t.ozet || {}).ornek || {}).satir || 0) };
            OZET_GRUP.forEach(g => {
                const rs = uyan.filter(r => ozetDolu(r) && (g.sec ? g.sec(r.ozet) : r.ozet.tur === g.tur));
                if (!rs.length) return;
                const kutu = elYap("div", "kts-ozet-grup kts-ozet-" + g.sinif);
                kutu.appendChild(grupBas(g.baslik, rs.length, GRUP_NOT[g.tur]));
                if (g.tur === "metin") {
                    const aday = rs.filter(r => r.ozet.metin_turu === "serbest").map(r => r.ad);
                    if (aday.length) { const u_ = iskBulgu("ornek", "Dil işleme adayı " + ftBinlik(aday.length) + " kolon", aday.join(", ") + ". Bu kolonlarda serbest yazı var (ortalama kelime sayısı yüksek); içlerinden ayrıca değişken üretilebilir.");
                        u_.classList.add("kts-ozet-aday"); kutu.appendChild(u_); }
                }
                const sar = elYap("div", "kts-ozet-sar");
                sar.tabIndex = 0;
                sar.setAttribute("aria-label", gorunenAd(t) + " tablosunun " + g.baslik.toLocaleLowerCase("tr") + " özeti");
                const tb = elYap("table", "dg-tablo kts-ozet-tablo");
                const hr = elYap("tr");
                const kolonlar_ = g.kolonlar.filter(c => !c[2] || c[2](rs));      /* koşullu sütunlar */
                ["Kolon"].concat(kolonlar_.map(x => x[0])).forEach(b_ => hr.appendChild(elYap("th", "", b_)));
                const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
                const gv = elYap("tbody");
                rs.forEach(r => {
                    const tr_ = elYap("tr");
                    const tdAd = elYap("td", "kts-ozet-kolon", r.ad);
                    if (r.ozet.ornekten || r.ozet.yuzdelik_ornekten) {
                        const kesin_ = (r.ozet.kesin || []).map(x => ({ bos: "boş oranı", min: "en küçük", max: "en büyük" })[x]).filter(Boolean);
                        const c_ = elYap("span", "kts-cip mavi kts-ozet-ornek-cip", r.ozet.ornekten ? "Yaklaşık" : "Yüzdelikler yaklaşık");
                        c_.title = r.ozet.ornekten ? "Bu kolonun ölçüleri hızlı taramadan (tablonun bir bölümünden)" + (kesin_.length ? "; " + kesin_.join(", ") + " tablonun tamamından (kesin)" : "") + ". Tablonun tamamı taranınca kesin değerle değişir."
                            : "Diğer ölçüler tablonun tamamından; yüzdelikler ve medyan şimdilik hızlı taramadan";
                        tdAd.append(" ", c_);
                    }
                    tr_.appendChild(tdAd);
                    let detay = null;
                    const detayCiz = () => {
                        if (detay) { detay.remove(); detay = null; }
                        if (!g_.dagilimAcik[r.ad]) return;
                        detay = elYap("tr", "kts-dag-satir");
                        const td = elYap("td", "");
                        td.colSpan = kolonlar_.length + 1;
                        td.appendChild(dagilimKutusu(r.ad, g_.dagilim[r.ad]));
                        detay.appendChild(td);
                        tr_.after(detay);
                    };
                    let tdetay = null;
                    const takvimCiz = () => {
                        if (tdetay) { tdetay.remove(); tdetay = null; }
                        if (!g_.takvimAcik[r.ad]) return;
                        tdetay = elYap("tr", "kts-dag-satir kts-takvim-satir");
                        const td = elYap("td", "");
                        td.colSpan = kolonlar_.length + 1;
                        td.appendChild(takvimKutusu(r.ad, g_.takvim[r.ad], g_, takvimCiz));
                        tdetay.appendChild(td);
                        tr_.after(tdetay);
                    };
                    kolonlar_.forEach(c => {
                        const v = c[1](r.ozet);
                        if (v && typeof v === "object" && v.dugme) {
                            const td = elYap("td", ""), b_ = elYap("button", "dg-toplu-btn kts-dag-btn", g_.dagilimAcik[r.ad] ? "Değerleri Gizle" : "Değerleri Gör");
                            b_.type = "button";
                            b_.title = "Bu kolonun bütün değerleri, satır sayıları ve oranları";
                            b_.onclick = () => {
                                g_.dagilimAcik[r.ad] = !g_.dagilimAcik[r.ad];
                                b_.textContent = g_.dagilimAcik[r.ad] ? "Değerleri Gizle" : "Değerleri Gör";
                                if (g_.dagilimAcik[r.ad] && !(g_.dagilim[r.ad] && g_.dagilim[r.ad].durum === "hazir")) {
                                    g_.dagilim[r.ad] = { durum: "yukleniyor" };
                                    istek("dagilim", { tablo: t.ad, kolon: r.ad }).then(j => {
                                        g_.dagilim[r.ad] = j && j.tamam && j.dagilim ? { durum: "hazir", veri: j.dagilim } : { durum: "hata", hata: (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi." };
                                        if (tr_.isConnected) detayCiz();
                                    });
                                }
                                detayCiz();
                            };
                            td.appendChild(b_); tr_.appendChild(td);
                        }
                        else if (v && typeof v === "object" && v.takvim) {
                            const td = elYap("td", ""), b_ = elYap("button", "dg-toplu-btn kts-takvim-btn", g_.takvimAcik[r.ad] ? "Takvimi Gizle" : "Takvimi Gör");
                            b_.type = "button";
                            b_.title = "Yıl, ay ve gün başına satır sayıları; eksik aylar";
                            b_.onclick = () => {
                                g_.takvimAcik[r.ad] = !g_.takvimAcik[r.ad];
                                b_.textContent = g_.takvimAcik[r.ad] ? "Takvimi Gizle" : "Takvimi Gör";
                                if (g_.takvimAcik[r.ad] && !(g_.takvim[r.ad] && g_.takvim[r.ad].durum === "hazir")) {
                                    g_.takvim[r.ad] = { durum: "yukleniyor" };
                                    istek("takvim", { tablo: t.ad, kolon: r.ad, sessiz: 1 }).then(j => {
                                        g_.takvim[r.ad] = j && j.tamam && j.takvim ? { durum: "hazir", veri: j.takvim } : { durum: "hata", hata: (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi." };
                                        if (tr_.isConnected) takvimCiz();
                                    });
                                }
                                takvimCiz();
                            };
                            td.appendChild(b_); tr_.appendChild(td);
                        }
                        else if (v && typeof v === "object") { const td = elYap("td", v.duz ? "" : v.mavi ? "kts-ozet-mavi" : "kts-ozet-yok", v.duz || v.mavi || v.gri); td.title = v.ipucu || ""; tr_.appendChild(td); }
                        else if (v === "" || v === null || v === undefined) { const td = elYap("td", "kts-ozet-yok", "-"); td.title = r.ozet.hata ? "Hesaplanamadı: " + r.ozet.hata : "Bu ölçü bu kolonda hesaplanamadı"; tr_.appendChild(td); }
                        else tr_.appendChild(elYap("td", "", v));
                    });
                    gv.appendChild(tr_);
                    if (g_.dagilimAcik[r.ad]) setTimeout(() => { if (tr_.isConnected) detayCiz(); }, 0);
                    if (g_.takvimAcik[r.ad]) setTimeout(() => { if (tr_.isConnected) takvimCiz(); }, 0);
                });
                tb.appendChild(gv);
                sar.appendChild(tb);
                kutu.appendChild(sar);
                govde_.appendChild(kutu);
            });
            /* hesap sürerken ölçüleri HENÜZ GELMEMİŞ kolonlar */
            const bekleyen_ = uyan.filter(r => r.ozet && r.ozet.bekliyor);
            if (bekleyen_.length) {
                const kutu = elYap("div", "kts-ozet-grup kts-ozet-bekleyen");
                kutu.append(grupBas("Ölçüleri Bekleyen Kolonlar", bekleyen_.length, "hesap sürüyor; değerleri gelince yukarıdaki tablolara geçer"), cipListe(bekleyen_));
                govde_.appendChild(kutu);
            }
            const bos_ = uyan.filter(r => r.ozet && !r.ozet.bekliyor && !ozetDolu(r));
            if (bos_.length) {
                const kutu = elYap("div", "kts-ozet-grup kts-ozet-bos");
                kutu.append(grupBas("Tamamı Boş Kolonlar", bos_.length, "tabloda hiç dolu değer yok; hesaplanacak ölçü yok"), cipListe(bos_));
                govde_.appendChild(kutu);
            }
            const yok_ = uyan.filter(r => !r.ozet);
            if (yok_.length) {
                const kutu = elYap("div", "kts-ozet-grup kts-ozet-ozetsiz");
                kutu.append(grupBas("Özeti Olmayan Kolonlar", yok_.length, "özet hesaplandıktan sonra eklenmiş; «Yeniden Hesapla»ya basın"), cipListe(yok_));
                govde_.appendChild(kutu);
            }
            if (!uyan.length) govde_.appendChild(elYap("div", "gl-not kts-ozet-uyan-yok", "Aramaya uyan kolon yok."));
        };
        govdeCiz_();
    };

    /* ---- KOLON AÇIKLAMALARI.
       Her kolonda: SÖZLÜKTEKİ metin (sözlük seçildiyse; değişmez, hep görünür) ve yanında AÇIKLAMA (dil modelinin
       sözlüğü esas alıp düzenlediği ya da sözlük yoksa kendi yorumu; elle de yazılır). Kullanıcı kolona NOT yazıp
       o kolonu tek başına YENİDEN YAZDIRIR (notlar birikir), beğenince ONAYLAR. Onaylı açıklamaya dil modeli ve
       sözlük dokunmaz. Sayılar ve durumlar sunucudan gelir. ---- */
    const KAYNAK_SINIF = { elle: "kts-k-elle", sozluk: "kts-k-sozluk", "dil modeli": "kts-k-dm", iyilestirme: "kts-k-dm", tablo: "kts-k-dm" };
    /* KOLON AÇIKLAMASI ZORUNLUDUR (sunucu: kaynak_sayfa.aciklama_durumu): «eksik» sayılan kolonun nedeni r.eksik'te gelir
       ("yok" | "gecersiz" | "onay"). Eksik kolon varken «Tanımlar» onaylanamaz, baz tabloya giren eksik kolon baz tabloyu durdurur. */
    const eksikYazi = (liste, adlar, enCok) => (liste || []).slice(0, enCok).map(e => e.kolon + " (" + String((adlar || {})[e.neden] || e.neden).toLocaleLowerCase("tr") + ")").join(", ");
    /* «Eksikleri göster»: tablonun sekmesinde açıklama tablosu yalnız eksik kolonlarla süzülür ve görünür yere kaydırılır */
    const eksikGoster = ad => {
        Object.assign(gor(ad), { zorunlu: true, eksik: false, bekleyen: false, ara: "", sayfa: 0 });
        const git = () => { const k_ = kartlar[ad]; if (!k_) return; if (kol[ad]) tabloCiz(ad); const h_ = k_.acikGovde && !k_.acikGovde.hidden && k_.acikGovde.getClientRects().length ? k_.acikGovde : k_.onayBar.tanim; if (h_ && h_.scrollIntoView) h_.scrollIntoView({ block: "center" }); };
        if (secili !== ad) { sekmeSec(ad); setTimeout(git, 0); } else git();
    };
    /* SÖZLÜKTE OLMAYAN TANIMLAR: sözlüğe dokunulmaz; sözlükte geçerli metni olmayan kolonların buradaki açıklamaları
       dosya olarak indirilir (sözlüğü sahibi günceller). Satırlar ekrandaki kolon listesinden gelir. */
    const sozlukDisi = ad => (kol[ad] || []).filter(r => !r.sozluk || r.sozluk_uyari);
    const sozlukDisiIndir = t => {
        const hucre = v => '"' + String(v === null || v === undefined ? "" : v).replace(/"/g, '""') + '"';
        const satirlar = [["Tablo", "Kolon", "Tip", "Açıklama", "Açıklamanın Kaynağı", "Durum"]].concat(sozlukDisi(t.ad).map(r =>
            [kisaAd(t), r.ad, r.tur || "", r.metin || "", r.kaynak ? (veri.kaynak_adi[r.kaynak] || r.kaynak) : "", !r.metin ? "Açıklama yok" : r.eksik === "gecersiz" ? "Açıklama geçersiz" : r.onay ? "Onaylı" : "Onay bekliyor"]));
        ttIndir(new Blob(["\ufeff" + satirlar.map(x => x.map(hucre).join(";")).join("\r\n")], { type: "text/csv;charset=utf-8" }),
                kisaAd(t).replace(/[^A-Za-z0-9_ğüşıöçĞÜŞİÖÇ-]+/g, "_") + "_sozlukte_olmayan_tanimlar.csv");
    };
    /* SÖZLÜK DOSYALARI: sözlük bir Dataiku veri seti olabileceği gibi projedeki bir klasörde duran .xlsx / .csv de
       olabilir. Dosyalar sunucudan bir kez okunur ve sözlük kutusunun açılır listesinde veri setlerinin altında çıkar. */
    let sozlukDosya = [];
    const sozlukDosyaYukle = tazele => fetch(getWebAppBackendUrl("kaynak_islem"), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ oturum_id: OTURUM_ID, islem: "sozluk_dosyalari", tazele: !!tazele })
    }).then(r => r.json()).catch(() => null).then(j => {
        if (kapandi) return;
        sozlukDosya = (j && j.tamam && j.dosyalar) || [];
        Object.keys(kartlar).forEach(ad => { const c_ = kartlar[ad].sozlukCombo; if (c_) c_.tazele(); });
    });
    const acikBasCiz = (t, el, k) => {
        /* Sözlük açılır listesi BİR KEZ kurulur (yeniden çizimde yazılan değer kaybolmasın). */
        if (!k.sozlukKuruldu) {
            k.sozlukKuruldu = true;
            const satir = bolumBas(bolumNo(t, 8), "Kolon Açıklamaları");
            k.sayim = elYap("span", "kts-sayim", "");
            satir.appendChild(k.sayim);
            el.appendChild(satir);
            const sz = elYap("div", "kts-sozluk");
            k.sozlukCombo = comboYap("Bu Tablonun Sözlüğü (İsteğe Bağlı)", () => {}, t.sozluk_gorunen || t.sozluk || "",
                { kaynak: alan.kaynak, zorunlu: false, asagi: true, placeholder: "Veri seti ya da klasördeki Excel / CSV dosyası ara",
                  ek: f => { const y = ftSade(f || ""); return sozlukDosya.filter(d_ => ftSade(d_.gorunen).includes(y)).slice(0, 40).map(d_ => ({ deger: d_.gorunen, not: "klasördeki dosya" })); },
                  ekGecerli: y => { const y_ = ftSade(y || ""); return sozlukDosya.some(d_ => ftSade(d_.gorunen) === y_); } });
            k.sozlukUygula = sutun => {
                const ad_ = k.sozlukCombo.giris.value.trim();
                k.sozlukBtn.disabled = true;
                istek("sozluk_sec", Object.assign({ tablo: t.ad, sozluk: ad_, kolonlar_tablo: t.ad }, sutun ? { aciklama_sutunu: sutun } : {})).then(j => {
                    k.sozlukBtn.disabled = false;
                    if (!(j && j.tamam)) return;
                    /* kutuda sözlüğün sunucudaki adı yazar (yalnız dosya adı yazıldıysa klasörüyle tamamlanır) */
                    const t_ = ((j.alan && j.alan.tablolar) || []).find(x => x.ad === t.ad);
                    if (t_) { k.sozlukCombo.giris.value = t_.sozluk_gorunen || ""; k.sozlukCombo.isaretle(); }
                    tabloCiz(t.ad);
                });
            };
            k.sozlukBtn = elYap("button", "dg-toplu-btn kts-sozluk-btn", "Sözlüğü Uygula");
            k.sozlukBtn.type = "button";
            k.sozlukBtn.onclick = () => k.sozlukUygula("");
            /* TOPLU: onaylanmamış ve elle yazılmamış bütün kolonları dil modeli yazar (sözlük uygulanınca kendiliğinden de başlar) */
            k.oneriBtn = elYap("button", "dg-toplu-btn kts-oneri-btn", "Onaylanmamışları Dil Modeli Yazsın");
            k.oneriBtn.type = "button";
            k.oneriBtn.onclick = () => { k.oneriBtn.disabled = true; istek("oneri", { tablo: t.ad }); };
            k.hepsiOnayBtn = elYap("button", "dg-toplu-btn kts-hepsi-onay", "Hepsini Onayla");
            k.hepsiOnayBtn.type = "button";
            /* süzgeç açıksa YALNIZ listedekiler onaylanır (k.onayListe: tabloCiz yazar); açıklama niteliğinde olmayan metin onaylanmaz */
            k.hepsiOnayBtn.onclick = () => { k.hepsiOnayBtn.disabled = true; istek("onayla", Object.assign({ tablo: t.ad, kolonlar_tablo: t.ad }, k.onayListe ? { kolonlar: k.onayListe } : {})).then(() => tabloCiz(t.ad)); };
            /* AYNI ADLI KOLON başka tabloda açıklandıysa metni buraya getirilir (onaysız gelir; bakıp onaylarsınız) */
            k.ortakBtn = elYap("button", "dg-toplu-btn kts-ortak-getir", "Öteki Tablolardan Getir");
            k.ortakBtn.type = "button";
            k.ortakBtn.onclick = () => { k.ortakBtn.disabled = true; k.ortakMesaj = ""; istek("aciklama_ortak_getir", { tablo: t.ad, kolonlar_tablo: t.ad, sessiz: 1 }).then(j => {
                k.ortakMesaj = j && j.tamam ? ftBinlik(j.getirilen || 0) + " kolonun açıklaması öteki tablolardan getirildi; bakıp onaylayın." : ""; ciz(); tabloCiz(t.ad); }); };
            k.sozlukDisiBtn = elYap("button", "dg-toplu-btn kts-sozluk-disi", "Sözlükte Olmayanları İndir");
            k.sozlukDisiBtn.type = "button";
            k.sozlukDisiBtn.onclick = () => sozlukDisiIndir(veri.tablolar.find(x => x.ad === t.ad) || t);
            /* BÜTÜN KOLONLAR İÇİN YORUM: 01'deki «Dil Modeline Yorumlat» ile aynı iş; kolon yorumları aşağıdaki tabloya gelir */
            k.yorumBtn03 = elYap("button", "dg-toplu-btn kts-yorum-btn", "Dil Modeline Yorumlat");
            k.yorumBtn03.type = "button";
            k.yorumBtn03.onclick = () => yorumIste(t.ad);
            sz.append(k.sozlukCombo.kok, k.sozlukBtn, k.ortakBtn, k.oneriBtn, k.yorumBtn03, k.hepsiOnayBtn, k.sozlukDisiBtn);
            el.appendChild(sz);
            /* SÖZLÜKTEN NE OKUNDU: kolon adları ve açıklamalar hangi sütundan, kim seçti; istenirse açıklama sütunu değiştirilir */
            k.sozlukBilgi = elYap("div", "gl-not kts-sozluk-bilgi");
            k.sozlukMetin = elYap("span", "", "");
            k.sutunSec = document.createElement("select");
            k.sutunSec.className = "kts-sutun-sec";
            k.sutunSec.setAttribute("aria-label", "Sözlükte açıklamaların okunacağı sütun");
            k.sutunSec.onchange = () => { if (k.sutunSec.value) k.sozlukUygula(k.sutunSec.value); };
            k.sozlukBilgi.append(k.sozlukMetin, k.sutunSec);
            k.oneriDurum = elYap("div", "gl-not kts-oneri-durum", "");
            el.append(k.sozlukBilgi, k.oneriDurum, k.acikGovde);       /* açıklama tablosu aynı kartın içinde */
        }
        const s = t.kaynak_sayim || {};
        k.sayim.textContent = ftBinlik(t.aciklamali) + " / " + ftBinlik(t.kolon) + " kolonun açıklaması var; " + ftBinlik(t.onayli || 0) + " tanesi onaylı"
            + (t.aciklamali ? " (sözlükten " + ftBinlik(s.sozluk || 0) + ", elle " + ftBinlik(s.elle || 0) + ", dil modeli " + ftBinlik(s["dil modeli"] || 0)
                + ", sözlük + dil modeli " + ftBinlik(s.iyilestirme || 0) + ")" : "") + ".";
        const oi = t.oneri_is || {};
        k.oneriBtn.disabled = oi.durum === "calisiyor" || !(t.dm_hedef > 0);
        k.oneriBtn.title = !(t.dm_hedef > 0) ? "Dil modelinin yazacağı kolon yok: bütün açıklamalar onaylı ya da elle yazılmış"
            : ftBinlik(t.dm_hedef) + " kolonun açıklamasını dil modeli yazar: sözlükte tanımı olanda onu esas alıp düzenler, olmayanda kendi yorumunu yazar. Onayladıklarınıza ve elle yazdıklarınıza dokunmaz";
        k.bekleyen = (t.aciklamali || 0) - (t.onayli || 0);
        k.hepsiOnayYaz = () => {
            /* kolon listesi geldiyse sayı listeden (süzgeç açıksa yalnız listedekiler); gelmediyse tablonun sayımından */
            const l_ = k.onayListe, sz_ = !!k.onaySuzgecli, n_ = l_ ? l_.length : k.bekleyen;
            k.hepsiOnayBtn.textContent = sz_ ? "Listedekileri Onayla" : "Hepsini Onayla";
            k.hepsiOnayBtn.disabled = n_ <= 0;
            k.hepsiOnayBtn.title = n_ <= 0 ? (sz_ ? "Listede onay bekleyen açıklama yok" : "Onay bekleyen açıklama yok")
                : (sz_ ? "Listedeki " : "Açıklaması olan ") + ftBinlik(n_) + " kolon onaylanır; açıklama niteliğinde olmayan metin onaylanmaz";
        };
        k.hepsiOnayYaz();
        const ortak_ = (t.aciklama_eksik || {}).ortak || 0;
        k.ortakBtn.disabled = ortak_ <= 0;
        k.ortakBtn.title = ortak_ <= 0 ? "Açıklaması olmayan kolonlardan, öteki tablolarda aynı adla açıklanmış olan yok"
            : ftBinlik(ortak_) + " kolonun aynı adlısı öteki tablolarda açıklanmış: metinleri buraya gelir, onaysız kalır. Var olan açıklamaya dokunulmaz";
        const sd_ = kol[t.ad] ? sozlukDisi(t.ad).length : -1;
        k.sozlukDisiBtn.disabled = sd_ <= 0;
        k.sozlukDisiBtn.title = sd_ < 0 ? "Kolonlar getiriliyor" : sd_ === 0 ? "Bütün kolonların sözlükte tanımı var"
            : "Sözlükte tanımı olmayan " + ftBinlik(sd_) + " kolon, buradaki açıklamalarıyla dosyaya yazılır (sözlüğü güncelleyecek kişi için). Sözlüğe dokunulmaz";
        const sb = t.sozluk_bilgi;
        const sbImza = JSON.stringify(sb || 0);
        if (k.sbImza !== sbImza) {
            k.sbImza = sbImza;
            k.sozlukBilgi.hidden = !sb;
            if (sb) {
                k.sozlukMetin.textContent = "Sözlükten okunan: kolon adları «" + sb.ad_sutunu + "», açıklamalar «" + sb.aciklama_sutunu + "» sütunundan ("
                    + (sb.secen === "dil modeli" ? "sütunu dil modeli seçti" : sb.secen === "kullanıcı" ? "sütunu siz seçtiniz" : "sınamadan geçen sütun") + "). "
                    + ftBinlik(t.sozluk_kolon || 0) + " kolonun sözlükte metni var."
                    + ((sb.elenen || []).length ? " Açıklama sayılmayan sütunlar: " + sb.elenen.map(e => e.ad + " (" + e.neden + ")").join("; ") + "." : "")
                    + " Açıklama sütununu değiştir: ";
                k.sutunSec.textContent = "";
                (sb.adaylar || []).concat((sb.elenen || []).map(e => e.ad)).forEach(a_ => { const op = document.createElement("option"); op.value = a_; op.textContent = a_; k.sutunSec.appendChild(op); });
                k.sutunSec.value = sb.aciklama_sutunu;
            }
        }
        k.oneriDurum.className = "gl-not kts-oneri-durum" + (oi.durum === "hata" ? " hata" : "") + (oi.durum === "calisiyor" ? " kts-is" : "");
        k.oneriDurum.textContent = "";
        const oneriMetin_ = oi.durum === "calisiyor" ? "Dil modeli açıklamaları yazıyor. Geçen süre " + sureYaz(oi.sure) + "."
            : oi.durum === "hata" ? "Dil modeli açıklamaları yazamadı: " + (oi.hata || "")
            : oi.durum === "iptal" ? "İptal edildi."
            : oi.durum === "bitti" && oi.hata ? oi.hata
            : k.ortakMesaj || "";
        if (oneriMetin_) k.oneriDurum.appendChild(elYap("span", "kts-is-metin", oneriMetin_));
        if (oi.durum === "calisiyor") k.oneriDurum.appendChild(iptalDugme(t.ad, "oneri", oi));
        k.oneriDurum.hidden = !oneriMetin_;
        /* dil modeli işi bitti: yazdıkları HEMEN görünsün */
        if (k.oneriOnceki === "calisiyor" && oi.durum !== "calisiyor")
            istek("kolonlar", { tablo: t.ad, kolonlar_tablo: t.ad }).then(() => tabloCiz(t.ad));
        k.oneriOnceki = oi.durum || "";
    };

    /* ---- açıklama tablosu (sayfalı). Satır işlemleri (kaydet, yeniden yazdır, onayla ...) YALNIZ o satırı tazeler:
       başka bir satırda yazmakta olduğunuz metin ve odak kaybolmaz. ---- */
    const tabloCiz = ad => {
        const k = kartlar[ad];
        if (!k) return;
        const el = k.acikGovde, g_ = gor(ad);
        el.textContent = "";
        el.hidden = false;
        const hepsi = kol[ad] || [];
        const sozluklu = hepsi.some(r => r.sozluk);
        const yorumlu = hepsi.some(r => r.yorum);           /* dil modeli yorumu alındıysa «Dil Modelinin Yorumu» sütunu çıkar */
        const arac = elYap("div", "kts-tablo-arac");
        const ara_ = document.createElement("input");
        ara_.type = "search"; ara_.className = "gl-ara"; ara_.placeholder = "Kolon adında ya da açıklamada ara"; ara_.value = g_.ara;
        const kutuYap = (sinif, metin, alan_) => {
            const l = elYap("label", sinif, ""), c = document.createElement("input");
            c.type = "checkbox"; c.checked = !!g_[alan_];
            c.onchange = () => { g_[alan_] = c.checked; g_.sayfa = 0; govdeCiz(); };
            l.append(c, document.createTextNode(" " + metin));
            return l;
        };
        const sayac = elYap("span", "gl-dg-gorunen", "");
        const once = elYap("button", "dg-toplu-btn", "Önceki"), sonra = elYap("button", "dg-toplu-btn", "Sonraki");
        once.type = "button"; sonra.type = "button";
        const zk_ = kutuYap("kts-zorunlu-sec", "Yalnız eksikler", "zorunlu");
        zk_.title = "Açıklanmış sayılmayan kolonlar: açıklaması olmayan, açıklaması geçersiz olan ya da dil modelinin yazdığı açıklaması onaylanmamış olan";
        arac.append(ara_, zk_, kutuYap("kts-eksik-sec", "Yalnız açıklaması olmayanlar", "eksik"), kutuYap("kts-bekleyen-sec", "Yalnız onay bekleyenler", "bekleyen"), sayac, once, sonra);
        const sar = elYap("div", "gl-dg-liste kts-tablo-sar");
        el.append(arac, sar);
        const tazeSatir = r => Object.assign(r, (kol[ad] || []).find(x => x.ad === r.ad) || {});
        const satirCiz = (tr_, r) => {
            /* yeniden çizimde not kutusunda yazılan ve odak korunur */
            const eskiNot = tr_.querySelector(".kts-not-giris");
            const notDeger = eskiNot ? eskiNot.value : "", notOdak = !!eskiNot && document.activeElement === eskiNot;
            tr_.textContent = "";
            tr_.className = r.onay ? "kts-onayli" : "";
            const yap = (islem_, ek) => istek(islem_, Object.assign({ tablo: ad, kolon: r.ad, kolonlar_tablo: ad }, ek || {})).then(j => { tazeSatir(r); satirCiz(tr_, r); return j; });
            tr_.append(elYap("td", "gl-dg-kolon", r.ad), elYap("td", "", r.tur || "-"));
            if (sozluklu) {
                /* SÖZLÜKTEKİ METİN: değişmez; açıklama niteliğinde değilse (kod sınar) sarı notla söylenir */
                const tdS = elYap("td", "kts-sozluk-hucre" + (r.sozluk ? "" : " kts-ozet-yok"));
                tdS.appendChild(elYap("div", "kts-sozluk-metin", r.sozluk || "-"));
                if (!r.sozluk) tdS.title = "Sözlükte bu kolon için metin yok";
                if (r.sozluk_uyari) tdS.appendChild(elYap("div", "kts-sozluk-uyari", "Açıklama niteliğinde değil: " + r.sozluk_uyari));
                if (r.sozluk && !r.sozluk_uyari && !r.onay && r.metin !== r.sozluk) {
                    const sk = elYap("button", "dg-toplu-btn kts-sozluk-kullan", "Sözlüktekini Kullan");
                    sk.type = "button"; sk.title = "Açıklama sözlükteki metne döner";
                    sk.onclick = () => { sk.disabled = true; yap("sozluk_kullan"); };
                    tdS.appendChild(sk);
                }
                tr_.appendChild(tdS);
            }
            const tdG = elYap("td", "kts-acik-hucre");
            const giris = document.createElement("textarea");
            giris.className = "kts-acik-giris"; giris.rows = 1; giris.value = r.metin; giris.placeholder = "Açıklama yazın ya da dil modeline yazdırın";
            giris.setAttribute("aria-label", r.ad + " açıklaması");
            giris.disabled = !!r.onay;
            if (r.onay) giris.title = "Onaylı; değiştirmek için önce onayı kaldırın";
            giris.addEventListener("blur", () => {
                const yeni = giris.value.replace(/\s+/g, " ").trim();
                if (yeni === (r.metin || "") || r.onay) return;
                giris.disabled = true;
                yap("aciklama_yaz", { metin: yeni });
            });
            giris.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); giris.blur(); } });
            tdG.appendChild(giris);
            if (!r.onay) {
                /* NOT + YENİDEN YAZDIR: kullanıcının bu kolon için dil modeline söylediği; notlar birikir */
                if ((r.notlar || []).length) {
                    const nl = elYap("div", "kts-notlar");
                    nl.appendChild(elYap("span", "", "Notlarınız: " + r.notlar.map((n_, i_) => (i_ + 1) + ") " + n_).join("  ")));
                    const ns = elYap("button", "dg-toplu-btn kts-not-sil", "Notları Sil");
                    ns.type = "button";
                    ns.onclick = () => { ns.disabled = true; yap("not_sil"); };
                    nl.appendChild(ns);
                    tdG.appendChild(nl);
                }
                const ns_ = elYap("div", "kts-not-satir");
                const ng = document.createElement("input");
                ng.type = "text"; ng.className = "kts-not-giris"; ng.maxLength = 1000; ng.value = notDeger;
                ng.placeholder = "Dil modeline not (isteğe bağlı): ör. bu kod şube türünü gösterir";
                ng.setAttribute("aria-label", r.ad + " için dil modeline not");
                const yb = elYap("button", "dg-toplu-btn kts-kolon-yaz", r.metin ? "Yeniden Yazdır" : "Dil Modeli Yazsın");
                yb.type = "button";
                yb.title = "Yalnız bu kolonun açıklamasını dil modeli yeniden yazar: sözlükteki metni, şu anki açıklamayı ve notlarınızı görür";
                const yazdir = () => {
                    if (yb.disabled) return;
                    yb.disabled = ng.disabled = true; yb.textContent = "Yazılıyor";
                    const not_ = ng.value.trim();
                    ng.value = "";
                    istek("kolon_yaz", { tablo: ad, kolon: r.ad, not: not_, kolonlar_tablo: ad }).then(j => {
                        tazeSatir(r); satirCiz(tr_, r);
                        if (!(j && j.tamam)) { const g2 = tr_.querySelector(".kts-not-giris"); if (g2 && !(r.notlar || []).includes(not_)) g2.value = not_; }
                    });
                };
                yb.onclick = yazdir;
                ng.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); yazdir(); } });
                ns_.append(ng, yb);
                tdG.appendChild(ns_);
                if (notOdak) setTimeout(() => { try { ng.focus(); } catch (e) {} }, 0);
            }
            tr_.appendChild(tdG);
            if (yorumlu) {
                /* DİL MODELİNİN YORUMU: veriye bakarak yazılır; kullanıcı düzenleyebilir (düzenlenen yoruma dil modeli artık
                   dokunmaz; metni boşaltılırsa sonraki yorumlatmada dil modelininki gelir) */
                const tdY = elYap("td", "kts-yorum-hucre"), yg = document.createElement("textarea");
                yg.className = "kts-acik-giris kts-yorum-giris"; yg.rows = 2; yg.value = r.yorum || ""; yg.placeholder = "Yorum yok; kendiniz yazabilirsiniz";
                yg.setAttribute("aria-label", r.ad + " için dil modelinin yorumu");
                yg.addEventListener("blur", () => {
                    const yeni = yg.value.replace(/\s+/g, " ").trim();
                    if (yeni === (r.yorum || "")) return;
                    yg.disabled = true;
                    yap("kolon_yorum_yaz", { metin: yeni });
                });
                tdY.appendChild(yg);
                if (r.yorum_elle) { const e_ = elYap("span", "kts-kaynak kts-k-elle kts-yorum-elle", "Elle düzenlendi"); e_.title = "Dil modeli bu yorumu değiştirmez; metni boşaltırsanız sonraki yorumlatmada dil modelininki gelir"; tdY.appendChild(e_); }
                tr_.appendChild(tdY);
            }
            /* DURUM: kaynak etiketi, onay durumu (yeşil = onaylı, sarı = onay bekliyor, gri = açıklama yok) ve onay düğmesi */
            const tdK = elYap("td", "kts-durum-hucre");
            tdK.appendChild(elYap("span", "kts-kaynak " + (KAYNAK_SINIF[r.kaynak] || "kts-k-yok"), r.kaynak ? (veri.kaynak_adi[r.kaynak] || r.kaynak) : "Açıklama yok"));
            /* (açıklama niteliğinde olmayan metin: kırmızı, onaylanamaz; kod sınar) */
            const gecersiz_ = r.eksik === "gecersiz";
            if (gecersiz_) { const gz_ = elYap("span", "kts-onay-durum gecersiz", "Geçersiz: " + (r.eksik_neden || "açıklama değil")); gz_.title = "Bu metin kolonun ne tuttuğunu anlatmıyor; açıklama sayılmaz. Açıklamayı yazın ya da dil modeline yazdırın"; tdK.appendChild(gz_); }
            else if (r.metin) tdK.appendChild(elYap("span", "kts-onay-durum " + (r.onay ? "onayli" : "bekliyor"), r.onay ? "Onaylı" : "Onay bekliyor"));
            const ob = elYap("button", "dg-toplu-btn kts-onay-btn", r.onay ? "Onayı Kaldır" : "Onayla");
            ob.type = "button";
            ob.disabled = !r.metin || (gecersiz_ && !r.onay);
            ob.title = !r.metin ? "Önce açıklama yazın ya da dil modeline yazdırın" : gecersiz_ && !r.onay ? "Onaylanamaz: metin açıklama niteliğinde değil (" + (r.eksik_neden || "") + ")"
                : r.onay ? "Onay kalkar; açıklama yeniden düzenlenebilir" : "Açıklama onaylanır; dil modeli ve sözlük artık değiştirmez";
            ob.onclick = () => { ob.disabled = true; yap("onayla", { onay: !r.onay }); };
            tdK.appendChild(ob);
            tr_.appendChild(tdK);
        };
        const govdeCiz = () => {
            const q = g_.ara.trim().toLocaleLowerCase("tr");
            const suz = hepsi.filter(r => (!g_.zorunlu || r.eksik) && (!g_.eksik || !r.metin) && (!g_.bekleyen || (r.metin && !r.onay)) && (!q || (r.ad + " " + r.metin + " " + (r.sozluk || "")).toLocaleLowerCase("tr").includes(q)));
            /* TOPLU ONAY: süzgeç açıksa yalnız listedekiler, değilse hepsi (onay bekleyen ve metni geçerli olanlar) */
            const suzgecli = !!(g_.zorunlu || g_.eksik || g_.bekleyen || q);
            k.onayListe = (suzgecli ? suz : hepsi).filter(r => r.metin && !r.onay && r.eksik !== "gecersiz").map(r => r.ad);
            k.onaySuzgecli = suzgecli;
            if (k.hepsiOnayYaz) k.hepsiOnayYaz();
            const sayfaSay = Math.max(1, Math.ceil(suz.length / KAYNAK_SAYFA_BOYU));
            g_.sayfa = Math.min(Math.max(0, g_.sayfa), sayfaSay - 1);
            const dilim = suz.slice(g_.sayfa * KAYNAK_SAYFA_BOYU, (g_.sayfa + 1) * KAYNAK_SAYFA_BOYU);
            sayac.textContent = ftBinlik(suz.length) + " / " + ftBinlik(hepsi.length) + " kolon" + (sayfaSay > 1 ? " · sayfa " + (g_.sayfa + 1) + " / " + sayfaSay : "");
            once.disabled = g_.sayfa <= 0; sonra.disabled = g_.sayfa >= sayfaSay - 1;
            sar.textContent = "";
            if (!dilim.length) { sar.appendChild(elYap("div", "gl-not gl-dg-dilim-bos", hepsi.length ? "Süzgece uyan kolon yok." : "Kolonlar getiriliyor.")); return; }
            const tb = elYap("table", "dg-tablo gl-dg-tablo kts-acik-tablo" + (sozluklu ? " kts-sozluklu" : "") + (yorumlu ? " kts-yorumlu" : ""));
            const hr = elYap("tr");
            ["Kolon", "Tip"].concat(sozluklu ? ["Sözlükteki Açıklama"] : [], ["Açıklama"], yorumlu ? ["Dil Modelinin Yorumu"] : [], ["Durum"]).forEach(b => hr.appendChild(elYap("th", "", b)));
            const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
            const gv = elYap("tbody");
            dilim.forEach(r => { const tr_ = elYap("tr"); satirCiz(tr_, r); gv.appendChild(tr_); });
            tb.appendChild(gv);
            sar.appendChild(tb);
        };
        let bekle = null;
        ara_.oninput = () => { clearTimeout(bekle); bekle = setTimeout(() => { g_.ara = ara_.value; g_.sayfa = 0; govdeCiz(); }, 200); };
        once.onclick = () => { g_.sayfa--; govdeCiz(); };
        sonra.onclick = () => { g_.sayfa++; govdeCiz(); };
        govdeCiz();
    };

    /* ---- BİRLEŞTİRME 1. BÖLÜM: İSKELET, GÖZLEM ARALIĞI VE HEDEF.
       İskelet, baz tablonun satırlarını belirleyen tablodur (her satırı bir gözlem). Kullanıcı tabloyu, anahtar
       kolon(lar)ı, gözlem tarihini, aralığı ve varsa hazır hedefi seçer; «Dil Modeli Önersin» formu doldurur (kaydetmez).
       «Kaydet ve Denetle» planı kaydeder ve sunucu denetler: BÜTÜN SAYILAR SUNUCUDAN gelir. ---- */
    let iskForm = null, iskGerekce = "", iskMesgul = "", iskFormImza = "", iskSonucImza = "";
    const iskK = {};
    const iskBosForm = () => ({ tablo: "", anahtar: [], tarih: "", bicim: "", bas: "", bit: "", hedef: "" });
    const iskPlandan = p_ => ({ tablo: p_.tablo, anahtar: (p_.anahtar || []).slice(), tarih: p_.tarih || "", bicim: p_.bicim || "", bas: p_.bas || "", bit: p_.bit || "", hedef: (p_.hedef && p_.hedef.kolon) || "" });
    const iskPlan = () => ({ tablo: iskForm.tablo, anahtar: iskForm.anahtar.slice(), tarih: iskForm.tarih, bicim: iskForm.bicim, bas: iskForm.bas, bit: iskForm.bit,
                             hedef: iskForm.hedef ? { tur: "hazir", kolon: iskForm.hedef } : { tur: "sonra", kolon: "" } });
    const iskKolonIste = ad => { if (ad && !kol[ad] && !kolIstenen[ad]) { kolIstenen[ad] = 1; istek("kolonlar", { tablo: ad, kolonlar_tablo: ad }); } };
    const iskSec = (secenekler, deger, degisince, kapali) => {
        const sl = document.createElement("select");
        secenekler.forEach(o => { const op = document.createElement("option"); op.value = o[0]; op.textContent = o[1]; sl.appendChild(op); });
        sl.value = deger || "";
        sl.disabled = !!kapali;
        sl.onchange = () => degisince(sl.value);
        return sl;
    };
    const iskAlan = (etiket, kontrol, sinif) => { const l = elYap("label", "kts-isk-alan" + (sinif ? " " + sinif : "")); l.append(elYap("span", "", etiket), kontrol); return l; };
    const iskFormCiz = () => {
        const isk = veri.iskelet || {}, tablolar_ = veri.tablolar || [];
        const kolonlar = (iskForm.tablo && kol[iskForm.tablo]) || null;
        const imza_ = JSON.stringify([tablolar_.map(t => t.ad), iskForm.tablo, kolonlar ? kolonlar.length : -1, iskForm.anahtar, iskForm.tarih, iskForm.hedef, iskForm.bicim, iskMesgul]);
        if (imza_ === iskFormImza) return;
        iskFormImza = imza_;
        const f = iskK.form;
        f.textContent = "";
        const kolSec = [["", kolonlar ? "Kolon seçin" : (iskForm.tablo ? "Kolonlar getiriliyor" : "Önce tabloyu seçin")]]
            .concat((kolonlar || []).map(r => [r.ad, r.ad + ((r.ozet && r.ozet.tur) || r.tur ? " (" + ((r.ozet && r.ozet.tur) || r.tur) + ")" : "")]));
        f.appendChild(iskAlan("İskelet Tablosu", iskSec([["", "Tablo seçin"]].concat(tablolar_.map(t => [t.ad, gorunenAd(t)])), iskForm.tablo, v => {
            iskForm = Object.assign(iskBosForm(), { tablo: v, bas: iskForm.bas, bit: iskForm.bit }); iskGerekce = ""; iskKolonIste(v); iskeletCiz();
        }), "kts-isk-tablo"));
        /* anahtar kolonlar: seçilenler çip olarak; «Kolon ekle» ile eklenir, çipteki × ile çıkarılır */
        const ak = elYap("div", "kts-isk-anahtar");
        iskForm.anahtar.forEach(a_ => {
            const cip = elYap("span", "kts-isk-cip", a_);
            const x_ = elYap("button", "kts-isk-cip-x", "×");
            x_.type = "button"; x_.title = a_ + " kolonunu anahtardan çıkar"; x_.setAttribute("aria-label", x_.title);
            x_.onclick = () => { iskForm.anahtar = iskForm.anahtar.filter(k_ => k_ !== a_); iskeletCiz(); };
            cip.appendChild(x_);
            ak.appendChild(cip);
        });
        ak.appendChild(iskSec([["", kolonlar ? "Kolon ekle" : kolSec[0][1]]].concat(kolSec.slice(1).filter(o => iskForm.anahtar.indexOf(o[0]) < 0 && o[0] !== iskForm.tarih)), "", v => {
            if (v) { iskForm.anahtar.push(v); if (iskForm.hedef === v) iskForm.hedef = ""; iskeletCiz(); }
        }, !kolonlar));
        f.appendChild(iskAlan("Anahtar Kolonlar", ak, "kts-isk-genis"));
        f.appendChild(iskAlan("Gözlem Tarihi Kolonu", iskSec(kolSec.filter(o => iskForm.anahtar.indexOf(o[0]) < 0), iskForm.tarih, v => { iskForm.tarih = v; iskForm.bicim = ""; if (iskForm.hedef === v) iskForm.hedef = ""; iskeletCiz(); }, !kolonlar), "kts-isk-tarih"));
        f.appendChild(iskAlan("Tarih Biçimi", iskSec([["", "Kendiliğinden bulunsun"]].concat(Object.keys(isk.bicimler || {}).map(b_ => [b_, isk.bicimler[b_]])), iskForm.bicim, v => { iskForm.bicim = v; }), "kts-isk-bicim"));
        const tarihGir = (alan_, etiket, sinif) => {
            const g = document.createElement("input");
            g.type = "date"; g.value = iskForm[alan_] || "";
            g.onchange = () => { iskForm[alan_] = g.value; iskSonucCiz(); };
            return iskAlan(etiket, g, sinif);
        };
        f.appendChild(tarihGir("bas", "Gözlem Başlangıcı (Dahil)", "kts-isk-bas"));
        f.appendChild(tarihGir("bit", "Gözlem Bitişi (Dahil)", "kts-isk-bit"));
        f.appendChild(iskAlan("Hazır Hedef Kolonu", iskSec([["", "Hazır hedef yok; sonra kurulacak"]].concat(kolSec.slice(1).filter(o => iskForm.anahtar.indexOf(o[0]) < 0 && o[0] !== iskForm.tarih)), iskForm.hedef, v => { iskForm.hedef = v; iskSonucCiz(); }, !kolonlar), "kts-isk-hedef"));
        iskK.oneriBtn.disabled = !!iskMesgul || !tablolar_.length;
        iskK.oneriBtn.textContent = iskMesgul === "oneri" ? "Dil Modeli Öneriyor" : "Dil Modeli Önersin";
        iskK.kaydetBtn.disabled = !!iskMesgul || !iskForm.tablo || !iskForm.anahtar.length || !iskForm.tarih;
        iskK.kaydetBtn.title = iskK.kaydetBtn.disabled && !iskMesgul ? "Tablo, en az bir anahtar kolon ve gözlem tarihi kolonu seçilmeli" : "Seçimi kaydeder ve iskeleti denetler";
        iskK.gerekce.hidden = !iskGerekce;
        iskK.gerekce.textContent = "";
        if (iskGerekce) iskK.gerekce.append(elYap("b", "", "Dil modelinin önerisi (kaydedilmedi; gözden geçirip «Kaydet ve Denetle»ye basın)"), elYap("span", "", iskGerekce));
    };
    const iskBulgu = (sinif, baslik, metin) => { const u = elYap("div", "gl-olcum-uyari kts-bulgu" + (sinif ? " " + sinif : "")); u.append(elYap("b", "", baslik), elYap("span", "", metin)); return u; };
    const iskSonucCiz = () => {
        const isk = veri.iskelet || {}, dn = isk.denetim, is_ = isk.is || {}, el = iskK.sonuc;
        const degisti = !!isk.plan && JSON.stringify(iskPlandan(isk.plan)) !== JSON.stringify(Object.assign({}, iskForm, { bicim: iskForm.bicim || isk.plan.bicim }));
        const imza_ = JSON.stringify([dn ? [dn.zaman, dn.guncel] : 0, is_.durum || "", is_.hata || "", is_.sure || 0, degisti]);
        if (imza_ === iskSonucImza) return;
        iskSonucImza = imza_;
        el.textContent = "";
        if (is_.durum === "calisiyor") el.appendChild(isSatiri("kts-isk-calisiyor", "İskelet denetleniyor. Geçen süre " + sureYaz(is_.sure) + ".", "#iskelet", "denetim", is_));
        else if (is_.durum === "iptal") el.appendChild(iptalNotu("kts-isk-iptal"));
        if (is_.durum === "hata") el.appendChild(iskBulgu("", "Denetim yapılamadı", is_.hata || ""));
        if (!dn) { if (!is_.durum) el.appendChild(elYap("div", "gl-not kts-isk-yok", "Henüz denetlenmedi. Seçimleri yapıp «Kaydet ve Denetle»ye basın.")); return; }
        if (!dn.guncel || degisti) el.appendChild(iskBulgu("bilgi", "Seçim değişti", "Aşağıdaki sonuç önceki seçime ait. Güncel sonuç için «Kaydet ve Denetle»ye basın."));
        const kp = dn.kapsam || {};
        el.appendChild(kp.tam ? elYap("div", "gl-not kts-isk-kapsam", kp.motor === "veritabanı" ? "Tablonun tamamından, veritabanında hesaplandı." : kp.motor === "spark" ? "Tablonun tamamından, Spark ile hesaplandı."
                : "Tablonun tamamından hesaplandı (" + ftBinlik(kp.okunan) + " satır okundu).")
            : iskBulgu("bilgi", "Tablonun tamamı değil", "Sayılar tablonun ilk " + ftBinlik(kp.okunan) + " satırından hesaplandı; tablonun geri kalanı bu sayılara girmedi."
                + (kp.spark_hata ? " Tablonun tamamı Spark ile hesaplanamadı: " + kp.spark_hata : "")));
        const h_ = dn.hedef;
        const olcu = [["Satır", ftBinlik(dn.satir)], ["Tekil Anahtar", ftBinlik(dn.tekil_anahtar)], ["Tekrar Eden Satır", ftBinlik(dn.tekrar)], ["Anahtarı Boş Satır", ftBinlik(dn.bos_anahtar)],
                      ["Tarihi Boş Satır", ftBinlik(dn.bos_tarih)], ["En Küçük Tarih", dn.tarih_min || "-"], ["En Büyük Tarih", dn.tarih_max || "-"]]
            .concat(h_ ? [["Olay", ftBinlik(h_.olay)], ["Olay Olmayan", ftBinlik(h_.olmayan)], ["Olay Oranı", h_.oran === null || h_.oran === undefined ? "-" : ftOran(h_.oran)], ["Hedefi Boş", ftBinlik(h_.bos)], ["0 / 1 Dışı", ftBinlik(h_.diger)]] : []);
        const sar = elYap("div", "kts-isk-sar");
        const tb = elYap("table", "dg-tablo kts-isk-olcu");
        const hr = elYap("tr"), dr = elYap("tr");
        olcu.forEach(o => { hr.appendChild(elYap("th", "", o[0])); dr.appendChild(elYap("td", "", o[1])); });
        const thd = elYap("thead"); thd.appendChild(hr); const gv = elYap("tbody"); gv.appendChild(dr);
        tb.append(thd, gv); sar.appendChild(tb); el.appendChild(sar);
        /* bulgular: kırmızı = böyle alınamaz, sarı = karar sizde, yeşil = sorun yok */
        const bulgular = [];
        if (!dn.satir) bulgular.push(["", "Gözlem aralığında satır yok", "Seçtiğiniz aralıkta iskelet tablosunda hiç satır bulunmadı; aralığı ya da tarih kolonunu gözden geçirin."]);
        if (dn.tekrar > 0) bulgular.push(["bilgi", "Aynı anahtar ve tarihle birden çok satır var", ftBinlik(dn.tekrar) + " satır, başka bir satırla aynı anahtar ve tarihi taşıyor. Baz tabloda her gözlem tek satır olmalı; anahtar kolonlarını gözden geçirin."]);
        if (dn.bos_anahtar > 0) bulgular.push(["bilgi", "Anahtarı boş satır var", ftBinlik(dn.bos_anahtar) + " satırın anahtar kolonlarından en az biri boş; bu satırlar diğer tablolara bağlanamaz."]);
        if (dn.bos_tarih > 0) bulgular.push(["bilgi", "Tarihi boş satır var", ftBinlik(dn.bos_tarih) + " satırın gözlem tarihi boş."]);
        if (h_ && h_.diger > 0) bulgular.push(["", "Hedef kolonu yalnız 0 ve 1 olmalı", ftBinlik(h_.diger) + " satırda hedef 0 ya da 1 değil."]);
        if (h_ && dn.satir > 0 && !h_.olay) bulgular.push(["", "Gözlem aralığında hiç olay yok", "Hedefi 1 olan satır bulunmadı."]);
        if (h_ && h_.bos > 0) bulgular.push(["bilgi", "Hedefi boş satır var", ftBinlik(h_.bos) + " satırın hedefi boş."]);
        if (!bulgular.length) bulgular.push(["tamam", "Sorun görülmedi", "Her gözlem tek satır; anahtar ve tarih dolu" + (h_ ? "; hedef yalnız 0 ve 1." : ".")]);
        bulgular.forEach(b_ => el.appendChild(iskBulgu(b_[0], b_[1], b_[2])));
        if ((dn.aylar || []).length) {
            const ab = elYap("div", "kts-alt-bas");
            ab.append(elYap("b", "", "Ay Ay Dağılım"), elYap("span", "kts-ozet-bilgi", ftBinlik(dn.ay_sayisi) + " ay" + (dn.ay_sayisi > dn.aylar.length ? "; son " + ftBinlik(dn.aylar.length) + " ay gösteriliyor." : ".")));
            el.appendChild(ab);
            const as_ = elYap("div", "kts-isk-sar kts-isk-ay-sar");
            const at = elYap("table", "dg-tablo kts-isk-ay");
            const ah = elYap("tr");
            ["Ay", "Satır"].concat(h_ ? ["Olay", "Olay Oranı"] : []).forEach(b_ => ah.appendChild(elYap("th", "", b_)));
            const athd = elYap("thead"); athd.appendChild(ah); at.appendChild(athd);
            const ag = elYap("tbody");
            dn.aylar.forEach(a_ => {
                const tr_ = elYap("tr");
                tr_.append(elYap("td", "", a_.ay), elYap("td", "", ftBinlik(a_.satir)));
                if (h_) tr_.append(elYap("td", "", ftBinlik(a_.olay)), elYap("td", "", a_.satir ? ftOran(a_.olay / a_.satir) : "-"));
                ag.appendChild(tr_);
            });
            at.appendChild(ag); as_.appendChild(at); el.appendChild(as_);
        }
    };
    /* ---- DİL MODELİNİN BAZ TABLO ÖNERİSİ (fe_agent/baz_oneri.py). Dil modeli eklenen tabloların bilgisine (açıklama, kolon
       özeti, takvim, değerler) ve kullanıcının yazdıklarına bakarak baz tabloya giden ADIMLARI önerir. Her adım sunucuda
       sayfadaki adımlarla aynı doğrulamadan geçer: geçmeyen «Alınamaz» görünür (nedeniyle). Kullanıcı yazar, öneri yeniden
       yazılır; alınabilen adım tek tuşla «Adımlar» bölümüne eklenir. «Ne Yapar» metni ve sayılar sunucudan (kodla). ---- */
    let oneriMesgul = "", oneriImza = "";
    const oneriK = {};
    const oneriIste = (islem, ek) => {
        if (oneriMesgul) return Promise.resolve(null);
        oneriMesgul = islem; oneriCiz();
        return istek(islem, Object.assign({ adim_kaynak: 1 }, ek || {})).then(j => { oneriMesgul = ""; oneriCiz(); return j; });
    };
    /* BAZ TABLO PLANI (fe_agent/baz_plan.py): BÜTÜN tablolardan kimlik × dönem baz tablosuna giden yolun tamamı. «Kodla Planla»
       dil modeli olmadan kurar; «Dil Modeliyle Planla» kodun planını dil modeline verir, seçimlerini doğrulayarak işler. Sonuç
       aynı öneri tablosunda görünür; adımlar aynı düğmelerle eklenir. */
    const planYaz = kip => {
        const not_ = oneriK.giris.value.trim();
        oneriIste("baz_plan_yaz", { not: not_, kip: kip }).then(j => {
            if (!j) return;
            const notlar = (veri && veri.baz_oneri && veri.baz_oneri.notlar) || [];
            if (!not_ || j.tamam || notlar.slice(-1)[0] === not_) oneriK.giris.value = "";
        });
    };
    const oneriYaz = () => {
        const not_ = oneriK.giris.value.trim();
        oneriIste("baz_oneri_yaz", { not: not_ }).then(j => {
            if (!j) return;
            /* yazılan sunucuda saklandıysa kutu boşalır (dil modeli yazamasa da yazılan durur) */
            const notlar = (veri && veri.baz_oneri && veri.baz_oneri.notlar) || [];
            if (!not_ || j.tamam || notlar.slice(-1)[0] === not_) oneriK.giris.value = "";
        });
    };
    const oneriCiz = () => {
        if (!veri) return;
        const bo = veri.baz_oneri || { notlar: [], oneri: null, ozetsiz: [] };
        if (!oneriK.govde) {
            const bas = bolumBas("02", "Dil Modelinin Baz Tablo Önerisi");
            bas.appendChild(elYap("span", "kts-ozet-bilgi", "Dil modeli tabloların bilgisine ve yazdıklarınıza bakarak baz tabloya giden adımları önerir. Beğendiğiniz adımı ekleyin; değişmesini istediğinizi yazıp yeniden yazdırın."));
            oneriK.govde = elYap("div", "kts-oneri-govde");
            oneriK.notlar = elYap("div", "kts-notlar kts-oneri-notlar");
            oneriK.giris = document.createElement("textarea");
            oneriK.giris.className = "kts-acik-giris kts-tacik-giris kts-oneri-not"; oneriK.giris.rows = 5;
            oneriK.giris.placeholder = "Dil modeline yazın. Ör. baz tabloda müşteri başına tek satır olsun; son 3, 7, 14 gün ve son 1, 2, 3 ay pencereleri; kanal bazında kırılım. Ya da: şu adımı çıkar, şunu ekle";
            oneriK.giris.setAttribute("aria-label", "Baz tablo önerisi için dil modeline yazılacak not");
            oneriK.yazBtn = elYap("button", "secim-onay kts-oneri-yaz", "Öneri Al");
            oneriK.yazBtn.type = "button";
            oneriK.yazBtn.onclick = oneriYaz;
            oneriK.planKodBtn = kucukDugme("Kodla Planla", "kts-plan-kod", () => planYaz("kod"), "Bütün tablolardan kimlik × dönem baz tablosuna giden adımların tamamını dil modeli olmadan kurar");
            oneriK.planLlmBtn = kucukDugme("Dil Modeliyle Planla", "kts-plan-llm", () => planYaz("llm"), "Kodun planını dil modeli gözden geçirir; seçimleri kodla doğrulanır, geçmeyen seçim alınmaz");
            oneriK.hepsiBtn = kucukDugme("Alınabilen Adımların Hepsini Ekle", "kts-oneri-hepsi", () => oneriIste("baz_oneri_ekle", {}));
            oneriK.silBtn = kucukDugme("Öneriyi Sil", "kts-oneri-sil", () => oneriIste("baz_oneri_sil", {}), "Öneriyi ve yazdıklarınızı siler; «Adımlar» bölümüne eklenen adımlar durur");
            const dg = elYap("div", "kts-isk-dugme kts-oneri-dugme");
            dg.append(oneriK.yazBtn, oneriK.planKodBtn, oneriK.planLlmBtn, oneriK.hepsiBtn, oneriK.silBtn);
            oneriEl.append(bas, oneriK.govde, oneriK.notlar, oneriK.giris, dg);
        }
        const o = bo.oneri, tabloVar = (veri.tablolar || []).length > 0;
        const eklenebilir = o ? o.adimlar.filter(a => a.gecerli && !a.eklendi).length : 0;
        oneriK.giris.maxLength = bo.not_en_uzun || 4000;
        oneriK.yazBtn.textContent = oneriMesgul === "baz_oneri_yaz" ? "Dil Modeli Yazıyor" : o ? "Yeniden Yazdır" : "Öneri Al";
        oneriK.yazBtn.disabled = !!oneriMesgul || !tabloVar;
        oneriK.planKodBtn.disabled = oneriK.planLlmBtn.disabled = !!oneriMesgul || !tabloVar;
        oneriK.hepsiBtn.hidden = eklenebilir < 2; oneriK.hepsiBtn.disabled = !!oneriMesgul;
        oneriK.silBtn.hidden = !(o || (bo.notlar || []).length); oneriK.silBtn.disabled = !!oneriMesgul;
        const imza_ = JSON.stringify([bo, oneriMesgul]);
        if (imza_ === oneriImza) return;
        oneriImza = imza_;
        oneriK.notlar.textContent = "";
        oneriK.notlar.hidden = !(bo.notlar || []).length;
        if ((bo.notlar || []).length) {
            oneriK.notlar.appendChild(elYap("span", "", "Dil modeline yazdıklarınız: " + bo.notlar.map((n_, i_) => (i_ + 1) + ") " + n_).join("  ")));
            oneriK.notlar.appendChild(kucukDugme("Yazdıklarımı Sil", "kts-oneri-not-sil", () => oneriIste("baz_oneri_not_sil", {})));
        }
        const g = oneriK.govde;
        g.textContent = "";
        if ((bo.ozetsiz || []).length) g.appendChild(iskBulgu("bilgi", "Kolon özeti eksik", bo.ozetsiz.join(", ") + ": kolon özeti henüz hesaplanmadı. Öneri bu tablonun satır sayısı, değerleri ve takvimi olmadan yazılır."));
        if (oneriMesgul === "baz_oneri_yaz") g.appendChild(elYap("div", "gl-not kts-is kts-oneri-calisiyor", "Dil modeli öneriyi yazıyor."));
        if (oneriMesgul === "baz_plan_yaz") g.appendChild(elYap("div", "gl-not kts-is kts-oneri-calisiyor", "Baz tablo planı kuruluyor."));
        if (!o) return;
        if (o.yorum) { const y_ = elYap("div", "gl-olcum-uyari ornek kts-oneri-yorum"); y_.append(elYap("b", "", o.kip === "kod" ? "Kodun Planı" : o.kip === "llm" ? "Dil Modelinin Planı" : "Dil Modelinin Yorumu"), elYap("span", "", o.yorum)); g.appendChild(y_); }
        if (o.adimlar.length) {
            /* «Değişken» kolonu yalnız değişken üreten (özetleme) adım varsa; üretmeyen satırda «Ne Yapar» o hücreyi de kaplar */
            const degiskenli = o.adimlar.some(a => a.gecerli && a.degisken);
            const sar = elYap("div", "kts-isk-sar kts-oneri-sar");
            const tb = elYap("table", "dg-tablo kts-oneri-tablo");
            const hr = elYap("tr");
            ["No", "Tür", "Çıktı", "Kaynak", "Ne Yapar"].concat(degiskenli ? ["Değişken"] : [], ["Gerekçe", "Durum"]).forEach(b_ => hr.appendChild(elYap("th", "", b_)));
            const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
            const gv = elYap("tbody");
            o.adimlar.forEach(a => {
                const tr_ = elYap("tr", a.gecerli ? "" : "kts-oneri-alinmaz");
                tr_.append(elYap("td", "", String(a.no)), elYap("td", "", a.tip_adi), elYap("td", "gl-dg-kolon", a.ad || "Adsız"));
                if (a.gecerli) {
                    const tdM = elYap("td", "kts-oneri-metin", a.metin);
                    tr_.append(elYap("td", "", a.kaynak), tdM);
                    if (degiskenli && a.degisken) tr_.appendChild(elYap("td", "", ftBinlik(a.degisken)));
                    else if (degiskenli) tdM.colSpan = 2;
                } else {
                    const tdH = elYap("td", "kts-oneri-hata", a.hata || "Adım doğrulanamadı.");
                    tdH.colSpan = degiskenli ? 3 : 2;
                    tr_.appendChild(tdH);
                }
                tr_.appendChild(elYap("td", a.gerekce ? "kts-oneri-gerekce" : "kts-oneri-gerekce kts-ozet-yok", a.gerekce || "Gerekçe yazılmadı"));
                const tdD = elYap("td", "kts-oneri-durum");
                if (!a.gecerli) { const c_ = elYap("span", "kts-cip kirmizi", "Alınamaz"); c_.title = "Sistem bu adımı bu haliyle alamaz; nedenini yazıp öneriyi yeniden yazdırabilirsiniz"; tdD.appendChild(c_); }
                else if (a.eklendi) tdD.appendChild(elYap("span", "kts-cip yesil", "Eklendi"));
                else { const b_ = kucukDugme("Adım Olarak Ekle", "kts-oneri-ekle", () => oneriIste("baz_oneri_ekle", { no: a.no }), "Adımı «Adımlar» bölümüne ekler; orada denetlenir ve düzenlenebilir"); b_.disabled = !!oneriMesgul; tdD.appendChild(b_); }
                /* sistemin uyarısı (ör. hedef sızıntısı riski): adım alınabilir ama bakılmalı */
                if (a.gecerli && a.uyari) { const u_ = elYap("span", "kts-cip sari kts-oneri-uyari", "Sızıntı riski"); u_.title = a.uyari; tdD.appendChild(u_); }
                tr_.appendChild(tdD);
                gv.appendChild(tr_);
            });
            tb.appendChild(gv); sar.appendChild(tb); g.appendChild(sar);
        }
        if (o.sorular.length) {
            const s_ = elYap("div", "gl-olcum-uyari bilgi kts-oneri-sorular");
            s_.appendChild(elYap("b", "", "Dil Modelinin Soruları"));
            const ol = elYap("ol", "kts-oneri-soru-liste");
            o.sorular.forEach(x => ol.appendChild(elYap("li", "", x)));
            s_.appendChild(ol); g.appendChild(s_);
        }
    };
    const iskeletCiz = () => {
        if (!veri) return;
        const isk = veri.iskelet || {};
        if (!iskK.form) {
            const bas = bolumBas("03", "İskelet, Gözlem Aralığı ve Hedef");
            bas.append(elYap("span", "kts-ozet-bilgi", "İskelet, baz tablonun satırlarını belirleyen tablodur: her satırı bir gözlem (ör. müşteri ve referans tarihi). Diğer tablolar sonraki bölümlerde bu satırlara bağlanacak."));
            iskK.form = elYap("div", "kts-isk-form");
            iskK.gerekce = elYap("div", "gl-olcum-uyari ornek kts-isk-gerekce");
            iskK.gerekce.hidden = true;
            const dg = elYap("div", "kts-isk-dugme");
            iskK.oneriBtn = elYap("button", "dg-toplu-btn kts-isk-oneri", "Dil Modeli Önersin");
            iskK.oneriBtn.type = "button";
            iskK.oneriBtn.title = "Dil modeli tablo ve kolon adlarına, tiplerine ve açıklamalarına bakarak iskeleti önerir; önerisi kaydedilmez, formu doldurur";
            iskK.oneriBtn.onclick = () => {
                iskMesgul = "oneri"; iskeletCiz();
                istek("iskelet_oner").then(j => {
                    iskMesgul = "";
                    if (j && j.tamam && j.oneri) {
                        iskForm = Object.assign(iskBosForm(), { tablo: j.oneri.tablo, anahtar: (j.oneri.anahtar || []).slice(), tarih: j.oneri.tarih || "", hedef: (j.oneri.hedef && j.oneri.hedef.kolon) || "", bas: iskForm.bas, bit: iskForm.bit });
                        iskGerekce = j.oneri.gerekce || "Dil modeli gerekçe yazmadı.";
                        iskKolonIste(iskForm.tablo);
                    }
                    iskeletCiz();
                });
            };
            iskK.kaydetBtn = elYap("button", "secim-onay kts-isk-kaydet", "Kaydet ve Denetle");
            iskK.kaydetBtn.type = "button";
            iskK.kaydetBtn.onclick = () => {
                iskMesgul = "kaydet"; iskeletCiz();
                istek("iskelet_kaydet", { plan: iskPlan() }).then(j => {
                    iskMesgul = "";
                    if (j && j.tamam && j.alan && j.alan.iskelet && j.alan.iskelet.plan) { iskForm = iskPlandan(j.alan.iskelet.plan); iskGerekce = ""; }
                    iskeletCiz();
                });
            };
            dg.append(iskK.oneriBtn, iskK.kaydetBtn);
            iskK.sonuc = elYap("div", "kts-isk-sonuc");
            iskEl.append(bas, iskK.form, iskK.gerekce, dg, iskK.sonuc);
        }
        if (!iskForm) iskForm = isk.plan ? iskPlandan(isk.plan) : iskBosForm();
        if (iskForm.tablo && !(veri.tablolar || []).some(t => t.ad === iskForm.tablo)) { iskForm = iskBosForm(); iskGerekce = ""; }
        iskKolonIste(iskForm.tablo);
        iskFormCiz();
        iskSonucCiz();
    };

    /* ---- BİRLEŞTİRME 3. BÖLÜM: ADIM ADIM BİRLEŞTİRME.
       Tablolar ikişer ikişer birleştirilir: her ADIM iki kaynağı birleştirip adı olan bir ara veri üretir; sonraki adım
       o ara veriyi başka bir tabloyla (ya da başka bir adımın çıktısıyla) birleştirebilir. Üstte AKIŞ ŞEMASI (tablolar
       solda, adımlar sağa doğru; düz çizgi sol kaynak, kesikli çizgi sağ kaynak), altında her adımın kartı: çıktının
       adı, sol / sağ kaynak, birleştirme türü, anahtar eşleşmeleri, sağdan gelecek kolonlar. «Kaydet ve Denetle» adımı
       kaydeder; sunucu eşleşmeyi denetler (BÜTÜN SAYILAR SUNUCUDAN). «İlk Satırları Göster» çıktının ilk satırlarını,
       «Sorguyu Göster» (yalnız sunucu tablolarında) adımın sorgusunu getirir. Bu bölüm veri oluşturmaz. ---- */
    const YENI = "#yeni";
    let adimKaynak = null, adimKaynakNo = 0, adimKaynakIstenen = "", akisImza = "", adimNo = 0;
    const adimForm = {}, adimK = {}, adimEk = {}, adimMesgul = {}, adimKok = {};
    const refKod = r => (!r ? "" : r.tur === "adim" ? (r.id ? "a:" + r.id : "") : (r.ad ? "t:" + r.ad : ""));
    const refCoz = k_ => (!k_ ? {} : k_.slice(0, 2) === "a:" ? { tur: "adim", id: k_.slice(2) } : { tur: "tablo", ad: k_.slice(2) });
    const kaynakKolon = kod => { const x = (adimKaynak || []).find(y => refKod(y.ref) === kod); return x ? x.kolonlar : []; };
    const buyukTr = m => String(m).toLocaleUpperCase("tr");
    const hataMetni = j => (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
    const svgEl = (ad, oz) => { const e = document.createElementNS("http://www.w3.org/2000/svg", ad); Object.keys(oz || {}).forEach(k_ => e.setAttribute(k_, oz[k_])); return e; };
    const alanKutu = (etiket, kontrol, sinif) => { const d_ = elYap("div", "kts-isk-alan" + (sinif ? " " + sinif : "")); d_.append(elYap("span", "", etiket), kontrol); return d_; };
    /* ADIM TİPLERİ: «birlestir» iki kaynağı (sol, sağ) birleştirir; «duzelt» ve «ozetle» TEK kaynaktan çalışır.
       Düzeltme: satır süzme, boş doldurma, tekilleştirme, kolon seçme / yeniden adlandırma. Özetleme: anahtar başına
       tek satır ve YENİ DEĞİŞKENLER (ölçü × değer × zaman penceresi). Tipi adım eklenirken seçilir; sonra değişmez. */
    const TIP_AD = { birlestir: "Birleştirme", duzelt: "Düzeltme", ozetle: "Özetleme" };
    const METIN_ISLEM = ["=", "!=", "icinde", "bos", "dolu"];
    const adimTip = a => (a && a.tip) || "birlestir";
    const adimGirdi = a => (adimTip(a) === "birlestir" ? [a.sol, a.sag] : [a.kaynak]).filter(Boolean);
    const kaynakBilgi = kod => { const x = (adimKaynak || []).find(y => refKod(y.ref) === kod); return (x && x.bilgi) || {}; };
    /* kolonun değer tipi (süzgeç ve doldurma için): kaynak tablonun kolon özetinden; üretilmiş değişken sayıdır */
    const degerTipi = (kod, kolon) => { const b = kaynakBilgi(kod)[kolon]; return !b ? "sayı" : b.tur === "tarih" ? "tarih" : b.tur === "sayısal" ? "sayı" : "metin"; };
    const pencereListe = m => { const c = []; String(m || "").split(/[,\s]+/).forEach(p => { const n = parseInt(p, 10); if (/^\d+$/.test(p) && n >= 1 && c.indexOf(n) < 0) c.push(n); }); return c.sort((x, y) => x - y); };
    /* GENİŞ TARİF (özetleme): çoklu süzgeç boyutu ve gün aralıkları. Sabitler sunucudan (birlestirme.tarif); kolon
       istemeyen ölçüler de oradan. Oran / fark / pay gibi türevler burada ÜRETİLMEZ (model akışı baz tablodan üretir). */
    const tarifBilgi = () => ((veri || {}).birlestirme || {}).tarif || {};
    const kolonsuzMu = islev => islev === "adet" || (tarifBilgi().kolonsuz || []).indexOf(islev) >= 0;
    const islevBilinen = islev => !!(((veri || {}).birlestirme || {}).islevler || {})[islev] || !!(tarifBilgi().islevler || {})[islev];
    const olcuTam = o => !!o.islev && (kolonsuzMu(o.islev) || !!o.kolon);
    /* «4-6, 8-14» → [[4, 6], [8, 14]]; hatalı parça varsa hata = true */
    const aralikOku = m => {
        const c = []; let hata = false;
        String(m || "").split(/[,;]+/).forEach(p => {
            if (!p.trim()) return;
            const e = /^\s*(\d+)\s*-\s*(\d+)\s*$/.exec(p);
            if (!e || Number(e[1]) > Number(e[2])) { hata = true; return; }
            if (!c.some(x => x[0] === Number(e[1]) && x[1] === Number(e[2]))) c.push([Number(e[1]), Number(e[2])]);
        });
        return { liste: c, hata: hata };
    };
    const karsiBos = () => ({ kip: "", kolon: "", gonderen: "", alici: "", kimlik: "" });
    const tarifBos = () => ({ acik: false, onEk: "", boyutlar: [], capraz: "", araliklar: "", kisaltilan: [], karsi: karsiBos(), kapsam: "" });
    /* KARŞI TARAF ölçüleri (iki aşamalı toplama: önce kimlik × karşı taraf, sonra kimlik): seçiliyse karşı taraf tanımı istenir */
    const karsiOlcuVar = f => f.olculer.some(o => (tarifBilgi().karsi_islevler || []).indexOf(o.islev) >= 0);
    const karsiYonIster = f => f.olculer.some(o => (tarifBilgi().karsi_yonlu || []).indexOf(o.islev) >= 0);
    const karsiEksik = f => {
        const k = (f.tarif || {}).karsi || karsiBos();
        if (!karsiOlcuVar(f)) return "";
        if (karsiYonIster(f) && k.kip !== "yon") return "«" + ((tarifBilgi().islevler || {}).kt_karsi || "Karşılıklı işlem") + "» ölçüsü için karşı tarafı «gönderen ve alıcı kolonları» olarak seçin";
        if (k.kip === "kolon") return k.kolon ? "" : "Karşı taraf kolonunu seçin";
        if (k.kip === "yon") return !k.gonderen || !k.alici || k.gonderen === k.alici ? "Karşı taraf için gönderen ve alıcı kolonlarını seçin (ikisi farklı olmalı)" : (f.anahtar.length > 1 && f.anahtar.indexOf(k.kimlik) < 0 ? "Karşı taraf için kimlik kolonunu seçin" : "");
        return "Karşı taraf ölçüleri için karşı tarafın nasıl bulunacağını seçin";
    };
    const dilimYeni = () => ({ kod: "", etiket: "", kolon: "", kolon2: "", deger: "", bas: "", bit: "", ayni: "1", alt: "", ust: "", islem: ">" });
    const ikiKolonlu = tur => tur === "esit" || tur === "soyad" || tur === "kiyas";       /* dilimi iki kolonu karşılaştıran boyut türleri */
    /* metin kolonunun KÖKENİ olan tablo (konular tabloya aittir): { tablo: sayfadaki tablo kaydı, kolon: tablodaki kolon } | null */
    const temaKaynak = (bilgi, kolon) => { const kok = (bilgi[kolon] || {}).koken; const tt = kok && ((veri || {}).tablolar || []).find(x => x.ad === kok[0] || x.gorunen === kok[0]); return tt ? { tablo: tt, kolon: kok[1] } : null; };
    /* ön ek ve dilim kodu değişken adına girer: yazılırken Türkçe harfler sadeleşir, büyük harfe döner, harf / rakam dışı düşer
       (sunucudaki kuralla aynı; ekranda görünen ile kaydedilen aynı olsun) */
    const KOD_TR = { "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "Ç": "C", "Ğ": "G", "İ": "I", "Ö": "O", "Ş": "S", "Ü": "U" };
    const kodYaz = v => String(v).replace(/[çğıöşüÇĞİÖŞÜ]/g, c => KOD_TR[c]).toUpperCase().replace(/[^A-Z0-9]/g, "");
    const kodGiris = (deger, yer, degisince, sinif) => { const g_ = metinGiris(deger, yer, () => {}, sinif); g_.oninput = () => { const y = kodYaz(g_.value); if (y !== g_.value) g_.value = y; degisince(y); }; return g_; };
    /* tarifin gün pencereleri: «son N gün» (1 - N) ve gün aralıkları; aynı aralık iki kez sayılmaz */
    const tarifGunSayisi = f => {
        const z = f.zaman;
        if (!(z.acik && z.kolon)) return 0;
        const g = pencereListe(z.gunPencereler);
        return g.length + aralikOku(f.tarif.araliklar).liste.filter(a_ => !(a_[0] === 1 && g.indexOf(a_[1]) >= 0)).length;
    };
    /* GÜN ARALIĞI ÖNERİSİ (kodla; «son N gün» pencerelerinden, onlarla ÇAKIŞMAYAN aralıklar):
       "es"      : her pencerenin hemen öncesindeki AYNI UZUNLUKTA pencere (3 → 4-6; 7 → 8-14)
       "ardisik" : ardışık pencerelerin arası (3 ve 7 → 4-7; 7 ve 14 → 8-14) */
    const bantAraliklari = (gunler, yontem) => (yontem === "es" ? gunler.map(n => [n + 1, 2 * n]) : gunler.slice(1).map((b_, i) => [gunler[i] + 1, b_]));
    const sayiYazili = v => /^-?\d+([.,]\d+)?$/.test(String(v === null || v === undefined ? "" : v).trim());
    /* kod yazılmamış olabilir (sunucu içerikten türetir); kolon ve değer gerekli */
    const boyutEksik = b => {
        if (b.tur === "haftasonu") return false;
        if (!ikiKolonlu(b.tur) && !b.kolon) return true;
        return !b.dilimler.length || b.dilimler.some(d => (ikiKolonlu(b.tur) ? !d.kolon || !d.kolon2 || d.kolon === d.kolon2
            : b.tur === "saat" ? !(/^\d+$/.test(String(d.bas).trim()) && /^\d+$/.test(String(d.bit).trim()) && Number(d.bas) < Number(d.bit) && Number(d.bit) <= 24)
            : b.tur === "aralik" ? !(sayiYazili(d.alt) || sayiYazili(d.ust)) || (String(d.alt).trim() !== "" && !sayiYazili(d.alt)) || (String(d.ust).trim() !== "" && !sayiYazili(d.ust))
                || (sayiYazili(d.alt) && sayiYazili(d.ust) && !(Number(String(d.alt).replace(",", ".")) < Number(String(d.ust).replace(",", "."))))
            : !String(d.deger).trim()));
    };
    /* üretilecek değişken sayısı. Eski biçim: ölçü × (kırılımsız + seçilen değerler) × pencere (pencere yoksa 1).
       Geniş tarif: ölçü × süzgeç birleşimi × pencere; sunucudaki sayımla aynı kural. Birleşim sayısı SAYILMADAN bulunur
       (dilim sayılarının 0 .. «birlikte» dereceli toplamları): boyut sayısı arttıkça sayfa donmaz. */
    const ozellikSayisi = f => {
        const z = f.zaman, zv = z.acik && z.kolon, t = f.tarif;
        if (!t || !t.acik) return f.olculer.filter(olcuTam).length * (1 + (f.kirilim.acik && f.kirilim.kolon ? f.kirilim.degerler.length : 0))
            * Math.max(1, zv ? pencereListe(z.pencereler).length + pencereListe(z.gunPencereler).length + pencereListe(z.saatPencereler).length + (z.gecmis ? 1 : 0) : 0);
        const ds = t.boyutlar.map(b => (b.tur === "haftasonu" ? 1 : b.dilimler.length + (b.tur === "icerir" && b.diger ? 1 : 0))), cp = t.capraz ? Number(t.capraz) : ds.length, e = [1];
        /* «her değişkende süzülen» boyutlar çarpan olur; birleşim sayısı öteki boyutlardan, kalan derece kadar */
        const zr = t.boyutlar.map(b => !!b.zorunlu), zn = zr.filter(Boolean).length, carpan = ds.reduce((x, n_, i) => (zr[i] ? x * n_ : x), 1);
        ds.filter((_n, i) => !zr[i]).forEach((n_, i) => { for (let k_ = i + 1; k_ > 0; k_--) e[k_] = (e[k_] || 0) + e[k_ - 1] * n_; });
        const komb = carpan * e.slice(0, Math.max(0, cp - zn) + 1).reduce((x, y) => x + y, 0);
        return f.olculer.filter(olcuTam).length * komb * Math.max(1, (zv ? pencereListe(z.pencereler).length + pencereListe(z.saatPencereler).length + (z.gecmis ? 1 : 0) : 0) + tarifGunSayisi(f));
    };
    /* ADIMIN DURUMU: [renk, metin]. Kırmızı = bu haliyle olmaz, sarı = bakmanız gerekir, yeşil = sorun yok, gri = henüz yok. */
    const adimDurumu = a => {
        const dn = a.denetim, is_ = a.is || {}, tip = adimTip(a);
        if (a.sorun) return ["kirmizi", "Kurulamıyor"];
        if (is_.durum === "calisiyor") return ["gri", "Denetleniyor"];
        if (!dn) return is_.durum === "hata" ? ["kirmizi", "Denetlenemedi"] : ["gri", "Denetlenmedi"];
        if (!dn.guncel) return ["sari", "Yeniden denetlenmeli"];
        if (tip === "birlestir") {
            if (a.tur === "altalta") return dn.cikti_satir ? ["yesil", "Sorun görülmedi"] : ["kirmizi", "Çıktıda satır yok"];
            if (dn.sol_satir > 0 && !dn.eslesen) return ["kirmizi", "Eşleşme yok"];
            if (dn.sag_tekrar > 0 || (a.tur === "ic" && dn.eslesmeyen > 0)) return ["sari", "Bakmanız gereken var"];
        } else {
            if (!dn.cikti_satir) return ["kirmizi", "Çıktıda satır yok"];
            if (tip === "ozetle" && (dn.bos_anahtar > 0 || (a.zaman && !dn.pencere_ici) || (dn.suzgec_satir || []).some(x => !x.satir) || a.referans_uyari)) return ["sari", "Bakmanız gereken var"];
        }
        return ["yesil", "Sorun görülmedi"];
    };
    const metinDeger = v => (v === null || v === undefined ? "" : Array.isArray(v) ? v.join(", ") : String(v));
    const adimFormdan = a => {
        const tip = adimTip(a);
        if (tip === "duzelt") {
            const t_ = a.tekil || null;
            return { tip: tip, ad: a.ad, kaynak: refKod(a.kaynak),
                     suz: (a.suz || []).map(k_ => ({ kolon: k_.kolon, islem: k_.islem, tip: k_.tip || "sayı", deger: metinDeger(k_.deger) })),
                     doldur: Object.keys(a.doldur || {}).map(c => ({ kolon: c, tip: a.doldur[c].tip, deger: metinDeger(a.doldur[c].deger) })),
                     tekil: { acik: !!t_, anahtar: ((t_ || {}).anahtar || []).slice(), sirala: (t_ || {}).sirala || "", yon: (t_ || {}).yon || "son" },
                     hepsi: a.kolonlar === null || a.kolonlar === undefined, kolonlar: new Set(a.kolonlar || []),
                     adlar: Object.keys(a.adlar || {}).map(c => ({ kolon: c, ad: a.adlar[c] })), ara: "",
                     turet: (a.turet || []).map(t_ => ({ tur: t_.tur, ad: t_.ad, kolon: t_.kolon || "", bicim: t_.bicim || "", diger: t_.diger || "DIGER", ham: t_,
                         kurallar: (t_.kurallar || []).map(k_ => ({ islem: k_.islem, deger: metinDeger(k_.deger), ad: k_.ad })),
                         kosullar: (t_.kosullar || []).map(k_ => ({ kolon: k_.kolon, islem: k_.islem, deger: metinDeger(k_.deger) })) })) };
        }
        if (tip === "ozetle") {
            const kr = a.kirilim || null, z = a.zaman || null, r_ = (z || {}).referans || {};
            return { tip: tip, ad: a.ad, kaynak: refKod(a.kaynak), anahtar: (a.anahtar || []).slice(),
                     olculer: (a.olculer || []).filter(o => islevBilinen(o.islev)).map(o => ({ islev: o.islev, kolon: o.kolon || "" })),
                     kirilim: { acik: !!kr, kolon: (kr || {}).kolon || "", tip: (kr || {}).tip || "metin", degerler: ((kr || {}).degerler || []).map(String) },
                     zaman: { acik: !!z, kolon: (z || {}).kolon || "", bicim: (z || {}).bicim || "", refTur: r_.tur || "sabit", refTarih: r_.tarih || "", refKolon: r_.kolon || "", refBicim: r_.bicim || "",
                              pencereler: ((z || {}).pencereler || []).join(", "), gunPencereler: ((z || {}).gun_pencereler || []).join(", "),
                              saatPencereler: ((z || {}).saat_pencereler || []).join(", "), refSonu: !!r_.sonu, gecmis: !!(z || {}).gecmis },
                     tarif: !a.tarif ? tarifBos() : { acik: true, onEk: a.tarif.on_ek || "",
                         boyutlar: (a.tarif.boyutlar || []).map(b => ({ tur: b.tur, kolon: b.kolon || "", zorunlu: !!b.zorunlu, diger: !!b.diger || (b.dilimler || []).some(d => d.diger), dilimler: b.tur === "haftasonu" ? [] : (b.dilimler || []).filter(d => !d.diger).map(d => ({ kod: d.kod || "", etiket: d.etiket || "", kolon: d.kolon || "", kolon2: d.kolon2 || "",
                             deger: (d.degerler || d.sozcukler || []).join(", "), bas: d.bas === undefined ? "" : String(d.bas), bit: d.bit === undefined ? "" : String(d.bit),
                             ayni: d.ayni === false ? "0" : "1", alt: d.alt === null || d.alt === undefined ? "" : String(d.alt), ust: d.ust === null || d.ust === undefined ? "" : String(d.ust), islem: d.islem || ">" })) })),
                         capraz: a.tarif.capraz && a.tarif.capraz < (a.tarif.boyutlar || []).length ? String(a.tarif.capraz) : "",
                         araliklar: (a.tarif.araliklar || []).map(x => x[0] + "-" + x[1]).join(", "),
                         kisaltilan: (a.tarif.kisaltilan || []).slice(), kapsam: a.tarif.kapsam || "",
                         karsi: (k_ => !k_ ? karsiBos() : k_.kolon ? Object.assign(karsiBos(), { kip: "kolon", kolon: k_.kolon }) : Object.assign(karsiBos(), { kip: "yon", gonderen: k_.gonderen || "", alici: k_.alici || "", kimlik: (a.anahtar || []).length > 1 ? (k_.kimlik || "") : "" }))(a.tarif.karsi) } };
        }
        return { tip: "birlestir", ad: a.ad, sol: refKod(a.sol), sag: refKod(a.sag), tur: a.tur, anahtar: a.anahtar.map(p_ => p_.slice()),
                 hepsi: a.kolonlar === null || a.kolonlar === undefined, kolonlar: new Set(a.kolonlar || []), ara: "",
                 etiket: { ad: (a.etiket || {}).ad || "", sol: (a.etiket || {}).sol || "", sag: (a.etiket || {}).sag || "" } };
    };
    const adimSecili = f => { const sagK = kaynakKolon(f.sag); return Array.from(f.kolonlar).filter(c => !f.anahtar.some(q => q[1] === c) && (!sagK.length || sagK.indexOf(c) >= 0)); };
    const duzeltSecili = f => { const kk = kaynakKolon(f.kaynak); return kk.length ? kk.filter(c => f.kolonlar.has(c)) : Array.from(f.kolonlar); };
    /* YENİ KOLONLAR (dönem, segment, hedef): koşulların değer tipi kaynak kolonun tipinden (kolon özetinden) */
    const kosulGovde = (f, kolon, k_) => (k_.islem === "bos" || k_.islem === "dolu" ? { kolon: kolon, islem: k_.islem } : { kolon: kolon, islem: k_.islem, tip: degerTipi(f.kaynak, kolon), deger: String(k_.deger).trim() });
    /* SIRA KOLONLARI (önceki işlemin değeri, önceki işlemden bu yana süre): planın ürettiği tanım olduğu gibi korunur; yalnız adı değişir */
    const siraTuru = tur => tur === "onceki" || tur === "sure";
    const turetGovde = f => (f.turet || []).map(t_ => siraTuru(t_.tur) ? Object.assign({}, t_.ham, { ad: t_.ad.trim() })
        : t_.tur === "donem" ? Object.assign({ tur: "donem", ad: t_.ad.trim(), kolon: t_.kolon, bicim: (kaynakBilgi(f.kaynak)[t_.kolon] || {}).bicim || t_.bicim || "tarih" }, t_.ham && t_.ham.duzey === "gun" ? { duzey: "gun" } : {})
        : t_.tur === "segment" ? { tur: "segment", ad: t_.ad.trim(), kolon: t_.kolon, tip: degerTipi(f.kaynak, t_.kolon), diger: t_.diger.trim(),
                                   kurallar: t_.kurallar.map(k_ => Object.assign(kosulGovde(f, t_.kolon, k_), { ad: k_.ad.trim() })) }
        : { tur: "hedef", ad: t_.ad.trim(), kosullar: t_.kosullar.map(k_ => kosulGovde(f, k_.kolon, k_)) });
    const turetEksik = f => (f.turet || []).some(t_ => {
        const kosulEksik = k_ => !k_.islem || (k_.islem !== "bos" && k_.islem !== "dolu" && String(k_.deger).trim() === "");
        if (!t_.ad.trim()) return true;
        if (siraTuru(t_.tur)) return false;
        if (t_.tur === "donem") return !t_.kolon;
        if (t_.tur === "segment") return !t_.kolon || !t_.diger.trim() || !t_.kurallar.length || t_.kurallar.some(k_ => kosulEksik(k_) || !k_.ad.trim());
        return !t_.kosullar.length || t_.kosullar.some(k_ => !k_.kolon || kosulEksik(k_));
    });
    const turetYeni = tur => ({ tur: tur, ad: { donem: "DONEM", segment: "SEGMENT", hedef: "HEDEF" }[tur], kolon: "", bicim: "", diger: "DIGER", kurallar: [{ islem: "icinde", deger: "", ad: "" }], kosullar: [{ kolon: "", islem: "=", deger: "" }] });
    const adimGovde = (id, f) => {
        const g = { id: id === YENI ? "" : id, tip: f.tip, ad: f.ad.trim() };
        if (f.tip === "duzelt") {
            const doldur = {}, adlar = {};
            f.doldur.forEach(d => { if (d.kolon && String(d.deger).trim() !== "") doldur[d.kolon] = { tip: d.tip, deger: String(d.deger).trim() }; });
            f.adlar.forEach(x => { if (x.kolon && x.ad.trim()) adlar[x.kolon] = x.ad.trim(); });
            return Object.assign(g, { kaynak: refCoz(f.kaynak),
                suz: f.suz.filter(k_ => k_.kolon || k_.islem).map(k_ => (k_.islem === "bos" || k_.islem === "dolu" ? { kolon: k_.kolon, islem: k_.islem } : { kolon: k_.kolon, islem: k_.islem, tip: k_.tip, deger: String(k_.deger).trim() })),
                doldur: doldur, tekil: f.tekil.acik ? { acik: true, anahtar: f.tekil.anahtar.slice(), sirala: f.tekil.anahtar.length ? f.tekil.sirala : "", yon: f.tekil.anahtar.length ? f.tekil.yon : "son" } : null,
                kolonlar: f.hepsi ? null : duzeltSecili(f), adlar: adlar, turet: turetGovde(f) });
        }
        if (f.tip === "ozetle") {
            const kr = f.kirilim, z = f.zaman, t = f.tarif || tarifBos();
            const og = Object.assign(g, { kaynak: refCoz(f.kaynak), anahtar: f.anahtar.slice(),
                olculer: f.olculer.filter(o => o.islev).map(o => ({ kolon: kolonsuzMu(o.islev) ? "" : o.kolon, islev: o.islev })),
                kirilim: !t.acik && kr.acik && kr.kolon ? { kolon: kr.kolon, tip: kr.tip, degerler: kr.degerler.slice() } : null,
                /* (saat penceresi yoksa gövdeye girmez: eski adımların gövdesi olduğu gibi kalır) */
                zaman: z.acik && z.kolon ? Object.assign({ kolon: z.kolon, bicim: z.bicim, referans: z.refTur === "kolon" ? Object.assign({ tur: "kolon", kolon: z.refKolon, bicim: z.refBicim }, z.refSonu ? { sonu: true } : {}) : z.refTur === "son_olay" ? { tur: "son_olay" } : { tur: "sabit", tarih: z.refTarih },
                                             pencereler: pencereListe(z.pencereler), gun_pencereler: pencereListe(z.gunPencereler) }, pencereListe(z.saatPencereler).length ? { saat_pencereler: pencereListe(z.saatPencereler) } : {}, z.gecmis ? { gecmis: true } : {}) : null });
            /* geniş tarif KAPALIYKEN gövdeye girmez (eski adımlar olduğu gibi kalır) */
            if (t.acik) og.tarif = { on_ek: kodYaz(t.onEk),
                boyutlar: t.boyutlar.map(b => b.tur === "haftasonu" ? { tur: b.tur } : Object.assign({ tur: b.tur, dilimler: b.dilimler.map(d => Object.assign({ kod: kodYaz(d.kod), etiket: d.etiket.trim() },
                        b.tur === "esit" ? { kolon: d.kolon, kolon2: d.kolon2 } : b.tur === "kiyas" ? { kolon: d.kolon, kolon2: d.kolon2, islem: d.islem || ">" }
                        : b.tur === "aralik" ? { alt: String(d.alt).trim().replace(",", "."), ust: String(d.ust).trim().replace(",", ".") } : b.tur === "soyad" ? { kolon: d.kolon, kolon2: d.kolon2, ayni: d.ayni !== "0" } : b.tur === "saat" ? { bas: Number(d.bas), bit: Number(d.bit) } : b.tur === "deger" ? { degerler: String(d.deger) } : { sozcukler: String(d.deger) })) },
                    ikiKolonlu(b.tur) ? {} : { kolon: b.kolon }, b.zorunlu ? { zorunlu: true } : {}, b.tur === "icerir" && b.diger ? { diger: true } : {}, b.tur === "deger" ? { tip: degerTipi(f.kaynak, b.kolon) === "sayı" ? "sayı" : "metin" } : {})),
                capraz: t.capraz && t.boyutlar.length > 1 ? Number(t.capraz) : null,
                araliklar: z.acik && z.kolon ? aralikOku(t.araliklar).liste : [] };
            if (t.kapsam) og.tarif.kapsam = t.kapsam;       /* (değişken açıklamalarına eklenen kapsam notu: form onu göstermez ama korur) */
            /* karşı taraf tanımı yalnız karşı taraf ölçüsü seçiliyken gider (sunucu da öyle saklar) */
            const kr_ = t.karsi || karsiBos();
            if (karsiOlcuVar(f) && kr_.kip) og.tarif.karsi = kr_.kip === "kolon" ? { kolon: kr_.kolon } : Object.assign({ gonderen: kr_.gonderen, alici: kr_.alici }, f.anahtar.length > 1 && kr_.kimlik ? { kimlik: kr_.kimlik } : {});
            return og;
        }
        /* ALT ALTA EKLEME: sağdan kolon seçilmez; satırın hangi kaynaktan geldiğini yazan kolon isteğe bağlıdır */
        if (f.tur === "altalta") { const e_ = f.etiket || {}, ad_ = String(e_.ad || "").trim().replace(/\s+/g, "_");
            return Object.assign(g, { sol: refCoz(f.sol), sag: refCoz(f.sag), tur: f.tur, anahtar: f.anahtar.filter(p_ => p_[0] || p_[1]), kolonlar: null },
                ad_ ? { etiket: { ad: ad_, sol: etiketSoldaVar(f) ? "" : String(e_.sol || "").trim(), sag: String(e_.sag || "").trim() } } : {}); }
        return Object.assign(g, { sol: refCoz(f.sol), sag: refCoz(f.sag), tur: f.tur, anahtar: f.tur === "capraz" ? [] : f.anahtar.filter(p_ => p_[0] || p_[1]), kolonlar: f.hepsi ? null : adimSecili(f) });
    };
    /* Kaynak kolonunun adı SOL kaynakta var mı: "kaynak" = yukarıdaki bir adımın ürettiği kolon (zincirleme alt alta ekleme: soldaki değerler kalır);
       "cakisma" = tablodan gelen sıradan bir kolon (sunucu kabul etmez: başka ad gerekir); "" = yok */
    const etiketSolDurum = f => { const ad_ = String((f.etiket || {}).ad || "").trim().replace(/\s+/g, "_"); if (!ad_) return "";
        const x = (adimKaynak || []).find(y => refKod(y.ref) === f.sol); if (!x || (x.kolonlar || []).indexOf(ad_) === -1) return "";
        return x.ref.tur === "adim" && !(x.bilgi || {})[ad_] ? "kaynak" : "cakisma"; };
    const etiketSoldaVar = f => etiketSolDurum(f) === "kaynak";
    const adimOz = f => { const g = adimGovde("", f); g.ad = g.ad.replace(/\s+/g, "_"); if (g.kolonlar) g.kolonlar = g.kolonlar.slice().sort(); return JSON.stringify(g); };
    const adimKirli = (id, a) => !a || adimOz(adimForm[id]) !== adimOz(adimFormdan(a));
    /* KAYDEDİLEBİLİR Mİ: [tamam, eksik olan]. */
    const adimTam = f => {
        if (!f.ad.trim()) return [false, "Çıktının adını yazın"];
        if (f.tip === "birlestir" && f.tur === "capraz") return f.sol && f.sag ? [true, ""] : [false, "Sol ve sağ kaynak gerekli"];
        if (f.tip === "birlestir" && f.tur === "altalta") {
            if (!(f.sol && f.sag && f.anahtar.some(p_ => p_[0] && p_[1]) && !f.anahtar.some(p_ => !p_[0] !== !p_[1]))) return [false, "Sol ve sağ kaynak ve en az bir tam kolon eşleşmesi gerekli"];
            const e_ = f.etiket || {};
            if (etiketSolDurum(f) === "cakisma") return [false, "Sol kaynakta bu adda bir kolon var; kaynağı yazan kolona başka bir ad verin"];
            if (String(e_.ad || "").trim() && (!String(e_.sag || "").trim() || (!etiketSoldaVar(f) && !String(e_.sol || "").trim()))) return [false, "Kaynak kolonuna yazılacak değerleri girin"];
            if (!String(e_.ad || "").trim() && (String(e_.sol || "").trim() || String(e_.sag || "").trim())) return [false, "Kaynağı yazan kolonun adını girin (ya da değerleri silin)"];
            return [true, ""];
        }
        if (f.tip === "birlestir") return f.sol && f.sag && f.anahtar.some(p_ => p_[0] && p_[1]) && !f.anahtar.some(p_ => !p_[0] !== !p_[1]) ? [true, ""] : [false, "Sol ve sağ kaynak ve en az bir tam anahtar eşleşmesi gerekli"];
        if (!f.kaynak) return [false, "Kaynağı seçin"];
        if (f.tip === "duzelt") {
            if (f.suz.some(k_ => !k_.kolon || !k_.islem || (k_.islem !== "bos" && k_.islem !== "dolu" && String(k_.deger).trim() === ""))) return [false, "Süzgeç koşullarında kolon ve değer eksik"];
            if (f.doldur.some(d => !d.kolon || String(d.deger).trim() === "")) return [false, "Boş doldurmada kolon ve değer eksik"];
            if (f.tekil.acik && f.tekil.anahtar.length && !f.tekil.sirala) return [false, "Tekilleştirmede sıralama kolonunu seçin"];
            if (!f.hepsi && !duzeltSecili(f).length) return [false, "Çıktıda en az bir kolon kalmalı"];
            if (f.adlar.some(x => !x.kolon || !x.ad.trim())) return [false, "Yeniden adlandırmada kolon ve yeni ad eksik"];
            if (turetEksik(f)) return [false, "Yeni kolonlarda ad, kolon, kural ya da koşul eksik"];
            return f.suz.length || f.doldur.length || f.tekil.acik || !f.hepsi || f.adlar.length || (f.turet || []).length ? [true, ""] : [false, "En az bir işlem seçin: süzgeç, boş doldurma, tekilleştirme, kolon seçimi ya da yeni kolon"];
        }
        if (!f.anahtar.length) return [false, "En az bir anahtar kolon seçin"];
        if (!f.olculer.length || f.olculer.some(o => !olcuTam(o))) return [false, "Ölçülerde kolon eksik"];
        const z = f.zaman, t = f.tarif || tarifBos(), ar = aralikOku(t.araliklar);
        if (!t.acik && f.kirilim.acik && (!f.kirilim.kolon || !f.kirilim.degerler.length)) return [false, "Değer kırılımında kolon ve en az bir değer seçin"];
        if (z.acik && (!z.kolon || !z.bicim || (z.refTur === "kolon" ? !z.refKolon || !z.refBicim : z.refTur === "son_olay" ? false : !z.refTarih) || !(pencereListe(z.pencereler).length + pencereListe(z.gunPencereler).length + pencereListe(z.saatPencereler).length + (z.gecmis ? 1 : 0) + (t.acik ? ar.liste.length : 0)))) return [false, "Zaman pencerelerinde tarih kolonu, biçimi, referans ve en az bir pencere gerekli"];
        if (t.acik) {
            if (t.boyutlar.some(boyutEksik)) return [false, "Süzgeç boyutlarında kolon ya da değer eksik"];
            if (ar.hata) return [false, "Gün aralıkları «başlangıç-bitiş» biçiminde yazılmalı (ör. 4-6, 8-14)"];
            if (ar.liste.length && !(z.acik && z.kolon)) return [false, "Gün aralığı için zaman pencerelerinde olay tarihi ve referans seçilmeli"];
            if (t.boyutlar.some(b => b.tur === "haftasonu") && !(z.acik && z.kolon)) return [false, "Hafta sonu süzgeci için zaman pencerelerinde olay tarihini seçin"];
            if (karsiEksik(f)) return [false, karsiEksik(f)];
        }
        return [true, ""];
    };
    /* ANAHTAR ÖNERİSİ (kodla): iskeletin anahtar kolonları iki kaynakta da aynı adla varsa eşleşme olarak dolar. */
    const adimAnahtarOner = f => {
        if (!f.sol || !f.sag || f.anahtar.some(p_ => p_[0] || p_[1])) return;
        const solK = kaynakKolon(f.sol), sagK = kaynakKolon(f.sag);
        const iskA = ((veri.iskelet || {}).plan || {}).anahtar || [];
        const cift = iskA.map(a_ => [solK.find(c => buyukTr(c) === buyukTr(a_)), sagK.find(c => buyukTr(c) === buyukTr(a_))]).filter(p_ => p_[0] && p_[1]);
        if (cift.length) f.anahtar = cift;
    };
    /* özetlemede: iskeletin anahtar kolonları kaynakta varsa anahtar olarak dolar */
    const ozetAnahtarOner = f => {
        if (f.anahtar.length) return;
        const kk = kaynakKolon(f.kaynak);
        (((veri.iskelet || {}).plan || {}).anahtar || []).forEach(a_ => { const c = kk.find(x => buyukTr(x) === buyukTr(a_)); if (c && f.anahtar.indexOf(c) < 0) f.anahtar.push(c); });
    };
    /* YENİ ADIMIN BAŞLANGICI. Birleştirme: sol = son adımın çıktısı (zincir sürsün), yoksa iskelet tablosu, yoksa ilk
       tablo; sağ = henüz kullanılmayan ilk tablo. Tek kaynaklı adım: kaynak = henüz kullanılmayan ilk tablo, yoksa
       son adımın çıktısı, yoksa ilk tablo. */
    const adimYeniForm = tip => {
        const bir = veri.birlestirme || {};
        const son = (bir.sonuclar || []).slice(-1)[0], isk = ((veri.iskelet || {}).plan || {}).tablo;
        const bos_ = veri.tablolar.filter(t => (bir.kullanilmayan || []).indexOf(gorunenAd(t)) >= 0).map(t => "t:" + t.ad);
        if (tip === "duzelt" || tip === "ozetle") {
            const kaynak = bos_.length ? bos_[0] : son ? "a:" + son : veri.tablolar.length ? "t:" + veri.tablolar[0].ad : "";
            if (tip === "duzelt") return { tip: tip, ad: "", kaynak: kaynak, suz: [], doldur: [], tekil: { acik: false, anahtar: [], sirala: "", yon: "son" }, hepsi: true, kolonlar: new Set(), adlar: [], ara: "", turet: [] };
            const f_ = { tip: tip, ad: "", kaynak: kaynak, anahtar: [], olculer: [{ islev: "adet", kolon: "" }], kirilim: { acik: false, kolon: "", tip: "metin", degerler: [] },
                         zaman: { acik: false, kolon: "", bicim: "", refTur: "sabit", refTarih: "", refKolon: "", refBicim: "", pencereler: "", gunPencereler: "", saatPencereler: "", refSonu: false, gecmis: false }, tarif: tarifBos() };
            ozetAnahtarOner(f_);
            return f_;
        }
        const f = { tip: "birlestir", ad: "", sol: "", sag: "", tur: "sol", anahtar: [["", ""]], hepsi: true, kolonlar: new Set(), ara: "", etiket: { ad: "", sol: "", sag: "" } };
        f.sol = son ? "a:" + son : isk ? "t:" + isk : veri.tablolar.length ? "t:" + veri.tablolar[0].ad : "";
        const sag_ = bos_.filter(x => x !== f.sol);
        f.sag = sag_.length ? sag_[0] : "";
        adimAnahtarOner(f);
        return f;
    };

    /* AKIŞ ŞEMASI: düğümler HTML kutu (uzun ad kısalır, ipucunda tamamı), bağlantılar SVG eğri. MERDİVEN YERLEŞİMİ:
       adımın sütunu, kullandığı önceki adımların en derininden bir fazla; TABLO, kendisini kullanan ilk adımın HEMEN
       ÖNCEKİ sütununda durur (bağlantısı başka bir kutunun arkasından geçmesin):
           A ─┐
           B ─┴─> A_B ─┐
                    C ─┴─> SONUC
       Adım, girdilerinin ortasına yerleşir; sol kaynak üstte, sağ kaynak altta. */
    const akisCiz = () => {
        const bir = veri.birlestirme || {}, adimlar = bir.adimlar || [];
        const imza_ = JSON.stringify([veri.tablolar.map(t => [t.ad, t.kolon]), adimlar.map(a => [a.id, a.ad, adimGirdi(a), a.tur, a.cikti_kolon, adimDurumu(a)]), bir.sonuclar || []]);
        if (imza_ === akisImza) return;
        akisImza = imza_;
        const el = adimKok.akis;
        el.textContent = "";
        const W = 250, H = 56, XB = 96, YB = 16, UST = 12;
        const dugum = {}, adimDerin = {};
        let enDerin = 0;
        /* adım derinlikleri (tablolar 0 sayılarak) ve tabloların sütunu */
        adimlar.forEach(a => { adimDerin[a.id] = 1 + Math.max.apply(null, adimGirdi(a).map(r => (r.tur === "adim" ? adimDerin[r.id] || 0 : 0)).concat([0])); enDerin = Math.max(enDerin, adimDerin[a.id]); });
        const tabloDerin = {};
        adimlar.forEach(a => adimGirdi(a).forEach(r => { if (r.tur === "tablo") tabloDerin[r.ad] = Math.min(tabloDerin[r.ad] === undefined ? 1e9 : tabloDerin[r.ad], adimDerin[a.id] - 1); }));
        veri.tablolar.forEach(t => {
            const kul = tabloDerin[t.ad] !== undefined;
            dugum["t:" + t.ad] = { kod: "t:" + t.ad, ad: gorunenAd(t), alt: "Tablo · " + ftBinlik(t.kolon) + " kolon", derinlik: kul ? tabloDerin[t.ad] : 0, y: null, sinif: "tablo" + (kul ? "" : " bos"),
                ipucu: gorunenAd(t) + (kul ? "" : " (henüz hiçbir adımda kullanılmıyor)") + ". Tabloyu açmak için basın.", git: () => sekmeSec(t.ad) };
        });
        adimlar.forEach((a, i) => {
            const d_ = adimDurumu(a);
            dugum["a:" + a.id] = { kod: "a:" + a.id, ad: a.ad, alt: "Adım " + (i + 1) + " · " + TIP_AD[adimTip(a)] + " · " + (a.sorun ? "kurulamıyor" : ftBinlik(a.cikti_kolon) + " kolon"), y: null,
                derinlik: adimDerin[a.id], sinif: "adim " + adimTip(a) + " " + d_[0], sonuc: (bir.sonuclar || []).indexOf(a.id) >= 0, girdi: adimGirdi(a).map((r, gi) => [dugum[refKod(r)], gi ? "sag" : ""]),
                ipucu: a.ad + " = " + (a.girdi_adlari || []).join(" + ") + " (" + TIP_AD[adimTip(a)].toLocaleLowerCase("tr") + "). Durum: " + d_[1] + ". Adımın kartına gitmek için basın.",
                git: () => { const k_ = adimK[a.id]; if (k_) k_.kok.scrollIntoView({ block: "center", behavior: "smooth" }); } };
        });
        const hepsi = Object.keys(dugum).map(k_ => dugum[k_]);
        const ADIM_Y = H + YB;
        for (let d = 0; d <= enDerin; d++) {
            const sutun = hepsi.filter(n => n.derinlik === d);
            /* adımlar: girdilerinin ortası */
            sutun.filter(n => n.girdi).forEach(n => { const ys = n.girdi.filter(g => g[0] && g[0].y !== null).map(g => g[0].y); n.y = ys.length ? ys.reduce((x, y) => x + y, 0) / ys.length : 0; });
            /* tablolar: kendisini kullanan (bir sonraki sütundaki) adımın öteki girdisinin yanına; sol üstte, sağ altta */
            let serbest = Math.max.apply(null, sutun.filter(n => n.girdi).map(n => n.y + ADIM_Y).concat([0]));
            adimlar.forEach(a => {
                if (adimDerin[a.id] !== d + 1) return;
                const g = adimGirdi(a).map(r => dugum[refKod(r)]);
                g.forEach((n, gi) => {
                    if (!n || n.girdi || n.derinlik !== d || n.y !== null) return;
                    const kardes = g.length > 1 ? g[1 - gi] : null;
                    n.y = kardes && kardes.y !== null ? kardes.y + (gi ? ADIM_Y : -ADIM_Y) : serbest;
                    serbest = Math.max(serbest, n.y + ADIM_Y);
                });
            });
            let bos_ = 0;
            sutun.forEach(n => { if (n.y === null) n.y = 1e6 + (bos_++); });                 /* kullanılmayan tablolar: sütunun altına */
            sutun.sort((x, y) => x.y - y.y);
            let alt = -1e9;
            sutun.forEach(n => { if (n.y >= 1e6) n.y = Math.max(alt, 0); n.y = Math.max(n.y, alt); alt = n.y + ADIM_Y; });
        }
        const enUst = Math.min.apply(null, hepsi.map(n => n.y).concat([0]));
        hepsi.forEach(n => { n.y -= enUst; });
        const en = (enDerin + 1) * W + enDerin * XB, boy = Math.max.apply(null, hepsi.map(n => n.y + H).concat([H])) + UST + 4;
        const tuval = elYap("div", "kts-akis");
        tuval.style.width = en + "px"; tuval.style.height = boy + "px";
        const svg = svgEl("svg", { width: en, height: boy, "aria-hidden": "true" });
        hepsi.forEach(n => {
            n.x = n.derinlik * (W + XB);
            (n.girdi || []).forEach((g, gi) => {
                if (!g[0]) return;
                const x1 = g[0].derinlik * (W + XB) + W, y1 = g[0].y + UST + H / 2, x2 = n.x, y2 = n.y + UST + H * (n.girdi.length < 2 ? 0.5 : gi ? 0.7 : 0.3), dx = (x2 - x1) / 2;
                svg.appendChild(svgEl("path", { "class": "kts-akis-ok" + (g[1] ? " " + g[1] : ""), d: "M" + x1 + " " + y1 + " C" + (x1 + dx) + " " + y1 + " " + (x2 - dx) + " " + y2 + " " + (x2 - 8) + " " + y2 }));
                svg.appendChild(svgEl("path", { "class": "kts-akis-uc", d: "M" + x2 + " " + y2 + " l-9 -5 l0 10 z" }));
            });
        });
        tuval.appendChild(svg);
        hepsi.forEach(n => {
            const b_ = elYap("button", "kts-akis-dugum " + n.sinif);
            b_.type = "button"; b_.title = n.ipucu;
            b_.style.left = n.x + "px"; b_.style.top = (n.y + UST) + "px"; b_.style.width = W + "px"; b_.style.height = H + "px";
            b_.append(elYap("b", "kts-akis-ad", n.ad), elYap("span", "kts-akis-alt", n.alt));
            if (n.sonuc) b_.appendChild(elYap("span", "kts-akis-sonuc", "Sonuç"));
            b_.onclick = n.git;
            tuval.appendChild(b_);
        });
        const kutu = elYap("div", "kts-akis-kutu");
        kutu.appendChild(tuval);
        el.appendChild(kutu);
        el.appendChild(elYap("div", "gl-not kts-akis-aciklama", adimlar.length
            ? "Soldan sağa okunur. Birleştirme adımında düz çizgi sol kaynağı (satırları belirler), kesikli çizgi sağ kaynağı (kolon ekler) gösterir; düzeltme ve özetleme adımının tek kaynağı vardır. Kenarlığı kesikli tablo henüz hiçbir adımda kullanılmıyor. Kutuya basınca o tablo ya da adım açılır."
            : "Henüz adım yok; tablolar tek tek duruyor. Aşağıdaki düğmelerle adım ekleyin: tabloyu düzeltin, işlem tablosundan değişken üretin ya da iki tabloyu birleştirin. Bir adımın çıktısını sonraki adımda kaynak olarak kullanabilirsiniz."));
    };

    const adimGuncel = (id, yoksa) => (id === YENI ? null : ((((veri || {}).birlestirme || {}).adimlar || []).find(x => x.id === id) || yoksa || null));
    const adimKartiKur = id => {
        const k = { kok: elYap("div", "kts-adim"), bas: elYap("div", "kts-adim-bas"), form: elYap("div", "kts-isk-form kts-adim-form"),
                    dugme: elYap("div", "kts-isk-dugme kts-adim-dugme"), sonuc: elYap("div", "kts-isk-sonuc kts-adim-sonuc") };
        k.no = elYap("span", "kts-bolum-no kts-adim-no", "");
        k.ad = elYap("b", "kts-adim-baslik", "");
        k.alt = elYap("span", "kts-adim-alt", "");
        k.durum = elYap("span", "kts-cip kts-adim-durum", "");
        k.silBtn = elYap("button", "dg-toplu-btn kts-adim-sil", id === YENI ? "Vazgeç" : "Adımı Sil");
        k.silBtn.type = "button";
        k.silBtn.onclick = () => {
            if (id === YENI) { delete adimForm[YENI]; adimlarCiz(); return; }
            k.silBtn.disabled = true;
            istek("adim_sil", { id: id, adim_kaynak: 1 }).then(() => { k.silBtn.disabled = false; });
        };
        k.tip = elYap("span", "kts-cip gri kts-adim-tip", "");
        k.bas.append(k.no, k.tip, k.ad, k.alt, k.durum, k.silBtn);
        k.kaydetBtn = elYap("button", "secim-onay kts-adim-kaydet", "Kaydet ve Denetle");
        k.kaydetBtn.type = "button";
        k.kaydetBtn.onclick = () => {
            adimMesgul[id] = "kaydet"; adimlarCiz();
            istek("adim_kaydet", { adim: adimGovde(id, adimForm[id]), adim_kaynak: 1 }).then(j => {
                delete adimMesgul[id];
                /* kaydedilen adımın formu sunucudaki haliyle yeniden kurulur (yeni adım kendi kartına geçer) */
                if (j && j.tamam && j.adim_id) { delete adimForm[id]; if (adimK[j.adim_id]) adimK[j.adim_id].formImza = ""; }
                adimlarCiz();
            });
        };
        const ekIste = (alan_, islem_, cevapAlani) => {
            const ek = adimEk[id] = adimEk[id] || {};
            const no_ = ++adimNo;
            ek[alan_] = { durum: "yukleniyor", no: no_ }; adimlarCiz();
            istek(islem_, { id: id }).then(j => {
                if ((ek[alan_] || {}).no !== no_) return;         /* (iptal edildi ya da yerine yenisi istendi: geç gelen cevap yok sayılır) */
                ek[alan_] = j && j.tamam && j[cevapAlani] ? { durum: "hazir", veri: j[cevapAlani], no: ++adimNo } : { durum: "hata", hata: hataMetni(j), no: ++adimNo };
                adimlarCiz();
            });
        };
        k.onzBtn = elYap("button", "dg-toplu-btn kts-adim-onz", "İlk Satırları Göster");
        k.onzBtn.type = "button";
        k.onzBtn.onclick = () => ekIste("onz", "adim_onizle", "adim_onizleme");
        k.sqlBtn = elYap("button", "dg-toplu-btn kts-adim-sql-btn", "Sorguyu Göster");
        k.sqlBtn.type = "button";
        k.sqlBtn.onclick = () => ekIste("sql", "adim_sql", "adim_sql");
        k.kirliNot = elYap("span", "kts-adim-kirli", "Kaydedilmemiş değişiklik var.");
        k.dugme.append(k.kaydetBtn, k.onzBtn, k.sqlBtn, k.kirliNot);
        const govde_ = elYap("div", "kts-adim-govde");
        govde_.append(k.form, k.dugme, k.sonuc);
        k.kok.append(k.bas, govde_);
        return k;
    };
    const adimDugmeCiz = (id, a, k) => {
        const f = adimForm[id], m = adimMesgul[id] || "", ek = adimEk[id] || {}, kirli = adimKirli(id, a);
        if (k.kirliydi !== kirli) { k.kirliydi = kirli; setTimeout(() => { if (!kapandi && veri) bazCiz(); }, 0); }
        const tam_ = adimTam(f);
        k.kaydetBtn.disabled = !!m || !tam_[0];
        k.kaydetBtn.title = m ? "" : !tam_[0] ? tam_[1] : "Adımı kaydeder ve denetler";
        const hazir = !!a && !kirli && !a.sorun;
        k.onzBtn.disabled = !hazir || (ek.onz && ek.onz.durum === "yukleniyor");
        k.onzBtn.title = !a || kirli ? "Önce adımı kaydedin" : a.sorun ? "Adım bu haliyle kurulamıyor" : "Adımın çıktısının ilk satırları getirilir";
        k.sqlBtn.hidden = !(a && a.motor === "veritabanı");
        k.sqlBtn.disabled = !hazir || (ek.sql && ek.sql.durum === "yukleniyor");
        k.sqlBtn.title = "Adımın çıktısını veren sorgu; kopyalayıp kendi SQL adımınızda çalıştırabilirsiniz";
        k.kirliNot.hidden = !(a && kirli);
    };
    /* ---- TEK KAYNAKLI ADIMLARIN FORMU (düzeltme, özetleme). Yazı kutuları formu yeniden çizmez (odak kaybolmasın);
       satır ekleme / çıkarma ve seçim değişiklikleri çizer. ---- */
    const adimDag = {};         /* "tablo|kolon" -> { durum, veri | hata }: değer kırılımı için kolonun değerleri ve oranları */
    const dagAnahtar = kk_ => kk_[0] + "|" + kk_[1];
    const dagIste = kk_ => {
        const an = dagAnahtar(kk_);
        if (adimDag[an]) return;
        adimDag[an] = { durum: "yukleniyor" };
        istek("dagilim", { tablo: kk_[0], kolon: kk_[1], sessiz: 1 }).then(j => {
            adimDag[an] = j && j.tamam && j.dagilim ? { durum: "hazir", veri: j.dagilim } : { durum: "hata", hata: hataMetni(j) };
            adimlarCiz();
        });
    };
    const metinGiris = (deger, yer, degisince, sinif, tip) => {
        const g_ = document.createElement("input");
        g_.type = tip || "text"; g_.value = deger || ""; g_.className = sinif || "";
        if (yer) g_.placeholder = yer;
        g_.oninput = () => degisince(g_.value);
        return g_;
    };
    const satirX = (baslik, tikla) => { const x_ = elYap("button", "kts-isk-cip-x kts-don-x", "×"); x_.type = "button"; x_.title = baslik; x_.setAttribute("aria-label", baslik); x_.onclick = tikla; return x_; };
    const kucukDugme = (metin, sinif, tikla, baslik) => { const b_ = elYap("button", "dg-toplu-btn " + sinif, metin); b_.type = "button"; if (baslik) b_.title = baslik; b_.onclick = tikla; return b_; };
    const isaretKutu = (metin, secili, degisince, sinif) => {
        const l = elYap("label", "kts-adim-hepsi" + (sinif ? " " + sinif : "")), c = document.createElement("input");
        c.type = "checkbox"; c.checked = !!secili; c.onchange = () => degisince(c.checked);
        l.append(c, document.createTextNode(" " + metin));
        return l;
    };
    const donSatir = sinif => elYap("div", "kts-adim-cift kts-don-satir" + (sinif ? " " + sinif : ""));
    const donNot = metin => elYap("div", "gl-not kts-don-not", metin);
    /* çoklu kolon seçimi: seçilenler çip olarak, yanında «ekle» listesi */
    const kolonCipleri = (secili, kolonlar, etiket, degisti, enCok, sinif) => {
        const d_ = elYap("div", "kts-isk-anahtar kts-don-cipler" + (sinif ? " " + sinif : ""));
        secili.forEach((c, n_) => { const cip = elYap("span", "kts-isk-cip", c); cip.appendChild(satirX(c + " kolonunu çıkar", () => { secili.splice(n_, 1); degisti(); })); d_.appendChild(cip); });
        if (secili.length < enCok) {
            const s_ = iskSec([["", kolonlar.length ? etiket : "Önce kaynağı seçin"]].concat(kolonlar.filter(c => secili.indexOf(c) < 0).map(c => [c, c])), "", v => { if (v) { secili.push(v); degisti(); } }, !kolonlar.length);
            s_.classList.add("kts-don-cip-ekle"); s_.setAttribute("aria-label", etiket);
            d_.appendChild(s_);
        }
        return d_;
    };
    const TIP_ETIKET = { "sayı": "Sayı", "metin": "Metin", "tarih": "Tarih" };
    const duzeltAlanlari = (el, f, kk, yan, ciz) => {
        const bir = veri.birlestirme || {}, islemler = bir.islemler || {}, tipler = (bir.deger_tipleri || []).map(t_ => [t_, TIP_ETIKET[t_] || t_]);
        const kolonSec = (deger, degisince, uygun) => iskSec([["", kk.length ? "Kolon seçin" : "Önce kaynağı seçin"]].concat(kk.filter(uygun || (() => true)).map(c => [c, c])), deger, degisince, !kk.length);
        /* 1) SATIR SÜZGECİ */
        const sz = elYap("div", "kts-don-liste kts-don-suz");
        f.suz.forEach((k_, n_) => {
            const st = donSatir(), degersiz = k_.islem === "bos" || k_.islem === "dolu";
            const metinDuzelt = () => { if (k_.tip === "metin" && METIN_ISLEM.indexOf(k_.islem) < 0) k_.islem = "="; };
            const s1 = kolonSec(k_.kolon, v => { k_.kolon = v; if (v) k_.tip = degerTipi(f.kaynak, v); metinDuzelt(); ciz(); });
            s1.classList.add("kts-don-kolon"); s1.setAttribute("aria-label", (n_ + 1) + ". koşulun kolonu");
            const s2 = iskSec(Object.keys(islemler).filter(i_ => k_.tip !== "metin" || METIN_ISLEM.indexOf(i_) >= 0).map(i_ => [i_, islemler[i_]]), k_.islem, v => { k_.islem = v; ciz(); });
            s2.classList.add("kts-don-islem"); s2.setAttribute("aria-label", (n_ + 1) + ". koşulun işlemi");
            st.append(s1, s2);
            if (!degersiz) {
                const s3 = iskSec(tipler, k_.tip, v => { k_.tip = v; metinDuzelt(); ciz(); });
                s3.classList.add("kts-don-tip"); s3.setAttribute("aria-label", (n_ + 1) + ". koşulun değer tipi");
                const g_ = metinGiris(k_.deger, k_.islem === "icinde" ? "Virgülle ayırın: A, B, C" : k_.tip === "tarih" ? "YYYY-AA-GG" : k_.tip === "sayı" ? "Ör. 100" : "Değer", v => { k_.deger = v; yan(); },
                                      "kts-don-deger", k_.tip === "tarih" && k_.islem !== "icinde" ? "date" : "text");
                g_.setAttribute("aria-label", (n_ + 1) + ". koşulun değeri");
                st.append(s3, g_);
            }
            st.appendChild(satirX("Bu koşulu çıkar", () => { f.suz.splice(n_, 1); ciz(); }));
            sz.appendChild(st);
        });
        const szE = kucukDugme("Koşul Ekle", "kts-don-suz-ekle", () => { f.suz.push({ kolon: "", islem: "=", tip: "sayı", deger: "" }); ciz(); }, "Satırları bir kolonun değerine göre süzer");
        szE.disabled = !kk.length;
        sz.appendChild(szE);
        sz.appendChild(donNot(f.suz.length > 1 ? "Koşulların hepsini birden sağlayan satırlar kalır. Değeri boş olan satır hiçbir karşılaştırmayı sağlamaz." : "Koşulu sağlayan satırlar kalır, sağlamayanlar çıktıya girmez. Koşul yoksa bütün satırlar kalır."));
        el.appendChild(alanKutu("Satır Süzgeci", sz, "kts-adim-genis kts-don-alan"));
        /* 2) BOŞ DEĞERLERİ DOLDUR */
        const dl = elYap("div", "kts-don-liste kts-don-doldur");
        f.doldur.forEach((d, n_) => {
            const st = donSatir();
            const s1 = kolonSec(d.kolon, v => { d.kolon = v; if (v) d.tip = degerTipi(f.kaynak, v); ciz(); }, c => c === d.kolon || !f.doldur.some(q => q.kolon === c));
            s1.classList.add("kts-don-kolon"); s1.setAttribute("aria-label", (n_ + 1) + ". doldurmanın kolonu");
            const s3 = iskSec(tipler, d.tip, v => { d.tip = v; ciz(); });
            s3.classList.add("kts-don-tip"); s3.setAttribute("aria-label", (n_ + 1) + ". doldurmanın değer tipi");
            const g_ = metinGiris(d.deger, d.tip === "sayı" ? "Ör. 0" : d.tip === "tarih" ? "YYYY-AA-GG" : "Ör. BILINMIYOR", v => { d.deger = v; yan(); }, "kts-don-deger", d.tip === "tarih" ? "date" : "text");
            g_.setAttribute("aria-label", (n_ + 1) + ". doldurmanın değeri");
            st.append(s1, elYap("span", "kts-adim-esit", "boşsa"), s3, g_, satirX("Bu doldurmayı çıkar", () => { f.doldur.splice(n_, 1); ciz(); }));
            dl.appendChild(st);
        });
        const dlE = kucukDugme("Doldurma Ekle", "kts-don-doldur-ekle", () => { f.doldur.push({ kolon: "", tip: "sayı", deger: "" }); ciz(); }, "Bir kolonun boş değerlerinin yerine yazılacak değeri belirler");
        dlE.disabled = !kk.length;
        dl.appendChild(dlE);
        el.appendChild(alanKutu("Boş Değerleri Doldur", dl, "kts-adim-genis kts-don-alan"));
        /* 3) TEKİLLEŞTİRME */
        const tk = elYap("div", "kts-don-liste kts-don-tekil");
        tk.appendChild(isaretKutu("Tekrar eden satırları teke indir", f.tekil.acik, v => { f.tekil.acik = v; ciz(); }, "kts-don-tekil-ac"));
        if (f.tekil.acik) {
            tk.appendChild(kolonCipleri(f.tekil.anahtar, kk.filter(c => c !== f.tekil.sirala), "Anahtar kolon ekle", ciz, 6, "kts-don-tekil-anahtar"));
            if (f.tekil.anahtar.length) {
                const st = donSatir();
                const s1 = kolonSec(f.tekil.sirala, v => { f.tekil.sirala = v; ciz(); }, c => f.tekil.anahtar.indexOf(c) < 0);
                s1.options[0].textContent = "Sıralama kolonu seçin";
                s1.classList.add("kts-don-sirala"); s1.setAttribute("aria-label", "Hangi satırın kalacağını belirleyen sıralama kolonu");
                const s2 = iskSec([["son", "En büyük değerli satır kalsın (ör. en yeni tarih)"], ["ilk", "En küçük değerli satır kalsın (ör. en eski tarih)"]], f.tekil.yon, v => { f.tekil.yon = v; ciz(); });
                s2.classList.add("kts-don-yon"); s2.setAttribute("aria-label", "Kalacak satır");
                st.append(s1, s2);
                tk.append(st, donNot("Her anahtar için tek satır kalır: sıralama kolonunda seçtiğiniz uçtaki satır."));
            } else tk.appendChild(donNot("Anahtar seçmezseniz birebir aynı satırlar teke iner. Anahtar seçerseniz (ör. müşteri numarası) her anahtar için tek satır kalır."));
        }
        el.appendChild(alanKutu("Tekilleştirme", tk, "kts-adim-genis kts-don-alan"));
        /* 4) ÇIKTIDA KALACAK KOLONLAR */
        const kl = elYap("div", "kts-adim-kolon kts-don-kolonlar");
        const hl = isaretKutu("Bütün kolonlar kalsın" + (kk.length ? " (" + ftBinlik(kk.length) + " kolon)" : ""), f.hepsi, v => { f.hepsi = v; if (!v && !duzeltSecili(f).length) kk.forEach(c => f.kolonlar.add(c)); ciz(); }, "kts-don-hepsi");
        hl.querySelector("input").disabled = !kk.length;
        kl.appendChild(hl);
        if (!f.hepsi) {
            const arac = elYap("div", "kts-tablo-arac");
            const ara_ = metinGiris(f.ara, "Kolon adında ara", v => { f.ara = v; listeCiz(); }, "gl-ara kts-adim-kolon-ara", "search");
            ara_.setAttribute("aria-label", "Çıktıda kalacak kolonlarda ara");
            const sayac = elYap("span", "gl-dg-gorunen kts-adim-kolon-sayi", "");
            const liste = elYap("div", "kts-adim-kolon-liste");
            const sayacYaz = () => { sayac.textContent = ftBinlik(duzeltSecili(f).length) + " / " + ftBinlik(kk.length) + " kolon seçili"; };
            const listeCiz = () => {
                liste.textContent = "";
                const q = (f.ara || "").trim().toLocaleLowerCase("tr");
                const gor_ = kk.filter(c => !q || c.toLocaleLowerCase("tr").includes(q));
                gor_.forEach(c => {
                    const l = elYap("label", "kts-adim-kolon-sec"), cb = document.createElement("input");
                    cb.type = "checkbox"; cb.checked = f.kolonlar.has(c);
                    cb.onchange = () => { if (cb.checked) f.kolonlar.add(c); else f.kolonlar.delete(c); sayacYaz(); yan(); };
                    l.append(cb, document.createTextNode(" " + c));
                    liste.appendChild(l);
                });
                if (!gor_.length) liste.appendChild(elYap("div", "gl-not", "Aramaya uyan kolon yok."));
                return gor_;
            };
            arac.append(ara_, sayac, kucukDugme("Görünenleri Seç", "kts-adim-kolon-sec-hepsi", () => { listeCiz().forEach(c => f.kolonlar.add(c)); listeCiz(); sayacYaz(); yan(); }),
                        kucukDugme("Görünenleri Bırak", "kts-adim-kolon-birak", () => { listeCiz().forEach(c => f.kolonlar.delete(c)); listeCiz(); sayacYaz(); yan(); }));
            kl.append(arac, liste);
            listeCiz(); sayacYaz();
        }
        el.appendChild(alanKutu("Çıktıda Kalacak Kolonlar", kl, "kts-adim-genis kts-don-alan"));
        /* 4b) YENİ KOLONLAR: tabloda olmayan dönem / segment / hedef, kaynak kolonlardan üretilir.
           Dönem: tarih kolonundan YYYYAA. Segment: bir kolona sıralı kurallar (ilk uyan kuralın adı; hiçbiri uymazsa «diğer»).
           Hedef: koşulların hepsi sağlanan satırda 1, değilse 0. */
        f.turet = f.turet || [];
        const islemSec = (k_, kolon, etiket) => { const metin_ = degerTipi(f.kaynak, kolon) === "metin"; if (metin_ && METIN_ISLEM.indexOf(k_.islem) < 0) k_.islem = "=";
            const s_ = iskSec(Object.keys(islemler).filter(i_ => !metin_ || METIN_ISLEM.indexOf(i_) >= 0).map(i_ => [i_, islemler[i_]]), k_.islem, v => { k_.islem = v; ciz(); }); s_.classList.add("kts-don-islem"); s_.setAttribute("aria-label", etiket); return s_; };
        const degerGiris = (k_, kolon, etiket) => { const tp_ = degerTipi(f.kaynak, kolon);
            const g_ = metinGiris(k_.deger, k_.islem === "icinde" ? "Virgülle ayırın: A, B, C" : tp_ === "tarih" ? "YYYY-AA-GG" : tp_ === "sayı" ? "Ör. 100" : "Değer", v => { k_.deger = v; yan(); }, "kts-don-deger", tp_ === "tarih" && k_.islem !== "icinde" ? "date" : "text");
            g_.setAttribute("aria-label", etiket); return g_; };
        const tr = elYap("div", "kts-don-liste kts-don-turet");
        f.turet.forEach((t_, n_) => {
            const kutu = elYap("div", "kts-turet-kutu kts-turet-" + t_.tur);
            const st = donSatir();
            if (siraTuru(t_.tur)) {
                /* SIRA KOLONU: tanımı planla gelir; burada adı değişir ya da kolon çıkarılır */
                const h_ = t_.ham || {}, gA_ = metinGiris(t_.ad, "Yeni kolonun adı (harf, rakam, _)", v => { t_.ad = v; yan(); }, "kts-don-deger kts-turet-ad");
                gA_.setAttribute("aria-label", (n_ + 1) + ". yeni kolonun adı");
                const tn_ = (t_.tur === "onceki" ? "Bir önceki işlemin " + (h_.kolon || "") + " değeri" : "Bir önceki işlemden bu yana süre (" + (h_.birim === "dakika" ? "dakika" : "gün") + ")")
                    + ": " + (h_.anahtar || []).join(", ") + " içinde " + (h_.zaman || "") + " sırasıyla" + ((h_.sira || []).length ? " (eşit zamanda " + h_.sira.join(", ") + ")" : "");
                st.append(gA_, elYap("span", "kts-turet-etiket kts-turet-sira-metin", tn_), satirX("Bu yeni kolonu çıkar", () => { f.turet.splice(n_, 1); ciz(); }));
                kutu.appendChild(st); tr.appendChild(kutu);
                return;
            }
            const sT = iskSec([["donem", "Dönem"], ["segment", "Segment"], ["hedef", "Hedef"]], t_.tur, v => { f.turet[n_] = Object.assign(turetYeni(v), { ad: t_.ad === turetYeni(t_.tur).ad ? turetYeni(v).ad : t_.ad }); ciz(); });
            sT.classList.add("kts-turet-tur"); sT.setAttribute("aria-label", (n_ + 1) + ". yeni kolonun türü");
            const gA = metinGiris(t_.ad, "Yeni kolonun adı (harf, rakam, _)", v => { t_.ad = v; yan(); }, "kts-don-deger kts-turet-ad");
            gA.setAttribute("aria-label", (n_ + 1) + ". yeni kolonun adı");
            st.append(sT, gA);
            if (t_.tur !== "hedef") {
                const tarihMi = c => { const b_ = kaynakBilgi(f.kaynak)[c] || {}; return b_.bicim === "tarih" || b_.bicim === "yyyymmdd"; };
                const sK = kolonSec(t_.kolon, v => { t_.kolon = v; ciz(); }, t_.tur === "donem" ? tarihMi : null);
                sK.classList.add("kts-don-kolon", "kts-turet-kolon"); sK.setAttribute("aria-label", t_.tur === "donem" ? "Dönemin üretileceği tarih kolonu" : "Segmentin üretileceği kolon");
                st.appendChild(sK);
            }
            st.appendChild(satirX("Bu yeni kolonu çıkar", () => { f.turet.splice(n_, 1); ciz(); }));
            kutu.appendChild(st);
            if (t_.tur === "segment") {
                t_.kurallar.forEach((k_, m_) => {
                    const sr = donSatir("kts-turet-kural"), degersiz = k_.islem === "bos" || k_.islem === "dolu";
                    sr.appendChild(islemSec(k_, t_.kolon, (m_ + 1) + ". kuralın işlemi"));
                    if (!degersiz) sr.appendChild(degerGiris(k_, t_.kolon, (m_ + 1) + ". kuralın değeri"));
                    const gS = metinGiris(k_.ad, "Segmentin adı", v => { k_.ad = v; yan(); }, "kts-don-deger kts-turet-segment-ad");
                    gS.setAttribute("aria-label", (m_ + 1) + ". kuralın segment adı");
                    sr.append(gS, satirX("Bu kuralı çıkar", () => { t_.kurallar.splice(m_, 1); ciz(); }));
                    kutu.appendChild(sr);
                });
                const sd = donSatir("kts-turet-diger");
                const gD = metinGiris(t_.diger, "Hiçbir kurala uymayanların adı", v => { t_.diger = v; yan(); }, "kts-don-deger kts-turet-diger-ad");
                gD.setAttribute("aria-label", "Hiçbir kurala uymayan satırların segment adı");
                sd.append(kucukDugme("Kural Ekle", "kts-turet-kural-ekle", () => { t_.kurallar.push({ islem: "icinde", deger: "", ad: "" }); ciz(); }), elYap("span", "kts-turet-etiket", "Hiçbirine uymayan:"), gD);
                kutu.appendChild(sd);
            } else if (t_.tur === "hedef") {
                t_.kosullar.forEach((k_, m_) => {
                    const sr = donSatir("kts-turet-kosul"), degersiz = k_.islem === "bos" || k_.islem === "dolu";
                    const sK = kolonSec(k_.kolon, v => { k_.kolon = v; ciz(); });
                    sK.classList.add("kts-don-kolon"); sK.setAttribute("aria-label", (m_ + 1) + ". hedef koşulunun kolonu");
                    sr.append(sK, islemSec(k_, k_.kolon, (m_ + 1) + ". hedef koşulunun işlemi"));
                    if (!degersiz) sr.appendChild(degerGiris(k_, k_.kolon, (m_ + 1) + ". hedef koşulunun değeri"));
                    sr.appendChild(satirX("Bu koşulu çıkar", () => { t_.kosullar.splice(m_, 1); ciz(); }));
                    kutu.appendChild(sr);
                });
                kutu.appendChild(kucukDugme("Koşul Ekle", "kts-turet-kosul-ekle", () => { t_.kosullar.push({ kolon: "", islem: "=", deger: "" }); ciz(); }));
            }
            tr.appendChild(kutu);
        });
        const trE = kucukDugme("Yeni Kolon Ekle", "kts-don-turet-ekle", () => { f.turet.push(turetYeni(["donem", "segment", "hedef"].find(x => !f.turet.some(q => q.tur === x)) || "segment")); ciz(); }, "Tabloda olmayan dönem, segment ya da hedef kolonunu kaynak kolonlardan üretir");
        trE.disabled = !kk.length;
        tr.appendChild(trE);
        if (f.turet.length) tr.appendChild(donNot("Dönem: tarihten YYYYAA. Segment: ilk uyan kuralın adı. Hedef: koşulların hepsi sağlanıyorsa 1, değilse 0."));
        el.appendChild(alanKutu("Yeni Kolonlar (Dönem, Segment, Hedef)", tr, "kts-adim-genis kts-don-alan"));
        /* 5) YENİDEN ADLANDIRMA */
        const ad_ = elYap("div", "kts-don-liste kts-don-adlar");
        f.adlar.forEach((x, n_) => {
            const st = donSatir();
            const s1 = kolonSec(x.kolon, v => { x.kolon = v; ciz(); }, c => c === x.kolon || !f.adlar.some(q => q.kolon === c));
            s1.classList.add("kts-don-kolon"); s1.setAttribute("aria-label", (n_ + 1) + ". yeniden adlandırılacak kolon");
            const g_ = metinGiris(x.ad, "Yeni ad (harf, rakam, _)", v => { x.ad = v; yan(); }, "kts-don-deger kts-don-yeni-ad");
            g_.maxLength = 30; g_.setAttribute("aria-label", (n_ + 1) + ". kolonun yeni adı");
            st.append(s1, elYap("span", "kts-adim-esit", "yeni adı"), g_, satirX("Bu yeni adı çıkar", () => { f.adlar.splice(n_, 1); ciz(); }));
            ad_.appendChild(st);
        });
        const adE = kucukDugme("Yeni Ad Ekle", "kts-don-ad-ekle", () => { f.adlar.push({ kolon: "", ad: "" }); ciz(); }, "Bir kolonun çıktıdaki adını değiştirir");
        adE.disabled = !kk.length;
        ad_.appendChild(adE);
        el.appendChild(alanKutu("Kolonları Yeniden Adlandır", ad_, "kts-adim-genis kts-don-alan"));
        el.appendChild(elYap("div", "gl-not kts-isk-alan kts-adim-genis kts-don-sira", "İşlemler şu sırayla uygulanır: önce süzgeç, sonra boş doldurma, sonra tekilleştirme, en son kolon seçimi ve yeni adlar."));
    };
    const ozetleAlanlari = (el, f, kk, bilgi, krKoken, yan, ciz) => {
        const bir = veri.birlestirme || {}, islevler = bir.islevler || {}, bicimler = bir.bicimler || {};
        const tb = bir.tarif || {}, t = f.tarif || (f.tarif = tarifBos());
        /* ÜRETİM SINIRI YOK. ozellik_en_cok yalnız teknik emniyettir (yanlış bir çarpım sunucuyu kilitlemesin) */
        const enCokOz = Number(bir.ozellik_en_cok || 0), enCokDeger = Number(bir.deger_en_cok || 0);
        const sayac = elYap("span", "kts-cip kts-oz-sayac", "");
        const sayacYaz = () => {
            const n_ = ozellikSayisi(f), fazla = enCokOz > 0 && n_ > enCokOz;
            sayac.textContent = ftBinlik(n_) + " değişken üretilecek";
            sayac.className = "kts-cip kts-oz-sayac " + (fazla ? "kirmizi" : n_ ? "mavi" : "gri");
            sayac.title = fazla ? "Tek adımda " + ftBinlik(enCokOz) + " değişkenden fazlası sunucunun belleğini zorlar: birlikte süzülen boyut sayısını azaltın ya da tarifi iki özetleme adımına bölün"
                : t.acik ? "Ölçü sayısı × süzgeç birleşimi sayısı × pencere sayısı" : "Ölçü sayısı × (1 + seçilen değer sayısı) × pencere sayısı";
        };
        /* geniş tarif açıkken ölçü listesine tarihe dayalı ölçüler eklenir (gün sayısı, en yeni / en eski işlem) */
        const islevSecenek = Object.keys(islevler).map(i_ => [i_, islevler[i_]]).concat(t.acik ? Object.keys(tb.islevler || {}).map(i_ => [i_, tb.islevler[i_]]) : []);
        const yan2 = () => { sayacYaz(); yan(); };
        /* 1) ANAHTAR */
        const an = elYap("div", "kts-don-liste");
        an.append(kolonCipleri(f.anahtar, kk, "Anahtar kolon ekle", ciz, 6, "kts-oz-anahtar"), donNot("Çıktıda her anahtar için tek satır olur (ör. müşteri numarası; gözlem ayı da varsa müşteri ve gözlem ayı)."));
        el.appendChild(alanKutu("Anahtar Kolonlar", an, "kts-adim-genis kts-don-alan"));
        /* 2) ÖLÇÜLER */
        const ol = elYap("div", "kts-don-liste kts-oz-olcu");
        f.olculer.forEach((o, n_) => {
            const st = donSatir();
            const s1 = iskSec(islevSecenek, o.islev, v => { o.islev = v; if (kolonsuzMu(v)) o.kolon = ""; ciz(); });
            s1.classList.add("kts-oz-islev"); s1.setAttribute("aria-label", (n_ + 1) + ". ölçünün işlevi");
            st.appendChild(s1);
            if (!kolonsuzMu(o.islev)) {
                const s2 = iskSec([["", kk.length ? "Kolon seçin" : "Önce kaynağı seçin"]].concat(kk.map(c => [c, c])), o.kolon, v => { o.kolon = v; ciz(); }, !kk.length);
                s2.classList.add("kts-oz-olcu-kolon"); s2.setAttribute("aria-label", (n_ + 1) + ". ölçünün kolonu");
                st.appendChild(s2);
            }
            if (f.olculer.length > 1) st.appendChild(satirX("Bu ölçüyü çıkar", () => { f.olculer.splice(n_, 1); ciz(); }));
            ol.appendChild(st);
        });
        ol.appendChild(kucukDugme("Ölçü Ekle", "kts-oz-olcu-ekle", () => { f.olculer.push({ islev: "toplam", kolon: "" }); ciz(); }, "Hesaplanacak yeni bir ölçü ekler (ör. tutarın toplamı)"));
        el.appendChild(alanKutu("Ölçüler (Ne Hesaplanacak)", ol, "kts-adim-genis kts-don-alan"));
        /* 3) DEĞER BAZINDA: ölçüler bir kolonun seçilen değerleri için AYRI AYRI da hesaplanır */
        const kr = elYap("div", "kts-don-liste kts-oz-kirilim"), kf = f.kirilim;
        if (t.acik) kr.appendChild(donNot("Süzgeç boyutları açıkken değer kırılımı aşağıda «Kolonun değeri» türünde boyut olarak tanımlanır."));
        else kr.appendChild(isaretKutu("Ölçüleri bir kolonun değerleri için ayrı ayrı da hesapla (ör. kanal = MOBIL olan işlemlerin tutarı)", kf.acik, v => { kf.acik = v; ciz(); }, "kts-oz-kirilim-ac"));
        if (kf.acik && !t.acik) {
            const st = donSatir();
            const s1 = iskSec([["", kk.length ? "Kolon seçin" : "Önce kaynağı seçin"]].concat(kk.map(c => [c, c + ((bilgi[c] || {}).kategorik ? " (kategorik)" : "")])), kf.kolon,
                              v => { kf.kolon = v; kf.degerler = []; kf.tip = v && degerTipi(f.kaynak, v) === "sayı" ? "sayı" : "metin"; ciz(); }, !kk.length);
            s1.classList.add("kts-oz-kirilim-kolon"); s1.setAttribute("aria-label", "Değerlerine göre ayrılacak kolon");
            st.appendChild(s1);
            kr.appendChild(st);
            const dag = krKoken ? adimDag[dagAnahtar(krKoken)] : null;
            if (kf.kolon && dag && dag.durum === "yukleniyor") kr.appendChild(elYap("div", "gl-not kts-is", "Kolonun değerleri getiriliyor."));
            else if (kf.kolon && dag && dag.durum === "hazir") {
                const vv = dag.veri.degerler || [], say_ = elYap("span", "gl-dg-gorunen kts-oz-deger-sayi", "");
                const sayYaz = () => { say_.textContent = ftBinlik(kf.degerler.length) + " / " + ftBinlik(vv.length) + " değer seçili" + (enCokDeger ? " (en çok " + ftBinlik(enCokDeger) + ")" : ""); };
                const liste = elYap("div", "kts-adim-kolon-liste kts-oz-deger-liste");
                vv.forEach(r_ => {
                    const dg = String(r_[0]), l = elYap("label", "kts-adim-kolon-sec"), cb = document.createElement("input");
                    cb.type = "checkbox"; cb.checked = kf.degerler.indexOf(dg) >= 0;
                    cb.onchange = () => {
                        const n_ = kf.degerler.indexOf(dg);
                        if (cb.checked && n_ < 0) { if (enCokDeger && kf.degerler.length >= enCokDeger) { cb.checked = false; return; } kf.degerler.push(dg); }
                        else if (!cb.checked && n_ >= 0) kf.degerler.splice(n_, 1);
                        sayYaz(); yan2();
                    };
                    l.append(cb, document.createTextNode(" " + dg + " · " + ftOran(r_[2])));
                    l.title = dg + ": " + ftBinlik(r_[1]) + " satır";
                    liste.appendChild(l);
                });
                kr.append(say_, liste, donNot("Değerler ve oranları kaynak tablonun kolon özetinden gelir (oran: değerin satırlardaki payı). Seçtiğiniz her değer için ölçüler ayrıca hesaplanır; kırılımsız hali de çıktıda kalır."));
                sayYaz();
            } else if (kf.kolon) {
                const g_ = metinGiris(kf.degerler.join(", "), "Değerleri virgülle ayırın: A, B, C", v => { const c = []; v.split(",").forEach(p => { p = p.trim(); if (p && c.indexOf(p) < 0) c.push(p); }); kf.degerler = c; yan2(); }, "kts-don-deger kts-oz-deger-el");
                g_.setAttribute("aria-label", "Kırılım değerleri");
                const st2 = donSatir(); st2.appendChild(g_);
                kr.append(st2, donNot("Bu kolonun değer listesi yok (kategorik değil, özeti henüz hesaplanmadı ya da bir adımda üretildi); değerleri elle yazın."));
            }
        }
        el.appendChild(alanKutu("Değer Bazında Değişkenler", kr, "kts-adim-genis kts-don-alan"));
        /* 4) ZAMAN PENCERELERİ: son N ay (referans ayından ÖNCEKİ N takvim ayı; referans ayı girmez) */
        const zm = elYap("div", "kts-don-liste kts-oz-zaman"), z = f.zaman;
        zm.appendChild(isaretKutu("Ölçüleri zaman pencerelerinde hesapla (ör. son 3, 6, 12 ay)", z.acik, v => { z.acik = v; ciz(); }, "kts-oz-zaman-ac"));
        if (z.acik) {
            const tarihli = c => c + ((bilgi[c] || {}).bicim ? " (" + (bicimler[bilgi[c].bicim] || "tarih") + ")" : "");
            const kolSec = (deger, degisince, haric) => iskSec([["", kk.length ? "Kolon seçin" : "Önce kaynağı seçin"]].concat(kk.filter(c => c !== haric).map(c => [c, tarihli(c)])), deger, degisince, !kk.length);
            const bicSec = (deger, degisince) => iskSec([["", "Tarih biçimi seçin"]].concat(Object.keys(bicimler).map(b_ => [b_, bicimler[b_]])), deger, degisince);
            const etiket = m => elYap("span", "kts-don-etiket", m);
            const s1 = kolSec(z.kolon, v => { z.kolon = v; z.bicim = (bilgi[v] || {}).bicim || ""; ciz(); }, z.refTur === "kolon" ? z.refKolon : "");
            s1.classList.add("kts-oz-tarih-kolon"); s1.setAttribute("aria-label", "Olayın tarih kolonu");
            const s2 = bicSec(z.bicim, v => { z.bicim = v; ciz(); });
            s2.classList.add("kts-oz-tarih-bicim"); s2.setAttribute("aria-label", "Olay tarihinin biçimi");
            const st1 = donSatir(); st1.append(etiket("Olay tarihi"), s1, s2);
            /* «kimliğin son işlem tarihi»: referans tarihi OLMAYAN tabloda, kullanıcı açıkça seçerse (yalnız süzgeç boyutları /
               gün aralıkları açıkken; ay penceresi kurulmaz) */
            const s3 = iskSec([["sabit", "Sabit bir tarih (bütün satırlar için aynı)"], ["kolon", "Aynı satırdaki bir kolon (ör. gözlem ayı)"]]
                .concat(t.acik || z.refTur === "son_olay" ? [["son_olay", "Kimliğin kendi son işlem tarihi (referans tarihi yoksa)"]] : []), z.refTur, v => { z.refTur = v; ciz(); });
            s3.classList.add("kts-oz-ref-tur"); s3.setAttribute("aria-label", "Referans tarihinin türü");
            const st2 = donSatir(); st2.append(etiket("Referans tarihi"), s3);
            if (z.refTur === "son_olay") { /* ek giriş yok */ }
            else if (z.refTur === "kolon") {
                const s4 = kolSec(z.refKolon, v => { z.refKolon = v; z.refBicim = (bilgi[v] || {}).bicim || ""; ciz(); }, z.kolon);
                s4.classList.add("kts-oz-ref-kolon"); s4.setAttribute("aria-label", "Referans tarihi kolonu");
                const s5 = bicSec(z.refBicim, v => { z.refBicim = v; ciz(); });
                s5.classList.add("kts-oz-ref-bicim"); s5.setAttribute("aria-label", "Referans tarihinin biçimi");
                st2.append(s4, s5, isaretKutu("Dönemin bitimi (dönem dahil)", !!z.refSonu, v => { z.refSonu = v; ciz(); }, "kts-oz-ref-sonu"));
            } else {
                const g_ = metinGiris(z.refTarih, "", v => { z.refTarih = v; yan2(); }, "kts-don-deger kts-oz-ref-tarih", "date");
                g_.setAttribute("aria-label", "Referans tarihi");
                st2.appendChild(g_);
            }
            const g2 = metinGiris(z.pencereler, "Ay sayıları: 3, 6, 12", v => { z.pencereler = v; yan2(); }, "kts-don-deger kts-oz-pencere");
            g2.setAttribute("aria-label", "Pencereler (ay)");
            const st3 = donSatir(); st3.append(etiket("Pencereler (ay)"), g2);
            /* GÜN PENCERELERİ: «son N gün», referans gününden önceki N gün (referans günü girmez). Tarih gün içermeli. */
            const g3 = metinGiris(z.gunPencereler, "Gün sayıları: 3, 7, 14", v => { z.gunPencereler = v; yan2(); }, "kts-don-deger kts-oz-gun-pencere");
            g3.setAttribute("aria-label", "Pencereler (gün)");
            g3.onchange = () => { if (t.acik) ciz(); };       /* bant düğmelerinin durumu yenilensin */
            const st4 = donSatir(); st4.append(etiket("Pencereler (gün)"), g3);
            /* SAAT PENCERELERİ: «son N saat», referans anından önceki N saat. Olay tarihi saat taşımalı. */
            const g4 = metinGiris(z.saatPencereler || "", "Saat sayıları: 1, 6, 24", v => { z.saatPencereler = v; yan2(); }, "kts-don-deger kts-oz-saat-pencere");
            g4.setAttribute("aria-label", "Pencereler (saat)");
            const st5 = donSatir(); st5.append(etiket("Pencereler (saat)"), g4, isaretKutu("Bütün geçmiş (referanstan önceki bütün olaylar)", !!z.gecmis, v => { z.gecmis = v; ciz(); }, "kts-oz-gecmis"));
            zm.append(st1, st2, st3, st4, st5, donNot("Ay penceresi takvim ayıdır ve referans ayı girmez: «son 3 ay», referans ayından önceki 3 aydır. Gün penceresi referans gününden önceki günlerdir ve referans günü girmez: "
                + "«son 7 gün», referanstan önceki 7 gündür; olay tarihi gün içermelidir. Saat penceresi referans anından önceki saatlerdir; olay tarihi saat taşımalıdır. «Dönemin bitimi» seçilirse pencereler dönemin kendisini de kapsar. Referans bir kolonsa her satır kendi referansına göre hesaplanır "
                + "(ör. işlemler önce gözlem tablosuyla birleştirilir, sonra gözlem tarihine göre özetlenir). Pencere seçilince ölçüler yalnız pencereli halleriyle üretilir."));
        }
        el.appendChild(alanKutu("Zaman Pencereleri", zm, "kts-adim-genis kts-don-alan"));
        /* 5) GENİŞ TARİF: süzgeç boyutları (dilimleri KODLARIYLA), birlikte süzülen boyut sayısı, gün aralıkları */
        const tr = elYap("div", "kts-don-liste kts-oz-tarif");
        tr.appendChild(isaretKutu("Ölçüleri birden çok süzgeçle ve gün aralıklarında da hesapla (ör. giden / gelen, gece saatleri, hafta sonu, 4 - 6 gün önce)", t.acik, v => {
            t.acik = v;
            if (!v) { f.olculer = f.olculer.filter(o => islevler[o.islev]); if (!f.olculer.length) f.olculer.push({ islev: "adet", kolon: "" }); if (z.refTur === "son_olay") z.refTur = "sabit"; }
            ciz();
        }, "kts-oz-tarif-ac"));
        if (t.acik) {
            const etiket = m => elYap("span", "kts-don-etiket", m);
            const kolSec = (deger, degisince, bos_) => iskSec([["", kk.length ? (bos_ || "Kolon seçin") : "Önce kaynağı seçin"]].concat(kk.map(c => [c, c])), deger, degisince, !kk.length);
            const turler = tb.dilim_turleri || {}, zv = z.acik && z.kolon;
            const g0 = kodGiris(t.onEk, "Boş bırakılırsa adımın adından", v => { t.onEk = v; yan2(); }, "kts-don-deger kts-oz-onek");
            g0.maxLength = 6; g0.setAttribute("aria-label", "Değişken adlarının ön eki");
            const st0 = donSatir(); st0.append(etiket("Ad ön eki"), g0);
            tr.appendChild(st0);
            t.boyutlar.forEach((b, n_) => {
                const kutu = elYap("div", "kts-turet-kutu kts-oz-boyut"), bas = donSatir();
                const s1 = iskSec(Object.keys(turler).filter(x => x !== "haftasonu" || b.tur === x || !t.boyutlar.some(q => q.tur === x)).map(x => [x, turler[x]]), b.tur, v => { b.tur = v; b.kolon = ""; b.dilimler = v === "haftasonu" ? [] : [dilimYeni()]; ciz(); });
                s1.classList.add("kts-oz-boyut-tur"); s1.setAttribute("aria-label", (n_ + 1) + ". boyutun türü");
                bas.appendChild(s1);
                if (b.tur === "deger" || b.tur === "icerir" || b.tur === "saat" || b.tur === "aralik") {
                    const s2 = kolSec(b.kolon, v => { b.kolon = v; ciz(); });
                    s2.classList.add("kts-oz-boyut-kolon"); s2.setAttribute("aria-label", (n_ + 1) + ". boyutun kolonu");
                    bas.appendChild(s2);
                }
                if (t.boyutlar.length > 1) bas.appendChild(isaretKutu("Her değişkende süzülsün", !!b.zorunlu, v => { b.zorunlu = v; ciz(); }, "kts-oz-boyut-zorunlu"));
                bas.appendChild(satirX("Bu boyutu çıkar", () => { t.boyutlar.splice(n_, 1); if (t.capraz && Number(t.capraz) >= t.boyutlar.length) t.capraz = ""; ciz(); }));
                kutu.appendChild(bas);
                /* SERBEST METİN KOLONUNUN KONULARI: kod sözcükleri sayar (satırlar dil modeline gitmez), dil modeli konulara ayırır,
                   kod her konunun kapsamını ölçer. Konular düğmeyle dilimlere yazılır; elle değiştirilebilir. */
                const tk_ = b.tur === "icerir" && b.kolon ? temaKaynak(bilgi, b.kolon) : null;
                if (tk_) {
                    const is_ = (tk_.tablo.tema_is && tk_.tablo.tema_is.kolon === tk_.kolon) ? tk_.tablo.tema_is : null, kayit = (tk_.tablo.metin_tema || {})[tk_.kolon] || null, surer = !!is_ && is_.durum === "calisiyor";
                    const sto = donSatir("kts-oz-tema");
                    const ob = kucukDugme(kayit ? "Konuları Yeniden Önert" : "Konuları Dil Modeline Önert", "kts-oz-tema-oner", () => { ob.disabled = true; istek("metin_tema_yaz", { tablo: tk_.tablo.ad, kolon: tk_.kolon, not: (b.temaNot || "").trim() }).then(() => { b.temaNot = ""; }); },
                        "Kolondaki sözcükleri sistem sayar (satırlar dil modeline gitmez; az kimlikte geçen ve rakam içeren sözcükler listeye alınmaz); dil modeli sözcükleri konulara ayırır; sistem her konunun kapsamını ölçer");
                    ob.disabled = surer;
                    const gn = metinGiris(b.temaNot || "", "Dil modeline not (isteğe bağlı): ör. bahis ayrı konu olsun", v => { b.temaNot = v; }, "kts-don-deger kts-oz-tema-not");
                    gn.maxLength = 2000; gn.setAttribute("aria-label", (n_ + 1) + ". boyut: konular için dil modeline not");
                    sto.append(ob, gn);
                    if (kayit) {
                        const yb = kucukDugme("Konuları Dilimlere Yaz", "kts-oz-tema-yaz", () => {
                            b.dilimler = kayit.temalar.map(tm => Object.assign(dilimYeni(), { kod: kodYaz(tm.ad).slice(0, 8), deger: tm.sozcukler.join(", "), etiket: tm.ad.toLocaleLowerCase("tr") + " konulu" }))
                                .concat((kayit.anlamsiz && (kayit.anlamsiz.sozcukler || []).length) ? [Object.assign(dilimYeni(), { kod: "ANLMSZ", deger: kayit.anlamsiz.sozcukler.join(", "), etiket: "anlamı çıkarılamayan" })] : []);
                            b.diger = true; ciz();
                        }, "Aşağıdaki konuları bu boyutun dilimleri yapar (var olan dilimlerin yerine); sonra elle değiştirebilirsiniz");
                        sto.appendChild(yb);
                    }
                    kutu.appendChild(sto);
                    if (surer) kutu.appendChild(isSatiri("kts-oz-tema-is", (is_.asama && is_.asama !== "iptal ediliyor" ? is_.asama : "Konular çıkarılıyor") + ".", tk_.tablo.ad, "tema", is_));
                    else if (is_ && is_.durum === "iptal") kutu.appendChild(iptalNotu("kts-oz-tema-iptal"));
                    else if (is_ && is_.durum === "hata") kutu.appendChild(iskBulgu("", "Konular çıkarılamadı", is_.hata || ""));
                    if (kayit) {
                        const birim_ = kayit.kimlikli ? "Kimlik" : "";
                        const sar_ = elYap("div", "kts-isk-sar kts-oz-liste kts-oz-tema-sar"); sar_.tabIndex = 0;
                        const tb_ = elYap("table", "dg-tablo kts-oz-tablo kts-oz-tema-tablo"), hr_ = elYap("tr"), gv_ = elYap("tbody"), th_ = elYap("thead");
                        ["Konu", "Sözcükler", "Satır", "Satır Oranı"].concat(birim_ ? [birim_] : []).forEach(x => hr_.appendChild(elYap("th", "", x)));
                        const sat_ = (ad_, soz_, x, sinif) => { const tr_ = elYap("tr", sinif || ""); tr_.append(elYap("td", "gl-dg-kolon", ad_), elYap("td", "", soz_), elYap("td", "", ftBinlik(x.satir)), elYap("td", "", kayit.dolu ? ftOran(x.satir / kayit.dolu) : "Yok"));
                            if (birim_) tr_.appendChild(elYap("td", "", ftBinlik(x.kimlik))); gv_.appendChild(tr_); };
                        kayit.temalar.forEach(tm => sat_(tm.ad, tm.sozcukler.join(", "), tm));
                        if (kayit.anlamsiz && (kayit.anlamsiz.sozcukler || []).length) sat_("Anlamı çıkarılamayan", kayit.anlamsiz.sozcukler.join(", "), kayit.anlamsiz);
                        sat_("Hiçbir konuya girmeyen", (kayit.disi_sozcuk || []).slice(0, 12).map(x => x[0]).join(", ") || "Yok", kayit.disi, "kts-oz-tema-disi");
                        th_.appendChild(hr_); tb_.append(th_, gv_); sar_.appendChild(tb_); kutu.appendChild(sar_);
                        kutu.appendChild(elYap("div", "gl-not kts-don-not kts-oz-tema-bilgi", (kayit.kaynak === "ornek" ? "Sayım tablonun örneklem veri setinden: " : "Sayım tablonun ilk satırlarından: ") + ftBinlik(kayit.okunan) + " satır okundu, "
                            + ftBinlik(kayit.dolu) + " tanesinin açıklaması dolu; oranlar dolu açıklamalara göre. Değişkenler tablonun tamamından üretilir." + (kayit.yorum ? " Dil modelinin yorumu: " + kayit.yorum : "")));
                    }
                    kutu.appendChild(isaretKutu("Açıklaması dolu olup hiçbir konuya girmeyen satırlar da ayrı bir dilim olsun", !!b.diger, v => { b.diger = v; ciz(); }, "kts-oz-diger"));
                }
                b.dilimler.forEach((d, m_) => {
                    const st = donSatir("kts-oz-dilim"), sira = (n_ + 1) + ". boyutun " + (m_ + 1) + ". dilimi: ";
                    const gk = kodGiris(d.kod, "Kod", v => { d.kod = v; yan2(); }, "kts-don-deger kts-oz-dilim-kod");
                    gk.maxLength = 8; gk.setAttribute("aria-label", sira + "kod"); gk.title = "Değişken adına girer (harf ve rakam). Boş bırakılırsa değerden / sözcükten türetilir; ad sığmazsa kendiliğinden kısaltılır";
                    st.appendChild(gk);
                    if (ikiKolonlu(b.tur)) {
                        const k1 = kolSec(d.kolon, v => { d.kolon = v; ciz(); }, b.tur === "soyad" ? "Ad soyad kolonu" : ""), k2 = kolSec(d.kolon2, v => { d.kolon2 = v; ciz(); }, b.tur === "soyad" ? "Öteki ad soyad kolonu" : "");
                        k1.classList.add("kts-oz-dilim-kolon"); k1.setAttribute("aria-label", sira + "ilk kolon");
                        k2.classList.add("kts-oz-dilim-kolon2"); k2.setAttribute("aria-label", sira + "ikinci kolon");
                        if (b.tur === "soyad") {
                            /* iki ad soyad kolonunun SOYADI (son sözcüğü) aynı mı farklı mı: karşılaştırmayı sunucu yapar */
                            const sa = iskSec([["1", "soyadı aynı"], ["0", "soyadı farklı"]], d.ayni, v => { d.ayni = v; ciz(); });
                            sa.classList.add("kts-oz-dilim-ayni"); sa.setAttribute("aria-label", sira + "soyad aynı mı farklı mı");
                            st.append(k1, sa, k2);
                        } else if (b.tur === "kiyas") {
                            /* iki kolonun karşılaştırması (ör. tutar > limit): işlemi kullanıcı seçer */
                            const sk = iskSec([[">", "büyüktür"], [">=", "büyük ya da eşittir"], ["<", "küçüktür"], ["<=", "küçük ya da eşittir"]], d.islem || ">", v => { d.islem = v; ciz(); });
                            sk.classList.add("kts-oz-dilim-kiyas"); sk.setAttribute("aria-label", sira + "karşılaştırma");
                            st.append(k1, sk, k2);
                        } else st.append(k1, elYap("span", "kts-adim-esit", "="), k2);
                    } else if (b.tur === "saat") {
                        const g1 = metinGiris(d.bas, "Başlangıç saati (0)", v => { d.bas = v; yan2(); }, "kts-don-deger kts-oz-dilim-bas", "number");
                        const g2 = metinGiris(d.bit, "Bitiş saati (6)", v => { d.bit = v; yan2(); }, "kts-don-deger kts-oz-dilim-bit", "number");
                        g1.min = 0; g1.max = 23; g2.min = 1; g2.max = 24; g1.setAttribute("aria-label", sira + "başlangıç saati"); g2.setAttribute("aria-label", sira + "bitiş saati (dahil değil)");
                        st.append(g1, elYap("span", "kts-adim-esit", "-"), g2);
                    } else if (b.tur === "aralik") {
                        const g1 = metinGiris(d.alt, "En az (dahil)", v => { d.alt = v; yan2(); }, "kts-don-deger kts-oz-dilim-alt");
                        const g2 = metinGiris(d.ust, "Şundan küçük", v => { d.ust = v; yan2(); }, "kts-don-deger kts-oz-dilim-ust");
                        g1.setAttribute("aria-label", sira + "alt sınır (dahil)"); g2.setAttribute("aria-label", sira + "üst sınır (dahil değil)");
                        st.append(g1, elYap("span", "kts-adim-esit", "-"), g2);
                    } else {
                        const g1 = metinGiris(d.deger, b.tur === "deger" ? "Değerler: A, B" : "Sözcükler: kripto, btc", v => { d.deger = v; yan2(); }, "kts-don-deger kts-oz-dilim-deger");
                        g1.setAttribute("aria-label", sira + (b.tur === "deger" ? "değerler" : "aranan sözcükler"));
                        st.appendChild(g1);
                    }
                    if (b.tur !== "saat") {
                        const ge = metinGiris(d.etiket, "Açıklamadaki adı (ör. giden)", v => { d.etiket = v; yan2(); }, "kts-don-deger kts-oz-dilim-etiket");
                        ge.maxLength = 60; ge.setAttribute("aria-label", sira + "açıklamadaki adı");
                        st.appendChild(ge);
                    }
                    if (b.dilimler.length > 1) st.appendChild(satirX("Bu dilimi çıkar", () => { b.dilimler.splice(m_, 1); ciz(); }));
                    kutu.appendChild(st);
                });
                if (b.tur !== "haftasonu") kutu.appendChild(kucukDugme("Dilim Ekle", "kts-oz-dilim-ekle", () => { b.dilimler.push(dilimYeni()); ciz(); }, "Bu boyuta yeni bir dilim ekler"));
                tr.appendChild(kutu);
            });
            const be = kucukDugme("Süzgeç Boyutu Ekle", "kts-oz-boyut-ekle", () => { t.boyutlar.push({ tur: "esit", kolon: "", dilimler: [dilimYeni()] }); ciz(); }, "Ölçülerin ayrıca hesaplanacağı yeni bir süzgeç boyutu ekler");
            be.disabled = !kk.length;
            tr.appendChild(be);
            if (t.boyutlar.length > 1) {
                const cs = [["", "Hepsi birbiriyle"], ["1", "Her boyut tek başına"]];
                for (let i_ = 2; i_ < t.boyutlar.length; i_++) cs.push([String(i_), "En çok " + i_ + " boyut birlikte"]);
                const sc = iskSec(cs, t.capraz, v => { t.capraz = v; ciz(); });
                sc.classList.add("kts-oz-capraz"); sc.setAttribute("aria-label", "Birlikte süzülen boyut sayısı");
                const stc = donSatir(); stc.append(etiket("Birlikte süzülen"), sc);
                tr.appendChild(stc);
            }
            const ga = metinGiris(t.araliklar, zv ? "Başlangıç-bitiş: 4-6, 8-14" : "Önce zaman pencerelerinde olay tarihini seçin", v => { t.araliklar = v; yan2(); }, "kts-don-deger kts-oz-aralik");
            ga.disabled = !zv; ga.setAttribute("aria-label", "Gün aralıkları");
            const sta = donSatir(); sta.append(etiket("Gün aralıkları"), ga);
            tr.appendChild(sta);
            /* «son N gün» pencerelerinden, onlarla ÇAKIŞMAYAN aralıkları kod yazar (kutuya eklenir; elle değiştirilebilir) */
            const gunler = zv ? pencereListe(z.gunPencereler) : [];
            const bantEkle = yontem => () => {
                const var_ = aralikOku(t.araliklar).liste;
                bantAraliklari(gunler, yontem).forEach(a_ => { if (!var_.some(x => x[0] === a_[0] && x[1] === a_[1])) var_.push(a_); });
                t.araliklar = var_.map(x => x[0] + "-" + x[1]).join(", "); ciz();
            };
            const b1 = kucukDugme("Önceki Eş Pencereleri Ekle", "kts-oz-bant-es", bantEkle("es"), "Her «son N gün» penceresinin hemen öncesindeki AYNI UZUNLUKTA pencereyi yazar (son 3 gün için 4-6, son 7 gün için 8-14). İki pencere aynı uzunlukta olduğundan düzey değişimi adil karşılaştırılır");
            const b2 = kucukDugme("Ardışık Bantları Ekle", "kts-oz-bant-ardisik", bantEkle("ardisik"), "Ardışık pencerelerin arasını yazar (3 ve 7 için 4-7, 7 ve 14 için 8-14). Her işlem tek bir bantta sayılır");
            b1.disabled = !gunler.length; b2.disabled = gunler.length < 2;
            if (b1.disabled) b1.title = "Önce zaman pencerelerinde gün pencerelerini yazın (ör. 3, 7, 14)";
            if (b2.disabled) b2.title = "En az iki gün penceresi gerekli (ör. 3, 7)";
            const stb = donSatir("kts-oz-bant"); stb.append(etiket(""), b1, b2);
            tr.appendChild(stb);
            /* KARŞI TARAF: yalnız bir karşı taraf ölçüsü seçiliyken sorulur. İki yol: tek kolon ya da gönderen + alıcı (kimlik hangisine eşitse öteki karşı taraftır) */
            if (karsiOlcuVar(f)) {
                const kr_ = t.karsi || (t.karsi = karsiBos());
                const stk = donSatir("kts-oz-karsi");
                const sk = iskSec([["", "Nasıl bulunacak"], ["yon", "Gönderen ve alıcıdan"], ["kolon", "Tek kolondan"]], kr_.kip, v => { kr_.kip = v; ciz(); });
                sk.classList.add("kts-oz-karsi-kip"); sk.setAttribute("aria-label", "Karşı tarafın nasıl bulunacağı");
                sk.title = "Karşı taraf ölçüleri iki aşamada hesaplanır: önce kimlik ve karşı taraf başına, sonra kimlik başına. Karşı tarafı boş olan ve kimliğin kendisi olan satırlar karşı taraf sayılmaz";
                stk.append(etiket("Karşı taraf"), sk);
                const kSec = (deger, bos_, sinif, degisince, liste) => { const s3 = iskSec([["", bos_]].concat((liste || kk).map(c => [c, c])), deger, degisince, !kk.length); s3.classList.add(sinif); s3.setAttribute("aria-label", bos_); return s3; };
                if (kr_.kip === "kolon") stk.appendChild(kSec(kr_.kolon, "Karşı taraf kolonu", "kts-oz-karsi-kolon", v => { kr_.kolon = v; yan2(); }, kk.filter(c => f.anahtar.indexOf(c) < 0)));
                else if (kr_.kip === "yon") {
                    stk.append(kSec(kr_.gonderen, "Gönderen kolonu", "kts-oz-karsi-gonderen", v => { kr_.gonderen = v; yan2(); }, kk.filter(c => f.anahtar.indexOf(c) < 0)),
                        kSec(kr_.alici, "Alıcı kolonu", "kts-oz-karsi-alici", v => { kr_.alici = v; yan2(); }, kk.filter(c => f.anahtar.indexOf(c) < 0)));
                    if (f.anahtar.length > 1) stk.appendChild(kSec(kr_.kimlik, "Kimlik kolonu", "kts-oz-karsi-kimlik", v => { kr_.kimlik = v; yan2(); }, f.anahtar));
                }
                tr.appendChild(stk);
            }
            if ((t.kisaltilan || []).length) tr.appendChild(elYap("div", "gl-not kts-don-not kts-oz-kisaltma", "Adlar " + ftBinlik(Number(tb.ad_en_uzun || 30)) + " karaktere sığsın diye kısaltılan kodlar: "
                + t.kisaltilan.map(x => x.eski + " → " + x.yeni).join(", ") + "."));
            tr.appendChild(donNot("Her dilimin kodu değişken adına girer (ör. ISL_GDN_7G_AD). Adlar en çok " + ftBinlik(Number(tb.ad_en_uzun || 30)) + " karakter olur; sığmayan kodlar kaydederken kendiliğinden kısaltılır. "
                + "Gün aralığında iki uç da dahildir ve «son N gün» ile çakışmaz: son 3 gün 1-3, ondan önceki üç gün 4-6. Saat aralığında bitiş saati dahil değildir: 0 - 6, 00:00 ile 05:59 arasıdır."));
        }
        el.appendChild(alanKutu("Süzgeç Boyutları ve Gün Aralıkları", tr, "kts-adim-genis kts-don-alan"));
        const alt = elYap("div", "kts-isk-alan kts-adim-genis kts-oz-ozet");
        alt.append(sayac, donNot("Değişkenlerin adları ve açıklamaları kodla yazılır; adımı kaydedince aşağıda listelenir."));
        el.appendChild(alt);
        sayacYaz();
    };
    const tekFormCiz = (id, a, k, f, secenek) => {
        const kk = kaynakKolon(f.kaynak), bilgi = kaynakBilgi(f.kaynak);
        const krKoken = f.tip === "ozetle" && f.kirilim.acik && f.kirilim.kolon ? ((bilgi[f.kirilim.kolon] || {}).koken || null) : null;
        if (krKoken) dagIste(krKoken);
        const yapi = f.tip === "duzelt"
            ? [f.suz.map(k_ => [k_.kolon, k_.islem, k_.tip]), f.doldur.map(d => [d.kolon, d.tip]), f.tekil.acik, f.tekil.anahtar, f.tekil.sirala, f.tekil.yon, f.hepsi, f.adlar.map(x => x.kolon),
               (f.turet || []).map(t_ => [t_.tur, t_.kolon, t_.kurallar.map(k_ => k_.islem), t_.kosullar.map(k_ => [k_.kolon, k_.islem])])]
            : [f.anahtar, f.olculer, f.kirilim.acik, f.kirilim.kolon, krKoken ? adimDag[dagAnahtar(krKoken)].durum : "", f.zaman.acik, f.zaman.kolon, f.zaman.bicim, f.zaman.refTur, f.zaman.refKolon, f.zaman.refBicim,
               (f.tarif || {}).acik, ((f.tarif || {}).boyutlar || []).map(b => { const tk_ = b.tur === "icerir" && b.kolon ? temaKaynak(bilgi, b.kolon) : null, ti_ = tk_ && tk_.tablo.tema_is;
                   return [b.tur, b.kolon, !!b.diger, b.dilimler.map(d => [d.kolon, d.kolon2, d.ayni]), b.dilimler.length, tk_ ? [((tk_.tablo.metin_tema || {})[tk_.kolon] || {}).zaman || 0, ti_ ? [ti_.durum, ti_.asama, ti_.hata, ti_.kolon] : 0] : 0]; }), (f.tarif || {}).capraz, (f.tarif || {}).acik ? [karsiOlcuVar(f), ((f.tarif || {}).karsi || {}).kip, f.anahtar.length > 1] : 0,
               (f.tarif || {}).acik ? [pencereListe(f.zaman.gunPencereler), aralikOku(f.tarif.araliklar).liste, ((f.tarif || {}).kisaltilan || []).length] : []];
        const imza_ = JSON.stringify([adimKaynakNo, secenek.map(x => refKod(x.ref)), f.tip, f.kaynak, yapi, adimMesgul[id] || ""]);
        if (k.formImza === imza_) return;
        k.formImza = imza_;
        const el = k.form;
        el.textContent = "";
        /* form yeniden çizilmeden de çağrılır (yazı kutuları): adımın GÜNCEL kaydı okunur; yoksa denetim bittikten sonra bir kutuya
           yazınca sonuç alanı formun çizildiği andaki (eski) kayda dönerdi */
        const yan = () => { const a_ = adimGuncel(id, a); adimDugmeCiz(id, a_, k); adimSonucCiz(id, a_, k); };
        const ciz = () => adimlarCiz();
        const adG = metinGiris(f.ad, f.tip === "duzelt" ? "Ör. ISLEM_TEMIZ" : "Ör. ISLEM_OZET", v => { f.ad = v; yan(); }, "kts-adim-ad");
        adG.maxLength = 30;
        el.appendChild(iskAlan("Çıktının Adı", adG, "kts-adim-ad-alan"));
        const ks_ = [["", adimKaynak ? "Kaynak seçin" : "Kaynaklar getiriliyor"]].concat(secenek.map(x => [refKod(x.ref), x.ad + (x.ref.tur === "adim" ? " (adım çıktısı)" : "")]));
        el.appendChild(iskAlan(f.tip === "duzelt" ? "Kaynak (Düzeltilecek Veri)" : "Kaynak (Özetlenecek Veri)", iskSec(ks_, f.kaynak, v => { Object.assign(f, adimYeniForm(f.tip), { ad: f.ad, kaynak: v }); if (f.tip === "ozetle") { f.anahtar = []; ozetAnahtarOner(f); } ciz(); }), "kts-adim-kaynak"));
        el.appendChild(elYap("div", "gl-not kts-isk-alan kts-adim-genis kts-don-tanim", f.tip === "duzelt"
            ? "Düzeltme adımı tek bir kaynağı temizler: satırları süzer, boş değerleri doldurur, tekrar eden satırları teke indirir, kolonları seçer ya da yeniden adlandırır. Kaynak tabloya dokunulmaz; sonuç yeni bir ara veridir."
            : "Özetleme adımı bir kaynaktan (ör. işlem tablosu) anahtar başına tek satır ve yeni değişkenler üretir: her ölçü, istenirse bir kolonun seçilen değerleri için ve istenirse zaman pencerelerinde ayrı ayrı hesaplanır."));
        if (f.tip === "duzelt") duzeltAlanlari(el, f, kk, yan, ciz); else ozetleAlanlari(el, f, kk, bilgi, krKoken, yan, ciz);
    };
    const adimFormCiz = (id, a, i, k) => {
        const f = adimForm[id], bir = veri.birlestirme || {};
        /* seçilebilir kaynaklar: bütün tablolar + bu adımdan ÖNCEKİ adımların çıktıları */
        const sira = a ? i : (bir.adimlar || []).length;
        const secenek = (adimKaynak || []).filter(x => { if (x.ref.tur === "tablo") return true; const n = (bir.adimlar || []).findIndex(y => y.id === x.ref.id); return n >= 0 && n < sira; });
        if (f.tip !== "birlestir") { tekFormCiz(id, a, k, f, secenek); return; }
        if (!f.etiket) f.etiket = { ad: "", sol: "", sag: "" };
        const altalta = f.tur === "altalta";
        const imza_ = JSON.stringify([adimKaynakNo, secenek.map(x => refKod(x.ref)), f.sol, f.sag, f.tur, f.anahtar, f.hepsi, adimMesgul[id] || ""]);
        if (k.formImza === imza_) return;
        k.formImza = imza_;
        const el = k.form;
        el.textContent = "";
        /* form yeniden çizilmeden de çağrılır (yazı kutuları): adımın GÜNCEL kaydı okunur; yoksa denetim bittikten sonra bir kutuya
           yazınca sonuç alanı formun çizildiği andaki (eski) kayda dönerdi */
        const yan = () => { const a_ = adimGuncel(id, a); adimDugmeCiz(id, a_, k); adimSonucCiz(id, a_, k); };
        const adG = document.createElement("input");
        adG.type = "text"; adG.className = "kts-adim-ad"; adG.maxLength = 30; adG.value = f.ad; adG.placeholder = "Ör. MUSTERI_HESAP";
        adG.oninput = () => { f.ad = adG.value; yan(); };
        el.appendChild(iskAlan("Çıktının Adı", adG, "kts-adim-ad-alan"));
        const ks_ = [["", adimKaynak ? "Kaynak seçin" : "Kaynaklar getiriliyor"]].concat(secenek.map(x => [refKod(x.ref), x.ad + (x.ref.tur === "adim" ? " (adım çıktısı)" : "")]));
        el.appendChild(iskAlan(altalta ? "Sol Kaynak (Üstteki Satırlar)" : "Sol Kaynak (Satırları Belirler)", iskSec(ks_.filter(o => !o[0] || o[0] !== f.sag), f.sol, v => { f.sol = v; f.anahtar = [["", ""]]; adimAnahtarOner(f); adimlarCiz(); }), "kts-adim-sol"));
        el.appendChild(iskAlan(altalta ? "Sağ Kaynak (Alta Eklenen Satırlar)" : "Sağ Kaynak (Kolon Ekler)", iskSec(ks_.filter(o => !o[0] || o[0] !== f.sol), f.sag, v => { f.sag = v; f.anahtar = [["", ""]]; f.hepsi = true; f.kolonlar = new Set(); if (f.rolAnahtar && f.rolAnahtar.length) rolAnahtarDoldur(f); else adimAnahtarOner(f); adimlarCiz(); }), "kts-adim-sag"));
        el.appendChild(iskAlan("Birleştirme Türü", iskSec(Object.keys(bir.turler || {}).map(t_ => [t_, bir.turler[t_]]), f.tur, v => { f.tur = v; adimlarCiz(); }), "kts-adim-tur"));
        /* ANAHTAR EŞLEŞMELERİ: sol kolon = sağ kolon. Sol seçilince sağda aynı adlı kolon varsa kendiliğinden seçilir. */
        const solK = kaynakKolon(f.sol), sagK = kaynakKolon(f.sag);
        const ak = elYap("div", "kts-adim-anahtar");
        f.anahtar.forEach((p_, n_) => {
            const cift = elYap("div", "kts-adim-cift");
            const s1 = iskSec([["", solK.length ? "Sol kolon seçin" : "Önce sol kaynağı seçin"]].concat(solK.filter(c => c === p_[0] || !f.anahtar.some(q => q[0] === c)).map(c => [c, c])), p_[0], v => {
                p_[0] = v;
                if (v && !p_[1]) { const es = sagK.find(c => buyukTr(c) === buyukTr(v) && !f.anahtar.some(q => q[1] === c)); if (es) p_[1] = es; }
                adimlarCiz();
            }, !solK.length);
            s1.classList.add("kts-adim-sol-kolon");
            s1.setAttribute("aria-label", (n_ + 1) + ". anahtar eşleşmesinin sol kolonu");
            const s2 = iskSec([["", sagK.length ? "Sağ kolon seçin" : "Önce sağ kaynağı seçin"]].concat(sagK.filter(c => c === p_[1] || !f.anahtar.some(q => q[1] === c)).map(c => [c, c])), p_[1], v => { p_[1] = v; adimlarCiz(); }, !sagK.length);
            s2.classList.add("kts-adim-sag-kolon");
            s2.setAttribute("aria-label", (n_ + 1) + ". anahtar eşleşmesinin sağ kolonu");
            cift.append(s1, elYap("span", "kts-adim-esit", "="), s2);
            if (f.anahtar.length > 1) {
                const x_ = elYap("button", "kts-isk-cip-x kts-adim-cift-x", "×");
                x_.type = "button"; x_.title = "Bu eşleşmeyi çıkar"; x_.setAttribute("aria-label", x_.title);
                x_.onclick = () => { f.anahtar.splice(n_, 1); adimlarCiz(); };
                cift.appendChild(x_);
            }
            ak.appendChild(cift);
        });
        const ekleB = elYap("button", "dg-toplu-btn kts-adim-cift-ekle", "Eşleşme Ekle");
        ekleB.type = "button";
        ekleB.disabled = f.anahtar.length >= (altalta ? 12 : 6) || f.anahtar.some(p_ => !p_[0] || !p_[1]);
        ekleB.title = altalta ? "Alt alta gelecek her kolon için bir eşleşme ekleyin (ör. müşteri numarası, işlem tarihi, tutar)" : "İki kaynak birden çok kolonla bağlanıyorsa (ör. müşteri ve dönem) ikinci eşleşmeyi ekleyin";
        ekleB.onclick = () => { f.anahtar.push(["", ""]); adimlarCiz(); };
        ak.appendChild(ekleB);
        if (f.tur !== "capraz") el.appendChild(alanKutu(altalta ? "Alt Alta Gelecek Kolonlar (Sol Kolon = Sağ Kolon)" : "Anahtar Eşleşmeleri (Sol Kolon = Sağ Kolon)", ak, "kts-adim-genis kts-adim-anahtar-alan"));
        if (altalta) {
            /* KAYNAK KOLONU (isteğe bağlı): satırın hangi kaynaktan geldiğini yazar. Kolon solda zaten varsa (zincirleme) soldaki değerler kalır. */
            /* (yazarken form YENİDEN ÇİZİLMEZ: imleç yerinde kalır; sol değer kutusu yerinde açılır / kapanır) */
            const solYaz = () => { const s_ = etiketSoldaVar(f); gSol.disabled = s_; gSol.placeholder = s_ ? "Soldaki değerler kalır" : "Ör. KART"; if (s_) gSol.value = ""; else if (gSol.value !== f.etiket.sol) gSol.value = f.etiket.sol; };
            const giris = (deger, sinif, yer, yaz) => { const i_ = document.createElement("input"); i_.type = "text"; i_.className = "kts-adim-ad " + sinif; i_.maxLength = 30; i_.value = deger; i_.placeholder = yer; i_.oninput = () => { yaz(i_.value); solYaz(); yan(); }; return i_; };
            const gSol = giris(f.etiket.sol, "kts-adim-etiket-sol", "Ör. KART", v => { f.etiket.sol = v; });
            solYaz();
            /* (üst satırla aynı ızgara: sol değer Sol Kaynak'ın, sağ değer Sağ Kaynak'ın altına gelir) */
            el.appendChild(iskAlan("Kaynağı Yazan Kolonun Adı (İsteğe Bağlı)", giris(f.etiket.ad, "kts-adim-etiket-ad", "Ör. KAYNAK", v => { f.etiket.ad = v; }), "kts-adim-etiket-alan"));
            el.appendChild(iskAlan("Sol Satırlara Yazılacak Değer", gSol, "kts-adim-etiket-sol-alan"));
            el.appendChild(iskAlan("Sağ Satırlara Yazılacak Değer", giris(f.etiket.sag, "kts-adim-etiket-sag", "Ör. HAVALE", v => { f.etiket.sag = v; }), "kts-adim-etiket-sag-alan"));
            return;
        }
        /* SAĞDAN GELECEK KOLONLAR: hepsi ya da seçilenler (aranabilir liste). Sağın anahtar kolonları ayrıca gelmez. */
        const alinabilir = sagK.filter(c => !f.anahtar.some(q => q[1] === c));
        const kk = elYap("div", "kts-adim-kolon");
        const hl = elYap("label", "kts-adim-hepsi"), hc = document.createElement("input");
        hc.type = "checkbox"; hc.checked = f.hepsi; hc.disabled = !sagK.length;
        hc.onchange = () => { f.hepsi = hc.checked; if (!f.hepsi && !adimSecili(f).length) alinabilir.forEach(c => f.kolonlar.add(c)); adimlarCiz(); };
        hl.append(hc, document.createTextNode(" Sağdaki bütün kolonlar gelsin" + (sagK.length ? " (" + ftBinlik(alinabilir.length) + " kolon)" : "")));
        kk.appendChild(hl);
        if (!f.hepsi) {
            const arac = elYap("div", "kts-tablo-arac");
            const ara_ = document.createElement("input");
            ara_.type = "search"; ara_.className = "gl-ara kts-adim-kolon-ara"; ara_.placeholder = "Kolon adında ara"; ara_.value = f.ara || "";
            ara_.setAttribute("aria-label", "Sağdan gelecek kolonlarda ara");
            const sayac = elYap("span", "gl-dg-gorunen kts-adim-kolon-sayi", "");
            const secB = elYap("button", "dg-toplu-btn kts-adim-kolon-sec-hepsi", "Görünenleri Seç"), birakB = elYap("button", "dg-toplu-btn kts-adim-kolon-birak", "Görünenleri Bırak");
            secB.type = "button"; birakB.type = "button";
            const liste = elYap("div", "kts-adim-kolon-liste");
            const sayacYaz = () => { sayac.textContent = ftBinlik(alinabilir.filter(c => f.kolonlar.has(c)).length) + " / " + ftBinlik(alinabilir.length) + " kolon seçili"; };
            const listeCiz = () => {
                liste.textContent = "";
                const q = (f.ara || "").trim().toLocaleLowerCase("tr");
                const gor_ = alinabilir.filter(c => !q || c.toLocaleLowerCase("tr").includes(q));
                gor_.forEach(c => {
                    const l = elYap("label", "kts-adim-kolon-sec"), cb = document.createElement("input");
                    cb.type = "checkbox"; cb.checked = f.kolonlar.has(c);
                    cb.onchange = () => { if (cb.checked) f.kolonlar.add(c); else f.kolonlar.delete(c); sayacYaz(); yan(); };
                    l.append(cb, document.createTextNode(" " + c));
                    liste.appendChild(l);
                });
                if (!gor_.length) liste.appendChild(elYap("div", "gl-not", "Aramaya uyan kolon yok."));
                return gor_;
            };
            ara_.oninput = () => { f.ara = ara_.value; listeCiz(); };
            secB.onclick = () => { listeCiz().forEach(c => f.kolonlar.add(c)); listeCiz(); sayacYaz(); yan(); };
            birakB.onclick = () => { listeCiz().forEach(c => f.kolonlar.delete(c)); listeCiz(); sayacYaz(); yan(); };
            arac.append(ara_, sayac, secB, birakB);
            kk.append(arac, liste);
            listeCiz(); sayacYaz();
        }
        kk.appendChild(elYap("div", "gl-not kts-adim-kolon-not", "Solun bütün kolonları çıktıda kalır. Sağın anahtar kolonları ayrıca gelmez (soldaki anahtarla aynıdır). Sağdan gelen bir kolonun adı solda da varsa sonuna «" + (bir.ek || "_SAG") + "» eklenir."));
        el.appendChild(alanKutu("Sağdan Gelecek Kolonlar", kk, "kts-adim-genis kts-adim-kolon-alan"));
    };
    const adimSonucCiz = (id, a, k) => {
        const ek = adimEk[id] || {}, el = k.sonuc, dn = a && a.denetim, is_ = (a && a.is) || {}, kirli = !!a && adimKirli(id, a);
        /* ÜRETİLEN DEĞİŞKENLERİN LİSTESİ (binlerce satır olabilir) her cevapta gelmez: adım değişince (ozellik_imza) bir kez istenir */
        const ozVar = !!a && id !== YENI && adimTip(a) === "ozetle" && a.ozellik_sayisi > 0 && !a.sorun;
        if (ozVar && (!ek.oz || ek.oz.istenen !== a.ozellik_imza)) {
            const e_ = adimEk[id] = adimEk[id] || {}, istenen = a.ozellik_imza;
            e_.oz = { durum: "yukleniyor", istenen: istenen, no: ++adimNo };
            istek("adim_ozellikler", { id: id, sessiz: 1 }).then(j => {
                if (!adimEk[id] || !adimEk[id].oz || adimEk[id].oz.istenen !== istenen) return;
                adimEk[id].oz = j && j.tamam && j.adim_ozellikler ? { durum: "hazir", istenen: istenen, liste: j.adim_ozellikler.liste || [], no: ++adimNo } : { durum: "hata", istenen: istenen, hata: hataMetni(j), no: ++adimNo };
                adimlarCiz();
            });
        }
        const oz = (adimEk[id] || {}).oz;
        const imza_ = JSON.stringify([a ? a.sorun : "", dn ? [dn.zaman, dn.guncel] : 0, is_.durum || "", is_.hata || "", is_.sure || 0, is_.asama || "", kirli, !!a, ek.onz ? ek.onz.no : 0, ek.sql ? ek.sql.no : 0,
                                      a ? [a.ozellik_sayisi || 0, a.ozellik_imza || "", a.referans_uyari || ""] : 0, oz ? oz.no : 0]);
        if (k.sonucImza === imza_) return;
        k.sonucImza = imza_;
        el.textContent = "";
        if (!a) { el.appendChild(elYap("div", "gl-not kts-adim-yok", "Seçimleri yapıp «Kaydet ve Denetle»ye basın: adım kaydedilir ve sayıları hesaplanır.")); return; }
        if (a.sorun) el.appendChild(iskBulgu("", "Adım bu haliyle kurulamıyor", a.sorun + " Kaynağı ya da seçimleri düzeltip yeniden kaydedin."));
        /* HEDEF SIZINTISI riski (sunucudan): dayanak her satırın kendi referans tarihi değil ve sayfada hedef kolonu tanımlı */
        if (a.referans_uyari) el.appendChild(iskBulgu("bilgi", "Hedef sızıntısı riski", (a.referans_uyari === "son_olay" ? "Dayanak kimliğin son işlem tarihi" : "Referans tek bir sabit tarih")
            + " ve sayfada hedef kolonu tanımlı: hedefin gözlendiği tarihten sonraki işlemler de sayılabilir. Her satırın kendi referans / gözlem tarihini taşıyan kolonu seçin ya da işlem tablosunu önce o tarihi taşıyan tabloyla birleştirin."));
        if (is_.durum === "calisiyor") el.appendChild(isSatiri("kts-adim-calisiyor", "Adım denetleniyor. Geçen süre " + sureYaz(is_.sure) + ".", "#adim:" + id, "denetim", is_));
        else if (is_.durum === "iptal") el.appendChild(iptalNotu("kts-adim-iptal"));
        if (is_.durum === "hata" && !a.sorun) el.appendChild(iskBulgu("", "Denetim yapılamadı", is_.hata || ""));
        if (!dn) { if (!is_.durum && !a.sorun) el.appendChild(elYap("div", "gl-not kts-adim-yok", "Henüz denetlenmedi. «Kaydet ve Denetle»ye basın.")); }
        else {
            if (!dn.guncel || kirli) el.appendChild(iskBulgu("bilgi", "Seçim değişti", "Aşağıdaki sonuç önceki seçime ait" + (kirli ? "" : " (bu adım ya da kullandığı önceki adım değişti)") + ". Güncel sonuç için «Kaydet ve Denetle»ye basın."));
            const kp = dn.kapsam || {};
            el.appendChild(kp.tam ? elYap("div", "gl-not kts-adim-kapsam", kp.motor === "veritabanı" ? "Tabloların tamamından, veritabanında hesaplandı." : "Tabloların tamamından hesaplandı.")
                : iskBulgu("bilgi", "Tabloların tamamı değil", "Sayılar şu tabloların yalnız ilk satırlarından hesaplandı: " + (kp.okunan || []).filter(o => !o.tam).map(o => o.ad + " (ilk " + ftBinlik(o.satir) + " satır)").join(", ")
                    + ". Tabloların geri kalanı bu sayılara girmedi; sayılar olduğundan düşük görünebilir."));
            const tip_ = adimTip(a), bulgular = [];
            let olcu;
            if (tip_ === "duzelt") {
                olcu = [["Kaynak Satır", ftBinlik(dn.girdi_satir)], ["Süzgeçte Elenen Satır", ftBinlik(dn.suzulen)], ["Tekrar Olduğu İçin Atılan Satır", ftBinlik(dn.tekrar)], ["Çıktı Satır", ftBinlik(dn.cikti_satir)],
                        ["Kalan Satır Oranı", dn.girdi_satir ? ftOran(dn.cikti_satir / dn.girdi_satir) : "-"], ["Çıktı Kolon", ftBinlik(dn.cikti_kolon)]];
                if (!dn.girdi_satir) bulgular.push(["", "Kaynakta satır yok", "Düzeltilecek satır bulunmadı."]);
                else if (!dn.cikti_satir) bulgular.push(["", "Çıktıda satır kalmadı", "Süzgeç koşullarını hiçbir satır sağlamadı. Koşulları (kolon, işlem, değer ve değer tipi) gözden geçirin."]);
                else {
                    if (dn.suzulen > 0) bulgular.push(["ornek", "Süzgeç satır eledi", ftBinlik(dn.suzulen) + " satır koşulları sağlamadığı için çıktıya girmedi (kaynağın " + ftOran(dn.suzulen / dn.girdi_satir) + " kadarı)."]);
                    if (dn.tekrar > 0) bulgular.push(["ornek", "Tekrar eden satırlar atıldı", ftBinlik(dn.tekrar) + " satır, aynı anahtarı taşıyan başka bir satır kaldığı için çıktıya girmedi."]);
                }
                if (!bulgular.length) bulgular.push(["tamam", "Sorun görülmedi", "Hiçbir satır elenmedi ya da atılmadı; çıktı kaynakla aynı sayıda satır içeriyor."]);
            } else if (tip_ === "ozetle") {
                olcu = [["Kaynak Satır", ftBinlik(dn.girdi_satir)], ["Anahtarı Boş Satır", ftBinlik(dn.bos_anahtar)]];
                if (a.zaman) olcu.push(["Tarihi Boş Satır", ftBinlik(dn.tarih_bos)], ["En Geniş Pencereye Giren Satır", ftBinlik(dn.pencere_ici)]);
                if (a.zaman && dn.ref_sonrasi !== undefined && dn.ref_sonrasi !== null) olcu.push(["Referanstan Sonraki Satır", ftBinlik(dn.ref_sonrasi)]);
                olcu.push(["Çıktı Satır (Anahtar Sayısı)", ftBinlik(dn.cikti_satir)], ["Üretilen Değişken", ftBinlik(a.ozellik_sayisi || 0)], ["Çıktı Kolon", ftBinlik(dn.cikti_kolon)]);
                if (!dn.girdi_satir) bulgular.push(["", "Kaynakta satır yok", "Özetlenecek satır bulunmadı."]);
                else {
                    if (a.zaman && !dn.pencere_ici) bulgular.push(["bilgi", "Hiçbir satır pencereye girmiyor", "En geniş pencereye giren satır yok; pencereli değişkenler boş ya da sıfır çıkar. "
                        + "Tarih kolonunu, biçimini ve referans tarihini gözden geçirin."]);
                    /* PYTHON TESTİ: hiç satırı olmayan süzgeç dilimi / pencere (değişkenleri hep 0 olur) */
                    const bosD = (dn.suzgec_satir || []).filter(x => x.tur === "dilim" && !x.satir), bosP = (dn.suzgec_satir || []).filter(x => x.tur === "pencere" && !x.satir);
                    if (bosD.length) bulgular.push(["bilgi", "Hiç satırı olmayan süzgeç var", bosD.map(x => x.kod + " (" + x.metin + ")").join(", ") + ": bu " + (bosD.length > 1 ? "dilimlerin" : "dilimin")
                        + " değişkenleri hep 0 çıkar. Sözcükleri / değerleri düzeltin ya da dilimi çıkarın."]);
                    if (bosP.length && dn.pencere_ici) bulgular.push(["bilgi", "Hiç satırı olmayan pencere var", bosP.map(x => x.kod + " (" + x.metin + ")").join(", ") + ": bu " + (bosP.length > 1 ? "pencerelerin" : "pencerenin") + " değişkenleri hep 0 çıkar."]);
                    if ((dn.suzgec_satir || []).some(x => x.tur === "karsi" && !x.satir)) bulgular.push(["bilgi", "Karşı tarafı belli olan satır yok", "Hiçbir satırda karşı taraf bulunamadı (boş ya da kimliğin kendisi); karşı taraf değişkenleri hep 0 çıkar. Karşı taraf kolonlarını gözden geçirin."]);
                    if (dn.bos_anahtar > 0) bulgular.push(["bilgi", "Anahtarı boş satır var", ftBinlik(dn.bos_anahtar) + " satırın anahtarı boş; bu satırlar anahtarı boş ayrı bir satırda toplanır. İstemiyorsanız önce bir düzeltme adımıyla süzün."]);
                    if (a.zaman && dn.ref_sonrasi > 0) bulgular.push(["ornek", "Referanstan sonraki satır var", ftBinlik(dn.ref_sonrasi) + " satırın olay tarihi referans tarihinden sonra; bu satırlar hiçbir pencereye girmez."]);
                    if (a.zaman && dn.tarih_bos > 0) bulgular.push(["ornek", "Tarihi boş satır var", ftBinlik(dn.tarih_bos) + " satırın tarihi boş; bu satırlar hiçbir pencereye girmez."]);
                }
                if (!bulgular.length) bulgular.push(["tamam", "Sorun görülmedi", "Her anahtar için tek satır üretildi."]);
            } else if (a.tur === "altalta") {
                olcu = [["Sol Satır", ftBinlik(dn.sol_satir)], ["Sağ Satır", ftBinlik(dn.sag_satir)], ["Çıktı Satır", ftBinlik(dn.cikti_satir)], ["Çıktı Kolon", ftBinlik(dn.cikti_kolon)]];
                if (!dn.cikti_satir) bulgular.push(["", "Kaynaklarda satır yok", "Alt alta eklenecek satır bulunmadı."]);
                else if (!dn.sol_satir || !dn.sag_satir) bulgular.push(["bilgi", (dn.sol_satir ? "Sağ" : "Sol") + " kaynakta satır yok", "Çıktı yalnız öteki kaynağın satırlarından oluşur."]);
                else bulgular.push(["tamam", "Sorun görülmedi", "İki kaynağın satırları alt alta eklendi."]);
            } else {
                olcu = [["Sol Satır", ftBinlik(dn.sol_satir)], ["Sağ Satır", ftBinlik(dn.sag_satir)], ["Sağda Tekil Anahtar", ftBinlik(dn.sag_tekil)], ["Sağda Tekrar Eden Satır", ftBinlik(dn.sag_tekrar)],
                              ["Eşleşen Sol Satır", ftBinlik(dn.eslesen)], ["Eşleşme Oranı", dn.sol_satir ? ftOran(dn.eslesen / dn.sol_satir) : "-"], ["Eşleşmeyen Sol Satır", ftBinlik(dn.eslesmeyen)],
                              ["Çıktı Satır", ftBinlik(dn.cikti_satir)], ["Çıktı Kolon", ftBinlik(dn.cikti_kolon)]];
                /* bulgular: kırmızı = böyle olmaz, sarı = karar sizde, mavi = bilgi, yeşil = sorun yok */
                if (!dn.sol_satir) bulgular.push(["", "Sol kaynakta satır yok", "Birleştirilecek satır bulunmadı."]);
                else if (!dn.eslesen) bulgular.push(["", "Hiç eşleşme yok", "Sol kaynağın hiçbir satırı sağ kaynakla eşleşmedi. Anahtar kolonlarını gözden geçirin: iki tarafta aynı bilgiyi (ör. müşteri numarası) taşıyan kolonlar seçilmeli."]);
                if (dn.sag_tekrar > 0) bulgular.push(["bilgi", "Sağ kaynakta aynı anahtar birden çok satırda", ftBinlik(dn.sag_tekrar) + " satır, başka bir satırla aynı anahtarı taşıyor. Soldaki bir satır bu yüzden birden çok satıra çoğalır: sol kaynak "
                    + ftBinlik(dn.sol_satir) + " satır, çıktı " + ftBinlik(dn.cikti_satir) + " satır. Her sol satırın tek kalması gerekiyorsa sağ kaynağı önce tekilleştirin ya da anahtara bir kolon daha ekleyin."]);
                if (dn.eslesen > 0 && dn.eslesmeyen > 0) bulgular.push(a.tur === "ic"
                    ? ["bilgi", "Eşleşmeyen sol satırlar çıktıya girmez", ftBinlik(dn.eslesmeyen) + " sol satırın sağda karşılığı yok; seçtiğiniz türde bu satırlar çıktıda yer almaz."]
                    : ["ornek", "Eşleşmeyen sol satır var", ftBinlik(dn.eslesmeyen) + " sol satırın sağda karşılığı yok; sağdan gelen kolonlar bu satırlarda boş kalır."]);
                if (dn.sol_bos > 0) bulgular.push(["ornek", "Sol kaynakta anahtarı boş satır var", ftBinlik(dn.sol_bos) + " satırın anahtarı boş; bu satırlar eşleşmez."]);
                if (!bulgular.length) bulgular.push(["tamam", "Sorun görülmedi", "Her sol satır tek satır kaldı ve hepsinin sağda karşılığı var."]);
            }
            const sar = elYap("div", "kts-isk-sar");
            const tb = elYap("table", "dg-tablo kts-isk-olcu kts-adim-olcu");
            const hr = elYap("tr"), dr = elYap("tr");
            olcu.forEach(o => { hr.appendChild(elYap("th", "", o[0])); dr.appendChild(elYap("td", "", o[1])); });
            const thd = elYap("thead"); thd.appendChild(hr); const gv = elYap("tbody"); gv.appendChild(dr);
            tb.append(thd, gv); sar.appendChild(tb); el.appendChild(sar);
            /* SÜZGEÇ VE PENCERE SAYIMI (Python testi): her dilime ve her pencereye kaynağın kaç satırı düşüyor */
            if (tip_ === "ozetle" && (dn.suzgec_satir || []).length) {
                const sar2 = elYap("div", "kts-isk-sar kts-oz-liste kts-oz-sayim-sar"); sar2.tabIndex = 0;
                const tb2 = elYap("table", "dg-tablo kts-oz-tablo kts-oz-sayim"), hr2 = elYap("tr"), gv2 = elYap("tbody"), thd2 = elYap("thead");
                ["Süzgeç / Pencere", "Kod", "Satır", "Kaynağa Oranı"].forEach(b_ => hr2.appendChild(elYap("th", "", b_)));
                dn.suzgec_satir.forEach(x => {
                    const tr_ = elYap("tr" , x.satir ? "" : "kts-oz-sayim-bos");
                    tr_.append(elYap("td", "", (x.tur === "dilim" ? "Süzgeç: " : x.tur === "karsi" ? "Karşı taraf: " : "Pencere: ") + x.metin), elYap("td", "gl-dg-kolon", x.kod), elYap("td", "", ftBinlik(x.satir)), elYap("td", "", dn.girdi_satir ? ftOran(x.satir / dn.girdi_satir) : "Yok"));
                    gv2.appendChild(tr_);
                });
                thd2.appendChild(hr2); tb2.append(thd2, gv2); sar2.appendChild(tb2); el.appendChild(sar2);
            }
            /* bulgular: kırmızı = böyle olmaz, sarı = bakmanız gerekir, mavi = bilgi, yeşil = sorun yok */
            bulgular.forEach(b_ => el.appendChild(iskBulgu(b_[0], b_[1], b_[2])));
        }
        const altBas = (baslik, bilgi, alan_) => {
            const ab = elYap("div", "kts-alt-bas");
            ab.append(elYap("b", "", baslik), elYap("span", "kts-ozet-bilgi", bilgi));
            const kapa = elYap("button", "dg-toplu-btn kts-adim-ek-kapat", "Kapat");
            kapa.type = "button";
            kapa.onclick = () => { delete ek[alan_]; k.sonucImza = ""; adimlarCiz(); };
            ab.appendChild(kapa);
            return ab;
        };
        if (ek.onz) {
            const v_ = ek.onz.veri, kp = (v_ && v_.kapsam) || {};
            el.appendChild(altBas("Çıktının İlk Satırları", !v_ ? "" : ftBinlik(v_.adet) + " satır, " + ftBinlik(v_.kolonlar.length) + " kolon gösteriliyor."
                + (kp.tam ? "" : " Tabloların yalnız ilk " + ftBinlik(kp.sinir || 0) + " satırından kuruldu; burada boş görünen bir eşleşmenin karşılığı tablonun devamında olabilir."), "onz"));
            if (ek.onz.durum === "yukleniyor") {
                const d_ = elYap("div", "gl-not kts-is kts-adim-onz-is"), ib_ = elYap("button", "islem-iptal kts-is-iptal", "İptal");
                ib_.type = "button"; ib_.title = "Beklemeyi bırakır"; ib_.onclick = () => { ek.onz = { durum: "iptal", no: ++adimNo }; adimlarCiz(); };
                d_.append(elYap("span", "kts-is-metin", "İlk satırlar getiriliyor."), ib_);
                el.appendChild(d_);
            }
            else if (ek.onz.durum === "iptal") el.appendChild(iptalNotu("kts-adim-onz-iptal"));
            else if (ek.onz.durum === "hata") el.appendChild(iskBulgu("", "İlk satırlar getirilemedi", ek.onz.hata || ""));
            else if (!v_.adet) el.appendChild(elYap("div", "gl-not", "Çıktıda satır yok."));
            else el.appendChild(satirTablosu(v_, a.ad + " adımının çıktısının ilk satırları"));
        }
        if (ek.sql) {
            el.appendChild(altBas("Adımın Sorgusu", "Yalnız okur (SELECT). Kopyalayıp kendi SQL adımınızda çalıştırarak bu çıktıyı veri olarak da üretebilirsiniz.", "sql"));
            if (ek.sql.durum === "yukleniyor") el.appendChild(elYap("div", "gl-not kts-is", "Sorgu getiriliyor."));
            else if (ek.sql.durum === "hata") el.appendChild(iskBulgu("", "Sorgu getirilemedi", ek.sql.hata || ""));
            else {
                const pre = elYap("pre", "kts-adim-sql", ek.sql.veri);
                pre.tabIndex = 0;
                const kb = elYap("button", "dg-toplu-btn kts-adim-sql-kopyala", "Sorguyu Kopyala");
                kb.type = "button";
                kb.onclick = () => {
                    const bitti = ok => { kb.textContent = ok ? "Kopyalandı" : "Kopyalanamadı; metni seçip kopyalayın"; setTimeout(() => { kb.textContent = "Sorguyu Kopyala"; }, 2500); };
                    try { navigator.clipboard.writeText(ek.sql.veri).then(() => bitti(true), () => bitti(false)); } catch (e) { bitti(false); }
                };
                el.append(pre, kb);
            }
        }
        /* ÖZETLEME: üretilen değişkenler, adları ve KODLA yazılmış açıklamalarıyla (kayıtlı adımdan; liste ayrı istekle gelir) */
        if (ozVar) {
            const ab = elYap("div", "kts-alt-bas");
            ab.append(elYap("b", "", "Üretilen Değişkenler"), elYap("span", "kts-ozet-bilgi", ftBinlik(a.ozellik_sayisi) + " değişken. Adları ve açıklamaları adımın seçimlerinden kodla yazıldı; baz tablonun sözlüğüne bu açıklamalarla girer."
                + (kirli ? " Liste kayıtlı adıma aittir; değişikliği kaydedince yenilenir." : "")));
            el.appendChild(ab);
            if (!oz || oz.durum === "yukleniyor") el.appendChild(elYap("div", "gl-not kts-is kts-oz-bekle", "Değişken listesi getiriliyor."));
            else if (oz.durum === "hata") el.appendChild(iskBulgu("", "Değişken listesi getirilemedi", oz.hata || ""));
            else {
                const sar = elYap("div", "kts-isk-sar kts-oz-liste");
                sar.tabIndex = 0;
                const tb = elYap("table", "dg-tablo kts-oz-tablo kts-oz-tablo-sql"), hr = elYap("tr"), gv = elYap("tbody");
                /* her değişkenin dayandığı BÜTÜN kolonlar (ölçü, süzgeç, tarih) ve SQL ifadesi (Oracle): sözlüğe de böyle girer */
                ["Değişken", "Açıklama", "Dayandığı Kolonlar", "Hesap (Oracle SQL)"].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
                const thd = elYap("thead"); thd.appendChild(hr);
                oz.liste.forEach(o => {
                    const tr_ = elYap("tr"), ad_ = elYap("td", "gl-dg-kolon", o.ad), sq_ = elYap("td", "kts-oz-sql");
                    if (o.tam_ad && o.tam_ad !== o.ad) ad_.title = "Kısaltılmamış adı: " + o.tam_ad;
                    sq_.appendChild(elYap("code", "", o.sql || ""));
                    if (o.yardimci) sq_.title = o.yardimci;
                    tr_.append(ad_, elYap("td", "", o.aciklama), elYap("td", "kts-oz-kaynak", (o.kaynaklar || []).join(", ")), sq_);
                    gv.appendChild(tr_);
                });
                tb.append(thd, gv); sar.appendChild(tb);
                el.appendChild(sar);
            }
        }
    };
    const adimlarCiz = () => {
        if (!veri) return;
        const bir = veri.birlestirme || { adimlar: [] }, adimlar = bir.adimlar || [];
        if (!adimKok.liste) {
            const bas = bolumBas("04", "Adımlar");
            bas.appendChild(elYap("span", "kts-ozet-bilgi", "Tabloları adım adım baz tabloya dönüştürün. Üç tür adım var: DÜZELTME (satır süz, boş doldur, tekilleştir, kolon seç), ÖZETLEME (işlem tablosundan anahtar başına "
                + "değişken üret: değer bazında ve zaman pencereli) ve BİRLEŞTİRME (iki kaynağı anahtarla birleştir). Her adım adı olan bir ara veri üretir; sonraki adım onu kaynak olarak kullanabilir. Sıra serbesttir: "
                + "önce düzeltip sonra birleştirebilir ya da önce birleştirip sonra düzeltebilirsiniz. Kaynak tablolara dokunulmaz."));
            const ab = elYap("div", "kts-alt-bas");
            ab.append(elYap("b", "", "Akış"), elYap("span", "kts-ozet-bilgi", "Hangi tablo hangi adımdan geçiyor."));
            adimKok.akis = elYap("div", "kts-akis-alan");
            adimKok.uyari = elYap("div", "kts-adim-uyari");
            adimKok.liste = elYap("div", "kts-adim-liste");
            const ekle_ = tip => () => { adimForm[YENI] = adimYeniForm(tip); adimlarCiz(); const k_ = adimK[YENI]; if (k_) { k_.kok.scrollIntoView({ block: "center", behavior: "smooth" }); const g_ = k_.form.querySelector(".kts-adim-ad"); if (g_) try { g_.focus({ preventScroll: true }); } catch (e) {} } };
            adimKok.duzeltBtn = kucukDugme("Düzeltme Adımı Ekle", "kts-adim-ekle-duzelt", ekle_("duzelt"));
            adimKok.ozetleBtn = kucukDugme("Özetleme Adımı Ekle", "kts-adim-ekle-ozetle", ekle_("ozetle"));
            adimKok.ekleBtn = kucukDugme("Birleştirme Adımı Ekle", "kts-adim-ekle kts-adim-ekle-birlestir", ekle_("birlestir"));
            const ed = elYap("div", "kts-isk-dugme kts-adim-ekle-satir");
            ed.append(adimKok.duzeltBtn, adimKok.ozetleBtn, adimKok.ekleBtn);
            adimEl.append(bas, ab, adimKok.akis, adimKok.uyari, adimKok.liste, ed);
        }
        /* kaynak seçenekleri ve kolonları: tablolar ya da adımlar değişince bir kez istenir (yoklamalarda gitmez) */
        const kImza = JSON.stringify([veri.tablolar.map(t => [t.ad, t.kolon]), adimlar.map(a => [a.id, a.ad, a.cikti_kolon, a.sorun])]);
        if (kImza !== adimKaynakIstenen) { adimKaynakIstenen = kImza; istek("durum", { yoklama: 1, adim_kaynak: 1 }); }
        akisCiz();
        adimKok.uyari.textContent = "";
        const sonuclar = (bir.sonuclar || []).map(x => (adimlar.find(a => a.id === x) || {}).ad).filter(Boolean);
        if (sonuclar.length > 1) adimKok.uyari.appendChild(iskBulgu("bilgi", "Birden çok sonuç var", "Çıktısı başka adımda kullanılmayan " + ftBinlik(sonuclar.length) + " adım var: " + sonuclar.join(", ")
            + ". Baz tablo tek bir sonuçtan kurulur; bunları bir birleştirme adımında bir araya getirin."));
        if (adimlar.length && (bir.kullanilmayan || []).length) adimKok.uyari.appendChild(iskBulgu("ornek", "Hiçbir adımda kullanılmayan tablo var", (bir.kullanilmayan || []).join(", ")
            + ". Bu tablonun kolonları sonuca girmez; girmesini istiyorsanız bir adımda kullanın."));
        const idler = adimlar.map(a => a.id).concat(adimForm[YENI] ? [YENI] : []);
        Object.keys(adimK).forEach(id => { if (idler.indexOf(id) < 0) { adimK[id].kok.remove(); delete adimK[id]; delete adimEk[id]; delete adimMesgul[id]; if (id !== YENI) delete adimForm[id]; } });
        idler.forEach((id, i) => {
            const a = adimlar.find(x => x.id === id) || null;
            const k = adimK[id] = adimK[id] || adimKartiKur(id);
            if (adimKok.liste.children[i] !== k.kok) adimKok.liste.insertBefore(k.kok, adimKok.liste.children[i] || null);
            if (!adimForm[id]) adimForm[id] = adimFormdan(a);
            k.no.textContent = "Adım " + (i + 1);
            k.ad.textContent = a ? a.ad : "Yeni adım";
            k.tip.textContent = TIP_AD[adimForm[id].tip];
            k.tip.className = "kts-cip gri kts-adim-tip " + adimForm[id].tip;
            k.alt.textContent = a ? (a.girdi_adlari || []).join(" + ") : "henüz kaydedilmedi";
            const d_ = a ? adimDurumu(a) : ["gri", "Kaydedilmedi"];
            k.durum.className = "kts-cip kts-adim-durum " + d_[0];
            k.durum.textContent = d_[1];
            adimFormCiz(id, a, i, k);
            adimDugmeCiz(id, a, k);
            adimSonucCiz(id, a, k);
        });
        const acik_ = !!adimForm[YENI], kaynakSayisi = veri.tablolar.length + adimlar.length;
        adimKok.ekleBtn.disabled = acik_ || kaynakSayisi < 2;
        adimKok.ekleBtn.title = kaynakSayisi < 2 ? "Birleştirmek için iki kaynak gerekir: bir tablo daha ekleyin ya da önce bir düzeltme / özetleme adımı kurun" : acik_ ? "Önce açık olan yeni adımı kaydedin ya da vazgeçin" : "İki kaynağı anahtar kolonlarla birleştirir";
        adimKok.duzeltBtn.disabled = adimKok.ozetleBtn.disabled = acik_ || !veri.tablolar.length;
        adimKok.duzeltBtn.title = acik_ ? "Önce açık olan yeni adımı kaydedin ya da vazgeçin" : "Tek bir kaynağı temizler: satır süzme, boş doldurma, tekilleştirme, kolon seçme";
        adimKok.ozetleBtn.title = acik_ ? "Önce açık olan yeni adımı kaydedin ya da vazgeçin" : "Bir kaynaktan anahtar başına değişken üretir: değer bazında ve zaman pencereli";
    };

    /* ---- genel çizim: sekmeler ve kartlar eklenir / çıkarılır; içleri yerinde tazelenir. Yalnız SEÇİLİ sekmenin
       kartı görünür. ---- */
    const gorunenAd = t => String((t && (t.gorunen || t.ad)) || "");
    const kisaAd = t => { const k_ = String(t.ad).split(".").pop(); return veri.tablolar.filter(x => String(x.ad).split(".").pop() === k_).length > 1 ? gorunenAd(t) : k_; };
    const kolIstenen = {};
    /* TABLO AÇIKLAMASI kutusu: metin (yeşil = onaylı kesin açıklama, sarı = onay bekliyor, gri = yok), dil modeline
       yazılanlar ve düğmeler. Not kutusuna yazılmakta olan metne dokunulmaz. */
    /* TABLONUN ROLLERİ: tekil kimlik, hedef, dönem ve segment kolonları. Her rolde VARSAYILAN «Yok»tur (tabloda öyle bir kolon
       yok): seçim kutusunda «Yok» seçili durur; kolon seçilince çip olur ve kutu «Kolon ekle»ye döner. Seçim hemen kaydedilir.
       Seçim, Yapılandırma bloğunun sonundaki «Onayla» ile onaylanır (blokOnayCiz); bir rol değişince onay düşer.
       Rol adları ve kolon sınırları sunucudan. */
    /* ROLDEN GELEN ANAHTAR: sağ kaynak seçilince sol kolonların karşısı dolar: sağ tablonun AYNI ROLDEKİ kolonu (dönem ↔
       dönem, segment ↔ segment, tekil kimlik ↔ tekil kimlik); yoksa aynı adlı kolonu; o da yoksa boş kalır (elle seçilir). */
    /* BLOK ONAYLARI (sunucu: kaynak_sayfa.blok_onaylari): sekme yukarıdan aşağı ADIM ADIM ilerler. Son blok dışında her bloğun
       sonunda, ORTADA tek çip durur: «Onayla» (işaretliyse onaylanmıştır; yeniden basınca onay geri alınır). «Reddet» yoktur:
       onaylamamakla aynı sonucu veriyordu. Bir blok ONAYLANMADAN sonraki bloklar AÇILMAZ.
       YALNIZ YAPILANDIRMADA ikinci çip: «Şimdilik Geç» (önce veriye bakmak isteyen için). Sonraki bloğu AÇAR ama onay DEĞİLDİR:
       kolonu seçilmemiş roller «yok» diye kaydedilmez; blok başlığında sarı «Onaylanmadı: şimdilik geçildi» durur. Roller ve
       hazırlık adımları TEK YERDEDİR (bu blok): kullanıcı bakıp döner, ayarlar ve «Onayla»ya basar. Hiçbir onay kendiliğinden verilmez. Yapılandırma'nın onayı rol
       seçimine bağlıdır: bir rol değişince karar düşer. Tabloda geçerli olmayan (gizli) blok sırada sayılmaz.
       Onay bilgisi göndermeyen sunucuda (blok_onay yok) çubuklar görünmez ve bloklar kapatılmaz. */
    /* NEREDEYİM: onaylanan blok «bitti» diye GRİLEŞİR (başlığı koyu gri, içi soluk ve renksiz; fare üzerine gelince de açılmaz)
       ve başlığında yeşil «Onaylandı» yazar. Sırası gelen ilk blok «Sırada»dır: başlığında sarı
       çip, «Onayla» düğmesi dolu renkle. Tablonun üstündeki «Aşamalar» satırı bütün blokları durumuyla gösterir; çipe basınca
       o bloğa gidilir. Onaylanan bloğun düğmesi «Onayı Geri Al» yazar (onay geri alınınca blok yeniden açılır). */
    const BLOK_DURUM = { onay: ["Onaylandı", "yesil"], sirada: ["Sırada", "sari"], gec: ["Geçildi", "sari"], kapali: ["Kapalı", "gri"], acik: ["Açık", "mavi"] };
    const blokOnayCiz = (t, k) => {
        const bo = t.blok_onay;
        let acik = true, onceki = "", siradaVar = false;
        const asamalar = [];
        k.blokSira.forEach((x, i) => {
            const kod = x[0], blok = x[1], bar = k.onayBar[kod];
            if (bo && !blok.hidden) {
                const kr_ = bo[kod] || "", dr_ = !acik ? "kapali" : kr_ === "onay" ? "onay" : kr_ === "gec" ? "gec" : !siradaVar ? "sirada" : "acik";
                if (dr_ === "sirada") siradaVar = true;
                blok.classList.toggle("kts-blok-tamam", dr_ === "onay"); blok.classList.toggle("kts-blok-sirada", dr_ === "sirada");
                asamalar.push([kod, blok, dr_]);
                const bs0 = blok.querySelector(":scope > .kts-blok-bas");
                let dc_ = bs0 ? bs0.querySelector(".kts-blok-durum") : null;
                if (bs0 && (dr_ === "onay" || dr_ === "sirada")) {
                    if (!dc_) { dc_ = elYap("span", "kts-cip kts-blok-durum", ""); bs0.appendChild(dc_); }
                    dc_.textContent = BLOK_DURUM[dr_][0]; dc_.className = "kts-cip kts-blok-durum kts-blok-durum-" + dr_;
                    dc_.title = dr_ === "onay" ? "Bu aşama onaylandı. Değiştirmek için sonundaki «Onayı Geri Al»a basın"
                        : bar ? "Şimdi bu aşamadasınız: bitince sonundaki «Onayla»ya basın" : "Şimdi bu aşamadasınız";
                } else if (dc_) dc_.remove();
            } else { blok.classList.remove("kts-blok-tamam", "kts-blok-sirada"); const dc0 = blok.querySelector(":scope > .kts-blok-bas > .kts-blok-durum"); if (dc0) dc0.remove(); }
            /* KAPALI BLOK GÖRÜNÜR (akışta daha hangi aşamaların olduğu görülsün): yalnız başlık şeridi, GRİ; içi ve onay çubuğu yok.
               Başlığında neyin onaylanınca açılacağı yazar (bir önceki görünen blok). */
            const kapali = !!bo && !acik, bas_ = blok.querySelector(":scope > .kts-blok-bas");
            blok.classList.toggle("kts-blok-kapali", kapali);
            /* (şimdilik geçilen yapılandırma: başlıkta sarı hatırlatma; onaylanınca kalkar) */
            let gc_ = bas_ ? bas_.querySelector(".kts-blok-gecildi") : null;
            if (bas_ && bo && bo[kod] === "gec") {
                if (!gc_) { gc_ = elYap("span", "kts-cip sari kts-blok-gecildi", "Onaylanmadı: şimdilik geçildi"); bas_.appendChild(gc_); }
                gc_.title = kod === "tanim" ? "Kolon açıklamaları tamamlanmadı ya da onaylanmadı. Açıklamaları tamamlayıp bloğun sonundaki «Onayla»ya basın. Baz tablo, açıklaması eksik kolonla oluşturulmaz"
                    : "Roller ve hazırlık adımları henüz onaylanmadı. Veriye baktıktan sonra buraya dönüp ayarlayın ve bloğun sonundaki «Onayla»ya basın";
            } else if (gc_) gc_.remove();
            let kl_ = bas_ ? bas_.querySelector(".kts-blok-kilit") : null;
            if (kapali && bas_) {
                if (!kl_) { kl_ = elYap("span", "kts-cip gri kts-blok-kilit", ""); bas_.appendChild(kl_); }
                kl_.textContent = "«" + onceki + "» onaylanınca açılır"; kl_.title = "Bu aşama henüz kapalı: sırası gelince, «" + onceki + "» bloğunun sonundaki «Onayla» ile açılır";
            } else if (kl_) kl_.remove();
            /* KAPALI BLOKTA İÇİNDEKİ BÖLÜMLER de okunur (akışta o aşamada ne yapılacağı görülsün): başlık şeridinin altında, HER
               BÖLÜM AYRI SATIRDA: numarası (blok.sıra), adı ve o bölümde ne yapıldığı (BLOK_BOLUM) */
            let al_ = blok.querySelector(":scope > .kts-blok-altlar");
            if (kapali && bas_ && BLOK_BOLUM[kod]) {
                if (!al_) { al_ = elYap("div", "kts-blok-altlar"); blok.insertBefore(al_, bas_.nextSibling); }
                const im_ = JSON.stringify(BLOK_BOLUM[kod].map(x => bolumNo(t, x[0])));
                if (al_.dataset.imza !== im_) {
                    al_.dataset.imza = im_; al_.textContent = "";
                    BLOK_BOLUM[kod].forEach(x => { const s_ = elYap("div", "kts-blok-alt"); s_.append(elYap("span", "kts-bolum-no", bolumNo(t, x[0])), elYap("b", "kts-blok-alt-ad", x[1]), elYap("span", "kts-blok-alt-ne", x[2])); al_.appendChild(s_); });
                }
            } else if (al_) al_.remove();
            if (!blok.hidden) onceki = blok.getAttribute("aria-label") || onceki;
            if (bar) {
                const karar = bo ? bo[kod] || "" : null, sonraki = k.blokSira.slice(i + 1).map(y => y[1]).find(y => !y.hidden);
                /* TANIMLAR: açıklaması eksik kolon varken «Onayla» KAPALI; yanında kırmızı «Açıklaması eksik: N kolon» (tıklayınca eksikler listelenir) */
                const ek_ = kod === "tanim" ? (t.aciklama_eksik || {}) : {}, eksikN = ek_.sayi || 0;
                const eksikAd = eksikN ? eksikYazi(ek_.kolonlar, ek_.neden_adi, 12) + (eksikN > 12 ? " ve " + ftBinlik(eksikN - 12) + " kolon daha" : "") : "";
                const imza = JSON.stringify([karar, !!k.onayMesgul, k.onayHata && k.onayHata[kod] || "", sonraki ? sonraki.getAttribute("aria-label") : "", eksikN, eksikAd]);
                if (bar.dataset.imza !== imza) {
                    bar.dataset.imza = imza;
                    bar.textContent = "";
                    bar.hidden = karar === null;
                    if (karar !== null) {
                        const ad_ = blok.getAttribute("aria-label"), sn_ = sonraki ? sonraki.getAttribute("aria-label") : "";
                        bar.appendChild(elYap("b", "kts-blok-onay-ad", ad_ + " Onayı"));
                        if (karar === "onay") bar.appendChild(elYap("span", "kts-cip yesil kts-blok-onay-tamam", "Onaylandı"));
                        const gr_ = elYap("div", "gl-cipler kts-blok-onay-cipler"); gr_.setAttribute("role", "group"); gr_.setAttribute("aria-label", ad_ + " onayı");
                        [["onay", karar === "onay" ? "Onayı Geri Al" : "Onayla", "kts-onay-evet", karar === "onay" ? "Onaylandı" + (sn_ ? ": «" + sn_ + "» açık" : "") + ". Tıklayın: onayı geri al" : (kod === "yapi" ? "Tekil kimlik, hedef, dönem ve segment seçimini onaylar (kolonu seçilmeyen rol «Yok» sayılır)"
                            : eksikN ? "Onaylanamaz: " + ftBinlik(eksikN) + " kolonun açıklaması eksik. Açıklamaları tamamlayın ya da kullanmayacağınız kolonu «Çalışılacak Kolonlar»dan çıkarın"
                            : kod === "tanim" ? "Tablo ve kolon açıklamalarını onaylar" : "Bu adımı onaylar") + (sn_ && !eksikN ? "; «" + sn_ + "» açılır" : "")]]
                         .concat(kod === "yapi" ? [["gec", "Şimdilik Geç", "kts-onay-gec", karar === "gec" ? "Geçildi" + (sn_ ? ": «" + sn_ + "» açık" : "") + "; roller ve hazırlık adımları onaylanmadı. Tıklayın: geri al"
                             : "Önce veriye bakmak için: onaylamadan" + (sn_ ? " «" + sn_ + "» bloğunu açar" : " sonraki bloğu açar") + ". Kolonu seçilmemiş roller «Yok» diye kaydedilmez; dönünce ayarlayıp «Onayla»ya basarsınız"]]
                         : kod === "tanim" ? [["gec", "Şimdilik Geç", "kts-onay-gec", karar === "gec" ? "Geçildi" + (sn_ ? ": «" + sn_ + "» açık" : "") + "; kolon açıklamaları onaylanmadı. Tıklayın: geri al"
                             : "Açıklamaları sonra tamamlamak için: onaylamadan" + (sn_ ? " «" + sn_ + "» bloğunu açar" : " sonraki bloğu açar") + ". Onay sayılmaz; baz tablo, açıklaması eksik kolonla oluşturulmaz"]] : []).forEach(c => {
                            const sc_ = karar === c[0], b_ = elYap("button", "gl-cip gl-cip-tik " + c[2] + (sc_ ? " secili" : ""), c[1]);
                            b_.type = "button"; b_.disabled = !!k.onayMesgul || (c[0] === "onay" && eksikN > 0 && !sc_); b_.setAttribute("aria-pressed", sc_ ? "true" : "false"); b_.title = c[3];
                            b_.onclick = () => {
                                k.onayMesgul = true; k.onayHata = k.onayHata || {}; k.onayHata[kod] = ""; blokOnayCiz(t, k);
                                istek("blok_onay", { tablo: t.ad, blok: kod, karar: sc_ ? "" : c[0], sessiz: 1 }).then(j => {
                                    k.onayMesgul = false; k.onayHata[kod] = j && j.tamam ? "" : (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi."; ciz(); });
                            };
                            gr_.appendChild(b_);
                        });
                        bar.appendChild(gr_);
                        if (eksikN) {
                            const ec_ = elYap("button", "kts-cip kirmizi kts-eksik-cip", "Açıklaması eksik: " + ftBinlik(eksikN) + " kolon");
                            ec_.type = "button"; ec_.title = eksikAd + ". Tıklayın: eksik kolonlar listelenir";
                            ec_.onclick = () => eksikGoster(t.ad);
                            bar.appendChild(ec_);
                        }
                        if (k.onayHata && k.onayHata[kod]) bar.appendChild(elYap("span", "kts-cip kirmizi kts-blok-onay-hata", k.onayHata[kod]));
                    }
                }
            }
            if (bo && !blok.hidden && bar && bo[kod] !== "onay" && bo[kod] !== "gec") acik = false;
        });
        /* AŞAMALAR: tablonun üstünde, her blok durumuyla tek çip (tıklayınca o bloğa gidilir) */
        if (k.asama) {
            const imza = JSON.stringify(asamalar.map(a => [a[0], a[2]]));
            k.asama.hidden = !asamalar.length;
            if (k.asama.dataset.imza !== imza) {
                k.asama.dataset.imza = imza; k.asama.textContent = "";
                k.asama.appendChild(elYap("b", "", "Aşamalar"));
                asamalar.forEach(a => {
                    const d_ = BLOK_DURUM[a[2]], c_ = elYap("button", "kts-cip " + d_[1] + " kts-asama-cip kts-asama-" + a[2], (a[1].blokNo || "") + " " + a[1].getAttribute("aria-label") + ": " + d_[0]);
                    c_.type = "button"; c_.dataset.blok = a[0];
                    if (a[2] === "sirada") c_.setAttribute("aria-current", "step");
                    c_.title = (a[2] === "onay" ? "Onaylandı" : a[2] === "sirada" ? "Şimdi bu aşamadasınız" : a[2] === "gec" ? "Onaylanmadan geçildi; dönüp onaylamanız gerekir" : a[2] === "kapali" ? "Önceki aşama onaylanınca açılır" : "Açık") + ". Tıklayın: bu aşamaya gidilir";
                    c_.onclick = () => { try { a[1].scrollIntoView({ behavior: "smooth", block: "start" }); } catch (h) { a[1].scrollIntoView(); } };
                    k.asama.appendChild(c_);
                });
            }
        }
    };
    const rolAnahtarDoldur = f => {
        const sagT = f.sag.indexOf("t:") === 0 ? veri.tablolar.find(x => x.ad === f.sag.slice(2)) : null, sagK = kaynakKolon(f.sag), sagR = (sagT && sagT.roller) || {};
        f.anahtar = f.rolAnahtar.map(x => { const es = ((sagR[x.rol] || {}).kolonlar || [])[x.sira]; return [x.kolon, es || (sagK.indexOf(x.kolon) >= 0 ? x.kolon : "")]; });
    };
    const rolAdimAc = (t, kod, baskaTablo) => {
        const kok_ = kisaAd(t).replace(/[^A-Za-z0-9_]/g, "_").replace(/^[^A-Za-z]+/, "").slice(0, 22) || "TABLO";
        const adimlar_ = (veri.birlestirme || {}).adimlar || [], rl = t.roller || {};
        const ek = adimlar_.find(a => adimTip(a) === "duzelt" && a.ad === kok_ + "_EK" && a.kaynak && a.kaynak.tur === "tablo" && a.kaynak.ad === t.ad);
        let id = YENI;
        if (baskaTablo) {
            /* anahtarın SOL tarafı bu tablonun rollerinden hazır gelir (dönem, segment, tekil kimlik); sağ taraf seçilir */
            const sol = [];
            ["donem", "segment", "kimlik"].forEach(r_ => ((rl[r_] || {}).kolonlar || []).forEach((c, i_) => sol.push({ rol: r_, sira: i_, kolon: c })));
            adimForm[YENI] = Object.assign(adimYeniForm("birlestir"), { ad: kok_ + "_HEDEF", sol: ek ? "a:" + ek.id : "t:" + t.ad, sag: "", tur: "sol", anahtar: sol.length ? sol.map(x => [x.kolon, ""]) : [["", ""]], rolAnahtar: sol });
        } else if (ek) {
            id = ek.id;
            adimForm[id] = adimFormdan(ek);
            if (!adimForm[id].turet.some(q => q.tur === kod)) adimForm[id].turet.push(turetYeni(kod));
        } else adimForm[YENI] = Object.assign(adimYeniForm("duzelt"), { ad: kok_ + "_EK", kaynak: "t:" + t.ad, turet: [turetYeni(kod)] });
        sekmeSec(BIR);
        setTimeout(() => { const k_ = adimK[id]; if (k_ && k_.kok) k_.kok.scrollIntoView({ block: "center", behavior: "smooth" }); }, 200);
    };
    /* KOLON SEÇİMİ: «Bütün kolonlar kalsın» / «Yalnız seçtiklerim kalsın» / «Seçtiklerim çıkarılsın». Kolonlar TIKLANIR
       çiptir: yeşil = kalıyor, üstü çizili = çıkarıldı. Tıklama HEMEN uygulanır (ayrı bir onay düğmesi yok): sunucu seçimi
       kaydeder; ilk satırlar, kolon özeti, açıklamalar ve adımlar o andan sonra yalnız kalan kolonları görür. Kaynak tablo
       DEĞİŞMEZ; seçim her zaman geri alınabilir. Rol olarak seçili kolon çıkarılamaz (sunucu söyler). Ekrandaki durum
       sunucudaki seçimden çizilir; «Yalnız seçtiklerim kalsın» seçilip henüz kolon seçilmediyse çipler yansızdır. */
    /* ---------------- 02 ÇALIŞILACAK KOLONLAR ----------------
       ÇOK KOLONLU tablo (binlerce kolon) için kurulmuştur: kolonlar çip yığını olarak DEĞİL, aranabilen, süzülebilen ve SAYFALI
       tek bir tabloda durur (ekrana bir sayfa satır çizilir). İşlem iki türlüdür:
         tek tek : satırdaki durum çipi (Kullanılıyor / Çıkarıldı) tıklanır;
         toplu   : aramaya ve «Göster» seçimine uyan BÜTÜN kolonlar (yalnız ekrandaki sayfa değil) çıkarılır, geri alınır ya da
                   yalnız onlar bırakılır (ör. adında RSK geçen her kolon).
       Arama: adında geçen yazı; virgülle ayrılan parçalardan HERHANGİ biri (büyük / küçük harf ayırmaz; sunucuya gitmez).
       KOLON LİSTESİ: kullanıcı kolon adlarının yazılı olduğu bir dosya verir (Excel .xlsx, CSV, metin). Dosyayı SUNUCU okur
       (kolon_listesi_oku; dosya saklanmaz); adlar tablonun kolonlarıyla eşlenir (büyük / küçük harf ayırmaz; «TABLO.KOLON»
       yazımında noktadan sonrası da denenir) ve yalnız EŞLEŞEN kolonlar listelenir. Sonra aynı «Toplu işlem» düğmeleri
       kullanılır: «Listelenenleri Çıkar» (listedekiler çıkar) ya da «Yalnız Listelenenler Kalsın» (yalnız listedekiler
       kalır). Tabloda olmayan adlar ayrıca sayılır ve gösterilir. Liste kaldırılana kadar süzgeç olarak durur.
       ROL KOLONLARI (tekil kimlik, hedef, dönem, segment) her zaman kalır: çipleri kilitlidir, toplu işlem onlara dokunmaz.
       Kayıt (kolon_secim_kaydet {mod, kolonlar}): yazım kendiliğinden seçilir, KISA olan liste gider («tut»: kalanlar;
       «cikar»: çıkarılanlar; hepsi kalıyorsa «hepsi»). Her işlem hemen uygulanır; kaynak veri değişmez. */
    const KONF_SAYFA = 100;
    const secimCiz = (t, k) => {
        const ks_ = t.kolon_secim || { mod: "hepsi", kolonlar: [], tum: [] }, tum = ks_.tum || [], dr_ = ks_.durum || [];
        const imza = JSON.stringify([ks_, !!k.secimMesgul, k.secimHata || "", k.secimListe ? [k.secimListe.dosya, k.secimListe.adlar.length] : 0, !!k.secimListeMesgul, k.secimListeHata || "", !!k.secimListeYokAcik]);
        if (k.secimImza === imza) return;
        k.secimImza = imza;
        /* kolonların durumu SUNUCUDAN (durum satırları); satır yoksa seçimden hesaplanır */
        const bilgi = {}, secSet = new Set(ks_.kolonlar || []);
        dr_.forEach(r_ => { bilgi[r_.ad] = r_; });
        const kalanMi = c => (bilgi[c] ? !!bilgi[c].kullaniliyor : ks_.mod === "tut" ? secSet.has(c) : ks_.mod === "cikar" ? !secSet.has(c) : true);
        const rolu = c => ((bilgi[c] || {}).roller || []).join(", ");
        const kalan = tum.filter(kalanMi);
        const kaydet = (m, kolonlar) => {
            k.secimMesgul = true; k.secimImza = ""; secimCiz(t, k);
            k.secimHata = "";
            istek("kolon_secim_kaydet", { tablo: t.ad, mod: m, kolonlar: kolonlar, kolonlar_tablo: t.ad, sessiz: 1 }).then(j => {
                k.secimMesgul = false; k.secimImza = ""; k.rolImza = "";
                /* (seçim kaydedilemediyse nedeni BURADA, seçimin yanında yazar: sayfanın başında gözden kaçmasın) */
                k.secimHata = j && j.tamam ? "" : (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
                if (j && j.tamam) onizlemeIste(t.ad);
                ciz();
            });
        };
        /* kalacak kolon kümesini kaydeder: rol kolonları her zaman içindedir; kısa olan liste gider */
        const kalaniKaydet = yeni => {
            const s_ = new Set(yeni), son = tum.filter(c => s_.has(c) || rolu(c));
            if (son.length === tum.length) { kaydet("hepsi", []); return; }
            if (son.length * 2 <= tum.length) { kaydet("tut", son); return; }
            const ss = new Set(son);
            kaydet("cikar", tum.filter(c => !ss.has(c)));
        };
        const el = k.secimKutu;
        /* (arama kutusunda yazarken yeniden çizilirse imleç yerinde kalır) */
        const eskiAra = el.querySelector(".kts-konf-ara"), odakli = !!eskiAra && document.activeElement === eskiAra, imlec = odakli ? eskiAra.selectionStart : null;
        el.textContent = "";
        const satir = (baslik, sinif) => { const r_ = elYap("div", "kts-ozet-kaynak kts-konf-satir " + sinif); r_.appendChild(elYap("b", "", baslik)); el.appendChild(r_); return r_; };
        const dugme = (metin, sinif, basildi, ipucu, kapali) => { const b_ = elYap("button", "dg-toplu-btn " + sinif, metin); b_.type = "button"; b_.disabled = !!k.secimMesgul || !!kapali; b_.title = ipucu || ""; b_.onclick = basildi; return b_; };
        const araSade = x => String(x || "").toUpperCase().replace(/İ/g, "I").trim();
        const parcala = x => araSade(x).split(",").map(p => p.trim()).filter(Boolean);
        /* 1) ARAMA ve ÖZET */
        const r1 = satir("Kolon ara", "kts-konf-ust");
        const ara_ = document.createElement("input");
        ara_.type = "search"; ara_.className = "ft-esik-kutu kts-filtre-deger kts-konf-ara"; ara_.placeholder = "Adında geçen yazı; virgülle birden çok (ör. RSK, LIMIT)"; ara_.value = k.secimAra || "";
        ara_.setAttribute("aria-label", "Kolon ara");
        ara_.title = "Kolon adında geçen yazıyı yazın; virgülle ayırdığınız parçalardan herhangi birini taşıyan kolonlar listelenir. Toplu işlem düğmeleri listelenen bütün kolonlara uygulanır";
        const araSayi = elYap("span", "kts-cip gri kts-konf-ara-sayi", "");
        const ozet_ = elYap("span", "kts-cip " + (kalan.length < tum.length ? "mavi" : "gri") + " kts-konf-sayi", ftBinlik(kalan.length) + " / " + ftBinlik(tum.length) + " kolon kullanılıyor");
        ozet_.title = ftBinlik(tum.length - kalan.length) + " kolon çıkarıldı";
        r1.append(ara_, araSayi, ozet_);
        if (k.secimHata) { const h_ = elYap("span", "kts-cip kirmizi kts-konf-hata", "Kaydedilemedi: " + k.secimHata); h_.title = k.secimHata; r1.appendChild(h_); }
        /* 1b) KOLON LİSTESİ (dosyadan): eşleşen kolonlar listelenir; toplu işlem düğmeleri onlara uygulanır */
        const rl = satir("Kolon listesi", "kts-konf-liste-satir"), liste_ = k.secimListe || null;
        const lNorm = liste_ ? new Set() : null, tumNorm = new Set(tum.map(araSade));
        const listeYok = [];
        if (liste_) liste_.adlar.forEach(a => {
            const n_ = araSade(a), son_ = n_.split(".").pop();
            if (tumNorm.has(n_)) lNorm.add(n_); else if (son_ && tumNorm.has(son_)) lNorm.add(son_); else listeYok.push(a);
        });
        const yenile = () => { k.secimImza = ""; secimCiz(t, k); };
        const dosyaGir = document.createElement("input");
        dosyaGir.type = "file"; dosyaGir.className = "kts-konf-liste-dosya"; dosyaGir.accept = ".xlsx,.csv,.txt,.tsv"; dosyaGir.hidden = true;
        dosyaGir.setAttribute("aria-label", "Kolon adlarının yazılı olduğu dosya");
        dosyaGir.onchange = () => {
            const f_ = dosyaGir.files && dosyaGir.files[0];
            dosyaGir.value = "";
            if (!f_) return;
            if (f_.size > 5 * 1024 * 1024) { k.secimListeHata = "Dosya çok büyük (en çok 5 MB). Yalnız kolon adlarını içeren bir dosya verin."; yenile(); return; }
            k.secimListeMesgul = true; k.secimListeHata = ""; yenile();
            const bitir = (j) => {
                k.secimListeMesgul = false;
                if (j && j.tamam && Array.isArray(j.adlar)) { k.secimListe = { dosya: j.dosya || f_.name, adlar: j.adlar, kesildi: !!j.kesildi }; k.secimGoster = "hepsi"; k.secimSayfa = 0; k.secimListeYokAcik = false; }
                else k.secimListeHata = (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
                yenile();
            };
            const oku_ = new FileReader();
            oku_.onerror = () => bitir({ tamam: false, hata: "Dosya okunamadı." });
            oku_.onload = () => fetch(getWebAppBackendUrl("kolon_listesi_oku"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ad: f_.name, veri: String(oku_.result || "") }) })
                .then(r_ => r_.json()).then(bitir).catch(() => bitir({ tamam: false, hata: "Sunucuya ulaşılamadı; yeniden deneyin." }));
            oku_.readAsDataURL(f_);
        };
        rl.appendChild(dosyaGir);
        const yukleIpucu = "Kolon adlarının yazılı olduğu Excel (.xlsx), CSV ya da metin dosyası. Dosyadaki adlarla eşleşen kolonlar listelenir; sonra «Toplu işlem» düğmeleriyle topluca çıkarılır ya da yalnız onlar bırakılır. Dosya saklanmaz";
        if (k.secimListeMesgul) rl.appendChild(elYap("span", "kts-cip mavi kts-konf-liste-is", "Dosya okunuyor"));
        else if (!liste_) rl.appendChild(dugme("Dosyadan Liste Yükle", "kts-konf-liste-yukle", () => dosyaGir.click(), yukleIpucu));
        else {
            const d1 = elYap("span", "kts-cip mavi kts-konf-liste-dosya-cip", liste_.dosya + ": " + ftBinlik(liste_.adlar.length) + " ad");
            d1.title = liste_.kesildi ? "Dosyada daha çok ad var; ilk " + ftBinlik(liste_.adlar.length) + " ad okundu" : "Dosyadan okunan ad sayısı (tekrarlar bir kez sayılır)";
            const d2 = elYap("span", "kts-cip " + (lNorm.size ? "yesil" : "sari") + " kts-konf-liste-eslesen", lNorm.size ? ftBinlik(lNorm.size) + " kolon eşleşti" : "Eşleşen kolon yok");
            d2.title = "Dosyadaki adlardan bu tabloda bulunan kolon sayısı; aşağıda yalnız bunlar listelenir";
            rl.append(d1, d2);
            if (listeYok.length) {
                const d3 = elYap("button", "kts-cip sari kts-konf-liste-yok-cip", ftBinlik(listeYok.length) + " ad tabloda yok");
                d3.type = "button"; d3.setAttribute("aria-expanded", k.secimListeYokAcik ? "true" : "false");
                d3.title = "Dosyada yazan ama bu tabloda olmayan adlar; görmek için basın";
                d3.onclick = () => { k.secimListeYokAcik = !k.secimListeYokAcik; yenile(); };
                rl.appendChild(d3);
            }
            rl.append(dugme("Başka Dosya", "kts-konf-liste-baska", () => dosyaGir.click(), yukleIpucu),
                      dugme("Listeyi Kaldır", "kts-konf-liste-kaldir", () => { k.secimListe = null; k.secimListeYokAcik = false; k.secimSayfa = 0; yenile(); }, "Liste süzgeci kalkar; kolon seçimi değişmez"));
        }
        if (k.secimListeHata) { const h_ = elYap("span", "kts-cip kirmizi kts-konf-liste-hata", "Liste okunamadı: " + k.secimListeHata); h_.title = k.secimListeHata; rl.appendChild(h_); }
        if (liste_ && k.secimListeYokAcik && listeYok.length) {
            const yk = elYap("div", "kts-ozet-kaynak kts-konf-liste-yok");
            yk.append(elYap("b", "", "Tabloda olmayan adlar"), elYap("span", "kts-konf-liste-yok-adlar", listeYok.slice(0, 300).join(", ") + (listeYok.length > 300 ? " … ve " + ftBinlik(listeYok.length - 300) + " ad daha" : "")));
            el.appendChild(yk);
        }
        /* 2) GÖSTER, 3) TOPLU İŞLEM, 4) KOLONLAR (sayfalı tablo): arama ve «Göster» değişince yalnız bu üçü yeniden çizilir */
        const r2 = satir("Göster", "kts-konf-goster"), r3 = satir("Toplu işlem", "kts-konf-toplu"), govde = elYap("div", "kts-konf-liste");
        el.appendChild(govde);
        let listelenen = [];
        const listeCiz = () => {
            const q = parcala(k.secimAra), uyan = c => (!q.length || q.some(p => araSade(c).indexOf(p) >= 0)) && (!lNorm || lNorm.has(araSade(c)));
            const goster = k.secimGoster || "hepsi", aranan = tum.filter(uyan);
            const L = listelenen = aranan.filter(c => goster === "hepsi" || (goster === "kalan") === kalanMi(c));
            araSayi.hidden = !q.length;
            araSayi.textContent = aranan.length ? ftBinlik(aranan.length) + " / " + ftBinlik(tum.length) + " kolon eşleşti" : "Eşleşen kolon yok";
            araSayi.classList.toggle("sari", !!q.length && !aranan.length); araSayi.classList.toggle("gri", !q.length || !!aranan.length);
            /* GÖSTER: hangi kolonlar listelensin (sayılar aramaya uyanlar içinde) */
            while (r2.childNodes.length > 1) r2.removeChild(r2.lastChild);
            const gr_ = elYap("div", "gl-cipler kts-konf-goster-cipler"); gr_.setAttribute("role", "group"); gr_.setAttribute("aria-label", "Listelenecek kolonlar");
            [["hepsi", "Tümü", aranan.length], ["kalan", "Kullanılanlar", aranan.filter(kalanMi).length], ["cikan", "Çıkarılanlar", aranan.filter(c => !kalanMi(c)).length]].forEach(x => {
                const b_ = elYap("button", "gl-cip gl-cip-tik kts-konf-goster-cip" + (goster === x[0] ? " secili" : ""), x[1] + " (" + ftBinlik(x[2]) + ")");
                b_.type = "button"; b_.setAttribute("aria-pressed", goster === x[0] ? "true" : "false"); b_.dataset.goster = x[0];
                b_.onclick = () => { k.secimGoster = x[0]; k.secimSayfa = 0; listeCiz(); };
                gr_.appendChild(b_);
            });
            r2.appendChild(gr_);
            /* TOPLU İŞLEM: listelenen BÜTÜN kolonlara (bütün sayfalar); rol kolonlarına dokunulmaz; en az bir kolon kalır */
            while (r3.childNodes.length > 1) r3.removeChild(r3.lastChild);
            const cikar_ = L.filter(c => kalanMi(c) && !rolu(c)), geri_ = L.filter(c => !kalanMi(c));
            const lKume = new Set(L), yalniz_ = tum.filter(c => lKume.has(c) || rolu(c)), suzulu = L.length < tum.length;
            const nerede = lNorm ? "Dosyadaki listeyle eşleşen" + (q.length || goster !== "hepsi" ? ", aramaya ve «Göster» seçimine de uyan" : "") + " bütün kolonlar (yalnız bu sayfadakiler değil): "
                : q.length || goster !== "hepsi" ? "Aramaya ve «Göster» seçimine uyan bütün kolonlar (yalnız bu sayfadakiler değil): " : "Tablonun bütün kolonları: ";
            r3.append(
                dugme("Listelenenleri Çıkar (" + ftBinlik(cikar_.length) + ")", "kts-konf-toplu-cikar", () => { const s_ = new Set(cikar_); kalaniKaydet(kalan.filter(c => !s_.has(c))); },
                      !cikar_.length ? "Listelenenler içinde çıkarılabilecek kolon yok" : kalan.length - cikar_.length < 1 ? "En az bir kolon kalmalı: aramayı daraltın" : nerede + ftBinlik(cikar_.length) + " kolon çıkarılır (rol kolonları kalır)",
                      !cikar_.length || kalan.length - cikar_.length < 1),
                dugme("Listelenenleri Geri Al (" + ftBinlik(geri_.length) + ")", "kts-konf-toplu-geri", () => kalaniKaydet(kalan.concat(geri_)),
                      geri_.length ? nerede + "çıkarılmış " + ftBinlik(geri_.length) + " kolon yeniden kullanılır" : "Listelenenler içinde çıkarılmış kolon yok", !geri_.length),
                dugme("Yalnız Listelenenler Kalsın (" + ftBinlik(L.length) + ")", "kts-konf-toplu-yalniz", () => kalaniKaydet(L),
                      !suzulu ? "Önce arama yazın, dosyadan liste yükleyin ya da «Göster»den seçin: listelenenler kalır, öteki bütün kolonlar çıkarılır" : !L.length ? "Listelenen kolon yok"
                          : nerede + "yalnız bu " + ftBinlik(L.length) + " kolon (ve rol kolonları) kalır; öteki " + ftBinlik(tum.length - yalniz_.length) + " kolon çıkarılır",
                      !suzulu || !L.length || (yalniz_.length === kalan.length && yalniz_.every(kalanMi))),
                dugme("Bütün Kolonlar Kalsın", "kts-konf-toplu-hepsi", () => kaydet("hepsi", []), kalan.length < tum.length ? "Seçim kalkar: " + ftBinlik(tum.length) + " kolonun hepsi kullanılır" : "Bütün kolonlar zaten kullanılıyor", kalan.length === tum.length));
            /* KOLONLAR: listelenenlerin bir sayfası; durum çipi tıklanınca kolon çıkar / geri gelir */
            govde.textContent = "";
            const sayfaSay = Math.max(1, Math.ceil(L.length / KONF_SAYFA));
            k.secimSayfa = Math.min(Math.max(0, k.secimSayfa || 0), sayfaSay - 1);
            const ilk = k.secimSayfa * KONF_SAYFA, dilim = L.slice(ilk, ilk + KONF_SAYFA);
            const ab = elYap("div", "kts-alt-bas kts-konf-durum-bas");
            ab.append(elYap("b", "", "Kolonlar"), elYap("span", "kts-ozet-bilgi", ftBinlik(kalan.length) + " kolon kullanılıyor, " + ftBinlik(tum.length - kalan.length) + " kolon çıkarıldı."
                + (L.length ? " Listelenen " + ftBinlik(L.length) + " kolondan " + ftBinlik(ilk + 1) + " - " + ftBinlik(ilk + dilim.length) + " arası gösteriliyor." : "")));
            govde.appendChild(ab);
            if (!L.length) { const r_ = elYap("div", "kts-ozet-kaynak kts-konf-bos"); r_.appendChild(elYap("span", "kts-cip gri", "Listelenecek kolon yok")); govde.appendChild(r_); return; }
            const sar = elYap("div", "kts-isk-sar kts-isk-ay-sar kts-konf-durum-sar"), tb = elYap("table", "dg-tablo kts-isk-ay kts-konf-durum"), hr = elYap("tr"), thd = elYap("thead"), gv = elYap("tbody");
            ["Kolon", "Tip", "Durum"].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
            thd.appendChild(hr); tb.appendChild(thd);
            dilim.forEach(c => {
                const kaliyor = kalanMi(c), rol_ = rolu(c), sonKolon = kaliyor && kalan.length === 1, r_ = bilgi[c] || {};
                const tr_ = elYap("tr", kaliyor ? "" : "kts-konf-cikti"), tdD = elYap("td", "kts-konf-durum-hucre");
                const cp = elYap("button", "kts-cip kts-konf-durum-cip kts-konf-kolon " + (kaliyor ? "yesil" : "kirmizi") + (rol_ ? " kts-konf-rol" : ""), kaliyor ? "Kullanılıyor" : "Çıkarıldı");
                cp.type = "button"; cp.dataset.kolon = c; cp.disabled = !!k.secimMesgul || sonKolon || !!rol_;
                cp.setAttribute("aria-pressed", kaliyor ? "true" : "false"); cp.setAttribute("aria-label", c + ": " + (kaliyor ? "kullanılıyor" : "çıkarıldı"));
                cp.title = rol_ ? rol_ + " olarak seçili: her zaman kalır. Çıkarmak için önce rolden kaldırın" : sonKolon ? "En az bir kolon kalmalı" : kaliyor ? "Kullanılıyor. Tıklayın: çıkar" : "Çıkarıldı. Tıklayın: geri al";
                cp.onclick = () => { if (document.activeElement === ara_) k.secimAraOdak = true; kalaniKaydet(kaliyor ? kalan.filter(x => x !== c) : kalan.concat([c])); };
                tdD.appendChild(cp);
                (r_.roller || []).forEach(x => tdD.appendChild(elYap("span", "kts-cip mavi", x)));
                tr_.append(elYap("td", "gl-dg-kolon", c), elYap("td", r_.tur ? "" : "kts-ozet-yok", r_.tur || "Bilinmiyor"), tdD);
                gv.appendChild(tr_);
            });
            tb.appendChild(gv); sar.appendChild(tb); govde.appendChild(sar);
            if (sayfaSay > 1) {
                const sy = elYap("div", "kts-ozet-kaynak kts-konf-sayfa");
                const git = n => { k.secimSayfa = n; listeCiz(); };
                sy.append(elYap("b", "", "Sayfa"),
                          dugme("İlk", "kts-konf-sayfa-ilk", () => git(0), "İlk sayfa", k.secimSayfa === 0), dugme("Önceki", "kts-konf-sayfa-onceki", () => git(k.secimSayfa - 1), "Önceki " + ftBinlik(KONF_SAYFA) + " kolon", k.secimSayfa === 0),
                          elYap("span", "kts-cip gri kts-konf-sayfa-no", ftBinlik(k.secimSayfa + 1) + " / " + ftBinlik(sayfaSay)),
                          dugme("Sonraki", "kts-konf-sayfa-sonraki", () => git(k.secimSayfa + 1), "Sonraki " + ftBinlik(KONF_SAYFA) + " kolon", k.secimSayfa >= sayfaSay - 1), dugme("Son", "kts-konf-sayfa-son", () => git(sayfaSay - 1), "Son sayfa", k.secimSayfa >= sayfaSay - 1));
                govde.appendChild(sy);
            }
        };
        ara_.oninput = () => { k.secimAra = ara_.value; k.secimSayfa = 0; listeCiz(); };
        ara_.onkeydown = e => {
            /* Enter: TEK kolon listeleniyorsa o kolonu çıkarır / geri alır */
            if (e.key !== "Enter" || listelenen.length !== 1) return;
            const cp = govde.querySelector(".kts-konf-kolon");
            if (cp && !cp.disabled) { e.preventDefault(); k.secimAraOdak = true; cp.click(); }
        };
        listeCiz();
        if ((odakli || k.secimAraOdak) && !k.secimMesgul) { k.secimAraOdak = false; ara_.focus({ preventScroll: true }); if (imlec !== null) { try { ara_.setSelectionRange(imlec, imlec); } catch (e_) { /* (bazı tarayıcılarda arama kutusu imleç almaz) */ } } }
        else if (odakli) k.secimAraOdak = true;
    };
    /* ROL SÖZLERİ: «Başka Tablodan Al» formu ve «Kuralla Oluştur» DÖRT ROLDE de aynıdır; cümleler rolün adıyla kurulur */
    const ROL_SOZ = {
        kimlik: { Ad: "Tekil kimlik", ad: "tekil kimlik", Bas: "Tekil Kimliği", Belirtme: "Tekil kimliği", TamlayanB: "Tekil Kimliğin", Tamlayan: "Tekil kimliğin", tamlayan: "tekil kimliğin", yonelme: "tekil kimliğe", cogul: "tekil kimlikler", oneri: "KIMLIK", satir: "Kimliğin tablosu" },
        hedef: { Ad: "Hedef", ad: "hedef", Bas: "Hedefi", Belirtme: "Hedefi", TamlayanB: "Hedefin", Tamlayan: "Hedefin", tamlayan: "hedefin", yonelme: "hedefe", cogul: "hedefler", oneri: "HEDEF" },
        donem: { Ad: "Dönem", ad: "dönem", Bas: "Dönemi", Belirtme: "Dönemi", TamlayanB: "Dönemin", Tamlayan: "Dönemin", tamlayan: "dönemin", yonelme: "döneme", cogul: "dönemler", oneri: "DONEM" },
        segment: { Ad: "Segment", ad: "segment", Bas: "Segmenti", Belirtme: "Segmenti", TamlayanB: "Segmentin", Tamlayan: "Segmentin", tamlayan: "segmentin", yonelme: "segmente", cogul: "segmentler", oneri: "SEGMENT" } };
    const rolCiz = (t, k) => {
        const kolonlar = (kol[t.ad] || []).map(r => r.ad), roller = t.roller || {}, adlar = veri.roller || [], enCok = veri.rol_en_cok || {};
        const he_ = t.hedef_ek || {}, hz_ = t.hazirlik || {};
        /* (formun açık olduğu rol; R: o rolün sözleri) */
        const fRol = ROL_SOZ[k.rolEkRol] ? k.rolEkRol : "hedef", R = ROL_SOZ[fRol];
        /* FORM AÇIKKEN o rol kolon aldıysa (listeden seçildi ya da kuralla oluşturuldu) form KAPANIR: rol artık «Yok» değil */
        if (k.hedefEkAcik && ((roller[fRol] || {}).kolonlar || []).length) { k.hedefEkAcik = false; k.hedefEkForm = null; k.hedefEkHata = ""; }
        const formKapat = () => { k.hedefEkAcik = false; k.hedefEkForm = null; k.hedefEkHata = ""; rolCiz(t, k); };
        /* HAZIRLIK ADIMIYLA üretilebilir mi: kaynak Dataiku veri seti (05 Sonraki Hazırlık Adımları orada vardır) */
        const adimla = !!he_.olur && !!hz_.kolon_olur;
        const imza = JSON.stringify([roller, kolonlar, adlar, !!k.rolMesgul, he_, !!k.hedefEkAcik, k.hedefEkForm || 0, k.hedefEkHata || "", fRol, adimla, (hz_.adimlar || []).length]);
        if (k.rolImza === imza) return;
        k.rolImza = imza;
        k.rolKutu.textContent = "";
        const kaydet = (kod, deger) => { k.rolMesgul = true; rolCiz(t, k); const g_ = {}; g_[kod] = deger; istek("roller_kaydet", { tablo: t.ad, roller: g_ }).then(() => { k.rolMesgul = false; k.rolImza = ""; ciz(); }); };
        adlar.forEach(a_ => {
            const kod = a_[0], r = roller[kod] || { kolonlar: [], yok: false };
            const alan_ = elYap("label", "kts-isk-alan kts-rol-alan kts-rol-" + kod);
            alan_.appendChild(elYap("span", "", a_[1] + " Kolonu"));
            const ic = elYap("div", "kts-isk-anahtar kts-rol-ic");
            const cipEkle = (metin, sinif, baslik, tikla) => {
                const c_ = elYap("span", "kts-isk-cip" + (sinif ? " " + sinif : ""), metin);
                const x_ = elYap("button", "kts-isk-cip-x", "×");
                x_.type = "button"; x_.title = baslik; x_.setAttribute("aria-label", baslik); x_.disabled = !!k.rolMesgul; x_.onclick = tikla;
                c_.appendChild(x_); ic.appendChild(c_);
            };
            r.kolonlar.forEach(c => cipEkle(c, "", c + " kolonunu çıkar", () => kaydet(kod, { kolonlar: r.kolonlar.filter(x => x !== c) })));
            /* SEÇİM KUTUSU: kolon seçilmemişse «Yok» SEÇİLİ durur (hedef başka tablodan alınıyorsa «Başka tablodan alınacak»);
               kolon varken «Kolon ekle». */
            const bos_ = !r.kolonlar.length;
            if (r.kolonlar.length < (enCok[kod] || 1)) {
                const sec = document.createElement("select");
                sec.className = "kts-rol-sec" + (bos_ ? " kts-rol-yok" : "");
                sec.setAttribute("aria-label", a_[1] + " kolonu");
                sec.disabled = !!k.rolMesgul || !kolonlar.length;
                const ilk = document.createElement("option"); ilk.value = ""; ilk.textContent = !bos_ ? "Kolon ekle" : kod === "hedef" && he_.tanim ? "Başka tablodan alınacak" : "Yok"; sec.appendChild(ilk);
                kolonlar.filter(c => r.kolonlar.indexOf(c) < 0).forEach(c => { const o_ = document.createElement("option"); o_.value = "k:" + c; o_.textContent = c; sec.appendChild(o_); });
                sec.title = bos_ ? "Bu tabloda " + a_[1].toLocaleLowerCase("tr") + " kolonu yok; varsa listeden seçin" : "Bir kolon daha ekler";
                sec.onchange = () => { if (sec.value) kaydet(kod, { kolonlar: r.kolonlar.concat([sec.value.slice(2)]) }); };
                ic.appendChild(sec);
            }
            /* KOLONU OLMAYAN ROL OLUŞTURULABİLİR (isteğe bağlı): kuralla (yeni kolon adımı) ya da başka tablodan alarak. */
            if (bos_ && adimla) {
                /* DÖRT ROLDE DE AYNI İKİ YOL (kaynak Dataiku veri seti): kolon bu tabloda yoksa
                     «Kuralla Oluştur»  : 05'e bu rol için bir «Yeni kolon» adımı açılır; adım kaydedilince kolon bu rol olarak seçilir
                     «Başka Tablodan Al»: aşağıdaki form (eşleşme kolonlarıyla left join); kolon 05'e adım olarak yazılır ve bu rol olur */
                const S_ = ROL_SOZ[kod] || ROL_SOZ.hedef, hs_ = hz_.sinir || {};
                const kolonDolu = (hz_.adimlar || []).filter(a => a.tur === "kolon").length >= (hs_.kolon || 10) || (hz_.adimlar || []).length >= (hs_.adim || 30);
                const kb_ = kucukDugme("Kuralla Oluştur", "kts-rol-olustur", () => { gor(t.ad).rolAdimIste = kod; k.ornekImza = null; ciz(); },
                    kolonDolu ? "Yeni kolon adımı sınırı doldu: önce bir adımı silin" : "Sonraki hazırlık adımlarına (" + bolumNo(t, 5) + ") bu kolonu üreten bir «Yeni kolon» adımı açar; adım kaydedilince kolon " + S_.ad + " olarak seçilir");
                kb_.disabled = !!k.rolMesgul || kolonDolu;
                ic.appendChild(kb_);
                if (!(kod === "hedef" && he_.tanim)) {
                    /* (form bu rol için AÇIKSA aynı düğme kapatır: yanlışlıkla açılan form geri kapanır) */
                    const acik_ = !!k.hedefEkAcik && fRol === kod;
                    const ab_ = kucukDugme("Başka Tablodan Al", "kts-rol-birlestir", () => {
                        if (acik_) { formKapat(); return; }
                        const s0 = (he_.secenekler || [])[0], k0 = s0 ? (s0.roller || {})[kod] || (kod === "hedef" ? s0.hedef : "") || "" : "";
                        k.hedefEkAcik = true; k.hedefEkHata = ""; k.rolEkRol = kod;
                        k.hedefEkForm = s0 ? { tablo: s0.ad, kolon: k0, ek: [], secili: s0.ortak.filter(c => c[1] !== k0).map(c => c[0] + "\u0001" + c[1]) } : { tablo: "", kolon: "", ek: [], secili: [] };
                        rolCiz(t, k);
                    }, acik_ ? "Açık olan formu kapatır; " + S_.ad + " «Yok» kalır" : S_.Belirtme + " sayfadaki başka bir tablodan, ortak kolonlarla eşleştirerek (left join) alır");
                    ab_.disabled = !!k.rolMesgul; ab_.setAttribute("aria-expanded", acik_ ? "true" : "false");
                    ic.appendChild(ab_);
                }
            } else if (bos_ && kod !== "kimlik") {
                /* SUNUCU TABLOSU / sade tablonun kendi sekmesi (hazırlık adımı yok): eski yol, «Adımlar» bölümünde formu açılır */
                ic.appendChild(kucukDugme(kod === "hedef" ? "Kuralla Oluştur" : "Oluştur", "kts-rol-olustur", () => rolAdimAc(t, kod, false), "«Adımlar» bölümünde bu kolonu üreten adımın formunu açar"));
                if (kod === "hedef") ic.appendChild(kucukDugme("Başka Tablodan Al", "kts-rol-birlestir", () => rolAdimAc(t, kod, true), "«Adımlar» bölümünde hedefi başka bir tablodan getiren birleştirme adımının formunu açar"));
            }
            alan_.appendChild(ic);
            k.rolKutu.appendChild(alan_);
        });
        /* HEDEF BAŞKA TABLODAN (fe_agent/kaynak_sayfa.hedef_ek*): form açıksa tablo, hedef kolonu ve ORTAK KOLONLAR (adı aynı olanlar;
           çiple alınır / çıkarılır) seçilir. «Bu Eşleşmeyle Al» hedefi HAZIRLIK ADIMI olarak alır (05'in sonuna «Başka tablodan kolon»
           adımı; alınan kolon hedef rolü olur): hedef tablonun kolonudur, 05'e eklenen sonraki adımlar ona bakabilir. ESKİ KAYIT (tanım: hedef sade
           veri seti yazılırken eklenir) varsa özeti ve «Kaldır» gösterilir. */
        const hk = k.hedefEkKutu;
        if (!hk) return;
        hk.textContent = "";
        /* (eski kayıt: hedefin sade veri seti yazılırken eklenen tanımı; başka bir rolün formu açıkken form görünür) */
        const eskiTanim = he_.tanim && !(k.hedefEkAcik && fRol !== "hedef") ? he_.tanim : null;
        hk.hidden = !(he_.olur && (eskiTanim || k.hedefEkAcik));
        if (hk.hidden) return;
        const hIste = (islem, ek) => { k.rolMesgul = true; k.hedefEkHata = ""; rolCiz(t, k); return istek(islem, Object.assign({ tablo: t.ad, sessiz: 1 }, ek || {})).then(j => {
            k.rolMesgul = false; k.rolImza = "";
            k.hedefEkHata = j && j.tamam ? "" : (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
            if (j && j.tamam) { k.hedefEkAcik = false; k.hedefEkForm = null; }
            ciz();
        }); };
        const satir = baslik => { const r_ = elYap("div", "kts-ozet-kaynak kts-hedef-ek"); r_.appendChild(elYap("b", "", baslik)); hk.appendChild(r_); return r_; };
        /* EŞLEŞME DENETİMİ (fe_agent/ozet_spark.esleme_olc; sayılar ve öneri sunucudan): ortak kolonların her birleşimi için öteki
           tabloda tekil mi (değilse left join satırları çoğaltır: iş durur) ve bu tablonun kaç satırı eşleşiyor. Kod en iyi
           birleşimi önerir; tekil kimlik seçimi eşleşmeye yetmiyorsa nedenini ve çözümünü yazar. */
        const ciftAd = esCiftAd, anh = esAnh;
        /* İKİ TABLO ADIYLA anılır («öteki tablo» denmez): bu tablo ve hedefin durduğu tablo */
        const buAd = kisaAd(t);
        const hDugme = (metin, sinif, basildi, ipucu) => { const b_ = elYap("button", "dg-toplu-btn " + sinif, metin); b_.type = "button"; b_.disabled = !!k.rolMesgul; b_.title = ipucu || ""; b_.onclick = basildi; return b_; };
        /* NE YAPILACAK: seçimin düz cümlesi (hangi tablodan, hangi kolonlarla, sonuç nereye yazılır) */
        /* (eski: daha önce kaydedilmiş tanım: hedef sade veri seti yazılırken eklenir. Formdan alınan hedef ise HAZIRLIK ADIMI olur) */
        const neYapilacak = (otekiAd, kolon, ciftler_, ad_, eski) => {
            const r_ = satir("Ne yapılacak");
            r_.classList.add("kts-hedef-ek-ozet");
            if (!otekiAd || !kolon || !ciftler_.length) { const c_ = elYap("span", "kts-cip gri", "Seçim tamamlanmadı"); c_.title = R.Tamlayan + " tablosu, " + R.ad + " kolonu ve en az bir eşleşme kolonu seçilince ne yapılacağı burada yazar"; r_.appendChild(c_); return; }
            r_.appendChild(elYap("span", "kts-hedef-ek-ozet-metin", buAd + " tablosunun her satırına, " + otekiAd + " tablosunda eşleşme kolonları (" + ciftler_.map(ciftAd).join(", ") + ") aynı olan satırın " + kolon
                + " değeri " + (ad_ && ad_ !== kolon ? ad_ + " adıyla " : "") + "yazılır. Karşılığı olmayan satırda " + R.ad + " boş kalır. "
                + (eski ? "Kolon sade veri seti (" + bolumNo(t, 12) + ") yazılırken eklenir; kaynak tablolar değişmez."
                        : "Kolon sonraki hazırlık adımlarına (" + bolumNo(t, 5) + ") adım olarak yazılır ve " + R.ad + " olarak seçilir; kaynak tablolar değişmez.")));
        };
        /* EŞLEŞME ÖLÇÜMÜ: ortak araç (eslemeArac): düğmeler, son ölçümün künyesi, iki tabloya göre gruplu sonuç tablosu ve kodun önerisi */
        const esCiz = eslemeArac(t, { kutu: hk, satir: satir, mesgul: () => !!k.rolMesgul, hata: m => { k.hedefEkHata = m; k.rolImza = ""; }, sonra: () => { k.rolImza = ""; ciz(); },
            soz: fRol === "hedef" ? ES_SOZ_HEDEF : { tablo: R.TamlayanB + " Tablosu", tablosu: R.tamlayan + " tablosu", Tablosu: R.Tamlayan + " tablosu", yazilir: R.ad + " bu satırlara yazılır", bos: R.ad + " boş kalır", hicbir: "o " + R.cogul + " hiçbir satıra yazılmaz" } }).ciz;
        /* BAŞLIK: ne işe yaradığı tek cümleyle */
        { const ab_ = elYap("div", "kts-alt-bas kts-hedef-ek-bas");
          ab_.append(elYap("b", "", R.Bas + " Başka Tablodan Alma"), elYap("span", "kts-bolum-yay", ""));
          /* (form: başlığın SAĞINDA «Kapat»; en alttaki «Vazgeç» ile aynı iş, ama uzun ölçüm tablosunun üstünde, hep görünür) */
          if (!eskiTanim) ab_.appendChild(hDugme("Kapat", "kts-hedef-ek-kapat", formKapat, "Formu kapatır; " + R.ad + " «Yok» kalır"));
          hk.appendChild(ab_); }
        if (eskiTanim) {
            const tn = eskiTanim, r_ = satir("Hedefin tablosu");
            r_.classList.add("kts-hedef-ek-tanim");
            r_.append(elYap("span", "kts-cip mavi kts-hedef-ek-kaynak", tn.gorunen + " tablosunun " + tn.kolon + " kolonu"),
                      elYap("span", "kts-cip gri kts-hedef-ek-esleme", "Eşleşme: " + tn.anahtar.map(ciftAd).join(", ")));
            if (tn.ad && tn.ad !== tn.kolon) { const c_ = elYap("span", "kts-cip gri kts-hedef-ek-ad-cip", "Bu tablodaki adı: " + tn.ad); c_.title = "Kolon bu tabloya (sade veri setine) bu adla yazılır"; r_.appendChild(c_); }
            if (he_.neden) { const c_ = elYap("span", "kts-cip sari kts-hedef-ek-gecersiz", he_.neden); c_.title = "Tanım bu haliyle uygulanamaz; kaldırıp yeniden tanımlayın ya da nedeni giderin"; r_.appendChild(c_); }
            r_.appendChild(hDugme("Kaldır", "kts-hedef-ek-sil", () => hIste("hedef_ek_sil", {}), "Tanımı siler; hedef yeniden «Yok» olur"));
            neYapilacak(tn.gorunen, tn.kolon, tn.anahtar, tn.ad, true);
            esCiz(tn.tablo, tn.gorunen, tn.anahtar, tn.anahtar, true, tn.anahtar);
        } else {
            const sc_ = he_.secenekler || [], f = k.hedefEkForm || { tablo: "", kolon: "", ek: [], secili: [] };
            f.ek = f.ek || []; f.secili = f.secili || [];
            const secili = sc_.find(x => x.ad === f.tablo);
            /* EŞLEŞME ADAYLARI: adı aynı olan ortak kolonlar + kullanıcının eklediği FARKLI ADLI çiftler (hedef kolonunun kendisi olamaz) */
            const adaylar = secili ? secili.ortak.concat(f.ek.filter(e => !secili.ortak.some(c => anh(c) === anh(e)))).filter(c => c[1] !== f.kolon) : [];
            const seciliCift = adaylar.filter(c => f.secili.indexOf(anh(c)) >= 0);
            const kur = () => { k.hedefEkForm = f; rolCiz(t, k); };
            /* (seçilen tablodaki AYNI ROLÜN kolonu hazır gelir: orada o rol seçiliyse) */
            const rolKolonu = y => (y.roller || {})[fRol] || (fRol === "hedef" ? y.hedef : "") || "";
            const yeniForm = y => (y ? { tablo: y.ad, kolon: rolKolonu(y), ad: "", ek: [], secili: y.ortak.filter(c => c[1] !== rolKolonu(y)).map(anh) } : { tablo: "", kolon: "", ad: "", ek: [], secili: [] });
            /* HEDEFİN BU TABLODAKİ ADI: boş bırakılırsa o tablodaki adıyla gelir; değiştirilebilir (harfle başlar; harf, rakam, alt çizgi;
               en çok 30 karakter; bu tabloda olmayan bir ad) */
            const adSon = String(f.ad || "").trim() || f.kolon;
            const adHata = !f.kolon ? "" : !/^[A-Za-z][A-Za-z0-9_]{0,29}$/.test(adSon) ? "Ad geçersiz" : (kol[t.ad] || []).some(r => String(r.ad).toLowerCase() === adSon.toLowerCase()) ? "Bu ad tabloda var" : "";
            const r1 = satir(R.satir || R.Tamlayan + " tablosu");                 /* (satır başlığı tek satıra sığar) */
            r1.classList.add("kts-hedef-ek-form");
            const sec = (secenekler, deger, bos, etiket, sinif, degisti) => {
                const s_ = document.createElement("select"); s_.className = "kts-filtre-kolon " + sinif; s_.setAttribute("aria-label", etiket); s_.disabled = !!k.rolMesgul;
                const o0 = document.createElement("option"); o0.value = ""; o0.textContent = bos; s_.appendChild(o0);
                secenekler.forEach(x => { const o_ = document.createElement("option"); o_.value = x[0]; o_.textContent = x[1]; s_.appendChild(o_); });
                s_.value = deger || ""; s_.onchange = () => degisti(s_.value); return s_;
            };
            if (!sc_.length) { const c_ = elYap("span", "kts-cip sari kts-hedef-ek-yok", "Sayfada başka tablo yok"); c_.title = R.Tamlayan + " olduğu tabloyu önce sayfaya ekleyin («Kaynak Tablo Ara»)"; r1.appendChild(c_); }
            else {
                /* HER SATIR «etiket | içerik»: tablo, o tablodaki kolon, bu tablodaki adı (cümle içine gömülü seçim kutusu yok) */
                r1.appendChild(sec(sc_.map(x => [x.ad, x.gorunen]), f.tablo, "Tablo seçin", R.Tamlayan + " alınacağı tablo", "kts-hedef-ek-tablo", v => { k.hedefEkForm = yeniForm(sc_.find(x => x.ad === v)); rolCiz(t, k); }));
                if (secili) {
                    const rk = satir(R.Ad + " kolonu");
                    rk.classList.add("kts-hedef-ek-kolon-satir");
                    rk.appendChild(sec(secili.kolonlar.map(c => [c, c]), f.kolon, R.Ad + " kolonunu seçin", R.Tamlayan + " tablosundaki " + R.ad + " kolonu", "kts-hedef-ek-kolon", v => { f.kolon = v; f.ad = ""; kur(); }));
                }
                if (secili) {
                    const ai_ = document.createElement("input");
                    ai_.type = "text"; ai_.className = "kts-hedef-ek-ad"; ai_.value = f.ad || ""; ai_.placeholder = f.kolon || "Kolon adı"; ai_.maxLength = 30; ai_.disabled = !!k.rolMesgul || !f.kolon;
                    ai_.setAttribute("aria-label", R.Ad + " kolonunun bu tablodaki adı");
                    ai_.title = R.Ad + " kolonu bu tabloya bu adla yazılır. Boş bırakırsanız o tablodaki adıyla (" + (f.kolon || "kolon seçilince") + ") gelir";
                    const adYaz = () => { const v_ = ai_.value.trim(); if (v_ !== (f.ad || "")) { f.ad = v_; kur(); } };
                    ai_.onchange = adYaz; ai_.onblur = adYaz;
                    const r1b = satir("Bu tablodaki adı");
                    r1b.classList.add("kts-hedef-ek-ad-satir");
                    r1b.appendChild(ai_);
                    if (adHata) { const c_ = elYap("span", "kts-cip sari kts-hedef-ek-ad-uyari", adHata); c_.title = "Harfle başlamalı; yalnız harf, rakam ve alt çizgi; en çok 30 karakter; bu tablodaki bir kolonun adı olamaz"; r1b.appendChild(c_); }
                }
                if (secili) {
                    /* EŞLEŞME KOLONLARI: satırlar hangi kolonlarla eşleşsin. Adı iki tabloda aynı olan kolonlar kendiliğinden listelenir;
                       İŞARETLİ olanlar kullanılır (çipe basınca alınır / çıkarılır). */
                    const r2 = satir("Eşleşme kolonları");
                    r2.classList.add("kts-hedef-ek-ortak");
                    r2.firstChild.title = "Satırlar işaretli kolonlarla eşleştirilir. Adı iki tabloda aynı olan kolonlar kendiliğinden listelenir";
                    if (!adaylar.length) { const c_ = elYap("span", "kts-cip sari kts-hedef-ek-ortak-yok", "Adı aynı olan kolon yok"); c_.title = "İki tabloda adı aynı olan kolon yok. Aşağıdan adı farklı kolonları eşleşme olarak ekleyin"; r2.appendChild(c_); }
                    else {
                        const gr_ = elYap("div", "gl-cipler kts-hedef-ek-cipler"); gr_.setAttribute("role", "group"); gr_.setAttribute("aria-label", "Eşleşme kolonları");
                        adaylar.forEach(c => {
                            const var_ = f.secili.indexOf(anh(c)) >= 0;
                            const b_ = elYap("button", "gl-cip gl-cip-tik kts-hedef-ek-anahtar" + (var_ ? " secili" : ""), ciftAd(c));
                            b_.type = "button"; b_.disabled = !!k.rolMesgul; b_.setAttribute("aria-pressed", var_ ? "true" : "false");
                            b_.title = (c[0] === c[1] ? "İki tabloda adı aynı olan kolon. " : "Sizin eklediğiniz eşleşme: bu tablonun " + c[0] + " kolonu, " + secili.gorunen + " tablosunun " + c[1] + " kolonu. ")
                                + (var_ ? "Satırlar bu kolonla eşleştirilir. Tıklayın: çıkar" : "Eşleşmede kullanılmıyor. Tıklayın: ekle");
                            b_.onclick = () => { f.secili = var_ ? f.secili.filter(a => a !== anh(c)) : f.secili.concat([anh(c)]); kur(); };
                            gr_.appendChild(b_);
                        });
                        r2.appendChild(gr_);
                    }
                    /* ADI FARKLI KOLON: aynı bilgiyi taşıyan ama iki tabloda adı farklı olan kolonlar çift olarak eklenir (çip olur) */
                    const r2b = satir("Adı farklı kolon");
                    r2b.classList.add("kts-hedef-ek-farkli");
                    r2b.firstChild.title = "Aynı bilgiyi taşıyan ama iki tabloda adı farklı olan kolonlar: ikisini seçip «Çift Ekle» ile eşleşme kolonlarına ekleyin";
                    const yeni_ = [f.yeniSol || "", f.yeniSag || ""];
                    const ekle_ = hDugme("Çift Ekle", "kts-hedef-ek-cift-ekle", () => { f.ek.push(yeni_.slice()); f.secili.push(anh(yeni_)); f.yeniSol = ""; f.yeniSag = ""; kur(); },
                                         "Seçtiğiniz iki kolonu eşleşme kolonlarına çift olarak ekler (işaretli gelir)");
                    ekle_.disabled = !!k.rolMesgul || !yeni_[0] || !yeni_[1] || adaylar.some(c => anh(c) === anh(yeni_));
                    r2b.append(sec(kolonlar.map(c => [c, c]), yeni_[0], buAd + " tablosunun kolonu", "Eşleşecek kolon (bu tablo)", "kts-hedef-ek-sol", v => { f.yeniSol = v; kur(); }), elYap("span", "kts-turet-ara", "="),
                               sec(secili.kolonlar.filter(c => c !== f.kolon).map(c => [c, c]), yeni_[1], secili.gorunen + " tablosunun kolonu", "Eşleşecek kolon (" + R.tamlayan + " tablosu)", "kts-hedef-ek-sag", v => { f.yeniSag = v; kur(); }), ekle_);
                }
            }
            neYapilacak(secili ? secili.gorunen : "", f.kolon, seciliCift, adSon);
            if (secili) esCiz(f.tablo, secili.gorunen, seciliCift, adaylar, adaylar.length > 0, f.ek);
            /* KARAR (en sonda: seç, ölç, karar ver) */
            const r3 = satir("Karar");
            r3.classList.add("kts-hedef-ek-dugme");
            const tam = !!secili && !!f.kolon && seciliCift.length > 0 && !adHata;
            const al_ = hDugme("Bu Eşleşmeyle Al", "kts-hedef-ek-al", () => hIste("hedef_ek_kaydet", { rol: fRol, hedef_ek: Object.assign({ tablo: f.tablo, kolon: f.kolon, anahtar: seciliCift }, adSon !== f.kolon ? { ad: adSon } : {}) }),
                               tam ? R.Belirtme + " alan adımı sonraki hazırlık adımlarına (" + bolumNo(t, 5) + ") yazar ve alınan kolonu " + R.ad + " olarak seçer; oraya eklediğiniz adımlar " + R.yonelme + " bakabilir"
                                   : adHata ? R.Ad + " kolonunun bu tablodaki adını düzeltin" : R.Tamlayan + " tablosunu, " + R.ad + " kolonunu ve en az bir eşleşme kolonunu seçin");
            al_.disabled = !!k.rolMesgul || !tam;
            r3.append(al_, hDugme("Vazgeç", "kts-hedef-ek-vazgec", formKapat, "Formu kapatır; " + R.ad + " «Yok» kalır"));
        }
        /* SUNUCUNUN REDDİ: ayrı bir kutu değil; son satırda (formda «Karar», tanımda «Hedefin tablosu») kırmızı çip, nedeniyle */
        if (k.hedefEkHata) {
            const c_ = elYap("span", "kts-cip kirmizi kts-hedef-ek-hata", "Yapılamadı: " + k.hedefEkHata);
            c_.title = k.hedefEkHata;
            (hk.querySelector(".kts-hedef-ek-dugme") || hk.querySelector(".kts-hedef-ek-tanim") || hk).appendChild(c_);
        }
    };
    const tacikCiz = (t, k) => {
        const metin = t.tablo_aciklama || "", onay = !!t.tablo_onay, notlar = t.tablo_notlar || [], mesgul = !!k.tacikMesgul;
        const imza = JSON.stringify([metin, onay, notlar, mesgul]);
        if (k.tacikImza === imza) return;
        k.tacikImza = imza;
        k.tacikDurum.className = "kts-cip kts-tacik-durum " + (!metin ? "gri" : onay ? "yesil" : "sari");
        k.tacikDurum.textContent = !metin ? "Açıklama yok" : onay ? "Onaylı" : "Onay bekliyor";
        k.tacikMetin.className = "kts-tacik-metin" + (!metin ? " bos" : onay ? " onayli" : "");
        k.tacikMetin.textContent = metin || "Henüz açıklama yok. Aşağıya tablonun ne tuttuğunu ya da burada ne yapıldığını yazıp «Dil Modeli Yazsın»a basın.";
        k.tacikNotlar.textContent = "";
        k.tacikNotlar.hidden = !notlar.length;
        if (notlar.length) {
            k.tacikNotlar.appendChild(elYap("span", "", "Dil modeline yazdıklarınız: " + notlar.map((n_, i_) => (i_ + 1) + ") " + n_).join("  ")));
            if (!onay) {
                const ns = elYap("button", "dg-toplu-btn kts-tacik-not-sil", "Yazdıklarımı Sil");
                ns.type = "button";
                ns.title = "Dil modeline yazdıklarınız silinir; açıklama olduğu gibi kalır";
                ns.onclick = () => { ns.disabled = true; istek("tablo_not_sil", { tablo: t.ad }); };
                k.tacikNotlar.appendChild(ns);
            }
        }
        k.tacikGiris.hidden = onay;
        k.tacikGiris.disabled = mesgul;
        k.tacikYazBtn.hidden = onay;
        k.tacikYazBtn.disabled = mesgul;
        k.tacikYazBtn.textContent = mesgul ? "Dil Modeli Yazıyor" : metin ? "Yeniden Yazdır" : "Dil Modeli Yazsın";
        k.tacikYazBtn.title = "Dil modeli, yazdıklarınıza ve kolonlara bakarak tablo açıklamasını yazar";
        k.tacikOnayBtn.textContent = onay ? "Onayı Kaldır" : "Onayla";
        k.tacikOnayBtn.disabled = !metin || mesgul;
        k.tacikOnayBtn.title = !metin ? "Önce dil modeline açıklamayı yazdırın" : onay ? "Onay kalkar; açıklama yeniden güncellenebilir" : "Açıklama kesinleşir ve kalıcı saklanır; dil modeli artık değiştirmez";
    };
    const ciz = () => {
        if (!veri) return;
        const adlar = veri.tablolar.map(t => t.ad);
        Object.keys(kartlar).forEach(ad => { if (adlar.indexOf(ad) < 0) {
            kartlar[ad].kok.remove(); delete kartlar[ad]; delete kol[ad]; delete gorunum[ad]; delete onz[ad]; delete kolIstenen[ad];
            if (sekmeDugme[ad]) { sekmeDugme[ad].remove(); delete sekmeDugme[ad]; }
            if (grupEl[ad]) { grupEl[ad].kap.remove(); delete grupEl[ad]; }
        } });
        if (bekleyenSecim && adlar.indexOf(bekleyenSecim) >= 0) { secili = bekleyenSecim; bekleyenSecim = ""; }
        if (secili !== BIR && adlar.indexOf(secili) < 0) secili = adlar.length ? adlar[0] : "";
        if (secili === BIR && !adlar.length) secili = "";
        veri.tablolar.forEach(t => {
            let k = kartlar[t.ad];
            if (!k) {
                k = kartlar[t.ad] = { kok: elYap("section", "kts-tablo"), bas: elYap("div", "kts-tablo-bas"), onz: elYap("div", "kts-bolum kts-onz"),
                                      ozet: elYap("div", "kts-bolum kts-ozet"), yorumKutu: elYap("div", "kts-yorum"), tacik: elYap("div", "kts-bolum kts-tacik"),
                                      acikBas: elYap("div", "kts-bolum kts-acik"), acikGovde: elYap("div", "kts-acik-govde") };
                k.kok.setAttribute("role", "tabpanel");
                k.ad = elYap("b", "kts-tablo-ad", gorunenAd(t));
                k.bilgi = elYap("span", "kts-tablo-bilgi", "");
                const cikar = elYap("button", "dg-toplu-btn kts-cikar", "Tabloyu Çıkar");
                cikar.type = "button";
                cikar.onclick = () => istek("tablo_cikar", { tablo: t.ad });
                /* DURUM ÇİPLERİ: tablonun durumu tek bakışta (sayılar sunucudan). Yeşil = tamam, sarı = sizden iş bekliyor,
                   mavi = bilgi, gri = yok. */
                k.cipler = elYap("div", "kts-tablo-cipler");
                /* ÇALIŞMA VERİSİ: sonraki adımlar (baz tablo, metin konuları) bu tabloyu NEREDEN okur: tablonun tamamından ya da
                   örneklem veri setinden. Çiple seçilir, hemen kaydedilir; örneklem ilk kez oluşunca kendiliğinden «Örneklem» olur. */
                /* (Başlık kartında «Çalışma verisi» seçimi ve bloklara geçiş düğmeleri YOK: sonraki adımlar her zaman tablonun
                   tamamını okur; bloklar zaten yukarıdan aşağı sıralıdır.) */
                k.bas.append(elYap("span", "kts-tablo-ust", "TABLO"), k.ad, k.bilgi, cikar, k.cipler);
                /* TABLO AÇIKLAMASI: açıklamayı DİL MODELİ yazar. Kullanıcı kutuya tablonun ne tuttuğunu, burada ne
                   yapıldığını ya da açıklamadan ne istediğini («daha geniş yaz», «şunu çıkar») yazar; yazdıkları açıklama
                   olmaz, dil modeline giden not olarak birikir. Beğenince ONAYLAR: onaylı metin kesin açıklamadır, kalıcı
                   saklanır (aynı tablo başka bir çalışmada eklenince gelir). Güncellemek için onay kaldırılır. */
                const tb_ = bolumBas(bolumNo(t, 7), "Tablo Açıklaması");
                tb_.append(elYap("span", "kts-ozet-bilgi", "Açıklamayı dil modeli yazar. Tablonun ne tuttuğunu ya da burada ne yapıldığını aşağıya yazın; beğenmezseniz ne değişsin yazıp yeniden yazdırın (ör. daha geniş yaz). "
                    + "Onayladığınız açıklama kesin açıklama olur ve kalıcı saklanır; sonradan onayı kaldırıp güncelleyebilirsiniz."));
                k.tacikDurum = elYap("span", "kts-cip kts-tacik-durum", "");
                tb_.appendChild(k.tacikDurum);
                k.tacikMetin = elYap("div", "kts-tacik-metin", "");
                k.tacikNotlar = elYap("div", "kts-notlar kts-tacik-notlar");
                k.tacikGiris = document.createElement("textarea");
                k.tacikGiris.className = "kts-acik-giris kts-tacik-giris"; k.tacikGiris.rows = 5; k.tacikGiris.maxLength = 4000;
                k.tacikGiris.placeholder = "Dil modeline yazın. Ör. her satır bir işlem; müşteri numarası ve işlem tarihi var. Ya da: daha geniş yaz, şunu ekle, şunu çıkar";
                k.tacikGiris.setAttribute("aria-label", gorunenAd(t) + " tablosu için dil modeline yazılacak not");
                k.tacikYazBtn = elYap("button", "secim-onay kts-tacik-yaz", "Dil Modeli Yazsın");
                k.tacikYazBtn.type = "button";
                const tacikGuncel = () => (veri.tablolar.find(x => x.ad === t.ad) || t);
                const tacikYaz = () => {
                    if (k.tacikMesgul) return;
                    const not_ = k.tacikGiris.value.replace(/\s+/g, " ").trim();
                    k.tacikMesgul = true; tacikCiz(tacikGuncel(), k);
                    istek("tablo_yaz", { tablo: t.ad, not: not_ }).then(j => {
                        k.tacikMesgul = false;
                        const t_ = tacikGuncel();
                        /* yazılan not sunucuda saklandıysa kutu boşalır (dil modeli yazamasa da not durur) */
                        if (!not_ || (j && j.tamam) || ((t_.tablo_notlar || []).slice(-1)[0] === not_)) k.tacikGiris.value = "";
                        tacikCiz(t_, k);
                    });
                };
                k.tacikYazBtn.onclick = tacikYaz;
                k.tacikGiris.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); tacikYaz(); } });
                k.tacikOnayBtn = elYap("button", "dg-toplu-btn kts-tacik-onay", "Onayla");
                k.tacikOnayBtn.type = "button";
                k.tacikOnayBtn.onclick = () => { k.tacikOnayBtn.disabled = true; istek("tablo_onayla", { tablo: t.ad, onay: !tacikGuncel().tablo_onay }).then(() => { k.tacikImza = ""; tacikCiz(tacikGuncel(), k); }); };
                const td_ = elYap("div", "kts-isk-dugme kts-tacik-dugme");
                td_.append(k.tacikYazBtn, k.tacikOnayBtn);
                k.hafizaNot = elYap("div", "gl-olcum-uyari ornek kts-hafiza-not");
                k.hafizaNot.hidden = true;
                k.tacik.append(tb_, k.tacikMetin, k.tacikNotlar, k.tacikGiris, td_, k.hafizaNot);
                /* 00 KONFİGÜRASYON: tablonun hangi kolonlarıyla çalışılacağı (hepsi / yalnız seçilenler kalsın / seçilenler
                   çıkarılsın) ve dönem, segment, tekil kimlik, hedef kolonları (her birinde birden çok kolon seçilebilir). */
                k.konf = elYap("div", "kts-bolum kts-konf");
                k.duzenli = !!(t.sade || {}).olur;       /* düzenleme bloğu var mı (sade tablonun kendisinde ve sunucu tablosunda yok) */
                const kb_ = istegeBagli(bolumBas(bolumNo(t, 2), "Çalışılacak Kolonlar"), "Bu bölüme dokunmayabilirsiniz: hiçbir kolon çıkarılmazsa tablonun bütün kolonlarıyla çalışılır");
                kb_.appendChild(elYap("span", "kts-ozet-bilgi", "Bu tablonun hangi kolonlarıyla çalışılacağını seçin; kolon özeti ve sonraki adımlar yalnız bu kolonları okur."));
                k.secimKutu = elYap("div", "kts-konf-secim");
                k.rolKutu = elYap("div", "kts-isk-form kts-rol-form");
                k.konf.append(kb_, k.secimKutu);
                /* SIRA HEP YUKARIDAN AŞAĞI; ilk adım en üstte, son adım en altta; her bölüm yalnız ÜSTÜNDEKİLERE dayanır (blokYap):
                     1 · YAPILANDIRMA: 1.1 ilk satırlar; 1.2 çalışılacak kolonlar; 1.3 hazırlık adımları (yeni kolonlar ve filtreler,
                                        kullanıcının sırasıyla); 1.4 tekil kimlik / hedef / dönem / segment (adımların ürettiği son kolon
                                        listesinden); 1.5 sonraki hazırlık adımları (1.3'ün devamı: rol seçiminden sonra; 1.4'te
                                        oluşturulan / alınan kolon buraya yazılır)
                     2 · GENEL BAKIŞ : 2.1 kolon özeti (YALNIZ 1.2'deki kolonlar ve 1.3 ile 1.5'in bıraktığı satırlar; hızlı taraması
                                        1.4'teki dönem ve segmente göre yayılır); dil modelinin yorumu
                     3 · TANIMLAR    : 3.1 tablo açıklaması, 3.2 kolon açıklamaları (dil modeli özete ve yoruma bakarak yazar)
                     4 · DÜZENLEME   : 4.1 kimlik içi profil, 4.2 dil modelinin düzenleme önerisi, 4.3 kimlik başına özetleme, 4.4 sade veri seti
                     5 · ÖRNEKLEM    : 5.1 strateji, 5.2 veri seti, 5.3 örneklemin kolon özeti (örneklem oluşunca)
                   NUMARA «blok.sıra»dır (bolumNo): bölüm BULUNDUĞU bloğa göre numaralanır. Düzenleme bloğu olmayan sekmede (sade tablonun
                   kendisi) örneklem 04'tür (4.1 - 4.3); sunucu tablosunda hazırlık adımları yoktur (roller 1.3). */
                k.rolBolum = elYap("div", "kts-bolum kts-rol-bolum");
                const rb_ = bolumBas(bolumNo(t, 4), "Tekil Kimlik, Hedef, Dönem ve Segment");
                rb_.appendChild(elYap("span", "kts-ozet-bilgi", "Tabloda varsa kolonunu seçin; yoksa «Yok» kalır."));
                k.hedefEkKutu = elYap("div", "kts-hedef-ek-kutu"); k.hedefEkKutu.hidden = true;
                k.rolBolum.append(rb_, k.rolKutu, k.hedefEkKutu);
                /* BLOK: sekme yukarıdan aşağı üç renkli bloktur; her blok kendi renginde bir çerçevedir ve bölüm kartları İÇİNDEDİR
                   (başlıkta sıra numarası, ad ve tek satır ne yapıldığı). Bölüm numaraları bloğun rengini taşır. */
                const blokYap = (kod, no, baslik, aciklama, bolumler) => {
                    const b_ = elYap("section", "kts-blok kts-blok-" + kod), bs_ = elYap("div", "kts-blok-bas"), gv_ = elYap("div", "kts-blok-govde");
                    b_.id = "kts-blok-" + kod + "-" + String(t.ad).replace(/[^A-Za-z0-9_]/g, "_");
                    b_.setAttribute("aria-label", baslik);
                    const ad_ = elYap("b", "kts-blok-ad", baslik);
                    ad_.setAttribute("role", "heading"); ad_.setAttribute("aria-level", "3");
                    bs_.append(elYap("span", "kts-blok-no", no), ad_, elYap("span", "kts-blok-acik", aciklama));
                    bolumler.forEach(x => gv_.appendChild(x));
                    b_.append(bs_, gv_);
                    b_.blokNo = no;
                    return b_;
                };
                k.hazirBolum = elYap("div", "kts-bolum kts-hazir-bolum kts-hazir-once-bolum");                /* (rol seçiminden ÖNCEKİ hazırlık adımları: 03) */
                k.hazirSonraBolum = elYap("div", "kts-bolum kts-hazir-bolum kts-hazir-sonra-bolum");        /* (rol seçiminden SONRAKİ hazırlık adımları: 05) */
                k.stratejiBolum = elYap("div", "kts-bolum kts-strateji-bolum");
                k.ornekBolum = elYap("div", "kts-bolum kts-ornek-bolum");
                k.ornekOzet = elYap("div", "kts-bolum kts-ornek-ozet");
                k.oneriBolum = elYap("div", "kts-bolum kts-duzen-oneri");
                k.ozetlemeBolum = elYap("div", "kts-bolum kts-ozetleme-bolum");
                k.profilBolum = elYap("div", "kts-bolum kts-profil-bolum");
                k.sadeBolum = elYap("div", "kts-bolum kts-sade-bolum");
                k.d = { ozet: k.ornekOzet, ozetNo: bolumNo(t, 15), ozetBaslik: "Örneklemin Kolon Özeti" };
                k.ornekOzet.hidden = true;
                /* YAPILANDIRMA EN BAŞTA: ilk satırlar görülür, sonra hangi KOLONLAR ve hangi SATIRLARLA çalışılacağı ve roller söylenir.
                   Kolon özeti dahil sonraki her adım yalnız bu kolonları ve bu satırları okur (gereksiz veri hesaplanmaz).
                   Ön filtre sunucu tablosunda yoktur (örneklem alanıyla gelir): bölümü boş kalır ve gizlenir. */
                k.blokYapi = blokYap("yapi", "1", "Yapılandırma", "Tablonun ilk satırları; çalışılacak kolonlar, hazırlık adımları ve kimlik / hedef / dönem / segment. Sonraki her adım yalnız bunlarla çalışır.", [k.onz, k.konf, k.hazirBolum, k.rolBolum, k.hazirSonraBolum]);
                k.blokGenel = blokYap("genel", "2", "Genel Bakış", "Kolon özeti ve dil modelinin yorumu.", [k.ozet, k.yorumKutu]);
                k.blokTanim = blokYap("tanim", "3", "Tanımlar", "Tablonun ve kolonların açıklamaları.", [k.tacik, k.acikBas]);
                k.blokDuzen = k.duzenli ? blokYap("duzen", "4", "Düzenleme", "Kaynak tablodan sade veri seti. Kimlik içi profil neyin gerektiğini ölçer, dil modeli önerir, siz uygular ya da değiştirirsiniz; sonraki adımlar sade tabloyla yürür.", [k.profilBolum, k.oneriBolum, k.ozetlemeBolum, k.sadeBolum]) : null;
                k.blokOrnek = blokYap("ornek", k.duzenli ? "5" : "4", "Örneklem", "Bu tablonun örneklemi: strateji, veri seti ve özeti.", [k.stratejiBolum, k.ornekBolum, k.ornekOzet]);
                const bloklar_ = [k.blokYapi, k.blokGenel, k.blokTanim, k.blokDuzen, k.blokOrnek].filter(Boolean);
                /* ONAY ÇUBUĞU: son blok dışında her bloğun SONUNDA, ortada «Onayla» (blokOnayCiz) */
                k.blokSira = [["yapi", k.blokYapi], ["genel", k.blokGenel], ["tanim", k.blokTanim]].concat(k.blokDuzen ? [["duzen", k.blokDuzen]] : [], [["ornek", k.blokOrnek]]);
                k.onayBar = {};
                k.blokSira.slice(0, -1).forEach(x => { const c_ = elYap("div", "kts-blok-onay"); c_.hidden = true; x[1].appendChild(c_); k.onayBar[x[0]] = c_; });
                /* SONRAKİ ADIMLAR: sade tablo oluşunca kaynak tablo KENARA alınır (sekmesi durur; birleştirme ve baz tabloya önerilmez) */
                k.kenar = elYap("div", "kts-ozet-kaynak kts-kenar");
                k.bas.appendChild(k.kenar);
                k.asama = elYap("div", "kts-ozet-kaynak kts-asama"); k.asama.hidden = true;       /* (AŞAMALAR: blokların durumu; blokOnayCiz doldurur) */
                k.bas.appendChild(k.asama);
                k.kok.append.apply(k.kok, [k.bas].concat(bloklar_));
                liste.appendChild(k.kok);
                sekmeBar.insertBefore(sekmeYap(t.ad, "", t.ad), akisKap);
            }
            /* BOYUT: «N satır × K kolon». Satır sayısı tablonun TAMAMINDAN hesaplanan kolon özetinden gelir; özet henüz
               yoksa (ya da yalnız ilk satırlardan hesaplanmış eski özetse) satır sayısı yazılmaz, durumu yazar. */
            const tamOzet = t.ozet && t.ozet.tam;
            k.bilgi.textContent = (tamOzet ? ftBinlik(t.ozet.satir) + " satır" + (t.ozet.filtre_metin ? " (ön filtreyle)" : "") + " × " : "") + ftBinlik(t.kolon) + " kolon"
                + (tamOzet ? "" : t.ozet_is && t.ozet_is.durum === "calisiyor" ? " · satır sayısı hesaplanıyor" : " · satır sayısı henüz hesaplanmadı") + (t.yer ? " · " + t.yer : "");
            k.bilgi.title = tamOzet ? (t.ozet.filtre_metin ? "Ön filtreyi sağlayan satır sayısı (" + t.ozet.filtre_metin + ")" : "Satır sayısı tablonun tamamından hesaplandı") : "Satır sayısı kolon özeti hesaplanınca yazılır";
            { /* kenar satırı: bu tablo sade tabloysa kaynağı; kaynak tabloysa kenarda mı (düğmeyle değişir) */
                const sk_ = t.sade_kaynak, sv_ = (t.sade || {}).son, kImza = JSON.stringify([sk_ || 0, !!t.kenarda, sv_ ? sv_.ad : ""]);
                if (k.kenarImza !== kImza) {
                    k.kenarImza = kImza;
                    k.kenar.textContent = "";
                    k.kenar.hidden = !sk_ && !sv_ && !t.kenarda;
                    if (sk_) {
                        k.kenar.append(elYap("b", "", "Sade tablo"), elYap("span", "kts-cip mavi kts-kenar-kaynak", "Kaynağı: " + sk_.tablo));
                        if (sk_.filtre_metin) { const c_ = elYap("span", "kts-cip gri", "Ön filtre: " + sk_.filtre_metin); c_.title = sk_.filtre_metin; k.kenar.appendChild(c_); }
                        if ((sk_.turet || []).length) k.kenar.appendChild(elYap("span", "kts-cip gri", "Türetilen: " + sk_.turet.join(", ")));
                        if ((sk_.ozet_kimlik || []).length) k.kenar.appendChild(elYap("span", "kts-cip gri kts-kenar-ozet", "Her satırı bir " + sk_.ozet_kimlik.join(" + ")));
                    } else {
                        k.kenar.appendChild(elYap("b", "", "Sonraki adımlar"));
                        const c_ = elYap("span", "kts-cip " + (t.kenarda ? "gri" : "yesil") + " kts-kenar-durum", t.kenarda ? "Kenarda" + (sv_ ? ": yerine " + sv_.ad + " kullanılıyor" : "") : "Bu tablo kullanılıyor");
                        c_.title = t.kenarda ? "Bu tablo birleştirme ve baz tablo adımlarına önerilmez; sekmesi ve tanımları durur" : "Bu tablo birleştirme ve baz tablo adımlarında kullanılabilir";
                        const b_ = elYap("button", "dg-toplu-btn kts-kenar-btn", t.kenarda ? "Geri Getir" : "Kenara Al");
                        b_.type = "button";
                        b_.onclick = () => { b_.disabled = true; istek("kenara_al", { tablo: t.ad, kenarda: t.kenarda ? 0 : 1 }); };
                        k.kenar.append(c_, b_);
                    }
                }
            }
            tacikCiz(t, k);
            secimCiz(t, k);
            rolCiz(t, k);
            const cipImza = [t.kolon, t.aciklamali, t.onayli, t.sozluk_gorunen, t.ozet ? t.ozet.satir : -1, t.ozet ? !!t.ozet.tam : 0, t.tablo_aciklama ? (t.tablo_onay ? 2 : 1) : 0, t.ozet && t.ozet.kismi ? 1 : 0].join("|");
            if (k.cipImza !== cipImza) {
                k.cipImza = cipImza;
                const cip = (metin, sinif) => elYap("span", "kts-cip" + (sinif ? " " + sinif : ""), metin);
                const n_ = Number(t.kolon || 0), a_ = Number(t.aciklamali || 0), o_ = Number(t.onayli || 0);
                k.cipler.textContent = "";
                k.cipler.append.apply(k.cipler, [cip(!t.tablo_aciklama ? "Tablo açıklaması yok" : t.tablo_onay ? "Tablo açıklaması onaylı" : "Tablo açıklaması onay bekliyor", !t.tablo_aciklama ? "gri" : t.tablo_onay ? "yesil" : "sari"),
                    cip("Açıklaması olan kolon: " + ftBinlik(a_) + " / " + ftBinlik(n_), a_ >= n_ ? "yesil" : "sari"),
                    cip("Onaylı açıklama: " + ftBinlik(o_) + " / " + ftBinlik(n_), o_ >= n_ ? "yesil" : o_ ? "sari" : "gri"),
                    /* (sözlük İSTEĞE BAĞLI: seçilmediyse çip yok; seçimi 06 Kolon Açıklamaları'ndadır) */
                    t.sozluk_gorunen ? cip("Sözlük: " + t.sozluk_gorunen, "mavi") : null,
                    cip(!t.ozet ? "Kolon özeti hesaplanmadı" : t.ozet.kismi ? "Kolon özeti hesaplanıyor" : t.ozet.tam ? ((t.ozet.ornek || {}).kolon ? "Kolon özeti: " + ftBinlik(t.ozet.satir) + " satır; " + ftBinlik(t.ozet.ornek.kolon) + " kolonda hızlı tarama" : "Kolon özeti: tablonun tamamı, " + ftBinlik(t.ozet.satir) + " satır") : "Kolon özeti: yalnız ilk " + ftBinlik(t.ozet.satir) + " satır (yenileniyor)", !t.ozet ? "gri" : t.ozet.tam ? "mavi" : "sari")].filter(Boolean));
            }
            if (t.hafizadan && k.hafizaNot.hidden) {
                k.hafizaNot.hidden = false;
                k.hafizaNot.append(elYap("b", "", "Önceki kaydınızdan getirildi"), elYap("span", "", "Bu tablonun açıklaması, sözlük seçimi ve "
                    + ftBinlik(t.hafizadan.kolon) + " kolon açıklaması son kayıtlı haliyle geldi. Değiştirdikleriniz yine kaydedilir."));
            }
            k.kok.hidden = t.ad !== secili;
            /* İlk satırlar: gelen cevapta yoksa (sayfa yeniden açıldı) istenir; kutusu yalnız verisi değişince çizilir. */
            if (!onz[t.ad]) onizlemeIste(t.ad);
            else if (k.onzCizilen !== onz[t.ad]) { k.onzCizilen = onz[t.ad]; onizlemeCiz(t.ad); }
            yorumCiz(t, k);
            acikBasCiz(t, k.acikBas, k);
            /* KOLON ÖZETİ: seçili sekmede çizilir. Özeti hiç olmayan (önceki sürümde eklenmiş) tabloda bir kez
               kendiliğinden istenir; iş bitince (zaman değişir) kolonlar yeniden okunur. */
            const oz_ = (t.ozet || {}).zaman || 0;
            if (k.ozetZaman === undefined) k.ozetZaman = oz_;
            else if (oz_ !== k.ozetZaman) { k.ozetZaman = oz_; if (kol[t.ad]) istek("kolonlar", { tablo: t.ad, kolonlar_tablo: t.ad }); }
            if (t.ad === secili) {
                /* özeti hiç olmayan ya da ESKİ satır sayısıyla hesaplanmış tabloda bir kez kendiliğinden istenir */
                /* sekme açılınca bir kez: özeti yoksa tablo hafızasındaki istenir; VARSA tablonun değişip değişmediği denetlenir
                   (sunucu tabloyu okumaz; hesap başlatmaz) */
                if (!(t.ozet_is && t.ozet_is.durum === "calisiyor") && !k.ozetIstendi && (t.ozet ? true : !t.ozet_dur)) { k.ozetIstendi = 1; istek("ozet", { tablo: t.ad, hafiza: 1, sessiz: 1 }); }
                ozetCiz(t, k);
                ornekCiz(t, k);
                duzenOneriCiz(t, k);
                ozetlemeCiz(t, k);
                /* ÖRNEKLEMİN KOLON ÖZETİ (13; düzenleme bloğu yoksa 10): örneklem veri setinin (gizli kaydının) özeti; ana tablonun özetiyle AYNI çizim */
                const od_ = t.ornek_ozet || null;
                k.ornekOzet.hidden = !od_;
                if (od_) {
                    const oz2_ = (od_.ozet || {}).zaman || 0;
                    if (!kol[od_.ad] && !kolIstenen[od_.ad]) { kolIstenen[od_.ad] = 1; istek("kolonlar", { tablo: od_.ad, kolonlar_tablo: od_.ad }); }
                    else if (k.d.ozetZaman !== undefined && oz2_ !== k.d.ozetZaman && kol[od_.ad]) istek("kolonlar", { tablo: od_.ad, kolonlar_tablo: od_.ad });
                    k.d.ozetZaman = oz2_;
                    if (!(od_.ozet_is && od_.ozet_is.durum === "calisiyor") && !k.d.ozetIstendi && (od_.ozet ? true : !od_.ozet_dur)) { k.d.ozetIstendi = 1; istek("ozet", { tablo: od_.ad, hafiza: 1, sessiz: 1 }); }
                    ozetCiz(od_, k.d);
                }
            }
            /* Kolon açıklamaları: sekme ilk açıldığında istenir, sonra yerinde kalır. */
            if (t.ad === secili && !kol[t.ad] && !kolIstenen[t.ad]) {
                kolIstenen[t.ad] = 1;
                tabloCiz(t.ad);
                istek("kolonlar", { tablo: t.ad, kolonlar_tablo: t.ad }).then(() => tabloCiz(t.ad));
            }
            blokOnayCiz(t, k);
            const sd = sekmeDugme[t.ad];
            sd.querySelector(".kts-sekme-ad").textContent = kisaAd(t);
            sd.title = gorunenAd(t) + (t.yer ? " (" + t.yer + ")" : "") + " · " + ftBinlik(t.kolon) + " kolon · sıralamak için sürükleyin (ya da Alt + ← / →)";
        });
        /* SEKME SIRASI sunucudaki tablo sırasını izler (başka bir pencereden değiştiyse de); sürükleme sürerken dokunulmaz */
        if (!sekmeSuruklenen && JSON.stringify(sekmeSirasi()) !== JSON.stringify(veri.tablolar.map(x => x.ad).filter(a => sekmeDugme[a])))
            veri.tablolar.forEach(x => { if (sekmeDugme[x.ad]) sekmeBar.insertBefore(sekmeYuva(x.ad), akisKap); });
        Object.keys(sekmeDugme).forEach(ad => { const sc = ad === secili; sekmeDugme[ad].classList.toggle("secili", sc); sekmeDugme[ad].setAttribute("aria-selected", sc ? "true" : "false"); });
        birDugme.querySelector(".dg-sekme-sayi").textContent = ftBinlik(adlar.length);
        sekmeBar.hidden = !adlar.length;
        grupCiz();
        sekmeBar.classList.toggle("kts-sekmeler-bir", secili === BIR);      /* (çubuğun alt çizgisi seçili sayfanın renginde) */
        birPanel.hidden = secili !== BIR;
        if (secili === BIR) {
            birOzet.textContent = "";
            const ob_ = bolumBas("01", "Eklenen Tablolar");
            ob_.appendChild(elYap("span", "kts-ozet-bilgi", "Bu çalışmaya eklediğiniz tablolar ve hangi adımda kullanıldıkları. Bir tablonun satırlarını, özetini ve açıklamalarını görmek için «Tabloyu Aç»a basın."));
            birOzet.appendChild(ob_);
            const kullanan = {};
            ((veri.birlestirme || {}).adimlar || []).forEach(a => adimGirdi(a).forEach(r => { if (r.tur === "tablo") (kullanan[r.ad] = kullanan[r.ad] || []).push(a.ad); }));
            const tb = elYap("table", "dg-tablo kts-bir-tablo");
            const hr = elYap("tr");
            ["Tablo", "Kaynak", "Satır", "Kolon", "Açıklaması Olan Kolon", "Kullanıldığı Adım", ""].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
            const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
            const gv = elYap("tbody");
            veri.tablolar.forEach(t => {
                const tr_ = elYap("tr");
                const git = elYap("button", "dg-toplu-btn kts-bir-git", "Tabloyu Aç");
                git.type = "button";
                git.onclick = () => sekmeSec(t.ad);
                const cik = elYap("button", "dg-toplu-btn kts-bir-cikar", "Çıkar");
                cik.type = "button";
                cik.title = "Tabloyu ve açıklamalarını sayfadan çıkar";
                cik.onclick = () => { cik.disabled = true; istek("tablo_cikar", { tablo: t.ad }); };
                const tdG = elYap("td", "kts-bir-dugme"); tdG.append(git, cik);
                /* SATIR: tablonun TAMAMINDAN hesaplanan kolon özetinden; özet yokken «-» (nedeni ipucunda) */
                const tamOz = t.ozet && t.ozet.tam;
                const tdS = elYap("td", tamOz ? "kts-bir-satir" : "kts-bir-satir kts-ozet-yok", tamOz ? ftBinlik(t.ozet.satir) : "-");
                tdS.title = tamOz ? "Tablonun tamamından hesaplandı" : t.ozet_is && t.ozet_is.durum === "calisiyor" ? "Satır sayısı hesaplanıyor" : "Satır sayısı henüz hesaplanmadı (kolon özeti hesaplanınca yazılır)";
                tr_.append(elYap("td", "gl-dg-kolon", gorunenAd(t)), elYap("td", "", t.yer ? "Veritabanı sunucusu" : "Dataiku veri seti"), tdS, elYap("td", "", ftBinlik(t.kolon)), elYap("td", "", ftBinlik(t.aciklamali) + " / " + ftBinlik(t.kolon)));
                const tdK_ = elYap("td", kullanan[t.ad] ? "kts-bir-kullanan" : "kts-bir-kullanan kts-ozet-yok", kullanan[t.ad] ? kullanan[t.ad].join(", ") : "-");
                if (!kullanan[t.ad]) tdK_.title = "Henüz hiçbir adımda kullanılmıyor";
                tr_.append(tdK_, tdG);
                gv.appendChild(tr_);
            });
            tb.appendChild(gv);
            birOzet.appendChild(tb);
            oneriCiz();
            iskeletCiz();
            adimlarCiz();
            bazCiz();
        }
        tarifCiz();
        bos.hidden = adlar.length > 0;
        ekleDurumu();
        clearTimeout(yoklama);
        if (veri.calisan && !kapandi) yoklama = setTimeout(() => istek("durum", { yoklama: 1 }), 3000);
    };

    const ekleTikla = () => {
        if (!(combo.gecerli() || elleAd())) { combo.isaretle(); return; }
        /* açılır listeden seçilen sunucu tablosu kendi adıyla (bağlantısı belli) gider; değilse yazılan ad */
        const sn_ = combo.gecerli() ? null : oneriBul(combo.giris.value.trim());
        const ad = sn_ ? sn_.ad : combo.deger();
        ekleBtn.disabled = true;
        bekleyenSecim = ad;                 /* eklenen tablo kendi sekmesinde açılır */
        istek("tablo_ekle", { tablo: ad }).then(j => { if (j && j.tamam) { combo.giris.value = ""; combo.isaretle(); } ekleDurumu(); });
    };
    /* ---- SUNUCUDA ARA: sonuç listesi (şema.tablo, tür, bağlantı) ve satır başına «Ekle». Sayılar sunucunun cevabından. ---- */
    const sunucuCiz = () => {
        sunucuKutu.textContent = "";
        sunucuKutu.hidden = !sunucu;
        if (!sunucu) return;
        const bas = elYap("div", "kts-bolum-bas");
        bas.appendChild(elYap("b", "", "Sunucudaki Tablolar"));
        const v = sunucu.veri || {}, sonuc = v.sonuc || [];
        bas.appendChild(elYap("span", "kts-onz-bilgi", sunucu.durum === "ariyor" ? "«" + sunucu.metin + "» veritabanı sunucusunda aranıyor."
            : "«" + sunucu.metin + "» için " + ftBinlik(sonuc.length) + " tablo bulundu (" + ftBinlik(v.baglanti_sayisi || 0) + " bağlantıda arandı)."
              + (v.fazla ? " Daha fazlası var; yalnız ilk " + ftBinlik(v.en_cok || sonuc.length) + " gösteriliyor, aramayı daraltın." : "")));
        const kapa = elYap("button", "dg-toplu-btn kts-sunucu-kapat", "Sonuçları Kapat");
        kapa.type = "button";
        kapa.onclick = () => { sunucu = null; sunucuCiz(); ekleDurumu(); };
        bas.appendChild(kapa);
        sunucuKutu.appendChild(bas);
        (v.hatalar || []).forEach(h => {
            const u = elYap("div", "gl-olcum-uyari kts-sunucu-hata");
            u.append(elYap("b", "", h.baglanti ? "«" + h.baglanti + "» bağlantısında aranamadı" : "Sunucuda aranamadı"), elYap("span", "", h.hata));
            sunucuKutu.appendChild(u);
        });
        if (sunucu.durum !== "hazir" || !sonuc.length) {
            if (sunucu.durum === "hazir" && !(v.hatalar || []).length) sunucuKutu.appendChild(elYap("div", "gl-not kts-sunucu-yok", "Bu adla eşleşen, okuyabildiğiniz bir tablo bulunamadı. Adın başka bir parçasıyla ya da ŞEMA.TABLO biçiminde deneyin."));
            return;
        }
        const sar = elYap("div", "kts-sunucu-sar");
        const tb = elYap("table", "dg-tablo kts-sunucu-tablo");
        const hr = elYap("tr");
        ["Tablo", "Tür", "Bağlantı", ""].forEach(b_ => hr.appendChild(elYap("th", "", b_)));
        const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
        const gv = elYap("tbody");
        sonuc.forEach(r => {
            const tr_ = elYap("tr");
            const eb = elYap("button", "dg-toplu-btn kts-sunucu-ekle", "Ekle");
            eb.type = "button";
            eb.onclick = () => {
                eb.disabled = true;
                istek("tablo_ekle", { tablo: r.ad }).then(j => {
                    if (j && j.tamam) { v.sonuc = (v.sonuc || []).filter(x => x.ad !== r.ad); sunucuCiz(); } else eb.disabled = false;
                });
            };
            const tdE = elYap("td", ""); tdE.appendChild(eb);
            tr_.append(elYap("td", "gl-dg-kolon", r.sema + "." + r.tablo), elYap("td", "", r.tur), elYap("td", "", r.baglanti), tdE);
            gv.appendChild(tr_);
        });
        tb.appendChild(gv);
        sar.appendChild(tb);
        sunucuKutu.appendChild(sar);
    };
    sunucuBtn.onclick = () => {
        const metin = sunucuMetni();
        if (metin.replace(/\./g, "").length < 3) return;
        sunucu = { durum: "ariyor", metin: metin };
        sunucuCiz(); ekleDurumu();
        istek("sunucu_ara", { metin: metin }).then(j => {
            if (kapandi) return;
            sunucu = (j && j.tamam && j.sunucu) ? { durum: "hazir", metin: metin, veri: j.sunucu } : null;
            sunucuCiz(); ekleDurumu();
        });
    };
    ekleBtn.onclick = ekleTikla;
    combo.giris.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); ekleTikla(); } });

    const kapat = () => {
        kapandi = true;
        clearTimeout(yoklama);
        clearTimeout(oneriZaman);
        sayfa.remove();
        if (yuva) yuva.classList.remove("kts-acik");
        KAYNAK_SAYFA_ACIK = null;
    };
    /* GİZLE / GÖSTER: sayfa yerinde durur (süren işler ve yazılanlar dahil), yalnız görünmez olur. */
    const gizle = () => {
        if (kapandi || sayfa.hidden) return;
        sayfa.hidden = true;
        if (yuva) yuva.classList.remove("kts-acik");
        if (KAYNAK_SAYFA_ACIK) KAYNAK_SAYFA_ACIK.gizli = true;
        const ac_ = kart && kart.querySelector(".secim-onay");
        if (ac_) { try { ac_.focus({ preventScroll: true }); } catch (e) { /* odak alınamadı */ } }
    };
    const goster = () => {
        if (kapandi || !sayfa.hidden) return;
        sayfa.hidden = false;
        if (yuva) yuva.classList.add("kts-acik");
        if (KAYNAK_SAYFA_ACIK) KAYNAK_SAYFA_ACIK.gizli = false;
    };
    kapatBtn.onclick = gizle;

    if (yuva) { yuva.appendChild(sayfa); yuva.classList.add("kts-acik"); }
    else { sayfa.classList.add("kts-tam"); document.body.appendChild(sayfa); }
    KAYNAK_SAYFA_ACIK = { kapat: kapat, gizle: gizle, goster: goster, gizli: false };
    ekleDurumu();
    istek("durum");
    sozlukDosyaYukle(false);
    setTimeout(() => { try { combo.giris.focus(); } catch (e) {} }, 50);
}
