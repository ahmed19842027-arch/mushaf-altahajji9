"""Colour a word of the printed Madinah mushaf (QPC V2 page font, one glyph per word) letter by letter:
the same word is shaped with the digital Hafs font, where the engine knows each letter's colour; the two
drawings are fitted box to box, every inked point of the printed word takes the colour of the nearest
coloured point of the digital word, and the printed outline is cut into one piece per colour."""
import sys, numpy as np, cv2, cairocffi as cairo
sys.path.insert(0, '/home/claude/color')
import svgpage as S
from svgpage import shape, char_kinds, tag_al, GS, contours
import pathops as po
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
KN = ['jalala','silent','short','long','sakin','tanween','shadda','wasl','qamari','shamsi','marbuta','maftuha','waqf']
_F = {}
def qfont(p):
    if p not in _F:
        f = TTFont(p); _F[p] = (f, f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm)
    return _F[p]
def ppath(glyphset, name):
    path = po.Path(); pen = path.getPen(); r = DecomposingRecordingPen(glyphset); glyphset[name].draw(r); r.replay(pen); return path
def hafs_piece_path(name):
    if '@' not in name: return ppath(GS, name)
    base, _, spec = name.partition('@')
    cspec, _, yspec = spec.partition('@') if spec.startswith('c') else ('', '', spec)
    path = po.Path(); pen = path.getPen()
    if cspec:
        keep = {int(i) for i in cspec[1:].split('.')}
        for i, (ops, _) in enumerate(contours(base)):
            if i in keep:
                for op, args in ops: getattr(pen, op)(*args)
    else:
        r = DecomposingRecordingPen(GS); GS[base].draw(r); r.replay(pen)
    if yspec:
        t = float(yspec[2:]); rect = po.Path(); rp = rect.getPen(); y0, y1 = (t, 9000) if yspec[1] == '>' else (-9000, t)
        rp.moveTo((-9000, y0)); rp.lineTo((19000, y0)); rp.lineTo((19000, y1)); rp.lineTo((-9000, y1)); rp.closePath()
        path = po.op(path, rect, po.PathOp.INTERSECTION)
    return path
def bounds(path):
    b = BoundsPen(None); path.draw(b); return b.bounds
class _CP:
    """minimal pen drawing a pathops path into a cairo context (y flipped by the caller's matrix)"""
    def __init__(s, ctx): s.c = ctx
    def moveTo(s, p): s.c.move_to(*p)
    def lineTo(s, p): s.c.line_to(*p)
    def curveTo(s, *ps):
        if len(ps) == 3: s.c.curve_to(*ps[0], *ps[1], *ps[2])
        else:
            for p in ps[:-1]: pass
            s.c.line_to(*ps[-1])
    def qCurveTo(s, *ps):
        cur = s.c.get_current_point()
        pts = list(ps)
        if pts[-1] is None: pts = pts[:-1]
        # expand implied on-curve points
        segs = []; prev = cur
        for i in range(len(pts) - 1):
            c = pts[i]; n = pts[i + 1] if i + 1 < len(pts) - 1 else pts[-1]
            end = n if i + 1 == len(pts) - 1 else ((c[0] + n[0]) / 2, (c[1] + n[1]) / 2)
            c1 = (prev[0] + 2/3 * (c[0] - prev[0]), prev[1] + 2/3 * (c[1] - prev[1])); c2 = (end[0] + 2/3 * (c[0] - end[0]), end[1] + 2/3 * (c[1] - end[1]))
            s.c.curve_to(*c1, *c2, *end); prev = end
    def closePath(s): s.c.close_path()
    def endPath(s): pass
def raster(paths, box, sc, W, H):
    """label raster: paths = [(path, label)] in font units; box = (x0,y0,x1,y1); scale px/unit"""
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf); c.set_antialias(cairo.ANTIALIAS_NONE)
    c.set_source_rgb(0, 0, 0); c.paint()
    c.translate(-box[0] * sc, box[3] * sc); c.scale(sc, -sc); c.set_fill_rule(cairo.FILL_RULE_WINDING)
    for path, lab in paths:
        c.new_path(); path.draw(_CP(c)); c.set_source_rgb(lab / 255, 0, 0); c.fill()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, surf.get_stride() // 4, 4)[:, :W, 2]
    return a.copy()
def LAB(k):
    b, _, g = k.partition(' '); i = KN.index(b) + 1 if b in KN else 3
    return i + 20 if g else i
def UNLAB(l): return KN[(l - 20 if l > 20 else l) - 1] + (' g-al' if l > 20 else '')
def color_word(text, qpath, R=40, ks=None):
    """returns {kind: pathops path} for the printed word outline qpath (font units of the QPC font)"""
    ks = ks or tag_al(text, char_kinds(text)); g, adv = shape(text, ks)
    hp = []
    for name, x, y, k, parts, a in g:
        k = k or 'short'
        p = hafs_piece_path(name)
        if parts:
            for a1, b1, kk in parts:
                rect = po.Path(); rp = rect.getPen()
                lo = a * (1 - b1) if b1 < 1 else -9000; hi = a * (1 - a1) if a1 > 0 else a + 9000
                rp.moveTo((lo, -9000)); rp.lineTo((hi, -9000)); rp.lineTo((hi, 9000)); rp.lineTo((lo, 9000)); rp.closePath()
                q = po.op(p, rect, po.PathOp.INTERSECTION); q2 = po.Path(); q.draw(_Shift(q2.getPen(), x, y)); hp.append((q2, LAB(kk)))
            continue
        q2 = po.Path(); p.draw(_Shift(q2.getPen(), x, y)); hp.append((q2, LAB(k)))
    # boxes
    hb = None
    for p, _ in hp:
        b = bounds(p)
        if b: hb = b if hb is None else (min(hb[0], b[0]), min(hb[1], b[1]), max(hb[2], b[2]), max(hb[3], b[3]))
    qb = bounds(qpath)
    W = R * 8; Hh = R * 8
    sx = W / (qb[2] - qb[0]); sy = Hh / (qb[3] - qb[1])
    # digital word drawn into the printed word's box
    lab = np.zeros((Hh, W), np.uint8)
    hs = (W / (hb[2] - hb[0]), Hh / (hb[3] - hb[1]))
    surfpaths = []
    for p, l in hp:
        q = po.Path(); p.draw(_Aff(q.getPen(), lambda X, Y: ((X - hb[0]) * hs[0], (Y - hb[1]) * hs[1]))); surfpaths.append((q, l))
    lab = raster(surfpaths, (0, 0, W, Hh), 1.0, W, Hh)
    ink = raster([(_tr(qpath, qb, sx, sy), 255)], (0, 0, W, Hh), 1.0, W, Hh) > 0
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
    full = lab[idx[0], idx[1]]
    out = {}
    for l in np.unique(full[ink]):
        if l == 0: continue
        m = (full == l).astype(np.uint8) * 255
        m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        reg = po.Path(); pen = reg.getPen()
        for cnt in cs:
            pts = cnt[:, 0, :]
            if len(pts) < 3: continue
            pen.moveTo(_inv(pts[0], qb, sx, sy, Hh))
            for pt in pts[1:]: pen.lineTo(_inv(pt, qb, sx, sy, Hh))
            pen.closePath()
        reg = po.simplify(reg) if hasattr(po, 'simplify') else reg
        piece = po.op(qpath, reg, po.PathOp.INTERSECTION)
        out[UNLAB(l)] = piece
    return out
def _inv(pt, qb, sx, sy, Hh):
    X, Y = float(pt[0]), float(pt[1]); return (X / sx + qb[0], (Hh - Y) / sy + qb[1])
def _tr(path, qb, sx, sy):
    q = po.Path(); path.draw(_Aff(q.getPen(), lambda X, Y: ((X - qb[0]) * sx, (Y - qb[1]) * sy))); return q
class _Aff:
    def __init__(s, pen, f): s.p = pen; s.f = f
    def moveTo(s, p): s.p.moveTo(s.f(*p))
    def lineTo(s, p): s.p.lineTo(s.f(*p))
    def curveTo(s, *ps): s.p.curveTo(*[s.f(*p) for p in ps])
    def qCurveTo(s, *ps): s.p.qCurveTo(*[s.f(*p) if p is not None else None for p in ps])
    def closePath(s): s.p.closePath()
    def endPath(s): s.p.endPath()
class _Shift(_Aff):
    def __init__(s, pen, dx, dy): super().__init__(pen, lambda X, Y: (X + dx, Y + dy))
def svgd(path):
    sp = SVGPathPen(None); path.draw(sp); return sp.getCommands()


# ---- improved fitting (approved 24 Dec 2026): the digital word is warped along its length to follow the printed
# word letter by letter (dynamic time warping of the column profiles of the two letter bodies), so a stretched
# stroke (كشيدة) or a narrower letter in the print keeps one colour; dots and marks take the nearest colour after
# the warp, and the letter bodies take only letter colours.
import ctypes
LAST_SPLIT = 0
_DTW = ctypes.CDLL('/home/claude/qpc/c/libdtw.so')
_DTW.dtw.argtypes = [ctypes.POINTER(ctypes.c_float), ctypes.c_int, ctypes.POINTER(ctypes.c_float), ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_float), ctypes.c_float, ctypes.c_float]
def _area(ops):
    pts = [p for _, a in ops for p in a if isinstance(p, tuple)]
    if len(pts) < 3: return 0
    x = np.array([p[0] for p in pts]); y = np.array([p[1] for p in pts])
    return abs(0.5 * (x * np.roll(y, -1) - np.roll(x, -1) * y).sum())
def _split_contours(path):
    r = DecomposingRecordingPen(None); path.draw(r); cs = []; cur = []
    for op, a in r.value:
        cur.append((op, a))
        if op in ('closePath', 'endPath'): cs.append(cur); cur = []
    return cs
def _from_ops(opss):
    p = po.Path(); pen = p.getPen()
    for ops in opss:
        for op, a in ops: getattr(pen, op)(*a)
    return p
def _feat(mask):
    H, W = mask.shape; ys = np.arange(H)[:, None]
    cnt = mask.sum(0) / H
    top = np.where(mask.any(0), (np.where(mask, ys, H).min(0)) / H, 0.5)
    bot = np.where(mask.any(0), (np.where(mask, ys, -1).max(0)) / H, 0.5)
    return np.stack([cnt * 2, top, bot], 1).astype(np.float32)
NOLIG = {'liga': False, 'rlig': False, 'calt': False, 'dlig': False, 'clig': False}
def shape_plain(text, ks):
    """the digital word with every letter as its own glyph (no ligatures), so each glyph has exactly one colour"""
    t = text.translate(S.STACK); gl = S._run(t, NOLIG); out = []; x = 0
    for info, pos in gl:
        k = ks[info.cluster] if info.cluster < len(ks) else 'short'
        out.append((S.ORDER[info.codepoint], x + pos.x_offset, pos.y_offset, k, None, pos.x_advance)); x += pos.x_advance
    return out, x
def color_word2(text, qpath, R=48, ks=None, warp=True, whole=True, band=0.12, pen=1.0, order=True, flow=True, plain=True):
    from scipy import ndimage
    ks = ks or tag_al(text, char_kinds(text)); g, adv = shape_plain(text, ks) if plain else shape(text, ks)
    base, marks = [], []
    for name, x, y, k, parts, a in g:
        k = k or 'short'; p = hafs_piece_path(name)
        lst = base if a > 0 else marks
        if parts:
            for a1, b1, kk in parts:
                rect = po.Path(); rp = rect.getPen()
                lo = a * (1 - b1) if b1 < 1 else -9000; hi = a * (1 - a1) if a1 > 0 else a + 9000
                rp.moveTo((lo, -9000)); rp.lineTo((hi, -9000)); rp.lineTo((hi, 9000)); rp.lineTo((lo, 9000)); rp.closePath()
                q = po.op(p, rect, po.PathOp.INTERSECTION); q2 = po.Path(); q.draw(_Shift(q2.getPen(), x, y)); lst.append((q2, LAB(kk)))
            continue
        q2 = po.Path(); p.draw(_Shift(q2.getPen(), x, y)); lst.append((q2, LAB(k)))
    if not base: base, marks = marks, []
    # printed word: letter bodies (large contours) and small contours (dots, marks)
    cs = _split_contours(qpath); ar_ = [_area(c) for c in cs]; mx = max(ar_)
    body = _from_ops([c for c, a in zip(cs, ar_) if a >= 0.08 * mx]); small = _from_ops([c for c, a in zip(cs, ar_) if a < 0.08 * mx])
    qb = bounds(qpath); qbb = bounds(body)
    hbb = None
    for p, _ in base:
        b = bounds(p)
        if b: hbb = b if hbb is None else (min(hbb[0], b[0]), min(hbb[1], b[1]), max(hbb[2], b[2]), max(hbb[3], b[3]))
    W = R * 8; H = int(R * 8 * (qb[3] - qb[1]) / max(1, (qb[2] - qb[0])) ) + 8
    H = max(80, min(H, 900)); sx = W / (qb[2] - qb[0]); sy = H / (qb[3] - qb[1])
    toQ = lambda X, Y: ((X - qb[0]) * sx, (Y - qb[1]) * sy)
    # digital word placed so its letter-body box sits on the printed letter-body box
    kx = (qbb[2] - qbb[0]) / (hbb[2] - hbb[0]); ky = (qbb[3] - qbb[1]) / (hbb[3] - hbb[1])
    toH = lambda X, Y: toQ(qbb[0] + (X - hbb[0]) * kx, qbb[1] + (Y - hbb[1]) * ky)
    def tr(path, f):
        q = po.Path(); path.draw(_Aff(q.getPen(), f)); return q
    Lb = raster([(tr(p, toH), l) for p, l in base], (0, 0, W, H), 1.0, W, H)
    units = []
    for p_, l_ in base:
        bb_ = bounds(tr(p_, toH))
        if bb_: units.append((bb_[0], bb_[2], l_))
    La = raster([(tr(p, toH), l) for p, l in base + marks], (0, 0, W, H), 1.0, W, H)
    Qb = raster([(tr(body, toQ), 255)], (0, 0, W, H), 1.0, W, H) > 0
    Qs = raster([(tr(small, toQ), 255)], (0, 0, W, H), 1.0, W, H) > 0 if len(cs) > 1 else np.zeros((H, W), bool)
    # warp the digital columns onto the printed columns (both read right to left, profiles compared column by column)
    fa = _feat(Lb > 0); fb = _feat(Qb)
    n, m = fa.shape[0], fb.shape[0]
    match = (ctypes.c_int * m)(); D = (ctypes.c_float * (n * m))()
    _DTW.dtw(fa.ctypes.data_as(ctypes.POINTER(ctypes.c_float)), n, fb.ctypes.data_as(ctypes.POINTER(ctypes.c_float)), m, 3, match, D, band, pen)
    mt = np.clip(np.array(match[:], int), 0, n - 1) if warp else np.arange(m) * n // m
    if not warp: mt = np.arange(m)
    Lbw = Lb[:, mt]; Law = La[:, mt]
    if flow:
        # then a dense 2-D registration of the warped digital letters onto the printed letters (both drawn as
        # smooth distance maps), so stacked and overlapping letters also find their place
        def smooth(mask):
            m8 = mask.astype(np.uint8)
            d_in = cv2.distanceTransform(m8, cv2.DIST_L2, 3); d_out = cv2.distanceTransform(1 - m8, cv2.DIST_L2, 3)
            v = np.clip(128 + 6 * d_in - 6 * d_out, 0, 255); return v.astype(np.uint8)
        A = smooth(Lbw > 0); Bq = smooth(Qb)
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        fl = dis.calc(Bq, A, None)          # for each printed pixel, where to look in the digital drawing
        gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
        mx_ = gx + fl[..., 0]; my_ = gy + fl[..., 1]
        Lbw = cv2.remap(Lbw, mx_, my_, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        Law = cv2.remap(Law, mx_, my_, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    def vor(L, wx=1.0):
        if not (L > 0).any(): return L
        idx = ndimage.distance_transform_edt(L == 0, sampling=(1.0, wx), return_distances=False, return_indices=True); return L[idx[0], idx[1]]
    # letter bodies: after the warp a letter keeps its own columns, so a column is searched up and down before sideways
    Fb = vor(Lbw, 6.0); Fa = vor(Law)
    zone = cv2.dilate(Qs.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    F = np.where(zone, Fa, Fb)
    # the lam of «ال» is a single upright stroke: its colour stays on the stroke's own columns and does not run
    # into the letter it joins (لحـ، لعـ، لغـ)
    for kname in ('qamari', 'shamsi'):
        for l in [LAB(kname), LAB(kname + ' g-al')]:
            m_ = (F == l) & Qb
            if m_.sum() < 10: continue
            col = m_.sum(0); c = int(col.argmax())
            dt = cv2.distanceTransform(Qb.astype(np.uint8), cv2.DIST_L2, 3); sw = max(3, int(2 * np.median(dt[m_]) + 2))
            bad = m_.copy(); bad[:, max(0, c - sw):c + sw + 1] = False
            if bad.any():
                Fo = np.where(F == l, 0, Fb); Fo = vor(Fo) if (Fo > 0).any() else Fo
                F = np.where(bad, Fo, F)
    # the printed word keeps most letters as their own shapes: a shape (outline with its holes) whose pixels mostly
    # take one colour is given that colour whole, so no letter is cut in two; merged letters keep the pixel split
    out = {}
    comps = []
    masks = []
    for c, a_ in sorted(zip(cs, ar_), key=lambda t: -t[1]):
        sa = 0.0; pts = [p for _, aa in c for p in aa if isinstance(p, tuple)]
        if len(pts) >= 3:
            xx = np.array([p[0] for p in pts]); yy = np.array([p[1] for p in pts]); sa = 0.5 * (xx * np.roll(yy, -1) - np.roll(xx, -1) * yy).sum()
        m_ = raster([(tr(_from_ops([c]), toQ), 255)], (0, 0, W, H), 1.0, W, H) > 0
        host = None
        for j, (oc, om, osa, holes) in enumerate(comps):
            if np.sign(osa) != np.sign(sa) and m_.sum() and (m_ & om).sum() >= 0.95 * m_.sum(): host = j; break
        if host is None: comps.append([c, m_, sa, []])
        else: comps[host][3].append(c)
    whole_on = whole; whole = {}
    keep = np.zeros((H, W), bool)
    for c, m_, sa, holes in comps:
        ink = m_.copy()
        for h in holes: ink &= ~(raster([(tr(_from_ops([h]), toQ), 255)], (0, 0, W, H), 1.0, W, H) > 0)
        v = F[ink]; v = v[v > 0]
        if not len(v): continue
        lab, cnt = np.unique(v, return_counts=True); top = lab[cnt.argmax()]
        if order and m_.sum() > 0.02 * Qb.sum() + 1:
            # a letter shape takes the colour of the digital letter that covers most of its width (same box, no warp)
            xs_ = np.where(ink.any(0))[0]; c0, c1 = xs_.min(), xs_.max() + 1; wdt = max(1, c1 - c0)
            ov = {}
            for u0, u1, ul in units:
                o = max(0, min(c1, u1) - max(c0, u0))
                if o > 0: ov[ul] = ov.get(ul, 0) + o
            if ov:
                srt = sorted(ov.values(), reverse=True); ul, o = max(ov.items(), key=lambda t: t[1])
                if len(ov) == 1 or (o >= 0.7 * wdt and (len(srt) < 2 or srt[1] <= 0.12 * wdt)):
                    whole.setdefault(ul, []).append(_from_ops([c] + holes)) if isinstance(whole, dict) else None
                    continue
        if whole_on and cnt.max() >= 0.8 * len(v):
            whole.setdefault(top, []).append(_from_ops([c] + holes))
        else: keep |= m_
    for l, ps in whole.items():
        k = UNLAB(l); pth = ps[0]
        for q in ps[1:]: pth = po.op(pth, q, po.PathOp.UNION)
        out[k] = pth if k not in out else po.op(out[k], pth, po.PathOp.UNION)
    global LAST_SPLIT
    LAST_SPLIT = int(keep.any())
    if not keep.any(): return out
    rest = _from_ops([c for c, m_, sa, holes in comps for c in [c] + holes if (m_ & keep).any()])
    for l in np.unique(F[keep]):
        if l == 0: continue
        msk = (F == l).astype(np.uint8) * 255; msk = cv2.dilate(msk, np.ones((3, 3), np.uint8))
        cts, _ = cv2.findContours(msk, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        reg = po.Path(); pen = reg.getPen()
        for cnt in cts:
            pts = cnt[:, 0, :]
            if len(pts) < 3: continue
            inv = lambda pt: (float(pt[0]) / sx + qb[0], (H - float(pt[1])) / sy + qb[1])
            pen.moveTo(inv(pts[0]))
            for pt in pts[1:]: pen.lineTo(inv(pt))
            pen.closePath()
        piece = po.op(rest, reg, po.PathOp.INTERSECTION)
        k = UNLAB(l); out[k] = piece if k not in out else po.op(out[k], piece, po.PathOp.UNION)
    return out


# ---- manual fixes (overrides.json): {location: [[x0, x1, kind] or [x0, x1, y0, y1, kind], ...]} in the printed
# glyph's units; the letter bodies inside each box take that colour (dots and marks are not touched)
import json as _json, os as _os
_OV = _json.load(open('/home/claude/qpc/overrides.json')) if _os.path.exists('/home/claude/qpc/overrides.json') else {}
def reload_overrides():
    global _OV
    _OV = _json.load(open('/home/claude/qpc/overrides.json')) if _os.path.exists('/home/claude/qpc/overrides.json') else {}
def apply_overrides(loc, qpath, out):
    fixes = _OV.get(loc)
    if not fixes: return out
    cs = _split_contours(qpath); ar_ = [_area(c) for c in cs]; mx = max(ar_)
    body = _from_ops([c for c, a in zip(cs, ar_) if a >= 0.08 * mx])
    for fx in fixes:
        fx = list(fx); allp = fx[-1] == 'all'
        if allp: fx = fx[:-1]
        x0, x1 = fx[0], fx[1]; y0, y1 = (fx[2], fx[3]) if len(fx) == 5 else (-9000, 9000); k = fx[-1]
        r = po.Path(); rp = r.getPen(); rp.moveTo((x0, y0)); rp.lineTo((x1, y0)); rp.lineTo((x1, y1)); rp.lineTo((x0, y1)); rp.closePath()
        cut = po.op(qpath if allp else body, r, po.PathOp.INTERSECTION)
        for kk in list(out): out[kk] = po.op(out[kk], cut, po.PathOp.DIFFERENCE)
        out[k] = po.op(out[k], cut, po.PathOp.UNION) if k in out else cut
    return out


LAST_TV = 0.0
def color_word3(text, qpath, loc=None, **kw):
    """color_word2 plus a check: the share of each colour in the printed word against the digital word
    (total variation; 0 = same proportions). Large values mark words to review by eye."""
    global LAST_TV
    ks = kw.pop('ks', None) or tag_al(text, char_kinds(text))
    out = color_final(loc, text, qpath, ks=ks, **kw) if loc else color_word2(text, qpath, ks=ks, **kw)
    g, adv = shape_plain(text, ks)
    dig = {}
    for name, x, y, k, parts, a in g:
        k = (k or 'short').split(' ')[0]
        try: ar = abs(_area_path(hafs_piece_path(name)))
        except Exception: ar = 0
        if parts:
            for a1, b1, kk in parts: dig[kk.split(' ')[0]] = dig.get(kk.split(' ')[0], 0) + ar * (b1 - a1)
        else: dig[k] = dig.get(k, 0) + ar
    pr = {}
    for k, p in out.items(): pr[k.split(' ')[0]] = pr.get(k.split(' ')[0], 0) + abs(_area_path(p))
    td, tp = sum(dig.values()) or 1, sum(pr.values()) or 1
    LAST_TV = 0.5 * sum(abs(dig.get(k, 0) / td - pr.get(k, 0) / tp) for k in set(dig) | set(pr))
    return out
def _area_path(path):
    r = DecomposingRecordingPen(None); path.draw(r); tot = 0.0; pts = []
    for op, a in r.value:
        if op == 'moveTo': pts = [a[0]]
        elif op in ('lineTo',): pts.append(a[0])
        elif op in ('curveTo', 'qCurveTo'): pts += [q for q in a if q is not None]
        elif op in ('closePath', 'endPath'):
            if len(pts) > 2:
                x = np.array([q[0] for q in pts]); y = np.array([q[1] for q in pts]); tot += 0.5 * (x * np.roll(y, -1) - np.roll(x, -1) * y).sum()
            pts = []
    return tot


VARIANTS = [dict(), dict(flow=False), dict(plain=False), dict(plain=False, flow=False), dict(warp=False, flow=False),
            dict(warp=False), dict(R=64), dict(band=0.25, pen=0.5)]
def _marbuta_tanween(text, qpath, out):
    """tanween on ta marbuta takes the tanween colour (author 26 Dec 2026): the elongated mark islands now in purple"""
    import seg as _SG
    TN = '\u064b\u064c\u064d\u08f0\u08f1\u08f2\u0657\u065e\u0656'
    i = text.find('\u0629')
    if i < 0 or 'marbuta' not in out: return out
    mk = text[i+1:i+4]
    if any(c in TN for c in mk): to = 'tanween'
    elif any(c in '\u064e\u064f\u0650' for c in mk): to = 'short'     # the ta's own vowel is blue (rule K)
    else: return out
    isl = [c for _, c, _ in _SG.components({'x': qpath})]
    body = max(isl, key=_SG._area)
    for c in isl:
        if c is body: continue
        x0, y0, x1, y1 = bounds(c); w, h = x1 - x0, y1 - y0
        if w <= 0 or h <= 0: continue
        if 'marbuta' not in out: break
        pm = _SG._area(po.op(c, out['marbuta'], po.PathOp.INTERSECTION))
        if pm < 0.6 * _SG._area(c): continue
        if _SG._area(c) / (w * h) < 0.42: _SG._put(out, to, c)  # thin strokes or hollow waws, not the two solid dots
    return out

def color_final(loc, text, qpath, **kw):
    out = _color_final0(loc, text, qpath, **kw)
    return _marbuta_tanween(text, qpath, out)

def _color_final0(loc, text, qpath, **kw):
    """the colouring used on the pages: the hand segmentation if the word has one, else the default fitting, or
    the variant / boxes chosen for this word by review"""
    import seg as _SG
    sp = _SG.load().get(loc)
    auto = int(loc.split(':')[0]) in (74, 75, 76, 77)       # automatic cleanup on the pages under review
    if sp and not kw.get('_noseg'):
        out = _SG.color_seg(loc, text, qpath, sp)
        if auto and sp.get('isl'): out = _SG.cleanup(qpath, out, sp['isl']) if False else _SG._isl(qpath, out, sp['isl'])
        return out
    noseg = kw.pop('_noseg', None)
    fx = _OV.get(loc)
    v = fx.get('v', 0) if isinstance(fx, dict) else 0
    out = color_word2(text, qpath, **{**VARIANTS[v], **kw})
    boxes = fx.get('b', []) if isinstance(fx, dict) else (fx or [])
    if boxes:
        sv = _OV.get(loc); _OV[loc] = boxes
        try: out = apply_overrides(loc, qpath, out)
        finally: _OV[loc] = sv
    if auto and not noseg: out = _SG.cleanup(qpath, out)
    return out
