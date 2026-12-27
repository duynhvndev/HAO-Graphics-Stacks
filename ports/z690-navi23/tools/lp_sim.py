"""Plan the overlay with HAO's own journal code against the mounted read-only Golden Gate system. Writes nothing."""
import importlib.util,sys,json
from pathlib import Path
W=Path.home()/'gg-hao-work'
sp=importlib.util.spec_from_file_location('snap',W/'z690-port/snapshot_offline.py');s=importlib.util.module_from_spec(sp);sp.loader.exec_module(s)
src=W/'hao-patcher/tools/hao/src';o=W/'stage7/overlay-2'
plan={'hao_source':str(src),'hao_sha256':s.sha(src/'livepatch.py'),'overlays':[{'path':str(o),'manifest_sha256':s.sha(o/'manifest.json')}]}
lp,ov=s.load_lp(plan);root=Path('/Volumes/macOS')
for p in ov[0]['files']: s.userspace_path(p)
p=lp.plan(ov,root,'installer',lp.Attributes(root))
print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in p.items()}); print('new folders',p.get('mkdirs'))
paths=sorted(ov[0]['files']); print('containers',s.containers(paths))
prev=json.loads((W/'desktop-fix/state-1/plan.json').read_text())
plan['inherited_overlays']=prev.get('inherited_overlays',[])+[dict(r,keep=sorted(json.loads((Path(r['path'])/'manifest.json').read_text())['files'])) for r in prev['overlays']]
lp,ov=s.load_lp(plan)
r=lp.plan([x for x in ov if x.get('inherited')],root,'installer',lp.Attributes(root)); print('inherited still to write:',len(r['write']),len(r['attrs']))
q=lp.plan(ov,root,'installer',lp.Attributes(root)); print('combined write',len(q['write']),'attrs',len(q['attrs']),'same',len(q['same']))
new=json.loads((o/'manifest.json').read_text())['files']
for x in q['write']:
    if x['path'].endswith(('21acabfab6cc3ec9a3cf6d4d6b637f5a','5119c02feccd3c209858a2d9e725c718')): print({k:str(v)[:80] for k,v in x.items()}, new[x['path']]['sha256'][:12])
