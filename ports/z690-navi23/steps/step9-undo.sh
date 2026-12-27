#!/bin/sh
# Undo step 9: select snapshot XID 4543 again and restore Golden Gate's previous fstab. Run in Tahoe.
set -eu
B=/Users/duynhvndev/gg-hao-work; W=$B/stage7
SYS=@GG_SYSTEM_UUID@; DATA=@GG_DATA_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
[ "$(sw_vers -buildVersion)" = 25G450 ] || { echo "STOP: hay boot Tahoe truoc"; exit 1; }
trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14 -I -B "$B/z690-port/snapshot_offline.py" --rollback --state "$W/state-3"
diskutil info $DATA | grep -q 'Mounted: *Yes' || diskutil mount $DATA
M=$(diskutil info -plist $DATA | plutil -extract MountPoint raw -o - -)
case "$M" in /Volumes/*) ;; *) echo "STOP: sai vi tri Golden Gate: $M"; exit 1;; esac
[ ! -f "$W/fstab.truoc-step9" ] || cp -p "$W/fstab.truoc-step9" "$M/private/etc/fstab"
echo "XONG: da quay ve snapshot cu XID 4543."
