#!/bin/sh
# Only the Dock hover test, about 10 seconds. No sudo, changes no setting.
H=$(cd "$(dirname "$0")" && pwd); O=/Users/Shared/gg-ui-results/$(sw_vers -buildVersion)-$(date +%m%d-%H%M%S)-dock; mkdir -p "$O" || exit 1
echo "Bo tay khoi chuot khoang 10 giay."; sleep 2; "$H/uiperf" all "$O" dock | tee "$O/ui.txt"; echo "XONG: $O"
