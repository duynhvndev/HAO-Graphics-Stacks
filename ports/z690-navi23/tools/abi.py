"""Compare vtable layout and declared class sizes of network classes in two BootKCs."""
import sys,struct
from pathlib import Path
import importlib.util
def load(p,want):
    d=Path(p).read_bytes();segs=[];ents={}
    def cm(o):
        n=struct.unpack_from('<I',d,o+16)[0];q=o+32
        for _ in range(n):
            c,s=struct.unpack_from('<II',d,q);yield c,q;q+=s
    for c,q in cm(0):
        if c==0x19: vm,vs,fo,fs=struct.unpack_from('<4Q',d,q+24);segs.append((vm,vs,fo,fs))
        if c==0x80000035:
            vm,fo,nm=struct.unpack_from('<QQI',d,q+8);e=d.index(b'\0',q+nm);ents[d[q+nm:e].decode()]=fo
    a2n={};n2a={}
    for name,fo in ents.items():
        for c,q in cm(fo):
            if c==2:
                so,ns,st,_=struct.unpack_from('<4I',d,q+8)
                for i in range(ns):
                    x,t,sec,ds,v=struct.unpack_from('<IBBHQ',d,so+16*i)
                    if t&0xe and not t&0xe0:
                        e=d.index(b'\0',st+x);s=d[st+x:e].decode('latin1');n2a.setdefault(s,v);a2n.setdefault(v,s)
    base=min(s[0] for s in segs if s[0])
    def off(v):
        for vm,vs,fo,fs in segs:
            if vm<=v<vm+fs:return fo+v-vm
    def vt(cls):
        v=n2a.get('__ZTV%d%s'%(len(cls),cls))
        if not v:return None
        o=off(v)+16;r=[]
        while True:
            raw=struct.unpack_from('<Q',d,o)[0]
            if raw==0:break
            r.append(a2n.get(base+(raw&0x3fffffff),a2n.get(raw,'?')));o+=8
            if len(r)>900:break
        return r
    return n2a,vt,d,off,ents
A=load(sys.argv[1],0);B=load(sys.argv[2],0)
for c in sys.argv[3:]:
    x,y=A[1](c),B[1](c)
    if x is None or y is None: print(c,'absent',x is None,y is None);continue
    df=[(i,p,q) for i,(p,q) in enumerate(zip(x,y)) if p!=q]
    print(c,'slots',len(x),len(y),'different',len(df),df[:6])
    # size argument in the metaclass constructor: mov ecx, imm32 (b9) near the call in __ZN..9MetaClassC1Ev
    for n,Z in(('tahoe',A),('gg',B)):
        v=Z[0].get('__ZN%d%s9MetaClassC2Ev'%(len(c),c)) or Z[0].get('__ZN%d%s9MetaClassC1Ev'%(len(c),c))
        o=Z[3](v) if v else None
        if o: b=Z[2][o:o+80];i=b.find(b'\xb9');print('   ',n,'class size',struct.unpack_from('<I',b,i+1)[0] if i>=0 else '?')
