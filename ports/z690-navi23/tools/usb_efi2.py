"""USB Golden Gate config, second change: USB buffer fix from HAO-X299 (2026-12-10) and English audio names. Writes OUT only."""
import plistlib,sys,hashlib,importlib.util,copy
from pathlib import Path
W=Path.home()/'gg-hao-work'; src,out=map(Path,sys.argv[1:]); raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest().startswith('959192d3c049dedc')
sp=importlib.util.spec_from_file_location('mk',W/'HAO-X299/tools/usb-host-buffer/make_candidate.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
drv=Path('/Volumes/macOS/System/Library/Extensions/IOUSBHostFamily.kext/Contents/MacOS/IOUSBHostFamily').read_bytes()
assert hashlib.sha256(drv).hexdigest()==m.EXPECTED_SHA256 and m.matches(drv)==[0x7C528,0x81F38]
c=plistlib.loads(raw); o=copy.deepcopy(c)
c['Kernel']['Patch'].append(dict(Arch='x86_64',Base='',Comment=m.COMMENT,Count=2,Enabled=True,Find=m.FIND,Identifier='com.apple.iokit.IOUSBHostFamily',Limit=0,Mask=m.MASK,MaxKernel='27.99.99',MinKernel='27.0.0',Replace=m.REPLACE,ReplaceMask=m.REPLACE_MASK,Skip=0))
v=c['NVRAM']['Add']['7C436110-AB2A-4BBB-A880-FE41995C9F82']; assert 'shda-lang' not in v['boot-args']; v['boot-args']+=' shda-lang=en'
out.write_bytes(plistlib.dumps(c,sort_keys=False)); n=plistlib.loads(out.read_bytes())
n['Kernel']['Patch'].pop(); n['NVRAM']['Add']['7C436110-AB2A-4BBB-A880-FE41995C9F82']['boot-args']=o['NVRAM']['Add']['7C436110-AB2A-4BBB-A880-FE41995C9F82']['boot-args']
assert n==o; print('only two changes; boot-args:',v['boot-args'])
