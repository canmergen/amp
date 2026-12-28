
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
const AMP_DOSYA_SURUM = { stil: "s6bce98c3d9", html: "h23070fa308" };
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
/* Düğmenin yazısı ve panel. Notlarda panel yazının SAĞINDA durur (yazı ve yorum birlikte görünür); tahtada çizimin sağında, ÜSTÜNE binerek (tahta kaymaz).
   zorla değilse ve kullanıcı yorum yazıyorsa panel yeniden çizilmez (kendiliğinden kayıt listeyi yenilerken odak kaybolmasın).
   Yorumlar ZİNCİRDİR: baş yorum + yanıtları; zincir «Çözüldü» yapılınca gizlenir («Çözülenler» çipi gösterir). */
function yrmCiz(tur, zorla) {
    const h = yrmHedef(tur), dg = yrmEl(tur, ".yrm-dugme");
    const anahtar = h ? yrmAnahtar(tur, h.sahip, h.id) : "", acik = !!h && YRM.acik === anahtar, st = h ? yrmSatir(tur, h) : null, liste = YRM.liste[anahtar];
    const adet = liste ? liste.length : st ? st.yorum || 0 : 0;
    if (dg) { dg.textContent = "Yorumlar" + (adet ? " · " + ftBinlik(adet) : ""); dg.setAttribute("aria-expanded", acik ? "true" : "false"); dg.classList.toggle("secili", acik);
        dg.classList.toggle("yrm-yeni", !acik && !!st && !!st.yorum && !st.yorum_benim && (st.yorum_son || 0) > (yrmGoruldu()[anahtar] || 0)); }
    /* (yorumu olan not açılınca yorumlar SESSİZCE okunur: yazıdaki işaretler panel açılmadan da görünsün) */
    if (h && !liste && st && st.yorum && YRM.sessiz !== anahtar && YRM.bekleyen !== anahtar && (tur === "not" || !h.sahip)) { YRM.sessiz = anahtar; yrmIslem(tur, "yorumlar"); }      /* (tahtada: şekillerdeki yorum rozetleri için) */
    let p = yrmEl(tur, ".yrm-panel");
    const bas = yrmEl(tur, tur === "not" ? ".nt-bas" : ".tt-bas");
    if (!p && bas && h) { p = yrmPanelYap(); const yol = tur === "tahta" ? yrmEl(tur, ".tt-yol") : null; (yol && yol.parentNode === bas.parentNode ? yol : bas).insertAdjacentElement("afterend", p); }
    if (!p) { if (tur === "not") ntYorumIsaretle(); return; }
    if (!zorla && acik && !p.hidden && p.dataset.anahtar === anahtar && p.contains(document.activeElement)) return;
    p.hidden = !acik; p.dataset.anahtar = anahtar; p.textContent = "";
    p.classList.toggle("yrm-yan", tur === "not" || !!yrmTahtaAlan());
    if (tur === "not") { yrmYerlestir(); ntYorumIsaretle(); } else yrmTahtaYer();
    if (!acik) return;
    const zincirler = (liste || []).filter(y => !y.ust).map(b => ({ bas: b, yanitlar: liste.filter(y => y.ust === b.id) })), cozulen = zincirler.filter(z => z.bas.cozuldu).length;
    const ust = elYap("div", "yrm-ust");
    ust.append(elYap("b", "yrm-baslik", "Yorumlar"), elYap("span", "kts-cip gri yrm-sayi", liste ? ftBinlik(liste.length) + " yorum" : "Okunuyor"));
    if (cozulen) { const c = elYap("button", "gl-cip gl-cip-tik yrm-cozulenler" + (YRM.cozGoster ? " secili" : ""), "Çözülenler · " + ftBinlik(cozulen)); c.type = "button"; c.setAttribute("aria-pressed", YRM.cozGoster ? "true" : "false"); c.title = "Çözüldü yapılan yorum zincirlerini göster / gizle"; c.onclick = () => { YRM.cozGoster = !YRM.cozGoster; yrmCiz(tur, true); }; ust.appendChild(c); }
    ust.appendChild(gpDugme("Kapat", "yrm-kapat", () => yrmAcKapat(tur), "Yorumları kapat"));
    p.appendChild(ust);
    const l = elYap("div", "yrm-liste"), silDugme = (kap, y) => { if (!y.silinebilir) return;
        if (YRM.silOnay === y.id) kap.append(elYap("b", "gp-sil-soru yrm-sil-soru", y.ust ? "Yanıt silinsin mi?" : "Yorum silinsin mi?"), gpDugme("Evet, Sil", "yrm-sil-evet gp-ana-btn", () => yrmIslem(tur, "yorum_sil", { yorum: y.id })), gpDugme("Vazgeç", "yrm-sil-vazgec", () => { YRM.silOnay = ""; yrmCiz(tur, true); }));
        else kap.appendChild(gpDugme("Sil", "yrm-sil", () => { YRM.silOnay = y.id; yrmCiz(tur, true); }, y.ust ? "Yanıtı sil" : "Yorumu ve yanıtlarını sil")); };
    const gorunen = zincirler.filter(z => !z.bas.cozuldu || YRM.cozGoster);
    if (liste && !gorunen.length) l.appendChild(elYap("div", "yrm-bos", zincirler.length ? "Açık yorum yok" : "Henüz yorum yok"));
    gorunen.forEach(z => { const y = z.bas, k = elYap("div", "yrm" + (y.benim ? " yrm-benim" : "") + (y.cozuldu ? " yrm-cozuldu" : "") + (YRM.secili === y.id ? " yrm-secili" : "")), u = elYap("div", "yrm-kim"), is_ = elYap("div", "yrm-islem");
        k.dataset.id = y.id;
        if (y.alinti) { const kopuk = tur === "not" && !y.cozuldu && !YRM.araliklar.some(a => a.id === y.id), al = elYap("button", "yrm-alinti" + (kopuk ? " yrm-kopuk" : ""), "“" + y.alinti + "”");
            al.type = "button"; al.title = tur === "tahta" ? "Yorumun yazıldığı şekli seç" : kopuk ? "Bu yazı notta artık yok (değiştirilmiş ya da silinmiş)" : "Yazıdaki yerine git"; al.onclick = () => yrmAlintiyaGit(tur, y); k.appendChild(al); }
        u.append(elYap("b", "yrm-ad", y.benim ? "Siz" : y.ad), elYap("span", "yrm-zaman", gpTarih(y.zaman)));
        if (y.cozuldu) u.appendChild(elYap("span", "kts-cip yesil yrm-cozuldu-cip", "Çözüldü"));
        k.append(u, elYap("div", "yrm-metin", y.metin));
        z.yanitlar.forEach(yn => { const yk = elYap("div", "yrm-yanit" + (yn.benim ? " yrm-benim" : "")), yu = elYap("div", "yrm-kim"); yk.dataset.id = yn.id;
            yu.append(elYap("b", "yrm-ad", yn.benim ? "Siz" : yn.ad), elYap("span", "yrm-zaman", gpTarih(yn.zaman))); silDugme(yu, yn);
            yk.append(yu, elYap("div", "yrm-metin", yn.metin)); k.appendChild(yk); });
        if (YRM.yanit === y.id) { const yz = elYap("div", "yrm-yaz yrm-yanit-yaz"), g2 = document.createElement("textarea"), gd = gpDugme("Gönder", "yrm-yanit-gonder gp-ana-btn", () => { const v = g2.value.trim(); if (!v) { g2.focus(); return; } gd.disabled = true; yrmIslem(tur, "yorum_ekle", { metin: v, ust: y.id }); }, "Yanıtı gönder (Ctrl+Enter)");
            g2.className = "yrm-giris yrm-yanit-giris"; g2.rows = 2; g2.maxLength = YRM.sinir.uzun || 1000; g2.placeholder = "Yanıt yazın"; g2.setAttribute("aria-label", "Yanıtınız"); g2.value = YRM.taslak[anahtar + "#" + y.id] || "";
            g2.oninput = () => { YRM.taslak[anahtar + "#" + y.id] = g2.value; };
            g2.onkeydown = e => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); gd.click(); } if (e.key === "Escape") { YRM.yanit = ""; yrmCiz(tur, true); } e.stopPropagation(); };
            yz.append(g2, gd, gpDugme("Vazgeç", "yrm-yanit-vazgec", () => { YRM.yanit = ""; yrmCiz(tur, true); }));
            k.appendChild(yz); }
        else { is_.appendChild(gpDugme("Yanıtla", "yrm-yanitla", () => { YRM.yanit = y.id; YRM.silOnay = ""; yrmCiz(tur, true); const g_ = yrmEl(tur, ".yrm-yanit-giris"); if (g_) g_.focus(); }, "Bu yoruma yanıt yaz"));
            if (y.cozulebilir) is_.appendChild(gpDugme(y.cozuldu ? "Yeniden Aç" : "Çözüldü", "yrm-coz", () => yrmIslem(tur, "yorum_coz", { yorum: y.id, cozuldu: !y.cozuldu }), y.cozuldu ? "Zinciri yeniden aç" : "Konu kapandı: zincir gizlenir, yazıdaki işareti kalkar (silinmez; «Çözülenler»den görülür)"));
            silDugme(is_, y);
            k.appendChild(is_); }
        l.appendChild(k); });
    p.appendChild(l);
    /* YENİ YORUM: notta seçili yazıya (bağlam çipi), tahtada seçili şekle bağlanabilir */
    const bg = YRM.baglam[anahtar];
    if (tur === "not" && bg) { const br = elYap("div", "yrm-baglam"), x = gpDugme("Bağı Kaldır", "yrm-baglam-kaldir", () => { delete YRM.baglam[anahtar]; yrmCiz(tur, true); }, "Yorumu seçili yazıya bağlama (notun geneline yaz)");
        br.append(elYap("span", "yrm-alinti yrm-baglam-alinti", "“" + bg.alinti + "”"), x); p.appendChild(br); }
    if (tur === "tahta") { const c = elYap("button", "gl-cip gl-cip-tik yrm-sekle" + (YRM.sekle ? " secili" : ""), "Seçili Şekle Bağla"); c.type = "button"; c.setAttribute("aria-pressed", YRM.sekle ? "true" : "false"); c.title = "Açıkken: tahtada tek şekil seçiliyse yorum o şekle bağlanır (yorumdaki alıntıya basınca şekil seçilir)"; c.onclick = () => { YRM.sekle = !YRM.sekle; yrmCiz(tur, true); };
        const br = elYap("div", "yrm-baglam"); br.appendChild(c); p.appendChild(br); }
    const yaz = elYap("div", "yrm-yaz"), giris = document.createElement("textarea"), gonder = gpDugme("Gönder", "yrm-gonder gp-ana-btn", () => yrmGonder(tur, giris, gonder), "Yorumu gönder (Ctrl+Enter)");
    giris.className = "yrm-giris yrm-yeni-giris"; giris.rows = 2; giris.maxLength = YRM.sinir.uzun || 1000; giris.placeholder = tur === "not" && bg ? "Seçili yazıya yorum yazın" : "Yorum yazın"; giris.setAttribute("aria-label", "Yorumunuz"); giris.value = YRM.taslak[anahtar] || "";
    giris.oninput = () => { YRM.taslak[anahtar] = giris.value; };
    giris.onkeydown = e => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); gonder.click(); } e.stopPropagation(); };
    gonder.disabled = YRM.bekleyen === anahtar && !liste;
    yaz.append(giris, gonder);
    p.appendChild(yaz);
    if (YRM.hata) { const hk = elYap("div", "gl-olcum-uyari yrm-hata"); hk.append(elYap("b", "", "Yorum işlenemedi"), elYap("span", "", YRM.hata)); p.appendChild(hk); }
    const sc = YRM.secili ? l.querySelector('.yrm[data-id="' + YRM.secili + '"]') : null;
    if (sc) sc.scrollIntoView({ block: "nearest" }); else l.scrollTop = l.scrollHeight;
}
/* Notlarda yan panelin yeri: yazı alanının tam yanında (üstü ve boyu yazı alanıyla aynı). */
function yrmYerlestir() {
    const p = ntEl(".yrm-panel"), m = ntMetinEl(), sag = ntEl(".nt-sag");
    if (!sag) return;
    const acik = !!p && !p.hidden && !!m;
    if (sag.classList.contains("yrm-acik") !== acik) { sag.classList.toggle("yrm-acik", acik); ntSayfalaBekle(); ntTkYerlestir(); }
    if (acik) { p.style.top = m.offsetTop + "px"; p.style.height = m.offsetHeight + "px"; }
}
window.addEventListener("resize", () => { if (acikSayfa() === "notlar") yrmYerlestir(); else if (acikSayfa() === "tasarim") yrmTahtaYer(); });
/* Tahtada yorum paneli çizimin SAĞINDA, çizimin ÜSTÜNE binerek açılır (çizim alanının boyunda): açılınca tahta aşağı kaymaz. */
const yrmTahtaAlan = () => document.querySelector("#tt-kok .tt-sag > .tt-alan") || document.querySelector("#tt-kok .tt-sag .tt-oku-alan");
function yrmTahtaYer() {
    const p = document.querySelector("#tt-kok .yrm-panel"), alan = yrmTahtaAlan(), sag = document.querySelector("#tt-kok .tt-sag");
    if (!p || !alan || !sag || p.hidden) return;
    const olcek = ekranOlcegi() || 1, a = alan.getBoundingClientRect(), s = sag.getBoundingClientRect();
    p.style.top = Math.round((a.top - s.top) / olcek - sag.clientTop) + "px";      /* (konum, kutunun kenar çizgisinin İÇİNDEN ölçülür) */ p.style.height = Math.round(a.height / olcek) + "px";
    if (!alan.yrmGozlem && window.ResizeObserver) { alan.yrmGozlem = new ResizeObserver(yrmTahtaYer); alan.yrmGozlem.observe(alan); }
}
/* ---- NOTTA YAZIYA BAĞLI YORUM: alıntı yazıda ARANIR ve işaretlenir. Notun içeriği DEĞİŞMEZ (işaret tarayıcının vurgu
   katmanıyla çizilir; kayda, dışa aktarmaya girmez). Yazı değişip alıntı bulunamazsa yorum alıntısıyla panelde kalır. ---- */
function ntYaziHaritasi(el) {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), harf = [], dugum = [], ofset = [];
    let n, bosluk = true;
    while ((n = w.nextNode())) { const v = n.nodeValue; for (let i = 0; i < v.length; i++) { const b = /\s/.test(v[i]); if (b && bosluk) continue; harf.push(b ? " " : v[i]); dugum.push(n); ofset.push(i); bosluk = b; } }
    return { yazi: harf.join(""), dugum: dugum, ofset: ofset };
}
function ntYaziYerleri(hr, alinti) { const yer = []; let i = -1; while (alinti && (i = hr.yazi.indexOf(alinti, i + 1)) !== -1 && yer.length < 500) yer.push(i); return yer; }
function ntYorumIsaretle() {
    const el = ntMetinEl(), h = yrmHedef("not"), var_ = typeof CSS !== "undefined" && !!CSS.highlights && typeof Highlight !== "undefined";
    YRM.araliklar = [];
    if (var_) { CSS.highlights.delete("nt-yorum"); CSS.highlights.delete("nt-yorum-secili"); }
    const liste = el && h ? YRM.liste[yrmAnahtar("not", h.sahip, h.id)] : null, acik = (liste || []).filter(y => !y.ust && y.alinti && !y.cozuldu);
    if (!acik.length) return;
    const hr = ntYaziHaritasi(el);
    acik.forEach(y => { const yer = ntYaziYerleri(hr, y.alinti); if (!yer.length) return;
        const b = yer[Math.min(y.sira || 0, yer.length - 1)], s = b + y.alinti.length - 1, r = document.createRange();
        r.setStart(hr.dugum[b], hr.ofset[b]); r.setEnd(hr.dugum[s], hr.ofset[s] + 1);
        YRM.araliklar.push({ id: y.id, aralik: r, yorum: y, yanit: liste.filter(x => x.ust === y.id).length }); });
    if (!var_ || !YRM.araliklar.length) return;
    const duz = YRM.araliklar.filter(a => a.id !== YRM.secili), sec = YRM.araliklar.find(a => a.id === YRM.secili);
    if (duz.length) CSS.highlights.set("nt-yorum", new Highlight(...duz.map(a => a.aralik)));
    if (sec) CSS.highlights.set("nt-yorum-secili", new Highlight(sec.aralik));
}
function ntYorumNoktada(x, y) {
    for (const a of YRM.araliklar || []) { const l = a.aralik.getClientRects(); for (let i = 0; i < l.length; i++) { const r = l[i]; if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) return a; } }
    return null;
}
/* Seçili yazının alıntısı ve yazıdaki kaçıncı geçişi olduğu. */
function ntYorumSecimi() {
    const el = ntMetinEl(), s = window.getSelection();
    if (!el || !s.rangeCount || s.isCollapsed) return null;
    const r = s.getRangeAt(0);
    if (!el.contains(r.commonAncestorContainer)) return null;
    const alinti = r.toString().replace(/\s+/g, " ").trim().slice(0, (YRM.sinir && YRM.sinir.alinti) || 300).trim();
    if (!alinti) return null;
    const on = document.createRange(); on.selectNodeContents(el); on.setEnd(r.startContainer, r.startOffset);
    const bas = on.toString().replace(/\s+/g, " ").replace(/^ /, "").length, yer = ntYaziYerleri(ntYaziHaritasi(el), alinti);
    let sira = 0; yer.forEach((v, i) => { if (Math.abs(v - bas) < Math.abs(yer[sira] - bas)) sira = i; });
    return { alinti: alinti, sira: sira, aralik: r };
}
/* SEÇİM ÇUBUĞU (seçili yazının hemen üstünde yüzer; üstte yer yoksa altına iner): yazılabilir notta biçim düğmeleri
   (kalın, italik, altı çizili, üstü çizili, vurgu, bağlantı), «Yorum Yaz» ve «Dil Modeli» (istek YALNIZ seçili bölüm için
   gider; öneri alttaki «Dil Modeli» satırında görünür). Ortak (salt okunur) notta yalnız «Yorum Yaz» vardır. Yorum balonu
   da buradadır (işaretli yazının üstüne gelince). */
function ntYorumKatKur(sag, metin, yazilir) {
    const cubuk = elYap("div", "nt-secim-cubuk"); cubuk.hidden = true; cubuk.setAttribute("role", "toolbar"); cubuk.setAttribute("aria-label", "Seçili yazı");
    cubuk.addEventListener("mousedown", e => e.preventDefault());                 /* (çubuğa basınca yazıdaki seçim kaybolmasın) */
    const kapat = () => { cubuk.hidden = true; if (liste) { liste.hidden = true; dmD.setAttribute("aria-expanded", "false"); } };
    const dg = gpDugme("Yorum Yaz", "nt-yorum-sec nt-sc-d", () => { const v = ntYorumSecimi(), h = yrmHedef("not"); if (!v || !h) return;
        const anahtar = yrmAnahtar("not", h.sahip, h.id);
        YRM.baglam[anahtar] = { alinti: v.alinti, sira: v.sira }; YRM.secili = ""; kapat();
        if (YRM.acik !== anahtar) { YRM.acik = anahtar; YRM.hata = ""; yrmCiz("not", true); yrmIslem("not", "yorumlar").then(() => { const g = ntEl(".yrm-yeni-giris"); if (g) g.focus(); }); }
        else yrmCiz("not", true);
        const g = ntEl(".yrm-yeni-giris"); if (g) g.focus(); }, "Seçili yazıya yorum yaz");
    const basili = {};
    let liste = null, dmD = null;
    const durum = () => { if (!yazilir) return; const d = c => { try { return document.queryCommandState(c); } catch (e) { return false; } };
        const v = { kalin: d("bold"), italik: d("italic"), alti: d("underline"), ustu: d("strikeThrough"), vurgu: !!ntYakin("mark") };
        Object.keys(basili).forEach(k => basili[k].setAttribute("aria-pressed", v[k] ? "true" : "false")); };
    if (yazilir) {
        const d = (ad, gorunen, ipucu, simge, tikla) => { const b = elYap("button", "nt-sc-d nt-sc-" + ad, simge ? "" : gorunen); b.type = "button"; b.title = ipucu; b.setAttribute("aria-label", ipucu);
            if (simge) b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + NT_SIMGE[gorunen] + "</svg>";
            b.onclick = tikla; return b; };
        const komut = k => () => { ntKomut(k); durum(); };
        [["kalin", "K", "Kalın (Ctrl+B)"], ["italik", "İ", "İtalik (Ctrl+I)"], ["alti", "A", "Altı çizili (Ctrl+U)"], ["ustu", "Ü", "Üstü çizili"]].forEach(x => { basili[x[0]] = d(x[0], x[1], x[2], false, komut(x[0])); cubuk.appendChild(basili[x[0]]); });
        basili.vurgu = d("vurgu", "vurgu", "Vurgula / vurguyu kaldır", true, () => { ntSecimUygula(() => ntVurgu(ntYakin("mark") ? "" : "sari")); durum(); });
        cubuk.append(basili.vurgu, d("bag", "bag", "Bağlantı ver (Ctrl+K)", true, () => { kapat(); ntKomut("bag"); }), elYap("span", "nt-sc-ayrac", ""));
    }
    cubuk.appendChild(dg);
    if (yazilir) {
        dmD = elYap("button", "nt-sc-d nt-sc-dm", "Dil Modeli"); dmD.type = "button"; dmD.title = "Dil modeli yalnız seçili bölümle çalışır"; dmD.setAttribute("aria-haspopup", "true"); dmD.setAttribute("aria-expanded", "false");
        liste = elYap("div", "nt-sc-liste"); liste.hidden = true; liste.setAttribute("role", "menu");
        dmD.onclick = () => { liste.hidden = !liste.hidden; dmD.setAttribute("aria-expanded", liste.hidden ? "false" : "true"); if (liste.hidden) return;
            liste.textContent = "";
            (NT.istekler.length ? NT.istekler : [["ozet", "Özetle"], ["toparla", "Toparla"], ["duzelt", "Yazımı Düzelt"], ["madde", "Maddelere Ayır"], ["eylem", "Eylem Maddeleri"], ["cevir", "Çevir"]]).filter(x => x[0] !== "serbest").forEach(x => {
                const b = elYap("button", "nt-sc-oge nt-sc-dm-" + x[0], x[1]); b.type = "button"; b.setAttribute("role", "menuitem"); b.onclick = () => { kapat(); ntDm(x[0]); }; liste.appendChild(b); }); };
        cubuk.append(elYap("span", "nt-sc-ayrac", ""), dmD, liste);
    }
    const balon = elYap("div", "nt-yorum-balon"); balon.hidden = true; balon.setAttribute("role", "tooltip");
    sag.append(cubuk, balon);
    const koy = (e_, x, y) => { const o = ekranOlcegi(), k = sag.getBoundingClientRect(); e_.style.left = Math.max(4, (x - k.left) / o) + "px"; e_.style.top = Math.max(4, (y - k.top) / o) + "px"; };
    const secimBak = () => { const v = !NT.dm ? ntYorumSecimi() : null; if (!v) { kapat(); return; }
        const l = v.aralik.getClientRects(), ilk = l.length ? l[0] : v.aralik.getBoundingClientRect(), son = l.length ? l[l.length - 1] : ilk, mr = metin.getBoundingClientRect();
        if (son.bottom < mr.top || ilk.top > mr.bottom) { kapat(); return; }
        const acikti = !cubuk.hidden;
        cubuk.hidden = false; durum();
        if (!acikti && liste) { liste.hidden = true; dmD.setAttribute("aria-expanded", "false"); }
        const o = ekranOlcegi(), cg = cubuk.offsetWidth * o, cy = cubuk.offsetHeight * o;
        const ustte = ilk.top - cy - 6 >= mr.top + 2;                               /* (üstte yer yoksa seçimin ALTINA) */
        koy(cubuk, Math.max(mr.left + 4, Math.min(ilk.left, mr.right - cg - 8)), ustte ? ilk.top - cy - 6 : son.bottom + 6); };
    metin.addEventListener("mousedown", () => { if (!cubuk.hidden) kapat(); });
    metin.addEventListener("mouseup", () => setTimeout(secimBak, 0));
    metin.addEventListener("keyup", e => { if (e.shiftKey || /^Arrow|Home|End/.test(e.key) || ((e.ctrlKey || e.metaKey) && (e.key || "").toLowerCase() === "a")) secimBak(); });
    metin.addEventListener("input", () => { if (!cubuk.hidden && !ntYorumSecimi()) kapat(); });
    metin.addEventListener("scroll", () => { kapat(); balon.hidden = true; }, { passive: true });
    document.addEventListener("selectionchange", () => { if (cubuk.isConnected && !cubuk.hidden && !ntYorumSecimi()) kapat(); });
    metin.addEventListener("mousemove", e => { const a = e.buttons ? null : ntYorumNoktada(e.clientX, e.clientY);
        if (!a) { if (!balon.hidden) balon.hidden = true; metin.classList.remove("nt-yorum-ustunde"); return; }
        if (balon.dataset.id !== a.id || balon.hidden) { balon.textContent = ""; balon.dataset.id = a.id;
            balon.append(elYap("b", "", a.yorum.benim ? "Siz" : a.yorum.ad), elYap("span", "nt-yorum-balon-metin", a.yorum.metin.length > 220 ? a.yorum.metin.slice(0, 220) + " ..." : a.yorum.metin));
            if (a.yanit) balon.appendChild(elYap("span", "kts-cip gri", ftBinlik(a.yanit) + " yanıt")); }
        balon.hidden = false; metin.classList.add("nt-yorum-ustunde");
        const r = a.aralik.getBoundingClientRect(); koy(balon, e.clientX + 10, r.bottom + 6); });
    metin.addEventListener("mouseleave", () => { balon.hidden = true; });
    /* (işaretli yazıya TIKLAMA: yorum panelde açılır) */
    metin.addEventListener("click", e => { const a = window.getSelection().isCollapsed ? ntYorumNoktada(e.clientX, e.clientY) : null, h = yrmHedef("not"); if (!a || !h) return;
        YRM.secili = a.id; YRM.acik = yrmAnahtar("not", h.sahip, h.id); balon.hidden = true; yrmCiz("not", true); });
}
/* ==================== BLOK TUTAMACI ====================
   Fare bir satırın (paragraf, başlık, liste, tablo, kod bloğu, alıntı, görsel) üstündeyken SOLUNDA tutamaç görünür (tabloda
   sol üst köşenin dışında): SÜRÜKLEYİNCE blok başka yere taşınır (bırakılacak yer kırmızı çizgiyle gösterilir), TIKLAYINCA
   menü açılır (yukarı / aşağı taşı, çoğalt, üstüne / altına satır aç, sil). Alt+Shift+↑ / ↓ imlecin olduğu bloğu taşır.
   Yalnız notun ÜST düzey blokları taşınır (liste bütün olarak; yapışkan notun kendi yeri vardır). Her işlem tek adımda
   geri alınır. Tutamaç notun içeriğine YAZILMAZ (yazının üstündeki katmandadır). */
/* ==================== BÖLÜMÜ DARALTMA (katlanır başlık) ====================
   Bir başlığın yanındaki üçgen (ya da satır tutamacının menüsü) o başlığın ALTINDAKİ bölümü gizler / açar: bölüm, aynı ya da
   daha üst düzeydeki bir sonraki başlığa kadar olan bloklardır. Daraltılmış başlığın sonunda «⋯» görünür. Bu yalnız
   GÖRÜNÜMDÜR: notun içeriği değişmez, kayda ve çıktılara (Word, PDF, Markdown) bölümün tamamı girer; hangi başlıkların
   daraltıldığı bu tarayıcıda hatırlanır (başlığın yazısıyla). İmleç gizli bir bloğa girerse (ör. daraltılmış başlığın sonunda
   Enter) bölüm kendiliğinden açılır. Daraltılmış başlık taşınınca / çoğaltılınca / silinince bölümü de onunla gider. */
const NT_KAT_SAKLA = "amp_not_kat";
const ntKatBaslikMi = c => !!c && /^H[123]$/.test(c.tagName);
function ntKatOku() { try { const v = JSON.parse(localStorage.getItem(NT_KAT_SAKLA) || "{}"); return v && typeof v === "object" ? v : {}; } catch (e) { return {}; } }
function ntKatYaz(el) {
    if (!NT.acik) return;
    try { const v = ntKatOku(), l = [...el.querySelectorAll(":scope > [data-kat]")].map(h => h.textContent.trim().slice(0, 120)).filter(Boolean);
        if (l.length) v[NT.acik.id] = l; else delete v[NT.acik.id];
        const k = Object.keys(v); if (k.length > 200) k.slice(0, k.length - 200).forEach(x => delete v[x]);
        localStorage.setItem(NT_KAT_SAKLA, JSON.stringify(v)); } catch (e) { /* saklanamadı: bu oturumda geçerli */ }
}
/* Not açılınca: bu tarayıcıda daraltılmış bırakılan başlıklar yeniden daraltılır. */
function ntKatYukle(el) {
    if (!NT.acik) return;
    const l = ntKatOku()[NT.acik.id];
    if (Array.isArray(l) && l.length) [...el.children].forEach(c => { if (ntKatBaslikMi(c) && l.includes(c.textContent.trim().slice(0, 120))) c.setAttribute("data-kat", "1"); });
    ntKatUygula(el);
}
/* Daraltılmış başlıkların bölümlerini gizler (gizlenecek blok imleci taşıyorsa o bölüm açılır). */
function ntKatUygula(el) {
    if (!el) return;
    const cocuk = [...el.children], s = window.getSelection(), imlec = s.rangeCount && el.contains(s.anchorNode) && document.activeElement === el ? ntBlokUst(el, s.anchorNode) : null;
    cocuk.forEach(c => c.removeAttribute("data-kat-gizli"));
    for (let i = 0; i < cocuk.length;) {
        const c = cocuk[i];
        if (!c.hasAttribute("data-kat")) { i++; continue; }
        if (!ntKatBaslikMi(c)) { c.removeAttribute("data-kat"); i++; continue; }
        const sev = +c.tagName[1];
        let j = i + 1, ac = false;
        while (j < cocuk.length && !(ntKatBaslikMi(cocuk[j]) && +cocuk[j].tagName[1] <= sev)) { if (cocuk[j] === imlec) ac = true; j++; }
        if (ac || j === i + 1) { c.removeAttribute("data-kat"); i++; continue; }      /* (imleç içeride ya da gizlenecek bir şey yok: açık kalır) */
        for (let k = i + 1; k < j; k++) cocuk[k].setAttribute("data-kat-gizli", "1");
        i = j;
    }
}
const ntKatBolum = h => { const l = []; let x = h.nextElementSibling; while (x && x.hasAttribute("data-kat-gizli")) { l.push(x); x = x.nextElementSibling; } return l; };
function ntKatDegistir(h) {
    const el = ntMetinEl();
    if (!el || !ntKatBaslikMi(h) || h.parentNode !== el) return;
    if (h.hasAttribute("data-kat")) h.removeAttribute("data-kat");
    else { h.setAttribute("data-kat", "1"); const s = window.getSelection(); if (s.rangeCount && el.contains(s.anchorNode) && ntBlokUst(el, s.anchorNode) !== h) ntImlecKoy(h, true); }      /* (imleç bölümün içindeyse başlığa alınır) */
    ntKatUygula(el); ntKatYaz(el);
    if (el.dataset.en === "a4") ntSayfalaBekle();
    ntBtYerlestir();
}
/* Gizli bir bloğa gidilecekse (İçindekiler, bul) onu gizleyen bölümler açılır. */
function ntKatGoster(dugum) {
    const el = ntMetinEl(), b = el ? ntBlokUstHam(el, dugum) : null;
    if (!b || !b.hasAttribute("data-kat-gizli")) return;
    let x = b, guven = 0;
    while (x && x.hasAttribute("data-kat-gizli") && guven++ < 20) { let h = x.previousElementSibling; while (h && !h.hasAttribute("data-kat")) h = h.previousElementSibling; if (!h) break; h.removeAttribute("data-kat"); ntKatUygula(el); }
    ntKatYaz(el);
    if (el.dataset.en === "a4") ntSayfalaBekle();
}
const NT_BT = { blok: null, surukle: null, menu: false, gizle: 0, metin: null, kat: null, suruklendi: false, dinle: false };
const ntBtBlokMu = c => !!c && c.nodeType === 1 && !c.matches("blockquote[data-not]") && !c.hasAttribute("data-kat-gizli");
function ntBlokUstHam(metin, n) { while (n && n !== metin && n.parentNode !== metin) n = n.parentNode; return n && n !== metin && n.nodeType === 1 ? n : null; }
function ntBlokUst(metin, n) { while (n && n !== metin && n.parentNode !== metin) n = n.parentNode; return n && n !== metin && ntBtBlokMu(n) ? n : null; }
const ntBtKomsu = (b, yon) => { let x = b; do { x = yon < 0 ? x.previousElementSibling : x.nextElementSibling; } while (x && !ntBtBlokMu(x)); return x; };
function ntBtKur(sag, metin) {
    const kat = elYap("div", "nt-bt"), tut = elYap("button", "nt-bt-tut"), cizgi = elYap("div", "nt-bt-cizgi"), golge = elYap("div", "nt-bt-golge"), menu = elYap("div", "nt-bt-menu"), ucgen = elYap("button", "nt-bt-kat");
    ucgen.type = "button"; ucgen.hidden = true;
    ucgen.innerHTML = '<svg viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><path d="M2 4h8l-4 5z"/></svg>';
    ucgen.addEventListener("mousedown", e => e.preventDefault());
    ucgen.addEventListener("mouseenter", () => clearTimeout(NT_BT.gizle)); ucgen.addEventListener("mouseleave", ntBtGizleBekle);
    ucgen.onclick = () => { if (NT_BT.blok) ntKatDegistir(NT_BT.blok); };
    tut.type = "button"; tut.hidden = true; tut.title = "Sürükleyerek taşıyın; tıklayınca işlemler"; tut.setAttribute("aria-label", "Satırı taşı ya da işlem seç"); tut.setAttribute("aria-haspopup", "true"); tut.setAttribute("aria-expanded", "false");
    tut.innerHTML = '<svg viewBox="0 0 14 18" fill="currentColor" aria-hidden="true"><circle cx="4" cy="4" r="1.5"/><circle cx="10" cy="4" r="1.5"/><circle cx="4" cy="9" r="1.5"/><circle cx="10" cy="9" r="1.5"/><circle cx="4" cy="14" r="1.5"/><circle cx="10" cy="14" r="1.5"/></svg>';
    cizgi.hidden = true; golge.hidden = true; menu.hidden = true; menu.setAttribute("role", "menu");
    kat.append(golge, cizgi, tut, ucgen, menu); sag.appendChild(kat);
    NT_BT.blok = null; NT_BT.surukle = null; NT_BT.menu = false; NT_BT.metin = metin; NT_BT.kat = { kat: kat, tut: tut, cizgi: cizgi, golge: golge, menu: menu, ucgen: ucgen };
    metin.addEventListener("mousemove", e => { if (NT_BT.surukle || NT_BT.menu || e.buttons) return;
        if (NT_BT.blok && !tut.hidden) { const t = tut.getBoundingClientRect(), y = 14 * ekranOlcegi(); if (e.clientX >= t.left - y && e.clientX <= t.right + y && e.clientY >= t.top - y && e.clientY <= t.bottom + y) { clearTimeout(NT_BT.gizle); return; } }   /* (tutamaca giderken blok değişmesin) */
        let b = ntBlokUst(metin, e.target);
        if (!b && e.target === metin) b = [...metin.children].find(c => { if (!ntBtBlokMu(c)) return false; const r = c.getBoundingClientRect(); return e.clientY >= r.top && e.clientY <= r.bottom; }) || null;   /* (kenar boşluğunda: aynı hizadaki blok) */
        if (b) { clearTimeout(NT_BT.gizle); if (b !== NT_BT.blok || tut.hidden) { NT_BT.blok = b; ntBtYerlestir(); } } });
    metin.addEventListener("mouseleave", ntBtGizleBekle);
    tut.addEventListener("mouseenter", () => clearTimeout(NT_BT.gizle)); tut.addEventListener("mouseleave", ntBtGizleBekle);
    menu.addEventListener("mouseenter", () => clearTimeout(NT_BT.gizle));
    metin.addEventListener("scroll", () => { if (!NT_BT.surukle) ntBtYerlestir(); }, { passive: true });
    metin.addEventListener("input", () => { if (!NT_BT.menu && !NT_BT.surukle) ntBtGizle(); });          /* (yazarken tutamaç çekilir) */
    tut.addEventListener("mousedown", ntBtSurukleBasla);
    tut.addEventListener("click", () => { if (NT_BT.suruklendi) { NT_BT.suruklendi = false; return; } NT_BT.menu = !NT_BT.menu; ntBtMenuCiz(); });
    if (!NT_BT.dinle) { NT_BT.dinle = true;
        document.addEventListener("mousedown", e => { const k = NT_BT.kat; if (NT_BT.menu && k && !k.kat.contains(e.target)) { NT_BT.menu = false; ntBtMenuCiz(); } });
        document.addEventListener("keydown", e => { if (e.key === "Escape" && NT_BT.menu) { NT_BT.menu = false; ntBtMenuCiz(); } }); }
}
function ntBtGizle() { clearTimeout(NT_BT.gizle); NT_BT.blok = null; NT_BT.menu = false; ntBtMenuCiz(); ntBtYerlestir(); if (NT_BT.kat && NT_BT.kat.ucgen) NT_BT.kat.ucgen.hidden = true; }
function ntBtGizleBekle() { clearTimeout(NT_BT.gizle); NT_BT.gizle = setTimeout(() => { if (!NT_BT.menu && !NT_BT.surukle) ntBtGizle(); }, 350); }
function ntBtYerlestir() {
    const k = NT_BT.kat, m = NT_BT.metin, b = NT_BT.blok;
    if (!k || !m || !k.kat.isConnected) return;
    if (!b || b.parentNode !== m) { k.tut.hidden = true; k.menu.hidden = true; if (k.ucgen) k.ucgen.hidden = true; NT_BT.blok = null; NT_BT.menu = false; return; }
    const o = ekranOlcegi(), kr = k.kat.getBoundingClientRect(), r = b.getBoundingClientRect(), mr = m.getBoundingClientRect();
    const olc = b.offsetHeight ? r.height / b.offsetHeight : o, ilk = Math.min(r.height, (parseFloat(getComputedStyle(b).lineHeight) || 24) * olc), G = 16 * o, Y = 22 * o;
    const tablo = b.tagName === "TABLE";
    const x = Math.max(mr.left + o, r.left - G - 2 * o), y = tablo ? r.top - Y + 3 * o : r.top + (ilk - Y) / 2;
    k.tut.hidden = y + Y / 2 < mr.top || y + Y / 2 > mr.bottom;
    k.tut.style.left = ((x - kr.left) / o) + "px"; k.tut.style.top = ((y - kr.top) / o) + "px";
    /* BAŞLIKTA: yazının hemen sağında bölümü daraltan / açan üçgen (altında daraltılacak bir şey varsa) */
    if (k.ucgen) { const bas = ntKatBaslikMi(b), kapali = bas && b.hasAttribute("data-kat"), sonraki = bas ? b.nextElementSibling : null, varMi = kapali || (!!sonraki && !(ntKatBaslikMi(sonraki) && +sonraki.tagName[1] <= +b.tagName[1]));
        k.ucgen.hidden = !bas || !varMi || k.tut.hidden || !!NT_BT.surukle;
        if (!k.ucgen.hidden) { const rg = document.createRange(); rg.selectNodeContents(b); const l = rg.getClientRects(), son = l.length ? l[l.length - 1] : r, U = 18 * o;
            k.ucgen.style.left = ((Math.min(son.right + 6 * o, mr.right - U - 4 * o) - kr.left) / o) + "px"; k.ucgen.style.top = ((son.top + (son.height - U) / 2 - kr.top) / o) + "px";
            k.ucgen.classList.toggle("kapali", kapali); k.ucgen.setAttribute("aria-expanded", kapali ? "false" : "true");
            k.ucgen.title = kapali ? "Bölümü aç" : "Bölümü daralt (bir sonraki başlığa kadar gizler)"; k.ucgen.setAttribute("aria-label", k.ucgen.title); } }
    if (!k.menu.hidden) { k.menu.style.left = ((x - kr.left) / o) + "px"; k.menu.style.top = ((y + Y + 2 * o - kr.top) / o) + "px";
        const mh = k.menu.offsetHeight * o; if (y + Y + mh > kr.bottom - 4 * o) k.menu.style.top = (Math.max(4, (y - mh - 2 * o - kr.top) / o)) + "px"; }   /* (altta yer yoksa tutamacın üstüne) */
}
function ntBtTasi(blok, once) {
    const m = NT_BT.metin;
    if (!m || !blok || blok.parentNode !== m || once === blok) return;
    ntGecmisIsle();
    const hedef = once && once.parentNode === m ? once : null, bolum = blok.hasAttribute("data-kat") ? ntKatBolum(blok) : [];
    if (bolum.includes(hedef)) return;
    m.insertBefore(blok, hedef);
    bolum.forEach(x => m.insertBefore(x, hedef));                 /* (daraltılmış başlığın bölümü de onunla taşınır) */
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); ntBtYerlestir();
}
function ntBtMenuCiz() {
    const k = NT_BT.kat;
    if (!k) return;
    const mn = k.menu, b = NT_BT.blok, m = NT_BT.metin;
    mn.textContent = "";
    mn.hidden = !NT_BT.menu || !b || b.parentNode !== m;
    k.tut.setAttribute("aria-expanded", mn.hidden ? "false" : "true");
    if (mn.hidden) return;
    const once = ntBtKomsu(b, -1), sonra = ntBtKomsu(b, 1);
    const oge = (ad, sinif, is_, kapali) => { const d = elYap("button", "nt-tk-oge nt-bt-" + sinif, ad); d.type = "button"; d.setAttribute("role", "menuitem"); d.disabled = !!kapali;
        d.addEventListener("mousedown", e => e.preventDefault()); d.onclick = () => { NT_BT.menu = false; is_(); ntBtMenuCiz(); ntBtYerlestir(); }; mn.appendChild(d); };
    const yeniSatir = nereye => { const y = ntParagrafAc(m, nereye); m.focus({ preventScroll: true }); ntImlecKoy(y); ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); NT_BT.blok = y; };
    oge("Yukarı Taşı", "yukari", () => ntBtTasi(b, once), !once);
    oge("Aşağı Taşı", "asagi", () => ntBtTasi(b, ntBtKomsu(sonra, 1)), !sonra);
    const bolum = b.hasAttribute("data-kat") ? ntKatBolum(b) : [];
    if (ntKatBaslikMi(b) && (bolum.length || (b.nextElementSibling && !(ntKatBaslikMi(b.nextElementSibling) && +b.nextElementSibling.tagName[1] <= +b.tagName[1])))) oge(bolum.length ? "Bölümü Aç" : "Bölümü Daralt", "katla", () => ntKatDegistir(b));
    oge("Çoğalt", "cogalt", () => { ntGecmisIsle(); const sonra = (bolum.length ? bolum[bolum.length - 1] : b).nextSibling, k2 = b.cloneNode(true); m.insertBefore(k2, sonra); bolum.forEach(x => m.insertBefore(x.cloneNode(true), sonra)); ntIcerikDegisti(true); ntGecmisIsle(); NT_BT.blok = k2.parentNode === m ? k2 : b; });
    oge("Üstüne Satır Aç", "ustune", () => yeniSatir(b));
    oge("Altına Satır Aç", "altina", () => yeniSatir(b.nextSibling));
    oge("Sil", "sil", () => { ntGecmisIsle(); bolum.forEach(x => x.remove()); b.remove(); if (ntBosMu(m) && !m.children.length) m.innerHTML = "<p><br></p>"; NT_BT.blok = null; ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); });
    ntBtYerlestir();
}
/* Sürükleme: 5 pikselden az oynarsa TIKLAMA sayılır (menü açılır). Bırakılacak yer: farenin üstünde olduğu bloğun ortasına
   göre önü ya da arkası; bloğun kendi yeri (hiçbir şey değişmeyecekse) çizgi göstermez. Kenara yaklaşınca yazı kayar. */
function ntBtSurukleBasla(e) {
    if (e.button !== 0 || !NT_BT.blok) return;
    e.preventDefault();
    NT_BT.surukle = { x0: e.clientX, y0: e.clientY, basladi: false, once: null, gecerli: false };
    document.addEventListener("mousemove", ntBtSurukle); document.addEventListener("mouseup", ntBtBirak);
}
function ntBtSurukle(e) {
    const s = NT_BT.surukle, k = NT_BT.kat, m = NT_BT.metin, b = NT_BT.blok;
    if (!s || !k || !b) return;
    if (!s.basladi) { if (Math.abs(e.clientX - s.x0) + Math.abs(e.clientY - s.y0) < 5) return; s.basladi = true; NT_BT.menu = false; ntBtMenuCiz(); document.body.classList.add("nt-bt-surukleniyor"); }
    const mr = m.getBoundingClientRect();
    if (e.clientY < mr.top + 28) m.scrollTop -= 16; else if (e.clientY > mr.bottom - 28) m.scrollTop += 16;
    const bloklar = [...m.children].filter(ntBtBlokMu);
    let once = null;
    for (const c of bloklar) { const r = c.getBoundingClientRect(); if (e.clientY < r.top + r.height / 2) { once = c; break; } }
    s.once = once; s.gecerli = once !== b && once !== ntBtKomsu(b, 1);
    const o = ekranOlcegi(), kr = k.kat.getBoundingClientRect(), br = b.getBoundingClientRect();
    const koy = (el, x, y, w, h) => { el.style.left = ((x - kr.left) / o) + "px"; el.style.top = ((y - kr.top) / o) + "px"; el.style.width = (w / o) + "px"; el.style.height = (h / o) + "px"; };
    k.golge.hidden = br.bottom < mr.top || br.top > mr.bottom; koy(k.golge, br.left - 4 * o, Math.max(br.top, mr.top), br.width + 8 * o, Math.min(br.bottom, mr.bottom) - Math.max(br.top, mr.top));
    let cy;
    if (once) { const r = once.getBoundingClientRect(), p_ = ntBtKomsu(once, -1), pr = p_ ? p_.getBoundingClientRect() : null; cy = pr ? (pr.bottom + r.top) / 2 : r.top - 4 * o; }
    else { const son = bloklar[bloklar.length - 1]; cy = son ? son.getBoundingClientRect().bottom + 4 * o : mr.top; }
    k.cizgi.hidden = !s.gecerli || cy < mr.top || cy > mr.bottom;
    const ic = (bloklar[0] || m).getBoundingClientRect();
    koy(k.cizgi, ic.left, cy - 1.5 * o, Math.min(ic.width, mr.right - ic.left - 8 * o), 3 * o);
    k.tut.hidden = true;
}
function ntBtBirak() {
    document.removeEventListener("mousemove", ntBtSurukle); document.removeEventListener("mouseup", ntBtBirak);
    const s = NT_BT.surukle, k = NT_BT.kat;
    NT_BT.surukle = null;
    if (!s || !s.basladi) return;                              /* (oynamadı: tıklama; menüyü «click» açar) */
    NT_BT.suruklendi = true; setTimeout(() => { NT_BT.suruklendi = false; }, 0);
    document.body.classList.remove("nt-bt-surukleniyor");
    if (k) { k.cizgi.hidden = true; k.golge.hidden = true; }
    if (s.gecerli) ntBtTasi(NT_BT.blok, s.once);
    ntBtYerlestir();
}
/* Alt+Shift+↑ / ↓: imlecin olduğu üst düzey blok bir yukarı / aşağı taşınır; imleç yerinde kalır. */
function ntBtTusTasi(el, yon) {
    const s0 = window.getSelection(), b = s0.rangeCount ? ntBlokUst(el, s0.anchorNode) : null;
    if (!b) return false;
    const hedef = ntBtKomsu(b, yon);
    if (!hedef) return true;
    const yer = [s0.anchorNode, s0.anchorOffset, s0.focusNode, s0.focusOffset];
    NT_BT.metin = el;
    ntBtTasi(b, yon < 0 ? hedef : ntBtKomsu(hedef, 1));
    try { s0.setBaseAndExtent(yer[0], yer[1], yer[2], yer[3]); } catch (e) { ntImlecKoy(b); }
    const r = b.getBoundingClientRect(), mr = el.getBoundingClientRect();
    if (r.top < mr.top) el.scrollTop -= mr.top - r.top + 8; else if (r.bottom > mr.bottom) el.scrollTop += r.bottom - mr.bottom + 8;
    return true;
}
/* ---- ORTAK ALANDA YENİLİKLER ---- */
function ortakBakisOku(tur) { try { return parseFloat(localStorage.getItem(ORTAK_BAKIS[tur])) || 0; } catch (e) { return 0; } }
function ortakBakisYaz(tur) { try { localStorage.setItem(ORTAK_BAKIS[tur], String(Date.now() / 1000)); } catch (e) { /* saklanamadı */ } }
/* Ortak liste ilk kez geldiğinde: bu oturumun «önceki bakış» anı sabitlenir (ilk kullanımda hiçbir şey yeni sayılmaz). */
function ortakGeldi(tur) { const o = yrmO(tur); if (o.ortakOnce === undefined && Array.isArray(o.ortak)) { const k = ortakBakisOku(tur); o.ortakOnce = k || -1; if (!k) ortakBakisYaz(tur); } }
const ortakYeniMi = (tur, n) => { const o = yrmO(tur); return o.ortakOnce > 0 && (n.zaman || 0) > o.ortakOnce; };
/* Sekme yazısı: «Ortak Notlar · 3 yeni» (ortak sekmeye girilince bakıldı sayılır; satırlardaki «Yeni» o oturumda kalır). */
function ortakSekmeYaz(tur, cip, ad) {
    const o = yrmO(tur);
    ortakGeldi(tur);
    if (o.kapsam === "ortak" && Array.isArray(o.ortak) && !o.ortakBakildi) { o.ortakBakildi = true; ortakBakisYaz(tur); }
    const adet = o.ortakBakildi || !Array.isArray(o.ortak) ? 0 : o.ortak.filter(n => ortakYeniMi(tur, n)).length;
    cip.textContent = ad + (adet ? " · " + ftBinlik(adet) + " yeni" : "");
    cip.classList.toggle("nt-kapsam-yeni", adet > 0);
}
/* ==================== STİLLER: «Normal» ve «Başlık 1 – 3» DÜZENLENİR ====================
   Her notun KENDİ stil ayarı vardır (duzen.stil = { normal | b1 | b2 | b3: { yt, boy, kalin, italik, renk } }; yalnız
   varsayılandan farklı olan yazılır). Ayar o stildeki BÜTÜN satırlara uygulanır: «Normal» notun temel yazısıdır
   (paragraf, liste, tablo; başlıklar da kendi ayarı yoksa yazı tipini, rengini ve italiğini ondan alır), başlık boyu
   verilmediyse «Normal» boyuyla orantılı kalır. Nota yazılan içerik DEĞİŞMEZ: görünüm üretilen stil kurallarıyla
   (#nt-stil-kural) verilir; seçili yazıya elle verilen yazı tipi / boy / renk stilin üstünde kalır. Ayar notla saklanır,
   ortak notta ve kopyada görünür, Word / PDF çıktısına yansır. */
const NT_STIL = [["normal", "Normal", "metin"], ["b1", "Başlık 1", "b1"], ["b2", "Başlık 2", "b2"], ["b3", "Başlık 3", "b3"]];
const NT_STIL_YT = { arial: "Arial, Helvetica, sans-serif", calibri: 'Calibri, "Segoe UI", Arial, sans-serif', verdana: "Verdana, Geneva, sans-serif", tahoma: "Tahoma, Geneva, sans-serif", times: '"Times New Roman", Times, serif',
    georgia: 'Georgia, "Times New Roman", serif', courier: '"Courier New", Courier, monospace', consolas: 'Consolas, "Courier New", monospace' };
const NT_STIL_RENK = { kirmizi: "var(--kirmizi)", turuncu: "var(--amber, #b45309)", yesil: "var(--yesil)", mavi: "var(--mavi)", mor: "#6d28d9", gri: "var(--metin-tamam)" };
const NT_STIL_ORAN = { b1: 1.818, b2: 1.454, b3: 1.182 };          /* (çıktıda başlık boyu: «Normal» boyunun katı; ekrandaki oranla aynı) */
function ntStilAyar() { const dz = NT.ortakAcik ? NT.ortakAcik.duzen : NT.acik && NT.acik.duzen; return (dz && dz.stil) || {}; }
const ntStilKalin = (ad, v) => ad === "normal" ? (v || {}).kalin === true : (v || {}).kalin !== false;
/* Görünen notun stil kuralları. Yazı tipi kuralı düşük öncelikle yazılır (:where): seçili yazıya verilen yazı tipi ve kod
   bloğunun yazı tipi üstte kalır. Boy: Not modunda ekran pikseli, Word modunda punto (1 pt = 4/3 piksel). */
function ntStilKuralYaz() {
    let st = document.getElementById("nt-stil-kural");
    if (!st) { st = document.createElement("style"); st.id = "nt-stil-kural"; document.head.appendChild(st); }
    const stil = ntStilAyar(), K = "#not-kok .nt-metin.nt-metin", F = "#kabuk :where(#not-kok .nt-metin)", satir = [];
    NT_STIL.forEach(x => { const v = stil[x[0]];
        if (!v) return;
        const et = x[0] === "normal" ? "" : " h" + x[0].slice(1), b = [];
        if (v.yt && NT_STIL_YT[v.yt]) satir.push(F + et + ", " + F + et + " * { font-family: " + NT_STIL_YT[v.yt] + "; }");
        if (/^\d+$/.test(String(v.boy || ""))) { satir.push(K + ':not([data-en="a4"])' + et + " { font-size: calc(" + v.boy + "px * var(--ekran-kat) / var(--olcek)); }");
            satir.push(K + '[data-en="a4"]' + et + " { font-size: calc(" + (Number(v.boy) * 4 / 3).toFixed(2) + "px * var(--sayfa-z)); }"); }
        if (typeof v.kalin === "boolean") b.push("font-weight: " + (v.kalin ? 700 : 400));
        if (v.italik) b.push("font-style: italic");
        if (v.renk && NT_STIL_RENK[v.renk]) b.push("color: " + NT_STIL_RENK[v.renk]);
        if (b.length) satir.push(K + et + " { " + b.join("; ") + "; }"); });
    st.textContent = satir.join("\n");
}
/* «Stil» penceresindeki kartlar stilin görünümünü taşır (yazı tipi, kalın, italik, renk; boy kartı bozmasın diye taşınmaz). */
function ntStilKartlar() {
    const stil = ntStilAyar(), n = stil.normal || {};
    NT_STIL.forEach(x => { const k = ntEl(".nt-sp-stil .nt-ab-" + x[2]);
        if (!k) return;
        const v = stil[x[0]] || {}, yt = v.yt || n.yt, renk = v.renk || n.renk;
        k.style.fontFamily = yt && NT_STIL_YT[yt] ? NT_STIL_YT[yt] : "";
        k.style.fontWeight = x[0] === "normal" ? (v.kalin ? "700" : "") : (v.kalin === false ? "400" : "");
        k.style.fontStyle = v.italik || n.italik ? "italic" : "";
        k.style.color = renk && NT_STIL_RENK[renk] ? NT_STIL_RENK[renk] : "";
        k.classList.toggle("nt-stil-ozel", !!stil[x[0]]); });
}
/* Bir stil ayarını değiştirir (alan null: stil varsayılana döner). Hemen etkilidir ve notla saklanır. */
function ntStilKoy(alan, deger) {
    if (!NT.acik || NT.ortakAcik) return;
    const dz = Object.assign({}, NT.acik.duzen || { en: "tam" }), stil = Object.assign({}, dz.stil || {}), ad = NT.stilForm.stil, v = Object.assign({}, stil[ad] || {});
    if (alan === null) delete stil[ad];
    else { if (deger === "" || deger === null || deger === undefined) delete v[alan]; else v[alan] = deger;
        if (Object.keys(v).length) stil[ad] = v; else delete stil[ad]; }
    if (Object.keys(stil).length) dz.stil = stil; else delete dz.stil;
    NT.acik.duzen = dz;
    ntStilKuralYaz(); ntStilKartlar(); ntStilFormCiz(); ntDegisti(); ntSayfalaBekle(); ntTkYerlestir();
}
function ntStilFormCiz() {
    const alan = ntEl(".nt-stil-alan");
    if (!alan) return;
    alan.textContent = "";
    const f = NT.stilForm, stil = ntStilAyar(), ac = elYap("button", "gl-cip gl-cip-tik nt-stil-duzenle" + (f.acik ? " secili" : ""), "Stilleri Düzenle");
    ac.type = "button"; ac.setAttribute("aria-pressed", f.acik ? "true" : "false"); ac.setAttribute("aria-expanded", f.acik ? "true" : "false"); ac.title = "«Normal» ve başlık stillerinin yazı tipini, boyunu, rengini değiştirin; o stildeki bütün satırlara uygulanır";
    ac.addEventListener("mousedown", e => e.preventDefault());
    ac.onclick = () => { f.acik = !f.acik; if (f.acik) f.stil = ntYakin("h1") ? "b1" : ntYakin("h2") ? "b2" : ntYakin("h3") ? "b3" : "normal"; ntStilFormCiz(); };
    alan.appendChild(ac);
    if (!f.acik) return;
    const v = stil[f.stil] || {}, form = elYap("div", "nt-stil-form"), grup = (ad, sinif) => { const g = elYap("div", "nt-stil-grup" + (sinif ? " " + sinif : "")); g.setAttribute("role", "group"); g.setAttribute("aria-label", ad); return g; };
    const cip = (yazi, sinif, secili, tikla, ipucu) => { const c = elYap("button", "gl-cip gl-cip-tik " + sinif + (secili ? " secili" : ""), yazi); c.type = "button"; c.setAttribute("aria-pressed", secili ? "true" : "false"); if (ipucu) c.title = ipucu;
        c.addEventListener("mousedown", e => e.preventDefault()); c.onclick = tikla; return c; };
    const hangi = grup("Düzenlenen stil", "nt-stil-hangi");
    NT_STIL.forEach(x => { const c = cip(x[1], "nt-stil-sec", f.stil === x[0], () => { f.stil = x[0]; ntStilFormCiz(); }, "«" + x[1] + "» stilini düzenle"); c.dataset.stil = x[0]; hangi.appendChild(c); });
    const sec = (sinif, liste, deger, ad, alan_) => { const e = document.createElement("select"); e.className = "nt-sec " + sinif; e.title = ad; e.setAttribute("aria-label", ad);
        [["", "Varsayılan"]].concat(liste.slice(1)).forEach(o => { const q = document.createElement("option"); q.value = o[0]; q.textContent = o[0] ? o[1] : ad + ": Varsayılan"; e.appendChild(q); });
        e.value = deger || ""; e.onchange = () => ntStilKoy(alan_, e.value); return e; };
    const yazi = grup("Yazı tipi ve boyu");
    yazi.append(sec("nt-stil-yt", NT_YT, v.yt, "Yazı tipi", "yt"), sec("nt-stil-boy", NT_BOY, v.boy, "Boy", "boy"));
    const kalin = ntStilKalin(f.stil, v), bicim = grup("Biçim");
    bicim.append(cip("Kalın", "nt-stil-kalin", kalin, () => ntStilKoy("kalin", f.stil === "normal" ? (kalin ? "" : true) : (kalin ? false : "")), "Bu stildeki satırlar kalın yazılır"),
        cip("İtalik", "nt-stil-italik", !!v.italik, () => ntStilKoy("italik", v.italik ? "" : true), "Bu stildeki satırlar italik yazılır"));
    const renk = grup("Stilin rengi", "nt-stil-renk");
    NT_RENK.forEach(x => { const c = cip("", "nt-renk-cip nt-stil-renk-cip", (v.renk || "") === x[0], () => ntStilKoy("renk", x[0]), x[1]); c.dataset.renk = x[0]; c.dataset.tur = "renk"; c.append(elYap("span", "nt-renk-nokta", ""), document.createTextNode(x[1])); renk.appendChild(c); });
    const sifir = gpDugme("Varsayılana Dön", "nt-stil-sifirla", () => ntStilKoy(null), "Bu stilin ayarlarını kaldır (varsayılan görünüme döner)");
    sifir.addEventListener("mousedown", e => e.preventDefault());
    sifir.disabled = !stil[f.stil];
    form.append(hangi, yazi, bicim, renk, sifir);
    alan.appendChild(form);
}
/* Çıktıdaki (Word / PDF) karşılığı: satır içi stil metni (punto). */
function ntDisariStil(ad, duzen) {
    const stil = (duzen && duzen.stil) || {}, v = stil[ad] || {}, n = stil.normal || {}, b = [];
    if (v.yt && NT_DISARI_YT[v.yt]) b.push("font-family:" + NT_DISARI_YT[v.yt]);
    if (/^\d+$/.test(String(v.boy || ""))) b.push("font-size:" + v.boy + "pt");
    else if (ad !== "normal" && /^\d+$/.test(String(n.boy || ""))) b.push("font-size:" + Math.round(Number(n.boy) * NT_STIL_ORAN[ad]) + "pt");
    if (typeof v.kalin === "boolean") b.push("font-weight:" + (v.kalin ? "bold" : "normal"));
    if (v.italik) b.push("font-style:italic");
    if (v.renk && NT_DISARI_RENK[v.renk]) b.push("color:" + NT_DISARI_RENK[v.renk]);
    return b.join(";");
}
/* ==================== TABLO: BOYUT SEÇİCİ, KENAR DENETİMLERİ, YAZIDAN TABLO ====================
   1) BOYUT SEÇİCİ («Ekle» > «Tablo»): kareli ızgarada sürükleyerek ya da tıklayarak satır × sütun seçilir.
   2) KENAR DENETİMLERİ (Notion mantığı): fare tablonun üstündeyken (ya da imleç tablodayken) tablonun ALTINDA ve SAĞINDA
      «+» çubuğu çıkar: tıklayınca bir satır / sütun ekler; SÜRÜKLEYİNCE birden çok ekler ya da sondaki BOŞ satır / sütunları
      kaldırır (dolu olan kalkmaz). Köşedeki tutamak ikisini birden yapar. Satırın solundaki ve sütunun üstündeki tutamak
      küçük bir menü açar: üste / alta (sola / sağa) ekle, sil. Denetimler notun İÇERİĞİ DEĞİLDİR (yazı alanının dışında,
      ayrı bir katmanda dururlar; kayda, dışa aktarmaya girmezler).
   3) YAZIDAN TABLO: seçili satırlar tabloya çevrilir (her satır bir tablo satırı; hücreler ayraçla bölünür). */
const NT_TB = { satir: 8, sutun: 10 };
const NT_AYRAC = [["", "Kendiliğinden"], ["\t", "Sekme"], [";", "Noktalı Virgül"], [",", "Virgül"], ["|", "Dikey Çizgi"]];
function ntTabloEkle(satir, sutun) {
    ntSeritSec("");
    const hucre = t => "<" + t + "><br></" + t + ">", st = t => "<tr>" + hucre(t).repeat(sutun) + "</tr>";
    ntSecimUygula(() => {
        /* (tablonun içinde tablo olmaz: imleç tablodaysa yeni tablo var olanın ALTINA konur) */
        const var_ = ntYakin("table"), s = window.getSelection();
        if (var_) { const r = document.createRange(); r.setStartAfter(var_); r.collapse(true); s.removeAllRanges(); s.addRange(r); }
        try { document.execCommand("insertHTML", false, "<table><tbody>" + st("th") + st("td").repeat(Math.max(0, satir - 1)) + "</tbody></table><p><br></p>"); } catch (e) { /* eklenemedi */ }
    });
}
/* Seçili yazının satırları -> hücreler. ayrac "": satırların HEPSİNDE geçen ilk ayraç (sekme, dikey çizgi, noktalı virgül,
   virgül); hiçbiri yoksa tek sütun. Sütun sınırını aşan hücreler son hücrede birleşir (yazı atılmaz). */
function ntYaziSatirlari(metin, ayrac) {
    const satirlar = String(metin || "").replace(/\r/g, "").split("\n").map(x => x.replace(/\u00a0/g, " ")).filter(x => x.trim());
    if (!satirlar.length) return { satirlar: [], ayrac: "", en: 0 };
    const a = ayrac || ["\t", "|", ";", ","].find(x => satirlar.every(y => y.indexOf(x) !== -1)) || "";
    let h = satirlar.map(x => (a ? x.split(a) : [x]).map(y => y.trim()));
    if (a === "|") h = h.map(r => { if (r.length > 1 && r[0] === "") r = r.slice(1); if (r.length > 1 && r[r.length - 1] === "") r = r.slice(0, -1); return r; }).filter(r => !r.every(y => /^:?-{2,}:?$/.test(y)));      /* (kenar çizgileri ve «---» ayraç satırı tablo değildir) */
    if (!h.length) return { satirlar: [], ayrac: a, en: 0 };
    const en = Math.min(NT_TABLO_EN_COK.sutun, Math.max.apply(null, h.map(r => r.length)));
    return { satirlar: h.map(r => { if (r.length > en) r = r.slice(0, en - 1).concat(r.slice(en - 1).join(a + " ")); while (r.length < en) r.push(""); return r; }), ayrac: a, en: en };
}
/* Seçim tabloya çevrilebilir mi? Döner: { neden } ya da { s (seçim), v (satırlar) }. */
function ntYaziTabloBak() {
    const el = ntMetinEl(), s = el ? ntSecim() : null;
    if (!s || !s.secili) return { neden: "Yazı seçili değil" };
    const kap = n => { n = n && n.nodeType === 1 ? n : n && n.parentNode; return n && n.closest ? n.closest("table, pre") : null; };
    if (kap(s.aralik.startContainer) || kap(s.aralik.endContainer) || s.aralik.cloneContents().querySelector("table, pre, img")) return { neden: "Seçimde tablo, kod bloğu ya da görsel var" };
    const v = ntYaziSatirlari(s.metin, NT.tb.ayrac);
    if (!v.satirlar.length) return { neden: "Yazı seçili değil" };
    if (v.satirlar.length > NT_TABLO_EN_COK.satir) return { neden: ftBinlik(v.satirlar.length) + " satır seçili; en çok " + NT_TABLO_EN_COK.satir };
    return { s: s, v: v };
}
function ntYaziTablo() {
    const el = ntMetinEl(), b = ntYaziTabloBak();
    if (!el || b.neden) return;
    const r = b.s.aralik, v = b.v;
    ntSeritSec("");
    ntGecmisIsle();
    /* seçimin değdiği ÜST DÜZEY bloklar: tablo ilkinin ardına konur; seçimle boşalan blok / madde kaldırılır */
    const ust = n => { while (n && n !== el && n.parentNode !== el) n = n.parentNode; return n === el ? null : n; };
    const ilk = ust(r.startContainer) || el.childNodes[r.startOffset] || null, son = ust(r.endContainer) || el.childNodes[Math.max(0, r.endOffset - 1)] || null;
    r.deleteContents();
    const tablo = document.createElement("table"), tb = document.createElement("tbody");
    v.satirlar.forEach((st, i) => { const tr = document.createElement("tr");
        st.forEach(x => { const h = document.createElement(i === 0 && NT.tb.baslik ? "th" : "td"); if (x) h.textContent = x; else h.appendChild(document.createElement("br")); tr.appendChild(h); });
        tb.appendChild(tr); });
    tablo.appendChild(tb);
    const bos = k => !!k && k.nodeType === 1 && k.isConnected && !k.textContent.trim() && !k.querySelector("img, hr, table");
    [ilk, son].forEach(k => { if (k && k.nodeType === 1 && /^(UL|OL)$/.test(k.tagName)) [...k.querySelectorAll("li")].forEach(li => { if (bos(li)) li.remove(); }); });
    if (ilk && ilk.isConnected) ilk.parentNode.insertBefore(tablo, ilk.nextSibling); else el.appendChild(tablo);
    [ilk, son].forEach(k => { if (bos(k)) k.remove(); });
    if (!tablo.nextSibling) { const y = document.createElement("p"); y.appendChild(document.createElement("br")); el.appendChild(y); }
    NT.sonSecim = null;
    el.focus({ preventScroll: true });
    const ir = document.createRange(), sc = window.getSelection();
    ir.selectNodeContents(tablo.rows[0].cells[0]); ir.collapse(false); sc.removeAllRanges(); sc.addRange(ir);
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* «Tablo» penceresi: solda boyut ızgarası, sağda «Seçili Yazıdan Tablo». */
function ntTabloSecCiz() {
    const p = ntEl(".nt-sp-tablo");
    if (!p) return;
    p.textContent = "";
    const sol = elYap("div", "nt-tb-sol"), iz = elYap("div", "nt-tb-izgara"), yazi = elYap("span", "nt-tb-yazi", "Tablo boyutu");
    iz.setAttribute("role", "group"); iz.setAttribute("aria-label", "Tablo boyutu: sürükleyerek ya da tıklayarak seçin");
    iz.style.gridTemplateColumns = "repeat(" + NT_TB.sutun + ", auto)";
    let basili = false;
    const isaretle = (r, c) => { iz.querySelectorAll(".nt-tb-kare").forEach(k => k.classList.toggle("secili", Number(k.dataset.r) <= r && Number(k.dataset.c) <= c)); yazi.textContent = r ? r + " satır × " + c + " sütun" : "Tablo boyutu"; };
    for (let r = 1; r <= NT_TB.satir; r++) for (let c = 1; c <= NT_TB.sutun; c++) {
        const k = elYap("button", "nt-tb-kare");
        k.type = "button"; k.dataset.r = String(r); k.dataset.c = String(c); k.tabIndex = r === 1 && c === 1 ? 0 : -1; k.setAttribute("aria-label", r + " satır × " + c + " sütun tablo ekle");
        k.addEventListener("mousedown", e => { e.preventDefault(); basili = true; isaretle(r, c); });
        k.addEventListener("mouseenter", () => isaretle(r, c));
        k.addEventListener("focus", () => isaretle(r, c));
        k.addEventListener("mouseup", () => { if (basili) { basili = false; ntTabloEkle(r, c); } });
        k.addEventListener("click", e => { if (e.detail === 0) ntTabloEkle(r, c); });          /* (klavye: Enter / boşluk) */
        iz.appendChild(k);
    }
    iz.addEventListener("mouseleave", () => { basili = false; isaretle(0, 0); });
    iz.addEventListener("keydown", e => { const k = e.target && e.target.closest ? e.target.closest(".nt-tb-kare") : null, d = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key];
        if (!k || !d) return;
        e.preventDefault();
        const y = iz.querySelector('.nt-tb-kare[data-r="' + Math.max(1, Math.min(NT_TB.satir, Number(k.dataset.r) + d[0])) + '"][data-c="' + Math.max(1, Math.min(NT_TB.sutun, Number(k.dataset.c) + d[1])) + '"]');
        if (y) y.focus(); });
    sol.append(iz, yazi);
    /* SEÇİLİ YAZIDAN TABLO: ayraç ve «ilk satır başlık» çipleri hemen etkilidir; olacak tablonun boyutu KODLA hesaplanır */
    const sag = elYap("div", "nt-tb-sag"), cipler = elYap("div", "nt-tb-cipler"), b = ntYaziTabloBak();
    cipler.setAttribute("role", "group"); cipler.setAttribute("aria-label", "Hücre ayracı");
    NT_AYRAC.forEach(x => { const c = elYap("button", "gl-cip gl-cip-tik nt-tb-ayrac" + (NT.tb.ayrac === x[0] ? " secili" : ""), x[1]);
        c.type = "button"; c.dataset.ayrac = x[0] === "\t" ? "sekme" : x[0]; c.setAttribute("aria-pressed", NT.tb.ayrac === x[0] ? "true" : "false"); c.title = x[0] ? "Hücreler «" + x[1].toLocaleLowerCase("tr") + "» ile ayrılır" : "Ayraç seçili yazıdan anlaşılır (satırların hepsinde geçen ilk ayraç)";
        c.addEventListener("mousedown", e => e.preventDefault()); c.onclick = () => { NT.tb.ayrac = x[0]; ntTabloSecCiz(); };
        cipler.appendChild(c); });
    const bc = elYap("button", "gl-cip gl-cip-tik nt-tb-baslik" + (NT.tb.baslik ? " secili" : ""), "İlk Satır Başlık");
    bc.type = "button"; bc.setAttribute("aria-pressed", NT.tb.baslik ? "true" : "false"); bc.title = "İlk satır tablonun başlık satırı olur";
    bc.addEventListener("mousedown", e => e.preventDefault()); bc.onclick = () => { NT.tb.baslik = !NT.tb.baslik; ntTabloSecCiz(); };
    const alt = elYap("div", "nt-tb-alt"), cevir = gpDugme("Tabloya Çevir", "nt-tb-cevir gp-ana-btn", ntYaziTablo, "Seçili satırları tabloya çevirir (her satır bir tablo satırı)");
    cevir.addEventListener("mousedown", e => e.preventDefault());
    cevir.disabled = !!b.neden;
    alt.append(cevir, elYap("span", "kts-cip " + (b.neden ? "gri" : "mavi") + " nt-tb-ozet", b.neden || b.v.satirlar.length + " satır × " + b.v.en + " sütun"));
    sag.append(elYap("b", "nt-tb-ad", "Seçili Yazıdan Tablo"), cipler, bc, alt);
    p.append(sol, sag);
}
/* ---- KENAR DENETİMLERİ ---- */
const NT_TK = { tablo: null, hucre: null, surukle: null, menu: "", gizle: null };
const NT_TK_SIMGE = { arti: '<path d="M12 5v14M5 12h14"/>', kose: '<path d="M20 9v11H9"/><path d="M20 20L8 8"/>',
    tut: '<circle cx="9" cy="7" r="1.1"/><circle cx="15" cy="7" r="1.1"/><circle cx="9" cy="12" r="1.1"/><circle cx="15" cy="12" r="1.1"/><circle cx="9" cy="17" r="1.1"/><circle cx="15" cy="17" r="1.1"/>' };
function ntTkKur(sag, metin) {
    const kat = elYap("div", "nt-tk");
    kat.hidden = true;
    const dg = (sinif, simge, ipucu) => { const b = elYap("button", "nt-tk-dg " + sinif); b.type = "button"; b.title = ipucu; b.setAttribute("aria-label", ipucu);
        b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + NT_TK_SIMGE[simge] + "</svg>";
        b.addEventListener("mouseenter", () => clearTimeout(NT_TK.gizle)); b.addEventListener("mouseleave", ntTkGizleBekle); return b; };
    [["alt", "arti", "Satır ekle; sürükleyince birden çok satır ekler ya da sondaki boş satırları kaldırır"], ["sag", "arti", "Sütun ekle; sürükleyince birden çok sütun ekler ya da sondaki boş sütunları kaldırır"],
     ["kose", "kose", "Sürükleyerek satır ve sütunu birlikte ekleyin ya da sondaki boş olanları kaldırın"]]
        .forEach(x => { const b = dg("nt-tk-" + x[0], x[1], x[2]); b.addEventListener("mousedown", e => ntTkSurukleBasla(e, x[0]));
            b.addEventListener("click", e => { if (e.detail === 0) { ntGecmisIsle(); ntTkTek(x[0]); ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); } });      /* (klavye) */
            kat.appendChild(b); });
    [["satir", "Satır: üste / alta ekle, sil"], ["sutun", "Sütun: sola / sağa ekle, sil"]].forEach(x => { const b = dg("nt-tk-" + x[0], "tut", x[1]); b.setAttribute("aria-haspopup", "true");
        b.addEventListener("mousedown", e => e.preventDefault()); b.onclick = () => { NT_TK.menu = NT_TK.menu === x[0] ? "" : x[0]; ntTkMenuCiz(); ntTkYerlestir(); }; kat.appendChild(b); });
    const boyut = elYap("span", "nt-tk-boyut", ""), menu = elYap("div", "nt-tk-menu");
    boyut.hidden = true; menu.hidden = true; menu.setAttribute("role", "menu");
    menu.addEventListener("mouseenter", () => clearTimeout(NT_TK.gizle));
    kat.append(boyut, menu);
    sag.appendChild(kat);
    NT_TK.tablo = null; NT_TK.hucre = null; NT_TK.surukle = null; NT_TK.menu = "";
    metin.addEventListener("mousemove", e => { if (NT_TK.surukle || NT_TK.menu) return;
        const h = e.target && e.target.closest ? e.target.closest("td, th") : null;
        if (h && metin.contains(h)) { clearTimeout(NT_TK.gizle); if (NT_TK.hucre !== h) { NT_TK.tablo = h.closest("table"); NT_TK.hucre = h; ntTkYerlestir(); } }
        else if (NT_TK.tablo && !(e.target && e.target.closest && e.target.closest("table") === NT_TK.tablo)) ntTkGizleBekle(); });
    metin.addEventListener("mouseleave", ntTkGizleBekle);
    metin.addEventListener("scroll", ntTkYerlestir, { passive: true });
}
/* Fare tablodan (ve denetimlerden) ayrılınca kısa süre sonra gizlenir; imleç bir tablodaysa onun denetimleri görünür kalır. */
function ntTkGizleBekle() {
    clearTimeout(NT_TK.gizle);
    NT_TK.gizle = setTimeout(() => { if (NT_TK.surukle || NT_TK.menu) return;
        const h = ntYakin("td, th");
        NT_TK.tablo = h ? h.closest("table") : null; NT_TK.hucre = h || null;
        ntTkYerlestir(); }, 450);
}
/* (imleç tabloya girince denetimler görünür; içerik değişince yerleri yenilenir: ntAracDurum'dan çağrılır) */
function ntTkImlec() {
    if (!ntEl(".nt-tk")) return;
    if (!NT_TK.surukle && !NT_TK.menu && (!NT_TK.tablo || !NT_TK.tablo.isConnected)) { const h = ntYakin("td, th"); NT_TK.tablo = h ? h.closest("table") : null; NT_TK.hucre = h || null; }
    ntTkYerlestir();
}
function ntTkYerlestir() {
    const kat = ntEl(".nt-tk"), m = ntMetinEl();
    if (!kat || !m) return;
    let t = NT_TK.tablo, h = NT_TK.hucre;
    if (t && (!t.isConnected || !m.contains(t))) { t = NT_TK.tablo = null; h = NT_TK.hucre = null; NT_TK.menu = ""; ntTkMenuCiz(); }
    if (t && (!h || !h.isConnected || h.closest("table") !== t)) h = NT_TK.hucre = t.rows[0] ? t.rows[0].cells[0] : null;
    kat.hidden = !t;
    if (!t) return;
    const o = ekranOlcegi(), k = kat.getBoundingClientRect(), tr = t.getBoundingClientRect(), mr = m.getBoundingClientRect();
    const K = 15 * o, B = 2 * o, el = x => kat.querySelector(".nt-tk-" + x);
    const koy = (e, x, y, w, hh, gor) => { e.hidden = !gor; if (!gor) return; e.style.left = ((x - k.left) / o) + "px"; e.style.top = ((y - k.top) / o) + "px"; e.style.width = (w / o) + "px"; e.style.height = (hh / o) + "px"; };
    const ust = Math.max(tr.top, mr.top), alt = Math.min(tr.bottom, mr.bottom), altGor = tr.bottom >= mr.top && tr.bottom + B + K <= mr.bottom + 1, sagGor = alt - ust > 22 * o && tr.right + B + K <= mr.right + 1;
    koy(el("alt"), tr.left, tr.bottom + B, tr.width, K, altGor);
    koy(el("sag"), tr.right + B, ust, K, alt - ust, sagGor);
    koy(el("kose"), tr.right + B, tr.bottom + B, K, K, altGor && sagGor);
    const hr = h ? h.getBoundingClientRect() : null;
    koy(el("satir"), tr.left - K - B, hr ? hr.top : 0, K, hr ? hr.height : 0, !!hr && hr.top >= mr.top - 1 && hr.bottom <= mr.bottom + 1 && tr.left - K - B >= mr.left);
    koy(el("sutun"), hr ? hr.left : 0, tr.top - K - B, hr ? hr.width : 0, K, !!hr && tr.top - K - B >= mr.top - 1);
    const menu = kat.querySelector(".nt-tk-menu"), dg = NT_TK.menu ? el(NT_TK.menu) : null;
    if (dg && !dg.hidden && !menu.hidden) { const dr = dg.getBoundingClientRect(); menu.style.left = ((NT_TK.menu === "satir" ? dr.right + B : dr.left) - k.left) / o + "px"; menu.style.top = ((NT_TK.menu === "satir" ? dr.top : dr.bottom + B) - k.top) / o + "px"; }
    else if (NT_TK.menu && (!dg || dg.hidden)) { NT_TK.menu = ""; ntTkMenuCiz(); }
    const boyut = kat.querySelector(".nt-tk-boyut");
    boyut.hidden = !NT_TK.surukle;
    if (NT_TK.surukle) { boyut.textContent = t.rows.length + " satır × " + ntTabloIzgara(t).en + " sütun"; boyut.style.left = ((tr.right - k.left) / o) + "px"; boyut.style.top = ((Math.min(tr.bottom, mr.bottom - 40 * o) + B + K + 4 * o - k.top) / o) + "px"; }
}
/* Tek tık: «alt» bir satır, «sag» bir sütun, «kose» ikisini ekler. */
function ntTkTek(tur) {
    const t = NT_TK.tablo;
    if (!t) return;
    let tamam = true;
    if (tur !== "sag") tamam = !!ntTabloSatirEkle(t, t.rows.length) && tamam;
    if (tur !== "alt") tamam = ntTabloSutunEkle(t, ntTabloIzgara(t).en) && tamam;
    NT.aracHata = tamam ? "" : NT_TABLO_SINIR_YAZI; ntAracBilgi();
}
/* Sürükleme: hedef satır / sütun sayısına kadar SONA eklenir; küçültürken yalnız sondaki BOŞ satır / sütun kalkar. */
function ntTkAyarla(t, satir, sutun) {
    let g = 0;
    if (satir !== null) { satir = Math.max(1, Math.min(NT_TABLO_EN_COK.satir, satir));
        while (t.rows.length < satir && g++ < 400) if (!ntTabloSatirEkle(t, t.rows.length)) break;
        while (t.isConnected && t.rows.length > satir && t.rows.length > 1 && g++ < 800 && ntSatirBosMu(t, t.rows.length - 1)) ntTabloSatirSil(t, t.rows.length - 1); }
    if (sutun !== null && t.isConnected) { sutun = Math.max(1, Math.min(NT_TABLO_EN_COK.sutun, sutun));
        let en = ntTabloIzgara(t).en;
        while (en < sutun && g++ < 1200) { if (!ntTabloSutunEkle(t, en)) break; en++; }
        while (t.isConnected && en > sutun && en > 1 && g++ < 1600 && ntSutunBosMu(t, en - 1)) { ntTabloSutunSil(t, en - 1); en--; } }
}
function ntTkSurukleBasla(e, tur) {
    e.preventDefault();
    const t = NT_TK.tablo;
    if (!t || e.button) return;
    const o = ekranOlcegi(), son = t.rows[t.rows.length - 1].getBoundingClientRect();
    NT_TK.surukle = { tur: tur, x: e.clientX, y: e.clientY, satir: t.rows.length, sutun: ntTabloIzgara(t).en, adimY: Math.max(18 * o, son.height), adimX: 56 * o, oynadi: false, once: t.outerHTML };
    NT_TK.menu = ""; ntTkMenuCiz();
    ntGecmisIsle();
    document.addEventListener("mousemove", ntTkSurukle, true);
    document.addEventListener("mouseup", ntTkBirak, true);
    document.getElementById("not-kok").classList.add("nt-tk-suruklenir");
}
function ntTkSurukle(e) {
    const s = NT_TK.surukle, t = NT_TK.tablo;
    if (!s || !t || !t.isConnected) return;
    const dx = e.clientX - s.x, dy = e.clientY - s.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) s.oynadi = true;
    if (!s.oynadi) return;
    ntTkAyarla(t, s.tur !== "sag" ? s.satir + Math.round(dy / s.adimY) : null, s.tur !== "alt" ? s.sutun + Math.round(dx / s.adimX) : null);
    ntTkYerlestir();
}
function ntTkBirak() {
    const s = NT_TK.surukle, t = NT_TK.tablo;
    document.removeEventListener("mousemove", ntTkSurukle, true);
    document.removeEventListener("mouseup", ntTkBirak, true);
    const kok = document.getElementById("not-kok");
    if (kok) kok.classList.remove("nt-tk-suruklenir");
    NT_TK.surukle = null;
    if (!s || !t || !t.isConnected) { ntTkYerlestir(); return; }
    if (!s.oynadi) ntTkTek(s.tur);
    if (t.outerHTML !== s.once) { ntIcerikDegisti(true); ntGecmisIsle(); }
    ntAracDurum();
}
function ntTkMenuCiz() {
    const mn = ntEl(".nt-tk-menu");
    if (!mn) return;
    mn.textContent = "";
    const t = NT_TK.tablo, h = NT_TK.hucre, p = t && h && NT_TK.menu ? ntTabloIzgara(t).yer.get(h) : null;
    mn.hidden = !p;
    ["satir", "sutun"].forEach(x => { const b = ntEl(".nt-tk-" + x); if (b) b.setAttribute("aria-expanded", p && NT_TK.menu === x ? "true" : "false"); });
    if (!p) { NT_TK.menu = ""; return; }
    const baslik = [...t.rows[p.r].cells].every(c => c.tagName === "TH");
    (NT_TK.menu === "satir" ? [baslik ? null : ["ust", "Üste Satır Ekle"], ["alt", "Alta Satır Ekle"], ["sil", "Satırı Sil"]] : [["sol", "Sola Sütun Ekle"], ["sag", "Sağa Sütun Ekle"], ["sil", "Sütunu Sil"]]).filter(Boolean)
        .forEach(x => { const b = elYap("button", "nt-tk-oge nt-tk-" + NT_TK.menu + "-" + x[0], x[1]); b.type = "button"; b.setAttribute("role", "menuitem");
            b.addEventListener("mousedown", e => e.preventDefault()); b.onclick = () => ntTkIslem(NT_TK.menu, x[0]); mn.appendChild(b); });
}
function ntTkIslem(tur, is) {
    const t = NT_TK.tablo, h = NT_TK.hucre, p = t && h ? ntTabloIzgara(t).yer.get(h) : null;
    NT_TK.menu = "";
    if (!p) { ntTkMenuCiz(); return; }
    ntGecmisIsle();
    let tamam = true;
    if (tur === "satir") { if (is === "sil") ntTabloSatirSil(t, p.r); else tamam = !!ntTabloSatirEkle(t, is === "ust" ? p.r : p.r + p.rs); }
    else if (is === "sil") ntTabloSutunSil(t, p.c); else tamam = ntTabloSutunEkle(t, is === "sol" ? p.c : p.c + p.cs);
    NT.aracHata = tamam ? "" : NT_TABLO_SINIR_YAZI; ntAracBilgi();
    ntTkMenuCiz();
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* (menü: dışına basınca / Esc ile kapanır; pencere boyu değişince denetimlerin yeri yenilenir) */
document.addEventListener("mousedown", e => { if (!NT_TK.menu) return; const t = e.target; if (t && t.closest && (t.closest(".nt-tk-menu") || t.closest(".nt-tk-satir") || t.closest(".nt-tk-sutun"))) return; NT_TK.menu = ""; ntTkMenuCiz(); }, true);
document.addEventListener("keydown", e => { if (e.key === "Escape" && NT_TK.menu) { NT_TK.menu = ""; ntTkMenuCiz(); } });
window.addEventListener("resize", () => { if (NT_TK.tablo) ntTkYerlestir(); });
function ntAracCiz(kap) {
    kap.textContent = "";
    NT_SERIT.filter(x => x[0] !== "duzen").forEach(x => { const p = elYap("div", "nt-sp nt-sp-" + x[0]); p.id = "nt-sp-" + x[0]; p.dataset.sekme = x[0]; p.setAttribute("role", "group"); p.setAttribute("aria-label", x[1]); p.hidden = x[0] !== "giris";
        (x[2] || []).forEach(g => p.appendChild(g ? ntAracGrup(g[0], g[1]) : elYap("div", "nt-ag-kir", "")));       /* (null: alt satıra geç) */
        if (x[0] === "stil") p.appendChild(elYap("div", "nt-stil-alan", ""));        /* («Stilleri Düzenle»: ntStilFormCiz) */
        /* (açılır pencereden bir araç seçilince pencere kapanır) */
        if (x[0] !== "giris") p.addEventListener("click", e => { if (e.target && e.target.closest && e.target.closest(".nt-ab")) setTimeout(() => { if (NT.serit === x[0]) ntSeritSec(""); }, 0); });
        kap.appendChild(p); });
    /* «Tablo» penceresi (boyut seçici + seçili yazıdan tablo): «Ekle» > «Tablo» açar; açılırken çizilir */
    const tb = elYap("div", "nt-sp nt-sp-tablo");
    tb.id = "nt-sp-tablo"; tb.dataset.sekme = "tablo"; tb.setAttribute("role", "group"); tb.setAttribute("aria-label", "Tablo ekle"); tb.hidden = true;
    kap.appendChild(tb);
    const ek = elYap("div", "nt-arac-ek");
    ek.hidden = true;
    kap.appendChild(ek);
}
/* Düğmelerin basılı / kapalı hali ve bağlama göre ek düğmeler (imleç tablodaysa tablo, görsel seçiliyse görsel) */
/* Yüzen araçların yeri: yazı alanının ÜST kenarı. İmleç (ya da seçili görsel) tam orada kalıp araçların altında kalacaksa
   alt kenara iner; yer bir kez seçilince imleç yeniden altında kalmadıkça değişmez (gidip gelmez). Yazı hiç kaymaz. */
function ntYuzenYer() {
    const ic = ntEl(".nt-yuzen-ic"), m = ntMetinEl();
    if (!ic || !m) return;
    const yuk = ic.offsetHeight;
    if (!yuk) { ic.classList.remove("nt-yuzen-alt"); ic.style.top = ""; return; }
    const olcek = ekranOlcegi() || 1, mr = m.getBoundingClientRect(), sc = window.getSelection(), boy = m.clientHeight, pay = yuk + 14;
    let k = NT.seciliGorsel && m.contains(NT.seciliGorsel) ? NT.seciliGorsel.getBoundingClientRect() : null;
    if (!k && sc && sc.rangeCount && m.contains(sc.anchorNode)) { const r = sc.getRangeAt(0); k = r.getBoundingClientRect();
        if (!k.height && !k.width) { const d = r.startContainer.nodeType === 1 ? r.startContainer : r.startContainer.parentElement; k = d && d !== m ? d.getBoundingClientRect() : null; } }
    let alt = ic.classList.contains("nt-yuzen-alt");
    if (k) { const ustte = (k.top - mr.top) / olcek < pay, dipte = (k.bottom - mr.top) / olcek > boy - pay;
        if (ustte && !dipte) alt = true; else if (dipte && !ustte) alt = false; }
    ic.classList.toggle("nt-yuzen-alt", alt);
    ic.style.top = alt ? Math.max(6, boy - yuk - 8) + "px" : "";
}
/* «Dışa Aktar» seçenekleri açıkken dışarı tıklanınca kapanır (açılır pencere gibi). */
document.addEventListener("pointerdown", e => { if (NT.disariAcik && e.target && e.target.closest && !e.target.closest(".nt-disari-satir") && !e.target.closest(".nt-disari-dugme")) { NT.disariAcik = false; ntDisariCiz(); } }, true);
function ntAracDurum() {
    const kap = ntEl(".nt-arac"), el = ntMetinEl();
    if (!kap || !el) return;
    ntTkImlec();                                     /* (tablonun kenar denetimleri: imleç tablodaysa görünür; yerleri yenilenir) */
    const s = window.getSelection(), icinde = !!(s.rangeCount && el.contains(s.anchorNode));
    const durum = k => { try { return icinde && document.queryCommandState(k); } catch (e) { return false; } };
    const bas = (k, v) => { const b = kap.querySelector(".nt-ab-" + k); if (b) b.setAttribute("aria-pressed", v ? "true" : "false"); };
    bas("kalin", durum("bold")); bas("italik", durum("italic")); bas("alti", durum("underline")); bas("ustu", durum("strikeThrough"));
    const liste = ntYakin("ul, ol"), blok = ntYakin("p, h1, h2, h3, pre, li, td, th");
    bas("madde", liste && liste.tagName === "UL" && liste.dataset.tur !== "yap"); bas("numara", liste && liste.tagName === "OL"); bas("yap", liste && liste.dataset.tur === "yap");
    ["h1", "h2", "h3"].forEach((h, i) => bas("b" + (i + 1), !!ntYakin(h)));
    bas("metin", !!blok && blok.tagName === "P" && !ntYakin("blockquote:not([data-not])"));
    bas("alinti", !!ntYakin("blockquote:not([data-not])")); bas("yapiskan", !!ntYakin("blockquote[data-not]")); bas("kod", !!ntYakin("pre")); bas("vurgu", !!ntYakin("mark")); bas("bag", !!ntYakin("a"));
    const hb = ntYakin("p, h1, h2, h3"), hz = hb ? hb.dataset.hiza || "sol" : "";
    bas("sol", hz === "sol"); bas("orta", hz === "orta"); bas("sag", hz === "sag"); bas("iki", hz === "iki");
    bas("ust", durum("superscript")); bas("alt", durum("subscript"));
    /* açılır listeler imlecin olduğu yerin biçimini gösterir */
    const secKoy = (k, v) => { const e = kap.querySelector(".nt-sec-" + k); if (e && document.activeElement !== e) e.value = [...e.options].some(o => o.value === v) ? v : ""; };
    const sp = a => { const y = ntYakin("span[" + a + "]"); const v = y ? y.getAttribute(a) : ""; return v === "varsayilan" ? "" : v; };
    if (icinde) { secKoy("yt", sp("data-yt")); secKoy("boy", sp("data-boy")); secKoy("aralik", hb ? hb.dataset.aralik || "" : ""); }
    secKoy("en", (NT.acik && NT.acik.duzen && NT.acik.duzen.en) || "tam");
    const g = ntEl(".nt-ab-geri"), i = ntEl(".nt-ab-ileri");
    /* «Stil» düğmesinde imlecin olduğu satırın stili yazar */
    const stilAd = ntEl(".nt-panel-stil .nt-serit-ad");
    if (stilAd) stilAd.textContent = ntYakin("h1") ? "Başlık 1" : ntYakin("h2") ? "Başlık 2" : ntYakin("h3") ? "Başlık 3" : "Normal";
    if (g) g.disabled = !(NT.gecmisNo > 0 || NT.gecmisZ || (NT.gecmis[NT.gecmisNo] && NT.gecmis[NT.gecmisNo].html !== el.innerHTML.replace(/ class="secili"/g, "")));
    if (i) i.disabled = NT.gecmisNo >= NT.gecmis.length - 1;
    const gorsel = NT.seciliGorsel && el.contains(NT.seciliGorsel) ? NT.seciliGorsel : null, tablo = gorsel ? null : ntYakin("table");
    const kodBlok = gorsel || tablo ? null : ntYakin("pre"), yapiskan = gorsel || tablo || kodBlok ? null : ntYakin("blockquote[data-not]");
    const baglam = gorsel ? (gorsel.dataset.tahta ? "tahta" : "gorsel") : tablo ? "tablo" : kodBlok ? "kod" : yapiskan ? "not" : "", ek = ntEl(".nt-arac-ek");
    if (ek && baglam === "not" && ek.dataset.baglam === "not") ntYapiskanDurum(ek, yapiskan);
    if (ek && ek.dataset.baglam !== baglam) {
        ek.dataset.baglam = baglam;
        ek.textContent = "";
        ek.hidden = !baglam;
        if (baglam === "tablo") {
            ek.appendChild(elYap("b", "nt-arac-ad", "Tablo"));
            [["satir", "Satır Ekle", "Altına satır ekle"], ["sutun", "Sütun Ekle", "Sağına sütun ekle"], ["satirsil", "Satırı Sil", "İmlecin olduğu satırı sil"], ["sutunsil", "Sütunu Sil", "İmlecin olduğu sütunu sil"],
             ["birsag", "Sağla Birleştir", "İmlecin olduğu hücreyi sağındaki hücreyle birleştir"], ["biralt", "Altla Birleştir", "İmlecin olduğu hücreyi altındaki hücreyle birleştir"], ["ayir", "Hücreyi Ayır", "Birleştirilmiş hücreyi yeniden ayır"],
             ["siraart", "A → Z", "İmlecin sütununa göre küçükten büyüğe sırala (başlık ve «Toplam» satırı yerinde kalır)"], ["siraazal", "Z → A", "İmlecin sütununa göre büyükten küçüğe sırala"],
             ["toplam", "Toplam Satırı", "Sayı sütunlarının toplamını son satıra yaz (yeniden basınca güncellenir)"],
             ["sil", "Tabloyu Sil", "Tablonun tamamını sil"]]
                .forEach(x => ek.appendChild(ntAracDugme("t-" + x[0], x[1], x[2], 0, () => ntTablo(x[0]))));
        } else if (baglam === "not") {
            /* YAPIŞKAN NOT: rengi, yeri, «Nottan Çık», «Notu Sil» */
            ek.appendChild(elYap("b", "nt-arac-ad", "Yapışkan Not"));
            const degis = (ad, v) => { const q = ntYakin("blockquote[data-not]"); if (!q) return; ntGecmisIsle(); if (v) q.setAttribute(ad, v); else q.removeAttribute(ad); if (ad === "data-not") NT.sonNotRenk = v; ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); };
            NT_NOT_RENK.forEach(x => ek.appendChild(ntAracDugme("n-" + x[0], x[1], x[1] + " not", 0, () => degis("data-not", x[0]))));
            NT_NOT_YER.forEach(x => ek.appendChild(ntAracDugme("n-yer-" + (x[0] || "satir"), x[1], x[2], 0, () => degis("data-yer", x[0]))));
            ek.appendChild(ntAracDugme("n-cik", "Nottan Çık", "Notun altında yeni bir paragraf aç (Ctrl+Enter)", 0, () => { const q = ntYakin("blockquote[data-not]"); if (q) ntKodCik(q); }));
            ek.appendChild(ntAracDugme("n-sil", "Notu Sil", "Yapışkan notu yazısıyla birlikte sil", 0, () => { const q = ntYakin("blockquote[data-not]"), e2 = ntMetinEl(); if (!q || !e2) return; ntGecmisIsle();
                const sonra = q.nextElementSibling || q.previousElementSibling; q.remove(); if (!e2.firstChild) { const y = document.createElement("p"); y.appendChild(document.createElement("br")); e2.appendChild(y); }
                const hedef = sonra && sonra.isConnected ? sonra : e2.firstChild, r = document.createRange(); r.selectNodeContents(hedef); r.collapse(true); const sc = window.getSelection(); sc.removeAllRanges(); sc.addRange(r);
                ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); }));
            ntYapiskanDurum(ek, yapiskan);
        } else if (baglam === "kod") {
            /* KOD BLOĞU: dil etiketi (bloğun sağ üstünde görünür), «Kopyala», «Koddan Çık» */
            ek.appendChild(elYap("b", "nt-arac-ad", "Kod"));
            NT_KOD_DIL.forEach(x => ek.appendChild(ntAracDugme("k-" + (x[0] || "duz"), x[1], x[0] ? x[1] + " kodu olarak etiketle" : "Dil etiketi yok", 0, () => { const pr = ntYakin("pre"); if (!pr) return; ntGecmisIsle(); if (x[0]) pr.setAttribute("data-dil", x[0]); else pr.removeAttribute("data-dil"); ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); })));
            ek.appendChild(ntAracDugme("k-kopyala", "Kopyala", "Kod bloğunun yazısını panoya kopyala", 0, () => { const pr = ntYakin("pre"); if (pr) ntKodKopyala(pr, ek.querySelector(".nt-ab-k-kopyala")); }));
            ek.appendChild(ntAracDugme("k-cik", "Koddan Çık", "Bloğun altında yeni bir paragraf aç (Ctrl+Enter)", 0, () => { const pr = ntYakin("pre"); if (pr) ntKodCik(pr); }));
        } else if (baglam === "gorsel" || baglam === "tahta") {
            ek.appendChild(elYap("b", "nt-arac-ad", baglam === "tahta" ? "Tahta" : "Görsel"));
            const boy = en => { const gg = NT.seciliGorsel; if (!gg) return; ntGecmisIsle(); if (en) gg.setAttribute("data-en", en); else gg.removeAttribute("data-en"); ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); };
            [["", "Özgün", "Görselin kendi boyu"], ["25", "%25", "Genişliğin dörtte biri"], ["50", "%50", "Genişliğin yarısı"], ["75", "%75", "Genişliğin dörtte üçü"], ["100", "%100", "Tam genişlik"]]
                .forEach(x => ek.appendChild(ntAracDugme("g-" + (x[0] || "ozgun"), x[1], x[2], 0, () => boy(x[0]))));
            if (baglam === "tahta") ek.appendChild(ntAracDugme("g-ac", "Tahtayı Aç", "Bu tahtayı Tasarım Tahtası sayfasında aç", 0, () => { const gg = NT.seciliGorsel; if (gg && gg.dataset.tahta) ntTahtayaGit(gg.dataset.tahta); }));
            ek.appendChild(ntAracDugme("g-sil", baglam === "tahta" ? "Nottan Çıkar" : "Görseli Sil", baglam === "tahta" ? "Tahtayı nottan çıkar (tahtanın kendisi silinmez)" : "Görseli nottan çıkar", 0, () => { const gg = NT.seciliGorsel; if (!gg) return; ntGecmisIsle(); gg.remove(); NT.seciliGorsel = null; ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); }));
        }
    }
    if (tablo && ek) {                                   /* birleştirme / ayırma düğmeleri yalnız yapılabilecekken açıktır */
        const hc = ntYakin("td, th"), ac = (k, v) => { const b = ek.querySelector(".nt-ab-t-" + k); if (b) b.disabled = !v; };
        ac("birsag", !!(hc && ntBirlesecek(hc, "sag"))); ac("biralt", !!(hc && ntBirlesecek(hc, "alt"))); ac("ayir", !!(hc && ((hc.colSpan || 1) > 1 || (hc.rowSpan || 1) > 1)));
    }
    if (kodBlok && ek) NT_KOD_DIL.forEach(x => { const b = ek.querySelector(".nt-ab-k-" + (x[0] || "duz")); if (b) b.setAttribute("aria-pressed", (kodBlok.getAttribute("data-dil") || "") === x[0] ? "true" : "false"); });
    if (gorsel && ek) ["", "25", "50", "75", "100"].forEach(en => { const b = ek.querySelector(".nt-ab-g-" + (en || "ozgun")); if (b) b.setAttribute("aria-pressed", (gorsel.getAttribute("data-en") || "") === en ? "true" : "false"); });
    ntYuzenYer();
}
function ntGorselSec(g) {
    const el = ntMetinEl();
    if (el) el.querySelectorAll("img.secili").forEach(x => { if (x !== g) x.classList.remove("secili"); });
    NT.seciliGorsel = g || null;
    if (g) g.classList.add("secili");
    ntAracDurum();
}
/* Düzenleyicinin olayları */
/* ---- KOD BLOĞU yardımcıları ---- */
/* Bloğun altında paragraf açar ve imleci oraya koyar (blok notun sonundaysa çıkmanın tek yolu budur). */
function ntKodCik(pr) {
    const el = ntMetinEl();
    if (!el || !pr || !pr.parentNode) return;
    ntGecmisIsle();
    const y = document.createElement("p");
    y.appendChild(document.createElement("br"));
    pr.parentNode.insertBefore(y, pr.nextSibling);
    const r = document.createRange(); r.selectNodeContents(y); r.collapse(true);
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* Kod panoya kopyalanır; pano izni yoksa (çerçeve içinde olabilir) tarayıcının kopyalama komutuna düşülür. Not değişmez. */
function ntKodKopyala(pr, dugme) {
    const yazi = String(pr.innerText || "").replace(/\u00a0/g, " ").replace(/\n$/, "");
    const bitti = ok => { if (!dugme) return; dugme.textContent = ok ? "Kopyalandı" : "Kopyalanamadı"; clearTimeout(dugme.ntZaman); dugme.ntZaman = setTimeout(() => { dugme.textContent = "Kopyala"; }, 1600); };
    const eski = () => { try { const s = window.getSelection(), once = s.rangeCount ? s.getRangeAt(0).cloneRange() : null, r = document.createRange(); r.selectNodeContents(pr); s.removeAllRanges(); s.addRange(r);
        const ok = document.execCommand("copy"); s.removeAllRanges(); if (once) s.addRange(once); bitti(ok); } catch (e) { bitti(false); } };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(yazi).then(() => bitti(true), eski); else eski();
}
/* ---- «/» HIZLI EKLEME MENÜSÜ: boş satırın başında «/» yazınca blok türleri listelenir; yazdıkça süzülür. Ok tuşlarıyla
   gezilir, Enter (ya da tıklama) seçileni uygular ve «/…» yazısını siler; Esc menüyü kapatır (yazı kalır). ---- */
const NT_EGIK = [["b1", "Başlık 1", "baslik h1"], ["b2", "Başlık 2", "baslik h2"], ["b3", "Başlık 3", "baslik h3"], ["madde", "Madde listesi", "liste madde"], ["numara", "Numaralı liste", "liste numara sirali"],
    ["yap", "Yapılacak listesi", "liste yapilacak onay kutusu gorev"], ["tablo", "Tablo", "tablo"], ["kod", "Kod bloğu", "kod sql python"], ["alinti", "Alıntı", "alinti"], ["ayrac", "Ayraç çizgisi", "ayrac cizgi"], ["gorsel", "Görsel", "gorsel resim"], ["tahta", "Tasarım Tahtası", "tahta cizim sema"], ["calisma", "Çalışma özeti", "calisma ozet adim akis"], ["yapiskan", "Yapışkan not", "yapiskan not renkli kutu"], ["sayfasonu", "Sayfa sonu", "sayfa sonu kesme yeni sayfa"], ["tarih", "Bugünün tarihi", "tarih bugun gun"], ["saat", "Tarih ve saat", "saat zaman simdi tarih"], ["formul", "Formül", "formul denklem latex matematik kesir"]];
const ntEgikSade = t => String(t || "").toLocaleLowerCase("tr-TR").replace(/[çğıöşü]/g, h => ({ "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u" })[h]);
function ntEgikKapat() { NT.egik = null; const m = ntEl(".nt-egik"); if (m) m.remove(); }
/* İmleç, doğrudan notun içindeki bir paragrafın BAŞINDAKİ «/sözcük» yazısının sonundaysa menü açılır / süzülür; değilse kapanır. */
function ntEgikBak(el) {
    const s = window.getSelection(), n = s.rangeCount && s.isCollapsed ? s.anchorNode : null, blok = n && n.nodeType === 3 ? n.parentNode : null;
    const on = blok && !n.previousSibling && blok.parentNode === el && blok.tagName === "P" ? n.nodeValue.slice(0, s.anchorOffset).replace(/\u00a0/g, " ") : "";
    const m = /^\/([a-zA-ZçğıöşüÇĞİÖŞÜ0-9 ]{0,20})$/.exec(on);
    if (!m || s.anchorOffset !== n.nodeValue.length) { if (NT.egik) ntEgikKapat(); return; }
    const sorgu = ntEgikSade(m[1]).trim(), liste = NT_EGIK.filter(x => !sorgu || ntEgikSade(x[1]).indexOf(sorgu) !== -1 || x[2].indexOf(sorgu) !== -1);
    if (!liste.length) { ntEgikKapat(); return; }
    const eskiKod = NT.egik && liste[NT.egik.no] ? NT.egik.liste[NT.egik.no] && NT.egik.liste[NT.egik.no][0] : "";
    NT.egik = { dugum: n, uz: s.anchorOffset, liste: liste, no: Math.max(0, liste.findIndex(x => x[0] === eskiKod)) };
    ntEgikCiz();
}
function ntEgikCiz() {
    const sag = ntEl(".nt-sag"), e = NT.egik;
    let m = ntEl(".nt-egik");
    if (!sag || !e) return;
    if (!m) { m = elYap("div", "nt-egik"); m.setAttribute("role", "listbox"); m.setAttribute("aria-label", "Eklenecek blok"); m.addEventListener("mousedown", ev => ev.preventDefault()); sag.appendChild(m); }
    m.textContent = "";
    e.liste.forEach((x, i) => { const b = elYap("button", "nt-egik-oge" + (i === e.no ? " secili" : ""), x[1]); b.type = "button"; b.setAttribute("role", "option"); b.setAttribute("aria-selected", i === e.no ? "true" : "false"); b.dataset.komut = x[0];
        b.onclick = () => ntEgikUygula(i); m.appendChild(b); });
    /* yer: imlecin hemen altı (sayfa ölçekli çizilebilir: ekran pikseli kutunun gerçek genişliğine oranlanır) */
    const r = document.createRange(); r.setStart(e.dugum, 0); r.setEnd(e.dugum, Math.min(e.uz, e.dugum.nodeValue.length));
    const k = r.getBoundingClientRect(), p = sag.getBoundingClientRect(), olcek = (p.width || 1) / (sag.offsetWidth || 1);
    let sol = (k.left - p.left) / olcek, ust = (k.bottom - p.top) / olcek + 4;
    if (ust + m.offsetHeight > sag.clientHeight - 6) ust = Math.max(6, (k.top - p.top) / olcek - m.offsetHeight - 4);      /* altta yer yoksa imlecin ÜSTÜNE */
    m.style.left = Math.max(6, Math.min(sag.clientWidth - m.offsetWidth - 6, sol)) + "px"; m.style.top = ust + "px";
    const sec = m.querySelector(".secili"); if (sec && sec.scrollIntoView) sec.scrollIntoView({ block: "nearest" });
}
function ntEgikTus(e) {
    const g = NT.egik;
    if (!g) return false;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); g.no = (g.no + (e.key === "ArrowDown" ? 1 : -1) + g.liste.length) % g.liste.length; ntEgikCiz(); return true; }
    if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); ntEgikUygula(g.no); return true; }
    if (e.key === "Escape") { e.preventDefault(); ntEgikKapat(); return true; }
    return false;
}
function ntEgikUygula(i) {
    const g = NT.egik, el = ntMetinEl();
    if (!g || !el || !g.liste[i] || !g.dugum.isConnected) { ntEgikKapat(); return; }
    const komut = g.liste[i][0], n = g.dugum, blok = n.parentNode;
    ntEgikKapat();
    ntGecmisIsle();
    const r = document.createRange();
    r.setStart(n, 0); r.setEnd(n, Math.min(g.uz, n.nodeValue.length)); r.deleteContents();
    if (!blok.textContent && !blok.querySelector("br")) blok.appendChild(document.createElement("br"));
    const r2 = document.createRange(); r2.selectNodeContents(blok); r2.collapse(true);
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r2);
    ntKomut(komut);
}
/* ---- BUL / DEĞİŞTİR: açık notun yazısında arama. Eşleşmeler notun içeriğine DOKUNULMADAN işaretlenir (tarayıcının
   «özel işaretleme» özelliği; desteklenmiyorsa yalnız bulunulan eşleşme seçilir). Eşleşme tek bir yazı parçasının içinde
   aranır: bir sözcüğün yarısı kalın yarısı değilse o sözcük bulunmaz. Büyük / küçük harf ayrımı isteğe bağlıdır
   (ayrım yokken Türkçe kurallarıyla: I - ı, İ - i). Değiştirme biçimi korur ve «Geri al» ile geri alınır. ---- */
const ntBulKucuk = t => NT.bul.harf ? t : t.toLocaleLowerCase("tr-TR");
function ntBulTara(yeriKoru) {
    const el = ntMetinEl(), b = NT.bul;
    b.esler = [];
    if (el && b.acik && b.aranan) {
        const aranan = ntBulKucuk(b.aranan), gez = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let d;
        while ((d = gez.nextNode()) && b.esler.length < 2000) {
            const yazi = ntBulKucuk(d.nodeValue);
            if (yazi.length !== d.nodeValue.length) continue;      /* (küçültme uzunluğu değiştirdiyse yerler kayar: o parça atlanır) */
            for (let i = yazi.indexOf(aranan); i !== -1 && b.esler.length < 2000; i = yazi.indexOf(aranan, i + aranan.length)) b.esler.push({ dugum: d, bas: i, son: i + aranan.length });
        }
    }
    b.no = !b.esler.length ? -1 : yeriKoru && b.no >= 0 ? Math.min(b.no, b.esler.length - 1) : 0;
    ntBulIsaretle();
    ntBulDurum();
}
const ntBulAralik = e => { const r = document.createRange(); r.setStart(e.dugum, e.bas); r.setEnd(e.dugum, e.son); return r; };
function ntBulIsaretle() {
    const b = NT.bul;
    try {
        if (!(window.CSS && CSS.highlights && window.Highlight)) return;
        CSS.highlights.delete("nt-bul"); CSS.highlights.delete("nt-bul-secili");
        if (!b.acik || !b.esler.length) return;
        const hepsi = new Highlight();
        b.esler.forEach((e, i) => { if (i !== b.no) hepsi.add(ntBulAralik(e)); });
        CSS.highlights.set("nt-bul", hepsi);
        if (b.no >= 0) CSS.highlights.set("nt-bul-secili", new Highlight(ntBulAralik(b.esler[b.no])));
    } catch (e) { /* (işaretleme desteklenmiyor) */ }
}
function ntBulDurum() {
    const b = NT.bul, say = ntEl(".nt-bul-sayi");
    if (say) { say.textContent = !b.aranan ? "" : b.esler.length ? ftBinlik(b.no + 1) + " / " + ftBinlik(b.esler.length) : "Sonuç yok"; say.hidden = !b.aranan; say.classList.toggle("sari", !!b.aranan && !b.esler.length); say.classList.toggle("gri", !b.aranan || !!b.esler.length); }
    [".nt-bul-onceki", ".nt-bul-sonraki", ".nt-bul-degistir", ".nt-bul-tumu"].forEach(sn => { const d = ntEl(sn); if (d) d.disabled = !b.esler.length; });
}
/* Bulunulan eşleşme görünen alana getirilir (odak arama kutusunda kalır). */
function ntBulGit(yon) {
    const b = NT.bul;
    if (!b.esler.length) return;
    b.no = (b.no + yon + b.esler.length) % b.esler.length;
    const ust = b.esler[b.no].dugum.parentElement;
    if (ust && ust.scrollIntoView) ust.scrollIntoView({ block: "nearest" });
    ntBulIsaretle(); ntBulDurum();
}
function ntBulDegistir(tumu) {
    const el = ntMetinEl(), b = NT.bul;
    if (!el || !b.esler.length || b.no < 0) return 0;
    ntGecmisIsle();
    let adet = 0, sonra = null;
    if (tumu) {                                          /* her yazı parçasında SONDAN başa: önceki eşleşmelerin yeri kaymaz */
        for (let i = b.esler.length - 1; i >= 0; i--) { const e = b.esler[i]; e.dugum.nodeValue = e.dugum.nodeValue.slice(0, e.bas) + b.yeni + e.dugum.nodeValue.slice(e.son); adet++; }
    } else { const e = b.esler[b.no]; e.dugum.nodeValue = e.dugum.nodeValue.slice(0, e.bas) + b.yeni + e.dugum.nodeValue.slice(e.son); adet = 1; sonra = { dugum: e.dugum, konum: e.bas + b.yeni.length }; }
    clearTimeout(b.zaman);
    ntIcerikDegisti(true);
    clearTimeout(b.zaman);
    ntGecmisIsle();
    ntBulTara(true);
    /* (tek değiştirmeden sonra, yazılan yeni yazının ARDINDAKİ ilk eşleşmeye geçilir: yeni yazı aranan sözcüğü içerse de aynı yerde dönülmez) */
    if (sonra && b.esler.length) { const i = b.esler.findIndex(x => (x.dugum === sonra.dugum && x.bas >= sonra.konum) || (x.dugum !== sonra.dugum && (sonra.dugum.compareDocumentPosition(x.dugum) & Node.DOCUMENT_POSITION_FOLLOWING)));
        b.no = i === -1 ? 0 : i; ntBulIsaretle(); ntBulDurum(); }
    ntAracDurum();
    return adet;
}
function ntBulCiz() {
    const kap = ntEl(".nt-bul"), b = NT.bul, dugme = ntEl(".nt-ab-bul");
    if (dugme) dugme.setAttribute("aria-pressed", b.acik ? "true" : "false");
    if (!kap) return;
    kap.hidden = !b.acik;
    kap.textContent = "";
    if (!b.acik) { ntBulIsaretle(); return; }
    const giris = (sinif, deger, yer, etiket) => { const g = document.createElement("input"); g.type = "text"; g.className = "nt-bul-kutu " + sinif; g.value = deger; g.placeholder = yer; g.maxLength = 200; g.spellcheck = false; g.setAttribute("aria-label", etiket); return g; };
    const ara = giris("nt-bul-aranan", b.aranan, "Bul", "Notta aranacak yazı"), yeni = giris("nt-bul-yeni", b.yeni, "Yerine", "Yerine yazılacak yazı");
    ara.oninput = () => { b.aranan = ara.value; ntBulTara(false); };
    ara.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); ntBulGit(e.shiftKey ? -1 : 1); } else if (e.key === "Escape") { e.preventDefault(); ntBulKapat(); } };
    yeni.oninput = () => { b.yeni = yeni.value; };
    yeni.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); ntBulDegistir(false); } else if (e.key === "Escape") { e.preventDefault(); ntBulKapat(); } };
    const harf = elYap("button", "gl-cip gl-cip-tik nt-bul-harf" + (b.harf ? " secili" : ""), "Büyük / küçük harf");
    harf.type = "button"; harf.title = "Açıkken büyük ve küçük harf ayrı sayılır"; harf.setAttribute("aria-pressed", b.harf ? "true" : "false");
    harf.onclick = () => { b.harf = !b.harf; harf.classList.toggle("secili", b.harf); harf.setAttribute("aria-pressed", b.harf ? "true" : "false"); ntBulTara(false); };
    kap.append(elYap("b", "nt-bul-ad", "Bul"), ara, elYap("span", "kts-cip gri nt-bul-sayi", ""),
        gpDugme("Önceki", "nt-bul-onceki", () => ntBulGit(-1), "Önceki eşleşme (Shift+Enter)"), gpDugme("Sonraki", "nt-bul-sonraki", () => ntBulGit(1), "Sonraki eşleşme (Enter)"), harf,
        yeni, gpDugme("Değiştir", "nt-bul-degistir", () => ntBulDegistir(false), "Bulunulan eşleşmeyi değiştir"), gpDugme("Tümünü Değiştir", "nt-bul-tumu", () => ntBulDegistir(true), "Bütün eşleşmeleri değiştir; «Geri al» (Ctrl+Z) ile dönülür"),
        gpDugme("Kapat", "nt-bul-kapat", ntBulKapat, "Bul / değiştir çubuğunu kapat (Esc)"));
    ntBulTara(true);
}
function ntBulAc() {
    const el = ntMetinEl(), b = NT.bul;
    if (!el || !NT.acik) return;
    const s = window.getSelection(), secili = s.rangeCount && el.contains(s.anchorNode) && !s.isCollapsed ? s.toString() : "";
    if (secili && secili.length <= 200 && secili.indexOf("\n") === -1) b.aranan = secili;       /* (seçili yazı arama kutusuna gelir) */
    b.acik = true;
    ntBulCiz();
    const g = ntEl(".nt-bul-aranan");
    if (g) { g.focus(); g.select(); }
}
function ntBulKapat() {
    const b = NT.bul;
    clearTimeout(b.zaman);
    b.acik = false; b.esler = []; b.no = -1;
    ntBulCiz();
    const el = ntMetinEl();
    if (el) el.focus({ preventScroll: true });
}
/* Sekmeyle ayrılmış düz metin (Excel, sorgu aracı ya da metin dosyasından kopyalanan satırlar) -> tablo. En az iki satır
   ve her satırda en az bir sekme gerekir; değilse "" döner (yazı olduğu gibi yapıştırılır). Eksik hücreler boş bırakılır. */
function ntSekmedenTablo(duz) {
    const satirlar = String(duz || "").replace(/\r\n?/g, "\n").replace(/\n+$/, "").split("\n");
    if (satirlar.length < 2 || satirlar.length > 500 || !satirlar.every(s_ => s_.indexOf("\t") !== -1)) return "";
    const hucreler = satirlar.map(s_ => s_.split("\t")), en = Math.max.apply(null, hucreler.map(h => h.length));
    if (en < 2 || en > 50) return "";
    const kac = t => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    return "<table><tbody>" + hucreler.map(h => "<tr>" + Array.from({ length: en }, (_, i) => "<td>" + (kac((h[i] || "").trim()) || "<br>") + "</td>").join("") + "</tr>").join("") + "</tbody></table><p><br></p>";
}
/* ---- DIŞA AKTARMA: açık not Word belgesi (.doc) olarak indirilir ya da yazdırılır (yazdırma penceresinden «PDF olarak kaydet»).
   Belge KENDİ BAŞINA durur: biçimler öğelerin üstüne satır içi stil olarak yazılır (uygulamanın stil dosyasına bağlı değildir).
   Word dosyası «tek dosyalı web sayfası» biçimindedir (MHTML): görseller dosyanın İÇİNDE taşınır; dış kütüphane yoktur. ---- */
const NT_DISARI_YT = { arial: "Arial, sans-serif", calibri: "Calibri, sans-serif", verdana: "Verdana, sans-serif", tahoma: "Tahoma, sans-serif", times: "'Times New Roman', serif", georgia: "Georgia, serif", courier: "'Courier New', monospace", consolas: "Consolas, monospace" };
const NT_DISARI_RENK = { kirmizi: "#D51115", turuncu: "#B45309", yesil: "#15803D", mavi: "#1D4ED8", mor: "#6D28D9", gri: "#6B7280" };
const NT_DISARI_VURGU = { "": "#FDE047", yesil: "#86EFAC", mavi: "#93C5FD", pembe: "#F9A8D4", gri: "#D4D4D8" };
const NT_DISARI_NOT = { sari: ["#FFF3B0", "#D4B106"], yesil: ["#D3F2D9", "#4C9F5E"], mavi: ["#D6E8FF", "#4A7FC1"], pembe: ["#FFDCEA", "#C9628F"], turuncu: ["#FFE2C2", "#C98A3C"] };
const NT_DISARI_ARALIK = { "1": "1.2", "1.15": "1.4", "1.5": "1.8", "2": "2.4" };
/* Notun dışa aktarılacak içeriği: { kok (biçimleri satır içi yazılmış, bağımsız bir kutu), gorseller [{ el, adres }] }. */
function ntDisariDom() {
    const el = ntMetinEl();
    if (!el || !NT.acik) return null;
    const k = document.createElement("div"), ekle = (e, stil) => { e.setAttribute("style", ((e.getAttribute("style") || "") + ";" + stil).replace(/^;/, "")); };
    k.innerHTML = ntTemizHtml(ntSerile(el));
    ["b1", "b2", "b3"].forEach((ad, i) => { const c = ntDisariStil(ad, NT.acik.duzen); if (c) k.querySelectorAll("h" + (i + 1)).forEach(e => ekle(e, c)); });      /* (başlık stilleri) */
    k.querySelectorAll("[data-yt]").forEach(e => { if (NT_DISARI_YT[e.dataset.yt]) ekle(e, "font-family:" + NT_DISARI_YT[e.dataset.yt]); });
    k.querySelectorAll("[data-boy]").forEach(e => { if (/^\d+$/.test(e.dataset.boy)) ekle(e, "font-size:" + e.dataset.boy + "pt"); });
    k.querySelectorAll("[data-renk]").forEach(e => { if (NT_DISARI_RENK[e.dataset.renk]) ekle(e, "color:" + NT_DISARI_RENK[e.dataset.renk]); });
    k.querySelectorAll("mark").forEach(e => { const y = document.createElement("span"); while (e.firstChild) y.appendChild(e.firstChild); ekle(y, "background:" + (NT_DISARI_VURGU[e.dataset.vurgu || ""] || NT_DISARI_VURGU[""])); e.replaceWith(y); });
    k.querySelectorAll("[data-hiza]").forEach(e => ekle(e, "text-align:" + ({ orta: "center", sag: "right", iki: "justify" }[e.dataset.hiza] || "left")));
    k.querySelectorAll("[data-aralik]").forEach(e => { if (NT_DISARI_ARALIK[e.dataset.aralik]) ekle(e, "line-height:" + NT_DISARI_ARALIK[e.dataset.aralik]); });
    k.querySelectorAll("[data-girinti]").forEach(e => ekle(e, "margin-left:" + (+e.dataset.girinti * 24) + "pt"));
    k.querySelectorAll('ul[data-tur="yap"]').forEach(u => { ekle(u, "list-style:none;padding-left:0;margin-left:0");
        [...u.children].forEach(li => { const tik = li.dataset.tik === "1"; li.insertBefore(document.createTextNode(tik ? "\u2611 " : "\u2610 "), li.firstChild); if (tik) ekle(li, "color:#6B7280;text-decoration:line-through"); }); });
    k.querySelectorAll("table").forEach(t => { t.setAttribute("border", "1"); t.setAttribute("cellspacing", "0"); t.setAttribute("cellpadding", "5"); ekle(t, "border-collapse:collapse;width:100%;margin:0 0 8pt"); });      /* (yapışkan not tablosu bundan SONRA kurulur: bu biçimi almaz) */
    k.querySelectorAll("td, th").forEach(h => ekle(h, "border:1px solid #000;padding:4pt 6pt;text-align:center;vertical-align:middle" + (h.tagName === "TH" ? ";background:#F2F2F2;font-weight:bold" : "")));
    /* YAPIŞKAN NOT: tek hücreli renkli tablo (Word'de ve yazdırmada sağa / sola yaslı tablo, yazıyı yanından akıtır) */
    k.querySelectorAll("blockquote[data-not]").forEach(e => { const renk = NT_DISARI_NOT[e.dataset.not] || NT_DISARI_NOT.sari, yer = e.dataset.yer || "", t = document.createElement("table"), tr = document.createElement("tr"), td = document.createElement("td");
        t.setAttribute("cellspacing", "0"); t.setAttribute("cellpadding", "7"); t.setAttribute("data-yapiskan", "1");
        if (yer === "genis") t.setAttribute("width", "100%"); else { t.setAttribute("width", "240"); if (yer === "sag" || yer === "sol") t.setAttribute("align", yer === "sag" ? "right" : "left"); }
        ekle(t, "border-collapse:collapse;background:" + renk[0] + ";margin:" + (yer === "sag" ? "0 0 8pt 12pt" : yer === "sol" ? "0 12pt 8pt 0" : "0 0 8pt") + (yer === "genis" ? ";width:100%" : ";width:180pt"));
        ekle(td, "background:" + renk[0] + ";border:1px solid " + renk[1] + ";padding:6pt 8pt;text-align:left;vertical-align:top;color:#000");
        while (e.firstChild) td.appendChild(e.firstChild);
        tr.appendChild(td); t.appendChild(tr); e.replaceWith(t); });
    /* SAYFA SONU: belgede yeni sayfa başlatır (Word: sayfa kesmesi; yazdırma: break-after) */
    k.querySelectorAll('hr[data-sayfa]').forEach(e => { const y = document.createElement("p"), br = document.createElement("br"); br.setAttribute("clear", "all"); br.setAttribute("style", "page-break-before:always;mso-special-character:line-break");
        y.setAttribute("style", "page-break-after:always;break-after:page;margin:0;font-size:1pt;line-height:1pt"); y.setAttribute("data-sayfasonu", "1"); y.appendChild(br); e.replaceWith(y); });
    k.querySelectorAll("blockquote").forEach(e => ekle(e, "margin:0 0 6pt;padding:2pt 0 2pt 9pt;border-left:3pt solid #000;color:#555"));
    k.querySelectorAll("pre").forEach(e => ekle(e, "margin:0 0 6pt;padding:6pt 8pt;border:1px solid #999;background:#F7F7F7;font-family:Consolas,'Courier New',monospace;font-size:10pt;white-space:pre-wrap"));
    k.querySelectorAll("code").forEach(e => ekle(e, "font-family:Consolas,'Courier New',monospace;font-size:10pt"));
    k.querySelectorAll("a").forEach(e => { if (NT_IC_BAG.test(e.getAttribute("href") || "")) { while (e.firstChild) e.parentNode.insertBefore(e.firstChild, e); e.remove(); } });      /* (uygulama içi bağlantı belgede çalışmaz: yazısı kalır) */
    k.querySelectorAll("a").forEach(e => ekle(e, "color:#1D4ED8;text-decoration:underline"));
    const gorseller = [];
    k.querySelectorAll("img[data-gorsel], img[data-tahta]").forEach(g => { const canli = [...el.querySelectorAll("img")].find(x => g.dataset.tahta ? x.dataset.tahta === g.dataset.tahta : x.dataset.gorsel === g.dataset.gorsel);
        gorseller.push({ el: g, adres: canli ? canli.src : "", en: +(g.dataset.en || 100) }); ekle(g, "max-width:100%"); g.setAttribute("alt", "Görsel"); });
    k.querySelectorAll("span[data-formul]").forEach(e => { e.setAttribute("class", "ntf"); ekle(e, "font-family:'Cambria Math',Cambria,serif"); });      /* (formül: Word'de kaynak yazısı, PDF'te çizimi) */
    k.querySelectorAll("*").forEach(e => { [...e.attributes].forEach(n => { if (/^data-/.test(n.name)) e.removeAttribute(n.name); }); });
    return { kok: k, gorseller: gorseller };
}
const ntDisariKac = t => String(t || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const NT_DISARI_GOVDE = "font-family:Calibri,Arial,sans-serif;font-size:11pt;line-height:1.5;color:#000";
function ntBase64(bayt) { let s_ = ""; for (let i = 0; i < bayt.length; i += 0x8000) s_ += String.fromCharCode.apply(null, bayt.subarray(i, i + 0x8000)); return btoa(s_); }
const ntSatirla = b64 => b64.replace(/(.{76})/g, "$1\r\n");
/* Word belgesi: MHTML. Parçalar: [html, görsel 1, görsel 2, ...]; html görsellere «gorselN.uzantı» adıyla bakar. */
function ntWordBelgesi(ad, d, veriler, duzen) {
    const sinir = "----=_AMP_NOT_" + Date.now().toString(36), taban = "file:///C:/not/", o = ntSayfaOlcu(duzen), icEn = Math.round((o.g - 2 * o.kenar) * 37.8), bilgi = o.a4 && (o.ust || o.alt || o.no);
    /* SAYFA GÖRÜNÜMÜ: sayfa boyu, yönü, kenar boşluğu; üst / alt bilgi ve sayfa numarası Word'ün kendi alanlarıyla (belgenin
       sonundaki gizli tabloda durur; Word onları her sayfanın üstüne / altına koyar). Öteki görünümlerde belge eskisi gibidir. */
    const sayfaStil = o.a4 ? "@page Bolum1 { size: " + o.g + "cm " + o.h + "cm; mso-page-orientation: " + (o.yatay ? "landscape" : "portrait") + "; margin: " + o.kenar + "cm; mso-header-margin: 1cm; mso-footer-margin: 1cm;"
        + (bilgi ? " mso-header: h1; mso-footer: f1;" : "") + " } div.Bolum1 { page: Bolum1; } p.MsoHeader, p.MsoFooter { margin: 0; font-size: 9pt; color: #555555; text-align: center; } table#ntbilgi { margin: 0 0 0 900in; width: 1px; height: 1px; overflow: hidden; }" : "@page { margin: 2cm; }";
    const bilgiTablo = bilgi ? "<table id=\"ntbilgi\" border=\"0\" cellspacing=\"0\" cellpadding=\"0\"><tr><td><div style=\"mso-element:header\" id=\"h1\"><p class=\"MsoHeader\">" + (ntDisariKac(o.ust) || "&nbsp;") + "</p></div></td><td><div style=\"mso-element:footer\" id=\"f1\"><p class=\"MsoFooter\">"
        + ntDisariKac(o.alt) + (o.alt && o.no ? " · " : "") + (o.no ? "<span style='mso-field-code:\" PAGE \"'></span>" : "") + (!o.alt && !o.no ? "&nbsp;" : "") + "</p></div></td></tr></table>" : "";
    d.kok.querySelectorAll("[data-yapiskan], [data-sayfasonu]").forEach(e => { e.removeAttribute("data-yapiskan"); e.removeAttribute("data-sayfasonu"); });
    d.gorseller.forEach((g, i) => { const v = veriler[i];
        if (!v) { g.el.remove(); return; }
        g.el.setAttribute("src", "gorsel" + (i + 1) + "." + v.uzanti); g.el.setAttribute("width", String(Math.round((o.a4 ? icEn : 624) * Math.max(25, Math.min(100, g.en)) / 100))); });
    const html = "<html xmlns:o=\"urn:schemas-microsoft-com:office:office\" xmlns:w=\"urn:schemas-microsoft-com:office:word\" xmlns=\"http://www.w3.org/TR/REC-html40\"><head><meta http-equiv=\"Content-Type\" content=\"text/html; charset=utf-8\"><title>" + ntDisariKac(ad)
        + "</title><!--[if gte mso 9]><xml><w:WordDocument><w:View>Print</w:View><w:Zoom>100</w:Zoom></w:WordDocument></xml><![endif]--><style>" + sayfaStil + " p { margin: 0 0 6pt; } h1 { font-size: 20pt; margin: 0 0 10pt; } h2 { font-size: 16pt; margin: 10pt 0 6pt; } h3 { font-size: 13pt; margin: 8pt 0 4pt; }</style></head><body style=\"" + NT_DISARI_GOVDE + ";" + ntDisariStil("normal", duzen).replace(/"/g, "'") + "\">" + (o.a4 ? "<div class=\"Bolum1\">" : "") + "<h1" + (ntDisariStil("b1", duzen) ? " style=\"" + ntDisariStil("b1", duzen).replace(/"/g, "'") + "\"" : "") + ">" + ntDisariKac(ad) + "</h1>" + d.kok.innerHTML + bilgiTablo + (o.a4 ? "</div>" : "") + "</body></html>";
    let m = "MIME-Version: 1.0\r\nContent-Type: multipart/related; boundary=\"" + sinir + "\"; type=\"text/html\"\r\n\r\n--" + sinir + "\r\nContent-Type: text/html; charset=\"utf-8\"\r\nContent-Transfer-Encoding: base64\r\nContent-Location: " + taban + "not.htm\r\n\r\n" + ntSatirla(ntBase64(new TextEncoder().encode(html))) + "\r\n";
    veriler.forEach((v, i) => { if (v) m += "\r\n--" + sinir + "\r\nContent-Type: " + v.tur + "\r\nContent-Transfer-Encoding: base64\r\nContent-Location: " + taban + "gorsel" + (i + 1) + "." + v.uzanti + "\r\n\r\n" + ntSatirla(v.b64) + "\r\n"; });
    return m + "\r\n--" + sinir + "--\r\n";
}
function ntWordIndir() {
    const d = ntDisariDom(), ae = ntEl(".nt-ad");
    if (!d || NT.disariIs) return Promise.resolve(false);
    const ad = (ae && ae.value.trim()) || NT.acik.ad || "Not";
    NT.disariIs = true; ntDisariCiz();
    /* görseller sunucudan okunur ve dosyanın içine konur; okunamayan görsel belgede yer almaz */
    /* (gömülü tahtanın resmi vektördür: Word için PNG'ye çevrilir) */
    const svgPng = adres => new Promise(coz => { const im = new Image();
        im.onload = () => { try { const kat = Math.min(2, 2400 / (im.naturalWidth || 1)), c = document.createElement("canvas"); c.width = Math.max(1, Math.round(im.naturalWidth * kat)); c.height = Math.max(1, Math.round(im.naturalHeight * kat));
            const x = c.getContext("2d"); x.fillStyle = "#ffffff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(im, 0, 0, c.width, c.height); coz({ tur: "image/png", uzanti: "png", b64: c.toDataURL("image/png").split(",")[1] }); } catch (e) { coz(null); } };
        im.onerror = () => coz(null); im.src = adres; });
    return Promise.all(d.gorseller.map(g => !g.adres ? null : /^data:image\/svg/.test(g.adres) ? svgPng(g.adres) : fetch(g.adres).then(r => r.ok ? r.blob() : null).then(b => !b || !/^image\/(png|jpeg|gif|webp)$/.test(b.type) ? null : b.arrayBuffer().then(ab => ({ tur: b.type, uzanti: b.type.split("/")[1].replace("jpeg", "jpg"), b64: ntBase64(new Uint8Array(ab)) }))).catch(() => null)))
        .then(veriler => { ttIndir(new Blob([ntWordBelgesi(ad, d, veriler, NT.acik && NT.acik.duzen)], { type: "application/msword" }), ttDosyaAdi(ad).replace(/^tahta$/, "not") + ".doc");
            NT.disariIs = false; NT.disariAcik = false;
            if (veriler.some((v, i) => !v && d.gorseller[i].adres)) { NT.hata = "Bazı görseller okunamadı; Word belgesi o görseller olmadan indirildi."; ntCiz(); } else ntDisariCiz();
            return true; })
        .catch(() => { NT.disariIs = false; ntDisariCiz(); return false; });
}
/* Yazdırma: notun bağımsız kopyası sayfanın sonuna konur, yazdırmada YALNIZ o görünür (stil: @media print). Yazdırma
   penceresinde hedef olarak «PDF olarak kaydet» seçilir. Pencere kapanınca kopya kaldırılır. */
function ntYazdirHazirla() {
    const d = ntDisariDom(), ae = ntEl(".nt-ad");
    if (!d) return null;
    const ad = (ae && ae.value.trim()) || NT.acik.ad || "Not";
    ntYazdirTemizle();
    const kap = document.createElement("div"), bas = document.createElement("h1");
    kap.id = "nt-yazdir"; kap.setAttribute("style", NT_DISARI_GOVDE + ";" + ntDisariStil("normal", NT.acik.duzen));
    bas.textContent = ad; bas.setAttribute("style", "font-size:20pt;margin:0 0 10pt;" + ntDisariStil("b1", NT.acik.duzen));
    d.gorseller.forEach(g => { if (g.adres) { g.el.setAttribute("src", g.adres); g.el.style.width = Math.max(25, Math.min(100, g.en)) + "%"; } else g.el.remove(); });
    d.kok.querySelectorAll("span.ntf").forEach(e => { const r = ntLatexMathml(e.textContent); if (r.dugum) { e.textContent = ""; e.appendChild(r.dugum); } });      /* (PDF: formüller çizilir) */
    kap.append(bas, d.kok);
    document.body.appendChild(kap);
    /* SAYFA GÖRÜNÜMÜ: sayfa yönü, kenar boşluğu, üst / alt bilgi ve sayfa numarası yazdırma kurallarına yazılır (kenar
       kutularını desteklemeyen tarayıcıda üst / alt bilgi çıkmaz; sayfa boyu ve kenar boşluğu yine uygulanır) */
    const o = ntSayfaOlcu(NT.acik && NT.acik.duzen);
    if (o.a4) { const st = document.createElement("style"), tirnak = t => '"' + String(t).replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/[\r\n]+/g, " ") + '"', bicim = " font: 9pt Calibri, Arial, sans-serif; color: #555; ";
        st.id = "nt-yazdir-sayfa";
        st.textContent = "@media print { @page { size: A4 " + (o.yatay ? "landscape" : "portrait") + "; margin: " + o.kenar + "cm;" + (o.ust ? " @top-center { content: " + tirnak(o.ust) + ";" + bicim + "}" : "")
            + (o.alt || o.no ? " @bottom-center { content: " + (o.alt ? tirnak(o.alt + (o.no ? " · " : "")) : "") + (o.no ? " counter(page)" : "") + ";" + bicim + "}" : "") + " } }";
        document.head.appendChild(st); }
    document.documentElement.classList.add("nt-yazdiriliyor");
    NT.yazdirBaslik = document.title; document.title = ad;
    return kap;
}
function ntYazdirTemizle() {
    const kap = document.getElementById("nt-yazdir"), st = document.getElementById("nt-yazdir-sayfa");
    if (kap) kap.remove();
    if (st) st.remove();
    document.documentElement.classList.remove("nt-yazdiriliyor");
    if (NT.yazdirBaslik !== undefined) { document.title = NT.yazdirBaslik; NT.yazdirBaslik = undefined; }
}
function ntPdfYazdir() {
    const kap = ntYazdirHazirla();
    if (!kap) return Promise.resolve(false);
    NT.disariAcik = false; ntDisariCiz();
    const bitir = () => { window.removeEventListener("afterprint", bitir); clearTimeout(zaman); ntYazdirTemizle(); };
    const zaman = setTimeout(bitir, 10 * 60 * 1000);       /* (yazdırma bitti olayı gelmezse kopya sonsuza dek kalmasın) */
    window.addEventListener("afterprint", bitir);
    /* görseller yüklensin (en çok 2 saniye beklenir), sonra yazdırma penceresi açılır */
    const bekle = Promise.all([...kap.querySelectorAll("img")].map(g => g.complete ? (g.naturalWidth ? null : g.remove()) : new Promise(c => { g.onload = c; g.onerror = () => { g.remove(); c(); }; })));      /* (okunamayan görsel çıktıda yer almaz) */
    return Promise.race([bekle, new Promise(c => setTimeout(c, 2000))]).then(() => {
        try { window.print(); } catch (e) { bitir(); NT.hata = "Yazdırma penceresi açılamadı."; ntCiz(); return false; }
        return true; });
}
function ntDisariCiz() {
    const st = ntEl(".nt-disari-satir"), b = ntEl(".nt-disari-dugme");
    if (b) b.setAttribute("aria-expanded", NT.disariAcik ? "true" : "false");
    if (!st) return;
    st.hidden = !NT.disariAcik;
    st.textContent = "";
    if (!NT.disariAcik) return;
    const cip = (yazi, sinif, ipucu, tikla) => { const c = elYap("button", "gl-cip gl-cip-tik " + sinif, yazi); c.type = "button"; c.title = ipucu; c.disabled = !!NT.disariIs; c.onclick = tikla; st.appendChild(c); };
    cip("Word (.doc)", "nt-disari-word", "Notu Word belgesi olarak indir (biçimler, tablolar ve görseller dahil)", ntWordIndir);
    cip("PDF (yazdır)", "nt-disari-pdf", "Yazdırma penceresini aç; hedef olarak «PDF olarak kaydet» seçilir", ntPdfYazdir);
    cip("Markdown (.md)", "nt-disari-md", "Notu düz yazı (Markdown) dosyası olarak indir: başlık, liste, tablo, kod bloğu ve bağlantılar korunur; görseller dosyaya girmez", ntMarkdownIndir);
    if (NT.disariIs) st.appendChild(elYap("span", "kts-cip mavi nt-disari-is", "Belge hazırlanıyor"));
}
/* ==================== FORMÜL (LaTeX yazılır, formül görünür) ====================
   Yazının içine «$ ... $» arasında LaTeX yazılıp ikinci «$» basılınca yazı KENDİLİĞİNDEN formüle döner; «Ekle» > «Formül»
   ve «/formül» boş kutuyla açar. Formüle tıklayınca kaynağı düzenlenir (canlı ön izleme). Çeviriyi KENDİ kodumuz yapar
   (ntLatexMathml: LaTeX'in sık kullanılan bölümü → MathML); çizimi tarayıcı yapar; dış kitaplık YOKTUR. Notta formül
   <span data-formul="kaynak">kaynak</span> olarak saklanır (çizim saklanmaz, her açılışta kaynaktan kurulur); Word çıktısında
   kaynak yazı olarak, PDF'te formül olarak, Markdown'da «$kaynak$» olarak çıkar. Desteklenmeyen komutta formül çizilmez:
   kaynak yazı kırmızı altı çizili gösterilir ve neden ipucunda yazar. */
const NT_FORMUL_UZUN = 400, NT_MATHML = "http://www.w3.org/1998/Math/MathML";
const NT_LATEX_HARF = { alpha: "α", beta: "β", gamma: "γ", delta: "δ", epsilon: "ϵ", varepsilon: "ε", zeta: "ζ", eta: "η", theta: "θ", vartheta: "ϑ", iota: "ι", kappa: "κ", lambda: "λ", mu: "μ", nu: "ν", xi: "ξ", pi: "π", rho: "ρ", sigma: "σ", tau: "τ", upsilon: "υ", phi: "ϕ", varphi: "φ", chi: "χ", psi: "ψ", omega: "ω",
    Gamma: "Γ", Delta: "Δ", Theta: "Θ", Lambda: "Λ", Xi: "Ξ", Pi: "Π", Sigma: "Σ", Phi: "Φ", Psi: "Ψ", Omega: "Ω", infty: "∞", partial: "∂", nabla: "∇", ell: "ℓ", emptyset: "∅", hbar: "ℏ" };
const NT_LATEX_ISLEC = { times: "×", cdot: "⋅", div: "÷", pm: "±", mp: "∓", leq: "≤", le: "≤", geq: "≥", ge: "≥", neq: "≠", ne: "≠", approx: "≈", equiv: "≡", sim: "∼", propto: "∝", rightarrow: "→", to: "→", leftarrow: "←", Rightarrow: "⇒", Leftarrow: "⇐", leftrightarrow: "↔", Leftrightarrow: "⇔", mapsto: "↦",
    "in": "∈", notin: "∉", subset: "⊂", subseteq: "⊆", supset: "⊃", cup: "∪", cap: "∩", forall: "∀", exists: "∃", neg: "¬", land: "∧", lor: "∨", ldots: "…", dots: "…", cdots: "⋯", mid: "∣", perp: "⊥", parallel: "∥", angle: "∠", circ: "∘", ast: "∗", star: "⋆", oplus: "⊕", otimes: "⊗", ll: "≪", gg: "≫",
    langle: "⟨", rangle: "⟩", lfloor: "⌊", rfloor: "⌋", lceil: "⌈", rceil: "⌉", prime: "′", int: "∫", oint: "∮", lbrace: "{", rbrace: "}", vert: "|" };
const NT_LATEX_BUYUK = { sum: "∑", prod: "∏", bigcup: "⋃", bigcap: "⋂" };                 /* (sınırları altına / üstüne alan işleçler) */
const NT_LATEX_ISLEV = new Set("sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh log ln lg exp det dim ker deg gcd arg Pr".split(" ")), NT_LATEX_SINIRLI = new Set("lim max min sup inf argmax argmin".split(" "));
const NT_LATEX_VURGU = { hat: "^", widehat: "^", bar: "¯", overline: "¯", tilde: "~", widetilde: "~", vec: "→", dot: "˙", ddot: "¨" };
const NT_LATEX_CIFT = { R: "ℝ", N: "ℕ", Z: "ℤ", Q: "ℚ", C: "ℂ", E: "𝔼", P: "ℙ", H: "ℍ", I: "𝕀" };
const NT_LATEX_BOSLUK = { ",": "0.17em", ":": "0.22em", ";": "0.28em", " ": "0.33em", quad: "1em", qquad: "2em", "!": "0em" };
/* LaTeX → MathML. Döner: { dugum: <math> } ya da { hata: "neden" }. Düğümler createElementNS + textContent ile kurulur (yazıdan etiket çıkmaz). */
function ntLatexMathml(kaynak) {
    const s = String(kaynak || "");
    let i = 0, derinlik = 0;
    const el = (t, ic, oz) => { const e = document.createElementNS(NT_MATHML, t); if (typeof ic === "string") e.textContent = ic; else (ic || []).forEach(x => e.appendChild(x)); if (oz) Object.keys(oz).forEach(k => e.setAttribute(k, oz[k])); return e; };
    const hata = m => { throw new Error(m); };
    const bosluk = () => { while (i < s.length && /\s/.test(s[i])) i++; };
    const komutAdi = () => { let j = i; if (/[a-zA-Z]/.test(s[j] || "")) { while (j < s.length && /[a-zA-Z]/.test(s[j])) j++; } else j++; const ad = s.slice(i, j); i = j; return ad; };
    const hamGrup = () => { bosluk(); if (s[i] !== "{") hata("«{» bekleniyordu"); let j = i + 1, d = 1; while (j < s.length && d) { if (s[j] === "{") d++; else if (s[j] === "}") d--; j++; } if (d) hata("Kapanmamış «{»"); const v = s.slice(i + 1, j - 1); i = j; return v; };
    const ayrac = () => { bosluk(); let c = s[i]; if (c === undefined) hata("Ayraç eksik"); i++; if (c === "\\") { const ad = komutAdi(); c = ad === "{" || ad === "}" || ad === "|" ? (ad === "|" ? "‖" : ad) : NT_LATEX_ISLEC[ad] || hata("Bilinmeyen ayraç: \\" + ad); } return c === "." ? "" : c; };
    function satir(bitis) {
        if (++derinlik > 60) hata("Formül çok iç içe");
        const parcalar = [];
        for (;;) { bosluk();
            if (i >= s.length) { if (bitis) hata(bitis === "\\right" ? "\\left kapanmamış (\\right eksik)" : "Kapanmamış «" + (bitis === "}" ? "{" : "[") + "»"); break; }
            if (bitis && bitis !== "\\right" && s[i] === bitis) break;
            if (bitis === "\\right" && s.startsWith("\\right", i) && !/[a-zA-Z]/.test(s[i + 6] || "")) break;
            if (s[i] === "}") hata("Fazladan «}»");
            parcalar.push(oge()); }
        derinlik--;
        return parcalar.length === 1 ? parcalar[0] : el("mrow", parcalar);
    }
    const grup = () => { bosluk(); if (s[i] === "{") { i++; const r = satir("}"); i++; return r; } if (i >= s.length) hata("Eksik bölüm"); return atom(); };
    function oge() {
        const taban = atom(), buyuk = taban.getAttribute("data-sinir") === "1";
        if (buyuk) taban.removeAttribute("data-sinir");
        let alt = null, ust = null;
        for (;;) { bosluk();
            if (s[i] === "_" && !alt) { i++; alt = grup(); }
            else if (s[i] === "^" && !ust) { i++; ust = grup(); }
            else if (s[i] === "'" && !ust) { let n = 0; while (s[i] === "'") { n++; i++; } ust = el("mo", "′".repeat(n)); }
            else break; }
        if (alt && ust) return el(buyuk ? "munderover" : "msubsup", [taban, alt, ust]);
        if (alt) return el(buyuk ? "munder" : "msub", [taban, alt]);
        if (ust) return el(buyuk ? "mover" : "msup", [taban, ust]);
        return taban;
    }
    function atom() {
        bosluk();
        const c = s[i];
        if (c === undefined) hata("Eksik bölüm");
        if (c === "{") { i++; const r = satir("}"); i++; return r; }
        if (c === "\\") { i++; if (i >= s.length) hata("Yarım komut"); return komut(komutAdi()); }
        if (c === "^" || c === "_") hata("«" + c + "» işaretinden önce bir şey olmalı");
        if (c === "&") hata("«&» desteklenmiyor");
        const sayi = /^\d+(?:[.,]\d+)*/.exec(s.slice(i));
        if (sayi) { i += sayi[0].length; return el("mn", sayi[0]); }
        i++;
        if (/[a-zA-ZçğıöşüÇĞİÖŞÜ]/.test(c)) return el("mi", c);
        if (c === "~") return el("mspace", null, { width: "0.33em" });
        return el("mo", c === "-" ? "−" : c);
    }
    function komut(ad) {
        if (NT_LATEX_HARF[ad]) return el("mi", NT_LATEX_HARF[ad]);
        if (NT_LATEX_ISLEC[ad]) return el("mo", NT_LATEX_ISLEC[ad]);
        if (NT_LATEX_BUYUK[ad]) return el("mo", NT_LATEX_BUYUK[ad], { "data-sinir": "1" });
        if (NT_LATEX_ISLEV.has(ad)) return el("mi", ad, { mathvariant: "normal" });
        if (NT_LATEX_SINIRLI.has(ad)) return el("mi", ad === "argmax" ? "arg max" : ad === "argmin" ? "arg min" : ad, { mathvariant: "normal", "data-sinir": "1" });
        if (NT_LATEX_BOSLUK[ad]) return el("mspace", null, { width: NT_LATEX_BOSLUK[ad] });
        if (ad === "frac" || ad === "dfrac" || ad === "tfrac") { const a = grup(), b = grup(); return el("mfrac", [a, b]); }
        if (ad === "binom") { const a = grup(), b = grup(); return el("mrow", [el("mo", "("), el("mfrac", [a, b], { linethickness: "0" }), el("mo", ")")]); }
        if (ad === "sqrt") { bosluk(); if (s[i] === "[") { i++; const n = satir("]"); i++; return el("mroot", [grup(), n]); } return el("msqrt", [grup()]); }
        if (NT_LATEX_VURGU[ad]) return el("mover", [grup(), el("mo", NT_LATEX_VURGU[ad], { stretchy: ad === "overline" || ad.slice(0, 4) === "wide" ? "true" : "false" })], { accent: "true" });
        if (ad === "underline") return el("munder", [grup(), el("mo", "_", { stretchy: "true" })], { accentunder: "true" });
        if (ad === "text" || ad === "textrm" || ad === "mbox") return el("mtext", hamGrup());
        if (ad === "mathrm" || ad === "operatorname") return el("mi", hamGrup(), { mathvariant: "normal" });
        if (ad === "mathbf" || ad === "boldsymbol" || ad === "bm") return el("mi", hamGrup().replace(/\\([a-zA-Z]+)/g, (t, a) => NT_LATEX_HARF[a] || t), { mathvariant: "bold" });
        if (ad === "mathit") return el("mi", hamGrup(), { mathvariant: "italic" });
        if (ad === "mathbb") { const v = hamGrup(); return el("mi", [...v].map(h => NT_LATEX_CIFT[h] || h).join(""), { mathvariant: "normal" }); }
        if (ad === "mathcal") return el("mi", hamGrup(), { mathvariant: "script" });
        if (ad === "left") { const ac = ayrac(), ic = satir("\\right"); i += 6; const kp = ayrac(); return el("mrow", [el("mo", ac, { fence: "true", stretchy: "true" }), ic, el("mo", kp, { fence: "true", stretchy: "true" })]); }
        if (ad === "right") hata("\\right, \\left olmadan kullanılamaz");
        if (ad === "{" || ad === "}" || ad === "%" || ad === "$" || ad === "#" || ad === "&" || ad === "_") return el("mo", ad);
        if (ad === "|") return el("mo", "‖");
        if (ad === "\\") hata("Satır atlama (\\\\) desteklenmiyor");
        if (ad === "begin" || ad === "end") hata("\\" + ad + " ortamları (matris, cases) desteklenmiyor");
        return hata("Bilinmeyen komut: \\" + ad);
    }
    try {
        if (!s.trim()) return { hata: "Formül boş" };
        if (s.length > NT_FORMUL_UZUN) return { hata: "Formül en çok " + NT_FORMUL_UZUN + " harf olabilir" };
        const govde = satir(null);
        return { dugum: el("math", [govde]) };
    } catch (e) { return { hata: e.message || "Formül çözülemedi" }; }
}
const ntFormulTemiz = v => String(v || "").replace(/\s+/g, " ").trim().slice(0, NT_FORMUL_UZUN);
/* Nottaki formülleri KAYNAĞINDAN çizer (yalnız kaynağı değişmiş ya da henüz çizilmemiş olanları). Çizim nota YAZILMAZ. */
function ntFormulCiz(kok, yazilir) {
    if (!kok) return;
    kok.querySelectorAll("span[data-formul]").forEach(sp => {
        const kaynak = ntFormulTemiz(sp.getAttribute("data-formul"));
        if (!kaynak) { sp.remove(); return; }
        const tek = (() => { const b = sp.parentNode; return !!b && /^(P|H1|H2|H3)$/.test(b.tagName) && [...b.childNodes].every(n => n === sp || (n.nodeType === 3 && !n.nodeValue.trim()) || n.tagName === "BR"); })();
        const iz = kaynak + (tek ? "|tek" : "");
        if (sp.getAttribute("data-cizili") === iz && sp.firstChild) return;
        const r = ntLatexMathml(kaynak);
        sp.textContent = "";
        if (r.dugum) { if (tek) r.dugum.setAttribute("displaystyle", "true"); sp.appendChild(r.dugum); sp.removeAttribute("data-formul-hata"); sp.title = (yazilir === false ? "" : "Düzenlemek için tıklayın: ") + kaynak; }
        else { sp.textContent = kaynak; sp.setAttribute("data-formul-hata", "1"); sp.title = "Formül çizilemedi: " + r.hata; }
        sp.setAttribute("data-cizili", iz);
        sp.setAttribute("contenteditable", "false");
    });
}
/* «$ ... $»: ikinci «$» yazılınca aradaki yazı çözülebiliyorsa formüle döner (başında / sonunda boşluk olan yazı dönmez). */
function ntFormulOto(el) {
    const s = window.getSelection();
    if (!s.rangeCount || !s.isCollapsed) return false;
    const n = s.anchorNode;
    if (!n || n.nodeType !== 3 || !el.contains(n) || ntYakin("pre, code, a, span[data-formul]")) return false;
    const on = n.nodeValue.slice(0, s.anchorOffset), m = /\$([^\s$](?:[^$\n]{0,398}[^\s$])?)\$$/.exec(on);
    if (!m || ntLatexMathml(m[1]).hata) return false;
    ntGecmisIsle();
    const r = document.createRange(); r.setStart(n, on.length - m[0].length); r.setEnd(n, on.length); r.deleteContents();
    ntFormulKoy(r, m[1]);
    return true;
}
/* Formülü verilen aralığa koyar; imleç formülün ARKASINA gelir (arkasında yazı yoksa bir boşluk açılır ki yazmaya devam edilsin). */
function ntFormulKoy(r, kaynak) {
    const el = ntMetinEl(), sp = document.createElement("span");
    sp.setAttribute("data-formul", ntFormulTemiz(kaynak));
    r.insertNode(sp);
    if (sp.parentNode) sp.parentNode.normalize();               /* (aralığın böldüğü boş yazı parçaları kalmasın) */
    let sonra = sp.nextSibling;
    if (!sonra || sonra.nodeType !== 3 || !sonra.nodeValue) { sonra = document.createTextNode("\u00a0"); sp.parentNode.insertBefore(sonra, sp.nextSibling); }
    ntFormulCiz(el);
    const r2 = document.createRange(); r2.setStart(sonra, sonra.nodeValue[0] === "\u00a0" || sonra.nodeValue[0] === " " ? 1 : 0); r2.collapse(true);
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r2);
    return sp;
}
/* Formül kutusu: kaynak (LaTeX) yazılır, altında canlı ön izleme. span verilirse o formül düzenlenir; verilmezse imlecin yerine yenisi eklenir. */
function ntFormulAc(span) {
    const sag = ntEl(".nt-sag"), el = ntMetinEl();
    if (!sag || !el || !NT.acik) return;
    ntFormulKapat();
    const s0 = window.getSelection(), aralik = !span && s0.rangeCount && el.contains(s0.anchorNode) ? s0.getRangeAt(0).cloneRange() : null;
    if (!span && !aralik) { el.focus(); const s1 = window.getSelection(); if (!s1.rangeCount) return; }
    const kutu = elYap("div", "nt-formul-kutu"), giris = document.createElement("input"), on = elYap("div", "nt-formul-onizleme"), ht = elYap("span", "nt-formul-hata", "");
    kutu.setAttribute("role", "dialog"); kutu.setAttribute("aria-label", span ? "Formülü düzenle" : "Formül ekle");
    giris.type = "text"; giris.className = "nt-formul-giris"; giris.maxLength = NT_FORMUL_UZUN; giris.spellcheck = false; giris.placeholder = "LaTeX yazın: \\frac{a}{b}, x^2, \\sqrt{x}, \\sum_{i=1}^{n} x_i";
    giris.setAttribute("aria-label", "Formülün LaTeX kaynağı"); giris.value = span ? ntFormulTemiz(span.getAttribute("data-formul")) : "";
    const uygula = gpDugme(span ? "Uygula" : "Ekle", "nt-formul-uygula gp-ana-btn", () => ntFormulUygula(), "Formülü nota yaz (Enter)");
    const ciz = () => { const v = ntFormulTemiz(giris.value), r = v ? ntLatexMathml(v) : { hata: "" }; on.textContent = ""; if (r.dugum) { r.dugum.setAttribute("displaystyle", "true"); on.appendChild(r.dugum); } ht.textContent = r.hata || ""; ht.hidden = !r.hata; uygula.disabled = !!v && !!r.hata; };
    giris.oninput = ciz;
    giris.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); if (!uygula.disabled) ntFormulUygula(); } else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); ntFormulKapat(true); } };
    const dugmeler = elYap("div", "nt-formul-dugmeler");
    dugmeler.appendChild(uygula);
    if (span) dugmeler.appendChild(gpDugme("Sil", "nt-formul-sil", () => { giris.value = ""; ntFormulUygula(); }, "Formülü nottan kaldır"));
    dugmeler.appendChild(gpDugme("Vazgeç", "nt-formul-vazgec", () => ntFormulKapat(true)));
    kutu.append(elYap("b", "nt-formul-ad", "Formül"), giris, on, ht, dugmeler);
    kutu.addEventListener("mousedown", e => { if (e.target !== giris) e.preventDefault(); });
    sag.appendChild(kutu);
    NT.formul = { span: span || null, aralik: aralik, kutu: kutu, giris: giris };
    /* yer: formülün / imlecin hemen altında; alta sığmazsa üstünde; yazı alanının içinde kalır */
    const o = ekranOlcegi(), sr = sag.getBoundingClientRect(), mr = el.getBoundingClientRect();
    let hr = span ? span.getBoundingClientRect() : null;
    if (!hr && aralik) { const l = aralik.getClientRects(); hr = l.length ? l[0] : (aralik.startContainer.nodeType === 1 ? aralik.startContainer : aralik.startContainer.parentNode).getBoundingClientRect(); }
    hr = hr || mr;
    const kg = kutu.offsetWidth * o, ky = kutu.offsetHeight * o;
    const x = Math.max(mr.left + 6, Math.min(hr.left, mr.right - kg - 8)), y = hr.bottom + 6 + ky > mr.bottom ? Math.max(mr.top + 4, hr.top - ky - 6) : hr.bottom + 6;
    kutu.style.left = ((x - sr.left) / o) + "px"; kutu.style.top = ((y - sr.top) / o) + "px";
    ciz(); giris.focus(); giris.select();
}
function ntFormulKapat(odakGeri) {
    const f = NT.formul;
    NT.formul = null;
    if (f && f.kutu) f.kutu.remove();
    document.querySelectorAll("#not-kok .nt-formul-kutu").forEach(k => k.remove());
    if (f && odakGeri) { const el = ntMetinEl(); if (el) { el.focus({ preventScroll: true }); if (f.aralik) { const s = window.getSelection(); s.removeAllRanges(); s.addRange(f.aralik); } } }
}
function ntFormulUygula() {
    const f = NT.formul, el = ntMetinEl();
    if (!f || !el) return;
    const v = ntFormulTemiz(f.giris.value);
    if (v && ntLatexMathml(v).hata) return;
    ntFormulKapat();
    el.focus({ preventScroll: true });
    ntGecmisIsle();
    if (f.span && f.span.isConnected) {
        if (!v) { const r = document.createRange(); r.setStartBefore(f.span); r.collapse(true); f.span.remove(); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); }
        else { f.span.setAttribute("data-formul", v); f.span.removeAttribute("data-cizili"); ntFormulCiz(el); const r = document.createRange(); r.setStartAfter(f.span); r.collapse(true); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); }
    } else if (v) {
        const s = window.getSelection();
        let r = f.aralik && el.contains(f.aralik.startContainer) ? f.aralik : s.rangeCount && el.contains(s.anchorNode) ? s.getRangeAt(0) : null;
        if (!r) { r = document.createRange(); r.selectNodeContents(el.lastElementChild || el); r.collapse(false); }
        r.deleteContents();
        ntFormulKoy(r, v);
    }
    ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
}
/* MARKDOWN: notun içeriği düz yazı (Markdown) olarak. Başlık (#), kalın / italik / üstü çizili, liste (iç içe, yapılacak
   listesi «- [x]»), numaralı liste, alıntı (>), kod bloğu (```dil), tablo (| … |), ayraç (---), bağlantı korunur. Görsel ve
   gömülü tahta dosyaya girmez (yerine «[Görsel]» yazılır); renk, yazı tipi, hizalama Markdown'da yoktur. */
function ntMarkdown(kok) {
    const satirIci = n => { let c = "";
        n.childNodes.forEach(x => {
            if (x.nodeType === 3) { c += x.nodeValue.replace(/\u00a0/g, " "); return; }
            if (x.nodeType !== 1) return;
            const t = x.tagName, ic = () => satirIci(x), sar = (i_, v) => { const y = v.trim(); return y ? (v.match(/^\s*/)[0] + i_ + y + i_ + v.match(/\s*$/)[0]) : v; };
            if (t === "BR") c += "\n";
            else if (t === "B" || t === "STRONG") c += sar("**", ic());
            else if (t === "I" || t === "EM") c += sar("*", ic());
            else if (t === "S" || t === "STRIKE" || t === "DEL") c += sar("~~", ic());
            else if (t === "CODE") c += sar("`", ic());
            else if (t === "A") { const h = x.getAttribute("href") || "", y = ic().trim(); c += !y ? "" : /^https?:|^mailto:/i.test(h) ? "[" + y + "](" + h + ")" : "«" + y + "»"; }
            else if (t === "IMG") c += "[Görsel]";
            else if (t === "SPAN" && x.hasAttribute("data-formul")) c += "$" + ntFormulTemiz(x.getAttribute("data-formul")) + "$";
            else if (t === "UL" || t === "OL" || t === "TABLE" || t === "PRE" || t === "BLOCKQUOTE") c += "\n" + blok(x, "").replace(/\n+$/, "") + "\n";
            else c += ic();
        });
        return c; };
    const liste = (l, girinti) => { let c = "", no = 0;
        [...l.children].forEach(li => { if (li.tagName !== "LI") return; no++;
            const isaret = l.tagName === "OL" ? no + ". " : l.dataset.tur === "yap" ? "- [" + (li.dataset.tik === "1" ? "x" : " ") + "] " : "- ";
            const kopya = li.cloneNode(true), altlar = [...kopya.querySelectorAll(":scope > ul, :scope > ol")]; altlar.forEach(a => a.remove());
            c += girinti + isaret + satirIci(kopya).trim().replace(/\n/g, "\n" + girinti + "  ") + "\n";
            [...li.children].forEach(a => { if (a.tagName === "UL" || a.tagName === "OL") c += liste(a, girinti + "  "); }); });
        return c; };
    const blok = (e, girinti) => { const t = e.tagName;
        if (t === "H1" || t === "H2" || t === "H3") return "#".repeat(+t[1]) + " " + satirIci(e).trim().replace(/\n/g, " ") + "\n\n";
        if (t === "UL" || t === "OL") return liste(e, girinti) + "\n";
        if (t === "PRE") return "```" + (e.getAttribute("data-dil") || "") + "\n" + e.textContent.replace(/\u00a0/g, " ").replace(/\n+$/, "") + "\n```\n\n";
        if (t === "HR") return "---\n\n";
        if (t === "BLOCKQUOTE") { const ic = [...e.childNodes].some(x => x.nodeType === 1 && /^(P|UL|OL|H1|H2|H3|PRE|TABLE)$/.test(x.tagName)) ? [...e.children].map(x => blok(x, "")).join("") : satirIci(e);
            return ic.trim().split("\n").map(s_ => "> " + s_).join("\n") + "\n\n"; }
        if (t === "TABLE") { const satirlar = [...e.rows].map(r => [...r.cells].map(h => satirIci(h).trim().replace(/\n/g, " ").replace(/\|/g, "\\|")));
            if (!satirlar.length) return "";
            const en = Math.max(...satirlar.map(r => r.length)), yaz = r => "| " + Array.from({ length: en }, (_, i) => r[i] || "").join(" | ") + " |";
            return yaz(satirlar[0]) + "\n" + "| " + Array.from({ length: en }, () => "---").join(" | ") + " |\n" + satirlar.slice(1).map(yaz).join("\n") + (satirlar.length > 1 ? "\n" : "") + "\n"; }
        const y = satirIci(e).replace(/[ \t]+\n/g, "\n").trim();
        return y ? y + "\n\n" : ""; };
    let c = "";
    [...kok.childNodes].forEach(x => { if (x.nodeType === 1) c += blok(x, ""); else if (x.nodeType === 3 && x.nodeValue.trim()) c += x.nodeValue.trim() + "\n\n"; });
    return c.replace(/\n{3,}/g, "\n\n").trim() + "\n";
}
function ntMarkdownIndir() {
    const el = ntMetinEl(), ae = ntEl(".nt-ad");
    if (!el || !NT.acik) return;
    const k = document.createElement("div"), ad = (ae && ae.value.trim()) || NT.acik.ad || "Not";
    k.innerHTML = ntTemizHtml(ntSerile(el));
    const ilk = k.firstElementChild, baslikli = ilk && ilk.tagName === "H1" && ilk.textContent.trim() === ad;
    ttIndir(new Blob([(baslikli ? "" : "# " + ad + "\n\n") + ntMarkdown(k)], { type: "text/markdown;charset=utf-8" }), ttDosyaAdi(ad) + ".md");
    NT.disariAcik = false; ntDisariCiz();
}
function ntDuzenleyiciKur(el) {
    NT.sonIyi = null;                                     /* (karakter sınırı: son geçerli hal bu nota aittir) */
    try { document.execCommand("defaultParagraphSeparator", false, "p"); } catch (e) { /* eski tarayıcı */ }
    el.addEventListener("input", e => {
        if (e.inputType === "insertText" && e.data === " ") ntKisayol(el);
        if (e.inputType === "insertText" && e.data === "$") ntFormulOto(el);
        ntEgikBak(el);
        if (NT.seciliGorsel && !el.contains(NT.seciliGorsel)) NT.seciliGorsel = null;
        ntIcerikDegisti();
        ntAracDurum();
    });
    el.addEventListener("beforeinput", e => { if (e.inputType === "historyUndo" || e.inputType === "historyRedo") { e.preventDefault(); ntGeriAl(e.inputType === "historyUndo" ? -1 : 1); return; }
        /* KARAKTER SINIRI: sınırda klavyeyle ekleme yapılamaz (silme ve seçiliyi kısaltma serbest) */
        if (/^insert(Text|Paragraph|LineBreak|CompositionText|FromComposition|ReplacementText)$/.test(e.inputType || "")) {
            const ek = e.inputType === "insertParagraph" || e.inputType === "insertLineBreak" ? 1 : (e.data || "").length || 1;
            if (ek > ntSinirKalan()) { e.preventDefault(); ntSinirUyar(Math.max(0, ntSinirKalan())); }
        } });
    el.addEventListener("keydown", e => {
        const ctrl = e.ctrlKey || e.metaKey, t = String(e.key || "").toLowerCase();
        if (NT.egik && ntEgikTus(e)) return;                         /* «/» menüsü açıkken oklar, Enter, Esc menünündür */
        if (e.altKey && e.shiftKey && !ctrl && (e.key === "ArrowUp" || e.key === "ArrowDown")) { if (ntBtTusTasi(el, e.key === "ArrowUp" ? -1 : 1)) e.preventDefault(); return; }   /* (bloğu yukarı / aşağı taşı) */
        if (ntKenarTus(e)) return;                                   /* (ok tuşuyla notun başındaki / sonundaki kod bloğundan, tablodan çıkma) */
        if (e.altKey && e.shiftKey && !ctrl && (t === "d" || t === "t")) { e.preventDefault(); ntKomut(t === "d" ? "tarih" : "saat"); return; }      /* Alt+Shift+D: tarih, Alt+Shift+T: tarih ve saat (Word / OneNote'taki gibi) */
        if (ctrl && e.key === "Enter" && !e.altKey) {                 /* Ctrl+Enter: yapışkan nottan çıkar; düz yazıda SAYFA SONU ekler (Word'deki gibi); kod bloğunda aşağıdaki kural */
            const yn = ntYakin("blockquote[data-not]");
            if (yn) { e.preventDefault(); ntKodCik(yn); return; }
            if (!ntYakin("pre, table, li")) { e.preventDefault(); ntSayfaSonu(); return; }
        }
        const kod = !ctrl || e.key === "Enter" ? ntYakin("pre") : null;
        if (kod && !e.altKey) {                                      /* KOD BLOĞUNDA: Enter satır açar (blok bölünmez), Tab dört boşluk yazar, Ctrl+Enter bloktan çıkar */
            if (e.key === "Enter" && ctrl) { e.preventDefault(); ntKodCik(kod); return; }
            if (e.key === "Enter") { e.preventDefault(); ntGecmisBekle(); try { document.execCommand("insertLineBreak"); } catch (err) { /* uygulanamadı */ } return; }
            if (e.key === "Tab" && !e.shiftKey) { e.preventDefault(); try { document.execCommand("insertText", false, "    "); } catch (err) { /* uygulanamadı */ } return; }
        }
        if (ctrl && t === "z") { e.preventDefault(); ntGeriAl(e.shiftKey ? 1 : -1); return; }
        if (ctrl && t === "y") { e.preventDefault(); ntGeriAl(1); return; }
        if (ctrl && t === "k") { e.preventDefault(); ntKomut("bag"); return; }
        if (ctrl && (t === "f" || t === "h")) { e.preventDefault(); ntBulAc(); if (t === "h") { const y_ = ntEl(".nt-bul-yeni"); if (y_ && NT.bul.aranan) y_.focus(); } return; }
        if ((e.key === "Delete" || e.key === "Backspace") && NT.seciliGorsel && el.contains(NT.seciliGorsel)) { e.preventDefault(); ntGecmisIsle(); NT.seciliGorsel.remove(); NT.seciliGorsel = null; ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum(); return; }
        if (e.key === "Tab" && !ctrl && !e.altKey) {
            const h = ntYakin("td, th");
            if (h) {                                                  /* tabloda: sonraki / önceki hücre; sonda yeni satır */
                e.preventDefault();
                const hucreler = [...h.closest("table").querySelectorAll("td, th")];
                let hedef = hucreler[hucreler.indexOf(h) + (e.shiftKey ? -1 : 1)];
                if (!hedef && !e.shiftKey) { ntTablo("satir"); hedef = h.parentNode.nextSibling && h.parentNode.nextSibling.cells[0]; }
                if (hedef) { const r = document.createRange(); r.selectNodeContents(hedef); r.collapse(true); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); }
            } else if (ntYakin("li")) { e.preventDefault(); ntGecmisIsle(); try { document.execCommand(e.shiftKey ? "outdent" : "indent"); } catch (err) { /* uygulanamadı */ } ntIcerikDegisti(true); ntGecmisIsle(); }
        }
    });
    /* yapılacak maddesinin kutusuna basınca işaretlenir; görsele basınca seçilir; Ctrl ile bağlantıya basınca açılır */
    el.addEventListener("mousedown", e => {
        const li = e.target && e.target.nodeType === 1 && e.target.matches('ul[data-tur="yap"] > li') ? e.target : null;
        if (li && e.clientX - li.getBoundingClientRect().left < 26) {
            e.preventDefault();
            ntGecmisIsle();
            li.dataset.tik = li.dataset.tik === "1" ? "0" : "1";
            ntIcerikDegisti(true); ntGecmisIsle(); ntAracDurum();
        }
    });
    el.addEventListener("dblclick", e => ntBosTikla(e, true));
    el.addEventListener("click", e => {
        const t = e.target;
        if (t === el) ntBosTikla(e, false);                          /* (boş yere tıklama: orada yazılabilsin) */
        if (NT.formul) ntFormulKapat();                              /* (açık formül kutusu: yazıya tıklanınca uygulanmadan kapanır) */
        if (t && t.tagName === "IMG") { ntGorselSec(t); return; }
        const fm = t && t.closest ? t.closest("span[data-formul]") : null;
        if (fm && el.contains(fm)) { e.preventDefault(); ntFormulAc(fm); return; }
        if (NT.seciliGorsel) ntGorselSec(null);
        const a = t && t.closest ? t.closest("a") : null;
        if (a && a.getAttribute("data-sayfa") === "1") { e.preventDefault(); ntBagAc(a.getAttribute("href")); return; }      /* (sayfa çipi: tek tıkla o nota gidilir) */
        if (a && (e.ctrlKey || e.metaKey) && NT_BAG.test(a.getAttribute("href") || "")) { e.preventDefault(); ntBagAc(a.getAttribute("href")); }
    });
    el.addEventListener("paste", e => {
        const cd = e.clipboardData;
        if (!cd) return;
        /* KARAKTER SINIRI: sığmayan yapıştırma hiç alınmaz (yarım yapıştırılmaz) */
        const duzUz = (cd.getData("text/plain") || "").trim().length, kalan = ntSinirKalan();
        if (duzUz > kalan) { e.preventDefault(); ntSinirUyar(Math.max(0, kalan)); return; }
        const dosyalar = [...(cd.files || [])].filter(f => /^image\//.test(f.type || ""));
        const html = cd.getData("text/html"), tabloVar = /<table[\s>]/i.test(html || "");
        /* (Excel hücreleri kopyalanınca panoda hem TABLO hem de hücrelerin RESMİ olur: tablo öne alınır) */
        if (dosyalar.length && !tabloVar) { e.preventDefault(); dosyalar.forEach(ntGorselYukle); return; }
        if (!html) {                                                  /* düz metin: sekmeyle ayrılmış satırlar TABLO olur; değilse tarayıcı kendisi yapıştırır */
            const tablo = ntSekmedenTablo(cd.getData("text/plain"));
            if (!tablo) return;
            e.preventDefault();
            ntGecmisIsle();
            try { document.execCommand("insertHTML", false, tablo); } catch (err) { /* yapıştırılamadı */ }
            ntIcerikDegisti(true); ntGecmisIsle();
            return;
        }
        e.preventDefault();
        ntGecmisIsle();
        const temiz = ntTemizHtml(html);
        try { if (temiz) document.execCommand("insertHTML", false, temiz); else document.execCommand("insertText", false, cd.getData("text/plain")); } catch (err) { /* yapıştırılamadı */ }
        ntIcerikDegisti(true); ntGecmisIsle();
    });
    el.addEventListener("dragover", e => { if (e.dataTransfer && [...(e.dataTransfer.types || [])].includes("Files")) e.preventDefault(); });
    el.addEventListener("drop", e => {
        const dosyalar = e.dataTransfer ? [...(e.dataTransfer.files || [])].filter(f => /^image\//.test(f.type || "")) : [];
        if (!dosyalar.length) return;
        e.preventDefault();
        try { const r = document.caretRangeFromPoint ? document.caretRangeFromPoint(e.clientX, e.clientY) : null; if (r && el.contains(r.startContainer)) NT.imlec = r; } catch (err) { /* yer bulunamadı: sona eklenir */ }
        dosyalar.forEach(ntGorselYukle);
    });
}
/* Yazıdaki son seçim hatırlanır: dil modeli satırındaki kutuya yazarken seçim kaybolsa da «seçili bölüm» durur */
document.addEventListener("selectionchange", () => {
    const el = ntMetinEl();
    if (!el) return;
    const s = window.getSelection();
    if (!s.rangeCount || !el.contains(s.anchorNode)) return;
    NT.sonSecim = s.isCollapsed ? null : s.getRangeAt(0).cloneRange();
    NT.imlec = s.getRangeAt(0).cloneRange();
    ntKapsamYaz();
    ntAracDurum();
});
/* ---- KARAKTER SINIRI: sınıra gelince YAZILAMAZ (eskiden yazılır ama kaydedilmezdi). Klavyeyle ekleme sınırda durdurulur;
   sığmayan yapıştırma hiç alınmaz; başka bir yoldan (ekleme düğmeleri, dil modeli önerisi) sınır aşılırsa yazı sınırın
   altındaki son haline döner. Silmek ve seçili yazının yerine daha kısasını yazmak her zaman serbesttir. ---- */
function ntSinirUyar(kalan) {
    NT.aracHata = "Not en çok " + ftBinlik(NT.sinir.metin) + " karakter alır" + (kalan >= 0 ? " (kalan: " + ftBinlik(kalan) + ")" : "") + "; eklenen yazı alınmadı.";
    ntAracBilgi();
}
function ntSinirKalan() {
    const el = ntMetinEl(), s = window.getSelection();
    const secili = el && s.rangeCount && !s.isCollapsed && el.contains(s.anchorNode) ? s.toString().length : 0;
    return NT.sinir.metin - (NT.uzunluk || 0) + secili;
}
/* İçerik değiştikten sonra: sınır aşıldıysa son geçerli hale dön. Doner: geri alındı mı. */
function ntSinirBak(el) {
    const uz = ntDuzMetin(el).trim().length, sinir = NT.sinir.metin;
    if (uz > sinir && typeof NT.sonIyi === "string") {
        el.innerHTML = NT.sonIyi;
        ntGorselBagla(el, NT.acik && NT.acik.id);
        const r = document.createRange(); r.selectNodeContents(el); r.collapse(false);
        const sc = window.getSelection(); sc.removeAllRanges(); sc.addRange(r);
        ntSinirUyar(sinir - ntDuzMetin(el).trim().length);
        return true;
    }
    /* (son geçerli hal yalnız sınıra yakınken saklanır: uzak bir nottan tek adımda sınırı aşan tek yol olan büyük yapıştırma ayrıca denetlenir) */
    NT.sonIyi = uz <= sinir && uz > sinir - 60000 ? el.innerHTML : uz <= sinir ? null : NT.sonIyi;
    return false;
}
function ntDegisti() {
    NT.kayit = "bekliyor";
    ntDurumYaz();
    clearTimeout(NT.zamanlayici);
    NT.zamanlayici = setTimeout(ntKaydet, 900);
}
/* zorla: «Kaydet» düğmesi / Ctrl+S. Değişiklik olmasa da istek gider: sunucu kaydın yerinde olduğunu doğrular. */
function ntKaydet(zorla) {
    clearTimeout(NT.zamanlayici);
    NT.zamanlayici = null;
    const a = NT.acik, me = ntMetinEl(), ae = ntEl(".nt-ad");
    if (!a || !me || !ae || NT.ortakAcik || me.ntAcik !== a) return Promise.resolve();       /* (salt okunur ortak not görünürken kayıt yapılmaz) */
    if (NT.suruyor) { NT.sonra = true; return NT.suruyor; }
    const html = ntSerile(me), ad = ae.value.replace(/\s+/g, " ").trim();
    const duzen = JSON.stringify(a.duzen || { en: "tam" });
    if (!zorla && html === NT.kayitliHtml && duzen === NT.kayitliDuzen && (ad === a.ad || !ad)) { if (NT.kayit !== "hata") NT.kayit = "tamam"; ntDurumYaz(); return Promise.resolve(); }
    NT.kayit = "suruyor";
    ntDurumYaz();
    const id = a.id;
    NT.suruyor = ntIstek("kaydet", { id: id, ad: ad || a.ad, icerik: html, duzen: JSON.parse(duzen) }).then(j => {      /* (ad kutusu o an boşsa eski ad korunur) */
        NT.suruyor = null;
        const tekrar = NT.sonra;
        NT.sonra = false;
        if (!NT.acik || NT.acik.id !== id) { ntListeCiz(); return; }
        if (j.tamam && j.acik) {
            NT.kayitliHtml = html; NT.kayitliDuzen = duzen;
            if (NT.isAcik) setTimeout(() => { if (NT.isAcik && !NT.suruyor) ntIslerOku(); }, 0);       /* (yapılacaklar listesi açıksa: not kaydedildi, liste yeniden okunur) */
            NT.acik.metin = j.acik.metin; NT.acik.icerik = j.acik.icerik; NT.acik.ad = j.acik.ad; NT.acik.zaman = j.acik.zaman; NT.kayitHata = "";
            if (j.acik.surumler) { NT.acik.surumler = j.acik.surumler; ntSurumDugmeYaz(); if (NT.surumAcik) ntSurumCiz(); }
            const me2 = ntMetinEl(), ae2 = ntEl(".nt-ad");
            if (ae2 && document.activeElement !== ae2) ae2.value = j.acik.ad;
            NT.kayit = (me2 && ntSerile(me2) !== html) || tekrar || JSON.stringify(NT.acik.duzen || { en: "tam" }) !== duzen ? "bekliyor" : "tamam";
        } else { NT.kayit = "hata"; NT.kayitHata = j.hata || ""; }
        ntDurumYaz();
        ntListeCiz();
        if (NT.kayit === "bekliyor") ntDegisti();
    });
    return NT.suruyor;
}
/* Bekleyen değişiklik hemen kaydedilir (başka nota / sayfaya geçerken). Doner: kayıt bitince çözülen söz. */
function ntBirak() {
    if (NT.zamanlayici || NT.kayit === "bekliyor") return ntKaydet() || Promise.resolve();
    return NT.suruyor || Promise.resolve();
}
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden" && NT.acik) ntBirak(); });
window.addEventListener("pagehide", () => { if (NT.acik) ntBirak(); });
function ntSayacYaz() {
    const s = ntEl(".nt-sayac"), me = ntMetinEl();
    /* SAYAÇ: «N kelime · M / EN ÇOK karakter» (en çok: sunucunun sınırı; her zaman yazar). %90'dan sonra koyulaşır,
       sınıra gelince kırmızı olur (o noktadan sonra yazılamaz: ntSinirBak). */
    if (s && me) { const duz = ntDuzMetin(me).trim(), uz = duz.length, kelime = duz ? duz.split(/\s+/).length : 0, sinir = NT.sinir.metin, yakin = uz >= sinir * 0.9;
        NT.uzunluk = uz;
        s.textContent = ftBinlik(kelime) + " kelime · " + ftBinlik(uz) + " / " + ftBinlik(sinir) + " karakter";
        s.classList.toggle("nt-yakin", yakin && uz < sinir);
        s.title = "Bir not en çok " + ftBinlik(sinir) + " karakter alır";
        s.classList.toggle("nt-asim", uz >= sinir); }
}
function ntDurumYaz() {
    const c = ntEl(".nt-durum");
    ntSayacYaz();
    if (!c) return;
    /* «Kaydedildi»nin yanında son kaydın SAATİ yazar (sunucunun döndürdüğü kayıt zamanı): kaydın gerçekten yapıldığı görülsün */
    const zaman = NT.acik && NT.acik.zaman ? Number(NT.acik.zaman) : 0;
    let saat = "";
    try { saat = zaman ? new Date(zaman * 1000).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" }) : ""; } catch (e) { saat = ""; }
    const d = { tamam: ["Kaydedildi" + (saat ? " · " + saat : ""), "yesil", zaman ? "Son kayıt: " + gpTarih(zaman) : ""], bekliyor: ["Kaydediliyor", "gri", "Yazdıklarınız birazdan kaydedilecek"], suruyor: ["Kaydediliyor", "gri", ""],
                hata: ["Kaydedilemedi", "kirmizi", NT.kayitHata] }[NT.kayit] || ["", "gri", ""];
    c.className = "kts-cip nt-durum " + d[1];
    c.textContent = d[0];
    c.title = d[2];
    const y = ntEl(".nt-yeniden");
    if (y) y.hidden = NT.kayit !== "hata";
    const kd = ntEl(".nt-kaydet");
    if (kd) kd.disabled = NT.kayit === "suruyor";
}
/* ---- liste ---- */
function ntListeCiz() {
    const l = ntEl(".nt-liste"), say = ntEl(".nt-sayi");
    if (!l) return;
    l.textContent = "";
    const kps = ntEl(".nt-kapsam-satir");
    if (kps) kps.querySelectorAll(".nt-kapsam-sec").forEach(c => { const s_ = c.dataset.kapsam === (NT.kapsam || "benim"); c.classList.toggle("secili", s_); c.setAttribute("aria-pressed", s_ ? "true" : "false"); if (c.dataset.kapsam === "ortak") ortakSekmeYaz("not", c, "Ortak Notlar"); });
    yrmCiz("not");
    if (NT.kapsam === "ortak") {                          /* ORTAK NOTLAR: etiket süzgeci, yapılacaklar ve silinenler bu kapsamda yok */
        ["nt-etiket-suz", "nt-is-dugme", "nt-cop-dugme"].forEach(x => { const e = ntEl("." + x); if (e) e.hidden = true; });
        ntOrtakListeCiz(l, say);
        return;
    }
    /* ARAMA: yazarken önce listedeki bilgide (ad, ilk satırlar, etiketler) süzülür; kısa bir bekleyişten sonra sunucu notların
       METNİNİN TAMAMINDA arar (ntAraIste) ve sonuç eşleşmenin çevresiyle gösterilir. ETİKET SÜZGECİ: seçilen etiketlerin
       HEPSİNİ taşıyan notlar kalır. */
    const ara = NT.ara.trim().toLocaleLowerCase("tr-TR"), sozler = ara.split(/\s+/).filter(Boolean);
    NT.etiketSuz = NT.etiketSuz.filter(e => NT.notlar.some(n => (n.etiketler || []).indexOf(e) !== -1));
    const bs = NT.bagSuz;                                 /* ADIM SÜZGECİ: bir adımın «Not» düğmesinden gelindiyse yalnız o adımın notları */
    const etiketli = NT.notlar.filter(n => NT.etiketSuz.every(e => (n.etiketler || []).indexOf(e) !== -1) && (!bs || (n.bag && n.bag.calisma === bs.calisma && n.bag.adim === bs.adim)));
    const sunucu = NT.araSonuc && NT.araSonuc.sorgu === NT.ara.trim() ? NT.araSonuc.sonuc : null, parca = {};
    if (sunucu) sunucu.forEach(x => { parca[x.id] = x; });
    const uygun = sunucu ? sunucu.map(x => etiketli.find(n => n.id === x.id)).filter(Boolean)
        : etiketli.filter(n => { const yazi = (n.ad + " " + (n.onizleme || "") + " " + (n.etiketler || []).join(" ")).toLocaleLowerCase("tr-TR"); return sozler.every(s_ => yazi.indexOf(s_) !== -1); });
    if (say) say.textContent = ara || NT.etiketSuz.length || bs ? ftBinlik(uygun.length) + " / " + ftBinlik(NT.notlar.length) + " not" : ftBinlik(NT.notlar.length) + " not";
    const suz = ntEl(".nt-etiket-suz");
    if (suz) {
        suz.textContent = "";
        const sayim = {};
        NT.notlar.forEach(n => (n.etiketler || []).forEach(e => { sayim[e] = (sayim[e] || 0) + 1; }));
        const hepsi = Object.keys(sayim).sort((x, y) => sayim[y] - sayim[x] || x.localeCompare(y, "tr")).slice(0, 30);
        suz.hidden = (!hepsi.length && !bs) || NT.copAcik;
        if (bs) { const b = elYap("button", "gl-cip gl-cip-tik nt-bag-suz secili", calismaAdiYaz(bs.calisma) + " · " + bs.adim_ad + " ×");
            b.type = "button"; b.title = "Yalnız bu adımın notları gösteriliyor; bütün notları görmek için basın"; b.setAttribute("aria-pressed", "true");
            b.onclick = () => { NT.bagSuz = null; ntListeCiz(); };
            suz.appendChild(b); }
        hepsi.forEach(e => { const b = elYap("button", "gl-cip gl-cip-tik nt-etiket-sec" + (NT.etiketSuz.indexOf(e) !== -1 ? " secili" : ""), e + " · " + ftBinlik(sayim[e]));
            b.type = "button"; b.dataset.etiket = e; b.title = "«" + e + "» etiketli notları göster"; b.setAttribute("aria-pressed", NT.etiketSuz.indexOf(e) !== -1 ? "true" : "false");
            b.onclick = () => { NT.etiketSuz = NT.etiketSuz.indexOf(e) === -1 ? NT.etiketSuz.concat([e]) : NT.etiketSuz.filter(x => x !== e); ntListeCiz(); };
            suz.appendChild(b); });
    }
    /* YAPILACAKLAR düğmesi (sol altta): bütün notlardaki İŞARETLENMEMİŞ yapılacakların toplamı; basınca liste onları gösterir */
    const isD = ntEl(".nt-is-dugme"), isSay = NT.notlar.reduce((t, n) => t + (n.acik_is || 0), 0);
    if (isD) { isD.hidden = (!isSay && !NT.isAcik) || NT.copAcik; isD.textContent = NT.isAcik ? "Notlara Dön" : "Yapılacaklar · " + ftBinlik(isSay);
        isD.title = NT.isAcik ? "Not listesine dön" : "Bütün notlardaki işaretlenmemiş yapılacakları tek listede göster"; isD.setAttribute("aria-pressed", NT.isAcik ? "true" : "false"); }
    if (NT.isAcik && !NT.copAcik) {
        const v = NT.isler;
        if (suz) suz.hidden = true;
        if (say) say.textContent = v ? ftBinlik(v.toplam) + " açık iş" : "";
        if (!v) { l.appendChild(elYap("div", "nt-liste-bos", NT.islerHata || "Yapılacaklar okunuyor")); }
        else if (!v.notlar.length) l.appendChild(elYap("div", "nt-liste-bos", "Açık iş yok"));
        else { v.notlar.forEach(n => {
                const g = elYap("div", "nt-is-grup");
                g.appendChild(elYap("b", "nt-is-not", n.ad));
                n.isler.forEach(y => { const b = elYap("button", "nt-is-oge", y); b.type = "button"; b.title = "Notu aç ve bu işi göster";
                    b.onclick = () => ntKaynakAc({ id: n.id, parca: y }); g.appendChild(b); });
                l.appendChild(g); });
            if (v.kirpildi) l.appendChild(elYap("div", "nt-liste-bos", "İlk " + ftBinlik(v.notlar.reduce((t, n) => t + n.isler.length, 0)) + " iş gösteriliyor")); }
        const cop0 = ntEl(".nt-cop-dugme"); if (cop0) cop0.hidden = true;
        return;
    }
    /* SİLİNENLER düğmesi (sol altta): silinmiş not varsa görünür; basınca liste silinenleri gösterir */
    const cop = ntEl(".nt-cop-dugme");
    if (cop) { cop.hidden = !NT.silinenler.length && !NT.copAcik; cop.textContent = NT.copAcik ? "Notlara Dön" : "Silinenler · " + ftBinlik(NT.silinenler.length);
        cop.title = NT.copAcik ? "Not listesine dön" : "Silinen notlar " + ftBinlik(NT.sinir.cop_gun || 30) + " gün saklanır; geri getirebilirsiniz"; cop.setAttribute("aria-pressed", NT.copAcik ? "true" : "false"); }
    if (NT.copAcik) {
        if (say) say.textContent = ftBinlik(NT.silinenler.length) + " silinen not";
        if (!NT.silinenler.length) { l.appendChild(elYap("div", "nt-liste-bos", "Silinen not yok")); return; }
        NT.silinenler.forEach(n => {
            const k = elYap("div", "nt-oge nt-cop-oge", "");
            k.append(elYap("b", "nt-oge-ad", n.ad), elYap("span", "nt-oge-on", n.onizleme || "Boş not"), elYap("span", "nt-oge-tarih", "Silindi: " + gpTarih(n.silindi)));
            const dg = elYap("div", "nt-cop-dg");
            if (NT.kaliciOnay === n.id) dg.append(elYap("b", "gp-sil-soru nt-kalici-soru", "Kalıcı silinsin mi? Geri alınamaz."), gpDugme("Evet, Sil", "nt-kalici-evet gp-ana-btn", () => ntKaliciSil(n.id), "«" + n.ad + "» notunu kalıcı olarak sil"),
                gpDugme("Vazgeç", "nt-kalici-vazgec", () => { NT.kaliciOnay = null; ntListeCiz(); }));
            else dg.append(gpDugme("Geri Getir", "nt-geri-getir", () => ntGeriGetir(n.id), "«" + n.ad + "» notunu geri getir"), gpDugme("Kalıcı Sil", "nt-kalici-sil", () => { NT.kaliciOnay = n.id; ntListeCiz(); }, "«" + n.ad + "» notunu kalıcı olarak sil"));
            k.appendChild(dg);
            l.appendChild(k);
        });
        return;
    }
    /* yeni klasör formu listenin başında */
    if (NT.klasorForm && NT.klasorForm.tur === "yeni") l.appendChild(ntKlasorFormu("yeni"));
    if (!uygun.length && !NT.klasorler.length) { l.appendChild(elYap("div", "nt-liste-bos", !NT.notlar.length ? "Henüz not yok" : ara && !sunucu && NT.araZaman ? "Aranıyor" : ara ? "Aramaya uyan not yok" : "Bu etiketlerde not yok")); return; }
    /* ARAMA / SÜZGEÇ varken düz liste; yoksa KLASÖR AĞACI (alt sayfalar üst notunun altında, girintili) */
    if (ara || NT.etiketSuz.length || bs) {
        if (!uygun.length) l.appendChild(elYap("div", "nt-liste-bos", ara && !sunucu && NT.araZaman ? "Aranıyor" : ara ? "Aramaya uyan not yok" : "Bu etiketlerde not yok"));
        uygun.forEach(n => l.appendChild(ntOgeYap(n, parca[n.id], 0)));
        return;
    }
    const kimlikler = new Set(uygun.map(n => n.id)), klasorVar = new Set(NT.klasorler.map(k => k.id)), cocuklar = {};
    uygun.forEach(n => { if (n.ust && kimlikler.has(n.ust)) (cocuklar[n.ust] = cocuklar[n.ust] || []).push(n); });
    const kokler = uygun.filter(n => !(n.ust && kimlikler.has(n.ust))), gorulen = new Set();
    const diz = (n, duzey) => { if (gorulen.has(n.id)) return; gorulen.add(n.id); l.appendChild(ntOgeYap(n, null, duzey)); (cocuklar[n.id] || []).forEach(c => diz(c, Math.min(duzey + 1, 4))); };
    const say_ = n => 1 + (cocuklar[n.id] || []).reduce((t, c) => t + say_(c), 0);
    if (!NT.klasorler.length) { kokler.forEach(n => diz(n, 0)); return; }
    NT.klasorler.forEach(k => {
        const icinde = kokler.filter(n => n.klasor === k.id), b = ntKlasorBasi(k, icinde.reduce((t, n) => t + say_(n), 0), "klasor");
        l.appendChild(b.kok);
        const altSatir = ntKlasorAltSatir(k, NT_KLASOR, "Bu Klasöre Not", () => ntYeniNot({ klasor: k.id }), "Notlar");
        if (altSatir) l.appendChild(altSatir);
        if (!b.kapali) { if (!icinde.length) l.appendChild(elYap("div", "nt-liste-bos nt-klasor-bos", "Bu klasörde not yok")); icinde.forEach(n => diz(n, 1)); }
    });
    const disinda = kokler.filter(n => !n.klasor || !klasorVar.has(n.klasor)), b0 = ntKlasorBasi({ id: "", ad: "Klasörsüz" }, disinda.reduce((t, n) => t + say_(n), 0), "klasor");
    l.appendChild(b0.kok);
    if (!b0.kapali) disinda.forEach(n => diz(n, 1));
}
/* Klasörün «Düzenle» satırı: bu klasöre ekle, yeniden adlandır, iki adımlı sil (ya da ad formu). Açık değilse null. */
function ntKlasorAltSatir(k, B, yeniAd, yeniFn, cogul) {
    const d = B.d;
    if (d.klasorAcik !== k.id) return null;
    if (d.klasorForm && d.klasorForm.tur === "ad" && d.klasorForm.id === k.id) return ntKlasorFormu("ad", k, B);
    const dg = elYap("div", "nt-klasor-dg"), kucuk = cogul.toLocaleLowerCase("tr-TR");
    if (d.klasorSil === k.id) dg.append(elYap("b", "gp-sil-soru nt-klasor-soru", "Klasör silinsin mi? " + cogul + " silinmez."), gpDugme("Evet, Sil", "nt-klasor-sil-evet gp-ana-btn", () => { d.klasorAcik = null; B.istek("klasor_sil", { klasor: k.id }); }, "«" + k.ad + "» klasörünü sil; içindeki " + kucuk + " klasörsüz kalır"), gpDugme("Vazgeç", "nt-klasor-sil-vazgec", () => { d.klasorSil = null; B.ciz(); }));
    else dg.append(gpDugme(yeniAd, "nt-klasor-yeni", () => { d.klasorAcik = null; yeniFn(); }, "«" + k.ad + "» klasöründe yeni aç"), gpDugme("Yeniden Adlandır", "nt-klasor-adlandir", () => { d.klasorForm = { tur: "ad", id: k.id, deger: k.ad }; B.ciz(); }), gpDugme("Sil", "nt-klasor-sil", () => { d.klasorSil = k.id; B.ciz(); }, "Klasörü sil (" + kucuk + " silinmez)"));
    return dg;
}
/* ORTAK NOTLAR listesi: başkalarının notları, sahibine göre gruplu (salt okunur). */
function ntOrtakListeCiz(l, say) {
    const v = NT.ortak, q = NT.ara.trim().toLocaleLowerCase("tr-TR");
    if (v === null || v === undefined) { l.appendChild(elYap("div", "nt-liste-bos", "Ortak notlar okunuyor")); if (say) say.textContent = ""; return; }
    const uygun = v.filter(n => !q || (n.ad + " " + (n.onizleme || "") + " " + (n.sahip_ad || "")).toLocaleLowerCase("tr-TR").indexOf(q) !== -1);
    if (say) say.textContent = q ? ftBinlik(uygun.length) + " / " + ftBinlik(v.length) + " not" : ftBinlik(v.length) + " not";
    if (!uygun.length) { l.appendChild(elYap("div", "nt-liste-bos", v.length ? "Aramaya uyan not yok" : "Ortak alanda başkasının notu yok")); return; }
    const sahipler = [];
    uygun.forEach(n => { let g = sahipler.find(x => x.id === n.sahip); if (!g) { g = { id: n.sahip, ad: n.sahip_ad || n.sahip, notlar: [] }; sahipler.push(g); } g.notlar.push(n); });
    sahipler.sort((x, y) => x.ad.localeCompare(y.ad, "tr")).forEach(g => { const b = ntKlasorBasi(g, g.notlar.length, "sahip"); l.appendChild(b.kok); if (!b.kapali) g.notlar.forEach(n => l.appendChild(ntOgeYap(n, null, 1, true))); });
}
/* ---- dil modeli ---- */
function ntSecim() {
    const el = ntMetinEl();
    if (!el) return { secili: false, metin: "", aralik: null };
    const r = NT.sonSecim;
    if (r && !r.collapsed && el.contains(r.commonAncestorContainer) && r.toString().trim()) {
        /* SEÇİLİ BÖLÜM: düz metni SATIR SONLARIYLA (paragraf, madde, hücre ayrı satır) ve biçimli hali. Aralığın kendi yazısı
           (toString) paragrafları tek satıra yapıştırırdı: dil modeli satır düzenini göremezdi. */
        const d = document.createElement("div");
        d.className = "nt-icerik"; d.setAttribute("style", "position:absolute;left:-99999px;top:0;width:800px;opacity:0;pointer-events:none"); d.setAttribute("aria-hidden", "true");      /* (gizli DEĞİL: gizli yazının satır düzeni okunamaz) */
        d.appendChild(r.cloneContents());
        /* (yalnız madde seçildiyse liste kabuğu geri konur: maddeler liste olarak kalsın. Tablonun bir parçası seçildiyse
           biçimli yol kullanılmaz: hücreler kabuksuz taşınamaz.) */
        const ust = r.commonAncestorContainer.nodeType === 1 ? r.commonAncestorContainer : r.commonAncestorContainer.parentNode;
        const cocuk = [...d.children], liste = cocuk.some(c => c.tagName === "LI") && ust.closest ? ust.closest("ul, ol") : null;
        if (liste) { const y = liste.cloneNode(false); while (d.firstChild) y.appendChild(d.firstChild); d.appendChild(y); }
        const tabloParca = cocuk.some(c => /^(TR|TD|TH|TBODY|THEAD)$/.test(c.tagName));
        const satirIci = !d.querySelector("p, h1, h2, h3, ul, ol, li, table, pre, blockquote");
        el.parentNode.appendChild(d);
        const metin = ntDuzMetin(d).trim() || r.toString(), html = tabloParca ? "" : ntTemizHtml(ntSerile(d));
        d.remove();
        return { secili: true, metin: metin, ham: r.toString(), html: html, satirIci: satirIci, aralik: r };
    }
    return { secili: false, metin: ntDuzMetin(el).trim(), html: ntTemizHtml(ntSerile(el)), aralik: null };
}
function ntKapsamYaz() {
    const c = ntEl(".nt-kapsam");
    if (!c) return;
    const s = ntSecim();
    c.textContent = (s.secili ? "Seçili bölüm: " : "Notun tamamı: ") + ftBinlik(s.metin.length) + " karakter";
    c.title = s.secili ? "Dil modeli yalnız seçtiğiniz bölüm üzerinde çalışır" : "Dil modeli notun tamamı üzerinde çalışır; bir bölümü seçerseniz yalnız o gider";
    c.classList.toggle("sari", s.metin.length > NT.sinir.dm_metin);
    c.classList.toggle("gri", s.metin.length <= NT.sinir.dm_metin);
}
function ntDm(istek, talimat) {
    if (!NT.acik || NT.dm) return;
    const s = ntSecim(), no = ++NT.dmNo;
    NT.dm = { istek: istek, no: no };
    NT.oneri = null; NT.dmHata = "";
    ntDmCiz();
    /* («Çevir» ve «Yazımı Düzelt» BİÇİMİ KORUR: bölümün biçimli hali de gider; sunucu iskeleti tutar, yalnız yazıyı değiştirir) */
    const govde = { id: NT.acik.id, istek: istek, talimat: talimat || "", kaynak: s.metin };
    if ((istek === "cevir" || istek === "duzelt") && s.html) govde.kaynak_icerik = s.html;
    ntIstek("dm", govde).then(j => {
        if (!NT.dm || NT.dm.no !== no) return;          /* iptal edildi ya da başka nota geçildi: sonuç kullanılmaz */
        NT.dm = null;
        if (j.tamam && j.oneri) { NT.oneri = Object.assign({ secim: s.secili, satirIci: !!s.satirIci, aralik: s.aralik ? s.aralik.cloneRange() : null, kaynakMetin: s.metin, kaynakHam: s.ham }, j.oneri);
            /* (eylem maddeleri: notta dayanağı olanlar seçili gelir; denetlenecekleri kullanıcı kendisi seçer) */
            if (NT.oneri.maddeler) NT.oneri.maddeler.forEach(m => { m.secili = !!m.dayanak && !(m.yeni_sayilar || []).length; }); }
        else NT.dmHata = j.hata || "Dil modeli cevap veremedi.";
        ntDmCiz();
    });
}
/* Öneri nota uygulanır; araç çubuğundaki «Geri al» (Ctrl+Z) ile dönülür. Öneri düz metindir; «- » ve «1. » satırları
   liste olur. «Notun Yerine Koy» notun BÜTÜN içeriğini (biçim, tablo, görsel dahil) öneriyle değiştirir. */
function ntUygula(tur) {
    const el = ntMetinEl(), o = NT.oneri;
    if (!el || !o) return;
    /* (eylem maddeleri: yalnız SEÇİLİ maddeler onay kutulu liste olarak eklenir) */
    if (o.maddeler) { const sec = o.maddeler.filter(m => m.secili); if (!sec.length) return;
        o.metin = sec.map(m => { const ek = [m.kim, m.zaman].filter(Boolean).join(" · "); return "[ ] " + m.is + (ek ? " (" + ek + ")" : ""); }).join("\n"); tur = "ekle"; }
    ntGecmisIsle();
    if (o.icerik) {
        /* BİÇİMLİ ÖNERİ (çeviri, yazım düzeltme): başlık, madde, tablo, kalın ... olduğu gibi konur */
        let temiz = ntTemizHtml(o.icerik);
        /* (paragrafın bir PARÇASI seçildiyse öneri satır içi konur: paragraf bölünmez) */
        if (tur === "secim" && o.satirIci) { const t_ = document.createElement("div"); t_.innerHTML = temiz; if (t_.childNodes.length === 1 && t_.firstChild.nodeType === 1 && t_.firstChild.tagName === "P") temiz = t_.firstChild.innerHTML; }
        if (tur === "ekle") { if (ntBosMu(el)) el.textContent = ""; const d = document.createElement("div"); d.innerHTML = temiz; if (!d.querySelector("p, h1, h2, h3, ul, ol, table, pre, blockquote")) { const p_ = document.createElement("p"); while (d.firstChild) p_.appendChild(d.firstChild); d.appendChild(p_); } while (d.firstChild) el.appendChild(d.firstChild); }
        else if (tur === "secim" && o.aralik) { el.focus({ preventScroll: true }); const sc = window.getSelection(); sc.removeAllRanges(); sc.addRange(o.aralik); try { document.execCommand("insertHTML", false, temiz); } catch (e) { /* eklenemedi */ } NT.sonSecim = null; }
        else el.innerHTML = temiz;
        ntGorselBagla(el, NT.acik && NT.acik.id); ntCipleriGuncelle(el);
    }
    else if (tur === "ekle") { if (ntBosMu(el)) el.textContent = ""; const d = document.createElement("div"); d.innerHTML = ntMetindenHtml(o.metin); while (d.firstChild) el.appendChild(d.firstChild); }
    else if (tur === "secim" && o.aralik) {
        const r = o.aralik, f = document.createDocumentFragment();
        o.metin.split("\n").forEach((satir, i) => { if (i) f.appendChild(document.createElement("br")); f.appendChild(document.createTextNode(satir)); });
        r.deleteContents(); r.insertNode(f);
        NT.sonSecim = null;
    } else el.innerHTML = ntMetindenHtml(o.metin);
    NT.oneri = null; NT.seciliGorsel = null;
    ntDmCiz();
    ntIcerikDegisti(true);
    ntGecmisIsle();
    ntAracDurum();
    el.focus({ preventScroll: true });
}
function ntDmCiz() {
    const kap = ntEl(".nt-dm");
    if (!kap) return;
    kap.textContent = "";
    const me = ntMetinEl();
    const satir = elYap("div", "nt-dm-satir");
    satir.appendChild(elYap("b", "nt-dm-ad", "Dil Modeli"));
    const kapsam = elYap("span", "kts-cip gri nt-kapsam", "");
    satir.appendChild(kapsam);
    const DM_IPUCU = { ozet: "Notu kısa maddelerle özetler", toparla: "Yazımı ve düzeni düzeltir, dağınık satırları başlıklar altında toplar; içeriği değiştirmez",
        duzelt: "Yalnız yazım ve noktalama hatalarını düzeltir; cümleleri ve düzeni değiştirmez", madde: "Kararlar, Yapılacaklar ve Açık Sorular başlıklarına ayırır",
        eylem: "Nottaki yapılacak işleri çıkarır; seçtikleriniz nota onay kutulu liste olarak eklenir",
        cevir: "Türkçe metni İngilizceye, İngilizce metni Türkçeye çevirir" };
    (NT.istekler.length ? NT.istekler : [["ozet", "Özetle"], ["toparla", "Toparla"], ["duzelt", "Yazımı Düzelt"], ["madde", "Maddelere Ayır"], ["eylem", "Eylem Maddeleri"], ["cevir", "Çevir"], ["serbest", "Kendi İsteğim"]]).filter(x => x[0] !== "serbest").forEach(x => {
        const b = gpDugme(x[1], "nt-dm-btn nt-dm-" + x[0], () => ntDm(x[0]), DM_IPUCU[x[0]]);
        b.disabled = !!NT.dm;
        satir.appendChild(b);
    });
    const giris = document.createElement("input");
    giris.type = "text"; giris.className = "nt-dm-giris"; giris.maxLength = NT.sinir.talimat; giris.placeholder = "Kendi isteğinizi yazın"; giris.title = "Dil modelinden kendi isteğiniz (ör. daha resmi yaz, tabloya dök)";
    giris.setAttribute("aria-label", "Dil modelinden kendi isteğiniz");
    giris.disabled = !!NT.dm;
    const iste = gpDugme("İste", "nt-dm-btn nt-dm-serbest", () => { if (giris.value.trim()) ntDm("serbest", giris.value); else giris.focus(); });
    iste.disabled = !!NT.dm;
    giris.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); iste.onclick(); } };
    satir.append(giris, iste);
    kap.appendChild(satir);
    if (NT.dm) {
        const s2 = elYap("div", "nt-dm-satir nt-dm-suren");
        s2.append(elYap("span", "kts-cip mavi nt-dm-is", "Dil modeli yazıyor"), gpDugme("İptal", "nt-dm-iptal", () => { NT.dm = null; ntDmCiz(); }, "Dil modelinin cevabını bekleme"));
        kap.appendChild(s2);
    }
    if (NT.dmHata) { const h = elYap("div", "gl-olcum-uyari nt-dm-hata"); h.append(elYap("b", "", "Öneri alınamadı"), elYap("span", "", NT.dmHata)); kap.appendChild(h); }
    const o = NT.oneri;
    if (o) {
        const kutu = elYap("div", "nt-oneri");
        const bas = elYap("div", "nt-oneri-bas");
        bas.append(elYap("b", "", "Dil modelinin önerisi: " + o.ad), elYap("span", "kts-cip gri", (o.secim ? "Seçili bölümden" : "Notun tamamından") + " · " + ftBinlik(o.kaynak_uzunluk) + " karakter"));
        kutu.appendChild(bas);
        if (o.yeni_sayilar && o.yeni_sayilar.length) {
            const u = elYap("div", "nt-oneri-uyari");
            u.append(elYap("b", "", "Denetleyin"), elYap("span", "", "Şu sayılar notta yok: " + o.yeni_sayilar.join(" · ")));
            u.title = "Dil modeli sayı üretmez; bu sayıları kendisi hesaplamış ya da tahmin etmiş olabilir.";
            kutu.appendChild(u);
        }
        if (o.maddeler) {
            /* EYLEM MADDELERİ: her madde tıklanır çiptir (seçili olanlar eklenir). Notta dayanağı zayıf ya da notta olmayan
               sayı taşıyan madde sarı «Denetleyin» ile gelir ve seçili DEĞİLDİR. */
            if (!o.maddeler.length) kutu.appendChild(elYap("div", "nt-sor-yok nt-eylem-yok", "Bu notta yapılacak bir iş bulunamadı"));
            const liste = elYap("div", "nt-eylem-liste");
            liste.setAttribute("role", "group"); liste.setAttribute("aria-label", "Eylem maddeleri");
            o.maddeler.forEach(m => {
                const st = elYap("div", "nt-eylem"), b = elYap("button", "gl-cip gl-cip-tik nt-eylem-sec" + (m.secili ? " secili" : ""), m.is);
                b.type = "button"; b.setAttribute("aria-pressed", m.secili ? "true" : "false"); b.title = m.secili ? "Nota eklenecek; çıkarmak için basın" : "Nota eklenmeyecek; eklemek için basın";
                b.onclick = () => { m.secili = !m.secili; ntDmCiz(); };
                st.appendChild(b);
                if (m.kim) st.appendChild(elYap("span", "kts-cip gri nt-eylem-kim", m.kim));
                if (m.zaman) st.appendChild(elYap("span", "kts-cip gri nt-eylem-zaman", m.zaman));
                const sy = m.yeni_sayilar || [];
                if (!m.dayanak || sy.length) { const u = elYap("span", "kts-cip sari nt-eylem-uyari", "Denetleyin");
                    u.title = sy.length ? "Şu sayılar notta yok: " + sy.join(" · ") : "Bu işin sözcükleri notta geçmiyor; dil modeli kendisi eklemiş olabilir"; st.appendChild(u); }
                liste.appendChild(st);
            });
            if (o.maddeler.length) kutu.appendChild(liste);
        } else if (o.icerik) {                         /* biçimli öneri: nota gireceği gibi gösterilir */
            const on_ = elYap("div", "nt-oneri-metin nt-oneri-bicimli nt-icerik");
            on_.innerHTML = ntTemizHtml(o.icerik);
            ntGorselBagla(on_, NT.acik && NT.acik.id);
            kutu.appendChild(on_);
        } else kutu.appendChild(elYap("div", "nt-oneri-metin", o.metin));
        const dg = elYap("div", "nt-oneri-dugme");
        const ekle = gpDugme(o.maddeler ? "Seçilenleri Nota Ekle" : "Notun Sonuna Ekle", "nt-oneri-ekle", () => ntUygula("ekle"), o.maddeler ? "Seçili maddeler notun sonuna onay kutulu liste olarak eklenir" : "");
        if (o.maddeler) { const adet = o.maddeler.filter(m => m.secili).length; ekle.disabled = !adet; if (o.maddeler.length) dg.appendChild(elYap("span", "kts-cip gri nt-eylem-sayi", ftBinlik(adet) + " / " + ftBinlik(o.maddeler.length) + " seçili")); }
        if (!o.maddeler || o.maddeler.length) dg.appendChild(ekle);
        if (o.maddeler) { /* (eylem maddeleri notun yerine konmaz; yalnız eklenir) */ }
        else if (o.secim) {
            const gecerli = !!(me && o.aralik && !o.aralik.collapsed && me.contains(o.aralik.commonAncestorContainer) && o.aralik.toString() === (o.kaynakHam !== undefined ? o.kaynakHam : o.kaynakMetin));       /* (kaynakHam: seçimin satır sonsuz hali; seçim değişti mi diye onunla karşılaştırılır) */
            const b = gpDugme("Seçili Bölümün Yerine Koy", "nt-oneri-yerine", () => ntUygula("secim"), gecerli ? "Seçtiğiniz bölüm silinir, yerine öneri yazılır" : "Seçtiğiniz bölüm bu arada değişti; öneri yerine konamaz");
            b.disabled = !gecerli;
            dg.appendChild(b);
        } else dg.appendChild(gpDugme("Notun Yerine Koy", "nt-oneri-yerine", () => ntUygula("hepsi"), o.icerik ? "Notun içeriği önerinin biçimli haliyle değiştirilir (başlık, madde, tablo ve görseller yerinde kalır); «Geri al» (Ctrl+Z) ile dönülür" : "Notun bütün içeriği (biçim, tablo ve görseller dahil) silinir, yerine öneri yazılır; «Geri al» (Ctrl+Z) ile dönülür"));
        dg.appendChild(gpDugme("Vazgeç", "nt-oneri-vazgec", () => { NT.oneri = null; ntDmCiz(); }));
        kutu.appendChild(dg);
        kap.appendChild(kutu);
    }
    ntKapsamYaz();
}
/* ---- NOTLARIMA SOR ----
   Soru BÜTÜN notlarda aranır (sunucu: notlar.sor). İlgili bölümleri kod seçer; dil modeli yalnız o bölümlerden cevap yazar ve
   dayandığı bölümün numarasını verir ([1], [2]). Cevaptaki numaraya ya da alttaki kaynağa basınca o not açılır ve bölüm
   gösterilir. Cevap hiçbir nota yazılmaz. */
function ntSor() {
    const soru = NT.soru.trim();
    if (NT.sor) return;
    if (soru.length < 3) { const g = ntEl(".nt-sor-giris"); if (g) g.focus(); return; }
    const no = ++NT.sorNo;
    NT.sor = { no: no, soru: soru }; NT.yanit = null; NT.sorHata = "";
    ntSorCiz();
    ntIstek("sor", { soru: soru }).then(j => {
        if (!NT.sor || NT.sor.no !== no) return;          /* iptal edildi: sonuç kullanılmaz */
        NT.sor = null;
        if (j.tamam && j.yanit) NT.yanit = j.yanit;
        else NT.sorHata = j.hata || "Dil modeli cevap veremedi.";
        ntSorCiz();
        ntListeCiz();
    });
}
/* Kaynak bölümü notun içinde bulur ve gösterir: bölümün ilk satırının başı metin düğümlerinde aranır; bulunursa oraya
   kaydırılır ve (tarayıcı destekliyorsa) kısa süre işaretlenir. Notun içeriğine DOKUNULMAZ. */
function ntKaynakGoster(parca) {
    const el = ntMetinEl();
    if (!el) return false;
    const satir = String(parca || "").split("\n")[0].trim();
    let bulunan = null;
    [60, 30, 15].some(uz => {
        const ara = satir.slice(0, uz).trim();
        if (ara.length < 4) return false;
        const gez = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let d;
        while ((d = gez.nextNode())) {
            const yer = d.nodeValue.replace(/\u00a0/g, " ").indexOf(ara);
            if (yer !== -1) { bulunan = { dugum: d, bas: yer, son: Math.min(d.nodeValue.length, yer + satir.length) }; return true; }
        }
        return false;
    });
    if (!bulunan) return false;
    const r = document.createRange();
    r.setStart(bulunan.dugum, bulunan.bas); r.setEnd(bulunan.dugum, bulunan.son);
    const ust = bulunan.dugum.parentElement;
    if (ust && ust.scrollIntoView) ust.scrollIntoView({ block: "center" });
    try {
        if (window.CSS && CSS.highlights && window.Highlight) {
            CSS.highlights.set("nt-kaynak", new Highlight(r));
            clearTimeout(NT.kaynakZaman);
            NT.kaynakZaman = setTimeout(() => { try { CSS.highlights.delete("nt-kaynak"); } catch (e) { /* yok */ } }, 4000);
        }
    } catch (e) { /* (işaretleme desteklenmiyorsa yalnız kaydırılır) */ }
    return true;
}
/* ---- YAPILACAKLAR: bütün notlardaki işaretlenmemiş yapılacaklar tek listede (sunucu: notlar.yapilacaklar; dil modeli yok).
   Listedeki işe basınca o not açılır ve iş notta işaretlenir (görünür hale gelir); kutusu notun içinde işaretlenir. Liste
   açıkken not listesi gizlenir; «Notlara Dön» geri getirir. Açık not kaydedildikçe liste yeniden okunur. ---- */
function ntIslerOku() {
    const no = NT.islerNo = (NT.islerNo || 0) + 1;
    return ntBirak().then(() => ntIstek("yapilacaklar")).then(j => {
        if (no !== NT.islerNo) return;
        if (j.tamam && j.isler) { NT.isler = j.isler; NT.islerHata = ""; } else { NT.isler = null; NT.islerHata = j.hata || "Yapılacaklar okunamadı."; }
        if (NT.isAcik) ntListeCiz();
    });
}
function ntIslerAcKapat() {
    NT.isAcik = !NT.isAcik; NT.copAcik = false;
    if (NT.isAcik) { NT.isler = null; NT.islerHata = ""; ntListeCiz(); ntIslerOku(); } else ntListeCiz();
}
function ntKaynakAc(k) {
    NT.copAcik = false;
    if (NT.acik && NT.acik.id === k.id) { ntKaynakGoster(k.parca); return Promise.resolve(); }
    return ntAc(k.id).then(() => { ntKaynakGoster(k.parca); });
}
function ntSorCiz() {
    const kap = ntEl(".nt-sor-kutu"), giris = ntEl(".nt-sor-giris"), dugme = ntEl(".nt-sor-btn");
    if (giris) giris.disabled = !!NT.sor;
    if (dugme) dugme.disabled = !!NT.sor || !NT.yuklendi;
    if (!kap) return;
    kap.textContent = "";
    const y = NT.yanit;
    kap.hidden = !NT.sor && !NT.sorHata && !y;
    if (kap.hidden) return;
    const bas = elYap("div", "nt-sor-bas");
    bas.append(elYap("b", "nt-sor-ad", "Notlarıma Sor"), elYap("span", "nt-sor-soru", (NT.sor ? NT.sor.soru : y ? y.soru : NT.soru.trim())));
    if (NT.sor) bas.append(elYap("span", "kts-cip mavi nt-sor-is", "Notlar taranıyor"), gpDugme("İptal", "nt-sor-iptal", () => { NT.sor = null; ntSorCiz(); }, "Cevabı bekleme"));
    else {
        if (y) bas.appendChild(elYap("span", "kts-cip gri nt-sor-sayi", (y.bulunamadi ? "" : ftBinlik(y.kaynaklar.length) + " kaynak · ") + ftBinlik(y.not_sayisi) + " not tarandı"));
        bas.appendChild(gpDugme("Kapat", "nt-sor-kapat", () => { NT.yanit = null; NT.sorHata = ""; ntSorCiz(); }, "Cevabı kapat"));
    }
    kap.appendChild(bas);
    if (NT.sorHata) { const h = elYap("div", "gl-olcum-uyari nt-sor-hata"); h.append(elYap("b", "", "Cevap alınamadı"), elYap("span", "", NT.sorHata)); kap.appendChild(h); }
    if (!y || NT.sor) return;
    if (y.bulunamadi) { kap.appendChild(elYap("div", "nt-sor-yok", y.parca_sayisi ? "Bakılan bölümlerde bu sorunun cevabı yok" : "Notlarınızda bu soruyla ilgili bir bölüm bulunamadı")); return; }
    if (y.yeni_sayilar && y.yeni_sayilar.length) {
        const u = elYap("div", "nt-oneri-uyari nt-sor-uyari");
        u.append(elYap("b", "", "Denetleyin"), elYap("span", "", "Şu sayılar bakılan bölümlerde yok: " + y.yeni_sayilar.join(" · ")));
        u.title = "Dil modeli sayı üretmez; bu sayıları kendisi hesaplamış ya da tahmin etmiş olabilir.";
        kap.appendChild(u);
    }
    /* cevap: [n] göndermeleri tıklanır (kaynağı açar) */
    const metin = elYap("div", "nt-oneri-metin nt-sor-metin"), atifli = y.kaynaklar.length && y.kaynaklar[0].atif;
    String(y.cevap || "").split(/(\[\d{1,2}\])/).forEach(p_ => {
        const m = /^\[(\d{1,2})\]$/.exec(p_), k = m && atifli ? y.kaynaklar.find(x => x.no === +m[1]) : null;
        if (!k) { if (p_) metin.appendChild(document.createTextNode(p_)); return; }
        const b = elYap("button", "nt-atif", String(k.no));
        b.type = "button"; b.title = "Kaynak: «" + k.ad + "»"; b.setAttribute("aria-label", "Kaynak " + k.no + ": " + k.ad);
        b.onclick = () => ntKaynakAc(k);
        metin.appendChild(b);
    });
    kap.appendChild(metin);
    const ks = elYap("div", "nt-kaynak-satir");
    ks.setAttribute("role", "group"); ks.setAttribute("aria-label", atifli ? "Cevabın kaynakları" : "Bakılan bölümler");
    ks.appendChild(elYap("b", "nt-kaynak-ad", atifli ? "Kaynak" : "Bakılan Bölümler"));
    y.kaynaklar.forEach(k => {
        const b = elYap("button", "gl-cip gl-cip-tik nt-kaynak" + (NT.acik && NT.acik.id === k.id ? " secili" : ""), k.no + " · " + k.ad);
        b.type = "button"; b.title = k.parca.length > 400 ? k.parca.slice(0, 400) + " …" : k.parca;
        b.onclick = () => ntKaynakAc(k).then(ntSorCiz);
        ks.appendChild(b);
    });
    kap.appendChild(ks);
}
/* ---- sayfa ---- */
/* ALT SATIR (Word'deki durum çubuğu): solda sayfa ve kelime sayısı, sağda yakınlaştırma. Düzenleyicide de salt okunur görünümde de aynıdır. */
function ntAltKur(metin, duzenle) {
    const alt = elYap("div", "nt-alt"), zoomKap = elYap("div", "nt-zoom"), kaydir = document.createElement("input"), yuz = elYap("button", "nt-zoom-yuz nt-zoom-yuz-alt", "%100");
    zoomKap.setAttribute("role", "group"); zoomKap.setAttribute("aria-label", "Yakınlaştırma");
    kaydir.type = "range"; kaydir.className = "nt-zoom-kaydir"; kaydir.min = String(NT_ZOOM.az * 100); kaydir.max = String(NT_ZOOM.cok * 100); kaydir.step = "10"; kaydir.setAttribute("aria-label", "Yakınlaştırma (yüzde)");
    kaydir.oninput = () => ntZoomKoy(Number(kaydir.value) / 100);
    yuz.type = "button"; yuz.title = "Yakınlaştırmayı %100 yap"; yuz.onclick = () => ntZoomKoy(1);
    const sig = ntAracDugme("zoomsig", "sigdir", "Sayfa genişliği: kâğıdı alanın genişliğine sığdır", 1, ntZoomSigdir);
    sig.hidden = true;
    zoomKap.append(ntAracDugme("zoomaz", "−", "Uzaklaştır", 0, () => ntZoomKoy((NT.zoom || 1) - NT_ZOOM.adim)), kaydir, ntAracDugme("zoomart", "+", "Yakınlaştır", 0, () => ntZoomKoy((NT.zoom || 1) + NT_ZOOM.adim)), yuz, sig);
    alt.append(elYap("span", "nt-sayfa-say", ""), elYap("span", "nt-sayac", ""), elYap("span", "nt-alt-bosluk", ""));
    if (duzenle) {
        /* DÜZEN (Mod ve sayfa ayarları): alt satırdaki düğmeden YUKARI açılır; GERİ AL / YİNELE yakınlaştırmanın yanında */
        const dz = elYap("div", "nt-sp nt-sp-duzen"), gecmis = elYap("div", "nt-gecmis");
        dz.id = "nt-sp-duzen"; dz.dataset.sekme = "duzen"; dz.setAttribute("role", "group"); dz.setAttribute("aria-label", "Düzen"); dz.hidden = true;
        gecmis.setAttribute("role", "group"); gecmis.setAttribute("aria-label", "Geri al ve yinele");
        gecmis.append(ntAracDugme("geri", "geri", "Geri al (Ctrl+Z)", 1), ntAracDugme("ileri", "ileri", "Yinele (Ctrl+Y)", 1));
        alt.append(dz, ntPanelDugme("duzen"), gecmis);
    }
    alt.appendChild(zoomKap);
    metin.addEventListener("scroll", ntSayfaSayYaz, { passive: true });
    metin.addEventListener("dblclick", ntSayfaBilgiTikla);
    metin.addEventListener("load", e => { if (e.target && e.target.tagName === "IMG") ntSayfalaBekle(); }, true);      /* (görsel yüklenince sayfalar yeniden kurulur) */
    metin.addEventListener("wheel", e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); ntZoomKoy((NT.zoom || 1) + (e.deltaY < 0 ? NT_ZOOM.adim : -NT_ZOOM.adim)); }, { passive: false });
    return alt;
}
/* ORTAK NOT (başkasının notu): SALT OKUNUR görünüm. Yazı düzenlenemez; «Kopyasını Al» notu kendi notlarıma kopyalar
   (kopya düzenlenir). Görseller ve gömülü tahtalar sahibinin ortak kayıtlarından okunur; sayfa çipleri tek tıkla açılır. */
function ntOkuCiz(sag, oa) {
    const bas = elYap("div", "nt-bas nt-oku-bas");
    bas.append(elYap("b", "nt-oku-ad", oa.ad), elYap("span", "kts-cip mavi nt-oku-sahip", "Sahibi: " + (oa.sahip_ad || oa.sahip)), elYap("span", "kts-cip gri nt-oku-salt", "Salt okunur"), elYap("span", "nt-oge-tarih nt-oku-tarih", gpTarih(oa.zaman)),
        yrmDugme("not"), gpDugme("Kopyasını Al", "nt-oku-kopya gp-ana-btn", () => ntKopyaAl(oa), "Notun kopyasını kendi notlarınıza alın; kopyayı düzenleyebilirsiniz (sahibinin notu değişmez)"),
        gpDugme("Kapat", "nt-oku-kapat", () => { NT.ortakAcik = null; ntCiz(); }, "Ortak notu kapat"));
    const metin = document.createElement("div"), dz = oa.duzen || {};
    metin.className = "nt-metin nt-icerik nt-oku"; metin.contentEditable = "false"; metin.tabIndex = 0;
    metin.setAttribute("role", "document"); metin.setAttribute("aria-label", "Ortak notun metni (salt okunur)");
    metin.dataset.en = dz.en || "tam";
    if (dz.yon === "yatay") metin.dataset.yon = "yatay";
    if (dz.kenar) metin.dataset.kenar = dz.kenar;
    if (dz.kagit) metin.dataset.kagit = dz.kagit;
    metin.innerHTML = ntTemizHtml(oa.icerik !== undefined && oa.icerik !== null ? oa.icerik : ntMetindenHtml(oa.metin || ""));
    ntGorselBagla(metin, oa.id, oa.sahip);
    ntCipleriGuncelle(metin);
    ntFormulCiz(metin, false);
    metin.addEventListener("click", e => { const a_ = e.target && e.target.closest ? e.target.closest("a") : null; if (!a_) return; e.preventDefault(); const h_ = a_.getAttribute("href") || ""; if (NT_BAG.test(h_)) ntBagAc(h_); });
    sag.append(bas, metin, ntAltKur(metin));
    ntYorumKatKur(sag, metin);
}
/* BOŞ DURUM (not / tahta seçili değilken): ne yapılacağını söyler; altında SON DEĞİŞEN beş kayıt tek tıkla açılır. */
function gpBosDurum(mesaj, sonAd, liste, ac) {
    const kap = elYap("div", "nt-bos-kap");
    kap.appendChild(elYap("div", "nt-bos", mesaj));
    const son = (liste || []).slice().sort((x, y) => (y.zaman || 0) - (x.zaman || 0)).slice(0, 5);
    if (son.length) { const st = elYap("div", "nt-bos-son"); st.setAttribute("role", "group"); st.setAttribute("aria-label", sonAd);
        st.appendChild(elYap("span", "nt-bos-son-ad", sonAd));
        son.forEach(x => { const c = elYap("button", "gl-cip gl-cip-tik nt-bos-ac", x.ad); c.type = "button"; c.dataset.id = x.id; c.title = "«" + x.ad + "»: " + gpTarih(x.zaman); c.onclick = () => ac(x); st.appendChild(c); });
        kap.appendChild(st); }
    return kap;
}
function ntCiz() {
    const kok = document.getElementById("not-kok");
    if (!kok) return;
    NT.egik = null;
    /* (aynı not açıkken sayfa yeniden çizilirse düzenleyicideki, belki henüz kaydedilmemiş içerik korunur) */
    const eskiEl = ntMetinEl();
    if (eskiEl && NT.acik && eskiEl.ntAcik === NT.acik) NT.acik.taslak = eskiEl.innerHTML;
    kok.textContent = "";
    const ust = elYap("div", "gp-ust");
    ust.append(elYap("h2", "gp-baslik", "Notlar"), elYap("span", "gp-alt-baslik", "Notlarınız ortak alanda görünür; yazdıkça kendiliğinden kaydedilir."));
    /* NOTLARIMA SOR: soru kutusu başlık satırının sağında; cevap başlığın altında, bütün genişlikte açılır */
    const sorKap = elYap("div", "nt-sor"), sorGiris = document.createElement("input");
    sorGiris.type = "text"; sorGiris.className = "nt-sor-giris"; sorGiris.maxLength = NT.sinir.soru || 400; sorGiris.placeholder = "Notlarınıza sorun"; sorGiris.value = NT.soru;
    sorGiris.setAttribute("aria-label", "Bütün notlarınıza sorulacak soru");
    sorGiris.oninput = () => { NT.soru = sorGiris.value; };
    sorGiris.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); ntSor(); } };
    sorKap.append(sorGiris, gpDugme("Notlarıma Sor", "nt-sor-btn", ntSor, "Soru bütün notlarınızda aranır; cevap, bulunan bölümlere dayanılarak yazılır ve kaynağı gösterilir"));
    ust.appendChild(sorKap);
    kok.appendChild(ust);
    const sorKutu = elYap("div", "gp-kutu nt-sor-kutu");
    sorKutu.hidden = true;
    kok.appendChild(sorKutu);
    /* (LİSTEYİ GİZLE: açık notun başlığındaki düğme sol listeyi kapatır, yazı bütün genişliği alır; tercih tarayıcıda saklanır.
       Yalnız kendi notu açıkken uygulanır: not kapanınca liste kendiliğinden geri gelir.) */
    if (NT.genis === undefined) { try { NT.genis = localStorage.getItem("amp_not_genis") === "1"; } catch (e) { NT.genis = false; } }
    const govde = elYap("div", "nt-govde" + (NT.genis && NT.acik && !NT.ortakAcik ? " tt-genis" : ""));
    /* SOL: liste */
    const sol = elYap("div", "gp-kutu nt-sol");
    const solUst = elYap("div", "nt-sol-ust");
    /* sablon: boş not yerine bir şablonla açılır: sunucudaki hazır şablonlar (notlar.SABLONLAR), kendi «Şablon» işaretli
       notlarım ve ortak alandaki şablonlar (seçen KENDİ kopyasını alır) */
    const yeni = gpDugme("Yeni Not", "nt-yeni gp-ana-btn", () => { yeni.disabled = true; ntYeniNot(""); }, "Boş bir not aç");
    yeni.disabled = !NT.yuklendi;
    const sablonSatir = elYap("div", "nt-sablon-satir");
    const sablonDoldur = () => {
        sablonSatir.textContent = "";
        NT.sablonlar.forEach(x => { const b = elYap("button", "gl-cip gl-cip-tik nt-sablon-sec", x[1]); b.type = "button"; b.dataset.sablon = x[0]; b.title = "«" + x[1] + "» şablonuyla yeni not aç"; b.onclick = () => ntYeniNot(x[0]); sablonSatir.appendChild(b); });
        NT.notlar.filter(n => n.sablon).map(n => ({ id: n.id, ad: n.ad, sahip: "", kimden: "" })).concat((NT.ortak || []).filter(n => n.sablon).map(n => ({ id: n.id, ad: n.ad, sahip: n.sahip, kimden: n.sahip_ad })))
            .forEach(x => { const b = elYap("button", "gl-cip gl-cip-tik nt-sablon-sec nt-sablon-not", x.ad); b.type = "button"; b.dataset.id = x.id; b.title = "«" + x.ad + "» şablonunun kopyasıyla yeni not aç" + (x.kimden ? " (hazırlayan: " + x.kimden + ")" : "");
                b.onclick = () => ntYeniNot({ kopya: { sahip: x.sahip, id: x.id } }); sablonSatir.appendChild(b); });
    };
    const sablonDugme = gpDugme("Şablon", "nt-sablon-dugme", () => { NT.sablonAcik = !NT.sablonAcik; sablonSatir.hidden = !NT.sablonAcik; sablonDugme.setAttribute("aria-expanded", NT.sablonAcik ? "true" : "false");
        if (NT.sablonAcik && NT.ortak == null) ntOrtakYukle().then(() => { if (sablonSatir.isConnected) sablonDoldur(); }); }, "Hazır bir şablonla not aç");
    sablonDugme.setAttribute("aria-expanded", NT.sablonAcik ? "true" : "false"); sablonDugme.disabled = !NT.yuklendi;
    sablonSatir.hidden = !NT.sablonAcik; sablonSatir.setAttribute("role", "group"); sablonSatir.setAttribute("aria-label", "Not şablonları");
    sablonDoldur();
    const klasorDugme = gpDugme("Klasör", "nt-klasor-ekle", () => { NT.kapsam = "benim"; NT.copAcik = false; NT.isAcik = false; NT.klasorForm = NT.klasorForm && NT.klasorForm.tur === "yeni" ? null : { tur: "yeni", deger: "" }; if (NT.ortakAcik) { NT.ortakAcik = null; ntCiz(); } else ntListeCiz(); }, "Yeni klasör aç (notlarınızı gruplamak için)");
    klasorDugme.disabled = !NT.yuklendi;
    /* KAPSAM: kendi notlarım / ortak alandaki notlar */
    const kapsamSatir = elYap("div", "nt-kapsam-satir");
    kapsamSatir.setAttribute("role", "group"); kapsamSatir.setAttribute("aria-label", "Gösterilen notlar");
    [["benim", "Notlarım", "Kendi notlarınız (klasörleriyle)"], ["ortak", "Ortak Notlar", "Başkalarının ortak alandaki notları (salt okunur; kopyasını alabilirsiniz)"]].forEach(x => { const c = elYap("button", "gl-cip gl-cip-tik nt-kapsam-sec", x[1]); c.type = "button"; c.dataset.kapsam = x[0]; c.title = x[2]; c.onclick = () => ntKapsamSec(x[0]); kapsamSatir.appendChild(c); });
    solUst.append(yeni, sablonDugme, klasorDugme, elYap("span", "kts-cip gri nt-sayi", ""));
    const ara = document.createElement("input");
    ara.type = "search"; ara.className = "nt-ara"; ara.placeholder = "Notlarda ara"; ara.value = NT.ara;
    ara.setAttribute("aria-label", "Notların adında, etiketlerinde ve metninin tamamında ara");
    ara.oninput = () => { NT.ara = ara.value; ntAraIste(); ntListeCiz(); };
    const cop = gpDugme("", "nt-cop-dugme", () => { NT.copAcik = !NT.copAcik; NT.isAcik = false; NT.kaliciOnay = null; ntListeCiz(); });
    cop.hidden = true;
    const isDugme = gpDugme("", "nt-is-dugme", ntIslerAcKapat);
    isDugme.hidden = true;
    const etiketSuz = elYap("div", "nt-etiket-suz");
    etiketSuz.setAttribute("role", "group"); etiketSuz.setAttribute("aria-label", "Etikete göre süz"); etiketSuz.hidden = true;
    sol.append(solUst, sablonSatir, kapsamSatir, ara, etiketSuz, elYap("div", "nt-liste"), isDugme, cop);        /* (önce kapsam: kimin notları; sonra o kapsamda arama) */
    /* SAĞ: açık not */
    const sag = elYap("div", "gp-kutu nt-sag");
    const oa = NT.ortakAcik || null, a = oa ? null : NT.acik;
    /* SİLİNDİ ŞERİDİ: az önce silinen not tek tıkla geri getirilir (yanlışlıkla silmeye karşı) */
    if (NT.sonSilinen && NT.silinenler.some(x => x.id === NT.sonSilinen.id)) {
        const sr = elYap("div", "nt-silindi-serit");
        const sid = NT.sonSilinen.id;
        sr.append(elYap("span", "kts-cip mavi nt-silindi-cip", "«" + NT.sonSilinen.ad + "» silinenlere taşındı"), gpDugme("Geri Getir", "nt-silindi-geri", () => ntGeriGetir(sid), "Silinen notu geri getir"),
                  gpDugme("Kapat", "nt-silindi-kapat", () => { NT.sonSilinen = null; ntCiz(); }));
        sag.appendChild(sr);
    }
    if (oa) ntOkuCiz(sag, oa);
    else if (!a) sag.appendChild(gpBosDurum(!NT.yuklendi ? "Notlar yükleniyor" : NT.notlar.length ? "Soldan bir not seçin" : "Henüz not yok; «Yeni Not» ile başlayın", "Son değişen notlar", NT.yuklendi ? NT.notlar : [], n => ntAc(n.id)));
    else {
        const bas = elYap("div", "nt-bas");
        const ad = document.createElement("input");
        ad.type = "text"; ad.className = "gp-ad-giris nt-ad"; ad.value = a.ad; ad.maxLength = NT.sinir.ad; ad.setAttribute("aria-label", "Notun adı");
        ad.oninput = () => { ntDegisti(); const yb = ntEl(".nt-yol-bu"); if (yb) yb.textContent = ad.value || a.ad; };
        ad.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); const m = ntMetinEl(); if (m) m.focus(); } };
        /* Ctrl+S: notu şimdi kaydet (tarayıcının «sayfayı kaydet» penceresi açılmaz) */
        sag.addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && (e.key === "s" || e.key === "S")) { e.preventDefault(); ntKaydet(true); } });
        ad.onblur = () => { if (!ad.value.trim()) ad.value = a.ad; };
        const listeDg = elYap("button", "tt-dg tt-liste-btn nt-liste-btn" + (NT.genis ? "" : " secili")); listeDg.type = "button"; listeDg.title = "Not listesini göster / gizle"; listeDg.setAttribute("aria-label", "Not listesi"); listeDg.setAttribute("aria-pressed", NT.genis ? "false" : "true"); listeDg.appendChild(ttIkon("liste"));
        listeDg.onclick = () => { NT.genis = !NT.genis; try { localStorage.setItem("amp_not_genis", NT.genis ? "1" : "0"); } catch (e) { /* saklanamadı */ }
            govde.classList.toggle("tt-genis", NT.genis); listeDg.classList.toggle("secili", !NT.genis); listeDg.setAttribute("aria-pressed", NT.genis ? "false" : "true"); ntZoomUygula(); ntSayfalaBekle(); if (typeof yrmYerlestir === "function") yrmYerlestir("not"); };
        bas.append(listeDg, ad, elYap("span", "kts-cip nt-durum", ""), gpDugme("Kaydet", "nt-kaydet", () => ntKaydet(true), "Notu şimdi kaydet (Ctrl+S). Yazdıklarınız ayrıca kendiliğinden de kaydedilir"));
        const yeniden = gpDugme("Yeniden Dene", "nt-yeniden", () => ntKaydet(true), "Kaydı yeniden dene");
        yeniden.hidden = true;
        bas.appendChild(yeniden);
        /* «Sil» iki adımlıdır (native confirm() yok). */
        /* SÜRÜMLER: notun sunucuda saklanan önceki halleri */
        const sur = gpDugme("Sürümler", "nt-surum-dugme", () => { NT.surumAcik = !NT.surumAcik; if (!NT.surumAcik) NT.surum = null; ntSurumCiz(); ntSurumDugmeYaz(); });
        /* BAŞLIKTAKİ İŞLEMLER amaca göre gruplu (aralarında ince ayraç): kayıt | ekip ve gezinme (Yorumlar, İçindekiler) |
           notun kendisi (Sürümler, Dışa Aktar) | Sil. Notun DURUMU (Sabit, Yalnız Ben, Şablon) alt satırdaki çiplerdedir. Tahta başlığı da aynı sıradadır. */
        bas.append(yrmDugme("not"), gpDugme("İçindekiler", "nt-ic-dugme", () => { NT.icAcik = !NT.icAcik; ntIcCiz(); }, "Notun başlıklarını listele; başlığa basınca oraya gidilir"),
            sur,
            gpDugme("Dışa Aktar", "nt-disari-dugme", () => { NT.disariAcik = !NT.disariAcik; ntDisariCiz(); }, "Notu Word belgesi olarak indir ya da PDF için yazdır"));
        if (NT.silOnay) bas.append(elYap("b", "gp-sil-soru nt-sil-soru", "Bu not silinsin mi?"),
            gpDugme("Evet, Sil", "nt-sil-evet gp-ana-btn", () => { NT.silOnay = false; const id = a.id, ad_ = a.ad;
                /* (silmeden önce bekleyen değişiklik kaydedilir: geri getirilen not son haliyle gelsin) */
                ntBirak().then(() => { NT.acik = null; NT.kayit = "tamam"; return ntIstek("sil", { id: id }); }).then(j => { NT.hata = j.tamam ? "" : j.hata; if (j.tamam) NT.sonSilinen = { id: id, ad: ad_ };
                    if (NT.notlar.length) ntAc(NT.notlar[0].id); else ntCiz(); }); }, "«" + a.ad + "» notunu sil (silinenlerden geri getirilebilir)"),
            gpDugme("Vazgeç", "nt-sil-vazgec", () => { NT.silOnay = false; ntCiz(); }));
        else bas.appendChild(gpDugme("Sil", "nt-sil", () => { ntKaydet(); NT.silOnay = true; ntCiz(); }, "«" + a.ad + "» notunu sil"));
        /* ARAÇ ÇUBUĞU + bağlantı satırı + yükleme / hata satırı */
        const serit = elYap("div", "nt-serit"), arac = elYap("div", "nt-arac");
        arac.setAttribute("role", "toolbar");
        arac.setAttribute("aria-label", "Biçim araçları");
        serit.appendChild(arac);
        NT.serit = "";
        ntAracCiz(arac);
        const bagForm = elYap("div", "nt-bag-form"), aracBilgi = elYap("div", "nt-arac-bilgi"), renkForm = elYap("div", "nt-renk-form"), bulForm = elYap("div", "nt-bul");
        bulForm.hidden = true; bulForm.setAttribute("role", "search"); bulForm.setAttribute("aria-label", "Notta bul ve değiştir");
        const tahtaForm = elYap("div", "nt-tahta-form");
        tahtaForm.hidden = true; tahtaForm.setAttribute("role", "group"); tahtaForm.setAttribute("aria-label", "Nota eklenecek tahta");
        const sayfaForm = elYap("div", "nt-sayfa-form");
        sayfaForm.hidden = true; sayfaForm.setAttribute("role", "group"); sayfaForm.setAttribute("aria-label", "Sayfa bağlantısı");
        const yol = elYap("div", "nt-yol"), geriBag = elYap("div", "nt-geri-bag");
        yol.setAttribute("role", "navigation"); yol.setAttribute("aria-label", "Notun yeri"); geriBag.hidden = true;
        bagForm.hidden = true; aracBilgi.hidden = true; renkForm.hidden = true;
        const dosya = document.createElement("input");
        dosya.type = "file"; dosya.className = "nt-dosya"; dosya.accept = "image/png,image/jpeg,image/gif,image/webp"; dosya.multiple = true; dosya.hidden = true;
        dosya.setAttribute("aria-label", "Nota eklenecek görsel");
        dosya.onchange = () => { [...(dosya.files || [])].forEach(ntGorselYukle); dosya.value = ""; };
        /* DÜZENLEYİCİ */
        const metin = document.createElement("div");
        metin.className = "nt-metin nt-icerik"; metin.contentEditable = "true"; metin.spellcheck = false;
        metin.setAttribute("role", "textbox"); metin.setAttribute("aria-multiline", "true"); metin.setAttribute("aria-label", "Notun metni");
        metin.dataset.bos = "Notunuzu yazın";
        metin.dataset.en = (a.duzen && a.duzen.en) || "tam";
        if (a.duzen && a.duzen.yon === "yatay") metin.dataset.yon = "yatay";
        if (a.duzen && a.duzen.kenar) metin.dataset.kenar = a.duzen.kenar;
        if (a.duzen && a.duzen.kagit) metin.dataset.kagit = a.duzen.kagit;
        metin.ntAcik = a;
        const taslak = a.taslak;
        delete a.taslak;
        metin.innerHTML = taslak !== undefined ? taslak : ntTemizHtml(a.icerik !== undefined && a.icerik !== null ? a.icerik : ntMetindenHtml(a.metin || ""));
        if (ntBosMu(metin)) metin.innerHTML = "<p><br></p>";
        ntGorselBagla(metin, a.id);
        ntCipleriGuncelle(metin);
        ntFormulCiz(metin);
        ntKatYukle(metin);
        ntDuzenleyiciKur(metin);
        ntTkKur(sag, metin);
        ntBtKur(sag, metin);
        ntYorumKatKur(sag, metin, true);
        const alt = ntAltKur(metin, true);
        const surPanel = elYap("div", "nt-surum-panel");
        surPanel.hidden = true;
        const icPanel = elYap("div", "nt-ic-panel");
        icPanel.hidden = true; icPanel.setAttribute("role", "navigation"); icPanel.setAttribute("aria-label", "İçindekiler");
        const etiketSatir = elYap("div", "nt-etiket-satir");
        etiketSatir.setAttribute("role", "group"); etiketSatir.setAttribute("aria-label", "Notun etiketleri");
        const disariSatir = elYap("div", "nt-disari-satir");
        disariSatir.hidden = true; disariSatir.setAttribute("role", "group"); disariSatir.setAttribute("aria-label", "Dışa aktarma biçimi");
        /* ÜST BİLGİ: notun yeri (klasör › üst sayfa), etiketleri ve işaretleri TEK ince satırda; altında (varsa) alt sayfalar */
        const ustBilgi = elYap("div", "nt-ust-bilgi");
        ustBilgi.append(yol, etiketSatir);
        /* YÜZEN ARAÇLAR: bağlam satırı (tablo / kod / görsel / yapışkan not araçları), küçük formlar (bağlantı, renk, tahta, sayfa),
           yükleme bilgisi ve «Dışa Aktar» seçenekleri yazının ÜSTÜNE biner, yer kaplamaz: açılıp kapanınca yazı KAYMAZ. */
        const yuzen = elYap("div", "nt-yuzen"), yuzenIc = elYap("div", "nt-yuzen-ic"), ekSatir = serit.querySelector(".nt-arac-ek"), disariKap = elYap("div", "nt-yuzen nt-yuzen-sag"), icKap = elYap("div", "nt-yuzen nt-yuzen-sag");
        if (ekSatir) yuzenIc.appendChild(ekSatir);
        yuzenIc.append(bagForm, renkForm, tahtaForm, sayfaForm, aracBilgi);
        yuzen.appendChild(yuzenIc); disariKap.appendChild(disariSatir); icKap.appendChild(icPanel);
        new MutationObserver(ntYuzenYer).observe(yuzenIc, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });
        metin.addEventListener("scroll", ntYuzenYer, { passive: true });
        /* («Bul» çubuğu yazının ALTINDA açılır: yazı alanı alttan kısalır, yazının yeri değişmez) */
        sag.append(bas, ustBilgi, geriBag, disariKap, surPanel, yrmPanelYap(), serit, icKap, dosya, yuzen, metin, bulForm, alt, elYap("div", "nt-dm"));
        sag.dataset.taslak = taslak !== undefined ? "1" : "";
    }
    if (NT.hata) { const h = elYap("div", "gl-olcum-uyari yz-bildirim nt-hata"); h.setAttribute("role", "status");      /* (sağ kutunun içinde YÜZER: sayfayı kaydırmaz) */
        yzBildirim(h, NT.hata, false, () => { NT.hata = ""; h.hidden = true; }); sag.appendChild(h); }
    govde.append(sol, sag);
    kok.appendChild(govde);
    ntListeCiz();
    ntDurumYaz();
    ntDmCiz();
    ntSorCiz();
    ntDisariCiz();
    ntIcCiz();
    ntYolCiz();
    ntGeriBagCiz();
    ntSayfaFormCiz();
    ntSayfaCiz();
    ntStilKuralYaz(); ntStilKartlar(); ntStilFormCiz();
    ntZoomUygula();
    ntBulCiz();
    ntTahtaFormCiz();
    ntSurumDugmeYaz();
    ntEtiketCiz();
    ntSurumCiz();
    const yeniEl = ntMetinEl();
    if (yeniEl) {
        yeniEl.classList.toggle("bos", ntBosMu(yeniEl));
        /* yeni açılan not: kayıtlı hal ve geri alma yığını baştan; aynı notun yeniden çizimi: ikisi de korunur */
        if (sag.dataset.taslak !== "1") { NT.kayitliHtml = ntSerile(yeniEl); NT.kayitliDuzen = JSON.stringify(NT.acik.duzen || { en: "tam" }); ntGecmisSifirla(); NT.sonSecim = null; NT.imlec = null; NT.seciliGorsel = null; NT.baglanti = false; NT.aracHata = ""; NT.palet = ""; }
        else if (ntSerile(yeniEl) !== NT.kayitliHtml && NT.kayit === "tamam") ntDegisti();
        ntBagCiz(); ntPaletCiz(); ntAracBilgi(); ntAracDurum(); ntDurumYaz(); ntKapsamYaz();
    }
}



/* ============================ TASARIM TAHTASI ============================
   Kullanıcının serbest çizim tahtaları (fe_agent/tasarim.py; uç: /tasarim_islem). Tahtalar KULLANICIYA ÖZELDİR.
   Dış kütüphane YOK: çizim, el çizimi görünümü, simgeler ve bütün araçlar bu dosyadaki kodla yapılır.
   DÜZEN  : tahta bütün alanı kaplar; araçlar tahtanın ÜSTÜNDE yüzen adalardadır. Üst ortada ARAÇ ÇUBUĞU (rakam
            kısayollu), solda BİÇİM PANELİ (yalnız çizim aracı ya da seçim varken), sol üstte MENÜ, sol altta yakınlık ve
            geri al / yinele, sağ altta kısayol listesi. Sağ tık: bağlam menüsü.
   ÖĞELER : şekiller (kutu, elips, karo, üçgen, silindir, paralelkenar, altıgen, yıldız, konuşma balonu, bulut, yapışkan not), yazı, ok, çizgi, kalem.
            Biçimleri sunucudaki tasarim.dogrula ile aynıdır. Okun / çizginin ucu bir şeklin üstünde bırakılırsa o şekle
            BAĞLANIR (bas / son): şekil taşınınca ok da gelir; ucun yeri şeklin kenarında hesaplanır (ttOkUclari).
   BİÇİM  : çizgi rengi, zemin rengi, dolgu türü (düz, tarama, çapraz, nokta), kalınlık, çizgi türü, TARZ (0 düz, 1 el
            çizimi, 2 karalama), köşe, ok uçları, ok biçimi (düz, eğri, dirsek), yazı tipi / boyu / hizası, saydamlık.
            Varsayılan değer kayda YAZILMAZ; alanı olmayan eski öğe eskisi gibi çizilir (tarz yoksa düz çizgi).
   EL ÇİZİMİ: çizgiler iki geçişte, hafif titretilerek çizilir (ttElCizgi, ttElCokgen, ttElEgri). Titreme öğenin
            TOHUMUNDAN üretilir (ttRasgele): aynı öğe her çizimde ve dışa aktarımda aynı görünür.
   SEÇİM  : taşı, 8 tutamakla boyutla, döndür; çoklu seçimde birlikte ölçekle / döndür. Grup (birlikte seçilir), kilit
            (taşınmaz, silinmez), hizala / dağıt, çevir, katman sırası, çoğalt (Alt ile sürükleyince de), bağlantı.
            Taşırken HİZALAMA KILAVUZLARI öteki öğelerin kenar ve ortalarına yapışır; ızgara açıksa ızgaraya yapışır.
   KAYIT  : her değişiklik kendiliğinden kaydedilir (son değişiklikten 1,2 saniye sonra; çıkarken hemen). «Kaydet»
            düğmesi ve Ctrl+S beklemeden kaydeder. Durum çipi son kaydın saatini yazar. Izgara, zemin ve son kullanılan
            biçim tarayıcıda saklanır (kişisel tercih; tahtanın kaydına girmez).
   DİL MODELİ: kullanıcı akışı yazıyla anlatır; dil modeli kutuları ve okları verir, YERLEŞİMİ SUNUCUDAKİ KOD hesaplar.
            Sonuç ÖNERİDİR: tahtada soluk ve kesik çizgili görünür; «Tahtaya Ekle» denince çizilir. */
const TT_BICIM = { renk: "siyah", kalin: 2, zemin: "", dolgu_tur: "", cizgi: "", tarz: 1, kose: "", opak: 100, yt: "el", boy: 18, hiza: "", uc_bas: "yok", uc_son: "acik", egri: "" };
const TT_AYAR = { yapis: false, kilavuz: true, genis: false, aracKilit: false, sonDesen: "nokta", panelKapali: false, harita: false };
const TT = { tahtalar: [], acik: null, yuklendi: false, hata: "", arac: "sec", secili: [], gecmis: [], ileri: [], klasorler: [], kapsam: "benim", ortak: null, ortakAcik: null, klasorForm: null, klasorSil: null, klasorAcik: null, tasiAcik: false, kucuk: {}, kucukSira: null, bul: { acik: false, aranan: "", esler: [], no: 0 }, bagListe: "",
             kayit: "tamam", kayitHata: "", zamanlayici: null, suruyor: null, sonra: false, oneri: null, dm: null, dmHata: "", dmNo: 0, silOnay: false,
             is: null, yazi: null, pano: null, panoTahta: "", cizimBekliyor: false, menu: null, kilavuz: [], bosluk: false, panelAni: "", sonTik: null,
             resim: {}, ozelAcik: "", ozelRenkler: [], silinenler: [], copAcik: false, kaliciOnay: null, surumAcik: false, surum: null, sablonlar: [], sablonAcik: false,
             bicim: Object.assign({}, TT_BICIM), ayar: Object.assign({}, TT_AYAR),
             sinir: { ad: 80, oge: 1500, nokta: 2000, talimat: 2000, tahta: 200, metin: { kutu: 500, elips: 500, karo: 500, ucgen: 500, silindir: 500, paralel: 500, altigen: 500, yildiz: 500, balon: 500, bulut: 500, not: 1000, yazi: 2000, ok: 200, cizgi: 200 },
                      renkler: ["siyah", "gri", "kirmizi", "mavi", "yesil", "sari", "turuncu", "mor", "pembe", "kahve", "turkuaz", "beyaz"], kalinliklar: [1, 2, 4], yazi_boylari: [12, 14, 18, 24, 32, 48],
                      sekiller: ["kutu", "elips", "karo", "ucgen", "silindir", "paralel", "altigen", "yildiz", "balon", "bulut", "not"], uclar: ["yok", "ok", "acik", "nokta", "cubuk", "karo"], gorsel: 40, gorsel_boyut: 3145728 } };
const TT_SEKIL = ["kutu", "elips", "karo", "ucgen", "silindir", "paralel", "altigen", "yildiz", "balon", "bulut", "not"], TT_CIZGI = ["ok", "cizgi"], TT_NS = "http://www.w3.org/2000/svg", TT_YAZI_BOY = 16, TT_IZGARA = 20;
const ttSekilMi = o => TT_SEKIL.indexOf(o.tur) !== -1, ttCizgiMi = o => TT_CIZGI.indexOf(o.tur) !== -1, ttKutuluMu = o => ttSekilMi(o) || o.tur === "resim" || o.tur === "cerceve";
const TT_HEX = /^#[0-9a-f]{6}$/, TT_RESIM_TUR = /^image\/(png|jpeg|gif|webp)$/, TT_RESIM_VERI = /^data:image\/(png|jpeg|gif|webp);base64,/;
/* ARAÇLAR: [kimlik, ad, rakam kısayolu, harf kısayolu, ipucu] */
const TT_ARACLAR = [["el", "El", "", "H", "Tahtayı sürükleyerek kaydır (Boşluk tuşu basılıyken de)"], ["sec", "Seç", "1", "V", "Seç, taşı, boyutla, döndür; boş yerde sürükleyince alan seçilir"],
    ["kutu", "Dikdörtgen", "2", "R", "Sürükleyerek dikdörtgen çiz"], ["karo", "Karar", "3", "D", "Sürükleyerek eşkenar dörtgen (karar kutusu) çiz"], ["elips", "Elips", "4", "O", "Sürükleyerek elips çiz"],
    ["ok", "Ok", "5", "A", "Sürükleyerek ok çiz; ucu bir şeklin üstünde bırakılırsa o şekle bağlanır"], ["cizgi", "Çizgi", "6", "L", "Sürükleyerek çizgi çiz"], ["kalem", "Kalem", "7", "P", "Serbest çiz"],
    ["yazi", "Yazı", "8", "T", "Tıkladığınız yere yazı yaz"], ["not", "Yapışkan Not", "9", "N", "Sürükleyerek yapışkan not çiz"], ["silgi", "Silgi", "0", "E", "Üstünden geçtiğiniz öğeleri sil"]];
const TT_EK_SEKIL = [["ucgen", "Üçgen"], ["silindir", "Silindir (veri kaynağı)"], ["paralel", "Paralelkenar (girdi / çıktı)"], ["altigen", "Altıgen (hazırlık)"], ["yildiz", "Yıldız (önemli)"], ["balon", "Konuşma Balonu (açıklama)"], ["bulut", "Bulut (dış sistem)"]];
const TT_RENK_AD = { siyah: "Siyah", gri: "Gri", kirmizi: "Kırmızı", mavi: "Mavi", yesil: "Yeşil", sari: "Sarı", turuncu: "Turuncu", mor: "Mor", pembe: "Pembe", kahve: "Kahverengi", turkuaz: "Turkuaz", beyaz: "Beyaz" };
const TT_RENK_TOKEN = { siyah: "--metin", gri: "--metin-tamam", kirmizi: "--kirmizi", mavi: "--mavi", yesil: "--yesil", sari: "--tt-sari", turuncu: "--tt-turuncu", mor: "--tt-mor", pembe: "--tt-pembe", kahve: "--tt-kahve",
                        turkuaz: "--tt-turkuaz", beyaz: "--yuzey" };
const TT_ZEMINLER = [["", "Beyaz"], ["krem", "Krem"], ["gri", "Gri"], ["mavi", "Mavi"]];
const TT_DESENLER = [["", "Düz"], ["nokta", "Noktalı"], ["cizgi", "Çizgili"], ["kare", "Kareli"], ["milim", "Milimetrik"], ["izo", "İzometrik"]];      /* (milim: ince + kalın kareler; izo: üç yönlü çizim ızgarası) */
const TT_EL_YAZI = "\"Segoe Print\", \"Ink Free\", \"Bradley Hand\", \"Comic Sans MS\", \"Marker Felt\", cursive", TT_KOD_YAZI = "ui-monospace, Consolas, \"Courier New\", monospace";
/* SİMGELER (20 x 20; çizgi currentColor). Dizi verilirse ikinci öğe "d": dolu çizilir. */
const TT_IKON = {
    sunum: "M3 4h14v9H3zM10 13v3M6.5 17h7M8.5 6.8v3.6l3.2-1.8z", onceki: "M12 5l-5 5 5 5", sonraki: "M8 5l5 5-5 5",
    duzasagi: "M8 3h4v3H8zM3 14h4v3H3zM13 14h4v3h-4zM10 6v4M5 14v-4h10v4",
    toparla: "M3 4h6v5H3zM11 4h6v5h-6zM3 11h6v5H3zM11 11h6v5h-6z", komsuhiza: "M10 2v16M5 4h10v4H5zM6.5 12h7v4h-7z", ayniboy: "M3 5h6v10H3zM11 5h6v10h-6zM6 2.5v1M14 2.5v1",
    duzsaga: "M3 8h3v4H3zM14 3h3v4h-3zM14 13h3v4h-3zM6 10h4M14 5h-4v10h4",
    cerceve: "M3 7h14v10H3zM3 4h7",
    menu: "M3 5.5h14M3 10h14M3 14.5h14", kilit: "M5.5 9h9v7.5h-9zM7.5 9V6.5a2.5 2.5 0 0 1 5 0V9", kilitacik: "M5.5 9h9v7.5h-9zM7.5 9V6.5a2.5 2.5 0 0 1 4.8-1",
    el: "M7 10.5V5.2a1.2 1.2 0 0 1 2.4 0V9.5M9.4 9.5V4.2a1.2 1.2 0 0 1 2.4 0v5.3M11.8 9.5V5.2a1.2 1.2 0 0 1 2.4 0v5M14.2 9a1.2 1.2 0 0 1 2.3.4v3.3c0 2.7-2 4.8-4.8 4.8h-1c-1.6 0-2.8-.7-3.8-2.1L4.2 12a1.2 1.2 0 0 1 2-1.4l.8 1.1",
    sec: "M5 3.2l10.2 6.9-4.4 1.1 2.3 4.9-1.9.9-2.3-4.9L5.6 15z", kutu: "M5 4.5h10a1.5 1.5 0 0 1 1.5 1.5v8a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 14V6A1.5 1.5 0 0 1 5 4.5z",
    karo: "M10 3l7 7-7 7-7-7z", elips: "M10 4.5c3.9 0 7 2.5 7 5.5s-3.1 5.5-7 5.5S3 13 3 10s3.1-5.5 7-5.5z", ok: "M3.5 10h13M11.5 5l5 5-5 5", cizgi: "M4 16L16 4",
    kalem: "M4 16l1-4 9-9 3 3-9 9zM12.5 4.5l3 3", yazi: "M5 5h10M10 5v11M8 16h4", not: "M4 4h12v8l-4 4H4zM16 12h-4v4", silgi: "M8 16l-4-4 8-8 5 5-7 7zM8 16h8M7.5 8.5l5 5",
    sekiller: "M6 3.5l3 5H3zM11.5 6a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0M3.5 11.5h5v5h-5zM14 11l3 3-3 3-3-3z", ucgen: "M10 4l7 12H3z",
    silindir: "M4 6c0-1.4 2.7-2.5 6-2.5s6 1.1 6 2.5v8c0 1.4-2.7 2.5-6 2.5S4 15.4 4 14zM4 6c0 1.4 2.7 2.5 6 2.5s6-1.1 6-2.5", paralel: "M6.5 5H17l-3.5 10H3z", altigen: "M6.5 4h7l4 6-4 6h-7l-4-6z",
    yildiz: "M10 2.6l2.2 4.8 5.2.6-3.9 3.6 1.1 5.2L10 14.2l-4.6 2.6 1.1-5.2L2.6 8l5.2-.6z", balon: "M3.5 4h13v8.5H9L5.5 16v-3.5h-2z", bulut: "M6 15.5a3.4 3.4 0 0 1-.7-6.7 4.6 4.6 0 0 1 8.8-1.2 3.9 3.9 0 0 1 .4 7.9z",
    eksi: "M5 10h10", arti: "M5 10h10M10 5v10", sigdir: "M3.5 7V3.5H7M13 3.5h3.5V7M16.5 13v3.5H13M7 16.5H3.5V13", geri: "M7.5 5.5L4 9l3.5 3.5M4 9h8a4 4 0 0 1 0 8H9", ileri: "M12.5 5.5L16 9l-3.5 3.5M16 9H8a4 4 0 0 0 0 8h3",
    yardim: "M10 2.8a7.2 7.2 0 1 0 .01 0M7.7 7.8a2.4 2.4 0 1 1 3.4 2.2c-.7.4-1.1.9-1.1 1.7M10 14.4v.3", cop: "M4.5 6h11M8 6V4h4v2M6 6l.7 10.5h6.6L14 6M8.6 8.5v5M11.4 8.5v5",
    cogalt: "M7 7h9.5v9.5H7zM4 13V3.5h9", grupla: "M3.5 3.5h5v5h-5zM11.5 11.5h5v5h-5zM6 10.5V14h3.5M14 9.5V6h-3.5", coz: "M3.5 3.5h5v5h-5zM11.5 11.5h5v5h-5zM12 4l4 4M16 4l-4 4",
    yatay: "M10 3v14M7.5 6l-4 4 4 4zM12.5 6l4 4-4 4z", dikey: "M3 10h14M6 7.5l4-4 4 4zM6 12.5l4 4 4-4z",
    bag: "M8.5 11.5a3 3 0 0 0 4.2 0l2.6-2.6a3 3 0 0 0-4.2-4.2l-1 1M11.5 8.5a3 3 0 0 0-4.2 0L4.7 11.1a3 3 0 0 0 4.2 4.2l1-1",
    enone: "M4 3.5h12M10 17V7M6.5 10.5L10 7l3.5 3.5", one: "M10 16V5M6.5 8.5L10 5l3.5 3.5", arkaya: "M10 4v11M6.5 11.5L10 15l3.5-3.5", enarkaya: "M4 16.5h12M10 3v10M6.5 9.5L10 13l3.5-3.5",
    hsol: "M3.5 3v14M6 5.5h9V9H6zM6 11h5.5v3.5H6z", hyorta: "M10 3v14M5 5.5h10V9H5zM7 11h6v3.5H7z", hsag: "M16.5 3v14M5 5.5h9V9H5zM8.5 11H14v3.5H8.5z",
    hust: "M3 3.5h14M5.5 6H9v9H5.5zM11 6h3.5v5.5H11z", hdorta: "M3 10h14M5.5 5H9v10H5.5zM11 7h3.5v6H11z", halt: "M3 16.5h14M5.5 5H9v9H5.5zM11 8.5h3.5V14H11z",
    dyatay: "M3.5 3v14M16.5 3v14M8 6h4v8H8z", ddikey: "M3 3.5h14M3 16.5h14M6 8h8v4H6z", izgara: "M3.5 3.5h13v13h-13zM3.5 8h13M3.5 12h13M8 3.5v13M12 3.5v13",
    miknatis: "M5 4h3v6a2 2 0 0 0 4 0V4h3v6a5 5 0 0 1-10 0zM5 7h3M12 7h3", kilavuz: "M10 2.5v4M10 13.5v4M2.5 10h4M13.5 10h4M9 10h2M10 9v2",
    indir: "M10 3.5v9M6.5 9.5L10 13l3.5-3.5M4 16.5h12", yukle: "M10 13V4M6.5 7.5L10 4l3.5 3.5M4 16.5h12", klavye: "M2.5 6h15v9h-15zM5.5 9h.01M8.5 9h.01M11.5 9h.01M14.5 9h.01M6.5 12h7",
    tumu: "M3.5 6V3.5H6M9 3.5h2M14 3.5h2.5V6M16.5 9v2M16.5 14v2.5H14M11 16.5H9M6 16.5H3.5V14M3.5 11V9", yapistir: "M7 4.5H5v12h10v-12h-2M7 3.5h6V6H7z",
    liste: "M3.5 4h13v12h-13zM8 4v12", tik: "M4.5 10.5l3.5 3.5 7.5-8", kapat: "M5 5l10 10M15 5L5 15", resim: "M3.5 4.5h13v11h-13zM3.5 13l4-4 3.5 3.5 2-2 3.5 3.5M12.5 7.5h.01",
    kaydetd: "M4 3.5h9.5l2.5 2.5v10.5H4zM7 3.5v4h5.5v-4M7 16.5v-5h6v5",
    arkaplan: "M3.5 3.5h13v13h-13zM3.5 12.5l3.5-3.5 3 3 2.5-2.5 4 4M7 16.5v-3.5h6v3.5", desen: "M4 4h.01M10 4h.01M16 4h.01M4 10h.01M10 10h.01M16 10h.01M4 16h.01M10 16h.01M16 16h.01",
    hsolm: "M4 5h12M4 9h7M4 13h12M4 17h7", hortam: "M4 5h12M6.5 9h7M4 13h12M6.5 17h7", hsagm: "M4 5h12M9 9h7M4 13h12M9 17h7"
};
const ttSvg = (ad, oz) => { const e = document.createElementNS(TT_NS, ad); Object.keys(oz || {}).forEach(k => e.setAttribute(k, oz[k])); return e; };
function ttIkon(ad) {
    const s = ttSvg("svg", { viewBox: "0 0 20 20", width: 20, height: 20, "class": "tt-ikon", "aria-hidden": "true", focusable: "false" }), v = TT_IKON[ad];
    if (v) s.appendChild(ttSvg("path", { d: v, fill: "none", stroke: "currentColor", "stroke-width": 1.6, "stroke-linecap": "round", "stroke-linejoin": "round" }));
    return s;
}
/* Biçim panelindeki küçük örnek çizimler (kalınlık, çizgi türü, tarz, dolgu, ok ucu...): parçalar [etiket, öznitelikler]. */
function ttOrnek(parcalar) {
    const s = ttSvg("svg", { viewBox: "0 0 20 20", width: 20, height: 20, "class": "tt-ikon", "aria-hidden": "true", focusable: "false" });
    parcalar.forEach(p => s.appendChild(ttSvg(p[0], Object.assign({ fill: "none", stroke: "currentColor", "stroke-width": 1.6, "stroke-linecap": "round", "stroke-linejoin": "round" }, p[1]))));
    return s;
}
/* ---- tarayıcıda saklanan kişisel tercihler: son kullanılan biçim ve tahta ayarları ---- */
function ttTercihOku() {
    const oku = (anahtar, taban) => { const c = Object.assign({}, taban);
        try { const v = JSON.parse(localStorage.getItem(anahtar) || "{}"); Object.keys(taban).forEach(k => { if (typeof v[k] === typeof taban[k]) c[k] = v[k]; }); } catch (e) { /* saklama kapalı: varsayılan */ }
        return c; };
    TT.bicim = oku("amp_tt_bicim", TT_BICIM);
    TT.ayar = oku("amp_tt_ayar", TT_AYAR);
    const b = TT.bicim, s = TT.sinir, ic = (l, v, y) => l.indexOf(v) !== -1 ? v : y;
    b.renk = TT_HEX.test(b.renk) ? b.renk : ic(s.renkler, b.renk, "siyah"); b.kalin = ic(s.kalinliklar, b.kalin, 2); b.zemin = TT_HEX.test(b.zemin) ? b.zemin : ic(s.renkler, b.zemin, ""); b.dolgu_tur = ic(["tarama", "capraz", "nokta"], b.dolgu_tur, "");
    b.cizgi = ic(["kesik", "nokta"], b.cizgi, ""); b.tarz = ic([0, 1, 2], b.tarz, 1); b.kose = ic(["keskin"], b.kose, ""); b.opak = Math.max(10, Math.min(100, Math.round(b.opak / 10) * 10)) || 100;
    b.yt = ic(["el", "kod"], b.yt, ""); b.boy = ic(s.yazi_boylari, b.boy, 18); b.hiza = ic(["sol", "orta", "sag"], b.hiza, ""); b.uc_bas = ic(s.uclar, b.uc_bas, "yok"); b.uc_son = ic(s.uclar, b.uc_son, "acik");
    b.egri = ic(["egri", "dirsek"], b.egri, "");
    TT.ayar.sonDesen = ic(["nokta", "cizgi", "kare"], TT.ayar.sonDesen, "nokta");
    try { const l = JSON.parse(localStorage.getItem("amp_tt_renkler") || "[]"); TT.ozelRenkler = Array.isArray(l) ? l.filter(x => TT_HEX.test(x)).slice(0, 7) : []; } catch (e) { TT.ozelRenkler = []; }
}
/* Son kullanılan özel renkler (en çok 7; en yenisi başta). */
function ttOzelRenkEkle(hex) { if (!TT_HEX.test(hex)) return; TT.ozelRenkler = [hex].concat(TT.ozelRenkler.filter(x => x !== hex)).slice(0, 7); try { localStorage.setItem("amp_tt_renkler", JSON.stringify(TT.ozelRenkler)); } catch (e) { /* saklama kapalı */ } }
function ttTercihYaz() { try { localStorage.setItem("amp_tt_bicim", JSON.stringify(TT.bicim)); localStorage.setItem("amp_tt_ayar", JSON.stringify(TT.ayar)); } catch (e) { /* saklama kapalı */ } }
ttTercihOku();
function ttIstek(islem, ek) {
    const govde = JSON.stringify(Object.assign({ islem: islem }, ek || {}));
    return fetch(getWebAppBackendUrl("tasarim_islem"), { method: "POST", headers: { "Content-Type": "application/json" }, body: govde, keepalive: islem === "kaydet" && govde.length < 30000 })
        .then(r => r.json()).then(j => {
            j = j || {};
            if (j.tahtalar) TT.tahtalar = j.tahtalar;
            if (j.silinenler) TT.silinenler = j.silinenler;
            if (j.sablonlar) TT.sablonlar = j.sablonlar;
            if (j.kitaplik) TT.kitaplik = j.kitaplik;
            if (j.klasorler) TT.klasorler = j.klasorler;
            if (j.ortak) TT.ortak = j.ortak;
            if (j.sinir) TT.sinir = Object.assign({}, TT.sinir, j.sinir);
            if (!j.tamam && !j.hata) j.hata = "Sunucu cevap vermedi.";
            else if (j.hata === true) j.hata = j.cevap || "İşlem tamamlanamadı.";
            return j;
        }).catch(() => ({ tamam: false, hata: "Sunucuya ulaşılamadı; yeniden deneyin." }));
}
const ttEl = sinif => document.querySelector("#tt-kok " + sinif);
const ttKimlik = () => { let k = ""; while (k.length < 10) k += Math.random().toString(36).slice(2); return k.slice(0, 10); };
const ttTohum = () => 1 + Math.floor(Math.random() * 2147483000);
const ttOge = id => TT.acik ? TT.acik.ogeler.find(o => o.id === id) : null;
const ttSecililer = () => TT.secili.map(ttOge).filter(Boolean);
const ttYuvarla = v => Math.round(v * 100) / 100;
const ttKopya = v => JSON.parse(JSON.stringify(v));
/* ---- renkler: tema belirteçleri çizim anında GERÇEK renge çevrilir (dışa aktarılan resim de aynı renkleri taşısın) ---- */
/* Tarayıcının verdiği renk yazısı ("rgb(1, 2, 3)" ya da "color(srgb 0.1 0.2 0.3)") -> [k, y, m] (0-255). */
function ttRenkSayi(yazi) {
    const s = String(yazi || "");
    if (TT_HEX.test(s)) return [parseInt(s.slice(1, 3), 16), parseInt(s.slice(3, 5), 16), parseInt(s.slice(5, 7), 16)];
    const l = (s.match(/-?\d*\.?\d+(?:e-?\d+)?/g) || []).map(Number);
    if (l.length < 3) return [0, 0, 0];
    return s.indexOf("color(") === 0 ? l.slice(0, 3).map(v => Math.round(v * 255)) : l.slice(0, 3);
}
/* İki rengin karışımı (oran: birincinin payı). Hesap kodda yapılır: sonuç her yerde (ekran, PNG, SVG) aynı düz renktir. */
function ttKaris(renk, zemin, oran) { const a = ttRenkSayi(renk), b = ttRenkSayi(zemin); return "rgb(" + a.map((v, i) => Math.round(v * oran + b[i] * (1 - oran))).join(",") + ")"; }
const ttHex = renk => "#" + ttRenkSayi(renk).map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("");
const ttParlak = renk => { const s = ttRenkSayi(renk); return (0.299 * s[0] + 0.587 * s[1] + 0.114 * s[2]) / 255; };
/* Öğenin rengi: listedeki bir ad (tema rengine çevrilir) ya da serbest renk ("#rrggbb": olduğu gibi). */
const ttRenkAl = (C, ad) => ad && ad[0] === "#" ? ad : C[ad] || C.siyah;
function ttRenkler() {
    const kok = document.getElementById("tt-kok"), alan = ttEl(".tt-alan"), c = {};
    if (!kok) return c;
    const s = document.createElement("span");
    s.style.display = "none";
    kok.appendChild(s);
    const oku = token => { s.style.color = "var(" + token + ")"; return getComputedStyle(s).color || "rgb(0,0,0)"; };
    Object.keys(TT_RENK_TOKEN).forEach(k => { c[k] = oku(TT_RENK_TOKEN[k]); });
    c.secim = oku("--kirmizi");
    c.sariZemin = oku("--tt-sari-zemin");
    c.yuzey = oku("--yuzey");
    c.zemin = alan ? getComputedStyle(alan).backgroundColor : c.yuzey;
    if (!c.zemin || ttRenkSayi(c.zemin).length < 3 || /rgba\(0, 0, 0, 0\)|transparent/.test(c.zemin)) c.zemin = c.yuzey;
    c.zemin = ttKaris(c.zemin, c.zemin, 1);
    c.aile = getComputedStyle(kok).fontFamily || "sans-serif";
    s.remove();
    return c;
}
/* ---- yazı tipi, ölçüm ve satıra bölme ---- */
const ttAile = (yt, taban) => yt === "el" ? TT_EL_YAZI : yt === "kod" ? TT_KOD_YAZI : (taban || "sans-serif") + ", Arial, sans-serif";
const ttAgirlik = yt => yt ? 400 : 600;
/* Yazının genişliği TAHTADA ÇİZİLDİĞİ GİBİ ölçülür: tahtanın içindeki görünmez bir SVG yazısına yazılır ve tarayıcıya
   sorulur. (Ayrı bir tuvalle ölçmek yedek yazı tiplerinde farklı sonuç veriyordu: satırlar şekilden taşıyordu.) Sonuçlar
   bellekte tutulur. Tahta sayfada değilse tuvalle ölçülür. */
const TT_OLCER = document.createElement("canvas").getContext("2d"), TT_OLCU = new Map();
function ttGenislik(metin, boy, yt) {
    const kok = document.getElementById("tt-kok"), anahtar = (yt || "") + "|" + (boy || TT_YAZI_BOY) + "|" + metin;
    if (TT_OLCU.has(anahtar)) return TT_OLCU.get(anahtar);
    let en;
    if (kok && kok.isConnected) {
        let olc = kok.querySelector(":scope > .tt-olcer");
        if (!olc) { olc = ttSvg("svg", { "class": "tt-olcer", width: 0, height: 0, "aria-hidden": "true" }); olc.style.cssText = "position:absolute;left:-9999px;top:0;visibility:hidden;pointer-events:none"; olc.appendChild(ttSvg("text", {})); kok.appendChild(olc); }
        const t = olc.firstChild;
        t.setAttribute("font-size", boy || TT_YAZI_BOY); t.style.fontFamily = ttAile(yt, getComputedStyle(kok).fontFamily); t.style.fontWeight = ttAgirlik(yt);
        t.textContent = metin;
        en = t.getComputedTextLength();
    } else { TT_OLCER.font = ttAgirlik(yt) + " " + (boy || TT_YAZI_BOY) + "px " + ttAile(yt, ""); return TT_OLCER.measureText(metin).width; }
    if (TT_OLCU.size > 8000) TT_OLCU.clear();
    TT_OLCU.set(anahtar, en);
    return en;
}
/* (yazı tipleri sonradan yüklenirse eski ölçüler geçersizdir: bellek boşaltılır, tahta yeniden çizilir) */
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { TT_OLCU.clear(); if (TT.acik) ttCizIste(); });
/* Yazıyı «en» genişliğine sığacak satırlara böler. Sözcük aralarından böler; TEK BAŞINA sığmayan (boşluksuz, uzun) sözcük
   harf harf bölünür: yazı hiçbir zaman şeklin dışına taşmaz. */
function ttSar(metin, boy, en, yt) {
    const cikti = [], sigar = t => ttGenislik(t, boy, yt) <= en;
    String(metin || "").split("\n").forEach(satir => {
        let sira = "";
        satir.split(/\s+/).filter(Boolean).forEach(soz => {
            const aday = sira ? sira + " " + soz : soz;
            if (sigar(aday)) { sira = aday; return; }
            if (sira) { cikti.push(sira); sira = ""; }
            while (soz.length > 1 && !sigar(soz)) {       /* uzun sözcük: sığan en uzun baş parçası (ikili arama) */
                let a = 1, b = soz.length - 1;
                while (a < b) { const o = Math.ceil((a + b) / 2); if (sigar(soz.slice(0, o))) a = o; else b = o - 1; }
                cikti.push(soz.slice(0, a)); soz = soz.slice(a);
            }
            sira = soz;
        });
        cikti.push(sira);
    });
    return cikti;
}
/* ---- geometri ---- */
const ttDon = (p, m, aci) => { if (!aci) return [p[0], p[1]]; const c = Math.cos(aci), s = Math.sin(aci), dx = p[0] - m[0], dy = p[1] - m[1]; return [m[0] + dx * c - dy * s, m[1] + dx * s + dy * c]; };
const ttAciDuzelt = a => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return Math.abs(a) < 0.0005 ? 0 : Math.round(a * 10000) / 10000; };
/* Şeklin (döndürülmemiş) köşe noktaları; elips ve silindirde null (onların yolu ayrı kurulur). */
function ttSekilKose(o) {
    const x = o.x, y = o.y, g = o.g, h = o.h;
    if (o.tur === "kutu") return [[x, y], [x + g, y], [x + g, y + h], [x, y + h]];
    if (o.tur === "karo") return [[x + g / 2, y], [x + g, y + h / 2], [x + g / 2, y + h], [x, y + h / 2]];
    if (o.tur === "ucgen") return [[x + g / 2, y], [x + g, y + h], [x, y + h]];
    if (o.tur === "paralel") { const e = Math.min(g * 0.22, h * 0.6); return [[x + e, y], [x + g, y], [x + g - e, y + h], [x, y + h]]; }
    if (o.tur === "altigen") { const e = Math.min(g * 0.25, h * 0.5); return [[x + e, y], [x + g - e, y], [x + g, y + h / 2], [x + g - e, y + h], [x + e, y + h], [x, y + h / 2]]; }
    if (o.tur === "not") { const k = Math.min(18, g * 0.3, h * 0.3); return [[x, y], [x + g - k, y], [x + g, y + k], [x + g, y + h], [x, y + h]]; }
    if (o.tur === "yildiz") return TT_YILDIZ.map(p => [x + p[0] * g, y + p[1] * h]);
    if (o.tur === "balon") { const k = ttBalonKuyruk(o), a = Math.min(g * 0.2, 34), e = Math.min(g * 0.16, 26);      /* gövde + sol altta kuyruk */
        return [[x, y], [x + g, y], [x + g, y + h - k], [x + a + e, y + h - k], [x + a * 0.6, y + h], [x + a, y + h - k], [x, y + h - k]]; }
    return null;
}
const ttBalonKuyruk = o => Math.min(o.h * 0.22, 26);
/* YILDIZ: beş köşeli düzgün yıldızın on köşesi, birim kareye TAM oturacak biçimde (tepe yukarıda). */
const TT_YILDIZ = (() => { const l = [];
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 0.382 : 1; l.push([r * Math.cos(a), r * Math.sin(a)]); }
    const xs = l.map(p => p[0]), ys = l.map(p => p[1]), x0 = Math.min.apply(null, xs), y0 = Math.min.apply(null, ys), en = Math.max.apply(null, xs) - x0, boy = Math.max.apply(null, ys) - y0;
    return l.map(p => [(p[0] - x0) / en, (p[1] - y0) / boy]); })();
const ttKubik = (s, t) => { const u = 1 - t, k = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t]; return [0, 1].map(e => k[0] * s[0][e] + k[1] * s[1][e] + k[2] * s[2][e] + k[3] * s[3][e]); };
/* BULUT: saat yönünde dizili sekiz kabarcık; her biri bir kübik eğri [baş, denetim, denetim, son]. Kabarcıklar DIŞA doğru şişer;
   ölçek, dış çizgi birim kareye TAM otursun diye örnek noktalardan hesaplanır. */
const TT_BULUT = (() => {
    const p = [[0.08, 0.62], [0.2, 0.3], [0.46, 0.15], [0.76, 0.25], [0.92, 0.58], [0.76, 0.83], [0.5, 0.87], [0.25, 0.85]], m = [0.5, 0.56];
    const kab = p.map((a, i) => { const b = p[(i + 1) % p.length], dx = b[0] - a[0], dy = b[1] - a[1], boy = Math.hypot(dx, dy), d = boy * 0.62;
        let nx = dy / boy, ny = -dx / boy;
        if (((a[0] + b[0]) / 2 - m[0]) * nx + ((a[1] + b[1]) / 2 - m[1]) * ny < 0) { nx = -nx; ny = -ny; }
        return [a, [a[0] + nx * d, a[1] + ny * d], [b[0] + nx * d, b[1] + ny * d], b]; });
    const or = []; kab.forEach(s => { for (let t = 0; t <= 24; t++) or.push(ttKubik(s, t / 24)); });
    const xs = or.map(q => q[0]), ys = or.map(q => q[1]), x0 = Math.min.apply(null, xs), y0 = Math.min.apply(null, ys), en = Math.max.apply(null, xs) - x0, boy = Math.max.apply(null, ys) - y0;
    return kab.map(s => s.map(q => [(q[0] - x0) / en, (q[1] - y0) / boy])); })();
const TT_BULUT_ORNEK = 8;        /* her kabarcıktan alınan nokta (dolgu taraması, ok ucunun kenarı ve el çizimi bununla) */
/* Köşesi yuvarlatılacak çokgenin her köşesi için: giriş noktası, köşe, çıkış noktası (yari 0 ise köşe sivridir). */
function ttKoseler(nk, yari) {
    const n = nk.length;
    return nk.map((v, i) => {
        const o = nk[(i + n - 1) % n], s = nk[(i + 1) % n], l1 = Math.hypot(v[0] - o[0], v[1] - o[1]) || 1, l2 = Math.hypot(s[0] - v[0], s[1] - v[1]) || 1, q = Math.min(yari, l1 / 2.2, l2 / 2.2);
        return q > 0.5 ? { v: v, gir: [v[0] + (o[0] - v[0]) * q / l1, v[1] + (o[1] - v[1]) * q / l1], cik: [v[0] + (s[0] - v[0]) * q / l2, v[1] + (s[1] - v[1]) * q / l2] } : { v: v, gir: v, cik: v, sivri: true };
    });
}
const ttN = v => Math.round(v * 10) / 10, ttP = p => ttN(p[0]) + " " + ttN(p[1]);
const ttElipsNokta = (cx, cy, rx, ry, n, bas, son) => { const l = [], a0 = bas || 0, a1 = son === undefined ? a0 + 2 * Math.PI : son, kapali = son === undefined;      /* son verilmezse TAM tur (bas neresi olursa olsun) */
    for (let i = 0; i < (kapali ? n : n + 1); i++) { const a = a0 + (a1 - a0) * i / n; l.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]); } return l; };
const ttKoseYari = o => o.kose === "keskin" ? 0 : o.tur === "kutu" || o.tur === "balon" ? (o.tarz ? Math.min(12, o.g / 4, o.h / 4) : 8) : o.tarz && o.tur !== "not" ? Math.min(7, o.g / 6, o.h / 6) : 0;
/* Şeklin DÜZ (titremesiz) geometrisi: { yol: kapalı dış çizgi, ek: içteki çizgi (silindirin kapağı, notun kıvrımı), cokgen: dış çizginin
   nokta listesi (dolgu taraması ve kenar kesişimi bununla hesaplanır) }. */
function ttSekilGeo(o) {
    const x = o.x, y = o.y, g = o.g, h = o.h;
    if (o.tur === "elips") { const rx = g / 2, ry = h / 2, cx = x + rx, cy = y + ry;
        return { yol: "M" + ttP([cx - rx, cy]) + "A" + ttN(rx) + " " + ttN(ry) + " 0 1 0 " + ttP([cx + rx, cy]) + "A" + ttN(rx) + " " + ttN(ry) + " 0 1 0 " + ttP([cx - rx, cy]) + "Z", ek: "", cokgen: ttElipsNokta(cx, cy, rx, ry, 48) }; }
    if (o.tur === "silindir") { const rx = g / 2, ry = Math.min(h * 0.16, g * 0.22, 26), a = ttN(rx) + " " + ttN(ry);
        return { yol: "M" + ttP([x, y + ry]) + "A" + a + " 0 0 1 " + ttP([x + g, y + ry]) + "V" + ttN(y + h - ry) + "A" + a + " 0 0 1 " + ttP([x, y + h - ry]) + "Z", ek: "M" + ttP([x, y + ry]) + "A" + a + " 0 0 0 " + ttP([x + g, y + ry]),
                 cokgen: ttElipsNokta(x + rx, y + ry, rx, ry, 14, Math.PI, 2 * Math.PI).concat(ttElipsNokta(x + rx, y + h - ry, rx, ry, 14, 0, Math.PI)), ry: ry }; }
    if (o.tur === "bulut") { const cokgen = []; let yol = "";
        TT_BULUT.forEach((s, i) => { const k = s.map(q => [x + q[0] * g, y + q[1] * h]); yol += (i ? "" : "M" + ttP(k[0])) + "C" + ttP(k[1]) + " " + ttP(k[2]) + " " + ttP(k[3]);
            for (let t = 0; t < TT_BULUT_ORNEK; t++) cokgen.push(ttKubik(k, t / TT_BULUT_ORNEK)); });
        return { yol: yol + "Z", ek: "", cokgen: cokgen }; }
    const nk = ttSekilKose(o), ks = ttKoseler(nk, ttKoseYari(o)), cokgen = [];
    let yol = "M" + ttP(ks[0].cik);
    ks.forEach((k, i) => { const s = ks[(i + 1) % ks.length]; yol += "L" + ttP(s.gir); if (!s.sivri) yol += "Q" + ttP(s.v) + " " + ttP(s.cik); });
    ks.forEach(k => { if (k.sivri) cokgen.push(k.v); else cokgen.push(k.gir, [(k.gir[0] + 2 * k.v[0] + k.cik[0]) / 4, (k.gir[1] + 2 * k.v[1] + k.cik[1]) / 4], k.cik); });
    let ek = "";
    if (o.tur === "not") { const k = Math.min(18, g * 0.3, h * 0.3); ek = "M" + ttP([x + g - k, y]) + "L" + ttP([x + g - k, y + k]) + "L" + ttP([x + g, y + k]); }
    return { yol: yol + "Z", ek: ek, cokgen: cokgen, nk: nk };
}
const ttMerkez = o => [o.x + o.g / 2, o.y + o.h / 2];
/* Şeklin merkezinden (px, py) yönüne giden ışının şeklin KENARINI kestiği nokta (ok uçları burada durur). Döndürülmüş
   şekilde hesap şeklin kendi ekseninde yapılır, sonuç geri döndürülür. */
function ttKenar(o, px, py) {
    const m = ttMerkez(o), y = ttDon([px, py], m, -(o.aci || 0)), dx = y[0] - m[0], dy = y[1] - m[1], a = o.g / 2, b = o.h / 2;
    if (!dx && !dy) return m;
    let k;
    if (o.tur === "elips") k = 1 / Math.sqrt(dx * dx / (a * a) + dy * dy / (b * b));
    else if (o.tur === "kutu" || o.tur === "silindir" || o.tur === "not" || o.tur === "resim") k = Math.min(dx ? a / Math.abs(dx) : Infinity, dy ? b / Math.abs(dy) : Infinity);
    else { k = Infinity;                                 /* çokgen: ışının kestiği en yakın kenar */
        const nk = ttSekilKose(o) || ttSekilGeo(o).cokgen;       /* (bulut: dış çizgisinin örnek noktaları) */
        nk.forEach((p, i) => { const q = nk[(i + 1) % nk.length], ex = q[0] - p[0], ey = q[1] - p[1], payda = dx * ey - dy * ex;
            if (Math.abs(payda) < 1e-9) return;
            const t = ((p[0] - m[0]) * ey - (p[1] - m[1]) * ex) / payda, u = ((p[0] - m[0]) * dy - (p[1] - m[1]) * dx) / payda;
            if (t > 0 && u >= -1e-6 && u <= 1 + 1e-6) k = Math.min(k, t); });
        if (k === Infinity) k = Math.min(dx ? a / Math.abs(dx) : Infinity, dy ? b / Math.abs(dy) : Infinity); }
    return ttDon([m[0] + dx * k, m[1] + dy * k], m, o.aci || 0);
}
const ttUc = (o, hangi) => o["uc_" + hangi] || (hangi === "son" && o.tur === "ok" ? "ok" : "yok");
function ttOkUclari(o) {
    const b = o.bas ? ttOge(o.bas) : null, s = o.son ? ttOge(o.son) : null;
    const p1 = b ? ttMerkez(b) : [o.x1, o.y1], p2 = s ? ttMerkez(s) : [o.x2, o.y2];
    /* KIRIK çizgi (ara noktalı): bağlı uç, şeklin kenarında KOMŞU köşeye bakan yerden çıkar */
    if (o.ara && o.ara.length) { const ilk = o.ara[0], son = o.ara[o.ara.length - 1]; return [b ? ttKenar(b, ilk[0], ilk[1]) : p1, s ? ttKenar(s, son[0], son[1]) : p2]; }
    if (o.egri === "dirsek" && (b || s)) {                /* dirsekli ok: bağlı uç, şeklin baskın yöndeki kenarının ORTASINDAN çıkar */
        const yatay = Math.abs(p2[0] - p1[0]) >= Math.abs(p2[1] - p1[1]), uzak = 1e6;
        const yan = (sekil, oteki) => yatay ? ttKenar(sekil, ttMerkez(sekil)[0] + (oteki[0] >= ttMerkez(sekil)[0] ? uzak : -uzak), ttMerkez(sekil)[1]) : ttKenar(sekil, ttMerkez(sekil)[0], ttMerkez(sekil)[1] + (oteki[1] >= ttMerkez(sekil)[1] ? uzak : -uzak));
        return [b ? yan(b, p2) : p1, s ? yan(s, p1) : p2];
    }
    return [b ? ttKenar(b, p2[0], p2[1]) : p1, s ? ttKenar(s, p1[0], p1[1]) : p2];
}
/* Okun / çizginin çizilecek yolu: { a, b, nk (dirsek noktaları), k (eğrinin denetim noktası), orta (yazının yeri), tb / ts (uçlardaki yön) }. */
function ttCizgiGeo(o) {
    const u = ttOkUclari(o), a = u[0], b = u[1], dx = b[0] - a[0], dy = b[1] - a[1], boy = Math.hypot(dx, dy) || 1, yon = (p, q) => { const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1; return [(q[0] - p[0]) / l, (q[1] - p[1]) / l]; };
    /* KIRIK çizgi: cok = [baş, köşeler..., son]; yumusak: köşelerden geçen eğri («Eğri» seçiliyse). Yazı yolun ORTASINDA (uzunlukça). */
    if (o.ara && o.ara.length) { const nk = [a].concat(o.ara, [b]), uz = []; let top = 0;
        for (let i = 0; i < nk.length - 1; i++) { uz.push(Math.hypot(nk[i + 1][0] - nk[i][0], nk[i + 1][1] - nk[i][1])); top += uz[i]; }
        let kalan = top / 2, orta = nk[0];
        for (let i = 0; i < uz.length; i++) { if (kalan <= uz[i] || i === uz.length - 1) { const t = uz[i] ? Math.min(1, kalan / uz[i]) : 0; orta = [nk[i][0] + (nk[i + 1][0] - nk[i][0]) * t, nk[i][1] + (nk[i + 1][1] - nk[i][1]) * t]; break; } kalan -= uz[i]; }
        return { a: a, b: b, cok: nk, yumusak: o.egri === "egri", orta: orta, tb: yon(nk[1], a), ts: yon(nk[nk.length - 2], b), boy: top || 1 }; }
    if (o.egri === "egri" && o.kavis) { const orta = [(a[0] + b[0]) / 2 - dy / boy * o.kavis, (a[1] + b[1]) / 2 + dx / boy * o.kavis], k = [(a[0] + b[0]) / 2 - dy / boy * o.kavis * 2, (a[1] + b[1]) / 2 + dx / boy * o.kavis * 2];
        return { a: a, b: b, k: k, orta: orta, tb: yon(k, a), ts: yon(k, b), boy: boy }; }
    if (o.egri === "dirsek" && Math.abs(dx) > 1 && Math.abs(dy) > 1) { const yatay = Math.abs(dx) >= Math.abs(dy), nk = yatay ? [a, [(a[0] + b[0]) / 2, a[1]], [(a[0] + b[0]) / 2, b[1]], b] : [a, [a[0], (a[1] + b[1]) / 2], [b[0], (a[1] + b[1]) / 2], b];
        return { a: a, b: b, nk: nk, orta: [(nk[1][0] + nk[2][0]) / 2, (nk[1][1] + nk[2][1]) / 2], tb: yon(nk[1], a), ts: yon(nk[2], b), boy: boy }; }
    return { a: a, b: b, orta: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], tb: yon(b, a), ts: yon(a, b), boy: boy };
}
/* KIRIK çizginin köşeleri (o.ara): en çok TT_ARA_EN_COK. Son köşe de kalkınca çizgi düz çizgiye döner. */
const TT_ARA_EN_COK = 12;
function ttKoseKaldir(o, i) {
    if (!o || !o.ara) return;
    o.ara.splice(i, 1);
    if (!o.ara.length) { delete o.ara; if (o.egri === "egri" && !o.kavis) delete o.egri; }
}
/* (x, y) noktasına en yakın parçaya köşe ekler (sağ tık menüsü: «Köşe Ekle»). */
function ttKoseEkle(o, x, y) {
    if (!o || !ttCizgiMi(o) || (o.ara || []).length >= TT_ARA_EN_COK) return false;
    const u = ttOkUclari(o), nk = [u[0]].concat(o.ara || [], [u[1]]);
    let en = Infinity, yer = 0;
    for (let i = 0; i < nk.length - 1; i++) { const q = nk[i], w = nk[i + 1], l2 = Math.pow(w[0] - q[0], 2) + Math.pow(w[1] - q[1], 2) || 1, t = Math.max(0, Math.min(1, ((x - q[0]) * (w[0] - q[0]) + (y - q[1]) * (w[1] - q[1])) / l2)), m = Math.hypot(x - (q[0] + (w[0] - q[0]) * t), y - (q[1] + (w[1] - q[1]) * t));
        if (m < en) { en = m; yer = i; } }
    ttIslemBas();
    if (o.egri === "dirsek" || (o.egri === "egri" && !(o.ara && o.ara.length))) delete o.egri;
    delete o.kavis;
    o.ara = (o.ara || []).slice(); o.ara.splice(yer, 0, [ttYuvarla(ttIzgara(x)), ttYuvarla(ttIzgara(y))]);
    ttOklariGuncelle(); ttDegisti(); ttCiz();
    return true;
}
/* Bağlı okların kayıtlı uçları şekillerin yeni yerine göre güncellenir (bağ koparsa uç son yerinde kalır). */
function ttOklariGuncelle() {
    if (!TT.acik) return;
    TT.acik.ogeler.forEach(o => {
        if (!ttCizgiMi(o) || (!o.bas && !o.son)) return;
        if (o.bas && !ttOge(o.bas)) o.bas = "";
        if (o.son && !ttOge(o.son)) o.son = "";
        const u = ttOkUclari(o);
        o.x1 = ttYuvarla(u[0][0]); o.y1 = ttYuvarla(u[0][1]); o.x2 = ttYuvarla(u[1][0]); o.y2 = ttYuvarla(u[1][1]);
    });
}
/* Şeklin, içindeki yazıyı ALABİLECEĞİ en küçük yükseklik (yazı satırlara bölündükten sonra). Kutuda yazı yüksekliği + kenar
   payıdır. Kenarı eğik şekillerde yazı bloğunun KÖŞELERİ şeklin içinde kalmalıdır; hesap en geniş satırla yapılır:
   elips: (en / g)^2 + (yük / h)^2 <= 1;  karo: en / g + yük / h <= 1;  üçgen: yazının üst kenarında üçgen yazıdan geniş olmalı. */
function ttMetinYuk(o, metin) {
    const boy = ttYaziBoy(o), satirlar = ttSar(metin === undefined ? o.metin : metin, boy, Math.max(20, ttIcKutu(o)[2]), o.yt), yuk = satirlar.length * boy * 1.3;
    const oran = Math.min(0.9, (Math.max.apply(null, satirlar.map(t => ttGenislik(t, boy, o.yt))) + 10) / Math.max(o.g, 1));
    return o.tur === "elips" ? yuk / Math.sqrt(1 - oran * oran) + 6 : o.tur === "karo" ? yuk / (1 - oran) + 6 : o.tur === "ucgen" ? Math.max(yuk / (2 * Math.max(0.08, 0.66 - oran)), (yuk / 2 + 8) / 0.34)
        : o.tur === "silindir" ? yuk + 16 + 2 * Math.min(26, o.g * 0.22) : o.tur === "yildiz" ? yuk / 0.36 + 6 : o.tur === "bulut" ? yuk / 0.5 + 8
        : o.tur === "balon" ? yuk + 16 + Math.min(26, (yuk + 16) * 0.282) : yuk + 16;
}
/* Yazı şekle sığmıyorsa şekil AŞAĞI DOĞRU uzar (genişliği ve üst kenarı değişmez). Şekil hiç küçültülmez. */
function ttMetneSigdir(o) {
    if (!ttSekilMi(o) || !String(o.metin || "").trim()) return;
    const gerek = Math.ceil(ttMetinYuk(o));
    if (gerek > o.h) o.h = gerek;
}
const ttYaziBoy = o => o.tur === "yazi" ? o.boy : ttSekilMi(o) ? (o.boy || TT_YAZI_BOY) : 14;
/* ---- RESİM KIRPMA: o.kirp = [sol, üst, sağ, alt]: resmin her kenarından kesilen bölüm, resmin TAM boyuna ORAN olarak (0 - 0,95).
   Kutu (x, y, g, h) resmin görünen bölümüdür. Kırpma kipinde (TT.kirpMod = öğenin kimliği) boyut tutamakları resmi ölçeklemez,
   KIRPAR: kenar içeri çekilince o taraf kesilir, dışarı çekilince geri açılır (resmin tam boyunun dışına çıkılamaz). ---- */
const ttKirpAl = o => Array.isArray(o.kirp) && o.kirp.length === 4 ? o.kirp : [0, 0, 0, 0];
/* Resmin TAMAMININ (kırpılmamış halinin) dikdörtgeni: [x, y, g, h]. */
function ttKirpTam(o) {
    const k = ttKirpAl(o), g = o.g / Math.max(0.05, 1 - k[0] - k[2]), h = o.h / Math.max(0.05, 1 - k[1] - k[3]);
    return [o.x - k[0] * g, o.y - k[1] * h, g, h];
}
function ttKirpAcKapat(id) { TT.kirpMod = TT.kirpMod === id ? "" : id; TT.secili = [id]; TT.arac = "sec"; ttCiz(); }
function ttKirpSifirla(o) {
    if (!o || !o.kirp) return;
    ttIslemBas();
    const f = ttKirpTam(o);
    o.x = ttYuvarla(f[0]); o.y = ttYuvarla(f[1]); o.g = ttYuvarla(f[2]); o.h = ttYuvarla(f[3]);
    delete o.kirp;
    ttDegisti(); ttCiz();
}
/* Serbest yazının satırları: genişlik verilmişse (o.g) yazı o genişliğe SARILIR; verilmemişse yalnız satır sonlarından bölünür. */
const ttYaziSatirlari = o => o.g ? ttSar(o.metin || " ", o.boy, o.g, o.yt) : String(o.metin || " ").split("\n");
/* Öğenin DÖNDÜRÜLMEMİŞ dikdörtgeni: [x, y, g, h]. */
function ttKutu(o) {
    if (ttKutuluMu(o)) return [o.x, o.y, o.g, o.h];
    if (o.tur === "yazi") { const l = ttYaziSatirlari(o); return [o.x, o.y, o.g || Math.max(20, Math.max.apply(null, l.map(t => ttGenislik(t, o.boy, o.yt)))), l.length * o.boy * 1.3]; }
    if (o.tur === "kalem") { const xs = o.noktalar.map(n => n[0]), ys = o.noktalar.map(n => n[1]), x = Math.min.apply(null, xs), y = Math.min.apply(null, ys); return [x, y, Math.max.apply(null, xs) - x, Math.max.apply(null, ys) - y]; }
    const c = ttCizgiGeo(o), nk = c.cok || c.nk || (c.k ? [c.a, c.orta, c.b] : [c.a, c.b]), xs = nk.map(n => n[0]), ys = nk.map(n => n[1]), x = Math.min.apply(null, xs), y = Math.min.apply(null, ys);
    return [x, y, Math.max.apply(null, xs) - x, Math.max.apply(null, ys) - y];
}
/* Öğenin ekranda kapladığı (döndürme dahil) dikdörtgen. */
function ttDisKutu(o) {
    const k = ttKutu(o);
    if (!o.aci) return k;
    const m = [k[0] + k[2] / 2, k[1] + k[3] / 2], l = [[k[0], k[1]], [k[0] + k[2], k[1]], [k[0] + k[2], k[1] + k[3]], [k[0], k[1] + k[3]]].map(p => ttDon(p, m, o.aci));
    const xs = l.map(p => p[0]), ys = l.map(p => p[1]), x = Math.min.apply(null, xs), y = Math.min.apply(null, ys);
    return [x, y, Math.max.apply(null, xs) - x, Math.max.apply(null, ys) - y];
}
function ttSinir(ogeler) {
    if (!ogeler.length) return null;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    ogeler.forEach(o => { const k = ttDisKutu(o); x0 = Math.min(x0, k[0]); y0 = Math.min(y0, k[1]); x1 = Math.max(x1, k[0] + k[2]); y1 = Math.max(y1, k[1] + k[3]); });
    return [x0, y0, x1 - x0, y1 - y0];
}
const ttSekilAltinda = (x, y, haric) => { const l = TT.acik.ogeler; for (let i = l.length - 1; i >= 0; i--) { const o = l[i]; if (!ttKutuluMu(o) || o.tur === "cerceve" || o.id === haric) continue;
    const p = ttDon([x, y], ttMerkez(o), -(o.aci || 0)); if (p[0] >= o.x && p[0] <= o.x + o.g && p[1] >= o.y && p[1] <= o.y + o.h) return o; } return null; };
/* ÇERÇEVE (tur "cerceve"): adlı bölüm. Yalnız kenarından ve adından tutulur (içi tıklamaya geçirgendir); ok bağlanmaz,
   döndürülmez. Çerçeve taşınınca O ANDA tamamı içinde duran öğeler de birlikte taşınır (ttCerceveIci): kilitli öğe ve
   bir ucu dışarıdaki şekle bağlı ok hariç. Çerçeve silinince içindekiler kalır. */
function ttCerceveIci(idler) {
    const sec = new Set(idler), cerceveler = idler.map(ttOge).filter(o => o && o.tur === "cerceve" && !o.kilit), ek = [];
    if (!cerceveler.length) return ek;
    TT.acik.ogeler.forEach(o => {
        if (sec.has(o.id) || o.kilit) return;
        const k = ttDisKutu(o);
        if (cerceveler.some(c => k[0] >= c.x && k[1] >= c.y && k[0] + k[2] <= c.x + c.g && k[1] + k[3] <= c.y + c.h)) ek.push(o.id);
    });
    return ek;
}
/* Öğeyi (dx, dy) kadar öteler; «eski» verilirse o halinden başlar (sürüklemede birikme olmasın). */
function ttOtele(o, dx, dy, eski) {
    const e = eski || o;
    if (ttCizgiMi(o)) { o.x1 = ttYuvarla(e.x1 + dx); o.y1 = ttYuvarla(e.y1 + dy); o.x2 = ttYuvarla(e.x2 + dx); o.y2 = ttYuvarla(e.y2 + dy); if (e.ara) o.ara = e.ara.map(n => [ttYuvarla(n[0] + dx), ttYuvarla(n[1] + dy)]); }
    else if (o.tur === "kalem") o.noktalar = e.noktalar.map(n => [ttYuvarla(n[0] + dx), ttYuvarla(n[1] + dy)]);
    else { o.x = ttYuvarla(e.x + dx); o.y = ttYuvarla(e.y + dy); }
}
/* ---- el çizimi: tohumlu rasgele sayı ve titrek çizgiler ---- */
function ttRasgele(tohum) { let a = (tohum >>> 0) || 1; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
/* a'dan b'ye hafif yay yapan, uçları oynayan tek kalem darbesi (yolun devamı: " C ..."). */
function ttElKavis(r, a, b, sap) {
    const dx = b[0] - a[0], dy = b[1] - a[1], boy = Math.hypot(dx, dy) || 1, yay = (r() - 0.5) * 2 * Math.min(boy * 0.03, 4) * sap, nx = -dy / boy * yay, ny = dx / boy * yay, j = () => (r() - 0.5) * sap;
    return "C" + ttN(a[0] + dx * 0.33 + nx + j()) + " " + ttN(a[1] + dy * 0.33 + ny + j()) + " " + ttN(a[0] + dx * 0.66 + nx + j()) + " " + ttN(a[1] + dy * 0.66 + ny + j()) + " " + ttP(b);
}
/* Titrek düz çizgi: «gecis» kez üst üste çizilir (el çiziminde çizgi iki kez geçilir). */
function ttElCizgi(r, a, b, sert, gecis) {
    let d = "";
    for (let i = 0; i < (gecis || 2); i++) { const sap = sert * (i ? 1.5 : 0.9), j = () => (r() - 0.5) * 2 * sap * Math.min(1, 0.35 + Math.hypot(b[0] - a[0], b[1] - a[1]) / 60);
        const p = [a[0] + j(), a[1] + j()], q = [b[0] + j(), b[1] + j()];
        d += "M" + ttP(p) + ttElKavis(r, p, q, sap); }
    return d;
}
/* Titrek kapalı çokgen (köşeleri «yari» kadar yuvarlanır). */
function ttElCokgen(r, nk, sert, yari, gecis) {
    let d = "";
    for (let i = 0; i < (gecis || 2); i++) {
        const sap = sert * (i ? 1.4 : 0.8), ks = ttKoseler(nk.map(n => [n[0] + (r() - 0.5) * 2 * sap, n[1] + (r() - 0.5) * 2 * sap]), yari);
        d += "M" + ttP(ks[0].cik);
        ks.forEach((k, s) => { const sn = ks[(s + 1) % ks.length]; d += ttElKavis(r, k.cik, sn.gir, sap); if (!sn.sivri) d += "Q" + ttP(sn.v) + " " + ttP(sn.cik); });
    }
    return d;
}
/* Noktalardan geçen yumuşak eğri (Catmull-Rom -> kübik Bezier). */
function ttYumusak(k, kapali) {
    const n = k.length, al = i => kapali ? k[(i + n) % n] : k[Math.max(0, Math.min(n - 1, i))];
    let d = "M" + ttP(k[0]);
    for (let i = 0; i < (kapali ? n : n - 1); i++) { const p0 = al(i - 1), p1 = al(i), p2 = al(i + 1), p3 = al(i + 2);
        d += "C" + ttN(p1[0] + (p2[0] - p0[0]) / 6) + " " + ttN(p1[1] + (p2[1] - p0[1]) / 6) + " " + ttN(p2[0] - (p3[0] - p1[0]) / 6) + " " + ttN(p2[1] - (p3[1] - p1[1]) / 6) + " " + ttP(p2); }
    return d;
}
function ttElEgri(r, nk, sert, kapali, gecis) {
    let d = "";
    for (let i = 0; i < (gecis || 2); i++) { const sap = sert * (i ? 1.3 : 0.7); d += ttYumusak(nk.map(n => [n[0] + (r() - 0.5) * 2 * sap, n[1] + (r() - 0.5) * 2 * sap]), kapali); }
    return d;
}
/* Çokgenin içini «aci» eğimli, «aralik» aralıklı çizgilerle tarar: [[x1, y1, x2, y2], ...]. */
function ttTarama(cokgen, aci, aralik) {
    const c = Math.cos(-aci), s = Math.sin(-aci), d = cokgen.map(p => [p[0] * c - p[1] * s, p[0] * s + p[1] * c]), ys = d.map(p => p[1]), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys), cikti = [];
    aralik = Math.max(aralik, (y1 - y0) / 260);
    for (let y = y0 + aralik / 2; y < y1; y += aralik) {
        const xs = [];
        d.forEach((p, i) => { const q = d[(i + 1) % d.length]; if ((p[1] <= y && q[1] > y) || (q[1] <= y && p[1] > y)) xs.push(p[0] + (y - p[1]) * (q[0] - p[0]) / (q[1] - p[1])); });
        xs.sort((m, n) => m - n);
        for (let i = 0; i + 1 < xs.length; i += 2) cikti.push([xs[i] * c + y * s, -xs[i] * s + y * c, xs[i + 1] * c + y * s, -xs[i + 1] * s + y * c]);
    }
    return cikti;
}
/* ---- resimler ---- */
/* Tahtadaki bir resmin verisi ("data:" adresi). İlk istekte sunucudan alınır; gelince tahta yeniden çizilir. Veri bellekte
   durur: PNG / SVG / dosya dışa aktarımı da aynı veriyi kullanır. Kayıt: { durum: "yukleniyor" | "tamam" | "yok", veri }. */
const ttResimAnahtar = (id, tahta) => (tahta || (TT.acik ? TT.acik.id : "")) + ":" + id;
function ttResimAl(id) {
    const anahtar = ttResimAnahtar(id);
    let r = TT.resim[anahtar];
    if (r) return r;
    r = TT.resim[anahtar] = { durum: "yukleniyor", veri: "" };
    fetch(getWebAppBackendUrl("tasarim_gorsel") + "?tahta=" + encodeURIComponent(TT.acik ? TT.acik.id : "") + "&g=" + encodeURIComponent(id))
        .then(c => { if (!c.ok) throw new Error("yok"); return c.blob(); })
        .then(b => new Promise((coz, red) => { const o = new FileReader(); o.onload = () => coz(String(o.result)); o.onerror = red; o.readAsDataURL(b); }))
        .then(v => { if (!TT_RESIM_VERI.test(v)) throw new Error("tur"); r.veri = v; r.durum = "tamam"; }).catch(() => { r.durum = "yok"; })
        .then(() => { if (TT.acik) ttCizIste(); });
    return r;
}
/* Açık tahtadaki bütün resimler yüklenene kadar bekler (dışa aktarmadan önce; en çok 15 saniye). */
function ttResimlerHazir() {
    const idler = TT.acik ? TT.acik.ogeler.filter(o => o.tur === "resim").map(o => o.gorsel) : [];
    return new Promise(coz => { const bas = Date.now(), bak = () => { if (!TT.acik || idler.every(id => ttResimAl(id).durum !== "yukleniyor") || Date.now() - bas > 15000) coz(); else setTimeout(bak, 120); }; bak(); });
}
/* Resim verisini açık tahtaya yükler; sunucunun verdiği kimliği döner (aynı resim ikinci kez saklanmaz). */
function ttResimYukle(veri) {
    const tahta = TT.acik.id;
    return ttIstek("gorsel_ekle", { id: tahta, veri: veri }).then(j => {
        if (!j.tamam || !j.gorsel || !j.gorsel.id) throw new Error(j.hata || "Resim eklenemedi.");
        TT.resim[ttResimAnahtar(j.gorsel.id, tahta)] = { durum: "tamam", veri: veri };
        return j.gorsel.id;
    });
}
/* Öğelerdeki resimleri açık tahtaya AKTARIR (dosyadan ekleme, başka tahtadan yapıştırma): kaynak(kimlik) verisini verir;
   her resim yüklenir, öğe yeni kimliği alır. Verisi olmayan / yüklenemeyen resmin öğesi atılır. */
function ttResimleriAktar(ogeler, kaynak) {
    const harita = {};
    let zincir = Promise.resolve();
    Array.from(new Set(ogeler.filter(o => o.tur === "resim").map(o => o.gorsel))).forEach(id => { const v = kaynak(id);
        if (typeof v === "string" && TT_RESIM_VERI.test(v)) zincir = zincir.then(() => ttResimYukle(v)).then(yeni => { harita[id] = yeni; }).catch(() => { /* bu resim aktarılamadı */ }); });
    return zincir.then(() => ogeler.filter(o => o.tur !== "resim" || harita[o.gorsel]).map(o => { if (o.tur === "resim") o.gorsel = harita[o.gorsel]; return o; }));
}
/* Dosyadaki resmi tahtaya ekler. nokta: resmin ortası (yoksa görünen alanın ortası). arkaPlan: resim görünen alanı
   kaplayacak boyda, EN ARKAYA ve KİLİTLİ eklenir (tahtanın arka planı olur; tek tıkla seçilip kilidi açılabilir). */
function ttResimEkle(dosya, nokta, arkaPlan) {
    if (!dosya || !TT.acik || TT.surum) return Promise.resolve(false);
    const hata = m => { TT.hata = m; ttHataYaz(); return false; }, tahta = TT.acik.id;
    if (!TT_RESIM_TUR.test(dosya.type || "")) return Promise.resolve(hata("Bu dosya resim değil ya da türü desteklenmiyor (PNG, JPEG, GIF, WebP eklenebilir)."));
    if (dosya.size > TT.sinir.gorsel_boyut) return Promise.resolve(hata("Resim çok büyük (en çok " + Math.round(TT.sinir.gorsel_boyut / 1048576) + " MB)."));
    if (TT.acik.ogeler.length >= TT.sinir.oge) return Promise.resolve(hata("Bir tahtada en çok " + ftBinlik(TT.sinir.oge) + " öğe olabilir."));
    return new Promise((coz, red) => { const o = new FileReader(); o.onload = () => coz(String(o.result)); o.onerror = () => red(new Error("Resim okunamadı.")); o.readAsDataURL(dosya); })
        .then(veri => new Promise((coz, red) => { const r = new Image(); r.onload = () => coz([veri, r.naturalWidth || 200, r.naturalHeight || 150]); r.onerror = () => red(new Error("Resim okunamadı.")); r.src = veri; }))
        .then(c => ttResimYukle(c[0]).then(id => [id, c[1], c[2]]))
        .then(c => {
            if (!TT.acik || TT.acik.id !== tahta) return false;
            const alan = ttEl(".tt-alan"), g = TT.acik.gorunum, ge = (alan ? alan.clientWidth : 800) / g.z, gy = (alan ? alan.clientHeight : 500) / g.z;
            const k = arkaPlan ? Math.max(ge / c[1], gy / c[2]) : Math.min(1, 480 / c[1], 360 / c[2]), en = Math.max(8, c[1] * k), yuk = Math.max(8, c[2] * k);
            const m = nokta && !arkaPlan ? [nokta.x, nokta.y] : [-g.x / g.z + ge / 2, -g.y / g.z + gy / 2];
            const o = { id: ttKimlik(), tur: "resim", renk: "siyah", x: ttYuvarla(m[0] - en / 2), y: ttYuvarla(m[1] - yuk / 2), g: ttYuvarla(en), h: ttYuvarla(yuk), gorsel: c[0] };
            TT.hata = ""; ttHataYaz();
            if (!arkaPlan) return ttEkle([o]);
            o.kilit = true;
            ttIslemBas(); TT.acik.ogeler.unshift(o); TT.secili = []; ttDegisti(); ttCiz();
            return true;
        }).catch(e => hata(e && e.message ? e.message : "Resim eklenemedi."));
}
/* Panodaki resim (ekran görüntüsü gibi) Ctrl+V ile tahtaya eklenir. (Tahtada kopyalanmış öğe varsa Ctrl+V onu yapıştırır.) */
document.addEventListener("paste", e => {
    if (!TT.acik || TT.yazi || acikSayfa() !== "tasarim" || ttTusDisi(e.target)) return;
    const f = Array.from((e.clipboardData && e.clipboardData.files) || []).find(x => TT_RESIM_TUR.test(x.type || ""));
    if (!f) return;
    e.preventDefault();
    ttResimEkle(f);
});
const ttIcinde = (p, c) => { let ic = false; for (let i = 0, j = c.length - 1; i < c.length; j = i++) { if ((c[i][1] > p[1]) !== (c[j][1] > p[1]) && p[0] < (c[j][0] - c[i][0]) * (p[1] - c[i][1]) / (c[j][1] - c[i][1]) + c[i][0]) ic = !ic; } return ic; };
/* ---- çizim ---- */
const ttCizgiOz = (o, renk) => { const oz = { fill: "none", stroke: renk, "stroke-width": o.kalin, "stroke-linecap": "round", "stroke-linejoin": "round" };
    if (o.cizgi === "kesik") oz["stroke-dasharray"] = (o.kalin * 4 + 2) + " " + (o.kalin * 3 + 3); else if (o.cizgi === "nokta") oz["stroke-dasharray"] = "0.1 " + (o.kalin * 2.5 + 2.5);
    return oz; };
/* Şeklin içindeki yazının ortası ve en çok genişliği: [x, y, en]. */
function ttIcKutu(o) {
    const cx = o.x + o.g / 2, cy = o.y + o.h / 2;
    if (o.tur === "elips" || o.tur === "karo") return [cx, cy, o.g * 0.68];
    if (o.tur === "ucgen") return [cx, o.y + o.h * 0.66, o.g * 0.5];
    if (o.tur === "altigen") return [cx, cy, o.g * 0.72];
    if (o.tur === "yildiz") return [cx, o.y + o.h * 0.553, o.g * 0.36];              /* yıldızın GÖVDESİ (iç beşgen); merkezi kutunun ortasının biraz altındadır */
    if (o.tur === "balon") return [cx, o.y + (o.h - ttBalonKuyruk(o)) / 2, o.g - 16];
    if (o.tur === "bulut") return [cx, cy + o.h * 0.03, o.g * 0.6];
    if (o.tur === "paralel") return [cx, cy, o.g * 0.66];
    if (o.tur === "silindir") return [cx, cy + Math.min(o.h * 0.16, o.g * 0.22, 26) / 2, o.g - 16];
    return [cx, cy, o.g - (o.tur === "not" ? 22 : 16)];
}
/* Şeklin içini tarama / çapraz tarama / nokta ile doldurur (düz dolgu gövde yolunun kendi rengidir). */
function ttDolguCiz(g, o, geo, C, r) {
    const taban = o.zemin || o.renk, renk = taban[0] === "#" ? taban : ttKaris(C[taban] || C.siyah, C.yuzey, 0.72), aralik = Math.max(6, o.kalin * 3.5);
    let d = "";
    if (o.dolgu_tur === "nokta") {
        const xs = geo.cokgen.map(p => p[0]), ys = geo.cokgen.map(p => p[1]), x0 = Math.min.apply(null, xs), y0 = Math.min.apply(null, ys), x1 = Math.max.apply(null, xs), y1 = Math.max.apply(null, ys);
        const adim = Math.max(aralik + 2, Math.sqrt((x1 - x0) * (y1 - y0) / 1500)), yari = Math.max(1, o.kalin * 0.55);
        for (let y = y0 + adim / 2, sira = 0; y < y1; y += adim, sira++) for (let x = x0 + (sira % 2 ? adim : adim / 2); x < x1; x += adim) {
            const p = o.tarz ? [x + (r() - 0.5) * 2, y + (r() - 0.5) * 2] : [x, y];
            if (ttIcinde(p, geo.cokgen)) d += "M" + ttN(p[0] - yari) + " " + ttN(p[1]) + "a" + yari + " " + yari + " 0 1 0 " + (2 * yari) + " 0a" + yari + " " + yari + " 0 1 0 " + (-2 * yari) + " 0";
        }
        if (d) g.appendChild(ttSvg("path", { d: d, fill: renk, stroke: "none", "pointer-events": "none", "class": "tt-dolgu-ic" }));
        return;
    }
    (o.dolgu_tur === "capraz" ? [-Math.PI / 4, Math.PI / 4] : [-Math.PI / 4]).forEach(aci => ttTarama(geo.cokgen, aci, aralik).forEach(s => {
        if (o.tarz) { const j = () => (r() - 0.5) * 1.8, p = [s[0] + j(), s[1] + j()], q = [s[2] + j(), s[3] + j()]; d += "M" + ttP(p) + ttElKavis(r, p, q, 0.9); }
        else d += "M" + ttN(s[0]) + " " + ttN(s[1]) + "L" + ttN(s[2]) + " " + ttN(s[3]);
    }));
    if (d) g.appendChild(ttSvg("path", { d: d, fill: "none", stroke: renk, "stroke-width": Math.max(1, o.kalin * 0.55), "stroke-linecap": "round", "pointer-events": "none", "class": "tt-dolgu-ic" }));
}
/* Ok ucu: p ucun değdiği nokta, yon okun baktığı yön (birim vektör). */
function ttUcCiz(g, tur, p, yon, o, renk, r, sert) {
    if (tur === "yok") return;
    const u = 8 + o.kalin * 2.5, nx = -yon[1], ny = yon[0], geri = (m, yan) => [p[0] - yon[0] * m + nx * yan, p[1] - yon[1] * m + ny * yan], nokta = l => l.map(q => ttN(q[0]) + "," + ttN(q[1])).join(" ");
    const dolu = { fill: renk, stroke: renk, "stroke-width": 1, "stroke-linejoin": "round", "class": "tt-uc tt-uc-" + tur };
    if (tur === "ok") g.appendChild(ttSvg("polygon", Object.assign({ points: nokta([p, geri(u, u * 0.45), geri(u, -u * 0.45)]) }, dolu)));
    else if (tur === "karo") g.appendChild(ttSvg("polygon", Object.assign({ points: nokta([p, geri(u * 0.6, u * 0.4), geri(u * 1.2, 0), geri(u * 0.6, -u * 0.4)]) }, dolu)));
    else if (tur === "nokta") { const m = geri(u * 0.38, 0); g.appendChild(ttSvg("circle", Object.assign({ cx: ttN(m[0]), cy: ttN(m[1]), r: ttN(u * 0.38) }, dolu))); }
    else { const l = tur === "cubuk" ? [[geri(0, u * 0.62), geri(0, -u * 0.62)]] : [[p, geri(u * 1.15, u * 0.52)], [p, geri(u * 1.15, -u * 0.52)]];
        g.appendChild(ttSvg("path", { d: l.map(c => o.tarz ? ttElCizgi(r, c[0], c[1], sert * 0.5, 2) : "M" + ttP(c[0]) + "L" + ttP(c[1])).join(""), fill: "none", stroke: renk, "stroke-width": o.kalin, "stroke-linecap": "round", "stroke-linejoin": "round", "class": "tt-uc tt-uc-" + tur })); }
}
function ttOgeCiz(o, C, soluk) {
    const g = ttSvg("g", { "data-id": o.id, "class": "tt-oge tt-" + o.tur + (soluk ? " tt-soluk" : "") + (o.kilit ? " tt-kilitli" : "") }), renk = ttRenkAl(C, o.renk);
    const r = ttRasgele(o.tohum || 7), sert = o.tarz === 2 ? 1.8 : 1, gecis = o.cizgi ? 1 : 2, yazilir = !(TT.yazi && TT.yazi.id === o.id);
    if (o.opak && o.opak < 100) g.setAttribute("opacity", o.opak / 100);
    const yaziEkle = (satirlar, x, y, boy, capa, zeminli) => {
        const t = ttSvg("text", { x: ttN(x), y: ttN(y), "font-size": boy, "text-anchor": capa, fill: renk, "class": "tt-metin", "font-family": ttAile(o.yt, C.aile), "font-weight": ttAgirlik(o.yt) });
        /* (yazı tipi STİL olarak da yazılır: sayfadaki genel yazı tipi kuralı öznitelikten baskındır ve her satıra (tspan) AYRICA uygulanır;
           stil yazılmazsa seçilen tip ekranda uygulanmaz, satırlar ölçülenden geniş çizilir) */
        t.style.fontFamily = ttAile(o.yt, C.aile); t.style.fontWeight = ttAgirlik(o.yt);
        satirlar.forEach((s_, i) => { const ts = ttSvg("tspan", { x: ttN(x), dy: i ? boy * 1.3 : 0 }); ts.style.fontFamily = "inherit"; ts.textContent = s_ || " "; t.appendChild(ts); });
        if (zeminli) { const en = Math.max.apply(null, satirlar.map(s_ => ttGenislik(s_, boy, o.yt))) + 10;
            g.appendChild(ttSvg("rect", { x: ttN(x - en / 2), y: ttN(y - boy), width: ttN(en), height: ttN(satirlar.length * boy * 1.3 + 4), fill: C.zemin, "class": "tt-metin-zemin" })); }
        g.appendChild(t);
    };
    if (o.tur === "cerceve") {
        /* çerçeve: yuvarlak köşeli bölüm (yeni çerçeve kesik çizgiyle gelir; panelden değişir); adı sol üst köşenin ÜSTÜNDE. İçi tıklamaya
           geçirgendir: yalnız kenarı ve adı öğeyi seçer (içinde çizilebilsin, alan seçilebilsin). */
        const q = Math.min(10, o.g / 2, o.h / 2), yol = "M" + ttN(o.x + q) + " " + ttN(o.y) + "H" + ttN(o.x + o.g - q) + "Q" + ttN(o.x + o.g) + " " + ttN(o.y) + " " + ttN(o.x + o.g) + " " + ttN(o.y + q) + "V" + ttN(o.y + o.h - q) + "Q" + ttN(o.x + o.g) + " " + ttN(o.y + o.h) + " " + ttN(o.x + o.g - q) + " " + ttN(o.y + o.h)
            + "H" + ttN(o.x + q) + "Q" + ttN(o.x) + " " + ttN(o.y + o.h) + " " + ttN(o.x) + " " + ttN(o.y + o.h - q) + "V" + ttN(o.y + q) + "Q" + ttN(o.x) + " " + ttN(o.y) + " " + ttN(o.x + q) + " " + ttN(o.y) + "Z";
        g.appendChild(ttSvg("path", { d: yol, fill: renk, "fill-opacity": 0.035, stroke: "none", "pointer-events": "none", "class": "tt-cerceve-ic" }));
        g.appendChild(ttSvg("path", { d: yol, fill: "none", stroke: "transparent", "stroke-width": Math.max(14, o.kalin + 10), "pointer-events": "stroke", "class": "tt-govde" }));
        g.appendChild(ttSvg("path", Object.assign({ d: yol, "class": "tt-kenar" }, ttCizgiOz(o, renk))));
        if (o.metin && yazilir) { const ad = String(o.metin).split("\n")[0], en = ttGenislik(ad, 14, o.yt) + 12;
            g.appendChild(ttSvg("rect", { x: ttN(o.x), y: ttN(o.y - 24), width: ttN(en), height: 22, fill: "transparent", "pointer-events": "all", "class": "tt-cerceve-ad-alan" }));
            yaziEkle([ad], o.x + 6, o.y - 8, 14, "start", false);
            const t_ = g.querySelector("text"); if (t_) { t_.classList.add("tt-cerceve-ad"); t_.style.fontWeight = "700"; } }
    } else if (ttSekilMi(o)) {
        const geo = ttSekilGeo(o), cx = o.x + o.g / 2, cy = o.y + o.h / 2;
        if (o.aci) g.setAttribute("transform", "rotate(" + ttN(o.aci * 180 / Math.PI) + " " + ttN(cx) + " " + ttN(cy) + ")");
        /* düz dolgu: hazır renkte zemin renginin AÇIK tonu (yazı okunur kalsın; sarıda daha canlı: yapışkan not sarısı), serbest renkte rengin KENDİSİ.
           Zemin alanı olmayan eski öğede çizgi renginin açığı. (Açık ton, tahtanın zeminine göre değil TEMANIN yüzey rengine göre
           hesaplanır: tahta koyu bir renge boyansa da yapışkan not sarı kalır.) */
        const duz = o.dolgu && !o.dolgu_tur ? (o.zemin ? (o.zemin[0] === "#" ? o.zemin : o.zemin === "beyaz" ? C.beyaz : o.zemin === "sari" ? ttKaris(C.sariZemin, C.yuzey, 0.55) : ttKaris(C[o.zemin] || renk, C.yuzey, 0.3)) : ttKaris(renk, C.yuzey, 0.16)) : "transparent";
        g.appendChild(ttSvg("path", { d: geo.yol, fill: duz, stroke: "none", "pointer-events": "all", "class": "tt-govde" }));
        if (o.dolgu && o.dolgu_tur) ttDolguCiz(g, o, geo, C, r);
        let d;
        if (!o.tarz) d = geo.yol + geo.ek;
        else if (o.tur === "elips") d = ttElEgri(r, ttElipsNokta(cx, cy, o.g / 2, o.h / 2, Math.max(10, Math.min(18, Math.round((o.g + o.h) / 40))), r() * 6.28), sert * 0.9, true, gecis);
        else if (o.tur === "silindir") { const ry = geo.ry, rx = o.g / 2;
            d = ttElEgri(r, ttElipsNokta(cx, o.y + ry, rx, ry, 12, r() * 6.28), sert * 0.7, true, gecis) + ttElCizgi(r, [o.x, o.y + ry], [o.x, o.y + o.h - ry], sert, gecis) + ttElCizgi(r, [o.x + o.g, o.y + ry], [o.x + o.g, o.y + o.h - ry], sert, gecis)
              + ttElEgri(r, ttElipsNokta(cx, o.y + o.h - ry, rx, ry, 8, 0, Math.PI), sert * 0.7, false, gecis); }
        else if (o.tur === "bulut") { d = "";                 /* her kabarcık ayrı bir yay: aradaki girintiler keskin kalır */
            for (let i = 0; i < geo.cokgen.length; i += TT_BULUT_ORNEK) d += ttElEgri(r, [0, 2, 4, 6, 8].map(j => geo.cokgen[(i + j) % geo.cokgen.length]), sert * 0.6, false, gecis); }
        else { d = ttElCokgen(r, geo.nk, sert, ttKoseYari(o), gecis);
            if (o.tur === "not") { const k = Math.min(18, o.g * 0.3, o.h * 0.3); d += ttElCizgi(r, [o.x + o.g - k, o.y], [o.x + o.g - k, o.y + k], sert * 0.6, 1) + ttElCizgi(r, [o.x + o.g - k, o.y + k], [o.x + o.g, o.y + k], sert * 0.6, 1); } }
        g.appendChild(ttSvg("path", Object.assign({ d: d, "class": "tt-kenar" }, ttCizgiOz(o, renk))));
        if (o.metin && yazilir) {
            const boy = ttYaziBoy(o), ic = ttIcKutu(o), en = Math.max(20, ic[2]), satirlar = ttSar(o.metin, boy, en, o.yt);
            yaziEkle(satirlar, o.hiza === "sol" ? ic[0] - en / 2 : o.hiza === "sag" ? ic[0] + en / 2 : ic[0], ic[1] - (satirlar.length - 1) * boy * 0.65 + boy * 0.35, boy, o.hiza === "sol" ? "start" : o.hiza === "sag" ? "end" : "middle", false);
        }
    } else if (o.tur === "resim") {
        /* resim: verisi sunucudan bir kez alınır (ttResimAl); gelene kadar / bulunamazsa kesik çerçeveli yer tutucu */
        const kayit = ttResimAl(o.gorsel);
        if (o.aci) g.setAttribute("transform", "rotate(" + ttN(o.aci * 180 / Math.PI) + " " + ttN(o.x + o.g / 2) + " " + ttN(o.y + o.h / 2) + ")");
        g.appendChild(ttSvg("rect", { x: ttN(o.x), y: ttN(o.y), width: ttN(o.g), height: ttN(o.h), fill: kayit.durum === "tamam" ? "transparent" : ttKaris(C.gri, C.zemin, 0.1), stroke: kayit.durum === "tamam" ? "none" : C.gri,
            "stroke-width": 1.5, "stroke-dasharray": "6 5", "pointer-events": "all", "class": "tt-govde" }));
        if (kayit.durum === "tamam" && o.kirp) {
            /* KIRPILMIŞ resim: kutu, resmin görünen bölümünü gösterir. Resmin TAMAMI kutunun dışına taşacak boyda çizilir ve iç içe
               bir çizim alanıyla kırpılır (özgün resim değişmez). Kırpma kipinde tamamı soluk olarak da görünür. */
            const f = ttKirpTam(o);
            if (TT.kirpMod === o.id && !soluk) g.appendChild(ttSvg("image", { href: kayit.veri, x: ttN(f[0]), y: ttN(f[1]), width: ttN(f[2]), height: ttN(f[3]), preserveAspectRatio: "none", opacity: 0.3, "pointer-events": "none", "class": "tt-resim-tam" }));
            const ic = ttSvg("svg", { x: ttN(o.x), y: ttN(o.y), width: ttN(o.g), height: ttN(o.h), viewBox: ttN(o.x) + " " + ttN(o.y) + " " + ttN(o.g) + " " + ttN(o.h), preserveAspectRatio: "none", "pointer-events": "none", "class": "tt-resim-kirp" });
            ic.appendChild(ttSvg("image", { href: kayit.veri, x: ttN(f[0]), y: ttN(f[1]), width: ttN(f[2]), height: ttN(f[3]), preserveAspectRatio: "none", "class": "tt-resim-ic" }));
            g.appendChild(ic);
        } else if (kayit.durum === "tamam") g.appendChild(ttSvg("image", { href: kayit.veri, x: ttN(o.x), y: ttN(o.y), width: ttN(o.g), height: ttN(o.h), preserveAspectRatio: "none", "pointer-events": "none", "class": "tt-resim-ic" }));
        else { const t = ttSvg("text", { x: ttN(o.x + o.g / 2), y: ttN(o.y + o.h / 2 + 5), "font-size": 14, "text-anchor": "middle", fill: C.gri, "class": "tt-metin tt-resim-durum", "font-family": ttAile("", C.aile), "font-weight": 600 });
            t.textContent = kayit.durum === "yok" ? "Resim bulunamadı" : "Resim yükleniyor"; g.appendChild(t); }
    } else if (o.tur === "yazi") {
        const k = ttKutu(o);
        if (o.aci) g.setAttribute("transform", "rotate(" + ttN(o.aci * 180 / Math.PI) + " " + ttN(k[0] + k[2] / 2) + " " + ttN(k[1] + k[3] / 2) + ")");
        g.appendChild(ttSvg("rect", { x: ttN(k[0]), y: ttN(k[1]), width: ttN(k[2]), height: ttN(k[3]), fill: "transparent", "pointer-events": "all", "class": "tt-govde" }));
        if (yazilir) yaziEkle(ttYaziSatirlari(o), o.hiza === "orta" ? o.x + k[2] / 2 : o.hiza === "sag" ? o.x + k[2] : o.x, o.y + o.boy, o.boy, o.hiza === "orta" ? "middle" : o.hiza === "sag" ? "end" : "start", false);
    } else if (o.tur === "kalem") {
        const n = o.noktalar;
        let d = "M" + ttP(n[0]);
        if (n.length < 3) d += "L" + ttP(n[n.length - 1]);
        else { for (let i = 1; i < n.length - 1; i++) d += "Q" + ttP(n[i]) + " " + ttP([(n[i][0] + n[i + 1][0]) / 2, (n[i][1] + n[i + 1][1]) / 2]); d += "L" + ttP(n[n.length - 1]); }
        g.appendChild(ttSvg("path", { d: d, fill: "none", stroke: "transparent", "stroke-width": Math.max(14, o.kalin + 10), "pointer-events": "stroke", "class": "tt-govde" }));
        g.appendChild(ttSvg("path", Object.assign({ d: d, "class": "tt-kenar" }, ttCizgiOz(o, renk))));
    } else {
        const c = ttCizgiGeo(o), ub = ttUc(o, "bas"), us = ttUc(o, "son"), u = 8 + o.kalin * 2.5, kis = t => Math.min(t === "ok" ? u * 0.8 : t === "karo" ? u * 1.1 : t === "nokta" ? u * 0.38 : 0, c.boy / 3);
        const a = [c.a[0] - c.tb[0] * kis(ub), c.a[1] - c.tb[1] * kis(ub)], b = [c.b[0] - c.ts[0] * kis(us), c.b[1] - c.ts[1] * kis(us)];
        let duz, el = "";
        if (c.cok) { const nk = [a].concat(c.cok.slice(1, -1), [b]);
            if (c.yumusak) { duz = ttYumusak(nk, false); el = ttElEgri(r, nk, sert, false, gecis); }
            else { duz = "M" + nk.map(ttP).join("L"); for (let i = 0; i < nk.length - 1; i++) el += ttElCizgi(r, nk[i], nk[i + 1], sert, gecis); } }
        else if (c.k) { duz = "M" + ttP(a) + "Q" + ttP(c.k) + " " + ttP(b);
            for (let i = 0; i < gecis; i++) { const sap = sert * (i ? 1.4 : 0.8), j = p => [p[0] + (r() - 0.5) * 2 * sap, p[1] + (r() - 0.5) * 2 * sap]; el += "M" + ttP(j(a)) + "Q" + ttP(j(c.k)) + " " + ttP(j(b)); } }
        else if (c.nk) { const nk = [a, c.nk[1], c.nk[2], b], q = Math.min(8, Math.hypot(nk[1][0] - nk[0][0], nk[1][1] - nk[0][1]) / 2, Math.hypot(nk[2][0] - nk[1][0], nk[2][1] - nk[1][1]) / 2, Math.hypot(nk[3][0] - nk[2][0], nk[3][1] - nk[2][1]) / 2);
            const yak = (p, h) => { const l = Math.hypot(h[0] - p[0], h[1] - p[1]) || 1; return [p[0] + (h[0] - p[0]) * q / l, p[1] + (h[1] - p[1]) * q / l]; };
            duz = "M" + ttP(a) + "L" + ttP(yak(nk[1], a)) + "Q" + ttP(nk[1]) + " " + ttP(yak(nk[1], nk[2])) + "L" + ttP(yak(nk[2], nk[1])) + "Q" + ttP(nk[2]) + " " + ttP(yak(nk[2], b)) + "L" + ttP(b);
            for (let i = 0; i < 3; i++) el += ttElCizgi(r, nk[i], nk[i + 1], sert, gecis); }
        else { duz = "M" + ttP(a) + "L" + ttP(b); el = ttElCizgi(r, a, b, sert, gecis); }
        g.appendChild(ttSvg("path", { d: duz, fill: "none", stroke: "transparent", "stroke-width": Math.max(14, o.kalin + 10), "pointer-events": "stroke", "class": "tt-govde" }));
        g.appendChild(ttSvg("path", Object.assign({ d: o.tarz ? el : duz, "class": "tt-kenar" }, ttCizgiOz(o, renk))));
        ttUcCiz(g, ub, c.a, c.tb, o, renk, r, sert);
        ttUcCiz(g, us, c.b, c.ts, o, renk, r, sert);
        if (o.metin && yazilir) yaziEkle(String(o.metin).split("\n"), c.orta[0], c.orta[1] + 4, 14, "middle", true);
    }
    if (o.bag && !soluk) {                              /* bağlantı rozeti: öğenin sağ üst köşesinde; tıklanınca bağlantı açılır */
        const k = ttKutu(o), x = k[0] + k[2] + 4, y = k[1] - 4, rozet = ttSvg("g", { "class": "tt-bag-rozet", "data-bag": o.bag });
        rozet.appendChild(ttSvg("circle", { cx: ttN(x), cy: ttN(y), r: 9, fill: C.yuzey, stroke: C.secim, "stroke-width": 1.5 }));
        rozet.appendChild(ttSvg("path", { d: "M" + ttN(x - 3.5) + " " + ttN(y + 3.5) + "l7 -7m-5 0h5v5", fill: "none", stroke: C.secim, "stroke-width": 1.6, "stroke-linecap": "round", "stroke-linejoin": "round" }));
        const baslik = ttSvg("title"); baslik.textContent = ttBagAdi(o.bag); rozet.appendChild(baslik);
        g.appendChild(rozet);
    }
    const yr = !soluk && TT.yorumSay ? TT.yorumSay[o.id] || 0 : 0;
    if (yr) {                                           /* yorum rozeti: şeklin sol üst köşesinde, açık yorum zinciri sayısı; tıklanınca yorumlar açılır */
        const k = ttKutu(o), x = k[0] - 4, y = k[1] - 4, rozet = ttSvg("g", { "class": "tt-yorum-rozet", "data-yorum": o.id });
        rozet.appendChild(ttSvg("path", { d: "M" + ttN(x - 10) + " " + ttN(y - 9) + "h20a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-12l-5 5v-5h-3a2 2 0 0 1-2-2v-12a2 2 0 0 1 2-2z", fill: C.secim, stroke: C.yuzey, "stroke-width": 1.5, "stroke-linejoin": "round" }));
        const t = ttSvg("text", { x: ttN(x), y: ttN(y + 3), "font-size": 11, "font-weight": 800, "text-anchor": "middle", fill: C.yuzey, "pointer-events": "none" }); t.textContent = yr > 9 ? "9+" : String(yr); rozet.appendChild(t);
        const baslik = ttSvg("title"); baslik.textContent = ftBinlik(yr) + " açık yorum; okumak için tıklayın"; rozet.appendChild(baslik);
        g.appendChild(rozet);
    }
    return g;
}
const ttDonmeYaz = (el, aci, m) => { if (aci) el.setAttribute("transform", "rotate(" + ttN(aci * 180 / Math.PI) + " " + ttN(m[0]) + " " + ttN(m[1]) + ")"); };
/* Seçim: her seçili öğeye kesik çerçeve; tek şekilde 8 boyut tutamağı ve döndürme tutamağı, tek ok / çizgide uç ve kavis
   tutamakları; öbür durumlarda (çoklu seçim, kalem, yazı) seçimin bütününe ölçek ve döndürme tutamakları. */
function ttSecimCiz(dunya, C, g) {
    const sec = ttSecililer();
    if (!sec.length) return;
    const kal = 1.5 / g.z, tut = 9 / g.z, p = 5 / g.z, tek = sec.length === 1 ? sec[0] : null, kesik = (5 / g.z) + " " + (4 / g.z);
    sec.forEach(o => { if (tek && ttCizgiMi(o)) return;       /* tek ok / çizgide çerçeve yok: uç tutamakları yeter */
        const k = ttKutu(o), c = ttSvg("rect", { x: k[0] - p, y: k[1] - p, width: k[2] + 2 * p, height: k[3] + 2 * p, fill: "none", stroke: o.kilit ? C.gri : C.secim, "stroke-width": kal, "stroke-dasharray": kesik, "class": "tt-secim", "pointer-events": "none" });
        ttDonmeYaz(c, o.aci, [k[0] + k[2] / 2, k[1] + k[3] / 2]);
        dunya.appendChild(c); });
    if (TT.yazi || sec.some(o => o.kilit)) return;
    const tg = ttSvg("g", { "class": "tt-tutamaklar" });
    const koy = (ad, x, y, yuvarlak) => tg.appendChild(yuvarlak ? ttSvg("circle", { cx: x, cy: y, r: tut / 2, fill: C.yuzey, stroke: C.secim, "stroke-width": kal, "class": "tt-tutamak tt-tut-" + ad, "data-tut": ad })
        : ttSvg("rect", { x: x - tut / 2, y: y - tut / 2, width: tut, height: tut, rx: tut / 5, fill: C.yuzey, stroke: C.secim, "stroke-width": kal, "class": "tt-tutamak tt-tut-" + ad, "data-tut": ad }));
    const donme = (cx, ust) => { tg.appendChild(ttSvg("line", { x1: cx, y1: ust - p, x2: cx, y2: ust - p - 18 / g.z, stroke: C.secim, "stroke-width": kal, "pointer-events": "none" })); koy("don", cx, ust - p - 18 / g.z - tut / 2, true); };
    if (tek && ttCizgiMi(tek)) { const c = ttCizgiGeo(tek);
        koy("bas", c.a[0], c.a[1], true); koy("son", c.b[0], c.b[1], true);
        /* KIRIK çizgi: her köşede sürüklenen tutamak; her parçanın ortasında yeni köşe ekleyen küçük tutamak */
        if (c.cok) { tek.ara.forEach((n, i) => koy("ara" + i, n[0], n[1], true).classList.add("tt-tut-ara"));
            if (tek.ara.length < TT_ARA_EN_COK) for (let i = 0; i < c.cok.length - 1; i++) { const q = c.cok[i], w = c.cok[i + 1];
                if (Math.hypot(w[0] - q[0], w[1] - q[1]) * g.z > 44) { const y_ = koy("yeni" + i, (q[0] + w[0]) / 2, (q[1] + w[1]) / 2, true); y_.classList.add("tt-tut-yeni"); y_.setAttribute("r", tut / 3.2); } } }
        else if (!c.nk && c.boy * g.z > 40) koy("kavis", c.orta[0], c.orta[1], true); }
    else if (tek && ttKutuluMu(tek)) { const o = tek, x0 = o.x - p, y0 = o.y - p, x1 = o.x + o.g + p, y1 = o.y + o.h + p, xm = (x0 + x1) / 2, ym = (y0 + y1) / 2;
        ttDonmeYaz(tg, o.aci, ttMerkez(o));
        if (o.g * g.z > 56) { koy("k", xm, y0); koy("g", xm, y1); }
        if (o.h * g.z > 56) { koy("b", x0, ym); koy("d", x1, ym); }
        koy("kb", x0, y0); koy("kd", x1, y0); koy("gb", x0, y1); koy("gd", x1, y1);
        if (o.tur !== "cerceve") donme(xm, y0);
        /* HIZLI BAĞLA: dört yandaki «+» o yöne, aynı biçimde, okla bağlı yeni şekil koyar (döndürülmüş şekilde yok) */
        if (ttSekilMi(o) && !o.aci && TT.arac === "sec" && !TT.surum && !TT.sunum && !TT.is) { const u = 26 / g.z, r = 8 / g.z, c = r * 0.55;
            const hb = (ad, x, y, ipucu) => { const gr = ttSvg("g", { "class": "tt-hb tt-hb-" + ad });
                gr.appendChild(ttSvg("circle", { cx: x, cy: y, r: r, fill: C.yuzey, stroke: C.secim, "stroke-width": kal, "data-tut": "hb-" + ad }));
                gr.appendChild(ttSvg("path", { d: "M" + ttN(x - c) + " " + ttN(y) + "H" + ttN(x + c) + "M" + ttN(x) + " " + ttN(y - c) + "V" + ttN(y + c), fill: "none", stroke: C.secim, "stroke-width": kal, "stroke-linecap": "round", "pointer-events": "none" }));
                const t = ttSvg("title"); t.textContent = ipucu + " bağlı şekil ekle"; gr.appendChild(t); tg.appendChild(gr); };
            hb("d", x1 + u, ym, "Sağa"); hb("b", x0 - u, ym, "Sola"); hb("g", xm, y1 + u, "Aşağıya"); hb("k", xm, y0 - u - 22 / g.z, "Yukarıya"); } }
    else { const k = tek ? ttKutu(tek) : ttSinir(sec), x0 = k[0] - p, y0 = k[1] - p, x1 = k[0] + k[2] + p, y1 = k[1] + k[3] + p;
        if (tek) ttDonmeYaz(tg, tek.aci, [k[0] + k[2] / 2, k[1] + k[3] / 2]);
        else tg.appendChild(ttSvg("rect", { x: x0, y: y0, width: x1 - x0, height: y1 - y0, fill: "none", stroke: C.secim, "stroke-width": kal, "class": "tt-secim-tum", "pointer-events": "none" }));
        if (sec.some(o => o.tur !== "yazi")) { koy("okb", x0, y0); koy("okd", x1, y0); koy("ogb", x0, y1); koy("ogd", x1, y1); }
        /* tek SERBEST YAZI: iki yanındaki tutamak yazının GENİŞLİĞİNİ belirler (yazı o genişliğe sarılır) */
        if (tek && tek.tur === "yazi") { koy("yb", x0, (y0 + y1) / 2); koy("yd", x1, (y0 + y1) / 2); }
        donme((x0 + x1) / 2, y0); }
    dunya.appendChild(tg);
}
function ttCiz() {
    TT.cizimBekliyor = false;
    const svg = ttEl(".tt-svg"), a = TT.acik, alan = ttEl(".tt-alan");
    if (!svg || !a || !alan) return;
    const g = a.gorunum;
    /* (şekle bağlı AÇIK yorum zincirleri: şeklin köşesinde rozet) */
    const yh = yrmHedef("tahta"), yl = yh && !TT.ortakAcik ? YRM.liste[yrmAnahtar("tahta", yh.sahip, yh.id)] : null;
    TT.yorumSay = {};
    if (yl) yl.forEach(v => { if (v.hedef && !v.ust && !v.cozuldu) TT.yorumSay[v.hedef] = (TT.yorumSay[v.hedef] || 0) + 1; });
    /* tahtanın zemini (hazır renk ya da serbest renk) ve deseni tahtayla birlikte kaydedilir (gorunum.zemin / gorunum.desen) */
    const zm = g.zemin || "";
    alan.dataset.zemin = zm[0] === "#" ? "ozel" : zm || "beyaz";
    alan.style.backgroundColor = zm[0] === "#" ? zm : "";
    alan.dataset.desen = g.desen || "";
    alan.style.setProperty("--tt-iz", (TT_IZGARA * g.z * (g.z < 0.45 ? 4 : g.z < 0.9 ? 2 : 1)) + "px");
    alan.style.backgroundPosition = g.x + "px " + g.y + "px";
    const C = ttRenkler();
    alan.style.setProperty("--tt-desen", ttParlak(C.zemin) < 0.5 ? "rgba(255,255,255,.3)" : "rgba(0,0,0,.2)");      /* desen, zeminin koyuluğuna göre açık ya da koyu çizilir */
    svg.textContent = "";
    const dunya = ttSvg("g", { "class": "tt-dunya", transform: "translate(" + g.x + "," + g.y + ") scale(" + g.z + ")" }), silinecek = TT.is && TT.is.tur === "sil" ? TT.is.idler : null;
    alan.classList.toggle("tt-onizleme", !!TT.surum);
    if (TT.surum) {                                      /* ÖNCEKİ SÜRÜMÜN ÖNİZLEMESİ: yalnız bakılır (kaydırma / yakınlaştırma); tahtanın çizimi değişmez */
        const yedek = a.ogeler;
        a.ogeler = TT.surum.ogeler;
        try { TT.surum.ogeler.forEach(o => dunya.appendChild(ttOgeCiz(o, C, false))); } finally { a.ogeler = yedek; }
        svg.appendChild(dunya);
        ttCubukYaz();
        return;
    }
    a.ogeler.forEach(o => { const el = ttOgeCiz(o, C, false); if (silinecek && silinecek.has(o.id)) el.classList.add("tt-silinecek"); dunya.appendChild(el); });
    /* dil modelinin önerisi: soluk ve kesik çizgili; tahtaya eklenene kadar öğe değildir */
    if (TT.oneri) { const yedek = a.ogeler; a.ogeler = yedek.concat(TT.oneri.ogeler); TT.oneri.ogeler.forEach(o => dunya.appendChild(ttOgeCiz(o, C, true))); a.ogeler = yedek; }
    ttSecimCiz(dunya, C, g);
    /* hizalama kılavuzları (taşırken): görünen alanı boydan boya geçen ince çizgiler */
    TT.kilavuz.forEach(k => { const x0 = -g.x / g.z, y0 = -g.y / g.z, x1 = (alan.clientWidth - g.x) / g.z, y1 = (alan.clientHeight - g.y) / g.z;
        if (k.ara) { const q = k.ara, u = 5 / g.z, yatay = q[1] === q[3];           /* eşit aralık: aralığı gösteren, uçları çentikli kısa çizgi */
            dunya.appendChild(ttSvg("path", { d: "M" + ttN(q[0]) + " " + ttN(q[1]) + "L" + ttN(q[2]) + " " + ttN(q[3]) + (yatay ? "M" + ttN(q[0]) + " " + ttN(q[1] - u) + "v" + ttN(2 * u) + "M" + ttN(q[2]) + " " + ttN(q[3] - u) + "v" + ttN(2 * u) : "M" + ttN(q[0] - u) + " " + ttN(q[1]) + "h" + ttN(2 * u) + "M" + ttN(q[2] - u) + " " + ttN(q[3]) + "h" + ttN(2 * u)),
                fill: "none", stroke: C.secim, "stroke-width": 1.5 / g.z, "class": "tt-kilavuz tt-kilavuz-ara", "pointer-events": "none" })); return; }
        dunya.appendChild(ttSvg("line", Object.assign(k.x !== undefined ? { x1: k.x, y1: y0, x2: k.x, y2: y1 } : { x1: x0, y1: k.y, x2: x1, y2: k.y }, { stroke: C.secim, "stroke-width": 1 / g.z, "stroke-dasharray": (4 / g.z) + " " + (3 / g.z), "class": "tt-kilavuz", "pointer-events": "none" }))); });
    if (TT.is && TT.is.tur === "alan" && TT.is.kutu) { const k = TT.is.kutu;
        dunya.appendChild(ttSvg("rect", { x: k[0], y: k[1], width: k[2], height: k[3], fill: ttKaris(C.secim, C.zemin, 0.08), "fill-opacity": 0.7, stroke: C.secim, "stroke-width": 1.5 / g.z, "class": "tt-alan-kutu", "pointer-events": "none" })); }
    svg.appendChild(dunya);
    ttCubukYaz();
    ttHaritaCiz();
}
const ttCizIste = () => { if (TT.cizimBekliyor) return; TT.cizimBekliyor = true; requestAnimationFrame(ttCiz); };
/* ---- geri al / yinele, değişiklik ---- */
const ttAni = () => JSON.stringify(TT.acik.ogeler);
const ttGecmiseYaz = ani => { TT.gecmis.push(ani); if (TT.gecmis.length > 100) TT.gecmis.shift(); TT.ileri = []; };
/* ---- KÜÇÜK HARİTA (menüden açılır; sağ altta): çizimin tamamı küçük kutularla, GÖRÜNEN ALAN kurumun kırmızısıyla çerçeveli.
   Haritaya basınca / sürükleyince görünüm oraya kayar. Büyük tahtada nerede olunduğunu gösterir; çizime dokunmaz. ---- */
const TT_HARITA = { g: 190, h: 124, pay: 30, enCok: 800 };
function ttHaritaCiz() {
    const kap = ttEl(".tt-ada-harita"), a = TT.acik, alan = ttEl(".tt-alan");
    if (!kap) return;
    kap.hidden = !TT.ayar.harita || !a || !alan || !!TT.sunum || !!TT.surum || !a.ogeler.length;
    if (kap.hidden) { kap.textContent = ""; TT.haritaVb = null; return; }
    const g = a.gorunum, gor = [-g.x / g.z, -g.y / g.z, alan.clientWidth / g.z, alan.clientHeight / g.z], s = ttSinir(a.ogeler), p = TT_HARITA.pay;
    const x0 = Math.min(s[0], gor[0]) - p, y0 = Math.min(s[1], gor[1]) - p, x1 = Math.max(s[0] + s[2], gor[0] + gor[2]) + p, y1 = Math.max(s[1] + s[3], gor[1] + gor[3]) + p;
    TT.haritaVb = [x0, y0, x1 - x0, y1 - y0];
    let svg = kap.querySelector("svg");
    if (!svg) { svg = ttSvg("svg", { "class": "tt-harita", width: TT_HARITA.g, height: TT_HARITA.h, role: "img", "aria-label": "Küçük harita: çizimin tamamı ve görünen alan" });
        const git = e => { const vb = TT.haritaVb, al = ttEl(".tt-alan"); if (!vb || !TT.acik || !al) return;
            const r = svg.getBoundingClientRect(), kat = Math.min(r.width / vb[2], r.height / vb[3]), bx = (r.width - vb[2] * kat) / 2, by = (r.height - vb[3] * kat) / 2, gg = TT.acik.gorunum;
            const wx = vb[0] + (e.clientX - r.left - bx) / kat, wy = vb[1] + (e.clientY - r.top - by) / kat;
            gg.x = al.clientWidth / 2 - wx * gg.z; gg.y = al.clientHeight / 2 - wy * gg.z; ttDegisti(true); ttCizIste(); };
        svg.addEventListener("pointerdown", e => { e.preventDefault(); try { svg.setPointerCapture(e.pointerId); } catch (h) { /* eski tarayıcı */ } TT.haritaSur = true; git(e); });
        svg.addEventListener("pointermove", e => { if (TT.haritaSur) git(e); });
        ["pointerup", "pointercancel"].forEach(o => svg.addEventListener(o, () => { TT.haritaSur = false; }));
        kap.appendChild(svg); }
    svg.setAttribute("viewBox", TT.haritaVb.map(ttN).join(" "));
    svg.textContent = "";
    a.ogeler.slice(0, TT_HARITA.enCok).forEach(o => { const k = ttDisKutu(o);
        svg.appendChild(ttSvg("rect", { x: ttN(k[0]), y: ttN(k[1]), width: ttN(Math.max(k[2], 2)), height: ttN(Math.max(k[3], 2)), "class": o.tur === "cerceve" ? "tt-harita-cerceve" : "tt-harita-oge" })); });
    svg.appendChild(ttSvg("rect", { x: ttN(gor[0]), y: ttN(gor[1]), width: ttN(gor[2]), height: ttN(gor[3]), "class": "tt-harita-gorunen" }));
}
function ttIslemBas() { ttGecmiseYaz(ttAni()); }
function ttDegisti(yalnizGorunum) {
    if (TT.sunum && yalnizGorunum) return;               /* (sunumdaki kaydırma / yakınlık tahtanın kayıtlı görünümünü değiştirmez) */
    if (!yalnizGorunum) ttOklariGuncelle();
    TT.kayit = "bekliyor";
    ttDurumYaz();
    clearTimeout(TT.zamanlayici);
    TT.zamanlayici = setTimeout(ttKaydet, yalnizGorunum ? 2500 : 1200);
}
function ttGeri(yon) {
    const kaynak = yon < 0 ? TT.gecmis : TT.ileri, hedef = yon < 0 ? TT.ileri : TT.gecmis;
    if (!kaynak.length || !TT.acik || TT.surum) return;
    hedef.push(ttAni());
    TT.acik.ogeler = JSON.parse(kaynak.pop());
    TT.secili = TT.secili.filter(id => ttOge(id));
    ttYaziKapat(false);
    ttDegisti();
    ttCiz();
}
/* ---- kayıt ---- */
/* zorla: «Kaydet» düğmesi / Ctrl+S. Değişiklik olmasa da istek gider: sunucu kaydın yerinde olduğunu doğrular. */
function ttKaydet(zorla) {
    clearTimeout(TT.zamanlayici);
    TT.zamanlayici = null;
    const a = TT.acik, ae = ttEl(".tt-ad");
    if (!a) return Promise.resolve();
    if (TT.suruyor) { TT.sonra = true; return TT.suruyor; }
    /* (sunum sürerken kayıt olursa tahtanın SUNUMDAN ÖNCEKİ görünümü yazılır; sunumdaki yakınlık kayda girmez) */
    const gorunum = TT.sunum ? Object.assign({}, a.gorunum, TT.sunum.eski) : a.gorunum;
    const ad = ae ? ae.value.replace(/\s+/g, " ").trim() : a.ad, id = a.id, gonderilen = ttAni(), gor = JSON.stringify(gorunum);
    if (!zorla && gonderilen === a.kayitliAni && gor === a.kayitliGor && (ad === a.ad || !ad)) { if (TT.kayit !== "hata") TT.kayit = "tamam"; ttDurumYaz(); return Promise.resolve(); }
    TT.kayit = "suruyor";
    ttDurumYaz();
    TT.suruyor = ttIstek("kaydet", { id: id, ad: ad || a.ad, ogeler: JSON.parse(gonderilen), gorunum: gorunum }).then(j => {
        TT.suruyor = null;
        const tekrar = TT.sonra;
        TT.sonra = false;
        if (!TT.acik || TT.acik.id !== id) { ttListeCiz(); return; }
        if (j.tamam) {
            a.kayitliAni = gonderilen; a.kayitliGor = gor; TT.kayitHata = "";
            if (j.kayit) { a.ad = j.kayit.ad || a.ad; a.zaman = j.kayit.zaman; const ae2 = ttEl(".tt-ad"); if (ae2 && document.activeElement !== ae2) ae2.value = a.ad;
                if (j.kayit.surumler) { a.surumler = j.kayit.surumler; ttSurumDugmeYaz(); if (TT.surumAcik && !TT.surum) ttSurumCiz(); } }
            TT.kayit = ttAni() !== gonderilen || JSON.stringify(TT.sunum ? Object.assign({}, a.gorunum, TT.sunum.eski) : a.gorunum) !== gor || tekrar ? "bekliyor" : "tamam";
        } else { TT.kayit = "hata"; TT.kayitHata = j.hata || ""; }
        ttDurumYaz();
        ttListeCiz();
        if (TT.kayit === "bekliyor") ttDegisti(ttAni() === gonderilen);
    });
    return TT.suruyor;
}
function ttBirak() {
    ttYaziKapat(true);
    if (TT.sunum) ttSunumKapat();
    if (TT.zamanlayici || TT.kayit === "bekliyor") return ttKaydet() || Promise.resolve();
    return TT.suruyor || Promise.resolve();
}
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden" && TT.acik) ttBirak(); });
if (temaBtn) temaBtn.addEventListener("click", () => setTimeout(() => { if (TT.acik) ttCiz(); }, 0));      /* görünüm değişince renkler yeniden okunur */
window.addEventListener("pagehide", () => { if (TT.acik) ttBirak(); });
function ttDurumYaz() {
    const c = ttEl(".tt-durum");
    if (!c) return;
    /* «Kaydedildi»nin yanında son kaydın SAATİ (sunucunun döndürdüğü kayıt zamanı; Notlar'daki gibi) */
    const zaman = TT.acik && TT.acik.zaman ? Number(TT.acik.zaman) : 0;
    let saat = "";
    try { saat = zaman ? new Date(zaman * 1000).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" }) : ""; } catch (e) { saat = ""; }
    const d = { tamam: ["Kaydedildi" + (saat ? " · " + saat : ""), "yesil", zaman ? "Son kayıt: " + gpTarih(zaman) : ""], bekliyor: ["Kaydediliyor", "gri", "Çizdikleriniz birazdan kaydedilecek"], suruyor: ["Kaydediliyor", "gri", ""],
                hata: ["Kaydedilemedi", "kirmizi", TT.kayitHata] }[TT.kayit] || ["", "gri", ""];
    c.className = "kts-cip tt-durum " + d[1];
    c.textContent = d[0];
    c.title = d[2];
    const y = ttEl(".tt-yeniden");
    if (y) y.hidden = TT.kayit !== "hata";
    const kd = ttEl(".tt-kaydet");
    if (kd) kd.disabled = TT.kayit === "suruyor";
}
/* ---- araç çubuğu ve biçim paneli ---- */
const ttAracKoy = arac => { ttYaziKapat(true); TT.arac = arac; if (arac !== "sec") TT.secili = []; TT.menu = null; ttMenuCiz(); ttCiz(); };
function ttCubukYaz() {
    const kok = document.getElementById("tt-kok");
    if (!kok || !TT.acik) return;
    if (TT.kirpMod && !(TT.secili.length === 1 && TT.secili[0] === TT.kirpMod)) TT.kirpMod = "";      /* (kırpılan resim seçili değilse kırpma kipi biter) */
    const sec = ttSecililer(), ek = TT_EK_SEKIL.find(x => x[0] === TT.arac) || (TT.arac === "cerceve" ? ["cerceve"] : null);
    kok.querySelectorAll(".tt-arac").forEach(b => { const s = b.dataset.arac === TT.arac || (b.dataset.arac === "diger" && !!ek); b.classList.toggle("secili", s); b.setAttribute("aria-pressed", s ? "true" : "false"); });
    const dg = ttEl(".tt-arac-diger");
    if (dg && dg.dataset.ikon !== (ek ? ek[0] : "sekiller")) { dg.dataset.ikon = ek ? ek[0] : "sekiller"; const eski = dg.querySelector(".tt-ikon"); if (eski) eski.replaceWith(ttIkon(dg.dataset.ikon)); }
    const kl = ttEl(".tt-arac-kilit");
    if (kl) { kl.classList.toggle("secili", !!TT.ayar.aracKilit); kl.setAttribute("aria-pressed", TT.ayar.aracKilit ? "true" : "false"); }
    const ac = (sinif, acik) => { const b = ttEl(sinif); if (b) b.disabled = !acik; };
    ac(".tt-geri-al", TT.gecmis.length > 0 && !TT.surum); ac(".tt-yinele", TT.ileri.length > 0 && !TT.surum);
    const y = ttEl(".tt-yakin");
    if (y) y.textContent = "%" + Math.round(TT.acik.gorunum.z * 100);
    const say = ttEl(".tt-oge-sayi");
    if (say) say.textContent = ftBinlik(TT.acik.ogeler.length) + " öğe" + (sec.length ? " · " + ftBinlik(sec.length) + " seçili" : "");
    const alan = ttEl(".tt-alan");
    if (alan) { alan.dataset.arac = TT.bosluk ? "el" : TT.arac; alan.classList.toggle("tt-kayiyor", !!(TT.is && TT.is.tur === "kaydir")); }
    ttDmKapsamYaz();
    const govde = ttEl(".tt-govde");
    if (govde) govde.classList.toggle("tt-genis", !!TT.ayar.genis);
    const lb = ttEl(".tt-liste-btn");
    if (lb) { lb.setAttribute("aria-pressed", TT.ayar.genis ? "false" : "true"); lb.classList.toggle("secili", !TT.ayar.genis); }
    ttPanelCiz();
}
const ttAlanUyar = (alan, o) => alan === "opak" ? true : alan === "renk" ? o.tur !== "resim" : alan === "kalin" || alan === "cizgi" ? o.tur !== "yazi" && o.tur !== "resim" : alan === "tarz" ? ttSekilMi(o) || ttCizgiMi(o)
    : alan === "zemin" || alan === "dolgu_tur" || alan === "kose" ? ttSekilMi(o) : alan === "yt" || alan === "boy" || alan === "hiza" ? ttSekilMi(o) || o.tur === "yazi" : ttCizgiMi(o);
const ttAlanOku = (o, alan) => alan === "zemin" ? (o.dolgu ? o.zemin || o.renk : "") : alan === "tarz" ? o.tarz || 0 : alan === "opak" ? o.opak || 100 : alan === "boy" ? ttYaziBoy(o) : alan === "hiza" ? o.hiza || (o.tur === "yazi" ? "sol" : "orta")
    : alan === "uc_bas" ? ttUc(o, "bas") : alan === "uc_son" ? ttUc(o, "son") : alan === "egri" && o.ara && o.ara.length ? (o.egri === "egri" ? "egri" : "kirik") : alan === "renk" || alan === "kalin" ? o[alan] : o[alan] || "";
function ttAlanYaz(o, alan, deger) {
    if (alan === "zemin") { if (deger) { o.dolgu = true; o.zemin = deger; } else { o.dolgu = false; delete o.zemin; } }
    else if (alan === "hiza") { const v = (ttSekilMi(o) ? deger === "orta" : deger === "sol") ? "" : deger; if (v) o.hiza = v; else delete o.hiza; }
    else if (alan === "egri") {
        /* «Kırık»: çizgiye bir köşe eklenir (ortasında, yana doğru); köşesi olan çizgide «Eğri» köşelerden geçen eğri yapar;
           «Düz» ve «Dirsekli» köşeleri kaldırır. */
        if (deger === "kirik") { delete o.egri; delete o.kavis;
            if (!(o.ara && o.ara.length)) { const u = ttOkUclari(o), ex = u[1][0] - u[0][0], ey = u[1][1] - u[0][1], boy = Math.hypot(ex, ey) || 1, sap = Math.max(16, Math.min(60, boy * 0.2));
                o.ara = [[ttYuvarla((u[0][0] + u[1][0]) / 2 - ey / boy * sap), ttYuvarla((u[0][1] + u[1][1]) / 2 + ex / boy * sap)]]; } }
        else if (deger === "egri" && o.ara && o.ara.length) { o.egri = "egri"; delete o.kavis; }
        else { delete o.ara; if (deger) o.egri = deger; else delete o.egri;
            if (deger === "egri") { if (!o.kavis) o.kavis = ttYuvarla(Math.max(20, Math.hypot(o.x2 - o.x1, o.y2 - o.y1) * 0.2)); } else delete o.kavis; } }
    else if (alan === "opak") { if (deger >= 100) delete o.opak; else o.opak = deger; }
    else if (alan === "renk" || alan === "kalin" || alan === "boy" || alan === "uc_bas" || alan === "uc_son") o[alan] = deger;
    else if (deger) o[alan] = deger; else delete o[alan];
    if (o.tarz && !o.tohum) o.tohum = ttTohum();
    if (alan === "boy" || alan === "yt") ttMetneSigdir(o);      /* yazı büyüdüyse şekil de uzar */
}
/* Biçim seçimi: seçili öğelere uygulanır ve yeni çizilecek öğelerin ayarı olur. birlesik: sürgü sürüklenirken tek geri alma adımı. */
function ttBicim(alan, deger, birlesik) {
    if (!(alan === "egri" && deger === "kirik")) TT.bicim[alan] = deger;      /* («Kırık» yalnız var olan çizgiye uygulanır; yeni çizgilerin ayarı olmaz) */
    ttTercihYaz();
    const sec = ttSecililer().filter(o => !o.kilit && ttAlanUyar(alan, o));
    if (sec.length) { if (!birlesik) ttIslemBas(); sec.forEach(o => ttAlanYaz(o, alan, deger)); ttDegisti(); }
    ttCiz();
}
function ttPanelCiz(zorla) {
    const kap = ttEl(".tt-panel");
    if (!kap || !TT.acik) return;
    const sec = ttSecililer(), kilitli = sec.length > 0 && sec.some(o => o.kilit), arac = TT.arac;
    const turler = sec.length ? sec : arac === "sec" || arac === "el" || arac === "silgi" ? [] : [{ tur: arac }];
    const ani = JSON.stringify([arac, sec, TT.bicim, TT.bagAcik, TT.yazi ? 1 : 0, TT.ozelAcik, TT.ayar.panelKapali, TT.kirpMod]);
    if (!zorla && ani === TT.panelAni) return;
    const odak = document.activeElement;
    if (!zorla && odak && kap.contains(odak) && odak.tagName === "INPUT") return;      /* sürgü, renk ya da bağlantı kutusu kullanılırken panel yeniden kurulmaz */
    TT.panelAni = ani;
    kap.textContent = "";
    kap.hidden = !turler.length || !!TT.yazi;
    if (kap.hidden) return;
    /* PANEL BAŞLIĞI: panel daraltılabilir (altında kalan çizim görünsün, oraya çizilebilsin); tercih tarayıcıda saklanır */
    const pUst = elYap("div", "tt-panel-ust"), pDg = elYap("button", "tt-dg tt-panel-daralt");
    pDg.type = "button"; pDg.title = TT.ayar.panelKapali ? "Biçim panelini aç" : "Biçim panelini daralt (altındaki çizim görünsün)"; pDg.setAttribute("aria-label", pDg.title); pDg.setAttribute("aria-expanded", TT.ayar.panelKapali ? "false" : "true");
    pDg.appendChild(ttIkon(TT.ayar.panelKapali ? "sonraki" : "onceki"));
    pDg.onclick = () => { TT.ayar.panelKapali = !TT.ayar.panelKapali; ttTercihYaz(); ttPanelCiz(true); };
    pUst.append(elYap("span", "tt-panel-ad", "Biçim"), pDg);
    kap.appendChild(pUst);
    kap.classList.toggle("tt-panel-kapali", !!TT.ayar.panelKapali);
    if (TT.ayar.panelKapali) return;
    const varMi = f => turler.some(f), sekil = varMi(ttSekilMi), cizgi = varMi(ttCizgiMi), yazi = varMi(o => o.tur === "yazi"), yazili = sekil || yazi;
    const deger = alan => { const o = sec.find(x => ttAlanUyar(alan, x)); return o ? ttAlanOku(o, alan) : alan === "hiza" ? TT.bicim.hiza || (arac === "yazi" ? "sol" : "orta") : TT.bicim[alan]; };
    const bolum = (ad, sinif) => { const b = elYap("div", "tt-bolum " + (sinif || "")); b.appendChild(elYap("div", "tt-bolum-ad", ad)); const s = elYap("div", "tt-secenekler"); s.setAttribute("role", "group"); s.setAttribute("aria-label", ad); b.appendChild(s); kap.appendChild(b); return s; };
    const dugme = (kap_, icerik, sinif, ipucu, secili, tikla) => { const b = elYap("button", "tt-sc " + sinif + (secili ? " secili" : "")); b.type = "button"; b.title = ipucu; b.setAttribute("aria-label", ipucu);
        if (secili !== null) b.setAttribute("aria-pressed", secili ? "true" : "false");
        if (icerik) b.appendChild(typeof icerik === "string" ? document.createTextNode(icerik) : icerik);
        b.onclick = tikla; kap_.appendChild(b); return b; };
    const secenek = (ad, alan, sinif, liste) => { const s = bolum(ad), v = deger(alan); liste.forEach(x => { dugme(s, x[2], sinif, x[1], v === x[0], () => ttBicim(alan, x[0])).dataset.deger = x[0]; }); return s; };
    const renkDugme = (s, r, sinif, secili, tikla) => { const b = dugme(s, null, "tt-renk " + sinif, TT_RENK_AD[r] || r, secili, tikla); b.dataset.renk = r; b.style.setProperty("--tt-renk", "var(" + (TT_RENK_TOKEN[r] || "--metin") + ")"); return b; };
    if (kilitli) { dugme(bolum("İşlemler"), ttIkon("kilitacik"), "tt-kilit-ac", "Kilidi aç (Ctrl+Shift+L)", null, () => ttKilit(false)); return; }
    /* ÖZEL RENK: hazır renklerin sonundaki düğme bir form açar: renk seçici, #rrggbb yazısı, R / G / B sayıları ve son
       kullanılan özel renkler. Yazdıkça hemen uygulanır (tek geri alma adımı). */
    const ozelRenk = (s, alan, v) => {
        const ozel = typeof v === "string" && v[0] === "#", acik = TT.ozelAcik === alan;
        const b = dugme(s, null, "tt-renk tt-renk-ozel tt-ozelb-" + alan + (ozel ? " dolu" : ""), "Özel renk (RGB)", ozel, () => { TT.ozelAcik = acik ? "" : alan; ttPanelCiz(true); const g_ = ttEl(".tt-ozel-hex"); if (g_ && !acik) g_.focus(); });
        b.dataset.deger = "ozel"; b.setAttribute("aria-expanded", acik ? "true" : "false");
        if (ozel) b.style.setProperty("--tt-renk", v);
        if (!acik) return;
        const C = ttRenkler(), ilk = ozel ? v : v ? ttHex(C[v] || C.siyah) : "#ffffff", form = elYap("div", "tt-ozel-form tt-ozel-form-" + alan), giris = (tur, sinif, etiket) => { const g_ = document.createElement("input"); g_.type = tur; g_.className = sinif; g_.setAttribute("aria-label", etiket); g_.onkeydown = e => e.stopPropagation(); return g_; };
        const secici = giris("color", "tt-ozel-renk", "Renk seçici"), hex = giris("text", "tt-ozel-hex", "Renk kodu (#rrggbb)"), kym = [["R", "Kırmızı"], ["G", "Yeşil"], ["B", "Mavi"]].map(x => { const g_ = giris("number", "tt-ozel-sayi tt-ozel-" + x[0].toLowerCase(), x[1] + " (0 - 255)"); g_.min = 0; g_.max = 255; g_.step = 1; return g_; });
        hex.maxLength = 7; hex.spellcheck = false;
        const yaz = (h, kaynak) => { if (kaynak !== secici) secici.value = h; if (kaynak !== hex) hex.value = h; const l = ttRenkSayi(h); kym.forEach((g_, i) => { if (g_ !== kaynak) g_.value = l[i]; }); };
        const uygula = (h, kaynak) => { h = String(h).toLowerCase(); if (!TT_HEX.test(h)) return; yaz(h, kaynak);
            ttBicim(alan, h, !!form.dataset.suruyor); form.dataset.suruyor = "1"; form.dataset.son = h;
            s.querySelectorAll(".secili").forEach(x => { x.classList.remove("secili"); x.setAttribute("aria-pressed", "false"); });
            b.classList.add("secili", "dolu"); b.setAttribute("aria-pressed", "true"); b.style.setProperty("--tt-renk", h);
            if (alan === "zemin" && kaynak && kaynak !== secici && !kap.querySelector(".tt-dolgu-tur")) {      /* zemin ilk kez doldu: «Dolgu» bölümü açılsın (yazılan kutu odakta kalır) */
                const sinif = "." + kaynak.className.trim().split(/\s+/).join("."), yer = kaynak.type === "text" ? kaynak.selectionStart : null;
                ttOzelRenkEkle(h); ttPanelCiz(true);
                const yeni = kap.querySelector(".tt-ozel-form " + sinif);
                if (yeni) { yeni.focus(); if (yer !== null) yeni.setSelectionRange(yer, yer); }
            } };
        /* değişiklik bitince renk «son kullanılanlar»a girer; renk seçici kapandıysa panel yenilenir (ör. «Dolgu» bölümü açılır) */
        const bitti = e => { delete form.dataset.suruyor; if (form.dataset.son) ttOzelRenkEkle(form.dataset.son); if (e && e.target === secici) ttPanelCiz(true); };
        yaz(ilk, null);
        secici.oninput = () => uygula(secici.value, secici); secici.onchange = bitti;
        hex.oninput = () => { const h = (hex.value[0] === "#" ? "" : "#") + hex.value.trim(); hex.classList.toggle("hatali", !TT_HEX.test(h.toLowerCase())); uygula(h, hex); }; hex.onchange = bitti;
        kym.forEach(g_ => { g_.oninput = () => { const l = kym.map(x => Math.max(0, Math.min(255, Math.round(Number(x.value) || 0)))); uygula("#" + l.map(v_ => v_.toString(16).padStart(2, "0")).join(""), g_); }; g_.onchange = bitti; });
        const ust = elYap("div", "tt-ozel-satir"), alt = elYap("div", "tt-ozel-satir");
        ust.append(secici, hex);
        kym.forEach((g_, i) => { const e = elYap("label", "tt-ozel-etiket"); e.append(elYap("span", "", "RGB"[i]), g_); alt.appendChild(e); });
        form.append(ust, alt);
        if (TT.ozelRenkler.length) { const son = elYap("div", "tt-secenekler tt-ozel-son"); son.setAttribute("role", "group"); son.setAttribute("aria-label", "Son kullanılan özel renkler");
            TT.ozelRenkler.forEach(h => { const d_ = dugme(son, null, "tt-renk tt-ozel-eski", h, v === h, () => { ttBicim(alan, h); ttOzelRenkEkle(h); ttPanelCiz(true); }); d_.dataset.renk = h; d_.style.setProperty("--tt-renk", h); });
            form.appendChild(son); }
        s.parentNode.appendChild(form);
    };
    if (varMi(o => o.tur !== "resim")) {
        const cz = bolum("Çizgi Rengi"), cr = deger("renk");
        TT.sinir.renkler.forEach(r => renkDugme(cz, r, "tt-cizgi-renk", cr === r, () => ttBicim("renk", r)));
        ozelRenk(cz, "renk", cr);
    }
    if (sekil) {
        const zs = bolum("Zemin"), zr = deger("zemin");
        dugme(zs, ttOrnek([["rect", { x: 3.5, y: 3.5, width: 13, height: 13, rx: 2 }], ["path", { d: "M4.5 15.5l11-11" }]]), "tt-zemin tt-zemin-yok", "Zemin yok", !zr, () => ttBicim("zemin", "")).dataset.deger = "";
        TT.sinir.renkler.forEach(r => renkDugme(zs, r, "tt-zemin", zr === r, () => ttBicim("zemin", r)).dataset.deger = r);
        ozelRenk(zs, "zemin", zr);
        if (zr) secenek("Dolgu", "dolgu_tur", "tt-dolgu-tur", [["", "Düz dolgu", ttOrnek([["rect", { x: 3.5, y: 3.5, width: 13, height: 13, rx: 2, fill: "currentColor", "fill-opacity": 0.35 }]])],
            ["tarama", "Tarama", ttOrnek([["rect", { x: 3.5, y: 3.5, width: 13, height: 13, rx: 2 }], ["path", { d: "M4 10l6-6M4 15l11-11M9 16l7-7", "stroke-width": 1.1 }]])],
            ["capraz", "Çapraz tarama", ttOrnek([["rect", { x: 3.5, y: 3.5, width: 13, height: 13, rx: 2 }], ["path", { d: "M4 10l6-6M4 15l11-11M9 16l7-7M16 10l-6-6M16 15L5 4M11 16L4 9", "stroke-width": 1 }]])],
            ["nokta", "Nokta", ttOrnek([["rect", { x: 3.5, y: 3.5, width: 13, height: 13, rx: 2 }], ["path", { d: "M7 7h.01M10 7h.01M13 7h.01M7 10h.01M10 10h.01M13 10h.01M7 13h.01M10 13h.01M13 13h.01", "stroke-width": 1.8 }]])]]);
    }
    if (varMi(o => o.tur !== "yazi" && o.tur !== "resim")) {
        secenek("Kalınlık", "kalin", "tt-kalin", TT.sinir.kalinliklar.map(k => [k, ({ 1: "İnce", 2: "Orta", 4: "Kalın" }[k] || k) + " çizgi", ttOrnek([["path", { d: "M4 10h12", "stroke-width": k === 1 ? 1.2 : k === 2 ? 2.4 : 4.2 }]])]));
        secenek("Çizgi Türü", "cizgi", "tt-cizgi-tur", [["", "Düz çizgi", ttOrnek([["path", { d: "M3.5 10h13" }]])], ["kesik", "Kesik çizgi", ttOrnek([["path", { d: "M3.5 10h13", "stroke-dasharray": "3.4 2.6" }]])],
            ["nokta", "Noktalı çizgi", ttOrnek([["path", { d: "M3.5 10h13", "stroke-dasharray": "0.1 3.2", "stroke-width": 2 }]])]]);
    }
    if (sekil || cizgi) secenek("Tarz", "tarz", "tt-tarz", [[0, "Düz (cetvelle çizilmiş gibi)", ttOrnek([["path", { d: "M3.5 13L16.5 7" }]])], [1, "El çizimi", ttOrnek([["path", { d: "M3.5 13c2.5-3.2 4-.4 6.4-2.6S14 7.6 16.5 7" }]])],
        [2, "Karalama", ttOrnek([["path", { d: "M3.5 12.6c2-4.8 3.6.8 5.6-2.4s2.6 2.4 4.4-1.6 1.6-.4 3-1.6M3.8 13.4c2.2-3.4 3.8.2 6-2.6s3 .6 6.6-3.6", "stroke-width": 1.2 }]])]]);
    if (sec.length && sec.every(ttSekilMi)) { const ss = bolum("Şekil"), tek = sec.every(o => o.tur === sec[0].tur) ? sec[0].tur : "";       /* ŞEKLİ DEĞİŞTİR (yalnız seçim varken) */
        [["kutu", "Dikdörtgen"], ["karo", "Karar"], ["elips", "Elips"]].concat(TT_EK_SEKIL, [["not", "Yapışkan not"]]).forEach(x => { dugme(ss, ttIkon(x[0]), "tt-sekil-degis", "Şekli değiştir: " + x[1].split(" (")[0], tek === x[0], () => ttSekilDegistir(x[0])).dataset.deger = x[0]; }); }
    if (varMi(o => ttSekilMi(o) && o.tur !== "elips" && o.tur !== "silindir" && o.tur !== "bulut")) secenek("Köşe", "kose", "tt-kose", [["", "Yuvarlak köşe", ttOrnek([["path", { d: "M4 16V9a5 5 0 0 1 5-5h7" }]])], ["keskin", "Keskin köşe", ttOrnek([["path", { d: "M4 16V4h12" }]])]]);
    if (cizgi) {
        const ucAd = { yok: "Uç yok", ok: "Dolu ok ucu", acik: "Açık ok ucu", nokta: "Nokta uç", cubuk: "Çubuk uç", karo: "Karo uç" };
        [["Başlangıç Ucu", "uc_bas", "tt-uc-bas", true], ["Bitiş Ucu", "uc_son", "tt-uc-son", false]].forEach(u => { const s = bolum(u[0]), v = deger(u[1]);
            TT.sinir.uclar.forEach(t => { const b = dugme(s, ttUcOrnek(t), u[2], ucAd[t] || t, v === t, () => ttBicim(u[1], t)); b.dataset.deger = t; if (u[3]) b.classList.add("tt-ters"); }); });
        secenek("Ok Biçimi", "egri", "tt-egri", [["", "Düz", ttOrnek([["path", { d: "M4 15L16 5" }]])], ["egri", "Eğri", ttOrnek([["path", { d: "M4 15C5 7 11 5 16 5" }]])], ["dirsek", "Dirsekli", ttOrnek([["path", { d: "M4 15h6V5h6" }]])]]
            .concat(sec.some(o => ttCizgiMi(o) && !o.kilit) ? [["kirik", "Kırık (köşeli): köşeler sürüklenir, parçanın ortasındaki küçük tutamak yeni köşe ekler", ttOrnek([["path", { d: "M3.5 15L8 6l4.5 8L16.5 5" }]])]] : []));
    }
    if (yazili) {
        const ys = bolum("Yazı Tipi"), yv = deger("yt");
        [["", "Düz yazı", ""], ["el", "El yazısı", TT_EL_YAZI], ["kod", "Eş aralıklı yazı", TT_KOD_YAZI]].forEach(x => { const b = dugme(ys, "Aa", "tt-yt", x[1], yv === x[0], () => ttBicim("yt", x[0])); b.dataset.deger = x[0]; if (x[2]) b.style.fontFamily = x[2]; });
        const bs = bolum("Yazı Boyu"), bv = deger("boy");
        TT.sinir.yazi_boylari.forEach(n => { dugme(bs, String(n), "tt-boy", n + " punto yazı", bv === n, () => ttBicim("boy", n)).dataset.deger = n; });
        secenek("Hiza", "hiza", "tt-hiza", [["sol", "Sola hizala", ttIkon("hsolm")], ["orta", "Ortala", ttIkon("hortam")], ["sag", "Sağa hizala", ttIkon("hsagm")]]);
    }
    const os = bolum("Saydamlık", "tt-bolum-opak"), surgu = document.createElement("input"), oy = elYap("span", "tt-opak-deger", "%" + deger("opak"));
    surgu.type = "range"; surgu.min = 10; surgu.max = 100; surgu.step = 10; surgu.value = deger("opak"); surgu.className = "tt-opak"; surgu.setAttribute("aria-label", "Saydamlık (yüzde)");
    surgu.oninput = () => { const v = Number(surgu.value); oy.textContent = "%" + v; ttBicim("opak", v, !!surgu.dataset.suruyor); surgu.dataset.suruyor = "1"; };
    surgu.onchange = () => { delete surgu.dataset.suruyor; ttPanelCiz(true); };
    surgu.onkeydown = e => e.stopPropagation();
    os.append(surgu, oy);
    if (!sec.length) return;
    const ks = bolum("Katman");
    [["enarkaya", "En arkaya gönder (Ctrl+Shift+[)"], ["arkaya", "Bir arkaya gönder (Ctrl+[)"], ["one", "Bir öne getir (Ctrl+])"], ["enone", "En öne getir (Ctrl+Shift+])"]].forEach(x => dugme(ks, ttIkon(x[0]), "tt-kat-" + x[0], x[1], null, () => ttSira(x[0])));
    if (ttSecimParcalari().length === 1 && sec.filter(o => (ttSekilMi(o) || o.tur === "resim") && !o.kilit).length === 1 && TT.acik.ogeler.filter(o => ttSekilMi(o) || o.tur === "resim").length > 1) {
        const kb = bolum("Komşuya Uydur");
        dugme(kb, ttIkon("komsuhiza"), "tt-komsu-hiza", "En yakın şekille aynı hizaya getir (üstünde / altındaysa aynı sütuna, yanındaysa aynı satıra)", null, () => ttKomsuyaUydur("hiza"));
        dugme(kb, ttIkon("ayniboy"), "tt-komsu-boyut", "En yakın şekille aynı boyuta getir", null, () => ttKomsuyaUydur("boyut"));
    }
    if (ttSecimParcalari().length > 1) {
        const hs = bolum("Hizala");
        [["hsol", "Sola hizala"], ["hyorta", "Yatayda ortala"], ["hsag", "Sağa hizala"], ["hust", "Üste hizala"], ["hdorta", "Dikeyde ortala"], ["halt", "Alta hizala"]].forEach(x => dugme(hs, ttIkon(x[0]), "tt-hizala-" + x[0], x[1], null, () => ttHizala(x[0])));
        if (ttSecimParcalari().length > 2) [["dyatay", "Yatayda eşit aralıkla dağıt"], ["ddikey", "Dikeyde eşit aralıkla dağıt"]].forEach(x => dugme(hs, ttIkon(x[0]), "tt-dagit-" + x[0], x[1], null, () => ttDagit(x[0] === "dyatay")));
        if (sec.filter(o => (ttSekilMi(o) || o.tur === "resim") && !o.kilit).length > 1) { dugme(hs, ttIkon("ayniboy"), "tt-ayni-boyut", "Aynı boyut: hepsini İLK seçilen şeklin boyuna getir", null, ttAyniBoyut); dugme(hs, ttIkon("toparla"), "tt-toparla-secim", "Toparla: seçili şekillerde yakın boyları, hizaları ve aralıkları eşitle", null, ttToparla); }
        if (sec.filter(o => (ttSekilMi(o) || o.tur === "resim") && !o.kilit).length > 1) [["duzasagi", "Otomatik düzen: okları izleyerek yukarıdan aşağı yerleştir", false], ["duzsaga", "Otomatik düzen: okları izleyerek soldan sağa yerleştir", true]].forEach(x => dugme(hs, ttIkon(x[0]), "tt-duzen-" + x[0], x[1], null, () => ttOtomatikDuzen(x[2])));
    }
    const is_ = bolum("İşlemler"), gruplu = sec.some(o => o.grup);
    dugme(is_, ttIkon("cogalt"), "tt-cogalt", "Çoğalt (Ctrl+D)", null, ttCogalt);
    dugme(is_, ttIkon("cop"), "tt-sec-sil", "Sil (Delete)", null, ttSil);
    if (sec.length > 1 && !(gruplu && new Set(sec.map(o => o.grup || o.id)).size === 1)) dugme(is_, ttIkon("grupla"), "tt-grupla", "Grupla (Ctrl+G)", null, ttGrupla);
    if (gruplu) dugme(is_, ttIkon("coz"), "tt-grup-coz", "Grubu çöz (Ctrl+Shift+G)", null, ttGrupCoz);
    dugme(is_, ttIkon("kilit"), "tt-kilitle", "Kilitle (Ctrl+Shift+L)", null, () => ttKilit(true));
    if (sec.every(o => o.tur === "resim")) dugme(is_, ttIkon("arkaplan"), "tt-arkaya-kilitle", "Arka plan yap: en arkaya gönder ve kilitle", null, () => { ttSira("enarkaya"); ttKilit(true); });
    if (sec.length === 1 && sec[0].tur === "resim") {
        /* KIRPMA: basılıyken boyut tutamakları resmi kırpar; yeniden basınca (ya da Esc) biter */
        const kb = dugme(bolum("Kırpma"), "Kırp", "tt-kirp tt-yazili", "Kırpma kipi: tutamakları içeri çekerek resmi kırpın; bitirmek için yeniden basın ya da Esc", TT.kirpMod === sec[0].id, () => ttKirpAcKapat(sec[0].id));
        if (sec[0].kirp) dugme(kb.parentNode, "Sıfırla", "tt-kirp-sifirla tt-yazili", "Kırpmayı kaldır: resmin tamamı yeniden görünür", null, () => ttKirpSifirla(sec[0]));
    }
    dugme(is_, ttIkon("yatay"), "tt-cevir-yatay", "Yatay çevir (Shift+H)", null, () => ttCevir(true));
    dugme(is_, ttIkon("dikey"), "tt-cevir-dikey", "Dikey çevir (Shift+V)", null, () => ttCevir(false));
    if (sec.length === 1) {
        dugme(is_, ttIkon("bag"), "tt-bag-btn", "Bağlantı ekle / düzenle (Ctrl+K)", !!TT.bagAcik || !!sec[0].bag, () => { TT.bagAcik = !TT.bagAcik; ttPanelCiz(true); const g_ = ttEl(".tt-bag-giris"); if (g_) g_.focus(); });
        if (TT.bagAcik) {
            const satir = elYap("div", "tt-bag-satir"), giris = document.createElement("input"), o = sec[0];
            const ic = ttBagCoz(o.bag).tur !== "web" && !!o.bag;                   /* (iç bağlantı: adres kutusunda değil, altındaki çipte görünür) */
            giris.type = "url"; giris.className = "tt-bag-giris"; giris.value = ic ? "" : o.bag || ""; giris.maxLength = 2000; giris.placeholder = "https://"; giris.setAttribute("aria-label", "Öğenin bağlantısı");
            const uygula = () => { const v = giris.value.trim(), gecerli = /^https?:\/\/[^\s"'<>`]+$/i.test(v);
                giris.classList.toggle("hatali", !!v && !gecerli);
                if (!v && ttBagCoz(o.bag).tur !== "web") return;                    /* (kutu boş, bağlantı iç bağlantı: dokunulmaz) */
                if ((gecerli ? v : "") === (o.bag || "") || (v && !gecerli)) return;
                ttIslemBas(); if (gecerli) o.bag = v; else delete o.bag; ttDegisti(); ttCiz(); };
            giris.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); uygula(); giris.blur(); TT.bagAcik = !!giris.classList.contains("hatali"); ttPanelCiz(true); } else if (e.key === "Escape") { TT.bagAcik = false; giris.blur(); ttPanelCiz(true); } };
            giris.onblur = uygula;
            satir.appendChild(giris);
            if (o.bag) satir.appendChild(gpDugme("Aç", "tt-bag-ac", () => ttBagAc(o.bag), ic ? "Bağlantının gösterdiği yere git" : "Bağlantıyı yeni sekmede aç"));
            is_.parentNode.appendChild(satir);
            /* İÇ BAĞLANTI: öğe bir nota ya da başka bir tahtaya bağlanır (rozetine basınca oraya gidilir) */
            const icSatir = elYap("div", "tt-bag-ic"), bagla = v => { ttIslemBas(); if (v) o.bag = v; else delete o.bag; TT.bagListe = ""; ttDegisti(); ttCiz(); ttPanelCiz(true); };
            if (ic) { icSatir.append(elYap("span", "kts-cip mavi tt-bag-hedef", ttBagAdi(o.bag)), gpDugme("Kaldır", "tt-bag-kaldir", () => bagla(""), "Bağlantıyı kaldır")); }
            [["not", "Nota Bağla", "Bu öğeyi bir nota bağla"], ["tahta", "Tahtaya Bağla", "Bu öğeyi başka bir tahtaya bağla"]].forEach(x => { const b = gpDugme(x[1], "tt-bag-" + x[0] + "-btn", () => { TT.bagListe = TT.bagListe === x[0] ? "" : x[0];
                    if (TT.bagListe === "not" && !NT.yuklendi) { ntIstek("liste").then(() => { NT.yuklendi = true; if (TT.bagListe === "not") ttPanelCiz(true); }); } ttPanelCiz(true); }, x[2]);
                b.setAttribute("aria-pressed", TT.bagListe === x[0] ? "true" : "false"); icSatir.appendChild(b); });
            is_.parentNode.appendChild(icSatir);
            if (TT.bagListe) { const liste = elYap("div", "tt-bag-liste"), kayitlar = TT.bagListe === "not" ? NT.notlar : TT.tahtalar.filter(t => t.id !== TT.acik.id);
                if (TT.bagListe === "not" && !NT.yuklendi) liste.appendChild(elYap("span", "kts-cip mavi", "Notlar okunuyor"));
                else if (!kayitlar.length) liste.appendChild(elYap("span", "kts-cip gri", TT.bagListe === "not" ? "Not yok" : "Başka tahta yok"));
                else kayitlar.slice(0, 60).forEach(k => { const c = elYap("button", "gl-cip gl-cip-tik tt-bag-sec" + (o.bag === "amp:" + TT.bagListe + "/" + k.id ? " secili" : ""), k.ad); c.type = "button"; c.title = "«" + k.ad + "» " + (TT.bagListe === "not" ? "notuna" : "tahtasına") + " bağla";
                    c.onclick = () => bagla("amp:" + TT.bagListe + "/" + k.id); liste.appendChild(c); });
                is_.parentNode.appendChild(liste); }
        }
    }
}
/* Ok ucu seçeneğinin küçük örneği (uç sağda; başlangıç ucu için düğme CSS ile aynalanır). */
function ttUcOrnek(t) {
    return ttOrnek([["path", { d: "M3.5 10h" + (t === "ok" ? 8 : t === "karo" ? 6.5 : t === "nokta" ? 9 : 12.5) }]].concat(
        t === "ok" ? [["path", { d: "M16.5 10l-5.5-3.2v6.4z", fill: "currentColor" }]] : t === "acik" ? [["path", { d: "M11.5 6l4.5 4-4.5 4" }]] : t === "nokta" ? [["circle", { cx: 14.5, cy: 10, r: 2.2, fill: "currentColor" }]]
        : t === "cubuk" ? [["path", { d: "M16 6v8" }]] : t === "karo" ? [["path", { d: "M17 10l-3.5-2.6L10 10l3.5 2.6z", fill: "currentColor" }]] : []));
}
/* ---- seçili öğe işlemleri ---- */
const ttGrupUyeleri = o => o.grup ? TT.acik.ogeler.filter(x => x.grup === o.grup).map(x => x.id) : [o.id];
/* Seçimin birlikte hareket eden parçaları: bir grup tek parçadır; kilitli öğe ve bir şekle bağlı ok sayılmaz (ok şekli izler). */
function ttSecimParcalari() {
    const m = new Map();
    ttSecililer().forEach(o => { if (o.kilit || (ttCizgiMi(o) && (o.bas || o.son))) return; const k = o.grup || o.id; if (!m.has(k)) m.set(k, []); m.get(k).push(o); });
    return Array.from(m.values());
}
function ttSil() {
    const sil = new Set(ttSecililer().filter(o => !o.kilit).map(o => o.id));
    if (!sil.size) return;
    ttIslemBas();
    TT.acik.ogeler = TT.acik.ogeler.filter(o => !sil.has(o.id));
    TT.secili = TT.secili.filter(id => !sil.has(id));
    ttDegisti(); ttCiz();
}
function ttKopyalar(ogeler, dx, dy) {
    const harita = {}, grup = {};
    ogeler.forEach(o => { harita[o.id] = ttKimlik(); if (o.grup && !grup[o.grup]) grup[o.grup] = ttKimlik(); });
    return ogeler.map(o => { const k = ttKopya(o); k.id = harita[o.id]; delete k.kilit;
        if (k.grup) k.grup = grup[k.grup];
        if (ttCizgiMi(k)) { k.bas = harita[k.bas] || ""; k.son = harita[k.son] || ""; }
        ttOtele(k, dx, dy);
        return k; });
}
function ttEkle(ogeler) {
    if (TT.acik.ogeler.length + ogeler.length > TT.sinir.oge) { TT.hata = "Bir tahtada en çok " + ftBinlik(TT.sinir.oge) + " öğe olabilir."; ttHataYaz(); return false; }
    ttIslemBas();
    TT.acik.ogeler = TT.acik.ogeler.concat(ogeler);
    TT.secili = ogeler.map(o => o.id);
    TT.arac = "sec";
    ttDegisti(); ttCiz();
    const alan = ttEl(".tt-alan");
    if (alan) alan.focus({ preventScroll: true });
    return true;
}
function ttCogalt() { const sec = ttSecililer().filter(o => !o.kilit); if (sec.length) ttEkle(ttKopyalar(sec, 24, 24)); }
const ttKopyala = () => { const sec = ttSecililer(); if (sec.length) { TT.pano = JSON.stringify(sec); TT.panoTahta = TT.acik.id; } };
/* nokta verilirse (sağ tık) kopyalar o noktaya ortalanır; verilmezse biraz kaydırılarak eklenir. */
function ttYapistir(nokta) {
    if (!TT.pano) return;
    const l = JSON.parse(TT.pano), s = nokta ? ttSinir(l) : null, kop = ttKopyalar(l, s ? ttYuvarla(nokta.x - s[0] - s[2] / 2) : 24, s ? ttYuvarla(nokta.y - s[1] - s[3] / 2) : 24), kaynak = TT.panoTahta;
    /* başka tahtadan kopyalanan resim önce bu tahtaya aktarılır (resim dosyası tahtaya bağlıdır) */
    if (kaynak !== TT.acik.id && kop.some(o => o.tur === "resim")) ttResimleriAktar(kop, id => (TT.resim[ttResimAnahtar(id, kaynak)] || {}).veri).then(ogeler => { if (ogeler.length) ttEkle(ogeler); });
    else ttEkle(kop);
}
/* ---- ŞEKİL KİTAPLIĞI: kullanıcının kendi şekil grupları (sunucu: tasarim.kitaplik). Bütün tahtalarında kullanılır.
   Seçim kitaplığa adla kaydedilir; kitaplıktaki kayıt görünen alanın ortasına eklenir (yeni kimliklerle; oklar bağlı kalır). */
const ttKitaplikUygun = sec => sec.length > 0 && !sec.some(o => o.tur === "resim") && sec.length <= (TT.sinir.kitaplik_oge || 80);
function ttKitapligaKaydet(ad) {
    const sec = ttSecililer();
    if (!TT.acik || !ttKitaplikUygun(sec) || TT.kitapIs) return Promise.resolve(false);
    TT.kitapIs = true;
    return ttIstek("kitaplik_ekle", { id: TT.acik.id, ad: ad, ogeler: sec.map(ttKopya) }).then(j => {
        TT.kitapIs = false;
        if (j.tamam) { TT.hata = ""; if (TT.menu && TT.menu.tur === "sekil") { TT.menu.kitapAd = false; TT.menu.kitapHata = ""; } }
        else if (TT.menu && TT.menu.tur === "sekil") TT.menu.kitapHata = j.hata;
        else TT.hata = j.hata;
        ttHataYaz(); ttMenuCiz();
        return !!j.tamam;
    });
}
function ttKitapliktanSil(kayit) {
    return ttIstek("kitaplik_sil", { id: TT.acik.id, kayit: kayit }).then(j => { if (TT.menu && TT.menu.tur === "sekil") { TT.menu.kitapSil = null; TT.menu.kitapHata = j.tamam ? "" : j.hata; } ttMenuCiz(); return !!j.tamam; });
}
function ttKitapliktanEkle(k) {
    const alan = ttEl(".tt-alan"), g = TT.acik.gorunum, s = ttSinir(k.ogeler);
    if (!s || TT.surum) return false;
    const mx = ((alan ? alan.clientWidth : 800) / 2 - g.x) / g.z, my = ((alan ? alan.clientHeight : 500) / 2 - g.y) / g.z;
    const kop = ttKopyalar(k.ogeler, ttYuvarla(ttIzgara(mx - s[0] - s[2] / 2)), ttYuvarla(ttIzgara(my - s[1] - s[3] / 2)));
    kop.forEach(o => { if (o.tohum) o.tohum = ttTohum(); });
    return ttEkle(kop);
}
/* Kitaplık kaydının küçük resmi: öğeler tahtadaki çizimle aynı kodla çizilir, kutuya sığdırılır. */
function ttKitaplikResmi(k) {
    const s = ttSinir(k.ogeler) || [0, 0, 10, 10], bosluk = Math.max(4, Math.max(s[2], s[3]) * 0.06);
    const svg = ttSvg("svg", { viewBox: ttN(s[0] - bosluk) + " " + ttN(s[1] - bosluk) + " " + ttN(s[2] + 2 * bosluk) + " " + ttN(s[3] + 2 * bosluk), width: 46, height: 34, "class": "tt-kitap-resim", "aria-hidden": "true", focusable: "false", preserveAspectRatio: "xMidYMid meet" });
    const C = ttRenkler();
    k.ogeler.forEach(o => { try { svg.appendChild(ttOgeCiz(o, C, false)); } catch (e) { /* (çizilemeyen öğe küçük resimde atlanır) */ } });
    svg.querySelectorAll(".tt-bag-rozet, .tt-yorum-rozet").forEach(x => x.remove());
    return svg;
}
/* Katman sırası: "enone" / "enarkaya" en üste / en alta; "one" / "arkaya" bir sıra. (true / false: en üst / en alt.) */
function ttSira(mod) {
    const sec = new Set(ttSecililer().filter(o => !o.kilit).map(o => o.id)), l = TT.acik.ogeler, once = ttAni();
    if (!sec.size) return;
    if (mod === "enone" || mod === true) TT.acik.ogeler = l.filter(o => !sec.has(o.id)).concat(l.filter(o => sec.has(o.id)));
    else if (mod === "enarkaya" || mod === false) TT.acik.ogeler = l.filter(o => sec.has(o.id)).concat(l.filter(o => !sec.has(o.id)));
    else if (mod === "one") { for (let i = l.length - 2; i >= 0; i--) if (sec.has(l[i].id) && !sec.has(l[i + 1].id)) { const t = l[i]; l[i] = l[i + 1]; l[i + 1] = t; } }
    else { for (let i = 1; i < l.length; i++) if (sec.has(l[i].id) && !sec.has(l[i - 1].id)) { const t = l[i]; l[i] = l[i - 1]; l[i - 1] = t; } }
    if (ttAni() === once) return;
    ttGecmiseYaz(once);
    ttDegisti(); ttCiz();
}
function ttGrupla() {
    const sec = ttSecililer().filter(o => !o.kilit);
    if (sec.length < 2) return;
    ttIslemBas();
    const kimlik = ttKimlik();
    sec.forEach(o => { o.grup = kimlik; });
    ttDegisti(); ttCiz();
}
function ttGrupCoz() {
    const sec = ttSecililer().filter(o => o.grup && !o.kilit);
    if (!sec.length) return;
    ttIslemBas();
    sec.forEach(o => { delete o.grup; });
    ttDegisti(); ttCiz();
}
/* Kilitli öğe taşınmaz, boyutlanmaz, silinmez; tek tıklamayla seçilip kilidi açılabilir. */
function ttKilit(kilitle) {
    const sec = ttSecililer().filter(o => !!o.kilit !== kilitle);
    if (!sec.length) return;
    ttIslemBas();
    sec.forEach(o => { if (kilitle) o.kilit = true; else delete o.kilit; });
    if (kilitle) TT.secili = [];
    ttDegisti(); ttCiz();
}
function ttCevir(yatay) {
    const sec = ttSecililer().filter(o => !o.kilit), s = ttSinir(sec);
    if (!s) return;
    ttIslemBas();
    const cx = s[0] + s[2] / 2, cy = s[1] + s[3] / 2, ay = p => yatay ? [2 * cx - p[0], p[1]] : [p[0], 2 * cy - p[1]];
    sec.forEach(o => {
        if (ttCizgiMi(o)) { const a = ay([o.x1, o.y1]), b = ay([o.x2, o.y2]); o.x1 = ttYuvarla(a[0]); o.y1 = ttYuvarla(a[1]); o.x2 = ttYuvarla(b[0]); o.y2 = ttYuvarla(b[1]); if (o.kavis) o.kavis = -o.kavis; if (o.ara) o.ara = o.ara.map(n => ay(n).map(ttYuvarla)); }
        else if (o.tur === "kalem") o.noktalar = o.noktalar.map(n => ay(n).map(ttYuvarla));
        else { const k = ttKutu(o), m = ay([k[0] + k[2] / 2, k[1] + k[3] / 2]), a = ttAciDuzelt(-(o.aci || 0) + (!yatay && ttSekilMi(o) ? Math.PI : 0));
            o.x = ttYuvarla(m[0] - k[2] / 2); o.y = ttYuvarla(m[1] - k[3] / 2);
            if (a) o.aci = a; else delete o.aci; }
    });
    ttDegisti(); ttCiz();
}
/* ==================== HİZALAMA KOLAYLIĞI ====================
   TOPARLA (tek tık; hesap kodla, dil modeli yok): neredeyse aynı boyda olan şekiller AYNI boya, alt alta / yan yana duran
   (ortası yakın ya da izdüşümü örtüşen) şekiller AYNI hizaya, neredeyse eşit aralıklı olanlar EŞİT aralığa getirilir. Kapsam: seçimde en az iki şekil varsa
   onlar; yoksa tahtadaki bütün şekiller (kilitli, döndürülmüş ve gruplu şekiller hariç). Bilerek farklı çizilmiş olan
   (boyu / yeri belirgin farklı) şekle dokunulmaz. Tek adımda geri alınır. Döner: değişen şekil sayısı.
   KOMŞUYA UYDUR (tek şekil seçiliyken): en yakın şekille aynı hizaya / aynı boya getirir.
   AYNI BOYUT (birden çok şekil seçiliyken): hepsi İLK seçilen şeklin boyuna gelir.
   BOYUTLANDIRIRKEN YAKALAMA: çekilen kenar öteki şekillerin kenarına / ortasına, boy öteki şekillerin boyuna oturur. */
const ttToparlanir = o => (ttSekilMi(o) || o.tur === "resim") && !o.kilit && !o.aci && !o.grup;
function ttToparla() {
    if (!TT.acik || TT.surum) return 0;
    let dg = ttSecililer().filter(ttToparlanir);
    if (dg.length < 2) dg = TT.acik.ogeler.filter(ttToparlanir);
    if (dg.length < 2) { (TT.bilgi = "Toparlanacak en az iki şekil yok", ttBilgiYaz()); return 0; }
    const ani = o => [o.x, o.y, o.g, o.h].join(","), once = new Map(dg.map(o => [o.id, ani(o)])), ort = l => l.reduce((t, v) => t + v, 0) / l.length;
    /* küme: değere göre sıralı şekillerde, bir öncekine «tol»den yakın olanlar aynı kümededir (tek başına kalan küme sayılmaz) */
    const kumele = (deger, tol) => { const k = []; dg.slice().sort((a, b) => deger(a) - deger(b)).forEach(o => { const son = k[k.length - 1]; if (son && deger(o) - deger(son[son.length - 1]) <= tol(o, son[son.length - 1])) son.push(o); else k.push([o]); }); return k.filter(x => x.length > 1); };
    const ani0 = ttAni();                                  /* (bir şey değişirse geri alma noktası olur) */
    /* 1) BOY: genişliği / yüksekliği %15 içinde olanlar kümenin en büyüğüne gelir (ortası yerinde kalır) */
    let boyKume = 0;
    kumele(o => o.g, (a, b) => Math.max(a.g, b.g) * 0.15).forEach(k => { boyKume++; const g = ttYuvarla(Math.max.apply(null, k.map(o => o.g))); k.forEach(o => { o.x = ttYuvarla(o.x + (o.g - g) / 2); o.g = g; }); });
    kumele(o => o.h, (a, b) => Math.max(a.h, b.h) * 0.15).forEach(k => { boyKume++; const h = ttYuvarla(Math.max.apply(null, k.map(o => o.h))); k.forEach(o => { o.y = ttYuvarla(o.y + (o.h - h) / 2); o.h = h; }); });
    /* 2) HİZA: iki şekil AYNI SÜTUNDADIR, ortaları yakınsa (küçüğün eninin %35'i içinde) ya da ALT ALTA durup (dikeyde örtüşmeden)
       yatayda en az küçüğün eninin dörtte biri kadar örtüşüyorsa ve enleri BENZERSE (küçüğü büyüğünün en az %60'ı: büyük bir
       kutunun yanındaki küçük etiket bilerek öyle konmuş olabilir); satır için aynısı, eksenler yer değiştirerek. Birbirine
       bağlı şekiller bir kümedir; küme ortalarının ortalamasına hizalanır. Hizalama şekilleri ÜST ÜSTE bindirecekse (ör. geniş
       bir başlığın altında yan yana duran kutular) o küme geri alınır ve yalnız ortası yakın olanlar hizalanır. */
    const ortus = (a0, a1, b0, b1) => Math.min(a1, b1) - Math.max(a0, b0), carpisir = (p, q) => ortus(p.x, p.x + p.g, q.x, q.x + q.g) > 0.5 && ortus(p.y, p.y + p.h, q.y, q.y + q.h) > 0.5;
    const engel = TT.acik.ogeler.filter(q => (ttSekilMi(q) || q.tur === "resim"));
    const yakin = (p, q, yer, boy) => Math.abs(p[yer] + p[boy] / 2 - q[yer] - q[boy] / 2) <= Math.min(p[boy], q[boy]) * 0.35;
    const dizili = (p, q, yer, boy, oyer, oboy) => Math.min(p[boy], q[boy]) >= Math.max(p[boy], q[boy]) * 0.6 && ortus(p[oyer], p[oyer] + p[oboy], q[oyer], q[oyer] + q[oboy]) <= 0 && ortus(p[yer], p[yer] + p[boy], q[yer], q[yer] + q[boy]) >= Math.min(p[boy], q[boy]) * 0.25;
    const bagli = (liste, iliski) => { const ust = liste.map((_, n) => n), bul = n => ust[n] === n ? n : (ust[n] = bul(ust[n]));
        for (let n = 0; n < liste.length; n++) for (let m = n + 1; m < liste.length; m++) if (iliski(liste[n], liste[m])) ust[bul(n)] = bul(m);
        const k = {}; liste.forEach((o, n) => { (k[bul(n)] = k[bul(n)] || []).push(o); });
        return Object.keys(k).map(x => k[x]).filter(x => x.length > 1); };
    const hizala = (kume, yer, boy) => { const m = ort(kume.map(o => o[yer] + o[boy] / 2)), eski = kume.map(o => o[yer]), once_ = new Set();
        kume.forEach(o => engel.forEach(q => { if (q !== o && carpisir(o, q)) once_.add(o.id + "|" + q.id); }));
        kume.forEach(o => { o[yer] = ttYuvarla(m - o[boy] / 2); });
        if (!kume.some(o => engel.some(q => q !== o && carpisir(o, q) && !once_.has(o.id + "|" + q.id)))) return true;
        kume.forEach((o, n) => { o[yer] = eski[n]; }); return false; };
    let iliskili = 0;                                     /* (hizalanabilecek küme sayısı: mesaj buna göre yazılır) */
    const eksen = (yer, boy, oyer, oboy) => { const tamam = [];
        bagli(dg, (p, q) => yakin(p, q, yer, boy) || dizili(p, q, yer, boy, oyer, oboy)).forEach(k => { iliskili++;
            if (hizala(k, yer, boy)) tamam.push(k); else bagli(k, (p, q) => yakin(p, q, yer, boy)).forEach(k2 => { if (hizala(k2, yer, boy)) tamam.push(k2); }); });
        return tamam; };
    const sutunlar = eksen("x", "g", "y", "h"), satirlar = eksen("y", "h", "x", "g");
    /* (yalnız İKİ şekil varsa ve hiçbir ilişkileri yoksa: kullanıcı hizalansın diye bastı; baskın yöne göre aynı sütuna / satıra gelirler) */
    if (!iliskili && dg.length === 2) { const p = dg[0], q = dg[1], dikey = Math.abs(q.y + q.h / 2 - p.y - p.h / 2) >= Math.abs(q.x + q.g / 2 - p.x - p.g / 2); iliskili++; hizala(dg, dikey ? "x" : "y", dikey ? "g" : "h"); }
    /* 3) ARALIK: aynı sütundaki / satırdaki en az üç şeklin aralıkları birbirine yakınsa eşitlenir (ilk ve son yerinde kalır) */
    const esitle = (k, yer, boy) => { if (k.length < 3) return; const s_ = k.slice().sort((a, b) => a[yer] - b[yer]), ar = s_.slice(1).map((o, i) => o[yer] - s_[i][yer] - s_[i][boy]);
        if (Math.min.apply(null, ar) < 0 || Math.max.apply(null, ar) - Math.min.apply(null, ar) > Math.max(12, ort(ar) * 0.5)) return;
        const bosluk = ort(ar); let v = s_[0][yer] + s_[0][boy] + bosluk;
        for (let i = 1; i < s_.length - 1; i++) { s_[i][yer] = ttYuvarla(v); v += s_[i][boy] + bosluk; } };
    sutunlar.forEach(k => esitle(k, "y", "h")); satirlar.forEach(k => esitle(k, "x", "g"));
    dg.forEach(o => { if (ttSekilMi(o)) ttMetneSigdir(o); });
    const degisen = dg.filter(o => once.get(o.id) !== ani(o)).length;
    if (!degisen) { (TT.bilgi = iliskili || boyKume ? "Şekiller zaten hizalı" : "Birbirine yakın duran şekil yok. Hizalamak için şekilleri seçip soldaki «Hizala» düğmelerini kullanın", ttBilgiYaz()); return 0; }
    ttGecmiseYaz(ani0);
    ttOklariGuncelle(); ttDegisti(); ttCiz();
    TT.bilgi = ftBinlik(degisen) + " şekil toparlandı"; ttBilgiYaz();
    return degisen;
}
/* Bir şekle en yakın öteki şekil (kutuların arasındaki boşluğa göre; eşitse ortalarının uzaklığına göre). */
function ttKomsu(o) {
    let en = null, enUz = Infinity;
    TT.acik.ogeler.forEach(k => { if (k === o || !(ttSekilMi(k) || k.tur === "resim")) return;
        const bx = Math.max(0, Math.max(k.x - (o.x + o.g), o.x - (k.x + k.g))), by = Math.max(0, Math.max(k.y - (o.y + o.h), o.y - (k.y + k.h)));
        const uz = Math.hypot(bx, by) + Math.hypot(k.x + k.g / 2 - o.x - o.g / 2, k.y + k.h / 2 - o.y - o.h / 2) / 1000;
        if (uz < enUz) { enUz = uz; en = k; } });
    return en;
}
function ttKomsuyaUydur(mod) {
    const sec = ttSecililer().filter(x => (ttSekilMi(x) || x.tur === "resim") && !x.kilit);
    if (sec.length !== 1 || TT.surum) return;
    const o = sec[0], k = ttKomsu(o);
    if (!k) { (TT.bilgi = "Tahtada başka şekil yok", ttBilgiYaz()); return; }
    ttIslemBas();
    const cx = o.x + o.g / 2, cy = o.y + o.h / 2, kx = k.x + k.g / 2, ky = k.y + k.h / 2;
    if (mod === "boyut") { o.g = k.g; o.h = k.h; o.x = ttYuvarla(cx - o.g / 2); o.y = ttYuvarla(cy - o.h / 2); if (ttSekilMi(o)) ttMetneSigdir(o); }
    else if (Math.abs(ky - cy) >= Math.abs(kx - cx)) o.x = ttYuvarla(kx - o.g / 2);       /* komşu üstte / altta: aynı sütuna */
    else o.y = ttYuvarla(ky - o.h / 2);                                                     /* komşu yanda: aynı satıra */
    ttOklariGuncelle(); ttDegisti(); ttCiz();
}
function ttAyniBoyut() {
    const sec = ttSecililer().filter(x => (ttSekilMi(x) || x.tur === "resim") && !x.kilit);
    if (sec.length < 2 || TT.surum) return;
    ttIslemBas();
    const ilk = sec[0];
    sec.slice(1).forEach(o => { const cx = o.x + o.g / 2, cy = o.y + o.h / 2; o.g = ilk.g; o.h = ilk.h; o.x = ttYuvarla(cx - o.g / 2); o.y = ttYuvarla(cy - o.h / 2); if (ttSekilMi(o)) ttMetneSigdir(o); });
    ttOklariGuncelle(); ttDegisti(); ttCiz();
}
function ttHizala(mod) {
    const parcalar = ttSecimParcalari();
    if (parcalar.length < 2) return;
    const s = ttSinir([].concat.apply([], parcalar));
    ttIslemBas();
    parcalar.forEach(l => { const k = ttSinir(l);
        const dx = mod === "hsol" ? s[0] - k[0] : mod === "hyorta" ? s[0] + s[2] / 2 - k[0] - k[2] / 2 : mod === "hsag" ? s[0] + s[2] - k[0] - k[2] : 0;
        const dy = mod === "hust" ? s[1] - k[1] : mod === "hdorta" ? s[1] + s[3] / 2 - k[1] - k[3] / 2 : mod === "halt" ? s[1] + s[3] - k[1] - k[3] : 0;
        l.forEach(o => ttOtele(o, dx, dy)); });
    ttDegisti(); ttCiz();
}
function ttDagit(yatay) {
    const e = yatay ? 0 : 1, parcalar = ttSecimParcalari().map(l => ({ l: l, k: ttSinir(l) })).sort((a, b) => a.k[e] + a.k[e + 2] / 2 - b.k[e] - b.k[e + 2] / 2);
    if (parcalar.length < 3) return;
    const ilk = parcalar[0].k, son = parcalar[parcalar.length - 1].k, bosluk = (son[e] + son[e + 2] - ilk[e] - parcalar.reduce((t, p) => t + p.k[e + 2], 0)) / (parcalar.length - 1);
    ttIslemBas();
    let yer = ilk[e];
    parcalar.forEach(p => { const fark = yer - p.k[e]; p.l.forEach(o => ttOtele(o, yatay ? fark : 0, yatay ? 0 : fark)); yer += p.k[e + 2] + bosluk; });
    ttDegisti(); ttCiz();
}
/* ---- OTOMATİK DÜZEN: şekiller, aralarındaki OKLARA göre katmanlı akış düzenine yerleştirilir (hesap kodla; dil modeli yok).
   Kapsam : seçimde en az iki şekil varsa onlar; yoksa tahtadaki bütün şekiller (kilitli öğe ve çerçeve hariç).
   Katman : her şekil, kendisine ok gönderenlerin en derinindekinden bir sonraki katmana konur (en uzun yol); döngü varsa
            geri dönen ok katman hesabında sayılmaz. Katman içi sıra: komşu katmandaki bağlı şekillerin ortalamasına göre
            (çapraz geçen ok azalsın); ilk sıra şekillerin şimdiki yeridir.
   Yer    : yatay = false: katmanlar yukarıdan aşağı; true: soldan sağa. Birbirine bağlı olmayan kümeler yan yana, hiç oku
            olmayan şekiller ayrı bir ızgarada. Düzenin sol üst köşesi şekillerin şimdiki sol üst köşesidir.
   Öteki  : yazı, kalem, serbest ok yerinde kalır; şeklin grubundaki öteki öğeler şekille birlikte kayar; yerleştirilen iki
            şekil arasındaki okun KÖŞELERİ kalkar (eski yerlere göreydi). Tek adımda geri alınır. Döner: yerleşen şekil sayısı. */
function ttOtomatikDuzen(yatay) {
    if (!TT.acik || TT.surum) return 0;
    const uygun = o => (ttSekilMi(o) || o.tur === "resim") && !o.kilit;
    let dg = ttSecililer().filter(uygun);
    const hepsi = dg.length < 2;
    if (hepsi) dg = TT.acik.ogeler.filter(uygun);
    const n = dg.length;
    if (n < 2) return 0;
    const no = new Map(dg.map((o, i) => [o.id, i])), A = yatay ? 0 : 1, Y = 1 - A, yer = o => [o.x, o.y], boyut = o => [o.g, o.h];
    const kenar = [], oklar = [], gorulen = new Set();
    TT.acik.ogeler.forEach(o => { if (!ttCizgiMi(o) || !no.has(o.bas) || !no.has(o.son) || o.bas === o.son) return;
        oklar.push(o);
        const u = no.get(o.bas), v = no.get(o.son), anahtar = u + ":" + v;
        if (!gorulen.has(anahtar)) { gorulen.add(anahtar); kenar.push([u, v]); } });
    /* şimdiki yere göre sıra (akış ekseninde önce gelen, sonra yan eksen): düzen her çalışmada aynı çıkar */
    const sira = dg.map((o, i) => i).sort((a, b) => yer(dg[a])[A] - yer(dg[b])[A] || yer(dg[a])[Y] - yer(dg[b])[Y]);
    const cikis = dg.map(() => []), giris = dg.map(() => 0);
    kenar.forEach(k => { cikis[k[0]].push(k[1]); giris[k[1]]++; });
    /* döngü kırma: derinlemesine gezide «hâlâ gezilen» şekle dönen ok sayılmaz (yığınla: çok şekilde de taşmaz) */
    const durum = new Array(n).fill(0), ileri = dg.map(() => []), once = dg.map(() => []);
    const gez = kok_ => { const yigin = [[kok_, 0]]; durum[kok_] = 1;
        while (yigin.length) { const ust = yigin[yigin.length - 1], u = ust[0];
            if (ust[1] >= cikis[u].length) { durum[u] = 2; yigin.pop(); continue; }
            const v = cikis[u][ust[1]++];
            if (durum[v] === 1) continue;
            ileri[u].push(v); once[v].push(u);
            if (!durum[v]) { durum[v] = 1; yigin.push([v, 0]); } } };
    sira.forEach(i => { if (!giris[i] && !durum[i]) gez(i); });
    /* (döngüde başı olmayan küme: en çok ok GÖNDEREN, en az ok ALAN şekilden başlanır; eşitlikte şimdiki yeri önde olan) */
    sira.slice().sort((a, b) => (giris[a] - cikis[a].length) - (giris[b] - cikis[b].length)).forEach(i => { if (!durum[i]) gez(i); });
    /* katman: en uzun yol (ok sırasına göre) */
    const katman = new Array(n).fill(0), kalan = once.map(l => l.length), kuyruk = sira.filter(i => !kalan[i]);
    for (let q = 0; q < kuyruk.length; q++) { const u = kuyruk[q]; ileri[u].forEach(v => { katman[v] = Math.max(katman[v], katman[u] + 1); if (--kalan[v] === 0) kuyruk.push(v); }); }
    /* birbirine bağlı kümeler */
    const kume = new Array(n).fill(-1), kumeler = [];
    sira.forEach(i => { if (kume[i] >= 0) return; const k = kumeler.length, uye = [i]; kume[i] = k;
        for (let q = 0; q < uye.length; q++) ileri[uye[q]].concat(once[uye[q]]).forEach(v => { if (kume[v] < 0) { kume[v] = k; uye.push(v); } });
        kumeler.push(uye); });
    const ARA_KATMAN = 70, ARA_YAN = 44, ARA_KUME = 90;
    const s0 = ttSinir(dg), bas = [s0[0], s0[1]], hedef = new Array(n);
    let yanYer = 0;
    const tekler = [];
    kumeler.forEach(uye => {
        if (uye.length === 1) { tekler.push(uye[0]); return; }
        const kat = [];
        uye.forEach(i => { (kat[katman[i]] = kat[katman[i]] || []).push(i); });
        const katlar = kat.filter(Boolean), konum = new Array(n).fill(0);
        katlar.forEach(l => l.sort((a, b) => yer(dg[a])[Y] - yer(dg[b])[Y]).forEach((i, j) => { konum[i] = j; }));
        const ort = (i, komsu) => komsu[i].length ? komsu[i].reduce((t, v) => t + konum[v], 0) / komsu[i].length : konum[i];
        for (let tur = 0; tur < 4; tur++) {
            const asagi = tur % 2 === 0, l_ = asagi ? katlar : katlar.slice().reverse();
            l_.forEach(l => { const deger = new Map(l.map(i => [i, ort(i, asagi ? once : ileri)])); l.sort((a, b) => deger.get(a) - deger.get(b) || konum[a] - konum[b]).forEach((i, j) => { konum[i] = j; }); });
        }
        const genislik = katlar.map(l => l.reduce((t, i) => t + boyut(dg[i])[Y], 0) + ARA_YAN * (l.length - 1)), enGenis = Math.max.apply(null, genislik);
        let akis = 0;
        katlar.forEach((l, j) => { const kalin = Math.max.apply(null, l.map(i => boyut(dg[i])[A])); let y_ = yanYer + (enGenis - genislik[j]) / 2;
            l.forEach(i => { const b = boyut(dg[i]), p = [0, 0]; p[A] = bas[A] + akis + (kalin - b[A]) / 2; p[Y] = bas[Y] + y_; hedef[i] = p; y_ += b[Y] + ARA_YAN; });
            akis += kalin + ARA_KATMAN; });
        yanYer += enGenis + ARA_KUME;
    });
    if (tekler.length) {                                 /* hiç oku olmayan şekiller: ayrı bir ızgara (akış ekseninde satır satır) */
        const sutun = Math.max(1, Math.ceil(Math.sqrt(tekler.length))), hucre = [0, 0];
        tekler.forEach(i => { const b = boyut(dg[i]); hucre[A] = Math.max(hucre[A], b[A]); hucre[Y] = Math.max(hucre[Y], b[Y]); });
        tekler.forEach((i, j) => { const b = boyut(dg[i]), p = [0, 0]; p[Y] = bas[Y] + yanYer + (j % sutun) * (hucre[Y] + ARA_YAN) + (hucre[Y] - b[Y]) / 2; p[A] = bas[A] + Math.floor(j / sutun) * (hucre[A] + ARA_YAN) + (hucre[A] - b[A]) / 2; hedef[i] = p; });
    }
    ttIslemBas();
    dg.forEach((o, i) => { const dx = ttYuvarla(ttIzgara(hedef[i][0]) - o.x), dy = ttYuvarla(ttIzgara(hedef[i][1]) - o.y);
        if (!dx && !dy) return;
        if (o.grup) TT.acik.ogeler.forEach(x => { if (x.grup === o.grup && !no.has(x.id) && !x.kilit) ttOtele(x, dx, dy); });
        ttOtele(o, dx, dy); });
    oklar.forEach(o => { delete o.ara; });
    ttOklariGuncelle();
    ttDegisti();
    if (hepsi) ttSigdir(); else ttCiz();
    return n;
}
function ttHataYaz() {
    const h = ttEl(".tt-hata");
    if (!h) return;
    const bilgi = !TT.hata && !!TT.bilgi;                 /* (süren bilgi mesajı, araya giren çizimle silinmez) */
    h.classList.toggle("tt-bilgi", bilgi);
    yzBildirim(h, bilgi ? TT.bilgi : TT.hata, bilgi, () => { TT.hata = ""; ttHataYaz(); });
}
/* ---- görünüm ---- */
function ttYakinlastir(kat, mx, my) {
    const g = TT.acik.gorunum, alan = ttEl(".tt-alan");
    if (mx === undefined && alan) { mx = alan.clientWidth / 2; my = alan.clientHeight / 2; }
    const z = Math.max(0.1, Math.min(4, g.z * kat));
    g.x = mx - (mx - g.x) * z / g.z; g.y = my - (my - g.y) * z / g.z; g.z = z;
    ttYaziYerlestir();
    ttDegisti(true); ttCiz();
}
function ttSigdir(ogeler) {
    const alan = ttEl(".tt-alan"), a_ = TT.acik, yedek = a_.ogeler;
    if (!ogeler && TT.surum) ogeler = TT.surum.ogeler;
    if (TT.surum) a_.ogeler = TT.surum.ogeler;           /* (önizlemede oklar sürümün şekillerine göre ölçülür) */
    let s;
    try { s = ttSinir(ogeler || yedek); } finally { a_.ogeler = yedek; }
    const g = TT.acik.gorunum;
    if (!alan) return;
    if (!s) { g.x = 0; g.y = 0; g.z = 1; }
    else { /* çizim, yüzen adaların (üstte araç çubuğu, altta görünüm; açıksa solda biçim paneli) KAPATMADIĞI alana sığdırılır */
        const panel = ttEl(".tt-panel"), sol = panel && !panel.hidden && alan.clientWidth > 700 ? panel.offsetLeft + panel.offsetWidth : 0, bosluk = 28, ust = 56, en = alan.clientWidth - sol - 2 * bosluk, yuk = alan.clientHeight - 2 * ust - 2 * bosluk;
        g.z = Math.max(0.1, Math.min(1.5, Math.min(en / Math.max(s[2], 1), yuk / Math.max(s[3], 1))));
        g.x = sol + bosluk + (en - s[2] * g.z) / 2 - s[0] * g.z; g.y = ust + bosluk + (yuk - s[3] * g.z) / 2 - s[1] * g.z; }
    ttYaziYerlestir();
    ttDegisti(true); ttCiz();
}
/* Fare olayının TAHTADAKİ (dünya) yeri. Sayfa ölçekli çizilebilir: ekran pikseli alanın gerçek genişliğine oranlanır. */
function ttYer(e) {
    const alan = ttEl(".tt-alan"), r = alan.getBoundingClientRect(), g = TT.acik.gorunum;
    const sx = (e.clientX - r.left) * (alan.clientWidth / (r.width || 1)), sy = (e.clientY - r.top) * (alan.clientHeight / (r.height || 1));
    return { sx: sx, sy: sy, x: (sx - g.x) / g.z, y: (sy - g.y) / g.z };
}
const ttIzgara = v => TT.ayar.yapis ? Math.round(v / TT_IZGARA) * TT_IZGARA : v;
/* Shift ile çizerken açı 15 derecelik adımlara oturur (uzunluk korunur). */
const ttAciYapis = (sabit, q) => { const boy = Math.hypot(q[0] - sabit[0], q[1] - sabit[1]), adim = Math.PI / 12, a = Math.round(Math.atan2(q[1] - sabit[1], q[0] - sabit[0]) / adim) * adim; return [sabit[0] + Math.cos(a) * boy, sabit[1] + Math.sin(a) * boy]; };
/* ---- yazı düzenleme: öğenin üstünde açılan kutu ---- */
function ttYaziYerlestir() {
    const y = TT.yazi, o = y && ttOge(y.id), g = TT.acik && TT.acik.gorunum, kok = document.getElementById("tt-kok");
    if (!y || !o || !y.el) return;
    /* ŞEKİLDE: kutu, yazının çizileceği bölgeyle AYNI genişliktedir (satırlar ekrandakiyle aynı yerden bölünür); yazı şekle
       sığmayacak kadar çoğalırsa kutu aşağı doğru uzar (yazı bitince şekil de o kadar uzar: ttMetneSigdir). */
    const sekil = ttSekilMi(o), k = ttKutu(o), boy = ttYaziBoy(o), ic = sekil ? ttIcKutu(o) : null, dolgu = 6 / g.z, satir = sekil ? ttSar(y.el.value, boy, Math.max(20, ic[2]), o.yt).length : 0;
    const sarili = o.tur === "yazi" && o.g;               /* genişliği verilmiş serbest yazı: kutu o genişliktedir, yükseklik yazılan yazıya göre */
    const en = sekil ? Math.max(20, ic[2]) + 2 * dolgu + 4 / g.z : sarili ? o.g + 6 / g.z : Math.max(160, k[2] + 40), yuk = sekil ? Math.max(k[3], Math.ceil(ttMetinYuk(o, y.el.value))) : Math.max(boy * 1.6, sarili ? ttSar(y.el.value || " ", boy, o.g, o.yt).length * boy * 1.3 + boy * 0.6 : o.tur === "yazi" ? k[3] + boy * 0.6 : boy * 2.2);
    if (o.tur === "cerceve") {                          /* çerçevenin ADI: sol üst köşenin üstünde, tek satır */
        const ce = Math.max(160, Math.min(k[2], 360));
        y.el.style.left = (g.x + k[0] * g.z) + "px"; y.el.style.top = (g.y + (k[1] - 26) * g.z) + "px"; y.el.style.width = (ce * g.z) + "px"; y.el.style.height = (24 * g.z) + "px";
        y.el.style.fontSize = (14 * g.z) + "px"; y.el.style.fontFamily = ttAile(o.yt, kok ? getComputedStyle(kok).fontFamily : ""); y.el.style.fontWeight = "700"; y.el.style.textAlign = "left"; y.el.style.transform = "";
        y.el.classList.remove("tt-yazi-sekil"); y.el.style.color = ""; y.el.style.paddingTop = "2px";
        return;
    }
    const x = sekil ? ic[0] - en / 2 : o.tur === "yazi" && !o.hiza ? k[0] : o.tur === "yazi" && o.hiza === "sag" ? k[0] + k[2] - en : k[0] + k[2] / 2 - en / 2, yy = sekil || o.tur === "yazi" ? k[1] : k[1] + k[3] / 2 - yuk / 2;
    y.el.style.left = (g.x + x * g.z) + "px"; y.el.style.top = (g.y + yy * g.z) + "px";
    y.el.style.width = (en * g.z) + "px"; y.el.style.height = (yuk * g.z) + "px";
    y.el.style.fontSize = (boy * g.z) + "px";
    y.el.style.fontFamily = ttAile(o.yt, kok ? getComputedStyle(kok).fontFamily : "");
    y.el.style.fontWeight = ttAgirlik(o.yt);
    y.el.style.textAlign = o.tur === "yazi" ? (o.hiza === "orta" ? "center" : o.hiza === "sag" ? "right" : "left") : o.hiza === "sol" ? "left" : o.hiza === "sag" ? "right" : "center";
    y.el.style.transform = o.aci ? "rotate(" + o.aci + "rad)" : "";
    y.el.classList.toggle("tt-yazi-sekil", sekil);       /* şeklin içinde: zemin saydam, yazı şeklin kendi renginde (şekil yazarken de görünür) */
    y.el.style.color = sekil || o.tur === "yazi" ? y.renk || "" : "";
    y.el.style.paddingTop = sekil ? Math.max(2, ((ic[1] - k[1]) * 2 * g.z - boy * g.z * 1.3 * Math.max(1, satir)) / 2) + "px" : "2px";
}
function ttYaziAc(id, yeni) {
    const o = ttOge(id), alan = ttEl(".tt-alan");
    if (!o || !alan || o.tur === "kalem" || o.tur === "resim" || o.kilit) return;
    ttYaziKapat(true);
    const el = document.createElement("textarea");
    el.className = "tt-yazi-giris"; el.value = o.metin || ""; el.maxLength = o.tur === "cerceve" ? 80 : TT.sinir.metin[o.tur] || 500; el.spellcheck = false;
    el.setAttribute("aria-label", "Öğenin yazısı");
    TT.yazi = { id: id, el: el, yeni: !!yeni, once: o.metin || "", renk: ttRenkAl(ttRenkler(), o.renk) };
    alan.appendChild(el);
    ttCiz();
    ttYaziYerlestir();
    el.focus(); el.select();
    el.oninput = ttYaziYerlestir;
    el.onkeydown = e => { e.stopPropagation(); if (e.key === "Escape") { e.preventDefault(); ttYaziKapat(false); } else if (e.key === "Enter" && (e.ctrlKey || e.metaKey || o.tur === "cerceve")) { e.preventDefault(); ttYaziKapat(true); } };
    el.onblur = () => ttYaziKapat(true);
    el.addEventListener("pointerdown", e => e.stopPropagation());
}
function ttYaziKapat(kaydet) {
    const y = TT.yazi;
    if (!y) return;
    TT.yazi = null;
    const o = ttOge(y.id), metin = o && o.tur === "cerceve" ? y.el.value.replace(/\s+/g, " ").trim().slice(0, 80) : y.el.value.replace(/\r/g, "");
    y.el.onblur = null;
    y.el.remove();
    if (o) {
        const yeniMetin = kaydet ? metin : y.once;
        if (o.tur === "yazi" && !yeniMetin.trim()) {          /* boş yazı öğesi kalmaz */
            if (!y.yeni) ttIslemBas();
            TT.acik.ogeler = TT.acik.ogeler.filter(x => x.id !== o.id); TT.secili = TT.secili.filter(x => x !== o.id);
            if (!y.yeni) ttDegisti();
        } else if (y.yeni) {                                  /* yeni yazı: geri alınınca öğe de gider (boş öğe kalmaz) */
            ttGecmiseYaz(JSON.stringify(TT.acik.ogeler.filter(x => x.id !== o.id)));
            o.metin = yeniMetin; ttMetneSigdir(o); ttDegisti();
        } else if (yeniMetin !== y.once) { ttIslemBas(); o.metin = yeniMetin; ttMetneSigdir(o); ttDegisti(); }
    }
    ttCiz();
}
/* ---- yeni öğe: son kullanılan biçimle ---- */
function ttYeniOge(tur, x, y) {
    const b = TT.bicim, o = { id: ttKimlik(), tur: tur, renk: b.renk };
    if (tur !== "yazi") { o.kalin = b.kalin; o.tohum = ttTohum(); if (b.cizgi) o.cizgi = b.cizgi; }
    if (b.opak < 100) o.opak = b.opak;
    if (TT_SEKIL.indexOf(tur) !== -1) {
        Object.assign(o, { x: x, y: y, g: 1, h: 1, metin: "", dolgu: !!b.zemin || tur === "not" });
        if (o.dolgu) o.zemin = b.zemin || "sari";
        if (b.zemin && b.dolgu_tur) o.dolgu_tur = b.dolgu_tur;
        if (b.kose) o.kose = b.kose;
        if (b.tarz) o.tarz = b.tarz;
        if (b.yt) o.yt = b.yt;
        if (b.hiza === "sol" || b.hiza === "sag") o.hiza = b.hiza;
    } else if (tur === "yazi") { Object.assign(o, { x: x, y: y, metin: "", boy: b.boy }); if (b.yt) o.yt = b.yt; if (b.hiza === "orta" || b.hiza === "sag") o.hiza = b.hiza; }
    else if (tur === "cerceve") { Object.assign(o, { x: x, y: y, g: 1, h: 1, metin: "Çerçeve" }); delete o.tohum; if (!o.cizgi) o.cizgi = "kesik"; }
    else if (tur === "kalem") o.noktalar = [[x, y], [x, y]];
    else { const s = ttSekilAltinda(x, y);
        Object.assign(o, { x1: x, y1: y, x2: x, y2: y, bas: s && !s.kilit ? s.id : "", son: "", metin: "" });
        if (b.tarz) o.tarz = b.tarz;
        if (tur === "ok") { o.uc_bas = b.uc_bas; o.uc_son = b.uc_son; }
        if (b.egri) o.egri = b.egri; }
    return o;
}
function ttYaziOlustur(p) {
    const o = ttYeniOge("yazi", ttYuvarla(p.x), ttYuvarla(p.y - TT.bicim.boy * 0.65));
    TT.acik.ogeler.push(o); TT.secili = [o.id]; TT.is = null;
    if (!TT.ayar.aracKilit) TT.arac = "sec";
    ttYaziAc(o.id, true);
}
/* ---- fare ---- */
/* Silgi: farenin altındaki öğe (grubuyla) silinecekler listesine girer; fare bırakılınca silinir. */
function ttSilgiIsle(e) {
    const is_ = TT.is, el = document.elementFromPoint(e.clientX, e.clientY), g = el && el.closest ? el.closest(".tt-svg [data-id]") : null, o = g && !g.classList.contains("tt-soluk") ? ttOge(g.getAttribute("data-id")) : null;
    if (!o || o.kilit || is_.idler.has(o.id)) return;
    ttGrupUyeleri(o).forEach(id => is_.idler.add(id));
    ttCizIste();
}
/* HIZLI BAĞLA: tek şekil seçiliyken dört yanındaki «+» o yöne, aynı boyutta ve aynı biçimde (renk, dolgu, kalınlık, yazı tipi),
   OKLA BAĞLI yeni bir şekil koyar; yeni şekil seçilir ve yazısı hemen yazılır. Başlangıç / karar şeklinden (elips, karo) sonra
   gelen adım KUTU olur. O yönde yer doluysa yeni şekil yana kayar (dallanma: aynı «+»ya ikinci kez basınca ikinci dal
   birincinin yanına gelir). Yeni şekil ekranın dışında kalırsa görünüm ona kayar. Tek adımda geri alınır. */
const TT_HB_ARA = 60;
function ttHizliBagla(o, yon) {
    if (!TT.acik || !o || !ttSekilMi(o) || o.kilit) return;
    const y = ttKopya(o), dx = yon === "d" ? 1 : yon === "b" ? -1 : 0, dy = yon === "g" ? 1 : yon === "k" ? -1 : 0;
    y.id = ttKimlik(); y.metin = ""; y.tohum = ttTohum();
    ["grup", "bag", "aci", "kilit", "kirp"].forEach(a => delete y[a]);
    if (["elips", "karo", "yildiz", "balon", "bulut"].indexOf(o.tur) !== -1) { y.tur = "kutu"; y.g = Math.max(o.g, TT_ILK_BOYUT.kutu[0]); y.h = TT_ILK_BOYUT.kutu[1]; }
    y.x = ttYuvarla(dx ? o.x + dx * ((dx > 0 ? o.g : y.g) + TT_HB_ARA) : o.x + (o.g - y.g) / 2);
    y.y = ttYuvarla(dy ? o.y + dy * ((dy > 0 ? o.h : y.h) + TT_HB_ARA) : o.y + (o.h - y.h) / 2);
    const carpar = () => TT.acik.ogeler.some(q => ttKutuluMu(q) && q.tur !== "cerceve" && q.x < y.x + y.g + 8 && q.x + q.g > y.x - 8 && q.y < y.y + y.h + 8 && q.y + q.h > y.y - 8);
    for (let i = 0; i < 30 && carpar(); i++) { if (dx) y.y = ttYuvarla(y.y + y.h + 30); else y.x = ttYuvarla(y.x + y.g + 30); }
    const ok = ttYeniOge("ok", 0, 0);
    ok.bas = yon === "b" || yon === "k" ? y.id : o.id; ok.son = yon === "b" || yon === "k" ? o.id : y.id;      /* (ok akış yönünde: soldan sağa, yukarıdan aşağıya) */
    if (!ttEkle([y, ok])) return;
    ttOklariGuncelle();
    TT.secili = [y.id];
    const g = TT.acik.gorunum, alan = ttEl(".tt-alan"), pay = 70;
    if (alan) { const sx0 = y.x * g.z + g.x, sy0 = y.y * g.z + g.y, sx1 = (y.x + y.g) * g.z + g.x, sy1 = (y.y + y.h) * g.z + g.y, W = alan.clientWidth, H = alan.clientHeight;
        if (sx1 > W - pay) g.x -= sx1 - (W - pay); else if (sx0 < pay) g.x += pay - sx0;
        if (sy1 > H - pay) g.y -= sy1 - (H - pay); else if (sy0 < pay) g.y += pay - sy0; }
    ttDegisti(); ttCiz();
    ttYaziAc(y.id);
}
/* Yorum rozeti (şeklin sol üst köşesinde, açık yorum zinciri sayısı): basınca şekil seçilir, yorumlar o zincirle açılır. */
function ttYorumRozetAc(id) {
    const h = yrmHedef("tahta");
    if (!h) return;
    const an = yrmAnahtar("tahta", h.sahip, h.id), y = (YRM.liste[an] || []).find(v => v.hedef === id && !v.ust && !v.cozuldu);
    if (ttOge(id)) { TT.secili = [id]; TT.arac = "sec"; }
    YRM.secili = y ? y.id : ""; YRM.acik = an; YRM.hata = "";
    ttCiz(); yrmCiz("tahta", true);
}
/* Taşınan seçimin kenarları / ortası öteki öğelerin kenarına / ortasına yaklaşınca oraya oturur; kılavuz çizgisi gösterilir.
   EŞİT ARALIK: kenar / orta yakalaması yoksa, aynı sıradaki (ya da sütundaki) komşularla ARALIK eşitlenir: iki komşunun
   tam ortasına ya da yan yana iki komşunun aralığı kadar ötesine oturur; eşit aralıklar küçük çizgilerle gösterilir. */
function ttKilavuzBul(is_, dx, dy) {
    const tol = 6 / TT.acik.gorunum.z, k = is_.kutu;
    if (!is_.aday) { const sec = new Set(TT.secili), xs = [], ys = [];
        const kutular = [];
        TT.acik.ogeler.slice(-400).forEach(o => { if (sec.has(o.id) || (ttCizgiMi(o) && (o.bas || o.son))) return; const b = ttDisKutu(o); xs.push(b[0], b[0] + b[2] / 2, b[0] + b[2]); ys.push(b[1], b[1] + b[3] / 2, b[1] + b[3]);
            if (ttKutuluMu(o) && o.tur !== "cerceve") kutular.push(b); });
        is_.aday = [xs, ys]; is_.kutular = kutular; }
    const bul = (adaylar, benim) => { let en = null; benim.forEach(v => adaylar.forEach(a => { const f = a - v; if (Math.abs(f) < tol && (!en || Math.abs(f) < Math.abs(en[0]))) en = [f, a]; })); return en; };
    const bx = bul(is_.aday[0], [k[0] + dx, k[0] + k[2] / 2 + dx, k[0] + k[2] + dx]), by = bul(is_.aday[1], [k[1] + dy, k[1] + k[3] / 2 + dy, k[1] + k[3] + dy]);
    if (bx) { dx += bx[0]; TT.kilavuz.push({ x: bx[1] }); }
    if (by) { dy += by[0]; TT.kilavuz.push({ y: by[1] }); }
    const esit = a => { const c = 1 - a, bas = k[a] + (a ? dy : dx), boy = k[a + 2], cb = k[c] + (c ? dy : dx), cs = k[c + 2];
        const sira = (is_.kutular || []).filter(b => b[c] < cb + cs && b[c] + b[c + 2] > cb).sort((p, q) => p[a] - q[a]).slice(0, 60);
        let en = null;
        const dene = (hedef, parcalar) => { const f = hedef - bas; if (Math.abs(f) < tol && (!en || Math.abs(f) < Math.abs(en[0]))) en = [f, parcalar]; };
        for (let i = 0; i + 1 < sira.length; i++) { const L = sira[i], R = sira[i + 1], Ls = L[a] + L[a + 2], Rs = R[a] + R[a + 2], ara = R[a] - Ls;
            if (ara < 4) continue;
            if (ara >= boy + 8) { const x = (Ls + R[a] - boy) / 2; dene(x, [[Ls, x], [x + boy, R[a]]]); }      /* iki komşunun ORTASINA */
            dene(Rs + ara, [[Ls, R[a]], [Rs, Rs + ara]]);                                                /* sağına / altına: aynı aralık */
            dene(L[a] - ara - boy, [[L[a] - ara, L[a]], [Ls, R[a]]]); }                                  /* soluna / üstüne: aynı aralık */
        if (!en) return 0;
        const orta = cb + cs / 2;
        en[1].forEach(q => TT.kilavuz.push(a ? { ara: [orta, q[0], orta, q[1]] } : { ara: [q[0], orta, q[1], orta] }));
        return en[0]; };
    if (!bx) dx += esit(0);
    if (!by) dy += esit(1);
    return [dx, dy];
}
function ttBas(e) {
    if (!TT.acik || e.button === 2 || (e.button !== undefined && e.button !== 0 && e.button !== 1)) return;
    if (TT.menu) { TT.menu = null; ttMenuCiz(); }
    const alan = ttEl(".tt-alan"), p = ttYer(e), hedef = e.target.closest ? e.target.closest("[data-id]") : null, tut = e.target.getAttribute ? e.target.getAttribute("data-tut") : null;
    const rozet = e.target.closest ? e.target.closest(".tt-bag-rozet") : null;
    if (TT.yazi) ttYaziKapat(true);
    alan.focus({ preventScroll: true });
    if (rozet && (TT.arac === "sec" || TT.sunum) && e.button === 0 && !TT.bosluk) { e.preventDefault(); ttBagAc(rozet.getAttribute("data-bag")); return; }
    const yRozet = e.target.closest ? e.target.closest(".tt-yorum-rozet") : null;
    if (yRozet && e.button === 0 && !TT.bosluk && !TT.sunum && !TT.surum) { e.preventDefault(); ttYorumRozetAc(yRozet.getAttribute("data-yorum")); return; }
    try { alan.setPointerCapture(e.pointerId); } catch (hata) { /* eski tarayıcı */ }
    e.preventDefault();
    const arac = e.button === 1 || TT.bosluk || TT.surum || TT.sunum ? "el" : TT.arac;
    TT.kilavuz = [];
    if (arac === "el") { TT.is = { tur: "kaydir", sx: p.sx, sy: p.sy, gx: TT.acik.gorunum.x, gy: TT.acik.gorunum.y }; ttCubukYaz(); return; }
    if (arac === "silgi") { TT.is = { tur: "sil", idler: new Set() }; ttSilgiIsle(e); ttCiz(); return; }
    if (arac === "sec") {
        const sec = ttSecililer(), tek = sec.length === 1 ? sec[0] : null, ortak = { x: p.x, y: p.y, ani: ttAni(), once: ttKopya(TT.acik.ogeler), oynadi: false };
        if (tut && /^hb-/.test(tut)) { try { alan.releasePointerCapture(e.pointerId); } catch (hata) { /* yakalanmamış */ } if (tek) ttHizliBagla(tek, tut.slice(3)); return; }
        if (tut && sec.length) {
            if (tut === "don") { const k = tek ? ttKutu(tek) : ttSinir(sec), m = [k[0] + k[2] / 2, k[1] + k[3] / 2]; TT.is = Object.assign(ortak, { tur: "dondur", merkez: m, a0: Math.atan2(p.y - m[1], p.x - m[0]) }); }
            else if (tut === "bas" || tut === "son") TT.is = Object.assign(ortak, { tur: "uc", tut: tut, id: tek.id });
            else if (tut === "kavis") TT.is = Object.assign(ortak, { tur: "kavis", id: tek.id });
            else if (tut === "yb" || tut === "yd") TT.is = Object.assign(ortak, { tur: "yazien", tut: tut, id: tek.id });
            else if (/^ara\d+$/.test(tut)) TT.is = Object.assign(ortak, { tur: "ara", id: tek.id, i: +tut.slice(3) });
            else if (/^yeni\d+$/.test(tut)) { const i = +tut.slice(4);      /* parçanın ortasındaki tutamak: oraya yeni köşe eklenir ve sürüklenir */
                tek.ara.splice(i, 0, [ttYuvarla(p.x), ttYuvarla(p.y)]); TT.is = Object.assign(ortak, { tur: "ara", id: tek.id, i: i, yeni: true }); ttCiz(); }
            else if (tut[0] === "o") TT.is = Object.assign(ortak, { tur: "olcek", tut: tut, kutu: tek ? ttKutu(tek) : ttSinir(sec) });
            else TT.is = Object.assign(ortak, { tur: "boyut", tut: tut, id: tek.id });
            return;
        }
        const o = hedef && !hedef.classList.contains("tt-soluk") ? ttOge(hedef.getAttribute("data-id")) : null;
        const cokSec = e.shiftKey || e.ctrlKey || e.metaKey;      /* Shift ya da Ctrl (Mac'te Cmd) + tık: seçime ekler / seçimden çıkarır */
        if (o && !o.kilit) {
            const uyeler = ttGrupUyeleri(o);
            if (cokSec) TT.secili = TT.secili.indexOf(o.id) === -1 ? TT.secili.filter(id => { const x = ttOge(id); return x && !x.kilit; }).concat(uyeler.filter(id => TT.secili.indexOf(id) === -1)) : TT.secili.filter(id => uyeler.indexOf(id) === -1);
            else if (TT.secili.indexOf(o.id) === -1) TT.secili = uyeler;
            let kopya = false;                            /* Alt ile sürükleme: seçimin kopyası taşınır, aslı yerinde kalır */
            if (e.altKey && TT.secili.length && TT.acik.ogeler.length + TT.secili.length <= TT.sinir.oge) { const kop = ttKopyalar(ttSecililer(), 0, 0); TT.acik.ogeler = TT.acik.ogeler.concat(kop); TT.secili = kop.map(x => x.id); kopya = true; }
            TT.is = Object.assign(ortak, { tur: "tasi", id: o.id, shift: !!e.shiftKey, kopya: kopya, once: ttKopya(TT.acik.ogeler), kutu: ttSinir(ttSecililer()), icerik: kopya ? [] : ttCerceveIci(TT.secili) });
            ttCiz();
            return;
        }
        TT.is = { tur: "alan", x: p.x, y: p.y, kutu: null, once: cokSec ? TT.secili.slice() : [], kilitli: o ? o.id : "" };
        if (!cokSec) TT.secili = [];
        ttCiz();
        return;
    }
    if (TT.acik.ogeler.length >= TT.sinir.oge) { TT.hata = "Bir tahtada en çok " + ftBinlik(TT.sinir.oge) + " öğe olabilir."; ttHataYaz(); return; }
    if (arac === "yazi") {
        try { alan.releasePointerCapture(e.pointerId); } catch (hata) { /* yakalanmamış */ }
        ttYaziOlustur(p);
        return;
    }
    const sx = ttYuvarla(ttIzgara(p.x)), sy = ttYuvarla(ttIzgara(p.y)), o = ttYeniOge(arac, sx, sy);
    TT.is = { tur: "ciz", id: o.id, x: sx, y: sy, ani: ttAni(), oynadi: false };
    TT.acik.ogeler.push(o);
    TT.secili = [];
    ttCiz();
}
function ttOyna(e) {
    const is_ = TT.is;
    if (!is_ || !TT.acik) return;
    const p = ttYer(e), g = TT.acik.gorunum;
    let dx = p.x - is_.x, dy = p.y - is_.y;
    if (is_.tur === "kaydir") { g.x = is_.gx + (p.sx - is_.sx); g.y = is_.gy + (p.sy - is_.sy); is_.oynadi = true; ttCizIste(); return; }
    if (is_.tur === "sil") { ttSilgiIsle(e); return; }
    if (is_.tur === "alan") {
        is_.kutu = [Math.min(is_.x, p.x), Math.min(is_.y, p.y), Math.abs(dx), Math.abs(dy)];
        const k = is_.kutu, ic = new Set();
        TT.acik.ogeler.forEach(o => { if (o.kilit) return; const b = ttDisKutu(o); if (b[0] >= k[0] && b[1] >= k[1] && b[0] + b[2] <= k[0] + k[2] && b[1] + b[3] <= k[1] + k[3]) ttGrupUyeleri(o).forEach(id => ic.add(id)); });
        TT.secili = is_.once.concat(Array.from(ic).filter(id => is_.once.indexOf(id) === -1));
        ttCizIste();
        return;
    }
    if (!is_.oynadi && Math.hypot(dx, dy) * g.z < 3) return;
    is_.oynadi = true;
    if (is_.once && !is_.harita) { is_.harita = new Map(); is_.once.forEach(x => is_.harita.set(x.id, x)); }
    const eski = is_.harita, sec = new Set(TT.secili);
    if (is_.tur === "tasi") {
        if (e.shiftKey && !is_.shift) { if (Math.abs(dx) >= Math.abs(dy)) dy = 0; else dx = 0; }
        TT.kilavuz = [];
        if (is_.kutu && TT.ayar.yapis) { dx = ttIzgara(is_.kutu[0] + dx) - is_.kutu[0]; dy = ttIzgara(is_.kutu[1] + dy) - is_.kutu[1]; }
        else if (is_.kutu && TT.ayar.kilavuz && !e.ctrlKey && !e.metaKey) { const d = ttKilavuzBul(is_, dx, dy); dx = d[0]; dy = d[1]; }
        const icerik = is_.icerik || [], tasinan = new Set(TT.secili.concat(icerik));
        TT.secili.forEach(id => {
            const o = ttOge(id), es = eski.get(id);
            if (!o || !es || o.kilit) return;
            /* ok / çizgi: bağlı olduğu şekil de taşınıyorsa bağ kalır; değilse o uç KOPAR ve ok kendi başına taşınır */
            if (ttCizgiMi(o)) ["bas", "son"].forEach(uc => { if (es[uc] && !tasinan.has(es[uc])) o[uc] = ""; });
            ttOtele(o, dx, dy, es);
        });
        /* taşınan çerçevenin İÇİNDEKİLER de gelir; bir ucu dışarıdaki şekle bağlı ok yerinde kalır (ucu şekli izler) */
        icerik.forEach(id => {
            const o = ttOge(id), es = eski.get(id);
            if (!o || !es) return;
            if (ttCizgiMi(o) && ((es.bas && !tasinan.has(es.bas)) || (es.son && !tasinan.has(es.son)))) return;
            ttOtele(o, dx, dy, es);
        });
    } else if (is_.tur === "boyut") {
        const o = ttOge(is_.id), e0 = eski.get(is_.id), aci = e0.aci || 0, m0 = [e0.x + e0.g / 2, e0.y + e0.h / 2], dl = ttDon([dx, dy], [0, 0], -aci), t = is_.tut, enAz = 12, yap = v => aci ? v : ttIzgara(v);
        let x0 = e0.x, y0 = e0.y, x1 = e0.x + e0.g, y1 = e0.y + e0.h;
        if (t.indexOf("b") !== -1) x0 = Math.min(x1 - enAz, yap(e0.x + dl[0])); else if (t.indexOf("d") !== -1) x1 = Math.max(x0 + enAz, yap(e0.x + e0.g + dl[0]));
        if (t.indexOf("k") !== -1) y0 = Math.min(y1 - enAz, yap(e0.y + dl[1])); else if (t.indexOf("g") !== -1) y1 = Math.max(y0 + enAz, yap(e0.y + e0.h + dl[1]));
        if (e.shiftKey !== (o.tur === "resim") && t.length === 2 && TT.kirpMod !== o.id) { const f = Math.max((x1 - x0) / e0.g, (y1 - y0) / e0.h), ng = e0.g * f, nh = e0.h * f;        /* Shift: en boy oranı korunur (resimde köşeden çekince oran kendiliğinden korunur; Shift serbest bırakır) */
            if (t.indexOf("b") !== -1) x0 = x1 - ng; else x1 = x0 + ng;
            if (t.indexOf("k") !== -1) y0 = y1 - nh; else y1 = y0 + nh; }
        if (o.tur === "resim" && TT.kirpMod === o.id) {
            /* KIRPMA KİPİ: kutu resmin TAM boyunun içinde kalır; yeni kutudan kesilen oranlar hesaplanır (resim ölçeklenmez) */
            const f = ttKirpTam(e0), enAzK = Math.max(8, Math.min(f[2], f[3]) * 0.05);
            if (t.indexOf("b") !== -1) x0 = Math.max(f[0], Math.min(x1 - enAzK, e0.x + dl[0])); else if (t.indexOf("d") !== -1) x1 = Math.min(f[0] + f[2], Math.max(x0 + enAzK, e0.x + e0.g + dl[0])); else { x0 = e0.x; x1 = e0.x + e0.g; }
            if (t.indexOf("k") !== -1) y0 = Math.max(f[1], Math.min(y1 - enAzK, e0.y + dl[1])); else if (t.indexOf("g") !== -1) y1 = Math.min(f[1] + f[3], Math.max(y0 + enAzK, e0.y + e0.h + dl[1])); else { y0 = e0.y; y1 = e0.y + e0.h; }
            const yk = [(x0 - f[0]) / f[2], (y0 - f[1]) / f[3], (f[0] + f[2] - x1) / f[2], (f[1] + f[3] - y1) / f[3]].map(v => Math.max(0, Math.round(v * 10000) / 10000));
            if (yk.some(v => v > 0.0005)) o.kirp = yk; else delete o.kirp;
        }
        /* YAKALAMA: çekilen kenar öteki şekillerin kenarına / ortasına, boy öteki şekillerin boyuna oturur (kılavuz çizgisi
           gösterilir). Ctrl basılıyken, ızgaraya yapışma açıkken, döndürülmüş şekilde, oran kilidinde ve kırpmada yok. */
        TT.kilavuz = [];
        if (TT.ayar.kilavuz && !TT.ayar.yapis && !aci && !e.ctrlKey && !e.metaKey && TT.kirpMod !== o.id && !(e.shiftKey !== (o.tur === "resim") && t.length === 2)) {
            if (!is_.adayB) { const xs = [], ys = [], gs = [], hs = [];
                TT.acik.ogeler.slice(-400).forEach(q => { if (q.id === o.id || !(ttSekilMi(q) || q.tur === "resim" || q.tur === "cerceve")) return; const b = ttDisKutu(q); xs.push(b[0], b[0] + b[2] / 2, b[0] + b[2]); ys.push(b[1], b[1] + b[3] / 2, b[1] + b[3]); if (q.tur !== "cerceve") { gs.push(q.g); hs.push(q.h); } });
                is_.adayB = [xs, ys, gs, hs]; }
            const tol = 6 / g.z, yakin = (v, l) => { let en = null; l.forEach(a => { const f = a - v; if (Math.abs(f) < tol && (en === null || Math.abs(f) < Math.abs(en))) en = f; }); return en; };
            const sag = t.indexOf("d") !== -1, sol = t.indexOf("b") !== -1, ust = t.indexOf("k") !== -1, alt_ = t.indexOf("g") !== -1;
            if (sag || sol) { let f = yakin(x1 - x0, is_.adayB[2]);
                if (f !== null) { if (sag) x1 += f; else x0 -= f; TT.kilavuz.push({ x: x0 }, { x: x1 }); }
                else { f = yakin(sag ? x1 : x0, is_.adayB[0]); if (f !== null) { if (sag) x1 += f; else x0 += f; TT.kilavuz.push({ x: sag ? x1 : x0 }); } } }
            if (ust || alt_) { let f = yakin(y1 - y0, is_.adayB[3]);
                if (f !== null) { if (alt_) y1 += f; else y0 -= f; TT.kilavuz.push({ y: y0 }, { y: y1 }); }
                else { f = yakin(alt_ ? y1 : y0, is_.adayB[1]); if (f !== null) { if (alt_) y1 += f; else y0 += f; TT.kilavuz.push({ y: alt_ ? y1 : y0 }); } } }
        }
        const mm = ttDon([(x0 + x1) / 2, (y0 + y1) / 2], m0, aci);
        o.g = ttYuvarla(x1 - x0); o.h = ttYuvarla(y1 - y0); o.x = ttYuvarla(mm[0] - o.g / 2); o.y = ttYuvarla(mm[1] - o.h / 2);
    } else if (is_.tur === "olcek") {
        /* seçimin bütünü, tutulan köşenin karşısındaki köşe sabit kalarak aynı oranda büyür / küçülür */
        const k = is_.kutu, t = is_.tut, yx = t[2] === "d" ? 1 : -1, yy = t[1] === "g" ? 1 : -1, F = [yx > 0 ? k[0] : k[0] + k[2], yy > 0 ? k[1] : k[1] + k[3]];
        const f = Math.max(0.05, Math.max((p.x - F[0]) * yx / Math.max(k[2], 1), (p.y - F[1]) * yy / Math.max(k[3], 1))), olc = q => [F[0] + (q[0] - F[0]) * f, F[1] + (q[1] - F[1]) * f];
        TT.secili.forEach(id => {
            const o = ttOge(id), es = eski.get(id);
            if (!o || !es) return;
            if (ttCizgiMi(o)) { const a = olc([es.x1, es.y1]), b = olc([es.x2, es.y2]); o.x1 = ttYuvarla(a[0]); o.y1 = ttYuvarla(a[1]); o.x2 = ttYuvarla(b[0]); o.y2 = ttYuvarla(b[1]); if (es.kavis) o.kavis = ttYuvarla(es.kavis * f); if (es.ara) o.ara = es.ara.map(n => olc(n).map(ttYuvarla)); }
            else if (o.tur === "kalem") o.noktalar = es.noktalar.map(n => olc(n).map(ttYuvarla));
            else if (o.tur === "yazi") { const kk = ttKutu(es), m = olc([kk[0] + kk[2] / 2, kk[1] + kk[3] / 2]); o.x = ttYuvarla(m[0] - kk[2] / 2); o.y = ttYuvarla(m[1] - kk[3] / 2); }      /* (yazının boyu ve genişliği ölçeklenmez; yalnız yeri) */
            else { const m = olc([es.x + es.g / 2, es.y + es.h / 2]); o.g = ttYuvarla(Math.max(4, es.g * f)); o.h = ttYuvarla(Math.max(4, es.h * f)); o.x = ttYuvarla(m[0] - o.g / 2); o.y = ttYuvarla(m[1] - o.h / 2); }
        });
    } else if (is_.tur === "dondur") {
        const m = is_.merkez, tekEski = TT.secili.length === 1 ? eski.get(TT.secili[0]) : null, tekAci = tekEski && tekEski.aci ? tekEski.aci : 0;
        let da = Math.atan2(p.y - m[1], p.x - m[0]) - is_.a0;
        if (e.shiftKey) { const adim = Math.PI / 12; da = Math.round((tekAci + da) / adim) * adim - tekAci; }      /* Shift: 15 derecelik adımlar */
        TT.secili.forEach(id => {
            const o = ttOge(id), es = eski.get(id);
            if (!o || !es) return;
            if (ttCizgiMi(o)) { const a = ttDon([es.x1, es.y1], m, da), b = ttDon([es.x2, es.y2], m, da); o.x1 = ttYuvarla(a[0]); o.y1 = ttYuvarla(a[1]); o.x2 = ttYuvarla(b[0]); o.y2 = ttYuvarla(b[1]);
                if (es.ara) o.ara = es.ara.map(n => ttDon(n, m, da).map(ttYuvarla));
                ["bas", "son"].forEach(uc => { if (es[uc] && !sec.has(es[uc])) o[uc] = ""; }); }
            else if (o.tur === "kalem") o.noktalar = es.noktalar.map(n => ttDon(n, m, da).map(ttYuvarla));
            else { const kk = ttKutu(es), c = ttDon([kk[0] + kk[2] / 2, kk[1] + kk[3] / 2], m, da), a = ttAciDuzelt((es.aci || 0) + da);
                o.x = ttYuvarla(c[0] - kk[2] / 2); o.y = ttYuvarla(c[1] - kk[3] / 2);
                if (a && o.tur !== "cerceve") o.aci = a; else delete o.aci; }
        });
    } else if (is_.tur === "uc") {
        const o = ttOge(is_.id);
        o[is_.tut] = "";                                 /* sürüklenen uç serbest; bırakılınca altındaki şekle bağlanır */
        const komsu = o.ara && o.ara.length ? (is_.tut === "bas" ? o.ara[0] : o.ara[o.ara.length - 1]) : is_.tut === "bas" ? [o.x2, o.y2] : [o.x1, o.y1];
        const q = e.shiftKey ? ttAciYapis(komsu, [p.x, p.y]) : [ttIzgara(p.x), ttIzgara(p.y)];
        if (is_.tut === "bas") { o.x1 = ttYuvarla(q[0]); o.y1 = ttYuvarla(q[1]); } else { o.x2 = ttYuvarla(q[0]); o.y2 = ttYuvarla(q[1]); }
    } else if (is_.tur === "ara") {
        const o = ttOge(is_.id);
        if (o && o.ara && o.ara[is_.i]) o.ara[is_.i] = [ttYuvarla(ttIzgara(p.x)), ttYuvarla(ttIzgara(p.y))];
    } else if (is_.tur === "yazien") {
        /* serbest yazının yan tutamağı: genişlik değişir, yazı yeniden sarılır (sol tutamakta sağ kenar yerinde kalır) */
        const o = ttOge(is_.id), e0 = eski.get(is_.id), k0 = ttKutu(e0), dl = ttDon([dx, dy], [0, 0], -(e0.aci || 0));
        const yeni = Math.max(40, is_.tut === "yd" ? ttIzgara(k0[0] + k0[2] + dl[0]) - k0[0] : k0[0] + k0[2] - ttIzgara(k0[0] + dl[0]));
        o.g = ttYuvarla(yeni);
        if (is_.tut === "yb") o.x = ttYuvarla(k0[0] + k0[2] - yeni);
    } else if (is_.tur === "kavis") {
        /* ortadaki tutamak: çizgi, tutamağın çekildiği yöne doğru eğrilir; yerine bırakılırsa düzleşir */
        const o = ttOge(is_.id), u = ttOkUclari(o), ex = u[1][0] - u[0][0], ey = u[1][1] - u[0][1], boy = Math.hypot(ex, ey) || 1, kv = ((p.x - (u[0][0] + u[1][0]) / 2) * -ey + (p.y - (u[0][1] + u[1][1]) / 2) * ex) / boy;
        if (Math.abs(kv) * g.z < 4) { delete o.egri; delete o.kavis; } else { o.egri = "egri"; o.kavis = ttYuvarla(Math.max(-5000, Math.min(5000, kv))); }
    } else if (is_.tur === "ciz") {
        const o = ttOge(is_.id);
        if (ttSekilMi(o) || o.tur === "cerceve") { let gx = ttIzgara(p.x) - is_.x, gy = ttIzgara(p.y) - is_.y;
            if (e.shiftKey) { const m = Math.max(Math.abs(gx), Math.abs(gy)); gx = m * (gx < 0 ? -1 : 1); gy = m * (gy < 0 ? -1 : 1); }      /* Shift: kare / daire */
            /* YAKALAMA (çizerken): çekilen köşe öteki şekillerin kenarına / ortasına, boy öteki şekillerin boyuna oturur */
            TT.kilavuz = [];
            if (TT.ayar.kilavuz && !TT.ayar.yapis && !e.shiftKey && !e.ctrlKey && !e.metaKey && o.tur !== "cerceve") {
                if (!is_.adayB) { const xs = [], ys = [], gs = [], hs = [];
                    TT.acik.ogeler.slice(-400).forEach(q => { if (q.id === o.id || !(ttSekilMi(q) || q.tur === "resim" || q.tur === "cerceve")) return; const b = ttDisKutu(q); xs.push(b[0], b[0] + b[2] / 2, b[0] + b[2]); ys.push(b[1], b[1] + b[3] / 2, b[1] + b[3]); if (q.tur !== "cerceve") { gs.push(q.g); hs.push(q.h); } });
                    is_.adayB = [xs, ys, gs, hs]; }
                const tol = 6 / g.z, yakin = (v, l) => { let en = null; l.forEach(a => { const f = a - v; if (Math.abs(f) < tol && (en === null || Math.abs(f) < Math.abs(en))) en = f; }); return en; };
                if (Math.abs(gx) * g.z > 12) { let f = yakin(Math.abs(gx), is_.adayB[2]);
                    if (f !== null) { gx += f * (gx < 0 ? -1 : 1); TT.kilavuz.push({ x: is_.x }, { x: is_.x + gx }); }
                    else { f = yakin(is_.x + gx, is_.adayB[0]); if (f !== null) { gx += f; TT.kilavuz.push({ x: is_.x + gx }); } } }
                if (Math.abs(gy) * g.z > 12) { let f = yakin(Math.abs(gy), is_.adayB[3]);
                    if (f !== null) { gy += f * (gy < 0 ? -1 : 1); TT.kilavuz.push({ y: is_.y }, { y: is_.y + gy }); }
                    else { f = yakin(is_.y + gy, is_.adayB[1]); if (f !== null) { gy += f; TT.kilavuz.push({ y: is_.y + gy }); } } }
            }
            o.x = ttYuvarla(Math.min(is_.x, is_.x + gx)); o.y = ttYuvarla(Math.min(is_.y, is_.y + gy)); o.g = ttYuvarla(Math.max(1, Math.abs(gx))); o.h = ttYuvarla(Math.max(1, Math.abs(gy))); }
        else if (o.tur === "kalem") { const son = o.noktalar[o.noktalar.length - 1];
            if (o.noktalar.length < TT.sinir.nokta && Math.hypot(p.x - son[0], p.y - son[1]) * g.z >= 2.5) o.noktalar.push([ttYuvarla(p.x), ttYuvarla(p.y)]); }
        else { const q = e.shiftKey ? ttAciYapis([o.x1, o.y1], [p.x, p.y]) : [ttIzgara(p.x), ttIzgara(p.y)]; o.x2 = ttYuvarla(q[0]); o.y2 = ttYuvarla(q[1]); }
    }
    ttOklariGuncelle();
    ttCizIste();
}
const TT_ILK_BOYUT = { cerceve: [420, 280], kutu: [180, 70], elips: [180, 70], karo: [180, 100], ucgen: [150, 120], silindir: [120, 140], paralel: [190, 80], altigen: [190, 100], yildiz: [160, 150], balon: [190, 110], bulut: [200, 120], not: [150, 150] };
function ttBirakFare(e) {
    const is_ = TT.is, alan = ttEl(".tt-alan");
    if (!is_ || !TT.acik) return;
    TT.is = null;
    TT.kilavuz = [];
    try { alan.releasePointerCapture(e.pointerId); } catch (hata) { /* yakalanmamış */ }
    const p = ttYer(e);
    if (is_.tur === "kaydir") {
        /* SUNUMDA tahtaya (sürüklemeden) tıklamak sonraki durağa geçer */
        if (TT.sunum && e.button === 0 && Math.hypot(p.sx - is_.sx, p.sy - is_.sy) < 4) { ttSunumGit(TT.sunum.no + 1); return; }
        if (is_.oynadi) ttDegisti(true); ttCiz(); return; }
    if (is_.tur === "sil") {
        if (is_.idler.size) { ttIslemBas(); TT.acik.ogeler = TT.acik.ogeler.filter(o => !is_.idler.has(o.id)); TT.secili = TT.secili.filter(id => !is_.idler.has(id)); ttDegisti(); }
        ttCiz();
        return;
    }
    if (is_.tur === "alan") {
        if (!is_.kutu && is_.kilitli) TT.secili = [is_.kilitli];
        else if (!is_.kutu && TT.arac === "sec") {
            /* boş yere ÇİFT TIKLAMA: oraya yazı yazılır */
            const simdi = Date.now(), cift = TT.sonTik && TT.sonTik.id === "" && simdi - TT.sonTik.zaman < 450 && Math.hypot(p.sx - TT.sonTik.sx, p.sy - TT.sonTik.sy) < 6;
            TT.sonTik = cift ? null : { id: "", zaman: simdi, sx: p.sx, sy: p.sy };
            if (cift && TT.acik.ogeler.length < TT.sinir.oge) { ttYaziOlustur(p); return; }
        }
        ttCiz();
        return;
    }
    if (is_.tur === "ciz") {
        const o = ttOge(is_.id);
        let tut = true;
        if (ttSekilMi(o) || o.tur === "cerceve") { if (!is_.oynadi || o.g < 8 || o.h < 8) { const b = TT_ILK_BOYUT[o.tur] || [180, 70]; o.g = b[0]; o.h = b[1]; o.x = ttYuvarla(ttIzgara(is_.x - o.g / 2)); o.y = ttYuvarla(ttIzgara(is_.y - o.h / 2)); }
            /* çerçeve EN ARKAYA konur: içine çizilenler üstünde kalsın */
            if (o.tur === "cerceve") TT.acik.ogeler = [o].concat(TT.acik.ogeler.filter(x => x.id !== o.id)); }
        else if (o.tur === "kalem") tut = is_.oynadi && o.noktalar.length > 2;
        else { const s = ttSekilAltinda(o.x2, o.y2, o.bas); if (s && !s.kilit) o.son = s.id; tut = is_.oynadi && (Math.hypot(o.x2 - o.x1, o.y2 - o.y1) >= 8 || (o.bas && o.son));
            if (tut && o.egri === "egri") o.kavis = ttYuvarla(Math.max(20, Math.hypot(o.x2 - o.x1, o.y2 - o.y1) * 0.2)); }
        if (!tut) { TT.acik.ogeler = TT.acik.ogeler.filter(x => x.id !== o.id); ttCiz(); return; }
        ttGecmiseYaz(is_.ani);
        if (TT.ayar.aracKilit) TT.secili = []; else { TT.secili = [o.id]; TT.arac = "sec"; }      /* araç kilidi açıksa aynı araçla çizmeye devam edilir */
        ttDegisti(); ttCiz();
        return;
    }
    if (!is_.oynadi && is_.tur === "ara") {
        /* köşe tutamağı sürüklenmedi: yeni eklenen köşe geri alınır; var olan köşeye ÇİFT TIKLAMA köşeyi kaldırır */
        if (is_.yeni) TT.acik.ogeler = JSON.parse(is_.ani);
        else { const simdi = Date.now(), kim = "ara:" + is_.id + ":" + is_.i, cift = TT.sonTik && TT.sonTik.id === kim && simdi - TT.sonTik.zaman < 450;
            TT.sonTik = cift ? null : { id: kim, zaman: simdi };
            if (cift) { ttIslemBas(); ttKoseKaldir(ttOge(is_.id), is_.i); ttOklariGuncelle(); ttDegisti(); } }
        ttCiz();
        return;
    }
    if (!is_.oynadi) {
        if (is_.kopya) { TT.acik.ogeler = JSON.parse(is_.ani); const asil = ttOge(is_.id); TT.secili = asil ? ttGrupUyeleri(asil) : []; }      /* Alt ile tıklandı ama sürüklenmedi: kopya kalmaz */
        /* ÇİFT TIKLAMA: aynı öğeye, sürüklemeden, kısa arayla İKİ TAM tıklama yazısını açar. (Fare tahtaya «yakalandığı»
           için tarayıcının dblclick olayı öğeyi değil tahtayı gösterir; bu yüzden burada sayılır. Tıklayıp hemen
           sürüklemek çift tıklama DEĞİLDİR.) */
        if (is_.tur === "tasi" && !is_.shift && !is_.kopya) {
            const simdi = Date.now(), cift = TT.sonTik && TT.sonTik.id === is_.id && simdi - TT.sonTik.zaman < 450;
            TT.sonTik = cift ? null : { id: is_.id, zaman: simdi };
            if (cift && ttOge(is_.id)) { TT.secili = [is_.id]; ttYaziAc(is_.id); return; }
        }
        ttCiz();
        return;
    }
    TT.sonTik = null;
    if (is_.tur === "boyut" || is_.tur === "olcek") TT.secili.forEach(id => { const o = ttOge(id); if (o) ttMetneSigdir(o); });      /* şekil, yazısının sığmayacağı kadar küçültülemez */
    if (is_.tur === "ara") {                             /* köşe, iki komşusunu birleştiren doğrunun üstüne bırakılırsa kalkar (çizgi orada düzleşir) */
        const o = ttOge(is_.id), nk = ttCizgiGeo(o).cok, q = nk && nk[is_.i], n = nk && nk[is_.i + 1], w = nk && nk[is_.i + 2];
        if (q && n && w) { const l = Math.hypot(w[0] - q[0], w[1] - q[1]) || 1, uzak = Math.abs((n[0] - q[0]) * (w[1] - q[1]) - (n[1] - q[1]) * (w[0] - q[0])) / l, t = ((n[0] - q[0]) * (w[0] - q[0]) + (n[1] - q[1]) * (w[1] - q[1])) / (l * l);
            if (uzak * TT.acik.gorunum.z < 5 && t > 0 && t < 1) ttKoseKaldir(o, is_.i); }
        ttOklariGuncelle();
    }
    if (is_.tur === "uc") { const o = ttOge(is_.id), ucX = is_.tut === "bas" ? o.x1 : o.x2, ucY = is_.tut === "bas" ? o.y1 : o.y2, s = ttSekilAltinda(ucX, ucY, is_.tut === "bas" ? o.son : o.bas); if (s && !s.kilit) o[is_.tut] = s.id; }
    if (ttAni() !== is_.ani) { ttGecmiseYaz(is_.ani); ttDegisti(); }
    ttCiz();
}
/* Klavye: Tasarım Tahtası sayfası açıkken, yazı yazılan bir kutunun (ad, anlatım, asistan) DIŞINDAKİ her yerden çalışır;
   araç çubuğundaki bir düğmeye basıldıktan sonra da kısayollar sürer. */
/* Ctrl+S: tahtayı şimdi kaydet. Yakalama aşamasında dinlenir: ad, anlatım ve öğe yazısı kutularının içindeyken de çalışır
   (o kutular tuşları kendileri tüketir); tarayıcının «sayfayı kaydet» penceresi açılmaz. */
document.addEventListener("keydown", e => {
    if (!TT.acik || acikSayfa() !== "tasarim" || !(e.ctrlKey || e.metaKey) || (e.key !== "s" && e.key !== "S")) return;
    if (e.target && e.target.closest && e.target.closest("#rehber-pencere")) return;
    e.preventDefault();
    e.stopPropagation();
    ttYaziKapat(true);
    ttKaydet(true);
}, true);
const ttTusDisi = t => !!t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable || (t.closest && (t.closest("#rehber-pencere") || t.closest("#rehber-dugme"))));
document.addEventListener("keydown", e => {
    if (!TT.acik || acikSayfa() !== "tasarim") return;
    const t = e.target;
    if (ttTusDisi(t)) return;
    if (t && t.tagName === "BUTTON" && (e.key === "Enter" || e.key === " ")) return;
    ttTus(e);
});
/* Boşluk tuşu basılıyken fare tahtayı kaydırır (hangi araç seçili olursa olsun). */
document.addEventListener("keyup", e => { if (e.key === " " && TT.bosluk) { TT.bosluk = false; ttCubukYaz(); } });
window.addEventListener("blur", () => { if (TT.bosluk) { TT.bosluk = false; ttCubukYaz(); } });
function ttTus(e) {
    if (!TT.acik || TT.yazi || TT.ortakAcik) return;       /* (salt okunur ortak tahta görünürken kısayollar kendi tahtamı değiştirmesin) */
    const k = e.key, kk = k.length === 1 ? k.toLowerCase() : k, ctrl = e.ctrlKey || e.metaKey;
    const ye = f => { e.preventDefault(); f(); };
    if (TT.sunum) {                                      /* SUNUM: yalnız gezinme tuşları ve Esc */
        const s = TT.sunum;
        if (k === "Escape") return ye(ttSunumKapat);
        if (k === "ArrowRight" || k === "ArrowDown" || k === "PageDown" || k === " " || k === "Enter") return ye(() => ttSunumGit(s.no + 1));
        if (k === "ArrowLeft" || k === "ArrowUp" || k === "PageUp" || k === "Backspace") return ye(() => ttSunumGit(s.no - 1));
        if (k === "Home") return ye(() => ttSunumGit(0));
        if (k === "End") return ye(() => ttSunumGit(s.duraklar.length - 1));
        return;
    }
    if (TT.surum) {                                      /* önceki sürüme bakılırken: yalnız Esc (kapat), Boşluk (kaydır) ve yakınlık kısayolları */
        if (k === "Escape") return ye(() => { TT.surum = null; ttSurumCiz(); ttCiz(); });
        if (!(k === " " && !ctrl) && !(ctrl && (k === "0" || k === "+" || k === "=" || k === "-")) && !(e.shiftKey && e.code === "Digit1")) return;
    }
    if (k === " " && !ctrl) return ye(() => { if (!TT.bosluk) { TT.bosluk = true; ttCubukYaz(); } });
    if (k === "Delete" || k === "Backspace") return ye(ttSil);
    if (ctrl && kk === "z" && !e.shiftKey) return ye(() => ttGeri(-1));
    if (ctrl && (kk === "y" || (kk === "z" && e.shiftKey))) return ye(() => ttGeri(1));
    if (ctrl && kk === "a") return ye(ttTumunuSec);
    if (ctrl && kk === "d") return ye(ttCogalt);
    /* Tab: seçili şeklin SAĞINA, Shift+Tab: ALTINA okla bağlı yeni şekil (hızlı bağla; fikir haritası gibi klavyeyle ilerlenir) */
    if (k === "Tab" && !ctrl && !e.altKey) { const sk = ttSecililer(); if (sk.length === 1 && ttSekilMi(sk[0]) && !sk[0].kilit && !sk[0].aci && !TT.surum) return ye(() => ttHizliBagla(sk[0], e.shiftKey ? "g" : "d")); }
    if (ctrl && kk === "g") return ye(e.shiftKey ? ttGrupCoz : ttGrupla);
    if (ctrl && e.shiftKey && kk === "l") return ye(() => ttKilit(!ttSecililer().some(o => o.kilit)));
    if (ctrl && kk === "f" && !e.shiftKey) return ye(ttBulAc);
    if (ctrl && kk === "k") { if (TT.secili.length !== 1) return; return ye(() => { TT.bagAcik = true; ttPanelCiz(true); const g_ = ttEl(".tt-bag-giris"); if (g_) g_.focus(); }); }
    if (ctrl && (e.code === "BracketRight" || k === "]")) return ye(() => ttSira(e.shiftKey ? "enone" : "one"));
    if (ctrl && (e.code === "BracketLeft" || k === "[")) return ye(() => ttSira(e.shiftKey ? "enarkaya" : "arkaya"));
    if (ctrl && (k === "0" || e.code === "Digit0")) return ye(() => ttYakinlastir(1 / TT.acik.gorunum.z));
    if (ctrl && (k === "+" || k === "=")) return ye(() => ttYakinlastir(1.2));
    if (ctrl && k === "-") return ye(() => ttYakinlastir(1 / 1.2));
    /* (tahtada seçili öğe yokken Ctrl+C, kopyalanmış öğe yokken Ctrl+V tarayıcıya bırakılır: sayfadaki yazı kopyalanabilsin) */
    if (ctrl && e.altKey && e.code === "KeyC") { if (!TT.secili.length) return; return ye(ttBicimKopyala); }
    if (ctrl && e.altKey && e.code === "KeyV") { if (!TT.bicimPano || !TT.secili.length) return; return ye(ttBicimYapistir); }
    if (ctrl && kk === "c") { if (!TT.secili.length || String(window.getSelection ? window.getSelection() : "")) return; return ye(ttKopyala); }
    if (ctrl && kk === "x") { if (!TT.secili.length) return; return ye(() => { ttKopyala(); ttSil(); }); }
    if (ctrl && kk === "v") { if (!TT.pano) return; return ye(() => ttYapistir()); }
    if (k === "Escape") return ye(() => { if (TT.menu) { TT.menu = null; ttMenuCiz(); return; } if (TT.kirpMod) { TT.kirpMod = ""; ttCiz(); return; } TT.secili = []; TT.arac = "sec"; TT.bagAcik = false; ttCiz(); });
    if (k === "Enter" && TT.secili.length === 1) return ye(() => ttYaziAc(TT.secili[0]));
    const ok = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[k];
    if (ok && TT.secili.length) return ye(() => { const a = e.shiftKey ? 10 : 1, sec = new Set(TT.secili.concat(ttCerceveIci(TT.secili)));
        ttIslemBas();
        TT.acik.ogeler.forEach(o => { if (!sec.has(o.id) || o.kilit) return;
            if (ttCizgiMi(o) && ((o.bas && !sec.has(o.bas)) || (o.son && !sec.has(o.son)))) return;
            ttOtele(o, ok[0] * a, ok[1] * a); });
        ttDegisti(); ttCiz(); });
    if (ctrl || e.altKey) return;
    if (e.shiftKey && kk === "h") return ye(() => ttCevir(true));
    if (e.shiftKey && kk === "v") return ye(() => ttCevir(false));
    if (e.shiftKey && e.code === "Digit1") return ye(() => ttSigdir());
    if (k === "?") return ye(() => ttMenuAc("kisayol"));
    if (e.shiftKey) return;
    if (kk === "q") return ye(() => ttAyar("aracKilit"));
    if (kk === "g") return ye(() => { ttDesenDegis(); ttMenuCiz(); });
    if (kk === "i") return ye(() => { const g_ = ttEl(".tt-resim-giris"); if (g_) g_.click(); });
    if (kk === "f") return ye(() => ttAracKoy("cerceve"));
    const arac = TT_ARACLAR.find(x => (x[2] && x[2] === k) || x[3].toLowerCase() === kk);
    if (arac) return ye(() => ttAracKoy(arac[0]));
}
/* ---- BAĞLANTI: web adresi (yeni sekmede açılır) ya da İÇ BAĞLANTI: «amp:adim/<çalışma>/<adım>» (akışta o adım),
   «amp:not/<kimlik>» (not), «amp:tahta/<kimlik>» (başka tahta). İç bağlantı uygulamanın içinde gezdirir; hedef yoksa
   (silinmiş not / tahta) o sayfa kendi hatasını yazar. ---- */
function ttBagCoz(bag) {
    const m = /^amp:(adim)\/(v\d{1,6})\/([a-z0-9_]{1,40})$/i.exec(bag || "") || /^amp:(not|tahta)\/([a-f0-9]{8,32})$/i.exec(bag || "");
    return !m ? { tur: "web" } : m[1].toLowerCase() === "adim" ? { tur: "adim", calisma: m[2], adim: m[3] } : { tur: m[1].toLowerCase(), id: m[2] };
}
function ttBagAdi(bag) {
    const c = ttBagCoz(bag);
    if (c.tur === "web") return bag || "";
    if (c.tur === "adim") { const el = document.querySelector('#sohbet [data-adim="' + c.adim + '"] .blok-ad'); return "Adım: " + calismaAdiYaz(c.calisma) + (el && c.calisma === OTURUM_ID ? " · " + el.textContent.trim() : ""); }
    const k = (c.tur === "not" ? NT.notlar : TT.tahtalar).find(x => x.id === c.id);
    return (c.tur === "not" ? "Not: " : "Tahta: ") + (k ? k.ad : "açmak için basın");
}
function ttBagAc(bag) {
    const c = ttBagCoz(bag);
    if (c.tur === "web") { if (/^https?:\/\//i.test(bag || "")) window.open(bag, "_blank", "noopener"); return; }
    if (TT.sunum) ttSunumKapat();
    ttBirak().then(() => {
        if (c.tur === "adim") ntAdimaGit({ calisma: c.calisma, adim: c.adim });
        else if (c.tur === "not") { NT.bekleyenAc = c.id; sayfaAc("notlar"); }
        else if (TT.acik && TT.acik.id !== c.id) ttAc(c.id);
    });
}
/* ---- TAHTADA BUL (Ctrl+F): şekil, yazı, ok ve çerçeve yazılarında arama (büyük / küçük harf ayrımı yok). Eşleşen öğe
   SEÇİLİR ve görünen alanın ortasına getirilir (çok uzaktan bakılıyorsa okunur boya yaklaştırılır); Enter / Shift+Enter ile
   gezilir, Esc kapatır. Çizim değişmez. ---- */
function ttBulTara() {
    const b = TT.bul, q = String(b.aranan || "").trim().toLocaleLowerCase("tr-TR");
    b.esler = q && TT.acik ? TT.acik.ogeler.filter(o => String(o.metin || "").toLocaleLowerCase("tr-TR").indexOf(q) !== -1).map(o => o.id) : [];
    if (b.no >= b.esler.length) b.no = 0;
}
function ttBulGit(yon) {
    const b = TT.bul;
    ttBulTara();
    if (!b.esler.length) { ttBulCiz(); return; }
    if (yon) b.no = (b.no + yon + b.esler.length) % b.esler.length;
    const o = ttOge(b.esler[b.no]), alan = ttEl(".tt-alan"), g = TT.acik.gorunum;
    if (o && alan) { const k = ttDisKutu(o);
        if (g.z < 0.6) g.z = 1;
        g.x = alan.clientWidth / 2 - (k[0] + k[2] / 2) * g.z; g.y = alan.clientHeight / 2 - (k[1] + k[3] / 2) * g.z;
        TT.arac = "sec"; TT.secili = [o.id];
        ttDegisti(true); ttCiz(); }
    ttBulCiz();
}
function ttBulCiz() {
    const kap = ttEl(".tt-ada-bul"), b = TT.bul;
    if (!kap) return;
    kap.hidden = !b.acik || !!TT.sunum;
    if (kap.hidden) { kap.textContent = ""; return; }
    let giris = kap.querySelector(".tt-bul-giris");
    if (!giris) {
        kap.textContent = "";
        giris = document.createElement("input"); giris.type = "search"; giris.className = "tt-bul-giris"; giris.placeholder = "Tahtada bul"; giris.setAttribute("aria-label", "Tahtadaki yazılarda ara"); giris.value = b.aranan || "";
        giris.oninput = () => { b.aranan = giris.value; b.no = 0; ttBulGit(0); };
        giris.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); ttBulGit(e.shiftKey ? -1 : 1); } else if (e.key === "Escape") { e.preventDefault(); ttBulKapat(); } };
        const dg = (yazi, sinif, ipucu, tikla) => { const d_ = gpDugme(yazi, sinif, tikla, ipucu); d_.addEventListener("pointerdown", e => e.stopPropagation()); return d_; };
        kap.append(giris, elYap("span", "kts-cip gri tt-bul-sayi", ""), dg("Önceki", "tt-bul-onceki", "Önceki eşleşme (Shift+Enter)", () => ttBulGit(-1)), dg("Sonraki", "tt-bul-sonraki", "Sonraki eşleşme (Enter)", () => ttBulGit(1)), dg("Kapat", "tt-bul-kapat", "Aramayı kapat (Esc)", ttBulKapat));
    }
    const say = kap.querySelector(".tt-bul-sayi"), var_ = b.esler.length > 0;
    say.textContent = !String(b.aranan || "").trim() ? "" : var_ ? ftBinlik(b.no + 1) + " / " + ftBinlik(b.esler.length) : "Eşleşme yok";
    say.hidden = !say.textContent;
    kap.querySelectorAll(".tt-bul-onceki, .tt-bul-sonraki").forEach(d_ => { d_.disabled = b.esler.length < 2; });
}
function ttBulAc() { TT.bul.acik = true; ttBulTara(); ttBulCiz(); const g = ttEl(".tt-bul-giris"); if (g) { g.focus(); g.select(); } }
function ttBulKapat() { TT.bul.acik = false; ttBulCiz(); const a = ttEl(".tt-alan"); if (a) a.focus({ preventScroll: true }); }
function ttTumunuSec() { TT.arac = "sec"; TT.secili = TT.acik.ogeler.filter(o => !o.kilit).map(o => o.id); ttCiz(); }
/* Tahtanın zemini ("" beyaz, hazır ad ya da "#rrggbb") ve deseni ("" düz, nokta, cizgi, kare): tahtayla kaydedilir. */
function ttZemin(alan_, deger) {
    const g = TT.acik.gorunum;
    if (deger) g[alan_] = deger; else delete g[alan_];
    if (alan_ === "desen" && deger) { TT.ayar.sonDesen = deger; ttTercihYaz(); }
    ttDegisti(true); ttCiz();
}
const ttDesenDegis = () => ttZemin("desen", TT.acik.gorunum.desen ? "" : TT.ayar.sonDesen || "nokta");
function ttAyar(ad, deger) { TT.ayar[ad] = deger === undefined ? !TT.ayar[ad] : deger; ttTercihYaz(); ttMenuCiz(); ttCiz(); }
/* ---- dışa aktarma: PNG, SVG, dosya ---- */
/* İndirilen dosyanın adı: tahtanın adı, Türkçe harfler sadeleştirilmiş, boşluklar alt çizgi (kayıt klasöründeki dosya
   adıyla aynı biçim; her tarayıcıda ve dosya sisteminde sorunsuz). */
const ttDosyaAdi = ad => { const tr = { "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "Ç": "C", "Ğ": "G", "İ": "I", "Ö": "O", "Ş": "S", "Ü": "U" };
    return String(ad || "").replace(/[çğıöşüÇĞİÖŞÜ]/g, h => tr[h]).replace(/[^A-Za-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "tahta"; };
const ttIndir = (blob, ad) => { const u = URL.createObjectURL(blob), l = document.createElement("a"); l.href = u; l.download = ad; document.body.appendChild(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 2000); };
/* Çizimin tamamı, kendi başına açılabilen bir SVG olarak (renkler ve yazı tipleri öğelerin üstüne yazılıdır). */
/* Başka bir tahtanın (açık olmayan) çizimi: nota gömülü tahtanın küçük resmi için. Çizim kodu açık tahtaya göre çalıştığı için
   tahta bir anlığına «açık» sayılır ve hemen eski haline dönülür (ekran yeniden çizilmez). Döner: ttDisariSvg ile aynı (boşsa null). */
function ttOnizlemeSvg(t) {
    const eski = TT.acik, eskiYazi = TT.yazi;
    TT.acik = { id: t.id, ad: t.ad, ogeler: Array.isArray(t.ogeler) ? t.ogeler : [], gorunum: Object.assign({ x: 0, y: 0, z: 1 }, t.gorunum || {}) };
    TT.yazi = null;
    try { return ttDisariSvg(); } catch (e) { return null; } finally { TT.acik = eski; TT.yazi = eskiYazi; }
}
function ttDisariSvg(secim) {
    const a = TT.acik, cizilen = secim && secim.length ? secim : a ? a.ogeler : [];      /* secim: yalnız bu öğeler (seçimi indirme / kopyalama) */
    if (!a || !cizilen.length) return null;
    ttYaziKapat(true);
    const s = ttSinir(cizilen), C = ttRenkler(), bosluk = 24, en = Math.ceil(s[2] + 2 * bosluk), yuk = Math.ceil(s[3] + 2 * bosluk);
    const svg = ttSvg("svg", { xmlns: TT_NS, width: en, height: yuk, viewBox: ttN(s[0] - bosluk) + " " + ttN(s[1] - bosluk) + " " + en + " " + yuk });
    svg.appendChild(ttSvg("rect", { x: ttN(s[0] - bosluk), y: ttN(s[1] - bosluk), width: en, height: yuk, fill: C.zemin }));
    if (a.gorunum.desen) {                               /* tahtanın deseni de çıktıya girer */
        const ds = ttSvg("defs"), pt = ttSvg("pattern", { id: "tt-desen", width: TT_IZGARA, height: TT_IZGARA, patternUnits: "userSpaceOnUse" }), dr = ttParlak(C.zemin) < 0.5 ? "#ffffff" : "#000000", oz = { stroke: dr, "stroke-opacity": 0.2, "stroke-width": 1, fill: "none" };
        if (a.gorunum.desen === "nokta") pt.appendChild(ttSvg("circle", { cx: TT_IZGARA / 2, cy: TT_IZGARA / 2, r: 1.1, fill: dr, "fill-opacity": 0.25 }));
        else if (a.gorunum.desen === "milim") { const B = TT_IZGARA * 5; pt.setAttribute("width", B); pt.setAttribute("height", B); let ince = "";
            for (let i = 1; i < 5; i++) ince += "M0 " + (i * TT_IZGARA + 0.5) + "H" + B + "M" + (i * TT_IZGARA + 0.5) + " 0V" + B;
            pt.appendChild(ttSvg("path", Object.assign({ d: ince }, oz, { "stroke-opacity": 0.1 }))); pt.appendChild(ttSvg("path", Object.assign({ d: "M0 0.5H" + B + "M0.5 0V" + B }, oz, { "stroke-opacity": 0.26 }))); }
        else if (a.gorunum.desen === "izo") { const W = ttN(TT_IZGARA * Math.sqrt(3)), H = TT_IZGARA, y = W / 2; pt.setAttribute("width", W); pt.setAttribute("height", H);
            pt.appendChild(ttSvg("path", Object.assign({ d: "M0 " + H / 2 + "L" + y + " 0L" + W + " " + H / 2 + "L" + y + " " + H + "ZM" + y + " 0V" + H + "M0.5 0V" + H }, oz))); }
        else pt.appendChild(ttSvg("path", Object.assign({ d: a.gorunum.desen === "kare" ? "M0 0.5H" + TT_IZGARA + "M0.5 0V" + TT_IZGARA : "M0 0.5H" + TT_IZGARA }, oz)));
        ds.appendChild(pt); svg.appendChild(ds);
        svg.appendChild(ttSvg("rect", { x: ttN(s[0] - bosluk), y: ttN(s[1] - bosluk), width: en, height: yuk, fill: "url(#tt-desen)", "class": "tt-desen-kat" }));
    }
    cizilen.forEach(o => svg.appendChild(ttOgeCiz(o, C, false)));
    svg.querySelectorAll(".tt-bag-rozet, .tt-yorum-rozet").forEach(x => x.remove());
    return { svg: new XMLSerializer().serializeToString(svg), en: en, yuk: yuk };
}
function ttSvgIndir() { return ttResimlerHazir().then(() => { const d = ttDisariSvg(); if (d) ttIndir(new Blob([d.svg], { type: "image/svg+xml;charset=utf-8" }), ttDosyaAdi(TT.acik.ad) + ".svg"); }); }
function ttPng() { return ttResimlerHazir().then(() => ttPngCiz()); }
/* Çizimin (ya da yalnız SEÇİLEN öğelerin) PNG'si: Promise<Blob | null>. */
function ttPngBlob(secim) {
    const d = ttDisariSvg(secim);
    if (!d) return Promise.resolve(null);
    return new Promise(coz => { const img = new Image(), kat = Math.min(2, 8000 / Math.max(d.en, d.yuk));
        img.onload = () => { try { const c = document.createElement("canvas");
            c.width = Math.round(d.en * kat); c.height = Math.round(d.yuk * kat);
            c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
            c.toBlob(b => coz(b || null), "image/png"); } catch (e) { coz(null); } };
        img.onerror = () => coz(null);
        img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(d.svg); });
}
function ttPngCiz(secim) {
    const ad = TT.acik ? TT.acik.ad : "";
    return ttPngBlob(secim).then(b => { if (b) ttIndir(b, ttDosyaAdi(ad) + (secim && secim.length ? "-secim" : "") + ".png"); else if (TT.acik && TT.acik.ogeler.length) { TT.hata = "Görsel oluşturulamadı."; ttHataYaz(); } });
}
/* SEÇİMİ PNG İNDİR / RESİM OLARAK KOPYALA: yalnız seçilen öğeler (seçim yoksa çizimin tamamı) resme çevrilir. Kopyalanan resim
   e-postaya, sunuya ya da belgeye yapıştırılır. Pano izni yoksa (uygulama başka bir sayfanın çerçevesinde olabilir) nedeni yazılır. */
function ttSecimPng() { const sec = ttSecililer(); return ttResimlerHazir().then(() => ttPngCiz(sec)); }
function ttResimKopyala() {
    const sec = ttSecililer();
    return ttResimlerHazir().then(() => ttPngBlob(sec)).then(b => {
        if (!b) { TT.hata = "Görsel oluşturulamadı."; ttHataYaz(); return false; }
        if (!navigator.clipboard || !navigator.clipboard.write || typeof ClipboardItem === "undefined") throw new Error("pano yok");
        return navigator.clipboard.write([new ClipboardItem({ "image/png": b })]).then(() => { TT.bilgi = sec.length ? "Seçim resim olarak kopyalandı." : "Çizim resim olarak kopyalandı."; ttBilgiYaz(); return true; });
    }).catch(() => { TT.hata = "Resim panoya kopyalanamadı (tarayıcı izin vermedi); «PNG İndir» ile indirebilirsiniz."; ttHataYaz(); return false; });
}
/* Kısa bilgi notu (kopyalandı ...): hata satırının yerinde, birkaç saniye görünür. */
function ttBilgiYaz() {
    const h = ttEl(".tt-hata");
    if (!h || !TT.bilgi) return;
    TT.hata = "";
    ttHataYaz();
    clearTimeout(TT.bilgiZaman);
    TT.bilgiZaman = setTimeout(() => { TT.bilgi = ""; ttHataYaz(); }, Math.max(3500, TT.bilgi.length * 70));      /* (uzun mesaj okunacak kadar durur) */
}
/* ---- BİÇİMİ KOPYALA / YAPIŞTIR (Ctrl+Alt+C / Ctrl+Alt+V): seçili ilk öğenin biçimi (renk, zemin, dolgu, kalınlık, çizgi türü,
   tarz, köşe, saydamlık, yazı tipi / boyu / hizası, ok uçları ve biçimi) alınır; seçili öğelere, türüne UYAN alanlarıyla
   uygulanır. Yazı, boyut ve konum kopyalanmaz. Tek geri alma adımıdır. ---- */
const TT_BICIM_ALAN = ["renk", "kalin", "zemin", "dolgu", "dolgu_tur", "cizgi", "tarz", "kose", "opak", "yt", "boy", "hiza", "uc_bas", "uc_son", "egri"];
function ttBicimKopyala() {
    const o = ttSecililer()[0];
    if (!o || o.tur === "resim" || o.tur === "cerceve") return;
    TT.bicimPano = { tur: o.tur, deger: {} };
    TT_BICIM_ALAN.forEach(a => { if (o[a] !== undefined) TT.bicimPano.deger[a] = o[a]; });
    TT.bilgi = "Biçim kopyalandı."; ttBilgiYaz();
}
function ttBicimYapistir() {
    const b = TT.bicimPano, sec = ttSecililer().filter(o => !o.kilit && o.tur !== "resim" && o.tur !== "cerceve");
    if (!b || !sec.length) return;
    const kaynakSekil = TT_SEKIL.indexOf(b.tur) !== -1, kaynakCizgi = TT_CIZGI.indexOf(b.tur) !== -1;
    ttIslemBas();
    sec.forEach(o => { const sekil = ttSekilMi(o), cizgi = ttCizgiMi(o), yazi = o.tur === "yazi";
        const uyan = a => a === "renk" || a === "opak" ? true : a === "kalin" || a === "cizgi" || a === "tarz" ? !yazi
            : a === "zemin" || a === "dolgu" || a === "dolgu_tur" || a === "kose" ? sekil && kaynakSekil : a === "yt" || a === "hiza" ? (sekil || yazi) && (kaynakSekil || b.tur === "yazi")
            : a === "boy" ? (sekil && kaynakSekil) || (yazi && b.tur === "yazi") : cizgi && kaynakCizgi && !(a === "egri" && o.ara);
        TT_BICIM_ALAN.forEach(a => { if (!uyan(a)) return;
            if (b.deger[a] === undefined) { if (a === "dolgu") o.dolgu = false; else if (a !== "renk" && a !== "kalin") delete o[a]; }
            else if (a === "hiza" && yazi && b.deger[a] === "sol") delete o.hiza; else o[a] = b.deger[a]; });
        if (sekil) ttMetneSigdir(o); });
    ttOklariGuncelle(); ttDegisti(); ttCiz();
}
/* ---- ŞEKLİ DEĞİŞTİR: seçili şekillerin türü değişir (dikdörtgen → elips ...); yazısı, yeri, boyu, biçimi ve okları kalır.
   Yazı yeni şekle sığmıyorsa şekil aşağı doğru uzar. ---- */
function ttSekilDegistir(tur) {
    const sec = ttSecililer().filter(o => ttSekilMi(o) && !o.kilit && o.tur !== tur);
    if (!sec.length || TT_SEKIL.indexOf(tur) === -1) return;
    ttIslemBas();
    sec.forEach(o => { o.tur = tur; if (tur === "elips" || tur === "silindir" || tur === "bulut") delete o.kose; ttMetneSigdir(o); });
    ttOklariGuncelle(); ttDegisti(); ttCiz();
}
/* Tahta dosyası: öğeler, zemin / desen ve kullanılan resimlerin verisi (dosya tek başına taşınabilsin). */
function ttDosyaKaydet() {
    return ttResimlerHazir().then(() => { const a = TT.acik, gorseller = {};
        if (!a) return;
        a.ogeler.forEach(o => { if (o.tur === "resim" && ttResimAl(o.gorsel).durum === "tamam") gorseller[o.gorsel] = ttResimAl(o.gorsel).veri; });
        const veri = { tur: "amp-tasarim-tahtasi", surum: 1, ad: a.ad, ogeler: a.ogeler, gorseller: gorseller };
        if (a.gorunum.zemin) veri.zemin = a.gorunum.zemin;
        if (a.gorunum.desen) veri.desen = a.gorunum.desen;
        ttIndir(new Blob([JSON.stringify(veri)], { type: "application/json" }), ttDosyaAdi(a.ad) + ".tahta.json"); });
}
/* Dosyadan gelen öğe: yalnız bilinen alanlar alınır, sayılar denetlenir, kimlik yeniden verilir (bozuk öğe atlanır). */
function ttOgeTemiz(o) {
    const s = TT.sinir;
    if (!o || typeof o !== "object" || s.sekiller.concat(["yazi", "ok", "cizgi", "kalem", "resim", "cerceve"]).indexOf(o.tur) === -1) return null;
    const sayi = v => typeof v === "number" && isFinite(v) && Math.abs(v) < 200000, t = { id: ttKimlik(), tur: o.tur, renk: s.renkler.indexOf(o.renk) !== -1 || TT_HEX.test(String(o.renk)) ? o.renk : "siyah" };
    const al = adlar => adlar.every(ad => { if (!sayi(o[ad])) return false; t[ad] = ttYuvarla(o[ad]); return true; }), yazi = n => String(o.metin || "").replace(/\r/g, "").slice(0, n);
    if (o.tur !== "yazi") t.kalin = s.kalinliklar.indexOf(o.kalin) !== -1 ? o.kalin : 2;
    if (ttSekilMi(o)) { if (!al(["x", "y", "g", "h"]) || o.g < 4 || o.h < 4) return null; t.metin = yazi(s.metin[o.tur] || 500); t.dolgu = !!o.dolgu; }
    else if (o.tur === "resim") { if (!al(["x", "y", "g", "h"]) || o.g < 4 || o.h < 4 || !/^[a-f0-9]{16}$/.test(String(o.gorsel || ""))) return null; t.gorsel = o.gorsel; delete t.kalin; }
    else if (o.tur === "cerceve") { if (!al(["x", "y", "g", "h"]) || o.g < 4 || o.h < 4) return null; t.metin = String(o.metin || "").replace(/\s+/g, " ").trim().slice(0, 80); }
    else if (o.tur === "yazi") { if (!al(["x", "y"])) return null; t.metin = yazi(s.metin.yazi); if (!t.metin.trim()) return null; t.boy = s.yazi_boylari.indexOf(o.boy) !== -1 ? o.boy : 18; if (sayi(o.g) && o.g >= 20) t.g = ttYuvarla(o.g); }
    else if (ttCizgiMi(o)) { if (!al(["x1", "y1", "x2", "y2"])) return null; t.bas = ""; t.son = ""; t.metin = yazi(s.metin.ok);
        if (Array.isArray(o.ara) && o.ara.length && o.ara.length <= TT_ARA_EN_COK && o.ara.every(q => Array.isArray(q) && q.length === 2 && sayi(q[0]) && sayi(q[1]))) t.ara = o.ara.map(q => [ttYuvarla(q[0]), ttYuvarla(q[1])]); }
    else { const n = o.noktalar; if (!Array.isArray(n) || n.length < 2 || n.length > s.nokta || !n.every(q => Array.isArray(q) && q.length === 2 && sayi(q[0]) && sayi(q[1]))) return null; t.noktalar = n.map(q => [ttYuvarla(q[0]), ttYuvarla(q[1])]); }
    if (o.tur === "resim" && Array.isArray(o.kirp) && o.kirp.length === 4 && o.kirp.every(v => typeof v === "number" && v >= 0 && v <= 0.95) && o.kirp[0] + o.kirp[2] <= 0.95 && o.kirp[1] + o.kirp[3] <= 0.95 && o.kirp.some(v => v > 0)) t.kirp = o.kirp.map(v => Math.round(v * 10000) / 10000);
    ["aci", "opak", "tarz", "tohum", "kavis"].forEach(ad => { if (sayi(o[ad]) || (ad === "tohum" && typeof o[ad] === "number" && isFinite(o[ad]))) t[ad] = o[ad]; });
    ["grup", "cizgi", "bag", "zemin", "dolgu_tur", "kose", "yt", "hiza", "uc_bas", "uc_son", "egri"].forEach(ad => { if (typeof o[ad] === "string" && o[ad] && o[ad].length <= 2000) t[ad] = o[ad]; });
    if (ttSekilMi(o) && s.yazi_boylari.indexOf(o.boy) !== -1) t.boy = o.boy;
    if (t.zemin && s.renkler.indexOf(t.zemin) === -1 && !TT_HEX.test(t.zemin)) delete t.zemin;
    if (o.kilit === true) t.kilit = true;
    return t;
}
function ttDosyaOgeleri(veri) {
    if (!veri || veri.tur !== "amp-tasarim-tahtasi" || !Array.isArray(veri.ogeler)) return null;
    const harita = {}, grup = {}, cift = [];
    veri.ogeler.slice(0, TT.sinir.oge).forEach(o => { const t = ttOgeTemiz(o); if (!t) return; if (typeof o.id === "string") harita[o.id] = t.id; cift.push([t, o]); });
    return cift.map(c => { const t = c[0];
        if (ttCizgiMi(t)) { t.bas = harita[c[1].bas] || ""; t.son = harita[c[1].son] || ""; }
        if (t.grup) { grup[t.grup] = grup[t.grup] || ttKimlik(); t.grup = grup[t.grup]; }
        return t; });
}
/* Dosyadaki çizim AÇIK TAHTAYA EKLENİR (görünen alanın ortasına); tahtadaki çizim silinmez. */
function ttDosyaOku(dosya) {
    if (!dosya || !TT.acik) return;
    const hata = m => { TT.hata = m; ttHataYaz(); };
    if (dosya.size > 40000000) return hata("Dosya çok büyük (en çok 40 MB).");
    const okur = new FileReader();
    okur.onerror = () => hata("Dosya okunamadı.");
    okur.onload = () => {
        let ogeler = null, veri = null;
        try { veri = JSON.parse(String(okur.result)); ogeler = ttDosyaOgeleri(veri); } catch (e) { ogeler = null; }
        if (!ogeler || !ogeler.length) return hata("Bu dosya bir tahta dosyası değil ya da içinde çizim yok.");
        const gv = veri.gorseller && typeof veri.gorseller === "object" ? veri.gorseller : {}, tahta = TT.acik.id;
        ttResimleriAktar(ogeler, id => gv[id]).then(l => { if (!TT.acik || TT.acik.id !== tahta) return; if (!l.length) return hata("Dosyadaki resimler eklenemedi."); yerlestir(l); });
    };
    const yerlestir = ogeler => {
        const yedek = TT.acik.ogeler;
        TT.acik.ogeler = yedek.concat(ogeler);
        const s = ttSinir(ogeler);
        TT.acik.ogeler = yedek;
        const alan = ttEl(".tt-alan"), g = TT.acik.gorunum, dx = ttYuvarla(((alan ? alan.clientWidth : 800) / 2 - g.x) / g.z - s[0] - s[2] / 2), dy = ttYuvarla(((alan ? alan.clientHeight : 500) / 2 - g.y) / g.z - s[1] - s[3] / 2);
        ogeler.forEach(o => ttOtele(o, dx, dy));
        TT.hata = ""; ttHataYaz();
        ttEkle(ogeler);
    };
    okur.readAsText(dosya);
}
/* ---- menüler: ana menü, öteki şekiller, sağ tık menüsü, kısayol listesi ---- */
const TT_KISAYOL = [["Araçlar", [["1 – 9, 0", "Araç seç"], ["Q", "Aracı seçili tut"], ["Boşluk + sürükle", "Tahtayı kaydır"], ["Çift tıklama", "Yazı yaz / yazıyı düzenle"], ["Esc", "Seçimi bırak"]]],
    ["Çizerken", [["Shift", "Kare / daire; 15°'lik açı"], ["Alt + sürükle", "Kopyasını taşı"], ["Ok tuşları", "1 kaydır (Shift ile 10)"], ["Ctrl + sürükle", "Kılavuza yapışma"]]],
    ["Düzenleme", [["Ctrl / Shift + tık", "Seçime ekle / çıkar"], ["Ctrl + Z / Y", "Geri al / yinele"], ["Ctrl + C / X / V", "Kopyala / kes / yapıştır"], ["Ctrl + D", "Çoğalt"], ["Tab / Shift + Tab", "Sağına / altına bağlı şekil ekle"], ["Delete", "Sil"], ["Ctrl + A", "Tümünü seç"], ["Ctrl + G", "Grupla (Shift ile çöz)"],
        ["Ctrl + Shift + L", "Kilitle / kilidi aç"], ["Ctrl + ] / [", "Bir öne / arkaya (Shift ile en)"], ["Shift + H / V", "Yatay / dikey çevir"], ["Ctrl + K", "Bağlantı"], ["Ctrl + F", "Tahtada bul"], ["Ctrl + Alt + C / V", "Biçimi kopyala / yapıştır"]]],
    ["Görünüm", [["Ctrl + teker", "Yakınlaştır"], ["Ctrl + 0", "%100"], ["Shift + 1", "Sığdır"], ["G", "Izgara"], ["F", "Çerçeve"], ["I", "Resim ekle (Ctrl + V: panodaki resim)"], ["Ctrl + S", "Kaydet"], ["?", "Bu liste"]]],
    ["Sunum (menüden açılır)", [["→ / ↓ / Boşluk", "Sonraki durak"], ["← / ↑", "Önceki durak"], ["Home / End", "İlk / son durak"], ["Esc", "Sunumdan çık"]]]];
function ttMenuAc(tur, x, y) {
    TT.menu = TT.menu && TT.menu.tur === tur && tur !== "baglam" ? null : { tur: tur, x: x || 0, y: y || 0, onay: false };
    ttMenuCiz();
}
function ttMenuCiz() {
    const kat = ttEl(".tt-kat");
    if (!kat) return;
    const eski = kat.querySelector(".tt-acilir");
    if (eski) eski.remove();
    const m = TT.acik ? TT.menu : null;
    [[".tt-menu-btn", "ana"], [".tt-arac-diger", "sekil"], [".tt-yardim", "kisayol"]].forEach(c => { const b = ttEl(c[0]); if (b) b.setAttribute("aria-expanded", m && m.tur === c[1] ? "true" : "false"); });
    if (!m) return;
    const kap = elYap("div", "tt-ada tt-acilir tt-acilir-" + m.tur), sec = ttSecililer(), kapat = () => { TT.menu = null; };
    kap.setAttribute("role", m.tur === "kisayol" ? "dialog" : "menu");
    kap.addEventListener("pointerdown", e => e.stopPropagation());
    const satir = (ikon, ad, kisayol, tikla, oz) => { oz = oz || {};
        const b = elYap("button", "tt-menu-oge " + (oz.sinif || "")); b.type = "button"; b.setAttribute("role", oz.secili === undefined ? "menuitem" : "menuitemcheckbox");
        b.append(ttIkon(oz.secili ? "tik" : ikon), elYap("span", "tt-menu-ad", ad));
        if (kisayol) b.appendChild(elYap("kbd", "tt-menu-kisayol", kisayol));
        if (oz.secili !== undefined) { b.setAttribute("aria-checked", oz.secili ? "true" : "false"); b.classList.toggle("secili", !!oz.secili); }
        b.disabled = !!oz.kapali;
        b.onclick = () => { if (!oz.acikKal) kapat(); tikla(); ttMenuCiz(); };
        kap.appendChild(b); return b; };
    const ayrac = () => kap.appendChild(elYap("div", "tt-menu-ayrac"));
    if (m.tur === "ana") {
        const dosya = document.createElement("input");
        dosya.type = "file"; dosya.accept = ".json,application/json"; dosya.className = "tt-dosya-giris"; dosya.hidden = true; dosya.setAttribute("aria-label", "Tahta dosyası");
        dosya.onchange = () => { const f = dosya.files && dosya.files[0]; kapat(); ttMenuCiz(); ttDosyaOku(f); };
        kap.appendChild(dosya);
        satir("yukle", "Dosyadan Ekle", "", () => dosya.click(), { sinif: "tt-dosya-ac", acikKal: true });
        satir("kaydetd", "Dosyaya Kaydet", "", ttDosyaKaydet, { sinif: "tt-dosya-kaydet", kapali: !TT.acik.ogeler.length });
        satir("resim", "Resim Ekle", "I", () => { const g_ = ttEl(".tt-resim-giris"); if (g_) g_.click(); }, { sinif: "tt-menu-resim" });
        satir("indir", "PNG İndir", "", ttPng, { sinif: "tt-png", kapali: !TT.acik.ogeler.length });
        satir("indir", "SVG İndir", "", ttSvgIndir, { sinif: "tt-svg-indir", kapali: !TT.acik.ogeler.length });
        satir("cogalt", "Resim Olarak Kopyala", "", ttResimKopyala, { sinif: "tt-resim-kopyala", kapali: !TT.acik.ogeler.length });
        satir("sigdir", "Küçük Harita", "", () => { TT.ayar.harita = !TT.ayar.harita; ttTercihYaz(); ttCiz(); }, { sinif: "tt-harita-ac", secili: !!TT.ayar.harita });
        satir("sunum", "Sunum", "", ttSunumAc, { sinif: "tt-sunum-ac", kapali: !TT.acik.ogeler.length });
        ayrac();
        satir("tumu", "Tümünü Seç", "Ctrl+A", ttTumunuSec, { sinif: "tt-tumunu-sec", kapali: !TT.acik.ogeler.length });
        if (TT.acik.ogeler.some(o => o.kilit)) satir("kilitacik", "Bütün Kilitleri Aç", "", () => { ttIslemBas(); TT.acik.ogeler.forEach(o => { delete o.kilit; }); ttDegisti(); ttCiz(); }, { sinif: "tt-kilitleri-ac" });
        /* tahtayı temizleme iki adımlıdır: önce sorulur */
        if (m.onay) { satir("cop", "Evet, Temizle", "", () => { ttIslemBas(); TT.acik.ogeler = []; TT.secili = []; ttDegisti(); ttCiz(); }, { sinif: "tt-temizle-evet" }); satir("kapat", "Vazgeç", "", () => { m.onay = false; }, { sinif: "tt-temizle-vazgec", acikKal: true }); }
        else satir("cop", "Tahtayı Temizle", "", () => { m.onay = true; }, { sinif: "tt-temizle", acikKal: true, kapali: !TT.acik.ogeler.length });
        ayrac();
        satir("miknatis", "Izgaraya Yapış", "", () => ttAyar("yapis"), { sinif: "tt-ayar-yapis", secili: !!TT.ayar.yapis, acikKal: true });
        satir("kilavuz", "Hizalama Kılavuzları", "", () => ttAyar("kilavuz"), { sinif: "tt-ayar-kilavuz", secili: !!TT.ayar.kilavuz, acikKal: true });
        ayrac();
        /* TAHTANIN ZEMİNİ: hazır renkler + serbest renk (seçici ve #rrggbb); DESEN; ARKA PLAN RESMİ. Tahtayla kaydedilir. */
        const gz = TT.acik.gorunum.zemin || "", gd = TT.acik.gorunum.desen || "", grup = (ad, sinif) => { const d_ = elYap("div", "tt-menu-zemin " + sinif); d_.setAttribute("role", "group"); d_.setAttribute("aria-label", ad); d_.appendChild(elYap("span", "tt-menu-ad", ad)); kap.appendChild(d_); return d_; };
        const sc = (kap_, sinif, ipucu, secili, tikla) => { const b = elYap("button", "tt-sc " + sinif + (secili ? " secili" : "")); b.type = "button"; b.title = ipucu; b.setAttribute("aria-label", ipucu); b.setAttribute("aria-pressed", secili ? "true" : "false"); b.onclick = tikla; kap_.appendChild(b); return b; };
        const zs = grup("Zemin", "tt-menu-zemin-renk");
        TT_ZEMINLER.forEach(z => { sc(zs, "tt-zemin-sec", z[1] + " zemin", gz === z[0], () => { ttZemin("zemin", z[0]); ttMenuCiz(); }).dataset.zemin = z[0] || "beyaz"; });
        const zr = document.createElement("input"), zh = document.createElement("input"), ozelZemin = gz[0] === "#";
        zr.type = "color"; zr.className = "tt-zemin-ozel" + (ozelZemin ? " secili" : ""); zr.value = ozelZemin ? gz : ttHex(ttRenkler().zemin); zr.title = "Özel zemin rengi"; zr.setAttribute("aria-label", "Özel zemin rengi");
        zh.type = "text"; zh.className = "tt-zemin-hex"; zh.maxLength = 7; zh.spellcheck = false; zh.value = zr.value; zh.setAttribute("aria-label", "Zemin rengi kodu (#rrggbb)");
        const zeminYaz = (h, kaynak) => { h = String(h).toLowerCase(); zh.classList.toggle("hatali", !TT_HEX.test(h)); if (!TT_HEX.test(h)) return; if (kaynak !== zr) zr.value = h; if (kaynak !== zh) zh.value = h;
            zs.querySelectorAll(".secili").forEach(x => { x.classList.remove("secili"); x.setAttribute("aria-pressed", "false"); }); zr.classList.add("secili"); ttZemin("zemin", h); };
        zr.oninput = () => zeminYaz(zr.value, zr); zh.oninput = () => zeminYaz((zh.value[0] === "#" ? "" : "#") + zh.value.trim(), zh);
        zh.onkeydown = e => { e.stopPropagation(); if (e.key === "Escape") { TT.menu = null; ttMenuCiz(); } };
        zs.append(zr, zh);
        const ds = grup("Desen", "tt-menu-desen");
        TT_DESENLER.forEach(d_ => { const b = sc(ds, "tt-desen-sec", d_[1], gd === d_[0], () => { ttZemin("desen", d_[0]); ttMenuCiz(); }); b.dataset.desen = d_[0]; b.textContent = d_[1]; });
        const arka = document.createElement("input");
        arka.type = "file"; arka.accept = "image/png,image/jpeg,image/gif,image/webp"; arka.className = "tt-arkaplan-giris"; arka.hidden = true; arka.setAttribute("aria-label", "Arka plan resmi");
        arka.onchange = () => { const f = arka.files && arka.files[0]; kapat(); ttMenuCiz(); ttResimEkle(f, null, true); };
        kap.appendChild(arka);
        satir("arkaplan", "Arka Plan Resmi", "", () => arka.click(), { sinif: "tt-arkaplan-ekle", acikKal: true });
        ayrac();
        satir("klavye", "Kısayollar", "?", () => { TT.menu = { tur: "kisayol" }; }, { sinif: "tt-kisayol-ac", acikKal: true });
    } else if (m.tur === "sekil") {
        TT_EK_SEKIL.forEach(x => satir(x[0], x[1], "", () => ttAracKoy(x[0]), { sinif: "tt-ek-sekil", secili: TT.arac === x[0] ? true : undefined }).dataset.arac = x[0]);
        satir("cerceve", "Çerçeve (adlı bölüm)", "F", () => ttAracKoy("cerceve"), { sinif: "tt-ek-cerceve", secili: TT.arac === "cerceve" ? true : undefined }).dataset.arac = "cerceve";
        /* KİTAPLIĞIM: seçimi adla kaydet; kayda basınca tahtaya eklenir; silme iki adımlıdır */
        ayrac();
        const kl = TT.kitaplik || [], kb = elYap("div", "tt-kitap-bas");
        kb.append(elYap("span", "tt-bolum-ad", "Kitaplığım"), elYap("span", "tt-menu-kisayol tt-kitap-sayi", ftBinlik(kl.length) + " / " + ftBinlik(TT.sinir.kitaplik || 40)));
        kap.appendChild(kb);
        if (m.kitapAd) {
            const f = elYap("div", "tt-kitap-form"), g_ = document.createElement("input");
            g_.type = "text"; g_.className = "tt-kitap-ad"; g_.maxLength = TT.sinir.kitaplik_ad || 40; g_.placeholder = "Şeklin adı"; g_.value = m.kitapAdDeger || ""; g_.setAttribute("aria-label", "Kitaplığa eklenecek şeklin adı");
            g_.oninput = () => { m.kitapAdDeger = g_.value; };
            g_.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); ttKitapligaKaydet(g_.value); } else if (e.key === "Escape") { m.kitapAd = false; ttMenuCiz(); } };
            const eb = elYap("button", "tt-menu-dugme tt-kitap-ekle-evet", "Ekle"), vb = elYap("button", "tt-menu-dugme tt-kitap-ekle-vazgec", "Vazgeç");
            eb.type = "button"; vb.type = "button"; eb.disabled = !!TT.kitapIs;
            eb.onclick = () => ttKitapligaKaydet(g_.value); vb.onclick = () => { m.kitapAd = false; m.kitapHata = ""; ttMenuCiz(); };
            f.append(g_, eb, vb);
            kap.appendChild(f);
            m.odak = false;
            setTimeout(() => { if (g_.isConnected) { g_.focus({ preventScroll: true }); g_.select(); } }, 0);
        } else {
            const uygun = ttKitaplikUygun(sec), dolu = kl.length >= (TT.sinir.kitaplik || 40);
            const eb = satir("arti", "Seçimi Kitaplığa Ekle", "", () => { const ilk_ = sec.find(o => o.metin); m.kitapAd = true; m.kitapAdDeger = ilk_ ? String(ilk_.metin).split("\n")[0].slice(0, TT.sinir.kitaplik_ad || 40) : ""; m.kitapHata = ""; }, { sinif: "tt-kitap-ekle", acikKal: true, kapali: !uygun || dolu });
            eb.title = !sec.length ? "Önce kitaplığa eklenecek şekilleri seçin" : sec.some(o => o.tur === "resim") ? "Resimler kitaplığa alınmaz" : dolu ? "Kitaplık dolu; önce bir şekli silin" : !uygun ? "Seçim kitaplık için çok büyük" : "Seçili şekilleri kitaplığınıza kaydedin; bütün tahtalarınızda kullanılır";
        }
        if (m.kitapHata) kap.appendChild(elYap("div", "tt-kitap-hata", m.kitapHata));
        if (!kl.length) kap.appendChild(elYap("div", "tt-kitap-bos", "Kitaplıkta şekil yok"));
        kl.forEach(k => {
            const st = elYap("div", "tt-kitap-satir"); st.dataset.kayit = k.id;
            if (m.kitapSil === k.id) {
                st.classList.add("tt-kitap-onay");
                const eb = elYap("button", "tt-menu-dugme tt-kitap-sil-evet", "Evet, Sil"), vb = elYap("button", "tt-menu-dugme tt-kitap-sil-vazgec", "Vazgeç");
                eb.type = "button"; vb.type = "button";
                eb.onclick = () => ttKitapliktanSil(k.id); vb.onclick = () => { m.kitapSil = null; ttMenuCiz(); };
                st.append(elYap("b", "tt-kitap-soru", "«" + k.ad + "» silinsin mi?"), eb, vb);
            } else {
                const b = elYap("button", "tt-menu-oge tt-kitap-oge"); b.type = "button"; b.setAttribute("role", "menuitem"); b.title = "«" + k.ad + "» şeklini tahtaya ekle";
                b.append(ttKitaplikResmi(k), elYap("span", "tt-menu-ad", k.ad), elYap("kbd", "tt-menu-kisayol", ftBinlik(k.ogeler.length) + " öğe"));
                b.onclick = () => { kapat(); ttMenuCiz(); ttKitapliktanEkle(k); };
                const sb = elYap("button", "tt-dg tt-kitap-sil"); sb.type = "button"; sb.title = "«" + k.ad + "» şeklini kitaplıktan sil"; sb.setAttribute("aria-label", sb.title); sb.appendChild(ttIkon("cop"));
                sb.onclick = () => { m.kitapSil = k.id; ttMenuCiz(); };
                st.append(b, sb);
            }
            kap.appendChild(st);
        });
    } else if (m.tur === "baglam") {
        const nokta = { x: m.dx, y: m.dy }, kilitli = sec.some(o => o.kilit);
        if (sec.length && !kilitli) { satir("cogalt", "Kopyala", "Ctrl+C", ttKopyala, { sinif: "tt-b-kopyala" }); satir("silgi", "Kes", "Ctrl+X", () => { ttKopyala(); ttSil(); }, { sinif: "tt-b-kes" }); }
        satir("yapistir", "Yapıştır", "Ctrl+V", () => ttYapistir(nokta), { sinif: "tt-b-yapistir", kapali: !TT.pano });
        if (sec.length && !kilitli) {
            satir("cogalt", "Çoğalt", "Ctrl+D", ttCogalt, { sinif: "tt-b-cogalt" }); satir("cop", "Sil", "Delete", ttSil, { sinif: "tt-b-sil" });
            ayrac();
            satir("enone", "En Öne Getir", "", () => ttSira("enone"), { sinif: "tt-b-enone" }); satir("one", "Bir Öne Getir", "", () => ttSira("one"), { sinif: "tt-b-one" });
            satir("arkaya", "Bir Arkaya Gönder", "", () => ttSira("arkaya"), { sinif: "tt-b-arkaya" }); satir("enarkaya", "En Arkaya Gönder", "", () => ttSira("enarkaya"), { sinif: "tt-b-enarkaya" });
            ayrac();
            if (sec.length > 1) satir("grupla", "Grupla", "Ctrl+G", ttGrupla, { sinif: "tt-b-grupla" });
            if (sec.some(o => o.grup)) satir("coz", "Grubu Çöz", "", ttGrupCoz, { sinif: "tt-b-coz" });
            satir("kilit", "Kilitle", "", () => ttKilit(true), { sinif: "tt-b-kilitle" });
            if (sec.length === 1 && sec[0].tur === "yazi" && sec[0].g) satir("yatay", "Genişliği Otomatik Yap", "", () => { ttIslemBas(); delete sec[0].g; ttDegisti(); ttCiz(); }, { sinif: "tt-b-yazi-oto" });
            if (sec.length === 1 && sec[0].tur === "resim") {
                satir("resim", TT.kirpMod === sec[0].id ? "Kırpmayı Bitir" : "Kırp", "", () => ttKirpAcKapat(sec[0].id), { sinif: "tt-b-kirp" });
                if (sec[0].kirp) satir("geri", "Kırpmayı Sıfırla", "", () => ttKirpSifirla(sec[0]), { sinif: "tt-b-kirp-sifirla" }); }
            if (sec.length === 1 && ttCizgiMi(sec[0])) {
                if (m.kose >= 0 && (sec[0].ara || [])[m.kose]) satir("eksi", "Köşeyi Kaldır", "", () => { ttIslemBas(); ttKoseKaldir(sec[0], m.kose); ttOklariGuncelle(); ttDegisti(); ttCiz(); }, { sinif: "tt-b-kose-kaldir" });
                else satir("arti", "Köşe Ekle", "", () => ttKoseEkle(sec[0], nokta.x, nokta.y), { sinif: "tt-b-kose", kapali: (sec[0].ara || []).length >= TT_ARA_EN_COK }); }
            ayrac();
            satir("indir", "Seçimi PNG İndir", "", ttSecimPng, { sinif: "tt-b-secim-png" }); satir("cogalt", "Resim Olarak Kopyala", "", ttResimKopyala, { sinif: "tt-b-resim-kopyala" });
            if (sec[0].tur !== "resim" && sec[0].tur !== "cerceve") satir("cogalt", "Biçimi Kopyala", "Ctrl+Alt+C", ttBicimKopyala, { sinif: "tt-b-bicim-kopyala" });
            satir("yapistir", "Biçimi Yapıştır", "Ctrl+Alt+V", ttBicimYapistir, { sinif: "tt-b-bicim-yapistir", kapali: !TT.bicimPano });
            if (ttKitaplikUygun(sec)) { ayrac(); satir("arti", "Kitaplığa Ekle", "", () => { const ilk_ = sec.find(o => o.metin); TT.menu = { tur: "sekil", kitapAd: true, kitapAdDeger: ilk_ ? String(ilk_.metin).split("\n")[0].slice(0, TT.sinir.kitaplik_ad || 40) : "" }; }, { sinif: "tt-b-kitaplik", acikKal: true }); }
        } else if (kilitli) satir("kilitacik", "Kilidi Aç", "", () => ttKilit(false), { sinif: "tt-b-kilit-ac" });
        else { satir("tumu", "Tümünü Seç", "Ctrl+A", ttTumunuSec, { sinif: "tt-b-tumu", kapali: !TT.acik.ogeler.length }); satir("sigdir", "Sığdır", "", () => ttSigdir(), { sinif: "tt-b-sigdir" });
            const azSekil = TT.acik.ogeler.filter(o => (ttSekilMi(o) || o.tur === "resim") && !o.kilit).length < 2;
            satir("duzasagi", "Otomatik Düzen (aşağı)", "", () => ttOtomatikDuzen(false), { sinif: "tt-b-duzen-asagi", kapali: azSekil }); satir("duzsaga", "Otomatik Düzen (sağa)", "", () => ttOtomatikDuzen(true), { sinif: "tt-b-duzen-saga", kapali: azSekil });
            satir("izgara", "Izgara", "G", ttDesenDegis, { sinif: "tt-b-izgara", secili: !!TT.acik.gorunum.desen }); }
    } else {
        const bas = elYap("div", "tt-kisayol-bas");
        bas.appendChild(elYap("b", "", "Kısayollar"));
        const kb = elYap("button", "tt-dg tt-kisayol-kapat"); kb.type = "button"; kb.title = "Kapat"; kb.setAttribute("aria-label", "Kısayol listesini kapat"); kb.appendChild(ttIkon("kapat")); kb.onclick = () => { kapat(); ttMenuCiz(); };
        bas.appendChild(kb);
        kap.appendChild(bas);
        const govde = elYap("div", "tt-kisayol-govde");
        TT_KISAYOL.forEach(b => { const kutu = elYap("div", "tt-kisayol-bolum"); kutu.appendChild(elYap("div", "tt-bolum-ad", b[0]));
            b[1].forEach(x => { const s = elYap("div", "tt-kisayol-satir"); s.append(elYap("kbd", "", x[0]), elYap("span", "", x[1])); kutu.appendChild(s); });
            govde.appendChild(kutu); });
        kap.appendChild(govde);
    }
    kat.appendChild(kap);
    /* yer: ana menü düğmesinin altında; öteki şekiller kendi düğmesinin altında; sağ tık menüsü farenin yanında (taşmadan) */
    const kr = kat.getBoundingClientRect(), olcek = kat.clientWidth / (kr.width || 1);
    if (m.tur === "sekil") { const b = ttEl(".tt-arac-diger"), r = b ? b.getBoundingClientRect() : kr; kap.style.left = Math.max(8, Math.min(kat.clientWidth - kap.offsetWidth - 8, (r.right - kr.left) * olcek - kap.offsetWidth)) + "px"; kap.style.top = ((r.bottom - kr.top) * olcek + 12) + "px"; }
    else if (m.tur === "baglam") { kap.style.left = Math.max(8, Math.min(kat.clientWidth - kap.offsetWidth - 8, m.x)) + "px"; kap.style.top = Math.max(8, Math.min(kat.clientHeight - kap.offsetHeight - 8, m.y)) + "px"; }
    const ilk = kap.querySelector("button:not(:disabled)");
    if (ilk && m.odak !== false) { m.odak = false; ilk.focus({ preventScroll: true }); }
}
/* ---- SUNUM GÖRÜNÜMÜ: tahta bütün ekranı kaplar, araçlar gizlenir, çizim DEĞİŞTİRİLEMEZ. Duraklar ÇERÇEVELERDİR (okuma
   sırasıyla: üstten alta, aynı sırada soldan sağa); çerçeve yoksa tek durak bütün çizimdir. Her durak ekrana sığdırılır.
   İleri: sağ / aşağı ok, Boşluk, Enter, tahtaya tıklama; geri: sol / yukarı ok; Home / End; çıkış: Esc ya da «Çık».
   Sunumdaki kaydırma ve yakınlık kaydedilmez; çıkınca tahta sunumdan önceki görünümüne döner. ---- */
function ttSunumDuraklari() {
    const c = TT.acik.ogeler.filter(o => o.tur === "cerceve").sort((a, b) => a.y - b.y || a.x - b.x), sirali = [];
    let satir = [];
    c.forEach(o => { if (satir.length && o.y > satir[0].y + satir[0].h / 2) { sirali.push.apply(sirali, satir.sort((a, b) => a.x - b.x)); satir = []; } satir.push(o); });
    sirali.push.apply(sirali, satir.sort((a, b) => a.x - b.x));
    return sirali.length ? sirali.map(o => ({ ad: o.metin || "", kutu: [o.x, o.y - 30, o.g, o.h + 30] })) : [{ ad: "", kutu: ttSinir(TT.acik.ogeler) }];
}
function ttSunumGorunum(kutu) {
    const alan = ttEl(".tt-alan"), en = alan ? alan.clientWidth : 800, yuk = alan ? alan.clientHeight : 500, bosluk = 36, alt = 64;
    const z = Math.max(0.1, Math.min(4, Math.min((en - 2 * bosluk) / Math.max(kutu[2], 1), (yuk - 2 * bosluk - alt) / Math.max(kutu[3], 1))));
    return { x: (en - kutu[2] * z) / 2 - kutu[0] * z, y: bosluk + (yuk - alt - 2 * bosluk - kutu[3] * z) / 2 - kutu[1] * z, z: z };
}
function ttSunumCiz() {
    const sag = ttEl(".tt-sag"), kat = ttEl(".tt-kat"), s = TT.sunum;
    document.body.classList.toggle("tt-sunum-acik", !!s);
    if (sag) sag.classList.toggle("tt-sunumda", !!s);
    if (!kat) return;
    const eski = kat.querySelector(".tt-sunum-cubuk");
    if (eski) eski.remove();
    if (!s) return;
    const c = elYap("div", "tt-ada tt-sunum-cubuk");
    c.setAttribute("role", "toolbar"); c.setAttribute("aria-label", "Sunum");
    ["pointerdown", "pointerup", "dblclick", "contextmenu"].forEach(olay => c.addEventListener(olay, e => e.stopPropagation()));
    const dg = (ikon, sinif, ipucu, tikla, kapali) => { const b = elYap("button", "tt-dg " + sinif); b.type = "button"; b.title = ipucu; b.setAttribute("aria-label", ipucu); b.appendChild(ttIkon(ikon)); b.disabled = !!kapali; b.onclick = tikla; return b; };
    const d_ = s.duraklar[s.no];
    c.append(dg("onceki", "tt-sunum-geri", "Önceki (sol ok)", () => ttSunumGit(s.no - 1), s.no === 0),
        elYap("span", "tt-sunum-yer", ftBinlik(s.no + 1) + " / " + ftBinlik(s.duraklar.length) + (d_.ad ? " · " + d_.ad : "")),
        dg("sonraki", "tt-sunum-ileri", "Sonraki (sağ ok, Boşluk)", () => ttSunumGit(s.no + 1), s.no === s.duraklar.length - 1),
        elYap("span", "tt-ada-ayrac"), dg("kapat", "tt-sunum-kapat", "Sunumdan çık (Esc)", ttSunumKapat));
    kat.appendChild(c);
}
function ttSunumGit(no, hemen) {
    const s = TT.sunum;
    if (!s || !TT.acik) return;
    s.no = Math.max(0, Math.min(s.duraklar.length - 1, no));
    const g = TT.acik.gorunum, h = ttSunumGorunum(s.duraklar[s.no].kutu), b = { x: g.x, y: g.y, z: g.z };
    const sakin = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches, sure = hemen || sakin ? 0 : 320, t0 = performance.now();
    cancelAnimationFrame(s.kare);
    const adim = simdi => {
        if (TT.sunum !== s || !TT.acik) return;
        const t = sure ? Math.max(0, Math.min(1, (simdi - t0) / sure)) : 1, e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
        g.x = b.x + (h.x - b.x) * e; g.y = b.y + (h.y - b.y) * e; g.z = b.z + (h.z - b.z) * e;
        ttCiz();
        if (t < 1) s.kare = requestAnimationFrame(adim);
    };
    if (sure) s.kare = requestAnimationFrame(adim); else adim(t0);
    ttSunumCiz();
}
function ttSunumAc() {
    if (!TT.acik || !TT.acik.ogeler.length || TT.surum || TT.sunum) return;
    ttYaziKapat(true);
    const g = TT.acik.gorunum;
    TT.menu = null; TT.secili = []; TT.arac = "sec"; TT.is = null;
    TT.sunum = { no: 0, duraklar: ttSunumDuraklari(), eski: { x: g.x, y: g.y, z: g.z }, kare: 0 };
    ttMenuCiz();
    ttSunumCiz();                                         /* (önce sınıf: tahta büyür; durak yeni boyuta göre sığdırılır) */
    ttSunumGit(0, true);
    const alan = ttEl(".tt-alan");
    if (alan) { alan.focus({ preventScroll: true }); alan.addEventListener("pointermove", ttIsaretci); }
}
/* SUNUM İŞARETÇİSİ: sunumda fare oynadıkça kurumun kırmızısıyla bir nokta fareyi izler (anlatırken gösterilen yer görünsün);
   fare durunca kısa sürede solar. Çizime dokunmaz. */
function ttIsaretci(e) {
    const kat = ttEl(".tt-kat");
    if (!TT.sunum || !kat || (e.target.closest && e.target.closest(".tt-ada"))) return;
    let n = kat.querySelector(".tt-isaretci");
    if (!n) { n = elYap("div", "tt-isaretci"); n.setAttribute("aria-hidden", "true"); kat.appendChild(n); }
    const p = ttYer(e);
    n.style.left = p.sx + "px"; n.style.top = p.sy + "px"; n.classList.add("gorunur");
    clearTimeout(TT.isaretZaman);
    TT.isaretZaman = setTimeout(() => n.classList.remove("gorunur"), 1600);
}
function ttSunumKapat() {
    const s = TT.sunum;
    if (!s) return;
    cancelAnimationFrame(s.kare);
    TT.sunum = null;
    { const al = ttEl(".tt-alan"), nk = ttEl(".tt-isaretci"); if (al) al.removeEventListener("pointermove", ttIsaretci); if (nk) nk.remove(); clearTimeout(TT.isaretZaman); }
    if (TT.acik) Object.assign(TT.acik.gorunum, s.eski);
    ttSunumCiz();
    ttCiz();
    const alan = ttEl(".tt-alan");
    if (alan) alan.focus({ preventScroll: true });
}
window.addEventListener("resize", () => { if (TT.sunum && TT.acik) ttSunumGit(TT.sunum.no, true); });
/* ---- dil modeli ---- */
function ttDm(talimat) {
    if (!TT.acik || TT.dm) return;
    const no = ++TT.dmNo;
    TT.dm = { no: no }; TT.oneri = null; TT.dmHata = ""; TT.sohbet = [String(talimat || "").trim()];
    ttDmCiz(); ttCiz();
    ttIstek("dm", { id: TT.acik.id, talimat: talimat }).then(j => ttOneriKoy(j, no, false));
}
/* «Çalışmadan Çiz»: açık çalışmanın iş akışı VE HER ADIMDA YAPILANLAR sunucuda KODLA şemaya çevrilir (dil modeli yok;
   tasarim.calisma_semasi + calisma_ozeti). Başkasına anlatılacak düzeydedir: üstte çalışmanın özeti, her faz bir ÇERÇEVE
   (Sunum'da birer durak), her adım bir kart (başlık: durumu renkle; altında not: ne yapılır + kayıttan «Yapılanlar»).
   Sonuç yine ÖNERİDİR: soluk görünür, «Tahtaya Ekle» ile çizilir. */
function ttCalismaSema() {
    if (!TT.acik || TT.dm) return;
    const no = ++TT.dmNo;
    TT.dm = { no: no, kaynak: "calisma" }; TT.oneri = null; TT.dmHata = "";
    ttDmCiz(); ttCiz();
    ttIstek("calisma_sema", { id: TT.acik.id, calisma: OTURUM_ID }).then(j => ttOneriKoy(j, no, true));
}
/* ---- VAR OLAN ŞEMA ÜZERİNDE DİL MODELİ: «Şemayı Açıkla» ve «Şemayı Düzelt» (sunucu: tasarim.acikla / duzelt).
   KAPSAM: seçimde şekil varsa yalnız seçili şekiller ve aralarındaki oklar; yoksa tahtadaki bütün şekiller. Sunucuya
   yalnız şemanın kendisi gider (kimlik, tür, yazı, okların bağları); yer, renk ve resim gitmez.
   AÇIKLA : şemayı ve yapısal bulguları KOD çıkarır; dil modeli anlatır. Açıklama tahtaya yapışkan not olarak eklenebilir.
   DÜZELT : dil modeli YENİ bir kutu / ok listesi önerir; yerleşimi kod hesaplar. Öneri soluk gelir; «Tahtaya Ekle» ile
            eskisinin yanına çizilir ya da «Eskisinin Yerine Koy» ile kaynak şekiller silinip yerine konur. ---- */
function ttSemaKapsami() {
    if (!TT.acik) return { ogeler: [], sekil: 0, secim: false };
    const secili = ttSecililer().filter(ttSekilMi), secim = secili.length > 0, sekiller = secim ? secili : TT.acik.ogeler.filter(ttSekilMi), idler = new Set(sekiller.map(o => o.id));
    const oklar = TT.acik.ogeler.filter(o => ttCizgiMi(o) && idler.has(o.bas) && idler.has(o.son));
    return { ogeler: sekiller.map(o => ({ id: o.id, tur: o.tur, metin: o.metin || "" })).concat(oklar.map(o => ({ id: o.id, tur: o.tur, bas: o.bas, son: o.son, metin: o.metin || "" }))), sekil: sekiller.length, secim: secim };
}
/* Kapsam çipi ve iki düğme, seçim değiştikçe güncellenir (ttCubukYaz çağırır; şema kurulmaz, yalnız sayılır). */
function ttDmKapsamYaz() {
    const c = ttEl(".tt-dm-kapsam");
    if (!c || !TT.acik) return;
    const secili = ttSecililer().filter(ttSekilMi).length, sekil = secili || TT.acik.ogeler.filter(ttSekilMi).length, yazi = (secili ? "Seçim: " : "Tahta: ") + ftBinlik(sekil) + " şekil";
    if (c.textContent !== yazi) { c.textContent = yazi; c.title = secili ? "Açıklama ve düzeltme yalnız seçili şekiller üzerinde çalışır" : "Açıklama ve düzeltme tahtadaki bütün şekiller üzerinde çalışır; şekil seçerseniz yalnız onlar gider"; }
    [".tt-acikla", ".tt-duzelt"].forEach(sn => { const b = ttEl(sn); if (b) b.disabled = !!TT.dm || !!TT.surum || !sekil; });
}
function ttAcikla() {
    const k = ttSemaKapsami();
    if (!TT.acik || TT.dm || !k.sekil) return;
    const no = ++TT.dmNo;
    TT.dm = { no: no, kaynak: "acikla" }; TT.oneri = null; TT.aciklama = null; TT.dmHata = "";
    ttDmCiz(); ttCiz();
    ttIstek("acikla", { id: TT.acik.id, ogeler: k.ogeler }).then(j => {
        if (!TT.dm || TT.dm.no !== no) return;
        TT.dm = null;
        if (j.tamam && j.aciklama) TT.aciklama = Object.assign({ secim: k.secim, idler: k.ogeler.filter(o => ttSekilMi(o)).map(o => o.id) }, j.aciklama);
        else TT.dmHata = j.hata || "Dil modeli cevap veremedi.";
        ttDmCiz();
    });
}
/* Açıklama, açıkladığı şekillerin SAĞINA yapışkan not olarak eklenir (yazısı sığacak boyda). */
function ttAciklamaNotu() {
    const a = TT.aciklama;
    if (!a || !TT.acik) return;
    const kaynak = a.idler.map(ttOge).filter(Boolean), s = ttSinir(kaynak.length ? kaynak : TT.acik.ogeler) || [0, 0, 0, 0];
    const o = { id: ttKimlik(), tur: "not", renk: "siyah", kalin: 2, tohum: ttTohum(), x: ttYuvarla(s[0] + s[2] + 60), y: ttYuvarla(s[1]), g: 340, h: 160, metin: String(a.metin).slice(0, (TT.sinir.metin.not || 1000)), dolgu: true, zemin: "sari", hiza: "sol", boy: 14 };
    if (TT.bicim.tarz) o.tarz = TT.bicim.tarz;
    ttMetneSigdir(o);
    TT.aciklama = null;
    ttDmCiz();
    ttEkle([o]);
}
function ttSemaDuzelt(talimat) {
    const k = ttSemaKapsami();
    if (!TT.acik || TT.dm || !k.sekil) return;
    const no = ++TT.dmNo;
    TT.dm = { no: no, kaynak: "duzelt" }; TT.oneri = null; TT.aciklama = null; TT.dmHata = ""; TT.sohbet = [String(talimat || "").trim() || "Şemayı düzelt"];
    ttDmCiz(); ttCiz();
    ttIstek("duzelt", { id: TT.acik.id, ogeler: k.ogeler, talimat: talimat || "" }).then(j => { ttOneriKoy(j, no, false, TT.acik ? TT.acik.ogeler : []); if (TT.oneri) { const g_ = ttEl(".tt-dm-giris"); if (g_) g_.value = ""; ttDmCiz(); } });
}
/* KONUŞARAK İLERLEME: bekleyen öneri tahtaya konmadan, yeni bir istekle DEĞİŞTİRİLİR (istenildiği kadar). Dil modeline
   önerinin şeması + yeni istek gider; yeni öneri eskisinin yerini alır. «Eskisinin Yerine Koy» yine tahtadaki İLK kaynak
   şekilleri değiştirir. İstekler sırayla öneri satırında görünür. Dil modeli cevap veremezse önceki öneri DURUR. */
function ttOneriDegistir(talimat) {
    const o = TT.oneri, t = String(talimat || "").trim();
    if (!TT.acik || TT.dm || !o || o.kaynak === "calisma") return;
    if (!t) { const g_ = ttEl(".tt-dm-giris"); if (g_) g_.focus(); return; }
    const sekiller = o.ogeler.filter(ttSekilMi), idler = new Set(sekiller.map(x => x.id));
    const og = sekiller.map(x => ({ id: x.id, tur: x.tur, metin: x.metin || "" })).concat(o.ogeler.filter(x => ttCizgiMi(x) && idler.has(x.bas) && idler.has(x.son)).map(x => ({ id: x.id, tur: x.tur, bas: x.bas, son: x.son, metin: x.metin || "" })));
    const no = ++TT.dmNo, sohbet = (TT.sohbet || []).concat([t]);
    TT.dm = { no: no, kaynak: "duzelt" }; TT.dmHata = "";
    ttDmCiz();
    ttIstek("duzelt", { id: TT.acik.id, ogeler: og, talimat: t }).then(j => {
        if (!TT.dm || TT.dm.no !== no) return;
        if (!(j.tamam && j.oneri && j.oneri.ogeler && j.oneri.ogeler.length)) { TT.dm = null; TT.dmHata = j.hata || "Dil modeli cevap veremedi."; ttDmCiz(); return; }      /* (önceki öneri durur) */
        TT.oneri = null;
        ttOneriKoy(j, no, false, o.ogeler);
        if (TT.oneri) { TT.oneri.kaynak = o.kaynak; TT.oneri.eski = o.eski || []; TT.oneri.eski_kutu = o.eski_kutu; TT.oneri.eski_ok = o.eski_ok; TT.sohbet = sohbet; const g_ = ttEl(".tt-dm-giris"); if (g_) g_.value = ""; }
        ttDmCiz();
        if (TT.oneri) ttSigdir(TT.acik.ogeler.concat(TT.oneri.ogeler)); else ttCiz();
    });
}
/* «Eskisinin Yerine Koy»: önerinin kaynağı olan şekiller ve aralarındaki oklar silinir, yeni şema onların sol üst köşesine
   konur. Kilitli öğe silinmez. Tek adımda geri alınır. */
function ttOneriYerineKoy() {
    const o = TT.oneri;
    if (!o || !o.eski || !TT.acik) return;
    const sil = new Set(o.eski.filter(id => { const x = ttOge(id); return x && !x.kilit; })), eskiler = TT.acik.ogeler.filter(x => sil.has(x.id)), s0 = ttSinir(eskiler), s1 = ttSinir(o.ogeler);
    if (!eskiler.length || !s1) { const og = o.ogeler; TT.oneri = null; ttDmCiz(); ttEkle(og); return; }
    ttIslemBas();
    const dx = ttYuvarla(s0[0] - s1[0]), dy = ttYuvarla(s0[1] - s1[1]);
    o.ogeler.forEach(x => ttOtele(x, dx, dy));
    TT.acik.ogeler = TT.acik.ogeler.filter(x => !sil.has(x.id)).concat(o.ogeler);
    TT.secili = o.ogeler.map(x => x.id); TT.arac = "sec"; TT.oneri = null;
    ttOklariGuncelle();
    ttDmCiz(); ttDegisti(); ttCiz();
}
/* Sunucudan gelen şema önerisi tahtaya SOLUK olarak konur. bicimKalsin: öğelerin rengi / dolgusu sunucunun verdiği gibi
   kalır (çalışma şemasında renk adımın durumudur); değilse tahtanın geçerli yazı tipi de uygulanır. */
const TT_BICIM_TASI = ["renk", "kalin", "zemin", "dolgu", "dolgu_tur", "cizgi", "tarz", "kose", "opak", "yt", "boy", "hiza"];
function ttOneriKoy(j, no, bicimKalsin, kaynakOgeler) {
    if (!TT.dm || TT.dm.no !== no) return;
    TT.dm = null;
    if (j.tamam && j.oneri && j.oneri.ogeler && j.oneri.ogeler.length) {
        /* öneri tahtadaki çizimin SAĞINA konur (tahta boşsa görünen alanın ortasına); eklenene kadar öğe değildir.
           Kutular ve oklar tahtanın geçerli TARZIYLA çizilir (el çizimi seçiliyse el çizimi). */
        const s = ttSinir(TT.acik.ogeler), alan = ttEl(".tt-alan"), g = TT.acik.gorunum;
        const x = s ? s[0] + s[2] + 80 : ((alan ? alan.clientWidth : 800) / 2 - g.x) / g.z - j.oneri.genislik / 2, y = s ? s[1] : (80 - g.y) / g.z;
        const ogeler = ttKopyalar(j.oneri.ogeler, ttYuvarla(x), ttYuvarla(y));
        ogeler.forEach(o => { if (o.tur !== "yazi") o.tohum = ttTohum(); if (TT.bicim.tarz && (ttSekilMi(o) || ttCizgiMi(o))) o.tarz = TT.bicim.tarz; if (!bicimKalsin && TT.bicim.yt && ttSekilMi(o)) o.yt = TT.bicim.yt; if (bicimKalsin && o.tur === "ok") o.uc_son = "acik"; });
        /* KORUNAN kutular eski şeklin BİÇİMİNİ taşır (renk, dolgu, kalınlık, yazı tipi ...): düzeltme tasarımı sıfırlamaz */
        if (j.oneri.es && kaynakOgeler && ogeler.length === j.oneri.ogeler.length) j.oneri.ogeler.forEach((ham, i) => { const e = j.oneri.es[ham.id] ? kaynakOgeler.find(x => x.id === j.oneri.es[ham.id]) : null; if (e) TT_BICIM_TASI.forEach(a_ => { if (e[a_] !== undefined) ogeler[i][a_] = e[a_]; }); });
        TT.oneri = Object.assign({}, j.oneri, { ogeler: ogeler });
    } else TT.dmHata = j.hata || (bicimKalsin ? "Çalışmanın akışı çizilemedi." : "Dil modeli cevap veremedi.");
    if (TT.oneri && j.oneri.kaynak === "duzelt") TT.oneri.eski = j.oneri.eski || [];
    ttDmCiz();
    if (TT.oneri) ttSigdir(TT.acik.ogeler.concat(TT.oneri.ogeler)); else ttCiz();      /* (öneri satırları çizildikten SONRA sığdırılır: alan daralmış olur) */
}
function ttDmCiz() {
    const kap = ttEl(".tt-dm");
    if (!kap) return;
    const onceki = kap.querySelector(".tt-dm-giris"), yazi = onceki ? onceki.value : "";
    kap.textContent = "";
    const satir = elYap("div", "nt-dm-satir");
    satir.appendChild(elYap("b", "nt-dm-ad", "Dil Modeli"));
    const giris = document.createElement("input");
    giris.type = "text"; giris.className = "nt-dm-giris tt-dm-giris"; giris.maxLength = TT.sinir.talimat; giris.value = yazi;
    const konus = !!TT.oneri && TT.oneri.kaynak !== "calisma";       /* (bekleyen öneri varken yazılan istek ÖNERİYİ değiştirir) */
    giris.placeholder = konus ? "Öneride neyi değiştireyim? (ör. karar kutusu ekle)" : "Akışı anlatın ya da şema için isteğinizi yazın";
    giris.title = konus ? "Bekleyen öneri bu isteğe göre yeniden çizilir; tahtaya siz ekleyene kadar konmaz" : "Ör. veri yüklenir, temizlenir; uygunsa model kurulur. Var olan şema için: «Şemayı Düzelt» isteğinizi uygular";
    giris.setAttribute("aria-label", "Dil modeline çizdirilecek akışın anlatımı");
    giris.disabled = !!TT.dm || !!TT.surum;
    const iste = gpDugme("Şema Önerdir", "tt-dm-btn", () => { if (giris.value.trim()) ttDm(giris.value); else giris.focus(); }, "Dil modeli kutuları ve okları önerir; yerleşimi kod hesaplar");
    iste.disabled = !!TT.dm || !!TT.surum;
    giris.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); if (konus) ttOneriDegistir(giris.value); else iste.onclick(); } };
    /* ÇALIŞMADAN ÇİZ: dil modeli değil, kod (açık çalışmanın adımları ve durumları) */
    const calisma = gpDugme("Çalışmadan Çiz", "tt-calisma-sema", ttCalismaSema, "Açık çalışmanın iş akışını ve her adımda yapılanları şema olarak öner; bilgiler çalışmanın kaydından okunur, dil modeli kullanılmaz");
    calisma.disabled = !!TT.dm || !!TT.surum || !OTURUM_ID;
    /* VAR OLAN ŞEMA: açıkla / düzelt (kapsam çipi neyin gideceğini söyler) */
    const kapsam = elYap("span", "kts-cip gri tt-dm-kapsam", "");
    const acikla = gpDugme("Şemayı Açıkla", "tt-acikla", ttAcikla, "Dil modeli şemayı anlatır; eksikleri (bağlantısız kutu, tek çıkışlı karar) kod bulur");
    const duzelt = gpDugme("Şemayı Düzelt", "tt-duzelt", () => ttSemaDuzelt(giris.value), "Dil modeli şemanın yeni halini önerir; soldaki kutuya ne istediğinizi yazabilirsiniz (ör. eksik adımı ekle)");
    satir.append(giris, iste, calisma, kapsam, acikla, duzelt);
    if (TT.dm) satir.append(elYap("span", "kts-cip mavi tt-dm-is", TT.dm.kaynak === "calisma" ? "Akış çiziliyor" : TT.dm.kaynak === "acikla" ? "Dil modeli açıklıyor" : "Dil modeli çiziyor"), gpDugme("İptal", "tt-dm-iptal", () => { TT.dm = null; ttDmCiz(); }, "Dil modelinin cevabını bekleme"));
    kap.appendChild(satir);
    if (TT.dmHata) { const h = elYap("div", "gl-olcum-uyari tt-dm-hata"); h.append(elYap("b", "", "Öneri alınamadı"), elYap("span", "", TT.dmHata)); kap.appendChild(h); }
    const o = TT.oneri;
    if (o) {
        const s2 = elYap("div", "nt-dm-satir tt-oneri");
        s2.append(elYap("b", "tt-oneri-ad", o.kaynak === "calisma" ? (o.ad || "Çalışma") + " · iş akışı ve yapılanlar" : o.kaynak === "duzelt" ? "Dil modelinin düzeltme önerisi" : "Dil modelinin önerisi"),
            elYap("span", "kts-cip gri tt-oneri-sayi", o.kaynak === "calisma" ? ftBinlik(o.kutu) + " adım · " + ftBinlik(o.cerceve || 0) + " çerçeve · " + ftBinlik(o.ok) + " ok" : (o.kaynak === "duzelt" ? ftBinlik(o.eski_kutu) + " kutu · " + ftBinlik(o.eski_ok) + " ok → " : "") + ftBinlik(o.kutu) + " kutu · " + ftBinlik(o.ok) + " ok"));
        if (o.yeni_sayilar && o.yeni_sayilar.length) { const u = elYap("span", "nt-oneri-uyari tt-oneri-uyari", ""); u.append(elYap("b", "", "Denetleyin"), elYap("span", "", (o.kaynak === "duzelt" ? "Şu sayılar şemanızda ve isteğinizde yok: " : "Şu sayılar anlatımınızda yok: ") + o.yeni_sayilar.join(" · "))); s2.appendChild(u); }
        if (o.kaynak !== "calisma") { const dgs = gpDugme("Öneriyi Değiştir", "tt-oneri-degistir", () => ttOneriDegistir(giris.value), "Soldaki kutuya isteğinizi yazıp basın (ya da Enter): öneri tahtaya konmadan değiştirilir; istediğiniz kadar yineleyebilirsiniz"); dgs.disabled = !!TT.dm; s2.appendChild(dgs); }
        if (o.kaynak === "duzelt" && (o.eski || []).length) s2.appendChild(gpDugme("Eskisinin Yerine Koy", "tt-oneri-yerine", ttOneriYerineKoy, "Düzeltilen şekiller ve aralarındaki oklar silinir, yerine öneri çizilir; «Geri al» (Ctrl+Z) ile dönülür"));
        s2.append(gpDugme("Tahtaya Ekle", "tt-oneri-ekle gp-ana-btn", () => { const og = TT.oneri.ogeler; TT.oneri = null; ttDmCiz(); ttEkle(og); }, "Soluk görünen şemayı tahtaya çiz"),
                  gpDugme("Vazgeç", "tt-oneri-vazgec", () => { TT.oneri = null; TT.sohbet = []; ttDmCiz(); ttCiz(); }));
        kap.appendChild(s2);
        /* KONUŞMANIN İZİ: bu öneriye gelene kadar yazılan istekler, sırayla */
        if (o.kaynak !== "calisma" && (TT.sohbet || []).filter(Boolean).length) { const sr = elYap("div", "nt-dm-satir tt-sohbet"); sr.setAttribute("role", "list"); sr.setAttribute("aria-label", "Bu öneri için yazdığınız istekler");
            sr.appendChild(elYap("b", "tt-sohbet-ad", "İstekleriniz"));
            TT.sohbet.filter(Boolean).forEach((t_, i) => { const c = elYap("span", "kts-cip gri tt-sohbet-adim", (i + 1) + " · " + (t_.length > 48 ? t_.slice(0, 48) + " ..." : t_)); c.title = t_; c.setAttribute("role", "listitem"); sr.appendChild(c); });
            kap.appendChild(sr); }
    }
    /* AÇIKLAMA: kodun bulguları (çipler) + dil modelinin anlatımı */
    const ac = TT.aciklama;
    if (ac) {
        const kutu = elYap("div", "nt-oneri tt-aciklama"), bas = elYap("div", "nt-oneri-bas");
        bas.append(elYap("b", "", "Dil modelinin açıklaması"), elYap("span", "kts-cip gri tt-aciklama-sayi", (ac.secim ? "Seçimden" : "Tahtanın tamamından") + " · " + ftBinlik(ac.kutu) + " kutu · " + ftBinlik(ac.ok) + " ok"));
        (ac.bulgular || []).forEach(b => bas.appendChild(elYap("span", "kts-cip tt-bulgu " + (b.tur === "uyari" ? "sari" : "mavi"), b.metin)));
        kutu.appendChild(bas);
        if (ac.yeni_sayilar && ac.yeni_sayilar.length) { const u = elYap("div", "nt-oneri-uyari tt-aciklama-uyari"); u.append(elYap("b", "", "Denetleyin"), elYap("span", "", "Şu sayılar şemada yok: " + ac.yeni_sayilar.join(" · "))); u.title = "Dil modeli sayı üretmez; bu sayıları kendisi hesaplamış ya da tahmin etmiş olabilir."; kutu.appendChild(u); }
        kutu.appendChild(elYap("div", "nt-oneri-metin tt-aciklama-metin", ac.metin));
        const dg = elYap("div", "nt-oneri-dugme");
        dg.append(gpDugme("Yapışkan Not Olarak Ekle", "tt-aciklama-ekle", ttAciklamaNotu, "Açıklamayı şemanın yanına yapışkan not olarak ekle"), gpDugme("Kapat", "tt-aciklama-kapat", () => { TT.aciklama = null; ttDmCiz(); }));
        kutu.appendChild(dg);
        kap.appendChild(kutu);
    }
    ttDmKapsamYaz();
}
/* ---- liste ve sayfa ---- */
/* ---- silinenler ve sürümler (Notlar'daki düzenle aynı) ---- */
function ttGeriGetir(id) {
    return ttBirak().then(() => ttIstek("geri_getir", { id: id })).then(j => {
        TT.kaliciOnay = null;
        if (j.tamam && j.acik) { ttAcikKoy(j.acik); TT.hata = ""; TT.copAcik = TT.copAcik && TT.silinenler.length > 0; } else TT.hata = j.hata;
        ttSayfaCiz();
    });
}
function ttKaliciSil(id) {
    return ttIstek("kalici_sil", { id: id }).then(j => {
        TT.kaliciOnay = null;
        TT.hata = j.tamam ? "" : j.hata;
        if (!TT.silinenler.length) TT.copAcik = false;
        ttHataYaz(); ttListeCiz();
    });
}
function ttSurumGoster(no) {
    if (!TT.acik) return;
    const id = TT.acik.id;
    ttYaziKapat(true);
    ttIstek("surum", { id: id, no: no }).then(j => {
        if (!TT.acik || TT.acik.id !== id) return;
        const onceki = TT.surum && TT.surum.gorunum;     /* (başka bir sürümden geçiliyorsa tahtanın ASIL görünümü korunur) */
        if (j.tamam && j.surum) { TT.surum = j.surum; TT.hata = ""; TT.secili = []; TT.menu = null; TT.oneri = null; } else { TT.surum = null; TT.hata = j.hata; }
        ttHataYaz(); ttSurumCiz(); ttMenuCiz(); ttDmCiz();
        if (TT.surum) { const gor = onceki || JSON.stringify(TT.acik.gorunum); ttSigdir(); if (TT.surum) TT.surum.gorunum = gor; } else ttCiz();
    });
}
/* Önizleme kapanınca tahta, önizlemeden önceki görünümüne döner. */
function ttSurumKapat() {
    if (TT.surum && TT.surum.gorunum && TT.acik) { const g = JSON.parse(TT.surum.gorunum); Object.keys(TT.acik.gorunum).forEach(k => { delete TT.acik.gorunum[k]; }); Object.assign(TT.acik.gorunum, g); ttDegisti(true); }
    TT.surum = null;
    ttSurumCiz(); ttCiz();
}
function ttSurumDon(no) {
    if (!TT.acik) return;
    const id = TT.acik.id;
    ttBirak().then(() => ttIstek("surum_don", { id: id, no: no })).then(j => {
        if (j.tamam && j.acik) { ttAcikKoy(j.acik); TT.hata = ""; } else TT.hata = j.hata;
        ttSayfaCiz();
        if (j.tamam && TT.acik) ttSigdir();
    });
}
/* «Sürümler · N» düğmesi: kayıttan sonra sayı güncellenir (tahta yeniden çizilmeden) */
function ttSurumDugmeYaz() {
    const b = ttEl(".tt-surum-dugme"), a = TT.acik;
    if (!b || !a) return;
    const n = (a.surumler || []).length;
    b.textContent = "Sürümler" + (n ? " · " + ftBinlik(n) : "");
    b.title = n ? "Tahtanın önceki halleri: birini gösterip o sürüme dönebilirsiniz" : "Henüz önceki sürüm yok; tahta değiştikçe önceki halleri saklanır";
    b.disabled = !n;
    b.setAttribute("aria-pressed", TT.surumAcik ? "true" : "false");
}
function ttSurumCiz() {
    const kap = ttEl(".tt-surum-panel"), a = TT.acik;
    if (!kap) return;
    kap.textContent = "";
    kap.hidden = !TT.surumAcik;
    if (!TT.surumAcik || !a) return;
    if (TT.surum) {
        const bas = elYap("div", "nt-oneri-bas tt-surum-bas");
        bas.append(elYap("b", "", "Önceki sürüm: " + gpTarih(TT.surum.zaman)), elYap("span", "kts-cip gri tt-surum-sayi", ftBinlik(TT.surum.ogeler.length) + " öğe"),
            gpDugme("Bu Sürüme Dön", "tt-surum-don gp-ana-btn", () => ttSurumDon(TT.surum.no), "Tahta bu sürümdeki çizime döner; şimdiki çizim de sürüm olarak saklanır"),
            gpDugme("Kapat", "tt-surum-kapat", ttSurumKapat, "Önizlemeyi kapat, tahtaya dön"));
        kap.appendChild(bas);
    }
    const liste = elYap("div", "nt-surum-liste");
    (a.surumler || []).forEach(x => {
        const b = elYap("button", "nt-surum-oge tt-surum-oge" + (TT.surum && TT.surum.no === x.no ? " secili" : ""), "");
        b.type = "button";
        b.title = "Bu sürümdeki çizimi tahtada göster";
        b.append(elYap("b", "", gpTarih(x.zaman)), elYap("span", "nt-surum-on", ""), elYap("span", "nt-surum-uz", ftBinlik(x.oge) + " öğe"));
        b.onclick = () => ttSurumGoster(x.no);
        liste.appendChild(b);
    });
    kap.appendChild(liste);
}
function ttListeCiz() {
    const l = ttEl(".nt-liste"), say = ttEl(".nt-sayi"), araQ = (TT.ara || "").trim().toLocaleLowerCase("tr-TR");
    if (!l) return;
    l.textContent = "";
    if (say) say.textContent = ftBinlik(TT.tahtalar.length) + " tahta";
    /* SİLİNENLER düğmesi (sol altta): silinmiş tahta varsa görünür; basınca liste silinenleri gösterir */
    const cop = ttEl(".tt-cop-dugme");
    if (cop) { cop.hidden = !TT.silinenler.length && !TT.copAcik; cop.textContent = TT.copAcik ? "Tahtalara Dön" : "Silinenler · " + ftBinlik(TT.silinenler.length);
        cop.title = TT.copAcik ? "Tahta listesine dön" : "Silinen tahtalar " + ftBinlik(TT.sinir.cop_gun || 30) + " gün saklanır; geri getirebilirsiniz"; cop.setAttribute("aria-pressed", TT.copAcik ? "true" : "false"); }
    if (TT.copAcik) {
        if (say) say.textContent = ftBinlik(TT.silinenler.length) + " silinen tahta";
        if (!TT.silinenler.length) { l.appendChild(elYap("div", "nt-liste-bos", "Silinen tahta yok")); return; }
        TT.silinenler.forEach(t => {
            const k = elYap("div", "nt-oge nt-cop-oge", "");
            k.append(elYap("b", "nt-oge-ad", t.ad), elYap("span", "nt-oge-on", ftBinlik(t.oge || 0) + " öğe"), elYap("span", "nt-oge-tarih", "Silindi: " + gpTarih(t.silindi)));
            const dg = elYap("div", "nt-cop-dg");
            if (TT.kaliciOnay === t.id) dg.append(elYap("b", "gp-sil-soru nt-kalici-soru", "Kalıcı silinsin mi? Geri alınamaz."), gpDugme("Evet, Sil", "tt-kalici-evet gp-ana-btn", () => ttKaliciSil(t.id), "«" + t.ad + "» tahtasını kalıcı olarak sil"),
                gpDugme("Vazgeç", "tt-kalici-vazgec", () => { TT.kaliciOnay = null; ttListeCiz(); }));
            else dg.append(gpDugme("Geri Getir", "tt-geri-getir", () => ttGeriGetir(t.id), "«" + t.ad + "» tahtasını geri getir"), gpDugme("Kalıcı Sil", "tt-kalici-sil", () => { TT.kaliciOnay = t.id; ttListeCiz(); }, "«" + t.ad + "» tahtasını kalıcı olarak sil"));
            k.appendChild(dg);
            l.appendChild(k);
        });
        return;
    }
    const kps = ttEl(".nt-kapsam-satir");
    if (kps) kps.querySelectorAll(".nt-kapsam-sec").forEach(c => { const s_ = c.dataset.kapsam === (TT.kapsam || "benim"); c.classList.toggle("secili", s_); c.setAttribute("aria-pressed", s_ ? "true" : "false"); if (c.dataset.kapsam === "ortak") ortakSekmeYaz("tahta", c, "Ortak Tahtalar"); });
    yrmCiz("tahta");
    if (TT.kapsam === "ortak") {                          /* ORTAK TAHTALAR: başkalarının tahtaları, sahibine göre gruplu (salt okunur) */
        if (cop) cop.hidden = true;
        const tum = TT.ortak;
        if (tum == null) { l.appendChild(elYap("div", "nt-liste-bos", "Ortak tahtalar okunuyor")); if (say) say.textContent = ""; return; }
        const v = tum.filter(t => !araQ || (t.ad + " " + (t.sahip_ad || "")).toLocaleLowerCase("tr-TR").indexOf(araQ) !== -1);
        if (say) say.textContent = araQ ? ftBinlik(v.length) + " / " + ftBinlik(tum.length) + " tahta" : ftBinlik(tum.length) + " tahta";
        if (!v.length) { l.appendChild(elYap("div", "nt-liste-bos", tum.length ? "Aramaya uyan tahta yok" : "Ortak alanda başkasının tahtası yok")); return; }
        const sahipler = [];
        v.forEach(t => { let g = sahipler.find(x => x.id === t.sahip); if (!g) { g = { id: t.sahip, ad: t.sahip_ad || t.sahip, tahtalar: [] }; sahipler.push(g); } g.tahtalar.push(t); });
        sahipler.sort((x, y) => x.ad.localeCompare(y.ad, "tr")).forEach(g => { const b = ntKlasorBasi(g, g.tahtalar.length, "sahip", TT_KLASOR); l.appendChild(b.kok); if (!b.kapali) g.tahtalar.forEach(t => l.appendChild(ttKartYap(t, 1, true))); });
        return;
    }
    if (TT.klasorForm && TT.klasorForm.tur === "yeni") l.appendChild(ntKlasorFormu("yeni", null, TT_KLASOR));
    if (araQ) {                                           /* ARAMA: klasör ağacı yerine eşleşen tahtalar düz listede */
        const uygun = TT.tahtalar.filter(t => t.ad.toLocaleLowerCase("tr-TR").indexOf(araQ) !== -1);
        if (say) say.textContent = ftBinlik(uygun.length) + " / " + ftBinlik(TT.tahtalar.length) + " tahta";
        if (!uygun.length) l.appendChild(elYap("div", "nt-liste-bos", "Aramaya uyan tahta yok"));
        uygun.forEach(t => l.appendChild(ttKartYap(t, 0)));
        return;
    }
    if (!TT.tahtalar.length && !TT.klasorler.length) { l.appendChild(elYap("div", "nt-liste-bos", "Henüz tahta yok")); return; }
    if (!TT.klasorler.length) { TT.tahtalar.forEach(t => l.appendChild(ttKartYap(t, 0))); return; }
    const klasorVar = new Set(TT.klasorler.map(k => k.id));
    TT.klasorler.forEach(k => {
        const icinde = TT.tahtalar.filter(t => t.klasor === k.id), b = ntKlasorBasi(k, icinde.length, "klasor", TT_KLASOR);
        l.appendChild(b.kok);
        const altSatir = ntKlasorAltSatir(k, TT_KLASOR, "Bu Klasöre Tahta", () => ttYeniTahta({ klasor: k.id }), "Tahtalar");
        if (altSatir) l.appendChild(altSatir);
        if (!b.kapali) { if (!icinde.length) l.appendChild(elYap("div", "nt-liste-bos nt-klasor-bos", "Bu klasörde tahta yok")); icinde.forEach(t => l.appendChild(ttKartYap(t, 1))); }
    });
    const disinda = TT.tahtalar.filter(t => !t.klasor || !klasorVar.has(t.klasor)), b0 = ntKlasorBasi({ id: "", ad: "Klasörsüz" }, disinda.length, "klasor", TT_KLASOR);
    l.appendChild(b0.kok);
    if (!b0.kapali) disinda.forEach(t => l.appendChild(ttKartYap(t, 1)));
}
/* ==== TAHTA: KLASÖRLER, ORTAK ALAN, KÜÇÜK RESİMLİ LİSTE (Notlar'daki düzenin aynısı; yardımcılar ortaktır) ==== */
const TT_KLASOR = { d: TT, ciz: () => ttListeCiz(), istek: (i, e) => ttKlasorIstek(i, e), anahtar: "amp_tahta_klasor_kapali", surukle: "text/amp-tahta" };
function ttKlasorIstek(islem, ek) {
    return ttIstek(islem, ek).then(j => {
        TT.hata = j.tamam ? "" : j.hata;
        if (j.tamam) { TT.klasorForm = null; TT.klasorSil = null; TT.klasorAcik = null; TT.tasiAcik = false; }
        ttHataYaz(); ttListeCiz(); ttYolCiz();
        return j;
    });
}
function ttYeniTahta(ek) {
    TT.sablonAcik = false;
    const govde = typeof ek === "string" ? (ek ? { sablon: ek } : { ad: "" }) : Object.assign({ ad: "" }, ek || {}), sigdir = !!(govde.sablon || govde.kopya);
    return ttBirak().then(() => ttIstek("olustur", govde)).then(j => {
        if (j.tamam && j.acik) { ttAcikKoy(j.acik); TT.ortakAcik = null; TT.kapsam = "benim"; TT.hata = ""; TT.copAcik = false; } else TT.hata = j.hata;
        ttSayfaCiz();
        if (j.tamam && sigdir && TT.acik) ttSigdir();
        const ae = ttEl(".tt-ad");
        if (j.tamam && ae) { ae.focus(); ae.select(); }
        return j;
    });
}
function ttOrtakYukle() { return ttIstek("ortak").then(j => { if (!j.tamam) { TT.hata = j.hata; TT.ortak = TT.ortak || []; } return j; }); }
function ttKapsamSec(k) {
    if (TT.kapsam === k) return;
    TT.kapsam = k; TT.copAcik = false;
    if (k === "benim") { if (TT.ortakAcik) { TT.ortakAcik = null; ttSayfaCiz(); } else ttListeCiz(); return; }
    ttListeCiz();
    ttOrtakYukle().then(() => { ttHataYaz(); ttListeCiz(); });
}
function ttOrtakAc(sahip, id) {
    return ttBirak().then(() => ttIstek("onizleme", { id: id, sahip: sahip })).then(j => {
        if (j.tamam && j.onizleme) { TT.ortakAcik = j.onizleme; TT.hata = ""; TT.kapsam = "ortak"; TT.secili = []; } else TT.hata = j.hata;
        ttSayfaCiz();
    });
}
function ttIsaret(ek) {
    const a = TT.acik;
    if (!a) return Promise.resolve();
    return ttIstek("isaret", Object.assign({ id: a.id }, ek)).then(j => { TT.hata = j.tamam ? "" : j.hata; ttHataYaz(); ttListeCiz(); ttYolCiz(); });
}
/* Küçük resim: tahtanın kayıtlı çiziminden (sunucu: «onizleme»); kimlik + son değişiklik zamanına göre saklanır, tahta
   değişince yenilenir. İstekler sırayla gider (sunucuyu aynı anda çok istekle yormamak için). Boş tahtada resim yok. */
function ttKucukResim(img, t, sahip) {
    const anahtar = t.id + "@" + (sahip || ""), k = TT.kucuk[anahtar];
    const koy = src => { if (src) img.src = src; img.hidden = !src; };
    if (!(t.oge > 0)) { koy(""); return; }
    if (k && k.zaman === t.zaman && k.src !== undefined) { koy(k.src); return; }
    img.hidden = true;
    if (!(k && k.zaman === t.zaman && k.bekleyen)) {
        const bekleyen = TT.kucukSira = (TT.kucukSira || Promise.resolve()).then(() => ttIstek("onizleme", sahip ? { id: t.id, sahip: sahip } : { id: t.id })).then(j => {
            let src = "";
            if (j.tamam && j.onizleme) { const d_ = ttOnizlemeSvg(j.onizleme); src = d_ ? "data:image/svg+xml;charset=utf-8," + encodeURIComponent(d_.svg) : ""; }
            TT.kucuk[anahtar] = { zaman: t.zaman, src: src };
        });
        TT.kucuk[anahtar] = { zaman: t.zaman, bekleyen: bekleyen };
    }
    TT.kucuk[anahtar].bekleyen.then(() => { if (img.isConnected) koy((TT.kucuk[anahtar] || {}).src || ""); });
}
/* Listede bir tahta: küçük resmi, adı, öğe sayısı, tarihi (kendi tahtam ya da ortak tahta). */
function ttKartYap(t, duzey, ortak) {
    const acikMi = ortak ? !!TT.ortakAcik && TT.ortakAcik.id === t.id : !TT.ortakAcik && !!TT.acik && TT.acik.id === t.id;
    const b = elYap("button", "nt-oge tt-kart" + (acikMi ? " secili" : "") + (ortak ? " nt-ortak-oge" : ""), "");
    b.type = "button"; b.dataset.id = t.id;
    if (duzey) b.dataset.duzey = String(duzey);
    b.setAttribute("aria-current", acikMi ? "true" : "false");
    const res = document.createElement("img"), ust = elYap("span", "nt-oge-ust"), rozet = elYap("span", "nt-oge-rozet"), tarih = elYap("span", "nt-oge-tarih", ntKisaTarih(t.zaman));
    const resKap = elYap("span", "tt-kucuk-kap");
    res.className = "tt-kucuk"; res.alt = ""; res.draggable = false; res.hidden = true;
    resKap.appendChild(res);
    ust.appendChild(elYap("b", "nt-oge-ad", t.ad));
    if (t.ozel) rozet.appendChild(elYap("span", "kts-cip gri nt-oge-ozel", "Yalnız Ben"));
    if (t.sablon) rozet.appendChild(elYap("span", "kts-cip mavi nt-oge-sablon", "Şablon"));
    if (ortak && ortakYeniMi("tahta", t)) { const yc = elYap("span", "kts-cip sari nt-oge-yeni", "Yeni"); yc.title = "Ortak alana son bakışınızdan beri eklendi ya da değişti"; rozet.appendChild(yc); }
    if (t.yorum) rozet.appendChild(yrmCip("tahta", t, ortak ? t.sahip : ""));
    tarih.title = gpTarih(t.zaman);
    b.append(resKap, ust, elYap("span", "nt-oge-on", ftBinlik(t.oge || 0) + " öğe"), tarih);
    if (rozet.firstChild) b.appendChild(rozet);
    ttKucukResim(res, t, ortak ? t.sahip : "");
    if (ortak) b.onclick = () => { if (!acikMi) ttOrtakAc(t.sahip, t.id); };
    else {
        b.onclick = () => { if (!acikMi) ttAc(t.id); };
        b.draggable = true;
        b.addEventListener("dragstart", e => { try { e.dataTransfer.setData("text/amp-tahta", t.id); e.dataTransfer.effectAllowed = "move"; } catch (x) { /* sürüklenemedi */ } });
    }
    return b;
}
/* Tahtanın yeri ve işaretleri (başlığın altında ince satır): klasörü (basınca klasör çipleri: hemen taşınır), «Yalnız Ben», «Şablon». */
function ttYolCiz() {
    const kap = ttEl(".tt-yol"), a = TT.acik;
    if (!kap || !a) return;
    kap.textContent = "";
    const satir = TT.tahtalar.find(t => t.id === a.id) || {}, kl = TT.klasorler.find(k => k.id === satir.klasor);
    const kd = gpDugme(kl ? kl.ad : "Klasörsüz", "nt-yol-klasor", () => { TT.tasiAcik = !TT.tasiAcik; ttYolCiz(); }, "Tahtanın klasörü; başka klasöre taşımak için basın");
    kd.setAttribute("aria-expanded", TT.tasiAcik ? "true" : "false");
    const cip = (ad, sinif, acik, ipucu, tikla) => { const c = elYap("button", "gl-cip gl-cip-tik " + sinif + (acik ? " secili" : ""), ad); c.type = "button"; c.title = ipucu; c.setAttribute("aria-pressed", acik ? "true" : "false"); c.onclick = tikla; return c; };
    kap.append(kd, cip("Yalnız Ben", "nt-ozel", !!satir.ozel, satir.ozel ? "Bu tahtayı yalnız siz görüyorsunuz; basınca ortak alanda herkes görür (salt okunur)" : "Bu tahtayı ortak alanda herkes görebilir (salt okunur); basınca yalnız siz görürsünüz", () => ttIsaret({ ozel: !satir.ozel })),
        cip("Şablon", "nt-sablon-isaret", !!satir.sablon, satir.sablon ? "Bu tahta şablon menüsünde çıkıyor; basınca şablonluktan çıkar" : "Tahtayı şablon yap: «Şablon» menüsünde herkese çıkar, seçen kendi kopyasını alır", () => ttIsaret({ sablon: !satir.sablon })));
    if (TT.tasiAcik) {
        const st = elYap("div", "nt-tasi-satir"); st.setAttribute("role", "group"); st.setAttribute("aria-label", "Tahtanın taşınacağı klasör");
        [{ id: "", ad: "Klasörsüz" }].concat(TT.klasorler).forEach(k => { const c = cip(k.ad, "nt-tasi-sec", (satir.klasor || "") === k.id || (!k.id && !kl), "Tahtayı «" + k.ad + "» " + (k.id ? "klasörüne taşı" : "olarak bırak (klasörden çıkar)"), () => ttKlasorIstek("tasi", { id: a.id, klasor: k.id })); c.dataset.klasor = k.id; st.appendChild(c); });
        kap.appendChild(st);
    }
}
/* ORTAK TAHTA (başkasının tahtası): SALT OKUNUR görünüm; çizim alana sığdırılmış resim olarak gösterilir. «Kopyasını Al»
   tahtayı kendi tahtalarıma kopyalar (kopya düzenlenir; sahibinin tahtası değişmez). */
function ttOkuCiz(sag, oa) {
    const bas = elYap("div", "nt-bas tt-bas nt-oku-bas"), d_ = ttOnizlemeSvg(oa), alan = elYap("div", "tt-oku-alan");
    bas.append(elYap("b", "nt-oku-ad", oa.ad), elYap("span", "kts-cip mavi nt-oku-sahip", "Sahibi: " + (oa.sahip_ad || oa.sahip)), elYap("span", "kts-cip gri nt-oku-salt", "Salt okunur"), elYap("span", "nt-oge-tarih nt-oku-tarih", gpTarih(oa.zaman)),
        yrmDugme("tahta"), gpDugme("Kopyasını Al", "nt-oku-kopya gp-ana-btn", () => ttYeniTahta({ kopya: { sahip: oa.sahip, id: oa.id } }), "Tahtanın kopyasını kendi tahtalarınıza alın; kopyayı düzenleyebilirsiniz (sahibinin tahtası değişmez)"),
        gpDugme("Kapat", "nt-oku-kapat", () => { TT.ortakAcik = null; ttSayfaCiz(); }, "Ortak tahtayı kapat"));
    if (d_ && d_.svg) { const r = document.createElement("img"); r.className = "tt-oku-resim"; r.alt = "«" + oa.ad + "» tahtasının çizimi"; r.draggable = false; r.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(d_.svg); alan.appendChild(r);
        /* YAKINLAŞTIRMA: 0 = alana sığdır (varsayılan); değilse çizimin gerçek boyunun katı. Büyütülünce alan kaydırılır. */
        const ADIM = [0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4], yk = elYap("div", "tt-oku-yakin"), yuzde = gpDugme("Sığdır", "tt-oku-sigdir", () => koy(0), "Çizimi alana sığdır");
        yk.setAttribute("role", "group"); yk.setAttribute("aria-label", "Yakınlaştırma");
        const koy = z => { TT.okuZoom = z; alan.classList.toggle("tt-oku-serbest", z > 0); r.style.width = z > 0 ? Math.round(d_.en * z) + "px" : ""; yuzde.textContent = z > 0 ? "%" + Math.round(z * 100) : "Sığdır"; yuzde.title = z > 0 ? "Çizimi alana sığdır" : "Çizim alana sığdırılmış"; az.disabled = z > 0 && z <= ADIM[0]; art.disabled = z >= ADIM[ADIM.length - 1]; };
        const adim = yon => { const z = TT.okuZoom || 0; if (!z) { koy(yon > 0 ? 1 : 0.5); return; } const i = ADIM.findIndex(x => x >= z - 0.001); koy(ADIM[Math.max(0, Math.min(ADIM.length - 1, (i === -1 ? ADIM.length - 1 : i) + yon))]); };
        const az = gpDugme("−", "tt-oku-az", () => adim(-1), "Uzaklaştır"), art = gpDugme("+", "tt-oku-art", () => adim(1), "Yakınlaştır");
        az.setAttribute("aria-label", "Uzaklaştır"); art.setAttribute("aria-label", "Yakınlaştır");
        yk.append(az, yuzde, art);
        bas.insertBefore(yk, bas.querySelector(".yrm-dugme"));
        alan.addEventListener("wheel", e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); adim(e.deltaY < 0 ? 1 : -1); }, { passive: false });
        koy(0); }
    else alan.appendChild(elYap("div", "nt-bos", "Bu tahta boş"));
    sag.append(bas, alan);
}
function ttAcikKoy(a) {
    TT.acik = a;
    if (a) { a.kayitliAni = JSON.stringify(a.ogeler); a.kayitliGor = JSON.stringify(a.gorunum); }
    TT.secili = []; TT.gecmis = []; TT.ileri = []; TT.oneri = null; TT.aciklama = null; TT.dm = null; TT.dmHata = ""; TT.silOnay = false; TT.kayit = "tamam"; TT.kayitHata = ""; TT.is = null; TT.yazi = null; TT.arac = "sec";
    TT.menu = null; TT.kilavuz = []; TT.panelAni = ""; TT.bagAcik = false; TT.bagListe = ""; TT.bul.esler = []; TT.bul.no = 0; TT.bosluk = false; TT.ozelAcik = ""; TT.surumAcik = false; TT.surum = null;
    if (TT.sunum) { cancelAnimationFrame(TT.sunum.kare); TT.sunum = null; document.body.classList.remove("tt-sunum-acik"); }
}
function ttAc(id) {
    return ttBirak().then(() => ttIstek("ac", { id: id })).then(j => {
        TT.ortakAcik = null; TT.tasiAcik = false;
        if (j.tamam && j.acik) { ttAcikKoy(j.acik); TT.hata = ""; if (TT.kapsam === "ortak") TT.kapsam = "benim"; }
        else { TT.hata = j.hata; if (TT.acik && TT.acik.id === id) ttAcikKoy(null); }
        ttSayfaCiz();
    });
}
function tasarimAc() {
    if (!TT.yuklendi) ttSayfaCiz();
    ttIstek("liste").then(j => {
        const ilk = !TT.yuklendi, hedef = TT.bekleyenAc;
        if (j.tamam && TT.ortak == null) ttIstek("ortak").then(() => { if (Array.isArray(TT.ortak)) ttListeCiz(); });      /* (ortak alandaki yenilikler: sekmede sayısı yazar) */
        TT.yuklendi = true;
        TT.bekleyenAc = null;
        TT.hata = j.tamam ? "" : j.hata;
        /* (bir nottaki gömülü tahtadan gelindiyse o tahta açılır) */
        /* (Gösterge Paneli'nden kart gönderildiyse, tahta açıldıktan sonra kartın resmi tahtaya eklenir) */
        const resimKoy = () => { const v = TT.bekleyenResim; TT.bekleyenResim = null; if (!v || !TT.acik || TT.acik.id !== hedef) return;
            fetch(v).then(r => r.blob()).then(b => ttResimEkle(new File([b], "kart.png", { type: "image/png" }))).catch(() => { TT.hata = "Kartın resmi tahtaya eklenemedi."; ttHataYaz(); }); };
        /* (Kaynak Tablolar'dan «Tablo Akışını Çiz» ile gelindiyse çizimin TAMAMI görünecek biçimde sığdırılır) */
        const sigdir = () => { if (!TT.bekleyenSigdir) return; TT.bekleyenSigdir = false; if (TT.acik && TT.acik.id === hedef && TT.acik.ogeler.length) ttSigdir(); };
        if (hedef && j.tamam && TT.tahtalar.some(t => t.id === hedef)) { if (TT.acik && TT.acik.id === hedef) { ttListeCiz(); ttCiz(); resimKoy(); sigdir(); } else ttAc(hedef).then(() => { resimKoy(); sigdir(); }); }
        else if (ilk && j.tamam && TT.tahtalar.length) ttAc(TT.tahtalar[0].id);
        else if (ilk) ttSayfaCiz();
        else { ttListeCiz(); ttCiz(); }
    });
}
function ttSayfaCiz() {
    const kok = document.getElementById("tt-kok");
    if (!kok) return;
    kok.textContent = "";
    TT.panelAni = "";
    const hata = elYap("div", "gl-olcum-uyari yz-bildirim tt-hata");      /* (sağ kutunun içinde YÜZER: sayfayı kaydırmaz) */
    hata.hidden = true; hata.setAttribute("role", "status");
    const ust = elYap("div", "gp-ust");
    ust.append(elYap("h2", "gp-baslik", "Tasarım Tahtası"), elYap("span", "gp-alt-baslik", "Tahtalarınız ortak alanda görünür; çizdikçe kendiliğinden kaydedilir."));
    kok.appendChild(ust);
    const govde = elYap("div", "nt-govde tt-govde" + (TT.ayar.genis ? " tt-genis" : ""));
    /* SOL: tahta listesi (Notlar'la aynı düzen); başlıktaki düğmeyle gizlenir, tahta genişler */
    const sol = elYap("div", "gp-kutu nt-sol");
    const solUst = elYap("div", "nt-sol-ust");
    /* sablon: boş tahta yerine bir şablonla açılır: sunucudaki hazır şablonlar (tasarim.SABLONLAR; yerleşimi kod hesaplar),
       kendi «Şablon» işaretli tahtalarım ve ortak alandaki şablonlar (seçen KENDİ kopyasını alır) */
    const yeni = gpDugme("Yeni Tahta", "tt-yeni gp-ana-btn", () => { yeni.disabled = true; ttYeniTahta(""); }, "Boş bir tahta aç");
    yeni.disabled = !TT.yuklendi;
    const sablonSatir = elYap("div", "nt-sablon-satir tt-sablon-satir");
    const sablonDoldur = () => {
        sablonSatir.textContent = "";
        TT.sablonlar.forEach(x => { const b = elYap("button", "gl-cip gl-cip-tik tt-sablon-sec", x[1]); b.type = "button"; b.dataset.sablon = x[0]; b.title = "«" + x[1] + "» şablonuyla yeni tahta aç"; b.onclick = () => ttYeniTahta(x[0]); sablonSatir.appendChild(b); });
        TT.tahtalar.filter(t => t.sablon).map(t => ({ id: t.id, ad: t.ad, sahip: "", kimden: "" })).concat((TT.ortak || []).filter(t => t.sablon).map(t => ({ id: t.id, ad: t.ad, sahip: t.sahip, kimden: t.sahip_ad })))
            .forEach(x => { const b = elYap("button", "gl-cip gl-cip-tik tt-sablon-sec tt-sablon-tahta", x.ad); b.type = "button"; b.dataset.id = x.id; b.title = "«" + x.ad + "» şablonunun kopyasıyla yeni tahta aç" + (x.kimden ? " (hazırlayan: " + x.kimden + ")" : "");
                b.onclick = () => ttYeniTahta({ kopya: { sahip: x.sahip, id: x.id } }); sablonSatir.appendChild(b); });
    };
    const sablonDugme = gpDugme("Şablon", "nt-sablon-dugme tt-sablon-dugme", () => { TT.sablonAcik = !TT.sablonAcik; sablonSatir.hidden = !TT.sablonAcik; sablonDugme.setAttribute("aria-expanded", TT.sablonAcik ? "true" : "false");
        if (TT.sablonAcik && TT.ortak == null) ttOrtakYukle().then(() => { if (sablonSatir.isConnected) sablonDoldur(); }); }, "Hazır bir şablonla tahta aç");
    sablonDugme.setAttribute("aria-expanded", TT.sablonAcik ? "true" : "false"); sablonDugme.disabled = !TT.yuklendi;
    sablonSatir.hidden = !TT.sablonAcik; sablonSatir.setAttribute("role", "group"); sablonSatir.setAttribute("aria-label", "Tahta şablonları");
    sablonDoldur();
    const klasorDugme = gpDugme("Klasör", "nt-klasor-ekle tt-klasor-ekle", () => { TT.kapsam = "benim"; TT.copAcik = false; TT.klasorForm = TT.klasorForm && TT.klasorForm.tur === "yeni" ? null : { tur: "yeni", deger: "" }; if (TT.ortakAcik) { TT.ortakAcik = null; ttSayfaCiz(); } else ttListeCiz(); }, "Yeni klasör aç (tahtalarınızı gruplamak için)");
    klasorDugme.disabled = !TT.yuklendi;
    const kapsamSatir = elYap("div", "nt-kapsam-satir");
    kapsamSatir.setAttribute("role", "group"); kapsamSatir.setAttribute("aria-label", "Gösterilen tahtalar");
    [["benim", "Tahtalarım", "Kendi tahtalarınız (klasörleriyle)"], ["ortak", "Ortak Tahtalar", "Başkalarının ortak alandaki tahtaları (salt okunur; kopyasını alabilirsiniz)"]].forEach(x => { const c = elYap("button", "gl-cip gl-cip-tik nt-kapsam-sec", x[1]); c.type = "button"; c.dataset.kapsam = x[0]; c.title = x[2]; c.onclick = () => ttKapsamSec(x[0]); kapsamSatir.appendChild(c); });
    solUst.append(yeni, sablonDugme, klasorDugme, elYap("span", "kts-cip gri nt-sayi", ""));
    const ara = document.createElement("input");
    ara.type = "search"; ara.className = "nt-ara tt-ara"; ara.placeholder = "Tahtalarda ara"; ara.value = TT.ara || ""; ara.setAttribute("aria-label", "Tahtaların adında ara");
    ara.oninput = () => { TT.ara = ara.value; ttListeCiz(); };
    sol.append(solUst, sablonSatir, kapsamSatir, ara, elYap("div", "nt-liste"), gpDugme("", "nt-cop-dugme tt-cop-dugme", () => { TT.copAcik = !TT.copAcik; TT.kaliciOnay = null; ttListeCiz(); }));
    /* SAĞ: açık tahta */
    const sag = elYap("div", "gp-kutu nt-sag tt-sag");
    const oa = TT.ortakAcik || null, a = oa ? null : TT.acik;
    const dg = (ikon, sinif, ipucu, tikla, ad) => { const b = elYap("button", "tt-dg " + sinif); b.type = "button"; b.title = ipucu; b.setAttribute("aria-label", ad || ipucu); b.appendChild(ttIkon(ikon)); b.onclick = tikla; return b; };
    if (oa) ttOkuCiz(sag, oa);
    else if (!a) sag.appendChild(gpBosDurum(!TT.yuklendi ? "Tahtalar yükleniyor" : TT.tahtalar.length ? "Soldan bir tahta seçin" : "Henüz tahta yok; «Yeni Tahta» ile başlayın", "Son değişen tahtalar", TT.yuklendi ? TT.tahtalar : [], t => ttAc(t.id)));
    else {
        const bas = elYap("div", "nt-bas tt-bas");
        const ad = document.createElement("input");
        ad.type = "text"; ad.className = "gp-ad-giris nt-ad tt-ad"; ad.value = a.ad; ad.maxLength = TT.sinir.ad; ad.setAttribute("aria-label", "Tahtanın adı");
        ad.oninput = () => ttDegisti(true);
        ad.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); ad.blur(); } };
        ad.onblur = () => { if (!ad.value.trim()) ad.value = a.ad; };
        const yeniden = gpDugme("Yeniden Dene", "tt-yeniden", () => ttKaydet(true), "Kaydı yeniden dene");
        yeniden.hidden = true;
        bas.append(dg("liste", "tt-liste-btn", "Tahta listesini göster / gizle", () => ttAyar("genis"), "Tahta listesi"), ad, elYap("span", "kts-cip tt-durum", ""),
            gpDugme("Kaydet", "tt-kaydet", () => { ttYaziKapat(true); ttKaydet(true); }, "Tahtayı şimdi kaydet (Ctrl+S). Çizdikleriniz ayrıca kendiliğinden de kaydedilir"), yeniden, elYap("span", "kts-cip gri tt-oge-sayi", ""));
        /* SÜRÜMLER: tahtanın sunucuda saklanan önceki halleri */
        bas.appendChild(yrmDugme("tahta"));
        bas.appendChild(gpDugme("Sürümler", "tt-surum-dugme", () => { TT.surumAcik = !TT.surumAcik; if (!TT.surumAcik && TT.surum) { ttSurumKapat(); ttSurumDugmeYaz(); return; } ttSurumCiz(); ttSurumDugmeYaz(); }));
        if (TT.silOnay) bas.append(elYap("b", "gp-sil-soru nt-sil-soru", "Bu tahta silinsin mi?"),
            gpDugme("Evet, Sil", "tt-sil-evet gp-ana-btn", () => { TT.silOnay = false; const id = a.id;
                /* (silmeden önce bekleyen değişiklik kaydedilir: geri getirilen tahta son haliyle gelsin) */
                ttBirak().then(() => { ttAcikKoy(null); return ttIstek("sil", { id: id }); }).then(j => { TT.hata = j.tamam ? "" : j.hata; if (TT.tahtalar.length) ttAc(TT.tahtalar[0].id); else ttSayfaCiz(); }); }, "«" + a.ad + "» tahtasını sil (silinenlerden geri getirilebilir)"),
            gpDugme("Vazgeç", "tt-sil-vazgec", () => { TT.silOnay = false; ttSayfaCiz(); }));
        else bas.appendChild(gpDugme("Sil", "tt-sil", () => { ttYaziKapat(true); TT.silOnay = true; ttSayfaCiz(); }, "«" + a.ad + "» tahtasını sil"));
        /* TAHTA: çizim alanı; araçlar üstünde yüzen adalardadır (tt-kat) */
        const alan = elYap("div", "tt-alan");
        alan.tabIndex = 0;
        alan.setAttribute("role", "application");
        alan.setAttribute("aria-label", "Çizim tahtası");
        alan.appendChild(ttSvg("svg", { "class": "tt-svg", width: "100%", height: "100%" }));
        const kat = elYap("div", "tt-kat");
        const ada = (sinif, rol, etiket) => { const d = elYap("div", "tt-ada " + sinif); if (rol) d.setAttribute("role", rol); if (etiket) d.setAttribute("aria-label", etiket);
            ["pointerdown", "pointerup", "dblclick", "contextmenu"].forEach(olay => d.addEventListener(olay, e => e.stopPropagation()));
            kat.appendChild(d); return d; };
        /* sol üst: menü */
        const menuAda = ada("tt-ada-menu");
        const mb = dg("menu", "tt-menu-btn", "Menü: dosya, dışa aktarma, ızgara, zemin, kısayollar", () => ttMenuAc("ana"), "Menü");
        mb.setAttribute("aria-haspopup", "menu");
        menuAda.appendChild(mb);
        /* üst orta: araç çubuğu */
        const araclar = ada("tt-araclar", "toolbar", "Çizim araçları");
        araclar.appendChild(dg("kilit", "tt-arac-kilit", "Aracı seçili tut (Q): çizdikten sonra «Seç» aracına dönülmez", () => ttAyar("aracKilit"), "Aracı seçili tut"));
        araclar.appendChild(elYap("span", "tt-ada-ayrac"));
        TT_ARACLAR.forEach(x => { const b = dg(x[0], "tt-arac", x[4] + " (" + [x[2], x[3]].filter(Boolean).join(" / ") + ")", () => ttAracKoy(x[0]), x[1]); b.dataset.arac = x[0];
            if (x[2]) b.appendChild(elYap("span", "tt-dg-kisayol", x[2]));
            araclar.appendChild(b); });
        const resimGiris = document.createElement("input");
        resimGiris.type = "file"; resimGiris.accept = "image/png,image/jpeg,image/gif,image/webp"; resimGiris.className = "tt-resim-giris"; resimGiris.hidden = true; resimGiris.setAttribute("aria-label", "Tahtaya eklenecek resim");
        resimGiris.onchange = () => { const f = resimGiris.files && resimGiris.files[0]; resimGiris.value = ""; ttResimEkle(f); };
        araclar.append(dg("resim", "tt-resim-btn", "Resim ekle (I). Panodaki resim Ctrl+V ile, dosya sürükleyip bırakarak da eklenir", () => resimGiris.click(), "Resim ekle"), resimGiris);
        araclar.appendChild(elYap("span", "tt-ada-ayrac"));
        const diger = dg("sekiller", "tt-arac tt-arac-diger", "Öteki şekiller (üçgen, silindir, paralelkenar, altıgen, yıldız, konuşma balonu, bulut), çerçeve ve şekil kitaplığınız", () => ttMenuAc("sekil"), "Öteki şekiller ve kitaplık");
        diger.dataset.arac = "diger"; diger.dataset.ikon = "sekiller"; diger.setAttribute("aria-haspopup", "menu");
        araclar.appendChild(diger);
        /* sol: biçim paneli (ttPanelCiz doldurur) */
        const panel = ada("tt-panel", "group", "Biçim");
        panel.hidden = true;
        /* sol alt: yakınlık ve geri al / yinele */
        const alt = ada("tt-ada-alt", "group", "Görünüm");
        const yuzde = elYap("button", "tt-dg tt-yakin", ""); yuzde.type = "button"; yuzde.title = "Yakınlığı %100 yap (Ctrl+0)"; yuzde.setAttribute("aria-label", "Yakınlığı yüzde 100 yap");
        yuzde.onclick = () => ttYakinlastir(1 / TT.acik.gorunum.z);
        alt.append(dg("eksi", "tt-uzak", "Uzaklaştır (Ctrl + teker)", () => ttYakinlastir(1 / 1.2), "Uzaklaştır"), yuzde, dg("arti", "tt-yakinlas", "Yakınlaştır (Ctrl + teker)", () => ttYakinlastir(1.2), "Yakınlaştır"),
            dg("sigdir", "tt-sigdir", "Bütün çizimi görünen alana sığdır (Shift+1)", () => ttSigdir(), "Sığdır"), elYap("span", "tt-ada-ayrac"),
            dg("geri", "tt-geri-al", "Geri al (Ctrl+Z)", () => ttGeri(-1), "Geri al"), dg("ileri", "tt-yinele", "Yinele (Ctrl+Y)", () => ttGeri(1), "Yinele"), elYap("span", "tt-ada-ayrac"),
            dg("toparla", "tt-toparla", "Toparla: yakın boydaki şekilleri aynı boya, alt alta ya da yan yana duranları aynı hizaya, yakın aralıkları eşit aralığa getirir (seçim varsa yalnız seçililer). Geri alınabilir", ttToparla, "Toparla"));
        /* sağ alt: kısayol listesi */
        const yardim = dg("yardim", "tt-yardim", "Kısayollar (?)", () => ttMenuAc("kisayol"), "Kısayollar");
        yardim.setAttribute("aria-haspopup", "dialog");
        ada("tt-ada-yardim").appendChild(yardim);
        /* sağ üst (araç çubuğunun altında): tahtada bul (Ctrl+F ile açılır) */
        ada("tt-ada-harita").hidden = true;                    /* sağ alt (kısayol düğmesinin üstünde): küçük harita */
        const bulAda = ada("tt-ada-bul", "search", "Tahtada bul");
        bulAda.hidden = true;
        setTimeout(ttBulCiz, 0);                               /* (sayfa yeniden kurulduysa arama çubuğu açık haliyle geri gelir) */
        alan.appendChild(kat);
        alan.addEventListener("pointerdown", ttBas);
        alan.addEventListener("pointermove", ttOyna);
        alan.addEventListener("pointerup", ttBirakFare);
        alan.addEventListener("pointercancel", () => { if (TT.is && TT.is.ani && TT.acik) TT.acik.ogeler = JSON.parse(TT.is.ani); TT.is = null; TT.kilavuz = []; ttCiz(); });
        /* resim dosyası tahtaya sürüklenip bırakılabilir (bırakıldığı yere eklenir) */
        alan.addEventListener("dragover", e => { if (e.dataTransfer && Array.from(e.dataTransfer.types || []).indexOf("Files") !== -1) { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; } });
        alan.addEventListener("drop", e => { const f = Array.from((e.dataTransfer && e.dataTransfer.files) || []).find(x => TT_RESIM_TUR.test(x.type || "")); if (!f || !TT.acik) return; e.preventDefault(); const p = ttYer(e); ttResimEkle(f, { x: p.x, y: p.y }); });
        /* sağ tık: farenin altındaki öğe seçilir, bağlam menüsü açılır */
        alan.addEventListener("contextmenu", e => {
            if (!TT.acik) return;
            e.preventDefault();
            if (TT.is || TT.surum || TT.sunum || (e.target.closest && e.target.closest(".tt-ada"))) return;
            ttYaziKapat(true);
            const p = ttYer(e), hedef = e.target.closest ? e.target.closest("[data-id]") : null, o = hedef && !hedef.classList.contains("tt-soluk") ? ttOge(hedef.getAttribute("data-id")) : null;
            /* (seçimin bir tutamağına sağ tıklanırsa seçim durur; köşe tutamağıysa menüde «Köşeyi Kaldır» çıkar) */
            const tutAd = e.target.getAttribute ? e.target.getAttribute("data-tut") || "" : "";
            if (o && TT.secili.indexOf(o.id) === -1) TT.secili = o.kilit ? [o.id] : ttGrupUyeleri(o);
            else if (!o && !tutAd) TT.secili = [];
            TT.arac = "sec";
            TT.menu = { tur: "baglam", x: p.sx, y: p.sy, dx: p.x, dy: p.y, kose: /^ara\d+$/.test(tutAd) ? +tutAd.slice(3) : -1 };
            ttCiz(); ttMenuCiz();
        });
        alan.addEventListener("wheel", e => { if (!TT.acik || (e.target.closest && e.target.closest(".tt-ada"))) return; e.preventDefault();
            if (e.ctrlKey || e.metaKey) { const p = ttYer(e); ttYakinlastir(e.deltaY < 0 ? 1.1 : 1 / 1.1, p.sx, p.sy); }
            else { TT.acik.gorunum.x -= e.shiftKey && !e.deltaX ? e.deltaY : e.deltaX; TT.acik.gorunum.y -= e.shiftKey && !e.deltaX ? 0 : e.deltaY; ttYaziYerlestir(); ttDegisti(true); ttCizIste(); } }, { passive: false });
        const surumPanel = elYap("div", "nt-surum-panel tt-surum-panel");
        surumPanel.hidden = true;
        const yol = elYap("div", "nt-ust-bilgi tt-yol");
        yol.setAttribute("role", "group"); yol.setAttribute("aria-label", "Tahtanın klasörü ve işaretleri");
        sag.append(bas, yol, surumPanel, alan, elYap("div", "nt-dm tt-dm"));
    }
    sag.appendChild(hata);
    govde.append(sol, sag);
    kok.appendChild(govde);
    ttHataYaz();
    ttListeCiz();
    ttYolCiz();
    ttDurumYaz();
    ttSurumDugmeYaz();
    ttSurumCiz();
    ttDmCiz();
    ttCiz();
    ttMenuCiz();
}
/* ==================== ANA SAYFA: «NOTLAR» ve «TASARIM TAHTASI» KILAVUZU ====================
   Kartın «Ayrıntı»sı açılınca çizilir (asKilavuzCiz). Önce SAYFANIN HARİTASI (numaralı bölgeler; bölgeye basınca o bölümün
   tablosuna gidilir), sonra her bölge için «Görünüm | Adı | Basınca Ne Olur» tablosu. «Görünüm» sütunundaki düğmeler
   sayfadaki GERÇEK düğmelerin aynısıdır (aynı sınıf ve simgeler; burada basılmaz), şerit ve tahta araçları tanımlarından
   üretilir: sayfa değişince kılavuzdaki görünüm de değişir. Metinler elle yazılmıştır; yeni düğme eklenince buraya da eklenir. */
const AS_KL = (() => {
    const D = (y, ana) => ["dugme", y, ana], C = (y, s) => ["cip", y, s], T = (...t) => ["tus"].concat(t), S = k => ["serit", k], I = k => ["tt", k], Y = y => ["yazi", y], P = (k, y) => ["panel", k, y], TK = k => ["tk", k];
    const notlar = {
        harita: [["sol", "1", "Sol Panel", "Notlar, klasörler, arama"], ["bas", "2", "Not Başlığı", "Liste, ad, kaydet, yorumlar, sürümler, dışa aktar, sil"], ["yer", "3", "Yer, Etiketler, İşaretler", "Klasör, üst sayfa, etiket, Sabit, Yalnız Ben, Şablon"],
            ["serit", "4", "Araç Çubuğu", "Stil, yazı tipi, biçim, liste, hizalama, Ekle, Bul"], ["yazi", "5", "Yazı Alanı", "Notun kendisi; seçim çubuğu, satır tutamacı, «/» menüsü"], ["alt", "6", "Alt Satır ve Dil Modeli", "Sayaç, Mod, geri al, yakınlaştırma, öneriler"]],
        bolumler: [
            { no: "1", ad: "Sol Panel", satirlar: [
                [[D("Yeni Not", 1)], "Yeni Not", "Boş bir not açar ve imleci notun adına koyar; adı yazıp Enter'a basınca yazı alanına geçilir. Not, açık klasör seçimi yoksa «Klasörsüz»e düşer."],
                [[D("Şablon")], "Şablon", "Şablonları çip olarak açar: hazır şablonlar (Toplantı Notu, Model Karar Kaydı, Veri İnceleme Notu, Yapılacaklar), sizin «Şablon» yaptığınız notlar ve ortak alandaki şablonlar. Çipe basınca o şablonun KOPYASIYLA yeni not açılır; şablonun kendisi değişmez."],
                [[D("Klasör")], "Klasör", "Listenin başında ad kutusu açar. Adı yazıp Enter'a (ya da «Ekle»ye) basınca klasör oluşur; Esc vazgeçer. Aynı adda ikinci klasör açılmaz."],
                [[Y("Notlarda ara")], "Arama kutusu", "Yazdıkça liste önce ad, ön izleme ve etikete göre süzülür; kısa bir bekleyişten sonra notların METNİNİN TAMAMINDA aranır ve eşleşen yer işaretli gösterilir. Birden çok sözcük yazarsanız hepsi geçen notlar kalır. Arama sürerken klasör ağacı yerine düz liste görünür."],
                [[C("Notlarım", 1), C("Ortak Notlar")], "Notlarım / Ortak Notlar", "«Notlarım» kendi notlarınızı klasörleriyle gösterir. «Ortak Notlar» başkalarının notlarını sahibine göre gruplu listeler; bu notlar salt okunurdur (bkz. «Ortak Notlar» bölümü)."],
                [[C("plan · 3")], "Etiket çipi", "Yalnız o etiketi taşıyan notları gösterir; birden çok etiket seçerseniz hepsini taşıyanlar kalır. Aynı çipe yeniden basınca süzgeç kalkar."],
                [[Y("▾ KLASÖR ADI 3")], "Klasör başlığı", "Basınca klasör kapanır / açılır (tarayıcıda hatırlanır). Sayı, klasördeki not sayısıdır. Bir notu sürükleyip başlığın üstüne bırakırsanız not o klasöre taşınır; «Klasörsüz» başlığına bırakırsanız klasörden çıkar."],
                [[D("Düzenle")], "Düzenle (klasör başlığında)", "Fareyle klasörün üstüne gelince görünür. Basınca üç seçenek açılır: «Bu Klasöre Not» (o klasörde yeni not), «Yeniden Adlandır» (ad kutusu açılır) ve «Sil» (iki adımlıdır; klasör silinir, içindeki notlar SİLİNMEZ, «Klasörsüz»e düşer)."],
                [[Y("Not adı · tarih")], "Not satırı", "Basınca not sağda açılır (açık nottaki bekleyen değişiklik önce kaydedilir). Alt sayfalar üst notunun altında girintili durur. Altındaki küçük işaretler: «Sabit», «Yalnız Ben», «Şablon» ve etiketler."],
                [[D("Yapılacaklar · 2")], "Yapılacaklar", "Bütün notlarınızdaki İŞARETLENMEMİŞ yapılacakları tek listede gösterir. Bir işe basınca o not açılır ve iş görünür yere getirilir. «Notlara Dön» listeye döner."],
                [[D("Silinenler · 1")], "Silinenler", "Silinen notları gösterir (30 gün saklanır). «Geri Getir» notu geri getirir; «Kalıcı Sil» iki adımlıdır ve geri alınamaz."],
                [[C("Not adı")], "Son değişen notlar", "Not seçili değilken sağda son değişen beş not çip olarak çıkar; basınca o not açılır."] ] },
            { no: "2", ad: "Not Başlığı", satirlar: [
                [[I("liste")], "Not listesi", "Soldaki not listesini gizler; yazı bütün genişliği alır. Yeniden basınca liste geri gelir (tercih bu tarayıcıda saklanır)."],
                [[Y("Notun Adı")], "Notun adı", "Üstteki büyük yazıdır; tıklayıp değiştirirsiniz. Ad değişince listedeki satır ve o nota giden sayfa çipleri de yeni adı gösterir."],
                [[C("Kaydedildi · 14:33", 1)], "Kayıt durumu", "Yeşil «Kaydedildi» son kaydın saatini gösterir. Yazarken «Kaydediliyor» olur; kayıt başarısızsa kırmızı «Kaydedilemedi» ve yanında «Yeniden Dene» çıkar."],
                [[D("Kaydet"), T("Ctrl", "S")], "Kaydet", "Notu beklemeden kaydeder. Yazdıklarınız ayrıca kısa aralıklarla kendiliğinden kaydedilir; bu düğme yalnız emin olmak içindir."],
                [[D("Yorumlar · 2")], "Yorumlar", "Yorumları yazının SAĞINDA açar; sayı düğmede yazar. Her yorum bir ZİNCİRDİR: «Yanıtla» ile altına yazılır, iş bitince «Çözüldü» zinciri kapatır («Çözülenler» çipi kapananları gösterir, «Yeniden Aç» geri açar). Alttaki kutuya nota dair genel yorumunuzu yazıp «Gönder»e (Ctrl+Enter) basın; belli bir yazıya yorum için yazıyı seçip «Yorum Yaz» deyin. Ortak notlarınıza başkaları da yorum yazabilir (not salt okunur kalır, içeriği değişmez). Yorumu yazan ya da notun sahibi siler (iki adımlı). Bakmadığınız yeni yorum varsa düğmenin altı işaretlidir; listedeki satırda «n yorum · yeni» yazar."],
                [[D("İçindekiler")], "İçindekiler", "Nottaki başlıkları (Başlık 1 – 3) düzeyine göre girintili listeler. Bir başlığa basınca yazı o başlığa kayar."],
                [[D("Sürümler · 3")], "Sürümler", "Notun sunucuda saklanan önceki hallerini (en çok 10) listeler. Bir sürüme basınca o hal salt okunur gösterilir; «Bu Sürüme Dön» notu o hale getirir (o anki hal de sürüm olarak saklanır)."],
                [[D("Dışa Aktar")], "Dışa Aktar", "Üç seçenek açar: «Word (.doc)» notu Word belgesi olarak indirir; «PDF (yazdır)» tarayıcının yazdırma penceresini açar, oradan «PDF olarak kaydet» seçilir; «Markdown (.md)» notu düz yazı dosyası olarak indirir (başlık, liste, tablo, kod bloğu ve bağlantılar korunur; görseller dosyaya girmez). Word modundaki sayfa yönü, kenar boşluğu, üst / alt bilgi ve sayfa numarası Word / PDF çıktısına yansır."],
                [[D("Sil")], "Sil", "İki adımlıdır: «Bu not silinsin mi?» sorusuna «Evet, Sil» denince not Silinenler'e taşınır ve üstte «Geri Getir» şeridi çıkar."] ] },
            { no: "3", ad: "Yer, Etiketler ve İşaretler", satirlar: [
                [[D("Klasörsüz")], "Klasör adı", "Notun klasörünü gösterir. Basınca klasörler çip olarak açılır; bir çipe basınca not HEMEN o klasöre taşınır («Klasörsüz» çipi klasörden çıkarır)."],
                [[D("Üst Not"), D("Ayır")], "Üst sayfa ve Ayır", "Not bir alt sayfaysa üst notunun adı yazar; basınca üst not açılır. «Ayır» notu üst sayfasından ayırır (not silinmez, listede kendi başına durur)."],
                [[Y("Etiket ekle")], "Etiket ekle", "Etiketi yazıp Enter'a basın (en çok 8 etiket). Daha önce kullandığınız etiketler öneri olarak çıkar. Etiketin yanındaki × o etiketi kaldırır; boş kutuda Backspace son etiketi kaldırır."],
                [[C("Sabit")], "Sabit", "Notu listenin başında tutar. Yeniden basınca sabitleme kalkar."],
                [[C("Yalnız Ben")], "Yalnız Ben", "Ortak alan özelliğinden ÖNCE yazdığınız eski notlar «Yalnız Ben» olarak gelir; paylaşmak için çipi kaldırırsınız. Basılı değilken notu ortak alanda herkes OKUYABİLİR. Basınca not ortak alandan çıkar; yalnız siz görürsünüz. Yeniden basınca yine ortak olur."],
                [[C("Şablon")], "Şablon", "Notu şablon yapar: herkesin «Şablon» menüsünde çıkar, seçen kendi kopyasını alır. Yeniden basınca şablonluktan çıkar."],
                [[D("Alt sayfa adı")], "Alt sayfalar / Bu nota bağlananlar", "Notun alt sayfaları ve bu nota sayfa çipi koymuş öteki notlar burada listelenir; basınca o not açılır."],
                [[D("Adıma Git"), D("Bağı Kaldır")], "Adım bağı", "Not iş akışındaki bir adımın «Not» düğmesinden açıldıysa çalışmanın ve adımın adı burada yazar. «Adıma Git» akışta o adımı açar; «Bağı Kaldır» notu adımdan ayırır (not silinmez)."] ] },
            { no: "4", ad: "Araç Çubuğu", satirlar: [
                [[P("stil")], "Stil", "İmlecin olduğu satırın stilini yazar (Normal, Başlık 1, Başlık 2, Başlık 3). Basınca stiller aşağı açılır; yazının üstüne açılır, yazı alanı yer değiştirmez."],
                [[S("metin"), S("b1"), S("b2"), S("b3")], "Stiller («Stil» penceresi)", "İmlecin olduğu satırı düz metne ya da Başlık 1 / 2 / 3'e çevirir; seçince pencere kapanır. Başlıklar «İçindekiler»de listelenir."],
                [[C("Stilleri Düzenle")], "Stilleri Düzenle («Stil» penceresi)", "«Normal» ve «Başlık 1 – 3» stillerinin yazı tipini, boyunu, kalın / italik halini ve rengini değiştirir. Ayar o stildeki BÜTÜN satırlara hemen uygulanır ve notla saklanır (her notun kendi stilleri vardır). «Normal» notun temel yazısıdır: paragraf, liste, tablo ve kendi ayarı olmayan başlıklar onu izler. Seçili yazıya elle verdiğiniz yazı tipi, boy ve renk stilin üstünde kalır. «Varsayılana Dön» stilin ayarını kaldırır. Word ve PDF çıktısına yansır."],
                [[Y("Yazı tipi"), Y("Boy")], "Yazı tipi ve boyu", "Seçili yazının yazı tipini (Arial, Calibri, Verdana, Tahoma, Times New Roman, Georgia, Courier New, Consolas) ve boyunu (10 – 48) değiştirir. Önce yazıyı seçin. Notun TAMAMININ yazı tipi ve boyu için «Stil» > «Stilleri Düzenle»den «Normal»i değiştirin."],
                [[S("kalin"), S("italik"), S("alti"), S("ustu")], "Kalın, İtalik, Altı çizili, Üstü çizili", "Seçili yazıya uygular; yeniden basınca kaldırır (Ctrl+B, Ctrl+I, Ctrl+U)."],
                [[S("ust"), S("alt")], "Üst simge / Alt simge", "Seçili yazıyı satırın üstüne (m²) ya da altına (H₂O) alır."],
                [[S("renk"), S("vurgu")], "Yazı rengi / Vurgu rengi", "Renk çiplerini açar; bir renge basınca seçili yazıya uygulanır. «Varsayılan» / «Yok» rengi kaldırır."],
                [[S("temizle")], "Biçimi temizle", "Seçili yazıdaki kalın, renk, yazı tipi gibi bütün biçimleri kaldırır; yazı kalır."],
                [[S("madde"), S("numara"), S("yap")], "Madde / Numaralı / Yapılacak listesi", "İmlecin olduğu satırı listeye çevirir; yeniden basınca düz paragrafa döner. Yapılacak listesinde kutuya basınca iş işaretlenir (üstü çizilir)."],
                [[S("girintiaz"), S("girintiart")], "Girintiyi azalt / artır", "Paragrafı sola / sağa kaydırır; listede maddeyi bir üst / alt düzeye alır."],
                [[Y("Aralık")], "Satır aralığı", "İmlecin olduğu paragrafın satır aralığını 1,0 – 2,0 arasında ayarlar."],
                [[S("sol"), S("orta"), S("sag"), S("iki")], "Hizalama", "Paragrafı sola, ortaya, sağa hizalar ya da iki yana yaslar."],
                [[S("alinti"), S("kod")], "Alıntı / Kod", "Paragrafı alıntıya çevirir. «Kod» seçili yazıyı kod bloğuna alır: dil seçilir (SQL, Python, R, JSON, Kabuk), satır numarası gösterilir, «Kopyala» ile panoya alınır."],
                [[P("ekle")], "Ekle", "Nota eklenebilecek her şeyi tek pencerede açar (aşağıdaki «Ekle» bölümü). Birini seçince pencere kapanır; Esc, dışarı tıklamak ya da düğmeye yeniden basmak da kapatır."],
                [[S("bul")], "Bul / Değiştir", "Arama çubuğunu açar (Ctrl+F): eşleşmeler yazıda işaretlenir, Enter ile gezilir; «Değiştir» sıradakini, «Tümünü Değiştir» hepsini değiştirir."] ] },
            { no: "4", ad: "Araç Çubuğu · «Ekle» Penceresi", satirlar: [
                [[S("tablo")], "Tablo", "Tablo penceresini açar: kareli ızgarada fareyi SÜRÜKLEYEREK ya da tıklayarak satır × sütun seçilir (klavyede ok tuşları, Enter). Seçilen boyut ızgaranın altında yazar; bırakınca tablo imlecin olduğu yere eklenir, ilk satırı başlıktır. İmleç bir tablodaysa yeni tablo onun altına konur."],
                [[C("Kendiliğinden", 1), C("Virgül"), D("Tabloya Çevir", 1)], "Seçili Yazıdan Tablo («Tablo» penceresi)", "Notta SEÇİLİ satırları tabloya çevirir: her satır bir tablo satırı olur, hücreler ayraçla bölünür (Kendiliğinden, Sekme, Noktalı Virgül, Virgül, Dikey Çizgi). «İlk Satır Başlık» çipi ilk satırı başlık yapar. Olacak tablonun boyutu düğmenin yanında yazar; yazı seçili değilse düğme kapalıdır."],
                [[Y("Satır Ekle"), Y("A → Z")], "Tablo araçları", "İmleç tablodayken yazı alanının ÜST kenarında yüzer (yer kaplamaz: çıkınca yazı aşağı kaymaz; imleç tam oradaysa alt kenara iner): satır / sütun ekle ve sil, «Sağla Birleştir», «Altla Birleştir», «Ayır», «A → Z», «Z → A» (imlecin sütununa göre sıralar), «Toplam Satırı», «Tabloyu Sil». Excel'den kopyalanan hücreler yapıştırılınca tablo olur."],
                [[S("gorsel")], "Görsel", "Dosyadan görsel seçtirir (PNG, JPEG, GIF, WebP). Görseli panodan yapıştırabilir ya da yazıya sürükleyebilirsiniz. Görsele tıklayınca boyut (%25 – %100) ve hizalama araçları çıkar."],
                [[S("tahta")], "Tasarım Tahtası", "Tahtalarınızı çip olarak listeler; seçtiğiniz tahtanın GÜNCEL çizimi nota resim olarak girer (tahta değişince resim de değişir). Resme tıklayınca «Tahtayı Aç» ve «Nottan Çıkar» çıkar."],
                [[S("formul"), T("$")], "Formül (LaTeX)", "Yazının içinde iki «$» arasına LaTeX yazıp ikinci «$» işaretine basınca yazı KENDİLİĞİNDEN formüle döner (ör. $\\frac{a}{b}$, $x_i^2$, $\\sqrt{n}$, $\\sum_{i=1}^{n} x_i$, Yunan harfleri). «Ekle» > «Formül» ve «/formül» boş kutuyla açar. Formüle tıklayınca kaynağı düzenlenir; altında ön izleme görünür, «Uygula» kaydeder, «Sil» formülü kaldırır. Tanınmayan komutta formül çizilmez, nedeni kutuda yazar ve yazdığınız kaybolmaz. Matris ve çok satırlı denklem yoktur. Word çıktısında formülün kaynak yazısı, PDF'te formülün kendisi, Markdown'da «$kaynak$» çıkar."],
                [[S("bag"), T("Ctrl", "K")], "Bağlantı", "Seçili yazıya web adresi, başka bir not ya da tahta bağlar. Bağlantı yazıda Ctrl + tıklamayla açılır."],
                [[S("calisma")], "Çalışma Özeti", "Açık çalışmanın adımlarını ve her adımda yapılanları başlık + tablo olarak nota koyar. Bilgiler çalışmanın kaydından okunur (dil modeli kullanılmaz); sonradan kendiliğinden güncellenmez."],
                [[S("yapiskan")], "Yapışkan Not", "Yazının içine renkli bir not kutusu koyar. İmleç notun içindeyken rengi (sarı, yeşil, mavi, pembe, turuncu) ve yeri (Satırda, Sağda, Solda, Geniş) seçilir; «Nottan Çık» altında paragraf açar."],
                [[S("ayrac")], "Ayraç Çizgisi", "İmlecin altına yatay bir ayraç çizgisi koyar."],
                [[S("altsayfa")], "Alt Sayfa", "Bu notun ALTINDA yeni bir not açar (aynı klasörde), imlecin olduğu yere o nota giden sayfa çipini koyar, bu notu kaydeder ve yeni notu açar. Notlarınızı böylece birbirine bağlı sayfalar halinde kurarsınız."],
                [[S("sayfabag")], "Sayfa Bağlantısı", "Notlarınızı çip olarak listeler (adıyla süzülür). Seçtiğiniz nota giden SAYFA ÇİPİ imlecin olduğu yere konur; çipe tek tıklayınca o not açılır."],
                [[S("sayfasonu"), T("Ctrl", "Enter")], "Sayfa Sonu", "İmlecin olduğu paragraftan sonra yeni sayfa başlatır. Word modunda sonraki yazı yeni kâğıtta başlar; Word ve PDF çıktısında da sayfa kesilir."] ] },
            { no: "5", ad: "Yazı Alanı", satirlar: [
                [[Y("boş yere tıklama")], "İstediğiniz yere yazma", "Kod bloğunun, tablonun, görselin ya da alıntının ÜSTÜNDEKİ / ALTINDAKİ / ARASINDAKİ boşluğa tıklayınca orada boş satır açılır ve imleç oraya gelir; notun altındaki boşluğa tıklayınca sona satır açılır. Notun başındaki kod bloğunda / tabloda «yukarı», sonundakinde «aşağı» ok tuşu da dışarıda satır açar."],
                [[Y("K"), Y("İ"), D("Yorum Yaz"), D("Dil Modeli")], "Seçim çubuğu", "Yazı seçince seçimin ÜSTÜNDE çıkar: kalın, italik, altı çizili, üstü çizili, vurgu, bağlantı. «Yorum Yaz» yorumu O YAZIYA bağlar. «Dil Modeli» isteği (Özetle, Yazımı Düzelt, Çevir ...) YALNIZ seçili bölüm için gönderir; öneri alttaki Dil Modeli satırında görünür. Ortak (salt okunur) notta çubukta yalnız «Yorum Yaz» vardır."],
                [[Y("işaretli yazı")], "Yoruma bağlı yazı", "Yorum yazılan yazı sarı işaretli görünür (notun içeriği değişmez). Üstüne gelince yorum balonda okunur; tıklayınca yorum sağdaki panelde açılır. Zincir «Çözüldü» yapılınca işaret kalkar."],
                [[Y("⋮⋮")], "Satır tutamacı", "Fare bir satırın (paragraf, başlık, liste, kod bloğu, alıntı) üstündeyken SOLUNDA, tabloda sol üst köşenin dışında çıkar. SÜRÜKLEYİNCE satır başka yere taşınır; bırakılacak yer kırmızı çizgiyle gösterilir. TIKLAYINCA menü açılır: «Yukarı Taşı», «Aşağı Taşı», «Çoğalt», «Üstüne Satır Aç», «Altına Satır Aç», «Sil». Liste bütün olarak taşınır."],
                [[T("Alt", "Shift", "↑ / ↓")], "Satırı klavyeyle taşıma", "İmlecin olduğu satırı / bloğu bir yukarı ya da bir aşağı taşır; imleç yerinde kalır."],
                [[Y("Çalışma 7 Günlüğü")], "Adım günlüğü (kendiliğinden)", "Model Platformu'nda bir adımı onayladığınızda o adım, çalışmanın «Günlük» notunun SONUNA kendiliğinden eklenir: adımın kodu ve adı, onay anı ve o adımda yapılanlar (çalışmanın kaydından; dil modeli yazmaz). Günlük ilk onayda açılır ve «Yalnız Ben» başlar; paylaşmak için çipi kaldırın. Araya ve altına kendi notunuzu yazabilirsiniz, yazdıklarınız korunur. Bir adıma geri dönüp yeniden onaylarsanız yeni bir girdi eklenir (eskisi silinmez). Günlüğü silerseniz sıradaki onayda yeniden açılır."],
                [[T("Alt", "Shift", "D")], "Tarih ekleme", "İmlecin olduğu yere bugünün tarihini (gün.ay.yıl) yazar; Alt+Shift+T tarihle birlikte saati de yazar. «/» menüsünde «Bugünün tarihi» ve «Tarih ve saat» olarak da vardır."],
                [[Y("▾ Başlık")], "Bölümü daraltma", "Fare bir başlığın üstündeyken solunda küçük üçgen çıkar: tıklayınca başlığın ALTI (aynı ya da daha üst düzeydeki bir sonraki başlığa kadar) gizlenir, başlığın sonunda «⋯» görünür; yeniden tıklayınca açılır. Satır tutamacının menüsünde «Bölümü Daralt» / «Bölümü Aç» olarak da vardır. Yalnız GÖRÜNÜMDÜR: notun içeriği değişmez, Word / PDF / Markdown çıktısına bölümün tamamı girer; hangi başlıkların kapalı olduğu bu tarayıcıda hatırlanır. Daraltılmış başlık taşınınca, çoğaltılınca ya da silinince bölümü de onunla gider."],
                [[T("/")], "Hızlı ekleme menüsü", "Boş satırın başında «/» yazınca blok türleri listelenir: Başlık 1 – 3, madde / numaralı / yapılacak listesi, tablo, kod bloğu, alıntı, ayraç çizgisi, görsel, Tasarım Tahtası, çalışma özeti, yapışkan not, sayfa sonu. Yazmaya devam ederek süzün, ok tuşlarıyla seçin, Enter ile ekleyin, Esc ile kapatın."],
                [[TK("alt"), TK("sag")], "Tablonun «+» çubukları", "Fare tablonun üstündeyken (ya da imleç tablodayken) tablonun ALTINDA ve SAĞINDA çıkar. Tıklayınca sona bir satır / sütun ekler. SÜRÜKLEYİNCE birden çok ekler; geri sürükleyince yalnız sondaki BOŞ satır / sütunlar kalkar (dolu olan silinmez). Sürüklerken tablonun boyutu yazar."],
                [[TK("kose")], "Tablonun köşe tutamağı", "Çapraz sürükleyince satır ve sütun BİRLİKTE eklenir ya da boş olanlar kalkar; tıklayınca birer tane ekler."],
                [[TK("satir")], "Satır / sütun tutamağı", "Farenin olduğu satırın solunda ve sütunun üstünde çıkar; basınca menü açılır: «Üste Satır Ekle», «Alta Satır Ekle», «Satırı Sil» ya da «Sola Sütun Ekle», «Sağa Sütun Ekle», «Sütunu Sil»."],
                [[Y("Sayfa adı")], "Sayfa çipi", "Yazının içindeki çerçeveli not adıdır. TEK tıklayınca o not açılır. Yazısı hedef notun güncel adıdır; hedef silinmişse üstü çizili görünür."],
                [[T("Ctrl", "tıklama")], "Bağlantıyı açma", "Web bağlantısı yeni sekmede, not / tahta bağlantısı uygulamanın içinde açılır."],
                [[T("Ctrl", "tekerlek")], "Yakınlaştırma", "Fare yazının üstündeyken Ctrl + tekerlek yakınlaştırır / uzaklaştırır."],
                [[Y("çift tıklama")], "Kâğıdın kenar boşluğu (Word modu)", "Üst kenar boşluğuna çift tıklayınca «Üst Bilgi», alt kenar boşluğuna çift tıklayınca «Alt Bilgi» kutusuna geçilir."] ] },
            { no: "6", ad: "Alt Satır", satirlar: [
                [[Y("Sayfa 1 / 3")], "Sayfa", "Word modunda görünen kâğıdın numarasını ve toplam kâğıt sayısını gösterir."],
                [[Y("58 kelime · 452 / 200.000 karakter")], "Sayaç", "Notun kelime sayısı, kullandığı karakter ve sınır (bir not en çok 200.000 karakter alır). Sınıra yaklaşınca sayaç koyulaşır; sınıra gelince yazılamaz, silmek serbesttir."],
                [[P("duzen")], "Mod", "Notun modunu yazar (Not / Word). Basınca düzen penceresi YUKARI açılır (aşağıdaki «Mod» bölümü); Esc ya da dışarı tıklamak kapatır."],
                [[S("geri"), S("ileri")], "Geri Al / Yinele", "Son değişikliği geri alır / geri alınanı yeniden yapar (Ctrl+Z, Ctrl+Y); adım adım çalışır."],
                [[S("zoomaz"), Y("──●──"), S("zoomart"), Y("%100")], "Yakınlaştırma", "Eksi / artı yazıyı %10'luk adımlarla küçültür / büyütür (%50 – %200), çubuk sürüklenir, yüzdeye basınca %100 olur. Yakınlaştırma nota yazılmaz; bu tarayıcıda hatırlanır."],
                [[S("zoomsig")], "Sayfa Genişliği (Word modu)", "Kâğıdı yazı alanının genişliğine sığdırır."] ] },
            { no: "6", ad: "Alt Satır · «Mod» Penceresi", satirlar: [
                [[C("Not", 1), C("Word")], "Mod", "«Not» kesintisiz, serbest yazı alanıdır. «Word» notu A4 kâğıt sayfaları olarak gösterir: yazı tipi ve boyu belgedeki gibidir, bir kâğıda sığmayan paragraf sonraki kâğıda geçer."],
                [[C("Tam", 1), C("Orta"), C("Dar")], "Genişlik (Not modu)", "Yazının alandaki genişliğini seçer: tam, ortada orta genişlikte ya da ortada dar sütun."],
                [[C("Dikey", 1), C("Yatay")], "Yönlendirme (Word modu)", "Kâğıdı dik (uzun kenarı yukarı aşağı) ya da yatay (yan) çevirir; geniş tablolar için yatay kullanılır. Çıktıya da yansır."],
                [[C("Dar"), C("Normal", 1), C("Geniş")], "Kenar Boşlukları (Word modu)", "Kâğıdın kenar boşluğunu 1,27 cm, 2,5 cm ya da 3,5 cm yapar."],
                [[Y("Üst Bilgi"), Y("Alt Bilgi")], "Üst Bilgi / Alt Bilgi (Word modu)", "Yazdığınız metin HER kâğıdın üst / alt kenar boşluğunda görünür ve Word / PDF çıktısına da girer. Kâğıdın üst ya da alt kenar boşluğuna çift tıklamak da bu kutuya götürür."],
                [[C("Sayfa Numarası")], "Sayfa Numarası (Word modu)", "Her kâğıdın altına sayfa numarasını koyar; çıktıya da yansır."],
                [[C("Beyaz", 1), C("Krem"), C("Sarı"), C("Mavi")], "Kâğıt Rengi", "Yazı alanının (Word modunda kâğıtların) rengini seçer: beyaz, krem, sarı, mavi, yeşil, pembe, gri. Notla saklanır, ortak notta da görünür; notun içeriği ve Word / PDF çıktısı değişmez."],
                [[Y("Filigran")], "Filigran (Word modu)", "Yazdığınız kısa yazı (ör. TASLAK, GİZLİ) her kâğıdın ortasına soluk ve eğik yazılır. Ekranda görünür; Word / PDF çıktısına yazılmaz."] ] },
            { no: "6", ad: "Alt Satır · Dil Modeli", satirlar: [
                [[D("Özetle"), D("Toparla")], "Özetle / Toparla", "Dil modeli notu (bir bölüm seçtiyseniz yalnız o bölümü) özetler ya da daha düzgün yazar. Sonuç ÖNERİDİR: altta gösterilir, nota siz eklersiniz («Notun Yerine Koy» / «Seçili Bölümün Yerine Koy» / «Vazgeç»)."],
                [[D("Yazımı Düzelt")], "Yazımı Düzelt", "Yalnız yazım, noktalama ve dil bilgisi hatalarını düzeltir. BİÇİM KORUNUR: başlık, madde, tablo, kalın, renk yerinde kalır; öneri nota gireceği gibi gösterilir."],
                [[D("Maddelere Ayır")], "Maddelere Ayır", "Yazıyı maddelere böler; yine öneri olarak gelir."],
                [[D("Eylem Maddeleri")], "Eylem Maddeleri", "Nottaki yapılacakları çıkarır (iş, sorumlu, tarih). Öneriyi kod denetler: notta geçmeyen sayı ya da kişi varsa uyarı yazar."],
                [[D("Çevir")], "Çevir", "Türkçe yazıyı İngilizceye, İngilizce yazıyı Türkçeye çevirir (dili yazıdan anlar). BİÇİM KORUNUR: her başlık, paragraf, madde ve tablo hücresi kendi yerinde çevrilir; kod blokları çevrilmez. Bir bölüm seçtiyseniz yalnız o bölüm çevrilir."],
                [[Y("Kendi isteğinizi yazın"), D("İste")], "Kendi isteğiniz", "İsteğinizi yazıp «İste»ye basın (ör. «daha resmi yaz»). «İptal» süren isteği durdurur."],
                [[Y("Notlarınıza sorun"), D("Notlarıma Sor")], "Notlarıma Sor (sayfanın sağ üstü)", "Sorunuz bütün notlarınızda aranır; cevap bulunan bölümlere dayanılarak yazılır ve altında hangi notlardan alındığı gösterilir. Kaynağa basınca o not açılır. Cevap hiçbir nota yazılmaz."] ] },
            { no: "", ad: "Ortak Notlar", satirlar: [
                [[C("Ortak Notlar", 1)], "Ortak Notlar", "Başkalarının «Yalnız Ben» yapmadığı notlarını sahibinin adı altında listeler."],
                [[C("Ortak Notlar · 3 yeni"), C("Yeni")], "Yenilikler", "Ortak alana son bakışınızdan beri eklenen ya da değişen notların sayısı sekmede yazar; listede o notlar «Yeni» diye işaretlidir. Sekmeye girince bakılmış sayılır (bu tarayıcıda saklanır); ilk kullanımda hiçbir not yeni sayılmaz."],
                [[D("Yorumlar · 1")], "Yorumlar (ortak notta)", "Başkasının notuna yorum yazarsınız: soru, öneri, onay. Not salt okunur kalır; yorumu notun sahibi ve ortak alandaki herkes görür. Kendi yorumunuzu silebilirsiniz."],
                [[C("Sahibi: ad.soyad"), C("Salt okunur")], "Açılan ortak not", "Not salt okunur açılır: yazılamaz, araç çubuğu ve «Kaydet» yoktur. Görseller, sayfa çipleri ve yakınlaştırma çalışır."],
                [[D("Kopyasını Al", 1)], "Kopyasını Al", "Notun içeriğini, sayfa düzenini, etiketlerini ve görsellerini KENDİ notlarınıza kopyalar ve kopyayı düzenlenebilir açar. Sahibinin notu değişmez."],
                [[D("Kapat")], "Kapat", "Ortak notu kapatır; kendi notunuza dönersiniz."] ] }
        ] };
    const tasarim = {
        harita: [["sol", "1", "Sol Panel", "Tahtalar, klasörler, küçük resimler"], ["bas", "2", "Tahta Başlığı", "Ad, kaydet, sürümler, sil"], ["yer", "3", "Klasör ve İşaretler", "Klasör, Yalnız Ben, Şablon"], ["menu", "4", "Menü", "Dosya, resim, sunum, ayarlar"],
            ["arac", "5", "Araç Çubuğu", "Seç, şekiller, ok, kalem, yazı"], ["panel", "6", "Biçim Paneli", "Seçili şeklin rengi, yazısı, sırası"], ["tahta", "7", "Çizim Alanı", "Sürükle, çift tıkla, sağ tıkla"], ["gor", "8", "Görünüm", "Yakınlaştır, sığdır, geri al"], ["dm", "9", "Dil Modeli", "Şema önerdir, açıkla, düzelt"]],
        bolumler: [
            { no: "1", ad: "Sol Panel", satirlar: [
                [[D("Yeni Tahta", 1)], "Yeni Tahta", "Boş bir tahta açar ve imleci tahtanın adına koyar."],
                [[D("Şablon")], "Şablon", "Hazır şablonları, sizin «Şablon» yaptığınız tahtaları ve ortak alandaki şablonları çip olarak açar; seçilenin KOPYASIYLA yeni tahta açılır ve çizim alana sığdırılır."],
                [[D("Klasör")], "Klasör", "Listenin başında ad kutusu açar; Enter klasörü oluşturur, Esc vazgeçer."],
                [[C("Tahtalarım", 1), C("Ortak Tahtalar")], "Tahtalarım / Ortak Tahtalar", "«Tahtalarım» kendi tahtalarınızı klasörleriyle; «Ortak Tahtalar» başkalarının tahtalarını sahibine göre gruplu gösterir (salt okunur)."],
                [[Y("Tahtalarda ara")], "Arama kutusu", "Tahtaları adına göre süzer (ortak tahtalarda sahibinin adına göre de); arama sırasında klasör ağacı yerine eşleşen tahtalar düz listede görünür."],
                [[Y("küçük resim · ad · öğe sayısı")], "Tahta satırı", "Her tahta kayıtlı çiziminin küçük resmiyle görünür. Basınca tahta açılır. Sürükleyip bir klasör başlığına bırakırsanız o klasöre taşınır."],
                [[D("Düzenle")], "Düzenle (klasör başlığında)", "«Bu Klasöre Tahta», «Yeniden Adlandır» ve «Sil» (klasör silinir, tahtalar silinmez)."],
                [[D("Silinenler · 1")], "Silinenler", "Silinen tahtalar 30 gün saklanır: «Geri Getir» ya da «Kalıcı Sil»."] ,
                [[C("Tahta adı")], "Son değişen tahtalar", "Tahta seçili değilken sağda son değişen beş tahta çip olarak çıkar; basınca o tahta açılır."] ] },
            { no: "2", ad: "Tahta Başlığı", satirlar: [
                [[I("liste")], "Tahta listesi", "Sol paneli gizler / gösterir; gizliyken çizim alanı genişler."],
                [[Y("Tahtanın Adı")], "Tahtanın adı", "Tıklayıp değiştirirsiniz; Enter ile çıkılır."],
                [[C("Kaydedildi · 14:33", 1), D("Kaydet")], "Kayıt durumu ve Kaydet", "Çizdikçe kendiliğinden kaydedilir; «Kaydet» (Ctrl+S) beklemeden kaydeder."],
                [[C("5 öğe")], "Öğe sayısı", "Tahtadaki şekil, ok ve yazıların toplamı (bir tahta en çok 1.500 öğe alır)."],
                [[D("Yorumlar · 2")], "Yorumlar", "Tahtaya yazılan yorumları çizimin SAĞINDA açar (çizimin üstüne biner; çizim yerinden oynamaz). «Seçili Şekle Bağla» basılıyken yazdığınız yorum seçili ŞEKLE bağlanır: şeklin sol üst köşesinde yorum rozeti çıkar. Yorumlar zincirdir: «Yanıtla» ile sürer, «Çözüldü» ile kapanır. Ortak tahtalarınıza başkaları da yorum yazabilir; çizim değişmez. Yorumu yazan ya da tahtanın sahibi siler. Yorum yazarken tahtanın klavye kısayolları çalışmaz."],
                [[D("Sürümler")], "Sürümler", "Tahtanın saklanan önceki çizimlerini listeler; bir sürüme basınca o çizim gösterilir, «Bu Sürüme Dön» tahtayı o hale getirir."],
                [[D("Sil")], "Sil", "İki adımlıdır; tahta Silinenler'e taşınır."] ] },
            { no: "3", ad: "Klasör ve İşaretler", satirlar: [
                [[D("Klasörsüz")], "Klasör adı", "Basınca klasör çipleri açılır; çipe basınca tahta HEMEN o klasöre taşınır."],
                [[C("Yalnız Ben")], "Yalnız Ben", "Ortak alan özelliğinden ÖNCE çizdiğiniz eski tahtalar «Yalnız Ben» olarak gelir; paylaşmak için çipi kaldırırsınız. Basılı değilken tahtayı ortak alanda herkes görebilir (salt okunur); basınca yalnız siz görürsünüz."],
                [[C("Şablon")], "Şablon", "Tahtayı herkesin «Şablon» menüsüne koyar; seçen kendi kopyasını alır."] ] },
            { no: "4", ad: "Menü", satirlar: [
                [[I("menu")], "Menü düğmesi", "Çizim alanının sol üstündedir; aşağıdaki seçenekleri açar."],
                [[Y("Dosyadan Ekle"), Y("Dosyaya Kaydet")], "Dosyadan Ekle / Dosyaya Kaydet", "Tahtayı bilgisayarınıza dosya olarak kaydeder ya da daha önce kaydedilmiş bir dosyanın çizimini tahtaya ekler."],
                [[Y("Resim Ekle"), Y("Arka Plan Resmi")], "Resim Ekle / Arka Plan Resmi", "Dosyadan resim seçtirir (panodaki resim Ctrl+V ile de girer). Arka plan resmi çizimin altında durur."],
                [[Y("PNG İndir"), Y("SVG İndir"), Y("Resim Olarak Kopyala")], "Dışa aktarma", "Çizimin tamamını resim olarak indirir ya da panoya kopyalar (başka bir belgeye yapıştırılır)."],
                [[Y("Sunum")], "Sunum", "Çerçeveleri sırayla tam ekranda gösterir: ok tuşları / Boşluk sonraki durağa, Esc çıkışa götürür; fareyi basılı tutunca işaretçi çıkar."],
                [[Y("Küçük Harita")], "Küçük Harita", "Sağ altta çizimin tamamını ve baktığınız yeri gösteren küçük haritayı açar; haritaya tıklayınca oraya gidilir."],
                [[Y("Izgara"), Y("Izgaraya Yapış"), Y("Hizalama Kılavuzları")], "Izgara ve kılavuzlar", "Izgara desenini, şekillerin ızgaraya oturmasını ve taşırken çıkan hizalama çizgilerini açar / kapatır."],
                [[Y("Zemin"), Y("Desen")], "Zemin ve desen", "Tahtanın zemin rengini (hazır renkler ya da kendi renginiz) ve desenini seçer: düz, noktalı, çizgili, kareli, MİLİMETRİK (ince ve kalın kareler: ölçülü çizim için) ya da İZOMETRİK (üç yönlü ızgara: üç boyutlu görünümlü çizim için). Tahtayla saklanır, indirilen resme de girer."],
                [[Y("Tümünü Seç"), Y("Bütün Kilitleri Aç"), Y("Tahtayı Temizle")], "Toplu işlemler", "Bütün öğeleri seçer; kilitli öğelerin kilidini açar; «Tahtayı Temizle» iki adımlıdır ve bütün çizimi siler (Ctrl+Z ile geri alınır)."],
                [[I("yardim"), Y("Kısayollar")], "Kısayollar", "Bütün klavye kısayollarının listesini açar (sağ alttaki «?» düğmesi de aynısıdır)."] ] },
            { no: "5", ad: "Araç Çubuğu", araclar: true, satirlar: [
                [[I("kilit")], "Aracı seçili tut (Q)", "Basılı değilken bir şekil çizince araç «Seç»e döner. Basınca seçtiğiniz araç seçili kalır; art arda şekil çizersiniz."],
                [[I("resim")], "Resim (I)", "Dosyadan resim seçtirir; resim tahtaya şekil gibi girer: taşınır, boyutlanır, kırpılır."],
                [[I("sekiller")], "Öteki şekiller ve kitaplık", "Üçgen, silindir (veri kaynağı), paralelkenar (girdi / çıktı), altıgen (hazırlık), yıldız (önemli), konuşma balonu (açıklama) ve bulut (dış sistem) şekillerini ve ŞEKİL KİTAPLIĞINIZI açar. Yeni şekiller de ötekiler gibi yazı alır, boyanır, döner ve oklara bağlanır. Kitaplıktaki bir kayda basınca o şekil grubu tahtaya eklenir."] ] },
            { no: "6", ad: "Biçim Paneli", satirlar: [
                [[Y("Çizgi Rengi"), Y("Zemin")], "Renkler", "Seçili şeklin çizgi ve dolgu rengini değiştirir; «+» ile kendi renginizi (RGB) eklersiniz. Dolgu türü (düz, taralı, çapraz), çizgi kalınlığı ve türü (düz, kesik, noktalı), el çizimi tarzı ve köşe yuvarlaklığı da buradadır."],
                [[Y("Şekil")], "Şekil", "Seçili şeklin türünü değiştirir (dikdörtgen ↔ elips ↔ karar ...); yazısı ve okları korunur."],
                [[Y("Yazı Tipi"), Y("Yazı Boyu")], "Yazı", "Şeklin içindeki yazının tipini (el yazısı, düz, kod), boyunu ve hizasını seçer."],
                [[Y("Saydamlık")], "Saydamlık", "Seçili öğeyi yarı saydam yapar."],
                [[I("enone"), I("one"), I("arkaya"), I("enarkaya")], "Katman", "Öğeyi en öne, bir öne, bir arkaya, en arkaya alır."],
                [[I("hsol"), I("hyorta"), I("hsag"), I("dyatay")], "Hizala ve dağıt", "Birden çok öğe seçiliyken kenarlarını ya da ortalarını hizalar, aralarını eşitler."],
                [[I("ayniboy"), I("toparla")], "Aynı Boyut ve Toparla (çoklu seçimde)", "«Aynı Boyut» seçili şekilleri İLK seçtiğinizin boyuna getirir. «Toparla» seçili şekillerde yakın boyları eşitler, alt alta / yan yana duranları aynı hizaya getirir, yakın aralıkları eşitler."],
                [[I("komsuhiza"), I("ayniboy")], "Komşuya Uydur (tek şekilde)", "Seçili şekli EN YAKIN şekille aynı hizaya getirir (üstünde / altındaysa aynı sütuna, yanındaysa aynı satıra) ya da onunla aynı boyuta getirir."],
                [[I("cogalt"), I("cop"), I("grupla"), I("bag")], "İşlemler", "Çoğaltır, siler, gruplar / grubu çözer, bağlantı ekler (web adresi, akıştaki bir adım, bir not ya da başka bir tahta; şeklin köşesindeki bağlantı rozetine basınca oraya gidilir)."] ] },
            { no: "7", ad: "Çizim Alanı", satirlar: [
                [[Y("tıklama")], "Seçmek", "Şekle tıklayınca seçilir; boş yerde sürükleyince alan içindekiler seçilir; Ctrl + tıklama ya da Shift + tıklama seçime ekler (seçili olana yeniden basınca seçimden çıkarır)."],
                [[Y("sürükleme")], "Taşımak, boyutlamak, döndürmek", "Seçili şekli sürükleyince taşınır; köşe tutamaçları boyutlar (Shift oranı korur); üstteki yuvarlak tutamaç döndürür. Alt + sürükleme kopyasını taşır."],
                [[Y("+")], "Hızlı bağla", "Tek şekil seçiliyken dört yanında «+» çıkar. Basınca o yöne, aynı boyutta ve aynı biçimde (renk, dolgu, kalınlık, yazı tipi), OKLA BAĞLI yeni şekil eklenir ve yazısı hemen yazılır. Başlangıç / karar şeklinden sonra gelen adım kutu olur. O yönde yer doluysa yeni şekil yana kayar (dallanma). Tek «Geri Al» şekli ve okunu birlikte kaldırır."],
                [[T("Tab"), T("Shift", "Tab")], "Klavyeyle bağlı şekil", "Tek şekil seçiliyken Tab SAĞINA, Shift+Tab ALTINA okla bağlı yeni şekil ekler ve yazısını açar; yazıp Ctrl+Enter, sonra yine Tab ile zincir klavyeden kurulur."],
                [[Y("kılavuz çizgisi")], "Hizalama ve eşit aralık", "Şekli TAŞIRKEN kenarı / ortası öteki şekillerle hizalanınca oraya oturur ve kılavuz çizgisi görünür; komşularıyla aralığı eşitlenince de oturur (eşit aralıklar kısa çizgilerle gösterilir). BOYUTLANDIRIRKEN ve yeni şekil ÇİZERKEN boy öteki şekillerin boyuna, kenar öteki kenarlara oturur. Ctrl basılıyken yakalama olmaz; menüdeki «Kılavuz» ayarı kapatır."],
                [[Y("yorum rozeti")], "Şekildeki yorum rozeti", "Açık yorum zinciri olan şeklin sol üst köşesinde, zincir sayısıyla görünür. Basınca şekil seçilir ve yorumlar o zincirle açılır. Zincir «Çözüldü» yapılınca rozet kalkar; indirilen resimde rozet yoktur."],
                [[Y("çift tıklama")], "Yazı yazmak", "Şekle çift tıklayınca içine yazı yazılır; boş yere çift tıklayınca serbest yazı açılır. Esc ya da dışarı tıklamak yazıyı bitirir."],
                [[I("ok")], "Ok bağlamak", "Okun ucunu bir şeklin üstünde bırakırsanız ok o şekle BAĞLANIR: şekli taşıyınca ok da gelir. Okun ortasındaki noktayı sürükleyince köşe eklenir (kırık ok)."],
                [[Y("sağ tıklama")], "Sağ tık menüsü", "Kopyala, Kes, Yapıştır, Çoğalt, Sil; öne / arkaya; Grupla, Kilitle; Biçimi Kopyala / Yapıştır; Seçimi PNG İndir; Kitaplığa Ekle; boş yerde: Sığdır, Otomatik Düzen, Çerçeve (adlı bölüm)."],
                [[T("Boşluk", "sürükle")], "Tahtayı kaydırmak", "Boşluk tuşu basılıyken sürükleyin (ya da «El» aracı); Ctrl + tekerlek yakınlaştırır."],
                [[T("Ctrl", "F")], "Tahtada bul", "Şekil, yazı ve ok yazılarında arar; eşleşen öğe seçilip ortaya getirilir."] ] },
            { no: "8", ad: "Görünüm (sol alt)", satirlar: [
                [[I("eksi"), I("arti")], "Uzaklaştır / Yakınlaştır", "Çizimi küçültür / büyütür; ortadaki yüzdeye basınca %100 olur."],
                [[I("sigdir")], "Sığdır", "Bütün çizimi görünen alana sığdırır (Shift + 1)."],
                [[I("geri"), I("ileri")], "Geri Al / Yinele", "Son çizim adımını geri alır / yeniden yapar (Ctrl+Z, Ctrl+Y)."],
                [[I("toparla")], "Toparla", "Elle çizilmiş şemayı derler: yakın boydaki şekilleri aynı boya getirir; ALT ALTA duranları (yana kaymış olsalar da) aynı sütuna, YAN YANA duranları aynı satıra hizalar; yakın aralıkları eşitler (seçim varsa yalnız seçililer). Hizalama şekilleri üst üste bindirecekse o şekillere dokunmaz. Tahtada yalnız iki şekil varsa onları her durumda hizalar. Ne yaptığı tahtanın altında yüzen mesajda yazar (sayfa kaymaz); tek adımda geri alınır."] ] },
            { no: "9", ad: "Dil Modeli", satirlar: [
                [[Y("Akışı anlatın"), D("Şema Önerdir")], "Şema Önerdir", "Akışı yazıyla anlatın; dil modeli kutuları ve okları önerir, yerleşimi platform hesaplar. Öneri önce soluk gösterilir: «Tahtaya Ekle» çizer, «Vazgeç» atar."],
                [[Y("Öneride neyi değiştireyim?"), D("Öneriyi Değiştir")], "Öneri üzerinde konuşma", "Öneri beklerken kutuya yeni isteğinizi yazıp Enter'a (ya da «Öneriyi Değiştir»e) basın: ör. «son adımı ikiye böl», «karar kutusu ekle». Dil modeli BEKLEYEN öneriyi yeniden çizer; tahtanız siz ekleyene kadar değişmez. İstekleriniz sırayla altta yazar. Dil modeli cevap veremezse önceki öneri durur."],
                [[D("Çalışmadan Çiz")], "Çalışmadan Çiz", "Açık çalışmanın iş akışını ve her adımda YAPILANLARI çizer (her faz bir çerçeve, her adım bir kart). Bilgiler çalışmanın kaydından okunur; karttaki bağlantıya basınca akışta o adıma gidilir."],
                [[D("Şemayı Açıkla")], "Şemayı Açıkla", "Tahtadaki şemayı yazıyla anlatır; açıklama «Yapışkan Not Olarak Ekle» ile tahtaya konur."],
                [[D("Şemayı Düzelt")], "Şemayı Düzelt", "Kendi çiziminizi dil modeline verir: kod önce bulguları çıkarır (bağsız kutu, çıkışı olmayan karar ...), kutuya yazdığınız istek de eklenir; dil modeli daha düzgün şemayı ÖNERİ olarak getirir. Korunan kutular sizin verdiğiniz biçimi (renk, dolgu, kalınlık, yazı tipi) taşır. «Eskisinin Yerine Koy» eski çizimi öneriyle değiştirir (tek adımda geri alınır); öneriyi konuşarak değiştirebilirsiniz."] ] },
            { no: "", ad: "Ortak Tahtalar", satirlar: [
                [[C("Sahibi: ad.soyad"), C("Salt okunur")], "Açılan ortak tahta", "Çizim alana sığdırılmış resim olarak gösterilir; çizilemez, araçlar ve kısayollar kapalıdır."],
                [[D("−"), D("Sığdır"), D("+")], "Yakınlaştırma (ortak tahtada)", "«+» çizimi önce gerçek boyuna (%100), sonra %150, %200, %300, %400'e büyütür; «−» küçültür (en az %25). Alana sığmayan çizim kaydırılır. Ortadaki düğme çizimi yeniden alana sığdırır. Ctrl + fare tekerleği de çalışır."],
                [[C("Ortak Tahtalar · 2 yeni"), C("Yeni")], "Yenilikler", "Ortak alana son bakışınızdan beri eklenen ya da değişen tahtaların sayısı sekmede yazar; listede «Yeni» diye işaretlidir."],
                [[D("Yorumlar · 1")], "Yorumlar (ortak tahtada)", "Başkasının tahtasına yorum yazarsınız; tahta salt okunur kalır."],
                [[D("Kopyasını Al", 1)], "Kopyasını Al", "Çizimi, zemini ve resimleri KENDİ tahtalarınıza kopyalar; kopya düzenlenebilir açılır. Sahibinin tahtası değişmez."] ] }
        ] };
    return { notlar: notlar, tasarim: tasarim };
})();
/* Tahta araçlarının ayrıntılı anlatımı (araçların kendisi, adı ve kısayolu tahtanın tanımından gelir: TT_ARACLAR). */
const AS_KL_ARAC = {
    el: "Tahtayı sürükleyerek kaydırır; hiçbir şekil seçilmez ya da taşınmaz. Başka bir araçtayken Boşluk tuşunu basılı tutmak da aynı işi görür.",
    sec: "Şekle tıklayınca seçer, sürükleyince taşır; köşe tutamaçlarıyla boyutlar, üstteki tutamaçla döndürür. Boş yerde sürükleyince alanın içindeki öğeler seçilir.",
    kutu: "Sürükleyerek dikdörtgen çizer (Shift kare yapar). Çizdikten sonra çift tıklayıp içine yazı yazılır; akışta «işlem» kutusudur.",
    karo: "Sürükleyerek eşkenar dörtgen çizer; akış şemalarında «karar» (evet / hayır) kutusudur.",
    elips: "Sürükleyerek elips çizer (Shift daire yapar); akışın başı ve sonu için kullanılır.",
    ok: "Sürükleyerek ok çizer. Ucu bir şeklin üstünde bırakılırsa o şekle BAĞLANIR ve şekille birlikte hareket eder; ok seçiliyken çift tıklayıp üstüne yazı yazılır.",
    cizgi: "Sürükleyerek düz çizgi çizer (Shift 15 derecelik açılara oturtur).",
    kalem: "Fareyi basılı tutup serbestçe çizersiniz; işaretlemek, vurgulamak ve el çizimi için.",
    yazi: "Tıkladığınız yere şekilsiz, serbest yazı yazar; Esc ya da dışarı tıklamak yazıyı bitirir.",
    not: "Sürükleyerek renkli yapışkan not çizer; içine çift tıklayıp yazılır.",
    silgi: "Fareyi basılı tutup üstünden geçtiğiniz öğeler silinir (Ctrl+Z geri getirir)."
};
/* Kılavuzdaki «Görünüm» örneği: sayfadaki gerçek düğmenin basılmayan kopyası. */
function asKlOrnek(o) {
    let e;
    if (o[0] === "dugme") e = gpDugme(o[1], o[2] ? "gp-ana-btn" : "", () => {});
    else if (o[0] === "cip") { e = elYap("span", "gl-cip gl-cip-tik" + (o[2] ? " secili" : ""), o[1]); }
    else if (o[0] === "tus") { e = elYap("span", "as-kl-tuslar"); o.slice(1).forEach((t, i) => { if (i) e.appendChild(document.createTextNode(" + ")); e.appendChild(elYap("kbd", "as-kl-tus", t)); }); return e; }
    else if (o[0] === "serit") { let t = null; NT_SERIT.forEach(s => (s[2] || []).forEach(g => g[1].forEach(st => st.forEach(x => { if (Array.isArray(x) && x[0] === o[1]) t = x; }))));
        const ek = { geri: ["geri", "geri", "Geri al", 1], ileri: ["ileri", "ileri", "Yinele", 1], zoomaz: ["zoomaz", "−", "Uzaklaştır", 0], zoomart: ["zoomart", "+", "Yakınlaştır", 0], zoomsig: ["zoomsig", "sigdir", "Sayfa Genişliği", 1] }[o[1]];       /* (alt satırdaki düğmeler) */
        t = t || ek; if (!t) return elYap("span", "as-kl-yazi", o[1]);
        e = ntAracDugme(t[0], t[1], t[2], t[3], () => {}, t[4]); }
    else if (o[0] === "tt") { e = elYap("span", "tt-dg as-kl-tt"); e.appendChild(ttIkon(o[1])); }
    else if (o[0] === "tk") { e = elYap("span", "nt-tk-dg as-kl-tk as-kl-tk-" + o[1]); e.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + NT_TK_SIMGE[{ alt: "arti", sag: "arti", kose: "kose", satir: "tut" }[o[1]]] + "</svg>"; }
    else if (o[0] === "panel") { e = ntPanelDugme(o[1]); if (o[2]) e.querySelector(".nt-serit-ad").textContent = o[2]; ["aria-haspopup", "aria-expanded", "aria-controls"].forEach(a_ => e.removeAttribute(a_)); delete e.dataset.sekme; if (o[1] === "duzen") e.classList.add("as-kl-yukari"); }
    else return elYap("span", "as-kl-yazi", o[1]);
    if (e.tagName === "BUTTON") { e.tabIndex = -1; e.onclick = null; e.removeAttribute("title"); }
    e.setAttribute("aria-hidden", "true"); e.classList.add("as-kl-kopya");
    return e;
}
function asKilavuzCiz(alan) {
    const kok = document.querySelector('.as-ayrinti[data-alan="' + alan + '"]'), v = AS_KL[alan];
    if (!kok || !v || kok.dataset.kl) return;
    kok.dataset.kl = "1";
    /* 1) SAYFANIN HARİTASI */
    const hb = elYap("section", "as-alt-bolum as-kl-bolum"), harita = elYap("div", "as-kl-harita as-kl-harita-" + alan);
    hb.appendChild(elYap("h3", "as-alt-baslik", "Sayfanın Düzeni"));
    v.harita.forEach(b => { const d = elYap("button", "as-kl-bolge as-kl-b-" + b[0]); d.type = "button"; d.style.gridArea = b[0]; d.title = "«" + b[2] + "» bölümüne git";
        d.append(elYap("span", "as-kl-no", b[1]), elYap("b", "as-kl-bolge-ad", b[2]), elYap("span", "as-kl-bolge-oz", b[3]));
        d.onclick = () => { const h = kok.querySelector('.as-kl-bolum[data-no="' + b[1] + '"]'); if (h) h.scrollIntoView({ block: "start", behavior: "smooth" }); };
        harita.appendChild(d); });
    hb.appendChild(harita);
    kok.appendChild(hb);
    /* 2) BÖLÜMLER: Görünüm | Adı | Basınca Ne Olur */
    v.bolumler.forEach(b => {
        const sec = elYap("section", "as-alt-bolum as-kl-bolum"), bas = elYap("h3", "as-alt-baslik"), tb = document.createElement("table"), th = document.createElement("thead"), tr0 = document.createElement("tr"), gv = document.createElement("tbody");
        if (b.no) sec.dataset.no = sec.dataset.no || b.no;
        if (b.no) bas.appendChild(elYap("span", "as-kl-no", b.no));
        bas.appendChild(document.createTextNode(b.ad));
        tb.className = "dg-tablo as-kl-tablo";
        ["Görünüm", "Adı", "Basınca Ne Olur"].forEach(x => tr0.appendChild(elYap("th", "", x)));
        th.appendChild(tr0); tb.appendChild(th);
        let satirlar = b.satirlar;
        if (b.araclar) satirlar = [satirlar[0]].concat(TT_ARACLAR.map(a => [[["tt", a[0]]], a[1] + " (" + (a[2] ? a[2] + " ya da " : "") + a[3] + ")", AS_KL_ARAC[a[0]] || a[4] + "."]), satirlar.slice(1));      /* (araçlar tahtanın kendi tanımından) */
        satirlar.forEach(s => { const tr = document.createElement("tr"), g = elYap("td", "as-kl-gor");
            s[0].forEach(o => g.appendChild(asKlOrnek(o)));
            tr.append(g, elYap("td", "as-kl-ad", s[1]), elYap("td", "as-kl-ne", s[2])); gv.appendChild(tr); });
        tb.appendChild(gv); sec.append(bas, tb); kok.appendChild(sec);
    });
    /* (aynı numaralı birden çok bölüm varsa haritadaki bölge İLKİNE götürür) */
    const gorulen = new Set();
    kok.querySelectorAll(".as-kl-bolum[data-no]").forEach(s => { if (gorulen.has(s.dataset.no)) s.removeAttribute("data-no"); else gorulen.add(s.dataset.no); });
}

/* DOSYA TAMAMLIĞI (araclar/surum_yaz.py yazar; elle değiştirmeyin): dosyanın her yerinden seçilmiş örnek fonksiyonlar. Hepsi
   tanımlıysa dosya eksiksiz yapıştırılmıştır (bkz. dosyanın başı: AMP_JS_TAMAM). Bu satırlar dosyanın SONUNDA kalmalıdır. */
const AMP_JS_ORNEK = { depoOku: typeof depoOku, ftTazele: typeof ftTazele, kolonlariDuyur: typeof kolonlariDuyur, adEksikCipi: typeof adEksikCipi, sfaKartiEkle: typeof sfaKartiEkle, rozetYuvasinaEkle: typeof rozetYuvasinaEkle, gelenekselKartiEkle: typeof gelenekselKartiEkle, pfEsikSayi: typeof pfEsikSayi, secimAlaniEkle: typeof secimAlaniEkle, calismalarCiz: typeof calismalarCiz, ntOrtakYukle: typeof ntOrtakYukle, ortakGeldi: typeof ortakGeldi, ttIkon: typeof ttIkon, ttBirakFare: typeof ttBirakFare };
window.AMP_JS_TAMAM = Object.keys(AMP_JS_ORNEK).length > 0 && Object.keys(AMP_JS_ORNEK).every(function (ad) { return AMP_JS_ORNEK[ad] === "function"; });
