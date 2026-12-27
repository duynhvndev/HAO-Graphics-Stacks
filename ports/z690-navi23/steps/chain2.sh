#!/bin/sh
# Navi 23 userspace + extensions role, two independent runs, then HAO's verifier.
set -eu
W=$HOME/gg-hao-work; G=$W/HAO-Graphics-Stacks; H=$W/hao-patcher; I=$W/z790-hao-inputs; L=$W/logs
R=$W/navi23-roles-stage600; PY=/usr/local/bin/python3.12; STOCK=$I/tahoe-extensions-stage600
export DEVELOPER_DIR=/Library/Developer/CommandLineTools; umask 022
WANT=a817e859bf3c543848adc1e581e3be2a26bcbedfc4c25f0da3ffc9f26327aeea
mkdir -p $R
one() {
  $PY $G/tools/navi21_overlay.py --gpu navi23-73ff --donor-extensions $STOCK/payload/extensions/System/Library/Extensions \
    --cache $I/donor-inputs-25G342-26B131/out/os-cache --extractor $H/tools/cache-dylib/cache_dylib.py \
    --python $PY --out $R/inputs-$1/navi23-73ff &&
  $PY $G/tools/build_offline_extensions_role.py --family navi23-73ff --stock-role $STOCK --hao $H \
    --kdk $W/kdk-expanded/KDK.pkg/Payload --input $R/inputs-$1/navi23-73ff --out $R/run-$1/navi23-73ff
}
one a > $L/navi23-stage600-a.log 2>&1 & pa=$!
one b > $L/navi23-stage600-b.log 2>&1 & pb=$!
ok=0; wait $pa || ok=1; wait $pb || ok=1
tail -12 $L/navi23-stage600-a.log $L/navi23-stage600-b.log
[ $ok = 0 ] || { echo "STOP: navi23 build"; exit 1; }
for r in a b; do grep -q $WANT $R/run-$r/navi23-73ff/build.json && echo "run-$r role hash matches the published one" || { echo "STOP: run-$r role hash differs"; exit 1; }; done
diff -r $R/run-a/navi23-73ff $R/run-b/navi23-73ff -x build.json && echo "run-a and run-b identical"
