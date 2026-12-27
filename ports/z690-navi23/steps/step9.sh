#!/bin/sh
# Golden Gate for Z690, step 9. Run in Tahoe. Touches no EFI.
#  a) new snapshot with the graphics sync that records each frame when it is encoded (3 files); snapshot XID 4543 stays
#  b) Golden Gate no longer auto-mounts the Tahoe volumes, so its Spotlight stops indexing them (2 lines in ITS fstab)
# Undo: step9-undo.sh
set -eu
B=/Users/duynhvndev/gg-hao-work; W=$B/stage7; ST=$W/state-3
PY=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14
SYS=@GG_SYSTEM_UUID@; DATA=@GG_DATA_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
[ "$(sw_vers -buildVersion)" = 25G450 ] || { echo "STOP: hay boot Tahoe truoc"; exit 1; }
tool() { "$PY" -I -B "$B/z690-port/snapshot_offline.py" "$@"; }
trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
if [ -e "$ST/deployed.json" ]; then echo "1/3 2/3 Snapshot da cai roi, bo qua"; else
  ! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
  echo "1/3 Kiem tra (chua ghi he thong)..."
  if [ -e "$ST/plan.json" ]; then tool --check --state "$ST" > "$W/check9.log"
  else tool --check --hao "$B/hao-patcher" --overlay "$W/overlay-4" --state "$ST" --inherit-state "$W/state-2" \
    --fallback-uuid @LOCAL_UUID_8@ --fallback-xid 4543 > "$W/check9.log"; fi
  grep PASS "$W/check9.log"
  echo "2/3 Tao snapshot moi..."
  tool --deploy --state "$ST" > "$W/deploy9.log"; grep "PASS: deployed" "$W/deploy9.log"
fi
echo "3/3 Golden Gate khong tu mount o Tahoe nua..."
diskutil info $DATA | grep -q 'Mounted: *Yes' || diskutil mount $DATA
M=$(diskutil info -plist $DATA | plutil -extract MountPoint raw -o - -)
case "$M" in /Volumes/*) ;; *) echo "STOP: sai vi tri Golden Gate: $M"; exit 1;; esac
F="$M/private/etc/fstab"; [ -f "$F" ] && [ ! -L "$F" ] || { echo "STOP: khong thay fstab cua Golden Gate"; exit 1; }
[ -e "$W/fstab.truoc-step9" ] || cp -p "$F" "$W/fstab.truoc-step9"
for u in @LOCAL_UUID_9@ @LOCAL_UUID_10@; do
  grep -q "$u" "$F" || printf '%s\n' "UUID=$u none apfs rw,noauto 0 0" >> "$F"; done
cat "$F"; sync
echo "XONG: Golden Gate se boot snapshot moi, ban cu XID 4543 van con."
