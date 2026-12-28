# SINAMA SAYFASI: webapp/index.html + style.css + app.js tek dosyada; arka uc adresleri /__be/<ad> olur. python3 harness_yap.py <cikti klasoru> <webapp>
import sys, os
cikti, web = sys.argv[1], sys.argv[2]
oku = lambda ad: open(os.path.join(web, ad), encoding="utf-8").read()
html = ("<!doctype html><html lang='tr'><head><meta charset='utf-8'><title>sinama</title><style>%s</style></head><body>%s"
        "<script>function getWebAppBackendUrl(p){return '/__be/' + String(p).replace(/^\\//, '');}</script><script>%s</script></body></html>") % (oku("style.css"), oku("index.html"), oku("app.js"))
os.makedirs(os.path.join(cikti, "harness"), exist_ok=True)
open(os.path.join(cikti, "harness", "index.html"), "w", encoding="utf-8").write(html)
print("yazildi", len(html))
