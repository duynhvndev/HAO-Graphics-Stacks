import sys, json, hashlib
from pathlib import Path
src=open('/Users/duynhvndev/gg-hao-work/z690-port/prove_signature_padding.py').read()
sys.argv=['x',sys.argv[1],sys.argv[2]]
g={'__name__':'__main__'}
try: exec(compile(src,'prover','exec'),g)
except SystemExit as e: assert not e.code
n=0
for k,(b,_) in g['fixed'].items():
    assert hashlib.sha256(b).hexdigest()==g['PUB'][k]['sha256'],k
    p=g['P']/k; m=p.stat().st_mode; p.chmod(0o644); p.write_bytes(b); p.chmod(m); n+=1
print('rewrote',n,'files to published bytes in', g['ROLE'])

# manifest: same document with the published hashes and sizes
m=g['ROLE']/'manifest.json'; t=m.read_text(); d=json.loads(t)
for r in d['entries']:
    if r['path'] in g['fixed']:
        r['sha256']=g['PUB'][r['path']]['sha256']
        if 'size' in r: r['size']=g['PUB'][r['path']]['size']
want='9a8f095ab5e9de93972008b7677580691a39399e38586ea2458ae2abf5cec8a3'
for kw in ({'indent':2},{'indent':2,'sort_keys':True},{'indent':1},{'indent':1,'sort_keys':True}):
    for e in ('\n',''):
        x=json.dumps(d,**kw)+e
        if hashlib.sha256(x.encode()).hexdigest()==want: m.write_text(x); print('manifest = published'); raise SystemExit
print('manifest NOT equal')
