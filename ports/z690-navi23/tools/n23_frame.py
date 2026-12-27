"""n23_dual plus: (1) the latest frame is recorded when it is ENCODED, not after its command buffer completed, so a frame split
over several command buffers is not overwritten by the older frame; (2) a small os_log summary of what WindowServer really does."""
import sys,hashlib; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); import n23,types
src=(Path(__file__).parent/'n23_dual.py').read_text().split("m=n23.load('stage_metal_sync_upgrade')")[0]
base=types.ModuleType('dual'); base.__file__=__file__; exec(compile(src,'n23_dual','exec'),base.__dict__)
R=n23.S/'gfx'
EDITS=[
# telemetry + encode-time record, placed before ring_display
('// HAO Z690: displays are told apart by size and format',
'''// HAO Z690 diagnostics: each kind of screen pass once, and totals every 10 s. No image content, no file.
static unsigned long g_t_same, g_t_waits, g_t_wait_us, g_t_wait_max, g_t_timeouts;
static void ring_diag(id<MTLTexture> t, const char *name, MTLRenderPassColorAttachmentDescriptor *a0, id cb) {
    static struct { char k[160]; } seen[48]; static int nseen; static unsigned long passes; static time_t last_t;
    char k[160]; MTLLoadAction la = [a0 loadAction];
    snprintf(k, sizeof k, "%s %lux%lu f%d use=%lx load=%d alpha=%d ovl=%d prot=%lu/%lu", name, (unsigned long)[t width], (unsigned long)[t height],
             (int)[t pixelFormat], (unsigned long)[t usage], (int)la, la == MTLLoadActionClear ? (int)([a0 clearColor].alpha * 100) : -1,
             objc_getAssociatedObject(t, &overlay_key) != nil, (unsigned long)obj_prot_opts(t), (unsigned long)obj_prot_opts(cb));
    int fresh = 1; time_t now = time(NULL); int total = 0;
    pthread_mutex_lock(&g_sync_mu);
    passes++;
    for (int i = 0; i < nseen; i++) if (!strcmp(seen[i].k, k)) { fresh = 0; break; }
    if (fresh && nseen < 48) memcpy(seen[nseen++].k, k, sizeof k); else fresh = 0;
    if (now - last_t >= 10) { last_t = now; total = 1; }
    pthread_mutex_unlock(&g_sync_mu);
    if (fresh) os_log(OS_LOG_DEFAULT, "hao-v20 pass: %{public}s", k);
    if (total) os_log(OS_LOG_DEFAULT, "hao-v20 totals: passes=%lu copies=%lu asm=%lu same_frame=%lu clear=%lu overlay=%lu noread=%lu prot=%lu waits=%lu wait_us=%lu max_us=%lu timeouts=%lu",
        passes, g_rs_copies, g_rs_asm_copies, g_t_same, g_rs_skip_clr, g_rs_skip_ovl, g_rs_skip_use, g_rs_skip_prot, g_t_waits, g_t_wait_us, g_t_wait_max, g_t_timeouts);
}
// The newest frame of a display is the one encoded last. Recording it here keeps later command buffers of the same frame from being synced again.
static void ring_note(int r, int k, id<MTLTexture> t) {
    if (r == 0 && objc_getAssociatedObject(t, &overlay_key)) return;
    int slot = obj_prot_opts(t) ? 1 : 0;
    pthread_mutex_lock(&g_sync_mu);
    if (g_last_screen[r][k][slot] != t) { [g_last_screen[r][k][slot] release]; g_last_screen[r][k][slot] = [t retain]; }
    [g_last_screen[r][k][1 - slot] release]; g_last_screen[r][k][1 - slot] = nil;
    pthread_mutex_unlock(&g_sync_mu);
}
// HAO Z690: displays are told apart by size and format'''),
('    if (ring < 0) return;\n    int dsp','    if (ring < 0) return;\n    ring_diag(t, name, a0, cb);\n    int dsp'),
('''        objc_setAssociatedObject(cb, &tgt_key[ring][dsp], t, OBJC_ASSOCIATION_RETAIN);
        objc_setAssociatedObject(cb, &sync_key[ring][dsp], @1, OBJC_ASSOCIATION_RETAIN);
        g_rs_skip_clr++;''','''        ring_note(ring, dsp, t);
        objc_setAssociatedObject(cb, &sync_key[ring][dsp], @1, OBJC_ASSOCIATION_RETAIN);
        g_rs_skip_clr++;'''),
('''        objc_setAssociatedObject(cb, &tgt_key[ring][dsp], t, OBJC_ASSOCIATION_RETAIN);
        objc_setAssociatedObject(cb, &sync_key[ring][dsp], @1, OBJC_ASSOCIATION_RETAIN);
        return;''','''        ring_note(ring, dsp, t);
        objc_setAssociatedObject(cb, &sync_key[ring][dsp], @1, OBJC_ASSOCIATION_RETAIN);
        return;'''),
('    objc_setAssociatedObject(cb, &tgt_key[ring][dsp], t, OBJC_ASSOCIATION_RETAIN);\n    if (objc_getAssociatedObject(cb, &sync_key[ring][dsp])) return;',
 '    if (objc_getAssociatedObject(cb, &sync_key[ring][dsp])) { ring_note(ring, dsp, t); return; }'),
('    pthread_mutex_unlock(&g_sync_mu);\n    if (last && last != t &&','    pthread_mutex_unlock(&g_sync_mu);\n    if (last == t) g_t_same++;\n    if (last && last != t &&'),
('    [last release];\n    objc_setAssociatedObject(cb, &sync_key[ring][dsp]','    [last release];\n    ring_note(ring, dsp, t);\n    objc_setAssociatedObject(cb, &sync_key[ring][dsp]'),
('                if (to) {\n                    n_timeout++;','                if (to) {\n                    n_timeout++; g_t_timeouts++;'),
('                    if (us > 1000) n_slow++;','                    if (us > 1000) n_slow++;\n                    g_t_waits++; g_t_wait_us += (unsigned long)us; if ((unsigned long)us > g_t_wait_max) g_t_wait_max = (unsigned long)us;'),
('ring=per-display dmfix','ring=per-display-encoded dmfix')]
def patched(t):
    t=base.patched(t)
    for a,b in EDITS: t=n23.once(t,a,b)
    return t
m=n23.load('stage_metal_sync_upgrade'); old=m.engine.derive_engine
def derive(*a):
    t=old(*a); assert hashlib.sha256(t.encode()).hexdigest()==n23.PUB['source_sha256']; return patched(t)
m.engine.derive_engine=derive
inp=R/'mps-ring/complete-bundle'/n23.X; m.REFS['navi23-73ff']=n23.own_ref(inp)
out=R/(sys.argv[1] if len(sys.argv)>1 else 'sync-frame')
r=m.build(n23.ns(target='navi23-73ff',input=inp,kit=n23.K20,clang=n23.CL,sdk=n23.SDK,out=out)); print(r['changed_files'])
