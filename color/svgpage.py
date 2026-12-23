# Exact Quran rendering: the KFGQPC Hafs font is shaped by HarfBuzz (all of the font's own features, so every
# ligature and mark sits exactly where the font puts it), and each glyph is then painted with the colour of the
# letter or mark it comes from. Output: SVG.
import sys, json, re
sys.path.insert(0, '/home/claude/color'); sys.path.insert(0, '/home/claude/tajweed')
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from colorize import word_units, COL, TANS
from engine import units, isbase, WAQF

FONT = '/home/claude/mulk/hafs.otf'
_blob = hb.Blob.from_file_path(FONT); _face = hb.Face(_blob); HBF = hb.Font(_face)
TT = TTFont(FONT); GS = TT.getGlyphSet(); ORDER = TT.getGlyphOrder(); UPEM = TT['head'].unitsPerEm

def char_kinds(word):
    """kind for every character of the original word string"""
    us = units(word, 0, 0)[0]
    kinds_of_unit = {}
    for kind, seg in word_units(us):
        for u in seg: kinds_of_unit[id(u)] = kind
    out = []; ui = -1; cur = None
    chars = list(word)
    for k, c in enumerate(chars):
        if c in WAQF: out.append('waqf'); continue
        if isbase(c) or (c == '\u0640' and '\u0654' in chars[k+1:k+3]):
            ui += 1; cur = us[ui] if ui < len(us) else cur
        kind = kinds_of_unit.get(id(cur), 'short') if cur is not None else 'short'
        if kind == 'maftuha+tanween': kind = 'tanween' if c in TANS else 'maftuha'
        out.append(kind)
    return out

# Mushaf al-Tahajji writes every tanween stacked; the Madani text marks idgham/ikhfa tanween with staggered forms.
STACK = str.maketrans({'\u0657': '\u064b', '\u065e': '\u064c', '\u0656': '\u064d'})

def _run(text, feats):
    buf = hb.Buffer(); buf.add_codepoints([ord(c) for c in text]); buf.guess_segment_properties()
    buf.cluster_level = hb.BufferClusterLevel.MONOTONE_CHARACTERS
    hb.shape(HBF, buf, feats)
    return list(zip(buf.glyph_infos, buf.glyph_positions))

def shape(text, kinds=None):
    """glyphs: (name, x, y, kind, parts). parts is None, or for a ligature whose letters have different kinds,
    a list of (fraction_from_right, kind) giving each letter's share of the glyph's width (right to left)."""
    text = text.translate(STACK)
    gl = _run(text, {})
    clusters = sorted(set(i.cluster for i, _ in gl)) + [len(text)]
    nxt = {c: clusters[k+1] for k, c in enumerate(clusters[:-1])}
    plain = None
    glyphs = []; x = 0
    for info, pos in gl:
        k = kinds[info.cluster] if kinds else None
        parts = None
        if kinds:
            span = [j for j in range(info.cluster, nxt[info.cluster]) if '\u0621' <= text[j] <= '\u064a' or text[j] == '\u0671']
            if len(span) > 1 and len(set(kinds[j] for j in span)) > 1:
                if plain is None:
                    plain = {}
                    for i2, p2 in _run(text, {'liga': False}):
                        plain[i2.cluster] = plain.get(i2.cluster, 0) + p2.x_advance
                w = [max(plain.get(j, 1), 1) for j in span]
                if max(w) > 0.9 * sum(w):  # ligature whose letters still merge without 'liga' (e.g. Bism): measure them fully unligated
                    if not hasattr(shape, '_p2') or shape._p2[0] != text:
                        p2 = {}
                        for i3, p3 in _run(text, {'liga': False, 'rlig': False, 'calt': False, 'dlig': False, 'clig': False}):
                            p2[i3.cluster] = p2.get(i3.cluster, 0) + p3.x_advance
                        shape._p2 = (text, p2)
                    w = [max(shape._p2[1].get(j, 1), 1) for j in span]
                tot = sum(w); acc = 0; parts = []
                for j, wj in zip(span, w):
                    parts.append((acc / tot, (acc + wj) / tot, kinds[j])); acc += wj
        glyphs.append([ORDER[info.codepoint], x + pos.x_offset, pos.y_offset, k, parts, pos.x_advance, info.cluster])
        x += pos.x_advance
    # a mark inside a split ligature takes the kind of the letter it sits over
    from fontTools.pens.boundsPen import BoundsPen
    for g in glyphs:
        if g[4] and g[5] == 0:
            base = next((h for h in glyphs if h[6] == g[6] and h[5] > 0), None)
            bp = BoundsPen(GS); GS[g[0]].draw(bp)
            if base and bp.bounds:
                cx = g[1] + (bp.bounds[0] + bp.bounds[2]) / 2
                f = 1 - (cx - base[1]) / base[5]
                g[3] = next((kk for a, b, kk in g[4] if a <= f <= b), g[4][0][2] if f < 0 else g[4][-1][2])
            g[4] = None
    return [tuple(g[:6]) for g in glyphs], x

PATHS = {}; IDS = {}
def gpath(name):
    if name not in PATHS:
        pen = SVGPathPen(GS); GS[name].draw(pen); PATHS[name] = pen.getCommands(); IDS[name] = f'g{len(IDS)}'
    return IDS[name]
CLIPS = []
def clip(x, w2, y, h):
    CLIPS.append(f'<clipPath id="c{len(CLIPS)}" clipPathUnits="userSpaceOnUse"><rect x="{x:.1f}" y="{y:.1f}" width="{w2 - x:.1f}" height="{h:.1f}"/></clipPath>')
    return f'c{len(CLIPS)-1}'
import base64
from PIL import Image as _I
_MP = '/home/claude/color/marker.png'
MARK_RATIO = _I.open(_MP).height / _I.open(_MP).width
_MB = base64.b64encode(open(_MP, 'rb').read()).decode()
def defs():
    return f'<defs><symbol id="ayahmark" viewBox="0 0 100 {100*MARK_RATIO:.1f}" preserveAspectRatio="none"><image href="data:image/png;base64,{_MB}" width="100" height="{100*MARK_RATIO:.1f}"/></symbol>' + ''.join(f'<path id="{IDS[n]}" d="{d}"/>' for n, d in PATHS.items()) + ''.join(CLIPS) + '</defs>'

AR = '٠١٢٣٤٥٦٧٨٩'
def ar(n): return ''.join(AR[int(d)] for d in str(n))

def build(tokens, width, size, lh):
    """tokens: list of ('w', text) / ('ay', n) / ('br',) ; returns svg body, height"""
    s = size / UPEM; space = 0.28 * size
    items = []
    for t in tokens:
        if t[0] == 'w':
            g, adv = shape(t[1], char_kinds(t[1])); items.append(('w', g, adv * s))
        elif t[0] == 'ay':
            mw = size * 1.1
            items.append(('ay', t[1], mw, mw))
        elif t[0] == 'center':
            ws = [shape(w, char_kinds(w)) for w in t[1].split()]
            items.append(('center', ws, sum(a for _, a in ws) * s + space * (len(ws) - 1)))
    out = []; y = 0; line = []; lw = 0
    def wid(it): return it[3] if it[0] == 'ay' else it[2]
    def flush(justify):
        nonlocal y, line, lw
        if not line: return
        y += lh
        gaps = len(line) - 1
        extra = (width - lw - gaps * space) / gaps if (justify and gaps) else 0
        total = lw + gaps * space if not justify else width
        x = width - (0 if justify else (width - total) / 2)  # right edge
        for it in line:
            w = wid(it); x -= w
            if it[0] == 'ay':
                mw = it[2]; mh = mw * MARK_RATIO
                cx = x + mw / 2; cy = y - size * 0.32
                out.append(f'<use href="#ayahmark" x="{x:.1f}" y="{cy - mh/2:.1f}" width="{mw:.1f}" height="{mh:.1f}"/>')
                gl = sorted(_run(ar(it[1]), {'liga': False}), key=lambda t: t[0].cluster); ds = s * 1.05
                tw = sum(p.x_advance for _, p in gl) * ds; dx = cx - tw / 2
                for info, pos in gl:
                    out.append(f'<use href="#{gpath(ORDER[info.codepoint])}" transform="translate({dx + pos.x_offset*ds:.1f},{cy + size*0.2:.1f}) scale({ds:.4f},{-ds:.4f})" fill="#231f20"/>')
                    dx += pos.x_advance * ds
            else:
                for name, gx, gy, k, parts, gadv in it[1]:
                    tr = f'translate({x + gx*s:.1f},{y - gy*s:.1f}) scale({s:.4f},{-s:.4f})'
                    if parts:
                        ox = x + gx*s; aw = gadv*s
                        for a, b, kk in parts:
                            # fraction a..b measured from the right edge of the glyph's advance
                            lo = ox + aw*(1-b) if b < 1 else ox - 2*size
                            hi = ox + aw*(1-a) if a > 0 else ox + aw + 2*size
                            cid = clip(lo, hi, y - 3*size, 5*size)
                            out.append(f'<g clip-path="url(#{cid})"><use href="#{gpath(name)}" transform="{tr}" class="k-{kk}"/></g>')
                        continue
                    cls = f' class="k-{k}"' if k and k != 'waqf' else ' fill="#231f20"'
                    out.append(f'<use href="#{gpath(name)}" transform="{tr}"{cls}/>')
            x -= space + (extra if justify else 0)
        line = []; lw = 0
    for it in items:
        if it[0] == 'center':
            flush(False); line = [('w', g, a * s) for g, a in it[1]]; lw = sum(x[2] for x in line); flush(False); continue
        w = wid(it)
        if line and lw + w + len(line) * space > width:
            flush(True)
        line.append(it); lw += w
    flush(False)
    return '\n'.join(out), y + lh * 0.45
