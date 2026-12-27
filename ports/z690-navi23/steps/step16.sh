#!/bin/sh
# Golden Gate for Z690, step 16. Run in Tahoe. Touches no EFI and nothing of Tahoe.
# New snapshot: HAO runtime with incoming distributed calls (patch 0004) + RenderBox helper that also covers the Share panel. 5 files.
# The snapshot that boots now (XID 12831) stays as the fallback. Undo: step16-undo.sh
set -eu
B=/Users/duynhvndev/gg-hao-work; W=$B/stage7; ST=$W/state-6
PY=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14
SYS=@GG_SYSTEM_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
[ "$(sw_vers -buildVersion)" = 25G450 ] || { echo "STOP: hay boot Tahoe truoc"; exit 1; }
tool() { "$PY" -I -B "$B/z690-port/snapshot_offline.py" "$@"; }
trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
if [ -e "$ST/deployed.json" ]; then echo "Snapshot da cai roi, khong lam gi them."; exit 0; fi
! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
echo "1/2 Kiem tra (chua ghi he thong)..."
if [ -e "$ST/plan.json" ]; then tool --check --state "$ST" > "$W/check16.log"
else tool --check --hao "$B/hao-patcher" --overlay "$B/step16-overlay" --state "$ST" --inherit-state "$W/state-5" \
  --fallback-uuid @LOCAL_UUID_3@ --fallback-xid 12831 > "$W/check16.log"; fi
grep PASS "$W/check16.log"
echo "2/2 Tao snapshot moi..."
tool --deploy --state "$ST" > "$W/deploy16.log"; grep "PASS: deployed" "$W/deploy16.log"
sync
echo "XONG: Golden Gate se boot snapshot moi, ban cu XID 12831 van con."
