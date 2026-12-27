#!/usr/bin/env python3.14
"""Read-only proof: my Navi 23 role equals the published one except for codesign's reserved padding.

Rebuilds each differing file in memory with the published file size (smaller LC_CODE_SIGNATURE
allocation, matching __LINKEDIT sizes, recomputed page and resource hashes) and compares SHA-256.
"""
import base64, hashlib, json, plistlib, struct, sys
from pathlib import Path

ROLE, EVIDENCE = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
EV = EVIDENCE.get("navi23-73ff") or next(v["navi23-73ff"] for v in EVIDENCE.values()
                                         if isinstance(v, dict) and "navi23-73ff" in v)
PUB = {e["path"]: e for e in EV["changed_entries"] if e["kind"] == "file"}
P = ROLE / "payload/extensions"
sha = lambda b: hashlib.sha256(b).hexdigest()


def repad(data, size, resources=None, zero_tail=False, vmsize=None):
    """Return data with its signature allocation shrunk to total SIZE; CodeDirectory hashes redone."""
    d = bytearray(data[:size])
    o, linkedit, sig = 32, None, None
    for _ in range(struct.unpack_from("<I", d, 16)[0]):
        cmd, n = struct.unpack_from("<II", d, o)
        if cmd == 0x19 and bytes(d[o + 8:o + 24]).rstrip(b"\0") == b"__LINKEDIT":
            linkedit = o
        if cmd == 0x1D:
            sig = o
        o += n
    off = struct.unpack_from("<I", d, sig + 8)[0]
    # Bytes after the signature are unused; zero them (codesign can leave old signature bytes there).
    end = off + struct.unpack_from(">I", data, off + 4)[0]
    if zero_tail:
        d[end:] = bytes(len(d) - end)
    struct.pack_into("<I", d, sig + 12, size - off)
    fileoff = struct.unpack_from("<Q", d, linkedit + 40)[0]
    struct.pack_into("<Q", d, linkedit + 48, size - fileoff)
    struct.pack_into("<Q", d, linkedit + 32, vmsize or (size - fileoff + 4095) & ~4095)
    cd = off + struct.unpack_from(">I", d, off + 16)[0]
    hoff, _, nspecial, ncode = struct.unpack_from(">IIII", d, cd + 16)
    page = 1 << d[cd + 39]
    for i in range(ncode):
        h = hashlib.sha256(d[i * page:min((i + 1) * page, off)]).digest()
        d[cd + hoff + 32 * i:cd + hoff + 32 * i + 32] = h
    if resources is not None and nspecial >= 3:
        d[cd + hoff - 96:cd + hoff - 64] = hashlib.sha256(resources).digest()
    length = struct.unpack_from(">I", d, cd + 4)[0]
    return bytes(d), hashlib.sha256(d[cd:cd + length]).digest()[:20]


def linkedit_vmsize(data):
    i = data.index(b"__LINKEDIT\0", 32)
    return struct.unpack_from("<Q", data, i + 24)[0]


def match(k, resources=None):
    """Try the few layouts codesign_allocate can leave behind; the published SHA-256 decides."""
    size, want = PUB[k]["size"], PUB[k]["sha256"]
    base = linkedit_vmsize(mine[k])
    for zero_tail in (False, True):
        for vmsize in (None, *(base - 4096 * i for i in range(0, 9))):
            out = repad(mine[k], size, resources, zero_tail, vmsize)
            if sha(out[0]) == want:
                return out
    return repad(mine[k], size, resources)


mine = {k: (P / k).read_bytes() for k in PUB}
differ = [k for k in PUB if sha(mine[k]) != PUB[k]["sha256"]]
fixed = {}
seals = [k for k in differ if k.endswith("CodeResources")]
mains = [k for k in differ if any(k.startswith(s.split("Contents/")[0]) for s in seals)
         and Path(k).name == Path(k.split("/Contents/")[0]).stem]
for k in differ:
    if k not in seals and k not in mains:
        bundle = k.split("Contents/")[0] + "Contents/_CodeSignature/CodeResources"
        own = mine.get(bundle) if Path(k).name == Path(k.split("/Contents/")[0]).stem else None
        fixed[k] = match(k, own)
for s in seals:
    root = s.split("Contents/")[0] + "Contents/"
    text = mine[s]
    for k, (new, cdhash) in fixed.items():
        if k.startswith(root):
            old_cd = repad(mine[k], len(mine[k]), vmsize=linkedit_vmsize(mine[k]))[1]
            text = text.replace(old_cd.hex().encode(), cdhash.hex().encode())
            for a, b in ((old_cd, cdhash), (hashlib.sha256(mine[k]).digest(), hashlib.sha256(new).digest()),
                         (hashlib.sha1(mine[k]).digest(), hashlib.sha1(new).digest())):
                text = text.replace(base64.b64encode(a), base64.b64encode(b))
    fixed[s] = (text, None)
for k in mains:
    fixed[k] = match(k, fixed[k.split("Contents/")[0] + "Contents/_CodeSignature/CodeResources"][0])
bad = 0
for k in differ:
    ok = sha(fixed[k][0]) == PUB[k]["sha256"]
    bad += not ok
    print("SAME" if ok else "DIFF", k.removeprefix("System/Library/Extensions/"))
print(f"{len(PUB) - len(differ)} files already identical; {len(differ) - bad}/{len(differ)} identical after removing padding")
sys.exit(bool(bad))
