#!/usr/bin/env python3
"""Derive snapshot_offline.py: the HAO snapshot helper, run from Tahoe on the unbooted GoldenGate volume."""
import hashlib
from pathlib import Path
B = Path.home() / 'gg-hao-work'
src = (B / 'HAO-Graphics-Stacks/tools/snapshots/snapshot.py').read_text()
def sub(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a); src = src.replace(a, b)
start = src.index('def facts():'); end = src.index('def target(plan):')
src = src[:start] + '''GG_SYSTEM='@GG_SYSTEM_UUID@'

def facts():
    # Offline: identify GoldenGate by its fixed volume UUID instead of the running root.
    rows=[(c,v) for c in disk('apfs','list','-plist')['Containers'] for v in c['Volumes'] if v['APFSVolumeUUID']==GG_SYSTEM]
    require(len(rows)==1,'GoldenGate System volume not found');c,v=rows[0]
    require('System' in v.get('Roles',[]),'GoldenGate volume role differs')
    info=disk('info','-plist',v['DeviceIdentifier'])
    return {'system_uuid':v['APFSVolumeUUID'],'group_uuid':info['APFSVolumeGroupID'],
            'container_uuid':c['APFSContainerUUID'],'system_device':v['DeviceIdentifier']}

def offline(plan):
    require(disk('info','-plist','/').get('APFSVolumeGroupID')!=plan['target']['group_uuid'],'boot Tahoe first: GoldenGate must not be running')

def device_rows(device,temp,name):
    with mounted(device,temp/name) as m:return snapshots(m)

''' + src[end:]
sub("fallback=find_snapshot(snapshots('/'),", "fallback=find_snapshot(device_rows(t['system_device'],temp,'list'),")
sub('def new_plan(args):', 'def new_plan(args,temp):')
sub("require(disk('info','-plist','/').get('APFSVolumeGroupID')==plan['target']['group_uuid'],'deploy/check must run on the intended booted system')", 'offline(plan)')
sub("            current=inventory(Path('/'),plan['roots'],plan['files'])\n            same_outside(base,current,set(plan['overlay_paths']))\n", '')
sub("require(selected(snapshots('/'))['SnapshotUUID']==", "require(selected(device_rows(system,temp,'final'))['SnapshotUUID']==")
sub('def rollback(plan,state,temp):\n', 'def rollback(plan,state,temp):\n    offline(plan)\n')
# The setup needs the temporary directory, so build the plan inside it.
sub("            require(a.check,'first run --check with overlay and fallback arguments');plan=new_plan(a)",
    "            require(a.check,'first run --check with overlay and fallback arguments');plan=None")
sub("            if a.check:full_check(plan,state,Path(temp))", "            if plan is None:plan=new_plan(a,Path(temp))\n            if a.check:full_check(plan,state,Path(temp))")
out = B / 'z690-port/snapshot_offline.py'; out.write_text(src)
compile(src, str(out), 'exec'); print(out, hashlib.sha256(src.encode()).hexdigest())
