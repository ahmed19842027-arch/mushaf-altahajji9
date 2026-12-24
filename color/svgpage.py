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
    """kind for every character of the original word string, then the colour rules of the printed Mushaf al-Tahajji"""
    us = units(word, 0, 0)[0]
    W = word_units(us)
    kinds_of_unit = {}; seg_of_unit = {}
    for si, (kind, seg) in enumerate(W):
        for u in seg: kinds_of_unit[id(u)] = kind; seg_of_unit[id(u)] = si
    out = []; segi = []; base = []; ui = -1; cur = None
    chars = list(word)
    for k, c in enumerate(chars):
        if c in WAQF: out.append('waqf'); segi.append(-1); base.append(None); continue
        if isbase(c) or (c == '\u0640' and '\u0654' in chars[k+1:k+3]):
            ui += 1; cur = us[ui] if ui < len(us) else cur
        kind = kinds_of_unit.get(id(cur), 'short') if cur is not None else 'short'
        if kind == 'maftuha+tanween': kind = 'tanween' if c in TANS else 'maftuha'
        out.append(kind); segi.append(seg_of_unit.get(id(cur), -1) if cur is not None else -1); base.append(ui)
    return book_rules(word, chars, out, segi, base, W)

def tag_al(word, ks):
    """ٱل + a sun letter or a doubled lam is one syllable (ٱلنَّ، ٱلَّ): its characters carry the class g-al,
    so the shadda lens and the sun-lam lens both show the whole syllable in its own colours"""
    m = re.search('\u0671\u0644', word)
    if not m: return ks
    j0, jl = m.start(), m.start() + 1
    n = len(word); grp = [j0, jl]; k = jl + 1
    while k < n and not isbase(word[k]): grp.append(k); k += 1
    if ks[jl] == 'shamsi':
        if k < n: grp.append(k); k += 1
        while k < n and not isbase(word[k]): grp.append(k); k += 1
    elif ks[jl] != 'shadda':
        return ks
    ks = list(ks)
    for j in grp:
        if ks[j] and ks[j] != 'waqf': ks[j] = ks[j] + ' g-al'
    return ks

SHD_, MAD_, DAG_ = '\u0651', '\u0653', '\u0670'
IQL = re.compile('[\u064e\u064f\u0650][\u06e2\u06ed]')
def book_rules(word, ch, out, segi, base, W):
    """the printed book's colours where they differ from the syllable units (approved by the author):
    madd after a shadda is green, the alif of a tanween after a shadda is sky blue, iqlab tanween is sky blue,
    a final taa after a closed syllable is the open-taa pink, and the lam of «ال» after «لِ» is qamari black."""
    n = len(ch); bare = re.sub('[\u064b-\u065f\u0670\u06d6-\u06ed\u0640]', '', word)
    # special words (approved one by one)
    if word.startswith('\u0646\u0653') and len(bare) == 1: return ['long' if k != 'waqf' else k for k in out]   # نٓ
    if bare.endswith('بأييكم'):
        i = word.index('\u064a'); out[i] = 'silent'; return out
    if word.startswith('قَوَارِيرَا\u06e0'): out[word.index('\u06e0') - 1] = 'long'; out[word.index('\u06e0')] = 'long'; return out
    mY = re.search('\u0640(?=[\u0650\u06e7]{2})', word)
    if mY:
        i = mY.start()
        for j in range(i, n):
            if ch[j] == '\u064a': break
            out[j] = 'short'
    letters = [j for j in range(n) if isbase(ch[j]) and out[j] != 'waqf']
    def marks(j):
        k = j + 1; m = []
        while k < n and not isbase(ch[k]) and ch[k] != '\u0640': m.append(k); k += 1
        return m
    for si, (kind, seg) in enumerate(W):
        J = [j for j in range(n) if segi[j] == si]
        if not J: continue
        txt = ''.join(ch[j] for j in J)
        # C. iqlab tanween
        iq = [j for j in J if isbase(ch[j]) and any(ch[k] in '\u06e2\u06ed' for k in marks(j)) and any(ch[k] in '\u064e\u064f\u0650' for k in marks(j))]
        if iq:
            if kind == 'shadda':
                for j in iq:
                    for k in marks(j):
                        if ch[k] in '\u064e\u064f\u0650\u06e2\u06ed': out[k] = 'tanween'
            else:
                for j in J: out[j] = 'tanween'
            continue
        if kind == 'shadda':
            Lj = [j for j in J if isbase(ch[j])]
            shj = [j for j in Lj if SHD_ in ''.join(ch[k] for k in marks(j))]
            if shj:
                s0 = shj[-1]; sm = ''.join(ch[k] for k in marks(s0))
                after = [j for j in Lj if j > s0]
                if set(sm) & set(TANS):   # B. tanween after a shadda: its mark and its alif / alif maqsura are sky blue
                    for k in marks(s0):
                        if ch[k] in TANS: out[k] = 'tanween'
                    for j in after:
                        out[j] = 'tanween'
                        for k in marks(j): out[k] = 'tanween'
                else:                     # A. madd after a shadda: the madd letter is green
                    for j in after:
                        out[j] = 'long'
                        for k in marks(j): out[k] = 'long'
                    if DAG_ in sm:
                        for k in marks(s0):
                            if ch[k] in (DAG_, MAD_): out[k] = 'long'
                    # F. the vowel on a shadda letter opens the next syllable, so it takes that syllable's colour:
                    #    green before a madd (مَّآءٗ), red before a closing sakin (مَّعۡلُومٍ), pink before a closing open taa
                    nxt = None
                    if after: nxt = 'long'
                    elif DAG_ in sm: nxt = 'long'
                    elif si + 1 < len(W) and W[si + 1][0] in ('sakin', 'maftuha'):
                        J2 = [j for j in range(n) if segi[j] == si + 1 and isbase(ch[j])]
                        if J2 and any(ch[k] in "\u0652\u06e1" for k in marks(J2[0])): nxt = 'sakin'
                    if nxt:
                        for k in marks(s0):
                            if ch[k] in '\u064e\u064f\u0650': out[k] = nxt
    # D. final taa after a closed syllable or a shadda: open-taa pink
    if letters:
        lj = letters[-1]
        if ch[lj] == 'ت' and out[lj] == 'short' and len(W) >= 2 and W[-2][0] in ('sakin', 'shadda'):
            out[lj] = 'maftuha'
            for k in marks(lj): out[k] = 'maftuha'
    # G. a closing open taa with sukun (دُكَّتۡ، قَالَتۡ): the taa stays pink, its sukun is red,
    #    and the letter and vowel that open the syllable before it are red (closed syllable)
    for si, (kind, seg) in enumerate(W):
        if kind != 'maftuha': continue
        J = [j for j in range(n) if segi[j] == si and isbase(ch[j])]
        if not J or ch[J[-1]] != 'ت' or not any(ch[k] in "\u0652\u06e1" for k in marks(J[-1])): continue
        for k in marks(J[-1]):
            if ch[k] in "\u0652\u06e1": out[k] = 'sakin'
        for j in J[:-1]:
            out[j] = 'sakin'
            for k in marks(j): out[k] = 'sakin'
    # E. lam of «ال» after the prefix «لِ» (no hamzat wasl written): qamari black
    m = re.match('^([\u0648\u0641]?\u0644[\u0650\u0651]+)(\u0644\u06e1)', word)
    if m:
        j = m.start(2); out[j] = 'qamari'; out[j + 1] = 'qamari'
        for k in range(0, j):
            if out[k] == 'sakin': out[k] = 'short'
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
