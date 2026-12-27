"""Corrects the frequency table in a COPY of CPUFriendDataProvider: QoS limits stay inside the table, HWP stays off. Checks it with the 26B131 kernel's rules."""
import plistlib,struct,pathlib,sys
END=0xfffffffffffff; f=pathlib.Path(sys.argv[1])/'Contents/Info.plist'
cs=lambda b:b.split(b'\0')[0].decode()
def states(v):
    n=0
    while n<32 and struct.unpack_from('<I',v,4+0xb4*n+4)[0]: n+=1
    return n
def check(v):
    n=states(v); last=n-1; bad=[]
    if len(v)!=0x1df4: bad.append('size')
    if struct.unpack_from('<I',v)[0]!=2: bad.append('version')
    if not 0<n<32: bad.append('states')
    for i in range(32):
        b=4+0xb4*i; t=struct.unpack_from('<I',v,b+4)[0]
        if not 1<=t<=5:
            if t: bad.append(f'type {i}')
            break
        for j in range(16):
            o=b+0x14+10*j
            if struct.unpack_from('<Q',v,o)[0]==END: break
            if v[o+8]>i or v[o+8]>last or v[o+9]>100: bad.append(f'idle {i}/{j}')
        else: bad.append(f'unterminated {i}')
    for i in range(16):
        o=0x1684+0x53*i; q=cs(v[o:o+16])
        if q and not v[o+16]<=v[o+17]<=last: bad.append('qos '+q)
    return bad
def options(v):
    r=[]
    for i in range(16):
        o=0x1bb4+0x24*i; k=cs(v[o:o+16])
        if not k: break
        t=struct.unpack_from('<I',v,o+16)[0]; r.append((o,k,t,cs(v[o+20:o+36]) if t==1 else struct.unpack_from('<Q',v,o+20)[0]))
    return r
d=plistlib.loads(f.read_bytes()); key=next(iter(d['IOKitPersonalities'])); p=plistlib.loads(d['IOKitPersonalities'][key]['cf-frequency-data'])
vs=p['IOPlatformPowerProfile']['FrequencyVectors']; print('vectors',len(vs)); old=vs[0]; print('before:',check(old) or 'ACCEPT',options(old))
v=bytearray(old); last=states(old)-1
for i in range(16):
    o=0x1684+0x53*i
    if v[o] and v[o+17]>last: v[o+17]=last
for o,k,t,x in options(old):
    if k=='hwp': v[o+20:o+36]=b'off'.ljust(16,b'\0')
v=bytes(v); print('after: ',check(v) or 'ACCEPT',options(v)); print('bytes changed:',[(hex(i),a,b) for i,(a,b) in enumerate(zip(old,v)) if a!=b])
assert not check(v) and ('hwp','off') in [(k,x) for _,k,_,x in options(v)]
new={**p,'IOPlatformPowerProfile':{**p['IOPlatformPowerProfile'],'FrequencyVectors':[v]+vs[1:]}}
d['IOKitPersonalities'][key]['cf-frequency-data']=plistlib.dumps(new); f.write_bytes(plistlib.dumps(d))
r=plistlib.loads(plistlib.loads(f.read_bytes())['IOKitPersonalities'][key]['cf-frequency-data']); assert r==new; print('saved, read back equal')
