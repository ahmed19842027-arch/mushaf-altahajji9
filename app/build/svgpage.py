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


# hamza on a kashida carrying iqlab tanween (هَنِيٓـَٔۢا): the hamza, its vowel, the small meem and the alif are tanween
_char_kinds_base = char_kinds
def char_kinds(word):
    out = _char_kinds_base(word)
    i = word.find('\u0640')
    if i >= 0 and '\u0654' in word[i:] and '\u06e2' in word[i:]:
        for k in range(i, len(word)): out[k] = 'tanween'
    return out

# a doubled letter followed by a silent letter (مِّنۡ، مِمَّنۡ): the doubled letter and its shadda stay brown, but its vowel
# is said with the silent letter after it, so the vowel takes the silent letter's red (author, 25 Dec 2026)
_char_kinds_b2 = char_kinds
VOW = '\u064e\u064f\u0650'
def char_kinds(word):
    out = _char_kinds_b2(word)
    for j, c in enumerate(word):
        if c != '\u0651' or out[j] != 'shadda': continue
        b = j
        while b > 0 and not isbase(word[b]): b -= 1
        n = j + 1
        while n < len(word) and not isbase(word[n]): n += 1
        if n >= len(word) or out[n] != 'sakin': continue
        m = n + 1
        while m < len(word) and not isbase(word[m]): m += 1
        if any(x in VOW + '\u0651\u064b\u064c\u064d\u08f0\u08f1\u08f2' for x in word[n+1:m]): continue  # the next letter must itself be vowelless (sakin)
        for v in range(b + 1, n):
            if word[v] in VOW and out[v] == 'shadda': out[v] = 'sakin'
    return out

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
    if word.startswith('قَوَارِيرَا\u06e0'): out[word.index('\u06e0') - 1] = 'silent'; out[word.index('\u06e0')] = 'silent'; return out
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
    m = re.match('^((?:[\u0648\u0641]\u064e?)?\u0644[\u0650\u0651]+)(\u0644\u06e1)', word)
    if m:
        j = m.start(2); out[j] = 'qamari'; out[j + 1] = 'qamari'
        sh = '\u0651' in word[:j]
        for k in range(0, j):
            if k < word.index('\u0644'): continue
            # لِّلۡ: the doubled lam, its shadda and its kasra are shadda brown (author, 25 Dec 2026); لِلۡ: short blue
            if out[k] in ('sakin', 'short', 'shadda'): out[k] = 'shadda' if sh else 'short'
    # H. lam of «ال» after the prefix «لِ» before a sun letter (لِّلشَّيَٰطِينِ، لِلنَّاسِ): sun-lam yellow
    m = re.match('^([\u0648\u0641]?\u0644[\u0650\u0651]+)(\u0644)(?=[\u062a\u062b\u062f\u0630\u0631\u0632\u0633\u0634\u0635\u0636\u0637\u0638\u0644\u0646][\u064e\u064f\u0650]?\u0651)', word)
    if m:
        out[m.start(2)] = 'shamsi'
    # I. noon with the small meem of iqlab (ذَنۢبِ، مِنۢ) closes the syllable before it:
    #    the letter and vowel that open that syllable are red, like any closed syllable
    for j in range(1, n):
        if ch[j] == 'ن' and j + 1 < n and ch[j + 1] == '\u06e2' and out[j] == 'sakin':
            k = j - 1
            while k >= 0 and not isbase(ch[k]): k -= 1
            if k >= 0 and out[k] == 'short':
                out[k] = 'sakin'
                for m2 in range(k + 1, j): out[m2] = 'sakin'
    # K. (the author, one rule for all) a word-final open taa is always pink, whatever its vowel;
    #    its fatha, damma or kasra takes the vowel's own colour (short: blue), tanween sky blue, sukun red (G)
    #    the same for a closing taa marbuta: its body stays purple, its vowel takes the vowel's colour
    if letters and ch[letters[-1]] in 'تة':
        lj = letters[-1]
        out[lj] = 'maftuha' if ch[lj] == 'ت' else 'marbuta'
        for k in marks(lj):
            if ch[k] in '\u064e\u064f\u0650': out[k] = 'short'
            elif ch[k] in TANS: out[k] = 'tanween'
            elif ch[k] in "\u0652\u06e1": out[k] = 'sakin'
    # L. a dagger alif written after a tatweel on a shadda letter (صَٰٓفَّٰتٖ): a madd — the tatweel, the dagger alif
    #    and the vowel on the shadda are green, like «مَّا»
    for j in range(1, n - 1):
        if ch[j] == '\u0640' and ch[j + 1] == DAG_ and out[j] == 'shadda':
            out[j] = out[j + 1] = 'long'
            k = j - 1
            while k >= 0 and not isbase(ch[k]):
                if ch[k] in '\u064e\u064f\u0650': out[k] = 'long'
                k -= 1
    # M. hamza on alif with a madda (ٱلۡأٓخِرَةِ، ءَاتَىٰ written أٓ): the syllable ʾā is a madd — green, as in the book
    for j in range(n - 1):
        if ch[j] in '\u0623\u0622' and '\u0653' in ch[j + 1:j + 3] and out[j] != 'long':
            out[j] = 'long'
            for k in marks(j): out[k] = 'long'
    # J. waw or ya carrying a dagger alif (ٱلۡحَيَوٰةَ، ٱلصَّلَوٰةَ، ٱلزَّكَوٰةَ) is a madd: the letter with fatha
    #    before it and its fatha are green too (the author: «مد ممدود»)
    for j in range(1, n):
        if ch[j] in '\u0648\u064a\u0649' and j + 1 < n and ch[j + 1] == DAG_ and out[j] == 'long':
            k = j - 1
            while k >= 0 and not isbase(ch[k]): k -= 1
            if k >= 0 and out[k] == 'short' and '\u064e' in ch[k + 1:j]:
                out[k] = 'long'
                for m2 in range(k + 1, j): out[m2] = 'long'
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
            cm_ = TT.getBestCmap()
            own = [j for j in range(g[6], nxt.get(g[6], g[6] + 1)) if cm_.get(ord(text[j])) == g[0].split('.')[0]]
            if len(own) == 1 and kinds:
                g[3] = kinds[own[0]]                          # the mark's own character says which letter it belongs to
            elif base and bp.bounds:
                cx = g[1] + (bp.bounds[0] + bp.bounds[2]) / 2
                f = 1 - (cx - base[1]) / base[5]
                g[3] = next((kk for a, b, kk in g[4] if a <= f <= b), g[4][0][2] if f < 0 else g[4][-1][2])
            g[4] = None
    # a ligature whose letters carry different colours: its separate contours (dots, marks baked into the
    # ligature) each take the colour of the letter they sit over; a lam that opens the ligature (لحـ، لمـ)
    # takes the part of the body above the next letter's height; the rest keeps the split by width
    if kinds:
        out = []
        for g in glyphs:
            if not g[4] or g[5] <= 0:
                out.append(g); continue
            parts, adv = g[4], g[5]
            cs = contours(g[0])
            area = lambda bb: (bb[2] - bb[0]) * (bb[3] - bb[1])
            main = max(range(len(cs)), key=lambda i: area(cs[i][1])) if cs else 0
            kof = lambda f: next((kk for a, b2, kk in parts if a <= f <= b2), parts[0][2] if f < 0 else parts[-1][2])
            groups = {}
            for i, (_, bb) in enumerate(cs):
                if i == main: continue
                f = 1 - ((bb[0] + bb[2]) / 2) / adv
                groups.setdefault(kof(f), []).append(i)
            for kk, ix in groups.items():
                out.append([g[0] + '@c' + '.'.join(map(str, ix)), g[1], g[2], kk, None, adv, g[6]])
            mname = g[0] + '@c' + str(main) if len(cs) > 1 else g[0]
            if g[0].startswith('afii57444') and '_' in g[0] and len(parts) == 2 and parts[0][2] != parts[1][2]:
                nxt_name = g[0].split('_', 1)[1].split('.')[0]
                cand = [n for n in (nxt_name + '.medi', nxt_name + '.fina', nxt_name) if n in GS]
                from fontTools.pens.boundsPen import BoundsPen as _BP
                bp = _BP(GS); GS[cand[0]].draw(bp) if cand else None
                under = nxt_name.startswith(('afii57409', 'afii57410', 'afii57411', 'afii57413', 'afii57415'))
                t = cs[main][1][3] * 0.40 if not under else (bp.bounds[3] if cand and bp.bounds else 600) + 30  # lam over the next letter: the stem above 40% of the height
                ax = 'y'
                if not under:
                    # the author: the whole lam takes its colour, from the top of its stem down to where it joins
                    # the next letter — so cut by a vertical line at the left edge of the stem
                    mp = _po.Path(); mpen = mp.getPen()
                    for op, args in cs[main][0]: getattr(mpen, op)(*args)
                    hgt = cs[main][1][3]; band = _po.Path(); bpn = band.getPen()
                    bpn.moveTo((-6000, hgt * 0.55)); bpn.lineTo((12000, hgt * 0.55)); bpn.lineTo((12000, hgt * 0.7)); bpn.lineTo((-6000, hgt * 0.7)); bpn.closePath()
                    sb = _po.op(mp, band, _po.PathOp.INTERSECTION).bounds
                    if sb and sb[2] - sb[0] < hgt * 0.4:
                        # a next letter that runs under the lam and out past its right side (ج ح خ م):
                        # the lam ends where that letter's top begins
                        rb = _po.Path(); rpn = rb.getPen(); R0 = sb[2] + 25
                        rpn.moveTo((R0, -6000)); rpn.lineTo((12000, -6000)); rpn.lineTo((12000, hgt * 0.5)); rpn.lineTo((R0, hgt * 0.5)); rpn.closePath()
                        right = _po.op(mp, rb, _po.PathOp.INTERSECTION).bounds
                        import os
                        if os.environ.get("LAMDBG"): print("LAMDBG", g[0], nxt_name, right, sb, hgt)
                        if right and right[2] - right[0] > 80:
                            t = min((bp.bounds[3] if cand and bp.bounds else hgt * 0.4), right[3]) + 30   # the lam runs down to the top of the next letter as drawn in the ligature
                        else:
                            ax = 'band'; L, R = round(sb[0] - 6), round(sb[2] + 6)
                pre = g[0] + ('@c' + str(main) if len(cs) > 1 else '')
                if ax == 'band':
                    out.append([pre + '@b%d_%d' % (L, R), g[1], g[2], parts[0][2], None, adv, g[6]])
                    out.append([pre + '@n%d_%d' % (L, R), g[1], g[2], parts[1][2], None, adv, g[6]])
                    continue
                if len(cs) > 1:
                    keep = [str(main)]
                    out.append([g[0] + '@c' + str(main) + '@' + ax + '>' + str(round(t)), g[1], g[2], parts[0][2], None, adv, g[6]])
                    out.append([g[0] + '@c' + str(main) + '@' + ax + '<' + str(round(t)), g[1], g[2], parts[1][2], None, adv, g[6]])
                else:
                    out.append([g[0] + '@' + ax + '>' + str(round(t)), g[1], g[2], parts[0][2], None, adv, g[6]])
                    out.append([g[0] + '@' + ax + '<' + str(round(t)), g[1], g[2], parts[1][2], None, adv, g[6]])
                continue
            out.append([mname, g[1], g[2], g[3], parts, adv, g[6]])
        glyphs = out
    # a composite mark glyph (shadda + fatha, shadda + damma …) whose marks carry different colours is
    # drawn as its components, each in the colour of its own mark (مَّا: shadda brown, fatha green)
    if kinds:
        out = []
        for g in glyphs:
            comps = _comps(g[0])
            if comps and g[5] == 0:
                span = [j for j in range(g[6], nxt.get(g[6], g[6] + 1))]
                kk = {}
                for cname, (dx, dy) in comps:
                    ch = _RCMAP.get(cname)
                    j = next((j for j in span if text[j] == ch), None)
                    kk[cname] = kinds[j] if j is not None else g[3]
                if len(set(kk.values())) > 1:
                    for cname, (dx, dy) in comps:
                        out.append([cname, g[1] + dx, g[2] + dy, kk[cname], None, 0, g[6]])
                    continue
            out.append(g)
        glyphs = out
    return [tuple(g[:6]) for g in glyphs], x

from fontTools.pens.recordingPen import RecordingPen as _RP
_RCMAP = {}
for _u, _n in TT.getBestCmap().items(): _RCMAP.setdefault(_n, chr(_u))
_CC = {}
def _comps(name):
    if '@' in name: return None
    if name not in _CC:
        r = _RP(); GS[name].draw(r)
        _CC[name] = [(a[0], (a[1][4], a[1][5])) for op, a in r.value if op == 'addComponent'] if r.value and all(op == 'addComponent' for op, _ in r.value) else None
    return _CC[name]
PATHS = {}; IDS = {}
from fontTools.pens.recordingPen import DecomposingRecordingPen as _DRP
_CT = {}
def contours(name):
    """the glyph's contours, components decomposed: list of (recorded ops, bounds)"""
    if name not in _CT:
        r = _DRP(GS); GS[name].draw(r); cs = []; cur = []
        for op, args in r.value:
            cur.append((op, args))
            if op in ('closePath', 'endPath'):
                pts = [q for _, aa in cur for q in aa if isinstance(q, tuple)]
                xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
                cs.append((cur, (min(xs), min(ys), max(xs), max(ys)))); cur = []
        _CT[name] = cs
    return _CT[name]
import pathops as _po
from fontTools.pens.boundsPen import BoundsPen as _BPen
_GP = {}
def glyph_piece(name):
    """(svg path d, bounds) for a glyph or a piece of one: 'g@c1.3' (those contours), 'g@y>T' / 'g@y<T'
    (the outline cut at height T, computed exactly), or both 'g@c1@y>T'"""
    if name in _GP: return _GP[name]
    base, _, spec = name.partition('@')
    cspec, _, yspec = spec.partition('@') if spec.startswith('c') else ('', '', spec)
    path = _po.Path(); pen = path.getPen()
    if cspec:
        keep = {int(i) for i in cspec[1:].split('.')}
        for i, (ops, _) in enumerate(contours(base)):
            if i in keep:
                for op, args in ops: getattr(pen, op)(*args)
    else:
        from fontTools.pens.recordingPen import DecomposingRecordingPen as _D
        r = _D(GS); GS[base].draw(r); r.replay(pen)
    if yspec:
        t = float(yspec[2:]) if yspec[0] in 'xy' else 0; rect = _po.Path(); rp = rect.getPen()
        if yspec[0] in 'bn':  # 'bL_R': the ink between x = L and x = R (a lam's stem, full height); 'nL_R': the rest
            L, R = map(float, yspec[1:].split('_'))
            rp.moveTo((L, -6000)); rp.lineTo((R, -6000)); rp.lineTo((R, 6000)); rp.lineTo((L, 6000)); rp.closePath()
            path = _po.op(path, rect, _po.PathOp.INTERSECTION if yspec[0] == 'b' else _po.PathOp.DIFFERENCE)
            sp = SVGPathPen(None); path.draw(sp); bp = _BPen(None); path.draw(bp)
            _GP[name] = (sp.getCommands(), bp.bounds); return _GP[name]
        if yspec[0] == 'x':   # 'x>T' / 'x<T': the outline cut by the vertical line x = T
            x0, x1 = (t, 12000) if yspec[1] == '>' else (-6000, t)
            rp.moveTo((x0, -6000)); rp.lineTo((x1, -6000)); rp.lineTo((x1, 6000)); rp.lineTo((x0, 6000)); rp.closePath()
        else:
            y0, y1 = (t, 6000) if yspec[1] == '>' else (-6000, t)
            rp.moveTo((-6000, y0)); rp.lineTo((12000, y0)); rp.lineTo((12000, y1)); rp.lineTo((-6000, y1)); rp.closePath()
        path = _po.op(path, rect, _po.PathOp.INTERSECTION)
    sp = SVGPathPen(None); path.draw(sp); bp = _BPen(None); path.draw(bp)
    _GP[name] = (sp.getCommands(), bp.bounds); return _GP[name]
def gpath(name):
    if name not in PATHS:
        if '@' in name: PATHS[name] = glyph_piece(name)[0]
        else:
            pen = SVGPathPen(GS); GS[name].draw(pen); PATHS[name] = pen.getCommands()
        IDS[name] = f'g{len(IDS)}'
    return IDS[name]
YCLIP = {}
CLIPS = []
def clip(x, w2, y, h):
    CLIPS.append(f'<clipPath id="c{len(CLIPS)}" clipPathUnits="userSpaceOnUse"><rect x="{x:.1f}" y="{y:.1f}" width="{w2 - x:.1f}" height="{h:.1f}"/></clipPath>')
    return f'c{len(CLIPS)-1}'
import base64
from PIL import Image as _I
_MP = '/home/claude/color/marker.png'
MARK_RATIO = _I.open(_MP).height / _I.open(_MP).width
_MB = base64.b64encode(open(_MP, 'rb').read()).decode()
def _pdef(n, d):
    if n not in YCLIP: return f'<path id="{IDS[n]}" d="{d}"/>'
    side, t = YCLIP[n]; y0, h = (t, 6000) if side == '>' else (t - 6000, 6000)
    return f'<clipPath id="y{IDS[n]}"><rect x="-4000" y="{y0:.0f}" width="12000" height="{h}"/></clipPath><g id="{IDS[n]}"><path d="{d}" clip-path="url(#y{IDS[n]})"/></g>'
def defs():
    return f'<defs><symbol id="ayahmark" viewBox="0 0 100 {100*MARK_RATIO:.1f}" preserveAspectRatio="none"><image href="data:image/png;base64,{_MB}" width="100" height="{100*MARK_RATIO:.1f}"/></symbol>' + ''.join(_pdef(n, d) for n, d in PATHS.items()) + ''.join(CLIPS) + '</defs>'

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

# tanween on ta marbuta (جَنَّةٗ، فِضَّةٖ، نَضۡرَةٗ): the ta stays purple, the tanween takes the tanween colour (author, 26 Dec 2026)
_char_kinds_b3 = char_kinds
def char_kinds(word):
    out = _char_kinds_b3(word)
    for j, c in enumerate(word):
        if c in TANS and out[j] == 'marbuta': out[j] = 'tanween'
    return out

# the own vowel of ta marbuta (ٱلۡعَاجِلَةَ، ٱلۡأٓخِرَةَ، سُورَةُ): body purple, vowel blue (rule K, author 26 Dec 2026)
_char_kinds_b4 = char_kinds
def char_kinds(word):
    out = _char_kinds_b4(word)
    for j, c in enumerate(word):
        if c in VOW and out[j] == 'marbuta': out[j] = 'short'
    return out
