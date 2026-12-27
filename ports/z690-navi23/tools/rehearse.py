import importlib.util,sys,types,time
from pathlib import Path
B=Path.home()/'gg-hao-work'
s=importlib.util.spec_from_file_location('s',B/'z690-port/snapshot_offline.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.write_prerequisites.__globals__['os']
f=m.facts();print(f)
a=types.SimpleNamespace(hao=B/'hao-patcher',overlay=[B/'desktop-fix/overlay-1'],fallback_uuid='@LOCAL_UUID_5@',fallback_xid=419,expected_build='26B131',inherit_state=None,preserve_dir=[])
p=m.new_plan(a,Path('/private/tmp'));print('target',m.target(p));m.offline(p)
print('roots',p['roots']);print('files',p['files']);print('sig',p['signature_roots'])
r=Path('/Volumes/macOS');t=time.time();inv=m.inventory(r,p['roots'],p['files']);print('inventory',len(inv),round(time.time()-t),'s')
lp,o=m.load_lp(p);q=lp.plan(o,r,'installer',lp.Attributes(r));print('write',[w['path'] for w in q['write']],'attrs',q['attrs'],'recovery',q['needs_recovery'])
base=[x for x in m.containers(p['overlay_paths']) if m.executable_present(r,x)]+[x for x in p['signature_roots'] if (r/x).is_file()]
print('baseline signatures',base);m.strict(r,base)
ov=B/'desktop-fix/overlay-1/files';m.strict(ov,[x for x in p['signature_roots'] if (ov/x).is_file()]);print('overlay signatures OK')
