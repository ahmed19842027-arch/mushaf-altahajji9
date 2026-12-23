"""مواضع الكلمات على صور صفحات مصحف التهجي: لكل سطر نعرف كلماته من تخطيط المجمع (QPC2)،

ونقسم حبر السطر في الصورة على هذه الكلمات عند الفراغات الأقرب إلى المواضع المتوقعة."""
import json, sys
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/claude/color')
import mushafpages as M

X0, X1 = 112, 1198   # text area inside the frame (crop pixels)
import os
SNAP = int(os.environ.get('SNAP', '3'))


def ink(im):
    a = np.asarray(im.convert('RGB')).astype(int)
    return (a.min(2) < 170)


def grid(d, rows):
    """centres of the 15 rows: fit offset/pitch to the ink profile of the text rows"""
    prof = d[:, X0:X1].sum(1).astype(float)
    best = None
    for pitch in np.arange(110, 140, 0.25):
        for off in np.arange(100, 260, 1.0):
            sc = sum(prof[int(off + (r-1)*pitch) - 3:int(off + (r-1)*pitch) + 4].sum() for r in rows)
            if best is None or sc > best[0]: best = (sc, off, pitch)
    return best[1], best[2]


def split(colp, n, exp):
    """choose n-1 cut points (x, right→left order) at gaps near expected fractions"""
    xs = np.where(colp > 0)[0]
    if len(xs) == 0: return None
    lo, hi = xs.min(), xs.max()
    gaps = []  # (centre, width)
    x = lo
    while x <= hi:
        if colp[x] == 0:
            s = x
            while x <= hi and colp[x] == 0: x += 1
            gaps.append(((s + x - 1) / 2, x - s))
        else: x += 1
    # weak places too (words that touch): local minima of the ink profile, with no gap bonus
    sm = np.convolve(colp, np.ones(5) / 5, 'same')
    for x in range(lo + 3, hi - 3):
        if colp[x] > 0 and sm[x] <= sm[x-3:x+4].min() + 1e-9 and sm[x] < np.percentile(sm[lo:hi+1], 25):
            gaps.append((float(x), 0))
    gaps.sort(key=lambda g: -g[0])  # right to left
    span = hi - lo
    targets = [hi - f * span for f in exp]  # expected cut x positions, decreasing
    G, N = len(gaps), n - 1
    if G < N: return None
    INF = 1e18
    dp = np.full((N + 1, G + 1), INF); dp[0, :] = 0; arg = {}
    # dp[i][j]: best cost using first i cuts, last cut among gaps[:j]
    for i in range(1, N + 1):
        for j in range(i, G + 1):
            g = gaps[j-1]
            c = abs(g[0] - targets[i-1]) * 1.0 - g[1] * 6.0
            prev = dp[i-1, j-1]
            v = prev + c
            # allow skipping gap j
            if dp[i, j-1] < v:
                dp[i, j] = dp[i, j-1]; arg[(i, j)] = arg[(i, j-1)]
            else:
                dp[i, j] = v; arg[(i, j)] = j - 1
    cuts = []; i, j = N, G
    while i > 0:
        k = arg[(i, j)]; cuts.append(gaps[k][0]); j = k; i -= 1
    cuts = sorted(cuts, reverse=True)
    edges = [hi + 1] + cuts + [lo - 1]
    return [(edges[k+1], edges[k]) for k in range(n)]  # (left, right) per item, right→left


def markers(im):
    from scipy import ndimage as nd
    a = np.asarray(im.convert('RGB')).astype(int)
    g = (a.max(2) < 170) & ((a.max(2) - a.min(2)) < 45); g[:, :X0] = 0; g[:, X1:] = 0
    g = nd.binary_closing(g, iterations=2); lab, n = nd.label(g)
    return [(sl[1].start, sl[1].stop, (sl[0].start + sl[0].stop) / 2) for sl in nd.find_objects(lab)
            if 47 <= sl[1].stop - sl[1].start <= 64 and 55 <= sl[0].stop - sl[0].start <= 85]


def page_boxes(p, img):
    """words of each verse lie between its neighbour ayah markers in the image; they are spread over the
    line pieces between the two markers by equal stretching, then each piece is aligned by rendering"""
    im = Image.open(img); d = ink(im); L = M.load(p); MK = markers(im)
    qrows = [k for k, l in enumerate(L) if l['type'] == 'text']          # rows of words in the layout
    # header frames in the image (thick lines across the text area), and the row grid from the ayah markers
    a = np.asarray(im.convert('L')); cov = (a < 110)[:, X0-60:X1+60].mean(1)
    hl = []
    for y in [y for y in range(len(cov)) if cov[y] > 0.8]:
        if hl and y - hl[-1][-1] <= 40: hl[-1].append(y)
        else: hl.append([y])
    hl = [np.mean(g) for g in hl]; hdr_c = [(hl[i] + hl[i+1]) / 2 for i in range(len(hl) - 1) if 90 < hl[i+1] - hl[i] < 160]
    ys = sorted(m[2] for m in MK); cl = []
    for y in ys:
        if cl and y - cl[-1][-1] < 40: cl[-1].append(y)
        else: cl.append([y])
    cy = [np.mean(c) for c in cl]
    best = None; cya = np.array(cy + hdr_c); tr = np.arange(15, dtype=float)
    for pitch in np.arange(115, 136, 0.25):
        for off in np.arange(40, 300, 0.5):
            pred = off + tr * pitch
            e = float(np.minimum(np.abs(cya[:, None] - pred[None, :]).min(1), 35).sum())
            if best is None or e < best[0]: best = (e, (off, pitch))
    off, pitch = best[1]
    keep = [(c, int(np.argmin(np.abs(off + tr * pitch - c)))) for c in list(cy) + hdr_c if np.abs(off + tr * pitch - c).min() < 25]
    if len(keep) >= 2:
        A = np.array([[1, r] for _, r in keep], float); sol, *_ = np.linalg.lstsq(A, np.array([c for c, _ in keep]), rcond=None); off, pitch = sol
    hdr = {int(np.argmin(np.abs(off + tr * pitch - c))) for c in hdr_c}
    text_rows = [k for k in range(15) if k not in hdr and (k - 1) not in hdr]   # rows of text in the image
    if p == 582 or p == 583: pass
    MK = [m for m in MK if np.abs(off + np.array(text_rows) * pitch - m[2]).min() < pitch * 0.3]
    def band(k):
        c = off + k * pitch; return int(c - 0.47*pitch), int(c + 0.43*pitch), c
    colps, ext = {}, {}
    for k in text_rows:
        y0, y1, c = band(k)
        cp = d[y0:y1, :].sum(0); cp[:X0] = 0; cp[X1:] = 0; cp = np.where(cp > 1, cp, 0)
        for m in MK:
            if abs(m[2] - c) < pitch*0.45: cp[m[0]:m[1]] = 0
        colps[k] = cp; xs = np.where(cp > 0)[0]; ext[k] = (xs.min(), xs.max() + 1) if len(xs) else (X0, X0)
    rowmk = {k: sorted([m for m in MK if abs(m[2] - (off + k*pitch)) < pitch*0.45], key=lambda m: -m[0]) for k in text_rows}
    seq = [(k, m) for k in text_rows for m in rowmk[k]]   # markers in reading order
    words = [it for k in qrows for it in M.line_items(L[k]) if it[0] == 'w']
    ayahs = []
    for w in words:
        key = tuple(map(int, w[4].split(':')[:2]))
        if not ayahs or ayahs[-1][0] != key: ayahs.append([key, []])
        ayahs[-1][1].append(w)
    ends = [a for a in ayahs if a[1][-1][5] is not None]       # verses that end on this page (have a marker)
    assert len(ends) == len(seq), (p, len(ends), len(seq))
    out = []
    pos = (text_rows[0], None)    # current position: row and right edge (None = row start)
    mi = 0
    for key, ws in ayahs:
        has_end = ws[-1][5] is not None
        # pieces of line between pos and the marker (or page end)
        pieces = []
        r, xr = pos
        endrow, endx = (seq[mi][0], seq[mi][1][1]) if has_end else (text_rows[-1], None)
        for k in text_rows:
            if k < r or k > endrow: continue
            hi = ext[k][1] if (k != r or xr is None) else xr
            lo = endx if k == endrow and endx is not None else ext[k][0]
            pieces.append((k, lo, hi))
        if has_end: pos = (endrow, seq[mi][1][0]); mi += 1
        # ink width of each piece
        pw = []
        for k, lo, hi in pieces:
            cp = colps[k][int(lo):int(hi)]; xs = np.where(cp > 0)[0]
            pw.append(float(xs.max() - xs.min() + 1) if len(xs) else 0.0)
        vw = [w[2] for w in ws]
        # spread words over pieces (contiguous groups), equal stretch
        n, m = len(ws), len(pieces)
        S_ = sum(pw) / (sum(vw) + M.SPACE * (n - 1)) if sum(vw) else 1
        INF = 1e18
        D = np.full((m + 1, n + 1), INF); D[0, 0] = 0; B = {}
        for i2 in range(1, m + 1):
            for j in range(0, n + 1):
                for t in range(0, j + 1):
                    if D[i2-1, t] >= INF: continue
                    g = vw[t:j]; V = (sum(g) + M.SPACE * max(0, len(g) - 1)) * S_
                    if pw[i2-1] < 25 and len(g): continue
                    if pw[i2-1] >= 25 and not len(g): continue
                    c = D[i2-1, t] + (pw[i2-1] - V) ** 2
                    if c < D[i2, j]: D[i2, j] = c; B[(i2, j)] = t
        j = n; groups = []
        for i2 in range(m, 0, -1):
            t = B[(i2, j)]; groups.append((pieces[i2-1], ws[t:j])); j = t
        for (k, lo, hi), g in reversed(groups):
            if not g: continue
            cp = colps[k].copy(); cp[:int(lo)] = 0; cp[int(hi):] = 0
            bx = align(cp, g)
            y0, y1, c = band(k)
            for it, (a, b) in zip(g, bx):
                out.append({'k': it[4], 'w': it[3], 'x': float(a), 'y': float(c - 0.5*pitch), 'w_': float(b - a), 'h': float(pitch), 'line': k+1})
    return out, off, pitch


# ---------- alignment by rendering the same words in the same font (handles kashida stretching) ----------
import cairosvg, io
import svgpage as S

def render_profile(words, H=120):
    """ink profile (x, right→left reading) of the words drawn with the mushaf font, and each word's [l, r] in that drawing"""
    S.PATHS.clear(); S.CLIPS.clear(); S.IDS.clear()
    out = []; x = 0; spans = []
    tot = sum(it[2] for it in words) + M.SPACE * (len(words) - 1)
    x = tot
    for it in words:
        x -= it[2]; spans.append((x, x + it[2])); M.draw_word(out, it, x, M.SIZE * 1.6); x -= M.SPACE
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {tot:.0f} {M.SIZE*2.4:.0f}" width="{tot:.0f}" height="{M.SIZE*2.4:.0f}"><style>use{{fill:#000}}</style>{S.defs()}{"".join(out)}</svg>'
    png = cairosvg.svg2png(bytestring=svg.encode())
    a = np.asarray(Image.open(io.BytesIO(png)).convert('RGBA'))[:, :, 3] > 60
    return a.sum(0).astype(float), spans


def dtw_map(ref, img):
    """monotone alignment of ref profile onto img profile (both binary-ish); returns mapping ref x → img x"""
    n, m = len(ref), len(img)
    r = (ref > 0).astype(float); g = (img > 0).astype(float)
    D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0
    band = max(40, int(abs(n - m) + 0.25 * max(n, m)))
    for i in range(1, n + 1):
        jc = int(i * m / n); lo, hi = max(1, jc - band), min(m, jc + band)
        ri = r[i-1]
        for j in range(lo, hi + 1):
            c = abs(ri - g[j-1])
            D[i, j] = c + min(D[i-1, j-1], D[i-1, j] + 0.3, D[i, j-1] + 0.3)
    i, j = n, m; mp = np.zeros(n, int)
    while i > 0 and j > 0:
        mp[i-1] = j - 1
        k = np.argmin([D[i-1, j-1], D[i-1, j] + 0.3, D[i, j-1] + 0.3])
        if k == 0: i, j = i-1, j-1
        elif k == 1: i -= 1
        else: j -= 1
    return mp


def align(cp, words):
    xs = np.where(cp > 0)[0]
    if len(xs) == 0: return None
    lo, hi = xs.min(), xs.max()
    if len(words) == 1: return [(lo, hi + 1)]
    img = cp[lo:hi+1]
    ref, spans = render_profile(words)
    rx = np.where(ref > 0)[0]; r0, r1 = rx.min(), rx.max()
    ref = ref[r0:r1+1]; k = len(img) / len(ref)
    ref_rs = np.interp(np.arange(len(img)) / k, np.arange(len(ref)), ref)
    mp = dtw_map(ref_rs, img)
    cuts = []
    for i in range(len(words) - 1):
        mid = ((spans[i][0] + spans[i+1][1]) / 2 - r0) * k
        mid = int(min(max(mid, 0), len(img) - 1))
        x = lo + mp[mid]
        w = SNAP; seg = cp[max(lo, x-w):min(hi, x+w)+1]
        x = max(lo, x-w) + int(np.argmin(seg)) if len(seg) else x
        cuts.append(x)
    cuts = sorted(cuts, reverse=True)
    edges = [hi + 1] + cuts + [lo - 1]
    return [(edges[i+1], edges[i]) for i in range(len(words))]


if __name__ == '__main__':
    res = {}
    for p, img in ((582, '/tmp/mp/c17.png'), (583, '/tmp/mp/c18.png')):
        bx, off, pitch = page_boxes(p, img); res[p] = bx
        print(p, len(bx), round(off, 1), pitch)
        im = Image.open(img).convert('RGB'); from PIL import ImageDraw; dr = ImageDraw.Draw(im)
        for i, b in enumerate(bx):
            col = (255, 0, 0) if i % 2 else (0, 0, 255)
            dr.rectangle([b['x'], b['y'], b['x'] + b['w_'], b['y'] + b['h']], outline=col, width=3)
        im.resize((612, 1040)).save(f'/tmp/mp/box{p}.png')
    json.dump(res, open('/tmp/mp/boxes.json', 'w'), ensure_ascii=False)

