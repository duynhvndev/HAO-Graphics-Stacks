"""Do these kexts' libraries and undefined symbols exist in a BootKC? (read only)"""
import struct,sys,plistlib,subprocess,re
from pathlib import Path
def cmds(d,o):
    n=struct.unpack_from('<I',d,o+16)[0];p=o+32
    for _ in range(n):
        c,s=struct.unpack_from('<II',d,p);yield c,p,s;p+=s
def symtab(d,o):
    defs=set()
    for c,p,s in cmds(d,o):
        if c==2:
            so,ns,st,_=struct.unpack_from('<4I',d,p+8)
            for i in range(ns):
                x,t,sec,desc,v=struct.unpack_from('<IBBHQ',d,so+16*i)
                if t&0xe and t&1 and not t&0xe0:
                    e=d.index(b'\0',st+x);defs.add(d[st+x:e].decode('latin1'))
    return defs
kc=Path(sys.argv[1]).read_bytes();ent={};
for c,p,s in cmds(kc,0):
    if c==0x80000035:
        vm,fo,name=struct.unpack_from('<QQI',kc,p+8);e=kc.index(b'\0',p+name);ent[kc[p+name:e].decode()]=symtab(kc,fo)
print(len(ent),'entries; kernel symbols',len(ent['com.apple.kernel']))
allk=set().union(*ent.values());own=set()
def exe(k):
    i=plistlib.loads((k/'Contents/Info.plist').read_bytes());x=i.get('CFBundleExecutable');return i,(k/'Contents/MacOS'/x if x else None)
def nm(f,flag): return {l.split()[-1] for l in subprocess.run(['nm','-arch','x86_64',flag,f],capture_output=True,text=True).stdout.splitlines() if l.strip() and not l.endswith(':')}
ids=set(ent)
for k in map(Path,sys.argv[2:]):
    i,x=exe(k);ids.add(i['CFBundleIdentifier'])
    if x: own|=nm(x,'-gU')
for k in map(Path,sys.argv[2:]):
    i,x=exe(k);miss=[b for b in i.get('OSBundleLibraries',{}) if b not in ids]
    un=sorted(nm(x,'-u')-allk-own) if x else []
    print(k.name,'missing libs',miss,'missing symbols',len(un),un[:12])
