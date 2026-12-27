"""compare.py A B: puts two result folders of run.sh side by side (A = Tahoe or before, B = Golden Gate or after)."""
import json, pathlib, sys
def flat(folder):
    d, out = json.loads((pathlib.Path(folder) / 'ui.json').read_text()), {}
    for name, v in d.items():
        if name in ('moi_truong', 'dock_cai_dat', 'khung_hinh', 'finder_dong_loi') or not isinstance(v, dict): continue
        if 'skipped' in v: out[name, ''] = ('skip', v['skipped']); continue
        for k, m in v.items():
            if not isinstance(m, dict): continue
            if k == 'hinh_dung_yen' and name in ('spotlight', 'mo_safari'): continue   # they never stop animating, so this only shows the time limit
            if m.get('all'):
                a = m['all']; warm = sorted(a[1:]) or a
                out[name, k + ' (lan dau)'] = ('ms', a[0]); out[name, k] = ('ms', warm[len(warm) // 2])
            elif 'hitch_ms_per_s' in m: out[name, k + ' giat'] = ('hitch', m['hitch_ms_per_s'])
    return out
def grade(kind, x):
    if kind == 'hitch': return 'tot' if x < 5 else 'hoi giat' if x < 10 else 'GIAT'
    return 'tuc thi' if x < 100 else 'on' if x < 250 else 'cham' if x < 500 else 'TREO'
def main(a, b):
    A, B = flat(a), flat(b)
    print(f"{'thao tac':<24}{'do gi':<34}{'A':>9}{'B':>9}{'B/A':>7}  B theo nguong Apple")
    for key in dict.fromkeys([*A, *B]):
        x, y = A.get(key), B.get(key)
        def cell(v): return '-' if v is None else 'bo qua' if v[0] == 'skip' else f'{v[1]:.0f}'
        ok = x and y and x[0] == y[0] != 'skip'
        ratio = f'{y[1] / x[1]:.1f}x' if ok and x[1] > 0 else ''
        print(f"{key[0]:<24}{key[1]:<34}{cell(x):>9}{cell(y):>9}{ratio:>7}  {grade(*y) if y and y[0] != 'skip' else y[1] if y else ''}")
if __name__ == '__main__': main(*sys.argv[1:3])
