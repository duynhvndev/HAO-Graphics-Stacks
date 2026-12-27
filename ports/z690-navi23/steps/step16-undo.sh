#!/bin/sh
# Undo step 16: Golden Gate boots snapshot XID 12831 (the one of step 15) again. Run in Tahoe.
set -eu
B=/Users/duynhvndev/gg-hao-work
SYS=@GG_SYSTEM_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
[ "$(sw_vers -buildVersion)" = 25G450 ] || { echo "STOP: hay boot Tahoe truoc"; exit 1; }
trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14 -I -B "$B/z690-port/snapshot_offline.py" --rollback --state "$B/stage7/state-6"
sync
echo "XONG: da quay ve snapshot cu XID 12831."
