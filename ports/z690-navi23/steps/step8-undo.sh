#!/bin/sh
# Undo step 8: select the previous snapshot XID 3347 again. Run in Tahoe.
set -eu
B=/Users/duynhvndev/gg-hao-work; SYS=@GG_SYSTEM_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14 -I -B "$B/z690-port/snapshot_offline.py" --rollback --state "$B/stage7/state-2"
echo "XONG: da quay ve snapshot cu XID 3347."
