#!/bin/sh
# Golden Gate only. Adds four new small files on the GoldenGate Data volume; overwrites nothing:
#   private/etc/fstab                      do not auto-mount EFI-MACDISK and OCBACKUP
#   Library/Preferences/FeatureFlags/Domain/{FSKit,DiskArbitration}.plist and
#   Library/Preferences/SystemConfiguration/com.apple.DiskArbitration.diskarbitrationd.plist
#                                          mount FAT with Apple's kernel driver (X299 and Z790 setting)
set -eu
write_files() { # $1 = root of the Data volume
  P="$1/Library/Preferences"; FF="$P/FeatureFlags/Domain"
  A="$1/private/etc/fstab"; B="$FF/FSKit.plist"; C="$FF/DiskArbitration.plist"
  D="$P/SystemConfiguration/com.apple.DiskArbitration.diskarbitrationd.plist"
  for x in "$1/private/etc" "$P/SystemConfiguration"; do
    [ -d "$x" ] && [ ! -L "$x" ] || { echo "Thu muc la, dung lai: $x"; exit 1; }; done
  for x in "$A" "$B" "$C" "$D"; do
    [ ! -e "$x" ] && [ ! -L "$x" ] || { echo "Da co file, khong ghi de: $x"; exit 1; }; done
  umask 022; mkdir -p "$FF"
  printf '%s\n' "UUID=@LOCAL_UUID_4@ none msdos ro,noauto 0 0" \
                "UUID=@USB_OCBACKUP_UUID@ none msdos ro,noauto 0 0" > "$A"
  H='<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict>'
  echo "$H<key>msdosUseFSKitModule</key><dict><key>Enabled</key><false/></dict></dict></plist>" > "$B"
  echo "$H<key>FSKitModulesProbe</key><dict><key>Enabled</key><false/></dict></dict></plist>" > "$C"
  echo "$H<key>DAMountMethod</key><string>kext</string></dict></plist>" > "$D"
  chmod 644 "$A" "$B" "$C" "$D"
  if [ "$(id -u)" = 0 ]; then /usr/sbin/chown root:wheel "$A" "$B" "$C" "$D" "$P/FeatureFlags" "$FF"; fi
  /usr/bin/plutil -lint "$B" "$C" "$D"; cat "$A"; /bin/sync; echo "XONG: da ghi 4 file moi"
}
if [ "${1:-}" = --test ]; then write_files "$2"; exit 0; fi
[ "$(id -u)" = 0 ] || { echo "Chay bang sudo"; exit 1; }
U=@GG_DATA_UUID@
val() { /usr/sbin/diskutil info -plist "$1" | /usr/bin/plutil -extract "$2" raw -o - -; }
S=$(val "$(val $U APFSContainerReference)" APFSPhysicalStores.0.APFSPhysicalStore)
[ "$(val "$S" DiskUUID)" = @GG_PARTITION_UUID@ ] || { echo "Khong dung phan vung GoldenGate, dung lai"; exit 1; }
M=$(val $U MountPoint)
case "$M" in /Volumes/*) ;; *) echo "GoldenGate chua mount trong Tahoe, dung lai: $M"; exit 1;; esac
write_files "$M"
