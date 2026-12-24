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
