"""Second check: each separate mark (vowel, dot, sukun, shadda) must take the colour of the letter it sits on.
A vertical ray from the mark's centre toward the word's middle finds the first letter body it meets."""
import sys, json
sys.path.insert(0, '/home/claude/color'); sys.path.insert(0, '/home/claude/qpc')
import mushafpages as M, seg
import pathops as po
def area(p): return abs(seg.QC._area_path(p))
def check(page):
    QC, gs, cm = M.qpc_words(page); res = []
    for l in M.load(page):
        if l['type'] != 'text': continue
        for wd in l['words']:
            if M.DIG.fullmatch(wd['word']): continue
            cs = [c for c in wd['qpcV2'] if c != ' ']
            if wd['word'].startswith('\u06de') and len(cs) > 1: cs = cs[1:]
            loc = wd['location']; s, a, i = map(int, loc.split(':')); w = M.words_of(s)[a][i - 1]
            qp = QC.ppath(gs, cm[ord(cs[0])]); out = QC.color_final(loc, w, qp)
            out = {k.split(' ')[0]: v for k, v in out.items()}
            tot = area(qp); isl = [c for _, c, _ in seg.components({'x': qp})]
            bodies = [c for c in isl if area(c) >= 0.08 * tot]
            if not bodies: continue
            b0 = QC.bounds(qp); mid = (b0[1] + b0[3]) / 2
            for m in isl:
                if area(m) >= 0.08 * tot: continue
                mb = QC.bounds(m); cx = (mb[0] + mb[2]) / 2; cy = (mb[1] + mb[3]) / 2
                mk = max(out, key=lambda k: area(po.op(m, out[k], po.PathOp.INTERSECTION)) if True else 0)
                step = -20 if cy > mid else 20; y = cy; hit = None
                for _ in range(200):
                    y += step
                    if any(b.contains((cx, y)) for b in bodies):
                        hit = next((k for k, p in out.items() if p.contains((cx, y))), None); break
                if hit and hit != mk:
                    res.append((loc, w, mk, hit, [round(v) for v in mb]))
    return res
if __name__ == '__main__':
    r = check(int(sys.argv[1]))
    for x in r: print(*x)
    print(len(r), 'marks')
