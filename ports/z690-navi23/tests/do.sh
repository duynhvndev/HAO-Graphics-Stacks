#!/bin/sh
# Golden Gate: display HDR state and CPU core test. Changes no setting; needs no sudo.
H=$(cd "$(dirname "$0")" && pwd); O=/Users/Shared/ketqua-do-$(date +%H%M%S).txt
{ sw_vers -buildVersion; uptime; "$H/man_hinh"; "$H/cpu_test"; sysctl hw.activecpu hw.physicalcpu hw.nperflevels; } 2>&1 | tee "$O"
echo "XONG: $O"
