#!/usr/bin/env python3.14
"""Copy the verified Navi 23 role and give root-only (0600) entries the modes an installed system needs.

The published role records 0600 for 12 entries (GL driver, NT plugin, code seals); HAO installs the
manifest's modes as root, so user processes could not read them. Bytes are unchanged.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

EXPECTED = 12
stock, role, out = map(Path, sys.argv[1:4])
if out.exists():
    raise SystemExit(f"output exists: {out}")
stock_modes = {e["path"]: e["mode"] for e in json.loads((stock / "manifest.json").read_text())["entries"]}
subprocess.run(["/bin/cp", "-Rpc", str(role), str(out)], check=True)
manifest = json.loads((out / "manifest.json").read_text())
fixed = []
for entry in manifest["entries"]:
    if entry["mode"] == "600":
        executable = "/Contents/MacOS/" in entry["path"] or entry["path"].endswith(".dylib")
        entry["mode"] = stock_modes.get(entry["path"], "755" if executable else "644")
        fixed.append((entry["path"], entry["mode"]))
if len(fixed) != EXPECTED:
    raise SystemExit(f"expected {EXPECTED} root-only entries, found {len(fixed)}")
for entry in manifest["entries"]:
    if entry["kind"] == "file":
        os.chmod(out / "payload/extensions" / entry["path"], int(entry["mode"], 8))
(out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
for path, mode in fixed:
    print(mode, path.removeprefix("System/Library/Extensions/"))
