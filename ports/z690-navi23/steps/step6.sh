#!/bin/sh
# Golden Gate for Z690, step 6: add the Finder/Dock and Navi 23 RenderBox fixes as a NEW snapshot. Run in Tahoe.
# Old snapshot XID 419 stays; undo with step6-undo.sh. Touches no EFI and no kernel files.
set -eu
B=/Users/duynhvndev/gg-hao-work; W=$B/desktop-fix; ST=$W/state-1
PY=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14
SYS=@GG_SYSTEM_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
[ "$(sw_vers -buildVersion)" = 25G450 ] || { echo "STOP: hay boot Tahoe truoc"; exit 1; }
[ ! -e "$ST/deployed.json" ] || { echo "STOP: da cai roi"; exit 1; }
tool() { "$PY" -I -B "$B/z690-port/snapshot_offline.py" "$@"; }
trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
echo "1/3 Kiem tra (chua ghi gi)..."
if [ -e "$ST/plan.json" ]; then tool --check --state "$ST"
else tool --check --hao "$B/hao-patcher" --overlay "$W/overlay-1" --state "$ST" \
  --fallback-uuid @LOCAL_UUID_5@ --fallback-xid 419; fi
echo "2/3 Tao snapshot moi..."
tool --deploy --state "$ST"
echo "3/3 Cat bo nho dem icon cu sang ben (khong xoa)..."
C="/Volumes/macOS - Data/private/var/folders/_1/kxnnhqtj2n3f64xvd_ysbh6r0000gn/C"
for n in com.apple.iconservices com.apple.dock.iconcache; do
  if [ -e "$C/$n" ] && [ ! -e "$C/$n.truoc-va" ]; then mv "$C/$n" "$C/$n.truoc-va"; fi
done
echo "XONG: Golden Gate se boot snapshot moi, ban cu XID 419 van con."
