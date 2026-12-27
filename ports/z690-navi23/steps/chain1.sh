#!/bin/sh
set -eu
W=$HOME/gg-hao-work; H=$W/hao-patcher; P=$W/z690-firstboot; I=$W/z790-hao-inputs; L=$W/logs
export DEVELOPER_DIR=/Library/Developer/CommandLineTools Z790_SCRATCH=$W
umask 022
IPSW=$W/downloads/UniversalMac_27.2.1_26B131_Restore.ipsw
while kill -0 2606 2>/dev/null; do sleep 5; done
size=$(stat -f %z "$IPSW"); [ "$size" = 25595954706 ] || { echo "STOP: IPSW incomplete: $size"; exit 1; }
echo "233e85a09887579d47d0b195e7db72be7f204261059c6946f719acf6b300814f  $IPSW" | shasum -a 256 -c - || { echo "STOP: IPSW hash"; exit 1; }
echo "$(date) IPSW hash OK; extracting userspace"
cd $H
python3.14 -I patches/golden-gate-userspace/build/make --ipsw "$IPSW" --board j293ap \
  --ipsw-tool $H/store/inputs/ipsw-tool-3.1.737/ipsw_3.1.737_macOS_universal.tar.gz --out $I/golden-gate-userspace-26B131 > $L/userspace.log 2>&1 || { tail -20 $L/userspace.log; echo "STOP: userspace"; exit 1; }
echo "$(date) userspace done; registering kernel"
python3.14 -I $P/register_userspace_and_kernel.py --hao $H --scratch $W > $L/register.log 2>&1 || { tail -20 $L/register.log; echo "STOP: register"; exit 1; }
tail -4 $L/register.log
echo "$(date) producing Tahoe donors"
python3.14 -I $P/produce_tahoe_donors.py --work $W --scratch $W --installer $W/downloads/InstallAssistant-26.7.3-25G342.pkg > $L/donors.log 2>&1 || { grep -E "Verified|Stopped|mismatch|STOP" $L/donors.log; tail -20 $L/donors.log; echo "STOP: donors (see log)"; exit 1; }
grep -E "Verified|mismatch" $L/donors.log; echo "$(date) CHAIN1 COMPLETE"
