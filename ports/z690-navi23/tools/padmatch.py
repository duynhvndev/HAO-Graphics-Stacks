"""Find the codesign padding with which FILE equals a published SHA-256 (read-only proof; --write saves it)."""
import hashlib, struct, sys
sys.argv_saved = sys.argv
src = open('/Users/duynhvndev/gg-hao-work/z690-port/prove_signature_padding.py').read()
ns = {'hashlib': hashlib, 'struct': struct}
a = src.index('def repad('); b = src.index('def match(')
exec(src[a:b], ns)
repad, vms = ns['repad'], ns['linkedit_vmsize']
sha = lambda x: hashlib.sha256(x).hexdigest()

def find(data, want, resources=None, span=40000):
    if sha(data) == want: return data
    base = vms(data)
    o = 32; sig = None
    for _ in range(struct.unpack_from('<I', data, 16)[0]):
        c, n = struct.unpack_from('<II', data, o)
        if c == 0x1D: sig = struct.unpack_from('<I', data, o + 8)[0]
        o += n
    end = sig + struct.unpack_from('>I', data, sig + 4)[0]
    for size in range(len(data) + 24576, end - 1, -16):
        d = data if size <= len(data) else data + bytes(size - len(data))
        for z in (False, True):
            for v in (None, base, base - 4096, base + 4096):
                out = repad(d, size, resources, z, v)[0]
                if sha(out) == want: return out
    return None

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    r = open(sys.argv[3], 'rb').read() if len(sys.argv) > 3 else None
    o = find(d, sys.argv[2], r)
    print('MATCH size %d (mine %d)' % (len(o), len(d)) if o else 'NO MATCH', sys.argv[1].split('/')[-1])
