"""Accuracy against the author's hand-coloured Juz Amma pages, with each printed word located on the book page by
template matching at the book's text size."""
import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/qpc'); sys.path.insert(0, '/home/claude/color')
import qcolor as QC, mushafpages as M, svgpage as S
from PIL import Image
B = json.load(open('/home/claude/handoff/mushaf-altahajji/color/data/page_word_boxes.json'))
PAL = {k: tuple(int(c[i:i+2], 16) for i in (1, 3, 5)) for k, c in S.COL.items() if c.startswith('#') and len(c) == 7}
KS = list(PAL); PV = np.array([PAL[k] for k in KS], float)
SC = 0.0274
def classify(img):
    a = img.reshape(-1, 3).astype(float); d = ((a[:, None, :] - PV[None]) ** 2).sum(2); return d.argmin(1).reshape(img.shape[:2]), d.min(1).reshape(img.shape[:2])
def run(pages, **kw):
    tot = ok = 0; per = []
    for p in pages:
        im = np.array(Image.open(f'/home/claude/pg_orig/{p-580}.webp').convert('RGB'))
        lab_all, dist_all = classify(im); ink_all = (im.max(2) < 235) & (dist_all < 7000)
        f, gs, cm, up = QC.qfont(f'/home/claude/qpc/fonts/QPC2/p{p:03d}.woff2')
        WQ = {w['location']: w for l in M.load(p) for w in l.get('words', [])}
        for bx in B[str(p)]:
            k = bx['k']
            if k not in WQ or M.DIG.fullmatch(WQ[k]['word']): continue
            sid, a, i = map(int, k.split(':')); txt = M.words_of(sid)[a][i - 1]
            qp = QC.ppath(gs, cm[ord(WQ[k]['qpcV2'][0])])
            out = QC.color_word2(txt, qp, **kw)
            qb = QC.bounds(qp); w = int((qb[2] - qb[0]) * SC) + 2; h = int((qb[3] - qb[1]) * SC) + 2
            L = np.zeros((h, w), int)
            for kk, pth in out.items():
                kb = kk.split(' ')[0]
                if kb not in KS: continue
                q = QC.po.Path(); pth.draw(QC._Aff(q.getPen(), lambda X, Y: ((X - qb[0]) * SC, (Y - qb[1]) * SC)))
                r = QC.raster([(q, KS.index(kb) + 1)], (0, 0, w, h), 1.0, w, h); L = np.where(r > 0, r, L)
            x0, y0 = int(bx['x']) - 40, int(bx['y']) - 40; X1, Y1 = int(bx['x'] + bx['w_']) + 40, int(bx['y'] + bx['h']) + 40
            x0, y0 = max(0, x0), max(0, y0)
            reg = ink_all[y0:Y1, x0:X1].astype(np.float32); tm = (L > 0).astype(np.float32)
            if reg.shape[0] < tm.shape[0] or reg.shape[1] < tm.shape[1]: continue
            res = cv2.matchTemplate(reg, tm, cv2.TM_CCORR_NORMED); _, mv, _, ml = cv2.minMaxLoc(res)
            if mv < 0.7: continue
            ox, oy = ml; bl = lab_all[y0+oy:y0+oy+h, x0+ox:x0+ox+w]; bi = ink_all[y0+oy:y0+oy+h, x0+ox:x0+ox+w]
            core = cv2.erode((L > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            both = bi & core
            if both.sum() < 20: continue
            g = (bl[both] == L[both] - 1).mean(); per.append((g, k, txt)); tot += both.sum(); ok += (bl[both] == L[both] - 1).sum()
    per.sort(); return ok / max(tot, 1), per
if __name__ == '__main__':
    pages = [int(x) for x in sys.argv[1].split(',')]
    for name, kw in [('box', dict(warp=False, order=False)), ('warp', dict(warp=True, order=False)), ('box+order', dict(warp=False)), ('warp+order', dict(warp=True))]:
        acc, per = run(pages, **kw); g = np.array([x[0] for x in per])
        print(f'{name:11s} pixels {acc:.3f}  words {len(per)}  ≥95%: {(g>=0.95).mean():.2f}  <85%: {(g<0.85).mean():.2f}', flush=True)
