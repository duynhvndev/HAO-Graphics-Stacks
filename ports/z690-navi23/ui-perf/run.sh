#!/bin/sh
# Measures everyday actions on Tahoe or Golden Gate. No sudo. Changes no system setting; uses only its own files in /tmp/gg-uiperf.
H=$(cd "$(dirname "$0")" && pwd)
B=$(sw_vers -buildVersion); O=/Users/Shared/gg-ui-results/$B-$(date +%m%d-%H%M%S)${1:+-$1}; mkdir -p "$O" || exit 1
"$H/uiperf" check "$O" ask; R=$?
if [ $R = 4 ]; then echo "Chua co Screen Recording: se khong do duoc hinh, do giat, Dock va cuon."; printf "Go 'tiep' de van do, hoac Enter de dung va bat quyen: "; read -r A; [ "$A" = tiep ] && R=0; fi
if [ $R != 0 ]; then
  echo; echo "Bat Terminal trong System Settings > Privacy & Security: Accessibility va Screen Recording."
  echo "Thoat han Terminal (Cmd-Q), mo lai, roi chay lai lenh nay."; exit 3
fi
if pgrep -f "libexec/hao --aot" >/dev/null; then echo; echo "HAO van dang tao bo dem (chay nen). Doi toi khi xong thi so do moi dung; se tu chay tiep."; while pgrep -f "libexec/hao --aot" >/dev/null; do sleep 5; done; fi
echo; echo "Se tu dieu khien chuot khoang 5 phut. Hay dong Safari, Calculator, System Settings, TextEdit truoc."
echo "DUNG NGAY: lac manh chuot. Nhan Enter de bat dau."; read -r _
{ sw_vers; uptime; sysctl -n machdep.cpu.brand_string hw.model kern.boottime; sysctl hw.physicalcpu hw.logicalcpu
  system_profiler SPDisplaysDataType | grep -E "Chipset|Resolution|UI Looks|Metal"
  [ -f /usr/lib/hao/libhao.dylib ] && { shasum -a 256 /usr/lib/hao/libhao.dylib; /bin/ls /private/var/db/hao 2>/dev/null | grep -c aot; }
  defaults read com.apple.WindowManager 2>/dev/null | grep -i tiling; sysctl machdep.xcpm 2>/dev/null
  ps -Ao pid,pcpu,rss,comm -r | head -15; } > "$O/may.txt" 2>&1
S=$(date "+%Y-%m-%d %H:%M:%S")
"$H/cpu_test" > "$O/cpu.txt" 2>&1; tail -3 "$O/cpu.txt"
"$H/uiperf" all "$O"
# where the processor time goes while Control Center is opened again and again
"$H/uiperf" load "$O/load" & L=$!; sleep 4
for p in ControlCenter MenuBarAgent; do P=$(pgrep -x "$p" | head -1); [ -n "$P" ] && sample "$P" 8 -file "$O/sample-$p.txt" >/dev/null 2>&1 & done
# what holds a window back while it is dragged: only the native control steps, with WindowManager sampled meanwhile
top -l 6 -s 3 -o cpu -n 15 -stats pid,command,cpu,threads,csw > "$O/top.txt" 2>&1
wait "$L"; wait
mkdir -p "$O/keo"; "$H/uiperf" all "$O/keo" "doi chung" > "$O/keo/ui.log" 2>&1 & K=$!; sleep 1
P=$(pgrep -x WindowManager | head -1); [ -n "$P" ] && sample "$P" 14 -file "$O/keo/sample-WindowManager.txt" >/dev/null 2>&1
wait "$K"; "$H/cpu_test" > "$O/cpu-cuoi.txt" 2>&1
log show --start "$S" --style compact --info --predicate 'subsystem == "gg.uiperf" OR subsystem BEGINSWITH "com.apple.controlcenter" OR subsystem BEGINSWITH "com.apple.menubar"' > "$O/log.txt" 2>&1
echo; echo "XONG: $O"
