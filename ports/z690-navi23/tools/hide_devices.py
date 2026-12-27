"""Golden Gate USB config: add e1000=0 and hide the I225-V, SATA and Kingston NVMe controllers."""
import plistlib,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:]); t=src.read_text(); old=plistlib.loads(t.encode())
HIDE=("PciRoot(0x0)/Pci(0x17,0x0)","PciRoot(0x0)/Pci(0x1C,0x2)/Pci(0x0,0x0)","PciRoot(0x0)/Pci(0x1D,0x4)/Pci(0x0,0x0)")
A="agdpmod=pikera -crypt_force_avx"; assert t.count(A)==1
t=t.replace(A,"agdpmod=pikera e1000=0 -crypt_force_avx")
i=t.index("<key>DeviceProperties</key>"); j=t.index("<key>PciRoot(0x0)/Pci(0x1,0x0)",i)
ls=t.rindex("\n",0,j)+1; ind=t[ls:j]; assert ind.strip()==""
new="".join(f"{ind}<key>{p}</key>\n{ind}<dict>\n{ind}\t<key>IOName</key>\n{ind}\t<string>#display</string>\n{ind}\t<key>class-code</key>\n{ind}\t<data>/wAAAA==</data>\n{ind}</dict>\n" for p in HIDE)
t=t[:ls]+new+t[ls:]; got=plistlib.loads(t.encode())
import copy; want=copy.deepcopy(old)
g="7C436110-AB2A-4BBB-A880-FE41995C9F82"; want["NVRAM"]["Add"][g]["boot-args"]=want["NVRAM"]["Add"][g]["boot-args"].replace(A,"agdpmod=pikera e1000=0 -crypt_force_avx")
for p in HIDE: assert p not in old["DeviceProperties"]["Add"]; want["DeviceProperties"]["Add"][p]={"IOName":"#display","class-code":b"\xff\0\0\0"}
assert got==want; dst.write_text(t); print("only intended changes:",len(HIDE),"devices + e1000=0")
