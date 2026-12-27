"""Does every symbol the new libraries import exist in Golden Gate's own x86_64h shared cache? (read only)"""
import struct,subprocess,sys,mmap
from pathlib import Path
base=Path(sys.argv[1]);files=[base]+sorted(p for p in base.parent.glob(base.name+'.*') if p.suffix[1:].isdigit())
maps=[];mm={}
for f in files:
    h=open(f,'rb');m=mmap.mmap(h.fileno(),0,access=mmap.ACCESS_READ);mm[f]=m
    off,n=struct.unpack_from('<II',m,16)
    for i in range(n):
        a,s,fo=struct.unpack_from('<QQQ',m,off+32*i);maps.append((a,s,fo,m))
def at(a):
    for s,l,fo,m in maps:
        if s<=a<s+l:return m,fo+a-s
    raise KeyError(hex(a))
def cs(m,o):return m[o:m.find(b'\0',o)].decode()
m0=mm[base];io,ic=struct.unpack_from('<II',m0,0x1c0)
if not ic:io,ic=struct.unpack_from('<II',m0,24)
def uleb(m,o):
    r=s=0
    while 1:
        b=m[o];o+=1;r|=(b&127)<<s;s+=7
        if b<128:return r,o
def exports(m,start):
    out=set();st=[(0,b'')]
    while st:
        n,p=st.pop();o=start+n;t,o=uleb(m,o)
        if t:out.add(p.decode('latin1'))
        o+=t;c=m[o];o+=1
        for _ in range(c):
            e=m.find(b'\0',o);q=p+m[o:e];k,o=uleb(m,e+1);st.append((k,q))
    return out
have={}
for i in range(ic):
    a,_,_,po,_=struct.unpack_from('<QQQII',m0,io+32*i);path=cs(m0,po)
    if not path.startswith('/usr/lib/'):continue
    m,o=at(a);n=struct.unpack_from('<I',m,o+16)[0];p=o+32;link=None;trie=None
    for _ in range(n):
        c,s=struct.unpack_from('<II',m,p)
        if c==0x19 and m[p+8:p+24].rstrip(b'\0')==b'__LINKEDIT':link=(struct.unpack_from('<Q',m,p+24)[0],struct.unpack_from('<Q',m,p+40)[0])
        if c==0x80000033:trie=struct.unpack_from('<II',m,p+8)
        if c in(0x22,0x80000022):trie=struct.unpack_from('<II',m,p+40)
        p+=s
    if trie and trie[1]:
        lm,lo=at(link[0]+trie[0]-link[1]);have[path]=exports(lm,lo)
allsym=set().union(*have.values());print(len(have),'libraries',len(allsym),'exports')
for f in sys.argv[2:]:
    u=[l.split()for l in subprocess.run(['nm','-um',f],capture_output=True,text=True).stdout.splitlines()]
    names=[(x[x.index('external')+1],'weak' in x) for x in u if 'external' in x and x[-1] not in('libhao)','libhao_identity)')]
    miss=[n for n in names if n[0] not in allsym]
    print(f.split('/')[-1],len(names),'imports, missing:',miss)
