"""Recolour the three dictionaries in place with the current colour rules (svgpage): every word or
spelling segment is shaped again; the data around it (places, notes, indexes) is kept as it is."""
import json, re, sys, os, time
sys.path.insert(0, '/home/claude/color'); sys.path.insert(0, '/home/claude/mujam')
from svgpage import shape, char_kinds, GS, glyph_piece
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from boxes import segs_of, fname, isbase
D = '/home/claude/app/d/'
KINDS = ['jalala','silent','short','long','sakin','tanween','shadda','wasl','qamari','shamsi','marbuta','maftuha','waqf']
NJ = set('اٱأإآدذرزوؤءةى')
class Reg:
    def __init__(s): s.ix = {}; s.names = []; s.Y = [0, 0]
    def glyphs(s, g):
        out = []
        for name, x, y, k, parts, a in g:
            if name not in s.ix: s.ix[name] = len(s.names); s.names.append(name)
            i = s.ix[name]
            if '@' in name: bb = glyph_piece(name)[1]
            else: bp = BoundsPen(GS); GS[name].draw(bp); bb = bp.bounds
            if bb: s.Y[0] = min(s.Y[0], bb[1] + y); s.Y[1] = max(s.Y[1], bb[3] + y)
            k = (k or '').split(' ')[0]; parts = [(a1, b1, kk.split(' ')[0]) for a1, b1, kk in parts] if parts else None
            if parts: out.append([i, round(x), round(y), [[round(p[0], 3), round(p[1], 3), KINDS.index(p[2])] for p in parts], round(a)])
            else: out.append([i, round(x), round(y), KINDS.index(k) if k in KINDS else 2])
        return out
    def paths(s):
        P = []
        for n in s.names:
            if '@' in n: P.append(glyph_piece(n)[0]); continue
            pen = SVGPathPen(GS); GS[n].draw(pen); P.append(pen.getCommands())
        return P
def dump(obj, f): json.dump(obj, open(D + f, 'w'), ensure_ascii=False, separators=(',', ':'))

# ---------- 1. phenomena dictionary (c*.json + index.json) ----------
R = Reg(); cache = {}
def ck(w):
    out = []
    for i, p in enumerate(w.split(' ')):
        if i: out.append('short')
        out += char_kinds(p)
    return out
def bases(w, ix): return [w[j] for j in ix if isbase(w[j])]
def word(w):
    if w in cache: return cache[w]
    if ' ' in w:
        g, adv = shape(w, ck(w)); cache[w] = [adv, R.glyphs(g), [b for p in w.split(' ') for b in word(p)[2]]]; return cache[w]
    ks = char_kinds(w); g, adv = shape(w, ks); S = segs_of(w); bx = []
    for n, (k, ix, seg, _) in enumerate(S):
        txt = ''.join(w[j] for j in ix); kk = [ks[j] for j in ix]
        pb = bases(w, S[n-1][1]) if n else []; nb = bases(w, S[n+1][1]) if n + 1 < len(S) else []; mb = bases(w, ix)
        if pb and pb[-1] not in NJ and mb and mb[0] != 'ء': txt = '\u200d' + txt; kk = [kk[0]] + kk
        if nb and mb and mb[-1] not in NJ and nb[0] != 'ء': txt = txt + '\u200d'; kk = kk + [kk[-1]]
        g2, a2 = shape(txt, kk); bx.append([a2, R.glyphs(g2), fname(k, seg)])
    cache[w] = [adv, R.glyphs(g), bx]; return cache[w]
IX = json.load(open(D + 'index.json')); t = time.time()
for cat, n, c, f in IX['I']:
    d = json.load(open('/home/claude/app/' + f))
    d['W'] = {w: word(w) for w in d['W']}
    json.dump(d, open('/home/claude/app/' + f, 'w'), ensure_ascii=False, separators=(',', ':'))
IX['P'] = R.paths(); IX['Y'] = R.Y; dump(IX, 'index.json')
print('phenomena:', len(cache), 'words,', len(R.names), 'glyphs', round(time.time() - t), 's', flush=True)

# ---------- 2. tajweed rules dictionary (tj.json + tjqa/b/c.json) ----------
TJ = json.load(open('/home/claude/regen/d_before/tj.json')); TJC = json.load(open(D + 'tj.json')); R2 = Reg(); SH = {}
def shp(w):
    if w not in SH:
        g, adv = shape(w, char_kinds(w)); SH[w] = [round(adv), R2.glyphs(g)]
    return SH[w]
for g in 'abc':
    d = json.load(open(D + f'tjq{g}.json'))
    d['W'] = [shp(x[2]) + [x[2]] for x in d['W']]
    dump(d, f'tjq{g}.json')
# spelling segments carry no text: find each one's text by its glyph names and positions
name_of = {}; PC = {}
for n in GS.keys():
    pen = SVGPathPen(GS); GS[n].draw(pen); PC[n] = pen.getCommands(); name_of.setdefault(PC[n], n)
oldP = TJ['P']
def sig_old(e): return tuple((oldP[x[0]], x[1], x[2]) for x in e[1])
def seg_kinds(seg): return char_kinds(seg.replace(' ', '')) if ' ' not in seg else [k for p in seg.split(' ') for k in (char_kinds(p) + ['short'])][:-1]
cands = set()
for n in json.load(open('/tmp/tjq_notes.json')): cands.add(n['seg'].strip())
for n in json.load(open('/tmp/tj_notes.json')):
    if isinstance(n, dict) and n.get('seg'): cands.add(n['seg'].strip())
SIG = {}
for seg in cands:
    try:
        g, adv = shape(seg, None); SIG.setdefault(tuple((PC[x[0]], round(x[1]), round(x[2])) for x in g), seg)
    except Exception: pass
newSG = []; miss = 0
for e in TJ['SG']:
    seg = SIG.get(sig_old(e))
    if seg is None:
        miss += 1; names = [name_of.get(oldP[x[0]]) for x in e[1]]
        out = []
        for nm, x in zip(names, e[1]):
            if nm not in R2.ix: R2.ix[nm] = len(R2.names); R2.names.append(nm)
            out.append([R2.ix[nm]] + x[1:])
        newSG.append([e[0], out]); continue
    g, adv = shape(seg, seg_kinds(seg)); newSG.append([round(adv), R2.glyphs(g)])
TJC['SG'] = newSG; TJC['P'] = R2.paths(); TJC['Y'] = R2.Y; dump(TJC, 'tj.json')
print('tajweed:', len(SH), 'words,', len(newSG), 'segments (', miss, 'kept as they were ),', len(R2.names), 'glyphs', flush=True)

# ---------- 3. rasm dictionary (rs.json) ----------
RS = json.load(open(D + 'rs.json')); R3 = Reg(); SH3 = {}
def shp3(w):
    if w not in SH3:
        g, adv = shape(w, char_kinds(w)); SH3[w] = [round(adv), R3.glyphs(g)]
    return SH3[w]
RS['W'] = [shp3(x[2]) + [x[2]] + x[3:] for x in RS['W']]
RS['P'] = R3.paths(); RS['Y'] = R3.Y; dump(RS, 'rs.json')
print('rasm:', len(SH3), 'words,', len(R3.names), 'glyphs')
