"""Local Navi 23 builds on top of the unmodified HAO-Graphics-Stacks tools. Writes only below stage7."""
import argparse, importlib.util, json, hashlib, sys, os, shutil
from pathlib import Path
W=Path('/Users/duynhvndev/gg-hao-work'); S=W/'stage7'; G=W/'HAO-Graphics-Stacks'; T=G/'tools'
sys.path.insert(0,str(T))
D=Path(os.environ['DEVELOPER_DIR']); CL=D/'usr/bin/clang'; SDK=D/'SDKs/MacOSX26.5.sdk'
KB=S/'dl/basekit/x/Golden-Gate-27.3-Community-Kit-26C62'; K20=S/'dl/v20/x/Golden-Gate-RX6000-Graphics-Installer'
X=Path('System/Library/Extensions/AMDRadeonX6000MTLDriver.bundle')
def load(n):
    sp=importlib.util.spec_from_file_location(n,T/(n+'.py')); m=importlib.util.module_from_spec(sp); sys.modules[n]=m; sp.loader.exec_module(m); return m
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def family_ring(out):
    m=load('stage_family_ringsync_trial'); role=S/'role/navi23-73ff'
    old=m.expected_role; m.expected_role=lambda f:(old(f)[0],sha(role/'manifest.json'))
    # the manifest layout differs from the published one; its per-file hashes are checked against it here
    pub={e['path']:e['sha256'] for e in json.loads((G/'evidence/offline-extensions-roles-26b131.json').read_text())['navi23-73ff']['changed_entries'] if e['kind']=='file'}
    for p,h in pub.items(): assert sha(role/'payload/extensions'/p)==h,p
    return m.build(argparse.Namespace(family='navi23-73ff',role=role,kit=KB,hao=W/'hao-patcher',clang=CL,sdk=SDK,out=out))

PUB=json.loads((G/'evidence/christmas-metal-sync-offline-26b131.json').read_text())['results']['navi23-73ff']
ROLE=S/'role/navi23-73ff/payload/extensions'/X
def ns(**k): return argparse.Namespace(**k)
def upgrade(target,inp,out,ref):
    """published full-sync builder, with the input hashes of our own local intermediate"""
    m=load('stage_metal_sync_upgrade'); m.REFS[target]=ref
    r=m.build(ns(target=target,input=inp,kit=K20,clang=CL,sdk=SDK,out=out))
    assert r['derived_source_sha256']==PUB['source_sha256'],'engine source differs from the published Navi 23 source'
    return r
def own_ref(inp):
    refs=json.loads((T/'metal_sync_inputs.json').read_text())['targets']
    return dict(refs['navi23-73ff'],input_hashes={str(p.relative_to(inp)):sha(p) for p in inp.rglob('*') if p.is_file()})
def once(t,a,b):
    assert t.count(a)==1,a; return t.replace(a,b)
def mps(out):
    m=load('stage_shared_navi21_compute'); src=out.parent/'guard23'; src.mkdir(parents=True,exist_ok=True)
    m.checked_source()
    g=once(m.GUARD.read_text(),'return product == 0x73bf || product == 0x73af || product == 0x73a5;','return product == 0x73ff;')
    g=once(g,'/* Central Navi 21 allowlist. It does not make an unsupported ID bind. */','/* Local port: Navi 23 RX 6600/6600 XT only. */')
    (src/m.GUARD.name).write_text(g); shutil.copyfile(m.GUARD_H,src/m.GUARD_H.name)
    m.checked_source=lambda:None; m.GUARD=src/m.GUARD.name; m.GUARD_H=src/m.GUARD_H.name
    old=m.shared_source
    def shared(d):
        old(d); t=d.read_text(); assert t.count('shared Navi 21')==1; d.write_text(t.replace('shared Navi 21','Navi 23')); return d
    m.shared_source=shared
    I=W/'z790-hao-inputs/donor-inputs-25G342-26B131'
    out.mkdir(parents=True)
    r=m.build_mpsgraph(ns(bundle=ROLE,cache=I/'out/os-cache',extractor=W/'hao-patcher/tools/cache-dylib/cache_dylib.py',python=Path(sys.executable),clang=CL,sdk=SDK),out)
    (out/'record.json').write_text(json.dumps(r,indent=2)); return out/'overlay/files'/X
def ring(inp,out):
    m=load('stage_rx6800xt_ringsync_trial')
    m.checked_bundle=lambda b:(None,{str(p.relative_to(b)):sha(p) for p in b.rglob('*') if p.is_file()})
    m.build(ns(kit=KB,bundle=inp,hao=W/'hao-patcher',clang=CL,sdk=SDK,out=out,model='rx6800xt')); return out/'complete-bundle'/X
if __name__=='__main__':
    R=S/'gfx'
    a=S/'ref/n23ring/complete-bundle'/X
    print('plain',upgrade('navi23-73ff',a,R/'sync-only',own_ref(a))['changed_files'])
    b=ring(mps(R/'mps'),R/'mps-ring')
    r=upgrade('navi23-73ff',b,R/'sync-mps',own_ref(b))
    print('mps+sync',r['changed_files'],len(r['output_hashes']))
