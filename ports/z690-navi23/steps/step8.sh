#!/bin/sh
# Golden Gate for Z690, step 8: graphics sync that remembers each display separately (3 files) as a NEW snapshot.
# Run in Tahoe. Touches no EFI. Snapshot XID 3347 stays; undo with step8-undo.sh.
set -eu
B=/Users/duynhvndev/gg-hao-work; W=$B/stage7; ST=$W/state-2
PY=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14
SYS=@GG_SYSTEM_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
[ "$(sw_vers -buildVersion)" = 25G450 ] || { echo "STOP: hay boot Tahoe truoc"; exit 1; }
[ ! -e "$ST/deployed.json" ] || { echo "STOP: da cai roi"; exit 1; }
tool() { "$PY" -I -B "$B/z690-port/snapshot_offline.py" "$@"; }
trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
echo "1/2 Kiem tra (chua ghi he thong)..."
if [ -e "$ST/plan.json" ]; then tool --check --state "$ST" > "$W/check8.log"
else tool --check --hao "$B/hao-patcher" --overlay "$W/overlay-3" --state "$ST" --inherit-state "$W/state-1" \
  --fallback-uuid @LOCAL_UUID_7@ --fallback-xid 3347 > "$W/check8.log"; fi
grep PASS "$W/check8.log"
echo "2/2 Tao snapshot moi..."
tool --deploy --state "$ST" > "$W/deploy8.log"; grep "PASS: deployed" "$W/deploy8.log"
echo "XONG: Golden Gate se boot snapshot moi, ban cu XID 3347 van con."
