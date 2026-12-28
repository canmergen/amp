// DIL MODELININ YORUMU: tablonun tamami dayanagi, «Tablonun Tamamında Say», «Düzenle», «Sizin Yorumunuz». Arka uc gercek kod,
// sayim gercek Spark (yorum_sunucu.py). node yorum_ui.js <cikti klasoru> <kapi>
const { chromium } = require('playwright'); const S = process.argv[2], KAPI = process.argv[3] || '5702';
const say = [0, 0];
const esit = (ad, a, b) => { const ok = JSON.stringify(a) === JSON.stringify(b); say[ok ? 0 : 1]++; console.log((ok ? 'TAMAM ' : 'HATA  ') + ad + (ok ? '' : ' beklenen ' + JSON.stringify(b) + ' gelen ' + JSON.stringify(a))); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 1100 }, deviceScaleFactor: 1 });
  const h = []; p.on('pageerror', e => h.push(e.message));
  const U = 'http://127.0.0.1:' + KAPI;
  const durum = async () => (await (await p.request.post(U + '/__be/__durum', { data: {} })).json());
  const ayar = async kod => (await p.request.post(U + '/__be/__ayar', { data: { kod } }));
  await p.goto(U + '/'); await p.waitForTimeout(900);
  try { await p.click('#sol-bar .ust-kume-ad', { timeout: 2000 }); await p.waitForTimeout(300); } catch (e) {}
  await p.evaluate(a => { sohbetEl.innerHTML = ''; const blok = { adim: 'ham_veri', onay: false, kilit: false }; balonEkle('bot', 'x', false, blok); secimAlaniEkle(a, blok); }, { tip: 'kaynak_sayfa', baslik: 'Kaynak Tablolar', etiket: 'Kaynak Tablo Ara', secili: [] });
  await p.waitForTimeout(1800);
  const Y = p.locator('.kts-yorum').first();
  await Y.scrollIntoViewIfNeeded();
  const bas = () => Y.locator('.kts-yorum-bas').evaluate(e => Array.from(e.children).filter(c => !c.hidden).map(c => c.classList.contains('kts-yorum-surum') ? Array.from(c.children).map(x => x.textContent.replace(/\d\d\.\d\d\.\d{4} \d\d:\d\d/, 'T') + (x.classList.contains('secili') ? '*' : '')) : c.textContent + (c.classList.contains('secili') ? '*' : '')));
  const bolumler = () => Y.evaluate(e => Array.from(e.querySelectorAll(':scope > .kts-yorum-bolum')).filter(c => !c.hidden).map(c => c.querySelector('.kts-yorum-bolum-ad').textContent));
  // ---- 1) yorum yokken: «Yok», «Sizin Yorumunuz» yazilabilir ----
  esit('YORUM YOKKEN: baslikta «Yok» ve «Dil Modeline Yorumlat»; altinda «Sizin Yorumunuz» (yorum istemeden de yazilir)', [await bas(), await bolumler()], [['Dil Modelinin Yorumu', 'Yok', 'Dil Modeline Yorumlat'], ['Sizin Yorumunuz']]);
  await Y.locator('.kts-yorum-not-giris').last().fill('Bu tablo yalnız bireysel müşterileri tutar; HEDEF 1 ise olumsuz gözlemdir.');
  await Y.locator('.kts-yorum-not-ekle').click(); await p.waitForTimeout(700);
  esit('YORUM EKLENDI: kutuda durur, yaninda «Sil»; altinda bos «Ekle» satiri; «Sizin Yorumunuz» basliginin yaninda mavi «henüz okumadı» cipi (ust baslik DEGISMEDI)',
       [await Y.locator('.kts-yorum-not-giris').evaluateAll(l => l.map(x => x.value)), await Y.locator('.kts-yorum-not-satir button').allTextContents(), await bas(), await Y.locator('.kts-yorum-notlar .kts-yorum-bekleyen').textContent()],
       [['Bu tablo yalnız bireysel müşterileri tutar; HEDEF 1 ise olumsuz gözlemdir.', ''], ['Sil', 'Ekle'], ['Dil Modelinin Yorumu', 'Yok', 'Dil Modeline Yorumlat'], 'Dil modeli 1 yorumunuzu henüz okumadı']);
  // ---- 2) yorumlat ----
  await Y.locator('.kts-yorum-iste').click(); await p.waitForTimeout(500);
  esit('YORUMLANIRKEN: is satiri ve «İptal»', [await Y.locator('.kts-yorum-is .kts-is-metin').count(), await Y.locator('.kts-yorum-is .kts-is-iptal').textContent()], [1, 'İptal']);
  await Y.locator('.kts-yorum-surum').waitFor({ timeout: 20000 }); await p.waitForTimeout(600);
  const d1 = await durum(), g1 = d1.girdi[d1.girdi.length - 1];
  esit('DIL MODELINE GIDEN: kolon ozeti tablonun TAMAMINDAN (6.000 satir), gorulen satirlardan sayi yok, kullanicinin yorumu KESIN BILGI',
       [g1.includes('KOLON ÖZETİ (tablonun TAMAMI: 6.000 satır'), /dolu \d+ \/ \d+/.test(g1), g1.includes('KULLANICININ YORUMLARI VE DÜZELTMELERİ (KESİN BİLGİ'), g1.includes('Kullanıcının yorumu: Bu tablo yalnız bireysel müşterileri tutar')], [true, false, true, true]);
  esit('BASLIK: surum cipinde DAYANAK (tablonun tamami ve satir sayisi); «Düzenle» cipi; «okumadı» cipi kalkti',
       [await bas(), await Y.locator('.kts-yorum-bekleyen').count()], [['Dil Modelinin Yorumu', ['Son: T · tablonun tamamı: 6.000 satır · tablo açıklaması yokken*'], 'Düzenle', 'Dil Modeline Yorumlat'], 0]);
  esit('BOLUMLER (sira)', await bolumler(), ['Özet', 'Kolonlar', 'Kolonlar Arası Bulgular', 'Kolonlar Arası İlişkiler', 'Hassas Bilgiler', 'Veri Kalitesi', 'Modele Girecek Veri İçin Üretilebilecekler', 'Sizin Yorumunuz']);
  // ---- 3) bulgular: once secilen satirlar; «Tablonun Tamamında Say» ----
  const KT = Y.locator('.kts-kanit-tablo');
  const KR = ad => Y.locator('.kts-kolon-yorum-tablo tbody tr').filter({ has: p.locator('td.gl-dg-kolon', { hasText: new RegExp('^' + ad + '$') }) });
  const kanit = () => KT.evaluate(t => ({ bas: Array.from(t.querySelectorAll('thead th')).map(x => x.textContent), satir: Array.from(t.querySelectorAll('tbody tr')).map(r => Array.from(r.children).map(c => c.textContent)) }));
  const k1 = await kanit();
  esit('BULGULAR (sayimdan once): sutunlar; her bulguda Kapsam «Seçilen satırlar» (sari) ve bakilan satir 2.500',
       [k1.bas, k1.satir.length, k1.satir.every(r => r[2] === 'Seçilen satırlar' && r[3] === '2.500'), await KT.locator('.kts-kanit-tam.sari').count(), await Y.locator('.kts-yorum-kanit-bas .kts-yorum-dayanak').textContent(), await Y.locator('.kts-kanit-say').textContent()],
       [['İlişki', 'Kolonlar', 'Kapsam', 'Bakılan Satır', 'Uyan Satır', 'Uymayan Satır', 'Oran'], 7, true, 7, 'Rastgele 2.500 satır', 'Tablonun Tamamında Say']);
  await Y.locator('.kts-yorum-kanit').scrollIntoViewIfNeeded();
  await p.screenshot({ path: S + '/yorum_1_once.png', fullPage: false });
  await Y.locator('.kts-kanit-say').click(); await p.waitForTimeout(900);
  esit('SAYIM SURERKEN: is satiri («Bulgular tablonun tamamında sayılıyor») ve «İptal»; dugme yok',
       [/^Bulgular tablonun tamamında sayılıyor/.test(await Y.locator('.kts-kanit-is .kts-is-metin').textContent()), await Y.locator('.kts-kanit-is .kts-is-iptal').textContent(), await Y.locator('.kts-kanit-say').count()], [true, 'İptal', 0]);
  await p.waitForFunction(() => { const e = document.querySelector('.kts-yorum'); return e && e.querySelectorAll('.kts-yorum-surum button').length === 2 && !e.querySelector('.kts-yorum-is'); }, null, { timeout: 60000 }); await p.waitForTimeout(700);
  const k2 = await kanit(), d2 = await durum(), tamK = d2.V.tablo.ISLEM.iliski_tam;
  esit('SAYIM BITTI (gercek Spark): 7 bulgunun 7si tablonun tamaminda sayildi; kayitta satir = 6.000; yorum KENDILIGINDEN yenilendi (2 surum)',
       [Object.values(tamK.bulgular).filter(x => x.durum === 'sayildi').length, tamK.satir, d2.V.tablo.ISLEM.yorumlar.length], [7, 6000, 2]);
  esit('BULGULAR (sayimdan sonra): Kapsam «Tablonun tamamı» (mavi), bakilan satir tablonun tamami; basliktaki cip; sayim dugmesi kalkti',
       [k2.satir.every(r => r[2] === 'Tablonun tamamı'), await KT.locator('.kts-kanit-tam.mavi').count(), await Y.locator('.kts-yorum-kanit-bas .kts-yorum-dayanak').textContent(), await Y.locator('.kts-kanit-say').count()],
       [true, 7, 'Tablonun tamamında sayıldı: 6.000 satır', 0]);
  // ekrandaki sayilar = Spark'in saydigi = kayit
  const beklenen = d2.V.tablo.ISLEM.yorumlar[1].iliski.bulgular.map(x => [x.tam.bakilan, x.tam.uyan, x.tam.bakilan - x.tam.uyan]);
  const sy = s_ => s_ === 'Yok' ? 0 : Number(s_.replace(/\./g, ''));
  esit('EKRANDAKI SAYILAR = SAYIM KAYDI (bakilan, uyan, uymayan)', k2.satir.map(r => [sy(r[3]), sy(r[4]), sy(r[5])]), beklenen);
  const ayni = k2.satir.find(r => r[1].includes('MUSTERI_KOPYA'));
  esit('«MUSTERI_KOPYA = MUSTERI_NO»: tablonun tamaminda 114 satir uymuyor (bagimsiz: 53e bolunen satirlar)', [ayni[3], ayni[5]], ['6.000', '114']);
  const g2 = d2.girdi[d2.girdi.length - 1];
  esit('YENILENEN YORUMDA dil modeline bulgular «TABLONUN TAMAMINDA SAYILDI» diye gitti', [(g2.match(/TABLONUN TAMAMINDA SAYILDI/g) || []).length >= 7, g2.includes('TABLONUN TAMAMINDA SAYILMADI:')], [true, false]);
  await Y.locator('.kts-yorum-kanit').scrollIntoViewIfNeeded();
  await p.screenshot({ path: S + '/yorum_2_sayildi.png', fullPage: false });
  // ---- 4) duzenle ----
  await Y.scrollIntoViewIfNeeded();
  const ust = () => Y.evaluate(e => Math.round(e.getBoundingClientRect().top - e.closest('.kts-tablo').querySelector('.kts-blok-yapi').getBoundingClientRect().top));
  const ekranUst = () => Y.locator('.kts-yorum-bas').evaluate(e => Math.round(e.getBoundingClientRect().top));
  const u0 = await ust(), bol0 = await bolumler(), e0 = await ekranUst();
  await Y.locator('.kts-yorum-duzen').click(); await p.waitForTimeout(300);
  esit('«Düzenle»ye basinca baslik EKRANDA yerinden oynamadi (ziplama yok)', await ekranUst(), e0);
  esit('«Düzenle» ACIK: cip secili; ozet, 4 kolon yorumu ve 4 madde yazilabilir kutu; blogun yeri ve bolum sirasi DEGISMEDI',
       [await Y.locator('.kts-yorum-duzen.secili').count(), await Y.locator('.kts-yorum-ozet textarea').count(), await Y.locator('.kts-kolon-yorum-tablo textarea').count(), await Y.locator('.kts-yorum-liste textarea').count(), await ust() === u0, JSON.stringify(await bolumler()) === JSON.stringify(bol0)],
       [1, 1, 4, 4, true, true]);
  const kolG = KR('HEDEF').locator('textarea');
  await kolG.fill('Hedef değişkendir: 1 olumsuz gözlem.');
  await Y.locator('.kts-yorum-ozet textarea').click(); await p.waitForTimeout(600);       // (kutudan cikinca kaydedilir; tiklanan kutu odakta KALIR)
  esit('KOLON YORUMU DUZELTILDI: kutudan cikinca kaydedildi; «Elle düzenlendi» ve «Dil Modelininkine Dön» geldi; tiklanan oteki kutu odagini YITIRMEDI',
       [(await durum()).V.tablo.ISLEM.yorumlar[1].elle.kolon, await KR('HEDEF').locator('.kts-yorum-elle').count(), await KR('HEDEF').locator('.kts-yorum-don').textContent(), await p.evaluate(() => document.activeElement.closest('.kts-yorum-ozet') !== null)],
       [{ HEDEF: 'Hedef değişkendir: 1 olumsuz gözlem.' }, 1, 'Dil Modelininkine Dön', true]);
  // yazarken sayfa yenilenmesi kutuyu silmez
  await p.keyboard.press('End'); await p.keyboard.type(' Aylık dönem bilgisi taşır.');
  await p.waitForTimeout(4500);
  esit('YAZARKEN (4,5 sn bekleme, arkada durum yoklamasi): yazilan metin duruyor, odak kutuda',
       [(await Y.locator('.kts-yorum-ozet textarea').inputValue()).endsWith('Aylık dönem bilgisi taşır.'), await p.evaluate(() => document.activeElement.tagName)], [true, 'TEXTAREA']);
  await Y.locator('.kts-yorum-baslik').click(); await p.waitForTimeout(600);
  const kal = Y.locator('.kts-yorum-kalite li');
  await kal.nth(1).locator('.kts-yorum-cikar').click(); await p.waitForTimeout(500);
  esit('MADDE CIKARILDI: kutusu kapali, «Çıkarıldı» cipi ve «Geri Al»; ozet duzeltmesi kayitta',
       [await kal.nth(1).locator('textarea').isDisabled(), await kal.nth(1).locator('.kts-yorum-cikti-cip').textContent(), await kal.nth(1).locator('.kts-yorum-don').textContent(), Object.keys((await durum()).V.tablo.ISLEM.yorumlar[1].elle).sort(), (await durum()).V.tablo.ISLEM.yorumlar[1].elle.kalite],
       [true, 'Çıkarıldı', 'Geri Al', ['kalite', 'kolon', 'ozet'], { '1': '' }]);
  await p.screenshot({ path: S + '/yorum_3_duzenle.png', fullPage: true });
  await Y.locator('.kts-yorum-bas').scrollIntoViewIfNeeded(); await p.waitForTimeout(200);
  const e1 = await ekranUst();
  await Y.locator('.kts-yorum-duzen').click(); await p.waitForTimeout(400);
  esit('«Düzenle» kapatilinca baslik EKRANDA yerinden oynamadi', await ekranUst(), e1);
  esit('«Düzenle» KAPALI: duzeltilen metinler okunur, yanlarinda «Elle düzenlendi»; cikarilan madde YOK; basliktaki cip dil modelinin 3 duzeltmeyi okumadigini soyler',
       [await Y.locator('textarea.kts-yorum-duz:not(.kts-yorum-not-giris)').count(), (await Y.locator('.kts-yorum-ozet .kts-yorum-oge-metin').textContent()).endsWith('Aylık dönem bilgisi taşır.'), await Y.locator('.kts-yorum-ozet .kts-yorum-elle').count(),
        await KR('HEDEF').locator('.kts-yorum-oge-metin').textContent(), await Y.locator('.kts-yorum-kalite li:not([hidden])').count(), await Y.locator('.kts-yorum-bekleyen').textContent(), await ust() === u0],
       [0, true, 1, 'Hedef değişkendir: 1 olumsuz gözlem.', 1, 'Dil modeli 3 değişikliğinizi henüz okumadı', true]);
  await p.screenshot({ path: S + '/yorum_4_okuma.png', fullPage: true });
  // 03 Kolon Aciklamalari'nda ayni kolon yorumu (ayni kayit)
  esit('03 ile AYNI KAYIT: kolon yorumu «elle»', (await durum()).V.tablo.ISLEM.kolon_yorum.HEDEF, { metin: 'Hedef değişkendir: 1 olumsuz gözlem.', elle: true });
  // ---- 5) geri don ----
  await Y.locator('.kts-yorum-duzen').click(); await p.waitForTimeout(300);
  await Y.locator('.kts-yorum-kalite li').nth(1).locator('.kts-yorum-don').click(); await p.waitForTimeout(500);
  esit('«Geri Al»: cikarilan madde geri geldi (kutu acik, dil modelinin metni)', [await Y.locator('.kts-yorum-kalite li').nth(1).locator('textarea').isDisabled(), await Y.locator('.kts-yorum-kalite li').nth(1).locator('textarea').inputValue(), (await durum()).V.tablo.ISLEM.yorumlar[1].elle.kalite || null],
       [false, 'KANAL kolonunda boş değer yoktur.', null]);
  await Y.locator('.kts-yorum-duzen').click(); await p.waitForTimeout(300);
  // ---- 6) yeniden yorumlat: duzeltmeler kesin bilgi ----
  await Y.locator('.kts-yorum-iste').click();
  await p.waitForFunction(() => document.querySelectorAll('.kts-yorum .kts-yorum-surum button').length === 3 && !document.querySelector('.kts-yorum .kts-yorum-is'), null, { timeout: 30000 }); await p.waitForTimeout(600);
  const d3 = await durum(), g3 = d3.girdi[d3.girdi.length - 1], y3 = d3.V.tablo.ISLEM.yorumlar[2];
  esit('YENIDEN YORUMLATMA: dil modeline kolon ve ozet duzeltmesi KESIN BILGI olarak gitti; elle kolon yorumu yeni yorumda da kullanicinin; «okumadı» cipi kalkti',
       [g3.includes('HEDEF kolonu için kullanıcının yazdığı yorum (bu kolonun anlamı budur): Hedef değişkendir: 1 olumsuz gözlem.'), g3.includes('Kullanıcının düzelttiği tablo özeti:'), y3.elle, await Y.locator('.kts-yorum-bekleyen').count(),
        await KR('HEDEF').locator('.kts-yorum-oge-metin').textContent()],
       [true, true, { kolon: { HEDEF: 'Hedef değişkendir: 1 olumsuz gözlem.' } }, 0, 'Hedef değişkendir: 1 olumsuz gözlem.']);
  // onceki surum: duzenlenemez
  await Y.locator('.kts-yorum-surum button').nth(1).click(); await p.waitForTimeout(300);
  esit('ONCEKI YORUM: okunur (duzeltmeleriyle), «Düzenle» YOK, sayim dugmesi YOK', [await Y.locator('.kts-yorum-duzen').count(), await Y.locator('.kts-kanit-say').count(), await Y.locator('.kts-yorum-ozet .kts-yorum-elle').count()], [0, 0, 1]);
  await Y.locator('.kts-yorum-surum button').nth(0).click(); await p.waitForTimeout(300);
  // ---- 7) kullanicinin yorumu: degistir, sil ----
  const ng = Y.locator('.kts-yorum-not-giris').first();
  await ng.fill('Bu tablo yalnız bireysel müşterileri tutar.'); await Y.locator('.kts-yorum-baslik').click(); await p.waitForTimeout(600);
  esit('YORUM DEGISTIRILDI (kutudan cikinca)', (await durum()).V.tablo.ISLEM.yorum_not.map(x => x.metin), ['Bu tablo yalnız bireysel müşterileri tutar.']);
  await Y.locator('.kts-yorum-not-sil').click(); await p.waitForTimeout(600);
  esit('YORUM SILINDI', [((await durum()).V.tablo.ISLEM.yorum_not || []).length, await Y.locator('.kts-yorum-not-satir').count()], [0, 1]);
  // ---- 8) sayim: iptal ----
  await ayar('V["tablo"]["ISLEM"].pop("iliski_tam", None); AYAR["say_bekle"] = 8.0'); 
  await Y.locator('.kts-yorum-iste').click();
  await p.waitForFunction(() => document.querySelectorAll('.kts-yorum .kts-yorum-surum button').length === 4 && !document.querySelector('.kts-yorum .kts-yorum-is'), null, { timeout: 30000 }); await p.waitForTimeout(600);
  esit('SAYIM KAYDI YOKKEN yeni yorum: bulgular yeniden «Seçilen satırlar»; «Tablonun Tamamında Say» geri geldi', [(await kanit()).satir.every(r => r[2] === 'Seçilen satırlar'), await Y.locator('.kts-kanit-say').count()], [true, 1]);
  await Y.locator('.kts-kanit-say').click(); await p.waitForTimeout(1200);
  await Y.locator('.kts-kanit-is .kts-is-iptal').click();
  await p.waitForFunction(() => !!document.querySelector('.kts-yorum .kts-kanit-iptal'), null, { timeout: 20000 }); await p.waitForTimeout(400);
  esit('SAYIM IPTAL: «İptal edildi.» yazar; sayim kaydi yok; dugme yeniden gorunur; yorum yenilenmedi', [await Y.locator('.kts-kanit-iptal').textContent(), (await durum()).V.tablo.ISLEM.iliski_tam || null, await Y.locator('.kts-kanit-say').count(), (await durum()).V.tablo.ISLEM.yorumlar.length], ['İptal edildi.', null, 1, 4]);
  esit('SAYFA HATASI YOK', h, []);
  console.log('SONUC ' + say[0] + ' tamam, ' + say[1] + ' hata');
  await b.close();
})();
