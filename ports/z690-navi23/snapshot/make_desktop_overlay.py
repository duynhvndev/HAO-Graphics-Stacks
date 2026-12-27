#!/usr/bin/env python3
"""Join the Dock/Option/Foundation units, Tahoe icon agent and Navi 23 RenderBox into one overlay."""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path
W = Path.home() / 'gg-hao-work/desktop-fix'
AGENT = 'System/Library/CoreServices/iconservicesagent'
AGENT_SHA = '37c5d47c9d67a09f9892cdd3af3e6276fca2d95bf87300552b1cbfaabf0996d6'  # Tahoe 25G450
out = Path(sys.argv[1])
if out.exists(): sys.exit('output exists')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
files = {}
for part in (W / 'desk-units', W / 'rb2-status/overlay'):
    for rel, meta in json.loads((part / 'manifest.json').read_text())['files'].items():
        assert rel not in files and sha(part / 'files' / rel) == meta['sha256'], rel
        dst = out / 'files' / rel; dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(part / 'files' / rel, dst); dst.chmod(int(meta['mode'], 8)); files[rel] = meta
src = Path('/') / AGENT; dst = out / 'files' / AGENT
assert sha(src) == AGENT_SHA, 'Tahoe agent changed'
subprocess.run(['/usr/bin/codesign', '--verify', '--strict', '--architecture', 'x86_64', '-R',
                '=anchor apple and identifier "com.apple.iconservicesagent"', src], check=True)
dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src, dst); dst.chmod(0o755)
files[AGENT] = {'sha256': AGENT_SHA, 'mode': '0755', 'owner': 'root:wheel', 'flags': ['restricted']}
(out / 'manifest.json').write_text(json.dumps({'format': 1, 'pack': 'z690-navi23-desktop-1',
    'phase': 'live-capable', 'files': files}, indent=2) + '\n')
print(len(files), 'files'); [print(' ', f) for f in files]
