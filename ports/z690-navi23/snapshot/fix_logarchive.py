"""Rewrite a copied log archive's Info.plist so its time references name the boot in its timesync file."""
import plistlib,struct,sys,uuid
from pathlib import Path
a=Path(sys.argv[1]); boots=[]
for f in sorted((a/"timesync").glob("*.timesync")):
    d=f.read_bytes(); q=0
    while q+4<=len(d):
        if d[q:q+2]==b"\xb0\xbb":
            size=struct.unpack_from("<H",d,q+2)[0]; boots.append([str(uuid.UUID(bytes=d[q+8:q+24])).upper(),struct.unpack_from("<q",d,q+32)[0],[]]); q+=size
        elif d[q:q+2]==b"Ts":
            boots[-1][2].append(struct.unpack_from("<Qq",d,q+8)); q+=32
        else: raise SystemExit(f"unknown record at {q}: {d[q:q+8].hex()}")
for b in boots: print(b[0],b[1],len(b[2]),b[2][-1:] )
u,w,r=boots[-1]; p=plistlib.loads((a/"Info.plist").read_bytes())
s={"ContinuousTime":0,"UUID":u,"WallTime":w}
p={k:({"OldestTimeRef":dict(s)} if k.endswith("Metadata") else v) for k,v in p.items()}
p["EndTimeRef"]={"ContinuousTime":1200*10**9,"UUID":u,"WallTime":w+1200*10**9}
(a/"Info.plist").write_bytes(plistlib.dumps(p))
