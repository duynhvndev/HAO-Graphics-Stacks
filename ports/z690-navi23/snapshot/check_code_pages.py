"""List code pages whose bytes do not match the hash in the file's own code directory (read-only)."""
import hashlib,struct,sys
def slices(d):
    if d[:4] in (b"\xca\xfe\xba\xbe",):
        for i in range(struct.unpack_from(">I",d,4)[0]):
            c,s,o,n,_=struct.unpack_from(">5I",d,8+20*i); yield c,o,n
    else: yield struct.unpack_from("<I",d,4)[0],0,len(d)
for p in sys.argv[1:]:
    d=open(p,"rb").read()
    for cpu,o,n in slices(d):
        m=d[o:o+n]; nc=struct.unpack_from("<I",m,16)[0]; q=32; sig=None
        for _ in range(nc):
            c,s=struct.unpack_from("<II",m,q)
            if c==0x1d: sig=struct.unpack_from("<II",m,q+8)
            q+=s
        if not sig: print(p,hex(cpu),"unsigned"); continue
        b=m[sig[0]:sig[0]+sig[1]]; cnt=struct.unpack_from(">I",b,8)[0]
        for i in range(cnt):
            t,x=struct.unpack_from(">II",b,12+8*i)
            if struct.unpack_from(">I",b,x)[0]!=0xfade0c02: continue
            cd=b[x:]; ho,_,ns,nk,lim=struct.unpack_from(">5I",cd,16); hs,ht,_,pg=cd[36:40]; page=1<<pg if pg else lim
            f={1:hashlib.sha1,2:hashlib.sha256,3:hashlib.sha256,4:hashlib.sha384}[ht]
            bad=[hex(k*page) for k in range(nk) if f(m[k*page:min((k+1)*page,lim)]).digest()[:hs]!=cd[ho+k*hs:ho+(k+1)*hs]]
            print(p.split("/")[-1],hex(cpu),"slice off",hex(o),"pages",nk,"size",page,"flags",hex(struct.unpack_from(">I",cd,12)[0]),"BAD:",bad or "none")
