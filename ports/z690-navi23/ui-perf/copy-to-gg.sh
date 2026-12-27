#!/bin/sh
# Copies the test tool to Golden Gate's shared folder. Run in Tahoe, no sudo. Undo: delete that one folder.
H=$(cd "$(dirname "$0")" && pwd); V="/Volumes/macOS - Data"
[ "$(diskutil info "$V" 2>/dev/null | awk '/Volume UUID/{print $3}')" = @GG_DATA_UUID@ ] || { echo "Khong thay o du lieu Golden Gate"; exit 1; }
D="$V/Users/Shared/gg-ui"; mkdir -p "$D" && cp "$H/uiperf" "$H/run.sh" "$H/dock.sh" "$H/cpu_test" "$D/" && chmod 755 "$D"/* || exit 1
for f in uiperf run.sh dock.sh cpu_test; do cmp "$H/$f" "$D/$f" || exit 1; done; echo "OK: trong Golden Gate chay  sh /Users/Shared/gg-ui/run.sh"
