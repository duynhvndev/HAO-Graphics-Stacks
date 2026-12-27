#!/bin/sh
# Undo step 6: select the original snapshot XID 419 again. Run in Tahoe.
set -eu
B=/Users/duynhvndev/gg-hao-work; SYS=@GG_SYSTEM_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
trap 'diskutil mount readOnly $SYS >/dev/null 2>&1 || true' EXIT
! diskutil info $SYS | grep -q 'Mounted: *Yes' || diskutil unmount $SYS
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14 -I -B "$B/z690-port/snapshot_offline.py" --rollback --state "$B/desktop-fix/state-1"
echo "XONG: da quay ve snapshot cu XID 419."
