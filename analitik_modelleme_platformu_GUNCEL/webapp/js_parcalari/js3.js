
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
       Yalnız SON yorum saklanır ve gösterilir (tarihçe yok). Tablo açıklaması sonradan yazılırsa yorum kendiliğinden yenilenir.
       Kolon yorumları 03'te görünür ve düzenlenebilir. (Eski kayıtlardaki «degisim» bölümü artık gösterilmez.)
       TAM VERİ: kolon analizlerinin sayıları tablonun TAMAMINDAN hesaplanan kolon özetinden gelir; görülen ilk satırlar dil
       modeline yalnız ÖRNEK DEĞER olarak (sayısız) verilir. Kolonlar arası bulgular tablonun bütün satırlarında sayılır.
       DÜZENLEME: son yorumda «Düzenle» açılınca özet, kolon yorumları ve maddeler düzeltilir / çıkarılır (dil modelinin yazdığı
       saklanır: «Dil Modelininkine Dön»). «Sizin Yorumunuz» bölümü kullanıcının kendi yorumlarıdır (kalıcı). İkisi de sonraki
       yorumlatmada dil modeline KESİN BİLGİ olarak gider. ---- */
    const YORUM_BOLUM = [["iliskiler", "Kolonlar Arası İlişkiler"], ["hassas", "Hassas Bilgiler"], ["kalite", "Veri Kalitesi"],
                         ["uretilebilir", "Modele Girecek Veri İçin Üretilebilecekler"]];
    const YORUM_ZAYIF = { az_satir: ["Az satır", "Bakılan satır 1.000 satırdan az: bulgu kesin sayılmaz"],
                          az_tekrar: ["Az satır", "Değer başına düşen satır az: bulgu kesin sayılmaz"] };
    const yorumOran = b => {
        if (!b.bakilan) return "Yok";
        if (b.uyan >= b.bakilan) return "%100";
        const y = Math.floor(1000 * b.uyan / b.bakilan) / 10;           /* (aşağı yuvarlanır: hepsi uymuyorsa %100 yazmaz) */
        return ftOran(y / 100);
    };
    /* KOLONLAR ARASI BULGULAR: her bulgunun SAYILARI TABLONUN TAMAMINDANDIR (kod bütün satırlarda saydıysa); sayılmadıysa
       seçilen satırlarınkidir ve «Kapsam» bunu söyler (sarı). Adaylar seçilen satırlarda bulunur (başlıktaki çip); tablonun
       tamamında sayılmamış bulgu varsa «Tablonun Tamamında Say» yalnız sayımı çalıştırır (kolon özeti yeniden hesaplanmaz) ve
       bitince yorum kendiliğinden yenilenir. */
    const yorumKanit = (il, bolum, t, guncel) => {
        const d = bolum("kts-yorum-kanit", "Kolonlar Arası Bulgular"), bas = elYap("div", "kts-yorum-kanit-bas");
        bas.appendChild(d.firstChild);
        const ilk = il.yontem === "ilk", tam = il.yontem === "tamami", hizli_ = !ilk && !tam && il.kaynak === "hizli";
        const liste = il.bulgular || [];
        const tamOf = b => b.tam || (tam ? { durum: "sayildi", bakilan: b.bakilan, uyan: b.uyan } : { durum: "yok" });
        const sayilan = liste.filter(b => tamOf(b).durum === "sayildi").length;
        const cip = elYap("span", "kts-cip kts-yorum-dayanak " + (tam || (liste.length && sayilan === liste.length) ? "mavi" : "sari"),
            tam ? "Tablonun tamamı: " + ftBinlik(il.satir) + " satır"
                : (liste.length && sayilan === liste.length ? "Tablonun tamamında sayıldı" + (il.tam_satir ? ": " + ftBinlik(il.tam_satir) + " satır" : "")
                    : sayilan ? ftBinlik(sayilan) + " / " + ftBinlik(liste.length) + " bulgu tablonun tamamında sayıldı"
                    : (ilk ? "İlk " : hizli_ ? "Hızlı taramanın dosyalarından " : "Rastgele ") + ftBinlik(il.satir) + " satır"));
        cip.title = (tam ? "Bulgular tablonun bütün satırlarında ölçüldü"
            : "Aday ilişkiler " + (ilk ? "tablonun ilk " : hizli_ ? "hızlı taramanın okuduğu dosyalardan seçilen " : "tablodan rastgele seçilen ") + ftBinlik(il.satir)
              + " satırda bulundu; her biri tablonun bütün satırlarında ayrıca sayılır. «Kapsam» sütunu sayıların nereden geldiğini söyler")
            + (il.filtreli ? ". Ön filtreden geçen satırlar" : "") + ". Sayıları kod hesapladı";
        bas.appendChild(cip);
        d.appendChild(bas);
        if (!liste.length) { const yok = elYap("span", "kts-cip gri kts-yorum-kanit-yok", "Yok"); yok.title = "Bu satırlarda kolonlar arasında belirgin bir ilişki ölçülmedi"; bas.appendChild(yok); return; }
        /* TABLONUN TAMAMINDA SAY: yalnız son yorumda; sayılmamış bulgu varsa. İş sürerken satırı ve «İptal»i görünür. */
        const is_ = t.iliski_is || {}, say_ = t.iliski_say || {}, sayiyor = is_.durum === "calisiyor";
        if (guncel) {
            if (sayiyor) d.appendChild(isSatiri("kts-yorum-is kts-kanit-is", "Bulgular tablonun tamamında sayılıyor" + (is_.asama && is_.asama !== "iptal ediliyor" ? ": " + is_.asama : "") + ". Geçen süre " + sureYaz(is_.sure) + ".", t.ad, "iliski", is_));
            else if (say_.olur && say_.eksik > 0) {
                const sb = elYap("button", "dg-toplu-btn kts-kanit-say", "Tablonun Tamamında Say");
                sb.type = "button"; sb.title = ftBinlik(say_.eksik) + " bulgu tablonun tamamında sayılmadı. Yalnız sayım çalışır; kolon özeti yeniden hesaplanmaz. Bitince yorum kendiliğinden yenilenir";
                sb.onclick = () => { sb.disabled = true; istek("iliski_say", { tablo: t.ad }); };
                bas.appendChild(sb);
            }
            if (!sayiyor && is_.durum === "hata" && is_.hata) { const h_ = elYap("div", "gl-olcum-uyari kts-is-hata kts-kanit-hata"); h_.append(elYap("b", "", "Bulgular sayılamadı"), elYap("span", "", is_.hata)); d.appendChild(h_); }
            else if (!sayiyor && is_.durum === "iptal") d.appendChild(iptalNotu("kts-kanit-iptal"));
        }
        const sar = elYap("div", "kts-yorum-sar"), tb = elYap("table", "dg-tablo kts-yorum-tablo kts-kanit-tablo"), hr = elYap("tr");
        ["İlişki", "Kolonlar", "Kapsam", "Bakılan Satır", "Uyan Satır", "Uymayan Satır", "Oran"].forEach(x => hr.appendChild(elYap("th", "", x)));
        const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
        const gv = elYap("tbody");
        liste.forEach(b => {
            const tr_ = elYap("tr"), ad = elYap("td", "", b.ad || "");
            const z = YORUM_ZAYIF[b.zayif];
            const t_ = tamOf(b), sayildi = t_.durum === "sayildi";
            /* (tablonun tamamında sayılan bulguda «az satır» notu geçersizdir: bütün satırlara bakıldı) */
            if (z && !sayildi) { const zc = elYap("span", "kts-cip sari kts-kanit-zayif", z[0]); zc.title = z[1]; ad.append(" ", zc); }
            const s_ = sayildi ? { bakilan: t_.bakilan || 0, uyan: t_.uyan || 0 } : { bakilan: b.bakilan || 0, uyan: b.uyan || 0 };
            const kc = elYap("span", "kts-cip kts-kanit-tam " + (sayildi ? "mavi" : "sari"), sayildi ? "Tablonun tamamı" : "Seçilen satırlar");
            kc.title = sayildi ? "Sayılar tablonun bütün satırlarından. Kod saydı"
                : (t_.durum === "sayilamadi" ? "Bu ilişki tablonun tamamında sayılamadı" + (t_.neden ? ": " + t_.neden : "") + ". "
                    : "Bu ilişki tablonun tamamında sayılmadı. ") + "Sayılar yalnız seçilen satırlar içindir; hepsinde uyması tablonun tamamında uyduğunu göstermez";
            const tdK = elYap("td", ""); tdK.appendChild(kc);
            const uymayan = Math.max(0, s_.bakilan - s_.uyan), tdU = elYap("td", "");
            const uc = elYap("span", "kts-cip kts-kanit-uymayan " + (!s_.bakilan ? "gri" : uymayan ? "sari" : "yesil"), !s_.bakilan ? "Bakılacak satır yok" : uymayan ? ftBinlik(uymayan) : "Yok");
            tdU.appendChild(uc);
            tr_.append(ad, elYap("td", "gl-dg-kolon", b.gosterim || (b.kolonlar || []).join(", ")), tdK, elYap("td", "", ftBinlik(s_.bakilan)), elYap("td", "", ftBinlik(s_.uyan)), tdU, elYap("td", "", yorumOran(s_)));
            gv.appendChild(tr_);
        });
        tb.appendChild(gv); sar.appendChild(tb); d.appendChild(sar);
    };
    /* YORUMUN SATIR SAYISI: kullanıcı yorum bloğunda seçtiyse o; seçmediyse «İlk N Satır»ın o an gösterdiği sayı */
    const yorumSatirSayisi = t => { const ss = t && t.yorum_satir; if (ss && ss.secili) return ss.satir; const ad = t.ad;
        return (onz[ad] && onz[ad].veri && onz[ad].veri.istenen) || onzSatir[ad] || (veri && veri.onizleme_satir) || 20; };
    const yorumIste = ad => {
        const k = kartlar[ad];
        if (!k) return;
        const n = yorumSatirSayisi((veri && (veri.tablolar || []).find(x => x.ad === ad)) || { ad: ad });
        k.yorumHata = ""; k.yorumDuzen = false;
        istek("yorumla", { tablo: ad, satir: n, sessiz: true }).then(j => { if (!(j && j.tamam)) { k.yorumHata = (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi."; k.yorumImza = ""; ciz(); } });
    };
    /* YORUMUN İMZASI: içerik değişmedikçe blok yeniden çizilmez (yazılan kutu odağını yitirmesin) */
    const yorumImzasi = (t, k) => {
        const is_ = t.yorum_is || {}, den_ = t.yorum_denetim || null, ii = t.iliski_is || {};
        return JSON.stringify([is_.durum || "", is_.hata || "", is_.sure || 0, is_.asama || "", (t.yorumlar || []).map(y => [y.zaman, y.elle || {}]), k.yorumHata || "",
            den_ ? den_.zaman : 0, !!t.yorum_hazir, !!k.yorumDuzen, t.yorum_notlar || [], t.yorum_bekleyen || 0, ii.durum || "", ii.sure || 0, ii.asama || "", ii.hata || "", t.iliski_say || {},
            t.yorum_satir || {}, yorumSatirSayisi(t)]);
    };
    const yorumSade = (m, enUzun) => String(m || "").replace(/\s+/g, " ").trim().slice(0, enUzun);
    const YORUM_UZUN = { ozet: 3600, madde: 1400, not: 1500 };
    const yorumCiz = (t, k) => {
        const is_ = t.yorum_is || {}, liste = t.yorumlar || [], calisiyor = is_.durum === "calisiyor";
        /* YORUM, tablonun TAMAMINDAN hesaplanan kolon özetine dayanır; kolon özeti yokken «Dil Modeline Yorumlat» görünmez. */
        const yorumDugme = b => { b.hidden = !t.yorum_hazir && !calisiyor; b.disabled = calisiyor; b.textContent = calisiyor ? "Yorumlanıyor" : "Dil Modeline Yorumlat";
            b.title = calisiyor ? "Dil modeli yorumluyor" : "Dil modeli tabloyu ve kolonları, tablonun tamamından hesaplanan kolon özetinden yorumlar; tablo açıklamasını, yorumlarınızı ve düzeltmelerinizi de okur"; };
        if (k.yorumBtn03) yorumDugme(k.yorumBtn03);
        /* iş bitti: kolon yorumları 03'e HEMEN yansısın */
        if (k.yorumOnceki === "calisiyor" && !calisiyor) { istek("kolonlar", { tablo: t.ad, kolonlar_tablo: t.ad }).then(() => tabloCiz(t.ad)); }
        k.yorumOnceki = is_.durum || "";
        const el = k.yorumKutu;
        if (!el) return;
        const den_ = t.yorum_denetim || null;
        const imza_ = yorumImzasi(t, k);
        if (imza_ === k.yorumImza && el.isConnected) return;
        /* YAZARKEN ÇİZİLMEZ: kullanıcı bloktaki bir kutuya yazıyorsa çizim, kutudan çıkınca yapılır (yazdığı silinmesin) */
        const odak = document.activeElement;
        if (k.yorumImza && el.isConnected && odak && odak.tagName === "TEXTAREA" && el.contains(odak)) { k.yorumBekle = true; return; }
        k.yorumBekle = false;
        k.yorumImza = imza_;
        el.textContent = "";
        const hata_ = !calisiyor && (k.yorumHata || (is_.durum === "hata" ? is_.hata : ""));
        el.hidden = !calisiyor && !liste.length && !hata_ && !t.yorum_hazir && is_.durum !== "iptal";
        if (el.hidden) return;
        const guncelT = () => (veri && (veri.tablolar || []).find(x => x.ad === t.ad)) || t;
        const sonraCiz = () => { if (k.yorumBekle) setTimeout(() => yorumCiz(guncelT(), k), 0); };
        /* başlık: ad, (yorum yokken «Yok»), yorumların çipleri, «Düzenle» ve en sağda «Dil Modeline Yorumlat» */
        const bas = elYap("div", "kts-yorum-bas");
        bas.appendChild(elYap("b", "kts-yorum-baslik", "Dil Modelinin Yorumu"));
        const iste_ = elYap("button", "dg-toplu-btn kts-yorum-iste", "");
        iste_.type = "button"; iste_.onclick = () => yorumIste(t.ad);
        yorumDugme(iste_);
        el.appendChild(bas);
        /* SATIR SEÇİMİ: dil modeli hangi satırlara baksın (ilk N / rastgele: hedef oranında / rastgele: hedef, dönem ve segment
           oranında / tablonun tamamı). Çipe basınca HEMEN kaydedilir; bir sonraki «Dil Modeline Yorumlat» bununla çalışır.
           Kullanılamayan seçenek gri durur, nedeni üstüne gelince yazar. Kolon analizinin sayıları her seçenekte kolon özetindendir. */
        const ss = t.yorum_satir;
        if (ss && (t.yorum_hazir || calisiyor)) {
            const kutu_ = elYap("div", "kts-yorum-secim"), nSecili = yorumSatirSayisi(t);
            const IPUCU = { ilk: "Tablonun ilk satırları. Tablo taranmaz",
                hedef: "Tablodan rastgele satırlar; hedefin değer payları tablodakiyle aynı tutulur. Tablo taranır",
                tabaka: "Tablodan rastgele satırlar; hedef, dönem ve segmentin her değer bileşimi tablodaki payı kadar satır alır. Tablo taranır",
                tamami: "Kolonlar arası bulguların hepsi tablonun tamamında sayılır; örnek değerler tablodan rastgele " + ftBinlik(1000) + " satırdan gelir. Tablo taranır" };
            const sec_ = (yontem, satir) => {
                if (yontem === ss.yontem && satir === nSecili && ss.secili) return;
                t.yorum_satir = Object.assign({}, ss, { yontem: yontem, satir: satir, secili: true });       /* (hemen görünür; sunucu cevabı aynısını getirir) */
                k.yorumHata = ""; k.yorumImza = ""; yorumCiz(t, k);
                istek("yorum_satir_sec", { tablo: t.ad, yontem: yontem, satir: satir, sessiz: true }).then(j => { if (!(j && j.tamam)) { k.yorumHata = (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi."; k.yorumImza = ""; ciz(); } });
            };
            const satir_ = (ad, sinif, secenekler) => {
                kutu_.appendChild(elYap("b", "kts-yorum-secim-ad", ad));
                const cipler_ = elYap("div", "gp-suz-cipler " + sinif);
                cipler_.setAttribute("role", "group"); cipler_.setAttribute("aria-label", ad);
                secenekler.forEach(o => { const c = elYap("button", "gp-suz-cip" + (o.secili ? " secili" : ""), o.ad); c.type = "button"; c.setAttribute("aria-pressed", o.secili ? "true" : "false");
                    c.disabled = !!o.engel || calisiyor; c.title = o.engel || o.ipucu || ""; c.onclick = o.sec; cipler_.appendChild(c); });
                kutu_.appendChild(cipler_);
            };
            satir_("Satır Seçimi", "kts-yorum-secim-yontem", (ss.secenekler || []).map(o => ({ ad: o.ad, secili: o.kod === ss.yontem, engel: o.engel, ipucu: IPUCU[o.kod], sec: () => sec_(o.kod, nSecili) })));
            satir_("Satır Sayısı", "kts-yorum-secim-sayi", (ss.sayilar || []).map(n => ({ ad: ftBinlik(n), secili: ss.yontem !== "tamami" && n === nSecili,
                engel: ss.yontem === "tamami" ? "Tablonun tamamında satır sayısı seçilmez" : "", sec: () => sec_(ss.yontem, n) })));
            el.appendChild(kutu_);
        }
        if (calisiyor) el.appendChild(isSatiri("kts-yorum-is", "Dil modeli tabloyu yorumluyor" + (is_.asama && is_.asama !== "iptal ediliyor" ? ": " + is_.asama : "") + ". Geçen süre " + sureYaz(is_.sure) + ".", t.ad, "yorum", is_));
        else if (is_.durum === "iptal") el.appendChild(iptalNotu("kts-yorum-iptal"));
        if (hata_) { const h_ = elYap("div", "gl-olcum-uyari kts-is-hata kts-yorum-hata"); h_.append(elYap("b", "", "Dil modeli yorumlayamadı"), elYap("span", "", hata_)); el.appendChild(h_); }
        const bolum = (sinif, baslik) => { const d = elYap("div", "kts-yorum-bolum " + sinif); d.appendChild(elYap("b", "kts-yorum-bolum-ad", baslik)); el.appendChild(d); return d; };
        /* DİL MODELİ OKUMADI: son yorumdan sonra yazılan yorum / düzeltme sayısı (mavi: bilgi). «Sizin Yorumunuz» başlığının
           yanında durur (üst başlıkta olsaydı gelip gittikçe çipleri alt satıra iterdi: yer değiştirme olmaz). */
        const bekleyenCip = () => {
            if (!(t.yorum_bekleyen > 0)) return null;
            const c_ = elYap("span", "kts-cip mavi kts-yorum-bekleyen", "Dil modeli " + ftBinlik(t.yorum_bekleyen) + (liste.length ? " değişikliğinizi" : " yorumunuzu") + " henüz okumadı");
            c_.title = "«Dil Modeline Yorumlat» deyince yorumlarınız ve düzeltmeleriniz dil modeline kesin bilgi olarak verilir; yeni yorum onlara göre yazılır";
            return c_;
        };
        /* SİZİN YORUMUNUZ: kullanıcının bu tabloya yazdıkları. Kalıcıdır (yorum yenilense de durur); kutudan çıkınca kaydedilir. */
        const notlarCiz = () => {
            const d = bolum("kts-yorum-notlar", "Sizin Yorumunuz"), notlar = t.yorum_notlar || [];
            const nb = elYap("div", "kts-yorum-kanit-bas kts-yorum-not-bas"), bc = bekleyenCip();
            nb.appendChild(d.firstChild);
            if (bc) nb.appendChild(bc);
            d.appendChild(nb);
            const satir = (n) => {
                const s_ = elYap("div", "kts-yorum-not-satir"), g = document.createElement("textarea");
                g.className = "kts-acik-giris kts-yorum-duz kts-yorum-not-giris"; g.rows = 2; g.maxLength = YORUM_UZUN.not;
                g.value = n ? n.metin : ""; g.placeholder = n ? "" : "Tablo ya da yorum hakkında bildiğinizi yazın";
                g.setAttribute("aria-label", n ? "Yorumunuz" : "Yeni yorum");
                const b_ = elYap("button", "dg-toplu-btn " + (n ? "kts-yorum-not-sil" : "kts-yorum-not-ekle"), n ? "Sil" : "Ekle");
                b_.type = "button";
                const yaz = metin => { b_.disabled = true; g.disabled = true; k.yorumImza = ""; k.yorumBekle = false; istek("yorum_not_yaz", Object.assign({ tablo: t.ad, metin: metin }, n ? { no: n.no } : {})); };
                if (n) {
                    g.addEventListener("blur", () => { const yeni = yorumSade(g.value, YORUM_UZUN.not); if (yeni && yeni !== n.metin) yaz(yeni); else { g.value = n.metin; sonraCiz(); } });
                    b_.title = "Yorumunuzu siler"; b_.onclick = () => yaz("");
                } else {
                    const ekle = () => { const yeni = yorumSade(g.value, YORUM_UZUN.not); if (yeni) yaz(yeni); };
                    b_.title = "Yorumunuzu kaydeder; sonraki yorumlatmada dil modeline kesin bilgi olarak verilir"; b_.onclick = ekle;
                    g.addEventListener("blur", sonraCiz);
                }
                s_.append(g, b_);
                return s_;
            };
            notlar.forEach(n => d.appendChild(satir(n)));
            d.appendChild(satir(null));
        };
        if (!liste.length) {
            const y0 = elYap("span", "kts-cip gri kts-yorum-yok", "Yok"); y0.title = "Bu tablo için henüz yorum istenmedi"; bas.appendChild(y0);
            bas.appendChild(iste_);
            if (t.yorum_hazir || (t.yorum_notlar || []).length) notlarCiz();
            return;
        }
        /* YALNIZ SON YORUM gösterilir (yorumun tarihçesi tutulmaz: yenisi gelince eskisi düşer). */
        const y = liste[liste.length - 1], son = y.zaman, yr = y.yorum || {};
        const elle = y.elle || {}, guncel = true, duzen = !!k.yorumDuzen && !calisiyor;
        /* YORUMUN KÜNYESİ (mavi: bilgi; tıklanmaz): ne zaman yazıldı, DAYANAĞI (kolon analizleri kolon özetinden: tablonun
           tamamı ve satır sayısı) ve tablo açıklamasıyla mı yazıldı. */
        { const yeni_ = y.dayanak === "ozet" && y.ozet;
          /* SATIRLAR: yorum hangi satırlarla yazıldı (seçim kaydı olmayan eski yorum: ilk satırlar) */
          const sc_ = y.secim || { yontem: "ilk" }, tb_ = (sc_.tabaka || []).join(", ");
          const satirSoz = sc_.yontem === "tamami" ? "tablonun tamamı"
              : sc_.yontem === "ilk" ? "ilk " + ftBinlik(y.satir)
              : "rastgele " + ftBinlik(sc_.secilen || y.satir) + (tb_ ? ", " + tb_ + " oranında" : "");
          const kc_ = elYap("span", "kts-cip mavi kts-yorum-kunye", gpTarih(y.zaman) + " · "
              + (yeni_ ? "kolon özeti: " + (y.ozet.tam ? "tablonun tamamı, " : "ilk ") + ftBinlik(y.ozet.satir) + " satır" : ftBinlik(y.satir) + " satır" + (y.ozet ? " + kolon özeti" : ""))
              + (yeni_ ? " · satırlar: " + satirSoz : "")
              + " · " + (y.aciklamali ? "tablo açıklamasıyla" : "tablo açıklaması yokken"));
          kc_.dataset.zaman = String(y.zaman);
          if (yeni_) kc_.title = "Kolon analizleri kolon özetinden: " + (y.ozet.tam ? "tablonun tamamı, " : "tablonun ilk satırları, ") + ftBinlik(y.ozet.satir) + " satır"
              + (y.ozet.ornek_kolon ? "; " + ftBinlik(y.ozet.ornek_kolon) + " kolonun ölçüsü örneklemden" : "") + (y.ozet.olcusuz ? "; " + ftBinlik(y.ozet.olcusuz) + " kolonun ölçüsü yoktu" : "")
              + ". Örnek değerler ilk " + ftBinlik(y.satir) + " satırdan" + (y.kullanici ? ". Dil modeline " + ftBinlik(y.kullanici) + " yorumunuz / düzeltmeniz verildi" : "");
          else if (y.ozet) kc_.title = "Bu yorum ilk satırların sayılarını da kullanıyordu. Kolon özeti: " + (y.ozet.tam ? "tablonun tamamı, " : "tablonun ilk satırları, ") + ftBinlik(y.ozet.satir) + " satır" + (y.ozet.ornek ? "; bir bölüm ölçü yaklaşık (hızlı taramadan)" : "") + (y.ozet.kismi ? "; hesap sürerken alındı" : "");
          else kc_.title = "Bu yorum kolon özeti olmadan, yalnız ilk satırlardan yazılmıştı";
          bas.appendChild(kc_);
          /* SEÇİMİN KANITI (mavi; hepsi sayılarak): rastgele seçimde oranların korunduğu. İki değerli hedefte az olan değerin
             tablodaki ve seçilen satırlardaki payı; değilse grup sayısı ve en büyük pay farkı. */
          if (sc_.yontem !== "ilk" && sc_.toplam) {
              const kn_ = elYap("span", "kts-cip mavi kts-yorum-secim-kanit", sc_.hedef ? sc_.hedef.kolon + " = " + sc_.hedef.deger + ": tabloda %" + sc_.hedef.tablo + " · seçilen satırlarda %" + sc_.hedef.secilen
                  : (sc_.tabaka || []).length ? ftBinlik(sc_.tabaka_sayisi) + " grubun payı korundu · en büyük fark " + sc_.fark + " puan" : "Düz rastgele seçim");
              kn_.title = ftBinlik(sc_.toplam) + " satır tarandı" + (sc_.filtreli ? " (ön filtreden geçenler)" : "") + "; " + ftBinlik(sc_.secilen) + " satır seçildi"
                  + ((sc_.tabaka || []).length ? ". Oranı korunan kolonlar: " + tb_ + " (" + ftBinlik(sc_.tabaka_sayisi) + " grup; bir grubun tablodaki payı ile seçilen satırlardaki payı arasındaki en büyük fark " + sc_.fark + " puan)" : "")
                  + ((sc_.istenen_tabaka || []).join(", ") !== tb_ && (sc_.istenen_tabaka || []).length ? ". İstenen kolonlar çok fazla grup verdiği için daha az kolonla seçildi" : "");
              bas.appendChild(kn_);
          }
          if (sc_.dustu) {
              const ds_ = elYap("span", "kts-cip sari kts-yorum-secim-dustu", "Seçiminiz uygulanamadı: ilk satırlar kullanıldı");
              ds_.title = "Yorum kendiliğinden yenilendi; tablo yeniden taranmadı. «Dil Modeline Yorumlat» seçiminizi uygular";
              bas.appendChild(ds_);
          }
        }
        /* KAPSAM UYARISI (sarı): kolon analizinin bir bölümü tablonun tamamından değil */
        if (y.dayanak === "ozet" && y.ozet && (!y.ozet.tam || y.ozet.ornek_kolon || y.ozet.olcusuz)) {
            const kc = elYap("span", "kts-cip sari kts-yorum-kapsam", !y.ozet.tam ? "Kolon özeti tablonun tamamından değil"
                : y.ozet.ornek_kolon ? ftBinlik(y.ozet.ornek_kolon) + " kolonun ölçüsü örneklemden" : ftBinlik(y.ozet.olcusuz) + " kolonun ölçüsü yoktu");
            kc.title = "Bu kolonların analizi tablonun tamamına dayanmıyor. Kolon özeti tablonun tamamıyla hesaplanınca yorum yeni özetle kendiliğinden denetlenir";
            bas.appendChild(kc);
        } else if (y.dayanak !== "ozet") {
            const kc = elYap("span", "kts-cip sari kts-yorum-kapsam", "İlk satırların sayılarıyla yazılmış");
            kc.title = "Bu yorum, tablonun ilk satırlarından hesaplanan sayıları da kullanıyor. «Dil Modeline Yorumlat» deyince kolon analizleri tablonun tamamından hesaplanan kolon özetine dayanır";
            bas.appendChild(kc);
        }
        /* KOLON ÖZETİ YENİLENDİ: son yorum yeni özetle denetlendi ve geçerli bulundu (yeşil: sorun yok). Hatalı bulunan
           yorum kendiliğinden yenilenir; yenisi gelene kadar nedeni sarı yazar. */
        if (den_ && den_.yorum_zaman === son && guncel) {
            const dc = elYap("span", "kts-cip kts-yorum-denetim " + (den_.sonuc === "gecerli" ? "yesil" : "sari"),
                den_.sonuc === "gecerli" ? "Yeni kolon özetiyle denetlendi: geçerli" : "Yeni kolon özetiyle çelişiyor: yenileniyor");
            dc.title = (den_.sonuc === "gecerli" ? "Kolon özeti yenilendi; yorumdaki hükümler yeni özetle çelişmiyor. Denetim: " : "Denetim: ") + gpTarih(den_.zaman)
                + ((den_.neden || []).length ? ". " + den_.neden.join("; ") : "");
            bas.appendChild(dc);
        }
        /* DÜZENLE (yalnız son yorumda): açıkken özet, kolon yorumları ve maddeler yazılabilir kutu olur; kutudan çıkınca kaydedilir */
        if (guncel && !calisiyor) {
            const db = elYap("button", "gp-suz-cip kts-yorum-duzen" + (duzen ? " secili" : ""), "Düzenle");
            db.type = "button"; db.setAttribute("aria-pressed", duzen ? "true" : "false");
            db.title = duzen ? "Düzenlemeyi kapatır" : "Dil modelinin yazdıklarını düzeltin ya da çıkarın; dil modelinin yazdığı saklanır, geri dönebilirsiniz";
            db.onclick = () => { k.yorumDuzen = !k.yorumDuzen; k.yorumImza = ""; yorumCiz(guncelT(), k); };
            bas.appendChild(db);
        }
        bas.appendChild(iste_);
        /* DÜZELTME KAYDI: sunucuya yazılır; yerel kayıt da aynı kuralla güncellenir ve YALNIZ o öğe yeniden çizilir (öteki
           kutular yerinde kalır: bir kutudan ötekine geçerken tıklama kaybolmaz) */
        const elleCip = () => { const e_ = elYap("span", "kts-kaynak kts-k-elle kts-yorum-elle", "Elle düzenlendi"); e_.title = "Bu metni siz yazdınız. Dil modelinin yazdığı saklanır; düzenleme açıkken «Dil Modelininkine Dön» ile geri gelir"; return e_; };
        const kaydet = (alan, anahtar, metin, geri, asil) => {
            if (alan === "ozet") { if (geri || metin === asil) delete elle.ozet; else elle.ozet = metin; }
            else {
                const eb = (elle[alan === "kolon" ? "kolon" : alan] = elle[alan === "kolon" ? "kolon" : alan] || {});
                if (geri || metin === asil || (alan === "kolon" && !metin)) delete eb[String(anahtar)]; else eb[String(anahtar)] = metin;
            }
            y.elle = elle;
            k.yorumImza = yorumImzasi(guncelT(), k);
            istek("yorum_duzenle", { tablo: t.ad, zaman: y.zaman, alan: alan, anahtar: anahtar, metin: metin, geri: !!geri, sessiz: true }).then(j => {
                if (!(j && j.tamam)) { k.yorumHata = (j && (j.hata === true ? j.cevap : j.hata)) || "Düzeltme kaydedilemedi."; k.yorumImza = ""; yorumCiz(guncelT(), k); }
                else if (alan === "kolon") istek("kolonlar", { tablo: t.ad, kolonlar_tablo: t.ad }).then(() => tabloCiz(t.ad));
            });
        };
        /* BİR ÖĞE (özet, kolon yorumu, madde): okurken metin + «Elle düzenlendi»; düzenlerken kutu + işlemler.
           elleMetin: undefined = düzeltilmemiş; "" = çıkarılmış. cikarilir: öğe çıkarılabilir mi (kolon yorumu çıkarılmaz). */
        const oge = (kap, alan, anahtar, asil, enUzun, etiket, cikarilir) => {
            const ciz_ = () => {
                const eb = alan === "ozet" ? elle : (elle[alan] || {}), an = alan === "ozet" ? "ozet" : String(anahtar);
                const duzeltildi = Object.prototype.hasOwnProperty.call(eb, an) && typeof eb[an] === "string", cikti = duzeltildi && eb[an] === "";
                const metin = duzeltildi && !cikti ? eb[an] : asil;
                kap.textContent = "";
                kap.classList.toggle("kts-yorum-cikti", cikti);
                if (!duzen) {
                    kap.hidden = cikti || !metin;
                    kap.appendChild(elYap("span", "kts-yorum-oge-metin", metin));
                    if (duzeltildi) kap.append(" ", elleCip());
                    return;
                }
                kap.hidden = false;
                const g = document.createElement("textarea");
                g.className = "kts-acik-giris kts-yorum-duz"; g.rows = alan === "ozet" ? 4 : 2; g.maxLength = enUzun; g.value = metin; g.disabled = cikti;
                g.setAttribute("aria-label", etiket);
                if (!asil && alan === "kolon") g.placeholder = "Yorum yok; kendiniz yazabilirsiniz";
                g.addEventListener("blur", () => {
                    const yeni = yorumSade(g.value, enUzun);
                    if (yeni === metin || (!yeni && !cikarilir && !duzeltildi)) { g.value = metin; sonraCiz(); return; }
                    if (!yeni && !cikarilir) kaydet(alan, anahtar, "", true, asil);         /* (kolon yorumu boşaltıldı: dil modelininki) */
                    else kaydet(alan, anahtar, yeni, false, asil);
                    ciz_(); sonraCiz();
                });
                const alt = elYap("div", "kts-yorum-oge-alt");
                if (cikti) alt.appendChild(elYap("span", "kts-cip gri kts-yorum-cikti-cip", "Çıkarıldı"));
                else if (duzeltildi) alt.appendChild(elleCip());
                if (cikarilir && !cikti) { const cb = elYap("button", "dg-toplu-btn kts-yorum-cikar", "Çıkar"); cb.type = "button"; cb.title = "Bu metni yorumdan çıkarır; geri alınabilir"; cb.onclick = () => { kaydet(alan, anahtar, "", false, asil); ciz_(); }; alt.appendChild(cb); }
                if (duzeltildi) { const gb = elYap("button", "dg-toplu-btn kts-yorum-don", cikti ? "Geri Al" : "Dil Modelininkine Dön"); gb.type = "button"; gb.title = "Dil modelinin yazdığı metin geri gelir"; gb.onclick = () => { kaydet(alan, anahtar, "", true, asil); ciz_(); }; alt.appendChild(gb); }
                kap.appendChild(g);
                if (alt.childNodes.length) kap.appendChild(alt);
            };
            ciz_();
            return kap;
        };
        if (yr.ozet || typeof elle.ozet === "string") {
            const d = bolum("kts-yorum-ozet", "Özet");
            oge(d.appendChild(elYap("div", "kts-yorum-oge")), "ozet", null, yr.ozet || "", YORUM_UZUN.ozet, "Yorumun özeti", true);
            if (!duzen && elle.ozet === "") d.hidden = true;
        }
        const maddeler = (anahtar, baslik) => {
            const asillar = yr[anahtar] || [], eb = elle[anahtar] || {};
            if (!asillar.length || (!duzen && asillar.every((m, i) => eb[String(i)] === ""))) return;
            const ul = elYap("ul", "kts-yorum-liste" + (duzen ? " kts-yorum-liste-duz" : ""));
            asillar.forEach((m, i) => oge(ul.appendChild(elYap("li", "kts-yorum-oge")), anahtar, i, m, YORUM_UZUN.madde, baslik + " maddesi " + (i + 1), true));
            bolum("kts-yorum-" + anahtar, baslik).appendChild(ul);
        };
        if ((yr.kolonlar || []).length) {
            const sar = elYap("div", "kts-yorum-sar"), tb = elYap("table", "dg-tablo kts-yorum-tablo kts-kolon-yorum-tablo"), hr = elYap("tr");
            hr.append(elYap("th", "", "Kolon"), elYap("th", "", "Yorum"));
            const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
            const gv = elYap("tbody");
            yr.kolonlar.forEach(c => {
                const tr_ = elYap("tr"), td = elYap("td", "kts-yorum-oge");
                oge(td, "kolon", c.ad, c.yorum || "", YORUM_UZUN.madde, c.ad + " kolonunun yorumu", false);
                td.hidden = false;
                tr_.append(elYap("td", "gl-dg-kolon", c.ad), td); gv.appendChild(tr_);
            });
            tb.appendChild(gv); sar.appendChild(tb);
            bolum("kts-yorum-kolonlar", "Kolonlar").appendChild(sar);
        }
        /* kodun ölçtüğü bulgular, dil modelinin onlar hakkındaki yorumundan HEMEN ÖNCE (eski yorumda kayıt yoktur: çizilmez) */
        if (y.iliski && Array.isArray(y.iliski.bulgular)) yorumKanit(y.iliski, bolum, t, guncel);
        YORUM_BOLUM.forEach(x => maddeler(x[0], x[1]));
        notlarCiz();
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
       seçimine bağlıdır: bir rol değişince karar düşer (sunucudan «degisti» gelir). Onay düşer ama sonraki bloklar KAPANMAZ:
       hesaplanmış kolon özeti ve öteki sonuçlar görünür kalır; başlıkta ve onay çubuğunda sarı «Roller değişti: Yeniden onaylayın»
       durur. Tabloda geçerli olmayan (gizli) blok sırada sayılmaz.
       Onay bilgisi göndermeyen sunucuda (blok_onay yok) çubuklar görünmez ve bloklar kapatılmaz. */
    /* NEREDEYİM: onaylanan blok «bitti» diye GRİLEŞİR (başlığı koyu gri, içi soluk ve renksiz; fare üzerine gelince de açılmaz)
       ve başlığında yeşil «Onaylandı» yazar. Sırası gelen ilk blok «Sırada»dır: başlığında sarı
       çip, «Onayla» düğmesi dolu renkle. Tablonun üstündeki «Aşamalar» satırı bütün blokları durumuyla gösterir; çipe basınca
       o bloğa gidilir. Onaylanan bloğun düğmesi «Onayı Geri Al» yazar (onay geri alınınca blok yeniden açılır). */
    const BLOK_DURUM = { onay: ["Onaylandı", "yesil"], sirada: ["Sırada", "sari"], gec: ["Geçildi", "sari"], degisti: ["Roller Değişti", "sari"], kapali: ["Kapalı", "gri"], acik: ["Açık", "mavi"] };
    const blokOnayCiz = (t, k) => {
        const bo = t.blok_onay;
        let acik = true, onceki = "", siradaVar = false;
        const asamalar = [];
        k.blokSira.forEach((x, i) => {
            const kod = x[0], blok = x[1], bar = k.onayBar[kod];
            if (bo && !blok.hidden) {
                const kr_ = bo[kod] || "", dr_ = !acik ? "kapali" : kr_ === "onay" ? "onay" : kr_ === "gec" ? "gec" : kr_ === "degisti" ? "degisti" : !siradaVar ? "sirada" : "acik";
                /* (roller değişti: kullanıcıdan beklenen iş BU bloktur; «Onayla» dolu renkle durur, sonraki blok «Sırada» sayılmaz) */
                if (dr_ === "sirada" || dr_ === "degisti") siradaVar = true;
                blok.classList.toggle("kts-blok-tamam", dr_ === "onay"); blok.classList.toggle("kts-blok-sirada", dr_ === "sirada" || dr_ === "degisti");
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
            if (bas_ && bo && (bo[kod] === "gec" || bo[kod] === "degisti")) {
                if (!gc_) { gc_ = elYap("span", "kts-cip sari kts-blok-gecildi", ""); bas_.appendChild(gc_); }
                gc_.textContent = bo[kod] === "degisti" ? "Roller değişti: Yeniden onaylayın" : "Onaylanmadı: şimdilik geçildi";
                gc_.title = bo[kod] === "degisti" ? "Bu blok onaylandıktan sonra tekil kimlik, hedef, dönem ya da segment seçimi değişti. Onay düştü. Sonraki bloklar ve hesaplanan sonuçlar açık kalır. Seçimi gözden geçirip bloğun sonundaki «Onayla»ya basın"
                    : kod === "tanim" ? "Kolon açıklamaları tamamlanmadı ya da onaylanmadı. Açıklamaları tamamlayıp bloğun sonundaki «Onayla»ya basın. Baz tablo, açıklaması eksik kolonla oluşturulmaz"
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
                        if (karar === "degisti") {
                            const dg_ = elYap("span", "kts-cip sari kts-blok-onay-tamam kts-blok-onay-degisti", "Roller değişti: Yeniden onaylayın");
                            dg_.title = "Onaydan sonra rol seçimi değişti. Onay düştü. Sonraki bloklar açık kalır";
                            bar.appendChild(dg_);
                        }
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
            if (bo && !blok.hidden && bar && bo[kod] !== "onay" && bo[kod] !== "gec" && bo[kod] !== "degisti") acik = false;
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
                    c_.title = (a[2] === "onay" ? "Onaylandı" : a[2] === "sirada" ? "Şimdi bu aşamadasınız" : a[2] === "gec" ? "Onaylanmadan geçildi; dönüp onaylamanız gerekir" : a[2] === "degisti" ? "Onaydan sonra roller değişti. Yeniden onaylamanız gerekir" : a[2] === "kapali" ? "Önceki aşama onaylanınca açılır" : "Açık") + ". Tıklayın: bu aşamaya gidilir";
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

function secimAlaniEkle(alan, blok) {
    if (!alan) return;

    /* 01.1 Kaynak Tablolar: tablolar ayrı bir tam sayfada toplanır */
    if (alan.tip === "kaynak_sayfa") { kaynakSayfaKartiEkle(alan, blok); return; }

    /* Girdi dogrulama kendi duzenini kuruyor (ozet + kapsam + karar tablosu) */
    if (alan.tip === "dogrulama") { dogrulamaKartiEkle(alan, blok); return; }
    /* Sozluk teyidi: tek satirlik kart + sag panelde ikiz dugme */
    if (alan.tip === "teyit") { teyitKartiEkle(alan, blok); return; }
    /* Bolme stratejisi: iki modlu kart (Önerilen / Özel Ayarlar) */
    if (alan.tip === "bolme") { bolmeKartiEkle(alan, blok); return; }
    /* Aralık önerileri: satır başına kabul / ret (sözlük tanımları gibi) */
    if (alan.tip === "sfa_karar") { sfaKartiEkle(alan, blok); return; }
    /* 02.1 Kontrol eşikleri: profil çıkarılmadan önce */
    if (alan.tip === "profil_esik") { profilEsikKartiEkle(alan, blok); return; }
    /* 02.1 Veri Profili: sonuç; gerekirse Tut ya da Çıkar kararı */
    if (alan.tip === "profil") { profilKartiEkle(alan, blok); return; }
    if (alan.tip === "geleneksel") { gelenekselKartiEkle(alan, blok); return; }
    if (alan.tip === "kesif") { kesifKartiEkle(alan, blok); return; }

    const kart = document.createElement("div");
    kart.className = "secim-kart";

    /* Baslik satiri: baslik solda, durum gostergesi sagda. */
    const basSatir = document.createElement("div");
    basSatir.className = "secim-bas";

    const bas = document.createElement("div");
    bas.className = "secim-baslik";
    /* GRUPLU BLOKTA KART BASLIGI YOK: adımın adı zaten bloğun ALT
       BAŞLIĞINDA yazıyor ("Kolon Rolleri"). Satır DURUYOR: sağındaki
       "✓ Girdiler Onaylandı" göstergesi ona yaslı. */
    bas.textContent = kartBasligiGerekli(alan, blok) ? tireSade(alan.baslik) : "";
    basSatir.appendChild(bas);

    /* Durum gostergesi: <span>, dugme DEGIL. Kart gonderildikten sonra
       "✓ Girdiler Onaylandı" yazip kalir; kartin kilitli oldugunu anlatan
       tek isaret budur. */
    const durumEl = document.createElement("span");
    durumEl.className = "secim-durum";
    basSatir.appendChild(durumEl);

    /* Gruplu blokta başlık satırı BOŞ kalıyor (ad alt başlıkta, gösterge
       de oraya taşınıyor): satırı hiç çizme, yoksa görünmez bir satır
       gövdeyi aşağı itiyor. */
    if (kartBasligiGerekli(alan, blok)) kart.appendChild(basSatir);

    if (alan.aciklama)
        kart.appendChild(elYap("div", "secim-aciklama", tireSade(alan.aciklama)));

    /* Arka uctan "ipucu" alani gelse de cizilmez. */

    /* Birincil dugme etiketi ARKA UCTAN gelir (akis_faz01._kurulum_formu
       icindeki "buton" alani); burada sabitlenmez. */
    const onayBtn = document.createElement("button");
    onayBtn.className = "secim-onay";
    onayBtn.type = "button";
    onayBtn.textContent = alan.buton || "Devam et";

    /* Kart tipine ozel ek kilit islemi (combo girisleri, liste
       dugmeleri...). Her tip kendi dalinda dolduruyor; tek bir
       kartiKilitle cagrisi hepsini kapatabilsin diye burada duruyor. */
    let kilitEk = null;

    /* Gonderim: dugme gizlenir, durumu gosterge anlatir. */
    /* gonderim=true: kullanıcı ŞİMDİ gönderdi, sonuç henüz belli değil.
       gonderim=false: geçmişten çizim; adım zaten kabul edilmişti. */
    function kartiKilitle(gonderim) {
        kart.classList.add("kilitli");
        if (gonderim) {
            /* Rozet BOŞ (gizli): durumu blok başlığındaki sarı "Kontrol
               Ediliyor" anlatıyor; ikinci bir etiket yan yana binmesin. */
            durumEl.textContent = "";
            durumEl.classList.remove("hazir", "onayli");
        } else {
            durumEl.textContent = SECIM_HAZIR;
            durumEl.classList.add("hazir", "onayli");
        }
        onayBtn.hidden = true;
        onayBtn.disabled = true;
        if (kilitEk) kilitEk();
    }
    function gonderimiKaydet(geriAl) {
        bekleyenGonderim = { kart: kart, durumEl: durumEl,
                             adim: (blok && blok.adim) || "", geriAl: geriAl };
    }
    function kilidiAc() {
        kart.classList.remove("kilitli");
        onayBtn.hidden = false;
        onayBtn.disabled = false;
    }

    /* ---- tip: liste (coklu, + / −) ---- */
    if (alan.tip === "liste") {
        const secilenler = (alan.degerler || []).slice();

        const rozetler = document.createElement("div");
        rozetler.className = "secim-rozetler";

        const satir = document.createElement("div");
        satir.className = "secim-satir";

        const combo = comboYap(alan.etiket || "Tablo ara", () => ekleDurumu(),
                               "", { kaynak: alan.kaynak, haric: () => secilenler });
        satir.appendChild(combo.kok);

        const ekleBtn = document.createElement("button");
        ekleBtn.className = "secim-yuvarlak ekle";
        ekleBtn.type = "button";
        ekleBtn.title = "Listeye ekle";
        ekleBtn.textContent = "+";
        satir.appendChild(ekleBtn);

        /* SECILENLER USTTE, ARAMA ALTTA. Liste yukaridan
           asagiya birikir; yeni ekleme listenin sonuna, arama kutusunun
           hemen ustune duser. */
        kart.appendChild(rozetler);
        kart.appendChild(satir);

        function ekleDurumu() {
            if (kart.classList.contains("kilitli")) return;
            ekleBtn.disabled = !combo.gecerli()
                || secilenler.indexOf(combo.deger()) !== -1;
        }

        function durumTazele() {
            if (kart.classList.contains("kilitli")) return;
            const gerekli = alan.min || 1;
            onayBtn.disabled = secilenler.length < gerekli;
            onayBtn.textContent = (alan.buton || "Devam et")
                + (secilenler.length ? "  (" + secilenler.length + ")" : "");
            durumEl.textContent = secimDurumMetni(secilenler.length, gerekli);
            /* Dolu ama GÖNDERİLMEMİŞ kart yeşil olmaz: yeşil "onaylandı" demek. */
            durumEl.classList.remove("hazir", "onayli");
            ekleDurumu();
        }

        function rozetCiz() {
            rozetler.innerHTML = "";
            secilenler.forEach((ad, i) => {
                const r = document.createElement("div");
                r.className = "secim-rozet";

                const t = document.createElement("span");
                t.textContent = ad;
                t.title = ad;          // uzun ad kisaltilir; tamami ipucunda
                r.appendChild(t);

                const sil = document.createElement("button");
                sil.className = "secim-yuvarlak sil";
                sil.type = "button";
                sil.title = "Listeden çıkar";
                sil.textContent = "−";
                sil.onclick = () => {
                    if (kart.classList.contains("kilitli")) return;
                    secilenler.splice(i, 1);
                    rozetCiz();
                    durumTazele();
                };
                r.appendChild(sil);
                rozetler.appendChild(r);
            });
        }

        function ekle() {
            if (!combo.gecerli()) {
                combo.isaretle();
                combo.ciz(combo.giris.value);
                return;
            }
            const ad = combo.deger();
            if (secilenler.indexOf(ad) !== -1) return;
            secilenler.push(ad);
            combo.giris.value = "";
            combo.isaretle();
            combo.giris.focus();
            rozetCiz();
            durumTazele();
        }

        ekleBtn.onclick = ekle;
        combo.giris.addEventListener("keydown", e => {
            if (e.key === "Enter") { e.preventDefault(); ekle(); }
        });

        onayBtn.onclick = () => {
            if (mesgul || secilenler.length < (alan.min || 1)) return;
            const siller = Array.from(rozetler.querySelectorAll(".secim-yuvarlak.sil"));

            kartiKilitle(true);
            ekleBtn.disabled = true;
            combo.giris.disabled = true;
            siller.forEach(b => { b.disabled = true; });

            /* Hata olursa kart ESKI ACIK haline donsun; kullanici sikismasin */
            geriAlKilit = () => {
                kilidiAc();
                combo.giris.disabled = false;
                siller.forEach(b => { b.disabled = false; });
                durumTazele();
            };
            gonderimiKaydet(geriAlKilit);

            gonder((alan.sablon || "{liste}").replace("{liste}", secilenler.join(", ")),
                   false);
        };

        rozetCiz();
        durumTazele();
        kart.appendChild(onayBtn);

    /* ---- tip: form (bir veya iki tekli alan) ---- */
    } else {
        const govde = document.createElement("div");
        govde.className = "secim-govde";
        const combolar = {};
        const zorunluAlan = {};
        const alanlar = alan.alanlar || [];
        /* HEP TEK SATIR: sütun
           sayısı alan sayısı kadar, eşit genişlik. */
        govde.style.gridTemplateColumns =
            "repeat(" + Math.max(1, alanlar.length) + ", minmax(0, 1fr))";
        kilitEk = () => {
            Object.keys(combolar).forEach(k => { combolar[k].giris.disabled = true; });
            tipDugmeleri.forEach(x => { x.b.disabled = true; });
        };

        /* MODEL TİPİ (Kolon Rolleri): kartın ilk seçimi, alanların üstünde.
           Arka uç her tipin hedef listesini gönderiyor; tip değişince hedef
           alanının listesi (hedefListe, yerinde güncellenir) ve alt notu
           değişir. Sonraki adımları hazır olmayan tip KAPALI: soluk durur,
           tıklanmaz, açıklamasının altında "Şu An Kapalı".
           Her kartın köşesinde "i": tip nedir, ne için kullanılır, örnek.
           Simge kartın DIŞINDA (kutunun köşesinde) durur: kapalı kartın
           solukluğu ve tıklanmazlığı ona geçmez, açıklama her tipte okunur. */
        const pr = alan.problem || null;
        let problem = (pr && pr.deger) || "";
        const tipDugmeleri = [];
        let eslesmeler = [];          // Baz Sözlük eşleşmesi (aşağıda)

        /* ÇOKLU ALAN (Baz Sözlük): seçilenler kutunun içinde etiket olarak
           durur, × ile çıkar; kutuya basınca liste açılır, seçilen eklenir
           (aynı ad iki kez eklenmez, listede seçilenler görünmez). Boş
           kutuda Backspace son etiketi siler. Değer "A + B". */
        function cokluYap(a) {
            const secilen = (a.degerler || []).slice();
            const o = { coklu: true, secilen: secilen, otomatik: false };
            const combo = comboYap(a.etiket, durumTazele, "", {
                kaynak: a.kaynak || "dataset",
                zorunlu: a.zorunlu,
                placeholder: a.placeholder,
                haric: () => secilen,
                secilince: ad => ekle(ad)
            });
            const kutu = combo.giris.parentElement;
            kutu.classList.add("coklu-alan");
            const cipler = elYap("div", "coklu-cipler");
            kutu.insertBefore(cipler, combo.giris);
            function ciz() {
                cipler.innerHTML = "";
                secilen.forEach((ad, i) => {
                    const c = elYap("span", "coklu-cip");
                    c.appendChild(elYap("span", "coklu-ad", ad));
                    const x = document.createElement("button");
                    x.type = "button";
                    x.className = "coklu-sil";
                    x.textContent = "×";
                    x.setAttribute("aria-label", ad + " çıkar");
                    x.onmousedown = e => e.preventDefault();
                    x.onclick = e => {
                        e.stopPropagation();
                        if (kart.classList.contains("kilitli")) return;
                        secilen.splice(i, 1);
                        o.otomatik = false;
                        ciz();
                        durumTazele();
                    };
                    c.appendChild(x);
                    cipler.appendChild(c);
                });
                combo.giris.placeholder = secilen.length
                    ? "Sözlük ekle" : (a.placeholder || "");
            }
            function ekle(ad) {
                if (secilen.indexOf(ad) === -1) secilen.push(ad);
                combo.giris.value = "";
                o.otomatik = false;
                ciz();
                durumTazele();
            }
            kutu.addEventListener("mousedown", e => {
                if (combo.giris.disabled || e.target === combo.giris
                    || e.target.closest(".coklu-sil, .combo-ok, .combo-liste")) return;
                e.preventDefault();
                combo.giris.focus();
                combo.ciz(combo.giris.value);
            });
            combo.giris.addEventListener("click", () => {
                if (!combo.giris.disabled) combo.ciz(combo.giris.value);
            });
            combo.giris.addEventListener("keydown", e => {
                if (e.key === "Backspace" && !combo.giris.value && secilen.length) {
                    secilen.pop();
                    o.otomatik = false;
                    ciz();
                    durumTazele();
                }
            });
            o.kok = combo.kok;
            o.giris = combo.giris;
            o.isaretle = combo.isaretle;
            /* Yazılıp eklenmemiş metin varsa form gönderilmez. */
            o.gecerli = () => !combo.giris.value.trim();
            o.dolu = () => secilen.length > 0;
            o.deger = () => secilen.join(" + ");
            o.ata = liste => { secilen.splice(0, secilen.length, ...liste); ciz(); };
            ciz();
            return o;
        }
        const hedefListe = [];
        let hedefAlt = null;
        const tipBul = d => ((pr && pr.tipler) || []).find(t => t.deger === d) || null;
        if (pr) {
            const etk = elYap("div", "problem-etiket", pr.etiket || "Model Tipi");
            const y = elYap("span", "combo-zorunlu", "*");
            y.setAttribute("aria-hidden", "true");
            etk.appendChild(y);
            kart.appendChild(etk);
            const satir = elYap("div", "problem-secim");
            satir.setAttribute("role", "radiogroup");
            satir.setAttribute("aria-label", pr.etiket || "Model Tipi");
            (pr.tipler || []).forEach((t, i) => {
                const b = document.createElement("button");
                b.type = "button";
                b.className = "secenek problem-tip";
                b.setAttribute("role", "radio");
                b.appendChild(elYap("span", "secenek-rozet", String(i + 1)));
                const g = elYap("div", "secenek-govde");
                g.appendChild(elYap("div", "secenek-baslik", t.baslik));
                if (t.turkce) g.appendChild(elYap("div", "problem-turkce", t.turkce));
                g.appendChild(elYap("div", "secenek-aciklama", t.aciklama));
                b.appendChild(g);
                if (!t.hazir) {
                    b.classList.add("kapali");
                    b.disabled = true;
                    /* Etiket açıklamanın altında: sağda dursa metni daraltır. */
                    g.appendChild(elYap("span", "secenek-kapali", "Şu An Kapalı"));
                }
                const kutu = elYap("div", "problem-kutu");
                kutu.appendChild(b);
                if (t.bilgi) kutu.appendChild(bolmeBilgiSimgesi(t.bilgi,
                    t.baslik + (t.turkce ? " (" + t.turkce + ")" : "")));
                b.onclick = () => {
                    if (mesgul || !t.hazir || kart.classList.contains("kilitli")) return;
                    tipSec(t.deger, true);
                };
                tipDugmeleri.push({ b: b, t: t });
                satir.appendChild(kutu);
            });
            kart.appendChild(satir);
        }

        function tipSec(deger, kullanici) {
            const t = tipBul(deger);
            if (!t || !t.hazir) return;
            problem = deger;
            tipDugmeleri.forEach(x => {
                const sec = x.t.deger === deger;
                x.b.classList.toggle("secili", sec);
                x.b.setAttribute("aria-checked", sec ? "true" : "false");
            });
            hedefListe.length = 0;
            (t.hedef.secenekler || []).forEach(k => hedefListe.push(k));
            const hc = combolar.target;
            if (hc) {
                if (kullanici && hc.giris.value && hedefListe.indexOf(hc.deger()) === -1)
                    hc.giris.value = "";
                hc.giris.disabled = !!t.hedef.yok;
                if (t.hedef.yok) hc.giris.value = "";
                hc.isaretle();
            }
            if (hedefAlt) {
                metinYaz(hedefAlt, t.hedef["not"] || t.hedef.ipucu || "");
                hedefAlt.classList.toggle("alan-not-uyari", !!t.hedef["not"]);
            }
            durumTazele();
        }

        /* Kolon kaynakli alan varsa (hedef/kimlik/dönem) once kolon listesi
           hazirlanir: backend'in gonderdigi liste ya da /kolonlar ucu. */
        if (alanlar.some(a => (a.kaynak || "dataset") === "kolon"))
            kolonlariHazirla(alan);

        /* Durum gostergesi: kac alan dolu, kac alan bekleniyor.
           SAYIMA YALNIZ ZORUNLU ALANLAR GIRER. Düğmenin
           etkinligi yine BUTUN alanlarin gecerliligine bakar: opsiyonel
           alana gecersiz bir deger yazilmissa form yine kilitli kalmali. */
        function onerileriTazele() {
            eslesmeler.forEach(o => {
                const d = combolar[o.a.oneri_alani].deger();
                if (d !== o.kaynakDeger) {
                    o.kaynakDeger = d;
                    const varMi = ad => DATASET_DURUMU !== "hazir"
                        || DATASETLER.indexOf(ad) !== -1;
                    const liste = ((o.a.oneriler || {})[d] || []).filter(varMi);
                    if (!o.c.secilen.length || o.c.otomatik) {
                        o.c.ata(liste);
                        o.c.otomatik = liste.length > 0;
                    }
                }
                if (o.alt) metinYaz(o.alt, o.c.otomatik
                    ? (o.a.oneri_notu || "") : (o.a.ipucu || ""));
            });
        }

        function durumTazele() {
            if (kart.classList.contains("kilitli")) return;
            onerileriTazele();
            const anahtarlar = Object.keys(combolar);
            const zorunlular = anahtarlar.filter(k => zorunluAlan[k]);
            const sayilan = zorunlular.length ? zorunlular : anahtarlar;
            const dolu = sayilan.filter(k => combolar[k].dolu()).length;
            const tip = pr ? tipBul(problem) : null;
            onayBtn.disabled = anahtarlar.some(k => !combolar[k].gecerli())
                || (pr && !(tip && tip.hazir));
            /* Model tipi de zorunlu bir seçim: sayaca girer. */
            durumEl.textContent = pr
                ? secimDurumMetni(dolu + (problem ? 1 : 0), sayilan.length + 1)
                : secimDurumMetni(dolu, sayilan.length);
            /* Dolu ama GÖNDERİLMEMİŞ kart yeşil olmaz: yeşil "onaylandı" demek. */
            durumEl.classList.remove("hazir", "onayli");
        }

        alanlar.forEach(a => {
            /* Her alan kendi kaynagini kullanir: veri seti mi, kolon mu?
               ALAN BAZLI LISTE: a.secenekler geldiyse o alanda YALNIZCA
               o liste gosterilir. Hedef degisken 0/1 kolonlarla, kimlik
               kolonu tekrarsiz kolonlarla sinirli. */
            /* Model tipli kartta hedef alanı tipin listesini kullanır. */
            const hedefTipli = pr && a.ad === "target";
            if (hedefTipli) (a.secenekler || []).forEach(k => hedefListe.push(k));
            const combo = a.coklu ? cokluYap(a) : comboYap(a.etiket, durumTazele, a.deger, {
                kaynak: a.kaynak || "dataset",
                zorunlu: a.zorunlu,
                placeholder: a.placeholder,
                liste: hedefTipli ? hedefListe
                     : Array.isArray(a.secenekler) ? a.secenekler : undefined
            });
            if (hedefTipli && !problem) combo.giris.disabled = true;
            combolar[a.ad] = combo;
            zorunluAlan[a.ad] = (a.zorunlu !== false);
            govde.appendChild(combo.kok);

            /* Alanin altindaki tek satir: listenin neye gore daraltildigi
               (ipucu) ya da daraltilamadiysa NEDENI (not). Kullanici
               listede aradigi kolonu bulamayinca bunu okumali. */
            const altMetin = tireSade(a["not"] || a.ipucu || "");
            if (altMetin) {
                const alt = elYap("div",
                    "alan-not" + (a["not"] ? " alan-not-uyari" : ""), altMetin);
                /* NOT AYRINTISI "i" SİMGESİNDE. Kısa not ("Dönem kolonu
                   bulunamadı.") yerinde kalır; kolon kolon nedenler
                   simgenin üzerine gelince açılır. */
                const maddeler = Array.isArray(a.not_maddeler) ? a.not_maddeler : [];
                if (a["not"] && maddeler.length) {
                    alt.appendChild(document.createTextNode(" "));
                    alt.appendChild(bolmeBilgiSimgesi(
                        maddeler.map(m => "• " + String(m)).join("\n"),
                        "Neden seçilemiyor"));
                }
                /* ALANIN AÇIKLAMASI "i" SİMGESİNDE (01.4'teki gibi). */
                if (a.bilgi) {
                    alt.appendChild(document.createTextNode(" "));
                    alt.appendChild(bolmeBilgiSimgesi(tireSade(a.bilgi),
                        tireSade(a.etiket || "")));
                }
                combo.kok.appendChild(alt);
                if (hedefTipli) hedefAlt = alt;
            }
        });

        /* EŞLEŞEN SÖZLÜK (Baz Sözlük). "oneriler", kaynak alanın (Baz
           Veri Seti) değerine göre o veri setinin en son eşlendiği
           sözlükleri taşır. Veri seti değişince bunlar seçili gelir; alan
           boşsa ya da içindekiler de kendiliğinden gelmişse. Kullanıcının
           eklediği ya da çıkardığı seçim ezilmez. Kendiliğinden
           seçildiğinde alanın altındaki satır bunu söyler. Projede artık
           olmayan tablo seçilmez; açılışta dolu gelen seçime dokunulmaz. */
        eslesmeler = alanlar
            .filter(a => a.coklu && a.oneri_alani && a.oneriler
                         && combolar[a.ad] && combolar[a.oneri_alani])
            .map(a => ({ a: a, c: combolar[a.ad],
                         kaynakDeger: combolar[a.oneri_alani].deger(),
                         alt: combolar[a.ad].kok.querySelector(".alan-not") }));

        kart.appendChild(govde);
        if (pr && problem) tipSec(problem, false);

        onayBtn.onclick = () => {
            if (mesgul || onayBtn.disabled) return;
            let metin = (alan.sablon || "").replace("{problem}", problem);
            Object.keys(combolar).forEach(k => {
                const v = combolar[k].deger();
                if (!combolar[k].coklu) combolar[k].giris.value = v;
                /* Boş opsiyonel alan anahtar kelimesiyle birlikte düşer
                   ("segment {segment}" -> ""): bir sonraki anahtar kelime
                   değer sanılmasın. */
                /* bos_deger: boş alan yerine yazılan değer (kaynak sözlük
                   formu: sıralı listede boş alan "-" ile yer tutar). */
                metin = v ? metin.replace("{" + k + "}", v)
                          : (alan.bos_deger !== undefined
                             ? metin.replace("{" + k + "}", alan.bos_deger)
                             : metin.replace(new RegExp("\\S+\\s*\\{" + k + "\\}"), ""));
            });
            metin = metin.replace(/\s+/g, " ").trim();
            kartiKilitle(true);
            Object.keys(combolar).forEach(k => { combolar[k].giris.disabled = true; });

            /* Hata olursa form ESKI ACIK haline donsun */
            geriAlKilit = () => {
                kilidiAc();
                Object.keys(combolar).forEach(k => { combolar[k].giris.disabled = false; });
                tipDugmeleri.forEach(x => { x.b.disabled = !x.t.hazir; });
                if (pr && problem) tipSec(problem, false);
                durumTazele();
            };
            gonderimiKaydet(geriAlKilit);

            gonder(metin, false);
        };

        durumTazele();
        kart.appendChild(onayBtn);
    }

    (adimKabiAl(blok) || sohbetEl).appendChild(kart);
    rozetiBasligaTasi(blok, durumEl);
    sohbetKaydir();

    /* GECMISTEN YENIDEN CIZIM: kart kilitli acilir. Adim zaten
       tamamlandi; kullanici degeri degistirecekse Geri Dön'e basar.
       Odak da verilmez, sayfa eski bir bloga atlamamali. */
    if (blok && blok.kilit) { kartiKilitle(false); return; }
    yeniOdak = kart.querySelector(".combo-giris") || kart.querySelector(".secim-onay");
}


/* ==================== Yanıtı ekrana uygula ==================== */
/* /karsilama, /mesaj ve /sifirla ayni govdeyi dondurur. */
function yanitUygula(d, metin) {
    /* Kaynak Tablolar sayfası açıkken akış başka bir yoldan değiştiyse (iş akışından geri dönüş gibi)
       sayfa kapanır; gelen adım yine o sayfaysa kartı onu yeniden açar. */
    if (KAYNAK_SAYFA_ACIK) KAYNAK_SAYFA_ACIK.kapat();
    const hataMi = typeof metin === "string" && metin.startsWith("HATA:");
    yeniOdak = null;
    sonYanitMetni = metin;

    /* GERİ DÖNÜŞTE TRANSKRİPTİ GERİ SAR. Yanıt başarılıysa dönülen
       adımın bloğu ve sonrası silinir; hemen altta o adımın taze hâli
       çizilir, yani blok eski yerinde kalır. Hatada dokunulmaz:
       yarım kalmış bir işlem yüzünden geçmiş silinmemeli. */
    if (geriHedefi && !hataMi) transkriptiKirp(geriHedefi);
    geriHedefi = null;
    /* FAZ LİSTESİ BLOKLARDAN ÖNCE. Mod seçilince adım listesi değişiyor;
*/
    if (d.fazlar) fazlariYukle(d.fazlar);
    /* Secili veri setinin adi bu iki govdeden okunuyor; kolon kaynakli
       form cizilmeden ONCE guncellenmeli. */
    if (d.ozet)  SON_OZET  = d.ozet;
    if (d.detay) SON_DETAY = d.detay;
    /* BOS METIN BALON ACMAZ. Bir adim yalnizca form/kart gonderiyorsa
       (metin "") Kullanıcı o noktada ekranda henüz konuşmamış da olabiliyor
       (kart tıklaması sessiz gidiyor), o yüzden akış kesintisiz devam
       ediyormuş gibi görünmeli.
       Hata metni HER ZAMAN balon açar: hatanın görünmemesi en kötüsü. */
    /* BLOK BILGISI. Onay bekleyen ve kendi formu olmayan metin blogu
       kendi Onayla/Değiştir düğmelerini taşır; her blok da sağ üstünde
       o adıma dönen Geri Dön'ü taşır. Hata balonu blok olmaz: bir adımın
       kararı değil, bir arıza bildirimi. */
    const kartKendiSoruyor = !!(d.secim_alani
        && KENDI_DUGMELI_KARTLAR.indexOf(d.secim_alani.tip) !== -1);
    const blok = hataMi ? null : {
        adim: d.adim_anahtari || "",
        baslik: d.adim_baslik || "",
        /* BLOK GRUBU: ardışık adımlar tek blokta, alt başlıklarla
           (bkz. grupKabiAl). */
        grup: d.grup_anahtari || "",
        grup_baslik: d.grup_baslik || "",
        /* Her blokta Geri Dön, ilk adım dahil: "Çalışma Başlangıcı"na
           dönmek çalışma modunu değiştirmek demek, kapatılmamalı. */
        geri: true,
        onay: d.bekleyen === "onay" && !kartKendiSoruyor
    };

    /* TEK KAP, TEK BAŞLIK. Bir yanıt hem metin hem kart taşıyabiliyor
       (ör. tanımlar uyarıları + sözlük teyidi kartı) ve bir ADIM birden
       fazla yanıt üretebiliyor (seçim formu, sonra doğrulama kartı).
       Hepsi o adımın TEK bloğuna girer; başlık ve Geri Dön blokta bir
       kez durur (bkz. adimKabiAl). */
    const metinBlok = blok;

    /* BLOK, METİN OLMASA DA KURULUR.
       Adım metin döndürmeyebilir (ekranda zaten kendini anlatan bir
       kart ya da seçenek takımı var).
       Metin yoksa boş gövdeli blok kurulur; seçenekler onun içine
       girer (secenekEkle son .balon-sutun'u arar). */
    /* BİTEN ADIMIN METNİ KENDİ BLOĞUNA. Bir tur ilerlerken dönen metin
       iki parçadır: biten adımın özeti ve yeni adımın giriş metni.
       Arka uç ayrımı gövdede gönderiyor (backend: govde
       ["tamamlanan"]); metin burada kendi adımının bloğuna düşüyor. */
    /* Bir turda birden fazla adım bitebilir (bölme → profil → SFA →
       aralık kartı, onaysız zincir): her birinin metni kendi bloğuna. */
    const bitenler = (d.tamamlananlar && d.tamamlananlar.length)
        ? d.tamamlananlar : (d.tamamlanan ? [d.tamamlanan] : []);
    if (d.gunluk_not) ntGunlukDegisti(d.gunluk_not, d.gunluk_ek);     /* (onaylanan adım çalışmanın günlük notuna yazıldı) */
    if (!hataMi) bitenler.forEach(t => {
        if (!t || !t.adim || !(t.metin || "").trim()) return;
        const tAdim = DUZ_ADIMLAR[(adimSirasiHaritasi() || {})[t.adim]] || {};
        const tBlok = {
            adim: t.adim,
            baslik: t.baslik || tAdim.baslik || "",
            grup: tAdim.grup || "", grup_baslik: tAdim.grup_baslik || "",
            onay: false
        };
        balonEkle("bot", t.metin, false, tBlok);
        /* Biten adımın kartı kendi bloğunda: 02.1 Veri Profili; önceki
           onaylı kontrolle kendiliğinden onaylanan 01.2.4 adımında
           uygulanan kararlar (kilitli, salt okunur). */
        if (t.secim_alani)
            secimAlaniEkle(t.secim_alani, t.secim_alani.onceki
                ? Object.assign({}, tBlok, { kilit: true }) : tBlok);
    });

    const seceneklerVar = !!(d.secenekler && d.secenekler.length);
    const metinVar = hataMi
        || (typeof metin === "string" && metin.trim() !== "");

    if (metinVar) {
        balonEkle("bot", metin, hataMi, metinBlok);
    } else if (metinBlok && (metinBlok.onay || seceneklerVar)) {
        /* Metin yok ama düğme ya da seçenek var: blok yine kurulur,
           yoksa seçenekler başlıksız ve Geri Dön'süz kalır.

           KAP NULL OLABİLİR: gövde `adim_anahtari` taşımıyorsa (eski
           arka uç, hata yolu) adım bloğu kurulamaz. O zaman düğmeler
           sade bir satıra konur. */
        const kap = adimKabiAl(metinBlok)
            || balonEkle("bot", "", false, null).querySelector(".balon-sutun");
        if (metinBlok.onay && kap) blokOnayEkle(kap);
    }
    secenekEkle(d.secenekler);          // balon varsa ayni kutuya girer
    secimAlaniEkle(d.secim_alani, blok);
    if (typeof d.tur_no === "number") TUR_NO = Math.max(TUR_NO, d.tur_no);

    if (d.mod !== undefined) aktifMod = d.mod;
    if (d.adim_no !== undefined) {
        aktifAdim = d.adim_no;
        blokDurumPlanla();
        aktifFaziAc();
    }
    fazlariCiz();

    /* Sohbet kutusu: kart/form ekrandayken KILITLI. Kullanıcı o anda
       bir cümle yazmıyor, bir form dolduruyor. */
    kutuGuncelle(d.bekleyen);
    /* Panelin altindaki teyit dugmesi: yalniz adim "teyit" ve
       bekleyen "girdi" iken gorunur. */
    teyitPanelGuncelle(d.secim_alani, d.bekleyen);
    analizGuncelle(d.analiz);
    /* Sağ blok: kararı blokta verilen adımda (SFA) kendiliğinden genişler,
       adım geçince şeride döner. */
    if (!hataMi) analizOtoGuncelle(d.secim_alani, d.adim_anahtari, d.bekleyen);
    ozetGuncelle(d.ozet);
}


/* ==================== Gönderme ==================== */
function kilitle(durum) {
    mesgul = durum;
    blokDurumPlanla();
    gonderEl.disabled = durum;
    /* Blokların içindeki düğmeler: istek uçuştayken hepsi pasif.
       Tek bir şerit yerine ekranda birden fazla blok olabiliyor. */
    sohbetEl.querySelectorAll(".blok-dugmeler button, .blok-geri")
            .forEach(b => { b.disabled = durum; });
    /* Sol paneldeki adım bağlantıları da istek uçuştayken pasif. */
    fazEl.querySelectorAll(".adim-git").forEach(b => { b.disabled = durum; });
}

/* Gönderilen form kartının sonucu. AYNI ADIM hâlâ girdi bekliyorsa
   sunucu girdiyi REDDETTİ: yeni bir form geliyorsa eski kart (ve
   başlıktaki rozeti) kaldırılır, yenisi uyarıyla birlikte yerine
   çizilir; form gelmiyorsa eski kart yeniden açılır. Aksi halde girdi
   kabul edildi: rozet "✓ Girdiler Onaylandı" olur. */
/* Döndürdüğü işlev yanıt ÇİZİLDİKTEN SONRA çağrılır. Ret uyarısı o
   anda ekrana geliyor; "red-uyari" işareti alır ki girdi sonunda kabul
   edilince onaylanmış bölümde "onaylanmadı" yazısı kalmasın. */
function gonderimSonucu(g, d) {
    const kap = g.kart.parentElement;
    const reddedildi = d && d.bekleyen === "girdi" && d.adim_anahtari === g.adim;
    if (reddedildi) {
        /* ÖNCEKİ RET UYARISI KALKAR. Geçerli olan
           yalnızca son denemenin uyarısı. */
        if (kap) kap.querySelectorAll(":scope > .balon.red-uyari").forEach(b => b.remove());
        const onceki = new Set(kap ? kap.querySelectorAll(":scope > .balon") : []);
        if (d.secim_alani) {
            try { g.durumEl.remove(); g.kart.remove(); } catch (e) { /* yok say */ }
            (g.ekler || []).forEach(el => {
                try { el.remove(); } catch (e) { /* yok say */ }
            });
        } else {
            try { g.geriAl(); } catch (e) { /* yok say */ }
        }
        return () => {
            if (!kap) return;
            kap.querySelectorAll(":scope > .balon").forEach(b => {
                if (!onceki.has(b)) b.classList.add("red-uyari");
            });
        };
    }
    g.durumEl.textContent = SECIM_HAZIR;
    g.durumEl.classList.add("hazir", "onayli");
    if (kap) kap.querySelectorAll(":scope > .balon.red-uyari").forEach(b => b.remove());
    blokDurumPlanla();
    return null;
}

/* Hata/iptal yolunda: tiklanan kart grubunu ve secim kartini eski haline dondur */
function kartlariGeriAl() {
    if (!geriAlKilit) return;
    try { geriAlKilit(); } catch (e) { /* kart ekrandan kalkmis olabilir */ }
    geriAlKilit = null;
}

function istegiIptalEt(neden) {
    bekleyenGonderim = null;
    if (!istekKontrol) return;
    istekDurumu = neden || "iptal";
    try { istekKontrol.abort(); } catch (e) { /* yok say */ }
}

/* Timeout/iptal sonrasi sunucudaki gercek durumu okur: tur numarasi
   eslenir, adim sunucuda tamamlandiysa sonucu ekrana yansitir. */
function sunucudanTazele() {
    return fetch(getWebAppBackendUrl("durum")
                 + "?oturum_id=" + encodeURIComponent(OTURUM_ID))
        .then(r => r.json())
        .then(d => {
            if (!d || d.var !== true) return false;
            if (typeof d.tur_no === "number") TUR_NO = Math.max(TUR_NO, d.tur_no);
            const metin = d.metin || d.cevap;
            if (metin && metin !== sonYanitMetni) {
                yanitUygula(d, metin);
                return true;
            }
            return false;
        })
        .catch(() => false);
}

/* Sonuç artan aralıklarla yoklanır, toplam ~50 saniye.
   Yeni bir sonuç gelirse balon KALDIRILIR - yerini gerçek yanıt alır.
   Gelmezse balon ne olduğunu açıkça yazar; "kontrol ediliyor" diye
   asılı kalmaz. */
const YOKLAMA_ARALIKLARI = [1200, 2500, 4000, 7000, 11000, 15000];

/* UZUN İŞLER. Kısa aralıklar bitince
   yoklama DURMAZ: iş bitene kadar 20 saniyede bir, en fazla 3 saat
   (sunucudaki iş süresi sınırıyla aynı: amp_is_sure) sürer. */
const UZUN_YOKLAMA_ARALIGI = 20000;
const UZUN_YOKLAMA_SURESI = 3 * 60 * 60 * 1000;

function durumuYokla(satir, onEk) {
    if (!satir) return;
    let i = 0;
    const baslangic = Date.now();
    /* Hata balonunun metin tasiyicisi .balon.hata (bkz.
       balonIcerikYap); textContent ile yaziliyor. */
    const yaz = (metin) => {
        const govde = satir.querySelector(".balon") || satir;
        metinYaz(govde, metin);
    };
    const tur = () => {
        /* Kullanıcı yeni bir istek başlattıysa yoklama BİTER: sunucunun
           eski durumunu ekrana basmak, yeni isteğin yanıtını ezerdi. */
        if (mesgul) { satir.remove(); return; }
        sunucudanTazele().then(yeni => {
            if (yeni) { satir.remove(); return; }   // gerçek yanıt geldi
            const gecen = Date.now() - baslangic;
            if (i >= YOKLAMA_ARALIKLARI.length) {
                if (gecen > UZUN_YOKLAMA_SURESI) {
                    yaz(onEk + " 3 saat içinde sonuç gelmedi. Sayfayı "
                        + "yenilediğinizde güncel durum yüklenir - adım İKİ KEZ "
                        + "uygulanmaz.");
                    return;
                }
                yaz("İşlem sürüyor · " + sureBicim(Math.round(
                        (gecen + ISTEK_ZAMAN_ASIMI) / 1000))
                    + ". Büyük veride Spark işi dakikalar sürebilir; bittiğinde "
                    + "sonuç kendiliğinden gelecek, bu sayfayı açık tutmanız yeterli.");
                setTimeout(tur, UZUN_YOKLAMA_ARALIGI);
                return;
            }
            setTimeout(tur, YOKLAMA_ARALIKLARI[i++]);
        });
    };
    tur();
}

/* ekGovde: kartin urettigi YAPILANDIRILMIS karar (ornegin girdi
   dogrulama ekraninin "dogrulama" alani). Sablon metniyle tasinamayan
   secimler gövdeye ayri bir alan olarak giriyor; gövde gelmezse backend
   varsayilan isleme donuyor, eski istemciler kirilmiyor. */
function gonder(metinDisaridan, etiket, ekGovde) {
    if (mesgul) return;
    const metin = (metinDisaridan || kutuEl.value).trim();
    if (!metin) return;

    sayfaAc("calisma");
    /* etiket === false: kart tiklamasi. Ekranda kullanici balonu
       BASILMIYOR. */
    const sessiz = (etiket === false);
    kaydirmaBaslat();
    if (!sessiz) balonEkle("kullanici", etiket || metin);
    kutuEl.value = "";
    kutuEl.style.height = "auto";
    kilitle(true);
    
    /* Tur numarasi yanit gelmeden ARTMAZ: timeout sonrasi ayni tur tekrar
       gonderilirse backend adimi tekrar uygulamaz, kayitli yaniti doner. */
    const tur = TUR_NO + 1;

    const kontrol = new AbortController();
    istekKontrol = kontrol;
    istekDurumu = "";
    const zamanlayici = setTimeout(() => istegiIptalEt("zamanasimi"),
                                   ISTEK_ZAMAN_ASIMI);
    const gosterge = calismaGostergesi(() => istegiIptalEt("iptal"));

    const govde = { oturum_id: OTURUM_ID, mesaj: metin, tur_no: tur,
                    sessiz: sessiz };
    if (ekGovde) Object.assign(govde, ekGovde);
    /* Geri dönüş mü? Yanıt GELİNCE transkript bu adımdan kırpılacak.
       Şimdi kırpılmıyor: istek hata verirse kullanıcının geçmişini
       silmiş oluruz ve geri getirecek bir şey kalmaz. */
    geriHedefi = (ekGovde && ekGovde.adim) || null;

    fetch(getWebAppBackendUrl("mesaj"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(govde),
        signal: kontrol.signal
    })
    .then(r => r.json())
    .then(d => {
        gosterge.kaldir();
        /* Backend yapilandirilmis hata dondurduyse (HTTP 200 + "HATA:")
           ekranda yeni kart gelmez: tiklanan kartlari geri acmak SART. */
        const hataMi = !!d && (d.hata === true
            || (typeof d.cevap === "string" && d.cevap.startsWith("HATA:")));
        const gonderim = bekleyenGonderim;
        bekleyenGonderim = null;
        if (hataMi) kartlariGeriAl();
        else geriAlKilit = null;        // yanit geldi: eski kartlara donulmeyecek
        const sonra = (gonderim && !hataMi) ? gonderimSonucu(gonderim, d) : null;
        yanitUygula(d, d.cevap);
        if (sonra) sonra();
    })
    .catch(e => {
        gosterge.kaldir();
        bekleyenGonderim = null;
        if (istekDurumu === "sifirla") return;   // sifirlama ekrani zaten kuruyor
        kartlariGeriAl();

        if (istekDurumu === "zamanasimi") {
            durumuYokla(balonEkle("bot",
                "İşlem sürüyor · " + sureBicim(Math.round(ISTEK_ZAMAN_ASIMI / 1000))
                + ". Sonucu bekliyorum", false),
                "İşlem " + sureBicim(Math.round(ISTEK_ZAMAN_ASIMI / 1000))
                + " içinde yanıt vermedi.");
        } else if (istekDurumu === "iptal") {
            durumuYokla(balonEkle("bot",
                "İsteği iptal ettiniz. Sunucudaki işlem sürüyor olabilir; "
                + "sonucu bekliyorum", true),
                "İsteği iptal ettiniz.");
        } else {
            balonEkle("bot",
                "Bağlantı hatası: " + e + "\n\nSayfayı yenilediğinizde çalışma "
                + "kaldığı yerden yüklenir.", true);
        }
    })
    .finally(() => {
        clearTimeout(zamanlayici);
        const sifirlaniyor = (istekDurumu === "sifirla");
        istekDurumu = "";
        if (istekKontrol === kontrol) istekKontrol = null;
        if (sifirlaniyor) return;       // kilidi sifirlama akisi yonetiyor
        kilitle(false);
        /* Yeni bir kart/form geldiyse odak oraya; yoksa yazi kutusuna.
           ISTISNA: kullanici analiz panelinde (feature tablosunun arama
           kutusunda) yaziyorsa odak ALINMAZ: her yanit imleci sohbete
           cekerse kolon aranamaz. */
        const analizdeYaziyor = analizPanel
            && analizPanel.contains(document.activeElement);
        if (yeniOdak && document.contains(yeniOdak)) {
            
            try { yeniOdak.focus({ preventScroll: true }); }
            catch (err) { kutuEl.focus({ preventScroll: true }); }
        } else if (!analizdeYaziyor) {
            kutuEl.focus({ preventScroll: true });
        }
        yeniOdak = null;
    });
}

/* Sohbete sessiz bir ayrac
   (aksiyon izi) dusuyor - bu bir balon degil, ince bir ayrac satiri. */
const AKSIYON_IZLERI = {
    onayla:   "✓ Onaylandı",
    degistir: "Değiştir Seçildi",
    geri:     "Geri Dönüldü"
};

function aksiyonIziEkle(metin) {
    const iz = document.createElement("div");
    iz.className = "aksiyon-izi";
    const yazi = document.createElement("span");
    metinYaz(yazi, metin);
    iz.appendChild(yazi);
    sohbetEl.appendChild(iz);
    sohbetKaydir();
    return iz;
}

gonderEl.onclick = () => gonder();

kutuEl.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); gonder(); }
});
kutuEl.addEventListener("input", () => {
    kutuEl.style.height = "auto";
    kutuEl.style.height = Math.min(kutuEl.scrollHeight, 96) + "px";
});


/* ==================== Karşılama ==================== */
/* Backend kayitli oturumu bulursa sohbet gecmisiyle birlikte devam eder;
   F5 saatlerce suren calismayi silmez. */
/* Kart govdesi saklanamamis (boyut siniri) bir adim icin son care. */
const GECILEN_ADIM_NOTU =
    "Bu adım tamamlandı. Kararı değiştirmek için sağ üstteki Geri Dön.";

/* Kullanicinin GECTIGI her adim icin blok kurar ve o adimin EKRANINI
   BIREBIR yeniden cizer: metni, secenek kartlari, formu ve doldurdugu
   degerler. Arka uc her turda cizilen kart govdesini transkripte de
   yaziyor (backend._gecmise_ekle), formun degerleri de adim biterken
   dolu haliyle guncelleniyor (backend._formu_doldur). Burada ayni
   cizim fonksiyonlari KILITLI olarak calistirilir: gorunum canli
   akistakiyle ayni, ama tiklanacak bir sey yok — adim tamamlandi,
   degistirmek icin Geri Dön var. */
function gecilenBloklariCiz(liste) {
    const satirlar = {};             // adim anahtari -> o adima ait kayitlar
    liste.forEach(g => {
        if (g.rol !== "bot" || !g.adim) return;
        (satirlar[g.adim] = satirlar[g.adim] || []).push(g);
    });

    const cizilen = {};
    for (let i = 0; i < aktifAdim; i++) {
        const a = DUZ_ADIMLAR[i];
        if (!a || !a.anahtar) continue;
        const blok = { adim: a.anahtar, baslik: a.baslik || "",
                       grup: a.grup || "", grup_baslik: a.grup_baslik || "",
                       onay: false, kilit: true };
        let birSey = false;
        (satirlar[a.anahtar] || []).forEach(g => {
            if (typeof g.metin === "string" && g.metin.trim()) {
                balonEkle("bot", g.metin, false, blok);
                birSey = true;
            }
            const e = g.ekran;
            if (!e) return;
            const kartlar = e.secenekler || [];
            if (kartlar.length || e.secim_alani) {
                adimKabiAl(blok);           // kap hazir olsun: kartlar oraya
                if (kartlar.length) secenekEkle(kartlar, true, e.secili);
                if (e.secim_alani) secimAlaniEkle(e.secim_alani, blok);
                birSey = true;
            }
        });
        if (!birSey) balonEkle("bot", GECILEN_ADIM_NOTU, false, blok);
        cizilen[a.anahtar] = true;
    }
    return cizilen;
}

/* REDDEDİLMİŞ FORMLAR GEÇMİŞTEN ÇİZİLMEZ. Girdi reddedilince aynı adım
   aynı formu (aynı başlıkla) yeniden gönderiyor. Aynı adımda aynı başlıklı daha yeni bir
   form varsa eskisinin kartı düşülür; uyarı metni yerinde kalır. */
function reddedilenFormlariAyikla(liste) {
    const baslik = g => (g && g.rol === "bot" && g.adim && g.ekran
                         && g.ekran.secim_alani && g.ekran.secim_alani.tip === "form")
        ? g.adim + "\u0000" + (g.ekran.secim_alani.baslik || "") : null;
    const sonra = new Set();
    for (let i = liste.length - 1; i >= 0; i--) {
        const b = baslik(liste[i]);
        if (!b) continue;
        if (sonra.has(b)) {
            const ekran = Object.assign({}, liste[i].ekran);
            delete ekran.secim_alani;
            liste[i] = Object.assign({}, liste[i], { ekran: ekran });
        } else {
            sonra.add(b);
        }
    }
    return liste;
}

/* ESKİ KARAR KARTLARI ÇİZİLMEZ. Aynı adımın kartı birden fazla kez
   gönderilebilir (adıma Geri Dön, onayda hata, soru turu). Onayla
   yalnız SONUNCUSU verilen kararlarla güncellenir (backend
   _biten_adimi_guncelle); öncekiler ilk hâlinde kalır ve yenilemede
   kararlar kaydolmamış gibi görünürdü. Aynı adımda aynı türden daha yeni
   bir karar kartı varsa eskisinin kartı düşülür; metni yerinde kalır. */
const KARAR_KART_BOLUMLERI = ["tanimsiz", "kontrol", "cikar", "birlesim", "donem", "parca",
                              "aciklama_duzen", "kolon_ad"];
function eskiKararKartlariniAyikla(liste) {
    const anahtar = g => {
        const a = g && g.rol === "bot" && g.adim && g.ekran && g.ekran.secim_alani;
        if (!a || a.tip !== "dogrulama") return null;
        return g.adim + "\u0000" + (a.adim || "") + "\u0000"
            + KARAR_KART_BOLUMLERI.filter(k => a[k]).join(",");
    };
    const sonra = new Set();
    for (let i = liste.length - 1; i >= 0; i--) {
        const k = anahtar(liste[i]);
        if (!k) continue;
        if (sonra.has(k)) {
            const ekran = Object.assign({}, liste[i].ekran);
            delete ekran.secim_alani;
            liste[i] = Object.assign({}, liste[i], { ekran: ekran });
        } else sonra.add(k);
    }
    return liste;
}

function gecmisiCiz(gecmis, sonMetin) {
    const liste = eskiKararKartlariniAyikla(reddedilenFormlariAyikla((gecmis || []).slice()));

    /* AKTIF ADIMIN SON EKRANI canli ciziliyor (yanitUygula); gecmisten
       ikinci kez cizilmemeli. Ondan ONCEKI ekranlari ise gecmisten
       gelmeli: bir adim birden fazla ekran uretebiliyor (once veri
       seti formu, sonra girdi dogrulama karti) ve canli yanit yalnizca
       SONUNCUSUNU tasiyor. */
    const aktifAnahtar = (DUZ_ADIMLAR[aktifAdim] || {}).anahtar || "";
    let sonAktif = -1;
    for (let i = liste.length - 1; i >= 0; i--) {
        if (liste[i].rol === "bot" && liste[i].adim === aktifAnahtar) {
            sonAktif = i; break;
        }
    }
    if (sonAktif < 0) {
        const s = liste[liste.length - 1];
        if (s && s.rol === "bot" && s.metin === sonMetin)
            sonAktif = liste.length - 1;
    }

    /* Once GECILMIS adimlarin bloklari, adim sirasina gore. Geri kalan
       kayitlar (kullanici satirlari, aktif adimin onceki ekranlari)
       altina eklenir. */
    const cizilen = gecilenBloklariCiz(liste);

    liste.forEach((g, i) => {
        if (i === sonAktif) return;                     // canli cizilecek
        const hataMi = typeof g.metin === "string" && g.metin.startsWith("HATA:");
        if (g.rol === "bot" && g.adim && cizilen[g.adim]) return;   // yukarida
        /* GECMISTEKI BLOK DA GERI DON TASIR. Kullanıcının en çok geri
           dönmek isteyeceği blok, transkriptte yukarıda kalan eski
           blok; backend adım anahtarını bu yüzden geçmişe de yazıyor
           (backend._gecmise_ekle). Onay düğmesi YOK: o karar verilmiş,
           yeniden onaylanacak bir şey kalmadı. Kart KILITLI: bu ekranın
           kararı verilmiş, sonraki ekran onun üzerine geldi. */
        const gAdim = DUZ_ADIMLAR[(adimSirasiHaritasi() || {})[g.adim]] || {};
        const gBlok = (g.rol === "bot" && g.adim)
            ? { adim: g.adim, baslik: g.adim_baslik || gAdim.baslik || "",
                grup: gAdim.grup || "", grup_baslik: gAdim.grup_baslik || "",
                onay: false, kilit: true }
            : null;
        /* Bos metinli kayit balon acmaz (yalniz kart gonderen adimlar);
           F5 sonrasi ekran canli akistan farkli gorunmemeli. */
        if (hataMi || (typeof g.metin === "string" && g.metin.trim())) {
            balonEkle(g.rol === "kullanici" ? "kullanici" : "bot", g.metin,
                      hataMi, gBlok);
        }
        const e = gBlok && g.ekran;
        if (e && ((e.secenekler || []).length || e.secim_alani)) {
            adimKabiAl(gBlok);              // kap hazir olsun: kartlar oraya
            if ((e.secenekler || []).length)
                secenekEkle(e.secenekler, true, e.secili);
            if (e.secim_alani) secimAlaniEkle(e.secim_alani, gBlok);
        }
    });
}

/* Turkce tarih: gg.aa.yyyy ss:dd. Gecersiz/boş tarihte satir atlanir. */
function tarihBicim(iso) {
    if (!iso) return "";
    const t = new Date(iso);
    if (isNaN(t.getTime())) return "";
    const iki = n => (n < 10 ? "0" : "") + n;
    return iki(t.getDate()) + "." + iki(t.getMonth() + 1) + "." + t.getFullYear()
        + " " + iki(t.getHours()) + ":" + iki(t.getMinutes());
}

/* "Kaldigi yerden yuklendi" mesaji: nereden yuklendigi ve nasil
   sifirlanacagi acikca yazilir. devam_bilgi yoksa kisa mesaj kalir. */
/* ÇALIŞMANIN EKRANDAKİ ADI: kayıtlarda «v7» diye duran çalışma ekranda «Çalışma 7» yazar (kopyada: «Çalışma 7
   (Çalışma 3 kopyası)»). Kimlik (v7) değişmez; yalnız gösterim. */
function calismaAdiYaz(metin) {
    return String(metin === null || metin === undefined ? "" : metin).replace(/(^|[^A-Za-z0-9_])v(\d{1,6})(?![A-Za-z0-9_])/g, "$1Çalışma $2");
}
function devamMetni(bilgi) {
    const bas = "**" + (bilgi && bilgi.ad ? calismaAdiYaz(bilgi.ad) : "Önceki çalışmanız")
        + " kaldığı yerden yüklendi.**";
    if (!bilgi) return bas;

    const parcalar = [];
    const zaman = tarihBicim(bilgi.zaman);
    if (zaman) parcalar.push("Son işlem: " + zaman);

    const adimNo = bilgi.adim_no;
    if (bilgi.faz_no && bilgi.adim) {
        /* Faz içi sıra, Arşiv satırıyla aynı biçimde. */
        parcalar.push(bilgi.faz_no + " " + tireSade(bilgi.faz_baslik || "")
                      + " · " + numarali(bilgi.adim_kodu, bilgi.adim));
    } else if (adimNo !== undefined && adimNo !== null && bilgi.toplam) {
        parcalar.push("Adım " + adimNo + "/" + bilgi.toplam
                      + (bilgi.adim ? " - " + tireSade(bilgi.adim) : ""));
    } else if (bilgi.adim) {
        parcalar.push(tireSade(bilgi.adim));
    }
    if (bilgi.veri_seti) parcalar.push("Veri seti: " + tireSade(bilgi.veri_seti));

    const satirlar = [bas];
    if (parcalar.length) satirlar.push(parcalar.join(" · "));
    satirlar.push("Çalışma, Dataiku'daki " + HAFIZA_KLASORU + " klasöründe sizin "
                  + "kullanıcı adınıza kayıtlı. Sıfırdan başlamak için sol "
                  + "alttaki **" + YENI_CALISMA_ETIKETI + "** düğmesini kullanın; "
                  + "bu çalışma silinmez, **" + CALISMALARIM_ETIKETI
                  + "** listesinden geri açılır.");
    return satirlar.join("\n");
}

/* Çalışmayı açar: ilk yüklemede ve "Arşiv"dan seçimde AYNI yol.
   kimlik verilirse o çalışma, verilmezse kayıtlı/en son çalışma. */
function calismaAc(kimlik) {
    return fetch(getWebAppBackendUrl("karsilama")
      + "?oturum_id=" + encodeURIComponent(kimlik || OTURUM_ID))
    .then(r => r.json())
    .then(d => {
        oturumAyarla(d.calisma_id);
        const metin = d.metin || d.cevap;
        if (d.devam) {
            /* ADIM LISTESI GECMISTEN ONCE YUKLENIR. gecmisiCiz, gecilmis
               adimlarin bloklarini DUZ_ADIMLAR ve aktifAdim uzerinden
               kuruyor. */
            if (d.fazlar) fazlariYukle(d.fazlar);
            if (d.adim_no !== undefined) aktifAdim = d.adim_no;
            // Bilgi satiri en ustte; kartlar son yanitin altinda kalsin.
            // BALON DEGIL, sistem seridi: bunu asistan degil uygulama
            // soyluyor (bkz. sistemNotuEkle).
            sistemNotuEkle(devamMetni(d.devam_bilgi));
            gecmisiCiz(d.gecmis, metin);
        }
        yanitUygula(d, metin);
        adimNotlariYukle();          /* adım başlıklarındaki «Not» düğmelerinin sayıları */
    })
    .catch(e => {
        balonEkle("bot", "Bağlantı hatası: " + e, true);
    });
}


/* ==================== Yeni oturum ==================== */
/* Tum calismayi silen bir islem: sohbet icinde onay kartiyla sorulur.
   native confirm() KULLANILMIYOR - Dataiku iframe'inde akisi bloklar. */
/* Ekrandaki çalışmaya ait her şeyi temizler: Yeni Çalışma ve başka bir
   çalışmaya geçiş aynı temizliği yapıyor. Sunucudaki kayda DOKUNMAZ. */
function ekraniTemizle() {
    /* Dağılım sekmesi önceki çalışmanın kolonlarını göstermesin. */
    dagilimSifirla();
    DAGILIM.kolon = "";
    sohbetEl.innerHTML = "";
    KAYDIRMA.ilk = null;
    KAYDIRMA.kullanici = false;
    aktifAdim = 0;
    aktifMod = null;
    TUR_NO = 0;
    sonYanitMetni = null;
    geriAlKilit = null;
    acikFazlar = new Set();

    /* Doküman önceki çalışmaya aitti: ÖZET bir daha açılana kadar
       ekranda kalmasın, açılınca yenisi istenir. */
    dokumanSifirla();
}

function sifirlaUygula() {
    /* Ucusta bir /mesaj varsa once onu iptal et: gec donen yanit
       sifirlanan durumun uzerine yazmasin. */
    if (mesgul) istegiIptalEt("sifirla");
    kilitle(true);
        fetch(getWebAppBackendUrl("sifirla"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ oturum_id: OTURUM_ID })
    })
    .then(r => r.json())
    .then(d => {
        /* Hata yanıtında ekran ve kimlik OLDUĞU GİBİ kalır: yarım bir
           sıfırlama kullanıcıyı boş ekranla bırakmasın. */
        if (d.hata) {
            balonEkle("bot", d.metin || d.cevap || "Yeni çalışma açılamadı.", true);
            return;
        }
        oturumAyarla(d.calisma_id);
        ekraniTemizle();
        yanitUygula(d, d.metin || d.cevap);
        sayfaAc("calisma");
    })
    .catch(e => {
        balonEkle("bot", "Oturum sıfırlanamadı: " + e, true);
    })
    .finally(() => { kilitle(false); });
}

/* ==================== Arşiv (kayıtlı çalışmalar) ==================== */
/* Kayıtlı çalışmaların listesi. Liste her açılışta sunucudan istenir:
   başka bir sekmede ilerlemiş bir çalışmanın adımı eski görünmesin.
   Seçilen çalışma calismaAc ile açılır; sunucudaki hiçbir kayıt
   değişmez, yalnızca ekran o çalışmaya geçer. */
const calismalarBtn   = document.getElementById("calismalar-btn");
const calismalarListe = document.getElementById("calismalar-liste");

function calismalarKapat() {
    if (!calismalarListe || calismalarListe.hidden) return;
    calismalarListe.hidden = true;
    calismalarBtn.setAttribute("aria-expanded", "false");
}

function calismaAltSatiri(c) {
    const parca = [];
    const zaman = tarihBicim(c.zaman);
    if (zaman) parca.push(zaman);
    /* ADIM NUMARASI (sol paneldeki gibi): "01 Çalışma Kurulumu · 01.3
       Değişken Listesi ve Tip Kontrolü".
*/
    if (c.adim && c.faz_no) {
        parca.push(c.faz_no + " " + tireSade(c.faz_baslik || "")
                   + " · " + numarali(c.adim_kodu, c.adim));
    } else if (c.adim) {
        parca.push(tireSade(c.adim));
    }
    return parca.join(" · ");
}

/* ARŞİV SATIRI (sade): solda çalışmanın adı (açık olanda "Açık"), sağda
   çöp kutusu ikonu. Satıra basınca çalışma açılır; son adım ve tarih
   satırın üstüne gelince görünür (title). Silme onayı aynı satırda:
   "Silinsin mi?" + Sil / Vazgeç. */
const COP_IKON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    + '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"></path></svg>';

function arsivSatiri(ad, aciklama, aktif, acilabilir, ac, silBilgi, silBaslik) {
    const satir = elYap("div", "calisma-satir" + (aktif ? " aktif" : ""));
    const oge = document.createElement("button");
    oge.type = "button";
    oge.className = "calisma-oge";
    oge.setAttribute("role", "menuitem");
    oge.appendChild(elYap("span", "calisma-ad", calismaAdiYaz(ad)));
    if (aktif) oge.appendChild(elYap("span", "calisma-etiket", "Açık"));
    oge.disabled = !acilabilir;
    oge.title = (aciklama ? aciklama + "\n" : "")
        + (aktif ? "Şu an bu çalışmadasınız" : acilabilir ? "Tıklayın: kaldığı yerden aç" : "");
    if (acilabilir && ac) oge.onclick = ac;
    satir.appendChild(oge);
    const dugmeler = elYap("div", "calisma-dugmeler");
    if (silBilgi) {
        const sil = elYap("button", "calisma-cop");
        sil.type = "button";
        sil.innerHTML = COP_IKON;
        sil.title = silBaslik;
        sil.setAttribute("aria-label", silBaslik);
        sil.onclick = () => calismaSilOnayi(dugmeler, silBilgi);
        dugmeler.appendChild(sil);
    }
    satir.appendChild(dugmeler);
    return satir;
}

function calismalarCiz(d) {
    calismalarListe.innerHTML = "";
    if (!d || d.hata) {
        calismalarListe.appendChild(elYap("div", "calisma-bos calisma-hata",
            "Liste okunamadı" + (d && d.hata_kodu ? " (" + d.hata_kodu + ")." : ".")));
        return;
    }
    const liste = d.calismalar || [];
    if (!liste.length)
        calismalarListe.appendChild(elYap("div", "calisma-bos", "Kayıtlı çalışma yok."));
    liste.forEach(c => {
        const aktif = c.calisma_id === OTURUM_ID;
        const alt = c.hata ? c.hata
            : (c.baslamis === false ? "Henüz başlanmadı" : calismaAltSatiri(c));
        /* Hiç başlamamış (boş) açık çalışmada silinecek bir şey yok. */
        const silinir = c.baslamis !== false || c.hata;
        calismalarListe.appendChild(arsivSatiri(
            c.ad || c.calisma_id, tireSade(alt || ""), aktif,
            !c.hata && !aktif, () => calismayaGec(c.calisma_id),
            silinir ? c : null, "Bu çalışmayı kalıcı olarak sil"));
    });
    gizliKlasorleriCiz(d.gizli);
}

/* LİSTEDE GÖRÜNMEYEN KLASÖRLER: PROJE_HAFIZASI'nda olup listede olmayan
   v-klasörleri (çalışma dosyası silinmiş artık dosyalar, başlanmamış
   çalışma). Nedeni satırın üstüne gelince görünür; çöp kutusu klasörü
   kalıcı siler (onaylı, Sil ile aynı uç). Boş klasör listelenmez. */
function gizliKlasorleriCiz(gizli) {
    if (!gizli || !gizli.length) return;
    calismalarListe.appendChild(elYap("div", "calisma-gizli-baslik",
        "Diğer Klasörler · " + gizli.length));
    gizli.forEach(g => {
        const satir = arsivSatiri(g.ad, tireSade(g.neden || ""), false, false, null,
            { calisma_id: g.ad }, calismaAdiYaz(g.ad) + " klasörünü kalıcı olarak sil");
        satir.classList.add("calisma-gizli");
        calismalarListe.appendChild(satir);
    });
}

/* SİLME ONAYI AYNI SATIRDA: ad ve çöp kutusu gizlenir, yerinde
   "Silinsin mi?" ile Sil / İptal belirir. Silme geri alınamaz; tek
   tıkla olmamalı. */
function calismaSilOnayi(dugmeler, c) {
    const satir = dugmeler.closest(".calisma-satir");
    const eski = Array.from(dugmeler.children);
    eski.forEach(d => { d.hidden = true; });
    if (satir) satir.classList.add("onayda");
    const soru = elYap("span", "calisma-sil-soru", "Silinsin mi?");
    soru.title = calismaAdiYaz(c.calisma_id) + " kalıcı olarak silinir";
    const onayla = elYap("button", "calisma-dugme onayla", "Sil");
    const reddet = elYap("button", "calisma-dugme", "İptal");
    onayla.type = reddet.type = "button";
    onayla.title = calismaAdiYaz(c.calisma_id) + " kalıcı olarak silinir; geri alınamaz";
    const geriGetir = () => {
        [soru, onayla, reddet].forEach(d => d.remove());
        eski.forEach(d => { d.hidden = false; });
        if (satir) satir.classList.remove("onayda");
    };
    reddet.onclick = geriGetir;
    onayla.onclick = () => {
        onayla.disabled = reddet.disabled = true;
        soru.textContent = "Siliniyor";
        /* BEKLETMEZ: açık olmayan çalışmanın satırı
           hemen kalkar, silme arkada sürer. Başarısız olursa satır hata
           mesajıyla geri gelir. Açık çalışma silinirken ekran ondan
           ayrılacağı için yanıt beklenir. */
        const aktif = c.calisma_id === OTURUM_ID;
        if (satir && !aktif) satir.hidden = true;
        calismaSil(c.calisma_id, () => {
            if (satir) satir.hidden = false;
            geriGetir();
        }, satir);
    };
    dugmeler.append(soru, onayla, reddet);
    onayla.focus();
}

function calismaSil(kimlik, hataysa, satir) {
    fetch(getWebAppBackendUrl("calisma_sil"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ oturum_id: OTURUM_ID, calisma: kimlik })
    })
    .then(r => r.json())
    .then(d => {
        if (d.hata || !d.tamam) {
            hataysa();
            calismalarListe.insertBefore(
                elYap("div", "calisma-bos calisma-hata",
                      "Silinemedi: " + String(d.metin || d.cevap || "bilinmeyen hata")
                          .replace(/^HATA:\s*/, "")),
                calismalarListe.firstChild);
            return;
        }
        /* Açık çalışma silindiyse en son çalışmaya (yoksa yeni boş
           çalışmaya) geçilir. Değilse YALNIZCA O SATIR kaldırılır; liste
           yeniden istenmez. */
        if (ARSIV_ONBELLEK && ARSIV_ONBELLEK.calismalar)
            ARSIV_ONBELLEK.calismalar = ARSIV_ONBELLEK.calismalar
                .filter(x => x.calisma_id !== kimlik);
        if (ARSIV_ONBELLEK && ARSIV_ONBELLEK.gizli)
            ARSIV_ONBELLEK.gizli = ARSIV_ONBELLEK.gizli.filter(x => x.ad !== kimlik);
        if (d.sonraki) { calismayaGec(d.sonraki, true); return; }
        if (satir) satir.remove();
        const gb = calismalarListe.querySelector(".calisma-gizli-baslik");
        if (gb) {
            const n = calismalarListe.querySelectorAll(".calisma-gizli").length;
            if (n) gb.textContent = "Diğer Klasörler · " + n; else gb.remove();
        }
        /* Dosyalar silindi ama Dataiku boş klasörü bıraktı: hata değil, not. */
        if (d.not) calismalarListe.insertBefore(
            elYap("div", "calisma-bos calisma-not", calismaAdiYaz(d.not)), calismalarListe.firstChild);
        if (!calismalarListe.querySelector(".calisma-satir"))
            calismalarListe.appendChild(elYap("div", "calisma-bos", "Kayıtlı çalışma yok."));
    })
    .catch(e => {
        hataysa();
        calismalarListe.insertBefore(
            elYap("div", "calisma-bos calisma-hata", "Silinemedi: " + e),
            calismalarListe.firstChild);
    });
}

/* Son alınan liste: Arşiv açılınca HEMEN bu çizilir, sunucudan gelen
   taze liste arkadan yerine geçer (kullanıcı beklemez). */
let ARSIV_ONBELLEK = null;
let ARSIV_ISTEK = 0;

function calismalarAc() {
    calismalarListe.hidden = false;
    calismalarBtn.setAttribute("aria-expanded", "true");
    if (ARSIV_ONBELLEK) {
        calismalarCiz(ARSIV_ONBELLEK);
    } else {
        calismalarListe.innerHTML = "";
        calismalarListe.appendChild(elYap("div", "calisma-bos", "Yükleniyor"));
    }
    const istek = ++ARSIV_ISTEK;
    fetch(getWebAppBackendUrl("calismalar")
          + "?oturum_id=" + encodeURIComponent(OTURUM_ID))
        .then(r => r.json())
        .then(d => {
            if (istek !== ARSIV_ISTEK || calismalarListe.hidden) return;
            /* Silme onayı açıkken liste yeniden çizilmez: kullanıcının
               yarım kalan işlemi elinden alınmasın. */
            if (calismalarListe.querySelector(".calisma-sil-soru")) return;
            if (d && !d.hata) ARSIV_ONBELLEK = d;
            calismalarCiz(d);
        })
        .catch(() => { if (istek === ARSIV_ISTEK && !ARSIV_ONBELLEK) calismalarCiz(null); });
}

function calismayaGec(kimlik, zorla) {
    calismalarKapat();
    if (!kimlik || (kimlik === OTURUM_ID && !zorla)) return;
    /* Uçuşta bir /mesaj varsa önce onu iptal et: geç dönen yanıt yeni
       açılan çalışmanın ekranına yazılmasın. "sifirla" durumu bunu
       zaten sağlıyor (bkz. istegiIptalEt). */
    if (mesgul) istegiIptalEt("sifirla");
    kilitle(true);
    ekraniTemizle();
    sayfaAc("calisma");
    calismaAc(kimlik).finally(() => { kilitle(false); });
}

/* Düğmenin adı "Arşiv"; index.html'deki etiketten bağımsız olarak
   burada yazılır. */
if (calismalarBtn) {
    const etiket = calismalarBtn.querySelector(".sifirla-etiket");
    if (etiket) etiket.textContent = CALISMALARIM_ETIKETI;
    calismalarBtn.title = "Kayıtlı çalışmalarınız: açın ya da silin";
}

if (calismalarBtn && calismalarListe) {
    calismalarBtn.onclick = (e) => {
        e.stopPropagation();
        if (calismalarListe.hidden) calismalarAc();
        else calismalarKapat();
    };
    calismalarListe.addEventListener("click", e => e.stopPropagation());
    document.addEventListener("click", calismalarKapat);
    document.addEventListener("keydown", e => { if (e.key === "Escape") calismalarKapat(); });
}

const sifirlaBtn = document.getElementById("sifirla-btn");

/* YENİ ÇALIŞMA ONAYSIZ. Basınca yeni çalışma hemen açılır; açık çalışma
   SİLİNMEZ, Arşiv'den geri açılır. index.html'de eski onay kutusu
   varsa burada kaldırılır. */
{ const eski = document.getElementById("yeni-onay"); if (eski) eski.remove(); }
sifirlaBtn.onclick = (e) => {
    e.stopPropagation();
    calismalarKapat();
    sayfaAc("calisma");
    sifirlaUygula();
};


/* AÇILIŞ: soru SORULMAZ. Tarayıcıda kayıtlı çalışma
   ya da kullanıcının en son çalışması doğrudan açılır; başka bir
   çalışmaya "Arşiv" düğmesinden geçilir. Dosyanın SONUNDA
   çağrılıyor: kullandığı Arşiv sabitleri aşağıda tanımlı. */
calismaAc();

/* ===========================================================================
   ASİSTAN: sürüklenebilir yuvarlak sohbet düğmesi; HER SAYFADA görünür (Ana Sayfa,
   iş akışı, Gösterge Paneli ...). Ayrı bir sohbet sayfası YOK: kullanıcı bulunduğu
   ekrandan ayrılmadan sorar. Uzun sohbet için pencere «Büyüt» ile ekranı kaplar.
   Açılan pencere YALNIZ KONUŞUR (işlem yapmaz, hiçbir şeyi değiştirmez). Üç iş görür
   (fe_agent/rehber.py):
     1) PLATFORMU anlatır (adımlar, amaçları, analizler, hesaplar, ölçüler).
     2) BULUNULAN EKRANI bilir: her soruda açık sayfa, ekranda görünen BAŞLIKLAR (hücre
        değeri değil) ve açık olan (Kaynak Tablolar'da tablo, Gösterge Paneli'nde pano)
        gider (ekranBilgisi). Tablonun / panonun içeriğini sunucu kendi kaydından okur;
        panonun kartlarını KODUN HESAPLADIĞI sayılarla yorumlar. Cevapta asistana
        verilmeyen bir sayı varsa sunucu işaretler; mesajın altında sarı not çıkar.
     3) GENEL SOHBET: platform dışı soruyu genel bilgiyle cevaplar; o cevap «Genel
        bilgi» diye etiketlenir (platformun verisine dayanmaz).
   Konuşma tarayıcıda tutulur, sunucuya kaydedilmez.
   Düğme fareyle ya da parmakla sürüklenir; yeri tarayıcıda hatırlanır.
   =========================================================================== */
(function rehberKur() {
    if (document.getElementById("rehber-dugme")) return;
    const KONUM_ANAHTARI = "amp_rehber_konum";
    const dugme = elYap("button", "", "");
    dugme.id = "rehber-dugme";
    dugme.type = "button";
    dugme.title = "Asistan: platformu, bulunduğunuz ekranı, açık çalışmanın modelini ya da genel bir konuyu sorun. Sürükleyerek taşıyabilirsiniz.";
    dugme.setAttribute("aria-label", "Asistan sohbetini aç");
    /* TEMEL GÖRÜNÜM SATIR İÇİNDE: stil dosyası eski kalsa da (yalnız kod güncellendiyse) düğme yuvarlak,
       sabit ve en üstte görünür; stil dosyası yalnız inceltir. */
    dugme.style.cssText = "position:fixed;left:8px;top:66vh;z-index:950;width:64px;height:64px;padding:0;border-radius:50%;"
        + "border:3px solid var(--kirmizi,#d0141a);overflow:hidden;box-sizing:border-box;"
        + "display:flex;align-items:center;justify-content:center;cursor:grab;touch-action:none;"
        + "background:#ffffff;color:var(--kirmizi,#d0141a);box-shadow:0 4px 14px rgba(0,0,0,0.28);";
    dugme.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="pointer-events:none">'
        + '<path d="M21 12a8 8 0 0 1-8 8H7l-4 3v-6.5A8 8 0 1 1 21 12z"/><path d="M8 10h8M8 14h5"/></svg>';
    /* DÜĞMENİN GÖRSELİ: SOHBET ÇİZİMİ (backend.py: GORSELLER["model_sohbeti"]; sol bardaki eski «Model Sohbeti» satırının
       çizimi) kırmızı halkalı yuvarlağın içinde. Kenarlardaki boşluk kırpılır; çizim köşeleri yuvarlağa taşmasın diye
       içeriden boşlukla sığdırılır. Görsel yüklenemezse çizgi simge kalır. */
    solBarGorseli("model_sohbeti").then(src => {
        const g = new Image();
        g.alt = "";
        g.draggable = false;
        g.style.cssText = "width:100%;height:100%;object-fit:contain;padding:7px;box-sizing:border-box;pointer-events:none;user-select:none;";
        g.onload = () => { dugme.textContent = ""; dugme.appendChild(g); dugme.classList.add("gorselli"); };
        g.src = src;
    }, () => { /* çizgi simge kalır */ });
    /* ROBOTUN GÖRSELİ (backend.py: GORSELLER["robot"]): YALNIZ sohbetteki asistan mesajlarının yanındaki yuvarlak görsel. */
    saydamKirp(getWebAppBackendUrl("gorsel/robot"), src => {
        yuzSrc.rehber = src;
        yuzleriYaz();
        /* (görsel ayarı: kırpılmış ham görsel saklanır; ayar varsa ondan kesilir) */
        const h_ = new Image();
        h_.onload = () => { robotHam = h_; robotYaz(); if (ayarPanel) ayarCiz(); };
        h_.src = src;
    }, () => { /* çizgi simge kalır */ }, true, false);
    /* MESAJLARDAKİ YUVARLAK GÖRSELLER: asistanın mesajının SOLUNDA robotun görseli, kullanıcının
       mesajının SAĞINDA «kisiler» görselinden (people.png: KISI_IZGARA sütun × satır yüz) bir yüz. Kullanıcı bir yüz
       SEÇTİYSE («Görselimi Seç»; sunucuda kullanıcıya özel saklanır) hep o yüz gelir; seçmediyse yüz sayfa HER
       YÜKLENDİĞİNDE rastgele seçilir ve o yükleme boyunca aynı kalır. Görsel gelene kadar / gelmezse çizgi simge durur. */
    const KISI_IZGARA = [5, 3];
    const yuzSrc = { rehber: "", kullanici: "" };
    const YUZ_SIMGE = {
        rehber: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a8 8 0 0 1-8 8H7l-4 3v-6.5A8 8 0 1 1 21 12z"/><path d="M8 10h8M8 14h5"/></svg>',
        kullanici: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>'
    };
    /* yenile: görsel değiştiyse (görsel ayarı, yeniden seçim) var olan resmin kaynağı da güncellenir */
    const yuzYaz = (el, yenile) => {
        const src = yuzSrc[el.dataset.rol];
        if (!src) return;
        const var_ = el.querySelector("img");
        if (var_) { if (yenile && var_.src !== src) var_.src = src; el.classList.toggle("kesik", !!yuzKesik[el.dataset.rol]); return; }
        const g = new Image();
        g.alt = "";
        g.draggable = false;
        g.src = src;
        el.textContent = "";
        el.appendChild(g);
        el.classList.toggle("kesik", !!yuzKesik[el.dataset.rol]);
    };
    const yuzKesik = { rehber: false, kullanici: true };     /* kesik: kare kesilmiş görsel (yuvarlağı doldurur) */
    function yuzleriYaz(yenile) { try { liste.querySelectorAll(".rehber-yuz").forEach(y => yuzYaz(y, yenile)); } catch (e) { /* liste henüz kurulmadı */ } }
    const yuzYap = rol => {
        const y = elYap("span", "rehber-yuz", "");
        y.dataset.rol = rol;
        y.setAttribute("aria-hidden", "true");
        y.innerHTML = YUZ_SIMGE[rol];
        yuzYaz(y);
        return y;
    };
    /* ---- KESİM ----
       Bir kesim üç sayıdır: [cx, cy, s]. Karenin MERKEZİ hücrenin genişliğinin / yüksekliğinin cx / cy katında, KENARI
       hücre genişliğinin s katıdır (hücre: ızgaradaki bir yüz; robotta görselin tamamı). Kendiliğinden kesim (otoKesim):
       hücredeki çizimin sınırı bulunur (beyaz / saydam kenar atılır), üstten başlayan kare alınır (baş ve omuzlar).
       VARSAYILAN_KESIM: görsellere elle oturtulmuş değerler (people.png 5 × 3 ızgara ve robot görseli için ölçüldü).
       GÖRSEL AYARI (aşağıda; YALNIZ YÖNETİCİ): yönetici her yüzün ve robotun kesimini düzeltip «Herkes İçin Kaydet» der;
       kayıt sunucuda durur (asistan_gorsel) ve herkese uygulanır. Kayıt yoksa VARSAYILAN_KESIM geçerlidir. */
    const VARSAYILAN_KESIM = { izgara: [5, 3], robot: [0.5, 0.5, 1.181], yuzler: {
        0: [0.635, 0.498, 0.952], 1: [0.564, 0.52, 1.087], 2: [0.505, 0.468, 0.985], 3: [0.478, 0.468, 1.03], 4: [0.403, 0.462, 0.979],
        5: [0.619, 0.385, 0.952], 6: [0.559, 0.365, 1.079], 7: [0.506, 0.407, 0.998], 8: [0.466, 0.402, 1.03], 9: [0.402, 0.391, 1.005],
        10: [0.622, 0.286, 1.005], 11: [0.569, 0.381, 1.181], 12: [0.516, 0.344, 0.906], 13: [0.435, 0.354, 0.978], 14: [0.409, 0.349, 1.023] } };
    const kesimMi = k => Array.isArray(k) && k.length === 3 && k.every(v => typeof v === "number" && isFinite(v)) && k[2] > 0.02;
    /* ayarKur: bir kaydı (sunucudan gelen ya da varsayılan) kullanılır hale getirir; ızgarası uymayan / bozuk kayıt alınmaz */
    const ayarKur = k => {
        const y = { robot: null, yuzler: {} };
        if (!k || typeof k !== "object" || !Array.isArray(k.izgara) || k.izgara[0] !== KISI_IZGARA[0] || k.izgara[1] !== KISI_IZGARA[1]) return null;
        if (kesimMi(k.robot)) y.robot = k.robot.slice();
        Object.keys(k.yuzler || {}).forEach(n => { if (kesimMi(k.yuzler[n])) y.yuzler[Number(n)] = k.yuzler[n].slice(); });
        return y;
    };
    let ayar = ayarKur(VARSAYILAN_KESIM);          /* geçerli kesimler (ekranda görünen) */
    let kayitliAyar = ayarKur(VARSAYILAN_KESIM);   /* sunucudaki kayıt (yoksa varsayılan): kaydedilmeyen değişiklik buna döner */
    try { localStorage.removeItem("amp_rehber_gorsel_ayar"); } catch (e) { /* (eski geçici aracın tarayıcı kaydı) */ }
    /* SEÇİLEN YÜZ: null = seçim yok (rastgele). Sunucudan gelene kadar tarayıcıdaki son bilinen değer kullanılır. */
    const YUZ_ANAHTARI = "amp_rehber_yuz";
    const yuzAdet = KISI_IZGARA[0] * KISI_IZGARA[1];
    const yuzGecerli = n => typeof n === "number" && Number.isInteger(n) && n >= 0 && n < yuzAdet;
    let seciliYuz = null, yonetici = false, gorselHata = "";
    try { const y0 = localStorage.getItem(YUZ_ANAHTARI); if (y0 !== null && y0 !== "" && yuzGecerli(Number(y0))) seciliYuz = Number(y0); } catch (e) { seciliYuz = null; }
    const yuzSakla = () => { try { if (seciliYuz === null) localStorage.removeItem(YUZ_ANAHTARI); else localStorage.setItem(YUZ_ANAHTARI, String(seciliYuz)); } catch (e) { /* saklanamadı */ } };
    let kisiHam = null, kisiNo = -1, robotHam = null, ayarPanel = null, ayarMod = "";
    const hucre = no => { const hw = Math.floor(kisiHam.naturalWidth / KISI_IZGARA[0]), hh = Math.floor(kisiHam.naturalHeight / KISI_IZGARA[1]);
        return [(no % KISI_IZGARA[0]) * hw, Math.floor(no / KISI_IZGARA[0]) * hh, hw, hh]; };
    const otoBellek = {};
    function otoKesim(img, sx, sy, sw, sh, anahtar) {
        if (otoBellek[anahtar]) return otoBellek[anahtar];
        let k = [0.5, 0.5 * Math.min(sw, sh) / sh, Math.min(sw, sh) / sw];
        try {
            const c = document.createElement("canvas");
            c.width = sw; c.height = sh;
            const g = c.getContext("2d");
            g.drawImage(img, sx, sy, sw, sh, 0, 0, sw, sh);
            const a = g.getImageData(0, 0, sw, sh).data;
            let x0 = sw, y0 = sh, x1 = -1, y1 = -1;
            for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) {
                const i = (y * sw + x) * 4;
                if (a[i + 3] > 20 && !(a[i] > 235 && a[i + 1] > 235 && a[i + 2] > 235)) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
            }
            if (x1 >= x0 && y1 >= y0) { const bw = x1 - x0 + 1, bh = y1 - y0 + 1, kenar = Math.min(bw, bh); k = [(x0 + bw / 2) / sw, (y0 + kenar / 2) / sh, kenar / sw]; }
        } catch (e) { /* okunamadı: hücrenin üst karesi */ }
        otoBellek[anahtar] = k;
        return k;
    }
    /* Kesimi boy x boy kareye çizer (beyaz zemin). Kare hücrenin dışına taşarsa taşan kısım beyaz kalır (komşu yüz girmez). */
    function kes(img, sx, sy, sw, sh, k, boy) {
        const kenar = k[2] * sw, x = sx + k[0] * sw - kenar / 2, y = sy + k[1] * sh - kenar / 2;
        const c = document.createElement("canvas");
        c.width = boy; c.height = boy;
        const g = c.getContext("2d");
        g.fillStyle = "#ffffff";
        g.fillRect(0, 0, boy, boy);
        const ax = Math.max(x, sx), ay = Math.max(y, sy), bx = Math.min(x + kenar, sx + sw), by = Math.min(y + kenar, sy + sh);
        if (bx > ax && by > ay) { const o = boy / kenar; g.drawImage(img, ax, ay, bx - ax, by - ay, (ax - x) * o, (ay - y) * o, (bx - ax) * o, (by - ay) * o); }
        return c.toDataURL("image/png");
    }
    const kisiKesim = no => { const h = hucre(no); return kesimMi(ayar.yuzler[no]) ? ayar.yuzler[no] : otoKesim(kisiHam, h[0], h[1], h[2], h[3], "y" + no); };
    const kisiGorsel = (no, boy) => { const h = hucre(no); return kes(kisiHam, h[0], h[1], h[2], h[3], kisiKesim(no), boy); };
    function kisiYaz() {
        if (!kisiHam || kisiNo < 0) return;
        try { yuzSrc.kullanici = kisiGorsel(kisiNo, 160); } catch (e) { return; }
        dugme.dataset.kisi = String(kisiNo);          /* (hangi yüz seçildi: denetim için) */
        yuzleriYaz(true);
    }
    const rastgeleYuz = () => { const adet = KISI_IZGARA[0] * KISI_IZGARA[1]; return Math.min(adet - 1, Math.floor(Math.random() * adet)); };
    /* Robot: ayar yoksa görsel olduğu gibi (yuvarlağa sığdırılır); ayar varsa kare kesilir ve yuvarlağı doldurur. */
    const robotOto = () => [0.5, 0.5, Math.max(robotHam.naturalWidth, robotHam.naturalHeight) / robotHam.naturalWidth];
    function robotYaz() {
        if (!robotHam) return;
        const kesik = kesimMi(ayar.robot);
        try { yuzSrc.rehber = kesik ? kes(robotHam, 0, 0, robotHam.naturalWidth, robotHam.naturalHeight, ayar.robot, 200) : robotHam.src; } catch (e) { return; }
        yuzKesik.rehber = kesik;
        yuzleriYaz(true);         /* (düğmenin görseli sohbet çizimidir: robot kesimi yalnız mesajlardaki görseli değiştirir) */
    }
    (function kisiSec() {
        const ham = new Image();
        ham.onload = () => {
            if (Math.floor(ham.naturalWidth / KISI_IZGARA[0]) < 4 || Math.floor(ham.naturalHeight / KISI_IZGARA[1]) < 4) return;
            kisiHam = ham;
            kisiNo = seciliYuz !== null ? seciliYuz : rastgeleYuz();
            kisiYaz();
            if (ayarPanel) ayarCiz();
        };
        ham.onerror = () => { /* görsel yok: çizgi simge kalır */ };
        ham.src = getWebAppBackendUrl("gorsel/kisiler");
    })();
    const pencere = elYap("div", "", "");
    pencere.id = "rehber-pencere";
    pencere.hidden = true;
    pencere.style.cssText = "position:fixed;z-index:951;width:380px;height:520px;max-width:calc(100vw - 24px);max-height:calc(100vh - 24px);"
        + "display:none;flex-direction:column;overflow:hidden;border-radius:10px;border:1px solid rgba(0,0,0,0.18);"
        + "background:var(--yuzey,#ffffff);color:var(--metin,#1b1b1b);box-shadow:0 10px 32px rgba(0,0,0,0.30);";
    pencere.setAttribute("role", "dialog");
    pencere.setAttribute("aria-label", "Asistan");
    const bas = elYap("div", "rehber-bas");
    const temizle = elYap("button", "", "Temizle");
    temizle.type = "button";
    temizle.title = "Konuşmayı sil";
    /* BÜYÜT / KÜÇÜLT: uzun sohbet için pencere ekranı kaplar; yeniden basınca düğmenin yanındaki boyutuna döner. */
    const buyut = elYap("button", "rehber-buyut", "Büyüt");
    buyut.type = "button";
    const kapat = elYap("button", "", "Kapat");
    kapat.type = "button";
    bas.append(elYap("b", "", "Asistan"), temizle, buyut, kapat);
    const not = elYap("div", "rehber-not", "");
    not.appendChild(elYap("span", "rehber-not-metin", "Platformu, bulunduğunuz ekranı, açık çalışmanın modelini ve genel konuları sorabilirsiniz. İşlem yapmaz, hiçbir şeyi değiştirmez."));
    /* «Görselimi Seç» (herkes): kullanıcı sohbette kendi mesajlarının yanında duracak yüzü seçer; seçim sunucuda
       kullanıcıya özel saklanır. «Görsel Ayarı» (YALNIZ YÖNETİCİ; diğerlerinde kilitli): yüzlerin ve asistanın görselinin
       yuvarlağa nasıl oturduğu, herkes için. Yöneticinin kim olduğunu sunucu belirler. */
    const secDugme = elYap("button", "rehber-ayar-dugme rehber-sec-dugme", "Görselimi Seç");
    secDugme.type = "button";
    secDugme.title = "Sohbette mesajlarınızın yanında duracak görseli seçin";
    const ayarDugme = elYap("button", "rehber-ayar-dugme rehber-kesim-dugme", "");
    ayarDugme.type = "button";
    const KILIT_SIMGE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>';
    const yetkiYaz = () => {
        ayarDugme.disabled = !yonetici;
        ayarDugme.classList.toggle("kilitli", !yonetici);
        ayarDugme.innerHTML = yonetici ? "" : KILIT_SIMGE;
        ayarDugme.appendChild(document.createTextNode("Görsel Ayarı"));
        ayarDugme.title = yonetici ? "Yüzlerin ve asistanın görselinin yuvarlağa nasıl oturduğunu herkes için düzeltin" : "Yalnız yönetici değiştirebilir";
    };
    yetkiYaz();
    not.append(secDugme, ayarDugme);
    const liste = elYap("div", "rehber-liste");
    liste.setAttribute("role", "log");
    liste.setAttribute("aria-live", "polite");
    const giris = elYap("div", "rehber-giris");
    const yazi = document.createElement("textarea");
    yazi.rows = 1;
    yazi.placeholder = "Sorunuzu yazın";
    yazi.setAttribute("aria-label", "Asistana soru");
    yazi.maxLength = 1000;
    const yolla = elYap("button", "", "Sor");
    yolla.type = "button";
    giris.append(yazi, yolla);
    /* BOYUT: pencere ÇEKİLEREK büyütülür / küçültülür: ÜST KENAR (yükseklik), düğmeden UZAK YAN KENAR (genişlik) ve o
       ikisinin birleştiği KÖŞE (ikisi birden; köşede tutamak çizgileri görünür). Pencerenin alt kenarı düğmeye bağlıdır. */
    const tut = elYap("div", "rehber-tut", "");
    tut.title = "Boyutu değiştirmek için sürükleyin";
    tut.setAttribute("aria-hidden", "true");
    tut.style.cssText = "position:absolute;top:0;right:0;width:20px;height:20px;cursor:nesw-resize;touch-action:none;z-index:3;";
    const kenarUst = elYap("div", "rehber-kenar ust", ""), kenarYan = elYap("div", "rehber-kenar yan", "");
    [kenarUst, kenarYan].forEach(k => { k.title = "Boyutu değiştirmek için sürükleyin"; k.setAttribute("aria-hidden", "true"); });
    const ekranOrnek = elYap("div", "rehber-ekran-ornek");
    ekranOrnek.hidden = true;
    ekranOrnek.setAttribute("aria-label", "Bu ekranla ilgili örnek sorular");
    pencere.append(bas, not, liste, ekranOrnek, giris, kenarUst, kenarYan, tut);
    pencere.addEventListener("pointerenter", () => { if (!pencere.hidden) ekranOrnekCiz(); });
    document.body.append(dugme, pencere);

    /* ---- GÖRSELİMİ SEÇ ve GÖRSEL AYARI ----
       İkisi aynı paneli kullanır (ayarMod: "secim" / "ayar"); panel açıkken sohbet listesi ve yazma kutusu gizlenir.
       SEÇİM (herkes): ızgaradaki yüzler yuvarlak içinde durur; birine basınca sohbetteki yüz o olur, HEMEN geçerlidir ve
         sunucuda kullanıcıya özel saklanır (her açılışta o yüz gelir). «Rastgele» seçimi kaldırır.
       AYAR (yalnız yönetici): robot ve bütün yüzler; her yuvarlakta sürükleyince görsel kayar, «+» / «−» (ya da fare
         tekeri) yakınlaştırır / uzaklaştırır, «Sıfırla» varsayılan kesime döner. Değişiklik ekranda hemen görünür ama
         «Herkes İçin Kaydet» denene kadar saklanmaz; kaydedilmeden kapatılırsa (iki adımlı sorudan sonra) atılır. */
    const yuvarla = k => k.map(v => Math.round(v * 1000) / 1000);
    const ayarKopya = a => ({ robot: a.robot ? a.robot.slice() : null, yuzler: Object.keys(a.yuzler).reduce((o, n) => { o[n] = a.yuzler[n].slice(); return o; }, {}) });
    const ayarGovde = a => ({ izgara: KISI_IZGARA, robot: kesimMi(a.robot) ? yuvarla(a.robot) : null,
        yuzler: Object.keys(a.yuzler).filter(n => kesimMi(a.yuzler[n])).sort((x, y) => x - y).reduce((o, n) => { o[n] = yuvarla(a.yuzler[n]); return o; }, {}) });
    const ayarKirli = () => JSON.stringify(ayarGovde(ayar)) !== JSON.stringify(ayarGovde(kayitliAyar));
    let ayarIs = false, kapatHedef = null;          /* kapatHedef: kaydedilmemiş ayar varken istenen geçiş ("" kapat / "secim") */
    const gorselIstek = (islem, ek) => fetch(getWebAppBackendUrl("asistan_gorsel"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({ islem: islem }, ek || {})) })
        .then(r => r.json()).then(j => { j = j || {}; if (!j.tamam && (!j.hata || j.hata === true)) j.hata = j.cevap || "İşlem tamamlanamadı."; return j; })
        .catch(() => ({ tamam: false, hata: "Sunucuya ulaşılamadı; yeniden deneyin." }));
    /* Sunucunun cevabını uygular: yetki, kayıtlı görsel ayarı, kullanıcının seçtiği yüz */
    function gorselUygula(j) {
        if (typeof j.yonetici === "boolean") { yonetici = j.yonetici; yetkiYaz(); }
        if (!j.tamam) return;
        kayitliAyar = ayarKur(j.kesim) || ayarKur(VARSAYILAN_KESIM);
        if (!(ayarPanel && ayarMod === "ayar")) { ayar = ayarKopya(kayitliAyar); robotYaz(); }
        const y = yuzGecerli(j.yuz) ? j.yuz : null;
        if (y !== seciliYuz) { seciliYuz = y; yuzSakla(); if (y !== null) kisiNo = y; }
        kisiYaz();
    }
    gorselIstek("oku").then(j => { gorselUygula(j); if (ayarPanel) ayarCiz(); });
    function yuzSec(no) {
        seciliYuz = no;
        kisiNo = no === null ? rastgeleYuz() : no;
        gorselHata = "";
        yuzSakla();
        kisiYaz();
        ayarCiz();
        gorselIstek("yuz_sec", { no: no }).then(j => { if (j.tamam) return; gorselHata = "Seçiminiz saklanamadı: " + j.hata; if (ayarPanel) ayarCiz(); });
    }
    function ayarCiz() {
        if (!ayarPanel) return;
        ayarPanel.textContent = "";
        ayarPanel.dataset.mod = ayarMod;
        const dgm = (m, sinif, f, t) => { const b = elYap("button", sinif, m); b.type = "button"; if (t) b.title = t; b.onclick = f; return b; };
        const ust = elYap("div", "rehber-ayar-ust");
        const izgara = elYap("div", "rehber-ayar-izgara");
        if (ayarMod === "secim") {
            const rast = dgm("Rastgele", "rehber-sec-rastgele gl-cip gl-cip-tik" + (seciliYuz === null ? " secili" : ""), () => yuzSec(null), "Seçimi kaldır: her açılışta başka bir yüz gelir");
            rast.setAttribute("aria-pressed", seciliYuz === null ? "true" : "false");
            ust.append(elYap("b", "", "Görselim"), elYap("span", "rehber-ayar-secili", !kisiHam ? "Yüz görseli yüklenemedi" : seciliYuz === null ? "Sohbetteki görseliniz: rastgele" : "Sohbetteki görseliniz: " + (seciliYuz + 1) + ". yüz"),
                rast, dgm("Kapat", "rehber-ayar-kapat", () => ayarAc("")));
            ayarPanel.appendChild(ust);
            if (kisiHam) for (let no = 0; no < yuzAdet; no++) {
                const n = no, k = dgm("", "rehber-ayar-kutu rehber-sec-kutu" + (n === seciliYuz ? " secili" : ""), () => yuzSec(n), (n + 1) + ". yüzle sohbet et");
                k.setAttribute("aria-pressed", n === seciliYuz ? "true" : "false");
                const yuv = elYap("span", "rehber-ayar-yuv"), g = new Image();
                g.alt = ""; g.draggable = false;
                try { g.src = kisiGorsel(n, 192); } catch (e) { /* çizilemedi */ }
                yuv.appendChild(g);
                k.append(yuv, elYap("span", "rehber-ayar-ad", (n + 1) + ". yüz"));
                izgara.appendChild(k);
            }
            ayarPanel.appendChild(izgara);
            if (gorselHata) ayarPanel.appendChild(elYap("div", "rehber-ayar-hata", gorselHata));
            return;
        }
        /* ---- AYAR (yönetici) ---- */
        const kirli = ayarKirli();
        ust.append(elYap("b", "", "Görsel Ayarı"), elYap("span", "rehber-ayar-durum kts-cip " + (kirli ? "sari" : "yesil"), kirli ? "Kaydedilmedi" : "Kaydedildi"));
        const bosluk = elYap("span", "rehber-ayar-secili", "");
        if (kapatHedef !== null) ust.append(elYap("b", "gp-sil-soru rehber-ayar-soru", "Kaydedilmeyen değişiklik var; kapatılsın mı?"), dgm("Evet, Kapat", "rehber-ayar-kapat-evet", () => { const h = kapatHedef; kapatHedef = null; ayarAc(h); }),
            dgm("Vazgeç", "rehber-ayar-kapat-vazgec", () => { kapatHedef = null; ayarCiz(); }));
        else ust.append(bosluk, dgm("Kapat", "rehber-ayar-kapat", () => ayarGec("")));
        ayarPanel.appendChild(ust);
        const durumYaz = () => { const c = ayarPanel && ayarPanel.querySelector(".rehber-ayar-durum"), kr = ayarKirli(); if (!c) return;
            c.textContent = kr ? "Kaydedilmedi" : "Kaydedildi"; c.classList.toggle("sari", kr); c.classList.toggle("yesil", !kr);
            const kb = ayarPanel.querySelector(".rehber-ayar-kaydet"); if (kb) kb.disabled = !kr || ayarIs; };
        /* kutu(ad, sinif, al, koy, sifirla, ciz, olcu): al() geçerli kesim; koy(k) yeni kesim; ciz(boy) görsel */
        const kutu = (ad, sinif, al, koy, sifirla, ciz, olcu) => {
            const k = elYap("div", "rehber-ayar-kutu " + sinif);
            const yuv = elYap("div", "rehber-ayar-yuv");
            const g = new Image();
            g.alt = ""; g.draggable = false;
            const tazele = () => { try { g.src = ciz(192); } catch (e) { /* çizilemedi */ } durumYaz(); };
            yuv.appendChild(g);
            let sur = null;
            yuv.addEventListener("pointerdown", e => { if (e.button !== undefined && e.button !== 0) return; e.preventDefault();
                sur = { x: e.clientX, y: e.clientY, k: al().slice() }; try { yuv.setPointerCapture(e.pointerId); } catch (err) { /* eski tarayıcı */ } });
            yuv.addEventListener("pointermove", e => { if (!sur) return;
                const r = yuv.getBoundingClientRect(), o = olcu(), kenar = sur.k[2] * o[0];        /* kenar: kaynak piksel */
                koy([sur.k[0] - (e.clientX - sur.x) * kenar / r.width / o[0], sur.k[1] - (e.clientY - sur.y) * kenar / r.height / o[1], sur.k[2]]); tazele(); });
            const birak = e => { if (!sur) return; sur = null; try { yuv.releasePointerCapture(e.pointerId); } catch (err) { /* yakalanmamış */ } };
            yuv.addEventListener("pointerup", birak);
            yuv.addEventListener("pointercancel", () => { sur = null; });
            const yakin = kat => { const c = al(); koy([c[0], c[1], Math.max(0.1, Math.min(4, c[2] * kat))]); tazele(); };
            yuv.addEventListener("wheel", e => { e.preventDefault(); yakin(e.deltaY < 0 ? 0.95 : 1 / 0.95); }, { passive: false });
            const dg = elYap("div", "rehber-ayar-dg");
            dg.append(dgm("−", "", () => yakin(1 / 0.92), "Uzaklaştır"), dgm("+", "", () => yakin(0.92), "Yakınlaştır"), dgm("Sıfırla", "", () => { sifirla(); tazele(); }, "Varsayılan kesime dön"));
            k.append(yuv, elYap("span", "rehber-ayar-ad", ad), dg);
            izgara.appendChild(k);
            return tazele;
        };
        const vars = ayarKur(VARSAYILAN_KESIM);
        const tazeleler = [];
        if (robotHam) tazeleler.push(kutu("Asistan", "robot", () => kesimMi(ayar.robot) ? ayar.robot : robotOto(), k => { ayar.robot = k; robotYaz(); },
            () => { ayar.robot = vars.robot ? vars.robot.slice() : null; robotYaz(); }, boy => kes(robotHam, 0, 0, robotHam.naturalWidth, robotHam.naturalHeight, kesimMi(ayar.robot) ? ayar.robot : robotOto(), boy),
            () => [robotHam.naturalWidth, robotHam.naturalHeight]));
        if (kisiHam) for (let no = 0; no < yuzAdet; no++) {
            const n = no;
            tazeleler.push(kutu((n + 1) + ". yüz", "", () => kisiKesim(n), k => { ayar.yuzler[n] = k; if (n === kisiNo) kisiYaz(); },
                () => { if (vars.yuzler[n]) ayar.yuzler[n] = vars.yuzler[n].slice(); else delete ayar.yuzler[n]; if (n === kisiNo) kisiYaz(); }, boy => kisiGorsel(n, boy), () => { const h = hucre(n); return [h[2], h[3]]; }));
        }
        ayarPanel.appendChild(izgara);
        const alt = elYap("div", "rehber-ayar-alt");
        const kaydet = dgm(ayarIs ? "Kaydediliyor" : "Herkes İçin Kaydet", "rehber-ayar-kaydet", () => {
            if (ayarIs || !ayarKirli()) return;
            ayarIs = true; gorselHata = ""; ayarCiz();
            const govde = ayarGovde(ayar), varsayilan = JSON.stringify(govde) === JSON.stringify(ayarGovde(vars));
            /* (varsayılan değerlere dönüldüyse kayıt kaldırılır: sunucuda ayrı bir kopya tutulmaz) */
            gorselIstek(varsayilan ? "kesim_sil" : "kesim_kaydet", varsayilan ? {} : { kesim: govde }).then(j => {
                ayarIs = false;
                if (j.tamam) { kayitliAyar = ayarKur(j.kesim) || ayarKur(VARSAYILAN_KESIM); ayar = ayarKopya(kayitliAyar); robotYaz(); kisiYaz(); }
                else { gorselHata = "Kaydedilemedi: " + j.hata; if (typeof j.yonetici === "boolean") { yonetici = j.yonetici; yetkiYaz(); } }
                if (ayarPanel) ayarCiz();
            });
        }, "Bu kesimler herkesin sohbetinde geçerli olur");
        kaydet.classList.add("gp-ana-btn");
        kaydet.disabled = !kirli || ayarIs;
        alt.append(kaydet, dgm("Varsayılana Dön", "rehber-ayar-hepsi", () => { ayar = ayarKur(VARSAYILAN_KESIM); robotYaz(); kisiYaz(); ayarCiz(); }, "Bütün kesimleri varsayılan değerlere döndür (kaydetmek için «Herkes İçin Kaydet»)"));
        if (gorselHata) alt.appendChild(elYap("div", "rehber-ayar-hata", gorselHata));
        ayarPanel.appendChild(alt);
        tazeleler.forEach(f => f());
    }
    /* ayarAc(mod): "secim" / "ayar" açar, "" kapatır. Ayardan çıkarken kaydedilmeyen değişiklik atılır. */
    function ayarAc(mod) {
        if (mod === "ayar" && !yonetici) return;
        if (ayarPanel && ayarMod === "ayar" && mod !== "ayar") { ayar = ayarKopya(kayitliAyar); robotYaz(); kisiYaz(); }
        if (mod && !ayarPanel) { ayarPanel = elYap("div", "rehber-ayar"); pencere.insertBefore(ayarPanel, liste); }
        if (!ayarPanel) return;
        ayarMod = mod; kapatHedef = null; gorselHata = "";
        liste.hidden = !!mod;
        giris.hidden = !!mod;
        pencere.classList.toggle("ayarda", !!mod);
        secDugme.setAttribute("aria-pressed", mod === "secim" ? "true" : "false");
        ayarDugme.setAttribute("aria-pressed", mod === "ayar" ? "true" : "false");
        if (mod) ayarCiz(); else { ayarPanel.remove(); ayarPanel = null; asagi(); }
        ekranOrnekCiz();
    }
    /* ayarGec(mod): kaydedilmemiş ayar varken önce sorar (iki adım); yoksa doğrudan geçer */
    function ayarGec(mod) {
        if (ayarPanel && ayarMod === "ayar" && mod !== "ayar" && ayarKirli()) { kapatHedef = mod; ayarCiz(); return; }
        ayarAc(mod);
    }
    secDugme.onclick = () => ayarGec(ayarMod === "secim" ? "" : "secim");
    ayarDugme.onclick = () => ayarGec(ayarMod === "ayar" ? "" : "ayar");

    /* HAFİF BELLEK: konuşmanın özeti ve son mesajlar tarayıcıda, çalışma başına saklanır. Her soruda özet ve
       son mesajlar rehbere gider; konuşma uzayınca eski mesajlar sunucuda özete katılır (rehber_ozet). */
    const BELLEK_ANAHTARI = "amp_rehber_bellek:";
    const OZET_ESIGI = 8, SON_MESAJ = 4;
    const gecmis = [];                 // [{rol: "kullanici" | "rehber", metin}]
    let ozet = "", bellekKimlik = null, ozetleniyor = false;
    const bellekYaz = () => {
        try { localStorage.setItem(BELLEK_ANAHTARI + OTURUM_ID, JSON.stringify({ ozet: ozet, gecmis: gecmis.slice(-12) })); } catch (e) { /* saklanamaz */ }
    };
    /* Çalışma değiştiyse (ya da ilk kez) o çalışmanın belleği okunur. Doner: değişti mi. */
    const bellekOku = () => {
        if (bellekKimlik === OTURUM_ID) return false;
        bellekKimlik = OTURUM_ID;
        gecmis.length = 0;
        ozet = "";
        try {
            const b = JSON.parse(localStorage.getItem(BELLEK_ANAHTARI + OTURUM_ID) || "null");
            if (b && typeof b === "object") {
                ozet = String(b.ozet || "").slice(0, 1200);
                (Array.isArray(b.gecmis) ? b.gecmis : []).forEach(m => {
                    if (m && (m.rol === "kullanici" || m.rol === "rehber") && typeof m.metin === "string") gecmis.push(Object.assign({ rol: m.rol, metin: m.metin.slice(0, 6000) }, m.genel ? { genel: true } : {}));
                });
            }
        } catch (e) { /* bellek okunamadı: boş başlar */ }
        return true;
    };
    const ozetGuncelle = () => {
        if (ozetleniyor || gecmis.length <= OZET_ESIGI) return;
        const eski = gecmis.slice(0, gecmis.length - SON_MESAJ), kimlik = OTURUM_ID;
        ozetleniyor = true;
        fetch(getWebAppBackendUrl("rehber_ozet"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID, ozet: ozet, mesajlar: eski })
        }).then(r => r.json()).then(j => {
            if (!j.tamam || typeof j.ozet !== "string" || !j.ozet.trim() || kimlik !== OTURUM_ID) return;
            ozet = j.ozet.trim();
            gecmis.splice(0, Math.min(eski.length, Math.max(0, gecmis.length - SON_MESAJ)));
            bellekYaz();
        }).catch(() => { /* özet alınamadı: mesajlar bellekte kalır, sonra yeniden denenir */ })
          .finally(() => { ozetleniyor = false; });
    };
    let mesgulR = false;
    const ORNEKLER = ["Şu an hangi adımdayım, burada ne yapılıyor?", "Bütün iş akışını kısaca anlat.",
                      "IV nedir, nasıl okunur?", "Kodun kararı ile dil modelinin kararı arasındaki fark ne?"];
    /* ---- EKRAN BİLGİSİ: her soruyla giden «şu an ekranda ne var» ----
       sayfa: açık sayfa; analiz: açık analiz alanı; kaynak_tablo: Kaynak Tablolar'da açık sekme (tablonun adı ya da
       «#birlestirme»); pano: Gösterge Paneli'nde açık panonun kimliği; not_id / tahta_id: Notlar'da / Tasarım Tahtası'nda
       açık kaydın kimliği; basliklar: EKRANDA GÖRÜNEN başlıklar (yukarıdan
       aşağı, en çok 40; tablo hücrelerindeki değerler GİTMEZ). Tablonun ve panonun içeriğini sunucu kendi kaydından okur. */
    const BASLIK_SECICI = "h1, h2, h3, h4, [role='heading'], .kts-bolum-bas > b, .blok-ad, .gp-kart-baslik, .gp-pano-ad, .dg-sekme.secili .kts-sekme-ad";
    const ekranBilgisi = () => {
        const sayfa = acikSayfa(), kok = sayfalar[sayfa], e = { sayfa: sayfa, basliklar: [] };
        try {
            if (sayfa === "calisma" && ANALIZ_DAR.acik) { const b = document.querySelector("#sol-bar .ust-sekme.analiz-sekme.aktif"); if (b) e.analiz = b.textContent.trim().slice(0, 60); }
            const sk = kok && kok.querySelector(".kts-sekme.secili");
            if (sayfa === "calisma" && sk && sk.getClientRects().length) e.kaynak_tablo = sk.dataset.tablo || "";
            if (sayfa === "dashboard" && GP.acik && GP.acik.pano) e.pano = GP.acik.pano.id;
            /* (Notlar / Tasarım Tahtası: açık kaydın kimliği gider; içeriğini sunucu kullanıcının KENDİ kaydından okur) */
            if (sayfa === "notlar" && NT.acik) e.not_id = NT.acik.id;
            if (sayfa === "tasarim" && TT.acik) e.tahta_id = TT.acik.id;
            if (kok) kok.querySelectorAll(BASLIK_SECICI).forEach(el => {
                if (e.basliklar.length >= 40) return;
                const r = el.getBoundingClientRect();
                if (!r.width || !r.height || r.bottom < 0 || r.top > window.innerHeight) return;
                const t = el.textContent.replace(/\s+/g, " ").trim().slice(0, 120);
                if (t && e.basliklar.indexOf(t) === -1) e.basliklar.push(t);
            });
        } catch (hata) { /* ekran okunamadı: yalnız sayfa gider */ }
        return e;
    };
    /* Boş sohbette gösterilen örnek sorular: ilk ikisi BULUNULAN EKRANA göre (pano açıksa pano, tablo sekmesi açıksa
       tablo), sonra genel ikisi. */
    /* ekranOrnekleri: BULUNULAN EKRANLA ilgili, asistanın cevaplayabildiği sorular (en çok üç). Asistan bu ekranların
       bilgisini sunucudan alır (rehber.py: SAYFA_BILGISI, açık tablo / pano, ekrandaki başlıklar). */
    const ekranOrnekleri = e => {
        if (e.pano) return ["Bu panodaki kartları yorumla.", "Bu panoda dikkat çeken ne?", "Bu panoya hangi kartları ekleyebilirim?"];
        if (e.sayfa === "dashboard") return ["Gösterge Paneli ne işe yarar?", "Hangi analiz kartlarını ekleyebilirim?", "Pano nasıl oluşturulur?"];
        if (e.kaynak_tablo && e.kaynak_tablo !== "#birlestirme") return ["Bu tabloda sırada ne yapmalıyım?", "Bu tabloda boş oranı en yüksek kolonlar hangileri?", "Bu tabloda hangi bloklar onaylandı?"];
        if (e.sayfa === "notlar") return e.not_id ? ["Notlar sayfasında neler yapabilirim?", "Açık notumu özetle.", "Silinen notu nasıl geri getiririm?"]
            : ["Notlar sayfasında neler yapabilirim?", "Silinen notu nasıl geri getiririm?", "Dil modeli notumda neler yapabilir?"];
        if (e.sayfa === "tasarim") return e.tahta_id ? ["Tasarım Tahtası'nda neler çizebilirim?", "Açık tahtadaki akışı anlat.", "Şema önerisi nasıl çalışır?"]
            : ["Tasarım Tahtası'nda neler çizebilirim?", "Şema önerisi nasıl çalışır?", "Çizimi resim olarak nasıl indiririm?"];
        if (e.sayfa === "anasayfa") return ["Bu platformda neler yapabilirim?", "Bütün iş akışını kısaca anlat.", "Notlar ve Tasarım Tahtası ne işe yarar?"];
        return ["Şu an hangi adımdayım, burada ne yapılıyor?", "Bu ekranda neler var?", "Bu adımdan sonra ne geliyor?"];
    };
    const ornekSorular = () => {
        const e = ekranBilgisi();
        if (e.pano || e.sayfa === "dashboard" || e.sayfa === "notlar" || e.sayfa === "tasarim" || (e.kaynak_tablo && e.kaynak_tablo !== "#birlestirme")) return ekranOrnekleri(e).slice(0, 2).concat([ORNEKLER[2], ORNEKLER[1]]);
        return ORNEKLER;
    };
    /* SOHBET SÜRERKEN de ekranla ilgili örnek sorular: yazma kutusunun üstündeki satır (boş sohbette gizli: orada örnekler
       listede durur). Pencere açılınca, cevap gelince ve pencereye girilince bulunulan ekrana göre yenilenir. */
    function ekranOrnekCiz() {
        const gizle = bosMu || !!ayarPanel;
        ekranOrnek.hidden = gizle;
        if (gizle) { ekranOrnek.textContent = ""; return; }
        const sorular = ekranOrnekleri(ekranBilgisi()), imza = sorular.join("|") + (mesgulR ? "#" : "");
        if (ekranOrnek.dataset.imza === imza && ekranOrnek.childElementCount) return;
        ekranOrnek.dataset.imza = imza;
        ekranOrnek.textContent = "";
        sorular.forEach(t => { const b = elYap("button", "", t); b.type = "button"; b.disabled = mesgulR; b.onclick = () => sor(t); ekranOrnek.appendChild(b); });
    }
    let bosMu = false;             /* listede yalnız karşılama ve örnek sorular var: pencere açılınca ekrana göre yenilenir */
    const asagi = () => { liste.scrollTop = liste.scrollHeight; };
    /* Her mesaj bir SATIR: yuvarlak görsel + balon. Asistanın görseli solda, kullanıcınınki sağda. */
    /* ek: { genel: platform dışı cevap («Genel bilgi» etiketi), sayilar: asistana verilen bilgide OLMAYAN sayılar } */
    const msjEkle = (rol, metin, sinif, ek) => {
        const satir = elYap("div", "rehber-satir " + rol);
        const m = elYap("div", "rehber-msj " + rol + (sinif ? " " + sinif : ""));
        if (ek && ek.genel) { const et = elYap("span", "rehber-genel-etiket", "Genel bilgi"); et.title = "Bu cevap dil modelinin genel bilgisidir; platformun verisine dayanmaz"; m.appendChild(et); }
        if (rol === "rehber" && sinif !== "bekle") m.appendChild(balonIcerikYap("bot", metin, false));
        else m.textContent = metin;
        if (ek && ek.sayilar && ek.sayilar.length) {
            const u = elYap("div", "rehber-sayi-uyari", "");
            u.append(elYap("b", "", "Denetleyin"), elYap("span", "", "Şu sayılar asistana verilen bilgide yok: " + ek.sayilar.join(" · ")));
            u.title = "Dil modeli hesap yapmaz. Bu sayıları kendisi hesaplamış ya da tahmin etmiş olabilir; kartın kendisindeki sayıya bakın.";
            m.appendChild(u);
        }
        satir.append(yuzYap(rol), m);
        liste.appendChild(satir);
        asagi();
        return m;
    };
    const msjSil = m => { const sr = m.closest(".rehber-satir"); (sr || m).remove(); };
    const bosCiz = () => {
        liste.textContent = "";
        if (ozet || gecmis.length) {
            /* Önceki konuşma hatırlanıyor: son mesajlar gösterilir, öncesi özet olarak rehbere gider. */
            const n = elYap("div", "rehber-bellek-not", ozet ? "Önceki konuşmalarınız özet olarak hatırlanıyor; kaldığınız yerden sürdürebilirsiniz."
                : "Önceki konuşmanız hatırlanıyor.");
            n.style.cssText = "font-size:0.86em;opacity:0.72;text-align:center;padding:2px 6px 6px;";
            liste.appendChild(n);
            gecmis.forEach(m => msjEkle(m.rol, m.metin, m.genel ? "genel" : "", m.genel ? { genel: true } : null));
            bosMu = false;
            ekranOrnekCiz();
            return;
        }
        bosMu = true;
        ekranOrnekCiz();
        msjEkle("rehber", "Merhaba. Platformu, bulunduğunuz ekranı, açık çalışmanın modelini ya da genel bir konuyu sorabilirsiniz: hangi adımda ne yapılıyor, bu ekranda ne var, model nasıl çıktı, bir ölçü ne anlama geliyor.");
        const o = elYap("div", "rehber-ornekler");
        ornekSorular().forEach(t => { const b = elYap("button", "", t); b.type = "button"; b.onclick = () => sor(t); o.appendChild(b); });
        liste.appendChild(o);
    };
    function sor(metinDisaridan) {
        const metin = String(metinDisaridan || yazi.value || "").trim();
        if (!metin || mesgulR) return;
        if (bellekOku()) bosCiz();                       // çalışma değiştiyse o çalışmanın belleği
        yazi.value = "";
        yazi.style.height = "auto";
        const ornek = liste.querySelector(".rehber-ornekler");
        if (ornek) ornek.remove();
        bosMu = false;
        msjEkle("kullanici", metin);
        const bekle = msjEkle("rehber", "Yazıyor…", "bekle");
        mesgulR = true;
        yolla.disabled = true;
        ekranOrnekCiz();
        fetch(getWebAppBackendUrl("rehber_sohbet"), {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ oturum_id: OTURUM_ID, mesaj: metin, gecmis: gecmis.slice(-6).map(m => ({ rol: m.rol, metin: m.metin })), ozet: ozet, ekran: ekranBilgisi() })
        }).then(r => r.json()).then(j => {
            msjSil(bekle);
            if (!j.tamam) { msjEkle("rehber", j.hata || "Asistan şu an cevap veremiyor.", "hata"); return; }
            msjEkle("rehber", j.cevap, j.konu_disi ? "dis" : j.genel ? "genel" : "", { genel: !!j.genel, sayilar: j.yeni_sayilar || [] });
            if (!j.konu_disi) gecmis.push({ rol: "kullanici", metin: metin }, Object.assign({ rol: "rehber", metin: j.cevap }, j.genel ? { genel: true } : {}));
            if (gecmis.length > 24) gecmis.splice(0, gecmis.length - 24);
            bellekYaz();
            ozetGuncelle();
        }).catch(() => {
            msjSil(bekle);
            msjEkle("rehber", "Asistana ulaşılamadı; biraz sonra yeniden deneyin.", "hata");
        }).finally(() => { mesgulR = false; yolla.disabled = false; ekranOrnekCiz(); if (!pencere.hidden) yazi.focus({ preventScroll: true }); });
    }
    yolla.onclick = () => sor();
    yazi.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sor(); } });
    yazi.addEventListener("input", () => { yazi.style.height = "auto"; yazi.style.height = Math.min(yazi.scrollHeight, 96) + "px"; });
    temizle.title = "Konuşmayı ve hatırlananları sil";
    temizle.onclick = () => {
        gecmis.length = 0;
        ozet = "";
        try { localStorage.removeItem(BELLEK_ANAHTARI + OTURUM_ID); } catch (e) { /* silinemedi */ }
        bosCiz();
    };

    /* KONUM: düğme ekranın içinde kalır; pencere düğmenin yanında (sığdığı tarafta) açılır.
       SAYFA ÖLÇEKLİ ÇİZİLEBİLİR (yakınlaştırma): fare ve getBoundingClientRect EKRAN pikseli verir,
       style.left / top ise ölçeklenmemiş pikseldir. Hesap ekran pikseliyle yapılır, yazarken ölçeğe bölünür. */
    const olcek = () => { const g = dugme.getBoundingClientRect().width; return (g && dugme.offsetWidth) ? g / dugme.offsetWidth : 1; };
    const sinirla = (x, y) => { const d = dugme.getBoundingClientRect();
        return [Math.max(4, Math.min(window.innerWidth - d.width - 4, x)), Math.max(4, Math.min(window.innerHeight - d.height - 4, y))]; };
    /* BÜYÜK KİP: pencere ekranı kaplar (kenarda 12 piksel boşluk); tercih hatırlanır. */
    const BUYUK_ANAHTARI = "amp_rehber_buyuk";
    let buyuk = false;
    try { buyuk = localStorage.getItem(BUYUK_ANAHTARI) === "1"; } catch (e) { buyuk = false; }
    const buyukYaz = () => {
        pencere.classList.toggle("buyuk", buyuk);
        buyut.textContent = buyuk ? "Küçült" : "Büyüt";
        buyut.title = buyuk ? "Pencereyi düğmenin yanındaki boyutuna döndür" : "Pencereyi ekranı kaplayacak kadar büyüt";
        buyut.setAttribute("aria-pressed", buyuk ? "true" : "false");
        tut.style.display = buyuk ? "none" : "";
        kenarUst.style.display = kenarYan.style.display = buyuk ? "none" : "";
        /* Büyük pencere açıkken yuvarlak düğme gizlenir (pencerenin kenarından yarım görünmesin); kapanınca geri gelir. */
        dugme.style.visibility = buyuk && !pencere.hidden ? "hidden" : "";
    };
    const pencereYerlestir = () => {
        if (pencere.hidden) return;
        if (buyuk) {
            const zb = olcek(), b = 12;
            pencere.style.maxWidth = "none";
            pencere.style.maxHeight = "none";
            pencere.style.left = (b / zb) + "px";
            pencere.style.top = (b / zb) + "px";
            pencere.style.width = ((window.innerWidth - 2 * b) / zb) + "px";
            pencere.style.height = ((window.innerHeight - 2 * b) / zb) + "px";
            return;
        }
        const z = olcek();
        const d = dugme.getBoundingClientRect(), pr = pencere.getBoundingClientRect(), pw = pr.width, ph = pr.height, bosluk = 10;
        let x = d.right + bosluk, solda = false;
        if (x + pw > window.innerWidth - 8) { x = d.left - bosluk - pw; solda = true; }          // sağa sığmıyorsa sola
        /* Tutamak düğmeden UZAK üst köşede: pencere düğmenin sağındaysa sağ üstte, solundaysa sol üstte. */
        pencere.dataset.taraf = solda ? "sol" : "sag";
        tut.style.left = solda ? "0" : "auto";
        tut.style.right = solda ? "auto" : "0";
        tut.style.cursor = solda ? "nwse-resize" : "nesw-resize";
        if (x < 8) x = Math.max(8, Math.min(window.innerWidth - pw - 8, d.left));
        const y = Math.max(8, Math.min(window.innerHeight - ph - 8, d.bottom - ph));
        pencere.style.left = (x / z) + "px";
        pencere.style.top = (y / z) + "px";
    };
    /* x, y: ekran pikseli. */
    const konumKoy = (x, y, kaydet) => {
        const z = olcek();
        const [sx, sy] = sinirla(x, y);
        dugme.style.left = (sx / z) + "px";
        dugme.style.top = (sy / z) + "px";
        if (kaydet) { try { localStorage.setItem(KONUM_ANAHTARI, JSON.stringify([sx / z, sy / z])); } catch (e) { /* yer hatırlanmaz */ } }
        pencereYerlestir();
    };
    /* İLK YER: kayıtlı yer varsa o; yoksa EN SOLDA, ekran yüksekliğinin üçte ikisinde (sol menünün boş
       bölgesi). Yer her zaman ekran pikseliyle hesaplanır ve ekranın içine çekilir. (Önceki sürümde
       varsayılan yer yalnız stil dosyasındaydı: sayfa 1'den büyük ölçekle çizilen geniş ekranlarda düğme
       ekranın ALTINA taşıyor, hiç görünmüyordu.) Düğme görünür olunca çağrılır (gizliyken ölçek okunamaz). */
    let konumHazir = false;
    const ilkKonum = () => {
        const z = olcek();
        let k = null;
        try { k = JSON.parse(localStorage.getItem(KONUM_ANAHTARI) || "null"); } catch (e) { k = null; }
        if (Array.isArray(k) && k.length === 2 && isFinite(k[0]) && isFinite(k[1])) konumKoy(Number(k[0]) * z, Number(k[1]) * z, false);
        else konumKoy(8, Math.round(window.innerHeight * 0.66), false);
        konumHazir = true;
    };
    /* Düğme ekranın dışında kaldıysa (ölçek ya da pencere boyu sonradan değişti) içeri çekilir. */
    const icerideTut = () => {
        if (dugme.hidden || surukle) return;
        const d = dugme.getBoundingClientRect();
        if (!d.width) return;
        if (d.left < 0 || d.top < 0 || d.right > window.innerWidth || d.bottom > window.innerHeight) konumKoy(d.left, d.top, false);
    };
    const ac = durum => {
        pencere.hidden = !durum;
        pencere.style.display = durum ? "flex" : "none";
        /* Açıkken halka kalınlaşır (dış halka); düğmenin zemini ve görseli değişmez. */
        dugme.style.boxShadow = durum ? "0 0 0 3px var(--kirmizi,#d0141a), 0 4px 14px rgba(0,0,0,0.28)" : "0 4px 14px rgba(0,0,0,0.28)";
        dugme.classList.toggle("acik", durum);
        dugme.setAttribute("aria-expanded", durum ? "true" : "false");
        if (!durum) buyukYaz();
        if (durum) {
            if (bellekOku() || !liste.childElementCount || (bosMu && !mesgulR)) bosCiz();      /* (boş sohbet: örnek sorular ekrana göre) */
            ekranOrnekCiz();
            buyukYaz();
            if (!buyuk) boyutKoy();
            pencereYerlestir();
            asagi();
            yazi.focus({ preventScroll: true });
        }
    };
    kapat.onclick = () => ac(false);
    buyut.onclick = () => {
        buyuk = !buyuk;
        try { localStorage.setItem(BUYUK_ANAHTARI, buyuk ? "1" : "0"); } catch (e) { /* hatırlanmaz */ }
        buyukYaz();
        if (!buyuk) {
            /* düğmenin yanındaki boyut: kayıtlı boyut varsa o, yoksa varsayılan */
            pencere.style.width = "380px";
            pencere.style.height = "520px";
            pencere.style.maxWidth = "calc(100vw - 24px)";
            pencere.style.maxHeight = "calc(100vh - 24px)";
            boyutKoy();
        }
        pencereYerlestir();
        asagi();
        yazi.focus({ preventScroll: true });
    };
    /* DIŞARI TIKLAYINCA KAPANIR: pencerenin ve düğmenin dışındaki herhangi bir yere basılınca. */
    document.addEventListener("pointerdown", e => {
        if (pencere.hidden || boyut) return;
        if (pencere.contains(e.target) || dugme.contains(e.target)) return;
        ac(false);
    }, true);
    /* BOYUT: tutamak sürüklenince genişlik ve yükseklik değişir (ekranın içinde, en az 300 x 300);
       pencere düğmenin yanında kalır. Boyut hatırlanır. Ölçüler ölçeklenmemiş pikseldir (bkz. olcek). */
    const BOYUT_ANAHTARI = "amp_rehber_boyut", EN_AZ = 300;
    let boyut = null;
    const boyutSinirla = (w, h) => { const z = olcek();
        return [Math.max(EN_AZ, Math.min((window.innerWidth - 16) / z, w)), Math.max(EN_AZ, Math.min((window.innerHeight - 16) / z, h))]; };
    function boyutKoy(w, h, kaydet) {
        if (w === undefined) {
            try { const k = JSON.parse(localStorage.getItem(BOYUT_ANAHTARI) || "null"); if (Array.isArray(k) && k.length === 2) { w = Number(k[0]); h = Number(k[1]); } } catch (e) { /* varsayılan */ }
            if (!isFinite(w) || !isFinite(h)) return;
        }
        const [sw, sh] = boyutSinirla(w, h);
        pencere.style.width = sw + "px";
        pencere.style.height = sh + "px";
        pencere.style.maxWidth = "none";
        pencere.style.maxHeight = "none";
        if (kaydet) { try { localStorage.setItem(BOYUT_ANAHTARI, JSON.stringify([Math.round(sw), Math.round(sh)])); } catch (e) { /* hatırlanmaz */ } }
        pencereYerlestir();
    }
    /* tur: "k" köşe (genişlik + yükseklik), "u" üst kenar (yalnız yükseklik), "y" yan kenar (yalnız genişlik) */
    const boyutBagla = (el, tur) => {
        el.addEventListener("pointerdown", e => {
            if (buyuk || (e.button !== undefined && e.button !== 0)) return;
            e.preventDefault();
            const z = olcek(), r = pencere.getBoundingClientRect();
            boyut = { x: e.clientX, y: e.clientY, w: r.width / z, h: r.height / z, z: z, sol: pencere.dataset.taraf === "sol", tur: tur, el: el, bitti: false };
            el.classList.add("suruyor");
            try { el.setPointerCapture(e.pointerId); } catch (err) { /* eski tarayıcı */ }
        });
        el.addEventListener("pointermove", e => {
            /* (yalnız BU tutamakla SÜREN çekme: bırakıldıktan hemen sonra başka kenarın üstünden geçen fare boyutu değiştirmesin) */
            if (!boyut || boyut.el !== el || boyut.bitti) return;
            const dx = (e.clientX - boyut.x) / boyut.z, dy = (e.clientY - boyut.y) / boyut.z;
            boyutKoy(boyut.tur === "u" ? boyut.w : boyut.w + (boyut.sol ? -dx : dx), boyut.tur === "y" ? boyut.h : boyut.h - dy, false);
        });
        el.addEventListener("pointerup", e => {
            if (!boyut || boyut.el !== el || boyut.bitti) return;
            try { el.releasePointerCapture(e.pointerId); } catch (err) { /* yakalanmamış */ }
            el.classList.remove("suruyor");
            const z = olcek(), r = pencere.getBoundingClientRect(), biten = boyut;
            biten.bitti = true;
            boyutKoy(r.width / z, r.height / z, true);
            setTimeout(() => { if (boyut === biten) boyut = null; }, 0);          // bırakma anındaki basış «dışarı tıklama» sayılmasın
        });
        el.addEventListener("pointercancel", () => { boyut = null; el.classList.remove("suruyor"); });
    };
    boyutBagla(tut, "k");
    boyutBagla(kenarUst, "u");
    boyutBagla(kenarYan, "y");
    /* HER SAYFADA görünür (Ana Sayfa, iş akışı, Gösterge Paneli ...): kullanıcı bulunduğu ekrandan ayrılmadan sorar.
       Düğme ekranın dışında kaldıysa (ölçek ya da pencere boyu değişti) içeri çekilir. */
    const gorunurluk = () => {
        if (!konumHazir) ilkKonum();
        icerideTut();
    };
    /* SÜRÜKLEME: 5 pikselden az oynadıysa tıklama sayılır (pencere açılır / kapanır). */
    let surukle = null;
    gorunurluk();
    setInterval(gorunurluk, 600);
    dugme.addEventListener("pointerdown", e => {
        if (e.button !== undefined && e.button !== 0) return;
        const d = dugme.getBoundingClientRect();
        surukle = { x: e.clientX, y: e.clientY, dx: e.clientX - d.left, dy: e.clientY - d.top, oynadi: false };
        try { dugme.setPointerCapture(e.pointerId); } catch (err) { /* eski tarayıcı */ }
    });
    dugme.addEventListener("pointermove", e => {
        if (!surukle) return;
        if (!surukle.oynadi && Math.hypot(e.clientX - surukle.x, e.clientY - surukle.y) < 5) return;
        surukle.oynadi = true;
        dugme.classList.add("suruklenir");
        konumKoy(e.clientX - surukle.dx, e.clientY - surukle.dy, false);
    });
    const birak = e => {
        if (!surukle) return;
        const oynadi = surukle.oynadi;
        surukle = null;
        dugme.classList.remove("suruklenir");
        try { dugme.releasePointerCapture(e.pointerId); } catch (err) { /* yakalanmamış */ }
        if (oynadi) { const d = dugme.getBoundingClientRect(); konumKoy(d.left, d.top, true); }
        else ac(pencere.hidden);
    };
    dugme.addEventListener("pointerup", birak);
    dugme.addEventListener("pointercancel", () => { surukle = null; dugme.classList.remove("suruklenir"); });
    /* Klavye: Enter / boşluk açar; ok tuşları taşır. */
    dugme.addEventListener("keydown", e => {
        const adim = { ArrowLeft: [-16, 0], ArrowRight: [16, 0], ArrowUp: [0, -16], ArrowDown: [0, 16] }[e.key];
        if (adim) { e.preventDefault(); const d = dugme.getBoundingClientRect(); konumKoy(d.left + adim[0], d.top + adim[1], true); }
        else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ac(pencere.hidden); }
    });
    document.addEventListener("keydown", e => { if (e.key === "Escape" && !pencere.hidden) { ac(false); dugme.focus(); } });
    window.addEventListener("resize", () => { const d = dugme.getBoundingClientRect(); konumKoy(d.left, d.top, false); });
})();



/* ============================ GÖSTERGE PANELİ ============================
   Kullanıcının kurduğu panolar (fe_agent/gosterge.py; uç: /gosterge_islem). İki görünüm:
     LİSTE : panolar ve renkli «+» kutusu (sıfırdan pano).
     PANO  : kartlar bir ızgarada. Kart başlığından SÜRÜKLENİP bırakılarak yeri, sağ alt köşesinden çekilerek BOYUTU
             (1-4 sütun, 1-3 satır) değişir; her değişiklik hemen kaydedilir. «+» kutusundan kart eklenir.
   Kartların sayıları sunucudan (tablonun kolon özetinden, kodla hesaplanmış); burada yalnız çizilir. Grafikler tek
   renklidir (büyüklük gösterir); değerler metin rengiyle yazar; her çubukta ipucu (üzerine gelince) tam değeri verir. */
const GP = { panolar: [], acik: null, tablolar: [], hata: "", mesgul: false, ekle: null, yuklendi: false };
function gpIstek(islem, ek) {
    GP.mesgul = true;
    return fetch(getWebAppBackendUrl("gosterge_islem"), { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.assign({ oturum_id: OTURUM_ID, islem: islem }, ek || {})) })
        .then(r => r.json()).then(j => {
            GP.mesgul = false; GP.yuklendi = true;
            if (j && j.panolar) GP.panolar = j.panolar;
            if (j && j.tablolar) GP.tablolar = j.tablolar;
            if (j && j.tamam) { GP.hata = ""; if (islem !== "liste") GP.acik = j.acik || null; }
            else GP.hata = (j && (j.hata === true ? j.cevap : j.hata)) || "Sunucu cevap vermedi.";
            gpCiz();
            gpIzle();
            return j;
        }).catch(() => { GP.mesgul = false; GP.hata = "Sunucuya ulaşılamadı; yeniden deneyin."; gpCiz(); return null; });
}
/* Tam veri hesabı sürerken açık pano belirli aralıkla yeniden istenir (bitince kartlar dolar). */
function gpIzle() {
    clearTimeout(GP.zamanlayici);
    const is_ = GP.acik && GP.acik.hesap && GP.acik.hesap.is;
    if (!is_ || is_.durum !== "calisiyor") return;
    GP.zamanlayici = setTimeout(() => {
        const s = document.getElementById("sayfa-dashboard");
        if (GP.acik && s && !s.classList.contains("gizli") && !GP.mesgul && !GP.suruklenen) gpIstek("ac", { id: GP.acik.pano.id }); else gpIzle();
    }, GP.izleMs || 5000);
}
const gpSure = sn => { sn = Math.max(0, Math.round(Number(sn) || 0)); const s = Math.floor(sn / 3600), d = Math.floor(sn % 3600 / 60), k = sn % 60; return (s ? s + " sa " : "") + (s || d ? d + " dk " : "") + k + " sn"; };
function gostergeAc() { if (GP.acik) gpIstek("ac", { id: GP.acik.pano.id }); else gpIstek("liste"); }
/* Kaynak Tablolar'dan: tablonun KALAN kolonlarıyla, kolon özetinden otomatik pano kurar ve Gösterge Paneli'ni açar. */
function gostergeTablodanOlustur(tablo, gorunen, kolonlar) {
    return gpIstek("olustur", { ad: gorunen, tablo: tablo, kolonlar: kolonlar }).then(j => { if (j && j.tamam) sayfaAc("dashboard"); return j; });
}
const gpTarih = z => { try { return new Date(Number(z) * 1000).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }); } catch (e) { return ""; } };
const gpSayi = v => (v === null || v === undefined ? BOS_SIMGE : Number.isInteger(Number(v)) ? ftBinlik(v) : ftOndalik(v, 2));
const gpDugme = (metin, sinif, tikla, baslik) => { const b = elYap("button", "dg-toplu-btn " + sinif, metin); b.type = "button"; if (baslik) { b.title = baslik; b.setAttribute("aria-label", baslik); } b.onclick = tikla; return b; };
const gpKaydet = () => gpIstek("kaydet", { id: GP.acik.pano.id, kartlar: GP.acik.kartlar.map(k => ({ id: k.id, tur: k.tur, kolon: k.kolon, kolon2: k.kolon2, olcu: k.olcu, kolonlar: k.kolonlar, kolonlar2: k.kolonlar2, olculer: k.olculer, hepsi: k.hepsi, boyut: k.boyut, kova: k.kova, deger: k.deger, metin: k.metin, ad: k.ad, adsiz: k.adsiz, g: k.g, y: k.y })) });
/* değerin yazımı: v.bicim "oran" ise yüzde; değilse sayı ve (varsa) birimi (varsayılan " satır") */
const gpDeger = (v, x) => v.bicim === "oran" ? ftOran(x) : gpSayi(x) + (v.birim !== undefined ? v.birim : " satır");

/* ---- kart içerikleri ---- */
function gpCubuklar(satirlar, enBuyuk, sinif) {
    /* yatay çubuklar: [etiket, oran (0-1), değer metni, soluk mu] */
    const l = elYap("div", "gp-cubuklar " + (sinif || ""));
    satirlar.forEach(s => {
        const r = elYap("div", "gp-cubuk-satir" + (s[3] ? " soluk" : ""));
        r.title = s[0] + ": " + s[2];
        const iz = elYap("span", "gp-cubuk-iz"), dolu = elYap("span", "gp-cubuk-dolu");
        dolu.style.width = (enBuyuk > 0 ? Math.max(0, Math.min(100, s[1] / enBuyuk * 100)) : 0) + "%";
        iz.appendChild(dolu);
        r.append(elYap("span", "gp-cubuk-ad", s[0]), iz, elYap("span", "gp-cubuk-deger", s[2]));
        l.appendChild(r);
    });
    return l;
}
function gpSvg(ad, oz) { const e = document.createElementNS("http://www.w3.org/2000/svg", ad); Object.keys(oz || {}).forEach(k => e.setAttribute(k, oz[k])); return e; }
function gpZaman(v) {
    /* aylık sütunlar: taban çizgisine oturur; uçlar yuvarlak; eksende yalnız ilk ve son ay ile en büyük değer yazar */
    const kutu = elYap("div", "gp-zaman"), G = 600, Y = 200, sol = 6, alt = 22, ust = 8, n = v.aylar.length;
    const enB = Math.max.apply(null, v.aylar.map(a => a[1]).concat([1]));
    const svg = gpSvg("svg", { viewBox: "0 0 " + G + " " + Y, class: "gp-zaman-svg", role: "img", "aria-label": "Aylara göre satır sayısı; " + n + " ay" });
    const adim = (G - 2 * sol) / n, gen = Math.max(2, Math.min(46, adim - 2));
    v.aylar.forEach((a, i) => {
        const h = Math.max(1, (Y - alt - ust) * a[1] / enB);
        const c = gpSvg("rect", { x: sol + i * adim + (adim - gen) / 2, y: Y - alt - h, width: gen, height: h, rx: Math.min(4, gen / 2), class: "gp-sutun" });
        const t = gpSvg("title"); t.textContent = a[0] + ": " + ftBinlik(a[1]) + " satır";
        c.appendChild(t); svg.appendChild(c);
    });
    svg.appendChild(gpSvg("line", { x1: sol, x2: G - sol, y1: Y - alt + 0.5, y2: Y - alt + 0.5, class: "gp-eksen" }));
    kutu.appendChild(svg);
    const alt_ = elYap("div", "gp-zaman-alt");
    alt_.append(elYap("span", "", v.aylar[0][0]), elYap("span", "", "En çok: " + ftBinlik(enB) + " satır"), elYap("span", "", v.aylar[n - 1][0]));
    kutu.appendChild(alt_);
    return kutu;
}
function gpKutu(v) {
    /* sayısal dağılım: %1 - %99 arası çizgi, %5 - %95 arası kutu, medyan çizgisi, ortalama noktası; değerler altta yazar */
    const kutu = elYap("div", "gp-dagilim-ozet"), d = {};
    v.degerler.forEach(x => { d[x[0]] = x[2]; });
    /* ölçek: %1 - %99 (yoksa %5 - %95, o da yoksa en küçük - en büyük); kutu: %25 - %75 (yoksa %5 - %95) */
    const ilk = adlar => { for (const x of adlar) if (d[x] !== undefined) return d[x]; return undefined; };
    const a = ilk(["p1", "p5", "min"]), b = ilk(["p99", "p95", "max"]), ceyrek = d.p25 !== undefined && d.p75 !== undefined;
    const kA = ceyrek ? d.p25 : d.p5, kB = ceyrek ? d.p75 : d.p95, kAd = ceyrek ? "%25 - %75" : "%5 - %95";
    if (a !== undefined && b !== undefined && b > a) {
        const yer = x => Math.max(0, Math.min(100, (x - a) / (b - a) * 100));
        const serit = elYap("div", "gp-serit");
        serit.setAttribute("role", "img"); serit.setAttribute("aria-label", "Dağılım: " + v.degerler.map(x => x[1] + " " + gpSayi(x[2])).join(", "));
        const cizgi = elYap("span", "gp-serit-cizgi"); serit.appendChild(cizgi);
        if (kA !== undefined && kB !== undefined) { const k = elYap("span", "gp-serit-kutu"); k.style.left = yer(kA) + "%"; k.style.width = Math.max(0.5, yer(kB) - yer(kA)) + "%"; k.title = kAd + ": " + gpSayi(kA) + " - " + gpSayi(kB); serit.appendChild(k); }
        if (d.medyan !== undefined) { const m = elYap("span", "gp-serit-medyan"); m.style.left = yer(d.medyan) + "%"; m.title = "Medyan: " + gpSayi(d.medyan); serit.appendChild(m); }
        if (d.ort !== undefined) { const o = elYap("span", "gp-serit-ort"); o.style.left = yer(d.ort) + "%"; o.title = "Ortalama: " + gpSayi(d.ort); serit.appendChild(o); }
        kutu.appendChild(serit);
    }
    const liste = elYap("div", "gp-deger-liste");
    v.degerler.forEach(x => { const h = elYap("span", "gp-deger"); h.append(elYap("span", "gp-deger-ad", x[1]), elYap("b", "", gpSayi(x[2]))); liste.appendChild(h); });
    kutu.appendChild(liste);
    return kutu;
}
function gpTon(i) { return "gp-ton-" + Math.max(0, Math.min(5, i)); }
function gpHistogram(v) {
    /* aralıklara göre satır sayısı: bitişik sütunlar (aralarında yüzey renginde ince boşluk), taban çizgisi; eksende
       aralığın başı ve sonu; aralığın altında / üstünde kalan ve boş satırlar altta ayrı yazar */
    const kutu = elYap("div", "gp-zaman gp-histogram"), G = 600, Y = 200, sol = 6, alt = 8, ust = 8, n = v.kovalar.length;
    const enB = Math.max.apply(null, v.kovalar.map(a => a[2]).concat([1]));
    const aralik = a => v.birer ? gpSayi(a[0]) : v.tam ? gpSayi(a[0]) + " - " + gpSayi(a[1] - 1) : gpSayi(a[0]) + " - " + gpSayi(a[1]);
    const svg = gpSvg("svg", { viewBox: "0 0 " + G + " " + Y, class: "gp-zaman-svg", role: "img", "aria-label": "Histogram; " + n + " aralık, " + ftBinlik(v.n) + " satır" });
    const adim = (G - 2 * sol) / n;
    v.kovalar.forEach((a, i) => {
        const h = a[2] ? Math.max(1, (Y - alt - ust) * a[2] / enB) : 0;
        const c = gpSvg("rect", { x: sol + i * adim + 1, y: Y - alt - h, width: Math.max(1, adim - 2), height: h, class: "gp-sutun gp-kova" });
        const t = gpSvg("title"); t.textContent = aralik(a) + ": " + ftBinlik(a[2]) + " satır";
        c.appendChild(t); svg.appendChild(c);
    });
    svg.appendChild(gpSvg("line", { x1: sol, x2: G - sol, y1: Y - alt + 0.5, y2: Y - alt + 0.5, class: "gp-eksen" }));
    kutu.appendChild(svg);
    const alt_ = elYap("div", "gp-zaman-alt");
    alt_.append(elYap("span", "", gpSayi(v.kovalar[0][0])), elYap("span", "", "En çok: " + ftBinlik(enB) + " satır"), elYap("span", "", gpSayi(v.birer ? v.kovalar[n - 1][0] : v.tam ? v.kovalar[n - 1][1] - 1 : v.kovalar[n - 1][1])));
    kutu.appendChild(alt_);
    const dis = [];
    if (v.alt) dis.push("Aralığın altında: " + ftBinlik(v.alt));
    if (v.ust) dis.push("Aralığın üstünde: " + ftBinlik(v.ust));
    if (v.bos) dis.push("Boş: " + ftBinlik(v.bos));
    if (dis.length) kutu.appendChild(elYap("div", "gp-dis-not", dis.join(" · ")));
    return kutu;
}
function gpEksenEtiketleri(et, sinif) {
    /* eksen etiketleri: az sayıdaysa hepsi (eşit aralıklı), çoksa yalnız ilk ve son */
    const d = elYap("div", "gp-eksen-et " + sinif + (et.length <= 8 ? " hepsi" : ""));
    (et.length <= 8 ? et : [et[0], et[et.length - 1]]).forEach(e => { const x = elYap("span", "", e); x.title = e; d.appendChild(x); });
    return d;
}
function gpIsi(v) {
    /* iki kolonun birlikte dağılımı (saçılım ve ısı haritası): hücre başına satır sayısı; hücrenin kırmızısı satır
       sayısıyla koyulaşır (tek renk, açıktan koyuya); yatay eksen soldan sağa, dikey eksen aşağıdan yukarı; ipucunda
       iki değer ve satır sayısı */
    const kutu = elYap("div", "gp-zaman gp-sacilim"), G = 600, Y = 220, sol = 6, alt = 6, ust = 6, nx = v.x.etiketler.length, ny = v.y.etiketler.length;
    const hx = (G - 2 * sol) / nx, hy = (Y - alt - ust) / ny;
    const svg = gpSvg("svg", { viewBox: "0 0 " + G + " " + Y, class: "gp-zaman-svg", preserveAspectRatio: "none", role: "img", "aria-label": v.x.ad + " ve " + v.y.ad + " birlikte dağılımı; " + ftBinlik(v.n) + " satır" });
    svg.appendChild(gpSvg("rect", { x: sol, y: ust, width: G - 2 * sol, height: Y - alt - ust, class: "gp-sacilim-zemin" }));
    v.hucreler.forEach(h => {
        const c = gpSvg("rect", { x: sol + h[0] * hx + 1, y: Y - alt - (h[1] + 1) * hy + 1, width: Math.max(1, hx - 2), height: Math.max(1, hy - 2), rx: 2, class: "gp-hucre", "fill-opacity": (0.12 + 0.88 * Math.sqrt(h[2] / v.en_cok)).toFixed(3) });
        const t = gpSvg("title");
        t.textContent = v.x.ad + ": " + v.x.etiketler[h[0]] + "; " + v.y.ad + ": " + v.y.etiketler[h[1]] + ": " + ftBinlik(h[2]) + " satır";
        c.appendChild(t); svg.appendChild(c);
    });
    const dikey = elYap("div", "gp-sacilim-dikey");
    dikey.append(gpEksenEtiketleri(v.y.etiketler.slice().reverse(), "dikey"), elYap("b", "gp-eksen-ad", v.y.ad));
    const govde = elYap("div", "gp-sacilim-govde");
    govde.append(dikey, svg);
    kutu.appendChild(govde);
    const yatay = elYap("div", "gp-sacilim-yatay");
    yatay.append(gpEksenEtiketleri(v.x.etiketler, "yatay"), elYap("b", "gp-eksen-ad", v.x.ad));
    kutu.appendChild(yatay);
    kutu.appendChild(elYap("div", "gp-dis-not", "En koyu hücre: " + ftBinlik(v.en_cok) + " satır" + (v.disarida ? " · Gösterilmeyen: " + ftBinlik(v.disarida) + " satır" : "")
        + (v.r !== null && v.r !== undefined ? " · Pearson: " + ftOndalik(v.r, 2) : "") + (v.spearman !== null && v.spearman !== undefined ? " · Spearman (yaklaşık): " + ftOndalik(v.spearman, 2) : "")
        + (v.cramers_v !== null && v.cramers_v !== undefined ? " · Cramér's V: " + ftOndalik(v.cramers_v, 2) : "")));
    return kutu;
}
function gpDegisim(v) {
    /* bir önceki aya göre değişim: artış taban çizgisinin üstünde kırmızı, azalış altında siyah; ipucunda oran */
    const kutu = elYap("div", "gp-zaman gp-degisim"), G = 600, Y = 200, sol = 6, ust = 8, alt = 8, n = v.aylar.length;
    const enB = Math.max.apply(null, v.aylar.map(a => Math.abs(a[1])).concat([1e-9])), orta = Y / 2;
    const svg = gpSvg("svg", { viewBox: "0 0 " + G + " " + Y, class: "gp-zaman-svg", role: "img", "aria-label": "Aylık değişim; " + n + " ay" });
    const adim = (G - 2 * sol) / n, gen = Math.max(2, Math.min(46, adim - 2));
    v.aylar.forEach((a, i) => {
        const h = Math.max(1, (orta - Math.max(ust, alt)) * Math.abs(a[1]) / enB);
        const c = gpSvg("rect", { x: sol + i * adim + (adim - gen) / 2, y: a[1] >= 0 ? orta - h : orta, width: gen, height: h, rx: Math.min(3, gen / 2), class: a[1] >= 0 ? "gp-sutun" : "gp-sutun gp-eksi" });
        const t = gpSvg("title"); t.textContent = a[0] + ": " + (a[1] > 0 ? "+" : a[1] < 0 ? "-" : "") + ftOran(Math.abs(a[1]));
        c.appendChild(t); svg.appendChild(c);
    });
    svg.appendChild(gpSvg("line", { x1: sol, x2: G - sol, y1: orta, y2: orta, class: "gp-eksen" }));
    kutu.appendChild(svg);
    const alt_ = elYap("div", "gp-zaman-alt");
    alt_.append(elYap("span", "", v.aylar[0][0]), elYap("span", "", "En büyük değişim: " + ftOran(enB)), elYap("span", "", v.aylar[n - 1][0]));
    kutu.appendChild(alt_);
    return kutu;
}
function gpPareto(v) {
    /* değerler çoktan aza sütun (kırmızı); kümülatif pay siyah çizgi (sağ ölçek %0 - %100); ipucunda satır, pay, kümülatif */
    const kutu = elYap("div", "gp-zaman gp-pareto"), G = 600, Y = 200, sol = 6, alt = 8, ust = 10, n = v.satirlar.length;
    const enB = Math.max.apply(null, v.satirlar.map(a => a[1]).concat([1]));
    const svg = gpSvg("svg", { viewBox: "0 0 " + G + " " + Y, class: "gp-zaman-svg", role: "img", "aria-label": "Pareto; " + n + " değer" });
    const adim = (G - 2 * sol) / n, gen = Math.max(2, Math.min(60, adim - 4)), yk = o => Y - alt - (Y - alt - ust) * o;
    v.satirlar.forEach((a, i) => {
        const h = Math.max(1, (Y - alt - ust) * a[1] / enB);
        const c = gpSvg("rect", { x: sol + i * adim + (adim - gen) / 2, y: Y - alt - h, width: gen, height: h, rx: Math.min(4, gen / 2), class: "gp-sutun" });
        const t = gpSvg("title"); t.textContent = a[0] + ": " + ftBinlik(a[1]) + " satır, " + ftOran(a[2]) + "; kümülatif " + ftOran(a[3]);
        c.appendChild(t); svg.appendChild(c);
    });
    svg.appendChild(gpSvg("line", { x1: sol, x2: G - sol, y1: Y - alt + 0.5, y2: Y - alt + 0.5, class: "gp-eksen" }));
    if (n > 1) svg.appendChild(gpSvg("polyline", { points: v.satirlar.map((a, i) => (sol + i * adim + adim / 2) + "," + yk(a[3])).join(" "), class: "gp-cizgi gp-kum-cizgi" }));
    v.satirlar.forEach((a, i) => svg.appendChild(gpSvg("circle", { cx: sol + i * adim + adim / 2, cy: yk(a[3]), r: 3.5, class: "gp-nokta gp-kum-nokta" })));
    kutu.appendChild(svg);
    kutu.appendChild(gpEksenEtiketleri(v.satirlar.map(a => a[0]), "yatay"));
    kutu.appendChild(elYap("div", "gp-dis-not", "Sütun: satır sayısı · Çizgi: kümülatif pay (son: " + ftOran(v.satirlar[n - 1][3]) + ")" + (v.kalan ? " · Gösterilmeyen: " + ftBinlik(v.kalan) + " değer" : "")));
    return kutu;
}
function gpAgac(v) {
    /* ağaç haritası: her değerin alanı payı kadar; en büyük en koyu kırmızı; «Diğer» ve «Boş» gri; kutu yeterince
       büyükse adı ve payı içinde yazar, ipucunda her zaman */
    const kutu = elYap("div", "gp-agac"), ogeler = v.satirlar.map((x, i) => [x[0], x[1], x[2], gpTon(i)]);
    if (v.diger) ogeler.push(["Diğer (" + ftBinlik(v.diger[0]) + " değer)", v.diger[1], v.diger[2], "gp-ton-gri"]);
    if (v.bos && v.bos[0]) ogeler.push(["Boş", v.bos[0], v.bos[1], "gp-ton-acik-gri"]);
    kutu.setAttribute("role", "img"); kutu.setAttribute("aria-label", "Pay: " + ogeler.map(d => d[0] + " " + ftOran(d[2])).join(", "));
    const yerlestir = (liste, x, y, w, h) => {
        if (!liste.length) return;
        if (liste.length === 1) {
            const d = liste[0], e = elYap("div", "gp-agac-kutu " + d[3]);
            e.style.left = x + "%"; e.style.top = y + "%"; e.style.width = w + "%"; e.style.height = h + "%";
            e.title = d[0] + ": " + ftBinlik(d[1]) + " satır, " + ftOran(d[2]);
            if (w > 14 && h > 16) e.append(elYap("b", "", d[0]), elYap("span", "", ftOran(d[2])));
            kutu.appendChild(e); return;
        }
        const toplam = liste.reduce((t, d) => t + d[1], 0) || 1;
        let kes = 1, kum = liste[0][1];
        while (kes < liste.length - 1 && kum + liste[kes][1] / 2 < toplam / 2) { kum += liste[kes][1]; kes++; }
        const pay = kum / toplam;
        if (w >= h) { yerlestir(liste.slice(0, kes), x, y, w * pay, h); yerlestir(liste.slice(kes), x + w * pay, y, w * (1 - pay), h); }
        else { yerlestir(liste.slice(0, kes), x, y, w, h * pay); yerlestir(liste.slice(kes), x, y + h * pay, w, h * (1 - pay)); }
    };
    yerlestir(ogeler.filter(d => d[1] > 0), 0, 0, 100, 100);
    return kutu;
}
function gpGenelTablo(v) {
    /* başlıkları ve biçimleri sunucudan gelen tablo (yüzdelik, istatistik, frekans, çapraz tablo, aykırı değerler) */
    const sar = elYap("div", "gp-tablo-sar"), tb = elYap("table", "dg-tablo gp-tablo gp-genel-tablo"), hr = elYap("tr");
    v.basliklar.forEach(b => hr.appendChild(elYap("th", "", b)));
    const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
    const gv = elYap("tbody"), yaz = (x, b) => x === null || x === undefined ? "Yok" : b === "oran" ? ftOran(x) : b === "sayi" ? gpSayi(x) : String(x);
    v.satirlar.forEach(r => {
        const tr = elYap("tr");
        r.forEach((x, i) => { const b = v.bicim[i]; tr.appendChild(elYap("td", i === 0 && b === "metin" ? "gl-dg-kolon" : "", b === "hucre" ? yaz(x[0], x[1]) : yaz(x, b))); });
        gv.appendChild(tr);
    });
    tb.appendChild(gv); sar.appendChild(tb);
    const notlar = [];
    if (v.cramers_v !== null && v.cramers_v !== undefined) notlar.push("Cramér's V: " + ftOndalik(v.cramers_v, 2));
    if (v.kalan) notlar.push("Gösterilmeyen: " + ftBinlik(v.kalan) + " değer");
    if (notlar.length) { const d = elYap("div", "gp-zaman"); d.append(sar, elYap("div", "gp-dis-not", notlar.join(" · "))); return d; }
    return sar;
}
function gpKutular(v) {
    /* her grup için kutu grafiği, ORTAK ölçekte: çizgi %5 - %95, kutu %25 - %75, medyan çizgisi, ortalama noktası */
    const kutu = elYap("div", "gp-kutular"), al = (d, adlar) => { for (const x of adlar) if (d[x] !== undefined) return d[x]; return undefined; };
    const a = Math.min.apply(null, v.gruplar.map(g => al(g[2], ["p5", "min"])).filter(x => x !== undefined)), b = Math.max.apply(null, v.gruplar.map(g => al(g[2], ["p95", "max"])).filter(x => x !== undefined));
    const yer = x => b > a ? Math.max(0, Math.min(100, (x - a) / (b - a) * 100)) : 50;
    v.gruplar.forEach(g => {
        const d = g[2], satir = elYap("div", "gp-kutular-satir"), serit = elYap("div", "gp-serit");
        satir.title = g[0] + ": " + ftBinlik(g[1]) + " dolu satır; medyan " + gpSayi(d.medyan) + ", ortalama " + gpSayi(d.ort) + ", %25 - %75: " + gpSayi(d.p25) + " - " + gpSayi(d.p75);
        const c1 = al(d, ["p5", "min"]), c2 = al(d, ["p95", "max"]);
        if (c1 !== undefined && c2 !== undefined) { const c = elYap("span", "gp-serit-cizgi gp-serit-biyik"); c.style.left = yer(c1) + "%"; c.style.width = Math.max(0.5, yer(c2) - yer(c1)) + "%"; c.style.right = "auto"; serit.appendChild(c); }
        if (d.p25 !== undefined && d.p75 !== undefined) { const k = elYap("span", "gp-serit-kutu"); k.style.left = yer(d.p25) + "%"; k.style.width = Math.max(0.5, yer(d.p75) - yer(d.p25)) + "%"; serit.appendChild(k); }
        if (d.medyan !== undefined) { const m = elYap("span", "gp-serit-medyan"); m.style.left = yer(d.medyan) + "%"; serit.appendChild(m); }
        if (d.ort !== undefined) { const o = elYap("span", "gp-serit-ort"); o.style.left = yer(d.ort) + "%"; serit.appendChild(o); }
        satir.append(elYap("span", "gp-cubuk-ad", g[0]), serit, elYap("span", "gp-cubuk-deger", gpSayi(d.medyan)));
        kutu.appendChild(satir);
    });
    kutu.appendChild(elYap("div", "gp-dis-not", "Ölçek: " + gpSayi(a) + " - " + gpSayi(b) + " · Sağdaki sayı: medyan" + (v.kalan ? " · Gösterilmeyen: " + ftBinlik(v.kalan) + " grup" : "")));
    return kutu;
}
function gpYigin(v) {
    /* yığılmış sütun: her sütun bir değer; parçalar ikinci kolonun değerleri (kırmızının tonları, «Diğer» gri), aralarında
       yüzey renginde boşluk; v.yuzde ise her sütun %100'e ölçeklenir. Kimlik yalnız renkle verilmez: altta gösterge. */
    const kutu = elYap("div", "gp-zaman gp-yigin"), G = 600, Y = 200, sol = 6, alt = 8, ust = 8, n = v.x.length;
    const top = v.x.map((_, i) => v.seriler.reduce((t, s) => t + s[1][i], 0)), enB = Math.max.apply(null, top.concat([1]));
    const ton = (s, i) => s[0] === "Diğer" && i === v.seriler.length - 1 ? "gp-ton-gri" : gpTon(i);
    const svg = gpSvg("svg", { viewBox: "0 0 " + G + " " + Y, class: "gp-zaman-svg", role: "img", "aria-label": "Yığılmış sütun; " + n + " sütun, " + v.seriler.length + " seri" });
    const adim = (G - 2 * sol) / n, gen = Math.max(2, Math.min(60, adim - 4));
    v.x.forEach((et, i) => {
        let y = Y - alt; const payda = v.yuzde ? (top[i] || 1) : enB;
        v.seriler.forEach((s, si) => {
            const h = (Y - alt - ust) * s[1][i] / payda;
            if (h <= 0) return;
            const c = gpSvg("rect", { x: sol + i * adim + (adim - gen) / 2, y: y - h + 1, width: gen, height: Math.max(0.5, h - 1), class: "gp-parca " + ton(s, si) });
            const t = gpSvg("title"); t.textContent = et + " · " + s[0] + ": " + ftBinlik(s[1][i]) + " satır, " + ftOran(s[1][i] / (top[i] || 1));
            c.appendChild(t); svg.appendChild(c); y -= h;
        });
    });
    svg.appendChild(gpSvg("line", { x1: sol, x2: G - sol, y1: Y - alt + 0.5, y2: Y - alt + 0.5, class: "gp-eksen" }));
    kutu.appendChild(svg);
    kutu.appendChild(gpEksenEtiketleri(v.x, "yatay"));
    const gost = elYap("div", "gp-gosterge gp-gosterge-yatay");
    v.seriler.forEach((s, si) => { const r = elYap("span", "gp-gosterge-oge"); r.append(elYap("span", "gp-kare " + ton(s, si)), elYap("span", "", s[0])); gost.appendChild(r); });
    kutu.appendChild(gost);
    if (v.cramers_v !== null && v.cramers_v !== undefined) kutu.appendChild(elYap("div", "gp-dis-not", "Cramér's V: " + ftOndalik(v.cramers_v, 2)));
    return kutu;
}
function gpKorelasyon(v) {
    /* korelasyon matrisi: pozitif kırmızı, negatif siyah; koyuluk katsayının büyüklüğü; hücrede katsayı yazar */
    const sar = elYap("div", "gp-tablo-sar"), tb = elYap("table", "gp-kor"), hr = elYap("tr");
    hr.appendChild(elYap("th", "", ""));
    v.kolonlar.forEach(k => { const th = elYap("th", "", k); th.title = k; hr.appendChild(th); });
    tb.appendChild(hr);
    v.kolonlar.forEach((k, i) => {
        const tr = elYap("tr"), th = elYap("th", "", k); th.title = k; tr.appendChild(th);
        v.r[i].forEach((r, j) => {
            const td = elYap("td", "gp-kor-hucre" + (r === null ? " yok" : r < 0 ? " eksi" : ""), r === null ? "Yok" : ftOndalik(r, 2));
            if (r !== null) { td.style.setProperty("--guc", Math.abs(r).toFixed(3)); if (Math.abs(r) > 0.55) td.classList.add("koyu"); }
            td.title = k + " / " + v.kolonlar[j] + ": " + (r === null ? "hesaplanamadı" : ftOndalik(r, 4));
            tr.appendChild(td);
        });
        tb.appendChild(tr);
    });
    sar.appendChild(tb);
    return sar;
}
function gpSfa(v) {
    /* TEK DEĞİŞKEN ANALİZİ (hedefe göre): üstte ölçü tablosu (boş, en küçük / en büyük, IV, AUC, Gini, PSI); altta her aralık
       için SÜTUN = satır payı (sol ölçek, açık kırmızı; «Boş» gri) ve NOKTA = hedef oranı (sağ ölçek, siyah); çizgi =
       doğrusal uyum. İki ölçeğin en büyük değerleri iki yanda yazar; ipucunda aralığın bütün sayıları. */
    const kutu = elYap("div", "gp-sfa"), tb = elYap("table", "dg-tablo gp-tablo gp-genel-tablo gp-sfa-tablo"), hr = elYap("tr"), dr = elYap("tr");
    v.tablo.forEach(x => { hr.appendChild(elYap("th", "", x[0])); dr.appendChild(elYap("td", "", x[2] === "oran" ? ftOran(x[1]) : gpSayi(x[1]))); });
    const thd = elYap("thead"), gv = elYap("tbody"); thd.appendChild(hr); gv.appendChild(dr); tb.append(thd, gv);
    const sar = elYap("div", "gp-sfa-tablo-sar"); sar.appendChild(tb); kutu.appendChild(sar);
    const gost = elYap("div", "gp-gosterge gp-gosterge-yatay");
    [["gp-kare gp-ton-4", "Satır payı"], ["gp-sfa-nokta-ornek", "Hedef oranı (sayılan değer: " + v.sayilan + ")"]].concat(v.uyum ? [["gp-sfa-cizgi-ornek", "Doğrusal uyum"]] : []).forEach(g => { const r = elYap("span", "gp-gosterge-oge"); r.append(elYap("span", g[0]), elYap("span", "", g[1])); gost.appendChild(r); });
    kutu.appendChild(gost);
    const sutunlar = v.satirlar.map(s => ({ ad: s[0], n: s[1], pay: s[2], isabet: s[3], oran: s[4], ort: s[5], bos: false }));
    if (v.bos) sutunlar.push({ ad: "Boş", n: v.bos[0], pay: v.bos[1], isabet: v.bos[2], oran: v.bos[3], ort: null, bos: true });
    const G = 900, Y = 240, sol = 8, alt = 8, ust = 12, n = sutunlar.length;
    const enPay = Math.max.apply(null, sutunlar.map(s => s.pay).concat([1e-9])), enOran = Math.max.apply(null, sutunlar.map(s => s.oran).concat(v.uyum || [], [1e-9]));
    const svg = gpSvg("svg", { viewBox: "0 0 " + G + " " + Y, class: "gp-zaman-svg", preserveAspectRatio: "none", role: "img", "aria-label": "Tek değişken analizi; " + n + " aralık" });
    const adim = (G - 2 * sol) / n, gen = Math.max(4, Math.min(90, adim * 0.7)), cx = i => sol + i * adim + adim / 2, yo = o => Y - alt - (Y - alt - ust) * o / enOran;
    sutunlar.forEach((s, i) => {
        const h = Math.max(1, (Y - alt - ust) * s.pay / enPay);
        const c = gpSvg("rect", { x: cx(i) - gen / 2, y: Y - alt - h, width: gen, height: h, rx: 3, class: "gp-sfa-sutun " + (s.bos ? "gp-ton-acik-gri" : "gp-ton-4") });
        const t = gpSvg("title");
        t.textContent = s.ad + ": " + ftBinlik(s.n) + " satır (" + ftOran(s.pay) + "); hedef oranı " + ftOran(s.oran) + " (" + ftBinlik(s.isabet) + " / " + ftBinlik(s.n) + ")" + (s.ort !== null && s.ort !== undefined ? "; ortalama değer " + gpSayi(s.ort) : "");
        c.appendChild(t); svg.appendChild(c);
    });
    svg.appendChild(gpSvg("line", { x1: sol, x2: G - sol, y1: Y - alt + 0.5, y2: Y - alt + 0.5, class: "gp-eksen" }));
    if (v.uyum) svg.appendChild(gpSvg("polyline", { points: v.uyum.map((u, i) => cx(i) + "," + yo(u)).join(" "), class: "gp-cizgi gp-sfa-uyum", "vector-effect": "non-scaling-stroke" }));
    /* noktalar ayrı katmanda (yuvarlak kalsın diye ölçeklenmeyen bir kutuda, yüzdeyle yerleşir) */
    const kat = elYap("div", "gp-sfa-kat");
    sutunlar.forEach((s, i) => { const d = elYap("span", "gp-sfa-nokta"); d.style.left = (cx(i) / G * 100) + "%"; d.style.top = (yo(s.oran) / Y * 100) + "%"; d.title = s.ad + ": hedef oranı " + ftOran(s.oran) + " (" + ftBinlik(s.isabet) + " / " + ftBinlik(s.n) + " satır)"; kat.appendChild(d); });
    const sahne = elYap("div", "gp-sfa-sahne"); sahne.append(svg, kat); kutu.appendChild(sahne);
    kutu.appendChild(gpEksenEtiketleri(sutunlar.map(s => s.ad), "yatay"));
    const olcek = elYap("div", "gp-zaman-alt");
    olcek.append(elYap("span", "", "Satır payı, en çok: " + ftOran(enPay)), elYap("span", "", "Genel hedef oranı: " + ftOran(v.genel)), elYap("span", "", "Hedef oranı, en çok: " + ftOran(enOran)));
    kutu.appendChild(olcek);
    return kutu;
}
function gpSuzme(v, k) {
    /* SÜZME KARTI: boyutun değerleri tıklanabilir çip; seçim hemen uygulanır ve bütün kartlar süzülür (boş seçim = hepsi) */
    const a = GP.acik, cipler = elYap("div", "gp-suz-cipler"), secili = v.secili || [];
    const uygula = yeni => gpIstek("filtre", { id: a.pano.id, filtre: Object.assign({}, a.filtre, { [v.boyut]: yeni }) });
    const cip = (metin, sec_, tikla, baslik) => { const c = elYap("button", "gp-suz-cip" + (sec_ ? " secili" : ""), metin); c.type = "button"; c.setAttribute("aria-pressed", sec_ ? "true" : "false"); c.disabled = GP.mesgul; if (baslik) c.title = baslik; c.onclick = tikla; cipler.appendChild(c); };
    cip("Hepsi", !secili.length, () => { if (secili.length) uygula([]); });
    v.degerler.forEach(d => { const s_ = secili.indexOf(d[0]) >= 0; cip(d[1] === "" ? "(boş)" : d[1], s_, () => uygula(s_ ? secili.filter(x => x !== d[0]) : secili.concat([d[0]])), ftBinlik(d[2]) + " satır"); });
    return cipler;
}
function gpPasta(v) {
    /* halka: dilimler kırmızının koyudan açığa tonları (en büyük en koyu), aralarında yüzey renginde boşluk; «Diğer» ve
       «Boş» gri. Kimlik yalnız renkle verilmez: yanında her dilimin adı, satırı ve payı yazar. */
    const kutu = elYap("div", "gp-pasta"), dilimler = v.satirlar.map((x, i) => [x[0], x[1], x[2], gpTon(i)]);
    if (v.diger) dilimler.push(["Diğer (" + ftBinlik(v.diger[0]) + " değer)", v.diger[1], v.diger[2], "gp-ton-gri"]);
    if (v.bos && v.bos[0]) dilimler.push(["Boş", v.bos[0], v.bos[1], "gp-ton-acik-gri"]);
    const toplam = dilimler.reduce((t, d) => t + d[2], 0) || 1, R = 42, C = 2 * Math.PI * R;
    const svg = gpSvg("svg", { viewBox: "0 0 120 120", class: "gp-pasta-svg", role: "img", "aria-label": "Pay: " + dilimler.map(d => d[0] + " " + ftOran(d[2])).join(", ") });
    let bas = 0;
    dilimler.forEach(d => {
        const pay = d[2] / toplam, c = gpSvg("circle", { cx: 60, cy: 60, r: R, class: "gp-dilim " + d[3], "stroke-dasharray": Math.max(0, pay * C - 1.5) + " " + C, "stroke-dashoffset": -bas * C, transform: "rotate(-90 60 60)" });
        const t = gpSvg("title"); t.textContent = d[0] + ": " + ftBinlik(d[1]) + " satır, " + ftOran(d[2]);
        c.appendChild(t); svg.appendChild(c); bas += pay;
    });
    const liste = elYap("div", "gp-gosterge");
    dilimler.forEach(d => { const r = elYap("div", "gp-gosterge-satir"); r.title = d[0] + ": " + ftBinlik(d[1]) + " satır"; r.append(elYap("span", "gp-kare " + d[3]), elYap("span", "gp-cubuk-ad", d[0]), elYap("span", "gp-cubuk-deger", ftOran(d[2]))); liste.appendChild(r); });
    kutu.append(svg, liste);
    return kutu;
}
function gpCizgi(v) {
    /* sıralı değerler çizgiyle (aylık satır, kümülatif, ölçünün zamana göre seyri ...): 2px çizgi, her nokta yüzey renginde
       halkalı, ipucunda değer; v.alan ise çizginin altı açık kırmızı dolar; eksi değer varsa taban çizgisi sıfırdadır */
    const kutu = elYap("div", "gp-zaman"), G = 600, Y = 200, sol = 10, alt = 22, ust = 10, seri = v.aylar.filter(a => a[1] !== null && a[1] !== undefined), n = seri.length;
    if (!n) { kutu.appendChild(elYap("div", "gl-not gp-sorun", "Gösterilecek değer yok.")); return kutu; }
    const enB = Math.max.apply(null, seri.map(a => a[1])), enK = Math.min(0, Math.min.apply(null, seri.map(a => a[1]))), fark = (enB - enK) || 1;
    const svg = gpSvg("svg", { viewBox: "0 0 " + G + " " + Y, class: "gp-zaman-svg", role: "img", "aria-label": "Çizgi grafik; " + n + " nokta" });
    const x = i => n > 1 ? sol + i * (G - 2 * sol) / (n - 1) : G / 2, y = a => Y - alt - (Y - alt - ust) * (a - enK) / fark;
    if (v.alan && n > 1) svg.appendChild(gpSvg("polygon", { points: x(0) + "," + y(0) + " " + seri.map((a, i) => x(i) + "," + y(a[1])).join(" ") + " " + x(n - 1) + "," + y(0), class: "gp-alan" }));
    svg.appendChild(gpSvg("line", { x1: sol, x2: G - sol, y1: y(0) + 0.5, y2: y(0) + 0.5, class: "gp-eksen" }));
    /* ipucu: değer ve (varsa) dayandığı satır sayıları ([sayılan, toplam] ya da [dolu]) */
    const ipucu = a => a[0] + ": " + gpDeger(v, a[1]) + (a[2] ? " (" + (a[2].length === 2 ? ftBinlik(a[2][0]) + " / " + ftBinlik(a[2][1]) : ftBinlik(a[2][0])) + " satır)" : "");
    if (v.sutun) {
        /* sırasız gruplar (kategori): çizgi yerine sütun */
        const adim = (G - 2 * sol) / n, gen = Math.max(2, Math.min(60, adim - 4));
        seri.forEach((a, i) => { const h = Math.max(1, Math.abs(y(a[1]) - y(0))), c = gpSvg("rect", { x: sol + i * adim + (adim - gen) / 2, y: Math.min(y(a[1]), y(0)), width: gen, height: h, rx: Math.min(4, gen / 2), class: "gp-sutun" }); const t = gpSvg("title"); t.textContent = ipucu(a); c.appendChild(t); svg.appendChild(c); });
    } else {
        if (n > 1) svg.appendChild(gpSvg("polyline", { points: seri.map((a, i) => x(i) + "," + y(a[1])).join(" "), class: "gp-cizgi" }));
        seri.forEach((a, i) => { const c = gpSvg("circle", { cx: x(i), cy: y(a[1]), r: n > 40 ? 2.5 : 4.5, class: "gp-nokta" }); const t = gpSvg("title"); t.textContent = ipucu(a); c.appendChild(t); svg.appendChild(c); });
    }
    kutu.appendChild(svg);
    if (v.sutun) kutu.appendChild(gpEksenEtiketleri(seri.map(a => a[0]), "yatay"));
    else { const alt_ = elYap("div", "gp-zaman-alt"); alt_.append(elYap("span", "", seri[0][0]), elYap("span", "", "En çok: " + gpDeger(v, enB)), elYap("span", "", seri[n - 1][0])); kutu.appendChild(alt_); }
    const notlar = [];
    if (v.sayilan !== undefined) notlar.push("Sayılan değer: " + v.sayilan + " · Genel oran: " + ftOran(v.genel));
    if (v.r !== undefined && v.r !== null) notlar.push("Pearson: " + ftOndalik(v.r, 2));
    if (v.spearman !== undefined && v.spearman !== null) notlar.push("Spearman (yaklaşık): " + ftOndalik(v.spearman, 2));
    if (notlar.length) kutu.appendChild(elYap("div", "gp-dis-not", notlar.join(" · ")));
    return kutu;
}
function gpTablo(v) {
    const sar = elYap("div", "gp-tablo-sar"), tb = elYap("table", "dg-tablo gp-tablo"), hr = elYap("tr");
    ["Kolon", "Tür", "Farklı Değer", "Boş Oranı", "En Küçük", "Medyan", "En Büyük"].forEach(b => hr.appendChild(elYap("th", "", b)));
    const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
    const gv = elYap("tbody");
    v.kolonlar.forEach(r => {
        const tr = elYap("tr"), yok = x => x === null || x === undefined || x === "";
        const hucre = (x, bicim) => elYap("td", yok(x) ? "gp-yok" : "", yok(x) ? "Yok" : bicim ? bicim(x) : String(x));
        tr.append(elYap("td", "gl-dg-kolon", r.ad), hucre(r.tur), hucre(r.tekil, ftBinlik), hucre(r.bos, ftOran), hucre(r.min, x => typeof x === "number" ? gpSayi(x) : String(x)),
                  hucre(r.medyan, x => typeof x === "number" ? gpSayi(x) : String(x)), hucre(r.max, x => typeof x === "number" ? gpSayi(x) : String(x)));
        gv.appendChild(tr);
    });
    tb.appendChild(gv); sar.appendChild(tb);
    return sar;
}
/* PALET küçük resimleri: her analiz türünün kırmızı tonlarıyla çizilmiş simgesi (süs; ekran okuyucuya ad yeter) */
function gpKucuk(tur) {
    const s = gpSvg("svg", { viewBox: "0 0 48 36", class: "gp-kucuk", "aria-hidden": "true" });
    const d = (ad, oz) => s.appendChild(gpSvg(ad, oz));
    const tablo = () => { d("rect", { x: 4, y: 5, width: 40, height: 26, rx: 3, class: "gp-k-cerceve" }); [12, 19, 26].forEach(y => d("line", { x1: 4, x2: 44, y1: y, y2: y, class: "gp-eksen" })); d("rect", { x: 4, y: 5, width: 40, height: 7, rx: 3, class: "gp-ton-1" }); };
    const cizgi = (n, alan) => { if (alan) d("polygon", { points: "5,32 " + n + " 43,32", class: "gp-alan" }); d("polyline", { points: n, class: "gp-cizgi" }); };
    const yatay = kay => [[8, 34], [16, 24], [24, 14]].forEach((b, i) => d("rect", { x: 5, y: b[0] - 4, width: b[1], height: 6, rx: 2, class: gpTon(i + kay) }));
    if (tur === "olcu") { d("rect", { x: 3, y: 5, width: 42, height: 26, rx: 4, class: "gp-k-cerceve" }); d("rect", { x: 9, y: 13, width: 22, height: 10, rx: 2, class: "gp-ton-1" }); }
    else if (tur === "dagilim" || tur === "kirilim") yatay(0);
    else if (tur === "boslar" || tur === "turler") yatay(1);
    else if (tur === "pasta") { [[0.55, 0], [0.3, 0.55], [0.15, 0.85]].forEach((p, i) => d("circle", { cx: 24, cy: 18, r: 10, class: "gp-dilim " + gpTon(i * 2), "stroke-dasharray": (p[0] * 62.8 - 1) + " 62.8", "stroke-dashoffset": -p[1] * 62.8, transform: "rotate(-90 24 18)" })); }
    else if (tur === "zaman" || tur === "histogram") (tur === "zaman" ? [12, 20, 15, 26, 22] : [8, 18, 27, 20, 10]).forEach((h, i) => d("rect", { x: 5 + i * 8, y: 32 - h, width: tur === "zaman" ? 6 : 8, height: h, rx: tur === "zaman" ? 2 : 0, class: "gp-ton-1" }));
    else if (tur === "pareto") { [26, 18, 11, 6].forEach((h, i) => d("rect", { x: 5 + i * 10, y: 32 - h, width: 8, height: h, rx: 2, class: "gp-ton-1" })); d("polyline", { points: "9,20 19,11 29,7 39,5", class: "gp-cizgi gp-kum-cizgi" }); }
    else if (tur === "degisim") [[5, 10, 8], [15, 18, 9], [25, 6, 12], [35, 18, 7]].forEach((b, i) => d("rect", { x: b[0], y: i % 2 ? 18 : 18 - b[2], width: 8, height: b[2], rx: 1, class: i % 2 ? "gp-ton-1 gp-eksi" : "gp-ton-1" }));
    else if (tur === "iliski") { [8, 13, 17, 24].forEach((h, i) => d("rect", { x: 5 + i * 10, y: 32 - h, width: 8, height: h, class: "gp-ton-4" })); cizgi("9,10 19,15 29,21 39,27"); }
    else if (tur === "sfa") { [20, 12, 8, 6].forEach((h, i) => d("rect", { x: 5 + i * 10, y: 32 - h, width: 8, height: h, rx: 1, class: "gp-ton-4" })); [[9, 24], [19, 20], [29, 13], [39, 7]].forEach(p => d("circle", { cx: p[0], cy: p[1], r: 2.4, class: "gp-kum-nokta" })); }
    else if (tur === "metin") [10, 17, 24].forEach((y, i) => d("rect", { x: 6, y: y - 2, width: [36, 28, 32][i], height: i ? 3 : 5, rx: 1.5, class: i ? "gp-ton-gri" : "gp-ton-1" }));
    else if (tur === "oran") { [22, 22, 22, 22].forEach((h, i) => { d("rect", { x: 5 + i * 10, y: 32 - h, width: 8, height: h, class: "gp-ton-5" }); d("rect", { x: 5 + i * 10, y: 32 - [4, 8, 13, 18][i], width: 8, height: [4, 8, 13, 18][i], class: "gp-ton-1" }); }); }
    else if (tur === "cizgi" || tur === "trend") { cizgi("5,28 14,18 23,22 32,9 43,14"); [[5, 28], [14, 18], [23, 22], [32, 9], [43, 14]].forEach(p => d("circle", { cx: p[0], cy: p[1], r: 2.5, class: "gp-nokta" })); }
    else if (tur === "alan") cizgi("5,26 14,17 23,21 32,9 43,13", true);
    else if (tur === "birikim" || tur === "kumulatif") cizgi("5,29 14,25 23,17 32,9 43,6", tur === "birikim");
    else if (tur === "yogunluk") cizgi("5,30 13,24 21,10 29,8 36,20 43,29", true);
    else if (tur === "kutu") { d("line", { x1: 5, x2: 43, y1: 18, y2: 18, class: "gp-eksen" }); d("rect", { x: 14, y: 10, width: 20, height: 16, rx: 3, class: "gp-ton-1" }); d("line", { x1: 22, x2: 22, y1: 7, y2: 29, class: "gp-k-medyan" }); }
    else if (tur === "kutular") [[9, 8, 18], [22, 16, 20]].forEach((b, i) => { d("line", { x1: 5, x2: 43, y1: b[0] + 3, y2: b[0] + 3, class: "gp-eksen" }); d("rect", { x: b[1], y: b[0] - 2, width: b[2], height: 10, rx: 2, class: gpTon(i) }); });
    else if (tur === "sacilim") [[8, 26], [14, 20], [19, 23], [24, 14], [30, 17], [36, 9], [41, 12]].forEach((p, i) => d("circle", { cx: p[0], cy: p[1], r: 2.6, class: gpTon(i % 3) }));
    else if (tur === "isi" || tur === "korelasyon") [0, 1, 2].forEach(i => [0, 1, 2, 3].forEach(j => d("rect", { x: 6 + j * 9.5, y: 5 + i * 9, width: 8, height: 7.5, rx: 1.5, class: gpTon((i * 5 + j * 3) % 6) })));
    else if (tur === "agac") { d("rect", { x: 4, y: 5, width: 22, height: 26, rx: 2, class: "gp-ton-0" }); d("rect", { x: 28, y: 5, width: 16, height: 15, rx: 2, class: "gp-ton-2" }); d("rect", { x: 28, y: 22, width: 16, height: 9, rx: 2, class: "gp-ton-4" }); }
    else if (tur === "yigin" || tur === "yigin100") [[10, 8, 6], [14, 6, 4], [8, 10, 8], [12, 8, 4]].forEach((p, i) => { let y = 32; const kat = tur === "yigin100" ? 26 / (p[0] + p[1] + p[2]) : 1; p.forEach((h, j) => { d("rect", { x: 5 + i * 10, y: y - h * kat, width: 8, height: h * kat - 1, class: gpTon(j * 2) }); y -= h * kat; }); });
    else if (tur === "suzme") [[5, 16], [23, 12], [37, 7]].forEach((b, i) => d("rect", { x: b[0], y: 13, width: b[1], height: 10, rx: 5, class: i === 1 ? "gp-ton-1" : "gp-k-cerceve" }));
    else tablo();
    return s;
}
/* SAYI KUTUSUNDA BİRDEN ÇOK ÖLÇÜ / KOLON: tek kolonda (ya da kolonsuz) her ölçü bir kutucuk; birden çok kolonda TABLO
   (satır = kolon, sütun = ölçü). Hesaplanamayan hücre «Yok» yazar, nedeni ipucunda. */
function gpOlcumler(v) {
    const g = elYap("div", "gp-kart-govde gp-olcumler");
    const metin = x => !x || x.veri.sorun || x.veri.deger === null || x.veri.deger === undefined ? null : (x.veri.bicim === "oran" ? ftOran(x.veri.deger) : gpSayi(x.veri.deger));
    const kolonlar = [], olculer = [];
    v.olcumler.forEach(x => { if (x.kolon && kolonlar.indexOf(x.kolon) < 0) kolonlar.push(x.kolon); if (x.kolon && !olculer.some(o => o[0] === x.olcu)) olculer.push([x.olcu, x.olcu_ad]); });
    const kutular = l => {
        const iz = elYap("div", "gp-olcum-izgara");
        l.forEach(x => { const d = elYap("div", "gp-olcum"), m = metin(x), b = elYap("b", "gp-olcum-deger" + (m === null ? " gp-yok" : ""), m === null ? "Yok" : m);
            if (m === null && x.veri.sorun) b.title = x.veri.sorun;
            d.append(elYap("span", "gp-olcum-ad", x.olcu_ad), b); iz.appendChild(d); });
        g.appendChild(iz);
    };
    if (kolonlar.length <= 1) { kutular(v.olcumler); return g; }
    if (v.olcumler.some(x => !x.kolon)) kutular(v.olcumler.filter(x => !x.kolon));          /* tablo geneli ölçüler (satır, kolon sayısı) */
    const sar = elYap("div", "gp-tablo-sar"), tb = elYap("table", "dg-tablo gp-tablo gp-olcum-tablo"), hr = elYap("tr");
    ["Kolon"].concat(olculer.map(o => o[1])).forEach(b => hr.appendChild(elYap("th", "", b)));
    const thd = elYap("thead"); thd.appendChild(hr); tb.appendChild(thd);
    const gv = elYap("tbody");
    kolonlar.forEach(c => {
        const tr = elYap("tr"); tr.appendChild(elYap("td", "gl-dg-kolon", c));
        olculer.forEach(o => { const x = v.olcumler.find(y => y.kolon === c && y.olcu === o[0]), m = metin(x), td = elYap("td", m === null ? "gp-yok" : "", m === null ? "Yok" : m);
            if (m === null && x && x.veri.sorun) td.title = x.veri.sorun; tr.appendChild(td); });
        gv.appendChild(tr);
    });
    tb.appendChild(gv); sar.appendChild(tb); g.appendChild(sar);
    return g;
}
/* BİRDEN ÇOK KOLONLU KART: seçilen her kolon (ya da kolon çifti) için AYNI analiz, aynı kutuda yan yana, eşit boyda */
function gpCoklu(k, v) {
    const g = elYap("div", "gp-kart-govde gp-coklu");
    v.coklu.forEach(x => { const o = elYap("div", "gp-coklu-oge"); o.append(elYap("b", "gp-coklu-ad", x.baslik), gpKartIcerik({ id: k.id, tur: k.tur, veri: x.veri })); g.appendChild(o); });
    return g;
}
/* ---- KARTI TAHTAYA EKLE: Gösterge Paneli kartı (başlığı ve çizimiyle) RESME çevrilir ve seçilen Tasarım Tahtası'na konur.
   Resim, kartın o andaki görünümüdür (sonradan kendiliğinden güncellenmez). Dış kütüphane yok: kartın kopyası, hesaplanmış
   biçimleri öğelerin üstüne yazılarak tarayıcının kendi çizimine verilir (SVG içine gömülü sayfa parçası) ve PNG'ye çevrilir.
   Döner: PNG veri adresi (çevrilemezse reddedilir). ---- */
function gpKartResmi(kart) {
    return new Promise((coz, red) => {
        const en = Math.ceil(kart.offsetWidth), yuk = Math.ceil(kart.offsetHeight);
        if (!en || !yuk) { red(new Error("bos")); return; }
        const kopya = kart.cloneNode(true), asil = [kart].concat([...kart.querySelectorAll("*")]), kop = [kopya].concat([...kopya.querySelectorAll("*")]);
        asil.forEach((e, i) => { const cs = getComputedStyle(e); let t = "";
            for (let j = 0; j < cs.length; j++) { const ad = cs[j]; if (ad.indexOf("transition") === 0 || ad.indexOf("animation") === 0 || ad === "cursor") continue; t += ad + ":" + cs.getPropertyValue(ad) + ";"; }
            kop[i].setAttribute("style", t); });
        /* (düğmeler, ad kutusu ve açık veri formu resme girmez) */
        kopya.querySelectorAll(".gp-kart-dugme, .gp-ad-sil, .gp-veri-acilir, .gp-tahta-sec, input, select, textarea").forEach(x => x.remove());
        kopya.style.margin = "0"; kopya.style.width = en + "px"; kopya.style.height = yuk + "px"; kopya.style.boxShadow = "none"; kopya.style.gridColumn = "auto"; kopya.style.gridRow = "auto";
        const sar = document.createElement("div");
        sar.setAttribute("xmlns", "http://www.w3.org/1999/xhtml");
        sar.appendChild(kopya);
        const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + en + '" height="' + yuk + '"><foreignObject x="0" y="0" width="100%" height="100%">' + new XMLSerializer().serializeToString(sar) + "</foreignObject></svg>";
        const im = new Image();
        im.onload = () => { try { const kat = 2, c = document.createElement("canvas"); c.width = en * kat; c.height = yuk * kat;
            const x = c.getContext("2d"); x.fillStyle = "#ffffff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(im, 0, 0, c.width, c.height); coz(c.toDataURL("image/png")); } catch (e) { red(e); } };
        im.onerror = () => red(new Error("cizilemedi"));
        im.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    });
}
/* Kart, seçilen tahtaya gönderilir: Tasarım Tahtası sayfası o tahtayla açılır ve resim tahtaya eklenir (orada «Geri al» ile alınır). */
function gpKartiTahtayaKoy(kart, tahtaId) {
    GP.tahtaIs = true; gpCiz();
    return gpKartResmi(document.querySelector('#gp-kok .gp-kart[data-id="' + kart.id + '"]') || document.createElement("div")).then(veri => {
        GP.tahtaIs = false; GP.tahtaSec = null; GP.tahtaHata = "";
        TT.bekleyenResim = veri; TT.bekleyenAc = tahtaId;
        sayfaAc("tasarim");
    }).catch(() => { GP.tahtaIs = false; GP.tahtaHata = "Kart resme çevrilemedi; tarayıcı bu işlemi desteklemiyor olabilir."; gpCiz(); });
}
/* KARTI NOTA EKLE: kart resme çevrilir (gpKartResmi), seçilen notun görseli olarak sunucuya yüklenir ve notun SONUNA kartın
   başlığıyla birlikte eklenir; sonra Notlar sayfasında o not açılır. Resim o andaki görünümün kopyasıdır (sonradan güncellenmez). */
function gpKartiNotaKoy(kart, notId) {
    GP.notIs = true; GP.notHata = ""; gpCiz();
    const bitti = hata => { GP.notIs = false; GP.notHata = hata || ""; if (!hata) GP.notSec = null; gpCiz(); };
    return gpKartResmi(document.querySelector('#gp-kok .gp-kart[data-id="' + kart.id + '"]') || document.createElement("div"))
        .then(veri => ntBirak().then(() => ntIstek("gorsel_ekle", { id: notId, veri: veri })), () => { throw new Error("Kart resme çevrilemedi; tarayıcı bu işlemi desteklemiyor olabilir."); })
        .then(j => { if (!j.tamam || !j.gorsel) throw new Error("Görsel nota eklenemedi: " + (j.hata || "sunucu cevap vermedi."));
            return ntIstek("ac", { id: notId }).then(a => { if (!a.tamam || !a.acik) throw new Error(a.hata || "Not açılamadı.");
                const kac = t => String(t || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
                return ntIstek("kaydet", { id: notId, icerik: (a.acik.icerik || "") + "<p><strong>" + kac(kart.baslik) + "</strong></p><p><img data-gorsel=\"" + j.gorsel.id + "\" data-en=\"75\"></p><p><br></p>" }); }); })
        .then(k2 => { if (!k2.tamam) throw new Error(k2.hata || "Not kaydedilemedi."); bitti(""); NT.acik = null; NT.bekleyenAc = notId; sayfaAc("notlar"); })
        .catch(e => bitti(e && e.message ? e.message : "Kart nota eklenemedi."));
}
function gpKartIcerik(k) {
    const v = k.veri || {}, g = elYap("div", "gp-kart-govde");
    if (v.olcumler) return gpOlcumler(v);
    if (v.coklu) return gpCoklu(k, v);
    if (v.bekliyor) { g.appendChild(elYap("div", "gl-not gp-sorun", "Kolon seçilmedi.")); return g; }
    if (v.sorun) {
        g.appendChild(elYap("div", "gl-not gp-sorun", v.sorun));
        /* hesaplanmamış kolon çifti / korelasyon: yalnız o kolonlar tablonun tamamında taranır */
        if (v.hesap_gerek) { const calisiyor = GP.acik.hesap.is && GP.acik.hesap.is.durum === "calisiyor", b = gpDugme(calisiyor ? "Hesaplanıyor" : "Hesapla", "gp-cift-hesapla gp-ana-btn", () => gpIstek("hesap", { id: GP.acik.pano.id })); b.disabled = calisiyor || GP.mesgul || !GP.acik.hesap.baslatilabilir; g.appendChild(b); }
        return g;
    }
    const cubuk = () => gpCubuklar(v.cubuklar.map(x => [x[0], Math.abs(x[1] || 0), x[1] === null ? "Yok" : gpDeger(v, x[1]), false]), Math.max.apply(null, v.cubuklar.map(x => Math.abs(x[1] || 0)).concat([0])));
    if (k.tur === "olcu") g.appendChild(elYap("div", "gp-buyuk-sayi", v.bicim === "oran" ? ftOran(v.deger) : gpSayi(v.deger)));
    else if (k.tur === "dagilim" || k.tur === "karsilastir") {
        const s = v.satirlar.map(x => [x[0], x[2], ftBinlik(x[1]) + " · " + ftOran(x[2]), false]);
        if (v.diger) s.push(["Diğer (" + ftBinlik(v.diger[0]) + " değer)", v.diger[2], ftBinlik(v.diger[1]) + " · " + ftOran(v.diger[2]), true]);
        if (v.bos && v.bos[0]) s.push(["Boş", v.bos[1], ftBinlik(v.bos[0]) + " · " + ftOran(v.bos[1]), true]);
        g.appendChild(gpCubuklar(s, Math.max.apply(null, s.map(x => x[1]).concat([0]))));
        if (v.benzerlik !== null && v.benzerlik !== undefined) g.appendChild(elYap("div", "gp-dis-not", "İkisi de dolu satırlarda aynı olanların payı: " + ftOran(v.benzerlik)));
    } else if (k.tur === "pasta") g.appendChild(gpPasta(v));
    else if (k.tur === "pareto") g.appendChild(gpPareto(v));
    else if (k.tur === "agac") g.appendChild(gpAgac(v));
    else if (k.tur === "zaman") g.appendChild(gpZaman(v));
    else if (k.tur === "degisim") g.appendChild(gpDegisim(v));
    else if (["cizgi", "alan", "birikim", "kumulatif", "yogunluk", "trend", "iliski", "oran"].indexOf(k.tur) >= 0) g.appendChild(gpCizgi(v));
    else if (k.tur === "kutu") g.appendChild(gpKutu(v));
    else if (k.tur === "kutular") g.appendChild(gpKutular(v));
    else if (k.tur === "histogram") g.appendChild(gpHistogram(v));
    else if (k.tur === "sacilim" || k.tur === "isi") g.appendChild(gpIsi(v));
    else if (k.tur === "yigin" || k.tur === "yigin100") g.appendChild(gpYigin(v));
    else if (k.tur === "korelasyon") g.appendChild(gpKorelasyon(v));
    else if (k.tur === "suzme") g.appendChild(gpSuzme(v, k));
    else if (k.tur === "sfa") g.appendChild(gpSfa(v));
    else if (k.tur === "metin") g.appendChild(v.metin ? elYap("div", "gp-metin", v.metin) : elYap("div", "gl-not gp-sorun gp-metin-bos", "Metni yazmak için «Veri» düğmesine basın."));
    else if (k.tur === "tablo") g.appendChild(gpTablo(v));
    else if (v.basliklar) g.appendChild(gpGenelTablo(v));
    else if (v.cubuklar) { g.appendChild(cubuk()); if (v.kalan) g.appendChild(elYap("div", "gp-dis-not", "Gösterilmeyen: " + ftBinlik(v.kalan) + " grup")); }
    else g.appendChild(gpCubuklar(v.satirlar.map(x => [x[0], x[1], ftOran(x[1]), false]), Math.max.apply(null, v.satirlar.map(x => x[1]).concat([0])), "gp-boslar"));
    return g;
}
/* KARTIN VERİSİ: kartın istediği ölçü ve kolonlar (paletteki tanımına göre) kartın içinden seçilir; her seçim kutusunda
   yalnız o karta UYGUN kolonlar çıkar. Seçim tamamlanınca hemen kaydedilir. Süzme kartında süzülecek boyut seçilir. */
function gpVeriFormu(a, k) {
    const form = elYap("div", "gp-veri-form"), pl = (a.palet || []).find(x => x.tur === k.tur) || { k1: [], k2: [], olculer: [] };
    /* «Veri» ile açıldıysa seçimler eklenip çıkarılırken form AÇIK kalır; kolonu henüz seçilmemiş kartta seçim tamamlanınca kapanır */
    const acikca = GP.duzenle === k.id, enCok = a.coklu_en_cok || 12;
    /* ÇOKLU SEÇİM: k.kolonlar / k.kolonlar2 / k.olculer listeleri; ilk öğe tek alanlarda da durur (k.kolon, k.kolon2, k.olcu) */
    const liste = (alan, tek) => Array.isArray(k[alan]) && k[alan].length ? k[alan].slice() : (k[tek] ? [k[tek]] : []);
    const yaz = (alan, tek, l) => { k[alan] = l; k[tek] = l[0] || ""; };
    const k2Gerek = () => pl.k2.length > 0 && !(k.tur === "kirilim" && k.olcu === "satir");
    const tam = () => k.tur === "olcu" ? (liste("olculer", "olcu").every(o => o === "satir" || o === "kolon") || !!k.kolon || !!k.hepsi) : k.tur === "suzme" ? !!k.boyut : !pl.k1.length || (!!k.kolon && (!k2Gerek() || !!k.kolon2));
    /* seçim çoğalınca kart KENDİLİĞİNDEN büyür (içerik sığsın; kullanıcı sonra yine istediği boyuta çeker): sayı kutusu
       çok kolonda en az 2 × 2 (tablo), çok ölçüde en az 2 genişlik; diğer kartlarda grafik sayısı kadar genişlik (en çok ızgara) */
    const buyut = () => {
        const kl = liste("kolonlar", "kolon").length;
        if (k.tur === "olcu") {
            const ol = liste("olculer", "olcu");
            const kolonOlcusu = ol.some(o => o !== "satir" && o !== "kolon");
            if (ol.length > 2 || kl > 1) k.g = Math.max(k.g || 1, 2);
            if (kl > 1 && kolonOlcusu) k.y = Math.max(k.y || 1, 2);
            if (k.hepsi && kolonOlcusu) { k.g = Math.max(k.g || 1, Math.min(a.g_en_cok || 4, ol.length > 4 ? 4 : 2)); k.y = Math.max(k.y || 1, a.y_en_cok || 3); }      /* bütün kolonlar: tablo */
        } else {
            const n = kl * (k2Gerek() ? Math.max(1, liste("kolonlar2", "kolon2").length) : 1);
            if (n > 1) k.g = Math.max(k.g || 2, Math.min(a.g_en_cok || 4, n));
        }
    };
    const bitir = () => { buyut(); if (tam()) { if (!acikca) GP.duzenle = null; gpKaydet(); } else gpCiz(); };
    const secim = (etiket, sinif, secenekler, deger, degisince) => {
        const l = elYap("label", "kts-isk-alan " + sinif); l.appendChild(elYap("span", "", etiket));
        const s = document.createElement("select");
        secenekler.forEach(o => { const op = document.createElement("option"); op.value = o[0]; op.textContent = o[1]; s.appendChild(op); });
        s.value = deger || ""; s.onchange = () => { degisince(s.value); if (tam()) { GP.duzenle = null; gpKaydet(); } else gpCiz(); };
        l.appendChild(s); form.appendChild(l);
    };
    /* tıklanabilir çipler (birden çok seçilebilir; tıklayınca hemen uygulanır). ogeler: [{deger, ad, secili, kapali, ipucu}] */
    const cipler = (etiket, sinif, ogeler, tikla, eksik) => {
        /* eksik: bu seçim yapılmadan kart çizilemez -> başlık kırmızı ve «seçin» der (kutuda neden bir şey görünmediği belli olsun) */
        const l = elYap("div", "kts-isk-alan gp-veri-cok " + sinif + (eksik ? " gp-veri-eksik" : "")); l.appendChild(elYap("span", "", etiket + (eksik ? " seçin" : "")));
        const kap = elYap("div", "gp-suz-cipler"); kap.setAttribute("role", "group"); kap.setAttribute("aria-label", etiket);
        if (!ogeler.length) kap.appendChild(elYap("span", "gl-not", "Kolon yok"));
        ogeler.forEach(o => {
            const b = elYap("button", "gp-suz-cip" + (o.secili ? " secili" : ""), o.ad);
            b.type = "button"; b.disabled = !!o.kapali; b.setAttribute("aria-pressed", o.secili ? "true" : "false"); if (o.ipucu) b.title = o.ipucu;
            b.onclick = () => tikla(o.deger);
            kap.appendChild(b);
        });
        l.appendChild(kap); form.appendChild(l);
    };
    const SINIF_AD = { sayisal: "sayısal", kategorik: "kategorik", tarih: "tarih", diger: "diğer" };
    /* KOLON ÇİPLERİ: tablonun BÜTÜN kolonları görünür; bu analize uymayan kolon kapalıdır ve nedenini söyler (uygunlar önde) */
    const kolonCipleri = (etiket, sinif, uygunMu, neden, alan, tek, diger, sonra, sinir, hepsi) => {
        const enCok_ = sinir || enCok, secili = liste(alan, tek), dolu = secili.length >= enCok_;
        const ogeler = a.kolonlar.map(c => {
            const u = uygunMu(c), ayni = diger.length === 1 && diger[0] === c.ad, sec = secili.indexOf(c.ad) >= 0;
            return { deger: c.ad, ad: c.ad, secili: sec, kapali: !u || ayni || (dolu && !sec), sira: u ? 0 : 1,
                     ipucu: !u ? neden(c) : ayni ? "Diğer seçimle aynı kolon olamaz" : dolu && !sec ? "Bir kartta en çok " + enCok_ + " kolon seçilir" : "" };
        });
        ogeler.sort((x, y) => x.sira - y.sira);
        /* hepsi (yalnız sayı kutusu): en başta «Bütün Kolonlar» çipi; seçiliyken ölçüler bütün kolonlar için tablo olur */
        if (hepsi) ogeler.unshift({ deger: "\u0000hepsi", ad: "Bütün Kolonlar", secili: !!k.hepsi, ipucu: "Seçili ölçüler tablonun bütün kolonları için" });
        cipler(etiket, sinif, ogeler, v => {
            if (v === "\u0000hepsi") { k.hepsi = !k.hepsi; if (k.hepsi) yaz(alan, tek, []); bitir(); return; }
            const l = liste(alan, tek), i = l.indexOf(v); if (i >= 0) l.splice(i, 1); else l.push(v);
            if (hepsi) k.hepsi = false;
            yaz(alan, tek, l); if (sonra) sonra(); bitir();
        }, hepsi ? !tam() : acikca && !secili.length);
    };
    const sinifli = siniflar => [c => (c.siniflar || []).some(x => siniflar.indexOf(x) >= 0),
        c => "Bu analiz " + siniflar.map(x => SINIF_AD[x] || x).join(" ya da ") + " kolon ister; bu kolonun türü: " + (c.tur || "diğer")];
    const tamamDugmesi = () => { if (acikca) form.appendChild(gpDugme("Tamam", "gp-veri-tamam gp-ana-btn", () => { GP.duzenle = null; gpCiz(); }, "Seçimi kapat")); };
    if (k.tur === "suzme") { const b = (a.hesap && a.hesap.boyutlar) || []; secim("Süzülecek Kolon", "gp-veri-boyut", [["", b.length ? "Kolon seçin" : "Dönem ya da segment kolonu yok"]].concat(b.map(x => [x.kod, x.ad])), k.boyut, v => { k.boyut = v; }); return form; }
    if (k.tur === "metin") {
        const l = elYap("label", "kts-isk-alan gp-veri-metin"); l.appendChild(elYap("span", "", "Metin"));
        const m = document.createElement("textarea"); m.value = k.metin || ""; m.maxLength = 2000; m.rows = 3;
        m.onchange = () => { k.metin = m.value; GP.duzenle = null; gpKaydet(); };
        l.appendChild(m); form.appendChild(l);
        return form;
    }
    if (k.tur === "olcu") {
        /* SAYI KUTUSU: birden çok ölçü ve birden çok kolon seçilebilir (tek kolonda ölçüler kutucuk, çok kolonda tablo) */
        const ol = liste("olculer", "olcu"), kolonOlcu = ol.filter(o => o !== "satir" && o !== "kolon");
        /* ölçüler HEP AYNI sırada (sunucudan: olcu_sirasi); kolon isteyen ilk ölçü eklenirken kolon seçili değilse «Bütün
           Kolonlar» kendiliğinden seçilir (seçilen ölçü kutuda hemen görünsün) */
        const sira = (a.olcu_sirasi || []).filter(o => a.olculer[o]).concat(Object.keys(a.olculer).filter(o => (a.olcu_sirasi || []).indexOf(o) < 0));
        cipler("Ölçü", "gp-veri-olcu", sira.map(o => ({ deger: o, ad: a.olculer[o], secili: ol.indexOf(o) >= 0 })), v => {
            const l = liste("olculer", "olcu"), i = l.indexOf(v);
            if (i >= 0) { if (l.length === 1) return; l.splice(i, 1); } else l.push(v);
            l.sort((x, y) => sira.indexOf(x) - sira.indexOf(y));
            yaz("olculer", "olcu", l);
            if (v !== "satir" && v !== "kolon" && i < 0 && !k.kolon && !k.hepsi) k.hepsi = true;
            bitir();
        });
        if (kolonOlcu.length) kolonCipleri("Kolon", "gp-veri-kolon", c => kolonOlcu.some(o => (c.olculer || []).indexOf(o) >= 0),
            c => "Seçili ölçüler bu kolonda hesaplanamıyor (türü: " + (c.tur || "diğer") + ")", "kolonlar", "kolon", [], null, a.olcu_kolon_en_cok || 30, true);
        tamamDugmesi();
        return form;
    }
    if (pl.olculer.length) { if (!k.olcu) k.olcu = pl.olculer[0]; secim("Ölçü", "gp-veri-olcu", pl.olculer.map(o => [o, (a.grup_olculer || {})[o] || o]), k.olcu, v => { k.olcu = v; }); }
    if (pl.k1.length) kolonCipleri(pl.k1_ad, "gp-veri-kolon", sinifli(pl.k1)[0], sinifli(pl.k1)[1], "kolonlar", "kolon", k2Gerek() ? liste("kolonlar2", "kolon2") : []);
    if (k2Gerek()) kolonCipleri(pl.k2_ad, "gp-veri-kolon2", sinifli(pl.k2)[0], sinifli(pl.k2)[1], "kolonlar2", "kolon2", liste("kolonlar", "kolon"), () => { if (pl.degerli) k.deger = ""; });
    const kolonu = ad => a.kolonlar.find(c => c.ad === ad) || {};
    /* aralıklanan kolon sayısalsa: kaç aralığa bölüneceği (sınırlar yuvarlak sayılara oturur) */
    if (pl.aralikli && (kolonu(k.kolon).siniflar || []).indexOf("sayisal") >= 0)
        secim("Aralık Sayısı", "gp-veri-kova", (a.aralik_secenek || [5, 10, 20]).map(x => [String(x), "En çok " + x + " aralık"]), String(k.kova || a.aralik_varsayilan || 10), v => { k.kova = Number(v); });
    /* oran: ikinci kolonun hangi değeri sayılacak (seçilmezse «1», o da yoksa en az görülen değer) */
    if (pl.degerli && k.kolon2) secim("Sayılan Değer", "gp-veri-deger", [["", "Kendiliğinden (1 ya da en az görülen)"]].concat((kolonu(k.kolon2).degerler || []).map(d => [d[0], d[1]])), k.deger || "", v => { k.deger = v; });
    tamamDugmesi();
    return form;
}

/* ---- sayfa ---- */
function gpCiz() {
    const kok = document.getElementById("gp-kok");
    if (!kok) return;
    kok.textContent = "";
    if (GP.hata) { const h = elYap("div", "gl-olcum-uyari yz-bildirim yz-sabit gp-hata"); h.setAttribute("role", "status"); yzBildirim(h, GP.hata, false, () => { GP.hata = ""; h.hidden = true; }); kok.appendChild(h); }
    if (GP.acik) { gpPanoCiz(kok); return; }
    const ust = elYap("div", "gp-ust");
    ust.append(elYap("h2", "gp-baslik", "Gösterge Paneli"), elYap("span", "gp-alt-baslik", "Kendi panolarınızı kurun; analizleri sürükleyip bırakın, yerini ve boyutunu değiştirin."));
    kok.appendChild(ust);
    const sayilar = elYap("div", "gp-sayilar");
    [["Pano", GP.panolar.length], ["Kart", GP.panolar.reduce((t, p) => t + (p.kart || 0), 0)], ["Tablo", new Set(GP.panolar.map(p => p.tablo).filter(Boolean)).size]].forEach(s => {
        const d = elYap("div", "gp-sayi"); d.append(elYap("span", "gp-sayi-ad", s[0]), elYap("b", "gp-sayi-deger", ftBinlik(s[1]))); sayilar.appendChild(d);
    });
    kok.appendChild(sayilar);
    const izgara = elYap("div", "gp-liste");
    const yeni = elYap("button", "gp-kutu gp-yeni");
    yeni.type = "button"; yeni.disabled = GP.mesgul;
    yeni.append(elYap("span", "gp-arti", "+"), elYap("b", "gp-yeni-ad", "Yeni Pano"), elYap("span", "gp-yeni-not", "Sıfırdan kurun."));
    yeni.onclick = () => gpIstek("olustur", { ad: "Yeni Pano " + ftBinlik(GP.panolar.length + 1) });
    izgara.appendChild(yeni);
    GP.panolar.forEach(p => {
        const k = elYap("div", "gp-kutu gp-pano-kart");
        const bas = elYap("div", "gp-kart-bas");
        bas.append(elYap("span", "gp-kart-tur", p.tablo || "Tablo seçilmedi"), elYap("span", "gp-kart-tur", ftBinlik(p.kart) + " kart"));
        const g = elYap("div", "gp-pano-govde");
        g.append(elYap("b", "gp-pano-ad", p.ad), elYap("span", "gp-pano-tarih", gpTarih(p.zaman)));
        /* kartın kendisine basınca pano AÇILIR (ayrı «Aç» düğmesi yok). «Sil» iki adımlıdır: önce sorar, «Evet, Sil» ile siler
           (native confirm() yok: Dataiku iframe'inde akışı durdurur). */
        const dg = elYap("div", "gp-pano-dugme"), dur = f => e => { e.stopPropagation(); f(); };
        if (GP.silOnay === p.id) {
            k.classList.add("gp-sil-onay");
            dg.append(elYap("b", "gp-sil-soru", "Bu pano silinsin mi? Geri alınamaz."), gpDugme("Evet, Sil", "gp-pano-sil-evet gp-ana-btn", dur(() => { GP.silOnay = null; gpIstek("sil", { id: p.id }); }), "«" + p.ad + "» panosunu kalıcı olarak sil"),
                      gpDugme("Vazgeç", "gp-pano-sil-vazgec", dur(() => { GP.silOnay = null; gpCiz(); })));
        } else {
            dg.appendChild(gpDugme("Sil", "gp-pano-sil", dur(() => { GP.silOnay = p.id; gpCiz(); }), "«" + p.ad + "» panosunu sil"));
            k.setAttribute("role", "button"); k.tabIndex = 0; k.title = "«" + p.ad + "» panosunu aç"; k.classList.add("gp-tiklanir");
            k.onclick = () => { GP.silOnay = null; gpIstek("ac", { id: p.id }); };
            k.onkeydown = e => { if ((e.key === "Enter" || e.key === " ") && e.target === k) { e.preventDefault(); k.onclick(); } };
        }
        k.append(bas, g, dg);
        izgara.appendChild(k);
    });
    kok.appendChild(izgara);
}
function gpPanoCiz(kok) {
    const a = GP.acik, ust = elYap("div", "gp-ust gp-pano-ust");
    ust.appendChild(gpDugme("Panolar", "gp-geri", () => { GP.acik = null; GP.duzenle = null; gpIstek("liste"); }, "Pano listesine dön"));
    const ad = document.createElement("input");
    ad.type = "text"; ad.className = "gp-ad-giris"; ad.value = a.pano.ad; ad.maxLength = 60; ad.setAttribute("aria-label", "Panonun adı");
    ad.onchange = () => { if (ad.value.trim() && ad.value.trim() !== a.pano.ad) gpIstek("kaydet", { id: a.pano.id, ad: ad.value }); else ad.value = a.pano.ad; };
    ust.appendChild(ad);
    /* veri kaynağı: açık çalışmanın tabloları (değişirse kartlar boşalır: kolonlar başka) */
    const sec = document.createElement("select");
    sec.className = "gp-tablo-sec"; sec.setAttribute("aria-label", "Panonun veri kaynağı");
    const secenek = (d, m) => { const o = document.createElement("option"); o.value = d; o.textContent = m; sec.appendChild(o); };
    if (!a.pano.tablo) secenek("", GP.tablolar.length ? "Tablo seçin" : "Açık çalışmada tablo yok");
    else if (!GP.tablolar.some(t => t.ad === a.pano.tablo)) secenek(a.pano.tablo, a.pano.tablo_gorunen);
    GP.tablolar.forEach(t => secenek(t.ad, t.gorunen));
    sec.value = a.pano.tablo;
    sec.onchange = () => { if (sec.value !== a.pano.tablo) gpIstek("kaydet", { id: a.pano.id, tablo: sec.value }); };
    ust.appendChild(sec);
    const hs = a.hesap || { var: false, donem: { degerler: [] }, segment: { degerler: [] } }, is_ = hs.is || {}, calisiyor = is_.durum === "calisiyor";
    if (a.tablo.kolon) { const c = elYap("span", "kts-cip gri gp-tablo-kolon", ftBinlik(a.tablo.kolon) + " kolon" + (a.tablo.tum_kolon && a.tablo.tum_kolon !== a.tablo.kolon ? " (" + ftBinlik(a.tablo.tum_kolon) + " kolondan)" : "")); c.title = "Pano yalnız tabloda seçili (kalan) kolonlarla hesaplanır"; ust.appendChild(c); }
    if (a.tablo.ozet_var || hs.var) ust.append(elYap("span", "kts-cip gri gp-tablo-satir", ftBinlik(a.tablo.satir) + " satır"),
        elYap("span", "kts-cip gri gp-tablo-zaman", hs.var ? (hs.ornek ? "Örneklem: " : "Tam veri: ") + gpTarih(hs.zaman) : "Özet: " + gpTarih(a.tablo.zaman)));
    kok.appendChild(ust);
    const hazir = !!a.pano.tablo && (a.tablo.ozet_var || hs.var);
    /* TAM VERİ HESABI: tablo bir kez, tamamıyla taranır; kartlar ve süzme bu hesaptan gelir */
    if (a.pano.tablo) {
        const serit = elYap("div", "gp-hesap" + (calisiyor ? " calisiyor" : ""));
        const basla = (metin, yeniden) => { const b = gpDugme(metin, "gp-hesap-basla gp-ana-btn", () => gpIstek("hesap", { id: a.pano.id, yeniden: yeniden ? 1 : 0 })); b.disabled = GP.mesgul || !hs.baslatilabilir; if (!hs.baslatilabilir) b.title = hs.neden; return b; };
        if (calisiyor) {
            serit.append(elYap("b", "gp-hesap-durum", is_.ne === "cift" ? (is_.ornek ? "İki kolonlu analiz örneklemde hesaplanıyor" : "İki kolonlu analiz tablonun tamamında hesaplanıyor") : (is_.ornek ? "Örneklem hesaplanıyor" : "Tablonun tamamı hesaplanıyor")), elYap("span", "kts-cip gri gp-hesap-sure", "Geçen süre: " + gpSure(is_.gecen)));
            /* İLERLEME: kaçta kaçı okundu (Spark görevleri = tablonun parçaları), toplam satır / kolon / dosya */
            const il = is_.ilerleme;
            if (il) {
                if (il.asama) serit.appendChild(elYap("span", "kts-cip gri gp-il-asama", il.asama));
                if (il.oran !== null && il.oran !== undefined) {
                    const cubuk = elYap("span", "gp-il-cubuk"), dolu = elYap("span", "gp-il-dolu");
                    dolu.style.width = Math.max(0, Math.min(100, il.oran * 100)) + "%"; cubuk.appendChild(dolu);
                    cubuk.setAttribute("role", "progressbar"); cubuk.setAttribute("aria-valuemin", "0"); cubuk.setAttribute("aria-valuemax", "100"); cubuk.setAttribute("aria-valuenow", String(Math.round(il.oran * 100)));
                    serit.append(cubuk, elYap("span", "kts-cip gri gp-il-oran", "Okunan: " + ftOran(il.oran) + " (" + ftBinlik(il.gorev[0]) + " / " + ftBinlik(il.gorev[1]) + " parça)"));
                }
                if (il.satir) { const c = elYap("span", "kts-cip gri gp-il-satir", (il.okunan_satir !== null && il.okunan_satir !== undefined ? "Yaklaşık " + ftBinlik(il.okunan_satir) + " / " : is_.ornek ? "Tabloda " : "Toplam ") + ftBinlik(il.satir) + " satır"); c.title = "Okunan satır, biten parçaların oranından yaklaşık hesaplanır; toplam satır kesindir"; serit.appendChild(c); }
                if (il.kolon) serit.appendChild(elYap("span", "kts-cip gri gp-il-kolon", ftBinlik(il.kolon) + " kolon" + (il.dosya ? " · " + ftBinlik(il.dosya) + " dosya" : "")));
            }
            serit.appendChild(gpDugme("Durdur", "gp-hesap-durdur", () => gpIstek("hesap_durdur", { id: a.pano.id })));
        } else {
            if (is_.durum === "hata") { const h = elYap("div", "gl-olcum-uyari gp-hesap-hata"); h.append(elYap("b", "", is_.ornek ? "Örneklem hesabı tamamlanamadı" : "Tam veri hesabı tamamlanamadı"), elYap("span", "", is_.hata)); serit.appendChild(h); }
            if (is_.durum === "durduruldu") serit.appendChild(elYap("span", "kts-cip gri gp-hesap-durdu", "Hesap durduruldu"));
            /* KAPSAM SEÇİMİ: tam veri ya da örneklem (yöntem ve hedef satır); seçenekler tıklanabilir çip. Örneklemde sonuçlar
               ağırlıkla tablonun tamamına ölçeklenir (tahmin). */
            const kapsamSecici = yeniden => {
                const dVar = hs.ornek_dosya_varsayilan || 24;
                const k = GP.kapsam || (GP.kapsam = { tur: "tam", yontem: "rastgele", hedef: (hs.ornek_hedefler || [])[1] || 10000000, dosya: dVar }), kutu = elYap("div", "gp-kapsam");
                if (k.dosya === undefined || k.dosya === true) k.dosya = dVar;
                const satir = (ad, sinif, secenekler, secili, sec, neden) => {
                    const r = elYap("div", "gp-kapsam-satir " + sinif); r.appendChild(elYap("b", "gp-kapsam-ad", ad));
                    const cipler = elYap("div", "gp-suz-cipler");
                    secenekler.forEach(o => { const n = neden ? neden(o[0]) : "", c = elYap("button", "gp-suz-cip" + (o[0] === secili ? " secili" : ""), o[1]); c.type = "button"; c.setAttribute("aria-pressed", o[0] === secili ? "true" : "false"); c.disabled = !!n || GP.mesgul; if (n) c.title = n; c.onclick = () => { sec(o[0]); gpCiz(); }; cipler.appendChild(c); });
                    r.appendChild(cipler); kutu.appendChild(r);
                    return cipler;
                };
                const turCipleri = satir("Kapsam", "gp-kapsam-tur", [["tam", "Tam Veri"], ["ornek", "Örneklem"]], k.tur, v => { k.tur = v; });
                if (k.tur === "ornek") {
                    const rl = hs.roller || {};
                    satir("Yöntem", "gp-kapsam-yontem", hs.ornek_yontemler || [], k.yontem, v => { k.yontem = v; }, kod => kod !== "rastgele" && !rl.donem ? "Tablonun dönem kolonu seçilmedi (Kaynak Tablolar > 04)" : kod === "hedef_donem" && !rl.hedef ? "Tablonun hedef kolonu seçilmedi (Kaynak Tablolar > 04)" : "");
                    satir("Hedef Satır", "gp-kapsam-hedef", (hs.ornek_hedefler || []).map(h => [h, ftBinlik(h)]), k.hedef, v => { k.hedef = v; });
                    /* okuma: yalnız seçilen dosyalar (hızlı; zamana yayılmış dosyalar) ya da bütün dosyalar (her satır aday) */
                    satir("Okuma", "gp-kapsam-okuma", (hs.ornek_dosyalar || [12, 24, 48, 96, 0]).map(d => [d, d ? ftBinlik(d) + " Dosya" : "Bütün Dosyalar"]), k.dosya, v => { k.dosya = v; });
                }
                const dg = elYap("div", "gp-kapsam-dugme");
                const b = gpDugme("Hesabı Başlat", "gp-hesap-basla gp-ana-btn", () => { GP.kapsamAcik = false; gpIstek("hesap", { id: a.pano.id, yeniden: yeniden ? 1 : 0, kapsam: k.tur === "ornek" ? { tur: "ornek", yontem: k.yontem, hedef: k.hedef, dosya: k.dosya } : { tur: "tam" } }); });
                b.disabled = GP.mesgul || !hs.baslatilabilir; if (!hs.baslatilabilir) b.title = hs.neden;
                dg.appendChild(b);
                if (yeniden) dg.appendChild(gpDugme("Vazgeç", "gp-kapsam-vazgec", () => { GP.kapsamAcik = false; gpCiz(); }));
                /* düğmeler: TAM VERİ seçiliyken kapsam çiplerinin SAĞINDA (aynı satırda); ÖRNEKLEM seçiliyken seçeneklerin altında */
                if (k.tur === "ornek") kutu.appendChild(dg);
                else { dg.classList.add("yanda"); turCipleri.appendChild(dg); }
                return kutu;
            };
            if (!hs.var) serit.append(elYap("b", "gp-hesap-durum", "Hesap yok: kapsamı seçip başlatın"), kapsamSecici(false));
            else if (GP.kapsamAcik) serit.appendChild(kapsamSecici(true));
            else {
                if (hs.ornek) { const c = elYap("span", "kts-cip sari gp-hesap-ornek", "Örneklemden tahmin: " + hs.ornek.yontem_ad + (hs.ornek.dosya_sayisi ? ", " + ftBinlik(hs.ornek.dosya_sayisi[0]) + " / " + ftBinlik(hs.ornek.dosya_sayisi[1]) + " dosyadan" : "") + (hs.ornek.satir ? ", " + ftBinlik(hs.ornek.satir) + " satır okundu" : "")); c.title = "Sayılar örneklemden, ağırlıkla tablonun tamamına ölçeklenmiş TAHMİNdir; tam veri için «Yeniden Hesapla» ile kapsamı değiştirin"; serit.appendChild(c); }
                if ((hs.atlanan_boyut || []).length) { const c = elYap("span", "kts-cip sari gp-hesap-atlanan", "Çok değerli olduğu için süzülemiyor: " + hs.atlanan_boyut.join(", ")); c.title = "Bu kolonlar segment / hedef rolünde ama farklı değeri çok fazla; süzme ve kırılım boyutu yapılmadı"; serit.appendChild(c); }
                if (hs.eski) { const c = elYap("span", "kts-cip sari gp-hesap-eski", "Kolon seçimi ya da roller değişti"); c.title = "Hesap, tablonun önceki kolon seçimi ve dönem / segment rolleriyle yapıldı"; serit.appendChild(c); }
                /* SÜRE: son hesabın toplam süresi ve aşamaları (zaman nereye gitti). Başlatma = toplam - Spark aşamaları
                   (Dataiku işinin kurulması ve Spark'ın açılması) */
                if (hs.sure && hs.sure.toplam) {
                    const asamaTop = (hs.sure.asamalar || []).reduce((t, x) => t + (x[1] || 0), 0), parcalar = [["Başlatma", Math.max(0, hs.sure.toplam - asamaTop)]].concat(hs.sure.asamalar || []);
                    /* çip tıklanınca aşamalar açılır / kapanır (ekranda hep durmaz) */
                    const c = elYap("button", "kts-cip gri gp-hesap-toplam-sure" + (GP.sureAcik ? " acik" : ""), "Hesap süresi: " + gpSure(hs.sure.toplam)); c.type = "button";
                    c.title = "Aşama sürelerini " + (GP.sureAcik ? "gizle" : "göster"); c.setAttribute("aria-expanded", GP.sureAcik ? "true" : "false");
                    c.onclick = () => { GP.sureAcik = !GP.sureAcik; gpCiz(); }; serit.appendChild(c);
                    if (GP.sureAcik) {
                        const dok = elYap("div", "gp-hesap-asamalar");
                        parcalar.filter(x => x[1] >= 0.5).forEach(x => dok.appendChild(elYap("span", "kts-cip gri", x[0] + ": " + gpSure(x[1]))));
                        /* sayımların toplandığı yol: «Vektörel» (hızlı; Arrow) ya da «Spark» (Arrow kurulamadıysa) */
                        if (hs.sure.toplama) { const yc = elYap("span", "kts-cip gri gp-hesap-toplama", "Toplama yolu: " + (hs.sure.toplama === "arrow" ? "Vektörel" : "Spark")); yc.title = hs.sure.toplama === "arrow" ? "Satırlar parça parça, kolon dizileri olarak toplandı (hızlı yol)" : "Vektörel yol bu ortamda çalışmadı (pyarrow yok ya da Python çalışanı açılamadı); satır çoğaltarak toplandı (yavaş yol)"; dok.appendChild(yc); }
                        serit.appendChild(dok);
                    }
                }
                if (a.eksik) serit.appendChild(basla("Eksikleri Hesapla", false));
                serit.appendChild(gpDugme("Yeniden Hesapla", "gp-hesap-yenile", () => { GP.kapsam = hs.ornek ? { tur: "ornek", yontem: hs.ornek.yontem, hedef: hs.ornek.hedef, dosya: hs.ornek.dosya } : { tur: "tam", yontem: "rastgele", hedef: (hs.ornek_hedefler || [])[1] || 10000000, dosya: hs.ornek_dosya_varsayilan || 24 }; GP.kapsamAcik = true; gpCiz(); }, "Kapsamı (tam veri / örneklem) seçip yeniden hesapla"));
                serit.lastChild.disabled = GP.mesgul || !hs.baslatilabilir;
            }
            if (!hs.baslatilabilir && hs.neden) serit.appendChild(elYap("span", "gp-hesap-neden", hs.neden));
        }
        kok.appendChild(serit);
    }
    const calisma = elYap("div", "gp-calisma");
    /* PALET: eklenebilecek analizler. Sürükleyip panoya bırakılır (bir kartın üstüne bırakılırsa onun önüne girer) ya da
       tıklanır (sona eklenir). */
    /* yeni kart: hedefe göre analizlerde ikinci kolon, tablonun HEDEF rolündeki kolonla dolu gelir (değiştirilebilir) */
    const yeniKart = tur => { const pl = (a.palet || []).find(x => x.tur === tur) || {}; return { tur: tur, olcu: tur === "olcu" ? "satir" : (pl.olculer || [])[0], kolon2: pl.hedefli ? ((a.hesap && a.hesap.hedef) || [])[0] : undefined }; };
    /* ANALİZLER paneli açılır / kapanır: kapalıyken yalnız «Analiz Ekle» düğmesi durur, pano tam genişliği kullanır.
       Pano boşken açık gelir; kullanıcı kapatıp açtıkça seçimi korunur. */
    if (GP.paletAcik === undefined || GP.paletPano !== a.pano.id) { GP.paletAcik = !a.kartlar.length; GP.paletPano = a.pano.id; }
    const palet = elYap("div", "gp-palet");
    const pBas = elYap("div", "gp-palet-ust");
    pBas.append(elYap("b", "gp-palet-bas", "Analizler"), gpDugme("Gizle", "gp-palet-kapat", () => { GP.paletAcik = false; gpCiz(); }, "Analizler panelini kapat"));
    palet.appendChild(pBas);
    /* gruplar akordiyon: başlığa tıklanınca o grubun analizleri açılır (aynı anda bir grup açık; palet ekrana sığar) */
    let sonGrup = "";
    if (GP.acikGrup === undefined) GP.acikGrup = "Sayısal Kolon";
    (a.palet || []).forEach(pl => {
        if (pl.grup && pl.grup !== sonGrup) {
            sonGrup = pl.grup;
            const gb = elYap("button", "gp-palet-grup" + (GP.acikGrup === pl.grup ? " acik" : "")), adet = a.palet.filter(x => x.grup === pl.grup).length, grup = pl.grup;
            gb.type = "button"; gb.setAttribute("aria-expanded", GP.acikGrup === pl.grup ? "true" : "false");
            gb.append(elYap("span", "gp-palet-grup-ad", pl.grup), elYap("span", "gp-palet-grup-adet", ftBinlik(adet)));
            gb.onclick = () => { GP.acikGrup = GP.acikGrup === grup ? "" : grup; gpCiz(); };
            palet.appendChild(gb);
        }
        if (pl.grup !== GP.acikGrup) return;
        const b = elYap("button", "gp-palet-oge gp-palet-" + pl.tur);
        b.type = "button"; b.disabled = !hazir || GP.mesgul; b.draggable = hazir;
        b.title = !a.pano.tablo ? "Önce panonun tablosunu seçin" : !hazir ? "Tam veri hesabı bitince eklenir" : pl.aciklama + ". Sürükleyip panoya bırakın ya da tıklayın";
        const yazi = elYap("span", "gp-palet-yazi");
        yazi.appendChild(elYap("b", "", pl.ad));
        if (!pl.hazir) yazi.appendChild(elYap("span", "gp-palet-not", "Tam veri hesabı gerekir"));
        b.append(gpKucuk(pl.tur), yazi);
        b.onclick = () => { a.kartlar.push(yeniKart(pl.tur)); gpKaydet(); };
        b.ondragstart = e => { GP.paletTur = pl.tur; try { e.dataTransfer.effectAllowed = "copy"; e.dataTransfer.setData("text/plain", pl.tur); } catch (x) { /* yok */ } };
        b.ondragend = () => { GP.paletTur = null; };
        palet.appendChild(b);
    });
    const izgara = elYap("div", "gp-pano");
    izgara.style.setProperty("--gp-sutun", String(a.g_en_cok || 4));
    izgara.ondragover = e => { if (GP.paletTur) e.preventDefault(); };
    izgara.ondrop = e => { if (!GP.paletTur) return; e.preventDefault(); a.kartlar.push(yeniKart(GP.paletTur)); GP.paletTur = null; gpKaydet(); };
    if (!a.kartlar.length) izgara.appendChild(elYap("div", "gp-bos-alan", hazir ? "Soldan bir analizi sürükleyip buraya bırakın." : !a.pano.tablo ? "Önce panonun tablosunu seçin." : calisiyor ? "Hesap bitince soldan analiz ekleyin." : "Önce tam veri hesabını başlatın."));
    a.kartlar.forEach((k, i) => {
        const kart = elYap("div", "gp-kutu gp-kart gp-tur-" + k.tur);
        kart.style.gridColumn = "span " + k.g; kart.style.gridRow = "span " + k.y;
        kart.dataset.id = k.id;
        const bas = elYap("div", "gp-kart-bas gp-tutamak");
        bas.draggable = true; bas.title = "Sürükleyip bırakarak kartın yerini değiştirin";
        bas.appendChild(elYap("span", "gp-kart-tur", k.tur_adi));
        if (k.veri && k.veri.ornekten) { const c = elYap("span", "kts-cip gri gp-ornek-cip", "Örneklem"); c.title = "Bu kolonun ölçüleri örneklemden; tam tarama bitince tablonun tamamından olur"; bas.appendChild(c); }
        if (k.veri && k.veri.yaklasik) { const c = elYap("span", "kts-cip gri gp-yaklasik-cip", "Yaklaşık"); c.title = "Yüzdelikler (medyan, %25 ...) tablonun tamamındaki aralık sayımlarından yaklaşık hesaplanır; diğer sayılar kesindir"; bas.appendChild(c); }
        const kolonlu = (a.palet || []).some(pl => pl.tur === k.tur && pl.kolonlu), kAd = k.baslik || k.varsayilan || k.tur_adi;
        const dugmeler = elYap("span", "gp-kart-dugme");
        /* AD: kullanıcı karta kendi adını verir (boş bırakırsa ad kalkar) */
        dugmeler.appendChild(gpDugme("Ad", "gp-kart-ad", () => { GP.adDuzenle = GP.adDuzenle === k.id ? null : k.id; gpCiz(); const g_ = document.querySelector(".gp-ad-kutu"); if (g_) { g_.focus(); g_.select(); } }, "«" + kAd + "» kartına ad ver"));
        if (kolonlu) dugmeler.appendChild(gpDugme("Veri", "gp-kart-veri", () => { GP.duzenle = GP.duzenle === k.id ? null : k.id; gpCiz(); }, "«" + kAd + "» kartının verisini seç"));
        /* TAHTA: kartın resmi bir Tasarım Tahtası'na konur (tahta seçilir) */
        dugmeler.appendChild(gpDugme("Tahta", "gp-kart-tahta", () => { if (GP.tahtaSec === k.id) { GP.tahtaSec = null; gpCiz(); return; } GP.tahtaSec = k.id; GP.notSec = null; GP.tahtaHata = ""; GP.tahtaListe = null; gpCiz(); ttIstek("liste").then(() => { GP.tahtaListe = TT.tahtalar.slice(0, 40); if (GP.tahtaSec === k.id) gpCiz(); }); }, "«" + kAd + "» kartını resim olarak bir Tasarım Tahtası'na ekle"));
        dugmeler.appendChild(gpDugme("Not", "gp-kart-not", () => { if (GP.notSec === k.id) { GP.notSec = null; gpCiz(); return; } GP.notSec = k.id; GP.tahtaSec = null; GP.notHata = ""; GP.notListe = null; gpCiz(); ntIstek("liste").then(() => { GP.notListe = NT.notlar.slice(0, 40); if (GP.notSec === k.id) gpCiz(); }); }, "Kartı resim olarak bir notun sonuna ekle"));
        dugmeler.appendChild(gpDugme("×", "gp-kart-sil", () => { a.kartlar.splice(i, 1); gpKaydet(); }, "«" + kAd + "» kartını kaldır"));
        bas.appendChild(dugmeler);
        bas.ondragstart = e => { GP.suruklenen = k.id; kart.classList.add("gp-suruklenen"); try { e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", k.id); } catch (x) { /* yok */ } };
        bas.ondragend = () => { GP.suruklenen = null; kart.classList.remove("gp-suruklenen"); };
        kart.ondragover = e => { if (GP.paletTur || (GP.suruklenen && GP.suruklenen !== k.id)) { e.preventDefault(); e.stopPropagation(); kart.classList.add("gp-hedef"); } };
        kart.ondragleave = () => kart.classList.remove("gp-hedef");
        kart.ondrop = e => {
            e.preventDefault(); e.stopPropagation(); kart.classList.remove("gp-hedef");
            if (GP.paletTur) { a.kartlar.splice(i, 0, yeniKart(GP.paletTur)); GP.paletTur = null; gpKaydet(); return; }      /* paletten: bu kartın önüne */
            const kaynak = a.kartlar.findIndex(x => x.id === GP.suruklenen);
            if (kaynak < 0 || kaynak === i) return;
            const tasinan = a.kartlar.splice(kaynak, 1)[0];
            a.kartlar.splice(a.kartlar.findIndex(x => x.id === k.id) + (kaynak < i ? 1 : 0), 0, tasinan);
            GP.suruklenen = null; gpKaydet();
        };
        kart.appendChild(bas);
        if (GP.adDuzenle === k.id) {
            const gir = document.createElement("input");
            gir.type = "text"; gir.className = "gp-ad-kutu"; gir.maxLength = 60; gir.value = k.baslik || ""; gir.placeholder = "Kartın adı (boş bırakılırsa ad görünmez)"; gir.setAttribute("aria-label", "Kartın adı");
            const bitir = () => { if (GP.adDuzenle !== k.id) return; GP.adDuzenle = null; const m = gir.value.replace(/\s+/g, " ").trim(); if (m === (k.baslik || "")) { gpCiz(); return; } k.ad = m; k.adsiz = !m; gpKaydet(); };
            gir.onkeydown = e => { if (e.key === "Enter") bitir(); else if (e.key === "Escape") { GP.adDuzenle = null; gpCiz(); } };
            gir.onblur = bitir;
            kart.appendChild(gir);
        } else if (k.baslik) {
            const satir = elYap("div", "gp-ad-satir");
            const kaldir = gpDugme("×", "gp-ad-sil", () => { k.ad = ""; k.adsiz = true; gpKaydet(); }, "Kartın adını kaldır");
            satir.append(elYap("b", "gp-kart-baslik", k.baslik), kaldir);
            kart.appendChild(satir);
        }
        if (GP.notSec === k.id) {                        /* not seçme satırı: kullanıcının notları çip olarak */
            const ns = elYap("div", "gp-tahta-sec gp-not-sec");
            ns.setAttribute("role", "group"); ns.setAttribute("aria-label", "Kartın ekleneceği not");
            ns.appendChild(elYap("b", "", "Not"));
            if (GP.notIs) ns.appendChild(elYap("span", "kts-cip mavi gp-not-is", "Kart nota ekleniyor"));
            else if (!GP.notListe) ns.appendChild(elYap("span", "kts-cip mavi", "Notlar okunuyor"));
            else if (!GP.notListe.length) ns.appendChild(elYap("span", "gp-tahta-bos", "Henüz notunuz yok; önce Notlar'da bir not açın"));
            else GP.notListe.forEach(n_ => { const c = elYap("button", "gl-cip gl-cip-tik gp-not-cip", n_.ad); c.type = "button"; c.title = "Kartı «" + n_.ad + "» notunun sonuna ekle"; c.onclick = () => gpKartiNotaKoy(k, n_.id); ns.appendChild(c); });
            if (GP.notHata) ns.appendChild(elYap("span", "nt-arac-hata gp-not-hata", GP.notHata));
            if (!GP.notIs) ns.appendChild(gpDugme("Vazgeç", "gp-not-vazgec", () => { GP.notSec = null; gpCiz(); }));
            kart.appendChild(ns);
        }
        if (GP.tahtaSec === k.id) {                      /* tahta seçme satırı: kullanıcının tahtaları çip olarak */
            const ts = elYap("div", "gp-tahta-sec");
            ts.setAttribute("role", "group"); ts.setAttribute("aria-label", "Kartın ekleneceği tahta");
            ts.appendChild(elYap("b", "", "Tahta"));
            if (GP.tahtaIs) ts.appendChild(elYap("span", "kts-cip mavi gp-tahta-is", "Kart hazırlanıyor"));
            else if (!GP.tahtaListe) ts.appendChild(elYap("span", "kts-cip mavi", "Tahtalar okunuyor"));
            else if (!GP.tahtaListe.length) ts.appendChild(elYap("span", "gp-tahta-bos", "Henüz tahtanız yok; önce Tasarım Tahtası'nda bir tahta açın"));
            else GP.tahtaListe.forEach(t_ => { const c = elYap("button", "gl-cip gl-cip-tik gp-tahta-cip", t_.ad); c.type = "button"; c.title = "Kartı «" + t_.ad + "» tahtasına ekle"; c.onclick = () => gpKartiTahtayaKoy(k, t_.id); ts.appendChild(c); });
            if (GP.tahtaHata) ts.appendChild(elYap("span", "nt-arac-hata gp-tahta-hata", GP.tahtaHata));
            if (!GP.tahtaIs) ts.appendChild(gpDugme("Vazgeç", "gp-tahta-vazgec", () => { GP.tahtaSec = null; gpCiz(); }));
            kart.appendChild(ts);
        }
        /* kolonu henüz seçilmemiş kartta form kartın İÇİNDE; «Veri» ile açılınca kartın ALTINDA açılır (kart görünmeye devam
           eder: seçim eklenip çıkarıldıkça sonuç hemen görülür) */
        if (k.veri && k.veri.bekliyor) kart.appendChild(gpVeriFormu(a, k));
        else {
            kart.appendChild(gpKartIcerik(k));
            if (GP.duzenle === k.id) {
                const f = gpVeriFormu(a, k); f.classList.add("gp-veri-acilir"); kart.classList.add("gp-duzenleniyor"); kart.appendChild(f);
                requestAnimationFrame(() => { if (f.isConnected && f.getBoundingClientRect().right > document.documentElement.clientWidth - 8) f.classList.add("gp-veri-sola"); });
            }
        }
        /* BOYUT: sağ alt köşe çekilir; ızgaranın sütun ve satır birimine oturur (bırakınca kaydedilir) */
        const boyut = elYap("span", "gp-boyut");
        boyut.title = "Çekerek kartın boyutunu değiştirin"; boyut.setAttribute("role", "slider"); boyut.setAttribute("aria-label", "«" + kAd + "» kartının boyutu"); boyut.tabIndex = 0;
        boyut.setAttribute("aria-valuetext", k.g + " sütun, " + k.y + " satır");
        const uygula = (g, y) => { g = Math.max(1, Math.min(a.g_en_cok || 4, g)); y = Math.max(1, Math.min(a.y_en_cok || 3, y)); if (g === k.g && y === k.y) return false; k.g = g; k.y = y; kart.style.gridColumn = "span " + g; kart.style.gridRow = "span " + y; return true; };
        boyut.onpointerdown = e => {
            e.preventDefault(); boyut.setPointerCapture(e.pointerId);
            const kutu = kart.getBoundingClientRect(), bas_ = { x: e.clientX, y: e.clientY }, sutunG = kutu.width / k.g, satirY = kutu.height / k.y;
            let degisti = false;
            boyut.onpointermove = m => { if (uygula(Math.round((kutu.width + m.clientX - bas_.x) / sutunG), Math.round((kutu.height + m.clientY - bas_.y) / satirY))) degisti = true; };
            boyut.onpointerup = () => { boyut.onpointermove = null; boyut.onpointerup = null; if (degisti) gpKaydet(); };
        };
        boyut.onkeydown = e => { const d = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1] }[e.key]; if (d && uygula(k.g + d[0], k.y + d[1])) { e.preventDefault(); gpKaydet(); } };
        kart.appendChild(boyut);
        izgara.appendChild(kart);
    });
    if (GP.paletAcik) calisma.append(palet, izgara);
    else {
        calisma.classList.add("kapali");
        const ac = elYap("button", "gp-palet-ac");
        ac.type = "button"; ac.title = "Analizler panelini aç: grafik, tablo, süzme ve metin ekleyin";
        ac.append(elYap("span", "kts-onz-pano-arti", "+"), elYap("span", "kts-onz-pano-ad", "Analiz Ekle"));
        ac.onclick = () => { GP.paletAcik = true; gpCiz(); };
        const sutun = elYap("div", "gp-kapali-sutun"); sutun.append(ac, izgara);
        calisma.appendChild(sutun);
    }
    kok.appendChild(calisma);
}

/* ================================================================================================================
   DOSYA UYUMU: webapp dört dosyadır ve Dataiku'da AYRI sekmelere elle yapıştırılır (HTML, CSS, JS, Python). Biri
   güncellenip öteki unutulursa sayfa SESSİZCE bozuk görünür (ör. yeni JS + eski CSS: yeni bölümlerin biçimi hiç
   yüklenmez). style.css ve index.html sonlarında içeriklerinin özetini taşır (araclar/surum_yaz.py yazar); burada
   beklenen özetlerle karşılaştırılır. Uymuyorsa sayfanın üstünde KIRMIZI uyarı çıkar: hangi sekmenin eski olduğunu ve
   ne yapılacağını söyler. Uyarı biçimini kendi taşır (eski olan CSS olabilir).
   ================================================================================================================ */
const AMP_DOSYA_SURUM = { stil: "s74beb50d80", html: "h23070fa308" };
function ampDosyaUyumuDenetle() {
    const eski = document.getElementById("amp-dosya-uyari");
    if (eski) eski.remove();
    const stil = getComputedStyle(document.documentElement).getPropertyValue("--amp-stil-surum").trim();
    const im = document.getElementById("amp-html-surum"), html = im ? String(im.getAttribute("data-surum") || "") : "";
    const sorun = [];
    if (stil !== AMP_DOSYA_SURUM.stil) sorun.push("CSS sekmesi (style.css)");
    if (html !== AMP_DOSYA_SURUM.html) sorun.push("HTML sekmesi (index.html)");
    if (!sorun.length) return true;
    const u = document.createElement("div");
    u.id = "amp-dosya-uyari";
    u.setAttribute("role", "alert");
    u.style.cssText = "position:fixed;top:0;left:0;right:0;z-index:2147483647;display:flex;align-items:center;gap:12px;padding:10px 16px;"
        + "background:#B00020;color:#FFFFFF;font:600 14px/1.45 system-ui,-apple-system,Segoe UI,Arial,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.35)";
    const m = document.createElement("span");
    m.style.cssText = "flex:1;min-width:0";
    m.textContent = "Webapp dosyaları birbirine uymuyor: " + sorun.join(" ve ") + " eski ya da eksik yapıştırılmış. Sayfa bu yüzden bozuk görünür. "
        + "Güncel dosyayı o sekmeye yapıştırıp kaydedin, sonra sayfayı yenileyin.";
    const k = document.createElement("button");
    k.type = "button"; k.textContent = "Kapat";
    k.style.cssText = "flex:none;padding:4px 12px;border:1px solid #FFFFFF;border-radius:6px;background:transparent;color:#FFFFFF;font:inherit;cursor:pointer";
    k.onclick = () => u.remove();
    u.append(m, k);
    document.body.appendChild(u);
    return false;
}
if (document.readyState === "complete") setTimeout(ampDosyaUyumuDenetle, 0);
else window.addEventListener("load", () => setTimeout(ampDosyaUyumuDenetle, 0));



/* ================================ NOTLAR ================================
   Kullanıcının kendi notları (fe_agent/notlar.py; uç: /not_islem). Notlar KULLANICIYA ÖZELDİR ve çalışmadan bağımsızdır.
   DÜZEN  : solda not listesi (arama, «Yeni Not»); sağda açık not (ad, araç çubuğu, BİÇİMLİ içerik: aşağıda «BİÇİMLİ İÇERİK»).
   KAYIT  : yazdıkça KENDİLİĞİNDEN kaydedilir (son tuştan 0,9 saniye sonra; sayfadan / nottan çıkarken hemen). Durum çipi
            «Kaydedildi · saat / Kaydediliyor / Kaydedilemedi» der. Aynı anda tek kayıt isteği gider; o sürerken yazılan sonra gider.
            «Kaydet» düğmesi (ve Ctrl+S) beklemeden kaydeder; değişiklik yoksa da sunucuya sorar ve son kaydın saatini yazar
            (kullanıcı yazdığının kaydedildiğinden emin olsun).
   DİL MODELİ: «Özetle», «Toparla», «Maddelere Ayır» ya da kullanıcının kendi isteği. Notta SEÇİLİ bölüm varsa yalnız o,
            yoksa notun tamamı gider. Sonuç ÖNERİDİR: nota kendiliğinden yazılmaz; kullanıcı «Notun Sonuna Ekle» ya da
            «... Yerine Koy» der (araç çubuğundaki «Geri al» ile dönülür) ya da vazgeçer. Cevapta notta olmayan sayı varsa sunucu
            listeler; öneride sarı «Denetleyin» notu çıkar (dil modeli sayı üretmez).
   KAYIP KORUMASI:
            SİLİNENLER: silinen not yok edilmez; üstte «silindi · Geri Getir» şeridi çıkar, sol alttaki «Silinenler»den de
            geri getirilir ya da kalıcı silinir (iki adımlı). SÜRÜMLER: sunucu notun önceki hallerini saklar (belirli
            aralıkla ve metnin büyük kısmı silinince); «Sürümler» listesinden biri gösterilir ve o sürüme dönülür. */
const NT = { notlar: [], acik: null, yuklendi: false, hata: "", ara: "", kayit: "tamam", kayitHata: "", zamanlayici: null, suruyor: null, sonra: false,
             oneri: null, dm: null, dmHata: "", dmNo: 0, silOnay: false, geri: null, istekler: [],
             silinenler: [], copAcik: false, kaliciOnay: null, sonSilinen: null, surumAcik: false, surum: null,
             soru: "", sor: null, sorNo: 0, yanit: null, sorHata: "", disariAcik: false, disariIs: false,
             bul: { acik: false, aranan: "", yeni: "", harf: false, esler: [], no: -1, zaman: null }, tahtaOn: {}, tahtaForm: "",
             araSonuc: null, araZaman: null, araNo: 0, etiketSuz: [], sablonlar: [], sablonAcik: false, bagSuz: null, bekleyenAc: null,
             kayitliHtml: "", gecmis: [], gecmisNo: 0, gecmisZ: null, gecmisSon: 0, sonSecim: null, imlec: null, seciliGorsel: null,
             baglanti: false, bagAralik: null, bagHata: "", gorselIs: 0, aracHata: "", palet: "", kayitliDuzen: "",
             klasorler: [], kapsam: "benim", ortak: null, ortakAcik: null, klasorForm: null, klasorSil: null, klasorAcik: null, tasiAcik: false, sayfaForm: null, tb: { ayrac: "", baslik: true }, stilForm: { acik: false, stil: "normal" },
             sinir: { ad: 80, metin: 200000, talimat: 1000, dm_metin: 24000, not: 500 } };
function ntIstek(islem, ek) {
    const govde = JSON.stringify(Object.assign({ islem: islem }, ek || {}));
    return fetch(getWebAppBackendUrl("not_islem"), { method: "POST", headers: { "Content-Type": "application/json" }, body: govde, keepalive: islem === "kaydet" && govde.length < 30000 })
        .then(r => r.json()).then(j => {
            j = j || {};
            if (j.notlar) NT.notlar = j.notlar;
            if (j.silinenler) NT.silinenler = j.silinenler;
            if (j.sinir) NT.sinir = j.sinir;
            if (j.istekler) NT.istekler = j.istekler;
            if (j.sablonlar) NT.sablonlar = j.sablonlar;
            if (j.klasorler) NT.klasorler = j.klasorler;
            if (j.ortak) NT.ortak = j.ortak;
            if (!j.tamam && !j.hata) j.hata = "Sunucu cevap vermedi.";
            else if (j.hata === true) j.hata = j.cevap || "İşlem tamamlanamadı.";
            return j;
        }).catch(() => ({ tamam: false, hata: "Sunucuya ulaşılamadı; yeniden deneyin." }));
}
const ntEl = sinif => document.querySelector("#not-kok " + sinif);
/* YÜZEN BİLDİRİM: hata ve kısa bilgi mesajları sayfada YER KAPLAMAZ (içeriğin üstüne biner): çıkınca / kalkınca sayfa
   AŞAĞI YUKARI KAYMAZ. Bilgi kendiliğinden kalkar; hata, kapatma düğmesine basılana ya da sonraki başarılı işleme kadar durur. */
function yzBildirim(h, metin, bilgi, kapat) {
    if (!h) return;
    h.textContent = ""; h.hidden = !metin; h.classList.toggle("yz-bilgi", !!bilgi);
    if (!metin) return;
    if (!bilgi) h.appendChild(elYap("b", "", "İşlem yapılamadı"));
    h.appendChild(elYap("span", "", metin));
    if (!bilgi && kapat) { const b = elYap("button", "yz-kapat"); b.type = "button"; b.title = "Mesajı kapat"; b.setAttribute("aria-label", "Mesajı kapat"); b.onclick = kapat; h.appendChild(b); }
}
function notlarAc() {
    NT.tahtaOn = {};                                      /* (gömülü tahtaların resmi her gelişte yeniden üretilir: tahta bu arada değişmiş olabilir) */
    const acikEl = ntMetinEl();
    if (acikEl) acikEl.querySelectorAll("img[data-tahta]").forEach(ntTahtaResmi);
    if (!NT.yuklendi) ntCiz();
    ntIstek("liste").then(j => {
        const ilk = !NT.yuklendi, hedef = NT.bekleyenAc, hataKoru = NT.hataKoru;
        if (j.tamam && NT.ortak == null) ntIstek("ortak").then(() => { if (Array.isArray(NT.ortak)) ntListeCiz(); });      /* (ortak alandaki yenilikler: sekmede sayısı yazar) */
        NT.yuklendi = true;
        NT.bekleyenAc = null; NT.hataKoru = false;
        NT.hata = j.tamam ? hataKoru ? NT.hata : "" : j.hata;       /* (adım notu oluşturulamadıysa nedeni sayfa açılınca da görünür) */
        /* (bir adımın «Not» düğmesinden gelindiyse o not açılır; ilk açılıştaki «ilk notu aç» onun önüne geçmez) */
        if (hedef && j.tamam && NT.notlar.some(n => n.id === hedef)) { if (NT.acik && NT.acik.id === hedef) ntCiz(); else ntAc(hedef); }
        else if (hataKoru) ntCiz();
        else if (ilk && j.tamam && NT.notlar.length) ntAc(NT.notlar[0].id);
        else if (ilk) ntCiz();
        else ntListeCiz();
    });
}
/* ADIM GÜNLÜĞÜ: Model Platformu'nda bir adım onaylanınca sunucu, çalışmanın «Günlük» notunun SONUNA o adımı ekler
   (fe_agent/notlar.py: adimlari_gunluge_yaz). O not burada AÇIK duruyorsa bellekteki hali eskimiştir; eski hal
   kendiliğinden kaydedilip yeni girdiyi EZMESİN diye:
   - Notlar sayfası GÖRÜNÜYORSA (uzun süren bir adım biterken kullanıcı günlüğe bakıyor / yazıyor olabilir): aynı girdi
     açık yazının sonuna da eklenir; yazılanlar ve imleç yerinde kalır, sıradaki kayıt girdiyi de taşır.
   - Görünmüyorsa: not bırakılır ve Notlar'a dönülünce sunucudan yeniden açılır (Notlar'dan çıkarken bekleyen değişiklik
     zaten kaydedilmiştir: sayfaAc → ntBirak). */
function ntGunlukDegisti(id, ek) {
    if (!NT.acik || NT.acik.id !== id) return;
    const el = ntMetinEl();
    if (acikSayfa() === "notlar" && el && el.ntAcik === NT.acik && ek) {
        ntGecmisIsle();
        el.insertAdjacentHTML("beforeend", ntTemizHtml(ek));
        ntIcerikDegisti(true); ntGecmisIsle();
        return;
    }
    clearTimeout(NT.zamanlayici); NT.zamanlayici = null;
    NT.acik = null; NT.kayit = "tamam"; NT.bekleyenAc = id;
    if (NT.yuklendi) ntCiz();
}
function ntAc(id) {
    return ntBirak().then(() => ntIstek("ac", { id: id })).then(j => {
        NT.ortakAcik = null; NT.tasiAcik = false; NT.sayfaForm = null;
        if (j.tamam && j.acik) { NT.acik = j.acik; NT.hata = ""; if (NT.kapsam === "ortak") NT.kapsam = "benim"; }
        else { NT.hata = j.hata; if (NT.acik && NT.acik.id === id) NT.acik = null; }
        NT.oneri = null; NT.dm = null; NT.dmHata = ""; NT.geri = null; NT.silOnay = false; NT.kayit = "tamam"; NT.kayitHata = ""; NT.surumAcik = false; NT.surum = null;
        ntCiz();
    });
}
/* ==== KLASÖRLER, ORTAK ALAN, SAYFA BAĞLANTILARI ====
   KLASÖR: notlar klasörlere ayrılır (sunucu: klasor_ekle / klasor_adlandir / klasor_sil / tasi); sol panel klasör ağacıdır,
   klasör silinince notları silinmez. ALT SAYFA: bir notun altında açılan not (listede altında, girintili). ORTAK ALAN:
   «Ortak Notlar»da başkalarının notları salt okunur görülür; «Kopyasını Al» kendi notlarına kopyalar. «Yalnız Ben» notu
   ortak alandan çıkarır, «Şablon» herkesin şablon menüsüne koyar. SAYFA ÇİPİ: yazının içinde başka bir nota giden,
   tek tıkla açılan bağlantı (a[data-sayfa]); yazısı hedef notun güncel adıdır. ---- */
/* (klasör yardımcıları Notlar ve Tasarım Tahtası için ortaktır: B = bağlam { d: durum, ciz, istek, anahtar, surukle }) */
const NT_KLASOR = { d: NT, ciz: () => ntListeCiz(), istek: (i, e) => ntKlasorIstek(i, e), anahtar: "amp_not_klasor_kapali", surukle: "text/amp-not" };
function ntKapaliOku(B) { try { return new Set(JSON.parse(localStorage.getItem((B || NT_KLASOR).anahtar) || "[]")); } catch (e) { return new Set(); } }
function ntKapaliDegis(id, B) { B = B || NT_KLASOR; const k = ntKapaliOku(B); if (k.has(id)) k.delete(id); else k.add(id); try { localStorage.setItem(B.anahtar, JSON.stringify([...k])); } catch (e) { /* saklanamadı */ } B.ciz(); }
function ntKlasorIstek(islem, ek) {
    return ntIstek(islem, ek).then(j => {
        NT.hata = j.tamam ? "" : j.hata;
        if (j.tamam) { NT.klasorForm = null; NT.klasorSil = null; NT.klasorAcik = null; }
        if (NT.hata) ntCiz(); else { ntListeCiz(); ntYolCiz(); ntGeriBagCiz(); }
        return j;
    });
}
function ntYeniNot(ek) {
    NT.sablonAcik = false;
    const govde = typeof ek === "string" ? (ek ? { sablon: ek } : { ad: "" }) : Object.assign({ ad: "" }, ek || {});
    return ntBirak().then(() => ntIstek("olustur", govde)).then(j => {
        if (j.tamam && j.acik) { NT.acik = j.acik; NT.ortakAcik = null; NT.kapsam = "benim"; NT.hata = ""; NT.ara = ""; NT.araSonuc = null; NT.etiketSuz = []; NT.oneri = null; NT.dm = null; NT.dmHata = ""; NT.geri = null; NT.silOnay = false; NT.kayit = "tamam"; NT.tasiAcik = false; }
        else NT.hata = j.hata;
        ntCiz();
        const ae = ntEl(".nt-ad");
        if (j.tamam && ae) { ae.focus(); ae.select(); }
        return j;
    });
}
function ntOrtakYukle() { return ntIstek("ortak").then(j => { if (!j.tamam) { NT.hata = j.hata; NT.ortak = NT.ortak || []; } return j; }); }
function ntKapsamSec(k) {
    if (NT.kapsam === k) return;
    NT.kapsam = k; NT.copAcik = false; NT.isAcik = false;
    if (k === "benim") { if (NT.ortakAcik) { NT.ortakAcik = null; ntCiz(); } else ntListeCiz(); return; }
    ntListeCiz();
    ntOrtakYukle().then(() => { if (NT.hata) ntCiz(); else ntListeCiz(); });
}
function ntOrtakAc(sahip, id) {
    return ntBirak().then(() => ntIstek("ortak_ac", { sahip: sahip, id: id })).then(j => {
        if (j.tamam && j.ortak_acik) { NT.ortakAcik = j.ortak_acik; NT.hata = ""; NT.kapsam = "ortak"; if (NT.ortak === null) ntOrtakYukle().then(ntListeCiz); }
        else NT.hata = j.hata;
        ntCiz();
    });
}
function ntKopyaAl(oa) { return ntYeniNot({ kopya: { sahip: oa.sahip, id: oa.id }, ad: "" }); }
function ntIsaret(ek) {
    const a = NT.acik;
    if (!a) return Promise.resolve();
    return ntIstek("isaret", Object.assign({ id: a.id }, ek)).then(j => { NT.hata = j.tamam ? "" : j.hata; if (NT.hata) ntCiz(); else { ntListeCiz(); ntYolCiz(); } });
}
/* YOL ÇUBUĞU (notun üstünde): Klasör › Üst sayfa › Bu not; sağda «Yalnız Ben» ve «Şablon». Klasöre basınca klasör çipleri
   açılır: seçilen klasöre not hemen taşınır. */
function ntYolCiz() {
    const kap = ntEl(".nt-yol"), a = NT.acik;
    if (!kap || !a) return;
    kap.textContent = "";
    const satir = NT.notlar.find(n => n.id === a.id) || {}, kl = NT.klasorler.find(k => k.id === satir.klasor), ust = satir.ust ? NT.notlar.find(n => n.id === satir.ust) : null;
    const ayrac = () => elYap("span", "nt-yol-ayrac", "›");
    const kd = gpDugme(kl ? kl.ad : "Klasörsüz", "nt-yol-klasor", () => { NT.tasiAcik = !NT.tasiAcik; ntYolCiz(); }, "Notun klasörü; başka klasöre taşımak için basın");
    kd.setAttribute("aria-expanded", NT.tasiAcik ? "true" : "false");
    kap.appendChild(kd);
    if (ust) kap.append(ayrac(), gpDugme(ust.ad, "nt-yol-ust", () => ntAc(ust.id), "Üst sayfayı aç: «" + ust.ad + "»"), gpDugme("Ayır", "nt-yol-ayir", () => ntKlasorIstek("tasi", { id: a.id, ust: "" }), "Notu üst sayfasından ayır (not silinmez)"));
    kap.append(ayrac(), elYap("b", "nt-yol-bu", (ntEl(".nt-ad") || {}).value || a.ad), elYap("span", "nt-yol-bosluk", ""));
    const cip = (ad, sinif, acik, ipucu, tikla) => { const c = elYap("button", "gl-cip gl-cip-tik " + sinif + (acik ? " secili" : ""), ad); c.type = "button"; c.title = ipucu; c.setAttribute("aria-pressed", acik ? "true" : "false"); c.onclick = tikla; return c; };
    /* (notun DURUM çipleri yan yana: Sabit, Yalnız Ben, Şablon; başlıkta yalnız işlemler kalır) */
    kap.append(cip("Sabit", "nt-sabit", !!a.sabit, a.sabit ? "Not listenin başında sabit; basınca sabitleme kalkar" : "Notu listenin başına sabitle", () => ntOzellik({ sabit: !a.sabit })),
        cip("Yalnız Ben", "nt-ozel", !!satir.ozel, satir.ozel ? "Bu notu yalnız siz görüyorsunuz; basınca ortak alanda herkes görür (salt okunur)" : "Bu notu ortak alanda herkes görebilir (salt okunur); basınca yalnız siz görürsünüz", () => ntIsaret({ ozel: !satir.ozel })),
        cip("Şablon", "nt-sablon-isaret", !!satir.sablon, satir.sablon ? "Bu not şablon menüsünde çıkıyor; basınca şablonluktan çıkar" : "Notu şablon yap: «Şablon» menüsünde herkese çıkar, seçen kendi kopyasını alır", () => ntIsaret({ sablon: !satir.sablon })));
    if (NT.tasiAcik) {
        const st = elYap("div", "nt-tasi-satir"); st.setAttribute("role", "group"); st.setAttribute("aria-label", "Notun taşınacağı klasör");
        [{ id: "", ad: "Klasörsüz" }].concat(NT.klasorler).forEach(k => { const c = cip(k.ad, "nt-tasi-sec", (satir.klasor || "") === k.id || (!k.id && !kl), "Notu «" + k.ad + "» " + (k.id ? "klasörüne taşı" : "olarak bırak (klasörden çıkar)"), () => { NT.tasiAcik = false; ntKlasorIstek("tasi", { id: a.id, klasor: k.id }); }); c.dataset.klasor = k.id; st.appendChild(c); });
        kap.appendChild(st);
    }
}
/* «ALT SAYFALAR» ve «BU NOTA BAĞLANANLAR»: listeden çıkar (not dosyaları okunmaz); basınca o not açılır. */
function ntGeriBagCiz() {
    const kap = ntEl(".nt-geri-bag"), a = NT.acik;
    if (!kap) return;
    kap.textContent = "";
    const alt = a ? NT.notlar.filter(n => n.ust === a.id) : [], gelen = a ? NT.notlar.filter(n => n.id !== a.id && (n.baglar || []).indexOf(a.id) !== -1 && n.ust !== a.id) : [];
    kap.hidden = !alt.length && !gelen.length;
    const grup = (ad, liste, sinif) => { if (!liste.length) return; kap.appendChild(elYap("b", "nt-geri-ad", ad));
        liste.slice(0, 8).forEach(n => { const b = gpDugme(n.ad, "nt-geri-oge " + sinif, () => ntAc(n.id), "«" + n.ad + "» notunu aç"); b.dataset.id = n.id; kap.appendChild(b); });
        if (liste.length > 8) kap.appendChild(elYap("span", "kts-cip gri nt-geri-cok", "+" + ftBinlik(liste.length - 8))); };
    grup("Alt sayfalar", alt, "nt-geri-alt"); grup("Bu nota bağlananlar", gelen, "nt-geri-gelen");
}
/* Sayfa çiplerinin yazısı hedef notun GÜNCEL adıdır; hedef yoksa (silinmiş) çip soluk ve üstü çizili görünür. */
function ntCipleriGuncelle(kok) {
    if (!kok) return;
    kok.querySelectorAll("a[data-sayfa]").forEach(a => {
        const m = NT_IC_BAG.exec(a.getAttribute("href") || ""), id = m ? m[2] : "", n = NT.notlar.find(x => x.id === id) || (NT.ortak || []).find(x => x.id === id);
        if (n && a.textContent !== n.ad) a.textContent = n.ad;
        a.classList.toggle("nt-sayfa-yok", !n && !NT.ortakAcik);
        a.title = n ? "«" + n.ad + "» notunu aç" : NT.ortakAcik ? "Notu aç" : "Bu not bulunamadı; silinmiş olabilir";
    });
}
function ntCipEkle(id, ad) {
    const el = ntMetinEl();
    if (!el || !NT.acik || NT.ortakAcik) return;
    el.focus({ preventScroll: true });
    const s = window.getSelection(), eski = NT.sonSecim && el.contains(NT.sonSecim.commonAncestorContainer) ? NT.sonSecim : null;
    if (eski) { s.removeAllRanges(); s.addRange(eski); }
    else if (!s.rangeCount || !el.contains(s.anchorNode)) { const r0 = document.createRange(); r0.selectNodeContents(el.lastElementChild || el); r0.collapse(false); s.removeAllRanges(); s.addRange(r0); }
    ntGecmisIsle();
    const a = document.createElement("a"), bos = document.createTextNode("\u00a0"), r = s.getRangeAt(0);
    a.setAttribute("href", "amp:not/" + id); a.setAttribute("data-sayfa", "1"); a.setAttribute("target", "_blank"); a.setAttribute("rel", "noopener noreferrer"); a.textContent = ad;
    r.deleteContents(); r.insertNode(bos); r.insertNode(a);
    r.setStartAfter(bos); r.collapse(true); s.removeAllRanges(); s.addRange(r);
    ntCipleriGuncelle(el);
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* «ALT SAYFA»: bu notun altında yeni not açılır (aynı klasörde), bağlantısı imlecin olduğu yere çip olarak konur, bu not
   kaydedilir ve yeni not açılır. */
function ntAltSayfa() {
    const a = NT.acik;
    if (!a || NT.ortakAcik || NT.altSayfaIs) return;
    NT.altSayfaIs = true;
    const satir = NT.notlar.find(n => n.id === a.id) || {};
    ntIstek("olustur", { ad: "", ust: a.id, klasor: satir.klasor || "" }).then(j => {
        NT.altSayfaIs = false;
        if (!(j.tamam && j.acik)) { NT.hata = j.hata; ntCiz(); return; }
        ntCipEkle(j.acik.id, j.acik.ad);
        return ntKaydet(true).then(() => { NT.acik = j.acik; NT.hata = ""; NT.kayit = "tamam"; NT.oneri = null; NT.dm = null; NT.geri = null; NT.silOnay = false; NT.surumAcik = false; NT.surum = null;
            ntCiz(); const ae = ntEl(".nt-ad"); if (ae) { ae.focus(); ae.select(); } });
    });
}
/* «SAYFA BAĞLANTISI»: notlar çip olarak listelenir (adıyla süzülür); basınca imlecin olduğu yere sayfa çipi konur. */
function ntSayfaFormAc() { NT.sayfaForm = NT.sayfaForm ? null : { ara: "" }; ntSayfaFormCiz(); }
function ntSayfaFormCiz() {
    const kap = ntEl(".nt-sayfa-form"), dg = ntEl(".nt-ab-sayfabag"), f = NT.sayfaForm;
    if (dg) dg.setAttribute("aria-expanded", f ? "true" : "false");
    if (!kap) return;
    kap.hidden = !f;
    if (!f) { kap.textContent = ""; return; }
    let ara = kap.querySelector(".nt-sayfa-ara"), liste = kap.querySelector(".nt-sayfa-liste");
    if (!ara) {
        kap.textContent = "";
        ara = document.createElement("input"); ara.type = "search"; ara.className = "nt-sayfa-ara"; ara.placeholder = "Not adı"; ara.setAttribute("aria-label", "Bağlanacak notu adıyla ara"); ara.value = f.ara;
        ara.oninput = () => { f.ara = ara.value; ntSayfaFormCiz(); };
        ara.onkeydown = e => { e.stopPropagation(); if (e.key === "Escape") { e.preventDefault(); NT.sayfaForm = null; ntSayfaFormCiz(); } };
        liste = elYap("div", "nt-sayfa-liste"); liste.setAttribute("role", "group"); liste.setAttribute("aria-label", "Bağlanacak not");
        kap.append(elYap("b", "nt-arac-ad", "Sayfa Bağlantısı"), ara, liste, gpDugme("Kapat", "nt-sayfa-kapat", () => { NT.sayfaForm = null; ntSayfaFormCiz(); }));
    }
    liste.textContent = "";
    const q = f.ara.trim().toLocaleLowerCase("tr-TR"), uygun = NT.notlar.filter(n => (!NT.acik || n.id !== NT.acik.id) && (!q || n.ad.toLocaleLowerCase("tr-TR").indexOf(q) !== -1));
    if (!uygun.length) { liste.appendChild(elYap("span", "nt-liste-bos", NT.notlar.length > 1 ? "Bu adda not yok" : "Bağlanacak başka not yok")); return; }
    uygun.slice(0, 24).forEach(n => { const c = elYap("button", "gl-cip gl-cip-tik nt-sayfa-sec", n.ad); c.type = "button"; c.dataset.id = n.id; c.title = "«" + n.ad + "» notuna giden sayfa bağlantısı ekle";
        c.addEventListener("mousedown", e => e.preventDefault()); c.onclick = () => { NT.sayfaForm = null; ntSayfaFormCiz(); ntCipEkle(n.id, n.ad); }; liste.appendChild(c); });
    if (uygun.length > 24) liste.appendChild(elYap("span", "kts-cip gri", "+" + ftBinlik(uygun.length - 24)));
}
/* Listedeki kısa tarih: bugünse saat, bu yılsa gün ve ay, değilse gün.ay.yıl (tam tarih ipucunda). */
function ntKisaTarih(z) {
    const t = new Date((Number(z) || 0) * 1000), s_ = new Date();
    if (!Number(z) || isNaN(t.getTime())) return "";
    const iki = v => String(v).padStart(2, "0");
    if (t.toDateString() === s_.toDateString()) return iki(t.getHours()) + ":" + iki(t.getMinutes());
    return iki(t.getDate()) + "." + iki(t.getMonth() + 1) + (t.getFullYear() === s_.getFullYear() ? "" : "." + t.getFullYear());
}
/* Listede bir not satırı (kendi notum ya da ortak not). duzey: alt sayfa girintisi. */
function ntOgeYap(n, p_, duzey, ortak) {
    const acikMi = ortak ? !!NT.ortakAcik && NT.ortakAcik.id === n.id : !NT.ortakAcik && !!NT.acik && NT.acik.id === n.id;
    const b = elYap("button", "nt-oge" + (acikMi ? " secili" : "") + (n.sabit ? " nt-oge-sabitli" : "") + (ortak ? " nt-ortak-oge" : ""), "");
    b.type = "button"; b.dataset.id = n.id;
    if (duzey) { b.dataset.duzey = String(duzey); b.style.paddingLeft = "calc(var(--b-3) + " + (duzey * 16) + "px)"; }
    b.setAttribute("aria-current", acikMi ? "true" : "false");
    const adSatir = elYap("span", "nt-oge-ust"), on = elYap("span", "nt-oge-on", ""), rozet = elYap("span", "nt-oge-rozet");
    adSatir.appendChild(elYap("b", "nt-oge-ad", n.ad));
    /* işaretler (Sabit, Yalnız Ben, Şablon) adın YANINDA değil, ön izlemenin altındaki satırda: ad kırpılmaz */
    if (n.sabit) rozet.appendChild(elYap("span", "kts-cip gri nt-oge-sabit", "Sabit"));
    if (n.ozel) rozet.appendChild(elYap("span", "kts-cip gri nt-oge-ozel", "Yalnız Ben"));
    if (n.sablon) rozet.appendChild(elYap("span", "kts-cip mavi nt-oge-sablon", "Şablon"));
    if (ortak && ortakYeniMi("not", n)) { const yc = elYap("span", "kts-cip sari nt-oge-yeni", "Yeni"); yc.title = "Ortak alana son bakışınızdan beri eklendi ya da değişti"; rozet.appendChild(yc); }
    if (n.yorum) rozet.appendChild(yrmCip("not", n, ortak ? n.sahip : ""));
    /* (tam metin aramasında: eşleşmenin çevresi, eşleşen sözcük işaretli) */
    if (p_ && p_.bas >= 0 && p_.uz > 0) on.append(document.createTextNode(p_.parca.slice(0, p_.bas)), elYap("mark", "nt-ara-vurgu", p_.parca.slice(p_.bas, p_.bas + p_.uz)), document.createTextNode(p_.parca.slice(p_.bas + p_.uz)));
    else on.textContent = (p_ && p_.parca) || n.onizleme || "Boş not";
    b.append(adSatir, on);
    if (n.bag) b.appendChild(elYap("span", "kts-cip mavi nt-oge-bag", calismaAdiYaz(n.bag.calisma) + " · " + n.bag.adim_ad));
    if ((n.etiketler || []).length) { n.etiketler.slice(0, 3).forEach(e => rozet.appendChild(elYap("span", "nt-etiket", e))); if (n.etiketler.length > 3) rozet.appendChild(elYap("span", "nt-etiket nt-etiket-cok", "+" + ftBinlik(n.etiketler.length - 3))); rozet.classList.add("nt-oge-etiketler"); }
    if (rozet.firstChild) b.appendChild(rozet);
    const tarih = elYap("span", "nt-oge-tarih", ntKisaTarih(n.zaman)); tarih.title = gpTarih(n.zaman);
    b.appendChild(tarih);
    if (ortak) b.onclick = () => { if (!acikMi) ntOrtakAc(n.sahip, n.id); };
    else {
        b.onclick = () => { if (!acikMi) ntAc(n.id); };
        b.draggable = true;                               /* (klasöre sürüklenir) */
        b.addEventListener("dragstart", e => { try { e.dataTransfer.setData("text/amp-not", n.id); e.dataTransfer.effectAllowed = "move"; } catch (x) { /* sürüklenemedi */ } });
    }
    return b;
}
/* Klasör / sahip başlığı: basınca açılır kapanır. Klasörde «Düzenle»: bu klasöre not, yeniden adlandır, sil. */
function ntKlasorBasi(k, adet, tur, B) {
    B = B || NT_KLASOR;
    const d = B.d, kapali = ntKapaliOku(B).has(tur + ":" + k.id), kok = elYap("div", "nt-klasor nt-klasor-" + tur + (kapali ? " kapali" : ""));
    kok.dataset.klasor = k.id;
    const ac = elYap("button", "nt-klasor-ac", ""); ac.type = "button"; ac.setAttribute("aria-expanded", kapali ? "false" : "true"); ac.title = kapali ? "Aç" : "Kapat";
    ac.append(elYap("span", "nt-klasor-ok", ""), elYap("b", "nt-klasor-ad", k.ad), elYap("span", "kts-cip gri nt-klasor-say", ftBinlik(adet)));
    ac.onclick = () => ntKapaliDegis(tur + ":" + k.id, B);
    kok.appendChild(ac);
    if (tur === "klasor" && k.id) { const dz = gpDugme("Düzenle", "nt-klasor-duzenle", () => { d.klasorAcik = d.klasorAcik === k.id ? null : k.id; d.klasorForm = null; d.klasorSil = null; B.ciz(); }, "«" + k.ad + "» klasörü: ekle, yeniden adlandır, sil"); dz.setAttribute("aria-expanded", d.klasorAcik === k.id ? "true" : "false"); kok.appendChild(dz); }
    if (tur !== "sahip") {                                /* (not bu başlığa bırakılınca o klasöre taşınır) */
        kok.addEventListener("dragover", e => { e.preventDefault(); kok.classList.add("birak"); });
        kok.addEventListener("dragleave", () => kok.classList.remove("birak"));
        kok.addEventListener("drop", e => { e.preventDefault(); kok.classList.remove("birak"); let id = ""; try { id = e.dataTransfer.getData(B.surukle); } catch (x) { id = ""; } if (id) B.istek("tasi", { id: id, klasor: k.id }); });
    }
    return { kok: kok, kapali: kapali };
}
function ntKlasorFormu(tur, k, B) {
    B = B || NT_KLASOR;
    const d = B.d, f = elYap("div", "nt-klasor-form"), g = document.createElement("input");
    g.type = "text"; g.className = "nt-klasor-giris"; g.maxLength = 40; g.placeholder = "Klasör adı"; g.setAttribute("aria-label", tur === "yeni" ? "Yeni klasörün adı" : "Klasörün yeni adı"); g.value = (d.klasorForm && d.klasorForm.deger) || "";
    const tamam = () => { const ad = g.value.replace(/\s+/g, " ").trim(); if (!ad) { g.focus(); return; } B.istek(tur === "yeni" ? "klasor_ekle" : "klasor_adlandir", tur === "yeni" ? { ad: ad } : { klasor: k.id, ad: ad }); };
    g.oninput = () => { if (d.klasorForm) d.klasorForm.deger = g.value; };
    g.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); tamam(); } else if (e.key === "Escape") { e.preventDefault(); d.klasorForm = null; B.ciz(); } };
    f.append(g, gpDugme(tur === "yeni" ? "Ekle" : "Kaydet", "nt-klasor-tamam gp-ana-btn", tamam), gpDugme("Vazgeç", "nt-klasor-vazgec", () => { d.klasorForm = null; B.ciz(); }));
    setTimeout(() => { if (g.isConnected && document.activeElement !== g) { g.focus(); g.select(); } }, 0);
    return f;
}
/* ---- silinenler ve sürümler ---- */
/* Tam metin araması: yazmayı bıraktıktan kısa süre sonra sunucuya sorulur; cevap geldiğinde kutudaki yazı hâlâ aynıysa gösterilir. */
function ntAraIste() {
    clearTimeout(NT.araZaman);
    NT.araZaman = null;
    const sorgu = NT.ara.trim();
    if (sorgu.length < 2) { NT.araSonuc = null; return; }
    if (NT.araSonuc && NT.araSonuc.sorgu === sorgu) return;
    const no = ++NT.araNo;
    NT.araZaman = setTimeout(() => {
        ntIstek("ara", { sorgu: sorgu }).then(j => {
            if (no !== NT.araNo) return;
            NT.araZaman = null;
            NT.araSonuc = j.tamam && j.sonuc ? { sorgu: sorgu, sonuc: j.sonuc } : null;
            ntListeCiz();
        });
    }, 350);
}
/* Notun etiketleri / sabitlemesi: içerik değişmez (sürüm oluşmaz, «son değişiklik» zamanı ilerlemez). */
function ntOzellik(ek) {
    const a = NT.acik;
    if (!a) return Promise.resolve();
    return ntIstek("ozellik", Object.assign({ id: a.id }, ek)).then(j => {
        if (!NT.acik || NT.acik.id !== a.id) return;
        if (j.tamam && j.acik) { a.etiketler = j.acik.etiketler || []; a.sabit = !!j.acik.sabit; a.bag = j.acik.bag || null; NT.hata = ""; } else NT.hata = j.hata;
        if (ek.bag === false) { NT.bagSuz = null; adimNotlariYukle(); }
        NT.araSonuc = null; ntAraIste();
        if (NT.hata) { ntCiz(); return; }
        ntEtiketCiz(); ntListeCiz();
    });
}
/* Notun bağlı olduğu adıma gider: aynı çalışmadaysa akış sayfası açılır ve adımın bloğu görünür yere kaydırılır; başka
   çalışmadaysa o çalışma açılır. */
function ntAdimaGit(bag) {
    if (!bag) return;
    if (bag.calisma !== OTURUM_ID) { calismayaGec(bag.calisma); return; }
    sayfaAc("calisma");
    const adim = String(bag.adim).replace(/[^a-z0-9_]/g, "");
    /* «Kaynak Tablolar» sayfası akışın ÜSTÜNDE durur. Hedef o adımsa sayfa açılır (gizliyse geri gelir); hedef BAŞKA bir
       adımsa sayfa gizlenir ki altındaki adım görünsün (yoksa her bağlantı aynı sayfada biterdi). */
    if (adim === "ham_veri") {
        const ac = document.querySelector("#sohbet .kts-kart:not(.kilitli) .secim-onay");
        if (KAYNAK_SAYFA_ACIK) KAYNAK_SAYFA_ACIK.goster(); else if (ac) ac.click();
    } else if (KAYNAK_SAYFA_ACIK) KAYNAK_SAYFA_ACIK.gizle();
    const el = document.querySelector("#sohbet [data-adim=\"" + adim + "\"]");
    if (el) el.scrollIntoView({ block: "start" });
}
function ntEtiketCiz() {
    const kap = ntEl(".nt-etiket-satir"), a = NT.acik, sb = ntEl(".nt-sabit");
    if (sb && a) { sb.setAttribute("aria-pressed", a.sabit ? "true" : "false"); sb.classList.toggle("secili", !!a.sabit); sb.title = a.sabit ? "Not listenin başında sabit; basınca sabitleme kalkar" : "Notu listenin başına sabitle"; }
    if (!kap || !a) return;
    const odakta = document.activeElement && document.activeElement.classList.contains("nt-etiket-giris");
    kap.textContent = "";
    const etiketler = a.etiketler || [], sinir = NT.sinir.etiket || 8;
    /* ADIM BAĞI: not bir çalışmanın bir adımına bağlıysa çipi, «Adıma Git» (başka çalışmadaysa «Çalışmayı Aç») ve bağı kaldırma */
    if (a.bag) {
        const buCalisma = a.bag.calisma === OTURUM_ID, c = elYap("span", "nt-bag");
        c.append(elYap("span", "kts-cip mavi nt-bag-cip", calismaAdiYaz(a.bag.calisma) + " · " + a.bag.adim_ad),
            gpDugme(buCalisma ? "Adıma Git" : "Çalışmayı Aç", "nt-bag-git", () => ntAdimaGit(a.bag), buCalisma ? "Akışta bu adıma git" : calismaAdiYaz(a.bag.calisma) + " çalışmasını aç"),
            gpDugme("Bağı Kaldır", "nt-bag-kaldir", () => ntOzellik({ bag: false }), "Notu adımdan ayır (not silinmez)"));
        kap.appendChild(c);
    }
    etiketler.forEach(e => { const c = elYap("span", "nt-etiket nt-etiket-duz"); c.appendChild(elYap("span", "", e));
        const x = elYap("button", "nt-etiket-sil", "×"); x.type = "button"; x.title = "«" + e + "» etiketini kaldır"; x.setAttribute("aria-label", "«" + e + "» etiketini kaldır");
        x.onclick = () => ntOzellik({ etiketler: etiketler.filter(y => y !== e) });
        c.appendChild(x); kap.appendChild(c); });
    if (etiketler.length < sinir) {
        const g = document.createElement("input"), liste = document.createElement("datalist");
        g.type = "text"; g.className = "nt-etiket-giris"; g.maxLength = NT.sinir.etiket_uzun || 24; g.placeholder = "Etiket ekle"; g.setAttribute("aria-label", "Nota etiket ekle (Enter ile)"); g.setAttribute("list", "nt-etiket-liste");
        liste.id = "nt-etiket-liste";
        Array.from(new Set([].concat.apply([], NT.notlar.map(n => n.etiketler || [])))).filter(e => etiketler.indexOf(e) === -1).sort((x, y) => x.localeCompare(y, "tr")).forEach(e => { const o = document.createElement("option"); o.value = e; liste.appendChild(o); });
        const ekle = () => { const v = g.value.replace(/[,#]/g, " ").replace(/\s+/g, " ").trim(); g.value = ""; if (v) ntOzellik({ etiketler: etiketler.concat([v]) }).then(() => { const y = ntEl(".nt-etiket-giris"); if (y) y.focus(); }); };
        g.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter" || e.key === ",") { e.preventDefault(); ekle(); } else if (e.key === "Backspace" && !g.value && etiketler.length) { e.preventDefault(); ntOzellik({ etiketler: etiketler.slice(0, -1) }).then(() => { const y = ntEl(".nt-etiket-giris"); if (y) y.focus(); }); } };
        g.onchange = () => { if (liste.querySelector("option[value=\"" + g.value.replace(/["\\]/g, "") + "\"]")) ekle(); };
        kap.append(g, liste);
        if (odakta) g.focus();
    }
}
function ntGeriGetir(id) {
    return ntBirak().then(() => ntIstek("geri_getir", { id: id })).then(j => {
        if (NT.sonSilinen && NT.sonSilinen.id === id) NT.sonSilinen = null;
        NT.kaliciOnay = null;
        if (j.tamam && j.acik) { NT.acik = j.acik; NT.hata = ""; NT.copAcik = NT.copAcik && NT.silinenler.length > 0; NT.oneri = null; NT.dm = null; NT.geri = null; NT.silOnay = false; NT.kayit = "tamam"; NT.surumAcik = false; NT.surum = null; }
        else NT.hata = j.hata;
        ntCiz();
    });
}
function ntKaliciSil(id) {
    return ntIstek("kalici_sil", { id: id }).then(j => {
        NT.kaliciOnay = null;
        if (NT.sonSilinen && NT.sonSilinen.id === id) NT.sonSilinen = null;
        NT.hata = j.tamam ? "" : j.hata;
        if (!NT.silinenler.length) NT.copAcik = false;
        ntCiz();
    });
}
function ntSurumGoster(no) {
    if (!NT.acik) return;
    const id = NT.acik.id;
    ntIstek("surum", { id: id, no: no }).then(j => {
        if (!NT.acik || NT.acik.id !== id) return;
        if (j.tamam && j.surum) { NT.surum = j.surum; NT.hata = ""; } else { NT.surum = null; NT.hata = j.hata; }
        ntSurumCiz();
    });
}
function ntSurumDon(no) {
    if (!NT.acik) return;
    const id = NT.acik.id;
    ntBirak().then(() => ntIstek("surum_don", { id: id, no: no })).then(j => {
        if (j.tamam && j.acik) { NT.acik = j.acik; NT.hata = ""; NT.surum = null; NT.surumAcik = false; NT.oneri = null; NT.geri = null; NT.kayit = "tamam"; }
        else NT.hata = j.hata;
        ntCiz();
    });
}
/* «Sürümler · N» düğmesi: kayıttan sonra sayı güncellenir (not yeniden çizilmeden) */
function ntSurumDugmeYaz() {
    const b = ntEl(".nt-surum-dugme"), a = NT.acik;
    if (!b || !a) return;
    const n = (a.surumler || []).length;
    b.textContent = "Sürümler" + (n ? " · " + ftBinlik(n) : "");
    b.title = n ? "Notun önceki halleri: birini gösterip o sürüme dönebilirsiniz" : "Henüz önceki sürüm yok; not değiştikçe önceki halleri saklanır";
    b.disabled = !n;
    b.setAttribute("aria-pressed", NT.surumAcik ? "true" : "false");
}
function ntSurumCiz() {
    const kap = ntEl(".nt-surum-panel"), a = NT.acik;
    if (!kap) return;
    kap.textContent = "";
    kap.hidden = !NT.surumAcik;
    if (!NT.surumAcik || !a) return;
    const liste = elYap("div", "nt-surum-liste");
    (a.surumler || []).forEach(x => {
        const b = elYap("button", "nt-surum-oge" + (NT.surum && NT.surum.no === x.no ? " secili" : ""), "");
        b.type = "button";
        b.title = "Bu sürümün metnini göster";
        b.append(elYap("b", "", gpTarih(x.zaman)), elYap("span", "nt-surum-on", x.onizleme || "Boş"), elYap("span", "nt-surum-uz", ftBinlik(x.uzunluk) + " karakter"));
        b.onclick = () => ntSurumGoster(x.no);
        liste.appendChild(b);
    });
    kap.appendChild(liste);
    if (NT.surum) {
        const kutu = elYap("div", "nt-oneri nt-surum-kutu");
        const bas = elYap("div", "nt-oneri-bas");
        bas.append(elYap("b", "", "Önceki sürüm: " + gpTarih(NT.surum.zaman)), elYap("span", "kts-cip gri", ftBinlik(NT.surum.metin.length) + " karakter"));
        const dg = elYap("div", "nt-oneri-dugme");
        dg.append(gpDugme("Bu Sürüme Dön", "nt-surum-don gp-ana-btn", () => ntSurumDon(NT.surum.no), "Not bu sürümdeki metne döner; şimdiki metin de sürüm olarak saklanır"),
                  gpDugme("Kapat", "nt-surum-kapat", () => { NT.surum = null; ntSurumCiz(); }));
        const govde = elYap("div", "nt-oneri-metin nt-icerik nt-surum-icerik");
        govde.innerHTML = ntTemizHtml(NT.surum.icerik !== undefined && NT.surum.icerik !== null ? NT.surum.icerik : ntMetindenHtml(NT.surum.metin));
        ntGorselBagla(govde, a.id);
        kutu.append(bas, govde, dg);
        kap.appendChild(kutu);
    }
}
/* ---- kayıt ---- */
/* ---- BİÇİMLİ İÇERİK (düzenleyici) ----
   Notun metni düz yazı değil BİÇİMLİ içeriktir: yazı tipi, yazı boyu, yazı rengi, vurgu rengi, başlık, kalın / italik /
   altı çizili / üstü çizili, üst / alt simge, madde ve numaralı liste, yapılacak listesi, alıntı, kod, ayraç, hizalama
   (iki yana dahil), satır aralığı, girinti, bağlantı, tablo, görsel; notun sayfa eni (tam / orta / dar). Düzenleyici tarayıcının
   «contenteditable» alanıdır; dış kütüphane yoktur. İçerik HTML olarak kaydedilir; SUNUCU onu temizler (yalnız izinli
   etiketler: fe_agent/not_icerik.py) ve yazı halini kendisi türetir. Ekran da yapıştırılan içeriği aynı izin listesiyle
   temizler (ntTemizHtml). GERİ AL / YİNELE: düzenleyicinin kendi adım yığını (yazma duraklarında ve her komutta bir adım;
   en çok 200 adım); Ctrl+Z / Ctrl+Y. GÖRSEL: dosya seçilir, yapıştırılır ya da sürüklenir; sunucuya yüklenir, içerikte
   <img data-gorsel="kimlik"> olarak durur (kaynağı /not_gorsel ucundan gelir; yalnız notun sahibi okur). */
const NT_IZINLI = new Set("P BR H1 H2 H3 STRONG B EM I U S SUP SUB MARK SPAN CODE PRE BLOCKQUOTE UL OL LI HR A TABLE THEAD TBODY TR TH TD IMG".split(" "));
/* Biçim değerleri: [kod, ekrandaki adı]. Sunucudaki listelerle AYNI (fe_agent/not_icerik.py); kod içeriğe nitelik olarak
   yazılır (data-yt, data-boy, data-renk, data-vurgu, data-aralik), görünümü stil dosyası verir. "" = varsayılan. */
const NT_YT = [["", "Yazı tipi"], ["arial", "Arial"], ["calibri", "Calibri"], ["verdana", "Verdana"], ["tahoma", "Tahoma"], ["times", "Times New Roman"], ["georgia", "Georgia"], ["courier", "Courier New"], ["consolas", "Consolas"]];
const NT_BOY = [["", "Boy"]].concat(["10", "11", "12", "14", "16", "18", "20", "24", "28", "36", "48"].map(x => [x, x]));
const NT_RENK = [["", "Varsayılan"], ["kirmizi", "Kırmızı"], ["turuncu", "Turuncu"], ["yesil", "Yeşil"], ["mavi", "Mavi"], ["mor", "Mor"], ["gri", "Gri"]];
const NT_VURGU = [["", "Yok"], ["sari", "Sarı"], ["yesil", "Yeşil"], ["mavi", "Mavi"], ["pembe", "Pembe"], ["gri", "Gri"]];
const NT_ARALIK = [["", "Aralık"], ["1", "1,0"], ["1.15", "1,15"], ["1.5", "1,5"], ["2", "2,0"]];
/* MOD: «Not» serbest, kesintisiz yazı alanıdır (genişliği seçilir); «Word» A4 kâğıt sayfalarıdır (kayıtta duzen.en = "a4"). */
const NT_MOD = [["not", "Not", "Kesintisiz, serbest yazı alanı"], ["word", "Word", "A4 kâğıt sayfaları: kenar boşluğu, üst bilgi, alt bilgi, sayfa numarası"]];
const NT_GENISLIK = [["tam", "Tam", "Yazı alanın tamamını kullanır"], ["orta", "Orta", "Yazı ortada, orta genişlikte durur"], ["dar", "Dar", "Yazı ortada, dar bir sütunda durur"]];
const NT_ZOOM = { az: 0.5, cok: 2, adim: 0.1, anahtar: "amp_not_zoom" };
const ntKodlar = l => l.map(x => x[0]).filter(Boolean);
const NT_ESLE = { DIV: "P", STRIKE: "S", DEL: "S", H4: "H3", H5: "H3", H6: "H3" };
const NT_ATILAN = new Set("SCRIPT STYLE IFRAME OBJECT EMBED NOSCRIPT TEMPLATE SVG MATH HEAD TITLE META LINK FORM SELECT TEXTAREA BUTTON CANVAS AUDIO VIDEO".split(" "));
const NT_BAG = /^(?:(?:https?:\/\/|mailto:)[^\s"'<>`]{1,2000}|amp:(?:not|tahta)\/[a-f0-9]{8,32})$/i;      /* (amp:not / amp:tahta: uygulama içi bağlantı) */
const NT_IC_BAG = /^amp:(not|tahta)\/([a-f0-9]{8,32})$/i;
const NT_KOD_DIL = [["", "Düz"], ["sql", "SQL"], ["python", "Python"], ["r", "R"], ["json", "JSON"], ["kabuk", "Kabuk"]];      /* kod bloğunun dil etiketi (sunucu: not_icerik.KOD_DILLERI) */
const NT_BIRLESIM_EN_COK = 50;      /* bir hücrenin kaplayabildiği en çok satır / sütun (sunucu: not_icerik.BIRLESIM_EN_COK) */
function ntTemizDugum(kaynak, hedef, derinlik) {
    kaynak.childNodes.forEach(n => {
        if (n.nodeType === 3) { hedef.appendChild(document.createTextNode(n.nodeValue)); return; }
        if (n.nodeType !== 1) return;
        let t = String(n.tagName || "").toUpperCase();
        if (NT_ATILAN.has(t)) return;
        t = NT_ESLE[t] || t;
        if (!NT_IZINLI.has(t) || derinlik > 40) { ntTemizDugum(n, hedef, derinlik + 1); return; }
        const y = document.createElement(t), al = ad => n.getAttribute(ad) || "";
        if (t === "A") {
            const h = al("href").trim();
            if (!NT_BAG.test(h)) { ntTemizDugum(n, hedef, derinlik + 1); return; }
            y.setAttribute("href", h); y.setAttribute("target", "_blank"); y.setAttribute("rel", "noopener noreferrer");
            if (al("data-sayfa") === "1" && /^amp:not\//i.test(h)) y.setAttribute("data-sayfa", "1");       /* (sayfa çipi: başka bir nota giden bağlantı) */
        } else if (t === "IMG") {
            /* (dış adresli / gömülü görsel alınmaz; yalnız notun kendi görseli ya da gömülü TAHTA: data-tahta) */
            if (/^[a-f0-9]{16}$/.test(al("data-gorsel"))) y.setAttribute("data-gorsel", al("data-gorsel"));
            else if (/^[a-f0-9]{8,32}$/.test(al("data-tahta"))) y.setAttribute("data-tahta", al("data-tahta"));
            else return;
            if (["25", "50", "75", "100"].includes(al("data-en"))) y.setAttribute("data-en", al("data-en"));
        } else if (t === "UL" && al("data-tur") === "yap") y.setAttribute("data-tur", "yap");
        else if (t === "LI" && ["0", "1"].includes(al("data-tik"))) y.setAttribute("data-tik", al("data-tik"));
        else if (["P", "H1", "H2", "H3"].includes(t)) {
            if (["orta", "sag", "iki"].includes(al("data-hiza"))) y.setAttribute("data-hiza", al("data-hiza"));
            if (ntKodlar(NT_ARALIK).includes(al("data-aralik"))) y.setAttribute("data-aralik", al("data-aralik"));
            if (/^[1-6]$/.test(al("data-girinti"))) y.setAttribute("data-girinti", al("data-girinti"));
        } else if (t === "SPAN" && n.hasAttribute("data-formul")) {      /* (FORMÜL: yalnız kaynağı saklanır; çizimi her açılışta yeniden kurulur) */
            const fk = ntFormulTemiz(al("data-formul"));
            if (fk) { y.setAttribute("data-formul", fk); y.textContent = fk; hedef.appendChild(y); }
            return;
        } else if (t === "SPAN") {
            [["data-yt", NT_YT], ["data-boy", NT_BOY], ["data-renk", NT_RENK]].forEach(x => { if (al(x[0]) === "varsayilan" || ntKodlar(x[1]).includes(al(x[0]))) y.setAttribute(x[0], al(x[0])); });
            if (!y.attributes.length) { ntTemizDugum(n, hedef, derinlik + 1); return; }             /* (biçimsiz span: açılır, yazısı kalır) */
        } else if (t === "MARK" && ["yesil", "mavi", "pembe", "gri"].includes(al("data-vurgu"))) y.setAttribute("data-vurgu", al("data-vurgu"));
        else if (t === "PRE" && NT_KOD_DIL.some(x => x[0] && x[0] === al("data-dil"))) y.setAttribute("data-dil", al("data-dil"));      /* (kod bloğunun dili) */
        else if (t === "BLOCKQUOTE" && NT_NOT_RENK.some(x => x[0] === al("data-not"))) { y.setAttribute("data-not", al("data-not")); if (NT_NOT_YER.some(x => x[0] && x[0] === al("data-yer"))) y.setAttribute("data-yer", al("data-yer")); }      /* (yapışkan not) */
        else if (t === "HR" && al("data-sayfa") === "1") y.setAttribute("data-sayfa", "1");                                                  /* (sayfa sonu) */
        else if (t === "TD" || t === "TH") ["colspan", "rowspan"].forEach(ad => { const v = al(ad); if (/^\d{1,2}$/.test(v) && +v >= 2 && +v <= NT_BIRLESIM_EN_COK) y.setAttribute(ad, String(+v)); });      /* (birleştirilmiş hücre) */
        if (t !== "BR" && t !== "HR" && t !== "IMG") ntTemizDugum(n, y, derinlik + 1);
        hedef.appendChild(y);
    });
}
function ntTemizHtml(html) {
    const k = document.createElement("div");
    try { ntTemizDugum(new DOMParser().parseFromString("<body>" + String(html || ""), "text/html").body, k, 0); } catch (e) { k.textContent = ""; }
    return k.innerHTML;
}
/* Düz metinden içerik (dil modelinin önerisi): «- » madde, «1. » numara, «[ ] / [x] » yapılacak; diğer satırlar paragraf. */
function ntMetindenHtml(metin) {
    const kac = t => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const cikti = [];
    let liste = null;
    const kapat = () => { if (!liste) return; cikti.push(liste.tur === "ol" ? "<ol>" : liste.tur === "yap" ? '<ul data-tur="yap">' : "<ul>", liste.ogeler.join(""), liste.tur === "ol" ? "</ol>" : "</ul>"); liste = null; };
    String(metin || "").replace(/\r\n?/g, "\n").split("\n").forEach(s => {
        const yap = /^\s*\[( |x|X)\]\s+(.*)$/.exec(s), md = /^\s*[-•*]\s+(.*)$/.exec(s), no = /^\s*\d{1,3}[.)]\s+(.*)$/.exec(s);
        const tur = yap ? "yap" : md ? "ul" : no ? "ol" : null;
        if (!tur) { kapat(); if (s.trim()) cikti.push("<p>" + kac(s) + "</p>"); return; }
        if (!liste || liste.tur !== tur) { kapat(); liste = { tur: tur, ogeler: [] }; }
        liste.ogeler.push(yap ? '<li data-tik="' + (yap[1] === " " ? "0" : "1") + '">' + kac(yap[2]) + "</li>" : "<li>" + kac((md || no)[1]) + "</li>");
    });
    kapat();
    return cikti.join("");
}
const ntMetinEl = () => ntEl(".nt-metin");
/* Düzenleyicinin yazı hali (dil modeline giden metin, sayaç): paragraf başına bir satır */
const ntDuzMetin = el => String(el.innerText || "").replace(/\u00a0/g, " ").replace(/\n{2,}/g, "\n");
const ntBosMu = el => !el.textContent.trim() && !el.querySelector("img, table, hr, li");
/* Kaydedilecek içerik: görsellerin kaynağı ve ekran işaretleri atılır (sunucu yalnız data-gorsel'i saklar) */
function ntSerile(el) {
    if (ntBosMu(el)) return "";
    const k = el.cloneNode(true);
    k.querySelectorAll("img").forEach(g => ["src", "class", "alt", "title", "draggable", "style"].forEach(n => g.removeAttribute(n)));
    k.querySelectorAll("[data-kat], [data-kat-gizli]").forEach(x => { x.removeAttribute("data-kat"); x.removeAttribute("data-kat-gizli"); });      /* (daraltma görünümdür: kayda girmez) */
    /* (formül: yalnız kaynağı yazılır; ekrandaki çizimi ve çalışma anı nitelikleri kayda girmez) */
    k.querySelectorAll("span[data-formul]").forEach(sp => { const v = ntFormulTemiz(sp.getAttribute("data-formul")); [...sp.attributes].forEach(n => { if (n.name !== "data-formul") sp.removeAttribute(n.name); }); sp.textContent = v; });
    return k.innerHTML;
}
function ntGorselBagla(kok, notId, sahip) {
    kok.querySelectorAll("img[data-gorsel]").forEach(g => {
        if (!g.getAttribute("src")) g.src = getWebAppBackendUrl("not_gorsel") + "?not=" + encodeURIComponent(notId) + "&g=" + encodeURIComponent(g.dataset.gorsel) + (sahip ? "&sahip=" + encodeURIComponent(sahip) : "");
        g.alt = "Görsel"; g.draggable = false;
    });
    kok.querySelectorAll("img[data-tahta]").forEach(g => ntTahtaResmi(g, sahip));
}
/* ---- NOTA GÖMÜLÜ TAHTA: notta `img[data-tahta]` olarak durur (yalnız tahtanın kimliği saklanır). Resmi her açılışta
   tahtanın GÜNCEL çiziminden üretilir (sunucu: tasarim «onizleme»; çizim: tahtanın kendi çizim kodu), yani tahta değişince
   nottaki resim de değişir. Tahta silindiyse yerinde «Tahta bulunamadı» yazar. Tahtadaki resimler küçük resimde yer tutucu
   olarak görünür. ---- */
const ntYerTutucuSvg = yazi => "data:image/svg+xml;charset=utf-8," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="640" height="120" viewBox="0 0 640 120"><rect width="640" height="120" fill="#f5f5f5"/><text x="320" y="66" text-anchor="middle" font-family="Arial, sans-serif" font-size="18" fill="#555">' + String(yazi).replace(/&/g, "&amp;").replace(/</g, "&lt;") + "</text></svg>");
function ntTahtaResmi(g, sahip) {
    sahip = typeof sahip === "string" ? sahip : "";       /* (ortak notta gömülü tahta: sahibinin ORTAK tahtası okunur) */
    const id = g.dataset.tahta + (sahip ? "@" + sahip : "");
    g.draggable = false;
    const koy = v => { g.src = v.src; g.alt = v.ad ? "Tahta: " + v.ad : "Tahta"; g.title = v.ad ? "Tahta: " + v.ad : v.hata || "Tahta"; g.classList.toggle("nt-tahta-yok", !!v.hata); };
    const hazir = NT.tahtaOn[id];
    if (hazir && hazir.src) { koy(hazir); return Promise.resolve(); }
    if (!g.getAttribute("src")) { g.src = ntYerTutucuSvg("Tahta yükleniyor"); g.alt = "Tahta"; }
    if (!(hazir && hazir.bekleyen)) NT.tahtaOn[id] = { bekleyen: ttIstek("onizleme", sahip ? { id: g.dataset.tahta, sahip: sahip } : { id: id }).then(j => {
        let v;
        if (j.tamam && j.onizleme) { const d_ = ttOnizlemeSvg(j.onizleme); v = { ad: j.onizleme.ad, src: d_ ? "data:image/svg+xml;charset=utf-8," + encodeURIComponent(d_.svg) : ntYerTutucuSvg("«" + j.onizleme.ad + "» tahtası boş") }; }
        else v = { ad: "", hata: "Tahta bulunamadı; silinmiş olabilir", src: ntYerTutucuSvg("Tahta bulunamadı") };
        NT.tahtaOn[id] = v;
        return v;
    }) };
    return NT.tahtaOn[id].bekleyen.then(v => { if (g.isConnected) koy(v); });
}
/* Tahta seçme satırı (yazının üstünde yüzer): kullanıcının tahtaları çip olarak listelenir; basınca imlecin olduğu yere eklenir. */
function ntTahtaFormCiz() {
    const kap = ntEl(".nt-tahta-form"), dg = ntEl(".nt-ab-tahta");
    if (dg) dg.setAttribute("aria-expanded", NT.tahtaForm ? "true" : "false");
    if (!kap) return;
    kap.textContent = "";
    kap.hidden = !NT.tahtaForm;
    if (!NT.tahtaForm) return;
    kap.appendChild(elYap("b", "", "Tahta"));
    if (NT.tahtaForm === "yukleniyor") kap.appendChild(elYap("span", "kts-cip mavi", "Tahtalar okunuyor"));
    else if (!TT.tahtalar.length) kap.appendChild(elYap("span", "nt-tahta-bos", "Henüz tahtanız yok"));
    else TT.tahtalar.slice(0, 40).forEach(t => { const c = elYap("button", "gl-cip gl-cip-tik nt-tahta-sec", t.ad); c.type = "button"; c.title = "«" + t.ad + "» tahtasını nota ekle"; c.dataset.tahta = t.id;
        c.addEventListener("mousedown", e => e.preventDefault()); c.onclick = () => ntTahtaEkle(t.id); kap.appendChild(c); });
    kap.appendChild(gpDugme("Vazgeç", "nt-tahta-vazgec", () => { NT.tahtaForm = ""; ntTahtaFormCiz(); }));
}
/* ---- İÇİNDEKİLER: açık notun başlıkları (Başlık 1 - 3) girintili liste olarak; başlığa basınca not oraya kayar ve imleç
   başlığın sonuna konur. Not değiştikçe liste yenilenir. Yalnız ekrandadır: nota bir şey yazılmaz. ---- */
function ntIcCiz() {
    const kap = ntEl(".nt-ic-panel"), dg = ntEl(".nt-ic-dugme"), el = ntMetinEl();
    if (dg) dg.setAttribute("aria-pressed", NT.icAcik ? "true" : "false");
    const dg2 = ntEl(".nt-ab-icindekiler");
    if (dg2) dg2.setAttribute("aria-pressed", NT.icAcik ? "true" : "false");
    if (!kap) return;
    kap.hidden = !NT.icAcik || !!NT.surum;
    kap.textContent = "";
    if (kap.hidden || !el) return;
    const basliklar = [...el.querySelectorAll("h1, h2, h3")].filter(h => h.textContent.trim());
    if (!basliklar.length) { kap.appendChild(elYap("div", "nt-liste-bos nt-ic-bos", "Bu notta başlık yok")); return; }
    const enUst = Math.min.apply(null, basliklar.map(h => +h.tagName[1]));
    basliklar.forEach(h => { const b = elYap("button", "nt-ic-oge", h.textContent.replace(/\s+/g, " ").trim()); b.type = "button"; b.dataset.duzey = String(+h.tagName[1] - enUst + 1);
        b.addEventListener("mousedown", e => e.preventDefault());
        b.onclick = () => { if (!h.isConnected) { ntIcCiz(); return; }
            ntKatGoster(h);
            const m = ntMetinEl(), olcek = m.getBoundingClientRect().height / (m.offsetHeight || 1) || 1;       /* (sayfa ölçekli çizilir: ekran pikseli / ölçek = kaydırma birimi) */
            m.scrollTop += (h.getBoundingClientRect().top - m.getBoundingClientRect().top) / olcek - 12;
            m.focus({ preventScroll: true }); const r = document.createRange(); r.selectNodeContents(h); r.collapse(false); const sc = window.getSelection(); sc.removeAllRanges(); sc.addRange(r); ntAracDurum(); };
        kap.appendChild(b); });
}
/* ---- YAPIŞKAN NOT: notun içinde renkli bir kutu (blockquote[data-not]). Rengi (sarı, yeşil, mavi, pembe, turuncu) ve yeri
   (satırda dar, sağda, solda: yazı yanından akar; geniş: satırın tamamı) imleç notun içindeyken araç çubuğundan seçilir.
   İçine sıradan yazı yazılır (kalın, liste ...); Ctrl+Enter ya da «Nottan Çık» altında paragraf açar. ---- */
const NT_NOT_RENK = [["sari", "Sarı"], ["yesil", "Yeşil"], ["mavi", "Mavi"], ["pembe", "Pembe"], ["turuncu", "Turuncu"]];
const NT_NOT_YER = [["", "Satırda", "Not satırda, dar durur"], ["sag", "Sağda", "Not sağda durur; yazı solundan akar"], ["sol", "Solda", "Not solda durur; yazı sağından akar"], ["genis", "Geniş", "Not satırın tamamını kaplar"]];
function ntYapiskanDurum(ek, q) {
    if (!q) return;
    NT_NOT_RENK.forEach(x => { const b = ek.querySelector(".nt-ab-n-" + x[0]); if (b) b.setAttribute("aria-pressed", q.dataset.not === x[0] ? "true" : "false"); });
    NT_NOT_YER.forEach(x => { const b = ek.querySelector(".nt-ab-n-yer-" + (x[0] || "satir")); if (b) b.setAttribute("aria-pressed", (q.dataset.yer || "") === x[0] ? "true" : "false"); });
}
/* İmlecin bulunduğu ÜST DÜZEY blok (notun doğrudan çocuğu); imleç notta değilse null. */
function ntUstBlok() {
    const el = ntMetinEl(), yer = el && NT.imlec && el.contains(NT.imlec.commonAncestorContainer) ? NT.imlec : null, s = window.getSelection();
    let d = el && s.rangeCount && el.contains(s.anchorNode) ? s.anchorNode : yer ? yer.startContainer : null;
    while (d && d !== el && d.parentNode !== el) d = d.parentNode;
    return d && d !== el ? d : null;
}
const ntBosBlok = b => !!b && b.nodeType === 1 && b.tagName === "P" && !b.textContent.trim() && !b.querySelector("img, table, hr");
function ntYapiskanEkle() {
    const el = ntMetinEl();
    if (!el || !NT.acik || NT.surum) return;
    if (ntYakin("blockquote[data-not]")) return;                    /* (yapışkan notun içine yapışkan not konmaz) */
    ntGecmisIsle();
    const blok = ntUstBlok(), q = document.createElement("blockquote"), ic = document.createElement("p");
    q.setAttribute("data-not", NT.sonNotRenk || "sari");
    ic.appendChild(document.createElement("br")); q.appendChild(ic);
    if (ntBosBlok(blok)) blok.replaceWith(q); else if (blok) blok.after(q); else el.appendChild(q);
    if (!q.nextSibling) { const y = document.createElement("p"); y.appendChild(document.createElement("br")); q.after(y); }      /* (notun altına tıklanabilsin) */
    el.focus({ preventScroll: true });
    const r = document.createRange(); r.selectNodeContents(ic); r.collapse(true);
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* ---- SAYFA GÖRÜNÜMÜ (Word tarzı): «Sayfa: A4» seçilince not, gri zemin üstünde A4 boyunda beyaz bir sayfa olarak
   görünür; yön (dikey / yatay) ve kenar boşluğu (dar / normal / geniş) seçilir, üst bilgi / alt bilgi yazılır, sayfa
   numarası açılır. Bu ayarlar WORD ve PDF'e aktarmada kullanılır (sayfa boyu, kenar boşluğu, üst / alt bilgi, sayfa no).
   Ekrandaki ince çizgiler sayfa sınırının YAKLAŞIK yerini gösterir (yazı tipi belgede farklıdır). SAYFA SONU (hr[data-sayfa])
   belgede yeni sayfa başlatır: «Sayfa Sonu Ekle», «/» menüsü ya da Ctrl+Enter. ---- */
const NT_YON = [["dikey", "Dikey", "Kâğıt dik durur"], ["yatay", "Yatay", "Kâğıt yan durur"]], NT_KENAR = [["dar", "Dar", "Kenar boşluğu 1,27 cm"], ["normal", "Normal", "Kenar boşluğu 2,5 cm"], ["genis", "Geniş", "Kenar boşluğu 3,5 cm"]];
const NT_KENAR_CM = { dar: 1.27, normal: 2.5, genis: 3.5 };
/* SAYFA ZEMİNİ (iki modda da; notla saklanır, ortak notta da görünür; notun İÇERİĞİ değişmez): kâğıt rengi; Word modunda her
   kâğıdın ortasına soluk yazılan filigran. Ekran görünümüdür: Word / PDF çıktısına yazılmaz. */
const NT_KAGIT = [["", "Beyaz"], ["krem", "Krem"], ["sari", "Sarı"], ["mavi", "Mavi"], ["yesil", "Yeşil"], ["pembe", "Pembe"], ["gri", "Gri"]];
const NT_KAGIT_RENK = { krem: "#FBF3DC", sari: "#FFF6BF", mavi: "#E6F0FB", yesil: "#E6F4E7", pembe: "#FBE7EC", gri: "#EFEFEF" };
/* Belgenin sayfa ölçüleri (cm): A4 görünümünde notun ayarları; öteki görünümlerde dikey A4, 2 cm kenar (eskisi gibi). */
function ntSayfaOlcu(dz) {
    const a4 = !!dz && dz.en === "a4", yatay = a4 && dz.yon === "yatay";
    return { a4: a4, yatay: yatay, kenar: a4 ? NT_KENAR_CM[dz.kenar || "normal"] || 2.5 : 2, g: yatay ? 29.7 : 21, h: yatay ? 21 : 29.7, ust: a4 ? dz.ust || "" : "", alt: a4 ? dz.alt || "" : "", no: a4 && dz.no === true };
}
function ntSayfaUygula() {
    const m = ntMetinEl(), dz = (NT.acik && NT.acik.duzen) || {};
    if (!m) return;
    m.dataset.en = dz.en || "tam";
    if (dz.yon === "yatay") m.dataset.yon = "yatay"; else delete m.dataset.yon;
    if (dz.kenar) m.dataset.kenar = dz.kenar; else delete m.dataset.kenar;
    if (dz.kagit) m.dataset.kagit = dz.kagit; else delete m.dataset.kagit;
}
function ntSayfaAyar(ad, v) {
    if (!NT.acik) return;
    const dz = Object.assign({}, NT.acik.duzen || { en: "tam" });
    if (v === "" || v === false || v === "dikey" || v === "normal" || v == null) delete dz[ad]; else dz[ad] = v;
    NT.acik.duzen = dz;
    ntSayfaUygula(); ntDegisti(); ntSayfalaBekle();
}
/* MOD değişimi: «Word» = A4 sayfalar; «Not»a dönünce son seçilen genişlik (yoksa «Tam») geri gelir. */
function ntModSec(mod) {
    if (!NT.acik) return;
    const dz = Object.assign({}, NT.acik.duzen || {});
    if (mod === "word") { if (dz.en && dz.en !== "a4") NT.sonEn = dz.en; dz.en = "a4"; } else dz.en = NT_GENISLIK.some(x => x[0] === mod) ? mod : NT.sonEn || "tam";
    NT.acik.duzen = dz;
    ntSayfaUygula(); ntSayfaCiz(); ntDegisti(); ntZoomUygula();       /* (ntZoomUygula: «Sayfa Genişliği» düğmesi yalnız Word modunda görünür; sayfaları da yeniden kurar) */
}
/* «DÜZEN» PENCERESİ (alt satırdaki «Mod» düğmesinden yukarı açılır; Word'deki «Düzen»): Mod; «Not» modunda Genişlik; «Word» modunda Yönlendirme, Kenar Boşlukları,
   Üst Bilgi ve Alt Bilgi (her sayfada görünür), Sayfa Numarası, Sayfa Sonu. Seçimler notla birlikte saklanır. */
function ntSayfaCiz() {
    const p = ntEl(".nt-sp-duzen"), dz = (NT.acik && NT.acik.duzen) || {};
    if (!p) return;
    p.textContent = "";
    const word = dz.en === "a4", modAd = ntEl(".nt-panel-duzen .nt-serit-ad");
    if (modAd) modAd.textContent = "Mod: " + (word ? "Word" : "Not");
    const cipler = (liste, alan, secili, tikla) => liste.map(x => { const c = elYap("button", "gl-cip gl-cip-tik nt-sayfa-" + alan + (secili === x[0] ? " secili" : ""), x[1]); c.type = "button"; c.dataset.deger = x[0]; c.title = x[2] || ""; c.setAttribute("aria-pressed", secili === x[0] ? "true" : "false");
        c.addEventListener("mousedown", e => e.preventDefault()); c.onclick = () => tikla(x[0]); return c; });
    p.appendChild(ntAracGrup("Mod", [cipler(NT_MOD, "mod", word ? "word" : "not", v => ntModSec(v))]));
    const zemin = () => { const kc = cipler(NT_KAGIT, "kagit", dz.kagit || "", v => { ntSayfaAyar("kagit", v); ntSayfaCiz(); }); kc.forEach(c => { c.title = c.textContent + " kâğıt"; c.style.setProperty("--nt-kagit-ornek", NT_KAGIT_RENK[c.dataset.deger] || "#fff"); });
        p.appendChild(ntAracGrup("Kâğıt Rengi", [kc])); };
    if (!word) { p.appendChild(ntAracGrup("Genişlik", [cipler(NT_GENISLIK, "en", dz.en || "tam", v => ntModSec(v))])); zemin(); return; }
    p.appendChild(ntAracGrup("Yönlendirme", [cipler(NT_YON, "yon", dz.yon || "dikey", v => { ntSayfaAyar("yon", v); ntSayfaCiz(); })]));
    p.appendChild(ntAracGrup("Kenar Boşlukları", [cipler(NT_KENAR, "kenar", dz.kenar || "normal", v => { ntSayfaAyar("kenar", v); ntSayfaCiz(); })]));
    const giris = x => { const g = document.createElement("input"); g.type = "text"; g.className = "nt-sayfa-giris nt-sayfa-" + x[0]; g.maxLength = (NT.sinir && NT.sinir.sayfa_bilgi) || 120;
        g.placeholder = x[1]; g.setAttribute("aria-label", x[1] + " (her sayfada görünür; Word ve PDF'e de yansır)"); g.title = x[1] + ": her sayfanın " + x[2] + " yazar; Word ve PDF'e de yansır"; g.value = dz[x[0]] || "";
        g.oninput = () => ntSayfaAyar(x[0], g.value.replace(/\s+/g, " ").trim()); return g; };
    const no = elYap("button", "gl-cip gl-cip-tik nt-sayfa-no" + (dz.no ? " secili" : ""), "Sayfa Numarası"); no.type = "button"; no.setAttribute("aria-pressed", dz.no ? "true" : "false"); no.title = "Her sayfanın altında sayfa numarası (Word ve PDF'e de yansır)";
    no.onclick = () => { ntSayfaAyar("no", !dz.no); ntSayfaCiz(); };
    p.appendChild(ntAracGrup("Üst Bilgi ve Alt Bilgi", [[giris(["ust", "Üst Bilgi", "üstünde"]), no], [giris(["alt", "Alt Bilgi", "altında"])]], "nt-ag-bilgi"));
    const son = ntAracDugme("sayfasonu2", "sayfasonu", "İmlecin olduğu yerden sonra yeni sayfa başlat (Ctrl+Enter)", 1, ntSayfaSonu, "Sayfa Sonu"); son.classList.add("nt-sayfa-sonu");
    p.appendChild(ntAracGrup("Sayfa Yapısı", [[son]]));
    zemin();
    const fg = document.createElement("input"); fg.type = "text"; fg.className = "nt-sayfa-giris nt-sayfa-filigran"; fg.maxLength = 40; fg.placeholder = "Filigran (ör. TASLAK)"; fg.value = dz.filigran || "";
    fg.setAttribute("aria-label", "Filigran: her kâğıdın ortasına soluk yazılır"); fg.title = "Her kâğıdın ortasına soluk ve eğik yazılır (ör. TASLAK, GİZLİ). Ekranda görünür; Word / PDF çıktısına yazılmaz";
    fg.oninput = () => ntSayfaAyar("filigran", fg.value.replace(/\s+/g, " ").trim());
    p.appendChild(ntAracGrup("Filigran", [[fg]], "nt-ag-bilgi"));
}
/* ---- YAKINLAŞTIRMA (%50 – %200): yazı alanının görünen boyu; nota YAZILMAZ (bu tarayıcıda hatırlanır). Alt satırda eksi,
   kaydırma çubuğu, artı, yüzde; Ctrl + fare tekerleği de çalışır. «Sayfa Genişliği»: Word modunda kâğıt alana
   tam sığar. ---- */
function ntZoomOku() { try { const v = parseFloat(localStorage.getItem(NT_ZOOM.anahtar)); return v >= NT_ZOOM.az && v <= NT_ZOOM.cok ? v : 1; } catch (e) { return 1; } }
function ntZoomKoy(v) {
    NT.zoom = Math.round(Math.max(NT_ZOOM.az, Math.min(NT_ZOOM.cok, Number(v) || 1)) * 100) / 100;
    try { localStorage.setItem(NT_ZOOM.anahtar, String(NT.zoom)); } catch (e) { /* saklanamadı: bu oturumda geçerli */ }
    ntZoomUygula();
}
function ntZoomUygula() {
    if (!NT.zoom) NT.zoom = ntZoomOku();
    const m = ntMetinEl(), kok = document.getElementById("not-kok");
    if (m) m.style.setProperty("--nt-zoom", String(NT.zoom));
    if (!kok) return;
    const yuzde = "%" + Math.round(NT.zoom * 100);
    kok.querySelectorAll(".nt-zoom-yuz").forEach(e => { e.textContent = yuzde; });
    kok.querySelectorAll(".nt-ab-zoomsig").forEach(e => { e.hidden = !m || m.dataset.en !== "a4"; });
    kok.querySelectorAll(".nt-zoom-kaydir").forEach(e => { e.value = String(Math.round(NT.zoom * 100)); e.title = "Yakınlaştırma: " + yuzde; });
    kok.querySelectorAll(".nt-ab-zoomaz").forEach(e => { e.disabled = NT.zoom <= NT_ZOOM.az + 0.001; });
    kok.querySelectorAll(".nt-ab-zoomart").forEach(e => { e.disabled = NT.zoom >= NT_ZOOM.cok - 0.001; });
    ntSayfala();
}
function ntZoomSigdir() {
    const m = ntMetinEl();
    if (!m || m.dataset.en !== "a4") { ntZoomKoy(1); return; }
    const o = ntSayfaPx(m);
    ntZoomKoy(Math.floor((m.clientWidth - 40) / (o.G / (NT.zoom || 1)) * 20) / 20);
}
/* ---- WORD MODU: SAYFALAMA. Yazı tek parça durur (kayıt, geri alma, dışa aktarma DEĞİŞMEZ); sayfalar ekranda kurulur:
   bir sayfaya sığmayan blok (paragraf, başlık, tablo, liste maddesi ...) bir sonraki sayfanın başına itilir. İtme, nota
   dokunmadan, ayrı bir stil sayfasındaki «N. öğenin üst boşluğu» kurallarıyla yapılır. «Sayfa Sonu»ndan sonraki blok
   yeni sayfada başlar. Üst bilgi, alt bilgi ve sayfa numarası her sayfanın kenar boşluğuna, zemin resmi olarak çizilir
   (yazıyla birlikte kayar). Bir sayfadan uzun tek blok bölünemez: olduğu yerde kalır. ---- */
function ntSayfaPx(m) {
    const cs = getComputedStyle(m), bas = 18, kenar = { dar: 48, genis: 132 }[m.dataset.kenar] || 94, K = Math.max(1, parseFloat(cs.paddingTop) - bas), zz = K / kenar, yatay = m.dataset.yon === "yatay";
    const H = (yatay ? 794 : 1123) * zz, G = (yatay ? 1123 : 794) * zz, ara = 22 * zz;
    return { bas: bas, K: K, zz: zz, H: H, G: G, ara: ara, P: H + ara };
}
function ntSayfaStil() {
    let st = document.getElementById("nt-sayfa-kural");
    if (!st) { st = document.createElement("style"); st.id = "nt-sayfa-kural"; document.head.appendChild(st); }
    return st;
}
function ntSayfalaBekle() { clearTimeout(NT.sayfaZ); NT.sayfaZ = setTimeout(ntSayfala, 140); }
function ntSayfala() {
    clearTimeout(NT.sayfaZ);
    const m = ntMetinEl(), st = ntSayfaStil();
    if (!m || m.dataset.en !== "a4") { st.textContent = ""; NT.sayfaSay = 0; if (m) { m.style.removeProperty("--nt-sayfa-alt"); m.style.removeProperty("--nt-sayfa-svg"); m.style.removeProperty("--nt-sayfa-svg-h"); } ntSayfaSayYaz(); return; }
    const kaydir = m.scrollTop, zoom = NT.zoom || 1;
    st.textContent = "";                                   /* (doğal yerleşim: ölçüler itmesiz alınır) */
    m.style.setProperty("--nt-sayfa-alt", "0px");
    const o = ntSayfaPx(m), mr = m.getBoundingClientRect(), olcek = mr.height / (m.offsetHeight || 1) || 1;
    const yer = e => { const r = e.getBoundingClientRect(); return [(r.top - mr.top) / olcek + m.scrollTop, r.height / olcek]; };
    /* birimler: üst düzey bloklar; listenin maddeleri ayrı birimdir (uzun liste sayfalara bölünebilsin) */
    const birimler = [];
    [...m.children].forEach((c, i) => {
        if (c.hasAttribute("data-kat-gizli")) return;                                           /* (daraltılmış bölümün blokları yer tutmaz) */
        const maddeler = /^(UL|OL)$/.test(c.tagName) ? [...c.children].filter(x => x.tagName === "LI") : [];
        if (maddeler.length > 1) { const cy = yer(c); [...c.children].forEach((li, j) => { const ly = yer(li); birimler.push({ sec: j === 0 ? [i + 1] : [i + 1, j + 1], yer: j === 0 ? [cy[0], ly[0] + ly[1] - cy[0]] : ly }); }); }
        else birimler.push({ sec: [i + 1], yer: yer(c), kes: c.tagName === "HR" && c.getAttribute("data-sayfa") === "1" });
    });
    const icBoy = o.H - 2 * o.K, kurallar = [];
    let kay = 0, zorla = false, oncekiAlt = o.bas + o.K, sonAlt = o.bas + o.K;
    birimler.forEach(b => {
        const dogalUst = b.yer[0], boy = b.yer[1];
        let ust = dogalUst + kay;
        const n = Math.max(0, Math.floor((ust - o.bas + 0.5) / o.P)), icUst = o.bas + n * o.P + o.K, icAlt = icUst + icBoy;
        let hedef = null;
        if (zorla && ust > icUst + 0.5) hedef = icUst + o.P;                               /* «Sayfa Sonu»ndan sonra: yeni sayfa */
        else if (ust < icUst - 0.5) hedef = icUst;                                           /* üst kenar boşluğuna düşmüş: sayfanın yazı alanına */
        else if (ust > icAlt - 1) hedef = icUst + o.P;                                       /* alt kenar boşluğuna / araya düşmüş */
        else if (ust + boy > icAlt + 0.5 && boy <= icBoy && ust > icUst + 0.5) hedef = icUst + o.P;   /* sayfaya sığmıyor: sonraki sayfaya */
        if (hedef !== null) {
            const it = hedef - ust, bosluk = dogalUst - oncekiAlt;                           /* (bosluk: önceki bloğun altı ile bu bloğun üstü arası, doğal) */
            kurallar.push("#not-kok .nt-metin[data-en=\"a4\"] > :nth-child(" + b.sec[0] + ")" + (b.sec[1] ? " > :nth-child(" + b.sec[1] + ")" : "") + " { margin-top: " + (Math.max(0, bosluk + it) / zoom).toFixed(2) + "px !important; }");
            kay += it; ust = hedef;
        }
        zorla = !!b.kes;
        oncekiAlt = dogalUst + boy;
        sonAlt = ust + boy;
    });
    st.textContent = kurallar.join("\n");
    const sayfa = Math.max(1, Math.ceil((sonAlt - o.bas - 0.5) / o.P));
    NT.sayfaSay = sayfa; NT.sayfaOlcu = o;
    /* son sayfa tam boyunda bitsin: alt dolgu, içeriğin sonundan son kâğıdın (ve altındaki aranın) sonuna kadar */
    m.style.setProperty("--nt-sayfa-alt", "0px");
    const fark = o.bas + sayfa * o.P - m.scrollHeight;
    m.style.setProperty("--nt-sayfa-alt", Math.max(0, fark).toFixed(2) + "px");
    /* üst bilgi / alt bilgi / sayfa numarası: her sayfanın kenar boşluğunda (zemin resmi) */
    const dz = ((NT.ortakAcik || NT.acik) || {}).duzen || {}, kac = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    let svg = "";
    /* SAYFA ZEMİNİ (Word modu): kâğıt rengi ve filigran her KÂĞIDIN içine çizilir (kâğıtlar arası boşluğa taşmaz) */
    const kagitRenk = NT_KAGIT_RENK[dz.kagit] || "";
    if (kagitRenk || dz.filigran) {
        const koyu = !!document.querySelector("#kabuk.koyu"), cz = koyu ? "#ffffff" : "#000000", f = v => v.toFixed(2);
        const fgBoy = dz.filigran ? Math.min(84, 900 / Math.max(4, dz.filigran.length)) * o.zz : 0;
        for (let i = 0; i < sayfa; i++) {
            const y0 = i * o.P;
            if (kagitRenk) svg += "<rect x=\"0\" y=\"" + f(y0) + "\" width=\"" + f(o.G) + "\" height=\"" + f(o.H - 1) + "\" fill=\"" + kagitRenk + "\" fill-opacity=\"" + (koyu ? 0.14 : 1) + "\"/>";
            if (dz.filigran) svg += "<text x=\"" + f(o.G / 2) + "\" y=\"" + f(y0 + o.H / 2) + "\" transform=\"rotate(-35 " + f(o.G / 2) + " " + f(y0 + o.H / 2) + ")\" text-anchor=\"middle\" dominant-baseline=\"middle\" font-family=\"Calibri, Carlito, Arial, sans-serif\" font-weight=\"800\" font-size=\"" + f(fgBoy) + "\" fill=\"" + cz + "\" fill-opacity=\"" + (koyu ? 0.1 : 0.08) + "\">" + kac(dz.filigran) + "</text>";
        }
    }
    if (dz.ust || dz.alt || dz.no) {
        const boyut = (12.5 * o.zz).toFixed(2), renk = "#6b6b6b", yazi = (x, y, t, hiza) => "<text x=\"" + x.toFixed(1) + "\" y=\"" + y.toFixed(1) + "\" font-family=\"Calibri, Carlito, Arial, sans-serif\" font-size=\"" + boyut + "\" fill=\"" + renk + "\"" + (hiza ? " text-anchor=\"" + hiza + "\"" : "") + ">" + kac(t) + "</text>";
        for (let i = 0; i < sayfa; i++) {
            const y0 = i * o.P;
            if (dz.ust) svg += yazi(o.K, y0 + o.K * 0.58, dz.ust);
            if (dz.alt) svg += yazi(o.K, y0 + o.H - o.K * 0.42, dz.alt);
            if (dz.no) svg += yazi(o.G - o.K, y0 + o.H - o.K * 0.42, String(i + 1), "end");
        }
    }
    if (svg) {
        svg = "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"" + o.G.toFixed(1) + "\" height=\"" + (sayfa * o.P).toFixed(1) + "\">" + svg + "</svg>";
    }
    if (svg) { m.style.setProperty("--nt-sayfa-svg", "url(\"data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg) + "\")"); m.style.setProperty("--nt-sayfa-svg-h", (sayfa * o.P).toFixed(1) + "px"); }
    else { m.style.removeProperty("--nt-sayfa-svg"); m.style.removeProperty("--nt-sayfa-svg-h"); }
    if (Math.abs(m.scrollTop - kaydir) > 0.5) m.scrollTop = kaydir;
    ntSayfaSayYaz();
}
/* Alt satırdaki «Sayfa X / N» (Word modunda): X, görünen alanın üst üçte birindeki sayfadır. */
function ntSayfaSayYaz() {
    const e = ntEl(".nt-sayfa-say"), m = ntMetinEl();
    if (!e) return;
    e.hidden = !m || m.dataset.en !== "a4" || !NT.sayfaSay;
    if (e.hidden) { e.textContent = ""; return; }
    const o = NT.sayfaOlcu, x = Math.max(1, Math.min(NT.sayfaSay, Math.floor((m.scrollTop + m.clientHeight / 3 - o.bas) / o.P) + 1));
    e.textContent = "Sayfa " + ftBinlik(x) + " / " + ftBinlik(NT.sayfaSay);
}
/* Word modunda kâğıdın üst / alt kenar boşluğuna çift tıklama: «Düzen» sekmesi açılır, üst bilgi / alt bilgi kutusuna geçilir. */
function ntSayfaBilgiTikla(e) {
    const m = ntMetinEl();
    if (!m || m.dataset.en !== "a4" || e.target !== m || NT.ortakAcik) return;
    const o = ntSayfaPx(m), mr = m.getBoundingClientRect(), olcek = mr.height / (m.offsetHeight || 1) || 1;
    const y = (e.clientY - mr.top) / olcek + m.scrollTop - o.bas, kalan = ((y % o.P) + o.P) % o.P;
    const alan = kalan < o.K ? "ust" : kalan > o.H - o.K && kalan < o.H ? "alt" : "";
    if (!alan) return;
    e.preventDefault();
    ntSeritSec("duzen", true);
    const g = ntEl(".nt-sayfa-" + alan);
    if (g) { g.focus(); g.select(); }
}
function ntSayfaSonu() {
    const el = ntMetinEl();
    if (!el || !NT.acik || NT.surum) return;
    ntGecmisIsle();
    const blok = ntUstBlok(), hr = document.createElement("hr"), y = document.createElement("p");
    hr.setAttribute("data-sayfa", "1"); y.appendChild(document.createElement("br"));
    if (ntBosBlok(blok)) blok.replaceWith(hr); else if (blok) blok.after(hr); else el.appendChild(hr);
    hr.after(y);
    el.focus({ preventScroll: true });
    const r = document.createRange(); r.selectNodeContents(y); r.collapse(true);
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* ---- «ÇALIŞMA ÖZETİ EKLE»: açık çalışmanın adımları ve her adımda YAPILANLAR, imlecin olduğu yere başlık + tablo olarak
   konur (sunucu: notlar.calisma_ozeti; dil modeli YOK, bilgiler çalışmanın kaydından; Tasarım Tahtası'ndaki «Çalışmadan
   Çiz» ile aynı kaynak). Eklenen bölüm sıradan not içeriğidir: düzenlenir, «Geri al» ile geri alınır. Sonradan
   kendiliğinden GÜNCELLENMEZ (o andaki durumun kaydıdır). ---- */
const NT_HAL_AD = { tamam: "Tamamlandı", aktif: "Şu anki adım", sirada: "Sırada" };
function ntCalismaOzetiHtml(o) {
    const kac = t => String(t == null ? "" : t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    let h = "<h2>" + kac(o.ad) + " · İş Akışı ve Yapılanlar</h2>";
    if ((o.kunye || []).length) h += "<ul>" + o.kunye.map(x => "<li>" + kac(x) + "</li>").join("") + "</ul>";
    (o.fazlar || []).forEach(f => {
        h += "<h3>" + kac(f.no + " " + f.baslik) + "</h3>" + (f.ozet ? "<p>" + kac(f.ozet) + "</p>" : "");
        h += "<table><tbody><tr><th>Adım</th><th>Durum</th><th>Ne Yapılır</th><th>Yapılanlar</th></tr>" + (f.adimlar || []).map(a =>
            "<tr><td>" + kac(a.kod + " " + a.baslik) + "</td><td>" + kac(NT_HAL_AD[a.hal] || "") + "</td><td>" + (kac(a.aciklama) || "Yok") + "</td><td>"
            + ((a.yapilanlar || []).map(kac).join("<br>") || "Yok") + "</td></tr>").join("") + "</tbody></table>";
    });
    return h + "<p><br></p>";
}
function ntCalismaOzeti() {
    const el = ntMetinEl();
    if (!el || !NT.acik || NT.calismaIs || NT.surum) return;
    if (!OTURUM_ID) { NT.hata = "Açık çalışma yok; önce Model Platformu'nda bir çalışma açın."; ntCiz(); return; }
    const id = NT.acik.id, yer = NT.imlec && el.contains(NT.imlec.commonAncestorContainer) ? NT.imlec.cloneRange() : null;
    NT.calismaIs = true; ntAracDurum();
    ntIstek("calisma_ozeti", { calisma: OTURUM_ID }).then(j => {
        NT.calismaIs = false;
        const e2 = ntMetinEl();
        if (!NT.acik || NT.acik.id !== id || !e2) return;
        if (!j.tamam || !j.ozet) { NT.hata = j.hata || "Çalışma özeti alınamadı."; ntCiz(); return; }
        ntGecmisIsle();
        /* imlecin bulunduğu BLOĞUN ardına (başlık / tablo bir paragrafın içine girmesin); imleç yoksa notun sonuna */
        let blok = yer && e2.contains(yer.startContainer) ? yer.startContainer : null;
        while (blok && blok.parentNode !== e2) blok = blok.parentNode;
        const kap = document.createElement("div");
        kap.innerHTML = ntCalismaOzetiHtml(j.ozet);
        const parca = document.createDocumentFragment();
        while (kap.firstChild) parca.appendChild(kap.firstChild);
        if (blok && blok.nodeType === 1 && !blok.textContent.trim() && !blok.querySelector("img, table, hr")) blok.replaceWith(parca);      /* boş satırdaysa onun yerine */
        else if (blok) blok.after(parca);
        else e2.appendChild(parca);
        ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
    });
}
function ntTahtaFormAc() {
    if (NT.tahtaForm) { NT.tahtaForm = ""; ntTahtaFormCiz(); return; }
    NT.tahtaForm = "yukleniyor"; ntTahtaFormCiz();
    ttIstek("liste").then(() => { if (NT.tahtaForm) { NT.tahtaForm = "acik"; ntTahtaFormCiz(); } });
}
function ntTahtaEkle(id) {
    const el = ntMetinEl();
    if (!el || !NT.acik) return;
    NT.tahtaForm = ""; ntTahtaFormCiz();
    ntGecmisIsle();
    const g = document.createElement("img"), yer = NT.imlec && el.contains(NT.imlec.commonAncestorContainer) ? NT.imlec.cloneRange() : null;
    g.setAttribute("data-tahta", id);
    if (yer) { yer.collapse(false); let d_ = yer.startContainer; while (d_ && d_ !== el) { if (d_.nodeType === 1 && d_.tagName === "A") { yer.setStartAfter(d_); yer.collapse(true); break; } d_ = d_.parentNode; } yer.insertNode(g); }
    else el.appendChild(g);
    ntTahtaResmi(g);
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* Gömülü tahtayı Tasarım Tahtası sayfasında açar (bekleyen not değişikliği önce kaydedilir). */
function ntTahtayaGit(id) { TT.bekleyenAc = id; sayfaAc("tasarim"); }
/* Seçimin yeri: düzenleyicinin yazısındaki karakter sıraları [baş, son] (geri alınca imleç yerine dönsün) */
function ntSecimKonum(el) {
    const s = window.getSelection();
    if (!s.rangeCount || !el.contains(s.anchorNode)) return null;
    const r = s.getRangeAt(0), on = document.createRange();
    on.selectNodeContents(el);
    try { on.setEnd(r.startContainer, r.startOffset); } catch (e) { return null; }
    const bas = on.toString().length;
    return [bas, bas + r.toString().length];
}
function ntSecimKoy(el, k) {
    if (!k) return;
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), r = document.createRange();
    let say = 0, basOk = false, sonOk = false, son = null;
    while (w.nextNode()) {
        const n = w.currentNode, u = n.nodeValue.length;
        son = n;
        if (!basOk && k[0] <= say + u) { r.setStart(n, k[0] - say); basOk = true; }
        if (basOk && !sonOk && k[1] <= say + u) { r.setEnd(n, k[1] - say); sonOk = true; break; }
        say += u;
    }
    if (!basOk) { r.selectNodeContents(el); r.collapse(false); } else if (!sonOk && son) r.setEnd(son, son.nodeValue.length);
    try { const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); } catch (e) { /* seçim konamadı */ }
}
/* ---- geri al / yinele ---- */
const ntAnlik = el => ({ html: el.innerHTML.replace(/ class="secili"/g, ""), sec: ntSecimKonum(el) });
function ntGecmisSifirla() {
    const el = ntMetinEl();
    clearTimeout(NT.gecmisZ); NT.gecmisZ = null;
    NT.gecmis = el ? [ntAnlik(el)] : []; NT.gecmisNo = 0; NT.gecmisSon = Date.now();
}
/* Şimdiki hal yığına konur (son adımdan farklıysa); yinele adımları düşer */
function ntGecmisIsle() {
    clearTimeout(NT.gecmisZ); NT.gecmisZ = null;
    const el = ntMetinEl();
    if (!el) return;
    const a = ntAnlik(el), ust = NT.gecmis[NT.gecmisNo];
    if (ust && ust.html === a.html) { ust.sec = a.sec || ust.sec; return; }
    NT.gecmis = NT.gecmis.slice(0, NT.gecmisNo + 1);
    NT.gecmis.push(a);
    if (NT.gecmis.length > 200) NT.gecmis.shift();
    NT.gecmisNo = NT.gecmis.length - 1; NT.gecmisSon = Date.now();
}
/* Yazarken: duraklayınca (0,4 saniye) ya da iki saniyede bir adım */
function ntGecmisBekle() {
    if (Date.now() - (NT.gecmisSon || 0) > 2000) { ntGecmisIsle(); return; }
    clearTimeout(NT.gecmisZ);
    NT.gecmisZ = setTimeout(() => { ntGecmisIsle(); ntAracDurum(); }, 400);
}
function ntGeriAl(yon) {
    const el = ntMetinEl();
    if (!el) return;
    ntGecmisIsle();
    const no = NT.gecmisNo + yon;
    if (no < 0 || no >= NT.gecmis.length) { ntAracDurum(); return; }
    NT.gecmisNo = no;
    el.innerHTML = NT.gecmis[no].html;
    NT.seciliGorsel = null; NT.sonSecim = null;
    if (NT.acik) ntGorselBagla(el, NT.acik.id);
    el.focus({ preventScroll: true });
    ntSecimKoy(el, NT.gecmis[no].sec);
    ntIcerikDegisti(true);
    ntAracDurum();
}
/* Yapılacak listesinde her maddenin işareti olur (yeni satırda işaretsiz başlar) */
function ntYapNormalle(el) {
    el.querySelectorAll('ul[data-tur="yap"] > li').forEach(li => { if (li.dataset.tik !== "0" && li.dataset.tik !== "1") li.dataset.tik = "0"; });
}
/* Tarayıcı liste / tablo / ayraç komutlarında bloğu paragrafın İÇİNE koyabiliyor (<p><ul>…</ul></p>): paragraf açılır,
   blok dışarı alınır (imleç yerinde kalır: düğümler taşınır, yeniden yaratılmaz). */
function ntBlokDuzelt(el) {
    el.querySelectorAll("p > ul, p > ol, p > table, p > hr, p > pre, p > blockquote, p > h1, p > h2, p > h3").forEach(b => {
        const pr = b.parentNode;
        if (!pr || pr.tagName !== "P" || !pr.parentNode) return;
        while (pr.firstChild) pr.parentNode.insertBefore(pr.firstChild, pr);
        pr.remove();
    });
    /* (içi tamamen boş, satır sonu da olmayan paragraf görünmez bir artıktır; imleç içinde değilse atılır) */
    const s = window.getSelection(), imlec = s.rangeCount ? s.anchorNode : null;
    el.querySelectorAll("p:empty").forEach(b => { if (b !== imlec && el.childNodes.length > 1) b.remove(); });
}
/* İmlecin olduğu TEK paragrafı listeye çevirir (tur: "ul", "ol", "yap"). Tarayıcının liste komutu yeni listeyi bitişik
   listeyle BİRLEŞTİRİR (madde listesinin altında açılan yapılacak listesi ona karışır); burada liste ayrı kurulur.
   Doner: çevrildi mi (çok paragraflı seçimde false: tarayıcının komutu kullanılır). */
function ntListeYap(tur) {
    const el = ntMetinEl(), s = window.getSelection(), blok = ntYakin("p, h1, h2, h3");
    if (!el || !blok || blok.parentNode !== el || !s.rangeCount || !blok.contains(s.focusNode)) return false;
    const l = document.createElement(tur === "ol" ? "ol" : "ul"), li = document.createElement("li"), konum = ntSecimKonum(el);
    if (tur === "yap") { l.setAttribute("data-tur", "yap"); li.setAttribute("data-tik", "0"); }
    while (blok.firstChild) li.appendChild(blok.firstChild);
    const bos = !li.textContent;
    if (!li.firstChild) li.appendChild(document.createElement("br"));
    l.appendChild(li);
    blok.parentNode.replaceChild(l, blok);
    if (bos) { const r = document.createRange(); r.selectNodeContents(li); r.collapse(true); s.removeAllRanges(); s.addRange(r); } else ntSecimKoy(el, konum);
    return true;
}
function ntIcerikDegisti(gecmissiz) {
    clearTimeout(YRM.isaretZ); YRM.isaretZ = setTimeout(() => { if (YRM.araliklar.length || yrmHedef("not")) ntYorumIsaretle(); }, 400);      /* (yoruma bağlı yazı işaretleri) */
    const el = ntMetinEl();
    if (!el) return;
    if (NT.bul.acik) { clearTimeout(NT.bul.zaman); NT.bul.zaman = setTimeout(() => ntBulTara(true), 200); }      /* (yazı değişti: eşleşmeler yeniden bulunur) */
    if (NT.icAcik) { clearTimeout(NT.icZaman); NT.icZaman = setTimeout(ntIcCiz, 250); }                          /* (başlıklar değişmiş olabilir) */
    ntSinirBak(el);
    ntFormulCiz(el);
    if (el.querySelector(":scope > [data-kat], :scope > [data-kat-gizli]")) ntKatUygula(el);
    ntBlokDuzelt(el);
    ntYapNormalle(el);
    el.classList.toggle("bos", ntBosMu(el));
    if (el.dataset.en === "a4") ntSayfalaBekle();                                                             /* (Word modu: sayfalar yeniden kurulur) */
    if (!gecmissiz) ntGecmisBekle();
    ntDegisti();
    ntKapsamYaz();
}
/* Seçimin içinde olduğu, seçiciye uyan en yakın öğe (düzenleyicinin içinde) */
function ntYakin(secici) {
    const el = ntMetinEl(), s = window.getSelection();
    if (!el || !s.rangeCount || !el.contains(s.anchorNode)) return null;
    let d = s.anchorNode;
    while (d && d !== el) { if (d.nodeType === 1 && d.matches(secici)) return d; d = d.parentNode; }
    return null;
}
/* Seçimdeki yazı parçaları (metin düğümleri, sınırlarından bölünmüş). Seçim sonra parçaların tamamına geri konur. */
function ntParcalar() {
    const el = ntMetinEl(), s = window.getSelection();
    if (!el || !s.rangeCount || s.isCollapsed || !el.contains(s.anchorNode)) return [];
    const r = s.getRangeAt(0), w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), is = [];
    while (w.nextNode()) {
        const n = w.currentNode;
        if (!n.nodeValue || !r.intersectsNode(n)) continue;
        const bas = n === r.startContainer ? r.startOffset : 0, son = n === r.endContainer ? r.endOffset : n.nodeValue.length;
        if (son > bas) is.push([n, bas, son]);
    }
    return is.map(x => { let h = x[0]; if (x[2] < h.nodeValue.length) h.splitText(x[2]); if (x[1] > 0) h = h.splitText(x[1]); return h; });
}
function ntParcaSec(parcalar) {
    if (!parcalar.length) return;
    const r = document.createRange(), son = parcalar[parcalar.length - 1];
    r.setStart(parcalar[0], 0); r.setEnd(son, son.nodeValue.length);
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
}
/* YAZI TİPİ / BOYU / RENGİ: seçili yazıya <span data-…> verir. Seçim yoksa imlecin olduğu yere, bundan sonra yazılacaklar
   için boş bir span açar. deger "": o biçim kalkar (dıştaki bir span aynı biçimi veriyorsa «varsayilan» ile sıfırlanır). */
function ntStil(ad, deger) {
    const el = ntMetinEl(), s = window.getSelection();
    if (!el || !s.rangeCount || !el.contains(s.anchorNode)) return;
    if (s.isCollapsed) {
        if (!deger) return;
        const y = document.createElement("span"), r = s.getRangeAt(0);
        y.setAttribute(ad, deger);
        y.appendChild(document.createTextNode("\u200b"));
        r.insertNode(y);
        const r2 = document.createRange();
        r2.setStart(y.firstChild, 1); r2.collapse(true);
        s.removeAllRanges(); s.addRange(r2);
        return;
    }
    const parcalar = ntParcalar();
    parcalar.forEach(h => {
        const p = h.parentNode, tek = p !== el && p.tagName === "SPAN" && p.childNodes.length === 1;
        const dis = (tek ? p.parentNode : p).closest ? (tek ? p.parentNode : p).closest("span[" + ad + "]") : null;
        const yeni = deger || (dis && el.contains(dis) && dis.getAttribute(ad) !== "varsayilan" ? "varsayilan" : "");
        if (tek) {
            if (yeni) p.setAttribute(ad, yeni); else p.removeAttribute(ad);
            if (!p.attributes.length) { p.parentNode.insertBefore(h, p); p.remove(); }
            return;
        }
        if (!yeni) return;
        const y = document.createElement("span");
        y.setAttribute(ad, yeni);
        p.insertBefore(y, h);
        y.appendChild(h);
    });
    ntParcaSec(parcalar);
}
/* VURGU RENGİ: "" vurguyu kaldırır; "sari" niteliksiz <mark>; diğerleri <mark data-vurgu>. */
function ntVurgu(renk) {
    const el = ntMetinEl(), parcalar = ntParcalar();
    if (!el || !parcalar.length) return;
    const sarili = n => n.parentNode && n.parentNode.closest ? n.parentNode.closest("mark") : null;
    if (!renk) new Set(parcalar.map(sarili).filter(Boolean)).forEach(m => { while (m.firstChild) m.parentNode.insertBefore(m.firstChild, m); m.remove(); });
    else parcalar.forEach(h => {
        let m = sarili(h);
        if (!m || !el.contains(m)) { m = document.createElement("mark"); h.parentNode.insertBefore(m, h); m.appendChild(h); }
        if (renk === "sari") m.removeAttribute("data-vurgu"); else m.setAttribute("data-vurgu", renk);
    });
    ntParcaSec(parcalar.filter(h => el.contains(h)));
}
/* Seçimin değdiği paragraf ve başlıklara nitelik verir (satır aralığı); deger "" ise kaldırır. */
function ntBlokNitelik(ad, deger) {
    const el = ntMetinEl(), s = window.getSelection();
    if (!el || !s.rangeCount || !el.contains(s.anchorNode)) return;
    if (!ntYakin("p, h1, h2, h3, li, td, th, pre, blockquote")) { try { document.execCommand("formatBlock", false, "p"); } catch (e) { /* biçimlenemedi */ } }
    const r = window.getSelection().getRangeAt(0);
    el.querySelectorAll("p, h1, h2, h3").forEach(b => { if (!r.intersectsNode(b)) return; if (deger) b.setAttribute(ad, deger); else b.removeAttribute(ad); });
}
/* GİRİNTİ: paragrafı sağa / sola kaydırır (0 - 6 basamak) */
function ntGirinti(yon) {
    const el = ntMetinEl(), s = window.getSelection();
    if (!el || !s.rangeCount || !el.contains(s.anchorNode)) return;
    if (ntYakin("li")) { try { document.execCommand(yon > 0 ? "indent" : "outdent"); } catch (e) { /* uygulanamadı */ } return; }
    if (!ntYakin("p, h1, h2, h3, td, th, pre, blockquote")) { try { document.execCommand("formatBlock", false, "p"); } catch (e) { /* biçimlenemedi */ } }
    const r = window.getSelection().getRangeAt(0);
    el.querySelectorAll("p, h1, h2, h3").forEach(b => {
        if (!r.intersectsNode(b)) return;
        const g = Math.max(0, Math.min(6, (Number(b.dataset.girinti) || 0) + yon));
        if (g) b.setAttribute("data-girinti", String(g)); else b.removeAttribute("data-girinti");
    });
}
/* Renk seçenekleri: yazının üstünde yüzen satır (yazı rengi / vurgu rengi); seçince hemen uygulanır */
function ntPaletCiz() {
    const kap = ntEl(".nt-renk-form");
    if (!kap) return;
    kap.textContent = "";
    kap.hidden = !NT.palet;
    ["renk", "vurgu"].forEach(k => { const b = ntEl(".nt-ab-" + k); if (b) b.setAttribute("aria-expanded", NT.palet === k ? "true" : "false"); });
    if (!NT.palet) return;
    const vurgu = NT.palet === "vurgu";
    kap.appendChild(elYap("b", "", vurgu ? "Vurgu rengi" : "Yazı rengi"));
    (vurgu ? NT_VURGU : NT_RENK).forEach(x => {
        const b = elYap("button", "gl-cip gl-cip-tik nt-renk-cip nt-renk-" + (x[0] || "yok"), "");
        b.type = "button"; b.dataset.renk = x[0]; b.dataset.tur = NT.palet;
        b.append(elYap("span", "nt-renk-nokta", ""), document.createTextNode(x[1]));
        b.addEventListener("mousedown", e => e.preventDefault());
        b.onclick = () => { const tur = NT.palet; NT.palet = ""; ntPaletCiz(); ntSecimUygula(() => { if (tur === "vurgu") ntVurgu(x[0]); else ntStil("data-renk", x[0]); }); };
        kap.appendChild(b);
    });
    kap.appendChild(gpDugme("Vazgeç", "nt-renk-vazgec", () => { NT.palet = ""; ntPaletCiz(); }));
}
/* Yazıdaki son seçimi geri koyar ve işlemi bir geri alma adımı olarak uygular (açılır liste / renk satırı seçimi kaydırır) */
function ntSecimUygula(islem) {
    const el = ntMetinEl();
    if (!el) return;
    el.focus({ preventScroll: true });
    const r = NT.sonSecim || NT.imlec;
    if (r && el.contains(r.commonAncestorContainer)) { const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); }
    ntGecmisIsle();
    islem();
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
function ntHiza(deger) {
    const el = ntMetinEl(), s = window.getSelection();
    if (!el || !s.rangeCount || !el.contains(s.anchorNode)) return;
    if (!ntYakin("p, h1, h2, h3, li, td, th, pre, blockquote")) { try { document.execCommand("formatBlock", false, "p"); } catch (e) { /* biçimlenemedi */ } }
    const r = window.getSelection().getRangeAt(0);
    el.querySelectorAll("p, h1, h2, h3").forEach(b => { if (!r.intersectsNode(b)) return; if (deger === "sol") b.removeAttribute("data-hiza"); else b.setAttribute("data-hiza", deger); });
}
/* Tablo işlemleri: imlecin olduğu hücreye göre */
/* ---- TABLO: satır / sütun işlemleri ve hücre BİRLEŞTİRME. Birleşik hücre colspan / rowspan ile tutulur; bütün işlemler
   tablonun IZGARASI üzerinden yapılır (ntTabloIzgara): bir hücre birden çok satır / sütun kaplasa da doğru yer bulunur. ---- */
/* Izgara: g[satır][sütun] = o yeri kaplayan hücre; yer: hücre -> { r, c (başladığı satır / sütun), cs, rs (kapladığı sütun / satır) }. */
function ntTabloIzgara(tablo) {
    const g = [], yer = new Map();
    let en = 0;
    [...tablo.rows].forEach((sr, r) => { g[r] = g[r] || []; let c = 0;
        [...sr.cells].forEach(h => { while (g[r][c]) c++;
            const cs = Math.max(1, h.colSpan || 1), rs = Math.max(1, h.rowSpan || 1);
            yer.set(h, { r: r, c: c, cs: cs, rs: rs });
            for (let i = 0; i < rs; i++) { g[r + i] = g[r + i] || []; for (let j = 0; j < cs; j++) g[r + i][c + j] = h; }
            c += cs; en = Math.max(en, c); }); });
    return { g: g, yer: yer, en: en };
}
const ntHucreBos = h => !h.textContent.trim() && !h.querySelector("img, hr, table");
const ntYeniHucre = etiket => { const y = document.createElement(etiket === "TH" ? "th" : "td"); y.appendChild(document.createElement("br")); return y; };
function ntKaplamaYaz(h, cs, rs) { if (cs > 1) h.setAttribute("colspan", String(cs)); else h.removeAttribute("colspan"); if (rs > 1) h.setAttribute("rowspan", String(rs)); else h.removeAttribute("rowspan"); }
/* Hücreyi «r» satırına, ızgaradaki «c» sütununa gelecek yere koyar (o satırda BAŞLAYAN, sütunu c ya da sonrası olan ilk hücrenin önüne). */
function ntHucreKoy(tablo, iz, r, c, y) {
    const sr = tablo.rows[r];
    if (!sr) return;
    sr.insertBefore(y, [...sr.cells].find(x => { const q = iz.yer.get(x); return q && q.r === r && q.c >= c; }) || null);
}
/* Hücresi kalmayan satır kaldırılır (o satırı kaplayan birleşik hücreler bir satır kısalır). */
function ntTabloDuzelt(tablo) {
    for (let guard = 0; guard < 200; guard++) {
        const bos = [...tablo.rows].findIndex(sr => !sr.cells.length);
        if (bos === -1) break;
        const iz = ntTabloIzgara(tablo);
        new Set(iz.g[bos] || []).forEach(x => { if (x) { const q = iz.yer.get(x); ntKaplamaYaz(x, q.cs, q.rs - 1); } });
        tablo.rows[bos].remove();
    }
    if (!tablo.rows.length) tablo.remove();
}
/* İmlecin olduğu hücre, sağındaki ("sag") ya da altındaki ("alt") hücreyle birleşebilir mi? Birleşecek hücreyi döner (yoksa null):
   komşu aynı satırda / sütunda başlamalı ve aynı yükseklikte / genişlikte olmalıdır (dikdörtgen bozulmaz). */
function ntBirlesecek(h, yon) {
    const tablo = h && h.closest("table");
    if (!tablo) return null;
    const iz = ntTabloIzgara(tablo), p = iz.yer.get(h);
    if (!p) return null;
    const n = yon === "sag" ? (iz.g[p.r] || [])[p.c + p.cs] : (iz.g[p.r + p.rs] || [])[p.c], q = n && n !== h ? iz.yer.get(n) : null;
    if (!q) return null;
    if (yon === "sag" ? q.r === p.r && q.rs === p.rs && q.c === p.c + p.cs && p.cs + q.cs <= NT_BIRLESIM_EN_COK : q.c === p.c && q.cs === p.cs && q.r === p.r + p.rs && p.rs + q.rs <= NT_BIRLESIM_EN_COK) return n;
    return null;
}
/* ---- TABLO: satır / sütun ekleme ve silme, ızgaradaki YERE göre (imleçten bağımsız: kenar denetimleri ve araç çubuğu
   aynı işlevleri kullanır). Araya giren birleşik hücreler uzar / kısalır. ---- */
const NT_TABLO_EN_COK = { satir: 200, sutun: 20 };
const NT_TABLO_SINIR_YAZI = "Bir tablo en çok " + NT_TABLO_EN_COK.satir + " satır ve " + NT_TABLO_EN_COK.sutun + " sütun alır.";
/* R: yeni satırın ızgaradaki yeri (0 … satır sayısı; satır sayısı = sona ekle). Döner: eklenen satır (eklenemediyse null). */
function ntTabloSatirEkle(tablo, R) {
    const iz = ntTabloIzgara(tablo), n = tablo.rows.length, y = document.createElement("tr"), uzayan = new Set();
    if (!n || n >= NT_TABLO_EN_COK.satir) return null;
    R = Math.max(0, Math.min(n, R));
    for (let c = 0; c < iz.en; c++) { const ust = R > 0 ? (iz.g[R - 1] || [])[c] : null, q = ust ? iz.yer.get(ust) : null;
        if (q && q.r + q.rs > R) { if (!uzayan.has(ust)) { uzayan.add(ust); ntKaplamaYaz(ust, q.cs, q.rs + 1); } }       /* araya giren birleşik hücre bir satır uzar */
        else y.appendChild(ntYeniHucre("TD")); }
    if (R >= n) { const son = tablo.rows[n - 1]; son.parentNode.insertBefore(y, son.nextSibling); }
    else tablo.rows[R].parentNode.insertBefore(y, tablo.rows[R]);
    return y;
}
/* C: yeni sütunun ızgaradaki yeri (0 … sütun sayısı). Döner: eklendi mi. */
function ntTabloSutunEkle(tablo, C) {
    const iz = ntTabloIzgara(tablo), genisleyen = new Set();
    if (!tablo.rows.length || iz.en >= NT_TABLO_EN_COK.sutun) return false;
    C = Math.max(0, Math.min(iz.en, C));
    for (let r = 0; r < tablo.rows.length; r++) { const sol = C > 0 ? (iz.g[r] || [])[C - 1] : null, sag = (iz.g[r] || [])[C] || null;
        if (sol && sol === sag) { if (!genisleyen.has(sol)) { genisleyen.add(sol); const q = iz.yer.get(sol); ntKaplamaYaz(sol, q.cs + 1, q.rs); } }      /* araya giren birleşik hücre bir sütun genişler */
        else { const ornek = sol || sag; ntHucreKoy(tablo, iz, r, C, ntYeniHucre(ornek ? ornek.tagName : "TD")); } }
    return true;
}
function ntTabloSatirSil(tablo, R) {
    if (tablo.rows.length <= 1) { tablo.remove(); return; }
    const iz = ntTabloIzgara(tablo);
    new Set(iz.g[R] || []).forEach(x => { if (!x) return; const q = iz.yer.get(x);
        if (q.r < R) ntKaplamaYaz(x, q.cs, q.rs - 1);                                    /* üstten gelen birleşik hücre: bir satır kısalır */
        else if (q.rs > 1) { ntKaplamaYaz(x, q.cs, q.rs - 1); ntHucreKoy(tablo, iz, R + 1, q.c + 1, x); } });      /* aşağı uzanan hücre: alt satıra iner */
    tablo.rows[R].remove();
    ntTabloDuzelt(tablo);
}
function ntTabloSutunSil(tablo, C) {
    const iz = ntTabloIzgara(tablo), gorulen = new Set();
    if (iz.en <= 1) { tablo.remove(); return; }
    iz.g.forEach(sr => { const x = sr && sr[C]; if (!x || gorulen.has(x)) return; gorulen.add(x); const q = iz.yer.get(x);
        if (q.cs > 1) ntKaplamaYaz(x, q.cs - 1, q.rs); else x.remove(); });
    ntTabloDuzelt(tablo);
}
/* Satır / sütun BOŞ mu (o satırda / sütunda BAŞLAYAN hücrelerin hepsi boş)? Sürükleyerek küçültürken yalnız boş olanlar kalkar. */
const ntSatirBosMu = (tablo, R) => { const iz = ntTabloIzgara(tablo); return [...new Set(iz.g[R] || [])].every(x => !x || iz.yer.get(x).r < R || ntHucreBos(x)); };
const ntSutunBosMu = (tablo, C) => { const iz = ntTabloIzgara(tablo); return iz.g.every(sr => { const x = sr && sr[C]; return !x || iz.yer.get(x).c < C || ntHucreBos(x); }); };
function ntTablo(islem) {
    const h = ntYakin("td, th");
    if (!h) return;
    const tablo = h.closest("table"), iz = ntTabloIzgara(tablo), p = iz.yer.get(h);
    if (!p) return;
    ntGecmisIsle();
    if (islem === "satir") { if (!ntTabloSatirEkle(tablo, p.r + p.rs)) { NT.aracHata = NT_TABLO_SINIR_YAZI; ntAracBilgi(); } }            /* hücrenin (son) satırının ALTINA */
    else if (islem === "sutun") { if (!ntTabloSutunEkle(tablo, p.c + p.cs)) { NT.aracHata = NT_TABLO_SINIR_YAZI; ntAracBilgi(); } }       /* hücrenin (son) sütununun SAĞINA */
    else if (islem === "satirsil") ntTabloSatirSil(tablo, p.r);
    else if (islem === "sutunsil") ntTabloSutunSil(tablo, p.c);
    else if (islem === "birsag" || islem === "biralt") {
        /* birleştirme: komşunun içeriği bu hücreye taşınır (ikisi de doluysa araya satır sonu), komşu kaldırılır */
        const n = ntBirlesecek(h, islem === "birsag" ? "sag" : "alt");
        if (n) { const q = iz.yer.get(n);
            if (!ntHucreBos(n)) { if (ntHucreBos(h)) h.textContent = ""; else h.appendChild(document.createElement("br")); while (n.firstChild) h.appendChild(n.firstChild); }
            n.remove();
            ntKaplamaYaz(h, islem === "birsag" ? p.cs + q.cs : p.cs, islem === "biralt" ? p.rs + q.rs : p.rs);
            ntTabloDuzelt(tablo);
            if (h.isConnected) { const r = document.createRange(); r.selectNodeContents(h); r.collapse(false); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); } }
    } else if (islem === "ayir") {
        /* ayırma: hücre tek hücreye iner; kapladığı öteki yerlere boş hücreler konur (içerik ilk hücrede kalır) */
        if (p.cs > 1 || p.rs > 1) {
            ntKaplamaYaz(h, 1, 1);
            for (let i = 0; i < p.rs; i++) for (let j = i ? 0 : 1; j < p.cs; j++) ntHucreKoy(tablo, iz, p.r + i, p.c + p.cs, ntYeniHucre(h.tagName));
        }
    } else if (islem === "sil") tablo.remove();
    else if (islem === "siraart" || islem === "siraazal" || islem === "toplam") {
        /* SIRALAMA ve TOPLAM yalnız düz tabloda (birleştirilmiş hücre yokken) çalışır: satır taşınınca birleşimler bozulurdu */
        if ([...iz.yer.values()].some(q => q.cs > 1 || q.rs > 1)) { NT.aracHata = "Birleştirilmiş hücresi olan tablo sıralanamaz ve toplanamaz; önce «Hücreyi Ayır» ile hücreleri ayırın."; ntAracBilgi(); return; }
        NT.aracHata = ""; ntAracBilgi();
        const satirlar = [...tablo.rows], baslik = satirlar.findIndex(r => ![...r.cells].every(c => c.tagName === "TH")), ilk = baslik === -1 ? satirlar.length : baslik;
        const yazi = c => String(c ? c.innerText : "").replace(/\u00a0/g, " ").trim();
        const toplamMi = r => !!r && yazi(r.cells[0]) === "Toplam";
        const son = satirlar.length > ilk && toplamMi(satirlar[satirlar.length - 1]) ? satirlar[satirlar.length - 1] : null;
        const govde = satirlar.slice(ilk, son ? -1 : undefined);
        if (islem === "toplam") {
            /* TOPLAM SATIRI: her SAYI sütununun toplamı KODLA hesaplanır (ondalık basamak sayısı sütundaki en uzun ondalık kadar);
               sayı olmayan sütun boş kalır, ilk hücreye «Toplam» yazılır. Satır varsa güncellenir. */
            if (!govde.length) return;
            const y = son || document.createElement("tr");
            y.textContent = "";
            for (let c = 0; c < iz.en; c++) { const hucre = ntYeniHucre("TD"), degerler = govde.map(r => yazi(r.cells[c])).filter(Boolean), sayilar = degerler.map(ntSayiOku);
                let ic = "";
                if (degerler.length && sayilar.every(v => v !== null)) { const basamak = Math.max.apply(null, sayilar.map(v => v.basamak)), kat = Math.pow(10, basamak);
                    ic = (sayilar.reduce((t, v) => t + Math.round(v.deger * kat), 0) / kat).toLocaleString("tr-TR", { minimumFractionDigits: basamak, maximumFractionDigits: basamak }); }
                if (c === 0 && !ic) ic = "Toplam";
                if (ic) { const k = document.createElement("strong"); k.textContent = ic; hucre.textContent = ""; hucre.appendChild(k); }
                y.appendChild(hucre); }
            if (!son) govde[govde.length - 1].after(y);
        } else {
            /* SIRALAMA: imlecin sütununa göre; başlık satırları (th) üstte, «Toplam» satırı altta kalır. Sütunun dolu hücrelerinin
               hepsi sayıysa sayıya göre, değilse Türkçe alfabeye göre; boş hücreli satırlar sona gider. Eşit satırların sırası korunur. */
            if (p.r < ilk || govde.length < 2) return;
            const anahtar = govde.map((r, i) => { const t = yazi(r.cells[p.c]); return { r: r, i: i, t: t, v: ntSayiOku(t) }; }), sayisal = anahtar.filter(a => a.t).every(a => a.v !== null), yon = islem === "siraart" ? 1 : -1;
            anahtar.sort((a, b) => (!a.t) - (!b.t) || (a.t && b.t ? yon * (sayisal ? a.v.deger - b.v.deger : a.t.localeCompare(b.t, "tr", { numeric: true, sensitivity: "base" })) : 0) || a.i - b.i);
            const yer = govde[0].parentNode, isaret = document.createComment("sira");
            yer.insertBefore(isaret, govde[0]);
            anahtar.forEach(a => yer.insertBefore(a.r, isaret));
            isaret.remove();
        }
    }
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* Hücredeki yazı sayı mı (Türkçe yazım: binlik nokta, ondalık virgül; başta / sonda % olabilir)? {deger, basamak} ya da null. */
function ntSayiOku(t) {
    const s_ = String(t || "").replace(/\u00a0/g, " ").trim().replace(/^%\s*|\s*%$/g, ""), m = /^([+-]?)(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/.exec(s_);
    return m ? { deger: parseFloat(m[1] + m[2].replace(/\./g, "") + (m[3] ? "." + m[3] : "")), basamak: m[3] ? m[3].length : 0 } : null;
}
/* Bağlantı: adres yazının üstünde yüzen satırda yazılır (tarayıcının sorma penceresi kullanılmaz) */
/* Bağlantıyı aç: web adresi yeni sekmede; İÇ BAĞLANTI (amp:not / amp:tahta) uygulamanın içinde o notu / tahtayı açar. */
function ntBagAc(adres) {
    const m = NT_IC_BAG.exec(adres || "");
    if (!m) { window.open(adres, "_blank", "noopener"); return; }
    if (m[1].toLowerCase() === "tahta") { ntBirak().then(() => ntTahtayaGit(m[2])); return; }
    /* (kendi notum değilse ve ortak alanda varsa salt okunur açılır; ortak notun içindeki bağlantı sahibinin notunu gösterir) */
    const ortak = !NT.notlar.some(n => n.id === m[2]) ? (NT.ortak || []).find(n => n.id === m[2]) || (NT.ortakAcik ? { sahip: NT.ortakAcik.sahip, id: m[2] } : null) : null;
    if (ortak) ntOrtakAc(ortak.sahip, ortak.id); else ntAc(m[2]);
}
function ntBagUygula(adres, yazi) {
    const el = ntMetinEl();
    if (!el) return;
    const r = NT.bagAralik;
    NT.baglanti = false; NT.bagAralik = null;
    el.focus({ preventScroll: true });
    if (r && el.contains(r.commonAncestorContainer)) { const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); }
    ntGecmisIsle();
    if (adres === null) { try { document.execCommand("unlink"); } catch (e) { /* kaldırılamadı */ } }
    else {
        let a = String(adres || "").trim();
        if (a && !/^[a-z][a-z0-9+.-]*:/i.test(a)) a = "https://" + a;
        if (!NT_BAG.test(a)) { NT.baglanti = true; NT.bagAralik = r; NT.bagHata = "Adres http://, https:// ya da mailto: ile başlamalı."; ntBagCiz(); return; }
        const s = window.getSelection();
        if (s.isCollapsed) { const y = document.createElement("a"); y.setAttribute("href", a); y.textContent = yazi || a; if (s.rangeCount) s.getRangeAt(0).insertNode(y); else el.appendChild(y); }
        else { try { document.execCommand("createLink", false, a); } catch (e) { /* eklenemedi */ } }
        el.querySelectorAll("a").forEach(y => { y.setAttribute("target", "_blank"); y.setAttribute("rel", "noopener noreferrer"); });
    }
    NT.bagHata = "";
    ntBagCiz(); ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
function ntBagCiz() {
    const kap = ntEl(".nt-bag-form");
    if (!kap) return;
    kap.textContent = "";
    kap.hidden = !NT.baglanti;
    const dg = ntEl(".nt-ab-bag");
    if (dg) dg.setAttribute("aria-expanded", NT.baglanti ? "true" : "false");
    if (!NT.baglanti) return;
    const var_ = NT.bagAralik && (n => { let d = n; while (d && d.nodeType !== 1) d = d.parentNode; return d && d.closest ? d.closest("a") : null; })(NT.bagAralik.startContainer);
    const giris = document.createElement("input");
    giris.type = "url"; giris.className = "nt-bag-giris"; giris.placeholder = "https://"; giris.maxLength = 2000; giris.value = var_ ? var_.getAttribute("href") || "" : "";
    giris.setAttribute("aria-label", "Bağlantının adresi");
    giris.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); ntBagUygula(giris.value); } else if (e.key === "Escape") { e.preventDefault(); NT.baglanti = false; NT.bagHata = ""; ntBagCiz(); } };
    kap.append(elYap("b", "", "Bağlantı"), giris, gpDugme("Ekle", "nt-bag-ekle gp-ana-btn", () => ntBagUygula(giris.value)));
    if (var_) kap.appendChild(gpDugme("Kaldır", "nt-bag-kaldir", () => ntBagUygula(null), "Bağlantıyı kaldır (yazı kalır)"));
    if (var_ && NT_BAG.test(var_.getAttribute("href") || "")) kap.appendChild(gpDugme("Aç", "nt-bag-ac", () => { const h_ = var_.getAttribute("href"); NT.baglanti = false; ntBagCiz(); ntBagAc(h_); }, "Bağlantının gösterdiği yeri aç (yazıda Ctrl + tıklama da açar)"));
    /* NOTA BAĞLA: seçili yazı (ya da notun adı) başka bir nota bağlanır; bağlantıya Ctrl ile tıklayınca o not açılır */
    const nb = gpDugme("Nota Bağla", "nt-bag-not", () => { NT.bagNotAcik = !NT.bagNotAcik; ntBagCiz(); }, "Seçili yazıyı başka bir notunuza bağla");
    nb.setAttribute("aria-pressed", NT.bagNotAcik ? "true" : "false"); kap.appendChild(nb);
    kap.appendChild(gpDugme("Vazgeç", "nt-bag-vazgec", () => { NT.baglanti = false; NT.bagHata = ""; NT.bagNotAcik = false; ntBagCiz(); }));
    if (NT.bagHata) kap.appendChild(elYap("span", "nt-arac-hata", NT.bagHata));
    if (NT.bagNotAcik) { const liste = elYap("div", "nt-bag-notlar"), oteki = NT.notlar.filter(n => !NT.acik || n.id !== NT.acik.id).slice(0, 60);
        if (!oteki.length) liste.appendChild(elYap("span", "kts-cip gri", "Başka not yok"));
        oteki.forEach(n => { const c = elYap("button", "gl-cip gl-cip-tik nt-bag-not-sec", n.ad); c.type = "button"; c.title = "«" + n.ad + "» notuna bağla"; c.addEventListener("mousedown", e => e.preventDefault());
            c.onclick = () => { NT.bagNotAcik = false; ntBagUygula("amp:not/" + n.id, n.ad); }; liste.appendChild(c); });
        kap.appendChild(liste); }
    giris.value = var_ && NT_IC_BAG.test(var_.getAttribute("href") || "") ? "" : giris.value;       /* (iç bağlantının adresi kutuda gösterilmez) */
    giris.focus();
}
/* ---- görsel ---- */
function ntGorselHazirla(dosya) {
    return new Promise((coz, red) => {
        const oku = new FileReader();
        oku.onerror = () => red(new Error("okunamadı"));
        oku.onload = () => {
            const veri = String(oku.result || "");
            if (dosya.type === "image/gif" || dosya.size <= 900000) { coz(veri); return; }      /* küçük görsel ve GIF olduğu gibi */
            const g = new Image();
            g.onerror = () => coz(veri);
            g.onload = () => {
                try {
                    const o = Math.min(1, 1800 / Math.max(g.naturalWidth, g.naturalHeight)), c = document.createElement("canvas");
                    c.width = Math.max(1, Math.round(g.naturalWidth * o)); c.height = Math.max(1, Math.round(g.naturalHeight * o));
                    const x = c.getContext("2d");
                    x.fillStyle = "#ffffff"; x.fillRect(0, 0, c.width, c.height);         /* (JPEG'de saydam yer siyah çıkmasın) */
                    x.drawImage(g, 0, 0, c.width, c.height);
                    const kucuk = c.toDataURL("image/jpeg", 0.86);
                    coz(kucuk.length < veri.length ? kucuk : veri);
                } catch (e) { coz(veri); }
            };
            g.src = veri;
        };
        oku.readAsDataURL(dosya);
    });
}
function ntGorselYukle(dosya) {
    const a = NT.acik, el = ntMetinEl();
    if (!a || !el || !dosya) return Promise.resolve();
    if (!/^image\/(png|jpeg|gif|webp)$/.test(dosya.type || "")) { NT.aracHata = "Bu dosya eklenemedi: yalnız PNG, JPEG, GIF ve WebP görseller eklenir."; ntAracBilgi(); return Promise.resolve(); }
    const yer = NT.imlec && el.contains(NT.imlec.commonAncestorContainer) ? NT.imlec.cloneRange() : null;
    NT.gorselIs = (NT.gorselIs || 0) + 1; NT.aracHata = "";
    ntAracBilgi();
    /* (önce bekleyen kayıt biter: görselin kayıttaki satırı ile notun kaydı çakışmasın) */
    return ntBirak().then(() => ntGorselHazirla(dosya)).then(veri => ntIstek("gorsel_ekle", { id: a.id, veri: veri })).then(j => {
        NT.gorselIs--;
        if (!NT.acik || NT.acik.id !== a.id) return;
        if (!j.tamam || !j.gorsel) { NT.aracHata = "Görsel eklenemedi: " + (j.hata || "sunucu cevap vermedi."); ntAracBilgi(); return; }
        const el2 = ntMetinEl();
        if (!el2) return;
        ntGecmisIsle();
        const g = document.createElement("img");
        g.setAttribute("data-gorsel", j.gorsel.id);
        if (yer && el2.contains(yer.commonAncestorContainer)) {
            yer.collapse(false);
            /* (imleç bir bağlantının içindeyse görsel bağlantının DIŞINA, hemen sonrasına konur) */
            let d = yer.startContainer;
            while (d && d !== el2) { if (d.nodeType === 1 && d.tagName === "A") { yer.setStartAfter(d); yer.collapse(true); break; } d = d.parentNode; }
            yer.insertNode(g);
        } else el2.appendChild(g);
        ntGorselBagla(el2, a.id);
        ntIcerikDegisti(true); ntGecmisIsle(); ntAracBilgi(); ntAracDurum();
    }).catch(() => { NT.gorselIs--; NT.aracHata = "Görsel okunamadı."; ntAracBilgi(); });
}
/* Yükleme durumu ve hata (yazının üstünde yüzer) */
function ntAracBilgi() {
    const kap = ntEl(".nt-arac-bilgi");
    if (!kap) return;
    kap.textContent = "";
    kap.hidden = !(NT.gorselIs > 0 || NT.aracHata);
    if (NT.gorselIs > 0) kap.appendChild(elYap("span", "kts-cip mavi nt-gorsel-is", "Görsel yükleniyor"));
    if (NT.aracHata) kap.append(elYap("span", "nt-arac-hata", NT.aracHata), gpDugme("Kapat", "nt-arac-hata-kapat", () => { NT.aracHata = ""; ntAracBilgi(); }));
}
/* ---- komutlar ---- */
function ntKomut(k) {
    const el = ntMetinEl();
    if (!el) return;
    if (k === "geri" || k === "ileri") { ntGeriAl(k === "geri" ? -1 : 1); return; }
    if (k === "gorsel") { const d = ntEl(".nt-dosya"); if (d) d.click(); return; }
    if (k === "tahta") { ntTahtaFormAc(); return; }
    if (k === "calisma") { ntCalismaOzeti(); return; }
    if (k === "yapiskan") { ntYapiskanEkle(); return; }
    if (k === "sayfasonu") { ntSayfaSonu(); return; }
    if (k === "formul") { ntFormulAc(null); return; }
    if (k === "bul") { if (NT.bul.acik) ntBulKapat(); else ntBulAc(); return; }
    if (k === "renk" || k === "vurgu") { NT.palet = NT.palet === k ? "" : k; ntPaletCiz(); return; }
    if (k === "bag") {
        const s0 = window.getSelection();
        NT.bagAralik = s0.rangeCount && el.contains(s0.anchorNode) ? s0.getRangeAt(0).cloneRange() : null;
        NT.baglanti = !NT.baglanti; NT.bagHata = "";
        ntBagCiz();
        return;
    }
    el.focus({ preventScroll: true });
    ntGecmisIsle();
    const ex = (c, v) => { try { document.execCommand(c, false, v); } catch (e) { /* tarayıcı uygulayamadı */ } };
    if (k === "kalin") ex("bold");
    else if (k === "italik") ex("italic");
    else if (k === "alti") ex("underline");
    else if (k === "ustu") ex("strikeThrough");
    else if (k === "ust") ex("superscript");
    else if (k === "alt") ex("subscript");
    else if (k === "girintiart" || k === "girintiaz") ntGirinti(k === "girintiart" ? 1 : -1);
    else if (k === "metin") { if (ntYakin("blockquote:not([data-not])")) ex("outdent"); ex("formatBlock", "p"); }
    else if (k === "b1" || k === "b2" || k === "b3") { const h = "h" + k[1]; ex("formatBlock", ntYakin(h) ? "p" : h); }
    else if (k === "alinti") { if (ntYakin("blockquote[data-not]")) { /* yapışkan notun içinde alıntı kurulmaz */ } else if (ntYakin("blockquote")) ex("outdent"); else ex("formatBlock", "blockquote"); }
    else if (k === "kod") ex("formatBlock", ntYakin("pre") ? "p" : "pre");
    else if (k === "numara") { if (ntYakin("ul, ol") || !ntListeYap("ol")) ex("insertOrderedList"); }
    else if (k === "madde") {
        const l = ntYakin("ul, ol");
        if (l && l.dataset.tur === "yap") { l.removeAttribute("data-tur"); [...l.children].forEach(x => x.removeAttribute("data-tik")); }
        else if (l || !ntListeYap("ul")) ex("insertUnorderedList");
    } else if (k === "yap") {
        let l = ntYakin("ul, ol");
        if (l && l.dataset.tur === "yap") ex("insertUnorderedList");                      /* yapılacak listesinde: listeden çıkar */
        else if (l && l.tagName === "UL") l.dataset.tur = "yap";                          /* madde listesi yapılacak listesine döner */
        else {
            if (l) ex("insertOrderedList");                                               /* numaralı listeden çık, sonra kur */
            if (!ntListeYap("yap")) { ex("insertUnorderedList"); l = ntYakin("ul"); if (l) l.dataset.tur = "yap"; }
        }
    } else if (k === "ayrac") ex("insertHorizontalRule");
    else if (k === "sol" || k === "orta" || k === "sag" || k === "iki") ntHiza(k);
    else if (k === "temizle") { ex("removeFormat"); if (ntYakin("mark") || !window.getSelection().isCollapsed) { const s1 = window.getSelection(); if (!s1.isCollapsed) { const r1 = s1.getRangeAt(0); el.querySelectorAll("mark").forEach(m => { if (r1.intersectsNode(m)) { while (m.firstChild) m.parentNode.insertBefore(m.firstChild, m); m.remove(); } }); } } }
    else if (k === "tarih" || k === "saat") {           /* bugünün tarihi (gün.ay.yıl) / tarih ve saat: düz yazı olarak imlecin olduğu yere */
        const z = new Date(), i2 = v => String(v).padStart(2, "0"), t = i2(z.getDate()) + "." + i2(z.getMonth() + 1) + "." + z.getFullYear() + (k === "saat" ? " " + i2(z.getHours()) + ":" + i2(z.getMinutes()) : "");
        ex("insertText", t);
    } else if (k === "tablo") {
        const hucre = t => "<" + t + "><br></" + t + ">", satir = t => "<tr>" + hucre(t).repeat(3) + "</tr>";
        ex("insertHTML", "<table><tbody>" + satir("th") + satir("td") + satir("td") + "</tbody></table><p><br></p>");
    }
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* Satır başı kısayolları (boşluğa basınca): «# » başlık, «- » madde, «1. » numara, «[] » yapılacak, «> » alıntı */
function ntKisayol(el) {
    const s = window.getSelection();
    if (!s.rangeCount || !s.isCollapsed) return;
    const n = s.anchorNode;
    if (!n || n.nodeType !== 3 || n.previousSibling) return;
    const blok = n.parentNode;
    if (blok !== el && !(blok.parentNode === el && (blok.tagName === "P" || blok.tagName === "DIV"))) return;
    const on = n.nodeValue.slice(0, s.anchorOffset).replace(/\u00a0/g, " ");
    const k = { "# ": "b1", "## ": "b2", "### ": "b3", "- ": "madde", "* ": "madde", "1. ": "numara", "[] ": "yap", "[ ] ": "yap", "> ": "alinti" }[on];
    if (!k) return;
    ntGecmisIsle();
    const r = document.createRange();
    r.setStart(n, 0); r.setEnd(n, s.anchorOffset); r.deleteContents();
    if (blok !== el && !blok.textContent && !blok.querySelector("br")) blok.appendChild(document.createElement("br"));
    const r2 = document.createRange();
    r2.selectNodeContents(blok === el ? n : blok); r2.collapse(true);
    s.removeAllRanges(); s.addRange(r2);
    ntKomut(k);
}
/* ---- araç çubuğu ---- */
const NT_SIMGE = {
    geri: '<path d="M3 7v6h6"/><path d="M21 17a9 9 0 0 0-15-6.7L3 13"/>', ileri: '<path d="M21 7v6h-6"/><path d="M3 17a9 9 0 0 1 15-6.7L21 13"/>',
    vurgu: '<path d="m9 11 6-6 4 4-6 6z"/><path d="m9 11-3 3 4 4 3-3"/><path d="M4 21h9"/>',
    madde: '<path d="M9 6h12M9 12h12M9 18h12"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    numara: '<path d="M10 6h11M10 12h11M10 18h11"/><path d="M4 4v4M3 8h2M3 13h2.5L3 17h3"/>',
    yap: '<rect x="3" y="4" width="6" height="6" rx="1"/><path d="m3.5 16.5 2 2 3.5-4"/><path d="M13 7h8M13 17h8"/>',
    alinti: '<path d="M4 7h5v5a5 5 0 0 1-4 5"/><path d="M14 7h5v5a5 5 0 0 1-4 5"/>', kod: '<path d="m8 8-4 4 4 4M16 8l4 4-4 4M13.5 6l-3 12"/>',
    ayrac: '<path d="M3 12h18"/><path d="M7 6h10M7 18h10" opacity=".45"/>',
    sol: '<path d="M4 6h16M4 10h10M4 14h16M4 18h10"/>', orta: '<path d="M4 6h16M7 10h10M4 14h16M7 18h10"/>', sag: '<path d="M4 6h16M10 10h10M4 14h16M10 18h10"/>',
    bag: '<path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1"/><path d="M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"/>',
    tablo: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M9 4v16M15 4v16"/>',
    yapiskan: '<path d="M4 4h16v10l-6 6H4z"/><path d="M20 14h-6v6"/>',
    calisma: '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8l1.5 1.5L12 7M14 8.5h3M8 13l1.5 1.5L12 12M14 13.5h3M8 18h9"/>',
    gorsel: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 16-5-5-8 8"/>',
    temizle: '<path d="M5 6h11M10.5 6v12M8 18h5"/><path d="m15.5 13.5 5 5m0-5-5 5"/>',
    iki: '<path d="M4 6h16M4 10h16M4 14h16M4 18h16"/>',
    bul: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>',
    tahta: '<rect x="3" y="4" width="8" height="6" rx="1"/><rect x="13" y="14" width="8" height="6" rx="1"/><path d="M7 10v5a2 2 0 0 0 2 2h4"/>',
    formul: '<path d="M4 12h2.5l3 7 4-15H20"/><path d="m14 11 5 6m0-6-5 6"/>',
    sayfasonu: '<path d="M6 3h12v6M6 3v6M18 15v6H6v-6"/><path d="M3 12h3M9 12h2M13 12h2M18 12h3"/>',
    altsayfa: '<path d="M5 3h9l5 5v13H5z"/><path d="M14 3v5h5M12 12v6M9 15h6"/>', sayfabag: '<path d="M5 3h9l5 5v13H5z"/><path d="M14 3v5h5"/><path d="M9 16h6m-2.5-2.5L15 16l-2.5 2.5"/>',
    zoomaz: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4M8 11h6"/>', zoomart: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4M8 11h6M11 8v6"/>',
    yuz: '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M9 9v6M13 10.5h.01M13 13.5h.01M16 9v6" stroke-width="1.8"/>',
    sigdir: '<rect x="6" y="3" width="12" height="18" rx="2"/><path d="M2 12h3M19 12h3M3.5 10.5 2 12l1.5 1.5M20.5 10.5 22 12l-1.5 1.5"/>',
    icindekiler: '<path d="M4 6h3M10 6h10M4 12h3M10 12h10M4 18h3M10 18h10"/>',
    girintiart: '<path d="M11 6h9M11 12h9M11 18h9M4 9l3 3-3 3"/>', girintiaz: '<path d="M11 6h9M11 12h9M11 18h9M7 9l-3 3 3 3"/>'
};
/* Açılır listeler: [komut, seçenekler, ipucu] */
const NT_SEC = { yt: [NT_YT, "Yazı tipi"], boy: [NT_BOY, "Yazı boyu"], aralik: [NT_ARALIK, "Satır aralığı"] };
/* ARAÇ ÇUBUĞU: TEK üst çubuk (sekme yok). [panel, adı, gruplar]; grup: [adı, satırlar]; satırdaki öğe: "sec:<liste>" (açılır
   liste), "ac:<panel>" (o paneli açan düğme) ya da [komut, görünen (yazı ya da simge adı), ipucu, simge mi, etiket].
   «giris» çubuğun kendisidir (hep görünür); «stil» ve «ekle» çubuktaki düğmelerinden AÇILIR pencerelerdir (yazının
   üstüne açılır, yer kaplamaz); «duzen» alt satırdaki «Mod» düğmesinden yukarı açılır (içeriği notun durumuna göre:
   ntSayfaCiz). Geri al / yinele ve yakınlaştırma alt satırdadır (ntAltKur). */
const NT_SERIT = [
    ["giris", "Araçlar", [
        ["Stil ve yazı tipi", [["ac:stil", "sec:yt", "sec:boy"]]],
        ["Biçim", [[["kalin", "K", "Kalın (Ctrl+B)"], ["italik", "İ", "İtalik (Ctrl+I)"], ["alti", "A", "Altı çizili (Ctrl+U)"], ["ustu", "Ü", "Üstü çizili"], ["ust", "x²", "Üst simge"], ["alt", "x₂", "Alt simge"]]]],
        ["Renk", [[["renk", "A", "Yazı rengi"], ["vurgu", "vurgu", "Vurgu rengi", 1], ["temizle", "temizle", "Biçimi temizle", 1]]]],
        ["Liste", [[["madde", "madde", "Madde listesi", 1], ["numara", "numara", "Numaralı liste", 1], ["yap", "yap", "Yapılacak listesi", 1], ["girintiaz", "girintiaz", "Girintiyi azalt", 1], ["girintiart", "girintiart", "Girintiyi artır", 1]]]],
        ["Hizalama", [[["sol", "sol", "Sola hizala", 1], ["orta", "orta", "Ortala", 1], ["sag", "sag", "Sağa hizala", 1], ["iki", "iki", "İki yana yasla", 1], "sec:aralik"]]],
        ["Blok", [[["alinti", "alinti", "Alıntı", 1], ["kod", "kod", "Kod", 1]]]],
        ["Ekle ve bul", [["ac:ekle", ["bul", "bul", "Bul / değiştir (Ctrl+F)", 1]]]]]],
    ["stil", "Stil", [
        ["Stiller", [[["metin", "Normal", "Normal metin"], ["b1", "Başlık 1", "Başlık 1"], ["b2", "Başlık 2", "Başlık 2"], ["b3", "Başlık 3", "Başlık 3"]]]]]],
    ["ekle", "Ekle", [
        ["Tablolar", [[["tablo", "tablo", "Tablo ekle", 1, "Tablo"]]]],
        ["Çizimler", [[["gorsel", "gorsel", "Görsel ekle (yapıştırabilir ya da sürükleyebilirsiniz)", 1, "Görsel"], ["tahta", "tahta", "Tasarım Tahtası ekle (tahtanın güncel çizimi notta görünür)", 1, "Tasarım Tahtası"]]]],
        ["Bağlantılar", [[["bag", "bag", "Bağlantı (Ctrl+K)", 1, "Bağlantı"]]]],
        ["Çalışma", [[["calisma", "calisma", "Çalışma özeti ekle (açık çalışmanın adımları ve her adımda yapılanlar; kayıttan okunur)", 1, "Çalışma Özeti"]]]],
        ["Metin", [[["yapiskan", "yapiskan", "Yapışkan not ekle (renkli not; satırda, sağda ya da solda durur)", 1, "Yapışkan Not"], ["ayrac", "ayrac", "Ayraç çizgisi", 1, "Ayraç Çizgisi"], ["formul", "formul", "Formül ekle (LaTeX yazılır; yazının içinde «$ ... $» yazmak da formüle çevirir)", 1, "Formül"]]]],
        ["Sayfalar", [[["altsayfa", "altsayfa", "Bu notun altında yeni bir sayfa (not) aç; bağlantısı imlecin olduğu yere konur", 1, "Alt Sayfa"], ["sayfabag", "sayfabag", "Başka bir nota giden sayfa bağlantısı ekle (basınca o not açılır)", 1, "Sayfa Bağlantısı"],
            ["sayfasonu", "sayfasonu", "İmlecin olduğu yerden sonra yeni sayfa başlat (Ctrl+Enter)", 1, "Sayfa Sonu"]]]]]],
    ["duzen", "Düzen", null]];
const NT_PANEL_AD = { stil: ["Normal", "Stil: imlecin olduğu satırın stili; basınca stiller açılır"], ekle: ["Ekle", "Tablo, görsel, tahta, bağlantı, çalışma özeti, yapışkan not, sayfa ..."], duzen: ["Mod: Not", "Mod (Not / Word) ve sayfa düzeni"] };
/* Açılır liste: seçince yazıdaki son seçime uygulanır */
function ntAracSecim(k) {
    const e = document.createElement("select"), tanim = NT_SEC[k];
    e.className = "nt-sec nt-sec-" + k; e.title = tanim[1]; e.setAttribute("aria-label", tanim[1]);
    tanim[0].forEach(x => { const o = document.createElement("option"); o.value = x[0]; o.textContent = x[1]; e.appendChild(o); });
    e.onchange = () => {
        const v = e.value;
        ntSecimUygula(() => { if (k === "aralik") ntBlokNitelik("data-aralik", v); else ntStil(k === "yt" ? "data-yt" : "data-boy", v); });
    };
    return e;
}
function ntAracDugme(komut, gorunen, ipucu, simgeMi, tikla, etiket) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "nt-ab nt-ab-" + komut + (etiket ? " nt-ab-buyuk" : ""); b.title = ipucu; b.setAttribute("aria-label", ipucu);
    if (simgeMi) b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + NT_SIMGE[gorunen] + "</svg>";
    else b.textContent = gorunen;
    if (etiket) b.appendChild(elYap("span", "nt-ab-yazi", etiket));
    b.addEventListener("mousedown", e => e.preventDefault());        /* (düğmeye basınca yazıdaki seçim kaybolmasın) */
    b.onclick = tikla || ({ sayfasonu: ntSayfaSonu, altsayfa: ntAltSayfa, sayfabag: ntSayfaFormAc, tablo: () => ntSeritSec("tablo", true) })[komut] || (() => ntKomut(komut));
    return b;
}
/* Bir grup: düğme satırları ve (açılır pencerelerde görünen) grubun adı. Öğe hazır bir düğüm de olabilir. */
function ntAracGrup(ad, satirlar, sinif) {
    const g = elYap("div", "nt-ag" + (sinif ? " " + sinif : "")), ic = elYap("div", "nt-ag-ic");
    g.setAttribute("role", "group"); g.setAttribute("aria-label", ad);
    satirlar.forEach(st => { const r = elYap("div", "nt-ag-satir");
        st.forEach(x => r.appendChild(typeof x === "string" ? (x.indexOf("ac:") === 0 ? ntPanelDugme(x.slice(3)) : ntAracSecim(x.slice(4))) : x instanceof Node ? x : ntAracDugme(x[0], x[1], x[2], x[3], null, x[4])));
        ic.appendChild(r); });
    g.append(ic, elYap("span", "nt-ag-ad", ad));
    return g;
}
/* Açılır pencereyi (stil, ekle, düzen) açan düğme: üstünde pencerenin adı / o anki değer yazar. */
function ntPanelDugme(panel) {
    const b = elYap("button", "nt-serit-sekme nt-panel-dugme nt-panel-" + panel), v = NT_PANEL_AD[panel];
    b.type = "button"; b.dataset.sekme = panel; b.title = v[1]; b.setAttribute("aria-haspopup", "true"); b.setAttribute("aria-expanded", "false"); b.setAttribute("aria-controls", "nt-sp-" + panel);
    b.append(elYap("span", "nt-serit-ad", v[0]), elYap("span", "nt-panel-ok", ""));
    b.addEventListener("mousedown", e => e.preventDefault());
    b.onclick = () => ntSeritSec(panel);
    return b;
}
/* Açılır pencereyi açar / kapatır (aynı düğmeye yeniden basınca kapanır; zorla: açık kalsın). Bir anda tek pencere açıktır. */
function ntSeritSec(panel, zorla) {
    NT.serit = ["stil", "ekle", "duzen", "tablo"].indexOf(panel) === -1 || (NT.serit === panel && !zorla) ? "" : panel;
    if (NT.serit === "tablo") ntTabloSecCiz();
    const kok = document.getElementById("not-kok");
    if (!kok) return;
    kok.querySelectorAll(".nt-panel-dugme").forEach(b => { const a_ = b.dataset.sekme === NT.serit; b.classList.toggle("secili", a_); b.setAttribute("aria-expanded", a_ ? "true" : "false"); });
    kok.querySelectorAll(".nt-sp:not(.nt-sp-giris)").forEach(p => { p.hidden = p.dataset.sekme !== NT.serit; });
}
/* (pencerenin ve düğmesinin dışına basınca / Esc ile kapanır) */
document.addEventListener("mousedown", e => { if (!NT.serit) return; const t = e.target; if (t && t.closest && (t.closest("#not-kok .nt-sp:not(.nt-sp-giris)") || t.closest("#not-kok .nt-panel-dugme"))) return; ntSeritSec(""); }, true);
document.addEventListener("keydown", e => { if (e.key === "Escape" && NT.serit && acikSayfa() === "notlar") ntSeritSec(""); });
/* ==================== BOŞ YERE TIKLAYIP YAZMA ====================
   Yazı alanında boş bir yere tıklanınca ORADA yazılabilir. Kod bloğu, tablo, ayraç, liste, alıntı ve yapışkan notun
   dışına imleç konamıyordu: not bunlardan biriyle başlıyorsa üstüne, bitiyorsa altına yazı yazılamıyordu.
   - Son bloğun ALTINA tıklama: son blok boş paragraf değilse ve yazı da değilse altına boş paragraf açılır.
   - İlk bloğun ÜSTÜNE tıklama: ilk blok yazı değilse üstüne boş paragraf açılır.
   - İki yazısız bloğun ARASINA tıklama: araya boş paragraf açılır.
   - ÇİFT tıklama (Not modu): tıklanan satıra kadar boş satır açılır; yazı tam tıklanan yerde başlar.
   - OK TUŞLARI: notun ilk bloğu yazısızsa ve imleç ilk satırındaysa «yukarı», son bloğu yazısızsa ve imleç son
     satırındaysa «aşağı» ok dışarıda boş paragraf açar.
   Paragraf yalnız GEREKTİĞİNDE açılır (var olan boş paragraf kullanılır); tek adımda geri alınır. */
const ntYaziBlokMu = b => !!b && /^(P|H1|H2|H3)$/.test(b.tagName), ntBosBlokMu = b => !!b && b.tagName === "P" && !b.textContent.trim() && !b.querySelector("img, a[data-sayfa]");
function ntParagrafAc(el, once) {
    ntGecmisIsle();
    const y = document.createElement("p");
    y.appendChild(document.createElement("br"));
    el.insertBefore(y, once || null);
    return y;
}
function ntImlecKoy(blok, sonda) { const r = document.createRange(), s = window.getSelection(); r.selectNodeContents(blok); r.collapse(!sonda); s.removeAllRanges(); s.addRange(r); }
function ntBosTikla(e, cift) {
    const el = ntMetinEl();
    if (!el || e.target !== el || el.getAttribute("contenteditable") !== "true" || e.button) return;
    const y = e.clientY, bloklar = [...el.children];
    let once = null, sonra = null;
    for (const b of bloklar) { const r = b.getBoundingClientRect(); if (!r.height && b.tagName !== "HR") continue; if (r.bottom <= y) once = b; else if (r.top >= y) { if (!sonra) sonra = b; } else return; }      /* (bir bloğun yan boşluğu: tarayıcının davranışı kalır) */
    if (!once && !sonra) return;
    let hedef = null, eklendi = false, sonda = false;
    if (!sonra) { if (ntBosBlokMu(once)) hedef = once; else if (!ntYaziBlokMu(once) || cift) { hedef = ntParagrafAc(el, null); eklendi = true; } else { hedef = once; sonda = true; } }
    else if (!once) { if (ntBosBlokMu(sonra)) hedef = sonra; else if (!ntYaziBlokMu(sonra)) { hedef = ntParagrafAc(el, sonra); eklendi = true; } else hedef = sonra; }
    else if (ntBosBlokMu(once)) hedef = once;
    else if (ntBosBlokMu(sonra)) hedef = sonra;
    else if (!ntYaziBlokMu(once) && !ntYaziBlokMu(sonra)) { hedef = ntParagrafAc(el, sonra); eklendi = true; }
    else if (ntYaziBlokMu(sonra)) hedef = sonra; else { hedef = once; sonda = true; }
    /* ÇİFT TIKLAMA (Not modu): tıklanan satıra kadar boş satır açılır */
    if (cift && !sonra && el.dataset.en !== "a4" && !sonda) { let n = 0;
        while (n++ < 80 && hedef.getBoundingClientRect().bottom < y) { if (!eklendi) { ntGecmisIsle(); eklendi = true; } const p_ = document.createElement("p"); p_.appendChild(document.createElement("br")); el.appendChild(p_); hedef = p_; } }
    el.focus({ preventScroll: true });
    ntImlecKoy(hedef, sonda);
    if (eklendi) { ntIcerikDegisti(true); ntGecmisIsle(); }
    ntAracDurum();
}
/* Ok tuşlarıyla notun başındaki / sonundaki yazısız bloktan çıkma. Döner: işlendi mi. */
function ntKenarTus(e) {
    if ((e.key !== "ArrowUp" && e.key !== "ArrowDown") || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey) return false;
    const el = ntMetinEl(), s = window.getSelection();
    if (!el || !s.rangeCount || !s.isCollapsed || !el.contains(s.anchorNode)) return false;
    let blok = s.anchorNode;
    while (blok && blok.parentNode !== el) blok = blok.parentNode;
    if (!blok || blok.nodeType !== 1 || ntYaziBlokMu(blok)) return false;
    const yukari = e.key === "ArrowUp";
    if (yukari ? blok.previousElementSibling : blok.nextElementSibling) return false;
    /* imleç bloğun İLK (yukarı) / SON (aşağı) satırında mı: imlecin yeri bloğun kenarına bir satırdan yakınsa */
    const br = blok.getBoundingClientRect(), rr = s.getRangeAt(0).getClientRects(), ir = rr.length ? rr[0] : (s.anchorNode.nodeType === 1 ? s.anchorNode : s.anchorNode.parentNode).getBoundingClientRect();
    const satir = parseFloat(getComputedStyle(blok).lineHeight) * (br.height / (blok.offsetHeight || 1)) || 24;
    if (yukari ? ir.top - br.top > satir * 1.6 : br.bottom - ir.bottom > satir * 1.6) return false;
    e.preventDefault();
    const y = ntParagrafAc(el, yukari ? blok : null);
    ntImlecKoy(y);
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
    return true;
}
/* ==================== EKİP: YORUMLAR ve ORTAK ALANDA YENİLİKLER (Notlar ve Tasarım Tahtası) ====================
   YORUMLAR: bir kayda (kendi notuma / tahtama ya da başkasının ORTAK kaydına) herkes yorum yazabilir; ortak kayıt salt
   okunur kalır (içeriği değişmez), ama paylaşım tek yönlü olmaz. Yorumlar kaydın sahibinin klasöründe saklanır (sunucu:
   kisisel_kayit.Defter.yorum*). Yorumu yazan ya da kaydın sahibi siler (iki adımlı). Listede yorum sayısı görünür;
   başkasının yazdığı, henüz bakmadığım yorum «yeni» diye işaretlenir (bakılan an bu tarayıcıda saklanır).
   YENİLİKLER: ortak listede, ortak alana son bakışımdan beri eklenen / değişen kayıtlar «Yeni» diye işaretlenir; sekmede
   sayısı yazar. tur: "not" | "tahta". */
const YRM = { acik: "", liste: {}, taslak: {}, baglam: {}, araliklar: [], hata: "", silOnay: "", bekleyen: "", sessiz: "", yanit: "", secili: "", cozGoster: false, sekle: false, isaretZ: null, sinir: { uzun: 1000, en_cok: 200, alinti: 300 } };
const YRM_SAKLA = "amp_yorum_goruldu", ORTAK_BAKIS = { not: "amp_ortak_bakis_not", tahta: "amp_ortak_bakis_tahta" };
const yrmO = tur => tur === "not" ? NT : TT, yrmEl = (tur, s) => (tur === "not" ? ntEl : ttEl)(s);
const yrmAnahtar = (tur, sahip, id) => tur + "/" + (sahip || "") + "/" + id;
function yrmHedef(tur) { const o = yrmO(tur), a = o.ortakAcik || o.acik; return a && a.id ? { sahip: o.ortakAcik ? o.ortakAcik.sahip || "" : "", id: a.id } : null; }
function yrmSatir(tur, h) { const o = yrmO(tur); return (h.sahip ? (o.ortak || []).find(x => x.id === h.id && x.sahip === h.sahip) : (tur === "not" ? o.notlar : o.tahtalar).find(x => x.id === h.id)) || null; }
function yrmGoruldu() { try { const v = JSON.parse(localStorage.getItem(YRM_SAKLA) || "{}"); return v && typeof v === "object" ? v : {}; } catch (e) { return {}; } }
function yrmGorulduYaz(anahtar, zaman) {
    try { const v = yrmGoruldu(); v[anahtar] = zaman; const k = Object.keys(v); if (k.length > 400) k.sort((a, b) => v[a] - v[b]).slice(0, k.length - 400).forEach(x => delete v[x]); localStorage.setItem(YRM_SAKLA, JSON.stringify(v)); } catch (e) { /* saklanamadı: bu oturumda geçerli */ }
}
/* Listede: yorum sayısı çipi (başkasının yeni yorumu varsa sarı, «yeni»). */
function yrmCip(tur, satir, sahip) {
    const yeni = !satir.yorum_benim && (satir.yorum_son || 0) > (yrmGoruldu()[yrmAnahtar(tur, sahip, satir.id)] || 0);
    const c = elYap("span", "kts-cip " + (yeni ? "sari" : "gri") + " nt-oge-yorum", ftBinlik(satir.yorum) + " yorum" + (yeni ? " · yeni" : ""));
    c.title = yeni ? "Bakmadığınız yeni yorum var" : "Bu kayda yazılan yorumlar";
    return c;
}
function yrmDugme(tur) {
    const b = gpDugme("Yorumlar", "yrm-dugme", () => yrmAcKapat(tur), "Bu kayda yazılan yorumlar; ortak kayda herkes yorum yazabilir (kaydın içeriği değişmez)");
    b.setAttribute("aria-expanded", "false");
    return b;
}
function yrmPanelYap() { const p = elYap("div", "yrm-panel"); p.hidden = true; p.setAttribute("role", "region"); p.setAttribute("aria-label", "Yorumlar"); return p; }
function yrmIslem(tur, islem, ek) {
    const h = yrmHedef(tur);
    if (!h) return Promise.resolve();
    const anahtar = yrmAnahtar(tur, h.sahip, h.id);
    YRM.bekleyen = anahtar;
    return (tur === "not" ? ntIstek : ttIstek)(islem, Object.assign({ id: h.id }, h.sahip ? { sahip: h.sahip } : {}, ek || {})).then(j => {
        YRM.bekleyen = "";
        if (j.tamam && Array.isArray(j.yorumlar)) {
            YRM.liste[anahtar] = j.yorumlar; YRM.hata = "";
            if (j.yorum_sinir) YRM.sinir = j.yorum_sinir;
            if (islem === "yorum_ekle") { delete YRM.taslak[anahtar]; if (ek && ek.ust) delete YRM.taslak[anahtar + "#" + ek.ust]; else delete YRM.baglam[anahtar]; YRM.yanit = ""; }
            /* (listedeki sayı ve «yeni» işareti: sunucuya yeniden sormadan güncellenir) */
            const st = yrmSatir(tur, h), son = j.yorumlar[j.yorumlar.length - 1];
            if (st) { if (son) { st.yorum = j.yorumlar.length; st.yorum_son = son.zaman; st.yorum_benim = !!son.benim; } else { delete st.yorum; delete st.yorum_son; delete st.yorum_benim; } }
            if (YRM.acik === anahtar) yrmGorulduYaz(anahtar, son ? son.zaman : 0);      /* (panel açıkken bakılmış sayılır; sessiz okumada değil) */
        } else YRM.hata = j.hata || "Yorumlar okunamadı.";
        YRM.silOnay = "";
        if (tur === "not") ntListeCiz(); else { ttListeCiz(); if (TT.acik && !TT.is) ttCizIste(); }
        yrmCiz(tur, true);
        return j;
    });
}
function yrmAcKapat(tur) {
    const h = yrmHedef(tur);
    if (!h) return;
    const anahtar = yrmAnahtar(tur, h.sahip, h.id);
    YRM.hata = ""; YRM.silOnay = "";
    if (YRM.acik === anahtar) { YRM.acik = ""; YRM.secili = ""; YRM.yanit = ""; yrmCiz(tur, true); return; }
    YRM.acik = anahtar;
    yrmCiz(tur, true);
    yrmIslem(tur, "yorumlar");
}
function yrmGonder(tur, giris, gonder) {
    const h = yrmHedef(tur), v = giris.value.trim();
    if (!h) return;
    if (!v) { giris.focus(); return; }
    const anahtar = yrmAnahtar(tur, h.sahip, h.id), b = YRM.baglam[anahtar], ek = { metin: v };
    if (tur === "not" && b) { ek.alinti = b.alinti; ek.sira = b.sira; }
    if (tur === "tahta" && YRM.sekle) { const sk = ttSecililer().filter(ttSekilMi); if (sk.length === 1) { ek.hedef = sk[0].id; ek.alinti = String(sk[0].metin || "").replace(/\s+/g, " ").trim() || "Şekil"; } }
    gonder.disabled = true;
    yrmIslem(tur, "yorum_ekle", ek);
}
/* Alıntıya basınca: notta yazıdaki yerine gidilir ve işaretlenir; tahtada şekil seçilir. */
function yrmAlintiyaGit(tur, y) {
    YRM.secili = y.id;
    if (tur === "tahta") { if (y.hedef && TT.acik && ttOge(y.hedef)) { TT.secili = [y.hedef]; TT.arac = "sec"; ttCiz(); } yrmCiz(tur, true); return; }
    ntYorumIsaretle();
    const a = YRM.araliklar.find(x => x.id === y.id), m = ntMetinEl();
    if (a && m) { const r = a.aralik.getBoundingClientRect(), mr = m.getBoundingClientRect(); if (r.top < mr.top + 20 || r.bottom > mr.bottom - 20) m.scrollTop += (r.top - mr.top - mr.height / 3) / (mr.height / (m.offsetHeight || 1)); }
    yrmCiz(tur, true);
}
