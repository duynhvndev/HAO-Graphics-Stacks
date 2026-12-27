#!/bin/sh
# Golden Gate for Z690, step 2: final 100 GiB image and its EFI (files only, no disk or EFI partition). Usage: step2.sh ATTEMPT
W=$HOME/gg-hao-work; A=${1:-navi23-1}
export DEVELOPER_DIR=/Library/Developer/CommandLineTools; umask 022
"$W/hao-patcher/$(awk '!/^#/ && NF {print $2}' "$W/hao-patcher/pipeline/inputs/common/fl")" >/dev/null 2>&1
if [ $? -eq 137 ]; then echo "STOP: AMFI dang bat (may boot tu o trong?). Chua lam gi ca."; exit 1; fi
echo "Mat khau quan tri can cho HAO (chi nhap mot lan):"
sudo -v || exit 1
( while sudo -n -v 2>/dev/null; do sleep 50; done ) & KEEP=$!
trap 'kill $KEEP 2>/dev/null' EXIT INT TERM
echo "Dang lap image chinh..."
if caffeinate -i python3.14 -I $W/z690-firstboot/build_z690_final.py --work $W --build-volume $W/image-build --inputs-volume $W/z790-hao-inputs --attempt "$A" > $W/logs/final.log 2>&1
then echo "STEP 2 XONG"; else echo "STOP: image chinh. Log: $W/logs/final.log"; fi
tail -20 $W/logs/final.log
