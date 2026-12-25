"""Letter-by-letter colouring of a printed word, done by hand: the word's outline is cut along hand-drawn lines into
its letters, and each letter (and each dot or mark) is given its colour by a point placed on it.
seg.json: {location: {"cuts": [[x1, y1, x2, y2], ...], "pts": [[x, y, kind], ...]}} in the printed glyph's units."""
import json, os, sys
sys.path.insert(0, '/home/claude/qpc'); sys.path.insert(0, '/home/claude/color')
import qcolor as QC, pathops as po, cairocffi as cairo
SEGF = '/home/claude/qpc/seg.json'
def load(): return json.load(open(SEGF)) if os.path.exists(SEGF) else {}
def _contains(path, x, y):
    surf = cairo.ImageSurface(cairo.FORMAT_A8, 1, 1); c = cairo.Context(surf); c.set_fill_rule(cairo.FILL_RULE_WINDING)
    path.draw(QC._CP(c)); return c.in_fill(x, y)
def pieces(qpath, cuts):
    """the outline cut along the lines, as separate shapes (each outer contour with its holes)"""
    p = qpath
    for x1, y1, x2, y2 in cuts:
        import math
        dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L * 3, dx / L * 3
        r = po.Path(); rp = r.getPen(); rp.moveTo((x1 + nx, y1 + ny)); rp.lineTo((x2 + nx, y2 + ny)); rp.lineTo((x2 - nx, y2 - ny)); rp.lineTo((x1 - nx, y1 - ny)); rp.closePath()
        p = po.op(p, r, po.PathOp.DIFFERENCE)
    cs = QC._split_contours(p)
    # group holes with their outer contour
    import numpy as np
    def sa(c):
        pts = [q for _, a in c for q in a if isinstance(q, tuple)]
        if len(pts) < 3: return 0
        x = np.array([q[0] for q in pts]); y = np.array([q[1] for q in pts]); return 0.5 * (x * np.roll(y, -1) - np.roll(x, -1) * y).sum()
    cs = sorted(cs, key=lambda c: -abs(sa(c)))
    groups = []
    for c in cs:
        s_ = sa(c); host = None
        pts = [q for _, a in c for q in a if isinstance(q, tuple)]
        if not pts: continue
        mx = sum(q[0] for q in pts) / len(pts); my = sum(q[1] for q in pts) / len(pts)
        for g in groups:
            if (s_ > 0) != (g[1] > 0) and _contains(QC._from_ops([g[0][0]]), mx, my): host = g; break
        if host: host[0].append(c)
        else: groups.append([[c], s_])
    return [QC._from_ops(g[0]) for g in groups]
def color_seg(loc, text, qpath, spec):
    auto = QC.color_final(loc, text, qpath, _noseg=True)
    pcs = pieces(qpath, spec.get('cuts', []))
    areas = [abs(QC._area_path(pc)) for pc in pcs]; amax = max(areas) if areas else 1
    kinds = [None] * len(pcs)
    import math
    def pts_of(pc):
        r = QC.DecomposingRecordingPen(None); pc.draw(r)
        return [q for _, a_ in r.value for q in a_ if isinstance(q, tuple)]
    PT = [pts_of(pc) for pc in pcs]
    for x, y, kk in spec.get('pts', []):
        # the piece the point lies on, or else the piece whose outline passes nearest to it
        hit = [i for i, pc in enumerate(pcs) if _contains(pc, x, y)]
        if not hit:
            d = [min((math.hypot(qx - x, qy - y) for qx, qy in PT[i]), default=1e9) for i in range(len(pcs))]
            i = min(range(len(pcs)), key=lambda j: d[j])
            if d[i] < 250: hit = [i]
        for i in hit[:1]:
            if kinds[i] is None: kinds[i] = kk
    def majority(pc):
        best, ba = None, 0
        for kk, ap in auto.items():
            a_ = abs(QC._area_path(po.op(pc, ap, po.PathOp.INTERSECTION)))
            if a_ > ba: best, ba = kk, a_
        return best or 'short'
    bb = [QC.bounds(pc) for pc in pcs]
    def gap(a, b):
        dx = max(0, max(a[0], b[0]) - min(a[2], b[2])); dy = max(0, max(a[1], b[1]) - min(a[3], b[3])); return dx + dy
    out = {}
    def add(k, p_):
        out[k] = po.op(out[k], p_, po.PathOp.UNION) if k in out else p_
    for i, pc in enumerate(pcs):
        k = kinds[i]
        if k is None and areas[i] < 0.015 * amax and spec.get('cuts'):
            # a sliver left by a cut: the colour of the hand-marked piece it touches
            near = [(gap(bb[i], bb[j]), kinds[j]) for j in range(len(pcs)) if kinds[j] and areas[j] >= 0.015 * amax]
            if near:
                d, kk = min(near, key=lambda t: t[0])
                if d < 40: k = kk
        if k is None and areas[i] < 0.08 * amax: k = majority(pc)      # a dot or a mark: one colour
        if k is not None: add(k, pc); continue
        try:
            for kk, ap in auto.items():                                  # a letter body nobody marked: automatic colours
                part = po.op(pc, ap, po.PathOp.INTERSECTION)
                if abs(QC._area_path(part)) > 1: add(kk, part)
        except po.PathOpsError:
            add(majority(pc), pc)
    if int(loc.split(':')[0]) in (74, 75, 76, 77): out = cleanup(qpath, out)   # automatic cleanup first, hand fixes after
    # boxes: [x1,y1,x2,y2,kind] — the ink inside the rectangle takes that colour (later boxes win)
    for x1, y1, x2, y2, kk in spec.get('boxes', []):
        r = po.Path(); rp = r.getPen(); rp.moveTo((x1, y1)); rp.lineTo((x2, y1)); rp.lineTo((x2, y2)); rp.lineTo((x1, y2)); rp.closePath()
        ink = po.op(qpath, r, po.PathOp.INTERSECTION)
        if abs(QC._area_path(ink)) < 1: continue
        for k in list(out):
            out[k] = po.op(out[k], r, po.PathOp.DIFFERENCE)
            if abs(QC._area_path(out[k])) < 1: del out[k]
        add(kk, ink)
    if spec.get('pens'): out = apply_pens(qpath, out, spec['pens'])
    if spec.get('cp'): out = apply_points(out, spec['cp'])
    if int(loc.split(':')[0]) in (74, 75, 76, 77): out = cleanup(qpath, out)   # and again: slivers left at box edges
    return out

def apply_boxes(qpath, out, boxes):
    """the ink of qpath inside each box takes the box's colour (later boxes win)"""
    for x1, y1, x2, y2, kk in boxes:
        r = po.Path(); rp = r.getPen(); rp.moveTo((x1, y1)); rp.lineTo((x2, y1)); rp.lineTo((x2, y2)); rp.lineTo((x1, y2)); rp.closePath()
        ink = po.op(qpath, r, po.PathOp.INTERSECTION)
        if abs(QC._area_path(ink)) < 1: continue
        for k in list(out):
            out[k] = po.op(out[k], r, po.PathOp.DIFFERENCE)
            if abs(QC._area_path(out[k])) < 1: del out[k]
        out[kk] = po.op(out[kk], ink, po.PathOp.UNION) if kk in out else ink
    return out


# ---- pieces you can tap (the correction tool): every colour region split into its separate shapes
def _contour_path(c):
    p = po.Path(); pen = p.getPen()
    for verb, pts in c.segments:
        getattr(pen, verb)(*pts)
    return p

def components(out):
    """[(kind, path, (x,y) a point inside)] — each separate shape of each colour, holes kept with their shape"""
    from shapely.geometry import Polygon
    res = []
    for k, p in out.items():
        p = po.op(p, p, po.PathOp.UNION)
        cs = [_contour_path(c) for c in p.contours]
        if not cs: continue
        areas = [abs(QC._area_path(c)) for c in cs]
        ref = cs[areas.index(max(areas))].clockwise
        outers = [i for i, c in enumerate(cs) if c.clockwise == ref]
        holes = [i for i, c in enumerate(cs) if c.clockwise != ref]
        groups = {i: [] for i in outers}
        for h in holes:
            fp = cs[h].firstPoints[0] if cs[h].firstPoints else list(cs[h].points)[0]
            best = [i for i in outers if cs[i].contains(fp)]
            if best: groups[min(best, key=lambda i: areas[i])].append(h)
        for i, hs in groups.items():
            comp = cs[i]
            for h in hs: comp = po.op(comp, cs[h], po.PathOp.DIFFERENCE)
            if abs(QC._area_path(comp)) < 1: continue
            try:
                poly = Polygon(list(cs[i].points), [list(cs[h].points) for h in hs]).buffer(0)
                rp = poly.representative_point(); pt = (rp.x, rp.y)
            except Exception:
                pt = None
            if pt is None or not comp.contains(pt):
                b = QC.bounds(comp); pt = None
                for fy in (0.5, 0.3, 0.7, 0.2, 0.8):
                    for fx in (0.5, 0.3, 0.7, 0.1, 0.9, 0.2, 0.8):
                        q = (b[0] + (b[2]-b[0])*fx, b[1] + (b[3]-b[1])*fy)
                        if comp.contains(q): pt = q; break
                    if pt: break
            if pt: res.append((k, comp, (round(pt[0]), round(pt[1]))))
    return res

def apply_points(out, pts):
    """[x,y,kind]: the separate shape under the point takes that colour"""
    for x, y, kk in pts:
        for k, comp, _ in components(out):
            if comp.contains((x, y)):
                out[k] = po.op(out[k], comp, po.PathOp.DIFFERENCE)
                if abs(QC._area_path(out[k])) < 1: del out[k]
                out[kk] = po.op(out[kk], comp, po.PathOp.UNION) if kk in out else comp
                break
    return out

def apply_pens(qpath, out, pens):
    """{pen:[[x,y],...], w, k}: a pen line of width w drawn over the word; the ink under it takes colour k"""
    for pe in pens:
        line = po.Path(); pen = line.getPen(); P = pe['pen']
        pen.moveTo(tuple(P[0]))
        for q in (P[1:] or [[P[0][0] + 1, P[0][1]]]): pen.lineTo(tuple(q))
        pen.endPath()
        line.stroke(pe['w'], po.LineCap.ROUND_CAP, po.LineJoin.ROUND_JOIN, 4)
        ink = po.op(qpath, line, po.PathOp.INTERSECTION)
        if abs(QC._area_path(ink)) < 1: continue
        for k in list(out):
            out[k] = po.op(out[k], line, po.PathOp.DIFFERENCE)
            if abs(QC._area_path(out[k])) < 1: del out[k]
        kk = pe['k']; out[kk] = po.op(out[kk], ink, po.PathOp.UNION) if kk in out else ink
    return out


# ---- automatic cleanup (25 Dec 2026): a separate mark takes one colour; a tiny fragment takes its neighbour's colour
def _area(p): return abs(QC._area_path(p))
def _box(b, m=0):
    r = po.Path(); rp = r.getPen(); x1, y1, x2, y2 = b[0]-m, b[1]-m, b[2]+m, b[3]+m
    rp.moveTo((x1, y1)); rp.lineTo((x2, y1)); rp.lineTo((x2, y2)); rp.lineTo((x1, y2)); rp.closePath(); return r
def _put(out, k, p):
    for kk in list(out):
        out[kk] = po.op(out[kk], p, po.PathOp.DIFFERENCE)
        if _area(out[kk]) < 1: del out[kk]
    out[k] = po.op(out[k], p, po.PathOp.UNION) if k in out else p
def cleanup(qpath, out, isl_fix=()):
    total = _area(qpath)
    for _, isl, _ in components({'x': qpath}):
        ia = _area(isl)
        parts = {}
        for k, p in out.items():
            x = po.op(isl, p, po.PathOp.INTERSECTION); xa = _area(x)
            if xa > 1: parts[k] = (xa, x)
        if len(parts) < 2: continue
        if ia < 0.08 * total:
            k = max(parts, key=lambda kk: parts[kk][0]); _put(out, k, isl); continue
        for k, (xa, x) in list(parts.items()):
            for _, comp, _ in components({k: x}):
                ca = _area(comp)
                if ca >= 0.012 * ia: continue
                b = QC.bounds(comp); ring = po.op(po.op(isl, _box(b, 60), po.PathOp.INTERSECTION), comp, po.PathOp.DIFFERENCE)
                best, ba = None, 0
                for kk, p in out.items():
                    if kk == k: continue
                    a_ = _area(po.op(ring, p, po.PathOp.INTERSECTION))
                    if a_ > ba: best, ba = kk, a_
                if best: _put(out, best, comp)
    for x, y, k in isl_fix:                    # reviewed: the whole island under the point takes this colour
        for _, isl, _ in components({'x': qpath}):
            if isl.contains((x, y)): _put(out, k, isl); break
    return out

def _isl(qpath, out, isl_fix):
    for x, y, k in isl_fix:
        for _, isl, _ in components({'x': qpath}):
            if isl.contains((x, y)): _put(out, k, isl); break
    return out
