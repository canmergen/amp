// TABLO SOYU: uretilen tablonun SEKME GRUBU (ustte tablo, altinda kaynak tablolari) ve «Tablo Akışını Çiz» (Tasarim Tahtasi'nda
// akis semasi). Arka uc GERCEK koddur (soy_sunucu.py). node soy_ui.js <cikti klasoru> <kapi>
const { chromium } = require('playwright'); const S = process.argv[2], KAPI = process.argv[3] || '5701';
const say = [0, 0];
const esit = (ad, a, b) => { const ok = JSON.stringify(a) === JSON.stringify(b); say[ok ? 0 : 1]++; console.log((ok ? 'TAMAM ' : 'HATA  ') + ad + (ok ? '' : ' beklenen ' + JSON.stringify(b) + ' gelen ' + JSON.stringify(a))); };
const UZUN = 'KITLE_MODEL_ORNEK_2025_2026_UZUN';
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 1100 }, deviceScaleFactor: 1 });
  const h = []; p.on('pageerror', e => h.push(e.message));
  const istekler = []; p.on('request', q => { if (q.url().includes('/__be/')) { try { istekler.push(Object.assign({ yol: q.url().split('/__be/')[1] }, JSON.parse(q.postData() || '{}'))); } catch (e) {} } });
  const ac = async () => {
    await p.goto('http://127.0.0.1:' + KAPI + '/'); await p.waitForTimeout(900);
    try { await p.click('#sol-bar .ust-kume-ad', { timeout: 2000 }); await p.waitForTimeout(300); } catch (e) {}
    await p.evaluate(a => { sohbetEl.innerHTML = ''; const blok = { adim: 'ham_veri', onay: false, kilit: false }; balonEkle('bot', 'x', false, blok); secimAlaniEkle(a, blok); }, { tip: 'kaynak_sayfa', baslik: 'Kaynak Tablolar', etiket: 'Kaynak Tablo Ara', secili: [] });
    await p.waitForTimeout(1500);
  };
  await ac();
  const sayfa = p.locator('.kts-sayfa'), bar = sayfa.locator('.kts-sekmeler');
  const durum = async () => (await (await p.request.post('http://127.0.0.1:' + KAPI + '/__be/__durum', { data: {} })).json());
  // cubugun GORUNEN yapisi: duz sekme → adi; grup → { ust, alt: [kaynaklar], etkin, acik: beyaz olan kaynak }
  const yapi = () => bar.evaluate(e => Array.from(e.children).filter(c => !c.hidden && c.getBoundingClientRect().width > 0).map(c => {
    if (c.classList.contains('kts-sekme-grup')) return { ust: c.querySelector(':scope > .kts-sekme .kts-sekme-ad').textContent + (c.querySelector(':scope > .kts-sekme').classList.contains('secili') ? '*' : ''),
      alt: Array.from(c.querySelectorAll('.kts-sekme-kaynak')).map(k => k.textContent + (k.classList.contains('secili') ? '*' : '')), etkin: c.classList.contains('kts-grup-etkin') };
    if (c.classList.contains('kts-akis')) return 'DUGME:' + c.querySelector('.kts-akis-ciz').textContent;
    return c.querySelector('.kts-sekme-ad').textContent + (c.classList.contains('secili') ? '*' : ''); }));
  const olcu = () => sayfa.evaluate(e => { const r = x => e.querySelector(x).getBoundingClientRect(); return [Math.round(r('.kts-sekmeler').height), Math.round(r('.kts-sekmeler').bottom), Math.round(window.scrollY)]; });
  const acikTablo = () => sayfa.evaluate(e => { const k = Array.from(e.querySelectorAll('.kts-tablo, .kts-kart')).find(x => !x.hidden && x.getBoundingClientRect().height > 0); const b_ = k && k.querySelector('.kts-ad, .kts-tablo-ad, b'); return b_ ? b_.textContent : null; });
  const grup = ad => bar.locator('.kts-sekme-grup[data-tablo="' + ad + '"]');
  esit('CUBUK: uretilen tablo BIR GRUPTUR (ustte adi, altinda kaynak tablolari yan yana: ana tablo + kolonu alinan tablo); grubun icinde duran kaynaklarin cubukta AYRICA sekmesi YOK; «Tablo Akışını Çiz» sagda, «Birleştirme»nin solunda. Ilk acilan tablo (ISLEM) grubun icinde secili',
       await yapi(), [{ ust: 'ISLEM_HEDEFLI', alt: ['ISLEM*', 'KITLE'], etkin: true }, 'URUN', 'DUGME:Tablo Akışını Çiz', 'Birleştirme']);
  const o1 = await olcu();
  const geo = ad => grup(ad).evaluate(g => { const R = x => x.getBoundingClientRect(), bar_ = R(g.closest('.kts-sekmeler')), k = R(g), u = R(g.querySelector(':scope > .kts-sekme')), ad_ = R(g.querySelector(':scope > .kts-sekme .kts-sekme-ad')), alt = Array.from(g.querySelectorAll('.kts-sekme-kaynak')).map(R);
    const bw = parseFloat(getComputedStyle(g.closest('.kts-sekmeler')).borderBottomWidth);
    return [u.top >= k.top - 1 && u.bottom <= alt[0].top + 1, alt.every(a => a.left >= k.left && a.right <= k.right + 0.5 && Math.abs(a.bottom - (bar_.bottom - bw)) <= 1.5), alt.every((a, i) => !i || a.left >= alt[i - 1].right),
            Math.abs((ad_.left + ad_.right) / 2 - (k.left + k.right) / 2) <= 2, Math.abs((alt[0].left - k.left) - (k.right - alt[alt.length - 1].right)) <= 1.5]; });
  esit('GRUBUN BICIMI: ad USTTE, kaynaklar ALTINDA ve grubun ICINDE, cubugun taban cizgisine oturur, yan yana (ust uste binmez); ad grubun ORTASINDA; sag ve sol bosluk ESIT',
       await geo('ISLEM_HEDEFLI'), [true, true, true, true, true]);
  const renk = ad => grup(ad).evaluate(g => { const say_ = x => { const n = x.match(/-?[\d.]+/g).map(Number); return /^color\(/.test(x) ? n.slice(0, 3).map(v => Math.round(v * 255)) : n.slice(0, 3).map(Math.round); }, cs = x => getComputedStyle(x);
    const kirmizi = say_(cs(document.querySelector('.kts-sekme-bir')).boxShadow.match(/(rgb|color)\([^)]*\)/)[0]), k = say_(cs(g).backgroundColor), alt = Array.from(g.querySelectorAll('.kts-sekme-kaynak')).map(c => [c.textContent, say_(cs(c).backgroundColor), say_(cs(c).color)]);
    const ton = c => (c[0] === 255 && c[1] === 255 && c[2] === 255) ? 'beyaz' : (JSON.stringify(c) === JSON.stringify(kirmizi) ? 'koyu kirmizi' : (c[0] > c[1] + 25 && c[0] > c[2] + 25 && c[1] > kirmizi[1] + 60 ? 'acik kirmizi' : 'notr'));
    return { grup: ton(k), ust: ton(say_(cs(g.querySelector(':scope > .kts-sekme')).color)), alt: alt.map(a => a[0] + ':' + ton(a[1])) }; });
  esit('RENK (kaynak acikken): grup KOYU kirmizi, ustteki ad beyaz yazili; kaynaklar ACIK kirmizi, ACIK OLAN kaynak beyaz', await renk('ISLEM_HEDEFLI'), { grup: 'koyu kirmizi', ust: 'beyaz', alt: ['ISLEM:beyaz', 'KITLE:acik kirmizi'] });
  await p.screenshot({ path: S + '/soy_1.png', clip: { x: 0, y: 0, width: 1500, height: 420 } });
  // ---- ustteki ada basinca uretilen tablo acilir ----
  await grup('ISLEM_HEDEFLI').locator(':scope > .kts-sekme').click(); await p.waitForTimeout(800);
  esit('USTTEKI ADA BASINCA uretilen tablo acilir: ust KOYU kirmizi, altindaki kaynaklarin IKISI DE ACIK kirmizi', [await yapi(), await renk('ISLEM_HEDEFLI')],
       [[{ ust: 'ISLEM_HEDEFLI*', alt: ['ISLEM', 'KITLE'], etkin: true }, 'URUN', 'DUGME:Tablo Akışını Çiz', 'Birleştirme'], { grup: 'koyu kirmizi', ust: 'beyaz', alt: ['ISLEM:acik kirmizi', 'KITLE:acik kirmizi'] }]);
  await p.screenshot({ path: S + '/soy_2.png', clip: { x: 0, y: 0, width: 1500, height: 420 } });
  const o2 = await olcu();
  await grup('ISLEM_HEDEFLI').locator('.kts-sekme-kaynak', { hasText: 'KITLE' }).click(); await p.waitForTimeout(800);
  esit('ALTTAKI KAYNAGA BASINCA o tablo acilir (grup secili kalir, basilan kaynak beyaz)', [(await yapi())[0], await sayfa.locator('.kts-sekme.secili').getAttribute('data-tablo')], [{ ust: 'ISLEM_HEDEFLI', alt: ['ISLEM', 'KITLE*'], etkin: true }, 'KITLE']);
  const o3 = await olcu();
  await bar.locator(':scope > .kts-sekme', { hasText: 'URUN' }).click(); await p.waitForTimeout(800);
  esit('BASKA BIR TABLO acilinca grup oburleri gibi SOLUK (kirmizi degil); icindeki kaynaklar yerinde durur', [(await yapi()).slice(0, 2), await renk('ISLEM_HEDEFLI')],
       [[{ ust: 'ISLEM_HEDEFLI', alt: ['ISLEM', 'KITLE'], etkin: false }, 'URUN*'], { grup: 'notr', ust: 'notr', alt: ['ISLEM:beyaz', 'KITLE:beyaz'] }]);
  const o4 = await olcu();
  esit('SAYFA KAYMAZ: cubugun yuksekligi ve alt kenari hangi tablo acik olursa olsun AYNI (kaynak / uretilen / baska tablo)', [o2, o3, o4], [o1, o1, o1]);
  await bar.locator('.kts-sekme-bir').click(); await p.waitForTimeout(600);
  esit('«Birleştirme» acikken de cubuk ayni yukseklikte; grup soluk', [(await olcu())[0], (await yapi())[0].etkin], [o1[0], false]);
  // ---- akis semasi ----
  await bar.locator('.kts-akis-ciz').click(); await p.waitForTimeout(2500);
  const acik = await p.evaluate(() => ({ sayfa: !document.getElementById('sayfa-tasarim').classList.contains('gizli'), ad: TT.acik && TT.acik.ad, id: TT.acik && TT.acik.id, oge: TT.acik ? TT.acik.ogeler.map(o => [o.tur, String(o.metin || '').split('\n')[0]]) : [] }));
  const d1 = await durum();
  esit('«Tablo Akışını Çiz»: istek gider (tablo_akisi); TASARIM TAHTASI sayfasi acilir ve calismanin akis tahtasi ACIKTIR (adi calismanin adiyla)',
       [istekler.filter(x => x.islem === 'tablo_akisi').length, acik.sayfa, acik.ad, acik.id === d1.V.akis_tahtasi.deneme], [1, true, 'Tablo Akışı · Çalışma 1', true]);
  esit('TAHTADAKI AKIS SEMASI, SIRAYLA: ana tablo → KOLON ELEME → eslesme (+ sagda kolonu alinan tablo) → «karşılığı var mı?» sorusu (+ sagda cikarilan satirlar) → uretilen tablo',
       acik.oge.filter(o => o[0] !== 'ok').slice(5), [['paralel', 'ISLEM'], ['kutu', 'Elenen kolon: 3 (6 kolondan)'], ['kutu', 'Eşleme: MUSTERI_NO = MUSTERI_NO, DONEM = DONEM'], ['paralel', 'KITLE'],
        ['karo', 'KITLE tablosunda karşılığı var mı?'], ['elips', '15.072 satır çıkarıldı'], ['paralel', 'ISLEM_HEDEFLI']]);
  const akis = await p.evaluate(() => { const o = TT.acik.ogeler, ad = id => { const x = o.find(y => y.id === id); return x ? String(x.metin || '').split('\n')[0] : null; };
    return { oklar: o.filter(x => x.tur === 'ok').map(x => [ad(x.bas), x.metin || '', ad(x.son)]), metin: o.filter(x => x.tur !== 'ok' && x.tur !== 'yazi' && x.tur !== 'cerceve' && x.y > 200).map(x => x.metin.split('\n')),
             kirmizi: o.filter(x => x.renk === 'kirmizi').map(x => [x.tur, x.metin.split('\n')[0], !!x.dolgu]) }; });
  esit('OKLAR: ana tablo → kolon eleme → eslesme (kolonu alinan tablo da eslesmeye girer) → soru; «Hayır» saga cikarilan satirlara, «Evet» asagi uretilen tabloya',
       akis.oklar, [['ISLEM', '', 'Elenen kolon: 3 (6 kolondan)'], ['Elenen kolon: 3 (6 kolondan)', '', 'Eşleme: MUSTERI_NO = MUSTERI_NO, DONEM = DONEM'], ['KITLE', '', 'Eşleme: MUSTERI_NO = MUSTERI_NO, DONEM = DONEM'],
        ['Eşleme: MUSTERI_NO = MUSTERI_NO, DONEM = DONEM', '', 'KITLE tablosunda karşılığı var mı?'], ['KITLE tablosunda karşılığı var mı?', 'Hayır', '15.072 satır çıkarıldı'], ['KITLE tablosunda karşılığı var mı?', 'Evet', 'ISLEM_HEDEFLI']]);
  esit('SEKILLERIN ICINDE (sayilar koddan): ana tabloda satir + kolon sayisi ve «Kendi filtresi: Yok»; ELENEN KOLONLARIN SAYISI VE ADLARI; eslesme kolonlari ve alinan kolonlar; «Hayır»in ucunda CIKARILAN SATIR ve yuzdesi (16.000 − 928); uretilen tablonun satiri',
       akis.metin, [['ISLEM', '16.000 satır · 6 kolon', 'Kendi filtresi: Yok'], ['Elenen kolon: 3 (6 kolondan)', 'KANAL, SUBE, ACIKLAMA'], ['Eşleme: MUSTERI_NO = MUSTERI_NO, DONEM = DONEM', 'Alınan kolonlar: HEDEF, SEGMENT'], ['KITLE'],
        ['KITLE tablosunda karşılığı var mı?'], ['15.072 satır çıkarıldı', '(yüzde 94,2)'], ['ISLEM_HEDEFLI', '928 satır']]);
  esit('RENK: yalniz uretilen tablo kurumun kirmizisiyla dolu', akis.kirmizi, [['paralel', 'ISLEM_HEDEFLI', true]]);
  await p.waitForTimeout(800); await p.screenshot({ path: S + '/soy_tahta.png' });
  const sigma = () => p.evaluate(() => { const alan = document.querySelector('#sayfa-tasarim .tt-dunya').closest('svg').getBoundingClientRect();
         const kutular = Array.from(document.querySelectorAll('#sayfa-tasarim svg .tt-dunya > *')).map(e => e.getBoundingClientRect()).filter(r => r.width > 2);
         return [kutular.length > 10, kutular.every(r => r.left >= alan.left - 6 && r.right <= alan.right + 6 && r.bottom <= alan.bottom + 6 && r.top >= alan.top - 6)]; });
  esit('cizimin TAMAMI gorunur alana SIGDIRILIR (butun sekiller tahta alaninin icinde)', await sigma(), [true, true]);
  // ---- yeni tablolar uretilince: ayni kaynak IKI grupta; uzun tablo adi; AYNI tahta yenilenir ----
  await p.request.post('http://127.0.0.1:' + KAPI + '/__be/__ayar', { data: { kod: "bos = lambda k: {'kolonlar': list(k), 'tur': {}, 'aciklama': {}, 'roller': {}, 'tablo_aciklama': ''}\nU = '" + UZUN + "'\nV['tablolar'] += [U, 'URUN_OZET', 'URUN_HEDEFLI']\nV['tablo'][U] = bos(['MUSTERI_NO', 'HEDEF'])\nV['tablo']['URUN']['ozet'] = {'satir': 1000, 'kolon': {}, 'zaman': 1, 'surum': K.OZET_SURUM}\nV['tablo']['URUN_OZET'] = dict(bos(['MUSTERI_NO', 'URUN_SAYISI']), sade_kaynak={'tablo': 'URUN', 'filtre_metin': 'URUN_KODU dolu', 'turet': [], 'ozet_kimlik': ['MUSTERI_NO'], 'ekle': [], 'satir': 310})\nE = {'tablo': U, 'anahtar': [['MUSTERI_NO', 'MUSTERI_NO']], 'kolonlar': ['HEDEF'], 'yalniz_eslesen': True}\nV['tablo']['URUN_HEDEFLI'] = dict(bos(['MUSTERI_NO', 'URUN_KODU', 'HEDEF']), sade_kaynak={'tablo': 'URUN', 'filtre_metin': '', 'turet': ['HEDEF'], 'ozet_kimlik': [], 'satir': 400, 'elenen': [], 'kaynak_kolon': 2, 'ekle': [E], 'adimlar': [dict(E, tur='ekle'), {'tur': 'filtre', 'metin': 'URUN_KODU dolu'}]})" } });
  await ac();
  esit('AYNI KAYNAK IKI URETILEN TABLODA: iki grubun da icinde yer alir (cubukta ayrica sekmesi yok); uzun adli kaynak da grubunun icinde',
       (await yapi()).slice(0, 3).map(g => [g.ust, g.alt.map(x => x.replace('*', ''))]), [['ISLEM_HEDEFLI', ['ISLEM', 'KITLE']], ['URUN_OZET', ['URUN']], ['URUN_HEDEFLI', ['URUN', UZUN]]]);
  await grup('URUN_HEDEFLI').locator('.kts-sekme-kaynak', { hasText: /^URUN$/ }).click(); await p.waitForTimeout(800);
  const iki = async () => (await yapi()).slice(0, 3).map(g => g.ust + ':' + g.etkin + ':' + g.alt.join(','));
  esit('kaynak HANGI GRUBUN icinden acildiysa O GRUP secili gorunur (obur grupta ayni kaynak isaretlenmez)', await iki(), ['ISLEM_HEDEFLI:false:ISLEM,KITLE', 'URUN_OZET:false:URUN', 'URUN_HEDEFLI:true:URUN*,' + UZUN]);
  await grup('URUN_OZET').locator('.kts-sekme-kaynak', { hasText: /^URUN$/ }).click(); await p.waitForTimeout(800);
  esit('ayni kaynaga OBUR grubun icinden basinca secili grup DEGISIR (acik tablo ayni)', [await iki(), await sayfa.locator('.kts-sekme.secili').getAttribute('data-tablo')], [['ISLEM_HEDEFLI:false:ISLEM,KITLE', 'URUN_OZET:true:URUN*', 'URUN_HEDEFLI:false:URUN,' + UZUN], 'URUN']);
  esit('uc grup varken de bicim ayni; SIRALAMA icin sekmelerin sirasi sayfadaki tablo sirasidir (gizli sekmeler dahil)', [await geo('URUN_HEDEFLI'), await bar.evaluate(e => Array.from(e.querySelectorAll('.kts-sekme')).map(x => x.dataset.tablo).filter(a => a && a.indexOf('__') !== 0).slice(0, 7))],
       [[true, true, true, true, true], ['ISLEM', 'KITLE', 'ISLEM_HEDEFLI', 'URUN', UZUN, 'URUN_OZET', 'URUN_HEDEFLI']]);
  await p.screenshot({ path: S + '/soy_3.png', clip: { x: 0, y: 0, width: 1500, height: 420 } });
  await bar.locator('.kts-akis-ciz').click(); await p.waitForTimeout(2500);
  const acik2 = await p.evaluate(() => { const o = TT.acik.ogeler, c = o.filter(x => x.tur === 'cerceve'), ic = k => o.filter(x => x.tur !== 'ok' && x.tur !== 'cerceve' && x.y > k.y && x.y < k.y + k.h).map(x => x.metin.split('\n'));
    return { id: TT.acik.id, cerceve: c.map(x => x.metin), tahta: TT.tahtalar.length, surum: (TT.acik.surumler || []).length, ozet: ic(c[1]).map(x => x[0]), cok: ic(c[2]), gen: Array.from(new Set(c.map(x => x.g))).length }; });
  esit('YENIDEN CIZINCE: AYNI tahta yenilenir (yeni tahta acilmaz); uc uretilen tablo uc cercevede (ayni genislikte); ONCEKI cizim surum olarak saklanir',
       [acik2.id === acik.id, acik2.tahta, acik2.cerceve, acik2.gen, acik2.surum >= 1], [true, 1, ['ISLEM_HEDEFLI nasıl oluştu', 'URUN_OZET nasıl oluştu', 'URUN_HEDEFLI nasıl oluştu'], 1, true]);
  esit('OZETLENMIS tablo (eski kayit): filtre soru, ozetleme islem olarak; kolon eleme ve cikan satir YAZILMAZ (satirlar ozetlendigi icin hesaplanamaz)',
       acik2.ozet, ['URUN', 'Filtre: URUN_KODU dolu', 'Satır çıkarılır', 'MUSTERI_NO başına tek satıra özetlenir', 'URUN_OZET']);
  esit('SATIR CIKARAN IKI ADIM varsa adim basina sayi YAZILMAZ (sayilmadi); TOPLAM uretilen tabloda yazar (1.000 − 400). Elenen kolon yoksa «Yok»; ana tabloda «Kendi filtresi» satiri yok (filtre adimi var)',
       acik2.cok, [['URUN', '1.000 satır · 2 kolon'], ['Elenen kolon: Yok'], ['Eşleme: MUSTERI_NO = MUSTERI_NO', 'Alınan kolonlar: HEDEF'], [UZUN], [UZUN + ' tablosunda karşılığı var mı?'], ['Satır çıkarılır'], ['Filtre: URUN_KODU dolu'], ['Satır çıkarılır'],
        ['URUN_HEDEFLI', '400 satır', 'Toplam 600 satır çıkarıldı (yüzde 60,0)']]);
  await p.waitForTimeout(600);
  const satirlar = await p.evaluate(() => TT.acik.ogeler.filter(o => o.tur === 'paralel' || o.tur === 'karo').map(o => { const el = document.querySelector('#sayfa-tasarim svg [data-id="' + o.id + '"]'); const t = el ? el.querySelectorAll('text tspan, text').length : -1; const tek = el ? Array.from(el.querySelectorAll('tspan')).map(x => x.textContent) : []; return [o.metin.split('\n')[0], tek]; }));
  esit('TABLO ADI SATIRA BOLUNMEZ: uzun adli tablo da kutusunda TEK satirda (kolonlar en uzun ada gore genisler)', satirlar.filter(x => x[0].indexOf(UZUN) === 0).map(x => x[1].filter(s => s.indexOf('KITLE_MODEL') >= 0)), [[UZUN], [UZUN]]);
  await p.screenshot({ path: S + '/soy_tahta2.png' });
  esit('yatay tasma yok; sayfa hatasi yok', [await p.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1), h], [true, []]);
  console.log('SONUC ' + say[0] + ' tamam, ' + say[1] + ' hata');
  await b.close(); process.exit(say[1] ? 1 : 0);
})();
