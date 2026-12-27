"""Join Control Center interfaces + Navi 23 full sync/MPSGraph + OpenCL into stage7/overlay-2."""
import hashlib,json,shutil
from pathlib import Path
W=Path.home()/'gg-hao-work'; S=W/'stage7'; out=S/'overlay-2'
assert not out.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest(); files={}
def add(rel,src,mode,flags):
    assert rel not in files,rel
    d=out/'files'/rel; d.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,d); d.chmod(int(mode,8))
    files[rel]={'sha256':sha(d),'mode':mode,'owner':'root:wheel','flags':flags}
for p in sorted((S/'cc/if').iterdir()): add('usr/lib/hao/if/'+p.name,p,'0644',[])
n=len(files)
X='System/Library/Extensions/AMDRadeonX6000MTLDriver.bundle'; B=S/'gfx/sync-mps/complete-bundle'/X
for r,m in(('Contents/MacOS/AMDRadeonX6000MTLDriver','0755'),('Contents/Frameworks/libHAORingSync.dylib','0755'),
           ('Contents/Frameworks/libHAOMPSGraphHeap.dylib','0755'),('Contents/_CodeSignature/CodeResources','0644')): add(X+'/'+r,B/r,m,['restricted'])
o=S/'gfx/opencl-2/overlay'; m=json.loads((S.parent/'HAO-Graphics-Stacks/opencl-mpsgraph/rx6800xt-opencl-manifest.json').read_text())['files']
for r,v in m.items(): add(r,o/'files'/r,v['mode'],v['flags'])
(out/'manifest.json').write_text(json.dumps({'format':1,'pack':'z690-navi23-full-2','phase':'live-capable','files':files},indent=2)+'\n')
print(n,'interfaces +',len(files)-n,'graphics files; manifest',sha(out/'manifest.json'))
G=Path('/Volumes/macOS'); new=ch=same=0
for r in files:
    g=G/r
    if not g.exists(): new+=1
    elif sha(g)==files[r]['sha256']: same+=1
    else: ch+=1; 
    if g.exists() and sha(g)!=files[r]['sha256'] and not r.startswith('usr/lib/hao/if'): print('  replaces',r)
print('against mounted GG system: new',new,'changed',ch,'same',same)
# the other bundle files must already be on GG with the bytes the seal expects
for p in sorted(B.rglob('*')):
    r=X+'/'+str(p.relative_to(B))
    if p.is_file() and r not in files: assert sha(G/r)==sha(p),r
print('remaining bundle files on GG match the seal')
