#!/bin/sh
# Run in Tahoe. Only copies 3 new test files to Golden Gate's /Users/Shared/gg-test. No system file, no EFI, no setting.
set -eu
S=/Users/duynhvndev/gg-hao-work/stage7/cpu; DATA=@GG_DATA_UUID@
[ "$(id -u)" = 0 ] || { echo "STOP: chay bang sudo"; exit 1; }
[ "$(sw_vers -buildVersion)" = 25G450 ] || { echo "STOP: hay boot Tahoe truoc"; exit 1; }
diskutil info $DATA | grep -q 'Mounted: *Yes' || diskutil mount $DATA
M=$(diskutil info -plist $DATA | plutil -extract MountPoint raw -o - -)
case "$M" in /Volumes/*) ;; *) echo "STOP: sai vi tri Golden Gate: $M"; exit 1;; esac
T="$M/Users/Shared/gg-test"; [ -d "$T" ] && [ ! -L "$T" ] || { echo "STOP: khong thay gg-test"; exit 1; }
install -o root -g wheel -m 755 "$S/cpu_test" "$S/man_hinh" "$S/do.sh" "$T/"
for f in cpu_test man_hinh do.sh; do cmp "$S/$f" "$T/$f"; done; sync
echo "XONG: da chep 3 file do vao Golden Gate"
