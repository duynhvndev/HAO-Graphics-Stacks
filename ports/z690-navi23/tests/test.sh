#!/bin/sh
# Golden Gate: build all HAO translation caches, then test graphics, network and sound. Changes no setting.
#   sudo sh /Users/Shared/gg-test/test.sh
[ "$(id -u)" = 0 ] || { echo "Hay chay: sudo sh $0"; exit 1; }
case "$(sw_vers -buildVersion)" in 26B131) ;; *) echo "Script nay chi danh cho Golden Gate 26B131"; exit 1;; esac
H=$(cd "$(dirname "$0")" && pwd); O="$H/ketqua-$(date +%H%M%S)"; mkdir -p "$O"; U=${SUDO_USER:-root}
# every command gets at most 60 s, so one stuck tool cannot stop the script
run() { n=$1; shift; ( "$@" ) > "$O/$n.txt" 2>&1 & p=$!; i=0
  while kill -0 $p 2>/dev/null && [ $i -lt 60 ]; do sleep 1; i=$((i+1)); done
  if kill -0 $p 2>/dev/null; then kill -9 $p; echo "QUA 60 GIAY" >> "$O/$n.txt"; echo "  $n: qua 60 giay"; else wait $p; r=$?; echo "exit $r" >> "$O/$n.txt"; echo "  $n: exit $r"; fi; }
info() {
  run "$1-uptime" uptime; run "$1-top" top -l 2 -n 25 -o cpu -stats pid,command,cpu,mem
  run "$1-ps" ps -axo pid,ppid,pcpu,etime,comm; }
echo "1/4 Thong tin may"
info truoc
run boot sh -c 'sw_vers; sysctl kern.bootargs hw.activecpu machdep.cpu.brand_string kern.boottime; diskutil info / | grep -i snapshot'
run kext sh -c 'kmutil showloaded 2>/dev/null | grep -viE "com.apple.(kpi|iokit)"'
run mang sh -c 'ifconfig -a; networksetup -listallhardwareports; netstat -rn -f inet | head -20; ping -c 4 -t 8 1.1.1.1; ping -c 2 -t 8 apple.com'
run i225 ioreg -w0 -rc AppleIntelI210Ethernet -l
run amthanh system_profiler SPAudioDataType
run hdef sh -c 'ioreg -w0 -rn HDEF -l | head -120'
run gpu system_profiler SPDisplaysDataType
run hao_file sh -c 'ls /usr/lib/hao/if | wc -l; shasum -a 256 /System/Library/Extensions/AMDRadeonX6000MTLDriver.bundle/Contents/MacOS/* /System/Library/Extensions/AMDRadeonX6000MTLDriver.bundle/Contents/Frameworks/*'
echo "2/4 Dich san chuong trinh (lau nhat; may nong va cham trong luc nay la binh thuong)"
/usr/libexec/hao --aot 2>&1 | tee "$O/aot.txt" | awk '/\[[0-9]+\/[0-9]+\]/ {n++; if (n%40==0) print "   " $2} /programs cached/ {print "   " $0}'
echo "3/4 Thu do hoa"
run metal sudo -u "$U" "$H/metal_test"
run mpsgraph sudo -u "$U" "$H/mps_test"
run opencl sudo -u "$U" "$H/opencl_test"
run dongbo sh -c '/usr/bin/log show --last 6h --style compact --predicate "eventMessage CONTAINS \"hao-v20\"" | tail -20'
echo "4/4 Thong tin sau khi dich"
info sau
run loi sh -c 'ls -lt /Library/Logs/DiagnosticReports "/Users/'"$U"'/Library/Logs/DiagnosticReports" | head -80'
chown -R "$U" "$O"; sync
echo "XONG. Ket qua o $O"
