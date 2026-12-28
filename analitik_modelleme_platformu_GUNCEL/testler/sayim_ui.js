// ADIM BASINA CIKAN SATIR: tahtadaki cizimde her «Hayır»in ucunda o adimda cikan satir (gercek sayfa + gercek arka uc kodu).
const { chromium } = require('playwright');
const S = process.argv[2], KAPI = process.argv[3];
let tamam = 0, hata = 0;
const esit = (ad, a, b) => { const ok = JSON.stringify(a) === JSON.stringify(b); ok ? tamam++ : hata++; console.log((ok ? 'TAMAM ' : 'HATA  ') + ad + (ok ? '' : '\n   beklenen ' + JSON.stringify(b) + '\n   gelen    ' + JSON.stringify(a))); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 1000 }, deviceScaleFactor: 2 });
  const hatalar = []; p.on('pageerror', e => hatalar.push(String(e)));
  // kayit: uc adim (filtre, eslesme, filtre) + «teki kalsın»; sayilar isin yazdigi bicimde
  const kod = [
    "sk = V['tablo']['ISLEM_HEDEFLI']['sade_kaynak']",
    "sk['adimlar'] = [{'tur': 'filtre', 'metin': 'DONEM ≥ 202402', 'cikan': 5200}, {'tur': 'ekle', 'tablo': 'KITLE', 'anahtar': [['MUSTERI_NO', 'MUSTERI_NO'], ['DONEM', 'DONEM']], 'kolonlar': ['HEDEF', 'SEGMENT'], 'yalniz_eslesen': True, 'cikan': 9300}, {'tur': 'filtre', 'metin': 'TUTAR > 100', 'cikan': 540}]",
    "sk['sayim'] = {'kaynak': 16000, 'kalan': [10800, 1500, 960], 'tekrar_cikan': 32, 'sn': 41}",
    "sk['tekrar'] = True",
    "sk['satir'] = 928",
    "sk['elenen'] = ['KANAL', 'SUBE', 'ACIKLAMA']; sk['kaynak_kolon'] = 6",
  ].join('\n');
  await p.request.post('http://127.0.0.1:' + KAPI + '/__be/__ayar', { data: { kod } });
  await p.goto('http://127.0.0.1:' + KAPI + '/'); await p.waitForTimeout(900);
  try { await p.click('#sol-bar .ust-kume-ad', { timeout: 2000 }); await p.waitForTimeout(300); } catch (e) {}
  await p.evaluate(a => { sohbetEl.innerHTML = ''; const blok = { adim: 'ham_veri', onay: false, kilit: false }; balonEkle('bot', 'x', false, blok); secimAlaniEkle(a, blok); }, { tip: 'kaynak_sayfa', baslik: 'Kaynak Tablolar', etiket: 'Kaynak Tablo Ara', secili: [] });
  await p.waitForTimeout(1500);
  await p.locator('.kts-akis-ciz').click(); await p.waitForTimeout(2500);
  const metinler = await p.evaluate(() => {
    const svg = document.querySelector('.tt-dunya').closest('svg');
    return [...svg.querySelectorAll('foreignObject, text')].map(e => e.textContent.replace(/\s+/g, ' ').trim()).filter(Boolean);
  });
  const var_ = m => metinler.some(x => x.indexOf(m) >= 0);
  esit('HER «Hayır»in ucunda O ADIMDA cikan satir ve yuzdesi (uc adim ayri ayri)',
       [var_('5.200 satır çıkarıldı'), var_('yüzde 32,5'), var_('9.300 satır çıkarıldı'), var_('yüzde 58,1'), var_('540 satır çıkarıldı'), var_('yüzde 3,4')], [true, true, true, true, true, true]);
  esit('«Birebir aynı satırların teki kalır» kutusu ve ucunda cikan satir; toplam uretilen tabloda; «Satır çıkarılır» (sayisiz uc) YOK',
       [var_('Birebir aynı satırların teki kalır'), var_('32 satır çıkarıldı'), var_('Toplam 15.072 satır çıkarıldı (yüzde 94,2)'), var_('Satır çıkarılır')], [true, true, true, false]);
  esit('kaynak kutusunda isin saydigi satir; adimlarin cikanlari + tekrar = toplam (5.200 + 9.300 + 540 + 32 = 15.072)', [var_('16.000 satır · 6 kolon'), 5200 + 9300 + 540 + 32], [true, 15072]);
  await p.waitForTimeout(600); await p.screenshot({ path: S + '/sayim_tahta.png' });
  esit('sayfa hatasi yok', hatalar, []);
  console.log('SONUC: ' + tamam + ' tamam, ' + hata + ' hata'); await b.close(); process.exit(hata ? 1 : 0);
})();
