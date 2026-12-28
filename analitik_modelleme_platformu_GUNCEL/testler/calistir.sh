#!/bin/bash
# TESTLERI CALISTIRIR. Depo kokunden:  testler/calistir.sh [sunucu|spark|ekran|hepsi]   (varsayilan: hepsi)
# Gerekenler ve ortam degiskenleri icin: testler/README.md. Yalniz KENDI baslattigi sunuculari durdurur.
T=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$T"); NE=${1:-hepsi}
export AMP_TEST_CIKTI=${AMP_TEST_CIKTI:-$(mktemp -d)}
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$T/dataiku_taklit:$R"
PY=${AMP_PYTHON:-python3}; SPY=${AMP_SPARK_PYTHON:-}; K1=${AMP_TEST_KAPI:-5701}; K2=$((K1 + 1))
cd "$R" || exit 2
kalan=0
kos() {    # <baslik> <komut...>: ciktinin ozetini yazar; komut hata koduyla bittiyse ya da ciktida KALDI / HATA satiri varsa «kaldi» sayar
  echo "== $1"; shift
  local cikti durum
  cikti=$("$@" 2>&1); durum=$?
  echo "$cikti" | grep -E "^(KALDI|HATA)|gecti|GECTI$|SONUC|Traceback|Error" | grep -v "^GECTI  " | cut -c1-900
  if [ "$durum" != 0 ] || echo "$cikti" | grep -qE "^(KALDI|HATA)|Traceback"; then kalan=$((kalan + 1)); fi
}
sunucu_ac() {   # <python> <dosya> <kapi> <hazir isareti ya da bos>
  "$1" -W ignore "$T/$2" "$AMP_TEST_CIKTI" "$3" > "$AMP_TEST_CIKTI/$2.log" 2>&1 & SUNUCU=$!
  for _ in $(seq 1 90); do
    if [ -n "$4" ]; then grep -q "$4" "$AMP_TEST_CIKTI/$2.log" && break; else (echo > "/dev/tcp/127.0.0.1/$3") 2>/dev/null && break; fi
    sleep 1
  done
}
echo "cikti klasoru: $AMP_TEST_CIKTI"
$PY araclar/surum_yaz.py --denetle | tail -1
if [ "$NE" = sunucu ] || [ "$NE" = hepsi ]; then
  kos "soy_test (tablo soyu, akis semasi)" $PY -W ignore "$T/soy_test.py"
  kos "yorum_test (dil modelinin yorumu: tablonun tamami, duzenleme)" $PY -W ignore "$T/yorum_test.py"
fi
if [ "$NE" = spark ] || [ "$NE" = hepsi ]; then
  if [ -z "$SPY" ]; then echo "== Spark testleri ATLANDI: AMP_SPARK_PYTHON verilmedi (pyspark kurulu python)"; else
    kos "iliski_spark_test (kolonlar arasi bulgularin sayimi: Spark = pandas)" "$SPY" -W ignore "$T/iliski_spark_test.py"
    kos "sayim_spark_test (adim basina cikan satir)" "$SPY" -W ignore "$T/sayim_spark_test.py"
    kos "sayim_uc_test (sayfa kaydindan semaya)" "$SPY" -W ignore "$T/sayim_uc_test.py"
  fi
fi
if [ "$NE" = ekran ] || [ "$NE" = hepsi ]; then
  if ! node -e "require('playwright')" 2>/dev/null; then echo "== Ekran testleri ATLANDI: node 'playwright' modulunu bulamadi (NODE_PATH)"; else
    $PY "$T/harness_yap.py" "$AMP_TEST_CIKTI" webapp > /dev/null
    sunucu_ac "$PY" soy_sunucu.py "$K1" ""
    kos "soy_ui.js (sekme grubu, Tablo Akisini Ciz)" node "$T/soy_ui.js" "$AMP_TEST_CIKTI" "$K1"
    kill "$SUNUCU" 2>/dev/null; sleep 1
    sunucu_ac "$PY" soy_sunucu.py "$K1" ""          # (sayim_ui temiz kayitla baslar)
    kos "sayim_ui.js (semada adim basina cikan satir)" node "$T/sayim_ui.js" "$AMP_TEST_CIKTI" "$K1"
    kill "$SUNUCU" 2>/dev/null
    if [ -z "$SPY" ]; then echo "== yorum_ui.js ATLANDI: AMP_SPARK_PYTHON verilmedi (sayim gercek Spark ile calisir)"; else
      sunucu_ac "$SPY" yorum_sunucu.py "$K2" hazir
      kos "yorum_ui.js (Dil Modelinin Yorumu: sayim, Duzenle, Sizin Yorumunuz)" node "$T/yorum_ui.js" "$AMP_TEST_CIKTI" "$K2"
      kill "$SUNUCU" 2>/dev/null
    fi
  fi
fi
echo; [ "$kalan" = 0 ] && echo "TAMAM: calisan testlerin hepsi gecti" || echo "KALDI: $kalan test dosyasi"
exit "$kalan"
