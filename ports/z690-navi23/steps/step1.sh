#!/bin/sh
# Golden Gate for Z690, step 1: nonbootable bootstrap image (files only, no disk or EFI). Usage: step1.sh [attempt]
W=$HOME/gg-hao-work
export DEVELOPER_DIR=/Library/Developer/CommandLineTools; umask 022
# HAO's firmlink tool is ad hoc signed with an Apple-private entitlement; AMFI kills it (status 137) when enforcing.
"$W/hao-patcher/$(awk '!/^#/ && NF {print $2}' "$W/hao-patcher/pipeline/inputs/common/fl")" >/dev/null 2>&1
if [ $? -eq 137 ]; then echo "STOP: AMFI dang bat, tool firmlink bi chan. Chua lam gi ca."; exit 1; fi
echo "Mat khau quan tri can cho HAO (chi nhap mot lan):"
sudo -v || exit 1
( while sudo -n -v 2>/dev/null; do sleep 50; done ) & KEEP=$!
trap 'kill $KEEP 2>/dev/null' EXIT INT TERM
echo "Dang lap image bootstrap..."
if caffeinate -i python3.14 -I $W/z690-firstboot/build_z690_bootstrap.py --work $W --build-volume $W/image-build --inputs-volume $W/z790-hao-inputs ${1:+--attempt "$1"} > $W/logs/bootstrap.log 2>&1
then echo "STEP 1 XONG"; else echo "STOP: bootstrap. Log: $W/logs/bootstrap.log"; fi
tail -20 $W/logs/bootstrap.log
