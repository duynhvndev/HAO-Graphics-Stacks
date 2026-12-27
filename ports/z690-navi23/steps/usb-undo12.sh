#!/bin/sh
# Golden Gate USB: go back to the config before step 12 (no CPUFriend). Run in Tahoe with OCBACKUP plugged in; no sudo needed.
set -eu
U=/Volumes/OCBACKUP/EFI/OC
[ -f "$U/config-truoc-step12.plist" ] || { echo "STOP: khong thay USB OCBACKUP hoac ban sao luu"; exit 1; }
cp -X "$U/config-truoc-step12.plist" "$U/config.plist"; sync
cmp "$U/config-truoc-step12.plist" "$U/config.plist" && echo "XONG: USB da ve cau hinh truoc step12."
