"""Navi 23 full sync with one previous-frame record per display. Same published engine source, plus the edits below."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); import n23, hashlib
R=n23.S/'gfx'; EDITS=[
('static char sync_key[RS_MAX_RINGS], tgt_key[RS_MAX_RINGS], overlay_key;\nstatic id g_last_screen[RS_MAX_RINGS][2];',
'''#define RS_MAX_DISP 4
static char sync_key[RS_MAX_RINGS][RS_MAX_DISP], tgt_key[RS_MAX_RINGS][RS_MAX_DISP], overlay_key;
static id g_last_screen[RS_MAX_RINGS][RS_MAX_DISP][2];'''),
('static void ring_sync(id cb, MTLRenderPassDescriptor *d) {',
'''// HAO Z690: displays are told apart by size and format, so one display's frame never replaces another's record.
static int ring_display(int ring, id<MTLTexture> t) {
    static struct { NSUInteger w, h, f; unsigned long used; } disp[RS_MAX_RINGS][RS_MAX_DISP];
    static unsigned long tick;
    NSUInteger w = [t width], h = [t height], f = [t pixelFormat];
    int pick = 0;
    pthread_mutex_lock(&g_sync_mu);
    for (int i = 0; i < RS_MAX_DISP; i++) {
        if (disp[ring][i].used && disp[ring][i].w == w && disp[ring][i].h == h && disp[ring][i].f == f) { pick = i; goto done; }
        if (disp[ring][i].used < disp[ring][pick].used) pick = i;
    }
    disp[ring][pick].w = w; disp[ring][pick].h = h; disp[ring][pick].f = f;
    for (int s = 0; s < 2; s++) { [g_last_screen[ring][pick][s] release]; g_last_screen[ring][pick][s] = nil; }
done:
    disp[ring][pick].used = ++tick;
    pthread_mutex_unlock(&g_sync_mu);
    return pick;
}
static void ring_sync(id cb, MTLRenderPassDescriptor *d) {'''),
('    if (ring < 0) return;\n\n    MTLLoadAction la','    if (ring < 0) return;\n    int dsp = ring_display(ring, t);\n\n    MTLLoadAction la'),
('id<MTLTexture> last = [g_last_screen[ring][slot] retain];','id<MTLTexture> last = [g_last_screen[ring][dsp][slot] retain];'),
('last = [g_last_screen[ring][0] retain];','last = [g_last_screen[ring][dsp][0] retain];'),
('    for (int r = 0; r < RS_MAX_RINGS; r++) {\n        id<MTLTexture> t = objc_getAssociatedObject(cb, &tgt_key[r]);',
 '    for (int r = 0; r < RS_MAX_RINGS; r++) for (int k = 0; k < RS_MAX_DISP; k++) {\n        id<MTLTexture> t = objc_getAssociatedObject(cb, &tgt_key[r][k]);'),
('if (g_last_screen[r][slot] != t) { [g_last_screen[r][slot] release]; g_last_screen[r][slot] = [t retain]; }',
 'if (g_last_screen[r][k][slot] != t) { [g_last_screen[r][k][slot] release]; g_last_screen[r][k][slot] = [t retain]; }'),
('if (g_last_screen[r][other]) { [g_last_screen[r][other] release]; g_last_screen[r][other] = nil; }',
 'if (g_last_screen[r][k][other]) { [g_last_screen[r][k][other] release]; g_last_screen[r][k][other] = nil; }'),
('queue=%d ring=1 dmfix','queue=%d ring=per-display dmfix')]
def patched(t):
    for a,b in EDITS: t=n23.once(t,a,b)
    return t.replace('&sync_key[ring]','&sync_key[ring][dsp]').replace('&tgt_key[ring]','&tgt_key[ring][dsp]')
m=n23.load('stage_metal_sync_upgrade'); old=m.engine.derive_engine
def derive(*a):
    t=old(*a); assert hashlib.sha256(t.encode()).hexdigest()==n23.PUB['source_sha256']; return patched(t)
m.engine.derive_engine=derive
inp=R/'mps-ring/complete-bundle'/n23.X; m.REFS['navi23-73ff']=n23.own_ref(inp)
r=m.build(n23.ns(target='navi23-73ff',input=inp,kit=n23.K20,clang=n23.CL,sdk=n23.SDK,out=R/'sync-mps-dual')); print(r['changed_files'])
