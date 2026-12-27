#!/bin/sh
# Golden Gate for Z690, step 7: Control Center interfaces + full graphics sync + MPSGraph + OpenCL as a NEW snapshot.
# Also turns off automatic macOS updates on Golden Gate and copies the test tool. Run in Tahoe. Touches no EFI.
# The current snapshot XID 2698 stays; undo with step7-undo.sh.
set -eu
B=/Users/duynhvndev/gg-hao-work; W=$B/stage7; ST=$W/state-1
PY=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14
SYS=@GG_SYSTEM_UUID@; DATA=@GG_DATA_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
[ "$(sw_vers -buildVersion)" = 25G450 ] || { echo "STOP: hay boot Tahoe truoc"; exit 1; }
[ ! -e "$ST/deployed.json" ] || { echo "STOP: da cai roi"; exit 1; }
tool() { "$PY" -I -B "$B/z690-port/snapshot_offline.py" "$@"; }

echo "1/4 Tat tu dong cap nhat macOS tren Golden Gate..."
M=$(diskutil info -plist $DATA | plutil -extract MountPoint raw -o - -)
case "$M" in "/Volumes/"*) ;; *) echo "STOP: o Data cua Golden Gate chua mount"; exit 1;; esac
P="$M/Library/Preferences/com.apple.SoftwareUpdate.plist"
[ -f "$P" ] && [ ! -L "$P" ] || { echo "STOP: khong thay file cai dat cap nhat"; exit 1; }
[ -e "$W/SoftwareUpdate.truoc-step7.plist" ] || cp "$P" "$W/SoftwareUpdate.truoc-step7.plist"
for k in AutomaticCheckEnabled AutomaticDownload AutomaticallyInstallMacOSUpdates ConfigDataInstall CriticalUpdateInstall; do
  plutil -replace $k -bool NO "$P"; done
chown root:wheel "$P"; chmod 644 "$P"; plutil -lint "$P"

echo "2/4 Chep bo thu vao /Users/Shared/gg-test..."
mkdir -p "$M/Users/Shared/gg-test"
for f in test.sh metal_test mps_test opencl_test; do cp "$W/ggtest/$f" "$M/Users/Shared/gg-test/$f"; done
chmod 755 "$M/Users/Shared/gg-test" "$M/Users/Shared/gg-test/"*; sync

trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
echo "3/4 Kiem tra (chua ghi he thong)..."
if [ -e "$ST/plan.json" ]; then tool --check --state "$ST" > "$W/check.log"
else tool --check --hao "$B/hao-patcher" --overlay "$W/overlay-2" --state "$ST" --inherit-state "$B/desktop-fix/state-1" \
  --fallback-uuid @LOCAL_UUID_6@ --fallback-xid 2698 > "$W/check.log"; fi
grep PASS "$W/check.log"
echo "4/4 Tao snapshot moi (vai phut)..."
tool --deploy --state "$ST" > "$W/deploy.log"; grep "PASS: deployed" "$W/deploy.log"
echo "XONG: Golden Gate se boot snapshot moi, ban cu XID 2698 van con."
