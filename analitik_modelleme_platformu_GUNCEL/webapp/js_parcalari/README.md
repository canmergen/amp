# app.js parçaları

`webapp/app.js` GitHub'ın sayfada gösteremeyeceği kadar büyük olduğu için aynı dosya burada sıralı parçalar halinde de durur. Parçalar `app.js`'in birebir aynısıdır; ek satır ya da başlık içermez.

## Dataiku'ya yapıştırma

1. `js1.js` dosyasını aç, sağ üstteki «Copy raw file» ile kopyala, Dataiku'da webapp'in JS sekmesini boşaltıp yapıştır.
2. `js2.js`'i kopyala, JS sekmesinde en sona, yeni bir satıra yapıştır.
3. Klasördeki bütün parçalar bitene kadar aynı şekilde sırayla devam et (`js3.js`, varsa `js4.js` ...).
4. Kaydet ve sayfayı yenile.

Sıra önemlidir: `js1`, `js2`, `js3` ... Bir parça unutulursa sayfanın üstünde kırmızı «JS sekmesi (app.js) sonuna kadar çalışmadı» uyarısı çıkar.

## Parçalar nasıl üretilir

Elle düzenlenmez. `app.js` değişince depo kökünden `python3 araclar/surum_yaz.py` çalıştırılır; parçalar yeniden yazılır. Parça sayısı `app.js` büyüdükçe kendiliğinden artar.
