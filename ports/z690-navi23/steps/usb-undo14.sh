#!/bin/sh
# Puts back the USB config.plist from before SimpleBCM. No sudo. Changes only that file; the unused kext folder stays on the USB.
U=/Volumes/OCBACKUP; C=$U/EFI/OC/config.plist; B=$HOME/gg-hao-work/simplebcm/config.truoc-simplebcm.plist
[ "$(diskutil info $U 2>/dev/null | awk '/Volume UUID/{print $3}')" = "@USB_OCBACKUP_UUID@" ] || { echo "Khong thay USB OCBACKUP"; exit 1; }
[ "$(shasum -a 256 "$B" | cut -d' ' -f1)" = dc3bebcdaabbecb40b4f93ee5eeea586d8da9fc12c0f93bc4175c27c0038e6b3 ] || { echo "Ban sao luu khong dung, dung lai"; exit 1; }
[ "$(shasum -a 256 "$C" | cut -d' ' -f1)" = 0d0bd3c51f8afdcb17c1d82cfc56992b684f2a95e740297b82292a6bd959c184 ] || { echo "Config USB da doi sau buoc nay, dung lai"; exit 1; }
cp "$B" "$C" && sync && cmp "$B" "$C" && echo "OK: da tat SimpleBCM tren USB"
