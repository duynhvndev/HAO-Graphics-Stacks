"""New USB Golden Gate config: Ethernet + audio + sensors. Writes OUT only."""
import plistlib,sys,copy,hashlib
from pathlib import Path
src,out=map(Path,sys.argv[1:]); raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='b36b5dfcdc1ae481f320b486f73e2f07e3a38491719760102578e1f6729c8920'
c=plistlib.loads(raw); T=plistlib.loads(Path('/Volumes/EFI-MACDISK/EFI/OC/config.plist').read_bytes())
G='7C436110-AB2A-4BBB-A880-FE41995C9F82'
del c['DeviceProperties']['Add']['PciRoot(0x0)/Pci(0x1C,0x2)/Pci(0x0,0x0)']   # I225-V visible again
A=c['Kernel']['Add']; names=[k['BundlePath'] for k in A]
tahoe={k['BundlePath']:k for k in T['Kernel']['Add']}
def entry(n,**k): e=copy.deepcopy(tahoe[n]); e.update(Enabled=True,**k); assert n not in names; return e
D27=dict(MinKernel='27.0.0',MaxKernel='27.99.99')
smc=[entry('SMCProcessor.kext'),entry('SMCSuperIO.kext')]
rest=[entry('AppleALC.kext'),entry('SimpleHDA.kext',**D27),entry('AppleIntelI210Ethernet.kext'),entry('RestrictEvents.kext')]
i=names.index('VirtualSMC.kext')+1; A[i:i]=smc
j=[k['BundlePath'] for k in A].index('WhateverGreen.kext')+1; A[j:j]=rest
b=c['NVRAM']['Add'][G]['boot-args']; assert 'e1000=0' in b and 'alcid' not in b
c['NVRAM']['Add'][G]['boot-args']=b+' alcid=11 revpatch=cpuname'
assert c['Kernel']['Quirks']['DisableLinkeditJettison'] is True
out.write_bytes(plistlib.dumps(c,sort_keys=False))
print([k['BundlePath'] for k in A]); print(c['NVRAM']['Add'][G]['boot-args']); print(list(c['DeviceProperties']['Add']))
print({k:c['Kernel']['Quirks'][k] for k in('DisableLinkeditJettison','DisableIoMapper','PanicNoKextDump')})
