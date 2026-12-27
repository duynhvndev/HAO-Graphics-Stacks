#!/bin/sh
# Puts the previous CPUFriendDataProvider table back on the USB. No sudo. Changes only that file.
U=/Volumes/OCBACKUP; K=$U/EFI/OC/Kexts/CPUFriendDataProvider.kext/Contents/Info.plist; B=$HOME/gg-hao-work/cpufriend-fix/Info.truoc-step13.plist
[ "$(diskutil info $U 2>/dev/null | awk '/Volume UUID/{print $3}')" = "@USB_OCBACKUP_UUID@" ] || { echo "Khong thay USB OCBACKUP"; exit 1; }
[ "$(shasum -a 256 "$B" | cut -d' ' -f1)" = 5a484dfb6f5791bee3a704785d400a0ae24c5a53d17284697910741a0fd27685 ] || { echo "Ban sao luu khong dung, dung lai"; exit 1; }
cp "$B" "$K" && sync && cmp "$B" "$K" && echo "OK: da tra lai kext cu tren USB"
